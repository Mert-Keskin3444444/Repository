"""Yapanı ya da sahibi yazılmayan iş, el, çizme (video/otonom_edilgen.py)."""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "video"))

import otonom_denetci as d  # noqa: E402
import otonom_kareler as k  # noqa: E402
from otonom_denetci import _insan  # noqa: E402
from otonom_edilgen import el_kadar_uzak, etkene, gerceklesmeyen, kolun_sahibi, repligi_sil, sozsuz, tarife_yazilan  # noqa: E402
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
    assert USTANIN_KIZI in son[1] and "The shipbuilder drops the handle" in son[1] and "just a few centimeters from the daughter's boots" in son[1]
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
    # İnka köprüsü eski çağdadır: tunik bol ve baştan geçme yazılır (netlik.cag_giysisi)
    assert KARDESI.replace("a brown woven tunic", "a loose brown woven tunic pulled over the head") in son[1] and "The bridge builder and his brother lie on their backs" in son[1]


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


FENER_BOYACISI = "A lighthouse painter named Ilona, about forty-one, sunburned nose, blonde hair under a bandana, wearing a white T-shirt, blue dungarees and grey canvas shoes. A tall striped lighthouse on a windy cliff."
BOYACI_CIRAGI = "the apprentice, a lanky boy of seventeen with freckles and curly red hair, wearing a yellow hoodie, jeans and white sneakers."


@pytest.mark.parametrize("once, sonra", [
    ("The apprentice does not dare to look down.", "The apprentice stares straight ahead."),
    ("The brush falls. Before she can scream, his hand closes around her wrist.", "The brush falls. His hand closes around her wrist."),
    ("He shakes his head before she can ask for the price.", "He shakes his head."),
    ("Instead of shouting, he slides a roll across the counter.", "He slides a roll across the counter."),
    ("He could simply climb out. Instead he wades back.", "He wades back."),
    ("She switches off every light. For a long moment nothing happens. Then the door opens.", "She switches off every light. Then the door opens."),
    ("He reads the spell a third time and still doesn't understand a word of it.", "He reads the spell a third time."),
    ("Her eyes fill, because her husband used to stand exactly like that.", "Her eyes fill."),
    ("Nobody on the bench dares to breathe, except the apprentice, who is chewing a mango.", "The apprentice is chewing a mango."),
    ("She doesn't want any of the new ones. She kneels.", "She kneels."),
    ("The apprentice laughs, and she cannot help joining in.", "The apprentice laughs, and she is joining in."),
    ("Nobody has ever seen her smile. She opens her notebook.", "She opens her notebook."),
    # olan iş, tek cümle ve sonucu söylenen istek kalır
    ("Nothing happens.", "Nothing happens."),
    ("She does not want to let go, so she bites the rope.", "She does not want to let go, so she bites the rope."),
    ("The apprentice waits until the paint can falls.", "The apprentice waits until the paint can falls."),
    ("She wants to paint the last patch.", "She wants to paint the last patch."),
])
def test_olmayan_is_kareye_yazilmaz(once, sonra):
    """Görüntü modeli "yapabilirdi", "yapmadan önce", "yerine" demeyi bilmez, sözdeki işi çizer (123. tur, 2 Ocak)."""
    film = " ||| ".join(f"{FENER_BOYACISI} Second character: {BOYACI_CIRAGI} {x} {KADRAJ}" for x in ("The apprentice holds the rope.", once))
    son = gerceklesmeyen(film).split(" ||| ")[1]
    assert f"{BOYACI_CIRAGI} {sonra} {KADRAJ}" in son


def test_yalniz_it_diye_gecen_hayvan_karededir():
    """"The grandson offers the meat with trembling fingers. At last it eats" (kartal, 2 Ocak)."""
    dul = "A Mongolian widow named Saran, about fifty-five, grey-streaked black braids, wearing a dark blue deel, a fur hat and brown felt boots. A snow-covered steppe."
    kartal = "the eagle, a large golden eagle with dark brown feathers, a yellow beak and leather jesses."
    torun = "the grandson, a shy boy of ten with red cheeks, wearing a brown sheepskin coat, grey trousers and black boots."
    son = _sahneler(dul, [kartal, torun], "The eagle turns its head away. The grandson watches.", "The grandson offers the meat with trembling fingers. At last it eats.")
    assert "At last the eagle eats." in son[1] and kartal in son[1]
    # başka hayvan anılıyorsa "it" odur
    son = _sahneler(dul, [kartal, torun], "The eagle turns its head away. The grandson watches.", "The grandson feeds a goat. It eats greedily.")
    assert "It eats greedily." in son[1] and kartal not in son[1]


def test_kemerinden_esya_sarkan_kisi_karededir():
    """"the key that swings from the drummer's belt" (kürekçi köle, 2 Ocak): kemer havada asılı kalıyordu."""
    kurekci = "A Roman galley slave named Marcus, about twenty-nine, shaved head, muscular, wearing a torn grey loincloth and bare feet. The dark lower deck of a Roman warship."
    davulcu = "the drummer, a fat man of about fifty with a gold earring, wearing a brown leather tunic and sandals."
    son = _sahneler(kurekci, [davulcu], "He keeps staring at the key that swings from the drummer's belt.", "The drummer lies under a fallen beam.")
    assert "the drummer, a fat man of about fifty" in son[0]


def test_turuyle_gelen_tek_hayvan():
    """"A huge black bird glides past her wing" (pilot ve akbaba, 2 Ocak): tarifi yazılmıyor, iki sahnede iki ayrı kuş çiziliyordu."""
    pilot = "A pilot of a tiny biplane named Lucía, about thirty, short curly brown hair under a leather flying cap, wearing a brown leather jacket, beige trousers and brown boots. The open cockpit of a red biplane above snowy peaks."
    akbaba = "the condor, a huge black condor with a white collar."
    son = _sahneler(pilot, [akbaba], "A huge black bird glides past her wing.", "The condor tilts its wings.")
    assert "The condor glides past her wing." in son[0] and akbaba in son[0]
    son = _sahneler(pilot, [akbaba], "A small white bird glides past her wing.", "The condor tilts its wings.")          # rengi uymayan başka kuştur
    assert "A small white bird glides" in son[0] and akbaba not in son[0]


def test_cocuk_kahramana_oglan_denince():
    """"A street child named Tomi ... The boy climbs onto the old man's shoulders" (fenerci, 2 Ocak): oğlan kahramandır, üçüncü kişi değil."""
    tomi = "A street child named Tomi, about eight, tousled black hair, wearing a patched brown jacket, short grey trousers and brown shoes. A foggy London street in 1890."
    fenerci = "the lamplighter, a tall old man with long white sideburns, wearing a black coat, a top hat and black boots."
    son = _sahneler(tomi, [fenerci], "Every evening he waits at the corner. The lamplighter raises the pole.", "The boy climbs onto the lamplighter's shoulders.")
    assert "The child climbs onto the lamplighter's shoulders." in son[1]


SATRANC_USTASI = ("A chess grandmaster named Viktor, about seventy, thick white eyebrows, wearing a brown tweed jacket, dark blue trousers and black shoes. A smoky chess club, green lamps, rows of wooden tables.")
RAKIBI = "the challenger, a skinny boy of fifteen with a shaved head, wearing a black hoodie, blue jeans and white sneakers."


@pytest.mark.parametrize("olay, beklenen", [
    ("He makes his move. The other leans forward and grins. Medium shot, side view, static.", "The challenger leans forward and grins."),
    ("The grandmaster yawns. Rain streams down the window. Medium shot, side view, both of them whole in the frame.", "The grandmaster yawns."),
    ("He slips on the wet floor, his hoodie soaked. Medium shot, side view, static.", "The challenger slips on the wet floor, his hoodie soaked."),
    ("He stands behind him and rubs his hands. Medium shot, side view, static.", "He stands behind him and rubs his hands."),
])
def test_filmin_obur_kisisi_karededir(olay, beklenen):
    """Satranç ustası ve çocuk, İskoç çoban ve oğlu, çellist ve annesi (125. tur, 2 Ocak): adı yazılmayan öteki kişi karede yoktu, yerine rastgele biri çiziliyordu."""
    film = cizilir(f"{SATRANC_USTASI} Second character: {RAKIBI} The challenger taps his foot. Medium shot, eye-level, static. ||| {SATRANC_USTASI} {olay}")
    sahne = film.split("|||")[1]
    assert beklenen in sahne and "Second character: the challenger" in sahne
    assert cizilir(film) == film


@pytest.mark.parametrize("olay", [
    "He makes his move. One of them smiles. The other leans forward. Medium shot, side view, static.",
    "A waiter brings tea. He stands behind him. Medium shot, side view, both of them whole in the frame.",
    "He pulls the blanket around him and waits. Medium shot, side view, static.",
])
def test_obur_kisi_belli_degilse_eklenmez(olay):
    sahne = cizilir(f"{SATRANC_USTASI} Second character: {RAKIBI} The challenger taps his foot. Medium shot, eye-level, static. ||| {SATRANC_USTASI} {olay}").split("|||")[1]
    assert "Second character" not in sahne


def test_kahraman_sonra_adiyla_gelirse_bastaki_he_otekidir():
    bas = "A dwarf king named Borin, about one hundred and fifty, a long red beard, wearing a golden crown, a dark green tunic and heavy brown boots. A torch-lit throne room, stone columns."
    yan = "the jester, a tiny man of about thirty with a pointed chin, wearing a red and yellow checkered costume and curled red shoes."
    film = cizilir(f"{bas} Second character: {yan} The jester picks up the crown. Medium shot, eye-level, static. ||| {bas} He marches up and down, sticking out his belly. A rumble rises from the king's chest. "
                     "Medium shot, side view, both of them whole in the frame.")
    assert "The jester marches up and down" in film and film.count("Second character: the jester") == 2


def test_onceki_sahnenin_ipi_kopar():
    film = cizilir(f"{SATRANC_USTASI} The grandmaster leans on the old rope. Medium shot, eye-level, static. ||| {SATRANC_USTASI} It snaps. He falls on his back. Medium shot, side view, static.")
    assert "The rope snaps." in film and "It snaps" not in film


def test_yasli_el_sahnede_olmayan_yaslinindir():
    bas = "A clown named Nilo, about thirty-four, a red foam nose, short black hair, wearing a yellow jacket, striped trousers and huge red shoes. A quiet hospital room, a bed by the window."
    yan = "the patient, a frail man of about ninety with sunken cheeks, wearing a light blue hospital gown."
    film = cizilir(f"{bas} Second character: {yan} The patient stares at the ceiling. Medium shot, eye-level, static. ||| {bas} A bony hand reaches out. Now it is the clown who cannot stop laughing. Medium shot, side view, static.")
    assert "The patient's bony hand reaches out." in film and "the clown is laughing" in film and film.count("Second character: the patient") == 2


CASUS = "the spy, a thin man of about forty with a pointed beard, wearing a long black cloak, a grey turban and brown boots."
KAHVECI = "An Ottoman coffee roaster named Hasan, about fifty-two, a thick black moustache, wearing a dark red fez, a striped vest, dark blue trousers and black shoes. A narrow coffeehouse, copper pots."


@pytest.mark.parametrize("once, sonra", [
    ('"One coffee, without sugar," whispers the spy. He waits.', "The spy whispers. He waits."),
    ("'One coffee, without sugar,' whispers the spy. He waits.", "The spy whispers. He waits."),
    ('The cloak hangs on the hook. "More coffee, gentlemen?" asks Hasan with a smile.', "The cloak hangs on the hook. Hasan speaks with a smile."),
    ('"Don\'t move. It is hot," he says softly.', "He speaks softly."),
    ("'Don't move. It's hot,' he says softly.", "He speaks softly."),
    ('The lamp goes out. "Papa!" The spy lies on the floor.', "The lamp goes out. The spy lies on the floor."),
    ('He shouts "Run!" and pulls him up.', "He shouts and pulls him up."),
    ('He says to the spy: "Drink." The spy smiles.', "He speaks to the spy. The spy smiles."),
    ("The sign says 'OPEN!' above the door. He waits.", "The sign says 'OPEN!' above the door. He waits."),
    ("The spy's cup and Hasan's pot are empty. He waits.", "The spy's cup and Hasan's pot are empty. He waits."),
])
def test_tirnaktaki_soz_kareye_yazilmaz(once, sonra):
    """Görüntü modeli tırnak içindeki sözü kareye yazı diye çizer (126. tur, 2 Ocak); bot çift tırnağı tek tırnağa çeviriyor, ikisi de tanınır."""
    metin = f"{KAHVECI} {once} Medium shot, eye-level, static."
    assert repligi_sil(metin) == f"{KAHVECI} {sonra} Medium shot, eye-level, static."
    assert repligi_sil(repligi_sil(metin)) == repligi_sil(metin)


@pytest.mark.parametrize("bos", [
    "Who keeps stealing the cups?", "Weeks pass.", "A hundred days later.", "The old horse did not survive the night.", "Nobody has ordered it like that since the war.", "What comes out sounds like a cat in a washing machine.",
])
def test_cizilemeyen_cumle_duser(bos):
    film = cizilir(f"{KAHVECI} He pours the coffee. Medium shot, eye-level, static. ||| {KAHVECI} {bos} He wipes the table. Medium shot, side view, static.")
    assert bos not in film and "He wipes the table." in film


ASCININ_FOKU = "the seal, a fat grey seal with long whiskers and dark eyes."
GEMI_ASCISI = "A Viking cook named Gunnar, about forty-eight, a braided blond beard, wearing a brown leather apron, a grey tunic, dark blue trousers and brown boots. The deck of a longship at sea, grey waves."


def test_hirsiz_filmin_tek_hayvanidir():
    film = cizilir(f"{GEMI_ASCISI} Second character: {ASCININ_FOKU} Cook and thief look at each other. Medium shot, side view, static. ||| {GEMI_ASCISI} He slides a bowl across the deck, and the thief claps with both flippers. "
                   "Medium wide shot, eye-level, both of them whole in the frame.")
    assert "The cook and the seal look at each other." in film and "the seal claps with both flippers" in film and film.count("Second character: the seal") == 2


def test_kurku_tutulan_hayvan_karededir():
    bas = "A bus driver named Tenzin, about fifty-five, grey stubble, wearing a red wool hat, a brown sheepskin jacket, dark blue trousers and brown boots. A narrow dirt road above a deep gorge, snow peaks."
    keci = "the goat, a stubborn white goat with a bell and one broken horn."
    film = cizilir(f"{bas} Second character: {keci} The goat stands on the road. Medium shot, eye-level, static. ||| {bas} Dust swallows the road exactly where the bus would have been. His hand searches for the white fur and clings to it. Wide shot, side view, static.")
    assert "Dust swallows the road. His hand clings to the goat." in film and film.count("Second character: the goat") == 2


def test_yasli_gozler_ninenindir_kucuk_kiz_kahramandir():
    bas = "A lighthouse keeper's daughter named Maren, about ten, freckles, two messy blond braids, wearing a yellow raincoat, a blue wool dress and green rubber boots. An old lighthouse at night, a huge glass lens."
    nine = "the grandmother, a tiny woman of about eighty-five, wearing a white headscarf, a black dress and grey wool socks."
    film = cizilir(f"{bas} Second character: {nine} The grandmother lights the stove. Medium shot, eye-level, static. ||| {bas} Up in the tower a small girl swings a lamp. Wide shot, side view, static. ||| "
                   f"{bas} A ship turns. Old eyes follow it through the window. Wide shot, eye-level, static.")
    assert "Up in the tower the daughter swings a lamp." in film and "The grandmother's old eyes follow it" in film and film.count("Second character: the grandmother") == 2
    gelen = cizilir(f"{bas} She trims the lamp. Medium shot, eye-level, static. ||| {bas} A small girl comes up the stairs. Wide shot, side view, static.")
    assert "A small girl comes up the stairs." in gelen


@pytest.mark.parametrize("tarif, yas", [
    ("A lighthouse keeper's daughter named Maren, about ten, freckles", 10), ("A sweeper named Karl, about seventy-four, bald", 75), ("a boy about eight months old, chubby", 1), ("a woman of about twenty-two, pale", 22),
    ("A dwarf king named Borin, about one hundred and fifty, a red beard", 100), ("A wolf, about two meters long", 40),
])
def test_yas_about_ile_yazilinca_da_okunur(tarif, yas):
    from otonom_kim import _yasi_kac
    assert _yasi_kac(tarif) == yas


def test_kahramanin_cinsinden_olmayan_zamir_yan_kisinindir():
    """Trapezci ve eşi, İnuit dede ve torunu (127. tur, 2 Ocak): adı geçmeyen kişinin tarifi sahneye gelmiyordu."""
    bas = "A trapeze artist named Irina, about twenty-nine, a platinum blonde bob, wearing a silver leotard and white tights. A big circus tent, ropes, spotlights."
    es = "the partner, a muscular man of about thirty-two with black curly hair, wearing a silver vest and white tights."
    film = cizilir(f"{bas} Second character: {es} The partner swings upside down. Medium shot, side view, static. ||| {bas} She lets go. Medium shot, side view, static. ||| "
                   f"{bas} His grip slips from her wrists to her fingers. Below them, two thousand people begin to breathe again. Wide shot, low angle, static.")
    assert "The partner's grip slips from her wrists" in film and film.count("Second character: the partner") == 2
    giden = cizilir(f"{bas} Second character: {es} The partner swings upside down. Medium shot, side view, static. ||| {bas} She lets go. Medium shot, side view, static. ||| {bas} When he is gone she sits down. Wide shot, low angle, static.")
    assert giden.count("Second character: the partner") == 1


def test_kisinin_anildigi_tek_cumle_dusmez():
    bas = "A court jester, a small man of about forty with a painted face, wearing a red and yellow costume and curled red shoes. A throne room, stone columns."
    sehzade = "the prince, a boy of nine with pale cheeks, wearing a white tunic and brown shoes."
    film = cizilir(f"{bas} Second character: {sehzade} The prince has not laughed for a year. The jester falls over his own feet. Medium shot, side view, static. ||| {bas} The jester has not slept for three nights. The jester rubs his eyes. Medium shot, side view, static.")
    assert "Second character: the prince" in film and "The prince has not laughed for a year." in film and "has not slept" not in film


def test_something_white_filmin_hayvanidir():
    bas = "A mountain guide named Ana, about thirty, short red hair, wearing a green jacket, dark blue trousers and brown boots. A flat field of ice under a violet sky."
    ayi = "the bear, a huge white polar bear with a scar on its nose."
    film = cizilir(f"{bas} Something white stands behind her. Wide shot, eye-level, static. ||| {bas} Second character: {ayi} The bear sniffs the air. Medium shot, side view, static. ||| {bas} Something orange flies past. Wide shot, eye-level, static.")
    assert "The bear stands behind her." in film and film.count("Second character: the bear") == 2 and "Something orange flies past." in film


def test_hayvan_kahramanin_yanindaki_de_karededir():
    aslan = "An old lion with a grey-streaked mane, a torn left ear. A dry savannah at dusk, cracked earth."
    film = cizilir(f"{aslan} Second character: the hare, a small brown hare with very long ears and a white tail. A hare hops up to his paws. Medium shot, side view, static. ||| "
                   f"{aslan} The king has not eaten for nine days. Two heads bend over the same puddle. The smaller one drinks first. Medium wide shot, eye-level, both of them whole in the frame.")
    assert "The hare drinks first." in film and film.count("Second character: the hare") == 2 and "has not eaten" not in film


def test_donen_guvercin_ve_ucuncu_yolcu_ana_esyadir():
    bas = "A garbage truck driver named Rosa, about forty-six, a black ponytail, wearing an orange jacket, grey trousers and black boots. A wet city street, street lamps."
    film = cizilir(f"{bas} Key object: the teddy bear, an old brown teddy bear with one button eye. She wipes the teddy bear. Medium shot, side view, static. ||| {bas} From now on the truck has a third passenger, tied to the grille. Medium shot, eye-level, static.")
    assert "the truck has the teddy bear, tied to the grille" in film and film.count("Key object: the teddy bear") == 2
    film = cizilir(f"{bas} Key object: the pigeon, a white pigeon with feathered feet. The pigeon sleeps in her hands. Medium shot, side view, static. ||| {bas} One comes back, circles twice and lands on her head. Medium shot, eye-level, static.")
    assert "The pigeon comes back, circles twice" in film and film.count("Key object: the pigeon") == 2


def test_farenin_yirtik_paltosu_post_degildir():
    assert "its coat torn from collar to hem" in k.benzetmesiz("The mouse bursts in, its coat torn from collar to hem.") and "its wet fur" in k.benzetmesiz("The mouse shakes its wet coat.")


@pytest.mark.parametrize("once, sonra", [
    ("He throws his head back and laughs like a little boy.", "He throws his head back and laughs."), ("She sleeps like a baby while the rain falls.", "She sleeps while the rain falls."),
    ("They giggle like children, covered in dust.", "They giggle, covered in dust."), ("He looks like a king.", "He looks like a king."), ("She is dressed like a boy.", "She is dressed like a boy."),
    ("He raises the broom like a sword.", "He raises the broom like a sword."), ("It cries like a child's toy.", "It cries."),
    ("He turns across the tiles, his cheek tilted as if against another cheek.", "He turns across the tiles, his cheek tilted."),
])
def test_kisiye_benzetme_kisiyi_degistirmez(once, sonra):
    assert k.benzetmesiz(once) == sonra


@pytest.mark.parametrize("dunya", ["The workshop of a medieval clockmaker, stone walls, wooden gears hanging from beams.", "The hut of an old fisherman on a cliff.", "A dim goldsmith's workshop with a brass lamp."])
def test_yerin_sahibi_kisi_sorularini_dusurmez(dunya):
    usta = "An elderly man of seventy-six, thin frame, wearing a dark blue wool robe and soft leather slippers. "
    assert not d._baskasi(usta + dunya, "He lowers a small brass gear into the clock.")
    assert d._baskasi(usta + dunya, "A soldier waits at the door.")


@pytest.mark.parametrize("giysi, soz, yabanci", [
    ("teal scrubs and white clogs", "He offers the doctor a half-melted chocolate.", "Another doctor enters."), ("a red boxing shirt and red boxing shoes", "He taps two fingers against the boxer's chest.", "A boxer waits in the ring."),
    ("a white spacesuit with an orange stripe", "The astronaut hugs the jar.", "An astronaut floats past the window."),
    ("a dented steel breastplate over a brown tunic", "The knight kneels in the mud.", "Two knights ride past."),
])
def test_isi_giysisinden_belli_olan_kahraman_baskasi_sayilmaz(giysi, soz, yabanci):
    bas = f"A woman of forty-five, medium build, dark eyes, wearing {giysi}. "
    assert not d._baskasi(bas, soz, "the father, a man of about thirty-five, wearing a grey hoodie") and d._baskasi(bas, yabanci, "the father, a man of about thirty-five, wearing a grey hoodie")


def test_gozde_parlayan_isik_ayna_degildir_otekiler_kavanozdur():
    bas = "A woman of forty, black hair, wearing a grey coat and brown boots. "
    assert not d._baskasi(bas, "Her dark eyes reflect a thousand points of light.") and d._baskasi(bas, "Her face is reflected in the mirror.")
    assert not d._baskasi(bas, "She fills the jar and lines it up with the others on the fence.") and d._baskasi(bas, "She walks home with the others.")


def test_burundan_verilen_nefes():
    assert k._omzu_iner("He exhales through his nose, eyes wet from the wind.") == "He lowers his shoulders, eyes wet from the wind."
    assert k._omzu_iner("He exhales, shoulders sinking.") == "He lowers his shoulders."
    assert k._omzu_iner("He exhales smoke through his nose.") == "He exhales smoke through his nose."


def test_ortusu_tutulan_hayvan_karededir():
    bas = "A woman in her late twenties, short black hair, wearing an orange climbing jacket, black leggings and brown hiking boots. An old mountain monastery with worn stone stairs."
    yak = "the yak, a huge shaggy black yak with long curved horns and a red woven blanket"
    film = cizilir(f"{bas} She climbs the worn stairs, one hand gripping the yak's blanket for balance. Medium wide shot, eye-level, static. ||| {bas} Second character: {yak}. The yak snorts. Medium shot, side view, static. ||| "
                   f"{bas} She hangs the yak's blanket on the wall. Medium shot, side view, static.").split(" ||| ")
    assert ["Second character: the yak" in x for x in film] == [True, True, False]


def test_genc_olan_antrenor_degildir():
    bas = "A man of twenty-four, tall, dark brown skin, shaved head, wearing a red boxing shirt, black shorts and red boxing shoes. An old boxing gym with brick walls."
    film = cizilir(f"{bas} He hits the heavy bag. Medium shot, side view, static. ||| {bas} Second character: the coach, a stout man of about sixty-five, grey stubble, wearing a grey tracksuit and black sneakers. "
                   "The coach shakes his head. The younger man lowers his fists, breathing hard. Medium shot, side view, static.")
    assert "The younger man lowers his fists" in film


def test_hastane_koridorunda_baba_uyuyan_cocuk_sanilmaz_sonunda_ucu_de_karededir():
    bas = "A woman of forty-five, warm brown skin, wearing teal scrubs and white clogs. A hospital corridor at four in the morning, white walls, a row of blue chairs."
    baba = "the father, a man of about thirty-five, messy brown hair, wearing a crumpled grey hoodie, blue jeans and white sneakers"
    oglan = "the boy, a boy of about four, blond hair, wearing green dinosaur pajamas and grey socks"
    film = cizilir(f"{bas} Second character: {baba}. Third character: {oglan}. She pushes through the doors. The father jumps up. The boy sleeps across two seats. Medium wide shot, eye-level, static. ||| "
                   f"{bas} She nods, just once. His knees give way, and he slides down the wall until he sits on the floor. Medium shot, side view, static. ||| "
                   f"{bas} Second character: {oglan}. The boy wakes, rubbing one eye, and looks from one grown-up to the other. Medium wide shot, eye-level, static, all three of them whole in the frame.").split(" ||| ")
    assert "Second character: the father" in film[1] and "the boy" not in film[1]
    assert "Third character: the father" in film[2] and "all three of them" in film[2]


def test_kavanozun_kapagi_kazanin_degildir_yaprak_fidanindir():
    bas = "An elderly woman of eighty, tiny and bent, wearing a purple knitted vest, a long floral skirt and brown boots. A mountain village yard in autumn."
    kazan = "the copper cauldron, a huge round copper cauldron with two iron handles"
    film = cizilir(f"{bas} Key object: {kazan}. She stirs the syrup in the copper cauldron. Medium shot, side view, static. ||| {bas} She fills the last glass jar and screws the lid shut. Medium shot, side view, static.")
    assert "screws the lid shut" in film and film.count("Key object:") == 1
    fidan = "the plant, a small green seedling with two round leaves in a clear glass jar of dark soil"
    film = cizilir(f"{bas} Key object: {fidan}. She holds the glass jar against the window. Medium shot, side view, static. ||| {bas} A third leaf has opened, no bigger than a fingernail. Medium shot, side view, static.")
    assert "A third leaf of the plant has opened" in film and film.count("Key object: the plant") == 2


def test_yerin_sahibi_isi_yazilmayan_kahramandir():
    bas = "A man of fifty-two, silver hair, wearing a black three-piece suit and polished black shoes. The office of a bank director, dark wood, a green desk lamp."
    temizlikci = "the cleaner, a woman of about forty, brown ponytail, wearing a light blue work dress and white sneakers"
    assert not d._baskasi(bas, "The director holds out the last spoon.", temizlikci) and d._baskasi(bas, "The doctor holds out the last spoon.", temizlikci)
    assert d._baskasi(bas, "He enters the baker's shop.", temizlikci)          # olayda girilen dükkânın sahibi içeride olabilir


@pytest.mark.parametrize("cumle", ["It is not a child.", "Neither of them breathes.", "Across the river somebody answers on a pot.", "Somewhere in the dark someone laughs."])
def test_cizilmeyecek_soz_kareden_cikar(cumle):
    bas = "A girl of nine, two short braids, wearing an orange T-shirt, a green skirt and yellow sandals. A wooden house on stilts above a river."
    film = sozsuz(f"{bas} She holds the radio. Medium shot, side view, static. ||| {bas} The radio slips into the water. {cumle} Medium shot, side view, static.")
    assert cumle not in film and "The radio slips into the water." in film


def test_arkadan_gelen_ses_kisi_sayilmaz():
    bas = "A man in his late twenties, short red hair, wearing a yellow firefighting jacket and black boots. The attic of a wooden house, old toys."
    assert not d._baskasi(bas, "A voice calls for help from behind the boxes, hoarse and polite.") and d._baskasi(bas, "A voice calls and a man steps out.")


def test_coban_kopeginin_adi_iki_kez_yazilmaz():
    assert k.turunu_yaz("The sheepdog circles her twice.") == "The sheepdog circles her twice." and k.turunu_yaz("The beagle circles her twice.") == "The beagle dog circles her twice."


FIRAVUN_MEZARI = "A boy of eight, round face, shaved head, wearing a white linen kilt and a blue bead necklace, barefoot. The unfinished tomb of a pharaoh, painted walls, oil lamps, ladders."
RUS_NINESI = "An old woman of seventy-eight, broad face, red cheeks, wearing an embroidered white blouse, a long red skirt and felt boots. A snowy village street in old Russia, wooden houses."
GENC_ASKER = "the soldier, a young man of about twenty-two, thin mustache, tired eyes, wearing a long grey army coat, a fur cap and worn black boots"


def test_duvardaki_kaz_sonraki_sahnede_canlanmaz():
    film = cizilir(f"{FIRAVUN_MEZARI} In front of his nose a painted goose has no eye. Medium shot, side view, static. ||| {FIRAVUN_MEZARI} He adds one blue dot. The goose looks back at him. Medium shot, side view, static.")
    assert "The painted goose looks back at him." in film
    canli = cizilir(f"{FIRAVUN_MEZARI} In front of his nose a painted goose has no eye. Medium shot, side view, static. ||| {FIRAVUN_MEZARI} A goose walks in from the yard. The goose looks at him. Medium shot, side view, static.")
    assert "The goose looks at him." in canli


def test_filme_a_ile_giren_yan_kisi_tarifindeki_kisidir():
    ilk = f"{RUS_NINESI} She carries two buckets on a wooden yoke. Medium wide shot, eye-level, static, the whole figure in the frame."
    film = cizilir(f"{ilk} ||| {RUS_NINESI} Second character: {GENC_ASKER}. At the gate stands a soldier with snow on his shoulders. Medium shot, side view, static.")
    assert "At the gate stands the soldier with snow on his shoulders." in film
    for cumle in ("The soldier waves at a soldier on the roof.", "He sits like a soldier."):
        assert cumle[:-1] in cizilir(f"{ilk} ||| {RUS_NINESI} Second character: {GENC_ASKER}. {cumle} Medium shot, side view, static.")
    assert not d._baskasi(RUS_NINESI, "She hums. Medium wide shot, the whole figure in the frame.") and d._baskasi(RUS_NINESI, "A dark figure stands at the gate.")


def test_kartalin_basligi_cikarilinca_kartal_karededir():
    bas = "A woman of forty-one, tall, long black hair in a ponytail, wearing a dark blue wool coat, grey riding trousers and black riding boots. The stone courtyard of an old caravan inn."
    kartal = "the eagle, a golden eagle with amber eyes, yellow claws and a leather hood"
    film = cizilir(f"{bas} Second character: {kartal}. The eagle sits on her raised glove. Medium shot, side view, static. ||| {bas} She takes off the leather hood and waits. Medium shot, side view, static.").split(" ||| ")
    assert "She takes off the eagle's leather hood and waits." in film[1] and f"Second character: {kartal}." in film[1]


def test_mezarin_sahibi_kipirdamayan_kimse_ve_gerdan_kisi_sorusunu_dusurmez():
    gozcu = "the overseer, a huge man of about fifty, bald, double chin, wearing a long pleated white robe and leather sandals"
    assert not d._baskasi(FIRAVUN_MEZARI, "The overseer bends toward the wall. Nobody moves. Then his double chin begins to tremble.", gozcu)
    assert d._baskasi(FIRAVUN_MEZARI, "The overseer bends toward the wall. His double waves from the door.", gozcu) and d._baskasi(FIRAVUN_MEZARI, "The pharaoh enters the tomb.", gozcu)
    film = cizilir(f"{FIRAVUN_MEZARI} He drops the brush. Nobody moves. Medium shot, side view, static. ||| {FIRAVUN_MEZARI} He picks up the brush. Medium shot, side view, static.")
    assert "Nobody moves" not in film and "He drops the brush." in film


def test_kisiye_benzetme_isiyle_birlikte_cikar_donemeyen_bakis_cizilmez():
    assert k.benzetmesiz("He tightens the clamps, one turn each, like a man buttoning a child's coat.") == "He tightens the clamps, one turn each."
    assert k.benzetmesiz("She bows like a queen greeting her people and smiles.") == "She bows and smiles."
    assert k.benzetmesiz("He looks like a man carrying a secret.") == "He looks like a man carrying a secret."
    film = gerceklesmeyen("A man of fifty. A canal. His eyes fill before he can turn away from the window. Medium shot, static. ||| A man of fifty. A canal. He waits until he can see the boat. Medium shot, static.")
    assert "His eyes fill." in film and "He waits until he can see the boat." in film


def test_terk_edilmis_tiyatroda_ne_calindigi_yazilir():
    bas = "A man of sixty, thin, long grey hair tied back, wearing a dark green velvet jacket, a white shirt and black trousers. An abandoned theater, torn red curtains. A black piano stands on the right."
    film = cizilir(f"{bas} He lifts the lid of the piano. Medium shot, side view, static. ||| {bas} A flashlight goes on. He goes on playing with his eyes closed. Medium shot, side view, static.")
    assert "He goes on playing the piano with his eyes closed." in film


def test_ucurtmanin_kuyrugu_onundur():
    bas = "A girl of eleven, dark skin, wearing a purple T-shirt, denim shorts and red sneakers. A hot city rooftop in summer, a water tank."
    ucurtma = "Key object: the kite, a diamond-shaped kite made of newspaper with a tail of red ribbons."
    film = cizilir(f"{bas} {ucurtma} She runs across the roof with the kite. Medium shot, side view, static. ||| {bas} She wets one finger and holds it up. She takes two ribbons off the tail. Medium shot, side view, static.")
    assert "off the tail of the kite." in film and film.count("Key object: the kite") == 2


CIFTCI = "A woman of fifty-two, sturdy, hazel eyes, grey-blonde braid, wearing a checkered flannel shirt, blue overalls and muddy green boots. A small mountain farm after heavy rain, a red tractor."
BUZAGI = "the calf, a newborn brown calf with a white star on its forehead and wobbly legs"


def test_kurulanan_ve_kucuk_sey_denen_buzagidir():
    film = cizilir(f"{CIFTCI} Second character: {BUZAGI}. The calf slides out of the ditch. Medium shot, side view, static. ||| {CIFTCI} She rubs it dry with her own flannel shirt. Its first breath is a sneeze. Medium shot, side view, static. ||| "
                   f"{CIFTCI} The small thing takes three steps and bumps into the tractor wheel. Medium shot, side view, static.").split(" ||| ")
    assert "She rubs the calf dry" in film[1] and "The calf takes three steps" in film[2] and all("Second character: the calf" in x for x in film)
    film = cizilir(f"{CIFTCI} Second character: {BUZAGI}. The calf sleeps. Medium shot, side view, static. ||| {CIFTCI} She fills a bucket. She lifts it with both hands. Medium shot, side view, static.").split(" ||| ")
    assert "She lifts it with both hands" in film[1] and "Second character:" not in film[1]


def test_deri_ceketli_punk_kahramanin_kendisidir():
    bas = "A woman of twenty-six, pale, long straight silver-dyed hair, wearing a black leather jacket, a white tank top, ripped black jeans and heavy black boots. A night train compartment, worn blue seats."
    rahibe = "the nun, a woman of about eighty, tiny, wrinkled face, wearing a black habit, a white veil and wire-rimmed glasses"
    film = cizilir(f"{bas} Second character: {rahibe}. The nun unwraps a sandwich. Medium shot, side view, static. ||| {bas} Second character: {rahibe}. The nun nods. The punk pulls one earphone out. Medium shot, side view, static.")
    assert "The woman pulls one earphone out." in film and not d._baskasi(bas, "The punk pulls one earphone out.", rahibe) and d._baskasi(bas, "Another punk waves.", rahibe)


def test_tezgahin_saticisi_kahramansa_kisi_sayilir_sonunda_ucu_de_karededir():
    bas = "A man of forty-four, tall, bald, wearing a white chef's jacket, a black apron, grey trousers and black clogs. A narrow street food stall at night, steam, paper lanterns."
    gurme = "the critic, a thin man of about fifty-five, silver hair, wearing a cream suit, a burgundy tie and shiny brown shoes"
    kopek = "the dog, a scruffy white dog with brown ears and a red bandana"
    turler = {x[0] for x in d.sahne_sorulari(bas, "He slides a bowl across the counter. Medium wide shot, eye-level, static.")}
    baska = {x[0] for x in d.sahne_sorulari(bas.replace("chef's jacket, a black apron", "linen shirt"), "He picks up a bowl. Medium wide shot, eye-level, static.")}
    assert "kisi" in turler and "kisi" not in baska
    film = cizilir(f"{bas} Second character: {gurme}. Third character: {kopek}. The critic smells the soup. Medium wide shot, eye-level, static. ||| {bas} Second character: {kopek}. The dog catches a noodle in the air. "
                   "The man turns to the pot, so that no one can see him smile. Medium wide shot, side view, static, all three of them whole in the frame.").split(" ||| ")
    assert "Third character: the critic" in film[1] and "all three of them" in film[1]


def test_goruntulu_aramadaki_baba_odada_degildir():
    bas = "A woman of thirty-four, slim, dark brown hair in a loose bun, wearing a grey cardigan, a white T-shirt, blue jeans and grey slippers. A small kitchen at night, a round table."
    baba = "the father, a man of about seventy, white stubble, thick glasses, wearing a brown knitted vest, a beige shirt, dark trousers and brown shoes."
    telefon = "the phone, a black smartphone with a cracked corner."
    olay = ("The father smiles from the screen of the phone. Only the father's head and shoulders show, small, inside the lit smartphone screen. She props the phone against the sugar bowl. "
            "Over-the-shoulder medium shot from behind her, eye-level, gentle push-in, the lit smartphone screen clear in the middle of the frame with the father inside it, the side of her face in the foreground.")
    son = "Real live-action drama film frame, 50mm lens."
    kare = k.sahne_promptu(bas, olay, son, k.KIMLIK, baba, telefon)
    assert "Only one person is in the room" in kare and "Exactly two" not in kare and "brown shoes" not in kare.split("The third reference")[0] and "on the smartphone screen: " in kare
    sorular = d.sahne_sorulari(bas, olay, baba, telefon, son)
    assert ("el", 2) in [x[:2] for x in sorular] and "cins" not in {x[0] for x in sorular} and "The face of a man is on the lit smartphone screen." in sorular[0][1]
    assert [x[1] for x in sorular if x[0] == "kisi"] == [d.ODADA_TEK.format("smartphone")]
    odada = olay.replace("Only the father's head and shoulders show, small, inside the lit smartphone screen. ", "")
    assert "Exactly two" in k.sahne_promptu(bas, odada, son, k.KIMLIK, baba, telefon) and "kisi" in {x[0] for x in d.sahne_sorulari(bas, odada, baba, telefon, son)}


def test_sudan_cikan_sey_filmin_tek_hayvanidir():
    bas = "A woman of twenty-four, small, freckled, short chestnut hair, wearing a beige explorer shirt, olive trousers and laced brown boots. A flooded underground cistern, stone columns, a narrow stone walkway."
    tarihci = "the historian, a tall man of about forty-five, black curly hair, round glasses, wearing a grey waistcoat, a white shirt, black trousers and brown leather shoes"
    samur = "the otter, a sleek brown otter with a white throat"
    film = cizilir(f"{bas} Second character: {tarihci}. Something slides out of the water and takes the pencil from his fingers. The thief sits on the walkway. Medium wide shot, side view, static. ||| "
                   f"{bas} Second character: {samur}. The otter dives. Medium wide shot, side view, static.").split(" ||| ")
    assert "The otter slides out of the water" in film[0] and "The otter sits on the walkway" in film[0] and "Third character: the otter" in film[0]
    film = cizilir(f"{bas} Second character: {tarihci}. Something glitters in the water. Medium wide shot, side view, static. ||| {bas} Second character: {samur}. The otter dives. Medium wide shot, side view, static.")
    assert "Something glitters in the water." in film


@pytest.mark.parametrize("once, sonra", [("The gap between the houses is wider than a man.", "The gap between the houses is very wide."), ("A wave taller than a man rises behind him.", "A wave, very tall, rises behind him."),
                                         ("The plant is taller than the girl.", "The plant is taller than the girl.")])
def test_olcu_diye_anilan_kisi_cizilmez(once, sonra):
    assert k.benzetmesiz(once) == sonra


def test_eldivenli_el_majesteleri_ve_sakal():
    bas = "A boy of twelve, skinny, short blond hair, wearing a patched brown jacket, a flat cap, short brown trousers and scuffed black boots. A train station in Victorian London, steam, iron columns."
    hanim = "the lady, a woman of about sixty, silver hair, wearing a dark green travelling dress, a feathered hat and grey gloves"
    film = cizilir(f"{bas} Second character: {hanim}. The lady waves. Medium wide shot, side view, static. ||| {bas} A gloved hand holds out a coin from the train window. Medium wide shot, side view, static.").split(" ||| ")
    assert "The lady's gloved hand holds out a coin" in film[1] and "Second character: the lady" in film[1]
    bas = "A woman of fifty-five, red cheeks, grey-brown hair under a white cap, wearing a grey wool dress, a flour-dusted apron and wooden clogs. A castle kitchen in medieval France, copper pots."
    kral = "the king, a thin boy king of about eleven, golden curls, wearing a purple velvet robe and a crown too big for his head"
    film = cizilir(f"{bas} Second character: {kral}. The king sits down. Medium wide shot, side view, static. ||| {bas} The crown lies in the flour. His Majesty is asleep with his head on the dough. Medium wide shot, side view, static.").split(" ||| ")
    assert "The king is asleep with his head on the dough." in film[1] and "Second character: the king" in film[1]
    bas = "A girl of nine, straight black bangs, round glasses, wearing a pink cotton kimono, a yellow obi and wooden sandals. A castle garden in feudal Japan, a red bridge, a pond."
    samuray = "the samurai, a broad man of about fifty, grey topknot, wearing black armor and straw sandals"
    film = cizilir(f"{bas} Second character: {samuray}. The samurai bows. Medium wide shot, side view, static. ||| {bas} The armored giant stands behind her. Medium wide shot, side view, static.").split(" ||| ")
    assert "The samurai stands behind her." in film[1] and "Second character: the samurai" in film[1]


def test_okunan_mektuptur_radyo_degil():
    bas = "A man of fifty-nine, heavyset, grey crew cut, wearing a navy work coat, a light blue shirt, grey trousers and black shoes. A tiny radio repair shop, a green desk lamp."
    radyo = "Key object: the radio, a small wooden radio with a cracked cream dial."
    film = cizilir(f"{bas} {radyo} He undoes four tiny screws and turns the radio over. Inside, folded small, is a letter. Medium shot, side view, static. ||| {bas} He reads it once. Medium shot, side view, static.")
    assert "He reads the letter once." in film


@pytest.mark.parametrize("cumle", ["Behind him somebody is shouting in three languages.", "Behind her someone calls."])
def test_arkadan_bagiran_karede_degildir(cumle):
    bas = "A man of twenty-seven, wiry, short curly black hair, wearing a green canvas jacket, dark jeans and brown boots. The stone alleys of an old city at noon."
    film = cizilir(f"{bas} He drops his map. {cumle} Medium wide shot, side view, static. ||| {bas} He sits down. Medium wide shot, side view, static.")
    assert cumle not in film and "He drops his map." in film


def test_siyah_ve_ofkeli_sey_teriyerdir():
    bas = "A woman of thirty-nine, tall, shaved head, wearing an orange raincoat, a black sweater, grey trousers and yellow rubber boots. The stone harbor of an old town in a storm, wet cobbles."
    teriyer = "the terrier, a small black terrier with a grey chin"
    film = cizilir(f"{bas} Second character: {teriyer}. The terrier slips off the wall. Medium wide shot, side view, static. ||| {bas} She reaches down with one arm. Something black and furious bites her sleeve and holds on. Medium shot, side view, static.").split(" ||| ")
    assert "The terrier bites her sleeve" in film[1] and "Second character: the terrier" in film[1]


def test_hukumdar_ascibasi_degildir():
    bas = "A boy of ten, thin, short black hair, wearing a white cotton tunic, a red sash, beige trousers and worn leather slippers. The palace kitchens of Topkapi, giant copper cauldrons."
    asci = "the head cook, a huge man of about fifty-five, red beard, wearing a white turban, a white robe and a wide leather belt"
    film = cizilir(f"{bas} Second character: {asci}. The head cook tastes the soup. Medium wide shot, side view, static. ||| {bas} Second character: {asci}. The old ruler lowers the spoon. The head cook closes his eyes. Medium wide shot, side view, static.")
    assert "The old ruler lowers the spoon." in film


def test_iki_robotlu_filmde_makine_sapkali_olandir_sonunda_kiz_da_karededir():
    bas = "A robot gardener, tall and thin, dented green metal body, one round amber eye, long jointed arms and a straw hat. A glass greenhouse on the Moon, rows of tomato plants."
    kiz, ari = "the girl, a girl of about seven, two black buns, wearing a silver jumpsuit and white boots", "the bee, a tiny round golden robot bee with glass wings"
    film = cizilir(f"{bas} Second character: {kiz}. The machine lifts its hat politely and waits. The girl comes out. Medium wide shot, side view, static. ||| "
                   f"{bas} Second character: {ari}. It kneels and gives her the seed, while the bee hums around its hat. Medium wide shot, side view, static, all three of them whole in the frame.").split(" ||| ")
    assert "The robot lifts its hat politely" in film[0] and "Third character: the girl" in film[1]


def test_yanik_kenar_gunlugundur():
    bas = "A woman of forty-eight, lean, black bob, wearing a cream apron over a black turtleneck, black trousers and brown clogs. A bookbinder's studio, paper stacks, a cast iron press."
    gunluk = "Key object: the diary, a small burned diary with a brown leather cover and blackened page edges."
    film = cizilir(f"{bas} {gunluk} She opens the diary. Medium shot, side view, static. ||| {bas} She lays a sheet of tissue over the burned edge and waits. Medium shot, side view, static.").split(" ||| ")
    assert "over the burned edge of the diary" in film[1] and "Key object: the diary" in film[1]


def test_kadrajdaki_kadin_ikinci_kisinin_kendisidir():
    bas, usta = "A man of thirty-six, short red beard, wearing a blue racing suit and black boots.", "the mechanic, a woman of about forty-five, brown ponytail, wearing red overalls and grey work boots."
    assert not d._baskasi(bas, "Medium wide shot, static, the whole woman in the frame.", usta) and d._baskasi(bas, "The boy waves.", usta) and d._baskasi(bas, "A woman waves.", usta)


def test_ortulu_ayna_kimseyi_gostermez():
    bas = "A man of fifty-three, slim, thin mustache, wearing a white shirt, grey trousers and black shoes. A barber shop after closing time, two leather chairs, a long mirror{}."
    assert not d._baskasi(bas.format(" covered with a sheet"), "He leans back.") and d._baskasi(bas.format(""), "He leans back.")


def test_dans_edenler_hemsire_ve_hastadir_cerrah_onceki_sahnede_yoktur():
    bas = "A woman of thirty-one, black curls, wearing a lavender nurse's uniform, a silver watch and white sneakers. A hospital corridor on New Year's Eve, a row of plastic chairs."
    hasta = "the patient, a man of about eighty, hospital gown, a drip stand, wearing striped socks"
    cerrah = "the surgeon, a tall man of about fifty, grey hair, wearing green scrubs and a surgical cap"
    film = cizilir(f"{bas} Second character: {hasta}. Third character: {cerrah}. The patient rolls his drip stand down the corridor like a dance partner. He bows. She takes his hand. A medium wide shot captures both of them, static. ||| "
                   f"{bas} Second character: {cerrah}. The surgeon leans in the doorway. The dancers do not see him. Medium wide shot, side view, static, all three of them whole in the frame.").split(" ||| ")
    assert "the surgeon" not in film[0] and "Third character: the patient" in film[1]
    assert "kisi" in {x[0] for x in d.sahne_sorulari(bas, "The surgeon leans in the doorway. The dancers do not see him.", cerrah, "", "", hasta)}


def test_bayiltilan_hasta_gergedandir():
    bas = "A man of forty-five, broad, short grey-blond hair, wearing a khaki ranger shirt, olive shorts and dusty boots. A dirt road through the African savanna, yellow grass, an open green jeep."
    film = cizilir(f"{bas} Second character: the rhino, a young rhino with a bandaged front leg. The rhino charges. Wide shot, side view, static. ||| {bas} The patient snores. Its big head rests on the ranger's lap. Medium wide shot, side view, static.").split(" ||| ")
    assert "The rhino snores. Its big head" in film[1] and "Second character: the rhino" in film[1]


def test_iri_olan_porsuktur_basrahip_kesistir():
    bas = "A hedgehog, small and round, brown spines, a wet black nose, wearing a red knitted scarf. A forest in late autumn, fog, a hollow log."
    film = cizilir(f"{bas} Second character: the badger, a big badger with a white stripe and round spectacles. The badger comes out. Medium wide shot, side view, static. ||| {bas} The big one takes off his spectacles. Wide shot, side view, static.").split(" ||| ")
    assert "The badger takes off his spectacles." in film[1] and "Second character: the badger" in film[1]
    bas = "A woman of twenty-nine, athletic, long red ponytail, wearing a yellow climbing jacket, black leggings and grey hiking boots. The ruins of a mountain monastery, a dry well."
    film = cizilir(f"{bas} Second character: the monk, a monk of about seventy-five, long white beard, wearing a black robe and felt boots. The monk lowers a rope. Medium wide shot, side view, static. ||| {bas} The abbot pulls her over the edge. Medium wide shot, side view, static.")
    assert "The monk pulls her over the edge." in film


def test_yeni_dogan_tay_ve_kucuk_olan():
    bas = "A Mongolian girl of thirteen, red cheeks, two black braids, wearing a blue deel with a yellow sash, a fox fur hat and leather boots. The steppe under a stormy sky, a white yurt."
    tay = "the foal, a newborn white foal with long thin legs"
    film = cizilir(f"{bas} Second character: {tay}. Only the newborn is left in the grass. She kneels down. Medium wide shot, side view, static. ||| "
                   f"{bas} Second character: {tay}. The little one drinks the milk, and the girl sleeps with her cheek on its back. Medium wide shot, side view, static.").split(" ||| ")
    assert "Only the foal is left" in film[0] and "The foal drinks the milk" in film[1]


def test_adanin_tek_arkadasi_yengectir_itilen_dugme_degildir():
    bas = "A man of thirty, lean, sandy beard, wearing a torn white sailor shirt, rolled-up brown trousers and no shoes. A tiny desert island, one palm tree, white sand."
    film = cizilir(f"{bas} Second character: the crab, a big red crab with one oversized claw. The crab climbs onto his knee. Medium shot, side view, static. ||| {bas} He throws the bottle. His companion raises the big claw. Wide shot, side view, static.").split(" ||| ")
    assert "The crab raises the big claw." in film[1] and "Second character: the crab" in film[1]
    bas = "A man of sixty-eight, round, white beard, wearing a brown corduroy vest, a cream shirt, grey trousers and felt slippers. A toy workshop, wood shavings, a small round window."
    film = cizilir(f"{bas} He holds a button against the hole. Medium shot, side view, static. ||| {bas} He gives it a push. It rattles across the workbench, over the ruler, and stops against his cup. Medium shot, side view, static.")
    assert "the button a push" not in film and not d._baskasi(bas, "It rattles across the workbench, over the ruler, and stops against his cup.")
    assert d._baskasi("A boy of ten. A palace.", "The ruler waves.")


def test_ikisi_de_zamirle_gecen_sahnede_antrenor_yoktur():
    bas = "A boy of eleven, stocky, short twists, wearing a green football shirt, white shorts, white socks and orange football boots. A muddy football pitch in the rain, a goal with a torn net."
    kaleci = "the goalkeeper, a tall girl of about twelve, blond ponytail, wearing a yellow jersey, black shorts and big gloves"
    hoca = "the coach, a short woman of about sixty, grey curls, wearing a red tracksuit and a whistle"
    film = cizilir(f"{bas} Second character: {kaleci}. Third character: {hoca}. She spreads her arms. He runs. A medium wide shot captures both of them, static. ||| "
                   f"{bas} Second character: {kaleci}. Third character: {hoca}. The coach stands below the tree, and the two rivals climb up from both sides. Wide shot, side view, static, all three of them whole in the frame.").split(" ||| ")
    assert "the coach" not in film[0] and "the goalkeeper" in film[0] and "the coach" in film[1]
    assert "kisi" in {x[0] for x in d.sahne_sorulari(bas, "The coach stands below the tree, and the two rivals climb up from both sides.", kaleci, "", "", hoca)}


@pytest.mark.parametrize("once, sonra", [
    ("He tears the dough in two. The crust shines. He wipes his eyes with the back of his wrist. Medium wide shot, static.", "He tears the dough in two. The crust shines. Medium wide shot, static."),
    ("He holds the lantern in one hand. He wipes his forehead.", "He holds the lantern in one hand. He wipes his forehead."),
    ("The stoker shovels coal. He wipes his forehead.", "The stoker shovels coal. He wipes his forehead."), ("He wipes his eyes. He folds the letter.", "He wipes his eyes. He folds the letter."),
    ("She kneads the dough. The girl covers her ears.", "She kneads the dough. The girl covers her ears.")])
def test_eli_dolu_kisinin_yuzune_giden_eli_ilk_kareye_yazilmaz(once, sonra):
    assert k.tek_is(once) == sonra


def test_hamurdan_bicimlenen_ekmek_cigdir():
    assert "a small braided loaf of raw pale dough and places it" in k.cig_hamur("He tears the dough in two, shapes one half into a small braided loaf and places it in front of the stool.")
    for x in ("He shapes the clay into a small bowl.", "She kneads the dough. She takes the golden loaf out of the oven."):
        assert k.cig_hamur(x) == x


def test_fenerin_kedisi_fareyi_bekler():
    bas = "An old lighthouse cat, a heavy grey tomcat with a torn left ear, yellow eyes and a white chin. A lighthouse kitchen with round walls, a small iron stove, a window over the sea."
    bekci = "the keeper, a man of about seventy, long white beard, wearing a navy sweater and yellow oilskin trousers"
    film = cizilir(f"{bas} He pretends to sleep. One eye is open by the width of a hair. Across the floor something small is pushing a crust of bread. Medium shot, static. ||| "
                   f"{bas} Second character: {bekci}. Third character: the mouse, a tiny brown mouse with big pink ears. The old man steps over both of them with the kettle in his hand. The little thief freezes. So does the hunter. Medium shot, static.").split(" ||| ")
    assert "He lies curled up." in film[0] and "the mouse is pushing a crust" in film[0] and "Second character: the mouse" in film[0]
    assert "The mouse freezes. So does the cat." in film[1]
    # boyu tutmayan hayvan o değildir
    assert "something small is pushing" in cizilir(f"{bas} Across the floor something small is pushing a crust of bread. ||| {bas} Second character: the bear, a huge brown bear. The bear sleeps.")


def test_ordek_basli_sap_semsiyenindir():
    bas = "A man of forty-six, broad, thick black moustache, wearing a blue uniform shirt, a dark tie, grey trousers and black shoes. The inside of a city tram at night, rows of wooden seats."
    kadin = "the passenger, a woman of about eighty-five, tiny, white hair, wearing a beige coat"
    film = cizilir(f"{bas} Second character: {kadin}. She is asleep with the duck's beak against her cheek. Medium shot, static. ||| "
                   f"{bas} Second character: {kadin}. Key object: the umbrella, a long black umbrella with a duck-head handle. Under the black umbrella they cross the empty square. Wide shot, static.").split(" ||| ")
    assert "the duck-head handle of the umbrella against her cheek" in film[0] and "Key object: the umbrella" in film[0]


def test_tekerlegi_sikisan_gezgin_aractir():
    bas = "A young astronaut of thirty, East Asian woman, short black hair, wearing a white space suit with a blue stripe. The surface of a grey moon, a lander with golden foil, black sky."
    arac = "the rover, a small six-wheeled white rover with one camera eye"
    film = cizilir(f"{bas} Second character: {arac}. The little machine rolls along in her footprints. Wide shot, static. ||| {bas} One of its wheels is stuck between two stones. She kneels. Medium wide shot, static.").split(" ||| ")
    assert "One of the rover's wheels is stuck" in film[1] and "Second character: the rover" in film[1]
    assert k.makine_mi(arac) and not k.makine_mi("the dog, a brown dog") and "kisi" in {x[0] for x in d.sahne_sorulari(bas, "She kneels beside the rover. Medium wide shot, static.", arac)}


def test_oyunda_kral_cocuktur_ejderha_gozluklu_babadir():
    bas = "A boy of six, chubby, freckles, messy orange hair, wearing a dinosaur pajama top, blue pajama bottoms and bare feet. A family living room on a Sunday morning, a brown sofa, a tower of cushions."
    baba = "the father, a tall man of about thirty-eight, orange beard, glasses, wearing a grey t-shirt and plaid pajama trousers"
    kardes = "the sister, a girl of about three, orange curls, wearing a yellow nightgown and bunny slippers"
    film = cizilir(f"{bas} King of the mountain! He stands on top of the cushions with a wooden spoon in his fist. Medium wide shot, static. ||| "
                   f"{bas} The dragon crawls out from under the blanket on all fours, roaring, and its glasses are crooked. The smallest knight hits it on the nose with a slipper. Medium wide shot, static. ||| "
                   f"{bas} Second character: {kardes}. Third character: {baba}. They lie in a heap on the carpet, and the king has put his crown on his little sister. Medium wide shot, static.").split(" ||| ")
    assert "King" not in film[0] and "He stands on top of the cushions" in film[0] and not d._baskasi(bas, "He stands on top of the cushions.")
    assert "The father crawls out from under the blanket on all fours, roaring, and his glasses are crooked. The sister hits him on the nose" in film[1]
    assert "the boy has put his crown on his little sister" in film[2]
    # gerçekten kral olan filmde söz değişmez
    assert "The king waves." in cizilir(f"{bas} King of the mountain! He jumps. ||| {bas} Second character: the king, a tall king of about fifty with a golden crown. The king waves.")


def test_karalti_sargili_erdir_cerceve_fotografin_degildir():
    bas = "A woman of seventy-seven, straight-backed, white hair in a braid crown, wearing a black dress with a silver brooch and laced black boots. A railway station, steam, flags, a station clock."
    er = "the soldier, a young man of about twenty, bandaged left eye, wearing a muddy greatcoat and army boots"
    hemsire = "the nurse, a woman of about thirty, white cap, wearing a grey dress, a white apron and black shoes"
    foto = "Key object: the photograph, a small creased photograph of a boy with a bicycle."
    film = cizilir(f"{bas} {foto} A tall shape on crutches stops before her. She looks at the bandage, then at the picture. A medium wide shot captures both faces, handheld. ||| "
                   f"{bas} Second character: {er}. Third character: {hemsire}. He drops both crutches. She is holding him up now. Medium wide shot, static, all three of them whole in the frame.").split(" ||| ")
    assert "The soldier on crutches stops before her" in film[0] and "Second character: the soldier" in film[0]
    assert "frame of the photograph" not in film[1]
    # tarifinde iz yoksa karaltı kimse değildir
    assert "A dark shape stands across the road" in cizilir(f"{bas} A dark shape stands across the road. ||| {bas} Second character: {er}. The soldier waves.")


def test_koprude_ayagi_kayan_katirdir():
    bas = "A woman of thirty-one, short, long thin braids, wearing a yellow windbreaker, green cargo trousers and grey sneakers. A narrow stone bridge over a fast mountain river, pine slopes, mist."
    katir = "the mule, a dark brown mule with two canvas bags on its back"
    film = cizilir(f"{bas} Second character: {katir}. The mule has stopped in the middle of the bridge. Medium wide shot, static. ||| "
                   f"{bas} The stones under its feet begin to slide. She slaps its hindquarters with both hands and screams. Medium shot, static.").split(" ||| ")
    assert "The stones under the mule's feet begin to slide." in film[1] and "Second character: the mule" in film[1]


def test_ikisi_birden_bakan_katip_ile_ogludur():
    bas = "A Hittite scribe's son of twelve, thin, shoulder-length black hair, wearing a short white tunic with a red belt and leather sandals. A palace archive cut into the rock, clay tablets on wooden shelves."
    katip = "the scribe, a man of about forty-five, black beard, bald, wearing a long white robe and leather sandals"
    kralice = "the queen, a woman of about thirty-five, tall pointed headdress, wearing a long purple robe and gold earrings"
    film = cizilir(f"{bas} Second character: {katip}. He presses the reed into the wet clay. The scribe counts the lines. Medium wide shot, static, both of them whole in the frame. ||| "
                   f"{bas} The tablet slips. They both stare at the hole. A medium wide shot captures both faces, handheld. ||| "
                   f"{bas} Second character: {katip}. Third character: {kralice}. The queen bends over the table, and smiles. Medium wide shot, static, all three of them whole in the frame.").split(" ||| ")
    assert "the scribe" in film[1] and "the queen" not in film[1]


def test_eskiden_olan_karede_degildir_eldeki_resim_elleri_dusurmez():
    bas = "A cobbler of fifty-nine, lean, grey stubble, wearing a green wool cap, a checked flannel shirt and a worn leather apron. A cobbler's shop below street level, shoes hanging from nails."
    film = cizilir(f"{bas} He stops, because the strap has the same buckle he once sewed on for his own daughter. Medium shot, static. ||| {bas} He smiles as he once did, and looks at the door. Medium shot, static.").split(" ||| ")
    assert "the same buckle." in film[0] and "daughter" not in film[0] and "smiles as he once did" in film[1]
    turler = {x[0] for x in d.sahne_sorulari(bas, "He holds the photograph in both hands. Medium wide shot, static.")}
    assert "el" in turler and "kisi" not in turler
    assert "el" not in {x[0] for x in d.sahne_sorulari(bas, "He holds the photograph in both hands. The customer waits. Medium wide shot, static.")}


def test_topraktan_cikan_madalyon_kopegin_boynuna_asilmaz():
    bas = "A young woman of twenty-six, athletic, long black hair in a braid, wearing a rust-colored canvas jacket, a grey shirt, dark green trousers and brown hiking boots. A ruined caravanserai courtyard with worn stone paving, a dry well."
    kazi = "the archaeologist, a man of about sixty-five, thin, white beard, wearing a khaki vest, a blue shirt, beige trousers and a straw hat"
    yan = f"Second character: {kazi}. Third character: the dog, a lean sand-colored dog with one white paw. Key object: the medallion, a bronze medallion the size of a palm with a star on it."
    film = cizilir(f"{bas} {yan} She brushes the sand away. The dog digs beside the archaeologist. Medium wide shot, static. ||| "
                   f"{bas} {yan} The archaeologist lies on his back, one hand on the dog's neck. She opens her dusty fist, and the medallion gleams in the last sun. Medium wide shot, static.").split(" ||| ")
    assert "Key object: the medallion" in film[1] and "around its neck" not in film[1] and "hangs" not in film[1]
    # boynuna takılı olan yine asılır
    takili = cizilir(" ||| ".join(f"{bas} Second character: the dog, a lean sand-colored dog with one white paw. Key object: the medallion, a bronze medallion on a leather collar. {x} Medium wide shot, static."
                                  for x in ("The medallion swings at the dog's neck. She kneels.", "She reads the medallion at the dog's neck.")))
    assert "the medallion" in takili.lower()


def test_ustune_golge_dusuren_usta_karededir():
    bas = "A girl of eleven, slender, straight light brown hair under a linen cap, wearing a patched brown wool dress, a white apron and wooden clogs. A medieval cathedral building site, scaffolding of rough poles, blocks of pale stone."
    usta = "the mason, a burly man of about fifty, grey beard, wearing a leather apron over a green tunic, brown hose and boots"
    film = cizilir(f"{bas} The mason's shadow falls across her hands, and she hides the figure in her apron. He holds out his open palm. Medium wide shot, static. ||| "
                   f"{bas} Second character: {usta}. The mason presses the stone sparrow into the niche. Medium wide shot, static.").split(" ||| ")
    assert "Second character: the mason" in film[0]


def test_cocugun_resmi_ve_avuctaki_biblo_kisi_sorusunu_dusurmez():
    bas = "A man of forty-four, medium build, short black hair, wearing a charcoal wool cardigan over a cream shirt, dark brown corduroy trousers and brown leather shoes. A narrow bookbinder's workshop, wooden press."

    def turler(olay, nesne=""):
        return {x[0] for x in d.sahne_sorulari(bas, f"{olay} Medium wide shot, static.", nesne=nesne)}
    assert {"kisi", "el"} <= turler("He opens the notebook with both hands while his thumb rests on a child's drawing of a house.")
    assert "kisi" not in turler("He opens the notebook with both hands while a child's face appears at the window.")
    assert {"kisi", "el"} <= turler("He hides the figure in his apron.", "the figure, a small stone figure of a sparrow")
    assert "kisi" not in turler("He hides behind the figure.", "the figure, a tall wax figure of a king")
    aile = bas.replace("A narrow bookbinder's workshop, wooden press.", "A family living room on a Sunday morning.")
    assert "kisi" in {x[0] for x in d.sahne_sorulari(aile, "He folds the blanket. Medium wide shot, static.")}


def test_deve_surucusunun_oglu_ve_fener_bekcisi_taninir():
    bas = "An old man of seventy-eight, stooped, long white beard, wearing a patched grey tunic, a brown wool cloak and worn leather shoes. A Seljuk caravan road beneath a stone tower, a low well with a wooden bucket."
    oglan = "the boy, a boy of about nine, thin, messy dark hair, wearing a dusty blue robe and straw sandals"
    baba = "the father, a man of about forty, black beard, wearing a white turban, a striped robe and boots"
    fener = "Key object: the lantern, a small iron lantern with a cracked pane."
    film = cizilir(f"{bas} Second character: {oglan}. {fener} A camel driver's boy stumbles out of the dust. The old man raises the lantern high above his head. Medium wide shot, static. ||| "
                   f"{bas} Second character: {oglan}. Third character: {baba}. {fener} The boy's father comes running down the road. The lantern keeper turns away and sits down. Medium wide shot, static.").split(" ||| ")
    assert "The boy stumbles out of the dust." in film[0] and "driver" not in film[0]
    assert "The old man turns away" in film[1]
    assert "kisi" in {x[0] for x in d.sahne_sorulari(bas, "The boy stumbles out of the dust. The old man raises the lantern. Medium wide shot, static.", f"{oglan}.")}


def test_askerin_tufegi_gibi_soz_askeri_kareye_getirmez():
    bas = "A boy of ten, thin, shaggy black hair, wearing an undyed linen tunic and a rope belt. A shipyard on the Bosphorus, ribs of a half-built galley, piles of planks."
    usta = "the shipwright, a broad man of about sixty, grey moustache, wearing a red cap, a leather apron and baggy brown trousers"
    elci = "the envoy, a tall man of about forty, trimmed beard, wearing a large white turban and a long green kaftan"
    assert k.benzetmesiz("He balances along the keel with the mallet over his shoulder like a soldier's musket, counting the ribs.") == "He balances along the keel with the mallet over his shoulder, counting the ribs."
    assert "like a king's crown" in k.benzetmesiz("The pastry looks like a king's crown.")
    film = cizilir(f"{bas} Second character: {usta}. The shipwright bends down beside him. The master stares at it, then at him. Medium wide shot, static. ||| "
                   f"{bas} Second character: {usta}. Third character: {elci}. The shipwright lifts him onto his shoulders, and the envoy holds up a ring. Medium wide shot, static.").split(" ||| ")
    assert "The shipwright stares at it" in film[0]


def test_kar_leoparinin_yaninda_he_tasiyicidir():
    bas = "A snow leopard with thick pale fur, black rosettes, a long heavy tail and ice-blue eyes. A high Himalayan ridge with prayer flags, a stone hut."
    tasiyan = "the porter, a wiry man of about thirty, sunburnt face, wearing a red wool hat, a patched blue coat, grey trousers and heavy boots"
    film = cizilir(f"{bas} Second character: {tasiyan}. She lies flat against the rock. Below her, the porter bends under his load. Wide shot, static. ||| "
                   f"{bas} He sits against the hut wall, staring, a tin of sardines open on his knee. She licks the last of the oil from it. Medium wide shot, static, both of them whole in the frame.").split(" ||| ")
    assert "The porter sits against the hut wall" in film[1] and "Second character: the porter" in film[1]
    assert "kisi" in {x[0] for x in d.sahne_sorulari(bas, "She lies flat against the rock. Below her, the porter bends under his load. Wide shot, static.", f"{tasiyan}.")}


def test_ceyrek_tur_esya_degildir_obanin_adi_kisi_degildir():
    bas = "A woman of fifty-one, sturdy, short curly grey hair, wearing a navy canvas apron over a striped long-sleeved shirt, black trousers and brown leather clogs. A luthier's attic workshop, violins hanging from a beam."
    film = cizilir(f"{bas} She squeezes warm glue into the split, then closes the first clamp a quarter turn at a time. Medium shot, static. ||| {bas} She tucks it under her chin and lifts the bow. The others on the beam hum back. Medium wide shot, static.")
    assert "quarter turn under" not in film
    assert {"kisi", "el"} <= {x[0] for x in d.sahne_sorulari(bas, "She lifts the bow. The others on the beam hum back. Medium wide shot, static.")}
    kiz = "A girl of nine, small, two black braids, wearing a red felt cap, a blue quilted jacket, a striped skirt and soft leather boots. A nomad camp on the Anatolian plateau, black goat-hair tents, a loom."
    assert "kisi" in {x[0] for x in d.sahne_sorulari(kiz, "She ties one red knot. Medium wide shot, static.")}
    assert "kisi" not in {x[0] for x in d.sahne_sorulari(kiz, "She looks up, and the whole camp moves at once. Medium wide shot, static.")}


def test_dul_kahramanin_kendisidir():
    bas = "An old woman of eighty-one, tiny, white hair under a black lace veil, wearing a long black dress, a grey wool shawl and black shoes. An Ottoman mansion's attic in 1910, trunks, a dusty piano."
    torun = "the granddaughter, a girl of about seven, light brown curls with a white ribbon, wearing a white lace dress, white stockings and black buttoned shoes"
    film = cizilir(f"{bas} Second character: {torun}. She winds the key. The granddaughter presses her ear to the wood. Medium wide shot, static. ||| {bas} Second character: {torun}. The granddaughter dances. The widow throws her head back. Medium wide shot, static.")
    assert "The old woman throws her head back" in film


def test_isi_ucurtmacilik_olan_kahramanin_adi_kisalmaz():
    bas = "A kite maker of forty, short black hair, wearing a blue apron over a white shirt, grey trousers and cloth shoes. A rooftop workshop full of paper kites."
    film = cizilir(" ||| ".join(f"{bas} Key object: the kite, a red paper kite shaped like a dragon. {x} Medium wide shot, static." for x in ("The kite maker glues the last scale onto the kite.", "The kite maker wipes her eyes.")))
    assert "The kite maker glues" in film and "The kite maker wipes" in film


def test_olayda_beliren_gozluk_ve_sapka_tarife_yazilir():
    bas = "A woman of thirty-two, petite, black hair in a low bun, wearing a white lab coat over a green turtleneck, grey trousers and white sneakers. A seed vault deep in a mountain, steel shelves."
    film = tarife_yazilan(f"{bas} She lowers the seed onto wet cotton. Medium shot, static. ||| {bas} She covers her mouth with both hands. Her glasses fog. Medium shot, static.")
    assert film.count("wearing thin-framed glasses, a white lab coat") == 2 and tarife_yazilan(film) == film
    sofor = "A bus driver in his 50s, round face, black moustache, wearing a light blue uniform shirt, a navy tie and black trousers. A minibus on a mountain road."
    yan = "Second character: the hunter, a man of about sixty, grey beard, wearing a green vest and boots."
    film = tarife_yazilan(f"{sofor} {yan} The hunter waves. Wide shot, static. ||| {sofor} {yan} A leaf lands on the hunter's vest. The driver takes off his cap. Wide shot, static.")
    assert film.count("wearing a dark blue peaked cap, a light blue uniform shirt") == 2 and "the hunter, a man of about sixty, grey beard, wearing a green vest" in film
    film = tarife_yazilan(f"{sofor} {yan} The hunter waves. Wide shot, static. ||| {sofor} {yan} The hunter takes off his hat. Wide shot, static.")
    assert film.count("grey beard, wearing a brown felt hat, a green vest") == 2 and "wearing a light blue uniform shirt" in film


@pytest.mark.parametrize("olay", ["He puts on his glasses and threads a needle.", "He takes the hat from the shelf and lifts his hat.", "A coin drops into his cap on the floor.", "The hunter's hat flies off.", "He puts on a hat and tips his hat.", "He pushes his cart."])
def test_sonradan_takilan_ya_da_baskasinin_olan_sapka_tarife_yazilmaz(olay):
    bas = "A man in his 50s, round face, black moustache, wearing a light blue shirt and black trousers. A quiet village street."
    metin = f"{bas} He waits. Wide shot, static. ||| {bas} {olay} Wide shot, static."
    assert tarife_yazilan(metin) == metin


def test_dronun_lakabi_ve_sayfanin_giysisi():
    bas = "A tall astronaut of thirty-eight, a Black man with a shaved head and a short beard, wearing a white spacesuit with orange stripes, thick gloves and heavy boots. An icy moon's surface, blue cracks in the ground."
    film = cizilir(f"{bas} Second character: the drone, a small round black drone with one green light. The drone dives into the hole. Medium wide shot, static. ||| {bas} The little machine rises out of the vapor. He holds out both palms. Medium wide shot, static.")
    assert "The drone rises out of the vapor" in film
    cocuk = "A boy of twelve, skinny, pale, red hair, wearing a page's blue tabard over a white shirt, grey hose and brown shoes. A castle kitchen in winter, a great hearth."
    film = cizilir(f"{cocuk} The page stands on a stool and stirs the cauldron. Medium wide shot, static. ||| {cocuk} The boy sneezes. Medium wide shot, static.")
    assert "The boy stands on a stool" in film
    yasli = "An old man of seventy, upright, tanned, white moustache, wearing a dark green veteran's uniform with medals and polished black boots. The deck of a retired paddle steamer, brass rails."
    yan = "Second character: the engineer, a stout man of about fifty, bald, wearing oil-stained blue overalls and heavy black shoes."
    assert "The old man salutes the city" in cizilir(f"{yasli} {yan} The engineer climbs out of the hatch. Medium wide shot, static. ||| {yasli} {yan} The old sailor salutes the city. The engineer waves. Medium wide shot, static.")


def test_goruntulu_aramada_yuzun_yani_ikinci_kadin_cizdirmez():
    bas = "A woman of thirty-four, slim, dark brown hair in a loose bun, wearing a grey cardigan, a white T-shirt, blue jeans and grey slippers. A small kitchen at night, a round table."
    ozel = ("The father smiles from the screen of the phone. Only the father's head and shoulders show, small, inside the lit smartphone screen. She props the phone against the sugar bowl. "
            "Over-the-shoulder medium shot from behind her, static, the lit smartphone screen clear in the middle of the frame with the father inside it, the side of her face in the foreground.")
    p = k.sahne_promptu(bas, ozel, "", k.KIMLIK, "The father, a man of about seventy, white stubble, wearing a brown knitted vest and a beige shirt.")
    assert "side of her face" not in p and "with the father inside it" in p and "Only one person is in the room" in p
    sorular = d.sahne_sorulari(bas, ozel, "The father, a man of about seventy, white stubble, wearing a brown knitted vest and a beige shirt.")
    sayi = [x for x in sorular if x[0] == "kisi"]
    assert sayi == [("kisi", "Is there exactly one person in the room, not counting the face on the smartphone screen?", True)] and not d.onarim_metni(bas, sayi[0], "The father, a man of about seventy.")


def test_baskasinin_onlugune_yapisan_cocuk_onluk_giymez():
    """Tuz madencisi ve çırağı (2 Ocak): "The boy clutches his apron" sözündeki önlük madencinindir. Haki üniformalı korucunun şapkası da hakidir."""
    madenci = "A Polish salt miner in his sixties, grey crew cut, wearing a leather apron, a grey shirt and wooden clogs. A salt mine."
    cocuk = "Second character: the boy, a boy of eleven with a lamp on his cap, wearing a torn brown shirt, grey trousers and wooden clogs."
    film = tarife_yazilan(f"{madenci} {cocuk} He lifts the lamp. ||| {madenci} {cocuk} The boy clutches his apron.")
    assert "white apron" not in film
    korucu = "Second character: the ranger, a young man with round glasses, wearing a khaki uniform and black boots."
    film = tarife_yazilan(f"{madenci} {korucu} He lifts the lamp. ||| {madenci} {korucu} The ranger takes off his cap.")
    assert film.count("wearing a khaki peaked cap, a khaki uniform") == 2


def _iki_sahne(bas, yanlar, *olaylar, cekim="Medium wide shot, side view, static."):
    def tarif(x):
        return " ".join(f"{s} character: {y}" for s, y in zip(("Second", "Third"), [y for y in yanlar if y.split(",")[0] in x.lower()]))
    return cizilir(" ||| ".join(" ".join(f"{bas} {tarif(x)} {x} {cekim}".split()) for x in olaylar)).split(" ||| ")


HATTAT_COCUK = "A boy of fourteen, thin, olive skin, wearing a white turban, a long brown robe and soft yellow leather shoes. A calligraphy workshop in Ottoman Istanbul, low desks."
HATTAT_USTASI = "the master, an old man with a long white beard, wearing a large white turban, a dark green kaftan and yellow leather slippers."
PADISAH = "the sultan, a tall man of about forty with a black beard, wearing a white turban with a red jewel, a red silk kaftan and black boots."
NEHIR_COCUGU = "A boy of eleven, wiry, brown skin, shaggy black hair, wearing a faded red wrap, a thin white shirt and bare feet. A wide brown river in monsoon season, palm trees."
FIL_YAVRUSU = "the elephant, a baby elephant with sparse reddish hair and a pink-edged ear."
FIL_ANASI = "the mother elephant, a huge grey elephant with long tusks and a painted forehead."
KOR_PIYANIST = "A man of seventy, thin, white hair combed back, dark glasses, wearing a black suit, a white shirt and polished black shoes. An empty concert hall, a grand piano."
REHBER_KOPEK = "the dog, a golden retriever in a brown leather harness."
PIJAMALI_DEDE = "A man of eighty-one, frail, pale, blue eyes, wearing striped pajamas, a brown dressing gown and felt slippers. A hospital room at night, a bed with rails."
DOVMELI_HEMSIRE = "the nurse, a big young man of about twenty-five with tattooed arms, wearing green scrubs and white clogs."
YASLI_KRALICE = "An old queen of about seventy, white hair in a high bun, wearing a black velvet gown with a silver chain and soft black shoes. A castle kitchen garden in the rain."
KRALICENIN_BAHCIVANI = "the gardener, a bent man of about seventy-five with a straw hat, wearing a patched brown coat, muddy trousers and wooden clogs."


@pytest.mark.parametrize("bas, yanlar, ilk, olay, beklenen, tarif", [
    (HATTAT_COCUK, [HATTAT_USTASI, PADISAH], "The master closes his eyes for a moment.", "The sultan straightens the apprentice's turban, and the master bows his head.", "The sultan straightens the boy's turban", PADISAH),
    (NEHIR_COCUGU, [FIL_YAVRUSU, FIL_ANASI], "The mother elephant stands on the bank. The elephant trumpets.", "He goes under, and a small trunk curls around his arm and pulls.", "and the elephant's small trunk curls around his arm", FIL_YAVRUSU),
    (KOR_PIYANIST, [REHBER_KOPEK], "The blind man follows the dog up the stairs.", "The old man bows. His guide lifts its ears.", "The dog lifts its ears.", "Second character: the dog, a golden retriever"),
    (PIJAMALI_DEDE, [DOVMELI_HEMSIRE], "The nurse looks in.", "The nurse plays three wrong notes. The patient winces and holds out his hand.", "The old man winces and holds out his hand.", DOVMELI_HEMSIRE),
    (YASLI_KRALICE, [KRALICENIN_BAHCIVANI], "The queen takes the spade from the gardener.", "They sit on the wall. The old fool tells her something, and the queen laughs.", "The gardener tells her something", ""),
], ids=["cirak", "hortum", "rehber", "hasta", "ihtiyar"])
def test_lakabiyla_anilan_filmin_kisisidir(bas, yanlar, ilk, olay, beklenen, tarif):
    """144-145. tur (2 Ocak): adı yazılmayan çırak, fil yavrusu, rehber köpek, hasta ve bahçıvan kareye yabancı sokuyor ya da hiç çizilmiyordu."""
    son = _iki_sahne(bas, yanlar, ilk, olay)
    assert beklenen in son[1] and tarif in son[1]


def test_iki_filden_irisi_anasidir():
    """"The calf stands on a shrinking island ... the big one stamps": "The elephant" ikisine de uyuyordu."""
    son = _iki_sahne(NEHIR_COCUGU, [FIL_YAVRUSU, FIL_ANASI], "The mother elephant stands by the elephant.", "The calf trumpets on the mud beside the elephant. On the far bank the big one stamps, and the mother elephant calls.")
    assert "The baby elephant trumpets" in son[1] and "the mother elephant stamps" in son[1]


def test_coban_degnegi_ve_benzetmedeki_cocuk_kisi_sorusunu_dusurmez():
    """"Her crook sinks": dolandırıcı değil değnektir. "as if at a child leaving for school": o çocuk karede yoktur."""
    kiz = "A girl of thirteen, slight, two light brown braids, wearing a sheepskin coat, a blue wool skirt, thick grey stockings and felt boots. A snowbound mountain pasture at night, a stone sheepfold."
    assert "kisi" in {x[0] for x in d.sahne_sorulari(kiz, "She raises her crook with both hands. Medium wide shot, side view, the whole girl in the frame.", "", "", "Real film frame.")}
    assert k.benzetmesiz("She waves at it as if at a child leaving for school.") == "She waves at it."
    # "as if it were a bird", "as if the devil were behind him" (müzik kutusu, 209. tur): benzetilen de karede yoktur
    assert k.benzetmesiz("He covers the open box with both hands as if it were a bird.") == "He covers the open box with both hands."
    assert k.benzetmesiz("He rows as if the devil were behind him, oars bending.") == "He rows, oars bending."
    assert k.benzetmesiz("The fish hangs level as if swimming.") == "The fish hangs level as if swimming."
    # "her thumb settling into the groove as if it had always been there" (merdane, 211. tur): geçmiş karede görünmez
    assert k.benzetmesiz("Her thumb settles into the groove as if it had always been there.") == "Her thumb settles into the groove."
    assert k.benzetmesiz("She strokes the wood like a cat's head.") == "She strokes the wood."          # 213. tur
    # 214. tur: arabaya yumurta, kucağa bebek çiziliyordu; ölçü bildiren kıyas kalır
    for once, sonra in (("He lays the grapes in the cart as gently as an egg.", "He lays the grapes in the cart gently."), ("He holds it as carefully as a newborn and smiles.", "He holds it carefully and smiles."),
                        ("He waits as still as a statue while the bird lands.", "He waits very still while the bird lands."), ("She is nearly as tall as the door.", "She is nearly as tall as the door.")):
        assert k.benzetmesiz(once) == sonra
    film = cizilir(f"{kiz} Nobody can see the end of the path. She walks on. Wide shot, side view, static. ||| {kiz} She kneels. Wide shot, side view, static.")
    assert "Nobody" not in film and "She walks on." in film


KOPRUDEKI_SOVALYE = "A knight of about forty-five, tall, grey stubble, a broken nose, wearing dented steel armor, a torn blue cloak and steel boots. A narrow stone bridge over a gorge, fog."
CILLI_YAMAK = "the squire, a freckled boy of thirteen with red hair, wearing a padded brown jacket, green hose and worn leather shoes."
SOBA_BASI_NINE = "A woman of sixty-eight, round, curly white hair, wearing a red checked apron over a grey dress, thick stockings and slippers. A farmhouse kitchen, a wood stove."
DOMUZ_YAVRUSU = "the piglet, a tiny pink piglet with one black ear."
SARMAN = "the cat, a big ginger tomcat with a white chin."
OTOPARKTAKI_KADIN = "A woman of thirty-six, tall, pale, short platinum hair, wearing a black leather coat, a grey turtleneck, black trousers and black ankle boots. An underground car park at night."
MUHBIR = "the informant, a thin nervous man of about forty, wearing a beige raincoat, a brown suit and brown shoes."


def test_unvaniyla_dedektif_ve_yavru_filmin_kisisidir():
    """146. tur (2 Ocak): "Sir Edmund", "The detective", "the cold little body" ve "the runt" kareye yabancı sokuyor ya da hiç çizilmiyordu."""
    assert "The knight draws his sword." in _iki_sahne(KOPRUDEKI_SOVALYE, [CILLI_YAMAK], "The squire hides behind him.", "Sir Edmund draws his sword.")[1]
    assert "Sir Edmund" in _iki_sahne(KOPRUDEKI_SOVALYE.replace("A knight of", "A knight named Edmund, of"), [CILLI_YAMAK], "The squire hides behind him.", "Sir Edmund draws his sword.")[1]
    assert "The woman waits beside the pillar" in _iki_sahne(OTOPARKTAKI_KADIN, [MUHBIR], "The informant nods.", "The detective waits beside the pillar with her hands in her pockets. The informant comes closer.")[1]
    son = _iki_sahne(SOBA_BASI_NINE, [DOMUZ_YAVRUSU, SARMAN], "The piglet squeaks at the cat.", "She rubs the cold little body with a towel. The cat curls around the runt.")
    assert "She rubs the piglet with a towel." in son[1] and "curls around the piglet" in son[1] and "a tiny pink piglet" in son[1]


def test_alkistan_patlayan_cadir_ve_cadirdaki_iki_kisi_cizilmez():
    """"The tent explodes" alkıştır, gerçek patlama değildir; "like two Indians in a tent" kareye iki kişi daha sokuyordu."""
    son = _iki_sahne(OTOPARKTAKI_KADIN, [MUHBIR], "The informant nods.", "She bows. The tent explodes. The informant smiles.")
    assert "explodes" not in son[1] and "She bows." in son[1]
    assert "explodes" in _iki_sahne(OTOPARKTAKI_KADIN, [MUHBIR], "The informant nods.", "The car explodes. The informant runs.")[1]
    assert k.benzetmesiz("They sit under the quilt like two Indians in a tent, the light between them.") == "They sit under the quilt, the light between them."


BALIKCI = "A man of fifty-five, broad, weathered brown skin, grey moustache, wearing a faded blue fisherman's smock, yellow rubber trousers and black rubber boots. A wooden fishing boat on a calm sea at dawn."
YEGEN = "the nephew, a skinny boy of fifteen with curly black hair, wearing a grey hoodie, blue jeans and white rubber boots."
KAR_LEOPARI = "A snow leopard with pale spotted fur, a very long thick tail and light green eyes. A steep rocky mountainside in Ladakh, patches of snow."
LEOPAR_YAVRUSU = "the cub, a small fluffy snow leopard cub with a torn ear."
BOKSOR = "A man of thirty-four, muscular, shaved head, wearing a black tank top, grey sweatpants and white boxing shoes. An empty boxing gym, a ring, heavy bags, peeling posters."
BOKSORUN_KIZI = "the daughter, a girl of six with a ponytail, wearing a pink tutu, a white T-shirt and sneakers."


def test_agdaki_govdeler_baliktir_ve_dusen_cumlenin_isi_yazilir():
    """147. tur (2 Ocak): "the silver bodies" insan gövdesi, "The youngster" yabancı bir çocuk çizdirebilirdi; "Nobody laughs." düşünce "Then he does." boşta kalıyordu."""
    son = _iki_sahne(BALIKCI, [YEGEN], "The nephew pulls the net.", "Something big thrashes among the silver bodies. Nobody laughs. Then he does. The nephew leans closer.")
    assert "among the silver fish" in son[1] and "Then he laughs." in son[1] and "Nobody" not in son[1]
    assert "silver bodies" in _iki_sahne(BOKSOR, [BOKSORUN_KIZI], "The daughter waves.", "Two robots with silver bodies stand in the ring. The daughter waves.")[1]
    assert "The cub looks down" in _iki_sahne(KAR_LEOPARI, [LEOPAR_YAVRUSU], "The cub yawns.", "She jumps the gully. The youngster looks down and jumps. The cub shakes itself.")[1]
    assert "The man kneels" in _iki_sahne(BOKSOR, [BOKSORUN_KIZI], "The daughter waves.", "The champion kneels and holds up his palms. The daughter hits one.")[1]


def test_duvardaki_afis_ve_korkuluk_benzetmesi_kisi_sorusunu_dusurmez():
    import otonom_denetci as d

    sorular = d.sahne_sorulari(BOKSOR, "The man kneels and holds up his palms. The daughter hits one. Medium wide shot, side view, both of them whole in the frame.", BOKSORUN_KIZI)
    assert any(s[0] == "kisi" and "two people" in s[1] for s in sorular)
    resimli = BOKSOR.replace("peeling posters", "a big poster showing a boxer")
    assert not any(s[0] == "kisi" for s in d.sahne_sorulari(resimli, "The man kneels and holds up his palms. The daughter hits one.", BOKSORUN_KIZI))
    assert k.benzetmesiz("The groom stands on a stool with his arms out like a scarecrow.") == "The groom stands on a stool with his arms out."


def test_kasigi_alan_el_otekinin_elidir():
    """148. tur (2 Ocak): "A hand takes the spoon out of his." kaşığı kendisinden alınan bulaşıkçının eli yazılıyordu."""
    asci = "A woman of sixty, tall, cropped grey hair, wearing a white chef's jacket, black trousers and black clogs. A restaurant kitchen."
    bulasikci = "the dishwasher, a shy young man of nineteen with a shaved head, wearing a grey T-shirt, black trousers and brown shoes."
    son = _iki_sahne(asci, [bulasikci], "The dishwasher stirs the pot.", "A hand takes the spoon out of his. The dishwasher looks up.")
    assert "Her hand takes the spoon out of his." in son[1]
    assert "The dishwasher's hand takes the spoon out of hers." in _iki_sahne(asci, [bulasikci], "The dishwasher stirs the pot.", "A hand takes the spoon out of hers. The dishwasher looks up.")[1]


def test_insan_gibi_anilan_hayvan_oyuncak_ve_kilik_degistiren_kahraman():
    su_samuru, balikcil = "An otter with sleek dark brown fur, a cream throat and short round ears. A fast river in autumn.", "the heron, a tall grey heron with a black crest."
    assert "The heron watches from the shallows" in _iki_sahne(su_samuru, [balikcil], "The heron bends its neck.", "The tall fisherman watches from the shallows. The heron waits.")[1]
    assert "The old fisherman" in _iki_sahne(su_samuru, [balikcil], "The heron bends its neck.", "The old fisherman rows past them. The heron waits.")[1]          # kimin sözü belli değil
    kiz, aslan = "A girl of five, chubby, blond pigtails, wearing a yellow nightgown and bare feet. A dark hallway at night.", "the lion, a toy lion made of brown corduroy, with one button eye."
    son = _iki_sahne(kiz, [aslan], "She grips the lion by its ear.", "She throws her friend at the coat.")
    assert "She throws the lion at the coat." in son[1] and "brown corduroy" in son[1]
    sehzade = "A young prince of seventeen, slender, curly black hair, wearing a white tunic, blue silk trousers and curled slippers. A palace kitchen in Baghdad."
    asci = "the cook, a woman of about fifty with a mole on her chin, wearing a brown dress, a white headcloth and wooden sandals."
    assert "The prince weeps over the onions" in _iki_sahne(sehzade, [asci], "The cook ties a cloth around his head.", "The kitchen boy weeps over the onions. The cook shrugs.")[1]
    assert "kitchen boy" in _iki_sahne(sehzade, [asci], "The cook ties a cloth around his head.", "The kitchen boy bows to the prince. The cook shrugs.")[1]


def test_yalniz_duyulan_kisi_ve_duvar_resmi():
    import otonom_denetci as d

    ressam = "A man of sixty-four, lean, long white hair tied back, wearing a blue coverall and canvas shoes. A subway tunnel, an unfinished mural of the sea on the tiles."
    polis = "the policewoman, a stocky woman of about thirty with a tight bun, wearing a dark blue uniform and black boots."
    son = _iki_sahne(ressam, [polis], "The policewoman comes closer.", "The beam wanders over a whale and a boat. Behind the column somebody coughs. The policewoman stops.")
    assert "over a whale and a boat, all painted on the wall." in son[1] and "somebody" not in son[1]
    assert "somebody" in _iki_sahne(ressam, [polis], "The policewoman comes closer.", "Behind the column somebody paints a boat. The policewoman stops.")[1]
    okul = "A boy of ten, thin, black hair, wearing a blue pinafore and worn black shoes. A village school, a stove."
    ogretmen = "the teacher, a young woman of twenty-five with long brown hair, wearing a green wool coat, a brown skirt and black boots."
    assert any(s[0] == "kisi" for s in d.sahne_sorulari(okul, "The boy answers the teacher in a different voice. Medium wide shot, side view, both of them whole in the frame.", ogretmen))


def test_olmayan_kisinin_esyasi_ve_film_boyunca_ustunde_olan_onluk():
    """149. tur (2 Ocak): "He has tied her flowered apron" kareye bir kadın sokuyor, kişi sorusu düşüyor, önlük yalnız ilk sahnede duruyordu."""
    dede = "An old man of about seventy-eight, thin, white stubble, wearing a brown cardigan, a white shirt, grey trousers and black shoes. A narrow kitchen, a gas stove."
    son = _iki_sahne(dede, [], "He has tied her flowered apron over his cardigan. He cracks an egg on the edge of the bowl.", "He pushes the better piece across to the empty chair.")
    assert "He has tied a flowered apron over his cardigan." in son[0] and all("wearing a flowered apron, a brown cardigan" in s for s in son)
    assert any(s[0] == "kisi" for s in d.sahne_sorulari(dede, "He has tied a flowered apron over his cardigan. Medium wide shot, side view, whole in the frame."))
    karisi = "the wife, a small woman of about seventy with grey curls, wearing a blue dress and black shoes."
    assert "the wife's flowered apron" in _iki_sahne(dede, [karisi], "He has tied her flowered apron over his cardigan. The wife laughs.", "He cracks an egg. The wife claps.")[0]
    assert "wearing a brown cardigan" in _iki_sahne(dede, [], "He has tied a flowered apron over his cardigan. He unties it again.", "He cracks an egg.")[1]          # sonraki sahnede yok
    assert "her blue dress" in _iki_sahne(dede, [], "He folds her blue dress. She waves from the garden gate.", "He closes the drawer.")[0]


def test_tas_dev_kapali_kepenk_ve_gosterge_ibresi():
    golem = "A huge grey stone golem with moss on its shoulders, two small glowing amber eyes and thick square hands. A snowy mountain village, wooden chalets, a frozen pond."
    kiz = "the girl, a small girl of about six with two red braids, wearing a blue woollen coat, a white scarf and red boots."
    son = _iki_sahne(golem, [kiz], "The villagers have closed their shutters. The girl holds up a snow globe.", "The giant holds its breath. In two steps the stone man kneels beside the girl.")
    assert "All the shutters are closed." in son[0] and "The golem holds its breath." in son[1] and "the golem kneels" in son[1]
    assert "the stone wheel" in _iki_sahne(golem, [kiz], "The girl waves.", "The golem turns the stone wheel. The girl laughs.")[1]
    balikci = "A woman of about sixty-three, sturdy, grey hair, wearing a blue dress, a white apron and worn sandals. A riverside market, baskets of fish."
    hirsiz = "the thief, a skinny boy of about nine in an oversized football shirt, torn shorts and bare feet."
    son = _iki_sahne(balikci, [hirsiz], "The boy crawls under the table, and a small hand feels its way over the edge.", "She pulls the thief out by the collar.")
    assert "and his small hand feels its way" in son[0]
    makinist = "A man of about thirty-eight, tall, a long blond beard, wearing a grey fur coat, heavy mittens and tall fur boots. A frozen railway station, an iced-over steam locomotive."
    assert "The needle of the round pressure gauge climbs." in _iki_sahne(makinist, [], "He hammers the ice from the wheel.", "The needle climbs. He pulls the whistle cord.")[1]
    terzi = "A tailor of about forty, short black hair, wearing a grey vest, a white shirt, black trousers and black shoes. A small sewing shop."
    assert "pressure gauge" not in _iki_sahne(terzi, [], "He threads the needle.", "The needle climbs through the cloth. He bites the thread.")[1]


def test_cizilen_kus_haritadaki_deniz_ve_teknenin_burnu():
    """150. tur (2 Ocak): kolundaki resim yerine canlı kuş, haritadaki deniz yerine gerçek deniz, teknenin burnu yerine kurdele çiziliyordu."""
    kiz = "A girl of ten, thin, long black braid, wearing a faded red dress and worn leather shoes. A harbor in 1915, white tents, a wooden jetty."
    asker = "the soldier, a young man of twenty with a thin moustache, wearing a torn khaki uniform and muddy boots."
    son = _iki_sahne(kiz, [asker], "The soldier draws a bird on the white cloth around his own arm.", "The soldier lifts his arm, and the bird waves.")
    assert "draws a bird on" in son[0] and "the drawn bird waves" in son[1]
    assert "drawn bird" not in _iki_sahne(kiz, [asker], "The soldier draws a bird on the sand.", "A real bird lands. The soldier feeds the bird.")[1]
    assert "drawn" not in _iki_sahne(kiz, [asker], "The soldier draws a bird on the wall.", "The girl touches the bird carved in the stone. The soldier waves.")[1]
    haritaci = "An Ottoman mapmaker of fifty-eight, lean, grey beard, wearing a white turban, a dark green kaftan and yellow slippers. A palace study, a low table, a window over the Bosphorus."
    kedi = "the cat, a fat white cat with one brown ear."
    cirak = "the apprentice, a round-faced boy of thirteen wearing a small red cap, a beige tunic, blue trousers and brown slippers."
    son = _iki_sahne(haritaci, [kedi, cirak], "The cat leaves four paw prints in the middle of the ocean.", "Key object: the map, a large parchment map painted with ships and coastlines. The mapmaker turns the first paw into an island and sets the culprit on the table. The apprentice bows.")
    assert "in the middle of the painted ocean on the map." in son[0] and "the first paw print into an island and sets the cat on the table" in son[1]
    kaptan = "An old sailor of seventy, white beard, wearing a blue sweater, brown trousers and black boots. A harbor, a red fishing boat on chains."
    son = _iki_sahne(kaptan, [], "Pull! He drags the rope over his shoulder.", "The red bow slides onto the sand. He takes off his cap.")
    assert "Pull!" not in son[0] and "The red bow of the boat slides" in son[1]
    kemanci = "A violinist of thirty, black hair, wearing a black suit and black shoes. A harbor, a small boat."
    assert "bow of the" not in _iki_sahne(kemanci, [], "He tucks the violin under his chin.", "The bow touches the strings. He closes his eyes.")[1]


def test_yosundan_cikan_el_ve_lambanin_kolu():
    kasif = "A cave explorer of twenty-nine, short, black curly hair, wearing a yellow helmet, an orange coverall and black rubber boots. A forest hillside, moss and grass."
    jeolog = "the geologist, a lean man of fifty-five with a grey goatee, wearing a blue helmet, a grey coverall and green rubber boots."
    son = _iki_sahne(kasif, [jeolog], "The explorer pulls the geologist up by the strap.", "A hand breaks through the moss. She drags herself out and reaches back for the geologist.")
    assert "Her hand breaks through the moss. She drags herself out" in son[1]
    onarimci = "A ceramic restorer of thirty-three, tall, short beard, wearing a white coat, grey trousers and white sneakers. A workshop. A magnifying lamp on a steel arm stands on the left."
    for olay in ("He turns the shard with tweezers.", "Under the lamp his pupils are as small as pinheads."):
        assert any(s[0] == "kisi" for s in d.sahne_sorulari(onarimci, f"{olay} Close medium shot, side view, both hands in the frame.")), olay
    assert not any(s[0] == "kisi" for s in d.sahne_sorulari(onarimci, "His pupils laugh at the back of the room. Medium wide shot, side view."))


def test_sure_ve_ses_sozu_cizilmez_tufegin_namlusu_ficidan_ayrilir():
    """151. tur (2 Ocak): "Three seconds.", "Shhh, shhh." kareye yazı diye geçebiliyor; "the barrel" fıçı, "the young one" üçüncü bir kişi sanılıyordu."""
    robot = "A small cleaning robot with a round white body, one green camera eye and two thin rubber arms. A deserted space station, dark corridors, a greenhouse behind glass."
    astronot = "the astronaut, a pale man of about forty with a brown beard, wearing a grey flight suit and white socks."
    son = _iki_sahne(robot, [astronot], "Day four hundred. It rolls past sleeping screens.", "The astronaut drags himself out, and something red and round is held out to him. He bites into it.")
    assert "Day four" not in son[0] and "and the robot holds something red and round out to him." in son[1]
    supurgeci = "A street sweeper of forty-three, lanky, grey stubble, wearing an orange vest, dark green trousers and black boots. A wide empty boulevard, plane trees."
    son = _iki_sahne(supurgeci, [], "His broom pushes the leaves into a pile. Shhh, shhh. He stops.", "Night falls. Three seconds. He leans the broom against the tram.")
    assert "Shhh" not in son[0] and "Night falls." in son[1] and "Three seconds" not in son[1]
    avci = "An old hunter of seventy, white moustache, wearing a brown felt cloak, a grey fur cap and leather boots. A snowy birch forest."
    assert "He lowers the rifle." in _iki_sahne(avci, [], "He steps out with a lantern and a rifle.", "Two yellow lights go out. He lowers the barrel.")[1]
    assert "He lowers the barrel." in _iki_sahne(avci, [], "He rolls a wooden barrel to the cart, his rifle on his back.", "The cart stops. He lowers the barrel.")[1]
    nine = "A grandmother of seventy-six, tiny, silver braid, wearing a purple vest over a flowered dress, thick socks and plastic slippers. A village kitchen, a wood stove."
    torun = "the granddaughter, a woman of twenty-four with short blue hair, wearing a black hoodie, ripped jeans and grey socks."
    assert "The granddaughter films with her phone." in _iki_sahne(nine, [torun], "The granddaughter kneads.", "The young one films with her phone. The granddaughter laughs.")[1]


def test_sonradan_gelen_coban_kurdun_yaninda_degildir():
    kurt = "A wolf with thick grey fur, yellow eyes and a scar across its muzzle. A snowy birch forest at night, a frozen stream."
    coban = "the shepherd, an old man of about seventy with a white moustache, wearing a brown felt cloak, a grey fur cap and brown leather boots."
    son = _iki_sahne(kurt, [coban], "The wolf digs, and a wet pink nose comes out. They stare at each other. Both of them whole in the frame.", "An old man steps out with a lantern. The shepherd waits.")
    assert "shepherd" not in son[0] and "shepherd" in son[1]


def test_hayvan_annesi_insan_sayilmaz():
    from otonom_denetci import sahne_sorulari
    from otonom_edilgen import hayvan_ebeveyni

    assert hayvan_ebeveyni("An elephant mother with wrinkled grey skin") == "A mother elephant with wrinkled grey skin"
    assert hayvan_ebeveyni("A big old bear mother licks the cub.") == "A big old mother bear licks the cub."
    assert hayvan_ebeveyni("The wolf father's tail") == "The father wolf's tail"
    for ayni in ("A dog dad of thirty-four, wearing jeans", "the boy and his mother", "a cow herder's mother", "the cat mother-in-law", "the dog and father", "An old mother", "A mother elephant with long tusks"):
        assert hayvan_ebeveyni(ayni) == ayni
    bas = "A mother elephant with wrinkled grey skin, long cracked tusks and a torn left ear."
    assert not any(tur == "kisi" for tur, *_ in sahne_sorulari(bas, "She pushes her forehead against its back.", "the calf, a tiny elephant calf with fuzzy brown hair on its head"))


def test_yirmilik_kayakci_the_boy_eseginden_inen_the_rider():
    from otonom_netlik import cizilir

    kopek = "An avalanche rescue dog, a large golden retriever with a red harness. A steep snowy slope below rocky peaks."
    rehber = "Second character: the mountain guide, a woman of forty-five with a sunburnt face and grey braids, wearing a blue ski suit and white ski boots."
    kayakci = "Second character: the buried skier, a young man of twenty with snow in his black beard, wearing a green ski jacket and black ski trousers."
    film = f"{kopek} {rehber} The woman shovels with both arms. ||| {kopek} {kayakci} The boy opens his eyes. He grips the red harness."
    assert "The buried skier opens his eyes." in cizilir(film).split(" ||| ")[1]

    hoca = "Nasreddin Hodja, a cheerful plump man of sixty with a round white beard, wearing a red robe and pointed brown shoes. A dusty Anatolian village road."
    esek = "the donkey, a small grey donkey with long ears and a striped saddle blanket."
    berber = "the barber, a lean man of forty with a black moustache, wearing a white apron over a blue shirt, grey trousers and brown sandals."
    film = (f"{hoca} Second character: {esek} He rides through the village facing the tail. ||| {hoca} Second character: {berber} Third character: {esek} The barber points at the donkey's head. ||| "
            f"{hoca} Second character: {esek} The donkey sits down in the middle of the road. The rider slides off slowly and lands beside it. They look at each other, nose to nose.")
    son = cizilir(film).split(" ||| ")[2]
    assert "He slides off slowly" in son and "the barber" not in son


def test_hayvan_kahramanin_filminde_ucu_birden():
    from otonom_netlik import cizilir

    fil = "An elephant mother with wrinkled grey skin and long cracked tusks. A dry savanna waterhole at dusk."
    yavru = "the calf, a tiny elephant calf with fuzzy brown hair on its head."
    korucu = "the ranger, a man of thirty-six with dark skin and a shaved head, wearing a khaki shirt, khaki shorts and brown boots."
    film = (f"{fil} Second character: {yavru} The calf is stuck in the mud. She pushes it. Medium wide shot, both of them whole in the frame. ||| "
            f"{fil} Second character: {korucu} The ranger crawls closer on his stomach. She spreads her ears. Wide shot, all three of them whole in the frame.")
    assert "Third character: the calf" in cizilir(film).split(" ||| ")[1]


def test_giden_kisi_sahnede_kalmaz_kadraj_yabanci_degildir():
    from otonom_denetci import _baskasi, sahne_sorulari
    from otonom_edilgen import giden_kisi

    sofor = "A bus driver of fifty-four, heavyset, grey moustache, wearing a light blue uniform shirt, navy trousers and black shoes. An old city bus on a rainy night."
    kiz = "Second character: the student, a thin girl of nineteen with long red hair, wearing a mustard coat and brown ankle boots."
    film = f"{sofor} {kiz} He taps the pole with his ring. ||| {sofor} {kiz} She is gone, but the case is still on the seat. He grabs it."
    ilk, son = giden_kisi(film).split(" ||| ")
    assert kiz in ilk and kiz not in son and "The case is still on the seat. He grabs it." in son
    donen = f"{sofor} {kiz} He taps the pole with his ring. ||| {sofor} {kiz} She is gone. The student waves from the street."
    assert giden_kisi(donen) == donen
    assert giden_kisi(film.replace("She is gone, but the", "The")) == film.replace("She is gone, but the", "The")
    assert not _baskasi(sofor, "He runs into the rain. Wide shot, side view, the whole man in the frame.")
    assert _baskasi(sofor, "He runs into the rain. A woman opens the door.")
    assert any(tur == "kisi" for tur, *_ in sahne_sorulari(sofor, "He runs into the rain. Wide shot, side view, the whole man in the frame."))


def test_ikizlerin_kadrajinda_ucuncu_yok_oyuncak_hasta_kendi_adiyla():
    from otonom_denetci import sahne_sorulari
    from otonom_edilgen import hasta_oyuncak, yalniz_ikisi_kadrajda

    nineler = "Two elderly sisters, both about seventy-five, short and plump with curly white hair, wearing matching pink cardigans, grey skirts and white sneakers. An amusement park at sunset."
    gise = "Second character: the ticket seller, a bored teenager of seventeen with green hair, wearing a red striped vest and black sneakers."
    film = f"{nineler} {gise} The car climbs. They hold hands. Wide shot, both sisters in the frame. ||| {nineler} {gise} The ticket seller yawns. They march back. Wide shot, all three of them in the frame."
    ilk, son = yalniz_ikisi_kadrajda(film).split(" ||| ")
    assert gise not in ilk and gise in son

    cerrah = "A surgeon of forty-six, a calm woman with tired eyes, wearing green scrubs and white clogs. A bright operating room."
    ayi = "Key object: the teddy bear, a worn brown teddy bear with one button eye."
    film = f"{cerrah} {ayi} On the table lies a teddy bear. ||| {cerrah} She pulls down her mask and holds up the patient."
    assert hasta_oyuncak(film).split(" ||| ")[1] == f"{cerrah} {ayi} She pulls down her mask and holds up the teddy bear."
    insan = film.replace("the teddy bear, a worn brown teddy bear with one button eye", "the scalpel, a thin steel scalpel with a long handle")
    assert hasta_oyuncak(insan) == insan

    fener = "An old lighthouse of white stone with a red top. A stormy rocky coast, huge waves."
    dul = "the keeper's widow, a woman of eighty with a bent back and a grey bun, wearing a black shawl, a long dark dress and laced boots."
    assert any(tur == "kisi" for tur, *_ in sahne_sorulari(fener, "She climbs the spiral stairs on her hands and knees. Wide shot, side view.", dul))
    assert not any(tur == "kisi" for tur, *_ in sahne_sorulari(fener, "The beam goes out. Wide shot, side view."))


def test_a_kid_filmin_tek_cocugudur():
    """Polis atı ve kaçan çocuk (2 Ocak): "a kid sits" yabancı sanılıyor, tarifi yazılan çocuk ikinci kez çiziliyordu."""
    at = "A police horse named Storm, a black stallion with a white star on his forehead and a silver bridle. A wet city square at night."
    cocuk = "Second character: the runaway boy, a boy of nine with a dirty face, wearing a grey hoodie, torn jeans and one sneaker."
    son = cizilir(f"{at} Hooves slip on the tracks. ||| {at} {cocuk} Between two bins a kid sits with his knees pulled up. Wide shot, both of them in the frame.").split(" ||| ")[1]
    assert "Between two bins the boy sits with his knees pulled up." in son
    iki = cizilir(f"{at} Hooves slip on the tracks. ||| {at} {cocuk} The boy waves to a kid at the window. ||| {at} He trots away.").split(" ||| ")[1]
    assert "a kid at the window" in iki
    # "He plays cards with the boy": yirmi altısındaki kemancı kendisiyle oynamaz
    kemanci = "A subway violinist of twenty-six, a pale man with round glasses, wearing a grey coat, black jeans and worn brown shoes. A tiled subway passage."
    assert "He plays cards with the boy." in cizilir(f"{kemanci} The passage is empty. ||| {kemanci} He plays cards with the boy.")


def test_ikiz_kahramanin_filminde_hayvan_yalniz_geldiginde_cizilir():
    """Arıcının ikizleri ve ayı (2 Ocak): yalnız pati izi olan sahnede ayı çiziliyor, kaçtığı sahnede çizilmiyordu; "A beekeeper's twins" tek kişi sayılıyor, kişi sorusu susuyordu."""
    from otonom_denetci import sahne_sorulari
    from otonom_kareler import cogul

    ikiz = "A beekeeper's twins of nine, a boy and a girl with freckles, both wearing white bee suits and green rubber boots. A mountain meadow."
    ayi = "Second character: the bear, a big brown bear with honey on its nose."
    son = cizilir(f"{ikiz} Huge paw prints lead into the trees. The girl points, and her brother swallows. Wide shot, both of them whole in the frame. ||| "
                  f"{ikiz} {ayi} The bear looks up. Wide shot, side view, all three of them whole in the frame. ||| "
                  f"{ikiz} It sneezes and trots off. The two fall into the grass laughing. Wide shot, side view, all three of them whole in the frame.").split(" ||| ")
    assert "the bear," not in son[0] and ayi in son[1] and ayi in son[2]
    assert [cogul(x) for x in ("A boatman's twin sons, two boys of eleven", "Twins of nine, a boy and a girl", "A keeper's two little sons of eight", "A baker's wife of thirty", "A king's twin brother of thirty")] == [2, 2, 2, 0, 0]
    assert any("exactly two people" in str(x[1]) for x in sahne_sorulari(ikiz, "The girl points, and her brother swallows. Wide shot, both of them whole in the frame."))


def _kisi_sorulu(bas, olay, **ek):
    from otonom_denetci import sahne_sorulari

    return any("exactly one person" in str(x[1]) for x in sahne_sorulari(bas, olay, **ek))


def test_el_presi_kagit_turna_ve_kuklanin_kolu_yabanci_degildir():
    """Düğme ustası, kâğıt turna katlayan hemşire ve kukla ustası (2 Ocak, 156. tur): bu sözler tek kişilik filmin kişi ve el sorularını bütün sahnelerde susturuyordu."""
    dugmeci = "A button maker of fifty-seven, a slender woman with a silver bob, wearing a mustard cardigan and a grey wool skirt. A tiny workshop, a hand press. A heavy hand press stands on the right."
    hemsire = "A nurse of thirty-eight, a tired woman with a loose brown bun, wearing light green scrubs. A dim hospital break room, a small table."
    kuklaci = "A puppet maker of sixty-three, a man with grey curls, wearing a green velvet jacket. A puppet theater backstage."
    assert _kisi_sorulu(dugmeci, "She holds a button against the light. Medium shot, side view.")
    assert _kisi_sorulu(hemsire, "She puts it on the windowsill beside eleven others. Medium shot, side view.")
    assert _kisi_sorulu(kuklaci, "He holds a tiny arm against the shoulder and squints. Medium shot, side view.")
    assert not _kisi_sorulu(dugmeci.replace("a hand press", "shelves").replace("A heavy hand press stands on the right.", ""), "A hand presses the button against the light. Medium shot, side view.")
    assert not _kisi_sorulu(hemsire, "She sits down beside two others. Medium shot, side view.")


def test_kukla_denizci_ve_kutudaki_balerin_gercek_insan_degildir():
    """Kukla ustası ve müzik kutusunu onaran saatçi (2 Ocak): "The little sailor lifts its hand" gerçek bir denizci, "The ballerina turns" gerçek bir balerin çizdiriyordu."""
    from otonom_edilgen import esyadaki_figur

    usta = "A puppet maker of sixty-three, a man with grey curls, wearing a green velvet jacket. A theater backstage."
    kukla = "Key object: the puppet, a small wooden sailor puppet with one missing arm."
    son = cizilir(f"{usta} {kukla} He files the arm of the puppet. ||| {usta} The little sailor lifts its new hand and touches his nose.").split(" ||| ")[1]
    assert "The puppet lifts its new hand" in son and kukla in son
    saatci = "A man in his early fifties, a trimmed beard, wearing a charcoal wool vest and black leather shoes. A cramped clock repair shop."
    kutu = "Key object: the music box, a small walnut music box with a tiny brass ballerina on the lid."
    son = cizilir(f"{saatci} {kutu} He bends over the music box. ||| {saatci} The ballerina turns, her shadow circling slowly on the wall. He leans back.").split(" ||| ")[1]
    assert "The tiny brass ballerina on the music box turns, its shadow circling slowly" in son and kutu in son
    assert _kisi_sorulu(saatci, "The tiny brass ballerina on the music box turns, its shadow circling slowly on the wall. He leans back. Medium wide shot, side view.", nesne=kutu[12:])
    # Filmde gerçek bir balerin varsa söz onundur
    gercek = f"{saatci} {kutu} He bends over the music box. ||| {saatci} Second character: the ballerina, a woman of twenty in a white tutu. The ballerina turns on her toes."
    assert esyadaki_figur(gercek) == gercek


def test_catlagi_altinla_dolan_vazo_ve_fincandaki_fidan_karededir():
    """Çömlekçi ve çatıdaki fidan (2 Ocak, 157. tur): vazo yalnız "the crack", fidan yalnız "the teacup" diye anılınca sahnede yoktu; dikilen "thin line" düğmenin kendisiydi."""
    comlekci = "A woman in her late thirties, chestnut hair in a low knot, wearing a moss green apron and brown boots. A quiet pottery studio."
    vazo = "Key object: the cracked vase, a small terracotta vase with a thin jagged crack running from the rim to the base."
    son = cizilir(f"{comlekci} {vazo} She cradles the cracked vase. ||| {comlekci} She dips a brush into liquid gold and draws it along the crack in one slow stroke.").split(" ||| ")[1]
    assert vazo in son and "along the crack in the vase in one slow stroke" in son
    genc = "A man in his late twenties, slim, black hair, wearing a grey hoodie and red sneakers. A rooftop garden."
    fidan = "Key object: the seedling, a fragile green seedling in a cracked white teacup."
    assert fidan in cizilir(f"{genc} {fidan} He hunches over the seedling. ||| {genc} He sets the teacup on the shelf.").split(" ||| ")[1]
    terzi = "A button maker of fifty-seven, a slender woman, wearing a mustard cardigan. A tiny workshop."
    dugme = "Key object: the button, a large mother-of-pearl button with a hairline crack."
    son = cizilir(f"{terzi} {dugme} She tilts the button toward the lamp. ||| {terzi} A drop of clear glue falls on the line. She counts. ||| {terzi} She sews it onto a small child's coat.").split(" ||| ")[2]
    assert "She sews the button onto a small child's coat." in son and dugme in son


def test_kapiya_toslayan_keci_arkada_seyretmez_emekli_kendisidir():
    sokak = "A man in his thirties, a crooked nose, short curly black hair, wearing a brown leather jacket, dark trousers and heavy black boots. A narrow stone alley. An iron gate stands on the right."
    yanlar = "Second character: the sister, a slim woman of about twenty-eight, wearing a dark red raincoat and white sneakers. Third character: the goat, a stubborn white goat with one broken horn."
    itis = "He shoves the iron gate with his shoulder while his sister pulls at the rusted bars."
    film = cizilir(f"{sokak} {yanlar} {itis} The goat lowers its head and rams the lower hinge. ||| {sokak} {yanlar} The gate crashes inward.").split(" ||| ")[0]
    assert "stands right behind" not in film and "rams the lower hinge" in film
    vatman = "A retired tram driver of seventy-five, a tall man with a silver mustache, wearing a navy uniform. A tram depot."
    assert "The driver polishes the bell" in cizilir(f"{vatman} The pensioner polishes the bell with his sleeve. ||| {vatman} He smiles.")


def test_kitaptan_cikan_parmak_adamin_degildir():
    """"A thin inky finger curls out from between the pages" (gece kütüphanesi, 2 Ocak): "His thin inky finger" oluyordu."""
    from otonom_netlik import cizilir

    bas = "A man in his thirties, tall, sandy hair, wearing a tweed jacket, grey trousers and brown brogues. A night library."
    son = cizilir(f"{bas} He opens the lock. ||| {bas} He slams the cover shut. A thin inky finger curls out from between the pages.")
    assert "A thin inky finger curls out" in son


@pytest.mark.parametrize("olay", [
    "The pages riffle as if someone were breathing on them.",
    "A child's cough echoes from beneath the bridge. He turns his head.",
])
def test_benzetmedeki_ve_yalniz_duyulan_kisi_yabanci_sayilmaz(olay):
    """Gece kütüphanesi ve Floransa'daki yaşlı kadın (160. tur, 2 Ocak): kişi ve el soruları düşüyordu."""
    assert _kisi_sorulu("A man in his thirties, tall, sandy hair, wearing a tweed jacket.", f"{olay} Medium wide shot, side view.")


def test_lambaya_dayali_fotograf_el_sorularini_dusurmez():
    from otonom_denetci import sahne_sorulari

    turler = {x[0] for x in sahne_sorulari("A man in his sixties, thick silver eyebrows, wearing a denim shirt and a canvas apron.",
                                           "He draws the bow. A photograph of a young violinist leans against the lamp. Medium shot, eye-level, static.")}
    assert "el" in turler and "kisi" not in turler


def test_kilit_kapinindir():
    """"She wrenches the bronze key in the ancient lock. ||| The doorway grinds open" (çöldeki tapınak, 2 Ocak): yerel çizimde anahtar iki kişinin arasında havada döndü."""
    from otonom_netlik import cizilir

    bas = "A young woman of twenty-six, red braid, wearing a sand jacket, olive trousers and brown boots. A half-buried temple in the desert, sandstone columns."
    esya = "Key object: the bronze key, a heavy bronze key shaped like a falcon."
    son = cizilir(f"{bas} {esya} She wrenches the bronze key in the ancient lock. ||| {bas} The doorway grinds open.")
    assert "in the ancient lock of the heavy closed door" in son
    assert "closed" not in cizilir(f"{bas} {esya} She turns the bronze key in the lock. ||| {bas} The lid of the chest creaks open by the door.")


def test_yavrunun_annesi_filmdeki_hayvandir():
    """"She slides the other end over the mother's horns" (çamura batan manda yavrusu, 2 Ocak): anne adıyla anılmayınca mandanın tarifi gelmiyordu."""
    bas = "A woman of fifty-five, sunburned, grey hair, wearing a checked shirt and rubber boots. A misty rice terrace at sunrise."
    manda, yavru = "the buffalo, a huge grey water buffalo with curved horns.", "the calf, a small newborn water buffalo calf with wobbly legs."
    son = cizilir(f"{bas} Second character: {manda} Third character: {yavru} The calf sinks to its belly. The buffalo bellows. ||| {bas} She slides the rope over the mother's horns. ||| "
                  f"{bas} Second character: {yavru} The calf stands. Its mother licks the mud from its ears.").split(" ||| ")
    assert "over the buffalo's horns" in son[1] and manda in son[1]
    assert "The buffalo licks the mud" in son[2] and manda in son[2]


def test_insan_annesi_hayvan_sanilmaz():
    bas = "A boy of ten, brown hair, wearing a blue shirt and black shoes. A farm."
    film = (f"{bas} Second character: the cow, a big brown cow with white spots. Third character: the calf, a small brown calf with a white nose. The calf hides behind the cow. ||| "
            f"{bas} The boy's mother calls from the door, and the mother waves.")
    from otonom_edilgen import yavrunun_annesi

    assert "The boy's mother calls" in yavrunun_annesi(film)


def test_olmayan_tavsan_cizilmez():
    """"No rabbit." (sihirbazın şapkası, 2 Ocak): adı geçen tavşan tarifiyle birlikte kareye giriyordu."""
    bas = "A man of thirty-five, dark hair, wearing a black tailcoat, striped trousers and black shoes. A circus tent."
    tavsan = "Second character: the rabbit, a fat white rabbit with one brown ear."
    son = cizilir(f"{bas} {tavsan} He pulls out a boot and a teapot. No rabbit. He peers inside. ||| {bas} {tavsan} The rabbit hops out from under the curtain.").split(" ||| ")
    assert "rabbit" not in son[0] and "He peers inside" in son[0] and tavsan in son[1]


def test_sayfadaki_cizimi_yapan_cocuk_karede_degildir():
    bas = "A woman of forty-six, auburn hair, wearing a green sweater and brown boots. An attic workshop."
    son = cizilir(f"{bas} On the back of the last page, a child has drawn a house. ||| {bas} She waits.")
    assert "there is a child's drawing of a house" in son and "has drawn" not in son


def test_kadraj_ikisini_isteyince_ikisi_de_yazilir():
    """"They shoot down the corridor … both of them whole in the frame" (huzurevindeki denizci, 2 Ocak): yaşlı kadının tarifi o sahnede yoktu."""
    bas = "A retired sailor of eighty-three, white beard, wearing a navy striped shirt, grey trousers and grey slippers. A nursing home corridor."
    kadin = "Second character: the old lady, a tiny woman of eighty with a lavender perm, wearing a pink dressing gown."
    son = cizilir(f"{bas} {kadin} The old lady climbs in. Wide shot, side view, both of them whole in the frame. ||| {bas} They shoot down the corridor. Wide shot, side view, both of them whole in the frame. ||| "
                  f"{bas} He waits alone. Wide shot, side view, the whole man in the frame.").split(" ||| ")
    assert "Second character: the old lady, a tiny woman of eighty with a lavender perm" in son[1] and "old lady" not in son[2]


def test_fotografin_icindeki_odada_degildir():
    """"In it, a boy with a shaved head stands in the same spot" (yargıç ve çocuk, 2 Ocak)."""
    bas = "A man of fifty-seven, silver sideburns, wearing a black robe and black shoes. A courtroom."
    assert "In the photograph, a boy with a shaved head stands" in cizilir(f"{bas} He takes out an old photograph. In it, a boy with a shaved head stands in the same spot. ||| {bas} He waits.")


def test_annenin_kizi_filmin_kahramanidir():
    """"The mother presses a knife into her daughter's palm" (dalgıç kadın ve annesi, 2 Ocak): kareye üçüncü bir kadın giriyordu."""
    from otonom_edilgen import buyugun_evladi

    bas = "A woman of forty-eight, square jaw, cropped grey hair, wearing a wet black diving suit and bare feet. A Korean fishing village shore."
    anne = "Second character: the mother, a tough old woman of eighty, wearing a floral headscarf, a padded vest, and wide trousers."
    film = f"{bas} {anne} The mother presses a knife into her daughter's palm. ||| {bas} She dives."
    assert "The mother presses a knife into the woman's palm." in buyugun_evladi(film)
    for ayni in (film.replace("her daughter's", "her son's"), film.replace("A woman of forty-eight", "A fisherman's daughter of ten"), film.replace("||| ", "||| Third character: the daughter, a girl of six, wearing a red coat. ")):
        assert buyugun_evladi(ayni) == ayni


def test_ucu_birden_kadrajdaysa_ucuncunun_tarifi_de_yazilir():
    """"the last drops fall into the merchant's brass cup ... all three of them whole in the frame" (Kudüs'teki sucu, 2 Ocak): tüccarın tarifi yoktu, susuz çocuğun karşısında kimse çizilmiyordu."""
    from otonom_edilgen import ikisi_kadrajda

    bas = "A water seller of sixty, short white beard, wearing a patched brown tunic. A stone alley."
    torun, tuccar = "the grandson, a thin boy of nine, wearing a cream linen shirt.", "the merchant, a broad man of fifty, wearing a striped silk robe."
    film = (f"{bas} Second character: {torun} The last drops fall into the merchant's brass cup. Medium wide shot, side view, all three of them whole in the frame. ||| "
            f"{bas} Second character: {tuccar} Third character: {torun} The merchant drinks. Medium wide shot, side view, all three of them whole in the frame. ||| {bas} Second character: {torun} The grandson sleeps. Wide shot, side view.")
    son = ikisi_kadrajda(film).split(" ||| ")
    assert f"Third character: {tuccar}" in son[0] and son[1:] == film.split(" ||| ")[1:]


def test_maskenin_altindaki_kendi_yuzudur():
    """"Underneath is only a tired man" (veba hekimi, 2 Ocak): kareye ikinci bir adam giriyor, kişi soruları susuyordu."""
    from otonom_edilgen import altindaki_yuz

    assert altindaki_yuz("He lifts off the mask. Underneath is only a tired man. The cat sniffs.") == "He lifts off the mask. Underneath is only his own tired face. The cat sniffs."
    assert altindaki_yuz("She lifts the veil. Under the veil is an old woman.") == "She lifts the veil. Under the veil is only her own old face."
    for ayni in ("He lifts the trapdoor. Underneath is a frightened boy.", "He lifts off the mask. ||| Underneath is a tired man."):
        assert altindaki_yuz(ayni) == ayni


def test_kadraj_ucunu_isteyince_onceki_sahnede_tanitilanlar_eklenir():
    """"Her hammer falls twice ... all three of them whole in the frame" (demirci kız, 2 Ocak): şövalye ile yamağının tarifi o sahnede yoktu."""
    from otonom_edilgen import ikisi_kadrajda

    bas = "A blacksmith's daughter of twenty-two, brown braid, wearing a leather apron. A smoky forge."
    sovalye, yamak = "the knight, an arrogant knight of thirty, wearing plate armour.", "the squire, a skinny squire of fourteen, wearing a yellow tunic."
    k = "Medium wide shot, side view, all three of them whole in the frame."
    film = f"{bas} Second character: {sovalye} Third character: {yamak} The knight snaps his fingers. {k} ||| {bas} Her hammer falls twice. {k} ||| {bas} Her hammer rests. Wide shot, side view, the whole woman in the frame."
    son = ikisi_kadrajda(film).split(" ||| ")
    assert f"Second character: {sovalye} Third character: {yamak} Her hammer falls twice." in son[1] and "character:" not in son[2]
    tek = f"{bas} Second character: {sovalye} The knight snaps his fingers. {k} ||| {bas} Her hammer falls twice. {k}"
    assert f"Second character: {sovalye} Her hammer falls twice." in ikisi_kadrajda(tek)


def test_gorunmez_es_cizilmez():
    """"holds out his arms to an invisible partner" (radyo tamircisi, 204. tur): eş çizilebiliyor, kişi sorusu da düşüyordu."""
    from otonom_netlik import cizilir

    bas = "A man in his seventies, wearing a mustard cardigan and grey trousers. A cluttered repair shop."
    metin = cizilir(f"{bas} He smiles. Medium shot. ||| {bas} He straightens his back and holds out his arms to an invisible partner. Medium shot. ||| {bas} She waltzes with an imaginary partner and bows to an invisible audience. Medium shot.")
    assert "holds out his arms in a waltz pose, dancing all alone." in metin and "waltzes all alone and bows all alone." in metin


def test_basinc_ibresi_dikis_ignesi_degildir():
    """"The pressure needle trembles" (buhar atölyesi, 210. tur)."""
    bas = "A young man of nineteen, slim, wearing a grey wool work shirt and a flat cap. A steam railway workshop, a black locomotive on the left."
    assert "The needle of the pressure gauge trembles" in cizilir(f"{bas} He smiles. Medium shot. ||| {bas} The pressure needle trembles, then climbs. Medium shot.")


@pytest.mark.parametrize("olay, olan", [
    ("A streetlight slides across her face and is gone.", "The light of a streetlight outside slides across her face."),
    ("The child marches through first with her claws raised.", "The child marches through first with her hands raised like claws."),
    ("He lifts the razor to his own cheek, and his hand trembles.", "He lifts the razor to his own cheek covered in white shaving foam, and his hand trembles."),
    ("He drops a body's length before the rope snaps tight.", "He drops a short way before the rope snaps tight."),
    ("The clown begins to laugh, then he does too.", "The clown begins to laugh, then he laughs too."),
    ("He shaves one clean line from ear to jaw.", "He shaves one clean line from ear to jaw through the white shaving foam on his face.")])
def test_kayan_isik_pence_ve_kopuk_cizilebilir_yazilir(olay, olan):
    """212. tur: sokak lambası otobüsün içine, çocuğa pençe, tıraşta köpüksüz yanak çiziliyordu."""
    bas = "A man in his seventies, thin, dark brown skin, short white hair, wearing a cream shirt, a charcoal waistcoat and black trousers. An old barbershop, a red leather chair in the middle."
    metin = cizilir(f"{bas} {olay} Medium shot. ||| {bas} He sits down. Medium shot.")
    assert olan in metin and cizilir(metin) == metin, metin


def test_eli_ele_ip_indiren_kisi_sorusunu_dusurmez():
    bas = "A woman in her thirties, tall, light brown skin, long dark hair, wearing a mustard yellow shirt, dark green trousers and brown hiking boots. A caravanserai courtyard, a round stone well on the right."
    assert "kisi" in {x[0] for x in d.sahne_sorulari(bas, "She leans over the rim of the well, lowering the lantern on a rope hand over hand. Medium wide shot, side view.")}
    # "He poles the narrow boat between the others" (yüzen pazar, 214. tur): ötekiler kayıktır
    assert "kisi" in {x[0] for x in d.sahne_sorulari(bas, "She poles the narrow boat between the others. Medium wide shot, side view.")}
    assert "kisi" not in {x[0] for x in d.sahne_sorulari(bas, "She stands between the others. Medium wide shot, side view.")}


@pytest.mark.parametrize("olay, olan", [
    ("A child's mitten waves from the last carriage.", "A child waves a mitten from the last carriage."),
    ("The old man's hand waves from behind the door.", "The old man waves one hand from behind the door."),
    ("He jumps. The rails begin to sing.", "He jumps. The rails tremble."),
    ("Below, the miller's clogs climb the ladder.", "Below, the miller climbs the ladder."),
    ("The miller's boots are wet.", "The miller's boots are wet."),
    ("The neck snaps, and the glass bursts on the table.", "The thin glass neck snaps, and the glass bursts on the table."),
])
def test_tek_basina_sallanan_eldiven_ve_sarki_soyleyen_ray(olay, olan):
    """Dağ istasyonu (215. tur): havada sahipsiz bir eldiven, şarkı söyleyen ray çizilemez."""
    bas = "A man in his twenties, skinny, brown skin, neat black mustache, wearing a railway uniform with brass buttons and a peaked cap. A tiny mountain station, a wooden bench on the left, snow piled along the track."
    metin = cizilir(f"{bas} {olay} Medium wide shot. ||| {bas} He sits down. Medium shot.")
    assert olan in metin and cizilir(metin) == metin, metin
