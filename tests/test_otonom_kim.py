"""Adıyla değil görünüşüyle anılan kişi kendi adını alır (video/otonom_kim.py)."""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "video"))

import otonom_kareler as k  # noqa: E402
from otonom_ayni import giysi_hafizasi  # noqa: E402
from otonom_denetci import sahne_sorulari  # noqa: E402
from otonom_kim import _yasi_kac, govdesi_kimin, kadraji_say, omzu_kimin, onarimi_biten, once_gelen, tam_adi, tarifiyle_anilan  # noqa: E402
from otonom_netlik import cizilir  # noqa: E402

DUL = "A sea captain's widow of sixty, silver braid, wearing a long black dress and black boots. A harbor tavern in Lisbon."
TAYFA = "Second character: the cabin boy, a soaked boy of twelve with a split lip and blond curls, wearing a torn sailor shirt."
KORSAN = "Third character: the pirate, a lean man in his forties with gold teeth and a black ponytail, wearing a red velvet coat."
DAGCI = "Second character: the climber, a frostbitten man in his thirties with ice in his brown beard, wearing a blue down suit."
SAGLIKCI = "Third character: the medic, a stocky man in his forties with a black mustache, wearing a red jacket."
PILOT = "A rescue helicopter pilot in her forties, short red hair, wearing an orange flight suit. A snow-covered ridge in a storm."


def _film(bas: str, yanlar: str, *olaylar: str) -> list[str]:
    """Her olay bir sahne; ilk sahnede yan kişilerin tarifi vardır, ötekilerde olay tek başına durur."""
    son = tarifiyle_anilan(" ||| ".join([f"{bas} {yanlar} They wait.", *(f"{bas} {yanlar} {x}" for x in olaylar)]))
    return [s.split(yanlar)[-1].strip() for s in son.split(" ||| ")[1:]]


@pytest.mark.parametrize("olay, beklenen", [
    ("The man with the gold teeth lands on his back.", "The pirate lands on his back."),
    ("The man in the red coat laughs.", "The pirate laughs."),
    ("The wet boy snatches the map.", "The wet boy snatches the map."),          # adı zaten "boy" ile biter
    ("The lady sweeps the boy behind her skirts.", "The widow sweeps the boy behind her skirts."),
    ("The blond kid grins.", "The cabin boy grins."),
    ("She points at the thin man and nods.", "She points at the pirate and nods."),
    ("The man in the photo smiles.", "The man in the photo smiles."),
    ("The man with the wooden leg laughs.", "The man with the wooden leg laughs."),          # kimsenin tarifinde yok
    ("The gingerbread man falls off the shelf.", "The gingerbread man falls off the shelf."),
    ("The grey-haired man nods.", "The grey-haired man nods."),
    ("The old man nods.", "The old man nods."),
])
def test_gorunusuyle_anilan_kendi_adini_alir(olay, beklenen):
    assert _film(DUL, f"{TAYFA} {KORSAN}", olay) == [beklenen]


@pytest.mark.parametrize("olay, beklenen", [
    ("The mustached man rubs his hand.", "The medic rubs his hand."),
    ("The injured man groans.", "The climber groans."),
    ("The bearded man's lips move.", "The climber's lips move."),
    ("The redhead pulls off her helmet.", "The pilot pulls off her helmet."),
    ("The man looks up.", "The man looks up."),          # iki adamdan hangisi olduğu belli değil
    ("The tired man looks up.", "The tired man looks up."),
])
def test_iki_adamdan_izi_uyan_bulunur(olay, beklenen):
    assert _film(PILOT, f"{DAGCI} {SAGLIKCI}", olay) == [beklenen]


def test_sahnede_olmayan_kisi_tarifiyle_gelir():
    bas = PILOT
    son = tarifiyle_anilan(f"{bas} {DAGCI} {SAGLIKCI} They wait. ||| {bas} The pilot jumps out. The mustached man rubs his hand.")
    ikinci = son.split(" ||| ")[1]
    assert "Second character: the medic, a stocky man" in ikinci and ikinci.endswith("The pilot jumps out. The medic rubs his hand.")


def test_filmde_adsiz_biri_varsa_iz_aranir():
    yanlar = TAYFA + " " + KORSAN
    assert _film(DUL, yanlar, "Two men carry a crate. The man stumbles.", "The man with the gold teeth stumbles.") == ["Two men carry a crate. The man stumbles.", "The pirate stumbles."]


def test_yirmisindeki_kadin_kucuk_kiz_yokken_kizdir():
    vet = "A zoo vet in his fifties, lanky, wearing a green polo shirt. The giraffe house of a zoo at night."
    stajyer = "Second character: the intern, a small woman in her twenties with purple hair and a nose ring, wearing a grey hoodie."
    kiz = "Third character: the daughter, a girl of six with braids, wearing a yellow dress."
    assert _film(vet, stajyer, "The girl with the nose ring laughs.", "The purple-haired woman pushes.") == ["The intern laughs.", "The intern pushes."]
    assert _film(vet, f"{stajyer} {kiz}", "The girl claps.", "The young woman claps.") == ["The daughter claps.", "The intern claps."]


def test_ikinci_gecis_metni_degistirmez():
    film = f"{PILOT} {DAGCI} {SAGLIKCI} They wait. ||| {PILOT} The injured man groans. The mustached man nods."
    bir = tarifiyle_anilan(film)
    assert bir != film and tarifiyle_anilan(bir) == bir


@pytest.mark.parametrize("tarif, yas", [
    ("A sea captain's widow of sixty, upright", 60), ("the pirate, a lean man in his forties with gold teeth", 45), ("a boy of twelve", 12), ("a man in his early 30s", 35), ("a 19-year-old sailor", 19),
    ("a young woman with a scarf", 25), ("an old fisherman", 70), ("the guard, a broad man", 40), ("a newborn baby", 1), ("a shy girl with braids", 10), ("a man of seventy-two", 75)])
def test_yasi_tariften_okunur(tarif, yas):
    assert abs(_yasi_kac(tarif) - yas) <= 5
    assert not re.search(r"\bwearing\b", tarif)


def _tarihi(bas: str, yanlar: list[str], *olaylar: str) -> list[str]:
    """Gerçek botta olduğu gibi yan kişinin tarifi yalnız adının geçtiği sahnededir; dönen metin olaydır."""
    def tarifi(x: str) -> str:
        return "".join(f"{'Third' if i else 'Second'} character: {y} " for i, y in enumerate(y for y in yanlar if y.split(",")[0][4:] in x))
    son = tarifiyle_anilan(" ||| ".join(f"{bas} {tarifi(x)}{x}" for x in olaylar))
    return [x[len(bas) + 1:] for x in son.split(" ||| ")]


KATIP = "the scribe, a stern man in his fifties with a shaved head, wearing a white linen robe."
USTA = "the builder, a broad man in his forties with a red beard, wearing a grey vest."
TUCCAR = "the trader, a sunburned man in his thirties with a long brown beard, wearing a green coat."
TORUN = "the grandson, a boy of nine with a short black ponytail, wearing a beige shirt."
BEKCI = "the bridge keeper, an old woman with a face like bark, wearing a black shawl and a wide brown hat."
KOMSU = "the neighbor girl, a girl of six with a runny nose, wearing a short yellow tunic."
KATIP_CIRAGI = "An Egyptian scribe's pupil of twelve, chubby, brown skin, wearing a white linen kilt. A temple courtyard."
USTANIN_OGLU = "An Irish lighthouse builder's son of ten, freckled, red curls, wearing a brown wool sweater. A rocky island."
YASLI = "A Cherokee elder in his seventies, long grey hair, wearing a deerskin shirt. A forest clearing."
INKALI = "An Inca runner's sister of eleven, two long black braids, wearing a red woven dress. A rope bridge."


def test_ciragin_ustasi_ve_ogulun_babasi():
    son = _tarihi(KATIP_CIRAGI, [KATIP], "The scribe raises one eyebrow.", "The teacher dips his finger in the ink.")
    assert son[1] == f"Second character: {KATIP} The scribe dips his finger in the ink."
    son = _tarihi(USTANIN_OGLU, [USTA], "The builder lowers a block.", "The father grabs him by the sweater.")
    assert son[1] == f"Second character: {USTA} The builder grabs him by the sweater."
    son = _tarihi(KATIP_CIRAGI, [KATIP], "The scribe raises one eyebrow.", "Another teacher walks past. The teacher nods.")
    assert son[1] == "Another teacher walks past. The teacher nods."


def test_ilk_gorunen_yabanci_sonra_adi_konan_kisidir():
    son = _tarihi(YASLI, [TORUN, TUCCAR], "The elder plays the flute. The grandson listens.", "A stranger limps out of the woods. The grandson hides. The trader sinks to his knees.",
                  "The grandson holds a bowl to the stranger's lips. The traveler closes his eyes.", "The elder, the grandson and the trader sit around the fire. The bearded guest tries to play.")
    assert "The trader limps out of the woods." in son[1]
    assert son[2].endswith("The grandson holds a bowl to the trader's lips. The trader closes his eyes.") and f"Third character: {TUCCAR}" in son[2]
    assert son[3].endswith("The trader tries to play.")


def test_tarifi_yazilip_adi_gecmeyen_sahne_ilk_gorunusu_bozmaz():
    """Bot üç kişiyi ilk sahneye de yazıyor; tüccarın adı orada geçmiyorsa daha görünmemiştir."""
    ilk = f"{YASLI} Second character: {TORUN} Third character: {TUCCAR} The elder plays the flute. The grandson listens."
    son = tarifiyle_anilan(f"{ilk} ||| {YASLI} Second character: {TORUN} Third character: {TUCCAR} A stranger limps out of the woods. The trader sinks to his knees.")
    assert "The trader limps out of the woods." in son


def test_iki_sozlu_adin_yarisi():
    son = _tarihi(INKALI, [BEKCI], "The bridge keeper waves.", "The old keeper throws herself on the rope.")
    assert son[1] == f"Second character: {BEKCI} The bridge keeper throws herself on the rope."
    son = _tarihi("A Sumerian potter's wife in her sixties, bony, wearing a brown wool skirt. A mud-brick yard.", [KOMSU], "The neighbor girl laughs.", "The little neighbor leans on the jars.")
    assert son[1].endswith("The neighbor girl leans on the jars.")
    son = _tarihi(INKALI, [BEKCI], "The bridge keeper waves.", "Another keeper blows a horn. The old keeper runs.")
    assert son[1] == "Another keeper blows a horn. The old keeper runs."


def _turler(bas: str, olay: str, ikinci: str, ucuncu: str = "") -> set[str]:
    return {t for t, *_ in sahne_sorulari(bas, f"{olay} Medium wide shot, eye-level, static shot.", ikinci, ucuncu=ucuncu)}


def test_kisi_sorulari_dusmez():
    """Beyaz boyalı yüz, hayvan heykeli, başkasının adını taşıyan kasket, uzanan el ve kız kardeş kahraman: kimse eksik sanılmıyordu, kişi sayısı hiç sorulmuyordu (1 Ocak)."""
    yelpaze = "An old umbrella maker in his eighties, bald, wearing a brown kimono. A narrow street in Kyoto."
    geysa = "the geisha, a young woman with a white painted face and black hair with a red comb, wearing a pale blue kimono."
    assert "kisi" in _turler(yelpaze, "The geisha bows.", geysa)
    heykelli = f"{KATIP_CIRAGI} A stone bench stands on the left, a statue of a {{}} on the right."
    assert "kisi" in _turler(heykelli.format("cat"), "The scribe bends down.", KATIP)
    assert "kisi" not in _turler(heykelli.format("king"), "The scribe bends down.", KATIP)
    dul = "A French baker's widow in her sixties, round, wearing a blue dress. A bakery in Paris."
    hirsiz = "the pickpocket, a girl of thirteen with a dirty face, wearing a boy's cap, a torn grey coat and brown shoes."
    asker = "the soldier, a young man with a powdered wig, wearing a blue uniform and black boots."
    assert "kisi" in _turler(dul, "The widow, the pickpocket and the soldier share the bread. The pickpocket in the boy's cap is white with flour.", asker, hirsiz)
    assert "kisi" in _turler(dul, "A hand reaches through the broken window. The pickpocket stares at the widow.", hirsiz)
    assert "kisi" in _turler(INKALI, "The girl runs out onto the bridge. The bridge keeper waves.", BEKCI)


NEYZEN = "the flute player, a young man with a shaved head, wearing a brown wool robe and a tall felt hat."
YATAN_ASKER = "the patient, a feverish old soldier of seventy with a grey beard, wearing a white nightshirt."
YELKENCI_KADIN = "the sailmaker, a heavy woman in her fifties with red hands, wearing a black dress and a white cap."
MICO_OGLAN = "the cabin boy, a small boy of nine with short curly hair, wearing a torn red shirt."
YELKENCI_CIRAGI = "A Dutch sailmaker's apprentice of thirteen, freckles, wearing a blue smock. A sail loft in Amsterdam."


def test_isi_akrabaligi_ve_gelisi_ile_anilan():
    """95 ve 96. turlar (1 Ocak): tarifinde işi yazan hasta, habercinin anası, bileyicinin torunu, mezar ressamının yeğeni, sonradan gelen çocuk ve ustanın hanımı başka sözle anılınca karede yoktu."""
    cirak = "A Seljuk physician's assistant, a girl of thirteen, slim, long brown braid, wearing a yellow dress. A stone hospital courtyard."
    son = _tarihi(cirak, [YATAN_ASKER, NEYZEN], "The patient sleeps.", "The flute player bows. The soldier's fingers tap on the blanket.", "The veteran blows into the flute. The bald youth hides a smile.")
    assert son[1].endswith("The patient's fingers tap on the blanket.") and son[2].endswith("The patient blows into the flute. The flute player hides a smile.")
    son = _tarihi("An Inca messenger's mother, an old woman of seventy, wearing a red shawl. A stone terrace.", ["the messenger, a lean young man of twenty, wearing a white tunic."],
                  "The messenger laughs.", "Her son counts the knots.")
    assert son[1].endswith("The messenger counts the knots.")
    son = _tarihi("A Japanese sword polisher's granddaughter of ten, round cheeks, wearing an indigo kimono. A workshop in Kyoto.", ["the grandfather, a stooped man in his eighties, wearing a brown kimono."],
                  "The grandfather smiles.", "The old polisher does not look up.")
    assert son[1].endswith("The grandfather does not look up.")
    son = _tarihi("A boy of ten, an Egyptian tomb painter's nephew, thin, wearing a white kilt. Inside a rock tomb.", ["the painter, a man in his fifties with trembling hands, wearing a white kilt."],
                  "The painter smiles.", "The uncle lowers his head.", "The boy puts his hand around his uncle's trembling hand.")
    assert son[1].endswith("The painter lowers his head.") and son[2] == ("Second character: the painter, a man in his fifties with trembling hands, wearing a white kilt. "
                                                                          "The boy puts his hand around the painter's trembling hand.")
    son = _tarihi(YELKENCI_CIRAGI, [YELKENCI_KADIN, MICO_OGLAN], "The sailmaker sighs.", "The little stowaway hugs his knees.", "The mistress hands the newcomer a bowl of soup.", "The cabin boy eats.")
    assert son[1].endswith("The cabin boy hugs his knees.") and son[2].endswith("The sailmaker hands the cabin boy a bowl of soup.")


def test_izi_belli_kahraman_ve_kucuk_el():
    """"The fat man raps him": aşçı kahramanın kendisidir; "A small hand reaches through the window": filmin tek çocuğunundur; "the youth" tarifinde öyle yazandır."""
    asci = "An Ottoman galley cook in his sixties, big belly, a missing ear, wearing a stained white shirt. The deck of a galley."
    kaptan = "the captain, a stern man in his forties with a black beard, wearing a green kaftan."
    son = _tarihi(asci, [kaptan], "The captain nods.", "The one-eared man grabs his belt.", "The bearded man laughs.")
    assert son[1] == "The cook grabs his belt." and son[2].endswith("The captain laughs.")
    hirsiz = "the thief, a barefoot boy of eight with a shaved head, wearing a ragged brown tunic."
    son = _tarihi("A Chinese paper maker's widow in her seventies, bent back, wearing a grey jacket. A paper workshop.", [hirsiz], "The thief runs.", "A small hand reaches through the window.")
    assert son[1] == "A small hand reaches through the window."          # hırsızın tarifi o sahnede yoksa el başkasının olabilir
    torun, gelin = "the grandson, a tall youth of nineteen, wearing a white shirt.", "the bride, a young woman with a long brown braid, wearing a white dress."
    son = _tarihi("A Georgian winemaker in her seventies, tiny, wearing a dark blue dress. A wine cellar.", [torun, gelin], "The grandson grins.", "The youth dives and catches the jug.")
    assert son[1].endswith("The grandson dives and catches the jug.")


def test_uc_kisilik_sahnede_belirli_soz_yabanci_degildir():
    bakici = "the emperor's envoy, a thin man in his forties with a shaved chin, wearing a purple cloak and red shoes."
    kizi = "the daughter, a woman in her twenties with a dark braid, wearing a green wool dress and sandals."
    usta = "A Byzantine mosaic master, an old man of seventy-five, bald, wearing a brown tunic and leather sandals. Inside a half-finished church."
    assert "kisi" in _turler(usta, "The master, the daughter and the emperor's envoy stand below the wall. The man from the palace bows.", kizi, bakici)
    assert "kisi" in _turler(YELKENCI_CIRAGI, "The sailmaker laughs. The two lads wave their caps.", YELKENCI_KADIN, MICO_OGLAN)
    assert "kisi" not in _turler(usta, "The master waves. The man at the gate bows. Another man laughs.", kizi, bakici)
    yegen = "A boy of ten, an Egyptian tomb painter's nephew, thin, wearing a white kilt and sandals. Inside a rock tomb."
    assert "kisi" in _turler(yegen, "The painter dips the brush. His nephew wipes the line away.", "the painter, a man in his fifties with deep wrinkles, wearing a white kilt and sandals.")


KATIBIN_KIZI = "A girl of nine, a Hittite scribe's daughter, curly brown hair, wearing a cream wool dress and brown leather sandals. An archive room in Hattusa."
HATTUSA_KATIBI = "the scribe, a stooped man in his fifties with tired eyes, wearing a long grey robe and brown sandals."
GENERAL = "the general, a broad man in his forties with a broken nose, wearing a bronze helmet and a leather breastplate."
UCLU_KADRAJ = "Medium wide shot, eye-level, all three whole in the frame."
IKILI_KADRAJ = "Medium wide shot, eye-level, both of them whole in the frame."


def _hattusa() -> str:
    return " ||| ".join((f"{KATIBIN_KIZI} Second character: {HATTUSA_KATIBI} The scribe presses the last sign into the clay. {IKILI_KADRAJ}",
                         f"{KATIBIN_KIZI} Second character: {GENERAL} The general marches in. The girl puts a finger to her lips. The soldier stops. {UCLU_KADRAJ}",
                         f"{KATIBIN_KIZI} Second character: {HATTUSA_KATIBI} Third character: {GENERAL} He kneels and reads the signs. The girl shakes her head. The scribe snores. {UCLU_KADRAJ}"))


def test_sahne_basindaki_zamir_bir_onceki_sahnede_olandir():
    """Hattuşa'daki kâtibin kızı (97. tur, 1 Ocak): uyuyan kâtip değil, içeri giren general diz çöker."""
    ucuncu = once_gelen(_hattusa()).split(" ||| ")[2]
    assert "The general kneels and reads the signs." in ucuncu and once_gelen(once_gelen(_hattusa())) == once_gelen(_hattusa())
    ikisi = _hattusa().replace("The girl puts a finger", "The scribe wakes. The girl puts a finger")          # bir önceki sahnede ikisi de var: belli değil
    assert "He kneels and reads the signs." in once_gelen(ikisi)


def test_kadraj_cumlesi_karedekilerden_cok_kisi_saymaz():
    yeni = kadraji_say(_hattusa()).split(" ||| ")
    assert IKILI_KADRAJ in yeni[1] and "all three" not in yeni[1] and UCLU_KADRAJ in yeni[2]
    yabancili = _hattusa().replace("The soldier stops.", "A tall guard follows him.")          # adsız üçüncü kişi karededir
    assert UCLU_KADRAJ in kadraji_say(yabancili).split(" ||| ")[1]


def test_onarilan_esya_sonraki_sahnede_hasarli_cizilmez():
    """Balat'taki terzi (1 Ocak): düğmesi dikilen takım son sahnede yine "with one missing button" diye çiziliyordu."""
    from otonom_kareler import onarilmis

    bas, esya = "A tailor of seventy, thin, wearing a grey vest and brown slippers. A narrow apartment.", "Key object: the suit, a small black boy's suit with one missing button."
    film = f"{bas} {esya} The tailor lays the suit on the table. ||| {bas} {esya} He sews the button on and lifts the suit. ||| {bas} {esya} He hangs the little suit on the handle. He smiles."
    son = onarimi_biten(film).split(" ||| ")
    assert son[:2] == film.split(" ||| ")[:2] and "He hangs the little suit on the handle. The suit is whole again. He smiles." in son[2]
    assert "missing" not in onarilmis(esya.removeprefix("Key object: "), son[2].split(esya)[1]) and onarimi_biten(" ||| ".join(son)) == " ||| ".join(son)
    assert onarimi_biten(film.replace("He smiles.", "The button falls off.")) == film.replace("He smiles.", "The button falls off.")


def test_kahramanin_tam_adi():
    assert tam_adi("An Ottoman kite maker of eighty, tiny, wearing a brown robe.") == "kite maker"
    assert tam_adi("An old maker of toys, wearing a red vest.") == "maker" and tam_adi("A lighthouse keeper in his fifties.") == "lighthouse keeper" and tam_adi("A baker of fifty.") == "baker"


def _ic(film: str) -> list[str]:
    return [re.sub(r"(?:Second|Third) character: [^.]*\. ?|Key object: [^.]*\. ?", "", s) for s in cizilir(film).split(" ||| ")]


def test_hayvan_lakabi_cinsi_ve_sesi():
    """Metro sürücüsü ve tekir, mağara dalgıcı ve fok, sazlıktaki pabuçgaga (97 ve 98. tur, 1 Ocak)."""
    bas = "A metro driver in her forties, short black curls, wearing a navy blue jacket, grey trousers and black shoes. An abandoned station."
    usta, kedi = "the electrician, a stocky man in his fifties with a red beard, wearing an orange vest, grey overalls and brown boots.", "the cat, a thin tabby cat with one torn ear."
    film = " ||| ".join((f"{bas} Second character: {usta} Third character: {kedi} The electrician wades through the water. A cat meows somewhere in the dark. He lifts his hand.",
                         f"{bas} Second character: {kedi} The cat crouches on a cable. The driver looks up.",
                         f"{bas} Second character: {usta} The tabby jumps onto her back. He catches her by the ankles.",
                         f"{bas} Second character: {usta} Third character: {kedi} He shares a sandwich with the torn-eared passenger. The driver pours tea."))
    son = cizilir(film).split(" ||| ")
    assert "meows" not in son[0] and kedi not in son[0]
    assert "The cat jumps onto her back." in son[2] and kedi in son[2] and "a sandwich with the cat" in son[3]
    fotografci = "A photographer in his thirties, tall, wearing a khaki vest, beige trousers and brown boots. A papyrus swamp at sunrise."
    kus = "the shoebill, a tall grey shoebill with a huge beak."
    son = cizilir(f"{fotografci} Second character: {kus} The shoebill stares back. The photographer waits. ||| {fotografci} The bird bows its head. The photographer bends down.")
    assert kus in son.split(" ||| ")[1] and "The shoebill bows its head." in son


def test_boga_basli_kap_ve_yenen_ekmek():
    """Girit'teki çömlekçi (1 Ocak): "the falling bull" avluya gerçek boğa çizdiriyordu; Pompeii'de gladyatör tezgâhı yiyordu."""
    kiz = "A girl of ten, a Minoan potter's granddaughter, long dark curls, wearing a yellow dress and brown sandals. A palace courtyard on Crete."
    esya = "Key object: the rhyton, a black stone bull's head vessel with gilded horns."
    son = _ic(f"{kiz} {esya} The girl throws herself under the falling bull. ||| {kiz} The child holds the bull's head above her own with shaking arms. ||| {kiz} {esya} The girl kisses the rhyton.")
    assert "under the rhyton." in son[0] and "holds the rhyton above her own head with shaking arms." in son[1]
    kiz = "A girl of seven, a Roman baker's daughter, brown hair, wearing a white tunic and brown sandals. A bakery in Pompeii."
    dev, ekmek = "Second character: the gladiator, a giant man of thirty with a broken ear, wearing a red loincloth and brown sandals.", "Key object: the loaf, a round loaf scored into eight pieces."
    son = _ic(f"{kiz} {ekmek} The girl holds the loaf over her head. ||| {kiz} {dev} The gladiator fills the whole counter. The girl breaks off the biggest piece. ||| {kiz} {dev} He eats it slowly with his eyes closed. The girl smiles.")
    assert "the biggest piece of the loaf" in son[1] and "counter" not in son[2] and "He eats the piece of the loaf slowly" in son[2]


def test_keman_parcasi_boyanan_tabak_ve_takimin_ceketi():
    usta = "A violin maker in her sixties, silver bob, wearing a brown apron, a white shirt and black clogs. A workshop in Cremona."
    keman = "Key object: the violin, an unfinished pale violin without strings."
    son = cizilir(f"{usta} {keman} The violin maker strokes the violin. ||| {usta} She lifts the top to her ear. She listens. ||| {usta} She draws the brush along the curve. A drop runs down.").split(" ||| ")
    assert "the top of the violin" in son[1] and keman in son[1] and "along the curve of the violin" in son[2] and keman in son[2]
    usta, tabak = "A ceramic artist in her twenties, black hair, wearing a mustard apron and grey trousers. A bright studio.", "Key object: the plate, a large white plate with a half-painted blue tulip."
    son = cizilir(f"{usta} {tabak} She turns the plate. ||| {usta} She holds her breath and draws the edge of a petal. ||| {usta} She draws a line in the sand.").split(" ||| ")
    assert "the edge of a petal on the plate" in son[1] and tabak in son[1] and "on the plate" not in son[2]


def test_ulusuyla_ve_tacla_anilan():
    cocuk = "A Mongol camp boy of eight, chubby, wearing a blue felt coat and leather boots. A winter steppe."
    nine = "Second character: the grandmother, a sturdy old woman with two grey braids, wearing a dark red coat and boots."
    elci = "Third character: the envoy, a pale Venetian man of thirty with a blond mustache, wearing a torn velvet cloak and thin shoes."
    assert _film(cocuk, f"{nine} {elci}", "She feeds the Venetian with a spoon.", "The Venetian merchant waves.") == ["She feeds the envoy with a spoon.", "The Venetian merchant waves."]
    kral = "Third character: the king, a broad man in his forties with an oiled black beard, wearing a purple robe and a gold diadem."
    assert _film(cocuk, f"{nine} {kral}", "The crowned man steps aside.") == ["The king steps aside."]


def test_sakalli_kahramanin_yanindaki_kiz_zamirle_de_karededir():
    """Sardes'teki para ustası (1 Ocak): "She strikes once" sahnesinde vuran köle kız karede yoktu; ustanın tarifinde cinsiyet sözü yoktu."""
    usta = "A Lydian coin maker of seventy-two, thin, trembling hands, a long grey beard, wearing a rust-red tunic and sandals. A mint in Sardis."
    kiz = "the slave girl, a girl of twelve with cropped hair, wearing a rough brown shift and sandals."
    kral = "the king, a broad man in his forties with an oiled black beard, wearing a purple robe and sandals."
    film = f"{usta} Second character: {kiz} The slave girl holds the die. ||| {usta} Second character: {kral} She strikes once with all her strength. The king bends down."
    assert "character: the slave girl, a girl of twelve" in cizilir(film).split(" ||| ")[1]


def _lakapli(*sahneler: str) -> list[str]:
    from otonom_kim import lakabiyla

    return lakabiyla(" ||| ".join(sahneler)).split(" ||| ")


def test_hayvan_ve_robot_lakabiyla_da_karededir():
    """Kirpi, köstebek ve baykuş; istasyondaki robot (1 Ocak): "The feathered lady dives", "The blind fellow crawls", "The bot tilts its head" sahnelerinde o karakter karede yoktu."""
    bas = "A cartoon hedgehog with a round belly and brown spines, wearing a green scarf and red boots. A mushroom village."
    mole, owl = "the mole, a small grey mole with thick round glasses, wearing a blue vest.", "the owl, a plump brown owl with huge orange eyes and a purple hat."
    son = _lakapli(f"{bas} Second character: {mole} Third character: {owl} The mole waves at the owl.", f"{bas} Second character: {owl} The blind fellow crawls. The spiny friend hangs by his scarf. The owl looks.",
                   f"{bas} Second character: {mole} The feathered lady dives. The mole claps.")
    assert "The mole crawls. The hedgehog hangs" in son[1] and f"Third character: {mole}" in son[1] and "The owl dives." in son[2] and f"Third character: {owl}" in son[2]
    kadin, robot = "An astronaut in her forties, short brown hair, wearing a white spacesuit. A space station.", "Second character: the robot, a round white robot with a single blue eye and two thin arms."
    son = _lakapli(f"{kadin} {robot} The robot shines its light.", f"{kadin} She holds it up to the blue eye. The bot tilts its head.", f"{kadin} She opens the machine room.")
    assert robot in son[1] and "The robot tilts its head." in son[1] and "machine room" in son[2] and robot not in son[2]


def test_iki_hayvanli_filmde_genel_ad_ve_boy():
    """Kuzuyu kurtaran çoban (1 Ocak): "The dog lifts its ears" çoban köpeği, "The guardian licks" yine o, "The tiny animal" kuzudur."""
    bas = "A shepherd of nineteen, thin black mustache, wearing a felt cloak, black trousers and brown sandals. A rocky pasture."
    kuzu, kopek = "Second character: the lamb, a newborn white lamb with a black nose.", "Third character: the sheepdog, a big cream sheepdog with a spiked collar."
    son = _lakapli(f"{bas} The dog lifts its ears.", f"{bas} {kuzu} {kopek} The tiny animal does not move. The sheepdog waits.", f"{bas} {kuzu} The guardian licks the lamb.")
    assert "character: the sheepdog" in son[0] and "The sheepdog lifts" in son[0] and "The lamb does not move." in son[1] and "The sheepdog licks" in son[2]
    son = _lakapli(f"{bas} {kuzu} {kopek} The dog barks.", f"{bas} {kuzu} Another dog barks. The dog runs.")          # filmde başka köpek var
    assert "The dog barks." in son[0] and "The dog runs." in son[1]


@pytest.mark.parametrize("metin, beklenen", [
    ("A young Anatolian shepherd of nineteen, thin black mustache, wearing a felt cloak. The Anatolian shepherd plays.", None),
    ("An Australian shepherd in his fifties with a grey beard. A dry farm.", None),
    ("A snowy village near Akita, Japan.", None),
    ("A pasture outside Kangal in Sivas.", None),
    ("A German shepherd with a red collar. The shepherd barks.", "A German shepherd dog with a red collar. The shepherd dog barks."),
    ("An akita with a curled tail.", "An akita dog with a curled tail."),
])
def test_coban_kopek_sanilmaz(metin, beklenen):
    """Yayladaki Anadolulu genç çoban (1 Ocak) çoban köpeği cinsi sanılıp "The dog dog plays the flute" diye köpek çiziliyordu."""
    from otonom_kareler import canli_hayvan, turunu_yaz

    assert turunu_yaz(metin) == (beklenen or metin)
    assert canli_hayvan(turunu_yaz(metin).split(". ")[0]) == ("collar" in metin or "tail" in metin)


def test_metrodaki_kemanci_anne_ve_kizi():
    """Metroda keman çalan (1 Ocak): tarifinde cinsi yazmayan kahraman "he" diye anılır, "The woman" yolcudur; "The mother" iki yaşındakinin annesi, "The busker" kemancıdır."""
    bas = "A subway violinist of fifty-eight, unshaven, grey ponytail, wearing a long black coat and worn brown shoes. An underground station."
    yolcu, kiz = "the commuter, a tired woman in her thirties with short blond hair, wearing a beige trench coat and white sneakers.", "the toddler, a two-year-old girl with curly hair, wearing a yellow raincoat and green boots."
    assert _tarihi(bas, [yolcu, kiz], "The commuter and the toddler stop.", "The toddler sits down. The woman turns around in panic.", "The toddler copies him. The mother lowers her phone.")[1:] == [
        f"Second character: {kiz} Third character: {yolcu} The toddler sits down. The commuter turns around in panic.", f"Second character: {kiz} Third character: {yolcu} The toddler copies him. The commuter lowers her phone."]
    son = _ic(f"{bas} Second character: {kiz} The violinist plays. The toddler claps. ||| {bas} Second character: {kiz} The busker crouches and plucks one string for her. The toddler laughs.")
    assert "The violinist crouches" in son[1] or "The busker crouches" in son[1]


def test_yasli_hasta_ve_tek_gozlu():
    """Gece nöbetindeki hemşire ve mızıka çalan doksanındaki hasta, Viking gemi ustası (1 Ocak)."""
    bas = "An ICU nurse of thirty-five, hair in a loose bun, wearing light green scrubs and white clogs. A hospital room at night."
    hasta = "Second character: the patient, a frail woman of ninety with thin white hair, wearing a pale blue hospital gown."
    assert _film(bas, hasta, "The grandmother plays very quietly.", "The grandmother clock ticks.") == ["The patient plays very quietly.", "The grandmother clock ticks."]
    bas = "A boy of nine, a Viking shipbuilder's grandson, wild red hair, wearing a grey wool tunic and brown leather shoes. A fjord beach."
    usta = "Second character: the shipbuilder, an old man with a braided white beard and one blind eye, wearing a leather apron and boots."
    jarl = "Third character: the jarl, a tall man in his thirties with a wolf pelt on his shoulders, wearing chain mail and high boots."
    assert _film(bas, f"{usta} {jarl}", "The one-eyed man lifts his grandson.") == ["The shipbuilder lifts his grandson."]


def test_saglam_cumlesi_ikinci_kez_yazilmaz():
    from otonom_kim import onarimi_biten

    bas, ucurtma = "A kite maker of seventy, white beard, wearing a grey vest and brown shoes. A workshop.", "Key object: the kite, a red paper kite with a torn corner."
    bir = onarimi_biten(f"{bas} {ucurtma} He patches the hole in the kite. ||| {bas} {ucurtma} He ties a tail to the kite. The tail waves.")
    assert bir.count("The kite is whole again.") == 1 and onarimi_biten(bir) == bir


def test_hasta_soluk_olan_ve_sakalli_usta():
    """Kayseri darüşşifası ve Hattuşa arabacısı (1 Ocak): "The patient's finger twitches", "The pale one whispers", "The bearded craftsman clenches his jaw" sahnelerinde o kişi karede yoktu."""
    bas = "An old Seljuk physician of seventy-six, a white goatee, wearing a dark green robe, a white turban and brown shoes. A stone hospital in Kayseri."
    kiz, asker = "the singer, a shy girl of fourteen with a headscarf, wearing a plain blue dress.", "the soldier, a pale man in his twenties with empty eyes, wearing a grey nightshirt."
    son = _tarihi(bas, [kiz, asker], "The physician feels the soldier's pulse.", "The singer tries again. The patient's finger twitches.", "The singer runs to the door. The pale one whispers a word. The pale one of the jars glows.")
    assert f"Third character: {asker}" in son[1] and "The soldier's finger twitches." in son[1] and "The soldier whispers a word. The pale one of the jars glows." in son[2]
    bas = "A boy of eleven, a Hittite chariot maker's nephew, thin, ears that stick out, wearing a short brown tunic and brown sandals. A walled courtyard."
    amca, asker = "the uncle, a huge man in his fifties with a curly black beard, wearing a leather apron and a wool kilt.", "the charioteer, a young man with a shaved chin and a long braid, wearing bronze armor and high boots."
    son = _tarihi(bas, [amca, asker], "The uncle bends the rim. The charioteer waits.", "The charioteer spins the wheel. The bearded craftsman clenches his jaw.")
    assert "The uncle clenches his jaw." in son[1] and f"Third character: {amca}" in son[1]


def test_cadirin_altindan_uzanan_el_hirsizindir():
    bas = "A Silk Road cook of fifty-five, round, gold earring, wearing a striped robe, a white apron and brown slippers. A caravan camp."
    hirsiz = "the thief, a skinny boy of nine with dusty black hair, wearing a torn brown shirt and short trousers."
    son = _tarihi(bas, [hirsiz], "The cook tastes the soup. A small hand reaches under the tent. Medium wide shot, eye-level, both of them whole in the frame.", "The thief kicks him in the belly.")
    assert son[0].startswith(f"Second character: {hirsiz} The cook tastes the soup. The thief's small hand reaches under the tent.")
    son = _tarihi(bas, [hirsiz], "The cook tastes the soup. A small hand reaches under the tent. Medium shot, eye-level.", "The thief kicks him in the belly.")
    assert "the thief" not in son[0]          # çekimde yalnız el görünecek


@pytest.mark.parametrize("olay", ["The mother glues a feather to the shield. Her daughter blows on it. The wind steals three feathers. The girl chases them along the edge of the roof.",
                                  "The girl looks through the sights. The mother holds the other end."])
def test_iki_kisilik_cekimde_gelmemis_kisi_cizilmez(olay):
    """Tüy işleyen kız ve su kemeri (1 Ocak): "three feathers", "them", "the other end" kişi sanılıp daha gelmemiş soylu ilk sahnede de çiziliyordu."""
    bas = "A girl of ten, a feather worker's daughter, short black bangs, wearing a white cotton dress and brown sandals. A rooftop workshop."
    anne, soylu = "Second character: the mother, a woman in her thirties with long black hair, wearing a yellow blouse, a long skirt and sandals.", "Third character: the noble, a proud man in his forties, wearing a white cloak and sandals."
    ikili, uclu = "Medium wide shot, eye-level, both of them whole in the frame.", "Medium wide shot, eye-level, all three whole in the frame."
    son = cizilir(f"{bas} {anne} {soylu} {olay} {ikili} ||| {bas} {anne} {soylu} The noble counts on his fingers. The mother waits. The girl smiles. {uclu}").split(" ||| ")
    assert "the noble" not in son[0] and "the noble" in son[1]


def test_kirpi_kostebegin_kapisini_calarken_baykus_yoktur():
    bas = "A cartoon hedgehog with a round belly and brown spines, wearing a green scarf and red boots. A mushroom village in an autumn forest."
    mole, owl = "the mole, a small grey mole with thick round glasses, wearing a blue vest.", "the owl, a plump brown owl with huge orange eyes and a purple hat."
    ikili, uclu = "Medium wide shot, eye-level, both of them whole in the frame.", "Medium wide shot, eye-level, all three whole in the frame."
    son = cizilir(f"{bas} Second character: {mole} Third character: {owl} The hedgehog knocks on the mole's door. The mole cleans his glasses. {ikili} ||| "
                  f"{bas} Second character: {mole} Third character: {owl} The owl dives. The mole hugs the hedgehog. {uclu}").split(" ||| ")
    assert "the owl" not in son[0] and "the mole" in son[0] and "the owl" in son[1]


IKI_BUTUN, UC_BUTUN = ("Medium wide shot, eye-level, both of them whole in the frame.", "Medium wide shot, eye-level, all three whole in the frame.")


def _ucu(bas: str, yanlar: list[str], *olaylar: str) -> list[str]:
    """Yan kişilerin hepsi her sahnede yazılı gelen kısa film, bütün film kurallarından geçmiş."""
    tarif = " ".join(f"{s} character: {y}" for s, y in zip(("Second", "Third"), yanlar))
    return cizilir(" ||| ".join(f"{bas} {tarif} {x}" for x in olaylar)).split(" ||| ")


def test_oglunun_yaninda_gelmemis_ustabasi_cizilmez():
    """Sümerli kerpiççi (1 Ocak): "His son stamps straw" iki kişiyi de söylüyor, ustabaşı daha gelmeden ilk karede duruyordu."""
    bas = "A Sumerian brick maker's son of nine, sunburned, shaved head, wearing a short linen kilt and brown sandals. A clay yard by a river."
    baba, usta = "the father, a lean man in his thirties with a black beard, wearing a linen kilt.", "the overseer, a fat man of fifty in a long white robe with a gold seal on a cord."
    son = _ucu(bas, [baba, usta], f"The father slaps mud into the mold. His son stamps straw with his feet. They hum the same song. {IKI_BUTUN}",
               f"The overseer breaks a brick. The father lowers his head. The official points at the sun. {UC_BUTUN}")
    assert usta not in son[0] and usta in son[1]


@pytest.mark.parametrize("olay, tarif, beklenen", [
    ("The official points at the sun.", "the overseer, a fat man of fifty in a long white robe.", "The overseer points"), ("The servant sniffs the air.", "the butler, a stiff man of sixty, wearing a black tailcoat.", "The butler sniffs"),
    ("The churchman holds the ladder.", "the monk, a plump young man with red cheeks, wearing a black habit.", "The monk holds"),
    ("The official puts his cap on.", "the conductor, a strict man in his fifties, wearing a navy uniform.", "The conductor puts")])
def test_gorevli_ve_usak_kendi_adini_alir(olay, tarif, beklenen):
    from otonom_kareler import _es_adiyla

    assert beklenen in _es_adiyla(f"A boy of nine, a brick maker's son, wearing a kilt. {olay}", tarif)


@pytest.mark.parametrize("tarif, canli", [("the swan, a life-sized swan carved from clear ice.", False), ("A fox made of snow, with coal eyes.", False), ("the penguin, a penguin with a crown made of paper.", True), (
    "the swan, a white swan with a black beak.", True)])
def test_buzdan_oyulmus_kugu_canli_degildir(tarif, canli):
    from otonom_kareler import canli_hayvan

    assert canli_hayvan(tarif) is canli


def test_yasli_adam_cinsi_yazilmayan_kahramandir():
    """Yıldız okuyan kılavuz (1 Ocak): tarifinde erkek yazmıyor, "The old man" başka bir adam sanılıp kişi sayısı sorulmuyordu. Kuşun lakabı da kuşun adına döner."""
    bas = "A Polynesian navigator of seventy-three, tattooed arms, long white hair, wearing a bark cloth wrap and a shell necklace, barefoot. A double canoe on the open Pacific."
    torun, kus = "the grandson, a restless boy of twelve with curly hair, wearing a grass skirt.", "the frigatebird, a black frigatebird with a red throat and long wings."
    son = _ucu(bas, [torun, kus], f"The grandson points at the clouds. The old man shakes his head. The frigatebird rattles its cage. {UC_BUTUN}",
               f"The navigator sits before him. The grandson smiles. The seabird circles above the mast. {UC_BUTUN}")
    assert "The navigator shakes his head." in son[0] and "The frigatebird circles above the mast." in son[1]
    sorular = sahne_sorulari(bas, "The grandson points at the clouds. The navigator shakes his head. The frigatebird rattles its cage.", torun, "", "", kus)
    assert any(t == "kisi" for t, *_ in sorular)


def test_hortumu_gorunen_fil_karededir():
    """Saray ressamının çırağı (1 Ocak): yalnız hortumu anılan filin tarifi yoktu, "The giant" ile "The royal girl" da karede olmayan birileriydi."""
    bas = "A Mughal court painter's apprentice of thirteen, slim, paint on his fingers, wearing a white cotton tunic and brown slippers. A palace garden in Agra."
    kiz, fil = "the princess, a cheerful girl of twelve with a pearl crown, wearing a green silk dress.", "the elephant, a grey elephant with painted ears and a red cloth on its back."
    son = cizilir(f"{bas} The apprentice paints one eyelash. The elephant's trunk creeps over the railing. It snatches the brush. {IKI_BUTUN} ||| "
                  f"{bas} Second character: {kiz} Third character: {fil} The princess laughs. The giant dips the brush into the paint. {UC_BUTUN} ||| "
                  f"{bas} Second character: {kiz} Third character: {fil} The royal girl holds a cup up. The elephant lays the brush in it. {UC_BUTUN}").split(" ||| ")
    assert f"Second character: {fil}" in son[0] and "The elephant dips the brush" in son[1] and "The princess holds a cup up." in son[2]


def test_kirmizi_cati_ana_esyanindir():
    """Bebek evi ustası (1 Ocak): son sahnede yalnız "The red roof glows" deniyor, evin tarifi yoktu. Başka bir şeyin de kırmızı çatısı varsa dokunulmaz."""
    bas = "A Victorian doll's house maker of fifty-nine, round glasses, ink-black mustache, wearing a green waistcoat, a white shirt and brown shoes. A narrow shop in Vienna."
    dul, ev = "Second character: the widow, a pale woman in her thirties with a black veil, wearing a black dress.", "Key object: the house, a small wooden doll's house with a red roof and lit windows."
    film = f"{bas} {dul} {ev} He lights a candle inside the house. The widow stops. {IKI_BUTUN} ||| {bas} {dul} The widow opens the little door. He offers her a chair. The red roof glows. {IKI_BUTUN}"
    son = cizilir(film).split(" ||| ")
    assert ev in son[1] and "The red roof of the house glows." in son[1]
    assert ev not in cizilir(film.replace("A narrow shop in Vienna.", "A narrow shop in Vienna under a red roof.")).split(" ||| ")[1]


def test_kizin_yanindaki_oglan_kahramandir():
    """Baca temizleyicisi (1 Ocak): yan kişi kız olunca "The boy hides behind the piano" kahraman sayılmıyordu."""
    bas = "A Victorian chimney sweep of ten, tiny, black with soot, wearing a ragged brown jacket, short trousers and worn brown boots. A rich London parlor."
    kiz, usak = "the girl, a rich girl of nine with blond ringlets, wearing a pink dress.", "the butler, a stiff man of sixty with grey side whiskers, wearing a black tailcoat and white gloves."
    son = _ucu(bas, [kiz, usak], f"The girl spreads her skirt over the stripe. The boy hides behind the piano. The servant sniffs the air. {UC_BUTUN}", f"The sweep laughs. The girl waves. The butler bows. {UC_BUTUN}")
    assert son[0].startswith("A Victorian chimney sweep boy of ten,")


@pytest.mark.parametrize("olay, var", [("He carves a figure smaller than a match.", True), ("He carves the wooden doll.", True), ("The man carves the turkey. A man waves.", False)])
def test_yontulan_figur_kisi_sayilmaz(olay, var):
    bas = "An old man, a doll's house maker, round glasses, wearing a green waistcoat, a white shirt and brown shoes."
    assert any(t == "kisi" for t, *_ in sahne_sorulari(bas, f"{olay} He blows on it.")) is var


def test_orangutanin_kollari_ve_lakaplari():
    """Borneo'daki botanikçi (1 Ocak): "Two orange arms hang down" gövdesiz iki kol, "The ape" ve "The red-haired thief" karede olmayan biriydi."""
    bas = "A jungle botanist of thirty-eight, a tall man with round glasses and a messy brown beard, wearing a khaki shirt, khaki shorts and brown boots. A rainforest in Borneo."
    kadin, maymun = "the guide, a small strong woman of sixty with a grey bun, wearing a purple sarong, a white blouse and sandals.", "the orangutan, a young orangutan with long orange hair and dark eyes."
    def sahne(olay, *kim):
        return " ".join([bas, *(f"{s} character: {y}" for s, y in zip(("Second", "Third"), kim)), olay, UC_BUTUN])
    son = cizilir(" ||| ".join([sahne("The guide cuts a vine. Two orange arms hang down behind him.", kadin), sahne("The ape snatches the cup and swings up. The guide laughs.", kadin),
                                sahne("The guide sits down. The red-haired thief climbs lower.", kadin), sahne("The orangutan takes the banana. The guide smiles.", maymun, kadin)])).split(" ||| ")
    assert all(maymun in x for x in son)
    assert "The orangutan's two orange arms hang down" in son[0] and "The orangutan snatches the cup" in son[1] and "The orangutan climbs lower." in son[2]


def test_buz_kugunun_kanadi_ve_saatin_makinesi():
    """Yakın çekimde yalnız parçasıyla anılan ana eşya karede yoktu (1 Ocak)."""
    bas = "An ice sculptor of thirty-three, a woman with a shaved head and silver earrings, wearing a black jacket, black trousers and grey boots. A frozen square in Erzurum at night."
    kugu, yakin = "Key object: the swan, a life-sized swan carved from clear ice.", "Close-up of the hands, slightly high angle, static shot."
    son = cizilir(f"{bas} She works. The lights glitter in the wing. {yakin} ||| {bas} She holds the head with both hands. The neck holds. {yakin} ||| {bas} {kugu} The sun rises behind the swan.").split(" ||| ")
    assert kugu in son[0] and "in the wing of the ice swan" in son[0] and "The neck of the ice swan holds." in son[1] and "holds the head with" in son[1]
    bas = "A watchmaker of sixty-four, thin grey hair, wearing a brown waistcoat, a white shirt and black shoes. A tiny repair shop."
    saat, tarz = "Key object: the watch, a dented silver pocket watch with a cracked glass.", "Real live-action drama film frame, gentle handheld movement."
    son = cizilir(f"{bas} {saat} He opens the watch. {tarz} ||| {bas} He drops a tiny wheel into the movement. He sighs. {tarz}").split(" ||| ")
    assert saat in son[1] and "into the movement of the watch" in son[1]


def test_kizak_kopegi_ve_boz_dev():
    bas = "A beekeeper of fifty-eight, a broad man with a white mustache, wearing a straw hat, a beige shirt, grey trousers and brown boots. A steep lavender hill."
    ayi, kopek = "the bear, a large brown bear with a torn ear and a light muzzle.", "the husky, a grey and white husky with one blue eye and a red harness."
    assert "The bear trots up the hill." in _ucu(bas, [ayi], "The bear sniffs. He waits.", "The brown giant trots up the hill. He waves.")[1]
    assert "The husky licks his nose." in _ucu(bas, [kopek], "The husky growls. He waits.", "The sled dog licks his nose. He laughs.")[1]


@pytest.mark.parametrize("olay, tarif, beklenen", [
    ("The apprentice hides.", "the pupil, a clumsy boy of eleven with ginger curls, wearing a brown doublet.", "The pupil hides"),
    ("The aristocrat grabs one leg.", "the duke, a proud man in his forties, wearing a black coat.", "The duke grabs"),
    ("The samurai kneels down.", "the warrior, a tall man in his thirties with a topknot, wearing black armor.", "The warrior kneels"),
    ("The granny lowers her bag.", "the grandma, a tiny old woman, wearing a purple cardigan.", "The grandma lowers"),
    ("The maid brings a box.", "the servant girl, a nervous girl of thirteen with a short bob, wearing a brown kimono.", "The servant girl brings")])
def test_es_anlamli_kisi_kendi_adini_alir(olay, tarif, beklenen):
    from otonom_kareler import _es_adiyla

    assert beklenen in _es_adiyla(f"A woman of seventy, a tea master, wearing a pale grey kimono. {olay}", tarif)


def test_usta_cirakli_filmde_kahramandir():
    """Rönesans mucidi (1 Ocak): "The master closes his eyes" dük sanılıyor, dük daha gelmeden ilk karede duruyordu."""
    bas = "A Renaissance inventor of sixty-seven, a thin man with a long white beard, wearing a red robe, black stockings and brown shoes. A tower room in Florence."
    cirak, duk = "the pupil, a clumsy boy of eleven with ginger curls, wearing a brown doublet.", "the duke, a proud man in his forties with a pointed beard, wearing a black velvet coat."
    son = _ucu(bas, [cirak, duk], f"The inventor ties a cloth to the pupil's arm. The pupil flaps it. The master closes his eyes. {IKI_BUTUN}", f"The duke walks in. The pupil hides. The inventor bows. {UC_BUTUN}")
    assert "the duke" not in son[0] and "The inventor closes his eyes." in son[0] and "the duke" in son[1]
    # tarifinde usta yazan başka biri varsa odur
    usta = "the smith, an old master with a grey beard, wearing a leather apron."
    assert "The master nods." in _ucu(bas, [cirak, usta], "The pupil waits. The smith sits. The master nods.", "The smith waits. The pupil bows.")[0]
    # ressamın modeli, ressam ve çırağı: usta modelin kendisi değil, yanındaki ressamdır
    model = "A Renaissance painter's model, an old woman of eighty, toothless, wearing a dark green dress and worn leather slippers."
    ressam = "the painter, an impatient man in his thirties with a short brown beard, wearing a grey smock, black hose and brown leather shoes."
    son = _ucu(model, [ressam, cirak], "The model falls asleep. The painter paints. The pupil yawns.", "The painter laughs. The master lays his hand on the pupil's head.")[1]
    assert "The painter lays his hand on the pupil's head." in son


def test_kitabin_sirti_kukla_kral_ve_catlagi_dolduran_altin():
    bas = "A bookbinder of fifty-seven, a quiet man with thick glasses, wearing a dark green apron, a striped shirt and brown shoes. A narrow shop in Bursa."
    kitap = "Key object: the diary, a small blue leather diary with a broken spine."
    son = cizilir(f"{bas} He peels the old spine off with a bone knife. ||| {bas} He turns the pages slowly. ||| {bas} {kitap} He wraps the diary in paper.").split(" ||| ")
    assert kitap in son[0] and "the old spine of the diary" in son[0] and "the pages of the diary" in son[1]
    bas = "A puppet maker of sixty-one, a woman with silver curls, wearing a black dress, a brown apron and wooden clogs. A basement workshop in Prague."
    kral = "Key object: the puppet, a wooden king puppet with a missing arm."
    ilk = cizilir(f"{bas} The king stares at the ceiling. She waits. ||| {bas} {kral} She holds the puppet.").split(" ||| ")[0]
    assert kral in ilk and "The puppet stares at the ceiling." in ilk and "The king stares" not in ilk  # yanında tarifiyle: gerçek bir kral çizilmez
    bas = "A tea master of seventy-eight, a tiny woman with a white bun, wearing a pale grey kimono and white socks. A wooden tea house in Kyoto."
    kase, para = "Key object: the bowl, a black tea bowl with a crack filled with gold.", "Key object: the coin, an old gold coin with a hole."
    assert "paints the gold into the crack" in cizilir(f"{bas} {kase} She holds the bowl. ||| {bas} She paints the gold into the crack.").split(" ||| ")[1]
    assert "The coin glitters." in cizilir(f"{bas} {para} She holds the coin. ||| {bas} She smiles. The gold glitters.").split(" ||| ")[1]


def test_boynuzlu_hayvan_yaban_kopegi_ve_siyah_gozler():
    bas = "A fishmonger of thirty-nine, a loud man with a brown mustache, wearing a white apron, a blue shirt and green boots. A harbor at sunrise."
    def ilk(hayvan, olay):
        return cizilir(f"{bas} {olay} He waits. ||| {bas} Second character: {hayvan} The {hayvan.split(',')[0][4:]} looks at him.").split(" ||| ")[0]
    fok, geyik, cakal = "the seal, a young grey seal with big black eyes and whiskers.", "the reindeer, a white reindeer with one broken antler and a red harness.", "the coyote, a skinny coyote with a grey back and a limp."
    assert fok in (son := ilk(fok, "Two black eyes appear behind the ice.")) and "The seal's two black eyes appear" in son
    assert geyik in (son := ilk(geyik, "The antlered animal stands still.")) and "The reindeer stands still." in son
    assert cakal in (son := ilk(cakal, "The wild dog licks its lips.")) and "The coyote licks its lips." in son


def test_kolu_kopuk_kuklaya_cep_yazilmaz():
    from otonom_kareler import tek_kollu

    kukla = "the puppet, a wooden king puppet with a missing arm."
    assert tek_kollu(kukla) == kukla and "pocket" in tek_kollu("An old sailor with a missing arm, wearing a blue coat.")


@pytest.mark.parametrize("olay, saglam", [("The puppet lifts his new arm and bows to her.", True), ("She carves a new arm.", False), ("The new arm lies on the bench.", False)])
def test_yeni_kolu_takilan_kukla_onarilmistir(olay, saglam):
    from otonom_kareler import onarilmis

    son = onarilmis("the puppet, a wooden king puppet with a missing arm.", olay)
    assert ("missing arm" not in son and "now mended" in son) is saglam


def test_babanin_isinin_es_anlamlisi_da_babadir():
    """Mezar soyguncusunun oğlu (1 Ocak): "The thief stuffs the amulet into his son's belt" sahnesinde baba karede yoktu; "Valley of the Kings" de krallar sanılıp bütün kişi soruları düşüyordu."""
    baba, bekci = "the father, a nervous man in his forties with a broken nose, wearing a brown linen kilt and sandals.", "the guard, a broad young man with a shaved head, wearing a white kilt and sandals."
    for isi, sozu in (("grave robber", "thief"), ("blacksmith", "smith")):
        bas = f"A boy of thirteen, a {isi}'s son, skinny, wearing a brown shirt and brown sandals. A dark tomb in the Valley of the Kings."
        son = _tarihi(bas, [baba, bekci], "The father lifts the cup. The boy waits.", f"The {sozu} hides the cup. The guard climbs down.", "The guard nods. The father nods.")
        assert baba in son[1] and "The father hides the cup." in son[1]
        assert any(t == "kisi" for t, *_ in sahne_sorulari(bas, "The father lifts the cup. The boy waits.", baba))


@pytest.mark.parametrize("olay", ["He bows like a gentleman. She laughs.", "He holds the broom like a dance partner. She laughs."])
def test_benzetmedeki_kisi_karede_degildir(olay):
    bas, dansci = "A street sweeper of seventy-one, a small man with a white stubble, wearing an orange vest, grey trousers and black shoes.", "the dancer, a young woman with a silver dress, wearing silver heels."
    assert any(t == "kisi" for t, *_ in sahne_sorulari(bas, olay, dansci))


def test_cizgi_filmde_bocek_calgici_ve_sigilli_dev():
    """Salyangoz, keman çalan çekirge ve kurbağa (1 Ocak): "The musician", "The insect", "The green fellow" çekirgeyi, "The warty giant" kurbağayı anlatır; karede yoktular."""
    bas = "A cartoon snail with a striped orange shell, big eyes on long stalks and a tiny blue backpack. A rainy garden at night."
    cekirge, kurbaga = "the grasshopper, a skinny green grasshopper with a top hat and a violin.", "the toad, a huge warty brown toad with sleepy eyes."
    def sahne(olay, *kim):
        return " ".join([bas, *(f"{s} character: {y}" for s, y in zip(("Second", "Third"), kim)), olay, UC_BUTUN])
    son = cizilir(" ||| ".join([sahne("The snail points at the fence. The grasshopper laughs.", cekirge), sahne("The toad wakes up. The musician drops his bow. The warty giant opens one eye.", kurbaga),
                                sahne("The toad grabs a leaf. The green fellow pulls at one corner.", kurbaga), sahne("The toad cries. The insect plays the violin.", kurbaga)])).split(" ||| ")
    assert all("Third character: the grasshopper" in x or "Second character: the grasshopper" in x for x in son)
    assert "The grasshopper drops his bow. The toad opens one eye." in son[1] and "The grasshopper pulls at one corner." in son[2] and "The grasshopper plays the violin." in son[3]


def test_buyuk_kedi_aslandir():
    bas = "A circus strongman of fifty-two, a giant with a bald head and a curled mustache, wearing a leopard-print leotard, black boots and a leather belt. A striped circus tent at night."
    palyaco, aslan = "the clown, a small sad man with a red nose and a green wig, wearing a yellow coat, baggy trousers and big red shoes.", "the lion, an old lion with a grey mane and only one tooth."
    son = cizilir(f"{bas} Second character: {palyaco} The big cat walks straight to the clown. ||| {bas} Second character: {palyaco} Third character: {aslan} The lion yawns. The funny man laughs.").split(" ||| ")
    assert aslan in son[0] and "The lion walks straight to the clown." in son[0] and "The clown laughs." in son[1]


def _botta(bas: str, yanlar: list[str], *olaylar: str) -> list[str]:
    """Yan kişinin tarifi yalnız adının geçtiği sahnede, bütün film kurallarından geçmiş."""
    def tarifi(x: str) -> str:
        return "".join(f"{s} character: {y} " for s, y in zip(("Second", "Third"), (y for y in yanlar if y.split(",")[0].removeprefix("the ") in x)))
    return cizilir(" ||| ".join(f"{bas} {tarifi(x)}{x}" for x in olaylar)).split(" ||| ")


UCURTMACI = "An Ottoman kite maker's grandson of eight, a small boy with a shaved head, wearing a blue cotton shirt, baggy brown trousers and yellow slippers. A flat rooftop in Istanbul in the eighteen forties."
UCURTMACI_DEDE = "the grandfather, a stooped man of seventy-five with a white turban and a long beard, wearing a green caftan and yellow slippers."
UCURTMACI_NOBET = "the guard, a tall man with a huge mustache, wearing a red jacket, a white headdress and black boots."


def test_ucu_birden_bakinca_adi_gecmeyen_de_karededir():
    """Uçurtmacının torunu (1 Ocak): "All three hold their hands over their eyes" sahnesinde dedenin adı yok, karede iki kişi kalıyordu. Kaftanın arkasına saklanan çocuk dedesinin arkasındadır."""
    son = _botta(UCURTMACI, [UCURTMACI_DEDE, UCURTMACI_NOBET], "The boy ties the tail. The grandfather blows on the glue.", "The guard steps through the door. The grandson hides behind the green caftan.",
                 "The guard pulls a ball of string from his sleeve. All three hold their hands over their eyes and look up.")
    dede, nobet = UCURTMACI_DEDE.split(", wearing")[0], UCURTMACI_NOBET.split(", wearing")[0]
    assert dede in son[1] and "hides behind the grandfather." in son[1]
    assert dede in son[2] and nobet in son[2] and "All three hold their hands" in son[2]
    # Üç kişinin üçü de zaten yazılıysa ya da üçüncüsü yeni gelen biriyse dokunulmaz
    from otonom_kim import ucu_birden
    for x in ("A nurse comes in. The guard bows. All three look up.", "All three kites rise. The guard bows."):
        film = f"{UCURTMACI} Second character: {UCURTMACI_DEDE} The grandfather blows on the glue. ||| {UCURTMACI} Second character: {UCURTMACI_NOBET} {x}"
        assert ucu_birden(film) == film


def test_kahramanin_babasi_disaridan_gelen_elci_degildir():
    bas = "A Hittite tablet keeper's daughter of ten, a slim girl with two black braids, wearing a cream wool dress and leather sandals. A palace archive in Hattusa in the thirteenth century BC."
    arsivci, elci = "the archivist, a bent old man with a shaved head and a white beard, wearing a long brown robe and leather sandals.", "the envoy, a proud Egyptian man in his thirties, wearing a white linen robe and sandals."
    son = _botta(bas, [arsivci, elci], "The archivist picks up the pieces. The girl crawls under the shelf.", "She presses the corner into place. The father holds the lamp close.", "The envoy takes the tablet. The girl bows.")
    assert arsivci.split(", wearing")[0] in son[1] and "The archivist holds the lamp close." in son[1] and "the envoy" not in son[1]


def test_dev_tarifinde_iri_yazan_kisidir():
    bas = "A Seljuk stonemason of sixty-three, a huge man with a grey beard and one cloudy eye, wearing a brown wool tunic, a leather apron and worn brown leather boots. The unfinished portal of a madrasa in Konya."
    cirak, vezir = "the apprentice, a nervous boy of twelve with a chipped tooth, wearing a beige shirt, brown trousers and brown sandals.", "the vizier, a thin elegant man with a black beard, wearing a green silk caftan and red boots."
    son = _botta(bas, [cirak, vezir], "The mason lowers the star. The apprentice holds the rope.", "The apprentice stares at the star. The giant raises his hand.", "The vizier nods. The builder pushes the youngster forward.")
    assert vezir not in son[1] and "The giant" not in son[1] and cirak in son[2] and "The apprentice" not in son[1].split("raises his hand")[0].split("star.")[-1]
    # Gerçek bir dev varsa o kalır
    son = _botta(bas, [cirak], "A stone giant stands by the gate. The apprentice looks up.", "The giant raises his hand. The apprentice ducks.")
    assert "The giant raises his hand." in son[1]


def test_beyaz_tuy_ve_guzel_kedidir():
    bas = "A firefighter of twenty-nine, a strong woman with a blonde braid, wearing a dark blue jacket with yellow stripes, a yellow helmet and black boots. A burning apartment block at night."
    dede, kedi = "the grandfather, a frail man of eighty with a grey cardigan and striped pajamas, wearing brown slippers.", "the cat, a white Angora cat with one blue eye and one yellow eye."
    son = _botta(bas, [dede, kedi], "The firefighter climbs the ladder. The grandfather holds the cat.", "The rescuer crawls under the smoke. She grabs the white fur.",
                 "The grandfather sits on the bumper. The firewoman opens the cage. The white beauty leaps into his lap.")
    assert kedi in son[1] and "She grabs the cat" in son[1] and kedi in son[2] and "The cat leaps into his lap." in son[2]
    son = _botta(bas.replace("a yellow helmet", "a fur hat"), [dede, kedi], "The firefighter holds the cat.", "She grabs the white fur.")
    assert "She grabs the white fur." in son[1]


def test_tay_ve_kucuk_at():
    bas = "A veterinarian of thirty-nine, a tall man with a ginger beard, wearing a green rain jacket, brown trousers and brown rubber boots. A flooded meadow after heavy rain."
    ciftci, tay = "the farmer, a stocky old man with a flat cap, wearing a brown coat, blue overalls and black rubber boots.", "the foal, a newborn black foal with a white star on its forehead."
    son = _botta(bas, [ciftci, tay], "The farmer points at the willow. The foal shivers.", "The vet wades through the brown water. The colt slips and goes under.")
    assert tay in son[1] and "The foal slips and goes under." in son[1]


PASTA = "Key object: the cake, a tall white wedding cake with a sugar rose on top."


@pytest.mark.parametrize("sonu, takilir", [("She sets the sugar rose on top with tweezers and steps back.", True), ("The sugar rose falls. She sets the sugar rose on top again.", False),
                                            ("She cuts a slice and smiles.", False)])
def test_sonda_takilan_parca_bastan_yerinde_durmaz(sonu, takilir):
    """Pastacının düğün pastası (1 Ocak): gül daha yapılmadan pastanın üstünde duruyordu, krema da masanın kenarına sürülüyordu."""
    bas = "A pastry chef of forty-six, a round woman with black hair under a white cap, wearing a white jacket, checked trousers and white clogs. A tiled bakery kitchen at dawn."
    son = cizilir(" ||| ".join((f"{bas} {PASTA} The chef slides the last layer onto the cake.", f"{bas} She draws a fine white line around the edge.", f"{bas} She rolls red sugar paste into petals.", f"{bas} {sonu}"))).split(" ||| ")
    assert ("wedding cake with a sugar rose on top" in son[0]) is not takilir
    assert "around the edge of the cake" in son[1] or "the cake" in son[1].split("fine white line")[1]
    assert ("She sets the sugar rose on top of the cake with tweezers" in son[3] and "Key object: the cake" in son[3]) is takilir


DEMIRYOLCU = "A mountain railway worker of forty-four, a broad man with a red beard, wearing an orange jacket, grey trousers and brown work boots. A snowy railway line at dusk, a stone tunnel."
OGRENCI = "the schoolgirl, a girl of nine with two blonde braids, wearing a blue wool coat, a yellow hat and black boots."
KECI = "the chamois, a young brown chamois with short curved horns."
KORUCU = "A desert ranger of thirty-six, a lean woman with a black ponytail, wearing a khaki shirt, khaki trousers and brown boots. A canyon in Namibia, red cliffs."
IZCI = "the grandfather, a San tracker of seventy with deep wrinkles, wearing a leather cape and sandals."
DOMUZ = "the aardvark, a young aardvark with long ears and a pink snout."
MARANGOZ_OGLU = "An Ottoman ship carpenter's son of ten, a boy with big ears, wearing a white shirt, baggy blue trousers and leather slippers. The shipyard of Gallipoli, half-built galleys."
KAPTANIDERYA = "the admiral, a big man with a white turban and a grey beard, wearing a green kaftan, a gold belt and leather boots."
PAPAGAN = "the parrot, a small green parrot with a curved red beak."
SAVASCI = "A Viking shieldmaiden of thirty, a tall woman with a long red braid, wearing a brown leather tunic, grey trousers and fur boots. A frozen fjord, a longship stuck in the ice."
CUCE = "the blacksmith, a dwarf of fifty with a bald head and a black beard, wearing a leather apron, brown trousers and iron-tipped boots."
AK_KURT = "the wolf, a huge white wolf with a torn ear."
RESSAM = "A Ming dynasty porcelain painter of nineteen, a slim young man with a topknot, wearing a grey robe and brown cloth shoes. A porcelain workshop, kilns. A painting table stands on the left."
PORSELEN_USTASI = "the master, an old woman with a bent back and white hair, wearing a dark green robe and brown cloth shoes."
HAREMAGASI = "the eunuch, a plump man of fifty with smooth cheeks, wearing a red silk robe and a black hat."
MUHENDIS = "A Roman bridge engineer of forty-seven, a stern man with short grey hair, wearing a white tunic, a brown cloak and laced brown boots. A wide river in Dacia, wooden piles."
KOLE = "the slave, a Dacian man of thirty with a blond beard, wearing a torn grey shirt, brown trousers and no shoes."
YUZBASI = "the centurion, a broad officer with a crested helmet, wearing a red tunic, iron armor and sandals."
BEKCI_KIZI = "A lighthouse keeper's daughter of eleven, a freckled girl with wild black curls, wearing a yellow raincoat, blue jeans and green rubber boots. A rocky island in a storm."
FENER_BALIKCISI = "the fisherman, a broad man of forty with a wool cap, wearing a grey sweater, orange trousers and black boots."
HOPI_NINE = "A Hopi weaver of sixty, a woman with grey hair, wearing a red blouse, a black skirt and white moccasins. A mesa village, stone houses."
HOPI_TORUNU = "the grandson, a boy of seven with a bowl haircut, wearing a white cotton shirt, brown trousers and brown moccasins."
HINDI = "the turkey, a big bronze turkey with a red wattle."


@pytest.mark.parametrize("bas, yanlar, ilk, olay, beklenen, gelen", [
    (DEMIRYOLCU, [OGRENCI, KECI], "The schoolgirl points at the tunnel. The chamois stands still.", "He grabs the kid around the belly.", "He grabs the chamois around the belly.", KECI),
    (DEMIRYOLCU, [OGRENCI, KECI], "The schoolgirl points at the tunnel. The chamois stands still.", "The little climber licks the worker's beard.", "The chamois licks the worker's beard.", KECI),
    (KORUCU, [IZCI, DOMUZ], "The grandfather points. The aardvark digs.", "The tracker kneels and smells the sand.", "The grandfather kneels and smells the sand.", IZCI),
    (KORUCU, [IZCI, DOMUZ], "The grandfather points. The aardvark digs.", "The long-eared digger runs.", "The aardvark runs.", DOMUZ),
    (KORUCU, [IZCI, DOMUZ], "The grandfather points. The aardvark digs.", "The ranger washes the pink snout.", "The ranger washes the aardvark's pink snout.", DOMUZ),
    (KORUCU, [IZCI, DOMUZ], "The grandfather points. The aardvark digs.", "The little one sneezes.", "The aardvark sneezes.", DOMUZ),
    (KORUCU, [IZCI, DOMUZ], "The grandfather points. The aardvark digs.", "The ancient one pulls himself out.", "The grandfather pulls himself out.", IZCI),
    (MARANGOZ_OGLU, [KAPTANIDERYA, PAPAGAN], "The admiral stops. The parrot lands.", "The white-turbaned man shades his eyes.", "The admiral shades his eyes.", KAPTANIDERYA),
    (MARANGOZ_OGLU, [KAPTANIDERYA, PAPAGAN], "The admiral stops. The parrot lands.", "The seaman counts the oars.", "The admiral counts the oars.", KAPTANIDERYA),
    (MARANGOZ_OGLU, [KAPTANIDERYA, PAPAGAN], "The admiral stops. The parrot lands.", "The bearded giant bows.", "The admiral bows.", KAPTANIDERYA),
    (SAVASCI, [CUCE, AK_KURT], "The blacksmith counts. The wolf watches.", "The dwarf sits by the fire.", "The blacksmith sits by the fire.", CUCE),
    (SAVASCI, [CUCE, AK_KURT], "The blacksmith counts. The wolf watches.", "The torn-eared one takes his piece from her hand.", "The wolf takes his piece from her hand.", AK_KURT),
    (RESSAM, [PORSELEN_USTASI, HAREMAGASI], "The master watches. The eunuch claps his hands.", "The plump official bends closer.", "The eunuch bends closer.", HAREMAGASI),
    (RESSAM, [PORSELEN_USTASI, HAREMAGASI], "The master watches. The eunuch claps his hands.", "The courtier bows to the old woman. She points her cane at the boy.", "She points her cane at the painter.", HAREMAGASI),
    (MUHENDIS, [KOLE, YUZBASI], "The slave shakes his head. The centurion pushes him.", "The barefoot man jumps into the current.", "The slave jumps into the current.", KOLE),
    (MUHENDIS, [KOLE, YUZBASI], "The slave shakes his head. The centurion pushes him.", "The Roman holds the other end.", "The engineer holds the other end.", ""),
    (MUHENDIS, [KOLE, YUZBASI], "The slave shakes his head. The centurion pushes him.", "The blond one ties the trunk.", "The slave ties the trunk.", KOLE),
    (BEKCI_KIZI, [FENER_BALIKCISI], "The fisherman holds the door.", "The keeper's girl waves with both arms.", "The girl waves with both arms.", ""),
    (HOPI_NINE, [HOPI_TORUNU, HINDI], "The grandson holds the yarn. The turkey picks at it.", "The thief lays its head on his knee.", "The turkey lays its head on the grandson's knee.", HINDI),
])
def test_baska_sozle_anilan_kendi_adini_alir(bas, yanlar, ilk, olay, beklenen, gelen):
    """108 ve 109. tur (1 Ocak): adı yerine işi, lakabı ya da görünüşüyle anılan kişi ve hayvan karede yoktu ya da denetçi onu yabancı sanıyordu."""
    son = _botta(bas, yanlar, ilk, olay)
    assert beklenen in son[1]
    assert not gelen or gelen.split(", wearing")[0].rstrip(".") in son[1]


@pytest.mark.parametrize("bas, yanlar, ilk, olay, beklenen", [
    (DEMIRYOLCU, [OGRENCI, KECI], "The schoolgirl points at the tunnel. The chamois stands still.", "The chamois shivers. The young goat lifts its head.", "The chamois lifts its head."),
    (SAVASCI, [CUCE], "The blacksmith counts.", "The blacksmith waits. The warrior drops to her stomach.", "The shieldmaiden drops to her stomach."),
    (MUHENDIS, [KOLE], "The slave shakes his head.", "The slave waits. The builder opens the collar.", "The engineer opens the collar."),
    (HOPI_NINE, [HINDI], "The turkey picks at it.", "The turkey turns. The gobbler runs off with the yarn in its beak.", "The turkey runs off with the yarn in its beak."),
])
def test_es_anlamlisi_kendi_adina_doner(bas, yanlar, ilk, olay, beklenen):
    """"lifts the chamois's head", "in the turkey's beak" (1 Ocak): eş anlamlısı bilinmeyen hayvan, sahnede ikinci bir canlı sanılıyordu."""
    assert beklenen in k.yerlere_ayir(_botta(bas, yanlar, ilk, olay))[2][1]


@pytest.mark.parametrize("bas, yanlar, ilk, olay", [
    (MARANGOZ_OGLU, [KAPTANIDERYA], "The admiral stops. A bearded giant follows him.", "The bearded giant bows."),          # adsız biri daha var
    (KORUCU, [IZCI], "The grandfather points at the jeep.", "The long-eared digger runs."),          # kimsenin kulağı uzun yazmıyor
    (HOPI_NINE, [HOPI_TORUNU], "The grandson holds the yarn.", "The thief lays its head on his knee."),          # filmde hayvan yok
    (DEMIRYOLCU, [OGRENCI, KECI], "The schoolgirl holds a climber's rope. A climber waves.", "The climber lifts its strap."),
])
def test_kimin_oldugu_belli_olmayan_soz_degismez(bas, yanlar, ilk, olay):
    assert olay in _botta(bas, yanlar, ilk, olay)[1]


def test_ucan_sapka_sahibinindir():
    """Kız öğrencinin sarı şapkası (1 Ocak): adı geçmeyen sahnede uçtu, sonraki sahnede yine başındaydı."""
    son = giysi_hafizasi(" ||| ".join(_botta(DEMIRYOLCU, [OGRENCI, KECI], "The schoolgirl points. The chamois stands still.", "The train roars past. The yellow hat flies away.", "The schoolgirl laughs.")))
    assert "The schoolgirl's yellow hat flies away." in son.split(" ||| ")[1] and "The schoolgirl is without the hat." in son.split(" ||| ")[2]


def test_uc_kisilik_kadrajda_adsiz_kalan_hayvandir():
    """Mağara dalgıcı (1 Ocak): "The guide floats between them", yol gösteren semenderdir; insan kalıyorsa ("The rescuer") söz değişmez."""
    bas = "A cave diver of thirty-three, a muscular man with a shaved head, wearing a black wetsuit and black fins. A flooded cave in Mexico, blue water."
    foto, semender = "the photographer, a woman of twenty-five with curly hair, wearing a red wetsuit and red fins.", "the axolotl, a small pale pink axolotl with feathery red gills."
    son = _botta(bas, [foto, semender], f"The photographer raises her camera. The axolotl waves its gills. {UC_BUTUN}", f"She pulls off her mask. The guide floats between them. The bald man bows his head. {UC_BUTUN}")
    assert "The axolotl floats between them." in son[1] and semender.rstrip(".") in son[1]
    son = _botta(bas, [foto, semender], f"The photographer raises her camera. The axolotl waves its gills. {UC_BUTUN}", f"The guide swims ahead. The axolotl turns. He waves. {UC_BUTUN}")
    assert "The guide swims ahead." in son[1]


def test_feneri_gorunen_bekci_de_karededir():
    """Emekli vatman (1 Ocak): "The watchman's flashlight catches him ... both of them whole": ikinci kişi tarifsiz kalıyordu."""
    bas = "A retired tram driver of seventy-eight, a short man with a neat white mustache, wearing a dark blue uniform and polished black shoes. A tram depot on a winter night."
    bekci = "the watchman, a young man with a round face, wearing a green parka, grey trousers and brown boots."
    son = _botta(bas, [bekci], f"The old driver climbs over the fence. {IKI_BUTUN}", f"The watchman scratches his neck. The pensioner points at the red tram. {IKI_BUTUN}")
    assert "The tram driver points at the red tram." in son[1]
    film = cizilir(f"{bas} The watchman's flashlight catches him. He raises both hands. {IKI_BUTUN} ||| {bas} Second character: {bekci} The watchman scratches his neck. {IKI_BUTUN}").split(" ||| ")
    assert bekci in film[0]


@pytest.mark.parametrize("esya, ilk, olay, beklenen", [
    ("the vase, a tall white vase with a blue dragon.", "The painter lifts the vase.", "The painter draws the last claw of the dragon.", "the last claw of the dragon on the vase"),
    ("the vase, a tall white vase with a blue dragon.", "The painter lifts the vase.", "His nose almost touches the glaze.", "touches the glaze of the vase"),
    ("the vase, a tall white vase with a blue dragon.", "The painter lifts the vase.", "A dragon flies over the roof. The painter stares at the dragon.", "stares at the dragon."),          # gerçek ejderha
    ("the axe, a long battle axe with silver runes.", "He swings the axe into the ice.", "He holds out the long handle.", "the long handle of the axe"),
    ("the atlas, a large worn atlas with a torn green cloth spine.", "He opens the atlas.", "A paper boat falls out of the last page.", "the last page of the atlas"),
    ("the atlas, a large worn atlas with a torn green cloth spine.", "He opens the atlas.", "He hugs the heavy volume with both arms.", "He hugs the atlas with both arms."),
    ("the trumpet, a tiny dented silver trumpet.", "He takes the trumpet from the trunk.", "He plays three notes to the empty benches.", "plays three notes on the trumpet"),
    ("the puppet, a small wolf hand puppet with one missing button eye.", "He pulls the puppet out of a suitcase.", "He slips his hand inside and the wolf opens its jaws.", "the wolf puppet opens its jaws"),
    ("the puppet, a small wolf hand puppet with one missing button eye.", "He pulls the puppet out of a suitcase.", "He holds the button against the grey fur.", "the grey fur of the puppet"),
])
def test_parcasiyla_anilan_esya_karede(esya, ilk, olay, beklenen):
    bas = "A painter of sixty, a thin man with a grey beard, wearing a grey robe and brown shoes. A small workshop with a wooden bench."
    son = cizilir(f"{bas} Key object: {esya} {ilk} ||| {bas} {olay}").split(" ||| ")
    assert beklenen in son[1] and (f"Key object: {esya}" in son[1]) is ("stares" not in beklenen)


def test_cama_dokunan_parmak_durbune_dokunmaz():
    """Hasta oğlan (1 Ocak): "His finger taps the glass" pencere camıdır, dürbün sanılıyordu."""
    bas = "A boy of six, a pale boy, wearing yellow pajamas. A children's ward at night. A window with city lights on the right."
    durbun = "Key object: the telescope, a cardboard telescope wrapped in silver foil."
    son = cizilir(f"{bas} {durbun} He points the telescope at the window. His finger taps the glass. ||| {bas} {durbun} He lowers the telescope.").split(" ||| ")
    assert "His finger taps the glass." in son[0]


MOZAIKCI = "A Byzantine mosaic artist of thirty-eight, a thin woman with a grey streak in her black hair, wearing a brown wool dress and leather sandals. A half-finished church in Ravenna."
PISKOPOS = "the bishop, a stout man with a white beard, wearing a purple robe and leather sandals."
KIRLANGIC = "the swallow, a small dark blue swallow with a forked tail."
KARTALCI = "A Mongolian eagle hunter's granddaughter of thirteen, a round-faced girl with two long braids, wearing a fox fur hat, a blue quilted coat and brown felt boots. A snowy steppe under high mountains."
KARTALCI_DEDE = "the grandfather, a bow-legged man of eighty with a thin white beard, wearing a sheepskin coat and brown felt boots."
ALTIN_KARTAL = "the eagle, a huge golden eagle with a leather hood."
BACACI = "A Victorian chimney sweep of ten, a skinny boy with soot on his face, wearing a torn black jacket, patched trousers and worn brown boots. A foggy street in London."
POLIS = "the policeman, a tall man with huge sideburns, wearing a dark blue uniform, a tall helmet and black boots."
SARMAN = "the cat, a fat ginger cat with a white chest."
MARSLI = "An astronaut of forty-two, a woman with short brown hair, wearing a white spacesuit and white boots. A dusty red plain on Mars, black rocks."
GEZGIN = "the robot, a small four-wheeled robot with one blue lens and a bent antenna."


@pytest.mark.parametrize("bas, yanlar, ilk, olay, beklenen, gelen", [
    (KARTALCI, [KARTALCI_DEDE, ALTIN_KARTAL], "The grandfather unties the strap. The eagle shifts on the perch.", "The golden hunter lands on her arm. The grandfather smiles.", "The eagle lands on her arm.", ALTIN_KARTAL),
    (BACACI, [POLIS, SARMAN], "The policeman lifts his lantern. The cat purrs.", "The ginger one climbs down the uniform. The policeman waits.", "The cat climbs down the uniform.", SARMAN),
    (BACACI, [POLIS, SARMAN], "The policeman lifts his lantern. The cat purrs.", "The urchin grins with white teeth.", "The sweep grins with white teeth.", ""),
    (MARSLI, [GEZGIN], "The robot rolls after her.", "The one-eyed helper drives down the slope and stops with its wheel. She crawls toward it.", "The robot drives down the slope", GEZGIN),
])
def test_hayvan_ve_robot_yaptigi_isten_taninir(bas, yanlar, ilk, olay, beklenen, gelen):
    """110. tur (1 Ocak): koluna konan "golden hunter" kartaldır, tekerleğiyle durduran "helper" robottur; karede yoktular."""
    son = _botta(bas, yanlar, ilk, olay)
    assert beklenen in son[1] and (not gelen or gelen.rstrip(".") in son[1])


@pytest.mark.parametrize("bas, yanlar, ilk, olay", [
    (KARTALCI, [KARTALCI_DEDE], "The grandfather unties the strap.", "The golden hunter lands on her arm."),          # filmde hayvan yok
    (BACACI, [POLIS], "The policeman lifts his lantern.", "The ginger one climbs down the wall."),
    (MARSLI, [GEZGIN], "The robot rolls after her. A helper waves from the hill.", "The helper waves with its claw."),          # adsız bir yardımcı daha var
])
def test_kimse_uymuyorsa_soz_kalir(bas, yanlar, ilk, olay):
    assert olay in _botta(bas, yanlar, ilk, olay)[1]


def test_kirlangic_hayvandir_asa_kalabalik_degildir():
    """Mozaik ustası (1 Ocak): "swallow" hayvan sayılmıyor, "taps his staff" da çalışanlar sanılıyordu; üç kişilik karede kişi sayısı hiç sorulmuyordu. Uzun kuyruklu kırmızı uçurtma kuş değildir."""
    assert k.canli_hayvan(KIRLANGIC) and k.canli_hayvan("the kite, a black kite with a forked tail.") and not k.canli_hayvan("the kite, a red kite with a long tail.")
    olay = "The artist presses a gold cube into the wet plaster. The bishop taps his staff on the floor. Medium wide shot."
    assert any(q[0] == "kisi" for q in sahne_sorulari(MOZAIKCI, olay, PISKOPOS))
    assert not any(q[0] == "kisi" for q in sahne_sorulari(MOZAIKCI, olay.replace("taps his staff on the floor", "greets the staff members"), PISKOPOS))


@pytest.mark.parametrize("bas, yanlar, ilk, olay, beklenen", [
    (MOZAIKCI, [PISKOPOS], "The bishop waits.", "The bishop waits. The mosaicist spreads her arms.", "The artist spreads her arms."),
    (BACACI, [POLIS], "The policeman waits.", "The policeman waits. The bobby turns in a circle.", "The policeman turns in a circle."),
])
def test_mozaikci_ve_londra_polisi_kendi_adiyla(bas, yanlar, ilk, olay, beklenen):
    assert beklenen in k.yerlere_ayir(_botta(bas, yanlar, ilk, olay))[2][1]


@pytest.mark.parametrize("esya, ilk, olay, beklenen", [
    ("the parcel, a flat parcel in brown paper tied with blue string.", "She carries the parcel.", "She unties the blue string.", "the blue string of the parcel"),
    ("the horse, a small glass horse with a blue mane.", "She sets the glass horse on the table.", "She hides the broken leg behind her back.", "the broken leg of the glass horse"),
    ("the horse, a small glass horse with a blue mane.", "She sets the glass horse on the table.", "The foal stands a little crooked.", "The glass horse stands a little crooked."),
    ("the plant, a tiny green bean plant in a glass jar.", "She carries the plant.", "She holds the sprout up to the sun.", "She holds the plant up to the sun."),
    ("the plant, a tiny green bean plant in a glass jar.", "She carries the plant.", "She stops the glass with her boot.", "She stops the plant in its glass jar with her boot."),
])
def test_paketin_ipi_atin_bacagi_fidenin_kavanozu(esya, ilk, olay, beklenen):
    son = cizilir(f"{MARSLI} Key object: {esya} {ilk} ||| {MARSLI} {olay}").split(" ||| ")
    assert beklenen in son[1] and f"Key object: {esya}" in son[1]


def test_araya_giren_tarif_son_cumleyi_atlatmaz():
    """Mars'taki fasulye fidesi (1 Ocak): kavanozun sahnesine tarif girince sıradaki son cümle hiç okunmuyordu, fide ikinci bir bitki sanılıyordu."""
    bas = "A gardener of sixty, a thin woman with white hair, wearing a green apron and brown boots. A red desert."
    son = cizilir(f"{bas} Key object: the plant, a tiny green bean plant in a glass jar. She waters the plant. ||| {bas} The jar rolls down the slope. The seedling shakes inside.").split(" ||| ")[1]
    assert "The plant in its jar rolls" in son and "The plant shakes inside." in son


def test_penceredeki_cam_kavanoz_degildir():
    bas = "A gardener of sixty, a thin woman with white hair, wearing a green apron and brown boots. A kitchen with one window on the left."
    assert "She taps the glass." in cizilir(f"{bas} Key object: the plant, a tiny green bean plant in a glass jar. She waters the plant. ||| {bas} She taps the glass.").split(" ||| ")[1]


DALGIC_NINE = "A Korean haenyeo diver of sixty-eight, a sturdy woman with deep wrinkles and silver hair, wearing a black rubber suit and black fins. A rocky shore on Jeju Island, grey sea."
DALGIC_TORUN = "the granddaughter, a shy girl of eleven with a round face, wearing a red swimsuit, a white cap and black fins."
AHTAPOT = "the octopus, a small brown octopus with long curling arms."
METRO_KEMANCISI = "A subway violinist of twenty-six, a pale man with round glasses, wearing a grey coat, black jeans and worn brown shoes. A tiled subway passage in winter."
DINLEYEN = "the boy, a boy of five with a runny nose, wearing a blue snowsuit and red mittens."
HAYVANAT = "A zoo veterinarian of forty-one, a woman with a limp and a blonde ponytail, wearing a green uniform and brown boots. A snow-covered zoo at night."
BAKICI = "the keeper, a shy man with a red beard, wearing a grey overall and black rubber boots."
ZURAFA = "the giraffe, a newborn giraffe with wet fur and long thin legs."
ISTASYON = "A train conductor's widow of seventy-two, a thin woman with a hearing aid and a grey bun, wearing a brown coat, a green scarf and black shoes. A small village station at dusk."
GAR_SEFI = "the stationmaster, a young man with a thin mustache, wearing a dark blue uniform, a red cap and black shoes."
FIRINCI_NAPOLI = "A night-shift baker of thirty-five, a big man with flour in his beard, wearing a white T-shirt, a checked apron and white clogs. A narrow bakery in Naples."
RAHIBE = "the nun, a tiny old woman with thick glasses, wearing a grey habit, a white veil and brown sandals."


@pytest.mark.parametrize("bas, yanlar, ilk, olay, beklenen, gelen", [
    (DALGIC_NINE, [DALGIC_TORUN, AHTAPOT], "The granddaughter stares at the waves. The octopus clings to a stone.", "The little swimmer takes a breath and dives.", "The granddaughter takes a breath and dives.", DALGIC_TORUN),
    (DALGIC_NINE, [DALGIC_TORUN, AHTAPOT], "The granddaughter stares at the waves. The octopus clings to a stone.", "The eight-armed creature slides into a crack.", "The octopus slides into a crack.", AHTAPOT),
    (METRO_KEMANCISI, [DINLEYEN], "The boy stops.", "The little listener takes off one red mitten.", "The boy takes off one red mitten.", DINLEYEN),
    (HAYVANAT, [BAKICI, ZURAFA], "The keeper holds the lamp. The giraffe lies on the ground.", "The long-legged baby stands.", "The giraffe stands.", ZURAFA),
    (ISTASYON, [GAR_SEFI], "The stationmaster sweeps the platform.", "The train roars past. The elderly passenger holds her scarf to her lips.", "The widow holds her scarf to her lips.", ""),
    (FIRINCI_NAPOLI, [RAHIBE], "The nun knocks on the window.", "The nun waits. The giant catches the bread in his apron.", "The baker catches the bread in his apron.", ""),
    (FIRINCI_NAPOLI, [RAHIBE], "The nun knocks on the window.", "He opens the door. The sister holds up ten fingers.", "The nun holds up ten fingers.", RAHIBE),
])
def test_kucuk_yuzucu_yasli_yolcu_ve_digerleri(bas, yanlar, ilk, olay, beklenen, gelen):
    """111. tur (1 Ocak): filmin tek çocuğu "the little swimmer", tek yaşlısı "the elderly passenger" diye anılınca tarifi kareye girmiyor, kişi sorusu düşüyordu."""
    son = _botta(bas, yanlar, ilk, olay)
    assert beklenen in son[1] and (not gelen or gelen.split(", wearing")[0].rstrip(".") in son[1])


@pytest.mark.parametrize("bas, yanlar, ilk, olay", [
    (METRO_KEMANCISI, [DINLEYEN], "The boy stops. A little listener waves from the stairs.", "The little listener takes off one mitten."),          # adsız başka bir çocuk
    (ISTASYON, [GAR_SEFI], "The stationmaster sweeps the platform.", "The little swimmer dives."),          # filmde çocuk yok
    (ISTASYON, [GAR_SEFI], "An elderly passenger gets off. The stationmaster sweeps the platform.", "The elderly passenger holds her bag."),
])
def test_baska_biri_varsa_takma_ad_kalir(bas, yanlar, ilk, olay):
    assert olay in _botta(bas, yanlar, ilk, olay)[1]


def test_uc_kisilik_karede_adsiz_kalan_ucuncudur():
    """Koreli dalgıç nine ve torunu (1 Ocak): "The novice whistles back" torundur; kahramanın adı geçmeyen sahnede söz değişmez, çünkü o da olabilir."""
    ilk = f"The granddaughter stares at the waves. The octopus clings to a stone. {UC_BUTUN}"
    son = _botta(DALGIC_NINE, [DALGIC_TORUN, AHTAPOT], ilk, f"The diver laughs. The octopus waves one arm. The novice whistles back. {UC_BUTUN}", f"The octopus hides. The beginner coughs. {UC_BUTUN}")
    assert "The granddaughter whistles back." in son[1] and DALGIC_TORUN.split(", wearing")[0] in son[1] and UC_BUTUN in son[1]
    assert "The beginner coughs." in son[2]


@pytest.mark.parametrize("bas, olay, beklenen", [
    (METRO_KEMANCISI, "The violinist plays with closed eyes.", "The violinist plays the violin with closed eyes."),
    (METRO_KEMANCISI, "He plays softly. A coin falls.", "He plays the violin softly."),
    (METRO_KEMANCISI, "A string snaps and whips his cheek.", "A string of the violin snaps"),
    (METRO_KEMANCISI, "He looks at the three strings.", "the three strings of the violin."),
    (METRO_KEMANCISI, "He plays cards with the boy.", "He plays cards with the boy."),
    (METRO_KEMANCISI, "He lifts the violin. He plays with closed eyes.", "He plays with closed eyes."),          # adı sahnede var
    (METRO_KEMANCISI.replace("violinist", "pianist"), "The pianist plays with closed eyes.", "The pianist plays the piano with closed eyes."),
    (METRO_KEMANCISI.replace("violinist", "gambler"), "He plays with closed eyes.", "He plays with closed eyes."),
])
def test_calgicinin_calgisi_yazilir(bas, olay, beklenen):
    """Metro kemancısı (1 Ocak): keman hiçbir sahnede adıyla geçmiyor, elinde ne olduğu belli değildi."""
    assert beklenen in cizilir(f"{bas} The passage is empty. ||| {bas} {olay}").split(" ||| ")[1]


@pytest.mark.parametrize("esya, ilk, olay, beklenen", [
    ("the carpet, a small blue carpet with a white peacock in the middle.", "She unrolls the carpet.", "A torch falls, and the fringe catches fire.", "the fringe of the carpet catches fire"),
    ("the carpet, a small blue carpet with a white peacock in the middle.", "She unrolls the carpet.", "She turns the rug over.", "She turns the carpet over."),
    ("the carpet, a small blue carpet with a white peacock in the middle.", "She unrolls the carpet.", "She sews a second small bird into the burnt spot.", "the burnt spot of the carpet"),
    ("the watch, a silver pocket watch with a cracked glass.", "She holds the watch to her ear.", "He grabs the silver chain and rolls onto the platform.", "the silver chain of the watch"),
])
def test_halinin_sacagi_saatin_zinciri(esya, ilk, olay, beklenen):
    son = cizilir(f"{ISTASYON} Key object: {esya} {ilk} ||| {ISTASYON} {olay}").split(" ||| ")
    assert beklenen in son[1] and f"Key object: {esya}" in son[1]


GAYDACI = "A Scottish bagpiper of sixty-three, a red-faced man with white side whiskers, wearing a green kilt, a black jacket, white socks and black shoes. A misty hill in the Highlands."
COBAN_KOPEGI = "the sheepdog, a black and white sheepdog with one blue eye."
GAYDA = "Key object: the bagpipes, old bagpipes with a green tartan bag."
SUSI_CIRAGI = "A Japanese sushi apprentice of twenty, a nervous man with a cut on his thumb, wearing a white coat, black trousers and white clogs. A tiny sushi bar in Osaka at night."
SUSI_USTASI = "the master, an old man with bushy eyebrows, wearing a grey kimono and straw sandals."
ASCI_KOLE = "A Roman slave cook of thirty, a round woman with flour on her cheeks, wearing a grey tunic and leather sandals. A kitchen in Pompeii, a hot hearth."
EFENDISI = "the master, a fat bald man with rings, wearing a white toga and red sandals."
CATI_BAHCIVANI = "A rooftop gardener of seventy-four, a tiny woman with a hump and a straw hat, wearing a flowered dress and yellow boots. A flat roof in Hong Kong between towers."
DAGITICI = "the delivery man, a tired man of thirty with dark circles under his eyes, wearing a red uniform, a helmet and black sneakers."
DOMATES = "Key object: the tomato, a huge crooked red tomato on a green stem."
KULE_COCUGU = "A clock tower guard's son of seven, a chubby boy with a runny nose, wearing a blue wool coat and black shoes. A church tower in a snowy town."
TEK_BACAKLI = "the father, a one-legged man of fifty with a grey braid, wearing a dark uniform and one black boot."
KUZGUN = "the raven, a large black raven with a silver ring on its leg."
KAMYONCU = "A Siberian truck driver of forty-seven, a heavy man with a gold tooth, wearing a brown leather jacket and felt boots. An ice road across a frozen lake."
OTOSTOPCU = "the hitchhiker, a young woman with a freckled face, wearing a yellow ski suit and white boots."
HASKI = "the husky, a grey husky with blue eyes."


@pytest.mark.parametrize("bas, yanlar, ilk, olay, beklenen, gelen", [
    (SUSI_CIRAGI, [SUSI_USTASI], "The master watches.", "The bushy eyebrows go up.", "The master's bushy eyebrows go up.", SUSI_USTASI),
    (SUSI_CIRAGI, [SUSI_USTASI], "The master watches.", "The sushi chef takes the plate out of his hand.", "The master takes the plate", SUSI_USTASI),
    (SUSI_CIRAGI, [SUSI_USTASI], "The master watches.", "The master ties the cloth on the youngster.", "on the apprentice.", SUSI_USTASI),
    (ASCI_KOLE, [EFENDISI], "The master sniffs at the pots.", "The nobleman clings to her sleeve.", "The master clings to her sleeve.", EFENDISI),
    (ASCI_KOLE, [EFENDISI], "The master sniffs at the pots.", "The cook lifts her owner into a boat.", "lifts her master into a boat.", EFENDISI),
    (CATI_BAHCIVANI, [DAGITICI], "The delivery man steps out.", "The courier holds the box over the plants.", "The delivery man holds the box", DAGITICI),
    (KULE_COCUGU, [TEK_BACAKLI, KUZGUN], "The father winds the rope. The raven sits in the window.", "The veteran pulls at the lever.", "The father pulls at the lever.", TEK_BACAKLI),
    (KULE_COCUGU, [TEK_BACAKLI, KUZGUN], "The father winds the rope. The raven sits in the window.", "The black wings beat in his face.", "The raven's black wings beat", KUZGUN),
    (KAMYONCU, [OTOSTOPCU, HASKI], "The hitchhiker raises her thumb. The husky sits in the snow.", "The blue-eyed passenger sleeps.", "The husky sleeps.", HASKI),
])
def test_parcasiyla_ya_da_isiyle_anilan(bas, yanlar, ilk, olay, beklenen, gelen):
    """112. tur (1 Ocak): yalnız kaşıyla, kanadıyla ya da öteki işiyle anılan kişi ve hayvan kareye girmiyordu."""
    son = _botta(bas, yanlar, ilk, olay)
    assert beklenen in son[1] and gelen.split(", wearing")[0].rstrip(".") in son[1]


@pytest.mark.parametrize("bas, yanlar, ilk, olay", [
    (KULE_COCUGU, [TEK_BACAKLI], "A veteran waits at the door. The father winds the rope.", "The veteran pulls at the lever."),          # başka bir gazi
    (CATI_BAHCIVANI, [DAGITICI], "The delivery man steps out. A courier waves from below.", "The courier holds the box over the plants."),
    (SUSI_CIRAGI, [SUSI_USTASI], "The master watches.", "The red wings of the lantern move."),
    (KULE_COCUGU, [TEK_BACAKLI], "The father winds the rope.", "The father coughs. The runner slaps him on the shoulder."),          # vuran çocuğun kendisidir
])
def test_parcasi_ya_da_isi_baskasininsa_soz_kalir(bas, yanlar, ilk, olay):
    assert olay in _botta(bas, yanlar, ilk, olay)[1]


def test_filmin_tek_kopegi_cinsiyle_de_anilir():
    """Gaydacının çoban köpeği (1 Ocak): "The collie chases it" cümlesinde köpek kendini kovalıyordu, kovalanan faredir."""
    son = _botta(GAYDACI, [COBAN_KOPEGI], "The sheepdog covers its ears.", "A mouse jumps out. The collie chases it around the stone.")
    assert "The sheepdog chases it around the stone." in son[1] and "one blue eye" in son[1]
    assert "the collie dog" in _botta(GAYDACI, [COBAN_KOPEGI], "The sheepdog covers its ears. A collie barks.", "He waves at the collie.")[1]


@pytest.mark.parametrize("bas, esya, ilk, olay, beklenen", [
    (GAYDACI, GAYDA, "He blows into the bagpipes.", "The instrument roars over the valley.", "The bagpipes roar over the valley."),
    (GAYDACI, GAYDA, "He blows into the bagpipes.", "He shakes the green bag.", "the green bag of the bagpipes."),
    (CATI_BAHCIVANI, DOMATES, "She ties the tomato to a stick.", "He holds a box over the big fruit.", "over the tomato."),
    (CATI_BAHCIVANI, DOMATES, "She ties the tomato to a stick.", "She weighs the red giant in her hands.", "She weighs the tomato in her hands."),
    (CATI_BAHCIVANI, DOMATES, "She ties the tomato to a stick.", "She cuts the crooked thing in half.", "She cuts the tomato in half."),
    (CATI_BAHCIVANI, "Key object: the ring, a yellow rubber diving ring.".replace("yellow", "blue"), "She throws the ring.", "She puts one hand on the blue rubber.", "one hand on the ring."),
    (SUSI_CIRAGI, "Key object: the knife, a long thin knife with a dark wooden handle.", "The apprentice draws the knife through the tuna.", "The apprentice tries again.", "tries again with the knife."),
])
def test_dev_domates_gayda_ve_halka_adiyla_yazilir(bas, esya, ilk, olay, beklenen):
    son = cizilir(f"{bas} {esya} {ilk} ||| {bas} {olay}").split(" ||| ")
    assert beklenen in son[1] and esya in son[1]


SONDAJCI = "An Antarctic ice driller of thirty-eight, a broad woman with frost in her eyebrows and a red nose, wearing an orange parka, black snow trousers and heavy black boots. A windy drilling camp on white ice, a yellow tent, a tall steel drill."
FOK = "the seal, a fat grey seal with black eyes and long whiskers."
SONDAJ_ESI = "the colleague, a skinny man of twenty-four with a blond beard, wearing a blue parka, a striped hat and white boots."
KUAFOR = "A Nigerian hairdresser of twenty-nine, a tall woman with gold hoop earrings and a shaved head, wearing a green wrap dress and orange sandals. A tiny pink salon in Lagos, one big mirror, a row of wigs."
GELIN = "the bride, a nervous woman of twenty-five with thick curly hair, wearing a white bathrobe and silver slippers."
KUAFOR_NINE = "the grandmother, a tiny woman of eighty with a walking stick, wearing a purple headscarf, a yellow dress and black shoes."
AKORTCU = "A blind piano tuner of sixty-six, a small man with a white mustache and dark glasses, wearing a grey three-piece suit, a red bow tie and polished black shoes. An empty concert hall with red seats, a black grand piano on the stage."
TEMIZLIKCI = "the cleaner, a tall woman of fifty with a mop and a ponytail, wearing a light blue apron, grey trousers and white sneakers."
DIYAPAZON = "Key object: the tuning fork, a silver steel tuning fork with a long handle."
GUCLU_KADIN = "A circus strongwoman of forty-four, a huge woman with a curled black fringe and a tattoo of an anchor, wearing a striped leotard, a leopard skirt and laced boots. A striped circus tent at night in the nineteen twenties, sawdust, strings of bulbs."
FIL_YAVRUSU = "the elephant calf, a baby elephant with a pink bow on its tail."
PALYACO = "the clown, a thin sad man with a red nose and orange wig, wearing baggy checked trousers and giant yellow shoes."
MUZE_BEKCISI = "A wax museum night guard of fifty-one, a round man with a bald spot and a big flashlight, wearing a dark blue uniform, a black tie and squeaky black shoes. A dark hall full of wax figures, velvet ropes, a fake throne."
BEKCI_TORUNU = "the granddaughter, a curious girl of six with a yellow raincoat, wearing a yellow raincoat and green rubber boots."
HIRSIZ = "the thief, a slim man in a black mask, wearing a black sweater, black trousers and grey gloves."
TOP_OYUNCUSU = "A Mayan ballplayer of twenty-four, a muscular man with jade ear plugs and a shaved forehead, wearing a leather hip guard, a red loincloth and straw sandals. A stone ball court in the jungle, a carved stone ring high on the wall."
RAKIP = "the rival, a tall man of thirty with a blue painted chest, wearing a white loincloth, knee pads and straw sandals."
KAUCUK_TOP = "Key object: the ball, a heavy black rubber ball."
FENERCI_DULU = "A lighthouse keeper's widow of seventy, a tough woman with a wind-burned face and a white braid, wearing a yellow oilskin coat, a brown skirt and black rubber boots. A rocky island in Brittany, a white lighthouse, grey waves."
SORFCU = "the surfer, a young man of nineteen with bleached hair, wearing a black wetsuit, barefoot."
DUDUK = "Key object: the whistle, a small brass whistle on a red cord."
SUSI_ROBOTU = "A Tokyo sushi robot, a small white kitchen robot with two thin arms and a round blue screen face. A tiny restaurant kitchen at night, steel counters, a red lantern in the window."
ROBOT_ASCISI = "the chef, a tired man of sixty with a towel around his head, wearing a white chef's jacket, black trousers and white clogs."
BEYAZ_KULAK = "the cat, a fat calico cat with one white ear."
GEMICI_KIZI = "A Viking shipbuilder's daughter of twelve, a freckled girl with a red braid and sawdust in her hair, wearing a green wool dress, a leather belt and brown leather shoes. A beach under cliffs in Norway, a half-built longship, smoke from a tar pit."
GEMICI = "the father, a broad man of forty-five with a forked beard, wearing a grey tunic, a leather apron and brown boots."
KOR_NINE = "the grandmother, a blind woman of seventy-eight with white eyes, wearing a black shawl, a grey dress and leather shoes."
DERICI = "A Moroccan leather dyer of thirty-three, a thin man with yellow-stained legs and a gap between his teeth, wearing a rolled-up white shirt, short grey trousers, barefoot. The round stone dye pits of Fez, colorful water, hides drying on roofs."
TURIST = "the tourist, a sunburned woman of forty with a big camera, wearing a blue sundress, a straw hat and white sneakers."
DERICI_ESEGI = "the donkey, a small grey donkey with two baskets and long ears."
GAZETECI_COCUK = "A paper boy of eleven in nineteen thirties New York, a thin boy with a gap in his teeth and a flat cap, wearing a brown vest, patched knickers and worn brown boots. A snowy street corner with a newsstand, steam from a manhole."
BOKSOR = "the boxer, a huge man of forty with a broken nose and bandaged hands, wearing a long grey coat, a black hat and black shoes."
GAZETE = "Key object: the newspaper, a folded newspaper with a photo of a boxer."
BOTANIKCI = "A botanist of fifty-eight, a plump woman with round glasses and mud on her cheek, wearing a khaki shirt, a green vest, brown trousers and hiking boots. A misty cloud forest in Ecuador, mossy trees, orchids."
REHBER = "the guide, a quiet boy of fifteen with a machete on his belt, wearing a red shirt, rolled-up jeans and rubber boots."
SINEK_KUSU = "the hummingbird, a tiny green hummingbird with a long curved beak."
MARS_POSTACISI = "A Martian colony postman of forty-eight, a bald man with a grey goatee, wearing an orange spacesuit with a clear helmet and white boots. A red desert with domes, a pale sun, a dusty road."
IKIZLER = "the twins, two identical girls of seven with brown pigtails, wearing small yellow spacesuits with clear helmets."
KOLI = "Key object: the parcel, a square brown parcel with an old Earth stamp."


@pytest.mark.parametrize("bas, yanlar, ilk, olay, beklenen, gelen", [
    (SONDAJCI, [FOK, SONDAJ_ESI], "The colleague holds the seal.", "A whiskered head pops out of the hole.", "The seal's whiskered head pops out of the hole.", FOK),
    (SONDAJCI, [FOK, SONDAJ_ESI], "The colleague holds the seal.", "The fat intruder lies down on the hose. Her workmate pulls at a flipper.", "The seal lies down on the hose. The colleague pulls at a flipper.", FOK),
    (SONDAJCI, [FOK, SONDAJ_ESI], "The colleague holds the seal.", "The driller lies down next to the seal. The young scientist shrugs.", "The colleague shrugs.", SONDAJ_ESI),
    (KUAFOR, [GELIN, KUAFOR_NINE], "The bride sits. The grandmother sleeps.", "The bride-to-be screams. Gran hums a song.", "The bride screams. The grandmother hums a song.", KUAFOR_NINE),
    (KUAFOR, [GELIN, KUAFOR_NINE], "The bride sits. The grandmother sleeps.", "The tiny matriarch winks. The hair artist leans on the wall.", "The grandmother winks. The hairdresser leans on the wall.", KUAFOR_NINE),
    (AKORTCU, [TEMIZLIKCI], "The cleaner stops her mop.", "The cleaning lady sits down and plays one chord.", "The cleaner sits down and plays one chord on the piano.", TEMIZLIKCI),
    (GUCLU_KADIN, [FIL_YAVRUSU, PALYACO], "The clown counts. The elephant calf waits.", "The little runaway gets stuck. The joker waves. The giantess laughs.", "The strongwoman laughs.", PALYACO),
    (GUCLU_KADIN, [FIL_YAVRUSU, PALYACO], "The clown counts. The elephant calf waits.", "The trunk sets the bow down. The clown claps.", "The elephant calf's trunk sets the bow down.", FIL_YAVRUSU),
    (MUZE_BEKCISI, [BEKCI_TORUNU, HIRSIZ], "The thief stands still. The granddaughter waits.", "The small detective tickles the burglar. The night watchman writes.", "The granddaughter tickles the thief. The guard writes.", HIRSIZ),
    (TOP_OYUNCUSU, [RAKIP], "The rival slides over the dust.", "The snake crawls away. The winner hands the ball to his opponent.", "The ballplayer hands the ball to the rival.", RAKIP),
    (TOP_OYUNCUSU, [RAKIP], "The rival slides over the dust.", "Both athletes run after it.", "They run after it.", RAKIP),
    (FENERCI_DULU, [SORFCU], "The surfer waves.", "The surfer coughs. The islander slaps her knee.", "The widow slaps her knee.", SORFCU),
    (SUSI_ROBOTU, [ROBOT_ASCISI, BEYAZ_KULAK], "The chef sleeps. The cat waits.", "The master ties his own towel around the round head. The little helper's screen turns pink.", "The chef ties his own towel", ROBOT_ASCISI),
    (GEMICI_KIZI, [GEMICI, KOR_NINE], "The father hammers. The grandmother listens.", "Granny feels the broken dragon. The young carver's eyes grow wide.", "The grandmother feels the broken dragon. The girl's eyes grow wide.", KOR_NINE),
    (DERICI, [TURIST, DERICI_ESEGI], "The tourist waits. The donkey waits.", "The tourist leans over too far. The worker drops the hide.", "The dyer drops the hide.", TURIST),
    (DERICI, [TURIST, DERICI_ESEGI], "The tourist waits. The donkey waits.", "The tourist puts on the hat. The yellow-legged man bends over with laughter.", "The dyer bends over with laughter.", TURIST),
    (GAZETECI_COCUK, [BOKSOR], "The boxer walks past.", "The boxer looks at his own face. The newsboy lifts both fists.", "The boy lifts both fists.", BOKSOR),
    (GAZETECI_COCUK, [BOKSOR], "The boxer walks past.", "The winner puts his flat cap on the fighter's chest.", "The boy puts his flat cap on the boxer's chest.", BOKSOR),
    (BOTANIKCI, [REHBER, SINEK_KUSU], "The guide cuts a branch. The hummingbird waits.", "The muddy scientist slides down the slope on her back. The green jewel lands on the fern.", "The botanist slides down the slope on her back. The hummingbird", SINEK_KUSU),
    (MARS_POSTACISI, [IKIZLER], "The twins press their helmets against the window.", "The sisters hop around him.", "The twins hop around him.", IKIZLER),
    (MARS_POSTACISI, [IKIZLER], "The twins press their helmets against the window.", "The girls float the duck on a bowl. The mail carrier kneels beside them.", "The twins float the duck on a bowl. The postman kneels beside them.", IKIZLER),
])
def test_sahnede_kalan_kisi_ve_cift_adiyla_yazilir(bas, yanlar, ilk, olay, beklenen, gelen):
    """113 ve 114. tur (1 Ocak): "The worker", "The winner", "The sisters" gibi kimin olduğu yazılmayan söz, cinsiyeti, yaşı ve işi uyan tek kişinindir; o kişi karede yoktu ya da yabancı sayılıyordu."""
    son = _botta(bas, yanlar, ilk, olay)
    assert beklenen in son[1]
    assert not gelen or gelen.split(", wearing")[0].rstrip(".") in son[1]


@pytest.mark.parametrize("bas, yanlar, ilk, olay", [
    (TOP_OYUNCUSU, [RAKIP], "The rival slides over the dust.", "The champion lies in the grass."),          # ikisi de olabilir
    (DERICI, [TURIST, DERICI_ESEGI], "The tourist waits. A worker carries a hide.", "The worker drops the hide."),          # başka bir işçi var
    (GAZETECI_COCUK, [BOKSOR], "The boxer walks past.", "The boxer waits. The policeman blows a whistle."),
    (MARS_POSTACISI, [IKIZLER], "The twins wave. Other children cheer.", "The children run away."),
    (GUCLU_KADIN, [PALYACO], "The clown opens a trunk.", "The trunk slides down the ramp."),          # sandık
    (SONDAJCI, [FOK, SONDAJ_ESI], "The colleague holds the seal.", "The little digger squeaks."),
])
def test_iki_kisiye_uyan_ya_da_ayri_olan_soz_kalir(bas, yanlar, ilk, olay):
    assert olay in _botta(bas, yanlar, ilk, olay)[1]


@pytest.mark.parametrize("bas, esya, ilk, olay, beklenen", [
    (TOP_OYUNCUSU, KAUCUK_TOP, "He bounces the ball.", "The black sphere hits the ring.", "The ball hits the ring."),
    (TOP_OYUNCUSU, KAUCUK_TOP, "He bounces the ball.", "A snake lies curled around the rubber.", "curled around the ball."),
    (FENERCI_DULU, DUDUK, "She blows the whistle.", "She throws him the red cord.", "the red cord of the whistle."),
    (AKORTCU, DIYAPAZON, "He strikes the tuning fork on his knee.", "He puts the humming steel against her wrist.", "He puts the tuning fork against her wrist."),
])
def test_top_duduk_ve_diyapazon_adiyla_yazilir(bas, esya, ilk, olay, beklenen):
    son = cizilir(f"{bas} {esya} {ilk} ||| {bas} {olay}").split(" ||| ")
    assert beklenen in son[1] and esya in son[1]


def test_golf_pantolonu_giyen_cocuga_ikinci_pantolon_yazilmaz():
    """Gazeteci çocuk (1 Ocak): "patched knickers" yazan tarife iki kez "plain dark grey trousers" ekleniyordu."""
    son = _botta(GAZETECI_COCUK, [BOKSOR], "The boxer walks past.", "The boy waves.")
    assert "patched knickers" in son[0] and "dark grey trousers" not in son[0].split("Second character:")[0]


@pytest.mark.parametrize("olay, kizin, dedenin", [
    ("The grandfather helps her out of the coat.", ["coat"], []),
    ("The eagle plucks the hat from her head.", ["hat"], []),
    ("The grandfather carries the coat over his arm.", [], ["coat"]),          # iki montlu kişi: kolundaki kendisininkidir
    ("She opens her coat and smiles.", [], []),
    ("She lets her hat slip low over her eyes.", [], []),
])
def test_baska_sozle_cikan_mont_ve_sapka(olay, kizin, dedenin):
    """"helps her out of the coat" (1 Ocak): giysi sahnede çıkıyor, o sahnenin kendi tarifi onu giyili sayıyordu."""
    kiz = "A girl of nine with red braids, wearing a yellow coat, a straw hat, blue jeans and red boots."
    dede = "the grandfather, a man of seventy with a grey beard, wearing a brown coat, black trousers and black shoes."
    assert k.cikardigi(kiz, dede, olay) == kizin and k.cikardigi(dede, kiz, olay) == dedenin


MADENCI = "A coal miner of forty-six, a stocky man with a black mustache and coal dust on his cheeks, wearing a scuffed yellow miner's hard hat with a small round lamp on its front, blue overalls and heavy black boots. A narrow coal mine tunnel in Zonguldak, wooden props, a rail cart."
KANARYA = "the canary, a small yellow canary with one grey feather."
ACEMI_MADENCI = "the trainee, a lanky youth of nineteen with a long neck, wearing a white hard hat, grey overalls and black boots."
MOTORLU_KURYE = "A motorcycle courier of twenty-seven, a woman with a short black bob and a scar on her chin, wearing a red leather jacket, black trousers and black boots. A long bridge in Istanbul at dawn, seagulls, a stopped line of cars."
EKMEKCI_DEDE = "the baker, an elderly man with a white mustache and flour on his forearms, wearing a white shirt, a striped apron and brown shoes."
MUHURLU_ZARF = "Key object: the envelope, a thick brown envelope with a red wax seal."
DOLAPTAKI_ABLA = "A girl of eight with two thin brown braids and a missing tooth, wearing a white nightgown with blue stars and grey slippers. A dark bedroom with an old oak wardrobe, a small bed, a moonlit window."
DOLAPTAKI_KARDES = "the brother, a boy of four with a round face and messy brown hair, wearing green pajamas, barefoot."
EMEKLI_ITFAIYECI = "A retired firefighter of seventy-one, a tall thin man with burn scars on one hand and white hair, wearing a grey cardigan, brown trousers and plaid slippers. A small kitchen with a wood stove, a table for two, a window over a snowy garden."
KOMSU_KIZI = "the neighbor, a girl of ten with curly red hair and glasses, wearing a yellow raincoat and blue rubber boots."
KARA_YAVRU = "the kitten, a tiny black kitten with white paws and green eyes."
CAMCI = "A Roman glassblower of thirty-nine, a bald man with strong arms and a burned apron, wearing a brown tunic, a leather apron and sandals. A hot glass workshop in ancient Sidon, a round furnace, shelves of green bottles."
TUCCAR_KADIN = "the merchant, a tall woman of forty-five with gold bracelets, wearing a white stola, a purple cloak and white sandals."
MARATONCU_KENYALI = "A Kenyan marathon runner of thirty-one, a slim woman with very short hair and a beaded bracelet, wearing a green running vest, black shorts and orange running shoes. A dusty red road in the highlands, acacia trees, a wooden finish arch."
ANTRENOR = "the coach, a small man of sixty-five with a whistle and a limp, wearing a blue tracksuit, a white cap and white sneakers."
DANA = "the calf, a brown calf with a white spot on its forehead."
FENER_USTASI_DULU = "A Japanese lantern maker's widow of sixty-eight, a small woman with a silver bun and ink on her fingertips, wearing a dark blue kimono, a white apron and wooden sandals. A narrow workshop in Kyoto, bamboo strips, rows of paper lanterns."
TANUKI = "the tanuki, a fat brown tanuki with black rings around its eyes."
GENC_RAHIP = "the monk, a young man with a shaved head, wearing orange robes and straw sandals."
FERIBOT_KAPTANI = "A Norwegian ferry captain of fifty-nine, a broad woman with grey curls and a pipe, wearing a navy blue coat with brass buttons, grey trousers and black boots. The deck of a small car ferry in a fjord, steep green walls, low clouds."
KECI_KIRIK_BOYNUZ = "the goat, a white goat with one broken horn and a brass bell."
MICO = "the deckhand, a muscular man of twenty-eight with a red beard, wearing an orange raincoat, yellow trousers and green boots."
DAGLI_TORUN = "A Georgian shepherd's grandson of ten, a skinny boy with sunburned ears and a front tooth missing, wearing a grey felt cloak, brown trousers and worn leather boots. A green mountain pass in the Caucasus, a stone hut, patches of snow."
YABAN_DOMUZU = "the hog, a huge brown hog with a torn ear and muddy legs."
DAGLI_DEDE = "the grandfather, a bent man of eighty with a white beard and a crooked stick, wearing a black sheepskin hat, a brown coat and felt boots."
TERZI_SANGHAY = "A Shanghai tailor of sixty-two, a neat man with a tape measure around his neck and round glasses, wearing a grey vest, a white shirt, black trousers and black cloth shoes. A narrow tailor shop in nineteen thirties Shanghai, rolls of silk, a big mirror, a lamp."
SARKICI_KADIN = "the singer, a tall woman of thirty with waved black hair and red lips, wearing a plain grey coat and black heels."
AY_ASTRONOTU = "An astronaut of thirty-six, a woman with short blonde hair and a freckled nose, wearing a white spacesuit with a clear helmet. A grey moon crater under a black sky, a small lander, footprints."
GEZICI = "the rover, a small six-wheeled robot rover with a camera neck and one bent antenna."
SAMBA_DAVULCUSU = "A Brazilian samba drummer of twenty-three, a muscular man with a gold chain and a shaved stripe in his eyebrow, wearing a yellow shirt, white trousers and white shoes. A steep street in Rio at night, colored lights, balconies."
SAMBA_NINESI = "the grandmother, a round woman of seventy-four with a flower in her white hair, wearing a blue dress and gold sandals."
TUYLU_BEBEK = "the toddler, a chubby girl of two with two tiny ponytails, wearing a green feather costume, barefoot."
FENER_BOYACISI = "A Scottish lighthouse painter of forty-one, a wiry man with paint in his ginger beard and a wool cap, wearing a stained white overall and brown boots. A white lighthouse on a cliff, a rope swing seat, a rough sea."
PUFIN = "the puffin, a small black and white puffin with an orange beak."
GENIS_FIRCA = "Key object: the brush, a wide paintbrush with a red wooden handle."
GOKBILIMCI_KIZI = "A Persian astronomer's daughter of thirteen, a serious girl with thick eyebrows and ink on her sleeve, wearing a dark green robe, a white headscarf and yellow slippers. A round stone observatory in Samarkand at night, brass rings, a stair to the roof."
GOKBILIMCI = "the astronomer, a tall man of fifty with a black beard and tired eyes, wearing a blue robe, a white turban and brown slippers."
USTURLAP = "Key object: the astrolabe, a round brass astrolabe with fine engraved rings."
BATAKLIK_REHBERI = "A Louisiana swamp guide of fifty-five, a big woman with a grey braid and a tattooed forearm, wearing a green shirt, rubber waders and a straw hat. A foggy swamp with cypress trees, a flat wooden boat, hanging moss."
TIMSAH_TEK_GOZ = "the alligator, a long dark green alligator with one white eye."
BATAKLIK_FOTOGRAFCISI = "the photographer, a thin man of thirty with a mustache and a big camera, wearing a white shirt, beige shorts and clean white sneakers."


@pytest.mark.parametrize("bas, yanlar, ilk, olay, beklenen, gelen", [
    (MADENCI, [KANARYA, ACEMI_MADENCI], "The canary sings. The trainee eats.", "The old hand raises his fist. The little songster swings upside down.", "The miner raises his fist. The canary swings upside down.", KANARYA),
    (MADENCI, [KANARYA, ACEMI_MADENCI], "The miner hangs the birdcage on a prop. The canary sings. The trainee eats.", "The miner grabs the cage.", "grabs the cage with the canary inside.", KANARYA),
    (DOLAPTAKI_ABLA, [DOLAPTAKI_KARDES], "The brother sneezes.", "The tiny thief gives his sister the last cookie.", "The brother gives his sister the last cookie.", DOLAPTAKI_KARDES),
    (EMEKLI_ITFAIYECI, [KOMSU_KIZI, KARA_YAVRU], "The neighbor knocks. The kitten waits.", "The fluffy ball jumps onto the tablecloth. The neighbor laughs.", "The kitten jumps onto the tablecloth.", KARA_YAVRU),
    (EMEKLI_ITFAIYECI, [KOMSU_KIZI, KARA_YAVRU], "The neighbor knocks. The kitten waits.", "The kitten falls asleep inside his slipper. The schoolgirl giggles.", "The neighbor giggles.", KOMSU_KIZI),
    (CAMCI, [TUCCAR_KADIN], "The merchant counts coins.", "The glassblower closes his eyes. The buyer hides her hand under the cloak.", "The merchant hides her hand under the cloak.", TUCCAR_KADIN),
    (CAMCI, [TUCCAR_KADIN], "The merchant counts coins.", "The noblewoman puts all the coins on the slab.", "The merchant puts all the coins on the slab.", TUCCAR_KADIN),
    (MARATONCU_KENYALI, [ANTRENOR, DANA], "The coach holds up a stopwatch. The calf waits.", "The little racer stops and licks her face. Her trainer hobbles closer.", "The calf stops and licks her face. The coach hobbles closer.", ANTRENOR),
    (MARATONCU_KENYALI, [ANTRENOR, DANA], "The coach holds up a stopwatch. The calf waits.", "The champion walks through the arch. The coach laughs. The four-legged winner eats the ribbon.", "The runner walks through the arch. The coach laughs. The calf eats the ribbon.", DANA),
    (FENER_USTASI_DULU, [TANUKI, GENC_RAHIP], "The monk waits. The tanuki sniffs.", "The raccoon dog runs away. The barefoot novice runs after it.", "The tanuki runs away. The monk runs after it.", TANUKI),
    (FENER_USTASI_DULU, [TANUKI, GENC_RAHIP], "The monk waits. The tanuki sniffs.", "The monk waits. The elderly lantern maker laughs until she must sit down.", "The widow laughs until she must sit down.", ""),
    (FENER_USTASI_DULU, [TANUKI, GENC_RAHIP], "The monk waits. The tanuki sniffs.", "The masked bandit puts its paw into the pot. The cleric bows to it.", "The tanuki puts its paw into the pot. The monk bows to it.", GENC_RAHIP),
    (FERIBOT_KAPTANI, [KECI_KIRIK_BOYNUZ, MICO], "The deckhand coils a rope. The goat stands still.", "The stubborn climber chews on the rope of the lifeboat.", "The goat chews on the rope of the lifeboat.", KECI_KIRIK_BOYNUZ),
    (DAGLI_TORUN, [YABAN_DOMUZU, DAGLI_DEDE], "The hog waits. The grandfather dozes in front of the hut.", "The hog gallops after the apples. The sleeper opens one eye.", "The grandfather opens one eye.", DAGLI_DEDE),
    (TERZI_SANGHAY, [SARKICI_KADIN], "The singer shakes her umbrella.", "The songstress covers her mouth.", "The singer covers her mouth.", SARKICI_KADIN),
    (AY_ASTRONOTU, [GEZICI], "The rover lifts its camera neck.", "The little machine rolls closer and bumps the glass. The space traveler catches the plant.", "The rover rolls closer and bumps the glass. The astronaut catches the plant.", GEZICI),
    (FENER_BOYACISI, [PUFIN], "The puffin lands on the rope.", "The orange-beaked bird flies off. The ginger man reaches after it.", "The puffin flies off. The painter reaches after it.", PUFIN),
    (GOKBILIMCI_KIZI, [GOKBILIMCI], "The astronomer writes numbers.", "Her father shakes his head. The young stargazer climbs the stairs.", "The astronomer shakes his head. The girl climbs the stairs.", GOKBILIMCI),
    (BATAKLIK_REHBERI, [TIMSAH_TEK_GOZ, BATAKLIK_FOTOGRAFCISI], "The photographer leans over. The alligator floats.", "The alligator opens its jaws. The photographer screams. The swamp woman raises the pole.", "The guide raises the pole.", BATAKLIK_FOTOGRAFCISI),
])
def test_onbesinci_ve_onaltinci_yuz_turun_sozleri(bas, yanlar, ilk, olay, beklenen, gelen):
    """115 ve 116. tur (1 Ocak): on altı filmde adı yerine başka sözle anılan kişi, hayvan ve robot; çoğu karede yoktu."""
    son = _botta(bas, yanlar, ilk, olay)
    assert beklenen in son[1]
    assert not gelen or gelen.split(", wearing")[0].rstrip(".") in son[1]


def test_eli_olan_kahramandir_kalan_konuktur():
    """"The old hero catches it with his scarred hand" (emekli itfaiyeci ve yavru kedi, 1 Ocak): kedi yakalıyordu. "The pale visitor sits down in the boat" (bataklık): kalan kişi fotoğrafçıdır."""
    olay = f"The fluffy ball slides toward the stove. The old hero catches it with his scarred hand. The neighbor covers her eyes. {UCLU_KADRAJ}"
    assert "The firefighter catches it with his scarred hand." in _botta(EMEKLI_ITFAIYECI, [KOMSU_KIZI, KARA_YAVRU], f"The neighbor knocks. The kitten waits. {UCLU_KADRAJ}", olay)[1]
    olay = f"The guide taps the water. The alligator dives. The pale visitor sits down in the boat. {UCLU_KADRAJ}"
    assert "The photographer sits down in the boat." in _botta(BATAKLIK_REHBERI, [TIMSAH_TEK_GOZ, BATAKLIK_FOTOGRAFCISI], f"The photographer leans over. The alligator floats. {UCLU_KADRAJ}", olay)[1]


@pytest.mark.parametrize("bas, yanlar, ilk, olay", [
    (MADENCI, [KANARYA, ACEMI_MADENCI], "The birdcage hangs on a prop. The canary flies out of the cage.", "The miner grabs the cage."),          # kuş kafeste değil
    (MADENCI, [KANARYA, ACEMI_MADENCI], "The birdcage hangs on a prop. The canary sings.", "The miner lifts the empty cage."),
    (CAMCI, [TUCCAR_KADIN], "The merchant counts coins. Another buyer waits.", "The buyer hides her hand."),
    (DALGIC_NINE, [DALGIC_TORUN], "The granddaughter waves.", "The granddaughter waves. The beginner coughs."),          # 68 yaşındaki usta acemi değildir
])
def test_kafes_bossa_ve_baska_alici_varsa_soz_kalir(bas, yanlar, ilk, olay):
    assert olay in _botta(bas, yanlar, ilk, olay)[1]


@pytest.mark.parametrize("bas, esya, ilk, olay, beklenen", [
    (MOTORLU_KURYE, MUHURLU_ZARF, "The envelope sticks out of her jacket.", "The wax seal breaks.", "The wax seal of the envelope breaks."),
    (FENER_BOYACISI, GENIS_FIRCA, "He dips the brush.", "He drops the red handle on a ledge.", "the red handle of the brush on a ledge."),
    (GOKBILIMCI_KIZI, USTURLAP, "She turns the astrolabe.", "She holds the brass disc against the sky.", "She holds the astrolabe against the sky."),
])
def test_muhur_sap_ve_disk_esyasiyla_yazilir(bas, esya, ilk, olay, beklenen):
    son = cizilir(f"{bas} {esya} {ilk} ||| {bas} {olay}").split(" ||| ")
    assert beklenen in son[1] and esya in son[1]


@pytest.mark.parametrize("tur", ["tanuki", "wigeon", "peccary", "caiman", "muntjac", "nightjar", "nutria", "tahr"])
def test_yeni_turler_hayvan_sayilir(tur):
    """"the tanuki, a fat brown tanuki" (1 Ocak): hayvan sayılmıyor, üç kişilik karede kişi sorusu düşüyordu."""
    assert k.canli_hayvan(f"the {tur}, a small {tur} with dark eyes.")


@pytest.mark.parametrize("bas, yanlar, ilk, olay, beklenen", [
    (MADENCI, [KANARYA, ACEMI_MADENCI], "The canary sings. The trainee eats.", "The canary hops onto the collier's finger.", "The canary hops onto the miner's finger."),
    (MOTORLU_KURYE, [EKMEKCI_DEDE], "The baker waves.", "The biker takes off her helmet and crouches beside him.", "The courier takes off her helmet"),
    (DAGLI_TORUN, [YABAN_DOMUZU, DAGLI_DEDE], "The hog waits. The grandfather waves.", "The torn-eared pig eats from the boy's hand.", "The hog eats from the boy's hand."),
    (SAMBA_DAVULCUSU, [SAMBA_NINESI, TUYLU_BEBEK], "The grandmother claps. The toddler shakes her feathers.", "The percussionist lifts the small samba queen onto his shoulders. Granny dances.", "The drummer lifts the toddler onto his shoulders. The grandmother dances."),
])
def test_isinin_ve_turunun_oteki_adi(bas, yanlar, ilk, olay, beklenen):
    """"the collier", "the biker", "the percussionist", "the torn-eared pig" (1 Ocak): eş anlamlısı sahnede ikinci bir kişi ya da hayvan sanılıyordu."""
    assert beklenen in k.yerlere_ayir(_botta(bas, yanlar, ilk, olay))[2][1]


UCURTMACI_OGLU = "An Ottoman kite maker's son of eleven, a thin boy with a shaved head and big dark eyes, wearing a cream linen shirt, a red sash, blue baggy trousers and brown leather slippers. A rooftop terrace in old Istanbul at dusk, tiled roofs, the sea behind."
YENICERI = "the janissary, a broad man of forty with a long black mustache and a scar on his cheek, wearing a red coat, a tall white felt hat and yellow boots."
TAKLACI_GUVERCIN = "the pigeon, a plump white pigeon with feathered feet and a pink beak."
TANDIRCI_NINE = "A Turkish grandmother of sixty-nine, a small woman with silver braids and deep smile lines, wearing a flowered headscarf, a purple knitted vest, a long brown skirt and black rubber shoes. A stone village kitchen with a copper tray, a window, strings of dried peppers."
TANDIR_TORUNU = "the granddaughter, a girl of seven with two brown pigtails and a missing tooth, wearing a yellow sweater, blue trousers and white socks."
COL_YARISCISI = "A motorcycle racer of thirty, a woman with a short red ponytail and a bandaged wrist, wearing a white racing suit with blue stripes, black gloves and white boots. A desert road at noon, a closed gas station, shimmering heat."
COL_TAMIRCISI = "the mechanic, a lanky man of fifty-five with grey stubble and an eye patch, wearing an oily green overall and brown work boots."
COL_TILKISI = "the fox, a small sandy desert fox with huge ears."
HITIT_TASCISI = "A Hittite stone carver of thirty-five, a muscular man with a braided beard and stone dust in his hair, wearing a sleeveless brown tunic, a leather apron and rope sandals. A quarry near Hattusa in the morning, half-carved lions, wooden sledges."
HITIT_KRALICESI = "the queen, a proud woman of forty-five with a long black braid, wearing a deep red robe, a gold headband and gold sandals."
TUNC_KESKI = "Key object: the chisel, a short bronze chisel with a wooden grip."
HAENYEO = "A Korean haenyeo diver of sixty-four, a sturdy woman with tanned wrinkled cheeks and short grey hair, wearing a black rubber wetsuit, a round diving mask on her forehead and grey flippers. A rocky shore on Jeju island, black lava stones, grey waves."
TAKIMLI_OGUL = "the son, a tall man of thirty-three with a neat haircut, wearing a dark blue business suit, a white shirt and black leather shoes."
DENIZKULAGI = "Key object: the shell, a big abalone shell with a rainbow inside."
POMPEI_KOLESI = "A Roman baker's slave of sixteen, a skinny boy with curly brown hair and flour on his nose, wearing a short grey tunic, a rope belt and bare feet. A bakery in Pompeii at night, round ovens, a stone mill, oil lamps."
DEGIRMEN_ESEGI = "the donkey, an old grey donkey with a white nose and a leather harness."
POMPEI_FIRINCISI = "the baker, a bald heavy man of fifty with a gold ring, wearing a white tunic, a brown belt and leather sandals."
FENERCI_IKIZ = "A Norwegian lighthouse girl of twelve, a girl with a thick blonde braid and a chapped red nose, wearing a yellow raincoat, a grey wool hat and green rubber boots. A small lighthouse room in a storm at night, a big lamp, round windows."
IKIZ_KARDES = "the twin brother, a boy of twelve with a blonde bowl cut and round glasses, wearing a blue raincoat and green rubber boots."
PIRINC_AYNA = "Key object: the mirror, a round brass mirror with a dent."
KARTALCI_DULU = "A Mongolian eagle hunter's widow of fifty-eight, a weathered woman with narrow eyes and two long grey braids, wearing a fur-lined blue coat, a fox fur hat and heavy brown boots. A snowy steppe at dawn, a round felt tent, distant mountains."
BOZKIR_KARTALI = "the eagle, a large golden eagle with a red leather hood."
KARTALCI_YEGENI = "the nephew, a young man of twenty-two with a wispy mustache, wearing a green coat, a leather belt and black boots."
GECE_HEMSIRESI = "A night nurse of thirty-four, a woman with a messy brown bun and tired green eyes, wearing light blue scrubs, a white cardigan and white sneakers. A quiet hospital corridor at night, pale walls, a window with rain."
HASTA_DEDE = "the old patient, a bony man of eighty with a white stubble and a plaster on his forehead, wearing a striped hospital gown and grey slippers."
VIKING_USTA = "A Viking shipbuilder of forty-four, a huge man with a red braided beard and a burned forearm, wearing a brown leather tunic, grey wool trousers and fur boots. A Norwegian fjord in spring, a half-built longship on logs, wood smoke."
VIKING_KIZI = "the daughter, a girl of eight with two red braids and a wooden sword, wearing a green wool dress and brown fur boots."
GEMI_KUZGUNU = "the raven, a big black raven with one white feather."
SOKAK_KEMANCISI = "A street violinist of nineteen, a slim young man with curly black hair and a nose ring, wearing a long grey coat, a red scarf and worn black boots. A snowy square in Prague in the evening, street lamps, a closed fountain."
KADIFE_SAPKALI_NINE = "the grandmother, a tiny woman of eighty-one with a hunched back and a blue velvet hat, wearing a black coat and brown boots."
KUTUPHANECI_ROBOT = "A robot librarian, a tall thin copper robot with round glass eyes and a brass bow tie. A huge old library at night, ladders, green lamps, high shelves."
KITAP_FARESI = "the mouse, a small brown mouse with a torn ear."
PATATESCI_KADIN = "A Peruvian potato farmer of fifty-two, a sturdy woman with sunburned cheeks and a long black braid, wearing a red wool skirt, a striped shawl, a brown felt hat and sandals. A steep field in the Andes in the morning, stone terraces, clouds below."
PUSKULLU_LAMA = "the llama, a tall white llama with red tassels on its ears."
COBAN_MUHENDIS = "the engineer, a pale man of thirty with a blond ponytail, wearing a yellow rain jacket, blue jeans and hiking boots."
JAPON_KONDUKTOR = "A Japanese train conductor of forty-eight, a stiff man with a thin mustache and white gloves, wearing a dark blue uniform, a flat cap and black shoes. A small country station in autumn, one platform, red maple trees."
GEC_KALAN_OGRENCI = "the schoolgirl, a girl of fifteen with a short black bob and a broken umbrella, wearing a navy sailor uniform, white socks and brown loafers."
MEZAR_RESSAMI = "An Egyptian tomb painter of twenty-seven, a slender man with shaved head and black eye paint, wearing a white linen kilt, a bead collar and reed sandals. A narrow tomb chamber, painted walls, oil lamps, steps to the light."
MISIR_MUFETTISI = "the inspector, a fat man of fifty with a gold armband and a shaved chin, wearing a long white robe and gold sandals."
MAVI_TASMALI_KEDI = "the cat, a slim sand-colored cat with a blue collar."
HAMILENIN_KOCASI = "A pregnant firefighter's husband of thirty-one, a round-faced man with a ginger beard and a dish towel on his shoulder, wearing a green checked shirt, blue jeans and grey socks. A small kitchen on a rainy evening, a stove, a round table, a window."
ITFAIYECI_ESI = "the wife, a tall woman of thirty with a big pregnant belly and short dark hair, wearing a navy fire department sweatshirt, black leggings and white socks."


@pytest.mark.parametrize("bas, yanlar, ilk, olay, beklenen, gelen", [
    (UCURTMACI_OGLU, [YENICERI, TAKLACI_GUVERCIN], "The janissary climbs over the wall. The pigeon flaps its wings.", "The janissary waits. The plump courier eats grain from his palm.", "The pigeon eats grain from his palm.", TAKLACI_GUVERCIN),
    (UCURTMACI_OGLU, [YENICERI, TAKLACI_GUVERCIN], "The janissary climbs over the wall. The pigeon flaps its wings.", "The janissary wipes his eyes. The kite maker's son leans on his shoulder.", "The boy leans on his shoulder.", YENICERI),
    (TANDIRCI_NINE, [TANDIR_TORUNU], "The granddaughter pokes a finger into the dough.", "The pigtailed helper breaks off a petal.", "The granddaughter breaks off a petal.", TANDIR_TORUNU),
    (COL_YARISCISI, [COL_TAMIRCISI, COL_TILKISI], "The mechanic chews a straw. The fox peeks around the pump.", "The fox runs. The rider throws her glove after it.", "The racer throws her glove after it.", COL_TILKISI),
    (COL_YARISCISI, [COL_TAMIRCISI, COL_TILKISI], "The mechanic chews a straw. The fox peeks around the pump.", "The mechanic salutes. The little saboteur chews the bread.", "The fox chews the bread.", COL_TILKISI),
    (HAENYEO, [TAKIMLI_OGUL], "The son holds his phone.", "The office worker takes off his wet shoes. The old diver smiles.", "The son takes off his wet shoes.", TAKIMLI_OGUL),
    (POMPEI_KOLESI, [DEGIRMEN_ESEGI, POMPEI_FIRINCISI], "The donkey walks around the mill. The baker counts coins.", "The long-eared worker stops and lifts its white nose. The baker shouts.", "The donkey stops and lifts its white nose.", DEGIRMEN_ESEGI),
    (POMPEI_KOLESI, [DEGIRMEN_ESEGI, POMPEI_FIRINCISI], "The donkey walks around the mill. The baker counts coins.", "The master lowers the stick. The old grey pulls toward the door.", "The baker lowers the stick. The donkey pulls toward the door.", POMPEI_FIRINCISI),
    (POMPEI_KOLESI, [DEGIRMEN_ESEGI, POMPEI_FIRINCISI], "The donkey walks around the mill. The baker counts coins.", "The donkey waits. The ringed hand pats the white nose.", "The baker's ringed hand pats the white nose.", POMPEI_FIRINCISI),
    (FENERCI_IKIZ, [IKIZ_KARDES], "The twin brother reads the logbook.", "The bespectacled twin lights a candle.", "The twin brother lights a candle.", IKIZ_KARDES),
    (FENERCI_IKIZ, [IKIZ_KARDES], "The twin brother reads the logbook.", "The siblings slide down the wall.", "The girl and the twin brother slide down the wall.", IKIZ_KARDES),
    (KARTALCI_DULU, [BOZKIR_KARTALI, KARTALCI_YEGENI], "The eagle shifts on the perch. The nephew stamps his feet.", "The young hunter pulls off the red hood. The eagle strikes with its wing.", "The nephew pulls off the eagle's red hood.", KARTALCI_YEGENI),
    (KARTALCI_DULU, [BOZKIR_KARTALI, KARTALCI_YEGENI], "The eagle shifts on the perch. The nephew stamps his feet.", "The golden hunter circles high above the tent. The apprentice covers his head.", "The eagle circles high above the tent. The nephew covers his head.", BOZKIR_KARTALI),
    (KARTALCI_DULU, [BOZKIR_KARTALI, KARTALCI_YEGENI], "The eagle shifts on the perch. The nephew stamps his feet.", "The nephew waits. The winged queen folds her wings.", "The eagle folds her wings.", BOZKIR_KARTALI),
    (VIKING_USTA, [VIKING_KIZI, GEMI_KUZGUNU], "The daughter waves her wooden sword. The raven hops along the rail.", "The raven waits. His child slides down into his arms.", "The daughter slides down into his arms.", VIKING_KIZI),
    (SOKAK_KEMANCISI, [KADIFE_SAPKALI_NINE], "The grandmother shuffles past the fountain.", "The violinist plays again. The tiny dancer turns slowly in the snow.", "The grandmother turns slowly in the snow.", KADIFE_SAPKALI_NINE),
    (KUTUPHANECI_ROBOT, [KITAP_FARESI], "The mouse sits on the desk.", "The robot lifts the tiny reader by its tail.", "The robot lifts the mouse by its tail.", KITAP_FARESI),
    (KUTUPHANECI_ROBOT, [KITAP_FARESI], "The mouse sits on the desk.", "The tall machine draws the moon. His small guest falls asleep on the book.", "The robot draws the moon. The mouse falls asleep on the book.", KITAP_FARESI),
    (PATATESCI_KADIN, [PUSKULLU_LAMA, COBAN_MUHENDIS], "The llama carries two sacks. The engineer frowns.", "The engineer kneels. The tasseled ears turn toward him.", "The llama's tasseled ears turn toward him.", PUSKULLU_LAMA),
    (MEZAR_RESSAMI, [MISIR_MUFETTISI, MAVI_TASMALI_KEDI], "The inspector comes down the steps. The cat sleeps.", "The gold-armed man counts the fish with one finger. The painter breathes out.", "The inspector counts the fish with one finger.", MISIR_MUFETTISI),
    (HAMILENIN_KOCASI, [ITFAIYECI_ESI], "The husband stirs a pot of soup. The wife leans in the door.", "The cook waves his arms. The firefighter grabs the lid.", "The husband waves his arms. The wife grabs the lid.", ITFAIYECI_ESI),
    (HAMILENIN_KOCASI, [ITFAIYECI_ESI], "The husband stirs a pot of soup. The wife leans in the door.", "The wife puts his hand on her belly. The father-to-be freezes.", "The husband freezes.", ITFAIYECI_ESI),
])
def test_117_ve_118_turun_sozleri(bas, yanlar, ilk, olay, beklenen, gelen):
    """117 ve 118. tur (2 Ocak): rolüyle, parçasıyla ya da yakınlığıyla anılan; "The office worker takes off his wet shoes" dalgıç anne, "The firefighter grabs the lid" koca sanılıyordu."""
    son = _botta(bas, yanlar, ilk, olay)
    assert beklenen in son[1]
    assert gelen.split(", wearing")[0].rstrip(".") in son[1]


@pytest.mark.parametrize("bas, yanlar, ilk, olay, beklenen", [
    (UCURTMACI_OGLU, [YENICERI, TAKLACI_GUVERCIN], "The janissary climbs over the wall. The pigeon flaps its wings.", "The pigeon waits. The soldier grabs the boy's sash.", "The janissary grabs the boy's sash."),
    (GECE_HEMSIRESI, [HASTA_DEDE], "The old patient sits alone.", "The caregiver hums a tune.", "The nurse hums a tune."),
    (PATATESCI_KADIN, [PUSKULLU_LAMA, COBAN_MUHENDIS], "The llama carries two sacks. The engineer frowns.", "The farmwoman covers her grin with her hat.", "The farmer covers her grin with her hat."),
    (JAPON_KONDUKTOR, [GEC_KALAN_OGRENCI], "The schoolgirl runs along the platform.", "The railwayman holds the door with his shoulder.", "The conductor holds the door with his shoulder."),
])
def test_isinin_oteki_adi_iki(bas, yanlar, ilk, olay, beklenen):
    """Asker, bakıcı, çiftçi kadın ve demiryolcu (2 Ocak): işinin öteki adıyla anılan başkası sanılıyor, kişi soruları düşüyordu."""
    assert beklenen in k.yerlere_ayir(_botta(bas, yanlar, ilk, olay))[2][1]


@pytest.mark.parametrize("bas, yanlar, ilk, olay", [
    (HITIT_TASCISI, [HITIT_KRALICESI], "The queen watches.", "The master lowers the hammer."),          # yaşları yakın: kim olduğu belli değil
    (KARTALCI_DULU, [BOZKIR_KARTALI, KARTALCI_YEGENI], "The eagle waits. The nephew waits.", "An apprentice waits at the tent. The apprentice covers his head."),
    (HAENYEO, [TAKIMLI_OGUL], "The son holds his phone.", "The cook waves his arms."),          # mutfak yok
    (SOKAK_KEMANCISI, [KADIFE_SAPKALI_NINE], "The grandmother shuffles past.", "The tiny flame trembles in the lamp."),
])
def test_belirsiz_rol_degismez(bas, yanlar, ilk, olay):
    assert olay in _botta(bas, yanlar, ilk, olay)[1]


def test_tunc_alet_ve_pirinc_disk_esyadir():
    son = cizilir(f"{HITIT_TASCISI} {TUNC_KESKI} The carver strikes the lion's eye with the chisel. ||| {HITIT_TASCISI} The bronze tool slips.").split(" ||| ")
    assert "The chisel slips." in son[1] and TUNC_KESKI in son[1]
    son = cizilir(f"{FENERCI_IKIZ} {PIRINC_AYNA} The girl polishes the mirror. ||| {FENERCI_IKIZ} The brass disc glows between her boots.").split(" ||| ")
    assert "The mirror glows between her boots." in son[1] and PIRINC_AYNA in son[1]


ORMAN_BEKCISI_KEREM = "A forest ranger named Kerem, about forty-five, short brown beard, wearing a dark green field jacket, khaki trousers and brown hiking boots. A dense pine forest in late autumn."
TUZAKTAKI_TILKI = "the fox, a slender red fox with a white-tipped tail, amber eyes, black legs."
PUHU_KUSU = "the owl, a large brown eagle owl with orange eyes, tall ear tufts, mottled feathers."
COBAN_ZEYNEP = "A shepherd girl named Zeynep, about fourteen, long chestnut hair in a single braid, wearing a red vest over a white blouse, a long dark blue skirt and brown boots. A misty high plateau at sunrise."
YAYLA_KURDU = "the wolf, a lean grey wolf with yellow eyes, thick winter fur, a torn right ear."
YENI_KUZU = "the lamb, a newborn white lamb with black legs, damp curly wool, small pink nose."
GOCEBE_TARIK = "A desert nomad named Tarik, about fifty, dark weathered skin, grey moustache, wearing an indigo turban, a long white robe and brown sandals. Endless golden dunes at sunset."
SOLUK_DEVE = "the camel, a tall pale camel with a woven red saddle blanket, long lashes, a rope halter."
BOYNUZLU_ENGEREK = "the snake, a sandy horned viper with dark bands, a flat triangular head."
RIHTIM_BALIKCISI = "A harbor fisherman named Osman, about sixty, tanned wrinkled skin, white stubble, wearing a faded blue sweater, dark blue trousers and black boots. A small harbor at dawn."
SARI_GAGALI_MARTI = "the seagull, a white seagull with grey wings, a yellow beak, one missing toe."
KARA_LIMAN_KEDISI = "the cat, a thin black cat with a torn ear, yellow eyes, a white chest."
ARICI_UMUT = "A beekeeper's son named Umut, about ten, messy brown hair, wearing a white cotton shirt, blue dungarees and brown leather boots. A sunny meadow full of wildflowers."
BALCI_YAVRU_AYI = "the bear cub, a small brown bear cub with round ears, sticky fur, curious black eyes."
INATCI_BEYAZ_KECI = "the goat, a stubborn white goat with curved horns, a long beard, a frayed rope around its neck."
KUTUPCU_ANNA = "A polar explorer named Anna, about thirty-six, blonde hair in a tight braid, wearing a red fur-lined parka, black snow trousers and heavy white snow boots. A frozen sea under a pale green aurora."
GRI_HASKI = "the husky, a strong grey and white husky, pale blue eyes, a leather harness."
YARALI_KUTUP_AYISI = "the polar bear, a huge white polar bear with a scarred muzzle, black nose, heavy paws."


@pytest.mark.parametrize("bas, yanlar, ilk, olay, beklenen, tarif", [
    (ORMAN_BEKCISI_KEREM, [TUZAKTAKI_TILKI, PUHU_KUSU], "The fox paces inside the box. The owl watches him.", "The canine bolts through the gap, and the raptor spreads its wings in alarm.",
     "The fox bolts through the gap, and the owl spreads its wings", PUHU_KUSU),
    (COBAN_ZEYNEP, [YAYLA_KURDU, YENI_KUZU], "The wolf lowers its head. The lamb hides behind her.", "She slams the staff against the rock. The predator flinches, its ears flattening. The lamb bleats.",
     "The wolf flinches, its ears flattening.", YAYLA_KURDU),
    (GOCEBE_TARIK, [SOLUK_DEVE, BOYNUZLU_ENGEREK], "The camel refuses to step toward the well. The snake coils in the shadow.", "The reptile strikes, and the great beast rears back. He stumbles.",
     "The snake strikes, and the camel rears back.", SOLUK_DEVE),
    (GOCEBE_TARIK, [SOLUK_DEVE, BOYNUZLU_ENGEREK], "The camel refuses to step toward the well. The snake coils in the shadow.", "He lifts the snake on his staff. The ship of the desert breathes against his cheek.",
     "The camel breathes against his cheek.", SOLUK_DEVE),
    (RIHTIM_BALIKCISI, [SARI_GAGALI_MARTI, KARA_LIMAN_KEDISI], "The cat circles his boots. The seagull lands on the anchor.", "He breaks the last fish in two and sets the halves on the stones. The winged thief takes one, the furry one takes the other.",
     "The seagull takes one half, the cat takes the other half.", KARA_LIMAN_KEDISI),
    (ARICI_UMUT, [BALCI_YAVRU_AYI, INATCI_BEYAZ_KECI], "The bear cub sniffs the air. The goat chews his sleeve.", "The bear cub stands on its hind legs. The goat lowers its head and butts the little thief gently from behind.",
     "The goat lowers its head and butts the bear cub gently from behind.", INATCI_BEYAZ_KECI),
    (KUTUPCU_ANNA, [GRI_HASKI, YARALI_KUTUP_AYISI], "The husky growls. The polar bear rises onto its hind legs.", "The white giant turns away, vanishing into the drifting snow. She wraps her arms around the husky.",
     "The polar bear turns away", YARALI_KUTUP_AYISI),
])
def test_iki_hayvanli_filmde_sinif_adiyla_anilan(bas, yanlar, ilk, olay, beklenen, tarif):
    """Tilki ve baykuş, kurt ve kuzu, deve ve engerek, martı ve kedi, ayı yavrusu ve keçi, kutup ayısı (119-120. tur, 2 Ocak): iki hayvanlı filmde "the predator" ya da "the winged thief" diye anılan
    hayvan adını ve tarifini alır; insan sanılan "thief" kişi sorusunu düşürüyordu."""
    son = _botta(bas, yanlar, ilk, olay)
    assert beklenen in son[1] and tarif in son[1]
    assert "kisi" in {x[0] for x in sahne_sorulari(bas.split(". ")[0] + ".", re.sub(r"(?:Second|Third) character: [^.]*\. ?", "", son[1].replace(bas, "")).strip(), yanlar[0], ucuncu=yanlar[1])}


def test_iki_yirticidan_hangisi_oldugu_yazilmaz():
    """Tilki ile baykuşun ikisi de yırtıcıdır: "the predator" değişmez."""
    son = _botta(ORMAN_BEKCISI_KEREM, [TUZAKTAKI_TILKI, PUHU_KUSU], "The fox paces inside the box. The owl watches him.", "The fox waits. The predator moves closer. The owl hoots.")
    assert "The predator moves closer." in son[1]


def _esyayla(esya: str, *olaylar: str, bas: str = "A woman in her late fifties, silver hair, wearing a mustard cardigan and black slippers. A small attic workshop.", yanlar: str = "") -> list[str]:
    """Ana eşyanın tarifi yalnız adının geçtiği sahnede, bütün film kurallarından geçmiş."""
    adi = esya.split(",")[0].split()[-1]
    return cizilir(" ||| ".join(f"{bas} {yanlar}{f'Key object: {esya} ' if adi in x else ''}{x}" for x in olaylar)).split(" ||| ")


@pytest.mark.parametrize("esya, ilk, olay, beklenen", [
    ("the teddy bear, a worn brown teddy bear with one missing glass eye.", "She draws the teddy bear closer.", "Her thumb presses the new amber eye into place.", "the new amber eye of the teddy bear into place"),
    ("the white pigeon, a small white pigeon with a splinted wing.", "The white pigeon blinks up at her.", "The bird teeters on her fingertips.", "The white pigeon teeters"),
    ("the tarp, a wide blue plastic tarp.", "She unrolls the tarp.", "The blue plastic sags under the weight.", "The blue plastic tarp sags"),
    ("the tarp, a wide blue plastic tarp.", "She unrolls the tarp.", "She lets her corner slide away.", "her corner of the tarp"),
    ("the iron box, a rusted iron box wrapped in chain.", "The iron box rises into the light.", "Inside lies a nest of dry straw and a single white egg.", "Inside the iron box lies a nest"),
    ("the violin, an old amber violin with a split along its belly.", "She turns the violin over.", "She taps the seam with one knuckle.", "the seam of the violin"),
    ("the stopwatch, a scratched steel stopwatch on a yellow cord.", "She holds up the stopwatch.", "She clicks the watch and smiles.", "clicks the stopwatch"),
    ("the folding fan, a white folding fan painted with a crane.", "She opens the folding fan.", "She hides her smile behind the painted crane.", "the painted crane on the folding fan"),
    ("the cheese wheel, a large yellow cheese wheel with a red rind.", "She taps the cheese wheel.", "She slides a thin slice across the counter.", "a thin slice of the cheese wheel"),
    ("the gingerbread house, a large gingerbread house with white icing.", "The gingerbread house slides across the ice. One wall cracks.", "She pipes a thick white line along the crack.", "the crack in the gingerbread house"),
])
def test_adi_gecmeyen_ana_esya_sahneye_gelir(esya, ilk, olay, beklenen):
    """Oyuncak ayının gözü, güvercin, yunusu taşıyan branda, kuyudan çıkan kutu, kemanın dikişi, çatlayan zencefilli ev (159-160. tur, 2 Ocak): ana eşya o sahnede çizilmiyordu."""
    son = _esyayla(esya, ilk, olay)
    assert beklenen in son[1] and f"Key object: {esya}" in son[1]


@pytest.mark.parametrize("esya, olay, beklenen", [
    ("the silver lamp, a dented silver oil lamp with a long spout.", "Something silver glints beneath the sand.", "The silver lamp glints half buried beneath the sand"),
    ("the wicker basket, a lidded wicker basket with a red checked cloth.", "The lid flips open, and steam rises.", "The lid of the wicker basket flips open"),
])
def test_ilk_sahnede_adi_gecmeyen_ana_esya(esya, olay, beklenen):
    """Kervansaraydaki gümüş lamba ve tramvay yolundaki sepet (161. tur, 2 Ocak): film eşyanın adı geçmeden başlıyordu."""
    son = _esyayla(esya, olay, f"She picks up {esya.split(',')[0]}.")
    assert beklenen in son[0] and f"Key object: {esya}" in son[0]


def test_boyundaki_anahtar_ilk_sahnede_de_cizilir():
    son = _esyayla("the brass key, a long brass key on a leather cord.", "She yanks the cord from his neck.", "She lifts the brass key to the lamp.")
    assert "yanks the brass key on its cord from" in son[0] and "Key object: the brass key" in son[0]


@pytest.mark.parametrize("esya, ilk, olay", [
    ("the suit, a dark green velvet suit.", "She lifts the suit to the light.", "The scissors whisper through the velvet."),          # kesilen kumaştır
    ("the white pigeon, a small white pigeon with a splinted wing.", "The white pigeon blinks up at her.", "Another bird lands on the sill. The bird pecks at the crumbs."),
    ("the teddy bear, a worn brown teddy bear with one missing glass eye.", "She draws the teddy bear closer.", "She rubs her eye and yawns."),
])
def test_baska_seyi_anlatan_soz_ana_esya_sanilmaz(esya, ilk, olay):
    assert olay in _esyayla(esya, ilk, olay)[1]


CIRAK = "A boy of eleven, slender, auburn hair, wearing a patched grey wool tunic, brown leggings, and brown leather shoes. A stone courtyard of a medieval cathedral."
UZUN_PISKOPOS = "the bishop, a tall thin man in his fifties with a stern face, wearing a purple robe and brown shoes."
TASCI_USTA = "the master mason, a stout man of about sixty, bald, thick grey beard, wearing a leather apron over a dark blue tunic and black boots."


def test_eli_kimin_omzunda():
    """Usta iki kez çiziliyordu (katedraldeki çırak, 2 Ocak): aynı cinsten kişiler arasında "his shoulder" kimin omzu olduğunu söylemez."""
    yan = f"Second character: {UZUN_PISKOPOS} Third character: {TASCI_USTA} "
    son = cizilir(f"{CIRAK} {yan}They wait. ||| {CIRAK} {yan}The bishop hands the mallet back to the boy. The mason rests a heavy palm on his shoulder. ||| {CIRAK} {yan}The bishop kneels. The mason puts a hand on his back.").split(" ||| ")
    assert "palm on the boy's shoulder" in son[1] and "hand on the bishop's back" in son[2]


def test_tek_erkek_varken_omzu_bellidir():
    son = cizilir(f"{CIRAK} Second character: the widow, a thin woman of fifty with grey hair, wearing a black dress and black shoes. {{}} ||| {CIRAK} She waits.".format("The widow rests a hand on his shoulder."))
    assert "hand on his shoulder" in son


@pytest.mark.parametrize("esya, ilk, olay, beklenen", [
    ("the barometer, a round brass barometer with a cracked glass face.", "The barometer hangs by the door.", "She taps the glass, and the needle drops to the bottom.", "the needle of the barometer drops"),
    ("the violin, an unvarnished spruce violin with one peg missing.", "He lifts the violin.", "He holds his breath, one ear against the belly.", "one ear against the front of the violin"),
    ("the violin, an unvarnished spruce violin with one peg missing.", "He lifts the violin.", "His thumb finds a ridge where the grain has lifted.", "the grain of the violin has lifted"),
    ("the violin, an unvarnished spruce violin with one peg missing.", "He lifts the violin.", "He tucks it beneath his chin and waits.", "He tucks the violin beneath his chin"),
    ("the canvas, a wall-sized blank white canvas on a wooden frame.", "He stands before the canvas.", "Red explodes across the white.", "across the white canvas"),
    ("the dumpling, a plump steamed dumpling with pleated edges.", "He sets the dumpling on a leaf.", "She bites. Broth squirts across the counter.", "She bites into the dumpling."),
    ("the persimmon, a single ripe orange persimmon.", "She sets the persimmon on a rock.", "She dangles the fruit by its stem.", "dangles the persimmon by its stem"),
    ("the top hat, a battered black silk top hat with a hole in the crown.", "He peers into the top hat.", "A tiny white paw pokes through the hole in the crown.", "in the crown of the top hat"),
    ("the caber, a five-metre tapered pine pole.", "He hoists the caber upright.", "She slides her fingers under the end, and stands.", "under the end of the caber"),
    ("the suitcase, a small battered brown suitcase tied with string.", "He slides a hand across the suitcase.", "She unties the string. Inside are two sandwiches and a folded map.", "unties the string of the suitcase"),
    ("the music box, a small wooden music box with a painted swan.", "He winds the music box.", "His fingers close around cold wood.", "close around the cold wood of the music box"),
    ("the umbrella, a broken red umbrella with two bent ribs.", "He holds the umbrella over the puddle.", "He turns it upside down.", "He turns the umbrella upside down"),
    ("the umbrella, a broken red umbrella with two bent ribs.", "The umbrella floats on the puddle.", "The little red boat spins slowly.", "The floating umbrella spins slowly"),
    ("the letter, a yellowed letter with a broken wax seal.", "He winds the string around the letter.", "He holds the bundle over the candle.", "the bundle with the letter"),
    ("the dough, a round sourdough loaf with a dusting of flour.", "He folds the dough.", "He scores a cross with a razor blade.", "scores a cross into the dough"),
    ("the swallow, a small paper drawing of a swallow.", "He folds the swallow along its tail and turns it into a plane.", "He lets it go.", "He lets the paper plane go"),
    ("the dough, a soft ball of white dough.", "He kneads the dough.", "He tears off a small piece and rolls it between his palms.", "tears off a small piece of the dough"),
    ("the tomato, one small red tomato on a thin green vine.", "The tomato turns in the air.", "He picks it with two fingers.", "He picks the tomato with two fingers"),
    ("the lantern, a red railway signal lantern with a wire handle.", "The lantern hangs on its hook.", "He swings the light in a wide arc.", "swings the lantern in a wide arc"),
    ("the candle, a thick white candle with a carved rose.", "She lifts the candle.", "She picks out the carved one.", "picks out the carved candle"),
    ("the candle, a thick white candle with a carved rose.", "She lifts the candle.", "The rose melts last.", "The rose on the candle melts last"),
    ("the sword, a broad steel sword broken in two.", "He holds the sword.", "She drops the two halves onto the anvil.", "the two halves of the sword"),
])
def test_ana_esyanin_soylenmeyen_parcasi(esya, ilk, olay, beklenen):
    """162-166. tur, 2 Ocak: ana eşya sahnede yalnız parçasıyla, rengiyle ya da türüyle anılıyor; tarifi gelmeyince başka bir eşya, kimi kez başka birinin bedeni çiziliyordu."""
    son = _esyayla(esya, ilk, olay, bas="A man in his fifties, grey hair, wearing a denim shirt, canvas trousers and brown boots. A cluttered workshop.")[1]
    assert beklenen in son and f"Key object: {esya}" in son


def test_ilk_sahnede_kitabin_kapagi():
    son = _esyayla("the prayer book, a tiny scorched leather prayer book with a silver clasp.", "She eases a blade under the burnt cover.", "She closes the clasp of the prayer book.")[0]
    assert "the burnt cover of the prayer book" in son and "Key object:" in son


@pytest.mark.parametrize("olay, beklenen", [
    ("She empties her pocket onto the counter: a bent hand, no longer than an eyelash.", "a bent watch hand, no longer"),
    ("All around him, a hundred hands point to different hours.", "a hundred clock hands point"),
    ("He fits the hand with a trembling pair of tweezers.", "He fits the watch hand with"),
    ("The hand jumps forward and stops.", "The watch hand jumps forward"),
    ("A broken hand reaches for the lamp.", "A broken hand reaches"),          # insan eli
    ("The second hand ticks past twelve.", "The thin second hand of the watch ticks"),
    ("She takes his hand.", "She takes his hand."),
])
def test_saatin_kolu_insan_eli_degildir(olay, beklenen):
    """"She empties her pocket onto the counter: a bent hand" (saatçi dede, 2 Ocak): tezgâhta kopuk bir el, duvarda insan elleri çizilirdi."""
    from otonom_kim import saatin_kolu

    assert beklenen in saatin_kolu(f"A man of ninety, wearing a tweed jacket. A tiny clock shop. Key object: the pocket watch, a dented silver pocket watch. {olay} ||| A man of ninety, wearing a tweed jacket. A tiny clock shop. He waits.")
    assert saatin_kolu(f"A man of ninety. A kitchen. {olay} ||| A man of ninety. A kitchen. He waits.").split(" ||| ")[0].endswith(olay)          # saat yoksa dokunulmaz


def test_kacirilan_salin_dugumu():
    """"She unties the first knot with her teeth. ||| She throws it over the line" (boyacının şalı, 2 Ocak): atılan düğüm değil şaldır."""
    bas = "A woman in her fifties, black hair in a knot, wearing a faded indigo dress, a canvas apron and wooden clogs. A courtyard with stone vats."
    esya = "Key object: the shawl, a hand-dyed indigo shawl with white circles."
    son = cizilir(f"{bas} She wrings and lifts. ||| {bas} {esya} She unties the first knot with her teeth. ||| {bas} She throws it over the line, and the sun blazes through it.").split(" ||| ")
    assert "She throws the shawl over the line" in son[2] and esya in son[2]


def test_hamurdan_salyangoz_canli_degildir():
    """"The two snails come out of the oven" (fırıncı ve kızı, 2 Ocak): fırından canlı salyangoz çıkıyordu; bahçedeki salyangoza dokunulmaz."""
    bas = "A man in his fifties, broad, grey beard, wearing a white baker's shirt and grey trousers. A village bakery before dawn."
    hamur = "Key object: the dough, a soft ball of white dough."
    son = cizilir(f"{bas} {hamur} The baker kneads the dough. ||| {bas} He tears off a small piece. He rolls it into a snail. ||| {bas} The two snails come out of the oven.").split(" ||| ")
    assert "The man kneads the dough" in son[0] and "into a dough snail" in son[1] and "a small piece of the dough" in son[1] and "two dough snails come out" in son[2]
    bahce = cizilir(f"{bas} {hamur} He kneads the dough. ||| {bas} A snail crawls up the window. ||| {bas} He waits.")
    assert "dough snail" not in bahce


def test_ortanin_yagmurlugu_giyenindir():
    """"A yellow raincoat squeezes through the gap" ve "The machine wakes up" (oyun salonundaki robot, 2 Ocak): boş yağmurluk çiziliyor, oyun makinesi robot sanılıyordu."""
    bas = "A rusty little cleaning robot with a round dented body and a cracked blue screen for a face."
    dunya = "A closed-down arcade, dusty game machines, and neon tubes."
    nine = "Second character: the grandmother, a cheerful woman of seventy-two with a white ponytail, wearing a yellow raincoat and red boots."
    kol = "Key object: the joystick, an old arcade joystick with a red ball on top."
    son = cizilir(f"{bas} {dunya} {nine} The robot sweeps the floor. A yellow raincoat squeezes through the gap. ||| {bas} {dunya} {nine} {kol} The grandmother blows the dust off the joystick. The machine wakes up with a jingle. "
                           f"||| {bas} {dunya} {nine} {kol} She lifts it onto a stool and puts its broom hand on the red ball.").split(" ||| ")
    assert "The grandmother squeezes through the gap" in son[0] and "The machine wakes up" in son[1] and "She lifts it onto a stool" in son[2]


_BULUNAN = [          # 177-181. tur (2 Ocak): film, sahne, çizilmesi gereken söz, çizilmemesi gereken söz
    ("A night sweeper in his fifties, grey stubble, wearing a blue overall and black boots. A closed railway station, wooden benches, and a stopped clock.",
     "the shoe", "a small silver child's shoe with a broken strap",
     ("His broom pushes something out from under a bench. He bends down.", "He wipes the mud off with his sleeve. He tucks it inside his overall.", "He sets the silver shoe on the rim of the fountain. He waits."),
     ((0, "pushes a small silver child's shoe out", "something"), (1, "tucks the shoe inside", " it inside"))),
    ("A woman in her thirties, red glasses, wearing a grey jacket and muddy trousers. A half-buried Roman street, brick arches, and work lamps.",
     "the coin", "a silver Roman coin with an emperor's head",
     ("She brushes the earth aside. She kneels.", "Something silver rolls to her knee. An emperor looks back at her.", "She puts the coin in her palm. She smiles."),
     ((1, "a silver roman coin rolls", "Something"), (1, "The emperor's head on the coin looks back", "An emperor"))),
    ("A man in his forties, dark curly hair, wearing a white linen shirt and brown trousers. A foundry in a brick yard, a clay pit, and a smoking furnace.",
     "the bell", "a huge bronze bell with a raised vine pattern",
     ("He brushes the last clay off the bronze rim and steps back. He waits.", "He strikes the bell with a mallet. He listens.", "He laughs. He wipes his eyes."), ((0, "the bronze rim of the bell", ""),)),
    ("A woman in her fifties, strong jaw, wearing a blue work coat and heavy boots. A clock tower room, huge iron wheels, and a glass clock face.",
     "the gear", "a brass gear the size of a dinner plate with one missing tooth",
     ("She lifts out the brass gear. She counts.", "She files a tiny piece of brass. She presses it into the gap.", "She steps back. She waits."), ((1, "the gap in the gear", ""),)),
    ("A man in his sixties, bushy white eyebrows, wearing a brown corduroy jacket and dark trousers. A small repair shop, hanging frames, and a cluttered workbench.",
     "the umbrella", "an old black umbrella with a carved duck-head handle",
     ("He opens the umbrella. He runs his thumb along the torn seam.", "He threads the needle. The stitches climb toward the tip.", "He opens the door. He steps into the rain."),
     ((1, "The stitches on the umbrella climb", ""),)),
    ("A man in his seventies, thin white hair, wearing a dark green apron and a white shirt. A dusty theatre backstage, a painted backdrop, and a small lamp.",
     "the marionette", "a wooden marionette of a knight with a tin helmet",
     ("He untangles the marionette. He clicks his tongue.", "He bores a tiny hole in the wrist. He waits.", "He bows. The lamp flickers."), ((1, "the wrist of the marionette", ""),)),
    ("A woman in her twenties, black bob haircut, wearing a pale pink shirt and dark trousers. A painting studio, tall shelves, and jars of brushes.",
     "the cup", "a white porcelain cup with a half-painted blue wave",
     ("She draws the crest of the wave. A blue drop lands on the side.", "She stares at the stain. She tilts her head.", "She turns the cup in the light. She smiles."),
     ((0, "the wave on the cup", ""), (1, "the stain on the cup", ""))),
    ("A woman in her thirties, long black ponytail, wearing a denim shirt and beige trousers. A rope bridge below a cliff monastery, stone steps, and prayer flags.",
     "the drum", "a small round drum wrapped in yellow cloth",
     ("She crosses the bridge. The planks creak.", "A plank snaps, and the yellow bundle slides to the edge. She freezes.", "She unwraps the drum. She smiles."), ((1, "the wrapped drum slides", "bundle"),)),
    ("A girl of twelve, tangled red hair, wearing a grey wool tunic and fur boots. A village by a fjord, a longhouse, and drying fish racks.",
     "the horn", "a curved cow horn with a silver rim",
     ("The girl drags the horn up the rock. She blows.", "She takes a deep breath. The note shakes the gulls off the roof.", "She laughs. She sits down."), ((1, "The note of the horn", ""),)),
    ("A man in his sixties, long white beard, wearing a thick brown coat and boots. A frozen lake, a wooden hut, and a sledge.",
     "the plank", "a long oak plank with a dark knot",
     ("He saws the plank. He stops.", "The saw stops at the knot. He sighs.", "He turns the plank around. He nods."), ((1, "the knot in the plank", ""),)),
    ("A man in his sixties, white moustache, wearing a faded denim shirt and brown trousers. A workshop, hanging leather straps, and a worn wooden stand.",
     "the saddle", "an old brown leather saddle with a split seam",
     ("He drags the saddle onto the stand. He sighs.", "He pulls two needles through the same hole. The leather closes slowly.", "He rubs oil into the seat in slow circles. He smiles."),
     ((1, "The leather of the saddle closes", ""), (2, "the seat of the saddle", ""))),
    ("A man in his thirties, short ginger hair, wearing a dark blue sweater and black trousers. A workshop, shelves of bottles, and a brass magnifier.",
     "the ship", "a tiny wooden three-masted ship lying flat",
     ("He slides the ship through the bottle neck. He waits.", "He pulls the thread, and the masts rise. He waits.", "The sails stand. He smiles."), ((1, "the masts of the ship rise", ""), (2, "The sails of the ship stand", ""))),
    ("An old man of seventy-eight, neat white hair, wearing a grey striped gown and blue slippers. A hospital corridor at night, white beds, and a tall window.",
     "the music box", "a small wooden music box with a painted lid",
     ("He winds up the music box. He waits.", "The melody reaches the last bed. He listens.", "He turns once. He smiles."), ((1, "The melody of the music box reaches", ""),)),
]


@pytest.mark.parametrize("bas, ad, tarif, olaylar, beklenen", _BULUNAN)
def test_adsiz_kalan_esya_sahnede_adiyla_yazilir(bas, ad, tarif, olaylar, beklenen):
    esya = f"Key object: {ad}, {tarif}."
    son = cizilir(" ||| ".join(f"{bas} {esya} {o}" if ad.split()[1] in o else f"{bas} {o}" for o in olaylar)).split(" ||| ")
    for i, var, yok in beklenen:
        assert var.lower() in son[i].lower() and esya[:20] in son[i] and not (yok and yok in son[i].split("." + tarif)[-1]), son[i]


def test_freskin_gozu_meleginkidir_ve_damla_vazoya_yapismaz():
    """"touches the angel's eye ... ||| The eye looks back at her" (kubbedeki fresk, 2 Ocak): boşlukta bir göz çiziliyordu. "The drop swells like a small sun" (cam ustası): eriyik camdır, vazonun lekesi değil."""
    bas = "A woman in her forties, dark curls, wearing a white smock and black trousers. A church scaffold under a dome, half-restored frescoes, and hanging lamps."
    son = cizilir(f"{bas} She touches the angel's eye with a brush. She holds still. ||| {bas} She mixes grey with gold. She waits. ||| {bas} The eye looks back at her. She steps down.").split(" ||| ")
    assert "The angel's eye looks back" in son[2]
    bas, vazo = "A glassblower in her forties, red cheeks, wearing a grey apron and black boots. A hot workshop, a furnace, and iron pipes.", "Key object: the vase, a tall vase of blue glass."
    son = cizilir(f"{bas} A drop of molten glass hangs from the pipe. She turns it. ||| {bas} The drop swells like a small sun. She blows. ||| {bas} {vazo} She sets the vase on the shelf. She smiles.").split(" ||| ")
    assert "drop on the vase" not in son[1]


_IKI_ADAM = "A boy of nine, dark skin, bright eyes, wearing an orange cotton wrap. A mud-brick library, shelves of books, and a carved wooden door."
_ALIM = "Second character: the scholar, a tall man of sixty with a short white beard, wearing a long indigo robe and a white turban."
_HIRSIZ = "Third character: the thief, a wiry man of thirty with a scarred chin, wearing a torn brown robe and a black head cloth."


@pytest.mark.parametrize("olay, var", [
    ("The scholar hands the man a lamp instead of calling the guards.", "The scholar hands the thief a lamp."),          # cümlede adı geçen değil, öteki adam
    ("The thief kneels. The man sorts the pages.", "The thief sorts the pages."),
    ("The thief looks at the scholar. The man laughs.", "The man laughs."),          # ikisi de anıldı, hangisi belli değil
    ("The scholar stops him. The man laughs.", "The man laughs."),          # durdurulan gülüyor olabilir
])
def test_uc_kisilik_sahnede_oteki_adam(olay, var):
    son = cizilir(f"{_IKI_ADAM} {_ALIM} {_HIRSIZ} The thief lifts the book. The scholar tears the door open. ||| {_IKI_ADAM} {_ALIM} {_HIRSIZ} {olay} The boy watches.").split(" ||| ")
    assert var in son[1] and "guards" not in son[1], son[1]


@pytest.mark.parametrize("olay, var", [
    ("The shipwright grabs his ankle.", "The shipwright grabs the boy's ankle."),          # usta kendi bileğini tutmaz
    ("The shipwright feels his forehead.", "The shipwright feels the boy's forehead."),
    ("The shipwright grabs his hammer.", "The shipwright grabs his hammer."),
    ("The shipwright cups his face in both hands.", "The shipwright cups his face in both hands."),
])
def test_tutulan_bilek_oteki_kisinindir(olay, var):
    bas = "A boy of ten, thin, big brown eyes, wearing a coarse brown tunic and worn sandals. A medieval shipyard, a half-built galley, and stacks of oak beams."
    usta = "Second character: the shipwright, a broad man of fifty with a grey beard, wearing a leather apron and a dark wool cap."
    son = cizilir(f"{bas} {usta} The boy climbs the scaffold. The shipwright looks up. ||| {bas} {usta} {olay} The boy holds on to the beam.").split(" ||| ")
    assert var in son[1], son[1]


def test_camura_dusen_kimono_degil_giyenidir():
    """"The red kimono lands in the mud ... ||| The girl holds out a rice ball to the boy in the mud" (yaşlı samuray ve yirmi yaşındaki rakibi, 2 Ocak): boş kimono ve filmde olmayan bir çocuk çiziliyordu."""
    bas = "An old samurai of sixty-seven, topknot of white hair, wearing a worn black kimono and straw sandals. A bamboo grove after rain, a stone lantern, and a mossy path."
    rakip = "Second character: the challenger, a fierce young man of twenty with a shaved forehead, wearing a deep red kimono and black trousers."
    kiz = "Third character: the girl, a girl of six with a bowl haircut, wearing a yellow kimono with white rabbits."
    son = cizilir(f"{bas} {rakip} {kiz} The challenger attacks with a shout. The red kimono lands in the mud. ||| {bas} {rakip} {kiz} The girl holds out a rice ball to the boy in the mud. The samurai walks on.").split(" ||| ")
    assert "The challenger lands in the mud" in son[0] and "to the challenger in the mud" in son[1], son
    son = cizilir(f"{bas} {rakip} {kiz} The challenger takes off his kimono. The red kimono lands in the mud. ||| {bas} {rakip} {kiz} The girl laughs. The samurai walks on.").split(" ||| ")
    assert "The red kimono lands in the mud" in son[0]


def test_odadan_cikan_da_ilk_karededir():
    """"The inspector leaves ... both of them whole in the frame" (matbaadaki kız, 2 Ocak): ilk karede üçü de durur. Kurşun harf "the paper" değildir."""
    bas = "A girl of eleven, long black hair, wearing a rust-red wool dress and wooden clogs. An old printing house, a heavy press, and drying lines."
    usta = "Second character: the printer, a stooped man of sixty with ink-black fingers, wearing a brown doublet and a leather apron."
    mufettis = "Third character: the inspector, a pale man of forty with a pointed beard, wearing a black cloak and a tall hat."
    harf = "Key object: the letter, a small lead letter block."
    son = cizilir(f"{bas} {usta} {mufettis} The inspector reads it with his nose almost on the paper. The printer waits. The girl waits. Medium wide shot, side view, all three of them whole in the frame. ||| "
                  f"{bas} {usta} {mufettis} {harf} The inspector drops the letter into his pocket and leaves. The printer sits down. The girl opens her hand. Medium wide shot, low angle, both of them whole in the frame.").split(" ||| ")
    assert "on the paper" in son[0] and "all three of them whole" in son[1], son


def test_tulumlu_isci_ve_kartalin_basligi():
    """"The worker lifts his pickaxe" (sokağın altındaki kazı) ve "She pulls the hood off with her teeth" (kartalcının kızı, 2 Ocak)."""
    bas = "A man in his forties, bald, thick black eyebrows, wearing a blue work overall, a yellow safety vest, and heavy boots. A half-buried Roman street, brick arches, and bright lamps."
    kadin = "Second character: the archaeologist, a small woman of thirty-five with red glasses, wearing a grey hooded jacket and muddy trousers."
    son = cizilir(f"{bas} {kadin} The worker lifts his pickaxe and stops. The archaeologist kneels. ||| {bas} {kadin} The archaeologist smiles. He nods.").split(" ||| ")
    assert "The man lifts his pickaxe" in son[0], son[0]
    bas = "A girl of thirteen, wind-burnt cheeks, two black braids, wearing a fur-lined coat and felt boots. A snowy steppe, a round felt tent, and a grazing horse."
    kartal = "Second character: the eagle, a huge golden eagle with a leather hood over its eyes."
    son = cizilir(f"{bas} {kartal} The eagle sits on her arm. She waits. ||| {bas} She pulls the hood off with her teeth. She lifts her arm. ||| {bas} {kartal} The eagle flies. She laughs.").split(" ||| ")
    assert "the eagle's hood off" in son[1] and "Second character:" in son[1], son[1]


def test_cocuga_uzatan_mimardir():
    """"The old architect lifts a hand ... ||| He holds the compass out to the boy" (cami şantiyesi, 2 Ocak): çocuk kahraman kendine uzatmaz, bir önceki sahnede kalan mimardır."""
    bas = "A boy of eleven, dusty face, brown curls, wearing a patched grey tunic and sandals. A building site, wooden scaffolds, and blocks of pale stone."
    mimar = "Second character: the architect, a dignified man of seventy with a long white beard, wearing a dark green caftan and a large white turban."
    usta = "Third character: the stonemason, a muscular man of forty with a shaved head, wearing a leather apron and loose trousers."
    son = cizilir(f"{bas} {mimar} The old architect lifts a hand. He bends over the plan. ||| {bas} {mimar} {usta} He holds the compass out to the boy. The stonemason nods. ||| {bas} {mimar} He runs to the gate. The architect smiles.").split(" ||| ")
    assert "The architect holds the compass out to the boy" in son[1] and "The architect runs" not in son[2], son


_VIKING = ("A boy of nine, sunburned nose, sandy hair, wearing a brown linen tunic, a rope belt, and bare feet. The deck of a Viking longship, a striped sail, and rows of round shields.",
           "Second character: the helmsman, a huge man of fifty with a braided grey beard, wearing a wolfskin cloak and leather trousers.", "Second character: the raven, a large glossy black raven.",
           "Key object: the horn, a curved drinking horn with a silver rim.")


def test_boynuzu_uzatilan_dumencidir():
    """"holds it up to him. He drinks it empty and wipes his beard" (183-185. tur, 2 Ocak): içen dümencidir, sahnede adı geçmeyince çizilmiyor, sakal çocuğa kalıyordu."""
    bas, dumenci, kuzgun, boynuz = _VIKING
    ilk = f"{bas} {dumenci} {boynuz} The horn slides across the deck, and the boy dives after it. The helmsman catches him by the belt."
    son = cizilir(f"{ilk} ||| {bas} {kuzgun} {boynuz} The boy fills the horn with rain and holds it up to him. He drinks it empty and wipes his beard. The raven flies ahead.").split(" ||| ")[1]
    assert "holds it up to the helmsman. The helmsman drinks it empty" in son and "character: the helmsman, a huge man" in son, son
    # bir önceki sahnede yoksa kimin olduğu belli değildir; kız uzatınca "him" zaten çocuktan başkası olabilir
    son = cizilir(f"{bas} {boynuz} The boy polishes the horn with his sleeve. ||| {bas} {kuzgun} {boynuz} The boy fills the horn with rain and holds it up to him. The raven flies ahead. ||| {bas} {dumenci} The helmsman sleeps.").split(" ||| ")[1]
    assert "the helmsman" not in son, son


def test_mizragini_indiren_askerdir():
    """"He eats out of the spoon, closes his eyes, and lowers his pike" (kulübede saklanan prens, 2 Ocak): mızrak yalnız askerin tarifinde var."""
    bas = "A prince of nineteen, soft face, light brown curls, wearing a torn white silk shirt, dark green trousers, and brown shoes. A peasant's cottage in 1640, a low hearth, and hanging onions."
    koylu = "Second character: the peasant, a wiry woman of sixty with no front teeth, wearing a grey headcloth and a mended skirt."
    asker = "Third character: the soldier, a young man with a dented helmet and a long wooden pike."
    ilk = f"{bas} {koylu} {asker} The peasant throws her shawl over the prince's curls. The soldier sniffs the pot, not the face."
    son = cizilir(f"{ilk} ||| {bas} {koylu} {asker} He eats out of the spoon, closes his eyes, and lowers his pike. The peasant pushes him out.").split(" ||| ")[1]
    assert "The soldier eats out of the spoon" in son, son
    for olay in ("He eats out of the spoon, closes his eyes, and lowers his head.", "He eats out of the spoon and wipes his curls."):
        son = cizilir(f"{ilk} ||| {bas} {koylu} {asker} {olay} The peasant pushes the soldier out.").split(" ||| ")[1]
        assert olay in son, son


_PARCALI_ESYA = [          # 183-185. tur (2 Ocak): film, sahne, çizilmesi gereken söz
    ("the oar, a long ash oar with a split blade", "He lays the oar across his knees.", "He winds wet cord around the blade, turn after turn.", "around the blade of the oar"),
    ("the drum, a battered regimental drum with a torn skin", "He drags the drum out from under a sheet.", "He lays his palm on the torn skin.", "the torn skin of the drum"),
    ("the bell, a green bronze bell as big as a barrel", "He kneels beside the bell.", "He pushes a beam under the rim. The bronze groans and rises.", "under the rim of the bell. The bell groans"),
    ("the quilt, a half-finished patchwork quilt made of old shirts", "He spreads the quilt over his knees.", "The blue square finds its place in the middle.", "The blue square of the quilt finds"),
    ("the blade, a long curved steel blade without a handle", "He pulls the blade out of the fire.", "He plunges the steel into the trough.", "plunges the blade into"),
    ("the baby shoe, a tiny white knitted baby shoe with a blue ribbon", "He threads the ribbon through the baby shoe.", "The bow comes apart. He starts over, slower.", "The bow of the baby shoe comes apart"),
    ("the lantern, a heavy brass hand lantern with red glass", "He takes the lantern from the hook.", "He stands at the railing and swings the red light from side to side.", "swings the lantern from side"),
]


@pytest.mark.parametrize("tarif, ilk, olay, beklenen", _PARCALI_ESYA)
def test_parcasi_anilan_esya_karededir(tarif, ilk, olay, beklenen):
    bas = "A man in his fifties, calloused hands, thick grey hair, wearing a green flannel shirt, worn jeans, and brown boots. A small shed by a lake, curved wooden ribs, and a narrow bench."
    son = cizilir(f"{bas} Key object: {tarif}. {ilk} ||| {bas} {olay} ||| {bas} He sits down and smiles at the lake.").split(" ||| ")[1]
    assert beklenen in son and "Key object:" in son, son


def test_notu_tasiyan_corap_piyano_degildir():
    """"He pulls out a child's sock, grey with dust. Inside it lies a folded note" (piyano onarımcısı, 2 Ocak): not çorabın içindedir. Çorabın sahibi çocuk karede değildir, kişi sorusu düşmez."""
    bas = "A man in his sixties, thin white hair, round glasses, wearing a beige dust coat, a checked shirt, dark trousers, and brown shoes. A piano repair shop, hanging felt strips, and a workbench of tiny hammers."
    piyano = "Key object: the piano, a black upright piano with its front panel removed."
    olay = "He pulls out a child's sock, grey with dust. Inside it lies a folded note."
    son = cizilir(f"{bas} {piyano} He reaches into the piano up to his elbow and feels around. ||| {bas} {olay}").split(" ||| ")[1]
    assert "Inside the piano" not in son, son
    from otonom_denetci import _baskasi
    assert not _baskasi(bas, olay, "")


def test_ogretmen_sinifin_sahibidir():
    """"The teacher looks at him over her glasses" (1905'te köy okulu, 2 Ocak): okuldaki yaşlı kadın kahramandır, başka öğretmen sanılınca kişi sorusu düşüyordu."""
    bas = "A woman of seventy, upright, white hair pinned up, sharp blue eyes, wearing a high-necked black dress, a lace collar, and black shoes. A provincial schoolroom in 1905, wooden benches, and an iron stove."
    cocuk = "Second character: the chimney sweep, a skinny boy of eleven black with soot, wearing a torn jacket and a cap."
    son = cizilir(f"{bas} {cocuk} The sweep climbs out of the pipe and freezes. The teacher looks at him over her glasses. ||| {bas} {cocuk} She bends down and guides his fingers.").split(" ||| ")[0]
    assert "The woman looks at him" in son, son


def test_kosedeki_iki_uzun_kulak_katirindir():
    """"Around the corner, two long ears" (Fes sokaklarında katır, 2 Ocak): kulağın sahibi yazmayınca köşeden insan kulağı çıkıyordu."""
    bas = "A man in his forties, blond stubble, wearing a brown leather jacket, khaki trousers, and desert boots. A stone alley in the old city of Fez, mosaic fountains, and stacks of dyed hides."
    katir = "Second character: the mule, a grey mule loaded with yellow hides."
    son = cizilir(f"{bas} {katir} The mule pushes through the alley. The man runs after it. ||| {bas} The man stops and listens. Around the corner, two long ears. ||| {bas} {katir} The mule drinks at the fountain.").split(" ||| ")
    assert "Around the corner, the mule's two long ears" in son[1] and "character: the mule, a grey mule" in son[1], son[1]
    son = cizilir(f"{bas} {katir} The mule pushes through the alley. The man runs after it. ||| {bas} The man puts on a mask with two long ears. ||| {bas} {katir} The mule drinks.").split(" ||| ")[1]
    assert "the mule" not in son, son


def test_sekerden_kusun_kanadi_ve_bakmadigi_konuklar():
    """"One wing cools too fast and cracks", "the crooked wing faces him, not the guests" (şekerci, 2 Ocak): kanat canlı kuşun değil şekerinkidir; anılan konuklar çizilmez."""
    bas = "A man in his thirties, thick black eyebrows, wearing a white chef's jacket, a striped apron, grey trousers, and black clogs. A dessert kitchen, copper pans, and a marble counter dusted with sugar."
    kus = "Key object: the sugar bird, a small golden spun-sugar bird with open wings."
    son = cizilir(f"{bas} He blows into a glowing lump of sugar. ||| {bas} One wing cools too fast and cracks. He warms the break over the flame. ||| {bas} {kus} He sets the bird on the cake. He turns the plate so that the crooked wing faces him, not the guests.").split(" ||| ")
    assert "One wing of the sugar bird cools" in son[1] and kus in son[1], son[1]
    assert "guests" not in son[2] and "the crooked wing faces him." in son[2], son[2]


def test_uc_parmakla_mizika_calar():
    """"She plays with three fingers" (peronda yaşlı asker, 2 Ocak): ne çaldığı yazmayınca elleri boş çiziliyordu. "One piece is missing" haritanın parçasıdır."""
    bas = "An old woman of seventy, cropped grey hair, wearing a long brown army coat, a wool scarf, and patched brown boots. A railway platform in 1919, a wooden waiting hut, and a water pump."
    mizika = "Key object: the harmonica, a dented tin harmonica."
    son = cizilir(f"{bas} {mizika} She sits down on her bundle and takes out the harmonica. ||| {bas} She plays with three fingers. ||| {bas} She puts her hand on her heart.").split(" ||| ")[1]
    assert "She plays the harmonica with three fingers" in son, son
    harita = "Key object: the map, a torn sea map with a burned corner."
    son = cizilir(f"{bas} {harita} She spreads the map on her knees. ||| {bas} One piece is missing, no bigger than a fingernail. ||| {bas} She sets the piece in place.").split(" ||| ")
    assert "One piece of the map is missing" in son[1] and "sets the piece of the map in place" in son[2], son


def test_cevrilen_bavuldur_esek_degil():
    """"The coppersmith catches it with one foot. He turns it over and flicks the broken wheel" (Mardin merdivenleri, 2 Ocak): önceki sahnede eşek de vardı, ters çevrilen eşek oluyordu."""
    bas = "A woman in her twenties, freckled, auburn curls, wearing a mustard yellow coat, blue jeans, and white sneakers. A stepped old quarter of Mardin, carved stone doors, and a narrow arch."
    usta = "Second character: the coppersmith, a broad man of sixty with black hands, wearing a leather apron over a grey shirt."
    esek, bavul = "Third character: the donkey, a small grey donkey with white rings around its eyes.", "Key object: the suitcase, a big purple suitcase with one broken wheel."
    ilk = f"{bas} {esek} {bavul} The suitcase slips from her hand and bounces down the steps. The woman runs after it. At the bottom, the donkey does not move."
    sonu = f"{bas} {usta} {esek} A copper wheel shines under the purple shell. She rolls it back and forth. The donkey trots behind it."
    son = cizilir(f"{ilk} ||| {bas} {usta} The coppersmith catches it with one foot. He turns it over and flicks the broken wheel with a fingernail. ||| {sonu}").split(" ||| ")
    assert "catches the suitcase with one foot" in son[1] and "turns the suitcase over" in son[1] and "the donkey" not in son[1] and bavul in son[1], son[1]
    assert "the purple shell of the suitcase" in son[2] and bavul in son[2], son[2]
    son = cizilir(f"{ilk} ||| {bas} {usta} The coppersmith strokes it. It brays. ||| {sonu}").split(" ||| ")[1]
    assert "strokes the donkey" in son and "suitcase" not in son, son


def test_egilen_cam_dalidir():
    """"One branch is too proud. She wraps copper wire around it. ||| She bends it down", "She seals the bark" (bonsai ustası, 2 Ocak): çam ikinci ve üçüncü karede yoktu."""
    bas = "A woman in her seventies, white hair in a tight bun, wearing a dark blue cotton jacket, grey trousers, and garden clogs. A bonsai garden behind a wooden house, stone benches, and a bamboo fence."
    cam = "Key object: the pine, a tiny twisted bonsai pine in a grey clay pot."
    son = cizilir(f"{bas} {cam} She looks at the pine from below. One branch is too proud. She wraps copper wire around it. ||| {bas} She bends it down. Something snaps. ||| {bas} She seals the bark with black paste.").split(" ||| ")
    assert "bends the branch of the pine down" in son[1] and cam in son[1], son[1]
    assert "seals the bark of the pine" in son[2] and cam in son[2], son[2]


@pytest.mark.parametrize("esya, ilki, soz, yeni", [
    ("the cabin, a small red cable car cabin with a cracked window", "The cabin stops halfway and swings.", "He hooks one leg over the roof.", "the roof of the cabin"),
    ("the astrolabe, a round brass astrolabe with a fine star net", "He holds up the astrolabe with both arms.", "He looks along the rule.", "the rule of the astrolabe"),
    ("the drill, a long red hand ice drill", "He leans on the drill and turns.", "He turns the handle once, and water wells up.", "the handle of the drill"),
    ("the anklet, a heavy iron ankle ring with a broken lock", "He picks up the anklet.", "He kneels in the straw and looks at the lock.", "the lock of the anklet"),
    ("the cradle, a painted wooden cradle with a heart in the headboard", "He carries the cradle into the room.", "He sits down and rocks with one foot.", "rocks the cradle with one foot")])
def test_parcasi_anilan_ikinci_sahnede_de_karededir(esya, ilki, soz, yeni):
    bas = "A man in his thirties, sunburned face, short brown beard, wearing an orange jacket, black trousers, and brown boots. A wide stone courtyard, tall walls, and a wooden bench."
    son = cizilir(f"{bas} Key object: {esya}. {ilki} ||| {bas} {soz} ||| {bas} He wipes his forehead.").split(" ||| ")[1]
    assert yeni in son and f"Key object: {esya}." in son, son


def test_polis_gibi_yuruyen_horoz_polis_cizdirmez():
    """"The rooster walks in front of her like a policeman" (Safranbolu meydanı, 2 Ocak): benzetmedeki polis kareye giriyor, kişi sayısı sorusu düşüyordu."""
    from otonom_kareler import benzetmesiz

    assert benzetmesiz("The rooster walks in front of her like a policeman.") == "The rooster walks in front of her."
    assert benzetmesiz("He is dressed like a policeman.") == "He is dressed like a policeman."


def test_kum_torbalarinin_ustunden_uzanan_el_dusman_askerinindir():
    """"A hand with a piece of chocolate appears over the sandbags ... The enemy soldier stands there" (1914 siperi, 2 Ocak): elin sahibi yazmayınca kareye kopuk bir el giriyordu."""
    bas = "A boy soldier of fourteen, hollow eyes, wearing an oversized grey uniform and laced boots. A snowy trench in December 1914, sandbags, and a crooked wooden ladder."
    cavus = "Second character: the sergeant, a man of forty-five with a thick moustache, wearing a muddy greatcoat."
    dusman = "Second character: the enemy soldier, a young man of twenty with round glasses, wearing a khaki coat."
    mum = "Key object: the candle, a short white candle on a tin lid."
    son = cizilir(f"{bas} {cavus} {mum} The boy sets the candle on the edge. The sergeant reaches over to put it out. ||| {bas} {dusman} A hand with a piece of chocolate appears over the sandbags. The boy climbs "
                  f"the ladder. The enemy soldier stands there with open arms. ||| {bas} {dusman} They kick a tin can through the snow. The little flame does not go out.").split(" ||| ")
    assert "A boy soldier of fourteen" in son[0] and "soldier boy" not in son[0], son[0]
    assert "The enemy soldier's hand with a piece of chocolate" in son[1], son[1]
    assert "The little flame of the candle does not go out" in son[2] and mum in son[2], son[2]
    # kimin eli olduğu sahnede yazmıyorsa söz değişmez
    son = cizilir(f"{bas} {cavus} The sergeant waits. ||| {bas} A hand reaches out of the snow. The boy steps back. ||| {bas} {cavus} The sergeant nods.").split(" ||| ")[1]
    assert "A hand reaches out of the snow" in son, son


def test_cocuk_kral_ve_daldirilan_kasik():
    bas = "A child king of seven, plump cheeks, straight black hair, wearing a gold silk robe. A throne hall, red lacquer columns, and bronze cranes."
    kase = "Key object: the bowl, a deep silver bowl with a lid."
    son = cizilir(f"{bas} {kase} The king lifts the lid of the bowl. The king wipes his nose. ||| {bas} He dips the spoon and stops halfway to his mouth. ||| {bas} He smiles.").split(" ||| ")
    assert son[0].startswith("A boy king of seven,"), son[0]
    assert "dips the spoon into the bowl and stops" in son[1] and kase in son[1], son[1]


@pytest.mark.parametrize("bas", ["A boy soldier of fourteen", "A boy apprentice of ten", "A boy king of nine", "A girl pirate of twelve"])
def test_meslegi_yazan_cocuk_kahraman_baskasi_sayilmaz(bas):
    from otonom_denetci import _baskasi

    cins = bas.split()[1]
    tarif = f"{bas}, hollow eyes, wearing a grey uniform and laced boots. A snowy trench."
    assert not _baskasi(tarif, f"The {cins} climbs the ladder.")
    assert _baskasi(tarif, "The old man climbs the ladder.")
    assert not _baskasi(tarif, "From the other side, a voice begins to sing.")


@pytest.mark.parametrize("esya, olay, yeni", [
    ("the rocking horse, a painted wooden rocking horse", "He sands the horse and blows off the dust.", "He sands the rocking horse"),
    ("the tin soldier, a small red tin soldier", "He sets the soldier on the shelf.", "He sets the tin soldier on the shelf"),
    ("the tuning fork, a steel tuning fork", "He strikes the fork on his knee.", "He strikes the tuning fork on his knee"),
    ("the rolling pin, a worn beechwood rolling pin with one chipped handle", "He leans his weight into the worn pin.", "into the worn rolling pin"),
    ("the old baseball bat, a scuffed ash baseball bat", "He swings the bat at the tin.", "He swings the baseball bat at"),
    ("the piggy bank, a pink china piggy bank", "He shakes the bank beside his ear.", "He shakes the piggy bank beside"),
    ("the key ring, a heavy iron key ring with five keys", "He drops the ring on the floor.", "He drops the key ring on")])
def test_oyuncagin_adi_olayda_da_tam_yazilir(esya, olay, yeni):
    """"He sets the soldier on the shelf" (2 Ocak): kısa adı gerçek asker, at, çatal çizdiriyor; "the soldier" başka bir insan sanılıp kişi soruları da düşüyordu."""
    bas = "A man in his sixties, wavy white hair, wearing a grey wool sweater, black trousers, and brown shoes. A wide workshop, wooden shelves, and a stone floor."
    son = cizilir(f"{bas} Key object: {esya}. {olay} ||| {bas} He smiles.").split(" ||| ")[0]
    assert yeni in son, son
    # filmde gerçeği de varsa söz değişmez
    gercek = cizilir(f"{bas} Key object: {esya}. {olay} Outside, a real {esya.split(',')[0].split()[-1]} waits. ||| {bas} He smiles.").split(" ||| ")[0]
    assert yeni not in gercek, gercek


@pytest.mark.parametrize("esya, olay", [
    ("the music box, a small walnut music box", "He tapes the last box shut."), ("the key ring, a heavy iron key ring", "He holds up the ring of keys."), ("the bird house, a small pine bird house", "He walks back to his house.")])
def test_baska_kutu_ve_ev_birlesik_adi_almaz(esya, olay):
    bas = "A man in his sixties, wavy white hair, wearing a grey wool sweater, black trousers, and brown shoes. A wide workshop, wooden shelves, and a stone floor."
    assert olay[:-1] in cizilir(f"{bas} Key object: {esya}. He lifts {esya.split(',')[0]}. ||| {bas} {olay}")


def test_kirpi_kadinin_degil_mozaigin_yuzunde_yurur():
    """"The hedgehog runs straight across the face and stops on the nose" (Zeugma, 2 Ocak): yüz yerdeki mozaiğindir."""
    bas = "A woman in her thirties, sun-bleached braid, wearing a navy tank top, khaki trousers, and brown boots. A sunken Roman mosaic floor in Zeugma, scaffolding, and a canvas roof."
    kirpi = "Second character: the hedgehog, a tiny brown hedgehog with a white belly."
    son = cizilir(f"{bas} The woman wipes the dust from the stones, and an eye looks up at her. ||| {bas} {kirpi} The hedgehog runs straight across the face and stops on the nose. ||| {bas} {kirpi} She lays her hat on its side.").split(" ||| ")
    assert "a mosaic eye looks up at her" in son[0], son[0]
    assert "across the mosaic face and stops on the mosaic nose" in son[1], son[1]


def test_bezi_indiren_hirsizdir_calinan_piyanodur():
    """"He kneels, pulls down the cloth, and drinks" (Kyoto, 1868): ağzında bez olan hırsızdır, torun değil. "His fingers wander over the strings" (kör akortçu, 2 Ocak): teller piyanonundur."""
    bas = "An old widow of sixty-eight, straight back, white hair cut at the shoulders, wearing a black silk kimono and white socks. A wooden house in Kyoto in 1868, sliding paper doors, and a small garden."
    hirsiz = "Second character: the burglar, a skinny man of twenty-five with a cloth over his mouth, wearing a dark blue jacket and straw sandals."
    torun = "Third character: the grandson, a boy of seven with a topknot, wearing a grey kimono."
    son = cizilir(f"{bas} The widow pours a cup of tea. ||| {bas} {hirsiz} {torun} The burglar slides the door open. The grandson stands behind him. ||| {bas} {hirsiz} {torun} He kneels, pulls down the cloth, and drinks.").split(" ||| ")[2]
    assert "The burglar kneels, pulls down the cloth" in son, son
    bas = "A man in his sixties, blind, closed eyelids, wavy white hair, wearing a grey wool sweater, black trousers, and black shoes. A piano workshop, open grand pianos, and racks of felt hammers."
    son = cizilir(f"{bas} He listens. ||| {bas} His fingers wander over the strings and stop at one. ||| {bas} He sits down and plays a single chord.").split(" ||| ")
    assert "over the strings of the piano" in son[1] and "a single chord on the piano" in son[2], son


_HOI_AN = ("A woman of twenty-eight, light brown skin, curly black hair, wearing a yellow rain jacket, denim shorts, and brown sandals. A narrow canal lane in old Hoi An, silk lanterns, and wooden boats.",
           "Second character: the lantern maker, a thin old man of eighty with long fingernails, wearing a brown silk shirt and loose trousers.", "Third character: the duck, a white duck with a crooked beak.",
           "Key object: the lantern, a round red silk lantern.")


def test_suda_yuzen_kirmizi_top_fenerdir_tislayan_ordek_degildir():
    """"The duck pushes the red ball farther away", "The old man lights it anyway. It hisses and glows" (Hoi An, 2 Ocak): suya top çiziliyor, "The duck hisses and glows" yazılıyordu."""
    bas, usta, ordek, fener = _HOI_AN
    son = cizilir(f"{bas} {ordek} {fener} The lantern falls from its hook. The duck jumps into the water after it. ||| {bas} {usta} {ordek} {fener} She stretches her arm. The duck pushes the red ball farther away with its beak. ||| "
                  f"{bas} {usta} {ordek} {fener} She pulls it out, and water runs from the silk. The lantern maker lights it anyway. It hisses and glows.").split(" ||| ")
    assert "pushes the lantern farther away" in son[1], son[1]
    assert "She pulls the lantern out" in son[2] and "lights the lantern anyway. It hisses and glows." in son[2], son[2]


def test_yukselen_cati_kus_evinindir_asilan_parmak_degildir():
    """"He hits his thumb with the hammer. He looks at the roof. ||| He hangs it on the hook" (2 Ocak): kuş evi karede yoktu, kancaya parmak asılıyordu."""
    bas = "A man in his sixties, thick grey moustache, wearing a faded checked shirt, suspenders, and brown corduroy trousers. A shed behind a farmhouse, hanging garlic, and a wooden workbench."
    ev = "Key object: the birdhouse, a small wooden birdhouse with a round hole."
    son = cizilir(f"{bas} {ev} He files the round hole and tries it with his thumb. ||| {bas} He hits his thumb with the hammer and puts it in his mouth. He looks at the roof. It sits crooked. ||| "
                  f"{bas} {ev} He hangs it on the hook and steps back. A sparrow lands on the roof, looks in, and goes inside.").split(" ||| ")
    assert ev in son[1] and "the roof of the birdhouse" in son[1], son[1]
    assert "He hangs the birdhouse on the hook" in son[2], son[2]


def test_yine_calan_adamin_akordeonu_ipi_cekilen_can_karede_durur():
    """"The man plays again, up to his knees in water" (yalakta akordeon, 2 Ocak), "She runs out onto the gallery and pulls the rope" (fenercinin karısı, 2 Ocak)."""
    bas = "A man in his thirties, long brown hair in a bun, wearing an orange down jacket, black trousers, and red boots. A stone village square in the mountains, a wooden water trough, and a church wall."
    calgi, koc = "Key object: the accordion, an old red accordion with pearl keys.", "Second character: the ram, a big white ram with curled horns."
    son = cizilir(f"{bas} {koc} {calgi} The man sits on the trough and opens the accordion. ||| {bas} {koc} The ram stops in front of him and chews. The man plays again, up to his knees in water.").split(" ||| ")
    assert calgi in son[1] and "The man plays the accordion again" in son[1], son[1]
    bas = "An old lighthouse keeper's wife of seventy-five, silver braid, wearing a thick black shawl, a grey dress, and wool stockings. A lighthouse gallery in 1872, an iron railing, and a great glass lens."
    can = "Key object: the bell, a green bronze bell with a rope."
    son = cizilir(f"{bas} The light stands still. She runs out onto the gallery and pulls the rope with both hands. ||| {bas} {can} She lays her hand on the bell, and it falls silent.").split(" ||| ")
    assert can in son[0] and "pulls the rope of the bell" in son[0], son[0]


def test_agzindaki_mektup_degil_kursun_harftir():
    """"Key object: the letter, a small lead letter block ... She crawls out with the letter between her teeth" (1555'te matbaa, 2 Ocak)."""
    bas = "A girl of eight, messy red braids, wearing a brown wool dress, a linen apron, and wooden shoes. A printing house in Antwerp in 1555, a big wooden press, and sheets hung on strings."
    son = cizilir(f"{bas} Key object: the letter, a small lead letter block. She crawls out with the letter between her teeth. ||| {bas} She climbs onto the stool.").split(" ||| ")[0]
    assert "with the lead letter block between her teeth" in son, son
    son = cizilir(f"{bas} Key object: the letter, a folded yellow letter with a red seal. She crawls out with the letter between her teeth. ||| {bas} She climbs onto the stool.").split(" ||| ")[0]
    assert "with the letter between her teeth" in son, son


def test_taranan_sac_adamin_degil_keman_yayinindir():
    """"He holds the stick over the flame ... He combs the white hair ... He draws the bow across his own forearm" (yay ustası, 2 Ocak): adam kendi saçını tarıyor, son karede okçu yayı çiziliyordu."""
    bas = "A man in his fifties, hollow cheeks, grey ponytail, wearing a black turtleneck, a leather apron, and grey jeans. A narrow violin bow workshop, bundles of horsehair, and a gas flame."
    yay = "Key object: the bow, a dark wooden violin bow with an ivory tip."
    son = cizilir(f"{bas} He holds the stick over the flame and bends it against his knee. ||| {bas} He combs the white hair and ties it with a red thread. ||| {bas} {yay} He draws the bow across his own forearm.").split(" ||| ")
    assert "the stick of the violin bow" in son[0] and yay in son[0], son[0]
    assert "combs the white hair of the violin bow" in son[1], son[1]
    assert "draws the violin bow across" in son[2], son[2]


def test_pastaya_yazilan_ad_ve_mumu_kulakligin_fincani():
    """"He squeezes a name onto it ... He lights the candle" (gemi aşçısı), "the cup slides off her head" (radyo teleskobu, 2 Ocak): pasta karede yoktu, kafasından çay fincanı kayıyordu."""
    bas = "A man in his thirties, close-cropped hair, wearing a white chef's jacket, a blue headscarf, and black trousers. A cramped ship's galley, swinging ladles, and a round porthole."
    pasta = "Key object: the cake, a small round cake with one candle."
    son = cizilir(f"{bas} {pasta} The ship leans, and the cake slides along the counter. ||| {bas} He squeezes a name onto it, letter by letter. ||| {bas} He lights the candle and shields it with his palm.").split(" ||| ")
    assert "a name onto the cake" in son[1] and pasta in son[1], son[1]
    assert "the candle on the cake" in son[2] and pasta in son[2], son[2]
    bas = "A woman in her forties, strong jaw, shaved head, wearing an orange jumpsuit and white sneakers. A radio telescope control room, old screens, and a wide window."
    kulaklik = "Key object: the headphones, large old black headphones with a coiled cord."
    son = cizilir(f"{bas} She presses one ear cup closer and lifts a finger. ||| {bas} She pulls the cord so far that the cup slides off her head. ||| {bas} {kulaklik} She takes the headphones off.").split(" ||| ")
    assert "one ear cup of the headphones" in son[0] and kulaklik in son[0], son[0]
    assert "the ear cup slides off her head" in son[1], son[1]


def test_kartalin_biraktigi_caydanlik_devrilen_peynir():
    """"The eagle snatches the kettle. ||| It lands on the wall and lets go. The woman catches it" (Hive), "The nun puts out her foot, and it tips over and spins" (Évora, 2 Ocak)."""
    bas = "A woman of thirty-five, wind-burned cheeks, two black braids, wearing a turquoise padded coat, a wide orange belt, and brown felt boots. A dusty bazaar street in old Khiva, clay walls, and a tall blue minaret."
    kartal, cay = "Second character: the eagle, a big brown eagle with a leather hood.", "Key object: the kettle, a dented copper kettle."
    son = cizilir(f"{bas} {kartal} {cay} The eagle shoots down and snatches the kettle by its handle. ||| {bas} {kartal} It lands on the wall and lets go. The woman catches it against her chest.").split(" ||| ")[1]
    assert "The eagle lands on the wall and lets go of the kettle. The woman catches the kettle against her chest." in son and cay in son, son
    bas = "A man in his fifties, white stubble, wearing a straw hat, a blue work shirt, grey trousers, and green rubber boots. A cobbled square in old Évora, whitewashed arches, and a stone fountain."
    rahibe, peynir = "Second character: the nun, a short nun of seventy with round glasses, wearing a black habit and a white veil.", "Key object: the cheese, a big yellow wheel of cheese."
    son = cizilir(f"{bas} {peynir} The cheese rolls off the cart and hops over the cobbles. ||| {bas} {rahibe} The nun puts out her foot, and it tips over and spins.").split(" ||| ")[1]
    assert "puts out her foot, and the cheese tips over and spins" in son and peynir in son, son


def test_adi_anilmayan_torun_zamirinden_bilinir():
    """"The samurai throws his head back and laughs, and she climbs on his back" (1651'de samuray, keşiş ve torunu, 2 Ocak): kızın adı o sahnede hiç geçmiyordu."""
    bas = "An old samurai of seventy, one blind eye, thin white topknot, wearing a faded indigo kimono, grey hakama trousers, and straw sandals. A mountain temple courtyard in 1651, a huge bronze bell, and a raked gravel garden."
    kesis, kiz = "Second character: the monk, a young shaven monk of twenty, wearing a saffron robe.", "Third character: the granddaughter, a girl of six with a red ribbon, wearing a padded blue kimono."
    son = cizilir(f"{bas} {kesis} {kiz} The granddaughter steps over the branch. ||| {bas} {kesis} {kiz} The monk swings the beam. The samurai throws his head back and laughs, and she climbs on his back. "
                  "Medium wide shot, side view, slow dolly-in, all three of them whole in the frame.").split(" ||| ")[1]
    assert "and the granddaughter climbs on his back" in son, son


def test_saatin_kollari_insan_eli_degil_radyodaki_kadin_karede_degil():
    """"He closes the lid. The hands begin to move" (saatçi), "A woman's voice reads names" (kulübede radyo dinleyen balıkçı, 2 Ocak): karede kopuk eller ve kulübede bir kadın çiziliyordu."""
    bas = "A man in his sixties, bushy white eyebrows, wearing a brown cardigan, a white shirt, and grey trousers. A small clock repair counter, trays of tiny gears, and a brass lamp."
    saat = "Key object: the alarm clock, a round red alarm clock with two bells."
    son = cizilir(f"{bas} {saat} He shakes the clock next to his ear. ||| {bas} He closes the lid. The hands begin to move, rattling softly.").split(" ||| ")[1]
    assert "The hands of the alarm clock begin to move" in son and saat in son, son
    son = cizilir(f"{bas} {saat} He shakes the clock next to his ear. ||| {bas} A woman's voice reads names, one after another. His spoon stops over the soup.").split(" ||| ")[1]
    assert "A voice reads names, one after another." in son and "woman" not in son, son
    radyo = "Key object: the radio, a small old transistor radio with a broken antenna."
    son = cizilir(f"{bas} {radyo} He turns the radio toward the window. ||| {bas} A woman's voice reads names, one after another.").split(" ||| ")[1]
    assert "A voice from the radio reads names" in son, son


def test_ipi_cigneyen_lama_ve_gaydasini_calan_adam():
    """"The llama chews on the string" (Cusco'da koli), "It shoots between his legs and has the sausage ... plays them something slow" (Edinburgh'da tilki, 2 Ocak): koli, tilki ve gayda karede yoktu."""
    bas = "A man of twenty-five, round face, wearing a red poncho, brown trousers, and leather sandals. A stone stairway in old Cusco, Inca walls, and wooden balconies."
    lama, koli = "Second character: the llama, a white llama with a red tassel in each ear.", "Key object: the parcel, a square brown parcel tied with string."
    son = cizilir(f"{bas} {lama} The llama blocks the stairs and chews on the string. ||| {bas} {lama} {koli} The parcel bounces down the steps.").split(" ||| ")[0]
    assert "chews on the string of the parcel" in son and koli in son, son
    bas = "A woman in her forties, freckled, flaming red hair in a knot, wearing a green waxed jacket, a tweed skirt, and brown boots. A steep alley in old Edinburgh, wet cobblestones, and iron lamps."
    gaydaci, tilki = "Second character: the piper, a stout man of sixty with a red nose, wearing a tartan kilt and a black jacket.", "Third character: the fox, a skinny red fox with a white tail tip."
    kadraj = "Medium wide shot, side view, slow dolly-in, all three of them whole in the frame."
    son = cizilir(f"{bas} {gaydaci} {tilki} The fox sniffs at the piper. ||| {bas} {gaydaci} {tilki} It shoots between his legs and has the sausage. He spins around twice, and his kilt spins with him. The woman closes her umbrella. {kadraj} ||| "
                  f"{bas} {gaydaci} {tilki} They find it on the cathedral steps with three cubs. The piper lowers his fists. He sits down on the lowest step and plays them something slow. {kadraj}").split(" ||| ")
    assert "The fox shoots between the piper's legs" in son[1] and "The piper spins around twice" in son[1], son[1]
    assert "They find the fox on the cathedral steps with three cubs" in son[2] and "plays them something slow on the bagpipes" in son[2], son[2]


def test_bicakla_cizilen_goz_kadinin_degil_maskenindir():
    """"She scratches the second eye with the tip of the knife ... A thin red line runs over the cheek" (ağaç maske oyan kadın, 2 Ocak): kadın bıçakla kendi gözünü çiziyor, yanağından kan akıyordu."""
    bas = "A woman in her fifties, wide cheekbones, grey braid, wearing a sealskin parka, a knitted hat, and fur mittens. A snow shelter at night, a stone lamp, and a pile of furs."
    maske = "Key object: the mask, a carved driftwood mask with one eye."
    son = cizilir(f"{bas} She rubs seal oil into the wood with her thumb. ||| {bas} She scratches the second eye with the tip of the knife. The blade slips. A thin red line runs over the cheek. ||| "
                  f"{bas} {maske} She holds the mask in front of her face.").split(" ||| ")
    assert "into the mask with her thumb" in son[0] and maske in son[0], son[0]
    assert "the second eye of the mask" in son[1] and "over the cheek of the mask" in son[1] and maske in son[1], son[1]


@pytest.mark.parametrize("esya, once, sonra, yeni", [
    ("the wrench, a long steel wrench", "She sets the wrench on the bolt.", "The bolt gives with a crack. She keeps turning, slower now.", "She keeps turning the wrench, slower now."),
    ("the brush, a thick ink brush with a bamboo handle", "She loads the brush and holds it above the paper skin.", "She pulls a single black stroke around the curve without lifting her hand.", "a single black stroke with the brush around the curve"),
    ("the dough, a soft round ball of white dough", "She throws the dough once above her head and catches it on her knuckles. A hole opens. She closes it with two fingers.", "She lays it over the cushion and presses it against the hot wall.",
     "She lays the dough over the cushion")])
def test_isi_suren_alet_ve_hamur_sonraki_sahnede_de_karede(esya, once, sonra, yeni):
    """Asansör ustasının anahtarı, fenercinin fırçası, tandırcının hamuru (2 Ocak): iş sürüyor, eşya karede yoktu."""
    bas = "A woman in her thirties, curly ponytail, wearing a navy jumpsuit, a tool belt, and brown boots. A narrow workshop, thick steel cables, and a huge wheel."
    son = cizilir(f"{bas} Key object: {esya}. {once} ||| {bas} {sonra}").split(" ||| ")[1]
    assert yeni in son and f"Key object: {esya}." in son, son


def test_akintinin_goturdugu_legende_yavru_vardir():
    """"The puppy drifts past in the basin. ||| The current pulls it around the corner" (Hanoi'de sel, 2 Ocak)."""
    bas = "A woman of nineteen, long black hair, wearing a white school dress, a grey raincoat, and brown sandals. A flooded street in old Hanoi, yellow shop houses, and tangled vines."
    yavru, legen = "Second character: the puppy, a small brown puppy with white paws.", "Key object: the basin, a large blue plastic basin."
    son = cizilir(f"{bas} {yavru} {legen} The puppy drifts past in the basin and barks at the rain. ||| {bas} {yavru} The current pulls it around the corner. The woman throws her raincoat over the vine.").split(" ||| ")[1]
    assert "The current pulls the basin with the puppy in it around the corner" in son and legen in son, son


def test_eski_olan_yabanci_degil_ressamin_elidir():
    """"The boy slides his own hand under the old one", "dips the boy's thumb in the blue" (Mısır'da duvar ressamı ve çırağı, 2 Ocak)."""
    bas = "A boy of eight, thin, shaved head, wearing a short white linen kilt and a blue bead bracelet. A tomb chamber in ancient Egypt, high walls, and small oil lamps."
    ressam = "Second character: the painter, a lean man of sixty with shaking hands, wearing a long white kilt and a reed belt."
    son = cizilir(f"{bas} {ressam} The painter's hand shakes, and the line runs off. The boy slides his own hand under the old one. ||| {bas} {ressam} The painter dips the boy's thumb in the blue and presses it into the corner.").split(" ||| ")
    assert "under the painter's hand" in son[0], son[0]
    assert "the boy's thumb in the blue paint and presses" in son[1], son[1]


def test_ascinin_verdigi_kisi_asci_degil_kacak_kizdir():
    """"The captain hangs the compass around her neck. The cook gives her the biggest spoon" (1715'te korsan, 2 Ocak): iki kadından hangisi olduğu yazmıyordu."""
    bas = "An old pirate captain of sixty-six, grey dreadlocks, wearing a faded purple coat, a red sash, and black boots. The deck of a wooden ship in 1715, a broken mast, and coils of rope."
    asci, kiz = "Second character: the cook, a round woman of fifty, wearing a stained apron over a grey dress.", "Third character: the stowaway, a girl of ten with cropped hair, wearing an oversized sailor shirt."
    son = cizilir(f"{bas} {asci} {kiz} The cook pulls the stowaway out of a barrel. ||| {bas} {asci} {kiz} The captain hangs the compass around her neck. The cook gives her the biggest spoon. "
                  "Medium wide shot, side view, slow dolly-in, all three of them whole in the frame.").split(" ||| ")[1]
    assert "around the stowaway's neck. The cook gives the stowaway the biggest spoon." in son, son


def test_ilk_cumlede_it_denen_esya_adiyla_yazilir():
    """"He squeezes it slowly over the bucket" (sünger avcısının ilk sahnesi) ve "He trims the edges with curved scissors, turning it like a loaf" (2 Ocak): sünger iki karede de yoktu."""
    bas = "A man in his fifties, curly grey hair, wearing an open denim shirt, rope sandals, and rolled white trousers. A sponge diver's shed, shelves, and an old brass helmet."
    sunger = "Key object: the sponge, a big dripping yellow sea sponge."
    son = cizilir(f"{bas} He squeezes it slowly over the bucket. Grey water runs out. ||| {bas} He trims the edges with curved scissors, turning it like a loaf. ||| {bas} {sunger} He presses the sponge against his cheek.").split(" ||| ")
    assert "He squeezes the sponge slowly over the bucket" in son[0] and sunger in son[0], son[0]
    assert "the edges of the sponge with curved scissors" in son[1] and sunger in son[1], son[1]


def test_eskiden_mirildanan_anne_karede_degildir():
    """"She plays three notes of something her mother hummed" (arp onaran nine, 2 Ocak): yanına bir kadın çiziliyordu; filmde annesi varsa söz kalır."""
    bas = "A woman in her sixties, pale blue eyes, a long white plait, wearing a cream jumper and a brown wool skirt. A cottage kitchen, a turf fire, and a stone floor."
    son = cizilir(f"{bas} She plays three notes of something her mother hummed. ||| {bas} She smiles at the song her father sang, and the fire leans in.").split(" ||| ")
    assert "She plays three notes." in son[0] and "mother" not in son[0], son[0]
    assert "She smiles at the song, and the fire" in son[1], son[1]


def test_yumurtadaki_atli_resimdir_duvardaki_golgesidir():
    """"A horseman appears under the tip, no bigger than a grain of rice. ||| The riders begin to gallop over the wall" (minyatürcü kadın, 2 Ocak): odaya gerçek bir atlı çiziliyordu."""
    bas = "A woman in her forties, strong nose, black curls, wearing a grey smock, blue jeans, and white sneakers. A miniature painter's studio, tiny pots of colour, and a low desk."
    yumurta = "Key object: the egg, a hollow white ostrich egg."
    son = cizilir(f"{bas} {yumurta} She blows a hair off the egg. ||| {bas} A horseman appears under the tip, no bigger than a grain of rice. ||| {bas} {yumurta} She lights the candle inside the egg. The riders begin to gallop over the wall.").split(" ||| ")
    assert "A tiny painted horseman appears on the egg under the tip" in son[1] and yumurta in son[1], son[1]
    assert "The shadows of the painted riders begin to gallop over the wall" in son[2], son[2]


def test_muzu_alan_maymun_beslenen_fok_soluk_verilen_tay():
    """"It takes the banana and keeps the key" (Zanzibar), "feeds it with the last one" (Bergen), "He blows into its nostrils" (bozkır, 2 Ocak)."""
    bas = "A man of thirty, gold-rimmed glasses, wearing a mint green suit, a white shirt, and brown loafers. A narrow spice street in old Zanzibar, carved doors, and piles of cloves."
    maymun = "Second character: the monkey, a small grey monkey with a red waistcoat."
    son = cizilir(f"{bas} {maymun} The monkey sits down on the top of a door. ||| {bas} {maymun} It takes the banana and runs. The man climbs onto a sack.").split(" ||| ")[1]
    assert "The monkey takes the banana and runs" in son, son
    bas = "A woman of fifty, short blond hair, wearing a blue rain suit and yellow boots. A wooden wharf in old Bergen, tilted red houses, and stacked barrels."
    fok = "Second character: the seal, a fat grey seal with long whiskers."
    son = cizilir(f"{bas} {fok} Fish jump everywhere. The seal does not know where to look first. ||| {bas} {fok} She sits on the overturned crate and feeds it with the last one. The seal burps.").split(" ||| ")[1]
    assert "feeds the seal with the last fish" in son, son
    bas = "An old horse doctor of seventy, sparse grey beard, wearing a long blue quilted robe, a fur hat, and brown boots. A camp on the steppe in 1220, round white tents, and a smoking fire pit."
    tay = "Key object: the foal, a wet newborn black foal."
    son = cizilir(f"{bas} {tay} The doctor rubs the foal with a handful of hay. ||| {bas} He blows into its nostrils. Its ribs rise.").split(" ||| ")[1]
    assert "He blows into the foal's nostrils" in son and tay in son, son


def test_burnuna_vurulan_kuklaci_ipi_kuklanin_eline_baglar():
    """"He ties a string to each hand. One arm jerks up and hits him on the nose", "Somewhere outside a child stops walking" (Prag'da kukla oymacısı, 2 Ocak)."""
    bas = "A man in his forties, sandy beard, wearing a blue work coat, a wool cap, and fingerless gloves. A puppet carver's cellar, hanging strings, and a small window at street level."
    kukla = "Key object: the puppet, a small wooden puppet of a red devil with a hooked nose."
    ilk = cizilir(f"{bas} {kukla} He carves a last curl off the chin and blows. The devil grins up at him. ||| {bas} {kukla} The puppet bows.").split(" ||| ")[0]
    assert "the chin of the puppet" in ilk and "The puppet grins up at him" in ilk, ilk
    son = cizilir(f"{bas} {kukla} He ties a string to each hand. One arm jerks up and hits him on the nose. ||| {bas} {kukla} The puppet stands up on the bench. It bows to the window. Somewhere outside a child stops walking.").split(" ||| ")
    assert "to each hand of the puppet" in son[0] and "hits him on the nose." in son[0], son[0]
    assert "child" not in son[1] and "bows to the window" in son[1], son[1]


def test_hindistan_cevizinin_yarisi_ve_bandoneonun_dugmesi():
    """"She drinks from one half ... scrapes the white flesh ... the empty shell" (Samoa) ve "He plays with his foot tapping" (Buenos Aires, 2 Ocak): ana eşya o karelerde yoktu."""
    bas = "A woman in her thirties, broad shoulders, wearing a yellow sleeveless dress and barefoot. An open kitchen hut by the sea, woven mats, and a fire pit."
    ceviz = "Key object: the coconut, a hairy brown coconut with three dark holes."
    son = cizilir(f"{bas} {ceviz} She shakes the coconut at her ear. ||| {bas} She drinks from one half, and it drips down her chin. ||| {bas} She holds the empty shell over the smoke and looks through the three holes.").split(" ||| ")
    assert "drinks from one half of the coconut" in son[1] and ceviz in son[1], son[1]
    assert "the empty shell of the coconut over the smoke" in son[2] and ceviz in son[2], son[2]
    bas = "A man in his seventies, slick silver hair, thin moustache, wearing a pinstriped waistcoat, a white shirt, and black trousers. A tango hall before opening, a scratched dance floor, and red curtains."
    calgi = "Key object: the bandoneon, a worn black bandoneon with pearl buttons."
    son = cizilir(f"{bas} {calgi} He unfolds the bandoneon on his knee. ||| {bas} He plays with his foot tapping and his eyes shut. ||| {bas} He lets the last note fall together with the bellows.").split(" ||| ")
    assert "He plays the bandoneon with his foot tapping" in son[1] and calgi in son[1], son[1]
    assert "the bellows of the bandoneon" in son[2] and calgi in son[2], son[2]


def test_denenen_kahverengi_goz_baykusun_cam_gozudur():
    """"She tries a brown eye, then a yellow one ... presses the yellow eye in" (doldurulmuş hayvan onaran kadın, 2 Ocak): kadının gözüne el sürdürüyordu."""
    bas = "A woman in her fifties, grey bob, wearing a plaid flannel shirt and brown overalls. A taxidermy restorer's room in a museum, wooden drawers, and a tall lamp."
    baykus = "Key object: the owl, a stuffed snowy owl with one missing eye."
    son = cizilir(f"{bas} {baykus} She brushes the owl with a toothbrush. ||| {bas} She tries a brown eye, then a yellow one. ||| {bas} {baykus} She presses the yellow eye in and steps back.").split(" ||| ")
    assert "a brown glass eye on the owl, then a yellow one" in son[1] and baykus in son[1], son[1]
    assert "the yellow glass eye into the owl and steps back" in son[2], son[2]


def test_isiran_deve_ve_kovadan_kacan_ahtapot():
    """"It bites. The melon bursts" (Buhara) ve "The octopus lifts the lid and climbs over the rim. ||| It slides down the steps" (Valletta, 2 Ocak): ısıran ve kayan hayvan karede yoktu."""
    bas = "A man of forty, thick black beard, wearing a quilted green robe, a square black cap, and tall brown boots. A caravan gate in old Bukhara, mud-brick towers, and a well."
    cambaz, deve = "Second character: the juggler, a wiry girl of sixteen with a painted face, wearing striped trousers.", "Third character: the camel, a shaggy brown camel with a bell."
    son = cizilir(f"{bas} {cambaz} {deve} The juggler throws three apples. The camel stretches its neck. ||| {bas} {cambaz} {deve} The man throws the juggler his melon. The camel turns its head slowly after it. ||| "
                  f"{bas} {cambaz} {deve} It bites. The melon bursts.").split(" ||| ")[2]
    assert "The camel bites. The melon bursts." in son, son
    bas = "A woman in her sixties, brown wrinkled face, black headscarf, wearing a black dress and a blue apron. A harbor stairway in old Valletta, honey-colored walls, and painted boats."
    ahtapot, denizci, kova = "Second character: the octopus, a small orange octopus with curling arms.", "Third character: the sailor, a skinny young man wearing a striped shirt and white trousers.", "Key object: the bucket, a dented tin bucket with a wooden lid."
    son = cizilir(f"{bas} {ahtapot} {denizci} {kova} The octopus lifts the lid and climbs over the rim. The woman argues with the sailor. ||| {bas} {denizci} It slides down the steps, one by one. The sailor jumps after it and slips.").split(" ||| ")
    assert "lifts the lid of the bucket and climbs over the rim" in son[0], son[0]
    assert "The octopus slides down the steps, one by one." in son[1] and ahtapot in son[1], son[1]


def test_geminin_ejderha_basi_oymadir_gemi_ustasi_yabanci_degil():
    """"The builder strokes the planks", "one hand on the dragon's neck" (Viking gemi ustası, 2 Ocak): kişi sorusu düşüyor, karede canlı ejderha çıkabiliyordu."""
    bas = "An old Viking shipbuilder of seventy, grey braided beard, wearing a brown wool tunic, a leather belt, and fur boots. A beach by a fjord in 900, logs on the sand, and a half-built hall."
    torun, sef, gemi = "Second character: the granddaughter, a girl of eight with red hair, wearing a green wool dress.", "Third character: the chief, a huge man of forty, wearing a blue cloak.", "Key object: the ship, a long wooden ship with a carved dragon head."
    son = cizilir(f"{bas} {torun} {sef} The builder strokes the planks with a flat hand. The girl sits inside and calls out where the light comes in. ||| {bas} {torun} {sef} The chief kicks the side. It answers with a deep hum. ||| "
                  f"{bas} {torun} {sef} {gemi} They push. It slides over the logs, and the water takes it. The girl stands in front with one hand on the dragon's neck.").split(" ||| ")
    assert "The shipbuilder strokes" in son[0] and "sits inside the ship and" in son[0] and gemi in son[0], son[0]
    assert "kicks the side of the ship" in son[1] and gemi in son[1], son[1]
    assert "They push the ship. It slides" in son[2] and "on the neck of the carved dragon head" in son[2], son[2]


def test_yuvarlanan_kutunun_pesinden_kosulur_papaganin_degil():
    """"It pulls the cord loose. The box rolls down the street, and she runs after it" (Lizbon'da kurye, 2 Ocak): "runs after the parrot" yazılıyor, kutunun kapağı da sahipsiz kalıyordu."""
    bas = "A woman in her thirties, short curly hair, wearing a yellow raincoat, a blue scarf, and white sneakers. A steep street in old Lisbon, tiled walls, and tram rails."
    firinci, papagan, kutu = "Second character: the baker, a broad man of fifty, wearing a white apron over a grey shirt.", "Third character: the parrot, a green parrot with a yellow head.", "Key object: the hatbox, a round striped hatbox with a cord."
    son = cizilir(f"{bas} {firinci} {papagan} {kutu} The woman balances the hatbox on one hand. The parrot lands on the lid. ||| {bas} {firinci} {kutu} It pulls the cord loose. The box rolls down the street, and she runs after it. ||| "
                  f"{bas} {firinci} {papagan} He lifts the lid. The parrot puts its head inside.").split(" ||| ")
    assert "The parrot pulls the cord loose. The hatbox rolls down the street, and she runs after it." in son[1] and "the parrot, a green" in son[1], son[1]
    assert "He lifts the lid of the hatbox" in son[2] and kutu in son[2], son[2]


def test_agin_dugumu_kaydin_dugumu_semsiyenin_yapragi():
    """"She ties knot after knot" (ağ onaran nine), "lets the knots slide through his fingers" (İnka valisi), "He adds petals with two fingers. A drop falls on his bare knee" (şemsiye boyacısı, 2 Ocak): ana eşya o karelerde yoktu."""
    bas = "A woman in her seventies, sun-dark skin, white hair under a blue scarf, wearing a grey dress and a brown knitted vest. A small harbor wall, wooden poles, and an upturned boat."
    ag = "Key object: the net, a yellow fishing net with cork floats."
    son = cizilir(f"{bas} {ag} She finds the hole with her toes. ||| {bas} She ties knot after knot with a wooden needle. ||| {bas} She throws the end over her shoulder like a shawl.").split(" ||| ")
    assert "the hole of the net with her toes" in son[0], son[0]
    assert "knot after knot in the net with a wooden needle" in son[1] and ag in son[1], son[1]
    assert "the end of the net over her shoulder" in son[2] and ag in son[2], son[2]
    bas = "A boy of twelve, black hair to his chin, wearing a short woven tunic, a feather band, and straw sandals. A mountain road in the Andes in 1500, a wooden gate, and stone steps."
    vali, ipler = "Second character: the governor, a stern man of forty with gold ear discs, wearing a red cloak.", "Key object: the cords, a bundle of knotted colored cords."
    son = cizilir(f"{bas} {vali} {ipler} The boy holds out the cords. ||| {bas} {vali} The governor lets the knots slide through his fingers and goes pale.").split(" ||| ")[1]
    assert "lets the knots of the cords slide" in son and ipler in son, son
    bas = "A man in his sixties, bald, warm wrinkles, wearing a loose indigo shirt and rolled black trousers. An umbrella maker's yard, bamboo ribs drying, and a row of paint pots."
    semsiye = "Key object: the umbrella, a big white paper umbrella with a bamboo handle."
    son = cizilir(f"{bas} {semsiye} He spins the umbrella with his foot and holds the brush still. ||| {bas} He adds petals with two fingers. A drop falls on his bare knee.").split(" ||| ")[1]
    assert "He adds petals on the umbrella with two fingers. A drop of paint falls on his bare knee." in son and semsiye in son, son


def test_kaliptan_cikan_hamur_ciceginin_ve_biberonun_adi_kareye_girer():
    """"A flower falls out into her palm" (Japon şekerci), "The lamb drinks" (biberon), "He strikes the spot" (çelik davul ustası), "takes a second spoon" (çeşnici, 2 Ocak): hamur çiçek gerçek çiçek çiziliyor, eşya karede kalmıyordu."""
    bas = "An old woman with grey hair in a bun, wearing a blue linen apron and brown shoes. The workshop is a small wooden room with a low table and one window."
    kuzu, kedi = "Second character: the lamb, a small white lamb with black ears.", "Second character: the cat, a grey striped cat with green eyes."
    for yan, esya, once, sonra, beklenen in (
            ("", "the mold, a small carved wooden mold.", "She presses pink dough into the mold.", "A flower falls out into her palm.", "A pink dough flower falls out of the mold into her palm."),
            ("", "the drum, a round shiny steel drum.", "She finds a dent on the drum and a spot of rust.", "She strikes the spot with a small hammer.", "She strikes the spot on the drum with a small hammer."),
            ("", "the drum, a round shiny steel drum.", "She wipes the drum.", "She plays the same four notes again.", "She plays the same four notes on the drum again."),
            (kuzu, "the bottle, a glass milk bottle with a rubber teat.", "She fills the bottle with milk.", "The lamb drinks and wags its tail.", "The lamb drinks from the bottle and wags its tail."),
            ("", "the bowl, a wide clay bowl of lentil soup.", "She tastes the soup in the bowl.", "She takes a second spoon and nods.", "She takes a second spoonful from the bowl and nods."),
            (kedi, "the ring, a thin gold ring with a red stone.", "She holds the ring.", "Key object: the ring, a thin gold ring with a red stone. The cat drops the ring. She kisses it on the head.", "She kisses the cat on the head.")):
        ilk, son = cizilir(f"{bas} {yan} Key object: {esya} {once} ||| {bas} {yan} {sonra}").split(" ||| ")
        assert beklenen in son and f"Key object: {esya}" in son, son
        assert cizilir(f"{ilk} ||| {son}") == f"{ilk} ||| {son}"


def test_kazanin_kapagi_ve_yaprak_ustune_konan_kalip_degismez():
    bas = "An old woman with grey hair in a bun, wearing a blue linen apron and brown shoes. The workshop is a small wooden room with a low table and one window."
    son = cizilir(f"{bas} Key object: the bottle, a glass milk bottle. She fills the bottle. ||| {bas} She drinks tea and plays a song on the piano. She screws the lid of the copper cauldron shut.").split(" ||| ")[1]
    assert "She drinks tea and plays a song on the piano." in son and "the lid of the copper cauldron shut" in son, son


def test_yelesine_tutunan_cocuk_hayvanin_sirtindadir():
    """"The donkey bolts up the steps ... as the boy clings to its mane" (taş kasaba, 2 Ocak): çocuk eşeğin yanında koşuyor çizilebiliyordu."""
    bas = "A woman in her thirties, short blonde hair, wearing a sand-colored jacket and brown boots. An old stone town on a hillside, a steep stairway on the left."
    cocuk, esek = "Second character: the boy, a thin boy of ten, wearing a blue striped shirt.", "Third character: the donkey, a small grey donkey with long ears."
    son = cizilir(f"{bas} {cocuk} {esek} The boy strokes the donkey. ||| {bas} {cocuk} {esek} The donkey bolts up the steps as the boy clings to its mane.").split(" ||| ")[1]
    assert "as the boy rides on its back and clings to its mane." in son, son


def test_catlaga_suruldugu_kama_kuregindir():
    bas = "A man in his sixties, short white beard, wearing a grey wool sweater and black trousers. A narrow boathouse with plank walls."
    son = cizilir(f"{bas} Key object: the oar, a long ash wood oar with a cracked blade. He strokes the oar. ||| {bas} Key object: the oar, a long ash wood oar with a cracked blade. He drives a thin wedge into the split.").split(" ||| ")[1]
    assert "into the split of the oar." in son, son


def test_radyonun_ayar_dugmesi_ve_kopuk_teli_radyonundur():
    """"He turns the dial slowly, static filling the shop", "to a broken wire" (radyo tamircisi, 2 Ocak): radyo iki karede de yoktu."""
    bas = "A man in his twenties, curly red hair, wearing a faded denim jacket and black jeans. A cramped repair shop with pegboard walls."
    radyo = "Key object: the radio, a small wooden radio with a round dial."
    son = cizilir(f"{bas} {radyo} He lifts the back panel off the radio. ||| {bas} He touches the hot iron to a broken wire, smoke rising. ||| {bas} He turns the dial slowly, static filling the shop.").split(" ||| ")
    assert radyo in son[1] and "a broken wire of the radio" in son[1], son[1]
    assert radyo in son[2] and "turns the dial of the radio slowly" in son[2], son[2]


@pytest.mark.parametrize("olay, beklenen", [
    ("The horse paws at the ice, steam bursting from its nostrils.", "The horse paws at the ice"),
    ("The black paws slide on the ice.", "The horse's black paws slide"),
])
def test_eseleyen_at_atin_ati_olmaz(olay, beklenen):
    """"The horse paws at the ice" (fenerli köy, 2 Ocak): "The horse's horse paws" yazılıyordu."""
    bas = "A woman in her forties, curly copper hair, wearing a brown wool coat and black boots. A mountain village square with a wooden chapel."
    at = "Third character: the horse, a tall black horse with a white blaze."
    son = cizilir(f"{bas} {at} {olay} ||| {bas} {at} She strokes the horse.").split(" ||| ")[0]
    assert beklenen in son, son


def test_konusu_gemi_olan_cumleden_sonra_kaldirilan_gemidir():
    """"The boat stops against a fallen apple ... He lifts it out with both palms" (kâğıt gemi, 2 Ocak)."""
    bas = "A boy of eight, messy blond hair, wearing a striped sweater and yellow rubber boots. A wet backyard with a large apple tree."
    gemi = "Key object: the boat, a small paper boat folded from a newspaper."
    son = cizilir(f"{bas} {gemi} He lowers the boat into a puddle. ||| {bas} {gemi} The boat stops against a fallen apple, its paper growing soft. He lifts it out with both palms.").split(" ||| ")[1]
    assert "He lifts the paper boat out with both palms" in son, son


def test_elde_tutulan_saat_masada_yatmaz():
    """"He winds the crown ... He presses the watch against his chest" (saatçi, 2 Ocak): saat hem masada hem göğsünde yazılıyordu."""
    bas = "A man in his fifties, thinning brown hair, wearing a navy blue work shirt and a leather apron. A small clock repair shop, a worktable with a lamp on the right."
    saat = "Key object: the watch, a gold pocket watch with a thin chain."
    son = cizilir(f"{bas} {saat} He opens the watch. ||| {bas} {saat} He winds the watch slowly. He presses the watch against his chest, his eyes closing.").split(" ||| ")[1]
    assert "lying on it" not in son, son


@pytest.mark.parametrize("dunya, esya, olay, beklenen", [
    ("A garden corner with a weathered stone bench on the right.", "the basket, a tiny woven willow basket.", "He lifts the basket, trembling fingers tightening the final knot, his breath shallow.",
     "He tightens the final knot on the basket with the fingers of both hands, the basket resting on the weathered stone bench, his breath shallow."),
    ("A cramped repair shop, a workbench on the left.", "the radio, a small wooden radio with a round dial.", "He lifts the back panel off the radio, careful fingers loosening the last rusty screw.",
     "He loosens the last rusty screw on the back panel of the radio with the fingers of both hands, the radio resting on the workbench."),
    ("A windy hilltop with tall grass.", "the kite, a red paper kite.", "He holds the kite up, his fingers tying the loose string.", "the kite resting in his lap."),
    # ipi elde işlemek, kucağında duran eşya ve tek elle yapılan iş olduğu gibi kalır
    ("A windy hilltop with tall grass.", "the shoe, a red shoe.", "He holds the shoe in his lap, his fingers threading the lace.", "He holds the shoe in his lap, his fingers threading the lace."),
    ("A windy hilltop with tall grass.", "the lantern, an iron lantern.", "He lifts the lantern, his hand shielding the flame.", "He lifts the lantern, his hand shielding the flame."),
])
def test_iki_elle_yapilan_iste_esya_bir_yerde_durur(dunya, esya, olay, beklenen):
    """"He lifts the basket, trembling fingers tightening the final knot" (2 Ocak yayını): sepeti kaldıran el üçüncü oluyordu; bankta dururken 3 çizimin 3'ünde iki el çizildi."""
    bas = f"A man in his thirties, short black hair, wearing a red wool shirt. {dunya} Key object: {esya}"
    son = cizilir(f"{bas} {olay} ||| {bas} He smiles at {esya.split(',')[0]}.")
    assert beklenen in son.split(" ||| ")[0], son
    assert cizilir(son).split(" ||| ")[0] == son.split(" ||| ")[0]


def test_bir_cumlede_cozulen_ad_obur_sahnede_de_ayni_kisidir():
    """"the merchant catches his wrist without looking away from the sailor ||| The merchant takes the boy's hand" (baharat tartan adam, 2 Ocak): ikincisinde yabancı tüccar sanılıyor, kişi ve el soruları düşüyordu."""
    bas = "A man of sixty, short, white curly hair, wearing a yellow cotton robe and a red sash. A port with a row of carved doors on the left."
    yan = "Second character: the boy, a boy of eight, wearing a white cotton wrap. Third character: the sailor, a lean man of twenty-five, wearing a green headband."
    son = cizilir(f"{bas} {yan} The boy's finger slips, and the merchant catches his wrist without looking away from the sailor. ||| {bas} {yan} The merchant takes the boy's hand and places a tiny weight in his palm.").split(" ||| ")
    assert "and the man catches his wrist" in son[0], son[0]
    assert "The man takes the boy's hand" in son[1], son[1]


def test_pazardaki_kayik_sepet_degil_torbanin_derisi_eldiven_degildir():
    """"dives under the boat" (yüzen pazar), "dust bursts from the leather" (boksör, 2 Ocak): kayık "floating basket", torbanın derisi "leather gloves" yazılıyordu."""
    bas = "A man in his fifties, grey beard, wearing a straw hat and wide blue trousers. A floating market on a wide green river, wooden boats on the left."
    yan, sepet = "Second character: the duck, a white duck with an orange beak.", "Key object: the basket, a wide flat basket of green mangoes."
    son = cizilir(f"{bas} {yan} {sepet} He balances the basket on his head above the river. ||| {bas} {yan} The duck dives under the boat.")
    assert "under the boat" in son, son
    bas = "A man in his thirties, short black hair, wearing a red tank top and black shorts. An old boxing gym with a row of heavy bags on the left."
    eldiven = "Key object: the gloves, a pair of cracked brown leather boxing gloves."
    son = cizilir(f"{bas} {eldiven} He hangs the gloves on a nail. ||| {bas} He drives his fist into the heavy bag, the chain rattling as dust bursts from the leather.")
    assert "bursts from the leather." in son, son


def test_altin_cizgi_onarilan_kasenindir():
    """"rolling it along the gold line" (altınla onarılan çay kâsesi, 2 Ocak): kâse karede yoktu."""
    bas = "A woman in her twenties, straight black hair in a bun, wearing a cream cardigan. A small tatami room with a low table on the left."
    kase = "Key object: the bowl, a dark brown tea bowl with a thin gold line running through its glaze."
    son = cizilir(f"{bas} {kase} She lifts the bowl from a cloth. ||| {bas} She wipes the excess lacquer with a cotton swab, rolling it along the gold line a little at a time.").split(" ||| ")[1]
    assert kase in son and "the gold line of the bowl" in son, son


def test_dala_baglanan_sepet_ipten_duz_sarkar():
    """"He smiles, then secures the basket to a sturdy branch, the rope tight against the rough bark" (sepet ören adam, 2 Ocak yayını): ip boştaydı, kulp kuşun içinden geçiyordu; bağlarken üçüncü el çiziliyor."""
    bas = "A man in his thirties, wearing a red sweater and grey trousers. A garden with an old willow tree."
    f = lambda *o: " ||| ".join(f"{bas} {x} Medium shot." for x in ("He waves.", *o))
    metin = cizilir(f("He gently places the fledgling into the woven basket, its tiny claws gripping the white cloth. He smiles, then secures the basket to a sturdy branch, the rope tight against the rough bark."))
    assert "The fledgling sits low inside the woven basket, its tiny claws gripping the white cloth." in metin
    assert "He smiles, the basket hanging straight down from a sturdy branch above by a rope tied to its arched handle, his open hands just below it." in metin and "bark" not in metin
    assert cizilir(metin) == metin
    metin = cizilir(f("He puts the apples into the bucket. He ties the bucket to the hook.", "He fastens the lantern to a low beam, its light flickering."))
    assert "The apples lie low inside the bucket. He lets go of the bucket, now hanging straight down from the hook above" in metin
    assert "from a low beam above by its rope, his open hands just below it, its light flickering." in metin
    # botun yazdığı biçim (Senaryo, 74. paket): eller yalnız içine koyan kişinindir
    metin = cizilir(f("He gently places the fledgling into the basket. The basket is already tied to a sturdy branch. He smiles.", "He points up. The bucket is already tied to the beam."))
    assert "The fledgling sits low inside the basket. The basket hangs straight down from a sturdy branch above by a rope tied to its arched handle, his open hands just below it. He smiles." in metin
    assert "hangs straight down from the beam above by a rope tied to its arched handle. Medium" in metin and cizilir(metin) == metin
    for olay in ("He ties the rope around the beam with both hands.", "He ties the horse to the post.", "He hangs the basket on a hook by the door."):
        assert olay[:-1] in cizilir(f(olay)), olay


def test_muzik_kutusunun_disi_insan_disi_degildir():
    """"With tweezers he bends a crooked tooth back into line" (müzik kutusu onarımcısı, 209. tur): insan dişi ve saç tarağı çiziliyor, kutu karede yoktu."""
    bas = "A man in his forties, short brown beard, wearing a charcoal grey sweater and dark jeans. A small attic workshop at night, shelves on the left."
    kutu = "Key object: the music box, a palm-sized walnut music box with a brass crank."
    metin = cizilir(" ||| ".join((f"{bas} {kutu} He lifts the lid of the music box. The brass comb gleams beneath his breath. Medium shot.",
                                  f"{bas} With tweezers he bends a crooked tooth back into line, his jaw tight. Close-up.",
                                  f"{bas} He turns the crank, and the cylinder begins to spin, the teeth flickering one after another. He smiles, showing his teeth. Medium shot.")))
    bir, iki, uc = metin.split(" ||| ")
    assert "The brass comb inside the music box gleams" in bir and "a crooked steel tine of the music box back into line" in iki and kutu in iki
    assert "the steel tines" in uc and "showing his teeth" in uc and kutu in uc and cizilir(metin) == metin
    assert "a crooked tooth" in cizilir(f"{bas} The dentist pulls a crooked tooth. Medium shot. ||| {bas} He smiles. Medium shot.")


@pytest.mark.parametrize("esya, olay, olan", [
    ("the map, a rolled goatskin map tied with a blue thread", "She runs, clutching the rolled goatskin to her chest.", "the rolled goatskin map to her chest"),
    ("the bell, a small bronze bell with a cracked lip", "She taps the cracked bronze with a knuckle.", "the cracked bronze bell with"),
    ("the tent, a patched canvas tent", "The canvas snaps in the wind.", "The canvas tent snaps"),
    ("the board, a square pine board the thickness of a thumb", "She drives her heel into the pine, and it does not give.", "into the pine board, and")])
def test_malzemesiyle_anilan_esya_adini_alir(esya, olay, olan):
    """"clutching the rolled goatskin to her chest" (keçi derisi harita, 210. tur): harita karede yoktu, yerine deri parçası çiziliyordu."""
    bas = "A woman in her twenties, long black braids, wearing a burnt orange tunic and sandals. A winding street in an old walled city, a stone well on the right."
    metin = cizilir(f"{bas} Key object: {esya}. She holds {esya.split(',')[0]}. Medium shot. ||| {bas} {olay} Medium shot.")
    assert olan in metin.split(" ||| ")[1] and f"Key object: {esya}." in metin.split(" ||| ")[1] and cizilir(metin) == metin


def test_dikilen_kumas_daha_giysi_degildir():
    bas = "A tailor of sixty, slim, silver hair, wearing a charcoal vest and a white shirt. A narrow tailor shop, rolls of fabric on the left."
    metin = cizilir(f"{bas} Key object: the suit, a dark velvet suit. He holds the suit. Medium shot. ||| {bas} The scissors whisper through the velvet. Medium shot.")
    assert "velvet suit." not in metin.split(" ||| ")[1].split("fabric on the left. ")[1].replace("Key object: the suit, a dark velvet suit.", "")


def test_sandiktan_cikan_esya_sandigiyla_cizilir():
    """"She lifts the lid. ||| She takes out a single peacock feather and laughs" (Nübye kraliçesi, 210. tur): sandık karede yoktu."""
    bas = "A queen of thirty-five, tall, deep brown skin, wearing a pleated white linen dress. A river palace terrace, painted columns on the left."
    sandik = "Key object: the chest, a small ebony chest with ivory corners."
    f = lambda ikinci: cizilir(f"{bas} {sandik} She lifts the lid of the chest. Medium shot. ||| {bas} {ikinci} Medium shot.").split(" ||| ")[1]
    son = f("She takes out a single peacock feather and laughs.")
    assert "takes a single peacock feather out of the chest and laughs" in son and "ebony chest" in son
    assert "out of the chest" not in f("She reaches into her sleeve and takes out a letter.")


def test_tablodaki_denizci_odaya_girmez():
    """"She touches the brush to the left eye, and a single drop runs down his cheek ... she gives him a smile" (212. tur): gözü ve yanağı olan tuvaldeki denizcidir; gerçek bir denizci çiziliyordu."""
    bas = "A woman in her fifties, freckled skin, wavy auburn hair, wearing a paint-stained denim shirt and beige trousers. An attic studio, a skylight above, a stool on the right."
    tablo = "Key object: the painting, a half-finished portrait of a young sailor in a white cap."
    bir, iki, uc = cizilir(f"{bas} {tablo} She glances from the color to the sailor's unfinished eyes. Medium shot. ||| {bas} She touches the brush to the left eye, and a single drop runs down his cheek. Medium shot. ||| "
                           f"{bas} She lowers the cloth. With two quick strokes she gives him a smile. Medium shot.").split(" ||| ")
    assert "the painted sailor's unfinished eyes" in bir, bir
    assert "to the left eye of the painted sailor, and a single drop runs down the painted sailor's cheek" in iki and tablo in iki, iki
    assert "she paints a smile on the painted sailor's lips" in uc and tablo in uc, uc
    # odada gerçek bir adam varsa "him" odur
    adam = "Second character: the brother, a tall man in his fifties with a grey beard, wearing a blue coat."
    assert "painted sailor" not in cizilir(f"{bas} {adam} {tablo} She holds the painting. Medium shot. ||| {bas} {adam} She gives him a smile. Medium shot.").split(" ||| ")[1].replace(tablo, "")


@pytest.mark.parametrize("esya, olay, olan", [
    ("the bird, a small glass bird with one blue wing", "The bird stands whole on her palm.", "The glass bird stands"),
    ("the horse, a tiny carved horse", "She sets the horse on the shelf.", "the carved horse on the shelf"),
    ("the boat, a long wooden boat", "She climbs into the boat.", "into the boat")])
def test_cam_kus_gercek_kus_degildir(esya, olay, olan):
    bas = "A girl of twelve, brown hair in two braids, wearing a grey wool dress, a white apron, and wooden clogs. A Dutch glassworks, a roaring furnace on the left, racks of bottles on the right."
    assert olan in cizilir(f"{bas} Key object: {esya}. She looks at {esya.split(',')[0]}. Medium shot. ||| {bas} Key object: {esya}. {olay} Medium shot.").split(" ||| ")[1]


@pytest.mark.parametrize("esya, olay, olan", [
    ("the peel, a long-handled wooden pizza peel", "He slides the peel into the oven. He catches the blade with his bare forearm.", "catches the blade of the bread shovel with"),
    ("the guitar, an old spruce guitar", "He lifts the guitar. His hand slides along the neck.", "along the neck of the guitar."),
    ("the kite, a red paper kite", "He ties the tail to the kite.", "ties the tail to the kite."),
    ("the peel, a long-handled wooden pizza peel", "He lifts the peel and the knife. He wipes the blade.", "wipes the blade.")])
def test_kuregin_agzi_bicak_gitarin_sapi_boyun_degildir(esya, olay, olan):
    bas = "A man in his forties, heavy build, black mustache, wearing a white jacket and dark trousers. A cramped kitchen, a brick oven on the left, a steel counter in the middle."
    metin = cizilir(f"{bas} Key object: {esya}. {olay} Medium shot. ||| {bas} He smiles. Medium shot.")
    assert olan in metin and cizilir(metin) == metin, metin


@pytest.mark.parametrize("esya, olaylar, olan", [
    ("the bicycle, a child's blue bicycle with a bent front wheel", ["He leans the bicycle on the wall.", "He braces the wheel between his knees and hauls on the rim."], "braces the bicycle wheel between"),
    ("the flashlight, a chunky orange flashlight", ["He lifts the flashlight.", "He unscrews the end and shakes out the batteries."], "unscrews the end of the flashlight"),
    ("the carabiner, a scratched blue steel carabiner", ["He lifts the carabiner.", "He clips the blue ring into the bolt."], "clips the carabiner into the bolt"),
    ("the baton, a slim white conductor's baton with a cork handle", ["The baton snaps in half.", "He lays the stump on the floor."], "the stump of the baton on the floor"),
    ("the mortar, a heavy stone mortar with a chipped rim", ["He lifts the mortar.", "The stone bowl slides to the edge of the counter."], "The mortar slides to the edge")])
def test_bisikletin_tekeri_fenerin_ucu_havanin_cani(esya, olaylar, olan):
    """213. tur: kucağına araba lastiği, elinde belirsiz bir uç, tezgâhta çorba kâsesi çiziliyordu."""
    bas = "A man in his thirties, broad, dark skin, shaved head, full black beard, wearing a heather grey hoodie and black jeans. A brick garage, a cluttered workbench on the right, a bare bulb above."
    metin = cizilir(f"{bas} Key object: {esya}. {olaylar[0]} Medium shot. ||| {bas} {olaylar[1]} Medium shot.")
    assert olan in metin.split(" ||| ")[1] and cizilir(metin) == metin, metin


def test_meydandaki_heykel_canli_degildir():
    """"a stone statue of a mermaid on the left ... The girl crouches behind the mermaid's tail" (liman, 213. tur): meydana canlı bir denizkızı çiziliyordu."""
    bas = "A man in his sixties, wiry, short silver beard, wearing a red flat cap, a white shirt, and dark blue trousers. A harbor square, a stone statue of a mermaid on the left, stacked traps on the right."
    metin = cizilir(f"{bas} He crouches behind the mermaid's tail. Medium shot. ||| {bas} He climbs up and hugs the mermaid. Medium shot. ||| {bas} He sits down. Medium shot.").split(" ||| ")
    assert "behind the mermaid statue's tail" in metin[0] and "hugs the mermaid statue" in metin[1], metin
    kiz = "Second character: the mermaid, a young mermaid with a green tail and long red hair."
    assert "mermaid statue" not in cizilir(f"{bas} {kiz} He waves at the mermaid. Medium shot. ||| {bas} He sits down. Medium shot.")


DURAK = "A woman in her sixties, pale skin, short silver curls, wearing a lavender raincoat, black trousers, and purple rubber boots. A cobbled hill square, a green iron shelter on the left, a tram on the right."
CALGICI_YAN = "Second character: the musician, a lanky young man with a red beard, wearing a mustard coat and a black hat."
AKORDEON = "Key object: the accordion, a small red accordion with pearl buttons."


def test_adi_gecmeyen_calgicinin_karni_ve_caldigi_sey_yazilir():
    """215. tur: "his stomach" kimin belli değildi, son sahnede çalınan akordeon karede yoktu."""
    metin = cizilir(f"{DURAK} {CALGICI_YAN} {AKORDEON} The musician squeezes the accordion. Medium shot. ||| {DURAK} {CALGICI_YAN} {AKORDEON} A strap tears, and the accordion slides down his stomach with a groan. "
                    f"She drops her umbrella. Medium shot. ||| {DURAK} {CALGICI_YAN} She ties the strap. He slips his arm under it, tries a chord, and bows to her. Medium shot.")
    s = metin.split(" ||| ")
    assert "slides down the musician's stomach" in s[1] and "tries a chord on the accordion, and bows" in s[2] and AKORDEON in s[2] and cizilir(metin) == metin, metin
    # Adı daha önce geçen çalgıcıda "his" bellidir
    assert "down his stomach" in cizilir(f"{DURAK} {CALGICI_YAN} {AKORDEON} The musician jumps, and the accordion slides down his stomach. She laughs. Medium shot. ||| {DURAK} She sits down. Medium shot.")


def test_baska_adla_anilan_kisinin_yuzu_kendi_yuzudur():
    metin = cizilir(f"{DURAK} Second character: the father, a tall thin man with a waxed mustache, wearing a white jacket. Papa sinks onto a sack and covers his face. Medium shot. ||| {DURAK} She sits down. Medium shot.")
    assert "covers the father's face" not in metin, metin


def test_ayagina_atilan_bez_kimin_ayagina_atildigini_soyler():
    bas = "A boy of nine, small, brown skin, shaved head, wearing a white linen kilt, barefoot. A temple hall, painted columns on the left, a bronze brazier on the right."
    hirsiz = "Second character: the thief, a wiry man with a scarred cheek, wearing a torn brown loincloth."
    metin = cizilir(f"{bas} {hirsiz} The thief darts out and runs. The boy throws the linen under his feet. The thief's legs fly up. Medium wide shot. ||| {bas} He sits down. Medium shot.")
    assert "throws the linen under the thief's feet" in metin and cizilir(metin) == metin, metin


def test_sorfcunun_tahtasi_guverte_ve_burun_degildir():
    """215. tur: "deck" gemi güvertesi, "nose" kızın burnu, "face of the wave" bir yüz çizdirebilirdi."""
    bas = "A girl of sixteen, short, tan skin, sun-bleached hair in a bun, wearing a black wetsuit with a blue stripe. A rocky cove at sunrise, a leaning palm on the left, a beached boat on the right."
    tahta = "Key object: the surfboard, a white surfboard with a taped crack down the middle."
    s = cizilir(f"{bas} She rubs wax over the deck in tight circles. Medium shot. ||| {bas} {tahta} She stands on the face of the wave. The nose digs in. The surfboard shoots up. Medium wide shot.").split(" ||| ")
    assert "over the deck of the surfboard" in s[0] and "on the steep front of the wave" in s[1] and "The nose of the surfboard digs in" in s[1], s


def test_gozunu_acan_yag_topagi_penguendir():
    """216. tur: ilk karede gözlü bir yağ topağı çiziliyordu; ne olduğu son sahnede yazıyordu."""
    bas = "A woman in her twenties, short, straight black bob, wearing an orange rescue jacket, black trousers, and grey gloves. A winter beach, plastic crates on the left, grey foam crawling up the sand."
    metin = cizilir(f"{bas} She kneels beside a lump of black oil. The lump opens one red eye. Medium shot. ||| {bas} The bird stabs at her cheek with its beak. Medium shot. ||| {bas} The penguin looks back once. Medium shot.")
    s = metin.split(" ||| ")
    assert "beside a penguin covered in black oil. The penguin opens one red eye." in s[0] and "The penguin stabs at her cheek" in s[1] and cizilir(metin) == metin, metin
    ham = f"{bas} She kneels beside a lump of black oil. The lump rolls away. Medium shot. ||| {bas} The penguin looks back once. Medium shot."
    assert "a lump of black oil" in cizilir(ham)


@pytest.mark.parametrize("esya, olaylar, olan", [
    ("the trumpet, a dented brass trumpet", ["He puts the trumpet to his lips.", "A walnut drops into the bell, and only a wheeze comes out."], "into the bell of the trumpet"),
    ("the trumpet, a dented brass trumpet", ["He puts the trumpet to his lips.", "He blows with all his strength."], "He blows into the trumpet with all his strength."),
    ("the medallion, a round silver medallion on a black cord", ["He lifts the medallion.", "He climbs out of the river with the cord between his teeth."], "the cord of the medallion between his teeth"),
    ("the salt slab, a grey slab of salt", ["He knocks on the salt slab.", "He holds the salt upright against the storm."], "holds the salt slab upright"),
    ("the saw, a long steel saw", ["He draws a saw and begins to cut. He lays his hand flat in front of the teeth.", "He sits down."], "in front of the teeth of the saw")])
def test_trompetin_agzi_madalyonun_ipi_testerenin_disi(esya, olaylar, olan):
    bas = "A man in his thirties, broad, dark skin, shaved head, full black beard, wearing a heather grey hoodie and black jeans. A covered lane, hanging trays on the right, grey stone slabs underfoot."
    metin = cizilir(f"{bas} Key object: {esya}. {olaylar[0]} Medium shot. ||| {bas} {olaylar[1]} Medium shot.")
    assert olan in metin and cizilir(metin) == metin, metin


def test_tutulan_arka_bacak_kecinindir():
    keci = "Second character: the goat, a small brown goat with one broken horn."
    metin = cizilir(f"{DURAK} {keci} The goat springs onto the stall. Pots crash to the pebbles. She grabs a hind leg. Medium wide shot. ||| {DURAK} She sits down. Medium shot.")
    assert "grabs the goat's hind leg" in metin and cizilir(metin) == metin, metin


LIZBON = "A man in his twenties, slim, black skin, short dreadlocks, wearing a red football shirt, white shorts, and worn sneakers. A steep lane has blue tiled walls on the left, polished limestone steps going down."
LIZBON_YAN = "Second character: the grandmother, a round woman of eighty with a black headscarf, wearing a black dress. Third character: the cat, a fat ginger tom with a torn ear."
FUTBOL_TOPU = "Key object: the football, a worn leather football with a red star."


def test_tencere_ninenindir_tekmelenen_toptur():
    """217. tur: "her soup pot" kimin belli değildi, "She sets it on the top step and kicks" yanındaki kediyi tekmeletiyordu."""
    metin = cizilir(f"{LIZBON} {LIZBON_YAN} {FUTBOL_TOPU} The cat springs, and the ball shoots off his head and lands in her soup pot. The grandmother pulls it out, dripping. Medium shot. ||| "
                    f"{LIZBON} {LIZBON_YAN} {FUTBOL_TOPU} She sets it on the top step, hitches up her dress, and kicks. It flies over the roofs. Medium wide shot.")
    assert "lands in the grandmother's soup pot" in metin and "She sets the football on the top step" in metin and cizilir(metin) == metin, metin


FOKLU = "A woman in her fifties, lean, grey crew cut, wearing a yellow oilskin, black waders, and a blue wool hat. A harbor quay has red wooden houses on the left, wet stone blocks underfoot."
FOK_YAN = "Second character: the boy, a boy of ten with round glasses, wearing a navy duffel coat and grey mittens. Third character: the seal, a grey seal pup with huge black eyes. Key object: the whistle, a small tin whistle on a string."


def test_uflenen_duduk_ve_eldivene_dokunan_fok():
    metin = cizilir(f"{FOKLU} {FOK_YAN} The boy blows the whistle. Medium shot. ||| {FOKLU} {FOK_YAN} She seizes him by the hood and blows three shrill blasts. The seal dives under the hull. Medium shot. ||| "
                    f"{FOKLU} {FOK_YAN} Silence. Then something nudges his mitten. The pup lies on the lowest step. Medium wide shot.")
    s = metin.split(" ||| ")
    assert "blows three shrill blasts on the whistle." in s[1] and "The seal nudges the boy's mitten." in s[2] and "Silence" not in metin and cizilir(metin) == metin, metin


def test_alkislayan_yer_gostericidir_hayalet_isik_ampuldur():
    bas = "A woman in her seventies, tall, silver cropped hair, wearing a gold silk blouse and a long black skirt. An empty opera house has red velvet seats on the left, one ghost light burning on a stand in the middle of the stage."
    metin = cizilir(f"{bas} She steps into the circle of light. Medium shot. ||| {bas} Someone claps in the last row, slowly. An old usher steps into the aisle, a broom under his arm. Medium shot.")
    assert "one bare bulb burning" in metin and "An old usher claps in the last row, slowly. The old usher steps into the aisle" in metin and cizilir(metin) == metin, metin
    assert "Someone claps" in cizilir(f"{bas} She steps into the light. Medium shot. ||| {bas} Someone claps in the last row. She lifts her chin. Medium shot.")


HASTANE = "A woman of twenty-five, sturdy, freckled, auburn hair in a bun, wearing a white nurse's apron over a grey wool dress and a white cap. A field hospital tent in 1916 has a row of iron cots on the left, a muddy plank floor."
HASTANE_YAN = "Second character: the doctor, a gaunt man with a grey goatee, wearing a white coat. Third character: the soldier, a boyish man of nineteen with bandaged eyes, wearing striped pajamas."


def test_arada_kalan_zamir_son_anilan_erkektir():
    """217. tur: doktorla asker aynı sahnedeyken, araya hemşirenin işi girince "He holds out his hand" ikisinden biri olabiliyordu."""
    metin = cizilir(f"{HASTANE} {HASTANE_YAN} A shell bursts outside. Medium shot. ||| {HASTANE} {HASTANE_YAN} The doctor unwinds the last strip of gauze. The soldier blinks and squints. She winds the crank again. He holds out his hand. Medium shot.")
    assert "An artillery shell bursts outside" in metin and "The soldier holds out his hand" in metin and cizilir(metin) == metin, metin


def test_bilegi_tutulan_isi_surdurendir():
    bas = "A boy of eleven, wiry, black hair tied in a topknot, wearing a patched blue cotton jacket, short trousers, and straw sandals. A yard has wooden vats on the left, a maple tree behind the wall."
    yan = "Second character: the master, a bent old man with a wispy white beard, wearing a brown kimono. Third character: the monk, a tall young man with a shaved head, wearing an orange robe."
    metin = cizilir(f"{bas} {yan} The boy lifts the frame. He reaches to pluck the leaf out. The master catches his wrist. Medium shot. ||| {bas} {yan} The monk bows. Medium shot.")
    assert "The master catches the boy's wrist" in metin and cizilir(metin) == metin, metin
    ham = f"{bas} {yan} The leaf falls. The master catches his wrist. Medium shot. ||| {bas} {yan} The monk bows. Medium shot."
    assert omzu_kimin(ham) == ham


EFES = "A woman in her forties, stocky, curly black hair under a red bandana, wearing a denim shirt, khaki trousers, and hiking boots. A stone quarry has a wall of cut marble on the left, white dust over broken blocks."
EFES_YAN = "Second character: the grandson, a boy of nine with a gap in his teeth, wearing a yellow T-shirt and blue shorts. Third character: the tortoise, a large old tortoise with a chipped shell."


def test_ayaginin_arasi_torununundur_yaslisi_kaplumbaga():
    """218. tur: ayak ikinci cümlede anılınca sahibi yazılmıyordu; "the old one" kareye yaşlı bir adam sokabilirdi."""
    metin = cizilir(f"{EFES} {EFES_YAN} The ground gives a low groan. A crack runs between his feet, and the block tilts. She catches him by the ankles. Medium shot. ||| "
                    f"{EFES} {EFES_YAN} She wipes the sand from the marble, and the old one pulls in its head. Medium shot.")
    assert "A crack runs between the grandson's feet" in metin and "the tortoise pulls in its head" in metin and cizilir(metin) == metin, metin


def test_kendi_omzunu_koyan_ustanin_omzudur():
    """Sözün öznesi olan kişinin kendi omzuna başkasının adı yazılmaz."""
    bas = "A girl of ten, two braids, wearing a grey dress and brown boots. A shipyard has a half-built hull on the left, wood shavings on the floor."
    yan = "Second character: the grandfather, an old man of seventy with a white beard, wearing a leather vest and a blue shirt."
    metin = f"{bas} {yan} The old shipwright throws his shoulder under the beam. Medium shot. ||| {bas} {yan} She laughs. Medium shot."
    assert govdesi_kimin(metin) == metin


TEK_ADAM = "A man in his thirties, muscular, tan skin, black topknot, wearing a white linen shirt and dark suspenders. A glass greenhouse in winter has rows of pots on the left, a cast-iron stove on the right."


@pytest.mark.parametrize("esya, ilk, son, olan", [
    ("the orchid, a single black orchid in a cracked clay pot", "He throws himself over the orchid. He drags off his shirt and wraps it around the stem.", "He sits against the stove, the bundle in his lap.", "the wrapped orchid in his lap"),
    ("the umbrella, a transparent umbrella with a curved white handle", "He sets the umbrella on the water. He steps in with one boot.", "It bumps against the wall and tips him into the mud.", "The umbrella bumps against the wall"),
    ("the umbrella, a transparent umbrella with a curved white handle", "He turns the umbrella upside down and steps in.", "The rim dips, and a cold tongue of water licks over his boots.", "The rim of the umbrella dips, and a cold splash of water washes over his boots."),
    ("the drum, a flat hide drum with a painted red hand", "He taps the drum with two fingers.", "He picks up the drum and brushes the snow from the red hand.", "the snow from the painted red hand on the drum"),
    ("the scroll, a sealed papyrus scroll in a leather tube", "He cracks the seal of the scroll.", "He comes up dripping, the torn half clenched in his fist.", "the torn half of the scroll clenched"),
    ("the radio, a walnut radio with a round glowing dial", "He blows the dust from the back of the set. He touches a wire with the tip of the iron, and a thread of smoke curls up. Nothing.", "Through the hiss comes a woman singing, far away.", "comes faint, faraway singing"),
    ("the radio, a walnut radio with a round glowing dial", "He blows the dust from the back of the set. He touches a wire with the tip of the iron, and a thread of smoke curls up. Nothing.", "He sits down.", "the back of the radio. He touches a wire with the tip of the soldering iron, and a thread of smoke curls up. Medium"),
    ("the radio, a walnut radio with a round glowing dial", "He turns on the radio.", "He lays one hand on his stomach, holds the other out to nobody, and waltzes between the shelves.", "holds the other out into the empty air")])
def test_ana_esya_sonraki_cumlede_de_kendisidir(esya, ilk, son, olan):
    metin = cizilir(f"{TEK_ADAM} Key object: {esya}. {ilk} Medium shot. ||| {TEK_ADAM} {son} Medium shot.")
    assert olan in metin and cizilir(metin) == metin, metin


def test_suya_dusen_yuzuk_boyaya_batan_cirak():
    bas = "A man in his sixties, wiry, white stubble, wearing a striped djellaba, a straw hat, and leather slippers. The tanneries of Fez have round stone pits full of dye on the left, hides hanging on the right."
    yan = "Second character: the apprentice, a lanky boy of sixteen with a shaved head, wearing rubber boots and a stained undershirt. Third character: the goat, a white goat with yellow eyes. Key object: the ring, a thick silver ring with a blue stone."
    metin = cizilir(f"{bas} {yan} The goat pulls. The apprentice spins, and he lands up to his waist in red. The ring slides off his wet finger. It sinks without a splash. Medium shot. ||| {bas} {yan} The apprentice takes a breath and goes under. Medium shot.")
    assert "up to his waist in red dye" in metin and "The ring sinks without a splash" in metin and cizilir(metin) == metin, metin


def test_zirhli_kaptan_kahramandir():
    bas = "A man in his fifties, broad, black beard streaked with grey, wearing a bronze breastplate over a red tunic and laced sandals. The harbor of ancient Alexandria has a row of galleys on the left."
    yan = "Second character: the scribe, a thin young woman with braided black hair, wearing a white linen dress. Third character: the sailor, a bald giant with a gold earring, wearing a loincloth and a blue sash."
    metin = cizilir(f"{bas} {yan} The sailor tosses the tube down. The captain catches it. Medium shot. ||| {bas} {yan} The scribe shoves the captain aside. Medium shot.")
    assert "captain" not in metin and "The man catches" in metin and cizilir(metin) == metin, metin


def test_isi_tarifinde_yazmayan_kahraman_yabanci_sanilmaz():
    from otonom_kim import isiyle_anilan_kahraman

    bas = "A woman in her thirties, tall, freckled, blond braid, wearing a dark green uniform shirt, grey trousers, and a wide-brimmed hat. A redwood forest in the fog, a wooden footbridge."
    cocuk = "Second character: the lost boy, a boy of five in a red raincoat, holding a stuffed rabbit."
    film = cizilir(f"{bas} {cocuk} The ranger lifts the lantern. She kneels. Medium shot, static. ||| {bas} {cocuk} The boy sniffs, and the ranger turns down the flame until only her eyes can be seen. Medium shot, static.")
    assert "The woman lifts the lantern." in film and "the woman turns down the flame, the light dim on her face." in film and "ranger" not in film
    # Karşısına çıkan, öbür cinsten olan ya da kahramanı tutan iş sahibi başka biridir
    for a, b in (("The doctor takes her hand.", "The doctor nods."), ("The doctor wipes his glasses.", "The doctor nods."), ("The guard lifts the lamp.", "The guard nods."), ("The woman waits.", "The doctor nods.")):
        metin = f"{bas} {a} She sits down. Medium shot, static. ||| {bas} {b} She smiles. Medium shot, static."
        assert isiyle_anilan_kahraman(metin) == metin, a


def test_dolabin_kapisi_yanlis_kafa_ve_dedenin_paltosu():
    bas = "A boy of ten, thin, pale skin, messy brown hair, wearing striped pajamas. An attic bedroom, a small round window, a model ship on a shelf."
    film = cizilir(f"{bas} The beam shakes across the wall and stops at the wardrobe. The door is open. Medium shot, static. ||| {bas} The door creaks. He drops the light. Everything goes black. Medium shot, static. ||| "
                   f"{bas} The beam finds the old coat of his grandfather on its hanger. Medium shot, static.")
    assert "The wardrobe door is open." in film and "The wardrobe door creaks." in film and "goes black" not in film and "finds his grandfather's old coat on its hanger" in film
    kapili = bas.replace("a small round window", "a green door")
    assert "The door is open." in cizilir(f"{kapili} The beam stops at the wardrobe. The door is open. Medium shot, static. ||| {kapili} He sits. Medium shot, static.")
    bas = "A boy of twelve, small, brown skin, shaved head, wearing a simple cotton loincloth and a string of blue beads. A palace courtyard, a marble fountain."
    fil = "Second character: the elephant, a young elephant with painted ears."
    film = cizilir(f"{bas} {fil} The elephant fishes the dripping turban out of the water and sets it back on the wrong head. Medium shot, static. ||| {bas} {fil} The emperor looks at the boy under the huge wet turban. Medium shot, static.")
    assert "sets it back on the boy's head." in film


def test_kabaran_hamur_gobek_degildir():
    bas = "A man in his twenties, skinny, brown skin, wearing a white baker's apron over a grey T-shirt and a paper hat. A bakery at four in the morning, a brick oven, a floured table."
    hamur = "Key object: the dough, a large ball of bread dough."
    film = cizilir(f"{bas} {hamur} He slaps the dough onto the table, and a white cloud rises around his face. Medium shot, static. ||| {bas} Behind him the bowl begins to swell. A soft white belly creeps over the rim toward his elbow. "
                   f"Medium shot, static. ||| {bas} He wakes with his arm stuck up to the elbow. He pulls, it pulls back, and both of them land on the floor. Medium shot, static.").split(" ||| ")
    assert "a white cloud of flour rises" in film[0] and "the dough in the bowl begins to swell" in film[1] and "The soft white dough creeps over the rim" in film[1]
    assert "in the dough in the dough" not in cizilir(" ||| ".join(film)) and "stuck up to the elbow in the dough" in film[2] and "and he lands on the floor with the dough" in film[2] and all("Key object: the dough" in x for x in film)


def test_dusen_seyin_ne_oldugu_ilk_karede_yazilir():
    bas = "A woman in her sixties, plump, white curls, wearing a lilac cardigan over a flowered dress. A small town library after closing time, tall oak shelves, a single desk lamp."
    film = cizilir(f"{bas} She turns a page. Something falls out and sails under the desk. Medium shot, static. ||| {bas} It is a pressed violet and a strip of paper. She reads it again. Medium shot, static. ||| "
                   f"{bas} She lays the strip next to another one. Medium shot, static.").split(" ||| ")
    assert "A pressed violet falls out and sails under the desk." in film[0] and "She holds a pressed violet and a strip of paper." in film[1] and "lays the strip of paper next to another one" in film[2]
    assert "Something" in cizilir(f"{bas} Something falls out of the box. Medium shot, static. ||| {bas} She laughs. Medium shot, static.")


def test_sahneyi_acan_zamir_son_isi_yapanindir():
    bas = "A woman in her thirties, muscular, copper skin, black hair cut at the jaw, wearing a white linen sheath dress and a gold armband. A quarry village in ancient Egypt, a half-finished obelisk."
    baba, usta = "the father, an old stonecutter with a missing finger, wearing a short kilt", "the overseer, a tall man with a shaved head, wearing a leopard skin over one shoulder"
    film = cizilir(f"{bas} Second character: {usta}. Third character: {baba}. Key object: the chisel, a copper chisel with a worn wooden handle. The daughter takes the chisel. Medium shot, static. ||| "
                   f"{bas} Second character: {usta}. Third character: {baba}. She sets the edge and strikes. The overseer grabs her wrist. The father lays his ear against the granite and raises one hand. Medium shot, static. ||| "
                   f"{bas} Second character: {usta}. He guides her to a spot a palm's width lower. The overseer nods. Medium shot, static.").split(" ||| ")
    assert "She sets the edge of the chisel and strikes." in film[1] and "The father guides her to a spot" in film[2] and "character: the father," in film[2]


def test_adinin_cinsi_ya_da_giysisi_kahramani_gosterir():
    bas = "A woman in her forties, sturdy, olive skin, black hair, wearing an oilskin coat over a blue sweater and rubber boots. A stone harbor in Galata, ropes coiled on wet flagstones."
    memur = "Second character: the customs officer, a narrow man with a waxed moustache, wearing a dark uniform."
    film = cizilir(f"{bas} {memur} The fishwife rolls the barrel. The officer steps out of the fog. Medium shot, static. ||| {bas} {memur} The woman studies her boots. The officer nods. Medium shot, static.")
    assert "The woman rolls the barrel." in film
    bas = "A man in his forties, scarred, long grey-blond hair, wearing a mail shirt over a wool tunic and boots. A frozen fjord, a longship locked in the ice."
    ogul, usta = "the son, a boy of nine with a wooden sword, wearing a sheepskin vest", "the shipwright, a one-legged old man with a braided beard"
    film = cizilir(f"{bas} Second character: {usta}. Third character: {ogul}. Key object: the axe, a long-handled axe. The warrior swings the axe, and the ice only laughs. Medium shot, static. ||| "
                   f"{bas} Second character: {ogul}. The father closes his big hands around the small ones on the handle. The cripple throws his crutch into the air. Medium shot, static.")
    assert "The man swings the axe." in film and "warrior" not in film and "around the son's small hands on the handle of the axe" in film and "The shipwright throws his crutch" in film


def test_sahipsiz_yuz_hayvanindir():
    bas = "A boy of eight, wiry, dark skin, wearing an orange T-shirt and cut-off jeans. A mangrove river, tangled roots, a painted pirogue."
    samur = "Third character: the otter, a sleek brown otter with a notch in its ear."
    nine = "Second character: the grandmother, a tall old woman in an indigo boubou and headwrap."
    film = cizilir(f"{bas} {nine} A whiskered face bursts through the surface. The grandmother grabs the boy by the belt. Medium shot, static. ||| {bas} {nine} {samur} The otter slides free. The boy laughs. Medium shot, static.").split(" ||| ")
    assert "The otter's whiskered face bursts through the surface." in film[0] and "character: the otter," in film[0]
    assert "A pale face appears" in cizilir(f"{bas} {samur} A pale face appears at the window. Medium shot, static. ||| {bas} {samur} The otter dives. Medium shot, static.")


def test_askidan_alinan_kemandir_sesi_yay_cikarir():
    bas = "A man in his fifties, heavyset, bald with a grey fringe, wearing a leather apron over a checked shirt and round glasses. A violin workshop, half-finished violins hanging on the left, curls of spruce on the floor."
    yay = "Key object: the bow, a slender violin bow with white horsehair."
    film = cizilir(f"{bas} {yay} He tightens the bow. The violins on the wall answer with a hum. Medium shot, static. ||| {bas} He takes the smallest one off its hook and tucks it under his chin. The first stroke scratches. Medium shot, static.").split(" ||| ")
    assert "He takes the smallest violin off its hook" in film[1] and "The first stroke of the violin bow scratches." in film[1] and yay in film[1]


def test_kacan_domates_cama_cizilen_ev_ve_bos_sandalye():
    bas = "A man in his thirties, broad, brown skin, neat beard, wearing a blue jumpsuit and white socks. A space station module, bundled cables, a round window full of Earth."
    fide = "Key object: the plant, a small tomato plant in a clear plastic bag."
    film = cizilir(f"{bas} {fide} He mists the leaves. The drops do not fall. They hang around his head, and he catches one on his tongue. Medium shot, static. ||| "
                   f"{bas} {fide} He finds a single red tomato behind a leaf. It drifts away from his fingers. Medium shot, static. ||| {bas} He kicks off the wall and sails after it with his mouth open. Medium shot, static.").split(" ||| ")
    assert "catches one drop on his tongue" in film[0] and "sails after the red tomato" in film[2]
    bas = "A woman in her seventies, tiny, silver bun, wearing a mustard shawl over a grey wool dress. A mountain kitchen, a wood stove, strings of dried peppers over the table."
    film = cizilir(f"{bas} Steam climbs up the window. She draws a small house with her finger. A drop runs down from the roof and cuts the door in half. Medium shot, static. ||| {bas} She looks at the chair across from her. Medium shot, static.")
    assert "draws a small house on the fogged window with her finger" in film and "from the drawn roof and cuts the drawn door in half" in film and "the empty chair across from her" in film


def test_ak_kasli_yasli_kagitci_ustadir():
    bas = "A woman in her twenties, slim, auburn hair under a white cap, wearing a brown linen dress. A paper mill in medieval Fabriano, a wooden vat, sheets drying on ropes."
    usta, kesis = "the master, a stout man with flour-white eyebrows, wearing a long felt apron", "the monk, a thin young monk with ink on his fingers"
    film = cizilir(f"{bas} Second character: {usta}. Third character: {kesis}. The water runs through the wires, and something like snow stays behind. The master turns purple. Medium shot, static. ||| "
                   f"{bas} Second character: {kesis}. Third character: {usta}. The monk crosses himself. The old papermaker takes off his cap. Medium shot, static.")
    assert "a thin white layer stays behind" in film and "The master frowns, red in the face." in film and "The master takes off his cap." in film


def test_tarifi_yazilan_rakip_varken_he_dede_degildir():
    bas = "A chess champion, a girl of eleven with a high forehead, wearing a grey dress and white socks. A big hall, rows of tables."
    rakip, dede = "the opponent, a man in his 50s with a bow tie, wearing a black suit", "the grandfather, an old man with a cane, wearing a brown sweater"
    film = cizilir(f"{bas} Second character: {rakip}. Third character: {dede}. The opponent rubs his chin. The grandfather holds his cane with both hands. Medium shot, static. ||| "
                   f"{bas} Second character: {rakip}. He moves his chess queen. She looks at him. Medium shot, static.").split(" ||| ")
    assert "The grandfather moves" not in film[1] and "character: the grandfather" not in film[1]


def test_ruzgarin_aldigi_mektuptur_kosulan_esek_degil():
    """"Out of the satchel slips the envelope, and the wind takes it ... The girl runs after it. It dances just above her fingers ... She comes out holding it" (Mardin, 221. tur)."""
    bas = "A girl of eleven, freckled, auburn braids, wearing a mustard wool coat, a grey skirt, and brown laced boots. A steep stone street in old Mardin has carved houses on the left, a low arched tunnel on the right."
    postaci = "Second character: the postman, a lanky man of sixty with a white beard, wearing a navy uniform, black shoes and a leather satchel."
    esek, mektup = "Third character: the donkey, a small grey donkey with one floppy ear.", "Key object: the letter, a cream envelope sealed with red wax."
    son = cizilir(f"{bas} {postaci} {esek} {mektup} The donkey stops dead in the middle of the steps. Out of the satchel slips the envelope, and the wind takes it up the street. ||| {bas} {postaci} The girl runs after it, two steps at a time. "
                  f"It dances just above her fingers and disappears into the dark of the tunnel. ||| {bas} {postaci} {esek} She comes out holding it against her chest. The donkey chews the corner while the two of them read.").split(" ||| ")
    assert "runs after the letter" in son[1] and "The letter dances just above" in son[1] and mektup in son[1], son[1]
    assert "holding the letter against" in son[2] and mektup in son[2], son[2]


def test_uzerine_konan_sahindir_damdan_atlayan_havadadir():
    bas = "A man of thirty-five, tall, shaved head, wearing a white linen shirt, tan trousers, and dusty brown boots. A rooftop in old Fez has a low clay wall on the left, a row of dyed hides on the right."
    kiz, sahin = "Second character: the girl, a thin girl of nine, wearing a red tunic and yellow slippers.", "Third character: the falcon, a young falcon with a torn leather strap on its leg."
    son = cizilir(f"{bas} {kiz} {sahin} The falcon has landed on the far roof. ||| {bas} {kiz} {sahin} He takes three steps back and runs. For a heartbeat he belongs to no roof at all. ||| {bas} {kiz} {sahin} Her small hand closes around his wrist. "
                  "He lies there breathing. Something lands on his stomach, heavy and warm, and starts to clean its feathers.").split(" ||| ")
    assert "in the air in mid-leap" in son[1] and "belongs" not in son[1], son[1]
    assert "The falcon lands on his stomach" in son[2], son[2]


def test_imparatorun_cozdugu_zincir_mavi_yuz_saatin_kadrani():
    """"She opens the blue face ... The emperor's hand flies to his chest. ||| He laughs then, and unhooks it" (Prag, 1610, 221. tur)."""
    bas = "A woman of thirty, pale, red hair under a white cap, wearing a grey wool dress with a brown apron and brown shoes. A clockmaker's attic in Prague in 1610 has a round window on the left, brass wheels on a long table."
    kral = "Second character: the emperor, a heavy tired man with a dark beard, wearing a black velvet coat with a gold chain, black hose and black shoes."
    cirak = "Third character: the apprentice, a skinny boy of thirteen with big ears, wearing a patched green jacket, dark trousers and brown shoes."
    saat = "Key object: the clock, a tall astronomical clock with a blue face."
    son = cizilir(f"{bas} {kral} {cirak} {saat} The emperor points at the clock. It says nothing either. The apprentice hides the hammer behind his back. ||| {bas} {kral} {cirak} {saat} She opens the blue face and puts her whole arm in. "
                  f"Her eyes wander over the gold chain and stop. The emperor's hand flies to his chest. ||| {bas} {saat} He laughs then, and unhooks it. She files one link. The boy forgets to close his mouth.").split(" ||| ")
    assert "says nothing" not in son[0], son[0]
    assert "the blue face of the clock" in son[1], son[1]
    assert "The emperor laughs then, and unhooks the gold chain" in son[2] and kral.split(": ")[1][:30] in son[2] and "forgets" not in son[2], son[2]


def test_petegin_tarak_surubun_tas_scooterin_oksuren_olmadigi():
    ari = "An old man of seventy-five, white moustache, wearing a straw hat, a blue shirt, brown trousers and brown boots. A beehive yard has white wooden hives on the left, lavender in rows."
    son = cizilir(f"{ari} Two puffs and the hum drops to a murmur. He takes off the lid as if somebody were asleep under it. ||| {ari} A single bee has lost her way in his moustache. He waits until she finds the exit. ||| {ari} He breaks off a piece of comb and chews it.").split(" ||| ")
    assert "Two puffs of smoke from a small tin smoker" in son[0], son[0]
    assert "has lost its way" in son[1] and "until it finds" in son[1], son[1]
    assert "a piece of honeycomb" in son[2], son[2]
    seker = "A woman of sixty, plump, grey bun, wearing a blue apron over a green dress and brown shoes. A tiny pastry kitchen has a marble counter on the left, jars of sugar on shelves."
    assert "and amber syrup spreads over the marble" in cizilir(f"{seker} She lifts the spoon. ||| {seker} She tips the pot, and amber spreads over the marble."), seker
    kiz, scooter = "A girl of sixteen, short curly black hair, wearing a white coverall and red sneakers. A garage has a stand on the left, a wall of tools on the right.", "Key object: the scooter, an old pale blue scooter with a missing mirror."
    son = cizilir(f"{kiz} {scooter} She kicks the starter of the scooter. It coughs, it spits, it dies. ||| {kiz} She scrubs the spark plug. Something rolls away under the bench. ||| {kiz} She throws both arms up, and somewhere upstairs a window slams.").split(" ||| ")
    assert "The scooter shakes and puffs out grey smoke" in son[0] and "A small steel nut rolls away" in son[1] and "window slams" not in son[2], son


def test_benzetmedeki_cocuk_kedi_ve_sosis_cizilmez_cene_konusmaz():
    from otonom_kareler import benzetmesiz
    assert benzetmesiz("He opens the book the way you open a door to a sleeping child.") == "He opens the book."
    assert benzetmesiz("Her small hand closes around his wrist, though she could not hold a cat.") == "Her small hand closes around his wrist."
    assert benzetmesiz("A finger the size of a sausage follows the first line.") == "A thick finger follows the first line."
    assert benzetmesiz("She shows him the way to the door.") == "She shows him the way to the door."
    bas = "A boy of twelve, cropped dark hair, wearing a brown tunic and rope sandals. The harbor of Alexandria in 48 BC has a white stone quay on the left."
    asker = "Second character: the soldier, a broad Roman soldier with a scar across his nose, wearing a red cloak, bronze armor and brown sandals."
    son = cizilir(f"{bas} He runs along the quay. ||| {bas} {asker} The soldier wraps the tube in his cloak. \"Go,\" says his chin.").split(" ||| ")[1]
    assert "lifts his chin" in son and "speaks" not in son, son


def test_maymunun_kuyrugu_ve_parmaklari_sahipsiz_kalmaz():
    """"A tail curls around the railing", "Small cold fingers take a slice" (Jaisalmer, 222. tur)."""
    bas = "A boy of thirteen, curly black hair, wearing a saffron shirt, loose white trousers, and brown sandals. A narrow alley in old Jaisalmer has carved sandstone balconies on the left."
    tuccar = "Second character: the merchant, a round man of fifty with a red turban, wearing a long cream coat, white trousers and black shoes."
    maymun, kese = "Third character: the monkey, a small brown monkey with a white face.", "Key object: the purse, a blue velvet purse with a gold drawstring."
    son = cizilir(f"{bas} {tuccar} {maymun} {kese} One moment the purse is in the merchant's hand, the next it is going up the drainpipe. The monkey stops on the balcony. ||| {bas} He peels an orange slowly. A tail curls around the railing. ||| "
                  f"{bas} {tuccar} {maymun} {kese} Small cold fingers take a slice and leave the purse in his palm. The merchant counts the coins.").split(" ||| ")
    assert "The purse is going up the drainpipe" in son[0], son[0]
    assert "The monkey's tail curls" in son[1] and maymun.split(": ")[1] in son[1], son[1]
    assert "The monkey's small cold fingers take" in son[2], son[2]


def test_haritadaki_irmak_teleskobun_halkasi_agin_igneyle_onarilan_gozu():
    from otonom_kareler import benzetmesiz
    kadin = "A woman of twenty-nine, blond braid, wearing a green canvas jacket, grey trousers, and orange boots. The ruined city wall of Ani has a broken tower on the left, a deep river gorge on the right."
    coban, harita = "Second character: the shepherd, a small old man with one blind eye, wearing a felt cloak, brown trousers, black boots and a knitted cap.", "Key object: the map, a folded old map with a burnt corner."
    son = cizilir(f"{kadin} {coban} {harita} She spreads the map on a fallen capital. The shepherd laughs. ||| {kadin} {coban} He taps the river with his stick, then the tower, then his own chest. ||| {kadin} {coban} She kneels, and a door the size of a tray shows its iron ring.").split(" ||| ")
    assert "fallen stone column top" in son[0], son[0]
    assert "taps the river on the map with his stick" in son[1] and harita in son[1], son[1]
    assert "a small trapdoor shows" in son[2], son[2]
    cocuk, teleskop = "A boy of nine, red hair, wearing blue pajamas with white stars and grey socks. An attic has a round window on the left, old trunks on the right.", "Key object: the telescope, an old brass telescope on a wooden tripod."
    son = cizilir(f"{cocuk} {teleskop} He wipes the lens of the telescope with his sleeve. ||| {cocuk} He turns the ring a hair to the left. Mountains stand up out of the white. ||| {cocuk} He draws in his notebook.").split(" ||| ")[1]
    assert "turns the metal ring of the telescope slightly to the left" in son and "In the round eyepiece, mountains" in son and teleskop in son, son
    adam, ag = "A man of forty, stocky, thick black beard, wearing a rubber apron over a striped sweater, black trousers and yellow boots. A small fishing pier has stacked crates on the left.", "Key object: the net, a torn orange fishing net."
    son = cizilir(f"{adam} {ag} The hole is big enough for a dolphin to swim through. He pulls the net over his knees. ||| {adam} The wooden needle dives under, comes up, dives again. He bites the cord and spits out the end. ||| "
                  f"{adam} {ag} He holds the net up against the bulb. Not a single hole. The gull has his sandwich.")
    assert "The hole is very big." in benzetmesiz(son) and "needle dives under the mesh of the net" in son and "the end of the cord" in son and "single hole" not in son and "holds his sandwich in its beak" in son, son


def test_sabun_kulesi_selam_vermez_devrilir():
    """Halep'te sabun kulesi (223. tur): "the whole tower bows politely", "the green wall of it", "One bar" çizilemiyor ya da başka şeye bağlanıyordu."""
    kiz, sabun = "A girl of twelve, slim, black bob haircut, wearing a yellow raincoat, blue jeans, and red rubber boots. A covered stone market in old Aleppo has soap towers on the left, copper trays on the right.", "Key object: the soap, a square green bar of laurel soap with a stamped star."
    son = cizilir(f"{kiz} {sabun} The tower of soap leans. It leans a little more. ||| {kiz} {sabun} The girl stretches on her toes and holds both hands against the green wall of it. One bar slides out and lands on the floor. ||| {kiz} {sabun} She picks up the bar with the star, smells it, and the whole tower bows politely to the two of them and comes down.").split(" ||| ")
    assert "green wall of the tower of soap" in son[1] and "One bar of soap slides out" in son[1], son[1]
    assert "the whole tower tips over and comes down" in son[2] and "bows" not in son[2], son[2]


def test_berber_koltuga_oturur_aynadaki_kendi_yuzudur():
    """Boş dükkândaki berber (223. tur): "He sits down in it" usturaya oturuyor, aynaya "a younger man" diye ikinci bir adam giriyor, yüz köpüğün altında kayboluyordu."""
    from otonom_denetci import _insan
    berber, ustura = "A man of sixty-eight, slender, black skin, white stubble, wearing a grey flat cap, a burgundy cardigan, and dark trousers. A tiny barbershop has one red leather chair in the middle, a cracked mirror on the left.", "Key object: the razor, a straight razor with a bone handle."
    son = cizilir(f"{berber} {ustura} He strops the razor anyway. In the mirror the chair is empty too. ||| {berber} He sits down in it himself, tucks the cloth into his collar, and works the brush until his face disappears. Only two eyes are left and they are laughing. ||| {berber} When he wipes off the last of the foam, a younger man looks back at him for a second. He gives him a tip.").split(" ||| ")
    assert "sits down in the chair" in son[1] and "razor" not in son[1].split("collar")[0], son[1]
    assert "brushes white foam over his cheeks and chin" in son[1] and "disappears" not in son[1] and "are left" not in son[1], son[1]
    assert "his own clean-shaven face looks back from the mirror" in son[2] and "gives himself a tip" in son[2], son[2]
    assert _insan(son[2]) == 1, son[2]


def test_lavtayi_kor_kesis_calar_boyali_jaguar_kadehtedir():
    """Japon kalesi ve Copan (223. tur): çalan, lavtayı taşıyan keşiştir, kahraman oğlan değil; jaguar kadehin üstündeki resimdir; beş yaşındaki çocuğa sakal çizilmez."""
    oglan = "A boy of ten, wiry, black topknot, wearing a patched indigo jacket and straw sandals. A snowy castle gate in Japan in 1590 has stone walls on the left, a red bridge on the right."
    bey, kesis = "Second character: the lord, a stern man of fifty with a thin moustache, wearing black armor with gold cords.", "Third character: the blind monk, an old blind monk with a shaved head, wearing a grey robe and carrying a lute."
    son = cizilir(f"{oglan} {kesis} The guards have crossed their spears. The monk smiles at them. ||| {oglan} {bey} {kesis} He sits down in the snow and plays. Snow falls off the roof as if somebody had asked it to. ||| {oglan} {bey} {kesis} The lord walks across the red bridge alone and kneels, and his armor makes the sound of a dropped kitchen.").split(" ||| ")
    assert "The blind monk sits down in the snow and plays" in son[1], son[1]
    assert "kneels." in son[2] and "kitchen" not in son[2], son[2]
    kadin, kadeh = "A woman of forty-five, strong, grey-streaked black hair, wearing a white huipil with red embroidery. A Maya courtyard in Copan in 740 has a carved stone stela on the left, a cacao tree on the right.", "Key object: the cup, a tall painted clay cup with a jaguar on it."
    torun = "Second character: the grandson, a boy of five with a shell necklace."
    son = cizilir(f"{kadin} {torun} {kadeh} She pours the cacao from high up. ||| {kadin} {torun} {kadeh} She reads the glyphs around the rim. Her own name is on it, where a king's should be. ||| {kadin} {torun} {kadeh} She gives the foam to the grandson, who comes out of the cup with a brown beard, and the jaguar between her hands seems to lick its lips.").split(" ||| ")
    assert "Her own name is on it." in son[1] and "king" not in son[1], son[1]
    assert "brown foam around the lips" in son[2] and "beard" not in son[2] and "the painted jaguar on the cup" in son[2], son[2]


def test_eski_ampul_ve_uzaktaki_kol():
    """Fener bekçisi (223. tur): "The old one is black inside" neyin eskisi olduğunu söylemiyor, "somebody lifts an arm" kareye ikinci bir kişi sokuyordu."""
    bekci, ampul = "A man of fifty-five, big, grey crew cut, wearing an orange safety vest over a grey hoodie, blue jeans, and work boots. A lighthouse lamp room has a huge glass lens in the middle, a curved window on the left.", "Key object: the bulb, a glass bulb as big as a melon."
    son = cizilir(f"{bekci} {ampul} He carries the bulb up the spiral stairs. ||| {bekci} {ampul} The old one is black inside. He unscrews it, a quarter turn at a time. ||| {bekci} It clicks. The beam swings out over the water and finds one small boat. Down there somebody lifts an arm.").split(" ||| ")
    assert "The old bulb is black inside" in son[1], son[1]
    assert "somebody" not in son[2] and "small boat" in son[2], son[2]


def test_kayip_harf_bulununca_cizilir():
    """Mainz'da basımevi (224. tur): "A letter is missing" denen sahneye harf çiziliyor, ayakkabıdan çıkanın ve kâğıtta görünenin harf olduğu yazmıyordu."""
    kiz, harf = "A girl of eleven, small, olive skin, brown hair under a linen cap, wearing a grey wool dress and wooden clogs. A printing workshop in Mainz in 1454 has a big wooden press in the middle, type cases on the right.", "Key object: the letter, a small lead letter g."
    usta = "Second character: the printer, a broad man of fifty with a long forked beard, wearing a leather apron."
    son = cizilir(f"{kiz} {usta} {harf} A letter is missing. The printer has emptied three drawers and both his pockets. He looks at the ceiling, where no letter has ever been. ||| {kiz} She finds it in her clog. She holds it up between two fingers. ||| {kiz} {usta} The printer leans on the bar with his whole weight. They bend over the paper, two heads, and there it is, in the middle of a word.").split(" ||| ")
    assert "missing" not in son[0] and harf not in son[0] and "has ever been" not in son[0], son[0]
    assert "finds the lead letter in her clog" in son[1] and harf in son[1], son[1]
    assert "there is the lead letter" in son[2] and "their heads close together" in son[2] and harf in son[2], son[2]


def test_maket_kasabadaki_kiz_figurdur_tekerlek_lokomotifindir():
    """Tavan arasındaki maket tren (224. tur): kibrit boyundaki kız gerçek bir çocuk, "her" odada bir kadın oluyordu; tekerleğin neyin tekerleği olduğu yazmıyordu."""
    from otonom_denetci import _insan
    dede, loko = "A man of seventy-four, thin, white hair combed back, wearing a brown corduroy jacket and a green bow tie. A small attic has a model railway town on a big table in the middle, a round window on the left.", "Key object: the locomotive, a tiny black steam locomotive with a red wheel."
    son = cizilir(f"{dede} He oils the wheels with the tip of a needle. One drop too many, and the driver would have to swim. ||| {dede} {loko} The locomotive crosses the bridge, passes the church, the school where he sat in the third row. In front of the station stands a girl in a yellow coat, no taller than a match. ||| {dede} He stops the train in front of her. Today he takes the tweezers, lifts her up, and sets her down inside.").split(" ||| ")
    assert "wheels of the locomotive" in son[0] and "driver" not in son[0] and "tip of the tip" not in son[0], son[0]
    assert "tiny painted figurine of a girl in a yellow coat" in son[1] and "third row" not in son[1], son[1]
    assert "in front of the tiny figurine" in son[2] and " her " not in son[2] and _insan(son[2]) == 1, son[2]


def test_mavi_kusak_tarifindeki_kusaktir():
    """Karate salonu (224. tur): ana eşya yeni kahverengi kuşaktır, çözülen "the blue one" belindeki mavi kuşaktır."""
    kiz, kusak = "A girl of fifteen, athletic, dark brown skin, braids tied back, wearing a white karate uniform with a blue belt. An empty school gym has a wooden floor, climbing bars on the left.", "Key object: the belt, a new brown karate belt still folded."
    son = cizilir(f"{kiz} {kusak} The brown belt lies on the floor, folded the way it came. ||| {kiz} She unties the blue one. It has gone pale where the knot sat, four years in the same place. ||| {kiz} {kusak} The new one is stiff and will not listen. Left over right, under, pull. She bows to the empty gym.").split(" ||| ")
    assert "neatly folded" in son[0], son[0]
    assert "unties the blue belt" in son[1] and "four years" not in son[1], son[1]
    assert "The new belt is stiff." in son[2] and "listen" not in son[2] and "Left over" not in son[2], son[2]


def test_gecidi_sayan_cocuktur_yol_ucurumda_biter():
    """Tibet geçidi (224. tur): "He counts: one old man, one yak" diyen yaşlı adam değil çocuktur; saydıkları kareye ikinci kez çizilmez."""
    dede = "An old man of eighty, bent, deep brown skin, white beard, wearing a saffron robe and a wool shawl. A mountain path in Tibet in 1700 has a cairn with prayer flags on the left, a drop on the right."
    cocuk, okuz = "Second character: the boy, a boy of nine with red cheeks, wearing a sheepskin coat.", "Third character: the yak, a shaggy black yak with a bell."
    son = cizilir(f"{dede} {okuz} The path has gone. Where it was there is air, and far below, a river. The old man sits down on a stone. ||| {dede} {cocuk} {okuz} The boy leads the yak along the rock. ||| {dede} {cocuk} {okuz} On the other side he counts: one old man, one yak, one book. Then he counts again and remembers himself. The old man puts the shawl around both of them and the wind has to go around.").split(" ||| ")
    assert "The path breaks off at the edge of the drop." in son[0] and "there is air" not in son[0], son[0]
    assert "the boy counts on the fingers of one hand" in son[2] and "one yak" not in son[2] and "remembers" not in son[2] and "has to go" not in son[2], son[2]


def test_tomurcuk_orkidenindir_biri_gibi_benzetmesi_silinir():
    """Serada orkide (224. tur): "One bud" neyin tomurcuğu belli değildi; "like someone who has been holding a secret" kişi sorularını düşürüyordu."""
    from otonom_kareler import benzetmesiz
    kadin, orkide = "A woman of twenty-six, slender, East Asian features, long black ponytail, wearing a yellow raincoat over a grey sweater, and rubber gloves. A wet greenhouse has rows of orchids on the left, a potting bench in the middle.", "Key object: the orchid, a dark purple orchid with one closed bud."
    son = cizilir(f"{kadin} One bud has been closed since March. She wipes each leaf with a wet cloth and does not look at it, so as not to put it under pressure. ||| {kadin} When she turns around the bud has a crack, and something purple is pushing from the inside. ||| {kadin} {orkide} The orchid opens all at once, like someone who has been holding a secret.").split(" ||| ")
    assert "One bud of the orchid" in son[0] and orkide in son[0] and "pressure" not in son[0], son[0]
    assert "a purple petal shows through it" in son[1], son[1]
    assert benzetmesiz("It opens all at once, like someone who has been holding a secret.") == "It opens all at once."
    assert benzetmesiz("He carries it over both arms like a sleeping child and lays it down.") == "He carries it over both arms and lays it down."
    assert benzetmesiz("She looks like someone who has not slept.") == "She looks like someone who has not slept."


def test_el_golgesi_hayvan_degil_golgedir():
    """Battaniye çadırı (225. tur): elle yapılan tavşan ve kartal gölgedir, odaya gerçek kurt ve kartal giriyordu."""
    oglan, fener = "A boy of eight, thin, pale skin, red hair, wearing striped pyjamas and a paper crown. A bedroom at night has a bunk bed on the left, a tent made of blankets in the middle.", "Key object: the torch, a silver torch with a cracked glass."
    son = cizilir(f"{oglan} {fener} The torch flickers, and the wolf on the blanket wall loses an ear. He shakes it. The wolf gets it back, plus a second tail. ||| {oglan} He makes a rabbit with two hands, then an eagle that is mostly thumbs. The eagle flies over the bunk bed. ||| {oglan} {fener} The light goes yellow, then brown, then out. He lies on his back, and his hands go on talking in the dark.").split(" ||| ")
    assert "the shadow of the wolf on the blanket wall trembles" in son[0] and "second tail" not in son[0], son[0]
    assert "makes the shadow of a rabbit on the wall with both hands, then the shadow of an eagle." in son[1] and "The shadow of the eagle flies" in son[1], son[1]
    assert "The light goes out." in son[2] and "talking" not in son[2], son[2]


def test_satranc_krali_kisi_sayilmaz():
    """Grönland'da uzun ev (225. tur): "The king has fallen into the porridge" bir satranç taşıdır, kral sanılınca bütün kişi ve el soruları düşüyordu."""
    from otonom_denetci import sahne_sorulari
    kadin, tas = "A woman of thirty-five, strong, pale skin, two long red braids, wearing a green wool dress with bronze brooches. A longhouse in Greenland in 1000 has a fire pit in the middle, a loom on the left.", "Key object: the chess piece, a small walrus ivory king with a crown."
    skald = "Second character: the skald, an old man with one eye and a white beard, wearing a bearskin."
    son = cizilir(f"{kadin} {skald} The king has fallen into the porridge. The skald goes on with his story. ||| {kadin} {skald} She fishes it out with the ladle and sets it back on the board. Two moves. The skald looks at his side of the board with the eye he has. ||| {kadin} {skald} {tas} He tips his own king over with one finger and laughs.").split(" ||| ")
    tarif = "Key object: the chess king, a small walrus ivory chess king with a crown."
    assert "The chess king has fallen into the porridge" in son[0] and tarif in son[0], son[0]
    assert "back on the chess board" in son[1] and "Two moves" not in son[1] and "with his one eye" in son[1] and "the small out" not in son[1], son[1]
    assert "his own chess king over" in son[2] and tarif in son[2], son[2]
    assert any(t == "kisi" for t, *_ in sahne_sorulari(kadin, "The chess king has fallen into the porridge. The skald goes on with his story.", skald, tarif)), "kişi sorusu düştü"


def test_filmi_acan_it_ana_esyadir():
    """Bostandaki balkabağı (225. tur): film "Overnight it has grown past the fence" diye açılıyor, balkabağı ilk iki sahnede hiç çizilmiyordu; "It is raining" hava kalır."""
    nine, kabak = "A woman of eighty-four, tiny, white braid, wearing a black dress and a blue checked apron. A hilltop kitchen garden has bean poles on the left, a stone well in the middle.", "Key object: the pumpkin, a huge orange pumpkin with a grey stem."
    son = cizilir(f"{nine} Overnight it has grown past the fence. She walks around it with her hands on her back. It answers. ||| {nine} She rolls up her sleeves and tries to lift it. It does not take her seriously. ||| {nine} {kabak} The pumpkin rides down the path in a wheelbarrow.").split(" ||| ")
    assert "Overnight the pumpkin has grown" in son[0] and kabak in son[0] and "answers" not in son[0], son[0]
    assert "lift the pumpkin" in son[1] and "seriously" not in son[1], son[1]
    son = cizilir(f"{nine} It is raining over the garden. She closes the gate. ||| {nine} She opens her umbrella. ||| {nine} {kabak} The pumpkin rides down the path.").split(" ||| ")
    assert "pumpkin" not in son[0], son[0]


def test_dalgic_basligi_tek_kisidir():
    """İskelede dalgıç (225. tur): "both of them look at the water" kadın ile başlığıdır, yanına ikinci biri çiziliyordu; başlıktan deniz değil deniz suyu akar."""
    kadin, baslik = "A woman of forty-four, sturdy, short silver hair, wearing a navy diving suit rolled down to the waist and a white t-shirt. A wooden jetty has coils of rope on the left, a rusty ladder in the middle.", "Key object: the helmet, a dented copper diving helmet with a round window."
    son = cizilir(f"{kadin} {baslik} She lifts the helmet off and the sea runs out of it, over her shoulders. A shrimp is the last to leave. ||| {kadin} {baslik} She turns it round in her lap. The dent has the shape of a hull. ||| {kadin} {baslik} She rubs the window with her sleeve until it shows a sky. Then she carries the helmet to the end of the jetty, sits down beside it, and both of them look at the water.").split(" ||| ")
    assert "sea water runs out of it" in son[0] and "A shrimp drops out." in son[0], son[0]
    assert "shape of a hull" not in son[1], son[1]
    assert "the window of the helmet" in son[2] and "both of them" not in son[2] and "and looks at the water" in son[2], son[2]


def test_eldeki_fotograf_makinesi_cekim_sozu_degildir():
    """Uçak enkazındaki fotoğraf makinesi (225. tur): "The camera hangs by its strap" çekim tarifi sanılıyor, adlandırma kuralları o sahneyi olaysız sayıyordu."""
    from otonom_kareler import KAMERA
    for x in ("The camera hangs out of the window by its strap.", "She lifts the camera and takes a photograph.", "An old silver film camera lies on the sand.", "He looks straight into the camera."):
        assert not KAMERA.search(x), x
    for x in ("The camera pushes in slowly.", "Medium shot, static camera.", "Slow camera push-in on his face.", "Handheld camera, close-up.", "The camera rests on her face.", "Old camera movement, 35mm."):
        assert KAMERA.search(x), x


def test_iskenderiye_sepetinden_eksik_tomar():
    """İskenderiye limanı (225. tur): "One is missing. The girl pulls it out of her sleeve" bir papirüs tomarıdır; sütun yatmaz devrilir, çatı "yakalanmaz" yanar."""
    genc, sepet = "A young man of twenty-two, lean, black hair tied with a leather band, wearing a short brown tunic, bronze greaves, and sandals. The harbour of Alexandria in 47 BC has burning ships on the left, white columns on the right.", "Key object: the scroll basket, a tall wicker basket full of papyrus scrolls."
    kiz = "Second character: the girl, a girl of six with cropped hair, wearing a soot-stained yellow dress."
    son = cizilir(f"{genc} {kiz} {sepet} The roof has caught. He comes out of the smoke with the basket on his back. ||| {genc} {kiz} {sepet} The girl throws the contents of a flower vase over him. He puts the basket down and kneels, not to pray but to count. ||| {genc} {kiz} {sepet} One is missing. The girl pulls it out of her sleeve, where it has been the whole time, quite warm. Behind them a column lies down in the harbour.").split(" ||| ")
    assert "The roof is on fire." in son[0], son[0]
    assert "the water from a flower vase" in son[1] and "pray" not in son[1], son[1]
    assert "pulls a papyrus scroll out of her sleeve." in son[2] and "missing" not in son[2] and "a column topples over" in son[2], son[2]


def test_turtadan_dusen_muhurdur_aslan_kabartmadir():
    """İskoç şatosunun mutfağı (226. tur): "Something falls out of the pie" filmin gümüş mührüdür; sosu silince "a lion comes out" gerçek aslan değil, mührün kabartmasıdır."""
    kiz, asci = "A girl of sixteen, slender, freckled, auburn hair pinned under a cap, wearing a grey wool dress with a white apron. The kitchen of a castle in Scotland in 1542 has a huge hearth on the left, a long oak table in the middle.", "Second character: the cook, a giant woman of fifty with red arms, wearing a stained linen apron."
    muhur = "Key object: the seal, a heavy silver seal on a ribbon."
    son = cizilir(f"{kiz} {asci} Something falls out of the pie. The cook lays her hand on the girl's shoulder. ||| {kiz} {asci} She wipes the gravy off with her thumb, and a lion comes out, then a crown. Nobody says whose it is. The fire does all the talking. ||| {kiz} {asci} {muhur} Then the seal drops into the glove of the cook.").split(" ||| ")
    assert "The seal falls out of the pie." in son[0] and muhur in son[0], son[0]
    assert "gravy off the seal" in son[1] and "an engraved lion appears on it, then a crown." in son[1] and muhur in son[1] and "Nobody" not in son[1] and "talking" not in son[1], son[1]


def test_teleskopta_bulunan_defter_degildir():
    """Gözlemevi (226. tur): "There it is" diyen gökbilimci defterini bulmuş sayılıyordu; kaybolan eşya yoksa teleskoba bakılır."""
    kadin, defter = "A woman of thirty-seven, lean, olive skin, dark hair in a bun, wearing a white lab coat over a blue dress. An observatory dome has a great brass telescope in the middle, a star chart on the left.", "Key object: the notebook, a worn green notebook full of numbers."
    son = cizilir(f"{kadin} {defter} She climbs the ladder with the notebook between her teeth. ||| {kadin} There it is. Small, a little to the left of where everybody said. She writes down the number. ||| {kadin} {defter} She tears the old page out of the notebook, very quietly, so as not to frighten it away.").split(" ||| ")
    assert "looks into the eyepiece of the telescope" in son[1] and "There is" not in son[1] and "everybody" not in son[1], son[1]
    assert "frighten" not in son[2], son[2]


def test_buzdaki_ayak_kugunun_kayan_dikilitastir():
    """Donmuş kanal ve Asvan (226. tur): "the foot comes up" kuğunun ayağıdır; "It slides" kızaktaki dikilitaştır, tarifi sahneye girmiyordu."""
    oglan, kugu = "A boy of nine, small, pale, blond hair, wearing a grey duffle coat and green rubber boots. A frozen canal in Amsterdam has narrow brick houses on the left, a moored houseboat in the middle.", "Second character: the swan, a large white swan."
    son = cizilir(f"{oglan} {kugu} The ice has taken the swan by one foot during the night. ||| {oglan} {kugu} He pours warm tea on the ice. Then the foot comes up, black and wet. The swan stretches. ||| {oglan} {kugu} The swan walks off across the ice. He lets it.").split(" ||| ")
    assert "One foot of the swan is frozen fast in the ice" in son[0], son[0]
    assert "the swan's foot comes up" in son[1] and "lets it" not in son[2], son
    adam, tas = "A man of thirty, big, black skin, shaved head, wearing a white linen kilt and a broad bead collar. A river landing at Aswan in 1400 BC has granite blocks on the left, a wooden barge in the middle.", "Key object: the obelisk, a long rose granite obelisk on a sledge."
    kiz = "Second character: the girl, a girl of seven with a side braid, wearing a plain linen dress."
    son = cizilir(f"{adam} {tas} The obelisk does not want to leave. ||| {adam} {kiz} The girl empties a jar of water onto the sand. ||| {adam} {kiz} It slides. The girl sits on the tip and waves.").split(" ||| ")
    assert "The obelisk stands still." in son[0] and "The obelisk slides." in son[2] and tas in son[2], son


def test_cignenen_fotografta_sakal_cikmaz():
    """Marakeş'te keçi (226. tur): çiğnenen pasaport fotoğrafı "now has a beard" diye kadına sakal çizdiriyordu; yırtılan, keçi değil faturadır."""
    kadin, keci = "A woman of twenty-eight, tall, black skin, short natural hair, wearing a red windbreaker, black leggings, and white running shoes. A street in Marrakech has brass lamps on the right, a clay arch at the end.", "Second character: the goat, a brown goat with one broken horn."
    pasaport = "Key object: the passport, a dark red passport with a gold stamp."
    son = cizilir(f"{kadin} {keci} {pasaport} The goat looks up with the passport in its mouth. ||| {kadin} {keci} She runs after the goat with her arms out. ||| {kadin} {keci} Her photo has been chewed at one corner and now has a beard. She writes a bill, looks at the goat, and tears it up.").split(" ||| ")
    assert "Her photo in the passport has been chewed at one corner." in son[2] and "beard" not in son[2] and pasaport in son[2], son[2]
    assert "tears the bill up" in son[2], son[2]


def test_yufkanin_son_hali_cizilir_pirinc_parsin_kulagi():
    nine, oklava = "An old woman of eighty, white headscarf, wearing a flowered vest, baggy blue trousers and black shoes. A village courtyard has a clay oven on the left, a mulberry tree on the right.", "Key object: the rolling pin, a long thin wooden rolling pin."
    son = cizilir(f"{nine} The dough was a ball. Now it is a moon. Now it is a sheet so thin that the grain of the table shows through it. ||| {nine} {oklava} She lays it on the hot iron. Brown islands rise and burst. She flips it with the tip of the rolling pin. ||| {nine} She tears it in two.").split(" ||| ")
    assert "The dough is a sheet so thin" in son[0] and "moon" not in son[0], son[0]
    assert "hot iron griddle" in son[1] and "Brown bubbles rise" in son[1], son[1]
    assert "flatbread is already broken in two" in son[2], son[2]
    firinci, hamur = "An old man in his early sixties, heavyset, grey stubble, wearing a white baker's apron over a blue striped shirt, grey trousers and white clogs. A small village bakery has wooden shelves on the left, a brick oven on the right.", "Key object: the dough, a large smooth ball of pale bread dough."
    son = cizilir(f"{firinci} {hamur} He slams the dough onto the floured table. ||| {firinci} He breaks it in half, the crust crackling.").split(" ||| ")
    assert "loaf" in son[1] and "flatbread" not in son[1], son[1]          # fırından çıkan yufka değil, somundur
    kiz = "A girl of nine, two puffed braids, wearing a beige linen dress with a blue bead necklace and brown sandals. A royal workshop in Benin in 1550 has clay molds on the left, a glowing furnace on the right."
    usta, pars = "Second character: the caster, a muscular man of fifty with burn scars on his arms, wearing a brown wrap cloth and brown sandals.", "Key object: the leopard, a brass leopard with a spotted back."
    son = cizilir(f"{kiz} {usta} The metal has the color of the sun. ||| {kiz} {usta} The king does not like to wait. The caster breaks the mold, and under the black crust an ear appears. ||| {kiz} {usta} {pars} She rubs the back with sand. The leopard shows its teeth.").split(" ||| ")
    assert "king" not in son[1] and "a brass ear of the brass leopard appears" in son[1] and pars in son[1], son[1]
    assert "rubs the back of the brass leopard" in son[2], son[2]


def _tur227(bas, *olaylar):
    return " ||| ".join(f"{bas} {o} Medium wide shot, the full subject in the frame." for o in olaylar)


def test_kopruden_gecmeyen_yakin_boynuzu_ve_nefesi():
    """"which is a horn" elde kopuk boynuz, "breathes out" adamın inen omuzları oluyordu (Nepal, 227. tur)."""
    from otonom_kareler import benzetmesiz
    bas = ("A man of thirty-four, tan skin, short black beard, wearing an orange rain jacket. A rope bridge in Nepal has a wooden hut on the far side. Second character: the porter, a small woman of forty-five, "
           "wearing a purple wool shawl. Third character: the yak, a huge black yak with a red tassel on one horn.")
    s = cizilir(_tur227(bas, "Halfway across, the yak has changed its mind. The bridge swings, and he holds on to the only thing within reach, which is a horn.",
                        "The yak puts its nose in his hood and breathes out, and he disappears in the cloud."))
    assert "the yak stands still" in s and "holds on to the yak's horn" in s
    assert "breathes out a cloud of white steam around him" in benzetmesiz(s) and "lowers his shoulders" not in s


def test_ejderha_basi_geminin_yerine_tasinir():
    """"The ship has no face yet. The shipbuilder carries it": kucakta gemi taşınıyordu (Viking limanı, 227. tur)."""
    bas = ("A man of forty-two, ruddy skin, red beard, wearing a blue wool cloak. A Viking harbour in Norway has a long dragon ship on the left. Second character: the shipbuilder, an old woman of seventy with tar-black hands, "
           "wearing a leather apron. Third character: the son, a boy of eight with straw-blond hair, wearing a grey tunic.")
    anahtar = "Key object: the dragon head, a carved oak dragon head with open jaws."
    s = cizilir(_tur227(bas, f"{anahtar} The ship has no face yet. The shipbuilder carries it along the pier in her arms, and the boy walks backwards in front of it, making teeth.",
                        "He lifts it onto the stem with a grunt. It looks left. The old woman spits, hits it once with the flat of her hand, and now it looks at the sea.",
                        "The boy puts his fist into the jaws and counts his fingers. The red beard laughs until the whole pier shakes."))
    assert "carries the dragon head along the pier" in s and "lifts the dragon head onto the stem" in s and "The dragon head faces left" in s and "now it faces the sea" in s
    assert "the jaws of the dragon head" in s and "red beard laughs" not in s and "pier shakes" not in s and "with bared teeth" in s


def test_saatin_dislisi_insan_disi_degildir():
    """"a tooth finds its neighbour" insan dişi, "the bird hits him" gerçek kuş çiziyordu (saatçi, 227. tur)."""
    bas = "A man of seventy-four, pale wrinkled skin, white hair, wearing a brown cardigan. A clock repair shop has wall clocks on the left, a workbench in the middle."
    anahtar = "Key object: the cuckoo clock, a small carved wooden cuckoo clock."
    s = cizilir(_tur227(bas, f"{anahtar} The cuckoo has not come out since the spring. He looks in, and something looks out at him that is only dust.",
                        "He counts, he holds his breath longer than a man of his age should. Somewhere inside, a tooth finds its neighbour.", "Then the door flies open and the bird hits him on the nose."))
    assert "door of the cuckoo clock is shut" in s and "there is only dust inside" in s and "Inside the cuckoo clock, a tiny brass gear clicks into place" in s
    assert "bird" not in s and "tooth" not in s and "of his age should" not in s and s.count(anahtar) >= 2


def test_testinin_boynu_ve_sirttaki_sepet():
    """"The neck leans, folds" kadının boynu, "only the basket can be seen ... by itself" uçan sepet oluyordu (çömlekçi, çay bahçesi, 227. tur)."""
    bas = "A woman of forty-four, brown skin, black hair, wearing a grey apron. A pottery studio has a potter's wheel in the middle, a brick kiln on the right."
    s = cizilir(_tur227(bas, "Key object: the jug, a tall clay jug with a narrow neck. She presses with one thumb, and it has a waist.", "Too thin. She sees it a second before it happens. The neck leans, folds, sits down on its own shoulder.",
                        "Then she takes the wire, cuts it off the wheel as it is, crooked, and carries it to the kiln."))
    assert "the clay narrows in the middle" in s and "The neck of the jug leans" in s and "cuts the jug off the wheel, still crooked" in s and "Too thin" not in s and "before it happens" not in s
    bas = "A woman of eighty, silver braid, wearing a black headscarf and a long dark skirt. A mountain terrace has rows of tea bushes in the middle."
    s = cizilir(_tur227(bas, "Key object: the basket, a tall wicker back basket. She picks two leaves and a bud, and throws them over her shoulder without looking.",
                        "Now only the basket can be seen, going along above the bushes by itself.", "She sets the basket down at the door and nods at the valley, which is not there."))
    assert "over her shoulder into the basket on her back" in s and "She walks along between the bushes with the basket on her back" in s and "by itself" not in s and "not there" not in s


def test_kutuyla_dans_ve_hamamdaki_halkalar():
    """Tek kişilik filmde "the two of them dance" kutuyla sallanmaktır; "watches the rings" suya bakmaktır (227. tur)."""
    bas = "A young man of nineteen, black skin, short twists, wearing a green delivery jacket and a red cap. A stairwell has stone steps in the middle."
    s = cizilir(_tur227(bas, "Key object: the cake box, a square white cake box with a blue ribbon. The box slides, he bends, it slides back, and for a moment the two of them dance.",
                        "At the last door he straightens his cap and the ribbon and his face, in that order."))
    assert "he sways with the cake box" in s and "two of them" not in s and "in that order" not in s and "his face" not in s
    bas = "A woman of thirty-three, olive skin, black hair in a low knot, wearing a white stola. A bathhouse in Pompeii has a marble basin in the middle."
    s = cizilir(_tur227(bas, "Rings run across the water, and nobody has thrown anything in. She holds still and watches the rings.", "Through the window, above the mountain, stands a tree of smoke."))
    assert "Ripples run across the water." in s and "watches the ripples" in s and "rises a tall column of smoke" in s


def test_davulda_uyuyan_horozdur():
    """"Somebody has decided to sleep in the drum": horoz sahnede yoktu, "the skin" insan derisi oluyordu (Gana, 228. tur)."""
    bas = ("A boy of fourteen, black skin, close-cropped hair, wearing a green football shirt. A river village in Ghana has a big baobab in the middle. Second character: the grandmother, a tiny woman of seventy-five, "
           "wearing a blue dress. Third character: the rooster, a white rooster with a torn comb.")
    s = cizilir(_tur227(bas, "Key object: the drum, a tall carved wooden drum. Somebody has decided to sleep in the drum. The boy shakes it, and out comes first a feather, then a great deal of bad temper.",
                        "The rooster has the baobab, the boy has the drum, and neither will give way. The grandmother puts down her net.",
                        "Now it sits on the boy's shoulder and looks over the crowd that is not there yet. He strikes the skin once."))
    assert "The rooster is asleep inside the drum" in s and "then the rooster" in s and "The rooster sits in the baobab, the boy holds the drum" in s
    assert "The rooster sits on the boy's shoulder." in s and "skin of the drum" in s and "crowd" not in s


def test_ana_esya_guvercinse_adiyla_ucar():
    """"Nineteen have come home", "the speck ... grows wings": ilk iki karede güvercin yoktu (Lahor, 228. tur)."""
    bas = "An old man of eighty-one, brown skin, white beard, wearing a grey wool waistcoat. A rooftop in Lahore has a wooden pigeon loft on the left."
    s = cizilir(_tur227(bas, "Nineteen have come home. He has counted them three times, once aloud. He stands at the wall with his face turned up, and the sky has nothing to say.",
                        "A speck. It could be dust, it could be his eyes. He whistles on two notes, and the speck makes up its mind and grows wings.",
                        "Key object: the pigeon, a white pigeon with a blue ring on its leg. It falls into his hands more than it lands. He carries it inside under his waistcoat, next to the other heart."))
    assert "Nineteen pigeons sit on the loft" in s and "the pigeon flies toward him" in s and "The pigeon lands in his hands" in s and "other heart" not in s and "could be" not in s


def test_kaliptan_cikan_candir_ve_parlayan_boncuktur():
    """"something in there is looking back at the boy" kalıpta yüz, "Something green shines" belirsiz bir şey çizdiriyordu (Moskova, Tenoçtitlan, 228. tur)."""
    bas = ("A boy of twelve, pale, ash-blond hair, wearing a brown linen shirt. A bell foundry in Moscow has a huge clay mould in a pit in the middle. Second character: the founder, a giant man of fifty-five with a grey beard, "
           "wearing a leather coat.")
    s = cizilir(_tur227(bas, "The metal comes out of the furnace and goes down into the earth. Nobody is allowed to speak.",
                        "For three days they have listened to the ground. The founder breaks the clay away with a hammer, and something in there is looking back at the boy, brown and wet and very large.",
                        "Key object: the bell, a great bronze bell. The boy may strike first, because his hands are clean of every sin but soot. He swings the log on its ropes."))
    assert "flows down into the clay mould in the pit" in s and "the bell shows underneath" in s and "The boy strikes first." in s and "sin" not in s.split() and "For three days" not in s
    bas = "A woman of twenty-four, brown skin, long black braid, wearing a turquoise cotton huipil. A market in Tenochtitlan has a canal on the right. Second character: the merchant, a stout man of forty, wearing a white cloak."
    s = cizilir(_tur227(bas, "The merchant puts four cocoa beans on the mat. She keeps her fist shut. Something green shines between two fingers.",
                        "Key object: the jade bead, a round green jade bead. She has jumped before the merchant has closed his mouth, and comes up with wet hair. The bead lies on the bottom among the fish and nobody looks for it."))
    assert "The jade bead shines between two fingers" in s and s.count("Key object: the jade bead") == 2 and "She comes up out of the water with wet hair" in s and "nobody" not in s


def test_vincin_kolu_kisi_sorusunu_dusurmez():
    """"a crane arm on the left": gökdelen filminin bütün kişi ve el soruları düşüyordu (228. tur)."""
    from otonom_denetci import _baskasi
    bas = "A man of thirty-nine, ginger stubble, wearing a yellow hard hat. The top of a half-built tower has steel beams in the middle, a crane arm on the left."
    assert not _baskasi(bas, "He closes the box with a click.") and _baskasi("A man of thirty-nine, wearing a yellow hard hat.", "A tattooed arm reaches in from the left.")


def test_calinan_filmin_calgisidir():
    """"It buzzes like a wasp", "The note goes down into the valley", "One note.": çalgı da çalan da karede yoktu (229. tur)."""
    bas = ("A man of forty-eight, tanned, grey ponytail, wearing a faded denim shirt. A desert petrol station has two rusty pumps in the middle. Second character: the waitress, a young woman with a yellow headband, wearing a green uniform. "
           "Third character: the dog, a three-legged brindle dog.")
    s = cizilir(_tur227(bas, "Key object: the guitar, a battered acoustic guitar. The last string but one gives up with a noise like a slap. The dog gets up and changes sides.",
                        "The waitress unwinds the wire from the broken sign, bites off a piece, and holds it out to him without a word.",
                        "It buzzes like a wasp in a can, and it is the best thing that has happened here. She dances with the broom. The dog, on its three legs, keeps better time than either of them."))
    assert "A string of the guitar snaps." in s and "bites off a piece and holds the piece out to him" in s and "He plays the guitar." in s and "hops in time" in s and "holds the dog" not in s
    bas = "A man of sixty-six, pink face, white walrus moustache, wearing a green loden jacket. An Alpine meadow has a wooden hut on the left."
    s = cizilir(_tur227(bas, "Key object: the alphorn, a very long wooden alphorn. He wipes the mouthpiece with his sleeve, plants his boots, fills himself with air down to the buttons.",
                        "The note goes down into the valley and takes its time.", "And there it comes back, a little thinner, from the other side. He takes off his hat to it. Then he sits down on the grass and lets the mountain have the last word."))
    assert "takes a deep breath" in s and "He blows the alphorn toward the valley." in s and "comes back" not in s and "last word" not in s and s.count("Key object: the alphorn") >= 2
    bas = "A shepherd boy, ten years old, blond hair, wearing a sheepskin vest. A green mountain has a path in the middle. Second character: the grandmother, a tiny old woman, wearing a black headscarf."
    s = cizilir(_tur227(bas, "Key object: the horn, a curved ram's horn. He blows into the horn. Only a squeak comes out.", "The grandmother takes it from him and wipes the mouthpiece. A deep note rolls over the valley."))
    assert "The grandmother blows the horn toward the valley." in s and "He blows the horn toward" not in s
    bas = "A woman of seventy, pale, short silver hair, wearing black wool trousers. An empty concert hall has a stage in the middle."
    s = cizilir(_tur227(bas, "Key object: the piano, a black grand piano. She mops around the piano.", "One note. It walks through all the empty rows and comes back and finds her still there. She laughs, and then she plays with the mop leaning against her shoulder."))
    assert "She presses one key of the piano." in s and "she plays the piano with the mop leaning" in s and "empty rows" not in s


def test_sepetteki_panda_ve_sayfadaki_kedi():
    """"The lunch has grown two black ears ... something follows": panda hiçbir karede yoktu; "The culprit ... washes the evidence" kedidir (229. tur)."""
    bas = ("A girl of eight, light brown skin, black bowl cut, wearing a red padded jacket. A bamboo grove has a stone path in the middle. Second character: the grandfather, a bent man of seventy-eight, wearing a grey jacket.")
    panda = "Third character: the panda, a fat young panda. Key object: the lunch basket, a round bamboo basket with a lid."
    s = cizilir(_tur227(bas, f"{panda} The lunch has grown two black ears. The girl stops with one foot on the next step.",
                        "It eats the dumplings one by one, with the good manners of somebody who has all day. The lid it has put on its head. The grandfather bows a little.",
                        "When the basket is empty it holds it out to her, upside down. They walk home, and behind them something follows at a polite distance."))
    assert "The panda has its face in the lunch basket, only its two black ears showing" in s and "The panda eats the dumplings one by one." in s and "It wears the lid of the lunch basket on its head" in s
    assert "The panda holds the empty basket out to her" in s and "the panda follows behind them" in s and "somebody" not in s and s.count("the panda, a fat young panda") == 3
    bas = ("A woman of fifty-eight, ruddy, grey hair under a white linen coif, wearing a dark green wool gown. The scriptorium of an abbey has slanted desks along the left. Second character: the novice, a girl of fifteen, wearing a white habit. "
           "Third character: the cat, a fat orange cat.")
    s = cizilir(_tur227(bas, "Key object: the manuscript, an illuminated manuscript with gold letters. There are four paw prints on the Gospel of Matthew. The novice has both hands over her mouth. The culprit sits on the next desk and washes the evidence.",
                        "She reaches out, and the novice closes her eyes, but the hand only takes the brush.", "Around the first paw print there grows a small gold garden. By evening it looks as if God had planned it, and the cat has been given a place in the margin."))
    assert "on the open page of the manuscript" in s and "The cat sits on the next desk and licks its paw." in s and "her hand only takes the brush" in s and "she paints a small gold garden" in s and "God" not in s
    assert "The same cat is painted in the margin of the page of the manuscript." in s


def test_oyuncak_robot_ve_tahta_at():
    """"The screwdriver is bigger than the patient" hasta çizdiriyordu; "opens the belly" tahta atın karnıdır (229. tur)."""
    bas = "A boy of ten, light brown skin, curly black hair, wearing a striped pyjama shirt. A bedroom at night has a bunk bed on the left, a desk in the middle."
    s = cizilir(_tur227(bas, "One bottle cap too few. He looks under the bed.", "The screwdriver is bigger than the patient. Two red lights open like the eyes of somebody who has overslept.",
                        "Key object: the robot, a small robot made of a tin can with bottle-cap wheels. It rolls to the edge of the desk, stops, and thinks."))
    assert "The robot on the table is missing one bottle cap" in s and "bigger than the robot" in s and "Two red lights glow." in s and "The robot rolls to the edge of the desk and stops." in s
    bas = ("A man of twenty-seven, sunburned, curly black hair, wearing a red tunic. The beach at Troy has black ships on the left. Second character: the carpenter, an old man of sixty-eight, wearing a brown tunic. "
           "Third character: the boy, a boy of eleven with a shaved head, wearing a ragged sheepskin.")
    s = cizilir(_tur227(bas, "The carpenter puts it down between them on the sand. The man laughs until he sees that nobody else does.", "Key object: the wooden horse, a small carved model of a wooden horse. The boy opens the belly with his fingernail.",
                        "The carpenter is already drawing in the sand with a stick. The tide is not allowed to look."))
    assert "The carpenter puts the wooden horse down between them" in s and "opens the belly of the wooden horse" in s and "tide" not in s and "nobody" not in s


def test_ucagin_bakisi_ve_motoru():
    """"the plane gives her a look", "It coughs, it coughs, it catches" (hangar, 229. tur)."""
    bas = "A woman of twenty-nine, dark skin, short locs, wearing an olive flight suit. A small aircraft hangar has a tool chest on the left."
    s = cizilir(_tur227(bas, "Key object: the plane, a yellow single-engine propeller plane. The left tyre is softer than the right one. She kicks it, twice, and the plane gives her a look through its windscreen.",
                        "With her shoulder against the strut she pushes, and for a while there is a discussion.", "It coughs, it coughs, it catches. Her papers fly through the hangar, and she runs after none of them."))
    assert "is half flat" in s and "a look" not in s and "she pushes the plane." in s and "discussion" not in s and "The engine of the plane starts with a puff of grey smoke" in s and "none of them" not in s


def test_benzetmedeki_esya_adi_yerine_gecmez():
    """"the umbrella over his shoulder like a rifle ||| He opens it" (Racastan, 230. tur): "He opens the rifle" yazılıyordu."""
    bas = ("A man of seventy-nine, small, dark brown skin, white stubble, wearing a faded blue turban and a white cotton shirt. A potato field in Rajasthan at dawn has a lone tree on the left.")
    esya = "Key object: the umbrella, a large black umbrella with one bent rib."
    s = cizilir(_tur227(bas, f"{esya} He walks out between the furrows with the umbrella over his shoulder like a rifle. There has been no cloud for a hundred and forty days, and he looks at each place where there is none.",
                        f"{esya} He opens it. One rib hangs down. He sits under it on the dry earth, and his shadow sits down with him.",
                        "Something strikes the cloth. He does not move. Then something strikes it again, and a third time, and he puts out a hand and turns it over, very slowly, as if it belonged to somebody else."))
    assert "opens the rifle" not in s and "He opens the umbrella." in s and "One rib of the umbrella hangs down" in s and "looks up at the cloudless sky" in s and "shadow" not in s
    assert "A raindrop hits the cloth of the umbrella." in s and "turns the palm up" in s and "somebody" not in s and s.count("Key object:") == 3


def test_salyangoz_uc_karede_de_adiyla_gecer():
    """"her nose is so near to it", "She builds it a bridge" (kaldırımda salyangoz, 230. tur): filmin tek canlısı ana eşyaydı, iki karede adı yoktu."""
    bas = "A girl of six, chubby, pale, white-blonde pigtails, wearing a green dinosaur raincoat and red rubber boots. A city pavement after rain has parked bicycles on the left."
    s = cizilir(_tur227(bas, "Everyone is in a hurry except the two of them. She squats with her chin on her knees, and her nose is so near to it that it pulls in one of its horns.",
                        "She builds it a bridge out of a lollipop stick. It thinks about the bridge.",
                        "Key object: the snail, a small brown snail. By the time it has reached the wall the street lamps are on. She has moved with it the whole way, squatting, one boot after the other."))
    assert "so near to the snail that it" in s and "builds the snail a bridge" in s and "stops in front of the bridge" in s and "The snail is at the wall" in s and "Everyone" not in s and "is squatting next to it" in s
    assert "the pigeon could be" not in cizilir(_tur227("A man of fifty, grey stubble, wearing a brown coat. A rooftop in Lahore has a pigeon loft on the left.", "Key object: the pigeon, a white pigeon. He waits.", "It could be dust, it could be his eyes. He waits again."))


def test_tek_notali_trompet_kemik_duduk_ve_papagan():
    """"He has one note", "The parrot has it too" (Napoli), "He puts the bone to his lips" (Kartaca, 230. tur)."""
    s = cizilir(_tur227("A man of twenty-three, skinny, tan skin, curly dark hair, wearing a white football shirt. A rooftop in Naples has laundry lines on the left. Third character: the parrot, a green parrot with a yellow head.",
                        "He has one note and he has had it since Tuesday. The parrot has it too.", "Key object: the trumpet, a shiny brass trumpet. The laundry fills like sails. When he gives the trumpet back it is still warm."))
    assert "He blows the trumpet." in s and "The parrot opens its beak wide beside him." in s and "billows" in s and "He gives the trumpet back." in s
    bas = ("A boy of thirteen, sturdy, olive skin, cropped black hair, wearing a short undyed wool tunic. The harbour of Carthage has a round stone basin in the middle. Second character: the captain, a scarred woman of forty-five, "
           "wearing a purple cloak. Third character: the elephant, a young elephant with painted ears.")
    s = cizilir(_tur227(bas, "The plank holds for the first foot and holds for the second and has something to say about the third. The elephant stops in the middle with its trunk straight up.",
                        "The captain shouts one word. The boy does not shout. He puts the bone to his lips, two short, one long, and walks backwards.",
                        "Key object: the whistle, a small bone whistle. When all four feet are on the deck the ship sinks by a hand. The captain throws the boy a silver coin, and the trunk gets to it first."))
    assert "The plank bends." in s and "in the middle of the plank" in s and "puts the whistle to his lips, and walks" in s and "does not shout" not in s and "a little deeper into the water" in s and "trunk catches it" in s


def test_neon_ustasi_yildiz_haritasi_ve_otomat():
    """"The glass turns orange", "Somewhere between Mars", "The machine hums" (230. tur)."""
    s = cizilir(_tur227("A woman of thirty-three, petite, blunt black bob, wearing a grey linen apron. A neon sign workshop has a workbench with gas burners in the middle.",
                        "The glass turns orange and forgets that it was hard. She has four seconds, perhaps five. Her wrists do the thinking.", "A curve, and another one the other way.",
                        "Key object: the glass tube, a long thin glass tube. She throws the switch. First nothing, then a stutter, then a pink heart that lights up her face from below."))
    assert "The glass tube turns orange." in s and "seconds" not in s and "Her hands move quickly." in s and "bends the hot glass tube into a curve" in s and "A pink neon heart lights up her face" in s
    s = cizilir(_tur227("A man of thirty-five, gaunt, pale, long black hair, wearing a black doublet. An attic room in Prague has a desk covered with papers in the middle. Third character: the raven, a black raven with a silver ring on its leg.",
                        "Somewhere between Mars and the edge of the paper he has lost a whole week. The raven walks across the year 1594 and leaves it behind in small black stars.",
                        "Key object: the star chart, a large star chart on parchment. The line closes. It has never been a circle. The raven says the only word it knows."))
    assert "He bends over the star chart." in s and "walks across the star chart and leaves small black footprints on it" in s and "finishes drawing a curved line" in s and "never been" not in s and "opens its beak wide" in s
    s = cizilir(_tur227("A man of forty-four, muscular, black skin, grey at the temples, wearing a blue surgical gown. A hospital corridor at night has a vending machine with a blue glow on the right.",
                        "Eleven hours are in his shoulders. He puts his forehead against the glass. The machine hums. Then, for no reason at all, a cup drops, and a thin brown stream finds it.",
                        "He sits down on the last chair. Behind the swing doors somebody very new begins to scream, and he closes his eyes and smiles."))
    assert "His shoulders sag." in s and "against the glass of the vending machine." in s and "The vending machine hums." in s and "Then a cup drops" in s and "stream pours into it" in s and "somebody" not in s and "He closes his eyes and smiles." in s


def test_ilk_ucusta_yere_inen_makinedir_kopek_degil():
    """"It comes down hard on one foot" (Kitty Hawk, 231. tur): "The dog comes down hard" yazılıyordu, ilk iki karede de uçak yoktu."""
    bas = ("A boy of ten, freckled, auburn hair, wearing a brown waistcoat. Kitty Hawk beach has a wooden shed on the left. Second character: the mechanic, a lean man of thirty-five with a moustache, wearing a dark suit. "
           "Third character: the dog, a shaggy yellow dog.")
    s = cizilir(_tur227(bas, "It shakes on its rail. The mechanic runs beside it with one hand on the wing until there is no more beach to run on.",
                        "The sand lets go of it. Twelve seconds: the boy has stopped chewing, and the dog barks at the shadow because it can reach that.",
                        "Key object: the flying machine, a biplane of white cloth and spruce. It comes down hard on one foot and stays there, a little crooked, ticking."))
    assert "The flying machine shakes on its rail." in s and "no more beach" not in s and "lifts off the sand and flies low above it" in s and "The boy has stopped chewing" in s and "can reach" not in s
    assert "The flying machine lands hard and stays there" in s and "The dog comes down" not in s and s.count("Key object:") == 3


def test_aynayi_kapan_maymun_ve_sogani_kapan_kaz():
    """"a brown hand comes down from the awning and takes the sun away from her" (Zanzibar), "the most expensive onion in Holland is gone" (Haarlem, 231. tur)."""
    bas = ("A woman of fifty-two, tall, dark brown skin, cropped silver hair, wearing a long ochre coat. The old market square of Zanzibar has a carved door on the left. Second character: the barber, a thin man of thirty, wearing a white tunic. "
           "Third character: the monkey, a small brown monkey with a red collar.")
    s = cizilir(_tur227(bas, "The barber's customer has the whole square for a chair. While he is still looking for his scissors, a brown hand comes down from the awning and takes the sun away from her.",
                        "The monkey has discovered what it can do with it, and the whole market is being looked for, face by face.",
                        "Key object: the mirror, a hand mirror with a silver frame. She does not run. Two hands let go, two hands catch. The barber kisses the glass."))
    assert "She sits on a chair in the middle of the square." in s and "the monkey's brown hand comes down" in s and "takes the mirror away from her" in s and "The monkey turns the mirror in its hands." in s
    assert "The monkey lets go of the mirror, and she catches it." in s and "kisses the glass of the mirror" in s and "does not run" not in s
    bas = ("A woman of twenty-eight, strong, fair skin, blonde braids, wearing a brown wool dress. A tulip field near Haarlem has a windmill on the left. Second character: the merchant, a stout man of fifty, wearing a black velvet suit. "
           "Third character: the goose, a big white goose.")
    s = cizilir(_tur227(bas, "For this the merchant would give his barge, and the horses in front of the barge, and he says so with his hat against his chest. She holds it up between two fingers.",
                        "The goose has been listening. One step, two steps, a neck as long as an arm, and the most expensive onion in Holland is gone.",
                        "Key object: the bulb, a small brown tulip bulb. She opens the beak with her thumb."))
    assert "The merchant pleads with his hat" in s and "holds the bulb up between two fingers" in s and "snatches the bulb with its beak" in s and "onion" not in s


def test_cemberdeki_top_sofradaki_tabak_ve_bos_minder():
    """"The net says it before he does" (pota), "There is nobody on the other cushion ... drinks it for him" (Kyoto), "It hangs from the lamp" (pizzacı), "the red begins to write" (kurdele, 231. tur)."""
    from otonom_denetci import sahne_sorulari
    bas = "A boy of eleven, lanky, dark skin, short twists, wearing a red basketball vest. A back yard in New Orleans has a fence with a hoop on the left."
    s = cizilir(_tur227(bas, "Ninety-eight. It rolls around the rim, makes up its mind, and goes the wrong way. He catches it out of the puddle and his shirt pays for it.", "Ninety-nine. He bounces it twice, closes one eye, and lets go. Nobody is watching but the porch light.",
                        "Key object: the ball, a worn orange basketball. The net says it before he does. Behind the screen door a plate is put down on a table."))
    assert "The ball rolls around the rim of the hoop and drops off the wrong side" in s and "muddy water splashes his shirt" in s and "He bounces the ball twice, closes one eye, and throws it." in s and "The ball drops through the net." in s
    assert "Ninety" not in s and "Nobody" not in s and "a plate of food is on a table" in s
    assert any(t == "kisi" for t, *_ in sahne_sorulari("A boy of eleven, dark skin, wearing a red vest.", "A plate of food stands on a table. He looks at the door. Medium close-up, the whole face in the frame.", "", "", "", ""))
    assert not any(t == "kisi" for t, *_ in sahne_sorulari("A boy of eleven, dark skin, wearing a red vest.", "He passes a row of fruit stands. Medium close-up, the whole face in the frame.", "", "", "", ""))
    s = cizilir(_tur227("A woman of eighty-one, tiny, white hair in a bun, wearing a dark indigo kimono. A tea room in Kyoto has a low hearth in the middle.", "Key object: the bowl, a black tea bowl with a gold crack. She turns it until the crack looks at her.",
                        "Green powder, hot water, and then the whisk, so quick that it seems to stand still.", "There is nobody on the other cushion. She pushes the bowl across to it all the same, bows, waits as long as a cup of tea takes, and then drinks it for him."))
    assert "faces her" in s and "She whisks green powder and hot water in the bowl." in s and "The other cushion is empty." in s and "across to it, bows, and then drinks it." in s
    s = cizilir(_tur227("A man of thirty-eight, stocky, light brown skin, a thick moustache, wearing a flour-white T-shirt and a green apron. A tiny pizza kitchen has a wood oven on the left.", "Key object: the dough, a round of pizza dough. It goes up round and comes down rounder.",
                        "This time it does not come down. He waits with both hands open.", "It hangs from the lamp like a tablecloth. He gets the broom, thinks better of it, and climbs on the counter. One finger is enough."))
    assert "He tosses the dough spinning into the air." in s and "This time" not in s and "The dough hangs from the lamp" in s and "He gets the broom and climbs on the counter" in s and "enough" not in s
    s = cizilir(_tur227("A woman of twenty-four, slim, olive skin, a long black ponytail, wearing a grey tracksuit. An empty gymnasium has wall bars on the left.", "The music is only in her head. She counts herself in, and the red begins to write.",
                        "A circle, a snake, a name she does not say. Key object: the ribbon, a long red ribbon on a stick. On the third turn the ribbon wraps itself around her ankle and that is the end of the sentence."))
    assert "music" not in s and "the ribbon begins to curl through the air" in s and "draws a big circle and a wavy line" in s and "snake" not in s and "around her ankle." in s


def test_ipin_ucundaki_can_ve_samur():
    """"what hangs on the end of it has been asleep for a hundred years", "She is allowed to be the first" (fiyort, 231. tur)."""
    bas = ("A man of sixty-six, broad, pale, a ginger beard gone white, wearing a patched blue sweater. The quay of a Norwegian fjord village has red boathouses on the left. Second character: the granddaughter, a girl of eight, "
           "wearing an orange life jacket. Third character: the otter, a wet brown otter.")
    s = cizilir(_tur227(bas, "The rope comes up and comes up, and what hangs on the end of it has been asleep for a hundred years. He gives it one knock with his knuckle. It answers with water.",
                        "The granddaughter scrubs until a name comes out from under the green. The otter has moved in on the other side.", "Key object: the bell, a green bronze ship's bell. He hangs it over the door. She is allowed to be the first."))
    assert "The rope comes up, and the bell hangs on the end of it." in s and "Water runs out of it." in s and "scrubs the bell until" in s and "The otter sits on the other side of the bell." in s and "pulls the rope of the bell" in s


def test_puskulu_sallanan_anahtar_ve_biletci():
    """"a blue tassel swings", "the tail hangs down" (Kapalıçarşı), "Tickets, says the hand under his nose", "something small and yellow" (tren, 232. tur)."""
    bas = ("A woman of thirty, short, tan skin, a black bob, wearing a mustard raincoat. A covered bazaar in Istanbul has hanging lamps on the left. Second character: the lamp seller, a round man of sixty, wearing a maroon vest. "
           "Third character: the cat, a fat orange cat.")
    s = cizilir(_tur227(bas, "Key object: the key, a big iron key with a blue tassel. Above them a blue tassel swings.", "On the highest lamp, between two chains, the tail hangs down like a bell rope. It holds her, it holds her, and then it is wet.",
                        "She comes up with the fountain in both shoes and the key between her teeth."))
    assert "the blue tassel of the key swings" in s and "the cat's tail hangs down" in s and "She slips." in s and "climbs out of the fountain soaking wet with the key" in s
    s = cizilir(_tur227(bas, "He takes out a fish and holds it by the tail.", "She laughs."))
    assert "by the tail" in s
    bas = ("A man of twenty-six, tall, black skin, short dreadlocks, wearing a white shirt. A steam train carriage crossing the savanna has an open window in the middle. Second character: the conductor, a strict woman of fifty, wearing a navy uniform. "
           "Third character: the giraffe, a young giraffe.")
    s = cizilir(_tur227(bas, "Tickets, says the hand under his nose. He has it in this pocket, or in that one, or it is the thing that is just now leaving through the window.",
                        "Outside a face with long eyelashes is chewing on something small and yellow.", "Key object: the ticket, a small yellow cardboard ticket. A tongue as blue as her uniform comes in and takes her cap."))
    assert "The conductor holds out a hand under his nose." in s and "He searches his pockets while the ticket flies out through the window." in s and "the giraffe is chewing on the yellow ticket" in s and "The giraffe's long blue tongue comes in" in s


def test_mektup_sufle_mat_ve_kavanoz():
    """"He folds it, and folds it again" (mektup), "Three steps from the oven to the marble" (sufle), "a piece of lawn" (yoga), "With a dish towel and her whole back she turns" (kavanoz, 232. tur)."""
    s = cizilir(_tur227("A man of fifty-nine, slender, grey hair, wearing round glasses and a cream cardigan. A letter-writing room has a desk with a green lamp on the left.", "He has written eleven letters today, and not one of them was his. The twelfth sheet is as white as it was an hour ago.",
                        "The nib touches down. One word. Outside, the rain is writing much faster.",
                        "Key object: the pen, a black fountain pen with a gold nib. He folds it, and folds it again, and there is no address on the envelope. He opens the last of the small drawers. It is full of them. He puts it on top."))
    assert "Eleven sealed letters lie on the desk." in s and "The sheet is still blank." in s and "The nib of the pen touches the paper." in s and "One word" not in s and "rain runs down the window" in s
    assert "folds the letter twice and slips it into a blank envelope" in s and "The drawer is full of blank envelopes." in s and "puts the envelope on top" in s
    s = cizilir(_tur227("A girl of fifteen, sturdy, freckled, red curls, wearing a white chef's jacket. A hotel kitchen has steel stoves on the left, a marble island in the middle.", "Through the oven glass it is getting taller than it was ever promised to be. She is holding her breath for both of them.",
                        "Three steps from the oven to the marble. She walks as if the floor were asleep.", "Key object: the souffle, a golden cheese souffle in a white dish. It is still standing. She breaks it, because that is what it is for."))
    assert "the souffle rises high above the rim of its dish" in s and "both of them" not in s and "She carries the souffle from the oven to the marble" in s and "on tiptoe" in s and "The souffle is still standing." in s and "what it is for" not in s
    s = cizilir(_tur227("A man of thirty, wiry, olive skin, a shaved head, wearing a grey tank top. A rooftop in Mumbai has water tanks on the left.", "The city is still turning over in its sleep. He unrolls a piece of lawn on the concrete, where there has never been any.",
                        "One leg goes up behind him until it has nothing more to do with the ground.", "Key object: the mat, a rolled green yoga mat. He lies flat on it, palms up, and he lets it."))
    assert "He unrolls the mat on the concrete." in s and "lawn" not in s and "He stands on one leg on the mat and lifts the other leg high behind him." in s and "still quiet" in s
    s = cizilir(_tur227("A woman of seventy, heavy, dark brown skin, white cornrows, wearing a purple house dress. A kitchen in Georgia has a blue stove on the left.", "Key object: the jar, a glass jar of peaches. Six jars stand on the cloth, and the seventh has made up its mind. She calls it a name. She taps the lid.",
                        "With a dish towel and her whole back she turns. Nothing moves except one eyebrow.", "She fishes out half a peach, and the summer runs down her wrist."))
    assert "made up its mind" not in s and "a name" not in s and "She twists the lid of the jar with a dish towel." in s and "Only one eyebrow moves." in s and "the sweet juice drips down her wrist" in s


def test_kral_tanimayan_esek_ve_radyonun_kulakligi():
    """"The donkey does not recognise kings. It has sat down" (Hattuşa), "Between the crackling there is a piano" (Varşova, 232. tur): bodruma piyano, eşeğe krallar çiziliyordu."""
    bas = ("A woman of forty, tall, bronze skin, black hair in a long plait, wearing a white wool tunic. The gate of Hattusa has two stone lions on the left. Second character: the scribe, a nervous young man with a shaved chin, wearing a brown cloak. "
           "Third character: the donkey, a grey donkey with two baskets.")
    s = cizilir(_tur227(bas, "The peace with Egypt is as big as a hand, and the scribe has dropped it once already. She breathes on the corner that is missing.",
                        "The donkey does not recognise kings. It has sat down between the lions, and the baskets have sat down with it.", "Key object: the tablet, a clay tablet covered with wedge marks. She holds the tablet up to the light."))
    assert "She holds the tablet in one hand." in s and "the broken corner of the tablet" in s and "kings" not in s and "The donkey has sat down between the lions." in s and "baskets have" not in s
    bas = ("A boy of nine, small, pale, dark hair, wearing a grey knitted sweater. A cellar in Warsaw has sacks of coal on the left. Second character: the watchmaker, an old man with a loupe, wearing a black waistcoat.")
    s = cizilir(_tur227(bas, "Boots go past the window, left, right, left, right, and take the light with them each time. The watchmaker holds a wire that is thinner than the silence.",
                        "The boy has one half of the earphone and the watchmaker has the other. Between the crackling there is a piano.", "Key object: the radio, a home-made radio in a cigar box. He closes the lid as one closes the eyes of a doll."))
    assert "Boots go past the window." in s and "a very thin wire" in s and "the earphone of the radio" in s and "piano" not in s and "doll" not in s


def test_magaradaki_yarasa_buzuldaki_fisek_ve_uzaktaki_helikopter():
    """"Something small has fallen asleep on his vest" belirsiz bir şey, "a dot grows blades" bıçak, "the sky, which owes him a helicopter" olmayan helikopter çizdiriyordu (Vietnam, İzlanda, 233. tur)."""
    bas = ("A man of forty-one, olive skin, a salt-and-pepper beard, wearing a khaki vest. A limestone cave has an underground river on the left. Second character: the guide, a slight woman of sixty, wearing a black raincoat. "
           "Third character: the bat, a small brown bat with big folded ears.")
    s = cizilir(_tur227(bas, "The guide looks at the bat on the root. The river has never read it.",
                        "The ceiling comes down to meet them. They lie on their backs on the raft and push the stone along with their hands. Something small has fallen asleep on his vest."))
    assert "The low ceiling hangs just above them." in s and "push against the low ceiling" in s and "The bat has fallen asleep on his vest." in s and "never read" not in s
    bas = ("A woman of twenty-seven, strong, pale, a buzz cut, wearing a red mountain jacket. A glacier has a blue crevasse on the left. Second character: the pilot, a man of forty-five, wearing an orange flight suit.")
    s = cizilir(_tur227(bas, "The ice talks in its sleep. The pilot looks at the sky, which owes him a helicopter.", "Halfway over, a piece of the bridge lets go and is not heard again. She waves to the pilot.",
                        "Key object: the flare, a red hand flare with a yellow cap. On the other side she pulls the cap. Everything turns red, the snow, the pilot's grin. Far away a dot grows blades."))
    assert "looks at the sky." in s and "sleep" not in s and "breaks off and drops into the depth" in s and "pulls the cap off the flare" in s and "Red light lies on the snow" in s and "a small helicopter comes closer in the sky" in s


def test_kuklanin_dizi_duvak_ve_sut_disi():
    """"He tries the left knee" adamın kendi dizi, "switches off the mannequins" kapanan manken, "his whole face is a gap" yüzsüz çocuk oluyordu (kuklacı, gelinlikçi, süt dişi, 233. tur)."""
    bas = "A man of sixty-eight, thin, light skin, a white ponytail, wearing a black turtleneck. A puppet theatre workshop has strings on the left."
    k = "Key object: the puppet, a wooden clown puppet with a round red nose. "
    s = cizilir(_tur227(bas, "Forty years they have bowed together, and only one of them has become old. He tries the left knee. It answers with a click.",
                        k + "Then he lifts the cross of wood. The clown sits up, looks around, and finds him. They both bow, and the old man's knee is the one that clicks."))
    assert "He tries the left knee of the puppet." in s and "Forty years" not in s and "click" not in s and "lifts the puppet by its wooden control bar" in s and "sits up and turns to him" in s and "They both bow." in s
    bas = "A woman of forty-six, curvy, brown skin, dark curls, wearing a teal blouse. A wedding dress shop has a tall mirror in the middle."
    k = "Key object: the veil, a long white lace veil. "
    s = cizilir(_tur227(bas, "The shop has been closed for an hour, and only the mannequins know. She takes the longest one off the rail, and it goes on coming, metre after metre.", k + "In front of the mirror she holds it to her hair.",
                        "She turns once, and the lace takes a second longer to turn. Then she laughs, hangs it back, and switches off the mannequins one by one."))
    assert "She takes the veil off the rail and pulls out its whole length." in s and "mannequins know" not in s and "she holds the veil to her hair" in s and "the lace veil swings after her" in s and "the lamps above the mannequins" in s
    assert s.count(k.strip()) == 3
    bas = "A boy of eight, slight, tan skin, thick black hair, wearing striped pyjamas. A bedroom at night has a wardrobe on the right."
    k = "Key object: the tooth, a tiny white milk tooth hanging by a thread. "
    s = cizilir(_tur227(bas, k + "It has held on since Monday by nothing but habit. He pushes it with his tongue. It waves.", "He ties one end to it and the other end to the handle of the wardrobe. The door looks at him.",
                        "Bang. In his palm lies something no bigger than a grain of rice, and his whole face is a gap."))
    assert "The tooth is loose and hangs by a thread." in s and "It wobbles." in s and "one end of a long thread to the tooth" in s and "looks at him" not in s and "In his palm lies the tooth, and he grins with a gap in his front teeth" in s


def test_atesten_cikan_nal_kitapliktaki_bosluk_ve_migferin_ibigi():
    """"comes out the colour of a tangerine", "Into the bucket", "one man stands", "over the king's wars" (demirci, Ninova, Roma kampı, 233. tur): meyve, savaş ve ikinci adam çizdiriyordu."""
    bas = "A woman of fifty-seven, sturdy, freckled, short copper hair, wearing a brown leather apron over a checked shirt. A forge has an anvil in the middle."
    k = "Key object: the horseshoe, a heavy iron horseshoe with seven nail holes. "
    s = cizilir(_tur227(bas, k + "It goes into the fire black and sullen and comes out the colour of a tangerine. She has three breaths before it changes its mind.",
                        "The hammer talks, the anvil answers, and the sparks listen for a moment and leave. Under each blow it gives in a little more.", "Into the bucket. The water screams and then it is quiet. She holds it up against the fire."))
    assert "comes out glowing orange" in s and "three breaths" not in s and "The hammer strikes the anvil, and sparks fly." in s and "the horseshoe bends a little more" in s and "She dips the glowing horseshoe into the bucket of water. The water boils up in a cloud of steam." in s
    bas = ("A girl of twelve, thin, brown skin, black hair, wearing a white cotton dress. The Library of Nineveh has shelves of clay tablets on the left. Second character: the librarian, a bald man of fifty, wearing a fringed robe. "
           "Third character: the lizard, a small green lizard with a blue tail.")
    k = "Key object: the tablet, a small grey clay tablet with a crack across one corner. "
    s = cizilir(_tur227(bas, "The librarian lays a finger on his lips, and then the finger on the gap. The girl has it behind her back.", "The lizard runs over the king's wars, over the king's gardens, and stops at the recipe for beer. The librarian follows it with the lamp.",
                        k + "He puts a second tablet into her hands."))
    assert "on his lips and then points at the gap" in s and "The girl hides the tablet behind her back." in s and "runs along the shelf over the clay tablets and stops." in s and "king" not in s
    bas = ("A man of thirty-two, athletic, dark brown skin, close-cropped hair, wearing a bronze breastplate. A Roman camp has a wooden gate on the left. Second character: the cook, a fat man of fifty, wearing a dirty tunic.")
    k = "Key object: the helmet, a bronze helmet with a red crest. "
    s = cizilir(_tur227(bas, k + "It has rained since Gaul. He takes off his helmet to scratch his head, and when he wants to put it on again, somebody has moved in.", "The cook has his own opinion about hedgehogs, and it involves onions. He holds the helmet.",
                        "At roll call one man stands without a helmet in the rain. In the tent, the crest goes up and down, slowly."))
    assert "It rains." in s and "moved in" not in s and "The cook frowns." in s and "hedgehog" not in s and "At roll call the man stands" in s and "the crest of the helmet goes up" in s


def test_venedikte_bavul_isfahanda_usturlap_ve_balkabagi():
    """"everything she owns under one arm", "The chain swings from her fist", "how to hold it to the sun" ana eşyayı karesiz bırakıyor, sonuncusu kediyi güneşe tutturuyordu (Venedik, İsfahan, bostan, 234. tur)."""
    bas = ("A woman of thirty-eight, tall, dark brown skin, short natural hair, wearing an olive shirt. A flooded street in Venice has a pink palace on the left. Second character: the gondolier, a heavy man of fifty, wearing a striped shirt. "
           "Third character: the pigeon, a grey pigeon with one white wing feather.")
    k = "Key object: the suitcase, a battered green suitcase with a rope around it. "
    s = cizilir(_tur227(bas, "The city has gone down to the knees to look for something. She stands on the last dry step with everything she owns under one arm. The gondolier shows her four fingers, then, after a look at her shoes, five.",
                        k + "In the middle of the canal the rope gives up. Shirts, letters, and a single red shoe set off on their own.", "The pigeon has saved one sock and will not discuss it. She sits on what is left, and laughs until the bridge laughs back."))
    assert "The city stands knee-deep in water." in s and "with the suitcase under one arm" in s and "The gondolier holds up four fingers." in s and "the rope of the suitcase snaps" in s and "float away on the water" in s
    assert "The pigeon holds one sock in its beak." in s and "She sits on the suitcase, and laughs." in s and s.count(k.strip()) == 3
    bas = ("A man of twenty-nine, lean, tan skin, a short black beard, wearing a white linen shirt. A bazaar roof in Isfahan has blue domes on the left. Second character: the thief, a girl of fourteen with a scar on her chin, wearing a yellow coat. "
           "Third character: the cat, a thin orange cat with half a tail.")
    k = "Key object: the astrolabe, a small brass astrolabe on a chain. "
    s = cizilir(_tur227(bas, "Two pairs of feet, one of them bare, are writing a quarrel across the roofs. He measures it, and his stomach measures it too.",
                        "Behind the third dome she has run out of roof. The chain swings from her fist. The cat, who has an opinion about heights, has already sat down between them.",
                        k + "He does not reach for it. He shows her how to hold it to the sun. When he looks up again, he is holding nothing, and she is holding his hand."))
    assert "They run across the roofs. He stops at the edge" in s and "she stands at the end of the roof" in s and "The astrolabe swings on its chain from her fist." in s and "The cat has already sat down" in s
    assert "how to hold the astrolabe to the sun" in s and "He looks up, and she is holding his hand." in s and "reach for it" not in s
    bas = "A woman of sixty-two, broad-shouldered, dark skin, short white curls, wearing a green raincoat. An allotment garden has rows of cabbages on the left."
    k = "Key object: the pumpkin, a huge orange pumpkin with a thick green stem. "
    s = cizilir(_tur227(bas, k + "All summer it has been eating the sun, and now it will not fit through the gate. She walks around it once.", "She gets both arms around it, and her cheek, and her whole opinion of herself. It does not even notice.",
                        "So she sits down on it. She looks at the gate."))
    assert "The pumpkin is wider than the gate." in s and "She wraps both arms around the pumpkin and presses her cheek against it." in s and "notice" not in s and "sits down on the pumpkin" in s and s.count(k.strip()) == 3


def test_tart_atki_ve_saatcinin_cimbizi():
    """"One of them has come out of the oven", "a mistake eleven rows back", "The wheel is no bigger than a fish scale" (Lizbon'da tartçı, atkı, saatçi, 234. tur): ana eşya bu sahnelerde yoktu."""
    bas = "A man of fifty-five, stocky, olive skin, thick grey eyebrows, wearing a white baker's jacket. A small bakery in Lisbon has a tiled oven in the middle."
    k = "Key object: the tart, a small golden custard tart. "
    s = cizilir(_tur227(bas, k + "One of them has come out of the oven with a burn on top. He turns it in the light. The other forty-seven look away.", "He breaks it in two, and the steam tells him everything he wants to know. The custard takes its time.",
                        "He puts one half on a saucer on the windowsill, where the second chair has been empty since the spring."))
    assert "The tart has come out of the oven" in s and "forty-seven" not in s and "He breaks the tart in two, and the steam rises into his face." in s and "one half of the tart on a saucer on the windowsill beside an empty chair" in s and s.count(k.strip()) == 3
    bas = "A woman of thirty-three, slim, fair skin, long red hair in a clip, wearing a grey sweater. An attic studio has a loom on the left."
    k = "Key object: the scarf, a long blue wool scarf with an unfinished end. "
    s = cizilir(_tur227(bas, k + "Row by row it has grown down to the floor, and now it is starting to look for the door.", "There is a mistake eleven rows back, the size of a lentil. She could leave it. Then she pulls.",
                        "The evening runs backwards through her fingers. When the blue heap is higher than the cup, she finds the lentil, puts it right, and begins again."))
    assert "lies in folds toward the door" in s and "There is one small wrong stitch in the scarf." in s and "could leave" not in s and "Then she pulls the loose thread." in s and "The scarf unravels row by row through her fingers." in s and "finds the wrong stitch" in s
    bas = "A man of seventy-four, thin, brown skin, bald, thick glasses, wearing a beige cardigan. A watch repair shop has clocks on the walls on the left."
    k = "Key object: the watch, a gold pocket watch with a cracked glass. "
    s = cizilir(_tur227(bas, k + "It stopped at ten past four on a day that somebody still remembers. He puts the glass to his eye and goes in.", "The wheel is no bigger than a fish scale, and his hands, which spill the tea every morning, do not spill this. He breathes out through his nose, away from it.",
                        k + "He winds it three times and waits. Then he takes off his glasses, because one does not need them for listening."))
    assert "stand still at ten past four." in s and "somebody" not in s and "He holds a tiny wheel of the watch in a pair of tweezers, and his hands are steady." in s and "He winds the watch three times" in s and "takes off his glasses and holds the watch to his ear" in s


def test_duvara_vuran_cekic_ve_kalafat_demiri():
    """"The first piece is no bigger than a biscuit. It jumps into the hat" (Berlin, 1989), "says the master, and puts his one eye to the gap" (Lizbon tersanesi, 234. tur): vurulan duvar ve kalafat demiri karede yoktu."""
    from otonom_kareler import benzetmesiz
    bas = ("A boy of ten, small, pale, blond hair, wearing a brown wool jacket. A street in Berlin has a graffiti-covered wall on the left. Second character: the grandmother, a small woman of seventy, wearing a fur hat. "
           "Third character: the border guard, a young man with a moustache, wearing a green uniform.")
    s = cizilir(_tur227(bas, "For twenty-eight years she has known the other side only by its smoke. The boy knocks on the wall with his knuckles, politely, as one knocks on a neighbour's door.",
                        "The first piece is no bigger than a biscuit. It jumps into the grandmother's fur hat. The guard looks at his boots, at the sky, and holds the lamp a little lower, where they need it.",
                        "Key object: the hammer, a small iron hammer. The grandmother knows the ring before she knows the hand. The guard turns around and is very busy with the tower."))
    assert "looks up at the wall" in s and "neighbour" not in s and "hits the wall with the hammer, and a small piece breaks off. The piece lands in the grandmother's fur hat." in s and "lowers the lamp a little" in s and "stares at the ring" in s and "looks up at the tower" in s
    bas = ("A woman of twenty-four, strong, tan skin, dark hair in a headscarf, wearing a blue linen dress. A shipyard in Lisbon has the ribs of a wooden ship on the left. Second character: the master, a broad man of sixty with one eye, wearing a salt-stained tunic.")
    s = cizilir(_tur227(bas, "A ship is a great many holes that have agreed to keep quiet, says the master, and puts his one eye to the gap.", "She drives the rope into the seam, stroke after stroke. Her hair smells of it, and so will her wedding.",
                        "Key object: the caulking iron, a short iron chisel with a flat end. At noon they let the river in on trial. One drop has found a way, and the master puts his finger on it."))
    assert "The master puts his one eye to the gap." in s and "into the seam with the caulking iron" in s and "wedding" not in s and "At noon the ship stands in the water." in s and "One drop of water comes through the planks" in s
    assert benzetmesiz("She walks around it once, like a buyer of horses.") == "She walks around it once." and "statue of a king" in benzetmesiz("It looks like a statue of a king.")


def test_basamaga_itilen_sandik_muzik_kutusu_ve_hamur():
    """"The diver pushes it up onto the last step" sandıksız, "to somebody who is not there" hayalet, "into the middle of the conversation" hamursuz çiziliyordu (Umman, Gent, Girit, 235. tur)."""
    bas = ("A man of thirty-six, broad, brown skin, long black hair, wearing a grey linen shirt. An old harbour town in Oman has white houses on the left. Second character: the diver, a thin woman of forty, wearing a black cotton swimsuit. "
           "Third character: the goat, a small white goat with one black ear.")
    k = "Key object: the chest, a small iron-bound wooden chest covered with barnacles. "
    s = cizilir(_tur227(bas, "The sea has kept it for a hundred years and gives it back with interest. The diver pushes it up onto the last step, and the water runs out of every crack.",
                        k + "He tries the lid, and the goat tries the rope. The lock has rusted into a single opinion.", k + "One kick from the goat, and the matter is settled. Inside there is nothing but sand."))
    assert "The diver pushes the chest up onto the last step" in s and "interest" not in s and "The lock is rusted shut." in s and "The goat kicks the chest, and the lid flies open." in s and s.count(k.strip()) == 3
    bas = ("A girl of sixteen, thin, freckled, short brown hair, wearing a yellow rain jacket. A cobbled square in Ghent has a carousel under a canvas cover in the middle. Second character: the night watchman, a tall old man with a white moustache, "
           "wearing a dark blue uniform coat. Third character: the fox, a red fox with a torn ear.")
    k = "Key object: the music box, a small silver music box with a little crank. "
    s = cizilir(_tur227(bas, "Three turns of the key, and the square holds its breath. The fox, who came for the bins, sits down instead.",
                        "The watchman has his whistle already between his lips, but it has forgotten what it is for. Under the cover something wooden begins to turn.",
                        k + "The horses go round, one, two, a white one, and the fox goes round with them. The watchman takes off his cap to somebody who is not there."))
    assert "She turns the small key of the music box." in s and "The fox sits down." in s and "forgotten" not in s and "Under the cover the carousel begins to turn." in s and "The wooden horses of the carousel go round, and the fox" in s and "takes off his cap." in s
    bas = "A woman of fifty-one, plump, olive skin, black hair in a low bun, wearing a dark green dress. A kitchen in Crete has a wooden table with flour in the middle."
    k = "Key object: the dough, a large ball of soft white dough. "
    s = cizilir(_tur227(bas, k + "It has doubled its opinion of itself under the cloth. She lets it talk for a moment, then puts her fist into the middle of the conversation.", k + "It sighs. She folds it over, turns it, and with every turn it forgives her a little.",
                        "The thinnest place lets the fig tree through. She holds it up on the backs of her hands, and the whole yard is in it, green and trembling."))
    assert "has doubled in size" in s and "She pushes one fist into the middle of the dough." in s and "sighs" not in s and "forgives" not in s and "The dough is stretched so thin that light shines through it." in s and "yard" not in s and s.count(k.strip()) == 3


def test_kesilen_orgu_peynir_ve_tabelacinin_harfi():
    """"One sound ... and her head is suddenly lighter" kesilen örgüsüz, "He knocks, and waits, as one waits at the door of an aunt" kapı ve teyzeyle çiziliyordu (berber, peynir mahzeni, tabelacı, 235. tur)."""
    bas = "A girl of seven, small, dark skin, two puffs of black hair, wearing a purple T-shirt. A barber shop has red leather chairs on the left."
    k = "Key object: the braid, a long black braid tied with a white ribbon. "
    s = cizilir(_tur227(bas, k + "It has come with her to every birthday she can remember. She holds the end of it and looks at the scissors, and the scissors look at nobody.", "One sound, like a step on dry snow, and her head is suddenly lighter than her thoughts.",
                        "She lays it in the envelope herself, and makes a face. On the front she has written, in capitals, FOR SOMEBODY WHO NEEDS IT."))
    assert "birthday" not in s and "She holds the end of the braid and looks at the scissors." in s and "The scissors cut through the braid close to her neck." in s and "She lays the braid in the envelope" in s and "She has written a few words on the front." in s and s.count(k.strip()) == 3
    bas = "A man of sixty, heavy, ruddy skin, a thick brown beard, wearing a blue smock. A cheese cellar has a stone arch in the middle."
    k = "Key object: the cheese, a big round yellow cheese with a dark rind. "
    s = cizilir(_tur227(bas, "He knocks, and waits, as one waits at the door of an aunt. It answers from deep inside.", k + "He turns it over, as he has done every third day since the snow, and wipes the face it does not show to visitors.",
                        "The little drill goes in and comes out with a secret the length of a finger. He breaks off the tip, and puts the rest back, so that nobody will ever know he was there."))
    assert "He knocks on the cheese and listens." in s and "aunt" not in s and "answers" not in s and "He turns the cheese over, and wipes its lower side." in s and "He pushes a thin drill into the cheese and pulls out a thin piece." in s and "nobody" not in s and s.count(k.strip()) == 3
    bas = "A man of twenty-six, lanky, pale, curly blond hair, wearing a navy overall. A sign painter's studio has glass panes on the left."
    k = "Key object: the brush, a long thin brush with a wooden handle. "
    s = cizilir(_tur227(bas, k + "The letter S has had three people crying this year, and it is only March. He loads the brush.", "Down, round, and back into itself, without once asking the way. The little finger of his other hand does the steering on the glass.",
                        "He steps back. The gold is still wet and has the window in it. Then he sees the fly."))
    assert "crying" not in s and "He paints a curved gold letter on the glass with the brush." in s and "rests on the glass" in s and "shines in the light of the window" in s and "a fly on the wet paint" in s


def test_cevirmenlerin_sifiri_ve_kipunun_dugumu():
    """"Three languages sit at this table", "his knees hold a meeting", "The llama reads" (Toledo 1160, And Dağları 1450, 235. tur): masaya insanlar, okuyan lama çizdiriyordu."""
    from otonom_kareler import benzetmesiz
    bas = ("A man of forty-seven, wiry, olive skin, a clipped grey beard, wearing a brown wool robe. A workshop in Toledo has shelves of scrolls on the left. Second character: the translator, a young woman in a white veil, wearing a blue tunic. "
           "Third character: the boy, an errand boy of nine, wearing a sack shirt.")
    k = "Key object: the book, a thick book with a red leather cover. "
    s = cizilir(_tur227(bas, "Three languages sit at this table, and only one of them has eaten. She reads the Arabic aloud, he catches it in Latin, and the boy catches the crumbs.",
                        "At the word for zero they stop. She draws it in the flour of the bread, a little ring, and he looks into it as if into a well.", k + "The boy puts his finger in the middle of the nothing and laughs. He writes it down, just as it is, with the hole."))
    assert "languages" not in s and "She reads aloud from the book, he writes it down" in s and "They stop reading. She draws a little ring in the flour of the bread, and he looks into it" in s and "in the middle of the ring" in s and "The man writes in the book." in s
    assert benzetmesiz("He looks into it as if into a well.") == "He looks into it."
    bas = ("A woman of sixty-six, tiny, wrinkled brown skin, white hair, wearing a red woven skirt. A terrace in the Andes has stone walls on the left. Second character: the runner, a young man with strong legs, wearing a short cream tunic. "
           "Third character: the llama, a brown llama with red tassels in its ears.")
    k = "Key object: the quipu, a bundle of knotted coloured cords. "
    s = cizilir(_tur227(bas, k + "He has run since the moon was on the other side, and the message weighs nothing at all. He holds it out with both hands and then his knees hold a meeting of their own.", "Her fingers go down the red cord. The llama reads over her shoulder. The mountains wait.",
                        "She unties one. Somewhere below, without knowing it, a whole valley has just been forgiven its maize. The runner sleeps sitting up."))
    assert "the moon" not in s and "holds the quipu out with both hands and his knees shake" in s and "The llama looks over her shoulder." in s and "mountains wait" not in s and "She unties one knot of the quipu." in s and "valley" not in s


def test_doseme_altinda_saklanan_karede_gorunmez():
    """"Under the floor somebody is trying very hard not to cough" (1944'te fener, 236. tur): saklanan havacı subayın yanında ayakta çiziliyordu."""
    bas = ("A woman of fifty-nine, tall, fair skin, grey hair in a crown braid, wearing a dark blue wool dress. A lighthouse kitchen has a black stove on the left. ")
    hava, subay = "the airman, a young man with a bandaged head, wearing a torn flight jacket.", "the officer, a thin man with a grey moustache, wearing a field-grey uniform."
    son = "Medium wide shot, {}, all three of them whole in the frame."
    s = cizilir(" ||| ".join((
        f"{bas}There are two plates on the table and there should be one. She has the second in her apron before the boots reach the third step. Medium wide shot, eye-level, the whole woman in the frame.",
        f"{bas}Second character: {subay} Third character: {hava} The officer warms his hands over her soup and counts the chairs. Under the floor somebody is trying very hard not to cough. She drops the lid of the pot, and then, for good measure, she drops it again. {son.format('side view')}",
        f"{bas}Second character: {hava} Third character: {subay} Key object: the loaf, a round loaf of dark bread. When the boots have gone down all hundred and ten steps, she cuts the loaf, not in slices, in halves. {son.format('low angle')}"))).split(" ||| ")
    assert "She hides one plate in her apron." in s[0] and "should be one" not in s[0]
    assert "airman" not in s[1] and "Second character: the officer" in s[1] and "both of them whole in the frame" in s[1] and "She drops the lid of the pot." in s[1]
    assert "She cuts the loaf into two halves." in s[2]


def test_camurdan_cikan_can_basi_olmayan_kugu_ve_terazi():
    """"out of the mud comes a mouth, and inside the mouth a tongue", "The swan has had no head since Tuesday", "on the other side lies the merchant's thumb" (236. tur): ağız, başsız kuğu ve kopuk parmak çizdiriyordu."""
    from otonom_kareler import benzetmesiz
    bas = ("A man of thirty-three, tall, pale, red beard, wearing a green wax jacket. A ruined abbey in Ireland has an arch without a roof on the left. Second character: the girl, a girl of nine, wearing a pink raincoat. "
           "Third character: the crow, a black crow with a silver ring on one leg.")
    k = "Key object: the bell, a small bronze hand bell green with age. "
    s = cizilir(_tur227(bas, "According to the girl it is a dragon's tooth, and according to him it is twelfth century. The crow, from the top of the arch, is of a third opinion.",
                        "He scrapes, she blows, and out of the mud comes a mouth, and inside the mouth a tongue. Neither of them dares to be the one.", k + "In the end the crow does it, with its beak, once. The sound goes out over the wet stones and comes back older."))
    assert "The girl points at the bell." in s and "dragon" not in s and "looks down." in s and "out of the mud comes the bell." in s and "tongue" not in s and "Neither" not in s and "The crow taps the bell with its beak." in s and "older" not in s and s.count(k.strip()) == 3
    bas = "A woman of seventy-one, small, pale skin, white hair in a bun, wearing a black lace blouse. A room in Bruges has a pillow on a stand in the middle."
    k = "Key object: the lace, a strip of white bobbin lace with a swan pattern. "
    s = cizilir(_tur227(bas, "Sixty wooden bobbins lie on the pillow, and she knows each one by its click. Over, under, pin.", k + "The swan has had no head since Tuesday. Her fingers go so fast now that only the threads can follow them.",
                        k + "She lets the last pair hang. What stays is mostly air, and the swan lifts its neck out of it."))
    assert "Her fingers cross the threads of the lace." in s and "The swan in the lace is only half finished." in s and "no head" not in s and "very fast" in s and "The finished lace lies on the pillow." in s
    assert benzetmesiz("The bobbins lie on the pillow like a small quiet orchestra.") == "The bobbins lie on the pillow."
    bas = ("A boy of thirteen, thin, dark brown skin, short curly hair, wearing a white cotton wrap. The harbour of Kilwa has a coral stone palace on the left. Second character: the merchant, a stout man of fifty, wearing a long white robe. "
           "Third character: the monkey, a small grey monkey with a collar.")
    k = "Key object: the scale, a small brass scale with two pans. "
    s = cizilir(_tur227(bas, "On one side lies the gold dust, on the other side lies the merchant's thumb. The boy looks at the thumb until it goes away.", k + "The monkey has understood the principle and sits down in the empty pan. The gold goes up, the merchant's eyebrows go up with it.",
                        "A gust off the sea settles the account: for a moment all three of them stand in a golden cloud. The boy sneezes, and is, for as long as it lasts, the richest man in Kilwa."))
    assert "The gold dust lies in one pan of the scale, and the merchant presses one thumb on the other pan. The boy looks at the thumb." in s and "sits down in the empty pan" in s and "principle" not in s and "the merchant raises both eyebrows" in s
    assert "A gust of wind blows the dust up, and all three of them stand in a golden cloud. The boy sneezes." in s


def test_kirik_kase_sorf_tahtasi_ve_tuzcu():
    """"Eleven years she has carried a shard ... the rest of it is sitting in a shop window", "White snow comes off it", "He signs his name on the water" (Hive, sörf atölyesi, tuzla, 236. tur): kâse, tahta ve tırmık karede yoktu."""
    bas = ("A woman of forty-four, lean, light brown skin, black hair in a thick braid, wearing a sand-coloured shirt. The old walls of Khiva have a turquoise minaret on the left. Second character: the potter, a round man of fifty-five, wearing a blue quilted coat.")
    k = "Key object: the bowl, a turquoise glazed bowl with a fish painted inside. "
    s = cizilir(_tur227(bas, "Eleven years she has carried a shard in her pocket, and today the rest of it is sitting in a shop window. The potter names a price. She puts the shard on the counter, and the price leaves the room.",
                        k + "He tries it against the rim, turns it, tries again, and something in the clay says yes. The potter looks up to see who is crying.", "They eat apricots out of it on the step."))
    assert "She takes a shard out of her pocket, and the bowl with a piece missing from its rim stands in a shop window." in s and "leaves the room" not in s and "He holds the shard against the broken rim of the bowl, and it fits." in s and "crying" not in s and "apricots out of the bowl" in s and s.count(k.strip()) == 3
    bas = "A man of thirty-nine, muscular, tan skin, shaved head, wearing a white sleeveless shirt. A surfboard workshop has an open garage door to the sea on the right."
    k = "Key object: the surfboard, a long white surfboard with one blue stripe. "
    s = cizilir(_tur227(bas, k + "It is still a door, a very light door, and the wave it wants to be is somewhere off the coast. He closes his eyes and lets his palms do the looking.", "White snow comes off it in long curls and settles on his shoulders.", "He carries it out under one arm. It stands still for a second, and then it goes."))
    assert "a very light door" not in s and "runs his palms over it" in s and "White foam dust comes off the surfboard" in s and "floats still for a second and then glides away" in s
    bas = "A man of eighty, bent, brown skin, white stubble, wearing a straw hat. A salt flat at dawn has a row of white salt heaps on the left."
    k = "Key object: the rake, a long wooden rake with worn teeth. "
    s = cizilir(_tur227(bas, "He signs his name on the water every morning, and every morning the water forgets it. The rake goes out, lies down, comes back with a white edge.", "He is not in a hurry. The sun has been late before. Grain by grain the edge becomes a line, the line a ridge.",
                        k + "He takes a pinch and puts it on his tongue, and nods, as he nodded at his father."))
    assert "He draws the rake through the shallow water. He pulls the rake back with a white edge." in s and "hurry" not in s and "been late" not in s and "He pulls the wet salt into a long white ridge with the rake." in s and "a pinch of salt and puts it" in s and "father" not in s


def test_napolide_dislinin_marti_hirsizi_masalci_ve_yayci():
    """"The seagull walks off with Giovanni", "The little wheels go round", "the string climbs up to its place" (Napoli'de dönme dolap, Senegal'de masalcı, yaycı, 237. tur): dişli, teyp ve yay karede yoktu."""
    bas = ("A man of fifty-two, stocky, olive skin, grey curls, wearing a blue boiler suit and brown work boots. A fairground at the edge of Naples has a stopped Ferris wheel on the left. Second character: the girl, a girl of six with a plaster on her knee, wearing a striped bathing suit. "
           "Third character: the seagull, a large seagull with a limp.")
    k = "Key object: the gear, a greasy iron gear wheel with one broken tooth. "
    s = cizilir(_tur227(bas, "The wheel has stood still since somebody's wedding. He has the inside of it spread out on a bedsheet, and the girl has given every piece a name.",
                        "The seagull walks off with Giovanni. Giovanni is the one that matters. All three of them cross the whole fairground at three different speeds.",
                        k + "With the piece back in its place the wheel groans, thinks about it, and goes."))
    assert "The wheel has stood still. He kneels beside the gear and other iron parts on a bedsheet, and the girl points at the pieces one by one." in s and "The seagull walks off with the gear in its beak. All three of them cross the whole fairground." in s
    assert "Giovanni" not in s and "With the gear back in its place the wheel begins to turn." in s
    bas = ("A woman of thirty-one, slim, dark skin, long braids, wearing a white blouse and a red skirt. A baobab grove in Senegal has an enormous hollow trunk on the left. Second character: the storyteller, a very old man with one white eye, wearing an indigo robe. "
           "Third character: the monkey, a small green monkey with a pale face.")
    k = "Key object: the recorder, a small black tape recorder. "
    s = cizilir(_tur227(bas, "She has come for the last story, and he has come for the company, and it will take them the whole evening to find that out. The little wheels go round. He talks about the weather.",
                        "At the word lion the monkey has stopped chewing. The storyteller makes the lion with two hands and a shoulder, and the shadow of it is bigger than the tree.",
                        k + "When the tape runs out he is only at the beginning. She puts the machine into her bag and both elbows on her knees."))
    assert "They sit facing each other. The small reels of the recorder turn. He talks." in s and "The monkey has stopped chewing. The storyteller raises both hands, and a huge shadow of a lion falls on the tree." in s and "She puts the recorder into her bag" in s
    bas = "A woman of twenty-nine, tall, olive skin, black hair in a ponytail, wearing a grey work shirt. An archery workshop has staves of wood on the left."
    k = "Key object: the bow, a long yew bow with a leather grip. "
    s = cizilir(_tur227(bas, "The wood wants to stay a tree. She has talked it out of that since October, shaving by shaving, and today it must decide.", "She steps through, leans, and the string climbs up to its place like someone taking a seat in the dark. Nothing cracks. She hears herself breathe in.",
                        k + "No arrow yet. She draws it to the corner of her mouth, and for a second the whole workshop leans with her."))
    assert "She shaves thin curls of wood off the bow." in s and "She bends the bow against her leg and slips the string into its notch." in s and "She holds the bow up and draws its string back to her cheek." in s and "Nothing cracks" not in s and "leans with her" not in s


def test_eristeci_gazete_ucurtma_ve_piyano_akortcusu():
    """"One becomes two, two become four", "the news runs behind her", "The lie is very small. It beats like a moth" (erişteci, gazeteden uçurtma, piyano akortçusu, 237. tur): karede görünmeyen söz çizilmez, eşya adıyla gelir."""
    from otonom_kareler import benzetmesiz
    bas = "A man of thirty-five, stocky, light brown skin, a black moustache, wearing a white chef's jacket. A noodle kitchen has a steel counter with flour on the left."
    k = "Key object: the noodles, a long skein of fresh white noodles. "
    s = cizilir(_tur227(bas, "One becomes two, two become four. He throws his arms apart as if he were measuring a fish nobody will believe in.", "At five hundred and twelve they are as thin as handwriting. Flour hangs in the light and takes its time coming down.",
                        k + "Into the pot, out of the pot, a minute in between. He lifts them high above the bowl, and they go on arriving."))
    assert "He stretches the noodles between both hands." in s and "The noodles hang in hair-thin strands between his hands. Flour hangs in the light." in s and "He lifts the noodles high above the bowl." in s and "Into the pot" not in s
    assert "He throws his arms apart." in benzetmesiz(s)
    bas = "A girl of nine, chubby, pale, blond braids, wearing a red jumper. A garden in autumn has a bare apple tree on the left."
    k = "Key object: the kite, a homemade paper kite with a tail of ribbons. "
    s = cizilir(_tur227(bas, k + "It is made of last year's newspapers, and the wind would like to read it. She runs, and the news runs behind her, face down in the grass.", "Third try. The string goes tight, and somebody very strong seems to have taken the other end.",
                        "High up there it is no bigger than a stamp. She looks at the knot on her finger, and looks up again."))
    assert "the kite drags behind her through the grass" in s and "would like to read" not in s and "goes tight and pulls upward" in s and "somebody" not in s and "The kite flies high up in the sky, tiny." in s
    bas = "A man of sixty-three, gaunt, dark brown skin, a grey goatee, wearing a black waistcoat over a white shirt. A piano workshop has an open grand piano on the left."
    k = "Key object: the tuning fork, a steel tuning fork. "
    s = cizilir(_tur227(bas, k + "Eighty-seven of them agree, and one is telling a lie. He hits the fork on his knee and puts its foot against the wood.", "The lie is very small. It beats like a moth between two notes, slower, slower, and his wrist moves by less than the width of a thought.",
                        "Gone. He plays the chord that he has played at the end of every working day since he was nineteen, closes the lid, and bows to the chair."))
    assert "agree" not in s and "lie" not in s and "His hand turns a tuning pin of the piano very slightly." in s and "Gone" not in s and "since he was nineteen" not in s and "closes the lid" in s


def test_bruggede_rahip_ve_pekinde_takvim():
    """"brought his own cup to be sure", "the sermon gets shorter", "as it was before there were emperors" (Brugge 1433, Pekin 1279, 237. tur): vaaz ve düşünce çizilmez, içen rahiptir."""
    bas = ("A woman of thirty-seven, sturdy, freckled, red hair under a linen cap, wearing a green wool gown. A brewhouse in Bruges has copper kettles on the left. Second character: the monk, a thin man of fifty with a shaved crown, wearing a black habit. "
           "Third character: the apprentice, a boy of twelve with a burned thumb, wearing a leather jerkin.")
    k = "Key object: the jug, a grey stoneware jug with a lion's face. "
    s = cizilir(_tur227(bas, "The monk has come to tell her that it is a sin, and has brought his own cup to be sure. Behind his back the apprentice holds up three fingers, for the third time this week.", k + "She pours from high up, so that it has time to think about its foam. The lion on the jug looks straight at the holy man.",
                        "He drinks, and the sermon gets shorter. When he leaves by the canal door, the jug is a little lighter and heaven a little nearer, and the apprentice marks a fourth line on the wall."))
    assert "The monk stands in front of her with his own cup in one hand. Behind his back the apprentice holds up three fingers." in s and "She pours from the jug held high. The lion on the jug looks straight at the monk." in s
    assert "The monk drinks. When he leaves by the canal door, the apprentice marks a fourth line on the wall." in s and "sermon" not in s and "heaven" not in s and cizilir(s) == s
    bas = ("A man of seventy, small, yellowish skin, a thin white beard, wearing a grey silk robe. An observatory in Beijing has a bronze ring as tall as a house on the left. Second character: the daughter, a woman of thirty with ink on her fingers, wearing a plum-coloured robe. "
           "Third character: the envoy, a tall rider with a fur hat, wearing a leather coat.")
    k = "Key object: the calendar, a folded paper calendar with red seals. "
    s = cizilir(_tur227(bas, "The emperor would like the year to begin on his birthday. The envoy says it politely. The old man looks up, as one looks at a clock.", "The daughter calls out the number, he moves the ring by the breadth of a hair, and the star steps into the slit, on time, as it was before there were emperors.",
                        k + "He puts the last seal under it. Three hundred and sixty-five days and a quarter, it says, and the envoy, who cannot read, can see from the old man's back that there is nothing to be done."))
    assert "birthday" not in s and "The envoy bows and speaks. The old man looks up." in s and "emperors" not in s and "He presses the red seal onto the calendar. The envoy looks at it." in s


def test_valparaisoda_pasta_ve_faroede_doksanlik_nine():
    """"admires what she is carrying", "nobody in there has an appetite for the view", "ninety years dig in their heels" (füniküler, Faroe'de koç, 238. tur): pasta ve nine adıyla gelir, düşünce çizilmez."""
    bas = ("A woman of sixty-six, small, brown skin, silver hair in a knot, wearing a yellow cardigan. A funicular station in Valparaiso has a wooden cabin on rails on the left. Second character: the operator, a stout man of fifty-five with a toothpick, wearing a brown uniform jacket. "
           "Third character: the dog, a shaggy white street dog with one black ear.")
    k = "Key object: the cake, a tall pink cake under a glass dome. "
    s = cizilir(_tur227(bas, k + "Seventy-two steps or four hundred pesos: her knees have already voted. The operator holds the door with a hip and admires what she is carrying.",
                        "Between two stations there is nothing to do but to be polite, and the dog, who has not been invited, looks at the dome and then at her, and then at the dome.",
                        "When the cabin jerks into motion again there are three slices missing, and nobody in there has an appetite for the view. The operator wipes his moustache with the schedule."))
    assert "pesos" not in s and "The operator holds the door with a hip and admires the cake in her hands." in s and "looks up at the cake under its glass dome" in s and "invited" not in s and "three slices of the cake are missing" in s and "appetite" not in s
    bas = ("A man of twenty-seven, tall, pale, freckled, short ginger beard, wearing a green fleece jacket. A sheep farm on the Faroe Islands has a house with a grass roof on the left. Second character: the grandmother, a tiny woman of ninety with white hair, wearing a knitted shawl. "
           "Third character: the ram, a big black ram with curled horns.")
    k = "Key object: the bell, a small tin bell on a red strap. "
    s = cizilir(_tur227(bas, "From the kitchen window she runs the whole mountain with one finger. He goes where it points, and the fog goes there too.", k + "Something rings, left, no, below. The ram has found the only ledge on the island with a view and no exit, and is thinking of staying.",
                        "He ties the rope around his own middle, for lack of a better idea. Up at the top of the cliff, ninety years dig in their heels and do not give an inch."))
    assert "From the kitchen window the grandmother points at the mountain with one finger. He walks up the path into the fog." in s and "The ram stands on a narrow rock ledge of the cliff with the bell around its neck." in s and "Something rings" not in s
    assert "He ties the rope around his own waist." in s and "the grandmother digs in her heels and holds the rope tight" in s and cizilir(s) == s


def test_kureci_tohum_berber_ve_akordeon():
    """"The Pacific is still wet", "weighs less than a word", "it says its name on the leather", "so does the thing inside" (238. tur): küre, tohum, ustura ve akordeon adıyla gelir."""
    bas = "A man of fifty-nine, thin, dark skin, grey temples, wearing a blue work coat. A globe maker's workshop has strips of printed paper on the left."
    k = "Key object: the globe, a half-covered globe with a brass ring. "
    s = cizilir(_tur227(bas, k + "The Pacific is still wet. He has been smoothing it since breakfast with the ball of his thumb, and there is not a wrinkle left between Peru and Japan.", "Africa goes on in two halves. He holds his breath over the seam, and the rivers find each other.",
                        "He gives it a push. Winter, summer, winter, summer, and for a while he simply lets the years go by."))
    assert "The paper on the globe is still wet. He smooths the wet paper on the globe with his thumb." in s and "the map of Africa on the globe. He bends close over the seam." in s and "He gives the globe a push. He watches it turn." in s and "ummer" not in s
    bas = "A woman of forty-three, curvy, light skin, dark bob, wearing a white lab coat. A seed bank in the cold has steel shelves with boxes on the left."
    k = "Key object: the seed, a wrinkled brown seed the size of a fingernail. "
    s = cizilir(_tur227(bas, k + "It is older than the alphabet and weighs less than a word. She lays it on wet paper, and then there is only waiting, which she is good at.", "On the ninth day there is a crack. She calls nobody. She takes off her glasses, cleans them, and puts them on again, and it is still there.",
                        "White, thin, a little indignant, it lifts its head out of two thousand years. She turns the lamp so that it has somewhere to go."))
    assert "alphabet" not in s and "She lays the seed on wet paper. " in s and "The seed has a fine crack in it. She takes off her glasses" in s and "nobody" not in s and "A thin white sprout rises out of the seed. She turns the lamp." in s
    bas = "A man of thirty-eight, athletic, brown skin, shaved head, wearing a red apron. A barbershop early in the morning has a row of mirrors on the left."
    k = "Key object: the razor, a folding razor with a bone handle. "
    s = cizilir(_tur227(bas, k + "It was his father's, and it has never once been in a hurry. He opens it, and it says its name on the leather, forward, back, forward.", "Foam, then silence. Along the cheek it draws a clean road through the snow.",
                        "He folds the blade into its handle as one puts a child to bed. In the empty chair the warm towel is still breathing."))
    assert "father" not in s and "He opens the razor and strokes it along a leather strap." in s and "silence" not in s and "He shaves his own cheek with the razor, white foam on his face." in s and "child" not in s and "The warm towel still steams in the empty chair." in s
    bas = "A girl of eleven, lanky, dark brown skin, two puffs of curly hair, wearing a mustard sweater. An attic has a round window on the left."
    k = "Key object: the accordion, a red accordion with pearl buttons. "
    s = cizilir(_tur227(bas, k + "The biggest trunk has been holding its breath for thirty years. When she lifts the lid it lets it out, and so does the thing inside.", "It is heavier than it looks and it bites. She sucks on her finger and tries again, more politely.",
                        "The third note is the right one. Downstairs a chair scrapes, and someone who never climbs stairs is climbing stairs."))
    assert "She lifts the lid of the biggest trunk, and the accordion lies inside." in s and "The accordion lies heavy on her knees. She sucks on her finger and tries again." in s and "She plays the accordion." in s and "someone" not in s


def test_palosta_somun_ve_tebde_kralice_bustu():
    """"The loaf changes hands three times", "the sails are three crumbs", "sitting opposite herself" (Palos 1492, Teb, 238. tur): somun adıyla gelir, kraliçenin karşısındaki büsttür."""
    bas = ("A young man of twenty, wiry, sunburned, cropped brown hair, wearing a patched linen shirt. The harbour of Palos has three wooden ships on the left. Second character: the mother, a broad woman of forty-five with a black headscarf, wearing a brown wool dress. "
           "Third character: the pilot, a lean man of sixty with a scarred cheek, wearing a dark blue cloak.")
    k = "Key object: the loaf, a round dark loaf with a cross cut in the crust. "
    s = cizilir(_tur227(bas, "She does not ask where, because nobody can tell her. She asks for how long, and the pilot studies his fingernails.", k + "The loaf changes hands three times before it is clear who is giving it to whom. In the end he has it under his arm, and she has his cap.",
                        "The ropes fall into the water. She stays until the sails are three crumbs, and then she stays a little longer, with the cap on her own head."))
    assert "does not ask" not in s and "and the pilot looks down at his fingernails" in s and "He has the loaf under his arm, and she has his cap" in s and "changes hands" not in s and "She stands on the quay and looks at three small sails far out at sea, with the cap on her own head." in s
    bas = ("A woman of forty-eight, regal, dark brown skin, short curls under a gold headband, wearing a white pleated dress. A workshop in Thebes has unfinished statues on the left. Second character: the sculptor, a stocky man of fifty with plaster on his arms, wearing a short linen kilt. "
           "Third character: the cat, a slim spotted cat with a gold earring.")
    k = "Key object: the bust, a painted limestone bust of the queen with one blank eye. "
    s = cizilir(_tur227(bas, "For an hour she has been sitting opposite herself, and neither of them has blinked. The sculptor walks back and forth between the two and apologizes to both.", "One eye is missing. He says the stone is not ready. The cat, who knows more about eyes than he does, lies down between the pigments and looks away.",
                        k + "She touches the cheek that will not get older. Then she gets up, and it is the one with the crown that stays."))
    assert "She sits facing the bust. The sculptor walks back and forth between her and the bust." in s and "One eye of the bust is still unpainted. The cat lies down between the pigments and looks away." in s and "ready" not in s and "She touches the cheek of the bust. Then she gets up." in s


def test_palermoda_ahtapot_ve_karsta_tilki():
    """"only one customer has come, with a camera", "One arm, two arms, and the rim is behind it", "somebody red is seeing her off" (Palermo, Kars, 239. tur): adı geçmeyen turist, ahtapot ve tilkidir."""
    bas = ("A man of sixty-eight, bald, olive skin, big white eyebrows, wearing a striped apron over a blue shirt. A fish market in Palermo has crates of ice on the left. Second character: the tourist, a pale young woman of twenty-five with a straw hat, wearing a white summer dress. "
           "Third character: the octopus, a large purple octopus with long arms.")
    k = "Key object: the bucket, a dented blue metal bucket. "
    s = cizilir(_tur227(bas, "He shouts the price, the price shouts back from the walls, and only one customer has come, with a camera and no kitchen.", k + "The octopus has read the situation correctly. One arm, two arms, and the rim is behind it, and the cobbles are wet all the way to the sea.",
                        "They run, the apron in front, the hat behind, and at the harbour steps all they can do is wave."))
    assert "He shouts with one hand beside his mouth, and the tourist stands in front of him and holds a camera." in s and "The octopus climbs over the rim of the bucket and crawls away over the wet cobbles." in s and "situation" not in s and "They run to the harbour steps and wave." in s
    bas = ("A girl of ten, sturdy, brown skin, black pigtails, wearing a purple down jacket. A bus stop in Kars has a snowed-in bench on the left. Second character: the driver, a broad man of fifty with a fur hat, wearing a grey parka. Third character: the fox, a thin red fox with a white tail tip.")
    k = "Key object: the sandwich, a cheese sandwich wrapped in newspaper. "
    s = cizilir(_tur227(bas, "The last bus is an hour late, or the first one is very early. She has company: two eyes on the other side of the road, and they are not looking at her.",
                        k + "Half for me, half for you. It takes the bread from the snow as politely as a guest and is gone before she has finished saying so.",
                        "Headlights, at last. The driver gets down to dig out the door, and on the roof of the bus stop somebody red is seeing her off."))
    assert "an hour late" not in s and "The fox sits on the other side of the road and watches her." in s and "She breaks the sandwich in two and lays one half down. The fox takes the bread from the snow and runs off." in s
    assert "Two yellow headlights light up the snow." in s and "on the roof of the bus stop the fox sits and watches." in s and "somebody" not in s and cizilir(s) == s


def test_yorgan_cam_ufleyen_civit_ve_olta():
    """"This square was a school shirt", "hangs a small sun", "the colour of a frog", "It nods again, and then it isn't there" (239. tur): yorgan, vazo, kumaş ve olta adıyla gelir, benzetme çizilmez."""
    bas = "A woman of seventy-four, slender, pale brown skin, white pixie hair, wearing a navy turtleneck. A quilt room has shelves of folded fabric on the left."
    k = "Key object: the quilt, a patchwork quilt of blue and yellow squares. "
    s = cizilir(_tur227(bas, "This square was a school shirt, this one a curtain, this one the dress she said no in. The needle goes from one to the next and asks no questions.", "She bites off the thread. Under her hand it has become heavy, and warm, as if somebody were already asleep beneath it.",
                        k + "There is one hole left in the middle. She looks at it for a long time."))
    assert "The quilt is sewn from many old fabrics. The needle goes through the" in s and "Her hand rests on the quilt." in s and "One square is still missing in the middle of the quilt." in s and "asleep" not in s and "school" not in s
    bas = "A man of twenty-six, slim, light skin, curly red hair, wearing a brown leather apron. A glass studio has a roaring furnace on the left."
    k = "Key object: the vase, a tall green glass vase with a twisted neck. "
    s = cizilir(_tur227(bas, "At the end of the pipe hangs a small sun. He breathes into it, and it grows a belly.", k + "Turn, turn, never stop. The neck gets longer and begins to think of a swan, and he talks it into something simpler.",
                        "One tap, and it lets go of him. It stands on its own for the first time, and the fire goes on shining in it although it is cold."))
    assert "A small glowing ball of molten glass hangs at the end of the long pipe. He blows into the pipe, and the glowing glass swells." in s and "He turns the pipe. The soft glass neck of the vase grows long and thin." in s and "swan" not in s
    assert "He taps the vase off the end of the pipe. The vase stands on the table, and the firelight shines through it." in s and " sun" not in s
    bas = "A woman of thirty-three, strong, dark skin, a yellow headwrap, wearing a loose indigo dress. An indigo yard in Mali has clay vats sunk into the ground on the left."
    k = "Key object: the cloth, a long cotton cloth with white star patterns. "
    s = cizilir(_tur227(bas, "Green, she says, wait. It comes out of the vat the colour of a frog, and everybody who has never seen it before is disappointed.", "Then the air does its work. From the edges inwards the evening comes over it, and her arms have been wearing that evening for fifteen years.",
                        k + "She unties the last knot, and there they are, the stars, all of them, exactly where she left them."))
    assert "She pulls the cloth out of the vat, dripping wet and bright green." in s and "The cloth, still wet, turns dark blue from the edges inwards." in s and "the cloth opens out with white stars all over it" in s and "evening" not in s and "both her hands" not in s and "frog" not in s
    bas = "A boy of eight, small, tan skin, a cowlick, wearing a yellow raincoat. A wooden pier on a lake has a rowing boat on the left."
    k = "Key object: the rod, a bamboo fishing rod with a red float. "
    s = cizilir(_tur227(bas, k + "He has told the worm that he is sorry. The red dot sits down on the water and looks like the only thing in the world that is awake.", "It nods. It nods again, and then it isn't there, and the bamboo says a word that he has never heard from it.",
                        "It is as long as his hand and furious. He wets his palms first, as he has been taught, looks it in the eye, and opens his fingers."))
    assert "worm" not in s and "The red float of the rod sits on the water." in s and "The float sinks, and the rod bends down toward the water." in s and "A small silver fish wriggles in his hands. He looks at the fish and opens his fingers." in s


def test_spitsbergende_balina_ve_izlandada_yabanci():
    """"A breath out there, as high as a church", "Somebody has come in with the storm" (Spitsbergen 1630, İzlanda 1000, 239. tur): soluk balinanındır, fırtınayla gelen yabancıdır."""
    bas = ("A man of fifty-eight, burly, weathered, a grey ponytail, wearing a stained leather coat. A whaling station in Spitsbergen has copper cauldrons on the left. Second character: the cook, a thin man of thirty with a wooden leg, wearing a sheepskin vest. "
           "Third character: the boy, a boy of fourteen with a red nose, wearing an oversized wool sweater.")
    k = "Key object: the logbook, a thick logbook with a swollen cover. "
    s = cizilir(_tur227(bas, k + "No whale for three weeks. He writes it down every evening in the same words, and the ink gets thicker and the words get shorter.", "The cook has made soup from something and will not say what. The boy eats with his eyes closed, which helps.",
                        "A breath out there, as high as a church. All three are on their feet, the soup is on the ground, and the page stays empty tonight."))
    assert "three weeks" not in s and "He writes in the logbook." in s and "The cook ladles hot soup into a bowl. The boy eats with his eyes closed." in s and "a whale blows a tall white spray into the air. All three of them stand up, and the soup bowl lies spilled on the ground." in s and "church" not in s
    bas = ("A woman of twenty-six, slim, fair, long blond plaits, wearing a red wool dress. A longhouse in Iceland has a loom on the left. Second character: the grandfather, a blind man of eighty with a white beard to his belt, wearing a grey cloak. "
           "Third character: the stranger, a dripping man of thirty-five with an axe scar, wearing a black fur.")
    k = "Key object: the horn, a drinking horn with silver rim. "
    s = cizilir(_tur227(bas, "Somebody has come in with the storm. Nobody asks for a name, because here one drinks first.", k + "The horn goes round. The grandfather holds it a moment longer than the others, and smells it, and smells more than mead on it.",
                        "The grandfather says the name of a farm. The stranger puts the horn down, very slowly, and she is suddenly standing between him and the door."))
    assert "The stranger stands dripping wet inside the door." in s and "asks for a name" not in s and "The grandfather holds the horn under his nose and smells it." in s and "The grandfather speaks. The stranger puts the horn down, very slowly, and she stands between him and the door." in s and "Somebody" not in s


def test_gece_treninde_kaz_ve_delhide_guvercin():
    """"What comes out is white, offended", "the whistle, for once, belongs to someone else", "Tangled, tired, one wing out" (gece treni, Delhi, 240. tur): çıkan kaz, dolanan güvercindir."""
    bas = ("A woman of forty, tall, pale, short black hair with a grey streak, wearing a mustard raincoat. A night train compartment has two bunks on the left. Second character: the conductor, a round man of sixty with a silver whistle, wearing a navy uniform. "
           "Third character: the goose, a white goose with an orange beak.")
    k = "Key object: the suitcase, a battered green suitcase with a rope around it. "
    s = cizilir(_tur227(bas, k + "The suitcase has been breathing since Brasov. She puts her foot on it and smiles at the conductor, who punches her ticket twice because he is listening.",
                        "Between two tunnels the rope gives up. What comes out is white, offended, and in possession of a valid opinion about the upper bunk.",
                        "The conductor takes off his cap. In nineteen years nobody has bitten him so politely, and the whistle, for once, belongs to someone else."))
    assert "The suitcase bulges and moves a little." in s and "who punches her ticket." in s and "The goose climbs out of the suitcase." in s and "opinion" not in s and "The conductor takes off his cap. The goose holds the whistle in its beak." in s
    bas = ("A boy of thirteen, skinny, brown skin, buzz cut, wearing an orange football shirt. A rooftop in old Delhi has pigeon cages on the left. Second character: the neighbour, a woman of seventy with a walking stick, wearing a green sari. Third character: the pigeon, a speckled pigeon with pink feet.")
    k = "Key object: the whistle, a small silver whistle on a string. "
    s = cizilir(_tur227(bas, k + "All of them have come home but one. He blows until his ears ring, and the evening gives him back nothing but evening.", "The neighbour points upward with the stick, the way she points at everything that is wrong with the world. This time she is right.",
                        "Tangled, tired, one wing out. He climbs on the tank, she holds his ankles, and together they are exactly as tall as the problem."))
    assert "He blows the whistle with full cheeks." in s and "come home" not in s and "The neighbour points upward with the stick. " in s and "is right" not in s and "The pigeon hangs tangled in the wires above, one wing out." in s and "problem" not in s


def test_cellocu_gul_asisi_magara_ve_hastane():
    """"The plane takes off a curl", "A wild one below, a noble one above", "Something without eyes looks at him", "gives it to the ceiling" (240. tur): takılan tel kopmaz, rende uçak değildir, balon tavana çıkar."""
    bas = "A man of forty-five, heavyset, fair skin, receding brown hair, wearing a green knitted vest. A cello maker's room has wood shavings on the left."
    k = "Key object: the cello, a pale unvarnished cello without strings. "
    s = cizilir(_tur227(bas, k + "He knocks on it as on the door of a friend. Somebody is at home: it takes a moment, and then the whole belly answers.", "Too thick, here, a hair. The plane takes off a curl so thin that it has to think about falling.",
                        k + "The first string goes on. He does not play yet. He puts his ear where the shoulder would be, and waits for it to tell him who it is going to be."))
    assert "He knocks on the cello." in s and "omebody" not in s and "He pushes a small hand plane along the cello, and a thin curl of wood comes off." in s and "snaps" not in s and "He fits the first string onto the cello." in s and "He lays his ear against the cello and listens." in s
    bas = "A woman of fifty, wiry, sun-browned, grey plait, wearing a faded pink shirt. A rose nursery has rows of pots on the left."
    k = "Key object: the rose, a potted rose with one closed dark red bud. "
    s = cizilir(_tur227(bas, "A wild one below, a noble one above, and between them nothing but her knife and a strip of raffia.", "Eleven days she has not been allowed to look. She looks. The cut has closed its mouth.",
                        k + "It has chosen a Tuesday, no audience, half past six. By the time she has found her glasses it is finished being a bud."))
    assert "She ties two cut green stems together with a strip of raffia, her knife beside them." in s and "She bends down to the green stem. The cut in the stem has healed." in s and "The rose is wide open, and she bends over it." in s and "Tuesday" not in s
    bas = "A man of thirty-one, slim, light brown skin, dark stubble, wearing a grey hoodie and a headlamp. A cave in Slovenia has a still black pool in the middle."
    k = "Key object: the notebook, a waterproof yellow notebook. "
    s = cizilir(_tur227(bas, "He turns the lamp off, to see how dark it really is. It is darker than that.", "Something without eyes looks at him from the edge of the water. Pale, as long as a finger, it has never met an outline before.",
                        k + "He draws it without moving his feet. Four lines, two dots where there are none, and he rubs the dots out again."))
    assert "He puts one hand on the headlamp on his forehead." in s and "darker" not in s and "A small pale cave salamander without eyes lies at the edge of the water." in s and "outline" not in s and "He draws in the notebook." in s and "dots" not in s
    bas = "A girl of seven, round-faced, black skin, beads in her braids, wearing a white nightgown. A hospital corridor at night has a row of plastic chairs on the left."
    k = "Key object: the balloon, a silver heart-shaped balloon. "
    s = cizilir(_tur227(bas, k + "It was meant for the morning, but it has been getting smaller since supper. She holds the string with both hands so that at least it does not leave.", "The machine hums her a song with one note. Her feet do not reach the floor, and they have stopped trying.",
                        k + "The round window lights up. Somebody in there lifts a thumb, and the balloon, which has very little left, gives it to the ceiling."))
    assert "The balloon is soft and wrinkled and has lost half its air." in s and "leave" not in s and "She sits on a chair, and her feet hang above the floor." in s and "hums" not in s and "The balloon floats up to the ceiling." in s and "omebody" not in s


def test_kartacada_kalas_ve_romada_seker_kale():
    """"says the cloak", "She sits down on the wrong one", "whether the flag was sweet" (Kartaca, Roma 1570, 240. tur): konuşan amiraldir, oturulan kalas, yenen kaledir."""
    bas = ("A man of thirty-four, lean, tanned, black beard, wearing a short brown tunic. A shipyard in Carthage has a hull on rollers on the left. Second character: the admiral, a tall man of fifty-five with a gold earring, wearing a purple cloak. "
           "Third character: the daughter, a girl of eight with a wooden horse, wearing a yellow dress.")
    k = "Key object: the plank, a cedar plank marked with a red letter. "
    s = cizilir(_tur227(bas, k + "Sixty ships in sixty days, says the cloak. He looks at the letters on the wood, and then at his hands, and begins to count both.", "A is for the keel, his daughter knows that, she has learned to read on warships. She sits down on the wrong one.",
                        "One piece is missing, and the admiral has it in his shadow. The daughter gets up. It fits."))
    assert "The admiral speaks. He looks at the red letter on the plank, and then at his hands." in s and "The daughter runs one finger over the painted red letter. She sits down on the plank." in s and "warships" not in s
    assert "One gap is still open in the side, and the admiral stands beside it. The daughter gets up. He fits the plank into the gap." in s
    bas = ("A woman of sixty, heavy, olive skin, grey hair in a net, wearing a dark red velvet dress. A kitchen in Rome has a fireplace with turning spits on the left. Second character: the cook, a small man of forty-five with flour in his eyebrows, wearing a white linen cap. "
           "Third character: the page, a boy of eleven with scabbed knees, wearing a blue doublet.")
    k = "Key object: the castle, a white sugar castle with four towers. "
    s = cizilir(_tur227(bas, "It has taken four nights, and it will live for one dinner. The cook walks around it on tiptoe, as around a sleeping bishop.", "The page only wanted to know whether the flag was sweet. Now there are three towers, and a very long silence with sugar on its lips.",
                        k + "She breaks off the second one herself. War, she says, wipes her fingers, and sends the whole thing upstairs."))
    s = s.replace("the sugar castle", "the castle")
    assert "The cook walks around the castle on tiptoe." in s and "bishop" not in s and "The page stands in front of the castle with sugar on his lips. One tower of the castle is broken off." in s and "She breaks one tower off the castle. She wipes her fingers." in s and "War" not in s


def test_semerkantta_cini_lizbonda_kitap():
    """"one of them has a secret ||| He holds it up to the sky" (Semerkant 1428, 241. tur): göğe tutulan sır değil çinidir; "opens it where it falls open by itself" kitaptır."""
    bas = ("A man of sixty-five, lean, copper-toned skin, long grey beard, wearing a faded turquoise robe. A potter's yard in Samarkand in 1428 has stacked tiles on the left. "
           "Second character: the apprentice, a boy of twelve with a shaved head, wearing a sand-coloured tunic.")
    k = "Key object: the tile, a star-shaped blue tile with a hairline crack. "
    s = cizilir(_tur227(bas, k + "Three hundred came out of the kiln, and one of them has a secret. The apprentice has already hidden it behind his back.",
                        k + "He holds it up to the sky, and the crack lights up. A falling star, says the one in white silk, who has been counting the others for eight years.",
                        k + "So it goes up, in the middle. The apprentice presses it into the wet plaster with both palms."))
    assert "The apprentice holds the tile hidden behind his back." in s and "He holds the tile up to the sky, and the crack lights up." in s and "holds the secret" not in s
    assert "white silk" not in s and "The apprentice presses the tile into the wet plaster with both palms." in s, s
    bas = "A man of seventy, tall, thin, dark skin, wearing a pale blue work coat. A bookbinder's room in Lisbon has a cast iron press on the left. Key object: the book, a thick old book with a broken spine."
    s = cizilir(_tur227(bas, "Somebody has read this to death. He opens it where it falls open by itself, and there is a pressed fern.", "In the morning he bends it, gently."))
    assert "omebody" not in s and "He opens the book, and there is a pressed fern." in s and "he bends the book, gently." in s, s


def test_sicilyada_esek_cekic_ve_ag():
    """"the donkey resigns", "negotiates with a pear", "what a bell thinks of a man's spine", "Her brother says crocodile" (241. tur): görünen iş yazılır."""
    bas = ("A man of fifty, bony, olive skin, wearing a wine-red shirt. A hill village in Sicily has a steep flight of steps on the left. Second character: the girl, a girl of eight with pigtails, wearing a white dress. "
           "Third character: the donkey, a grey donkey with one torn ear.")
    s = cizilir(_tur227(bas, "On the forty-first step the donkey resigns. Nobody has told it that there are sixty, but it has always been good with numbers.",
                        "The girl negotiates with a pear. He, meanwhile, unties the load and finds out what a bell thinks of a man's spine."))
    assert "the donkey stops and does not move." in s and "numbers" not in s and "The girl holds out a pear. He, meanwhile, unties the load." in s, s
    bas = ("A girl of eleven, thin, pale skin, wearing a patched green dress. The beach below the cliffs of Lyme Regis in 1811 has grey rock on the left. Second character: the brother, a boy of fifteen with freckles, wearing a brown jacket. "
           "Key object: the hammer, a short iron hammer with a wooden handle.")
    s = cizilir(_tur227(bas, "Her brother says crocodile. She says nothing, and taps, and the stone lets go of another inch.", "The boy finds that something has got into his eye."))
    assert "crocodile" not in s and "She taps the rock with the hammer, and a small piece of stone breaks off." in s and "wipes his eye" in s, s
    bas = "A woman of sixty, broad, short white hair, wearing a yellow oilskin apron. A harbour shed has hanging nets on the left. Key object: the net, a wide green fishing net with a torn hole."
    s = cizilir(_tur227(bas, "Over, under, around the thumb, pull. Her hands have been having this conversation since she was six, and she no longer needs to listen.", "She sits on the crate."))
    assert "She ties a knot in the torn net with both hands." in s and "conversation" not in s, s


def test_uyuyan_cocuk_kadar_agir_peynir():
    """"comes up dripping, as heavy as a sleeping child" (peynirci, 241. tur): karede uyuyan çocuk olmaz."""
    from otonom_kareler import benzetmesiz
    assert benzetmesiz("The cheese comes up dripping, as heavy as a sleeping child.") == "The cheese comes up dripping, very heavy."
    assert benzetmesiz("The blanket is as soft as a kitten, and she smiles.") == "The blanket is very soft, and she smiles."
    assert benzetmesiz("She holds it as warm as toast.") == "She holds it as warm as toast."


def test_izi_tarifinde_yazan_adiyla_anilir():
    """"the one with the torn ear looks", "first the one with the ears, then the one with the nose ring" (Sicilya ve selde keçi, 241-242. tur): "the one" kim olduğunu söylemez."""
    bas = ("A man of twenty-six, athletic, brown skin, short curly black hair, wearing a grey hooded jacket. A flooded village street has half-sunk tin houses on the left. Second character: the grandmother, a tiny woman of eighty with a silver nose ring, wearing a white sari. "
           "Third character: the goat, a small brown goat with white ears.")
    s = cizilir(_tur227(bas, "He wades through the street.", "At the school he lifts them out, first the one with the ears, then the one with the nose ring, and the boat drifts away."))
    assert "first the goat, then the grandmother, and the boat drifts away." in s, s
    # izi iki kişide de yazan ya da hiçbirinde yazmayan olduğu gibi kalır
    s = cizilir(_tur227(bas, "He wades through the street.", "He waves at the one with the lantern and at the one in the grey jacket."))
    assert "the one with the lantern" in s and "the one in the grey jacket" in s, s


def test_firinda_zeytinlikte_ve_atolyede_ne_goruluyor():
    """242. tur (Anadolu'da fırıncı, Girit'te zeytin, Gana'da davul, neon, Leiden 1637): benzetmenin ve "it"in yerine görünen iş yazılır."""
    bas = "A man of fifty-five, short, grey moustache, wearing a white baker's jacket. A village bakery in Anatolia has a stone oven on the left. Key object: the peel, a long wooden baker's peel with a burnt edge."
    s = cizilir(_tur227(bas, "At four in the morning there is only him and the dough, and the dough is the one that rises first.", "Three cuts with the blade, no more.", "He pulls them out on the peel, twelve at once, and for a while they go on talking among themselves, in that small crackling language of theirs."))
    assert "He stands alone over the dough." in s and "He cuts three lines into each loaf with a small razor blade." in s and "blade of the peel" not in s, s
    assert "He pulls the round loaves out of the oven on the long flat wooden bread shovel, twelve at once." in s and "talking" not in s, s
    bas = "A man of sixty-eight, wiry, sunburnt, wearing a khaki shirt. An olive grove in Crete has silver trees on the left. Key object: the rake, a small orange hand rake with long teeth."
    s = cizilir(_tur227(bas, "His grandfather planted this one, and his grandfather's hands are still in it: here a cut, there a cut, never one too many.", "He combs it like a child before school. It rains on the nets, green, black, green."))
    assert "He lays one hand on the trunk of the old tree." in s and "grandfather" not in s and "He combs the branches of the olive tree" in s and "Green and black olives drop onto the nets." in s, s
    bas = "A woman of forty-four, dark brown skin, cropped hair, wearing a yellow dress. A drum maker's yard in Ghana has carved logs on the left. Key object: the drum, a tall carved wooden drum with a loose skin."
    s = cizilir(_tur227(bas, "Her knee against the wood, her whole weight in the knot. Something creaks, and it is not the drum.", "One finger, lightly, in the middle."))
    assert "She presses her knee against the wood and pulls the knot tight." in s and "creaks" not in s and "She taps the middle of the drum with one finger." in s, s
    bas = "A man of seventy, gaunt, long white hair, wearing a black velvet coat. A tulip garden in Leiden in 1637 has brick paths on the left. Key object: the bulb, a brown tulip bulb with a thin papery skin."
    s = cizilir(_tur227(bas, "For this he was offered a house on the canal, with the furniture. He has put it on the window sill.", "He sits on the bed."))
    assert "He puts the bulb on the window sill." in s and "house on the canal" not in s, s


def test_okula_giden_cocuk_gibi_ve_insanlar_gibi():
    from otonom_kareler import benzetmesiz
    assert benzetmesiz("He combs the tree like a child before school.") == "He combs the tree."
    assert benzetmesiz("They open by themselves, like people, as soon as it gets warm.") == "They open by themselves, as soon as it gets warm."
    assert benzetmesiz("She looks like people she knows.") == "She looks like people she knows."


def test_demiryolunda_hamurda_org_ve_sorfte_ne_goruluyor():
    """243. tur (demiryolundaki kız, Viyana'da hamur, org borusu, sörf tahtası, parfümcü): "it", benzetme ve anlatıcı sözü yerine görünen iş yazılır."""
    bas = "A girl of twelve, thin, freckled, short brown hair, wearing a green raincoat. A railway bridge at night has a broken rail on the left. Key object: the lantern, a small red railway lantern with a wire handle."
    s = cizilir(_tur227(bas, "The stream has eaten the far end of the bridge, and the seven-twenty does not know it.", "Red, left, right, red. The light that comes around the bend is a hundred times bigger than hers, and it screams.",
                        "It stops four sleepers away."))
    assert "The far end of the bridge has fallen into the stream." in s and "She swings the lantern from side to side. A train with one big bright headlight comes around the bend." in s and "The train stands still a few steps away." in s, s
    bas = "A woman of seventy-five, tiny, white hair in a bun, wearing a lilac cardigan. A kitchen in Vienna has a tiled stove on the left. Key object: the dough, a thin sheet of dough stretched over a white tablecloth."
    s = cizilir(_tur227(bas, "You should be able to read a love letter through it, her mother used to say.", "The backs of both hands under it, she walks around the table, and it follows her.", "She lifts the cloth at one end, and it rolls itself up."))
    assert "She bends over the dough and looks closely at it." in s and "stretches the dough on the backs of her hands" in s and "and the dough rolls up into a long roll" in s and "mother" not in s, s
    bas = "A man of fifty, thin, grey hair, wearing a blue work coat. A church organ loft in Passau has hundreds of pipes on the left. Key object: the pipe, a small grey tin organ pipe with a dented lip."
    s = cizilir(_tur227(bas, "He bends the lip back with something that looks like a dentist's tool and has never hurt anyone.", "He climbs up, puts it back among its brothers, and presses the key."))
    assert "the dented lip of the pipe back with a small metal hook." in s and "puts the pipe back among the other pipes" in s, s
    bas = "A man of thirty-eight, tanned, blond hair, wearing a grey apron. A surfboard workshop has a rack on the left. Key object: the board, a long white surfboard with one red stripe."
    s = cizilir(_tur227(bas, "In the blue light every mistake gets a shadow, and he goes looking for them with his palms.", "With closed eyes he runs his hand from nose to tail."))
    assert "he runs both palms over the board" in s and "runs his hand along the whole board" in s, s
    bas = "A woman of sixty, slim, short silver hair, wearing a black dress. A perfume workshop in Grasse has brown bottles on the left. Key object: the strip, a narrow white paper strip."
    s = cizilir(_tur227(bas, "Rain on a hot road, says the strip. A school bag. Somebody else's garden. She writes down only the garden.", "She holds it under her own nose, and for no reason at all she is seven years old."))
    assert "She smells the strip and writes in a small notebook." in s and "She holds the strip under her own nose." in s and "school bag" not in s and "seven years" not in s, s


def test_az_once_anilan_kisi_kahraman_sanilmaz():
    """243. tur: "one small boy. He sleeps on the ropes" (Ren 1350), "When the captain walks past ... He stops" (balina gemisi 1840), "He hands the child up to her" (enkaz)."""
    bas = ("A woman of fifty, broad, sunburnt, grey braid, wearing a brown wool dress. A ferry on the Rhine in 1350 has a rope rail on the left. Second character: the doctor, a tall thin man of forty wearing a black robe and a grey scarf. "
           "Third character: the boy, a small boy of six wearing a torn linen shirt.")
    s = cizilir(_tur227(bas, "One does. He puts two coins in her hand, and she puts one back.", "On the way home the ferry is heavier by one small boy. He sleeps on the ropes, and she pushes."))
    assert "The doctor puts two coins in her hand" in s and "One does" not in s and "The boy sleeps on the ropes" in s, s
    bas = ("A boy of thirteen, thin, curly red hair, wearing a striped sweater. The deck of a whaling ship in 1840 has coiled ropes on the left. Key object: the tooth, a big yellow whale tooth with scratched lines. "
           "Second character: the captain, a tall man of sixty with a wooden leg, wearing a black coat.")
    s = cizilir(_tur227(bas, "He is allowed to do one himself.", "When the captain walks past, it disappears into a sleeve. He stops. He holds out his hand."))
    assert "The boy scratches one wave into the tooth with a needle." in s and "the boy hides the tooth in his sleeve. The captain stops. He holds out his hand." in s, s
    bas = ("A man of thirty-two, tall, short beard, wearing an orange rescue vest. A collapsed apartment block at dawn has floodlights on the right. Second character: the mother, a woman of thirty wearing a grey nightgown and a blanket.")
    s = cizilir(_tur227(bas, "Somewhere in there, something that is not a stone moves a finger.", "He hands the child up to her without a word. She wraps her blanket around both of them."))
    assert "A small dusty hand shows between the slabs." in s and "He hands a small child up to the mother. The mother wraps her blanket around the child." in s, s


def test_botun_kendi_yazisinda_kimin_boynu_ne_koptu_balik_canli_mi():
    """244. tur (botun gerçek yazışıyla): "its neck" keçinindir, kopan teldir, "the little fish" ağdaki tahta balıktır, aynı kişi aynı cümlede iki iş yapmaz."""
    bas = ("A man of thirty-five, olive skin, short dark hair, wearing a dark green canvas jacket. An ancient stone bridge has a crumbling parapet on the left. Second character: the daughter, a girl of eight, long brown braid, wearing a yellow cotton dress. "
           "Third character: the goat, a small white goat with curved horns. Key object: the map, a folded parchment map with yellowed edges.")
    s = cizilir(_tur227(bas, "He crouches beside the parapet, unfolding the map as his daughter leans over his shoulder.", "He kneels, gently lifting the map from the goat's horns while his daughter wraps both arms around its neck.",
                        "They climb side by side, the goat trotting ahead, while he spins on the landing, arms outstretched."))
    assert "wraps both arms around the goat's neck." in s and "They climb side by side, the goat trotting ahead." in s and "spins" not in s, s
    bas = "A man of forty-eight, dark brown skin, shaved head, wearing a white shirt and a charcoal vest. A violin maker's workshop has a workbench in the middle. Key object: the violin, a small unvarnished violin with a pale spruce top."
    s = cizilir(_tur227(bas, "He threads the first string through the tailpiece, winding the peg until the string tightens. He flinches as it snaps, whipping across his knuckles.", "He draws the bow slowly across the strings."))
    assert "He flinches as the string snaps" in s, s
    bas = "A man of seventy-one, thin, white stubble, wearing a faded blue fisherman's sweater. A tiny harbor shed has coiled nets on the left. Key object: the net, a torn green fishing net with cork floats."
    balik = "He hangs the mended net on the doorframe, the little fish dangling at its center."
    s = cizilir(_tur227(bas, "He pauses as his fingers find a small wooden fish woven into the mesh.", balik))
    assert "the wooden little fish dangling" in s and cizilir(s) == s, s
    s = cizilir(_tur227(bas, "He pauses as his fingers find a small wooden fish woven into the mesh, and a fish jumps in the bucket.", balik))          # canlısı da var: hangisi olduğu bilinmez
    assert "the little fish dangling" in s, s


def test_oyma_ejderha_canli_degil_vinc_turna_degil_havadaki_eller_insandir():
    """245. tur: gemi başındaki oyma ejderha canlı yazılmaz, şantiyedeki vinç kuş sayılmaz, kalabalığın "bin eli" insanlarıdır."""
    bas = ("A girl of nine, blonde braids, wearing a brown wool dress. A Viking shipyard by a fjord in 890 has the ribs of a longship on the left. Second character: the shipwright, a broad man of sixty, white braided beard, "
           "wearing a leather apron over a dark green tunic. Key object: the figurehead, a carved wooden dragon figurehead, unpainted oak.")
    s = cizilir(_tur227(bas, "The girl runs her fingertips over the carved scales of the figurehead.", "She smears red paint along the dragon's tongue, standing on tiptoe."))
    assert "along the tongue of the dragon figurehead" in s and "dragon's tongue" not in s and cizilir(s) == s, s
    s = cizilir(f"{bas} The longship slides into the water, the dragon's head rising against the clouds. ||| {bas} The girl paints the dragon's tongue red.")
    assert "the dragon figurehead fixed high on its bow rising against the clouds" in s and cizilir(s) == s, s
    bas = ("A boy of twelve, cropped black hair, wearing a beige linen tunic. A Roman aqueduct construction site has towering stone arches on the left, a wooden crane in the middle. Second character: the engineer, a man of fifty-five, gray curly hair, "
           "wearing a white wool toga. Third character: the mason, a muscular man of thirty, dusty beard, wearing a sleeveless brown tunic.")
    kamera = "Medium wide shot, all three of them whole in the frame."
    film = " ||| ".join(f"{bas} {x} {kamera}" for x in ("The boy points at the arch while the engineer and the mason look up.", "The engineer kneels, the boy and the mason beside him. Dust swirls beneath the crane."))
    assert "turns toward the crane" not in cizilir(film) and cizilir(cizilir(film)) == cizilir(film), cizilir(film)
    bas = "A woman of thirty, auburn hair, wearing a white blouse. A concert hall has red curtains on the left."
    s = cizilir(_tur227(bas, "She bows slowly.", "She turns, and a thousand hands are waving white handkerchiefs."))
    assert "people in the crowd are waving white handkerchiefs" in s and "hands" not in s, s


def test_heykel_kedi_asil_adi_ve_ekranin_sahibi():
    """246. tur: heykel kedi canlı kedi sanılmaz, usturlap ile pusula iki eşya olmaz, telefonun ekranı televizyon çıkmaz."""
    bas = ("A boy of ten, tan skin, shaved head, wearing a white linen kilt. A riverside granary in Thebes in 1290 BC has mudbrick walls on the left. Second character: the mother, a woman of thirty, long black braids, wearing a cream linen dress. "
           "Key object: the cat, a small striped cat statue, carved from alabaster.")
    s = cizilir(_tur227(bas, "The boy pulls the alabaster cat out of the barley, pointing at the statue.", "The boy holds the cat behind his back as his mother hurries toward him."))
    assert "the alabaster cat statue" in s and "holds the cat statue behind his back" in s and "statue statue" not in s and cizilir(s) == s, s
    bas = "A woman of forty, gray eyes, wearing a thick gray coat. An ice festival square has snow walls on the left. Key object: the swan, a life-sized swan carved from clear ice."
    assert "the ice swan" in cizilir(_tur227(bas, "She lifts the chisel and carves the swan.", "She steps back from the swan."))

    bas = "A man of eighty, white stubble, wearing a white cotton turban and a long indigo robe. A salt caravan camp at the edge of the Sahara in 1352 has stacked slabs of salt on the left. Key object: the compass, a flat brass astrolabe engraved with stars."
    s = cizilir(_tur227(bas, "He tilts the astrolabe toward the sun, his fingers steady on the brass ring.", "He holds the astrolabe against his heart."))
    assert "Key object: the astrolabe, a flat brass astrolabe" in s and "compass" not in s and cizilir(s) == s, s
    atolye = "A man of forty, black beard, wearing a blue shirt. A workshop has a bench on the left."
    for esya, olaylar, sonuc in (("the iron, a short iron chisel with a flat end", ("He strikes the iron twice.", "He sets the iron bars aside."), ("strikes the chisel", "the iron bars")),
                                 ("the keepsake, a silver pocket watch", ("He winds the watch.", "He closes the keepsake."), ("closes the watch",)),
                                 ("the gift, a small silver music box", ("He opens the gift.", "He smiles at the gift."), ("opens the music box",))):
        s = cizilir(_tur227(f"{atolye} Key object: {esya}.", *olaylar))
        assert all(x in s for x in sonuc), s
    for esya, olaylar in (("the blade, a long curved sword blade", ("He lifts the blade.", "He sharpens the sword.")), ("the compass, a flat brass astrolabe", ("He tilts the astrolabe.", "He lowers the compass."))):          # adı olayda geçiyorsa o ad kalır
        assert f"Key object: {esya}." in cizilir(_tur227(f"{atolye} Key object: {esya}.", *olaylar))

    mutfak = "A woman of thirty-three, dark brown skin, wearing a mustard yellow sweater. A small kitchen has a tiled stove on the left. Key object: the dough, a round ball of pale bread dough."
    s = cizilir(_tur227(mutfak, "She kneads the dough. A phone buzzes on the counter beside her.", "She stops and stares at the glowing screen, then turns the phone face down."))
    assert "stares at the phone's glowing screen" in s and cizilir(s) == s, s
    s = cizilir(_tur227(mutfak, "She kneads the dough while the television murmurs. A phone buzzes on the counter.", "She stares at the glowing screen."))          # iki ekran: hangisi bilinmez
    assert "stares at the glowing screen" in s, s

    bas = "A man of sixty, white braided beard, wearing a leather apron. A Viking shipyard by a fjord in 890 has the ribs of a longship on the left."
    s = cizilir(_tur227(bas, "The man sharpens his chisel by the fire. Sparks drift upward from the whetstone.", "He lifts the chisel. Sparks rise from the fire."))          # elde bilenen keski kıvılcım saçmaz
    assert "whetstone" not in s and "Sparks rise from the fire." in s, s


def test_saksisi_degisen_bonsai():
    """247. tur: yeni saksıya geçen bonsai sonraki sahnelerde eski çatlak saksıda yazılmaz; yalnız dalı anılınca da ağacın adı yazılır."""
    bas = "A man of thirty-five, short black hair, wearing a white linen shirt. A bonsai greenhouse has rows of clay pots on the left, a stone workbench in the middle. Key object: the bonsai, a small old pine bonsai in a cracked blue pot."
    s = cizilir(_tur227(bas, "He loosens the cracked pot with a wooden stick, easing the bonsai out with both hands.", "He combs the roots, then lowers the tree into a new gray pot.", "He winds copper wire around a low branch, bending it gently."))
    x = s.split("|||")
    assert "bonsai in a cracked blue pot" in x[0] and "bonsai in a new gray pot." in x[1] and "bonsai in a new gray pot." in x[2] and "a low branch of the bonsai" in x[2] and cizilir(s) == s, s
    s = cizilir(_tur227(bas, "He sets the bonsai on the bench.", "He sets the bonsai in a shallow tray of water."))          # kabı değişmedi
    assert "gray" not in s and s.count("in a cracked blue pot") == 2, s


def test_kucagindaki_kisinin_zamiri_ve_bozkir_kampi():
    """248. tur: davulu alan torunun "he"si izci sanılmaz; kızılderili kampında kimseye spor ayakkabısı yazılmaz; şemsiyenin teli, bisikletin tekeri adıyla anılır."""
    bas = ("An old woman of seventy-four, long gray braids, wearing a deerskin dress with blue beadwork. A Plains camp in 1870 has painted tipis on the left. Second character: the grandson, a boy of eight, black braids, wearing a leather shirt and "
           "leggings. Third character: the scout, a lean man of thirty, one eagle feather in his hair, wearing a blue wool blanket over one shoulder. Key object: the drum, a round hide drum painted with a red sun.")
    s = cizilir(_tur227(bas, "The scout slides off his horse. She sets the drum in the grandson's lap and folds his fingers around the beater. He swallows. He strikes it once.", "She stretches the hide over the drum."))
    assert "The grandson swallows. The grandson strikes" in s and "sneakers" not in s and s.count("soft tan deerskin moccasins, ") == 6 and "moccasins, fringed deerskin leggings, a blue wool blanket" in s and cizilir(s) == s, s
    bas = "A man of seventy, thick white eyebrows, wearing a green knit vest over a checked shirt. A cramped repair shop. Key object: the umbrella, a bright yellow child's umbrella, one bent metal rib."
    s = cizilir(_tur227(bas, "He opens the umbrella on the counter.", "He stitches the loose cloth back onto the tip of the rib."))
    assert "the tip of the rib of the umbrella" in s and cizilir(s) == s, s
    bas = "A young man of twenty-six, messy copper hair, wearing a faded black t-shirt. A workshop in a basement. Key object: the bicycle, an old sky-blue bicycle with a rusty chain."
    s = cizilir(_tur227(bas, "He tightens the last bolt with a small wrench. The wheel spins free, ticking softly.", "He lifts the bicycle."))
    assert "The wheel of the bicycle spins free" in s and cizilir(s) == s, s
    bas = "A boy of eleven, short dark hair, wearing a faded red tunic. The building yard of a great domed mosque in Istanbul in 1555 has stacked marble blocks on the left."
    assert "soft flat brown leather slippers" in cizilir(_tur227(bas, "The boy drags a stone up the ramp.", "The boy laughs."))


def test_onarilan_kase_ve_nefesin_bugusu():
    """249. tur: "along the last crack" kâsenin çatlağıdır; cama vuran nefes atılınca cümle yarım kalmaz."""
    import otonom_kareler as k

    bas = "A woman of twenty-eight, long black braid, wearing a plum wool sweater. A pottery studio has shelves on the left. Key object: the bowl, a small white bowl broken in two."
    s = cizilir(_tur227(bas, "She fits the two halves of the bowl together.", "She brushes gold along the last crack with a thin brush, leaning close."))
    assert "along the last crack of the bowl" in s and cizilir(s) == s, s
    assert k.dumansiz("She brushes gold on the rim, leaning so close that her breath fogs the glaze.") == "She brushes gold on the rim, leaning close."
    assert k.dumansiz("She leans so close that her hair brushes the glaze. Her breath fogs.").startswith("She leans so close that her hair brushes the glaze.")


def test_ipi_tutan_abla_ve_sahinin_kuyrugu():
    """250. tur: "He throws again and this time she catches it" sahnesinde ne halat ne ablası anılıyordu; kuyruk, adı sonra geçen şahinindir."""
    bas = ("A boy of twelve, messy black hair, wearing a red raincoat. A flooded street has a stone bridge in the middle. Second character: the sister, a tall girl of seventeen, black ponytail, "
           "wearing a navy jacket. Key object: the rope, a thick coil of hemp rope.")
    s = cizilir(_tur227(bas, "The boy uncoils the rope.", "He throws again and this time she catches it and wraps it twice around the bridge post."))
    assert "He throws the rope again and this time the sister catches it" in s and cizilir(s) == s, s
    s = cizilir(_tur227(bas, "The boy uncoils the rope.", "He hands the lamp to her and she lifts it high."))
    assert "He hands the lamp to the sister and she lifts it high" in s, s
    bas = "A woman of thirty, dark curls, wearing a rust windbreaker. A desert town has a dry fountain in the middle. Second character: the falcon, a brown falcon with a pale chest."
    s = cizilir(_tur227(bas, "The falcon lands on the wall.", "She lunges, her fingertips brushing its tail. The falcon wheels toward the gate."))
    assert "her fingertips brushing the falcon's tail" in s, s


def test_battaniyenin_orttugu_fok_ve_dusen_menekse():
    """251. tur: "drops the blanket over it", "They carry it down the slipway" sahnelerinde fok hiç anılmıyordu; düşen menekşe aynı karede iki tane olmasın."""
    bas = ("A woman of fifty-five, short silver hair, wearing a dark red raincoat. A harbor town has a stone slipway in the middle. Second character: the boy, a skinny boy of nine, red hair, "
           "wearing a green anorak. Third character: the seal pup, a round gray seal pup with black eyes. Key object: the blanket, a wet tartan blanket.")
    s = cizilir(_tur227(bas, "The seal pup lies between two boats and the woman creeps closer.", "She drops the blanket over it and holds on. It thrashes. The boy cuts the net.",
                        "They carry it down the slipway between them, the blanket sagging. The seal pup slides into the sea."))
    assert "She drops the blanket over the seal pup and holds on. It thrashes." in s, s
    assert "The woman and the boy carry the seal pup down the slipway between them" in s and cizilir(s) == s, s
    bas = "A woman of thirty-four, auburn hair, wearing a slate blue dress. A studio has an oak table in the middle. Key object: the diary, a small green leather diary."
    s = cizilir(_tur227(bas, "She opens the diary. Something slides out. It is a pressed violet, brown and thin as paper.", "She closes the diary."))
    assert "A pressed violet slides out. She holds the pressed violet" in s, s


def test_sepete_uzanan_samur_ve_haritayi_kapan_maymun():
    """252. tur: "reaches in again" sepettir, "climbs after it" kaçan maymundur, "the guide line" rehberin ipi değil halattır."""
    bas = ("A man of sixty-two, thick white moustache, wearing a navy sweater. A stone quay has coiled ropes on the left. Second character: the otter, a sleek brown otter with a pale throat. "
           "Key object: the basket, a wicker basket full of silver fish.")
    s = cizilir(_tur227(bas, "The otter takes a fish out of the basket.", "He turns around just as the otter reaches in again."))
    assert "the otter reaches into the basket again" in s and cizilir(s) == s, s
    bas = ("A woman of twenty-seven, black hair in a tight bun, wearing a khaki shirt. A ruined temple has vine-covered pillars on the left. Second character: the monkey, a small brown monkey with a white face. "
           "Key object: the map, a folded parchment map with a red seal.")
    s = cizilir(_tur227(bas, "The monkey grabs the map.", "She climbs after it on her hands and feet. The monkey looks down and tears a corner off the map."))
    assert "She climbs after the monkey on her hands and feet" in s, s
    bas = ("A boy of thirteen, tousled red hair, wearing a gray wool tunic. A cathedral building site in 1200 has wooden scaffolding on the left. "
           "Second character: the master mason, a gaunt man of fifty-five, iron gray hair, wearing a long brown tunic.")
    s = cizilir(_tur227(bas, "The master mason chisels a rose.", "The boy throws himself on the guide line and digs in his heels."))
    assert "on the guide line" in s, s


def test_torunun_dedesi_kahramandir_ve_soylenen_renk_cizilmez():
    bas = ("An old man of seventy-eight, white hair, wearing a gray shawl. A courtyard has a pit loom in the middle. Second character: the granddaughter, a girl of ten, two black braids, wearing a yellow skirt. "
           "Third character: the merchant, a stout man of forty, wearing an ivory coat.")
    s = cizilir(_tur227(bas, "The granddaughter names the colors for him. Gold. Red. Gold again.", "The merchant frowns. The granddaughter steps in front of her grandfather and lifts her chin."))
    assert "steps in front of the old man and lifts her chin" in s and "Gold" not in s and cizilir(s) == s, s


YAMACI = ("A man in his early thirties, olive skin, short dark hair, wearing a teal shirt with a crisp white collar, dark denim jeans, and worn brown leather boots. "
             "The seaside wall of weathered stone casts a cool shadow on the sand. A pale midday sky glows soft blue.")
YAMA = "Key object: the kite patch, a small square of teal fabric, slightly frayed at the edges, palm-sized, sewn onto the kite's sail."


def test_yamanin_ustunde_durdugu_ucurtma_ana_esyadir():
    """18:00 videosu (2 Ocak): uçurtma tarif edilmediği için üç sahnede üç ayrı uçurtma çizildi, yama ana karede gömleğe dikildi, uçan uçurtmanın ipi 11. saniyeye kadar yoktu."""
    film = (f"{YAMACI} He kneels in the stone wall's shade, pulling a torn piece from his teal shirt and pressing it onto the kite's rip. His hands tremble. ||| "
            f"{YAMACI} {YAMA} He grips the kite's frame, threading the teal patch with a thin needle, both hands steady as the wind whistles. The needle pushes through the sail. ||| "
            f"{YAMACI} {YAMA} He lifts the repaired kite, running toward the open sky, the wind catching the newly sewn teal patch. The kite soars, the wind tugging the string tight.")
    ilk, dikis, ucus = cizilir(film).split(" ||| ")
    assert "pressing a small torn piece of teal cloth onto the small rip in the kite with both hands" in ilk and "from his teal shirt" not in ilk
    assert "The kite is a diamond-shaped kite of plain cream cloth on a thin wooden frame, and it lies flat on the sand in front of his knees." in ilk and "Key object" not in ilk
    for sahne in (dikis, ucus):
        assert "Key object: the kite, a diamond-shaped kite of plain cream cloth on a thin wooden frame, one small square teal patch in the middle of the sail." in sahne and "kite patch" not in sahne
    assert "He sits on the sand with the kite across his knees and sews the edge of the teal patch with a thin needle." in dikis
    assert "He holds the kite's string with both hands. The string goes in a straight line from his hands up to the kite, high in the sky above." in ucus and "running toward" not in ucus
    assert cizilir(" ||| ".join((ilk, dikis, ucus))) == " ||| ".join((ilk, dikis, ucus))


def test_krem_yamanin_ucurtmasi_baska_renktir_ve_ucurtmasiz_yama_kalir():
    """Yama uçurtmanın bezinden ayrılmalı; çocuğun dizindeki yama uçurtma olmaz, ipi zaten tutulan uçurtmaya cümle eklenmez."""
    film = (f"{YAMACI} He spreads the kite on the sand. ||| {YAMACI} Key object: the patch, a small square of white linen, sewn onto the kite. He presses the patch onto the kite. ||| {YAMACI} The kite flies above the wall.")
    assert "a diamond-shaped kite of plain sky blue cloth on a thin wooden frame, one small square white patch in the middle of the sail" in cizilir(film)
    diz = f"{YAMACI} Key object: the patch, a small square of red cotton, sewn onto the knee of his jeans. He sits on the wall. ||| {YAMACI} He runs along the sand."
    assert "kite" not in cizilir(diz)
    ipli = (f"{YAMACI} Key object: the kite, a red paper kite with a long tail. He lifts the kite, holding the string in one hand. The kite climbs above the wall. ||| {YAMACI} He winds the string onto the spool.")
    assert "straight line" not in cizilir(ipli)


def test_kecinin_indigi_ve_kartalin_sargisi():
    """253. tur: "It comes down for the leaf", "snips the bandage", "the weight is gone", "from its saddle", "blue with cold" kimin, neyin olduğunu söylemiyordu."""
    bas = "A woman of fifty-five, tan skin, wearing a long mustard coat. A hilltop monastery has a stone well."
    kartal = "Second character: the eagle, a golden eagle with a bandaged leg."
    son = cizilir(f"{bas} {kartal} The eagle opens its beak. ||| {bas} {kartal} She kneels and snips the bandage, one layer at a time. ||| {bas} {kartal} She throws her arm up and the weight is gone.").split(" ||| ")
    assert "snips the bandage on the eagle's leg, one layer at a time." in son[1] and "She throws her arm up, and the eagle flies off it." in son[2]
    bas = "A man of thirty-eight, short black beard, wearing a rust brown leather jacket. An old harbour town has a stone archway."
    keci = "Second character: the goat, a small white goat with a black ear."
    film = f"{bas} {keci} The goat jumps onto a stack of crates. ||| {bas} {keci} It comes down for the leaf. He laughs."
    assert "The goat comes down for the leaf." in cizilir(film)
    bas = "An old man of seventy, white stubble, wearing a striped wool cloak. A caravan camp near Petra has kneeling camels on the left."
    kadin = "Second character: the stranger, a woman of forty, wearing a dusty green travelling cloak."
    film = f"{bas} {kadin} The stranger lifts her head. Her hands are blue with cold. ||| {bas} {kadin} The stranger unties a small bundle from its saddle."
    son = cizilir(film)
    assert "from the camel's saddle" in son and "blue with cold" not in son


def test_kurdelesinden_cekilen_anahtar_ve_sola_saga():
    bas = "A boy of fifteen, sandy hair, wearing a navy hoodie. A walled old town has a stone fountain."
    film = f"{bas} Key object: the key, a long iron key with a blue ribbon. The key slides under the door. ||| {bas} Key object: the key, a long iron key with a blue ribbon. He pulls it out by the ribbon, covered in dust. He turns it a little, left, right. Then he laughs."
    son = cizilir(film)
    assert "He pulls the key out by its ribbon, covered in dust." in son and " ." not in son


def test_yayi_geri_alan_torun_ve_kurdelesinden_tutulan_sapka():
    """254. tur: "gives it back to him" ulağı değil yayı tutan torunu gösterir; "has it by the green band", "He goes in", "It sinks" kareye bir şey söylemiyordu."""
    bas = "An old woman of eighty, white braids, wearing a dark red embroidered felt coat. A winter camp on the steppe in 1220 has a white felt tent on the left."
    ulak = "Second character: the messenger, a man of thirty, wearing a brown leather coat."
    torun = "Third character: the grandson, a boy of twelve, wearing a grey sheepskin coat."
    yay = "Key object: the bow, a short horn bow."
    film = (f"{bas} {ulak} {torun} {yay} The messenger drinks. The boy takes the bow down from the tent pole, and she takes it out of his hands. ||| "
            f"{bas} {ulak} {torun} {yay} She strings the bow. Then she gives it back to him and smiles. The messenger is already in the saddle.")
    assert "gives it back to the grandson and smiles" in cizilir(film)
    bas = "A boy of seventeen, black hair, wearing a yellow rain jacket. A medieval bridge crosses a green river."
    hala = "Second character: the aunt, a short woman of forty-five, wearing a blue oilskin coat."
    sapka = "Key object: the hat, a wide straw hat with a green band."
    film = f"{bas} {hala} {sapka} The hat floats in the river. He goes in. ||| {bas} {hala} {sapka} He has it by the green band. His aunt pulls the rope, and it goes tight as a bar."
    son = cizilir(film)
    assert "He wades into the river." in son and "He holds the hat by its green band." in son and "as a bar" not in son


def test_sarnica_inen_testi_ve_dizgi_harfi():
    """255. tur: testinin ipi tilkinin sanılıyor, soyulan baskı kâğıdı "metal harf" oluyor, "the white valley" yarım kalıyordu."""
    bas = "A man in his mid-twenties, short twists, wearing a white linen shirt. The desert citadel has an old cistern on the right."
    tilki, testi = "Second character: the fox, a small sand-coloured fox with huge ears.", "Key object: the jug, a round clay jug with a rope handle."
    film = f"{bas} {tilki} {testi} The fox runs from the cistern. ||| {bas} {tilki} {testi} The man lies flat at the edge of the cistern, lowering the jug on its rope into the dark. Two small eyes shine."
    assert "lowering the jug on a long rope into the dark" in cizilir(film)
    bas = "A boy of eleven, tangled brown hair, wearing a coarse brown linen shirt. The printing workshop in Mainz has a heavy wooden press."
    usta, harf = "Second character: the printer, a stern man of fifty-five, wearing a dark robe.", "Key object: the letter, a small metal letter shaped like a leaf."
    film = f"{bas} {usta} {harf} The boy lifts the metal letter. ||| {bas} {usta} {harf} The printer peels the sheet away, holding it up to the candle."
    assert "peels the sheet away" in cizilir(film)
    bas = "An old man of seventy-six, a long white beard, wearing a saffron cotton robe. The cliffside monastery in Ladakh has a low altar."
    boru = "Key object: the horn, a long copper horn with silver rings."
    film = f"{bas} {boru} He lifts the horn. ||| {bas} {boru} He draws a slow breath and blows, his cheeks swelling. ||| {bas} {boru} He blows the horn. A deep note rolls out over the white valley, shaking the lamps."
    son = cizilir(film)
    assert "blows into the horn, his cheeks swelling" in son and "toward the white valley." in son


HALEP = ["A girl of around ten, small, dark olive skin, large brown eyes, black hair in a thin braid, wearing a patched indigo cotton dress and bare feet. The copper market in Aleppo in 1740 has a row of hanging lamps on the left, a stone "
         "fountain in the middle, and a tall arched gate on the right. Second character: the coppersmith, a broad man of fifty, thick black beard, wearing a brown leather apron and a loose grey shirt. Key object: the cup, a dented copper cup with a "
         "bird engraved on its side. ", "The girl rubs the dented cup with sand, her knuckles black, until a small bird appears beneath the grime. The coppersmith looks up from his hammer and stops."]


def test_kabartma_kus_ve_sonda_taninan_baba():
    """Halep bakırcılar çarşısı (256. tur): kirin altından çıkan kuş bakırdaki oymadır; bakırcının tuttuğu "his father's hand" karedeki kör adamın elidir, tarifsiz dördüncü bir adam değil."""
    kor = "Third character: the blind man, a thin man of seventy, closed eyes, white beard, wearing a long faded green robe. "
    son = "The blind man presses the cup to his chest. The coppersmith kneels, taking his father's hand and laying it against his own wet cheek. His fingertips find the bird."
    film = " ||| ".join([HALEP[0] + HALEP[1], HALEP[0] + kor + son])
    metin = cizilir(film)
    assert "until the small engraved bird appears on the cup beneath the grime" in metin and "find the engraved bird on the cup" in metin
    assert "taking the blind man's hand and laying it" in metin and "father" not in metin and cizilir(metin) == metin
    # Babanın tarifi yazılıysa ya da kör adam bakırcıdan büyük değilse dokunulmaz
    assert "taking his father's hand" in cizilir(film.replace("a thin man of seventy", "a thin man of fifty-five"))
    assert "his father's watch" in cizilir(film.replace("taking his father's hand and laying it against his own wet cheek", "holding his father's watch"))


def test_cam_boncuk_sogan_ve_geri_konan_tabak():
    """Murano'da boncuk, deniz kıyısındaki lokanta, buzlu geçit, İskoçya'daki köprü (256. tur)."""
    bas = ("A woman in her mid-thirties, slender, fair skin, wearing a dark blue wool dress and a cream apron. The glass workshop on the island of Murano in 1510 has a glowing furnace on the left, a marble slab in the middle, and shelves on the right. "
           "Second character: the master, a bald man of sixty, grey moustache, wearing a loose white shirt. ")
    metin = cizilir(" ||| ".join([bas + "The woman spins a thin rod in the furnace, its tip swelling into a drop of molten blue. The master watches from the doorway.",
                                  bas + "She rolls the drop across the marble, pressing a white thread of glass into its heart with a tiny pair of tongs. The master steps closer."]))
    assert "a drop of molten blue glass." in metin and "a white thread of glass into its center with" in metin
    asci = "A man in his late fifties, heavyset, bald with a grey beard, wearing a navy chef's jacket and black trousers. The closed restaurant has stacked chairs on the left and a long steel counter in the middle. "
    metin = cizilir(" ||| ".join([asci + "He slices an onion into thin moons, the knife rocking beneath his steady palm.", asci + "He sets two plates on the counter, then takes one away, then puts it back. The door handle turns."]))
    assert "slices an onion into thin curved slices, the knife" in metin and "He sets two plates on the counter. The door" in metin
    dag = ("A woman in her late forties, dark brown skin, short silver hair, wearing a forest green parka and heavy grey boots. The frozen mountain pass has a leaning wooden signpost on the left and a narrow snowy trail in the middle. "
           "Second character: the teenager, a lanky boy of sixteen, curly black hair, wearing an orange ski jacket and brown boots. ")
    ikinci = "She loops the rope around the signpost, bracing one boot against the wood and hauling him up an arm's length at a time. His gloved hand slaps onto the trail."
    metin = cizilir(" ||| ".join([dag + "The teenager slips, his boots scraping the edge. The woman throws herself flat, catching his sleeve with both hands.", dag + ikinci]))
    assert "hauling the teenager up an arm's length at a time" in metin and "catching his sleeve" in metin and cizilir(metin) == metin
    kopekli = "Third character: the dog, a large white shepherd dog with one torn ear. "          # köpek "it" diye anılmıyorsa "him" o da olabilir
    assert "hauling him up" in cizilir(" ||| ".join([dag + kopekli + "The teenager slips, his boots scraping the edge. The dog barks at him.", dag + kopekli + ikinci + " The dog waits."]))
    kopru = ("An old man of around seventy, lean, pale weathered skin, wearing a worn navy wool coat and a flat cap. The signal house has a row of iron levers on the left and a wide window on the right. Second character: the granddaughter, a girl of nine, "
             "freckled, red braids, wearing a grey wool dress. Third character: the driver, a burly man of forty, wearing a black jacket and a red neckerchief. ")
    metin = cizilir(" ||| ".join([kopru + "The old man presses his forehead to the window. His granddaughter tugs his sleeve and points to the bridge. The driver waits.", kopru + "He runs along the track, swinging the lantern over his head. The driver waves."]))
    assert "tugs the old man's sleeve" in metin


def test_dissiz_tarak_film_makarasi_ve_son_anilanin_eli():
    """Müzik kutusu, körüklü makine, kâğıtçı, Timbuktu kütüphanesi, tramvay deposu (257. tur)."""
    usta = ("A man in his mid-forties, wiry, tan skin, wearing a maroon shirt and faded work jeans. The attic clock workshop has a wall of silent clocks on the left and a cluttered oak bench in the middle. "
            "Key object: the music box, a small walnut music box with a tiny dancer on top. ")
    metin = cizilir(" ||| ".join([usta + "He pries open the walnut music box. A broken tooth of the steel comb rolls into his palm.", usta + "He files a sliver of steel, then presses it into the gap with tweezers. His hand shakes once."]))
    assert "presses it into the gap in the music box with tweezers" in metin and cizilir(metin) == metin
    nine = ("A woman in her mid-seventies, petite, short white curls, wearing a lavender knitted cardigan. The sunlit conservatory has tall ferns on the left and a wicker table in the middle. "
            "Key object: the camera, an old folding camera with black leather bellows. ")
    metin = cizilir(" ||| ".join([nine + "She unfolds the old camera. She peers through the finder at the empty chair.", nine + "She threads the film onto the spool, her tongue caught between her teeth. The back clicks shut."]))
    assert "onto the spool of the camera" in metin and "The back of the camera clicks shut" in metin
    kitap = ("A woman of around fifty, deep brown skin, wearing a long ochre cotton dress. The mud-brick library has shelves of books on the left, a low wooden chest in the middle, and a carved door on the right. ")
    son, bilgin = "Second character: the son, a lanky boy of fourteen, shaved head, wearing a white cotton tunic. ", "Third character: the scholar, a thin man of sixty-five, white beard, wearing a pale blue robe. "
    metin = cizilir(" ||| ".join([kitap + son + bilgin + "They dig beneath the floor mat. The son drags the chest to the edge of the hole. The scholar clutches the last book to his chest.",
                                  kitap + son + "The woman covers his hand with hers, and together they lay the book on top. The son sits down on the mat, crossing his arms, daring anyone to ask."]))
    sonuncu = metin.split(" ||| ")[1]
    assert "covers the scholar's hand with hers" in sonuncu and "the scholar, a thin man" in sonuncu and "crossing his arms." in sonuncu and cizilir(metin) == metin
    depo = ("A woman in her mid-twenties, short black bob, wearing a red wool coat. The old tram depot has a rusted yellow tram on the left and rails set in cracked concrete in the middle. Second character: the brother, a tall man of thirty, wearing "
            "a green bomber jacket. Third character: the cat, a thin ginger cat. ")
    metin = cizilir(" ||| ".join([depo + "The cat slinks beneath the rusted tram. The brother drops onto his stomach.", depo + "The tram's lights flicker on, washing their faces in yellow. The cat leaps onto the driver's seat."]))
    assert "Inside the tram, the lights flicker on" in metin and "The cat slinks beneath the rusted tram." in metin


def test_guvercinin_kafesi_ekmek_kuregi_ve_sabun_kalibi():
    """Sabun atölyesi, deniz feneri, gece fırını, Mardin'de güvercin, su basan kent, And koşucusu, kağnı, Prag'da gökbilimci (258. tur)."""
    def iki(tarif, *sahneler):
        metin = cizilir(" ||| ".join(f"{tarif} {x}" for x in sahneler))
        assert cizilir(metin) == metin
        return metin.split(" ||| ")

    mardin = ("A man in his mid-forties, broad, black beard, wearing a mustard field jacket and dark green trousers. The old walled city of Mardin has honey-colored stone houses on the left and a steep paved stairway in the middle. "
              "Second character: the niece, a quick girl of thirteen, curly brown hair, wearing a red hooded sweater and jeans. Third character: the pigeon, a white pigeon with feathered feet. Key object: the birdcage, a round brass birdcage.")
    a, b = iki(mardin, "The niece races up the stairway, the cage door swinging open behind her. The pigeon bursts out and flaps over the rooftops.", "It lands on his wrist, its feathered feet gripping his sleeve. They walk down the steps, leaving the cage behind on the wall.")
    assert "up the stairway with the birdcage in her hand, its door swinging open." in a and "The pigeon lands on his wrist" in b and "leaving the birdcage behind on the wall" in b and "inside" not in b
    firin = "A woman in her early twenties, slim, hazel eyes, long black braid, wearing a white chef's jacket. The night bakery has a brick oven glowing on the left and a flour-dusted counter in the middle. Key object: the sourdough jar, a tall glass jar."
    a, b = iki(firin, "The starter bubbles up against the glass. She dips a spoon in and drops a bit into a bowl of water. It floats.", "She slides the peel under the loaf and draws it out of the oven. She tears off the heel, steam curling around her wrist.")
    assert "drops a small bit of the starter into a bowl of water. It floats on the water." in a and "the long flat wooden bread shovel under the loaf" in b and "tears off the crusty end of the loaf" in b
    sabun = "A woman in her late fifties, sturdy, grey-black hair, wearing a rust-orange linen shirt. The soap workshop has copper vats on the left and a long marble table in the middle. Key object: the soap stamp, a carved olive-wood stamp."
    a, b = iki(sabun, "She drags a wire through the hardened block.", "She lifts the bar to her nose, her eyes closing.")
    assert "the hardened block of soap" in a and "lifts the bar of soap to her nose" in b
    fener = "A man in his late sixties, thin, wispy white hair, wearing a navy wool vest over a striped shirt. The lighthouse lamp room has a giant glass lens in the middle and a narrow iron stair on the left. Key object: the lens cloth, a folded yellow chamois cloth."
    a, b = iki(fener, "He rubs in small circles, working his way up the prisms.", "The lens begins to turn, sweeping gold across his face.")
    assert "He rubs with the lens cloth in small circles" in a and "sweeping golden light across his face" in b


def test_balkon_korkulugu_quipu_ipleri_ve_sonen_mum():
    """Su basan kent, And Dağları'nda koşan çocuk, kağnı, Prag'da gözlemevi (258. tur)."""
    def iki(tarif, *sahneler):
        metin = cizilir(" ||| ".join(f"{tarif} {x}" for x in sahneler))
        assert cizilir(metin) == metin
        return metin.split(" ||| ")

    kent = ("A woman in her early thirties, athletic, auburn hair, wearing a teal rain jacket. The flooded old town has stone arches on the left and a submerged square in the middle. Second character: the baker, a heavy man of sixty, white mustache, wearing a white "
            "shirt and suspenders. Third character: the goat, a small black goat with a white forehead. Key object: the rowboat, a narrow green wooden rowboat.")
    a, b, c = iki(kent, "The woman rows between the arches. The baker waves from a balcony, the goat tucked under his arm.",
                  "She holds the boat steady as he lowers the goat to her by its collar. It kicks, then goes limp in her lap. He swings one leg over the railing.", "He drops into the stern. She pulls at the oars while he bails with a bread pan.")
    assert "lowers the goat to her in both hands" in b and "settles down quietly in her lap" in b and "over the railing of the balcony." in b and "scoops water out of the rowboat with a bread pan" in c
    kosucu = ("A boy of eleven, skinny, dark almond eyes, wearing a short cream wool tunic. A narrow stone road in the Andes in 1470 has a steep cliff wall on the left and a rope bridge in the middle. Second character: the old runner, a wiry man of sixty, grey braids, "
              "wearing a brown cotton tunic. Key object: the quipu, a bundle of knotted red and yellow cords.")
    a, b = iki(kosucu, "The boy waits at the door of the hut, his eyes fixed on the bend. The old runner staggers into view, blowing a shell trumpet, the knotted cords swinging from his neck.", "The boy raises the shell to his lips. He bends over, the cords still clutched against his chest.")
    assert "fixed on the bend in the road." in a and "the knotted cords of the quipu swinging" in a and "raises the shell trumpet to his lips" in b and "the cords of the quipu still clutched" in b
    prag = ("An elderly man of eighty, tall, long white beard, wearing a dark blue wool robe. An observatory tower in Prague in 1601 has a wall of star charts on the left and a large brass globe in the middle. Second character: the apprentice, a boy of fifteen, sandy hair, "
            "wearing a green wool doublet and grey hose. Third character: the sister, a woman of sixty-five, wearing a plum-colored gown.")
    a, b = iki(prag, "The apprentice steadies the globe. The old man slams his palm on the railing, and the candle behind him goes out.", "The sister relights it from her own lamp, shielding the flame with her hand.")
    assert "grey stockings" in a and "relights the candle from her own lamp" in b
    kagni = ("A woman of seventy-three, small and bent, wearing a white headscarf and a dark blue vest. A muddy road outside Ankara in 1921 has a line of bare poplars on the left and a wooden oxcart in the middle. Second character: the granddaughter, a girl of nine, two "
             "brown braids, wearing a grey coat. Third character: the soldier, a young man of twenty, wearing a khaki uniform with a bandaged hand. Key object: the blanket, a thick red and black woven blanket.")
    a, b = iki(kagni, "The old woman pulls the blanket from her own shoulders and spreads it over the crates. The granddaughter looks at her bare arms, then at the crates.", "He takes off his coat and lays it over the old woman. She pats his bandaged hand.")
    assert "looks at the old woman's bare arms" in a and "lays it around the shoulders of the old woman." in b


def test_kavanozun_boynu_oglak_ve_berberin_usturasi():
    """Çömlekçi, orkide serası, berber, Split'te anahtar, uçurumda oğlak, Nil kıyısında ressam, fiyortta gemi, Bursa'da ipek (259. tur)."""
    def film(tarif, *sahneler):
        metin = cizilir(" ||| ".join(f"{tarif} {x}" for x in sahneler))
        assert cizilir(metin) == metin
        return metin.split(" ||| ")

    comlek = ("A man in his fifties, lean, grey-flecked beard, wearing a faded indigo work shirt. The pottery yard has a smoking brick kiln on the left and a kick wheel under a tin roof in the middle. Key object: the water jar, a tall terracotta jar with a zigzag band around its neck.")
    a, b, c = film(comlek, "He slaps a lump of clay onto the wheel. A drop of sweat lands on the rim.", "He scratches a zigzag band around the neck with a broken comb.", "He breaks open the sealed kiln and reaches in with wrapped hands. He draws out the jar, still ticking with heat.")
    assert "on the rim of the wet clay." in a and "around the neck of the water jar with a broken comb" in b and "reaches into the kiln with both hands wrapped in thick cloth" in c and "still hot" in c
    sera = "A woman in her late twenties, tall, copper hair, wearing an olive green jumpsuit. The glass greenhouse has hanging orchids on the left and a long potting bench in the middle. Key object: the orchid, a wilted white orchid in a clear pot."
    a, b = film(sera, "She mists the orchid. Days pass in the slow drip of the pipe.", "She crouches until they are nose to nose, her breath stirring it. She bites her lip, grabs her phone, then puts it away again and just looks.")
    assert "Days pass" not in a and "until her nose almost touches it" in b and "phone" not in b
    berber = "An elderly man in his late seventies, short, thick glasses, wearing a grey cardigan and a checked shirt. The barbershop has a cracked mirror on the left and a red leather chair in the middle. Key object: the razor, a folding straight razor with a horn handle."
    a, b, c = film(berber, "He strops the razor on a leather belt, back and forth.", "He looks up at the door as the bell rings, and nobody comes in.", "He tips his head back and draws the blade up his throat in one long pull. He winks at himself in the glass.")
    assert "sharpens the razor on a hanging leather strap" in a and b.rstrip().endswith("as the bell rings.") and "shaves the white foam off his chin with the razor" in c and "throat" not in c and "himself in the mirror" in c
    yar = ("A woman in her late thirties, compact, short twists, wearing an orange climbing jacket. The cliff village has whitewashed stone houses on the left and a narrow paved lane in the middle. Second character: the boy, a small boy of eight, sun-bleached hair, wearing a blue "
           "striped shirt and shorts. Third character: the kid, a white baby goat with floppy ears. Key object: the rope, a thick yellow rope.")
    a, b = film(yar, "The kid bleats from a ledge below the lane. The boy leans over the wall.", "She zips it inside her jacket, its ears poking out under her chin. The boy hauls on the rope.")
    assert "The baby goat bleats" in a and "the baby goat, a white baby goat" in a and "the kid" not in (a + b).lower() and "zips the baby goat inside her jacket" in b


def test_ipegin_altindaki_cocuk_duvardaki_balikcil_ve_acilan_kapi():
    """Split'te kiler, Nil kıyısında ressam, fiyortta gemi, Bursa'da ipek (259. tur)."""
    def film(tarif, *sahneler):
        metin = cizilir(" ||| ".join(f"{tarif} {x}" for x in sahneler))
        assert cizilir(metin) == metin
        return metin.split(" ||| ")

    bursa = ("A woman of thirty, tall, dark hair under an embroidered scarf, wearing a green velvet caftan. A covered bazaar in Bursa in 1555 has stacked bolts of silk on the left and a low cushioned bench in the middle. Second character: the merchant, a stout man of fifty-five, "
             "black beard, wearing a striped robe. Third character: the son, a boy of seven, wearing a cream cotton shirt. Key object: the silk, a bolt of crimson silk with golden tulips.")
    a, b, c = film(bursa, "The merchant flings the bolt open across the bench. The son dives under it and disappears.", "A lump crawls along beneath the silk. The merchant pokes it with his measuring stick, and it giggles.",
                   "The merchant snips a strip from the end and ties it around the son's wrist. She counts three silver coins into his palm.")
    assert "The son crawls beneath the silk" in b and "and the son giggles." in b and "a strip from the end of the silk" in c and "into the merchant's palm" in c
    nil = ("A girl of nine, thin, short black hair, wearing a white linen dress. A workers' village beside the Nile in Egypt in 1250 BC has mud-brick houses on the left and a wide dusty lane in the middle. Second character: the father, a muscular man of thirty-five, wearing a white linen "
           "kilt. Key object: the paint box, a flat wooden box with six wells of color.")
    a, b, c = film(nil, "The girl tips the powder into an empty well of the paint box. A pinch of it stays on her nose.", "The girl kneels before a smooth white wall. They draw the curve of a heron's back together.", "The girl dots the eye of the heron and jumps back. The father stares at the wall.")
    assert "A pinch of the powder stays on her nose" in a and "the eye of the painted heron" in c
    split = "A man in his late twenties, tall, black curls, wearing a burgundy leather vest. The old town square in Split has pale stone columns on the left and a cellar stairway on the right. Second character: the dog, a shaggy brown dog. Key object: the key, a heavy iron key."
    a, b = film(split, "The dog digs at a loose slab.", "He jams the key into a rusted gate and throws his shoulder against it. It gives with a groan. The dog's eyes flash green in the dark.")
    assert "The gate swings open." in b and "The dog's eyes shine in the dark" in b
    fiyort = ("A man of sixty-eight, broad, thick grey beard, wearing a brown cloak. A fjord village in Norway in 980 has turf-roofed houses on the left and a half-built longship on wooden rollers in the middle. Second character: the grandson, a boy of twelve, white-blond hair, wearing a "
              "grey wool tunic. Key object: the axe, a short broadaxe with a notched handle.")
    a, b = film(fiyort, "The old man hews a plank with short strokes. He runs his palm along the edge and finds a knot. He hands the axe to the grandson and points at it.", "The grandson swings the axe.")
    assert "finds a knot in the wood" in a and "points at the knot in the wood" in a


def test_kizaktaki_fok_madencinin_yuzu_ve_sut_izi():
    """Doğum günü pastası, buharlı makine, Fez'de eşek, karlı limanda fok, Masai köyü, Galler'de maden (260. tur)."""
    def film(tarif, *sahneler):
        metin = cizilir(" ||| ".join(f"{tarif} {x}" for x in sahneler))
        assert cizilir(metin) == metin
        return metin.split(" ||| ")

    liman = ("A man in his fifties, gaunt, pale skin, wearing a long grey coat and a wool cap. The harbor town under snow has wooden warehouses on the left and a cobbled quay in the middle. Second character: the girl, a runaway of twelve, black bob, wearing a brown sweater. Third "
             "character: the seal, a grey seal pup with white spots. Key object: the sled, a low wooden sled with iron runners.")
    a, b = film(liman, "He sets his cap on the snow with a herring inside. The seal sniffs, then swallows it in one gulp. The girl lowers her arms, and together they roll it onto the sled.", "They run, the sled hissing over the cobbles, and stop at the edge of the quay.")
    assert "swallows the herring in one gulp" in a and "together they roll the seal onto the sled" in a and "the sled with the seal on it hissing over the cobbles" in b
    maden = ("A boy of thirteen, wiry, red hair, wearing a ragged brown shirt and grey trousers. A coal mine in Wales in 1842 has a timber-propped tunnel on the left and a pair of iron rails in the middle. Second character: the sister, a girl of seven, wearing a torn grey dress. Third "
             "character: the miner, a big man of forty, black mustache, wearing a flat cap and leather waistcoat.")
    a, b = film(maden, "A prop cracks. The boy throws himself over the sister. The miner runs toward them.", "A lantern pushes through the rubble, then an arm, then the miner's black face. He lifts the sister out. They sit on the grass outside, blinking, the three of them white-eyed in the sun.")
    assert "A timber roof prop cracks." in a and "The miner pushes through the rubble with a lit lantern in one hand, black soot on the face." in b and "They sit on the ground, blinking, the three of them squinting in the light." in b
    fez = ("A woman in her late twenties, lean, long dark ponytail, wearing a black windbreaker. The old quarter of Fez has high ochre walls on the left and a narrow cobbled alley in the middle. Second character: the tanner, a bearded man of fifty, wearing a stained brown smock. Third "
           "character: the donkey, a small grey donkey with two saddlebags. Key object: the map, a folded goatskin map.")
    a, b = film(fez, "The map slips out of her jacket. The tanner pulls at the halter.", "The donkey picks it up in its teeth. She tugs at one corner, and it tugs back. The tanner waves a carrot under its nose, and the jaw loosens.")
    assert "and the donkey pulls back." in b and "and its jaws open." in b
    masai = ("An old woman of eighty, tiny, white hair in thin braids, wearing a red checked cloth. A Maasai village in 1890 has a fence of thorn branches on the left and low mud huts in the middle. Second character: the granddaughter, a girl of five, wearing a brown hide dress. Key object: "
             "the calabash, a long-necked calabash decorated with cowrie shells.")
    a, b = film(masai, "Behind the thorn fence, a lion coughs, and both of them freeze.", "The grass closes, and nothing moves. The old woman pours milk from the calabash into two small bowls. They drink together, and a white line stays above the granddaughter's lip.")
    assert "both of them stand still." in a and "The tall grass is still." in b and "a white line of milk stays above" in b
    pasta = "A woman in her mid-thirties, curly black hair, wearing a coral sweater. The small kitchen has a humming fridge on the left and a round table in the middle. Key object: the cake, a lopsided chocolate cake with white icing."
    a, b = film(pasta, "She squeezes the icing bag. The tip clogs, and she bangs it against the counter.", "She carries the cake to the table. Pigeons explode from the roof outside the window.")
    assert "The tip of the icing bag clogs" in a and "Pigeons fly up from the roof" in b


def test_atilan_can_simidi_kosu_protezi_ve_kuyudan_cekilen_matara():
    def film(dunya, *sahneler):
        return [x.split(dunya)[-1] for x in cizilir(" ||| ".join(f"{dunya} {x}" for x in sahneler)).split(" ||| ")]
    kosu = "A man in his late thirties, athletic, shaved head, wearing a grey hooded sweatshirt and orange running shoes. The empty stadium has rows of blue seats on the left and a red running track in the middle. Key object: the blade, a curved black carbon running blade on his right leg."
    metin = cizilir(f"{kosu} He tightens the strap of the blade below his knee, pulling until the buckle bites. ||| {kosu} He explodes forward, the blade flexing and snapping under him. ||| {kosu} He leans into the bend and flies out of it, his mouth wide open.")
    assert "strap of the running blade below his knee, pulling the buckle tight." in metin and "He sprints forward, the running blade flexing" in metin and "leans into the bend and races out of it" in metin and "the running running" not in metin
    iskele = ("A man in his late twenties, lanky, shaggy brown hair, wearing an orange rescue jacket and yellow rubber boots. The stormy pier has a red lifeboat on its cradle on the left and slick wooden planks in the middle. Key object: the lifebuoy, a white lifebuoy with two red stripes.")
    a, b, c = film(iskele, "He tears the lifebuoy off its hook and wraps the line around his wrist.", "He hurls it, and the wind throws it back at his feet. He coils the line again, and waits.", "He throws once more, leaning out over the edge. The line goes taut. He hauls, hand over hand, until an orange life jacket breaks the surface.")
    assert "wraps the rope around his wrist" in a and "He hurls the lifebuoy, and the wind throws it back at his feet. He coils the rope again" in b
    assert "He throws the lifebuoy once more" in c and "The rope goes taut." in c and "until a person in an orange life jacket comes up out of the water." in c
    kale = ("A woman in her early forties, sinewy, grey-streaked dark braid, wearing a faded denim shirt and a wide leather belt. The abandoned desert fort has crumbling clay towers on the left and a sand-drifted courtyard in the middle. Second character: the pilot, a lean man of thirty-five, blond "
            "stubble, wearing a torn flight suit. Third character: the fox, a small desert fox with huge ears. Key object: the canteen, a dented metal canteen.")
    a, b, c = film(kale, "The pilot shakes the canteen upside down. The fox trots across the courtyard, stops, and looks back at them over its shoulder.", "She follows it, kicking sand away from a stone ring. She drops a pebble into the hole and counts on her fingers. Water answers from below.", "She lowers the canteen on her belt, and it comes up dripping. The pilot drinks and passes it back.")
    assert "She follows the fox, kicking sand" in b and "Dark water glints far below in the hole." in b and "She pulls the dripping canteen up out of the hole on the end of her belt." in c
    venedik = ("A man in his early sixties, barrel-chested, white ponytail, wearing a navy striped sweater and deck shoes. The Venetian side canal has peeling pink walls on the left and a small stone bridge in the middle. Second character: the violinist, a pale woman of twenty-four, short black hair, "
               "wearing a long white dress. Third character: the cat, a one-eyed orange cat. Key object: the gondola, a long black gondola with a silver prow.")
    a, b = film(venedik, "The violinist runs down the mossy steps and jumps into the gondola.", "He raises the oar again on the far side, grinning. She opens the case and lifts out a bundle of letters instead of a violin. The cat sits on them, and no one moves it.")
    assert "He raises the oar again in the gondola on the far side" in b and "lifts out a bundle of letters." in b and "The cat sits on them." in b
    varsova = ("A girl of twelve, slight, two blonde braids, wearing a grey wool coat and lace-up boots. A bombed street in Warsaw in 1945 has a wall of broken brick on the left and a path cleared through rubble in the middle. Second character: the grandfather, a stooped man of seventy, grey mustache, "
               "wearing a patched black coat. Key object: the piano, an upright piano with a cracked side.")
    a, b = film(varsova, "The girl climbs over the bricks and uncovers a row of white keys. The grandfather drops his shovel.", "They push down the black street, the grandfather holding the lamp high. At the gate the two of them stand black against a red glow.")
    assert "uncovers a row of white keys of the piano." in a and "They hurry down the black street" in b and "stand dark against a red glow" in b


def test_el_rendesi_kayigin_burnu_ve_kahramanin_avucu():
    def film(dunya, *sahneler):
        return [x.split(dunya)[-1] for x in cizilir(" ||| ".join(f"{dunya} {x}" for x in sahneler)).split(" ||| ")]
    kayik = "A man in his late fifties, broad shoulders, short gray beard, wearing a rust orange knitted sweater and heavy brown work boots. A narrow boatyard shed with a half-finished rowing boat on trestles in the middle and hand tools hanging on the left wall. Key object: the plane, an old wooden hand plane with a worn handle."
    metin = cizilir(f"{kayik} He pushes the wooden plane along the curved plank. ||| {kayik} He runs his palm along the hull while the plane rests under his other hand. Seagulls cry somewhere beyond the open door. ||| {kayik} He kneels beside the finished bow, pressing his forehead against the smooth wood.")
    assert "pushes the wooden hand plane along" in metin and "while the hand plane rests" in metin and "Seagulls" not in metin and "beside the finished bow of the boat, pressing" in metin and "hand hand" not in metin
    kase = "A woman in her mid-forties, slim build, black hair in a loose bun, wearing a mustard yellow linen shirt and brown leather clogs. A small pottery workshop with shelves of drying bowls on the left. Key object: the bowl, a wide stoneware bowl with a thin crack."
    a, b = film(kase, "She lifts the bowl to the light.", "She brushes golden lacquer into the crack with a fine brush. A drop of gold gathers at the tip and trembles.")
    assert "gathers at the tip of the brush and trembles" in b
    koy = ("An elderly woman in her early seventies, small and wiry, white hair covered by a dark gray wool headscarf, wearing a long brown wool dress. A snowy village square in Normandy in 1066 has timber houses on the left and a wooden well in the middle. Second character: the young knight, a man of about "
           "twenty with short blond hair, wearing a chain mail shirt and a muddy red cloak. Third character: the child, a little girl of five with tangled brown hair, wearing a rough gray wool dress.")
    a, b = film(koy, "She stands in the church doorway, blocking the young knight's path. The child peeks out from behind her skirts.", "The knight kneels at the well, drinking from her cupped hands as the child drapes the cloak around his shoulders.")
    assert "drinking from the elderly woman's cupped hands as the child" in b
    han = ("A man in his early forties, stocky build, shaved head, wearing a bright red wool vest and leather ankle boots. An old caravanserai courtyard has stone arches on the left and a massive wooden gate on the right.")
    assert "Thick sand blows through the air." in film(han, "He ties a rope. The sandstorm howls through the narrowing gap.", "He sits down.")[0]


def test_avuctaki_tahta_at_pisen_ekmek_ve_basa_dokulen_kova():
    def film(dunya, *sahneler):
        return [x.split(dunya)[-1] for x in cizilir(" ||| ".join(f"{dunya} {x}" for x in sahneler)).split(" ||| ")]
    truva = ("A girl of about twelve, slight build, long dark braid, wearing a plain cream linen dress. The harbor wall of Troy has massive stone ramparts on the left and a wooden gate in the middle. Second character: the old guard, a stooped man in his late sixties with a gray beard, wearing a "
             "leather breastplate. Third character: the brother, a boy of six with curly hair, wearing a short brown tunic.")
    at = "Key object: the wooden horse figure, a small carved wooden horse that fits in one palm."
    a, b = cizilir(f"{truva} She points at the enormous wooden horse beyond the open gate, while her little brother hides behind her shawl, clutching the small carved horse. ||| {truva} {at} She presses her ear against the giant wooden leg as the old guard lifts his spear. Inside the belly something metallic clinks. "
                   "The boy drops his little horse in the sand.").split(" ||| ")
    assert "at the enormous wooden horse beyond" in a and "clutching the small wooden horse figure." in a and "Key object: the wooden horse figure" in a
    assert "against the leg of the giant wooden horse as" in b and "clinks" not in b and "drops his small wooden horse figure in the sand" in b
    roma = ("An old man in his late seventies, short, bald head, wearing a coarse gray tunic and worn sandals. The crowded streets of Rome in 64 AD have tall wooden houses on the left and a stone fountain in the middle. Key object: the bucket, a wooden bucket with an iron handle.")
    assert "plunges the bucket into the fountain and pours the water from it over his own head, drenching his cloak" in film(roma, "He plunges the bucket into the fountain and heaves it over his own head, drenching his cloak.", "He sits down.")[0]
    firin = "A man in his mid-thirties, sturdy build, trimmed mustache, wearing a deep teal apron over a white shirt and black shoes. A small old bakery kitchen has a stone oven on the left and a flour-covered wooden table in the middle. Key object: the dough, a round loaf of raw dough with a heart scored into its top."
    metin = cizilir(f"{firin} He folds the soft dough over itself on the floured table. ||| {firin} He wraps the golden loaf in a white cloth, steam curling up over his face.")
    assert "wraps the golden loaf in a white cloth" in metin and "raw dough" in metin.split(" ||| ")[0] and "raw dough" not in metin.split(" ||| ")[1] and "~" not in metin
    usta = ("A boy of ten, thin build, brown hair cut in a bowl shape, wearing a patched dark green wool tunic. The workshop of Johannes Gutenberg in Mainz in 1450 has a large wooden printing press on the left and racks of metal letters in the middle. Second character: the monk, an old man with a shaved crown, "
            "wearing a brown wool habit. Key object: the letter, a tiny metal letter block.")
    a, b = film(usta, "He slots the last letter into the wooden frame. Ink gleams on the rows of metal letters.", "The monk reads the first line aloud, his hands clasped tightly.")
    assert "slots the last metal letter block into the wooden frame" in a and "reads the first line aloud" in b
    assert "Dust flies up from under their feet." in cizilir(f"{roma} He runs. Dust explodes from under their feet. ||| {roma} He sits down.")


def test_saatin_ibresi_insan_eli_degildir_ve_instead_asil_isi_silmez():
    def film(dunya, *sahneler):
        return [x.split(dunya)[-1] for x in cizilir(" ||| ".join(f"{dunya} {x}" for x in sahneler)).split(" ||| ")]
    saat = "A man in his early seventies, slender, thin white hair, wearing a moss green cardigan and brown slippers. A quiet living room has a tall grandfather clock on the left and an armchair in the middle."
    tarif = "Key object: the clock hand, a slender black iron clock hand."
    metin = cizilir(f"{saat} He stands in front of the open clock, holding the slender black hand between his thumb and forefinger. ||| {saat} He nudges the pendulum with one fingertip. The black hand twitches forward. ||| {saat} {tarif} He sinks into the armchair, one hand on the clock hand.")
    a, b, _ = metin.split(" ||| ")
    assert "holding the slender black clock hand between" in a and tarif in a and "The black clock hand twitches forward" in b and "clock clock" not in metin
    carsi = ("A woman in her early fifties, broad-shouldered, short curly hair, wearing a cobalt blue coat and black leather boots. A narrow market alley has hanging copper lamps on the left and a carved wooden door on the right. Second character: the pickpocket, a wiry teenage boy with shaved sides, wearing a torn "
             "red hoodie and sneakers.")
    a, b = film(carsi, "She closes in on the pickpocket with both palms raised.", "She fastens the necklace around her own neck with trembling fingers, and instead of shouting she presses a warm flatbread into the pickpocket's hands.")
    assert "with trembling fingers, and she presses a warm flatbread into the pickpocket's hands." in b
    koy = "A girl of nine, small build, tan skin, black hair in a single braid, wearing a deep blue cotton dress and brown leather slippers. A mountain village in Anatolia in 1919 has mud-brick houses on the left and a stone fountain in the middle. Key object: the shell, a heavy brass artillery shell."
    assert "with the brass artillery shell cradled" in film(koy, "She staggers along the road with the brass shell cradled against her chest.", "She sits down.")[0]


def test_tersane_ustasi_boru_sesi_ve_kemanin_koprusu():
    """265. tur: Osmanlı tersanesi, Anadolu'da boru çalan nine, buzdaki koç ve kemancı."""
    def c(dunya, *s):
        return cizilir(" ||| ".join(f"{dunya} {x}" for x in s)).split(" ||| ")
    usta = c("A man in his late fifties, lean, wearing a long dark red caftan, a white turban, and soft yellow leather boots. An Ottoman shipyard in 1555, stacks of oak planks in the middle. Second character: the apprentice, a boy of thirteen with a shaved head, "
             "wearing a brown vest.", "The master shipwright runs his palm along a curved oak rib, as the apprentice holds a lamp close to the wood. Mallets knock somewhere behind them.", "The apprentice packs hemp into the seam. The master nods.")
    assert "The man runs his palm along" in usta[0] and "shipwright" not in usta[0] and "Mallets" not in usta[0] and "The man nods" in usta[1]
    nine = c("A woman in her late seventies, thin, wearing a long ochre wool dress and a brown shawl. A mountain village terrace with a stone watchtower on the left.", "She lifts the horn to her lips and blows. The blast rolls down the valley.", "She sits down. Crows burst from the battlements.")
    assert "blast" not in nine[0] and "Crows fly up from the battlements" in nine[1]
    buz = c("A man in his mid-forties, stocky, wearing a mustard yellow parka. A frozen river valley with a cluster of snow-covered pines on the right.", "He crawls across the cracking ice on his stomach, reaching for the ram whose hind legs have broken through. "
            "They collapse in a tangle of limbs.", "He tumbles down the bank in a heap of arms and legs. Droplets scatter across the lens of the lantern.")
    assert "hind legs have sunk through it" in buz[0] and "They collapse side by side." in buz[0] and "He tumbles down the bank." in buz[1] and "the glass of the lantern" in buz[1]
    keman = c("A woman in her late sixties, slender, wearing a sage green cardigan. A small violin repair shop with a scarred workbench in the middle. Key object: the violin, an old amber-colored violin with a worn chin rest.",
              "She slides the bridge under the slack strings, until the thin maple bridge stands straight.", "She tucks the violin under her chin.")
    assert "slides the violin's small wooden bridge under the slack strings, until the bridge stands straight" in keman[0]
    kopru = c("A woman in her late sixties, slender, wearing a sage green cardigan. A river with a stone bridge on the left. Key object: the violin, an old amber-colored violin.", "She plays the violin on the bridge.", "She bows. The bridge is empty.")
    assert "small wooden bridge" not in " ".join(kopru)
    for x in (usta, nine, buz, keman):
        assert cizilir(" ||| ".join(x)) == " ||| ".join(x)


def test_tersane_saatci_ve_tas_ocagi_sozleri():
    """268. tur: Haliç 1453, kağnı 1915, saatçi, fırın, Nil taş ocağı."""
    def c(dunya, *s):
        return cizilir(" ||| ".join(f"{dunya} {x}" for x in s)).split(" ||| ")
    halic = c("A boy of thirteen, wiry, wearing a brown linen tunic. A shipyard with a greased slipway in the middle. Second character: the captain, a broad man of fifty wearing a crimson kaftan.",
              "He smears tallow over the logs. The captain's shout is lost in the creak of timber.", "He pulls the captain back from the rope. For a heartbeat the ship hangs on nothing.",
              "He stands beside the captain on the hill, both of them black with tallow. The captain is lost in the crowd.")
    assert "shout" not in halic[0] and "nothing" not in halic[1] and "He pulls the captain back from the rope." in halic[1]
    assert "both of them streaked with dark tallow" in halic[2] and "The captain is lost in the crowd." in halic[2]
    kopru = c("A woman in her sixties, thin, wearing a blue wool dress. A snowbound mountain road with a stone bridge in the middle.", "She walks off the far end of the bridge. A bugle sounds thinly from the valley.", "She raises a bugle. The bugle sounds.")
    assert "She walks onto the road at the far end of the bridge." in kopru[0] and "bugle" not in kopru[0] and "The bugle sounds." in kopru[1]
    saat = c("A man in his fifties, lean, wearing a gray wool vest. A clock repair shop with a bench in the middle. Key object: the watch, a gold pocket watch with an engraved swallow on its lid.",
             "He bends over the watch. A single gear glints, one tooth missing.", "He winds the crown three turns and lets go. He closes the lid over the swallow. He smiles, one tooth missing.")
    assert "A single gear glints, a small gap in its toothed edge." in saat[0] and "He smiles, one tooth missing." in saat[1]
    assert "He winds the small winding knob on the side of the watch three turns" in saat[1] and "over the engraved swallow on the watch" in saat[1]
    tas = c("A man in his late twenties, strong build, wearing a white linen kilt. A stone quarry beside a river with a flat boat on the right.", "He chalks a smaller statue inside the broken half of the stone.", "He scratches his head. The crust sings as it cools.")
    assert "He draws the white chalk outline of a smaller statue on the broken half of the stone." in tas[0] and "He scratches his head. The crust crackles as it cools." in tas[1]
    for x in (halic, kopru, saat, tas):
        assert cizilir(" ||| ".join(x)) == " ||| ".join(x)


def test_yavru_hayvan_turuyle_anilir_annesi_insan_sanilmaz():
    """267. tur: nehir deltası (su aygırı yavrusu), çiftlik, Benin dökümcüsü, ciltçi, çarşının damı."""
    def c(dunya, *s):
        return cizilir(" ||| ".join(f"{dunya} {x}" for x in s)).split(" ||| ")
    delta = c("A boy of twelve in a faded red shirt. A dry river delta with a mud bank on the left. Second character: the hippo calf, a baby hippopotamus with pink ears.",
              "He splashes water onto the calf. The calf's ears flick.", "The calf slips into the channel beside its enormous mother. The ripples reach the hull.")
    assert "onto the hippo calf. The hippo calf's ears flick." in delta[0] and "The hippo calf slips into the channel beside its enormous hippo mother" in delta[1]
    ciftlik = c("A farmer in a red shirt. A small farm with a fence on the right. Second character: the calf, a brown calf with a white face.", "The farmer pats the calf.", "The calf drinks beside its mother. The calf of his leg aches.")
    assert "pats the calf." in ciftlik[0] and "The calf drinks beside its cow mother. The calf of his leg aches." in ciftlik[1]
    tunc = c("A woman of thirty in a red dress. A foundry with a clay furnace on the left. Key object: the head, a bronze head of a queen with a tall collar.",
             "She polishes the head. Her head hurts.", "The head stands on the table, and she turns the head of the nail.")
    assert "Key object: the bronze head, a bronze head of a queen" in tunc[0] and "She polishes the bronze head. Her head hurts." in tunc[0]
    assert "The bronze head stands on the table, and she turns the head of the nail." in tunc[1]
    cilt = c("A woman of sixty in a gray cardigan. A bookbinder's workshop with an oak bench in the middle.", "She loosens the spine with a thin bone folder, easing it up a hair at a time.",
             "She walks out with the music box tucked under her arm like a loaf of bread, and smiles. The call of a street vendor drifts up. She cuts a loaf of bread.")
    assert "with a thin flat bone tool, easing it up little by little." in cilt[0]
    assert "tucked under her arm, and smiles." in cilt[1] and "vendor" not in cilt[1] and "She cuts a loaf of bread." in cilt[1]
    for x in (delta, ciftlik, tunc, cilt):
        assert cizilir(" ||| ".join(x)) == " ||| ".join(x)


def test_piyano_cekici_bandana_ve_icerideki_cocuk():
    """266. tur: piyano ustası, kanyon demiryolu, Sahra kervanı, katedral şantiyesi."""
    def c(dunya, *s):
        return cizilir(" ||| ".join(f"{dunya} {x}" for x in s)).split(" ||| ")
    piyano = c("A man in his late forties, broad, wearing a charcoal sweater and a canvas apron. A cluttered piano workshop with a workbench in the middle. Key object: the hammer, a small wooden piano hammer with a worn felt head.",
               "He lifts the tiny hammer out with a pair of tweezers, and presses his thumb into the softened head.", "He slots the hammer back between its neighbors, and smiles.")
    assert "He lifts the tiny piano hammer out" in piyano[0] and "into the softened felt head of the piano hammer" in piyano[0]
    assert "He slots the piano hammer back between the other hammers" in piyano[1]
    col = c("A woman in her thirties, tall, wearing a white linen robe. A camel camp at the edge of the desert with a low tent in the middle.", "She walks ahead through the sand. The sun is a pale coin.",
            "She taps the wooden peg home. A child coughs inside. Pebbles tumble into the void. The city lights blur behind her.")
    assert "The sun is pale and round in the sky." in col[0] and "She taps the wooden peg into place." in col[1] and "child" not in col[1]
    assert "Pebbles tumble into the depths far below." in col[1] and "The city lights glow behind her." in col[1]
    evi = c("A boy of ten, small, wearing a red coat. A snowy village street with a lamp on the left.", "He drives the sheep home. He runs home.", "A child laughs beside him.")
    assert "He drives the sheep home." in evi[0] and "A child laughs beside him." in evi[1]
    for x in (piyano, col):
        assert cizilir(" ||| ".join(x)) == " ||| ".join(x)
