"""Wan2.1 pipeline yükleme ve LoRA entegrasyonu."""
import os
import time

import torch

import config
import state


def _hf_model_cached(model_id: str) -> bool:
    name = model_id.replace("/", "--")
    return os.path.isdir(os.path.join(config.HF_HOME, "hub", f"models--{name}"))


def load_model():
    os.environ["HF_HOME"] = config.HF_HOME
    from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanPipeline

    major = torch.cuda.get_device_capability(0)[0] if torch.cuda.is_available() else 0
    dtype = torch.bfloat16 if major >= 8 else torch.float16

    vram = torch.cuda.get_device_properties(0).total_memory / 1024**3
    print(f"[server] GPU: {torch.cuda.get_device_name(0)}  VRAM: {vram:.0f} GB  dtype: {dtype}")

    if _hf_model_cached(config.MODEL_1B3_ID):
        model_id  = config.MODEL_1B3_ID
        lora_path = config.LORA_1B3 if os.path.exists(config.LORA_1B3) else None
        print("[server] 1.3B modeli bulundu -- hizli mod")
    else:
        model_id  = config.MODEL_14B_ID
        lora_path = config.LORA_14B if os.path.exists(config.LORA_14B) else None
        print("[server] 1.3B cache'de yok, 14B kullaniliyor")

    _cached = _hf_model_cached(model_id)
    _lfo = {"local_files_only": True} if _cached else {}
    if _lfo:
        print("[server] Önbellekten yükleniyor (local_files_only, HF HTTP atlanıyor)")
    else:
        print("[server] Model önbellekte yok, HF'den indirilecek")

    print(f"[server] {model_id} yukleniyor ...")
    t0 = time.time()

    t_vae = time.time()
    vae = AutoencoderKLWan.from_pretrained(
        model_id, subfolder="vae", torch_dtype=torch.float32,
        low_cpu_mem_usage=True, **_lfo,
    )
    print(f"[server] VAE okundu ({time.time()-t_vae:.1f} s)")

    t_pipe = time.time()
    pipe = WanPipeline.from_pretrained(
        model_id, vae=vae, torch_dtype=dtype,
        low_cpu_mem_usage=True, **_lfo,
    )
    print(f"[server] Pipeline CPU'da ({time.time()-t_pipe:.1f} s)")

    t_cuda = time.time()
    pipe.to("cuda")
    print(f"[server] GPU'ya tasindi ({time.time()-t_cuda:.1f} s)")
    try:
        pipe.vae.enable_tiling()
    except Exception:
        pass

    pipe.scheduler = UniPCMultistepScheduler.from_config(
        pipe.scheduler.config, flow_shift=3.0
    )

    if lora_path:
        try:
            pipe.load_lora_weights(lora_path)
            pipe.fuse_lora(lora_scale=1.0)
            state.USING_LORA = True
            print(f"[server] LightX2V LoRA yuklendi: {lora_path}")
        except Exception as e:
            print(f"[server] LoRA yuklenemedi, devam: {e}")
    else:
        print("[server] LoRA bulunamadi, standart modelle devam")

    state.PIPE         = pipe
    state.ACTIVE_MODEL = model_id
    print(f"[server] Pipeline hazir  ({time.time()-t0:.0f} s toplam)  model={model_id}  LoRA={state.USING_LORA}")
