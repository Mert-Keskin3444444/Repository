"""Üç kişinin birlikte iş gördüğü sahne, birinin giysisi tanınmasa da kaç kişi olduğunu söyler (31 Aralık provası: halatı çeken torun çizilmedi)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video"))

import otonom_kareler as k  # noqa: E402

GERCEK = "Real live-action film frame shot on 35mm, natural light."
USTA = "A bell maker of seventy, a man with a bald head, wearing a dark brown wool robe and grey felt shoes. A stone foundry with a timber roof."
TORUN = "the grandson, a boy of ten with short blond hair, wearing a grey linen tunic, brown trousers and leather shoes."
KESIS = "the monk, a man of forty with short black hair, wearing a black wool habit with a rope belt."
HALAT = "He pulls a thick rope together with the grandson and the monk, all three leaning back."
SAY = "Three people, two men and one boy, act in this shot: the bell maker, the grandson and the monk."


def test_kesisin_giysisi_de_yazilir():
    cumle = k.iki_kisilik(USTA, HALAT, TORUN, False, KESIS)
    assert cumle.startswith("Three people, two men and one boy, act in this shot, each only in their own clothes: ")
    assert cumle.endswith("and the monk with short black hair in a black wool habit.")


@pytest.mark.parametrize("ikinci, ucuncu, olay", [
    (TORUN, "the monk, a man of forty with short black hair.", HALAT),                        # giysisi hiç yazılmamış
    (TORUN, "the monk, a man of forty, wearing a dark blue gambeson.", HALAT),                  # tanınmayan giysi
    ("the grandson, a boy of ten with short blond hair.", KESIS, HALAT),
    (TORUN, KESIS, "He wraps the robe around the grandson while the monk watches."),             # giysi el değiştiriyor
])
def test_giysi_yazilamasa_da_kisiler_sayilir(ikinci, ucuncu, olay):
    assert k.iki_kisilik(USTA, olay, ikinci, False, ucuncu) == SAY


def test_iki_kisi_de_hayvanla_birlikte_de_sayilir():
    kopek = "the dog, a large shaggy white sheepdog with a red cloth collar."
    assert k.iki_kisilik(USTA, HALAT, "the grandson, a boy of ten.", False, kopek) == "Two people, one man and one boy, and one real living dog act in this shot."
    assert k.iki_kisilik(USTA, HALAT, "the grandson, a boy of ten.", False) == "A man and a boy act in this shot: the bell maker and the grandson."
    # Canlı olmayan üçüncü, tarifi anlaşılmayan kahraman: cümle yazılmaz
    assert k.iki_kisilik(USTA, HALAT, "the grandson, a boy of ten.", False, "the drone, a small round white machine.") == ""
    assert k.iki_kisilik("The bell maker kneels beside the bell.", HALAT, "the grandson, a boy of ten.", False) == ""


def test_aliskanlik_giysi_sayilmaz():
    assert not k._giydikleri("the clerk, a man of forty with a habit of humming.", False)
    assert k._giydikleri("the nun, a woman of sixty, wearing a grey habit and black shoes.", False)[0] == "a grey habit"


def test_sahne_metninde_yer_alir(tmp_path, monkeypatch):
    class Dur(Exception):
        pass

    metinler = []

    def kodla(p, _):
        metinler.extend(p)
        raise Dur

    monkeypatch.setattr(k, "promptlari_kodla", kodla)
    sahneler = [f"{USTA} He kneels beside the bell. Medium wide shot. {GERCEK}", f"{USTA} He lights the furnace. Medium wide shot. {GERCEK}",
                f"{USTA} Second character: {TORUN} Third character: {KESIS} {HALAT} Full-body wide shot. {GERCEK}"]
    with pytest.raises(Dur):
        k.kareleri_uret(sahneler, 704, 1280, 7, 1, str(tmp_path), "cpu")
    halat = [m for m in metinler if "all three leaning back" in m]
    assert halat and all("Three people, two men and one boy, act in this shot" in m for m in halat)


def test_iki_erkekte_yatan_kendi_adi_ve_giysisiyle_anlatilir():
    """Diyojen provası (31 Aralık): "the character lies on the ground" ve "the man and the conqueror" yazınca yatanla ayakta duran yer değiştirdi."""
    bas = "An old man in his late 60s with a long gray beard, wearing a worn brown cloth around his body. A stone square."
    ikinci = "the conqueror, a young man with wavy golden-brown hair, wearing a bronze breastplate and a short red cloak."
    ozel = "He still lies on the warm stone. The conqueror walks toward him. Medium wide shot, eye-level."
    ozel = k.kahramani_adiyla(bas, ozel, ikinci)
    cumle = k.iki_kisilik(bas, ozel, ikinci, False)
    assert ozel.startswith("The old man still lies") and "the old man with a long gray beard in a worn brown cloth" in cumle and "the conqueror with wavy golden-brown hair in" in cumle


def test_ayri_cumledeki_giysi_listeye_kucuk_harfle_girer():
    assert k._giydikleri("The grandson, a small boy with short brown hair, wearing a blue shirt, An orange life vest. A lake.", False)[-1] == "an orange life vest"
