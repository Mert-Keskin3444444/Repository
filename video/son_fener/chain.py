#!/usr/bin/env python3
"""SON FENER - zincirleme uretim surucusu (pod uzerinde calisir).

Her planin ILK klibi T2V ile uretilir; ayni planin sonraki klipleri bir onceki
klibin SON KARESINDEN I2V ile uretilir. Plan degisince zincir sifirlanir, cunku
orada zaten kesme var. Boylece Pit, fener ve ada bir plan boyunca ayni kalir.

Kullanim (pod icinde):
    python3 chain.py --prompts prompts.json --out /workspace/out
    python3 chain.py --prompts prompts.json --out /workspace/out --only s1,s2,s3
    python3 chain.py --prompts prompts.json --out /workspace/out --dry-run

Yarida kalirsa tekrar calistirilabilir: var olan klipler atlanir.
"""
import argparse, json, os, subprocess, sys, time

VIDEO = os.environ.get('VIDEO_CMD', '/workspace/envs/video/bin/python /workspace/video/generate.py')


def run(cmd, dry):
    print('$ ' + ' '.join(cmd), flush=True)
    if dry:
        return 0
    t0 = time.time()
    p = subprocess.run(cmd)
    print('   -> cikis %d, %.1f sn' % (p.returncode, time.time() - t0), flush=True)
    return p.returncode


def last_frame(clip, png, dry):
    """Klibin son karesini PNG olarak cikarir (I2V girdisi)."""
    cmd = ['ffmpeg', '-v', 'error', '-y', '-sseof', '-0.2', '-i', clip,
           '-update', '1', '-q:v', '2', png]
    if run(cmd, dry) != 0 or (not dry and not os.path.exists(png)):
        # -sseof kisa kliplerde bos donebilir; yedek olarak tum kareler ayni
        # dosyaya yazilir (-update 1 ustune yazar), geriye SON kare kalir.
        run(['ffmpeg', '-v', 'error', '-y', '-i', clip, '-vsync', '0',
             '-update', '1', '-q:v', '2', png], dry)
    return png



HIZ_IPUCU = (' The motion is continuous and plays at natural real-time speed, '
             'never slow motion, never a frozen still.')


def generate(a, c, prompt, seed, first, prev_clip, base, extra):
    """Tek bir uretim kosusu. Basarili olursa klibin yolunu, yoksa None doner."""
    dst = os.path.join(a.out, c['id'] + '.mp4')
    before = set() if a.dry_run else {f for f in os.listdir(a.out) if f.endswith('.mp4')}
    cmd = list(base) + ['--prompt', prompt, '--dikey', '--resolution', '1080p',
                        '--seed', str(seed), '--negatif-turu', 'karakter', '--out', a.out]
    if first:
        cmd += ['--model', a.model_t2v]
        print('\n--- %s  [T2V, %s plani basliyor]' % (c['id'], c['shot']), flush=True)
    else:
        png = os.path.join(a.out, c['id'] + '_in.png')
        last_frame(prev_clip, png, a.dry_run)
        cmd += ['--model', a.model_i2v, '--image', png]
        print('\n--- %s  [I2V, zincir: %s]' % (c['id'], os.path.basename(prev_clip)), flush=True)
    cmd += extra

    if run(cmd, a.dry_run) != 0:
        print('! %s uretilemedi' % c['id'], flush=True)
        return None
    if a.dry_run:
        return dst
    if not os.path.exists(dst):
        new = [f for f in os.listdir(a.out) if f.endswith('.mp4') and f not in before]
        new.sort(key=lambda f: ('1080p60' not in f, -os.path.getmtime(os.path.join(a.out, f))))
        if not new:
            print('! %s: cikti dosyasi bulunamadi' % c['id'], flush=True)
            return None
        os.rename(os.path.join(a.out, new[0]), dst)
        print('   adlandirildi: %s -> %s' % (new[0], c['id'] + '.mp4'), flush=True)
        for f in new[1:]:
            os.rename(os.path.join(a.out, f), os.path.join(a.out, c['id'] + '_' + f))
    return dst


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--prompts', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--only', default='', help='virgulle plan listesi, or. s1,s2')
    ap.add_argument('--model-t2v', default='wan14b')
    ap.add_argument('--model-i2v', default='wan14b-i2v')
    ap.add_argument('--extra', default='', help='generate.py ye eklenecek ek bayraklar')
    ap.add_argument('--qc', default='', help='qc.py yolu; verilirse her klip denetlenir')
    ap.add_argument('--retry', type=int, default=1,
                    help='denetimden kalan klip kac kez yeniden uretilsin (varsayilan 1)')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    qc = None
    if a.qc:
        sys.path.insert(0, os.path.dirname(os.path.abspath(a.qc)))
        try:
            import qc as qc
        except Exception as e:
            print('! qc yuklenemedi (%s), denetimsiz devam ediliyor' % e, flush=True)

    clips = json.load(open(a.prompts))
    only = [x.strip() for x in a.only.split(',') if x.strip()]
    if only:
        clips = [c for c in clips if c['shot'] in only]
    os.makedirs(a.out, exist_ok=True)
    base = VIDEO.split()
    extra = a.extra.split()
    log = open(os.path.join(a.out, 'qc.jsonl'), 'a', encoding='utf-8')

    done = failed = fixed = 0
    prev_shot = prev_clip = None
    for c in clips:
        dst = os.path.join(a.out, c['id'] + '.mp4')
        if os.path.exists(dst):
            print('= %s zaten var, atlaniyor' % c['id'], flush=True)
            prev_shot, prev_clip = c['shot'], dst
            continue

        first = (c['shot'] != prev_shot or prev_clip is None
                 or not (a.dry_run or os.path.exists(prev_clip)))
        # Yavas cekime karsi BASTAN onlem: hiz ipucu yalnizca 2. denemede
        # degil, ilk uretimde ve her klipte promptun sonunda duruyor.
        prompt, seed, got = c['prompt'] + HIZ_IPUCU, c['seed'], None

        for attempt in range(a.retry + 1):
            got = generate(a, c, prompt, seed, first, prev_clip, base, extra)
            if got is None or qc is None or a.dry_run:
                break
            r = qc.check(got, c['id'])
            r['attempt'] = attempt
            log.write(json.dumps(r, ensure_ascii=False) + '\n')
            log.flush()
            qc.report(r)
            if r['ok'] or attempt == a.retry:
                if not r['ok']:
                    print('   ! %s denetimden kaldi, %d deneme sonunda birakildi'
                          % (c['id'], attempt + 1), flush=True)
                    failed += 1
                break
            # yeniden uret: tohumu degistir (hiz ipucu zaten promptta)
            yavas = any('YAVAS' in i or 'DONUK' in i or 'TEKRAR EDEN' in i for i in r['issues'])
            seed += 1000   # hiz ipucu zaten ilk denemeden beri promptta
            os.rename(got, got + '.red%d' % attempt)
            print('   ~ %s yeniden uretiliyor (tohum %d%s)'
                  % (c['id'], seed, ', yavas cekim' if yavas else ''), flush=True)
            fixed += 1

        if got is None:
            print('! %s atlandi, zincir bu planda kirildi' % c['id'], flush=True)
            prev_shot, prev_clip = None, None
            continue
        done += 1
        prev_shot, prev_clip = c['shot'], got

    log.close()
    print('\nbitti: %d klip uretildi, %d yeniden uretim, %d klip denetimden kalamadi'
          % (done, fixed, failed), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
