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
"""
import argparse
import json
import gc
import os
import time

import torch

FAST_LORA = "/workspace/loras/wan2.1_t2v_14b_lora_rank64_lightx2v_4step.safetensors"

MODELS = {
    "wan14b": "Wan-AI/Wan2.1-T2V-14B-Diffusers",
    "wan1.3b": "Wan-AI/Wan2.1-T2V-1.3B-Diffusers",
    "cogvideox2b": "THUDM/CogVideoX-2b",
}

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


def run_wan(model_key, args):
    from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanPipeline

    model_id = MODELS[model_key]
    dtype = half_dtype()
    print(f"[+] {model_id} yükleniyor (dtype={dtype}) ...")
    vae = AutoencoderKLWan.from_pretrained(model_id, subfolder="vae", torch_dtype=torch.float32)
    pipe = WanPipeline.from_pretrained(model_id, vae=vae, torch_dtype=dtype)

    fast = args.fast and model_key == "wan14b" and os.path.exists(FAST_LORA)
    if fast:
        # lightx2v adım+CFG damıtma LoRA'sı: 50 adım yerine 4 adım, CFG yok -> ~20 kat hızlı
        print("[+] Hızlı mod: lightx2v 4 adım LoRA yükleniyor ...")
        pipe.load_lora_weights(os.path.dirname(FAST_LORA), weight_name=os.path.basename(FAST_LORA), adapter_name="lightx2v")
        pipe.set_adapters(["lightx2v"], adapter_weights=[1.0])
        pipe.fuse_lora(lora_scale=1.0)
        pipe.unload_lora_weights()

    width, height = (1280, 720) if args.resolution == "720p" else (832, 480)
    if args.dikey:  # 9:16 (YouTube Shorts / Reels / TikTok)
        width, height = height, width
    # flow_shift: 720p için 5.0, 480p için 3.0 önerilir
    shift = 5.0 if (fast or args.resolution == "720p") else 3.0
    pipe.scheduler = UniPCMultistepScheduler.from_config(pipe.scheduler.config, flow_shift=shift)

    # 14B modeli + metin kodlayıcı ~40 GB tutar; daha küçük kartlarda offload şart.
    # Not: A40 (48 GB) de bu eşiğin altında kalır ve offload açılır. Güvenli tercih; A40'ta offload'suz
    # çalışıp çalışmadığı GPU'da ölçülmeden eşik düşürülmemeli.
    need = 60 if model_key == "wan14b" else 20
    if vram_gb() >= need:
        pipe.to("cuda")
    else:
        print(f"[i] VRAM {vram_gb():.0f} GB < {need} GB -> CPU offload açık (daha yavaş ama sığar)")
        pipe.enable_model_cpu_offload()
    try:
        pipe.vae.enable_tiling()
    except Exception:
        pass

    frames = args.frames or 81  # 81 kare @16fps ~ 5 saniye
    frames = ((frames - 1) // 4) * 4 + 1  # Wan 4k+1 kare ister
    gen = torch.Generator("cpu").manual_seed(args.seed)
    cfg = args.guidance or (1.0 if fast else 5.0)
    if args.negative and cfg <= 1.0:
        print("[!] Uyarı: CFG 1.0 (hızlı mod) iken negatif prompt etkisizdir. Etkili olması için --yavas kullanın.")
    out = pipe(
        prompt=args.prompt,
        negative_prompt=args.negative or WAN_NEGATIVE,
        height=height,
        width=width,
        num_frames=frames,
        num_inference_steps=args.steps or (4 if fast else 50),
        guidance_scale=cfg,
        generator=gen,
    ).frames[0]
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


def main():
    p = argparse.ArgumentParser(description="Wan2.1 / CogVideoX-2B text-to-video")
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
    if args.resolution is None:
        args.resolution = "480p"
    if not args.prompt:
        raise SystemExit("--prompt veya --sablon gerekli. Hazır şablonlar için: --liste")

    if not torch.cuda.is_available():
        raise SystemExit("GPU bulunamadı. Colab'da: Çalışma zamanı > Çalışma zamanı türünü değiştir > T4 GPU.")

    name = torch.cuda.get_device_name(0)
    model_key = pick_model(args.model)
    print(f"[i] GPU: {name} ({vram_gb():.0f} GB) -> model: {model_key}")
    if model_key == "wan14b" and vram_gb() < 20:
        print("[!] Uyarı: Wan2.1-14B için en az 24 GB VRAM önerilir; bellek hatası alabilirsiniz.")
    if model_key == "wan14b" and args.resolution == "480p" and vram_gb() >= 40:
        print("[i] İpucu: Bu kartta --resolution 720p de çalışır (daha yavaş, daha net).")

    t0 = time.time()
    if model_key.startswith("wan"):
        frames, fps = run_wan(model_key, args)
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
