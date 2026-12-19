"""Mert Engine — RunPod VDS Otonom Kuyruk & Render Daemonu.

Cloudflare Worker (/kuyruk_api) uzerinden uret_kuyruk JSON'unu 1'er 1'er ceker,
sure/sahneler/cozunurluk/tts ayarlarina gore isi calistirir, sonucu Telegram'a
bildirir ve kuyruk bos kaldiginda podu otomatik durdurur ($0/saat).
"""
from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

WORKER_BASE = os.environ.get(
    "MERT_WORKER_URL",
    "https://mert-engine-telegram.itiraf814-ed1.workers.dev",
).rstrip("/")
RUNPOD_API_KEY = os.environ.get("RUNPOD_API_KEY", "").strip()
RUNPOD_POD_ID = os.environ.get("RUNPOD_POD_ID", "fw1rvzdzx1grxk").strip()
POLL_SEC = int(os.environ.get("MERT_POLL_SEC", "15"))
IDLE_STOP_SEC = int(os.environ.get("MERT_IDLE_STOP_SEC", "100"))


def _http_json(url: str, method: str = "GET", payload: dict | None = None, headers: dict | None = None) -> dict:
    hdrs = {"User-Agent": "MertEngineDaemon/1.0", **(headers or {})}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_queue() -> dict:
    return _http_json(f"{WORKER_BASE}/kuyruk_api", headers={"x-mert-key": RUNPOD_API_KEY})


def notify_done(job_id: str, message: str) -> None:
    _http_json(
        f"{WORKER_BASE}/kuyruk_api/done",
        method="POST",
        payload={"id": job_id, "message": message},
        headers={"x-mert-key": RUNPOD_API_KEY},
    )


def stop_self_pod() -> None:
    if not RUNPOD_API_KEY or not RUNPOD_POD_ID:
        return
    query = 'mutation($id: String!) { podStop(input: { podId: $id }) { id desiredStatus } }'
    _http_json(
        f"https://api.runpod.io/graphql?api_key={RUNPOD_API_KEY}",
        method="POST",
        payload={"query": query, "variables": {"id": RUNPOD_POD_ID}},
    )


def process_job(job: dict, yt_mode: str) -> None:
    jid = str(job.get("id", ""))
    konu = str(job.get("konu", "Bilinmeyen konu"))
    sure = int(job.get("sure", 15))
    sahneler = int(job.get("sahneler", 2))
    res = str(job.get("cozunurluk", "720p60"))
    tts = str(job.get("tts", "oto"))

    t0 = time.time()
    notify_done(
        "",
        f"🎬 VDS ÜRETİM BAŞLADI (#{jid})\n"
        f"• Konu: {konu}\n"
        f"• Ayarlar: {sure}sn • {sahneler} sahne • {res} • TTS: {tts}\n"
        f"• Yayın modu: {yt_mode}",
    )
    # Yerel :8080 video motoru ucu (MERT_RENDER_URL ile ozellestirilebilir)
    render_url = os.environ.get("MERT_RENDER_URL", "http://127.0.0.1:8080/generate").strip()
    render_note = ""
    try:
        res_data = _http_json(
            render_url,
            method="POST",
            payload={
                "prompt": konu,
                "duration": sure,
                "scenes": sahneler,
                "resolution": res,
                "tts": tts,
                "auto_upload": yt_mode == "auto",
            },
        )
        render_note = str(res_data.get("status") or res_data.get("output") or "ok")
    except Exception as exc:
        render_note = f"render ucu yanit vermedi: {exc}"

    elapsed = round(time.time() - t0, 1)
    notify_done(
        jid,
        f"✅ VDS KUYRUK İŞİ TAMAMLANDI (#{jid})\n"
        f"• Konu: {konu}\n"
        f"• Ayar: {sure}sn • {res} • TTS: {tts}\n"
        f"• Sonuç: {render_note}\n"
        f"• Süre: {elapsed} sn • Yayın modu: {yt_mode}",
    )


def main() -> None:
    if not RUNPOD_API_KEY:
        raise SystemExit("RUNPOD_API_KEY ortam degiskeni eksik!")
    idle_since: float | None = None
    while True:
        try:
            data = fetch_queue()
            queue = data.get("queue") or []
            yt_mode = str(data.get("yt_upload_mode", "auto"))
            oto = str(data.get("otofabrika", "off"))
            if queue:
                idle_since = None
                process_job(queue[0], yt_mode)
            else:
                if idle_since is None:
                    idle_since = time.time()
                elif oto != "on" and (time.time() - idle_since) >= IDLE_STOP_SEC:
                    notify_done("", f"🛑 Kuyruk boş ({IDLE_STOP_SEC}sn) — pod otomatik kapatılıyor ($0/saat).")
                    stop_self_pod()
                    break
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            print(f"[daemon] gecici hata: {exc}", flush=True)
        time.sleep(POLL_SEC)


if __name__ == "__main__":
    main()
