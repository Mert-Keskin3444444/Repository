"""Klibe bakan göz: sorular klibin metninden çıkar, karar iki kusuru ayırır, model susarsa üretim durmaz."""
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "video"))
import otonom_klip_goz as goz  # noqa: E402

METIN = ("He swings the axe upward as he strikes the wooden beam. His eyes stay on the timber. The camera moves with the action. "
         "A man in his mid-forties. Key object: the axe, a steel head on a wooden handle.")
KLIP = np.zeros((121, 8, 6, 3), np.uint8)


@pytest.fixture(autouse=True)
def taze(monkeypatch):
    monkeypatch.setattr(goz, "_GOZ", goz._Goz())
    monkeypatch.setenv("MERT_ANA_PYTHON", sys.executable)


@pytest.mark.parametrize("nesne,soru", [
    ("the sulfur bottle, a short thick glass bottle", "a bottle"), ("the axe, a steel head", "an axe"), ("his old key to the tower, brass", "a key"),
    ("the camel hoofprints, round", "hoofprints"), ("a box of letters; red", "a box"), ("the compass", "a compass"), ("the Umbrella.", "an umbrella"),
])
def test_esya_model_gorebilecegi_adla_sorulur(nesne, soru):
    assert goz.sorular(f"He runs. Key object: {nesne}")[1] == ("esya", f"Can you see {soru} in this image?")


def test_kameraya_bakmasi_istenene_sorulmaz():
    assert [ad for ad, _ in goz.sorular(METIN)] == ["bakis", "esya"]
    for m in ("He walks. The camera follows him, turning slowly.", "He runs. Premium wildlife documentary look, long telephoto lens.", "He turns the wheel. The camera moves to the left."):
        assert [ad for ad, _ in goz.sorular(m)] == ["bakis"], m
    for m in ("The man speaks to the person standing beside the camera.", "She smiles warmly at the camera.", "He turns toward the viewer and nods.",
              "He looks straight into the lens.", "She waves to the camera.", "He faces the camera and bows."):
        assert goz.sorular(m) == [], m


@pytest.mark.parametrize("bakis,esya,kusur", [
    ([.04, .71, .68, .7, .5, .32], [.96, .9, .8, .6, .5, .4], ["bakis"]),            # sonda balta hâlâ yarı görünür
    ([.04, .1, .1, .1, .1, .1], [.96, .9, .76, .5, .32, .41], ["esya"]),             # balta kancaya döndü
    ([.9, .9, .93, .93, .87, .9], [], ["bakis"]),
    ([0, 0, 0, .44, .44, .76], [.96] * 6, ["bakis"]),                                # 31 Aralık 21.00: son iki saniye kameraya baktı
    ([.01, .01, .03, .74, .3, .64], [], ["bakis"]),                                  # 15.00: torununu kaldıran adam kameraya gülümsedi
    ([.03, .32, .18, .05, .27, .01], [], []),                                        # yürürken kameranın yanından bakıyor
    ([.95, .7, .1, .1, .3, .2], [.9] * 6, []),                                       # yalnız göz kayması
    ([0] * 6, [.3, .4, .3, .2, .1, .1], []),                                         # eşya baştan görünmüyor: söylenecek söz yok
    ([0] * 6, [.9, .9, .1, .1, .9, .9], []),                                         # el bir an önünü kapattı
])
def test_karar(bakis, esya, kusur):
    assert goz.karar({"bakis": bakis, "esya": esya}) == kusur


def _sahte(monkeypatch, tmp_path, govde):
    """Gerçek süreç, sahte model: istek ve yanıt gerçekten borudan geçer."""
    (tmp_path / "otonom_denetci.py").write_text(govde, encoding="utf-8")
    (tmp_path / "torch.py").write_text("class cuda:\n    is_available = staticmethod(lambda: False)\n", encoding="utf-8")
    ac = goz.subprocess.Popen

    def popen(komut, env, **k):
        kod = f"import sys; sys.path.insert(0, {str(tmp_path)!r}); sys.path.insert(1, {os.path.dirname(goz.__file__)!r}); import otonom_klip_goz as g; g._servis()"
        return ac([komut[0], "-c", kod], env=env, **k)
    monkeypatch.setattr(goz.subprocess, "Popen", popen)


def test_goz_bir_kez_acilir_ve_klipleri_sirayla_yanitlar(monkeypatch, tmp_path):
    pytest.importorskip("PIL")
    _sahte(monkeypatch, tmp_path, "def goz_yukle(cihaz):\n    print('kitaplık yazısı yanıta karışmaz')\n"
                                  "    return lambda g, soru: g.getpixel((0, 0))[0] / 100 if 'camera' in soru else .9\n")
    bakan = KLIP.copy()
    bakan[30:] = 80
    assert goz.bak(bakan, METIN) == ["bakis"] and goz.son_bakis() >= goz.BAKIS
    surec = goz._GOZ.surec
    assert goz.bak(KLIP, METIN) == [] and goz.son_bakis() < goz.BAKIS       # iki çizimden az bakanı seçilir
    assert goz._GOZ.surec is surec
    goz._GOZ.kapat()


@pytest.mark.parametrize("govde", ["def goz_yukle(cihaz):\n    raise MemoryError('yer yok')\n", "import os\nos._exit(3)\n", "import time\ntime.sleep(60)\n"])
def test_goz_acilmazsa_bir_kez_soylenir_sonra_sorulmaz(monkeypatch, tmp_path, govde):
    _sahte(monkeypatch, tmp_path, govde)
    monkeypatch.setattr(goz, "SURE", 3)
    with pytest.raises(RuntimeError, match="klip gözü"):
        goz.bak(KLIP, METIN)
    assert goz.bak(KLIP, METIN) == []
    assert goz._GOZ.surec.wait(5) is not None


def test_ana_python_yoksa_ya_da_kapatildiysa_bakilmaz(monkeypatch):
    monkeypatch.setenv("MERT_KLIP_GOZ", "0")
    assert goz.bak(KLIP, METIN) == []
    monkeypatch.delenv("MERT_KLIP_GOZ")
    monkeypatch.delenv("MERT_ANA_PYTHON")
    assert goz.bak(KLIP, METIN) == []
