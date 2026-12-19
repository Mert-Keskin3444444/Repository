"""Bölüm analizlerini kalıcı JSONL hafızasında biriktirip tekrar eden dersleri çıkarır."""

from __future__ import annotations

import json
import os
from collections import Counter
from typing import Any

from .analiz import BolumAnalizi


def hafizaya_yaz(analiz: BolumAnalizi, hafiza_yolu: str) -> str:
    """Analiz kaydını JSONL hafıza dosyasının sonuna ekler (eski kayıtlar asla silinmez)."""
    tam_yol = os.path.abspath(hafiza_yolu)
    os.makedirs(os.path.dirname(tam_yol) or ".", exist_ok=True)
    with open(tam_yol, "a", encoding="utf-8") as f:
        f.write(json.dumps(analiz.to_dict(), ensure_ascii=False) + "\n")
    return tam_yol


def hafiza_oku(hafiza_yolu: str) -> list[dict[str, Any]]:
    if not os.path.exists(hafiza_yolu):
        return []
    kayitlar: list[dict[str, Any]] = []
    with open(hafiza_yolu, encoding="utf-8") as f:
        for satir in f:
            satir = satir.strip()
            if not satir:
                continue
            try:
                kayitlar.append(json.loads(satir))
            except json.JSONDecodeError:
                continue
    return kayitlar


def ders_cikar(hafiza_yolu: str, en_cok: int = 5) -> dict[str, Any]:
    """Hafızadaki tüm bölümleri tarayıp en sık tekrar eden kusurları ve ortalamaları döndürür."""
    kayitlar = hafiza_oku(hafiza_yolu)
    if not kayitlar:
        return {"bolum_sayisi": 0, "ort_skor": 0.0, "sik_hatalar": [], "oneriler": []}

    kod_sayac: Counter[str] = Counter()
    oneri_haritasi: dict[str, str] = {}
    skorlar: list[int] = []

    for k in kayitlar:
        skorlar.append(int(k.get("skor", 0)))
        for b in k.get("bulgular", []):
            kod = str(b.get("kod", ""))
            if kod:
                kod_sayac[kod] += 1
                oneri_haritasi.setdefault(kod, str(b.get("oneri", "")))

    sik = [
        {"kod": kod, "tekrar": adet, "oneri": oneri_haritasi.get(kod, "")}
        for kod, adet in kod_sayac.most_common(en_cok)
    ]
    return {
        "bolum_sayisi": len(kayitlar),
        "ort_skor": round(sum(skorlar) / len(skorlar), 1),
        "sik_hatalar": sik,
        "oneriler": [x["oneri"] for x in sik if x["oneri"]],
    }
