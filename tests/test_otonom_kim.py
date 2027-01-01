"""Adıyla değil görünüşüyle anılan kişi kendi adını alır (video/otonom_kim.py)."""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "video"))

from otonom_denetci import sahne_sorulari  # noqa: E402
from otonom_kim import _yasi_kac, tarifiyle_anilan  # noqa: E402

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
