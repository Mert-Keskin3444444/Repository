"""video/telegram birim testleri (ağ ve GPU gerekmez)."""

import io
import json
import sys
import urllib.error
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
if str(KOK) not in sys.path:
    sys.path.insert(0, str(KOK))

from video.telegram import bot, runpod_kontrol  # noqa: E402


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


@pytest.fixture
def runpod(monkeypatch):
    """Adres sonu -> yanıt (sözlük ya da HTTP kodu); listede olmayan adres bağlantı hatası verir. Döner: (yanıtlar, giden istekler)."""
    yanitlar, giden = {}, []

    def ac(istek, timeout):
        adres = istek.full_url.split("api.runpod.io/")[1].split("?")[0]
        giden.append((adres, istek.data and json.loads(istek.data)))
        yanit = yanitlar.get(adres)
        if yanit is None:
            raise urllib.error.URLError("koptu")
        if isinstance(yanit, int):
            raise urllib.error.HTTPError(istek.full_url, yanit, "ret", {}, None)
        return io.BytesIO(json.dumps(yanit).encode())

    monkeypatch.setattr(runpod_kontrol.urllib.request, "urlopen", ac)
    monkeypatch.setenv("RUNPOD_API_KEY", "gizli-anahtar")
    return yanitlar, giden


def test_runpod_hatasi_basari_gibi_gosterilmez(runpod):
    runpod[0].update({"v2/pods": 403, "v2/pods/p1/action": 404, "graphql": {"errors": [{"message": "pod not found"}], "data": {"podStop": None}}})
    for komut in ("/kapat p1", "/durum"):
        metin = bot.komut_isle(komut)
        assert "pod not found" in metin
        assert "$0" not in metin


def test_durum_yeni_baglantidan_okunur(runpod):
    yanitlar, giden = runpod
    yanitlar.update({"v2/billing/balance": {"balanceAmount": 4.567}, "v2/pods": {"pods": [{"id": "p1", "name": "a", "status": "RUNNING"}, {"id": "p2", "name": "b", "status": "TERMINATED"}]}})
    assert runpod_kontrol.bakiye_ve_podlar() == {"bakiye": 4.57, "podlar": [{"id": "p1", "name": "a", "desiredStatus": "RUNNING"}]}
    assert all(adres.startswith("v2/") for adres, _ in giden)


def test_durum_eski_yola_duser_ve_okunamayan_bakiye_sifir_gorunmez(runpod):
    ben = {"clientBalance": 3, "pods": [{"id": "p1", "name": "a", "desiredStatus": "EXITED"}]}
    runpod[0].update({"v2/billing/balance": 403, "graphql": {"data": {"myself": ben}}})
    assert runpod_kontrol.bakiye_ve_podlar() == {"bakiye": 3.0, "podlar": ben["pods"]}
    ben["clientBalance"] = None
    assert "$0" not in bot.komut_isle("/durum")


@pytest.mark.parametrize("yanitlar, son", [
    ({"v2/pods/p1/action": {"status": "EXITED"}}, "v2/pods/p1/action"),
    ({"v2/pods/p1/action": 409, "v2/pods/p1": {"status": "EXITED"}}, "v2/pods/p1"),        # zaten duruyordu
    ({"v2/pods/p1": {"status": "EXITED"}}, "v2/pods/p1"),                                   # yanıt yolda kayboldu
    ({"v2/pods/p1/action": 403, "graphql": {"data": {"podStop": {"desiredStatus": "EXITED"}}}}, "graphql"),
])
def test_pod_durdurma_yollari(runpod, yanitlar, son):
    runpod[0].update(yanitlar)
    assert runpod_kontrol.pod_durdur(" p1 ") == "EXITED"
    assert runpod[1][0] == ("v2/pods/p1/action", {"action": "stop"})
    assert runpod[1][-1][0] == son


def test_durmayan_pod_durdu_denmez_ve_anahtar_gorunmez(runpod):
    calisiyor = {"v2/pods/p1/action": {"status": "RUNNING"}, "v2/pods/p1": {"status": "RUNNING"}}
    for yanitlar in (calisiyor, {**calisiyor, "graphql": {"data": {"podStop": {"desiredStatus": "RUNNING"}}}}, {}):
        runpod[0].clear()
        runpod[0].update(yanitlar)
        metin = bot.komut_isle("/kapat p1")
        assert "durdurulamadı" in metin and "$0" not in metin and "gizli-anahtar" not in metin
