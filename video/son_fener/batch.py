#!/usr/bin/env python3
"""SON FENER - asamali toplu uretim surucusu (pod uzerinde calisir).

chain.py her klip icin generate.py'yi bastan baslatiyordu; bu da klip basina
~251 sn model yukleme demekti (131 klip = ~9 saat sadece yukleme). Bu surucu
generate.py'yi kutuphane gibi kullanir ve modeli SURECTE bir kez yukler.

Asamalar:
  A) Her planin ILK klibi T2V (wan14b) ile uretilir  -> 1 model yuklemesi
  B) Sonraki klipler, ayni planin bir onceki klibinin son karesinden I2V
     (wan14b-i2v) ile uretilir. Planlar birbirinden bagimsiz oldugu icin
     "her planin 2. klibi", sonra "her planin 3. klibi" seklinde turlar
     halinde gidilir -> yine tek model yuklemesi.

Toplam 2 model yuklemesi. Buyutme (1080p60) varsayilan olarak ERTELENIR;
--buyut ile uretim bitince ayri bir asamada toplu yapilir.

Kullanim:
    python3 batch.py --prompts prompts.json --out /workspace/out \
        --only s1,s2,s3,s4 --derle --qc qc.py
"""
import argparse, collections, gc, json, os, subprocess, sys, time, types

# Parcalanmayi azaltir, sayisal sonucu etkilemez
os.environ.setdefault('PYTORCH_CUDA_ALLOC_CONF', 'expandable_segments:True')

VIDEO_DIR = os.environ.get('VIDEO_DIR', '/workspace/video')


def mkargs(**kw):
    """generate.py'nin argparse ad alanini birebir taklit eder."""
    a = types.SimpleNamespace(
        prompt='', sablon='', ek='', negatif_turu='', dikey=False, liste=False,
        negative='', model='auto', resolution='720p', frames=0, steps=0,
        guidance=0.0, seed=42, kalite_lora='', kalite_scale=0.0, fast=True,
        i2v_720p=False, hd60=False, hd60s=False, maks=False, akici=False,
        image='', ilk_kare=False, ilk_kare_prompt='', gelistir=False,
        gelistir_llm=False, sage=False, derle=False, yerlesim='offload',
        fp8=False, vae='tam', karo='oto', degisken_cfg=False, sinir_orani=0.0,
        turbo=False, toplu='', out='outputs')
    for k, v in kw.items():
        setattr(a, k, v)
    return a


def son_kare(clip, png):
    """Klibin son karesini PNG olarak cikarir (I2V girdisi)."""
    r = subprocess.run(['ffmpeg', '-v', 'error', '-y', '-sseof', '-0.2', '-i', clip,
                        '-update', '1', '-q:v', '2', png])
    if r.returncode != 0 or not os.path.exists(png):
        # yedek: klibi ters cevirip ilk kareyi al = gercek son kare
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', clip,
                        '-vf', 'reverse', '-frames:v', '1', '-q:v', '2', png])
    return png if os.path.exists(png) else None


SURELER = []   # (klip_id, saniye) - kural 5: kiyas ve kanit
NEGATIF_KARAKTER = ''   # main() icinde motorun hazir 'karakter' setinden doldurulur

HIZ_IPUCU = (' The motion is continuous and plays at natural real-time speed, '
             'never slow motion, never a frozen still.')


def uret(gen, model_key, c, a, prompt, seed, image, log, qc, retry):
    """Tek klip uretir, denetler, gerekirse yeniden uretir. Klip yolunu doner."""
    dst = os.path.join(a.out, c['id'] + '.mp4')
    frames = max(5, int(round(c['dur'] * 16)) + 1)
    # prompts.json klip basina negatif tasir; yoksa 'karakter' hazir setine dus
    # (eski chain.py --negatif-turu karakter veriyordu). uret_ve_kaydet yalnizca
    # args.negative'i okur, negatif_turu'nu main() cozuyor, o yuzden burada
    # hazir seti elle acmak gerekiyor.
    neg = c.get('negative') or NEGATIF_KARAKTER
    # Yavas cekime karsi BASTAN onlem: hiz ipucu yalnizca 2. denemede degil,
    # ilk uretimde ve her klipte promptun sonunda duruyor. Negatif promptta
    # zaten 'slow motion, sluggish motion, frozen frame, static image' var.
    if HIZ_IPUCU not in prompt:
        prompt += HIZ_IPUCU
    for attempt in range(retry + 1):
        args = mkargs(prompt=prompt, negative=neg, dikey=True,
                      negatif_turu='karakter',
                      resolution=a.resolution, frames=frames, seed=seed, out=a.out,
                      derle=a.derle, sage=a.sage, vae=a.vae,
                      yerlesim=(a.yerlesim_i2v if 'i2v' in model_key else a.yerlesim),
                      image=image or '', model=model_key)
        t0 = time.time()
        try:
            path = gen.uret_ve_kaydet(model_key, args)
        except Exception as e:
            print('! %s uretilemedi: %s' % (c['id'], e), flush=True)
            return None
        sn = time.time() - t0
        SURELER.append((c['id'], sn))
        print('   -> %s (%.0f sn)' % (os.path.basename(path), sn), flush=True)
        if os.path.exists(dst):
            os.remove(dst)
        os.rename(path, dst)

        if qc is None:
            return dst
        # 480p'de gercek boyut alan uydurmayla cikar (ornegin 480x832 degil
        # 496x816 olabilir), o yuzden beklenen cozunurlugu ILK uretilen klipten
        # sabitliyoruz. Dikeylik kontrolu qc.py'de ayrica duruyor.
        if os.environ.get('QC_RES_PINNED') != model_key:
            try:
                wh = subprocess.run(
                    ['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                     '-show_entries', 'stream=width,height', '-of', 'csv=p=0:s=x', dst],
                    capture_output=True, text=True).stdout.strip()
                if 'x' in wh:
                    os.environ['QC_RES'] = wh
                    os.environ['QC_RES_PINNED'] = model_key
                    print('   [i] denetim cozunurlugu %s icin sabitlendi: %s'
                          % (model_key, wh), flush=True)
            except Exception as e:
                print('   ! cozunurluk sabitlenemedi (%s)' % e, flush=True)
        r = qc.check(dst, c['id'])
        r['attempt'] = attempt
        r['asama'] = 'AB-ham'
        log.write(json.dumps(r, ensure_ascii=False) + '\n')
        log.flush()
        qc.report(r)
        if r['ok'] or attempt == retry:
            if not r['ok']:
                print('   ! %s denetimden kaldi, %d denemede birakildi'
                      % (c['id'], attempt + 1), flush=True)
            return dst
        yavas = any('YAVAS' in i or 'DONUK' in i or 'TEKRAR EDEN' in i for i in r['issues'])
        seed += 1000
        # hiz ipucu zaten ilk denemeden beri promptta
        os.rename(dst, dst + '.red%d' % attempt)
        print('   ~ %s yeniden uretiliyor (tohum %d%s)'
              % (c['id'], seed, ', hiz ipucu' if yavas else ''), flush=True)
    return dst


def kuru_plan(a, planlar, enfazla):
    """--dry-run: uretim yapmadan plani yazdirir."""
    ref = bool(a.ref_kare)
    a_model = a.model_i2v if ref else a.model_t2v
    print('=== KURU CALISMA (hicbir sey uretilmez) ===')
    print('cikti klasoru : %s' % a.out)
    print('plan sayisi   : %d, en uzun plan %d klip' % (len(planlar), enfazla))
    print('cozunurluk    : %s (QC_RES=%s)'
          % (a.resolution, os.environ.get('QC_RES')))
    print('Asama A modeli: %s%s'
          % (a_model, ' <- %s' % a.ref_kare if ref else ' (T2V, metinden)'))
    if ref and not os.path.exists(a.ref_kare):
        print('! referans kare bulunamadi: %s' % a.ref_kare)
    print('Asama B modeli: %s (plan ici zincir)' % a.model_i2v)
    print('Asama C       : %s' % ('1080p60 buyutme acik' if a.buyut else 'kapali'))
    toplam = 0
    for shot, cs in planlar.items():
        for i, c in enumerate(cs):
            toplam += 1
            var = os.path.exists(os.path.join(a.out, c['id'] + '.mp4'))
            if i == 0:
                kaynak = a.ref_kare if ref else '(metin)'
                asama = 'A'
            else:
                kaynak = cs[i - 1]['id'] + '.mp4 son karesi'
                asama = 'B tur %d' % i
            print('  %-8s asama %-8s tohum %-6s %s%s'
                  % (c['id'], asama, c['seed'], kaynak,
                     '   [zaten var, atlanir]' if var else ''))
    print('toplam %d klip' % toplam)
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--prompts', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--only', default='', help='virgulle plan listesi, or. s1,s2')
    ap.add_argument('--model-t2v', default='wan14b')
    ap.add_argument('--model-i2v', default='wan14b-i2v')
    ap.add_argument('--qc', default='')
    ap.add_argument('--retry', type=int, default=1)
    ap.add_argument('--derle', action='store_true')
    ap.add_argument('--sage', action='store_true')
    ap.add_argument('--yerlesim', default='gpu',
                    help='T2V yerlesimi (A40 icin gpu)')
    ap.add_argument('--yerlesim-i2v', dest='yerlesim_i2v', default='auto',
                    help="I2V yerlesimi. I2V'de goruntu kodlayicisi da var, "
                         "hepsi GPU'da kalirsa A40'in 44 GB'i yetmiyor (olculdu: OOM).")
    ap.add_argument('--vae', default='bf16')
    ap.add_argument('--resolution', default='480p', choices=['480p', '720p'],
                    help="uretim cozunurlugu. I2V agirligi (Wan2.1-I2V-14B-480P) "
                         "480p'de egitildi; 480p hem daha hizli hem agirligin "
                         "kendi cozunurlugu. Buyutme Asama C'de yapilir.")
    ap.add_argument('--ref-kare', dest='ref_kare', default='',
                    help='Asama A icin referans kare (PNG). Verilirse planlarin '
                         'ILK klibi de T2V yerine bu kareden I2V ile uretilir. '
                         'DIKKAT: Wan I2V\'de baslangic karesi KADRAJI belirler, '
                         'karakter referansi gibi davranmaz -- plan kompozisyonu '
                         'bu kareden devam eder.')
    ap.add_argument('--dry-run', dest='dry_run', action='store_true',
                    help='Hicbir sey uretmez: plani (hangi klip, hangi asama, '
                         'hangi model, hangi referans/zincir karesi) yazdirip '
                         'cikar. Model yuklenmez, GPU kullanilmaz.')
    ap.add_argument('--buyut', action='store_true',
                    help='uretim bitince 1080p60 buyutmeyi de calistir')
    a = ap.parse_args()
    # os.chdir(VIDEO_DIR) yapilacagi icin gorece yollar sessizce baska yere duser
    a.out = os.path.abspath(a.out)
    a.prompts = os.path.abspath(a.prompts)
    if a.qc:
        a.qc = os.path.abspath(a.qc)

    # Uretim asamasinda klipler ham 720x1280; buyutme Asama C'de. qc.py'ye
    # denetim cozunurlugunu soyle, yoksa her klibi hatali sayar.
    # 480p dikey cikti gercekte 464x832 oluyor: i2v_size alan uydurmasi yapip
    # 16'ya yuvarliyor, 480x832 degil. Yine de asil guvence asagisi: beklenen
    # cozunurluk ILK uretilen klipten ffprobe ile sabitleniyor.
    os.environ.setdefault('QC_RES', '464x832' if a.resolution == '480p' else '720x1280')

    qc = None
    if a.qc:
        sys.path.insert(0, os.path.dirname(os.path.abspath(a.qc)))
        try:
            import qc as qc
        except Exception as e:
            print('! qc yuklenemedi (%s), denetimsiz devam' % e, flush=True)

    clips = json.load(open(a.prompts, encoding='utf-8'))
    only = [x.strip() for x in a.only.split(',') if x.strip()]
    if only:
        clips = [c for c in clips if c['shot'] in only]
    os.makedirs(a.out, exist_ok=True)

    planlar = collections.OrderedDict()
    for c in clips:
        planlar.setdefault(c['shot'], []).append(c)
    if not planlar:
        print('! --only "%s" ile eslesen plan yok; prompts.json icindeki plan '
              'adlarini kontrol edin.' % a.only, flush=True)
        return 1
    for v in planlar.values():
        v.sort(key=lambda c: c['part'])
    enfazla = max(len(v) for v in planlar.values())

    if a.dry_run:
        return kuru_plan(a, planlar, enfazla)

    sys.path.insert(0, VIDEO_DIR)
    os.chdir(VIDEO_DIR)          # generate.py promptlar/ gibi gorece yollar kullanir
    import generate as gen
    import torch

    # Kayipsiz CUDA ayarlari. TF32 yalnizca fp32 matmul'u etkiler (model zaten
    # bf16), cudnn.benchmark ise sadece cekirdek secimini onbellege alir;
    # ikisi de uretimin sayisal sonucunu bozmaz.
    torch.backends.cuda.matmul.allow_tf32 = True
    torch.backends.cudnn.allow_tf32 = True
    torch.backends.cudnn.benchmark = True
    print('[+] kayipsiz ayarlar: TF32 acik, cudnn.benchmark acik, dikkat=SDPA',
          flush=True)

    global NEGATIF_KARAKTER
    try:
        NEGATIF_KARAKTER = gen.sablon_yukle()['negatifler']['karakter']
    except Exception as e:
        print('! hazir karakter negatifi okunamadi (%s)' % e, flush=True)

    log = open(os.path.join(a.out, 'qc.jsonl'), 'a', encoding='utf-8')
    t_hepsi = time.time()
    uretilen, atlanan = [], 0

    # --- Asama A: her planin ilk klibi ---
    # Varsayilan T2V. --ref-kare verilirse ilk klipler de I2V ile o kareden
    # baslar: olculdu ki ayni karakter metniyle T2V her plani sifirdan cizip
    # Pit'i yeniden icat ediyor (3 klip = 3 farkli uzuv rengi), plan ICINDEKI
    # tutarliligi ise zaten I2V zinciri sagliyor.  Bedeli kompozisyon:
    # baslangic karesi kadraji belirledigi icin plan o kareden devam eder.
    asama_a_i2v = bool(a.ref_kare)
    if asama_a_i2v and not os.path.exists(a.ref_kare):
        print('! referans kare bulunamadi: %s' % a.ref_kare, flush=True)
        return 1
    a_model = a.model_i2v if asama_a_i2v else a.model_t2v
    print('\n===== ASAMA A: %d plan, %s (%s) ====='
          % (len(planlar), 'I2V <- referans kare' if asama_a_i2v else 'T2V',
             a_model), flush=True)
    if asama_a_i2v:
        print('[i] Referans kare: %s' % a.ref_kare, flush=True)
    print('[i] Not: generate.py T2V yolunda cozunurlugu 1280x720 olarak sabit tutuyor '
          '(--resolution yalnizca I2V yolunda i2v_size uzerinden etkili). Yani Asama A '
          '720x1280, Asama B %s cikar; ikisi de Asama C de 1080x1920 e esitlenir.'
          % a.resolution, flush=True)
    for shot, cs in planlar.items():
        c = cs[0]
        dst = os.path.join(a.out, c['id'] + '.mp4')
        if os.path.exists(dst):
            print('= %s zaten var' % c['id'], flush=True)
            atlanan += 1
            continue
        print('\n--- %s [%s]' % (c['id'], 'I2V-ref' if asama_a_i2v else 'T2V'),
              flush=True)
        if uret(gen, a_model, c, a, c['prompt'], c['seed'],
                a.ref_kare if asama_a_i2v else None, log, qc, a.retry):
            uretilen.append(c['id'])

    # --- Asama B: zincir turlari, I2V ---
    # T2V agirligini VRAM'den birak. generate.py:373 de yeni modeli onbellege
    # koymadan once _YUKLU.clear() cagiriyor, ama bunu pipe tamamen kurulduktan
    # SONRA yapiyor; yani burada temizlemezsek Asama B'nin ilk yuklemesinde iki
    # 14B model birden VRAM'de olur (~28+28 GB) ve A40'in 46 GB'inda OOM gelir.
    if a_model != a.model_i2v:
        gen._YUKLU.clear()
        if a.derle:
            # torch.compile acikken Dynamo/Inductor derlenmis grafi kendi global
            # onbelleginde tutuyor, transformer'a referans kaliyor; sozluk
            # temizligi tek basina yetmez.
            import torch._dynamo
            torch._dynamo.reset()
        gc.collect(); torch.cuda.empty_cache()
    else:
        # Asama A zaten I2V ile calisti: ayni agirlik, bosaltip yeniden
        # yuklemenin anlami yok (~250 sn kazanc).
        print('[i] Asama A da I2V idi, model VRAM de kaliyor', flush=True)
    print('[i] Asama A sonrasi VRAM: %.1f GB ayrilmis, %.1f GB havuz'
          % (torch.cuda.memory_allocated() / 2**30,
             torch.cuda.memory_reserved() / 2**30), flush=True)

    for tur in range(1, enfazla):
        isler = [(s, cs[tur]) for s, cs in planlar.items() if len(cs) > tur]
        if not isler:
            continue
        print('\n===== ASAMA B tur %d: %d klip, I2V (%s) ====='
              % (tur, len(isler), a.model_i2v), flush=True)
        for shot, c in isler:
            dst = os.path.join(a.out, c['id'] + '.mp4')
            if os.path.exists(dst):
                print('= %s zaten var' % c['id'], flush=True)
                atlanan += 1
                continue
            onceki = os.path.join(a.out, planlar[shot][tur - 1]['id'] + '.mp4')
            if not os.path.exists(onceki):
                print('! %s atlandi: onceki klip (%s) yok'
                      % (c['id'], os.path.basename(onceki)), flush=True)
                continue
            png = son_kare(onceki, os.path.join(a.out, c['id'] + '_in.png'))
            if not png:
                print('! %s atlandi: son kare cikarilamadi' % c['id'], flush=True)
                continue
            print('\n--- %s [I2V <- %s]' % (c['id'], os.path.basename(onceki)), flush=True)
            if uret(gen, a.model_i2v, c, a, c['prompt'], c['seed'], png, log, qc, a.retry):
                uretilen.append(c['id'])

    log.close()
    print('\n[=] uretim bitti: %d yeni, %d atlandi, %.0f dk'
          % (len(uretilen), atlanan, (time.time() - t_hepsi) / 60), flush=True)
    if SURELER:
        ort = sum(s for _, s in SURELER) / len(SURELER)
        print('\n--- kural 5: klip basina sure ---', flush=True)
        for cid, s in SURELER:
            print('    %-8s %6.0f sn' % (cid, s), flush=True)
        print('    ORTALAMA %.0f sn/klip  (yukleme haric)' % ort, flush=True)
        print('    131 klip tahmini: %.1f saat (2 model yuklemesi dahil)'
              % ((131 * ort + 2 * 251) / 3600), flush=True)

    # --- Asama C: buyutme ---
    if a.buyut:
        # hd60.py RealESRGAN + RIFE'i ayri surecte acar; I2V agirligi hala
        # VRAM'deyse o surec OOM alir.
        gen._YUKLU.clear()
        if a.derle:
            import torch._dynamo
            torch._dynamo.reset()
        gc.collect(); torch.cuda.empty_cache()
        print('[i] Asama C oncesi VRAM: %.1f GB ayrilmis, %.1f GB havuz'
              % (torch.cuda.memory_allocated() / 2**30,
                 torch.cuda.memory_reserved() / 2**30), flush=True)
        hd = os.path.join(VIDEO_DIR, 'hd60.py')
        if not os.path.exists(hd):
            hd = os.path.join(VIDEO_DIR, 'runpod', 'hd60.py')
        if not os.path.exists(hd):
            print('! hd60.py bulunamadi (%s), Asama C atlandi; ham klipler duruyor'
                  % VIDEO_DIR, flush=True)
            hepsi = []
        else:
            hepsi = [c['id'] for cs in planlar.values() for c in cs]
            print('\n===== ASAMA C: %d klip 1080p60 buyutme ====='
                  % len(hepsi), flush=True)
        for cid in hepsi:
            src = os.path.join(a.out, cid + '.mp4')
            if not os.path.exists(src) or os.path.exists(os.path.join(a.out, cid + '_1080p60.mp4')):
                continue
            dst = os.path.join(a.out, cid + '_1080p60.mp4')
            t0 = time.time()
            r = subprocess.run([sys.executable, hd, '--video', src, '--out', dst,
                                '--upscaler', 'esrgan'], check=False)
            if r.returncode != 0 or not os.path.exists(dst):
                print('   ! %s BUYUTULEMEDI (hd60.py cikis kodu %d), ham klip '
                      'duruyor' % (cid, r.returncode), flush=True)
                continue
            print('   %s buyutuldu (%.0f sn)' % (cid, time.time() - t0), flush=True)
            if qc is not None and os.path.exists(dst):
                os.environ['QC_RES'] = '1080x1920'
                r = qc.check(dst, cid)
                r['asama'] = 'C-buyutme'
                with open(os.path.join(a.out, 'qc.jsonl'), 'a', encoding='utf-8') as f:
                    f.write(json.dumps(r, ensure_ascii=False) + '\n')
                qc.report(r)

    print('\n[✓] hepsi bitti (%.0f dk toplam)' % ((time.time() - t_hepsi) / 60), flush=True)
    return 0


if __name__ == '__main__':
    sys.exit(main())
