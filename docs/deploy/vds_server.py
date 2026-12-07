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
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel

QUEUE_DB      = os.getenv("QUEUE_DB", "/data/reymantis/queue/jobs.db")
OUTPUT_DIR    = os.getenv("OUTPUT_DIR", "/data/reymantis/outputs")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET", "")

app = FastAPI(title="Reymantis VDS API", version="2.0")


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


class GenerateRequest(BaseModel):
    prompt: str
    resolution: str = "480p"
    duration_sec: int = 5
    seed: int = 42


@app.post("/generate")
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


@app.get("/status/{job_id}")
async def status(job_id: str):
    conn = db()
    row = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(404, "İş bulunamadı")
    return dict(row)


@app.get("/jobs")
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
        return True
    expected = hmac.new(WEBHOOK_SECRET.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature or "")


@app.post("/webhook/job_done")
async def webhook_job_done(request: Request):
    body = await request.body()
    sig  = request.headers.get("X-Signature", "")
    if not _verify_hmac(body, sig):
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
