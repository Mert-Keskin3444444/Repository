#!/usr/bin/env python3
"""
Kuyruk dispatcher — VDS üzerinde çalışır, her 30 saniyede bir kuyruğu kontrol eder.
Bekleyen iş varsa ve GPU pod kapalıysa, RunPod API ile pod'u uyandırır.
GPU_BACKEND ortam değişkeni ile on-demand pod veya serverless moda geçilir.
"""
import json
import logging
import os
import sqlite3
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [dispatcher] %(levelname)s %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%SZ",
)
log = logging.getLogger(__name__)

QUEUE_DB       = os.getenv("QUEUE_DB", "/data/reymantis/queue/jobs.db")
GPU_BACKEND    = os.getenv("GPU_BACKEND", "runpod_pod")
RUNPOD_API_KEY = os.getenv("RUNPOD_API_KEY", "")
RUNPOD_POD_ID  = os.getenv("RUNPOD_POD_ID", "")
RUNPOD_EP_ID   = os.getenv("RUNPOD_ENDPOINT_ID", "")
CHECK_INTERVAL = int(os.getenv("DISPATCH_INTERVAL_SEC", "30"))

RUNPOD_REST = "https://rest.runpod.io/v2"
RUNPOD_API  = "https://api.runpod.io/v2"


def db_connect() -> sqlite3.Connection:
    Path(QUEUE_DB).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(QUEUE_DB)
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


def pending_count(conn: sqlite3.Connection) -> int:
    row = conn.execute(
        "SELECT COUNT(*) FROM jobs WHERE status='BEKLIYOR'"
    ).fetchone()
    return row[0] if row else 0


# ── On-demand pod ──────────────────────────────────────────────────────────────

def runpod_headers() -> dict:
    return {"Authorization": f"Bearer {RUNPOD_API_KEY}"}


def pod_status() -> str:
    """RUNNING | EXITED | STARTING | UNKNOWN"""
    try:
        r = httpx.get(
            f"{RUNPOD_REST}/pods/{RUNPOD_POD_ID}",
            headers=runpod_headers(),
            timeout=10,
        )
        r.raise_for_status()
        return r.json().get("desiredStatus", "UNKNOWN")
    except Exception as exc:
        log.warning("pod_status hata: %s", exc)
        return "UNKNOWN"


def pod_start() -> bool:
    try:
        r = httpx.post(
            f"{RUNPOD_REST}/pods/{RUNPOD_POD_ID}/start",
            headers=runpod_headers(),
            timeout=15,
        )
        r.raise_for_status()
        log.info("Pod uyandırıldı: %s", RUNPOD_POD_ID)
        return True
    except Exception as exc:
        log.error("Pod başlatma hatası: %s", exc)
        return False


def pod_public_ip(timeout_sec: int = 180) -> str | None:
    """Pod hazır olana kadar bekler ve public IP döner."""
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        try:
            r = httpx.get(
                f"{RUNPOD_REST}/pods/{RUNPOD_POD_ID}",
                headers=runpod_headers(),
                timeout=10,
            )
            data = r.json()
            ports = (data.get("runtime") or {}).get("ports") or []
            for p in ports:
                if p.get("privatePort") == 7860:
                    ip   = p.get("ip")
                    port = p.get("publicPort")
                    if ip:
                        return f"http://{ip}:{port}"
        except Exception:
            pass
        time.sleep(5)
    return None


def dispatch_pod(conn: sqlite3.Connection) -> None:
    """On-demand pod akışı."""
    status = pod_status()
    log.info("Pod durumu: %s", status)

    if status == "RUNNING":
        log.info("Pod zaten çalışıyor, işler gönderiliyor.")
    elif status in ("EXITED", "UNKNOWN"):
        log.info("Pod uyandırılıyor...")
        if not pod_start():
            return
        time.sleep(10)

    base_url = pod_public_ip()
    if not base_url:
        log.error("Pod IP alınamadı, bu tur atlandı.")
        return

    flush_jobs(conn, base_url=base_url)


# ── Serverless ─────────────────────────────────────────────────────────────────

def dispatch_serverless(conn: sqlite3.Connection) -> None:
    """RunPod Serverless akışı — GPU_BACKEND=runpod_serverless iken kullanılır."""
    rows = conn.execute(
        "SELECT id, prompt, params FROM jobs WHERE status='BEKLIYOR' LIMIT 10"
    ).fetchall()
    for job_id, prompt, params_json in rows:
        try:
            payload = {"input": {"prompt": prompt, "params": params_json}}
            r = httpx.post(
                f"{RUNPOD_API}/{RUNPOD_EP_ID}/run",
                headers=runpod_headers(),
                json=payload,
                timeout=15,
            )
            r.raise_for_status()
            runpod_job_id = r.json()["id"]
            conn.execute(
                "UPDATE jobs SET status='ISLENIYOR', started_at=? WHERE id=?",
                (time.time(), job_id),
            )
            conn.commit()
            log.info("Serverless iş gönderildi: %s → %s", job_id, runpod_job_id)
        except Exception as exc:
            log.error("Serverless iş hatası (%s): %s", job_id, exc)


# ── Ortak iş gönderici ─────────────────────────────────────────────────────────

def istek_govdesi(prompt: str, params_json: str | None) -> dict:
    """Kuyruk kaydını GPU sunucusunun GenerateRequest alanlarına çevirir (480p kaldırıldı, 720p üretilir)."""
    p = json.loads(params_json or "{}")
    coz = p.get("resolution")
    return {"prompt": prompt, "resolution": coz if coz in ("720p", "1080p", "4k") else "720p",
            "duration": float(p.get("duration_sec") or 5), "seed": int(p.get("seed", 42))}


def flush_jobs(conn: sqlite3.Connection, base_url: str = "") -> None:
    """Bekleyen işleri GPU API'ye gönder."""
    rows = conn.execute(
        "SELECT id, prompt, params FROM jobs WHERE status='BEKLIYOR' LIMIT 5"
    ).fetchall()
    for job_id, prompt, params_json in rows:
        try:
            # /generate video bitene kadar yanıt vermez: 10 sn'de zaman aşımına düşen iş her turda yeniden üretiliyordu
            url = f"{base_url or 'http://localhost:7860'}/jobs/generate"
            sifre = os.getenv("MERT_WEB_SIFRE", "").strip()
            r = httpx.post(url, json=istek_govdesi(prompt, params_json), timeout=30, auth=("mert", sifre) if sifre else None)
            r.raise_for_status()
            conn.execute(
                "UPDATE jobs SET status='ISLENIYOR', started_at=? WHERE id=?",
                (time.time(), job_id),
            )
            conn.commit()
            log.info("İş gönderildi: %s", job_id)
        except Exception as exc:
            log.error("İş gönderme hatası (%s): %s", job_id, exc)


# ── Ana döngü ──────────────────────────────────────────────────────────────────

def main() -> None:
    log.info("Dispatcher başladı (backend=%s, interval=%ss)", GPU_BACKEND, CHECK_INTERVAL)
    conn = db_connect()

    while True:
        try:
            count = pending_count(conn)
            if count > 0:
                log.info("Kuyrukta %d iş var.", count)
                if GPU_BACKEND == "runpod_pod":
                    dispatch_pod(conn)
                elif GPU_BACKEND == "runpod_serverless":
                    dispatch_serverless(conn)
                else:
                    log.info("GPU_BACKEND=local, işler yerel sunucuya gönderiliyor.")
                    flush_jobs(conn)
            else:
                log.debug("Kuyruk boş, bekleniyor.")
        except Exception as exc:
            log.exception("Dispatcher döngü hatası: %s", exc)

        time.sleep(CHECK_INTERVAL)


if __name__ == "__main__":
    main()
