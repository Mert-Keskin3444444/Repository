"""planlayici.py karakter/isik kurallarini kanon.py'den alir, elle yazmaz.

mert'in kurali: "iki yerde farkli tarif kalmasin".  Bu testler planlayici'nin
metni kopyalamadigini, kanon.py'den turettigini dogrular; kanon degisince
planlayici kendiliginden degisir, degismezse bu testler duser.
"""
import importlib.util
import re
import sys
from pathlib import Path

import pytest

VIDEO = Path(__file__).parent.parent / "video"
KANON_YOL = VIDEO / "son_fener" / "kanon.py"


def _yukle(ad, yol):
    spec = importlib.util.spec_from_file_location(ad, yol)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def kanon():
    return _yukle("son_fener_kanon", KANON_YOL)


@pytest.fixture(scope="module")
def P():
    sys.path.insert(0, str(VIDEO))
    try:
        import otonom.planlayici as P
    finally:
        if sys.path and sys.path[0] == str(VIDEO):
            sys.path.pop(0)
    return P


def _cumle(parca):
    return parca.replace(" that ", " ", 1)


def test_kanon_dosyasi_var():
    assert KANON_YOL.exists(), "planlayici kanon.py'ye bagli; dosya eksik"


def test_planlayici_kanonu_yukluyor(P, kanon):
    assert P.kanon.PIT_TARIFI == kanon.PIT_TARIFI


def test_govde_kurali_kanondan_turuyor(P, kanon):
    assert _cumle(kanon.GOVDE_KURALI) in P.GOVDE_KURALI
    assert P.GOVDE_KURALI.startswith("The hero's ")
    assert P.GOVDE_KURALI.endswith(".")


def test_masal_ifadesi_kanonun_birebir_cumle_hali(P, kanon):
    assert P.IFADE["masal"] == _cumle(kanon.IFADE_KURALI)


@pytest.mark.parametrize("tema", ["masal", "komedi", "korku", "bilimkurgu"])
def test_her_tema_kanon_iskeletini_koruyor(P, tema):
    metin = P.IFADE[tema]
    assert metin.startswith("eyes are always ")
    assert " expression" in metin


def test_ay_ifadesi_kanondan(P, kanon):
    for tema, zamanlar in P.ISIK_KILIDI.items():
        for zaman, metin in zamanlar.items():
            if "moon" in metin:
                assert kanon.AY_KURALI in metin, (tema, zaman)


def test_abartili_ay_deseni_kanondan(P, kanon):
    assert P.ABARTILI_ISIK == kanon.ABARTILI_AY.pattern


def test_elle_yazilmis_kopya_kalmadi():
    """Kanon metinleri planlayici.py'de duz string olarak gecmemeli."""
    kaynak = (VIDEO / "otonom" / "planlayici.py").read_text(encoding="utf-8")
    for yasak in ("soft pale moon with a gentle glow",
                  "eyes are always wide, round and friendly with a cheerful curious expression",
                  "glowing full moon|bright full moon"):
        assert yasak not in kaynak, "kanon metni elle kopyalanmis: %r" % yasak


def test_kanon_bozulursa_acik_hata(P, kanon, monkeypatch):
    """Kanon beklenen bicimden cikarsa sessizce yanlis metin uretilmesin."""
    with pytest.raises(ValueError):
        P._cumle("eyes are always wide")          # ' that ' yok
    with pytest.raises(ValueError):
        monkeypatch.setattr(P.kanon, "IFADE_KURALI", "eyes that are bambaska")
        P._ifade_varyanti("wide, round and friendly", "cheerful playful")


def test_uretilen_promptta_olumsuz_kisit_yok(P):
    """CFG=1'de 'no X' X'i cagirir; kanon metni de dahil hicbiri olumsuz olmamali."""
    for tema in ("masal", "komedi", "korku", "bilimkurgu"):
        for metin in (P.GOVDE_KURALI, P.IFADE[tema]):
            assert not re.search(r"\b(never|no|not|without)\b", metin), metin


def test_masal_gece_fener_isigi_kanondan(P, kanon):
    """Fener isigi ay gibi devlesmesin: planlayici kompakt parilti + ince isin kuralini kanondan alir."""
    assert kanon.FENER_GENEL in P.ISIK_KILIDI["masal"]["gece"]
    assert "warm golden lantern" not in P.ISIK_KILIDI["masal"]["gece"]


def test_uretilen_prompt_kanon_kafa_ve_renk_kurallarini_tasiyor(P, kanon):
    plan = P.planla("Bir robot gece fenerin isigini takip eder", tema="masal",
                    karakter="Pit, turuncu kucuk robot", bolum_no=1, llm="kapali",
                    log=lambda *a, **k: None)
    assert P.dogrula(plan) == []
