#!/usr/bin/env python3
"""
zincir.py — Çok Olayli Otomatik Plan Böler (Multi-Event Chain Planner)

Kullanım:
  from video.zincir import olaylari_bol, zincir_planla

  olaylar = olaylari_bol("önce yürüyordu sonra koşmaya başladı")
  # → [{"olay": 1, "fikir": "yürüyordu", "coklu": True},
  #    {"olay": 2, "fikir": "koşmaya başladı", "coklu": True}]

  plan = zincir_planla("önce yürüdü sonra durdu", gelistir_fn=v40_derle)
"""
import re
from typing import Callable, Optional

# Türkçe olay ayırıcı ifadeler
_AYIRICI = re.compile(
    r"\b(?:sonra|ardından|akabinde|devamında|daha sonra|ve ardından|sonrasında)\b",
    re.IGNORECASE | re.UNICODE,
)

# Numaralandırılmış olaylar: "1. X 2. Y" veya "1) X 2) Y"
_NUMARA = re.compile(r"\b\d+[.)]\s*", re.UNICODE)

# "önce ... sonra ..." kalıbı
_ONCE_SONRA = re.compile(
    r"\bönce\b(.+?)\bsonra\b(.+)",
    re.IGNORECASE | re.UNICODE | re.DOTALL,
)


def olaylari_bol(fikir: str, maks_olay: int = 6) -> list[dict]:
    """Çok olaylı fikri ayrı olaylara böl.

    Returns:
        list of {"olay": int (1-based), "fikir": str, "coklu": bool}
        Tekli fikir → [{"olay": 1, "fikir": fikir, "coklu": False}]
    """
    fikir = (fikir or "").strip()
    if not fikir:
        return [{"olay": 1, "fikir": "", "coklu": False}]

    parcalar: list[str] = []

    # 1. Numara kalıbı: "1. X 2. Y 3. Z"
    if _NUMARA.search(fikir):
        bolumler = _NUMARA.split(fikir)
        parcalar = [b.strip() for b in bolumler if b.strip()]

    # 2. "önce X sonra Y" kalıbı
    elif _ONCE_SONRA.search(fikir):
        m = _ONCE_SONRA.search(fikir)
        once_kisim = m.group(1).strip().rstrip(",")
        sonra_kisim = m.group(2).strip().rstrip(",")
        # sonra kısmında başka ayırıcı var mı?
        alt_parcalar = _AYIRICI.split(sonra_kisim)
        parcalar = [once_kisim] + [p.strip() for p in alt_parcalar if p.strip()]

    # 3. Genel ayırıcı ifadeler
    elif _AYIRICI.search(fikir):
        parcalar = [p.strip() for p in _AYIRICI.split(fikir) if p.strip()]

    # 4. Tekli olay
    else:
        return [{"olay": 1, "fikir": fikir, "coklu": False}]

    # Boş parçaları temizle ve sınırla
    parcalar = [p for p in parcalar if p][:maks_olay]

    if len(parcalar) <= 1:
        return [{"olay": 1, "fikir": fikir, "coklu": False}]

    return [
        {"olay": i + 1, "fikir": p, "coklu": True}
        for i, p in enumerate(parcalar)
    ]


def zincir_planla(
    fikir: str,
    gelistir_fn: Optional[Callable] = None,
    maks_olay: int = 6,
    **kwargs,
) -> list[dict]:
    """Çok olaylı fikri böl ve her olay için prompt üret.

    Args:
        fikir: Türkçe çok olaylı fikir
        gelistir_fn: Her olay için çağrılacak fonksiyon (varsayılan: v40_derle)
        maks_olay: Maksimum olay sayısı
        **kwargs: gelistir_fn'e iletilecek ek argümanlar

    Returns:
        list of olay dicts, her birinde "prompt_sonuc" anahtarı eklenmiş
    """
    if gelistir_fn is None:
        from video.prompt_gelistir import v40_derle
        gelistir_fn = v40_derle

    olaylar = olaylari_bol(fikir, maks_olay=maks_olay)
    sonuclar = []

    for olay in olaylar:
        try:
            prompt_sonuc = gelistir_fn(olay["fikir"], **kwargs)
        except Exception as e:
            prompt_sonuc = {"hata": str(e), "fikir": olay["fikir"]}
        sonuclar.append({**olay, "prompt_sonuc": prompt_sonuc})

    return sonuclar


if __name__ == "__main__":
    import json

    ornek = "önce yavaşça yürüyordu sonra koşmaya başladı ardından durdu"
    print(f"Fikir: {ornek!r}\n")

    olaylar = olaylari_bol(ornek)
    print(f"Olay sayısı: {len(olaylar)}")
    for o in olaylar:
        print(f"  Olay {o['olay']}: {o['fikir']!r}")

    print("\nZincir plan:")
    plan = zincir_planla(ornek)
    for adim in plan:
        print(f"\n--- Olay {adim['olay']} ---")
        sonuc = adim["prompt_sonuc"]
        if "hata" not in sonuc:
            print(f"Genre: {sonuc.get('genre')} | Tür: {sonuc.get('tur')}")
            print(f"Kelime: {sonuc.get('kelime_sayisi')}")
            print(f"Prompt: {sonuc.get('prompt', '')[:120]}...")
