"""Sahneler arası giysi hafızası (otonom_ayni): bir sahnede çıkan ya da verilen giysi sonraki sahnelerde de öyle kalır."""
import sys

import pytest
from conftest import RUNPOD_DIR, VIDEO_ROOT

sys.path[:0] = [str(VIDEO_ROOT), str(RUNPOD_DIR)]

import otonom_ayni as a  # noqa: E402
import otonom_denetci as d  # noqa: E402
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
