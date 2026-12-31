"""Karedeki uydurma yazı: teknenin bordasında, tabelada, kamyonette modelin kendiliğinden yazdığı okunmaz harfler.

1 Ocak 2027, 200. prova: mavi balıkçı teknesinin burnunda üç sahnede üç ayrı uydurma ad vardı. "With a plain blank hull" ve "one solid blue from bow to stern" yazınca da
çıktı: sözle silinmiyor. Yerini 2,4 MB'lık yazı bulucu (PP-OCRv3, Apache 2.0) bulur; o da sıra sıra pencereyi ve ceket dikişini yazı sanabildiğinden denetçiye sorulur.
Kesilen parça kare modeline "yazısız" çizdirilir, yalnız harflerin üstüne konur.
"""
from __future__ import annotations

import hashlib
import os
import re
import urllib.request

ADRES = "https://huggingface.co/opencv/text_detection_ppocr/resolve/c299e81aedeaf5d4f741fccccea491fb32db005f/text_detection_en_ppocrv3_2023may.onnx"
OZET = "03f550c6b406fda8bf54bd8327815f6c7e2edd98cea02348c93d879254366587"
UZUN = 1920                 # bulucuya giden karenin uzun kenarı: 352x640 karede iki kat büyütülünce iki tekneden biri, üç katında üçü de bulundu
KABUL, EN_COK, EN_AZ = 0.7, 8, 0.0002
PARCA = 512                 # yeniden çizilen parçanın kenarı
YAKIN = 448                 # denetçiye gösterilen kırpığın kenarı
ESIK = 0.75                  # denetçinin "evet yazı" ve "hayır, kâğıt ya da saat değil" cevabının en azı
SILME = ("The same picture with the writing gone: every letter, word and number is removed, and the surface where they were is bare and clean, continuing in exactly the same color, texture "
         "and light. Everything else stays exactly the same.")
VAR = "Are there painted or printed letters or words in this image?"
KAGITTA = "Is there a clock face, a book, a newspaper, a map or a sheet of paper in this image?"
SORULAR = [("yazi", VAR, True), ("yazi", KAGITTA, False)]
# Yazının ya da rakamın istendiği sahne: formadaki numara, tahtaya yazılan söz
_ISTENIR = re.compile(r"\b(?:menus?|menu ?boards?|numbers?|numbered|numerals?|digits?|initials|monogram|inscription|inscribed|engraved|graffiti|chalkboard|blackboard|whiteboard|calendar|keyboard|scoreboard|"
                      r"(?:that|which)\s+(?:reads?|says?)|reading\s+[\"“']|spell(?:s|ing)|the\s+words?|the\s+letters?\s+[A-Z]\b|lettering)\b", re.I)


def istenir(metin: str) -> bool:
    return bool(_ISTENIR.search(metin))


def _dosya() -> str:
    """Bulucunun diskteki yeri; yoksa iner. Özeti tutmayan dosya kullanılmaz."""
    yol = os.path.join(os.environ.get("HF_HOME") or os.path.expanduser("~/.cache/huggingface"), f"yazi_bulucu_{OZET[:8]}.onnx")
    if not os.path.exists(yol):
        with urllib.request.urlopen(ADRES, timeout=20) as r:
            veri = r.read(8_000_000)
        if hashlib.sha256(veri).hexdigest() != OZET:
            raise ValueError("yazı bulucunun özeti tutmuyor")
        os.makedirs(os.path.dirname(yol), exist_ok=True)
        gecici = f"{yol}.{os.getpid()}"
        with open(gecici, "wb") as f:
            f.write(veri)
        os.replace(gecici, yol)
    return yol


def bulucu_yukle(yol: str = ""):
    """bul(gorsel) -> yazı satırlarının [(x0, y0, x1, y1)] kutuları, büyükten küçüğe; işlemcide kare başına yarım saniye."""
    import cv2
    import numpy as np

    ag = cv2.dnn.readNet(yol or _dosya())

    def bul(gorsel) -> list[tuple[int, int, int, int]]:
        g = np.asarray(gorsel.convert("RGB"))[:, :, ::-1]
        h, w = g.shape[:2]
        kat = UZUN / max(h, w)
        gen, yuk = max(32, round(w * kat / 32) * 32), max(32, round(h * kat / 32) * 32)
        ag.setInput(cv2.dnn.blobFromImage(cv2.resize(g, (gen, yuk), interpolation=cv2.INTER_CUBIC), 1 / 255 / 0.226, (gen, yuk), (103.5, 116.3, 123.7)))
        p = ag.forward()
        p = p.reshape(p.shape[-2:])
        return satirlar(p, w / gen, h / yuk, w, h)

    return bul


def satirlar(p, ex: float, ey: float, w: int, h: int) -> list[tuple[int, int, int, int]]:
    """Olasılık haritasından yazı satırları. Harita harflerin ortasını verir: kutu satırın boyuna göre büyütülür (DBNet'in kendi büyütmesi gibi)."""
    import cv2

    n, _, olcu, _ = cv2.connectedComponentsWithStats((p > 0.3).astype("uint8"))
    kutular = []
    for i in range(1, n):
        x, y, gen, yuk, alan = (int(v) for v in olcu[i])
        if float(p[y:y + yuk, x:x + gen].max()) < KABUL:
            continue
        pay = 1.6 * alan / (2 * (gen + yuk))
        kutu = (max(0, int((x - pay) * ex)), max(0, int((y - pay) * ey)), min(w, int((x + gen + pay) * ex) + 1), min(h, int((y + yuk + pay) * ey) + 1))
        if (kutu[2] - kutu[0]) * (kutu[3] - kutu[1]) >= EN_AZ * w * h:
            kutular.append(kutu)
    return sorted(kutular, key=lambda k: -(k[2] - k[0]) * (k[3] - k[1]))


def cevresi(kutu, w: int, h: int, kat: float = 3.0, en_az: int = 256) -> tuple[int, int, int, int]:
    """Yazının çevresiyle birlikte kesileceği kare alan; model yüzeyin nasıl sürdüğünü buradan görür."""
    kenar = min(w, h, max(en_az, int(kat * max(kutu[2] - kutu[0], kutu[3] - kutu[1]))))
    ox, oy = (kutu[0] + kutu[2]) // 2, (kutu[1] + kutu[3]) // 2
    x, y = min(max(0, ox - kenar // 2), w - kenar), min(max(0, oy - kenar // 2), h - kenar)
    return x, y, x + kenar, y + kenar


def yerine_koy(kare, yeni, alan, kutu, boy: int = 0):
    """Yeni parça yalnız yazının üstüne, kenarı yumuşatılarak konur. Rengi yazının hemen çevresindeki farka göre düzeltilir: bordada koyu bir dikdörtgen kalıyordu.
    boy: satırın yüksekliği; öbekte kenar ve çevre öbeğin değil satırın boyuyla ölçülür."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter

    boy = boy or kutu[3] - kutu[1]
    yumusak = max(2, boy // 6)
    ic = tuple(v + e * yumusak for v, e in zip(kutu, (-1, -1, 1, 1)))
    ust = kare.copy()
    ust.paste(yeni.convert("RGB").resize((alan[2] - alan[0], alan[3] - alan[1]), Image.LANCZOS), alan[:2])
    pay = max(4, boy // 2)
    x0, y0, x1, y1 = max(alan[0], ic[0] - pay), max(alan[1], ic[1] - pay), min(alan[2], ic[2] + pay), min(alan[3], ic[3] + pay)
    eski, cizilen = (np.asarray(g.convert("RGB"), dtype="float32")[y0:y1, x0:x1] for g in (kare, ust))
    halka = np.ones(eski.shape[:2], bool)
    halka[max(0, ic[1] - y0):max(0, ic[3] - y0), max(0, ic[0] - x0):max(0, ic[2] - x0)] = False
    yuzey = halka & (np.abs(cizilen - np.median(cizilen[~halka], axis=0)).max(-1) < 45)         # aynı boyanın sürdüğü yer: küpeşte, gökyüzü ve kuşak değil
    if yuzey.sum() >= 20:
        fark = np.clip(np.median((eski - cizilen)[yuzey], axis=0), -40, 40)
        ust.paste(Image.fromarray(np.clip(cizilen + fark, 0, 255).round().astype("uint8")), (x0, y0))
    maske = Image.new("L", kare.size, 0)
    ImageDraw.Draw(maske).rectangle(ic, fill=255)
    return Image.composite(ust, kare, maske.filter(ImageFilter.GaussianBlur(yumusak)))


def ortusur(a, b) -> bool:
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def _yuz(kutular) -> int:
    return sum((x[2] - x[0]) * (x[3] - x[1]) for x in kutular)


def obekle(kutular) -> list[tuple[tuple[int, int, int, int], int, int]]:
    """[(öbek kutusu, en uzun satırın boyu, satırların alanı)], büyükten küçüğe. Alt alta satırlar birlikte silinir: ilaç etiketinde satırlar tek tek silinince
    komşusu kutuya değdiği için dört satırın ikisi kaldı (31 Aralık)."""
    obekler = [[k] for k in kutular]
    degisti = True
    while degisti:
        degisti = False
        for i, a in enumerate(obekler):
            for j in range(i + 1, len(obekler)):
                if any(min(x[2], y[2]) - max(x[0], y[0]) >= 0.3 * min(x[2] - x[0], y[2] - y[0]) and max(x[1], y[1]) - min(x[3], y[3]) <= max(x[3] - x[1], y[3] - y[1])
                       for x in a for y in obekler[j]):
                    a += obekler.pop(j)
                    degisti = True
                    break
            if degisti:
                break
    cikan = [((min(k[0] for k in o), min(k[1] for k in o), max(k[2] for k in o), max(k[3] for k in o)), max(k[3] - k[1] for k in o), _yuz(o)) for o in obekler]
    return sorted(cikan, key=lambda o: -_yuz([o[0]]))


def sil(kare, bul, sor, ciz) -> tuple[object, int, int]:
    """(yazısı silinmiş kare, silinen, silinemeyen). sor(kırpık) SORULAR'ın puanlarını, ciz(parça, kaçıncı) parçanın yazısız hâlini verir.
    Yarısından çoğu silinen öbeğin artanı bir kez daha çizdirilir."""
    from PIL import Image

    silinen = kalan = 0
    isler = [(o, False) for o in obekle(bul(kare))[:EN_COK]]
    while isler:
        (kutu, boy, yazi), ikinci = isler.pop(0)
        puan = [1.0] if ikinci else sor(kare.crop(cevresi(kutu, *kare.size, 1.6, 64)).resize((YAKIN, YAKIN), Image.BICUBIC))
        if not puan or min(puan) < ESIK:
            continue
        alan = cevresi(kutu, *kare.size)
        parca, iyi = kare.crop(alan).resize((PARCA, PARCA), Image.LANCZOS), None
        for j in range(2):
            aday = yerine_koy(kare, ciz(parca, j), alan, kutu, boy)
            artan = [x for x in bul(aday) if ortusur(kutu, x)]
            if not artan:
                kare, silinen = aday, silinen + 1
                break
            iyi = min(iyi or (yazi, None, []), (_yuz(artan), aday, artan), key=lambda x: x[0])
        else:
            if not ikinci and iyi[0] < yazi / 2:
                kare = iyi[1]
                isler[:0] = [(o, True) for o in obekle(iyi[2])]
            else:
                kalan += 1
    return kare, silinen, kalan
