"""Yapanı ya da sahibi yazılmayan iş, el, çizme (video/otonom_edilgen.py)."""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "video"))

import otonom_kareler as k  # noqa: E402
from otonom_denetci import _insan  # noqa: E402
from otonom_edilgen import el_kadar_uzak, etkene, kolun_sahibi, sozsuz  # noqa: E402
from otonom_netlik import cizilir  # noqa: E402

KADRAJ = "Medium wide shot, eye-level, gentle push-in."
TERZI_HANIM = "A tailor named Nermin, about fifty, short curly auburn hair, wearing a grey linen dress, a black apron and brown leather shoes. A narrow sewing shop in the evening rain."
GELIN_MUSTERI = "the bride, a young woman of about twenty-four, long straight black hair, wearing a beige raincoat, blue jeans and white sneakers."
EBE = "A village midwife named Hatice, about fifty-eight, round face, grey-streaked brown hair, wearing a flowered cotton dress, a white apron and black rubber shoes. A dim stone farmhouse room during a storm."
GENC_ANNE = "the young mother, a woman of about twenty-two, damp dark hair, pale tired face, wearing a cream nightgown."
YENI_DOGAN_BEBEK = "the newborn, a tiny newborn baby, wrinkled pink skin, dark wet hair, wrapped in a white cotton blanket."
GEMI_USTASI = "A Viking shipbuilder named Leif, about forty-four, braided red beard, broad shoulders, wearing a brown leather vest over a grey wool tunic, dark trousers and brown boots. A misty fjord shore at dawn."
USTANIN_KIZI = "the daughter, a girl of about thirteen, long red braids, freckled nose, wearing a dark green wool dress, a leather belt and brown boots."
KEMANCI_SOKAKTA = "A street musician named Bora, about twenty-eight, long dark hair tied back, short beard, wearing a worn brown suede jacket, a black shirt, blue jeans and brown boots. A rainy square at night."
SALLI_NINE = "the old woman, a thin woman of about eighty, white hair in a bun, wearing a purple wool coat, a grey shawl and black shoes."
MARSTA = "An astronaut named Lara, about thirty-five, short black hair, wearing a white spacesuit with orange stripes, a clear round helmet and heavy white boots. A dusty red plain on Mars."
GEZGIN_ROBOT = "the rover, a small six-wheeled robot rover, a white body, one blue camera eye, a thin metal arm."
FIDAN_TUPTE = "Key object: the seedling, a tiny green seedling in a clear glass cylinder, two round leaves."
MOZAIKCI = "A Roman mosaic layer named Lucius, about thirty-nine, short curly dark hair, stubble, wearing a beige tunic, a brown leather belt and brown leather sandals. A sunlit villa courtyard."
KOLE_KIZ = "the slave girl, a thin girl of about twelve, tangled brown hair, wearing a torn grey tunic, barefoot."
SENATOR = "the senator, a heavy man of about sixty, bald head, double chin, wearing a white toga with a purple stripe and red leather shoes."
FOTOGRAFCI_HANIM = "A wedding photographer named Ceren, about thirty-two, short platinum hair, red glasses, wearing a black blazer, a white shirt, grey trousers and black boots. A garden wedding at golden hour."
DAMAT = "the groom, a tall man of about thirty, neat black hair, clean-shaven, wearing a navy suit, a white shirt and brown shoes."
BUYUKANNE = "the grandmother, a tiny woman of about eighty-five, silver curls, wrinkled face, wearing a lilac dress, a pearl necklace and white shoes."
KOPRU_USTASI = "An Inca bridge builder named Amaru, about forty, long black hair, bronze skin, wearing a red and yellow woven tunic and brown sandals. A deep Andean gorge at dawn."
KARDESI = "the brother, a younger man of about twenty-five, short black hair, a scar across his nose, wearing a brown woven tunic and brown sandals."


def _sahneler(bas: str, yanlar: list[str], *olaylar: str, esya: str = "") -> list[str]:
    """Botun yaptığı gibi: yan kişinin tarifi yalnız adının geçtiği sahnede; bütün film kurallarından geçmiş."""
    def tarifi(x: str) -> str:
        return "".join(f"{s} character: {y} " for s, y in zip(("Second", "Third"), (y for y in yanlar if re.search(rf"\b{re.escape(y.split(',')[0].removeprefix('the '))}\b(?!['’]s (?:anger|smile))", x))))
    return cizilir(" ||| ".join(f"{bas} {tarifi(x)}{esya + ' ' if esya and esya.split(',')[0].split()[-1] in x else ''}{x} {KADRAJ}" for x in olaylar)).split(" ||| ")


def test_yapani_yazilmayan_isi_kahraman_yapar():
    """Terzi ve gelin (2 Ocak): "The dress is lowered over the bride's shoulders" karesinde terzi yoktu, gelin düğmelerini kendi ilikliyordu."""
    son = _sahneler(TERZI_HANIM, [GELIN_MUSTERI], "The bride waits beside the sewing machine. She threads a needle.",
                    "The raincoat is slipped off and laid across the chair. The ivory gown is lowered over the bride's shoulders, the satin spilling to the floor.")
    assert "The tailor slips the raincoat off and lays it across the chair." in son[1] and "The tailor lowers the ivory gown over the bride's shoulders, the satin" in son[1]


def test_yapani_yazilinca_zamir_son_anilandir():
    """Ebe, genç anne ve bebek (2 Ocak): "She presses her lips to the baby" annedir; "the older woman" genç anne sanılıyordu."""
    son = _sahneler(EBE, [GENC_ANNE, YENI_DOGAN_BEBEK], "The young mother grips the edge of the bed. She wrings a cloth over the basin.",
                    "The newborn is lifted into the lamplight, tiny fists trembling. She smiles.",
                    "The newborn is placed in the young mother's arms. She closes her eyes, as the older woman draws the blanket around them both.")
    assert "The midwife lifts the newborn into the lamplight" in son[1] or "She lifts the newborn into the lamplight" in son[1]
    assert "The midwife places the newborn in the young mother's arms. The young mother closes her eyes, as the midwife draws" in son[2]


@pytest.mark.parametrize("cumle", [
    "The boat is lifted onto the crest by a huge wave.", "The door is pushed open.", "The red halter is pulled tight between them.", "The letter is tied with a blue ribbon.", "The shaded side of her face is softly lit.",
    "The path is carved into the cliff.", "The sky is painted red.", "The hut is set on a hill.", "Her gaze is drawn to the window."])
def test_durum_ve_ruzgarin_isi_edilgen_kalir(cumle):
    film = f"{TERZI_HANIM} She threads a needle. ||| {TERZI_HANIM} {cumle} She looks up."
    assert etkene(film) == film


def test_kimin_eli_oldugu_yazilan_edilgen():
    """"A new wedge is hammered into the handle by her small fists" (gemi ustası ve kızı): vuran kızdır; "her father" kahramandır, işi listede olmayan usta da insandır."""
    son = _sahneler(GEMI_USTASI, [USTANIN_KIZI], "The daughter steadies the far end of the plank. He swings the axe.",
                    "The axe head buries itself in the sand a hand's breadth from her boots. She freezes. Her father drops the handle and rushes to her.",
                    "A new wedge is hammered into the handle by her small, determined fists while he holds the blade steady. The daughter laughs.")
    assert USTANIN_KIZI in son[1] and "The shipbuilder drops the handle" in son[1] and "just a few centimeters from her boots" in son[1]
    assert "The daughter hammers a new wedge into the handle while he holds" in son[2]
    assert _insan(GEMI_USTASI) == 1


def test_kendi_omzuna_geciren_kahraman_degildir():
    film = " ||| ".join((f"{TERZI_HANIM} Second character: {DAMAT} The groom waits. She smiles.", f"{TERZI_HANIM} Second character: {DAMAT} The straps are pulled over his own shoulders. The groom laughs."))
    assert "The groom pulls the straps over his own shoulders." in etkene(film)


def test_sahipsiz_elin_sahibi():
    """Sokak kemancısı ve yaşlı kadın (2 Ocak): gövdesiz bir el çiziliyordu; göçüğün altından uzanan el kahramanın değildir."""
    son = _sahneler(KEMANCI_SOKAKTA, [SALLI_NINE], "He draws the bow, eyes shut. A string snaps.",
                    "A trembling hand reaches into the light, offering a coiled string. He looks up and finds the old woman before him. Nothing is said.")
    assert "The old woman's trembling hand reaches into the light" in son[1] and "Nothing is said" not in son[1]
    tek = f"{KEMANCI_SOKAKTA} He waits. ||| {KEMANCI_SOKAKTA} A pale hand waves weakly from behind the rock. He freezes."
    assert kolun_sahibi(tek) == tek
    assert "His gloved hand turns" not in kolun_sahibi(f"{KEMANCI_SOKAKTA} He waits. ||| {KEMANCI_SOKAKTA} A gloved hand turns the key. He freezes.")          # eldiveni tarifte yok
    assert "His scarred hand turns the key." in kolun_sahibi(f"{KEMANCI_SOKAKTA} He waits. ||| {KEMANCI_SOKAKTA} A scarred hand turns the key. He nods.")


def test_robotun_kolu_ve_kabindaki_fidan():
    """Mars'taki fidan (2 Ocak): "Its arm closes around the glass" robotundur; yalnız silindiriyle anılan fidanın tarifi sahneye gelir."""
    son = _sahneler(MARSTA, [GEZGIN_ROBOT], "The rover rolls closer. She kneels, the glass cylinder cradled against her chest.", "Its arm closes gently around the glass. She sinks to her knees in front of the rover.",
                    "Inside the cylinder the seedling stands upright. The rover blinks.", esya=FIDAN_TUPTE)
    assert "the glass cylinder with the seedling cradled" in son[0] and FIDAN_TUPTE in son[0]
    assert "The rover's arm closes gently around the glass" in son[1]


def test_yalniz_ofkesi_anilan_kisi_karededir():
    """Mozaik ustası, köle kız ve senatör (2 Ocak)."""
    son = _sahneler(MOZAIKCI, [KOLE_KIZ, SENATOR], "He presses a blue tile into the mortar while the slave girl hands him the next one. The senator taps his foot.",
                    "The slave girl sets the last tile. The senator's anger drains away. He kneels beside them, speechless.")
    assert SENATOR in son[1] and "The senator kneels beside them" in son[1]


def test_ayagi_sikisan_kisinin_bagini_kurtaran_keser():
    """"The trapped man's boot is stuck fast. He cuts the laces" (mağaracı, 2 Ocak): "he" kurtarandır, sıkışan değil; "A small hand puts a marble into it. He rolls it" sözünde de alandır."""
    magaraci = "A cave explorer named Tolga, about thirty-four, short brown hair, wearing a red climbing helmet, a grey overall and brown boots. A wet limestone cave."
    yarali = "the trapped man, a stocky man of about fifty, grey beard, blue eyes, wearing a torn green jacket, black trousers and black boots."
    son = _sahneler(magaraci, [yarali], "The trapped man lifts his head.", "The trapped man's boot is stuck fast. He cuts the laces with a knife.", "Both men collapse at the foot of the ladder, covered in dust, laughing like children. The trapped man wiggles his toes.")
    assert "He cuts the laces with a knife." in son[1] and "a stocky man of about fifty" in son[1]
    # benzetmedeki çocuklar kareye girmez
    kare = k.benzetmesiz(son[2])
    assert "covered in dust, laughing." in kare and "children" not in kare
    assert k.benzetmesiz("The twins like children's songs.") == "The twins like children's songs."


def test_yasi_ve_cinsi_tek_kisiye_uyan():
    """Düğün fotoğrafçısı (2 Ocak): "the young man" damattır, tarifi sahneye gelir; kahramanın cinsini "She lowers the camera" söyler."""
    son = _sahneler(FOTOGRAFCI_HANIM, [DAMAT, BUYUKANNE], "The shutter clicks, freezing the groom in mid-laugh. She lowers the camera. The grandmother watches from her chair.",
                    "The grandmother and the young man dance alone under the bulbs, her head barely reaching his chest.")
    assert DAMAT in son[1] and "The grandmother and the groom dance alone" in son[1]


def test_kardeslerin_biri_kahramandir():
    son = _sahneler(KOPRU_USTASI, [KARDESI], "He weaves the next handhold. His brother feeds him rope from the post.", "The brothers lie on their backs, chests heaving.")
    assert KARDESI in son[1] and "The bridge builder and his brother lie on their backs" in son[1]


@pytest.mark.parametrize("once, sonra", [
    ("It lands a hand's width from the jagged rock.", "It lands just a few centimeters from the jagged rock."), ("She stops an arm's length away from him.", "She stops one step away from him."),
    ("He holds the letter at arm's length.", "He holds the letter at arm's length."), ("The blade misses him by a hair's breadth.", "The blade misses him by just a few millimeters.")])
def test_olcu_olarak_yazilan_el_cizilmez(once, sonra):
    assert el_kadar_uzak(once) == sonra


def test_tek_cumlesi_sessizlik_olan_sahne_bos_kalmaz():
    film = f"{KEMANCI_SOKAKTA} He waits. ||| {KEMANCI_SOKAKTA} Neither of them speaks."
    assert sozsuz(film) == film


@pytest.mark.parametrize("bas", [
    "A salt harvester named Nuno, about forty, sunburned skin, short black hair, wearing a straw hat and a white shirt.", "An engraver named Otto, about sixty, grey beard, wearing a leather apron.",
    "A cloud watcher named Ida, about thirty, freckled cheeks, brown hair, wearing a yellow coat."])
def test_isi_listede_olmayan_kahraman_insandir(bas):
    assert _insan(bas) == 1


@pytest.mark.parametrize("bas", [
    "A snowman named Karlo, about seven, coal eyes, carrot nose, straw hair, wearing a red scarf.", "A small robot named Pip, about ten years old, painted hair, wearing a blue cap.",
    "A wooden puppet named Pino, about eight, painted black hair, wearing a red vest."])
def test_adi_ve_sapkasi_olan_kukla_insan_degildir(bas):
    assert _insan(bas) == 0


def test_icerideki_simsek_odaya_bulut_cizdirmez():
    """Köy ebesi (2 Ocak): odanın içine "dark storm clouds fill the sky" yazılıyordu."""
    assert k.simseksiz("Lightning flashes through the shutters as she wrings a cloth.") == "Dim stormy light comes through the shutters as she wrings a cloth."
    assert "through the window" in k.simseksiz("A small café with wooden tables and a counter. Lightning flashes. She looks up.")
    assert "Dark storm clouds fill the sky" in k.simseksiz("A windswept field. Lightning flashes. She looks up.")
