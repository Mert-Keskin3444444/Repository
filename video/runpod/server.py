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
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from PIL import Image
from pydantic import BaseModel

MODEL_ID    = "Wan-AI/Wan2.1-T2V-14B-Diffusers"
OUTPUT_DIR  = "/root/outputs"
HF_HOME     = "/workspace/hf"
SCRIPT_DIR  = os.path.dirname(os.path.abspath(__file__))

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
</style>
</head>
<body>
<div class="card">
  <h1>🎬 Wan2.1 Video Üretici</h1>
  <div class="row">
    <label for="prompt">Prompt</label>
    <textarea id="prompt" placeholder="A fox running through a snowy forest..."></textarea>
  </div>
  <div class="row">
    <label>Süre: <span id="dur-val">5</span> sn</label>
    <div class="range-row">
      <input type="range" id="duration" min="5" max="30" value="5">
    </div>
  </div>
  <div class="row">
    <label for="res">Çözünürлük</label>
    <select id="res">
      <option value="480p">480p (hızlı)</option>
      <option value="720p">720p (yavaş)</option>
    </select>
  </div>
  <button id="btn" onclick="generate()">Üret</button>
  <div id="status"></div>
  <div id="result">
    <video id="vid" controls></video>
    <div class="elapsed" id="elapsed"></div>
  </div>
</div>
<script>
document.getElementById('duration').addEventListener('input',function(){
  document.getElementById('dur-val').textContent=this.value;
});
async function generate(){
  const prompt=document.getElementById('prompt').value.trim();
  if(!prompt){alert('Prompt giriniz');return;}
  const duration=parseInt(document.getElementById('duration').value);
  const resolution=document.getElementById('res').value;
  const frames=Math.round(duration*16);
  const btn=document.getElementById('btn');
  const status=document.getElementById('status');
  const result=document.getElementById('result');
  btn.disabled=true;
  result.style.display='none';
  status.textContent='Video üretiliyor... (bu birkaç dakika sürebilir)';
  try{
    const resp=await fetch('/generate',{
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({prompt,resolution,frames,seed:Math.floor(Math.random()*99999)})
    });
    if(!resp.ok){const e=await resp.json();throw new Error(e.detail||resp.statusText);}
    const data=await resp.json();
    const filename=data.path.split('/').pop();
    document.getElementById('vid').src='/video/'+filename;
    document.getElementById('elapsed').textContent='Üretim süresi: '+data.elapsed.toFixed(0)+' sn';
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
    resolution: str            = "480p"
    frames:     int            = 0
    steps:      int            = 0
    guidance:   float          = 0.0
    seed:       int            = 42


class GenerateResponse(BaseModel):
    path:    str
    elapsed: float


@app.post("/generate", response_model=GenerateResponse)
async def generate(req: GenerateRequest):
    global PIPE
    if PIPE is None:
        raise HTTPException(503, "Pipeline henuz hazir degil")

    width, height = (1280, 720) if req.resolution == "720p" else (832, 480)
    n_frames = req.frames or 81
    n_frames  = ((n_frames - 1) // 4) * 4 + 1
    steps    = req.steps    or 50
    guidance = req.guidance or 5.0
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
    path = os.path.join(OUTPUT_DIR, f"wan14b_{time.strftime('%Y%m%d_%H%M%S')}_{uid}.mp4")

    tmpdir = tempfile.mkdtemp()
    try:
        for i, fr in enumerate(frames):
            img = Image.fromarray(fr) if not hasattr(fr, 'save') else fr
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
    return GenerateResponse(path=path, elapsed=elapsed)


@app.get("/video/{filename}")
async def get_video(filename: str):
    path = os.path.join(OUTPUT_DIR, filename)
    if not os.path.exists(path):
        raise HTTPException(404, "Dosya bulunamadi")
    return FileResponse(path, media_type="video/mp4")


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
    tts_script = os.path.join(SCRIPT_DIR, "tts.py")
    t0 = time.time()
    print(f"[tts] metin: {req.text[:60]}  lang={req.lang}")
    result = subprocess.run(
        [
            "python3", tts_script,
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

    lipsync_script = os.path.join(SCRIPT_DIR, "lipsync.sh")
    t0 = time.time()
    print(f"[lipsync] video={video_path}  audio={audio_path}")
    result = subprocess.run(
        ["bash", lipsync_script, video_path, audio_path, out_path],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        print(f"[lipsync] hata: {result.stderr[-500:]}")
        raise HTTPException(500, f"Lipsync hatasi: {result.stderr[-300:]}")
    elapsed = time.time() - t0
    print(f"[lipsync] Bitti: {out_path}  ({elapsed:.0f} s)")
    return LipsyncResponse(path=out_path, elapsed=elapsed)


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none",
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860, log_level="info")
