"""GenerateRequest motor/tts_stil alanları ve UI string testleri."""
import sys, os
import pytest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

needs_torch = pytest.mark.skipif(
    pytest.importorskip.__module__ and not __import__("importlib").util.find_spec("torch"),
    reason="torch yok (GPU'suz CI)"
)


@needs_torch
def test_generate_request_motor_varsayilan():
    from video.runpod.server_main import GenerateRequest
    r = GenerateRequest(prompt="test")
    assert r.motor == "oto"
    assert r.tts_stil is None


@needs_torch
def test_generate_request_motor_secimi():
    from video.runpod.server_main import GenerateRequest
    r = GenerateRequest(prompt="test", motor="voxcpm2", tts_stil="sakin belgesel")
    assert r.motor == "voxcpm2"
    assert r.tts_stil == "sakin belgesel"


@needs_torch
def test_generate_request_motor_chatterbox():
    from video.runpod.server_main import GenerateRequest
    r = GenerateRequest(prompt="test", motor="chatterbox")
    assert r.motor == "chatterbox"
    assert r.tts_stil is None


def test_ui_ses_kart_mevcut():
    from video.runpod.ui import _HTML
    assert 'id="ses-kart"' in _HTML
    assert 'id="motor-row"' in _HTML
    assert 'id="ses-profil"' in _HTML
    assert 'sesProfilYukle' in _HTML


def test_ui_motor_secenekleri_mevcut():
    from video.runpod.ui import _HTML
    for motor in ("oto", "voxcpm2", "trendyol", "chatterbox"):
        assert f'value="{motor}"' in _HTML


def test_ui_generate_motor_gonderiliyor():
    from video.runpod.ui import _HTML
    assert "motor" in _HTML
    assert "sesProfilVal" in _HTML or "ses-profil" in _HTML
