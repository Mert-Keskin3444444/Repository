"""ERR-FOX-04 QC hard-fail, 0.5s örnekleme ve Veto Kuralı testleri.

Protokol V3.1 FMEA regresyon testi paketi:
  TEST 1: audio_bekleniyor=True + ses akışı yok → HARD FAIL
  TEST 2: Veto Kuralı — görsel 9.5/10 ama P0 var → RED
  TEST 3: Veto Kuralı — P0/P1 yok → ONAYLANDI
  TEST 4: 0.5s kare listesi çıkarımı doğru mu (5sn → 10-11 timestamp)
  TEST 5: Sessizlik %90+ → AUDIO_90PCT_SILENT P0
  TEST 6: Ses-görüntü uyumsuzluğu > 0.35s → P1 AUDIO_VIDEO_DESYNC
"""
import json
import sys
from pathlib import Path
from unittest.mock import patch, MagicMock

import pytest

RUNPOD_DIR = Path(__file__).parent.parent / "video" / "runpod"
sys.path.insert(0, str(RUNPOD_DIR))

import qc_kapisi


# ---------------------------------------------------------------------------
# TEST 1: audio_bekleniyor=True + audio_stream_count=0 → HARD FAIL
# ---------------------------------------------------------------------------

def test_ses_bekleniyor_ama_sessiz_hard_fail():
    """check_audio: ses bekleniyor ama video'da hiç ses akışı yok → pass=False."""
    def fake_run(cmd, timeout=25):
        if "ffprobe" in cmd[0] and "-select_streams" in cmd and "a" in cmd:
            # Ses akışı yok → boş liste
            return json.dumps({"streams": []}), "", 0
        return "", "", 0

    with patch.object(qc_kapisi, "_run", side_effect=fake_run):
        sonuc = qc_kapisi.check_audio("fake.mp4", qc_kapisi.DEFAULT_THRESHOLDS,
                                       audio_bekleniyor=True)

    assert sonuc["pass"] is False
    assert sonuc.get("has_audio") is False
    assert "audio_stream_missing" in sonuc.get("error", "")


# ---------------------------------------------------------------------------
# TEST 2: Veto Kuralı — görsel 9.5/10 ama P0 var → RED
# ---------------------------------------------------------------------------

def test_veto_p0_var_gorsel_yuksek_olsa_bile_red():
    """veto_kuralı_uygula: P0 (AUDIO_STREAM_ZERO) varsa 9.5/10 görsel skor olsa da RED."""
    qc_sonuclari = {
        "yanlis_cozunurluk": False,
        "yanlis_fps": False,
        "anomali_sayisi": 0,
    }
    audio_qc = {
        "audio_stream_count": 0,
        "audio_bekleniyor": True,
        "sessizlik_yuzdesi": 0,
        "ses_goruntuyu_asıyor_sn": 0,
    }
    vision_score = 9.5

    sonuc = qc_kapisi.veto_kuralı_uygula(qc_sonuclari, audio_qc, vision_score)

    assert sonuc["karar"] == "RED"
    assert sonuc["veto"] is True
    assert "AUDIO_STREAM_ZERO" in sonuc["p0"]
    assert sonuc["vizyon_skoru"] == 9.5


# ---------------------------------------------------------------------------
# TEST 3: Veto Kuralı — P0/P1 yok → ONAYLANDI
# ---------------------------------------------------------------------------

def test_veto_p0_p1_yok_onaylandi():
    """veto_kuralı_uygula: P0/P1 hata yoksa karar ONAYLANDI."""
    qc_sonuclari = {
        "yanlis_cozunurluk": False,
        "yanlis_fps": False,
        "anomali_sayisi": 0,
    }
    audio_qc = {
        "audio_stream_count": 1,
        "audio_bekleniyor": True,
        "sessizlik_yuzdesi": 10,
        "ses_goruntuyu_asıyor_sn": 0.1,
    }
    vision_score = 8.0

    sonuc = qc_kapisi.veto_kuralı_uygula(qc_sonuclari, audio_qc, vision_score)

    assert sonuc["karar"] == "ONAYLANDI"
    assert sonuc["veto"] is False
    assert sonuc["p0"] == []
    assert sonuc["p1"] == []


# ---------------------------------------------------------------------------
# TEST 4: 0.5s kare listesi çıkarımı doğru mu (5sn video → 10-11 timestamp)
# ---------------------------------------------------------------------------

def test_kare_listesi_05s_araliklarla():
    """_kare_listesi_al: 5 saniyelik video → 10-11 timestamp döner, 0.5s aralıklı."""
    ffprobe_cikti = json.dumps({
        "streams": [
            {
                "codec_type": "video",
                "duration": "5.0",
                "width": 1080,
                "height": 1920,
            }
        ]
    })

    def fake_run(cmd, timeout=25):
        return ffprobe_cikti, "", 0

    with patch.object(qc_kapisi, "_run", side_effect=fake_run):
        timestamps = qc_kapisi._kare_listesi_al("fake.mp4", aralik_sn=0.5)

    # 5 / 0.5 = 10 adım, +1 (başlangıç) = 11 timestamp (0.0 dahil)
    assert 10 <= len(timestamps) <= 11
    # İlk timestamp 0.0
    assert timestamps[0] == 0.0
    # Her aralık 0.5s
    if len(timestamps) >= 2:
        aralik = round(timestamps[1] - timestamps[0], 2)
        assert aralik == 0.5


# ---------------------------------------------------------------------------
# TEST 5: Sessizlik %90+ → AUDIO_90PCT_SILENT P0
# ---------------------------------------------------------------------------

def test_sessizlik_yuzde_90_hard_fail():
    """veto_kuralı_uygula: sessizlik_yuzdesi > 90 → AUDIO_90PCT_SILENT P0 → RED."""
    qc_sonuclari = {
        "yanlis_cozunurluk": False,
        "yanlis_fps": False,
        "anomali_sayisi": 0,
    }
    audio_qc = {
        "audio_stream_count": 1,
        "audio_bekleniyor": True,
        "sessizlik_yuzdesi": 95,  # %95 sessizlik → P0
        "ses_goruntuyu_asıyor_sn": 0,
    }
    vision_score = 7.0

    sonuc = qc_kapisi.veto_kuralı_uygula(qc_sonuclari, audio_qc, vision_score)

    assert sonuc["karar"] == "RED"
    assert sonuc["veto"] is True
    assert "AUDIO_90PCT_SILENT" in sonuc["p0"]


# ---------------------------------------------------------------------------
# TEST 6: Ses-görüntü uyumsuzluğu > 0.35s → P1 AUDIO_VIDEO_DESYNC
# ---------------------------------------------------------------------------

def test_ses_goruntuyu_asiyor_p1():
    """veto_kuralı_uygula: ses-görüntü uyumsuzluğu 0.35s üstüyse → P1 AUDIO_VIDEO_DESYNC → RED."""
    qc_sonuclari = {
        "yanlis_cozunurluk": False,
        "yanlis_fps": False,
        "anomali_sayisi": 0,
    }
    audio_qc = {
        "audio_stream_count": 1,
        "audio_bekleniyor": True,
        "sessizlik_yuzdesi": 5,
        "ses_goruntuyu_asıyor_sn": 0.5,  # 0.5s > 0.35s eşiği → P1
    }
    vision_score = 8.5

    sonuc = qc_kapisi.veto_kuralı_uygula(qc_sonuclari, audio_qc, vision_score)

    assert sonuc["karar"] == "RED"
    assert sonuc["veto"] is True
    assert "AUDIO_VIDEO_DESYNC" in sonuc["p1"]
    # P1 hatası veto için yeterli, P0 listesi boş olabilir
    assert sonuc["p0"] == []
