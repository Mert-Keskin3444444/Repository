"""Aynı GPU'da (A40, 48 GB, Ampere sm86) Wan üretimini hızlandıran, birbirinden bağımsız ayarlar.

generate.py ve runpod/app.py ikisi de bunu kullanır. Her ayar tek tek açılıp kapanabilir ki
kıyaslama (benchmark) her birinin kazancını ve kalite etkisini ayrı ölçebilsin.

Ayarlar ve TAHMİNİ etkileri (A40'ta ölçülmedi; kesin sayı kıyaslamadan gelecek):
  yerlesim="gpu"   Dönüştürücü + VAE sürekli GPU'da, UMT5 metin kodlayıcı CPU'da durur ve yalnızca
                   prompt kodlanırken birkaç saniye GPU'ya gelir. Eski enable_model_cpu_offload her
                   videoda 14B ağırlığı (~28 GB) CPU->GPU taşıyordu. Kalite etkisi: yok.
  sage=True        SageAttention 2 (int8 QK + fp16 PV). sm86'da sageattn kendiliğinden Triton çekirdeğini
                   seçer; CUDA çekirdeği ölçümle seçilir (bkz. sage_cekirdegi, runpod/sage_bench.py).
                   720p'de dikkat hesabı sürenin çoğu. Kalite: çok az.
  derle=True       torch.compile (tekrarlanan bloklar). İlk videoda derleme süresi eklenir; derleme
                   önbelleği /workspace'e yazılır, pod yeniden açılınca tekrar derlemez. Kalite: yok.
  fp8=True         Ağırlıklar VRAM'de fp8 saklanır, hesap bf16 yapılır (A40'ta fp8 çekirdeği yok:
                   HIZ KAZANDIRMAZ, hafif yavaşlatabilir). Sadece bellek için: 720p + uzun video.
  vae="bf16"       Asıl Wan VAE, fp32 yerine bf16 (çözme ~2 kat hızlı tahmin, kalite farkı çok az).
  vae="hizli"      lightx2v LightTAE (lighttaew2_1): çözme saniyeler yerine <1 sn, kalite biraz düşer.
                   Önizleme / prompt denemesi için; son video için "tam" ya da "bf16" önerilir.
  karo=None        VAE karolama: 720p'de açık (bellek), 480p'de kapalı (daha hızlı).
  (Hızlı yükleme için ayrı kopya yok: runpod/bf16_donustur.py'nin tek bf16 kopyası generate.py'de kullanılır.)

Önbellek tipi hızlandırmalar (TeaCache / MagCache / FirstBlockCache) 4 adımlı damıtılmış (turbo) modda
bilerek YOK: atlanacak adım kalmıyor, tek adım atlamak bile %25 hesabı ve görünür kaliteyi götürür.
Turbo mod 4 adımda (ONBELLEK_MIN_ADIM altında) önbellek açılmaz. Çok adımlı modlarda:
  sinema (20 adım + CFG 5)  First Block Cache varsayılan AÇIK, dengeli eşik SINEMA_ONBELLEK_ESIGI (0.05):
                   yalnız ardışık adımlarda ilk blok çıktısı %5'ten az değişirse kalan bloklar atlanır.
  LoRA'sız 50 adım  varsayılan KAPALI.
  HIZ_ONBELLEK=<eşik>  ikisini de ezer (ör. 0.08 daha hızlı); HIZ_ONBELLEK=0 hepsini kapatır.
                   Yalnızca adım >= ONBELLEK_MIN_ADIM olan üretimlerde açılır, istek bitince kapanır.
                   Eşik büyüdükçe daha çok adım atlanır (daha hızlı, kalite riski artar).
"""
import contextlib
import os
import sys

import torch

CACHE_DIR = os.environ.get("HIZ_CACHE", "/workspace/cache")
TAE_REPO, TAE_FILE = "lightx2v/Autoencoders", "lighttaew2_1.safetensors"
TAEHV_PY = "https://raw.githubusercontent.com/madebyollin/taehv/main/taehv.py"


def _torch_surum():
    try:
        return tuple(int(x) for x in torch.__version__.split("+")[0].split(".")[:2])
    except (AttributeError, ValueError):
        return (99, 0)


def sdpa_uyumlu():
    """torch < 2.5'te scaled_dot_product_attention 'enable_gqa' argümanını tanımaz; diffusers >= 0.35
    ise _native_attention'da onu koşulsuz geçiriyor -> her üretim TypeError (A40, torch 2.4.1, 6 Ara).
    Wan'da enable_gqa hep False (GQA yok), bu yüzden False'u düşürmek hesabı birebir aynı bırakır.
    True gelirse eski torch'ta karşılığı olmadığı için açık hata verilir."""
    if _torch_surum() >= (2, 5):
        return False
    try:
        import torch.nn.functional as F

        asil = F.scaled_dot_product_attention
    except (ImportError, AttributeError):  # GPU'suz CI'daki sahte torch
        return False
    if getattr(asil, "_enable_gqa_uyumlu", False):
        return False

    def sarmal(*args, enable_gqa=False, **kwargs):
        if enable_gqa:
            raise RuntimeError(f"enable_gqa=True torch {torch.__version__} sürümünde desteklenmiyor (>= 2.5 gerekir)")
        return asil(*args, **kwargs)

    sarmal._enable_gqa_uyumlu = True
    sarmal.__wrapped__ = asil
    F.scaled_dot_product_attention = sarmal
    torch.nn.functional.scaled_dot_product_attention = sarmal
    print(f"[+] torch {torch.__version__}: SDPA enable_gqa uyumluluk katmanı açık")
    return True


sdpa_uyumlu()


def vram_gb():
    return torch.cuda.get_device_properties(0).total_memory / 1024**3 if torch.cuda.is_available() else 0.0


def derleme_onbellegi():
    """torch.compile sonuçlarını kalıcı diske yazar (pod yeniden açılınca tekrar derlemesin).

    sunucu_baslat.sh TORCHINDUCTOR_CACHE_DIR'ı Python başlamadan export eder; bu fonksiyon
    setdefault ile aynı değeri onaylar ve klasörü oluşturur. Yol: /workspace/.cache/torchinductor.
    """
    d = os.environ.get("TORCHINDUCTOR_CACHE_DIR",
                       os.path.join("/workspace/.cache", "torchinductor"))
    if os.path.isdir("/workspace"):
        os.makedirs(d, exist_ok=True)
        os.environ.setdefault("TORCHINDUCTOR_CACHE_DIR", d)
        os.environ.setdefault("TORCHINDUCTOR_FX_GRAPH_CACHE", "1")
        os.environ.setdefault("TORCHINDUCTOR_AUTOGRAD_CACHE", "1")


# ------------------------------------------------------------------ yerleşim
def _parcalar(pipe):
    return [t for t in (getattr(pipe, "transformer", None), getattr(pipe, "transformer_2", None)) if t is not None]


ONBELLEK_MIN_ADIM = 10
SINEMA_ONBELLEK_ESIGI = 0.05  # sinema modunda First Block Cache (HIZ_ONBELLEK verilmemişse)


def onbellek_esigi(varsayilan=None):
    """HIZ_ONBELLEK ortam değişkeninden First Block Cache eşiği. 0 / off / geçersiz -> None (kapalı).
    Değişken hiç verilmemişse (boş) `varsayilan` döner: sinema modu kendi dengeli eşiğini verir,
    HIZ_ONBELLEK=0 ile pod'da kapatılabilir."""
    deger = os.environ.get("HIZ_ONBELLEK", "").strip().lower()
    if deger == "":
        return varsayilan if varsayilan and varsayilan > 0 else None
    if deger in ("0", "off", "kapali", "kapalı"):
        return None
    try:
        esik = float(deger)
    except ValueError:
        print(f"[!] HIZ_ONBELLEK={deger!r} sayı değil; önbellek kapalı.")
        return None
    return esik if esik > 0 else None


def adim_onbellegi_ac(pipe, adim, esik=None):
    """Çok adımlı üretimde dönüştürücülere First Block Cache takar. Döner: açılan dönüştürücüler
    (adim_onbellegi_kapat'a verilir). Turbo (adim < ONBELLEK_MIN_ADIM) ya da eşik yoksa boş liste."""
    esik = onbellek_esigi() if esik is None else esik
    if not esik or adim < ONBELLEK_MIN_ADIM:
        return []
    try:
        from diffusers.hooks import FirstBlockCacheConfig
    except ImportError as e:
        print(f"[!] First Block Cache bu diffusers sürümünde yok ({e}); önbelleksiz devam.")
        return []
    acik = []
    for t in _parcalar(pipe):
        try:
            t.enable_cache(FirstBlockCacheConfig(threshold=esik))
            acik.append(t)
        except Exception as e:
            print(f"[!] First Block Cache açılamadı ({e}); bu dönüştürücü önbelleksiz.")
    if acik:
        print(f"[+] First Block Cache açık: eşik {esik}, {adim} adım, {len(acik)} dönüştürücü")
    return acik


def adim_onbellegi_kapat(acik):
    """adim_onbellegi_ac'ın taktığı önbelleği söker: sonraki (turbo) istek önbelleksiz çalışmalı."""
    for t in acik:
        with contextlib.suppress(Exception):
            t.disable_cache()


def yerlestir(pipe, yerlesim="offload", fp8=False):
    """yerlesim: "gpu" | "offload" | "auto" (>= 40 GB ise gpu). Döner: kullanılan yerleşim."""
    if yerlesim == "auto":
        yerlesim = "gpu" if vram_gb() >= 40 else "offload"
    if fp8:
        for t in _parcalar(pipe):
            try:
                # Bellek kazancı için; normalizasyon/gömme katmanları diffusers'ın varsayılanıyla bf16 kalır.
                t.enable_layerwise_casting(storage_dtype=torch.float8_e4m3fn, compute_dtype=torch.bfloat16)
                print("[+] fp8 ağırlık saklama açık (yalnızca bellek kazancı)")
            except Exception as e:
                print(f"[!] fp8 saklama açılamadı ({e})")
    if yerlesim == "offload":
        pipe.enable_model_cpu_offload()
        pipe._metin_mekik = False
        return "offload"
    for ad in ("transformer", "transformer_2", "vae", "image_encoder"):
        m = getattr(pipe, ad, None)
        if m is not None:
            m.to("cuda")
    te = getattr(pipe, "text_encoder", None)
    if te is not None and vram_gb() >= 64:  # 80 GB kartlarda hepsi sığar, taşımaya gerek yok
        te.to("cuda")
        pipe._metin_mekik = False
        return "gpu"
    if te is not None:
        te.to("cpu")
    pipe._metin_mekik = True
    pipe._metin_onbellek = {}
    # WanPipeline._execution_device falls back to self.device, which returns the device of the
    # first pipeline component. With text_encoder on CPU that would be "cpu", causing latents
    # to be created on CPU while transformer/VAE are on CUDA. Override device on a dynamic
    # subclass so _execution_device always returns "cuda" in this configuration.
    try:
        _cls = type(f"_{type(pipe).__name__}GPUMode", (type(pipe),), {
            "device": property(lambda self: torch.device("cuda")),
        })
        pipe.__class__ = _cls
    except Exception:
        pass
    torch.cuda.empty_cache()
    print(f"[+] Yerleşim: dönüştürücü + VAE GPU'da, metin kodlayıcı gerektiğinde GPU'ya gelir "
          f"(şu an {torch.cuda.memory_allocated() / 1024**3:.1f} GB dolu)")
    return "gpu"


def metin_kodla(pipe, prompt, negative, cfg_var, max_len=512):
    """yerlesim="gpu" iken pipe(...)'a verilecek prompt_embeds sözlüğünü döndürür.
    Metin kodlayıcı birkaç saniyeliğine GPU'ya taşınır, iş bitince CPU'ya döner. Aynı prompt önbellekten gelir."""
    if not getattr(pipe, "_metin_mekik", False):
        return {"prompt": prompt, "negative_prompt": negative}
    anahtar = (prompt, negative if cfg_var else None, max_len)
    hazir = pipe._metin_onbellek.get(anahtar)
    if hazir is None:
        te = pipe.text_encoder
        te.to("cuda")
        try:
            with torch.no_grad():
                pe, ne = pipe.encode_prompt(prompt=prompt, negative_prompt=negative if cfg_var else None,
                                            do_classifier_free_guidance=cfg_var, max_sequence_length=max_len,
                                            device=torch.device("cuda"))
        finally:
            te.to("cpu")
            torch.cuda.empty_cache()
        hazir = {"prompt_embeds": pe}
        if cfg_var:
            hazir["negative_prompt_embeds"] = ne
        if len(pipe._metin_onbellek) > 16:
            pipe._metin_onbellek.clear()
        pipe._metin_onbellek[anahtar] = hazir
    if getattr(pipe, "_nag_kurulu", False) and not cfg_var and negative:
        ne = _nag_negatif_kodla(pipe, negative, max_len)
        _nag_yukle(pipe, ne)
    elif getattr(pipe, "_nag_kurulu", False):
        _nag_temizle(pipe)
        if not cfg_var:
            print("[!] NAG açık ama negatif prompt boş: bu istekte NAG UYGULANMIYOR (CFG=1'de negatif başka yolla etki etmez)")

    return dict(hazir)


# ------------------------------------------------------------------ NAG (Normalized Attention Guidance)
# CFG-free negatif prompt: dikkat çıktısı uzayında rehberlik.
# Referans (ChenDarYen/Normalized-Attention-Guidance): z_g = s*z_pos - (s-1)*z_neg; L1 oranı r=|z_g|/|z_pos|
# tau'yu aşarsa z_g küçültülür; çıkış = alpha*z_g + (1-alpha)*z_pos. Değerler ölçülmedi, pod A/B'de ayarlanır.
# Turbo'nun CFG=1 kısıtına uygundur çünkü guidance_scale'a dokunmaz.
# NAG_ACIK=1 ile açılır (varsayılan kapalı). sage_ac'dan ÖNCE kurulmalıdır.

NAG_ALPHA = float(os.environ.get("NAG_ALPHA", "0.25"))
NAG_SCALE = float(os.environ.get("NAG_SCALE", "5.0"))
NAG_TAU = float(os.environ.get("NAG_TAU", "2.5"))


def nag_acik_mi():
    return os.environ.get("NAG_ACIK", "").strip().lower() in ("1", "true", "acik", "açık")


class NAGAttnProcessor:
    """Çapraz dikkat katmanında NAG uygulayan işlemci.

    Sarmaladığı WanAttnProcessor'ı iki kez çağırır: pozitif ve negatif koşullamayla.
    _attention_backend özelliği set_attention_backend ile uyumludur (sage_ac sonrası çalışır).
    _negatif_embeds None iken veya self-attention'da birebir orijinale delege eder (bit-identical).
    """

    _attention_backend = None
    _parallel_config = None

    def __init__(self, asil, alpha=NAG_ALPHA):
        self._asil = asil
        self.alpha = alpha
        self._negatif_embeds = None

    def __call__(self, attn, hidden_states, encoder_hidden_states=None,
                 attention_mask=None, rotary_emb=None):
        self._asil._attention_backend = self._attention_backend
        self._asil._parallel_config = self._parallel_config

        if encoder_hidden_states is None or self._negatif_embeds is None:
            return self._asil(attn, hidden_states, encoder_hidden_states,
                              attention_mask, rotary_emb)

        z_pos = self._asil(attn, hidden_states, encoder_hidden_states,
                           attention_mask, rotary_emb)
        z_neg = self._asil(attn, hidden_states, self._negatif_embeds,
                           attention_mask, rotary_emb)

        z_g = z_pos * NAG_SCALE - z_neg * (NAG_SCALE - 1.0)
        oran = z_g.abs().sum(-1, keepdim=True) / z_pos.abs().sum(-1, keepdim=True).clamp(min=1e-8)
        z_g = z_g * (oran.clamp(max=NAG_TAU) / oran.clamp(min=1e-8))
        return z_g * self.alpha + z_pos * (1.0 - self.alpha)


def nag_kur(pipe):
    """NAG işlemcilerini attn2 (çapraz dikkat) katmanlarına takar.
    sage_ac'dan ÖNCE çağrılmalıdır. Dönüş: kuruldu mu."""
    if not nag_acik_mi():
        pipe._nag_kurulu = False
        return False

    alpha = NAG_ALPHA
    say = 0
    for t in _parcalar(pipe):
        if not hasattr(t, "blocks"):
            continue
        for blok in t.blocks:
            attn2 = getattr(blok, "attn2", None)
            if attn2 is None:
                continue
            asil = attn2.processor
            attn2.set_processor(NAGAttnProcessor(asil, alpha=alpha))
            say += 1

    pipe._nag_kurulu = say > 0
    if say:
        print(f"[+] NAG açık: {say} çapraz dikkat katmanına takıldı (alpha={alpha})")
    else:
        raise RuntimeError("NAG_ACIK=1 ama çapraz dikkat (attn2) katmanı bulunamadı; sessizce kapatılmaz")
    return pipe._nag_kurulu


def _nag_islemciler(pipe):
    """Pipe'daki tüm NAGAttnProcessor'ları döndürür."""
    sonuc = []
    for t in _parcalar(pipe):
        if not hasattr(t, "blocks"):
            continue
        for blok in t.blocks:
            attn2 = getattr(blok, "attn2", None)
            if attn2 is not None and isinstance(attn2.processor, NAGAttnProcessor):
                sonuc.append(attn2.processor)
    return sonuc


def _nag_metin_projektoru(pipe):
    """pipe.encode_prompt ham T5 gömmesini (text_embed_dim, örn. 4096) döndürür; ancak
    WanTransformer3DModel.forward() kendi encoder_hidden_states'ini attn2'ye vermeden ÖNCE
    condition_embedder.text_embedder ile dönüştürücünün iç boyutuna (örn. 5120) projekte eder
    (transformer_wan.py: self.text_embedder(encoder_hidden_states)). NAG bu projeksiyonun
    DIŞINDA, doğrudan attn2.processor seviyesinde devreye girdiği için negatif gömme de aynı
    projeksiyondan geçmezse attn.to_k/to_v boyut uyumsuzluğuyla çöker (H4, pod ölçümünde bulundu:
    "mat1 and mat2 shapes cannot be multiplied" — pozitif gömme projekteli, negatif değildi)."""
    t = getattr(pipe, "transformer", None)
    ce = getattr(t, "condition_embedder", None)
    proj = getattr(ce, "text_embedder", None)
    if proj is None:
        raise RuntimeError("NAG_ACIK=1 ama transformer.condition_embedder.text_embedder bulunamadı; "
                            "negatif gömme projekte edilemez")
    return proj


def _nag_negatif_kodla(pipe, negative, max_len=512):
    """Negatif prompt'u kodlar (NAG için, CFG durumundan bağımsız) ve dönüştürücünün metin
    projeksiyonundan geçirir (bkz. _nag_metin_projektoru) — aksi halde attn2'de pozitif/negatif
    gömme boyutu uyuşmaz."""
    te = getattr(pipe, "text_encoder", None)
    if te is None:
        raise RuntimeError("NAG_ACIK=1 ama metin kodlayıcı yok; negatif prompt kodlanamaz")
    mekik = getattr(pipe, "_metin_mekik", False)
    if mekik:
        te.to("cuda")
    try:
        cihaz = torch.device("cuda") if (mekik or torch.cuda.is_available()) else te.device
        with torch.no_grad():
            _, ne = pipe.encode_prompt(
                prompt="", negative_prompt=negative,
                do_classifier_free_guidance=True,
                max_sequence_length=max_len,
                device=cihaz,
            )
            ne = _nag_metin_projektoru(pipe)(ne)
    finally:
        if mekik:
            te.to("cpu")
            torch.cuda.empty_cache()
    return ne


def _nag_yukle(pipe, negatif_embeds):
    """NAG işlemcilerine negatif embeddingleri yükler."""
    for p in _nag_islemciler(pipe):
        p._negatif_embeds = negatif_embeds


def _nag_temizle(pipe):
    """NAG işlemcilerinden negatif embeddingleri kaldırır."""
    for p in _nag_islemciler(pipe):
        p._negatif_embeds = None


@contextlib.contextmanager
def nag_baglam(pipe, negatif_embeds):
    """NAG embedding'lerini yükle → işi yap → temizle."""
    if negatif_embeds is not None:
        _nag_yukle(pipe, negatif_embeds)
    try:
        yield
    finally:
        if negatif_embeds is not None:
            _nag_temizle(pipe)


# ------------------------------------------------------------------ dikkat ve derleme
# Faz C Görev 4: diffusers'ın "sage" arka ucu sageattention.sageattn'ı çağırır; sabitlenen v2.2.0'da
# (eb615cf6, core.py) sm86 dalı sageattn_qk_int8_pv_fp16_TRITON'a gider. Yani A40'ta hiz_kurulum.sh'nin
# 5-15 dk derlediği SageAttention 2 CUDA çekirdeği hiç kullanılmıyordu. Hangisinin A40'ta daha hızlı ve
# doğru olduğu ölçümle seçilir: runpod/sage_bench.py Wan 720p şekliyle (L=75600, 40 kafa, d=128) her
# çekirdeği SDPA'ya karşı süre + doğruluk (kosinüs) ölçer ve SAGE_SECIM'e yazar. Ölçüm yoksa davranış
# eskisi gibi ("sage"). Elle: HIZ_SAGE_CEKIRDEK=sage|triton|cuda|cuda_fp16fp32 (auto: ölçüme göre).
SAGE_SECIM = os.path.join(os.environ.get("HIZ_SAGE_SECIM_DIR", "/workspace/.cache"), "sage_secim.json")
SAGE_CEKIRDEKLERI = {  # ad -> (diffusers arka ucu, sageattn_qk_int8_pv_fp16_cuda pv_accum_dtype)
    "sage": ("sage", None),
    "triton": ("_sage_qk_int8_pv_fp16_triton", None),
    "cuda": ("_sage_qk_int8_pv_fp16_cuda", "fp32"),
    "cuda_fp16fp32": ("_sage_qk_int8_pv_fp16_cuda", "fp16+fp32"),
}


def _gpu_adi():
    try:
        return torch.cuda.get_device_name(0) if torch.cuda.is_available() else ""
    except Exception:
        return ""


def sage_cekirdegi():
    """Kullanılacak çekirdek adı (SAGE_CEKIRDEKLERI anahtarı) ve nedeni."""
    istek = os.environ.get("HIZ_SAGE_CEKIRDEK", "auto").strip().lower()
    if istek in SAGE_CEKIRDEKLERI:
        return istek, "HIZ_SAGE_CEKIRDEK"
    try:
        import json

        with open(SAGE_SECIM) as f:
            olcum = json.load(f)
        secim = olcum.get("secim")
        if secim in SAGE_CEKIRDEKLERI and olcum.get("gpu") == _gpu_adi():
            return secim, f"ölçüm ({SAGE_SECIM})"
    except (OSError, ValueError):
        pass
    return "sage", "varsayılan (ölçüm yok)"


def _pv_birikim_ayarla(pv):
    """diffusers'ın _sage_qk_int8_pv_fp16_cuda arka ucu pv_accum_dtype geçirmez (çekirdek varsayılanı "fp32");
    istenen birikimi modül düzeyindeki çağrıyı sararak verir. Aynı değerle ikinci çağrı bir şey yapmaz."""
    import functools

    from diffusers.models import attention_dispatch as ad

    asil = getattr(ad.sageattn_qk_int8_pv_fp16_cuda, "_asil", ad.sageattn_qk_int8_pv_fp16_cuda)
    sarmal = functools.partial(asil, pv_accum_dtype=pv)
    sarmal._asil = asil
    ad.sageattn_qk_int8_pv_fp16_cuda = sarmal


def sage_ac(pipe):
    try:
        from importlib.metadata import version

        import sageattention  # noqa: F401

        surum = version("sageattention")
        if int(surum.split(".")[0]) < 2:
            print(f"[!] SageAttention {surum} kurulu; Ampere'de asıl kazanç 2.x'in CUDA çekirdeğinde. "
                  f"Kurmak için: HIZ_PY={sys.executable} bash /workspace/video/hiz_kurulum.sh")
        ad, neden = sage_cekirdegi()
        arka, pv = SAGE_CEKIRDEKLERI[ad]
        try:
            if pv:
                _pv_birikim_ayarla(pv)
            for t in _parcalar(pipe):
                t.set_attention_backend(arka)
        except Exception as e:  # CUDA uzantısı yok / diffusers tanımıyor: SageAttention'ın kendi seçimi
            print(f"[!] Sage çekirdeği '{ad}' açılamadı ({e}); 'sage' ile devam")
            ad, neden = "sage", f"geri dönüş ({type(e).__name__})"
            for t in _parcalar(pipe):
                t.set_attention_backend("sage")
        pipe._sage_cekirdek = ad
        print(f"[+] SageAttention {surum} açık, çekirdek={ad} ({neden})")
        return True
    except Exception as e:
        ipucu = (f" Bu ortama kurmak için: HIZ_PY={sys.executable} bash /workspace/video/hiz_kurulum.sh"
                 if isinstance(e, ImportError) else "")
        print(f"[!] SageAttention kullanılamadı ({e}); varsayılan dikkat ile devam ediliyor.{ipucu}")
        return False


def derle(pipe):
    derleme_onbellegi()
    try:
        import torch._dynamo

        torch._dynamo.config.cache_size_limit = max(torch._dynamo.config.cache_size_limit, 32)
        # torch < 2.5 dynamo'su diffusers attention_dispatch'teki küme işlemlerini (set.issuperset)
        # tam grafikte izleyemiyor: fullgraph=True ilk üretimde "Unsupported call_method SetVariable"
        # ile düşüyor (torch 2.4.1 + diffusers 0.36'da yeniden üretildi). Orada grafik kırılmasına izin ver.
        tam = _torch_surum() >= (2, 5)
        # Sage CUDA çekirdeğinin nicemleme adımları (sageattention._fused) torch.library'ye kayıtlı değil,
        # pybind: dynamo onları tam grafikte izleyemez. CUDA çekirdeği seçildiyse grafik kırılmasına izin ver.
        if SAGE_CEKIRDEKLERI.get(getattr(pipe, "_sage_cekirdek", "sage"), (None, None))[1]:
            tam = False
        for t in _parcalar(pipe):
            t.compile_repeated_blocks(fullgraph=tam)
        if not tam:
            print(f"[i] torch {torch.__version__}: torch.compile fullgraph kapalı (grafik kırılmalı derleme)")
        print("[+] torch.compile açık (ilk video derleme yüzünden daha uzun sürer; önbellek kalıcı diskte)")
        return True
    except Exception as e:
        print(f"[!] torch.compile kullanılamadı ({e})")
        return False


def karo_ayarla(pipe, width, height, karo=None):
    """VAE karolama: None = otomatik (yalnızca 480p'den büyükse aç)."""
    if karo is None:
        karo = width * height > 832 * 480 or not getattr(pipe, "_metin_mekik", False)
    try:
        pipe.vae.enable_tiling() if karo else pipe.vae.disable_tiling()
    except Exception:
        pass


# ------------------------------------------------------------------ VAE
def vae_dtype(vae_turu):
    return torch.bfloat16 if vae_turu == "bf16" else torch.float32


_tae = None


def _tae_yukle():
    global _tae
    if _tae is not None:
        return _tae
    import importlib.util
    import urllib.request

    from huggingface_hub import hf_hub_download

    d = os.path.join(CACHE_DIR, "taehv") if os.path.isdir("/workspace") else os.path.expanduser("~/.cache/taehv")
    os.makedirs(d, exist_ok=True)
    py = os.path.join(d, "taehv.py")
    if not os.path.exists(py):
        urllib.request.urlretrieve(TAEHV_PY, py)
    spec = importlib.util.spec_from_file_location("taehv", py)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    w = hf_hub_download(TAE_REPO, TAE_FILE)
    _tae = mod.TAEHV(checkpoint_path=w, arch_name="taew2_1").to("cuda", torch.float16).eval()
    print("[+] Hızlı VAE (LightTAE) yüklendi")
    return _tae


def hizli_coz(latents):
    """pipe(..., output_type="latent") çıktısını (N,C,T,H,W, normalize edilmiş) karelere çevirir.
    Dönüş: [0,1] aralığında H x W x 3 float numpy kareler listesi (export_to_video ile uyumlu)."""
    tae = _tae_yukle()
    x = latents.to("cuda", torch.float16).transpose(1, 2)  # NTCHW
    with torch.no_grad():
        y = tae.decode_video(x, parallel=True, show_progress_bar=False)  # NTCHW, [0,1]
    return list(y[0].permute(0, 2, 3, 1).float().cpu().numpy())


def _cagir(pipe, kw, vae_turu):
    if vae_turu == "hizli":
        return hizli_coz(pipe(**kw, output_type="latent").frames)
    return pipe(**kw).frames[0]


def calistir(pipe, kw, vae_turu="tam"):
    """pipe(**kw) çağrısı; vae_turu="hizli" ise asıl VAE yerine LightTAE ile çözer. Kareleri döndürür.
    yerlesim="gpu" iken bellek yetmezse (ör. 720p + uzun video) bir kez CPU offload'a geçip tekrar dener.
    NAG kuruluysa çıkışta negatif embeddingleri temizler (bir sonraki metin_kodla tekrar yükler)."""
    gen = kw.get("generator")
    durum = gen.get_state() if gen is not None else None
    try:
        return _cagir(pipe, kw, vae_turu)
    except torch.cuda.OutOfMemoryError:
        if not getattr(pipe, "_metin_mekik", False):
            raise
        print("[!] GPU belleği yetmedi; bu oturumda CPU offload'a geçilip tekrar deneniyor (daha yavaş).")
        torch.cuda.empty_cache()
        pipe.enable_model_cpu_offload()
        pipe._metin_mekik = False
        try:
            pipe.vae.enable_tiling()
        except Exception:
            pass
        if durum is not None:
            gen.set_state(durum)  # aynı seed -> aynı video
        return _cagir(pipe, kw, vae_turu)
    finally:
        if getattr(pipe, "_nag_kurulu", False):
            _nag_temizle(pipe)
