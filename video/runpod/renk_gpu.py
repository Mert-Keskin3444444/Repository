"""renk_duzenle.renk_filtreleri zincirinin GPU (torch) karşılığı: 4K/60 son kodlamasındaki CPU darboğazını kaldırır.

Ölçüm (12 Ara, 4 çekirdek): 4K'da zincir 60 kare başına ~7-8 sn CPU (600 kare ~75 sn). Bunun çoğu
colorbalance (~3.2 sn), unsharp (~1.3 sn) ve filtreler arasına ffmpeg'in eklediği rgb<->yuv dönüşümleri.
ESRGAN zaten GPU'da 4K kareyi tutarken aynı zincir orada milisaniyeler sürer.

Eşdeğerlik: noktasal filtreler (eq, curves, colorbalance) ffmpeg'in KENDİSİNE bir kimlik küpü
(N^3 renk) geçirilerek 3D LUT'a çevrilir, yani formüller kopyalanmaz, ffmpeg ne yapıyorsa o ölçülür.
Sıra korunur: [unsharp öncesi noktasal] -> unsharp (yalnız luma) -> [sonrası noktasal] -> gren.
unsharp, ffmpeg'deki gibi yuv luma'sına (BT.601) uygulanır: Y' = Y + k(Y - binom_bulanık(Y)); yalnız Y
değiştiği için RGB'nin her kanalı aynı farkla kayar. Gren (noise c0s=N, t+u) rastgele olduğu için
birebir değil, aynı dağılımla (luma'da düzgün ±N/255, her karede yeni) üretilir.
Desteklenmeyen bir filtre görülürse RenkGPU kurulamaz (ValueError); hd60 eski ffmpeg zincirine düşer.
"""
import math
import re
import subprocess

import numpy as np
import torch
import torch.nn.functional as F

_NOKTASAL = ("eq", "curves", "colorbalance")
_UNSHARP = re.compile(r"^unsharp=(\d+):(\d+):(-?[\d.]+)(?::(\d+):(\d+):(-?[\d.]+))?$")
_GREN = re.compile(r"^noise=c0s=(\d+):c0f=t\+u$")


def _ad(f):
    return f.split("=", 1)[0]


def lut_olc(filtreler, n=65, ffmpeg="ffmpeg"):
    """Noktasal ffmpeg filtrelerini n^3 kimlik küpünden geçirip (n, n, n, 3) LUT döndürür.
    Eksen sırası [mavi, yeşil, kırmızı] (grid_sample'ın D, H, W'su), değerler 0-1."""
    if not filtreler:
        return None
    eks = np.linspace(0.0, 1.0, n)
    b, g, r = np.meshgrid(eks, eks, eks, indexing="ij")
    kup = np.stack([r, g, b], -1).reshape(-1, 3)
    giris = np.round(kup * 65535).astype("<u2")
    cikti = subprocess.run(
        [ffmpeg, "-hide_banner", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb48le",
         "-s", f"{n * n}x{n}", "-i", "-", "-vf", ",".join(filtreler), "-f", "rawvideo", "-pix_fmt", "rgb48le", "-"],
        input=giris.tobytes(), capture_output=True, check=True).stdout
    o = np.frombuffer(cikti, "<u2").astype(np.float32) / 65535.0
    if o.size != kup.size:
        raise ValueError(f"LUT ölçümü beklenmeyen boyut: {o.size} != {kup.size}")
    return o.reshape(n, n, n, 3)


class RenkGPU:
    """Filtre listesini (renk_duzenle.renk_filtreleri çıktısı) GPU'da uygular. __call__(x): (B,3,H,W) RGB 0-1."""

    def __init__(self, filtreler, ffmpeg="ffmpeg", n=65, cihaz="cuda"):
        once, sonra, self.unsharp, self.gren = [], [], None, 0
        for f in filtreler:
            ad = _ad(f)
            if ad in _NOKTASAL:
                if self.gren:
                    raise ValueError("gren yalnız zincirin sonunda olabilir")
                (sonra if self.unsharp else once).append(f)
            elif ad == "unsharp":
                m = _UNSHARP.match(f)
                if not m or self.unsharp:
                    raise ValueError(f"desteklenmeyen unsharp: {f}")
                lx, ly, k = int(m.group(1)), int(m.group(2)), float(m.group(3))
                self.unsharp = (lx, ly, k)
            elif ad == "noise":
                m = _GREN.match(f)
                if not m:
                    raise ValueError(f"desteklenmeyen gren: {f}")
                self.gren = int(m.group(1))
            else:
                raise ValueError(f"GPU'da karşılığı yok: {f}")
        self.cihaz = cihaz
        self.lut_once = self._tensor(lut_olc(once, n, ffmpeg))
        self.lut_sonra = self._tensor(lut_olc(sonra, n, ffmpeg))
        self.filtreler = list(filtreler)

    def _tensor(self, lut):
        if lut is None:
            return None
        # (D=b, H=g, W=r, 3) -> (1, 3, D, H, W)
        return torch.from_numpy(np.ascontiguousarray(lut)).permute(3, 0, 1, 2).unsqueeze(0).to(self.cihaz)

    def to(self, cihaz):
        """LUT'ları kareyle aynı cihaza taşır (hd60: kurulum CPU'da, ilk karede GPU'ya)."""
        self.cihaz = cihaz
        self.lut_once = None if self.lut_once is None else self.lut_once.to(cihaz)
        self.lut_sonra = None if self.lut_sonra is None else self.lut_sonra.to(cihaz)
        return self

    @staticmethod
    def _lut_uygula(x, lut):
        bsz, _, h, w = x.shape
        izgara = (x.permute(0, 2, 3, 1).reshape(1, bsz * h, w, 1, 3) * 2 - 1).to(lut.dtype)  # (x=r, y=g, z=b)
        y = F.grid_sample(lut, izgara, mode="bilinear", padding_mode="border", align_corners=True)
        return y.reshape(3, bsz, h, w).permute(1, 0, 2, 3).to(x.dtype)

    def _unsharp(self, x):
        lx, ly, k = self.unsharp
        if k == 0:
            return x
        luma = (0.299 * x[:, 0] + 0.587 * x[:, 1] + 0.114 * x[:, 2]).unsqueeze(1)
        p = F.pad(luma, (lx // 2, lx // 2, ly // 2, ly // 2), mode="replicate")
        bulanik = F.conv2d(F.conv2d(p, self._binom(lx, x).view(1, 1, 1, -1)), self._binom(ly, x).view(1, 1, -1, 1))
        return (x + k * (luma - bulanik)).clamp(0, 1)

    @staticmethod
    def _binom(boy, x):
        # vf_unsharp bulanığı kutu değil: her adım iki ardışık [1,1] toplamı, yani boy=5 -> [1,4,6,4,1]/16.
        c = torch.tensor([math.comb(boy - 1, i) for i in range(boy)], dtype=x.dtype, device=x.device)
        return c / c.sum()

    def _gren_uygula(self, x):
        bsz, _, h, w = x.shape
        g = (torch.rand(bsz, 1, h, w, device=x.device, dtype=x.dtype) * 2 - 1) * (self.gren / 255.0)
        return (x + g).clamp(0, 1)

    @torch.no_grad()
    def __call__(self, x):
        x = x.float()
        if self.lut_once is not None:
            x = self._lut_uygula(x, self.lut_once)
        if self.unsharp:
            x = self._unsharp(x)
        if self.lut_sonra is not None:
            x = self._lut_uygula(x, self.lut_sonra)
        if self.gren:
            x = self._gren_uygula(x)
        return x.clamp(0, 1)


_LUMA = {"bt601": (0.299, 0.114), "bt709": (0.2126, 0.0722)}      # (kırmızı, mavi) payı


def yuv420p(x, matris="bt601"):
    """(B,3,H,W) RGB 0-1 -> (B, H*W*3/2) uint8 yuv420p düzlemleri (sınırlı aralık; ffmpeg'in rgb24 -> yuv420p dönüşümüyle
    aynı). Son kodlamaya rgb24 yerine bu gider: boru yarıya iner ve ffmpeg'in 4K'da CPU'da yaptığı rgb->yuv dönüşümü
    kalkar. H ve W çift olmalı."""
    kr, kb = _LUMA[matris]
    r, g, b = x[:, 0], x[:, 1], x[:, 2]
    y = kr * r + (1 - kr - kb) * g + kb * b
    c = F.avg_pool2d(torch.stack([128 + 112 * (b - y) / (1 - kb), 128 + 112 * (r - y) / (1 - kr)], 1), 2)
    return torch.cat([(16 + 219 * y).flatten(1), c.flatten(1)], 1).round().clamp(0, 255).to(torch.uint8)
