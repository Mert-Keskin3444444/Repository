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


def test_uzun_sahnede_eylem_giysi_ve_yer_kalir_susler_gider():
    bas = ("A rugged man in his twenties, tall and lean. He has hazel eyes and damp brown hair. He wears a navy canvas jacket and leather boots. "
           "A stone village at night, fishing boats in the harbor. The ground is slick with seawater. The palette is cold blue. ")
    uzun = bas + ("He sprints up the steps. The texture of the stone shows cracks. " + "He leaps over a broken step and lands hard. " * 12
                  + "The camera tracks beside him.") + SON
    m = oh.hareket_metni([uzun, bas + "He opens the door." + SON])[uzun]
    assert m.startswith("He sprints up the steps. He leaps over") and "The camera tracks beside him. " + oh.TEMPO in m
    assert "navy canvas jacket" in m and "hazel eyes" in m and "stone village" in m
    assert "texture of the stone" not in m and "palette" not in m
    assert len(m.split()) < 160


def test_baska_yerdeki_ikinci_kisili_sahne_de_kisalir():
    kisi = "A young woman with a narrow face, thirty years old. She wears a red coat. She has green eyes. "
    ana = kisi + "A stone village at night. "
    son = " Photorealistic film still."
    x = kisi + "Inside a small lamp room at night, warm lamp light. Second character: the old keeper, in a grey coat. She leaps at the lever and pulls it down." + son
    m = oh.hareket_metni([ana + "She runs up the path." + son, ana + "She jumps the wall." + son, x])[x]
    assert m.startswith("She leaps at the lever and pulls it down. " + oh.TEMPO)
    assert m.endswith("Second character: the old keeper, in a grey coat. Inside a small lamp room at night, warm lamp light.")
    assert "red coat" in m and "stone village" not in m and "film still" not in m


def test_sakin_sahne_hizlandirilmaz():
    m = oh.hareket_metni([BAS + "He sits by the fire and gazes at the sea." + SON, A])
    assert [oh.TEMPO in x for x in m.values()] == [False, True]
    m = oh.hareket_metni([BAS + "She looks at the letter. Slow push in on her face." + SON, A])
    assert [oh.TEMPO in x for x in m.values()] == [False, True]


def test_kisaltma_virgulde_biter():
    assert oh._kisalt("one, two three, four five six", 5) == "one, two three."
    assert oh._kisalt("one two", 5) == "one two"


def test_durgunluk_isteyen_sozler_gider():
    for x in oh.hareket_metni([A, B]).values():
        assert "slow" not in x.lower() and "film frame" not in x and "film footage" in x


def test_tek_sahne_ve_bozuk_metin():
    assert oh.hareket_metni(["A fox runs slowly."]) == {"A fox runs slowly.": "A fox runs. " + oh.TEMPO}
    assert oh._temizle("An slow owl turns in slow motion.") == "An owl turns."
    assert oh._temizle("It makes a slow arc, slowly rising.") == "It makes an arc, rising."


def test_birlesik_sozcuk_ve_baglac_bozulmaz():
    assert oh._temizle("A slow-moving river glows.") == "A river glows."
    assert oh._temizle("A slow-burning candle, slowly.") == "A candle."
    assert oh._temizle("He walks slowly and carefully.") == "He walks carefully."
    assert oh._temizle("It turns in slow-motion.") == "It turns."


def test_hizli_cumle_yalniz_enerjik_eyleme_gider():
    for x in ("Rain forms a stream that runs down the glass.", "He looks up, eyes wide.", "It peers into the mirror.", "He opens the door, fingers trembling."):
        assert oh.TEMPO not in oh.hareket_metni([BAS + x + SON, A])[BAS + x + SON]


def test_android_turu_ve_teni_dusmez():
    bas = "Selin is a female android with matte white ceramic skin. She has blue eyes. She wears a grey jumpsuit. A rooftop at twilight. "
    m = oh.hareket_metni([bas + "She dives off the edge." + SON, bas + "She lands." + SON])
    assert all("ceramic skin" in x and "blue eyes" in x and "jumpsuit" in x and "rooftop" in x for x in m.values())


def test_ana_mekanda_tek_sahne_kalinca_da_eylem_basta():
    kisi = "A stocky baker in his fifties, wearing a linen shirt. "
    a = kisi + "A brick bakery before dawn, rain outside. Amber light on the oven. He runs to the oven." + SON
    b = kisi + "Elsewhere, on a narrow street at dawn. The baker sprints past the houses." + SON
    m = oh.hareket_metni([a, b])
    assert m[a].startswith("He runs to the oven. " + oh.TEMPO) and m[a].endswith("A brick bakery before dawn, rain outside.")
    assert m[b].startswith("The baker sprints past the houses. ") and m[b].endswith("Elsewhere, on a narrow street at dawn.")


def test_stil_cumlesindeki_slow_da_gider():
    m = oh.hareket_metni([BAS + x + " Macro footage, slow precise motion." for x in ("He cuts the soap.", "He folds the paper.")])
    assert all("slow" not in x and "precise motion" in x for x in m.values())


def test_atilan_ve_acele_eden_de_hizli():
    for x, hizli in (("He lunges across the wet floor.", True), ("She hurries down the hall.", True), ("He turns the rusty bolts.", False)):
        assert (oh.TEMPO in oh.hareket_metni([BAS + x + SON, A])[BAS + x + SON]) is hizli
