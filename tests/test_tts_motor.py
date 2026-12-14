"""TTS motoru: VoxCPM2 (48 kHz, referans + stil) öncelikli, başarısızsa Chatterbox yedeği;
_in_thread anahtar sözcüklü argüman taşır; nötr ses sabit anlatıcıya bağlı."""
import asyncio
import importlib
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("torch")
RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"


@pytest.fixture
def w(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("workers", "config", "state", "model_loader"):
        sys.modules.pop(m, None)
    workers = importlib.import_module("workers")
    vox = tmp_path / "voxpy"
    vox.write_text("")
    monkeypatch.setattr(workers.config, "VOXCPM_PYTHON", str(vox))
    monkeypatch.setattr(workers.config, "TTS_MOTOR", "voxcpm2")
    return workers


def test_voxcpm_once_referans_ve_stil(w, monkeypatch, tmp_path):
    cagrilar = []
    out = tmp_path / "o.wav"
    ref = tmp_path / "kadin.wav"
    ref.write_bytes(b"x")

    def run(cmd, **k):
        cagrilar.append(cmd)
        out.write_bytes(b"RIFF")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(w.subprocess, "run", run)
    w._tts_worker_ham("merhaba", str(out), "tr", 0.5, 0.5, "tts.py", None, str(ref), stil="calm voice")
    assert len(cagrilar) == 1
    c = cagrilar[0]
    assert c[c.index("--motor") + 1] == "voxcpm2" and c[c.index("--ses") + 1] == str(ref)
    assert c[c.index("--stil") + 1] == "calm voice" and "--cfg" not in c


def test_voxcpm_basarisizsa_chatterbox(w, monkeypatch, tmp_path):
    cagrilar = []

    def run(cmd, **k):
        cagrilar.append(cmd)
        return subprocess.CompletedProcess(cmd, 1 if "voxcpm2" in cmd else 0, "", "hata")

    monkeypatch.setattr(w.subprocess, "run", run)
    r = w._tts_worker_ham("merhaba", str(tmp_path / "o.wav"), "tr", 0.5, 0.5, "tts.py")
    assert r.returncode == 0 and len(cagrilar) == 2
    assert cagrilar[1][cagrilar[1].index("--motor") + 1] == "chatterbox"


def test_in_thread_anahtar_sozcuk(w):
    assert asyncio.run(w._in_thread(lambda a, b=0: a + b, 1, b=2)) == 3


def test_notr_ses_sabit_anlatici(w):
    assert w.config.VOICE_REFS["nötr"].endswith("erkek.wav")
    assert set(w.config.EMOTION_STIL) >= set(w.config.EMOTION_PARAMS)
