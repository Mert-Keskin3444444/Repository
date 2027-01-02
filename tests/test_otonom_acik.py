"""Açılan ana eşya sonraki sahnelerde açık kalır: mektup, kutu, kitap, şemsiye."""
import os
import sys

import pytest

sys.path[:0] = [os.path.join(os.path.dirname(__file__), "..", "video"), os.path.join(os.path.dirname(__file__), "..", "video", "runpod")]
import otonom_acik as acik  # noqa: E402
import otonom_denetci as denetci  # noqa: E402

BAS = "A tired postman of fifty, a man with a grey moustache, wearing a dark blue wool jacket and black trousers. A small kitchen with a wooden table and a white wall. "
SON = " Real live-action drama film frame, natural light."
MEKTUP = "the letter, a folded yellowed paper letter with a red wax seal."
KUTU = "the music box, a small closed walnut music box with brass hinges."
SEMSIYE = "the umbrella, a folded black umbrella with a curved wooden handle."
ACIK_MEKTUP = "the letter, an unfolded sheet of yellowed paper covered in handwriting."


def film(tarif, *olaylar):
    return " ||| ".join(f"{BAS}Key object: {tarif} {o}{SON}" for o in olaylar)


def haller(tarif, *olaylar):
    """Her sahnede eşyanın tarifi; sahnenin geri kalanı hiç değişmemiş olmalı."""
    metin, _ = acik.acik_hafizasi(film(tarif, *olaylar))
    assert acik.acik_hafizasi(metin) == (metin, []), "ikinci çağrı bir şey değiştirmemeli"
    cikan = []
    for s, o in zip(metin.split(" ||| "), olaylar):
        assert s.startswith(f"{BAS}Key object: ") and s.endswith(f" {o}{SON}")
        cikan.append(s[len(f"{BAS}Key object: "):-len(f" {o}{SON}")])
    return cikan


@pytest.mark.parametrize("tarif, beklenen", [
    (MEKTUP, ACIK_MEKTUP),
    (KUTU, "the music box, an open small walnut music box with brass hinges, its lid raised."),
    ("the umbrella, a tightly folded black umbrella with a curved wooden handle.", "the umbrella, an open black umbrella with a curved wooden handle."),
    ("the map, an old rolled-up brown treasure map.", "the map, an open, unfolded old brown treasure map."),
    ("the letter, one folded, sealed letter.", "the letter, an unfolded sheet of paper covered in handwriting."),
    ("the note, a small crumpled white note bearing a red seal.", "the note, an unfolded sheet of crumpled white paper covered in handwriting."),
    ("the chest, a locked oak chest with an iron band and a wax seal on its lid.", "the chest, an open oak chest with an iron band, its lid raised."),
    ("the newspaper, a folded gray newspaper.", "the newspaper, a gray newspaper spread wide open, two large pages side by side."),
    ("the book, a thick closed leather book with a gold clasp.", "the book, an open thick leather book, its two facing pages covered in small print."),
    ("the diary, a small red diary.", "the diary, an open small red diary, its two facing pages covered in handwriting."),
    ("the fan, a folded red silk fan with gold birds.", "the fan, an open red silk fan with gold birds, spread wide."),
    ("the locket, a small gold locket on a thin chain.", ""),        # açık anlatılınca iki ayrı parçaya bölündü
    ("the box, an open wooden box.", ""),
    ("the lantern, a brass lantern.", ""),
    ("the envelope, a sealed white envelope.", ""),
])
def test_acik_hali(tarif, beklenen):
    assert acik._halleri(tarif)[0] == beklenen


def test_acilan_mektup_okunurken_aciktir():
    assert haller(MEKTUP, "He lifts the letter.", "He breaks the seal and opens the letter.", "He reads the letter by the window.", "He holds the letter to the light.") == [
        MEKTUP, MEKTUP, ACIK_MEKTUP, ACIK_MEKTUP]
    assert haller(MEKTUP, "He lifts the letter.", "He is reading the letter aloud.") == [MEKTUP, ACIK_MEKTUP]


def test_yeniden_katlanan_mektup_muhurlu_degildir():
    assert haller(MEKTUP, "He opens the letter.", "He folds the letter and tucks it away.", "He holds the letter.") == [
        MEKTUP, ACIK_MEKTUP, "the letter, a sheet of yellowed paper folded in half, blank on the outside."]


def test_yazilan_mektup_daha_muhurlenmemistir():
    assert haller(MEKTUP, "He writes the letter at the table.", "He seals the letter with wax.", "The boy opens the letter.", "The boy smiles at the letter.") == [
        ACIK_MEKTUP, MEKTUP, MEKTUP, ACIK_MEKTUP]


def test_kutu_semsiye_kitap_ve_bavul():
    k, s = acik._halleri(KUTU)[0], acik._halleri(SEMSIYE)[0]
    assert haller(KUTU, "He opens the lid of the music box.", "The dancer turns inside the music box.", "He snaps the music box shut.", "He holds the music box.") == [KUTU, k, k, KUTU]
    assert haller(KUTU, "He lifts the music box and opens it.", "He listens to the music box.") == [KUTU, k]
    assert haller(KUTU, "The lid of the music box slowly opens.", "Light spills out of the music box.") == [KUTU, k]
    assert haller(SEMSIYE, "She closes the door and opens the umbrella.", "She walks under the umbrella.", "She closes the umbrella.", "She leans on the umbrella.") == [SEMSIYE, s, s, SEMSIYE]
    gazete = "the newspaper, a folded gray newspaper."
    assert haller(gazete, "He unfolds the newspaper.", "He folds it and stands.", "He tucks the newspaper under his arm.") == [gazete, acik._halleri(gazete)[0], gazete]
    bavul = "the suitcase, a battered brown leather suitcase with two brass clasps."
    assert haller(bavul, "He clicks the suitcase open on the bed.", "He puts a shirt into the suitcase.")[1] == acik._halleri(bavul)[0]


@pytest.mark.parametrize("olaylar", [
    ("He cannot open the music box.", "He tries to open the music box.", "He shakes the music box."),
    ("He opens the window beside the music box.", "He holds the music box."),
    ("He lifts the music box. He opens the drawer.", "He listens to the music box."),
    ("He opens the door and lifts the music box.", "He walks along the street with the music box."),
    ("He almost opens the music box.", "He holds the music box."),
])
def test_acilmayan_kutuya_dokunulmaz(olaylar):
    assert acik.acik_hafizasi(film(KUTU, *olaylar)) == (film(KUTU, *olaylar), [])


def test_esyasiz_ya_da_tek_sahneli_film_oldugu_gibi_kalir():
    assert acik.acik_hafizasi(film(MEKTUP, "He opens the letter and reads it.")) == (film(MEKTUP, "He opens the letter and reads it."), [])
    sade = f"{BAS}He opens the letter.{SON} ||| {BAS}He reads the letter.{SON}"
    assert acik.acik_hafizasi(sade) == (sade, [])


def test_ham_gelen_sahne_filmin_kalaniyla_ayni_hali_alir():
    """Tek sahne yeniden çizilirken yeni sahne eşyanın ilk tarifiyle gelir, öteki sahneler çoktan işlenmiştir."""
    olaylar = "He lifts the letter.", "He opens the letter.", "He reads the letter by the window.", "He smiles at the letter."
    bitmis = acik.acik_hafizasi(film(MEKTUP, *olaylar))[0].split(" ||| ")
    ham = [*bitmis[:3], film(MEKTUP, "He kisses the letter.")]
    assert f"Key object: {ACIK_MEKTUP} He kisses the letter." in acik.acik_hafizasi(" ||| ".join(ham))[0]


def test_ara_plan_sahnesinin_halini_alir():
    film_ = film(KUTU, "He holds the music box.", "He opens the music box.", "He listens to the music box.")
    ara = [(0, film(KUTU, "Macro insert shot of the music box.")), (2, film(KUTU, "Macro insert shot of the tiny dancer."))]
    assert acik.acik_hafizasi(film_, ara)[1] == [ara[0], (2, film(acik._halleri(KUTU)[0], "Macro insert shot of the tiny dancer."))]


def test_acik_esya_denetciye_sorulur():
    bavul = "the suitcase, a battered brown leather suitcase with two brass clasps."
    assert acik.acik_sorulari([MEKTUP, ACIK_MEKTUP, KUTU, acik._halleri(KUTU)[0], acik._halleri(SEMSIYE)[0], acik._halleri(bavul)[0], "", "the door, an open green door."], ["He waits."] * 8) == [
        [], [("acik", "Can you see a sealed envelope in this image?", False)], [], [("acik", "Is the box in this image open?", True)], [("acik", "Is the umbrella in this image open?", True)],
        [("acik", "Is the suitcase in this image open?", True)], [], []]
    assert acik.acik_sorulari([ACIK_MEKTUP], ["He reads the letter beside its envelope."]) == [[]]
    assert 0.32 < denetci.ESIK["acik"] < 0.89 and denetci.onarim_metni("An old man. A kitchen.", ("acik", acik.MUHURLU, False)) == ""


def test_baldan_dokulen_kavanozun_kapagi_yok_bosalinca_bostur():
    """"She tilts the jar over the cup ... holds the empty jar up to the window" (ballı çay, 2 Ocak): bez kapaklı, dolu kavanozdan bal dökülüyordu."""
    bal = "the jar, a small glass jar of dark honey with a cloth lid."
    def kaplar(tarif, *olaylar):
        metin = acik.acik_hafizasi(film(tarif, *olaylar))[0]
        assert acik.acik_hafizasi(metin)[0] == metin
        return acik.nesne_ayir([s.strip() for s in metin.split("|||")])[1]
    assert kaplar(bal, "He holds the jar.", "He tilts the jar over the cup.", "He holds the empty jar up to the window.", "He finds a note under the cloth lid.") == [
        bal, "the jar, an open small glass jar of dark honey.", "the jar, an empty small glass jar.", "the jar, an empty small glass jar with a cloth lid."]
    assert kaplar(bal, "He tilts the jar over the cup and puts the lid back on.", "He carries the jar home.")[1] == bal
    ekmek = "the basket, a flat basket full of bread rings."
    assert kaplar(ekmek, "He carries the basket.", "In the evening the basket is empty.") == [ekmek, "the basket, an empty flat basket."]
    assert kaplar(ekmek, "He carries the basket.", "He walks down the empty street with the basket.") == [ekmek, ekmek]


def test_mumu_kirilan_sise_acik_cizilir():
    """"He cracks the wax with a small knife and tips the bottle" (sahildeki şişe), "The healer breaks the wax and smears the balm" (kervansaray, 2 Ocak): mühürlü kaptan dökülüyordu."""
    metin = acik.acik_hafizasi(film("the bottle, a green glass bottle sealed with red wax, a rolled paper inside.", "He pulls the bottle out of the seaweed.", "He cracks the wax with a small knife and tips the bottle over his palm."))[0]
    assert acik.nesne_ayir([s.strip() for s in metin.split("|||")])[1] == ["the bottle, a green glass bottle sealed with red wax, a rolled paper inside.", "the bottle, an open green glass bottle, a rolled paper inside."]
    metin = acik.acik_hafizasi(film("the jar, a small green glazed jar with a waxed cloth tied over its mouth.", "She carries the jar.", "The healer breaks the wax of the jar.", "She lifts the jar."))[0]
    assert acik.nesne_ayir([s.strip() for s in metin.split("|||")])[1][1:] == ["the jar, an open small green glazed jar."] * 2


def test_ici_gorunen_kutu_o_sahnede_aciktir():
    """"She breaks the lock with one blow ... Inside lie dozens of old letters" (limandaki sandık, 203. tur): içi görünen sandık kapalı, açılan kutu hâlâ zincirli anlatılıyordu."""
    def haller(tarif, *olaylar):
        metin = acik.acik_hafizasi(film(tarif, *olaylar))[0]
        assert acik.acik_hafizasi(metin)[0] == metin
        return acik.nesne_ayir([s.strip() for s in metin.split("|||")])[1]
    sandik, acilan = "the chest, an iron-bound wooden chest with a heavy lock.", "the chest, an open iron-bound wooden chest with a heavy lock, its lid raised."
    assert haller(sandik, "He drags the chest.", "She breaks the lock with one blow, and the dog pushes its nose inside.") == [sandik, acilan]
    assert haller(sandik, "He drags the chest.", "He opens the chest and golden coins float out.")[1] == acilan
    assert haller(sandik, "He drags the chest.", "He lifts the lid of the chest. Inside lie old letters.")[1] == acilan
    assert haller(sandik, "He drags the chest.", "He opens the chest.", "He smiles at the chest.") == [sandik, sandik, acilan]          # yalnız açılışı klip oynatır
    assert haller(sandik, "He drags the chest.", "She grabs his wrist before he can lift the lid of the chest.") == [sandik, sandik]
    assert haller("the iron box, a rusted iron box wrapped in chain.", "He digs up the iron box.", "Inside the iron box lies a white egg.")[1] == "the iron box, an open rusted iron box, its lid raised."
