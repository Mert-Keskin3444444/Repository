"""
qc_kapisi.py birim testleri.
ffmpeg/ffprobe gerektiren entegrasyon testleri mock'lanır.
"""
import json
import sys
import types
import unittest.mock as mock
from pathlib import Path

import pytest

RUNPOD_DIR = Path(__file__).parent.parent / "video" / "runpod"
sys.path.insert(0, str(RUNPOD_DIR))

import qc_kapisi


# ---------------------------------------------------------------------------
# DEFAULT_THRESHOLDS — freezedetect parametreleri yapılandırılabilir mi?
# ---------------------------------------------------------------------------

class TestDefaultThresholds:
    def test_freeze_noise_present(self):
        assert "freeze_noise" in qc_kapisi.DEFAULT_THRESHOLDS
        assert qc_kapisi.DEFAULT_THRESHOLDS["freeze_noise"] == 0.0005

    def test_freeze_min_secs_present(self):
        assert "freeze_min_secs" in qc_kapisi.DEFAULT_THRESHOLDS
        assert qc_kapisi.DEFAULT_THRESHOLDS["freeze_min_secs"] == 0.15

    def test_dup_frame_max_pct_present(self):
        assert qc_kapisi.DEFAULT_THRESHOLDS["dup_frame_max_pct"] == 5.0

    def test_all_required_keys(self):
        required = {
            "dup_frame_max_pct", "freeze_noise", "freeze_min_secs",
            "eff_res_min_pct", "audio_lufs_min", "audio_lufs_max",
            "audio_tp_max_db", "duration_tolerance_pct",
            "stutter_max_pct", "fps_60_threshold",
        }
        assert required.issubset(qc_kapisi.DEFAULT_THRESHOLDS.keys())


# ---------------------------------------------------------------------------
# check_dup_frames — freezedetect filtre parametrelerini doğru geçiriyor mu?
# ---------------------------------------------------------------------------

class TestCheckDupFrames:
    """Subprocess çağrısını mock'layarak freezedetect parametrelerini doğrular."""

    def _make_ffprobe_stdout(self, duration: float) -> str:
        return json.dumps({"format": {"duration": str(duration)}})

    def _run_check(self, thr_override=None, stderr_lines=""):
        """check_dup_frames'i mock subprocess ile çalıştırır."""
        thr = {**qc_kapisi.DEFAULT_THRESHOLDS, **(thr_override or {})}

        captured_cmds = []

        def fake_run(cmd, timeout=25):
            captured_cmds.append(cmd)
            if "ffprobe" in cmd[0]:
                return self._make_ffprobe_stdout(10.0), "", 0
            # ffmpeg freezedetect çağrısı
            return "", stderr_lines, 0

        with mock.patch.object(qc_kapisi, "_run", side_effect=fake_run):
            result = qc_kapisi.check_dup_frames("fake.mp4", thr)

        return result, captured_cmds

    def test_default_params_in_filter(self):
        _, cmds = self._run_check()
        ffmpeg_cmd = next(c for c in cmds if "ffmpeg" in c[0])
        vf_arg = ffmpeg_cmd[ffmpeg_cmd.index("-vf") + 1]
        # ilk filtre freezedetect; ardından aynı çözmede kare tekrarı kadansı ölçümü (H4)
        assert vf_arg.split(",")[0] == "freezedetect=n=0.0005:d=0.15"
        assert "tblend=all_mode=difference" in vf_arg

    def test_custom_noise_in_filter(self):
        _, cmds = self._run_check({"freeze_noise": 0.001, "freeze_min_secs": 0.3})
        ffmpeg_cmd = next(c for c in cmds if "ffmpeg" in c[0])
        vf_arg = ffmpeg_cmd[ffmpeg_cmd.index("-vf") + 1]
        assert "n=0.001" in vf_arg
        assert "d=0.3" in vf_arg

    def test_no_freeze_passes(self):
        result, _ = self._run_check(stderr_lines="")
        assert result["pass"] is True
        assert result["dup_frame_pct"] == 0.0

    def test_freeze_detected_fails(self):
        stderr = (
            "freeze_start: 1.0\n"
            "freeze_duration: 1.5\n"
        )
        result, _ = self._run_check(stderr_lines=stderr)
        assert result["dup_frame_pct"] == pytest.approx(15.0, abs=0.1)
        assert result["pass"] is False

    def test_timeout_skips_gracefully(self):
        def fake_run(cmd, timeout=25):
            if "ffprobe" in cmd[0]:
                return self._make_ffprobe_stdout(10.0), "", 0
            return "", "TIMEOUT", -1

        with mock.patch.object(qc_kapisi, "_run", side_effect=fake_run):
            result = qc_kapisi.check_dup_frames("fake.mp4", qc_kapisi.DEFAULT_THRESHOLDS)

        assert result["pass"] is True
        assert "skipped" in result
