import asyncio
import time
import uuid

import state


def new_job() -> tuple:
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
    with state._jobs_lock:
        state._jobs[jid] = job
    return jid, job


def get_job(job_id: str):
    with state._jobs_lock:
        return state._jobs.get(job_id)


def jobs_count() -> int:
    with state._jobs_lock:
        return len(state._jobs)


def eski_kayitlari_sil(simdi: float) -> int:
    """Biteli 2 saati gecen is kayitlarini siler, sayisini doner.

    Sure is BITTIKTEN sonra sayilir: acilistan sayilinca kuyrukta bekleyen ya da uzun suren is calisirken
    siliniyor, /status 404 donuyor ve biten videonun adi ogrenilemiyordu."""
    with state._jobs_lock:
        to_del = [jid for jid, j in state._jobs.items()
                  if j["status"] in ("done", "error") and j.get("bitis", j["created_at"]) < simdi - 7200]
        for jid in to_del:
            del state._jobs[jid]
    return len(to_del)


async def cleanup_jobs_loop():
    """Eski is kayitlarini her 30 dakikada bir siler."""
    while True:
        await asyncio.sleep(1800)
        n = eski_kayitlari_sil(time.time())
        if n:
            print(f"[cleanup] {n} eski is kaydi silindi")
