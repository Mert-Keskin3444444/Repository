#!/usr/bin/env python3
"""Kliplerin birinci motoru: Cosmos3-Super-Image2Video-4Step (NVIDIA, OpenMDW-1.1), 64 milyar ağırlıklı, tek kartta ve küçültülmeden.

31 Aralık 2026'da aynı kareler ve aynı metinle Kandinsky 6'nın yanına kondu (bvjcs0b9): yüz ilk kareye 0,76-0,88 benziyor (Kandinsky'de 0,52-0,69),
kişi kameraya değil işine bakıyor, parmaklar tam, metinde yazan her şey oluyor. Beş saniyelik klip 720x1280'de 26 saniyede çiziliyor (Kandinsky
468x832'yi ~140 saniyede); bunlar H100'ün süreleri. Ağırlıklar inmemişse, kart küçükse, ekranda konuşan varsa ya da Cosmos düşerse klipleri Kandinsky çizer
(otonom_kandinsky.uret). Kandinsky'nin klibe yazdığı sesi bu model üretmez: o sesten okunan ayak ve vuruş anları bulunamaz.

Yayıncı 4-8 kart ister (128 GB). Ama ağ iki yarımdır: metni okuyan yarım görüntüye hiç bakmaz (nedensel, yalnız kendine bakar) ve bütün
adımlarda aynı sonucu verir; çizen yarım ondan yalnız anahtar ve değerleri okur. Bu yüzden önce metin yarımı kat kat karttan geçirilir ve
çıkardığı saklanır, sonra yalnız çizen yarım (62 GB) kartta durur. Sonuç modelin kendi hattıyla bire bir aynıdır (tests/test_cosmos.py).
Kartta sırayla: metin yarımı, çizen yarım (tepe 75 GB), görüntüye açma ve klip denetimi. Üçü birden sığmaz.

A40'ta (48 GB, Mert'in 2 Ocak 2027 kararı: "a40 yap kanka en uygun maaliyet olarak") çizen yarım da sığmaz: kartın aldığı kadar katmanı
kartta kalır, kalanı her adımda önceki katmanlar koşarken arkadan gelir (IkiYarim._kalanlar). Hesap ve görüntü H100'dekiyle bire bir aynıdır.

  <iş no>                                    daemon, ekibin deneme videosundan sonra çağırır: ağırlıklar yoksa bir kez iner, cosmos_deneme.json'daki
                                             metinler bir kez denenir (kur)
  indir                                      ağırlıklar, 129 GB
  sina                                       inenleri ucuz kartta dener (A40 yeter): bir klip çizer, üretimi beklemez
  ciz --isler l.json --ses-bitti s [--basla b]   otonom_kandinsky.uret'in programı
  sil                                        ağırlıkları diskten siler; kendiliğinden koşmaz
Hepsi Kandinsky'nin ortamında koşar (otonom_kandinsky.DIZIN), oraya hiçbir şey kurmaz. MERT_COSMOS=0 kapatır.
"""
from __future__ import annotations

import argparse
import contextlib
import functools
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import otonom_kandinsky as kandinsky  # noqa: E402

MODEL, SURUM = "nvidia/Cosmos3-Super-Image2Video-4Step", "a92356b72a2f252056ffa3366f4d3c93d93c06ed"
EV = "/workspace/hf"
ORTAM = {"HF_HOME": EV, "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True"}
KUCUK = ["*.json", "text_tokenizer/*", "transformer/*.json", "vae/*", "scheduler/*"]        # iki yarım dışındakiler, 1,5 GB
YER_GB = 140                    # ağırlıklar 129,4 GB; ağ diskinde videolara ve önbelleklere en az 10 GB kalsın
# Yer açmak için silinebilecek eski ağırlıklar. Mert izin vermeden buraya ad yazılmaz: silinen model yeniden inene kadar kullanılamaz
SILINIR: tuple[str, ...] = ()
AKAN, LOKMA = 32, 16 << 20      # internetten birlikte okunan parça ve parça boyu (8'le saniyede 196, 32'yle 338 MB, 31 Aralık)
UC = "https://huggingface.co"
KARE, FPS, CIHAZ = 121, 24, "cuda"         # Kandinsky ile aynı uzunluk
KISA, UZUN = 720, 1280          # yayıncı 480p'yi de önerir; 720p yalnız 17 sn uzun sürüyor, yüz ve parmaklar daha belirgin
IZGARA = 16
OKUYAN = 8                      # ağ diskinden birlikte okunan parça
CIZEN_GB = 70                   # çizen yarım 62 GB, 720p çizimin kendisi ~10 GB
DAR_GB = 30                     # çizen yarımın sığmadığı kartta (A40) çizimin başlaması için boş olması gereken yer; boş kalanı katmanlar doldurur
CIZIM_PAYI = 14e9               # katmanlar karta dizilirken çizimin kendisine (en çok 10 GB) ve arkadan gelen iki kata bırakılan yer
BELLEK_KALSIN = 45 << 30        # önden okunan ağırlık, kareleri çizen programların belleğini sıkıştırmasın
DENEY = "/workspace/deney/cosmos"
CIKTI = os.environ.get("MERT_OUT_DIR", "/workspace/outputs")
DENEMELER = Path(__file__).with_name("cosmos_deneme.json")      # üretime alınmadan önce denenecek metinler; liste değişince bir kez koşar (_dene)
DENEME_SN = 900                 # denemenin en uzun süresi; başlaması için de bu kadarı kalmış olmalı (beş klip H100'de ~4 dakika); dar kartta iki katı
YER_YOK = 3                     # indir'in çıkış kodu: saniyeler sürer, düşmüş sayılmaz; yer açılınca kurulum kendiliğinden koşar
SURE_SN, TAVAN_SN, NABIZ_SN = 2340, 5400, 20       # daemon 40 dakikada öldürür; kurulumun bütün koşuları toplam en çok 1,5 saat (~6,5 dolar)

_METIN = re.compile(r"\.(?:self_attn\.(?:to_q|to_k|to_v|to_out|norm_q|norm_k|k_norm_und_for_gen)|mlp|input_layernorm|post_attention_layernorm)\.")


def _isaret() -> str:
    return os.path.join(EV, ".cosmos_hazir")


def _indi() -> bool:
    try:
        return Path(_isaret()).read_text(encoding="utf-8").strip() == SURUM
    except OSError:
        return False


def _depo(model: str = MODEL) -> str:
    return os.path.join(EV, "hub", "models--" + model.replace("/", "--"))


def _yer() -> str:
    return os.path.join(_depo(), "snapshots", SURUM)


def acik() -> bool:
    return os.environ.get("MERT_COSMOS", "1") != "0"


def hazir() -> bool:
    """Klipleri Cosmos çizebilir mi: ağırlıklar tam, ortam kurulu, kart en az A40 kadar mı?"""
    return acik() and _indi() and os.path.exists(kandinsky.python()) and kandinsky.kart_yeter()


# --- kurulum ---
_adresler: dict[str, str] = {}
_akis = ThreadPoolExecutor(AKAN)


def _adres(ad: str, yenile: bool) -> str:
    """Dosyanın imzalı internet adresi; bir saatte eskir."""
    if yenile or ad not in _adresler:
        istek = urllib.request.Request(f"{UC}/{MODEL}/resolve/{SURUM}/{ad}", headers={"Range": "bytes=0-0"})
        with urllib.request.urlopen(istek, timeout=60) as r:
            _adresler[ad] = r.url
    return _adresler[ad]


def _lokma(ad: str, b: int, hedef) -> None:
    """Dosyanın b'den başlayan parçasını hedefe yazar; kopan bağlantı kaldığı yerden sürer."""
    okunan = 0
    for deneme in range(8):
        try:
            istek = urllib.request.Request(_adres(ad, deneme > 0), headers={"Range": f"bytes={b + okunan}-{b + len(hedef) - 1}"})
            with urllib.request.urlopen(istek, timeout=60) as r:
                if r.status != 206:
                    raise OSError(f"sunucu parça vermedi ({r.status})")
                while n := r.readinto(hedef[okunan:]):
                    okunan += n
            if okunan == len(hedef):
                return
        except OSError as exc:
            if deneme == 7:
                raise RuntimeError(f"{ad} okunamadı: {exc}") from exc
        time.sleep(min(2 ** deneme, 20) / 4)
    raise RuntimeError(f"{ad} yarım geldi")


def _dosya_indir(ad: str, boy: int) -> str:
    """Büyük dosyayı birçok bağlantıyla yanına (.yarim) indirir. Döner: o dosya; önceden tam inmişse boş."""
    yol = os.path.join(_yer(), ad)
    if os.path.isfile(yol) and os.path.getsize(yol) == boy:
        return ""
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol + ".yarim", "wb") as f:
        f.truncate(boy)

        def parca(b: int) -> None:
            tampon = bytearray(min(LOKMA, boy - b))
            _lokma(ad, b, memoryview(tampon))
            os.pwrite(f.fileno(), tampon, b)
        list(_akis.map(parca, range(0, boy, LOKMA)))
    return yol + ".yarim"


def _yerine_koy(yarim: str, ozet: str) -> None:
    """İnen dosya özeti tutuyorsa yerine geçer; yarım ya da bozuk dosya hiçbir zaman ağırlık sayılmaz."""
    with open(yarim, "rb") as f:
        tutuyor = hashlib.file_digest(f, "sha256").hexdigest() == ozet
    if not tutuyor:
        os.remove(yarim)
        raise RuntimeError(f"inen {os.path.basename(yarim)[:-6]} bozuk, silindi")
    os.replace(yarim, yarim[:-6])


def _yer_ac() -> None:
    for model in SILINIR:
        if os.path.isdir(_depo(model)):
            once = shutil.disk_usage(EV).free
            shutil.rmtree(_depo(model), ignore_errors=True)
            print(f"[cosmos] {model} silindi, {(shutil.disk_usage(EV).free - once) / 1e9:.0f} GB yer açıldı", flush=True)


def indir() -> str:
    """Ağırlıkları bir kez indirir; yarım kalan inme bittiği dosyadan sürer. Döner: "" ya da neden inmediği."""
    if _indi():
        return ""
    os.makedirs(EV, exist_ok=True)
    with urllib.request.urlopen(f"{UC}/api/models/{MODEL}/tree/{SURUM}/transformer", timeout=60) as r:
        dosyalar = [(d["path"], d["size"], d["lfs"]["oid"]) for d in json.load(r) if d["path"].endswith(".safetensors")]
    if not dosyalar:
        return "dosya listesi boş geldi"
    inen = sum(boy for ad, boy, _ in dosyalar if os.path.isfile(os.path.join(_yer(), ad)))
    if shutil.disk_usage(EV).free / 1e9 < YER_GB - inen / 1e9:
        _yer_ac()
    bos = shutil.disk_usage(EV).free / 1e9
    if bos < YER_GB - inen / 1e9:
        return f"diskte yer yok: {bos:.0f} GB boş, {YER_GB - inen / 1e9:.0f} GB gerekli"
    from huggingface_hub import snapshot_download

    bas = time.time()
    snapshot_download(MODEL, revision=SURUM, allow_patterns=KUCUK, max_workers=OKUYAN)
    with ThreadPoolExecutor(4) as havuz:        # özet, sıradaki dosya inerken çıkar
        denetim = []
        for ad, boy, ozet in dosyalar:
            if yarim := _dosya_indir(ad, boy):
                denetim.append(havuz.submit(_yerine_koy, yarim, ozet))
        for d in denetim:
            d.result()
    print(f"[cosmos] {sum(b for _, b, _ in dosyalar) / 1e9:.1f} GB {time.time() - bas:.0f} saniyede indi, önce diskte {bos:.0f} GB boştu", flush=True)
    Path(_isaret()).write_text(SURUM, encoding="utf-8")
    return ""


def _kos(komut: list[str], sure: float, ortam: dict) -> int:
    """Aynı süreç grubunda koşar: daemon bu programı öldürünce o da ölür, kart boşalır."""
    try:
        return subprocess.run(komut, stdin=subprocess.DEVNULL, env={**os.environ, "PYTHONUNBUFFERED": "1", **ortam}, timeout=sure).returncode
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"[cosmos] {type(exc).__name__}: {komut[2]} ({sure:.0f} sn)", flush=True)
        return 1


# --- metin ve denemesi ---
_BAKIS = (("static camera", "The viewpoint stays completely still from start to end."),
          (r"push(?:es|ing)?[- ]in|dolly(?:ing)?[- ]in", "The viewpoint glides slowly and smoothly a little closer from start to end."),
          (r"tracking|follow(?:s|ing)?|keeps pace|moves alongside", "The viewpoint keeps pace at the same distance: the subject stays the same size in the frame from start to end."))


def kamera_basta(metin: str) -> str:
    """Çekim, bakış yeri ve kadraj cümleleri en başta. Modelin kendi örneğinde kamera ikinci cümledir; bizde olayın ardında kalıyor. Çekilen kayığı
    izleyen kamera beş saniyede geri kaçtı, çocuk dörtte bir küçüldü (31 Aralık, bvjcs0b9). Kamera sözü yoksa metin olduğu gibi döner."""
    import otonom_hareket as h
    c = h._cumleler(metin)
    cekim = [x for x in c if kandinsky._CEKIM.match(x.split(",")[0]) and not re.search(r"\b(?:footage|film)\b", x)]
    if not cekim:
        return metin
    bakis = next((b for kalip, b in _BAKIS if re.search(rf"\b(?:{kalip})\b", " ".join(cekim), re.I)), "")
    basa = [*cekim, *filter(None, [bakis]), *(x for x in c if x.startswith("The framing never changes:"))]
    return " ".join([*basa, *(x for x in c if x not in basa)])


def _liste_ozeti() -> str:
    """cosmos_deneme.json'ın özeti; liste boşsa ya da koştuysa boş."""
    try:
        veri = DENEMELER.read_bytes()
        ozet = hashlib.sha1(veri).hexdigest() if json.loads(veri) else ""
    except (OSError, ValueError):
        return ""
    with contextlib.suppress(OSError):
        return "" if Path(DENEY, "denenen").read_text(encoding="utf-8") == ozet else ozet
    return ozet


def _denenecek() -> list[dict]:
    """Üretime alınmadan önce denenecek klip metinleri: {ad, is, sahne (0'dan), tohum, metin}. İlk kare, biten videonun saklı kaydından alınır
    (otonom_yeniden, bir hafta durur): metin değişince klibin nasıl değiştiği aynı kare ve tohumla görülür, bunun için yeni video üretilmez."""
    import otonom_yeniden

    sonuc = []
    for n, x in enumerate(json.loads(DENEMELER.read_text(encoding="utf-8"))):
        kareler = otonom_yeniden._kare_kaydi(os.path.join(otonom_yeniden.SAKLI, x["is"])).get("kareler") or []
        if kareler[x["sahne"]:]:
            sonuc.append({"metin": x["metin"], "kare": kareler[x["sahne"]], "son": None, "tohum": x["tohum"], "bitis": False, "yol": os.path.join(DENEY, "son", f"{n:02d}.mp4")})
        else:
            print(f"[cosmos] {x['ad']} denenmiyor: {x['is']} videosunun karesi saklı değil", flush=True)
    return sonuc


def _dene(ozet: str, sure: float, kos) -> int:
    """Listedeki metinleri üretimin programıyla, denetimin yeniden çizimi kapalı çizdirir. Klipler listedeki sırayla tek videoda arşive gider; arşiv yalnız bu ad düzenini alır."""
    isler, liste = _denenecek(), Path(DENEY, "son", "deneme.json")
    shutil.rmtree(liste.parent, ignore_errors=True)
    if isler:
        liste.parent.mkdir(parents=True)
        liste.write_text(json.dumps(isler), encoding="utf-8")
        rc = kos([kandinsky.python(), os.path.abspath(__file__), "ciz", "--isler", str(liste), "--ses-bitti", str(liste)], sure, {**ORTAM, "HF_HUB_OFFLINE": "1", "MERT_KLIP_DENETIMI": "0"})
        if rc:
            return rc
        cikti, n = os.path.join(CIKTI, f"otonom_kiyas_{int(time.time())}_metin_720p60.mp4"), len(isler)
        try:
            subprocess.run(["ffmpeg", "-y", "-v", "error", *(x for i in isler for x in ("-i", i["yol"])), "-filter_complex", "".join(f"[{i}:v]" for i in range(n)) + f"concat=n={n}:v=1:a=0",
                            "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", cikti + ".yarim.mp4"], check=True, timeout=300)
            os.replace(cikti + ".yarim.mp4", cikti)         # arşiv yarım dosyayı almasın
        except (OSError, subprocess.SubprocessError) as exc:
            print(f"[cosmos] deneme videosu birleşmedi: {type(exc).__name__}", flush=True)
            return 1
        shutil.rmtree(liste.parent, ignore_errors=True)
        print(f"[cosmos] deneme bitti: {os.path.basename(cikti)}", flush=True)
    Path(DENEY, "denenen").write_text(ozet, encoding="utf-8")
    return 0


def _sayac() -> dict:
    """Kurulumun şimdiye kadarki koşuları: toplam süre ve art arda kaç kez düştüğü."""
    try:
        return {"sn": 0.0, "dusen": 0, **json.loads(Path(DENEY, "kurulum").read_text(encoding="utf-8"))}
    except FileNotFoundError:
        return {"sn": 0.0, "dusen": 0}
    except (OSError, ValueError):
        return {"sn": TAVAN_SN, "dusen": 0}         # ne harcandığı bilinmiyorsa harcanmaz


def _sayaci_yaz(sayac: dict) -> None:
    yol = Path(DENEY, "kurulum")
    yol.with_suffix(".yeni").write_text(json.dumps(sayac), encoding="utf-8")
    os.replace(yol.with_suffix(".yeni"), yol)


def kur(is_no: str, kos=_kos) -> int:
    """Deneme videosu yayına ve arşive gidince ağırlıklar yoksa indirir, listede denenmemiş metin varsa onları çizer (_dene). Mert iş başlatırsa daemon
    bunu keser, sonraki denemede kaldığı dosyadan sürer.
    Süre her koşuda dosyaya yazılır: art arda iki kez düşerse ya da toplamı tavanı aşarsa bir daha denenmez, pod boşa açık kalmaz."""
    if not acik() or _indi() and not _liste_ozeti() or not os.path.exists(kandinsky.python()):
        return 0
    sayac, bas = _sayac(), time.monotonic()
    sinir = min(SURE_SN, TAVAN_SN - sayac["sn"])
    if sinir < 120 or sayac["dusen"] >= 2:
        print(f"[cosmos] kurulum denenmiyor: şimdiye kadar {sayac['sn'] / 60:.0f} dakika sürdü, art arda {sayac['dusen']} kez düştü", flush=True)
        return 0
    print(f"[cosmos] {'yeni klip metinleri deneniyor' if _indi() else 'ağırlıklar iniyor'}, iş {is_no}, önceki koşular {sayac['sn'] / 60:.0f} dakika", flush=True)
    os.makedirs(DENEY, exist_ok=True)
    dur, gecen = threading.Event(), lambda: time.monotonic() - bas
    _sayaci_yaz({**sayac, "sn": sayac["sn"] + NABIZ_SN})        # yazılamıyorsa hiç koşmaz

    def say():                  # daemon SIGKILL ile öldürür: o ana kadarki süre dosyada kalsın
        while not dur.wait(NABIZ_SN):
            with contextlib.suppress(OSError):
                _sayaci_yaz({**sayac, "sn": sayac["sn"] + gecen() + NABIZ_SN})
    sayan = threading.Thread(target=say, daemon=True)
    sayan.start()
    rc = 1
    try:
        rc = 0 if _indi() else kos([kandinsky.python(), os.path.abspath(__file__), "indir"], sinir, {**ORTAM, "HF_HUB_OFFLINE": "0", "HF_HUB_DISABLE_XET": "1"})
        deneme_sn = DENEME_SN * (1 if kandinsky.bol_yer() else 2)
        if rc == 0 and _indi() and (ozet := _liste_ozeti()) and sinir - gecen() >= deneme_sn:         # süre yetmezse sıradaki denemenin ardından
            rc = _dene(ozet, deneme_sn, kos)
    finally:
        dur.set()
        sayan.join()
        _sayaci_yaz({"sn": sayac["sn"] + gecen(), "dusen": sayac["dusen"] + (rc != YER_YOK) if rc else 0})
    print(f"[cosmos] bu koşu {gecen() / 60:.1f} dakika, rc={rc}", flush=True)
    return rc


def sil() -> int:
    Path(_isaret()).unlink(missing_ok=True)
    shutil.rmtree(_depo(), ignore_errors=True)
    return 0


# --- ağın iki yarımı ---
def _oku(yol: str, b: int, hedef) -> None:
    """Dosyanın b'den başlayan baytlarını hedefi dolduracak kadar okur."""
    okunan = 0
    with open(yol, "rb", buffering=0) as f:
        f.seek(b)
        while okunan < len(hedef):
            n = f.readinto(hedef[okunan:])
            if not n:
                raise RuntimeError(f"{os.path.basename(yol)} yarım")
            okunan += n


@functools.lru_cache(maxsize=None)
def _baslik(yol: str) -> tuple[int, dict]:
    """safetensors dosyasının (veri başlangıcı, ağırlık adı -> tür, boy, yer) bilgisi."""
    _oku(yol, 0, memoryview(boy := bytearray(8)))
    _oku(yol, 8, memoryview(govde := bytearray(int.from_bytes(boy, "little"))))
    return 8 + len(govde), json.loads(govde)


def _agirlik(yol: str, ad: str):
    """Tek ağırlık, düz okumayla: safetensors dosyayı belleğe eşler, ağ diskinde sayfa sayfa okunur ve 128 GB sayfa belleğini doldurur."""
    import torch
    bas, bilgi = _baslik(yol)
    b, e = bilgi[ad]["data_offsets"]
    veri = torch.empty(e - b, dtype=torch.uint8)
    _oku(yol, bas + b, memoryview(veri.numpy()))
    return veri.view({"BF16": torch.bfloat16, "F16": torch.float16, "F32": torch.float32}[bilgi[ad]["dtype"]]).reshape(bilgi[ad]["shape"])


class _Dinlendi(Exception):
    """Metin yarımının girdisi alındı, çizime gerek yok."""


class IkiYarim:
    """Modelin kendi ağı (Cosmos3OmniTransformer), iki yarımı ayrı ayrı yüklenir. Hattın geri kalanı değişmez: ağın katmanlarını koşan tek
    işlev (_run_decoder_stack) değiştirilir."""

    def __init__(self, klasor: str, cihaz: str, tur=None):
        import torch
        from diffusers import Cosmos3OmniTransformer
        from diffusers.models.transformers.transformer_cosmos3 import Cosmos3VLTextRotaryEmbedding

        self.klasor, self.cihaz, self.tur = klasor, cihaz, tur or torch.bfloat16
        with open(os.path.join(klasor, "config.json"), encoding="utf-8") as f:
            ayar = json.load(f)
        with torch.device("meta"):
            self.ag = Cosmos3OmniTransformer.from_config(ayar).to(self.tur).eval()
        self.ag.lm_head = torch.nn.Identity()               # yalnız yazı üretirken kullanılır
        c = self.ag.config
        self.ag.rotary_emb = Cosmos3VLTextRotaryEmbedding(head_dim=c.head_dim, rope_theta=c.rope_theta, rope_axes_dim=c.rope_axes_dim).to(cihaz)
        self.yerler = self._yerler()
        self.sozler: list = []                              # klip başına (metin yarımının girdisi, konum kodu)
        self.kasa: list = []                                # klip başına, katman başına (anahtar, değer)
        self.klip = 0
        self.akan: list[int] = []                           # çizen yarımın karta sığmayan, her adımda yeniden gelen katmanları
        self.bekleme = 0.0                                  # çizimlerin o katmanları beklediği toplam süre (sn)
        self._akis = None                                   # arkadan gelen katmanın kart sırası: çizimin sırasına girse onun bitmesini beklerdi
        self._oku_dur = threading.Event()
        self._yukle([a for a in self.yerler if not a.startswith("layers.") and a != "lm_head.weight"])

    def _yerler(self) -> dict[str, str]:
        """Ağırlığın adı -> dosyası."""
        dizin = glob.glob(os.path.join(self.klasor, "*.safetensors.index.json"))
        if dizin:
            with open(dizin[0], encoding="utf-8") as f:
                return {a: os.path.join(self.klasor, d) for a, d in json.load(f)["weight_map"].items()}
        return {a: yol for yol in glob.glob(os.path.join(self.klasor, "*.safetensors")) for a in _baslik(yol)[1] if a != "__metadata__"}

    def _yukle(self, adlar, akis=None) -> None:
        """Adı verilen ağırlıkları diskten karta koyar. akis: kopyanın koşacağı kart sırası (torch.cuda.Stream)."""
        import torch

        def oku(a):                 # zaman kodu tam duyarlıkta kalır, modelin kendi hattı da öyle yükler
            with torch.cuda.stream(akis):               # None: çizimin kendi sırası
                return a, _agirlik(self.yerler[a], a).to(self.cihaz, torch.float32 if a.startswith("time_embedder.") else self.tur)
        with ThreadPoolExecutor(OKUYAN) as havuz:
            for a, t in havuz.map(oku, adlar):
                modul, _, ad = a.rpartition(".")
                modul = self.ag.get_submodule(modul)
                if getattr(modul, ad).shape != t.shape:
                    raise RuntimeError(f"{a}: {tuple(getattr(modul, ad).shape)} beklenirken {tuple(t.shape)}")
                setattr(modul, ad, torch.nn.Parameter(t, requires_grad=False))

    def _bosalt(self, adlar) -> None:
        import torch
        for a in adlar:
            modul, _, ad = a.rpartition(".")
            modul = self.ag.get_submodule(modul)
            setattr(modul, ad, torch.nn.Parameter(getattr(modul, ad).to("meta"), requires_grad=False))

    def onden_oku(self, sinir: int) -> None:
        """Kareler çizilirken ağırlıklar işletim sisteminin önbelleğine alınır, önce kullanılan önce; en çok sinir bayt. İki yarım dosyalarda iç içe
        durur, dosya dosya okunsa bellek henüz gerekmeyenle dolardı. Yalnız okur, atlanan ağırlık yüklenirken diskten okunur."""
        yerel, okunan = threading.local(), 0

        def oku(ad: str) -> None:
            if self._oku_dur.is_set():
                return
            bas, bilgi = _baslik(self.yerler[ad])
            b, e = bilgi[ad]["data_offsets"]
            if not hasattr(yerel, "tampon"):
                yerel.tampon = bytearray(LOKMA)
            for x in range(b, e, LOKMA):
                _oku(self.yerler[ad], bas + x, memoryview(yerel.tampon)[:min(LOKMA, e - x)])
        with ThreadPoolExecutor(OKUYAN) as havuz:
            isler = []
            for metin in (True, False):
                for i in range(len(self.ag.layers)):
                    for ad in self._katman(i, metin):
                        b, e = _baslik(self.yerler[ad])[1][ad]["data_offsets"]
                        okunan += e - b
                        if okunan > sinir:
                            break
                        isler.append(havuz.submit(oku, ad))
            for is_ in isler:
                try:
                    is_.result()
                except (OSError, RuntimeError) as exc:
                    print(f"[cosmos] ön okuma yarım kaldı: {exc}", flush=True)
                    self._oku_dur.set()

    def _katman(self, i: int, metin: bool) -> list[str]:
        return [a for a in self.yerler if a.startswith(f"layers.{i}.") and bool(_METIN.search(a)) == metin]

    def _dinle(self, metin, goruntu, konum):
        """Hattın ilk geçişi: metin yarımının girdisi alınır, geçiş kesilir."""
        self.sozler.append((metin, konum[0], konum[1]))
        raise _Dinlendi

    def metni_isle(self) -> None:
        """Metin yarımını kat kat karttan geçirir; çizen yarımın okuyacağı anahtar ve değerler her klip için saklanır."""
        import torch
        from diffusers.models.attention_dispatch import dispatch_attention_fn
        from diffusers.models.transformers.transformer_cosmos3 import _rotate_half

        akan, self.kasa = [s[0] for s in self.sozler], [[] for _ in self.sozler]
        with ThreadPoolExecutor(1) as havuz, torch.no_grad():
            siradaki = havuz.submit(self._yukle, self._katman(0, True))
            for i, kat in enumerate(self.ag.layers):
                siradaki.result()
                if i + 1 < len(self.ag.layers):
                    siradaki = havuz.submit(self._yukle, self._katman(i + 1, True))
                d = kat.self_attn
                for n, (_, cos, sin) in enumerate(self.sozler):
                    x, cos, sin = kat.input_layernorm(akan[n]), cos.unsqueeze(1), sin.unsqueeze(1)
                    q = d.norm_q(d.to_q(x).view(-1, d.num_attention_heads, d.head_dim))
                    k = d.norm_k(d.to_k(x).view(-1, d.num_key_value_heads, d.head_dim))
                    v = d.to_v(x).view(-1, d.num_key_value_heads, d.head_dim)
                    cizene = d.k_norm_und_for_gen(k) if d.k_norm_und_for_gen is not None else k
                    q, k, cizene = (z * cos + _rotate_half(z) * sin for z in (q, k, cizene))
                    y = dispatch_attention_fn(q[None], k[None], v[None], is_causal=True, enable_gqa=True)
                    y = akan[n] + d.to_out(y.squeeze(0).flatten(-2, -1))
                    akan[n] = y + kat.mlp(kat.post_attention_layernorm(y))
                    self.kasa[n].append((cizene, v))
                self._bosalt(self._katman(i, True))
        self.sozler = []

    def _bos(self) -> float:
        """Kartta boş duran yer, bayt."""
        import torch
        return float("inf") if self.cihaz == "cpu" else torch.cuda.mem_get_info()[0]

    def _kalanlar(self) -> list[int]:
        """Çizen yarımın çizim boyunca kartta duracak katmanları: H100'de hepsi, dar kartta sığan kadarı. Araya eşit dağılırlar: kartta duran koşarken
        sıradaki akan katman gelmiş olur. Ne kadarı kalırsa her adımda diskten o kadar az okunur, akanlar da podun belleğine sığar."""
        n = len(self.ag.layers)
        boy = sum(e - b for a in self._katman(0, False) for b, e in [_baslik(self.yerler[a])[1][a]["data_offsets"]])
        kac = int(min(n, max(0, (self._bos() - CIZIM_PAYI) / boy)))
        kac -= kac == n - 1                                 # akan tek katman olsa, koşarken yenisi üstüne gelirdi
        return [i for i in range(n) if (i + 1) * kac // n > i * kac // n]

    def cizeni_yukle(self) -> None:
        import torch
        self._oku_dur.set()
        kalan = self._kalanlar()
        self.akan = [i for i in range(len(self.ag.layers)) if i not in kalan]
        self._yukle([a for i in kalan for a in self._katman(i, False)])
        self._havuz = ThreadPoolExecutor(1)
        if self.akan:
            self._akis = None if self.cihaz == "cpu" else torch.cuda.Stream()
            self._getir(0)
        self.ag._run_decoder_stack = self._ciz

    def _getir(self, sira: int) -> None:
        """Akan katmanların sıradakini arkada karta koyar; sonuncudan sonra, gelecek adım için baştakini."""
        self._sira = sira % len(self.akan)
        self._gelen = self._havuz.submit(self._yukle, self._katman(self.akan[self._sira], False), self._akis)

    def _bekle(self, kat: int) -> None:
        """Akan katman karta girene kadar bekler, sonra ondan sonrakini ister. Kartta en çok iki akan katman durur."""
        bas = time.time()
        if self.akan[self._sira] != kat:
            raise RuntimeError(f"{kat}. kat beklenirken {self.akan[self._sira]}. kat geldi")
        self._gelen.result()
        self.bekleme += time.time() - bas
        self._getir(self._sira + 1)

    def _birakan(self, kat: int) -> None:
        """Akan katmanın hesabı bitince yerini boşaltır: kart hesabı arkada sürdürür, bitmeden boşalan yere sıradaki katman yazılırdı."""
        import torch
        if self.cihaz != "cpu":
            torch.cuda.current_stream().synchronize()
        self._bosalt(self._katman(kat, False))

    def cizeni_birak(self) -> None:
        if hasattr(self, "_havuz"):
            self._havuz.shutdown(wait=True)             # yoldaki katman boşaltılandan sonra karta girip orada kalmasın
        if self.cihaz != "cpu":
            import torch
            torch.cuda.current_stream().synchronize()
        self._bosalt([a for i in range(len(self.ag.layers)) for a in self._katman(i, False)])

    def _ciz(self, metin, goruntu, konum):
        """Hattın asıl geçişleri: metnin anahtar ve değerleri hazır, yalnız çizen yarım koşar."""
        import torch
        from diffusers.models.attention_dispatch import dispatch_attention_fn
        from diffusers.models.transformers.transformer_cosmos3 import _rotate_half

        cos, sin = konum[2].unsqueeze(1), konum[3].unsqueeze(1)
        for i, (kat, (mk, mv)) in enumerate(zip(self.ag.layers, self.kasa[self.klip])):
            if i in self.akan:
                self._bekle(i)
            d, x = kat.self_attn, kat.input_layernorm_moe_gen(goruntu)
            q = d.norm_added_q(d.add_q_proj(x).view(-1, d.num_attention_heads, d.head_dim))
            k = d.norm_added_k(d.add_k_proj(x).view(-1, d.num_key_value_heads, d.head_dim))
            v = d.add_v_proj(x).view(-1, d.num_key_value_heads, d.head_dim)
            q, k = (z * cos + _rotate_half(z) * sin for z in (q, k))
            y = dispatch_attention_fn(q[None], torch.cat([mk, k])[None], torch.cat([mv, v])[None], is_causal=False, enable_gqa=True)
            goruntu = goruntu + d.to_add_out(y.squeeze(0).flatten(-2, -1))
            goruntu = goruntu + kat.mlp_moe_gen(kat.post_attention_layernorm_moe_gen(goruntu))
            if i in self.akan:
                self._birakan(i)
        return metin, self.ag.norm_moe_gen(goruntu)         # metnin son hâli hiçbir çıkışta okunmaz


# --- hat ---
def metin_yap(metin: str, w: int, h: int, kare: int = KARE) -> str:
    """Kandinsky'ye verilen metin, modelin eğitildiği biçimde: sessiz video, süre ve boy ayrı alanlarda."""
    oran = min(((16, 9), (4, 3), (1, 1), (3, 4), (9, 16)), key=lambda o: abs(o[0] / o[1] - w / h))
    duz = " ".join(re.sub(r"<AUDCAP>.*?<ENDAUDCAP>", " ", metin, flags=re.S).split())
    return json.dumps({"temporal_caption": duz, "duration": f"{round(kare / FPS)}s", "fps": float(FPS), "resolution": {"H": h, "W": w},
                       "aspect_ratio": "%d,%d" % oran}, ensure_ascii=False)


class Hat:
    """Modelin kendi hattı (Cosmos3DistilledModularPipeline), üç aşamada: bütün kliplerin metni ve ilk karesi (hazirla), çizimleri (ciz), görüntüye
    açılmaları (coz). Her aşamada kartta yalnız o aşamanın ağı durur; ciz istendiği kadar yinelenir."""

    def __init__(self, yer: str, cihaz: str = "cuda", tur=None):
        import torch
        from diffusers import Cosmos3DistilledModularPipeline, FlowMatchEulerDiscreteScheduler
        from transformers import AutoTokenizer

        self.yer, self.cihaz = yer, cihaz
        self.hat = Cosmos3DistilledModularPipeline.from_pretrained(yer, local_files_only=True)
        # Yayıncının denetleyicisi yüzleri de bulanıklaştırır ve ayrı erişim onayı ister; içerik kuralları senaryo adımında zaten uygulanır
        self.hat.disable_safety_checker()
        self.vae = self._vae(tur or torch.float32)
        self.yarim = IkiYarim(os.path.join(yer, "transformer"), cihaz, tur)
        # Parçalar klasörden verilir: load_components adlarını sunucuda arardı, podda ağ kapalı
        self.hat.update_components(vae=self.vae, transformer=self.yarim.ag, text_tokenizer=AutoTokenizer.from_pretrained(os.path.join(yer, "text_tokenizer"), local_files_only=True),
                                   scheduler=FlowMatchEulerDiscreteScheduler.from_pretrained(yer, subfolder="scheduler", local_files_only=True))

    def _vae(self, tur):
        from diffusers import AutoencoderKLWan
        return AutoencoderKLWan.from_pretrained(self.yer, subfolder="vae", torch_dtype=tur, local_files_only=True).to(self.cihaz).eval()

    def _durum(self, girdi: dict):
        from diffusers.modular_pipelines.modular_pipeline import PipelineState
        durum = PipelineState()
        for p in self.hat.blocks.inputs:
            if p.name in girdi:
                durum.set(p.name, girdi[p.name], p.kwargs_type)
            elif p.name is not None and p.default is not None:
                durum.set(p.name, p.default, p.kwargs_type)
        return durum

    def _kodla(self, k: dict, adlar=("text_encoder", "vae_encoder")):
        durum = self._durum({"prompt": k["metin"], "image": k["resim"], "num_frames": k["kare"], "height": k["h"], "width": k["w"], "fps": float(FPS),
                             "add_resolution_template": False, "add_duration_template": False, "generator": self._uretec(0)})
        for ad in adlar:
            _, durum = self.hat.blocks.sub_blocks[ad](self.hat, durum)
        return durum

    def _uretec(self, tohum: int):
        import torch
        return torch.Generator(self.cihaz).manual_seed(tohum)

    @staticmethod
    def _esi(durum, **degisen):
        """Aynı girdiyle yeni bir çizim: aslına dokunulmaz, klip başka tohumla bir daha çizilebilir."""
        import copy
        yeni = copy.copy(durum)
        yeni.values = {**durum.values, **degisen}
        return yeni

    def hazirla(self, klipler: list[dict]) -> None:
        """klipler: {metin, resim (PIL), w, h, kare}. Metin yarımı bir kez koşar, sonra ciz(no) ile her klip istendiği kadar çizilir."""
        import torch
        with torch.no_grad():
            self.klipler, self.kodlu = klipler, [self._kodla(k) for k in klipler]
            self.yarim.ag._run_decoder_stack = self.yarim._dinle
            for d in self.kodlu:
                self._dinlet(self.hat.blocks.sub_blocks["denoise"], d)
            self.yarim.metni_isle()
        self._birak()

    def ciz(self, istekler: list[tuple], anlat=lambda yazi: None) -> list:
        """istekler: (klip no, tohum, ilk kare ya da None). Kare verilirse hazirla'daki yerine o konur: süren klip, öncekinin son karesinden başlar.
        Çizen yarım yalnız bu iş sürerken karttadır. Döner: coz'un açacağı çizimler."""
        import torch
        with torch.no_grad():
            durumlar = [self._esi(self.kodlu[n] if resim is None else self._kodla({**self.klipler[n], "resim": resim}), generator=self._uretec(tohum))
                        for n, tohum, resim in istekler]
            self._birak()
            bas = time.time()
            try:
                self.yarim.cizeni_yukle()
                anlat(f"çizen yarım kartta ({time.time() - bas:.0f} sn)" + (f", {len(self.yarim.akan)} katı akıyor" if self.yarim.akan else ""))
                for sira, (n, _, _) in enumerate(istekler):
                    self.yarim.klip, bas = n, time.time()
                    _, d = self.hat.blocks.sub_blocks["denoise"](self.hat, durumlar[sira])
                    durumlar[sira] = d.get("latents")
                    anlat(f"klip {n + 1}/{len(self.klipler)} çizildi ({time.time() - bas:.0f} sn)")
            finally:
                self.yarim.cizeni_birak()
                self._birak()
        return [self._esi(self.kodlu[n], latents=g, output_type="pt") for (n, _, _), g in zip(istekler, durumlar)]

    def coz(self, durum):
        """Çizimin (T, H, W, 3) uint8 RGB kareleri."""
        import torch
        with torch.no_grad():
            _, d = self.hat.blocks.sub_blocks["decode"](self.hat, durum)
            c = (d.get("videos").float().permute(0, 2, 3, 1) * 255).round().clamp(0, 255).byte().cpu().numpy()
        self._birak()
        return c

    def _birak(self) -> None:
        import gc

        import torch
        gc.collect()
        if self.cihaz != "cpu":
            torch.cuda.empty_cache()

    def _dinlet(self, adim, durum) -> None:
        """Çizimi metin yarımının girdisine kadar koşar. Kendi kopyasında: rastgelelik üreteci ilerlerse asıl çizimin gürültüsü değişirdi."""
        from diffusers.utils import logging
        gunluk = logging.get_logger("diffusers.modular_pipelines.modular_pipeline")
        gunluk.disabled = True                              # kesme beklenen bir hata, dökümü günlüğü doldurmasın
        try:
            adim(self.hat, self._esi(durum, generator=self._uretec(0)))
        except _Dinlendi:
            return
        finally:
            gunluk.disabled = False
        raise RuntimeError("metin yarımının girdisi alınamadı")


# --- üretim ---
def _karti_bekle(gb: float, en_cok: float = 120) -> None:
    import torch
    bas = time.time()
    if torch.cuda.mem_get_info()[1] / 1e9 < gb:         # A40: çizen yarımın bir kısmı akar (IkiYarim._kalanlar)
        gb = DAR_GB
    while (bos := torch.cuda.mem_get_info()[0] / 1e9) < gb:
        if time.time() - bas > en_cok:
            raise RuntimeError(f"kartta {bos:.0f} GB boş, {gb} GB gerekli")
        time.sleep(1)


def _gozu_birak() -> None:
    """Klibe bakan gören model (otonom_klip_goz) kartta 9 GB tutar, çizen yarımla birlikte sığmaz. Kapatılır; sıradaki soruda kendiliğinden açılır."""
    import otonom_klip_goz
    goz = otonom_klip_goz._GOZ
    if goz.surec:
        goz.surec.kill()
        goz.surec.wait()
        goz.surec = None


def ciz(isler: list[dict], hat, karti_bekle=lambda: None, yer_bekle=_karti_bekle) -> str:
    """Eksik parçaları çizer (otonom_kandinsky.isler_yap'ın listesi); bitmiş parça atlanır. Karesi hazır olan bütün parçalar birlikte çizilir, sonra tek
    tek açılıp denetlenir; bir öncekinin son karesinden süren parça sıradaki tura kalır. Kusurlu klip başka tohumla bir kez daha çizilir
    (otonom_klip_denetimi). karti_bekle: aynı kartta okunan sesin bitmesi. Döner: süre özeti."""
    import otonom_klip_denetimi
    import otonom_render as render
    from PIL import Image

    eksik = [i for i in isler if not os.path.isfile(i["yol"])]
    if not eksik:
        return "bütün parçalar hazırdı"
    bas = time.time()

    def anlat(yazi: str) -> None:
        import torch
        tepe = f", tepe {torch.cuda.max_memory_allocated() / 1e9:.0f} GB" if torch.cuda.is_available() else ""
        print(f"[cosmos] {time.time() - bas:.0f} sn: {yazi}{tepe}", flush=True)

    def kare(i: dict) -> str:
        return i["kare"] or isler[isler.index(i) - 1]["yol"] + ".son.png"

    def resim(yol: str):
        with Image.open(yol) as r:
            return r.convert("RGB")
    ilk = resim(kare(eksik[0]))
    w, h = (UZUN, KISA) if ilk.width > ilk.height else (KISA, UZUN)

    def girdi(i: dict, metin: str) -> dict:
        return {"metin": metin_yap(metin, w, h), "resim": resim(i["kare"]) if i["kare"] else ilk, "w": w, "h": h, "kare": KARE}

    # Kameraya bakılan klibin ikinci çizimi, bakacağı yer yazılmış metinle yapılır: o metin de şimdi işlenir, listenin sonunda durur
    duzelten = getattr(otonom_klip_denetimi, "bakisli_metin", lambda metin: metin)
    duzgun = [(n, duzelten(i["metin"])) for n, i in enumerate(eksik) if duzelten(i["metin"]) != i["metin"]]
    hat.hazirla([girdi(i, i["metin"]) for i in eksik] + [girdi(eksik[n], m) for n, m in duzgun])
    ikinci = {(n, m): len(eksik) + k for k, (n, m) in enumerate(duzgun)}
    metin_sn, t = time.time() - bas, time.time()
    anlat("metinler hazır")
    karti_bekle()
    bekleme, kalan, tur, cizim, sureler = time.time() - t, list(enumerate(eksik)), 0, [], []
    denetim = otonom_klip_denetimi.Denetim(lambda yazi: render.ilerleme_bildir(f"1/2 Görüntü: {yazi}"), len(isler))

    def cizdir(istekler: list[tuple]) -> list:
        _gozu_birak()
        yer_bekle(CIZEN_GB)
        cizim.extend(istekler)
        t = time.time()
        sonuc = hat.ciz(istekler, anlat)
        sureler.append(time.time() - t)
        return sonuc
    with ThreadPoolExecutor(1) as yazici:       # dosya yazımı arkada, sıra ve içerik aynı; çizim düşerse bitmiş parça yine yazılır, kaldığı yerden sürülür
        yazilan: list = []
        while kalan:
            simdi = [(n, i) for n, i in kalan if i["kare"] or os.path.isfile(kare(i))]
            if not simdi:
                raise RuntimeError("süren parçanın başlayacağı kare yok")
            tur += 1
            render.ilerleme_bildir(f"1/2 Görüntü: {len(simdi)} parça birlikte çiziliyor")
            kareler = {n: None if i["kare"] else resim(kare(i)) for n, i in simdi}
            cizilen = dict(zip(kareler, cizdir([(n, i["tohum"], kareler[n]) for n, i in simdi])))
            for n, i in simdi:
                no = isler.index(i) + 1

                def klip(tohum, n=n, i=i, metin=None):
                    c = hat.coz(cizilen.pop(n) if tohum == i["tohum"] and n in cizilen else cizdir([(ikinci.get((n, metin), n), tohum, kareler[n])])[0])
                    if len(c) != KARE:
                        raise RuntimeError(f"{KARE} kare beklenirken {len(c)} kare üretildi")
                    return c, None
                c, _ = denetim.en_iyi(klip, i["tohum"], f"parça {no}/{len(isler)}", i.get("sirttan", False), i["metin"], son=i.get("bitis"))
                for y in yazilan:               # yazım hatası yutulmaz
                    y.result()
                Image.fromarray(c[-1]).save(i["yol"] + ".son.png")
                yazilan = [yazici.submit(render.video_yaz, c[:-1], i["yol"], FPS)]
                anlat(f"parça {no}/{len(isler)} tamam")
                render.ilerleme_bildir(f"1/2 Görüntü: parça {no}/{len(isler)} bitti")
            kalan = [x for x in kalan if x not in simdi]
        for y in yazilan:
            y.result()
    for yazi in filter(None, [*denetim.notlar, denetim.ozet()]):
        print("[klip_denetimi] NOT:", yazi, flush=True)
    akan = f", {len(hat.yarim.akan)} katman akıyor ({hat.yarim.bekleme:.0f}s beklendi)" if hat.yarim.akan else ""
    return f"metinler={metin_sn:.0f}s sesi bekleme={bekleme:.0f}s üretim={time.time() - bas - metin_sn - bekleme:.0f}s çizim={sum(sureler):.0f}s, {len(cizim)} çizim, {tur} tur{akan}"


def program(liste: str, ses_bitti: str, basla: str = "") -> str:
    """Modeli açar, basla verildiyse işini bekler (otonom_kandinsky.Erken), çizer. O sırada ağırlıklar belleğe okunur."""
    bas = time.time()
    hat = Hat(_yer(), CIHAZ)
    okuyan = threading.Thread(target=hat.yarim.onden_oku, args=(max(0, kandinsky.pod_bellegi() - BELLEK_KALSIN),), daemon=True)
    okuyan.start()
    print(f"[cosmos] model açıldı: {time.time() - bas:.0f} sn", flush=True)
    if basla and (neden := kandinsky.isi_bekle(liste, basla)):
        return neden
    return ciz(json.loads(Path(liste).read_text(encoding="utf-8")), hat, lambda: kandinsky.sesi_bekle(ses_bitti))


def sina(hat=None, kare: int = 49) -> int:
    """İnen ağırlıkları ve ortamı, pahalı kart açılmadan, üretimin koduyla dener: yarım kalan denemenin sahnesinden, yoksa düz bir resimden iki saniyelik bir klip çizer. Çizen yarım kat
    kat karttan geçtiği için A40 yeter. Kareler DENEY/sina.jpg'ye yan yana yazılır. 0: klibin ilk karesi verilen kareye benziyor."""
    import numpy as np
    from PIL import Image
    if not _indi():
        print("[cosmos] sınanamadı: ağırlıklar inmemiş", flush=True)
        return 1
    bas, liste = time.time(), Path(DENEY, "son", "deneme.json")
    hat = hat or Hat(_yer(), CIHAZ)
    print(f"[cosmos] model açıldı: {time.time() - bas:.0f} sn", flush=True)
    if liste.is_file():
        sahne = json.loads(liste.read_text(encoding="utf-8"))[0]
        metin, resim = sahne["metin"], Image.open(sahne["kare"]).convert("RGB")
    else:
        metin, resim = "A wooden boat floats on calm water at dawn. Static camera.", Image.linear_gradient("L").resize((KISA, UZUN)).convert("RGB")
    w, h = (UZUN, KISA) if resim.width > resim.height else (KISA, UZUN)
    hat.hazirla([{"metin": metin_yap(metin, w, h, kare), "resim": resim, "w": w, "h": h, "kare": kare}])
    print(f"[cosmos] metin yarımı koştu: {time.time() - bas:.0f} sn", flush=True)
    (cizim,) = hat.ciz([(0, 7, None)], lambda yazi: print(f"[cosmos] {time.time() - bas:.0f} sn: {yazi}", flush=True))
    c = hat.coz(cizim)
    kucuk = lambda r: np.asarray(r.convert("L").resize((90, 90)), dtype=np.float32).ravel()  # noqa: E731
    benzer = float(np.corrcoef(kucuk(resim), kucuk(Image.fromarray(c[0])))[0, 1])
    os.makedirs(DENEY, exist_ok=True)
    Image.fromarray(np.concatenate([c[round(x * (len(c) - 1))][::2, ::2] for x in (0, 1 / 3, 2 / 3, 1)], 1)).save(os.path.join(DENEY, "sina.jpg"), quality=88)
    tamam = len(c) == kare and benzer > .9
    print(f"[cosmos] SINAMA {'geçti' if tamam else 'GEÇMEDİ'}: {len(c)} kare, ilk kare verilene {benzer:.2f} benziyor, {time.time() - bas:.0f} sn", flush=True)
    return 0 if tamam else 1


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("adim", help="indir, sina, ciz, sil ya da biten deneme videosunun iş numarası")
    p.add_argument("--isler")
    p.add_argument("--ses-bitti", default="")
    p.add_argument("--basla", default="")
    a = p.parse_args()
    if a.adim == "indir":
        neden = indir()
        print(f"[cosmos] {'inmedi: ' + neden if neden else 'ağırlıklar hazır'}", flush=True)
        return YER_YOK if neden.startswith("diskte yer yok") else 1 if neden else 0
    if a.adim == "sina":
        return sina()
    if a.adim == "sil":
        return sil()
    if a.adim != "ciz":
        return kur(a.adim)
    print("[cosmos] ÖZET:", program(a.isler, a.ses_bitti, a.basla), flush=True)
    return 0


if __name__ == "__main__":
    # Bu klasörlerdeki adlar (tts, renk...) modelin kitaplıklarını gölgelemesin: aramada sona alınır
    sys.path += [sys.path.pop(0), sys.path.pop(0)]
    sys.exit(main())
