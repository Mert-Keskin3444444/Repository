"""RIFE frame interpolation wrapper, registered as an enhance plugin."""

import os
import subprocess
import sys

from mert_engine.core.registry import register

# Betik depoda video/runpod/ altında; pod'da da /workspace/video/runpod/ altında.
# (Eski yol /workspace/video/rife_interp.py hiç yoktu; RIFE sessizce atlanıyordu.)
RIFE_SCRIPT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "video", "runpod", "rife_interp.py"))


@register("enhance", "rife", default=True)
def interpolate(video_path: str, multi: int = 2) -> str:
    """Double (or more) the frame rate using RIFE. Returns new path."""
    out = os.path.splitext(video_path)[0] + f"_{multi}x.mp4"
    if not os.path.exists(RIFE_SCRIPT):
        raise FileNotFoundError(f"RIFE script not found: {RIFE_SCRIPT}")
    subprocess.run(
        [sys.executable, RIFE_SCRIPT, "--video", video_path, "--out", out, "--multi", str(multi)],
        check=True,
    )
    return out
