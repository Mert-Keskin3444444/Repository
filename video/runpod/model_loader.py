import importlib.util
import os
import sys
import time

import torch

import config
import state


def _hf_model_cached(model_id: str) -> bool:
    name = model_id.replace("/", "--")
    return os.path.isdir(os.path.join(config.HF_HOME, "hub", f"models--{name}"))


def _load_rife():
    """RIFE 4.26 modelini bellegee yukler (in-process). Basarisizsa subprocess fallback."""
    train_log = os.path.join(config.RIFE_REPO, "train_log")
    flownet   = os.path.join(train_log, "flownet.pkl")
    if not os.path.exists(flownet):
        print("[server] RIFE flownet.pkl bulunamadi — subprocess fallback aktif")
        return
    try:
        if config.RIFE_REPO not in sys.path:
            sys.path.insert(0, config.RIFE_REPO)
        spec = importlib.util.spec_from_file_location(
            "IFNet_HDv3_server", os.path.join(train_log, "IFNet_HDv3.py")
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        net = mod.IFNet()
        sd  = torch.load(flownet, map_location="cpu", weights_only=False)
        sd  = {nk: v for k, v in sd.items()
               for nk in [k.replace("module.", "")]
               if not nk.startswith(("teacher.", "caltime."))}
        net.load_state_dict(sd, strict=True)
        cap           = torch.cuda.get_device_capability(0)[0] if torch.cuda.is_available() else 0
        half          = cap >= 8
        state.RIFE_NET  = net.eval().cuda()
        state.RIFE_HALF = half
        print(f"[server] RIFE 4.26 yuklendi (in-process, autocast={'fp16' if half else 'off'})")
    except Exception as e:
        print(f"[server] RIFE yuklenemedi — subprocess fallback: {e}")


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
    # device_map="balanced": safetensors dosyaları doğrudan VRAM'e okunur,
    # CPU→GPU kopyalama adımı ortadan kalkar (~1-1.5 dk tasarruf).
    # Desteklenmezse otomatik fallback: eski CPU yükleme + pipe.to("cuda").
    _pipe_loaded = False
    if torch.cuda.is_available():
        try:
            pipe = WanPipeline.from_pretrained(
                model_id, vae=vae, torch_dtype=dtype,
                device_map="balanced", **_lfo,
            )
            print(f"[server] Pipeline VRAM'de (device_map, {time.time()-t_pipe:.1f} s)")
            _pipe_loaded = True
        except Exception as _dm_err:
            print(f"[server] device_map basarisiz ({_dm_err!r}), CPU fallback")
    if not _pipe_loaded:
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
    _load_rife()
