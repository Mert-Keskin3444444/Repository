"""Mert Engine — sahneler arası renk ve pozlama eşitleme.

Her sahneye TEK ve sabit bir renk dönüşümü (3B LUT) uygulanır: sahne içinde titreme ya da kare kare değişim olmaz.
Dönüşüm, birleştirmenin zaten yaptığı kodlamanın içinde çalışır; fazladan kodlama ve kalite kaybı yoktur.
Bütün düzeltmeler sınırlıdır: yakın plan ile geniş planın doğal farkı silinmez.
"""
from __future__ import annotations

import subprocess

import numpy as np

ORTAK_PAY = 0.5                             # sahnelerin birbirinden farkının bu kadarı giderilir
SINIR_L, SINIR_AB, SINIR_YAYILIM = 5.0, 6.0, 0.12
RENK_SAYISI, ESLESME = 8, 20.0               # palet; bundan uzak renkler (Delta E) aynı yüzey sayılmaz
ORTAK_ALAN = 0.2                            # iki görüntünün en az bu kadarı aynı renklerdeyse ölçülür
LUT_BOY = 33
_M = np.array([[0.4124564, 0.3575761, 0.1804375], [0.2126729, 0.7151522, 0.0721750], [0.0193339, 0.1191920, 0.9503041]])
_BEYAZ = _M.sum(1)


def lab(rgb: np.ndarray) -> np.ndarray:
    """sRGB [0..1] -> CIELAB."""
    d = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    t = d @ _M.T / _BEYAZ
    f = np.where(t > (6 / 29) ** 3, np.cbrt(t), t / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def rgb(l: np.ndarray) -> np.ndarray:
    fy = (l[..., 0] + 16) / 116
    f = np.stack([fy + l[..., 1] / 500, fy, fy - l[..., 2] / 200], -1)
    t = np.where(f > 6 / 29, f ** 3, 3 * (6 / 29) ** 2 * (f - 4 / 29))
    d = np.clip(t * _BEYAZ @ np.linalg.inv(_M).T, 0, 1)
    return np.where(d <= 0.0031308, d * 12.92, 1.055 * d ** (1 / 2.4) - 0.055)


def oku(yol: str) -> np.ndarray:
    """Videonun (saniyede 2 kare) ya da resmin pikselleri, 96x96'ya küçültülmüş: (n, 3) Lab."""
    resim = yol.lower().endswith((".png", ".jpg"))
    suzgec = ("" if resim else "fps=2,") + "scale=96:96:flags=area" + ("" if resim else ":in_color_matrix=bt709:in_range=tv")
    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-vf", suzgec, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True, timeout=120).stdout
    return lab(np.frombuffer(ham, np.uint8).reshape(-1, 3) / 255.0)


def _en_yakin(x: np.ndarray, merkezler: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    uzaklik = ((x[:, None] - merkezler) ** 2).sum(2)
    return uzaklik.argmin(1), uzaklik.min(1)


def _palet(x: np.ndarray) -> np.ndarray:
    """Resmin ana renkleri (gökyüzü, taş, mont, ten): başlangıcı en uzak noktalar olan k-ortalama, her çalışmada aynı sonuç."""
    x = x[::max(1, len(x) // 4096)]
    m = x.mean(0)[None]
    while len(m) < RENK_SAYISI:
        m = np.vstack([m, x[_en_yakin(x, m)[1].argmax()]])
    for _ in range(10):
        ait = _en_yakin(x, m)[0]
        m = np.array([x[ait == i].mean(0) if (ait == i).any() else m[i] for i in range(len(m))])
    return m


def esle(ornek: np.ndarray, simdi: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """simdi'yi ornek'in renklerine götüren (merkez, kazanç, kayma): lab' = (lab - merkez) * kazanç + merkez + kayma.
    Aynı renkteki yüzeyler birbiriyle karşılaştırılır. Kadrajın ortalamasına bakmak, kameraya yaklaşan kahramanın kadrajda büyüyen sarı
    montunu renk kayması sanıyor ve montu soldurup gökyüzünü maviye çeviriyordu (24 Aralık deneme videosu)."""
    palet, simdi = _palet(ornek), simdi[::max(1, len(simdi) // 16384)]

    def ortalamalar(x: np.ndarray, kayma: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        ait, uzaklik = _en_yakin(x - kayma, palet)
        ait = np.where(uzaklik <= ESLESME ** 2, ait, len(palet))        # yeni beliren bir eşyanın örnekte karşılığı yoktur
        n = np.bincount(ait, minlength=len(palet) + 1)[:-1]
        toplam = np.stack([np.bincount(ait, x[:, c], len(palet) + 1)[:-1] for c in range(3)], 1)
        return toplam / np.maximum(n, 1)[:, None], n / len(x)

    o, o_alan = ortalamalar(ornek, np.zeros(3))
    kayma = np.zeros(3)
    for _ in range(6):
        s, s_alan = ortalamalar(simdi, kayma)
        agirlik = np.minimum(o_alan, s_alan)
        agirlik = np.where(agirlik >= 0.01, agirlik, 0)
        if agirlik.sum() < ORTAK_ALAN:
            return simdi.mean(0), np.ones(3), np.zeros(3)
        agirlik = agirlik / agirlik.sum()
        kayma = agirlik @ (s - o)
    s_merkez, o_merkez = agirlik @ s, agirlik @ o
    # Kazanç renklerin birbirine uzaklığından; tek renkli kadrajda ölçülecek bir şey yoktur, 1'de kalır
    kazanc = (agirlik @ ((s - s_merkez) * (o - o_merkez)) + 4) / (agirlik @ (s - s_merkez) ** 2 + 4)
    return s_merkez, kazanc, -kayma


def sahne_farklari(sahneler: list[np.ndarray]) -> np.ndarray:
    """Her sahnenin renginin öteki sahnelerin aynı renkteki yüzeylerinden uzaklığı, (sahne, 3) Lab."""
    ornek = [x[::max(1, len(x) // 4096)] for x in sahneler]
    d = np.array([-esle(np.concatenate(ornek[:i] + ornek[i + 1:]), x)[2] for i, x in enumerate(ornek)])
    return (d - np.median(d, 0)) * min(1, (len(d) - 1) / 2)       # iki sahne birbirine göre ölçülür: fark ikiye bölünür


def donusum(simdi: np.ndarray, kare: np.ndarray | None = None, fark_: np.ndarray | float = 0) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Sahnenin sınırlı düzeltmesi. kare: sahnenin ilk karesi (Wan klip içinde rengi kaydırır); fark_: sahnenin ötekilerden farkı."""
    merkez, kazanc, kayma = (simdi.mean(0), np.ones(3), np.zeros(3)) if kare is None else esle(kare, simdi)
    sinir = np.array([SINIR_L, SINIR_AB, SINIR_AB])
    return merkez, np.clip(kazanc, 1 - SINIR_YAYILIM, 1 + SINIR_YAYILIM), np.clip(kayma - ORTAK_PAY * np.asarray(fark_), -sinir, sinir)


def uygula(x: np.ndarray, d) -> np.ndarray:
    """Dönüşümü sRGB [0..1] dizisine uygular; siyah ve beyaz uçlar yerinde kalır (gri siyah, patlamış beyaz olmaz)."""
    merkez, kazanc, kayma = d
    l = lab(x)
    y = (l - merkez) * kazanc + merkez + kayma
    uc = np.clip(np.minimum(l[..., :1], 100 - l[..., :1]) / 20, 0, 1)
    return rgb(l + (y - l) * uc)


def lut_yaz(d, yol: str) -> None:
    e = np.linspace(0, 1, LUT_BOY)
    b, g, r = np.meshgrid(e, e, e, indexing="ij")      # .cube: kırmızı en hızlı değişir
    tablo = uygula(np.stack([r, g, b], -1).reshape(-1, 3), d)
    with open(yol, "w", encoding="ascii") as f:
        f.write(f"LUT_3D_SIZE {LUT_BOY}\n")
        np.savetxt(f, tablo, fmt="%.6f")


def fark(sahneler: list[np.ndarray]) -> float:
    """Sahnelerin aynı yüzeylerdeki en büyük renk farkı (Delta E)."""
    return float(np.linalg.norm(sahne_farklari(sahneler), axis=1).max())


def suzgec(lut: str) -> str:
    return (f"scale=in_color_matrix=bt709:in_range=tv,format=gbrp10le,lut3d=file={lut}:interp=tetrahedral,"
            "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p")
