"""En hızlı hareket eden yeri yeniden çizer: sallanan el, dönen baş (FLUX.2 klein 4B, Apache-2.0; ilk kareleri çizen modelin kendisi).

Kareden kareye 8 pikselden hızlı giden yerde video modeli ayrıntıyı hiç çizmiyor: parmaklar leke, dönen yüz erimiş çıkıyor. Netleştirme
ağları (hareket_netlik) olmayan parmağı geri getiremez; DSTNet+'ın beş eğitimi ve kademeli boy denendi, leke leke kaldı (26 Aralık 2026,
3fx2t8g5). Burada o yerin kareleri, aynı sahnenin NET bir karesiyle birlikte dört bölmeli tek resim olarak modele verilir:
- Net örnek yüzü, eli ve malzemeyi belirler. Örneksiz çizimde taş kumaşa döndü.
- Üç kare birlikte çizilince el üçünde de aynı kalır; tek tek çizilince her karede başka el çıktı.
- Metinde ne kişi ne eşya anlatılır: "gray beard" yazınca yumruk sakallı bir başa döndü.
Çizim, girdisiyle geniş ölçekte örtüşmüyorsa ya da olmayan bir yüz getirdiyse atılır, o yer eskisi gibi kalır.

Üç adım, iki ortam: planla (cv2) -> ciz (diffusers, kare ortamı; doku_tazele ile aynı model yüklemesinde) -> hareket_netlik.netlestir(yamalar=klasör) içinde uygula (cv2).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pickle
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from itertools import pairwise
from pathlib import Path

import numpy as np

METIN = ("Four moments of one shot. The top left panel is already sharp. Make the other three panels just as sharp: remove all of their motion "
         "blur and show the same subject with exactly the same details, materials and textures as in the top left panel. Keep the pose, position, "
         "framing, colors, lighting and background of every panel exactly the same.")
# Karanlıkta bölmelerin sınırı görünmeyince model dört bölmeyi üç sütuna yayıyordu (1 Ocak, dazzpn08, kuyudaki ip: uyum 0,1). Düzen yazılıp araya açık çizgi
# konunca üç resimde de dört bölme yerinde kaldı; biri tuttu (0,97), ikisinde örnekteki kova alt bölmeye sızdı (0,87 ve 0,94). Yalnız çizgi ya da yalnız söz
# yetmedi (0,1-0,7). Sınırı görünen resimde kullanılmaz: orada köpeğin pençesini insan eline çevirdi.
DUZENLI = METIN.replace("Four moments of one shot.", "A square picture divided into exactly four equal square panels, two columns and two rows: four moments of one shot.")
CIZGI = 4                   # çizginin yarı kalınlığı; çizimden iki piksel fazlası silinir
SINIR = 0.4                 # bölme sınırının bundan azı görünüyorsa: ip 0,17-0,31, eski 1311 resmin yüzde 99'unda üstünde
BOLME = 384                 # bir karenin çizildiği boy; 256'da taş kumaşa, parmaklar birbirine karıştı
HIZ = 8.0                   # kareden kareye piksel (468x832'de): bunun altını hareket_netlik temizliyor
KESKIN_HIZ = 12.0           # 720x1280 çizen motorun (Cosmos3) sınırı: 8-11 pikselde el, yüz ve kumaş net çıkıyor (31 Aralık, bvjcs0b9), yeniden çizmek boşuna değiştirirdi
PAY = 0.06                  # pencerenin en az bu kadarı hızlıysa o kare çizilir
EN_AZ, GECIS = 3, 2         # en kısa bölüm (kare); iki ucunda asıl kareye yumuşak geçiş (kare)
EN_AZ_GUC = 0.4             # bunun altındaki yer (karanlık kumaş, kararan son) göze batmıyor, çizilmez
KAMERA = 0.5                # karenin yarısından çoğu hızlıysa kamera dönüyordur: bütün kare çizilemez, yalnız yüz ve el izlenir
TEN_PAY = 9, 41             # o karelerde tenin çevresinden plana ve maskeye giren pay (yarım boyda, 468x832'de piksel)
ORNEK_UZAK = 60             # örnek kare bölümden en çok bu kadar uzakta aranır
BASTAN = 24                 # sahnenin başına her zaman bakılır: orası çizilen kareden başlar, nettir. Koşan adamın son saniyesi örneksiz kalıyordu
PENCERE = (144, 288)        # çizilen karenin en küçük ve en büyük kenarı (kaynak pikseli)
# En hızlı yerden başlanır, süreye sığmayan bölüm yalnız netleştirilmiş kalır. Çakıl (30 sn, çok hareketli) 28 bölüm, 141 resimdir; resim başına
# ~2 sn tahminiyle eski 120 sn bunun yarısına yetmezdi.
SURE = float(os.environ.get("MERT_HIZLI_CIZ_SN", "300"))
LEVHA = 3                   # denemelerin hiçbiri tutmayınca en kötü bu kadarı (girdi ve bütün çizimleri alt alta) arşive gider: neden tutmadığı yalnız orada görünür
UYUM = 0.90                 # çizimle girdinin 24x24 parlaklık benzerliği; sağlam 40 çizimde en az 0,947
SIKI = 0.95                 # çizgiyle çizilenin sınırı: kovanın sızdığı çizim 0,94'tü


# --- 1: hızlı yerleri bulur ---
def _akislar(kareler):
    """Yarım boyda (T, h, w, 2) akış: i. kareden sonrakine, tam boy pikseli olarak. Son karenin akışı öncekininkidir."""
    import cv2
    h, w = kareler[0].shape[:2]
    kucuk = [cv2.resize(cv2.cvtColor(k, cv2.COLOR_BGR2GRAY), (w // 2, h // 2), interpolation=cv2.INTER_AREA) for k in kareler]
    ag = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)
    f = [2 * ag.calc(a, b, None) for a, b in pairwise(kucuk)]
    return np.stack([*f, f[-1]]) if f else np.zeros((len(kareler), h // 2, w // 2, 2), np.float32)


def _hizlar(akis):
    """Her noktanın o karedeki hızı: gelirken ve giderken olan hızın büyüğü."""
    v = np.hypot(akis[..., 0], akis[..., 1])
    v[1:] = np.maximum(v[1:], v[:-1].copy())
    return v


def _ten(k):
    """Ten renkli noktalar (yüz, el)."""
    import cv2
    y, cr, cb = cv2.split(cv2.cvtColor(k, cv2.COLOR_BGR2YCrCb))
    return (y > 60) & (cr > 138) & (cr < 172) & (cb > 85) & (cb < 128)


def _ten_yakini(k, pay: int):
    """Yarım boyda, tenin ve çevresinin yeri."""
    import cv2
    pay = max(3, round(pay * max(k.shape[:2]) / 832)) | 1
    ten = cv2.resize(_ten(k).astype(np.uint8), (k.shape[1] // 2, k.shape[0] // 2), interpolation=cv2.INTER_NEAREST)
    return cv2.dilate(cv2.morphologyEx(ten, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)), np.ones((pay, pay), np.uint8)) > 0


def _onem(kareler):
    """Her noktanın göze batması (yarım boy): bulanıklık karanlık ceketten önce tende ve kontrastlı yerde görülür."""
    import cv2
    cikti = []
    for k in kareler:
        k = cv2.resize(k, (k.shape[1] // 2, k.shape[0] // 2), interpolation=cv2.INTER_AREA)
        g = cv2.cvtColor(k, cv2.COLOR_BGR2GRAY).astype(np.float32)
        orta = cv2.blur(g, (15, 15))
        fark = np.sqrt(np.maximum(cv2.blur(g * g, (15, 15)) - orta * orta, 0))
        cikti.append(np.clip(fark / 25, 0, 1) + 2 * cv2.blur(_ten(k).astype(np.float32), (9, 9)))
    return np.stack(cikti)


def _keskin(g) -> float:
    import cv2
    return float(np.percentile(np.abs(cv2.Laplacian(cv2.cvtColor(g, cv2.COLOR_BGR2GRAY).astype(np.float32), cv2.CV_32F)), 90))


def _yumusat(x, s: float = 1.5):
    """Pencerenin yolu titremesin."""
    k = np.exp(-0.5 * (np.arange(-4, 5) / s) ** 2)
    return np.convolve(np.pad(np.asarray(x, float), 4, mode="edge"), k / k.sum(), "valid")


def _izle(hizli, oynayan, agirlik, akis, i: int, merkez, yari: int, yon: int, uzat: bool = False):
    """i. karedeki hızlı lekeyi zamanda yon yönünde izler: [(kare, x, y)] (yarım boy). Biraz yavaşlayan leke (oynayan) izlenmeye
    devam eder ki hareketin ortasında net ve bulanık kareler sırayla gelmesin; hiç hızlanmadan altı kare geçerse iz son hızlı karede biter.
    uzat: iz son hızlı karede değil, son oynayan karede biter (bir an hızlanan el)."""
    n, h, w = hizli.shape
    (x, y), cikti, kayip = merkez, [], 0
    while 0 <= i + yon < n and kayip < 6:
        x0, y0 = int(np.clip(x - yari, 0, w - 1)), int(np.clip(y - yari, 0, h - 1))
        f = akis[min(i, i + yon), y0:int(y + yari) + 1, x0:int(x + yari) + 1]
        m = oynayan[i, y0:int(y + yari) + 1, x0:int(x + yari) + 1]
        if m.any():
            x, y = x + yon * float(np.median(f[..., 0][m])) / 2, y + yon * float(np.median(f[..., 1][m])) / 2
        i += yon
        if _ortala(hizli[i], agirlik[i], x, y, yari)[2] > PAY:
            (x, y, _), kayip = _ortala(hizli[i], agirlik[i], x, y, yari), 0
        else:
            (x, y, pay), kayip = _ortala(oynayan[i], agirlik[i], x, y, yari), kayip + 1
            if pay <= PAY:
                kayip += 2
        cikti.append((i, x, y))
    biten = oynayan if uzat else hizli
    while cikti and not _ortala(biten[cikti[-1][0]], agirlik[cikti[-1][0]], *cikti[-1][1:], yari)[2] > PAY:
        cikti.pop()
    return cikti


def _ortala(m, agirlik, x: float, y: float, yari: int):
    """Pencereyi içindeki hızlı lekenin ortasına kaydırır, yüz ve el ağır basar: (x, y, lekenin penceredeki payı)."""
    h, w = m.shape
    pay = 0.0
    for _ in range(3):
        x, y = float(np.clip(x, 0, w - 1)), float(np.clip(y, 0, h - 1))
        x0, y0 = max(0, int(x) - yari), max(0, int(y) - yari)
        yy, xx = np.nonzero(m[y0:int(y) + yari + 1, x0:int(x) + yari + 1])
        pay = len(xx) / (2 * yari) ** 2
        if pay <= PAY:
            break
        g = agirlik[yy + y0, xx + x0] ** 2 + 1e-3             # yüz pencerenin kenarında kalmasın: ceket daha geniş ama ten daha önemli
        x, y = x0 + float(np.average(xx, weights=g)), y0 + float(np.average(yy, weights=g))
    return x, y, pay


def sahne_plani(kareler) -> list[dict]:
    """Tek sahnenin yeniden çizilecek bölümleri: {ilk, boy, yol: [(x, y)], ornekler: her üç kareye (kare, x, y), puan}. Kare numaraları sahnenin içindedir."""
    import cv2
    n, (h, w) = len(kareler), kareler[0].shape[:2]
    if n < EN_AZ + 2:
        return []
    olcek = max(h, w) / 832                                       # sınırlar 468x832'de ölçüldü
    akis = _akislar(kareler)
    hiz = _hizlar(akis) / olcek * (HIZ / KESKIN_HIZ if min(h, w) >= 720 else 1)
    hizli, oynayan = hiz > HIZ, hiz > 0.6 * HIZ
    for i in np.flatnonzero(hizli.mean((1, 2)) > KAMERA):
        yakin = _ten_yakini(kareler[i], TEN_PAY[0])
        hizli[i] &= yakin
        oynayan[i] &= yakin
    en_kucuk, en_buyuk = int(PENCERE[0] * olcek), int(min(PENCERE[1] * olcek, h, w))
    agirlik = np.clip(hiz - HIZ / 2, 0, 12) * _onem(kareler)
    enerji = lambda i: cv2.boxFilter(agirlik[i] * hizli[i], -1, (en_kucuk // 2,) * 2, borderType=cv2.BORDER_CONSTANT)
    tepe = [cv2.minMaxLoc(enerji(i))[1::2] for i in range(n)]     # her karenin en hareketli yeri: (güç, (x, y))
    plan = []
    for _ in range(12):                                           # her turda sahnenin en hareketli yeri seçilir, seçilen yer kapatılır
        i = max(range(n), key=lambda j: tepe[j][0])
        guc, (x, y) = tepe[i]
        x, y, pay = _ortala(hizli[i], agirlik[i], x, y, en_kucuk // 4)
        if guc <= 0 or pay <= PAY:
            break
        kapali = cv2.morphologyEx(hizli[i].astype(np.uint8), cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
        _, no, kutu, _ = cv2.connectedComponentsWithStats(kapali)
        yakin = no[max(0, int(y) - 8):int(y) + 9, max(0, int(x) - 8):int(x) + 9]
        kenar = 2 * max(kutu[np.bincount(yakin[yakin > 0]).argmax()][2:4]) if yakin.any() else 0
        boy = int(np.clip(1.3 * kenar, en_kucuk, en_buyuk)) // 2 * 2
        x, y, _ = _ortala(hizli[i], agirlik[i], x, y, boy // 4)
        # Sınırı yalnız bir iki karede aşan el de öncesinde ve sonrasında lekelidir: kalası bırakan elin parmakları öyle kaldı (31 Aralık, bipddbg3, 4,75. sn)
        for uzat in (False, True):
            iz = [*_izle(hizli, oynayan, agirlik, akis, i, (x, y), boy // 4, -1, uzat)[::-1], (i, x, y), *_izle(hizli, oynayan, agirlik, akis, i, (x, y), boy // 4, 1, uzat)]
            if len(iz) >= EN_AZ:
                break
        if len(iz) < EN_AZ:                                       # izi kaybolan (yön değiştiren) el: yeri birkaç karede pencereden çıkmaz
            iz = [*((j, *iz[0][1:]) for j in range(max(0, iz[0][0] - GECIS), iz[0][0])), *iz, *((j, *iz[-1][1:]) for j in range(iz[-1][0] + 1, min(n, iz[-1][0] + 1 + GECIS)))]
        a, b = iz[0][0], iz[-1][0] + 1
        bas, son = max(0, a - GECIS), min(n, b + GECIS)           # uçlardaki geçiş kareleri de çizilir
        m = np.array([iz[min(max(j - a, 0), b - a - 1)][1:] for j in range(bas, son)]) * 2
        m = _yuzu_al(kareler, oynayan, bas, m, boy)
        x, y = (np.clip(_yumusat(m[:, j]) - boy / 2, 0, s - boy).round().astype(int) for j, s in ((0, w), (1, h)))
        yol = list(zip(x.tolist(), y.tolist()))
        guc = 0.0
        for j, (px, py) in zip(range(bas, son), yol):
            yer = np.s_[j, py // 2:(py + boy) // 2, px // 2:(px + boy) // 2]
            guc += float((agirlik[yer] * hizli[yer]).sum()) / (en_kucuk // 2) ** 2
            hizli[yer] = False
            ix, iy = (int(v) for v in iz[min(max(j - a, 0), b - a - 1)][1:])
            hizli[j, max(0, iy - 8):iy + 9, max(0, ix - 8):ix + 9] = False      # yumuşatılan yol lekeyi kaçırsa da aynı yer yine seçilmesin
            tepe[j] = cv2.minMaxLoc(enerji(j))[1::2]
        ornekler = _ornekler(kareler, hiz, bas, son, yol, boy) if b - a >= EN_AZ and guc / (son - bas) > EN_AZ_GUC else None
        if ornekler:
            plan.append({"ilk": bas, "boy": boy, "yol": yol, "ornekler": ornekler, "yedekler": _yedekler(kareler, hiz, bas, yol, boy, ornekler), "puan": round(guc / (son - bas), 3)})
    return plan


def _yuzu_al(kareler, oynayan, bas: int, m, boy: int):
    """Pencerelerin ortaları (tam boy), içlerindeki oynayan ten kenardan en az boy * 0,3 içeride kalacak kadar kaydırılmış: ceketi izleyen
    pencere başın üstünü kesiyor, saçın yarısı net yarısı bulanık kalıyordu."""
    m, (h, w) = m.astype(float), kareler[0].shape[:2]
    for i, orta in enumerate(m):
        kose = [int(np.clip(c - boy / 2, 0, s - boy)) for c, s in zip(orta, (w, h))]
        ten = _ten(kareler[bas + i][kose[1]:kose[1] + boy:2, kose[0]:kose[0] + boy:2])
        ten &= oynayan[bas + i, kose[1] // 2:, kose[0] // 2:][:ten.shape[0], :ten.shape[1]]
        if ten.mean() > 0.003:
            for e, yer in enumerate(np.nonzero(ten)[::-1]):
                yuz = kose[e] + 2 * float(yer.mean())
                orta[e] = np.clip(kose[e] + boy / 2, yuz - 0.2 * boy, yuz + 0.2 * boy)
    return m


def _ornekler(kareler, hiz, bas: int, son: int, yol, boy: int):
    """Her üç kareye, öznenin aynı yanının net göründüğü kare: [(kare, x, y)]. Üçlünün ortası küçük boyda sahnenin öteki karelerinde
    aranır; benzer, keskin ve o kadar ten görünen yer seçilir: sırtı dönük adam sırtının, yüzü görününce yüzünün net karesine bakar; yakın puanda önceki örnek kalır ki yüz üçlüden üçlüye değişmesin. Bölümden belirgin net kare yoksa None."""
    import cv2
    n, (h, w) = len(kareler), kareler[0].shape[:2]
    k = max(1, round(9 * max(h, w) / 832))                        # 468x832'de 9 kat küçükte hareket bulanıklığı görünmez
    kucult = lambda g: cv2.resize(g, (max(1, g.shape[1] // k), max(1, g.shape[0] // k)), interpolation=cv2.INTER_AREA)
    kes = lambda i, x, y: kareler[i][y:y + boy, x:x + boy]
    benzerlik = lambda genis, kalip: cv2.minMaxLoc(cv2.matchTemplate(genis, kalip, cv2.TM_CCOEFF_NORMED))[1::2]
    paylar = [float((hiz[i, y // 2:(y + boy) // 2, x // 2:(x + boy) // 2] > HIZ).mean()) for i, (x, y) in zip(range(bas, son), yol)]
    # Lekeli karelere göre: bir an hızlanan elin bölümünde karelerin çoğu nettir, onların ortancasından net kare bulunmazdı
    sinir = 1.15 * float(np.median([_keskin(kes(bas + j, *p)) for j, p in enumerate(yol) if paylar[j] >= max(paylar) / 2]))
    ortalar = [min(g + 1, len(yol) - 1) for g in range(0, len(yol), 3)]
    kaliplar = [kucult(kes(bas + j, *yol[j])) for j in ortalar]
    kucukler = [(i, kucult(kareler[i])) for i in sorted({*range(0, min(BASTAN, bas), 4), *range(max(0, bas - ORNEK_UZAK), bas + 1, 2), *range(son - 1, min(n, son + ORNEK_UZAK), 2)})]
    degerler: dict = {}                                           # (kare, x, y) -> (keskinlik, ten)

    def deger(i, x, y):
        if (i, x, y) not in degerler:
            hizli = float((hiz[i, y // 2:(y + boy) // 2, x // 2:(x + boy) // 2] > HIZ / 2).mean())
            degerler[i, x, y] = _keskin(kes(i, x, y)) * (1 - 0.8 * hizli), float(_ten(kes(i, x, y)).mean())
        return degerler[i, x, y]
    secilen: list = []
    for kalip, orta in zip(kaliplar, ortalar):
        adaylar, ten = [], float(_ten(kes(bas + orta, *yol[orta])).mean())
        for i, kucuk in kucukler:
            if min(kalip.std(), kucuk.std()) >= 1:
                benzer, (x, y) = benzerlik(kucuk, kalip)
                yer = i, min(x * k, w - boy), min(y * k, h - boy)
                if benzer > 0.2 and deger(*yer)[0] > sinir:
                    adaylar.append((yer, benzer))
        if secilen and secilen[-1] and adaylar:
            adaylar.append((secilen[-1], max(0.0, benzerlik(kucult(kes(*secilen[-1])), kalip)[0])))
        if not adaylar:
            secilen.append(None)
            continue
        en_net, puan = max(deger(*yer)[0] for yer, _ in adaylar), []
        for yer, benzer in adaylar:
            net, t = deger(*yer)
            puan.append(benzer ** 0.5 * (0.5 + net / en_net) * (0.1 + (min(t, ten) + 0.01) / (max(t, ten) + 0.01)))
        en_iyi = adaylar[int(np.argmax(puan))][0]
        secilen.append(secilen[-1] if secilen and secilen[-1] and puan[-1] > 0.85 * max(puan) else en_iyi)
    dolu = [i for i, x in enumerate(secilen) if x]
    return [secilen[min(dolu, key=lambda d: abs(d - i))] for i in range(len(secilen))] if dolu else None


def _yedekler(kareler, hiz, bas: int, yol, boy: int, ornekler) -> list:
    """Her üçlüye, çizimi girdisine benzemezse denenecek ikinci örnek: (kare, x, y) ya da None. İlk örnek önce keskinliğe bakar ve başka bir kadrajdan
    gelebilir; bu, üçlüye en çok benzeyen yerdir ve ondan yalnız biraz net olması yeter. Bölümün içindeki yavaş kareler de adaydır."""
    import cv2
    n, (h, w) = len(kareler), kareler[0].shape[:2]
    k = max(1, round(9 * max(h, w) / 832))
    kucult = lambda g: cv2.resize(g, (max(1, g.shape[1] // k), max(1, g.shape[0] // k)), interpolation=cv2.INTER_AREA)
    kes = lambda i, x, y: kareler[i][y:y + boy, x:x + boy]
    kucukler = {i: kucult(kareler[i]) for i in range(max(0, bas - ORNEK_UZAK), min(n, bas + len(yol) + ORNEK_UZAK))}
    cikti = []
    for g, ornek in enumerate(ornekler):
        orta = min(3 * g + 1, len(yol) - 1)
        kalip, net, adaylar = kucult(kes(bas + orta, *yol[orta])), _keskin(kes(bas + orta, *yol[orta])), []
        for i in kucukler:
            if 2 <= abs(i - bas - orta) <= ORNEK_UZAK and min(kalip.std(), kucukler[i].std()) >= 1:
                benzer, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(kucukler[i], kalip, cv2.TM_CCOEFF_NORMED))[1::2]
                adaylar.append((benzer, (i, min(x * k, w - boy), min(y * k, h - boy))))
        puanlar = []
        for benzer, (i, x, y) in sorted(adaylar, reverse=True)[:12]:
            hizli = float((hiz[i, y // 2:(y + boy) // 2, x // 2:(x + boy) // 2] > HIZ).mean())
            kat = _keskin(kes(i, x, y)) / max(net, 1e-3)
            if benzer > 0.2 and kat > 1.05 and (abs(i - ornek[0]) > 2 or max(abs(x - ornek[1]), abs(y - ornek[2])) > boy // 8):
                puanlar.append((benzer * (1 - 0.8 * hizli) * min(kat, 1.3), (i, x, y)))
        cikti.append(max(puanlar)[1] if puanlar else None)
    return cikti


def _kes(kare, x: int, y: int, boy: int):
    import cv2
    return cv2.resize(kare[y:y + boy, x:x + boy], (BOLME, BOLME), interpolation=cv2.INTER_CUBIC)


def planla(video: str, klasor: str, kesmeler=()) -> int:
    """Dört bölmeli resimleri ve plan.json'u yazar; yeniden çizilecek kare sayısını döndürür."""
    import cv2
    import kodlayici
    from hareket_netlik import sahneler
    cv2.setNumThreads(4)                                          # akışın sonucu iş parçacığı sayısına bağlıdır, çekirdek çoksa da değişmez
    okuyan, kareler = cv2.VideoCapture(video), []
    while True:
        tamam, k = okuyan.read()
        if not tamam:
            break
        kareler.append(k)
    okuyan.release()
    bolumler, araliklar, pay = [], sahneler(len(kareler), kesmeler), kodlayici.is_parcasi(24)
    with ThreadPoolExecutor(max(1, pay // 2)) as havuz:
        planlar = list(havuz.map(lambda s: sahne_plani(kareler[s[0]:s[1]]), araliklar))
    for (a, _), plan in zip(araliklar, planlar):
        for p in plan:
            bolumler.append({**p, "ilk": p["ilk"] + a, **{ad: [o and (o[0] + a, *o[1:]) for o in p[ad]] for ad in ("ornekler", "yedekler")}})
    bolumler.sort(key=lambda p: -p["puan"])                       # süre yetmezse en hızlı yerler çizilmiş olsun
    Path(klasor).mkdir(parents=True, exist_ok=True)

    def resimle(x) -> None:
        no, p = x
        sayi, p["resimler"] = len(p["yol"]), []
        for g in range(0, sayi, 3):
            i, x, y = p["ornekler"][g // 3]
            sira = [min(i, sayi - 1) for i in range(g, g + 3)]
            bolme = [_kes(kareler[i], x, y, p["boy"])] + [_kes(kareler[p["ilk"] + i], *p["yol"][i], p["boy"]) for i in sira]
            ad = f"{no:03d}_{g // 3:03d}.png"
            cv2.imwrite(os.path.join(klasor, "g_" + ad), np.vstack([np.hstack(bolme[:2]), np.hstack(bolme[2:])]))
            if yedek := p["yedekler"][g // 3]:
                cv2.imwrite(os.path.join(klasor, "y_" + ad), _kes(kareler[yedek[0]], *yedek[1:], p["boy"]))
            p["resimler"].append(ad)

    with ThreadPoolExecutor(pay) as havuz:
        list(havuz.map(resimle, enumerate(bolumler)))
    Path(klasor, "plan.json").write_text(json.dumps(bolumler), encoding="utf-8")
    return sum(len(p["yol"]) for p in bolumler)


# --- 2: çizer (kare ortamı) ---
def metin_kodu(k, cihaz: str, metin: str = METIN):
    """Metin hiç değişmez: kodu bir kez hesaplanıp saklanır, metin modelinin yüklenmesi her videoda beklenmez."""
    import torch
    iz = hashlib.sha1(f"{k.MODEL} {k.MODEL_SURUM} {metin}".encode()).hexdigest()[:12]
    yol = Path(os.environ.get("MERT_YUZ_KLASOR", "/workspace/loras"), f"hizli_ciz_{iz}.pt")
    try:
        return torch.load(yol, weights_only=True)
    except (OSError, RuntimeError, ValueError, EOFError, pickle.UnpicklingError):
        kod = k.promptlari_kodla([metin], cihaz)[0]
    try:
        yol.parent.mkdir(parents=True, exist_ok=True)
        torch.save(kod, f"{yol}.{os.getpid()}")
        os.replace(f"{yol}.{os.getpid()}", yol)
    except OSError:
        pass
    if cihaz == "cuda":
        torch.cuda.empty_cache()
    return kod


def _sinir(resim) -> float:
    """Yan yana bölmelerin arasındaki sınırın ne kadarı görünüyor (0-1); iki sınırın az görüneni."""
    from PIL import Image
    r, m = np.asarray(resim.convert("RGB").resize((96, 96), Image.BOX), np.float32), 48
    return float(min((np.abs(x[m - 1] - x[m]).mean(1) > 12).mean() for x in (r, r.transpose(1, 0, 2))))


def _cizgiye(resim, kaynak=None, yari: int = CIZGI):
    """Bölmelerin arasına açık çizgi çeker; kaynak verilirse çizginin yerine onun pikselleri döner."""
    from PIL import Image
    resim = resim.copy()
    for kutu in ((BOLME - yari, 0, BOLME + yari, 2 * BOLME), (0, BOLME - yari, 2 * BOLME, BOLME + yari)):
        resim.paste(kaynak.crop(kutu) if kaynak else Image.new("RGB", (kutu[2] - kutu[0], kutu[3] - kutu[1]), (235, 235, 235)), kutu)
    return resim


def ciz(klasor: str, cihaz: str = "cuda", sure: float = SURE, boru=None) -> tuple[int, int]:
    """(çizilen bölüm, süreye sığmayan bölüm). Süre modelin yüklenmesinden sonra sayılır; yarım bölüm bırakılmaz. boru: yüklü model."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from PIL import Image

    import otonom_kareler as k
    bolumler = json.loads(Path(klasor, "plan.json").read_text(encoding="utf-8"))
    if not bolumler:
        return 0, 0
    kod, duzenli = metin_kodu(k, cihaz), metin_kodu(k, cihaz, DUZENLI)
    boru, bas, cizilen, atlanan, resim = boru or k.cizici_yukle(cihaz), time.time(), 0, 0, 0

    kutular = [(x, y, x + BOLME, y + BOLME) for y in (0, BOLME) for x in (0, BOLME)]
    dosya = lambda on, ad: os.path.join(klasor, on + ad)

    def duzelt(o, g) -> float:
        """Çizimin rengini girdisine döndürür; üç karesinin girdisiyle en düşük uyumu."""
        for kutu in kutular:
            o.paste(k.rengi_koru(o.crop(kutu), g.crop(kutu)), kutu)             # model her bölmeyi ayrı ayrı açıp sarartabiliyor
        # uyum() ile aynı ölçü; cv2 bu ortama ayrı bir kurulumla gelir, çizim ona bağlı kalmasın
        return min(_benzer(*(np.asarray(r.crop(kutu).convert("L").resize((24, 24), Image.BOX), np.float32).ravel() for r in (o, g))) for kutu in kutular[1:])

    def bitir(o, g, ad: str) -> tuple[float, str]:
        benzer = duzelt(o, g)
        o.save(dosya("o_", ad), compress_level=1)
        return benzer, ad

    # Renk ve yazma (resim başına ~0,2 sn) arkada sürer, kart sıradaki resme hemen başlar: 31 Aralık'ta 250 resim 226 sn sürdü (bvjcs0b9)
    with ThreadPoolExecutor(4) as havuz:
        biten = []
        for p in bolumler:
            gecen = time.time() - bas
            if resim and gecen * (1 + len(p["resimler"]) / resim) > sure:
                atlanan += 1
                continue
            for ad in p["resimler"]:
                with Image.open(os.path.join(klasor, "g_" + ad)) as g:
                    g = g.convert("RGB")
                biten.append(havuz.submit(bitir, k.ciz(boru, kod, 2 * BOLME, 2 * BOLME, 7, cihaz, [g]), g, ad))
                resim += 1
            cizilen += 1
        sonuclar = [b.result() for b in biten]  # yazma hatası yutulmaz
    tutmayan = sorted(s for s in sonuclar if s[0] < UYUM)
    levhalar = 0
    for benzer, ad in tutmayan:
        g, ilk = (Image.open(dosya(on, ad)).convert("RGB") for on in ("g_", "o_"))
        levha, ayrik = [g, ilk], _sinir(g) < SINIR
        # Önce neden giderilir: sınırı görünmeyen bölmeler ayrılır. Sonra ikinci örnek, sonra iyi olan örnekle başka tohum
        denemeler = [("bölmeler ayrılarak", 7)] * ayrik + [("ikinci örnekle", 7)] * os.path.isfile(dosya("y_", ad)) + [("başka tohumla", t) for t in (8, 9)]
        for ne, tohum in denemeler[:2]:
            if (gecen := time.time() - bas) * (1 + 1 / resim) > sure:
                break
            resim += 1
            girdi = g.copy()
            if ne == "ikinci örnekle":
                girdi.paste(Image.open(dosya("y_", ad)).convert("RGB"), (0, 0))
            o = k.ciz(boru, duzenli if ayrik else kod, 2 * BOLME, 2 * BOLME, tohum, cihaz, [_cizgiye(girdi) if ayrik else girdi])
            o = _cizgiye(o, girdi, CIZGI + 2) if ayrik else o
            yeni = duzelt(o, girdi)
            levha.append(o)
            print(f"[hizli_ciz] {ad} {ne} yeniden çizildi: uyum {benzer:.2f} -> {yeni:.2f}", flush=True)
            if yeni > benzer and (not ayrik or yeni >= SIKI):
                g, benzer = girdi, yeni
                g.save(dosya("g_", ad), compress_level=1)
                o.save(dosya("o_", ad), compress_level=1)
            if benzer >= UYUM:
                break
        if benzer < UYUM and levhalar < LEVHA:          # bulanık kalan yerin nedeni arşivdeki resimden okunur
            levhalar += 1
            son = Image.new("RGB", (2 * BOLME, len(levha) * 2 * BOLME))
            for i, r in enumerate(levha):
                son.paste(r, (0, i * 2 * BOLME))
            son.save(dosya("hizli_", ad), compress_level=1)
    print(f"[zaman] hızlı yer çizimi: {resim} resim ({len(tutmayan)} tutmayan) {time.time() - bas:.1f} sn", flush=True)
    return cizilen, atlanan


# --- 3: videoya koyar ---
def _rengi_uydur(yeni, eski):
    """Ten resimden resme sararıp soğumasın: renk farkının geniş ölçeklisi girdiden alınır, parlaklığın yalnız çok geniş olanı.
    Renk farkı yalnız kendine benzeyen renklerin arasında yayılır; düz yayılınca kırmızı atkının çevresinde gök kızarıyordu."""
    import cv2
    y, e = (cv2.cvtColor(x, cv2.COLOR_BGR2YCrCb).astype(np.float32) for x in (yeni, eski))
    k, fark = (cv2.resize(x, (96, 96), interpolation=cv2.INTER_AREA) for x in (y, e - y))
    toplam, agirlik = np.zeros_like(fark[..., 1:]), np.zeros((96, 96, 1), np.float32)
    for dy in range(-9, 10, 3):
        for dx in range(-9, 10, 3):
            kay = np.float32([[1, 0, dx], [0, 1, dy]])
            k2, f2 = (cv2.warpAffine(x, kay, (96, 96), flags=cv2.INTER_NEAREST, borderMode=cv2.BORDER_REPLICATE) for x in (k, fark))
            a = np.exp(-(dx * dx + dy * dy) / 50 - ((k2 - k) ** 2 * (0.25, 1, 1)).sum(2, keepdims=True) / 200).astype(np.float32)
            toplam += a * f2[..., 1:]
            agirlik += a
    pay = np.dstack([cv2.GaussianBlur(fark[..., 0], (0, 0), 12), toplam / agirlik])
    y += cv2.resize(pay, y.shape[1::-1], interpolation=cv2.INTER_LINEAR)
    return cv2.cvtColor(y.clip(0, 255).round().astype(np.uint8), cv2.COLOR_YCrCb2BGR)


def _bantlar(x):
    """(en ince, ince, orta ayrıntı, kalan): toplamı resmin kendisi."""
    import cv2
    kat = [x.astype(np.float32), *(cv2.GaussianBlur(x.astype(np.float32), (0, 0), s) for s in (1, 3, 9))]
    return [*(a - b for a, b in pairwise(kat)), kat[-1]]


def _sertlik(ornek, cizilen) -> list[float]:
    """Model net örneği de çiziyor ve ayrıntısını 1,2-2,4 kat sertleştiriyor: her bantta örneğin asıl hâline dönmek için gereken kat.
    Uygulanmazsa yüz hareket boyunca buruşuk ve pütürlü, durunca birden düz görünüyor."""
    return [float(np.clip(1.1 * a.std() / max(b.std(), 1e-3), 0.3, 1)) for a, b in zip(_bantlar(ornek)[:3], _bantlar(cizilen)[:3])]


def _benzer(a, b) -> float:
    return float(np.corrcoef(a, b)[0, 1]) if a.std() > 1 and b.std() > 1 else 0.0


def uyum(yeni, eski) -> float:
    """İki resmin geniş ölçekli parlaklık benzerliği (1 aynı)."""
    import cv2
    return _benzer(*(cv2.resize(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY), (24, 24), interpolation=cv2.INTER_AREA).ravel().astype(np.float32) for x in (eski, yeni)))


def yuz_sayar():
    """Bölmedeki yüzleri sayan işlev."""
    import cv2
    from yuz_netlik import BULUCU, ESIK, _dosya
    dosya, yerel = _dosya(*BULUCU), threading.local()           # bulucu iş parçacıkları arasında paylaşılamaz: her birinin kendininki

    def say(resim) -> int:
        if not hasattr(yerel, "bulucu"):
            yerel.bulucu = cv2.FaceDetectorYN.create(dosya, "", (BOLME, BOLME), ESIK, 0.3, 20)
        bulunan = yerel.bulucu.detect(resim)[1]
        return 0 if bulunan is None else len(bulunan)
    return say


def yamalar(klasor: str, kareler, yuz_say=None) -> tuple[dict[int, list], int]:
    """({kare no: [(x, y, yama, maske)]}, atılan çizim). kareler: videonun netleştirilmemiş kareleri.
    yuz_say(resim) -> yüz sayısı; çizim girdide ve örnekte olmayan bir yüz getirdiyse atılır. Atılan yalnız o çizimin üç karesidir: 31 Aralık'ta
    tutmayan 5 çizim bölümleriyle birlikte 141 karenin 67'sini leke bırakmıştı."""
    import cv2
    import kodlayici
    yol = Path(klasor, "plan.json")
    bolumler, cikti, atilan = json.loads(yol.read_text(encoding="utf-8")) if yol.is_file() else [], {}, 0

    def bolum(p) -> tuple[list, list[str]]:
        """([(kare no, yama)], atılan çizimlerin satırları)"""
        yamalari, satirlar = [], []
        if not all(Path(klasor, "o_" + ad).is_file() for ad in p["resimler"]):
            return yamalari, satirlar
        n, boy, ayir = len(p["yol"]), p["boy"], lambda r: [r[a:a + BOLME, b:b + BOLME] for a in (0, BOLME) for b in (0, BOLME)]
        yeni, eski, sert, tutan = [], [], [], []
        kucult = lambda r: cv2.resize(r, (boy, boy), interpolation=cv2.INTER_AREA)
        for ad in p["resimler"]:
            g, o = (cv2.imread(os.path.join(klasor, onek + ad)) for onek in ("g_", "o_"))
            ornek, *eskiler = ayir(g)
            ornek_cizimi, *yeniler = ayir(o)
            eski += eskiler
            yeni += yeniler
            sert += [_sertlik(kucult(ornek), kucult(ornek_cizimi))] * 3
            benzer = min(map(uyum, yeniler, eskiler))
            fazla_yuz = bool(yuz_say) and max(map(yuz_say, yeniler)) > max(map(yuz_say, [ornek, *eskiler]))
            tutan.append(benzer >= UYUM and not fazla_yuz)
            if not tutan[-1]:
                satirlar.append(f"[hizli_ciz] {ad} atıldı: uyum {benzer:.2f}{', fazla yüz' if fazla_yuz else ''}")
        yeni, eski = yeni[:n], eski[:n]
        tutan = [tutan[i // 3] for i in range(n)]
        uzak = [min((abs(i - j) for j in range(n) if not tutan[j]), default=n) for i in range(n)]        # atılan karelere de yumuşak geçilir
        yeni = [_bantlar(kucult(_rengi_uydur(y, e))) for y, e in zip(yeni, eski)]
        yeni = [(sum(b * k for b, k in zip(y, s)) + y[-1]).clip(0, 255).round().astype(np.uint8) for y, s in zip(yeni, sert)]
        for i, m in enumerate(_maskeler(kareler[p["ilk"]:p["ilk"] + n], p["yol"], boy)):
            pay = min(1.0, (i + 1) / (GECIS + 1), (n - i) / (GECIS + 1), uzak[i] / (GECIS + 1))
            if pay:
                yamalari.append((p["ilk"] + i, (*p["yol"][i], yeni[i], m * pay)))
        return yamalari, satirlar
    # Bölümler birbirinden bağımsızdır, yan yana işlenir; sıraları (en önemlisi önde) korunur
    with ThreadPoolExecutor(kodlayici.is_parcasi(24)) as havuz:
        for yamalari, satirlar in havuz.map(bolum, bolumler):
            atilan += len(satirlar)
            if satirlar:
                print(*satirlar, sep="\n", flush=True)
            for i, yama in yamalari:
                cikti.setdefault(i, []).append(yama)
    return cikti, atilan


def _maskeler(kareler, yol, boy: int):
    """Penceredeki hızlı yer (yumuşak kenarlı): duran arka plan ve yavaşlayan özne asıl hâliyle kalır, pencerenin kenarı belli olmaz."""
    import cv2
    h, w = kareler[0].shape[:2]
    genis, p, cikti = max(3, boy // 12) | 1, boy // 14, []
    for kare, (x, y), v in zip(kareler, yol, _hizlar(_akislar(kareler)) * 832 / max(h, w)):
        kamera = float(np.clip(5 * ((v > HIZ).mean() - KAMERA) + 0.5, 0, 1))        # sınırın iki yanında kademeli, kareden kareye yanıp sönmesin
        v = cv2.resize(v, (w, h), interpolation=cv2.INTER_LINEAR)[y:y + boy, x:x + boy]
        m = cv2.morphologyEx(np.clip(2 * v / HIZ - 1, 0, 1), cv2.MORPH_CLOSE, np.ones((genis, genis), np.uint8))
        m = cv2.GaussianBlur(cv2.dilate(m, np.ones((9, 9), np.uint8)), (0, 0), 3)
        if kamera:                                                # akan arka planın ortasında net bir pencere görünmesin
            yakin = cv2.resize(_ten_yakini(kare, TEN_PAY[1]).astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR)
            m *= 1 - kamera * (1 - cv2.GaussianBlur(yakin, (0, 0), 12)[y:y + boy, x:x + boy])
        k = np.zeros((boy, boy), np.float32)
        k[0 if y == 0 else p:boy if y + boy >= h else boy - p, 0 if x == 0 else p:boy if x + boy >= w else boy - p] = 1     # karenin kenarında erimez
        cikti.append(m * cv2.GaussianBlur(k, (0, 0), p / 2, borderType=cv2.BORDER_REPLICATE))
    return [np.mean(cikti[max(0, i - 1):i + 2], 0) for i in range(len(cikti))]      # maske kareden kareye yanıp sönmesin


def uygula(kare, yamalar_):
    """Yamaları kareye koyar; üst üste gelen yerde en önemli bölüm (ilk sıradaki) üstte kalır."""
    for x, y, yama, maske in reversed(yamalar_):
        b, m = len(yama), maske[..., None]
        kare[y:y + b, x:x + b] = (kare[y:y + b, x:x + b] * (1 - m) + yama * m).round().astype(np.uint8)
    return kare


def butun_maske(yamalar_: dict[int, list], n: int, h: int, w: int):
    """Karelerin çizimle örtülen payı: (n, h/2, w/2) uint8."""
    import cv2
    cikti = np.zeros((n, h // 2, w // 2), np.uint8)
    for i, liste in yamalar_.items():
        acik = np.ones((h, w), np.float32)
        for x, y, yama, maske in liste:
            acik[y:y + len(yama), x:x + len(yama)] *= 1 - maske
        cikti[i] = (cv2.resize(1 - acik, (w // 2, h // 2), interpolation=cv2.INTER_AREA) * 255).round()
    return cikti


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("adim", choices=["planla"])
    a.add_argument("--klasor", required=True)
    a.add_argument("--video", required=True)
    a.add_argument("--kesmeler", default="")
    a = a.parse_args()
    print(f"HIZLI_KARE={planla(a.video, a.klasor, [int(k) for k in a.kesmeler.split(',') if k.strip()])}", flush=True)
