"""Bir sahnede giyilen giysi çıkana kadar sonraki sahnelerde de giyilidir (otonom_giyilen)."""
import random
import sys
import time

import pytest
from conftest import RUNPOD_DIR, VIDEO_ROOT

sys.path[:0] = [str(VIDEO_ROOT), str(RUNPOD_DIR)]

import otonom_ayni as a  # noqa: E402
import otonom_denetci as d  # noqa: E402
import otonom_giyilen as g  # noqa: E402
import otonom_kareler as k  # noqa: E402

KURYE = "A female motorcycle courier in her late twenties, lean, with short black hair, brown eyes and light brown skin, wearing a yellow rain jacket, dark blue jeans and black boots."
CADDE = "A rainy city avenue at night, wet asphalt, glass towers and neon shop signs. The glass towers stand on the left, the neon shop signs stand on the right."
KASK = "Key object: the helmet, a glossy red motorcycle helmet with a clear visor."
DALGIC = "A sponge diver in his forties, a man with a short grey beard, brown eyes and tanned skin, wearing a black wetsuit."
DENIZ = "A small wooden boat on a calm turquoise bay under a bright morning sky. The wooden boat stands on the left, a rocky island stands on the right."
COCUGU = "Second character: the boy, a boy of eight with curly brown hair, a round face, a white shirt and blue shorts."
CEKIM = "Wide full-body shot, 35mm lens at eye level, tracking shot, everything sharp."
TARZI = "Quiet drama look, natural light, 35mm film."
TAKAR, SURER, CIKARIR, KOSAR = "She puts on the helmet and starts her motorcycle.", "She weaves between the cars, water spraying from her wheels.", "She skids to a stop and takes off the helmet.", "She runs up the stone steps."
GIYIYOR = "The courier wears the glossy red motorcycle helmet with a clear visor."


def filmi(*isler, kim=KURYE, dunya=CADDE, yan="", cekim=CEKIM):
    """Her iş bir sahne. Yan kişi ve ana eşya, bot gibi, yalnız o sahnede anılıyorsa yazılır."""
    return " ||| ".join(" ".join(x for x in (kim, dunya, yan if "boy" in s or yan == BEBEK else "", KASK if "helmet" in s and kim == KURYE else "", s, cekim, TARZI) if x) for s in isler)


def yazilan(*isler, **nasil):
    """Her sahneye eklenen giysi cümlesi."""
    eski = filmi(*isler, **nasil)
    yeni = a.giysi_hafizasi(eski)
    assert a.giysi_hafizasi(yeni) == yeni
    return [" ".join(c for c in k._cumleler(y) if c not in k._cumleler(x) and not c.startswith("Key object:")) for x, y in zip(eski.split(" ||| "), yeni.split(" ||| "))]


def test_takilan_kask_cikana_kadar_bastadir():
    assert yazilan(TAKAR, SURER, CIKARIR, KOSAR) == ["", GIYIYOR, "", ""]
    sahneler = a.giysi_hafizasi(filmi(TAKAR, SURER, CIKARIR, KOSAR)).split(" ||| ")
    assert [KASK in s for s in sahneler] == [True, True, True, False]
    assert sahneler[1].index(KASK) < sahneler[1].index("She weaves") < sahneler[1].index(GIYIYOR) < sahneler[1].index(CEKIM)


def test_denetci_kaski_sorar_sacini_sormaz():
    sahneler = a.giysi_hafizasi(filmi(TAKAR, SURER, CIKARIR, KOSAR)).split(" ||| ")
    _, bas, ozel, son, _ = k.yerlere_ayir(sahneler)
    sorular = [x[1] for x in d.sahne_sorulari(bas, ozel[1], "", k.nesne_ayir(sahneler)[1][1], son)]
    assert "Can you see the helmet in this image?" in sorular
    assert not [x for x in sorular if "hair" in str(x)]


@pytest.mark.parametrize("giyer, soz", [
    ("He pulls the yellow mask over his face.", "yellow mask"), ("He picks up the glass mask from the bench and puts it on.", "glass mask"), ("He puts the orange life vest on and sits down.", "orange life vest"),
    ("He ties a red scarf around his neck.", "red scarf"), ("He dons a long black cape.", "long black cape"),
    ("He slips into the white robe and smiles.", "white robe"), ("Wearing a golden crown, he bows to the crowd.", "golden crown"), ("He puts on the straw hat and the brown leather gloves.", "straw hat and the brown leather gloves"),
    ("He pulls the red glove onto his left hand.", "red glove on his left hand"), ("He lowers the steel visor and nods.", "steel visor"), ("He raises the grey hood against the wind.", "grey hood up"), ("He puts on a fake beard and a wide black hat.", "wide black hat"), ("He tries on his father's old straw hat and spins around.", "old straw hat"),
    ("He grabs his yellow helmet and heavy coat from the truck, puts them on and runs.", "yellow helmet and the heavy coat"), ("He climbs into the white spacesuit and locks the helmet.", "white spacesuit and the helmet"),
    ("He pulls the steel helmet down over his head and snaps the visor shut.", "steel helmet"), ("A sailor helps him into a heavy brass helmet.", "heavy brass helmet")])
def test_giyilen_sonraki_sahnede_de_ustundedir(giyer, soz):
    assert yazilan(giyer, "He looks at the rocky island.", "He waves.", kim=DALGIC, dunya=DENIZ) == ["", *[f"The diver wears the {soz}."] * 2]


@pytest.mark.parametrize("is_", [
    "He puts on a brave face.", "He puts on a show for the crowd.", "He puts on the kettle.", "He puts on weight.", "He puts on a mask of indifference.", "He picks up the kettle and puts it on the stove.", "He pulls on his coat sleeve.",
    "He puts the hat on the wooden bench.", "He ties the scarf to the mast.", "He holds the mask in his hands.", "An old man puts on a grey hat.", "He watches the old man as he puts on a grey hat.", "He throws the coat over his arm.", "An old man stands on the shore. He puts on a grey hat.",
    "He puts on the black wetsuit.", "He takes the hat off.", "He raises the hood and steam pours out.", "He puts the map on the hood of the old truck.", "He tries to put on the hat.", "He tries on the hat, shakes his head and puts it back on the shelf.", "He tries on the hat and leaves it on the bench.", "He locks the helmet in a steel box.", "He picks up the hat and the coat and throws them into the boat."])
def test_giysi_ya_da_giyen_o_degilse_yazilmaz(is_):
    assert yazilan(is_, "He looks at the rocky island.", "He waves.", kim=DALGIC, dunya=DENIZ) == [""] * 3


@pytest.mark.parametrize("cikar", [
    "He takes the mask off.", "He pulls the mask from his face.", "He takes the mask off and drops it into the sea.", "He hands the mask to a sailor.", "A wave tears the mask from his face.", "His mask slips off and sinks.",
    "The mask lies beside him.", "He holds the mask under his arm.", "He puts the mask on the wooden bench.", "He pushes the mask up onto his forehead.", "He spreads the mask over the sail.", "The mask shatters under his boot.", "He smashes the mask against a rock."])
def test_cikan_dusen_verilen_giysi_birakilir(cikar):
    assert yazilan("He puts on the yellow mask.", "He looks at the rocky island.", cikar, "He waves.", kim=DALGIC, dunya=DENIZ) == ["", "The diver wears the yellow mask.", "", ""]


BEBEK = "Second character: the son, a small newborn baby boy with dark hair, boyish cheeks and a white cotton onesie."
SARILI = "The son is wrapped in the soft blue blanket."


@pytest.mark.parametrize("sarar", ["She wraps him tightly in the soft blue blanket.", "She wraps the soft blue blanket around the son."])
def test_battaniye_giyilmez_sarilir_uyuyunca_da_kalir(sarar):
    assert yazilan(sarar, "She rocks the son by the window.", "The son sleeps in her arms.", yan=BEBEK) == ["", SARILI, SARILI]


def test_bebege_sarilan_palto_giyilmis_yazilmaz():
    assert yazilan("She wraps the son in a thick wool coat.", "She rocks the son by the window.", yan=BEBEK)[1] == "The son is wrapped in the thick wool coat."
    assert yazilan("She puts the red wool hat on the son's head.", "She rocks the son by the window.", yan=BEBEK)[1] == "The son wears the red wool hat."


def test_battaniyeye_sarinan_atkisini_giyer():
    f = yazilan("He wraps himself in a thick wool blanket and puts on a red scarf.", "He waves.", "He sleeps on the deck.", kim=DALGIC, dunya=DENIZ)
    assert f == ["", "The diver wears the red scarf. The diver is wrapped in the thick wool blanket.", "The diver is wrapped in the thick wool blanket."]


@pytest.mark.parametrize("anar", [
    "He holds his hat against the wind.", "He runs along the shore, holding his hat.", "He pushes the hat up with one finger.", "His hat slips over one eye.", "Rain drips from the brim of his hat.", "The hat sits low on his head."])
def test_anildigi_sahnede_yazilmaz_ama_ustunde_kalir(anar):
    assert yazilan("He puts on the straw hat.", anar, "He waves.", kim=DALGIC, dunya=DENIZ) == ["", "", "The diver wears the straw hat."]


@pytest.mark.parametrize("isi, sonra", [
    ("She picks up the glossy red motorcycle helmet. She puts it on.", True), ("She lifts the glossy red motorcycle helmet. She takes a breath and puts it on.", True),     # giyme ikinci cümlede
    ("She puts on the glossy red motorcycle helmet. She takes it off at the door.", False), ("She puts on the glossy red motorcycle helmet. The wind takes it.", False),
    ("She puts on the glossy red motorcycle helmet. She picks up a parcel. She sets it on the seat.", True),                                                             # "it" pakettir
    ("She puts on the glossy red motorcycle helmet. She takes it slow.", True), ("She puts on the glossy red motorcycle helmet. She adjusts the helmet.", True)])
def test_onceki_cumlede_anilan_giysi(isi, sonra):
    assert ("helmet" in yazilan(isi, "She rides past the glass towers.")[1]) is sonra


@pytest.mark.parametrize("isi, kim", [
    ("She puts the hat on his head.", "?"), ("She wraps the scarf around its neck.", "snowman"), ("He puts the hat on his head.", "grandfather"), ("The snowman puts the hat on its head.", "snowman")])
def test_kardan_adamin_basi_da_his_olabilir(isi, kim):
    kisiler = {"grandfather": "The grandfather, a man in his 70s.", "girl": "the girl, a girl about eight.", "snowman": "the snowman, a round snowman with a carrot nose."}
    assert g.giyim(isi, kisiler)[-1].kimler == [kim]


def test_baskasina_giydirilen_onundur():
    isler = ("He puts on the straw hat.", "He puts the straw hat on the boy.", "He looks at the boy and the boy laughs.", "He waves.")
    assert yazilan(*isler, kim=DALGIC, dunya=DENIZ, yan=COCUGU) == ["", "", "The boy wears the straw hat.", ""]


def test_baska_sapkanin_rengi_karismaz():
    f = yazilan("A wide black sailor hat rolls along the shore.", "He puts on a red hat.", "He waves.", kim=DALGIC, dunya=DENIZ)
    assert f == ["", "", "The diver wears the red hat."]


def test_kimin_basi_oldugu_belirsizse_yazilmaz():
    assert yazilan("The boy kneels. He places the golden crown on his head.", "He looks at the boy.", "He waves.", kim=DALGIC, dunya=DENIZ, yan=COCUGU) == [""] * 3


def test_ikisi_de_takinca_ikisine_de_yazilir():
    f = yazilan("They put on orange helmets while the boy laughs.", "He lifts the boy onto the boat.", "He waves.", kim=DALGIC, dunya=DENIZ, yan=COCUGU)
    assert f == ["", "The diver wears the orange helmet. The boy wears the orange helmet.", "The diver wears the orange helmet."]


def test_ayni_yere_takilan_yenisi_oncekini_cikarir():
    f = yazilan("He puts on the straw hat.", "He puts on the steel helmet.", "He waves.", kim=DALGIC, dunya=DENIZ)
    assert f == ["", "", "The diver wears the steel helmet."]


@pytest.mark.parametrize("sonraki", ["Years later, he looks at the rocky island.", "The next morning he looks at the rocky island.", "He sleeps on the deck.", "He drinks tea from a small glass."])
def test_zaman_gecince_uyuyunca_yiyip_icince_birakilir(sonraki):
    assert yazilan("He puts on the yellow mask.", sonraki, "He waves.", kim=DALGIC, dunya=DENIZ) == [""] * 3


def test_gecmise_donen_sahnede_yazilmaz_donunce_yazilir():
    assert yazilan("He puts on the yellow mask.", "Years earlier, he runs along the beach.", "He waves.", kim=DALGIC, dunya=DENIZ) == ["", "", "The diver wears the yellow mask."]
    assert yazilan("He looks at the rocky island.", "Years earlier, he puts on a golden crown.", "He waves.", kim=DALGIC, dunya=DENIZ) == [""] * 3


def test_baska_yerde_de_ustundedir_ama_evde_maske_cikar():
    """"Elsewhere, ..." botun yer cümlesidir, başka bir hikâye değil: maskesini teknede takan dalgıç denizin altında da maskelidir."""
    isler = ("He puts on the yellow mask.", "He sits on the edge of the boat.", "Elsewhere, deep under the turquoise sea, tall seaweed all around. He swims toward a sponge.", "Elsewhere, in a small kitchen with blue tiles. He cuts bread.")
    eski = filmi(*isler, kim=DALGIC, dunya=DENIZ).split(" ||| ")
    eski[2:] = [s.replace(f" {DENIZ}", "") for s in eski[2:]]
    yeni = a.giysi_hafizasi(" ||| ".join(eski)).split(" ||| ")
    assert ["The diver wears the yellow mask." in s for s in yeni] == [False, True, True, False]


def test_kadraja_girmeyen_yerdeki_yazilmaz():
    yakin = "Close-up of the face, 85mm lens at eye level, static shot, focus on his eyes."
    eski = filmi("He puts on the yellow fins and the straw hat.", "He looks at the rocky island.", "He waves.", kim=DALGIC, dunya=DENIZ).split(" ||| ")
    eski[1] = eski[1].replace(CEKIM, yakin)
    yeni = a.giysi_hafizasi(" ||| ".join(eski)).split(" ||| ")
    assert "The diver wears the straw hat." in yeni[1] and "The diver wears the yellow fins and the straw hat." in yeni[2]
    eski[1] = eski[1].replace(yakin, "Macro insert shot of the brass compass.")
    assert a.giysi_hafizasi(" ||| ".join(eski)).split(" ||| ")[1] == eski[1]


def test_kisi_sahnede_yoksa_ve_metin_uzunsa_yazilmaz():
    assert yazilan("He puts on the straw hat.", "Waves roll against the rocky island.", "He waves.", kim=DALGIC, dunya=DENIZ) == ["", "", "The diver wears the straw hat."]
    uzun = "He looks at the rocky island. " + "Foam slides over the dark stones of the quiet shore. " * 40
    assert yazilan("He puts on the straw hat.", uzun.strip(), "He waves.", kim=DALGIC, dunya=DENIZ)[1] == ""


def test_cogul_kahraman():
    ikiz = "Two young divers, two men with short black hair, wearing black wetsuits."
    for is_ in ("The divers pull on their yellow masks.", "They laugh and try on their yellow masks."):
        assert yazilan(is_, "They look at the rocky island.", "They wave.", kim=ikiz, dunya=DENIZ)[1] == "The divers wear the yellow masks."


def test_kalip_uzun_cumlede_kilitlenmez():
    from test_kalip_hizi import _kaliplar, _kilitlenir, _yinelenenler

    zar, sozler = random.Random(7), "the old man's his puts pulls on over red leather helmet mask gloves and , warmly into her head drops it wraps himself in".split()
    obekler = {o for ad, x in vars(g).items() if not ad.startswith("__") for p in _kaliplar(x) for o in _yinelenenler(p)}
    assert {o: m for o in sorted(obekler) if (m := _kilitlenir(o, zar))} == {}
    kisiler = {"diver": DALGIC, "boy": COCUGU.removeprefix("Second character: ")}
    t = time.perf_counter()
    for _ in range(40):
        g.giyim(" ".join(zar.choice(sozler) for _ in range(120)) + ".", kisiler)
    assert time.perf_counter() - t < 8


def test_eline_alan_giyer():
    """Kahraman da erkek olsa "The boy picks up a hat. He puts it on." çocuğundur; yalnız "He" kahramandır."""
    from otonom_giyilen import giyim

    k = {"guard": "A guard, a man in his fifties, short grey beard, wearing a navy coat", "boy": "the boy, a child of about eight, short black hair, wearing a grey sweater"}
    assert giyim("The boy picks up a hat. He puts it on.", k)[-1].kimler == ["boy"]
    assert giyim("The boy picks up a hat and hands it over. He puts it on.", k)[-1].kimler == ["guard"]
    assert giyim("The boy laughs. He puts on a hat.", k)[-1].kimler == ["guard"]


@pytest.mark.parametrize("cumle, giyer", [
    ("The grandfather puts the fox hat back on her braids.", True), ("The grandfather puts the fox hat on her head.", True), ("The grandfather puts the fox hat on her wild hair.", True), ("The grandfather sets the hat on her dark curls.", True),
    ("She puts the hat on her ponytail.", True), ("The grandfather puts the hat on top of her head.", True), ("The grandfather places the hat on the crown of her head.", True), ("She ties the scarf around her ponytail.", True),
    ("The grandfather puts the hat on the bun shelf.", False), ("The grandfather puts the hat on the crown of the hill.", False)])
def test_orguye_takilan_sapka_bastadir(cumle, giyer):
    """Kartal avcısının torunu (denetimin 110. turu): şapka örgüsüne takılınca hem başında hem "without the hat" yazıyordu."""
    from otonom_giyilen import giyim

    k = {"girl": "A girl of ten, long black braids, wearing a red wool coat and a fox fur hat", "grandfather": "the grandfather, an old man, white beard, wearing a brown coat"}
    isler = giyim(cumle, k)
    assert len(isler) == 1 and isler[0].giydi is giyer and (isler[0].kimler == ["girl"]) is giyer


def test_orguye_geri_takilan_sapka_yok_yazilmaz():
    from otonom_ayni import giysi_hafizasi

    bas = "A girl of ten, long black braids, wearing a red wool coat and a fox fur hat. A windy steppe at dawn. Second character: the grandfather, an old man, white beard, wearing a brown coat."
    f = giysi_hafizasi(" ||| ".join(f"{bas} {x} Medium wide shot, eye-level. Natural film grain." for x in (
        "She rides with the eagle.", "Her hat rolls away.", "The eagle returns.", "The grandfather puts the fox hat back on her braids."))).split(" ||| ")
    assert "The girl is without the hat." in f[2] and "without the hat" not in f[3]


_TORUN = {"girl": "A girl of ten, long black braids, wearing a red wool coat and a fox fur hat", "grandfather": "the grandfather, an old man, white beard, wearing a brown coat"}


@pytest.mark.parametrize("cumle, okunan", [
    ("The girl crowns him with her hat.", "The girl puts her hat on his head."),
    ("The girl crowns the grandfather with her hat.", "The girl puts her hat on the grandfather's head."),
    ("The girl pops her hat onto the grandfather's head.", "The girl puts her hat onto the grandfather's head."),
    ("The grandfather bundles the girl into his coat.", "The grandfather wraps the girl in his coat."),
    ("The grandfather bundles her into her coat.", "The grandfather dresses her in her coat."),
    ("The grandfather tucks his coat around her.", "The grandfather puts his coat around her."),
    ("The grandfather helps her out of the coat.", "The grandfather helps, and she takes off the coat."),
    ("The girl helps the grandfather off with his coat.", "The girl helps, and the grandfather takes off his coat."),
    ("She unbuttons her coat and lets it fall.", "She takes off her coat."),
    ("The girl unbuckles the helmet and lifts it off.", "The girl takes off the helmet."),
    ("She lets her coat slip from her shoulders.", "She takes off her coat from her shoulders."),
    ("She folds her coat over her arm.", "She takes off her coat."),
    ("The eagle plucks the hat from her head.", "The eagle takes the hat off her head."),
    ("The grandfather pins the gold medal to her coat.", "The grandfather puts the gold medal on her chest."),
    *((x, x) for x in ("She unbuttons her coat.", "She lets her hat slip over her eyes.", "She opens her coat and lets the kitten out.", "The eagle plucks a feather from her hat.", "She tucks her braids under her hat.",
                       "The grandfather tucks the kitten into his coat.", "She carries the cat on her arm.", "Snow crowns the hill.", "She pins the map to the wall."))])
def test_baska_sozle_giyme_ve_cikarma_taninir(cumle, okunan):
    from otonom_giyilen import duz_soz

    assert duz_soz(cumle, _TORUN) == okunan and duz_soz(okunan, _TORUN) == okunan


@pytest.mark.parametrize("cumle, sonra", [
    ("The girl crowns him with her hat.", "The girl is without the hat. The fox fur hat is set on the grandfather's head."),
    ("The grandfather bundles the girl into his coat.", "The grandfather is without the coat."),
    ("The grandfather tucks his coat around her.", "The grandfather is without the coat."),
    ("The grandfather helps her out of the coat.", "The girl is without the coat."),
    ("She unbuttons her coat and lets it fall.", "The girl is without the coat."),
    ("She folds her coat over her arm.", "The girl is without the coat."),
    ("The eagle plucks the hat from her head.", "The girl is without the hat."),
    ("She unbuttons her coat.", ""), ("She lets her hat slip over her eyes.", ""), ("The grandfather tucks the kitten into his coat.", "")])
def test_baska_sozle_cikan_giysi_sonraki_sahnede_geri_gelmez(cumle, sonra):
    from otonom_ayni import giysi_hafizasi

    bas = f"{_TORUN['girl']}. A windy steppe at dawn. Second character: {_TORUN['grandfather']}."
    film = giysi_hafizasi(" ||| ".join(f"{bas} {x} Medium wide shot, eye-level. Natural film grain." for x in ("The girl and the grandfather walk.", cumle, "The girl laughs beside the grandfather.")))
    f = film.split(" ||| ")
    assert cumle in f[1], "yazarın cümlesi karede aynen kalır"
    assert f[2].split("beside the grandfather. ")[1].split("Medium wide")[0].strip() == sonra
    assert giysi_hafizasi(film) == film
