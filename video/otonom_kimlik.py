"""Karedeki yüz, filmdeki kişinin yüzü mü? Yüzü bulan YuNet (MIT, 230 KB), yüzleri kıyaslayan SFace (Apache 2.0, 37 MB); ikisi de işlemcide, yüz
başına milisaniyeler sürer.

28 Aralık 2026: yirmi filmin karelerinde kişinin yüzü ana karedekine 0,15-0,50 benziyordu, aynı kurye üç sahnede üç ayrı adamdı. Ana karede yüz
boyun yalnız %6-10'u olduğu için modele kim olduğu ulaşmıyordu. Bu dosya ölçer; yüz portresini otonom_kareler çizdirir.
"""
from __future__ import annotations

import functools
import hashlib
import os
import urllib.request

import numpy as np

import otonom_yuz

OLCER_URL = "https://huggingface.co/opencv/face_recognition_sface/resolve/main/face_recognition_sface_2021dec.onnx"
OLCER_SHA = "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79"
OLCER = os.environ.get("MERT_YUZ_OLCER", "/workspace/loras/sface_2021dec.onnx")
EN_KUCUK = 0.045            # yüz boyu / kare boyu: 1280 piksellik karede 58 piksel. Daha küçük yüzde kimlik okunmaz
TEN_OKUNUR = 0.09           # tenin düzgünlüğü bundan küçük yüzde sorulmaz: 115 piksel altında her ten pürüzsüz görünür
DONUK = 0.35                # burnun iki gözün ortasından uzaklığı / göz arası: yandan görünen yüz aynı kişide de düşük puan alır
PORTRE = 512                # yüz portresinin kenarı (piksel)
BUYUK = 0.2                 # yüz boyu / kare boyu: bundan büyük yüz küçültülmüş karede aranır
PORTRE_KABUL = 0.33         # portrenin ana karedeki yüze en az benzerliği
KABUL = 0.40                # sahnedeki yüzün portreye en az benzerliği: aynı kişide 0,47-0,62, başka kişide en çok 0,28 (iki ayrı kişinin portreleri 0,44'e çıkabiliyor).
                            # 0,36 iken yüzü genişleyen bahçıvan geçti (arşiv karesinde 0,35); dört videonun önden görünen sağlam yüzleri en az 0,41 (2 Ocak)


def acik() -> bool:
    return os.environ.get("MERT_YUZ_KIMLIK", "1") != "0"


def olcer_yolu() -> str:
    """Yüz kıyaslayıcıyı bir kez indirir; özet tutmazsa kullanmaz."""
    def tamam() -> bool:
        if not os.path.isfile(OLCER):
            return False
        with open(OLCER, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest() == OLCER_SHA

    if not tamam():
        os.makedirs(os.path.dirname(OLCER), exist_ok=True)
        with urllib.request.urlopen(OLCER_URL, timeout=120) as c, open(OLCER + ".yarim", "wb") as f:
            f.write(c.read())
        os.replace(OLCER + ".yarim", OLCER)
        if not tamam():
            raise RuntimeError("yüz kıyaslayıcı dosyası bozuk")
    return OLCER


def donuklugu(nokta) -> float:
    """YuNet'in beş noktasından (iki göz, burun, iki ağız kenarı) yüzün ne kadar yana döndüğü: karşıdan 0, tam yandan 1'in üstü."""
    (ax, ay), (bx, by), (cx, cy) = nokta[0], nokta[1], nokta[2]
    arasi = float(np.hypot(bx - ax, by - ay))
    # Başı eğik kişide de ölçülsün diye uzaklık gözlerin doğrultusunda alınır
    return abs((cx - (ax + bx) / 2) * (bx - ax) + (cy - (ay + by) / 2) * (by - ay)) / max(arasi * arasi, 1e-6)


@functools.cache
def _olcer():
    import cv2

    return cv2.FaceRecognizerSF.create(olcer_yolu(), "")


def yuz_izi(resim_bgr, yunet_satiri) -> np.ndarray:
    """Yüzün 128 sayılık birim vektörü; iki yüzün benzerliği iç çarpımlarıdır. yunet_satiri: YuNet'in yüz başına verdiği 15 sayı."""
    iz = np.asarray(_olcer().feature(_olcer().alignCrop(resim_bgr, np.asarray(yunet_satiri, np.float32))), np.float32).ravel().copy()
    return iz / max(float(np.linalg.norm(iz)), 1e-6)


def kiyas_yukle():
    """Dosya eksikse iş başlamadan düşer. gorsel (PIL) -> [{"boy": yüz boyu / kare boyu, "kutu": (sol, üst, en, boy), "donuk", "iz": birim vektör}], büyükten küçüğe."""
    import cv2

    _olcer()
    bulucu = cv2.FaceDetectorYN.create(otonom_yuz.bulucu_yolu(), "", (320, 320), otonom_yuz.ESIK, 0.3, 50)

    def yuzler(gorsel) -> list[dict]:
        asil = np.asarray(gorsel.convert("RGB"))[..., ::-1].copy()
        sonuc: list[dict] = []
        # Yakın plandaki büyük yüz tam boyda 0,34-0,77 puan alıp kaçıyor, küçültülünce 0,9'un üstünde; küçük yüz ise büyütülünce bulunuyor
        for boy, en_az in ((480, BUYUK), (max(1200, asil.shape[0]), 0.0)):
            oran = boy / asil.shape[0]
            k = cv2.resize(asil, None, fx=oran, fy=oran, interpolation=cv2.INTER_AREA if oran < 1 else cv2.INTER_CUBIC) if oran != 1 else asil
            bulucu.setInputSize((k.shape[1], k.shape[0]))
            bulunan = bulucu.detect(k)[1]
            for x in [] if bulunan is None else bulunan:
                sol, ust, en, yuk = kutu = tuple(float(v) / oran for v in x[:4])
                if yuk / asil.shape[0] < en_az or any(y["kutu"][0] < sol + en / 2 < y["kutu"][0] + y["kutu"][2] and y["kutu"][1] < ust + yuk / 2 < y["kutu"][1] + y["kutu"][3]
                                                     for y in sonuc):
                    continue
                nokta = np.asarray(x[4:14], np.float32).reshape(5, 2) / oran
                sonuc.append({"boy": yuk / asil.shape[0], "kutu": kutu, "donuk": donuklugu(nokta), "iz": yuz_izi(k, x)})
        return sorted(sonuc, key=lambda y: -y["boy"])

    return yuzler


def yuz_kirp(gorsel, yuz: dict, pay: float = 2.3):
    """Yüzün çevresindeki kare, saç ve omuz da içinde, PORTRE boyunda: karede 80 piksel olan yüz modele büyük ulaşır. Karenin dışına taşmaz."""
    from PIL import Image

    x, y, en, boy = yuz["kutu"]
    kenar = round(min(max(en, boy) * pay, *gorsel.size))
    sol, ust = (round(min(max(orta - kenar / 2, 0), sinir - kenar)) for orta, sinir in zip((x + en / 2, y + boy * 0.55), gorsel.size))
    return gorsel.convert("RGB").crop((sol, ust, sol + kenar, ust + kenar)).resize((PORTRE, PORTRE), Image.LANCZOS)


def benzerlik(a: dict, b: dict) -> float:
    return float(np.dot(a["iz"], b["iz"]))


def eslestir(yuzler: list[dict], portreler: list[dict]) -> list[tuple[dict, float] | None]:
    """Portre başına (kareki yüzü, benzerlik); iki kişiye aynı yüz verilmez. Yüzden çok portre varsa artan None."""
    cift = sorted(((benzerlik(y, p), i, j) for i, y in enumerate(yuzler) for j, p in enumerate(portreler)), reverse=True)
    sonuc: list[tuple[dict, float] | None] = [None] * len(portreler)
    alinan: set[int] = set()
    for puan, i, j in cift:
        if i not in alinan and sonuc[j] is None:
            sonuc[j] = (yuzler[i], puan)
            alinan.add(i)
    return sonuc
