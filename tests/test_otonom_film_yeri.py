"""Yan karakterin portresi filmin geçtiği ülkeyi ve çağı bilir: ortaçağ dökümhanesinin keşişi kimonolu çiziliyordu (31 Aralık provası)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video"))

import otonom_kareler as k  # noqa: E402

USTA = "A bell maker of seventy, a man with a long white beard, wearing a dark brown wool robe. "
KESIS = "the monk, a man of forty with a shaved face and short black hair, wearing a black wool habit with a rope belt."
GERCEK = "Real live-action film frame."


@pytest.mark.parametrize("dunya, yer", [
    ("A medieval bell foundry with rough stone walls and a timber roof.", "a medieval bell foundry"),
    ("Interior of a dim 17th-century Ottoman tavern, stone floors covered in sawdust.", "a 17th-century Ottoman tavern"),
    ("Interior of a bustling Roman market hall with stone pillars.", "a Roman market hall"),
    ("A tiny wooden railway station in the Japanese countryside, one platform.", "a wooden railway station in the Japanese countryside"),
    ("A wooden railway mail car in the eighteen-nineties, piles of canvas mail bags.", "a wooden railway mail car in the eighteen-nineties"),
    ("A narrow Tokyo street in heavy rain at night, neon signs.", "a Tokyo street"),
    ("An old Istanbul fish market at dawn, wet stones.", "an old Istanbul fish market"),
    ("The deck of a Portuguese fishing boat, wet planks.", "the deck of a Portuguese fishing boat"),
])
def test_yerin_ulkesi_ya_da_cagi_bulunur(dunya, yer):
    assert k.filmin_yeri(USTA + dunya) == yer


@pytest.mark.parametrize("dunya", [
    "A rainy city street at night, wet asphalt.", "A small mountain farm at sunrise, a red wooden barn.", "A modern kitchen, white tiles.", "",
    "A tall window stands on the left, a green desk lamp stands on the right.", "The old postman grips the handlebar and laughs.",
])
def test_ulke_ya_da_cag_yazmiyorsa_bos(dunya):
    assert k.filmin_yeri(USTA + dunya) == ""


def test_yer_yalniz_insanin_portresine_yazilir():
    portre = k.ikinci_prompt(KESIS, GERCEK, "a medieval bell foundry")
    assert portre.startswith(f"Full-body portrait of {KESIS[:-1]}, a character of a film set in a medieval bell foundry. Standing alone in front of a plain gray wall")
    cirak = "the apprentice boys, two young boys, 12 years old, wearing tan shirts."
    assert f"{cirak[:-1]}, characters of a film set in a Roman market hall. The two of them stand" in k.ikinci_prompt(cirak, GERCEK, "a Roman market hall")
    assert k.ikinci_prompt(KESIS, GERCEK) == k.ikinci_prompt(KESIS, GERCEK, "") and "film set in" not in k.ikinci_prompt(KESIS, GERCEK)
    for tarif, son in (("the dog, a brown dog.", GERCEK), (KESIS, "Stylized 3D animated film frame.")):
        assert k.ikinci_prompt(tarif, son, "a medieval bell foundry") == k.ikinci_prompt(tarif, son)


def test_film_uretilirken_portre_yeri_alir(monkeypatch, tmp_path):
    class Dur(Exception):
        pass
    metinler = []

    def kodla(m, _):
        metinler.extend(m)
        raise Dur
    monkeypatch.setattr(k, "promptlari_kodla", kodla)
    ortak = USTA + "A medieval bell foundry with rough stone walls and a timber roof. "
    with pytest.raises(Dur):
        k.kareleri_uret([ortak + "He wipes the bell. Medium wide shot. " + GERCEK,
                         ortak + f"Second character: {KESIS} He and the monk pull the rope. Medium wide shot. " + GERCEK], 352, 640, 7, 1, str(tmp_path), "cpu")
    portre, = [m for m in metinler if m.startswith("Full-body portrait of the monk")]
    assert "a character of a film set in a medieval bell foundry." in portre
