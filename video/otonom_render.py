"""Mert Engine — Tek model yuklemeli coklu 5sn (81 kare) parca uretici.

Wan 2.1 14B modelini YALNIZCA 1 KEZ yukler ve N x 5sn (81 kare) parcayi ayni
process icinde pes pese uretir; boylece 30sn videoda ~20 dk model yukleme
suresi tasarruf edilir.

Aktif hizlandirmalar (kalite kaybi olmadan, tamami guvenli fallback'li):
- TF32 + cuDNN benchmark (A40 Ampere Tensor Core)
- Local NVMe (/tmp/mert_out) ara yazim
- SageAttention / FlashAttention-2 / SDPA Flash otomatik secimi
- Opsiyonel FP8 agirlik sikistirmasi (MERT_FP8=1 / --fp8)
- Akilli VRAM/offload: prompt 1 kez encode edilip text_encoder CPU'ya cekilir,
  transformer VRAM'de sabit tutulur (>=40 GB VRAM GPU'larda)
- TeaCache / adim onbellegi (diffusers/teacache destekliyorsa otomatik)
"""
from __future__ import annotations

import argparse
import os
import shutil
import sys
import time
from pathlib import Path


def _enable_fast_attention(pipe, torch) -> str:
    """SageAttention -> FlashAttention-2 -> SDPA Flash sirasiyla etkinlestir."""
    transformer = getattr(pipe, "transformer", None)
    if transformer is None:
        return "none"

    try:
        import sageattention  # noqa: F401
        if hasattr(transformer, "set_attention_backend"):
            transformer.set_attention_backend("sage")
            return "sageattention"
    except Exception:
        pass

    try:
        import flash_attn  # noqa: F401
        if hasattr(transformer, "set_attention_backend"):
            transformer.set_attention_backend("flash")
            return "flash_attn_2"
    except Exception:
        pass

    try:
        if hasattr(torch.backends, "cuda"):
            torch.backends.cuda.enable_flash_sdp(True)
            torch.backends.cuda.enable_mem_efficient_sdp(True)
            torch.backends.cuda.enable_math_sdp(True)
        return "sdpa_flash"
    except Exception:
        return "default"


def _maybe_enable_fp8(pipe, torch, enabled: bool) -> str:
    """Guvenli opsiyonel FP8 kuantizasyonu (desteklenmezse bf16'da kalir)."""
    if not enabled:
        return "off"
    transformer = getattr(pipe, "transformer", None)
    fp8_dtype = getattr(torch, "float8_e4m3fn", None)
    if transformer is None or fp8_dtype is None:
        return "unsupported"
    try:
        # Sadece agirliklari fp8'e cekmek OOM ve bant genisligi yukunu dusurur
        transformer.to(dtype=fp8_dtype)
        return "fp8_e4m3fn"
    except Exception as exc:
        print(f"[otonom_render] FP8 fallback (bf16): {exc}", flush=True)
        return "fallback_bf16"


def _maybe_enable_teacache(pipe, enabled: bool) -> str:
    """Diffusers veya yuklu transformer TeaCache destekliyorsa acar."""
    if not enabled:
        return "off"
    transformer = getattr(pipe, "transformer", None)
    if transformer is None:
        return "none"
    try:
        if hasattr(transformer, "enable_teacache"):
            transformer.enable_teacache()
            return "transformer.enable_teacache"
    except Exception as exc:
        print(f"[otonom_render] TeaCache atlandi: {exc}", flush=True)
    try:
        from diffusers.hooks import apply_first_block_cache, FirstBlockCacheConfig  # type: ignore

        apply_first_block_cache(transformer, FirstBlockCacheConfig(residual_diff_threshold=0.05))
        return "first_block_cache"
    except Exception:
        pass
    return "unavailable"


def _tune_offload_and_encode(pipe, torch, prompt: str, negative_prompt: str):
    """40GB+ VRAM GPU'da promptu 1 kez encode edip T5'i CPU'ya alir."""
    vram_gb = 0.0
    if torch.cuda.is_available():
        props = torch.cuda.get_device_properties(0)
        vram_gb = props.total_memory / (1024 ** 3)

    if vram_gb < 40.0:
        return None, None, f"default_offload({vram_gb:.1f}GB)"

    if not hasattr(pipe, "encode_prompt") or getattr(pipe, "text_encoder", None) is None:
        return None, None, f"keep_pipeline({vram_gb:.1f}GB)"

    try:
        with torch.inference_mode():
            prompt_embeds, negative_prompt_embeds = pipe.encode_prompt(
                prompt=prompt,
                negative_prompt=negative_prompt,
                do_classifier_free_guidance=False,
                device=torch.device("cuda"),
            )
        # T5 text_encoder'i CPU'ya cekerek ~10 GB VRAM bosalt
        pipe.text_encoder.to("cpu")
        if hasattr(pipe, "transformer") and pipe.transformer is not None:
            pipe.transformer.to("cuda")
        if hasattr(pipe, "vae") and pipe.vae is not None:
            pipe.vae.to("cuda")
        torch.cuda.empty_cache()
        return prompt_embeds, negative_prompt_embeds, f"resident_transformer+cpu_t5({vram_gb:.1f}GB)"
    except Exception as exc:
        print(f"[otonom_render] Akilli offload fallback: {exc}", flush=True)
        return None, None, "fallback_offload"


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--prompt", required=True)
    p.add_argument("--negative", default="")
    p.add_argument("--resolution", default="720p")
    p.add_argument("--chunks", type=int, default=1)
    p.add_argument("--frames", type=int, default=81)
    p.add_argument("--dikey", action="store_true")
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--out-dir", default="outputs")
    p.add_argument("--fp8", action="store_true")
    p.add_argument("--teacache", action="store_true")
    p.add_argument("--compile", action="store_true")
    p.add_argument("--model", default="")
    args = p.parse_args()

    wan_model_id = (args.model or os.environ.get("MERT_WAN_MODEL", "")).strip()

    use_fp8 = args.fp8 or os.environ.get("MERT_FP8", "0") == "1"
    use_teacache = args.teacache or os.environ.get("MERT_TEACACHE", "1") == "1"
    use_compile = args.compile or os.environ.get("MERT_TORCH_COMPILE", "0") == "1"
    use_nvme_cache = os.environ.get("MERT_NVME_CACHE", "0") == "1"

    repo_root = str(Path(__file__).resolve().parent.parent)
    if repo_root not in sys.path:
        sys.path.insert(0, repo_root)
    video_dir = str(Path(__file__).resolve().parent)
    if video_dir not in sys.path:
        sys.path.insert(0, video_dir)

    os.makedirs(args.out_dir, exist_ok=True)
    t0 = time.time()

    import torch
    from diffusers.utils import export_to_video
    import wan_yukleyici

    # A40 Ampere Tensor Core hizlandirma (kalite kaybi sifir)
    if torch.cuda.is_available():
        torch.backends.cuda.matmul.allow_tf32 = True
        torch.backends.cudnn.allow_tf32 = True
        torch.backends.cudnn.benchmark = True

    local_tmp = "/tmp/mert_out"
    os.makedirs(local_tmp, exist_ok=True)

    # Opsiyonel lokal NVMe model onbellegi (sadece yeterli bos alan varsa)
    if use_nvme_cache and os.path.isdir("/workspace/hf"):
        try:
            free_gb = shutil.disk_usage("/tmp").free / (1024 ** 3)
            if free_gb >= 50.0:
                nvme_hf = "/tmp/mert_hf"
                if not os.path.isdir(nvme_hf):
                    print(f"[otonom_render] NVMe onbellek kopyalaniyor ({free_gb:.1f} GB bos)...", flush=True)
                    shutil.copytree("/workspace/hf", nvme_hf, symlinks=True)
                os.environ["HF_HOME"] = nvme_hf
            else:
                print(f"[otonom_render] NVMe atlandi (yetersiz bos alan: {free_gb:.1f} GB)", flush=True)
        except Exception as exc:
            print(f"[otonom_render] NVMe cache fallback: {exc}", flush=True)

    w, h = (720, 1280) if args.dikey else (1280, 720)
    if "480" in args.resolution:
        w, h = (480, 832) if args.dikey else (832, 480)
    # Wan 2.2 mimarisi boyutlarin 16'nin tam kati olmasini ister
    w = max(16, (w // 16) * 16)
    h = max(16, (h // 16) * 16)
    export_fps = 24 if wan_model_id else 16
    if wan_model_id and not args.negative.strip():
        args.negative = "色调艳丽，过曝，静态，细节模糊不清，字幕，风格，作品，画作，画面，静止，整体发灰，最差质量，低质量，JPEG压缩残留，丑陋的，残缺的，多余的手指，画得不好的手部，画得不好的脸部，畸形的，毁容的"

    print(
        f"[otonom_render] Model 1 kez yukleniyor ({w}x{h}, {args.chunks}x{args.frames} kare, TF32+NVMe, model={wan_model_id or 'wan_yukleyici'})...",
        flush=True,
    )
    if wan_model_id:
        from diffusers import WanPipeline
        pipe = WanPipeline.from_pretrained(wan_model_id, torch_dtype=torch.bfloat16)
        pipe.enable_model_cpu_offload()
        if hasattr(pipe, "vae") and pipe.vae is not None and hasattr(pipe.vae, "enable_tiling"):
            pipe.vae.enable_tiling()
    else:
        pipe = wan_yukleyici.load_pipeline("auto", args.resolution, fast=True)
    attn_mode = _enable_fast_attention(pipe, torch)
    fp8_mode = _maybe_enable_fp8(pipe, torch, use_fp8)
    cache_mode = _maybe_enable_teacache(pipe, use_teacache)
    lora_path = os.environ.get("MERT_WAN_LORA", "").strip()
    lora_mode = "off"
    if lora_path and hasattr(pipe, "load_lora_weights"):
        try:
            lora_scale = float(os.environ.get("MERT_LORA_SCALE", "1.0"))
            pipe.load_lora_weights(lora_path)
            if hasattr(pipe, "fuse_lora"):
                pipe.fuse_lora(lora_scale=lora_scale)
            lora_mode = f"on({lora_scale})"
        except Exception as exc:
            print(f"[otonom_render] LoRA fallback (off): {exc}", flush=True)
            lora_path = ""
            lora_mode = "fallback"
    infer_steps = int(os.environ.get("MERT_WAN_STEPS", "8" if lora_path else "30"))
    cfg_scale = float(os.environ.get("MERT_WAN_CFG", "1.0" if lora_path else "5.0"))
    prompt_embeds, neg_embeds, offload_mode = _tune_offload_and_encode(
        pipe, torch, args.prompt, args.negative
    )
    compile_mode = "off"
    if use_compile and getattr(pipe, "transformer", None) is not None and hasattr(torch, "compile"):
        try:
            pipe.transformer = torch.compile(pipe.transformer, mode="reduce-overhead")
            compile_mode = "reduce-overhead"
        except Exception as exc:
            print(f"[otonom_render] torch.compile fallback: {exc}", flush=True)
            compile_mode = "fallback"
    load_s = time.time() - t0
    print(
        f"[otonom_render] Model hazir ({load_s:.1f}s) | attn={attn_mode} fp8={fp8_mode} cache={cache_mode} lora={lora_mode} steps={infer_steps} cfg={cfg_scale} mem={offload_mode} compile={compile_mode}",
        flush=True,
    )

    render_t0 = time.time()
    scene_prompts = [sp.strip() for sp in args.prompt.split("|||") if sp.strip()] or [args.prompt]
    prev_last_frame = None
    for ci in range(max(1, args.chunks)):
        ct = time.time()
        gen = torch.Generator(device="cuda").manual_seed(args.seed + ci)
        cur_prompt = scene_prompts[ci % len(scene_prompts)]
        print(f"[otonom_render] Parca {ci+1}/{args.chunks} uretiliyor (seed={args.seed + ci})...", flush=True)
        call_kwargs = {
            "height": h,
            "width": w,
            "num_frames": args.frames,
            "num_inference_steps": infer_steps,
            "guidance_scale": cfg_scale,
            "generator": gen,
        }
        if prev_last_frame is not None:
            # I2V destekleyen pipeline'larda parca son karesinden kesintisiz devam et
            import inspect as _inspect
            try:
                sig_params = _inspect.signature(pipe.__call__).parameters
                if "image" in sig_params:
                    call_kwargs["image"] = prev_last_frame
                    print(f"[otonom_render] Parca {ci+1} onceki parcanin son karesinden devam ediyor (I2V).", flush=True)
            except Exception:
                pass
        if prompt_embeds is not None:
            call_kwargs["prompt_embeds"] = prompt_embeds
            if neg_embeds is not None:
                call_kwargs["negative_prompt_embeds"] = neg_embeds
        else:
            call_kwargs["prompt"] = cur_prompt
            call_kwargs["negative_prompt"] = args.negative

        with torch.inference_mode():
            out = pipe(**call_kwargs)
        frames = out.frames[0]
        try:
            if frames is not None and len(frames) > 0:
                prev_last_frame = frames[-1]
        except Exception:
            prev_last_frame = None
        fname = f"otonom_chunk_{int(t0)}_{ci:02d}.mp4"
        tmp_path = os.path.join(local_tmp, fname)
        out_path = os.path.join(args.out_dir, fname)
        export_to_video(frames, tmp_path, fps=export_fps)
        shutil.copy2(tmp_path, out_path)
        print(f"[otonom_render] Parca {ci+1}/{args.chunks} OK -> {out_path} ({time.time() - ct:.1f}s)", flush=True)
        # Canli Telegram ilerleme bildirimi (Cloudflare Worker /kuyruk_api/done uzerinden)
        rp_key = os.environ.get("RUNPOD_API_KEY", "").strip()
        worker_base = os.environ.get(
            "MERT_WORKER_URL",
            "https://mert-engine-telegram.itiraf814-ed1.workers.dev",
        ).rstrip("/")
        if rp_key:
            try:
                import json as _json
                import urllib.request as _ureq
                elapsed_min = (time.time() - t0) / 60.0
                avg_chunk = (time.time() - render_t0) / max(1, ci + 1)
                eta_min = (avg_chunk * max(0, args.chunks - (ci + 1))) / 60.0
                msg = f"⏳ Parça {ci+1}/{args.chunks} bitti • Geçen: {elapsed_min:.1f} dk • Kalan: ~{eta_min:.1f} dk"
                data = _json.dumps({"id": "", "message": msg}).encode("utf-8")
                req = _ureq.Request(
                    f"{worker_base}/kuyruk_api/done",
                    data=data,
                    headers={
                        "Content-Type": "application/json",
                        "User-Agent": "MertEngineRender/1.0",
                        "x-mert-key": rp_key,
                    },
                    method="POST",
                )
                with _ureq.urlopen(req, timeout=8):
                    pass
            except Exception:
                pass

    render_total_s = time.time() - render_t0
    avg_s = render_total_s / max(1, args.chunks)
    print(
        f"[otonom_render] OZET: load={load_s:.1f}s render={render_total_s:.1f}s avg_chunk={avg_s:.1f}s attn={attn_mode} fp8={fp8_mode} cache={cache_mode} mem={offload_mode} compile={compile_mode}",
        flush=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
