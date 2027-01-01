"""Videoya gerçek ten, saç, kumaş ve taş dokusu verir (FLUX.2 klein 4B, Apache-2.0; ilk kareleri çizen modelin kendisi).

Video modeli 468x832 çizer; büyütme ağı kenarı keskinleştirir ama gözeneği, saç telini, dokumayı bilemez, görüntü "plastik" kalır.
Burada her sahneden seçilen birkaç kare klein'e yeniden çizdirilir (aynı yüz, duruş ve ışık, gerçek doku), çizilen doku optik akışla
aradaki karelere taşınır. Işık ve renk her karede videonun kendisinden gelir; akışın tutmadığı yer olduğu gibi kalır.
- Çizimler birbirinden habersiz olursa kumaşın deseni, montun cebi çizimden çizime değişiyordu: her çizimin girdisine önceki çizimin
  taşınmış dokusu konur. Önceki çizimi ikinci örnek resim olarak vermek denendi, önceki karenin kolunu da çizdi.
- Metinde ten, saç, kumaş sayılmaz: "real skin texture, single hairs" yazınca ejderhanın pullu başı kedi tüyüyle kaplandı.
- Ağız ve göz iki çizim arasında açılıp kapanır, akış bunu yüzün geri kalanıyla kaydırıp örtüyordu (gülen adamın dişleri kapalı dudakla
  kaplandı): çizilen kareden sonra değiştikleri yerde videodaki hâlleri kalır. Küçük yüzde bu yapılmaz: videonun orada gözü ve ağzı zaten
  her karede başka bir bulanıklık, çizimin gözü ise yüzü aynı kişi olarak tutuyor (koşan adam).
- Kareden kareye 8 pikselden hızlı giden el ve yüz burada tutmaz, onu hizli_ciz çizer.

Üç adım: planla (cv2, işlemci) -> ciz (diffusers, kare ortamı) -> Doku.yerine_koy (hd60'ın içinde, büyütülmüş karede).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from itertools import pairwise, product
from pathlib import Path

import numpy as np

import kodlayici

METIN = ("The exact same photograph, with the same subjects, the same faces and expressions, the same pose, framing, colours and light, but captured "
         "by a better camera: every surface keeps exactly the material it already has and shows its true fine texture, down to the smallest natural "
         "detail. Crisp natural film still.")
KISA = 720                  # çizimin kısa kenarı; 576'da doku biraz yumuşak kaldı
ARALIK = (4, 24)            # iki çizim arası en az ve en çok kare
ORTU = 0.70                 # aradaki her karenin ayrıntılı yerinin en az bu kadarı bir uçtan taşınabilmeli
SURE = float(os.environ.get("MERT_DOKU_SN", "0"))       # 0: videonun saniyesi başına SURE_KAT
SURE_KAT = 36               # 15 saniyelik video 23 kare, 20 baş, 40 el çizdirir; eller en sona kalır, yetmezse sahneler değil onlar atlanır
AGIZ_GOZ = 5, 9             # ağız ya da göz çizilen kareden bu kadar ton ayrılan yerde dokusu azalmaya başlar, biter
YUZ_EN = 75, 110            # yüz eni, video pikseli: ağız ve göz kuralı birincide başlar, ikincide bütünüyle geçerli
BANT = 1.5, 5                # dokunun iki kademesi, 720'lik çizimde piksel
ISIK = 0.006                # ışık farkının kenara saygısı; küçüldükçe çizimin iri ayrıntısı da videoya uyar
# Kimlik: klip ilerledikçe yüz başka birine dönüyordu (Çakıl'ın aynı sahnesinde ilk yüze benzerlik 5 saniyede 1,00'dan 0,06'ya indi; aynı
# kişinin sınırı 0,36). Çizilen karede her baş ayrıca büyütülür, o kişinin kendi portresiyle klein'e verilir, yalnız baş yerine konur.
METIN_BAS = METIN + (" The person is exactly the person in the second image: the same face from the forehead to the chin, the same eyes, nose, mouth and "
                     "skin, the same hair colour, hair length and hairline, the same age. Only the head changes; the pose, the head angle, the "
                     "expression, the clothes and the background stay exactly as in the first image.")
# Karanlıkta kalan çeneye sakal kılı çizildi, on dört yaşındaki çocukta bile: kadına, çocuğa ve sakalı tıraşlı adama teni ayrıca söylenir
METIN_SAKALSIZ = METIN_BAS.replace("mouth and skin,", "mouth and skin, the same hairless cheeks, chin, jaw and neck,")
_SAKALLI = re.compile(r"\b(?:beard\w*|mo?usta(?:che|ch)\w*|goatee|stubb\w+|sideburns|whiskers|unshaven)\b", re.I)
_SAKALSIZ = re.compile(r"\b(?:wom[ae]n|girls?|lad(?:y|ies)|female|(?:grand)?(?:mother|daughter|ma)|sister|aunt|wife|widow|bride|queen|princess|heroine|witch|she|her|boys?|"
                       r"child(?:ren)?|kids?|toddler|bab(?:y|ies)|infant|teen\w*|adolescent|schoolboy|(?:clean|freshly)[- ]shaven|(?<!ty[- ])(?:\d|1[0-7]|one|two|three|four|five|six|seven|"
                       r"eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen)[- ]years?[- ]old)\b", re.I)
# Gerçekçi tarzda insanları klein değil Z-Image çizer (otonom_gercek): klein teni, saçı ve kumaşı yağlı boya gibi bırakıyordu (Mert, 29 Aralık: "çizgi film
# kalitesinde"). klein başı portresindeki kişiye döndürür, o çizim de Z-Image'dan geçer. Arka plan eskisi gibi ilk karenin dokusunu taşır: bütün kare
# Z-Image'a verilince tuğla duvar her çizimde biraz daha eridi, duvara olmayan bir lamba geldi.
GERCEK_GUC = 0.3            # 9 adımın son üçü; bir fazlasında ağız kapandı, ıslak saç kurudu, monta her çizimde başka leke geldi
# Eller: karenin bütünü çizilirken 40-100 piksellik elin parmakları bitişik kalıyordu. Her el bilekten bulunur, büyütülüp sahnenin kendi metniyle ayrıca çizilir
INSAN_EN_AZ = 0.003         # bulucu bir karede insanı kaçırırsa önceki çizimden taşınan yeri kullanılır; karenin bu kadarı da kalmadıysa insan çıkıp gitmiştir
EL_UYUM = 0.75                          # çizilen elin kırpığı öncekine en az bu kadar benzemeli: duruş ve tutulan eşya aynı kalsın
KAYAN = 18, 34                          # taşınan çizimin altındaki video bu kadar ton değiştiyse (parmak kapandı) o yer bırakılmaya başlar, bırakılır
ESNEME = 2                              # akışın kendi titremesi esneme sayılmasın diye önce bu kadar yumuşatılır (yarım boyda piksel)
# Demircinin kazağı ve önlüğü yarım saniyede dokusunun üçte ikisini yitirdi (7,4'ten 2,6'ya; duran duvar 2,2'den 1,8'e, 30 Aralık alz5c0g9): insan her
# çizimde baştan, videonun yumuşak hâlinden çiziliyordu. Güvenle taşınan ve yenisinden belirgin keskin olan yerde önceki çizim kalır.
KESKIN_GUVEN, KESKIN_ORAN = (0.35, 0.70), (1.03, 1.25)
KUTU = 512                  # büyütülen başın çizildiği boy
GURULTU, BAS_ADIM = (0.85, 0.96), 4     # başın çizimi videodakinin bu kadar gürültülüsünden başlar: yüz zaten oysa, kaymışsa (384'lük çizimde)
# Kazana eğilen demirci 0,96'da başını kaldırıp portresi gibi kameraya baktı (yüz eninin %22'si), 0,85'te eğik ve önüne bakar kaldı (%3; 30 Aralık)
DURUS, DURUS_GURULTU = 0.07, (0.91, 0.85)   # çizilen yüz klipteki yerinden yüz eninin bu kadarından çok kaydıysa bu gürültülerle yeniden çizilir
TUTULAN = 0.75              # ağız ve göz bu gürültüye inene kadar videodaki gibi tutulur
BAS_KAT = 2.2               # baş kutusunun kenarı / yüzün eni: saç, sakal ve boyun da içinde
BAS_EN = 20                 # bundan dar yüzde (video pikseli) kim olduğu okunmuyor
YUZ_EMIN = 0.80             # izin ortanca puanı: gerçek yüzde en az 0,83; yüz sanılan fener camında 0,65-0,76
BAS_ORTU = 0.90             # aradaki karelerde başın en az bu kadarı bir uçtan taşınabilmeli; 0,84'te kamera yaklaşırken videonun koyu saçı görünüyordu
BAS_DELIK = 0.60            # yüzün hiçbir yeri (kutunun 8'de 1'i) bundan az örtülmesin: eğilen başın şakağında videonun kendi başı saç izi gibi göründü
BAS_KABUL = 0.12, 0.40      # çizilen baş portreye en az bu kadar benzemeli: yandan görünen ya da erimiş yüzde (aynı kişi de 0,1-0,3 alır), öndekinde
BAS_DONUS = 0.16            # göz, burun, ağız yüz eninin en çok bu kadarı kayabilir: fazlası başın dönmesidir
BENZER = 0.62               # portreye bundan çok benzeyen yüz zaten odur, yalnız teni tazelenir


# --- 1: hangi kareler çizilecek, doku nereye taşınacak (cv2) ---
_yerel = threading.local()


def _akis(a, b):
    """a(x) = b(x + akış)"""
    import cv2
    if not hasattr(_yerel, "ag"):
        _yerel.ag = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
    return _yerel.ag.calc(a, b, None)


def _yerler(h: int, w: int):
    return np.dstack(np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)))


def _tasi(x, w):
    import cv2
    return cv2.remap(x, w[..., 0], w[..., 1], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


def _guven(a, b, w):
    """b, w ile taşınınca a'ya ne kadar oturuyor (0..1). Düz yerde (gök) benzerlik ölçülemez, parlaklığın tutması yeter."""
    import cv2
    h, g = a.shape[:2]
    bul = lambda x: cv2.GaussianBlur(x, (0, 0), 3)            # noqa: E731
    a, b = a.astype(np.float32), _tasi(b, w).astype(np.float32)
    ma, mb = bul(a), bul(b)
    va, vb = np.maximum(bul(a * a) - ma * ma, 0), np.maximum(bul(b * b) - mb * mb, 0)
    benzer = (bul(a * b) - ma * mb) / np.sqrt((va + 2) * (vb + 2))
    icinde = (w[..., 0] > 1) & (w[..., 0] < g - 2) & (w[..., 1] > 1) & (w[..., 1] < h - 2)
    return np.maximum(np.clip((benzer - 0.4) / 0.3, 0, 1), np.clip((3 - np.sqrt(va)) / 2, 0, 1)) * np.clip((14 - np.abs(ma - mb)) / 8, 0, 1) * icinde


def _zincir(gri, akis, a: int, b: int, duzelt: bool = True):
    """a karesinden b'ye doğru her kare için (a'daki yeri, güven). akis[i]: i. karenin a yönündeki komşusuna akışı."""
    yer = _yerler(*gri[0].shape)
    w, yon = yer, 1 if b > a else -1
    for i in range(a + yon, b + yon, yon):
        w = _tasi(w, yer + akis[i])
        if duzelt:                                            # küçük hatalar birikip dokuyu kaydırmasın
            w = _tasi(w, yer + _yumusak(_akis(gri[i], _tasi(gri[a], w))))
        yield i, w, _guven(gri[i], gri[a], w)


def _yuz_bulucu():
    """(resim, puan eşiği) -> YuNet bulguları: kutu (x, y, en, boy), iki göz, burun, iki ağız köşesi, puan"""
    import cv2
    from yuz_netlik import BULUCU, _dosya
    yol = _dosya(*BULUCU)

    def bul(resim, esik: float):
        b = cv2.FaceDetectorYN.create(yol, "", resim.shape[1::-1], esik, 0.3, 50).detect(resim)[1]
        return [] if b is None else b
    return bul


def _kimlik():
    """otonom_kimlik: iki yüz aynı kişinin mi. Bu dosya kendi klasöründen de hd60'ın içinden de koşar, oralardan bir üst klasör görünmez."""
    if (ust := str(Path(__file__).resolve().parents[1])) not in sys.path:
        sys.path.append(ust)
    import otonom_kimlik
    return otonom_kimlik


def _yuz_yerleri(b) -> list[tuple]:
    """Bir yüzün ağzı ve iki gözü: (x, y, yarı en, yarı boy, kuralın payı). Yandan yüzde ağız köşeleri birbirine yaklaşır, en az yüz eninin beşte
    biri alınır. Küçük yüzde boş."""
    en, boy, nokta = b[2], b[3], np.asarray(b[4:14], np.float32).reshape(5, 2)
    x, y = nokta[3:].mean(0)
    pay = min(1.0, float(en - YUZ_EN[0]) / (YUZ_EN[1] - YUZ_EN[0]))
    return [] if pay <= 0 else [(x, y + 0.03 * boy, max(0.2 * en, 0.7 * float(np.hypot(*(nokta[3] - nokta[4])))), 0.16 * boy, pay),
                                *((x, y, 0.17 * en, 0.09 * boy, pay) for x, y in nokta[:2])]


def _agiz_goz(kareler, yuzler, a: int, zincir):
    """_zincir'in güveni: çizilen a karesinden sonra açılan, kapanan, dönen ağız ve gözün değişen yerinde düşer. Ölçülen, taşınan karenin
    videodakinden kaç ton ayrıldığı; soluk yüzde aynı değişim daha az ton tutar. Bu karedeki göze de, a'daki gözün bu karede düştüğü yere de bakılır:
    kalkan başta akış geride kalınca a'nın gözleri alına konuyor, dört göz görünüyordu (30 Aralık, alz5c0g9, 11,4. saniye)."""
    import cv2
    for i, w, g in zincir:
        kat, yerler = np.ones(g.shape, np.float32), []
        for x, y, rx, ry, pay in yuzler[i]:
            yerler.append((x, y, rx, ry, pay, None))
        for x, y, rx, ry, pay in yuzler[a]:
            uzak = np.hypot((w[..., 0] - x) / rx, (w[..., 1] - y) / ry)
            if (uzak < 1).any():
                yy, xx = np.nonzero(uzak < 1)
                yerler.append((float(xx.mean()), float(yy.mean()), rx, ry, pay, uzak))
        for x, y, rx, ry, pay, uzak in yerler:
            s, bosluk = max(1, rx / 8), 1.5 * rx
            kesit = tuple(slice(max(0, int(m - r - bosluk)), max(0, int(m + r + bosluk) + 1)) for m, r in ((y, ry), (x, rx)))
            p, q = (k.astype(np.float32) for k in (kareler[i][kesit], _tasi(kareler[a], w[kesit]) if g[kesit].size else g[kesit]))
            if min(p.shape[:2]) < 3:
                continue
            p, q = (cv2.GaussianBlur(k, (0, 0), s) - cv2.GaussianBlur(k, (0, 0), 5 * s) for k in (p, q))
            if uzak is None:
                yy, xx = np.ogrid[:p.shape[0], :p.shape[1]]
                uzak = np.hypot((xx + kesit[1].start - x) / rx, (yy + kesit[0].start - y) / ry)
            else:
                uzak = uzak[kesit]
            fark = np.abs(p - q).max(2) * np.clip(25 / (p[uzak < 1].std() + 1e-3), 1, 3) if (uzak < 1).any() else np.zeros(p.shape[:2], np.float32)
            fark = cv2.dilate(fark, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * round(2 * s) + 1,) * 2))
            fark = np.clip((cv2.GaussianBlur(fark, (0, 0), s) * pay - AGIZ_GOZ[0]) / (AGIZ_GOZ[1] - AGIZ_GOZ[0]), 0, 1)
            kat[kesit] = np.minimum(kat[kesit], 1 - fark * np.clip((1.3 - uzak) / 0.3, 0, 1))
        yield i, w, g.astype(np.float32) * kat


def _yumusak(f, s: float = 1.5):
    import cv2
    return cv2.GaussianBlur(f, (0, 0), s)


def _asil_oturt(kare, asil, boy):
    """Sahne için çizilen asıl karenin klibin ilk karesine oturtulmuş hâli, boy = (en, boy) büyüklüğünde; tutmuyorsa None. Klibin ilk karesi
    asıl karenin ta kendisidir ama saçın, sakalın, kumaşın ayrıntısından %78-83'ü kalır ve kadraj ~%3 yakındır (24 Aralık, üç klip)."""
    import cv2
    h, w = kare.shape[:2]
    a, b = cv2.cvtColor(cv2.resize(asil, (w, h), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY), cv2.cvtColor(kare, cv2.COLOR_BGR2GRAY)
    orb = cv2.ORB_create(3000)
    (na, ia), (nb, ib) = (orb.detectAndCompute(x, None) for x in (a, b))
    es = [] if ia is None or ib is None else cv2.BFMatcher(cv2.NORM_HAMMING, True).match(ib, ia)
    if len(es) < 60:
        return None
    m, uyan = cv2.estimateAffinePartial2D(np.float32([nb[x.queryIdx].pt for x in es]), np.float32([na[x.trainIdx].pt for x in es]),
                                          method=cv2.RANSAC, ransacReprojThreshold=2)
    if m is None or uyan.mean() < 0.3 or not 0.85 < np.hypot(m[0, 0], m[0, 1]) < 1.15:
        return None
    yer = _yerler(h, w)
    yer = (yer @ m[:, :2].T + m[:, 2]).astype(np.float32)     # klibin her pikselinin asıl karedeki yeri
    yer = _tasi(yer, _yerler(h, w) + _yumusak(_akis(b, _tasi(a, yer)), 3))
    doku = cv2.blur(np.abs(cv2.Laplacian(b, cv2.CV_32F)), (9, 9))
    if float((_guven(b, a, yer) * doku).sum() / doku.sum()) < 0.75:
        return None
    x = cv2.resize(yer, boy, interpolation=cv2.INTER_LINEAR)
    return cv2.remap(asil, (x[..., 0] + 0.5) * asil.shape[1] / w - 0.5, (x[..., 1] + 0.5) * asil.shape[0] / h - 0.5, cv2.INTER_LANCZOS4,
                     borderMode=cv2.BORDER_REPLICATE)


def _bas_kutusu(b, en: int, boy: int) -> tuple[float, float, float]:
    """YuNet satırından başın kare kutusu: (sol, üst, kenar), görüntünün içinde."""
    x, y, w, h = (float(v) for v in b[:4])
    kenar = min(max(w, 0.85 * h) * BAS_KAT, en, boy)
    return min(max(x + w / 2 - kenar / 2, 0), en - kenar), min(max(y + 0.47 * h - kenar / 2, 0), boy - kenar), kenar


def _yuz_izleri(bulgular) -> list[dict]:
    """Aynı yüzün art arda karelerdeki bulguları: [{kare: YuNet satırı}]. Bir iki karede kaybolan yüz (kırpışma, el) izi koparmaz; yüz sanılan
    eşya elenir, üstüne insan başı çizilmesin."""
    izler: list[dict] = []
    for i, satirlar in enumerate(bulgular):
        acik = [j for j, iz in enumerate(izler) if i - max(iz) <= 12]
        for b in sorted(satirlar, key=lambda b: -b[2]):
            if b[14] < 0.6 or b[2] < BAS_EN:
                continue
            uzak = {j: float(np.hypot(b[0] + b[2] / 2 - o[0] - o[2] / 2, b[1] + b[3] / 2 - o[1] - o[3] / 2)) / max(b[2], o[2])
                    for j in acik for o in [izler[j][max(izler[j])]]}
            yakin = min(uzak, key=uzak.get, default=None)
            if yakin is not None and uzak[yakin] < 0.7:
                izler[yakin][i] = b
                acik.remove(yakin)
            else:
                izler.append({i: b})
    return [iz for iz in izler if len(iz) >= 6 and np.median([b[14] for b in iz.values()]) >= YUZ_EMIN]


def _satir(iz: dict, i: int):
    """İzin i. karedeki satırı; o karede bulunamadıysa iki komşusunun arası."""
    if i in iz:
        return iz[i]
    a, c = max(k for k in iz if k < i), min(k for k in iz if k > i)
    return iz[a] + (iz[c] - iz[a]) * (i - a) / (c - a)


def _kim_kim(izler: list[dict], puan, kisi: int) -> list[int | None]:
    """Her yüz izinin kime ait olduğu (kişinin sırası). puan[iz][kişi]: portreye benzerlik. Sahnede tek kişi ve aynı anda tek yüz varsa yüz ne
    kadar kaymış olursa olsun odur: düzeltilecek olan tam da bu kaymadır. Yoksa toplam benzerliği en yüksek paylaşım; aynı anda görünen iki
    yüz aynı kişi olamaz, paylaşım açık ara önde değilse hiçbirine dokunulmaz (yoldan geçene kahramanın yüzü takılmasın)."""
    birlikte = [(a, b) for a in range(len(izler)) for b in range(a) if min(max(izler[a]), max(izler[b])) - max(min(izler[a]), min(izler[b])) > 5]
    if kisi == 1 and not birlikte:
        return [0] * len(izler)
    if not kisi or len(izler) > 6:
        return [None] * len(izler)
    olasi = sorted(((sum(puan[a][k] - 0.2 for a, k in enumerate(p) if k is not None), p) for p in product([*range(kisi), None], repeat=len(izler))
                    if not any(p[a] is not None and p[a] == p[b] for a, b in birlikte)), key=lambda x: -x[0])
    return list(olasi[0][1]) if len(olasi) < 2 or olasi[0][0] - olasi[1][0] >= 0.05 else [None] * len(izler)


def sahne_plani(gri, geri, ileri, ortu: float = ORTU, baslar=None, sart=()) -> list[int]:
    """Çizilecek kareler: aradaki her karenin ayrıntılı yeri iki uçtan en az biriyle örtülür. geri[i]: i'den i-1'e, ileri[i]: i'den i+1'e akış.
    baslar[i]: i. karede kimliği tutulan başların kutuları, onlar daha sıkı örtülür. sart: çizilmesi gereken kareler (yüzün göründüğü an).
    Yarım boyda ve akışı düzeltmeden ölçülür: karar için yeter, dört kat ucuz."""
    import cv2
    n, son = len(gri), len(gri) - 1
    if n < 2:
        return [0]
    kucuk = [cv2.resize(g, (g.shape[1] // 2, g.shape[0] // 2), interpolation=cv2.INTER_AREA) for g in gri]
    yarim = lambda f: None if f is None else cv2.resize(f, kucuk[0].shape[1::-1], interpolation=cv2.INTER_AREA) / 2      # noqa: E731
    geri, ileri, ayrinti = [yarim(f) for f in geri], [yarim(f) for f in ileri], []
    for g in kucuk:
        g = g.astype(np.float32)
        ayrinti.append(np.clip(np.sqrt(np.maximum(cv2.blur(g * g, (9, 9)) - cv2.blur(g, (9, 9)) ** 2, 0)) / 8, 0.1, 1))

    yy, xx = np.mgrid[-3.5:4, -3.5:4]                          # başın kutusu 8x8 hücre, yüz ortadaki elips
    yuz = np.hypot(xx / 2.4, yy / 3) < 1

    def ortulu(bas) -> bool:
        return float(bas.mean()) >= BAS_ORTU and cv2.resize(bas.astype(np.float32), (8, 8), interpolation=cv2.INTER_AREA)[yuz].min() >= BAS_DELIK

    def yeter(i: int, guven) -> bool:
        return (float((guven * ayrinti[i]).sum() / ayrinti[i].sum()) >= ortu and
                all(ortulu(guven[int(y / 2):int((y + k) / 2) + 1, int(x / 2):int((x + k) / 2) + 1]) for x, y, k in (baslar[i] if baslar else ())))
    secilen = [0]
    while secilen[-1] < son:
        a = secilen[-1]
        c = son if son - a < sum(ARALIK) else a + ARALIK[1]
        c = min([c, *(x for x in sart if a + ARALIK[0] <= x <= son - ARALIK[0])])
        sag = {i: guven for i, _, guven in _zincir(kucuk, geri, a, c, False)}
        while c > a + ARALIK[0]:
            if all(yeter(i, np.maximum(sag[i], guven)) for i, _, guven in _zincir(kucuk, ileri, c, a + 1, False)):
                break
            c = max(a + ARALIK[0], a + int((c - a) * 0.7))
        if 0 < son - c < ARALIK[0]:                           # sahnenin sonunda birkaç kare için ayrı çizim yapılmaz
            c = son if son - a < 2 * ARALIK[0] else son - ARALIK[0]
        secilen.append(c)
    return secilen


def _yaz(yol: str, zincir, uc: int):
    """Taşıma haritaları yarım boyda, kareden uzaklık olarak (1/64 piksel) saklanır. Çizilen karenin kendi güveni komşusununkidir: hızlı
    giden el yalnız çizilen karede netleşip bir kare parlamasın."""
    import cv2
    kareler, kayma, guven = [], [], []
    for i, w, g in zincir:
        h, en = g.shape
        kucult = lambda x: cv2.resize(x, (en // 2, h // 2), interpolation=cv2.INTER_AREA)       # noqa: E731
        kareler.append(i)
        kayma.append(np.clip(kucult(w - _yerler(h, en)) * 64, -32767, 32767).round().astype(np.int16))
        guven.append((kucult(cv2.GaussianBlur(cv2.erode(g, np.ones((5, 5))), (0, 0), 2)) * 255).round().astype(np.uint8))
    np.savez(yol, kareler=np.array([uc, *kareler]), kayma=np.stack([np.zeros_like(kayma[0]), *kayma]), guven=np.stack([guven[0], *guven]))


class _Kimlik:
    """Kare adımının sonucundan (kareler.json): sahnelerin asıl kareleri, kişilerin yüz portreleri ve hangi sahnede kimin göründüğü."""

    def __init__(self, kareler: str, klasor: str):
        import cv2
        self.asillar, self.sahnede, self.kisiler, self.izler, self.sakalsiz, self.tarifler, self.metinler = [], [], [], [], [], [], []
        try:
            kayit = json.loads(Path(kareler).read_text(encoding="utf-8")) if kareler else {}
        except (OSError, ValueError):
            kayit = {}
        self.son = kayit.get("son") or ""
        for i, yol in enumerate(kayit.get("kareler") or []):
            if (resim := cv2.imread(yol or "")) is not None:
                self.asillar.append(resim)
                self.metinler.extend((kayit.get("metinler") or [])[i:i + 1] or [""])
                self.sahnede.append((kayit.get("kisiler") or [])[i:i + 1])
        self.kucukler = [self._kucult(x) for x in self.asillar]
        try:
            self._portreler(kayit.get("yuzler") or [], klasor)
        except Exception as e:                                # yüz kıyaslayıcı inmedi ya da OpenCV eski: doku yine tazelenir
            self.kisiler = []
            print(f"[doku_tazele] yüzler portreleriyle kıyaslanamıyor ({type(e).__name__}: {e})", flush=True)

    def _portreler(self, yuzler, klasor: str):
        import cv2
        if not yuzler or not (kimlik := _kimlik()).acik():
            return
        self._iz, yuz_bul = kimlik.yuz_izi, _yuz_bulucu()
        for yuz in yuzler:
            resim = cv2.imread(yuz.get("yol") or "")
            bulunan = [] if resim is None else yuz_bul(resim, 0.6)
            if len(bulunan):                                  # ejderha, kedi: yüz bulucu görmez, onları asıl kare tutar
                b = max(bulunan, key=lambda b: b[2])
                x, y, k = _bas_kutusu(b, *resim.shape[1::-1])
                cv2.imwrite(os.path.join(klasor, f"p_{len(self.kisiler)}.png"),
                            cv2.resize(resim[int(y):int(y + k), int(x):int(x + k)], (KUTU, KUTU), interpolation=cv2.INTER_AREA if k > KUTU else cv2.INTER_CUBIC))
                self.izler.append(self._iz(resim, b))
                self.kisiler.append(yuz.get("kim") or "")
                self.tarifler.append(yuz.get("tarif") or "")
                tarif = self.tarifler[-1].split(".")[0]
                self.sakalsiz.append(bool(_SAKALSIZ.search(tarif)) and not _SAKALLI.search(tarif))

    @staticmethod
    def _kucult(x):
        import cv2
        x = cv2.resize(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY), (54, 96), interpolation=cv2.INTER_AREA).astype(np.float32)
        return (x - x.mean()) / (x.std() + 1e-3)

    def asil(self, kare, boy):
        """(sahnenin sırası, ilk karenin üstüne oturtulmuş asıl kare); ikisi de olmayabilir."""
        if not self.asillar:
            return None, None
        k = self._kucult(kare)
        puan = [float((k * x).mean()) for x in self.kucukler]
        i = int(np.argmax(puan))
        return (i, _asil_oturt(kare, self.asillar[i], boy)) if puan[i] > 0.75 else (None, None)

    def baslar(self, sahne, kareler, bulgular) -> list[tuple[int, dict, float]]:
        """(kişinin sırası, yüz izi, çizimin başlayacağı gürültü). Zaten portredeki kişi olan yüzün yalnız teni tazelenir."""
        izler = _yuz_izleri(bulgular) if self.kisiler else []
        gorunen = [*range(len(self.kisiler))]
        if sahne is not None and self.sahnede[sahne]:
            gorunen = [i for i, k in enumerate(self.kisiler) if k in (self.sahnede[sahne][0] or [])]
        if not izler or not gorunen:
            return []
        puan = []
        for iz in izler:
            onden = sorted(iz, key=lambda i: abs(iz[i][8] - (iz[i][4] + iz[i][6]) / 2) / iz[i][2] - iz[i][14] / 10)[:8]
            yuzler = np.stack([self._iz(kareler[i], iz[i]) for i in onden])
            puan.append([float(np.median(yuzler @ self.izler[k])) for k in gorunen])
        kim = _kim_kim(izler, puan, len(gorunen))
        return [(gorunen[k], iz, GURULTU[p[k] < BENZER]) for iz, k, p in zip(izler, kim, puan) if k is not None]


def planla(video: str, klasor: str, kesmeler=(), kareler_json: str = "") -> int:
    """Çizilecek kareleri (g_*.png), taşıma haritalarını (t_*.npz) ve plan.json'u yazar; çizilecek kare sayısını döndürür. kareler_json: kare
    adımının sonucu; varsa sahne, çizilen asıl karenin dokusuyla başlar (a_*.png) ve yüzler portrelerindeki kişide tutulur (p_*.png)."""
    import cv2
    Path(klasor).mkdir(parents=True, exist_ok=True)
    cv2.setNumThreads(1)                                      # işler zaten çekirdek sayısı kadar parçada koşar
    okuyan, sahneler, metinler, bas = cv2.VideoCapture(video), [], [], 0
    fps = okuyan.get(cv2.CAP_PROP_FPS) or 24
    en, boy = (int(okuyan.get(x)) for x in (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT))
    cizim = [round(x * KISA / min(en, boy) / 16) * 16 for x in (en, boy)]
    yuz_bul, kimlik, tum_baslar, kutular, olcek = _yuz_bulucu(), _Kimlik(kareler_json, klasor), {}, {}, cizim[0] / en
    sinirlar, bitti = [*sorted({k for k in kesmeler if k > 0}), 1 << 60], False
    with ThreadPoolExecutor(kodlayici.is_parcasi(24, 8)) as havuz:       # A40 podunun payı 8, H100'ünki 26 çekirdek
        for sinir in sinirlar:                                # sahne sahne okunur: uzun video belleğe bütün olarak alınmaz
            kareler = []
            while not bitti and bas + len(kareler) < sinir:
                tamam, k = okuyan.read()
                bitti = not tamam
                if tamam:
                    kareler.append(k)
            if not kareler:
                break
            gri = [cv2.cvtColor(k, cv2.COLOR_BGR2GRAY) for k in kareler]
            geri = [None, *havuz.map(_akis, gri[1:], gri[:-1])]
            ileri = [*havuz.map(_akis, gri[:-1], gri[1:]), None]
            bulgular = [*havuz.map(lambda k: yuz_bul(k, 0.3), kareler)]                       # bulanık yüz de sayılır
            yuzler = [[yer for b in satirlar for yer in _yuz_yerleri(b)] for satirlar in bulgular]
            sahne, asil = kimlik.asil(kareler[0], tuple(cizim))
            if asil is not None:
                cv2.imwrite(os.path.join(klasor, f"a_{bas}.png"), asil)
            baslar = kimlik.baslar(sahne, kareler, bulgular)
            satirlar = [[*{kim: (kim, gurultu, _satir(iz, i)) for kim, iz, gurultu in baslar if min(iz) <= i <= max(iz)}.values()]
                        for i in range(len(kareler))]
            yerler = [[_bas_kutusu(b, en, boy) for *_, b in x] for x in satirlar]
            kutular |= {bas + i: [[x / en, y / boy, (x + k) / en, (y + k) / boy] for x, y, k in yer] for i, yer in enumerate(yerler) if yer}
            secilen = sahne_plani(gri, geri, ileri, baslar=yerler,
                                  sart=sorted({f for _, iz, _ in baslar for f in (min(iz), max(iz))}))
            tum_baslar |= {bas + i: [[kim, gurultu, *(float(v) * olcek for v in b[:14])] for kim, gurultu, b in satirlar[i]] for i in secilen if satirlar[i]}
            isler = [(a, c, geri) for a, c in pairwise(secilen)] + [(c, a, ileri) for a, c in pairwise(secilen)]

            def tasima(x):
                a, c, akis = x
                zincir = _agiz_goz(kareler, yuzler, a, _zincir(gri, akis, a, c))           # noqa: B023
                _yaz(os.path.join(klasor, f"t_{bas + a}_{bas + c}.npz"), ((bas + i, w, g) for i, w, g in zincir), bas + a)     # noqa: B023
            list(havuz.map(tasima, isler))
            for i in secilen:
                cv2.imwrite(os.path.join(klasor, f"g_{bas + i}.png"), cv2.resize(kareler[i], cizim, interpolation=cv2.INTER_LANCZOS4))
            sahneler.append([bas + i for i in secilen])
            metinler.append("" if sahne is None else kimlik.metinler[sahne])
            bas += len(kareler)
    okuyan.release()
    Path(klasor, "plan.json").write_text(json.dumps({"sahneler": sahneler, "boy": cizim, "sn": bas / fps, "baslar": tum_baslar, "kutular": kutular,
                                                     "sakalsiz": kimlik.sakalsiz, "son": kimlik.son, "metinler": metinler,
                                                     "tarifler": kimlik.tarifler}), encoding="utf-8")
    return sum(map(len, sahneler))


# --- Dokuyu kareye koyar (torch; çizerken de büyütürken de aynı işlev) ---
def _bul(x, s: float):
    """Gauss yumuşatma"""
    import torch
    import torch.nn.functional as F
    r, k = max(1, int(3 * s + 0.5)), x.shape[1]
    c = torch.exp(-0.5 * (torch.arange(-r, r + 1, device=x.device, dtype=x.dtype) / s) ** 2)
    c = (c / c.sum()).expand(k, 1, -1)
    x = F.conv2d(F.pad(x, (r, r, 0, 0), mode="replicate"), c[:, :, None, :], groups=k)
    return F.conv2d(F.pad(x, (0, 0, r, r), mode="replicate"), c[:, :, :, None], groups=k)


def _al(x, w):
    """x'ten w'deki (piksel, x ve y) noktaları okur."""
    import torch.nn.functional as F
    h, en = x.shape[2:]
    return F.grid_sample(x, (w + 0.5) * w.new_tensor([2 / en, 2 / h]) - 1, mode="bicubic", padding_mode="border", align_corners=False)


def _boyla(x, boy):
    import torch.nn.functional as F
    return F.interpolate(x, size=tuple(boy), mode="bilinear", antialias=boy[0] < x.shape[2], align_corners=False)


def _esnemeyen(f):
    """Akışın (1, 2, h, w; kendi ızgarasının pikseliyle) çizimi biçimini bozmadan taşıdığı yer 1, bir yöne lastik gibi çektiği yer 0. Kamera yaklaşıp
    uzaklaşırken iki yön birlikte değişir, orası bozulmaz. Tek yöne uzayan yer önü yeni açılan arka plandır: geminin kenarı yelkenin üstüne, kolun
    yanına ince bir çizgi diye yayılıyordu ve iki yönlü akış bunu doğru sayıyordu."""
    import torch.nn.functional as F
    d = F.pad(f, (1, 1, 1, 1), mode="replicate")
    xx, yx = ((d[:, :, 1:-1, 2:] - d[:, :, 1:-1, :-2]) / 2).split(1, 1)
    xy, yy = ((d[:, :, 2:, 1:-1] - d[:, :, :-2, 1:-1]) / 2).split(1, 1)
    yari, alan = ((1 + xx) ** 2 + xy ** 2 + yx ** 2 + (1 + yy) ** 2) / 2, (1 + xx) * (1 + yy) - xy * yx
    kok = (yari ** 2 - alan ** 2).clamp(min=0).sqrt()
    dar, genis = (yari - kok).clamp(min=0).sqrt(), (yari + kok).sqrt()    # en çok daralan ve en çok uzayan yönün katı
    return _bul(-F.max_pool2d(-((dar / (genis + 1e-6) - 0.35) / 0.25).clamp(0, 1), 3, 1, 1), 1)


def _izgara(x):
    import torch
    y, e = (torch.arange(n, device=x.device, dtype=x.dtype) for n in x.shape[2:])
    return torch.stack(torch.meshgrid(e, y, indexing="xy"), -1)[None]


def _parlaklik(x):
    return (x * x.new_tensor([0.299, 0.587, 0.114]).view(1, 3, 1, 1)).sum(1, keepdim=True)


def _renksiz(x):
    return x - _parlaklik(x)


def _guc(x, o: float):
    """Dokunun yerel gücü iki kademede (gözenek ve iplik; leke ve çatlak): (1, 2, h, w)"""
    import torch
    p = _parlaklik(x)
    a, b = (_bul(p, s * o) for s in BANT)
    kucuk = round(x.shape[2] / (4 * o)), round(x.shape[3] / (4 * o))
    return _boyla(_bul(_boyla(torch.cat([(p - a) ** 2, (a - b) ** 2], 1), kucuk), 3), x.shape[2:])


def _keskini_kalsin(yeni, onceki, guven, bas, o: float):
    """yeni çizim; önceki çizimden taşınan doku yenisinden belirgin keskin ve güvenliyse o yerde önceki kalır. bas: başların yeri, hep yenisi kullanılır:
    başı portresiyle ayrı bir adım çizer, taşınan yüzde ifade eski kalırdı."""
    eski, simdi = (_guc(x, o).sum(1, keepdim=True) for x in (onceki, yeni))
    oran = ((eski + 1e-7) / (simdi + 1e-7)).sqrt()
    pay = lambda x, sinir: ((x - sinir[0]) / (sinir[1] - sinir[0])).clamp(0, 1)               # noqa: E731
    return yeni + _bul(pay(guven, KESKIN_GUVEN) * pay(oran, KESKIN_ORAN) * (1 - bas), 2 * o) * (onceki - yeni)


def _bas_yerleri(kutular, e):
    """Karedeki başların elipsleri (1, 1, h, w), 0..1. kutular: planın "kutular"ı, karenin eni ve boyu cinsinden."""
    import torch
    h, w = e.shape[2:]
    yer, m = _izgara(e), e.new_zeros(1, 1, h, w)
    for x0, y0, x1, y1 in kutular:
        uzak = torch.hypot((yer[..., 0] / w - (x0 + x1) / 2) / (x1 - x0), (yer[..., 1] / h - (y0 + y1) / 2) / (y1 - y0)) * 2
        m = m.maximum(((1.1 - uzak) / 0.2).clamp(0, 1)[:, None])
    return m


def _gucu_sinirla(x, guc, guven, o: float):
    """x'in dokusu, güvenilen yerde guc'ü geçmez; yeni açılan yerde de resmin geri kalanı kadar kısılır. (x, taşınacak güç)"""
    olan = _guc(x, o)
    pay = (guc * guven).mean((2, 3), keepdim=True) / ((olan * guven).mean((2, 3), keepdim=True) + 1e-9)
    hedef = guc * guven + olan * pay.clamp(max=1) * (1 - guven)
    ka, kb = ((hedef + 1e-7) / (olan + 1e-7)).sqrt().clamp(max=1).chunk(2, 1)
    p = _parlaklik(x)
    a, b = (_bul(p, s * o) for s in BANT)
    return (x + (ka - 1) * (p - a) + (kb - 1) * (a - b)).clamp(0, 1), hedef


def _kayma(e, t, o: float, sinir: float = 3, katlar=(4, 2), adim: int = 3, yumusak: float = 2):
    """t'yi e'nin üstüne oturtan yumuşak kayma, en çok sinir piksel (çizim girdisinden 1-2 piksel kayabiliyor). Kademeli Lucas-Kanade."""
    import torch
    import torch.nn.functional as F
    h, w = e.shape[2:]
    f = None
    for bol in (x * o for x in katlar):
        b = round(h / bol), round(w / bol)
        ke, kt = (_boyla(x, b) for x in (e, t))
        ke, kt = (y - _bul(y, 6) for y in (ke, kt))
        iz, en_cok = _izgara(ke), sinir * o / bol
        f = ke.new_zeros(1, 2, *b) if f is None else 2 * _boyla(f, b)
        for _ in range(adim):
            d = _al(kt, iz + f.permute(0, 2, 3, 1))
            p = F.pad(d, (1, 1, 1, 1), mode="replicate")
            gx, gy, fark = (p[:, :, 1:-1, 2:] - p[:, :, 1:-1, :-2]) / 2, (p[:, :, 2:, 1:-1] - p[:, :, :-2, 1:-1]) / 2, ke - d
            xx, yy, xy, xf, yf = _bul(torch.cat([gx * gx, gy * gy, gx * gy, gx * fark, gy * fark], 1), 3).unbind(1)
            xx, yy = xx + 2e-5, yy + 2e-5
            det = xx * yy - xy * xy
            f = f + torch.stack([(yy * xf - xy * yf) / det, (xx * yf - xy * xf) / det], 1).clamp(-1, 1)
            f = _bul(f, yumusak)
            f = f * (en_cok / f.norm(dim=1, keepdim=True).clamp(min=1e-6)).clamp(max=1)
    return _boyla(f, (h, w)) * w / f.shape[3]


def _oturt(x, e, o: float):
    """Z-Image'ın çizimi e'nin üstünde: gücü düşükken de ayrıntının dörtte biri 3 pikselden çok kayıyor. Oturmazsa iki çizimin arasında kenarlar çift görünür;
    kayma daha az yumuşatılınca tuğlalar ve köpük dalgalandı."""
    return _al(x, _izgara(e) + _kayma(_parlaklik(e), _parlaklik(x), o, 8, (8, 4, 2), 6, 3).permute(0, 2, 3, 1)).clamp(0, 1)


def _renk_terimleri(x):
    import torch
    r, g, b = x.unbind(1)
    return torch.stack([torch.ones_like(r), r, g, b, r * r, g * g, b * b, r * g, r * b, g * b], -1)


def _renk_esle(e, t, m, o: float):
    """e'nin renklerini, m maskesinin içinde t'ninkilere götüren ikinci dereceden eşleme (10 x 3). Çizimin ulaşmadığı yer de aynı ışıkta kalsın diye:
    videonun turuncu teni ve sert gölgesi, gerçek renkli çizimin yanında yama gibi dururdu."""
    import torch
    b = round(e.shape[2] / (8 * o)), round(e.shape[3] / (8 * o))
    x, y = (_boyla(_bul(_boyla(k, b), 1), b).double() for k in (e, e + m * (t - e)))
    fark = (y - x).permute(0, 2, 3, 1).reshape(-1, 3)
    pay = 1 / (1 + (fark.norm(dim=1) / 0.1) ** 2)             # başka yere çizilmiş kenar ölçüyü bozmaz
    k = _renk_terimleri(x).reshape(-1, 10)
    return torch.linalg.solve(k.T @ (k * pay[:, None]) + 0.002 * len(k) * torch.eye(10, dtype=k.dtype, device=k.device), k.T @ (fark * pay[:, None])).to(e.dtype)


def _renklendir(x, esleme, m):
    return (x + m * (_renk_terimleri(x) @ esleme).permute(0, 3, 1, 2).clamp(-0.15, 0.15)).clamp(0, 1)


def _renk_artigi(e, esli, t, m, o: float):
    """_renk_esle'den geçmiş e (esli) ile t arasında, m maskesinin içinde kalan yaygın renk ve ışık farkı, ardından e'nin kendi yaygın rengi: (1, 6, h, w),
    sekizde bir boyda. Eşleme bütün insana tek kuraldır: teni gerçek rengine döndürürken kulağın üstündeki parlak kır saçı morumsu bırakıyordu,
    çizimin tutmadığı an o leke görünüyordu."""
    import torch
    b = round(e.shape[2] / (8 * o)), round(e.shape[3] / (8 * o))
    fark, yer, ham = (_bul(_boyla(x, b), 1.5) for x in (m * (t - esli), m, e))
    return torch.cat([(fark / (yer + 0.05)).clamp(-0.12, 0.12), ham], 1)


def _artigi_tasi(artiklar, e, o: float):
    """Çizimlerin renk artığı (_renk_artigi) bu karede, e'nin boyunda. artiklar: [(artık, yer haritası, pay)]. Dokunun tutması gerekmez, videonun oradaki
    rengi çizilen karedekiyle aynı kalmışsa artık da geçerlidir; önünden el geçen yerde renk değişmiştir, el boyanmaz."""
    boy = e.shape[2:]
    b = artiklar[0][0].shape[2:]
    simdi, toplam = _bul(_boyla(e, b), 1.5), 0
    for artik, w, pay in artiklar:
        yer = (_boyla(w.permute(0, 3, 1, 2), b).permute(0, 2, 3, 1) + 0.5) * w.new_tensor([b[1] / boy[1], b[0] / boy[0]]) - 0.5
        fark, ham = _al(artik, yer).split(3, 1)
        toplam = toplam + pay * fark * ((24 - (ham - simdi).abs().amax(1, keepdim=True) * 255) / 12).clamp(0, 1)
    return _boyla(toplam / sum(p for *_, p in artiklar), boy)


def _isigi_uydur(t, e, o: float):
    """Çizimin ışığı ve rengi videonunki olur. Fark yalnız kenarlara saygılı yayılır (guided filter), düz yayılınca başın çevresinde açık bir
    hale kalıyordu; küçük boyda hesaplanır ki çizimin ince dokusunu silmesin."""
    import torch.nn.functional as F
    b = round(t.shape[2] / (4 * o)), round(t.shape[3] / (4 * o))
    r, kt, ke = 3, _boyla(t, b), _boyla(e, b)
    kutu = lambda x: F.avg_pool2d(F.pad(x, (r,) * 4, mode="replicate"), 2 * r + 1, 1)       # noqa: E731
    k, p = _parlaklik(kt), ke - kt
    mk, mp = kutu(k), kutu(p)
    a = (kutu(k * p) - mk * mp) / (kutu(k * k) - mk * mk + ISIK)
    return t + _boyla(kutu(a), t.shape[2:]) * _parlaklik(t) + _boyla(kutu(mp - a * mk), t.shape[2:])


def uydur(cizim, w, guven, e, o: float, bas=None):
    """(e'nin üstüne oturmuş, ışığı e'nin olan çizim; güven; başın yeri). w: e'nin her pikselinin çizimdeki yeri, o: kısa kenar / 720.
    bas: (çizimin girdisi, maske). Maskenin birinci katı kimliği düzeltilen başlardır; ikincisi varsa gerçek fotoğraf modelinin çizdiği insanlar. Orada
    çizim videodan bilerek ayrılır (kır saç yerine siyah saç, turuncu yerine gerçek ten): rengi videoya uydurulmaz, videonun o kareden bu yana değişen ışığı
    ve kıpırtısı eklenir. İnsanda, altındaki videonun biçimi değişen yer (kapanan parmak) bırakılır; başta bırakılmaz, eski yüz görünürdü."""
    import torch.nn.functional as F
    t = _al(cizim, w)
    f = _kayma(_parlaklik(e), _parlaklik(t if bas is None else t + _al(bas[1], w).amax(1, keepdim=True) * (_al(bas[0], w) - t)), o).permute(0, 2, 3, 1)
    w = _al(w.permute(0, 3, 1, 2), _izgara(e) + f).permute(0, 2, 3, 1)
    t = _isigi_uydur(_al(cizim, w), e, o)
    b = round(e.shape[2] / (2 * o)), round(e.shape[3] / (2 * o))
    fark = (_bul(_boyla(t, b), 1) - _bul(_boyla(e, b), 1)).abs().amax(1, keepdim=True) * 255
    fark = F.max_pool2d(fark, 3, 1, 1)                        # başka bir şey çizildiyse o yer videodaki gibi kalır
    ayni = _boyla(((34 - fark) / 16).clamp(0, 1), e.shape[2:])
    # Rengi videonundur: çizimin renkli kumu ceketi mavi benekli yapıyordu. Gök gibi düz yerin ışığı da: kenarda kalan fark başı haleyle çeviriyordu
    t = _parlaklik(t)
    duz = ((5 - _bul((t - _bul(t, 3 * o)).abs(), 1.5 * o) * 255) / 2.5).clamp(0, 1)
    t = t + duz * _bul((_parlaklik(e) - t).clamp(-0.04, 0.04), 3 * o) + _renksiz(e)
    if bas is None:
        return t, guven * ayni, None
    m = _al(bas[1], w).clamp(0, 1)
    kaynak, kucuk = _al(bas[0], w), (round(e.shape[2] / (2 * o)), round(e.shape[3] / (2 * o)))
    degisen = _boyla(e - kaynak, kucuk)
    if m.shape[1] > 1:
        kayan = F.max_pool2d((_bul(degisen, 1) - _bul(degisen, 24)).abs().amax(1, keepdim=True), 3, 1, 1) * 255
        m = m[:, :1].maximum(m[:, 1:] * _boyla(((KAYAN[1] - kayan) / (KAYAN[1] - KAYAN[0])).clamp(0, 1), e.shape[2:]))
    degisen = _boyla(_bul(degisen, 3), e.shape[2:])
    return t + m * ((_al(cizim, w) + degisen).clamp(0, 1) - t), guven * (ayni + m * (1 - ayni)), m


def karistir(e, uclar, o: float):
    """uclar: [(uydurulmuş çizim, güven, başın yeri, pay)], payların toplamı 1. İki dokunun ortalaması ince ayrıntıyı söndürür, kaybı geri
    verilir. Baş yalnız bir uçta düzeltildiyse (yüz sahnenin ortasında görünür oldu) pay orada bütünüyle o ucundur: kimlik yavaş yavaş belirmez."""
    import torch
    iki = len(uclar) == 2 and min(p for *_, p in uclar) > 0
    if iki and any(m is not None for *_, m, _ in uclar):
        (ma, mb), (pa, pb) = [0 if m is None else m for *_, m, _ in uclar], [p for *_, p in uclar]
        pa, pb = pa * (1 - mb * (1 - ma)), pb * (1 - ma * (1 - mb))
        uclar = [(t, g, m, p / (pa + pb + 1e-6)) for (t, g, m, _), p in zip(uclar, (pa, pb))]
    uclar = [(t, g, e.new_tensor(p) if isinstance(p, (int, float)) else p) for t, g, _, p in uclar]
    toplam = sum(g * p for _, g, p in uclar) + 1e-4
    ortu = torch.stack([g * (2 * p).clamp(max=1) for _, g, p in uclar]).amax(0).maximum(toplam).clamp(max=1)
    d = sum(t * g * p for t, g, p in uclar) / toplam
    if iki:
        ince = [t - _bul(t, 1.5 * o) for t, _, _ in uclar]
        (a, b), (pa, pb) = ince, [g * p / toplam for _, g, p in uclar]
        kucuk = round(e.shape[2] / (4 * o)), round(e.shape[3] / (4 * o))
        aa, bb, ab = (_boyla(_bul(_boyla(_parlaklik(x), kucuk), 1.5), e.shape[2:]) for x in (a * a, b * b, a * b))
        beklenen, olan = pa ** 2 * aa + pb ** 2 * bb + 2 * pa * pb * (aa * bb).clamp(min=0).sqrt(), pa ** 2 * aa + pb ** 2 * bb + 2 * pa * pb * ab
        kat = ((beklenen + 1e-6) / (olan.clamp(min=0) + 1e-6)).sqrt().clamp(1, 1.5)
        d = d + (kat - 1) * (a * pa + b * pb)
    return (e + ortu * (d - e)).clamp(0, 1)


class _Tasima:
    """Diskteki taşıma haritaları; aynı aralığın kareleri arka arkaya istenir."""

    def __init__(self, klasor: str):
        self.klasor, self.acik = klasor, {}

    def al(self, a: int, b: int, kare: int, boy, cihaz):
        """a karesinin çizimi için kare'nin (yer haritası, güven): boy (h, w) ölçeğinde."""
        import torch
        if (a, b) not in self.acik:
            self.acik = {k: v for k, v in self.acik.items() if k == (b, a)}
            with np.load(os.path.join(self.klasor, f"t_{a}_{b}.npz")) as z:
                self.acik[a, b] = {k: z[k] for k in z.files}
        z = self.acik[a, b]
        i = int(np.flatnonzero(z["kareler"] == kare)[0])
        f = torch.from_numpy(z["kayma"][i]).to(cihaz).float().permute(2, 0, 1)[None] / 64
        olcek = boy[1] / (2 * f.shape[3])
        g = torch.from_numpy(z["guven"][i]).to(cihaz).float()[None, None] / 255 * _esnemeyen(_bul(f / 2, ESNEME))       # değerler tam, ızgara yarım boyda
        f = _boyla(f, boy) * olcek
        return _izgara(f) + f.permute(0, 2, 3, 1), _boyla(g, boy)


# --- 2: çizer (kare ortamı) ---
def _tensor(resim, cihaz):
    """RGB uint8 (h, w, 3) -> (1, 3, h, w) 0..1"""
    import torch
    return torch.from_numpy(np.array(resim)).to(cihaz).permute(2, 0, 1)[None].float() / 255


def _resim(x):
    """_tensor'un tersi"""
    from PIL import Image
    return Image.fromarray((x[0].permute(1, 2, 0).clamp(0, 1) * 255).round().byte().cpu().numpy())


def yaridan_ciz(boru, kod, n: int, cihaz: str, resimler, gurultu: float, tut=None, tohum: int = 7):
    """n x n resim; ilk örneğin gurultu (0..1) kadar gürültülü hâlinden başlar. Sıfırdan başlayınca baş portrenin duruşuna 10-15 derece
    dönüyor, ışık açılıyordu; yarıdan başlayınca duruş ve ışık videodaki gibi kalır, yüzü ikinci örnek belirler.
    tut: (n / 16) kenarlı 0/1 dizi. Orada gürültü TUTULAN'a inene kadar ilk örnek yerinde tutulur: konuşanın açık ağzı kapanıyordu.
    Gürültüler 384'lük çizimde ölçüldü. Büyük resimde aynı gürültü iri biçimi daha az siler (720'de kır saç geri gelmedi), boya göre artırılır."""
    import torch
    from diffusers.pipelines.flux2.pipeline_flux2_klein import compute_empirical_mu
    from diffusers.utils.torch_utils import randn_tensor
    with torch.inference_mode():
        uretec = torch.Generator("cpu").manual_seed(tohum)
        x = boru.image_processor.preprocess(resimler[0], height=n, width=n, resize_mode="crop").to(cihaz, boru.vae.dtype)
        x = boru._encode_vae_image(x, uretec).float()
        gurultu, tutulan = (n / 384 * g / (1 + (n / 384 - 1) * g) for g in (gurultu, TUTULAN))
        mu = compute_empirical_mu(x.shape[2] * x.shape[3], BAS_ADIM)
        ilk = 1 / (1 + math.exp(mu) * (1 / gurultu - 1))      # zamanlayıcı kaydırınca gurultu olan değer
        adimlar = [ilk * (1 - i / BAS_ADIM) for i in range(BAS_ADIM)]
        asil, ham = x, randn_tensor(x.shape, generator=uretec, device=torch.device(cihaz), dtype=torch.float32)

        def tutan(boru, i, _, d):
            s = float(boru.scheduler.sigmas[i + 1])
            if tut is not None and s > tutulan:
                yer = torch.as_tensor(np.asarray(tut, bool).ravel(), device=d["latents"].device)
                d["latents"][:, yer] = ((1 - s) * asil + s * ham).flatten(2).transpose(1, 2)[:, yer].to(d["latents"].dtype)
            return d
        x = (1 - gurultu) * asil + gurultu * ham
        return boru(image=resimler, prompt_embeds=kod.to(cihaz), width=n, height=n, num_inference_steps=BAS_ADIM, sigmas=adimlar, latents=x,
                    guidance_scale=1.0, generator=uretec, callback_on_step_end=tutan).images[0]


def _tutulan(b, x: int, y: int, kenar: int, n: int):
    """Ağzın ve gözlerin yeri, çizimin 16 piksellik karelerinde: açıklıkları ve bakış videodakiyle aynı kalmalı."""
    yy, xx = (np.mgrid[:n // 16, :n // 16] + 0.5) * 16 * kenar / n + np.array([y, x])[:, None, None]
    en, boy = b[2], b[3]
    agiz = np.hypot((xx - (b[10] + b[12]) / 2) / (0.75 * max(math.hypot(b[12] - b[10], b[13] - b[11]), 0.25 * en)),
                    (yy - (b[11] + b[13]) / 2 - 0.04 * boy) / (0.17 * boy)) < 1
    return agiz | np.any([np.hypot((xx - b[k]) / (0.17 * en), (yy - b[k + 1]) / (0.08 * boy)) < 1 for k in (4, 6)], 0)


def _yuz_noktalari(kirpik, bul):
    """(gözler, burun, ağız köşeleri: 5 x 2, yüzün eni) kare kırpıkta (RGB) ortaya en yakın yüzde; yüz yoksa None. Aynı yüzde tek bulgu, resmin boyu
    değişince yüz eninin %4-9'u kadar oynuyor: üç boyda, düz ve aynalı bulgunun ortancası alınır."""
    import cv2
    kirpik, bulunan = np.asarray(kirpik)[..., ::-1], []
    n = len(kirpik)
    for boy in (320, 400, 512):
        x = cv2.resize(kirpik, (boy, boy), interpolation=cv2.INTER_AREA if boy < n else cv2.INTER_CUBIC)
        for ters in (False, True):
            yuzler = bul(np.ascontiguousarray(x[:, ::-1]) if ters else x, 0.4)
            if not len(yuzler):
                continue
            b = np.array(min(yuzler, key=lambda b: math.hypot(b[0] + b[2] / 2 - boy / 2, b[1] + b[3] / 2 - boy / 2)), float) * n / boy
            nokta = b[4:14].reshape(5, 2)
            bulunan.append((np.stack([n - nokta[:, 0], nokta[:, 1]], 1)[[1, 0, 2, 4, 3]] if ters else nokta, b[2]))
    return tuple(np.median([x[k] for x in bulunan], 0) for k in (0, 1)) if len(bulunan) > 2 else None


def _yerine_cek(yeni, eski, bul):
    """(yeni, göz, burun ve ağzı eski'deki yerlerine çekilmiş hâliyle; çekmeden önceki kayması, yüz eni cinsinden). İkisi de aynı boyda kare kırpık (PIL).
    Çizim başı portreye benzetirken biraz kaldırıyor ya da çeviriyor: gözler klipteki gözlerin birkaç piksel üstünde kalınca aradaki karelerde ikisi
    birden görünüyordu (30 Aralık, kazana eğilen demirci). Yüz ikisinden birinde bulunamazsa olduğu gibi kalır, kayması None."""
    import cv2
    from PIL import Image
    a, b = (_yuz_noktalari(x, bul) for x in (eski, yeni))
    if a is None or b is None:
        return yeni, None
    (p, en), fark = a, b[0] - a[0]
    kayma, n = float(np.hypot(*(fark / en).T).max()), yeni.height
    if not 0.01 < kayma <= BAS_DONUS:
        return yeni, kayma
    pay = lambda uzak2: np.exp(-uzak2 / (2 * (0.4 * en) ** 2))                                # noqa: E731
    agirlik = np.linalg.solve(pay(((p[:, None] - p[None]) ** 2).sum(-1)) + 0.02 * np.eye(5), fark)
    yer = _yerler(n, n)
    kay = sum(pay(((yer - k) ** 2).sum(-1))[..., None] * w for k, w in zip(p, agirlik))
    return Image.fromarray(cv2.remap(np.asarray(yeni), (yer + kay).astype(np.float32), None, cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)), kayma


def _bas_metinleri(plan: dict) -> list[str]:
    """Kişi başına, başını çizdiren metin; düzeltilecek baş yoksa boş."""
    return [METIN_SAKALSIZ if x else METIN_BAS for x in plan.get("sakalsiz", [])] if plan.get("baslar") else []


def _bas_ciz(boru, cihaz: str, resim, ham, baslar, portreler, gercek=None, yuz_bul=None):
    """(kimliği düzeltilmiş başlarıyla kare, başların maskeleri: boy x en x 3, 0..1, başların çizildiği gürültüler, 0: çizilmedi). resim: çizilen kare,
    ham: videodaki ya da asıl kare (PIL); baslar: [[kişinin sırası, gürültü, yüz satırı]], en çok üç; portreler: [(resim, metnin kodu)]. Baş hep videodakinden başlar: önceki çizimin
    başından başlayınca ten her çizimde biraz daha lekeleniyor, yüz portreden uzaklaşıyordu (benzerlik 0,72, 0,53, 0,52; videodakinden 0,69).
    gercek: otonom_gercek.Gercek ya da None; klein'in boyalı teni ve saçı ondan geçer. yuz_bul: _yuz_bulucu'nunki; verilirse başın duruşu klipteki gibi
    kalana kadar daha az gürültüyle yeniden çizilir, gözleri, burnu ve ağzı klipteki yerlerine çekilir."""
    from PIL import Image
    kare, ham, maske, gucler = np.array(resim, np.float32), np.asarray(ham), np.zeros((*resim.size[::-1], 3), np.float32), [0] * len(baslar)
    for sira, (kim, gurultu, *b) in sorted(enumerate(baslar[:3]), key=lambda x: x[1][4]):        # öndeki (büyük) yüz en son
        x, y, kenar = (round(v) for v in _bas_kutusu(b, *resim.size))
        kirp = Image.fromarray(ham[y:y + kenar, x:x + kenar])
        n = min(max(KUTU, round(kenar / 16) * 16), 768)
        girdi = kirp.resize((n, n), Image.LANCZOS)
        portre, kod = portreler[kim]
        for guc in dict.fromkeys((gurultu, *(g for g in DURUS_GURULTU if g < gurultu))):
            yeni, kayma = yaridan_ciz(boru, kod, n, cihaz, [girdi, portre], guc, _tutulan(b, x, y, kenar, n)), None
            if yuz_bul:
                yeni, kayma = _yerine_cek(yeni, girdi, yuz_bul)
            if kayma is None or kayma <= DURUS:
                break
        else:                                                 # duruşu hiç tutmadı: o başın yeri karenin kendi çiziminden gelir
            guc = 0
        gucler[sira] = guc
        if not guc:
            continue
        yeni = gercek.dokun(yeni, ("bas", kim), 7, GERCEK_GUC) if gercek else yeni
        yeni = np.asarray(yeni.resize((kenar, kenar), Image.LANCZOS), np.float32)
        yy, xx = np.mgrid[:kenar, :kenar] + 0.5
        sag, alt = (xx - (b[0] + b[2] / 2 - x)) / kenar, (yy - (b[1] + 0.47 * b[3] - y)) / kenar
        uzak, donuk = np.hypot(sag / 0.44, alt / 0.48), 0.6 * (b[8] - b[0] - b[2] / 2) / kenar    # yandan bakanın başı burnun arkasındadır
        m = np.clip((1 - uzak) / 0.22, 0, 1) * np.clip(np.minimum(np.minimum(xx, kenar - xx) if x > 0 and x + kenar < kare.shape[1] else kenar,
                                                                 np.minimum(yy, kenar - yy) if y > 0 and y + kenar < kare.shape[0] else kenar) / (0.04 * kenar), 0, 1)
        # Çizim gökyüzünün rengini de kaydırır (başın yanında mavi hale, turuncu şimşek kaldı): arka plan videodaki kalır
        eski = np.asarray(resim)[y:y + kenar, x:x + kenar] if gercek else ham[y:y + kenar, x:x + kenar]
        yer, isik = _on_plan(eski, yeni, uzak, np.hypot((sag + donuk) / 0.30, alt / 0.46), _ten_isigi(eski, yeni, b, x, y).astype(np.float32))
        m, yeni = (m * m * (3 - 2 * m) * yer).astype(np.float32), yeni * isik
        kare[y:y + kenar, x:x + kenar] += m[..., None] * (yeni - kare[y:y + kenar, x:x + kenar])
        maske[y:y + kenar, x:x + kenar, sira] = m
    return Image.fromarray(kare.clip(0, 255).round().astype(np.uint8)), maske, gucler


def gercek_yukle(plan: dict, cihaz: str):
    """Gerçekçi tarzda bütün kareyi, başları ve elleri çizen otonom_gercek.Gercek; çizim tarzında, eski kare kaydında ya da model yoksa None: klein çizer."""
    if not (son := plan.get("son")):
        return None
    import otonom_gercek as g
    sahneler = [x or f"{g.FOTOGRAF} {son}" for x in plan["metinler"]]
    return g.hazirla(son, {("sahne", n): x for n, x in enumerate(sahneler)} | {("el", n): g.el_metni(x, son) for n, x in enumerate(sahneler)}
                     | {("bas", n): g.YUZ_METNI.format(tarif=x[:1].upper() + x[1:], son=son) for n, x in enumerate(plan["tarifler"])}, cihaz)


def _payi(yer, o: float):
    """İnsanın yeri, çizimin konacağı payıyla."""
    import torch.nn.functional as F
    k = 2 * round(7 * o) + 1
    return _bul(F.max_pool2d(yer, k, 1, k // 2), 3 * o).clamp(0, 1)


def _kacani_ekle(bulunan, kalan, o: float):
    """bulunan (insan_bulucu'nun maskeleri ya da None), kalan'da olup onda olmayan insanla birlikte. kalan: önceki çizimdeki insanların bu kareye taşınan yeri.
    Kişilerden biri tek karede gözden kaçınca teni bir iki saniyeliğine videonun turuncusuna dönerdi. İnce şerit akışın kaymasıdır, sayılmaz."""
    import torch
    import torch.nn.functional as F
    ek, k = kalan if bulunan is None else kalan * (1 - bulunan[1]), 2 * round(5 * o) + 1
    ek = torch.minimum(ek, F.max_pool2d(-F.max_pool2d(-ek, k, 1, k // 2), k, 1, k // 2))
    if ek.mean() < INSAN_EN_AZ:
        return bulunan
    ek = ek, _payi(ek, o)
    return ek if bulunan is None else tuple(map(torch.maximum, bulunan, ek))


def insan_bulucu(cihaz: str):
    """(resimde bulunan insan ve el kutuları, insanların maskesi). Kare denetiminin bulucusu (otonom_denetci) kutuyu, SAM 2 içindeki insanı verir."""
    import otonom_denetci as o
    import torch
    from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor, Sam2Model, Sam2Processor
    isle, model = AutoProcessor.from_pretrained(o.EL_MODEL, revision=o.EL_SURUM), AutoModelForZeroShotObjectDetection.from_pretrained(o.EL_MODEL, revision=o.EL_SURUM)
    ayir, ayiran = Sam2Processor.from_pretrained(o.INSAN_MODEL, revision=o.INSAN_SURUM), Sam2Model.from_pretrained(o.INSAN_MODEL, revision=o.INSAN_SURUM)
    model, ayiran = model.to(cihaz).eval(), ayiran.to(cihaz).eval()

    def bul(g):
        with torch.inference_mode():
            x = isle(images=g, text=o.SAYIM["el"][0], return_tensors="pt").to(cihaz)
            r = isle.post_process_grounded_object_detection(model(**x), x.input_ids, threshold=0.2, text_threshold=o.SAYIM["el"][3], target_sizes=[g.size[::-1]])[0]
        return list(zip(r["scores"].tolist(), r["boxes"].tolist(), r["text_labels"]))

    def maskesi(g, *cizimler):
        """(insanların g'deki yeri, çizimlerdekiyle birlikte ve payıyla yeri), ikisi de (1, 1, boy, en) 0..1; insan yoksa None. cizimler: aynı karenin
        çizimleri. Çizim geniş yere konur, başka karelere yalnız dar yerden olduğu gibi taşınır: paydaki kenar çizgisi omuzun arkasında gökte kaldı."""
        if not (kisiler := o.kisi_kutulari(bul(g), g.height)):
            return None
        kisiler = sorted(kisiler, key=lambda k: (k[0] - k[2]) * (k[3] - k[1]))[:12]
        o_, yer = min(g.size) / 720, []
        with torch.inference_mode():
            for resim in (g, *cizimler):
                x = ayir(images=resim, input_boxes=[[[float(v) for v in k] for k in kisiler]], return_tensors="pt")
                y = ayiran(**x.to(cihaz), multimask_output=False).pred_masks.cpu()
                yer.append(ayir.post_process_masks(y, x["original_sizes"].cpu(), binarize=False)[0].amax((0, 1)).gt(0).float()[None, None].to(cihaz))
            return _bul(yer[0], o_).clamp(0, 1), _payi(torch.stack(yer).amax(0), o_)
    return bul, maskesi


def el_bulucu(cihaz: str, bul):
    """(ellerin yeri, resimdeki eller): resim (PIL) -> [[x0, y0, x1, y1]]. Birincisi yalnız bir insanın bileğindeki elleri verir: taş, pati
    ve robot eli sayılmaz. bul: insan_bulucu'nunki. Poz modeli ya da el yargıcı yoksa hata verir, eller insanın bütünündeki gibi kalır: yargıçsız
    bir denemede elin üstüne yüz çizildi (29 Aralık)."""
    import otonom_denetci as o
    import otonom_el
    import otonom_gercek
    if not otonom_el.hazir():
        raise RuntimeError("el yargıcı açılamadı")
    import torch
    if (bilekler := o.bilek_yukle(cihaz)) is None:
        raise RuntimeError("poz modeli açılamadı")

    def yerleri(g):
        kutular = bul(g)
        if not (kisiler := o.kisi_kutulari(kutular, g.height)):
            return []
        with torch.inference_mode():
            uclar = [(x, y) for bilek, _ in bilekler(g, kisiler) for x, y, guven in bilek if guven >= 0.4]
        eller = []
        for el in o.uzuv_kutulari([x for x in kutular if "person" not in x[2]], *g.size, "el", o.BILEK["el"]):
            boy = max(el[2] - el[0], el[3] - el[1])
            if (otonom_gercek.EL_OKUNUR <= boy / g.height < otonom_gercek.EL_BUYUK
                    and any(math.hypot(max(el[0] - x, 0, x - el[2]), max(el[1] - y, 0, y - el[3])) <= 0.6 * boy for x, y in uclar)):
                eller.append(el)
        return sorted(eller, key=lambda el: (el[2] - el[0]) * (el[1] - el[3]))[:otonom_gercek.EL_EN_COK]
    return yerleri, lambda g: [kutu for puan, kutu, ad in bul(g) if "hand" in ad]


def _el_oldu(eski, yeni, el, eller) -> bool:
    """Çizilen kırpık (PIL) aynı duruşta mı ve el hâlâ yerinde mi? el: girdideki yeri, eller: çizimde bulunanlar."""
    from PIL import Image
    a, b = (np.asarray(x.convert("L").resize((24, 24), Image.BOX), np.float32).ravel() for x in (eski, yeni))
    if min(a.std(), b.std()) < 1 or np.corrcoef(a, b)[0, 1] < EL_UYUM:
        return False
    alan = lambda k: max(0, k[2] - k[0]) * max(0, k[3] - k[1])                              # noqa: E731
    kesisim = lambda k: alan((*np.maximum(el[:2], k[:2]), *np.minimum(el[2:], k[2:])))       # noqa: E731
    return any(kesisim(k) >= 0.5 * (alan(el) + alan(k) - kesisim(k)) for k in eller)


def _el_ciz(gercek, cihaz: str, resim, ham, eller, ad, bul, olc):
    """(düzgün olmayan elleri yakından çizilmiş kare, maskesi: boy x en, 0..1, düzelen el sayısı). resim: çizilen kare, ham: ışığı ve teninin rengi
    alınacak kare (PIL); eller: [[x0, y0, x1, y1]]; ad: metinleri; bul: çizimdeki elleri bulan işlev; olc: iki resmin benzerliği
    (otonom_kareler.olcer_yukle), tutulan eşya silinmesin. El, yargıç (otonom_el) beğenene kadar başka tohumla yeniden çizilir; duruşu bozan ya da
    puanı yükselmeyen çizim atılır, sağlam ele dokunulmaz."""
    import otonom_el
    import otonom_gercek as g
    import torch
    from PIL import Image
    (en, boy), hak, duzelen = resim.size, g.EL_HAK, 0
    ham, maske = np.asarray(ham, np.float32), np.zeros((boy, en), np.float32)
    for el in eller:
        w, h = el[2] - el[0], el[3] - el[1]
        x, y, sag, alt = g.yuz_yeri((el[0], el[1], w, h), en, boy, g.EL_PAY)
        yer, n = np.s_[y:alt, x:sag], max(g.YUZ_BOY, (sag - x) // 16 * 16)
        yerel = (np.array(el) - [x, y, x, y]) * n / (sag - x)
        yy, xx = np.mgrid[y:alt, x:sag] + 0.5
        uzak = np.hypot(np.maximum(np.maximum(el[0] - xx, xx - el[2]), 0), np.maximum(np.maximum(el[1] - yy, yy - el[3]), 0)) / (0.25 * max(w, h))
        m = np.clip(1 - uzak, 0, 1)
        m = (m * m * (3 - 2 * m)).astype(np.float32)
        ilk = puan = otonom_el.puan(resim, el)
        for tur, guc in enumerate(g.EL_GUCLER):
            if puan >= otonom_el.SAGLAM or gercek.dustu or not hak:
                break
            hak -= 1
            girdi = resim.crop((x, y, sag, alt)).resize((n, n), Image.LANCZOS)
            yeni = gercek.dokun(girdi, ad, 7 + tur, guc)
            if gercek.dustu or olc(girdi, [yeni])[0] < g.EL_BENZER or not _el_oldu(girdi, yeni, yerel, bul(yeni)):
                continue
            with torch.inference_mode():
                yeni, e = _tensor(yeni.resize((sag - x, alt - y), Image.LANCZOS), cihaz), torch.from_numpy(ham[yer]).to(cihaz).permute(2, 0, 1)[None] / 255
                yeni = _isigi_uydur(yeni, e, min(en, boy) / 720).clamp(0, 1)[0].permute(1, 2, 0).cpu().numpy() * 255
            kare = np.array(resim, np.float32)
            kare[yer] += m[..., None] * (yeni - kare[yer])
            aday = Image.fromarray(kare.clip(0, 255).round().astype(np.uint8))
            if (yeni_puan := otonom_el.puan(aday, el)) >= puan + g.EL_FARK:
                resim, puan = aday, yeni_puan
        if puan > ilk:
            maske[yer], duzelen = np.maximum(maske[yer], m), duzelen + 1
    return resim, maske, duzelen


def _on_plan(eski, yeni, uzak, yuz, ten):
    """(eski ve yeni başın kapladığı yer 0..1, yeni resmin orada çarpılacağı ışık). uzak: başın elipsine uzaklık (kenarında 1), yuz: başın
    kendisine; aradaki yer arka plan sayılarak başlanır, geniş başlayınca yanağın yanındaki şimşek de baş sayıldı ve ten rengine boyandı.
    ten: yüzün ışığı. Küçülen saçtan açılan yere çizimin arka planı gelir, onun ışığı hemen yanındaki gökyüzünden ölçülür."""
    try:
        import cv2                      # denetci_kurulum.sh kurar; kurulamadıysa elipsin bütünü
    except ImportError:
        return np.ones(uzak.shape, np.float32), ten
    n, boy, resimler = 192, uzak.shape[::-1], [np.asarray(x).clip(0, 255).astype(np.uint8) for x in (eski, yeni)]
    resimler = [cv2.resize(x, (n, n), interpolation=cv2.INTER_AREA) for x in resimler]
    u, v = (cv2.resize(x.astype(np.float32), (n, n)) for x in (uzak, yuz))
    baslar = []
    for resim, pay in zip(resimler, (7, 3)):                  # eski başın kenarı ince bir çizgi hâlinde kalmasın
        yer = np.select([u > 1.08, v < 0.62, v < 0.9], [cv2.GC_BGD, cv2.GC_FGD, cv2.GC_PR_FGD], cv2.GC_PR_BGD).astype(np.uint8)
        cv2.grabCut(resim, yer, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
        bas = cv2.morphologyEx(yer & 1, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))         # GC_FGD ve GC_PR_FGD tek sayıdır
        baslar.append(cv2.dilate(bas, np.ones((pay, pay), np.uint8)))
    arka = 1 - cv2.dilate(baslar[0] | baslar[1], np.ones((3, 3), np.uint8)).astype(np.float32)[..., None]
    e, y = (cv2.GaussianBlur(x * arka, (0, 0), n / 16) + 0.02 * x.mean((0, 1)) for x in resimler)
    yumusat = lambda x: cv2.GaussianBlur(cv2.resize(x.astype(np.float32), boy, interpolation=cv2.INTER_LINEAR), (0, 0), max(1, boy[0] / 160))      # noqa: E731
    bas = yumusat(baslar[1])[..., None]
    return yumusat(baslar[0] | baslar[1]), bas * ten + (1 - bas) * yumusat((e / np.maximum(y, 0.1)).clip(0.5, 1.6))


def _ten_isigi(eski, yeni, b, x: int, y: int):
    """Yeni yüzün ışığını eskisininkine döndüren kazanç (R, G, B). İki yüzde de deri görünen yerde ölçülür; saç ve sakal kişiyle birlikte
    değişmiştir. Yalnız burnun çevresinde ölçülünce yarısı gölgedeki yüz kızarıyordu. Rengin payı dardır: bulanık yüzde ten yer yer yeşil."""
    yy, xx = np.ogrid[:eski.shape[0], :eski.shape[1]]
    yuz = np.hypot((xx + x - b[0] - b[2] / 2) / (0.42 * b[2]), (yy + y - b[1] - 0.42 * b[3]) / (0.36 * b[3])) < 1
    ten = yuz & np.all([(r[..., 0] > 1.04 * r[..., 2]) & (r.max(2) > 25) for r in (eski, yeni)], 0)
    if ten.sum() < 0.1 * yuz.sum():                           # mavi ay ışığında ten sıcak görünmez
        ten = yuz
    k = (eski[ten].mean(0) / np.maximum(yeni[ten].mean(0), 1)) if ten.any() else np.ones(3)
    return (k.mean() * (k / k.mean()).clip(0.92, 1.08)).clip(0.25, 1.5)


def ciz(klasor: str, cihaz: str = "cuda", sure: float = SURE, boru=None) -> tuple[int, int]:
    """(çizilen kare, süreye sığmayan sahne). Süre modelin yüklenmesinden sonra sayılır; yarım sahne bırakılmaz. boru: yüklü model.
    Yazdıkları: o_*.png çizim; kimliği düzeltilen baş varsa b_*.png başlarıyla çizim, m_*.png maskesi; insanları gerçek
    fotoğraf modeli çizdiyse k_*.png yerleri; yeniden çizilen el varsa e_*.png ve n_*.png."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import torch
    from PIL import Image

    import otonom_kareler as k
    from hizli_ciz import metin_kodu
    plan = json.loads(Path(klasor, "plan.json").read_text(encoding="utf-8"))
    (en, boy), sure = plan["boy"], sure or SURE_KAT * plan["sn"]
    if not plan["sahneler"]:
        return 0, 0
    basi = {int(i): [[*b] for b in x] for i, x in plan.get("baslar", {}).items()}

    def bassiz(e: Exception) -> dict:
        """Baş çizimi düşerse doku onunla birlikte gitmez: kalan sahneler yüzlerine dokunulmadan çizilir."""
        print(f"[!] yüzler portresine döndürülemedi ({type(e).__name__}: {e})"[:200].replace("\n", " "), flush=True)
        torch.cuda.empty_cache()
        return {}
    try:
        portreler = [(Image.open(Path(klasor, f"p_{n}.png")).convert("RGB"), metin_kodu(k, cihaz, x)) for n, x in enumerate(_bas_metinleri(plan))]
    except Exception as e:
        portreler, basi = [], bassiz(e)
    yuz_bul = None
    try:
        yuz_bul = _yuz_bulucu() if basi else None
    except Exception as e:                                    # yüzler yine çizilir, yalnız yerleri denetlenmez
        print(f"[!] çizilen yüzlerin yeri denetlenemiyor ({type(e).__name__}: {e})"[:200].replace("\n", " "), flush=True)
    kod, harita, gercek = metin_kodu(k, cihaz, METIN), _Tasima(klasor), gercek_yukle(plan, cihaz)
    bul, insanlar, yerleri, el_bul, olc, el = None, None, None, None, None, 0
    if gercek and plan["tarifler"]:
        try:
            bul, insanlar = insan_bulucu(cihaz)
            if os.environ.get("MERT_EL_CIZ", "1") != "0":
                olc, (yerleri, el_bul) = k.olcer_yukle(cihaz), el_bulucu(cihaz, bul)
        except Exception as e:
            print(f"[!] {'eller' if insanlar else 'insanlar'} ayrıca çizilemedi ({type(e).__name__}: {e})"[:200].replace("\n", " "), flush=True)
    boru, bas, cizilen, atlanan, kafa, elsiz = boru or k.cizici_yukle(cihaz), time.time(), 0, 0, 0, 0
    toplam = sum(map(len, plan["sahneler"]))

    def insani(*resimler):
        """Karedeki insanların maskeleri; yoksa, model yoksa ya da ayırma düştüyse None: insanlar da klein'in çizdiği gibi kalır."""
        nonlocal insanlar
        try:
            return insanlar(*resimler) if insanlar and not gercek.dustu else None
        except Exception as e:
            insanlar = None
            print(f"[!] insanlar ayrıca çizilemedi ({type(e).__name__}: {e})"[:200].replace("\n", " "), flush=True)

    def yer_acildi(e: Exception) -> bool:
        """klein kart belleği yüzünden düştüyse insanları çizen modeller bırakılır; True: aynı çizim bir kez daha denenir."""
        nonlocal insanlar, yerleri, el_bul, olc, bul
        if not gercek or gercek.dustu or "OutOfMemory" not in type(e).__name__:
            return False
        insanlar = yerleri = el_bul = olc = bul = None
        gercek.birak("kart belleği")
        print("[!] insanlar ayrıca çizilemedi (kart belleği doldu), kalan kareler eski yoldan çizilecek", flush=True)
        return True

    def klein(resim):
        try:
            return k.ciz(boru, kod, en, boy, 7, cihaz, [resim])
        except Exception as e:
            if not yer_acildi(e):
                raise
        return k.ciz(boru, kod, en, boy, 7, cihaz, [resim])
    for no, sahne in sorted(enumerate(plan["sahneler"]), key=lambda x: len(x[1])):           # süre yetmezse az çizimle düzelen sahneler bitmiş olsun
        if cizilen and (time.time() - bas) * (1 + len(sahne) / cizilen) > sure:
            atlanan += 1
            continue
        onceki, sira = None, 0                                # (kare, taşınan doku, başları, dokunun gücü)
        while sira < len(sahne):
            i, sira = sahne[sira], sira + 1
            with Image.open(os.path.join(klasor, f"g_{i}.png")) as g:
                g = girdi = g.convert("RGB")
            e, olcek, esleme = _tensor(g, cihaz), min(en, boy) / 720, None
            if onceki is not None:
                with torch.inference_mode():
                    yer, guven = harita.al(onceki[0], i, i, (boy, en), cihaz)
                    guc, eski = _al(onceki[3], yer).clamp(min=0), onceki[2]
                    if eski and eski[1].shape[1] > 1:         # videonun insanı da önceki çizimdekinin renklerine geçer
                        yeri = eski[1].amax(1, keepdim=True)
                        esleme = _renk_esle(eski[0], onceki[1], yeri, olcek)
                        kalan = _al(yeri, yer)
                        zemin, eski = _renklendir(e, esleme, kalan), (_renklendir(eski[0], esleme, yeri), eski[1])
                        kalan = kalan * guven
                    tasinan, guven, m = uydur(onceki[1], yer, guven, zemin if esleme is not None else e, olcek, eski)
                    # Çizime videonun kendi yumuşaklığında verilir: keskin verilince yüzü her çizimde biraz daha kırıştırıyordu
                    girdi = _resim(karistir(e, [(_bul(tasinan, 1.3 * olcek), guven, m, 1.0)], 1.0))
            asil = os.path.join(klasor, f"a_{i}.png")
            if os.path.isfile(asil):                          # sahnenin ilk karesi zaten çizilmiş ve denetlenmişti: ayrıntı oradan gelir
                with Image.open(asil) as a:
                    o = ham = k.rengi_koru(a.convert("RGB"), g)
            else:
                o, ham = k.rengi_koru(klein(girdi), g), g
            insan = insani(g)
            if esleme is not None:
                insan = _kacani_ekle(insan, kalan, olcek)
            with torch.inference_mode():
                x = _tensor(o, cihaz)
                if onceki is None:
                    doku, guc = x, _guc(x, olcek)
                else:                                         # sahnenin ilk dokusu taşınır, çizim yalnız yeni açılan yere geçer
                    x, guc = _gucu_sinirla(x, guc, guven, olcek)
                    doku = karistir(uydur(x, _izgara(e), torch.ones_like(guven), e, olcek)[0], [(tasinan, guven, m, 1.0)], 1.0)
                if insan is not None and not os.path.isfile(asil):
                    girdi = e                                 # insanı Z-Image, verildiği keskinlikte çizer: önceki çizimi, o yoksa videonun kendisini alır
                    if onceki is not None:
                        taban = _renklendir(e, esleme, insan[1]) if esleme is not None else e
                        girdi = doku + insan[1] * (karistir(taban, [(tasinan, guven, m, 1.0)], 1.0) - doku)
                    verilen = _resim(girdi)
                    yeni = gercek.dokun(verilen, ("sahne", no), 7, GERCEK_GUC)
                    if yeni is verilen:                       # çizici düştü: insan daha önce çizildiyse o çizim, renkleriyle taşınır
                        insan, yeni = None if esleme is None else insan, girdi
                    else:
                        yeni = _oturt(_tensor(yeni, cihaz), e, olcek)
                        ikisi = insani(g, _resim(yeni))
                        insan = insan if ikisi is None else ikisi if esleme is None else _kacani_ekle(ikisi, kalan, olcek)
                    if insan is not None:
                        # Teni gerçek renge ilk çizim döndürür. Sonrakiler onun ışığında kalır: yoksa mont her çizimde biraz daha soluyordu
                        if esleme is not None:
                            yeni = _isigi_uydur(yeni, girdi, olcek).clamp(0, 1)
                            kafa_yeri = _al(onceki[2][1][:, :1], yer).clamp(0, 1).maximum(_bas_yerleri(plan["kutular"].get(str(i), ()), e))
                            yeni = _keskini_kalsin(yeni, tasinan, guven * m, kafa_yeri, olcek)
                        x, doku = (y + insan[1] * (yeni - y) for y in (x, doku))
                onceki = i, doku, None if insan is None else (e, torch.cat([torch.zeros_like(insan[0]), insan[0]], 1)), guc
                o = _resim(x)
            if insan is not None:
                _resim(insan[0].expand(-1, 3, -1, -1)).save(os.path.join(klasor, f"k_{i}.png"))
            o.save(os.path.join(klasor, f"o_{i}.png"))
            cizilen += 1
            if i in basi:
                try:
                    o, maske, gucler = _bas_ciz(boru, cihaz, o, ham, basi[i], portreler, gercek, yuz_bul)
                    o.save(os.path.join(klasor, f"b_{i}.png"))
                    maske = Image.fromarray((maske * 255).round().astype(np.uint8))
                    maske.save(os.path.join(klasor, f"m_{i}.png"))
                    m = _tensor(maske, cihaz).amax(1, keepdim=True)
                    onceki = i, onceki[1] + m * (_tensor(o, cihaz) - onceki[1]), (e, m if insan is None else torch.cat([m, insan[0]], 1)), onceki[3]
                    for bas_, guc_ in zip(plan["baslar"][str(i)], gucler):
                        bas_[1] = guc_
                    kafa += sum(map(bool, gucler))
                except Exception as e:                        # önceki başlar bu sahnenin çizimlerine geçti: sahne başsız, baştan çizilir
                    cizilen, kafa = cizilen - sira, kafa - sum(bool(b[1]) for x in sahne[:sira - 1] if x in basi for b in plan["baslar"][str(x)])
                    basi, onceki, sira = basi if yer_acildi(e) else bassiz(e), None, 0
                    for x in sahne:
                        for ad in "bmenk":
                            Path(klasor, f"{ad}_{x}.png").unlink(missing_ok=True)
                    continue
            if yerleri and insan is not None and not os.path.isfile(asil):          # asıl karenin elleri kare adımında çizilip denetlendi
                if (time.time() - bas) * toplam / cizilen > sure:        # eller beklerse bütün sahneler sığar
                    elsiz += 1
                    continue
                try:
                    with torch.inference_mode():              # videonun kendi ışığı, çizimin renkleriyle: ışık çizimden alınınca el her çizimde biraz daha açılıyordu
                        isik = _resim(_renklendir(e, _renk_esle(e, _tensor(o, cihaz), insan[0], olcek), insan[0]))
                    o, maske, sayi = _el_ciz(gercek, cihaz, o, isik, yerleri(o), ("el", no), el_bul, olc)
                    if sayi:                                  # yüze değen elde baş çizimi kalır
                        kalan = insan[1] * (1 - onceki[2][1][:, :1])
                        maske = Image.fromarray((maske * kalan[0, 0].cpu().numpy() * 255).round().astype(np.uint8))
                        o.save(os.path.join(klasor, f"e_{i}.png"))
                        maske.save(os.path.join(klasor, f"n_{i}.png"))
                        m = _tensor(np.array(maske)[..., None], cihaz)
                        onceki = i, onceki[1] + m * (_tensor(o, cihaz) - onceki[1]), (e, torch.cat([onceki[2][1][:, :1], insan[0].maximum(m)], 1)), onceki[3]
                        el += sayi
                except Exception as e_:
                    yerleri = None
                    print(f"[!] eller ayrıca çizilemedi ({type(e_).__name__}: {e_})"[:200].replace("\n", " "), flush=True)
    Path(klasor, "plan.json").write_text(json.dumps(plan), encoding="utf-8")            # başların kullanılan gürültüsü
    print(f"[zaman] doku çizimi: {cizilen} kare" + (f", {kafa} yüz" if kafa else "") + (f", {el} el" if el else "") + f" {time.time() - bas:.1f} sn"
          + (f", {atlanan} sahne süreye sığmadı" if atlanan else "") + (f", {elsiz} karenin elleri süreye sığmadı" if elsiz else ""), flush=True)
    return cizilen, atlanan


# --- 3: büyütülmüş kareye koyar (hd60) ---
def yeni_yuz_bulan():
    """(girdi, çizim) -> çizimde olup girdide bulanık hâliyle bile olmayan yüzlerin kutuları (x, y, en, boy)."""
    from yuz_netlik import ESIK
    yuz_bul = _yuz_bulucu()

    def kutular(resim, esik: float):
        return [tuple(int(v) for v in x[:4]) for x in yuz_bul(resim, esik)]

    def bul(girdi, cizim):
        eski = [(x + w / 2, y + h / 2) for x, y, w, h in kutular(girdi, 0.3)]
        return [(x, y, w, h) for x, y, w, h in kutular(cizim, ESIK) if not any(x < a < x + w and y < b < y + h for a, b in eski)]
    return bul


class Doku:
    """yerine_koy: büyütülmüş kareye çizimlerin dokusunu işler. buyut: (B, 3, h, w) 0..1 -> hedef boy (hd60'ın büyütme ağı).
    yeni_yuz: yeni_yuz_bulan'ın verdiği işlev; olmayan bir yüz çizilen yerde çizimin yerine girdisi kalır."""

    def __init__(self, klasor: str, buyut, yeni_yuz=None):
        import cv2
        from hizli_ciz import UYUM, uyum
        self.kilit = threading.Lock()                         # birden çok kartta büyütme ayrı iş parçacıklarında koşar
        plan = json.loads(Path(klasor, "plan.json").read_text(encoding="utf-8"))
        self.klasor, self.buyut, self.harita, self.hazir, self.atilan, self.uclar = klasor, buyut, _Tasima(klasor), {}, 0, {}
        self.kapali: dict[int, list] = {}
        try:
            self.baslar, self.bas_atilan = self._baslari_sec(plan)
        except Exception as e:                                # yüzler kıyaslanamazsa doku başsız çizimlerden gelir
            print(f"[!] yüzler portresiyle kıyaslanamadı ({type(e).__name__}: {e})"[:200].replace("\n", " "), flush=True)
            self.baslar, self.bas_atilan = {}, sum(Path(klasor, f"b_{i}.png").is_file() and len(x) for i, x in plan.get("baslar", {}).items())
        for sahne in plan["sahneler"]:
            if len(sahne) < 2 or not all(Path(klasor, f"o_{i}.png").is_file() for i in sahne):
                continue
            tutan = set()
            for i in sahne:
                g, o = (cv2.imread(os.path.join(klasor, f"{x}_{i}.png")) for x in "go")
                if os.path.isfile(m := os.path.join(klasor, f"m_{i}.png")):       # bilerek değişen baş uyumu bozmaz
                    o = np.where(cv2.imread(m).max(2, keepdims=True) > 25, g, o)
                if uyum(o, g) >= UYUM:                        # başka bir şey çizdiyse kullanılmaz
                    tutan.add(i)
                    self.kapali[i] = yeni_yuz(g, o) if yeni_yuz else []
            self.atilan += len(sahne) - len(tutan)
            for a, c in pairwise(sahne):
                for i in range(a, c + 1):
                    t = (i - a) / (c - a)
                    t = t * t * (3 - 2 * t)
                    uc = [(x, y, p) for x, y, p in ((a, c, 1 - t), (c, a, t)) if p > 0 and x in tutan]
                    if uc:
                        self.uclar.setdefault(i, []).append(uc)
        self.kare = len(self.uclar)

    def _baslari_sec(self, plan) -> tuple[dict[int, list[int]], int]:
        """({çizim: kullanılacak başlarının sırası}, vazgeçilen baş sayısı). Yüz portresine yaklaşmadıysa ya da başka yöne döndüyse o başın yeri
        karenin başsız çiziminden gelir."""
        import cv2
        baslar = {int(i): x[:3] for i, x in plan.get("baslar", {}).items() if Path(self.klasor, f"b_{i}.png").is_file()}
        if not baslar:
            return {}, 0
        kimlik, yuz_bul, portre = _kimlik(), _yuz_bulucu(), {}

        def olc(resim, b, kim: int):
            """(portreye benzerlik, gözlerin, burnun ve ağzın yeri) resimde b'nin yerindeki yüzde; yüz yoksa None. Yüz belirsizse yeri None."""
            x, y, k = (round(v) for v in _bas_kutusu(b, *resim.shape[1::-1]))
            kirp = cv2.resize(resim[y:y + k, x:x + k], (KUTU, KUTU))
            yer = np.array([b[0] + b[2] / 2 - x, b[1] + b[3] / 2 - y]) * KUTU / k           # yanındakinin yüzü ölçülmesin
            yuzler = [v for v in yuz_bul(kirp, 0.4) if np.hypot(*(np.asarray(v[:2]) + np.asarray(v[2:4]) / 2 - yer)) < 0.5 * b[2] * KUTU / k]
            if not yuzler:
                return None
            yuz = max(yuzler, key=lambda v: v[2])
            return float(kimlik.yuz_izi(kirp, yuz) @ portre[kim]), np.asarray(yuz[4:14]).reshape(5, 2) / max(float(yuz[2]), 1) if yuz[14] > 0.75 else None

        def oldu(g, o, kim: int, gurultu: float, b) -> bool:
            eski, yeni = olc(g, b, kim), olc(o, b, kim)
            if yeni is None:
                return False
            if eski is None or eski[1] is None or kimlik.donuklugu(eski[1]) > kimlik.DONUK:
                sinir = max(BAS_KABUL[0], eski[0] if eski else 0)
            else:
                sinir = max(min(BAS_KABUL[1], eski[0] + 0.1), eski[0]) if gurultu > GURULTU[0] else eski[0] - 0.08
            return yeni[0] >= sinir and (eski is None or eski[1] is None or yeni[1] is None or np.abs(yeni[1] - eski[1]).max() <= BAS_DONUS)
        tutan = {}
        for i, yuzler in baslar.items():
            for kim in {x[0] for x in yuzler} - set(portre):
                p = cv2.imread(os.path.join(self.klasor, f"p_{kim}.png"))
                portre[kim] = kimlik.yuz_izi(p, max(yuz_bul(p, 0.4), key=lambda v: v[2]))
            g, o = (cv2.imread(os.path.join(self.klasor, f"{x}_{i}.png")) for x in "gb")
            if iyi := [n for n, (kim, gurultu, *b) in enumerate(yuzler) if gurultu and oldu(g, o, kim, gurultu, b)]:
                tutan[i] = iyi
        return tutan, sum(map(len, baslar.values())) - sum(map(len, tutan.values()))

    def _cizim(self, i: int, cihaz):
        """(çizim, baş, renk) hedef boyda; baş: uydur'un bas'ı ya da None, renk: insanları gerçek fotoğraf modeli çizdiyse (_renk_esle, _renk_artigi);
        başın girdisi o zaman eşlenmiş olarak verilir.
        Büyütme ağı kenarı keskin tutar ama gözeneği siler, düz büyütme tersini yapar: ayrıntılı yerde ikisinin ortası. Gök gibi düz yerde ağınki
        kalır, çizimin film kumu videoya geçmez."""
        import cv2
        import torch.nn.functional as F
        if i not in self.hazir:
            if len(self.hazir) > 2:
                self.hazir.pop(min(self.hazir))
            g, o = (cv2.imread(os.path.join(self.klasor, f"{x}_{i}.png")).astype(np.float32) for x in "go")
            bas, yol = np.zeros((*g.shape[:2], 2), np.uint8), lambda ad: os.path.join(self.klasor, f"{ad}_{i}.png")
            if insan := os.path.isfile(yol("k")):             # gerçek fotoğraf modelinin çizdiği insanlar
                bas[..., 1] = cv2.imread(yol("k"), 0)
            if i in self.baslar:
                b, m = (cv2.imread(os.path.join(self.klasor, f"{x}_{i}.png")) for x in "bm")
                bas[..., 0] = m[..., [2 - n for n in self.baslar[i]]].max(2)
                o = np.where(bas[..., :1] > 0, b, o).astype(np.float32)
            if os.path.isfile(yol("n")):                      # yakından çizilen eller
                m = cv2.imread(yol("n"), 0)
                o, bas[..., 1] = np.where(m[..., None] > 0, cv2.imread(yol("e")), o).astype(np.float32), np.maximum(bas[..., 1], m)
            for x, y, w, h in self.kapali[i]:
                m = np.zeros((*g.shape[:2], 1), np.float32)
                cv2.ellipse(m, (x + w // 2, y + h // 2), (w, h), 0, 0, 360, 1, -1)
                m = cv2.GaussianBlur(m, (0, 0), max(1, w / 6))[..., None]
                o = o * (1 - m) + g * m
            t, g = (_tensor(x.round().astype(np.uint8)[..., ::-1], cihaz) for x in (o, g))
            var = bas.any()                                   # insan o karede bulunamadıysa k_ dosyası bomboştur
            esleme = None
            if insan and var:
                yer, o_ = _tensor(bas, cihaz).amax(1, keepdim=True), min(t.shape[2:]) / 720
                esleme, ham = _renk_esle(g, t, yer, o_), g
                g = _renklendir(ham, esleme, yer)
                esleme = esleme, _renk_artigi(ham, g, t, yer, o_)
            y = self.buyut(t).float()
            p, o = _parlaklik(y), min(y.shape[2:]) / 1080
            ayrinti = _bul((p - _bul(p, 2 * o)).abs(), 4 * o) * 255
            kum = F.interpolate(t, size=y.shape[2:], mode="bicubic", align_corners=False) - y
            self.hazir[i] = ((y + kum * ((ayrinti - 0.6) / 1.8).clamp(0, 1) / 2).clamp(0, 1),
                             tuple(_boyla(x, y.shape[2:]) for x in (g, _tensor(bas, cihaz))) if var else None, esleme)
        y, bas, esleme = self.hazir[i]
        return y.to(cihaz), bas and tuple(x.to(cihaz) for x in bas), esleme and tuple(x.to(cihaz) for x in esleme)

    def yerine_koy(self, y, ilk: int):
        """y: büyütülmüş kareler (B, 3, H, W; RGB 0..1), ilkinin numarası ilk."""
        import torch
        with self.kilit:
            for b in range(len(y)):
                if ilk + b not in self.uclar:
                    continue
                try:
                    yeni = self._isle(y[b:b + 1].float(), ilk + b)
                except torch.cuda.OutOfMemoryError:           # bir kez daha: dokuyu bırakınca insanlar sahnenin ortasında videonun rengine dönerdi
                    yeni = None
                if yeni is None:
                    self.hazir.clear()
                    torch.cuda.empty_cache()
                    yeni = self._isle(y[b:b + 1].float(), ilk + b)
                y[b:b + 1] = yeni.to(y.dtype)
        return y

    def _isle(self, e, kare: int):
        boy, araliklar = e.shape[2:], self.uclar[kare]
        artik, o, uclar = 0, min(boy) / 720, [(a, c, pay, *self._cizim(a, e.device)) for a, c, pay in araliklar[-1]]
        yerler = []
        for a, c, *_ in uclar:
            w, guven = self.harita.al(a, c, kare, boy, e.device)
            if len(araliklar) > 1:                            # iki aralığın ortasındaki çizim: iki komşusundan birine taşınan yer kalır
                guven = guven.maximum(self.harita.al(a, araliklar[0][-1][1], kare, boy, e.device)[1])
            yerler.append((w, guven))
        if boyali := [(pay * (guven + 0.01), pay, _al(bas[1], w).amax(1, keepdim=True), x, w)
                      for (_, _, pay, _, bas, x), (w, guven) in zip(uclar, yerler) if x is not None]:
            # Karedeki insan, iki ucundaki çizimlerin renklerine yavaşça geçer
            yer = sum(g * m for g, _, m, *_ in boyali) / sum(g for g, *_ in boyali)
            artik = yer * _artigi_tasi([(x[1], w, p) for _, p, _, x, w in boyali], e, o)
            e = _renklendir(e, sum(p * x[0] for _, p, _, x, _ in boyali), yer)
        for n, ((_, _, pay, cizim, bas, _), (w, guven)) in enumerate(zip(uclar, yerler)):
            uclar[n] = *uydur(cizim, w, guven, e, o, bas), pay
        return karistir((e + artik).clamp(0, 1), uclar, o)


def plani_bekle(yol: str, en_cok: float = 960) -> list[str]:
    """Planı biten işlerin adları ("hizli", "doku"): üretim, planlar bitince bu dosyaya yazar (otonom_uretim.yeniden_ciz)."""
    son = time.time() + en_cok
    while not os.path.isfile(yol):
        if time.time() > son:
            raise TimeoutError("planlar bitmedi")
        time.sleep(.1)
    return json.loads(Path(yol).read_text(encoding="utf-8"))


def hepsini_ciz(klasor: str, hizli: str, cihaz: str = "cuda", plan_dosyasi: str = "") -> str:
    """Hızlı yerleri (hizli_ciz planı) ve dokuyu modeli bir kez yükleyip çizer; biri düşerse öteki yine çizilir. Üretimin okuduğu satırları
    döndürür, düşen işin satırı yoktur. plan_dosyasi: planlar işlemcide sürerken model yüklenir, sonra plani_bekle'nin verdiği işler çizilir."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import otonom_kareler as k
    from hizli_ciz import metin_kodu
    import hizli_ciz
    bas, sureler, boru = time.time(), [], None

    def gecti(ne: str):
        nonlocal bas
        sureler.append(f"{ne} {time.time() - bas:.0f}")
        bas = time.time()
    if plan_dosyasi:
        for metin in (hizli_ciz.METIN, hizli_ciz.DUZENLI, METIN, METIN_BAS, METIN_SAKALSIZ):       # kodları diskte saklıdır, metin modeli yalnız ilk videoda yüklenir
            metin_kodu(k, cihaz, metin)
        boru = k.cizici_yukle(cihaz)
        gecti("planlar sürerken klein yüklemesi")
        hazir = plani_bekle(plan_dosyasi)
        klasor, hizli = klasor if "doku" in hazir else "", hizli if "hizli" in hazir else ""
        gecti("planları bekleme")
    isler = [x for x in (("HIZLI_CIZIM", hizli_ciz.METIN, hizli_ciz.ciz, hizli), ("DOKU_CIZIM", METIN, ciz, klasor)) if x[3]]
    plan, satirlar = json.loads(Path(klasor, "plan.json").read_text(encoding="utf-8")) if klasor else {}, []
    if boru is None:
        for metin in dict.fromkeys([x[1] for x in isler] + [hizli_ciz.DUZENLI] * bool(hizli) + _bas_metinleri(plan)):
            metin_kodu(k, cihaz, metin)                       # metin modeli çizen modelden önce yüklenip kalkar
        gecti("metinler")
        boru = k.cizici_yukle(cihaz)
        gecti("klein yüklemesi")
    for ad, _, isle, yer in isler:
        try:
            satirlar.append("{}={},{}".format(ad, *isle(yer, cihaz, boru=boru)))
        except Exception as e:
            print(f"[!] {ad} çizilemedi ({type(e).__name__}: {e})", flush=True)
        gecti("hızlı yerler" if ad == "HIZLI_CIZIM" else "doku (modelleriyle)")
    # Üretim çıktının yalnız son 700 harfini görür: bütün süreler en sonda, tek satırda
    print(f"[zaman] bütün çizim, sn: {', '.join(sureler)}", flush=True)
    return "\n".join(satirlar)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("adim", choices=["planla", "ciz"])
    p.add_argument("--klasor", default="")
    p.add_argument("--video")
    p.add_argument("--kesmeler", default="")
    p.add_argument("--kareler", default="", help="planla: kare adımının sonucu (kareler.json)")
    p.add_argument("--hizli", default="", help="ciz: hizli_ciz.py planının klasörü")
    p.add_argument("--plan-dosyasi", dest="plan_dosyasi", default="", help="ciz: model planlar sürerken yüklenir, planı biten işler bu dosyadan okunur")
    a = p.parse_args()
    if a.adim == "planla":
        print(f"DOKU_KARE={planla(a.video, a.klasor, [int(k) for k in a.kesmeler.split(',') if k.strip()], a.kareler)}", flush=True)
    else:
        print(hepsini_ciz(a.klasor, a.hizli, plan_dosyasi=a.plan_dosyasi), flush=True)
