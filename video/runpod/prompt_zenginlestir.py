#!/usr/bin/env python3
"""
Prompt zenginleştirici — Seedance benzeri sinematik kalite için
metin promptu sahne tipine göre otomatik genişletir.

  python prompt_zenginlestir.py "A person walking in the rain"

Programatik:
  from prompt_zenginlestir import zenginlestir
  enriched = zenginlestir("A cat sitting on a windowsill")
"""
import argparse
import re

# ---------------------------------------------------------------------------
# Sahne tipi → anahtar kelimeler
# ---------------------------------------------------------------------------

_SAHNE_TIPLERI = {
    "portrait": [
        "person", "man", "woman", "girl", "boy", "child", "people", "face",
        "actor", "model", "figure", "human", "lady", "gentleman", "portrait",
        "close-up", "closeup", "selfie", "couple", "duo",
    ],
    "landscape": [
        "mountain", "mountains", "forest", "field", "meadow", "valley",
        "sky", "cloud", "clouds", "sunset", "sunrise", "dawn", "dusk",
        "sea", "ocean", "lake", "river", "beach", "desert", "glacier",
        "nature", "wilderness", "countryside", "horizon", "vista", "scenery",
    ],
    "urban": [
        "city", "street", "building", "skyscraper", "downtown", "urban",
        "road", "traffic", "market", "alley", "avenue", "bridge", "station",
        "tokyo", "paris", "london", "new york", "istanbul", "neon", "mall",
    ],
    "action": [
        "running", "jumping", "fighting", "dancing", "flying", "falling",
        "racing", "chasing", "sport", "sports", "battle", "explosion",
        "car", "motorcycle", "bike", "vehicle", "train", "plane",
        "fast", "quick", "speed", "swift",
    ],
    "interior": [
        "room", "office", "kitchen", "bedroom", "living room", "restaurant",
        "cafe", "hall", "corridor", "library", "museum", "studio",
        "indoor", "inside", "interior", "home", "house", "apartment",
    ],
    "nature_animal": [
        "animal", "bird", "fish", "dog", "cat", "horse", "wolf", "lion",
        "tiger", "bear", "deer", "rabbit", "eagle", "fox", "whale",
        "wildlife", "creature", "pet", "wild",
    ],
    "fantasy": [
        "dragon", "magic", "fantasy", "mythical", "creature", "wizard",
        "sword", "castle", "enchanted", "mystical", "ethereal", "supernatural",
        "glowing", "crystals", "ancient ruins", "portal", "spell",
    ],
    "sci_fi": [
        "robot", "spaceship", "alien", "futuristic", "sci-fi", "science fiction",
        "cyberpunk", "android", "laser", "space", "galaxy", "planet",
        "station", "hologram", "neon city", "dystopian",
    ],
}

# ---------------------------------------------------------------------------
# Sahne tipi → ek tokenlar
# ---------------------------------------------------------------------------

_KAMERA_TOKENLAR = {
    "portrait": "smooth dolly push-in, shallow depth of field, natural bokeh, 85mm lens",
    "landscape": "slow aerial drift, wide angle lens, panoramic establishing shot, deep focus",
    "urban": "smooth tracking shot, medium lens, street-level perspective",
    "action": "dynamic tracking shot, motion blur on fast elements, action photography",
    "interior": "smooth handheld movement, ambient lighting, cozy depth of field",
    "nature_animal": "steady telephoto lens, wildlife photography framing, natural movement",
    "fantasy": "sweeping cinematic camera, dramatic angles, magical atmosphere",
    "sci_fi": "futuristic camera movement, wide-angle establishing, neon reflections",
    "default": "smooth cinematic camera movement, natural depth of field",
}

_ISIK_TOKENLAR = {
    "portrait": "golden hour warm lighting, natural skin tones, soft diffused light",
    "landscape": "golden hour atmospheric light, volumetric sunrays, natural color palette",
    "urban": "golden hour reflections, mixed natural and artificial lighting",
    "action": "dynamic lighting, high contrast, sharp shadows",
    "interior": "warm ambient interior lighting, soft shadows, cozy atmosphere",
    "nature_animal": "natural dappled sunlight, golden hour warmth",
    "fantasy": "ethereal ambient glow, magical lighting effects",
    "sci_fi": "neon and holographic lighting, cool blue-purple palette",
    "default": "cinematic natural lighting, balanced exposure",
}

_KALITE_TOKENLAR = (
    "photorealistic, 8K resolution, ultra-detailed, sharp focus, "
    "smooth motion, temporally consistent, professional cinematography"
)

# Sahne tipine göre hareket / tempo tokenları
_HAREKET_TOKENLAR = {
    "portrait": "subtle natural movement, breathing, gentle expressions",
    "landscape": "slow gentle motion, clouds drifting, natural wind",
    "urban": "realistic pedestrian flow, ambient city motion",
    "action": "fluid fast motion, physically accurate movement",
    "interior": "subtle ambient movement, natural indoor atmosphere",
    "nature_animal": "natural animal behavior, organic fluid motion",
    "fantasy": "graceful magical motion, particle effects drifting",
    "sci_fi": "mechanical precision movement, holographic flicker",
    "default": "smooth natural motion, realistic physics",
}


def _tespit_sahne(prompt: str) -> str:
    """Prompt içindeki anahtar kelimelere göre sahne tipini belirler."""
    low = prompt.lower()
    scores = {t: 0 for t in _SAHNE_TIPLERI}
    for tip, keywords in _SAHNE_TIPLERI.items():
        for kw in keywords:
            if re.search(r"\b" + re.escape(kw) + r"\b", low):
                scores[tip] += 1
    best = max(scores, key=scores.get)
    if scores[best] == 0:
        return "default"
    # portrait eşitlik durumunda tercih edilir (kişi çoğunlukla ana öge)
    if scores.get("portrait", 0) > 0:
        return "portrait"
    return best


def zenginlestir(
    prompt: str,
    sahne_tipi: str = None,
    kalite_tokenlar: bool = True,
    kamera: bool = True,
    isik: bool = True,
    hareket: bool = True,
    max_uzunluk: int = 350,
) -> str:
    """
    Promptu sahne tipine göre zenginleştirir.

    Args:
        prompt:        Orijinal metin
        sahne_tipi:    Sahne tipi (None = otomatik tespit)
        kalite_tokenlar: Genel kalite tokenları ekle
        kamera:        Kamera hareketi tokenları ekle
        isik:          Işık tokenları ekle
        hareket:       Hareket tokenları ekle
        max_uzunluk:   Maksimum prompt uzunluğu (karakter)

    Returns:
        Zenginleştirilmiş prompt metni
    """
    prompt = prompt.strip().rstrip(",").rstrip()

    # Zaten yeterince uzun/detaylıysa minimal ekleme yap
    if len(prompt) > 200:
        kalite_tokenlar = False
        isik = False

    sahne = sahne_tipi or _tespit_sahne(prompt)
    if sahne == "default" and sahne_tipi is None:
        sahne = "default"

    ekler = []

    if kamera:
        ekler.append(_KAMERA_TOKENLAR.get(sahne, _KAMERA_TOKENLAR["default"]))
    if isik:
        ekler.append(_ISIK_TOKENLAR.get(sahne, _ISIK_TOKENLAR["default"]))
    if hareket:
        ekler.append(_HAREKET_TOKENLAR.get(sahne, _HAREKET_TOKENLAR["default"]))
    if kalite_tokenlar:
        ekler.append(_KALITE_TOKENLAR)

    zengin = prompt
    for ek in ekler:
        candidate = zengin + ", " + ek
        if len(candidate) > max_uzunluk:
            break
        zengin = candidate

    return zengin


def main():
    p = argparse.ArgumentParser(description="Prompt zenginleştirici")
    p.add_argument("prompt", help="Zenginleştirilecek prompt")
    p.add_argument("--sahne", default=None,
                   choices=list(_SAHNE_TIPLERI.keys()) + ["default"],
                   help="Sahne tipi (varsayılan: otomatik)")
    p.add_argument("--kisa", action="store_true",
                   help="Yalnızca kalite tokenları ekle (kamera/ışık yok)")
    a = p.parse_args()

    zengin = zenginlestir(
        a.prompt,
        sahne_tipi=a.sahne,
        kamera=not a.kisa,
        isik=not a.kisa,
        hareket=not a.kisa,
    )
    print(zengin)
    print(f"\n[i] Orijinal: {len(a.prompt)} karakter  Zenginleştirilmiş: {len(zengin)} karakter")
    print(f"[i] Sahne tipi: {_tespit_sahne(a.prompt)}")


if __name__ == "__main__":
    main()
