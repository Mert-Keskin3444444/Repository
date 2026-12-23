#!/usr/bin/env python3
"""
RunPod Pod tetikleyici — VDS'den çağrılır.
Kullanım:
  python runpod_tetikle.py start          # pod'u başlat
  python runpod_tetikle.py stop           # pod'u durdur
  python runpod_tetikle.py status         # pod durumunu göster
  python runpod_tetikle.py wait-ready     # pod hazır olana dek bekle ve URL döndür
"""
import json
import os
import sys
import time
from pathlib import Path

import httpx
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

API_KEY = os.getenv("RUNPOD_API_KEY", "")
POD_ID  = os.getenv("RUNPOD_POD_ID", "")
BASE    = "https://rest.runpod.io/v2"
HEADERS = {"Authorization": f"Bearer {API_KEY}"}


def _req(method: str, path: str, **kwargs):
    r = httpx.request(method, f"{BASE}{path}", headers=HEADERS, timeout=15, **kwargs)
    r.raise_for_status()
    return r.json()


def cmd_status():
    data = _req("GET", f"/pods/{POD_ID}")
    print(json.dumps(data, indent=2, ensure_ascii=False))
    return data.get("desiredStatus", "UNKNOWN")


def cmd_start():
    data = _req("POST", f"/pods/{POD_ID}/start")
    print(f"[tetikle] Pod başlatıldı: {POD_ID}")
    print(json.dumps(data, indent=2, ensure_ascii=False))


def cmd_stop():
    data = _req("POST", f"/pods/{POD_ID}/stop")
    print(f"[tetikle] Pod durduruldu: {POD_ID}")
    print(json.dumps(data, indent=2, ensure_ascii=False))


def cmd_wait_ready(timeout: int = 300) -> str:
    """Pod hazır olana kadar bekler; http://ip:port döndürür."""
    print(f"[tetikle] Pod hazır bekleniyor (maks {timeout}s)...")
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            data = _req("GET", f"/pods/{POD_ID}")
            ports = (data.get("runtime") or {}).get("ports") or []
            for p in ports:
                if p.get("privatePort") == 7860:
                    ip   = p.get("ip")
                    port = p.get("publicPort")
                    if ip:
                        url = f"http://{ip}:{port}"
                        # health check
                        try:
                            hr = httpx.get(f"{url}/health", timeout=5)
                            if hr.status_code == 200:
                                print(f"[tetikle] Pod hazır: {url}")
                                return url
                        except Exception:
                            pass
        except Exception as exc:
            print(f"[tetikle] Beklenirken hata: {exc}")
        time.sleep(5)
    raise TimeoutError(f"Pod {timeout}s içinde hazır olmadı.")


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)

    cmd = sys.argv[1].lower()
    if cmd == "start":
        cmd_start()
    elif cmd == "stop":
        cmd_stop()
    elif cmd == "status":
        cmd_status()
    elif cmd == "wait-ready":
        url = cmd_wait_ready()
        print(url)
    else:
        print(f"Bilinmeyen komut: {cmd}")
        print(__doc__)
        sys.exit(1)


if __name__ == "__main__":
    main()
