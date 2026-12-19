"""Türkçe Markdown evrim raporu üretir."""

from __future__ import annotations

import os
from typing import Any

from .analiz import BolumAnalizi


def rapor_metni(analiz: BolumAnalizi, dersler: dict[str, Any] | None = None) -> str:
    satirlar = [
        f"# Evrim Analiz Raporu — Skor: {analiz.skor}/100",
        "",
        f"- **Zaman:** `{analiz.zaman}`",
        f"- **Klasör:** `{analiz.klasor}`",
        f"- **Video:** `{analiz.video_yolu or 'yok'}`",
        f"- **Klip sayısı:** {analiz.klip_sayisi} | **Başarısız:** {analiz.basarisiz_klip} | **Yeniden üretim:** {analiz.yeniden_uretim}",
        f"- **Ortalama hareket:** {analiz.ort_hareket}",
        "",
        "## Bulgular",
    ]
    if not analiz.bulgular:
        satirlar.append("- Temiz: hiçbir kritik hata veya uyarı yakalanmadı.")
    else:
        for b in analiz.bulgular:
            satirlar.append(
                f"- **[{b.seviye}] `{b.kod}`** — {b.mesaj}  \n  *Öneri:* {b.oneri}"
            )

    if dersler and dersler.get("bolum_sayisi", 0) > 0:
        satirlar += [
            "",
            f"## Birikimli Evrim Hafızası ({dersler['bolum_sayisi']} bölüm | Ort. Skor: {dersler['ort_skor']}/100)",
        ]
        for h in dersler.get("sik_hatalar", []):
            satirlar.append(
                f"- **`{h['kod']}`** ({h['tekrar']}x tekrar) — {h['oneri']}"
            )
    return "\n".join(satirlar) + "\n"


def rapor_kaydet(metin: str, yol: str) -> str:
    tam_yol = os.path.abspath(yol)
    os.makedirs(os.path.dirname(tam_yol) or ".", exist_ok=True)
    with open(tam_yol, "w", encoding="utf-8") as f:
        f.write(metin)
    return tam_yol
