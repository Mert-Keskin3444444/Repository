"""MertConfig — single configuration object for the entire engine."""

from dataclasses import dataclass, field
from typing import Optional


@dataclass
class MertConfig:
    # --- Prompt ---
    prompt: str = ""
    negative_prompt: str = ""
    # Auto-enrich Turkish prompt to cinematic English
    auto_enrich: bool = True

    # --- Generation ---
    model: str = "auto"           # "auto" | "wan14b" | "wan1.3b" | "cogvideox2b"
    resolution: str = "720p"      # "480p" | "720p"
    duration_sec: float = 5.0
    steps: int = 0                # 0 = model default
    guidance: float = 0.0         # 0 = model default
    seed: int = 42
    fast_mode: bool = True        # lightx2v 4-step LoRA (20x faster)

    # --- Enhancement ---
    interpolate: bool = True      # RIFE frame interpolation -> 32 fps
    upscale_hd60: bool = False    # Real-ESRGAN 1080p + 60 fps (slow)

    # --- Audio ---
    # Single-prompt mode: speech + SFX are auto-extracted from `prompt`.
    # Set tts_text manually only if you want to override the extracted speech.
    tts_text: str = ""
    tts_lang: str = "tr"
    tts_ref_audio: Optional[str] = None
    lipsync: bool = False
    sfx_enabled: bool = True       # auto-detect and mix sound effects
    sfx_duration: float = 3.0      # seconds per SFX sample

    # --- Quality Gate ---
    qc_enabled: bool = True
    # Eşikler video/runpod/qc_kapisi.py DEFAULT_THRESHOLDS içinde; bu iki alan
    # yalnızca geriye dönük uyumluluk için duruyor (kullanılmıyor).
    qc_min_lapvar: float = 50.0
    qc_max_dup_frames: int = 5

    # --- Color ---
    color_profile: str = "cinematic"  # "cinematic" | "natural" | "vivid" | "none"

    # --- Output ---
    output_dir: str = "/workspace/video/outputs"

    # --- Paths (set automatically on pod, override if needed) ---
    workspace: str = "/workspace"
    loras_dir: str = "/workspace/loras"
    apps_dir: str = "/workspace/apps"
    hf_home: str = "/workspace/hf"
