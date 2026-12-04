"""lora_veri_hazirla.py: webm/mkv kaynakların süresi okunabilmeli."""

import importlib.util
import json
from pathlib import Path

YOL = Path(__file__).resolve().parents[1] / "video" / "runpod" / "lora_veri_hazirla.py"


def _yukle():
    spec = importlib.util.spec_from_file_location("lora_veri_hazirla", YOL)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _sahte(monkeypatch, m, cikti):
    monkeypatch.setattr(m.subprocess, "check_output",
                        lambda cmd, stderr=None: json.dumps(cikti).encode())


def test_webm_mkv_akis_suresi_yoksa_format_suresi(monkeypatch):
    m = _yukle()
    # webm/mkv: akışta duration yok, sadece format'ta var (ffprobe gerçek çıktısı)
    _sahte(monkeypatch, m, {"streams": [{"codec_type": "video"}],
                            "format": {"duration": "7.000000"}})
    assert m.ffmpeg_duration("v.webm") == 7.0


def test_mp4_akis_suresi_oncelikli(monkeypatch):
    m = _yukle()
    _sahte(monkeypatch, m, {"streams": [{"codec_type": "audio", "duration": "9.0"},
                                        {"codec_type": "video", "duration": "6.5"}],
                            "format": {"duration": "9.0"}})
    assert m.ffmpeg_duration("v.mp4") == 6.5


def test_sure_hic_yoksa_sifir(monkeypatch):
    m = _yukle()
    _sahte(monkeypatch, m, {"streams": [{"codec_type": "video"}], "format": {}})
    assert m.ffmpeg_duration("v.mkv") == 0.0
