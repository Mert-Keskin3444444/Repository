import importlib.util
import json
import os
import sys
import threading
import time

import torch

import config
import state


# --- Import pre-warm: runs in background so heavy imports are cached
#     when load_model() starts, shaving ~15-20s off model load time. ---
def _prewarm_imports():
    try:
        from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanPipeline  # noqa: F401
        from transformers import T5EncoderModel  # noqa: F401
    except Exception:
        pass

threading.Thread(target=_prewarm_imports, daemon=True).start()


# ---------------------------------------------------------------------------
# Transformer snapshot: ilk yüklemede /workspace/wan_snaps/*.safetensors
# olarak kaydedilir, sonraki başlatmalarda doğrudan VRAM'e yüklenir.
# LoRA fuse edilmiş ağırlıklar kaydedilir; LoRA değişince otomatik geçersiz.
# ---------------------------------------------------------------------------
_SNAP_DIR = "/workspace/wan_snaps"


def _snap_sf(model_id: str) -> str:
    return os.path.join(_SNAP_DIR, f"{model_id.replace('/', '--')}.safetensors")


def _snap_meta_path(model_id: str) -> str:
    return os.path.join(_SNAP_DIR, f"{model_id.replace('/', '--')}.json")


def _snap_valid(model_id: str, lora_path) -> bool:
    sf, mp = _snap_sf(model_id), _snap_meta_path(model_id)
    if not os.path.exists(sf) or not os.path.exists(mp):
        return False
    try:
        with open(mp) as f:
            m = json.load(f)
    except Exception:
        return False
    if m.get("model_id") != model_id:
        return False
    want = os.path.getmtime(lora_path) if lora_path and os.path.exists(lora_path) else 0
    if abs(m.get("lora_mtime", 0) - want) > 2:
        print("[server] Snapshot geçersiz: LoRA değişti, yeniden oluşturulacak")
        return False
    return True


def _save_snap_bg(pipe, model_id: str, lora_path):
    """Background: transformer state_dict → /workspace/wan_snaps/*.safetensors"""
    def _worker():
        try:
            os.makedirs(_SNAP_DIR, exist_ok=True)
            from safetensors.torch import save_file
            sf, mp = _snap_sf(model_id), _snap_meta_path(model_id)
            t0 = time.time()
            print("[server] Transformer snapshot kaydediliyor (arka plan)...")
            cpu_sd = {k: v.contiguous().cpu() for k, v in pipe.transformer.state_dict().items()}
            save_file(cpu_sd, sf)
            lora_mtime = os.path.getmtime(lora_path) if lora_path and os.path.exists(lora_path) else 0
            with open(mp, "w") as f:
                json.dump({"model_id": model_id, "lora_mtime": lora_mtime}, f)
            print(f"[server] Snapshot kaydedildi: {os.path.getsize(sf)/1e9:.1f}GB, {time.time()-t0:.0f}s")
        except Exception as e:
            print(f"[server] Snapshot kayıt hatası: {e}")
    threading.Thread(target=_worker, daemon=True).start()


def _load_transformer_snap(model_id: str, dtype, _lfo):
    """
    WanTransformer3DModel'i /workspace snapshot'ından doğrudan VRAM'e yükler.
    Başarısızsa None döndürür; çağıran normal yüklemeye düşer.
    """
    try:
        from diffusers import WanTransformer3DModel
        from accelerate import init_empty_weights, load_checkpoint_in_model

        t0 = time.time()
        cfg = WanTransformer3DModel.load_config(model_id, subfolder="transformer", **_lfo)

        # init_empty_weights: meta tensors (sıfır bellek), ardından checkpoint doğrudan VRAM'e
        with init_empty_weights():
            transformer = WanTransformer3DModel.from_config(cfg)

        load_checkpoint_in_model(
            transformer,
            _snap_sf(model_id),
            device_map="auto",
        )
        transformer = transformer.to(dtype)
        print(f"[server] Transformer snapshot yüklendi ({time.time()-t0:.1f}s)")
        return transformer
    except Exception as e:
        print(f"[server] Transformer snapshot yüklenemedi ({e!r}), normal yükleme yapılacak")
        return None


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
    _pipe_loaded = False
    _should_save_snap = False

    # --- Hızlı yol: transformer snapshot varsa doğrudan VRAM'e yükle ---
    _snap_tr = None
    if torch.cuda.is_available():
        if _snap_valid(model_id, lora_path):
            print("[server] Transformer snapshot mevcut, hızlı yükleme deneniyor...")
            _snap_tr = _load_transformer_snap(model_id, dtype, _lfo)
            if _snap_tr is None:
                _should_save_snap = True  # yükleme başarısız; yeniden oluştur
        else:
            _should_save_snap = True  # snapshot yok veya geçersiz; oluştur

    if _snap_tr is not None:
        try:
            pipe = WanPipeline.from_pretrained(
                model_id, vae=vae, torch_dtype=dtype,
                transformer=_snap_tr,
                low_cpu_mem_usage=True, **_lfo,
            )
            # text_encoder ve vae snapshot yolunda CPU'da kalır; GPU'ya taşı
            pipe.text_encoder = pipe.text_encoder.to("cuda")
            pipe.vae = pipe.vae.to("cuda")
            print(f"[server] Pipeline snapshot ile hazır ({time.time()-t_pipe:.1f} s)")
            _pipe_loaded = True
        except Exception as _snap_pipe_err:
            print(f"[server] Snapshot pipeline hatası ({_snap_pipe_err!r}), normal yüklemeye geçiliyor")
            _snap_tr = None
            _should_save_snap = True

    # --- Normal yol: device_map="balanced" (safetensors → doğrudan VRAM) ---
    if not _pipe_loaded and torch.cuda.is_available():
        try:
            pipe = WanPipeline.from_pretrained(
                model_id, vae=vae, torch_dtype=dtype,
                device_map="balanced", **_lfo,
            )
            print(f"[server] Pipeline VRAM'de (device_map, {time.time()-t_pipe:.1f} s)")
            _pipe_loaded = True
        except Exception as _dm_err:
            print(f"[server] device_map basarisiz ({_dm_err!r}), CPU fallback")

    # --- Fallback: CPU yükle + GPU'ya taşı ---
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

    # Snapshot yoksa / geçersizse arka planda kaydet (LoRA fuse sonrası ağırlıkları içerir)
    if _should_save_snap:
        _save_snap_bg(pipe, model_id, lora_path)

    _load_rife()
