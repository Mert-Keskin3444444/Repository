"""Gerçek adım-ses senkronu: görüntüden ayak temas anları (basma/kalkış) ve bu anlara kilitli adım sesi.

Eskiden adım sesi MMAudio'nun kendi çıkarımına ya da döngüye bırakılıyordu: ayak yere basmadığı anlarda da
çıtırtı geliyor, basma anı sesle birebir örtüşmüyordu. Burada alt gövde bölgesindeki hareket enerjisinden
(sallanan ayak = enerji patlaması) iki an çıkarılır:
  - kalkış (lift): sallanma başlangıcı, enerji eşiği geçer
  - basma (impact): sallanma sonu, enerji düşer (ayak durur)
Güvenilir temas bulunamazsa (kamera ayakla birlikte kayıyor, ayak kadraj dışı, düşük kontrast) HİÇBİR şey
uydurulmaz: boş liste döner, çağıran bunu görünür uyarıyla bildirir ve MMAudio yoluna düşer."""
import os
import subprocess

import numpy as np

SR = 48000
KARE_G, KARE_Y = 192, 108      # analiz çözünürlüğü: ayak hareketi için yeterli, 4K'dan okumak ucuz
ALT_ORAN = 0.45                # kadrajın alt %45'i: ayaklar ve zemin
ENERJI_TABAN = float(os.environ.get("MERT_ADIM_ENERJI_TABAN", "0.0006"))   # alt bölgede değişen piksel oranı
GUVEN_TABAN = 0.35             # (p90-p10)/(p90+p10): altında sallanma/duruş ayrımı yok
SALLANMA_ENTER = 0.40          # enerji bandının bu oranını geçince sallanma başlar
SALLANMA_EXIT = 0.25           # bu oranın altına inince biter
EN_KISA_SALLANMA_SN = 0.06
EN_UZUN_SALLANMA_SN = 1.2
EN_KISA_ADIM_ARASI_SN = 0.2
EN_AZ_ADIM = 2                 # tek temas yürüyüşü kanıtlamaz


def kareleri_oku(video, sure=None):
    """(kareler[T,H,W] float32 0..1, fps). ffmpeg gri ölçekli, küçük boyutta okur; hata -> (None, None)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=r_frame_rate", "-of", "csv=p=0", video], capture_output=True, text=True)
    try:
        pay, bol = (r.stdout.strip().splitlines()[0].split("/") + ["1"])[:2]
        fps = float(pay) / float(bol or 1)
    except (ValueError, IndexError, ZeroDivisionError):
        return None, None
    cmd = ["ffmpeg", "-v", "error", "-i", video, "-an"]
    if sure:
        cmd += ["-t", f"{sure:.3f}"]
    cmd += ["-vf", f"scale={KARE_G}:{KARE_Y}:flags=area", "-pix_fmt", "gray", "-f", "rawvideo", "-"]
    p = subprocess.run(cmd, capture_output=True)
    boyut = KARE_G * KARE_Y
    n = len(p.stdout) // boyut
    if p.returncode != 0 or n < 8 or fps <= 0:
        return None, None
    kareler = np.frombuffer(p.stdout[:n * boyut], np.uint8).reshape(n, KARE_Y, KARE_G).astype(np.float32) / 255.0
    return kareler, fps


def hareket_serisi(kareler, alt_oran=ALT_ORAN):
    """Alt bölgede ardışık kare farkında 'gerçekten değişen' piksel oranı. Eşik gürültü tabanından
    türetilir (medyan mutlak fark): sıkıştırma/sensör gürültüsü hareket sayılmaz, ayak gibi tutarlı
    bölgesel hareket sayılır. seri[i], kare i-1 ile i arasındaki hareket (zamanı (i-0.5)/fps)."""
    alt = kareler[:, int(kareler.shape[1] * (1 - alt_oran)):, :]
    fark = np.abs(np.diff(alt, axis=0))
    sigma = 1.4826 * float(np.median(fark)) + 1e-4
    esik = max(0.04, 5.0 * sigma)
    seri = (fark > esik).mean(axis=(1, 2))
    return np.concatenate([[0.0], seri]).astype(np.float64)


def _gecis(seri, i, seviye, yukari):
    """seri[i-1] ile seri[i] arasında `seviye`yi geçtiği alt kare anı (doğrusal ara değer), kare indeksi cinsinden."""
    a, b = seri[i - 1], seri[i]
    if b == a:
        return float(i)
    f = (seviye - a) / (b - a)
    return (i - 1) + min(max(f, 0.0), 1.0)


def temas_bul(seri, fps):
    """Hareket serisinden [{'kalkis': sn, 'basma': sn}] ve güven (0..1). Güven tabanın altındaysa liste boş.
    Süre/aralık sınırları yürüyüş dışı kayıtları (kamera sarsıntısı, tek hareket) eler."""
    e = np.convolve(np.asarray(seri, np.float64), np.ones(3) / 3, mode="same")
    if len(e) < 8:
        return [], 0.0
    alt, ust = float(np.percentile(e, 10)), float(np.percentile(e, 90))
    guven = (ust - alt) / (ust + alt + 1e-9)
    # mutlak taban: yalnız gürültü olan seride yüzdelikler yine de "ayrışır"; gerçek bölgesel hareket
    # (ayak) yoksa temas uydurulmaz
    if guven < GUVEN_TABAN or ust < ENERJI_TABAN:
        return [], guven
    giris = alt + SALLANMA_ENTER * (ust - alt)
    cikis = alt + SALLANMA_EXIT * (ust - alt)
    temaslar, i, n = [], 1, len(e)
    while i < n:
        if e[i] >= giris and e[i - 1] < giris:
            b0 = i - 1
            while b0 > 0 and e[b0] > cikis:
                b0 -= 1
            kalkis = _gecis(e, b0 + 1, cikis, True) if e[b0] <= cikis else float(b0)
            j = i
            while j < n and e[j] > cikis:
                j += 1
            if j >= n:
                break      # sallanma klip sonunda kesildi: basma anı bilinmiyor
            basma = _gecis(e, j, cikis, False)
            sure = (basma - kalkis) / fps
            if EN_KISA_SALLANMA_SN <= sure <= EN_UZUN_SALLANMA_SN:
                temaslar.append({"kalkis": (kalkis - 0.5) / fps, "basma": (basma - 0.5) / fps})
            i = j
        i += 1
    suz = []
    for t in temaslar:
        if suz and t["basma"] - suz[-1]["basma"] < EN_KISA_ADIM_ARASI_SN:
            continue
        suz.append(t)
    return (suz if len(suz) >= EN_AZ_ADIM else []), guven


def adim_temaslari(video, sure=None):
    """(temaslar, guven, fps): video dosyasından ayak temasları. Okunamazsa ([], 0.0, None)."""
    kareler, fps = kareleri_oku(video, sure)
    if kareler is None:
        return [], 0.0, None
    temaslar, guven = temas_bul(hareket_serisi(kareler), fps)
    return temaslar, guven, fps


def tek_adim(x, sr=SR, uzunluk_sn=0.35, on_pay_sn=0.02):
    """Kütüphane klibinden TEK bir basma örneği: ilk güçlü vuruş + sönüm. (örnek, vuruş_örneği) döner.
    Vuruş, zarfın tepesinin %50'sini ilk geçtiği yer; öncesinden `on_pay_sn` korunur (tık olmasın diye
    kısa fade)."""
    x = np.asarray(x, np.float32)
    pencere = max(1, int(0.004 * sr))
    zarf = np.convolve(np.abs(x), np.ones(pencere) / pencere, mode="same")
    # klip birden çok adım içerebilir: yalnız ilk adımı al (ilk vuruştan sonraki 0.6 sn içindeki tepeye göre)
    ilk = int(np.argmax(zarf >= 0.3 * float(zarf.max() or 1.0)))
    tepe = float(zarf[ilk:ilk + int(0.5 * sr)].max() or 1.0)
    vurus = ilk + int(np.argmax(zarf[ilk:] >= 0.5 * tepe))
    bas = max(0, vurus - int(on_pay_sn * sr))
    parca = x[bas:bas + int(uzunluk_sn * sr)].copy()
    giris = min(len(parca), max(1, int(0.004 * sr)))
    parca[:giris] *= np.linspace(0, 1, giris, dtype=np.float32)
    sonma = min(len(parca), int(0.08 * sr))
    parca[-sonma:] *= np.linspace(1, 0, sonma, dtype=np.float32)
    return parca, vurus - bas


def adim_izi(n, temaslar, ornekler, pencereler=None, sr=SR, basma_tepe=0.5, kalkis_oran=0.18):
    """Temas anlarına kilitli adım izi (n örnek). Basma: örneğin vuruşu tam temas anında, tok adım.
    Kalkış: aynı örneğin sönüm kuyruğundan çıkan hafif sürtünme (çok kısık). Aradaki her yer BOŞ: havadaki
    ayak ses çıkarmaz. pencereler [(a,b)] verilirse yalnız o aralıklardaki temaslar yazılır."""
    iz = np.zeros(n, np.float32)
    if not ornekler:
        return iz, []
    yazilan = []
    for k, t in enumerate(temaslar):
        if pencereler is not None and not any(a <= t["basma"] < b for a, b in pencereler):
            continue
        ornek, vurus = ornekler[k % len(ornekler)]
        # sabit tohumlu hafif seviye değişimi: aynı örnek tekrarı makine gibi duyulmasın (zamanlama oynamaz)
        kazanc = 10 ** (((k * 37) % 7 - 3) * 0.5 / 20)
        bas = int(round(t["basma"] * sr)) - vurus
        if bas < 0:
            ornek, bas = ornek[-bas:], 0
        m = min(len(ornek), n - bas)
        if m <= 0:
            continue
        tepe = float(np.max(np.abs(ornek)) or 1.0)
        iz[bas:bas + m] += ornek[:m] / tepe * basma_tepe * kazanc
        # kalkış: vuruştan 60-160 ms sonraki doku (sürtünme/çakıl), kısık ve kısa
        kal = int(round(t["kalkis"] * sr))
        doku = ornek[vurus + int(0.06 * sr):vurus + int(0.16 * sr)]
        if len(doku) > 64 and 0 <= kal < n and (pencereler is None or any(a <= t["kalkis"] < b for a, b in pencereler)):
            doku = doku / (tepe) * basma_tepe * kalkis_oran
            f = min(len(doku) // 4, int(0.01 * sr))
            doku = doku.copy()
            doku[:f] *= np.linspace(0, 1, f, dtype=np.float32)
            doku[-f:] *= np.linspace(1, 0, f, dtype=np.float32)
            m2 = min(len(doku), n - kal)
            iz[kal:kal + m2] += doku[:m2]
        yazilan.append(t)
    return iz, yazilan
