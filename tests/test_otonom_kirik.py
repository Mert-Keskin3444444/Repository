"""Kırılan ana eşya kırıldığı sahnede ve sonrasında kırık anlatılır (otonom_kirik)."""
import sys
from pathlib import Path

import pytest

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "video")]

import otonom_kareler as k  # noqa: E402
import otonom_denetci as denetci  # noqa: E402
from otonom_kirik import kagit, kirik_hafizasi, kirik_sorulari, malzeme  # noqa: E402

BAS = "A young potter of thirty, a woman with short black hair, wearing a grey apron over a white shirt. A small sunlit workshop with wooden shelves. "
SON = " Real live-action film frame, natural light."
VAZO = "the blue vase, a tall slender ceramic vase, cobalt blue, with a white rim."
SISE = "the sulfur bottle, a short thick glass bottle, deep amber, with a single cracked seam, palm-sized."


def film(tarif, *olaylar, ara=None):
    """[sahnelerin olay metni], [ara planlar]; "Key object: ..." yalnız eşyayı anan sahnede, Worker'ın yazdığı gibi."""
    ad = k._adi(tarif)
    ham = " ||| ".join(f"{BAS}{f'Key object: {tarif} ' if ad in o else ''}{o}{SON}" for o in olaylar)
    aralar = [(no, f"{BAS}Key object: {tarif} {p}{SON}") for no, p in ara or []]
    yeni, yeni_ara = kirik_hafizasi(ham, aralar)
    assert kirik_hafizasi(yeni, yeni_ara) == (yeni, yeni_ara)              # ikinci çağrıda bir şey değişmez
    sade = lambda x: x.replace(BAS, "").replace(SON, "")  # noqa: E731
    return [sade(x) for x in yeni.split(" ||| ")], [(no, sade(p)) for no, p in yeni_ara]


def test_kirilan_sise_sonraki_sahnelerde_saglam_cizilmez():
    """alz5c0g9 (30 Aralık 2026): demirci şişeyi kırdı, şişe ara çekimde ve finalde yine sağlamdı."""
    s, ara = film(SISE, "He lifts the sulfur bottle from the bench. Medium shot.",
                  "He snaps the bottle in one swift motion, crushing it against the iron rim of the forge. His jaw tightens. Close-up.",
                  "He pours the last drops from the broken bottle onto the mixture. Medium shot.",
                  ara=[(1, "Shards spray across the coals. Macro insert shot of the sulfur bottle shattering on the rim.")])
    assert s[0].startswith("Key object: the sulfur bottle")
    assert s[1] == "Jagged shards of broken deep amber glass lie scattered against the iron rim of the forge under his empty hands. His jaw tightens. Close-up."
    assert s[2] == "He pours the last drops from the jagged broken piece of deep amber glass onto the mixture. Medium shot."
    assert ara == [(1, "Shards spray across the coals. Macro insert shot of the jagged shards of broken deep amber glass on the rim.")]


def test_kirildigi_sahnenin_oteki_isleri_kalir():
    s, _ = film(VAZO, "She lifts the vase.", "She trips on the step, and the vase slips from her hands and shatters on the cobblestones, and she falls to her knees. Medium shot.",
                "She sweeps the shards of the vase into a pile.")
    assert s[1:] == ["She trips on the step. Jagged shards of broken blue ceramic lie scattered on the cobblestones in front of her. She falls to her knees. Medium shot.",
                     "She sweeps the shards of broken blue ceramic into a pile."]
    s, _ = film(VAZO, "She lifts the vase.", "She raises the vase over her head and smashes it on the stone floor, shards flying. Close-up.", "She kneels beside the broken vase.")
    assert s[1:] == ["Jagged shards of broken blue ceramic lie scattered on the stone floor in front of her. She stands still, looking down at the shards. Close-up.", "She kneels beside the jagged broken pieces of blue ceramic."]


def test_parcalar_yerdeyken_bir_daha_havaya_firlamaz():
    """alz5c0g9'un klip metninde parçalar ilk karede yerdeyken "Shattered amber glass erupts" duruyordu; yan cümledeki iş kalır."""
    s, _ = film(SISE, "He lifts the sulfur bottle.", "He snaps the bottle against the iron rim. Shattered amber glass erupts, scattering across the ember bed as the last drop of sulfur hisses onto the coals. "
                "Tiny shards spray everywhere. His jaw tightens.", "He rests.")
    assert s[1] == "Jagged shards of broken deep amber glass lie scattered against the iron rim under his empty hands. The last drop of sulfur hisses onto the coals. His jaw tightens."


def test_esya_kirilmadan_once_is_yapiyorsa_o_sahne_kalir():
    s, _ = film(VAZO, "She carries the vase across the square, stumbles, and the vase shatters on the ground.", "She kneels beside the broken vase.")
    assert s[0].startswith("Key object:") and s[1] == "She kneels beside the jagged broken pieces of blue ceramic."


def test_onarilan_esya_yeniden_saglamdir():
    s, _ = film(VAZO, "She lifts the vase.", "The vase falls and shatters on the floor.", "She glues the vase back together with gold.", "She holds the vase up to the light.")
    assert s[1] == "Jagged shards of broken blue ceramic lie scattered on the floor in front of the potter. The potter stands still, looking down at the shards."
    assert s[2].endswith("She glues the vase back together with gold.") and s[3].startswith("Key object: the blue vase")


@pytest.mark.parametrize("olay", [
    "She catches the vase before it shatters.", "The vase almost breaks.", "She breaks the silence and sets the vase down.", "The vase breaks the light into colors.",
    "She throws the vase at the mirror, shattering it.", "She smashes the window beside the vase.", "She snaps the lid of the vase shut.", "The vase's reflection shatters on the water.",
])
def test_kirilmayan_ya_da_belirsiz_olan_degismez(olay):
    s, _ = film(VAZO, "She lifts the vase.", olay, "She polishes the vase.")
    assert s[1:] == [f"Key object: {VAZO} {olay}", f"Key object: {VAZO} She polishes the vase."]


@pytest.mark.parametrize("tarif, beklenen", [
    (VAZO, "blue ceramic"), (SISE, "deep amber glass"), ("the glass bottle, a clear glass bottle with a red cap.", "clear glass"), ("the snow globe, a small glass globe with a tiny house inside.", "glass"),
    ("the teacup, a white and blue porcelain teacup.", "white and blue porcelain"), ("the iron bowl, a cast iron bowl.", ""), ("the mirror, a round broken mirror.", ""), ("the letter, a folded yellow letter.", ""),
])
def test_yalniz_tuzla_buz_olan_esya(tarif, beklenen):
    assert malzeme(tarif) == beklenen


def test_kirik_sahnede_saglam_gorsel_referans_verilmez():
    s, _ = film(SISE, "He lifts the sulfur bottle.", "He smashes the bottle against the anvil.", "He stares at the broken bottle.")
    assert k.nesne_ayir([f"{BAS}{x}{SON}" for x in s])[1] == [SISE, "", ""]


def test_denetci_kirilan_esyanin_saglamini_arar():
    s, _ = film(SISE, "He lifts the sulfur bottle.", "He smashes the bottle against the anvil.", "He walks away.")
    ozel, tarifler = k.nesne_ayir([f"{BAS}{x}{SON}" for x in s])
    assert kirik_sorulari(ozel, tarifler) == [[], [("nesne", "Can you see a bottle in this image?", False)], []]
    assert kirik_sorulari(ozel, tarifler, "Shelves lined with bottles.") == [[], [], []]       # karede başka şişe olabilir
    assert kirik_sorulari(["He walks."], [""]) == [[]]


def test_yirtik_kagit_denetciye_sorulur():
    ozel = ["She tears the letter in half.", "She drops the torn pieces of yellowed paper into the iron stove.", "She pockets the torn pieces of yellowed paper.", "She walks to the window."]
    assert kirik_sorulari(ozel, [MEKTUP, "", "", ""]) == [[], [("yirtik", "Is the paper in this image torn into pieces?", True)], [], []]
    assert 0.20 < denetci.ESIK["yirtik"] < 0.38 and denetci.onarim_metni("An old man. A kitchen.", ("yirtik", "Is the paper in this image torn into pieces?", True)) == ""


MEKTUP = "the letter, a folded yellowed paper letter with a red wax seal."


def test_yirtilan_mektup_sonraki_sahnede_yirtik_kalir():
    """"Drops the torn letter into the stove" mühürlü, bütün bir mektup çizdirdi (31 Aralık 2026, işlemcide aynı tohumla); yırtıldığı sahne doğruydu, aynen kalır."""
    s, ara = film(MEKTUP, "She opens the letter at the table.", "She tears the letter in half with both hands.", "She drops the torn letter into the iron stove. The letter falls onto the coals.",
                  "She looks at the two halves of the letter.", ara=[(1, "Macro insert shot of the letter tearing in half."), (2, "Macro insert shot of the letter on the coals.")])
    assert s[1] == f"Key object: {MEKTUP} She tears the letter in half with both hands."
    assert s[2] == "She drops the torn pieces of yellowed paper into the iron stove. The torn piece of yellowed paper falls onto the coals."
    assert s[3] == "She looks at the two torn halves of yellowed paper."
    assert ara == [(1, f"Key object: {MEKTUP} Macro insert shot of the letter tearing in half."), (2, "Macro insert shot of the torn pieces of yellowed paper on the coals.")]


def test_yirtilan_fotograf():
    s, _ = film("the photograph, a faded sepia photograph of a girl.", "She holds the photograph.", "She tears up the photograph.", "She gathers the photograph from the floor.", "She kisses a piece of the photograph.")
    assert s[2:] == ["She gathers the torn pieces of an old photograph from the floor.", "She kisses a torn piece of an old photograph."]


def test_yapistirilan_mektup_yeniden_butundur():
    s, _ = film(MEKTUP, "She grips the letter. She rips it to pieces.", "The pieces of the letter drift to the floor.", "She tapes the pieces of the letter back together.", "She reads the letter.")
    assert s[1] == "The torn pieces of yellowed paper drift to the floor."
    assert s[2:] == [f"Key object: {MEKTUP} She tapes the pieces of the letter back together.", f"Key object: {MEKTUP} She reads the letter."]


@pytest.mark.parametrize("olay", [
    "She tears open the letter.", "She tears the letter open.", "She tears the letter from his hand.", "She almost tears the letter in half.", "She tears a page from the notebook beside the letter.",
    "She folds the letter in half.", "Before she tears the letter up, she stops."])
def test_yirtilmayan_mektuba_dokunulmaz(olay):
    assert film(MEKTUP, olay, "She reads the letter.")[0] == [f"Key object: {MEKTUP} {olay}", f"Key object: {MEKTUP} She reads the letter."]


@pytest.mark.parametrize("tarif, beklenen", [
    (MEKTUP, "yellowed paper"), ("the ticket, a small red paper ticket with a gold edge.", "red paper"), ("the note, a folded note.", "paper"),
    ("the photograph, a faded black and white photograph of a girl.", "a black and white photograph"), ("the map, an old brown treasure map.", "brown map paper"),
    ("the notebook, a brown leather notebook.", ""), ("the letter, a torn yellowed letter.", ""), ("the photograph, a framed photograph.", ""), (VAZO, "")])
def test_yalniz_kagit_yirtilir(tarif, beklenen):
    assert kagit(tarif) == beklenen


def test_kopan_kolye_dagilan_incidir():
    """"The string snaps, and white pearls bounce" (gece pazarındaki inci kolye, 207. tur): sonraki sahnede kolye bütündü."""
    bas, kolye = "A woman in her thirties, wearing a red jacket and black trousers. A wet alley.", "Key object: the pearl necklace, a long white pearl necklace."
    metin = kirik_hafizasi(" ||| ".join(f"{bas} {kolye} {x} Medium shot." for x in ("She holds the necklace.", "The string snaps, and white pearls bounce over the stones.", "He pours the pearls into her palm.")))[0]
    assert metin.count("a long white pearl necklace.") == 1 and metin.count("the pearl necklace, a handful of loose white pearls from a broken string.") == 2
    assert kirik_hafizasi(metin)[0] == metin
    saglam = " ||| ".join(f"{bas} {kolye} {x} Medium shot." for x in ("She holds the necklace.", "The string of lights snaps.", "She smiles at the necklace."))
    assert kirik_hafizasi(saglam)[0] == saglam
