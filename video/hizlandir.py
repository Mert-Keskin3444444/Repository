"""Aynı GPU'da (A40, 48 GB, Ampere sm86) Wan üretimini hızlandıran, birbirinden bağımsız ayarlar.

generate.py ve runpod/app.py ikisi de bunu kullanır. Her ayar tek tek açılıp kapanabilir ki
kıyaslama (benchmark) her birinin kazancını ve kalite etkisini ayrı ölçebilsin.

Ayarlar ve TAHMİNİ etkileri (A40'ta ölçülmedi; kesin sayı kıyaslamadan gelecek):
  yerlesim="gpu"   Dönüştürücü + VAE sürekli GPU'da, UMT5 metin kodlayıcı CPU'da durur ve yalnızca
                   prompt kodlanırken birkaç saniye GPU'ya gelir. Eski enable_model_cpu_offload her
                   videoda 14B ağırlığı (~28 GB) CPU->GPU taşıyordu. Kalite etkisi: yok.
  sage=True        SageAttention 2 (int8 QK + fp16 PV CUDA çekirdeği, sm86). 720p'de dikkat
                   hesabı sürenin çoğu olduğu için en büyük kazanç burada beklenir. Kalite: çok az.
  derle=True       torch.compile (tekrarlanan bloklar). İlk videoda derleme süresi eklenir; derleme
                   önbelleği /workspace'e yazılır, pod yeniden açılınca tekrar derlemez. Kalite: yok.
  fp8=True         Ağırlıklar VRAM'de fp8 saklanır, hesap bf16 yapılır (A40'ta fp8 çekirdeği yok:
                   HIZ KAZANDIRMAZ, hafif yavaşlatabilir). Sadece bellek için: 720p + uzun video.
  vae="bf16"       Asıl Wan VAE, fp32 yerine bf16 (çözme ~2 kat hızlı tahmin, kalite farkı çok az).
  vae="hizli"      lightx2v LightTAE (lighttaew2_1): çözme saniyeler yerine <1 sn, kalite biraz düşer.
                   Önizleme / prompt denemesi için; son video için "tam" ya da "bf16" önerilir.
  karo=None        VAE karolama: 720p'de açık (bellek), 480p'de kapalı (daha hızlı).
  hizli_yukle      LoRA'sı birleştirilmiş bf16 dönüştürücüyü diske bir kez kaydeder; sonraki
                   açılışlarda fp32 dosyalar (~57 GB) yerine bunu (~29 GB) okur ve LoRA birleştirmeyi atlar.

Önbellek tipi hızlandırmalar (TeaCache / MagCache / FirstBlockCache) bilerek YOK: 4 adımlı damıtılmış
modelde atlanacak adım kalmıyor, tek adım atlamak bile %25 hesabı ve görünür kaliteyi götürür.
"""
import os
import shutil
import time

import torch

CACHE_DIR = os.environ.get("HIZ_CACHE", "/workspace/cache")
TAE_REPO, TAE_FILE = "lightx2v/Autoencoders", "lighttaew2_1.safetensors"
TAEHV_PY = "https://raw.githubusercontent.com/madebyollin/taehv/main/taehv.py"


def vram_gb():
    return torch.cuda.get_device_properties(0).total_memory / 1024**3 if torch.cuda.is_available() else 0.0


def derleme_onbellegi():
    """torch.compile sonuçlarını kalıcı diske yazar (pod yeniden açılınca tekrar derlemesin)."""
    d = os.path.join(CACHE_DIR, "inductor")
    if os.path.isdir(os.path.dirname(d)) or os.path.isdir("/workspace"):
        os.makedirs(d, exist_ok=True)
        os.environ.setdefault("TORCHINDUCTOR_CACHE_DIR", d)
        os.environ.setdefault("TORCHINDUCTOR_FX_GRAPH_CACHE", "1")
        os.environ.setdefault("TORCHINDUCTOR_AUTOGRAD_CACHE", "1")


# ------------------------------------------------------------------ hızlı yükleme (bf16 + LoRA birleşik)
def hazir_transformer_yolu(ad):
    return os.path.join(CACHE_DIR, f"{ad}_bf16")


def hazir_transformer_yukle(ad, dtype):
    """Daha önce kaydedilmiş birleşik bf16 dönüştürücü varsa yükler, yoksa None."""
    yol = hazir_transformer_yolu(ad)
    if not os.path.exists(os.path.join(yol, "config.json")):
        return None
    from diffusers import WanTransformer3DModel

    t0 = time.time()
    t = WanTransformer3DModel.from_pretrained(yol, torch_dtype=dtype)
    print(f"[+] Hızlı yükleme: {yol} ({time.time() - t0:.0f} sn)")
    return t


def hazir_transformer_kaydet(ad, transformer, gerekli_gb=35):
    """LoRA birleştirildikten sonra bir kez çağrılır. Yer yoksa sessizce vazgeçer."""
    yol = hazir_transformer_yolu(ad)
    if os.path.exists(os.path.join(yol, "config.json")):
        return
    os.makedirs(CACHE_DIR, exist_ok=True)
    bos = shutil.disk_usage(CACHE_DIR).free / 1024**3
    if bos < gerekli_gb:
        print(f"[i] Hızlı yükleme kopyası atlandı: diskte {bos:.0f} GB boş, {gerekli_gb} GB gerekli.")
        return
    t0 = time.time()
    tmp = yol + ".tmp"
    shutil.rmtree(tmp, ignore_errors=True)
    transformer.save_pretrained(tmp, max_shard_size="10GB")
    os.replace(tmp, yol)
    print(f"[+] Hızlı yükleme kopyası kaydedildi: {yol} ({time.time() - t0:.0f} sn). Sonraki açılışlar daha kısa sürer.")


# ------------------------------------------------------------------ yerleşim
def _parcalar(pipe):
    return [t for t in (getattr(pipe, "transformer", None), getattr(pipe, "transformer_2", None)) if t is not None]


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
    return dict(hazir)


# ------------------------------------------------------------------ dikkat ve derleme
def sage_ac(pipe):
    try:
        from importlib.metadata import version

        import sageattention  # noqa: F401

        surum = version("sageattention")
        if int(surum.split(".")[0]) < 2:
            print(f"[!] SageAttention {surum} kurulu; Ampere'de asıl kazanç 2.x'in CUDA çekirdeğinde. "
                  "Kurmak için: bash /workspace/video/hiz_kurulum.sh")
        for t in _parcalar(pipe):
            t.set_attention_backend("sage")  # diffusers sm86'da int8 QK + fp16 PV çekirdeğini seçer
        print(f"[+] SageAttention {surum} açık")
        return True
    except Exception as e:
        print(f"[!] SageAttention kullanılamadı ({e}); varsayılan dikkat ile devam ediliyor.")
        return False


def derle(pipe):
    derleme_onbellegi()
    try:
        import torch._dynamo

        torch._dynamo.config.cache_size_limit = max(torch._dynamo.config.cache_size_limit, 32)
        for t in _parcalar(pipe):
            t.compile_repeated_blocks(fullgraph=True)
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
    yerlesim="gpu" iken bellek yetmezse (ör. 720p + uzun video) bir kez CPU offload'a geçip tekrar dener."""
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
