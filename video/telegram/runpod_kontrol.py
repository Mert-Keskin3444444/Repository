"""RunPod kontrolcüsü: durum/bakiye sorgulama ve güvenli pod durdurma (asla silmez).

GraphQL 2027 başında kapanıyor (docs.runpod.io/sdks/graphql/configurations), yerini REST v2 aldı. v2 yanıt vermezse kapanana kadar eski yol yedektir."""

from __future__ import annotations

import json
import os
import urllib.parse
import urllib.request
from typing import Any

RUNPOD_V2 = "https://api.runpod.io/v2"
RUNPOD_GQL = "https://api.runpod.io/graphql"


def api_anahtari_oku() -> str:
    env_key = os.environ.get("RUNPOD_API_KEY", "").strip()
    if env_key:
        return env_key
    dosya = os.path.join(os.path.expanduser("~"), ".runpod", "api_key.txt")
    if os.path.exists(dosya):
        with open(dosya, encoding="utf-8") as f:
            return f.read().strip()
    return ""


def _iste(url: str, govde: dict[str, Any] | None = None, basliklar: dict[str, str] | None = None) -> dict[str, Any]:
    req = urllib.request.Request(
        url,
        data=None if govde is None else json.dumps(govde).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "MertEngineBot/1.0", **(basliklar or {})},
        method="GET" if govde is None else "POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _anahtar(api_key: str) -> str:
    key = api_key or api_anahtari_oku()
    if not key:
        raise RuntimeError("RunPod API anahtarı bulunamadı (RUNPOD_API_KEY veya ~/.runpod/api_key.txt).")
    return key


def _v2(yol: str, key: str, govde: dict[str, Any] | None = None) -> dict[str, Any]:
    return _iste(f"{RUNPOD_V2}/{yol}", govde, {"Authorization": f"Bearer {key}"})


def _gql(query: str, key: str, variables: dict[str, Any] | None = None) -> dict[str, Any]:
    veri = _iste(f"{RUNPOD_GQL}?api_key={key}", {"query": query, "variables": variables or {}})
    if veri.get("errors"):      # GraphQL hatası HTTP 200 ile gelir; yutulursa "pod durduruldu, $0/saat" yalanı çıkar
        raise RuntimeError("RunPod hatası: " + "; ".join(str(h.get("message", h)) for h in veri["errors"])[:300])
    return veri.get("data") or {}


def bakiye_ve_podlar(api_key: str = "") -> dict[str, Any]:
    key = _anahtar(api_key)
    try:
        bakiye = float(_v2("billing/balance", key)["balanceAmount"])
        podlar = [{"id": p["id"], "name": p.get("name"), "desiredStatus": p["status"]} for p in _v2("pods", key)["pods"] if p["status"] != "TERMINATED"]
    except (OSError, ValueError, KeyError, TypeError):
        me = _gql("{ myself { clientBalance pods { id name desiredStatus } } }", key)["myself"]
        bakiye, podlar = float(me["clientBalance"]), me.get("pods") or []
    return {"bakiye": round(bakiye, 2), "podlar": podlar}


def pod_durdur(pod_id: str, api_key: str = "") -> str:
    """Pod'u durdurur, durduğunu görmezse hata verir. Disk ve /workspace korunur, asla silinmez."""
    pod_id = (pod_id or "").strip()
    if not pod_id:
        raise ValueError("pod_id boş olamaz.")
    key, yol = _anahtar(api_key), f"pods/{urllib.parse.quote(pod_id, safe='')}"
    durum = ""
    # Zaten duran pod "stop" isteğini 409 ile reddeder, yanıtı kaybolan istek de işlenmiş olabilir: ikisini de podun kendisi söyler
    for adres, govde in ((f"{yol}/action", {"action": "stop"}), (yol, None)):
        try:
            durum = str(_v2(adres, key, govde).get("status") or "")
        except (OSError, ValueError):
            continue
        if durum in ("EXITED", "TERMINATED"):
            return durum
    sonuc = _gql("mutation($id: String!) { podStop(input: { podId: $id }) { id desiredStatus } }", key, {"id": pod_id}).get("podStop") or {}
    durum = str(sonuc.get("desiredStatus") or durum or "bilinmiyor")
    if durum not in ("EXITED", "TERMINATED"):
        raise RuntimeError(f"pod hâlâ {durum} görünüyor, ücret yazıyor olabilir")
    return durum
