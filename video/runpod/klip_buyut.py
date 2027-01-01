#!/usr/bin/env python3
"""Klibi kare kare değil bütün hâlinde büyütür: Kandinsky 6.0 VSR 2.0 (MIT), klibi çizen modelin kendi büyütücüsü.

Doku için ayrı ayrı çizilen kareler (doku_tazele.py) birbirini tutmuyordu: aynı adamın saçı ve yüzü saniyede birkaç kez değişti (31 Aralık 2026,
b5t229ac, Mert: "yüzler her an değişiyor, hayal gibi"). Bu model 5 saniyenin bütün karelerini birlikte görür. Aynı koşu klibinde (25 kare, işlemcide):
yüzün ilk kareye benzerliği ayrı çizimlerle 0,54-0,74, bununla 0,69-0,88; kenar keskinliği 24'e karşı 38; saç her karede aynı. El bir daha, daha az serbest çizilir (EL_GURULTU): model onu tüylü yapıyordu.

  indir                                                 ağırlıklar (17,5 GB, bir kez; yer yoksa inmez)
  net --video x.mp4 --out y.mkv [--yerler y.json] [--kesmeler 120,240]    ellerin yeri yazılır, hızlı yerin bulanıklığı (hareket_netlik) önce
                                                        gider; büyütme python'unda çalışır
  ciz --video y.mkv --out z.mkv --boy 1080x1920 [--yerler y.json] [--kesmeler 120,240]     kare sayısı ve hızı değişmez, çıktı kayıpsız RGB
  ciz --basla is.json --out z.mkv ...                   modeli yükler, videonun adını is.json gelince oradan alır (Erken)
Üretim sec()'i çağırır: ikisini koşar, çıkanı kaynağıyla kıyaslar, olmadıysa nedenini yazıp eski yola bırakır. Çizim Kandinsky'nin kendi
ortamında çalışır (otonom_kandinsky.DIZIN; orada cv2 yok). H100'de 5 saniyelik klip ~53 sn, açılış ~35 sn, tepe ~33 GB (modelin kendi ölçümü).
MERT_KLIP_BUYUT=0 kapatır.
"""
from __future__ import annotations

import argparse
import contextlib
import glob
import hashlib
import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import otonom_kandinsky as kandinsky  # noqa: E402

MODEL, SURUM = "kandinskylab/Kandinsky-6.0-VSR-2.0-distilled2steps-Diffusers", "8e0e442f31ddb946d5249da15f4d4ab1eff3bbb4"
ORTAM = {"HF_HOME": "/workspace/hf", "TORCHINDUCTOR_CACHE_DIR": "/workspace/cache/inductor_kandinsky", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"}
KARE_MODEL = "black-forest-labs/FLUX.2-klein-4B"         # en hızlı yerleri çizen (otonom_kareler.MODEL)
CIZEN_ORTAM = {**{k: ORTAM[k] for k in ("HF_HOME", "PYTORCH_CUDA_ALLOC_CONF")}, "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1"}
CIZIM_ORTAMI = {**ORTAM, "HF_HUB_OFFLINE": "1"}
YER_GB = 24                     # ağırlıklar 17,5 GB; ağ diskinde pay kalsın
ADIM, GURULTU, TOHUM = 2, .7, 1137          # model tam iki adım için damıtıldı; gürültü payı eğitimdeki
KAT, KARO, IZGARA = 2, 256, 16
# 1 + 4n kare. Her yeni uzunluk ağı yeniden derletir (~10 sn): sahne saniyelik basamağa tamamlanır
BOYLAR = (25, 49, 73, 97, 121)
ORTAK = 24                      # uzun sahnede iki pencerenin birlikte çizdiği kare; görüntü orada birinden ötekine geçer
BOS_BELLEK_GB = 40              # tepe ~33 GB; önceki adımın modeli karttan çıkmadan açılmaz
AGIRLIK_GB = 18                 # ağırlıklar karttayken geri kalanı aranır
ERKEN_BEKLE = 2700              # erken açılan program iş gelmezse en çok bu kadar bekler (sn): önünde en çok 900 + 900 + 600 sn'lik üç adım var
ISIK_KARE, RENK_KARE = 32, 8    # çıktıda bu boydaki karelerin ortalama ışığı ve rengi kaynağınkidir
# Kolun kılı görünen karede modelin eğitim payı (0,7) elin üstünü tüyle kapladı; 0,4'te el gözenekli ve temiz, ama yüz boyanmış gibi oluyor ve klip
# boyunca değişiyor. Bu yüzden el 0,4 ile bir daha çizilip yerine oturtulur. Tek çizimde yere göre pay denendi: elde nokta deseni yaptı. Eli ten
# renginden bulmak da denendi: sarı mont ve tuğla duvar da ten sayıldı.
EL_GURULTU, HUCRE = .4, 8       # HUCRE: maskenin gözü (girdi pikseli)
ARALIK, EL_TUT, EL_BOSLUK = 4, 6, 24        # el ve yüz kaç karede bir aranır; bulgu kaç kare taşar; bulucu eli en çok kaç kare kaçırınca arası doldurulur
EL_SURE = 16                    # bu kadar kare aynı yerde ağır ağır duran el ayrı çizilir: savrulan el zaten bulanıktır, maske de onunla ceketin üstünde gezerdi
KESKIN = 720                    # kısa kenarı bu kadar olan klip (Cosmos3) bu modelle büyütülmez (_keskin)
EL_ESIK, EL_EN, YUZ_ESIK = .5, .09, .86     # eklemlerin oturduğuna güven; avucun karenin kısa kenarına oranı: daha küçük elde tüy
#                                             görünmez, bulucu da ayakkabıyı el sanır; yüz bulucu köpeği tutan ele 0,84 verdi, gerçek yüze 0,87 ve üstü

def _isaret() -> str:
    return os.path.join(ORTAM["HF_HOME"], ".klip_buyut_hazir")


def acik() -> bool:
    return os.environ.get("MERT_KLIP_BUYUT", "1") != "0"


def hazir(hedef: str = "1080p") -> bool:
    """Açık mı, ağırlıklar indi mi, Kandinsky'nin ortamı ve kartı var mı? 4K eski yolda kalır: ona dört kat büyüten ayrı ağ gerekir, denenmedi."""
    try:
        with open(_isaret(), encoding="utf-8") as f:
            indi = f.read().strip() == SURUM
    except OSError:
        return False
    return acik() and hedef != "4k" and indi and os.path.exists(kandinsky.python()) and kandinsky.kart_yeter()


def indir() -> str:
    """Ağırlıkları bir kez indirir. Döner: "" ya da neden inmediği."""
    if not acik():
        return "kapalı"
    try:
        with open(_isaret(), encoding="utf-8") as f:
            if f.read().strip() == SURUM:
                return ""
    except OSError:
        pass
    os.makedirs(ORTAM["HF_HOME"], exist_ok=True)
    bos = shutil.disk_usage(ORTAM["HF_HOME"]).free / 1e9
    yarim = glob.glob(os.path.join(ORTAM["HF_HOME"], "hub", "models--" + MODEL.replace("/", "--"), "blobs", "*"))
    if bos < YER_GB - sum(map(os.path.getsize, yarim)) / 1e9:
        return f"diskte yer yok: {bos:.0f} GB boş, {YER_GB} GB gerekli"
    from huggingface_hub import snapshot_download

    bas, yer = time.time(), Path(snapshot_download(MODEL, revision=SURUM, ignore_patterns=["assets/*", "*.md"]))
    boy = 0
    for dosya in yer.rglob("*"):                # büyük dosyanın önbellekteki adı kendi sha256 özetidir: tutmayan silinir, sonraki iş yeniden indirir
        asil = dosya.resolve()
        if dosya.is_file() and re.fullmatch(r"[0-9a-f]{64}", asil.name):
            boy += asil.stat().st_size
            with open(asil, "rb") as f:
                ozet = hashlib.file_digest(f, "sha256").hexdigest()
            if ozet != asil.name:
                asil.unlink()
                dosya.unlink(missing_ok=True)
                return f"inen {dosya.name} bozuk, silindi"
    print(f"[klip_buyut] {boy / 1e9:.1f} GB {time.time() - bas:.0f} saniyede indi, önce diskte {bos:.0f} GB boştu", flush=True)
    with open(_isaret(), "w", encoding="utf-8") as f:
        f.write(SURUM)
    return ""


def indirmeyi_baslat() -> subprocess.Popen | None:
    """Klipler çizilirken ağırlıklar arkada iner; bu videoya yetişmezse sonraki kullanır."""
    if not acik() or not os.path.exists(kandinsky.python()):
        return None
    try:
        with open(_isaret(), encoding="utf-8") as f:
            if f.read().strip() == SURUM:
                return None
    except OSError:
        pass
    try:
        return subprocess.Popen([kandinsky.python(), os.path.abspath(__file__), "indir"], env={**os.environ, **ORTAM, "HF_HUB_OFFLINE": "0", "HF_HUB_DISABLE_XET": "1"},
                                stdin=subprocess.DEVNULL, start_new_session=True)
    except OSError as exc:
        print(f"[klip_buyut] indirme başlamadı: {exc}", flush=True)
        return None


def pencereler(n: int, en_cok: int = BOYLAR[-1], ortak: int = ORTAK) -> list[tuple[int, int]]:
    """Sahnenin birlikte çizilecek parçaları; art arda gelenler en az `ortak` kare paylaşır."""
    if n <= en_cok:
        return [(0, n)]
    adet = math.ceil((n - ortak) / (en_cok - ortak))
    baslar = [round(i * (n - en_cok) / (adet - 1)) for i in range(adet)]
    return [(b, b + en_cok) for b in baslar]


def tamamla(n: int) -> np.ndarray:
    """n kareyi modelin aldığı uzunluğa getiren kare numaraları: sona aynı kareler geriye doğru eklenir (donmuş kare yok), çizilince atılır."""
    dolu = next((b for b in BOYLAR if b >= n), BOYLAR[-1])
    return np.pad(np.arange(n), (0, dolu - n), mode="reflect" if n > 1 else "edge")


def olcu(tw: int, th: int) -> tuple[int, int, int, int, int, int]:
    """(iç en, iç boy, en, boy, sol, üst): kare iç boya getirilir, kenarı yansıtılarak modelin ızgarasına tamamlanır, iki kat çizimin tam ortası kesilir."""
    ic_w, ic_h = tw // KAT, th // KAT
    w, h = (max(KARO, math.ceil(x / IZGARA) * IZGARA) for x in (ic_w, ic_h))
    return ic_w, ic_h, w, h, (w - ic_w) // 2, (h - ic_h) // 2


def hazirla(kareler, tw: int, th: int):
    """(T, H, W, 3) uint8 BGR -> (1, T, 3, h, w) [0, 1] RGB; modelin kendi ön büyütmesi gibi ikili doğrusal."""
    import torch
    import torch.nn.functional as F

    ic_w, ic_h, w, h, sol, ust = olcu(tw, th)
    x = torch.from_numpy(np.ascontiguousarray(kareler)).permute(0, 3, 1, 2).flip(1).float() / 255
    x = F.interpolate(x, size=(ic_h, ic_w), mode="bilinear", align_corners=False, antialias=x.shape[-1] > ic_w)
    return F.pad(x, (sol, w - ic_w - sol, ust, h - ic_h - ust), mode="reflect")[None]


def rengi_koru(y, kaynak):
    """y (T, 3, H, W) çizim, kaynak (T, 3, h, w): geniş alanların ışığı, küçük yerlerin de rengi kaynaktaki gibi kalır. Yalnız geniş alan
    tutulunca model kahverengi gözü gri yeşile çeviriyordu (b5t229ac'nin babası); çizdiği ayrıntı ışıkta olduğu için ona dokunulmaz."""
    import torch
    import torch.nn.functional as F

    def fark(kare: int):
        boy = [max(1, round(s / kare)) for s in y.shape[-2:]]
        return F.interpolate(F.interpolate(kaynak, size=boy, mode="area") - F.interpolate(y, size=boy, mode="area"), size=y.shape[-2:], mode="bicubic", align_corners=False)

    def isik(x):
        return (x * torch.tensor([.2126, .7152, .0722], device=x.device).view(1, 3, 1, 1)).sum(1, keepdim=True)
    ince = fark(RENK_KARE)
    return (y + isik(fark(ISIK_KARE)) + ince - isik(ince)).clamp(0, 1)


def hizliyi_koru(y, kaynak, maske):
    """Model en hızlı yeri net girse de yumuşatıyor: kareden kareye sekiz pikselden çok giden yüzün gözü siliniyor, kulağı bozuluyor. Kare çizen
    modelin yeniden çizdiği yer (maske: (T, 1, _, _) [0, 1]) bu yüzden çizimden değil kaynaktan alınır. Yarım pay iki görüntüyü üst üste
    bindirir: maskenin yarısından çoğu bütün sayılır."""
    import torch
    import torch.nn.functional as F

    ust, pay = (F.interpolate(x, size=y.shape[-2:], mode=tur, align_corners=False) for x, tur in ((kaynak, "bicubic"), ((2 * maske).clamp(0, 1), "bilinear")))
    return torch.lerp(y, ust, pay).clamp(0, 1)


def yerleri_yaz(video: str, cikti: str) -> int:
    """Her ARALIK karede ellerin ve yüzlerin yerini yazar: {"el": {"kare": [[elin ortası x, y, kolun yönündeki uç x, y, yarıçap]]}, "yuz": {"kare":
    [[x0, y0, x1, y1]]}}, piksel. Bulucular cv2 ister, o yalnız büyütme python'unda var. Döner: bulunan el sayısı."""
    import otonom_el
    from doku_tazele import _yuz_bulucu
    yuz_bul, (kareler, _), yer = _yuz_bulucu(), oku(video), {"boy": [], "el": {}, "yuz": {}}
    for k in range(0, len(kareler), ARALIK):
        kare = np.ascontiguousarray(kareler[k])
        h, w = kare.shape[:2]
        yer["boy"], en = [w, h], EL_EN * min(h, w)
        yer["yuz"][k] = yuzler = [[float(v) for v in (x, y, x + g, y + b)] for x, y, g, b in (q[:4] for q in yuz_bul(kare, YUZ_ESIK))]
        yer["el"][k] = eller = []
        boy = min(h, w)
        for ust, sol in ((u, s) for u in _adimlar(h, boy) for s in _adimlar(w, boy)):      # avuç bulucu kare biçimli görüntüye bakar
            parca = kare[ust:ust + boy, sol:sol + boy, ::-1]
            for puan, (x0, y0, x1, y1), nokta in otonom_el.avuclar(parca):
                x, y, kenar = (x0 + x1) / 2 + sol, (y0 + y1) / 2 + ust, max(x1 - x0, y1 - y0)
                if puan < .3 or kenar < en or any(a < x < c and b < y < d for a, b, c, d in yuzler) or otonom_el.eklem_guveni(parca, nokta) < EL_ESIK:
                    continue
                kol = nokta[0] - nokta[2]                               # orta parmağın kökünden bileğe
                eller.append([float(v) for v in (x, y, x + 1.6 * kol[0], y + 1.6 * kol[1], kenar)])
    Path(cikti).write_text(json.dumps(yer), encoding="utf-8")
    return sum(map(len, yer["el"].values()))


def _adimlar(uzunluk: int, boy: int) -> list[int]:
    """Yarı yarıya örtüşen parçaların başları."""
    return sorted({int(x) for x in np.linspace(0, uzunluk - boy, math.ceil(2 * (uzunluk - boy) / boy) + 1)})


def _izler(eller: dict[int, list], sahne) -> dict[int, list]:
    """Bulguları el el birbirine bağlar: savrulan el ve bir görünüp kaybolan bulgu elenir, bulucunun kaçırdığı karelerin arası doldurulur (el klip
    içinde iki çizim arasında gidip gelmesin)."""
    izler: list[list[tuple[int, list]]] = []
    for k in sorted(eller):
        tek = []
        for el in eller[k]:                                 # aynı el iki parçada birden bulunabilir
            if all(math.dist(el[:2], o[:2]) > .6 * o[4] for o in tek):
                tek.append(el)
        for el in tek:
            uyan = [(math.dist(el[:2], iz[-1][1][:2]), i) for i, iz in enumerate(izler)
                    if 0 < k - iz[-1][0] <= EL_BOSLUK and sahne(k) == sahne(iz[-1][0]) and .6 < el[4] / iz[-1][1][4] < 1.7
                    and math.dist(el[:2], iz[-1][1][:2]) < el[4] * min(1.5, .4 + .15 * (k - iz[-1][0]) / ARALIK)]
            izler[min(uyan)[1]].append((k, el)) if uyan else izler.append([(k, el)])
    cikan: dict[int, list] = {k: [] for k in eller}
    for iz in izler:
        sure = iz[-1][0] - iz[0][0]
        if sure < EL_SURE or len(iz) < .6 * (sure / ARALIK + 1):        # koşanın eli her adımda aynı yere döner, ama karelerin yarısında oradadır
            continue
        for (a, p), (b, q) in zip(iz, iz[1:]):
            for k in range(a, b, ARALIK):
                cikan[k].append([x + (y - x) * (k - a) / (b - a) for x, y in zip(p, q)])
        cikan[iz[-1][0]].append(iz[-1][1])
    return cikan


def yerleri_oku(yol: str, n: int, tw: int, th: int, kesmeler=()) -> list[tuple[list, list]] | None:
    """Kare başına (eller, yüzler), modele giren karenin pikselinde. Bakılmayan kare kendinden önceki ve sonraki bulgunun ikisini de alır."""
    if not (yol and os.path.isfile(yol)):
        return None
    yer = json.loads(Path(yol).read_text(encoding="utf-8"))
    ic_w, ic_h, _, _, sol, ust = olcu(tw, th)
    kx, ky = ic_w / yer["boy"][0], ic_h / yer["boy"][1]

    def sahne(k: int) -> int:
        return sum(c <= k for c in kesmeler)
    kaydir = [{int(k): [[*(v * (ky if i % 2 else kx) + (ust if i % 2 else sol) for i, v in enumerate(q[:4])), *(r * kx for r in q[4:])] for q in kutular]
               for k, kutular in yer[ad].items()} for ad in ("el", "yuz")]
    kaydir[0] = _izler(kaydir[0], sahne)
    return [tuple([q for a in dict.fromkeys((k - k % ARALIK, k - k % ARALIK + (ARALIK if k % ARALIK else 0))) if sahne(a) == sahne(k) for q in m.get(a, [])]
                  for m in kaydir) for k in range(n)]


def el_maskesi(yerler: list[tuple[list, list]], h: int, w: int):
    """Kare başına (eller, yüzler) -> (T, 1, h, w) yumuşak maske: el ve bileğin çevresi; yüze değen elin yüzde kalan yeri dışarıdadır."""
    import torch
    import torch.nn.functional as F

    y, x = torch.meshgrid((torch.arange(h // HUCRE) + .5) * HUCRE, (torch.arange(w // HUCRE) + .5) * HUCRE, indexing="ij")
    el, yuz = torch.zeros(2, len(yerler), 1, *y.shape)
    for k, (eller, yuzler) in enumerate(yerler):
        for ax, ay, bx, by, r in eller:                             # elin ortasından bileğin ötesine uzanan şerit
            t = (((x - ax) * (bx - ax) + (y - ay) * (by - ay)) / max((bx - ax) ** 2 + (by - ay) ** 2, 1e-6)).clamp(0, 1)
            el[k, 0][(x - ax - t * (bx - ax)) ** 2 + (y - ay - t * (by - ay)) ** 2 <= r * r] = 1
        for x0, y0, x1, y1 in yuzler:
            yuz[k, 0][(x > x0) & (x < x1) & (y > y0) & (y < y1)] = 1

    def zamanda(m, kac: int):
        return F.max_pool3d(m[None, :, 0], (2 * kac + 1, 1, 1), 1, (kac, 0, 0))[0][:, None]
    m = F.pad((zamanda(el, EL_TUT) * (1 - zamanda(yuz, EL_TUT)))[None, :, 0], (1, 1, 1, 1, 3, 3), mode="replicate")
    return F.interpolate(F.avg_pool3d(m, (7, 3, 3), 1)[0][:, None], size=(h, w), mode="bilinear", align_corners=False)


def yukle(yer: str = MODEL, cihaz: str = "cuda"):
    import torch
    from diffusers import Kandinsky6SRPipeline

    pipe = Kandinsky6SRPipeline.from_pretrained(yer, torch_dtype=torch.bfloat16, **({"revision": SURUM, "local_files_only": True} if yer == MODEL else {})).to(cihaz)
    pipe.set_progress_bar_config(disable=True)
    if cihaz.startswith("cuda"):
        torch._inductor.config.max_autotune = True              # dikkat çekirdeği modelin seyrek maskesine sığacak boyu böyle buluyor
        torch._dynamo.config.automatic_dynamic_shapes = False   # her uzunluk kendi boyuyla derlenir
        torch._dynamo.config.cache_size_limit = 64
        pipe.transformer.set_attention_backend("flex")
        pipe.transformer.compile_repeated_blocks(fullgraph=True)
    return pipe


def _el_kutusu(m) -> tuple[int, int, int, int] | None:
    """Maskenin dolu yerini saran, modelin ızgarasına oturan kutu (üst, alt, sol, sağ); el yoksa None."""
    if not bool((m > 0).any()):
        return None
    kutu = []
    for boyut, dolu in zip(m.shape[-2:], ((m > 0).any(3).any(0).any(0), (m > 0).any(2).any(0).any(0))):
        yer = dolu.nonzero()
        ilk, son = int(yer[0]) // IZGARA * IZGARA, math.ceil((int(yer[-1]) + 1) / IZGARA) * IZGARA
        ilk = max(0, min(ilk, boyut - KARO))
        kutu += [ilk, min(boyut, max(son, ilk + KARO))]
    return tuple(kutu)


def buyut(pipe, kareler, tw: int, th: int, yerler=None, paylar: list | None = None, hizli=None):
    """Tek sahnenin karelerini (T, H, W, 3 BGR uint8) sırayla (T', th, tw, 3) parçalar hâlinde verir. yerler: yerleri_oku'nun sahneye düşeni;
    yoksa el ayrı çizilmez. paylar: ayrı çizilen her yerin karedeki payı buraya eklenir. hizli: (T, _, _) uint8, hızlı yer çizimlerinin maskesi."""
    import torch
    import torch.nn.functional as F

    _, _, _, _, sol, ust = olcu(tw, th)
    kuyruk = None                               # önceki pencerenin sonrakiyle paylaştığı son kareleri

    def ciz_(x, pay: float):
        return pipe(video=x, resolution_scale=KAT, num_inference_steps=ADIM, lq_noise_scale=pay, output_type="pt",
                    generator=torch.Generator(device=pipe.device).manual_seed(TOHUM)).frames[0].float()
    plan = pencereler(len(kareler))
    for no, (a, b) in enumerate(plan):
        sira = tamamla(b - a)
        x = hazirla(kareler[a:b][sira], tw, th)
        with torch.inference_mode():
            y = ciz_(x, GURULTU)
            if yerler is not None:
                maske = el_maskesi([yerler[a + int(k)] for k in sira], *x.shape[-2:])
                if kutu := _el_kutusu(maske):
                    u, al, so, sa = kutu
                    el, m = ciz_(x[..., u:al, so:sa], EL_GURULTU), maske[..., u:al, so:sa].to(y.device)
                    yer = y[..., u * KAT:al * KAT, so * KAT:sa * KAT]
                    for k in range(0, len(m), 8):
                        yer[k:k + 8].lerp_(el[k:k + 8], F.interpolate(m[k:k + 8], scale_factor=KAT, mode="bilinear", align_corners=False))
                    del el
                    if paylar is not None:
                        paylar.append((al - u) * (sa - so) / (x.shape[-1] * x.shape[-2]))
            y = y[:b - a]
            if not torch.isfinite(y).all():
                raise RuntimeError(f"model {a}-{b}. karelerde sayı olmayan değer verdi")
            y = y[:, :, ust * KAT:ust * KAT + th, sol * KAT:sol * KAT + tw]
            ic = x[0, :b - a, :, ust:ust + th // KAT, sol:sol + tw // KAT].to(y.device)
            y = torch.cat([rengi_koru(p, q) for p, q in zip(y.split(8), ic.split(8))])
            if hizli is not None and hizli[a:b].any():
                m = torch.from_numpy(np.ascontiguousarray(hizli[a:b])).to(y.device)[:, None].float() / 255
                y = torch.cat([hizliyi_koru(p, q, r) for p, q, r in zip(y.split(8), ic.split(8), m.split(8))])
            if kuyruk is not None:
                n = len(kuyruk)
                gecis = min(n, ORTAK)           # ortak yer uzunsa geçiş ortasındadır: iki çizimin karışımı yumuşaktır, kısa sürsün
                pay = ((torch.arange(1, n + 1, device=y.device) - (n - gecis) / 2) / (gecis + 1)).clamp(0, 1).view(-1, 1, 1, 1)
                y[:n] = kuyruk.to(y.device) * (1 - pay) + y[:n] * pay
            son = plan[no + 1][0] if no + 1 < len(plan) else b
            kuyruk = y[son - a:].cpu() if son < b else None
            yield (y[:son - a].flip(1) * 255).round().byte().permute(0, 2, 3, 1).contiguous().cpu().numpy()


def _bilgi(video: str) -> tuple[int, int, str, int]:
    """(en, boy, kare hızı, kare sayısı)."""
    v = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-count_packets", "-show_entries",
                                   "stream=width,height,r_frame_rate,nb_read_packets", "-of", "json", video], capture_output=True, text=True, check=True).stdout)["streams"][0]
    return v["width"], v["height"], v["r_frame_rate"], int(v["nb_read_packets"])


def _kisa_kenar(video: str) -> int:
    try:
        return min(_bilgi(video)[:2])
    except (OSError, ValueError, LookupError, subprocess.CalledProcessError):
        return 0                # okunamayan video olağan yoldan geçer, nedenini o yazar


def oku(video: str) -> tuple[np.ndarray, str]:
    """Bütün kareler (BGR) ve kare hızı. ffmpeg ile: Kandinsky'nin ortamında cv2 yok; verdiği pikseller cv2'ninkiyle bire bir aynı."""
    w, h, fps, _ = _bilgi(video)
    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-an", "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout
    if not ham:
        raise RuntimeError(f"video okunamadı: {video}")
    return np.frombuffer(ham, np.uint8).reshape(-1, h, w, 3), fps


def _bellegi_bekle(sure: float = 60, gb: float = BOS_BELLEK_GB) -> None:
    import torch

    bitis = time.time() + sure
    while torch.cuda.is_available() and (bos := torch.cuda.mem_get_info()[0] / 2**30) < gb:
        if time.time() > bitis:
            raise RuntimeError(f"kartta {bos:.0f} GB boş, {gb} GB gerekli")
        time.sleep(2)


def _ac(erken: bool = False):
    """Modeli karta alır; açılışın nereye gittiğini günlüğe yazar."""
    t = [time.time()]
    import torch  # noqa: F401
    from diffusers import Kandinsky6SRPipeline  # noqa: F401
    t.append(time.time())
    _bellegi_bekle()
    t.append(time.time())
    pipe = yukle()
    t.append(time.time())
    print("[zaman] klip büyütme açılışı{}: kitaplıklar {:.0f}, kartı bekleme {:.0f}, ağırlıklar {:.0f} sn".format(
        " (önceki adımlar sürerken)" if erken else "", *(b - a for a, b in zip(t, t[1:]))), flush=True)
    return pipe


def erken_ciz(basla: str, cikti: str, tw: int, th: int, kesmeler=(), yerler: str = "", ac=lambda: _ac(True), en_cok: float = ERKEN_BEKLE) -> int:
    """Modeli açar, sonra basla dosyasını bekler (Erken); içinde video yoksa çizmeden biter. Üreten program ölürse kartı boşuna tutmaz."""
    ust, bitis = os.getppid(), time.time() + en_cok
    pipe = ac()
    while not os.path.exists(basla):
        if time.time() > bitis or os.getppid() != ust:
            print("[klip_buyut] iş gelmedi", flush=True)
            return 0
        time.sleep(.2)
    is_ = json.loads(Path(basla).read_text(encoding="utf-8"))
    if not is_.get("video"):
        return 0
    signal.alarm(math.ceil(is_["sure"]))        # süre iş gelince başlar; dolunca program ölür
    _bellegi_bekle(gb=BOS_BELLEK_GB - AGIRLIK_GB)
    n = ciz(is_["video"], cikti, tw, th, kesmeler, pipe=pipe, yerler=yerler, hizli=is_.get("yama") or "")
    signal.alarm(0)
    return n


def ciz(video: str, cikti: str, tw: int, th: int, kesmeler=(), pipe=None, yerler: str = "", hizli: str = "") -> int:
    """Videonun bütün sahnelerini büyütür; döner: kare sayısı. yerler: yerleri_yaz'ın dosyası. hizli: videoya konan hızlı yer çizimlerinin klasörü."""
    bas = time.time()
    kareler, fps = oku(video)
    n = len(kareler)
    yer = yerleri_oku(yerler, n, tw, th, kesmeler)
    maske = np.load(yol) if hizli and os.path.isfile(yol := os.path.join(hizli, "maske.npy")) else None
    if maske is not None and len(maske) != n:
        raise RuntimeError(f"hızlı yerlerin maskesi {len(maske)} kare, video {n} kare")
    sinir = [0, *sorted({k for k in kesmeler if 0 < k < n}), n]
    if pipe is None:
        pipe = _ac()
    acilis, yazilan, paylar = time.time() - bas, 0, []
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{tw}x{th}", "-r", fps, "-i", "-",
                           "-c:v", "libx264rgb", "-preset", "ultrafast", "-qp", "0", "-pix_fmt", "bgr24", cikti], stdin=subprocess.PIPE)
    try:
        for a, b in zip(sinir, sinir[1:]):
            t, el = time.time(), len(paylar)
            for parca in buyut(pipe, kareler[a:b], tw, th, yer and yer[a:b], paylar, None if maske is None else maske[a:b]):
                ff.stdin.write(parca.data)
                yazilan += len(parca)
            print(f"[zaman] {a}-{b}. kareler {time.time() - t:.0f} sn, el {len(paylar) - el} yerde ayrı çizildi", flush=True)     # ilkinde derleme de var
            print(f"ILERLEME=1/2 60 fps: görüntü keskinleştiriliyor, %{100 * b // n}", flush=True)
    finally:
        ff.stdin.close()
        rc = ff.wait()
    if rc or yazilan != n:
        raise RuntimeError(f"kareler yazılamadı (ffmpeg {rc}, {yazilan}/{n} kare)")
    import torch
    bellek = f", kart belleği en çok {torch.cuda.max_memory_allocated() / 2**30:.0f} GB" if torch.cuda.is_available() else ""
    el = f", el {len(paylar)} yerde ayrı çizildi (karenin %{100 * sum(paylar) / len(paylar):.0f}'i)" if paylar else ""
    print(f"KLIP_BUYUT={len(sinir) - 1} klip, {n} kare, açılış {acilis:.0f} sn, çizim {time.time() - bas - acilis:.0f} sn{el}{bellek}", flush=True)
    return n


def _hizli_ciz(kaynak: str, klasor: str, kes: str, calistir, notlar: list, bulan: str, erken: bool = False) -> str:
    """En hızlı yerleri (dönen baş, sallanan el) kare çizen modele yeniden çizdirir (runpod/hizli_ciz.py): klibin bütününe bakan model bulanık yüzü
    bulanık bırakıyor. Döner: çizimlerin klasörü, netleştirme onları yerine koyar, büyütme de korur (hizliyi_koru); çizilen yoksa boş.
    erken: çizen model, plan işlemcide çıkarken karta yüklenir (doku_tazele --plan-dosyasi); düşerse çizim sonradan yeniden denenir."""
    import otonom_render as render

    cizen, yer = os.path.join(os.environ.get("MERT_GORSEL_ENV", "/workspace/envs/gorsel"), "bin/python"), os.path.join(klasor, "hizli")
    shutil.rmtree(yer, ignore_errors=True)
    if os.environ.get("MERT_HIZLI_CIZ", "1") == "0" or not os.path.exists(cizen):
        return ""
    betik, planlar, havuz, var = os.path.dirname(os.path.abspath(__file__)), Path(klasor, "hizli_plani.json"), ThreadPoolExecutor(1), False
    ciz = [cizen, os.path.join(betik, "doku_tazele.py"), "ciz", "--hizli", yer]
    planlar.unlink(missing_ok=True)                             # yarım kalan işin dosyası programı erken başlatmasın
    cizim = havuz.submit(calistir, [*ciz, "--plan-dosyasi", str(planlar)], 1800, CIZEN_ORTAM) if erken else None
    try:
        rc, yazi = calistir([bulan, os.path.join(betik, "hizli_ciz.py"), "planla", "--video", kaynak, "--klasor", yer, "--kesmeler", kes], 900, None)
        var = not rc and bool(re.search(r"_KARE=[1-9]", yazi))
    finally:                                                    # plan düşse de boş çıksa da program beklemede kalmaz, çizmeden kapanır
        planlar.with_suffix(".yarim").write_text(json.dumps(["hizli"] if var else []), encoding="utf-8")
        os.replace(planlar.with_suffix(".yarim"), planlar)
        havuz.shutdown(wait=False)
    if var:
        render.ilerleme_bildir("1/2 60 fps: hızlı hareketler yeniden çiziliyor")
        rc, yazi = cizim.result() if cizim else (1, "")
        if rc:
            rc, yazi = calistir(ciz, 900, CIZEN_ORTAM)
    elif not rc:
        return ""                                               # sahnelerde hızlı yer yok
    ozet = re.search(r"HIZLI_CIZIM=([1-9]\d*),(\d+)", yazi)
    if rc or not ozet:
        notlar.append(f"DİKKAT: en hızlı yerler yeniden çizilemedi: {yazi[-120:]}")
        return ""
    for levha in Path(yer).glob("hizli_*.png"):                 # tutmayan çizimler ilk karelerin yanında arşive gider (arsiv_gonder.kareleri_sakla)
        with contextlib.suppress(OSError):
            os.makedirs(os.path.join(klasor, "kareler"), exist_ok=True)
            shutil.copy(levha, os.path.join(klasor, "kareler"))
    if int(ozet[2]):
        notlar.append(f"en hızlı yerler: süreye sığmayan {ozet[2]} bölüm çizilmedi")
    return yer


def _hizli_notu(yer: str) -> str:
    """Çizimlerden kaçı videoya kondu; netleştirme yazar."""
    try:
        c = json.loads(Path(yer, "sonuc.json").read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        c = {"hata": f"sonucu okunamadı ({exc})"}
    return (f"DİKKAT: en hızlı yerlerin çizimi videoya konulamadı: {c['hata']}" if c.get("hata") else
            f"en hızlı yerler yeniden çizildi: {c['kare']} kare" + (f" (tutmayan {c['atilan']} çizim atıldı)" if c["atilan"] else ""))


class Erken:
    """Büyüten program, önündeki üç adım (hızlı yerlerin planı, çizimi, netleştirme) sürerken açılır ve işini bekler: açılışı ilk koşuda 123 sn
    sürdü, o adımlar 138 sn (31 Aralık 2026, bipddbg3). Çizdiği aynıdır. Yalnız H100'de (kandinsky.bol_yer): ağırlıkları o adımların modelleriyle
    aynı kartta durur. Açılan her program sonunda birak ya da ciz ile serbest kalmalı."""

    def __init__(self, klasor: str, komut: list[str], calistir):
        self._basla, self._son = Path(klasor, "klip_basla.json"), []
        self._basla.unlink(missing_ok=True)                     # yarım kalan işin dosyası programı erken başlatmasın
        self._is = threading.Thread(target=lambda: self._son.append(calistir([*komut, "--basla", str(self._basla)], 2 * ERKEN_BEKLE, CIZIM_ORTAMI)), daemon=True)
        self._is.start()

    def _yaz(self, is_: dict) -> None:
        gecici = self._basla.with_suffix(".yarim")
        gecici.write_text(json.dumps(is_), encoding="utf-8")
        os.replace(gecici, self._basla)

    def birak(self) -> None:
        """İş verilmediyse program çizmeden kapanır, kart boşalana kadar beklenir."""
        if not self._basla.exists():
            self._yaz({})
        self._is.join()

    def ciz(self, video: str, yama: str, sure: float) -> tuple[int, str] | None:
        """(kod, çıktı). Program iş gelmeden düştüyse None: o deneme sayılmaz."""
        if not self._is.is_alive():
            return None
        self._yaz({"video": video, "yama": yama, "sure": sure})
        self._is.join()
        rc, yazi = self._son[0] if self._son else (1, "program açılamadı")
        return rc, f"{yazi}\nsüre sınırı aşıldı ({sure:.0f} sn)" if rc == -signal.SIGALRM else yazi


def _keskin(kaynak: str, klasor: str, kesmeler, calistir, notlar: list, netlestiren: str) -> list[str]:
    """Cosmos3'ün 720x1280 klibi hd60'ın ESRGAN'ıyla büyür. Aynı klipte denendi (31 Aralık, bvjcs0b9): VSR 2.0 540x960'a küçültüp büyüttüğü için teni boyadı,
    keteni örgüye çevirdi, kolu kısalttı; yüz onarımı koyu gözü griye çevirdi. ESRGAN yüzü, kumaşı ve eli olduğu gibi bırakıp keskinleştiriyor, kareden
    kareye titremesi düz büyütmeninki kadar (4,14 ve 4,05 basamak). Doku çizimi (doku_tazele) de gerekmez. Yalnız en hızlı yerler yeniden çizilir."""
    import otonom_render as render
    hizli = ""
    try:
        if netlestiren:
            threading.Thread(target=render.on_oku, args=(KARE_MODEL, ORTAM["HF_HOME"]), daemon=True).start()
            hizli = _hizli_ciz(kaynak, klasor, ",".join(map(str, kesmeler)), calistir, notlar, netlestiren, kandinsky.bol_yer())
    except Exception as exc:
        notlar.append(f"DİKKAT: en hızlı yerler yeniden çizilemedi: {type(exc).__name__}: {exc}"[:200])
    return ["--no-yuz-net", *(["--hizli-yama", hizli] if hizli else [])]


def sec(kaynak: str, klasor: str, hedef: str, boy: tuple[int, int], kesmeler, calistir, notlar: list, netlestiren: str = "") -> list[str]:
    """hd60'a verilecek seçenek: ["--klip", yol], 720x1280 çizilmiş klipte _keskin'inki; hazır değilse ya da çıkan tutmuyorsa [] ve üretim eski yoldan çizer.
    netlestiren: hareket bulanıklığını gideren adımın python'u, yoksa o adım atlanır."""
    import buyutme_denetimi
    import otonom_render as render

    if _kisa_kenar(kaynak) >= KESKIN:
        return _keskin(kaynak, klasor, kesmeler, calistir, notlar, netlestiren)
    if not hazir(hedef):
        return []
    # Planlar ve netleştirme sürerken ağırlıklar belleğe alınır; önce kullanılan önce okunur
    threading.Thread(target=lambda: [render.on_oku(m, ORTAM["HF_HOME"]) for m in ([KARE_MODEL] if netlestiren else []) + [MODEL]], daemon=True).start()
    bas, kes, ek, erken = time.time(), ",".join(map(str, kesmeler)), [], None
    net, cikti, yerler = (os.path.join(klasor, ad) for ad in ("klip_net.mkv", "klip.mkv", "klip_yer.json"))
    for eski in (net, cikti, yerler):
        Path(eski).unlink(missing_ok=True)
    try:
        w, h, fps, n = _bilgi(kaynak)
        en_cok = float(os.environ.get("MERT_KLIP_BUYUT_SN") or 300 + 30 * n / _sayi(fps))
        hizli = ""
        komut = [kandinsky.python(), os.path.abspath(__file__), "ciz", "--out", cikti, "--boy", f"{boy[0]}x{boy[1]}", "--yerler", yerler, "--kesmeler", kes]
        erken = Erken(klasor, komut, calistir) if netlestiren and os.environ.get("MERT_KLIP_ERKEN", "1") != "0" and kandinsky.bol_yer() else None
        if netlestiren:
            hizli = _hizli_ciz(kaynak, klasor, kes, calistir, ek, netlestiren, erken is not None)
            hizli_sn = time.time() - bas
            rc, yazi = calistir([netlestiren, os.path.abspath(__file__), "net", "--video", kaynak, "--out", net, "--yerler", yerler, "--kesmeler", kes,
                                 *(["--yama", hizli] if hizli else [])], 600, None)
            if rc:
                notlar.append(f"hareket netleştirme atlandı: {yazi[-120:]}")
                Path(net).unlink(missing_ok=True)
            elif hizli and os.path.exists(net):
                ek.append(f"{_hizli_notu(hizli)}, {hizli_sn:.0f} sn")
        render.ilerleme_bildir("1/2 60 fps: klipler bütün hâlinde büyütülüyor")
        video, yama = (net, hizli) if os.path.exists(net) else (kaynak, "")
        rc, yazi = erken and erken.ciz(video, yama, en_cok) or calistir([*komut, "--video", video, *(["--yama", yama] if yama else [])], en_cok, CIZIM_ORTAMI)
        ozet = re.search(r"^KLIP_BUYUT=(.+)", yazi, re.M)
        if rc or not ozet:
            raise RuntimeError(yazi[-160:])
        if (cikan := _bilgi(cikti)) != (*boy, fps, n):
            raise RuntimeError(f"en, boy, hız, kare {cikan}, beklenen {(*boy, fps, n)}")
        derece, olcum = buyutme_denetimi.denetle(kaynak, cikti, _sayi(fps), round(_sayi(fps)), w > h)
        if derece:
            raise RuntimeError(f"görüntü kaynağından saptı, {olcum}")
    except Exception as exc:
        notlar.append(f"DİKKAT: klip büyütme bırakıldı, kareler eski yoldan çizildi ({time.time() - bas:.0f} sn): {exc}"[:320])
        Path(cikti).unlink(missing_ok=True)
        return []
    finally:
        if erken:
            erken.birak()
        Path(net).unlink(missing_ok=True)
    notlar += ek                                                # klip bırakılırsa eski yol o yerleri kendisi çizer ve kendisi yazar
    notlar.append(f"klip büyütme: {ozet[1]}, toplam {time.time() - bas:.0f} sn ({olcum})")
    return ["--klip", cikti]


def _sayi(fps: str) -> float:
    pay, _, payda = fps.partition("/")
    return float(pay) / float(payda or 1)


def main() -> int:
    p = argparse.ArgumentParser(description="Klibi bütün hâlinde büyütür (Kandinsky 6.0 VSR 2.0)")
    p.add_argument("is_", choices=["indir", "net", "ciz"], metavar="indir|net|ciz")
    p.add_argument("--video")
    p.add_argument("--out")
    p.add_argument("--boy", default="1080x1920")
    p.add_argument("--yerler", default="")
    p.add_argument("--yama", default="", help="en hızlı yerlerin yeniden çizildiği klasör (hizli_ciz.py): net çizimleri videoya koyar, ciz onları büyütülmüş karede de korur")
    p.add_argument("--kesmeler", default="")
    p.add_argument("--basla", default="", help="ciz: model yüklenir, iş ({video, yama, sure}) bu dosyada beklenir")
    a = p.parse_args()
    if a.is_ == "indir":
        neden = indir()
        print(f"[klip_buyut] {neden or 'ağırlıklar hazır'}", flush=True)
        return bool(neden)
    kesmeler = [int(k) for k in a.kesmeler.split(",") if k.strip()]
    if a.is_ == "net":
        if a.yerler:
            try:
                print(f"[klip_buyut] {yerleri_yaz(a.video, a.yerler)} el bulundu", flush=True)
            except Exception as exc:                            # yeri bilinmezse el ayrı çizilmez
                print(f"[klip_buyut] ellerin yeri bulunamadı: {exc}", flush=True)
        import hareket_netlik
        hareket_netlik.netlestir(a.video, a.out, kesmeler, yama=a.yama)     # hızlı hareket yoksa dosya yazmaz
    elif a.basla:
        erken_ciz(a.basla, a.out, *map(int, a.boy.split("x")), kesmeler, yerler=a.yerler)
    else:
        ciz(a.video, a.out, *map(int, a.boy.split("x")), kesmeler, yerler=a.yerler, hizli=a.yama)
    return 0


if __name__ == "__main__":
    sys.exit(main())
