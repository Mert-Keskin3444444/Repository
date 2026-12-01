"""
Smart prompt parser — extracts three things from ONE prompt:
  1. visual_prompt : what to generate in the video
  2. speech_text   : what someone says / narration (Turkish)
  3. sfx_triggers  : list of sound-effect keywords to mix in

Turkish and English both understood. No GPU needed (pure regex + rules).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import List


@dataclass
class ParsedPrompt:
    visual_prompt: str
    speech_text: str
    sfx_triggers: List[str]
    raw: str


# ─── Narration / speech markers ─────────────────────────────────────────────
# Patterns that signal someone is speaking in the video.
_SPEECH_RE = re.compile(
    r'(?:'
    r'"([^"]+)"'                            # quoted speech
    r'|(?:diyor(?:lar)?|söyler?|der(?:ler)?|bağırır?|fısıldar?)[:\s]+"?([^,\.]+)"?'
    r'|(?:says?|shouts?|whispers?|tells?)[:\s]+"?([^,\.]+)"?'
    r')',
    re.IGNORECASE,
)

# ─── SFX keyword catalog ─────────────────────────────────────────────────────
# Maps Turkish AND English keywords to canonical SFX names.
# Canonical name must match a key in sfx.SFX_CATALOG.
SFX_KEYWORDS: dict[str, str] = {
    # Animals — Turkish
    "köpek": "dog_bark",
    "köpek havlaması": "dog_bark",
    "köpek sesi": "dog_bark",
    "havlama": "dog_bark",
    "kedi": "cat_meow",
    "miyavlama": "cat_meow",
    "at": "horse_neigh",
    "at kişnemesi": "horse_neigh",
    "kuş": "birds_chirping",
    "kuş sesi": "birds_chirping",
    "horoz": "rooster",
    "inek": "cow_moo",
    "kurbağa": "frog",
    "kurt": "wolf_howl",
    "kurt uluması": "wolf_howl",
    "aslan": "lion_roar",
    "aslan kükreyişi": "lion_roar",
    "arı": "bee_buzz",
    "cırcır böceği": "cricket",
    "kartal": "eagle_cry",
    "baykuş": "owl_hoot",
    "domuz": "pig_oink",
    "tavuk": "chicken",
    "eşek": "donkey_bray",
    "balık": "water_splash",
    "yunus": "dolphin",
    "fil": "elephant_trumpet",
    # Animals — English
    "dog": "dog_bark",
    "dog bark": "dog_bark",
    "barking": "dog_bark",
    "cat": "cat_meow",
    "meow": "cat_meow",
    "horse": "horse_neigh",
    "neigh": "horse_neigh",
    "bird": "birds_chirping",
    "birds": "birds_chirping",
    "chirping": "birds_chirping",
    "rooster": "rooster",
    "cow": "cow_moo",
    "moo": "cow_moo",
    "frog": "frog",
    "wolf": "wolf_howl",
    "howl": "wolf_howl",
    "lion": "lion_roar",
    "roar": "lion_roar",
    "bee": "bee_buzz",
    "cricket": "cricket",
    "eagle": "eagle_cry",
    "owl": "owl_hoot",
    "pig": "pig_oink",
    "elephant": "elephant_trumpet",
    "dolphin": "dolphin",
    # Nature — Turkish
    "yağmur": "rain",
    "sağanak": "heavy_rain",
    "fırtına": "storm",
    "gök gürültüsü": "thunder",
    "şimşek": "thunder",
    "rüzgar": "wind",
    "esen rüzgar": "wind_light",
    "bora": "wind_storm",
    "deniz": "ocean_waves",
    "dalgalar": "ocean_waves",
    "nehir": "river_stream",
    "şelale": "waterfall",
    "ateş": "fire_crackling",
    "yangın": "fire_crackling",
    "yaprak": "leaves_rustle",
    "orman": "forest_ambience",
    "kar": "snow_wind",
    "deprem": "earthquake_rumble",
    "volkan": "volcano_rumble",
    # Nature — English
    "rain": "rain",
    "heavy rain": "heavy_rain",
    "storm": "storm",
    "thunder": "thunder",
    "lightning": "thunder",
    "wind": "wind",
    "ocean": "ocean_waves",
    "waves": "ocean_waves",
    "river": "river_stream",
    "waterfall": "waterfall",
    "fire": "fire_crackling",
    "forest": "forest_ambience",
    "snow": "snow_wind",
    "earthquake": "earthquake_rumble",
    # Urban / environment — Turkish
    "trafik": "city_traffic",
    "araba": "car_engine",
    "araba kornası": "car_horn",
    "korna": "car_horn",
    "ambulans": "ambulance_siren",
    "siren": "police_siren",
    "metro": "subway_train",
    "tren": "train",
    "uçak": "airplane",
    "helikopter": "helicopter",
    "kalabalık": "crowd_chatter",
    "alkış": "applause",
    "kapı": "door_knock",
    "kapı zili": "doorbell",
    "telefon": "phone_ring",
    "klavye": "keyboard_typing",
    "kahkaha": "laughter",
    "ağlama": "crying",
    "çocuk sesi": "children_playing",
    "para": "coins_jingle",
    "cam": "glass_break",
    "patlatma": "explosion",
    "patlama": "explosion",
    "silah": "gunshot",
    "silahlı çatışma": "gunshots_multiple",
    "bıçak": "knife_slice",
    "yumruk": "punch_hit",
    "adım": "footsteps",
    "koşma": "footsteps_running",
    # Urban / environment — English
    "traffic": "city_traffic",
    "car": "car_engine",
    "horn": "car_horn",
    "siren": "police_siren",
    "ambulance": "ambulance_siren",
    "train": "train",
    "subway": "subway_train",
    "airplane": "airplane",
    "helicopter": "helicopter",
    "crowd": "crowd_chatter",
    "applause": "applause",
    "clapping": "applause",
    "door": "door_knock",
    "doorbell": "doorbell",
    "phone": "phone_ring",
    "keyboard": "keyboard_typing",
    "laughter": "laughter",
    "crying": "crying",
    "children": "children_playing",
    "coins": "coins_jingle",
    "glass break": "glass_break",
    "explosion": "explosion",
    "gunshot": "gunshot",
    "footsteps": "footsteps",
    "running": "footsteps_running",
    # Action / cinematic
    "kılıç": "sword_clash",
    "ok": "arrow_whoosh",
    "büyü": "magic_spell",
    "lazer": "laser_zap",
    "uzay": "space_ambience",
    "robot": "robot_beep",
    "bilgisayar": "computer_beep",
    "sword": "sword_clash",
    "arrow": "arrow_whoosh",
    "magic": "magic_spell",
    "laser": "laser_zap",
    "space": "space_ambience",
    "robot": "robot_beep",
    # Music moods (ambient underscore)
    "dramatik": "music_dramatic",
    "neşeli": "music_upbeat",
    "hüzünlü": "music_sad",
    "gerilim": "music_tension",
    "macera": "music_adventure",
    "dramatic": "music_dramatic",
    "upbeat": "music_upbeat",
    "sad": "music_sad",
    "tension": "music_tension",
    "adventure": "music_adventure",
}

# Sort by length desc so longer phrases match before subwords
_SORTED_KEYWORDS = sorted(SFX_KEYWORDS.keys(), key=len, reverse=True)

# Words / phrases to strip from visual prompt after SFX extraction
_VISUAL_STRIP_PATTERNS = [
    r'\b(?:ses efekti|sound effect|ses?leri?|sesi?)\b',
]


def parse(raw_prompt: str) -> ParsedPrompt:
    """
    Parse a single mixed prompt into visual, speech and SFX components.
    """
    text = raw_prompt.strip()

    # 1. Extract speech
    speech_parts = []
    for m in _SPEECH_RE.finditer(text):
        part = next((g for g in m.groups() if g), "").strip()
        if part:
            speech_parts.append(part)
    speech_text = " ".join(speech_parts)

    # Remove speech markers from visual prompt
    visual = _SPEECH_RE.sub("", text).strip()

    # 2. Extract SFX triggers
    lower_text = text.lower()
    found_sfx: list[str] = []
    for kw in _SORTED_KEYWORDS:
        if kw in lower_text:
            canon = SFX_KEYWORDS[kw]
            if canon not in found_sfx:
                found_sfx.append(canon)

    # 3. Clean visual prompt
    for pat in _VISUAL_STRIP_PATTERNS:
        visual = re.sub(pat, "", visual, flags=re.IGNORECASE)
    visual = re.sub(r'\s{2,}', " ", visual).strip(" ,.")

    return ParsedPrompt(
        visual_prompt=visual if visual else text,
        speech_text=speech_text,
        sfx_triggers=found_sfx,
        raw=raw_prompt,
    )
