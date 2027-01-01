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
    assert a.giysi_hafizasi(film(*isler)) == a.paltosu_belli(film(*isler))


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
    kopek = "Third character: the old neighbour, a woman of seventy with white hair, wearing a blue cardigan."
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


UCAR = "A gust of wind blows and his red cap flies away."
KEPSIZ = "The guard is without the cap."


@pytest.mark.parametrize("anar", ["The lost boy tugs at the brim of his cap.", "Snow settles on his red cap.", "The lost boy pats the guard's cap."])
def test_basinda_anlatilan_kep_geri_gelmis_sayilir(anar):
    f = a.giysi_hafizasi(film(UCAR, "He looks at the clock.", anar, "He smiles at the lost boy."))
    assert ekler(f) == [[], [KEPSIZ], [], []] and a.giysi_hafizasi(f) == f


@pytest.mark.parametrize("anar", ["The lost boy picks up his cap.", "The lost boy pats his cap on the ground.", "The lost boy chases his cap down the platform.", "The cap lands on the rails."])
def test_baskasinin_elindeki_ya_da_yerdeki_kep_basa_donmez(anar):
    assert ekler(a.giysi_hafizasi(film(UCAR, "He looks at the clock.", anar, "He smiles at the lost boy."))) == [[], [KEPSIZ], [KEPSIZ], [KEPSIZ]]


@pytest.mark.parametrize("uzatir", ["The lost boy hands him his cap.", "The lost boy finds the cap and gives it to the guard.", "The boy brings the red cap back to him."])
def test_sahibine_uzatilan_kep_cocugun_basinda_kalmaz(uzatir):
    f = ekler(a.giysi_hafizasi(film(UCAR, "He looks at the clock.", uzatir, "He smiles at the lost boy.")))
    assert f == [[], [KEPSIZ], [], []]


# 80. tur, 3. film: "She puts the cap on his head, crooked." sonrasında yine "The grandfather is without the cap." yazılıyordu
DEDE = ("A grandfather, a man in his 70s, short gray beard, wearing a brown wool jacket and a flat gray cap. A quiet village street with stone houses, in daylight. "
        "Second character: the girl, a girl about eight, long black braids, wearing a red dress. {} Natural film grain.")
DEDE_KEPSIZ, KIZDA = "The grandfather is without the cap.", "The flat gray cap is set on the girl's head."


def _dede(*isler):
    f = a.giysi_hafizasi(" ||| ".join(map(DEDE.format, isler)))
    assert a.giysi_hafizasi(f) == f
    return [[c for c in (DEDE_KEPSIZ, KIZDA, "The girl wears the cap.") if c in s] for s in f.split(" ||| ")]


@pytest.mark.parametrize("giyer", [
    "She puts the cap on his head, crooked.", "She picks up the cap and puts it on his head.", "The girl catches the cap. She puts it back on his head.", "The girl sets the gray cap on the grandfather's head.",
    "She pulls the cap down over his ears.", "The grandfather puts the cap back on.", "He puts the cap on.", "He picks up the cap. He takes a breath and puts it on."])
def test_basina_geri_giyilen_kasket(giyer):
    assert _dede("The wind blows the cap off his head.", giyer, "He smiles at the girl.") == [[], [], []]


@pytest.mark.parametrize("olmaz", ["She puts the cap in his hand.", "She puts the cap on his lap.", "She puts the cap on the table.", "She puts the cap on his head, but the wind snatches it away.", "The girl puts on a blue cap of her own."])
def test_basina_konmayan_kasket_geri_gelmez(olmaz):
    assert _dede("The wind blows the cap off his head.", olmaz, "He smiles at the girl.") == [[], [DEDE_KEPSIZ], [DEDE_KEPSIZ]]


@pytest.mark.parametrize("giyer", ["She puts the cap on her own head.", "She puts the cap on her head.", "He puts the cap on her head."])
def test_kizin_basina_gecen_kasket_onda_kalir(giyer):
    """Rengi de yazılır; "The girl wears the cap." ikinci bir kasket çizdirmesin diye düşer."""
    assert _dede("The wind blows the cap off his head.", giyer, "He smiles at the girl.") == [[], [DEDE_KEPSIZ, KIZDA], [DEDE_KEPSIZ, KIZDA]]


def test_ayni_sahnede_geri_giyilen_kasket():
    assert _dede("The grandfather takes off his cap. The girl puts the cap back on his head.", "He looks at the sky.", "He smiles at the girl.") == [[], [], []]
    assert _dede("The wind blows the cap off his head, and the girl puts it back on his head.", "He looks at the sky.", "He smiles at the girl.") == [[], [], []]


KOPEK = " Third character: the dog, a shaggy brown dog with floppy ears."


@pytest.mark.parametrize("giyer, kimde", [
    ("The dog leaps onto the platform with the cap in its mouth. She puts the cap on his head, crooked.", []), ("The dog drops the cap at her feet. She picks it up. She puts it back on his head.", []),
    ("She puts the cap on its head.", [DEDE_KEPSIZ, "The flat gray cap is set on the dog's head."]), ("She puts the cap on the dog's head.", [DEDE_KEPSIZ, "The flat gray cap is set on the dog's head."])])
def test_sahnede_kopek_de_varken_kasket_kimin_basinda(giyer, kimde):
    """80. tur: "his head" hem dedeye hem cinsi yazılmayan köpeğe uyuyor, kim olduğu belirsiz kalıyordu. "Its head" kızın başı sanılıyordu."""
    f = a.giysi_hafizasi(" ||| ".join(DEDE.replace(" {}", KOPEK + " {}").format(x) for x in ("The wind blows the cap off his head.", giyer, "He smiles at the dog.")))
    assert ekler(f) == [[], kimde, kimde] and a.giysi_hafizasi(f) == f


@pytest.mark.parametrize("giyer", ["The boy wraps the coat around the guard's shoulders.", "The guard takes the coat and puts it on.", "The guard wears the coat again."])
def test_geri_giyilen_palto_cocukta_kalmaz(giyer):
    assert ekler(a.giysi_hafizasi(film(VERIR, giyer, "He smiles at the lost boy."))) == [[], [], []]


KARGA, KEDI = "the crow, a small black crow with shiny eyes", "the kitten, a tiny grey kitten"
KORKULUK = ("A scarecrow, a tall straw figure with button eyes, wearing a patched brown coat and a wide straw hat. A snowy cornfield at dusk. Second character: {}. {} Natural film grain.")


@pytest.mark.parametrize("kim, sarar, cikti", [
    (KARGA, "He bends over and wraps his coat around the crow. Ice grains bounce off his hat. His straw hands hold the lapels shut. Two shiny eyes peek out between the buttons.", []),
    (KEDI, "He wraps his coat around the kitten and holds it close.", []), (COCUK[18:-1], "He wraps his coat around them both.", []),
    (KARGA, "He takes off his coat and wraps it around the crow.", ["The scarecrow is without the coat.", "The patched brown coat is wrapped around the crow's shoulders."]),
    (KARGA, "He puts his hat on the crow's head.", ["The scarecrow is without the hat.", "The wide straw hat is set on the crow's head."]),
    (COCUK[18:-1], "He wraps his coat around the lost boy.", ["The scarecrow is without the coat.", "The patched brown coat is wrapped around the boy's shoulders."])])
def test_paltosunun_icine_aldigi_ufak_hayvanla_paltolu_kalir(kim, sarar, cikti):
    """82. tur: korkuluk paltosunu çıkarmadan kargayı içine aldı, sonraki sahnede paltosuz, karga paltolu yazıldı."""
    f = a.giysi_hafizasi(" ||| ".join(KORKULUK.format(kim, x) for x in ("He stands in the wind.", sarar, "The storm passes and he looks at the sky.")))
    assert ekler(f) == [[], [], cikti] and a.giysi_hafizasi(f) == f


def test_cocuga_sarilan_paltoya_dokunmak_onu_sahibine_dondurmez():
    assert ekler(a.giysi_hafizasi(film(VERIR, "The lost boy tugs at his coat.", "He smiles at the lost boy."))) == [[], [MONTSUZ, SARILI], [MONTSUZ, SARILI]]


@pytest.mark.parametrize("is_, alan", [
    ("He wraps his coat around the shivering boy.", "boy"), ("He wraps his coat around the boy's thin shoulders.", "boy"), ("He drapes his coat over the shoulders of the boy.", "boy"),
    ("He sets his coat on top of the little boy's back.", "boy"), ("He wraps his coat around both of the boy's shoulders.", "boy"), ("He gives the small boy his coat.", "boy"),
    ("He hands his coat to the boy and looks at the sky.", "boy"), ("He throws his coat over the sleeping boy while the wind howls.", "boy"), ("He wraps his coat around him.", "boy"),
    ("He puts his coat on the ground and comes closer without looking at the boy.", ""), ("He puts his coat on the ground and pats the boy.", ""), ("He lays his coat over the chair beside the boy.", ""),
    ("He puts his coat on the table in front of the boy.", ""), ("He puts his coat on the boy's bed.", ""), ("He hands his coat to the boy's mother.", "")])
def test_giysiyi_ancak_uzerine_konan_ya_da_eline_verilen_kisi_alir(is_, alan):
    assert a._alan(is_, "coat", "guard", {"guard": "", "boy": ""}) == alan


def test_iki_kisiye_birden_sarilan_palto_birine_yazilmaz():
    kisiler = {"guard": "", "boy": "", "girl": ""}
    assert a._alan("He wraps his coat around the boy and the little girl.", "coat", "guard", kisiler) == "" and a._alan("He wraps his coat around the boy and the wind drops.", "coat", "guard", kisiler) == "boy"


def test_yere_birakilan_sapka_ayinin_basina_gecmez():
    bas = ("A mother bear, a huge brown bear. A pine forest clearing with tall trees, in daylight. Second character: the forester, a woman in her 30s, wearing a green jacket and a hat. {} Natural film grain.")
    f = a.giysi_hafizasi(" ||| ".join(map(bas.format, (
        "The bear stands. The forester watches the bear.", "She puts her hat on the ground and comes closer without looking at the bear.", "The bear walks. The forester follows the bear."))))
    assert "The forester is without the hat." in f.split(" ||| ")[2] and "bear's head" not in f


KIYI = ("A young boy, about ten, short messy black hair, wearing a linen shirt. Exterior of a quiet riverbank, damp wooden planks form a ramp for the heavy boat. The water glistens "
        "under a pale grey sky, and the soft firelight from a nearby hearth flickers on the wet wood. The shore lies on the left, the modest timber shed stands on the right.")
KIYI_STILI = "Real live-action period film frame, natural film grain."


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


@pytest.mark.parametrize("eski, yeni", [
    ("A man, lean build, wearing a long dark brown wool coat with a teal collar.", "A man, lean build, wearing a long single-breasted dark brown wool coat with a teal collar."),
    ("A man wearing an orange wool coat, a red cap.", "A man wearing a single-breasted orange wool coat, a red cap."),
    ("A man wearing a white shirt, black trousers, a heavy grey overcoat and boots.", "A man wearing a white shirt, black trousers, a heavy single-breasted grey overcoat and boots.")])
def test_paltonun_dugme_duzeni_yazilir(eski, yeni):
    """cy4ya4ut (1 Ocak 15:00): aynı palto iki sahnede tek, üçüncüde çift sıra düğmeliydi."""
    assert a.paltosu_belli(eski) == yeni == a.paltosu_belli(yeni)


@pytest.mark.parametrize("metin", [
    "A man wearing a yellow raincoat.", "A man wearing a beige trench coat.", "A cat with a smooth dark grey coat.", "A man wearing a long fur coat.", "A doctor wearing a white lab coat.", "A man wearing a long coat with brass buttons.",
    "A man wearing a double-breasted navy coat.", "A man wearing a long black hooded coat.", "A man wearing a thin coat of dust.", "He puts on a coat."])
def test_dugmesi_baska_paltoya_ve_tuye_dokunulmaz(metin):
    assert a.paltosu_belli(metin) == metin


KEMAL = "A man in his late sixties, short white hair, lean build, wearing a gray jacket and dark trousers."
KENT = "The ancient stone gate stands at the edge of a narrow cobblestone street, its massive arches dark gray with mossy green veins."
TORUN = "Second character: the grandson, a boy of about ten, messy brown hair, wearing a light blue shirt."
KAPALI, ACIK = "The arch is completely closed off by a pair of shut dark oak doors with black iron bands, like a solid wooden wall.", "One of the two dark oak doors with black iron bands in the arch of the gate"
YAN_YANA = "He and the grandson stand side by side right at the doors, both facing the wood with their palms flat on it, seen from behind at an angle."


def _kapi(*isler, dunya=KENT):
    f = a.sahne_hafizasi(" ||| ".join(f"{KEMAL} {dunya} {TORUN} {x} Medium wide shot, eye-level. Natural film grain." for x in isler))
    assert a.sahne_hafizasi(f) == f
    return f.split(" ||| ")


def test_itilen_tas_kapinin_kanadi_vardir():
    """cy4ya4ut: ana görselde boş bir kemer vardı, Kemal kapı yerine torununu itti, üçüncü sahnede başka bir kapı çıktı."""
    f = _kapi("He thrusts his shoulder against the massive stone gate, his grandson beside him.", "He shifts his grip. Gate groans louder.", "The gate now stands ajar, revealing a dark interior.", "He walks through the gate.")
    assert all(f"veins. {KAPALI}" in s for s in f)
    assert f"against the shut oak doors of the massive stone gate, his grandson beside him. {YAN_YANA}" in f[0]
    assert ACIK not in f[0] + f[1] and f"{ACIK} now stands ajar, revealing a dark interior." in f[2] and f"He walks through the gate. {ACIK} stands open." in f[3]


def test_iterken_acilan_kapi_kapali_yazilmaz_yakin_cekimde_arkasi_donmez():
    f = _kapi("He looks up at the gate.", "He pushes the heavy gate open with both hands.", "He smiles.")
    assert "He pushes the oak doors of the heavy gate open with both hands, facing the wood with both palms flat on it, seen from behind at an angle." in f[1] and f"{ACIK} now stands ajar." in f[1]
    assert "leans against the shut oak doors of the gate, facing the wood with one palm flat on it, seen" in _kapi("He shifts his grip on the book and leans against the gate.", "He breathes.", "He smiles.")[0]
    assert "seen from behind" not in "".join(_kapi("He leans against the gate. Close-up of his face.", "He breathes.", "He smiles."))


@pytest.mark.parametrize("dunya, isler", [
    (KENT, ("He looks up at the gate.", "A guard waves from the wall.", "He smiles.")),                                                                # kimse itmiyor
    (KENT, ("He walks through the gate.", "He looks back.", "He pushes the gate.")),                                                                   # kapı açık
    (KENT.replace("stone gate", "stone gate with two bronze doors"), ("He pushes the gate.", "He pushes harder.", "The gate opens.")),                 # kanadı yazılı
    ("The garden gate stands at the end of the path.", ("He pushes the gate.", "He pushes harder.", "The gate opens."))])
def test_kanadi_belli_ya_da_acik_kapiya_dokunulmaz(dunya, isler):
    assert not [s for s in _kapi(*isler, dunya=dunya) if "oak" in s]


DURUS = "facing the wood with both palms flat on it, seen from behind at an angle"


def test_nesnesi_yazilmayan_itis_onceki_kapiyadir():
    """cy4ya4ut'un ikinci sahnesi: "his book sliding down his shoulder as he leans harder" kitapla yürüyen adam çizdirdi."""
    f = _kapi("He thrusts his shoulder against the massive stone gate.", "He leans harder, jaw set.", "He pushes harder and the gate swings open.", "He leans harder on his cane.")
    assert f"He leans harder against the shut oak doors of the massive stone gate, jaw set, {DURUS}." in f[1]
    assert f"He pushes harder against the oak doors of the massive stone gate, {DURUS}, and one of the two dark oak doors with black iron bands in the arch of the gate now stands ajar." in f[2]
    assert "He leans harder on his cane." in f[3]


def test_kapatilan_kapi_once_aciktir():
    """Hitit kapısı (denetimin 84. turu): "He pushes the gate shut" önceden kapalı yazılıyordu."""
    f = _kapi("He looks at the hill.", "He pushes the gate shut with his shoulder.", "He pushes the gate closed again.", "He smiles.")
    assert f"{ACIK} stands open." in f[0] and all(ACIK not in s for s in f[1:])
    assert f"He pushes the last open oak door of the gate shut with his shoulder, {DURUS}." in f[1] and "He pushes the oak doors of the gate closed again" in f[2]


def test_acilip_kapanan_kapi():
    f = _kapi("He pushes the gate open.", "He waits.", "The gate slams shut in the wind.", "He smiles.")
    assert f"{ACIK} now stands ajar." in f[0] and f"{ACIK} stands open." in f[1] and "The last open oak door of the gate slams shut in the wind. Medium" in f[2] and ACIK not in f[2] + f[3]


@pytest.mark.parametrize("bekler", ["The gate will not open.", "The gate never opens.", "He pushes, but the gate does not open."])
def test_acilmayan_kapi_acik_yazilmaz(bekler):
    assert not [s for s in _kapi("He leans against the gate.", bekler, "He sits down.") if ACIK in s]


TUCCAR = "A merchant in his fifties, short grey beard, wearing a long white robe and a blue turban. A dusty market street at noon."
YALINAYAK = "Second character: the boy, a child of about eight, short black hair, wearing a yellow tunic and brown leather sandals."


def _sandal(giyis, verir="The boy takes off his sandals and offers them."):
    f = a.giysi_hafizasi(" ||| ".join(f"{TUCCAR} {YALINAYAK} {x} Medium wide shot, eye-level. Natural film grain."
                                      for x in ("The boy walks beside the merchant.", verir, "The merchant looks at the boy.", giyis, "The boy smiles at the merchant.")))
    assert a.giysi_hafizasi(f) == f
    return f.split(" ||| ")[3:]


@pytest.mark.parametrize("giyis", [
    "The merchant sets the sandals in front of the small feet. He puts them on without stopping.", "The merchant sets the sandals down. The boy steps into them.", "The merchant sets the sandals down. He slides his feet into them.",
    "The merchant kneels with the sandals. The boy giggles. He puts them on."])
def test_geri_giyilen_sandal_sahibinindir(giyis):
    """Timbuktu (denetimin 95. turu): çocuk sandalını hem giyiyor hem "The boy is without the sandals." yazıyordu."""
    assert not [s for s in _sandal(giyis) if "without the sandals" in s or "merchant wears" in s]


@pytest.mark.parametrize("giyis, verir", [
    ("The merchant sets the sandals down. The merchant puts them on.", ""), ("The merchant picks up the sandals. He puts them on.", ""), ("The boy offers the sandals to the merchant. He puts them on.", ""),
    ("The sandals gleam. He puts them on.", "The boy takes off his sandals and gives them to the merchant.")])
def test_sandali_tuccar_giyerse_omzuna_sarilmaz(giyis, verir):
    f = _sandal(giyis, *filter(None, [verir]))
    assert all("The boy is without the sandals." in s and "wrapped around" not in s for s in f) and "The merchant wears the brown leather sandals." in f[1]


def test_sapka_iki_cumle_once_ciksa_da_geri_giyilir():
    bas = f"A guard in his fifties, short grey beard, wearing a navy coat and a red cap. A snowy gate at dusk. {YALINAYAK}"
    f = a.giysi_hafizasi(" ||| ".join(f"{bas} {x} Medium wide shot, eye-level. Natural film grain." for x in ("The guard takes off his cap. The boy laughs. He puts it back on.", "The guard laughs.", "The boy smiles.")))
    assert "without the cap" not in f


GRIOT = ("A boy of about eight, short black hair, wearing a yellow tunic and brown leather sandals. A dusty street at noon. Second character: the griot, an old man, white beard, wearing a blue robe. "
         "Third character: the salt merchant, a tall man in his forties, black beard, wearing a white robe and black shoes.")
SAPKALI = f"A guard in his fifties, short grey beard, wearing a long navy coat and a red cap. A snowy gate at dusk. {YALINAYAK}"


def _film(bas, *isler):
    f = a.giysi_hafizasi(" ||| ".join(f"{bas} {x} Medium wide shot, eye-level. Natural film grain." for x in isler))
    assert a.giysi_hafizasi(f) == f
    return f.split(" ||| ")


def test_uc_kisilik_filmde_onune_konan_sandali_sahibi_giyer():
    f = _film(GRIOT, "The child takes off his sandals and offers them.", "They look at the sand.", "The desert man sets the sandals in front of the small feet. He puts them on without stopping.", "They walk away.")
    assert "The boy is without the sandals." in f[1] and "without the sandals" not in f[2] + f[3]


@pytest.mark.parametrize("giyis", ["The merchant puts them on.", "The merchant smiles. He puts them on.", "He puts them on."])
def test_verilen_sandal_alanin_ustunde_kalir(giyis):
    f = _film(GRIOT, "The boy takes off his sandals and gives them to the merchant.", giyis, "The boy and the merchant walk away.")
    assert "The merchant wears the brown leather sandals. The boy is without the sandals." in f[2] and "The boy is without the sandals." in f[1]


@pytest.mark.parametrize("giyis", ["He picks up a stone and puts it down.", "The griot picks up two cups and puts them on the table.", "A stranger steals the sandals. He puts them on and runs."])
def test_baska_seyi_koymak_sandali_giymek_degildir(giyis):
    f = _film(GRIOT, "The boy takes off his sandals and drops them on the sand.", giyis, "The boy and the merchant walk away.")
    assert all("The boy is without the sandals." in s and "wears the" not in s for s in f[1:])


def test_palto_sahneler_sonra_geri_giyilir():
    sarar = "The guard takes off his coat and wraps it around the boy."
    f = _film(SAPKALI, sarar, "The guard laughs.", "He puts it back on.", "The boy smiles.")
    assert "wrapped around the boy's shoulders" in f[1] and "coat is" not in f[2] + f[3] and "without the coat" not in f[2] + f[3]
    f = _film(SAPKALI, sarar, "The boy slips out of it.", "The guard waits.", "The boy smiles.")
    assert all("The guard is without the coat." in s and "wrapped around the boy's" not in s for s in f[1:])
