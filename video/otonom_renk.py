"""Mert Engine — sahneler arası renk ve pozlama eşitleme.

Her sahneye TEK ve sabit bir renk dönüşümü (3B LUT) uygulanır: sahne içinde titreme ya da kare kare değişim olmaz.
Dönüşüm, birleştirmenin zaten yaptığı kodlamanın içinde çalışır; fazladan kodlama ve kalite kaybı yoktur.
Bütün düzeltmeler sınırlıdır: yakın plan ile geniş planın doğal farkı silinmez.
"""
from __future__ import annotations

import subprocess

import numpy as np

ORTAK_PAY = 0.5                             # sahne hedefi, sahnelerin ortancasına bu kadar yaklaşır
SINIR_L, SINIR_AB, SINIR_YAYILIM = 5.0, 6.0, 0.12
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


def olc(yol: str) -> np.ndarray:
    """Videonun (saniyede 2 kare) ya da resmin Lab ortalaması ve yayılımı: [[L, a, b], [sL, sa, sb]]."""
    resim = yol.lower().endswith(".png")
    suzgec = ("" if resim else "fps=2,") + "scale=96:96:flags=area" + ("" if resim else ":in_color_matrix=bt709:in_range=tv")
    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-vf", suzgec, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True, timeout=120).stdout
    x = lab(np.frombuffer(ham, np.uint8).reshape(-1, 3) / 255.0)
    return np.stack([x.mean(0), x.std(0)])


def hedefler(sahneler: list[np.ndarray], kareler: list[np.ndarray] | None) -> list[np.ndarray]:
    """Sahnenin hedefi kendi ilk karesidir (Wan klip içinde rengi kaydırır); hedefler birbirine de yaklaştırılır."""
    kaynak = kareler or sahneler
    ortak = np.median(kaynak, axis=0)
    return [k + ORTAK_PAY * (ortak - k) for k in kaynak]


def donusum(simdi: np.ndarray, hedef: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(merkez, kazanç, kayma): lab' = (lab - merkez) * kazanç + merkez + kayma, hepsi sınırlı."""
    sinir = np.array([SINIR_L, SINIR_AB, SINIR_AB])
    kayma = np.clip(hedef[0] - simdi[0], -sinir, sinir)
    kazanc = np.clip(hedef[1] / np.maximum(simdi[1], 1.0), 1 - SINIR_YAYILIM, 1 + SINIR_YAYILIM)
    return simdi[0], kazanc, kayma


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


def fark(istatistikler: list[np.ndarray]) -> float:
    """Sahnelerin ortalama renginin ortancadan en büyük uzaklığı (Delta E)."""
    m = np.array([s[0] for s in istatistikler])
    return float(np.linalg.norm(m - np.median(m, axis=0), axis=1).max())


def suzgec(lut: str) -> str:
    return (f"scale=in_color_matrix=bt709:in_range=tv,format=gbrp10le,lut3d=file={lut}:interp=tetrahedral,"
            "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p")
