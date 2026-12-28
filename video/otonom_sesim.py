"""Klonlanan ses: botta (/sesim) okunan kaydı podun geçici klasörüne indirir; anlatıcı biçimine otonom_audio çevirir.

Alınamazsa video düşmez, hazır anlatıcı okur ve nedeni videonun notlarına yazılır. Kayıt ve otonom_audio'nun ondan temizlediği ses yalnız
bu klasörde durur, kalıcı diske yazılmaz; iş bitse de düşse de silinir.
"""
from __future__ import annotations

import http.client
import os
import shutil
import tempfile
import urllib.parse
import urllib.request


def bottan_al(adres: str, ad: str) -> tuple[str, str]:
    """Botun /kuyruk_api/ altındaki dosyasını kendi geçici klasörüne indirir: (yol, "") ya da ("", neden). Klasörü alan siler."""
    kok = os.environ.get("MERT_WORKER_URL", "https://mert-engine-telegram.itiraf814-ed1.workers.dev").rstrip("/")
    yol = os.path.join(tempfile.mkdtemp(prefix="bottan_"), ad)
    try:
        istek = urllib.request.Request(f"{kok}/kuyruk_api/{adres}", headers={"x-mert-key": os.environ["RUNPOD_API_KEY"].strip(), "User-Agent": "MertEngineSesim/1.0"})
        with urllib.request.urlopen(istek, timeout=30) as r, open(yol, "wb") as f:
            f.write(r.read())                          # parça parça okunsa yarım kalan indirme hata vermezdi
        return yol, ""
    except (KeyError, OSError, ValueError, http.client.HTTPException) as exc:
        klasoru_sil(yol)
        return "", f"{type(exc).__name__}: {exc}"


def klasoru_sil(yol: str) -> None:
    if yol:
        shutil.rmtree(os.path.dirname(yol), ignore_errors=True)


def kayit_al(kayit) -> tuple[tuple[str, str] | None, str]:
    """kayit: işteki {"soz": kayıtta söylenen söz, "ses": sesin kimliği}. ((ses dosyası, söz) ya da None, notlara yazılacak uyarı)."""
    soz = str(kayit.get("soz") or "").strip() if isinstance(kayit, dict) else ""
    if not soz:
        return None, ""
    kimlik = urllib.parse.quote(str(kayit.get("ses") or ""), safe="")
    ses, neden = bottan_al(f"sesim?ses={kimlik}" if kimlik else "sesim", "kayit")      # ogg, mp3, m4a ya da wav: ffmpeg içeriğinden tanır
    return ((ses, soz), "") if ses else (None, f"UYARI: klonlanan sesin kaydı bottan alınamadı, hazır anlatıcı okudu ({neden})"[:300])


def sil(kendi_ses: tuple[str, str] | None) -> None:
    if kendi_ses:
        klasoru_sil(kendi_ses[0])
