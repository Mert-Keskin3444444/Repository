#!/usr/bin/env python3
"""
VDS FastAPI sunucusu — üretim isteği alır, kuyruğa ekler, durumu döndürür.
GPU işi POD'da çalışır; bu sunucu yalnızca kuyruk yönetimi ve webhook işler.
"""
import hashlib
import hmac
import json
import os
import sqlite3
import time
import uuid
from html import escape
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

QUEUE_DB      = os.getenv("QUEUE_DB", "/data/reymantis/queue/jobs.db")
OUTPUT_DIR    = os.getenv("OUTPUT_DIR", "/data/reymantis/outputs")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")

# Pod'da bu port internete açıktır (https://<pod>-8080.proxy.runpod.net): /health ve boş ana sayfa dışında
# hiçbir uç nokta anahtarsız cevap vermez. Anahtar hiç tanımlı değilse istek reddedilir, açık kalmaz.
API_ANAHTARI  = (os.getenv("VDS_API_KEY") or os.getenv("RUNPOD_API_KEY") or "").strip()

VIDEO_ADLARI = ("otonom_", "film_")       # tek videolar ve bölümlerden birleşen filmler

app = FastAPI(title="Reymantis VDS API", version="2.1", docs_url=None, redoc_url=None, openapi_url=None)


def izleme_kodu() -> str:
    """Telegram'daki /link adresine eklenen kod (?k=...). Yalnız bu pod'un videolarını izletir; API anahtarını
    ele vermez. HMAC-SHA256(anahtar, "mert-video:<pod id>") hex, ilk 32 karakter."""
    if not API_ANAHTARI:
        return ""
    return hmac.new(API_ANAHTARI.encode(), f"mert-video:{os.getenv('RUNPOD_POD_ID', '')}".encode(), hashlib.sha256).hexdigest()[:32]


def _esit(a: str, b: str) -> bool:
    return bool(b) and hmac.compare_digest(a.encode(), b.encode())


def _yetkili(request: Request) -> bool:
    baslik = request.headers.get("authorization", "")
    return (_esit(request.headers.get("x-mert-key", ""), API_ANAHTARI)
            or _esit(baslik[7:] if baslik.lower().startswith("bearer ") else "", API_ANAHTARI))


def anahtar_gerekli(request: Request) -> None:
    if not _yetkili(request):
        raise HTTPException(401, "Yetkisiz")


def izleme_gerekli(request: Request) -> None:
    if not (_yetkili(request) or _esit(request.query_params.get("k", ""), izleme_kodu())):
        raise HTTPException(401, "Yetkisiz")


def db() -> sqlite3.Connection:
    Path(QUEUE_DB).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(QUEUE_DB, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("""
        CREATE TABLE IF NOT EXISTS jobs (
            id          TEXT PRIMARY KEY,
            status      TEXT DEFAULT 'BEKLIYOR',
            prompt      TEXT,
            params      TEXT,
            created_at  REAL,
            started_at  REAL,
            done_at     REAL,
            output_path TEXT,
            error       TEXT
        )
    """)
    conn.commit()
    return conn


# ── Endpoints ──────────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {"status": "ok", "time": time.time()}


@app.get("/", response_class=HTMLResponse)
async def ana_sayfa(request: Request):
    bas = ('<!DOCTYPE html><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
           '<meta name="referrer" content="no-referrer"><title>Videolar</title>'
           '<body style="font-family:sans-serif;max-width:720px;margin:2em auto;padding:0 1em">')
    kod = request.query_params.get("k", "")
    if not _esit(kod, izleme_kodu()):
        return HTMLResponse(bas + "<p>Sunucu çalışıyor. Videoları görmek için Telegram'daki bağlantıyı kullan.")
    videolar = sorted((y for on in VIDEO_ADLARI for y in Path(OUTPUT_DIR).glob(on + "*60.mp4")),
                      key=lambda y: y.stat().st_mtime, reverse=True)[:50]
    satirlar = "".join(
        f'<li style="margin:.6em 0"><a href="/video/{escape(y.name)}?k={kod}">{escape(y.name)}</a> '
        f'({y.stat().st_size / 1e6:.0f} MB)' for y in videolar)
    return HTMLResponse(bas + f"<h1>Videolar</h1><ul>{satirlar or '<li>Henüz video yok.'}</ul>")


@app.get("/video/{ad}", dependencies=[Depends(izleme_gerekli)])
async def video(ad: str):
    yol = Path(OUTPUT_DIR) / ad
    if Path(ad).name != ad or not ad.startswith(VIDEO_ADLARI) or yol.suffix != ".mp4" or not yol.is_file():
        raise HTTPException(404, "Video bulunamadı")
    return FileResponse(yol, media_type="video/mp4")


class GenerateRequest(BaseModel):
    prompt: str
    resolution: str = "480p"
    duration_sec: int = 5
    seed: int = 42


@app.post("/generate", dependencies=[Depends(anahtar_gerekli)])
async def generate(req: GenerateRequest):
    """İsteği kuyruğa ekler, job_id döndürür."""
    job_id = uuid.uuid4().hex
    params = json.dumps({
        "resolution": req.resolution,
        "duration_sec": req.duration_sec,
        "seed": req.seed,
    })
    conn = db()
    conn.execute(
        "INSERT INTO jobs (id, prompt, params, created_at) VALUES (?,?,?,?)",
        (job_id, req.prompt, params, time.time()),
    )
    conn.commit()
    conn.close()
    return {"job_id": job_id, "status": "BEKLIYOR"}


@app.get("/status/{job_id}", dependencies=[Depends(anahtar_gerekli)])
async def status(job_id: str):
    conn = db()
    row = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(404, "İş bulunamadı")
    return dict(row)


@app.get("/jobs", dependencies=[Depends(anahtar_gerekli)])
async def list_jobs(limit: int = 20):
    conn = db()
    rows = conn.execute(
        "SELECT id, status, prompt, created_at, done_at FROM jobs ORDER BY created_at DESC LIMIT ?",
        (limit,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ── Webhook (GPU pod → VDS) ────────────────────────────────────────────────────

def _verify_hmac(body: bytes, signature: str) -> bool:
    if not WEBHOOK_SECRET:
        return False
    expected = hmac.new(WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected.encode(), (signature or "").encode())


@app.post("/webhook/job_done")
async def webhook_job_done(request: Request):
    body = await request.body()
    sig  = request.headers.get("X-Signature", "")
    if not (_verify_hmac(body, sig) or _yetkili(request)):
        raise HTTPException(403, "İmza geçersiz")

    data   = json.loads(body)
    job_id = data.get("job_id")
    output = data.get("output_path")
    error  = data.get("error")

    conn = db()
    if error:
        conn.execute(
            "UPDATE jobs SET status='HATA', done_at=?, error=? WHERE id=?",
            (time.time(), error, job_id),
        )
    else:
        conn.execute(
            "UPDATE jobs SET status='TAMAMLANDI', done_at=?, output_path=? WHERE id=?",
            (time.time(), output, job_id),
        )
    conn.commit()
    conn.close()
    return {"ok": True}
