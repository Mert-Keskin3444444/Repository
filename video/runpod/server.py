#!/usr/bin/env python3
"""
Wan2.1 T2V warm API server.
- 1.3B model cache'de varsa kullanir (hizli mod).
- 14B fallback: 480x272, 17 kare, 4 adim.
- duration>0: coklu clip uretilip concat edilir (ornek: duration=30 -> ~6 clip).
- Her clip RIFE --fps 60 --cpu ile 60fps MP4 olarak islenir.
  Coklu clipte RIFE arka planda CPU'da uretimle paralel calisir (~35% hiz kazanimi).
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
MAX_FRAMES  = 81  # Wan2.1 maks: 4*20+1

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

    PIPE         = pipe
    ACTIVE_MODEL = model_id
    print(f"[server] Pipeline hazir  ({time.time()-t0:.0f} s)  model={model_id}  LoRA={USING_LORA}")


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
    # "small"=480x272 (en hizli), "480p"=832x480, "720p"=1280x720
    resolution: str            = "small"
    frames:     int            = 17   # tek clip icin; duration>0 ise MAX_FRAMES kullanilir
    duration:   float          = 0.0  # saniye: >0 ise coklu clip uretilir
    steps:      int            = 4
    guidance:   float          = 1.0
    seed:       int            = 42


def _frames_to_mp4(frames_data, path_out: str, tmpdir: str):
    """PIL/numpy karelerini 16fps MP4'e yazar."""
    for i, fr in enumerate(frames_data):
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
        ["ffmpeg", "-y", "-framerate", str(SRC_FPS),
         "-i", os.path.join(tmpdir, "%05d.png"),
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", path_out],
        check=True, capture_output=True
    )


def _rife_cpu(path_raw: str, path_60: str) -> bool:
    """16fps MP4 -> 60fps ile RIFE (CPU modu, GPU uretimle ayni anda calisabilir)."""
    if not os.path.exists(RIFE_SCRIPT):
        return False
    try:
        subprocess.run(
            [sys.executable, RIFE_SCRIPT,
             "--video", path_raw, "--fps", "60", "--cpu", "--out", path_60],
            check=True, capture_output=True
        )
        return True
    except subprocess.CalledProcessError as e:
        stderr = (e.stderr or b"").decode()[:300]
        print(f"[rife] Hata: {stderr}")
        return False


def _rife_gpu(path_raw: str, path_60: str) -> bool:
    """16fps MP4 -> 60fps ile RIFE (GPU modu, tek klip icin hizli)."""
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
        stderr = (e.stderr or b"").decode()[:300]
        print(f"[rife] Hata: {stderr}")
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
        width, height = 480, 272  # "small" veya varsayilan

    negative = req.negative or WAN_NEGATIVE
    steps    = req.steps
    guidance = req.guidance

    # Kac clip uretilecek?
    if req.duration > 0:
        secs_per_clip = MAX_FRAMES / SRC_FPS  # ~5.06s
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
          f"n_clips={n_clips}  duration={req.duration}s")
    print(f"[generate] prompt: {req.prompt[:80]}")

    intermediates = []

    if n_clips == 1:
        # --- Tek klip: GPU RIFE (en hizli, paralellestirme gerekmiyor) ---
        gen = torch.Generator("cpu").manual_seed(req.seed)
        result = PIPE(
            prompt=req.prompt, negative_prompt=negative,
            height=height, width=width, num_frames=clip_frames,
            num_inference_steps=steps, guidance_scale=guidance, generator=gen,
        )
        frames_data = result.frames[0]
        del result
        gc.collect()
        torch.cuda.empty_cache()

        pfx      = os.path.join(OUTPUT_DIR, f"wan_{ts}_{uid}_c0")
        path_raw = pfx + "_raw16.mp4"
        path_60  = pfx + "_60fps.mp4"
        intermediates.extend([path_raw, path_60])

        tmpdir = tempfile.mkdtemp()
        try:
            _frames_to_mp4(frames_data, path_raw, tmpdir)
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)

        if _rife_gpu(path_raw, path_60):
            shutil.move(path_60, path)
        else:
            shutil.move(path_raw, path)
        intermediates.clear()  # path'e tasindi, sil

    else:
        # --- Coklu klip: CPU RIFE klip N, GPU klip N+1 ile paralel ---
        clip_60_paths = []
        rife_futures  = []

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
                gc.collect()
                torch.cuda.empty_cache()

                pfx      = os.path.join(OUTPUT_DIR, f"wan_{ts}_{uid}_c{clip_idx}")
                path_raw = pfx + "_raw16.mp4"
                path_60  = pfx + "_60fps.mp4"
                intermediates.append(path_raw)

                tmpdir = tempfile.mkdtemp()
                try:
                    _frames_to_mp4(frames_data, path_raw, tmpdir)
                finally:
                    shutil.rmtree(tmpdir, ignore_errors=True)

                # CPU RIFE hemen basla; bir sonraki GPU uretimle paralel calisir
                fut = pool.submit(_rife_cpu, path_raw, path_60)
                rife_futures.append((fut, path_raw, path_60))
                print(f"[generate] Clip {clip_idx+1}/{n_clips} uretildi, RIFE CPU'da baslatildi")

            # Tum RIFE isleri bitmesini bekle (son klip icin)
            for fut, path_raw, path_60 in rife_futures:
                ok = fut.result()
                if ok:
                    clip_60_paths.append(path_60)
                else:
                    shutil.move(path_raw, path_60)
                    clip_60_paths.append(path_60)

        concat_txt = os.path.join(OUTPUT_DIR, f"wan_{ts}_{uid}_list.txt")
        with open(concat_txt, 'w') as f:
            for p in clip_60_paths:
                f.write(f"file '{p}'\n")
        intermediates.append(concat_txt)
        intermediates.extend(clip_60_paths)

        concat_cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt]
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
    path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(path):
        raise HTTPException(404, "Dosya bulunamadi")
    return FileResponse(path, media_type="video/mp4")


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "model": ACTIVE_MODEL,
        "lora": USING_LORA,
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none",
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860, log_level="info")
