#!/usr/bin/env python3
"""Klibi kare kare değil bütün hâlinde büyütür: Kandinsky 6.0 VSR 2.0 (MIT), klibi çizen modelin kendi büyütücüsü.

Doku için ayrı ayrı çizilen kareler (doku_tazele.py) birbirini tutmuyordu: aynı adamın saçı ve yüzü saniyede birkaç kez değişti (31 Aralık 2026,
b5t229ac, Mert: "yüzler her an değişiyor, hayal gibi"). Bu model 5 saniyenin bütün karelerini birlikte görür. Aynı koşu klibinde (25 kare, işlemcide):
yüzün ilk kareye benzerliği ayrı çizimlerle 0,54-0,74, bununla 0,69-0,88; kenar keskinliği 24'e karşı 38; saç her karede aynı. El ve kol bir daha, daha az serbest çizilir (TEN_GURULTU): model eli tüylü yapıyordu.

  indir                                                 ağırlıklar (17,5 GB, bir kez; yer yoksa inmez)
  net --video x.mp4 --out y.mkv [--yuzler y.json] [--kesmeler 120,240]    yüzlerin yeri yazılır, hızlı yerin bulanıklığı (hareket_netlik) önce
                                                        gider; büyütme python'unda çalışır
  ciz --video y.mkv --out z.mkv --boy 1080x1920 [--yuzler y.json] [--kesmeler 120,240]     kare sayısı ve hızı değişmez, çıktı kayıpsız RGB
Üretim sec()'i çağırır: ikisini koşar, çıkanı kaynağıyla kıyaslar, olmadıysa nedenini yazıp eski yola bırakır. Çizim Kandinsky'nin kendi
ortamında çalışır (otonom_kandinsky.DIZIN; orada cv2 yok). H100'de 5 saniyelik klip ~53 sn, açılış ~35 sn, tepe ~33 GB (modelin kendi ölçümü).
MERT_KLIP_BUYUT=0 kapatır.
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import otonom_kandinsky as kandinsky  # noqa: E402

MODEL, SURUM = "kandinskylab/Kandinsky-6.0-VSR-2.0-distilled2steps-Diffusers", "8e0e442f31ddb946d5249da15f4d4ab1eff3bbb4"
ORTAM = {"HF_HOME": "/workspace/hf", "TORCHINDUCTOR_CACHE_DIR": "/workspace/cache/inductor_kandinsky", "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"}
YER_GB = 24                     # ağırlıklar 17,5 GB; ağ diskinde pay kalsın
ADIM, GURULTU, TOHUM = 2, .7, 1137          # model tam iki adım için damıtıldı; gürültü payı eğitimdeki
KAT, KARO, IZGARA = 2, 256, 16
# 1 + 4n kare. Her yeni uzunluk ağı yeniden derletir (~10 sn): sahne saniyelik basamağa tamamlanır
BOYLAR = (25, 49, 73, 97, 121)
ORTAK = 24                      # uzun sahnede iki pencerenin birlikte çizdiği kare; görüntü orada birinden ötekine geçer
BOS_BELLEK_GB = 40              # tepe ~33 GB; önceki adımın modeli karttan çıkmadan açılmaz
ISIK_KARE, RENK_KARE = 32, 8    # çıktıda bu boydaki karelerin ortalama ışığı ve rengi kaynağınkidir
# Kolun kılı görünen karede modelin eğitim payı (0,7) elin üstünü tüyle kapladı; 0,4'te el gözenekli ve temiz, ama yüz boyanmış gibi oluyor ve klip
# boyunca değişiyor. Bu yüzden el ve kol 0,4 ile bir daha çizilip yerine oturtulur. Tek çizimde yere göre pay denendi: elde nokta deseni yaptı.
# HUCRE: maskenin gözü (girdi pikseli). Yüz her YUZ_ARA karede bir aranır, bulunduğu yer YUZ_TUT kare önce ve sonra da yüz sayılır: bulucu yandan
# yüzü kaçırınca yüz iki çizim arasında gidip gelmesin. Eşik düşük, çünkü yüz sanılan el yalnız eskisi gibi çizilir
TEN_GURULTU, HUCRE, YUZ_ARA, YUZ_TUT, YUZ_ESIK = .4, 8, 4, 12, .3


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


def yuzleri_yaz(video: str, cikti: str) -> int:
    """Her YUZ_ARA karede yüzlerin yerini yazar: {"kare": [[x0, y0, x1, y1], ...]}, 0-1 arası. Bulucu (YuNet, cv2) yalnız büyütme python'unda var."""
    from doku_tazele import _yuz_bulucu
    bul, (kareler, _), yer = _yuz_bulucu(), oku(video), {}
    for k in range(0, len(kareler), YUZ_ARA):
        h, w = kareler[k].shape[:2]
        yer[k] = [[float(v) for v in (x / w, y / h, (x + en) / w, (y + boy) / h)] for x, y, en, boy in (b[:4] for b in bul(np.ascontiguousarray(kareler[k]), YUZ_ESIK))]
    Path(cikti).write_text(json.dumps(yer), encoding="utf-8")
    return sum(map(len, yer.values()))


def ten_yeri(x, yuzler: list[list]):
    """x (T, 3, h, w) [0, 1] RGB girdi, yuzler: kare başına kutular (girdinin pikseli) -> (T, 1, h, w) yüz dışındaki tenin (el, kol) yumuşak maskesi.
    Küçük leke sayılmaz: uzaktaki elde tüy görünmez. Tene benzeyen eşya (tahta sap, kiremit) da girebilir, orada yalnız doku biraz sadeleşir."""
    import torch
    import torch.nn.functional as F

    r, g, b = (x * 255).unbind(1)
    y = .299 * r + .587 * g + .114 * b
    cr, cb = (r - y) * .713 + 128, (b - y) * .564 + 128
    ten = F.avg_pool2d(((cr > 136) & (cr < 178) & (cb > 95) & (cb < 126) & (y > 25) & (r > g) & (g > b * .9)).float()[:, None], HUCRE)
    yuz = torch.zeros_like(ten)
    for k, kutular in enumerate(yuzler):
        for x0, y0, x1, y1 in kutular:
            pay = .2 * (x1 - x0)
            sol, ust, sag, alt = (max(0, round(v / HUCRE)) for v in (x0 - pay, y0 - pay, x1 + pay, y1 + pay))
            yuz[k, :, ust:alt, sol:sag] = 1

    def zamanda(m, kac: int):                    # bulgu bir iki kare kaçınca maske yanıp sönmesin
        return F.max_pool3d(m[None, :, 0], (2 * kac + 1, 1, 1), 1, (kac, 0, 0))[0][:, None]

    def orta(m, z: int = 0):
        m = F.pad(m[None, :, 0], (1, 1, 1, 1, z, z), mode="replicate")
        return F.avg_pool3d(m, (2 * z + 1, 3, 3), 1)[0][:, None]
    disi = 1 - zamanda(yuz, YUZ_TUT)
    ten = F.max_pool2d((orta(ten * disi) > .6).float(), 5, 1, 2)         # yüzün çevresinde kalan ince ten şeridi elenir
    ten = orta(zamanda(ten, 2) * disi, 2)
    return F.interpolate(ten, size=x.shape[-2:], mode="bilinear", align_corners=False)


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


def _ten_kutusu(m) -> tuple[int, int, int, int] | None:
    """Maskenin dolu yerini saran, modelin ızgarasına oturan kutu (üst, alt, sol, sağ); el, kol yoksa None."""
    if not bool((m > 0).any()):
        return None
    kutu = []
    for boyut, dolu in zip(m.shape[-2:], ((m > 0).any(3).any(0).any(0), (m > 0).any(2).any(0).any(0))):
        yer = dolu.nonzero()
        ilk, son = int(yer[0]) // IZGARA * IZGARA, math.ceil((int(yer[-1]) + 1) / IZGARA) * IZGARA
        ilk = max(0, min(ilk, boyut - KARO))
        kutu += [ilk, min(boyut, max(son, ilk + KARO))]
    return tuple(kutu)


def buyut(pipe, kareler, tw: int, th: int, yuzler=None, eller: list | None = None):
    """Tek sahnenin karelerini (T, H, W, 3 BGR uint8) sırayla (T', th, tw, 3) parçalar hâlinde verir. yuzler: kare başına yüz kutuları (0-1);
    bilinmiyorsa (None) el ayrı çizilmez, çünkü ten renginden yüz ele karışır. eller: ayrı çizilen her yerin karedeki payı buraya eklenir."""
    import torch
    import torch.nn.functional as F

    ic_w, ic_h, _, _, sol, ust = olcu(tw, th)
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
            if yuzler is not None:
                ten = ten_yeri(x[0], [[(sol + p * ic_w, ust + q * ic_h, sol + r * ic_w, ust + s * ic_h) for p, q, r, s in yuzler[a + int(k)]] for k in sira])
                if kutu := _ten_kutusu(ten):
                    u, al, so, sa = kutu
                    el, m = ciz_(x[..., u:al, so:sa], TEN_GURULTU), ten[..., u:al, so:sa].to(y.device)
                    yer = y[..., u * KAT:al * KAT, so * KAT:sa * KAT]
                    for k in range(0, len(m), 8):
                        yer[k:k + 8].lerp_(el[k:k + 8], F.interpolate(m[k:k + 8], scale_factor=KAT, mode="bilinear", align_corners=False))
                    del el
                    if eller is not None:
                        eller.append((al - u) * (sa - so) / (x.shape[-1] * x.shape[-2]))
            y = y[:b - a]
            if not torch.isfinite(y).all():
                raise RuntimeError(f"model {a}-{b}. karelerde sayı olmayan değer verdi")
            y = y[:, :, ust * KAT:ust * KAT + th, sol * KAT:sol * KAT + tw]
            ic = x[0, :b - a, :, ust:ust + th // KAT, sol:sol + tw // KAT].to(y.device)
            y = torch.cat([rengi_koru(p, q) for p, q in zip(y.split(8), ic.split(8))])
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


def oku(video: str) -> tuple[np.ndarray, str]:
    """Bütün kareler (BGR) ve kare hızı. ffmpeg ile: Kandinsky'nin ortamında cv2 yok; verdiği pikseller cv2'ninkiyle bire bir aynı."""
    w, h, fps, _ = _bilgi(video)
    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", video, "-an", "-vsync", "0", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True, check=True).stdout
    if not ham:
        raise RuntimeError(f"video okunamadı: {video}")
    return np.frombuffer(ham, np.uint8).reshape(-1, h, w, 3), fps


def _bellegi_bekle(sure: float = 60) -> None:
    import torch

    bitis = time.time() + sure
    while torch.cuda.is_available() and (bos := torch.cuda.mem_get_info()[0] / 2**30) < BOS_BELLEK_GB:
        if time.time() > bitis:
            raise RuntimeError(f"kartta {bos:.0f} GB boş, {BOS_BELLEK_GB} GB gerekli")
        time.sleep(2)


def ciz(video: str, cikti: str, tw: int, th: int, kesmeler=(), pipe=None, yuzler: str = "") -> int:
    """Videonun bütün sahnelerini büyütür; döner: kare sayısı. yuzler: yuzleri_yaz'ın dosyası."""
    bas = time.time()
    kareler, fps = oku(video)
    n = len(kareler)
    yer = None
    if yuzler and os.path.isfile(yuzler):       # arada bakılmayan kare kendinden önceki ve sonraki bulgunun ikisini de alır
        bulgu = {int(k): v for k, v in json.loads(Path(yuzler).read_text(encoding="utf-8")).items()}
        yer = [bulgu.get(k - k % YUZ_ARA, []) + (bulgu.get(k - k % YUZ_ARA + YUZ_ARA, []) if k % YUZ_ARA else []) for k in range(n)]
    sinir = [0, *sorted({k for k in kesmeler if 0 < k < n}), n]
    if pipe is None:
        _bellegi_bekle()
        pipe = yukle()
    acilis, yazilan, eller = time.time() - bas, 0, []
    ff = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{tw}x{th}", "-r", fps, "-i", "-",
                           "-c:v", "libx264rgb", "-preset", "ultrafast", "-qp", "0", "-pix_fmt", "bgr24", cikti], stdin=subprocess.PIPE)
    try:
        for a, b in zip(sinir, sinir[1:]):
            for parca in buyut(pipe, kareler[a:b], tw, th, yer and yer[a:b], eller):
                ff.stdin.write(parca.data)
                yazilan += len(parca)
            print(f"ILERLEME=1/2 60 fps: görüntü keskinleştiriliyor, %{100 * b // n}", flush=True)
    finally:
        ff.stdin.close()
        rc = ff.wait()
    if rc or yazilan != n:
        raise RuntimeError(f"kareler yazılamadı (ffmpeg {rc}, {yazilan}/{n} kare)")
    import torch
    bellek = f", kart belleği en çok {torch.cuda.max_memory_allocated() / 2**30:.0f} GB" if torch.cuda.is_available() else ""
    el = f", el ve kol {len(eller)} yerde ayrı (karenin %{100 * sum(eller) / len(eller):.0f}'i)" if eller else ""
    print(f"KLIP_BUYUT={len(sinir) - 1} klip, {n} kare, açılış {acilis:.0f} sn, çizim {time.time() - bas - acilis:.0f} sn{el}{bellek}", flush=True)
    return n


def sec(kaynak: str, klasor: str, hedef: str, boy: tuple[int, int], kesmeler, calistir, notlar: list, netlestiren: str = "") -> list[str]:
    """hd60'a verilecek seçenek: ["--klip", yol]; hazır değilse ya da çıkan tutmuyorsa [] ve üretim eski yoldan çizer.
    netlestiren: hareket bulanıklığını gideren adımın python'u, yoksa o adım atlanır."""
    import buyutme_denetimi
    import otonom_render as render

    if not hazir(hedef):
        return []
    threading.Thread(target=render.on_oku, args=(MODEL, ORTAM["HF_HOME"]), daemon=True).start()        # netleştirme sürerken ağırlıklar belleğe alınır
    bas, kes = time.time(), ",".join(map(str, kesmeler))
    net, cikti, yuzler = (os.path.join(klasor, ad) for ad in ("klip_net.mkv", "klip.mkv", "klip_yuz.json"))
    for eski in (net, cikti, yuzler):
        Path(eski).unlink(missing_ok=True)
    try:
        w, h, fps, n = _bilgi(kaynak)
        en_cok = float(os.environ.get("MERT_KLIP_BUYUT_SN") or 300 + 30 * n / _sayi(fps))
        if netlestiren:
            rc, yazi = calistir([netlestiren, os.path.abspath(__file__), "net", "--video", kaynak, "--out", net, "--yuzler", yuzler, "--kesmeler", kes], 600, None)
            if rc:
                notlar.append(f"hareket netleştirme atlandı: {yazi[-120:]}")
                Path(net).unlink(missing_ok=True)
        rc, yazi = calistir([kandinsky.python(), os.path.abspath(__file__), "ciz", "--video", net if os.path.exists(net) else kaynak, "--out", cikti,
                             "--boy", f"{boy[0]}x{boy[1]}", "--yuzler", yuzler, "--kesmeler", kes], en_cok, {**ORTAM, "HF_HUB_OFFLINE": "1"})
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
        Path(net).unlink(missing_ok=True)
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
    p.add_argument("--yuzler", default="")
    p.add_argument("--kesmeler", default="")
    a = p.parse_args()
    if a.is_ == "indir":
        neden = indir()
        print(f"[klip_buyut] {neden or 'ağırlıklar hazır'}", flush=True)
        return bool(neden)
    kesmeler = [int(k) for k in a.kesmeler.split(",") if k.strip()]
    if a.is_ == "net":
        if a.yuzler:
            try:
                print(f"[klip_buyut] {yuzleri_yaz(a.video, a.yuzler)} yüz kutusu yazıldı", flush=True)
            except Exception as exc:                            # yer bilinmezse el ayrı çizilmez
                print(f"[klip_buyut] yüzlerin yeri bulunamadı: {exc}", flush=True)
        import hareket_netlik
        hareket_netlik.netlestir(a.video, a.out, kesmeler)      # hızlı hareket yoksa dosya yazmaz
    else:
        ciz(a.video, a.out, *map(int, a.boy.split("x")), kesmeler, yuzler=a.yuzler)
    return 0


if __name__ == "__main__":
    sys.exit(main())
