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
- POST /jobs/generate: anlik job_id doner, arka planda uretim (RunPod 524 proxy timeout cozumu)
- GET /status/{job_id}: uretim durumu, ilerleme, sonuc

SURELI URETIM ZAMANI TAHMINI (RTX 4090 icin):
  5s  (1 clip)  : 1.3B ~30s   |  14B ~3dk
  10s (2 clip)  : 1.3B ~1dk   |  14B ~6dk
  30s (6 clip)  : 1.3B ~3dk   |  14B ~18dk
  Not: RIFE isleme her clip icin +5-10s ekler.
"""
import asyncio
import functools
import gc
import math
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid
import json
from contextlib import asynccontextmanager
from typing import Optional

import torch
import uvicorn
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from PIL import Image
from pydantic import BaseModel

MODEL_14B_ID = "Wan-AI/Wan2.1-T2V-14B-Diffusers"
MODEL_1B3_ID = "Wan-AI/Wan2.1-T2V-1.3B-Diffusers"
LORA_14B     = "/workspace/loras/wan2.1_t2v_14b_lora_rank64_lightx2v_4step.safetensors"
LORA_1B3     = "/workspace/loras/wan2.1_t2v_1.3b_lora_rank64_lightx2v_4step.safetensors"
OUTPUT_DIR   = "/root/outputs"
HF_HOME      = "/workspace/hf"
SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))
TTS_PYTHON   = "/workspace/envs/tts/bin/python"

# BUG-11 FIX: pod'da betikler /workspace/video/runpod/ altinda; /upscale ve /tts burada
RUNPOD_DIR    = "/workspace/video/runpod"
HD60_PY       = os.path.join(RUNPOD_DIR, "hd60.py")
SEEDVR2_CLI   = "/workspace/apps/SeedVR2/inference_cli.py"
SEEDVR2_MODEL_DIR = "/workspace/models/SEEDVR2"  # hd60.py VARSAYILAN dosyasından DiT modelini seçer

_VIDEO_DIR = "/workspace/video"
if _VIDEO_DIR not in sys.path:
    sys.path.insert(0, _VIDEO_DIR)
try:
    from prompt_gelistir import gelistir as _gelistir
    _GELISTIR_OK = True
except Exception as _e:
    print(f"[server] prompt_gelistir yuklenemedi: {_e}  (entegrasyon devre disi)")
    _GELISTIR_OK = False

try:
    from qc_kapisi import run_qc as _run_qc
    _QC_OK = True
    print("[server] QC kapisi hazir")
except Exception as _qc_e:
    print(f"[server] qc_kapisi yuklenemedi: {_qc_e}  (QC devre disi)")
    _QC_OK = False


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

_pending_gpu_requests: int = 0
_QUEUE_MAX = 8

MAX_UPLOAD_BYTES = 500 * 1024 * 1024
_VALID_RESOLUTIONS = {"small", "480p", "720p", "1080p"}

# Async is takibi
_jobs: dict = {}
_jobs_lock = threading.Lock()
# create_task referanslarini tut; GC tarafindan silinmesini engeller
_background_tasks: set = set()


def _hf_model_cached(model_id: str) -> bool:
    name = model_id.replace("/", "--")
    # HuggingFace önbellek yapısı: HF_HOME/hub/models--<org>--<repo>
    return os.path.isdir(os.path.join(HF_HOME, "hub", f"models--{name}"))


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
        print("[server] 1.3B modeli bulundu -- hizli mod")
    else:
        model_id  = MODEL_14B_ID
        lora_path = LORA_14B if os.path.exists(LORA_14B) else None
        print("[server] 1.3B cache'de yok, 14B kullaniliyor")

    # local_files_only: model kesinlikle önbellekteyse HF HTTP isteklerini atla (3-10 s tasarruf)
    _cached = _hf_model_cached(model_id)
    _lfo = {"local_files_only": True} if _cached else {}
    if _lfo:
        print("[server] Önbellekten yükleniyor (local_files_only, HF HTTP atlanıyor)")
    else:
        print("[server] Model önbellekte yok, HF'den indirilecek")

    print(f"[server] {model_id} yukleniyor ...")
    t0 = time.time()

    t_vae = time.time()
    vae = AutoencoderKLWan.from_pretrained(
        model_id, subfolder="vae", torch_dtype=torch.float32,
        low_cpu_mem_usage=True, **_lfo,
    )
    print(f"[server] VAE okundu ({time.time()-t_vae:.1f} s)")

    t_pipe = time.time()
    pipe = WanPipeline.from_pretrained(
        model_id, vae=vae, torch_dtype=dtype,
        low_cpu_mem_usage=True, **_lfo,
    )
    print(f"[server] Pipeline CPU'da ({time.time()-t_pipe:.1f} s)")

    t_cuda = time.time()
    pipe.to("cuda")
    print(f"[server] GPU'ya tasindi ({time.time()-t_cuda:.1f} s)")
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
    print(f"[server] Pipeline hazir  ({time.time()-t0:.0f} s toplam)  model={model_id}  LoRA={USING_LORA}")


def _new_job() -> tuple:
    """Yeni bir is kaydi olusturur ve (jid, job) doner."""
    jid = uuid.uuid4().hex
    job = {
        "status":           "queued",
        "stage":            "kuyruga alindi",
        "progress":         0,
        "result":           None,
        "error":            None,
        "created_at":       time.time(),
        "elapsed":          0.0,
        "enhanced_prompt":  None,
        "qc":               None,
    }
    with _jobs_lock:
        _jobs[jid] = job
    return jid, job


async def _cleanup_jobs():
    """2 saatten eski is kayitlarini her 30 dakikada bir siler."""
    while True:
        await asyncio.sleep(1800)
        cutoff = time.time() - 7200
        with _jobs_lock:
            to_del = [jid for jid, j in _jobs.items() if j["created_at"] < cutoff]
            for jid in to_del:
                del _jobs[jid]
        if to_del:
            print(f"[cleanup] {len(to_del)} eski is kaydi silindi")


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _GPU_LOCK
    _GPU_LOCK = asyncio.Lock()
    load_model()
    # create_task referansini _background_tasks'a ekle; GC silemez
    _cleanup_task = asyncio.create_task(_cleanup_jobs())
    _background_tasks.add(_cleanup_task)
    _cleanup_task.add_done_callback(_background_tasks.discard)
    yield
    gc.collect()
    torch.cuda.empty_cache()


app = FastAPI(title="Wan2.1 Video API", lifespan=lifespan)

_HTML = r"""<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Wan2.1 Video Uretici</title>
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
.progress-bar{margin-top:12px;height:8px;background:#333;border-radius:4px;overflow:hidden;display:none}
.progress-fill{height:100%;background:#7c6af7;border-radius:4px;width:0%;transition:width .5s ease}
#result{margin-top:20px;text-align:center;display:none}
video{width:100%;border-radius:8px;max-height:400px}
.elapsed{margin-top:8px;font-size:.8rem;color:#666}
.enhanced{margin-top:8px;font-size:.8rem;color:#9d8fff;text-align:left;word-break:break-word}
</style>
</head>
<body>
<div class="card">
  <h1>&#127916; Wan2.1 Video Uretici</h1>
  <div class="row">
    <label for="prompt">Prompt</label>
    <textarea id="prompt" placeholder="Kisaca Turkce ya da Ingilizce fikir..."></textarea>
  </div>
  <div class="row" style="display:flex;align-items:center;gap:8px">
    <input type="checkbox" id="enhance" checked style="accent-color:#7c6af7;width:16px;height:16px">
    <label for="enhance" style="margin:0;color:#ccc;font-size:.85rem">Promptu otomatik gelistir (Turkce destekli)</label>
  </div>
  <div class="row">
    <label>Sure: <span id="dur-val">5</span> sn</label>
    <div class="range-row">
      <input type="range" id="duration" min="5" max="30" value="5">
    </div>
  </div>
  <div class="row">
    <label for="res">Cozunurluk</label>
    <select id="res">
      <option value="small">480x272 (en hizli)</option>
      <option value="480p">480p (hizli)</option>
      <option value="720p">720p (yavas)</option>
      <option value="1080p">1080p 60fps (en yavas, ESRGAN+RIFE)</option>
    </select>
  </div>
  <button id="btn" onclick="generate()">Uret</button>
  <div class="progress-bar" id="pbar"><div class="progress-fill" id="pfill"></div></div>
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
let _jobId=null;
let _pollTimer=null;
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
  const pbar=document.getElementById('pbar');
  const pfill=document.getElementById('pfill');
  if(_pollTimer){clearInterval(_pollTimer);_pollTimer=null;}
  btn.disabled=true;
  result.style.display='none';
  enhancedEl.style.display='none';
  pbar.style.display='none';
  pfill.style.width='0%';
  status.textContent='Is kuyruga aliniyor...';
  try{
    const resp=await fetch('/jobs/generate',{
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({prompt,resolution,duration,enhance,seed:Math.floor(Math.random()*99999)})
    });
    if(!resp.ok){const e=await resp.json();throw new Error(e.detail||resp.statusText);}
    const data=await resp.json();
    _jobId=data.job_id;
    pbar.style.display='block';
    status.textContent='Uretim basladi...';
    _pollStatus(btn,status,result,enhancedEl,pbar,pfill);
  }catch(e){
    status.textContent='Hata: '+e.message;
    btn.disabled=false;
  }
}
function _pollStatus(btn,status,result,enhancedEl,pbar,pfill){
  _pollTimer=setInterval(async()=>{
    try{
      const resp=await fetch('/status/'+_jobId);
      if(!resp.ok){
        clearInterval(_pollTimer);_pollTimer=null;
        status.textContent='Durum sorgulanamadi ('+resp.status+')';
        btn.disabled=false;
        return;
      }
      const data=await resp.json();
      pfill.style.width=data.progress+'%';
      status.textContent=(data.stage||'...')+(data.elapsed?' -- '+data.elapsed+'s gecti':'');
      if(data.status==='done'){
        clearInterval(_pollTimer);_pollTimer=null;
        pfill.style.width='100%';
        status.textContent='Hazir! ('+data.elapsed+' sn)';
        fetch('/video/'+data.result).then(r=>{
          if(!r.ok) throw new Error('Video indirilemedi');
          return r.blob();
        }).then(blob=>{
          if(_prevUrl) URL.revokeObjectURL(_prevUrl);
          _prevUrl=URL.createObjectURL(blob);
          document.getElementById('vid').src=_prevUrl;
          document.getElementById('elapsed').textContent='Uretim suresi: '+data.elapsed+' sn';
          if(data.enhanced_prompt){
            let ep=data.enhanced_prompt;
            try{ep=decodeURIComponent(ep);}catch(_){}
            enhancedEl.textContent='Kullanilan prompt: '+ep;
            enhancedEl.style.display='block';
          }
          result.style.display='block';
          btn.disabled=false;
        }).catch(e=>{
          status.textContent='Video indirme hatasi: '+e.message;
          btn.disabled=false;
        });
      }else if(data.status==='error'){
        clearInterval(_pollTimer);_pollTimer=null;
        status.textContent='Hata: '+data.error;
        btn.disabled=false;
      }
    }catch(e){
      clearInterval(_pollTimer);_pollTimer=null;
      status.textContent='Ag hatasi: '+e.message;
      btn.disabled=false;
    }
  },3000);
}
</script>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
async def index():
    return HTMLResponse(_HTML)


# ---------------------------------------------------------------------------
# Senkron (thread'de calisan) agir is fonksiyonlari
# ---------------------------------------------------------------------------

def _generate_clips_worker(
    final_prompt: str, negative: str,
    width: int, height: int, clip_frames: int, n_clips: int,
    steps: int, guidance: float, seed: int, ts: str, uid: str,
    job=None,  # async is ilerleme bildirimi icin; sync /generate None gecer
):
    """GPU uretim dongusu + RIFE. Event loop'u bloke etmemek icin thread'de calisir."""
    clip_60_paths: list = []
    intermediates: list = []

    for clip_idx in range(n_clips):
        if job is not None:
            job["stage"]    = f"klip {clip_idx+1}/{n_clips} uretiliyor"
            job["progress"] = 10 + int(60 * clip_idx / n_clips)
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
        path_32  = pfx + "_32fps.mp4"
        path_60  = pfx + "_60fps.mp4"
        intermediates.extend([path_raw, path_32])

        tmpdir = tempfile.mkdtemp()
        try:
            _frames_to_mp4(frames_data, path_raw, tmpdir)
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)

        if _rife_to_60(path_raw, path_32, path_60):
            clip_60_paths.append(path_60)
        else:
            shutil.move(path_raw, path_60)
            clip_60_paths.append(path_60)

        print(f"[generate] Clip {clip_idx+1}/{n_clips} hazir")

    return clip_60_paths, intermediates


def _concat_and_postprocess_worker(
    clip_60_paths: list, intermediates: list,
    path: str, duration: float, ts: str, uid: str, resolution: str,
):
    """Concat (GPU kullanmaz). Thread'de çalışır. 1080p büyütme ayrı: _hd60_worker (GPU kilidi içinde)."""
    if len(clip_60_paths) == 1:
        shutil.move(clip_60_paths[0], path)
        # BUG-3 FIX: tek clip'te de ara dosyaları temizle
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
    return path


def _hd60_worker(path: str) -> str:
    """1080p 60fps büyütme (Real-ESRGAN + RIFE). İKİSİ DE GPU kullanır: GPU kilidi İÇİNDE çağrılmalı."""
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
    # 480p ara çıktıyı sil (her 1080p isteğinde disk sızıntısı oluyordu)
    try:
        os.remove(path)
    except FileNotFoundError:
        pass
    return hd60_out


def _shorts_inference_worker(
    prompt: str, negative: str,
    width: int, height: int, n_frames: int, steps: int, guidance: float, seed: int,
):
    """Shorts icin GPU uretimi. Thread'de calisir."""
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
    """Kare listesini 60fps MP4'e kodlar. Thread'de calisir."""
    tmpdir = tempfile.mkdtemp()
    try:
        for i, fr in enumerate(frames):
            if hasattr(fr, 'save'):
                img = fr
            else:
                # BUG-15 FIX: Wan2.1 float32 [0,1] döndürür; fromarray uint8 bekler
                import numpy as _np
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
    """SeedVR2 veya ESRGAN upscale. Thread'de çalışır.
    SeedVR2, hd60.py üzerinden çağrılır: inference_cli.py'nin gerçek argümanları (konumsal video, --model_dir,
    --dit_model ...) orada doğru; eski doğrudan çağrı (--input/--model_path/--upscale) her seferinde hata verip
    sessizce ESRGAN'a düşüyordu. hd60.py SeedVR2 OOM olursa kendisi ESRGAN'a düşer ve UPSCALER= satırı basar."""
    cmd = [sys.executable, HD60_PY, "--video", input_path, "--out", output_path,
           "--upscaler", "seedvr2" if seedvr2_ready else "esrgan"]
    print(f"[upscale] hd60.py ({cmd[-1]}) ile buyutuluyor: {input_path}")
    try:
        r = subprocess.run(cmd, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as exc:
        raise RuntimeError(f"Upscale hatasi: {(exc.stderr or '')[-500:]}")
    upscaler = "esrgan"
    for line in (r.stdout or "").splitlines():
        if line.startswith("UPSCALER="):
            upscaler = line.split("=", 1)[1].strip()
    return upscaler


def _tts_worker(text: str, out_path: str, lang: str, exaggeration: float, cfg: float, tts_script: str):
    """TTS subprocess. Thread'de çalışır."""
    # Chatterbox yalnızca /workspace/envs/tts ortamında kurulu; sunucunun python'unda yok
    exe = TTS_PYTHON if os.path.exists(TTS_PYTHON) else sys.executable
    result = subprocess.run(
        [exe, tts_script,
         "--text", text, "--out", out_path,
         "--lang", lang,
         "--exaggeration", str(exaggeration),
         "--cfg", str(cfg)],
        capture_output=True, text=True,
    )
    return result


def _lipsync_worker(video_path: str, audio_path: str, out_path: str, lipsync_script: str):
    """Lipsync subprocess. Thread'de calisir."""
    result = subprocess.run(
        ["bash", lipsync_script, video_path, audio_path, out_path],
        capture_output=True, text=True,
    )
    return result


def _audio_embed_worker(video_path: str, audio_path: str, out_path: str):
    """ffmpeg AAC ses gome -- LatentSync basarisiz oldugunda fallback. Thread'de calisir."""
    result = subprocess.run(
        ["ffmpeg", "-y", "-i", video_path, "-i", audio_path,
         "-c:v", "copy", "-c:a", "aac", "-shortest", out_path],
        capture_output=True, text=True,
    )
    return result


async def _in_thread(func, *args):
    """Senkron fonksiyonu thread pool'da calistirir; event loop serbest kalir."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, func, *args)


async def _apply_qc(path: str, duration_secs: float, resolution: str) -> dict:
    if not _QC_OK:
        return {}
    try:
        req_dur = duration_secs if duration_secs > 0 else None
        qc = await _in_thread(_run_qc, path, req_dur, resolution)
        summary = {
            "pass":         qc["pass"],
            "errors":       qc.get("errors", []),
            "elapsed_secs": qc.get("elapsed_secs"),
        }
        if not qc["pass"]:
            print("[qc] UYARI: kalite başarısız — video yine de teslim ediliyor")
        return summary
    except Exception as _qce:
        print(f"[qc] beklenmedik hata, atlaniyor: {_qce}")
        return {}


# ---------------------------------------------------------------------------
# Async is arka plan gorevi -- RunPod 524 proxy timeout cozumu
# ---------------------------------------------------------------------------

async def _run_generate_job(jid: str, job: dict, req: "GenerateRequest"):
    """
    /jobs/generate tarafindan arka planda baslatilir.
    _pending_gpu_requests endpoint tarafindan artirildi; finally'de azaltilir.
    """
    t0 = time.time()
    try:
        prompt_stripped = req.prompt.strip()

        if req.resolution == "720p":
            width, height = 1280, 720
        elif req.resolution in ("480p", "1080p"):
            width, height = 832, 480
        else:
            width, height = 480, 272

        negative = req.negative or WAN_NEGATIVE

        final_prompt    = prompt_stripped
        job["stage"]    = "prompt hazirlaniyor"
        job["progress"] = 2
        if req.enhance and _GELISTIR_OK:
            try:
                dikey = height > width
                sonuc = _gelistir(prompt_stripped, dikey=dikey, llm=False)
                final_prompt = sonuc["prompt"]
                import urllib.parse
                job["enhanced_prompt"] = urllib.parse.quote(final_prompt[:200])
                print(f"[job:{jid[:8]}] prompt gelistirildi: {final_prompt[:80]}")
            except Exception as _ge:
                print(f"[job:{jid[:8]}] prompt gelistirme basarisiz: {_ge}")
        job["progress"] = 5

        if req.duration > 0:
            secs_per_clip = MAX_FRAMES / SRC_FPS
            n_clips       = math.ceil(req.duration / secs_per_clip)
            clip_frames   = MAX_FRAMES
        else:
            n_clips     = 1
            clip_frames = ((req.frames - 1) // 4) * 4 + 1

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        uid  = uuid.uuid4().hex[:8]
        ts   = time.strftime('%Y%m%d_%H%M%S')
        path = os.path.join(OUTPUT_DIR, f"wan_{ts}_{uid}.mp4")

        print(f"[job:{jid[:8]}] {width}x{height} steps={req.steps} frames={clip_frames} n_clips={n_clips}")

        job["stage"]    = "video uretiliyor"
        job["progress"] = 10
        async with _GPU_LOCK:
            clip_60_paths, intermediates = await _in_thread(
                _generate_clips_worker,
                final_prompt, negative, width, height, clip_frames, n_clips,
                req.steps, req.guidance, req.seed, ts, uid, job,
            )

        job["stage"]    = "klip birlestiriliyor"
        job["progress"] = 75
        # Concat GPU kullanmaz: kilit dışında, thread'de
        path = await _in_thread(
            _concat_and_postprocess_worker,
            clip_60_paths, intermediates, path, req.duration, ts, uid, req.resolution,
        )
        # 1080p: ESRGAN + RIFE GPU kullanır -> kilit İÇİNDE
        if req.resolution == "1080p":
            job["stage"]    = "1080p buyutuluyor"
            job["progress"] = 85
            async with _GPU_LOCK:
                path = await _in_thread(_hd60_worker, path)

        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            raise RuntimeError("Video uretimi basarisiz: cikti dosyasi bos veya yok")

        qc_result = await _apply_qc(path, req.duration, req.resolution)
        if qc_result:
            job["qc"] = qc_result

        elapsed = round(time.time() - t0, 1)
        print(f"[job:{jid[:8]}] tamamlandi: {path}  ({elapsed}s)")

        job["status"]   = "done"
        job["stage"]    = "tamamlandi"
        job["progress"] = 100
        job["elapsed"]  = elapsed
        job["result"]   = os.path.basename(path)

    except Exception as e:
        job["status"]  = "error"
        job["error"]   = str(e)
        job["elapsed"] = round(time.time() - t0, 1)
        print(f"[job:{jid[:8]}] hata: {e}")
    finally:
        global _pending_gpu_requests
        _pending_gpu_requests -= 1


# ---------------------------------------------------------------------------
# Ortak yardimci fonksiyonlar
# ---------------------------------------------------------------------------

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
    """16fps ham MP4'u RIFE x2 + ffmpeg ile 60fps'e donusturur. Basarisizsa False."""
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
    resolution: str            = "small"
    frames:     int            = 17
    duration:   float          = 0.0
    steps:      int            = 4
    guidance:   float          = 1.0
    seed:       int            = 42
    enhance:    bool           = True


def _validate_generate_request(req: GenerateRequest):
    """Ortak girdi dogrulamasi; hata varsa HTTPException firlatir."""
    prompt_stripped = req.prompt.strip()
    if not prompt_stripped:
        raise HTTPException(400, "prompt bos olamaz")
    if len(prompt_stripped) > 2000:
        raise HTTPException(400, "prompt en fazla 2000 karakter olabilir")
    if req.resolution not in _VALID_RESOLUTIONS:
        raise HTTPException(400, f"Gecersiz cozunurluk '{req.resolution}'. Gecerli: {sorted(_VALID_RESOLUTIONS)}")
    if req.duration < 0 or req.duration > 30:
        raise HTTPException(400, "duration 0-30 saniye arasinda olmali")
    if req.frames < 1 or req.frames > MAX_FRAMES:
        raise HTTPException(400, f"frames 1-{MAX_FRAMES} arasinda olmali")
    if req.steps < 1 or req.steps > 100:
        raise HTTPException(400, "steps 1-100 arasinda olmali")
    if req.guidance < 0 or req.guidance > 30:
        raise HTTPException(400, "guidance 0-30 arasinda olmali")


@app.post("/jobs/generate")
async def jobs_generate(req: GenerateRequest):
    """
    Aninda job_id doner (<1s); uretim arka planda devam eder.
    RunPod proxy 524 timeout sorununu cozer.
    GET /status/{job_id} ile ilerleme takip edilebilir.
    """
    global _pending_gpu_requests

    _validate_generate_request(req)

    if PIPE is None:
        raise HTTPException(503, "Pipeline henuz hazir degil")

    # Kuyruk kontrolu ve artirimi atomik (asyncio tek is parcacikli; await yok aralarinda)
    if _pending_gpu_requests >= _QUEUE_MAX:
        raise HTTPException(503, "Kuyruk dolu, kisa sure sonra tekrar deneyin")
    _pending_gpu_requests += 1  # endpoint arttirir; task finally'de azaltir

    jid, job = _new_job()
    task = asyncio.create_task(_run_generate_job(jid, job, req))
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)

    return JSONResponse({"job_id": jid})


@app.get("/status/{job_id}")
async def job_status(job_id: str):
    """Is durumu, ilerleme yüzdesi ve (tamamlandiysa) sonuc dosya adini doner."""
    with _jobs_lock:
        job = _jobs.get(job_id)
    if job is None:
        raise HTTPException(404, "Is bulunamadi veya suresi doldu")

    in_progress = job["status"] not in ("done", "error")
    elapsed = round(time.time() - job["created_at"], 1) if in_progress else job["elapsed"]

    return {
        "status":           job["status"],
        "stage":            job["stage"],
        "progress":         job["progress"],
        "result":           job["result"],
        "error":            job["error"],
        "elapsed":          elapsed,
        "enhanced_prompt":  job["enhanced_prompt"],
        "qc":               job.get("qc"),
    }


@app.post("/generate")
async def generate(req: GenerateRequest):
    """Senkron uretim endpoint'i (geriye donuk uyumluluk). Uzun isler icin /jobs/generate kullanin."""
    global PIPE, _pending_gpu_requests

    _validate_generate_request(req)
    prompt_stripped = req.prompt.strip()

    if PIPE is None:
        raise HTTPException(503, "Pipeline henuz hazir degil")

    if _pending_gpu_requests >= _QUEUE_MAX:
        raise HTTPException(503, "Kuyruk dolu, kisa sure sonra tekrar deneyin")
    _pending_gpu_requests += 1

    try:
        if req.resolution == "720p":
            width, height = 1280, 720
        elif req.resolution in ("480p", "1080p"):
            width, height = 832, 480
        else:
            width, height = 480, 272

        negative = req.negative or WAN_NEGATIVE
        steps    = req.steps
        guidance = req.guidance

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

        if req.duration > 0:
            secs_per_clip = MAX_FRAMES / SRC_FPS
            n_clips       = math.ceil(req.duration / secs_per_clip)
            clip_frames   = MAX_FRAMES
        else:
            n_clips     = 1
            clip_frames = ((req.frames - 1) // 4) * 4 + 1

        t0 = time.time()
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        uid  = uuid.uuid4().hex[:8]
        ts   = time.strftime('%Y%m%d_%H%M%S')
        path = os.path.join(OUTPUT_DIR, f"wan_{ts}_{uid}.mp4")

        print(f"[generate] {width}x{height}  steps={steps}  frames={clip_frames}  "
              f"n_clips={n_clips}  duration={req.duration}s  resolution={req.resolution}")
        print(f"[generate] prompt: {final_prompt[:80]}")

        async with _GPU_LOCK:
            clip_60_paths, intermediates = await _in_thread(
                _generate_clips_worker,
                final_prompt, negative, width, height, clip_frames, n_clips,
                steps, guidance, req.seed, ts, uid,
            )

        # Concat GPU kullanmaz: kilit dışında, thread'de
        try:
            path = await _in_thread(
                _concat_and_postprocess_worker,
                clip_60_paths, intermediates, path, req.duration, ts, uid, req.resolution,
            )
            # 1080p: ESRGAN + RIFE GPU kullanır -> kilit İÇİNDE (aksi halde sıradaki üretimle VRAM çakışır)
            if req.resolution == "1080p":
                async with _GPU_LOCK:
                    path = await _in_thread(_hd60_worker, path)
        except RuntimeError as e:
            raise HTTPException(500, str(e))

        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            raise HTTPException(500, "Video uretimi basarisiz: cikti dosyasi bos veya yok")

        elapsed = time.time() - t0
        print(f"[generate] Bitti: {path}  ({elapsed:.0f} s)")

        resp_headers = {"X-Elapsed": str(round(elapsed, 1))}
        if enhanced_prompt:
            # BUG-4 FIX: HTTP/1.1 header'ları Latin-1 gerektirir; Türkçe karakter (ğ,ş,ı…) 500'e yol açar
            import urllib.parse
            resp_headers["X-Enhanced-Prompt"] = urllib.parse.quote(enhanced_prompt[:200])

        qc_result = await _apply_qc(path, req.duration, req.resolution)
        if qc_result:
            resp_headers["X-QC"] = json.dumps(qc_result, ensure_ascii=True)
            if not qc_result.get("pass", True):
                resp_headers["X-QC-Warning"] = "qc_failed"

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
    qc:       Optional[dict] = None


@app.post("/shorts", response_model=ShortsResponse)
async def generate_shorts(req: ShortsRequest):
    """
    YouTube Shorts formatinda video uretir.
    - 9:16 dikey (480x848)
    - 60 fps cikti (ffmpeg minterpolate)
    - Maksimum 60 saniye
    """
    global PIPE, _pending_gpu_requests

    prompt_stripped = req.prompt.strip()
    if not prompt_stripped:
        raise HTTPException(400, "prompt bos olamaz")
    if len(prompt_stripped) > 2000:
        raise HTTPException(400, "prompt en fazla 2000 karakter olabilir")
    if req.steps < 0 or req.steps > 200:
        raise HTTPException(400, "steps 0-200 arasinda olmali (0 = otomatik)")
    if req.guidance < 0 or req.guidance > 30:
        raise HTTPException(400, "guidance 0-30 arasinda olmali (0 = otomatik)")

    if PIPE is None:
        raise HTTPException(503, "Pipeline henuz hazir degil")

    if _pending_gpu_requests >= _QUEUE_MAX:
        raise HTTPException(503, "Kuyruk dolu, kisa sure sonra tekrar deneyin")
    _pending_gpu_requests += 1

    try:
        duration = min(max(req.duration, 1.0), 60.0)
        # BUG-13 FIX: 540 % 16 ≠ 0 → Wan2.1 ValueError; 480x848 test edilmiş, OOM yok
        width, height = 480, 848

        n_frames = max(int(duration * 16), 17)
        n_frames = ((n_frames - 1) // 4) * 4 + 1
        # BUG-1 FIX: Wan2.1 max 81 kare destekler; /shorts clip bölme yapmıyor,
        # limit aşılınca CUDA assertion/OOM oluşur
        n_frames = min(n_frames, MAX_FRAMES)

        # LightX2V 4 adım LoRA birleştirildiyse 50 adım / CFG 5 hem ~12x yavaş hem görüntüyü yakar
        steps    = req.steps    or (4 if USING_LORA else 50)
        guidance = req.guidance or (1.0 if USING_LORA else 5.0)
        negative = req.negative or WAN_NEGATIVE

        t0 = time.time()
        print(f"[shorts] {width}x{height} 60fps  steps={steps}  frames={n_frames}")
        print(f"[shorts] prompt: {prompt_stripped[:80]}")

        async with _GPU_LOCK:
            frames = await _in_thread(
                _shorts_inference_worker,
                prompt_stripped, negative, width, height, n_frames, steps, guidance, req.seed,
            )

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        uid  = uuid.uuid4().hex[:8]
        path = os.path.join(OUTPUT_DIR, f"shorts_{time.strftime('%Y%m%d_%H%M%S')}_{uid}.mp4")

        try:
            await _in_thread(_shorts_encode_worker, frames, path)
        except RuntimeError as e:
            raise HTTPException(500, str(e))

        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            raise HTTPException(500, "Shorts uretimi basarisiz: cikti dosyasi bos veya yok")

        elapsed = time.time() - t0
        actual_duration = (len(frames) - 1) / 16
        print(f"[shorts] Bitti: {path}  ({elapsed:.0f} s)")
        qc_result = await _apply_qc(path, actual_duration, "shorts")
        return ShortsResponse(path=path, elapsed=elapsed, duration=actual_duration, fps=60,
                              qc=qc_result or None)

    finally:
        _pending_gpu_requests -= 1


@app.get("/video/{filename}")
async def get_video(filename: str):
    safe_name = os.path.basename(filename)
    if not safe_name or safe_name != filename:
        raise HTTPException(400, "Gecersiz dosya adi")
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
    content = await video.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"Dosya boyutu {MAX_UPLOAD_BYTES // 1024 // 1024} MB sinirini asiyor")

    uid    = uuid.uuid4().hex[:8]
    tmpdir = tempfile.mkdtemp()
    input_path  = os.path.join(tmpdir, f"input_{uid}.mp4")
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    output_path = os.path.join(OUTPUT_DIR, f"upscaled_{time.strftime('%Y%m%d_%H%M%S')}_{uid}.mp4")

    try:
        with open(input_path, "wb") as f:
            f.write(content)

        t0 = time.time()
        seedvr2_ready = os.path.exists(SEEDVR2_CLI) and os.path.isdir(SEEDVR2_MODEL_DIR)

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
    safe_name = os.path.basename(filename)
    if not safe_name or safe_name != filename:
        raise HTTPException(400, "Gecersiz dosya adi")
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
    text_stripped = req.text.strip()
    if not text_stripped:
        raise HTTPException(400, "text bos olamaz")
    if len(text_stripped) > 5000:
        raise HTTPException(400, "text en fazla 5000 karakter olabilir")
    if req.exaggeration < 0 or req.exaggeration > 2:
        raise HTTPException(400, "exaggeration 0-2 arasinda olmali")
    if req.cfg < 0 or req.cfg > 2:
        raise HTTPException(400, "cfg 0-2 arasinda olmali")

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    uid        = uuid.uuid4().hex[:8]
    out_path   = os.path.join(OUTPUT_DIR, f"tts_{time.strftime('%Y%m%d_%H%M%S')}_{uid}.wav")
    tts_script = os.path.join(RUNPOD_DIR, "tts.py")
    t0 = time.time()
    print(f"[tts] metin: {text_stripped[:60]}  lang={req.lang}")

    async with _GPU_LOCK:
        result = await _in_thread(
            _tts_worker, text_stripped, out_path, req.lang, req.exaggeration, req.cfg, tts_script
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
    video_content = await video.read()
    if len(video_content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"Video boyutu {MAX_UPLOAD_BYTES // 1024 // 1024} MB sinirini asiyor")
    audio_content = await audio.read()
    if len(audio_content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"Ses dosyasi boyutu {MAX_UPLOAD_BYTES // 1024 // 1024} MB sinirini asiyor")

    # Kurulum kontrolleri yuklenilen dosyalar diske YAZILMADAN once
    lipsync_script = os.path.join(RUNPOD_DIR, "lipsync.sh")
    if not os.path.exists(lipsync_script):
        raise HTTPException(503, "lipsync.sh bulunamiyor -- LatentSync kurulmadi")
    _LS_CKPT_DIR = "/workspace/apps/LatentSync/checkpoints"
    _ckpt1 = os.path.join(_LS_CKPT_DIR, "latentsync_unet.pt")
    _ckpt2 = os.path.join(_LS_CKPT_DIR, "whisper", "tiny.pt")
    if not os.path.exists(_ckpt1) or not os.path.exists(_ckpt2):
        raise HTTPException(503, "LatentSync checkpoint eksik -- bash /workspace/video/latentsync_kurulum.sh calistir")

    # Kurulum kontrolleri yüklenen dosyalar diske YAZILMADAN önce: aksi halde 503'te girdiler sızıyordu
    lipsync_script = os.path.join(RUNPOD_DIR, "lipsync.sh")
    # BUG-12 FIX: script yoksa 500 yerine anlamlı 503 döndür
    if not os.path.exists(lipsync_script):
        raise HTTPException(503, "lipsync.sh bulunamiyor — LatentSync kurulmadi")
    # BUG-14 FIX: checkpoint eksikse 503; yol PR #49 latentsync_kurulum.sh ile eşleşiyor
    _LS_CKPT_DIR = "/workspace/apps/LatentSync/checkpoints"
    _ckpt1 = os.path.join(_LS_CKPT_DIR, "latentsync_unet.pt")
    _ckpt2 = os.path.join(_LS_CKPT_DIR, "whisper", "tiny.pt")
    if not os.path.exists(_ckpt1) or not os.path.exists(_ckpt2):
        raise HTTPException(503, "LatentSync checkpoint eksik — bash /workspace/video/latentsync_kurulum.sh calistir")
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

    t0 = time.time()
    print(f"[lipsync] video={video_path}  audio={audio_path}")

    async with _GPU_LOCK:
        result = await _in_thread(_lipsync_worker, video_path, audio_path, out_path, lipsync_script)

    for p in (video_path, audio_path):
        try:
            os.remove(p)
        except FileNotFoundError:
            pass

    if result.returncode != 0:
        err = result.stderr[-500:] or result.stdout[-500:]
        print(f"[lipsync] hata: {err}")
        raise HTTPException(500, f"Lipsync hatasi: {(result.stderr or result.stdout)[-300:]}")

    elapsed = time.time() - t0
    print(f"[lipsync] Bitti: {out_path}  ({elapsed:.0f} s)")
    return LipsyncResponse(path=out_path, elapsed=elapsed)


@app.get("/health")
async def health():
    return {
        "status":     "ready" if PIPE is not None else "loading",
        "model":      ACTIVE_MODEL,
        "lora":       USING_LORA,
        "gpu":        torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none",
        "busy":       _GPU_LOCK.locked() if _GPU_LOCK else False,
        "queue":      _pending_gpu_requests,
        "queue_max":  _QUEUE_MAX,
        "jobs":       len(_jobs),
        "qc_enabled": _QC_OK,
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860, log_level="info")
