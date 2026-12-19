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
