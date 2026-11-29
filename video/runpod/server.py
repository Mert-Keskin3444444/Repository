#!/usr/bin/env python3
"""
Wan2.1-T2V-14B + LightX2V 4-step LoRA warm API server.
Modeli bir kere yukler, GPU'da sicak tutar, her istekte sadece uretim yapar.
~60 saniyede 480p 25-kare video (steps=4, LoRA distilled).
Uretim sonrasi RIFE x2 (16->32fps) + ffmpeg fps=60 ile 60fps MP4 verilir.
"""
import gc
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from contextlib import asynccontextmanager
from typing import Optional

import torch
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from PIL import Image
from pydantic import BaseModel

MODEL_ID   = "Wan-AI/Wan2.1-T2V-14B-Diffusers"
LORA_PATH  = "/workspace/loras/wan2.1_t2v_14b_lora_rank64_lightx2v_4step.safetensors"
OUTPUT_DIR = "/root/outputs"
HF_HOME    = "/workspace/hf"

RIFE_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rife_interp.py")

WAN_NEGATIVE = (
    "Bright tones, overexposed, static, blurred details, subtitles, style, works, "
    "paintings, images, static, overall gray, worst quality, low quality, JPEG "
    "compression residue, ugly, incomplete, extra fingers, poorly drawn hands, "
    "poorly drawn faces, deformed, disfigured, misshapen limbs, fused fingers, "
    "still picture, messy background, three legs, many people in the background, "
    "walking backwards"
)

PIPE = None
USING_LORA = False


def load_model():
    global PIPE, USING_LORA
    os.environ["HF_HOME"] = HF_HOME
    from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanPipeline

    major = torch.cuda.get_device_capability(0)[0] if torch.cuda.is_available() else 0
    dtype = torch.bfloat16 if major >= 8 else torch.float16

    vram = torch.cuda.get_device_properties(0).total_memory / 1024**3
    print(f"[server] GPU: {torch.cuda.get_device_name(0)}  VRAM: {vram:.0f} GB  dtype: {dtype}")
    print(f"[server] {MODEL_ID} yukleniyor ...")

    t0 = time.time()
    vae  = AutoencoderKLWan.from_pretrained(MODEL_ID, subfolder="vae", torch_dtype=torch.float32)
    pipe = WanPipeline.from_pretrained(MODEL_ID, vae=vae, torch_dtype=dtype)
    pipe.to("cuda")
    try:
        pipe.vae.enable_tiling()
    except Exception:
        pass

    pipe.scheduler = UniPCMultistepScheduler.from_config(
        pipe.scheduler.config, flow_shift=3.0
    )

    # LightX2V 4-step distilled LoRA — 60 saniye uretim icin
    if os.path.exists(LORA_PATH):
        try:
            pipe.load_lora_weights(LORA_PATH)
            pipe.fuse_lora(lora_scale=1.0)
            USING_LORA = True
            print(f"[server] LightX2V LoRA yuklendi: {LORA_PATH}")
        except Exception as e:
            print(f"[server] LoRA yuklenemedi, devam: {e}")
    else:
        print(f"[server] LoRA bulunamadi ({LORA_PATH}), standart modelle devam")

    PIPE = pipe
    print(f"[server] Pipeline hazir  ({time.time()-t0:.0f} s)  LoRA={USING_LORA}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_model()
    yield
    gc.collect()
    torch.cuda.empty_cache()


app = FastAPI(title="Wan2.1 Video API", lifespan=lifespan)


class GenerateRequest(BaseModel):
    prompt:     str
    negative:   Optional[str]  = None
    resolution: str            = "480p"
    frames:     int            = 25   # ~60s hedef
    steps:      int            = 4    # LightX2V distilled
    guidance:   float          = 1.0  # distilled model: CFG yok
    seed:       int            = 42


@app.post("/generate")
async def generate(req: GenerateRequest):
    global PIPE
    if PIPE is None:
        raise HTTPException(503, "Pipeline henuz hazir degil")

    width, height = (1280, 720) if req.resolution == "720p" else (832, 480)
    n_frames = req.frames
    n_frames = ((n_frames - 1) // 4) * 4 + 1  # Wan constraint: 4k+1
    steps    = req.steps
    guidance = req.guidance
    negative = req.negative or WAN_NEGATIVE
    gen = torch.Generator("cpu").manual_seed(req.seed)

    t0 = time.time()
    print(f"[generate] {width}x{height}  steps={steps}  frames={n_frames}  guidance={guidance}")
    print(f"[generate] prompt: {req.prompt[:80]}")

    result = PIPE(
        prompt=req.prompt,
        negative_prompt=negative,
        height=height,
        width=width,
        num_frames=n_frames,
        num_inference_steps=steps,
        guidance_scale=guidance,
        generator=gen,
    )
    frames = result.frames[0]

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    uid      = uuid.uuid4().hex[:8]
    ts       = time.strftime('%Y%m%d_%H%M%S')
    path_raw = os.path.join(OUTPUT_DIR, f"wan14b_{ts}_{uid}_raw16.mp4")
    path_32  = os.path.join(OUTPUT_DIR, f"wan14b_{ts}_{uid}_32fps.mp4")
    path     = os.path.join(OUTPUT_DIR, f"wan14b_{ts}_{uid}.mp4")

    tmpdir = tempfile.mkdtemp()
    try:
        for i, fr in enumerate(frames):
            if hasattr(fr, 'save'):
                img = fr
            else:
                import numpy as _np
                arr = _np.array(fr)
                if arr.dtype != _np.uint8:
                    arr = (arr.clip(0, 1) * 255).astype(_np.uint8)
                img = Image.fromarray(arr)
            img.save(os.path.join(tmpdir, f"{i:05d}.png"))
        subprocess.run(
            ["ffmpeg", "-y", "-framerate", "16",
             "-i", os.path.join(tmpdir, "%05d.png"),
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", path_raw],
            check=True, capture_output=True
        )
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    # RIFE x2 (16->32fps, GPU fp16) + ffmpeg fps=60 — toplam hedef ~90s
    # x2: sadece 1 ara kare/cift, --fps 60'a gore ~3.75x daha hizli
    t1 = time.time()
    rife_ok = False
    if os.path.exists(RIFE_SCRIPT):
        try:
            subprocess.run(
                [sys.executable, RIFE_SCRIPT,
                 "--video", path_raw, "--multi", "2", "--out", path_32],
                check=True, capture_output=True
            )
            subprocess.run(
                ["ffmpeg", "-y", "-i", path_32,
                 "-vf", "fps=60",
                 "-c:v", "libx264", "-preset", "fast",
                 "-crf", "18", "-pix_fmt", "yuv420p",
                 "-movflags", "+faststart", path],
                check=True, capture_output=True
            )
            rife_ok = True
            print(f"[generate] RIFE x2 + 60fps tamamlandi ({time.time()-t1:.0f} s)")
        except subprocess.CalledProcessError as e:
            stderr = (e.stderr or b"").decode()[:300]
            print(f"[generate] RIFE hatasi, 16fps fallback: {stderr}")

    if rife_ok:
        for p in (path_raw, path_32):
            try:
                os.remove(p)
            except FileNotFoundError:
                pass
    else:
        for p in (path_32,):
            try:
                os.remove(p)
            except FileNotFoundError:
                pass
        shutil.move(path_raw, path)

    elapsed = time.time() - t0
    print(f"[generate] Bitti: {path}  ({elapsed:.0f} s)")
    return FileResponse(
        path,
        media_type="video/mp4",
        filename=os.path.basename(path),
        headers={"X-Elapsed": str(round(elapsed, 1))},
    )


@app.get("/video/{filename}")
async def get_video(filename: str):
    path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(path):
        raise HTTPException(404, "Dosya bulunamadi")
    return FileResponse(path, media_type="video/mp4")


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "lora": USING_LORA,
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none",
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860, log_level="info")
