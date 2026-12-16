#!/usr/bin/env python3
"""Son Fener klip denetimi.  Kullanim:  python3 qc.py <klip.mp4> [klip_id]

Teknik kontrol (ffprobe + kare ornekleme) yapar, bulgulari yazar ve
gorsel denetim icin bir contact sheet uretir: <klip>.sheet.jpg
Pahali degildir: 24 kare orneklenir, 320px genislige kuculturulur.
"""
import json, os, subprocess, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
def _prompts_yolu():
    """prompts.json qc.py ile ayni klasorde (repo) ya da ../ai/ altinda
    (paylasilan proje klasoru) olabilir; ikisini de dene."""
    for c in (os.path.join(HERE, 'prompts.json'),
              os.path.join(HERE, '..', 'ai', 'prompts.json')):
        if os.path.exists(c):
            return c
    return os.environ.get('QC_PROMPTS', '')


PROMPTS = _prompts_yolu()
NS = 24          # ornek kare sayisi
TW = 320         # ornek genisligi


def probe(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
                        'stream=width,height,avg_frame_rate,nb_frames,codec_name,pix_fmt',
                        '-show_entries', 'format=duration', '-of', 'json', path],
                       capture_output=True, text=True, check=True)
    j = json.loads(r.stdout)
    s = j['streams'][0]
    num, den = (s['avg_frame_rate'].split('/') + ['1'])[:2]
    s['fps'] = float(num) / float(den) if float(den) else 0.0
    s['duration'] = float(j['format']['duration'])
    r2 = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0',
                         '-show_entries', 'stream=codec_name', '-of', 'csv=p=0', path],
                        capture_output=True, text=True)
    s['audio'] = r2.stdout.strip() or None
    return s


GRID = 12.0      # hareket olcumu icin saniyede kac kare orneklenir

# --- yavas cekim esikleri -------------------------------------------------
# GERCEK Wan klibi uzerinde kalibre edildi (720x1280, 81 kare, 16 fps; ayni
# klip setpts ile yavaslatilip olculdu, olcum qc.py nin kendi metrigiyle):
#   1.0x (normal) mps=4.04 | 1.5x 2.93 | 2.0x 2.38 | 2.5x 1.91 | 3.0x 1.59 | 5.0x 0.96
# Eski 1.0 esigi ancak 5 kat yavasi yakaliyordu, 2-3 kat yavas klipler
# siziyordu.  MPS_RED=1.8 ~2.6 kat ve uzerini otomatik reddeder;
# MPS_SUPHE=2.9 ~1.4 kattan itibaren gozle denetime isaret birakir.
# Yeniden uretim ~6-7 dk GPU oldugu icin red esigi bilerek bandin ustunde degil.
MPS_RED = 1.8       # kesin hata: otomatik yeniden uretim
MPS_SUPHE = 2.9     # suphe: rapor edilir, yeniden uretim tetiklemez
MPS_NORMAL = 4.0    # kalibrasyondaki saglikli klip degeri (mesajlarda referans)

# --- saniye bazinda taban ------------------------------------------------
# Klip ORTALAMASI olu bir acilisi ya da sonda sonen hareketi gizliyor.
# Bolum 1'in gercek klipleri, ayni metrikle 1 s'lik pencerelerde (0.5 s kayan):
#   s1_01 (yeni)  mps 4.79  pencereler 2.46 2.45 2.57 2.97 3.24 3.70 6.82 9.48 8.88
#   s1_01 (eski)  mps 9.81  en dusuk 7.86   |  s2_01 mps 7.85  en dusuk 5.24
#   s3_01         mps 6.85  en dusuk 5.53   |  s4_01 mps 4.89  en dusuk 2.00
# s4_01 ortalamasiyla geciyor ama hareketi 8.70'ten 2.00'a dusuyor: mert'in
# "ikinci yarida sonup sabitlesiyor" dedigi hata tam olarak bu ve ortalama
# metrik onu hic gormuyor.  Saglikli kliplerin en dusuk penceresi 5.24-7.86,
# bozuk olanlarinki 2.00-2.45; esikler bu araliga gore ve ihtiyatli secildi.
PENCERE_SN = 1.0    # pencere uzunlugu (saniye)
PENCERE_RED = 2.1   # bir tam saniye bunun altindaysa: kesin hata
PENCERE_SUPHE = 2.9  # bir tam saniye bunun altindaysa: uyari
# Sonda sonme: son saniye ilk saniyenin bu oraninin altina duserse uyari.
SONME_ORANI = 0.40


def read(path, w, h, fps=None):
    """Kareleri kucultulmus okur. fps verilirse o hizda yeniden orneklenir,
    boylece hareket container fps'inden bagimsiz, ZAMAN basina olculur."""
    th = max(2, int(round(TW * h / w)) // 2 * 2)
    vf = 'scale=%d:%d' % (TW, th)
    if fps:
        vf = 'fps=%g,' % fps + vf
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', vf,
                        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True)
    buf = np.frombuffer(r.stdout, dtype=np.uint8)
    fsz = TW * th * 3
    nf = len(buf) // fsz
    if nf == 0:
        return None, th, 0
    return buf[:nf * fsz].reshape(nf, th, TW, 3), th, nf


def frames(path, w, h, n=NS):
    """Ornek kareleri ve okunan HAM tamponu birlikte doner; boylece check()
    ayni videoyu ikinci kez bastan sona decode etmek zorunda kalmaz."""
    buf, th, nf = read(path, w, h)
    if buf is None:
        return None, th, 0, None
    idx = np.unique(np.linspace(0, nf - 1, min(n, nf)).astype(int))
    return buf[idx], th, nf, buf


def expected(cid):
    if not os.path.exists(PROMPTS):
        return None
    for c in json.load(open(PROMPTS)):
        if c['id'] == cid:
            return c
    return None


def check(path, cid):
    """Klibi denetler. Doner: dict(ok=bool, issues=[...], notes=[...], info={...}).
    pipeline/chain bu sonuca bakip otomatik yeniden uretim karari verebilir."""
    s = probe(path)
    exp = expected(cid)
    out = []     # kesin hata: yeniden uretim gerektirir
    warn = []    # suphe: gozle bakilmali, otomatik yeniden uretim tetiklemez
    ok = []
    met = {}

    bw, bh = (int(x) for x in os.environ.get('QC_RES', '1080x1920').split('x'))
    if (s['width'], s['height']) != (bw, bh):
        out.append('COZUNURLUK: %dx%d, beklenen %dx%d (9:16 dikey)'
                   % (s['width'], s['height'], bw, bh))
    else:
        ok.append('cozunurluk %dx%d' % (bw, bh))
    if s['width'] > s['height']:
        out.append('YATAY VIDEO: dikey olmali')
    if exp:
        d = exp['dur']
        if abs(s['duration'] - d) > 0.35:
            warn.append('SURE: %.2f s, kurguda gereken %.2f s -> ffmpeg -t %.2f ile kirp'
                        % (s['duration'], d, d))
        else:
            ok.append('sure %.2f s plana uygun' % s['duration'])

    fr, th, nf, ham = frames(path, s['width'], s['height'])
    if fr is None:
        out.append('KARE OKUNAMADI: dosya bozuk ya da bos')
        return dict(id=cid, path=path, ok=False, issues=out, warnings=warn, notes=ok,
                    info=dict(codec=s['codec_name'], pix_fmt=s['pix_fmt'], audio=s['audio']),
                    metrics=met, sheet=None)
    g = fr.mean(axis=3).astype(np.float32)          # (n, h, w) gri
    lum = g.mean(axis=(1, 2))
    diff = np.abs(np.diff(g, axis=0)).mean(axis=(1, 2))

    if lum.min() < 8:
        out.append('SIYAH KARE: en karanlik ornek parlaklik %.1f/255 (kare ~%d)'
                   % (lum.min(), int(lum.argmin() / (len(lum) - 1) * nf)))
    if lum.max() > 245:
        out.append('YANMIS KARE: en parlak ornek %.1f/255' % lum.max())
    if len(diff) and diff.max() > 42:
        k = int(diff.argmax())
        out.append('SERT KESME/SAHNE DEGISIMI: ornek %d-%d arasi fark %.1f (T2V klibinde olmamali)'
                   % (k, k + 1, diff.max()))
    if len(diff) and diff.mean() < 1.2:
        out.append('DONUK GORUNTU: ortalama kare farki %.2f, hareket yok gibi' % diff.mean())
    # --- yavas cekim kontrolu ---------------------------------------------
    # Hareket, container fps'inden bagimsiz olarak ZAMAN basina olculur:
    # klip 12 fps'e yeniden orneklenip ardisik kareler karsilastirilir.
    # RIFE 60 fps interpolasyonu ardisik kareleri birbirine benzetir, bu yuzden
    # ham kare farkina bakmak yaniltir.
    gb, _, gn = read(path, s['width'], s['height'], fps=GRID)
    mps = 0.0
    dup = 0.0
    if gb is not None and gn > 2:
        gg = gb.mean(axis=3).astype(np.float32)
        gd = np.abs(np.diff(gg, axis=0)).mean(axis=(1, 2))
        mps = float(gd.mean())                       # 1/12 s basina ortalama hareket
        # ham kare farki: yukarida okunan tampon yeniden kullaniliyor
        if ham is not None and nf > 2:
            nd = np.abs(np.diff(ham.mean(axis=3).astype(np.float32), axis=0)).mean(axis=(1, 2))
            dup = float((nd < 0.25).mean())          # neredeyse ayni ardisik kare orani
        kat = MPS_NORMAL / mps if mps > 0.01 else 99.0   # kabaca kac kat yavas
        if mps < MPS_RED:
            out.append('YAVAS CEKIM / DURGUN: 1/12 s basina hareket %.2f, saglikli klipte ~%.1f '
                       '(yaklasik %.1f kat yavas). Klip normal hizda akmiyor; yeniden uretilmeli, '
                       'kurtarilacaksa ffmpeg setpts=%.2f*PTS ile hizlandirilabilir'
                       % (mps, MPS_NORMAL, kat, max(0.25, 1.0 / kat)))
        elif mps < MPS_SUPHE:
            warn.append('HAFIF YAVAS CEKIM SUPHESI: 1/12 s basina hareket %.2f, saglikli klipte ~%.1f '
                        '(yaklasik %.1f kat yavas). Sakin bir planda normal olabilir, sheet e bakip '
                        'karar ver; gercekten yavassa yeniden uretim ya da setpts=%.2f*PTS'
                        % (mps, MPS_NORMAL, kat, max(0.25, 1.0 / kat)))
        if dup > 0.92 and mps < MPS_RED:
            out.append('TEKRAR EDEN KARE: karelerin %%%d i bir oncekiyle neredeyse ayni '
                       've hareket de yok: klip gercekte donuk.' % (dup * 100))
        elif dup > 0.5:
            warn.append('TEKRAR EDEN KARE: karelerin %%%d i bir oncekiyle neredeyse ayni. '
                        'Yuksek fps interpolasyonunda bir olcude normaldir; '
                        'hareket degeri de dusukse sahte akicilik olabilir.' % (dup * 100))
        # --- saniye bazinda taban: ortalamanin arkasina saklanan olu anlar ---
        W = max(2, int(round(GRID * PENCERE_SN)))
        adim = max(1, W // 2)
        pencere = [(i / GRID, float(gd[i:i + W].mean()))
                   for i in range(0, len(gd) - W + 1, adim)]
        if pencere:
            t_min, v_min = min(pencere, key=lambda x: x[1])
            met['motion_min_window'] = round(v_min, 2)
            met['motion_min_window_t'] = round(t_min, 2)
            if v_min < PENCERE_RED:
                out.append('OLU SANIYE: %.1f-%.1f s arasi hareket %.2f (klip ortalamasi %.2f). '
                           'Bir tam saniye boyunca neredeyse hicbir sey olmuyor; ortalama '
                           'gecse de izleyici bunu donma olarak gorur, yeniden uretilmeli'
                           % (t_min, t_min + PENCERE_SN, v_min, mps))
            elif v_min < PENCERE_SUPHE:
                warn.append('DURGUN SANIYE: %.1f-%.1f s arasi hareket %.2f (klip ortalamasi %.2f). '
                            'Sakin bir plan icin normal olabilir, sheet e bakip karar ver'
                            % (t_min, t_min + PENCERE_SN, v_min, mps))
            ilk, son = pencere[0][1], pencere[-1][1]
            met['motion_first_window'] = round(ilk, 2)
            met['motion_last_window'] = round(son, 2)
            if ilk > 0.01 and son < ilk * SONME_ORANI:
                warn.append('HAREKET SONDA SONUYOR: ilk saniye %.2f, son saniye %.2f '
                            '(%%%d ine dusmus). Klip basta canli, sonda sabitleniyor'
                            % (ilk, son, son / ilk * 100))
        ok.append('zaman basina hareket %.2f, tekrar kare %%%d' % (mps, dup * 100))

    sat = (fr.max(axis=3).astype(np.float32) - fr.min(axis=3)).mean()
    if sat < 10:
        warn.append('RENKSIZ: ortalama doygunluk %.1f, gri/soluk gorunuyor' % sat)
    ok.append('parlaklik %.0f-%.0f, hareket %.1f, doygunluk %.0f'
              % (lum.min(), lum.max(), diff.mean() if len(diff) else 0, sat))

    cols = 6
    rows = int(np.ceil(len(fr) / cols))
    sheet = Image.new('RGB', (cols * TW, rows * th), (0, 0, 0))
    for i, f in enumerate(fr):
        sheet.paste(Image.fromarray(f), (i % cols * TW, i // cols * th))
    sp = os.path.splitext(path)[0] + '.sheet.jpg'
    sheet.save(sp, quality=88)
    # exec-pod stdout siniri 1 MiB; base64 ~1.37x buyutur, 600 KB ustu tasiyamaz
    q = 88
    while os.path.getsize(sp) > 600000 and q > 45:
        q -= 12
        sheet.save(sp, quality=q)

    met.update(lum_min=round(float(lum.min()), 1), lum_max=round(float(lum.max()), 1),
               motion_per_frame=round(float(diff.mean()) if len(diff) else 0.0, 2),
               motion_per_time=round(mps, 2), dup_ratio=round(dup, 3),
               saturation=round(float(sat), 1), frames=nf,
               duration=round(s['duration'], 2), fps=round(s['fps'], 3),
               width=s['width'], height=s['height'])
    return dict(id=cid, path=path, ok=not out, issues=out, warnings=warn, notes=ok,
                info=dict(codec=s['codec_name'], pix_fmt=s['pix_fmt'], audio=s['audio']),
                metrics=met, sheet=sp)


def report(r):
    print('== %s (%s)' % (r['id'], r['path']))
    m = r['metrics']
    if m:
        print('   %dx%d  %.3f fps  %.2f s  %s %s  ses: %s'
              % (m['width'], m['height'], m['fps'], m['duration'],
                 r['info'].get('codec'), r['info'].get('pix_fmt'), r['info'].get('audio')))
    if r['sheet']:
        print('   contact sheet: %s (%d kare, %d KB)'
              % (r['sheet'], m.get('frames', 0), os.path.getsize(r['sheet']) // 1024))
    for x in r['notes']:
        print('   + ' + x)
    for x in r.get('warnings', []):
        print('   ? ' + x)
    for x in r['issues']:
        print('   ! ' + x)
    if r['ok']:
        print('   TEKNIK KONTROL TEMIZ%s -- gorsel denetim icin sheet e bak'
              % (' (uyarilar var)' if r.get('warnings') else ''))


def main():
    args = [a for a in sys.argv[1:] if a != '--json']
    as_json = '--json' in sys.argv
    path = args[0]
    cid = args[1] if len(args) > 1 else os.path.splitext(os.path.basename(path))[0]
    r = check(path, cid)
    if as_json:
        print(json.dumps(r, ensure_ascii=False))
    else:
        report(r)
    return 0 if r['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
