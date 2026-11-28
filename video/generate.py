#!/usr/bin/env python3
"""
Metinden video üretimi (text-to-video) — Wan2.1 + CogVideoX-2B yedek.

GPU'yu otomatik algılar ve sığan en iyi modeli seçer:
  * >= 40 GB VRAM (A40, A100, H100)  -> Wan2.1-T2V-14B (en iyi kalite)
  * >= 20 GB VRAM (RTX 3090/4090, A5000, L4 24GB) -> Wan2.1-T2V-14B, CPU offload ile
  * <  20 GB VRAM (Colab T4 16 GB)    -> CogVideoX-2B (float16, offload ile)

Örnek:
  python generate.py --prompt "A red fox running through snowy forest, cinematic"
  python generate.py --model wan1.3b --prompt "..."     # elle model seçimi

Görüntüden video (gerçekçi ilk kare):
  python generate.py --image foto.jpg --prompt "she turns and smiles, handheld camera"
  python generate.py --ilk-kare --prompt "..."          # ilk kareyi Z-Image-Turbo üretir
  python generate.py --model wan22-i2v --ilk-kare --prompt "..."   # Wan2.2 (GGUF Q8)

Kısa Türkçe fikirden otomatik ayrıntılı prompt (prompt_gelistir.py, CPU'da, VRAM kullanmaz):
  python generate.py --gelistir --prompt "karda koşan kırmızı tilki"
  python generate.py --gelistir --gelistir-llm --dikey --prompt "çatıda dans eden kız"

Hız seçenekleri (varsayılan kapalı): --sage (SageAttention 2), --derle (torch.compile)
"""
import argparse
import json
import gc
import os
import time

import torch

FAST_LORA = "/workspace/loras/wan2.1_t2v_14b_lora_rank64_lightx2v_4step.safetensors"

LORA_DIR = "/workspace/loras"

MODELS = {
    "wan14b": "Wan-AI/Wan2.1-T2V-14B-Diffusers",
    "wan1.3b": "Wan-AI/Wan2.1-T2V-1.3B-Diffusers",
    "cogvideox2b": "THUDM/CogVideoX-2b",
    # Aşağıdakiler yalnızca dönüştürücü/LoRA dosyasını indirir; metin kodlayıcı, tokenizer ve VAE
    # diskte zaten olan Wan2.1-T2V-14B'den alınır (disk tasarrufu).
    "wan14b-i2v": "Wan-AI/Wan2.1-I2V-14B-480P-Diffusers",  # görüntüden video, bf16 tek dosya (~33 GB)
    "wan22": "Wan-AI/Wan2.2-T2V-A14B-Diffusers",  # metinden video, iki uzman GGUF Q8 (~31 GB)
    "wan22-i2v": "Wan-AI/Wan2.2-I2V-A14B-Diffusers",  # görüntüden video, iki uzman GGUF Q8 (~31 GB)
}
I2V_MODELS = ("wan14b-i2v", "wan22-i2v")

# Pod'da runpod/bf16_donustur.py çalıştırıldıysa Wan2.1-T2V-14B yerel bf16 kopyadan yüklenir
# (39 GB, ~2 kat hızlı yükleme; HF önbelleğindeki fp32 kopya silinmiş olur).
WAN14B_YEREL = os.environ.get("WAN14B_YEREL", "/workspace/models/Wan2.1-T2V-14B-bf16")
if os.path.exists(os.path.join(WAN14B_YEREL, "transformer", "config.json")):
    MODELS["wan14b"] = WAN14B_YEREL

# Dönüştürücü ağırlıkları: (HF deposu, dosya). 480p/720p ayrımı yalnızca Wan2.1-I2V'de var.
WEIGHTS = {
    "wan14b-i2v": {
        "480p": ("Comfy-Org/Wan_2.1_ComfyUI_repackaged", "split_files/diffusion_models/wan2.1_i2v_480p_14B_bf16.safetensors"),
        "720p": ("Comfy-Org/Wan_2.1_ComfyUI_repackaged", "split_files/diffusion_models/wan2.1_i2v_720p_14B_bf16.safetensors"),
    },
    "wan22": {
        "high": ("QuantStack/Wan2.2-T2V-A14B-GGUF", "HighNoise/Wan2.2-T2V-A14B-HighNoise-Q8_0.gguf"),
        "low": ("QuantStack/Wan2.2-T2V-A14B-GGUF", "LowNoise/Wan2.2-T2V-A14B-LowNoise-Q8_0.gguf"),
    },
    "wan22-i2v": {
        "high": ("QuantStack/Wan2.2-I2V-A14B-GGUF", "HighNoise/Wan2.2-I2V-A14B-HighNoise-Q8_0.gguf"),
        "low": ("QuantStack/Wan2.2-I2V-A14B-GGUF", "LowNoise/Wan2.2-I2V-A14B-LowNoise-Q8_0.gguf"),
    },
}

# lightx2v 4 adım LoRA'ları (Wan2.2'de her uzmana ayrı dosya)
FAST_LORAS = {
    "wan14b-i2v": [("lightx2v/Wan2.1-Distill-Loras", "wan2.1_i2v_lora_rank64_lightx2v_4step.safetensors")],
    "wan22": [
        ("lightx2v/Wan2.2-Distill-Loras", "wan2.2_t2v_A14b_high_noise_lora_rank64_lightx2v_4step_1217.safetensors"),
        ("lightx2v/Wan2.2-Distill-Loras", "wan2.2_t2v_A14b_low_noise_lora_rank64_lightx2v_4step_1217.safetensors"),
    ],
    "wan22-i2v": [
        ("lightx2v/Wan2.2-Distill-Loras", "wan2.2_i2v_A14b_high_noise_lora_rank64_lightx2v_4step_1022.safetensors"),
        ("lightx2v/Wan2.2-Distill-Loras", "wan2.2_i2v_A14b_low_noise_lora_rank64_lightx2v_4step_1022.safetensors"),
    ],
}
# MoE uzman değişim noktası (her deponun model_index.json dosyasından)
BOUNDARY = {"wan22": 0.875, "wan22-i2v": 0.9}

FIRST_FRAME_MODEL = "Tongyi-MAI/Z-Image-Turbo"  # Apache 2.0, ~33 GB indirme, foto-gerçekçi

# Wan'ın önerdiği negatif prompt (bulanıklık, bozuk el/yüz vb. engeller)
WAN_NEGATIVE = (
    "Bright tones, overexposed, static, blurred details, subtitles, style, works, "
    "paintings, images, static, overall gray, worst quality, low quality, JPEG "
    "compression residue, ugly, incomplete, extra fingers, poorly drawn hands, "
    "poorly drawn faces, deformed, disfigured, misshapen limbs, fused fingers, "
    "still picture, messy background, three legs, many people in the background, "
    "walking backwards"
)


def vram_gb():
    if not torch.cuda.is_available():
        return 0.0
    return torch.cuda.get_device_properties(0).total_memory / 1024**3


def pick_model(requested):
    if requested != "auto":
        return requested
    v = vram_gb()
    if v >= 20:
        return "wan14b"
    return "cogvideox2b"


def half_dtype():
    # T4 (Turing) bfloat16'yı donanımda desteklemez -> float16 kullan.
    major = torch.cuda.get_device_capability(0)[0] if torch.cuda.is_available() else 0
    return torch.bfloat16 if major >= 8 else torch.float16


def fetch(repo, filename):
    """Dosyayı indirir (varsa diskteki kopyayı kullanır) ve yolunu döndürür."""
    from huggingface_hub import hf_hub_download

    if repo.startswith("lightx2v/"):
        local = os.path.join(LORA_DIR, filename)
        if os.path.exists(local):
            return local
        if os.path.isdir("/workspace"):
            os.makedirs(LORA_DIR, exist_ok=True)
            return hf_hub_download(repo, filename, local_dir=LORA_DIR)
    return hf_hub_download(repo, filename)


def load_transformer(model_key, part, args, dtype):
    """Tek dosyalık (bf16 safetensors veya GGUF) dönüştürücüyü diffusers biçiminde yükler."""
    from diffusers import GGUFQuantizationConfig, WanTransformer3DModel

    repo, filename = WEIGHTS[model_key][part]
    path = fetch(repo, filename)
    subfolder = "transformer_2" if part == "low" else "transformer"
    kw = {}
    if filename.endswith(".gguf"):
        # A40'ta (Ampere) fp8/GGUF hız kazandırmaz, sadece bellek ve disk kazandırır.
        kw["quantization_config"] = GGUFQuantizationConfig(compute_dtype=dtype)
    print(f"[+] {os.path.basename(filename)} yükleniyor ...")
    return WanTransformer3DModel.from_single_file(
        path, config=MODELS[model_key], subfolder=subfolder, torch_dtype=dtype, **kw
    )


def build_wan_pipe(model_key, args, dtype):
    """Wan2.1-I2V ve Wan2.2 boru hattını, ortak parçaları Wan2.1-T2V-14B'den alarak kurar."""
    from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanImageToVideoPipeline, WanPipeline
    from transformers import AutoTokenizer, CLIPImageProcessor, CLIPVisionModel, UMT5EncoderModel

    base = MODELS["wan14b"]
    common = dict(
        tokenizer=AutoTokenizer.from_pretrained(base, subfolder="tokenizer"),
        text_encoder=UMT5EncoderModel.from_pretrained(base, subfolder="text_encoder", torch_dtype=dtype),
        vae=AutoencoderKLWan.from_pretrained(base, subfolder="vae", torch_dtype=torch.float32),
        scheduler=UniPCMultistepScheduler.from_pretrained(base, subfolder="scheduler"),
    )
    if model_key == "wan14b-i2v":
        repo = MODELS[model_key]
        return WanImageToVideoPipeline(
            **common,
            image_encoder=CLIPVisionModel.from_pretrained(repo, subfolder="image_encoder", torch_dtype=torch.float32),
            image_processor=CLIPImageProcessor.from_pretrained(repo, subfolder="image_processor"),
            transformer=load_transformer(model_key, args.resolution, args, dtype),
        )
    # Wan2.2 A14B: yüksek gürültü uzmanı (kompozisyon) + düşük gürültü uzmanı (detay)
    experts = dict(
        transformer=load_transformer(model_key, "high", args, dtype),
        transformer_2=load_transformer(model_key, "low", args, dtype),
        boundary_ratio=BOUNDARY[model_key],
    )
    if model_key == "wan22-i2v":
        return WanImageToVideoPipeline(**common, **experts)
    return WanPipeline(**common, **experts)


def apply_fast_lora(pipe, model_key):
    if model_key in ("wan14b", "wan1.3b"):
        if model_key != "wan14b" or not os.path.exists(FAST_LORA):
            return False
        files = [FAST_LORA]
    elif model_key in FAST_LORAS:
        try:
            files = [fetch(r, f) for r, f in FAST_LORAS[model_key]]
        except Exception as e:  # ağ yoksa yavaş moda düş
            print(f"[!] Hızlı mod LoRA'sı indirilemedi ({e}); 50 adımla devam ediliyor.")
            return False
    else:
        return False

    # lightx2v adım+CFG damıtma LoRA'sı: 50 adım yerine 4 adım, CFG yok -> ~20 kat hızlı
    print("[+] Hızlı mod: lightx2v 4 adım LoRA yükleniyor ...")
    if len(files) == 1:
        pipe.load_lora_weights(os.path.dirname(files[0]), weight_name=os.path.basename(files[0]), adapter_name="lightx2v")
        pipe.set_adapters(["lightx2v"], adapter_weights=[1.0])
        if model_key == "wan14b" or model_key == "wan14b-i2v":
            pipe.fuse_lora(lora_scale=1.0)
            pipe.unload_lora_weights()
    else:
        # Wan2.2: ilk dosya yüksek gürültü uzmanına, ikincisi düşük gürültü uzmanına (transformer_2).
        # GGUF ağırlıklarda LoRA birleştirilemez (fuse), adaptör olarak kalır.
        hi, lo = files
        pipe.load_lora_weights(os.path.dirname(hi), weight_name=os.path.basename(hi), adapter_name="lightx2v")
        pipe.load_lora_weights(os.path.dirname(lo), weight_name=os.path.basename(lo), adapter_name="lightx2v_2",
                               load_into_transformer_2=True)
        pipe.set_adapters(["lightx2v", "lightx2v_2"], adapter_weights=[1.0, 1.0])
    return True


def apply_speedups(pipe, args):
    """İsteğe bağlı hızlandırmalar. A40 (Ampere) için uygun olanlar; fp8 çekirdekleri kullanılmaz."""
    blocks = [t for t in (getattr(pipe, "transformer", None), getattr(pipe, "transformer_2", None)) if t is not None]
    if args.sage:
        try:
            import sageattention  # noqa: F401

            for t in blocks:
                t.set_attention_backend("sage")  # Ampere'de otomatik olarak int8 QK + fp16 PV çekirdeği seçilir
            print("[+] SageAttention açık")
        except Exception as e:
            print(f"[!] SageAttention kullanılamadı ({e}); varsayılan dikkat ile devam ediliyor.")
    if args.derle:
        try:
            for t in blocks:
                t.compile_repeated_blocks(fullgraph=True)
            print("[+] torch.compile açık (ilk video derleme yüzünden daha yavaş çıkar)")
        except Exception as e:
            print(f"[!] torch.compile kullanılamadı ({e})")


def i2v_size(image, resolution, mod=16):
    """Görüntünün en-boy oranını koruyarak 480p/720p alanına sığan, 16'nın katı boyut."""
    import math

    area = 1280 * 720 if resolution == "720p" else 832 * 480
    aspect = image.height / image.width
    h = round(math.sqrt(area * aspect)) // mod * mod
    w = round(math.sqrt(area / aspect)) // mod * mod
    return w, h


def make_first_frame(args, out_dir):
    """Z-Image-Turbo ile foto-gerçekçi ilk kare üretir, kaydeder ve GPU belleğini boşaltır."""
    from diffusers import ZImagePipeline

    print(f"[+] İlk kare: {FIRST_FRAME_MODEL} yükleniyor ...")
    pipe = ZImagePipeline.from_pretrained(FIRST_FRAME_MODEL, torch_dtype=torch.bfloat16)
    pipe.to("cuda")
    w, h = (1280, 720) if not args.dikey else (720, 1280)
    image = pipe(
        prompt=args.ilk_kare_prompt or args.prompt,
        height=h,
        width=w,
        num_inference_steps=9,  # Turbo: 8 model değerlendirmesi
        guidance_scale=0.0,
        generator=torch.Generator("cuda").manual_seed(args.seed),
    ).images[0]
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, f"ilkkare_{time.strftime('%Y%m%d_%H%M%S')}_seed{args.seed}.png")
    image.save(path)
    print(f"[✓] İlk kare kaydedildi: {path}")
    del pipe
    gc.collect()
    torch.cuda.empty_cache()
    return image


def run_wan(model_key, args, image=None):
    from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanPipeline

    model_id = MODELS[model_key]
    dtype = half_dtype()
    print(f"[+] {model_id} yükleniyor (dtype={dtype}) ...")
    if model_key in ("wan14b", "wan1.3b"):
        vae = AutoencoderKLWan.from_pretrained(model_id, subfolder="vae", torch_dtype=torch.float32)
        pipe = WanPipeline.from_pretrained(model_id, vae=vae, torch_dtype=dtype)
    else:
        pipe = build_wan_pipe(model_key, args, dtype)

    fast = args.fast and apply_fast_lora(pipe, model_key)

    if image is not None:
        width, height = i2v_size(image, args.resolution)
        image = image.convert("RGB").resize((width, height))
    else:
        width, height = (1280, 720) if args.resolution == "720p" else (832, 480)
        if args.dikey:
            width, height = height, width
    # flow_shift: 720p için 5.0, 480p için 3.0 önerilir
    shift = 5.0 if (fast or args.resolution == "720p") else 3.0
    pipe.scheduler = UniPCMultistepScheduler.from_config(pipe.scheduler.config, flow_shift=shift)

    # 14B modeli + metin kodlayıcı ~40 GB tutar; daha küçük kartlarda offload şart.
    # Wan2.2'de iki uzman var; offload ile her adımda yalnızca biri GPU'da durur.
    need = {"wan1.3b": 20, "wan22": 80, "wan22-i2v": 80}.get(model_key, 60)
    # Not: A40 (48 GB) bu eşiğin altında kalır ve offload açılır; GPU'da ölçülmeden düşürülmemeli.
    if vram_gb() >= need:
        pipe.to("cuda")
    else:
        print(f"[i] VRAM {vram_gb():.0f} GB < {need} GB -> CPU offload açık (daha yavaş ama sığar)")
        pipe.enable_model_cpu_offload()
    try:
        pipe.vae.enable_tiling()
    except Exception:
        pass
    apply_speedups(pipe, args)

    frames = args.frames or 81  # 81 kare @16fps ~ 5 saniye
    frames = ((frames - 1) // 4) * 4 + 1  # Wan 4k+1 kare ister
    gen = torch.Generator("cpu").manual_seed(args.seed)
    is22 = model_key.startswith("wan22")
    cfg = args.guidance or (1.0 if fast else 4.0 if is22 else 5.0)
    if args.negative and cfg <= 1.0:
        print("[!] Uyarı: CFG 1.0 (hızlı mod) iken negatif prompt etkisizdir. Etkili olması için --yavas kullanın.")
    kw = dict(
        prompt=args.prompt,
        negative_prompt=args.negative or WAN_NEGATIVE,
        height=height,
        width=width,
        num_frames=frames,
        num_inference_steps=args.steps or (4 if fast else 40 if is22 else 50),
        guidance_scale=cfg,
        generator=gen,
    )
    if is22:
        kw["guidance_scale_2"] = args.guidance or (1.0 if fast else 3.0)
    if image is not None:
        kw["image"] = image
    out = pipe(**kw).frames[0]
    return out, 16


def run_cogvideox(args):
    from diffusers import CogVideoXPipeline

    model_id = MODELS["cogvideox2b"]
    print(f"[+] {model_id} yükleniyor (float16) ...")
    pipe = CogVideoXPipeline.from_pretrained(model_id, torch_dtype=torch.float16)
    # T4 (16 GB) ve Colab RAM'ine sığması için:
    pipe.enable_model_cpu_offload()
    pipe.vae.enable_slicing()
    pipe.vae.enable_tiling()

    frames = args.frames or 49  # 49 kare @8fps ~ 6 saniye (CogVideoX maks.)
    frames = min(frames, 49)
    gen = torch.Generator("cpu").manual_seed(args.seed)
    out = pipe(
        prompt=args.prompt,
        negative_prompt=args.negative or None,
        num_frames=frames,
        num_inference_steps=args.steps or 50,
        guidance_scale=args.guidance or 6.0,
        generator=gen,
    ).frames[0]
    return out, 8


SABLON_DOSYASI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "promptlar", "kutuphane.json")


def sablon_yukle():
    with open(SABLON_DOSYASI, encoding="utf-8") as f:
        return json.load(f)


def sablon_uygula(args):
    """--sablon verildiyse prompt, negatif ve önerilen ayarları kütüphaneden doldurur.
    Komut satırında açıkça verilen değerler her zaman önceliklidir."""
    kut = sablon_yukle()
    s = next((p for p in kut["promptlar"] if p["id"] == args.sablon), None)
    if s is None:
        raise SystemExit(f"Şablon bulunamadı: {args.sablon}  (liste için: --liste)")
    if not args.prompt:
        args.prompt = s["prompt"]
    if args.ek:
        args.prompt = f"{args.prompt} {args.ek}"
    if not args.negative:
        args.negative = kut["negatifler"][args.negatif_turu or s["negatif"]]
    if args.resolution is None:
        args.resolution = s.get("cozunurluk", "480p")
    if s.get("dikey"):
        args.dikey = True
    print(f"[i] Şablon: {s['id']} — {s['baslik']}")
    if s.get("not"):
        print(f"[i] Not: {s['not']}")


def gelistir_uygula(args):
    """Video modeli yüklenmeden önce çalışır; çeviri/LLM CPU'da kalır, iş bitince bellekten silinir."""
    from prompt_gelistir import gelistir

    if args.sablon:
        print("[i] Not: şablon promptu zaten ayrıntılı; --gelistir yine de uygulanıyor.")
    s = gelistir(args.prompt, dikey=args.dikey, llm=args.gelistir_llm, seed=args.seed)
    print(f"[i] Fikir: {args.prompt}\n[i] Geliştirilmiş prompt ({s['yontem']}):\n    {s['prompt']}")
    args.prompt = s["prompt"]
    if not args.negative:
        args.negative = sablon_yukle()["negatifler"][args.negatif_turu or s["negatif_turu"]]
    gc.collect()


def main():
    p = argparse.ArgumentParser(description="Wan2.1 / Wan2.2 / CogVideoX-2B metinden ve görüntüden video")
    p.add_argument("--prompt", default="", help="Videonun İngilizce açıklaması (en iyi sonuç İngilizce verir)")
    p.add_argument("--sablon", default="", help="promptlar/kutuphane.json içinden hazır prompt id'si")
    p.add_argument("--ek", default="", help="Promptun sonuna eklenecek metin (şablonla birlikte kullanışlı)")
    p.add_argument("--negatif-turu", dest="negatif_turu", default="",
                   choices=["", "temel", "temel_zh", "gercekci", "karakter", "dikey"],
                   help="Hazır negatif prompt seti (bkz. promptlar/README.md)")
    p.add_argument("--dikey", action="store_true", help="9:16 dikey video (Shorts/Reels/TikTok)")
    p.add_argument("--liste", action="store_true", help="Hazır şablonları listele ve çık")
    p.add_argument("--negative", default="", help="İstenmeyen şeyler (boş = varsayılan)")
    p.add_argument("--model", default="auto", choices=["auto", *MODELS.keys()])
    p.add_argument("--resolution", default=None, choices=["480p", "720p"], help="Sadece Wan için (varsayılan 480p)")
    p.add_argument("--frames", type=int, default=0, help="Kare sayısı (0 = modelin varsayılanı)")
    p.add_argument("--steps", type=int, default=0, help="Adım sayısı (0 = varsayılan: hızlı modda 4, normalde 50)")
    p.add_argument("--guidance", type=float, default=0.0, help="CFG ölçeği (0 = modelin varsayılanı)")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--yavas", dest="fast", action="store_false", help="Hızlı modu kapat (eski 50 adımlı üretim)")
    p.add_argument("--hd60", action="store_true", help="Bitince 1080p + sabit 60 fps yap (Real-ESRGAN + RIFE, yalnızca RunPod)")
    p.add_argument("--akici", action="store_true", help="Bitince RIFE ile 32 fps'e akıcılaştır")
    p.add_argument("--image", default="", help="İlk kare görüntüsü (verilirse görüntüden video yapılır)")
    p.add_argument("--ilk-kare", dest="ilk_kare", action="store_true",
                   help="İlk kareyi Z-Image-Turbo ile üret, sonra görüntüden video yap (~33 GB indirme)")
    p.add_argument("--ilk-kare-prompt", dest="ilk_kare_prompt", default="",
                   help="İlk kare için ayrı fotoğraf açıklaması (boş = --prompt)")
    p.add_argument("--gelistir", action="store_true",
                   help="--prompt'taki kısa (Türkçe olabilir) fikri ayrıntılı İngilizce Wan promptuna çevir (CPU)")
    p.add_argument("--gelistir-llm", dest="gelistir_llm", action="store_true",
                   help="Geliştirmede küçük yerel LLM de kullan (Qwen2.5-1.5B, ~3 GB, CPU'da ~30 sn)")
    p.add_argument("--sage", action="store_true", help="SageAttention 2 ile hızlandır (kurulu olmalı)")
    p.add_argument("--derle", action="store_true", help="torch.compile ile hızlandır (ilk çalıştırma yavaş)")
    p.add_argument("--out", default="outputs", help="Çıktı klasörü")
    args = p.parse_args()

    if args.liste:
        for s in sablon_yukle()["promptlar"]:
            print(f"{s['id']:<28} [{s['kategori']}] {s['baslik']}")
        return None
    if args.sablon:
        sablon_uygula(args)
    else:
        if args.negatif_turu and not args.negative:
            args.negative = sablon_yukle()["negatifler"][args.negatif_turu]
        if args.ek:
            args.prompt = f"{args.prompt} {args.ek}".strip()
    if args.gelistir and args.prompt:
        gelistir_uygula(args)
    if args.resolution is None:
        args.resolution = "480p"
    if not args.prompt:
        raise SystemExit("--prompt veya --sablon gerekli. Hazır şablonlar için: --liste")

    if not torch.cuda.is_available():
        raise SystemExit("GPU bulunamadı. Colab'da: Çalışma zamanı > Çalışma zamanı türünü değiştir > T4 GPU.")

    name = torch.cuda.get_device_name(0)
    want_i2v = bool(args.image) or args.ilk_kare
    model_key = pick_model(args.model)
    if want_i2v and model_key not in I2V_MODELS:
        if args.model not in ("auto", "wan14b"):
            raise SystemExit(f"{model_key} görüntüden video yapamaz. --model wan14b-i2v veya wan22-i2v seçin.")
        model_key = "wan14b-i2v"
    if model_key in I2V_MODELS and not want_i2v:
        raise SystemExit("Bu model ilk kare ister: --image foto.jpg veya --ilk-kare ekleyin.")
    print(f"[i] GPU: {name} ({vram_gb():.0f} GB) -> model: {model_key}")
    if model_key == "wan14b" and vram_gb() < 20:
        print("[!] Uyarı: Wan2.1-14B için en az 24 GB VRAM önerilir; bellek hatası alabilirsiniz.")
    if model_key == "wan14b" and args.resolution == "480p" and vram_gb() >= 40:
        print("[i] İpucu: Bu kartta --resolution 720p de çalışır (daha yavaş, daha net).")

    t0 = time.time()
    image = None
    if args.image:
        from PIL import Image

        image = Image.open(args.image)
    elif args.ilk_kare:
        image = make_first_frame(args, args.out)
    if model_key.startswith("wan"):
        frames, fps = run_wan(model_key, args, image)
    else:
        frames, fps = run_cogvideox(args)

    from diffusers.utils import export_to_video

    os.makedirs(args.out, exist_ok=True)
    path = os.path.join(args.out, f"{model_key}_{time.strftime('%Y%m%d_%H%M%S')}_seed{args.seed}.mp4")
    export_to_video(frames, path, fps=fps)
    print(f"[✓] Video hazır: {path}  ({time.time() - t0:.0f} sn)")
    if args.akici:
        import subprocess, sys
        rife = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rife_interp.py")
        subprocess.run([sys.executable, rife, "--video", path, "--multi", "2"], check=False)
    if args.hd60:
        import subprocess, sys
        hd = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hd60.py")
        subprocess.run([sys.executable, hd, "--video", path], check=False)

    gc.collect()
    torch.cuda.empty_cache()
    return path


if __name__ == "__main__":
    main()
