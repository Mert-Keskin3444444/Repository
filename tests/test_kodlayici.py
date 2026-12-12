"""kodlayici.py: son kodlamada NVENC varsa GPU, yoksa libx264 (eski davranış). GPU'suz."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"
sys.path.insert(0, str(RUNPOD))
import kodlayici  # noqa: E402


@pytest.fixture(autouse=True)
def _temiz(monkeypatch):
    monkeypatch.delenv("STUDYO_NVENC", raising=False)
    kodlayici._nvenc_onbellek.cache_clear()
    yield
    kodlayici._nvenc_onbellek.cache_clear()


def test_nvenc_yoksa_libx264_eski_argumanlar(monkeypatch):
    monkeypatch.setattr(kodlayici, "_nvenc_dene", lambda ff: False)
    assert kodlayici.video_kodlayici(16, "medium") == ["-c:v", "libx264", "-preset", "medium", "-crf", "16"]


def test_nvenc_varsa_sabit_kalite_gpu(monkeypatch):
    monkeypatch.setattr(kodlayici, "_nvenc_dene", lambda ff: True)
    args = kodlayici.video_kodlayici(18, "slow")
    assert args[:2] == ["-c:v", "h264_nvenc"]
    assert args[args.index("-cq") + 1] == "18"
    assert args[args.index("-b:v") + 1] == "0"  # bit hızı tavanı yok: gerçek sabit kalite
    assert args[args.index("-preset") + 1] == "p5"
    assert "libx264" not in args and "-crf" not in args


def test_ortamla_kapatilir_deneme_yapilmaz(monkeypatch):
    cagri = []
    monkeypatch.setattr(kodlayici, "_nvenc_dene", lambda ff: cagri.append(ff) or True)
    monkeypatch.setenv("STUDYO_NVENC", "0")
    assert kodlayici.video_kodlayici(16)[1] == "libx264"
    assert cagri == []


def test_deneme_surec_basina_bir_kez(monkeypatch):
    cagri = []
    monkeypatch.setattr(kodlayici, "_nvenc_dene", lambda ff: cagri.append(ff) or False)
    for _ in range(5):
        kodlayici.video_kodlayici(16)
    assert cagri == ["ffmpeg"]


def test_ffmpeg_yoksa_dusmez():
    assert kodlayici._nvenc_dene("/olmayan/ffmpeg") is False


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_secilen_argumanlar_gercekten_kodlar(tmp_path):
    """Bu makinede hangisi seçilirse (GPU'suz CI: libx264) gerçek bir kodlama başarılı olmalı."""
    out = tmp_path / "o.mp4"
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        "testsrc=size=320x240:rate=60:d=0.5", *kodlayici.video_kodlayici(16, "ultrafast"),
                        "-pix_fmt", "yuv420p", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert out.stat().st_size > 0


def test_son_kodlamalar_kodlayiciyi_kullanir():
    """hd60 ve rife_interp'in son kodlaması sabit libx264 değil, kodlayıcı seçimi; betik pod'a indirilir."""
    hd = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    ri = (RUNPOD / "rife_interp.py").read_text(encoding="utf-8")
    assert '*_video_kodlayici(16, a.preset), "-pix_fmt"' in hd
    assert "*_video_kodlayici(a.crf, a.preset)," in ri
    assert '"-c:v", "libx264", "-preset", a.preset' not in hd + ri
    sh = (RUNPOD / "sunucu_baslat.sh").read_text(encoding="utf-8")
    assert "kodlayici.py" in next(s for s in sh.splitlines() if s.startswith("for B in hd60.py"))
