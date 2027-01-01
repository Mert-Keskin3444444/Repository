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
    ("A medieval bell foundry with rough stone walls and a timber roof.", "a medieval film"),
    ("Interior of a dim 17th-century Ottoman tavern, stone floors covered in sawdust.", "a 17th-century Ottoman film"),
    ("Interior of a bustling Roman market hall with stone pillars.", "a Roman film"),
    ("A tiny wooden railway station in the Japanese countryside, one platform.", "a Japanese film"),
    ("A wooden railway mail car in the eighteen-nineties, piles of canvas mail bags.", "a film set in the eighteen-nineties"),
    ("A stone-walled hospital room in Paris in the eighteen-tens.", "a film set in Paris in the eighteen-tens"),
    ("An American diner in the 1950s.", "an American film set in the 1950s"), ("A narrow Tokyo street in heavy rain at night, neon signs.", "a film set in Tokyo"),
    ("An old Istanbul fish market at dawn, wet stones.", "a film set in Istanbul"), ("The deck of a Portuguese fishing boat, wet planks.", "a Portuguese film"),
    ("A Japanese garden in London, a koi pond.", "a film set in London"), ("A Victorian greenhouse.", "a Victorian film"),
])
def test_filmin_ulkesi_ya_da_cagi_bulunur(dunya, yer):
    """Yapının adı yazılmaz: "a character of a film set in a wooden railway station" yazınca portrenin düz duvarının yerine istasyon çizildi (31 Aralık)."""
    assert k.filmin_yeri(USTA + dunya) == yer


@pytest.mark.parametrize("dunya", [
    "A rainy city street at night, wet asphalt.", "A small mountain farm at sunrise, a red wooden barn.", "A modern kitchen, white tiles.", "",
    "A tall window stands on the left, a green desk lamp stands on the right.", "The old postman grips the handlebar and laughs.",
    "A Persian rug shop.", "A quiet kitchen with Venetian blinds.", "A snowy field in January.", "A Christmas market in December.", "A Martian desert, red dust.",
    "An ancient stone temple.", "The Grand Hotel lobby, marble floor.",
])
def test_ulke_ya_da_cag_yazmiyorsa_bos(dunya):
    assert k.filmin_yeri(USTA + dunya) == ""


@pytest.mark.parametrize("giysi, yer", [
    ("He wears a navy blue cotton kimono and wide hakama trousers.", "a Japanese film"), ("She wears a red silk sari.", "an Indian film"), ("He wears a long white robe.", ""),
    ("He is a French painter in a kimono.", "")])
def test_ulke_yazmiyorsa_kahramanin_giysisinden_bilinir(giysi, yer):
    """216. prova, 1 Ocak: kimonolu ustanın tapınağındaki haydutlar Avrupalı gladyatör gibi çizildi."""
    assert k.filmin_yeri(f"An elderly man in his 70s, lean, with silver stubble. {giysi} Exterior of a weathered wooden temple courtyard.") == yer
    assert k.filmin_yeri(f"An elderly man in his 70s. {giysi} A Chinese temple courtyard.") == "a Chinese film"


def test_kalede_gezen_bugunun_insanina_cag_yazilmaz():
    gezgin = "A hiker of thirty, a woman with red hair, wearing blue jeans and a backpack. "
    assert k.filmin_yeri(gezgin + "A medieval castle courtyard.") == k.filmin_yeri(gezgin + "Ancient Roman ruins in the desert.") == ""
    assert k.filmin_yeri(gezgin + "A narrow Tokyo street.") == "a film set in Tokyo"
    kale = "A woman of thirty with red hair, wearing a grey dress. A medieval castle courtyard."
    assert k.filmin_yeri(kale) == "a medieval film" and k.filmin_yeri(kale, "the guide, a man of forty, wearing a hoodie.") == ""


def test_yer_yalniz_insanin_portresine_yazilir():
    portre = k.ikinci_prompt(KESIS, GERCEK, "a medieval film")
    assert portre.startswith(f"Full-body portrait of {KESIS[:-1]}, a character of a medieval film. Standing alone in front of a plain gray wall")
    cirak = "the apprentice boys, two young boys, 12 years old, wearing tan shirts."
    assert f"{cirak[:-1]}, characters of a Roman film. The two of them stand" in k.ikinci_prompt(cirak, GERCEK, "a Roman film")
    assert k.ikinci_prompt(KESIS, GERCEK) == k.ikinci_prompt(KESIS, GERCEK, "") and " a character of " not in k.ikinci_prompt(KESIS, GERCEK)
    for tarif, son in (("the dog, a brown dog.", GERCEK), (KESIS, "Stylized 3D animated film frame.")):
        assert k.ikinci_prompt(tarif, son, "a medieval film") == k.ikinci_prompt(tarif, son)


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
    assert "a character of a medieval film." in portre and "bell foundry" not in portre


def test_film_uretilirken_dusen_kisi_yerde_yatar(monkeypatch, tmp_path):
    class Dur(Exception):
        pass
    metinler = []

    def kodla(m, _):
        metinler.extend(m)
        raise Dur
    monkeypatch.setattr(k, "promptlari_kodla", kodla)
    ortak = "A runner of twenty, a man with short dark hair, wearing a blue jersey. A wet running track, grandstands behind it. "
    with pytest.raises(Dur):
        k.kareleri_uret([ortak + "He runs toward the finish line. Medium wide shot. " + GERCEK,
                         ortak + "Second character: the rival, a man in his 20s, messy blonde hair, wearing a crimson singlet. The rival collapses on the slick track, "
                         "clutching his knee. He runs past. Medium wide shot. " + GERCEK], 352, 640, 7, 1, str(tmp_path), "cpu")
    assert any("The rival lies on the slick track, clutching his knee." in m for m in metinler) and not any("collapses" in m for m in metinler)
