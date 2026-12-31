"""Islanan kahraman kuruyana kadar ıslak anlatılır (otonom_islak)."""
import sys
from pathlib import Path

import pytest

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "video")]

import otonom_denetci as denetci  # noqa: E402
import otonom_uretim as uretim  # noqa: E402
from otonom_islak import islak_hafizasi, islak_sorusu  # noqa: E402

POSTACI = "A tired postman of fifty, a man with a grey moustache, wearing a dark blue wool jacket and black trousers. A small harbour with a wooden pier and a white shed. "
BALIKCI = "An old fisherman of seventy, a man with a white beard, wearing a green wool cap and a brown canvas jacket. A harbour quay with stacked crates. "
KIZ = "A young baker, a woman of twenty-five with long blonde hair, wearing a red wool coat. A lake shore with a wooden jetty. "
SON = " Real live-action film frame, natural light."
HEPSI = "hair and clothes are soaking wet, dark and heavy with water."


def film(*olaylar, bas=POSTACI):
    yeni = islak_hafizasi(" ||| ".join(f"{bas}{o}{SON}" for o in olaylar))
    assert islak_hafizasi(yeni) == yeni              # ikinci çağrıda bir şey değişmez
    return [x.replace(bas, "").replace(SON, "") for x in yeni.split(" ||| ")]


def test_suya_dusen_sonraki_sahnede_islak_kurulaninca_kuru():
    """Düştüğü sahne kuru başlar; havluyla kurulandığı sahnenin karesinde daha ıslaktır, ondan sonra kurudur. Cümle kamera cümlesinden önce gelir."""
    assert film("He slips and falls into the cold water. Wide shot.", "He sits on a crate, shivering. Medium shot.", "He dries his hair with a towel. Medium shot.", "He smiles. Medium shot.") == [
        "He slips and falls into the cold water. Wide shot.", f"He sits on a crate, shivering. His {HEPSI} Medium shot.", f"He dries his hair with a towel. His {HEPSI} Medium shot.", "He smiles. Medium shot."]
    assert film("She falls into the lake.", "She laughs on the shore.", bas=KIZ)[1] == f"She laughs on the shore. Her {HEPSI}"


@pytest.mark.parametrize("olay", [
    "Soaked, he hauls the rope.", "He runs up the stairs, soaked, legs driving.", "He stands in the rain, soaked to the skin.", "He climbs out of the river onto the bank.", "He is pulled out of the water, dripping wet.",
    "The storm roars as he climbs out of the sea."])
def test_islak_anlatilan_sahnenin_kendisi_de_islak(olay):
    s = film(olay, "He walks home.")
    assert s[0].endswith(f"His {HEPSI}") and s[1] == f"He walks home. His {HEPSI}"


@pytest.mark.parametrize("olay", ["A wave crashes over him.", "Rain soaks his coat.", "He dives off the pier into the green sea.", "He is swept off the deck into the freezing sea.", "He swims toward the boat.",
                                  "The boat capsizes and he falls overboard.", "He stands on the rocks in the pouring rain."])
def test_sonradan_islananin_kendi_sahnesi_kuru_baslar(olay):
    assert film(olay, "He walks home.") == [olay, f"He walks home. His {HEPSI}"]


@pytest.mark.parametrize("olaylar", [
    ("He almost falls into the water.", "He walks home."), ("He jumps into the boat.", "He walks home."), ("He drops the letter into the river.", "He looks up."), ("He stands in the garden, drenched in golden light.", "He walks home."),
    ("Soaked in sweat, he lifts the crate.", "He wipes his sweat-soaked shirt.", "He rests."), ("A wave crashes over her. He runs to her.", "He holds her hand."), ("The rain drenches her garden.", "He walks home."),
    ("He wades into the lake, soaked to the knees.", "He walks home."), ("The boy jumps into the pool.", "He laughs."), ("He falls into the river bank mud.", "He gets up."), ("He falls into bed.", "He sleeps."),
    ("He watches as the boy falls into the river.", "He shouts."), ("He stands in the pouring rain under a black umbrella.", "He walks home."), ("He hears the heavy rain on the roof.", "He sleeps.")])
def test_islanmayan_filme_dokunulmaz(olaylar):
    assert film(*olaylar) == list(olaylar)


@pytest.mark.parametrize("kuru", ["He sits by the stove in dry clothes.", "He changes into a grey sweater.", "The next morning he opens the window.", "Two hours later he drinks tea.", "His hair is dry."])
def test_kuruyunca_ya_da_zaman_atlayinca_durur(kuru):
    assert film("He falls into the river.", kuru, "He drinks tea.") == ["He falls into the river.", kuru, "He drinks tea."]


def test_kahramanin_gorunmedigi_ve_suda_oldugu_sahneye_yazilmaz():
    s = film("He falls into the river.", "The empty boat drifts away.", "He swims under the water.", "Extreme close-up of his hands on the rope.", "He walks home.")
    assert [HEPSI in x for x in s] == [False, False, False, False, True]
    assert film("He falls into the river.", "A leaf floats past. He sits on the bank.")[1].endswith(f"His {HEPSI}")


def test_sapkalinin_yalniz_giysisi_soylenir_ve_sorulur():
    s = film("A huge wave crashes over him.", "He sits down on a crate.", bas=BALIKCI)
    assert s[1] == "He sits down on a crate. His clothes are soaking wet, dark and heavy with water."
    assert islak_sorusu(s[1], BALIKCI) == [("islak", "Are the clothes of the man in this image wet?", True)]


def test_iki_erkekli_sahnede_adiyla_anilan_islanir():
    """Ötekinin adı geçtikten sonra "He" iki erkekten hangisi, belli değildir: o cümle kimseye yazılmaz. Yazılan cümlede kişi adıyla anılır."""
    ikinci = "Second character: the boy, a boy of nine in a red coat. "
    s = film("He falls into the river.", f"{ikinci}The postman hugs the boy.", f"{ikinci}The boy waves. He laughs.", "He stands on the pier.")
    assert s[1].endswith(f"The postman's {HEPSI}") and HEPSI not in s[2] and s[3].endswith(f"His {HEPSI}")
    kadin = film("He falls into the river.", "Second character: the nurse, a woman of thirty in a white coat. The nurse helps him. He coughs.")
    assert kadin[1].endswith(f"His {HEPSI}")


def test_ikinci_kisi_de_islak_kalir():
    """Kurtarma hikâyesi: suya düşen çocuk da, ardından atlayan postacı da ıslaktır; postacının sahnesinde çocuk yoksa çocuk yazılmaz."""
    ikinci = "Second character: the boy, a boy of nine in a red coat. "
    s = film(f"{ikinci}The boy slips and falls into the river. The postman runs.", f"{ikinci}He dives into the river and pulls the boy out of the water.", f"{ikinci}The postman hugs the boy on the pier.",
             "He walks home.", f"{ikinci}The boy dries his hair with a towel.", f"{ikinci}The boy laughs.")
    postaci, cocuk = f"The postman's {HEPSI}", f"The boy's {HEPSI}"
    assert [(postaci in x, cocuk in x, f"His {HEPSI}" in x) for x in s] == [(False, False, False), (False, True, False), (True, True, False), (False, False, True), (False, True, False), (False, False, False)]
    assert islak_sorusu(s[2], POSTACI) == [("islak", "Is the hair of the postman in this image wet?", True), ("islak", "Is the hair of the boy in this image wet?", True)]
    assert film(f"{ikinci}The boy falls into the river.", f"{ikinci}He walks hand in hand with the boy.")[1].endswith(cocuk)
    hemsire = "Second character: the nurse, a woman of thirty in a white coat. "
    s = film(f"{hemsire}She falls into the lake. He runs to her.", f"{hemsire}He pulls her out of the water.", f"{hemsire}She coughs. He holds her hand.")
    assert s[1].endswith(f"The nurse's {HEPSI}") and s[2].endswith(f"The nurse's {HEPSI}") and "postman" not in "".join(s)


@pytest.mark.parametrize("olaylar", [("His dog falls into the river.", "He calls the dog."), ("He wrings out her wet dress.", "He sits down."), ("He drops his soaked glove.", "He sits down.")])
def test_baskasinin_islagi_kahramana_yazilmaz(olaylar):
    assert film(*olaylar) == list(olaylar)


def test_giysi_hafizasiyla_birlikte_ikinci_cagrida_degismez():
    """Islak paltosunu çocuğa veren bekçi: palto çocukta, ikisi de ıslak; giysi cümleleri her çağrıda sona yazıldığı için ıslaklık onların önündedir."""
    from otonom_ayni import giysi_hafizasi
    ikinci = "Second character: the boy, a boy of nine wearing a red sweater and blue jeans. "
    olaylar = [f"{ikinci}The boy falls into the grey sea.", f"{ikinci}He dives into the waves and pulls the boy out of the water.", f"{ikinci}He takes off his soaked jacket and wraps it around the boy's shoulders. Medium shot.",
               f"{ikinci}They sit by the stove. Medium shot.", "He watches the sea."]
    bir = islak_hafizasi(giysi_hafizasi(" ||| ".join(f"{POSTACI}{o}{SON}" for o in olaylar)))
    assert islak_hafizasi(giysi_hafizasi(bir)) == bir
    dort = bir.split(" ||| ")[3]
    assert f"The postman's {HEPSI} The boy's {HEPSI} The postman is without the jacket." in dort and "is wrapped around the boy's shoulders. Medium shot." in dort


def test_yalniz_giysisi_islanan():
    assert film("He opens the door, water dripping from his coat.", "He sits down.")[1].startswith("He sits down. His clothes are soaking wet")
    assert film("His coat is soaked.", "He walks home.") == ["His coat is soaked. His clothes are soaking wet, dark and heavy with water.", "He walks home. His clothes are soaking wet, dark and heavy with water."]
    assert film("He holds the lantern, his wet hair hanging over his eyes.", "He walks home.")[1] == "He walks home. His hair is soaking wet."


@pytest.mark.parametrize("bas", ["A red koi fish with white spots. A garden pond. ", "Two brothers, men of thirty in grey coats. A river bank. ", "A deep sea diver, a man of forty wearing a black wetsuit. A small boat. "])
def test_hayvan_kalabalik_ve_dalgica_dokunulmaz(bas):
    olaylar = ["It falls into the river. He falls into the river. They fall into the river.", "He rests. It rests."]
    assert film(*olaylar, bas=bas) == olaylar


def test_denetciye_sorulur_ve_onarimda_bastan_cizilir():
    ozel = f"He sits on a crate, shivering. His {HEPSI} Medium shot."
    soru = ("islak", "Is the hair of the man in this image wet?", True)
    assert soru in denetci.sahne_sorulari(POSTACI, ozel) and denetci.ESIK["islak"] == 0.35
    assert denetci.onarim_metni(POSTACI, soru) == ""
    assert not any(x[0] == "islak" for x in denetci.sahne_sorulari(POSTACI, "He sits on a crate. Medium shot."))
    assert islak_sorusu(f"He wipes his face with a towel. His {HEPSI}", POSTACI)[0][1] == "Are the clothes of the man in this image wet?"
    assert 'islak: "gorunum"' in (Path(uretim.__file__).parent / "telegram" / "inceleme.js").read_text(encoding="utf-8")


def test_uretim_ve_yeniden_cizim_hafizayi_kullanir():
    kok = Path(uretim.__file__).parent
    assert all("islak_hafizasi(" in (kok / x).read_text(encoding="utf-8") for x in ("otonom_uretim.py", "otonom_yeniden.py"))
