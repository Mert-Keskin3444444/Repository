"""Hareket bulanıklığını büyütmeden önce giderir (DSTNet+, Apache-2.0; ağırlıklar GoPro ile eğitildi, CC BY 4.0).

Video modeli hızlı eli, koşan yüzü ve sallanan kumaşı hareket bulanıklığıyla çizer; büyütme ve ara kare adımları bu lekeyi taşır
(25 Aralık 2026, Mert: "hareket ederken bile piksel blur sorunu istemiyorum"). Ağ sahneyi önce sondan başa, sonra baştan sona okur:
bir karede silinen ayrıntıyı net olan komşudan alır. Tek kareye bakan NAFNet aynı klipte ya az temizliyor ya da cildi plastik yapıyordu.
Sahneler ayrı ayrı işlenir, bir sahnenin ayrıntısı ötekine geçmez.
BasicVSR++ da iyi sonuç verdi ama KULLANILMAZ: içindeki SPyNet akış ağının lisansı ticari kullanıma kapalı.
"""
from __future__ import annotations

import subprocess
import time
from itertools import pairwise

import numpy as np
import torch
import torch.nn.functional as F
from torch import nn

AGIRLIK = ("DSTNetPlus_L_gopro.pth", "https://github.com/sunny2109/DSTNet-plus/releases/download/v0.1.0/DSTNetPlus_L_gopro.pth",
           "28beafbae0c2f6353d97c560d15d102b844785bab8cb16b3fb0a6f833f430f42")
PENCERE, ORTAK = 40, 8      # birlikte yazılan kare ve iki yanda yalnız okunan komşu: uzun sahne kart belleğine sığsın
TASMA = 4 / 255             # keskinleşen kenar çevresindeki en açık ve en koyu renkten en çok bu kadar uzaklaşır: parlak çizgi kalmasın


# --- Ağ (github.com/sunny2109/DSTNet-plus). Yalnız çalıştırma yolu; adlar ağırlık dosyasıyla aynı ---
class _Artik(nn.Module):
    def __init__(self, c: int):
        super().__init__()
        self.conv1, self.conv2 = nn.Conv2d(c, c, 3, 1, 1), nn.Conv2d(c, c, 3, 1, 1)

    def forward(self, x):
        return x + self.conv2(F.leaky_relu(self.conv1(x), 0.1))


def _artiklar(c: int, n: int) -> nn.Sequential:
    return nn.Sequential(*[_Artik(c) for _ in range(n)])


class _Birlestir(nn.Module):
    """Şimdiki karenin özelliğini komşudan gelenle nokta nokta karıştırır."""
    def __init__(self, c: int):
        super().__init__()
        self.conv0, self.conv1 = nn.Conv2d(2 * c, 2 * c, 1), nn.Conv2d(c, c, 3, 1, 1)

    def forward(self, x, komsu):
        a, b = self.conv0(torch.cat([x, komsu], 1)).chunk(2, 1)
        pay = torch.sigmoid(a * b)
        return self.conv1(x * (1 - pay) + komsu * pay)


class _Cekirdek(nn.Module):
    """Her noktaya kendi 3x3 süzgeci: süzgeçler görüntünün yarım, çeyrek ve sekizde bir boyundan okunur."""
    def __init__(self, c: int, n: int):
        super().__init__()
        self.Block1, self.Block2, self.Block3 = _artiklar(c, n), _artiklar(c, n), _artiklar(c, n)
        self.tokernel = nn.Conv2d(3 * c, 9 * c, 1)

    def forward(self, x):
        n, c, h, w = x.shape
        katlar, y = [], x
        for i, kat in enumerate((self.Block1, self.Block2, self.Block3), 1):
            y = kat(F.adaptive_max_pool2d(y, (max(h >> i, 1), max(w >> i, 1))))
            katlar.append(F.interpolate(y, (h, w), mode="bilinear", align_corners=False))
        suzgec = self.tokernel(torch.cat(katlar, 1)).view(n, c, 9, h, w)
        return (F.unfold(x, 3, padding=1).view(n, c, 9, h, w) * suzgec).sum(2)


class _Gecis(nn.Module):
    """Kareleri verilen sırayla gezer, her karede öncekilerden biriken ayrıntıyı taşır."""
    def __init__(self, c: int, k: int, n: int):
        super().__init__()
        self.fusion, self.kernel_conv_pixel = _Birlestir(c), _Cekirdek(c, k)
        self.resblock_bcakward2d = nn.ModuleDict({"main": nn.Sequential(_artiklar(c, n))})      # ağırlık dosyasındaki yazılışı

    def forward(self, x, sira):
        tasinan, cikti = torch.zeros_like(x[:1]), [None] * len(x)
        for i in sira:
            tasinan = self.resblock_bcakward2d["main"](self.kernel_conv_pixel(self.fusion(x[i:i + 1], tasinan)))
            cikti[i] = tasinan
        return torch.cat(cikti)


class _Dalga(nn.Module):
    """Haar dalgacığı: görüntüyü yarım boyda bir düz, üç kenar parçasına ayırır ve geri birleştirir."""
    def __init__(self, c: int):
        super().__init__()
        self.c, self.haar_weights = c, nn.Parameter(torch.zeros(4 * c, 1, 2, 2))

    def forward(self, x, geri: bool = False):
        n, c, (h, w) = len(x), self.c, x.shape[-2:]
        if geri:
            x = x.view(n, 4, c, h, w).transpose(1, 2).reshape(n, 4 * c, h, w)
            return F.conv_transpose2d(x, self.haar_weights, stride=2, groups=c)
        x = F.conv2d(x, self.haar_weights, stride=2, groups=c) / 4
        return x.view(n, c, 4, h // 2, w // 2).transpose(1, 2).reshape(n, 4 * c, h // 2, w // 2)


class DSTNetPlus(nn.Module):
    """(T, 3, H, W) RGB [0..1] kareler -> aynı boyda bulanıklığı giderilmiş kareler. H ve W çift olmalı."""
    def __init__(self, c: int = 96, k: int = 5, n: int = 25):
        super().__init__()
        self.c = c
        self.feat_extractor, self.recons = nn.Conv2d(3, c, 3, 1, 1), nn.Conv2d(c, 3, 3, 1, 1)
        self.wave = _Dalga(c)
        self.x_wave_2_conv1, self.x_wave_2_conv2 = (nn.Conv2d(3 * c, 3 * c, 1, groups=3) for _ in range(2))
        self.forward_propagation, self.backward_propagation = _Gecis(c, k, n), _Gecis(c, k, n)

    def forward(self, x):
        n = len(x)
        parca = torch.cat([self.wave(self.feat_extractor(kare[None])) for kare in x])       # tam boy özellik kare kare: bellek
        duz, kenar = parca[:, :self.c], parca[:, self.c:]
        kenar = self.x_wave_2_conv2(F.leaky_relu(self.x_wave_2_conv1(kenar), 0.1))
        duz = self.forward_propagation(self.backward_propagation(duz, reversed(range(n))), range(n))
        return torch.cat([self.recons(self.wave(torch.cat([duz[i:i + 1], kenar[i:i + 1]], 1), geri=True)) + x[i:i + 1] for i in range(n)])


def ag_yukle(yol: str) -> DSTNetPlus:
    m = DSTNetPlus()
    m.load_state_dict(torch.load(yol, map_location="cpu", weights_only=True)["params"])
    return m.eval()


# --- Video ---
def pencereler(n: int, kesmeler, pencere: int = PENCERE, ortak: int = ORTAK) -> list[tuple[int, int, int, int]]:
    """(okunan ilk, okunan son, yazılan ilk, yazılan son): komşular sahne dışına taşmaz, her kare bir kez yazılır."""
    sinir = [0, *sorted({k for k in kesmeler if 0 < k < n}), n]
    return [(max(a, i - ortak), min(b, i + pencere + ortak), i, min(b, i + pencere))
            for a, b in pairwise(sinir) for i in range(a, b, pencere)]


def _isle(ag, kareler: np.ndarray, cihaz: str) -> np.ndarray:
    """(T, H, W, 3) BGR uint8 -> aynısı, bulanıklığı giderilmiş."""
    h, w = kareler.shape[1:3]
    x = torch.from_numpy(kareler).to(cihaz).permute(0, 3, 1, 2)[:, [2, 1, 0]].float() / 255
    x = F.pad(x, (0, w % 2, 0, h % 2), mode="replicate")
    with torch.autocast(torch.device(cihaz).type, dtype=torch.float16, enabled=cihaz != "cpu"):
        y = ag(x)
    if not torch.isfinite(y).all():     # yarım duyarlık taştı: aynı kareler tam duyarlıkla
        y = ag(x)
    ust, alt = F.max_pool2d(x, 7, 1, 3) + TASMA, -F.max_pool2d(-x, 7, 1, 3) - TASMA
    y = torch.minimum(torch.maximum(y.float(), alt), ust)[:, [2, 1, 0], :h, :w]
    return (y.clamp(0, 1) * 255).round().byte().permute(0, 2, 3, 1).contiguous().cpu().numpy()


@torch.no_grad()
def netlestir(video: str, cikti: str, kesmeler=(), cihaz: str = "cuda", ag=None) -> int:
    """Videonun bulanıklığı giderilmiş, kayıpsız ve sessiz kopyasını yazar; kare sayısını döndürür."""
    import cv2
    bas = time.time()
    okuyan = cv2.VideoCapture(video)
    fps, kareler = okuyan.get(cv2.CAP_PROP_FPS), []
    while True:
        tamam, k = okuyan.read()
        if not tamam:
            break
        kareler.append(k)
    okuyan.release()
    if not kareler:
        raise RuntimeError("video okunamadı")
    if ag is None:
        from yuz_netlik import _dosya
        ag = ag_yukle(_dosya(*AGIRLIK))
    ag = ag.to(cihaz)
    h, w = kareler[0].shape[:2]
    # FFV1 RGB: kayıpsız ve matris dönüşümü yok, okuyan aynı pikselleri görür
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps),
                           "-i", "-", "-c:v", "ffv1", "-pix_fmt", "bgr0", cikti], stdin=subprocess.PIPE)
    try:
        for a, b, i, j in pencereler(len(kareler), kesmeler):
            ff.stdin.write(_isle(ag, np.stack(kareler[a:b]), cihaz)[i - a:j - a].tobytes())
    finally:
        ff.stdin.close()
        rc = ff.wait()
    if rc:
        raise RuntimeError("ffmpeg kareleri yazamadı")
    bellek = f", en çok {torch.cuda.max_memory_allocated() / 2**30:.1f} GB" if cihaz.startswith("cuda") else ""
    print(f"[zaman] hareket netleştirme {len(kareler)} kare {time.time() - bas:.1f} sn{bellek}", flush=True)
    return len(kareler)
