"""Madde 3C: dikey (9:16) bayrağı uçtan uca. A/B v3'te ab07/ab17 'Vertical video' promptları
832x480 yatay üretilmişti: sunucuda boyut hep yataydı, istekte yön alanı yoktu."""
import importlib.util
import json
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
RUNPOD = KOK / "video" / "runpod"


def _yukle(ad, yol):
    spec = importlib.util.spec_from_file_location(ad, yol)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


cfg = _yukle("_cfg_dikey", RUNPOD / "config.py")


@pytest.mark.parametrize("cozunurluk,yatay,dikey", [
    ("sinema", (832, 480), (480, 848)),
    ("720p", (1280, 720), (720, 1280)),
    ("1080p", (1280, 720), (720, 1280)),  # hd60 -> 1080x1920 (0,75x kücültme)
    ("4k", (1280, 720), (720, 1280)),    # hd60 -> 2160x3840
])
def test_uretim_boyutu(cozunurluk, yatay, dikey):
    assert cfg.uretim_boyutu(cozunurluk) == yatay
    assert cfg.uretim_boyutu(cozunurluk, True) == dikey
    for k in cfg.uretim_boyutu(cozunurluk, True):
        assert k % 16 == 0  # Wan 16'nın katı ister


def test_dikey_buyutme_hedefleri_hd60():
    """hd60 yönü kaynaktan alır: dikey kaynak 1080x1920 / 2160x3840 olur."""
    kaynak = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    assert '"1080p": (1920, 1080)' in kaynak and '"4k": (3840, 2160)' in kaynak
    assert "tw, th = (_uzun, _kisa) if w >= h else (_kisa, _uzun)" in kaynak


@pytest.mark.parametrize("metin,beklenen", [
    ("Vertical video, full shot, a young man dances", True),
    ("Stüdyoda dans eden kadın (dikey)", True),
    ("Dans eden genç (dikey, shorts)", True),
    ("dikey video: kahve dökülüyor", True),
    ("9:16 formatında sahil", True),
    ("Reels için yürüyen kadın", True),
    ("dikey bir uçurumun kenarında duran adam", False),
    ("dikey kayalıklar arasında akan nehir", False),
    ("gün batımında sahil", False),
])
def test_prompttan_dikey_algilama(metin, beklenen):
    assert cfg.dikey_mi(metin) is beklenen


def test_sunucu_istek_alani_ve_otomatik_algilama():
    s = (RUNPOD / "server_main.py").read_text(encoding="utf-8")
    assert "dikey:         Optional[bool] = None" in s
    assert s.count('config.uretim_boyutu("sinema" if req.sinema else req.resolution, _dikey_istek(req))') == 2
    assert "width, height = 832, 480" not in s and "width, height = 1280, 720" not in s


def test_ab_uret_dikey_gonderir():
    s = (KOK / "video" / "ab_uret.py").read_text(encoding="utf-8")
    assert '"dikey":      "vertical video" in prompt.lower()' in s


def test_arayuz_dikey_kutusu():
    """Faz I: eski tek checkbox yerine Format segmented pill (16:9 Yatay / 9:16 Shorts)."""
    s = (RUNPOD / "ui.py").read_text(encoding="utf-8")
    assert 'name="format"' in s and 'value="dikey"' in s and 'value="yatay"' in s
    assert "body.dikey=true" in s


@pytest.mark.parametrize("cozunurluk,w,h", [("1080p", 1080, 1920), ("4k", 2160, 3840), ("480p", 480, 848)])
def test_qc_dikey_cikti_dusuk_cozunurluk_sayilmaz(monkeypatch, cozunurluk, w, h):
    """Dikey 1080x1920, yatay 1920x1080 hedefiyle kıyaslanınca %56 çıkıp QC'den kalıyordu."""
    qc = _yukle("_qc_dikey", RUNPOD / "qc_kapisi.py")
    monkeypatch.setattr(qc, "_run", lambda *a, **k: (json.dumps({"streams": [{"width": w, "height": h}]}), "", 0))
    r = qc.check_resolution("x.mp4", cozunurluk, {"eff_res_min_pct": 80.0})
    assert r["pass"] and r["target_wh"] == sorted(r["target_wh"]), json.dumps(r)


def test_qc_yatay_hedef_degismez(monkeypatch):
    qc = _yukle("_qc_yatay", RUNPOD / "qc_kapisi.py")
    monkeypatch.setattr(qc, "_run", lambda *a, **k: (json.dumps({"streams": [{"width": 480, "height": 272}]}), "", 0))
    r = qc.check_resolution("x.mp4", "1080p", {"eff_res_min_pct": 80.0})
    assert not r["pass"] and r["target_wh"] == [1920, 1080]
