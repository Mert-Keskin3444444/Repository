"""Önceki sahnede giyilen şapka, mont ve ayakkabı karenin metninde ve denetçinin sorularında (otonom_giyilen'in yazdığı "The guard wears the steel helmet.")."""
import re
import sys
from pathlib import Path

import pytest

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / "video")]
import otonom_denetci as d  # noqa: E402
import otonom_kareler as k  # noqa: E402
import otonom_netlik as netlik  # noqa: E402

BEKCI = "A guard, a man in his 50s, grey mustache, wearing black boots, a blue uniform and a red cap. A palace gate."
MUSTERI = "the customer, a woman in her 20s, long black hair, wearing plain black leather boots, a red coat."
COCUK = "A boy of eight, thin, barefoot, wearing a torn shirt and brown shorts. A dusty street."


@pytest.mark.parametrize("olay, kalan", [
    ("The guard wears the steel helmet. He runs.", "wearing black boots, a blue uniform."), ("He puts on a black hat.", "wearing black boots, a blue uniform."), ("He puts on his cap.", "a blue uniform and a red cap."),
    ("He puts on his boots.", "wearing black boots, a blue uniform and a red cap."), ("He waves.", "a blue uniform and a red cap.")])
def test_yenisini_giyenin_eskisi_tariften_duser(olay, kalan):
    """Bekçinin hem kırmızı kasketi hem kaskı isteniyordu (1 Ocak)."""
    bas, ozel, _ = k.cikani_yaz(BEKCI, f"{olay} Wide full-body shot.")
    assert kalan in bas and bas.endswith("A palace gate.") and ozel == f"{olay} Wide full-body shot."


def test_yeni_ayakkabi_giyen_ne_eski_botla_ne_yalinayak_yazilir():
    assert "boots" not in k.cikani_yaz(BEKCI, "The customer wears the red dancing shoes. Wide full-body shot.", MUSTERI)[2]
    assert "black boots" in k.cikani_yaz(BEKCI, "The customer wears the red dancing shoes. Wide full-body shot.", MUSTERI)[0]
    bas = k.cikani_yaz(COCUK, "The boy wears the new white sneakers. He runs. Wide full-body shot.")[0]
    assert "barefoot" not in bas and "wearing a torn shirt and brown shorts" in bas


def _giysi(olay: str, ikinci: str = "", nesne: str = "") -> list[str]:
    return [x[1] for x in d.sahne_sorulari(BEKCI, f"{olay} Waist-up shot, eye-level.", ikinci, nesne, "Film look.") if x[0] in ("gorunum", "nesne")]


def test_giyilen_sapka_ve_mont_sorulur_altta_kalan_sorulmaz():
    sorular = _giysi("The guard opens the door for the customer. The customer wears the wide black hat and the glossy orange raincoat.", MUSTERI)
    assert "Is the woman wearing a black hat?" in sorular and "Is the woman wearing an orange raincoat?" in sorular and "Is the woman wearing a red coat?" not in sorular
    assert "Is the man wearing a red cap?" in sorular


def test_kask_takanin_eski_kasketi_sorulmaz_ana_esya_iki_kez_sorulmaz():
    assert _giysi("He runs. The guard wears the steel helmet.") == ["Is the man wearing a blue uniform?", "Is the man wearing a helmet?"]
    assert not any("wearing" in x and "helmet" in x for x in _giysi("He runs. The guard wears the glossy red motorcycle helmet.", "", "the helmet, a glossy red motorcycle helmet."))


def _film(bas: str, *isler: str) -> str:
    return " ||| ".join(f"{bas} {x} Wide shot, eye-level." for x in isler)


@pytest.mark.parametrize("bas, ilk, sonra, beklenen", [
    ("A surfer, a young man, wearing blue board shorts. A wide beach.", "Key object: the surfboard, a yellow surfboard. He runs into the sea with the surfboard.", "He rides inside the curling wave.",
     "Key object: the surfboard, a yellow surfboard. He rides inside the curling wave on the surfboard."),
    ("A fisherman, a man of 60, wearing a blue sweater. A lake.", "Key object: the kayak, a long yellow kayak. He patches a hole in the kayak.", "He covers the hole with a cloth.", "He covers the hole in the kayak with a cloth."),
    ("A glass artist, a woman in her 40s, wearing a denim apron. A studio.", "Key object: the lamp, a stained glass lamp. A crack runs through the lamp.", "She fills the crack with gold.", "She fills the crack in the lamp with gold."),
    ("A detective, a woman in her 40s, wearing a beige coat. A street.", "Key object: the umbrella, a broken black umbrella. She picks up the umbrella.", "She finds a key hidden in the handle.",
     "Key object: the umbrella, a broken black umbrella. She finds a key hidden in the handle of the umbrella."),
    ("A violinist, an old man, wearing a black tuxedo. A hall.", "Key object: the violin, an old brown violin. He plays the violin.", "A string snaps and he keeps playing.", "A string of the violin snaps and he keeps playing."),
    ("A robot, a small rusty robot. A greenhouse.", "Second character: the child, a girl of five, wearing a blue dress. Key object: the seedling, a tiny green seedling. The robot waters the seedling.", "They plant it under the rain.",
     "They plant the seedling under the rain."),
])
def test_adi_gecmeyen_esya_sahneye_yazilir(bas, ilk, sonra, beklenen):
    """Uydurma filmler, 1 Ocak: sörfçü tahtasız, çatlak lambasız, kulp şemsiyesiz çiziliyordu."""
    son = netlik.anilmayan_esya(_film(bas, ilk, sonra)).split(" ||| ")[1]
    assert beklenen in son and "Key object: the " in son


@pytest.mark.parametrize("bas, ilk, sonra", [
    ("A girl, a girl of nine, wearing a red coat. A snowy hill.", "Key object: the sled, an old sled. She pulls the sled up.", "She races her brother on foot."),
    ("A boy, a boy of ten, wearing jeans. A street.", "Key object: the bike, a red bike. He fixes the bike.", "He rides away on a horse."),
    ("A boy, a boy of ten, wearing jeans. A street.", "Key object: the bike, a red bike. He fixes the bike.", "Elsewhere, a harbor. He rides along the pier."),
    ("A boy, a boy of ten, wearing jeans. A yard.", "Second character: the dog, a brown dog. Key object: the ball, a red ball. He throws the ball.", "He hugs it tightly."),           # köpeğe sarılıyor
    ("A detective, a woman in her 40s, wearing a beige coat. A street.", "Key object: the letter, a folded letter. She reads the letter.", "She turns the handle of a red door."),
    ("A boy, a boy of ten, wearing jeans. A street.", "Key object: the bike, a red bike. He fixes the bike.", "The wolf races down the hill."),
])
def test_baska_seye_binen_ya_da_hayvani_tutan_sahneye_esya_eklenmez(bas, ilk, sonra):
    film = _film(bas, ilk, sonra)
    assert netlik.anilmayan_esya(film) == film


def test_takim_deneyenin_uniformasi_tarifinden_duser():
    """"The soldier tries on the suit" (1 Ocak): üniforma ile takım üst üste isteniyordu."""
    terzi, asker = "A tailor, an old man of 80, wearing a grey vest.", "the soldier, a young man in his 20s, shaved head, wearing plain brown leather boots, a green army uniform."
    assert k.yeni_kilik(asker, terzi, "The soldier tries on the suit in front of a mirror.") == "the soldier, a young man in his 20s, shaved head, wearing plain brown leather boots and the suit."
    assert k.yeni_kilik(terzi, asker, "The soldier tries on the suit in front of a mirror.") == terzi
    for ayni in ("The soldier pins a medal on the suit.", "The soldier stands in his green uniform.", "He cuts the cloth for the suit.", "The soldier points at a hole in the suit."):
        assert k.yeni_kilik(asker, terzi, ayni) == asker
    gelin = "A bride, a woman of 25, wearing plain white sneakers, blue jeans and a grey hoodie."
    assert k.yeni_kilik(gelin, "", "She twirls in the wedding dress.") == "A bride, a woman of 25, wearing plain white sneakers and the wedding dress."


def test_mirrors_sozu_ayna_sayilmaz():
    dansci, rakip = "A dancer, a woman in her 20s, blonde bun, wearing a white tutu.", "the rival, a woman in her 20s, black bun, wearing a black tutu."
    olay = netlik.aynilayan("The rival steps out of the dark and mirrors her moves.")
    assert olay == "The rival steps out of the dark and makes the same moves as her."
    sorular = d.sahne_sorulari(dansci, olay, rakip, "", "", "")
    assert ("kisi" in {t for t, _, _ in sorular}) and any("black tutu" in str(s) for _, s, _ in sorular)
    assert netlik.aynilayan("She looks into the mirror and smiles.") == "She looks into the mirror and smiles."


def test_kaykayla_inen_sahnede_kaykay_sorulur():
    kiz = "A skater, a girl of fourteen, wearing a black hoodie."
    assert any(t == "nesne" for t, _, _ in d.sahne_sorulari(kiz, "She drops into the bowl on the skateboard.", "", "the skateboard, a worn skateboard.", "", ""))
    assert not any(t == "nesne" for t, _, _ in d.sahne_sorulari(kiz, "The skateboard drops into the river.", "", "the skateboard, a worn skateboard.", "", ""))


def test_salondaki_tirmanici_ve_karda_smokinli():
    tirmanan = netlik.ayakkabili("A climber, a boy of sixteen, wearing a blue t-shirt and grey shorts. An indoor climbing hall. He grabs a hold.")
    assert "wearing snug black climbing shoes, a blue t-shirt" in tirmanan
    assert "wearing plain black leather boots, a black tuxedo" in netlik.ayakkabili("A violinist, an old man, wearing a black tuxedo. A hall with snow falling inside. He plays.")
    assert "leather" in netlik.ayakkabili("A boy, a boy of eight, wearing a blue shirt and brown trousers. A pier. The seal steals the bucket and swims away with it.")


def test_fotograf_gosteren_yan_kisi_sahnededir():
    """"She shows him a photo of a young man" (1 Ocak): yaşlı kadın tarifsiz kalıyor, garson tek başına çiziliyordu."""
    bas = "A barista, a young man of nineteen, wearing a green apron and black jeans. A coffee shop."
    film = [f"{bas} Second character: the old woman, a woman in her 80s, wearing a pink coat. He sets the cup in front of the old woman. Wide shot.", f"{bas} She shows him an old photo of a young man. Wide shot."]
    assert "pink coat" in k.ikinci_ayir(film)[1][1]


def test_yalniz_son_sahnede_yalinayak_dans_eden():
    """"They dance barefoot in the mud" (1 Ocak): baba ile kızın ayağı öteki sahnelerde hiç yazılmıyordu."""
    bas = "A farmer, a man in his 40s, wearing a straw hat, a checked shirt and blue jeans. A dry field."
    film = netlik.ayakkabili(_film(bas, "He looks at the sky.", "He dances barefoot in the mud."))
    assert film.count("leather shoes") + film.count("leather boots") == 2
    tarif = film.split(". A dry")[0] + ". A dry field."
    assert k.cikani_yaz(tarif, "He dances barefoot in the mud.")[0].startswith("A farmer, a man in his 40s, barefoot, wearing a straw hat")
    assert "leather" not in netlik.ayakkabili(_film(bas, "He walks barefoot to the well.", "He dances barefoot in the mud."))


@pytest.mark.parametrize("bas, olay, soz", [
    ("A swordsmith, a man in his 50s, wearing a white headband and a dark blue kimono. A forge.", "He hammers the blade.", "wearing woven straw sandals, a white headband"),
    ("A hiker, a man in his 30s, wearing an orange jacket and black trousers. A pine forest.", "He walks.", "leather boots, an orange jacket"),
    ("A snowboarder, a woman in her 20s, wearing a pink ski jacket and white ski pants. A snowy mountain.", "She straps the board to her boots.", "wearing black ski boots, a pink ski jacket")])
def test_ayakkabi_ise_uyar(bas, olay, soz):
    assert soz in netlik.ayakkabili(f"{bas} {olay}")


def test_ayni_cinsten_iki_kiside_zamir_otekini_gosterir():
    """"She kneels and wraps a blanket around her legs" (1 Ocak): tekerlekli sandalyedeki nine sahnede yoktu."""
    hemsire, nine = "A nurse, a woman in her 20s, wearing light blue scrubs. A corridor.", "the grandmother, a woman in her 80s, wearing a white gown."
    usta, cirak = "A baker, a man in his 50s, wearing a white apron. A bakery.", "the apprentice, a young man of twenty, wearing a grey shirt."

    def sahnede(bas, yan, olay):
        return bool(k.ikinci_ayir([f"{bas} Second character: {yan} The {k._ad(yan)} sits by the window. Wide shot.", f"{bas} {olay} Wide shot."])[1][1])
    assert all(sahnede(hemsire, nine, x) for x in ("She kneels and wraps a blanket around her legs.", "She kisses her forehead.", "She slowly gives her the letter.", "She hugs her tightly."))
    assert all(sahnede(usta, cirak, x) for x in ("He hands him the key.", "He kisses his forehead."))
    assert not any(sahnede(hemsire, nine, x) for x in ("She ties her hair.", "She wraps her coat around her shoulders.", "She sits and rubs her hands.", "She remembers her."))
    assert not any(sahnede(usta, cirak, x) for x in ("He wipes his hands.", "He watches the flour fall around him.", "He sees himself in the window."))


def test_buyuk_bir_ayi_sorulur_ve_gazetenin_sayfasi():
    assert any(t == "tur" and "a bear" in str(s) for t, s, _ in d.sahne_sorulari("A hiker, a man in his 30s, wearing an orange jacket. A forest.", "A huge mother bear steps out of the fog behind him.", "", "", "", ""))
    film = _film("A paperboy, a boy of twelve, wearing a grey cap. A street.", "Key object: the newspaper, a folded newspaper. He waves the newspaper.", "He runs.", "He points at the photo of a thief on the front page.",
                 "He lifts it out of the mud.")
    sahneler = netlik.anilmayan_esya(film).split(" ||| ")
    assert "on the front page of the newspaper." in sahneler[2] and "He lifts the newspaper out of the mud." in sahneler[3] and "newspaper" not in sahneler[1]


@pytest.mark.parametrize("olay, beklenen", [
    ("He holds the shoe to the light and remembers his daughter.", "He holds the shoe to the light with a wistful, distant look."),
    ("He thinks of his late wife.", "He stares into the distance, lost in thought."), ("She closes her eyes, thinking about him.", "She closes her eyes, lost in thought."),
    ("He remembers the melody.", "He remembers the melody."), ("He misses the train.", "He misses the train."),
    ("Second character: the girl Mira, a girl of five. He thinks of Mira, his daughter.", "Second character: the girl Mira, a girl of five. He thinks of Mira, his daughter.")])
def test_orada_olmayani_anan_sahneye_o_kisi_cizilmez(olay, beklenen):
    assert netlik.anan(olay) == beklenen


@pytest.mark.parametrize("esya, olay, beklenen", [
    ("the letter, a folded letter", "He sits on a sack and reads it.", "reads the letter."), ("the violin, a pale wood violin", "He glues the broken neck and ties it.", "the broken neck of the violin"),
    ("the violin, a pale wood violin", "He plays the first note with closed eyes.", "plays the first note on the violin with"), ("the watch, a silver watch", "The hands begin to move.", "The hands of the watch begin to move."),
    ("the sapling, a small green sapling", "He pours water on the roots.", "the roots of the sapling.")])
def test_isinden_taninan_esya_adiyla_yazilir(esya, olay, beklenen):
    ad = esya.split(",")[0]
    bas = "A man of fifty, wearing a grey shirt and brown trousers. A workshop."
    assert beklenen in netlik.anilmayan_esya(_film(bas, f"Key object: {esya}. He looks at {ad}.", olay)).split(" ||| ")[1]
    ayni = _film(bas, f"Key object: {esya}. He looks at {ad}.", "He wraps a scarf around his neck and rubs his hands.")
    assert netlik.anilmayan_esya(ayni) == ayni


@pytest.mark.parametrize("olay, esya, sorulur", [
    ("He opens the pocket watch with a tiny screwdriver.", "the pocket watch, a silver pocket watch", True), ("He ties the sapling to a stick with a strip of cloth torn from his shirt.", "the sapling, a small sapling", True),
    ("He stitches the torn sole of the shoe.", "the shoe, a small red shoe", True), ("He puts the ring in his pocket.", "the ring, a gold ring", False), ("The wind tears the map from his hands.", "the map, an old map", False)])
def test_esyanin_kendi_adi_onu_gizlemez(olay, esya, sorulur):
    bas = "A man of fifty, wearing a grey shirt and brown trousers. A workshop."
    assert any(t == "nesne" for t, _, _ in d.sahne_sorulari(bas, olay, "", esya, "", "")) is sorulur


def test_yirtik_boyunca_delik_acilan_eyer_adiyla_yazilir():
    """"She punches holes along the tear with an awl" (uydurma film, 1 Ocak): eyer o sahnede adıyla geçmiyor, denetçi de sormuyordu."""
    bas, eyer = "A saddle maker, a woman in her 50s, wearing a leather apron. A workshop.", "Key object: the saddle, an old brown leather saddle with a torn seat."
    film = f"{bas} {eyer} She touches the saddle. ||| {bas} She punches holes along the tear with an awl. ||| {bas} She looks over the hole in the fence."
    yeni = netlik.anilmayan_esya(film).split(" ||| ")
    assert yeni[1] == f"{bas} {eyer} She punches holes along the tear in the saddle with an awl." and yeni[2] == film.split(" ||| ")[2]


def test_gelinin_ayakkabisi_beyazdir():
    """Kahverengi deri ayakkabılı gelin (uydurma film, 1 Ocak)."""
    film = "An old woman, silver hair, wearing a black dress. A room. Second character: the bride, a woman in her 20s, wearing a plain white dress. The bride kneels."
    yeni = netlik.ayakkabili(film)
    assert "wearing plain white shoes, a plain white dress" in yeni and "wearing plain black leather shoes, a black dress" in yeni


@pytest.mark.parametrize("film,beklenen", [
    ("A sponge diver, a man in his 30s, wearing rolled-up linen trousers. A boat. Deep under water he finds the amphora.", "barefoot, wearing rolled-up linen trousers"),
    ("A pearl diver, a man in his 30s, wearing a diving suit. A boat. Deep under water he finds the pearl.", "in his 30s, wearing a diving suit"),
    ("A cave painter, a girl of eleven, wearing a fur tunic. A cave. She paints the wall.", "barefoot, wearing a fur tunic"),
    ("A mammoth hunter, a man of 30, wearing a fur coat. A snowy plain. He lifts his spear.", "wearing brown fur boots wrapped in leather straps, a fur coat"),
    ("A cave explorer, a man of 30, wearing a red jacket and jeans. A cave. He finds a prehistoric painting.", "wearing plain brown leather"),
    ("A Sumerian scribe, a boy of twelve, wearing a wool skirt. A mud brick courtyard. He writes.", "wearing plain brown leather sandals, a wool skirt"),
    ("A sea captain, a man of 74, one wooden leg, wearing a navy coat and grey trousers. A ship. He shouts.", "wearing one plain black leather boot, a navy coat"),
    ("A fireman, a man in his 40s, wearing a black firefighter suit and a helmet. A house. He finds the cat under a bed.", "wearing plain black leather boots"),
    ("A ballet teacher, a woman in her 30s, wearing a black leotard. A dance studio. She bows.", "wearing soft white ballet slippers, a black leotard"),
    ("A ball player, a boy of ten, wearing a blue shirt and grey trousers. A yard. He dives and keeps the ball in the air.", "wearing plain brown leather"),
    ("A widow, a woman of 60, wearing a white nightgown. A street. She shouts.", "wearing plain grey slippers, a white nightgown"),
])
def test_ayaktaki_filme_uyar(film, beklenen):
    """Uydurma filmler (1 Ocak): su altında deri ayakkabı, mağarada çizme, ayağı hiç yazmayan itfaiyeci ve tahta bacaklı kaptan."""
    assert beklenen in netlik.cizilir(film)


def test_satranc_tasi_insan_olmaz():
    """"The old man moves his queen" (uydurma film, 1 Ocak): tahtası görünmeyen sahnede vezir taçlı bir kadın çizilebilir."""
    bas = "A chess player, a boy of ten, wearing a grey uniform. A park."
    assert netlik.satranc(f"{bas} He moves his queen and smiles.") == f"{bas} He moves his chess queen on the chess board and smiles."
    assert netlik.satranc(f"{bas} He moves a pawn forward.") == f"{bas} He moves a chess pawn forward on the chess board."
    kral = "The king, a man of 50, wearing a red robe. A chess room. He takes the queen by the hand."
    assert netlik.satranc(kral) == kral
    # "He tips over his king", "a carved wooden knight" (parktaki satranççı, 2 Ocak): eksik taşı yazan takım kuralı susturuyordu; takımın tarifi her satranç sahnesinde durur
    takim = "Key object: the chess set, a worn wooden chess set missing one knight."
    son = netlik.satranc(f"{bas} {takim} He sets up the pieces. ||| {bas} He tips over his king and smiles like a king. ||| {bas} She places a carved wooden knight on the table. ||| {bas} He goes home.").split(" ||| ")
    assert "the chess pieces" in son[0] and f"{takim} He tips over his chess king and smiles like a king." in son[1]
    assert f"{takim} She places a carved wooden chess knight" in son[2] and "chess set" not in son[3]


def test_dikilen_kol_ceketin_koludur():
    """"He sews the sleeve back on", "in the inner pocket" (uydurma film, 1 Ocak): ceket iki sahnede de yoktu."""
    bas, ceket = "A tailor, a man in his 40s, wearing a black vest. A shop.", "Key object: the jacket, an old grey jacket with a torn sleeve."
    film = f"{bas} {ceket} She lays the jacket on the table. ||| {bas} He sews the sleeve back on. ||| {bas} He finds a letter in the inner pocket."
    yeni = netlik.anilmayan_esya(film).split(" ||| ")
    assert yeni[1].endswith(f"{ceket} He sews the sleeve of the jacket back on.") and yeni[2].endswith(f"{ceket} He finds a letter in the inner pocket of the jacket.")


def test_genc_adam_yasli_kahraman_degildir():
    """"The young man hugs him": altmış yaşındaki kahramanın karesinde tam bir kişi aranıyordu (uydurma film, 1 Ocak)."""
    yasli, genc = "A street sweeper, a man of 60, wearing an orange vest. An avenue.", "A messenger, a young man, wearing a blue coat. A road."
    assert d._baskasi(yasli, "The young man hugs him.") and not d._baskasi(genc, "The young man waves.") and not d._baskasi(yasli, "The old man waves.") and d._baskasi(genc, "The old man waves.")


def test_kuklayi_saran_kiz_kahramanin_kucaginda_degildir():
    """"The girl picks it up and hugs it" (uydurma film, 1 Ocak): kuklacıya "iki kolu kızı tutuyor" yazılıyordu."""
    bas, kiz = "A puppeteer, an old man, wearing a purple jacket. A theater.", "the girl, a girl of five, wearing a green dress."
    assert k.kucaktaki(bas, "The girl picks it up and hugs it.", kiz) == "" and k.kucaktaki(bas, "The girl falls and he hugs her.", kiz) == "the girl" and k.kucaktaki(bas, "He hugs the girl.", kiz) == "the girl"


def test_seyirci_onunde_ona_bakan_kisi_sahnededir():
    """"The audience claps, he watches her from behind the curtain" (uydurma film, 1 Ocak): hademe karede yoktu."""
    bas, yan = "A violin student, a girl of ten, wearing a white blouse. A school.", "the janitor, an old man with grey hair, wearing blue overalls."
    s = [f"{bas} Second character: {yan} The janitor hums.", f"{bas} The audience claps, he watches her from behind the curtain."]
    assert k.ikinci_ayir(s)[1] == [yan, yan]


def test_colde_cuppeliye_sandalet_ve_deve_surucusu_insandir():
    """Çöldeki cüppeli baba kapalı ayakkabılıydı; "camel driver" sözü deve sayılıp ayak sorusunu düşürüyordu (uydurma film, 1 Ocak)."""
    film = "A camel driver's daughter, a girl of seven, wearing an orange dress and a white headscarf. Sand dunes at noon. She waves."
    assert "wearing plain brown leather sandals, an orange dress" in netlik.cizilir(film) and not d._pati_var("A camel driver's daughter, a girl of seven.", "She waves.") and d._pati_var("A camel driver, a man.", "He feeds the camel.")
    assert "sandals" not in netlik.cizilir("A pilot, a man of 30, wearing a leather jacket and khaki trousers. Sand dunes at noon. He waves.")


@pytest.mark.parametrize("ham, temiz", [
    ("He exhales a long, heavy breath while checking the broken neck.", "He lowers his shoulders while checking the broken neck."),
    ("She exhales slowly and closes her eyes.", "She lowers her shoulders and closes her eyes."),
    ("He lets out a long breath of relief, smiling.", "He lowers his shoulders, smiling."),
    ("He stands still, exhaling deeply, his eyes wet.", "He stands still, lowering his shoulders, his eyes wet."),
    ("His breathing is heavy and visible in the cool air, eyes darting toward the far shore.", "His breathing is heavy, eyes darting toward the far shore."),
    ("His heavy breathing is visible in the freezing air, eyes fixed on the dog.", "His eyes fixed on the dog."),
    *((x, x) for x in ("He exhales onto his cold hands.", "He exhales a cloud of smoke.", "The dragon exhales fire.", "The horse exhales loudly.", "She exhales warm breath on the frosted window.",
                       "He lowers his pipe and exhales slowly.", "He lets out a loud laugh.", "He blows out the candle.", "His breathing is heavy, eyes fixed on the shadows ahead."))])
def test_verilen_nefes_duman_cizdirmez(ham, temiz):
    """Ilık atölyede "exhales a long, heavy breath" ağızdan sigara dumanı çizdirdi (240. prova, 1 Ocak)."""
    assert k.dumansiz(ham) == temiz


def test_ortusu_duzeltilen_hasta_sahnededir():
    """"She hums and adjusts his blanket" (uydurma film, 1 Ocak): yatan asker çizilmiyor, denetçi hiçbir şey sormuyordu."""
    bas, yan = "A nurse, a woman in her 40s, wearing light blue scrubs. A hospital room.", "the soldier, a young man with a shaved head, wearing a white hospital gown."
    assert k.onunla(bas, yan, "She hums and adjusts his blanket.") and not k.onunla(bas, yan, "She adjusts her blanket.")


@pytest.mark.parametrize("tarif, sahne, yeni", [
    ("the coat, a small red wool child's coat with one missing button.", "She holds the finished red coat up in front of her.", "the coat, a small red wool child's coat, now mended, whole and complete."),
    ("the fishing net, a wide green fishing net with small cork floats, torn in the middle.", "He lifts the net. The mesh is whole again.",
     "the fishing net, a wide green fishing net with small cork floats, now mended, whole and complete."),
    ("the fishing net, a torn green fishing net.", "He casts the mended net and it opens.", "the fishing net, a green fishing net, now mended, whole and complete."),
    ("the kite, a red paper kite with a broken wooden frame and a long tail.", "The repaired kite climbs.", "the kite, a red paper kite with a long tail, now mended, whole and complete."),
    ("the vase, a blue porcelain vase with a long crack down one side.", "The mended vase stands on the table.", "the vase, a blue porcelain vase, now mended, whole and complete."),
    ("the violin, an unfinished violin without strings.", "He plays the first note on the violin.", "the violin, a violin, now mended, whole and complete."),
    ("the violin, an unfinished violin without strings.", "He planes the back of the violin.", "the violin, an unfinished violin without strings."),
    ("the sock, a half-knitted grey wool sock.", "She slips the finished sock onto a small foot.", "the sock, a grey wool sock, now mended, whole and complete."),
    *((x, y, x) for x, y in (("the coat, a small red wool child's coat with one missing button.", "She sews a button onto the coat."), ("the lamp, a brass lamp.", "The repaired lamp glows."),
                             ("the pocket watch, a silver pocket watch with a cracked glass.", "He repairs the pocket watch."), ("", "The repaired lamp glows.")))])
def test_onarilan_esya_hasarsiz_yazilir(tarif, sahne, yeni):
    """Düğmesi dikilen mont final karesinde yine eksik düğmeliydi, onarılan ağın ortası delikti (200. ve d2 provası, 1 Ocak)."""
    assert k.onarilmis(tarif, sahne) == yeni


def test_omzuna_vurulan_damat_sahnededir():
    """"He straightens his bow tie and pats his shoulder" (uydurma film, 1 Ocak): terzinin okşadığı omuz damadındır."""
    bas, yan = "A tailor, a man in his 60s, wearing a grey vest. A tailor shop.", "the bridegroom, a nervous young man, wearing a black tuxedo."
    assert k.onunla(bas, yan, "He straightens his bow tie and pats his shoulder.") and not k.onunla(bas, yan, "He straightens his bow tie and wipes his forehead.")


@pytest.mark.parametrize("olay, var", [
    ("He leans over the workbench, applying warm glue to the broken neck of the long-necked lute with a thin brush.", True),
    ("He bends over the workbench, the tip of the brush touching the crack in the long-necked lute, his other hand resting on the long-necked lute.", False),
    ("He sits at the table and plays the long-necked lute.", False), ("He leans over the workbench, reading a letter.", False),
    ("He carries the long-necked lute to the workbench.", False)])
def test_tezgahta_onarilan_saz_boylu_boyunca_yatar(olay, var):
    """Masanın üstündeki saz kepçe kadar çizildi, "lies full length" yazılınca gerçek boyunda geldi (240 ve 242. prova, 1 Ocak)."""
    film = f"A luthier, a man in his 60s, wearing a grey coat and brown trousers. A stone workshop. Key object: the long-necked lute, a wooden lute. {olay} Medium wide shot, eye-level."
    yeni = netlik.masada_calgi(film)
    assert ("The long-necked lute lies full length on the workbench in front of him, its body and its long neck both in the frame." in yeni) == var and netlik.masada_calgi(yeni) == yeni
    assert var or yeni == film


@pytest.mark.parametrize("bas, olay, kalan, sozler", [
    ("A surgeon, a man in his 50s, wearing green scrubs, a white mask and a green cap.", "He pulls down his mask and takes a deep breath.", "wearing green scrubs and a green cap",
     "He pulls down his white mask and takes a deep breath. The whole face of the surgeon is uncovered"),
    ("the doctor, a tall figure in a beaked mask, wearing a long black coat.", "He takes off his mask and kneels.", "a tall figure, wearing a long black coat", "nose, mouth and cheeks in plain sight"),
    ("A surgeon, a man in his 50s, tired blue eyes above a white mask, wearing green scrubs.", "He takes off his mask.", "tired blue eyes, wearing green scrubs", "The whole face of the surgeon is uncovered"),
    ("A surgeon, a woman, grey hair under a green cap, wearing green scrubs and latex gloves.", "She pulls off her gloves and takes off her cap.", "grey hair, wearing green scrubs.", "Both hands of the surgeon are bare. The head"),
    ("A violinist, a man of sixty, silver hair, dark round glasses, wearing a black tailcoat.", "He takes off his glasses and cries.", "silver hair, wearing a black tailcoat", "eyes and cheeks in plain sight"),
    ("A welder, a woman, wearing a welding mask and a leather apron.", "She lifts her mask and wipes her face.", "wearing a leather apron", "nose, mouth and cheeks in plain sight")])
def test_cikan_maske_gozluk_ve_eldiven_tariften_duser(bas, olay, kalan, sozler):
    """Ameliyattan çıkıp maskesini indiren cerrahın yüzü yine örtülü çiziliyordu (uydurma film, 1 Ocak)."""
    yeni, soz, _ = k.cikani_yaz(f"{bas} A bright room.", olay)
    assert kalan in yeni and sozler in soz
    iki = k.cikani_yaz(f"{bas} A bright room.", "He looks up. The " + k._ad(bas) + " is without the " + ("gloves" if "gloves" in olay else "glasses" if "glasses" in olay else "mask") + ".")[0]
    assert not re.search(r"\b(?:mask|glasses|gloves)\b", iki)          # sonraki sahneye otonom_ayni.giysi_hafizasi yazar


@pytest.mark.parametrize("bas, olay", [("A welder, a woman, wearing a welding mask and a leather apron.", "She lowers her mask and lights the torch."),
                                       ("A nurse, a woman, wearing blue scrubs and a white mask.", "She pulls up her mask and enters."), ("A nurse, a woman, wearing blue scrubs and a white mask.", "She pulls her mask back on."),
                                       ("An auctioneer, a man with thick glasses, wearing a purple suit.", "He pushes his glasses up his nose.")])
def test_takilan_maske_ve_duzeltilen_gozluk_yerinde_kalir(bas, olay):
    assert k.cikani_yaz(f"{bas} A bright room.", olay)[:2] == (f"{bas} A bright room.", olay)


def test_indirilen_maske_sonraki_sahnede_de_yoktur():
    from otonom_ayni import giysi_hafizasi

    bas = "A surgeon, a man in his 50s, wearing green scrubs, a white mask and white sneakers. A bright operating room."
    yeni = giysi_hafizasi(" ||| ".join(f"{bas} {x} Medium shot, eye-level." for x in ("He cuts the thread.", "He pulls down his mask and smiles.", "He sits on a bench and looks at his hands.")))
    assert yeni.split(" ||| ")[2].count("The surgeon is without the mask.") == 1 and "without" not in yeni.split(" ||| ")[0] and giysi_hafizasi(yeni) == yeni


def test_baskasinin_ciplak_ayagi_kahramanin_ayakkabisini_dusurmez():
    """"She slips the finished sock onto a small bare foot" (uydurma film, 1 Ocak): ninenin ayağında ne olduğu yazmıyordu."""
    bas = "A grandmother, a woman in her 70s, wearing a grey dress. A cottage."
    assert "wearing plain brown leather shoes, a grey dress" in netlik.cizilir(f"{bas} She slips the sock onto a small bare foot. Medium wide shot, eye-level.")
    assert "shoes" not in netlik.cizilir(f"{bas} She warms her bare feet by the stove. Medium wide shot, eye-level.")
