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

Hız seçenekleri (varsayılan kapalı, ayrıntı: hizlandir.py):
  --turbo                 = --yerlesim auto --sage --vae bf16 (kalite etkisi yok/çok az)
  --yerlesim gpu          dönüştürücü GPU'da kalır (eski CPU offload yerine)
  --sage / --derle / --fp8 / --vae {tam,bf16,hizli} / --karo
  --toplu promptlar.txt   model bir kez yüklenir, her satır ayrı video (yükleme süresi bir kez ödenir)
"""
import argparse
import json
import gc
import os
import time

import torch

import hizlandir

FAST_LORA = "/workspace/loras/wan2.1_t2v_14b_lora_rank64_lightx2v_4step.safetensors"

LORA_DIR = "/workspace/loras"

# Topluluk kalite LoRA'ları — --kalite-lora ile seçilir, varsayılan olarak devre dışı
QUALITY_LORAS = {
    "detay": {
        "repo": "DeepBeepMeep/Wan2.1",
        "file": "loras_accelerators/DetailEnhancerV1.safetensors",
        "local": "DetailEnhancerV1.safetensors",
        "scale": 0.6,
        "trigger": "",
        "models": ["wan14b"],
        "desc": "Doku ve detay artırıcı — strength 0.4–0.7 önerilir",
        "license": "WanGP projesi (kişisel/iş kullanımı ücretsiz)",
    },
    "realism": {
        "repo": "vrgamedevgirl84/Wan14BT2VFusioniX",
        "file": "OtherLoRa's/Wan14B_RealismBoost.safetensors",
        "local": "Wan14B_RealismBoost.safetensors",
        "scale": 0.8,
        "trigger": "cinemoraX",
        "models": ["wan14b"],
        "desc": "Gerçekçilik artırıcı — 'cinemoraX' tetikleyicisi gerekli, strength 0.6–1.0",
        "license": "Apache-2.0 (CausVid bileşeni CC-BY-NC-SA 4.0 — ticari kullanımda dikkat)",
    },
    "fusionx": {
        "repo": "vrgamedevgirl84/Wan14BT2VFusioniX",
        "file": "FusionX_LoRa/Wan2.1_T2V_14B_FusionX_LoRA.safetensors",
        "local": "Wan2.1_T2V_14B_FusionX_LoRA.safetensors",
        "scale": 1.0,
        "trigger": "",
        "models": ["wan14b"],
        "desc": "FusionX kalite+hız karışımı — CFG=1, 8–10 adım, strength 1.0–2.0",
        "license": "Apache-2.0 (CausVid bileşeni CC-BY-NC-SA 4.0 — ticari kullanımda dikkat)",
    },
    # Wan2.2 kalite LoRA'ları
    "polyhedron": {
        "repo": "SlimTwenty/noplasticwan",
        "file": "wan2.2_polyhedron_all_high_noise_FULL.safetensors",
        "local": "wan2.2_polyhedron_all_high_noise_FULL.safetensors",
        "scale": 0.8,
        "trigger": "perfect skin perfect hands perfect eyes detailed skin skin imperfections",
        "models": ["wan22"],
        "desc": "Wan2.2 cilt/el/göz gerçekçiliği — trigger gerekli, strength 0.6–1.0",
        "license": "Yazar belirtmedi (CivitAI: 1947995); ticari kullanımda dikkat",
    },
    "instareal": {
        "repo": "Instara/instareal-wan-2.2",
        "file": "Instareal_high.safetensors",
        "file_low": "Instareal_low.safetensors",
        "local": "Instareal_high.safetensors",
        "local_low": "Instareal_low.safetensors",
        "scale": 0.9,
        "trigger": "Instareal",
        "models": ["wan22"],
        "desc": "Wan2.2 gerçekçilik artırıcı (çift uzman) — 'Instareal' trigger, strength 0.8–1.0",
        "license": "Instara Fair Use License — kişisel/ticari ücretsiz, yeniden satış yasak",
    },
    "vintage_sinematik": {
        "repo": "artificialguybr/Vintage-Cinematic-Redmond-Wan22",
        "file": "Vintage-Cinematic-Redmond-WAN22.safetensors",
        "local": "Vintage-Cinematic-Redmond-WAN22.safetensors",
        "scale": 0.85,
        "trigger": "Vintage Cinematic Color",
        "models": ["wan22"],
        "desc": "Wan2.2 vintage sinematik renk gradyanı — 'Vintage Cinematic Color' trigger, strength 0.7–1.0",
        "license": "cc0-1.0",
    },
}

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

# Dönüştürücü ağırlıkları: (HF deposu, dosya). Wan2.1-I2V: çıktı her zaman 720p; 720p ağırlığı (~33 GB indirme)
# yalnızca --i2v-720p ile açılır, varsayılan diskteki 480P ağırlığıdır.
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
    "walking backwards, "
    # El/kol/eklem bozulmaları (Mert denetimi). Not: yalnız CFG > 1'de etkili; hızlı modda
    # (LightX2V, CFG 1.0) negatif prompt kullanılmaz, orada anatomi QC + re-roll devrede.
    "twisted wrists, backwards elbows, unnaturally bent arms, extra joints, melting hands, "
    "morphing limbs, stiff straight legs, extra arms, missing hands"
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


def fetch_quality_lora(preset_name):
    """Kalite LoRA'sını LORA_DIR'e indirir, yerel yolu döndürür; pod dışında None.

    Çift uzman LoRA (file_low varsa): (yüksek_yol, düşük_yol) demeti; aksi hâlde str.
    """
    from huggingface_hub import hf_hub_download
    import shutil

    preset = QUALITY_LORAS[preset_name]
    local_path = os.path.join(LORA_DIR, preset["local"])

    if preset.get("file_low"):
        local_path_low = os.path.join(LORA_DIR, preset["local_low"])
        if os.path.exists(local_path) and os.path.exists(local_path_low):
            return (local_path, local_path_low)
        if not os.path.isdir("/workspace"):
            return None
        os.makedirs(LORA_DIR, exist_ok=True)
        print(f"[+] Kalite LoRA indiriliyor: {preset['local']} ({preset['repo']}) ...")
        dl_hi = hf_hub_download(preset["repo"], filename=preset["file"], local_dir=LORA_DIR)
        if os.path.abspath(dl_hi) != os.path.abspath(local_path):
            shutil.copy2(dl_hi, local_path)
        print(f"[+] Kalite LoRA (düşük gürültü) indiriliyor: {preset['local_low']} ...")
        dl_lo = hf_hub_download(preset["repo"], filename=preset["file_low"], local_dir=LORA_DIR)
        if os.path.abspath(dl_lo) != os.path.abspath(local_path_low):
            shutil.copy2(dl_lo, local_path_low)
        return (local_path, local_path_low)

    if os.path.exists(local_path):
        return local_path
    if not os.path.isdir("/workspace"):
        return None
    os.makedirs(LORA_DIR, exist_ok=True)
    print(f"[+] Kalite LoRA indiriliyor: {preset['local']} ({preset['repo']}) ...")
    dl = hf_hub_download(preset["repo"], filename=preset["file"], local_dir=LORA_DIR)
    if os.path.abspath(dl) != os.path.abspath(local_path):
        shutil.copy2(dl, local_path)
    return local_path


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
            transformer=load_transformer(model_key, "720p" if args.i2v_720p else "480p", args, dtype),
        )
    # Wan2.2 A14B: yüksek gürültü uzmanı (kompozisyon) + düşük gürültü uzmanı (detay)
    sinir = getattr(args, "sinir_orani", 0.0) or BOUNDARY[model_key]
    experts = dict(
        transformer=load_transformer(model_key, "high", args, dtype),
        transformer_2=load_transformer(model_key, "low", args, dtype),
        boundary_ratio=sinir,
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
    if args.sage:
        hizlandir.sage_ac(pipe)
    if args.derle:
        hizlandir.derle(pipe)


def i2v_size(image, resolution, mod=16):
    """Görüntünün en-boy oranını koruyarak 720p alanına sığan, 16'nın katı boyut."""
    import math

    area = 1280 * 720  # 480p kaldırıldı; 1080p = 720p üretim + büyütme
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


_YUKLU = {}  # --toplu: model bir kez yüklenir, sonraki videolar beklemeden başlar


def load_wan(model_key, args):
    """Wan boru hattını kurar, hızlandırmaları uygular. Döner: (pipe, fast)."""
    from diffusers import AutoencoderKLWan, WanPipeline

    if model_key in _YUKLU:
        return _YUKLU[model_key]
    t0 = time.time()
    model_id = MODELS[model_key]
    dtype = half_dtype()
    vae_dt = hizlandir.vae_dtype(args.vae)
    print(f"[+] {model_id} yükleniyor (dtype={dtype}, VAE={args.vae}) ...")
    if model_key in ("wan14b", "wan1.3b"):
        vae = AutoencoderKLWan.from_pretrained(model_id, subfolder="vae", torch_dtype=vae_dt)
        pipe = WanPipeline.from_pretrained(model_id, vae=vae, torch_dtype=dtype)
    else:
        pipe = build_wan_pipe(model_key, args, dtype)
        if vae_dt != torch.float32:
            pipe.vae.to(vae_dt)

    fast = args.fast and apply_fast_lora(pipe, model_key)

    # 14B bf16 dönüştürücü ~29 GB, UMT5 metin kodlayıcı ~11 GB. Eski davranış (offload): her videoda
    # tüm modeller CPU<->GPU taşınır. --yerlesim gpu: dönüştürücü GPU'da kalır, metin kodlayıcı CPU'da
    # bekler ve yalnızca prompt kodlanırken GPU'ya gelir (hizlandir.py).
    yerlesim = args.yerlesim
    if yerlesim == "offload":
        need = {"wan1.3b": 20, "wan22": 80, "wan22-i2v": 80}.get(model_key, 60)
        if vram_gb() >= need:
            yerlesim = "gpu"
        else:
            print(f"[i] VRAM {vram_gb():.0f} GB < {need} GB -> CPU offload açık (daha hızlı için: --yerlesim gpu)")
    hizlandir.yerlestir(pipe, yerlesim, fp8=args.fp8)
    apply_speedups(pipe, args)

    # Kalite artırıcı LoRA preset (--kalite-lora ile etkinleşir; varsayılan kapalı)
    kalite_preset = getattr(args, "kalite_lora", "")
    if kalite_preset:
        preset = QUALITY_LORAS[kalite_preset]
        if model_key not in preset["models"]:
            print(f"[!] '{kalite_preset}' LoRA'sı {model_key} ile uyumsuz, atlanıyor.")
        else:
            try:
                lp = fetch_quality_lora(kalite_preset)
                if lp:
                    kscale = getattr(args, "kalite_scale", 0.0) or preset["scale"]
                    trigger = preset.get("trigger", "")
                    if trigger and trigger not in args.prompt:
                        print(f"[i] İpucu: '{trigger}' tetikleyicisini promptunuza ekleyin.")
                    if isinstance(lp, tuple):
                        # Çift uzman (Wan2.2 high+low noise) LoRA
                        hi_path, lo_path = lp
                        print(f"[+] Kalite LoRA (çift uzman): {os.path.basename(hi_path)} + {os.path.basename(lo_path)}  (scale={kscale})")
                        pipe.load_lora_weights(LORA_DIR, weight_name=os.path.basename(hi_path), adapter_name="quality_hi")
                        pipe.load_lora_weights(LORA_DIR, weight_name=os.path.basename(lo_path), adapter_name="quality_lo",
                                               load_into_transformer_2=True)
                        pipe.set_adapters(["quality_hi", "quality_lo"], adapter_weights=[kscale, kscale])
                    elif os.path.exists(lp):
                        if model_key.startswith("wan22"):
                            # Wan2.2 MoE: renk/stil low-noise uzmanında (transformer_2) oluşur.
                            # Tek dosyalı LoRA her iki uzmana da yüklenir.
                            print(f"[+] Kalite LoRA (wan22, her iki uzman): {preset['local']}  (scale={kscale})")
                            pipe.load_lora_weights(LORA_DIR, weight_name=preset["local"], adapter_name="quality")
                            pipe.load_lora_weights(LORA_DIR, weight_name=preset["local"], adapter_name="quality_2",
                                                   load_into_transformer_2=True)
                            pipe.set_adapters(["quality", "quality_2"], adapter_weights=[kscale, kscale])
                        else:
                            print(f"[+] Kalite LoRA: {preset['local']}  (scale={kscale})")
                            pipe.load_lora_weights(LORA_DIR, weight_name=preset["local"], adapter_name="quality")
                            pipe.set_adapters(["quality"], adapter_weights=[kscale])
                    else:
                        print("[!] Kalite LoRA dosyası bulunamadı (pod dışı?), atlanıyor.")
            except Exception as e:
                print(f"[!] Kalite LoRA yüklenemedi ({e}), atlanıyor.")

    print(f"[i] Model hazır ({time.time() - t0:.0f} sn)")
    _YUKLU.clear()
    _YUKLU[model_key] = (pipe, fast)
    return pipe, fast


def run_wan(model_key, args, image=None):
    from diffusers import UniPCMultistepScheduler

    pipe, fast = load_wan(model_key, args)

    if image is not None:
        width, height = i2v_size(image, args.resolution)
        image = image.convert("RGB").resize((width, height))
    else:
        width, height = 1280, 720  # 1080p de 720p üretilir, sonra hd60.py ile büyütülür
        if args.dikey:
            width, height = height, width
    # flow_shift: 720p için 5.0 önerilir
    shift = 5.0
    pipe.scheduler = UniPCMultistepScheduler.from_config(pipe.scheduler.config, flow_shift=shift)
    hizlandir.karo_ayarla(pipe, width, height, {"acik": True, "kapali": False}.get(args.karo))

    frames = args.frames or 81  # 81 kare @16fps ~ 5 saniye
    frames = ((frames - 1) // 4) * 4 + 1  # Wan 4k+1 kare ister
    gen = torch.Generator("cpu").manual_seed(args.seed)
    is22 = model_key.startswith("wan22")
    cfg = args.guidance or (1.0 if fast else 4.0 if is22 else 5.0)
    if args.negative and cfg <= 1.0:
        print("[!] Uyarı: CFG 1.0 (hızlı mod) iken negatif prompt etkisizdir. Etkili olması için --yavas kullanın.")
    cfg2 = args.guidance or (1.0 if fast else 3.0)

    n_steps = args.steps or (4 if fast else 40 if is22 else 50)
    if getattr(args, "degisken_cfg", False) and not fast:
        if is22:
            # Wan2.2 MoE: boundary_ratio zaten adımları ikiye böler.
            # Yüksek gürültü uzmanı (transformer) → CFG'li, düşük gürültü uzmanı (transformer_2) → CFG'siz.
            kw_cfg = {"guidance_scale": cfg, "guidance_scale_2": 1.0}
            print(f"[i] Değişken CFG: Wan2.2 yüksek gürültü {cfg:.1f}, düşük gürültü 1.0")
        else:
            print("[!] --degisken-cfg yalnızca Wan2.2 (A14B) ile çalışır; Wan2.1 için atlanıyor.")
            kw_cfg = {"guidance_scale": cfg}
    else:
        kw_cfg = {"guidance_scale": cfg}
    kw = dict(
        **hizlandir.metin_kodla(pipe, args.prompt, args.negative or WAN_NEGATIVE,
                                cfg_var=cfg > 1.0 or (is22 and cfg2 > 1.0)),
        height=height,
        width=width,
        num_frames=frames,
        num_inference_steps=n_steps,
        generator=gen,
        **kw_cfg,
    )
    if is22 and "guidance_scale_2" not in kw:
        kw["guidance_scale_2"] = cfg2
    if image is not None:
        kw["image"] = image
    out = hizlandir.calistir(pipe, kw, args.vae)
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
        args.resolution = s.get("cozunurluk", "720p")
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
        # kullanıcının "olmasın" dediği öğeler + kadraj negatifi (yalnız CFG > 1'de etkili)
        ek = [x.strip() for x in s.get("negatif_ek", "").split(",") if x.strip() and x.strip() not in args.negative]
        if ek:
            args.negative = f"{args.negative}, {', '.join(ek)}"
    gc.collect()


def uret_ve_kaydet(model_key, args):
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
        # CogVideoX-2B yerel 720x480 üretir; en düşük çözünürlük 720p olduğu için 720 yüksekliğe büyütülür
        from PIL import Image as _I
        frames = [f.resize((round(f.width * 720 / f.height) // 2 * 2, 720), _I.LANCZOS) for f in frames]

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

    return path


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
    p.add_argument("--resolution", default=None, choices=["720p", "1080p"],
                   help="720p (varsayılan) ya da 1080p (720p üretim + Real-ESRGAN büyütme ve 60 fps, --hd60 ile aynı)")
    p.add_argument("--frames", type=int, default=0, help="Kare sayısı (0 = modelin varsayılanı)")
    p.add_argument("--steps", type=int, default=0, help="Adım sayısı (0 = varsayılan: hızlı modda 4, normalde 50)")
    p.add_argument("--guidance", type=float, default=0.0, help="CFG ölçeği (0 = modelin varsayılanı)")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--kalite-lora", dest="kalite_lora", default="",
                   choices=list(QUALITY_LORAS.keys()),
                   help="Topluluk kalite LoRA'sı: detay|realism|fusionx (Wan2.1) veya polyhedron|instareal|vintage_sinematik (Wan2.2)")
    p.add_argument("--kalite-scale", dest="kalite_scale", type=float, default=0.0,
                   help="Kalite LoRA ağırlığı (0 = ön tanımlı; detay≈0.6, realism≈0.8, fusionx≈1.0)")
    p.add_argument("--yavas", dest="fast", action="store_false", help="Hızlı modu kapat (eski 50 adımlı üretim)")
    p.add_argument("--i2v-720p", dest="i2v_720p", action="store_true",
                   help="Wan2.1-I2V için 720P ağırlığını kullan (~33 GB bf16 ek indirme). Varsayılan ağırlık 480p'de eğitildi; "
                        "720p çıktıda kalite kaybı olabilir, bu bayrak daha iyi sonuç verir")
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
    p.add_argument("--yerlesim", default="offload", choices=["offload", "gpu", "auto"],
                   help="gpu: dönüştürücü GPU'da kalır, metin kodlayıcı gerektiğinde gelir (A40 için önerilen)")
    p.add_argument("--fp8", action="store_true", help="Ağırlıkları VRAM'de fp8 sakla (yalnızca bellek; A40'ta hız kazandırmaz)")
    p.add_argument("--vae", default="tam", choices=["tam", "bf16", "hizli"],
                   help="tam: fp32 Wan VAE | bf16: aynı VAE daha hızlı | hizli: LightTAE (önizleme, kalite biraz düşer)")
    p.add_argument("--karo", default="oto", choices=["oto", "acik", "kapali"], help="VAE karolama (oto: yalnızca 720p'de)")
    p.add_argument("--degisken-cfg", dest="degisken_cfg", action="store_true",
                   help="Değişken CFG zamanlaması: ilk yarı yüksek CFG → ikinci yarı 1.0 (daha doğal hareket, 50 adım gerekir)")
    p.add_argument("--sinir-orani", dest="sinir_orani", type=float, default=0.0,
                   help="Wan2.2 MoE sınır oranı: yüksek/düşük gürültü uzmanı geçiş noktası (0 = varsayılan: T2V 0.875, I2V 0.9). "
                        "Artırmak (ör. 0.95) daha fazla adımı düşük gürültü uzmanına verir → daha yumuşak hareket.")
    p.add_argument("--turbo", action="store_true",
                   help="Kalite kaybı olmayan/çok az olan hızlandırmalar: --yerlesim auto --sage --vae bf16")
    p.add_argument("--toplu", default="", help="Her satırı ayrı prompt olan metin dosyası; model bir kez yüklenir")
    p.add_argument("--out", default="outputs", help="Çıktı klasörü")
    args = p.parse_args()
    if args.sinir_orani and not (0.0 < args.sinir_orani < 1.0):
        raise SystemExit(f"--sinir-orani {args.sinir_orani} geçersiz: 0 < değer < 1 olmalı (örn. 0.95)")
    if args.turbo:
        if args.yerlesim == "offload":
            args.yerlesim = "auto"
        args.sage = True
        if args.vae == "tam":
            args.vae = "bf16"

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
    if args.gelistir and args.toplu:
        print("[!] --gelistir --toplu ile birlikte çalışmaz; toplu dosyadaki promptlar olduğu gibi kullanılıyor.")
    elif args.gelistir and args.prompt:
        gelistir_uygula(args)
    if args.resolution is None:
        args.resolution = "720p"
    if args.resolution == "1080p":
        args.hd60 = True  # 1080p = 720p üretim + büyütme (dürüst etiket)
    toplu = []
    if args.toplu:
        with open(args.toplu, encoding="utf-8") as f:
            toplu = [x.strip() for x in f if x.strip() and not x.lstrip().startswith("#")]
        if not toplu:
            raise SystemExit(f"{args.toplu} içinde prompt yok")
        args.prompt = toplu[0]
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

    if toplu:
        if not model_key.startswith("wan") or args.ilk_kare:
            raise SystemExit("--toplu yalnızca Wan modelleriyle ve --ilk-kare olmadan çalışır")
        yollar = []
        t_hepsi = time.time()
        for i, pr in enumerate(toplu, 1):
            print(f"\n=== {i}/{len(toplu)}: {pr[:80]}")
            args.prompt = pr
            yollar.append(uret_ve_kaydet(model_key, args))
        print(f"\n[✓] {len(yollar)} video bitti ({time.time() - t_hepsi:.0f} sn, model bir kez yüklendi)")
        return yollar[-1]
    path = uret_ve_kaydet(model_key, args)
    gc.collect()
    torch.cuda.empty_cache()
    return path


if __name__ == "__main__":
    main()
