"""
Mert Engine FastAPI server — warm-model REST API.
Run: python -m mert_engine.server.api
"""

import os
import time
from contextlib import asynccontextmanager
from typing import Optional

import uvicorn
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

from mert_engine import MertConfig, MertEngine
from mert_engine.version import BRAND, VERSION

_ENGINE: Optional[MertEngine] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _ENGINE
    cfg = MertConfig()
    _ENGINE = MertEngine(cfg)
    # Pre-warm: register all plugins
    from mert_engine.core.registry import autodiscover
    autodiscover()
    yield
    _ENGINE = None


app = FastAPI(title=f"{BRAND} API", version=VERSION, lifespan=lifespan)

_HTML = f"""<!DOCTYPE html>
<html lang="tr">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{BRAND}</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:system-ui,sans-serif;background:#0a0a0a;color:#e0e0e0;min-height:100vh;display:flex;align-items:center;justify-content:center;padding:20px}}
.card{{background:#141414;border-radius:14px;padding:36px;width:100%;max-width:620px;box-shadow:0 4px 32px #0009}}
h1{{font-size:1.5rem;margin-bottom:4px;color:#fff;letter-spacing:-.01em}}
.sub{{font-size:.8rem;color:#555;margin-bottom:28px}}
label{{display:block;font-size:.82rem;color:#888;margin-bottom:5px}}
textarea,select,input[type=number]{{width:100%;background:#1e1e1e;border:1px solid #2a2a2a;border-radius:8px;color:#e0e0e0;padding:9px 11px;font-size:.93rem}}
textarea{{min-height:80px;resize:vertical}}
.row{{margin-bottom:16px}}
.flex{{display:flex;gap:12px}}
.flex .row{{flex:1}}
button{{width:100%;padding:12px;background:#8b5cf6;border:none;border-radius:8px;color:#fff;font-size:1rem;font-weight:600;cursor:pointer}}
button:hover{{background:#7c3aed}}button:disabled{{background:#333;cursor:not-allowed}}
#status{{margin-top:14px;min-height:20px;font-size:.88rem;color:#888;text-align:center}}
#result{{margin-top:18px;text-align:center;display:none}}
video{{width:100%;border-radius:8px}}
.meta{{margin-top:6px;font-size:.78rem;color:#555}}
</style></head>
<body>
<div class="card">
  <h1>🎬 {BRAND}</h1>
  <div class="sub">v{VERSION} · AI Video Production Platform</div>
  <div class="row"><label>Prompt (İngilizce veya Türkçe)</label>
    <textarea id="prompt" placeholder="A red fox running through a snowy forest at sunrise..."></textarea></div>
  <div class="flex">
    <div class="row"><label>Çözünürlük</label>
      <select id="res"><option value="720p">720p</option><option value="480p">480p</option></select></div>
    <div class="row"><label>Süre (sn)</label>
      <input type="number" id="dur" value="5" min="2" max="30"></div>
    <div class="row"><label>Seed</label>
      <input type="number" id="seed" value="-1"></div>
  </div>
  <div class="row"><label>Türkçe Seslendirme (opsiyonel)</label>
    <textarea id="tts" placeholder="Boş bırakılabilir" rows="2"></textarea></div>
  <button id="btn" onclick="generate()">Video Üret</button>
  <div id="status"></div>
  <div id="result"><video id="vid" controls></video><div class="meta" id="meta"></div></div>
</div>
<script>
async function generate(){{
  const prompt=document.getElementById('prompt').value.trim();
  if(!prompt){{alert('Prompt giriniz');return;}}
  const btn=document.getElementById('btn');
  btn.disabled=true;
  document.getElementById('status').textContent='Üretiliyor...';
  document.getElementById('result').style.display='none';
  try{{
    const r=await fetch('/generate',{{method:'POST',headers:{{'Content-Type':'application/json'}},
      body:JSON.stringify({{prompt,resolution:document.getElementById('res').value,
        duration_sec:parseFloat(document.getElementById('dur').value),
        seed:parseInt(document.getElementById('seed').value),
        tts_text:document.getElementById('tts').value}})}});
    if(!r.ok){{const e=await r.json();throw new Error(e.detail);}}
    const d=await r.json();
    document.getElementById('vid').src='/video/'+d.filename;
    document.getElementById('meta').textContent=`${{d.model_used}} · seed ${{d.seed}} · ${{d.elapsed.toFixed(0)}}s · QC: ${{d.qc_passed?'PASS':'FAIL'}}`;
    document.getElementById('result').style.display='block';
    document.getElementById('status').textContent='Hazır!';
  }}catch(e){{document.getElementById('status').textContent='Hata: '+e.message;}}
  finally{{btn.disabled=false;}}
}}
</script></body></html>"""


@app.get("/", response_class=HTMLResponse)
async def index():
    return HTMLResponse(_HTML)


class GenRequest(BaseModel):
    prompt: str
    resolution: str = "720p"
    duration_sec: float = 5.0
    seed: int = 42
    fast_mode: bool = True
    interpolate: bool = True
    tts_text: str = ""
    color_profile: str = "cinematic"


class GenResponse(BaseModel):
    filename: str
    model_used: str
    seed: int
    elapsed: float
    qc_passed: bool


@app.post("/generate", response_model=GenResponse)
async def generate_video(req: GenRequest):
    if _ENGINE is None:
        raise HTTPException(503, "Engine not ready")
    seed = req.seed if req.seed >= 0 else int(time.time()) % 100000
    cfg = MertConfig(
        prompt=req.prompt,
        resolution=req.resolution,
        duration_sec=req.duration_sec,
        seed=seed,
        fast_mode=req.fast_mode,
        interpolate=req.interpolate,
        tts_text=req.tts_text,
        color_profile=req.color_profile,
    )
    _ENGINE.config = cfg
    result = _ENGINE.run()
    return GenResponse(
        filename=os.path.basename(result.video_path),
        model_used=result.model_used,
        seed=result.seed,
        elapsed=result.elapsed_sec,
        qc_passed=result.qc_passed,
    )


@app.get("/video/{filename}")
async def get_video(filename: str):
    # Sanitise filename to prevent path traversal
    filename = os.path.basename(filename)
    path = os.path.join("/workspace/video/outputs", filename)
    if not os.path.exists(path):
        raise HTTPException(404, "Not found")
    return FileResponse(path, media_type="video/mp4")


@app.get("/health")
async def health():
    import torch
    return {
        "status": "ok",
        "engine": BRAND,
        "version": VERSION,
        "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none",
    }


@app.get("/plugins")
async def plugins():
    from mert_engine.core.registry import list_all
    return list_all()


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860, log_level="info")
