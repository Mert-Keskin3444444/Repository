#!/usr/bin/env python3
"""
Wan2.1 T2V warm API server.
- 1.3B model cache'de varsa kullanir (hizli mod).
- 14B fallback: 480x272, 17 kare, 4 adim.
- duration>0: coklu clip uretilip concat edilir (ornek: duration=30 -> ~6 clip).
- Her clip RIFE x2 (16->32fps) + ffmpeg fps=60 ile 60fps MP4 olarak islenir.
- GET /: karanlik temali web arayuzu
- POST /tts: Chatterbox TTS ile WAV ses olusturur
- POST /lipsync: LatentSync ile dudak senkronu MP4 olusturur
- POST /upscale: SeedVR2 veya Real-ESRGAN ile video buyutme
- POST /shorts: 9:16 dikey 60fps YouTube Shorts uretimi
- enhance=True: prompt_gelistir.py ile otomatik prompt zenginlestirme
- resolution=1080p: Real-ESRGAN + RIFE ile 1080p 60fps upscale

SURELi URETIM ZAMANI TAHMINI (RTX 4090 icin):
  5s  (1 clip)  : 1.3B ~30s   |  14B ~3dk
  10s (2 clip)  : 1.3B ~1dk   |  14B ~6dk
  30s (6 clip)  : 1.3B ~3dk   |  14B ~18dk
  Not: RIFE isleme her clip icin +5-10s ekler.
"""
import asyncio
import gc
import json
import math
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
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from PIL import Image
from pydantic import BaseModel

MODEL_14B_ID = "Wan-AI/Wan2.1-T2V-14B-Diffusers"
MODEL_1B3_ID = "Wan-AI/Wan2.1-T2V-1.3B-Diffusers"
LORA_14B     = "/workspace/loras/wan2.1_t2v_14b_lora_rank64_lightx2v_4step.safetensors"
LORA_1B3     = "/workspace/loras/wan2.1_t2v_1.3b_lora_rank64_lightx2v_4step.safetensors"
OUTPUT_DIR   = "/root/outputs"
HF_HOME      = "/workspace/hf"
SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))

# runpod_setup.sh tüm scriptleri /workspace/video/ düzeyine düzleştirir (runpod/ alt klasörü yok)
RUNPOD_DIR    = "/workspace/video"
HD60_PY       = os.path.join(RUNPOD_DIR, "hd60.py")
SEEDVR2_CLI   = "/workspace/apps/SeedVR2/inference_cli.py"
SEEDVR2_MODEL = "/workspace/models/SEEDVR2/seedvr2_ema_3b_fp16.safetensors"
SEEDVR2_VAE   = "/workspace/models/SEEDVR2/ema_vae_fp16.safetensors"

# FIX: hardcode video root so prompt_gelistir import works when server.py is at /root/
_VIDEO_DIR = "/workspace/video"
if _VIDEO_DIR not in sys.path:
    sys.path.insert(0, _VIDEO_DIR)
try:
    from prompt_gelistir import gelistir as _gelistir
    _GELISTIR_OK = True
except Exception as _e:
    print(f"[server] prompt_gelistir yuklenemedi: {_e}  (entegrasyon devre disi)")
    _GELISTIR_OK = False

# QC kapisi: gercek uretim ortaminda import edilir
try:
    from qc_kapisi import run_qc as _run_qc
    _QC_OK = True
    print("[server] QC kapisi hazir")
except Exception as _qc_e:
    print(f"[server] qc_kapisi yuklenemedi: {_qc_e}  (QC devre disi)")
    _QC_OK = False

# FIX: rife_interp.py is under runpod/, not video/
RIFE_SCRIPT = os.path.join(RUNPOD_DIR, "rife_interp.py")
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
_GPU_LOCK: asyncio.Lock = None  # initialized in lifespan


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
    global _GPU_LOCK
    _GPU_LOCK = asyncio.Lock()
    load_model()
    yield
    gc.collect()
    torch.cuda.empty_cache()


app = FastAPI(title="Wan2.1 Video API", lifespan=lifespan)

_HTML = """<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Wan2.1 Video Üretici</title>
<style>
*{box-sizing:border-box;margin:0;padding:0}
body{font-family:system-ui,sans-serif;background:#0f0f0f;color:#e0e0e0;min-height:100vh;display:flex;align-items:center;justify-content:center;padding:20px}
.card{background:#1a1a1a;border-radius:12px;padding:32px;width:100%;max-width:600px;box-shadow:0 4px 24px #0008}
h1{font-size:1.4rem;margin-bottom:24px;color:#fff}
label{display:block;font-size:.85rem;color:#aaa;margin-bottom:6px}
textarea,select{width:100%;background:#262626;border:1px solid #333;border-radius:8px;color:#e0e0e0;padding:10px 12px;font-size:.95rem;resize:vertical}
textarea{min-height:90px}
.row{margin-bottom:18px}
.range-row{display:flex;align-items:center;gap:12px}
input[type=range]{flex:1;accent-color:#7c6af7}
#dur-val{min-width:40px;text-align:right;color:#fff;font-weight:600}
select{cursor:pointer}
button{width:100%;padding:12px;background:#7c6af7;border:none;border-radius:8px;color:#fff;font-size:1rem;font-weight:600;cursor:pointer;transition:background .2s}
button:hover{background:#6a58e0}
button:disabled{background:#444;cursor:not-allowed}
#status{margin-top:16px;min-height:24px;font-size:.9rem;color:#aaa;text-align:center}
#result{margin-top:20px;text-align:center;display:none}
video{width:100%;border-radius:8px;max-height:400px}
.elapsed{margin-top:8px;font-size:.8rem;color:#666}
.enhanced{margin-top:8px;font-size:.8rem;color:#9d8fff;text-align:left;word-break:break-word}
</style>
</head>
<body>
<div class="card">
  <h1>&#127916; Wan2.1 Video Üretici</h1>
  <div class="row">
    <label for="prompt">Prompt</label>
    <textarea id="prompt" placeholder="Kısa Türkçe ya da İngilizce fikir... (örn: karda koşan tilki)"></textarea>
  </div>
  <div class="row" style="display:flex;align-items:center;gap:8px">
    <input type="checkbox" id="enhance" checked style="accent-color:#7c6af7;width:16px;height:16px">
    <label for="enhance" style="margin:0;color:#ccc;font-size:.85rem">✨ Promptu otomatik geliştir (Türkçe destekli)</label>
  </div>
  <div class="row">
    <label>Süre: <span id="dur-val">5</span> sn</label>
    <div class="range-row">
      <input type="range" id="duration" min="5" max="30" value="5">
    </div>
  </div>
  <div class="row">
    <label for="res">Çözünürlük</label>
    <select id="res">
      <option value="small">480x272 (en hızlı)</option>
      <option value="480p">480p (hızlı)</option>
      <option value="720p">720p (yavaş)</option>
      <option value="1080p">1080p 60fps (en yavaş, ESRGAN+RIFE)</option>
    </select>
  </div>
  <button id="btn" onclick="generate()">Üret</button>
  <div id="status"></div>
  <div id="result">
    <video id="vid" controls></video>
    <div class="elapsed" id="elapsed"></div>
    <div class="enhanced" id="enhanced" style="display:none"></div>
  </div>
</div>
<script>
document.getElementById('duration').addEventListener('input',function(){
  document.getElementById('dur-val').textContent=this.value;
});
let _prevUrl=null;
async function generate(){
  const prompt=document.getElementById('prompt').value.trim();
  if(!prompt){alert('Prompt giriniz');return;}
  const duration=parseInt(document.getElementById('duration').value);
  const resolution=document.getElementById('res').value;
  const enhance=document.getElementById('enhance').checked;
  const btn=document.getElementById('btn');
  const status=document.getElementById('status');
  const result=document.getElementById('result');
  const enhancedEl=document.getElementById('enhanced');
  btn.disabled=true;
  result.style.display='none';
  enhancedEl.style.display='none';
  const msg=resolution==='1080p'?'Video üretiliyor... (1080p 60fps pipeline: bu birkaç dakika sürebilir)':'Video üretiliyor... (bu birkaç dakika sürebilir)';
  status.textContent=msg;
  try{
    const resp=await fetch('/generate',{
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({prompt,resolution,duration,enhance,seed:Math.floor(Math.random()*99999)})
    });
    if(!resp.ok){const e=await resp.json();throw new Error(e.detail||resp.statusText);}
    const elapsed=resp.headers.get('X-Elapsed')||'?';
    const enhancedPrompt=resp.headers.get('X-Enhanced-Prompt')||'';
    const blob=await resp.blob();
    if(_prevUrl) URL.revokeObjectURL(_prevUrl);
    _prevUrl=URL.createObjectURL(blob);
    document.getElementById('vid').src=_prevUrl;
    document.getElementById('elapsed').textContent='Üretim süresi: '+elapsed+' sn';
    if(enhancedPrompt){
      enhancedEl.textContent='✨ Kullanılan prompt: '+enhancedPrompt;
      enhancedEl.style.display='block';
    }
    result.style.display='block';
    status.textContent='Hazır!';
  }catch(e){
    status.textContent='Hata: '+e.message;
  }finally{
    btn.disabled=false;
  }
}
</script>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
async def index():
    return HTMLResponse(_HTML)


class GenerateRequest(BaseModel):
    prompt:     str
    negative:   Optional[str]  = None
    # "small"=480x272 (en hizli), "480p"=832x480, "720p"=1280x720, "1080p"=832x480+upscale
    resolution: str            = "small"
    frames:     int            = 17   # tek clip icin; duration>0 ise MAX_FRAMES kullanilir
    duration:   float          = 0.0  # saniye: >0 ise coklu clip uretilir
    steps:      int            = 4
    guidance:   float          = 1.0
    seed:       int            = 42
    enhance:    bool           = True  # prompt_gelistir ile otomatik zenginlestir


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


def _rife_to_60(path_raw: str, path_32: str, path_60: str) -> bool:
    """16fps ham MP4'u RIFE x2 + ffmpeg ile 60fps'e donusturur. Basarisizsa False."""
    if not os.path.exists(RIFE_SCRIPT):
        return False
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
             "-movflags", "+faststart", path_60],
            check=True, capture_output=True
        )
        return True
    except subprocess.CalledProcessError as e:
        stderr = (e.stderr or b"").decode()[:300]
        print(f"[rife] Hata: {stderr}")
        return False


@app.get("/estimate")
async def estimate(duration: float = 5.0, resolution: str = "small"):
    """duration saniyesi icin tahmini sure (saniye cinsinden) doner."""
    secs_per_clip = MAX_FRAMES / SRC_FPS
    n_clips = math.ceil(max(duration, 0.1) / secs_per_clip)
    is_1b3  = ACTIVE_MODEL and "1.3B" in ACTIVE_MODEL

    clip_gen_s  = 25 if is_1b3 else 150
    clip_rife_s = 8
    total_s     = n_clips * (clip_gen_s + clip_rife_s)

    return {
        "duration_s":      duration,
        "n_clips":         n_clips,
        "model":           ACTIVE_MODEL or "unknown",
        "est_seconds":     total_s,
        "est_minutes":     round(total_s / 60, 1),
        "note":            "RTX 4090 icin tahmin; farkli GPU'da degisir",
    }


def _apply_qc(path: str, duration_secs: float, resolution: str, resp_headers: dict):
    """
    QC kapısını çalıştırır ve sonucu resp_headers['X-QC'] olarak ekler.
    Kalite kapısından geçemezse HTTPException(500) fırlatır.
    """
    if not _QC_OK:
        return
    try:
        req_dur = duration_secs if duration_secs > 0 else None
        qc = _run_qc(path, requested_duration=req_dur, target_res=resolution)
        summary = {"pass": qc["pass"], "errors": qc.get("errors", []),
                   "elapsed_secs": qc.get("elapsed_secs")}
        resp_headers["X-QC"] = json.dumps(summary, ensure_ascii=False)
        print(f"[qc] pass={qc['pass']}  errors={qc.get('errors')}  "
              f"elapsed={qc.get('elapsed_secs')}s")
        if not qc["pass"]:
            raise HTTPException(500, {"detail": "QC_FAILED", "qc": qc})
    except HTTPException:
        raise
    except Exception as _qce:
        print(f"[qc] beklenmedik hata, atlaniyor: {_qce}")


@app.post("/generate")
async def generate(req: GenerateRequest):
    global PIPE
    if PIPE is None:
        raise HTTPException(503, "Pipeline henuz hazir degil")

    if req.resolution == "720p":
        width, height = 1280, 720
    elif req.resolution in ("480p", "1080p"):
        # 1080p baz uretimi 480p'de yapar, sonra hd60.py ile upscale eder
        width, height = 832, 480
    else:
        width, height = 480, 272  # "small" veya varsayilan

    if req.duration > 30:
        raise HTTPException(400, "duration en fazla 30 saniye olabilir")

    negative = req.negative or WAN_NEGATIVE
    steps    = req.steps
    guidance = req.guidance

    # Otomatik prompt zenginlestirme
    final_prompt    = req.prompt
    enhanced_prompt = None
    if req.enhance and _GELISTIR_OK:
        try:
            dikey = height > width
            sonuc = _gelistir(req.prompt, dikey=dikey, llm=False)
            final_prompt    = sonuc["prompt"]
            enhanced_prompt = final_prompt
            print(f"[generate] prompt gelistirildi ({sonuc['yontem']}): {final_prompt[:80]}")
        except Exception as _ge:
            print(f"[generate] prompt gelistirme basarisiz, orijinal kullaniliyor: {_ge}")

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
          f"n_clips={n_clips}  duration={req.duration}s  resolution={req.resolution}")
    print(f"[generate] prompt: {final_prompt[:80]}")

    clip_60_paths = []
    intermediates = []

    async with _GPU_LOCK:
        for clip_idx in range(n_clips):
            gen = torch.Generator("cpu").manual_seed(req.seed + clip_idx)
            result = PIPE(
                prompt=final_prompt,
                negative_prompt=negative,
                height=height, width=width,
                num_frames=clip_frames,
                num_inference_steps=steps,
                guidance_scale=guidance,
                generator=gen,
            )
            frames_data = result.frames[0]
            del result
            gc.collect()
            torch.cuda.empty_cache()

            pfx       = os.path.join(OUTPUT_DIR, f"wan_{ts}_{uid}_c{clip_idx}")
            path_raw  = pfx + "_raw16.mp4"
            path_32   = pfx + "_32fps.mp4"
            path_60   = pfx + "_60fps.mp4"
            intermediates.extend([path_raw, path_32])

            tmpdir = tempfile.mkdtemp()
            try:
                _frames_to_mp4(frames_data, path_raw, tmpdir)
            finally:
                shutil.rmtree(tmpdir, ignore_errors=True)

            if _rife_to_60(path_raw, path_32, path_60):
                clip_60_paths.append(path_60)
            else:
                # RIFE basarisiz: 16fps clip direkt kullan
                shutil.move(path_raw, path_60)
                clip_60_paths.append(path_60)

            print(f"[generate] Clip {clip_idx+1}/{n_clips} hazir")

    # Birden fazla clip varsa concat et
    if len(clip_60_paths) == 1:
        shutil.move(clip_60_paths[0], path)
    else:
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

    # 1080p: Real-ESRGAN upscale + RIFE 60fps
    # FIX: use HD60_PY constant (points to runpod/hd60.py) instead of SCRIPT_DIR
    if req.resolution == "1080p":
        hd60_out = path.replace(".mp4", "_1080p60.mp4")
        print(f"[generate] 1080p pipeline basliyor: {path} -> {hd60_out}")
        try:
            subprocess.run(
                [sys.executable, HD60_PY, "--video", path, "--out", hd60_out],
                check=True, capture_output=True
            )
        except subprocess.CalledProcessError as e:
            stderr = (e.stderr or b"").decode()[:400]
            raise HTTPException(500, f"1080p upscale hatasi: {stderr}")
        path = hd60_out

    elapsed = time.time() - t0
    print(f"[generate] Bitti: {path}  ({elapsed:.0f} s)")

    resp_headers = {"X-Elapsed": str(round(elapsed, 1))}
    if enhanced_prompt:
        resp_headers["X-Enhanced-Prompt"] = enhanced_prompt[:500]

    # QC kapisi
    _apply_qc(path, req.duration, req.resolution, resp_headers)

    return FileResponse(
        path,
        media_type="video/mp4",
        filename=os.path.basename(path),
        headers=resp_headers,
    )


class ShortsRequest(BaseModel):
    prompt:    str
    negative:  Optional[str] = None
    duration:  float         = 5.0   # saniye, max 60
    steps:     int           = 0
    guidance:  float         = 0.0
    seed:      int           = 42


class ShortsResponse(BaseModel):
    path:     str
    elapsed:  float
    duration: float
    fps:      int
    qc:       Optional[dict] = None


@app.post("/shorts", response_model=ShortsResponse)
async def generate_shorts(req: ShortsRequest):
    """
    YouTube Shorts formatinda video uretir.
    - 9:16 dikey (540x960)
    - 60 fps cikti (ffmpeg minterpolate)
    - Maksimum 60 saniye
    """
    global PIPE
    if PIPE is None:
        raise HTTPException(503, "Pipeline henuz hazir degil")

    duration = min(max(req.duration, 1.0), 60.0)
    width, height = 540, 960  # 9:16 dikey

    # 16 fps icsel oran; model icin 4n+1 hizalama
    n_frames = max(int(duration * 16), 17)
    n_frames = ((n_frames - 1) // 4) * 4 + 1

    steps    = req.steps    or 50
    guidance = req.guidance or 5.0
    negative = req.negative or WAN_NEGATIVE
    gen = torch.Generator("cpu").manual_seed(req.seed)

    t0 = time.time()
    print(f"[shorts] {width}x{height} 60fps  steps={steps}  frames={n_frames}")
    print(f"[shorts] prompt: {req.prompt[:80]}")

    async with _GPU_LOCK:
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
        del result
        gc.collect()
        torch.cuda.empty_cache()

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    uid  = uuid.uuid4().hex[:8]
    path = os.path.join(OUTPUT_DIR, f"shorts_{time.strftime('%Y%m%d_%H%M%S')}_{uid}.mp4")

    tmpdir = tempfile.mkdtemp()
    try:
        for i, fr in enumerate(frames):
            img = Image.fromarray(fr) if not hasattr(fr, 'save') else fr
            img.save(os.path.join(tmpdir, f"{i:05d}.png"))
        # 16fps'ten 60fps'e interpolasyon
        subprocess.run(
            ["ffmpeg", "-y", "-framerate", "16",
             "-i", os.path.join(tmpdir, "%05d.png"),
             "-vf", "minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:vsbmc=1",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", path],
            check=True, capture_output=True
        )
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)

    elapsed = time.time() - t0
    actual_duration = (len(frames) - 1) / 16
    print(f"[shorts] Bitti: {path}  ({elapsed:.0f} s)")

    # QC kapisi
    qc_result = None
    if _QC_OK:
        try:
            qc_result = _run_qc(path, requested_duration=duration, target_res="shorts")
            print(f"[qc/shorts] pass={qc_result['pass']}  errors={qc_result.get('errors')}")
            if not qc_result["pass"]:
                raise HTTPException(500, {"detail": "QC_FAILED", "qc": qc_result})
        except HTTPException:
            raise
        except Exception as _qce:
            print(f"[qc/shorts] beklenmedik hata, atlaniyor: {_qce}")

    return ShortsResponse(
        path=path,
        elapsed=elapsed,
        duration=actual_duration,
        fps=60,
        qc=qc_result,
    )


@app.get("/video/{filename}")
async def get_video(filename: str):
    path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(path):
        raise HTTPException(404, "Dosya bulunamadi")
    return FileResponse(path, media_type="video/mp4")


class UpscaleResponse(BaseModel):
    path:     str
    upscaler: str
    elapsed:  float


@app.post("/upscale", response_model=UpscaleResponse)
async def upscale(video: UploadFile = File(...)):
    """Video dosyasi alir, SeedVR2 ile 1080p'ye buyutur (kurulu degilse Real-ESRGAN)."""
    uid    = uuid.uuid4().hex[:8]
    tmpdir = tempfile.mkdtemp()
    input_path  = os.path.join(tmpdir, f"input_{uid}.mp4")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    output_path = os.path.join(OUTPUT_DIR, f"upscaled_{time.strftime('%Y%m%d_%H%M%S')}_{uid}.mp4")

    try:
        content = await video.read()
        with open(input_path, "wb") as f:
            f.write(content)

        t0 = time.time()
        seedvr2_ready = (
            os.path.exists(SEEDVR2_CLI)
            and os.path.exists(SEEDVR2_MODEL)
            and os.path.exists(SEEDVR2_VAE)
        )
        upscaler = "esrgan"

        if seedvr2_ready:
            try:
                print(f"[upscale] SeedVR2 ile buyutuluyor: {input_path}")
                subprocess.run(
                    [
                        sys.executable, SEEDVR2_CLI,
                        "--input",      input_path,
                        "--output",     output_path,
                        "--model_path", SEEDVR2_MODEL,
                        "--vae_path",   SEEDVR2_VAE,
                        "--upscale",    "2",
                    ],
                    check=True, capture_output=True
                )
                upscaler = "seedvr2"
            except subprocess.CalledProcessError as exc:
                stderr = exc.stderr.decode(errors="replace")[:300]
                print(f"[upscale] SeedVR2 hatasi, Real-ESRGAN'a dusüluyor: {stderr}")

        if upscaler == "esrgan":
            # FIX: HD60_PY already points to runpod/hd60.py
            print(f"[upscale] Real-ESRGAN (hd60.py) ile buyutuluyor: {input_path}")
            try:
                subprocess.run(
                    [sys.executable, HD60_PY, "--video", input_path, "--out", output_path],
                    check=True, capture_output=True
                )
            except subprocess.CalledProcessError as exc:
                stderr = exc.stderr.decode(errors="replace")[:400]
                raise HTTPException(500, f"Upscale hatasi: {stderr}")

        elapsed = time.time() - t0
        print(f"[upscale] Bitti ({upscaler}): {output_path}  ({elapsed:.0f} s)")
        return UpscaleResponse(path=output_path, upscaler=upscaler, elapsed=elapsed)

    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


@app.get("/audio/{filename}")
async def get_audio(filename: str):
    path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(path):
        raise HTTPException(404, "Dosya bulunamadi")
    return FileResponse(path, media_type="audio/wav")


class TTSRequest(BaseModel):
    text:         str
    lang:         str   = "tr"
    exaggeration: float = 0.5
    cfg:          float = 0.5


class TTSResponse(BaseModel):
    path:    str
    elapsed: float


@app.post("/tts", response_model=TTSResponse)
async def tts(req: TTSRequest):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    uid      = uuid.uuid4().hex[:8]
    out_path = os.path.join(OUTPUT_DIR, f"tts_{time.strftime('%Y%m%d_%H%M%S')}_{uid}.wav")
    # FIX: use RUNPOD_DIR (not SCRIPT_DIR which is /root when server.py is downloaded to /root)
    tts_script = os.path.join(RUNPOD_DIR, "tts.py")
    t0 = time.time()
    print(f"[tts] metin: {req.text[:60]}  lang={req.lang}")
    # FIX: use sys.executable instead of "python3" to ensure the same interpreter/venv
    result = subprocess.run(
        [
            sys.executable, tts_script,
            "--text", req.text,
            "--out",  out_path,
            "--lang", req.lang,
            "--exaggeration", str(req.exaggeration),
            "--cfg", str(req.cfg),
        ],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        print(f"[tts] hata: {result.stderr[-500:]}")
        raise HTTPException(500, f"TTS hatasi: {result.stderr[-300:]}")
    elapsed = time.time() - t0
    print(f"[tts] Bitti: {out_path}  ({elapsed:.0f} s)")
    return TTSResponse(path=out_path, elapsed=elapsed)


class LipsyncResponse(BaseModel):
    path:    str
    elapsed: float


@app.post("/lipsync", response_model=LipsyncResponse)
async def lipsync(
    video: UploadFile = File(...),
    audio: UploadFile = File(...),
):
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    uid = uuid.uuid4().hex[:8]
    ts  = time.strftime('%Y%m%d_%H%M%S')

    video_path = os.path.join(OUTPUT_DIR, f"ls_in_v_{ts}_{uid}.mp4")
    audio_path = os.path.join(OUTPUT_DIR, f"ls_in_a_{ts}_{uid}.wav")
    out_path   = os.path.join(OUTPUT_DIR, f"lipsync_{ts}_{uid}.mp4")

    with open(video_path, "wb") as f:
        f.write(await video.read())
    with open(audio_path, "wb") as f:
        f.write(await audio.read())

    # FIX: use RUNPOD_DIR (not SCRIPT_DIR which is /root when server.py is at /root/)
    lipsync_script = os.path.join(RUNPOD_DIR, "lipsync.sh")
    t0 = time.time()
    print(f"[lipsync] video={video_path}  audio={audio_path}")
    result = subprocess.run(
        ["bash", lipsync_script, video_path, audio_path, out_path],
        capture_output=True, text=True,
    )
    # FIX: clean up input temp files regardless of success/failure
    for p in (video_path, audio_path):
        try:
            os.remove(p)
        except FileNotFoundError:
            pass
    if result.returncode != 0:
        print(f"[lipsync] hata: {result.stderr[-500:]}")
        raise HTTPException(500, f"Lipsync hatasi: {result.stderr[-300:]}")
    elapsed = time.time() - t0
    print(f"[lipsync] Bitti: {out_path}  ({elapsed:.0f} s)")
    return LipsyncResponse(path=out_path, elapsed=elapsed)


@app.get("/health")
async def health():
    return {
        "status": "ready" if PIPE is not None else "loading",
        "model": ACTIVE_MODEL,
        "lora": USING_LORA,
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none",
        "qc_enabled": _QC_OK,
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860, log_level="info")
