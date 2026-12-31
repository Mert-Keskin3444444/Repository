"""Avuçtaki eşyaya aletle iş yapan kişinin iki elinin işi ayrı yazılır: yazılmayınca saat ikinci kez masaya ya da üçüncü bir ele çizildi (31 Aralık provası)."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video"))

import otonom_kareler as k  # noqa: E402

USTA = "A watchmaker of forty, a woman with curly black hair, wearing a mustard cardigan."
IS = "She sets a tiny brass gear into the open watch with a pair of tweezers."
IKI = "She holds the open watch in one hand and sets a tiny brass gear into it with a pair of tweezers in her other hand."


@pytest.mark.parametrize("olay, yeni", [
    (IS, IKI), ("She cleans the watch with a small brush, smiling.", "She holds the watch in one hand and cleans it with a small brush in her other hand, smiling."),
    ("The watchmaker opens the locket with a thin knife.", "The watchmaker holds the locket in one hand and opens it with a thin knife in her other hand."),
    ("The boy cleans the shoe with a rag.", "The boy holds the shoe in one hand and cleans it with a rag in his other hand."),
    ("She carefully drops a gem into the ring with fine tweezers.", "She holds the ring in one hand and carefully drops a gem into it with fine tweezers in her other hand.")])
def test_aletle_calisan_iki_elin_isi_yazilir(olay, yeni):
    assert k.iki_elle(USTA, f"{olay} Medium shot.") == f"{yeni} Medium shot."


@pytest.mark.parametrize("bas, olay", [(USTA, x) for x in (
    "He repairs the clock with a screwdriver.", "She fits the wheel onto the toy on the bench with a screwdriver.", "She opens the door with a key.",
    "She lifts the back cover off the watch with a thin steel tool, holding the watch steady in her other hand.", "He taps the rock with a small hammer and a chisel.",
    "She looks at the watch with a smile.", "Rain falls on the watch with a soft sound.")]
    + [("A small copper robot with round eyes.", IS), ("A one-armed fisherman of sixty, a man with a grey beard.", "He cleans the watch with a brush."), ("A grey cat.", IS)])
def test_yeri_ya_da_eli_belli_olan_is_degismez(bas, olay):
    assert k.iki_elle(bas, olay) == olay


def test_yuzun_yakin_planinda_calisan_eller_de_kadrajdadir():
    m = k.sahne_promptu(f"{USTA} A small clock shop.", f"{IKI} Close-up of the face.", "Film look.")
    assert k.ELLER_KADRAJ in m and "the head and shoulders fill the frame" not in m
    m = k.sahne_promptu(f"{USTA} A small clock shop.", "She smiles at the watch. Close-up of the face.", "Film look.")
    assert k.ELLER_KADRAJ not in m and "the head and shoulders fill the frame" in m


def test_film_uretilirken_iki_el_yazilir(monkeypatch, tmp_path):
    class Dur(Exception):
        pass
    metinler = []

    def kodla(m, _):
        metinler.extend(m)
        raise Dur
    monkeypatch.setattr(k, "promptlari_kodla", kodla)
    ortak, son = f"{USTA} A small clock shop with green lamps. ", " Real live-action film frame."
    with pytest.raises(Dur):
        k.kareleri_uret([f"{ortak}She walks to the window. Medium wide shot.{son}", f"{ortak}{IS} Close-up of the face.{son}"], 352, 640, 7, 1, str(tmp_path), "cpu")
    assert any(IKI in m and k.ELLER_KADRAJ in m for m in metinler) and not any(IS in m for m in metinler)
