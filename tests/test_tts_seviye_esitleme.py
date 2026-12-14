"""TTS çıktısı motor/profile bağlı seviye farkını (6-7 dB) kapatır: her çıktı aynı LUFS hedefine gelir."""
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


def _yaz(yol, db, sure=4.0):
    t = np.arange(int(sure * SR)) / SR
    x = sum(np.sin(2 * np.pi * f * t) / k for k, f in enumerate((180, 360, 540), 1))
    x = x * (np.sin(2 * np.pi * 3.0 * t) > 0)
    x = x / np.sqrt(np.mean(x ** 2)) * 10 ** (db / 20)
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "pipe:0",
                        "-c:a", "pcm_s16le", str(yol)], input=x.astype(np.float32).tobytes(), capture_output=True)
    assert r.returncode == 0


@pytest.mark.parametrize("db", [-24.0, -18.0, -12.0])
def test_farkli_seviyeler_ayni_hedefe_gelir(wk, tmp_path, db):
    p = tmp_path / "t.wav"
    _yaz(p, db)
    assert wk._tts_seviye_esitle(str(p)) is not None or abs(wk._tts_kazanci(wk._ses_olc_dosya(str(p)))) < 0.3
    lufs, tp = wk._ses_olc_dosya(str(p))
    assert abs(lufs - wk.TTS_HEDEF_LUFS) < 0.7
    assert tp <= wk.TTS_TAVAN_DBTP + 0.3


def test_kazanc_sinirlari(wk):
    assert wk._tts_kazanci(None) == 0.0
    assert wk._tts_kazanci((-60.0, -40.0)) == 0.0            # +42 dB: ölçüm hatası sayılır
    assert wk._tts_kazanci((-24.6, -12.0)) == pytest.approx(6.6)
    assert wk._tts_kazanci((-30.0, -4.0)) == pytest.approx(2.5)  # tepe tavanı: -1.5 - (-4)


def test_sarmalayici_basarisiz_tts_ye_dokunmaz(wk, tmp_path, monkeypatch):
    cagri = []
    monkeypatch.setattr(wk, "_tts_worker_ham", lambda *a, **k: subprocess.CompletedProcess(a, 1, "", "hata"))
    monkeypatch.setattr(wk, "_tts_seviye_esitle", lambda p: cagri.append(p))
    r = wk._tts_worker("x", str(tmp_path / "o.wav"), "tr", 0.5, 0.5, "tts.py")
    assert r.returncode == 1 and not cagri


def test_sarmalayici_esitleme_hatasi_tts_yi_dusurmez(wk, tmp_path, monkeypatch):
    out = tmp_path / "o.wav"
    out.write_bytes(b"x")
    monkeypatch.setattr(wk, "_tts_worker_ham", lambda *a, **k: subprocess.CompletedProcess(a, 0, "", ""))
    monkeypatch.setattr(wk, "_tts_seviye_esitle", lambda p: (_ for _ in ()).throw(RuntimeError("boom")))
    assert wk._tts_worker("x", str(out), "tr", 0.5, 0.5, "tts.py").returncode == 0
