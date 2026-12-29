"""Karedeki el gerçek bir el mi? Avucu bulan ve 21 eklemi oturtan iki küçük ağ (MediaPipe'ın OpenCV zoo'daki hâli, Apache 2.0, 4'er MB); ikisi de
işlemcide, el başına milisaniyeler sürer. Eklemler oturmuyorsa ikinci ağ "burada el yok" der ve bu bozuk eli ele verir.

29 Aralık 2026, Mert: "eller kollar değişik duruyo ... her an bakılsın düzgün değilse gene yapılsın". Görüntüyü okuyan denetçi (Qwen) bozuk eli
sağlamından ayıramadı, dört ayrı soruda da aynı puanı verdi. Bu ölçü Susuz Göçebe'nin yapışık parmaklı üç eline 0,01-0,02, aynı ellerin
düzelmişlerine 0,73-0,98 verdi. Uzakta kalan ve parmakları örtülü sağlam el de düşük alabilir: puan eleme için değil, yeniden çizmek ve çizilenlerin
en iyisini seçmek içindir.
"""
from __future__ import annotations

import functools
import hashlib
import math
import os
import urllib.request

import numpy as np

KOK = "https://huggingface.co/opencv/{0}/resolve/{1}/{0}_2023feb.onnx"
AVUC = ("palm_detection_mediapipe", "78ff51c38496b7fc8b8ebdb6cc8c1abb02fa6c38427c6848254cdaba57fcce7c", "233e619dcea1759bf6de707b9b904fe30881ea55")
EKLEM = ("handpose_estimation_mediapipe", "db0898ae717b76b075d9bf563af315b29562e11f8df5027a1ef07b02bef6d81c", "4b2a0b446e5cf2f11fb6b2c7251091c035d2c1f7")
KLASOR = os.environ.get("MERT_EL_YARGICI", "/workspace/loras")
PAY = 3.2                   # bakılan kırpığın kenarı / elin uzun kenarı: bilek ve kol da görünür
KENAR = 512
AVUC_ESIK = 0.1             # bozuk elin avucu da bulunsun: kararı eklem ağı verir
SAGLAM = 0.8                # bundan yüksek puanlı el olduğu gibi kalır


def yolu(ad: str, ozet: str, surum: str = "main") -> str:
    """Ağı bir kez indirir; özeti tutmuyorsa kullanmaz."""
    hedef = os.path.join(KLASOR, f"{ad}_2023feb.onnx")

    def tamam() -> bool:
        if not os.path.isfile(hedef):
            return False
        with open(hedef, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest() == ozet

    if not tamam():
        os.makedirs(KLASOR, exist_ok=True)
        with urllib.request.urlopen(KOK.format(ad, surum), timeout=120) as c, open(hedef + ".yarim", "wb") as f:
            f.write(c.read())
        os.replace(hedef + ".yarim", hedef)
        if not tamam():
            raise RuntimeError(f"{ad} dosyası bozuk")
    return hedef


@functools.cache
def _aglar():
    import cv2

    return tuple(cv2.dnn.readNet(yolu(*x)) for x in (AVUC, EKLEM))


@functools.cache
def hazir() -> bool:
    """Ağlar inip açıldı mı? Olmazsa bu işte bir daha denenmez, eller yargıçsız çizilir."""
    try:
        return bool(_aglar())
    except Exception as exc:
        print(f"[otonom_el] el yargıcı açılamadı: {type(exc).__name__}: {str(exc)[:160]}", flush=True)
        return False


@functools.cache
def _capalar() -> np.ndarray:
    """Avuç bulucunun 2016 kutusunun orta noktaları (0-1)."""
    def izgara(n: int, kac: int):
        x = (np.arange(n) + 0.5) / n
        return np.stack([np.tile(np.repeat(x, kac), n), np.repeat(x, n * kac)], 1)
    return np.concatenate([izgara(24, 2), izgara(12, 6)])


def _calistir(ag, girdi: np.ndarray) -> list[np.ndarray]:
    ag.setInput(girdi.astype(np.float32)[None])
    return ag.forward(ag.getUnconnectedOutLayersNames())


def avuclar(resim: np.ndarray) -> list[tuple[float, np.ndarray, np.ndarray]]:
    """Kare biçimli RGB kırpıktaki avuçlar: [(puan, kutu (sol, üst, sağ, alt), 7 nokta)], puana göre."""
    import cv2

    boy = resim.shape[0]
    kutular, puanlar = _calistir(_aglar()[0], cv2.resize(resim, (192, 192), interpolation=cv2.INTER_AREA) / 255.0)
    if puanlar.shape[-1] != 1:
        kutular, puanlar = puanlar, kutular
    puan = 1 / (1 + np.exp(-np.clip(puanlar[0, :, 0].astype(np.float64), -50, 50)))
    secilen = []
    for n in np.argsort(-puan):
        if puan[n] < AVUC_ESIK:
            break
        x = kutular[0, n] / 192
        orta, yari = x[:2] + _capalar()[n], x[2:4] / 2
        kutu = np.concatenate([orta - yari, orta + yari]) * boy
        if all(_ortusme(kutu, y) < 0.3 for _, y, _ in secilen):
            secilen.append((float(puan[n]), kutu, (x[4:].reshape(7, 2) + _capalar()[n]) * boy))
    return secilen


def _ortusme(a, b) -> float:
    en, boy = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    ara = max(en, 0) * max(boy, 0)
    return ara / ((a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - ara + 1e-9)


def eklem_guveni(resim: np.ndarray, nokta: np.ndarray) -> float:
    """El, parmakları yukarı bakacak biçimde döndürülüp 224 piksellik kareye alınır; dönen, eklemlerin oturduğuna güven (0-1)."""
    import cv2

    aci = math.atan2(nokta[2][1] - nokta[0][1], nokta[2][0] - nokta[0][0]) + math.pi / 2          # avuç dibinden orta parmağın köküne
    c, s = math.cos(aci), math.sin(aci)
    don = np.array([[c, s], [-s, c]])
    donuk = nokta @ don.T
    sol, sag = donuk.min(0), donuk.max(0)
    en, boy = sag - sol
    orta, kenar = (sol + sag) / 2 + (0, -0.4 * boy), 3 * max(en, boy, 1.0)
    olcek = 224 / kenar
    kirpik = cv2.warpAffine(resim, np.c_[don * olcek, 112 - orta * olcek], (224, 224), flags=cv2.INTER_AREA if olcek < 1 else cv2.INTER_LINEAR)
    return float(_calistir(_aglar()[1], kirpik / 255.0)[1].ravel()[0])


def puan(kare, kutu) -> float:
    """Kutudaki (sol, üst, sağ, alt) elin puanı, 0-1; avuç hiç bulunmadıysa 0. kare: PIL görseli."""
    from PIL import Image

    x0, y0, x1, y1 = kutu
    kenar = min(max(x1 - x0, y1 - y0) * PAY, *kare.size)
    sol, ust = (min(max(o - kenar / 2, 0), sinir - kenar) for o, sinir in (((x0 + x1) / 2, kare.width), ((y0 + y1) / 2, kare.height)))
    kirpik = np.asarray(kare.convert("RGB").resize((KENAR, KENAR), Image.LANCZOS, box=(sol, ust, sol + kenar, ust + kenar)))
    olcek, pay = KENAR / kenar, 0.04 * KENAR
    icinde = [n for _, (a, b, c, d), n in avuclar(kirpik)
              if (x0 - sol) * olcek - pay <= (a + c) / 2 <= (x1 - sol) * olcek + pay and (y0 - ust) * olcek - pay <= (b + d) / 2 <= (y1 - ust) * olcek + pay]
    return max((eklem_guveni(kirpik, n) for n in icinde), default=0.0)
