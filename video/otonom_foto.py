"""Fotoğraftan film: Mert'in bota gönderdiği evcil hayvan, oyuncak, eşya ya da çizim filmin kahramanı olur (video/telegram/foto.js).

Fotoğraf podun geçici klasörüne iner, ortak ana görsel ona bakılarak çizilir (otonom_kareler --foto) ve iş bitse de düşse de silinir. Alınamazsa
video düşmez: kahraman, bottaki yapay zekânın fotoğrafa bakıp yazdığı tariften çizilir ve nedeni videonun notlarına yazılır.
"""
from __future__ import annotations

import urllib.parse

from otonom_sesim import bottan_al, klasoru_sil as sil  # noqa: F401  (sil: daemon kullanır)

RESIM = (b"\xff\xd8\xff", b"\x89PNG", b"RIFF")


def foto_al(foto) -> tuple[str, str]:
    """foto: işteki {"dosya": Telegram'ın dosya kimliği}. (resmin yolu ya da "", notlara yazılacak uyarı)."""
    kimlik = str(foto.get("dosya") or "") if isinstance(foto, dict) else ""
    if not kimlik:
        return "", ""
    yol, neden = bottan_al(f"foto?dosya={urllib.parse.quote(kimlik, safe='')}", "kahraman.jpg")
    if yol:
        with open(yol, "rb") as f:
            if f.read(4).startswith(RESIM):
                return yol, ""
        sil(yol)
        neden = "gelen dosya resim değil"
    return "", f"UYARI: kahramanın fotoğrafı bottan alınamadı, kahraman yazılı tarifinden çizildi ({neden})"[:300]
