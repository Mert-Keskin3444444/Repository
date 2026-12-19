"""Telegram Bot API ile güvenli (kullanıcı ID kilitlemeli) uzaktan kumanda."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.parse
import urllib.request
from typing import Any

from .runpod_kontrol import bakiye_ve_podlar, pod_durdur

_REPO_KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_YAYINLA_PY = os.path.join(_REPO_KOK, "video", "yayinla.py")
VARSAYILAN_POD_ID = "fw1rvzdzx1grxk"


def _tg_cagir(token: str, metot: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    url = f"https://api.telegram.org/bot{token}/{metot}"
    data = urllib.parse.urlencode(params or {}).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    with urllib.request.urlopen(req, timeout=35) as resp:
        return json.loads(resp.read().decode("utf-8"))


def mesaj_gonder(token: str, chat_id: int | str, metin: str) -> None:
    _tg_cagir(token, "sendMessage", {"chat_id": chat_id, "text": metin[:4000]})


def komut_isle(metin: str, varsayilan_pod: str = VARSAYILAN_POD_ID) -> str:
    """Gelen Telegram komutunu işler ve kullanıcıya dönecek Türkçe yanıtı üretir."""
    parcalar = metin.strip().split()
    if not parcalar:
        return "Komut boş."
    komut = parcalar[0].lower()

    if komut in ("/start", "/yardim", "/help"):
        return (
            "Mert Engine Uzaktan Kumanda\n"
            "/durum — RunPod bakiye ve pod durumu\n"
            "/kuyruk — YouTube yayın kuyruğu\n"
            "/onayla <id> — Videoyu onayla\n"
            "/reddet <id> — Videoyu iptal et\n"
            "/kapat [pod_id] — Pod'u hemen durdur ($0/saat)\n"
            "/yardim — Bu menü"
        )

    if komut == "/durum":
        try:
            d = bakiye_ve_podlar()
            satirlar = [f"RunPod Bakiye: ${d['bakiye']:.2f}"]
            for p in d["podlar"]:
                satirlar.append(f"- {p.get('name')} ({p.get('id')}): {p.get('desiredStatus')}")
            return "\n".join(satirlar)
        except Exception as e:
            return f"Durum alınamadı: {e}"

    if komut == "/kapat":
        hedef = parcalar[1] if len(parcalar) > 1 else varsayilan_pod
        try:
            durum = pod_durdur(hedef)
            return f"Pod durduruldu ({hedef}): {durum} — artık $0/saat."
        except Exception as e:
            return f"Pod durdurulamadı ({hedef}): {e}"

    if komut == "/kuyruk":
        r = subprocess.run([sys.executable, _YAYINLA_PY, "liste"], capture_output=True, text=True)
        return (r.stdout or r.stderr or "Kuyruk boş.").strip()

    if komut in ("/onayla", "/reddet"):
        if len(parcalar) < 2:
            return f"Kullanım: {komut} <id>"
        alt = "onayla" if komut == "/onayla" else "reddet"
        r = subprocess.run([sys.executable, _YAYINLA_PY, alt, parcalar[1]], capture_output=True, text=True)
        return (r.stdout or r.stderr or "Tamam.").strip()

    return "Bilinmeyen komut. /yardim yazabilirsin."


def dongu_calistir(token: str, izinli_id: int, varsayilan_pod: str = VARSAYILAN_POD_ID) -> None:
    """Long-polling ile sadece izinli_id kullanıcısının komutlarını dinler."""
    offset = 0
    print(f"[telegram] Bot başlatıldı (izinli kullanıcı ID: {izinli_id})", flush=True)
    while True:
        try:
            veri = _tg_cagir(token, "getUpdates", {"offset": offset, "timeout": 25})
            for g in veri.get("result", []):
                offset = int(g["update_id"]) + 1
                msg = g.get("message") or {}
                sender = (msg.get("from") or {}).get("id")
                chat_id = (msg.get("chat") or {}).get("id")
                text = str(msg.get("text") or "")
                if not chat_id or not text:
                    continue
                if sender != izinli_id:
                    mesaj_gonder(token, chat_id, "Yetkisiz erişim.")
                    continue
                yanit = komut_isle(text, varsayilan_pod=varsayilan_pod)
                mesaj_gonder(token, chat_id, yanit)
        except KeyboardInterrupt:
            print("[telegram] Bot durduruldu.", flush=True)
            break
        except Exception as e:
            print(f"[telegram] Uyarı: {e}", flush=True)
            time.sleep(3)
