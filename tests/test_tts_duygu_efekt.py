"""tts_duygu: efekt zinciri örnekleme hızını korumalı, geçici dosya sızdırmamalı;
Orpheus motoru SNAC yokken seçilmemeli."""

import glob
import importlib.util
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

pytest.importorskip("numpy")
YOL = Path(__file__).resolve().parents[1] / "video" / "runpod" / "tts_duygu.py"
ffmpeg_yok = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")),
                                reason="ffmpeg/ffprobe yok")


def _yukle():
    spec = importlib.util.spec_from_file_location("tts_duygu_efekt", YOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _sine(yol, sr=24000):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi",
                    "-i", f"sine=f=440:d=1:sample_rate={sr}", yol], check=True)


def _sr(yol):
    return subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=sample_rate",
                           "-of", "csv=p=0", yol], capture_output=True, text=True).stdout.strip()


@ffmpeg_yok
@pytest.mark.parametrize("efekt", ["shout_boost", "whisper", "slow_down"])
def test_efekt_ornek_hizini_korur(tmp_path, efekt):
    m = _yukle()
    giris = str(tmp_path / "in.wav")
    _sine(giris)
    sonuc = m.efekt_uygula(giris, [efekt])
    assert sonuc != giris, f"{efekt} uygulanamadı"
    assert _sr(sonuc) == "24000", f"{efekt}: örnekleme hızı {_sr(sonuc)} oldu (loudnorm 192 kHz)"
    os.unlink(sonuc)


@ffmpeg_yok
def test_basarisiz_efekt_gecici_dosya_birakmaz(tmp_path, monkeypatch):
    m = _yukle()
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "tmp"))
    os.makedirs(tempfile.tempdir)
    giris = str(tmp_path / "in.wav")
    _sine(giris)
    sonuc = m.efekt_uygula(giris, ["bilinmeyen_efekt"])
    assert sonuc == giris
    assert glob.glob(os.path.join(tempfile.tempdir, "*.wav")) == []


def test_orpheus_snac_yoksa_secilmez(monkeypatch):
    m = _yukle()
    monkeypatch.setattr(m, "ORPHEUS_PY", "/yok/python")
    monkeypatch.setattr(m, "_paket_var", lambda p: p in ("transformers", "voxcpm"))
    assert m._motor_var("orpheus") is False
    assert m.motor_sec("gülen") == "voxcpm2"
