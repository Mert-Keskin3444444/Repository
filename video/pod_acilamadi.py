#!/usr/bin/env python3
"""Üretim programı (otonom_daemon.py) üst üste açılamadı: nedenini Mert'e yazar, podu kapatır.

  python3 video/pod_acilamadi.py <günlük dosyası>     çıkış 0: pod kapatıldı

Podu boşta kapatan otonom_daemon.py'dir; o hiç açılamazsa pod, bot fark edene dek 25 dakika boşuna ücret yazıyor, neden de podla birlikte
kayboluyordu. Program tam da bir modül eksik ya da bozuk olduğu için açılamıyor olabilir: burada yalnız stdlib kullanılır.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.request

BOT = os.environ.get("MERT_WORKER_URL", "https://mert-engine-telegram.itiraf814-ed1.workers.dev").rstrip("/")


def _yolla(url: str, basliklar: dict, veri: dict) -> bool:
    istek = urllib.request.Request(url, data=json.dumps(veri).encode(), method="POST", headers={
        "Content-Type": "application/json", "User-Agent": "MertEngineDaemon/1.0", **basliklar})
    try:
        urllib.request.urlopen(istek, timeout=20).close()
        return True
    except Exception as exc:        # adres ve anahtar günlüğe yazılmaz
        print(f"[start] {url.split('/')[2]} yanıt vermedi: {type(exc).__name__} {getattr(exc, 'code', '')}", flush=True)
        return False


def son_hata(gunluk: str) -> str:
    try:
        with open(gunluk, encoding="utf-8", errors="replace") as f:
            satirlar = [s.strip() for s in f if s.strip() and not s.startswith("[")]
    except OSError:
        satirlar = []
    return satirlar[-1][:300] if satirlar else "günlük boş"


def main(gunluk: str) -> int:
    anahtar, pod = os.environ.get("RUNPOD_API_KEY", "").strip(), os.environ.get("RUNPOD_POD_ID", "").strip()
    _yolla(f"{BOT}/kuyruk_api/done", {"x-mert-key": anahtar}, {
        "message": "🚨 Üretim programı podda dört kez üst üste açılamadı. Boşuna ücret yazmasın diye podu kapatıyorum, işlerin kuyrukta duruyor.\n"
                   f"Neden: {son_hata(gunluk)}"})
    return 0 if any(_yolla(f"https://api.runpod.io/v2/pods/{pod}/action", {"Authorization": f"Bearer {anahtar}"}, {"action": e}) for e in ("terminate", "stop")) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
