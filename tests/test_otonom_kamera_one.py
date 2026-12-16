"""Kamera hareketi promptun ortasina gomulmez: isik kilidinden hemen sonra, en basta.

mert'in kurali (Son Fener 1. bolum sonrasi): Wan 2.1 kamera hareketini ancak basa yakin
yazilinca net uygular; 1. bolumde "kamera iniyor" cumlesi eylem metninin icinde kaldigi icin
uygulanmadi ve kamera sabit kaldi.  planlayici.py bu kurali uretimde de dogrulamada da uygular.
"""
import re
import sys
from pathlib import Path

import pytest

VIDEO = Path(__file__).parent.parent / "video"


@pytest.fixture(scope="module")
def P():
    sys.path.insert(0, str(VIDEO))
    try:
        import otonom.planlayici as P
    finally:
        if sys.path and sys.path[0] == str(VIDEO):
            sys.path.pop(0)
    return P


def _sessiz(*a, **k):
    pass


def test_kamera_cumlesi_basa_tasinir_ve_hicbir_cumle_kaybolmaz(P):
    eylem = ("The hero walks out of the door. The camera slowly pushes in toward the hero. "
             "Warm light spills across the grass.")
    kamera, kalan = P.kamera_one_al(eylem, "yakin")
    assert kamera == "The camera slowly pushes in toward the hero."
    assert kalan == "The hero walks out of the door. Warm light spills across the grass."
    assert set((kamera + " " + kalan).split()) == set(eylem.split())


def test_kamera_yoksa_cekim_tipine_gore_varsayilan_eklenir(P):
    for kadraj in ("uzak", "genis", "yakin"):
        kamera, kalan = P.kamera_one_al("The hero smiles.", kadraj)
        assert kamera == P.KAMERA_VARSAYILAN[kadraj]
        assert kalan == "The hero smiles."
        assert re.search(P.KAMERA_DESENI, kamera, re.I)


def test_varsayilan_kamera_cumlelerinde_olumsuz_sozcuk_yok(P):
    for metin in P.KAMERA_VARSAYILAN.values():
        assert not re.search(r"\b(never|no|not|without)\b", metin, re.I), metin


@pytest.mark.parametrize("tema", ["masal", "komedi", "korku", "bilimkurgu"])
def test_uretilen_her_klipte_kamera_kilitten_hemen_sonra(P, tema):
    plan = P.planla("Bir robot gece fenerin isigini takip eder", tema=tema,
                    karakter="Pit, turuncu kucuk robot", bolum_no=1, llm="kapali", log=_sessiz)
    assert P.dogrula(plan) == []
    for c in plan["prompts"]:
        sonrasi = c["prompt"].split(P.KILIT_KURALI, 1)[1][:300]
        assert re.search(P.KAMERA_DESENI, sonrasi, re.I), c["id"]


def test_dogrulayici_ortaya_gomulu_kamerayi_yakalar(P):
    plan = P.planla("Bir robot gece fenerin isigini takip eder", tema="masal",
                    karakter="Pit, turuncu kucuk robot", bolum_no=1, llm="kapali", log=_sessiz)
    c = plan["prompts"][0]
    onde = c["prompt"].split(P.KILIT_KURALI, 1)[1][:300]
    kamera = re.search(r"The camera makes a[^.]*\.", onde).group(0)
    # kamera cumlesini basa yakin yerden alip Mood: sonrasina gom
    c["prompt"] = c["prompt"].replace(kamera, "", 1).replace(
        "Mood:", "The camera pushes in. Mood:", 1)
    hatalar = P.dogrula(plan)
    assert any("kamera hareketi" in h and c["id"] in h for h in hatalar), hatalar
