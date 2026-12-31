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


@pytest.mark.parametrize("kamera, no", [("Close-up shot", k.YAKIN_YUZ), ("Waist-up medium shot", 2)])
def test_iki_eli_isteyen_kamera_masadaki_eli_disarida_birakmaz(kamera, no):
    """Bot kamerasız sahneye bu cümleyi yazar (#891): "everything below the chest is outside" sözüyle birlikte el ya kesiliyor ya da yüze kalkıyordu."""
    import otonom_kandinsky as kandinsky

    son = "Film look."
    oda, olay = f"{USTA} A small clock shop.", f"She writes a letter at the table with a black pen. {kamera}, eye-level, gentle push-in, the whole face and both hands in the frame."
    m = k.sahne_promptu(oda, olay, son)
    assert k.ELLER_KADRAJDA[no] in m and "below the chest" not in m
    # Eli istemeyen yakın çekim, robot ve geniş çekim eskisi gibi
    assert "below the chest is outside" in k.sahne_promptu(oda, f"She writes a letter at the table. {kamera}, eye-level.", son)
    assert not any(x in k.sahne_promptu("A small copper robot with round eyes. A small clock shop.", olay.replace("She", "It"), son) for x in k.ELLER_KADRAJDA.values())
    assert "outside the frame" not in k.sahne_promptu(oda, olay.replace(kamera, "Medium wide shot"), son)
    if no == k.YAKIN_YUZ:       # klipte de el kadrajda kalır
        assert "the face and both working hands stay" in kandinsky.yakin_kalan([f"{oda} {olay} {son}"])[f"{oda} {olay} {son}"]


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


def test_iki_kisinin_ortak_kadraji_uzatilan_esyayi_ve_cocugu_kesmez():
    """Bot iki kişinin yakın sahnesine "Waist-up medium shot, both faces in the frame" yazar (#921): "göğsün altı kadraj dışında" sözü eli ve kısa boylu çocuğu dışarıda bırakıyordu."""
    son, cocuk = "Film look.", "the boy, an 8-year-old boy with messy black hair, wearing a cream tunic and brown trousers"
    oda, olay = f"{USTA} A small clock shop.", "She holds out a small wooden flute to the boy. Waist-up medium shot, both faces in the frame."
    m = k.sahne_promptu(oda, olay, son, k.KIMLIK, cocuk)
    assert k.IKILI_KADRAJ in m and "below the chest" not in m and "outside the frame" in k.IKILI_KADRAJ
    uclu = k.sahne_promptu(oda, olay, son, k.KIMLIK, cocuk, ucuncu="the captain, a tall man with a grey beard, wearing a navy coat")
    assert "exactly three characters in the frame" in uclu and "all three whole heads" in uclu and "exactly two characters" not in uclu and "both faces" not in uclu
    # Yanındaki yoksa ya da insan değilse eski kadraj
    assert k.IKILI_KADRAJ not in k.sahne_promptu(oda, olay, son)
    assert k.IKILI_KADRAJ not in k.sahne_promptu(oda, olay.replace("the boy", "the dog"), son, k.KIMLIK, "the dog, a brown dog with floppy ears")
