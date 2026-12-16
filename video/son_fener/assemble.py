#!/usr/bin/env python3
"""SON FENER - kurgu: klipleri birlestir, sesi ve altyaziyi koy.

    python3 assemble.py --clips /workspace/out --prompts prompts.json \\
        --audio audio.wav --out son_fener.mp4 [--fps 0] [--upscale] [--no-subs]

Sira onemli:  birlestir -> (buyut) -> fps + ses + altyazi (tek gecis)
Buyutme HAM kare hizinda yapilir; once fps yukseltip sonra buyutmek
kat kat fazla kare isler.

Her klip prompts.json'daki sureye gore kirpilir, boylece toplam 600 s
tutar ve ses/altyazi ile senkron kalir. Eksik klip varsa durur ve
hangilerinin eksik oldugunu soyler.
"""
import argparse, json, os, subprocess, sys


def sh(cmd, dry=False):
    print('$ ' + ' '.join(cmd), flush=True)
    if dry:
        return
    subprocess.run(cmd, check=True)


def res_of(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                        '-show_entries', 'stream=width,height', '-of', 'csv=p=0:s=x',
                        path], capture_output=True, text=True, check=True)
    w, h = r.stdout.strip().split('x')[:2]
    return int(w), int(h)


def dur_of(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                        '-of', 'csv=p=0', path], capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def srt_time(t):
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return '%02d:%02d:%06.3f' % (h, m, s)


ASS_HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: %(w)d
PlayResY: %(h)d
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: alt,%(font)s,%(fs)d,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,%(out)d,2,2,%(ml)d,%(ml)d,%(mv)d,1
Style: bas,%(font)s,%(tfs)d,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,%(tout)d,0,8,%(ml)d,%(ml)d,%(tmv)d,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def ass_time(t):
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return '%d:%02d:%05.2f' % (h, m, s)


def write_ass(caps, titles, path, w, h, font='DejaVu Sans'):
    """ASS yazar ve PlayRes'i videonun GERCEK cozunurlugune esitler.

    Neden SRT degil: libass, SRT icin varsayilan olarak PlayResY=288 kullanir,
    yani force_style'daki FontSize ve MarginV 288'lik sanal bir tuvale gore
    olceklenir. 1080x1920'de FontSize=16 yaklasik 107 piksel olur ve yazi
    ekrani tasar (test edildi, oyle oldu). ASS'te PlayRes'i kendimiz verince
    olculer gercek piksel olur.
    """
    fs = max(24, int(h * 0.030))        # ~57 px @1920, kalin
    tfs = max(36, int(h * 0.050))       # ~96 px @1920, kalin
    par = dict(w=w, h=h, font=font, fs=fs, tfs=tfs,
               out=max(3, int(h * 0.0034)), tout=max(3, int(h * 0.0030)),
               ml=int(w * 0.075),
               # YouTube Shorts/Reels arayuzu alt ~%22'yi kapatir: altyazi %24 yukarida
               mv=int(h * 0.24),
               # baslik ust-orta (Alignment 8), Pit'in yuzunun ustunde kalir
               tmv=int(h * 0.09))
    rows = []
    for it in sorted(caps, key=lambda x: x['t0']):
        rows.append(('alt', it['t0'], it['t1'], it['text'].replace('\n', '\\N')))
    for t in titles:
        if not t['text']:
            continue
        txt = t['text'] + ('\\N' + t['sub'] if t.get('sub') else '')
        rows.append(('bas', t['t0'], t['t1'], txt))
    with open(path, 'w', encoding='utf-8') as f:
        f.write(ASS_HEAD % par)
        for st, a, b, txt in rows:
            f.write('Dialogue: 0,%s,%s,%s,,0,0,0,,%s\n'
                    % (ass_time(a), ass_time(b), st, txt))
    return len(rows), fs, tfs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--clips', required=True, help='klip klasoru (s1_01.mp4 ...)')
    ap.add_argument('--prompts', required=True)
    ap.add_argument('--audio', default='', help='audio.py ciktisi wav')
    ap.add_argument('--out', default='son_fener.mp4')
    ap.add_argument('--fps', type=int, default=0,
                    help='cikis kare hizi; 0 = kaynaginki korunur '
                         '(1080p60 kliplerde 60 fps kalir)')
    ap.add_argument('--upscale-cmd', default='', help='ham videoyu buyuten komut: {in} {out}')
    ap.add_argument('--no-subs', action='store_true')
    ap.add_argument('--captions', default='', help='captions.json (varsayilan: prompts.json yaninda)')
    ap.add_argument('--only', default='',
                    help='virgulle plan listesi, or. s1,s2,s3,s4 = 1. bolum. '
                         'Ses o araliga kirpilir, altyazi zamanlari kaydirilir.')
    ap.add_argument('--work', default='', help='gecici klasor')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    clips = json.load(open(a.prompts))
    only = [x.strip() for x in a.only.split(',') if x.strip()]
    kaydir, bolum_sure = 0.0, 0.0
    if only:
        secili = [c for c in clips if c['shot'] in only]
        if not secili:
            print('! --only "%s" ile eslesen plan yok' % a.only)
            return 1
        # captions.json mutlak zaman tasiyor; bolum kendi sifirindan baslasin
        kaydir = min(c['start'] for c in secili)
        bolum_sure = sum(c['dur'] for c in secili)
        clips = secili
        print('bolum: %d plan, %d klip, %.2f s (filmin %.2f s noktasindan)'
              % (len(only), len(clips), bolum_sure, kaydir))
    work = a.work or os.path.join(a.clips, '_kurgu')
    os.makedirs(work, exist_ok=True)

    def klip_yolu(cid):
        """Buyutulmus surum varsa onu kullan.

        Asama A (T2V) 720x1280, Asama B (I2V) 464x832 uretiyor; ham hallerini
        birlestirmek concat'i bozar. Asama C ikisini de 1080x1920'ye esitliyor.
        """
        up = os.path.join(a.clips, cid + '_1080p60.mp4')
        return up if os.path.exists(up) else os.path.join(a.clips, cid + '.mp4')

    missing = [c['id'] for c in clips if not os.path.exists(klip_yolu(c['id']))]
    if missing:
        print('! eksik klip (%d): %s' % (len(missing), ', '.join(missing[:12])
                                         + (' ...' if len(missing) > 12 else '')))
        return 1

    # 1) her klibi plan suresine kirp, ayni kodek/parametreyle yeniden yaz
    parts = []
    short = []
    for c in clips:
        src = klip_yolu(c['id'])
        dst = os.path.join(work, c['id'] + '_cut.mp4')
        have = dur_of(src) if not a.dry_run else c['dur']
        if have < c['dur'] - 0.05:
            short.append((c['id'], round(have, 2), c['dur']))
        parts.append(dst)
        sh(['ffmpeg', '-v', 'error', '-y', '-i', src, '-t', '%.3f' % c['dur'],
            '-an', '-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-crf', '16',
            '-preset', 'medium', dst], a.dry_run)
    if short:
        print('! plan suresinden KISA klipler (kurguda bosluk olur):')
        for i, h, w in short:
            print('   %s: %.2f s var, %.2f s gerekli' % (i, h, w))
        print('  Bu klipler yeniden uretilmeli ya da komsu klip uzatilmali.')

    if not a.dry_run:
        boyutlar = {res_of(klip_yolu(c['id'])) for c in clips}
        if len(boyutlar) > 1:
            print('! KLIPLER FARKLI COZUNURLUKTE: %s' % sorted(boyutlar))
            print('  concat bunu birlestiremez. Once batch.py --buyut ile hepsini')
            print('  1080x1920 ye esitleyin.')
            return 1

    # 2) birlestir (ham cozunurluk ve kare hizinda)
    lst = os.path.join(work, 'liste.txt')
    if not a.dry_run:
        with open(lst, 'w') as f:
            for p in parts:
                f.write("file '%s'\n" % os.path.abspath(p))
    raw = os.path.join(work, 'ham.mp4')
    sh(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', lst,
        '-c', 'copy', raw], a.dry_run)

    # 3) buyutme - HAM kare hizinda, fps yukseltmeden ONCE
    cur = raw
    if a.upscale_cmd:
        up = os.path.join(work, 'buyuk.mp4')
        cmd = a.upscale_cmd.replace('{in}', cur).replace('{out}', up)
        sh(cmd.split(), a.dry_run)
        cur = up

    # 4) kare hizi + altyazi + ses: TEK libx264 gecisi
    #    (ayri bir fps gecisi fazladan bir nesil kalite kaybi demekti)
    vf = []
    if not a.no_subs:
        capf = a.captions or os.path.join(os.path.dirname(os.path.abspath(a.prompts)),
                                          'captions.json')
        if not os.path.exists(capf):
            print('! captions.json yok (%s), altyazisiz devam ediliyor' % capf)
        else:
            cj = json.load(open(capf, encoding='utf-8'))
            caps, titles = cj['captions'], cj.get('titles', [])
            if only:
                son = kaydir + bolum_sure

                def _kes(xs):
                    r = []
                    for it in xs:
                        if it['t1'] <= kaydir or it['t0'] >= son:
                            continue          # bu bolumde gorunmuyor
                        y = dict(it)
                        y['t0'] = max(0.0, it['t0'] - kaydir)
                        y['t1'] = min(bolum_sure, it['t1'] - kaydir)
                        r.append(y)
                    return r
                caps, titles = _kes(caps), _kes(titles)
                print('altyazi: bolume dusen %d satir, %d baslik'
                      % (len(caps), len(titles)))
            vw, vh = res_of(cur) if not a.dry_run else (1080, 1920)
            ass = os.path.join(work, 'altyazi.ass')
            n, fs, tfs = write_ass(caps, titles, ass, vw, vh)
            print('altyazi+baslik: %d satir -> %s  (%dx%d, punto %d/%d)'
                  % (n, ass, vw, vh, fs, tfs))
            vf.append("subtitles='%s'" % ass)

    cmd = ['ffmpeg', '-v', 'error', '-y', '-i', cur]
    if a.audio:
        # ses filmin tamamina gore uretildi; bolum kendi araligini alir
        if only and (kaydir > 0 or bolum_sure > 0):
            cmd += ['-ss', '%.3f' % kaydir, '-t', '%.3f' % bolum_sure]
        cmd += ['-i', a.audio]
    if vf:
        cmd += ['-vf', ','.join(vf)]
    if a.fps:
        cmd += ['-r', str(a.fps)]
    cmd += ['-pix_fmt', 'yuv420p', '-c:v', 'libx264', '-crf', '16', '-preset', 'medium']
    if a.audio:
        # sosyal medya icin algilanan ses duzeyi normalizasyonu
        cmd += ['-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-ar', '48000', '-c:a', 'aac', '-b:a', '192k',
                '-shortest']
    cmd += [a.out]
    sh(cmd, a.dry_run)

    if not a.dry_run:
        print('\nbitti: %s (%.2f s)' % (a.out, dur_of(a.out)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
