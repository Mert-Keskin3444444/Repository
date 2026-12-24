import json, os, sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "video"))
import otonom_hareket as oh  # noqa: E402

BAS = "A young man in a blue jacket. A stormy harbor with wet stone. "
SON = " Real live-action film frame, natural light."
A = BAS + "He runs up the steps. The camera slowly pushes in on his face." + SON
B = BAS + "Second character: a boy in a red coat. He throws the door open with a slow, heavy push." + SON


def test_eylem_basa_gelir_gorunum_kaybolmaz():
    m = oh.hareket_metni([A, B, A])
    assert m[A].startswith("He runs up the steps. The camera pushes in on his face. " + oh.TEMPO)
    assert m[B].startswith("He throws the door open")
    assert "blue jacket" in m[A] and "stormy harbor" in m[A] and "a boy in a red coat" in m[B]


def test_durgunluk_isteyen_sozler_gider():
    for x in oh.hareket_metni([A, B]).values():
        assert "slow" not in x.lower() and "film frame" not in x and "film footage" in x


def test_tek_sahne_ve_bozuk_metin():
    assert oh.hareket_metni(["A fox runs slowly."]) == {"A fox runs slowly.": "A fox runs. " + oh.TEMPO}
    assert oh._temizle("An slow owl turns in slow motion.") == "An owl turns."
    assert oh._temizle("It makes a slow arc, slowly rising.") == "It makes an arc, rising."
