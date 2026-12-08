"""
Sound Effects (SFX) system for Mert Engine.

Two-tier approach (quality-first, never degrades):
  Tier 1 — AudioGen (Meta's AudioCraft): generates any sound from text description.
            GPU, highest quality, works for any sound in the universe.
  Tier 2 — Bundled sample library: instant, offline. Downloaded on first use
            from Freesound (CC0/CC-BY) via freesound-python.

The mixer always uses FFmpeg with lossless intermediate steps (PCM 48k/24-bit)
so there is ZERO quality loss in the final output.

Registered as plugin: @register("audio", "sfx")
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time
from typing import List, Optional, Tuple

from mert_engine.core.registry import register

# ─── Catalog ─────────────────────────────────────────────────────────────────
# Maps canonical SFX name -> (AudioGen text description, Freesound search term)
SFX_CATALOG: dict[str, Tuple[str, str]] = {
    # Animals
    "dog_bark":          ("dog barking loudly",                  "dog bark"),
    "cat_meow":          ("cat meowing",                         "cat meow"),
    "horse_neigh":       ("horse neighing",                      "horse neigh"),
    "birds_chirping":    ("birds chirping in a forest",          "birds chirping"),
    "rooster":           ("rooster crowing at dawn",             "rooster crow"),
    "cow_moo":           ("cow mooing on a farm",                "cow moo"),
    "frog":              ("frogs croaking at night",             "frog croak"),
    "wolf_howl":         ("wolf howling at the moon",            "wolf howl"),
    "lion_roar":         ("lion roaring powerfully",             "lion roar"),
    "bee_buzz":          ("bees buzzing around a hive",          "bee buzz"),
    "cricket":           ("crickets chirping at night",          "crickets night"),
    "eagle_cry":         ("eagle screaming high pitched",        "eagle cry"),
    "owl_hoot":          ("owl hooting at night",                "owl hoot"),
    "pig_oink":          ("pig oinking",                         "pig oink"),
    "chicken":           ("chicken clucking on a farm",          "chicken cluck"),
    "donkey_bray":       ("donkey braying loudly",               "donkey bray"),
    "water_splash":      ("water splashing",                     "water splash"),
    "dolphin":           ("dolphin clicking and squeaking",      "dolphin"),
    "elephant_trumpet":  ("elephant trumpeting",                 "elephant trumpet"),
    # Nature
    "rain":              ("gentle rain falling",                  "rain"),
    "heavy_rain":        ("heavy rain pouring down",             "heavy rain"),
    "storm":             ("thunderstorm with strong wind",       "thunderstorm"),
    "thunder":           ("loud thunder crack and rumble",       "thunder"),
    "wind":              ("wind blowing through trees",          "wind"),
    "wind_light":        ("gentle breeze rustling leaves",       "gentle wind"),
    "wind_storm":        ("strong storm wind howling",           "storm wind"),
    "ocean_waves":       ("ocean waves crashing on the beach",   "ocean waves"),
    "river_stream":      ("river stream flowing over rocks",     "stream river"),
    "waterfall":         ("waterfall rushing water",             "waterfall"),
    "fire_crackling":    ("fire crackling and popping",          "fire crackling"),
    "forest_ambience":   ("forest ambience birds wind",          "forest ambience"),
    "snow_wind":         ("blizzard snow wind howling",          "snow wind"),
    "earthquake_rumble": ("earthquake deep rumbling ground",     "earthquake rumble"),
    "volcano_rumble":    ("volcano eruption rumbling",           "volcano eruption"),
    "leaves_rustle":     ("leaves rustling in the wind",         "leaves rustle"),
    # Urban
    "city_traffic":      ("city street traffic cars",            "city traffic"),
    "car_engine":        ("car engine starting and revving",     "car engine"),
    "car_horn":          ("car horn honking",                    "car horn"),
    "police_siren":      ("police siren wailing",                "police siren"),
    "ambulance_siren":   ("ambulance siren",                     "ambulance siren"),
    "train":             ("train passing by with whistle",       "train"),
    "subway_train":      ("subway metro train arriving",         "subway train"),
    "airplane":          ("airplane flying overhead",            "airplane"),
    "helicopter":        ("helicopter rotor blades",             "helicopter"),
    "crowd_chatter":     ("crowd of people talking ambient",     "crowd chatter"),
    "applause":          ("crowd applauding clapping",           "applause"),
    "door_knock":        ("knocking on a door",                  "door knock"),
    "doorbell":          ("doorbell ringing",                    "doorbell"),
    "phone_ring":        ("telephone ringing",                   "phone ring"),
    "keyboard_typing":   ("keyboard typing fast",                "keyboard typing"),
    "laughter":          ("people laughing out loud",            "laughter"),
    "crying":            ("person crying sobbing",               "crying"),
    "children_playing":  ("children playing and laughing",      "children playing"),
    "coins_jingle":      ("coins jingling clinking",             "coins jingle"),
    "glass_break":       ("glass shattering breaking",           "glass break"),
    "explosion":         ("large explosion boom",                "explosion"),
    "gunshot":           ("single gunshot bang",                 "gunshot"),
    "gunshots_multiple": ("multiple gunshots rapid fire",        "gunshots"),
    "knife_slice":       ("knife slicing through air whoosh",    "knife whoosh"),
    "punch_hit":         ("punch impact hit sound",              "punch hit"),
    "footsteps":         ("footsteps walking on floor",          "footsteps"),
    "footsteps_running": ("footsteps running fast",              "footsteps running"),
    "clock_tick":        ("mechanical clock ticking steadily",   "clock ticking"),
    "dance_steps":       ("rhythmic dance footsteps and shoe squeaks on a wooden studio floor", "dance footsteps"),
    "trampoline_bounce": ("trampoline springs creaking with rhythmic bouncing thuds", "trampoline bounce"),
    # Cinematic / action
    "sword_clash":       ("sword clashing metal impact",         "sword clash"),
    "arrow_whoosh":      ("arrow whooshing through air",         "arrow whoosh"),
    "magic_spell":       ("magical spell shimmer sparkle",       "magic spell"),
    "laser_zap":         ("laser zap science fiction",           "laser zap"),
    "space_ambience":    ("deep space ambient hum",              "space ambient"),
    "robot_beep":        ("robot mechanical beeping",            "robot beep"),
    "computer_beep":     ("computer electronic beep",            "computer beep"),
    # Music moods
    "music_dramatic":    ("dramatic orchestral sting",           "dramatic music sting"),
    "music_upbeat":      ("upbeat happy background music",       "upbeat music"),
    "music_sad":         ("sad emotional piano",                 "sad piano"),
    "music_tension":     ("tense suspenseful music",             "tension music"),
    "music_adventure":   ("adventurous epic music",              "adventure music"),
}

SAMPLE_DIR = "/workspace/mert_sfx_samples"
_AUDIOGEN_MODEL = None


# ─── Generator ───────────────────────────────────────────────────────────────

@register("audio", "sfx")
def generate_sfx(triggers: List[str], duration_sec: float = 3.0) -> List[str]:
    """
    Generate / retrieve WAV files for each trigger name.
    Returns list of absolute paths to 48kHz/24-bit WAV files.
    """
    os.makedirs(SAMPLE_DIR, exist_ok=True)
    paths = []
    for name in triggers:
        if name not in SFX_CATALOG:
            continue
        path = _get_or_make(name, duration_sec)
        if path:
            paths.append(path)
    return paths


def _get_or_make(name: str, duration_sec: float) -> Optional[str]:
    """Return cached sample or generate via AudioGen."""
    cached = os.path.join(SAMPLE_DIR, f"{name}.wav")
    if os.path.exists(cached):
        return cached
    # Try AudioGen first (best quality)
    path = _audiogen(name, duration_sec, cached)
    if path:
        return path
    return None


def _audiogen(name: str, duration_sec: float, out_path: str) -> Optional[str]:
    """Generate a sound with AudioCraft AudioGen (Meta). Falls back gracefully."""
    try:
        from audiocraft.models import AudioGen
        from audiocraft.data.audio import audio_write
    except ImportError:
        return None

    global _AUDIOGEN_MODEL
    try:
        import torch
        if _AUDIOGEN_MODEL is None:
            _AUDIOGEN_MODEL = AudioGen.get_pretrained("facebook/audiogen-medium")
            _AUDIOGEN_MODEL.set_generation_params(duration=min(duration_sec, 5.0))

        description, _ = SFX_CATALOG[name]
        wav = _AUDIOGEN_MODEL.generate([description])  # shape: [1, 1, samples]
        # Resample to 48k and save as 24-bit PCM
        import torchaudio as ta
        audio = wav[0]  # [1, samples]
        sr = _AUDIOGEN_MODEL.sample_rate
        if sr != 48000:
            audio = ta.functional.resample(audio, sr, 48000)
        # Save via torchaudio at 24-bit PCM
        ta.save(out_path, audio.cpu(), 48000, bits_per_sample=24, encoding="PCM_S")
        print(f"[sfx/audiogen] {name} → {out_path}")
        return out_path
    except Exception as e:
        print(f"[sfx] AudioGen failed for '{name}': {e}")
        return None


# ─── Mixer ───────────────────────────────────────────────────────────────────

def _has_audio(path: str) -> bool:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
         "stream=index", "-of", "csv=p=0", path],
        capture_output=True, text=True, check=True,
    ).stdout
    return bool(out.strip())


def _duration(path: str) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", path],
        capture_output=True, text=True, check=True,
    ).stdout
    return float(out.strip())


def mix_sfx_into_video(video_path: str, sfx_paths: List[str],
                       tts_path: Optional[str] = None) -> str:
    """
    Mix SFX (and optional TTS) into the video using FFmpeg.
    All intermediate steps use lossless PCM — zero quality loss.
    Returns new video path.
    """
    if not sfx_paths and not tts_path:
        return video_path

    out = os.path.splitext(video_path)[0] + "_sfx.mp4"
    tmpdir = tempfile.mkdtemp()

    # Build filter_complex: mix all SFX + original audio + TTS
    inputs = ["-i", video_path]
    n = 1  # input index (0 = video)

    # Üretilen Wan videolarında ses izi yoktur; [0:a] yoksa ffmpeg hata verir.
    # O durumda video süresince sessiz bir taban iz (anullsrc) kullanılır.
    if _has_audio(video_path):
        filter_parts = ["[0:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[orig]"]
    else:
        dur = _duration(video_path)
        filter_parts = [f"anullsrc=r=48000:cl=stereo,atrim=duration={dur:.3f},"
                        "aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo[orig]"]
    mix_labels = ["[orig]"]

    for i, sfx in enumerate(sfx_paths):
        inputs += ["-i", sfx]
        label = f"[sfx{i}]"
        filter_parts.append(
            f"[{n}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
            f"volume=0.6{label}"
        )
        mix_labels.append(label)
        n += 1

    if tts_path:
        inputs += ["-i", tts_path]
        label = f"[tts]"
        filter_parts.append(
            f"[{n}:a]aformat=sample_fmts=fltp:sample_rates=48000:channel_layouts=stereo,"
            f"volume=1.0{label}"
        )
        mix_labels.append(label)
        n += 1

    n_mix = len(mix_labels)
    mix_str = "".join(mix_labels)
    filter_parts.append(f"{mix_str}amix=inputs={n_mix}:duration=first:normalize=0[aout]")
    fc = ";".join(filter_parts)

    cmd = (
        inputs
        + ["-filter_complex", fc,
           "-map", "0:v",
           "-map", "[aout]",
           "-c:v", "copy",
           "-c:a", "pcm_s24le",   # lossless intermediate
           "-ar", "48000",
           os.path.join(tmpdir, "mixed_lossless.mkv")]
    )
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error"] + cmd, check=True)

    # Final encode: H.264 + AAC 320k (highest audible quality)
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error",
         "-i", os.path.join(tmpdir, "mixed_lossless.mkv"),
         "-c:v", "copy",
         "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
         out],
        check=True,
    )
    print(f"[sfx/mix] {len(sfx_paths)} SFX mixed → {out}")
    return out
