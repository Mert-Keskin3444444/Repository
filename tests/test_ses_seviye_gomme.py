"""Efektsiz yol (yalnız TTS/lipsync ses gömme) da yayın seviyesinde çıkar: -16 LUFS, <= -1.5 dBTP.

Gerçek ffmpeg ile: kısık konuşma benzeri ses gömülür, MP4'teki ses ölçülür. Videonun kendi sesi
(lipsync çıktısı stereo olabilir) yanlışlıkla seçilmez: -map ile gömülen ses kullanılır.
"""
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("torch")
pytest.importorskip("PIL")
if not shutil.which("ffmpeg"):
    pytest.skip("ffmpeg yok", allow_module_level=True)

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"
SR = 48000


@pytest.fixture
def wk(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("workers", "model_loader", "state", "config", "sfx_miks"):
        sys.modules.pop(m, None)
    import workers
    return workers


def _konusma(sure, db):
    """Hece hece açılıp kapanan, harmonikli ses: konuşma gibi dinamik."""
    t = np.arange(int(sure * SR)) / SR
    x = sum(np.sin(2 * np.pi * f * t) / k for k, f in enumerate((180, 360, 540, 900), 1))
    zarf = (np.sin(2 * np.pi * 3.0 * t) > 0).astype(np.float32)
    x = x * zarf
    x = x / np.max(np.abs(x)) * 10 ** (db / 20)
    return x.astype(np.float32)


def _wav(path, x, kanal=1):
    veri = np.repeat(x[:, None], kanal, axis=1) if kanal > 1 else x
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "f32le", "-ar", str(SR), "-ac", str(kanal),
                    "-i", "pipe:0", str(path)], input=np.ascontiguousarray(veri).tobytes(), check=True)


def _video(path, sure, ses=None):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"color=c=gray:s=64x64:d={sure}:r=24"]
    if ses is not None:
        cmd += ["-i", str(ses), "-c:a", "aac", "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)]
    subprocess.run(cmd, check=True)


def _olc(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn",
                        "-af", "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True)
    m = r.stderr.decode(errors="replace")
    js = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    return float(js["input_i"]), float(js["input_tp"])


def test_sabitler_sfx_miks_ile_ayni(wk):
    import sfx_miks
    assert (wk.SES_HEDEF_LUFS, wk.SES_TAVAN_DBTP, wk.SES_QC_MIN_LUFS) == \
        (sfx_miks.HEDEF_LUFS, sfx_miks.TAVAN_DBTP, sfx_miks.QC_MIN_LUFS)


def test_filtre_karari(wk):
    assert wk._ses_seviye_filtresi(None) == ""
    # kısık ama tepesi düşük: yalnız doğrusal kazanç
    assert wk._ses_seviye_filtresi((-30.0, -20.0)) == "volume=14.00dB"
    # yüksek: kısılır
    assert wk._ses_seviye_filtresi((-10.0, -0.5)) == "volume=-6.00dB"
    # tepe izin vermiyor ve QC altında kalıyor: limitli loudnorm
    assert wk._ses_seviye_filtresi((-35.0, -2.0)).startswith("loudnorm=I=-16.0:TP=-1.5")


@pytest.mark.parametrize("db", [-30.0, -3.0])
def test_gomulen_ses_yayin_seviyesinde(wk, tmp_path, db):
    ses = tmp_path / "tts.wav"
    _wav(ses, _konusma(4.0, db))
    vid = tmp_path / "v.mp4"
    _video(vid, 4)
    out = tmp_path / "out.mp4"
    r = wk._audio_embed_worker(str(vid), str(ses), str(out))
    assert r.returncode == 0, r.stderr[-300:]
    lufs, tp = _olc(out)
    assert abs(lufs - (-16.0)) <= 1.0, lufs
    assert tp <= -1.0, tp


def test_videonun_kendi_sesi_secilmez(wk, tmp_path):
    # Video stereo ve yüksek bir ton taşıyor; gömülecek konuşma mono. Çıktı gömülen sesi taşımalı.
    t = np.arange(4 * SR) / SR
    ton = (0.9 * np.sin(2 * np.pi * 5000 * t)).astype(np.float32)
    ton_wav = tmp_path / "ton.wav"
    _wav(ton_wav, ton, kanal=2)
    vid = tmp_path / "v.mp4"
    _video(vid, 4, ses=ton_wav)
    ses = tmp_path / "tts.wav"
    _wav(ses, _konusma(4.0, -12.0))
    out = tmp_path / "out.mp4"
    r = wk._audio_embed_worker(str(vid), str(ses), str(out))
    assert r.returncode == 0, r.stderr[-300:]
    p = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=channels",
                        "-of", "csv=p=0", str(out)], capture_output=True, text=True).stdout.split()
    assert p == ["1"], p   # tek ses akışı, mono: gömülen konuşma
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(out), "-f", "f32le", "-ac", "1", "-ar", str(SR),
                          "-"], capture_output=True).stdout
    y = np.frombuffer(raw, np.float32)
    spek = np.abs(np.fft.rfft(y[:SR * 2]))
    f = np.fft.rfftfreq(SR * 2, 1 / SR)
    assert spek[(f > 4900) & (f < 5100)].max() < 0.05 * spek[(f > 170) & (f < 190)].max()
