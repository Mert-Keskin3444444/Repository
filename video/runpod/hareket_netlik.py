"""Hareket bulanıklığını büyütmeden önce giderir (DSTNet+, Apache-2.0; ağırlıklar GoPro ile eğitildi, CC BY 4.0).

Video modeli hızlı eli, koşan yüzü ve sallanan kumaşı hareket bulanıklığıyla çizer; büyütme ve ara kare adımları bu lekeyi taşır
(25 Aralık 2026, Mert: "hareket ederken bile piksel blur sorunu istemiyorum"). Ağ sahneyi önce sondan başa, sonra baştan sona okur:
bir karede silinen ayrıntıyı net olan komşudan alır. Tek kareye bakan NAFNet aynı klipte ya az temizliyor ya da cildi plastik yapıyordu.
Yalnız hızlı hareket eden yere uygulanır: duran yerde ağ deniz ve tuğla dokusunu biraz siliyor (büyütülmüş koşuda kenarlar %6 azaldı;
hızlı yerde %14-24 arttı). Hareketsiz sahne hiç işlenmez. Sahneler ayrı ayrı işlenir, bir sahnenin ayrıntısı ötekine geçmez.
BasicVSR++ da iyi sonuç verdi ama KULLANILMAZ: içindeki SPyNet akış ağının lisansı ticari kullanıma kapalı.
"""
from __future__ import annotations

import json
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from itertools import pairwise
from pathlib import Path

import numpy as np
import torch
import torch.nn.functional as F
from torch import nn

import hizli_ciz

AGIRLIK = ("DSTNetPlus_L_gopro.pth", "https://github.com/sunny2109/DSTNet-plus/releases/download/v0.1.0/DSTNetPlus_L_gopro.pth",
           "28beafbae0c2f6353d97c560d15d102b844785bab8cb16b3fb0a6f833f430f42")
PENCERE, ORTAK = 60, 8      # birlikte yazılan kare ve iki yanda yalnız okunan komşu; 8 komşuyla dikişteki fark en çok 0,05 basamak
YAVAS, HIZLI = 1.0, 3.0     # kareden kareye piksel (büyütmeden önce, 468x832'de): altında dokunulmaz, üstünde tam uygulanır
# En hareketli sahneden başlanır; bu süreye sığmayan sahne olduğu gibi kalır. A40'ta 240 kare 64 sn sürdü: 30 sn'lik videonun 720 karesi ~195 sn.
# 45 sn'lik eski sınırda sekiz sahnenin altısı işlenmedi, netlik sahneden sahneye değişti (25 Aralık, 3fx2t8g5).
SURE = float(os.environ.get("MERT_HAREKET_SN", "300"))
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
def sahneler(n: int, kesmeler) -> list[tuple[int, int]]:
    return list(pairwise([0, *sorted({k for k in kesmeler if 0 < k < n}), n]))


def pencereler(a: int, b: int, pencere: int = PENCERE, ortak: int = ORTAK) -> list[tuple[int, int, int, int]]:
    """(okunan ilk, okunan son, yazılan ilk, yazılan son): komşular sahne dışına taşmaz, her kare bir kez yazılır."""
    return [(max(a, i - ortak), min(b, i + pencere + ortak), i, min(b, i + pencere)) for i in range(a, b, pencere)]


def maskeler(kareler) -> tuple[np.ndarray, float]:
    """Tek sahnenin karelerinde hızlı hareket eden yerler: ((T, h/2, w/2) uint8, 0 dokunma, 255 tam uygula; ortalama hız).
    Maske komşu karelerle yumuşar."""
    import cv2
    h, w = kareler[0].shape[:2]
    boy = (max(w // 2, 16), max(h // 2, 16))
    kucuk = [cv2.resize(cv2.cvtColor(k, cv2.COLOR_BGR2GRAY), boy, interpolation=cv2.INTER_AREA) for k in kareler]
    hiz = np.zeros((len(kareler), boy[1], boy[0]), np.float32)
    akis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_ULTRAFAST)
    for i in range(len(kucuk) - 1):
        f = akis.calc(kucuk[i], kucuk[i + 1], None)
        v = 2 * cv2.magnitude(f[..., 0], f[..., 1]) / max(1, max(h, w) / 832)
        hiz[i], hiz[i + 1] = np.maximum(hiz[i], v), v
    pay = np.stack([cv2.GaussianBlur(cv2.dilate(np.clip((v - YAVAS) / (HIZLI - YAVAS), 0, 1), np.ones((9, 9), np.uint8)), (0, 0), 6) for v in hiz])
    n = len(pay)
    pay = np.stack([pay[max(i - 2, 0):i + 3].mean(0) for i in range(n)])     # maske kareden kareye yanıp sönmesin
    return (pay * 255).round().astype(np.uint8), float(hiz.mean())


def _isle(ag, kareler: np.ndarray, cihaz: str, maske: np.ndarray | None = None) -> np.ndarray:
    """(T, H, W, 3) BGR uint8 -> aynısı, bulanıklığı maske kadar giderilmiş."""
    h, w = kareler.shape[1:3]
    x = torch.from_numpy(kareler).to(cihaz).permute(0, 3, 1, 2)[:, [2, 1, 0]].float() / 255
    x = F.pad(x, (0, w % 2, 0, h % 2), mode="replicate")
    with torch.autocast(torch.device(cihaz).type, dtype=torch.float16, enabled=cihaz != "cpu"):
        y = ag(x)
    if not torch.isfinite(y).all():     # yarım duyarlık taştı: aynı kareler tam duyarlıkla
        y = ag(x)
    ust, alt = F.max_pool2d(x, 7, 1, 3) + TASMA, -F.max_pool2d(-x, 7, 1, 3) - TASMA
    y = torch.minimum(torch.maximum(y.float(), alt), ust)
    if maske is not None:
        pay = F.interpolate(torch.from_numpy(maske).to(cihaz)[:, None].float() / 255, x.shape[-2:], mode="bilinear", align_corners=False)
        y = x + (y - x) * pay
    return (y[:, [2, 1, 0], :h, :w].clamp(0, 1) * 255).round().byte().permute(0, 2, 3, 1).contiguous().cpu().numpy()


def _yamalar(klasor: str, kareler) -> dict[int, list]:
    """Yeniden çizilen yerler; sayıları ya da hatası klasördeki sonuc.json'a yazılır. Okunamayan çizim netleştirmeyi düşürmez."""
    cikti, atilan, ek = {}, 0, {}
    try:
        cikti, atilan = hizli_ciz.yamalar(klasor, kareler, hizli_ciz.yuz_sayar())
    except Exception as e:
        print(f"[!] Yeniden çizilen yerler konulamadı ({type(e).__name__}: {e})", flush=True)
        ek = {"hata": f"{type(e).__name__}: {e}"[:160]}
    if os.path.isdir(klasor):
        Path(klasor, "sonuc.json").write_text(json.dumps({"kare": len(cikti), "atilan": atilan, **ek}), encoding="utf-8")
    return cikti


@torch.no_grad()
def netlestir(video: str, cikti: str, kesmeler=(), cihaz: str = "cuda", ag=None, yama: str = "") -> tuple[int, int]:
    """Hızlı yerlerinin bulanıklığı giderilmiş, kayıpsız ve sessiz kopyayı yazar: (işlenen kare, süreye sığmayan sahne).
    İşlenen kare 0 ise dosya yazılmaz. yama: en hızlı yerlerin yeniden çizildiği klasör (hizli_ciz), netleştirmenin üstüne konur."""
    import cv2
    bas = time.time()
    cv2.setNumThreads(4)                        # pod 96 çekirdek gösterir, payı 7,65
    torch.backends.cudnn.benchmark = True       # kare boyu hep aynı: kart bu boyda en hızlı evrişimi seçer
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
    isler = []      # (ortalama hız, maske, sahnenin ilk karesi, hareketli pencereler)
    for a, b in sahneler(len(kareler), kesmeler):
        maske, hiz = maskeler(kareler[a:b])
        alan = (maske > 127).mean((1, 2))
        if p := [x for x in pencereler(a, b) if alan[x[2] - a:x[3] - a].max() > 0.005]:
            isler.append((hiz, maske, a, p))
    print(f"[i] Hızlı hareket {len(isler)} sahnede ({time.time() - bas:.1f} sn)", flush=True)
    if not isler:
        return 0, 0
    # Çizimlerin yeri işlemcide, netleştirme kartta: yan yana sürer. Kareler kopyalanır, netleşen kare listede yerini alırken o hâlâ aslına bakar
    arka = ThreadPoolExecutor(1)
    yeniden = arka.submit(_yamalar, yama, list(kareler)) if yama else None
    arka.shutdown(wait=False)
    if ag is None:
        from yuz_netlik import _dosya
        ag = ag_yukle(_dosya(*AGIRLIK))
    ag = ag.to(cihaz, memory_format=torch.channels_last)
    islenen, okunan, atlanan, basla = 0, 0, 0, time.time()
    for _, maske, ilk, p in sorted(isler, key=lambda x: -x[0]):
        gecen, boy = time.time() - basla, sum(b - a for a, b, _, _ in p)
        if okunan and gecen * (1 + boy / okunan) > SURE:
            atlanan += 1
            continue
        yeni = [(i, _isle(ag, np.stack(kareler[a:b]), cihaz, maske[a - ilk:b - ilk])[i - a:j - a]) for a, b, i, j in p]
        for i, y in yeni:       # sahne bitince: sonraki pencere komşularını asıl hâliyle okur
            kareler[i:i + len(y)] = y
            islenen += len(y)
        okunan += boy
    h, w = kareler[0].shape[:2]
    yeniden = yeniden.result() if yeniden else {}
    if yeniden:                 # klip_buyut çizimleri büyütülmüş karede de korur
        np.save(Path(yama, "maske.npy"), hizli_ciz.butun_maske(yeniden, len(kareler), h, w))
    for i, y in yeniden.items():
        kareler[i] = hizli_ciz.uygula(kareler[i].copy(), y)
    # FFV1 RGB: kayıpsız ve matris dönüşümü yok, okuyan aynı pikselleri görür
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(fps),
                           "-i", "-", "-c:v", "ffv1", "-pix_fmt", "bgr0", cikti], stdin=subprocess.PIPE)
    try:
        for k in kareler:
            ff.stdin.write(k.tobytes())
    finally:
        ff.stdin.close()
        rc = ff.wait()
    if rc:
        raise RuntimeError("ffmpeg kareleri yazamadı")
    bellek = f", en çok {torch.cuda.max_memory_allocated() / 2**30:.1f} GB" if cihaz.startswith("cuda") else ""
    print(f"[zaman] hareket netleştirme {islenen}/{len(kareler)} kare {time.time() - bas:.1f} sn{bellek}"
          + (f", {atlanan} sahne süreye sığmadı" if atlanan else ""), flush=True)
    return islenen, atlanan
