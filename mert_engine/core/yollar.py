"""Yardımcı betiklerin konumu.

Depoda betikler video/ ve video/runpod/ altındadır. Pod'da ise mert_engine
/root/mert_engine'e indirilir (sunucu_baslat.sh) ve betikler /workspace/video/
altında durur (/workspace/video/runpod -> /workspace/video sembolik bağı).
İkisini de bulmak için adaylar sırayla denenir.
"""

import os

_PAKET_KOKU = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
_WORKSPACE_VIDEO = os.environ.get("MERT_VIDEO_DIR", "/workspace/video")


def betik_yolu(*goreli: str) -> str:
    """goreli: depo köküne göre yol parçaları, örn. ("video", "runpod", "hd60.py").
    Var olan ilk adayı döndürür; hiçbiri yoksa depo yolunu döndürür (hata mesajı için)."""
    depo = os.path.join(_PAKET_KOKU, *goreli)
    adaylar = [depo]
    # Pod düzeni: video/X ve video/runpod/X ikisi de /workspace/video/X'e düşer
    if goreli and goreli[0] == "video":
        adaylar.append(os.path.join(_WORKSPACE_VIDEO, *goreli[1:]))
        adaylar.append(os.path.join(_WORKSPACE_VIDEO, goreli[-1]))
    for a in adaylar:
        if os.path.exists(a):
            return a
    return depo
