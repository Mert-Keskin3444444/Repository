#!/usr/bin/env python3
"""
Wan2.1 T2V warm API server.
- 1.3B model cache'de varsa kullanir (hizli mod).
- 14B fallback: 480x272, 17 kare, 4 adim.
- duration>0: coklu clip uretilip concat edilir (ornek: duration=30 -> ~6 clip).
- Coklu klip: RIFE --multi 2 (CPU, ~8s) sonra ffmpeg fps=60; GPU uretimle paralel calisir.
  Tek klip: RIFE --fps 60 GPU (en hizli, ~15s).
"""
import gc
import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
from typing import Optional

import numpy as np
import torch
import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from PIL import Image
from pydantic import BaseModel

MODEL_14B_ID = "Wan-AI/Wan2.1-T2V-14B-Diffusers"
MODEL_1B3_ID = "Wan-AI/Wan2.1-T2V-1.3B-Diffusers"
LORA_14B     = "/workspace/loras/wan2.1_t2v_14b_lora_rank64_lightx2v_4step.safetensors"
LORA_1B3     = "/workspace/loras/wan2.1_t2v_1.3b_lora_rank64_lightx2v_4step.safetensors"
OUTPUT_DIR   = "/root/outputs"
HF_HOME      = "/workspace/hf"

RIFE_SCRIPT = "/workspace/video/rife_interp.py"
SRC_FPS     = 16
MAX_FRAMES  = 81

WAN_NEGATIVE = (
    "Bright tones, overexposed, static, blurred details, subtitles, style, works, "
    "paintings, images, static, overall gray, worst quality, low quality, JPEG "
    "compression residue, ugly, incomplete, extra fingers, poorly drawn hands, "
    "poorly drawn faces, deformed, disfigured, misshapen limbs, fused fingers, "
    "still picture, messy background, three legs, many people in the background, "
    "walking backwards"
)

PIPE         = None
USING_LORA   = False
ACTIVE_MODEL = None


def _hf_model_cached(model_id: str) -> bool:
    name = model_id.replace("/", "--")
    return os.path.isdir(os.path.join(HF_HOME, f"models--{name}"))


def load_model():
    global PIPE, USING_LORA, ACTIVE_MODEL
    os.environ["HF_HOME"] = HF_HOME
    from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanPipeline

    major = torch.cuda.get_device_capability(0)[0] if torch.cuda.is_available() else 0
    dtype = torch.bfloat16 if major >= 8 else torch.float16

    vram = torch.cuda.get_device_properties(0).total_memory / 1024**3
    print(f"[server] GPU: {torch.cuda.get_device_name(0)}  VRAM: {vram:.0f} GB  dtype: {dtype}")

    if _hf_model_cached(MODEL_1B3_ID):
        model_id  = MODEL_1B3_ID
        lora_path = LORA_1B3 if os.path.exists(LORA_1B3) else None
        print("[server] 1.3B modeli bulundu — hizli mod")
    else:
        model_id  = MODEL_14B_ID
        lora_path = LORA_14B if os.path.exists(LORA_14B) else None
        print("[server] 1.3B cache'de yok, 14B kullaniliyor")

    print(f"[server] {model_id} yukleniyor ...")
    t0 = time.time()
    vae  = AutoencoderKLWan.from_pretrained(model_id, subfolder="vae", torch_dtype=torch.float32)
    pipe = WanPipeline.from_pretrained(model_id, vae=vae, torch_dtype=dtype)
    pipe.to("cuda")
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
            USING_LORA = True
            print(f"[server] LightX2V LoRA yuklendi: {lora_path}")
        except Exception as e:
            print(f"[server] LoRA yuklenemedi, devam: {e}")
    else:
        print("[server] LoRA bulunamadi, standart modelle devam")

    # cudnn autotuner - ilk inference biraz yavas ama sonrakiler ~10% hizli
    torch.backends.cudnn.benchmark = True

    PIPE         = pipe
    ACTIVE_MODEL = model_id
    print(f"[server] Pipeline hazir  ({time.time()-t0:.0f} s)  model={model_id}  LoRA={USING_LORA}")


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_model()
    yield
    torch.cuda.empty_cache()


app = FastAPI(title="Wan2.1 Video API", lifespan=lifespan)


class GenerateRequest(BaseModel):
    prompt:     str
    negative:   Optional[str]  = None
    resolution: str            = "small"
    frames:     int            = 17
    duration:   float          = 0.0
    steps:      int            = 4
    guidance:   float          = 1.0
    seed:       int            = 42


def _frames_to_mp4_pipe(frames_data, path_out: str, width: int, height: int):
    """PIL frame listesini rawvideo pipe ile 16fps MP4'e yazar (PNG aracisi yok)."""
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{width}x{height}", "-r", str(SRC_FPS), "-i", "pipe:0",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
         "-preset", "fast", path_out],
        stdin=subprocess.PIPE
    )
    for fr in frames_data:
        arr = np.array(fr)
        if arr.dtype != np.uint8:
            arr = (arr.clip(0, 1) * 255).astype(np.uint8)
        ff.stdin.write(arr.tobytes())
    ff.stdin.close()
    ff.wait()


def _rife_cpu_multi2(path_raw: str, path_32: str) -> bool:
    """16fps MP4 -> 32fps RIFE x2 (CPU tek gecis, ~8s)."""
    if not os.path.exists(RIFE_SCRIPT):
        return False
    try:
        subprocess.run(
            [sys.executable, RIFE_SCRIPT,
             "--video", path_raw, "--multi", "2", "--cpu", "--out", path_32],
            check=True, capture_output=True
        )
        return True
    except subprocess.CalledProcessError as e:
        print(f"[rife] CPU hatasi: {(e.stderr or b'').decode()[:200]}")
        return False


def _to_60fps(path_in: str, path_out: str, duration: float = 0.0) -> bool:
    """MP4'u ffmpeg ile 60fps'e donusturur (cok hizli, ~0.1s)."""
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", path_in,
           "-vf", "fps=60",
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
           "-preset", "fast"]
    if duration > 0:
        cmd += ["-t", str(duration)]
    cmd.append(path_out)
    try:
        subprocess.run(cmd, check=True, capture_output=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"[fps] Hata: {(e.stderr or b'').decode()[:200]}")
        return False


def _rife_gpu_fps60(path_raw: str, path_60: str) -> bool:
    """16fps MP4 -> 60fps ile RIFE (GPU modu, tek klip icin)."""
    if not os.path.exists(RIFE_SCRIPT):
        return False
    try:
        subprocess.run(
            [sys.executable, RIFE_SCRIPT,
             "--video", path_raw, "--fps", "60", "--out", path_60],
            check=True, capture_output=True
        )
        return True
    except subprocess.CalledProcessError as e:
        print(f"[rife] GPU hatasi: {(e.stderr or b'').decode()[:200]}")
        return False


@app.post("/generate")
async def generate(req: GenerateRequest):
    global PIPE
    if PIPE is None:
        raise HTTPException(503, "Pipeline henuz hazir degil")

    if req.resolution == "720p":
        width, height = 1280, 720
    elif req.resolution == "480p":
        width, height = 832, 480
    else:
        width, height = 480, 272

    negative = req.negative or WAN_NEGATIVE
    steps    = req.steps
    guidance = req.guidance

    if req.duration > 0:
        secs_per_clip = MAX_FRAMES / SRC_FPS
        n_clips       = math.ceil(req.duration / secs_per_clip)
        clip_frames   = MAX_FRAMES
    else:
        n_clips     = 1
        clip_frames = ((req.frames - 1) // 4) * 4 + 1

    t0 = time.time()
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    uid = uuid.uuid4().hex[:8]
    ts  = time.strftime('%Y%m%d_%H%M%S')
    path = os.path.join(OUTPUT_DIR, f"wan_{ts}_{uid}.mp4")

    print(f"[generate] {width}x{height}  steps={steps}  frames={clip_frames}  "
          f"n_clips={n_clips}  duration={req.duration}s  resolution={req.resolution}")
    print(f"[generate] prompt: {req.prompt[:80]}")

    intermediates = []

    if n_clips == 1:
        # Tek klip: GPU RIFE --fps 60 (en kaliteli)
        gen = torch.Generator("cpu").manual_seed(req.seed)
        result = PIPE(
            prompt=req.prompt, negative_prompt=negative,
            height=height, width=width, num_frames=clip_frames,
            num_inference_steps=steps, guidance_scale=guidance, generator=gen,
        )
        frames_data = result.frames[0]
        del result
        torch.cuda.empty_cache()

        pfx      = os.path.join(OUTPUT_DIR, f"wan_{ts}_{uid}_c0")
        path_raw = pfx + "_raw16.mp4"
        path_60  = pfx + "_60fps.mp4"
        intermediates.extend([path_raw, path_60])

        _frames_to_mp4_pipe(frames_data, path_raw, width, height)

        if _rife_gpu_fps60(path_raw, path_60):
            shutil.move(path_60, path)
        else:
            _to_60fps(path_raw, path)
        intermediates.clear()

    else:
        # Coklu klip: CPU RIFE --multi 2 (~8s) + ffmpeg fps=60 (~0.1s)
        # Pipeline: CPU RIFE klip N, GPU klip N+1 ile paralel calisir.
        clip_60_paths = []
        rife_futures  = []

        def _rife_and_fps60(path_raw: str, path_32: str, path_60: str):
            ok = _rife_cpu_multi2(path_raw, path_32)
            if ok:
                _to_60fps(path_32, path_60)
            else:
                _to_60fps(path_raw, path_60)  # fallback: 16->60fps

        with ThreadPoolExecutor(max_workers=1) as pool:
            for clip_idx in range(n_clips):
                gen = torch.Generator("cpu").manual_seed(req.seed + clip_idx)
                result = PIPE(
                    prompt=req.prompt, negative_prompt=negative,
                    height=height, width=width, num_frames=clip_frames,
                    num_inference_steps=steps, guidance_scale=guidance, generator=gen,
                )
                frames_data = result.frames[0]
                del result
                torch.cuda.empty_cache()

                pfx      = os.path.join(OUTPUT_DIR, f"wan_{ts}_{uid}_c{clip_idx}")
                path_raw = pfx + "_raw16.mp4"
                path_32  = pfx + "_rife32.mp4"
                path_60  = pfx + "_60fps.mp4"
                intermediates.extend([path_raw, path_32])

                _frames_to_mp4_pipe(frames_data, path_raw, width, height)

                # CPU RIFE baslatildi; bir sonraki GPU uretimle paralel calisir
                fut = pool.submit(_rife_and_fps60, path_raw, path_32, path_60)
                rife_futures.append((fut, path_60))
                print(f"[generate] Clip {clip_idx+1}/{n_clips} uretildi, RIFE CPU'da baslatildi")

            # Tum RIFE isleri bitmesini bekle
            for fut, path_60 in rife_futures:
                fut.result()
                clip_60_paths.append(path_60)

        concat_txt = os.path.join(OUTPUT_DIR, f"wan_{ts}_{uid}_list.txt"
        )
        with open(concat_txt, 'w') as f:
            for p in clip_60_paths:
                f.write(f"file '{p}'\n")
        intermediates.append(concat_txt)
        intermediates.extend(clip_60_paths)

        concat_cmd = ["ffmpeg", "-y", "-loglevel", "error",
                      "-f", "concat", "-safe", "0", "-i", concat_txt]
        if req.duration > 0:
            concat_cmd += ["-t", str(req.duration)]
        concat_cmd += ["-c", "copy", "-movflags", "+faststart", path]
        subprocess.run(concat_cmd, check=True, capture_output=True)

    for p in intermediates:
        try:
            os.remove(p)
        except FileNotFoundError:
            pass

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
    p = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(p):
        raise HTTPException(404, "Dosya bulunamadi")
    return FileResponse(p, media_type="video/mp4")


@app.get("/health")
async def health():
    return {
        "status": "ok" if PIPE is not None else "loading",
        "model": ACTIVE_MODEL,
        "lora": USING_LORA,
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none",
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860, log_level="info")
