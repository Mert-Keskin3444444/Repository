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
import gc
import math
import os
import shutil
import sys
import tempfile
import time
import urllib.parse
import uuid
from contextlib import asynccontextmanager
from typing import Optional

import torch
import uvicorn
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import BaseModel

import config
import state
import model_loader
import workers
import jobs as jobs_mod
from ui import _HTML

_VIDEO_DIR = "/workspace/video"
if _VIDEO_DIR not in sys.path:
    sys.path.insert(0, _VIDEO_DIR)
try:
    from prompt_gelistir import gelistir as _gelistir
    _GELISTIR_OK = True
except Exception as _e:
    print(f"[server] prompt_gelistir yuklenemedi: {_e}  (entegrasyon devre disi)")
    _GELISTIR_OK = False


@asynccontextmanager
async def lifespan(app: FastAPI):
    state._GPU_LOCK = asyncio.Lock()
    model_loader.load_model()
    _cleanup_task = asyncio.create_task(jobs_mod.cleanup_jobs_loop())
    state._background_tasks.add(_cleanup_task)
    _cleanup_task.add_done_callback(state._background_tasks.discard)
    yield
    gc.collect()
    torch.cuda.empty_cache()


app = FastAPI(title="Wan2.1 Video API", lifespan=lifespan)


@app.get("/", response_class=HTMLResponse)
async def index():
    return HTMLResponse(_HTML)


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

        negative = req.negative or config.WAN_NEGATIVE

        final_prompt    = prompt_stripped
        job["stage"]    = "prompt hazirlaniyor"
        job["progress"] = 2
        if req.enhance and _GELISTIR_OK:
            try:
                dikey = height > width
                sonuc = _gelistir(prompt_stripped, dikey=dikey, llm=False)
                final_prompt = sonuc["prompt"]
                job["enhanced_prompt"] = urllib.parse.quote(final_prompt[:200])
                print(f"[job:{jid[:8]}] prompt gelistirildi: {final_prompt[:80]}")
            except Exception as _ge:
                print(f"[job:{jid[:8]}] prompt gelistirme basarisiz: {_ge}")
        job["progress"] = 5

        if req.duration > 0:
            secs_per_clip = config.MAX_FRAMES / config.SRC_FPS
            n_clips       = math.ceil(req.duration / secs_per_clip)
            clip_frames   = config.MAX_FRAMES
        else:
            n_clips     = 1
            clip_frames = ((req.frames - 1) // 4) * 4 + 1

        os.makedirs(config.OUTPUT_DIR, exist_ok=True)
        uid  = uuid.uuid4().hex[:8]
        ts   = time.strftime('%Y%m%d_%H%M%S')
        path = os.path.join(config.OUTPUT_DIR, f"wan_{ts}_{uid}.mp4")

        print(f"[job:{jid[:8]}] {width}x{height} steps={req.steps} frames={clip_frames} n_clips={n_clips}")

        job["stage"]    = "video uretiliyor"
        job["progress"] = 10
        async with state._GPU_LOCK:
            clip_60_paths, intermediates = await workers._in_thread(
                workers.generate_clips_worker,
                final_prompt, negative, width, height, clip_frames, n_clips,
                req.steps, req.guidance, req.seed, ts, uid, job,
            )

        job["stage"]    = "klip birlestiriliyor"
        job["progress"] = 75
        # Concat GPU kullanmaz: kilit dışında, thread'de
        path = await workers._in_thread(
            workers.concat_and_postprocess_worker,
            clip_60_paths, intermediates, path, req.duration, ts, uid, req.resolution,
        )
        # 1080p: ESRGAN + RIFE GPU kullanır -> kilit İÇİNDE
        if req.resolution == "1080p":
            job["stage"]    = "1080p buyutuluyor"
            job["progress"] = 85
            async with state._GPU_LOCK:
                path = await workers._in_thread(workers.hd60_worker, path)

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
        state._pending_gpu_requests -= 1


# ---------------------------------------------------------------------------
# Pydantic modeller ve yardimci dogrulama
# ---------------------------------------------------------------------------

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
    if req.resolution not in config._VALID_RESOLUTIONS:
        raise HTTPException(400, f"Gecersiz cozunurluk '{req.resolution}'. Gecerli: {sorted(config._VALID_RESOLUTIONS)}")
    if req.duration < 0 or req.duration > 30:
        raise HTTPException(400, "duration 0-30 saniye arasinda olmali")
    if req.frames < 1 or req.frames > config.MAX_FRAMES:
        raise HTTPException(400, f"frames 1-{config.MAX_FRAMES} arasinda olmali")
    if req.steps < 1 or req.steps > 100:
        raise HTTPException(400, "steps 1-100 arasinda olmali")
    if req.guidance < 0 or req.guidance > 30:
        raise HTTPException(400, "guidance 0-30 arasinda olmali")


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/estimate")
async def estimate(duration: float = 5.0, resolution: str = "small"):
    secs_per_clip = config.MAX_FRAMES / config.SRC_FPS
    n_clips = math.ceil(max(duration, 0.1) / secs_per_clip)
    is_1b3  = state.ACTIVE_MODEL and "1.3B" in state.ACTIVE_MODEL

    clip_gen_s  = 25 if is_1b3 else 150
    clip_rife_s = 8
    total_s     = n_clips * (clip_gen_s + clip_rife_s)

    return {
        "duration_s":  duration,
        "n_clips":     n_clips,
        "model":       state.ACTIVE_MODEL or "unknown",
        "est_seconds": total_s,
        "est_minutes": round(total_s / 60, 1),
        "note":        "RTX 4090 icin tahmin; farkli GPU'da degisir",
    }


@app.post("/jobs/generate")
async def jobs_generate(req: GenerateRequest):
    """
    Aninda job_id doner (<1s); uretim arka planda devam eder.
    RunPod proxy 524 timeout sorununu cozer.
    GET /status/{job_id} ile ilerleme takip edilebilir.
    """
    _validate_generate_request(req)

    if state.PIPE is None:
        raise HTTPException(503, "Pipeline henuz hazir degil")

    # Kuyruk kontrolu ve artirimi atomik (asyncio tek is parcacikli; await yok aralarinda)
    if state._pending_gpu_requests >= config._QUEUE_MAX:
        raise HTTPException(503, "Kuyruk dolu, kisa sure sonra tekrar deneyin")
    state._pending_gpu_requests += 1  # endpoint arttirir; task finally'de azaltir

    jid, job = jobs_mod.new_job()
    task = asyncio.create_task(_run_generate_job(jid, job, req))
    state._background_tasks.add(task)
    task.add_done_callback(state._background_tasks.discard)

    return JSONResponse({"job_id": jid})


@app.get("/status/{job_id}")
async def job_status(job_id: str):
    """Is durumu, ilerleme yüzdesi ve (tamamlandiysa) sonuc dosya adini doner."""
    job = jobs_mod.get_job(job_id)
    if job is None:
        raise HTTPException(404, "Is bulunamadi veya suresi doldu")

    in_progress = job["status"] not in ("done", "error")
    elapsed = round(time.time() - job["created_at"], 1) if in_progress else job["elapsed"]

    return {
        "status":          job["status"],
        "stage":           job["stage"],
        "progress":        job["progress"],
        "result":          job["result"],
        "error":           job["error"],
        "elapsed":         elapsed,
        "enhanced_prompt": job["enhanced_prompt"],
    }


@app.post("/generate")
async def generate(req: GenerateRequest):
    """Senkron uretim endpoint'i (geriye donuk uyumluluk). Uzun isler icin /jobs/generate kullanin."""
    _validate_generate_request(req)
    prompt_stripped = req.prompt.strip()

    if state.PIPE is None:
        raise HTTPException(503, "Pipeline henuz hazir degil")

    if state._pending_gpu_requests >= config._QUEUE_MAX:
        raise HTTPException(503, "Kuyruk dolu, kisa sure sonra tekrar deneyin")
    state._pending_gpu_requests += 1

    try:
        if req.resolution == "720p":
            width, height = 1280, 720
        elif req.resolution in ("480p", "1080p"):
            width, height = 832, 480
        else:
            width, height = 480, 272

        negative = req.negative or config.WAN_NEGATIVE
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
            secs_per_clip = config.MAX_FRAMES / config.SRC_FPS
            n_clips       = math.ceil(req.duration / secs_per_clip)
            clip_frames   = config.MAX_FRAMES
        else:
            n_clips     = 1
            clip_frames = ((req.frames - 1) // 4) * 4 + 1

        t0 = time.time()
        os.makedirs(config.OUTPUT_DIR, exist_ok=True)
        uid  = uuid.uuid4().hex[:8]
        ts   = time.strftime('%Y%m%d_%H%M%S')
        path = os.path.join(config.OUTPUT_DIR, f"wan_{ts}_{uid}.mp4")

        print(f"[generate] {width}x{height}  steps={steps}  frames={clip_frames}  "
              f"n_clips={n_clips}  duration={req.duration}s  resolution={req.resolution}")
        print(f"[generate] prompt: {final_prompt[:80]}")

        async with state._GPU_LOCK:
            clip_60_paths, intermediates = await workers._in_thread(
                workers.generate_clips_worker,
                final_prompt, negative, width, height, clip_frames, n_clips,
                steps, guidance, req.seed, ts, uid,
            )

        # Concat GPU kullanmaz: kilit dışında, thread'de
        try:
            path = await workers._in_thread(
                workers.concat_and_postprocess_worker,
                clip_60_paths, intermediates, path, req.duration, ts, uid, req.resolution,
            )
            # 1080p: ESRGAN + RIFE GPU kullanır -> kilit İÇİNDE (aksi halde sıradaki üretimle VRAM çakışır)
            if req.resolution == "1080p":
                async with state._GPU_LOCK:
                    path = await workers._in_thread(workers.hd60_worker, path)
        except RuntimeError as e:
            raise HTTPException(500, str(e))

        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            raise HTTPException(500, "Video uretimi basarisiz: cikti dosyasi bos veya yok")

        elapsed = time.time() - t0
        print(f"[generate] Bitti: {path}  ({elapsed:.0f} s)")

        resp_headers = {"X-Elapsed": str(round(elapsed, 1))}
        if enhanced_prompt:
            # BUG-4 FIX: HTTP/1.1 header'ları Latin-1 gerektirir; Türkçe karakter (ğ,ş,ı…) 500'e yol açar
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
        state._pending_gpu_requests -= 1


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
    prompt_stripped = req.prompt.strip()
    if not prompt_stripped:
        raise HTTPException(400, "prompt bos olamaz")
    if len(prompt_stripped) > 2000:
        raise HTTPException(400, "prompt en fazla 2000 karakter olabilir")
    if req.steps < 0 or req.steps > 200:
        raise HTTPException(400, "steps 0-200 arasinda olmali (0 = otomatik)")
    if req.guidance < 0 or req.guidance > 30:
        raise HTTPException(400, "guidance 0-30 arasinda olmali (0 = otomatik)")

    if state.PIPE is None:
        raise HTTPException(503, "Pipeline henuz hazir degil")

    if state._pending_gpu_requests >= config._QUEUE_MAX:
        raise HTTPException(503, "Kuyruk dolu, kisa sure sonra tekrar deneyin")
    state._pending_gpu_requests += 1

    try:
        duration = min(max(req.duration, 1.0), 60.0)
        # BUG-13 FIX: 540 % 16 ≠ 0 → Wan2.1 ValueError; 480x848 test edilmiş, OOM yok
        width, height = 480, 848

        n_frames = max(int(duration * 16), 17)
        n_frames = ((n_frames - 1) // 4) * 4 + 1
        # BUG-1 FIX: Wan2.1 max 81 kare destekler; /shorts clip bölme yapmıyor,
        # limit aşılınca CUDA assertion/OOM oluşur
        n_frames = min(n_frames, config.MAX_FRAMES)

        # LightX2V 4 adım LoRA birleştirildiyse 50 adım / CFG 5 hem ~12x yavaş hem görüntüyü yakar
        steps    = req.steps    or (4 if state.USING_LORA else 50)
        guidance = req.guidance or (1.0 if state.USING_LORA else 5.0)
        negative = req.negative or config.WAN_NEGATIVE

        t0 = time.time()
        print(f"[shorts] {width}x{height} 60fps  steps={steps}  frames={n_frames}")
        print(f"[shorts] prompt: {prompt_stripped[:80]}")

        async with state._GPU_LOCK:
            frames = await workers._in_thread(
                workers.shorts_inference_worker,
                prompt_stripped, negative, width, height, n_frames, steps, guidance, req.seed,
            )

        os.makedirs(config.OUTPUT_DIR, exist_ok=True)
        uid  = uuid.uuid4().hex[:8]
        path = os.path.join(config.OUTPUT_DIR, f"shorts_{time.strftime('%Y%m%d_%H%M%S')}_{uid}.mp4")

        try:
            await workers._in_thread(workers.shorts_encode_worker, frames, path)
        except RuntimeError as e:
            raise HTTPException(500, str(e))

        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            raise HTTPException(500, "Shorts uretimi basarisiz: cikti dosyasi bos veya yok")

        elapsed = time.time() - t0
        actual_duration = (len(frames) - 1) / 16
        print(f"[shorts] Bitti: {path}  ({elapsed:.0f} s)")
        return ShortsResponse(path=path, elapsed=elapsed, duration=actual_duration, fps=60)

    finally:
        state._pending_gpu_requests -= 1


@app.get("/video/{filename}")
async def get_video(filename: str):
    safe_name = os.path.basename(filename)
    if not safe_name or safe_name != filename:
        raise HTTPException(400, "Gecersiz dosya adi")
    path = os.path.join(config.OUTPUT_DIR, safe_name)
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
    if len(content) > config.MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"Dosya boyutu {config.MAX_UPLOAD_BYTES // 1024 // 1024} MB sinirini asiyor")

    uid    = uuid.uuid4().hex[:8]
    tmpdir = tempfile.mkdtemp()
    input_path  = os.path.join(tmpdir, f"input_{uid}.mp4")
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    output_path = os.path.join(config.OUTPUT_DIR, f"upscaled_{time.strftime('%Y%m%d_%H%M%S')}_{uid}.mp4")

    try:
        with open(input_path, "wb") as f:
            f.write(content)

        t0 = time.time()
        seedvr2_ready = os.path.exists(config.SEEDVR2_CLI) and os.path.isdir(config.SEEDVR2_MODEL_DIR)

        try:
            async with state._GPU_LOCK:
                upscaler_name = await workers._in_thread(
                    workers.upscale_worker, input_path, output_path, seedvr2_ready
                )
        except RuntimeError as e:
            raise HTTPException(500, str(e))

        elapsed = time.time() - t0
        print(f"[upscale] Bitti ({upscaler_name}): {output_path}  ({elapsed:.0f} s)")
        return UpscaleResponse(path=output_path, upscaler=upscaler_name, elapsed=elapsed)

    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


@app.get("/audio/{filename}")
async def get_audio(filename: str):
    safe_name = os.path.basename(filename)
    if not safe_name or safe_name != filename:
        raise HTTPException(400, "Gecersiz dosya adi")
    path = os.path.join(config.OUTPUT_DIR, safe_name)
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

    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    uid        = uuid.uuid4().hex[:8]
    out_path   = os.path.join(config.OUTPUT_DIR, f"tts_{time.strftime('%Y%m%d_%H%M%S')}_{uid}.wav")
    tts_script = os.path.join(config.RUNPOD_DIR, "tts.py")
    t0 = time.time()
    print(f"[tts] metin: {text_stripped[:60]}  lang={req.lang}")

    async with state._GPU_LOCK:
        result = await workers._in_thread(
            workers.tts_worker, text_stripped, out_path, req.lang,
            req.exaggeration, req.cfg, tts_script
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
    if len(video_content) > config.MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"Video boyutu {config.MAX_UPLOAD_BYTES // 1024 // 1024} MB sinirini asiyor")
    audio_content = await audio.read()
    if len(audio_content) > config.MAX_UPLOAD_BYTES:
        raise HTTPException(413, f"Ses dosyasi boyutu {config.MAX_UPLOAD_BYTES // 1024 // 1024} MB sinirini asiyor")

    # Kurulum kontrolleri yuklenilen dosyalar diske YAZILMADAN once
    lipsync_script = os.path.join(config.RUNPOD_DIR, "lipsync.sh")
    if not os.path.exists(lipsync_script):
        raise HTTPException(503, "lipsync.sh bulunamiyor -- LatentSync kurulmadi")
    _LS_CKPT_DIR = "/workspace/apps/LatentSync/checkpoints"
    _ckpt1 = os.path.join(_LS_CKPT_DIR, "latentsync_unet.pt")
    _ckpt2 = os.path.join(_LS_CKPT_DIR, "whisper", "tiny.pt")
    if not os.path.exists(_ckpt1) or not os.path.exists(_ckpt2):
        raise HTTPException(503, "LatentSync checkpoint eksik -- bash /workspace/video/latentsync_kurulum.sh calistir")

    # Kurulum kontrolleri yüklenen dosyalar diske YAZILMADAN önce: aksi halde 503'te girdiler sızıyordu
    lipsync_script = os.path.join(config.RUNPOD_DIR, "lipsync.sh")
    # BUG-12 FIX: script yoksa 500 yerine anlamlı 503 döndür
    if not os.path.exists(lipsync_script):
        raise HTTPException(503, "lipsync.sh bulunamiyor — LatentSync kurulmadi")
    # BUG-14 FIX: checkpoint eksikse 503; yol PR #49 latentsync_kurulum.sh ile eşleşiyor
    _LS_CKPT_DIR = "/workspace/apps/LatentSync/checkpoints"
    _ckpt1 = os.path.join(_LS_CKPT_DIR, "latentsync_unet.pt")
    _ckpt2 = os.path.join(_LS_CKPT_DIR, "whisper", "tiny.pt")
    if not os.path.exists(_ckpt1) or not os.path.exists(_ckpt2):
        raise HTTPException(503, "LatentSync checkpoint eksik — bash /workspace/video/latentsync_kurulum.sh calistir")

    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    uid = uuid.uuid4().hex[:8]
    ts  = time.strftime('%Y%m%d_%H%M%S')

    video_path = os.path.join(config.OUTPUT_DIR, f"ls_in_v_{ts}_{uid}.mp4")
    audio_path = os.path.join(config.OUTPUT_DIR, f"ls_in_a_{ts}_{uid}.wav")
    out_path   = os.path.join(config.OUTPUT_DIR, f"lipsync_{ts}_{uid}.mp4")

    with open(video_path, "wb") as f:
        f.write(video_content)
    with open(audio_path, "wb") as f:
        f.write(audio_content)

    t0 = time.time()
    print(f"[lipsync] video={video_path}  audio={audio_path}")

    async with state._GPU_LOCK:
        result = await workers._in_thread(
            workers.lipsync_worker, video_path, audio_path, out_path, lipsync_script
        )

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
        "status":    "ready" if state.PIPE is not None else "loading",
        "model":     state.ACTIVE_MODEL,
        "lora":      state.USING_LORA,
        "gpu":       torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none",
        "busy":      state._GPU_LOCK.locked() if state._GPU_LOCK else False,
        "queue":     state._pending_gpu_requests,
        "queue_max": config._QUEUE_MAX,
        "jobs":      jobs_mod.jobs_count(),
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860, log_level="info")
