#!/usr/bin/env python3
"""
Hareket odaklı prompt önayarları — Wan2.1 / Wan2.2 video üretimi için.

Şunu sağlar:
  • KAMERA_HAREKETLERI: kamera hareketi token'ı sözlüğü (kısa anahtar → Wan prompt metni)
  • ONAYARLAR: kamera + hareket yoğunluğu + stil + negatif ek içeren hazır kombinasyonlar
  • apply_motion_preset(prompt, preset_name) → (geliştirilmiş prompt, negatif ek)
  • apply_camera(prompt, camera_key) → kamera hareketi eklenmiş prompt

generate.py entegrasyonu örneği (--motion-preset flag eklendiğinde):

    from motion_preset import apply_motion_preset
    if args.motion_preset:
        args.prompt, neg_ek = apply_motion_preset(args.prompt, args.motion_preset)
        if neg_ek:
            args.negative = (args.negative + ", " + neg_ek) if args.negative else neg_ek

Bağımsız CLI kullanımı:
    python motion_preset.py --preset slow_cinematic --prompt "A fox running in snow"
    python motion_preset.py --preset dynamic_action  --prompt "A racing car on a track"
    python motion_preset.py --list
    python motion_preset.py --list-cameras
"""
import argparse
import json

# ---------------------------------------------------------------------------
# Kamera hareketi token'ları
# Wan2.1/2.2'nin anlayacağı biçimde, standart sinema terminolojisiyle.
# ---------------------------------------------------------------------------
KAMERA_HAREKETLERI: dict[str, str] = {
    # İleri-geri hareket
    "dolly_in":    "The camera slowly dollies in toward the subject",
    "dolly_out":   "The camera slowly dollies back, pulling away from the subject",
    "zoom_in":     "The camera slowly zooms in with telephoto compression",
    "zoom_out":    "The camera slowly zooms out, widening the frame",
    # Yatay kaydırma
    "pan_left":    "The camera smoothly pans left across the scene",
    "pan_right":   "The camera smoothly pans right across the scene",
    # Dikey yatırma
    "tilt_up":     "The camera slowly tilts upward, revealing the sky",
    "tilt_down":   "The camera slowly tilts downward",
    # Takip hareketleri
    "tracking":    "The camera tracks smoothly alongside the subject at the same pace",
    "follow":      "The camera follows closely behind the subject",
    # Özel çekimler
    "orbit":       "The camera slowly orbits around the subject in a smooth arc",
    "crane_up":    "The camera rises on a crane shot, revealing the wider scene",
    "aerial":      "The drone camera flies slowly forward and gently tilts down",
    "static":      "Fixed camera on a tripod, the frame stays perfectly still",
    "handheld":    "Handheld camera with subtle natural movement",
    "pov":         "Handheld first-person camera with gentle natural sway",
}

# ---------------------------------------------------------------------------
# Hareket önayarları
# Her önayar: kamera + hareket yoğunluğu + stil notu + negatif ek
# ---------------------------------------------------------------------------
ONAYARLAR: dict[str, dict] = {
    "slow_cinematic": {
        "kamera":  "dolly_in",
        "hareket": "The motion is slow, deliberate and elegantly timed with cinematic weight",
        "stil":    "shallow depth of field, anamorphic lens flare, dramatic golden-hour lighting",
        "neg_ek":  "fast movement, shaky camera, jerky motion, stuttering frames",
        "aciklama": "Yavaş sinematik dolgu — sahneler, portreler ve duygusal anlar için ideal",
    },
    "dynamic_action": {
        "kamera":  "tracking",
        "hareket": "Dynamic fast-paced movement with high energy and sharp motion blur on fast elements",
        "stil":    "dramatic low angle, wide lens distortion, high contrast",
        "neg_ek":  "slow motion, static composition, boring framing, stiff movement",
        "aciklama": "Aksiyon çekimi — spor, koşu, kavga, hızlı araç sahneleri için",
    },
    "smooth_tracking": {
        "kamera":  "tracking",
        "hareket": "Steady fluid motion at a consistent pace, Steadicam-quality smooth camera work",
        "stil":    "natural lighting, wide aperture, professional cinematography",
        "neg_ek":  "jerky motion, camera shake, stuttering, abrupt direction changes",
        "aciklama": "Pürüzsüz takip — yürüyen veya hareket eden karakterler için",
    },
    "aerial_cinematic": {
        "kamera":  "aerial",
        "hareket": "Sweeping majestic movement with slow wide arcs, the landscape unfolds below",
        "stil":    "ultra-wide angle lens, expansive landscape, natural light, epic scale",
        "neg_ek":  "ground level, close-up shot, cramped framing, static view",
        "aciklama": "Hava çekimi — geniş manzaralar, şehirler ve coğrafya sahneleri için",
    },
    "intimate_closeup": {
        "kamera":  "dolly_in",
        "hareket": "Subtle gentle micro-movements with natural breathing rhythm and soft texture detail",
        "stil":    "extreme close-up, soft bokeh, warm tones, 85mm lens, shallow depth of field",
        "neg_ek":  "wide shot, fast movement, action, harsh lighting",
        "aciklama": "Yakın plan — duygu, detay ve yüz çekimleri için",
    },
    "nature_documentary": {
        "kamera":  "static",
        "hareket": "Natural organic movement with realistic animal physics, wind through foliage",
        "stil":    "natural sunlight, wide depth of field, BBC Earth quality, lush environment",
        "neg_ek":  "artificial lighting, studio backdrop, synthetic movement, human-made objects",
        "aciklama": "Doğa belgeseli — hayvanlar, bitkiler ve doğa sahneleri için",
    },
    "orbit_reveal": {
        "kamera":  "orbit",
        "hareket": "Smooth continuous orbital motion, the subject revealed from all angles",
        "stil":    "clean neutral background, studio-quality lighting, product-shot precision",
        "neg_ek":  "jerky orbit, stopping mid-rotation, background clutter, harsh shadows",
        "aciklama": "Ürün tanıtımı veya nesne/karakter etrafında 360° çekim",
    },
    "slow_motion_detail": {
        "kamera":  "static",
        "hareket": "Ultra slow motion capturing intricate details, motion blur trails frozen in time",
        "stil":    "high shutter speed, fine texture detail, soft background blur",
        "neg_ek":  "fast motion, blurry details, low detail, overexposed highlights",
        "aciklama": "Ağır çekim — su, ateş, koşu ve patlama detayları için",
    },
    "handheld_vlog": {
        "kamera":  "handheld",
        "hareket": "Natural handheld motion with gentle sway, intimate and immediate feel",
        "stil":    "natural lighting, wide-angle lens, candid documentary style",
        "neg_ek":  "tripod locked, robotic movement, studio lighting, staged composition",
        "aciklama": "El kamerası — vlog, belgesel ve sokak sahneleri için",
    },
    "crane_reveal": {
        "kamera":  "crane_up",
        "hareket": "Stately upward crane movement, the full scene gradually revealed",
        "stil":    "wide-angle lens, natural ambient lighting, grand revealing composition",
        "neg_ek":  "downward tilt, static camera, low angle, tight framing",
        "aciklama": "Vinç çekimi — büyük sahneleri açılarak ortaya çıkarmak için",
    },
}

# Temel hareket kalite token'ları — her önayara eklenir (ayrıca kullanım için de hazır)
KALITE_TOKENLAR = "smooth motion, fluid movement, natural physics-based timing"


# ---------------------------------------------------------------------------
# Yardımcı fonksiyonlar
# ---------------------------------------------------------------------------

def apply_camera(prompt: str, camera_key: str) -> str:
    """Prompta kamera hareketi ekler. camera_key KAMERA_HAREKETLERI'nden biri olmalı."""
    kamera = KAMERA_HAREKETLERI.get(camera_key)
    if not kamera:
        return prompt
    return f"{prompt}. {kamera}"


def apply_motion_preset(
    prompt: str,
    preset_name: str,
    quality_boost: bool = True,
) -> tuple[str, str]:
    """Prompta hareket önayarı uygular.

    Returns:
        (geliştirilmiş_prompt, negatif_ek)
        negatif_ek boşsa kullanıcının negatif promptunu değiştirme.
    """
    if preset_name not in ONAYARLAR:
        raise ValueError(
            f"Bilinmeyen önayar: '{preset_name}'. Geçerli önayarlar: {list(ONAYARLAR.keys())}"
        )
    pr = ONAYARLAR[preset_name]
    kamera = KAMERA_HAREKETLERI.get(pr.get("kamera", ""), "")
    hareket = pr.get("hareket", "")
    stil = pr.get("stil", "")

    parcalar = [prompt]
    if kamera:
        parcalar.append(kamera)
    if hareket:
        parcalar.append(hareket)
    if stil:
        parcalar.append(stil)
    if quality_boost:
        parcalar.append(KALITE_TOKENLAR)

    return ". ".join(p.strip().rstrip(".") for p in parcalar if p), pr.get("neg_ek", "")


def list_presets() -> list[dict]:
    """Tüm önayarları açıklama ile listeler."""
    return [{"isim": k, "aciklama": v["aciklama"]} for k, v in ONAYARLAR.items()]


def list_cameras() -> list[dict]:
    """Tüm kamera hareketi token'larını listeler."""
    return [{"isim": k, "prompt": v} for k, v in KAMERA_HAREKETLERI.items()]


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    p = argparse.ArgumentParser(
        description="Wan için hareket odaklı prompt önayarı uygulayıcı",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--prompt", default="", help="Temel prompt")
    p.add_argument(
        "--preset",
        default="",
        choices=list(ONAYARLAR.keys()),
        help="Uygulanacak hareket önayarı",
    )
    p.add_argument("--camera", default="", choices=list(KAMERA_HAREKETLERI.keys()),
                   help="Yalnızca kamera hareketi ekle (--preset yerine)")
    p.add_argument("--list", action="store_true", help="Tüm önayarları listele")
    p.add_argument("--list-cameras", action="store_true", help="Tüm kamera hareketlerini listele")
    p.add_argument("--json", action="store_true", help="JSON çıktısı")
    a = p.parse_args()

    if a.list:
        onayarlar = list_presets()
        if a.json:
            print(json.dumps(onayarlar, ensure_ascii=False, indent=2))
        else:
            print("Hareket önayarları:")
            for pr in onayarlar:
                print(f"  {pr['isim']:22s}  {pr['aciklama']}")
        return

    if a.list_cameras:
        kameralar = list_cameras()
        if a.json:
            print(json.dumps(kameralar, ensure_ascii=False, indent=2))
        else:
            print("Kamera hareketleri:")
            for k in kameralar:
                print(f"  {k['isim']:15s}  {k['prompt']}")
        return

    if not a.prompt:
        p.error("--prompt gerekli (--list veya --list-cameras kullanılmıyorsa)")

    if a.preset:
        gelismis, neg_ek = apply_motion_preset(a.prompt, a.preset)
    elif a.camera:
        gelismis = apply_camera(a.prompt, a.camera)
        neg_ek = ""
    else:
        p.error("--preset veya --camera belirtilmeli")

    if a.json:
        print(json.dumps({"prompt": gelismis, "neg_ek": neg_ek}, ensure_ascii=False, indent=2))
    else:
        print(f"[+] Geliştirilmiş prompt:\n{gelismis}")
        if neg_ek:
            print(f"\n[+] Negatif ek:\n{neg_ek}")


if __name__ == "__main__":
    main()
