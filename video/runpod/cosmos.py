#!/usr/bin/env python3
"""Cosmos3-Super-Image2Video-4Step (NVIDIA, OpenMDW-1.1): 64 milyar ağırlıklı video modeli, tek H100'de ve küçültülmeden.

Yayıncı 4-8 kart ister (128 GB). Ama ağ iki yarımdır: metni okuyan yarım görüntüye hiç bakmaz (nedensel, yalnız kendine bakar) ve bütün
adımlarda aynı sonucu verir; çizen yarım ondan yalnız anahtar ve değerleri okur. Bu yüzden önce metin yarımı kat kat karttan geçirilir ve
çıkardığı saklanır, sonra yalnız çizen yarım (62 GB) kartta durur. Sonuç modelin kendi hattıyla bire bir aynıdır (tests/test_cosmos.py).

Şimdilik yalnız yan yana deneme içindir, video bununla çizilmez: ekibin deneme videosunun kareleri ve Kandinsky klipleri saklanır (sakla), video
yayına ve arşive gidince daemon aynı podda "python3 cosmos.py <iş no>" koşar: aynı klipleri Cosmos3 de çizer, bir kez. Her an öldürülebilir: yarım
indirme kaldığı yerden sürer, çizim sonraki denemede baştan yapılır. Bütün koşuların toplamı 60 dakikayı geçmez, aynı adım art arda iki kez düşerse
bir daha denenmez. MERT_COSMOS=0 kapatır.
  indir                                      ağırlıklar (129 GB, bir kez). Ağ diskine sığmazsa yalnız küçük dosyalar iner, iki yarım çizerken internetten doğrudan karta okunur
  ciz --klasor k [--boy 480x832,720x1280]    klasördeki isler.json'dan klipleri çizer, arşive bırakır
  sil                                        ağırlıkları diskten siler; kendiliğinden koşmaz (VAZGECILDI)
İlk ikisi Kandinsky'nin ortamında koşar (otonom_kandinsky.DIZIN), oraya hiçbir şey kurmaz.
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
GEREKLI = ["*.json", "text_tokenizer/*", "transformer/*", "vae/*", "scheduler/*"]
KUCUK = [*(x for x in GEREKLI if x != "transformer/*"), "transformer/*.json"]
YER_GB, KUCUK_GB = 190, 10      # ağırlıklar 129,4 GB; ağ diskinde üretime 60 GB kalsın. İki yarım dışındakiler 1,5 GB
AG_GB, AKAN, LOKMA = 126, 32, 16 << 20      # iki yarımın boyu; internetten birlikte okunan parça ve parça boyu (8'le saniyede 196, 32'yle 338 MB, 31 Aralık)
UC = "https://huggingface.co"
AKIS_CIZIM_SN = 540             # ağırlık internetten okunurken çizime ve açılmaya kalan pay
KART_GB = 78                    # çizen yarım 62 GB, 720p çizimin kendisi ~10 GB
KARE, FPS, CIHAZ = 121, 24, "cuda"         # Kandinsky ile aynı uzunluk
IZGARA = 16
OKUYAN = 8                      # ağ diskinden birlikte okunan parça
DENEY = "/workspace/deney/cosmos"
CIKTI = os.environ.get("MERT_OUT_DIR", "/workspace/outputs")
BOYLAR, EN_COK = "480x832,720x1280", 4      # yayıncı 480p'yi önerir, 720p'yi de kabul eder; denenen klip
SURE_SN, CIZIM_SN = 2340, 1200  # daemon 40 dakikada öldürür; çizime en az 20 dakika kalmadıysa başlanmaz, sonraki denemede yalnız çizilir
TAVAN_SN, NABIZ_SN = 3600, 20   # bütün denemelerin toplamı en çok bir saat: Mert'e sorulan 5 doların altında
VAZGECILDI = False              # Cosmos seçilmezse True yapılır: sonraki denemede daemon'un çağrısı 129 GB'ı siler (poda elle girilmez)

_METIN = re.compile(r"\.(?:self_attn\.(?:to_q|to_k|to_v|to_out|norm_q|norm_k|k_norm_und_for_gen)|mlp|input_layernorm|post_attention_layernorm)\.")


def _isaret() -> str:
    return os.path.join(EV, ".cosmos_hazir")


def _indi() -> bool:
    try:
        return Path(_isaret()).read_text(encoding="utf-8").strip() == SURUM
    except OSError:
        return False


def _depo() -> str:
    return os.path.join(EV, "hub", "models--" + MODEL.replace("/", "--"))


def _yer() -> str:
    return os.path.join(_depo(), "snapshots", SURUM)


def indir() -> str:
    """Ağırlıkları bir kez indirir; diske sığmıyorsa yalnız küçük dosyaları. Döner: "" ya da neden inmediği."""
    if _indi():
        return ""
    os.makedirs(EV, exist_ok=True)
    bos = shutil.disk_usage(EV).free / 1e9
    yarim = glob.glob(os.path.join(_depo(), "blobs", "*"))
    from huggingface_hub import snapshot_download

    if bos < YER_GB - sum(map(os.path.getsize, yarim)) / 1e9:
        if bos < KUCUK_GB:
            return f"diskte yer yok: {bos:.0f} GB boş"
        snapshot_download(MODEL, revision=SURUM, allow_patterns=KUCUK, max_workers=OKUYAN)
        print(f"[cosmos] diskte {bos:.0f} GB boş, {YER_GB} GB gerekli: iki yarım çizerken internetten okunacak", flush=True)
        return ""
    bas, yer = time.time(), Path(snapshot_download(MODEL, revision=SURUM, allow_patterns=GEREKLI, max_workers=OKUYAN))

    def bozuk(dosya: Path) -> bool:             # büyük dosyanın önbellekteki adı kendi sha256 özetidir
        with open(dosya.resolve(), "rb") as f:
            return hashlib.file_digest(f, "sha256").hexdigest() != dosya.resolve().name
    buyuk = [d for d in yer.rglob("*") if d.is_file() and re.fullmatch(r"[0-9a-f]{64}", d.resolve().name)]
    with ThreadPoolExecutor(OKUYAN) as havuz:
        for dosya, kotu in zip(buyuk, list(havuz.map(bozuk, buyuk))):
            if kotu:
                dosya.resolve().unlink()
                dosya.unlink(missing_ok=True)
                return f"inen {dosya.name} bozuk, silindi"
    print(f"[cosmos] {sum(d.stat().st_size for d in buyuk) / 1e9:.1f} GB {time.time() - bas:.0f} saniyede indi, önce diskte {bos:.0f} GB boştu", flush=True)
    Path(_isaret()).write_text(SURUM, encoding="utf-8")
    return ""


def acik() -> bool:
    return os.environ.get("MERT_COSMOS", "1") != "0" and not os.path.exists(os.path.join(DENEY, "bitti"))


def sakla(isler: list[dict]) -> None:
    """Son videonun iş listesi, ilk kareleri ve Kandinsky klipleri yan yana deneme için ayrılır (klipler video bitince silinir). Hata videoyu düşürmez."""
    if not acik():
        return
    try:
        yer = Path(DENEY, "son")
        shutil.rmtree(yer, ignore_errors=True)
        yer.mkdir(parents=True)
        yeni = []
        for n, i in enumerate([i for i in isler if i.get("kare") and not i.get("ses")][:EN_COK]):       # konuşan klibi başka model çizdi
            kare, klip = yer / f"{n:02d}{Path(i['kare']).suffix}", yer / f"kandinsky_{n:02d}.mp4"
            shutil.copyfile(i["kare"], kare)
            shutil.copyfile(i["yol"], klip)
            yeni.append({"metin": i["metin"], "kare": str(kare), "tohum": i["tohum"], "klip": str(klip)})
        (yer / "isler.json").write_text(json.dumps(yeni), encoding="utf-8")
    except (OSError, KeyError, TypeError) as exc:
        print(f"[cosmos] deneme klipleri ayrılamadı: {type(exc).__name__}: {exc}", flush=True)


def _komut(*ek: str) -> list[str]:
    return [kandinsky.python(), os.path.abspath(__file__), *ek]


def _kos(komut: list[str], sure: float, ortam: dict) -> int:
    """Aynı süreç grubunda koşar: daemon bu programı öldürünce o da ölür, kart boşalır."""
    try:
        return subprocess.run(komut, stdin=subprocess.DEVNULL, env={**os.environ, "PYTHONUNBUFFERED": "1", **ortam}, timeout=sure).returncode
    except (OSError, subprocess.TimeoutExpired) as exc:
        print(f"[cosmos] {type(exc).__name__}: {komut[2]} ({sure:.0f} sn)", flush=True)
        return 1


def _sayac() -> dict:
    """Şimdiye kadarki koşular: toplam süre, son düşen adım ve art arda kaç kez düştüğü."""
    try:
        return {"sn": 0.0, "adim": "", "dusen": 0, **json.loads(Path(DENEY, "sure").read_text(encoding="utf-8"))}
    except FileNotFoundError:
        return {"sn": 0.0, "adim": "", "dusen": 0}
    except (OSError, ValueError):
        return {"sn": TAVAN_SN, "adim": "", "dusen": 0}         # ne harcandığı bilinmiyorsa harcanmaz


def _sayaci_yaz(sayac: dict) -> None:
    yol = Path(DENEY, "sure")
    yol.with_suffix(".yeni").write_text(json.dumps(sayac), encoding="utf-8")
    os.replace(yol.with_suffix(".yeni"), yol)


def _bitir(neden: str) -> None:
    Path(DENEY, "bitti").write_text(neden, encoding="utf-8")
    print(f"[cosmos] yan yana deneme kapandı: {neden}", flush=True)


def sil() -> int:
    """Ağırlıkları ve ayrılan klipleri siler, denemeyi kapatır."""
    os.makedirs(DENEY, exist_ok=True)
    gb = sum(y.stat().st_size for y in Path(_depo(), "blobs").glob("*")) / 1e9
    Path(_isaret()).unlink(missing_ok=True)
    shutil.rmtree(_depo(), ignore_errors=True)
    shutil.rmtree(os.path.join(DENEY, "son"), ignore_errors=True)
    _bitir(f"Cosmos seçilmedi, {gb:.0f} GB silindi")
    return 0


def _diskte_ne_var(kok: str = "/workspace", sure: float = 600) -> None:
    """Ağ diskini neyin doldurduğu günlüğe yazılır: Cosmos seçilirse yer açmak için hangi ağırlığın artık kullanılmadığına bakılacak."""
    with contextlib.suppress(OSError):
        try:
            yazi = subprocess.run(["du", "-xBG", "-d3", "-t5G", kok], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=sure).stdout
        except subprocess.TimeoutExpired as exc:
            yazi = exc.stdout or b""
        satir = sorted((x.split("\t") for x in yazi.decode(errors="replace").splitlines() if "\t" in x), key=lambda x: -int(x[0].rstrip("G")))
        print("[disk] " + " | ".join(f"{b} {y.removeprefix(kok).lstrip('/') or 'toplam'}" for b, y in satir[:40]), flush=True)


def yan_yana(is_no: str, kos=_kos) -> int:
    """Son deneme videosunun kareleri ve metinleriyle Cosmos3 de çizer. Yazdığı her satır işin günlüğüyle arşive gider."""
    if VAZGECILDI:
        return sil() if os.path.exists(_depo()) else 0
    yer = os.path.join(DENEY, "son")
    if not acik() or not os.path.exists(os.path.join(yer, "isler.json")) or not os.path.exists(kandinsky.python()):
        return 0
    sayac, bas = _sayac(), time.monotonic()
    sinir = min(SURE_SN, TAVAN_SN - sayac["sn"])
    if sinir <= CIZIM_SN + 60:
        _bitir(f"şimdiye kadar {sayac['sn'] / 60:.0f} dakika harcandı, tavan {TAVAN_SN // 60}")
        return 0
    print(f"[cosmos] yan yana deneme, iş {is_no}, önceki koşular {sayac['sn'] / 60:.0f} dakika", flush=True)
    dur, gecen = threading.Event(), lambda: time.monotonic() - bas
    kalan = lambda: sinir - gecen()  # noqa: E731
    _sayaci_yaz({**sayac, "sn": sayac["sn"] + NABIZ_SN})        # yazılamıyorsa hiç koşmaz

    def say():                  # daemon SIGKILL ile öldürür: o ana kadarki süre dosyada kalsın
        while not dur.wait(NABIZ_SN):
            with contextlib.suppress(OSError):
                _sayaci_yaz({**sayac, "sn": sayac["sn"] + gecen() + NABIZ_SN})
    sayan = threading.Thread(target=say, daemon=True)
    sayan.start()
    disk = threading.Thread(target=_diskte_ne_var, daemon=True)
    disk.start()
    rc, adim = 0, ""
    try:
        if not _indi():
            adim, rc = "indir", kos(_komut("indir"), sinir, {**ORTAM, "HF_HUB_OFFLINE": "0"})
        if rc == 0 and _indi() and kalan() < CIZIM_SN:
            print(f"[cosmos] ağırlıklar indi, çizime {kalan() / 60:.0f} dakika kaldı: sonraki denemede çizilecek", flush=True)
        elif rc == 0:
            adim, rc = "ciz", kos(_komut("ciz", "--klasor", yer, "--sure", f"{kalan():.0f}"), kalan(), {**ORTAM, "HF_HUB_OFFLINE": "1"})
            if rc == 0:
                _bitir("klipler çizildi")
    finally:
        dur.set()
        sayan.join()
    dusen = 0 if rc == 0 else sayac["dusen"] + 1 if adim == sayac["adim"] else 1
    _sayaci_yaz({"sn": sayac["sn"] + gecen(), "adim": adim if rc else "", "dusen": dusen})
    if dusen >= 2:
        _bitir(f"{adim} adımı art arda {dusen} kez düştü")
    disk.join(60)
    print(f"[cosmos] bu koşu {gecen() / 60:.1f} dakika, rc={rc}", flush=True)
    return rc


# --- ağın iki yarımı ---
_adresler: dict[str, str] = {}
_akis = ThreadPoolExecutor(AKAN)


def _adres(yol: str, yenile: bool) -> str:
    """Diskte olmayan dosyanın imzalı internet adresi; bir saatte eskir."""
    if yenile or yol not in _adresler:
        istek = urllib.request.Request(f"{UC}/{MODEL}/resolve/{SURUM}/{os.path.relpath(yol, _yer())}", headers={"Range": "bytes=0-0"})
        with urllib.request.urlopen(istek, timeout=60) as r:
            _adresler[yol] = r.url
    return _adresler[yol]


def _lokma(yol: str, b: int, hedef) -> None:
    """Dosyanın b'den başlayan parçasını internetten hedefe yazar; kopan bağlantı kaldığı yerden sürer."""
    okunan = 0
    for deneme in range(8):
        try:
            istek = urllib.request.Request(_adres(yol, deneme > 0), headers={"Range": f"bytes={b + okunan}-{b + len(hedef) - 1}"})
            with urllib.request.urlopen(istek, timeout=60) as r:
                if r.status != 206:
                    raise OSError(f"sunucu parça vermedi ({r.status})")
                while n := r.readinto(hedef[okunan:]):
                    okunan += n
            if okunan == len(hedef):
                return
        except OSError as exc:
            if deneme == 7:
                raise RuntimeError(f"{os.path.basename(yol)} internetten okunamadı: {exc}") from exc
        time.sleep(min(2 ** deneme, 20) / 4)
    raise RuntimeError(f"{os.path.basename(yol)} internetten yarım geldi")


def _oku(yol: str, b: int, hedef) -> None:
    """Dosyanın b'den başlayan baytlarını hedefi dolduracak kadar okur: diskte varsa diskten, yoksa internetten birçok bağlantıyla."""
    if not os.path.exists(yol):
        list(_akis.map(lambda x: _lokma(yol, b + x, hedef[x:x + LOKMA]), range(0, len(hedef), LOKMA)))
        return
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


def ag_hizi(yol: str, gb: float = 2) -> float:
    """Dosyanın başını okuyup atar: saniyede kaç GB geliyor?"""
    bas, adet = time.monotonic(), max(int(gb * 1e9 / LOKMA), 1)
    list(_akis.map(lambda i: _lokma(yol, i * LOKMA, memoryview(bytearray(LOKMA))), range(adet)))
    return adet * LOKMA / 1e9 / (time.monotonic() - bas)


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
        self.ag._run_decoder_stack = self._dinle
        self.sozler: list = []                              # klip başına (metin yarımının girdisi, konum kodu)
        self.kasa: list = []                                # klip başına, katman başına (anahtar, değer)
        self.klip = 0
        self._yukle([a for a in self.yerler if not a.startswith("layers.") and a != "lm_head.weight"])

    def _yerler(self) -> dict[str, str]:
        """Ağırlığın adı -> dosyası."""
        dizin = glob.glob(os.path.join(self.klasor, "*.safetensors.index.json"))
        if dizin:
            with open(dizin[0], encoding="utf-8") as f:
                return {a: os.path.join(self.klasor, d) for a, d in json.load(f)["weight_map"].items()}
        return {a: yol for yol in glob.glob(os.path.join(self.klasor, "*.safetensors")) for a in _baslik(yol)[1] if a != "__metadata__"}

    def _yukle(self, adlar) -> None:
        """Adı verilen ağırlıkları diskten karta koyar."""
        import torch

        def oku(a):                 # zaman kodu tam duyarlıkta kalır, modelin kendi hattı da öyle yükler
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

    def cizeni_yukle(self) -> None:
        self._yukle([a for i in range(len(self.ag.layers)) for a in self._katman(i, False)])
        self.ag._run_decoder_stack = self._ciz

    def _ciz(self, metin, goruntu, konum):
        """Hattın asıl geçişleri: metnin anahtar ve değerleri hazır, yalnız çizen yarım koşar."""
        import torch
        from diffusers.models.attention_dispatch import dispatch_attention_fn
        from diffusers.models.transformers.transformer_cosmos3 import _rotate_half

        cos, sin = konum[2].unsqueeze(1), konum[3].unsqueeze(1)
        for kat, (mk, mv) in zip(self.ag.layers, self.kasa[self.klip]):
            d, x = kat.self_attn, kat.input_layernorm_moe_gen(goruntu)
            q = d.norm_added_q(d.add_q_proj(x).view(-1, d.num_attention_heads, d.head_dim))
            k = d.norm_added_k(d.add_k_proj(x).view(-1, d.num_key_value_heads, d.head_dim))
            v = d.add_v_proj(x).view(-1, d.num_key_value_heads, d.head_dim)
            q, k = (z * cos + _rotate_half(z) * sin for z in (q, k))
            y = dispatch_attention_fn(q[None], torch.cat([mk, k])[None], torch.cat([mv, v])[None], is_causal=False, enable_gqa=True)
            goruntu = goruntu + d.to_add_out(y.squeeze(0).flatten(-2, -1))
            goruntu = goruntu + kat.mlp_moe_gen(kat.post_attention_layernorm_moe_gen(goruntu))
        return metin, self.ag.norm_moe_gen(goruntu)         # metnin son hâli hiçbir çıkışta okunmaz

    def kapat(self) -> None:
        self._bosalt([a for a in self.yerler if a != "lm_head.weight"])
        self.kasa = []


# --- hat ---
def metin_yap(metin: str, w: int, h: int, kare: int = KARE) -> str:
    """Kandinsky'ye verilen metin, modelin eğitildiği biçimde: sessiz video, süre ve boy ayrı alanlarda."""
    oran = min(((16, 9), (4, 3), (1, 1), (3, 4), (9, 16)), key=lambda o: abs(o[0] / o[1] - w / h))
    duz = " ".join(re.sub(r"<AUDCAP>.*?<ENDAUDCAP>", " ", metin, flags=re.S).split())
    return json.dumps({"temporal_caption": duz, "duration": f"{round(kare / FPS)}s", "fps": float(FPS), "resolution": {"H": h, "W": w},
                       "aspect_ratio": "%d,%d" % oran}, ensure_ascii=False)


class Hat:
    """Modelin kendi hattı (Cosmos3DistilledModularPipeline), üç aşamada: bütün kliplerin metni ve ilk karesi, çizimleri, görüntüye açılmaları.
    Her aşamada kartta yalnız o aşamanın ağı durur."""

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

    def ciz(self, klipler: list[dict], anlat=lambda yazi: None, yeter=lambda: False):
        """klipler: {metin, resim (PIL), w, h, kare, tohum}. Sırayla her birinin (T, H, W, 3) uint8 RGB karelerini verir. yeter: süre dolmak üzereyse
        kalan klipler çizilmez, çizilenler verilir."""
        import torch
        adimlar, durumlar, gizliler = self.hat.blocks.sub_blocks, [], []
        with torch.no_grad():
            for k in klipler:
                d = self._durum({"prompt": k["metin"], "image": k["resim"], "num_frames": k["kare"], "height": k["h"], "width": k["w"], "fps": float(FPS),
                                 "add_resolution_template": False, "add_duration_template": False,
                                 "generator": torch.Generator(self.cihaz).manual_seed(k["tohum"])})
                for ad in ("text_encoder", "vae_encoder"):
                    _, d = adimlar[ad](self.hat, d)
                durumlar.append(d)
                self._dinlet(adimlar["denoise"], d)
            anlat("metin yarımı")
            self.yarim.metni_isle()
            self._birak()
            anlat("çizen yarım yükleniyor")
            self.yarim.cizeni_yukle()
            for n, d in enumerate(durumlar):
                if n and yeter():
                    anlat(f"süre doluyor, {len(durumlar) - n} klip çizilmedi")
                    break
                self.yarim.klip, bas = n, time.time()
                _, d = adimlar["denoise"](self.hat, d)
                gizliler.append(d.get("latents"))
                anlat(f"klip {n + 1}/{len(klipler)} çizildi ({time.time() - bas:.0f} sn)")
            self.yarim.kapat()
            self._birak()
            for d, g in zip(durumlar, gizliler):
                d.set("latents", g)
                d.set("output_type", "pt")
                _, d = adimlar["decode"](self.hat, d)
                yield (d.get("videos").float().permute(0, 2, 3, 1) * 255).round().clamp(0, 255).byte().cpu().numpy()

    def _birak(self) -> None:
        import gc

        import torch
        gc.collect()
        if self.cihaz != "cpu":
            torch.cuda.empty_cache()

    def _dinlet(self, adim, durum) -> None:
        """Çizimi metin yarımının girdisine kadar koşar. Kendi kopyasında: rastgelelik üreteci ilerlerse asıl çizimin gürültüsü değişirdi."""
        import copy

        import torch
        from diffusers.utils import logging
        yeni = copy.copy(durum)
        yeni.values = {**durum.values, "generator": torch.Generator(self.cihaz).manual_seed(0)}
        gunluk = logging.get_logger("diffusers.modular_pipelines.modular_pipeline")
        gunluk.disabled = True                              # kesme beklenen bir hata, dökümü günlüğü doldurmasın
        try:
            adim(self.hat, yeni)
        except _Dinlendi:
            return
        finally:
            gunluk.disabled = False
        raise RuntimeError("metin yarımının girdisi alınamadı")


def _birlestir(yollar: list[str], cikti: str) -> None:
    """Klipler art arda, kendi pikselleriyle ve gözle kayıpsız."""
    girdi = [x for y in yollar for x in ("-i", y)]
    subprocess.run(["ffmpeg", "-y", "-v", "error", *girdi, "-filter_complex", "".join(f"[{i}:v]" for i in range(len(yollar))) + f"concat=n={len(yollar)}:v=1:a=0",
                    "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", cikti + ".yarim.mp4"], check=True, timeout=300)
    os.replace(cikti + ".yarim.mp4", cikti)         # arşiv yarım dosyayı almasın


def _karti_bekle(gb: float, en_cok: float = 90) -> None:
    import torch
    bas = time.time()
    while (bos := torch.cuda.mem_get_info()[0] / 1e9) < gb:
        if time.time() - bas > en_cok:
            raise RuntimeError(f"kartta {bos:.0f} GB boş, {gb} GB gerekli")
        time.sleep(3)


def dene(klasor: str, boylar: list[str], sure: float = float("inf")) -> list[str]:
    """Klasördeki isler.json'u her boyda çizer; Kandinsky'ninkiyle birlikte arşiv için birleştirir. Döner: arşive bırakılan dosyalar.
    sure: bu programa kalan süre, sn; ağırlıklar internetten bu sürede gelmeyecekse baştan vazgeçilir."""
    import torch
    from PIL import Image

    basladi = time.monotonic()
    if not glob.glob(os.path.join(_yer(), "transformer", "*.safetensors")):
        hiz = ag_hizi(os.path.join(_yer(), "transformer", "diffusion_pytorch_model-00001-of-00027.safetensors"))
        gerek = AG_GB / hiz + AKIS_CIZIM_SN
        print(f"[cosmos] internetten saniyede {hiz * 1000:.0f} MB geliyor, {gerek / 60:.0f} dakika gerekli, {sure / 60:.0f} dakika var", flush=True)
        if gerek > sure:
            raise RuntimeError("ağ yavaş, ağırlıklar bu denemeye yetişmez")

    import otonom_render as render
    with open(os.path.join(klasor, "isler.json"), encoding="utf-8") as f:
        isler = json.load(f)
    klipler, yollar = [], []
    for boy in boylar:
        w, h = map(int, boy.split("x"))
        for n, i in enumerate(isler):
            resim = Image.open(i["kare"]).convert("RGB")
            en, yukseklik = (h, w) if resim.width > resim.height else (w, h)
            klipler.append({"metin": metin_yap(i["metin"], en, yukseklik), "resim": resim, "w": en, "h": yukseklik, "kare": KARE, "tohum": i["tohum"]})
            yollar.append(os.path.join(klasor, f"cosmos{w}_{n:02d}.mp4"))
    _karti_bekle(KART_GB)
    bas = time.time()

    def anlat(yazi):
        print(f"[cosmos] {time.time() - bas:.0f} sn: {yazi}, tepe {torch.cuda.max_memory_allocated() / 1e9:.0f} GB", flush=True)
    yeter = lambda: time.monotonic() - basladi > sure - 300  # noqa: E731
    for kareler, yol in zip(Hat(_yer(), CIHAZ).ciz(klipler, anlat, yeter), yollar):
        render.video_yaz(kareler[:-1], yol, FPS)
        anlat(os.path.basename(yol))
    # Arşiv yalnız bu ad düzenini alır (arsiv_gonder.bekleyenler)
    bitenler, an = [], int(time.time())
    for ad, grup in (("kandinsky", [i["klip"] for i in isler]), *((f"cosmos{b.split('x')[0]}", [y for y in yollar if f"cosmos{b.split('x')[0]}_" in y and os.path.exists(y)]) for b in boylar)):
        if not grup:
            continue
        bitenler.append(os.path.join(CIKTI, f"otonom_kiyas_{an}_{ad}_720p60.mp4"))
        _birlestir(grup, bitenler[-1])
    return bitenler


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("adim", help="indir, ciz, sil ya da yan yana denemenin iş numarası")
    p.add_argument("--klasor")
    p.add_argument("--boy", default=BOYLAR)
    p.add_argument("--sure", type=float, default=float("inf"))
    a = p.parse_args()
    if a.adim == "indir":
        neden = indir()
        print(f"[cosmos] {'inmedi: ' + neden if neden else 'ağırlıklar hazır'}", flush=True)
        return 1 if neden else 0
    if a.adim == "sil":
        return sil()
    if a.adim != "ciz":
        return yan_yana(a.adim)
    print("ÖZET:", *map(os.path.basename, dene(a.klasor, a.boy.split(","), a.sure)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
