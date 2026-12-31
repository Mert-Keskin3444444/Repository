"""Büyütülmüş 60 fps videoyu, üretim sürerken kaynağıyla kare kare kıyaslar.

Büyütme adımında yüz, hareket, doku ve büyütme ağları arka arkaya çalışır; adımın "bitti" demesi görüntünün sağlam olduğunu göstermez.
Siyah ya da bozuk kare, kaymış kare sırası, rengi kaymış ya da gürültüye dönmüş görüntü yayına gitmeden burada yakalanır. İki video küçük
boyda okunur: netleştirme ve doku ince ayrıntıyı değiştirir, bir yerin ortalama ışığını ve rengini değiştirmez.

Sınırlar 28 Aralık 2026'da ölçüldü. Gerçek önce/sonra videolarında (yüz, hareket, hızlı yer, doku) bir yerin ışığı en çok 16, rengi 5,
karenin ışığı 1,2, rengi 0,9 basamak değişiyor, ayrıntısı en çok 1,3 katına çıkıyor; büyütme ağı tek başına ayrıntıyı 0,94 katın altına
indirmiyor. Arşivdeki dokuz videonun hiçbirinde yanlış alarm yok; 30 saniyelik 1080p video 25 saniyede okunuyor. Kesme yeri bilinmeden 60 kareye
çevrilen Çakıl'da iki sahnenin karışması karenin ışığını 4,4 basamak oynatıyor: o sınır bunun üstündedir."""
from __future__ import annotations

import bisect
import math
import subprocess
from fractions import Fraction

import numpy as np

KISA, UZUN, YER = 216, 384, 24         # okuma boyu ve bir yerin kenarı (piksel)
YER_ISIK, YER_RENK, KARE_ISIK, KARE_RENK = 40, 16, 7, 4
AYRINTI = 0.7, 2.0                     # karenin ayrıntısı kaynağınkinin en az ve en çok kaç katı
PARTI = 64


def _yerler(yol: str, en: int, boy: int) -> np.ndarray:
    """Kare başına her yerin (ışık, mavi farkı, kırmızı farkı, ayrıntı) ortalaması: (kare, 4, boy / YER, en / YER)."""
    # -vsync 0: yeni adı (fps_mode) podun ffmpeg 4.4'ünde yok
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", yol, "-an", "-vf", f"scale={en}:{boy}:flags=area,format=yuv420p",
                          "-vsync", "0", "-f", "rawvideo", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    n, cikan = en * boy * 3 // 2, []

    def yer(k, b):
        return k.reshape(len(k), k.shape[1] // b, b, k.shape[2] // b, b).mean((2, 4), dtype=np.float32)
    while ham := p.stdout.read(n * PARTI):
        k = np.frombuffer(ham[:len(ham) // n * n], np.uint8).reshape(-1, n)
        y, renk = k[:, :en * boy].reshape(-1, boy, en).astype(np.int16), k[:, en * boy:].reshape(-1, 2, boy // 2, en // 2)
        ince = np.zeros_like(y)
        ince[:, :, 1:] = np.abs(np.diff(y, axis=2))
        ince[:, 1:] += np.abs(np.diff(y, axis=1))
        cikan.append(np.stack([yer(y, YER), yer(renk[:, 0], YER // 2), yer(renk[:, 1], YER // 2), yer(ince, YER)], 1))
    if p.wait() or not cikan:
        raise ValueError(f"okunamadı: {yol}")
    return np.concatenate(cikan)


def _tasan(x, a, b):
    """x'in, iki komşu kaynak karesinin aralığından ne kadar çıktığı: aradaki kare ikisinin arasında kalmalı."""
    return np.maximum(np.maximum(x - np.maximum(a, b), np.minimum(a, b) - x), 0)


def _cevre(x, sec):
    """Her yerin kendisi ve sekiz komşusu içinden sec'in (np.maximum ya da np.minimum) seçtiği."""
    p = np.pad(x, ((0, 0), (0, 0), (1, 1), (1, 1)), mode="edge")
    p = sec(sec(p[..., :-2], p[..., 1:-1]), p[..., 2:])
    return sec(sec(p[:, :, :-2], p[:, :, 1:-1]), p[:, :, 2:])


def denetle(kaynak: str, cikti: str, kaynak_fps: float, fps: int, yatay: bool = False, serbest: dict | None = None, anlar=None) -> tuple[int, str]:
    """(derece, ölçüm): 0 sağlam, 1 yalnız ayrıntı bozuk (bulanık ya da gürültülü), 2 görüntü, renk ya da ışık başka.
    serbest: {kaynağın karesi: [(sol, üst, sağ, alt) 0..1]}; kimliği portresine döndürülen başlar (doku_tazele). Siyah saç kır saça döner,
    orada ışık ve renk kaynağınkiyle kıyaslanmaz; ayrıntı yine ölçülür. anlar: kaynak karelerinin çıktıdaki anı, kaynak karesi cinsinden
    (atlanan_kare.anlar); yoksa kareler eşit aralıklıdır."""
    en, boy = (UZUN, KISA) if yatay else (KISA, UZUN)
    k, c = _yerler(kaynak, en, boy), _yerler(cikti, en, boy)
    adim = Fraction(kaynak_fps).limit_denominator(1001) / fps         # RIFE ile aynı: çıkan j. kare kaynakta j * adim'da
    if anlar:
        a = np.array([bisect.bisect_right(anlar, j * adim) - 1 for j in range(len(c))])
        b = np.minimum(a + np.array([anlar[min(i, len(anlar) - 1)] < j * adim for j, i in enumerate(a)]), len(k) - 1)
        a = np.minimum(a, len(k) - 1)
    else:
        a = np.minimum([math.floor(j * adim) for j in range(len(c))], len(k) - 1)
        b = np.minimum([math.ceil(j * adim) for j in range(len(c))], len(k) - 1)
    for j in range(len(c)) if serbest else ():
        for x0, y0, x1, y1 in serbest.get(int(a[j]), []) + serbest.get(int(b[j]), []):
            yer = (slice(3), slice(max(0, math.floor(y0 * c.shape[2])), math.ceil(y1 * c.shape[2])),
                   slice(max(0, math.floor(x0 * c.shape[3])), math.ceil(x1 * c.shape[3])))
            c[j][yer] = np.clip(c[j][yer], np.minimum(k[a[j]][yer], k[b[j]][yer]), np.maximum(k[a[j]][yer], k[b[j]][yer]))
    ko, co, tam = k.mean((2, 3)), c.mean((2, 3)), a == b
    kare, kat = _tasan(co[:, :3], ko[a, :3], ko[b, :3]), (co[:, 3] + 2) / (np.maximum(ko[a, 3], ko[b, 3]) + 2)
    # Hızlı bir el iki kare arasında komşu yerden geçer: uydurulan ara karede o yerin çevresine de bakılır
    ust, alt = _cevre(np.maximum(k[a, :3], k[b, :3]), np.maximum), _cevre(np.minimum(k[a, :3], k[b, :3]), np.minimum)
    yer = np.where(tam[:, None, None, None], abs(c[:, :3] - k[a, :3]), _tasan(c[:, :3], alt, ust)).max((2, 3))
    bozuk = {"görüntü başka": yer[:, 0] > YER_ISIK, "renk başka": (yer[:, 1:].max(1) > YER_RENK) | (kare[:, 1:].max(1) > KARE_RENK),
             "ışık başka": kare[:, 0] > KARE_ISIK, "ayrıntı bozuk": tam & (kat < AYRINTI[0]) | (kat > AYRINTI[1])}      # ara kare biraz yumuşak olur
    olcum = (f"bir yerin ışığı en çok {yer[:, 0].max():.0f}, rengi {yer[:, 1:].max():.0f}, karenin ışığı {kare[:, 0].max():.1f}, "
             f"rengi {kare[:, 1:].max():.1f} basamak, ayrıntısı {kat[tam].min():.2f}-{kat.max():.2f} kat")
    neden = [ad for ad, x in bozuk.items() if x.any()]
    if not neden:
        return 0, olcum
    nerede = np.flatnonzero(np.logical_or.reduce(list(bozuk.values())))
    return (1 if neden == ["ayrıntı bozuk"] else 2,
            f"{', '.join(neden)}: {len(nerede)} kare, {nerede[0] / fps:.1f}-{nerede[-1] / fps:.1f}. sn ({olcum})")
