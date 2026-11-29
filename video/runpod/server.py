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
- speech!=None: Chatterbox TTS ile ses uretip videoya gomme (voice/emotion destekli)

SURELi URETIM ZAMANI TAHMINI (RTX 4090 icin):
  5s  (1 clip)  : 1.3B ~30s   |  14B ~3dk
  10s (2 clip)  : 1.3B ~1dk   |  14B ~6dk
  30s (6 clip)  : 1.3B ~3dk   |  14B ~18dk
  Not: RIFE isleme her clip icin +5-10s ekler.
"""
import asyncio
import functools
import gc
import json as _json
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

# Scriptler repo'da video/runpod/ altindadir; pod'da da ayni yola kopyalanir
RUNPOD_DIR    = "/workspace/video/runpod"
HD60_PY       = os.path.join(RUNPOD_DIR, "hd60.py")
SEEDVR2_CLI   = "/workspace/apps/SeedVR2/inference_cli.py"
SEEDVR2_MODEL = "/workspace/models/SEEDVR2/seedvr2_ema_3b_fp16.safetensors"
SEEDVR2_VAE   = "/workspace/models/SEEDVR2/ema_vae_fp16.safetensors"

# TTS: Chatterbox /workspace/envs/tts ortaminda yuklu
TTS_PYTHON  = "/workspace/envs/tts/bin/python"
SES_KLASORU = "/workspace/video/sesler"

# Erkek/kadin referans ses yollari (kurulum.sh tarafindan olusturulan dizine yerlestirilir)
VOICE_REFS = {
    "erkek": os.path.join(SES_KLASORU, "erkek.wav"),
    "kadın": os.path.join(SES_KLASORU, "kadin.wav"),
    "kadin": os.path.join(SES_KLASORU, "kadin.wav"),
}

# Duygu -> Chatterbox exaggeration / cfg_weight eslesmesi
EMOTION_PARAMS: dict = {
    "nötr":    {"exaggeration": 0.5, "cfg": 0.5},
    "notr":    {"exaggeration": 0.5, "cfg": 0.5},
    "duygulu": {"exaggeration": 0.8, "cfg": 0.3},
    "sinirli": {"exaggeration": 1.0, "cfg": 0.3},
    "sakin":   {"exaggeration": 0.3, "cfg": 0.7},
    "rahat":   {"exaggeration": 0.2, "cfg": 0.8},
    "relax":   {"exaggeration": 0.2, "cfg": 0.8},
}

_VIDEO_DIR = "/workspace/video"
if _VIDEO_DIR not in sys.path:
    sys.path.insert(0, _VIDEO_DIR)
try:
    from prompt_gelistir import gelistir as _gelistir
    _GELISTIR_OK = True
except Exception as _e:
    print(f"[server] prompt_gelistir yuklenemedi: {_e}  (entegrasyon devre disi)")
    _GELISTIR_OK = False

RIFE_SCRIPT = os.path.join(RUNPOD_DIR, "rife_interp.py")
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
_GPU_LOCK: asyncio.Lock = None

# Basit kuyruk derinliği sayacı (asyncio tek iş parçacıklı; await'siz blok GIL ile atomik)
_pending_gpu_requests: int = 0
_QUEUE_MAX = 8  # GPU kilidi için bekleyebilecek maksimum toplam istek

# Yükleme boyutu üst sınırı (500 MB)
MAX_UPLOAD_BYTES = 500 * 1024 * 1024

# Geçerli çözünürlük değerleri
_VALID_RESOLUTIONS = {"small", "480p", "720p", "1080p"}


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
.card{background:#1a1a1a;border-radius:12px;padding:32px;width:100%;max-width:620px;box-shadow:0 4px 24px #0008}
h1{font-size:1.4rem;margin-bottom:24px;color:#fff}
label{display:block;font-size:.85rem;color:#aaa;margin-bottom:6px}
textarea,select{width:100%;background:#262626;border:1px solid #333;border-radius:8px;color:#e0e0e0;padding:10px 12px;font-size:.95rem;resize:vertical}
textarea{min-height:80px}
.row{margin-bottom:16px}
.range-row{display:flex;align-items:center;gap:12px}
input[type=range]{flex:1;accent-color:#7c6af7}
#dur-val{min-width:40px;text-align:right;color:#fff;font-weight:600}
select{cursor:pointer}
.cols2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.check-row{display:flex;align-items:center;gap:8px}
.check-row input{accent-color:#7c6af7;width:16px;height:16px}
.check-row label{margin:0;color:#ccc;font-size:.85rem}
button{width:100%;padding:12px;background:#7c6af7;border:none;border-radius:8px;color:#fff;font-size:1rem;font-weight:600;cursor:pointer;transition:background .2s}
button:hover{background:#6a58e0}
button:disabled{background:#444;cursor:not-allowed}
#status{margin-top:16px;min-height:24px;font-size:.9rem;color:#aaa;text-align:center}
#result{margin-top:20px;text-align:center;display:none}
video{width:100%;border-radius:8px;max-height:400px}
.elapsed{margin-top:8px;font-size:.8rem;color:#666}
.enhanced{margin-top:8px;font-size:.8rem;color:#9d8fff;text-align:left;word-break:break-word}
.sep{border-top:1px solid #2a2a2a;margin:18px 0 16px}
.sec-title{font-size:.8rem;color:#7c6af7;font-weight:700;margin-bottom:12px;text-transform:uppercase;letter-spacing:.05em}
</style>
</head>
<body>
<div class="card">
  <h1>&#127916; Wan2.1 Video Üretici</h1>

  <div class="row">
    <label for="prompt">Prompt</label>
    <textarea id="prompt" placeholder="Kısa Türkçe ya da İngilizce fikir... (örn: karda koşan tilki)"></textarea>
  </div>
  <div class="row check-row">
    <input type="checkbox" id="enhance" checked>
    <label for="enhance">✨ Promptu otomatik geliştir (Türkçe destekli)</label>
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

  <div class="sep"></div>
  <div class="sec-title">&#127908; Konuşma (isteğe bağlı)</div>

  <div class="row">
    <label for="speech">Konuşma metni (boş bırakılırsa sessiz)</label>
    <textarea id="speech" style="min-height:60px" placeholder="Türkçe metin... (örn: Merhaba, bu bir deneme cümlesidir.)"></textarea>
  </div>
  <div class="row cols2">
    <div>
      <label for="voice">Ses</label>
      <select id="voice">
        <option value="nötr">Nötr</option>
        <option value="erkek">Erkek</option>
        <option value="kadın">Kadın</option>
      </select>
    </div>
    <div>
      <label for="emotion">Duygu</label>
      <select id="emotion">
        <option value="nötr">Nötr</option>
        <option value="duygulu">Duygulu</option>
        <option value="sinirli">Sinirli</option>
        <option value="sakin">Sakin</option>
        <option value="rahat">Rahat / Relax</option>
      </select>
    </div>
  </div>
  <div class="row check-row">
    <input type="checkbox" id="lipsync">
    <label for="lipsync">&#128442; Dudak senkronu (LatentSync — daha yavaş)</label>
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
  const speech=document.getElementById('speech').value.trim()||null;
  const voice=document.getElementById('voice').value;
  const emotion=document.getElementById('emotion').value;
  const lipsync=document.getElementById('lipsync').checked;
  const btn=document.getElementById('btn');
  const status=document.getElementById('status');
  const result=document.getElementById('result');
  const enhancedEl=document.getElementById('enhanced');
  btn.disabled=true;
  result.style.display='none';
  enhancedEl.style.display='none';
  let msg='Video üretiliyor...';
  if(speech) msg+=' + ses ekleniyor';
  if(lipsync) msg+=' + dudak senkronu';
  msg+=' (birkaç dakika sürebilir)';
  status.textContent=msg;
  try{
    const body={prompt,resolution,duration,enhance,seed:Math.floor(Math.random()*99999)};
    if(speech){body.speech=speech;body.voice=voice;body.emotion=emotion;body.lipsync=lipsync;}
    const resp=await fetch('/generate',{
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify(body)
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


# ---------------------------------------------------------------------------
# Senkron (thread'de çalışan) ağır iş fonksiyonları
# run_in_executor ile çağrılırlar: event loop serbest kalır, /health anında cevap verir.
# ---------------------------------------------------------------------------

def _generate_clips_worker(
    final_prompt: str, negative: str,
    width: int, height: int, clip_frames: int, n_clips: int,
    steps: int, guidance: float, seed: int, ts: str, uid: str,
):
    """GPU üretim döngüsü + RIFE. Event loop'u bloke etmemek için thread'de çalışır."""
    clip_60_paths: list = []
    intermediates: list = []

    for clip_idx in range(n_clips):
        gen = torch.Generator("cpu").manual_seed(seed + clip_idx)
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

        pfx      = os.path.join(OUTPUT_DIR, f"wan_{ts}_{uid}_c{clip_idx}")
        path_raw = pfx + "_raw16.mp4"
        path_60  = pfx + "_60fps.mp4"
        intermediates.append(path_raw)

        _frames_to_mp4_pipe(frames_data, path_raw, width, height)
        _to_60fps(path_raw, path_60)
        clip_60_paths.append(path_60)

        print(f"[generate] Clip {clip_idx+1}/{n_clips} hazir")

    return clip_60_paths, intermediates


def _concat_and_postprocess_worker(
    clip_60_paths: list, intermediates: list,
    path: str, duration: float, ts: str, uid: str, resolution: str,
):
    """Concat + isteğe bağlı 1080p upscale. Thread'de çalışır."""
    if len(clip_60_paths) == 1:
        shutil.move(clip_60_paths[0], path)
        for p in intermediates:
            try:
                os.remove(p)
            except FileNotFoundError:
                pass
    else:
        concat_txt = os.path.join(OUTPUT_DIR, f"wan_{ts}_{uid}_list.txt")
        with open(concat_txt, 'w') as f:
            for p in clip_60_paths:
                f.write(f"file '{p}'\n")
        all_intermediates = list(intermediates) + [concat_txt] + list(clip_60_paths)

        concat_cmd = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt]
        if duration > 0:
            concat_cmd += ["-t", str(duration)]
        concat_cmd += ["-c", "copy", "-movflags", "+faststart", path]
        try:
            subprocess.run(concat_cmd, check=True, capture_output=True)
        except subprocess.CalledProcessError as e:
            stderr = (e.stderr or b"").decode(errors="replace")[-400:]
            raise RuntimeError(f"Video birlestirme hatasi: {stderr}")

        for p in all_intermediates:
            try:
                os.remove(p)
            except FileNotFoundError:
                pass
    # 1080p upscale (CPU ağırlıklı; GPU kilidi dışında olabilir)
    if resolution == "1080p":
        hd60_out = path.replace(".mp4", "_1080p60.mp4")
        print(f"[generate] 1080p pipeline basliyor: {path} -> {hd60_out}")
        try:
            subprocess.run(
                [sys.executable, HD60_PY, "--video", path, "--out", hd60_out],
                check=True, capture_output=True
            )
        except subprocess.CalledProcessError as e:
            stderr = (e.stderr or b"").decode(errors="replace")[-500:]
            raise RuntimeError(f"1080p upscale hatasi: {stderr}")
        return hd60_out
    return path


def _shorts_inference_worker(
    prompt: str, negative: str,
    width: int, height: int, n_frames: int, steps: int, guidance: float, seed: int,
):
    """Shorts için GPU üretimi. Thread'de çalışır."""
    gc.collect()
    torch.cuda.empty_cache()
    gen = torch.Generator("cpu").manual_seed(seed)
    result = PIPE(
        prompt=prompt, negative_prompt=negative,
        height=height, width=width,
        num_frames=n_frames, num_inference_steps=steps,
        guidance_scale=guidance, generator=gen,
    )
    frames = result.frames[0]
    del result
    gc.collect()
    torch.cuda.empty_cache()
    return frames


def _shorts_encode_worker(frames, path: str):
    """Kare listesini 60fps MP4'e kodlar. Thread'de çalışır."""
    tmpdir = tempfile.mkdtemp()
    try:
        import numpy as _np
        for i, fr in enumerate(frames):
            if hasattr(fr, 'save'):
                img = fr
            else:
                arr = _np.array(fr)
                if arr.dtype != _np.uint8:
                    arr = (arr.clip(0, 1) * 255).astype(_np.uint8)
                img = Image.fromarray(arr)
            img.save(os.path.join(tmpdir, f"{i:05d}.png"))
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-framerate", "16",
                 "-i", os.path.join(tmpdir, "%05d.png"),
                 "-vf", "minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:vsbmc=1",
                 "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", path],
                check=True, capture_output=True
            )
        except subprocess.CalledProcessError as e:
            stderr = (e.stderr or b"").decode(errors="replace")[-400:]
            raise RuntimeError(f"Shorts ffmpeg hatasi: {stderr}")
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def _upscale_worker(input_path: str, output_path: str, seedvr2_ready: bool):
    """SeedVR2 veya ESRGAN upscale. Thread'de çalışır."""
    upscaler = "esrgan"
    if seedvr2_ready:
        try:
            print(f"[upscale] SeedVR2 ile buyutuluyor: {input_path}")
            subprocess.run(
                [sys.executable, SEEDVR2_CLI,
                 "--input", input_path, "--output", output_path,
                 "--model_path", SEEDVR2_MODEL, "--vae_path", SEEDVR2_VAE,
                 "--upscale", "2"],
                check=True, capture_output=True
            )
            upscaler = "seedvr2"
        except subprocess.CalledProcessError as exc:
            stderr = (exc.stderr or b"").decode(errors="replace")[-400:]
            print(f"[upscale] SeedVR2 hatasi, Real-ESRGAN'a dusüluyor: {stderr}")

    if upscaler == "esrgan":
        print(f"[upscale] Real-ESRGAN (hd60.py) ile buyutuluyor: {input_path}")
        try:
            subprocess.run(
                [sys.executable, HD60_PY, "--video", input_path, "--out", output_path],
                check=True, capture_output=True
            )
        except subprocess.CalledProcessError as exc:
            stderr = (exc.stderr or b"").decode(errors="replace")[-500:]
            raise RuntimeError(f"Upscale hatasi: {stderr}")
    return upscaler


def _tts_worker(
    text: str, out_path: str, lang: str, exaggeration: float, cfg: float,
    tts_script: str, tts_py: str = None, ref_path: str = None,
):
    """TTS subprocess. Thread'de çalışır. tts_py: Chatterbox venv python yolu."""
    exe = tts_py if tts_py and os.path.exists(tts_py) else sys.executable
    cmd = [
        exe, tts_script,
        "--text", text, "--out", out_path,
        "--lang", lang,
        "--exaggeration", str(exaggeration),
        "--cfg", str(cfg),
    ]
    if ref_path and os.path.exists(ref_path):
        cmd += ["--ref", ref_path]
    return subprocess.run(cmd, capture_output=True, text=True)


def _audio_embed_worker(video_path: str, audio_path: str, out_path: str):
    """ffmpeg ile ses gömer, GPU gerektirmez. Thread'de çalışır."""
    return subprocess.run(
        ["ffmpeg", "-y", "-i", video_path, "-i", audio_path,
         "-c:v", "copy", "-c:a", "aac", "-shortest",
         "-movflags", "+faststart", out_path],
        capture_output=True,
    )


def _lipsync_worker(video_path: str, audio_path: str, out_path: str, lipsync_script: str):
    """Lipsync subprocess. Thread'de çalışır."""
    return subprocess.run(
        ["bash", lipsync_script, video_path, audio_path, out_path],
        capture_output=True, text=True,
    )


async def _in_thread(func, *args):
    """Senkron fonksiyonu thread pool'da çalıştırır; event loop serbest kalır."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, func, *args)


# ---------------------------------------------------------------------------
# Ortak yardımcı fonksiyonlar
# ---------------------------------------------------------------------------

def _frames_to_mp4_pipe(frames_data, path_out: str, width: int, height: int):
    """PIL frame listesini rawvideo pipe ile 16fps MP4'e yazar (PNG aracisi yok)."""
    import numpy as _np
    import subprocess as _sp
    ff = _sp.Popen(
        ["ffmpeg", "-y", "-loglevel", "error",
         "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{width}x{height}", "-r", str(SRC_FPS), "-i", "pipe:0",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
         "-preset", "fast", path_out],
        stdin=_sp.PIPE
    )
    for fr in frames_data:
        if hasattr(fr, 'save'):
            arr = _np.array(fr)
        else:
            arr = _np.array(fr)
            if arr.dtype != _np.uint8:
                arr = (arr.clip(0, 1) * 255).astype(_np.uint8)
        ff.stdin.write(arr.tobytes())
    ff.stdin.close()
    ff.wait()


def _to_60fps(path_in: str, path_out: str) -> bool:
    """Herhangi bir fps MP4'u ffmpeg ile 60fps'e donusturur (cok hizli)."""
    try:
        _sp = __import__('subprocess')
        _sp.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", path_in,
             "-vf", "fps=60",
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
             "-preset", "fast", path_out],
            check=True, capture_output=True
        )
        return True
    except Exception as e:
        print(f"[fps] Hata: {e}")
        return False


def _frames_to_mp4(frames_data, path_out: str, tmpdir: str):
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
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-framerate", str(SRC_FPS),
             "-i", os.path.join(tmpdir, "%05d.png"),
             "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", path_out],
            check=True, capture_output=True
        )
    except subprocess.CalledProcessError as e:
        stderr = (e.stderr or b"").decode(errors="replace")[-500:]
        print(f"[frames_to_mp4] ffmpeg hatasi: {stderr}")
        raise RuntimeError(f"ffmpeg MP4 yazma hatasi: {stderr}") from e


def _rife_to_60(path_raw: str, path_32: str, path_60: str) -> bool:
    if not os.path.exists(RIFE_SCRIPT):
        print(f"[rife] Script bulunamadi: {RIFE_SCRIPT}")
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
        stderr = (e.stderr or b"").decode(errors="replace")[-400:]
        print(f"[rife] Hata: {stderr}")
        return False


def _audio_duration(path: str) -> float:
    """WAV/MP4 dosyasindaki ses suresini saniye olarak dondurur."""
    r = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_streams", path],
        capture_output=True, text=True
    )
    try:
        for s in _json.loads(r.stdout).get("streams", []):
            if s.get("codec_type") == "audio":
                return float(s.get("duration", 0))
    except Exception:
        pass
    return 0.0


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/estimate")
async def estimate(duration: float = 5.0, resolution: str = "small"):
    secs_per_clip = MAX_FRAMES / SRC_FPS
    n_clips = math.ceil(max(duration, 0.1) / secs_per_clip)
    is_1b3  = ACTIVE_MODEL and "1.3B" in ACTIVE_MODEL

    clip_gen_s  = 25 if is_1b3 else 150
    clip_rife_s = 8
    total_s     = n_clips * (clip_gen_s + clip_rife_s)

    return {
        "duration_s":  duration,
        "n_clips":     n_clips,
        "model":       ACTIVE_MODEL or "unknown",
        "est_seconds": total_s,
        "est_minutes": round(total_s / 60, 1),
        "note":        "RTX 4090 icin tahmin; farkli GPU'da degisir",
    }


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
    # Ses parametreleri
    speech:  Optional[str] = None    # konusturulacak metin (Turkce destekli)
    voice:   str           = "nötr"  # erkek | kadin | notr
    lang:    str           = "tr"
    emotion: str           = "nötr"  # notr | duygulu | sinirli | sakin | rahat
    lipsync: bool          = False   # True: LatentSync, False: ffmpeg AAC embed


@app.post("/generate")
async def generate(req: GenerateRequest):
    global PIPE, _pending_gpu_requests

    # --- Girdi doğrulama ---
    prompt_stripped = req.prompt.strip()
    if not prompt_stripped:
        raise HTTPException(400, "prompt boş olamaz")
    if len(prompt_stripped) > 2000:
        raise HTTPException(400, "prompt en fazla 2000 karakter olabilir")
    if req.resolution not in _VALID_RESOLUTIONS:
        raise HTTPException(400, f"Geçersiz çözünürlük '{req.resolution}'. Geçerli: {sorted(_VALID_RESOLUTIONS)}")
    if req.duration < 0 or req.duration > 30:
        raise HTTPException(400, "duration 0-30 saniye arasında olmalı")
    if req.frames < 1 or req.frames > MAX_FRAMES:
        raise HTTPException(400, f"frames 1-{MAX_FRAMES} arasında olmalı")
    if req.steps < 1 or req.steps > 100:
        raise HTTPException(400, "steps 1-100 arasında olmalı")
    if req.guidance < 0 or req.guidance > 30:
        raise HTTPException(400, "guidance 0-30 arasında olmalı")

    if PIPE is None:
        raise HTTPException(503, "Pipeline henuz hazir degil")

    # FIX: kuyruk derinliği kontrolü
    if _pending_gpu_requests >= _QUEUE_MAX:
        raise HTTPException(503, "Kuyruk dolu, kısa süre sonra tekrar deneyin")
    _pending_gpu_requests += 1

    try:
        if req.resolution == "720p":
            width, height = 1280, 720
        elif req.resolution in ("480p", "1080p"):
            width, height = 832, 480
        else:
            width, height = 480, 272  # "small"

        negative = req.negative or WAN_NEGATIVE
        steps    = req.steps
        guidance = req.guidance

        # Prompt gelistirme
        final_prompt    = prompt_stripped
        enhanced_prompt = None
        if req.enhance and _GELISTIR_OK:
            try:
                dikey = height > width
                sonuc = _gelistir(prompt_stripped, dikey=dikey, llm=False)
                final_prompt    = sonuc["prompt"]
                enhanced_prompt = final_prompt
                print(f"[generate] prompt gelistirildi ({sonuc['yontem']}): {final_prompt[:80]}")
            except Exception as _ge:
                print(f"[generate] prompt gelistirme basarisiz, orijinal kullaniliyor: {_ge}")

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        uid = uuid.uuid4().hex[:8]
        ts  = time.strftime('%Y%m%d_%H%M%S')
        t0  = time.time()

        # --- TTS: GPU kilidi ONCESI thread'de; ses suresine gore video suresini ayarla ---
        audio_path = None
        actual_dur = req.duration

        if req.speech:
            tts_script = os.path.join(RUNPOD_DIR, "tts.py")
            tts_py     = TTS_PYTHON if os.path.exists(TTS_PYTHON) else sys.executable
            emo_key    = req.emotion.lower().strip()
            emo        = EMOTION_PARAMS.get(emo_key, EMOTION_PARAMS["nötr"])
            audio_path = os.path.join(OUTPUT_DIR, f"tts_gen_{ts}_{uid}.wav")

            # Referans ses: erkek/kadin varsa ekle (ses klonlama)
            voice_key = req.voice.lower().strip()
            ref_path  = VOICE_REFS.get(voice_key)
            if ref_path and os.path.exists(ref_path):
                print(f"[generate] TTS referans ses: {ref_path}")
            else:
                ref_path = None
                print(f"[generate] TTS referans ses bulunamadi ({voice_key}), varsayilan kullaniliyor")

            print(f"[generate] TTS: '{req.speech[:60]}'  voice={req.voice}  emotion={req.emotion}  "
                  f"exag={emo['exaggeration']}  cfg={emo['cfg']}")

            tts_result = await _in_thread(
                _tts_worker,
                req.speech, audio_path, req.lang,
                emo["exaggeration"], emo["cfg"],
                tts_script, tts_py, ref_path,
            )
            if tts_result.returncode != 0:
                raise HTTPException(500, f"TTS hatasi: {tts_result.stderr[-300:]}")

            audio_secs = _audio_duration(audio_path)
            print(f"[generate] Ses suresi: {audio_secs:.2f} sn")

            # Video suresini ses suresine gore ayarla
            if audio_secs > 0:
                secs_per_clip     = MAX_FRAMES / SRC_FPS
                audio_dur_rounded = math.ceil(audio_secs / secs_per_clip) * secs_per_clip
                actual_dur        = max(req.duration, audio_dur_rounded)

        secs_per_clip = MAX_FRAMES / SRC_FPS
        if actual_dur > 0:
            n_clips     = math.ceil(actual_dur / secs_per_clip)
            clip_frames = MAX_FRAMES
        else:
            n_clips     = 1
            clip_frames = ((req.frames - 1) // 4) * 4 + 1

        path = os.path.join(OUTPUT_DIR, f"wan_{ts}_{uid}.mp4")

        print(f"[generate] {width}x{height}  steps={steps}  frames={clip_frames}  "
              f"n_clips={n_clips}  duration={actual_dur}s  resolution={req.resolution}")
        print(f"[generate] prompt: {final_prompt[:80]}")

        # FIX: GPU ağır iş thread'e alındı; event loop serbest kalır (örn. /health anında cevap verir)
        async with _GPU_LOCK:
            clip_60_paths, intermediates = await _in_thread(
                _generate_clips_worker,
                final_prompt, negative, width, height, clip_frames, n_clips,
                steps, guidance, req.seed, ts, uid,
            )

        # Concat + 1080p upscale (GPU kilidi dışında, ama yine thread'de)
        try:
            path = await _in_thread(
                _concat_and_postprocess_worker,
                clip_60_paths, intermediates, path, actual_dur, ts, uid, req.resolution,
            )
        except RuntimeError as e:
            raise HTTPException(500, str(e))

        # --- Ses gömme / lipsync ---
        if audio_path and os.path.exists(audio_path):
            out_sesli = path.replace(".mp4", "_sesli.mp4")
            if req.lipsync:
                lipsync_script = os.path.join(RUNPOD_DIR, "lipsync.sh")
                print(f"[generate] LatentSync uygulanıyor ...")
                # Lipsync CUDA kullanir: GPU kilidi gerekli
                async with _GPU_LOCK:
                    r = await _in_thread(_lipsync_worker, path, audio_path, out_sesli, lipsync_script)
                if r.returncode == 0:
                    path = out_sesli
                else:
                    print(f"[generate] Lipsync hatasi (sessiz video dondurulur): {r.stderr[-300:]}")
            else:
                print(f"[generate] Ses gomme (ffmpeg AAC) ...")
                r = await _in_thread(_audio_embed_worker, path, audio_path, out_sesli)
                if r.returncode == 0:
                    path = out_sesli
                else:
                    stderr = r.stderr.decode(errors="replace")[-200:]
                    print(f"[generate] Ses gomme hatasi: {stderr}")

            try:
                os.remove(audio_path)
            except FileNotFoundError:
                pass

        # FIX: 0 byte çıktı kontrolü
        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            raise HTTPException(500, "Video üretimi başarısız: çıktı dosyası boş veya yok")

        elapsed = time.time() - t0
        print(f"[generate] Bitti: {path}  ({elapsed:.0f} s)")

        resp_headers = {"X-Elapsed": str(round(elapsed, 1))}
        if enhanced_prompt:
            import urllib.parse
            resp_headers["X-Enhanced-Prompt"] = urllib.parse.quote(enhanced_prompt[:200])

        return FileResponse(
            path,
            media_type="video/mp4",
            filename=os.path.basename(path),
            headers=resp_headers,
        )

    except RuntimeError as e:
        raise HTTPException(500, str(e))
    finally:
        _pending_gpu_requests -= 1


class ShortsRequest(BaseModel):
    prompt:    str
    negative:  Optional[str] = None
    duration:  float         = 5.0
    steps:     int           = 0
    guidance:  float         = 0.0
    seed:      int           = 42


class ShortsResponse(BaseModel):
    path:     str
    elapsed:  float
    duration: float
    fps:      int


@app.post("/shorts", response_model=ShortsResponse)
async def generate_shorts(req: ShortsRequest):
    """
    YouTube Shorts formatinda video uretir.
    - 9:16 dikey (480x848)
    - 60 fps cikti (ffmpeg minterpolate)
    - Maksimum 60 saniye
    """
    global PIPE, _pending_gpu_requests

    # --- Girdi doğrulama ---
    prompt_stripped = req.prompt.strip()
    if not prompt_stripped:
        raise HTTPException(400, "prompt boş olamaz")
    if len(prompt_stripped) > 2000:
        raise HTTPException(400, "prompt en fazla 2000 karakter olabilir")
    if req.steps < 0 or req.steps > 200:
        raise HTTPException(400, "steps 0-200 arasında olmalı (0 = otomatik)")
    if req.guidance < 0 or req.guidance > 30:
        raise HTTPException(400, "guidance 0-30 arasında olmalı (0 = otomatik)")

    if PIPE is None:
        raise HTTPException(503, "Pipeline henuz hazir degil")

    # FIX: kuyruk derinliği kontrolü
    if _pending_gpu_requests >= _QUEUE_MAX:
        raise HTTPException(503, "Kuyruk dolu, kısa süre sonra tekrar deneyin")
    _pending_gpu_requests += 1

    try:
        duration = min(max(req.duration, 1.0), 60.0)
        width, height = 480, 848  # 9:16, div by 16, fits 14B+LoRA on A40

        n_frames = max(int(duration * 16), 17)
        n_frames = ((n_frames - 1) // 4) * 4 + 1
        n_frames = min(n_frames, MAX_FRAMES)  # BUG-1 FIX: OOM guard

        steps    = req.steps    or 50
        guidance = req.guidance or 5.0
        negative = req.negative or WAN_NEGATIVE

        t0 = time.time()
        print(f"[shorts] {width}x{height} 60fps  steps={steps}  frames={n_frames}")
        print(f"[shorts] prompt: {prompt_stripped[:80]}")

        # FIX: GPU iş thread'e alındı
        async with _GPU_LOCK:
            frames = await _in_thread(
                _shorts_inference_worker,
                prompt_stripped, negative, width, height, n_frames, steps, guidance, req.seed,
            )

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        uid  = uuid.uuid4().hex[:8]
        path = os.path.join(OUTPUT_DIR, f"shorts_{time.strftime('%Y%m%d_%H%M%S')}_{uid}.mp4")

        # FIX: kodlama da thread'de
        try:
            await _in_thread(_shorts_encode_worker, frames, path)
        except RuntimeError as e:
            raise HTTPException(500, str(e))

        # FIX: 0 byte çıktı kontrolü
        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            raise HTTPException(500, "Shorts üretimi başarısız: çıktı dosyası boş veya yok")

        elapsed = time.time() - t0
        actual_duration = (len(frames) - 1) / 16
        print(f"[shorts] Bitti: {path}  ({elapsed:.0f} s)")
        return ShortsResponse(path=path, elapsed=elapsed, duration=actual_duration, fps=60)

    finally:
        _pending_gpu_requests -= 1


@app.get("/video/{filename}")
async def get_video(filename: str):
    # FIX: path traversal koruması — ../../../etc/passwd vb. engellenır
    safe_name = os.path.basename(filename)
    if not safe_name or safe_name != filename:
        raise HTTPException(400, "Geçersiz dosya adı")
    path = os.path.join(OUTPUT_DIR, safe_name)
    if not os.path.isfile(path):
        raise HTTPException(404, "Dosya bulunamadi")
    return FileResponse(path, media_type="video/mp4")


class UpscaleResponse(BaseModel):
    path:     str
    upscaler: str
    elapsed:  float


@app.post("/upscale", response_model=UpscaleResponse)
async def upscale(video: UploadFile = File(...)):
    """Video dosyasi alir, SeedVR2 ile 1080p'ye buyutur (kurulu degilse Real-ESRGAN)."""
    # FIX: yükleme boyutu sınırı
    content = await video.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"Dosya boyutu {MAX_UPLOAD_BYTES // 1024 // 1024} MB sınırını aşıyor")

    uid    = uuid.uuid4().hex[:8]
    tmpdir = tempfile.mkdtemp()
    input_path  = os.path.join(tmpdir, f"input_{uid}.mp4")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    output_path = os.path.join(OUTPUT_DIR, f"upscaled_{time.strftime('%Y%m%d_%H%M%S')}_{uid}.mp4")

    try:
        with open(input_path, "wb") as f:
            f.write(content)

        t0 = time.time()
        seedvr2_ready = (
            os.path.exists(SEEDVR2_CLI)
            and os.path.exists(SEEDVR2_MODEL)
            and os.path.exists(SEEDVR2_VAE)
        )

        # FIX: GPU kilidi + thread — upscale GPU kullanır; event loop serbest kalır
        try:
            async with _GPU_LOCK:
                upscaler = await _in_thread(_upscale_worker, input_path, output_path, seedvr2_ready)
        except RuntimeError as e:
            raise HTTPException(500, str(e))

        elapsed = time.time() - t0
        print(f"[upscale] Bitti ({upscaler}): {output_path}  ({elapsed:.0f} s)")
        return UpscaleResponse(path=output_path, upscaler=upscaler, elapsed=elapsed)

    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


@app.get("/audio/{filename}")
async def get_audio(filename: str):
    # FIX: path traversal koruması
    safe_name = os.path.basename(filename)
    if not safe_name or safe_name != filename:
        raise HTTPException(400, "Geçersiz dosya adı")
    path = os.path.join(OUTPUT_DIR, safe_name)
    if not os.path.isfile(path):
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
    # --- Girdi doğrulama ---
    text_stripped = req.text.strip()
    if not text_stripped:
        raise HTTPException(400, "text boş olamaz")
    if len(text_stripped) > 5000:
        raise HTTPException(400, "text en fazla 5000 karakter olabilir")
    if req.exaggeration < 0 or req.exaggeration > 2:
        raise HTTPException(400, "exaggeration 0-2 arasında olmalı")
    if req.cfg < 0 or req.cfg > 2:
        raise HTTPException(400, "cfg 0-2 arasında olmalı")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    uid        = uuid.uuid4().hex[:8]
    out_path   = os.path.join(OUTPUT_DIR, f"tts_{time.strftime('%Y%m%d_%H%M%S')}_{uid}.wav")
    tts_script = os.path.join(RUNPOD_DIR, "tts.py")
    tts_py     = TTS_PYTHON if os.path.exists(TTS_PYTHON) else sys.executable
    t0 = time.time()
    print(f"[tts] metin: {text_stripped[:60]}  lang={req.lang}")

    # FIX: GPU kilidi + thread — Chatterbox TTS GPU kullanır; event loop serbest kalır
    async with _GPU_LOCK:
        result = await _in_thread(
            _tts_worker, text_stripped, out_path, req.lang,
            req.exaggeration, req.cfg, tts_script, tts_py, None,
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
    # FIX: yükleme boyutu sınırı
    video_content = await video.read()
    if len(video_content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"Video boyutu {MAX_UPLOAD_BYTES // 1024 // 1024} MB sınırını aşıyor")
    audio_content = await audio.read()
    if len(audio_content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"Ses dosyası boyutu {MAX_UPLOAD_BYTES // 1024 // 1024} MB sınırını aşıyor")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    uid = uuid.uuid4().hex[:8]
    ts  = time.strftime('%Y%m%d_%H%M%S')

    video_path = os.path.join(OUTPUT_DIR, f"ls_in_v_{ts}_{uid}.mp4")
    audio_path = os.path.join(OUTPUT_DIR, f"ls_in_a_{ts}_{uid}.wav")
    out_path   = os.path.join(OUTPUT_DIR, f"lipsync_{ts}_{uid}.mp4")

    with open(video_path, "wb") as f:
        f.write(video_content)
    with open(audio_path, "wb") as f:
        f.write(audio_content)

    # LatentSync kurulumu kontrol et
    LATENTSYNC_DIR = "/workspace/apps/LatentSync"
    if not os.path.isdir(LATENTSYNC_DIR):
        raise HTTPException(503, "LatentSync kurulu degil. Kurmak icin: /workspace/apps/LatentSync")
    lipsync_script = os.path.join(RUNPOD_DIR, "lipsync.sh")
    t0 = time.time()
    print(f"[lipsync] video={video_path}  audio={audio_path}")

    # FIX: GPU kilidi + thread — LatentSync GPU kullanır; event loop serbest kalır
    async with _GPU_LOCK:
        result = await _in_thread(_lipsync_worker, video_path, audio_path, out_path, lipsync_script)

    # Girdi dosyalarını temizle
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
    # FIX: /health artık üretim sırasında da anında cevap verir (ağır iş thread'de)
    return {
        "status":    "ready" if PIPE is not None else "loading",
        "model":     ACTIVE_MODEL,
        "lora":      USING_LORA,
        "gpu":       torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none",
        "busy":      _GPU_LOCK.locked() if _GPU_LOCK else False,
        "queue":     _pending_gpu_requests,
        "queue_max": _QUEUE_MAX,
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860, log_level="info")
