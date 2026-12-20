"""Mert Engine — Konuya gore otomatik muzik + seslendirme + video miks modulu.

Hicbir harici telifli mp3 dosyasina ihtiyac duymadan ffmpeg lavfi ile mood'a
uygun telifsiz stereo muzik uretir, varsa Turkce TTS seslendirmeyi ekler ve
video akisini bozmadan (-c:v copy, 60 fps korunur) mp4 icine gomer.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path


def detect_mood(text: str) -> str:
    t = (text or "").lower()
    if any(w in t for w in ("korku", "karanl", "hayalet", "mezar", "kabus", "lanet", "cin", "gizem", "dehset", "dehşet", "gerilim")):
        return "korku"
    if any(w in t for w in ("komik", "eglence", "eğlence", "pixar", "anime", "neseli", "neşeli", "mizah", "saka", "şaka", "oyun")):
        return "eglence"
    if any(w in t for w in ("uzay", "galaksi", "yildiz", "yıldız", "bilim", "gelecek", "siber", "cyber", "robot", "ai", "evren")):
        return "uzay"
    return "sinematik"


def probe_duration(video_path: str) -> float:
    try:
        out = subprocess.check_output(
            [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                video_path,
            ],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=15,
        ).strip()
        return max(1.0, float(out))
    except Exception:
        return 10.0


def build_mood_music(mood: str, duration: float, out_wav: str) -> bool:
    """ffmpeg lavfi ile mood'a gore telifsiz stereo muzik uretir."""
    dur = max(1.0, round(duration, 2))
    fade_out_start = max(0.0, dur - 1.2)
    if mood == "korku":
        expr = "0.22*sin(2*PI*55*t)+0.16*sin(2*PI*58.3*t)+0.10*sin(2*PI*110*t)*(0.5+0.5*sin(2*PI*0.35*t))"
        filt = f"lowpass=f=420,afade=t=in:st=0:d=1.0,afade=t=out:st={fade_out_start}:d=1.2,volume=0.55"
    elif mood == "eglence":
        expr = "0.18*sin(2*PI*261.6*t)+0.14*sin(2*PI*329.6*t)*(0.5+0.5*sin(2*PI*2.0*t))+0.12*sin(2*PI*392.0*t)*(0.5+0.5*sin(2*PI*4.0*t))"
        filt = f"lowpass=f=1800,afade=t=in:st=0:d=0.4,afade=t=out:st={fade_out_start}:d=1.0,volume=0.40"
    elif mood == "uzay":
        expr = "0.18*sin(2*PI*110*t)+0.14*sin(2*PI*164.8*t)*(0.6+0.4*sin(2*PI*0.2*t))+0.10*sin(2*PI*220*t)"
        filt = f"lowpass=f=900,afade=t=in:st=0:d=1.2,afade=t=out:st={fade_out_start}:d=1.2,volume=0.48"
    else:
        expr = "0.18*sin(2*PI*130.8*t)+0.14*sin(2*PI*196.0*t)+0.10*sin(2*PI*246.9*t)*(0.7+0.3*sin(2*PI*0.25*t))"
        filt = f"lowpass=f=1100,afade=t=in:st=0:d=0.8,afade=t=out:st={fade_out_start}:d=1.2,volume=0.45"

    cmd = [
        "ffmpeg", "-y", "-f", "lavfi",
        "-i", f"aevalsrc='{expr}|{expr}':s=44100:d={dur}",
        "-af", filt,
        out_wav,
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return proc.returncode == 0 and os.path.isfile(out_wav)
    except Exception:
        return False


def build_turkish_tts(turkish_text: str, mood: str, out_wav: str, motor: str = "oto", video_duration: float = 0.0) -> bool:
    """RunPod uzerinde /workspace/video/tts.py varsa Turkce seslendirme uretir."""
    tts_py = "/workspace/envs/tts/bin/python"
    tts_script = "/workspace/video/tts.py"
    if not (os.path.exists(tts_py) and os.path.exists(tts_script)):
        return False
    raw_text = " ".join((turkish_text or "").split())
    if not raw_text:
        return False
    # Video suresiyle orantili metin uzunlugu (ortalama 2.5 kelime/sn Turkce TTS)
    max_words = max(8, int(video_duration * 2.5)) if video_duration > 0 else 70
    words = raw_text.split()
    if len(words) > max_words:
        words = words[:max_words]
    clean_text = " ".join(words)
    # Cumle sinirinda kes (son noktalama isaretinden sonrasini at)
    import re as _re_tts
    m_sent = _re_tts.match(r"(.+[.!?…])\s", clean_text)
    if m_sent and len(m_sent.group(1)) > len(clean_text) * 0.5:
        clean_text = m_sent.group(1)
    clean_text = clean_text[:300]
    stil_map = {
        "korku": "derin, fisiltili, yavas, gerilimli tonda hikaye anlatan bir anlatici gibi konus",
        "eglence": "enerjik, heyecanli, samimi ve sicak bir arkadas gibi neseyle anlat",
        "uzay": "sakin, etkileyici, merak uyandiran belgesel anlaticisi gibi derin ve akici konus",
        "sinematik": "duygulu, dramatik, sinema fragmani anlaticisi gibi etkileyici ve akici konus",
    }
    valid_motor = motor if motor in ("oto", "voxcpm2", "trendyol", "chatterbox") else "oto"
    try:
        tts_env = {
            **os.environ,
            "HF_HOME": "/workspace/hf",
            "MODELSCOPE_CACHE": "/workspace/cache/modelscope",
        }
        proc = subprocess.run(
            [
                tts_py, tts_script,
                "--text", clean_text,
                "--out", out_wav,
                "--motor", valid_motor,
                "--lang", "tr",
                "--stil", stil_map.get(mood, stil_map["sinematik"]),
                "--dogal",
                "--exaggeration", "0.92",
            ],
            capture_output=True,
            text=True,
            timeout=180,
            env=tts_env,
        )
        return proc.returncode == 0 and os.path.isfile(out_wav)
    except Exception:
        return False


def mux_mood_audio(video_path: str, topic_text: str, motor: str = "oto") -> tuple[bool, str, str]:
    """Videoya mood'a gore muzik (ve varsa Turkce TTS seslendirme) gomup yeni _sesli.mp4 dondurur.

    Returns: (ok, output_path, info_note)
    """
    if not os.path.isfile(video_path):
        return False, video_path, "video dosyasi yok"
    mood = detect_mood(topic_text)
    dur = probe_duration(video_path)
    p = Path(video_path)
    music_wav = str(p.with_name(f"{p.stem}_{mood}_music.wav"))
    tts_wav = str(p.with_name(f"{p.stem}_tts.wav"))
    out_mp4 = str(p.with_name(f"{p.stem}_sesli.mp4"))

    if not build_mood_music(mood, dur, music_wav):
        return False, video_path, f"muzik uretilemedi (mood={mood})"

    has_tts = build_turkish_tts(topic_text, mood, tts_wav, motor=motor, video_duration=dur)
    if has_tts:
        fade_start = max(0.0, dur - 1.5)
        duck_filter = (
            f"[1:a]volume=0.14[m];[2:a]volume=1.0,asplit=2[v][sc];"
            f"[m][sc]sidechaincompress=threshold=0.04:ratio=6:attack=40:release=350[md];"
            f"[md][v]amix=inputs=2:duration=first:dropout_transition=2,afade=t=out:st={fade_start}:d=1.5[a]"
        )
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-i", music_wav,
            "-i", tts_wav,
            "-filter_complex", duck_filter,
            "-map", "0:v:0",
            "-map", "[a]",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            out_mp4,
        ]
        fallback_cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-i", music_wav,
            "-i", tts_wav,
            "-filter_complex", "[1:a]volume=0.08[m];[2:a]volume=1.0[v];[m][v]amix=inputs=2:duration=first:dropout_transition=2[a]",
            "-map", "0:v:0",
            "-map", "[a]",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            out_mp4,
        ]
    else:
        fallback_cmd = None
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-i", music_wav,
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            out_mp4,
        ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if proc.returncode != 0 and fallback_cmd is not None:
            proc = subprocess.run(fallback_cmd, capture_output=True, text=True, timeout=120)
        if proc.returncode == 0 and os.path.isfile(out_mp4):
            for tmp in (music_wav, tts_wav):
                try:
                    if os.path.isfile(tmp):
                        os.remove(tmp)
                except OSError:
                    pass
            return True, out_mp4, f"mood={mood} tts={'on' if has_tts else 'off'} dur={dur:.1f}s"
        return False, video_path, (proc.stderr or "ffmpeg hata")[-160:]
    except Exception as exc:
        return False, video_path, f"{type(exc).__name__}: {exc}"
