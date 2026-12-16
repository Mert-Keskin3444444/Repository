#!/usr/bin/env python3
"""SON FENER anlatici sesi: TTS repliklerini altyazi penceresine oturtur,
fon muzigini konusmanin altinda kisar (ducking) ve tek WAV olarak miksler.

Kullanim:
  # 1) replik metinlerini ve pencerelerini cikar (TTS icin is listesi)
  python3 anlatim.py plan --captions captions.json --bas 0 --son 58

  # 2) TTS ciktilari hazir olunca mikle
  python3 anlatim.py miksle --bed bolum1_ses.wav --captions captions.json \
      --seslendirme ses_dizini/ --bas 0 --son 58 --out bolum1_anlatimli.wav

Seslendirme dizininde her replik icin <sira>.wav beklenir (1.wav, 2.wav ...),
sira captions.json icindeki pencere sirasidir; 'plan' komutu bu sirayi yazar.

Ducking: konusmanin oldugu yerde fon MUZIK_DUS kadar kisilir. Kisilma ani
degil, ATAK/BIRAKMA ile yumusatilir; boylece replik basinda 'pompalama'
duyulmaz. Altyazi penceresi ile ses birebir ayni saniyede baslar.
"""
import argparse, json, os, subprocess, sys
import numpy as np

SR = 44100            # audio.py ile ayni
MUZIK_DUS = -9.0      # konusma altinda fon kac dB kisilir
ATAK_SN = 0.25        # kisilmaya inis suresi
BIRAKMA_SN = 0.60     # konusma bitince geri cikis suresi
ON_PAY_SN = 0.15      # konusmadan once kismaya baslama payi
KUYRUK_BOSLUK = 0.60   # bu kadar uzun sessizlikten sonrasi TTS artigi sayilir
KUYRUK_ESIK = -50.0    # dBFS: bunun altindaki pencere sessiz sayilir
TAVAN = 0.89         # ~-1 dBFS tepe payi (dogrudan dinlemede de guvenli)
HEDEF_USTUNLUK = 10.0  # konusma, altindaki kisik fondan kac dB yukarida dursun
ATEMPO_MAX = 1.25     # pencereye sigdirmak icin en fazla bu kadar hizlandirilir
SONUM_SN = 0.08


def oku(yol, sr=SR, kanal=1):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', yol, '-f', 'f32le',
                        '-ar', str(sr), '-ac', str(kanal), '-'], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError('ses okunamadi (%s): %s' % (yol, r.stderr.decode(errors='replace')[-200:]))
    x = np.frombuffer(r.stdout, np.float32).copy()
    return x.reshape(-1, kanal).T if kanal > 1 else x


def yaz(x, yol, sr=SR):
    """x: (2, N) ya da (N,) float32."""
    a = np.asarray(x, np.float32)
    kanal = a.shape[0] if a.ndim == 2 else 1
    ham = (a.T if a.ndim == 2 else a).astype(np.float32).tobytes()
    r = subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'f32le', '-ar', str(sr),
                        '-ac', str(kanal), '-i', 'pipe:0', '-c:a', 'pcm_s16le', yol],
                       input=ham, capture_output=True)
    if r.returncode != 0:
        raise RuntimeError('ses yazilamadi: %s' % r.stderr.decode(errors='replace')[-200:])


def hizlandir(x, oran, sr=SR):
    """Perdeyi koruyarak hizlandirir (atempo)."""
    r = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'f32le', '-ar', str(sr), '-ac', '1',
                        '-i', 'pipe:0', '-filter:a', 'atempo=%.5f' % oran,
                        '-f', 'f32le', '-ar', str(sr), '-ac', '1', '-'],
                       input=np.asarray(x, np.float32).tobytes(), capture_output=True)
    if r.returncode != 0:
        raise RuntimeError('atempo basarisiz: %s' % r.stderr.decode(errors='replace')[-200:])
    return np.frombuffer(r.stdout, np.float32).copy()


def kuyruk_artigi_kirp(x, sr=SR, bosluk_sn=KUYRUK_BOSLUK, esik_db=KUYRUK_ESIK):
    """TTS'in replik bittikten sonra urettigi tekrar/yanki artigini atar.

    Kisa cumlelerde (ozellikle 1 sn altinda) motor cumleyi bitirip uzun bir
    sessizligin ardindan onu BIR DAHA soyleyebiliyor; tekrar cogu zaman asil
    repligten daha yuksek cikiyor. Olculen ornek ("Adi Pit'ti."): gercek replik
    0.05-0.72 s, sonra 0.72-1.65 s TAM sessizlik, sonra 1.65-2.02 s ikinci
    patlama, tepe -9.9 dB (asil replik -11.8 dB).

    Kural: bosluk_sn den UZUN bir sessizligin ardindan gelen her sey atilir.
    Dogal anlatimda tek bir altyazi repliginin icinde bu kadar uzun duraklama
    olmuyor, o yuzden yanlis kirpma riski dusuk. (y, bilgi) doner.
    """
    win = max(1, int(0.02 * sr))
    n = len(x) // win
    if n < 3:
        return x, {'kirpildi': False}
    g = np.abs(x[:n * win].reshape(n, win)).max(axis=1)
    sessiz = g < 10 ** (esik_db / 20.0)
    kb = max(1, int(round(bosluk_sn / 0.02)))     # kac pencere = bosluk esigi
    son = n
    i = n - 1
    while i >= 0:
        if not sessiz[i]:
            j = i
            while j >= 0 and sessiz[j - 1] if j > 0 else False:
                j -= 1
            # i: sesin bulundugu pencere; oncesindeki sessizlik dizisini say
            k = i - 1
            adet = 0
            while k >= 0 and sessiz[k]:
                adet += 1; k -= 1
            if adet >= kb and k >= 0:
                son = k + 1          # uzun sessizlikten oncesini tut
                break
            i = k
        else:
            i -= 1
    if son >= n:
        return x, {'kirpildi': False}
    kes = min(len(x), son * win + int(0.08 * sr))      # 80 ms nefes payi
    y = x[:kes].copy()
    f = min(len(y), int(0.03 * sr))
    if f:
        y[-f:] *= np.linspace(1.0, 0.0, f, dtype=np.float32)   # tik olmasin
    return y, {'kirpildi': True, 'once_sn': round(len(x) / sr, 2),
               'sonra_sn': round(len(y) / sr, 2)}


def pencereye_sigdir(x, pencere_sn, sr=SR):
    """Repligi altyazi penceresine oturtur. (y, bilgi) doner."""
    once = len(x) / sr
    bilgi = {'hiz': 1.0, 'kesildi': False, 'once_sn': round(once, 2), 'sonra_sn': round(once, 2)}
    if not pencere_sn or pencere_sn <= 0 or once <= pencere_sn:
        return x, bilgi
    oran = once / pencere_sn
    hiz = min(oran, ATEMPO_MAX)
    y = hizlandir(x, hiz, sr)
    bilgi['hiz'] = round(hiz, 3)
    n = int(round(pencere_sn * sr))
    if len(y) > n:
        asim = len(y) - n
        y = y[:n].copy()
        k = min(len(y), int(SONUM_SN * sr))
        y[-k:] *= np.linspace(1.0, 0.0, k, dtype=np.float32)
        bilgi['kesildi'] = asim > int(0.05 * sr)
    bilgi['sonra_sn'] = round(len(y) / sr, 2)
    return y, bilgi


def duck_zarfi(var, sr=SR, dus_db=MUZIK_DUS, atak=ATAK_SN, birakma=BIRAKMA_SN, on_pay=ON_PAY_SN):
    """Konusma var/yok maskesinden yumusak fon kazanc zarfi uretir (1.0 -> dus_db)."""
    hedef = np.where(var > 0, 10 ** (dus_db / 20.0), 1.0).astype(np.float32)
    if on_pay > 0:                      # konusmadan az once kismaya basla
        k = int(on_pay * sr)
        if k:
            hedef = np.minimum(hedef, np.concatenate([hedef[k:], np.ones(k, np.float32)]))
    g = np.empty_like(hedef)
    a = 1.0 - np.exp(-1.0 / max(1.0, atak * sr))      # tek kutuplu suzgec katsayilari
    b = 1.0 - np.exp(-1.0 / max(1.0, birakma * sr))
    y = 1.0
    for i in range(len(hedef)):
        h = hedef[i]
        y += (h - y) * (a if h < y else b)
        g[i] = y
    return g


def pencere_listesi(capf, bas, son):
    cj = json.load(open(capf, encoding='utf-8'))
    out = []
    for c in cj.get('captions', []):
        if bas <= c['t0'] < son:
            out.append({'t0': c['t0'], 't1': c['t1'], 'text': c['text'].replace('\n', ' ')})
    out.sort(key=lambda c: c['t0'])
    for i, c in enumerate(out, 1):
        c['sira'] = i
    return out


def cmd_plan(a):
    caps = pencere_listesi(a.captions, a.bas, a.son)
    print('%d replik (%s - %s s)' % (len(caps), a.bas, a.son))
    for c in caps:
        print('%2d. %5.1f - %5.1f s (%4.1f s)  %s' % (c['sira'], c['t0'], c['t1'],
                                                      c['t1'] - c['t0'], c['text']))
    if a.json_out:
        json.dump(caps, open(a.json_out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        print('\nis listesi -> %s' % a.json_out)
    return 0


def cmd_miksle(a):
    caps = pencere_listesi(a.captions, a.bas, a.son)
    bed = oku(a.bed, kanal=2)
    n = bed.shape[1]
    anlatim = np.zeros((2, n), np.float32)
    var = np.zeros(n, np.float32)
    rapor = []
    for c in caps:
        yol = os.path.join(a.seslendirme, '%d.wav' % c['sira'])
        if not os.path.exists(yol):
            print('! %d.wav yok, atlaniyor: %s' % (c['sira'], c['text'][:40]))
            continue
        x = oku(yol)
        if not a.kuyruk_birak:
            x, kb = kuyruk_artigi_kirp(x)
            if kb['kirpildi']:
                print('   ~ %d.wav: replik sonrasi TTS artigi atildi (%.2f -> %.2f s)'
                      % (c['sira'], kb['once_sn'], kb['sonra_sn']))
        pencere = c['t1'] - c['t0']
        y, bilgi = pencereye_sigdir(x, pencere)
        i = int(round((c['t0'] - a.bas) * SR))
        y = y[:max(0, n - i)]
        if len(y) == 0:
            continue
        anlatim[0, i:i + len(y)] += y
        anlatim[1, i:i + len(y)] += y
        var[i:i + len(y)] = 1.0
        bilgi.update(sira=c['sira'], t0=c['t0'], pencere=round(pencere, 2), text=c['text'])
        rapor.append(bilgi)
        print('%2d. %5.1f s  %4.1f -> %4.1f s  hiz %.3f%s  %s'
              % (c['sira'], c['t0'], bilgi['once_sn'], bilgi['sonra_sn'], bilgi['hiz'],
                 '  KESILDI' if bilgi['kesildi'] else '', c['text'][:42]))
    g = duck_zarfi(var)
    kisik = bed * g

    # Anlatimi fona gore hizala: konusma, altindaki kisik fondan HEDEF_USTUNLUK
    # kadar yuksek dursun. Boyle yapilmazsa TTS seviyesi her motorda farkli
    # cikar ve miks ya bogulur ya da kirpilir.
    if var.any():
        kon = var > 0
        a_rms = float(np.sqrt((anlatim[:, kon] ** 2).mean()))
        f_rms = float(np.sqrt((kisik[:, kon] ** 2).mean()))
        if a_rms > 1e-6 and f_rms > 1e-6:
            hedef = f_rms * 10 ** (HEDEF_USTUNLUK / 20.0)
            kat = hedef / a_rms
            anlatim *= kat
            print('anlatim seviyesi %.2f kat ayarlandi (konusma fondan %.0f dB yukarida)'
                  % (kat, HEDEF_USTUNLUK))

    mix = kisik + anlatim
    pk = float(np.max(np.abs(mix)))
    if pk > TAVAN:
        # Dogrusal kucultme: tanh gibi tum dosyayi ezmez, sadece seviyeyi indirir.
        mix *= TAVAN / pk
        print('tepe %.2f idi, miks dogrusal olarak %.2f kat kuculdu (bozulma yok)'
              % (pk, TAVAN / pk))
    yaz(mix, a.out)
    if a.zarf:
        yaz(g.astype(np.float32), a.zarf)
    print('\nbitti: %s  (fon konusma altinda %.0f dB kisildi, en dusuk kazanc %.2f)'
          % (a.out, MUZIK_DUS, float(g.min())))
    if a.rapor:
        json.dump(rapor, open(a.rapor, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest='komut', required=True)
    p1 = sub.add_parser('plan', help='replikleri ve pencerelerini listeler')
    p1.add_argument('--captions', required=True)
    p1.add_argument('--bas', type=float, default=0.0)
    p1.add_argument('--son', type=float, default=1e9)
    p1.add_argument('--json-out', default='')
    p1.set_defaults(fn=cmd_plan)
    p2 = sub.add_parser('miksle', help='TTS repliklerini fona ducking ile karistirir')
    p2.add_argument('--bed', required=True, help='muzik+ortam WAV (audio.py ciktisi)')
    p2.add_argument('--captions', required=True)
    p2.add_argument('--seslendirme', required=True, help='1.wav, 2.wav ... iceren dizin')
    p2.add_argument('--bas', type=float, default=0.0, help='bed in filmdeki baslangic saniyesi')
    p2.add_argument('--son', type=float, default=1e9)
    p2.add_argument('--out', required=True)
    p2.add_argument('--rapor', default='')
    p2.add_argument('--kuyruk-birak', action='store_true',
                    help='replik sonrasi TTS artigini kirpma')
    p2.add_argument('--zarf', default='', help='ducking kazanc zarfini WAV olarak yazar (denetim icin)')
    p2.set_defaults(fn=cmd_miksle)
    a = ap.parse_args()
    return a.fn(a)


if __name__ == '__main__':
    sys.exit(main())
