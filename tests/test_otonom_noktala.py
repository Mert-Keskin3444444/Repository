"""otonom_noktala: noktalı virgülle bağlanmış olay cümle cümle okunur, tarifler olduğu gibi kalır (31 Aralık 2026, bvjcs0b9)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video"))
import otonom_hareket as h  # noqa: E402
import otonom_kareler as k  # noqa: E402
from otonom_noktala import noktala  # noqa: E402

COCUK = ("A young apprentice boy, about ten, slender and slight, pale skin, bright brown eyes, short messy black hair, wearing a rough homespun linen shirt with an orange wool collar, dark brown wool trousers, "
         "and worn leather boots; a single bright orange wool collar stands out against the muted earth tones.")
YER = ("Exterior of a quiet 18th-century riverbank, damp wooden planks form a makeshift ramp for the heavy boat; the water glistens under a pale grey sky, a faint mist rises from the surface; "
       "the shore lies on the left, the modest timber shed stands on the right.")
SON = "Real live-action period film frame, natural window and fire light, muted earthy colors, natural film grain."
OLAY = ("He shoves the massive boat forward, trembling hands gripping the slick wooden hull; his face tightens, eyes fixed on the distant shore; the boat lurches, the weight pressing into his shoulders; "
        "three-quarter front tracking shot showing the whole face, handheld, following his strained stride; The cold wind whistles through the reeds.",
        "He slides his fingers along the oily planks; his brow furrows, eyes fixed on the shifting logs; a close-up of the face, handheld, tracking his focused expression.",
        "Key object: the torn cloth, a ragged strip of faded brown linen; frayed edges. He pulls the boat onto the sand, the torn cloth dangling from the interior; and the boat settles, the sand compresses under its hull; "
        "while a lone gull circles above; waist-up medium shot, handheld, following his final pull.")
FILM = " ||| ".join(f"{COCUK} {YER} {o} {SON}" for o in OLAY)


def test_olay_cumle_cumle_okunur():
    """Olay tek cümle sayılınca içindeki "shot" yüzünden kamera cümlesi oluyordu: üç sahnede de olay boştu."""
    ayri = lambda p: h.sahneleri_ayir([s.strip() for s in p.split("|||")])          # noqa: E731
    assert [k.olaylar(o) for o in ayri(FILM)[2]][:2] == [[], []]
    kahraman, _, ozel, son, _ = ayri(noktala(FILM))
    assert kahraman.startswith(COCUK) and son == SON
    olaylar = [k.olaylar(o) for o in ozel]
    assert [len(x) for x in olaylar] == [4, 2, 2]
    assert olaylar[0][1] == "His face tightens, eyes fixed on the distant shore."
    assert "Three-quarter front tracking shot showing the whole face, handheld, following his strained stride." in k._cumleler(ozel[0])
    assert olaylar[2][1] == "The boat settles, the sand compresses under its hull, while a lone gull circles above."


def test_tarifler_oldugu_gibi_kalir():
    for s in noktala(FILM).split(" ||| "):
        assert COCUK in s and SON in s and ". The shore lies on the left, the modest timber shed stands on the right. " in s
    assert "faded brown linen; frayed edges." in noktala(FILM)
    ikinci = f"{COCUK} {YER} Second character: Ali, a boy of nine; a single red cap. He waves."
    assert "Second character: Ali, a boy of nine; a single red cap." in noktala(ikinci)


@pytest.mark.parametrize("olay, beklenen", [
    ("He pushes the door; steps inside; the wind howls; steps echo.", "He pushes the door. He steps inside. The wind howls. Steps echo."),
    ("The old miller lifts the sack; slowly sets it down; sparks fly.", "The old miller lifts the sack. The old miller slowly sets it down. Sparks fly."),
    ("She waves; and then runs to the gate, breathing hard; turns.", "She waves. She runs to the gate, breathing hard. She turns."),
    ("Snow falls; leans against the wall.", "Snow falls. Leans against the wall.")])
def test_oznesiz_parca_onceki_ozneyi_alir(olay, beklenen):
    assert noktala(f"{COCUK} {olay}") == f"{COCUK} {beklenen}"


@pytest.mark.parametrize("metin", [f"{COCUK} He walks along the river. {SON}", "A quiet lake at dawn; mist rises.", ""])
def test_ayrilacak_cumle_yoksa_metin_degismez(metin):
    assert noktala(metin) == metin


def test_klip_metninde_yuzun_yonu_yazilir():
    sahneler = [s.strip() for s in noktala(FILM).split("|||")]
    m = h.hareket_metni(sahneler)
    assert h.baktigi(m[sahneler[0]])[0] == "the distant shore" and h.baktigi(m[sahneler[1]])[0] == "the shifting logs" and h.baktigi(m[sahneler[2]])[0] == "the boat"


def test_uretim_metni_once_noktalar(monkeypatch):
    import otonom_uretim as u

    class Dur(Exception):
        pass

    def dur(p):
        raise Dur(p)
    monkeypatch.setattr(u, "cizilir", dur)
    with pytest.raises(Dur) as e:
        u.uret_video("42", FILM, "Bir. ||| İki. ||| Üç.", 15, "720p60", "oto", True, "Deniz", sys.executable, None, lambda _: None)
    assert str(e.value) == noktala(FILM)
