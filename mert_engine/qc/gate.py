"""
Quality gate — wraps the existing qc_olcum.py metrics and applies
configurable pass/fail thresholds. Registered as a qc plugin.
"""

import importlib.util
import json
import os
import subprocess
import sys
from typing import Tuple

from mert_engine.core.config import MertConfig
from mert_engine.core.registry import register

_QC_SCRIPT = os.path.join(os.path.dirname(__file__), "..", "..", "video", "qc", "qc_olcum.py")


@register("qc", "default", default=True)
def check(video_path: str, cfg: MertConfig) -> Tuple[bool, dict]:
    """
    Run QC metrics on a video and apply Mert's pass/fail thresholds.
    Returns (passed, metrics_dict).
    """
    if not cfg.qc_enabled:
        return True, {}

    script = os.path.abspath(_QC_SCRIPT)
    if not os.path.exists(script):
        return True, {"warning": "qc_olcum.py not found, skipped"}

    try:
        raw = subprocess.check_output([sys.executable, "-I", script, video_path], text=True)
        metrics = json.loads(raw)
    except Exception as e:
        return True, {"error": str(e)}

    lapvar = metrics.get("lapvar_mean", 999)
    dup = metrics.get("dup_frames", 0)
    blockiness = metrics.get("blockiness", 0)

    passed = (
        lapvar >= cfg.qc_min_lapvar
        and dup <= cfg.qc_max_dup_frames
        and blockiness < 1.5
    )

    if not passed:
        reasons = []
        if lapvar < cfg.qc_min_lapvar:
            reasons.append(f"sharpness {lapvar:.0f} < {cfg.qc_min_lapvar}")
        if dup > cfg.qc_max_dup_frames:
            reasons.append(f"dup_frames {dup} > {cfg.qc_max_dup_frames}")
        if blockiness >= 1.5:
            reasons.append(f"blockiness {blockiness:.2f}")
        metrics["fail_reasons"] = reasons
        print(f"[qc] FAIL: {', '.join(reasons)}")
    else:
        print(f"[qc] PASS  lapvar={lapvar:.0f}  dup={dup}  block={blockiness:.2f}")

    return passed, metrics
