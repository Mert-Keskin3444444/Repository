#!/usr/bin/env python3
"""
İnsansı hareket önayarları — Wan2.1 / Wan2.2 için.

Wan'ın yapay/robotik ürettiği insan hareketlerini (yürüyüş, dans, mimik, konuşma vb.)
gerçekçi kılmak için somut, fizik tabanlı prompt tokenları sağlar.

Temel sorunlar ve çözümler:
  - Robotik yürüyüş   → ağırlık transferi + kalça salınımı + dirsek bükülmesi token'ları
  - Donuk yüz         → mikro-mimik + göz kırpma + kaş hareketi token'ları
  - Katı eller        → parmak doğallığı + el bileği yumuşaklığı token'ları
  - Ritmik olmayan dans → vuruş senkronizasyonu + ritim momentum token'ları
  - Nefessiz duruş    → göğüs kalkma + omuz mikro-hareketi token'ları

Kullanım:
    from human_motion import apply_human_motion, INSANSI_ONAYARLAR

    # Tek önayar uygula
    gelismis, neg = apply_human_motion("A woman in a park", "dogal_yuruyus")

    # Birden fazla katman ekle
    gelismis = apply_body_layer(prompt, "nefes")
    gelismis = apply_body_layer(gelismis, "el_dogalligi")

    # CLI
    python human_motion.py --preset dogal_yuruyus --prompt "A woman walks"
    python human_motion.py --list
"""
import argparse
import json

# ---------------------------------------------------------------------------
# Vücut katmanı token'ları — tek tek eklenebilir
# ---------------------------------------------------------------------------
VUCUT_KATLARI: dict[str, str] = {
    # Nefes / canlılık
    "nefes":
        "the chest subtly rises and falls with natural breathing rhythm, "
        "the shoulders make tiny micro-movements with each breath",

    # Göz ve yüz canlılığı
    "goz_kiprisi":
        "the eyes blink naturally at irregular intervals of 3-6 seconds, "
        "the eyelids have natural weight and move with realistic muscle tension",

    "mikro_mimik":
        "subtle micro-expressions play across the face — tiny muscle twitches "
        "around the eyes, slight lip corner movements, natural skin fold dynamics",

    "bakis_dogal":
        "the gaze moves with natural saccadic eye movements, "
        "briefly glancing around before returning focus, pupils subtly adjust",

    # El ve parmak doğallığı
    "el_dogalligi":
        "the fingers rest in a relaxed natural curve, not fully extended or clenched, "
        "the wrists carry a slight natural droop, hands sway with arm movement",

    "parmak_hareket":
        "fingers move with natural independent micro-tremor, "
        "subtle weight shifts through the palm, nails catch light naturally",

    # Yürüyüş fiziği
    "agirlik_transferi":
        "each step transfers body weight smoothly from heel to toe, "
        "the hip rises and falls 2-3 cm with every stride, "
        "the spine has a slight natural lateral sway",

    "kol_sallanimi":
        "the arms swing in natural opposition to the legs, "
        "elbows slightly bent, the swing has natural arc and pendulum momentum",

    "omuz_ziplama":
        "the shoulders bob gently with each footfall, "
        "the collar bones shift slightly, natural muscle engagement visible in the neck",

    # Dans fiziği
    "ritim_momentum":
        "the movement is driven from the core and pelvis outward, "
        "momentum carries through limbs with natural follow-through and settle",

    "dans_akcani":
        "sharp accents land precisely on the beat with crisp muscle engagement, "
        "then flow into smooth sustained motion between beats",

    "kalca_salinimi":
        "the hips lead the movement with a figure-eight path, "
        "weight shifts produce a natural rhythmic hip sway of 5-8 cm",

    # Duruş ve denge
    "dengeli_duruş":
        "the body maintains dynamic balance with micro-corrections at the ankles, "
        "the knees are never fully locked, maintaining living posture",

    "omurga_hareket":
        "the spine moves as a connected chain, "
        "chest leads turns, pelvis follows with a beat of delay, natural spinal twist",

    # Saç ve kıyafet fiziği
    "sac_fizigi":
        "strands of hair move with the head's motion and any air current, "
        "individual locks have independent secondary motion with natural settle",

    "kiyafet_fizigi":
        "fabric drapes and flows with body movement, "
        "cloth folds update realistically with each pose change, natural fabric weight",
}

# ---------------------------------------------------------------------------
# İnsansı hareket önayarları
# ---------------------------------------------------------------------------
INSANSI_ONAYARLAR: dict[str, dict] = {

    "dogal_yuruyus": {
        "aciklama": "Gerçekçi yürüyüş — sokak, park, iç mekan için",
        "hareket":
            "Walking at a natural relaxed pace, weight shifts smoothly from "
            "heel to toe on each step. The hips sway 3-4 cm side to side with "
            "each stride. Arms swing in gentle natural opposition, elbows "
            "slightly bent. The head bobs imperceptibly. Footfalls have "
            "realistic weight and ground contact timing.",
        "beden_katlari": ["agirlik_transferi", "kol_sallanimi", "nefes", "goz_kiprisi"],
        "stil": "medium full shot to capture full-body gait, natural ambient lighting",
        "neg_ek":
            "robotic walk, stiff legs, locked knees, arms not swinging, "
            "marching gait, sliding feet, no heel contact, moonwalk",
    },

    "model_yuruyusu": {
        "aciklama": "Moda/podyum yürüyüşü — katwalk, fotoğraf çekimi için",
        "hareket":
            "A deliberate runway model walk: each foot placed directly in front "
            "of the other along an invisible line, hips rolling in a confident "
            "figure-eight sway of 6-8 cm. The shoulders stay level and relaxed, "
            "arms swing minimally with wrists loose. Head held high, chin level, "
            "gaze forward with quiet intensity. Each step lands with controlled "
            "heel strike, weight rolling forward through the arch.",
        "beden_katlari": ["kalca_salinimi", "el_dogalligi", "mikro_mimik", "kiyafet_fizigi"],
        "stil": "tracking shot alongside at hip level, studio or dramatic lighting",
        "neg_ek":
            "normal casual walk, stiff hips, locked arms, hunched shoulders, "
            "looking down, shuffling feet, uneven stride",
    },

    "spor_kosu": {
        "aciklama": "Atletik koşu — spor, maraton, sprint için",
        "hareket":
            "Running with athletic biomechanics: knees drive upward to hip height, "
            "feet strike midfoot under the center of mass. Arms pump in strong "
            "opposition, elbows at 90 degrees, hands loose. The torso leans "
            "forward 5-10 degrees, core engaged. Stride is long and powerful. "
            "Hair and clothing trail with the motion's airflow. Breathing effort "
            "visible in the facial expression and chest movement.",
        "beden_katlari": ["agirlik_transferi", "kol_sallanimi", "nefes", "sac_fizigi"],
        "stil": "tracking shot at same speed, low angle to emphasize power",
        "neg_ek":
            "slow jogging, stiff arms, upright posture, shuffling steps, "
            "no arm movement, mincing steps, tiptoeing",
    },

    "dans_serbest": {
        "aciklama": "Serbest dans — klüp, sokak, parti için",
        "hareket":
            "Freestyle social dancing driven from the hips and core. The pelvis "
            "leads each movement, limbs follow with natural delay and flow. "
            "Weight shifts fluidly between feet in time with an implied beat. "
            "Arms move expressively but relaxed, wrists loose. Head and shoulders "
            "join the groove with subtle rhythmic nods. The whole body is loose, "
            "warm, and joyful in its movement.",
        "beden_katlari": ["kalca_salinimi", "ritim_momentum", "el_dogalligi", "mikro_mimik"],
        "stil": "medium shot, colorful or club lighting, slight shallow depth of field",
        "neg_ek":
            "robotic mechanical dance, stiff limbs, no hip movement, "
            "marching in place, flailing arms, no rhythm, synchronized robot motion",
    },

    "dans_hip_hop": {
        "aciklama": "Hip-hop dans — sokak dansı, breakdance stilleri için",
        "hareket":
            "Hip-hop street dance with sharp rhythmic isolations. The chest pops "
            "and locks with crisp muscle isolations on each beat. Arms hit angular "
            "positions with snap and attitude. The knees bend and bounce, absorbing "
            "and projecting energy. Weight shifts low and grounded. Head follows "
            "the movement with confident attitude. Steps are precise and intentional "
            "with strong rhythmic connection to the beat.",
        "beden_katlari": ["dans_akcani", "ritim_momentum", "omurga_hareket", "kiyafet_fizigi"],
        "stil": "low angle medium shot, urban environment, dramatic lighting",
        "neg_ek":
            "ballet, ballroom, stiff upper body, no isolation, weak arm energy, "
            "no rhythm, tiptoeing, floating movement",
    },

    "dans_latin": {
        "aciklama": "Latin dans — salsa, bachata, samba için",
        "hareket":
            "Latin dance with sensual hip-driven movement. The hips trace a "
            "natural figure-eight on every two-beat cycle, 8-10 cm of lateral "
            "displacement. The ribcage moves independently of the hips creating "
            "body wave isolation. Footwork is precise: ball-flat weight transfer "
            "on each step. Arms are open, expressive, with elegant frame and "
            "relaxed finger styling. The upper body spirals and counter-rotates "
            "against the lower body.",
        "beden_katlari": ["kalca_salinimi", "dans_akcani", "omurga_hareket", "kiyafet_fizigi"],
        "stil": "medium full body shot, warm ballroom or club lighting",
        "neg_ek":
            "stiff hips, locked torso, no isolation, hip-hop style, "
            "no arm styling, rigid frame",
    },

    "dans_bale": {
        "aciklama": "Bale / zarif dans — klasik, çağdaş dans için",
        "hareket":
            "Classical ballet movement with precise, controlled elegance. "
            "Turnout from the hip socket creates open leg positions. The arms "
            "move through port de bras in soft arcs, wrists leading with delicate "
            "curves, fingers softly shaped. The spine is lifted and elongated. "
            "Each movement flows through the full body without breaking the "
            "continuous line. Transitions are smooth and unhurried, with musical "
            "phrasing. The face maintains serene expression with lifted gaze.",
        "beden_katlari": ["dengeli_duruş", "el_dogalligi", "mikro_mimik", "omurga_hareket"],
        "stil": "full shot, clean studio lighting or stage lighting with soft fill",
        "neg_ek":
            "slouching, bent wrists, stiff arms, street dance style, "
            "flat feet, no turnout, jerky transitions",
    },

    "konusma_anlatim": {
        "aciklama": "Konuşma / anlatım — röportaj, vlog, monolog için",
        "hareket":
            "Speaking with natural conversational body language. The head tilts "
            "slightly to punctuate points, eyebrows rise and furrow to emphasize "
            "meaning. The lips, jaw, and cheeks move with realistic speech muscle "
            "dynamics. Eyes maintain focus with natural saccadic movements and "
            "occasional blinks. Hands gesture naturally and expressively — open "
            "palm, pointing, shaping ideas in the air. The torso leans slightly "
            "forward for emphasis, back for reflection.",
        "beden_katlari": ["goz_kiprisi", "mikro_mimik", "el_dogalligi", "nefes", "bakis_dogal"],
        "stil": "medium close-up, natural window light or soft studio lighting",
        "neg_ek":
            "frozen face, no lip movement, stiff arms at sides, "
            "no head movement, blank expression, mannequin stillness, "
            "talking without mouth moving",
    },

    "duygu_mutlu": {
        "aciklama": "Mutlu / neşeli mimikler — gülen, sevinçli ifade",
        "hareket":
            "A genuine smile that starts in the eyes — the orbicularis oculi "
            "muscles engage first, creating crow's feet wrinkles. The zygomatic "
            "major pulls the lip corners up and back, cheeks rise and round. "
            "The whole face is animated: eyebrows lift slightly, eyes narrow "
            "in authentic Duchenne expression. Soft laughter makes the shoulders "
            "bounce gently and the head tilt back slightly. The warmth radiates "
            "through natural facial muscle dynamics.",
        "beden_katlari": ["goz_kiprisi", "mikro_mimik", "nefes", "omuz_ziplama"],
        "stil": "medium close-up or close-up, warm soft lighting to show skin texture",
        "neg_ek":
            "frozen smile, plastic expression, dead eyes, unmoving cheeks, "
            "stiff lips, mannequin face, uncanny valley smile",
    },

    "duygu_dusunceli": {
        "aciklama": "Düşünceli / melankolik mimikler — iç dünya, sessiz an",
        "hareket":
            "A quiet, pensive expression with subtle internal life. The gaze "
            "drifts slightly unfocused as if looking inward, then refocuses. "
            "A micro-furrow between the brows comes and goes. The lips press "
            "lightly together then part slightly with a barely audible exhale. "
            "The jaw is relaxed, throat works in a small swallow. Eyelids are "
            "heavy with thought. The head makes tiny involuntary micro-movements "
            "as thoughts pass. The face is still but not empty — it breathes.",
        "beden_katlari": ["goz_kiprisi", "mikro_mimik", "nefes", "bakis_dogal"],
        "stil": "close-up, moody directional light with deep shadows",
        "neg_ek":
            "blank expression, wide staring eyes, no blinking, "
            "mannequin stillness, happy expression, overly dramatic",
    },

    "gundelik_hareket": {
        "aciklama": "Gündelik sıradan hareketler — oturma, bekleme, bakma",
        "hareket":
            "Casual resting posture with natural everyday micro-movements: "
            "slight weight shifts every few seconds, a subtle scratch of the "
            "nose, fingers tap idly, eyes scan the environment with natural "
            "curiosity. The posture is relaxed and unstudied — a slight slouch, "
            "one hip higher than the other. The person exists in the frame with "
            "unconscious natural life, not posed stillness.",
        "beden_katlari": ["nefes", "goz_kiprisi", "mikro_mimik", "el_dogalligi", "dengeli_duruş"],
        "stil": "medium or wide shot, natural ambient lighting, candid documentary feel",
        "neg_ek":
            "posed stance, frozen position, rigid symmetry, "
            "military posture, stiff arms at sides, staring at camera without blinking",
    },

    "spor_dövüs": {
        "aciklama": "Dövüş sanatları / aksiyon — boks, karate, kavga için",
        "hareket":
            "Martial arts movement with explosive power and controlled precision. "
            "Strikes originate from the core and hip rotation, transferring force "
            "through a kinetic chain. The pivot foot drives rotation, the striking "
            "limb accelerates through the target with snap and retraction. Guard "
            "position maintained between attacks. Footwork is light and responsive "
            "— weight stays on the balls of the feet. Exertion visible in breathing, "
            "facial tension, and sweat dynamics.",
        "beden_katlari": ["agirlik_transferi", "omurga_hareket", "nefes", "kiyafet_fizigi"],
        "stil": "medium shot, low angle, dramatic lighting with deep shadows",
        "neg_ek":
            "slow and weak movements, no pivot, rigid torso, "
            "cartoonish exaggeration, floating without ground contact",
    },
}

# ---------------------------------------------------------------------------
# Temel insansı kalite token'ları — her önayara eklenir
# ---------------------------------------------------------------------------
INSANSI_KALITE = (
    "realistic human biomechanics, natural weight and gravity, "
    "secondary motion in hair and clothing, genuine emotion in the face"
)


# ---------------------------------------------------------------------------
# Yardımcı fonksiyonlar
# ---------------------------------------------------------------------------

def apply_body_layer(prompt: str, layer_key: str) -> str:
    """Prompta tek bir vücut katmanı ekler."""
    token = VUCUT_KATLARI.get(layer_key)
    if not token:
        return prompt
    return f"{prompt}. {token}"


def apply_human_motion(
    prompt: str,
    preset_name: str,
    quality_boost: bool = True,
) -> tuple[str, str]:
    """Prompta insansı hareket önayarı uygular.

    Returns:
        (geliştirilmiş_prompt, negatif_ek)
    """
    if preset_name not in INSANSI_ONAYARLAR:
        raise ValueError(
            f"Bilinmeyen önayar: '{preset_name}'. "
            f"Geçerli önayarlar: {list(INSANSI_ONAYARLAR.keys())}"
        )
    pr = INSANSI_ONAYARLAR[preset_name]
    parcalar = [prompt, pr["hareket"]]

    for katman in pr.get("beden_katlari", []):
        token = VUCUT_KATLARI.get(katman, "")
        if token:
            parcalar.append(token)

    stil = pr.get("stil", "")
    if stil:
        parcalar.append(stil)
    if quality_boost:
        parcalar.append(INSANSI_KALITE)

    gelismis = ". ".join(p.strip().rstrip(".") for p in parcalar if p)
    return gelismis, pr.get("neg_ek", "")


def list_presets() -> list[dict]:
    return [
        {"isim": k, "aciklama": v["aciklama"]}
        for k, v in INSANSI_ONAYARLAR.items()
    ]


def list_layers() -> list[dict]:
    return [{"isim": k, "token": v} for k, v in VUCUT_KATLARI.items()]


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main():
    p = argparse.ArgumentParser(
        description="Wan için insansı hareket önayarı uygulayıcı",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--prompt", default="")
    p.add_argument(
        "--preset", default="",
        choices=list(INSANSI_ONAYARLAR.keys()),
        help="İnsansı hareket önayarı",
    )
    p.add_argument(
        "--layer", default="",
        choices=list(VUCUT_KATLARI.keys()),
        help="Tek vücut katmanı ekle",
    )
    p.add_argument("--list", action="store_true")
    p.add_argument("--list-layers", action="store_true")
    p.add_argument("--json", action="store_true")
    a = p.parse_args()

    if a.list:
        onayarlar = list_presets()
        if a.json:
            print(json.dumps(onayarlar, ensure_ascii=False, indent=2))
        else:
            print("İnsansı hareket önayarları:")
            for pr in onayarlar:
                print(f"  {pr['isim']:22s}  {pr['aciklama']}")
        return

    if a.list_layers:
        katmanlar = list_layers()
        if a.json:
            print(json.dumps(katmanlar, ensure_ascii=False, indent=2))
        else:
            print("Vücut katmanları:")
            for k in katmanlar:
                print(f"  {k['isim']:20s}  {k['token'][:80]}…")
        return

    if not a.prompt:
        p.error("--prompt gerekli")

    if a.preset:
        gelismis, neg_ek = apply_human_motion(a.prompt, a.preset)
    elif a.layer:
        gelismis = apply_body_layer(a.prompt, a.layer)
        neg_ek = ""
    else:
        p.error("--preset veya --layer belirtilmeli")

    if a.json:
        print(json.dumps({"prompt": gelismis, "neg_ek": neg_ek}, ensure_ascii=False, indent=2))
    else:
        print(f"[+] Geliştirilmiş prompt:\n{gelismis}")
        if neg_ek:
            print(f"\n[+] Negatif ek:\n{neg_ek}")


if __name__ == "__main__":
    main()
