"""Asenkron iş kuyruğu takibi."""
import asyncio
import threading
import time
import uuid

_jobs: dict = {}
_jobs_lock = threading.Lock()


def new_job() -> tuple:
    """Yeni bir is kaydi olusturur ve (jid, job) doner."""
    jid = uuid.uuid4().hex
    job = {
        "status":          "queued",
        "stage":           "kuyruga alindi",
        "progress":        0,
        "result":          None,
        "error":           None,
        "created_at":      time.time(),
        "elapsed":         0.0,
        "enhanced_prompt": None,
    }
    with _jobs_lock:
        _jobs[jid] = job
    return jid, job


def get_job(job_id: str):
    with _jobs_lock:
        return _jobs.get(job_id)


def jobs_count() -> int:
    with _jobs_lock:
        return len(_jobs)


async def cleanup_jobs_loop():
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
