import importlib.util
import json
import os
import sys
import threading
import time

import torch

import config
import state


def _i2v_size(image, mod: int = 16):
    """I2V için görüntü boyutunu hesaplar: en-boy oranını korur, mod katı. 480p sabit."""
    w, h = image.size
    max_px = 480 * 832  # MODEL_I2V_ID yalnızca 480P ağırlıkları
    scale = (max_px / (w * h)) ** 0.5
    nw = max(mod, round(w * scale / mod) * mod)
    nh = max(mod, round(h * scale / mod) * mod)
    return nw, nh


# --- Import pre-warm: runs in background so heavy imports are cached
#     when load_model() starts, shaving ~15-20s off model load time.
#     _prewarm_done serializes the background import with load_model's
#     own import to avoid a concurrent-import race (ImportError).
#     I2V modunda atlanır: prewarm T2V importları I2V yüklemesiyle çakışır
#     (AutoencoderKLWan import lock yarışı → ImportError). ---
_prewarm_done = threading.Event()



def _prewarm_imports():
    try:
        from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanPipeline  # noqa: F401
        from diffusers import WanTransformer3DModel  # noqa: F401
        from transformers import T5EncoderModel  # noqa: F401
    except Exception:
        pass
    finally:
        _prewarm_done.set()


_USE_I2V = os.environ.get("USE_I2V", "").strip() not in ("", "0", "false", "False")
if not _USE_I2V:
    threading.Thread(target=_prewarm_imports, daemon=True).start()


# ---------------------------------------------------------------------------
# Transformer snapshot: ilk yüklemede /workspace/wan_snaps/*.safetensors
# olarak kaydedilir, sonraki başlatmalarda doğrudan VRAM'e yüklenir.
# LoRA fuse edilmiş ağırlıklar kaydedilir; LoRA değişince otomatik geçersiz.
# ---------------------------------------------------------------------------
_SNAP_DIR = "/workspace/wan_snaps"
# v2: snapshot artik LoRA fuse + unload_lora_weights sonrasi temiz anahtarlarla
# kaydedilir. v1 snapshot'lari PEFT anahtarlari (base_layer/lora_A) iceriyordu ve
# yuklenince LoRA katmanlari meta tensor kaliyordu -> gecersiz sayilir.
_SNAP_VERSION = 2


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
    if m.get("version") != _SNAP_VERSION:
        print("[server] Snapshot eski sürüm, yeniden oluşturulacak")
        return False
    want = os.path.getmtime(lora_path) if lora_path and os.path.exists(lora_path) else 0
    if abs(m.get("lora_mtime", 0) - want) > 2:
        print("[server] Snapshot geçersiz: LoRA değişti, yeniden oluşturulacak")
        return False
    return True



def _norm_ornegi(pipe):
    """İlk dikkat bloğunun norm_q ağırlığının kopyası (LoRA norm farkı fuse edildi mi ölçmek için)."""
    try:
        for ad, p in pipe.transformer.named_parameters():
            if ad.endswith("attn1.norm_q.weight"):
                return p.detach().clone()
    except Exception:
        pass
    return None

def _save_snap_bg(pipe, model_id: str, lora_path):
    """Background: transformer state_dict → /workspace/wan_snaps/*.safetensors"""
    def _worker():
        nonlocal pipe
        try:
            os.makedirs(_SNAP_DIR, exist_ok=True)
            from safetensors.torch import save_file
            sf, mp = _snap_sf(model_id), _snap_meta_path(model_id)
            t0 = time.time()
            print("[server] Transformer snapshot kaydediliyor (arka plan)...")
            cpu_sd = {k: v.contiguous().cpu() for k, v in pipe.transformer.state_dict().items()}
            # VRAM referansini erken birak: lipsync del state.PIPE yaparken bu thread
            # calisiyorsa pipe referansi VRAM'i tutar ve LatentSync OOM olur.
            pipe = None
            save_file(cpu_sd, sf)
            # LoRA fuse basarisiz olduysa snapshot LoRA'siz: mtime=0 yaz ki sonraki
            # baslatmada "fuse edilmis" sanilip LoRA atlanmasin (gecersiz sayilir)
            lora_mtime = (os.path.getmtime(lora_path)
                          if state.USING_LORA and lora_path and os.path.exists(lora_path) else 0)
            with open(mp, "w") as f:
                json.dump({"model_id": model_id, "lora_mtime": lora_mtime,
                       "version": _SNAP_VERSION,
                       "norm_fused": bool(getattr(state, "FUSED_LORA_NORM", False))}, f)
            print(f"[server] Snapshot kaydedildi: {os.path.getsize(sf)/1e9:.1f}GB, {time.time()-t0:.0f}s")
        except Exception as e:
            print(f"[server] Snapshot kayıt hatası: {e}")
    t = threading.Thread(target=_worker, daemon=True)
    state._SNAP_THREAD = t
    t.start()


def _load_transformer_snap(model_id: str, dtype, _lfo):
    """
    WanTransformer3DModel'i /workspace snapshot'ından doğrudan VRAM'e yükler.
    Başarısızsa None döndürür; çağıran normal yüklemeye düşer.
    """
    try:
        from diffusers import WanTransformer3DModel
        from accelerate import init_empty_weights
        from safetensors.torch import load_file

        t0 = time.time()
        cfg = WanTransformer3DModel.load_config(model_id, subfolder="transformer", **_lfo)

        # init_empty_weights: meta tensors (sıfır bellek), ardından checkpoint doğrudan VRAM'e
        with init_empty_weights():
            transformer = WanTransformer3DModel.from_config(cfg)

        # Not: accelerate.load_checkpoint_in_model kullanilmiyor.
        #  - device_map="auto" (string) -> AttributeError("'str' object has no attribute 'values'")
        #  - dict device_map ile de agirliklar bos modelin fp32 dtype'ina cast edilir:
        #    28.6 GB bf16 snapshot ~57 GB olur, A40'ta OOM (pod q27jlkfhj94619 logu).
        # load_state_dict(assign=True) tensorleri snapshot'taki dtype ile (bf16 + normal
        # yuklemenin fp32 tuttugu modüller) aynen yerlestirir; normal yolla birebir ayni.
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        sd = load_file(_snap_sf(model_id), device=dev)
        # Snapshot baska bir GPU'da (bf16/fp16) olusturulduysa yarim-hassasiyetli
        # tensorleri bu GPU'nun dtype'ina cevir; fp32 tutulan modüllere dokunma.
        for k, v in sd.items():
            if v.dtype in (torch.bfloat16, torch.float16) and v.dtype != dtype:
                sd[k] = v.to(dtype)
        transformer.load_state_dict(sd, strict=True, assign=True)
        del sd
        # Kalici olmayan buffer'lar (init_empty_weights bunlari CPU'da olusturur) ayni cihaza
        transformer = transformer.to(dev)
        # Eksik anahtar varsa parametreler meta'da kalir ve uretimde patlar: reddet
        meta = [n for n, p in transformer.named_parameters() if p.device.type == "meta"]
        if meta:
            raise RuntimeError(f"snapshot eksik: {len(meta)} parametre meta'da (ör. {meta[0]})")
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
        result = net.load_state_dict(sd, strict=False)
        if result.missing_keys:
            # Architecture keys missing from checkpoint → uninitialised weights → corrupt frames.
            # Treat as a load failure so subprocess fallback takes over.
            raise RuntimeError(f"RIFE checkpoint eksik anahtar: {result.missing_keys[:5]}")
        if result.unexpected_keys:
            print(f"[server] RIFE: {len(result.unexpected_keys)} beklenmedik anahtar yok sayildi (teacher/caltime)")
        cap           = torch.cuda.get_device_capability(0)[0] if torch.cuda.is_available() else 0
        half          = cap >= 8
        state.RIFE_NET  = net.eval().cuda()
        state.RIFE_HALF = half
        print(f"[server] RIFE 4.26 yuklendi (in-process, autocast={'fp16' if half else 'off'})")
    except Exception as e:
        print(f"[server] RIFE yuklenemedi — subprocess fallback: {e}")


def _load_i2v_model():
    """USE_I2V=1 ile başlatılınca çağrılır. WanImageToVideoPipeline yükler."""
    os.environ["HF_HOME"] = config.HF_HOME
    from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanImageToVideoPipeline

    model_id = config.MODEL_I2V_ID
    major = torch.cuda.get_device_capability(0)[0] if torch.cuda.is_available() else 0
    dtype = torch.bfloat16 if major >= 8 else torch.float16
    vram  = torch.cuda.get_device_properties(0).total_memory / 1024**3
    print(f"[server] I2V modu — GPU: {torch.cuda.get_device_name(0)}  VRAM: {vram:.0f} GB  dtype: {dtype}")
    print(f"[server] {model_id} yükleniyor (I2V) ...")

    _lfo = {"local_files_only": True} if _hf_model_cached(model_id) else {}
    t0 = time.time()
    vae  = AutoencoderKLWan.from_pretrained(model_id, subfolder="vae", torch_dtype=torch.float32, **_lfo)
    pipe = WanImageToVideoPipeline.from_pretrained(model_id, vae=vae, torch_dtype=dtype, **_lfo)
    # ERR-FOX-05: A40 (48 GB) veya büyük VRAM'de cpu_offload yerine GPU'da tam kal.
    # hizlandir.yerlestir("auto"): >= 40 GB ise "gpu" (pipe.to("cuda")), aksi halde "offload".
    import hizlandir as _hizlandir_i2v
    _yerlesim_i2v = _hizlandir_i2v.yerlestir(pipe, "auto")
    # T2V yolu ile aynı: SageAttention 2 + torch.compile (I2V'de eksikti). Offload'da derleme yok:
    # enable_model_cpu_offload kancaları her adımda ağırlık taşır, derlenmiş blokları yeniden izletir.
    # I2V LoRA fuse: T2V ile aynı desen — yerlestir sonrası, sage_ac/derle öncesi
    state.USING_LORA = False
    state.FUSED_LORA_PATH = None
    state.FUSED_LORA_NORM = False
    _i2v_lora = config.LORA_I2V if os.path.exists(config.LORA_I2V) else None
    if _i2v_lora:
        try:
            _norm_once = _norm_ornegi(pipe)
            pipe.load_lora_weights(_i2v_lora)
            pipe.fuse_lora(lora_scale=1.0)
            pipe.unload_lora_weights()
            state.USING_LORA = True
            state.FUSED_LORA_PATH = _i2v_lora
            _norm_sonra = _norm_ornegi(pipe)
            state.FUSED_LORA_NORM = bool(
                _norm_once is not None and _norm_sonra is not None
                and not torch.equal(_norm_once, _norm_sonra))
            print(f"[server] I2V LightX2V LoRA fuse edildi: {_i2v_lora}")
        except Exception as e:
            print(f"[server] I2V LoRA yüklenemedi, standart devam: {e}")
    else:
        print("[server] I2V LoRA bulunamadı, standart modelle devam")
    _hizlandir_i2v.sage_ac(pipe)
    if _yerlesim_i2v == "gpu":
        _hizlandir_i2v.derle(pipe)
    try:
        pipe.vae.enable_tiling()
        pipe.vae.enable_slicing()
    except Exception:
        pass
    pipe.scheduler = UniPCMultistepScheduler.from_config(pipe.scheduler.config, flow_shift=3.0)

    # enable_attention_slicing() burada da etkisiz (bkz. load_model içindeki not).

    state.PIPE         = pipe
    state.PIPE_IS_I2V  = True
    state.ACTIVE_MODEL = model_id
    print(f"[server] I2V pipeline hazır ({time.time()-t0:.0f} s)  model={model_id}")
    # I2V modunda RIFE yüklenmez: 44B VRAM yetersizliğini önler; video 24fps kalır
    print("[server] I2V modu: RIFE atlanıyor (VRAM tasarrufu)")


def load_model_tracked():
    """load_model'i durum bayraklariyla calistirir; hata /health'te gorunur.
    Arka plan baslangic yuklemesi ve reload'lar bunu kullanir."""
    state._MODEL_LOADING = True
    try:
        load_model()
        state._LOAD_ERROR = ""
        state._PIPE_RELOAD_FAILED = False
    except Exception as exc:
        state._LOAD_ERROR = f"{type(exc).__name__}: {exc}"[:300]
        print(f"[server] HATA: model yuklenemedi: {state._LOAD_ERROR}")
        raise
    finally:
        state._MODEL_LOADING = False


def load_model():
    os.environ["HF_HOME"] = config.HF_HOME

    use_i2v = os.environ.get("USE_I2V", "").strip() not in ("", "0", "false", "False")
    if use_i2v:
        _load_i2v_model()
        return

    # import kilit yarisini onle: prewarm bitmeden import etme
    if not _prewarm_done.wait(timeout=30):
        print("[server] UYARI: prewarm 30s icinde bitmedi, yuklemeye devam ediliyor")

    from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanPipeline

    major = torch.cuda.get_device_capability(0)[0] if torch.cuda.is_available() else 0
    dtype = torch.bfloat16 if major >= 8 else torch.float16

    vram = torch.cuda.get_device_properties(0).total_memory / 1024**3
    print(f"[server] GPU: {torch.cuda.get_device_name(0)}  VRAM: {vram:.0f} GB  dtype: {dtype}")

    if config.SUNUCU_5B:
        model_id  = config.MODEL_5B_ID
        lora_path = None  # 5B için turbo LoRA yok: 30 adım, CFG 5
        print("[server] Wan 2.1-14B diskte yok, Wan2.2-TI2V-5B kullaniliyor (24 fps, 121 kare)")
    elif _hf_model_cached(config.MODEL_1B3_ID):
        model_id  = config.MODEL_1B3_ID
        lora_path = config.LORA_1B3 if os.path.exists(config.LORA_1B3) else None
        print("[server] 1.3B modeli bulundu -- hizli mod")
    elif (os.environ.get("WAN_SERVER_MODEL", "").lower() == "wan22"
          and _hf_model_cached(config.MODEL_22B_ID) and vram >= 70):
        # Yalnızca açıkça istenirse (WAN_SERVER_MODEL=wan22) ve VRAM yeterliyse.
        # Neden opt-in: generate.py --model wan22-14b aynı HF_HOME'a indirdiği için
        # cache'de bulunması "sunucu bunu kullanmalı" demek değildir. A14B iki
        # transformer (~56 GB bf16) + T5 ile 48 GB kartlara sığmaz; LightX2V LoRA'sı
        # olmadığından sunucunun 4 adım / CFG 1.0 varsayılanları da bulanık çıktı verir.
        model_id  = config.MODEL_22B_ID
        lora_path = None  # Wan2.2 MoE: LightX2V LoRA yok
        print("[server] Wan2.2 MoE modeli bulundu -- maksimum kalite modu")
    else:
        model_id  = config.MODEL_14B_ID
        lora_path = config.LORA_14B if os.path.exists(config.LORA_14B) else None
        print("[server] 1.3B/2.2 cache'de yok, 14B kullaniliyor")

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
    if torch.cuda.is_available() and not config.SUNUCU_5B:  # 5B küçük, ayrıca ~10 GB kopya gerekmez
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
                # "cuda" (tek cihaz): pipeline "device-mapped" sayilmaz, boylece
                # 1080p/upscale offload'undaki PIPE.to("cpu") ValueError vermez.
                # "balanced" bir dict map uretir ve .to()/cpu_offload'u yasaklar.
                device_map="cuda", **_lfo,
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

    # Not: enable_attention_slicing() Wan'da etkisizdir (WanTransformer3DModel,
    # AutoencoderKLWan ve UMT5'te set_attention_slice yok); "peak VRAM azaltıldı"
    # günlüğü yanıltıcıydı, kaldırıldı.

    pipe.scheduler = UniPCMultistepScheduler.from_config(
        pipe.scheduler.config, flow_shift=config.FLOW_SHIFT_720P if config.SUNUCU_5B else 3.0
    )

    state.USING_LORA = False
    state.FUSED_LORA_PATH = None  # sinema modu bu LoRA'yı -1 adaptörle iptal eder
    state.FUSED_LORA_NORM = False
    if lora_path and _snap_tr is not None:
        # Snapshot LoRA fuse edilmis agirliklari icerir; ikinci kez fuse etme
        state.USING_LORA = True
        state.FUSED_LORA_PATH = lora_path
        # Dikkat norm farkları da fuse edilmiş mi: meta'da yazar; eski anlık görüntülerde anahtar yok ve
        # pod ölçümü (6 Ara) onların norm farklarını içerdiğini gösterdi -> varsayılan True.
        try:
            with open(_snap_meta_path(model_id)) as _mf:
                state.FUSED_LORA_NORM = bool(json.load(_mf).get("norm_fused", True))
        except Exception:
            state.FUSED_LORA_NORM = True
        print(f"[server] LightX2V LoRA snapshot'ta fuse edilmis: {lora_path}")
    elif lora_path:
        try:
            _norm_once = _norm_ornegi(pipe)
            pipe.load_lora_weights(lora_path)
            pipe.fuse_lora(lora_scale=1.0)
            # PEFT katmanlarini kaldir: fuse edilmis agirlik kalir, state_dict temiz
            # anahtarli olur (snapshot icin) ve istek bazli LoRA'lar cakismaz.
            pipe.unload_lora_weights()
            state.USING_LORA = True
            state.FUSED_LORA_PATH = lora_path
            # diffusers sürümüne göre dikkat norm farkları fuse edilir ya da atılır: ölçerek bil
            _norm_sonra = _norm_ornegi(pipe)
            state.FUSED_LORA_NORM = bool(_norm_once is not None and _norm_sonra is not None
                                         and not torch.equal(_norm_once, _norm_sonra))
            print(f"[server] LightX2V LoRA yuklendi: {lora_path}")
        except Exception as e:
            print(f"[server] LoRA yuklenemedi, devam: {e}")
    else:
        print("[server] LoRA bulunamadi, standart modelle devam")

    # Yerleşim/dikkat/derleme state.PIPE atanmadan ÖNCE: /health PIPE'ı görünce "ready" der ve
    # istek kabul eder; yerleşim sürerken gelen istek metin kodlayıcı taşınırken pipe'ı çağırırdı.
    import hizlandir
    hizlandir.yerlestir(pipe, "gpu")
    hizlandir.nag_kur(pipe)
    hizlandir.sage_ac(pipe)
    hizlandir.derle(pipe)

    state.PIPE         = pipe
    state.ACTIVE_MODEL = model_id
    print(f"[server] Pipeline hazir  ({time.time()-t0:.0f} s toplam)  model={model_id}  LoRA={state.USING_LORA}", flush=True)

    # Snapshot yoksa / geçersizse arka planda kaydet (LoRA fuse sonrası ağırlıkları içerir)
    if _should_save_snap:
        _save_snap_bg(pipe, model_id, lora_path)

    _load_rife()
