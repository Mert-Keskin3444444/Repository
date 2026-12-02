"""
Color grading profiles applied via FFmpeg filters.
New profiles can be added with @register("color", "<name>").
"""

import os
import subprocess

from mert_engine.core.registry import register

# FFmpeg filter strings per profile
PROFILES = {
    "cinematic": (
        "curves=r='0/0 0.1/0.08 0.5/0.48 0.9/0.9 1/1':"
        "g='0/0 0.1/0.09 0.5/0.49 0.9/0.9 1/1':"
        "b='0/0 0.1/0.11 0.5/0.52 0.9/0.92 1/1',"
        "eq=contrast=1.05:saturation=0.9:brightness=-0.02"
    ),
    "natural": "eq=contrast=1.0:saturation=1.05:brightness=0.0",
    "vivid": (
        "eq=contrast=1.1:saturation=1.3:brightness=0.0,"
        "curves=r='0/0 0.5/0.52 1/1':g='0/0 0.5/0.5 1/1':b='0/0 0.5/0.48 1/1'"
    ),
    "golden_hour": (
        "curves=r='0/0 0.5/0.56 1/1':g='0/0 0.5/0.50 1/1':b='0/0 0.5/0.42 1/1',"
        "eq=saturation=1.15:brightness=0.03"
    ),
    "night": (
        "curves=r='0/0 0.5/0.44 1/0.95':g='0/0 0.5/0.46 1/0.97':b='0/0 0.5/0.56 1/1.0',"
        "eq=contrast=1.1:saturation=0.85:brightness=-0.05"
    ),
}


@register("color", "grade", default=True)
def grade(video_path: str, profile: str = "cinematic") -> str:
    """Apply color grading to a video. Returns new path."""
    if profile not in PROFILES:
        raise ValueError(f"Unknown color profile '{profile}'. Available: {list(PROFILES)}")
    out = os.path.splitext(video_path)[0] + f"_{profile}.mp4"
    vf = PROFILES[profile]
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error",
         "-i", video_path,
         "-vf", vf,
         "-c:v", "libx264", "-crf", "17", "-preset", "fast",
         "-c:a", "copy", out],
        check=True,
    )
    print(f"[color/{profile}] {out}")
    return out
