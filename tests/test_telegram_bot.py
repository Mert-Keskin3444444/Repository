"""video/telegram birim testleri (ağ ve GPU gerekmez)."""

import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
if str(KOK) not in sys.path:
    sys.path.insert(0, str(KOK))

from video.telegram import bot  # noqa: E402


def test_yardim_komutu():
    yanit = bot.komut_isle("/yardim")
    assert "/durum" in yanit
    assert "/kapat" in yanit
    assert "/kuyruk" in yanit


def test_kapat_komutu_pod_durdur_cagirir(monkeypatch):
    cagrilar = []
    monkeypatch.setattr(bot, "pod_durdur", lambda pid: (cagrilar.append(pid), "EXITED")[1])
    yanit = bot.komut_isle("/kapat fw1rvzdzx1grxk")
    assert cagrilar == ["fw1rvzdzx1grxk"]
    assert "EXITED" in yanit


def test_onayla_arguman_eksik():
    yanit = bot.komut_isle("/onayla")
    assert "Kullanım:" in yanit


def test_runpod_hatasi_basari_gibi_gosterilmez(monkeypatch):
    import io
    from video.telegram import runpod_kontrol

    yanit = b'{"errors": [{"message": "pod not found"}], "data": {"podStop": null}}'
    monkeypatch.setattr(runpod_kontrol.urllib.request, "urlopen", lambda *a, **k: io.BytesIO(yanit))
    monkeypatch.setenv("RUNPOD_API_KEY", "x")
    for komut in ("/kapat p1", "/durum"):
        metin = bot.komut_isle(komut)
        assert "pod not found" in metin
        assert "$0" not in metin
