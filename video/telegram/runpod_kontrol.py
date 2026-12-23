"""RunPod GraphQL kontrolcüsü: durum/bakiye sorgulama ve güvenli pod durdurma (asla silmez)."""

from __future__ import annotations

import json
import os
import urllib.request
from typing import Any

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


def _gql(query: str, variables: dict[str, Any] | None = None, api_key: str = "") -> dict[str, Any]:
    key = api_key or api_anahtari_oku()
    if not key:
        raise RuntimeError("RunPod API anahtarı bulunamadı (RUNPOD_API_KEY veya ~/.runpod/api_key.txt).")
    payload: dict[str, Any] = {"query": query}
    if variables:
        payload["variables"] = variables
    req = urllib.request.Request(
        f"{RUNPOD_GQL}?api_key={key}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        veri = json.loads(resp.read().decode("utf-8"))
    if veri.get("errors"):      # GraphQL hatası HTTP 200 ile gelir; yutulursa "pod durduruldu, $0/saat" yalanı çıkar
        raise RuntimeError("RunPod hatası: " + "; ".join(str(h.get("message", h)) for h in veri["errors"])[:300])
    return veri


def bakiye_ve_podlar(api_key: str = "") -> dict[str, Any]:
    veri = _gql(
        "{ myself { clientBalance pods { id name desiredStatus } } }",
        api_key=api_key,
    )
    me = (veri.get("data") or {}).get("myself") or {}
    return {
        "bakiye": round(float(me.get("clientBalance") or 0.0), 2),
        "podlar": me.get("pods") or [],
    }


def pod_durdur(pod_id: str, api_key: str = "") -> str:
    """Pod'u güvenli şekilde durdurur (podStop). Disk ve /workspace korunur, asla silinmez."""
    if not pod_id or not pod_id.strip():
        raise ValueError("pod_id boş olamaz.")
    veri = _gql(
        "mutation($id: String!) { podStop(input: { podId: $id }) { id desiredStatus } }",
        variables={"id": pod_id.strip()},
        api_key=api_key,
    )
    sonuc = (veri.get("data") or {}).get("podStop") or {}
    return str(sonuc.get("desiredStatus") or "UNKNOWN")
