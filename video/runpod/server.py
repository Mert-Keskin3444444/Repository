#!/usr/bin/env python3
"""
Wan2.1 T2V warm API server.
- 1.3B model cache'de varsa kullanir (hizli mod).
- 14B fallback: 480x272, 17 kare, 4 adim.
- duration>0: coklu clip uretilip concat edilir (ornek: duration=30 -> ~6 clip).
- Her clip RIFE in-process (baslangicta yuklenir) + rawvideo pipe -> tek geciste 60fps MP4.
  RIFE yuklenemezse subprocess fallback, o da olmazsa 16fps cikti.
- GET /: karanlik temali web arayuzu
- POST /tts: Chatterbox TTS ile WAV ses olusturur
- POST /lipsync: LatentSync ile dudak senkronu MP4 olusturur
- POST /upscale: SeedVR2 veya Real-ESRGAN ile video buyutme
- POST /shorts: 9:16 dikey 60fps YouTube Shorts uretimi
- enhance=True: prompt_gelistir.py ile otomatik prompt zenginlestirme
- resolution=1080p: Real-ESRGAN + RIFE ile 1080p 60fps upscale
- speech!=None: Chatterbox TTS ile ses uretilir, LatentSync dudak senkronu otomatik uygulanir (voice/emotion destekli)
- POST /jobs/generate: anlik job_id doner, arka planda uretim (RunPod 524 proxy timeout cozumu)
- GET /status/{job_id}: uretim durumu, ilerleme, sonuc

SURELI URETIM ZAMANI TAHMINI (A40 icin, in-process RIFE ile):
  5s  (1 clip)  : 1.3B ~18s   |  14B ~18s
  10s (2 clip)  : 1.3B ~36s   |  14B ~36s
  30s (6 clip)  : 1.3B ~108s  |  14B ~108s
  Not: in-process RIFE her clip icin +3-4s (eskiden +10-15s subprocess ile).
"""
import asyncio
import functools
import gc
import importlib.util
import json as _json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import uuid
from contextlib import asynccontextmanager
from typing import Optional

import torch
import torch.nn.functional as F
import uvicorn
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from PIL import Image
from pydantic import BaseModel

MODEL_14B_ID = "Wan-AI/Wan2.1-T2V-14B-Diffusers"
MODEL_1B3_ID = "Wan-AI/Wan2.1-T2V-1.3B-Diffusers"
# USE_I2V=1 ortam değişkeni ile başlatılınca yüklenir; reference_image_b64 ile karakter tutarlılığı
MODEL_I2V_ID = "Wan-AI/Wan2.1-I2V-14B-480P-Diffusers"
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

try:
    from konu_genislet import genislet as _genislet_konu
except Exception as _ke:
    print(f"[server] konu_genislet yuklenemedi: {_ke}  (konu → metin genisleme devre disi)")
    def _genislet_konu(konu, **_):  # noqa: E302
        return konu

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
PIPE_IS_I2V  = False   # USE_I2V=1 ile başlatılınca True; reference_image_b64 ile karakter tutarlılığı
USING_LORA   = False
ACTIVE_MODEL = None
_GPU_LOCK: asyncio.Lock = None
_PIPE_RELOAD_FAILED = False  # Son lipsync reload basarisiz; /health status: reload_failed

# Basit kuyruk derinliği sayacı (asyncio tek iş parçacıklı; await'siz blok GIL ile atomik)
_pending_gpu_requests: int = 0
_QUEUE_MAX = 8

MAX_UPLOAD_BYTES = 500 * 1024 * 1024
_VALID_RESOLUTIONS = {"small", "480p", "720p", "1080p"}

# In-process RIFE (PR #39: startup'ta bir kez yuklenir, her klip icin yeniden yuklenmez)
RIFE_NET  = None
RIFE_HALF = False
RIFE_REPO = "/workspace/apps/Practical-RIFE"

# Async is takibi
_jobs: dict = {}
_jobs_lock = threading.Lock()
# create_task referanslarini tut; GC tarafindan silinmesini engeller
_background_tasks: set = set()


def _hf_model_cached(model_id: str) -> bool:
    name = model_id.replace("/", "--")
    # HuggingFace önbellek yapısı: HF_HOME/hub/models--<org>--<repo>
    return os.path.isdir(os.path.join(HF_HOME, "hub", f"models--{name}"))


def _load_rife():
    """RIFE 4.26 modelini bellegee yukler (in-process). Basarisizsa subprocess fallback."""
    global RIFE_NET, RIFE_HALF
    train_log = os.path.join(RIFE_REPO, "train_log")
    flownet   = os.path.join(train_log, "flownet.pkl")
    if not os.path.exists(flownet):
        print("[server] RIFE flownet.pkl bulunamadi — subprocess fallback aktif")
        return
    try:
        if RIFE_REPO not in sys.path:
            sys.path.insert(0, RIFE_REPO)
        spec = importlib.util.spec_from_file_location(
            "IFNet_HDv3_server", os.path.join(train_log, "IFNet_HDv3.py")
        )
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        net = mod.IFNet()
        sd  = torch.load(flownet, map_location="cpu", weights_only=False)
        sd  = {nk: v for k, v in sd.items()
               for nk in [k.replace("module.", "")]
               if not nk.startswith(("teacher.", "caltime."))}
        net.load_state_dict(sd, strict=True)
        cap      = torch.cuda.get_device_capability(0)[0] if torch.cuda.is_available() else 0
        half     = cap >= 8
        RIFE_NET  = net.eval().cuda()
        RIFE_HALF = half
        # weights fp32'de tutulur; forward pass autocast ile fp16 yapilir (dtype uyumsuzlugu onlenir)
        print(f"[server] RIFE 4.26 yuklendi (in-process, autocast={'fp16' if half else 'off'})")
    except Exception as e:
        print(f"[server] RIFE yuklenemedi — subprocess fallback: {e}")


def _i2v_size(image: "Image.Image", resolution: str, mod: int = 16):
    """I2V için görüntü boyutunu hesaplar: en-boy oranını korur, mod katı ve çözünürlüğe uygun."""
    w, h = image.size
    max_px = 720 * 1280 if resolution == "720p" else 480 * 832
    scale = (max_px / (w * h)) ** 0.5
    nw = max(mod, round(w * scale / mod) * mod)
    nh = max(mod, round(h * scale / mod) * mod)
    return nw, nh


def _load_i2v_model():
    """USE_I2V=1 ile başlatılınca çağrılır. WanImageToVideoPipeline yükler."""
    global PIPE, PIPE_IS_I2V, USING_LORA, ACTIVE_MODEL
    from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanImageToVideoPipeline
    from transformers import CLIPImageProcessor, CLIPVisionModel

    model_id = MODEL_I2V_ID
    major = torch.cuda.get_device_capability(0)[0] if torch.cuda.is_available() else 0
    dtype = torch.bfloat16 if major >= 8 else torch.float16
    vram  = torch.cuda.get_device_properties(0).total_memory / 1024**3
    print(f"[server] I2V modu — GPU: {torch.cuda.get_device_name(0)}  VRAM: {vram:.0f} GB  dtype: {dtype}")
    print(f"[server] {model_id} yükleniyor (I2V) ...")

    _lfo = {"local_files_only": True} if _hf_model_cached(model_id) else {}
    t0 = time.time()
    vae  = AutoencoderKLWan.from_pretrained(model_id, subfolder="vae", torch_dtype=torch.float32, **_lfo)
    pipe = WanImageToVideoPipeline.from_pretrained(model_id, vae=vae, torch_dtype=dtype, **_lfo)
    pipe.to("cuda")
    try:
        pipe.vae.enable_tiling()
    except Exception:
        pass
    pipe.scheduler = UniPCMultistepScheduler.from_config(pipe.scheduler.config, flow_shift=3.0)

    PIPE         = pipe
    PIPE_IS_I2V  = True
    ACTIVE_MODEL = model_id
    print(f"[server] I2V pipeline hazır ({time.time()-t0:.0f} s)  model={model_id}")
    _load_rife()


def load_model():
    global PIPE, PIPE_IS_I2V, USING_LORA, ACTIVE_MODEL
    os.environ["HF_HOME"] = HF_HOME

    use_i2v = os.environ.get("USE_I2V", "").strip() not in ("", "0", "false", "False")

    if use_i2v:
        _load_i2v_model()
        return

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
    _load_rife()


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
        "lipsync_warning":  None,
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
.progress-bar{margin-top:12px;height:8px;background:#333;border-radius:4px;overflow:hidden;display:none}
.progress-fill{height:100%;background:#7c6af7;border-radius:4px;width:0%;transition:width .5s ease}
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
    <label for="topic">Konuşma konusu / teması (kısa bir cümle — sistem bunu seslendirme metnine genişletir)</label>
    <textarea id="topic" style="min-height:60px" placeholder="Örn: kekonun 1 gününü anlatan   |   Boş bırakırsan video sessiz olur."></textarea>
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

  <button id="btn" onclick="generate()">Üret</button>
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
  const topicEl=document.getElementById('topic');
  const topicVal=topicEl.value.trim();
  if(topicVal.length>400){alert('Konu metni 400 karakteri aşamaz');return;}
  const duration=parseInt(document.getElementById('duration').value);
  const resolution=document.getElementById('res').value;
  const enhance=document.getElementById('enhance').checked;
  const topic=topicVal||null;
  const voice=document.getElementById('voice').value;
  const emotion=document.getElementById('emotion').value;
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
  status.textContent='İş kuyruğa alınıyor...';
  try{
    const body={prompt,resolution,duration,enhance,seed:Math.floor(Math.random()*99999)};
    if(topic){body.topic=topic;body.voice=voice;body.emotion=emotion;}
    const resp=await fetch('/jobs/generate',{
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify(body)
    });
    if(!resp.ok){const e=await resp.json();throw new Error(e.detail||resp.statusText);}
    const data=await resp.json();
    _jobId=data.job_id;
    pbar.style.display='block';
    let msg='Üretim başladı...';
    if(topic) msg+=' (ses + dudak senkronu dahil)';
    status.textContent=msg;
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
      status.textContent=(data.stage||'...')+(data.elapsed?' — '+data.elapsed+'s geçti':'');
      if(data.status==='done'){
        clearInterval(_pollTimer);_pollTimer=null;
        pfill.style.width='100%';
        const lipsyncWarn=data.lipsync_warning||'';
        status.textContent='Hazır! ('+data.elapsed+' sn)'+(lipsyncWarn?' ⚠️ Dudak senkronu uygulanamadı (ses eklendi)':'');
        fetch('/video/'+data.result).then(r=>{
          if(!r.ok) throw new Error('Video indirilemedi');
          return r.blob();
        }).then(blob=>{
          if(_prevUrl) URL.revokeObjectURL(_prevUrl);
          _prevUrl=URL.createObjectURL(blob);
          document.getElementById('vid').src=_prevUrl;
          document.getElementById('elapsed').textContent='Üretim süresi: '+data.elapsed+' sn';
          if(data.enhanced_prompt){
            let ep=data.enhanced_prompt;
            try{ep=decodeURIComponent(ep);}catch(_){}
            enhancedEl.textContent='✨ Kullanılan prompt: '+ep;
            enhancedEl.style.display='block';
          }
          result.style.display='block';
          btn.disabled=false;
        }).catch(e=>{
          status.textContent='Video indirme hatası: '+e.message;
          btn.disabled=false;
        });
      }else if(data.status==='error'){
        clearInterval(_pollTimer);_pollTimer=null;
        status.textContent='Hata: '+data.error;
        btn.disabled=false;
      }
    }catch(e){
      clearInterval(_pollTimer);_pollTimer=null;
      status.textContent='Ağ hatası: '+e.message;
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
# In-process RIFE yardimci fonksiyonlari (PR #39: hiz optimizasyonu)
# ---------------------------------------------------------------------------

def _to_arr(frame):
    """PIL Image veya numpy array'i uint8 HWC numpy array'e donusturur."""
    import numpy as _np
    if hasattr(frame, 'save'):
        return _np.array(frame)
    arr = _np.array(frame)
    if arr.dtype != _np.uint8:
        arr = (arr.clip(0, 1) * 255).astype(_np.uint8)
    return arr


def _clip_to_60fps(frames_data, path_out: str, width: int, height: int, dst_fps: int = 60) -> bool:
    """
    In-process RIFE ile kareler -> 60fps MP4 (rawvideo pipe, PNG yok, tek ffmpeg gecisi).
    RIFE_NET None ise False doner (subprocess fallback'e gecer).
    """
    if RIFE_NET is None:
        return False
    al = 64
    ph = math.ceil(height / al) * al
    pw = math.ceil(width  / al) * al
    sl = [16.0, 8.0, 4.0, 2.0, 1.0]
    fr = [_to_arr(f) for f in frames_data]
    n  = len(fr)
    total_out = math.ceil((n - 1) * dst_fps / SRC_FPS) + 1
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{width}x{height}", "-r", str(dst_fps), "-i", "-",
         "-c:v", "libx264", "-preset", "fast", "-crf", "18",
         "-pix_fmt", "yuv420p", "-movflags", "+faststart", path_out],
        stdin=subprocess.PIPE, stderr=subprocess.DEVNULL,
    )

    def to_t(arr):
        x = torch.from_numpy(arr).cuda().permute(2, 0, 1).unsqueeze(0).float() / 255.
        return F.pad(x, (0, pw - width, 0, ph - height))

    try:
        with torch.no_grad():
            j = 0
            for i in range(n - 1):
                exact_ts  = []
                interp_ts = []
                while j < total_out:
                    p = j * SRC_FPS / dst_fps
                    if p >= i + 1:
                        break
                    t = p - i
                    if t < 1e-6:
                        exact_ts.append(j)
                    else:
                        interp_ts.append(t)
                    j += 1
                for _ in exact_ts:
                    ff.stdin.write(fr[i].tobytes())
                if interp_ts:
                    I0 = to_t(fr[i])
                    I1 = to_t(fr[i + 1])
                    batch = torch.cat([I0, I1], 1).expand(len(interp_ts), -1, -1, -1)
                    tt    = torch.tensor(interp_ts, device="cuda").view(-1, 1, 1, 1)
                    with torch.autocast("cuda", dtype=torch.float16, enabled=RIFE_HALF):
                        out = RIFE_NET(batch, tt, sl)[2][-1]
                    frames_out = (
                        out[:, :, :height, :width].clamp(0, 1) * 255
                    ).round().byte().permute(0, 2, 3, 1).cpu().numpy()
                    for fm in frames_out:
                        ff.stdin.write(fm.tobytes())
            while j < total_out:
                ff.stdin.write(fr[-1].tobytes())
                j += 1
    except (BrokenPipeError, OSError):
        pass
    except Exception:
        try:
            ff.stdin.close()
        except Exception:
            pass
        try:
            ff.kill()
            ff.wait()
        except Exception:
            pass
        if os.path.exists(path_out):
            os.remove(path_out)
        return False
    finally:
        try:
            ff.stdin.close()
        except (BrokenPipeError, OSError):
            pass
    return ff.wait() == 0


def _frames_to_mp4_pipe(frames_data, path_out: str, width: int, height: int):
    """Kareler -> 16fps MP4 (rawvideo pipe, PNG dosyasi yok). Subprocess RIFE fallback icin."""
    cmd = [
        "ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{width}x{height}", "-r", str(SRC_FPS), "-i", "-",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", path_out,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        for fr in frames_data:
            proc.stdin.write(_to_arr(fr).tobytes())
    finally:
        proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg pipe encode basarisiz: {path_out}")


# ---------------------------------------------------------------------------
# Senkron (thread'de calisan) agir is fonksiyonlari
# ---------------------------------------------------------------------------

def _generate_clips_worker(
    final_prompt: str, negative: str,
    width: int, height: int, clip_frames: int, n_clips: int,
    steps: int, guidance: float, seed: int, ts: str, uid: str,
    job=None,  # async is ilerleme bildirimi icin; sync /generate None gecer
    lora_path: str = None,
    lora_scale: float = 1.0,
    reference_image_b64: str = None,  # USE_I2V=1 ile karakter tutarlılığı için karakter görseli
):
    """GPU uretim dongusu + RIFE. Event loop'u bloke etmemek icin thread'de calisir."""
    clip_60_paths: list = []
    intermediates: list = []

    # İstek bazlı özel LoRA yükle (GPU kilidi içinde çalışır, thread-safe)
    _custom_lora_loaded = False
    if lora_path and os.path.isfile(lora_path):
        try:
            PIPE.load_lora_weights(
                os.path.dirname(lora_path),
                weight_name=os.path.basename(lora_path),
                adapter_name="req_custom",
            )
            PIPE.set_adapters(["req_custom"], adapter_weights=[lora_scale])
            _custom_lora_loaded = True
            print(f"[generate] Özel LoRA yüklendi: {lora_path}  scale={lora_scale}")
        except Exception as _le:
            print(f"[generate] Özel LoRA yüklenemedi, standart devam: {_le}")

    # Karakter tutarlılığı: I2V modu için referans görsel hazırla
    _ref_image = None
    if reference_image_b64 and PIPE_IS_I2V:
        import base64, io
        raw = base64.b64decode(reference_image_b64)
        _ref_image = Image.open(io.BytesIO(raw)).convert("RGB")
        rw, rh = _i2v_size(_ref_image, "480p")
        _ref_image = _ref_image.resize((rw, rh))
        width, height = rw, rh
        print(f"[generate] I2V karakter görseli: {rw}×{rh}")

    try:
        for clip_idx in range(n_clips):
            if job is not None:
                job["stage"]    = f"klip {clip_idx+1}/{n_clips} uretiliyor"
                job["progress"] = 10 + int(60 * clip_idx / n_clips)
            gen = torch.Generator("cpu").manual_seed(seed + clip_idx)
            pipe_kwargs = dict(
                prompt=final_prompt,
                negative_prompt=negative,
                height=height, width=width,
                num_frames=clip_frames,
                num_inference_steps=steps,
                guidance_scale=guidance,
                generator=gen,
            )
            if _ref_image is not None:
                pipe_kwargs["image"] = _ref_image
            result = PIPE(**pipe_kwargs)
            frames_data = result.frames[0]
            del result
            gc.collect()
            torch.cuda.empty_cache()

            pfx     = os.path.join(OUTPUT_DIR, f"wan_{ts}_{uid}_c{clip_idx}")
            path_60 = pfx + "_60fps.mp4"
            t_clip  = time.time()

            if _clip_to_60fps(frames_data, path_60, width, height):
                # In-process RIFE: hizli yol (PNG yok, tek ffmpeg gecisi)
                clip_60_paths.append(path_60)
            else:
                # Fallback: rawvideo pipe encode + subprocess RIFE
                path_raw = pfx + "_raw16.mp4"
                path_32  = pfx + "_32fps.mp4"
                intermediates.extend([path_raw, path_32])
                _frames_to_mp4_pipe(frames_data, path_raw, width, height)
                if _rife_to_60(path_raw, path_32, path_60):
                    clip_60_paths.append(path_60)
                else:
                    shutil.move(path_raw, path_60)
                    clip_60_paths.append(path_60)

            print(f"[generate] Clip {clip_idx+1}/{n_clips} hazir ({time.time()-t_clip:.1f}s)")

    finally:
        # İstek bazlı LoRA kaldır; fused base LoRA'ya dokunulmaz
        if _custom_lora_loaded:
            try:
                PIPE.unload_lora_weights()
                print("[generate] Özel LoRA kaldırıldı")
            except Exception as _ule:
                print(f"[generate] Özel LoRA kaldırılamadı: {_ule}")

    return clip_60_paths, intermediates


def _concat_and_postprocess_worker(
    clip_60_paths: list, intermediates: list,
    path: str, duration: float, ts: str, uid: str, resolution: str,
):
    """Concat (GPU kullanmaz). Thread'de çalışır. 1080p büyütme ayrı: _hd60_worker (GPU kilidi içinde)."""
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
    """SeedVR2 veya ESRGAN upscale. Thread'de çalışır."""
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


def _tts_worker(
    text: str, out_path: str, lang: str, exaggeration: float, cfg: float,
    tts_script: str, tts_py: str = None, ref_path: str = None,
):
    """TTS subprocess. Thread'de çalışır. tts_py: Chatterbox venv python yolu."""
    exe = tts_py if (tts_py and os.path.exists(tts_py)) else (TTS_PYTHON if os.path.exists(TTS_PYTHON) else sys.executable)
    cmd = [
        exe, tts_script,
        "--text", text, "--out", out_path,
        "--lang", lang,
        "--exaggeration", str(exaggeration),
        "--cfg", str(cfg),
        "--motor", "chatterbox",
    ]
    if ref_path and os.path.exists(ref_path):
        cmd += ["--ref", ref_path]
    return subprocess.run(cmd, capture_output=True, text=True)


def _audio_embed_worker(video_path: str, audio_path: str, out_path: str):
    """ffmpeg ile ses gömer — video süresi korunur, kısa ses apad ile uzatılır. GPU gerektirmez."""
    video_dur = _video_duration(video_path)
    cmd = ["ffmpeg", "-y", "-i", video_path, "-i", audio_path,
           "-c:v", "copy", "-c:a", "aac",
           "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,apad",
           "-movflags", "+faststart"]
    if video_dur > 0:
        cmd += ["-t", str(video_dur)]
    cmd.append(out_path)
    return subprocess.run(cmd, capture_output=True)


def _lipsync_worker(video_path: str, audio_path: str, out_path: str, lipsync_script: str):
    """Lipsync subprocess. Thread'de çalışır."""
    return subprocess.run(
        ["bash", lipsync_script, video_path, audio_path, out_path],
        capture_output=True, text=True,
    )


def _wan_cpu_offload_worker():
    """Wan pipeline'i CPU'ya tasir; hd60/upscale icin VRAM bosaltir (~39 GiB)."""
    t0 = time.time()
    PIPE.to("cpu")
    torch.cuda.empty_cache()
    print(f"[vram] Wan pipeline CPU'ya offload edildi ({time.time()-t0:.1f}s)")


def _wan_gpu_reload_worker():
    """Wan pipeline'i GPU'ya yeniden yukler."""
    t0 = time.time()
    PIPE.to("cuda")
    print(f"[vram] Wan pipeline GPU'ya yeniden yuklendi ({time.time()-t0:.1f}s)")


def _wan_lipsync_offload_worker():
    """Lipsync icin tam VRAM bosaltir: del+gc. .to('cpu') yeterli degil — LatentSync 28 GiB gerektirir."""
    global PIPE
    t0 = time.time()
    if PIPE is not None:
        del PIPE
        PIPE = None
    gc.collect()
    torch.cuda.empty_cache()
    print(f"[vram] Lipsync: Wan PIPE silindi, VRAM bosaltildi ({time.time()-t0:.1f}s)")


def _wan_lipsync_reload_worker():
    """Lipsync sonrasi Wan'i diskten yeniden yukler. Hata olursa loglanir; sonraki istek yeniden dener."""
    global _PIPE_RELOAD_FAILED
    t0 = time.time()
    try:
        load_model()
        _PIPE_RELOAD_FAILED = False
        print(f"[vram] Lipsync: Wan yeniden yuklendi ({time.time()-t0:.1f}s)")
    except Exception as exc:
        _PIPE_RELOAD_FAILED = True
        print(f"[vram] HATA: Lipsync reload basarisiz: {exc}; sonraki istek yeniden deneyecek")


async def _in_thread(func, *args):
    """Senkron fonksiyonu thread pool'da çalıştırır; event loop serbest kalır."""
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(None, func, *args)


# ---------------------------------------------------------------------------
# Ortak yardimci fonksiyonlar
# ---------------------------------------------------------------------------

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


def _video_duration(path: str) -> float:
    """Video/container dosyasının toplam süresini saniye olarak döndürür."""
    r = subprocess.run(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", path],
        capture_output=True, text=True
    )
    try:
        data = _json.loads(r.stdout)
        return float(data.get("format", {}).get("duration", 0))
    except Exception:
        pass
    return 0.0


# ---------------------------------------------------------------------------
# Ortak TTS + Lipsync pipeline yardimcisi (hem /generate hem /jobs/generate kullanir)
# ---------------------------------------------------------------------------

async def _run_tts_lipsync_pipeline(
    req_speech: str, req_voice: str, req_lang: str, req_emotion: str,
    req_duration: float, path: str, ts: str, uid: str,
    job=None,
    pre_audio_path: str = None,
):
    """
    TTS uretir (veya onceden uretilmis dosyayi kullanir), lipsync uygular, ses gomme fallback yapar.
    (path) uzerinde calisir; yeni dosya yolunu ve lipsync_warning'i doner.
    job: ilerleme bildirimi icin (None = /generate endpoint'i).
    pre_audio_path: TTS on-cagrisinda uretilen ses dosyasi; verilirse TTS yeniden calistirilmaz.
    """
    tts_script = os.path.join(RUNPOD_DIR, "tts.py")
    tts_py     = TTS_PYTHON if os.path.exists(TTS_PYTHON) else sys.executable
    emo_key    = req_emotion.lower().strip()
    emo        = EMOTION_PARAMS.get(emo_key, EMOTION_PARAMS["nötr"])

    if pre_audio_path and os.path.exists(pre_audio_path):
        audio_path = pre_audio_path
        print(f"[pipeline] Onceden uretilen TTS kullaniliyor: {audio_path}")
    else:
        audio_path = os.path.join(OUTPUT_DIR, f"tts_gen_{ts}_{uid}.wav")

        voice_key = req_voice.lower().strip()
        ref_path  = VOICE_REFS.get(voice_key)
        if ref_path and os.path.exists(ref_path):
            print(f"[pipeline] TTS referans ses: {ref_path}")
        else:
            ref_path = None
            print(f"[pipeline] TTS referans ses bulunamadi ({voice_key}), varsayilan kullaniliyor")

        print(f"[pipeline] TTS: '{req_speech[:60]}'  voice={req_voice}  emotion={req_emotion}  "
              f"exag={emo['exaggeration']}  cfg={emo['cfg']}")
        if job:
            job["stage"] = "ses uretiliyor (TTS)"
            job["progress"] = 72

        async with _GPU_LOCK:
            tts_result = await _in_thread(
                _tts_worker,
                req_speech, audio_path, req_lang,
                emo["exaggeration"], emo["cfg"],
                tts_script, tts_py, ref_path,
            )
        if tts_result.returncode != 0:
            try:
                os.remove(audio_path)
            except FileNotFoundError:
                pass
            raise RuntimeError(f"TTS hatasi: {tts_result.stderr[-300:]}")

    audio_secs = _audio_duration(audio_path)
    print(f"[pipeline] Ses suresi: {audio_secs:.2f} sn")

    lipsync_warning = None
    out_sesli = path.replace(".mp4", "_sesli.mp4")
    orig_path = path
    lipsync_script = os.path.join(RUNPOD_DIR, "lipsync.sh")
    print(f"[pipeline] LatentSync uygulanıyor (her zaman açık) ...")
    if job:
        job["stage"] = "dudak senkronu uygulanıyor"
        job["progress"] = 78

    # VRAM FIX: LatentSync ~28 GiB gerektirir; .to("cpu") yeterli degil — PIPE tamamen silinmeli.
    async with _GPU_LOCK:
        # Onceki reload hatasi varsa yeniden yukle
        if PIPE is None:
            await _in_thread(load_model)
            global _PIPE_RELOAD_FAILED
            _PIPE_RELOAD_FAILED = False
        pipe_was_loaded = PIPE is not None
        if pipe_was_loaded:
            await _in_thread(_wan_lipsync_offload_worker)
        try:
            r = await _in_thread(_lipsync_worker, path, audio_path, out_sesli, lipsync_script)
        finally:
            if pipe_was_loaded:
                await _in_thread(_wan_lipsync_reload_worker)

    if r.returncode == 0:
        out_sesli_aac = out_sesli.replace("_sesli.mp4", "_sesli_aac.mp4")
        r_aac = await _in_thread(_audio_embed_worker, out_sesli, audio_path, out_sesli_aac)
        if r_aac.returncode == 0:
            try:
                os.remove(out_sesli)
            except FileNotFoundError:
                pass
            out_sesli = out_sesli_aac
        else:
            print(f"[pipeline] Lipsync sonrası ses gömme hatası: {r_aac.stderr.decode(errors='replace')[-100:]}")
        path = out_sesli
        try:
            os.remove(orig_path)
        except FileNotFoundError:
            pass
    else:
        warn_raw = r.stderr[-200:].strip() if r.stderr else ""
        lipsync_warning = warn_raw or "Lipsync basarisiz, ses gomme kullanildi"
        print(f"[pipeline] Lipsync hatasi — AAC gömme fallback: {lipsync_warning}")
        r2 = await _in_thread(_audio_embed_worker, path, audio_path, out_sesli)
        if r2.returncode == 0:
            path = out_sesli
            try:
                os.remove(orig_path)
            except FileNotFoundError:
                pass
        else:
            stderr2 = r2.stderr.decode(errors="replace")[-200:]
            print(f"[pipeline] Ses gomme hatasi: {stderr2}")

    try:
        os.remove(audio_path)
    except FileNotFoundError:
        pass

    return path, lipsync_warning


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
            print("[qc] UYARI: kalite basarisiz — video yine de teslim ediliyor")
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
                job["enhanced_prompt"] = urllib.parse.quote(final_prompt[:500])
                print(f"[job:{jid[:8]}] prompt gelistirildi: {final_prompt[:80]}")
            except Exception as _ge:
                print(f"[job:{jid[:8]}] prompt gelistirme basarisiz: {_ge}")
        job["progress"] = 5

        # --- TTS: GPU kilidi ile video uretiminden once tamamlanir (sure tahmini) ---
        audio_secs = 0.0
        actual_dur = req.duration
        audio_path_pre = None   # leak koruması: finally'de temizlenir

        if req.speech:
            tts_script = os.path.join(RUNPOD_DIR, "tts.py")
            tts_py     = TTS_PYTHON if os.path.exists(TTS_PYTHON) else sys.executable
            emo_key    = req.emotion.lower().strip()
            emo        = EMOTION_PARAMS.get(emo_key, EMOTION_PARAMS["nötr"])
            ts         = time.strftime('%Y%m%d_%H%M%S')
            uid        = uuid.uuid4().hex[:8]
            audio_path_pre = os.path.join(OUTPUT_DIR, f"tts_pre_{ts}_{uid}.wav")

            voice_key = req.voice.lower().strip()
            ref_path  = VOICE_REFS.get(voice_key)
            if not (ref_path and os.path.exists(ref_path)):
                ref_path = None

            job["stage"]    = "ses uretiliyor (TTS)"
            job["progress"] = 6

            async with _GPU_LOCK:
                tts_pre = await _in_thread(
                    _tts_worker,
                    req.speech, audio_path_pre, req.lang,
                    emo["exaggeration"], emo["cfg"],
                    tts_script, tts_py, ref_path,
                )
            if tts_pre.returncode != 0:
                try:
                    os.remove(audio_path_pre)
                except FileNotFoundError:
                    pass
                raise RuntimeError(f"TTS hatasi: {tts_pre.stderr[-300:]}")

            audio_secs = _audio_duration(audio_path_pre)
            if audio_secs > 0:
                spc = MAX_FRAMES / SRC_FPS
                actual_dur = min(max(req.duration, math.ceil(audio_secs / spc) * spc), 30.0)
            # audio_path_pre pipeline'a aktarilir; TTS ikinci kez calistirilmaz

        secs_per_clip = MAX_FRAMES / SRC_FPS
        if actual_dur > 0:
            n_clips     = math.ceil(actual_dur / secs_per_clip)
            clip_frames = MAX_FRAMES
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
                req.lora_path, req.lora_scale,
                req.reference_image_b64,
            )

        job["stage"]    = "klip birlestiriliyor"
        job["progress"] = 72
        path = await _in_thread(
            _concat_and_postprocess_worker,
            clip_60_paths, intermediates, path, actual_dur, ts, uid, req.resolution,
        )
        if req.resolution == "1080p":
            job["stage"]    = "1080p buyutuluyor"
            job["progress"] = 76
            async with _GPU_LOCK:
                if PIPE is not None:
                    await _in_thread(_wan_cpu_offload_worker)
                try:
                    path = await _in_thread(_hd60_worker, path)
                finally:
                    if PIPE is not None:
                        await _in_thread(_wan_gpu_reload_worker)

        # --- Lipsync + ses gömme ---
        lipsync_warning = None
        if req.speech:
            path, lipsync_warning = await _run_tts_lipsync_pipeline(
                req.speech, req.voice, req.lang, req.emotion,
                actual_dur, path, ts, uid, job,
                pre_audio_path=audio_path_pre,
            )
            if lipsync_warning:
                job["lipsync_warning"] = " ".join(lipsync_warning.split()).encode("ascii", errors="replace").decode()[:200]

        # --- QC kapısı: lipsync/ses gömme sonrası final yolda çalışır ---
        qc_result = await _apply_qc(path, actual_dur, req.resolution)
        if qc_result:
            job["qc"] = qc_result

        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            raise RuntimeError("Video uretimi basarisiz: cikti dosyasi bos veya yok")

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
        if audio_path_pre:
            try:
                os.remove(audio_path_pre)
            except FileNotFoundError:
                pass


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/estimate")
async def estimate(duration: float = 5.0, resolution: str = "small"):
    secs_per_clip = MAX_FRAMES / SRC_FPS
    n_clips = math.ceil(max(duration, 0.1) / secs_per_clip)
    is_1b3  = ACTIVE_MODEL and "1.3B" in ACTIVE_MODEL

    clip_gen_s  = 25 if is_1b3 else 150
    clip_rife_s = 4 if RIFE_NET is not None else 8  # in-process daha hizli
    total_s     = n_clips * (clip_gen_s + clip_rife_s)

    return {
        "duration_s":  duration,
        "n_clips":     n_clips,
        "model":       ACTIVE_MODEL or "unknown",
        "rife_mode":   "in-process" if RIFE_NET is not None else "subprocess",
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
    # Ses parametreleri (topic veya speech verilirse lipsync her zaman uygulanır)
    topic:   Optional[str] = None    # kısa konu/tema → sistem genişletir (tercih edilen)
    speech:  Optional[str] = None    # hazır seslendirme metni (geriye dönük uyumluluk)
    voice:   str           = "nötr"  # erkek | kadin | notr
    lang:    str           = "tr"
    emotion: str           = "nötr"  # notr | duygulu | sinirli | sakin | rahat
    # LoRA parametreleri (isteğe bağlı; sadece Wan modelleri destekler)
    lora_path:  Optional[str] = None   # /workspace/loras/... gibi tam dosya yolu
    lora_scale: float         = 1.0    # LoRA ağırlık katsayısı (0.0-1.0)
    # Karakter tutarlılığı: sunucu USE_I2V=1 ile başlatıldıysa geçerli
    # Base64 kodlanmış PNG/JPEG karakter görseli; her klibin ilk karesi bu görsel olur
    reference_image_b64: Optional[str] = None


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
    if req.topic and len(req.topic.strip()) > 400:
        raise HTTPException(400, "topic en fazla 400 karakter olabilir")
    if req.speech and len(req.speech.strip()) > 400:
        raise HTTPException(400, "speech en fazla 400 karakter olabilir")
    # topic verilmişse speech'e genişlet (validate anında değil, job başlarken yapılır)
    if req.topic and req.topic.strip() and not req.speech:
        req.speech = _genislet_konu(req.topic.strip())
    if req.lora_path is not None:
        lp = req.lora_path.strip()
        if not lp:
            raise HTTPException(400, "lora_path bos olamaz; LoRA istemiyorsanız alanı göndermeyiniz")
        # Güvenlik: yalnızca basename kabul et (.safetensors), /workspace/loras dışına çıkılmasın
        basename = os.path.basename(lp)
        if basename != lp:
            raise HTTPException(400, "lora_path yalnızca dosya adı olmalı (dizin yolu kabul edilmez)")
        if not basename.endswith(".safetensors"):
            raise HTTPException(400, "lora_path yalnızca .safetensors uzantılı olmalı")
        full_path = os.path.realpath(os.path.join(LORA_DIR, basename))
        if not full_path.startswith(os.path.realpath(LORA_DIR) + os.sep):
            raise HTTPException(400, "Geçersiz lora_path")
        if not os.path.isfile(full_path):
            raise HTTPException(400, "Belirtilen LoRA dosyası bulunamadı")
        req.lora_path = full_path  # normalize edilmiş tam yolu kullan
        if req.lora_scale < 0.0 or req.lora_scale > 2.0:
            raise HTTPException(400, "lora_scale 0.0-2.0 arasında olmalı")
    if req.reference_image_b64 is not None:
        if not PIPE_IS_I2V:
            raise HTTPException(
                422,
                "reference_image_b64 yalnızca sunucu USE_I2V=1 ile başlatıldığında desteklenir. "
                "Şu an T2V modu aktif."
            )
        import base64
        try:
            base64.b64decode(req.reference_image_b64, validate=True)
        except Exception:
            raise HTTPException(400, "reference_image_b64 geçerli bir base64 verisi değil")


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

    if _pending_gpu_requests >= _QUEUE_MAX:
        raise HTTPException(503, "Kuyruk dolu, kisa sure sonra tekrar deneyin")
    _pending_gpu_requests += 1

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
        "lipsync_warning":  job.get("lipsync_warning"),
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
        raise HTTPException(503, "Kuyruk dolu, kısa süre sonra tekrar deneyin")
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

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        uid = uuid.uuid4().hex[:8]
        ts  = time.strftime('%Y%m%d_%H%M%S')
        t0  = time.time()

        # --- TTS: GPU kilidi ile video uretiminden once tamamlanir (sure tahmini) ---
        actual_dur = req.duration
        audio_path_pre = None   # leak koruması: finally'de temizlenir

        if req.speech:
            tts_script = os.path.join(RUNPOD_DIR, "tts.py")
            tts_py     = TTS_PYTHON if os.path.exists(TTS_PYTHON) else sys.executable
            emo_key    = req.emotion.lower().strip()
            emo        = EMOTION_PARAMS.get(emo_key, EMOTION_PARAMS["nötr"])
            audio_path_pre = os.path.join(OUTPUT_DIR, f"tts_pre_{ts}_{uid}.wav")

            voice_key = req.voice.lower().strip()
            ref_path  = VOICE_REFS.get(voice_key)
            if not (ref_path and os.path.exists(ref_path)):
                ref_path = None

            async with _GPU_LOCK:
                tts_pre = await _in_thread(
                    _tts_worker,
                    req.speech, audio_path_pre, req.lang,
                    emo["exaggeration"], emo["cfg"],
                    tts_script, tts_py, ref_path,
                )
            if tts_pre.returncode != 0:
                try:
                    os.remove(audio_path_pre)
                except FileNotFoundError:
                    pass
                raise HTTPException(500, f"TTS hatasi: {tts_pre.stderr[-300:]}")

            audio_secs = _audio_duration(audio_path_pre)
            print(f"[generate] Ses suresi: {audio_secs:.2f} sn")
            if audio_secs > 0:
                spc = MAX_FRAMES / SRC_FPS
                actual_dur = min(max(req.duration, math.ceil(audio_secs / spc) * spc), 30.0)
            # audio_path_pre pipeline'a aktarilir; TTS ikinci kez calistirilmaz

        secs_per_clip = MAX_FRAMES / SRC_FPS
        if actual_dur > 0:
            n_clips     = math.ceil(actual_dur / secs_per_clip)
            clip_frames = MAX_FRAMES
        else:
            n_clips     = 1
            clip_frames = ((req.frames - 1) // 4) * 4 + 1

        path = os.path.join(OUTPUT_DIR, f"wan_{ts}_{uid}.mp4")

        rife_mode = "in-process" if RIFE_NET is not None else "subprocess"
        print(f"[generate] {width}x{height}  steps={steps}  frames={clip_frames}  "
              f"n_clips={n_clips}  duration={actual_dur}s  resolution={req.resolution}  rife={rife_mode}")
        print(f"[generate] prompt: {final_prompt[:80]}")

        async with _GPU_LOCK:
            clip_60_paths, intermediates = await _in_thread(
                _generate_clips_worker,
                final_prompt, negative, width, height, clip_frames, n_clips,
                steps, guidance, req.seed, ts, uid, None,
                req.lora_path, req.lora_scale,
                req.reference_image_b64,
            )

        try:
            path = await _in_thread(
                _concat_and_postprocess_worker,
                clip_60_paths, intermediates, path, actual_dur, ts, uid, req.resolution,
            )
            if req.resolution == "1080p":
                async with _GPU_LOCK:
                    if PIPE is not None:
                        await _in_thread(_wan_cpu_offload_worker)
                    try:
                        path = await _in_thread(_hd60_worker, path)
                    finally:
                        if PIPE is not None:
                            await _in_thread(_wan_gpu_reload_worker)
        except RuntimeError as e:
            raise HTTPException(500, str(e))

        # --- Lipsync + ses gömme ---
        lipsync_warning = None
        if req.speech:
            try:
                path, lipsync_warning = await _run_tts_lipsync_pipeline(
                    req.speech, req.voice, req.lang, req.emotion,
                    actual_dur, path, ts, uid,
                    pre_audio_path=audio_path_pre,
                )
            except RuntimeError as e:
                raise HTTPException(500, str(e))

        # --- QC kapısı: lipsync/ses gömme sonrası final yolda çalışır ---
        qc_result = await _apply_qc(path, actual_dur, req.resolution)

        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            raise HTTPException(500, "Video üretimi başarısız: çıktı dosyası boş veya yok")

        elapsed = time.time() - t0
        print(f"[generate] Bitti: {path}  ({elapsed:.0f} s)")

        resp_headers = {"X-Elapsed": str(round(elapsed, 1))}
        if enhanced_prompt:
            # BUG-4 FIX: HTTP/1.1 header'ları Latin-1 gerektirir; Türkçe karakter (ğ,ş,ı…) 500'e yol açar
            resp_headers["X-Enhanced-Prompt"] = urllib.parse.quote(enhanced_prompt[:500])
        if lipsync_warning:
            # K1 FIX: stderr satır sonları h11'i crash eder; split/join tüm whitespace'i temizler
            resp_headers["X-Lipsync-Warning"] = " ".join(lipsync_warning.split()).encode("ascii", errors="replace").decode()[:200]
        if qc_result:
            resp_headers["X-QC"] = "pass" if qc_result.get("pass") else "fail"
            if not qc_result.get("pass") and qc_result.get("errors"):
                resp_headers["X-QC-Warning"] = "; ".join(qc_result["errors"])[:200]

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
        if audio_path_pre:
            try:
                os.remove(audio_path_pre)
            except FileNotFoundError:
                pass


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
        return ShortsResponse(path=path, elapsed=elapsed, duration=actual_duration, fps=60)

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
                if PIPE is not None:
                    await _in_thread(_wan_cpu_offload_worker)
                try:
                    upscaler = await _in_thread(_upscale_worker, input_path, output_path, seedvr2_ready)
                finally:
                    if PIPE is not None:
                        await _in_thread(_wan_gpu_reload_worker)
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
    tts_py     = TTS_PYTHON if os.path.exists(TTS_PYTHON) else sys.executable
    t0 = time.time()
    print(f"[tts] metin: {text_stripped[:60]}  lang={req.lang}")

    # Chatterbox subprocess device="cuda" ile GPU kullanir; kilit olmadan video uretimi ile VRAM OOM riski var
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
    video_content = await video.read()
    if len(video_content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"Video boyutu {MAX_UPLOAD_BYTES // 1024 // 1024} MB sinirini asiyor")
    audio_content = await audio.read()
    if len(audio_content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"Ses dosyasi boyutu {MAX_UPLOAD_BYTES // 1024 // 1024} MB sinirini asiyor")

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

    # VRAM FIX: LatentSync ~28 GiB gerektirir; .to("cpu") yeterli degil — PIPE tamamen silinmeli.
    async with _GPU_LOCK:
        # Onceki reload hatasi varsa yeniden yukle
        if PIPE is None:
            await _in_thread(load_model)
            global _PIPE_RELOAD_FAILED
            _PIPE_RELOAD_FAILED = False
        pipe_was_loaded = PIPE is not None
        if pipe_was_loaded:
            await _in_thread(_wan_lipsync_offload_worker)
        try:
            result = await _in_thread(_lipsync_worker, video_path, audio_path, out_path, lipsync_script)
        finally:
            if pipe_was_loaded:
                await _in_thread(_wan_lipsync_reload_worker)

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


LORA_DIR = "/workspace/loras"


@app.get("/loras")
async def list_loras():
    """Kullanılabilir LoRA dosyalarını listeler (/workspace/loras/)."""
    if not os.path.isdir(LORA_DIR):
        return {"loras": [], "dir": LORA_DIR, "note": "klasör bulunamadı"}
    files = []
    for fname in sorted(os.listdir(LORA_DIR)):
        if fname.endswith((".safetensors", ".pt", ".bin")):
            fpath = os.path.join(LORA_DIR, fname)
            files.append({
                "name": fname,
                "path": fpath,
                "size_mb": round(os.path.getsize(fpath) / 1024 / 1024, 1),
            })
    return {"loras": files, "dir": LORA_DIR}


@app.get("/health")
async def health():
    if _PIPE_RELOAD_FAILED:
        status = "reload_failed"
    elif PIPE is not None:
        status = "ready"
    else:
        status = "loading"
    return {
        "status":    status,
        "model":     ACTIVE_MODEL,
        "lora":      USING_LORA,
        "rife_mode": "in-process" if RIFE_NET is not None else "subprocess",
        "gpu":       torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none",
        "busy":        _GPU_LOCK.locked() if _GPU_LOCK else False,
        "queue":       _pending_gpu_requests,
        "queue_max":   _QUEUE_MAX,
        "jobs":        len(_jobs),
        "qc_enabled":  _QC_OK,
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860, log_level="info")
