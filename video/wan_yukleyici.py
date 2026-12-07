"""Wan boru hattı yükleyici — CLI (generate.py) ve sunucunun (model_loader) ortak kaynağı.

Wan2.1-I2V ve Wan2.2 (T2V/I2V, iki uzman GGUF Q8) boru hatlarını kurar, lightx2v 4 adım
LoRA'larını takar. argparse'a ya da sunucu durumuna bağlı değildir: tüm ayarlar açık
parametredir. Pod'da generate.py ve sunucu modüllerinin yanına indirilir (hizlandir.py gibi).
"""
import os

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

# Eski ad: runpod/generate.py'deki bf16 "wan22-14b" (iki uzman ~56 GB, 48 GB'a sığmadığı için adım
# ortasında VRAM takası gerekiyordu). Aynı model burada GGUF Q8 (~31 GB) olarak takassız yüklenir.
MODEL_TAKMA_AD = {"wan22-14b": "wan22"}

FIRST_FRAME_MODEL = "Tongyi-MAI/Z-Image-Turbo"  # Apache 2.0, ~33 GB indirme, foto-gerçekçi


def uzman_gecis_adimi(timesteps, boundary_ratio, num_train_timesteps=1000):
    """Wan2.2 MoE: yüksek gürültü uzmanının (transformer) çalıştığı adım sayısı.

    WanPipeline her adımda t >= boundary_ratio * num_train_timesteps ise transformer'ı, değilse
    transformer_2'yi çağırır; zaman adımları azalan sıradadır. Geçiş adımı sabit değildir:
    flow_shift (çözünürlük), adım sayısı ve --sinir-orani ile değişir (#139).
    """
    if boundary_ratio is None:
        return len(timesteps)
    sinir_t = boundary_ratio * num_train_timesteps
    return sum(1 for t in timesteps if float(t) >= sinir_t)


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


def load_transformer(model_key, part, dtype):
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


def build_wan_pipe(model_key, dtype, *, i2v_720p=False, sinir_orani=None):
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
            transformer=load_transformer(model_key, "720p" if i2v_720p else "480p", dtype),
        )
    # Wan2.2 A14B: yüksek gürültü uzmanı (kompozisyon) + düşük gürültü uzmanı (detay)
    sinir = sinir_orani or BOUNDARY[model_key]
    experts = dict(
        transformer=load_transformer(model_key, "high", dtype),
        transformer_2=load_transformer(model_key, "low", dtype),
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
