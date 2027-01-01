"""Sahneler arası giysi hafızası (otonom_ayni): bir sahnede çıkan ya da verilen giysi sonraki sahnelerde de öyle kalır."""
import re
import sys

import pytest
from conftest import RUNPOD_DIR, VIDEO_ROOT

sys.path[:0] = [str(VIDEO_ROOT), str(RUNPOD_DIR)]

import otonom_ayni as a  # noqa: E402
import otonom_denetci as d  # noqa: E402
import otonom_gercek  # noqa: E402
import otonom_hareket as h  # noqa: E402
import otonom_kareler as k  # noqa: E402
from test_otonom_kimlik import _uret  # noqa: E402

BEKCI = ("A railway guard in his fifties, tall and lean, with a short grey beard, brown eyes and short grey hair, wearing a long navy coat, a red cap, a white shirt "
         "and black trousers.")
COCUK = "Second character: the lost boy, a boy of seven with curly black hair, a round face, a thin grey sweater, brown trousers and small brown boots."
YER = "A snowy mountain railway station at blue dusk, a wooden waiting room with warm windows, a green steam train and an iron platform clock."
STIL = "Quiet winter drama look, 40mm lens, natural light."
KAMERA = "Blue dusk light strikes from the right. Medium shot, 50mm lens at eye level, static shot, focus on his face."
MONTSUZ, SARILI = "The guard is without the coat.", "The long navy coat is wrapped around the boy's shoulders."
VERIR = "The railway guard takes off his navy coat and wraps it around the lost boy's shoulders."


def film(*isler, ikili=None):
    """Her iş bir sahne; ikili: ikinci kişinin göründüğü sahneler (verilmezse hepsi)."""
    return " ||| ".join(" ".join(x for x in (BEKCI, YER, COCUK if ikili is None or i in ikili else "", s, KAMERA, STIL) if x) for i, s in enumerate(isler))


def ekler(prompt):
    return [[c for c in k._cumleler(s) if k.ONSUZ.match(c) or k.GIYDIGI.match(c)] for s in prompt.split(" ||| ")]


def test_verilen_palto_cocukta_kalir():
    f = a.giysi_hafizasi(film("He kneels in the snow.", VERIR, "The lost boy looks up at the clock and smiles.", "He waves at the train.", ikili=(0, 1, 2)))
    assert ekler(f) == [[], [], [MONTSUZ, SARILI], [MONTSUZ]]
    assert f.index(MONTSUZ) < f.index("Blue dusk light", f.index(MONTSUZ))        # ışık ve kamera cümlelerinin önünde
    assert a.giysi_hafizasi(f) == f


@pytest.mark.parametrize("ikinci", [
    "He puts his navy coat back on and buttons it.", "Snow settles on his long navy coat.", "He pulls the collar of his coat up against the wind."])
def test_geri_giyilen_palto_yeniden_onundur(ikinci):
    assert ekler(a.giysi_hafizasi(film("He kneels.", VERIR, ikinci, "He waves at the train."))) == [[], [], [], []]


@pytest.mark.parametrize("isler", [
    ("He kneels in the snow.", "He holds his red cap against his chest.", "He walks to the train."),          # elindeki şapkayı sonra yine takar
    ("He kneels in the snow.", "He waves his red cap at the train.", "He walks to the train."),
    ("He kneels in the snow.", "He looks at the clock.", "The coat is wrapped around the boy's shoulders."),   # yazarın kendi cümlesi
    ("He takes off his navy coat.",)])
def test_giysisi_cikmayan_filmin_metni_degismez(isler):
    assert a.giysi_hafizasi(film(*isler)) == film(*isler)


def test_notlu_sahnede_iki_kisi_kendi_giysisinde_yazilir():
    sahneler = a.giysi_hafizasi(film("He kneels.", VERIR, "The lost boy runs along the platform while he runs behind him.")).split(" ||| ")
    _, bas, ozel, son, _ = k.yerlere_ayir(sahneler)
    m = k.sahne_promptu(bas, ozel[2], son, k.KIMLIK, k.ikinci_ayir(sahneler)[1][2])
    bekci, cocuk = m.split("the lost boy with", 1)
    assert "coat" not in bekci and "white shirt" in bekci and cocuk.index("long navy coat") < cocuk.index("grey sweater")
    assert "wearing nothing of the main character" not in m and "without the" not in m


def test_klip_metninde_palto_cocugun_ustundedir():
    sahneler = a.giysi_hafizasi(film("He kneels.", VERIR, "The lost boy runs along the platform while he runs behind him.")).split(" ||| ")
    m = h.hareket_metni(sahneler)[sahneler[2]]
    assert "wearing a red cap, a white shirt" in m and "without the" not in m
    assert m.index("Second character: the lost boy") < m.index(SARILI) and m.count("coat") == 1


def test_paltosuz_sahnenin_ornegi_de_paltosuzdur(tmp_path, monkeypatch):
    """Metin paltosuz, örnek görsel paltolu kalınca bekçi sonraki sahnede yine paltosuyla çizildi."""
    sahneler = a.giysi_hafizasi(film("He kneels in the snow.", VERIR, "The lost boy looks up at the clock while he stands behind him.", "He waves at the train.",
                                     ikili=(0, 1, 2))).split(" ||| ")
    _, cizimler = _uret(tmp_path, monkeypatch, sahneler, lambda no, kod: [(1, 0)])
    montsuz = [(r, g) for m, r, g in cizimler if m.startswith("Dress the guard in a white shirt and black trousers. Both arms are in white shirt sleeves.")]
    assert len(montsuz) == 1
    (ana,), gorsel = montsuz[0]
    son = [r for m, r, _ in cizimler if "waves at the train" in m]
    ilk = [r for m, r, _ in cizimler if "kneels in the snow" in m]
    assert son and all(r[0] is not ana for r in son) and ilk and all(r[0] is ana for r in ilk)
    assert (tmp_path / "montsuz_00.png").is_file()


def test_montsuz_tarif_paltoyu_ve_yalniz_paltoyu_birakir():
    x = d._tarifi(f"{BEKCI} {YER}")
    y = k.montunu_al(x, COCUK, VERIR)
    assert y == x.replace("a long navy coat, ", "")
    assert k.montsuz_prompt(x, y).startswith("Dress the guard in a white shirt and black trousers.")


def test_denetci_paltonun_cikip_cikmadigina_bakar():
    sahneler = a.giysi_hafizasi(film("He kneels.", VERIR, "The lost boy runs along the platform while he runs behind him.")).split(" ||| ")
    _, bas, ozel, son, _ = k.yerlere_ayir(sahneler)
    cocuk = k.ikinci_ayir(sahneler)[1]
    sorular = [[x[1:] for x in d.sahne_sorulari(bas, o, c, "", son) if x[0] == "cikan"] for o, c in zip(ozel, cocuk)]
    assert sorular == [[], [("Is the man wearing a coat?", False)], [("Is the man wearing a coat?", False)]]


CIPLAK_KALAN = [
    ("A girl of nine with blonde braids, wearing a yellow raincoat and red rubber boots.", "raincoat", "She", "her", f"{k.ALTINA_UST}, {k.ALTINA_ALT} and red rubber boots"),
    ("A young woman of twenty with long black hair, wearing a long green coat, blue jeans and brown boots.", "coat", "She", "her", f"{k.ALTINA_UST}, blue jeans and brown boots"),
    ("A man of forty with a short beard, wearing a black leather jacket, blue jeans and boots.", "jacket", "He", "his", f"{k.ALTINA_UST}, blue jeans and boots"),
    ("A man of sixty with white hair, wearing only a long coat.", "coat", "He", "his", f"{k.ALTINA_UST} and {k.ALTINA_ALT}"),
    ("A farmer of fifty, a stooped man, wearing a brown jacket, denim overalls and a straw hat.", "jacket", "He", "his", f"{k.ALTINA_UST}, denim overalls and a straw hat"),
    ("A woman of thirty with red hair, wearing a grey coat over a red dress and black boots.", "coat", "She", "her", "a red dress and black boots"),
    ("A man of fifty with a moustache, wearing a long coat over a white shirt and leather boots.", "coat", "He", "his", f"{k.ALTINA_ALT} and a white shirt and leather boots")]


@pytest.mark.parametrize("tarif, mont, o, onun, kalan", CIPLAK_KALAN)
def test_montu_cikan_kisi_hicbir_metinde_ciplak_kalmaz(tarif, mont, o, onun, kalan, tmp_path, monkeypatch):
    """Montun altında ne giydiği yazmayan çocuk "wearing red rubber boots" diye çizilirdi: klein, gerçek model, portre ve klip metninin hepsine bakılır."""
    ikinci = "Second character: the shepherd boy, a boy of ten with freckles, a red wool parka and snow boots."
    yazilan = []
    monkeypatch.setattr(otonom_gercek, "hazirla", lambda son, m, *a, **b: yazilan.extend(m.values()))
    for kisi, isler in ((tarif, [f"{o} walks to the door.", f"{o} takes off {onun} {mont} and drops it on the floor.", f"{o} waves at the window."]),
                        ("A tall man of sixty with a white beard, wearing a white shirt and black trousers.",
                         ["He walks to the door.", "The shepherd boy takes off his parka and drops it on the floor.", "The shepherd boy waves at the window while he smiles."])):
        sahneler = a.giysi_hafizasi(" ||| ".join(f"{kisi} {YER} {ikinci + ' ' if kisi != tarif else ''}{s} {KAMERA} {STIL}" for s in isler)).split(" ||| ")
        _, bas, ozel, _, _ = k.yerlere_ayir(sahneler)
        c = k.ikinci_ayir(sahneler)[1]
        montlu, tamam = (mont, kalan) if kisi == tarif else ("parka", f"{k.ALTINA_UST}, {k.ALTINA_ALT} and snow boots")
        for i in (1, 2):
            yeni = k.cikani_yaz(bas, ozel[i], c[i])
            assert tamam in (yeni[0] if kisi == tarif else yeni[2]) and k.cikani_yaz(*yeni)[::2] == yeni[::2]
        klip = h.hareket_metni(sahneler)
        _, cizimler = _uret(tmp_path / montlu, monkeypatch, sahneler, lambda no, kod: [(1, 0)])
        metinler = [*(klip[s] for s in sahneler[1:]), *(m for m, _, _ in cizimler), *yazilan]
        assert any(m.startswith("Dress the ") for m in metinler)
        for m in metinler:
            for giyilen in re.findall(r"\b(?:wearing|wears|dressed in|is in|Dress the [\w ]+? in)\s+((?!nothing of)[^.]*)", m):
                assert k._UST_GIYSI.search(giyilen) or "headscarf" in giyilen, m


def test_hayvanin_ve_atkinin_altina_kazak_yazilmaz():
    ayi, adam = "A brown bear, wearing a red coat and a hat.", "A man of forty, wearing a red scarf and boots."
    assert k.montsuz_tarif(ayi, "coat") == "A brown bear, wearing a hat."
    assert k.montsuz_tarif(adam, "scarf") == "A man of forty, wearing boots."


def test_cikan_montun_rengi_olay_cumlesinde_yazilir():
    """Tarifinden düşünce rengi de düşüyordu: "takes off her raincoat" yazan çocuğun elindeki sarı yağmurluk siyah çizildi."""
    kiz = "A girl of nine with blonde braids, wearing a yellow raincoat and red rubber boots."
    assert k.cikani_yaz(kiz, "She takes off her raincoat and shakes it. The raincoat drips.")[1].startswith(
        "She takes off her yellow raincoat and shakes it. The girl is in a plain grey")
    assert "The yellow raincoat hangs on the fence." in k.cikani_yaz(kiz, "The raincoat hangs on the fence. The girl is without the raincoat.")[1]
    assert "his long navy coat around" in k.cikani_yaz(f"{BEKCI} {YER}", "He takes off his long navy coat and wraps his long navy coat around the boy.")[1]
    assert "hangs his long navy coat on the coat rack." in k.cikani_yaz(f"{BEKCI} {YER}", "He takes off his coat. He hangs his coat on the coat rack.")[1]
    ikisi = k.cikani_yaz(f"{BEKCI} {YER}", "He takes off his coat.", "the porter, a man of thirty with a brown coat, a blue shirt and black trousers.")[1]
    assert "takes off his coat." in ikisi           # iki kişinin de paltosu var: hangisinin olduğu belli değil


# --- 31 Aralık 2026, b5t229ac: düşünülen kız sahnede, görülen el hiçbir karede, kayış üç sahnede üç biçimde ---
BABA = "A man in his mid-forties, lean and weathered, short graying hair with a thin beard, wearing a faded charcoal work shirt with a bright green leather strap across his chest, and dark trousers."
KIZ = "Second character: the Mira, 5-year-old girl with short brown hair, wearing a tiny red sweater and muddy shoes."
KAYISLI = "a bright green leather strap running in one single diagonal line over the outside of his clothes from one shoulder down to the opposite hip"
TAVAN = "A cramped attic room, wooden beams darkened by age."


def baba(*isler):
    """(ikinci kişi yazılı mı, iş) çiftleri; son sahnede kız her zaman var."""
    return " ||| ".join(" ".join(x for x in (BABA, TAVAN, KIZ if kiz else "", s, STIL) if x) for kiz, s in (*isler, (True, "Mira hugs him.")))


def isi(prompt, no=0):
    s = prompt.split(" ||| ")[no]
    return s[s.index(TAVAN) + len(TAVAN) + 1:-len(STIL) - 1]


@pytest.mark.parametrize("is_, kalan", [
    ("He lifts the axe. He thinks of Mira, his daughter, trapped above.", "He lifts the axe."),
    ("He lifts the axe and thinks of Mira.", "He lifts the axe."),
    ("He hears Mira's voice behind the wall. He presses his ear to the wood.", "He presses his ear to the wood."),
    ("Mira’s voice echoes from above. He climbs onto the table.", "He climbs onto the table."),
    ("Mira waits upstairs. He hammers at the boards.", "He hammers at the boards.")])
def test_yalniz_anilan_kisi_sahneye_girmez(is_, kalan):
    f = a.sahne_hafizasi(baba((True, is_)))
    assert isi(f) == kalan and "Second character" not in f.split(" ||| ")[0]
    assert isi(f, 1) == f"{KIZ} Mira hugs him."
    assert a.sahne_hafizasi(f) == f


@pytest.mark.parametrize("is_", [
    "He calls for Mira. Mira runs to him.", "He looks for the girl. She hides behind the door.", "Mira is trapped under the beam. He lifts the beam.", "He looks for Mira under the table and she giggles.",
    "He hears a faint cry. Mira's small hand clutches his wrist.", "He holds a photo of Mira. He wipes the dust from it.", "He thinks of Mira.", "He and Mira climb the ladder.", "He lifts the axe. He hears Mira giggling beside him."])
def test_sahnedeki_kisi_kalir(is_):
    assert isi(a.sahne_hafizasi(baba((True, is_)))) == f"{KIZ} {is_}"


def test_ikinci_kisi_cikinca_ucuncu_ikinci_olur():
    kopek = "Third character: the old neighbour, a woman of seventy with white hair, wearing a blue coat."
    f = a.sahne_hafizasi(baba((True, f"{kopek} He thinks of Mira. The old neighbour hands him the axe.")))
    assert isi(f) == f"{kopek.replace('Third', 'Second')} The old neighbour hands him the axe."


KIZIN_ELI = "a small child's hand in the sleeve of a tiny red sweater"
BAKAR = "palm open, and he has turned his head and stares at the small hand"


@pytest.mark.parametrize("is_, kalan", [
    ("He spots a small hand reaching through the broken beam gap. A close-up shot pushes in.",
     f"Through the broken beam gap {KIZIN_ELI} reaches out toward his face, {BAKAR}. His own arms are down, outside the frame. A close-up shot pushes in."),
    ("He spots a small hand reaching through the gap. He takes it. A close-up shot pushes in.",               # kendi eli de işin içinde
     f"Through the gap {KIZIN_ELI} reaches out toward his face, {BAKAR}. He takes it. A close-up shot pushes in."),
    ("The water rises and he sees a small hand reaching for the ledge.", f"The water rises and {KIZIN_ELI} reaches for the ledge right in front of him, {BAKAR}."),
    ("He sees a hand waving above the crowd, then he runs.",                                                   # kimin eli belli değil
     "Above the crowd a hand waves close to him, palm open, and he has turned his head and stares at the hand, then he runs."),
    ("He notices an old hand coming out of the dark as he turns.", "Out of the dark an old hand reaches out toward him, palm open, and he has turned his head and stares at the hand as he turns.")])
def test_gorulen_el_karede_yazilir(is_, kalan):
    f = a.sahne_hafizasi(baba((False, is_)))
    assert isi(f) == kalan and a.sahne_hafizasi(f) == f


BALTA = "Key object: the axe, a heavy steel-head axe with a green wooden handle."


@pytest.mark.parametrize("devami, esyali", [
    ("The green strap on his axe glints. A close-up shot pushes in.", False),       # portresi verilen baltayı uzanan el tutuyordu
    ("He grips the axe. A close-up shot pushes in.", True), ("The green strap on his axe glints. A wide shot of the attic.", True)])
def test_yakin_planda_kullanilmayan_esya_uzanan_ele_gecmez(devami, esyali):
    f = a.sahne_hafizasi(baba((False, f"{BALTA} He spots a small hand reaching through the gap. {devami}"), (False, f"{BALTA} He lifts the axe."))).split(" ||| ")
    assert (BALTA in f[0]) == ("axe" in f[0]) == esyali and BALTA in f[1] and f[0].startswith(BABA.split(", wearing")[0]) and KAYISLI in f[0]


@pytest.mark.parametrize("is_", ["He sees the hand of the clock moving to twelve.", "He sees his hand reaching for the rope.", "He notices a robot arm waving above the belt.", "He spots a small boat drifting.",
                                 "Kneeling in the mud, he sees a small hand reaching through the bars."])
def test_baska_eller_oldugu_gibi_kalir(is_):
    assert isi(a.sahne_hafizasi(baba((False, is_)))) == is_


def test_ikinci_kisi_yaziliysa_eli_ayri_yazilmaz():
    assert isi(a.sahne_hafizasi(baba((True, "He spots a small hand reaching through the gap. Mira smiles.")))) == f"{KIZ} He spots a small hand reaching through the gap. Mira smiles."


def test_capraz_kayisin_iki_ucu_butun_sahnelerde_ayni_yazilir():
    f = a.sahne_hafizasi(baba((False, "He lifts the axe.")))
    assert [s.count(KAYISLI) for s in f.split(" ||| ")] == [1, 1] and "across his chest" not in f


@pytest.mark.parametrize("tarif", [
    "He pulls the strap across his chest and buckles it.", "A dog with a red strap across its chest.", "A shirtless warrior with a leather baldric across his chest.",
    "A soldier wearing a leather bandolier over his chest from the left shoulder to the right hip."])
def test_hareket_hayvan_ve_ciplak_gogus_kayisina_dokunulmaz(tarif):
    assert a.kayisi_belli(tarif) == tarif


def test_uretimin_cagirdigi_giysi_hafizasi_bu_kurallari_da_uygular():
    f = a.giysi_hafizasi(film("He kneels in the snow. He thinks of the lost boy.", VERIR, "The lost boy smiles."))
    assert COCUK not in f.split(" ||| ")[0] and "thinks of" not in f and ekler(f) == [[], [], [MONTSUZ, SARILI]]
    assert a.giysi_hafizasi(f) == f


KIYI = ("A young boy, about ten, short messy black hair, wearing a linen shirt. Exterior of a quiet riverbank, damp wooden planks form a ramp for the heavy boat. The water glistens "
        "under a pale grey sky, and the soft firelight from a nearby hearth flickers on the wet wood. The shore lies on the left, the modest timber shed stands on the right.")
KIYI_STILI = "Real live-action period film frame, natural film grain."


BALIKCI = ("A man in his forties, medium-built, tanned skin, short salt-and-pepper hair, wearing {ust}, rugged denim overalls, and scuffed brown leather boots{son}. The small wooden dock stretches "
           "over rippling water under a pale blue sky. The boat lies on the left, the dock stands on the right.")
SERITLI, YAKALI = "a faded navy work shirt with a single amber stripe on the left cuff", "a faded navy work shirt with a solid amber collar"


def _balikci(ust, *isler, son=""):
    return " ||| ".join(f"{BALIKCI.format(ust=ust, son=son)} {x} {KIYI_STILI}" for x in isler)


BEZ, TAHTA = "He presses the wet cloth into the crack.", "He slides a heavy board over the cloth, his collar damp."


def test_mansetteki_serit_butun_sahnelerde_yakaya_gecer():
    f = a.giysi_hafizasi(_balikci(SERITLI, BEZ, TAHTA))
    assert f == _balikci(YAKALI, BEZ, TAHTA) and a.giysi_hafizasi(f) == f


@pytest.mark.parametrize("ust, son, yeni", [
    ("a short-sleeved navy cotton shirt with a stiff collar", "; one single bright amber stripe on his shirt sleeve", "a short-sleeved navy cotton shirt with a stiff bright amber collar"),
    ("a wool coat with brass buttons", ", and one small brick red patch on his right sleeve, the only color not found in nature", "a wool coat with a solid brick red collar and brass buttons"),
    ("a grey shirt with a red stripe around the left cuff and a wide flat collar", "", "a grey shirt with a wide flat red collar"),
    ("a plain grey shirt", ". One single mustard yellow band around his left cuff", "a plain grey shirt with a solid mustard yellow collar"),
    ("a plain grey shirt", ". He has one thin teal stripe on the edge of his right sleeve", "a plain grey shirt with a solid teal collar")])
def test_isaret_nerede_yazilirsa_yazilsin_giysinin_yakasi_olur(ust, son, yeni):
    assert a.giysi_hafizasi(_balikci(ust, BEZ, TAHTA, son=son)) == _balikci(yeni, BEZ, TAHTA)


@pytest.mark.parametrize("ust, son", [
    ("a navy jumpsuit with a high collar", "; one single violet stripe on her left shoulder"),                 # omuzdaki üç filmde de yerinde kaldı
    ("a navy shirt with a white collar", ", and a red stripe on his left sleeve"),                              # yakanın rengi var
    ("a navy shirt with a red stripe on the left cuff, a grey wool scarf", ""),                                 # boynu örtülü
    ("a fitted white pressure suit, a clear round bubble helmet with a dark neck ring", ", and one bright orange stripe on his left sleeve"),
    ("a blue t-shirt with a red stripe on the left sleeve", ""), ("a brown leather apron", ", a teal stripe on his left sleeve"),      # yakası yok
    ("a yellow raincoat with a torn left cuff", ""), ("a navy shirt with amber stripes on both sleeves", "")])
def test_yakaya_gecemeyen_isaret_oldugu_gibi_kalir(ust, son):
    f = _balikci(ust, BEZ, TAHTA, son=son)
    assert a.isaretler_yakada(f.split(" ||| ")) == f.split(" ||| ")


@pytest.mark.parametrize("is_", ["He wipes his brow with his cuff.", "The amber stripe catches the light as he rows."])
def test_sahnenin_anlattigi_isaret_ve_manset_yerinde_kalir(is_):
    assert a.giysi_hafizasi(_balikci(SERITLI, BEZ, is_)) == _balikci(SERITLI, BEZ, is_)


def test_yanindakinin_manseti_de_yakaya_gecer():
    oglu = "Second character: the boy, a thin ten-year-old boy in a green jacket with an orange stripe on the left sleeve and grey trousers."
    f = a.isaretler_yakada(_balikci("a grey shirt", f"{oglu} The boy waves.", TAHTA).split(" ||| "))
    assert "a green jacket with a solid orange collar and grey trousers." in f[0] and "stripe" not in " ".join(f)


def _kiyi(bas, *isler):
    return " ||| ".join(f"{bas} {x} {KIYI_STILI}" for x in isler)


def test_disaridaki_ocak_yerdeki_atestir():
    """bvjcs0b9 (31 Aralık 21:00): dışarıda "nearby hearth" yazınca ateş kayığın içinde ve kalasların üstünde yandı."""
    metin = _kiyi(KIYI, "He shoves the boat, a soft glow from the hearth on his cheek.", "He rests. The shoreline stretches behind, the hearth light now amber.", "He smiles by the hearth.")
    yeni = a.giysi_hafizasi(metin)
    assert "hearth" not in yeni and a.giysi_hafizasi(yeni) == yeni
    assert yeni.count("and a small fire burns in a ring of stones on the ground beside the shed. The shore lies on the left") == 3
    assert "a soft glow from the fire on his cheek" in yeni and "the firelight now amber" in yeni and "He smiles by the fire." in yeni


@pytest.mark.parametrize("eski, yeni", [
    ("Exterior of a quiet riverbank", "Interior of a small fishing hut"),               # evin içindeki ocak yerindedir
    ("Exterior of a quiet riverbank", "Exterior of a blacksmith's open yard"),          # demircinin ocağı ateş çemberi değildir
    ("nearby hearth", "nearby campfire")])                                              # yeri zaten dışarısı olan ateş
def test_yerindeki_atese_dokunulmaz(eski, yeni):
    metin = _kiyi(KIYI.replace(eski, yeni), "He shoves the boat.", "He rests.", "He smiles.")
    assert a.giysi_hafizasi(metin) == metin


def test_yaninda_yapi_yoksa_ates_birkac_adim_otededir():
    metin = _kiyi(KIYI.replace("the modest timber shed stands on the right", "the reeds sway on the right"), "He shoves the boat.", "He rests.", "He smiles.")
    assert a.giysi_hafizasi(metin).count("on the ground a few steps away.") == 3


@pytest.mark.parametrize("dunya", [
    "Exterior of a snowy village street at night. The light of the fireplace spills from the cottage window onto the snow.",
    "Exterior of a snowy village street at night. The glow of the hearth pours through the open door.",
    "Exterior of a ruined village under a grey sky. An old stone hearth stands in the grass."])
def test_evin_ocagina_ve_harabedekine_dokunulmaz(dunya):
    metin = _kiyi(f"A young boy, short black hair, wearing a linen shirt. {dunya}", "He walks on.", "He stops by the hearth.", "He smiles.")
    assert a.giysi_hafizasi(metin) == metin


def test_iceri_girince_ocak_evin_ocagidir():
    f = a.giysi_hafizasi(_kiyi(KIYI, "He warms his hands at the hearth.", "He enters the hut and sits by the fireplace.", "He sleeps by the fireplace.")).split(" ||| ")
    assert "at the fire." in f[0] and "sits by the fireplace." in f[1] and "sleeps by the fireplace." in f[2]
    assert all("a small fire burns in a ring of stones" in s for s in f)


def test_ates_cumlesi_basta_ise_buyuk_harfle_baslar():
    bas = "A young boy, short black hair, wearing a linen shirt. Exterior of a quiet beach. The warm glow from a nearby hearth lights the sand. The sea lies on the left, the hut stands on the right."
    f = a.giysi_hafizasi(_kiyi(bas, "He walks on.", "He stops.", "He smiles."))
    assert f.count("Exterior of a quiet beach. A small fire burns in a ring of stones on the ground beside the hut. The sea") == 3
