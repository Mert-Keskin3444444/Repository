"""FAZ C QC kalibrasyonu (12 Ara): CLIP eşiği 0.15, turbo modda yalnız kritik hatada en çok 1 re-roll,
çökmüş (siyah/beyaz) video tespiti. Sinema modu değişmedi."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"
sys.path.insert(0, str(RUNPOD))
import qc_kapisi as q  # noqa: E402

FFMPEG = shutil.which("ffmpeg") is not None
THR = dict(q.DEFAULT_THRESHOLDS)


def test_clip_esigi_015_ve_dusuk_kalite_esigi_altinda():
    assert q.DEFAULT_THRESHOLDS["align_min"] == 0.15
    # sinema kalitesindeki gerçek klipler 0.190-0.194 aldı: artık prompt_mismatch sayılmaz
    assert 0.190 >= q.DEFAULT_THRESHOLDS["align_min"]
    assert q.LOW_QUALITY_MIN_SCORE < q.DEFAULT_THRESHOLDS["align_min"]
    zincir = (RUNPOD / "zincir.py").read_text(encoding="utf-8")
    assert f"_LOW_QUALITY_MIN_SCORE = {q.LOW_QUALITY_MIN_SCORE}" in zincir   # iki kopya senkron


@pytest.mark.parametrize("hata,kritik", [
    ("black_screen: 90% kare siyah", True), ("white_screen: 80% kare beyaz", True),
    ("zero_bytes", True), ("ffprobe_failed", True), ("file_not_found", True),
    ("blurry: 20.0 > 15.0", False), ("prompt_mismatch: 0.120 < 0.15", False),
    ("flicker_detected: 9.0% > 5.0%", False), ("head_cropped", False),
    ("vision_qc_error: RuntimeError", False),
])
def test_kritik_hata_siniflamasi(hata, kritik):
    assert q.kritik_hata_var({"errors": [hata]}) is kritik


def test_reroll_karari_sinema_degismedi():
    kaldi = {"reroll": True, "errors": ["blurry: 20 > 15"]}
    assert q.reroll_karari(kaldi, 1) and not q.reroll_karari(kaldi, q.MAX_RETRY)


def test_reroll_karari_turbo_yalniz_kritik_ve_en_cok_bir():
    bulanik = {"reroll": True, "errors": ["blurry: 20 > 15"]}
    siyah = {"reroll": True, "errors": ["black_screen: 100% kare siyah"]}
    assert q.TURBO_MAX_RETRY == 1
    assert not q.reroll_karari(bulanik, 1, turbo=True)
    assert q.reroll_karari(siyah, 1, turbo=True)
    assert not q.reroll_karari(siyah, 2, turbo=True, max_deneme=9)   # ilk üretim + en çok 1 re-roll
    assert not q.reroll_karari({"reroll": False, "errors": []}, 1, turbo=True)


def test_check_collapse_parlaklik_dizisinden():
    assert q.check_collapse({"pass": True}, THR)["skipped"]           # ölçüm yok -> atlanır
    assert q.check_collapse({"black_pct": 10.0, "white_pct": 0.0}, THR)["pass"]
    r = q.check_collapse({"black_pct": 95.0, "white_pct": 0.0}, THR)
    assert not r["pass"] and r["error"].startswith("black_screen")
    r = q.check_collapse({"black_pct": 0.0, "white_pct": 60.0}, THR)
    assert not r["pass"] and r["error"].startswith("white_screen")


def _klip(tmp_path, ad, kaynak):
    yol = tmp_path / f"{ad}.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", kaynak, "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(yol)], check=True)
    return str(yol)


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg yok")
def test_gercek_siyah_video_cokmus_sayilir_normal_video_gecer(tmp_path, monkeypatch):
    monkeypatch.setattr(q, "check_sharpness", lambda *a, **k: {"pass": True})
    siyah = q.run_vision_qc(_klip(tmp_path, "siyah", "color=c=black:s=320x180:r=30:d=2"))
    assert not siyah["pass"] and siyah["reroll"] and q.kritik_hata_var(siyah)
    assert siyah["checks"]["collapse"]["black_pct"] == 100.0
    normal = q.run_vision_qc(_klip(tmp_path, "normal", "testsrc=s=320x180:r=30:d=2"))
    assert normal["checks"]["collapse"]["pass"] and not q.kritik_hata_var(normal)


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg yok")
def test_karanlik_gece_sahnesi_siyah_sayilmaz(tmp_path):
    # koyu ama içerikli kare (YAVG ~35): gece sahnesi çökmüş sayılmamalı
    yol = _klip(tmp_path, "gece", "testsrc=s=320x180:r=30:d=2,eq=brightness=-0.35")
    r = q.check_collapse(q.check_flicker(yol, THR), THR)
    assert r["pass"], r


def test_zincir_turbo_sarmalayici_kaynakta():
    s = (RUNPOD / "workers.py").read_text(encoding="utf-8")
    assert "turbo=not turbo_kapali" in s
    assert "qc_kapisi.kritik_hata_var(sonuc)" in s
    sm = (RUNPOD / "server_main.py").read_text(encoding="utf-8")
    assert 'workers.vision_reroll(vision, deneme, turbo=not bool(getattr(req, "sinema", False)))' in sm
