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
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from itertools import pairwise
from pathlib import Path

import numpy as np

METIN = ("The exact same photograph, with the same subjects, the same faces and expressions, the same pose, framing, colours and light, but captured "
         "by a better camera: every surface keeps exactly the material it already has and shows its true fine texture, down to the smallest natural "
         "detail. Crisp natural film still.")
KISA = 720                  # çizimin kısa kenarı; 576'da doku biraz yumuşak kaldı
ARALIK = (4, 24)            # iki çizim arası en az ve en çok kare
ORTU = 0.70                 # aradaki her karenin ayrıntılı yerinin en az bu kadarı bir uçtan taşınabilmeli
SURE = float(os.environ.get("MERT_DOKU_SN", "0"))       # 0: videonun saniyesi başına SURE_KAT
SURE_KAT = 14
AGIZ_GOZ = 5, 9             # ağız ya da göz çizilen kareden bu kadar ton ayrılan yerde dokusu azalmaya başlar, biter
YUZ_EN = 75, 110            # yüz eni, video pikseli: ağız ve göz kuralı birincide başlar, ikincide bütünüyle geçerli
ISIK = 0.006                # ışık farkının kenara saygısı; küçüldükçe çizimin iri ayrıntısı da videoya uyar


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
    videodakinden kaç ton ayrıldığı; soluk yüzde aynı değişim daha az ton tutar."""
    import cv2
    for i, w, g in zincir:
        g = g.astype(np.float32)
        for x, y, rx, ry, pay in yuzler[i]:
            s, bosluk = max(1, rx / 8), 1.5 * rx
            kesit = tuple(slice(max(0, int(m - r - bosluk)), max(0, int(m + r + bosluk) + 1)) for m, r in ((y, ry), (x, rx)))
            p, q = (k.astype(np.float32) for k in (kareler[i][kesit], _tasi(kareler[a], w[kesit]) if g[kesit].size else g[kesit]))
            if min(p.shape[:2]) < 3:
                continue
            p, q = (cv2.GaussianBlur(k, (0, 0), s) - cv2.GaussianBlur(k, (0, 0), 5 * s) for k in (p, q))
            yy, xx = np.ogrid[:p.shape[0], :p.shape[1]]
            uzak = np.hypot((xx + kesit[1].start - x) / rx, (yy + kesit[0].start - y) / ry)
            fark = np.abs(p - q).max(2) * np.clip(25 / (p[uzak < 1].std() + 1e-3), 1, 3) if (uzak < 1).any() else np.zeros(p.shape[:2], np.float32)
            fark = cv2.dilate(fark, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * round(2 * s) + 1,) * 2))
            fark = np.clip((cv2.GaussianBlur(fark, (0, 0), s) * pay - AGIZ_GOZ[0]) / (AGIZ_GOZ[1] - AGIZ_GOZ[0]), 0, 1)
            g[kesit] *= 1 - fark * np.clip((1.3 - uzak) / 0.3, 0, 1)
        yield i, w, g


def _yumusak(f, s: float = 1.5):
    import cv2
    return cv2.GaussianBlur(f, (0, 0), s)


def sahne_plani(gri, geri, ileri, ortu: float = ORTU) -> list[int]:
    """Çizilecek kareler: aradaki her karenin ayrıntılı yeri iki uçtan en az biriyle örtülür. geri[i]: i'den i-1'e, ileri[i]: i'den i+1'e akış.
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
    secilen = [0]
    while secilen[-1] < son:
        a = secilen[-1]
        c = son if son - a < sum(ARALIK) else a + ARALIK[1]
        sag = {i: guven for i, _, guven in _zincir(kucuk, geri, a, c, False)}
        while c > a + ARALIK[0]:
            if min(float((np.maximum(sag[i], guven) * ayrinti[i]).sum() / ayrinti[i].sum())
                   for i, _, guven in _zincir(kucuk, ileri, c, a + 1, False)) >= ortu:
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


def planla(video: str, klasor: str, kesmeler=()) -> int:
    """Çizilecek kareleri (g_*.png), taşıma haritalarını (t_*.npz) ve plan.json'u yazar; çizilecek kare sayısını döndürür."""
    import cv2
    Path(klasor).mkdir(parents=True, exist_ok=True)
    cv2.setNumThreads(1)                                      # işler zaten çekirdek sayısı kadar parçada koşar
    okuyan, sahneler, bas = cv2.VideoCapture(video), [], 0
    fps = okuyan.get(cv2.CAP_PROP_FPS) or 24
    en, boy = (int(okuyan.get(x)) for x in (cv2.CAP_PROP_FRAME_WIDTH, cv2.CAP_PROP_FRAME_HEIGHT))
    cizim = [round(x * KISA / min(en, boy) / 16) * 16 for x in (en, boy)]
    yuz_bul = _yuz_bulucu()
    sinirlar, bitti = [*sorted({k for k in kesmeler if k > 0}), 1 << 60], False
    with ThreadPoolExecutor(min(8, os.cpu_count() or 1)) as havuz:       # pod 96 çekirdek gösterir, payı 7,65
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
            secilen = sahne_plani(gri, geri, ileri)
            yuzler = [*havuz.map(lambda k: [yer for b in yuz_bul(k, 0.3) for yer in _yuz_yerleri(b)], kareler)]     # bulanık yüz de sayılır
            isler = [(a, c, geri) for a, c in pairwise(secilen)] + [(c, a, ileri) for a, c in pairwise(secilen)]

            def tasima(x):
                a, c, akis = x
                zincir = _agiz_goz(kareler, yuzler, a, _zincir(gri, akis, a, c))           # noqa: B023
                _yaz(os.path.join(klasor, f"t_{bas + a}_{bas + c}.npz"), ((bas + i, w, g) for i, w, g in zincir), bas + a)     # noqa: B023
            list(havuz.map(tasima, isler))
            for i in secilen:
                cv2.imwrite(os.path.join(klasor, f"g_{bas + i}.png"), cv2.resize(kareler[i], cizim, interpolation=cv2.INTER_LANCZOS4))
            sahneler.append([bas + i for i in secilen])
            bas += len(kareler)
    okuyan.release()
    Path(klasor, "plan.json").write_text(json.dumps({"sahneler": sahneler, "boy": cizim, "sn": bas / fps}), encoding="utf-8")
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


def _izgara(x):
    import torch
    y, e = (torch.arange(n, device=x.device, dtype=x.dtype) for n in x.shape[2:])
    return torch.stack(torch.meshgrid(e, y, indexing="xy"), -1)[None]


def _parlaklik(x):
    return (x * x.new_tensor([0.299, 0.587, 0.114]).view(1, 3, 1, 1)).sum(1, keepdim=True)


def _kayma(e, t, o: float):
    """t'yi e'nin üstüne oturtan yumuşak kayma, en çok 3 piksel (çizim girdisinden 1-2 piksel kayabiliyor). İki kademeli Lucas-Kanade."""
    import torch
    import torch.nn.functional as F
    h, w = e.shape[2:]
    f = None
    for bol in (4 * o, 2 * o):
        b = round(h / bol), round(w / bol)
        ke, kt = (_boyla(x, b) for x in (e, t))
        ke, kt = (y - _bul(y, 6) for y in (ke, kt))
        iz, sinir = _izgara(ke), 3 * o / bol
        f = ke.new_zeros(1, 2, *b) if f is None else 2 * _boyla(f, b)
        for _ in range(3):
            d = _al(kt, iz + f.permute(0, 2, 3, 1))
            p = F.pad(d, (1, 1, 1, 1), mode="replicate")
            gx, gy, fark = (p[:, :, 1:-1, 2:] - p[:, :, 1:-1, :-2]) / 2, (p[:, :, 2:, 1:-1] - p[:, :, :-2, 1:-1]) / 2, ke - d
            xx, yy, xy, xf, yf = _bul(torch.cat([gx * gx, gy * gy, gx * gy, gx * fark, gy * fark], 1), 3).unbind(1)
            xx, yy = xx + 2e-5, yy + 2e-5
            det = xx * yy - xy * xy
            f = f + torch.stack([(yy * xf - xy * yf) / det, (xx * yf - xy * xf) / det], 1).clamp(-1, 1)
            f = _bul(f, 2)
            f = f * (sinir / f.norm(dim=1, keepdim=True).clamp(min=1e-6)).clamp(max=1)
    return _boyla(f, (h, w)) * w / f.shape[3]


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


def uydur(cizim, w, guven, e, o: float):
    """(e'nin üstüne oturmuş, ışığı e'nin olan çizim; güven). w: e'nin her pikselinin çizimdeki yeri, o: kısa kenar / 720."""
    import torch.nn.functional as F
    t = _al(cizim, w)
    f = _kayma(_parlaklik(e), _parlaklik(t), o).permute(0, 2, 3, 1)
    w = _al(w.permute(0, 3, 1, 2), _izgara(e) + f).permute(0, 2, 3, 1)
    t = _isigi_uydur(_al(cizim, w), e, o)
    b = round(e.shape[2] / (2 * o)), round(e.shape[3] / (2 * o))
    fark = (_bul(_boyla(t, b), 1) - _bul(_boyla(e, b), 1)).abs().amax(1, keepdim=True) * 255
    fark = F.max_pool2d(fark, 3, 1, 1)                        # başka bir şey çizildiyse o yer videodaki gibi kalır
    return t, guven * _boyla(((34 - fark) / 16).clamp(0, 1), e.shape[2:])


def karistir(e, uclar, o: float):
    """uclar: [(uydurulmuş çizim, güven, pay)], payların toplamı 1. İki dokunun ortalaması ince ayrıntıyı söndürür, kaybı geri verilir."""
    import torch
    toplam = sum(g * p for _, g, p in uclar) + 1e-4
    ortu = torch.stack([g * min(1, 2 * p) for _, g, p in uclar]).amax(0).maximum(toplam).clamp(max=1)
    d = sum(t * g * p for t, g, p in uclar) / toplam
    if len(uclar) == 2 and min(p for *_, p in uclar) > 0:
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
        g = torch.from_numpy(z["guven"][i]).to(cihaz).float()[None, None] / 255
        f = _boyla(f, boy) * olcek
        return _izgara(f) + f.permute(0, 2, 3, 1), _boyla(g, boy)


# --- 2: çizer (kare ortamı) ---
def _tensor(resim, cihaz):
    """RGB uint8 (h, w, 3) -> (1, 3, h, w) 0..1"""
    import torch
    return torch.from_numpy(np.array(resim)).to(cihaz).permute(2, 0, 1)[None].float() / 255


def ciz(klasor: str, cihaz: str = "cuda", sure: float = SURE, boru=None) -> tuple[int, int]:
    """(çizilen kare, süreye sığmayan sahne). Süre modelin yüklenmesinden sonra sayılır; yarım sahne bırakılmaz. boru: yüklü model."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import torch
    from PIL import Image

    import otonom_kareler as k
    from hizli_ciz import metin_kodu
    plan = json.loads(Path(klasor, "plan.json").read_text(encoding="utf-8"))
    (en, boy), sure = plan["boy"], sure or SURE_KAT * plan["sn"]
    if not plan["sahneler"]:
        return 0, 0
    kod, harita = metin_kodu(k, cihaz, METIN), _Tasima(klasor)
    boru, bas, cizilen, atlanan = boru or k.cizici_yukle(cihaz), time.time(), 0, 0
    for sahne in sorted(plan["sahneler"], key=len):           # süre yetmezse az çizimle düzelen sahneler bitmiş olsun
        if cizilen and (time.time() - bas) * (1 + len(sahne) / cizilen) > sure:
            atlanan += 1
            continue
        onceki = None
        for i in sahne:
            with Image.open(os.path.join(klasor, f"g_{i}.png")) as g:
                g = girdi = g.convert("RGB")
            if onceki is not None:
                with torch.inference_mode():
                    e = _tensor(g, cihaz)
                    o = min(en, boy) / 720
                    t, guven = uydur(onceki[1], *harita.al(onceki[0], i, i, (boy, en), cihaz), e, o)
                    t = _bul(t, 1.3 * o)                      # videonun kendi yumuşaklığında: keskin verilince yüz her çizimde biraz daha kırışıyordu
                    girdi = Image.fromarray((karistir(e, [(t, guven, 1.0)], 1.0)[0].permute(1, 2, 0) * 255).round().byte().cpu().numpy())
            o = k.rengi_koru(k.ciz(boru, kod, en, boy, 7, cihaz, [girdi]), g)
            o.save(os.path.join(klasor, f"o_{i}.png"))
            onceki, cizilen = (i, _tensor(o, cihaz)), cizilen + 1
    print(f"[zaman] doku çizimi: {cizilen} kare {time.time() - bas:.1f} sn" + (f", {atlanan} sahne süreye sığmadı" if atlanan else ""), flush=True)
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
        for sahne in plan["sahneler"]:
            if len(sahne) < 2 or not all(Path(klasor, f"o_{i}.png").is_file() for i in sahne):
                continue
            tutan = set()
            for i in sahne:
                g, o = (cv2.imread(os.path.join(klasor, f"{x}_{i}.png")) for x in "go")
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

    def _cizim(self, i: int, cihaz):
        """Çizim hedef boyda. Büyütme ağı kenarı keskin tutar ama gözeneği siler, düz büyütme tersini yapar: ayrıntılı yerde ikisinin ortası.
        Gök gibi düz yerde ağınki kalır, çizimin film kumu videoya geçmez."""
        import cv2
        import torch.nn.functional as F
        if i not in self.hazir:
            if len(self.hazir) > 2:
                self.hazir.pop(min(self.hazir))
            g, o = (cv2.imread(os.path.join(self.klasor, f"{x}_{i}.png")).astype(np.float32) for x in "go")
            for x, y, w, h in self.kapali[i]:
                m = np.zeros((*g.shape[:2], 1), np.float32)
                cv2.ellipse(m, (x + w // 2, y + h // 2), (w, h), 0, 0, 360, 1, -1)
                m = cv2.GaussianBlur(m, (0, 0), max(1, w / 6))[..., None]
                o = o * (1 - m) + g * m
            t = _tensor(o.round().astype(np.uint8)[..., ::-1], cihaz)
            y = self.buyut(t).float()
            p, o = _parlaklik(y), min(y.shape[2:]) / 1080
            ayrinti = _bul((p - _bul(p, 2 * o)).abs(), 4 * o) * 255
            kum = F.interpolate(t, size=y.shape[2:], mode="bicubic", align_corners=False) - y
            self.hazir[i] = (y + kum * ((ayrinti - 0.6) / 1.8).clamp(0, 1) / 2).clamp(0, 1)
        return self.hazir[i].to(cihaz)

    def yerine_koy(self, y, ilk: int):
        """y: büyütülmüş kareler (B, 3, H, W; RGB 0..1), ilkinin numarası ilk."""
        with self.kilit:
            for b in range(len(y)):
                if ilk + b in self.uclar:
                    y[b:b + 1] = self._isle(y[b:b + 1].float(), ilk + b).to(y.dtype)
        return y

    def _isle(self, e, kare: int):
        boy, araliklar = e.shape[2:], self.uclar[kare]
        o, uclar = min(boy) / 720, []
        for a, c, pay in araliklar[-1]:
            w, guven = self.harita.al(a, c, kare, boy, e.device)
            if len(araliklar) > 1:                            # iki aralığın ortasındaki çizim: iki komşusundan birine taşınan yer kalır
                guven = guven.maximum(self.harita.al(a, araliklar[0][-1][1], kare, boy, e.device)[1])
            uclar.append((*uydur(self._cizim(a, e.device), w, guven, e, o), pay))
        return karistir(e, uclar, o)


def hepsini_ciz(klasor: str, hizli: str, cihaz: str = "cuda") -> str:
    """Hızlı yerleri (hizli_ciz planı) ve dokuyu modeli bir kez yükleyip çizer; biri düşerse öteki yine çizilir. Üretimin okuduğu satırları
    döndürür, düşen işin satırı yoktur."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import otonom_kareler as k
    from hizli_ciz import metin_kodu
    import hizli_ciz
    isler = [x for x in (("HIZLI_CIZIM", hizli_ciz.METIN, hizli_ciz.ciz, hizli), ("DOKU_CIZIM", METIN, ciz, klasor)) if x[3]]
    for _, metin, _, _ in isler:                              # metin modeli çizen modelden önce yüklenip kalkar
        metin_kodu(k, cihaz, metin)
    boru, satirlar = k.cizici_yukle(cihaz), []
    for ad, _, isle, yer in isler:
        try:
            satirlar.append("{}={},{}".format(ad, *isle(yer, cihaz, boru=boru)))
        except Exception as e:
            print(f"[!] {ad} çizilemedi ({type(e).__name__}: {e})", flush=True)
    return "\n".join(satirlar)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("adim", choices=["planla", "ciz"])
    p.add_argument("--klasor", default="")
    p.add_argument("--video")
    p.add_argument("--kesmeler", default="")
    p.add_argument("--hizli", default="", help="ciz: hizli_ciz.py planının klasörü")
    a = p.parse_args()
    if a.adim == "planla":
        print(f"DOKU_KARE={planla(a.video, a.klasor, [int(k) for k in a.kesmeler.split(',') if k.strip()])}", flush=True)
    else:
        print(hepsini_ciz(a.klasor, a.hizli), flush=True)
