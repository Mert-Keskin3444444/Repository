#!/usr/bin/env python3
"""
Wan2.1-T2V-14B warm model API server.
Modeli bir kere yukler, GPU'da sicak tutar, her istekte sadece uretim yapar.
"""
import gc
import os
import shutil
import subprocess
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
OUTPUT_DIR = "/root/outputs"
HF_HOME    = "/workspace/hf"

WAN_NEGATIVE = (
    "Bright tones, overexposed, static, blurred details, subtitles, style, works, "
    "paintings, images, static, overall gray, worst quality, low quality, JPEG "
    "compression residue, ugly, incomplete, extra fingers, poorly drawn hands, "
    "poorly drawn faces, deformed, disfigured, misshapen limbs, fused fingers, "
    "still picture, messy background, three legs, many people in the background, "
    "walking backwards"
)

PIPE = None


def load_model():
    global PIPE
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
    PIPE = pipe
    print(f"[server] Pipeline hazir  ({time.time()-t0:.0f} s)")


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
    frames:     int            = 0
    steps:      int            = 0
    guidance:   float          = 0.0
    seed:       int            = 42


# Turbo defaults (~60 s generation time on A100):
#   frames=25 (1.5 s video @ 16 fps), steps=4, guidance=1.0
# Override via request body for higher quality: frames=81, steps=50, guidance=5.0
DEFAULT_FRAMES   = 25
DEFAULT_STEPS    = 4
DEFAULT_GUIDANCE = 1.0


@app.post("/generate")
async def generate(req: GenerateRequest):
    global PIPE
    if PIPE is None:
        raise HTTPException(503, "Pipeline henuz hazir degil")

    width, height = (1280, 720) if req.resolution == "720p" else (832, 480)
    n_frames = req.frames or DEFAULT_FRAMES
    n_frames  = ((n_frames - 1) // 4) * 4 + 1
    steps    = req.steps    or DEFAULT_STEPS
    guidance = req.guidance or DEFAULT_GUIDANCE
    negative = req.negative or WAN_NEGATIVE
    gen = torch.Generator("cpu").manual_seed(req.seed)

    t0 = time.time()
    print(f"[generate] {width}x{height}  steps={steps}  frames={n_frames}")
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
    uid  = uuid.uuid4().hex[:8]
    ts   = time.strftime('%Y%m%d_%H%M%S')
    path = os.path.join(OUTPUT_DIR, f"wan14b_{ts}_{uid}.mp4")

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
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", path],
            check=True, capture_output=True
        )
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    elapsed = time.time() - t0
    print(f"[generate] Bitti: {path}  ({elapsed:.0f} s)")

    filename = os.path.basename(path)
    return FileResponse(
        path,
        media_type="video/mp4",
        filename=filename,
        headers={"X-Elapsed": str(round(elapsed, 2))},
    )


@app.get("/video/{filename}")
async def get_video(filename: str):
    path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(path):
        raise HTTPException(404, "Dosya bulunamadi")
    return FileResponse(path, media_type="video/mp4")


@app.get("/health")
async def health():
    ready = PIPE is not None
    return {
        "status": "ready" if ready else "loading",
        "model": "wan2.1",
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none",
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860, log_level="info")
