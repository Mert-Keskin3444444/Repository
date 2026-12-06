#!/usr/bin/env python3
"""
Metinden video üretimi (text-to-video) — Wan2.2 / Wan2.1 + CogVideoX-2B yedek.

GPU'yu otomatik algılar ve sığan en iyi modeli seçer:
  * >= 40 GB VRAM (A40, A100, H100)  -> Wan2.1-T2V-14B (en iyi kalite)
  * >= 20 GB VRAM (RTX 3090/4090, A5000, L4 24GB) -> Wan2.1-T2V-14B, CPU offload ile
  *  <  20 GB VRAM (Colab T4 16 GB)  -> CogVideoX-2B (float16, offload ile)

Wan 2.2 modelleri elle seçilebilir (otomatik seçime dahil değil):
  * wan22-14b: ~40 GB VRAM  |  wan22-5b: ~24 GB VRAM

Kalite modları (A40 / 48 GB için tahmini süreler, 5 sn klip):
  Hızlı (varsayılan) : --model wan14b                        → 480p, ~1-2 dk
  Yüksek çözünürlük  : --model wan22-14b --resolution 720p   → 720p native, ~3-4 dk
  Maksimum kalite    : --model wan22-14b --maks               → 720p + SeedVR2 1080p, ~25-30 dk
  Seedance benzeri   : --seedance-stil --prompt "..."         → Wan2.2 + LoRA + renk düzeltme

Örnek:
  python generate.py --prompt "A red fox running through snowy forest, cinematic"
  python generate.py --seedance-stil --prompt "..."           # Seedance benzeri çıktı
  python generate.py --model wan22-14b --maks --prompt "..."  # En yüksek kalite
  python generate.py --model wan22-14b --resolution 720p --hd60s --prompt "..."  # Eşdeğer
  python generate.py --model wan22-14b --prompt "..."   # Wan 2.2 14B, 480p
  python generate.py --model wan1.3b   --prompt "..."   # elle model seçimi
  python generate.py --human-preset dogal_yuruyus --prompt "kadın parkta yürüyor"  # insansı yürüyüş
  python generate.py --human-preset dans_serbest --camera-preset smooth_tracking --prompt "..."
"""
import argparse
import gc
import os
import subprocess
import sys
import tempfile
import time

import torch

# torch < 2.5 + diffusers >= 0.35: SDPA 'enable_gqa' TypeError'ını önler (bkz. video/hizlandir.py sdpa_uyumlu).
try:
    _torch_eski = tuple(int(x) for x in torch.__version__.split("+")[0].split(".")[:2]) < (2, 5)
except (AttributeError, ValueError):  # GPU'suz CI'daki sahte torch
    _torch_eski = False
if _torch_eski:
    import torch.nn.functional as _F
    if not getattr(_F.scaled_dot_product_attention, "_enable_gqa_uyumlu", False):
        _sdpa_asil = _F.scaled_dot_product_attention

        def _sdpa_uyumlu(*args, enable_gqa=False, **kwargs):
            if enable_gqa:
                raise RuntimeError("enable_gqa=True torch < 2.5'te desteklenmiyor")
            return _sdpa_asil(*args, **kwargs)

        _sdpa_uyumlu._enable_gqa_uyumlu = True
        _F.scaled_dot_product_attention = _sdpa_uyumlu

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
        "models": ["wan22-14b"],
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
        "models": ["wan22-14b"],
        "desc": "Wan2.2 gerçekçilik artırıcı (çift uzman) — 'Instareal' trigger, strength 0.8–1.0",
        "license": "Instara Fair Use License — kişisel/ticari ücretsiz, yeniden satış yasak",
    },
    "vintage_sinematik": {
        "repo": "artificialguybr/Vintage-Cinematic-Redmond-Wan22",
        "file": "Vintage-Cinematic-Redmond-WAN22.safetensors",
        "local": "Vintage-Cinematic-Redmond-WAN22.safetensors",
        "scale": 0.85,
        "trigger": "Vintage Cinematic Color",
        "models": ["wan22-14b"],
        "desc": "Wan2.2 vintage sinematik renk gradyanı — 'Vintage Cinematic Color' trigger, strength 0.7–1.0",
        "license": "cc0-1.0",
    },
}

MODELS = {
    # Wan 2.2 — en yeni açık ağırlıklı seri (Nisan 2026)
    # wan22-14b: MoE mimarisi (transformer + transformer_2), ~40 GB VRAM
    "wan22-14b": "Wan-AI/Wan2.2-T2V-A14B-Diffusers",
    # wan22-5b: TI2V modeli, farklı VAE, 1280×704, 24 fps, ~24 GB VRAM
    "wan22-5b":  "Wan-AI/Wan2.2-TI2V-5B-Diffusers",
    # Wan 2.1 — önceki seri
    "wan14b":    "Wan-AI/Wan2.1-T2V-14B-Diffusers",
    "wan1.3b":   "Wan-AI/Wan2.1-T2V-1.3B-Diffusers",
    # Yedek
    "cogvideox2b": "THUDM/CogVideoX-2b",
}

# Wan2.1 negatif prompt (standart)
WAN_NEGATIVE = (
    "Bright tones, overexposed, static, blurred details, subtitles, style, works, "
    "paintings, images, static, overall gray, worst quality, low quality, JPEG "
    "compression residue, ugly, incomplete, extra fingers, poorly drawn hands, "
    "poorly drawn faces, deformed, disfigured, misshapen limbs, fused fingers, "
    "still picture, messy background, three legs, many people in the background, "
    "walking backwards"
)

# Wan2.2 MoE için genişletilmiş negatif prompt: temporal tutarsızlık + ek artifakt tokenları
WAN22_NEGATIVE = (
    "Bright tones, overexposed, static, blurred details, subtitles, style, works, "
    "paintings, images, static, overall gray, worst quality, low quality, JPEG "
    "compression residue, ugly, incomplete, extra fingers, poorly drawn hands, "
    "poorly drawn faces, deformed, disfigured, misshapen limbs, fused fingers, "
    "still picture, messy background, three legs, many people in the background, "
    "walking backwards, flickering, strobing, temporal inconsistency, jitter, "
    "overexposed highlights, crushed blacks, lens flare, chromatic aberration, "
    "grainy, film grain, noisy, watermark, text, logo, bad anatomy, worst hands, "
    "blurry motion, motion artifacts, compression artifacts, low resolution"
)


def vram_gb():
    if not torch.cuda.is_available():
        return 0.0
    return torch.cuda.get_device_properties(0).total_memory / 1024**3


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


def _negatif(args, varsayilan):
    """Negatif prompt: kullanıcınınki (yoksa modelin varsayılanı) + önayar ekleri.

    --human-preset/--camera-preset ekleri eskiden args.negative'e yazılıyordu; --negative
    verilmemişse bu, WAN_NEGATIVE varsayılanının (bulanık, bozuk el, düşük kalite...)
    yerine yalnızca birkaç hareket teriminin gitmesine yol açıyordu.
    """
    taban = args.negative or varsayilan
    ek = getattr(args, "negative_ek", "")
    return ", ".join(filter(None, [taban, ek])) or None


def _kare_uint8(f):
    """Tek kareyi HxWx3 uint8'e çevirir.

    diffusers Wan/CogVideoX pipeline'larının varsayılan çıktısı output_type="np":
    [0, 1] aralığında float. Doğrudan uint8'e cast edilirse tüm değerler 0'a
    iner ve video tamamen siyah çıkar. PIL ve uint8 diziler olduğu gibi geçer.
    """
    import numpy as np

    a = np.asarray(f)
    if np.issubdtype(a.dtype, np.floating):
        a = (np.clip(a, 0.0, 1.0) * 255.0).round()
    return a.astype("uint8")


def save_video(frames, path, fps):
    """PIL Image listesini MP4 olarak güvenilir şekilde kaydeder.

    Önce imageio + ffmpeg eklentisi dener; başarısız olursa geçici PNG
    dosyaları üzerinden doğrudan ffmpeg subprocess kullanır.
    Sonunda dosya boyutunu doğrular (< 1 KB ise hata fırlatır).
    """
    frames_np = [_kare_uint8(f) for f in frames]

    saved_ok = False
    try:
        import imageio
        # imageio-ffmpeg eklentisi kuruluysa MP4 doğrudan yazılır.
        writer = imageio.get_writer(
            path,
            fps=fps,
            codec="libx264",
            pixelformat="yuv420p",
            quality=8,
        )
        for frame in frames_np:
            writer.append_data(frame)
        writer.close()
        if os.path.exists(path) and os.path.getsize(path) >= 1000:
            saved_ok = True
        else:
            print("[!] imageio çıktısı geçersiz, ffmpeg subprocess'e geçiliyor ...")
    except Exception as e:
        print(f"[!] imageio hatası ({e}), ffmpeg subprocess'e geçiliyor ...")

    if not saved_ok:
        tmpdir = tempfile.mkdtemp()
        try:
            from PIL import Image
            for i, frame in enumerate(frames_np):
                Image.fromarray(frame).save(os.path.join(tmpdir, f"frame_{i:05d}.png"))
            cmd = [
                "ffmpeg", "-y",
                "-framerate", str(fps),
                "-i", os.path.join(tmpdir, "frame_%05d.png"),
                "-c:v", "libx264",
                "-pix_fmt", "yuv420p",
                "-crf", "18",
                path,
            ]
            result = subprocess.run(cmd, capture_output=True, text=True)
            if result.returncode != 0:
                raise RuntimeError(f"ffmpeg başarısız:\n{result.stderr}")
        finally:
            import shutil
            shutil.rmtree(tmpdir, ignore_errors=True)

    if not os.path.exists(path) or os.path.getsize(path) < 1000:
        raise RuntimeError(f"Video kaydedilemedi veya dosya bozuk: {path}")


def run_wan(model_key, args):
    from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanPipeline

    model_id = MODELS[model_key]
    dtype = half_dtype()
    print(f"[+] {model_id} yükleniyor (dtype={dtype}) ...")
    vae = AutoencoderKLWan.from_pretrained(model_id, subfolder="vae", torch_dtype=torch.float32)
    if model_key == "wan22-14b":
        from diffusers import WanTransformer3DModel
        print("[+] transformer_1 yukleniyor (staged)...")
        t1 = WanTransformer3DModel.from_pretrained(model_id, subfolder="transformer", torch_dtype=dtype, low_cpu_mem_usage=True)
        t1 = t1.to("cuda")
        print("[+] transformer_2 yukleniyor (staged, CPU)...")
        t2 = WanTransformer3DModel.from_pretrained(model_id, subfolder="transformer_2", torch_dtype=dtype, low_cpu_mem_usage=True)
        print("[+] Pipeline birlestiriliyor (pre-loaded transformers)...")
        pipe = WanPipeline.from_pretrained(model_id, transformer=t1, transformer_2=t2, vae=vae, torch_dtype=dtype)
    else:
        pipe = WanPipeline.from_pretrained(model_id, vae=vae, torch_dtype=dtype)

    # LightX2V LoRA yalnızca Wan2.1-14B için eğitilmiş; Wan2.2 mimarisiyle uyumsuz
    fast = args.fast and model_key == "wan14b" and os.path.exists(FAST_LORA)
    if fast:
        # lightx2v adım+CFG damıtma LoRA'sı: 50 adım yerine 4 adım, CFG yok -> ~20 kat hızlı
        print("[+] Hızlı mod: lightx2v 4 adım LoRA yükleniyor ...")
        pipe.load_lora_weights(os.path.dirname(FAST_LORA), weight_name=os.path.basename(FAST_LORA), adapter_name="lightx2v")
        pipe.set_adapters(["lightx2v"], adapter_weights=[1.0])
        pipe.fuse_lora(lora_scale=1.0)
        pipe.unload_lora_weights()

    # Kullanıcı tarafından verilen özel LoRA yükle (--lora argümanı)
    # Etkin adapter listesi: set_adapters her cagrida listeyi DEGISTIRIR; ozel ve
    # kalite LoRA'si birlikte verilirse ikisi de etkin kalmali.
    active_adapters, active_weights = [], []
    custom_lora = getattr(args, "lora", None)
    if custom_lora and model_key.startswith("wan"):
        if os.path.exists(custom_lora):
            lora_scale = getattr(args, "lora_scale", 1.0)
            print(f"[+] Özel LoRA yükleniyor: {custom_lora}  (scale={lora_scale}) ...")
            pipe.load_lora_weights(
                os.path.dirname(custom_lora),
                weight_name=os.path.basename(custom_lora),
                adapter_name="custom",
            )
            active_adapters.append("custom"); active_weights.append(lora_scale)
            pipe.set_adapters(active_adapters, adapter_weights=active_weights)
        else:
            print(f"[!] Uyarı: LoRA dosyası bulunamadı, atlanıyor: {custom_lora}")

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
                        active_adapters += ["quality_hi", "quality_lo"]; active_weights += [kscale, kscale]
                        pipe.set_adapters(active_adapters, adapter_weights=active_weights)
                    elif os.path.exists(lp):
                        if model_key.startswith("wan22"):
                            # Wan2.2 MoE: renk/stil low-noise uzmanında (transformer_2) oluşur.
                            # Tek dosyalı LoRA her iki uzmana da yüklenir.
                            print(f"[+] Kalite LoRA (wan22, her iki uzman): {preset['local']}  (scale={kscale})")
                            pipe.load_lora_weights(LORA_DIR, weight_name=preset["local"], adapter_name="quality")
                            pipe.load_lora_weights(LORA_DIR, weight_name=preset["local"], adapter_name="quality_2",
                                                   load_into_transformer_2=True)
                            active_adapters += ["quality", "quality_2"]; active_weights += [kscale, kscale]
                        else:
                            print(f"[+] Kalite LoRA: {preset['local']}  (scale={kscale})")
                            pipe.load_lora_weights(LORA_DIR, weight_name=preset["local"], adapter_name="quality")
                            active_adapters.append("quality"); active_weights.append(kscale)
                        pipe.set_adapters(active_adapters, adapter_weights=active_weights)
                    else:
                        print("[!] Kalite LoRA dosyası bulunamadı (pod dışı?), atlanıyor.")
            except Exception as e:
                print(f"[!] Kalite LoRA yüklenemedi ({e}), atlanıyor.")

    width, height = (1280, 720) if args.resolution == "720p" else (832, 480)
    # flow_shift: 720p için 5.0, 480p için 3.0 önerilir
    shift = 5.0 if (fast or args.resolution == "720p") else 3.0
    pipe.scheduler = UniPCMultistepScheduler.from_config(pipe.scheduler.config, flow_shift=shift)

    if model_key == "wan22-14b":
        import gc as _gc
        _pipe_ref = pipe
        _swap_done = [False]
        _gecis = [None]  # transformer'ın (yüksek gürültü) kullandığı adım sayısı; pipe çağrısından önce hesaplanır

        def _uzman_degistir(i):
            _swap_done[0] = True
            print(f"[swap] after step {i+1}; VRAM {torch.cuda.memory_allocated()/1e9:.1f}GB")
            torch.cuda.synchronize()
            _t1_ref = _pipe_ref.transformer
            if _t1_ref is not None:
                for _p in _t1_ref.parameters():
                    _p.data = torch.empty(0)
                _gc.collect(); torch.cuda.empty_cache()
                print(f"[swap] t1 params zeroed; VRAM {torch.cuda.memory_allocated()/1e9:.1f}GB")
            _pipe_ref.transformer = None
            _gc.collect(); torch.cuda.empty_cache()
            print(f"[swap] t1 freed; VRAM {torch.cuda.memory_allocated()/1e9:.1f}GB; t2->CUDA...")
            _pipe_ref.transformer_2.to('cuda'); _gc.collect(); torch.cuda.empty_cache()
            try: _pipe_ref.vae.to('cuda')
            except Exception as _e: print(f"[swap] vae cuda err: {_e}")
            print(f"[swap] t2+VAE on CUDA: {torch.cuda.memory_allocated()/1e9:.1f}GB VRAM")

        def _step_end_callback(pipe_cb, i, t, callback_kwargs):
            # Geçiş adımı sabit değil: çözünürlüğe (flow_shift), adım sayısına ve --sinir-orani'na
            # göre değişir. Sabit "7. adım" 720p/--maks'ta silinmiş transformer'ı çağırıp çöküyordu.
            if not _swap_done[0] and _gecis[0] is not None and i == _gecis[0] - 1:
                _uzman_degistir(i)
            return callback_kwargs
        del t1, t2
        _gc.collect(); torch.cuda.empty_cache()
        if hasattr(pipe, 'text_encoder') and pipe.text_encoder is not None:
            try:
                pipe.text_encoder.to('cuda')
                _gc.collect(); torch.cuda.empty_cache()
                print(f"[i] text_encoder to CUDA (RAM relief); VRAM {vram_gb():.1f}GB")
            except Exception as _e:
                print(f"[i] text_encoder cuda move err: {_e}")
        print(f"[i] wan22-14b split-VRAM ready: t1+text_enc on CUDA={vram_gb():.0f}GB VRAM, t2 on CPU")
    elif model_key == "wan14b":
        # VRAM eşiği: 480p model ~40 GB tutar, A40 (48 GB) içine sığar.
        need = 44 if args.resolution == "480p" else 50
        if vram_gb() >= need:
            pipe.to("cuda")
        else:
            print(f"[i] VRAM {vram_gb():.0f} GB < {need} GB -> CPU offload açık (daha yavaş ama sığar)")
            pipe.enable_model_cpu_offload()
    else:
        if vram_gb() >= 20:
            pipe.to("cuda")
        else:
            print(f"[i] VRAM {vram_gb():.0f} GB < 20 GB -> CPU offload açık (daha yavaş ama sığar)")
            pipe.enable_model_cpu_offload()
    try:
        pipe.vae.enable_tiling()
    except Exception:
        pass

    # Varsayılan: 25 kare (Wan 4k+1 kuralı: 25 = 4*6+1 — geçerli)
    frames = args.frames or 25
    frames = ((frames - 1) // 4) * 4 + 1  # Wan 4k+1 kare ister
    gen = torch.Generator("cpu").manual_seed(args.seed)
    _guidance_explicit = args.guidance is not None
    cfg = args.guidance if _guidance_explicit else (1.0 if fast else 5.0)
    n_steps = args.steps or (4 if fast else 20)

    is22 = model_key == "wan22-14b"
    cfg2 = getattr(args, "cfg2", 0.0)
    sinir = getattr(args, "sinir_orani", 0.0)
    if is22 and sinir:
        try:
            pipe.register_to_config(boundary_ratio=sinir)
            print(f"[i] Sınır oranı: {sinir:.3f} (varsayılan: 0.875)")
        except Exception as e:
            print(f"[!] Sınır oranı ayarlanamadı ({e}), varsayılan kullanılıyor.")
    # Wan2.2 varsayılan CFG 4.5 (topluluk testi: 5.0 aşırı keskin, 4.5 daha iyi ayrıntı/hareket dengesi).
    # Yalnızca kullanıcı açıkça --guidance belirtmemişse uygulanır; açık değer her zaman korunur.
    if not _guidance_explicit and is22 and not fast:
        cfg = 4.5

    if getattr(args, "degisken_cfg", False) and not fast:
        if is22:
            g2 = cfg2 if cfg2 > 0 else 1.0
            kw_cfg = {"guidance_scale": cfg, "guidance_scale_2": g2}
            print(f"[i] Değişken CFG: Wan2.2 yüksek gürültü {cfg:.1f}, düşük gürültü {g2:.1f}")
        else:
            print("[!] --degisken-cfg yalnızca Wan2.2 (A14B) ile çalışır; Wan2.1 için atlanıyor.")
            kw_cfg = {"guidance_scale": cfg}
    elif is22 and pipe.transformer_2 is not None:
        g2 = cfg2 if cfg2 > 0 else 1.0
        kw_cfg = {"guidance_scale": cfg, "guidance_scale_2": g2}
        print(f"[i] Wan2.2 çift rehberlik: guidance={cfg:.1f} guidance_2={g2:.1f}")
    elif is22:
        kw_cfg = {"guidance_scale": cfg}
        print(f"[i] Wan2.2 tek uzman modu: guidance={cfg:.1f}")
    else:
        kw_cfg = {"guidance_scale": cfg}

    _cb = {}
    if model_key == "wan22-14b" and "_step_end_callback" in vars():
        # pipe() aynı set_timesteps'i yeniden yapar; burada yalnızca geçiş adımını önceden öğreniyoruz.
        pipe.scheduler.set_timesteps(n_steps)
        _gecis[0] = uzman_gecis_adimi(pipe.scheduler.timesteps, pipe.config.boundary_ratio,
                                      pipe.scheduler.config.num_train_timesteps)
        print(f"[i] Wan2.2 uzman geçişi: {_gecis[0]}/{n_steps} adım yüksek gürültü uzmanında")
        if _gecis[0] == 0:
            _uzman_degistir(-1)  # ilk adım bile düşük gürültü uzmanında: t2'yi baştan GPU'ya al
        _cb = {"callback_on_step_end": _step_end_callback,
               "callback_on_step_end_tensor_inputs": []}
    # Wan2.2 için gelişmiş negatif prompt; Wan2.1 için standart
    _neg_default = WAN22_NEGATIVE if is22 else WAN_NEGATIVE

    out = pipe(
        prompt=args.prompt,
        negative_prompt=_negatif(args, _neg_default),
        height=height,
        width=width,
        num_frames=frames,
        num_inference_steps=n_steps,
        output_type="pil",
        generator=gen,
        **kw_cfg,
        **_cb,
    ).frames[0]
    return out, 16


def uzman_gecis_adimi(timesteps, boundary_ratio, num_train_timesteps):
    """Wan2.2 MoE: yüksek gürültü uzmanının (transformer) çalıştığı adım sayısı.
    WanPipeline her adımda t >= boundary_ratio * num_train_timesteps ise transformer'ı,
    değilse transformer_2'yi çağırır; zaman adımları azalan sıradadır."""
    if boundary_ratio is None:
        return len(timesteps)
    sinir_t = boundary_ratio * num_train_timesteps
    return sum(1 for t in timesteps if float(t) >= sinir_t)


def run_cogvideox(args):
    from diffusers import CogVideoXPipeline

    model_id = MODELS["cogvideox2b"]
    print(f"[+] {model_id} yükleniyor (float16) ...")
    pipe = CogVideoXPipeline.from_pretrained(model_id, torch_dtype=torch.float16)
    # T4 (16 GB) ve Colab RAM'ine sığması için:
    pipe.enable_model_cpu_offload()
    pipe.vae.enable_slicing()
    pipe.vae.enable_tiling()

    frames = args.frames or 25
    frames = min(frames, 49)
    gen = torch.Generator("cpu").manual_seed(args.seed)
    out = pipe(
        prompt=args.prompt,
        negative_prompt=_negatif(args, None),
        num_frames=frames,
        num_inference_steps=args.steps or 4,
        guidance_scale=args.guidance or 6.0,
        generator=gen,
    ).frames[0]
    return out, 8


def main():
    p = argparse.ArgumentParser(description="Wan2.2 / Wan2.1 / CogVideoX-2B text-to-video")
    p.add_argument("--prompt", required=True, help="Videonun İngilizce açıklaması (en iyi sonuç İngilizce verir)")
    p.add_argument("--negative", default="", help="İstenmeyen şeyler (boş = varsayılan)")
    p.add_argument("--model", default="auto", choices=["auto", *MODELS.keys()])
    p.add_argument("--resolution", default="480p", choices=["480p", "720p"], help="Sadece Wan için")
    p.add_argument("--frames", type=int, default=0, help="Kare sayısı (0 = 25)")
    p.add_argument("--steps", type=int, default=0, help="Adım sayısı (0 = 4 hızlı / 50 maks / 20 yavaş)")
    p.add_argument("--guidance", type=float, default=None, help="CFG ölçeği (varsayılan: hızlı modda 1.0, normal modda 5.0)")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--lora", default="", help="Özel LoRA dosya yolu (.safetensors veya .pt)")
    p.add_argument("--lora-scale", dest="lora_scale", type=float, default=1.0, help="LoRA ağırlık katsayısı (0.0-1.0, varsayılan: 1.0)")
    p.add_argument("--kalite-lora", dest="kalite_lora", default="",
                   choices=list(QUALITY_LORAS.keys()),
                   help="Kalite LoRA: detay|realism|fusionx (Wan2.1) veya polyhedron|instareal|vintage_sinematik (Wan2.2)")
    p.add_argument("--kalite-scale", dest="kalite_scale", type=float, default=0.0,
                   help="Kalite LoRA ağırlığı (0 = ön tanımlı; detay≈0.6, realism≈0.8, fusionx≈1.0, polyhedron≈0.8, instareal≈0.9, vintage_sinematik≈0.85)")
    p.add_argument("--degisken-cfg", dest="degisken_cfg", action="store_true",
                   help="Değişken CFG zamanlaması: ilk yarı yüksek CFG → ikinci yarı 1.0 (daha doğal hareket)")
    p.add_argument("--cfg2", type=float, default=0.0,
                   help="Wan2.2 ikinci transformer (düşük gürültü) CFG ölçeği (0 = 1.0 varsayılan)")
    p.add_argument("--sinir-orani", dest="sinir_orani", type=float, default=0.0,
                   help="Wan2.2 MoE sınır oranı: yüksek/düşük gürültü uzmanı geçiş noktası (0 = varsayılan: 0.875). "
                        "Artırmak (ör. 0.95) daha fazla adımı düşük gürültü uzmanına verir → daha yumuşak hareket.")
    p.add_argument("--renk-duzelt", dest="renk_duzelt", action="store_true",
                   help="Son videoya Seedance benzeri sinematik renk düzeltmesi uygula")
    p.add_argument("--renk-guc", dest="renk_guc", default="orta",
                   choices=["hafif", "orta", "güçlü", "seedance"],
                   help="Renk düzeltme profili (varsayılan: orta; seedance=teal-orange gradyan)")
    p.add_argument("--seedance-stil", dest="seedance_stil", action="store_true",
                   help="Seedance benzeri ön ayar: Wan2.2 + polyhedron LoRA + renk düzeltme + 720p + 20 adım")
    p.add_argument("--yavas", dest="fast", action="store_false", help="Hızlı modu kapat (20 adımlı üretim)")
    p.add_argument("--akici", action="store_true", help="Bitince RIFE ile 32 fps'e akıcılaştır")
    p.add_argument("--hd60", action="store_true", help="Bitince 1080p + sabit 60 fps yap (Real-ESRGAN + RIFE)")
    p.add_argument("--hd60s", action="store_true",
                   help="Bitince SeedVR2 ile 1080p + 60 fps yap (maksimum kalite, ~5× yavaş). "
                        "Önce: bash /workspace/video/seedvr2_kurulum.sh")
    p.add_argument("--maks", action="store_true",
                   help="Maksimum kalite ön ayarı: 720p native + 50 adım + SeedVR2 1080p. "
                        "Eşdeğer: --resolution 720p --yavas --steps 50 --hd60s")
    p.add_argument("--out", default="outputs", help="Çıktı klasörü")
    p.add_argument("--human-preset", dest="human_preset", default="",
                   help="İnsansı hareket önayarı (dogal_yuruyus, dans_serbest, duygu_mutlu, vb. — python human_motion.py --list)")
    p.add_argument("--camera-preset", dest="camera_preset", default="",
                   help="Kamera hareketi önayarı (smooth_tracking, orbit, vb. — python motion_preset.py --list)")
    args = p.parse_args()
    if args.sinir_orani and not (0.0 < args.sinir_orani < 1.0):
        raise SystemExit(f"--sinir-orani {args.sinir_orani} geçersiz: 0 < değer < 1 olmalı (örn. 0.95)")

    # --maks ön ayarı: bireysel bayraklar elle verilmemişse uygula
    if args.maks:
        args.resolution = "720p"
        args.fast = False
        if not args.steps:
            args.steps = 50
        args.hd60s = True

    # --seedance-stil: Seedance benzeri maksimum görsel kalite
    if args.seedance_stil:
        # Model: Wan2.2 (en yüksek kalite), 720p, 20 adım, çift rehberlik
        if args.model == "auto":
            args.model = "wan22-14b"
        args.resolution = "720p"
        args.fast = False
        if not args.steps:
            args.steps = 20
        # SeedVR2 kuruluysa --hd60s, yoksa --hd60 (Real-ESRGAN fallback)
        _seedvr2_cli = "/workspace/apps/SeedVR2/inference_cli.py"
        if os.path.exists(_seedvr2_cli):
            args.hd60s = True
        else:
            args.hd60 = True
            print("[i] Seedance-stil: SeedVR2 kurulu değil, Real-ESRGAN kullanılıyor")
        # Kalite LoRA: polyhedron (cilt/el/göz gerçekçiliği)
        if not args.kalite_lora:
            args.kalite_lora = "polyhedron"
        # Renk düzeltme — Seedance teal-orange profili
        args.renk_duzelt = True
        if getattr(args, "renk_guc", "orta") == "orta":
            args.renk_guc = "seedance"
        # Prompt zenginleştirme: sahne tabanlı otomatik kamera/ışık tokenları
        try:
            from prompt_zenginlestir import zenginlestir as _zenginlestir
            _zengin = _zenginlestir(args.prompt)
            if len(_zengin) > len(args.prompt):
                print(f"[i] Seedance-stil: prompt zenginleştirildi ({len(args.prompt)}→{len(_zengin)} kar)")
                args.prompt = _zengin
        except ImportError:
            # Fallback: sabit kalite tokenları
            kalite_tokenlar = (
                "photorealistic, ultra-detailed, sharp focus, vivid colors, "
                "cinematic lighting, golden hour, 8K, masterpiece"
            )
            if "photorealistic" not in args.prompt.lower():
                args.prompt = args.prompt.rstrip(" ,") + ", " + kalite_tokenlar
                print(f"[i] Seedance-stil: kalite tokenları eklendi → {len(args.prompt)} karakter")

    # --human-preset: İnsansı hareket önayarı uygula
    if getattr(args, "human_preset", ""):
        try:
            from human_motion import apply_human_motion
            args.prompt, _neg_ek = apply_human_motion(args.prompt, args.human_preset)
            if _neg_ek:
                args.negative_ek = ", ".join(filter(None, [getattr(args, "negative_ek", ""), _neg_ek]))
            print(f"[i] İnsansı hareket önayarı: {args.human_preset}")
        except Exception as _e:
            print(f"[!] human_motion yüklenemedi: {_e}")

    # --camera-preset: Kamera hareketi önayarı uygula
    if getattr(args, "camera_preset", ""):
        try:
            from motion_preset import apply_motion_preset
            args.prompt, _neg_ek2 = apply_motion_preset(args.prompt, args.camera_preset)
            if _neg_ek2:
                args.negative_ek = ", ".join(filter(None, [getattr(args, "negative_ek", ""), _neg_ek2]))
            print(f"[i] Kamera önayarı: {args.camera_preset}")
        except Exception as _e:
            print(f"[!] motion_preset yüklenemedi: {_e}")

    if not torch.cuda.is_available():
        raise SystemExit("GPU bulunamadı. Colab'da: Çalışma zamanı > Çalışma zamanı türünü değiştir > T4 GPU.")

    name = torch.cuda.get_device_name(0)
    model_key = pick_model(args.model)
    print(f"[i] GPU: {name} ({vram_gb():.0f} GB) -> model: {model_key}")
    if model_key in ("wan14b", "wan22-14b") and vram_gb() < 20:
        print("[!] Uyarı: Wan 14B için en az 24 GB VRAM önerilir; bellek hatası alabilirsiniz.")
    if model_key in ("wan14b", "wan22-14b") and args.resolution == "480p" and vram_gb() >= 40:
        print("[i] İpucu: Bu kartta --resolution 720p (ya da --maks en yüksek kalite için) de çalışır.")

    t0 = time.time()
    if model_key.startswith("wan"):
        frames, fps = run_wan(model_key, args)
    else:
        frames, fps = run_cogvideox(args)

    os.makedirs(args.out, exist_ok=True)
    path = os.path.join(args.out, f"{model_key}_{time.strftime('%Y%m%d_%H%M%S')}_seed{args.seed}.mp4")
    save_video(frames, path, fps)
    print(f"[✓] Video hazır: {path}  ({time.time() - t0:.0f} sn)")

    if args.akici:
        rife = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rife_interp.py")
        subprocess.run([sys.executable, rife, "--video", path, "--multi", "2"], check=False)
    if args.hd60s or args.hd60:
        hd = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hd60.py")
        upscaler = "seedvr2" if args.hd60s else "esrgan"
        print(f"[+] Büyütücü: {upscaler}  ({'maksimum kalite, ~5× yavaş' if upscaler == 'seedvr2' else 'hızlı'})")
        hd_out = os.path.splitext(path)[0] + "_1080p60.mp4"
        hd_cmd = [sys.executable, hd, "--video", path, "--upscaler", upscaler]
        # generate.py renk uygulayacaksa hd60.py'nin kendi renk adımını atla (çift uygulama önleme)
        if getattr(args, "renk_duzelt", False):
            hd_cmd.append("--no-renk")
        subprocess.run(hd_cmd, check=False)
        # 1080p60 çıktısı renk düzeltme için kullanılır (varsa)
        if os.path.exists(hd_out):
            path = hd_out

    if getattr(args, "renk_duzelt", False):
        renk_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "renk_duzenle.py")
        if os.path.exists(renk_script):
            guc = getattr(args, "renk_guc", "orta")
            renk_out = os.path.splitext(path)[0] + "_renk.mp4"
            r = subprocess.run(
                [sys.executable, renk_script, "--video", path, "--out", renk_out, "--guc", guc],
                check=False,
            )
            if r.returncode == 0 and os.path.exists(renk_out):
                print(f"[✓] Renk düzeltme: {renk_out}")
                path = renk_out
            else:
                print("[!] Renk düzeltme başarısız, orijinal kullanılıyor.")
        else:
            print("[!] renk_duzenle.py bulunamadı; atlanıyor.")

    gc.collect()
    torch.cuda.empty_cache()
    return path


if __name__ == "__main__":
    main()
