"""Mert'in kendi sesi: botta (/sesim) okuduğu kaydı podun geçici klasörüne indirir; anlatıcı biçimine otonom_audio çevirir.

Alınamazsa video düşmez, hazır anlatıcı okur ve nedeni videonun notlarına yazılır. Kayıt ve otonom_audio'nun ondan temizlediği ses yalnız
bu klasörde durur, kalıcı diske yazılmaz; iş bitse de düşse de silinir.
"""
from __future__ import annotations

import http.client
import os
import shutil
import tempfile
import urllib.request


def kayit_al(kayit) -> tuple[tuple[str, str] | None, str]:
    """kayit: işteki {"soz": kayıtta söylenen söz}. ((ses dosyası, söz) ya da None, notlara yazılacak uyarı)."""
    soz = str(kayit.get("soz") or "").strip() if isinstance(kayit, dict) else ""
    if not soz:
        return None, ""
    kok = os.environ.get("MERT_WORKER_URL", "https://mert-engine-telegram.itiraf814-ed1.workers.dev").rstrip("/")
    ses = os.path.join(tempfile.mkdtemp(prefix="sesim_"), "kayit.ogg")
    try:
        istek = urllib.request.Request(f"{kok}/kuyruk_api/sesim", headers={"x-mert-key": os.environ["RUNPOD_API_KEY"].strip(), "User-Agent": "MertEngineSesim/1.0"})
        with urllib.request.urlopen(istek, timeout=30) as r, open(ses, "wb") as f:
            f.write(r.read())                          # parça parça okunsa yarım kalan indirme hata vermezdi
        return (ses, soz), ""
    except (KeyError, OSError, ValueError, http.client.HTTPException) as exc:
        sil((ses, soz))
        return None, f"UYARI: kendi ses kaydın bottan alınamadı, hazır anlatıcı okudu ({type(exc).__name__}: {exc})"[:300]


def sil(kendi_ses: tuple[str, str] | None) -> None:
    if kendi_ses:
        shutil.rmtree(os.path.dirname(kendi_ses[0]), ignore_errors=True)
