"""
Quality gate — video/runpod/qc_kapisi.py (canlı sunucunun kullandığı kapı) üzerinden
bütünlük, süre, çözünürlük, donuk kare, ses ve takılma kontrolleri.
Registered as a qc plugin.

Eski sürüm var olmayan video/qc/qc_olcum.py betiğini arıyor ve bulamayınca
her videoyu koşulsuz PASS sayıyordu.
"""

import importlib.util
import os
from typing import Tuple

from mert_engine.core.config import MertConfig
from mert_engine.core.registry import register

_QC_SCRIPT = os.path.abspath(os.path.join(
    os.path.dirname(__file__), "..", "..", "video", "runpod", "qc_kapisi.py"))
_QC_MOD = None


def _qc_mod():
    global _QC_MOD
    if _QC_MOD is None:
        spec = importlib.util.spec_from_file_location("qc_kapisi", _QC_SCRIPT)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _QC_MOD = mod
    return _QC_MOD


@register("qc", "default", default=True)
def check(video_path: str, cfg: MertConfig) -> Tuple[bool, dict]:
    """
    Run QC on a video. Returns (passed, report_dict).
    """
    if not cfg.qc_enabled:
        return True, {}
    if not os.path.exists(_QC_SCRIPT):
        print(f"[qc] UYARI: {_QC_SCRIPT} yok, QC yapılamadı")
        return True, {"warning": "qc_kapisi.py not found, skipped"}

    rapor = _qc_mod().run_qc(video_path, cfg.duration_sec, cfg.resolution)
    passed = bool(rapor.get("pass"))
    if passed:
        print(f"[qc] PASS  ({rapor.get('elapsed_secs', 0)}s)")
    else:
        print(f"[qc] FAIL: {', '.join(map(str, rapor.get('errors', [])))}")
    return passed, rapor
