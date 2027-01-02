"""Yan karakter iki kişiyse ("the apprentice boys, two young boys") denetçi onları iki kişi sayar, ikisine tek yüz çizilmez."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video"))

import otonom_denetci as d  # noqa: E402
import otonom_kareler as k  # noqa: E402

HAMAL = "A 65-year-old man, tall and gaunt, with a grey beard, wearing a long linen tunic and brown leather boots. A dim tavern with stone floors."
CIRAKLAR = "the apprentice boys, two young boys, 12 years old, messy dark hair, wearing tan hemp shirts and brown breeches."
GERCEK = "Real live-action film frame."


@pytest.mark.parametrize("tarif, kac", [
    ("Two sisters, women of thirty.", 2), ("Three friends in coats.", 3), (CIRAKLAR, 2), ("the twins, two girls of eight.", 2), ("the two neighbors, a man of forty and a woman of thirty.", 2),
    ("the fishermen, two men in yellow coats.", 2), ("her two sons, boys of eight and ten.", 2), ("the dwarfs, seven small men with beards.", 3), ("the neighbors, farmers in wool coats.", 3),
    ("the couple, a man and a woman in their sixties.", 2), ("the princess, a girl of ten.", 0), ("the genius, a boy of ten.", 0), ("the sister, two years older than him, a woman with red hair.", 0),
    ("the ship's cook, a man of fifty.", 0), ("the chess player, a man.", 0), ("the dog, a brown dog.", 0), ("the albatross, a large white bird.", 0),
])
def test_cogul_yan_karakterin_kisi_sayisi(tarif, kac):
    assert k.cogul(tarif) == kac


def test_iki_ciraga_tek_yuz_portresi_cizilmez():
    assert not k.yuzu_olan(CIRAKLAR, GERCEK) and k.yuzu_olan("the apprentice, a boy of twelve with messy dark hair.", GERCEK)


def test_adam_ve_iki_cirak_uc_kisi_sorulur():
    """Üç kişilik doğru kare "exactly two people" sorusundan kalıyor, çırağı eksik kare geçiyordu."""
    ozel = "The old man gasps for air as the barrel tilts. The apprentice boys run toward the barrel from the right side of the frame. Medium wide shot."
    sorular = d.sahne_sorulari(HAMAL, ozel, CIRAKLAR, "", GERCEK)
    assert ("kisi", d.UC_KISI, True) in sorular and ("el", 6, True) in sorular and not [x for x in sorular if x[1] in (d.KAC_KISI[2], 4)]
    biri = d.sahne_sorulari(HAMAL, "One of the apprentice boys holds the lamp while the old man sleeps. Medium wide shot.", CIRAKLAR, "", GERCEK)
    assert not [x for x in biri if x[0] in ("kisi", "el", "ayak")]
    tek = d.sahne_sorulari(HAMAL, ozel.replace("boys run", "runs"), "the apprentice, a boy of twelve in a tan hemp shirt.", "", GERCEK)
    assert ("kisi", d.KAC_KISI[2], True) in tek


def test_uc_kisilik_karede_fazla_kisi_sildirilmez():
    assert d.onarim_metni(HAMAL, ("kisi", d.UC_KISI, True), CIRAKLAR) == "" and d.onarim_metni(HAMAL, ("el", 6, True), CIRAKLAR) == ""
    assert "third person" in d.onarim_metni(HAMAL, ("kisi", d.KAC_KISI[2], True), "the apprentice, a boy of twelve.")


def test_adam_ve_iki_cirak_metinde_sayilir_ve_portreleri_birlikte_cizilir():
    ozel = "The old man gasps for air. The apprentice boys run toward the barrel. Medium wide shot."
    assert k.iki_kisilik(HAMAL, ozel, CIRAKLAR, False) == "Three people act in this shot: the 65-year-old man and the two apprentice boys."
    assert k.iki_kisilik(HAMAL, ozel, "the twins, two girls of eight.", False).endswith("and the twins.")
    assert k.iki_kisilik(HAMAL, ozel, "the two neighbors, a man of forty and a woman of thirty.", False).endswith("and the two neighbors.")
    assert k.iki_kisilik(HAMAL, "One of the apprentice boys holds the lamp. Medium wide shot.", CIRAKLAR, False) == ""
    portre = k.ikinci_prompt(CIRAKLAR, GERCEK)
    assert portre.startswith("Full-body group portrait of the apprentice boys") and "The two of them stand side by side" in portre and "Standing alone" not in portre
    assert "Standing alone" in k.ikinci_prompt("the apprentice, a boy of twelve.", GERCEK)
    m = k.sahne_promptu(HAMAL, ozel, GERCEK, k.KIMLIK, CIRAKLAR)
    assert "shows the other characters: the apprentice boys" in m and "Same faces, hair, ages, bodies and clothes" in m


@pytest.mark.parametrize("ozel, yanlar, beklenen", [
    ("The apprentice boys run toward the barrel. The apprentice boys stop.", [CIRAKLAR], "The two apprentice boys run toward the barrel. The apprentice boys stop."),
    ("The dog barks and the apprentice boys run.", ["the dog, a brown dog.", CIRAKLAR], "The dog barks and the two apprentice boys run."),
    ("His sons run to him.", ["his sons, two boys of ten."], "His two sons run to him."),
    # Sayısı yazılı, belirsiz ya da yalnız biri anılan kişiler olduğu gibi kalır
    ("The two apprentice boys run.", [CIRAKLAR], None), ("One of the apprentice boys runs.", [CIRAKLAR], None), ("Both the apprentice boys run.", [CIRAKLAR], None),
    ("He hugs the twins.", ["the twins, two girls of eight."], None), ("The sisters laugh.", ["the sisters, three girls."], None), ("The sister laughs.", ["the sister, a woman of twenty.", ""], None),
])
def test_iki_kisilik_yan_karakterin_sayisi_olayda_da_yazilir(ozel, yanlar, beklenen):
    """Sayısı yalnız tarifte yazan iki çırak iki kadrajda da üç çocuk çizildi."""
    assert k.sayisini_yaz(ozel, *yanlar) == (beklenen or ozel)


def test_sayi_yazilinca_ayni_sorular_sorulur():
    ozel = "The old man gasps for air as the barrel tilts. The apprentice boys run toward the barrel from the right side of the frame. Medium wide shot."
    yeni = k.sayisini_yaz(ozel, CIRAKLAR)
    assert yeni != ozel and [x[2] for x in d.sahne_sorulari(HAMAL, yeni, CIRAKLAR, "", GERCEK)] == [x[2] for x in d.sahne_sorulari(HAMAL, ozel, CIRAKLAR, "", GERCEK)]
    assert k.iki_kisilik(HAMAL, yeni, CIRAKLAR, False) == k.iki_kisilik(HAMAL, ozel, CIRAKLAR, False)


@pytest.mark.parametrize("tarif, sayi", [
    ("An elderly couple, a tall thin man with a white moustache and a tiny woman with silver curls, both wearing brown raincoats.", 2),
    ("A husband and wife in their sixties, both wearing grey coats.", 2),
    ("An old man and his granddaughter, both wearing red scarves.", 2),
    ("Identical twin girls of ten, both wearing yellow dresses.", 2),
    ("the elderly couple, a man and a woman in matching coats.", 2),
    ("A husband and father of forty, wearing a grey suit.", 0),          # tek adam
    ("A woman with a man's hat, wearing a grey suit.", 0),
    ("A couple's therapist of forty, wearing a grey suit.", 0),
])
def test_cift_kahraman_iki_kisidir(tarif, sayi):
    """"An elderly couple" (istasyonda yan yana oturan yaşlı çift, 2 Ocak) tek kişi sayılıyordu: kişi ve el soruları hiç sorulmuyor, kimlik cümlesi ikisine tek yüz istiyordu."""
    assert k.cogul(tarif) == sayi


def test_ciftin_kimlik_cumlesi_cogul():
    bas = "An elderly couple, a tall thin man with a white moustache and a tiny woman with silver curls, both wearing brown raincoats. A rainy train platform."
    metin = k.sahne_promptu(bas, "They sit side by side. Medium wide shot, side view.", "Real live-action film frame.")
    assert "Exactly the same characters: same faces, ages, bodies, clothes and hair" in metin and "The character is" not in metin
    tek = k.sahne_promptu("An old man with a white moustache, wearing a brown raincoat. A rainy train platform.", "He sits. Medium wide shot, side view.", "Real live-action film frame.")
    assert "Exactly the same character: same face, age, body" in tek
