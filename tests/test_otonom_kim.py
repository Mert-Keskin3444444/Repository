"""Adıyla değil görünüşüyle anılan kişi kendi adını alır (video/otonom_kim.py)."""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "video"))

from otonom_denetci import sahne_sorulari  # noqa: E402
from otonom_kim import _yasi_kac, kadraji_say, onarimi_biten, once_gelen, tam_adi, tarifiyle_anilan  # noqa: E402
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
