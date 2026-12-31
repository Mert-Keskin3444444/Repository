"""Yan karakter olan hayvanın portresi yandan durur, yüzündeki tek leke gövdesine sıçramaz."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video"))

import otonom_kareler as k  # noqa: E402

GERCEK = "Real live-action film frame."


@pytest.mark.parametrize("metin, beklenen", [
    ("Third character: the dog, a large shaggy white sheepdog dog with a black patch over its left eye, floppy ears and a red cloth collar.", "left eye, an all-white body, floppy ears"),
    ("A small white terrier dog with a brown patch around its right eye and a blue collar.", "right eye, an all-white body and a blue collar."),
    ("the cat, a small grey cat with one white patch on its nose.", "its nose, an all-grey body."),
    ("A snow-white fox with one dark grey patch over one eye.", "one eye, an all-white body."),
    ("A grey wolf with a white ring around one eye, amber eyes and thick winter fur.", "one eye, an all-grey body, amber eyes"),
])
def test_yuzunde_tek_leke_olan_hayvanin_govdesi_tek_renk_yazilir(metin, beklenen):
    yeni = k.tek_leke(metin)
    assert beklenen in yeni and k.tek_leke(yeni) == yeni


@pytest.mark.parametrize("metin", [
    "A white dog with a black patch over its left eye and brown spots on its back.",
    "A white dog with a black patch over its left eye and its right ear.",
    "A white dog with a black patch over its left eye and ear.",
    "A white horse with a black tail and a brown patch over its left eye.",
    "A big white and brown cow with a black patch over its eye.",
    "A black-and-white cat with a white patch over its eye.",
    "A brown horse with a small white spot on its forehead, a black mane.",
    "A brown puppy with a white chest patch.",
    "A one-eyed white cat with a black eyepatch.",
    "A man in a white coat with a black patch over his left eye walks beside a dog.",
    "A man with a white dog and a black patch over his left eye.",
    "A white cat with a black patch over its left eye looks at the man in the red coat.",
    "The white dog runs, and a dark patch spreads over the ice near its nose.",
])
def test_baska_rengi_yazili_hayvana_ve_insana_dokunulmaz(metin):
    assert k.tek_leke(metin) == metin


def test_cinsiyle_yazilan_kopek_de_taninir():
    assert "sheepdog dog with a black patch over its left eye, an all-white body" in k.benzetmesiz("A shaggy white sheepdog with a black patch over its left eye.")


def test_dort_ayakli_yan_karakterin_portresi_yandan_durur():
    """Önden çizilen köpeğin gövdesi görünmüyordu, bir sahnede böğrüne tarifte olmayan ikinci bir kara leke geldi (31 Aralık provası)."""
    for tarif in ("the dog, a white dog with a black patch over its left eye.", "the horse, a black horse."):
        assert k.ikinci_prompt(tarif, GERCEK).endswith(f"plain gray wall, {k.YANDAN_PORTRE}. {GERCEK}")
    for tarif, son in (("the owl, a small brown owl.", GERCEK), ("the shepherd boy, a boy of ten.", GERCEK), ("the otter, a brown otter standing on its hind legs.", GERCEK),
                       ("the cat, a grey cat sitting upright.", GERCEK), ("the toy, a small plush dog.", GERCEK), ("the dog, a white dog.", "2D cartoon illustration.")):
        assert "flank" not in k.ikinci_prompt(tarif, son) and "the whole body visible" in k.ikinci_prompt(tarif, son)
