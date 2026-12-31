"""Uzaktaki küçük yüzü büyütme sırasında netleştirir (RestoreFormer++, Apache-2.0; yüz bulucu YuNet, MIT).

Video modeli 468x832 çizer: koşan kişinin yüzü 50-130 piksel kalır, göz ve ağız leke olur; Real-ESRGAN da yalnız lekeyi büyütür
(25 Aralık 2026'da son videoda görüldü). Burada yüz her karede bulunur, gözler ve ağız aynı yere gelecek biçimde 512 piksele
hizalanır, onarılır, kareler arasında titremesin diye ayrıntı komşu karelerle yumuşatılır ve büyütülmüş karedeki yerine konur.
Işık ve renk asıl kareden kalır, yüzün dışı değişmez, zaten büyük ve net olan yüze ve hayvana dokunulmaz.
"""
from __future__ import annotations

import hashlib
import math
import os
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

import kodlayici

KLASOR = os.environ.get("MERT_YUZ_KLASOR", "/workspace/loras")
BULUCU = ("yunet_2023mar.onnx", "https://huggingface.co/opencv/face_detection_yunet/resolve/main/face_detection_yunet_2023mar.onnx",
          "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4")
AGIRLIK = ("RestoreFormer++.ckpt", "https://github.com/wzhouxiff/RestoreFormerPlusPlus/releases/download/v1.0.0/RestoreFormer++.ckpt",
           "613fe52805f86bf8c2bffff08ae9f7a0b99f408be1bf221767af6183038be3a2")
AYIRAN = ("convnext_tiny-983f1562.pth", "https://download.pytorch.org/models/convnext_tiny-983f1562.pth",
          "983f1562536e84ff750a1576fb08e54de751dbf2e17c0d8a4a13704341fdcd3d")      # torchvision, BSD-3
KUTU = 512                  # ağın eğitildiği hizalı yüz karesi
HEDEF_NOKTA = np.float32([[192.98138, 239.94708], [318.90277, 240.1936], [256.63416, 314.01935], [201.26117, 371.41043],
                          [313.08905, 371.15118]])      # iki göz, burun, ağız köşeleri
ESIK = 0.8                  # daha düşük puanlı bulgular çizme, kaya gibi yanlış yerlerdi (otonom_yuz)
EN_KUCUK = 24               # kaynak karede yüz boyu (piksel): altında onarım yüz uydurur
TAM, SON = 130, 190         # bu boya kadar tam güç, sonra azalır; daha büyük yüz zaten net
EN_KISA_IZ = 8              # kare: bundan kısa görünen yüz titreyerek belirip kaybolmasın
HAYVAN = 0.3                # hayvan payı bundan çoksa dokunulmaz: insanda en çok 0,20, köpek ve tilkide en az 0,67 ölçüldü
YUZ_SAYISI = 3              # aynı anda onarılan en çok yüz


def _dosya(ad: str, adres: str, ozet: str) -> str:
    """Ağırlığı bir kez indirir; özeti tutmayan dosya kullanılmaz."""
    yol = os.path.join(KLASOR, ad)

    def tamam() -> bool:
        if not os.path.isfile(yol):
            return False
        with open(yol, "rb") as f:
            return hashlib.file_digest(f, "sha256").hexdigest() == ozet if hasattr(hashlib, "file_digest") \
                else hashlib.sha256(f.read()).hexdigest() == ozet

    if not tamam():
        os.makedirs(KLASOR, exist_ok=True)
        gecici = f"{yol}.{os.getpid()}.yarim"
        try:
            with urllib.request.urlopen(adres, timeout=60) as c, open(gecici, "wb") as f:
                while parca := c.read(1 << 20):
                    f.write(parca)
            os.replace(gecici, yol)
        finally:
            if os.path.exists(gecici):
                os.remove(gecici)
        if not tamam():
            raise RuntimeError(f"{ad} bozuk indi")
    return yol


# --- RestoreFormer++ ağı (github.com/wzhouxiff/RestoreFormerPlusPlus, Apache-2.0). Yalnız çalıştırma yolu; adlar ağırlık dosyasıyla aynı ---
def _norm(n: int) -> nn.Module:
    return nn.GroupNorm(32, n, eps=1e-6)


class _Blok(nn.Module):
    def __init__(self, a: int, b: int):
        super().__init__()
        self.norm1, self.conv1 = _norm(a), nn.Conv2d(a, b, 3, 1, 1)
        self.norm2, self.conv2 = _norm(b), nn.Conv2d(b, b, 3, 1, 1)
        if a != b:
            self.nin_shortcut = nn.Conv2d(a, b, 1)

    def forward(self, x):
        h = self.conv2(F.silu(self.norm2(self.conv1(F.silu(self.norm1(x))))))
        return (self.nin_shortcut(x) if hasattr(self, "nin_shortcut") else x) + h


class _Dikkat(nn.Module):
    def __init__(self, n: int, bas: int = 4):
        super().__init__()
        self.bas = bas
        self.norm1, self.norm2 = _norm(n), _norm(n)
        self.q, self.k, self.v, self.proj_out = (nn.Conv2d(n, n, 1) for _ in range(4))

    def forward(self, x, y=None):
        """y verilirse soruyu bozuk yüzün kendi özellikleri sorar: kimlik oradan gelir."""
        b, c, h, w = x.shape
        ic = self.norm1(x)
        soru = ic if y is None else self.norm2(y)
        q, k, v = (d(g).reshape(b, self.bas, c // self.bas, h * w).transpose(2, 3)
                   for d, g in ((self.q, soru), (self.k, ic), (self.v, ic)))
        return x + self.proj_out(F.scaled_dot_product_attention(q, k, v).transpose(2, 3).reshape(b, c, h, w))


def _orta(n: int) -> nn.Module:
    m = nn.Module()
    m.block_1, m.attn_1, m.block_2 = _Blok(n, n), _Dikkat(n), _Blok(n, n)
    return m


KANAL = [64 * k for k in (1, 2, 2, 4, 4, 8)]        # 512, 256, 128, 64, 32, 16 piksellik katlar


class _Kodlayici(nn.Module):
    def __init__(self):
        super().__init__()
        self.conv_in, self.down, once = nn.Conv2d(3, 64, 3, 1, 1), nn.ModuleList(), 64
        for i, n in enumerate(KANAL):
            kat = nn.Module()
            kat.block = nn.ModuleList([_Blok(once, n), _Blok(n, n)])
            kat.attn = nn.ModuleList([_Dikkat(n), _Dikkat(n)] if i == 5 else [])
            if i < 5:
                kat.downsample = nn.Module()
                kat.downsample.conv = nn.Conv2d(n, n, 3, 2, 0)
            self.down.append(kat)
            once = n
        self.mid, self.norm_out, self.conv_out = _orta(once), _norm(once), nn.Conv2d(once, 256, 3, 1, 1)

    def forward(self, x):
        h, ara = self.conv_in(x), {}
        for i, kat in enumerate(self.down):
            for j, blok in enumerate(kat.block):
                h = blok(h)
                if len(kat.attn):
                    h = kat.attn[j](h)
            if i < 5:
                ara[i] = h
                h = kat.downsample.conv(F.pad(h, (0, 1, 0, 1)))
        ara[5] = h = self.mid.block_1(h)
        ara["orta"] = h = self.mid.block_2(self.mid.attn_1(h))
        return self.conv_out(F.silu(self.norm_out(h))), ara


class _Cozucu(nn.Module):
    def __init__(self):
        super().__init__()
        once = KANAL[-1]
        self.conv_in, self.mid, katlar = nn.Conv2d(256, once, 3, 1, 1), _orta(once), []
        for i in reversed(range(6)):
            n, kat = KANAL[i], nn.Module()
            kat.block = nn.ModuleList([_Blok(once, n), _Blok(n, n), _Blok(n, n)])
            kat.attn = nn.ModuleList([_Dikkat(n) for _ in range(3)] if i >= 4 else [])
            if i:
                kat.upsample = nn.Module()
                kat.upsample.conv = nn.Conv2d(n, n, 3, 1, 1)
            katlar.insert(0, kat)
            once = n
        self.up, self.norm_out, self.conv_out = nn.ModuleList(katlar), _norm(once), nn.Conv2d(once, 3, 3, 1, 1)

    def forward(self, z, ara):
        h = self.mid.block_2(self.mid.attn_1(self.mid.block_1(self.conv_in(z)), ara["orta"]))
        for i in reversed(range(6)):
            kat = self.up[i]
            for j, blok in enumerate(kat.block):
                h = blok(h)
                if len(kat.attn):
                    h = kat.attn[j](h, ara[i])
            if i:
                h = kat.upsample.conv(F.interpolate(h, scale_factor=2.0, mode="nearest"))
        return self.conv_out(F.silu(self.norm_out(h)))


class RestoreFormer(nn.Module):
    def __init__(self):
        super().__init__()
        self.encoder, self.decoder = _Kodlayici(), _Cozucu()
        self.quant_conv, self.post_quant_conv = nn.Conv2d(256, 256, 1), nn.Conv2d(256, 256, 1)
        self.quantize = nn.Module()
        self.quantize.embedding = nn.Embedding(1024, 256)

    def forward(self, x):
        """x: B,3,512,512 RGB, -1..1. Bozuk yüzü temiz yüz parçaları sözlüğüyle yeniden kurar."""
        z, ara = self.encoder(x)
        z = self.quant_conv(z).permute(0, 2, 3, 1)
        sozluk = self.quantize.embedding.weight
        no = torch.cdist(z.reshape(1, -1, 256).float(), sozluk[None].float())[0].argmin(1)
        return self.decoder(self.post_quant_conv(sozluk[no].view(z.shape).permute(0, 3, 1, 2)), ara)


def ag_yukle(yol: str) -> RestoreFormer:
    w = torch.load(yol, map_location="cpu", weights_only=True)["state_dict"]
    ag = RestoreFormer()
    ag.load_state_dict({k.removeprefix("vqvae."): v for k, v in w.items()})
    return ag.eval().requires_grad_(False)


# --- yüzü bul, izle, hizala ---
def yuzleri_bul(kareler, w: int, h: int) -> list[np.ndarray]:
    """Kare başına N x 11: kutu merkezi (x, y), boy, beş yüz noktası (x, y sırayla) (kaynak pikseli). kareler: BGR uint8."""
    import cv2

    bulucu = cv2.FaceDetectorYN.create(_dosya(*BULUCU), "", (w, h), ESIK, 0.3, 50)
    sonuc = []
    for k in kareler:
        b = bulucu.detect(k)[1]
        b = np.zeros((0, 15), np.float32) if b is None else b
        sonuc.append(np.concatenate([b[:, :2] + b[:, 2:4] / 2, b[:, 2:4].max(1, keepdims=True), b[:, 4:14]], 1).astype(np.float32))
    return sonuc


def yuz_izleri(bulgular, kesmeler=()) -> list[dict[int, np.ndarray]]:
    """Kareler boyunca aynı yüzü bağlar: [{kare: bulgu}]. Sahne kesmesinde iz biter, çok kısa izler atılır."""
    acik_iz, biten, kesmeler = [], [], set(kesmeler)
    for i, yuzler in enumerate(bulgular):
        if i in kesmeler:
            biten, acik_iz = biten + acik_iz, []
        bos = list(range(len(yuzler)))
        for iz in sorted(acik_iz, key=lambda z: -z[max(z)][2]):
            j = max(iz)
            son, uzaklik = iz[j], min(1.5, 0.45 + 0.15 * (i - j))
            aday = [n for n in bos if np.hypot(*(yuzler[n][:2] - son[:2])) < uzaklik * son[2] and 0.6 < yuzler[n][2] / son[2] < 1.7]
            if aday:
                n = min(aday, key=lambda n: np.hypot(*(yuzler[n][:2] - son[:2])))
                iz[i] = yuzler[n]
                bos.remove(n)
        biten += [z for z in acik_iz if i - max(z) > 6]
        acik_iz = [z for z in acik_iz if i - max(z) <= 6] + [{i: yuzler[n]} for n in bos]
    return [z for z in biten + acik_iz if len(z) >= EN_KISA_IZ]


def kesme_tasi(kesmeler, eski_fps: float, yeni_fps: float) -> list[int]:
    """Kare hızı RIFE ile değişmiş videoda sahne başlangıçları. RIFE kesmede ara kare uydurmaz, en yakın gerçek kareyi koyar:
    yeni sahne, kesmenin yarım kaynak kare öncesinde başlar (rife_interp)."""
    return [math.ceil((k - 0.5) * yeni_fps / eski_fps - 1e-6) for k in kesmeler]


def _yumusat(x: np.ndarray, s: float) -> np.ndarray:
    n = int(3 * s)
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / s) ** 2)
    return np.stack([np.convolve(np.pad(c, n, "edge"), k / k.sum(), "valid") for c in x.T], 1)


def _benzerlik(nokta: np.ndarray) -> np.ndarray:
    """Yüz noktalarını HEDEF_NOKTA'ya götüren döndürme + ölçek + kaydırma (en küçük kareler; kareden kareye sıçramaz)."""
    po, qo = nokta.mean(0), HEDEF_NOKTA.mean(0)
    p, q = nokta - po, HEDEF_NOKTA - qo
    c, s = (p * q).sum() / (p ** 2).sum(), (p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]).sum() / (p ** 2).sum()
    r = np.array([[c, -s], [s, c]])
    return np.c_[r, qo - r @ po].astype(np.float32)


def iz_yolu(iz: dict[int, np.ndarray]) -> tuple[int, np.ndarray, np.ndarray]:
    """(ilk kare, kare başına 2x3 hizalama, kare başına 0-1 güç). Yüz kaybolurken, yandan dönerken ve büyürken güç yumuşakça iner."""
    i = np.array(sorted(iz))
    n = np.arange(i[0], i[-1] + 1)
    v = np.stack([iz[j] for j in i]).astype(float)
    v = np.stack([np.interp(n, i, v[:, c]) for c in range(v.shape[1])], 1)
    # Koşudaki baş sallanmasını izlemek için az yumuşatılır: 0,8 kare ölçülen en iyisi (0: bulucu titriyor, 1,2: baş kutudan kayıyor)
    nokta, boy = _yumusat(v[:, 3:], 0.8).reshape(-1, 5, 2), _yumusat(v[:, 2:3], 2)[:, 0]
    gozler = np.hypot(*(nokta[:, 1] - nokta[:, 0]).T) / boy         # önden 0,35; tam yandan bakışta gözler üst üste biner
    guc = np.clip((SON - boy) / (SON - TAM), 0, 1) * np.clip((boy - EN_KUCUK) / 6, 0, 1) * np.clip((gozler - 0.05) / 0.08, 0, 1)
    guc = guc * np.array([np.abs(i - k).min() <= 1 for k in n], float)
    return int(n[0]), np.stack([_benzerlik(p) for p in nokta]), np.minimum(guc, _yumusat(guc[:, None], 2)[:, 0])


def _kareler(yol: str):
    import cv2

    cap = cv2.VideoCapture(yol)
    try:
        while True:
            var, k = cap.read()
            if not var:
                return
            yield k
    finally:
        cap.release()


# --- YuNet köpeği ve tilkiyi de yüz sayıyor (puanı insanla aynı); insan yüzü ağı tüyü bozar ---
def hayvan_payi(yuzler: np.ndarray, cihaz="cpu") -> float:
    """Hizalı yüzlerin (N x 512 x 512 x 3 RGB) köpek, kedi, tilki, ayı, tavşan, at, maymun gibi memeli olma olasılığı (ortanca).
    Kucağında köpek tutan insan 0,25-0,6 çıkar: emin olunmayan yüze dokunulmaz."""
    from torchvision.models import convnext_tiny

    ag = convnext_tiny(weights=None)
    ag.load_state_dict(torch.load(_dosya(*AYIRAN), map_location="cpu", weights_only=True))
    x = torch.from_numpy(yuzler).to(cihaz).permute(0, 3, 1, 2).float() / 255
    x = F.interpolate(x, size=(224, 224), mode="bicubic", antialias=True).clamp(0, 1)
    ort, sapma = (torch.tensor(v, device=cihaz).view(1, 3, 1, 1) for v in ((0.485, 0.456, 0.406), (0.229, 0.224, 0.225)))
    with torch.inference_mode():
        p = ag.to(cihaz).eval()((x - ort) / sapma).softmax(1)
    return float((p[:, 151:300].sum(1) + p[:, 330:389].sum(1)).median())        # ImageNet'in memeli sınıfları


# --- kareler arası titremeyi al ---
KOMSU = {1: 0.6, 2: 0.25}      # komşu karelerin ağırlığı (karenin kendisi 1)


def _akis(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """b'yi a'nın üstüne getiren kaydırma haritası; bozuk ama kararlı girdiden ölçülür."""
    import cv2

    kucuk = [cv2.resize(cv2.cvtColor(x, cv2.COLOR_RGB2GRAY), (256, 256), interpolation=cv2.INTER_AREA) for x in (a, b)]
    ak = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM).calc(*kucuk, None)
    ak = cv2.resize(ak, (KUTU, KUTU), interpolation=cv2.INTER_LINEAR) * (KUTU / 256)
    y, x = np.mgrid[:KUTU, :KUTU].astype(np.float32)
    return np.stack([x + ak[..., 0], y + ak[..., 1]], -1)


def ayrinti_birlestir(girdi: np.ndarray, onarilan: np.ndarray) -> np.ndarray:
    """Ağ her kareyi tek başına onarır, kırışık ve kıllar kareden kareye oynar. Eklenen ayrıntı (onarılan - girdi) yüzün hareketi
    izlenerek komşu karelerle ortalanır; girdisi benzemeyen komşu (göz kırpma, ağız açma) sayılmaz. Işık ve renk girdiden kalır."""
    import cv2

    def bulanik(x):
        return cv2.resize(cv2.GaussianBlur(cv2.resize(x, (32, 32), interpolation=cv2.INTER_AREA), (0, 0), 3), (KUTU, KUTU),
                          interpolation=cv2.INTER_CUBIC)

    ek = []
    for g, o in zip(girdi, onarilan):
        e = o.astype(np.float32) - g
        ek.append((e - bulanik(e)).astype(np.float16))

    def kare(t):
        top, ag = ek[t].astype(np.float32), 1.0
        for d, pay in KOMSU.items():
            for j in (t - d, t + d):
                if 0 <= j < len(girdi):
                    m = _akis(girdi[t], girdi[j])
                    g = cv2.remap(girdi[j], m, None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                    fark = cv2.blur(cv2.absdiff(g, girdi[t]).max(2).astype(np.float32), (25, 25))
                    a = (pay * np.exp(-(fark / 12) ** 2))[..., None]
                    top += a * cv2.remap(ek[j].astype(np.float32), m, None, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
                    ag = ag + a
        return np.clip(girdi[t] + top / ag, 0, 255).round().astype(np.uint8)
    with ThreadPoolExecutor(kodlayici.is_parcasi(24, 6)) as havuz:
        return np.stack(list(havuz.map(kare, range(len(girdi)))))


def _yer_ayir(isler: list, sayi: int) -> list:
    """Aynı karede en çok sayi yüz kalır, önce uzun izler. iş: (ilk kare, hizalama, güç, kareler, {kare: kırpık})."""
    secilen = []
    for ilk, m, guc, dolu, kirpik in isler:
        dolu = {n for n in dolu if sum(n in x[3] for x in secilen) < sayi}
        if len(dolu) >= EN_KISA_IZ:
            secilen.append((ilk, m, guc, dolu, {n: k for n, k in kirpik.items() if n in dolu}))
    return secilen


class YuzNet:
    """Videodaki küçük yüzleri önden onarır; yerine_koy büyütülmüş kareye yazar."""

    def __init__(self, video: str, w: int, h: int, kesmeler=(), cihaz="cuda", parti: int = 4):
        import cv2

        t = time.time()
        self.w, self.h, self.yama = w, h, {}            # kare: [(hizalama, güç, 512x512 yüz)]
        isler = []
        for iz in sorted(yuz_izleri(yuzleri_bul(_kareler(video), w, h), kesmeler), key=len, reverse=True):
            ilk, m, guc = iz_yolu(iz)
            isler.append((ilk, m, guc, {ilk + n for n in np.flatnonzero(guc > 0.02).tolist()}, {}))
        isler, self.kare = _yer_ayir(isler, 2 * YUZ_SAYISI), 0      # hayvanlar elenince insanlara yer kalsın
        if not isler:
            return
        for no, k in enumerate(_kareler(video)):
            for ilk, m, _, dolu, kirpik in isler:
                if no in dolu:
                    kirpik[no] = cv2.warpAffine(k, m[no - ilk], (KUTU, KUTU), flags=cv2.INTER_CUBIC,
                                                borderMode=cv2.BORDER_REFLECT)[..., ::-1].copy()
        ornek = lambda k: np.stack([k[n] for n in sorted(k)[::max(1, len(k) // 8)]])       # noqa: E731
        insan = [x for x in isler if hayvan_payi(ornek(x[4]), cihaz) < HAYVAN]
        if len(insan) < len(isler):
            print(f"[i] Yüz netleştirme: {len(isler) - len(insan)} yüz hayvan görünüyor, dokunulmadı", flush=True)
        isler = _yer_ayir(insan, YUZ_SAYISI)
        self.kare = sum(len(x[3]) for x in isler)
        if not isler:
            return
        yari = torch.device(cihaz).type == "cuda"
        ag = ag_yukle(_dosya(*AGIRLIK)).to(cihaz)
        for ilk, m, guc, _, kirpik in isler:
            nolar = sorted(kirpik)
            girdi, cikan = np.stack([kirpik[n] for n in nolar]), []
            kirpik.clear()                              # uzun 4K videoda bütün yüzler bellekte iki kez durmasın
            for i in range(0, len(nolar), parti):
                x = torch.from_numpy(girdi[i:i + parti]).to(cihaz).permute(0, 3, 1, 2).float() / 127.5 - 1
                with torch.inference_mode():
                    with torch.autocast("cuda", torch.float16, enabled=yari):
                        y = ag(x)
                    if not torch.isfinite(y).all():     # yarım duyarlık taştı
                        y = ag(x)
                cikan.append(((y.float().clamp(-1, 1) + 1) * 127.5).round().byte().permute(0, 2, 3, 1).cpu().numpy())
            cikan = np.concatenate(cikan)
            bol = [0, *(np.flatnonzero(np.diff(nolar) > 1) + 1), len(nolar)]       # arada kopan iz ayrı ayrı birleştirilir
            for a, b in zip(bol, bol[1:]):
                for n, yuz in zip(nolar[a:b], ayrinti_birlestir(girdi[a:b], cikan[a:b])):
                    self.yama.setdefault(n, []).append((m[n - ilk], float(guc[n - ilk]), yuz))
        del ag
        if yari:
            torch.cuda.empty_cache()
        print(f"[i] Yüz netleştirme: {len(isler)} yüz, {self.kare} kare, {time.time() - t:.1f} sn", flush=True)

    @torch.no_grad()
    def yerine_koy(self, y: torch.Tensor, ilk: int) -> torch.Tensor:
        """y: büyütülmüş kareler (B, 3, H, W; RGB 0..1), ilkinin numarası ilk. Yüzleri yerinde yazar."""
        H, W = y.shape[2:]
        ox, oy = self.w / W, self.h / H
        for b in range(len(y)):
            for m, guc, yuz in self.yama.get(ilk + b, ()):
                # büyük karedeki piksel -> kaynak piksel -> hizalı yüz
                a = m[:, :2] @ np.diag([ox, oy])
                t = m[:, 2] + m[:, :2] @ np.array([ox / 2 - 0.5, oy / 2 - 0.5])
                kose = (np.array([[0, 0], [KUTU, 0], [0, KUTU], [KUTU, KUTU]]) - t) @ np.linalg.inv(a).T
                x0, y0 = np.maximum(np.floor(kose.min(0)), 0).astype(int)
                x1, y1 = np.minimum(np.ceil(kose.max(0)) + 1, (W, H)).astype(int)
                if x1 <= x0 or y1 <= y0:
                    continue
                gy, gx = torch.meshgrid(torch.arange(y0, y1, device=y.device, dtype=torch.float32),
                                        torch.arange(x0, x1, device=y.device, dtype=torch.float32), indexing="ij")
                u = float(a[0, 0]) * gx + float(a[0, 1]) * gy + float(t[0])
                v = float(a[1, 0]) * gx + float(a[1, 1]) * gy + float(t[1])
                r = torch.hypot((u - 256) / 200, (v - 262) / 235)
                maske = ((1 - r) / 0.35).clamp(0, 1)
                maske = (maske * maske * (3 - 2 * maske) * guc)[None]
                p = torch.from_numpy(yuz).to(y.device).permute(2, 0, 1)[None].float() / 255
                boy = round(KUTU / max(1.0, float(np.hypot(a[0, 0], a[1, 0]))))
                if boy < KUTU:      # küçülürken kırışmasın
                    p = F.interpolate(p, size=(boy, boy), mode="bicubic", antialias=True)
                p = F.grid_sample(p, torch.stack([(u + 0.5) / 256 - 1, (v + 0.5) / 256 - 1], -1)[None], mode="bicubic",
                                  padding_mode="border", align_corners=False)[0].clamp(0, 1)
                yer = y[b, :, y0:y1, x0:x1]
                y[b, :, y0:y1, x0:x1] = (yer.float() * (1 - maske) + p * maske).to(y.dtype)
        return y
