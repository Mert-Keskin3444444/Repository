"""Sahneler arası görüntü tutarlılığı: ortak görsel, ilk kare seçimi, renk eşitleme, GPU'lara bölme ve yedek yollar."""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "video"), str(KOK / "video/runpod"), str(KOK / "tests")]

import otonom_hareket  # noqa: E402
import otonom_kareler as k  # noqa: E402
import otonom_render as r  # noqa: E402
import otonom_renk as renk  # noqa: E402
import otonom_uretim as u  # noqa: E402
from test_otonom_uretim import _minik_pipe  # noqa: E402

FFMPEG = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
KAHRAMAN, DUNYA, STIL = "A tall man in a grey coat", "A ruined city, one brass compass, sunset", "Epic film look, 35mm grain"
OZEL = ["He opens his hand. Wind blows", "He climbs the stairs", "He looks at the sky. Birds pass"]
SAHNELER = [". ".join([KAHRAMAN, DUNYA, o, STIL]) + "." for o in OZEL]


# --- ortak tarif --------------------------------------------------------------
def test_worker_promptundan_ortak_tarif_ayrilir():
    bas, ozel, son = k.ortak_ayir(SAHNELER)
    assert bas == f"{KAHRAMAN}. {DUNYA}." and son == f"{STIL}."
    assert ozel == [o + "." for o in OZEL]
    assert all(x in k.ana_prompt(bas, ozel, son) for x in (KAHRAMAN, DUNYA, STIL)) and OZEL[0] not in k.ana_prompt(bas, ozel, son)
    for o in ozel:
        p = k.sahne_promptu(bas, o, son)
        assert p.startswith(k.KIMLIK) and all(x in p for x in (o, KAHRAMAN, DUNYA, STIL))


def test_ortak_tarif_yoksa_ya_da_sahneler_ayniysa_ozel_kisim_bos_kalmaz():
    assert k.ortak_ayir(["A cat.", "A dog."]) == ("", ["A cat.", "A dog."], "")
    assert k.ana_prompt(*k.ortak_ayir(["A cat.", "A dog."])) == "A cat."
    assert all(k.ortak_ayir(["A. B. C.", "A. B. C."])[1])
    assert k.ortak_ayir(["tek"]) == ("", ["tek"], "")


@pytest.mark.parametrize("cekim", ["Medium wide shot, eye-level, gentle push-in, her and the gull both whole in the frame.", "A low\u2011angle tracking shot from the side.",
                                   "The camera slowly pushes in.", "Close-up of her hands.", "Waist-up medium shot, 85mm lens."])
def test_uc_sahnede_ayni_yazilan_cekim_filmin_gorunumu_sayilmaz(cekim):
    # 205. prova (31 Aralık): çekim cümlesi ana kareye ve portrelere girdi, kızın ana karesinde iki martı çıktı
    stil = "Real live-action film frame shot on 35mm, motivated natural light, natural film grain."
    b, o, s = k.ortak_ayir([f"A girl. A rocky coast. {olay} {cekim} {stil}" for olay in ("She kneels.", "She sits.", "She watches.")])
    assert (b, s) == ("A girl. A rocky coast.", stil)
    assert o == [f"She kneels. {cekim}", f"She sits. {cekim}", f"She watches. {cekim}"]


def test_uc_sahnede_ayni_yazilan_kisi_cumlesi_portreye_girmez():
    stil = "Real live-action film frame shot on 35mm, natural film grain."
    b, o, s = k.ortak_ayir([f"A girl. A rocky coast. {olay} Soft light hits the side of her face. {stil}" for olay in ("She kneels.", "She sits.")])
    assert s == stil and o == ["She kneels. Soft light hits the side of her face.", "She sits. Soft light hits the side of her face."]


@pytest.mark.parametrize("stil", ["Shot on 35mm film, natural light.", "Premium wildlife documentary look, long telephoto lens.", "Photorealistic cinematic film still, anamorphic lens.",
                                  "Real live-action 1980s film frame shot on vintage film stock.", "A close-up photograph look, soft light."])
def test_filmin_gorunumu_cekim_sayilmaz(stil):
    assert k.ortak_ayir([f"A girl. {olay} {stil}" for olay in ("She kneels.", "She sits.")])[2] == stil


ODA, MERDIVEN = "Inside the small lantern room, tall windows", "Inside the stone stairwell"
YERLI = [". ".join(x) + "." for x in ((KAHRAMAN, DUNYA, OZEL[0], STIL), (KAHRAMAN, MERDIVEN, OZEL[1], STIL), (KAHRAMAN, ODA, OZEL[2], STIL),
                                      (KAHRAMAN, DUNYA, "He runs", STIL), (KAHRAMAN, ODA, "He turns the lens", STIL))]


def test_baska_yerdeki_sahne_ana_mekani_tasimaz():
    kahraman, bas, ozel, son, yerler = k.yerlere_ayir(YERLI)
    assert (kahraman, bas, son) == (f"{KAHRAMAN}.", f"{KAHRAMAN}. {DUNYA}.", f"{STIL}.")
    assert yerler == ["", f"{MERDIVEN}.", f"{ODA}.", "", f"{ODA}."]
    assert ozel[0] == f"{OZEL[0]}." and ozel[3] == "He runs." and ozel[4] == f"{ODA}. He turns the lens."
    # Yer değişmiyorsa ayrım eskisiyle aynı
    b, o, s = k.ortak_ayir(SAHNELER)
    assert k.yerlere_ayir(SAHNELER) == (b, b, o, s, [""] * 3)
    # Ana mekânda iki sahne yoksa ayrım yapılmaz
    for x in (YERLI[:2], YERLI[1:3]):
        b, o, s = k.ortak_ayir(x)
        assert k.yerlere_ayir(x) == (b, b, o, s, [""] * 2)


def test_yalniz_ilk_sahnesi_ana_mekanda_olan_filmin_mekani_da_ayrilir():
    """226. prova, 1 Ocak: atölye tek sahnede geçtiği için ana kare yersiz çiziliyor, denetçi olay yerine "Interior of a rustic wooden workshop" cümlesini soruyordu."""
    kadin, atolye, gol = "A woman in her 30s, wearing a tunic.", "Interior of a wooden workshop. The workbench stands on the left.", "Elsewhere, on the muddy lake shore."
    film = [f"{kadin} {atolye} She sands the boat. {STIL}.", f"{kadin} {gol} She pushes the boat. {STIL}.", f"{kadin} {gol} She smiles. {STIL}."]
    kahraman, bas, ozel, _, yerler = k.yerlere_ayir(film)
    assert (kahraman, bas, ozel[0], yerler) == (kadin, f"{kadin} {atolye}", "She sands the boat.", ["", gol, gol])
    # İkinci kişinin olayı dünyaya karışmaz, olayı ayrılamayan sahne olduğu gibi kalır
    film[0] = f"{kadin} {atolye} Second character: the boy, a boy of six, wearing a cap. The boy sands the boat. {STIL}."
    assert k.yerlere_ayir(film)[1] == f"{kadin} {atolye}"
    film[0] = f"{kadin} The boat floats. {STIL}."
    assert k.yerlere_ayir(film)[1] == kadin


def test_bel_ustu_karede_yerde_duran_esyanin_yarim_cumlesi_kalmaz():
    bas = "An elderly woman in her 70s, wearing a navy blue dress. A wooden cottage. The unraveled sweater lies on the floor by the hearth."
    metin = k.sahne_promptu(bas, "She knits. Waist-up medium shot, eye-level.", f"{STIL}.", k.KIMLIK)
    assert "sweater" not in metin and "A wooden cottage." in metin
    assert "The unraveled sweater lies on the floor" in k.sahne_promptu(bas, "She knits. Medium wide shot, eye-level.", f"{STIL}.", k.KIMLIK)


@pytest.mark.parametrize("ikinci, once, sonra", [
    ("the baby, a newborn infant, wrapped in a cloth.", "The wool settles over the infant's chest.", "The wool settles over the baby's chest."),
    ("the grandson, a 5-year-old boy, wearing a shirt.", "He lifts the laughing child. The kid waves.", "He lifts the laughing grandson. The grandson waves."),
    ("the nurse, a woman in her 30s, wearing a uniform.", "The lady helps him.", "The nurse helps him."),
    ("the lamb, a tiny white newborn lamb.", "He wraps the baby in his cloak. The animal sleeps.", "He wraps the lamb in his cloak. The lamb sleeps."),
    ("the robot, a small round white robot with one blue eye.", "The machine rolls next to him.", "The robot rolls next to him."),
    ("the dog, a scruffy brown terrier.", "The pup wags its tail. The terrier digs.", "The dog wags its tail. The dog digs."), ("the bear, a huge brown bear.", "The cub hides behind the bear.", "The cub hides behind the bear."),
    ("the dog, a scruffy brown terrier.", "The hound barks at the hounds.", "The hound barks at the hounds."),
    ("the owl, a big white owl.", "The bird spreads a wing.", "The owl spreads a wing."), ("the owl, a big white owl.", "The bird joins the other birds.", "The bird joins the other birds."),
    ("the granddaughter, a girl of six, wearing a dress.", "He crowns the little princess.", "He crowns the granddaughter."),
    ("the calf, a newborn brown calf.", "He rubs the newborn calf dry.", "He rubs the newborn calf dry."), ("the calf, a newborn brown calf.", "He rubs the newborn dry.", "He rubs the calf dry."),
    # Başka çocuk, çoğul, hayvan yavrusu ve adın kendisi değişmez
    ("the grandson, a 5-year-old boy, wearing a shirt.", "Another child waves at the child.", "Another child waves at the child."),
    ("the baby, a newborn infant, wrapped in a cloth.", "The children sing to her.", "The children sing to her."),
    ("the boy, a 5-year-old boy, wearing a shirt.", "The boy feeds the baby elephant.", "The boy feeds the baby elephant.")])
def test_ikinci_kisi_es_anlamli_sozle_anilinca_kendi_adini_alir(ikinci, once, sonra):
    bas = "An elderly man in his 70s, wearing a green sweater."
    assert k.ikinciyi_adiyla(f"{bas} {once}", ikinci) == f"{bas} {sonra}"


@pytest.mark.parametrize("bas, sonuc", [("A bride, a woman in her late 20s, wearing a dress.", "The grandmother dances with the bride."), ("A nurse, a woman in her 70s.", "The old lady dances with the bride.")])
def test_iki_kadindan_yaslisi_ikinci_kisidir(bas, sonuc):
    assert k.ikinciyi_adiyla(f"{bas} The old lady dances with the bride.", "the grandmother, a woman in her 80s, tiny and hunched.") == f"{bas} {sonuc}"


_GELIN, _DAMAT = "A bride, a woman in her 20s, long black hair, wearing plain white shoes, a white dress.", "the groom, a man in his 20s, wearing plain black shoes, a grey suit."


@pytest.mark.parametrize("bas, ikinci, olay, bas2, olay2", [
    (_GELIN, "", "She kicks off her shoes and runs barefoot across the grass. Wide full-body shot.", "A bride, a woman in her 20s, long black hair, barefoot, wearing a white dress.",
     "She kicks off her plain white shoes and runs barefoot across the grass. Both feet of the bride are bare. Wide full-body shot."),
    (_GELIN, _DAMAT, "The groom chases her. The bride is without the shoes. Wide shot.", "A bride, a woman in her 20s, long black hair, barefoot, wearing a white dress.",
     "The groom chases her. Both feet of the bride are bare. Wide shot."),
    (_GELIN, _DAMAT, "She slips out of her shoes. Waist-up shot.", "A bride, a woman in her 20s, long black hair, barefoot, wearing a white dress.", "She slips out of her shoes. Waist-up shot."),
    ("A woman in her 40s, wearing a blue dress and white sandals.", "", "She walks along the sea, her sandals in her hand. Close-up.", "A woman in her 40s, barefoot, wearing a blue dress.",
     "She walks along the sea, her white sandals in her hand. Close-up."),
    (_GELIN, "", "She ties her shoes. Wide shot.", _GELIN, "She ties her shoes. Wide shot.")])
def test_cikan_ayakkabi_tariften_duser(bas, ikinci, olay, bas2, olay2):
    """Gelin ayakkabısını çıkarıp yalınayak koşuyordu, tarifinde ayakkabı durduğu için hem elinde hem ayağında çizilirdi (14. uydurma film takımı, 1 Ocak)."""
    yeni = k.cikani_yaz(bas, olay, ikinci)
    assert yeni[:2] == (bas2, olay2) and yeni[2] == ikinci


def test_omzuna_yaslanilan_kisi_sahnededir():
    """"She rests her head on his shoulder", "beside her bed, holding her hand": adı geçmeyen tek yan kişi zamirle anılıyordu, sahnede çizilmiyordu (1 Ocak)."""
    damat = "the groom, a man in his 20s, wearing a grey suit."
    film = lambda son: [f"A bride, a woman in her 20s, wearing a white dress. Second character: {damat} The groom waves. Wide shot.", f"A bride, a woman in her 20s, wearing a white dress. {son} Wide shot."]  # noqa: E731
    assert k.ikinci_ayir(film("She rests her head on his shoulder."))[1][1] and k.ikinci_ayir(film("She holds his hand."))[1][1]
    assert not k.ikinci_ayir(film("She reads his letter by the window."))[1][1] and not k.ikinci_ayir(film("She puts his cup on the table."))[1][1]


_BERBER, _TORUN = "the barber, a man in his 30s, wearing a white coat.", "the granddaughter, a girl of six, wearing a dress."


@pytest.mark.parametrize("ikinci, olay, yeni", [
    (_BERBER, "The barber cuts his hair with scissors.", "He sits on a wooden chair, both shoes flat on the floor, both hands resting in his lap. The barber stands right behind the chair, cutting his hair with scissors."),
    (_TORUN, "He combs the granddaughter's hair.", "The granddaughter sits on a wooden chair, both feet flat on the floor, both hands resting in her lap. He stands right behind the chair, combing the granddaughter's hair."),
    (_TORUN, "He gently brushes her long hair and smiles.",
     "The granddaughter sits on a wooden chair, both feet flat on the floor, both hands resting in her lap. He stands right behind the chair, gently brushing her long hair and smiles."),
    (_TORUN, "The fire burns. He hums a song and braids her hair. Wide shot.",
     "The fire burns. The granddaughter sits on a wooden chair, both feet flat on the floor, both hands resting in her lap. He hums a song and stands right behind the chair, braiding her hair. Wide shot."),
    (_TORUN, "The granddaughter combs her hair.", ""), (_BERBER, "He combs his hair.", ""), (_BERBER, "The barber shaves his head. He sits in the old chair.", ""), (_TORUN, "He cuts the rope.", ""),
    ("the dog, a brown dog.", "He brushes the dog's hair.", "")])
def test_saci_kesilen_kisi_oturur(ikinci, olay, yeni):
    """"The barber cuts his hair": berberle yüz yüze ayakta duran adamın saçı kesiliyordu; yapan iki kez anılınca da dede iki kez çizildi (1 Ocak)."""
    bas = "A man in his 60s, short white hair, wearing a grey sweater and brown shoes."
    assert k.sac_isi(f"{bas} {olay}", ikinci) == f"{bas} {yeni or olay}"


def test_kendi_sacini_kurulayan_cocuk_oturtulmaz():
    """Kurtarma hikâyesi (1 Ocak): "The boy dries his hair" postacıyı sandalyeye oturtup arkasına çocuğu dikiyordu."""
    bas, cocuk, dede = "A postman, a man in his 40s, wearing a blue uniform. A pier.", "the boy, a boy of nine in a red coat.", "the grandfather, a man in his 70s, white beard."
    for ikinci, olay in ((cocuk, "The boy dries his hair with a towel."), (dede, "The grandfather combs his hair.")):
        assert k.sac_isi(f"{bas} {olay}", ikinci) == f"{bas} {olay}"
    assert "The boy sits on a wooden chair" in k.sac_isi(f"{bas} The postman combs the boy's hair.", cocuk)
    assert " He sits on a wooden chair" in k.sac_isi("A little boy, a boy of six, wearing a blue shirt. A pier. The grandfather combs his hair.", dede)


def test_yer_degisen_filmde_onlar_iki_kisidir():
    """"They walk away": başka yerde geçen sahnesi olan filmde yan kişi yazılmıyor, denetçi tek kişi arıyordu (1 Ocak)."""
    bas, dunya, yan = "A pilot, a woman in her 30s, wearing a brown jacket.", "The cockpit of an old plane.", "the co-pilot, a man in his 50s, wearing a blue uniform."
    film = [f"{bas} {dunya} She pulls the stick.", f"{bas} {dunya} Second character: {yan} The co-pilot points.", f"{bas} {dunya} They laugh.", f"{bas} Elsewhere, a field. They walk away."]
    assert k.ikinci_ayir(film)[1] == ["", yan, yan, yan]


def test_yavru_hayvan_gercek_bedeniyle_ve_annesi_kendi_turuyle_cizilir():
    yavru, bas = "the cub, a tiny fluffy snow leopard cub.", "A snow leopard, thick grey fur."
    assert "a true snow leopard cub" in k.gercek_beden(yavru) and "a true wolf pup" in k.gercek_beden("the pup, a tiny grey wolf pup.")
    assert k.gercek_beden("the baby, a 6-month-old baby in a blanket.") == k.gercek_beden("the kid, a young boy of eight.") == ""
    assert k.ikinciyi_adiyla(f"{bas} The mother licks the baby's head.", yavru) == f"{bas} The mother snow leopard licks the cub's head."


def test_kahraman_ayni_isin_baska_adiyla_anilinca_tarifteki_adini_alir():
    """"The dancer bows" balerinin filminde ikinci bir dansçı sayılıyordu (1 Ocak)."""
    def ozel(tarif, olay, yan=""):
        return k.yerlere_ayir([f"{tarif} An empty stage. {yan}{x} {STIL}." for x in (olay, "She waits.")])[2][0]
    balerin = "A ballerina, a woman in her 20s, wearing a white tutu."
    assert ozel(balerin, "The dancer bows.") == "The ballerina bows."
    assert ozel(balerin, "The other dancers bow with the dancer.") == "The other dancers bow with the dancer."
    assert ozel(balerin, "The dancer bows.", "Second character: the partner, a male dancer in his 20s, wearing black tights. ").endswith("The dancer bows.")
    # Kaptanın denizcisi kaptana dönüyordu: "The captain puts his cap on the captain's head"
    kaptan, denizci = "A captain in his 50s, wearing a navy uniform.", "Second character: the sailor, a man in his 20s, wearing a navy jumper. "
    assert ozel(kaptan, "The captain puts his cap on the sailor's head.", denizci) == "The captain puts his cap on the sailor's head."
    sahneler = [f"{kaptan} An empty stage. {x} {STIL}." for x in (f"{denizci}The sailor waves.", "The sailor is gone.")]
    assert k.yerlere_ayir(sahneler)[2][1] == "The sailor is gone."
    assert ozel(kaptan, "The skipper looks at the sea.", denizci) == "The captain looks at the sea."


@pytest.mark.parametrize("olay, elde", [
    ("He wrings water out of his cap.", True), ("He fans himself with his cap.", True), ("He catches the raindrops in his cap.", True), ("He shakes the snow off his cap.", True),
    ("The wind blows his cap away.", True), ("A coin drops into his cap on the ground.", True), ("A monkey steals his cap.", True), ("His cap floats on the water.", True), ("He drinks water from his cap.", True),
    ("Snow settles on his cap.", False), ("He adjusts his cap.", False), ("Rain pours down from his cap.", False), ("He puts a feather in his cap.", False), ("He walks in his cap through the snow.", False)])
def test_eldeki_sapkanin_esi_basta_kalmaz(olay, elde):
    """"He wrings water out of his cap" (1 Ocak): şapka hem elinde hem başında yazılıyordu."""
    bas = "An old sailor in his 70s, white beard, wearing a thick blue sweater and a black wool cap. The deck of a ship."
    assert ("The head of the sailor is bare." in k.sahne_promptu(bas, f"{olay} Medium wide shot, eye-level.", "Film look.", k.KIMLIK)) == elde
    assert not k._kalabalik(olay, bas)[1]


def test_esyanin_adi_virgulsuz_tarifte_de_taninir():
    assert k._adi("a small golden mask.") == "mask" and k._gecer("a small golden mask.", "She lifts the mask out of the sand.")


def test_cocuklar_ve_ogretmenler_de_kalabalik_sayilir():
    bas, robot = "A teenage girl, short blonde hair, wearing a red hoodie. A school hallway.", "the robot, a small round white robot."
    for olay in ("The robot rolls next to her and the kids stare at it.", "The teachers clap."):
        assert k._kalabalik(olay, bas, robot)[1] == "other people"
        assert "other people besides the main character" in k.sahne_promptu(bas, f"{olay} Medium wide shot, eye-level.", f"{STIL}.", k.KIMLIK, robot)
    for olay in ("The cat's eyes half-open, revealing deep amber pupils.", "She nurses the lamb."):
        assert k._kalabalik(olay, bas, robot) == ("", "")
    assert k._kalabalik("The kids laugh.", "A 9-year-old boy, short hair.", "the sister, a 7-year-old girl.") == ("", "")       # kahramanla kardeşi


def test_cocuk_kahramanin_sahnesinde_cocuk_sozu_ikinci_kisiye_gecmez():
    metin = "A 10-year-old girl, wearing a red coat. The child waves. The elder nods."
    assert k.ikinciyi_adiyla(metin, "the grandfather, an elderly man in his 70s, wearing a cap.") == metin.replace("The elder", "The grandfather")
    ikizler = "An elderly man in his 70s. Third character: the boy, a boy of six. The child waves."
    assert k.ikinciyi_adiyla(ikizler, "the granddaughter, a girl of eight, wearing a dress.") == ikizler


@pytest.mark.parametrize("adet", [2, 3])
def test_eski_duzende_inside_ile_baslayan_eylem_yeni_yer_sayilmaz(adet):
    eylem = ["He runs. Dust rises", "Inside the workshop, he leaps over the bench. Tools fall", "He stops. Wind blows"][:adet]
    sahneler = [". ".join([KAHRAMAN, DUNYA, e, STIL]) + "." for e in eylem]
    _, bas, ozel, _, yerler = k.yerlere_ayir(sahneler)
    assert bas == f"{KAHRAMAN}. {DUNYA}." and ozel == [e + "." for e in eylem] and not any(yerler)


def test_yeni_yer_bir_kez_cizilir_sonraki_sahne_ona_bakar(tmp_path, monkeypatch):
    Image = pytest.importorskip("PIL.Image")
    puan, cizilen = iter([0.70, 0.15, 0.99, 0.15, 0.70, 0.70]), []
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: p)
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [next(puan)])
    monkeypatch.setattr(k, "ciz", lambda pipe, kod, w, h, t, c, ref=None: cizilen.append((t, kod, ref and ref[0].getpixel((0, 0))[0]))
                        or Image.new("RGB", (w, h), (t % 256, 0, 0)))
    s = k.kareleri_uret(YERLI, 32, 32, 1, 4, str(tmp_path), "cpu")
    # Düşük puanlı yeni yer kabul (0,15), kopya (0,99) yeniden çizilir; son sahne ana görsele değil odanın karesine (202) bakar
    assert [(t, ref) for t, _, ref in cizilen] == [(1, None), (1, 1), (101, 1), (201, 1), (202, 1), (301, 1), (401, 202)]
    assert s["yeni_yer"] == [False, True, True, False, False]
    for _, kod, _ in cizilen[2:5]:
        assert kod.startswith(k.YER_KIMLIK) and DUNYA not in kod and KAHRAMAN in kod
    assert cizilen[-1][1].startswith(k.KIMLIK) and DUNYA not in cizilen[-1][1]


def test_tutmayan_kare_yeniden_cizilir(tmp_path, monkeypatch):
    Image = pytest.importorskip("PIL.Image")
    puan = iter([0.30, 0.99, 0.70, 0.20, 0.99, 0.30, 0.10])
    cizilen = []
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: p)
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [next(puan)])
    monkeypatch.setattr(k, "ciz", lambda pipe, kod, w, h, t, c, ref=None: cizilen.append((t, bool(ref))) or Image.new("RGB", (w, h), (t % 256, 0, 0)))
    s = k.kareleri_uret(SAHNELER[:2], 32, 32, 1, 4, str(tmp_path), "cpu")
    assert s["benzerlik"] == [0.70, 0.30]                       # 3. denemede kabul; ikinci sahnede en iyi, kopya değil
    assert [t for t, _ in cizilen] == [1, 1, 2, 3, 101, 102, 103, 104]
    assert [ref for _, ref in cizilen] == [False] + [True] * 7  # her sahne ana görsele bakar
    assert Image.open(s["kareler"][0]).getpixel((0, 0))[0] == 3 and Image.open(s["kareler"][1]).getpixel((0, 0))[0] == 103


@pytest.mark.parametrize("puanlar,cizim", [([0.40], 1), ([0.99, 0.40], 2)])
def test_dizinin_yeni_bolumu_ilk_bolumun_kahramanina_bakar(tmp_path, monkeypatch, puanlar, cizim):
    Image = pytest.importorskip("PIL.Image")
    Image.new("RGB", (32, 32), (9, 9, 9)).save(tmp_path / "ref.png")
    puan, cizilen, promptlar = iter([*puanlar, 0.70, 0.70]), [], []
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: promptlar.extend(p) or p)
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [next(puan)])
    monkeypatch.setattr(k, "ciz", lambda pipe, kod, w, h, t, c, ref=None: cizilen.append(ref[0].getpixel((0, 0))) or Image.new("RGB", (w, h), (50, 0, 0)))
    k.kareleri_uret(SAHNELER[:2], 32, 32, 1, 4, str(tmp_path / "c"), "cpu", str(tmp_path / "ref.png"))
    assert cizilen == [(9, 9, 9)] * cizim + [(50, 0, 0)] * 2       # ana görsel diziye, sahneler yeni ana görsele bakar
    assert promptlar[0].startswith(k.DIZI_KIMLIK) and KAHRAMAN in promptlar[0] and not promptlar[1].startswith(k.DIZI_KIMLIK)


def test_dizi_gorseli_yalniz_ilk_bolumden_saklanir(tmp_path, monkeypatch):
    monkeypatch.setattr(u, "DIZILER", str(tmp_path / "d"))
    ana = tmp_path / "ana.png"
    ana.write_bytes("çizimi yarım kalan, videoda kullanılmayan görsel".encode())
    u.dizi_gorselini_sakla({"id": "dz1", "bolum": 1}, str(tmp_path), [])
    assert not (tmp_path / "d").exists()
    (tmp_path / "kareler.json").write_text(json.dumps({"ana": str(ana)}))
    for icerik in (b"ilk", b"ikinci"):
        ana.write_bytes(icerik)
        u.dizi_gorselini_sakla({"id": "dz1", "bolum": 1}, str(tmp_path), [])
    assert Path(u.dizi_gorseli({"id": "dz1"})).read_bytes() == b"ilk"
    assert u.dizi_gorseli(None) == "" and u.dizi_gorseli({"id": "../../x"}).startswith(str(tmp_path / "d"))
    u.dizi_gorselini_sakla(None, str(tmp_path), [])
    assert [x.name for x in (tmp_path / "d").iterdir()] == ["dz1"]


# --- render -------------------------------------------------------------------
def test_ilk_kare_onceligi(tmp_path):
    y = [str(tmp_path / f"{i}") for i in range(3)]
    for a in y:
        Path(a + ".son.png").touch()
    p = ["a", "a", "b"]
    assert [r.ilk_kare(i, p, y, ["k0", "k0", "k1"], False)[0] for i in range(3)] == ["k0", y[0] + ".son.png", "k1"]
    assert [r.ilk_kare(i, p, y, None, True)[0] for i in range(3)] == [None, y[0] + ".son.png", y[1] + ".son.png"]
    assert [r.ilk_kare(i, p, y, None, False)[0] for i in range(3)] == [None, y[0] + ".son.png", None]


def _kareler(yol):
    return subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-f", "rawvideo", "-"], capture_output=True, check=True).stdout


@FFMPEG
def test_sahneler_kendi_karesinden_baslar_ve_gpu_bolmesi_ciktiyi_degistirmez(tmp_path):
    Image = pytest.importorskip("PIL.Image")
    profil, p = r.Profil(24, 9, 32, 2, 5.0, None), ["a cat", "a cat", "a dog", "a fox"]
    ilkler = []
    for i, renk_ in enumerate([(200, 30, 30), (200, 30, 30), (30, 200, 30), (30, 30, 200)]):
        Image.new("RGB", (128, 64), renk_).save(tmp_path / f"k{i}.png")
        ilkler.append(str(tmp_path / f"k{i}.png"))
    ciktilar = {}
    for ad, paylar in (("tek", [(0, 1)]), ("iki", [(0, 2), (1, 2)])):
        yollar = [str(tmp_path / f"{ad}{i}.mp4") for i in range(4)]
        for pay in paylar:
            r.uret(_minik_pipe(False), profil, p, "bad", 128, 64, 1, yollar, 2, 5.0, None, "cpu", 0, ilkler, False, pay)
            if pay == (0, 2):       # çekimler: a a | b | c -> 0. GPU a,a,c
                assert [os.path.isfile(y) for y in yollar] == [True, True, False, True]
        ciktilar[ad] = [_kareler(y) for y in yollar]
    assert ciktilar["tek"] == ciktilar["iki"]


@FFMPEG
def test_arka_plan_yazim_hatasi_yutulmaz(tmp_path, monkeypatch):
    def bozuk(*_):
        raise OSError("disk dolu")
    monkeypatch.setattr(r, "video_yaz", bozuk)
    with pytest.raises(OSError, match="disk dolu"):
        r.uret(_minik_pipe(False), r.Profil(24, 9, 32, 2, 5.0, None), ["a"], "", 128, 64, 1, [str(tmp_path / "a.mp4")], 2, 5.0, None, "cpu", 0)


def test_on_okuma_yalniz_okur(tmp_path):
    d = tmp_path / "hub/models--x--y/snapshots/s/transformer"
    d.mkdir(parents=True)
    (d / "a.safetensors").write_bytes(b"1" * 100)
    (d / "a.json").write_text("{}")
    assert r.on_oku("x/y", str(tmp_path)) == 1 and (d / "a.safetensors").read_bytes() == b"1" * 100
    assert r.on_oku("yok/yok", str(tmp_path)) == 0


# --- renk ----------------------------------------------------------------------
def _manzara(mont: float, ek=(0., 0, 0), doygunluk=1.0):
    """Gökyüzü, deniz, taş, sarı mont ve tenden oluşan kadraj (Lab). mont: montun kadrajdaki payı."""
    rng = np.random.default_rng(3)
    yuzeyler = [((82, -1, -4), .45), ((60, -5, -2), .25), ((35, 0, 3), .25), ((62, 16, 14), .05)]
    x = np.concatenate([rng.normal(r_, 1.5, (int(9216 * pay * (1 - mont)), 3)) for r_, pay in yuzeyler]
                       + [rng.normal((47, 14, 45), 1.5, (int(9216 * mont), 3))])
    m = x.mean(0)
    return (x - m) * [1, doygunluk, doygunluk] + m + ek


def test_lab_gidis_donus_ve_etkisiz_donusum():
    x = np.random.default_rng(0).random((500, 3))
    assert np.abs(renk.rgb(renk.lab(x)) - x).max() < 1e-3
    s = _manzara(.1)
    assert np.abs(renk.uygula(x, renk.donusum(s, s)) - x).max() < 1e-3


def test_kahraman_yaklasinca_rengi_solmaz():
    # Deneme videosunda montun payı 5 saniyede büyüyordu: ortalamaya bakan ölçü bunu sarıya kayma sanıp montu soldurdu
    kare, klip = _manzara(.08), np.concatenate([_manzara(p) for p in (.08, .15, .3, .45)])
    assert (klip.mean(0) - kare.mean(0))[2] > 5
    m, kazanc, kayma = renk.donusum(klip, kare)
    assert np.abs(kayma).max() < .3 and np.abs(kazanc - 1).max() < .02
    # Yakın planı da öteki sahnelerden farklı saymaz; gerçek fark yine bulunur
    assert np.abs(renk.sahne_farklari([kare, _manzara(.1), _manzara(.5)])).max() < .3
    assert renk.sahne_farklari([kare, _manzara(.1), _manzara(.5, (-6, 2, 5))])[2] == pytest.approx((-6, 2, 5), abs=1.2)
    assert renk.fark([kare, _manzara(.1, (0, 0, 6))]) == pytest.approx(3, abs=.3)


def test_klip_icindeki_gercek_renk_kaymasi_geri_alinir():
    kare = _manzara(.1)
    m, kazanc, kayma = renk.donusum(_manzara(.3, (-3, 2, 4)), kare)
    assert kayma == pytest.approx((3, -2, -4), abs=.4) and np.abs(kazanc - 1).max() < .03
    assert 1.05 < renk.donusum(_manzara(.1, doygunluk=.93), kare)[1][2] < 1.09


def test_duzeltme_sinirli_ve_uclar_yerinde():
    d = renk.donusum(_manzara(.1, (-9, -9, -9), .7), _manzara(.1))
    assert tuple(d[2]) == (renk.SINIR_L, renk.SINIR_AB, renk.SINIR_AB) and d[1].max() == 1 + renk.SINIR_YAYILIM
    assert np.abs(renk.uygula(np.array([[0., 0, 0], [1, 1, 1]]), d) - [[0, 0, 0], [1, 1, 1]]).max() < 2e-3


@pytest.mark.parametrize("a,b", [((5, 0, 0), (90, 0, 0)), ((0, 0, 0), (0, 0, 0)), ((50, 60, 60), (50, -60, -60))])
def test_ortak_rengi_olmayan_goruntu_duzeltilmez(a, b):
    x, y = (np.tile(np.array(v, float), (9216, 1)) for v in (a, b))
    m, kazanc, kayma = renk.donusum(x, y)
    assert not kayma.any() and (kazanc == 1).all() and not renk.sahne_farklari([x, y]).any()


def _klip(yol, rgb_):
    y, x = np.mgrid[:72, :128]
    doku = ((x // 8 + y // 8) % 2 * 40 - 20)[..., None]
    r.video_yaz(np.repeat(np.clip(np.array(rgb_) + doku, 0, 255).astype(np.uint8)[None], 24, 0), str(yol), 24)
    return str(yol)


@FFMPEG
def test_renk_farki_gercek_videoda_azalir_ve_sahne_icinde_sabittir(tmp_path):
    parcalar = [_klip(tmp_path / f"p{i}.mp4", c) for i, c in enumerate([(120, 110, 100), (118, 112, 102), (110, 125, 90)])]
    once = renk.fark([renk.oku(p) for p in parcalar])
    notlar = []
    u.renk_esitle(parcalar, "a ||| b ||| c", None, notlar)
    out = str(tmp_path / "b.mp4")
    u.birlestir(parcalar, 1.0, out)
    bolum = []
    for i in range(3):
        b = str(tmp_path / f"s{i}.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(i + .01), "-i", out, "-t", "0.95", "-c:v", "libx264", "-qp", "0", b], check=True)
        bolum.append(renk.oku(b))
    assert once > 8 and renk.fark(bolum) < 0.6 * once, (once, renk.fark(bolum), notlar)
    k3 = np.frombuffer(_kareler(str(tmp_path / "s2.mp4")), np.uint8).reshape(-1, 72 * 128 * 3 // 2).mean(1)
    assert np.ptp(k3) < 0.5                                     # LUT sabit: titreme yok


@FFMPEG
def test_lutsuz_birlestirme_kayipsiz_ve_bozuk_olcum_isi_dusurmez(tmp_path):
    p = [_klip(tmp_path / "a.mp4", (90, 90, 90)), _klip(tmp_path / "b.mp4", (90, 90, 90))]
    u.birlestir(p, 1.0, str(tmp_path / "o.mp4"))
    assert _kareler(str(tmp_path / "o.mp4")) == _kareler(p[0]) + _kareler(p[1])
    (tmp_path / "bozuk.mp4").write_bytes(b"x")
    notlar = []
    u.renk_esitle([p[0], str(tmp_path / "bozuk.mp4")], "a ||| b", None, notlar)
    assert "atlandı" in notlar[0] and not list(tmp_path.glob("*.cube"))


# --- hat -----------------------------------------------------------------------
def _hat(tmp_path, monkeypatch, prompt, parca, kurulum_rc=0, gpu=1, dusen=()):
    monkeypatch.setattr(u, "gpu_sayisi", lambda: gpu)
    monkeypatch.setattr(u, "CIKTI", str(tmp_path))
    monkeypatch.setattr(u.time, "sleep", lambda _: None)
    monkeypatch.setattr(u, "renk_esitle", lambda *_: None)
    cagrilar, dusen = [], list(dusen)

    def calistir(cmd, zaman, ortam):
        cagrilar.append((cmd, ortam))
        if cmd[0] == "bash":
            return kurulum_rc, "kurulum"
        if "otonom_kareler.py" in cmd[1]:
            Path(cmd[cmd.index("--sonuc") + 1]).write_text(json.dumps({"kareler": ["x"], "benzerlik": [0.8]}))
            return 0, "ok"
        if dusen:
            return dusen.pop(), "düştü"
        Path(cmd[cmd.index("--liste") + 1]).write_text(json.dumps(["p"] * parca))
        return 0, "ÖZET: tamam"
    notlar = []
    out = u.goruntu_uret(prompt, parca, True, "1", 7, "py", str(tmp_path), calistir, notlar)
    return out, [c for c in cagrilar if "otonom_render.py" in " ".join(c[0])], cagrilar, notlar


def test_hat_kareleri_cizer_ve_rendera_verir(tmp_path, monkeypatch):
    out, render, hepsi, notlar = _hat(tmp_path, monkeypatch, " ||| ".join(SAHNELER), 3)
    assert out and "--kareler" in render[0][0] and "--zincir" not in render[0][0] and "tek ana görselden" in notlar[0]
    # yarım kalan iş: kareler yeniden çizilmez
    _, _, hepsi2, _ = _hat(tmp_path, monkeypatch, " ||| ".join(SAHNELER), 3)
    assert not any("otonom_kareler.py" in " ".join(c[0]) for c in hepsi2)


def test_senaryosu_degisen_is_eski_hikayenin_karelerini_kullanmaz(tmp_path):
    """Pod yarıda kapandı, iş aynı kimlikle yeniden yazıldı: ara klasörde eski senaryonun kareleri durur."""
    cizilen, notlar, ref, rc = [], [], tmp_path / "ref.png", [0]

    def calistir(cmd, zaman, ortam):
        if cmd[0] != "bash":
            cizilen.append(cmd[cmd.index("--prompt") + 1])
            if not rc[0]:
                Path(cmd[cmd.index("--sonuc") + 1]).write_text(json.dumps({"kareler": [cizilen[-1]], "benzerlik": [0.8]}))
            return rc[0], "ok"
        return 0, "ok"

    def kareler(prompt, dikey=True, referans=""):
        yol = u.sahne_kareleri(prompt, dikey, 7, str(tmp_path), calistir, notlar, referans)
        return yol and json.loads(Path(yol).read_text())["kareler"]

    assert kareler("eski") == kareler("eski") == ["eski"] and len(cizilen) == 1
    assert kareler("yeni") == ["yeni"] and len(cizilen) == 2
    assert kareler("yeni", dikey=False) and len(cizilen) == 3               # biçim değişti: dikey kare yatay videoya konmaz
    ref.write_bytes(b"kahraman")
    assert kareler("yeni", False, str(ref)) and kareler("yeni", False, str(ref)) and len(cizilen) == 4
    rc[0] = 1                                                                # yeni çizim yarıda kaldı, resimlerin bir kısmı değişti
    assert kareler("üçüncü") is None and "UYARI" in notlar[-1]
    assert cizilen[4:] == ["üçüncü"] * 2                                     # düşen çizim bir kez de gerçek fotoğraf modeli olmadan denendi
    rc[0] = 0
    assert kareler("yeni", False, str(ref)) == ["yeni"] and len(cizilen) == 7


def test_gorsel_model_yoksa_zincire_duser_ve_uyarir(tmp_path, monkeypatch):
    out, render, _, notlar = _hat(tmp_path, monkeypatch, "a ||| b", 2, kurulum_rc=1, gpu=4)
    assert out and len(render) == 1 and "--zincir" in render[0][0] and "--kareler" not in render[0][0]
    assert notlar[0].startswith("UYARI")


def test_tek_sahnede_ek_adim_yok(tmp_path, monkeypatch):
    _, render, hepsi, _ = _hat(tmp_path, monkeypatch, "a", 3)
    assert len(hepsi) == 1 and "--zincir" not in render[0][0]


def test_cok_gpu_is_boler_ve_dusen_pay_yeniden_denenir(tmp_path, monkeypatch):
    out, render, _, _ = _hat(tmp_path, monkeypatch, "a ||| b ||| c", 3, gpu=2, dusen=[1])
    assert out == ["p"] * 3 and len(render) == 4
    assert {(c[c.index("--pay") + 1], o["CUDA_VISIBLE_DEVICES"]) for c, o in render} == {("0/2", "0"), ("1/2", "1")}


def test_kurulum_surumleri_sabit():
    m = (KOK / "video/runpod/gorsel_kurulum.sh").read_text(encoding="utf-8")
    assert all(x in m for x in ("torch==2.6.0", "diffusers==0.43.0", "transformers==5.27.1", "k.MODEL_SURUM", "k.OLCER_SURUM"))


def test_vae_butun_cozer_bellek_yetmezse_karoya_duser(monkeypatch):
    torch = pytest.importorskip("torch")
    monkeypatch.setattr(r, "karti_bekle", lambda: None)
    vae = _minik_pipe(False).vae
    z = torch.randn(1, 16, 2, 4, 4)
    with torch.inference_mode():
        beklenen = vae.decode(z).sample
        r.karosuz_coz(vae)
        assert torch.equal(vae.decode(z).sample, beklenen) and not vae.use_tiling
        vae = _minik_pipe(False).vae
        asil, cagri = vae.decode, []

        def dar(z, *a, **k):
            cagri.append(vae.use_tiling)
            if not vae.use_tiling:
                raise torch.cuda.OutOfMemoryError("dolu")
            return asil(z, *a, **k)
        vae.decode = dar
        r.karosuz_coz(vae)
        assert vae.decode(z).sample.shape == beklenen.shape and cagri == [False, False, True]     # önce bütün yeniden denenir
        vae.decode(z)
        assert cagri == [False, False, True, True]                     # sonraki parçalarda boşuna yeniden denenmez


def test_uzun_promptun_sonu_modele_ulasir(capsys):
    pipe = _minik_pipe(False)
    kisa, uzun = "a" * 300 + "x" * 100, "a" * 300 + "y" * 100      # sahte tokenizer: 1 harf = 1 token
    k_ = r.promptlari_kodla(pipe, [kisa, uzun], "kötü", 5.0, "cpu")
    assert k_[kisa][0].shape[1] == k_[kisa][1].shape[1] == r.METIN_SINIRI == 512
    assert not np.allclose(k_[kisa][0][0, 300:400], k_[uzun][0][0, 300:400])
    assert "UYARI" not in capsys.readouterr().out
    r.promptlari_kodla(pipe, ["a" * 600], "", 1.0, "cpu")
    assert "sonu kesilmiş" in capsys.readouterr().out


def test_hazir_kaliplar_uzuv_adi_anmaz():
    """Kalıpta geçen el/kol, olumsuz yazılsa bile hayvan kahramana insan eli çizdiriyordu."""
    import re
    for metin in (k.KIMLIK, k.YER_KIMLIK, k.ANATOMI, k.ana_prompt("An owl.", ["It flies."], "Film still."), f"{k.DIZI_KIMLIK} {k.ANATOMI}"):
        assert not re.search(r"\b(hands?|arms?|fingers?|human)\b", metin, re.I)
        assert k.ANATOMI in metin


def _ayrinti(metin):
    """Ayrıntı planının kimlik cümlesi; kişi görünmüyorsa giysisi istenmez."""
    return k.AYRINTI_KIMLIK.format(k.AYNI_YER if k.KISININ.search(metin) else k.AYNI_YER.replace(", clothes", ""))


@pytest.mark.parametrize("metin,beklenen", [
    ("He runs. A waist-up medium tracking shot follows", 2), ("A medium profile shot drifts", 2), ("Medium shot, 50mm lens", 2),
    ("An over-the-shoulder shot follows the action", 0), ("A close-up of the face, 85mm", 3), ("Tight shot on the eyes", 3),
    ("A close-up shot slowly pushes in", 3), ("Extreme closeup", 3), ("A close-up of the work being done", 1),
    ("A wide full-body shot", 4), ("Medium wide shot", None), ("He closes the door", None),
    ("A close-up of the brass lamp", 1), ("Close-up on his hands as he works", 1), ("Close-up of her lamp near the window", 1),
    ("Close-up of his weathered face", 3), ("Close-up of the old man, rain falling", 3), ("Close-up on her, 85mm", 3),
    ("Medium close-up of the lamp", 2), ("The camera starts wide and ends in a close-up of his face", None),
    ("A wide full-body shot pushes in to a close-up of the face", 4), ("An establishing shot, then a medium shot", None),
    ("A close-up of the face pulls back to a wide shot", 3), ("He takes a medium rope, wide shot at 24mm", None),
    ("A long tracking shot in close-up", 3), ("A long shot, then a close-up", None), ("A wide-angle close-up of the face", 3)])
def test_yakin_olcek_kadraj_cumlesiyle_baslar(metin, beklenen):
    p = k.sahne_promptu(f"{KAHRAMAN}.", metin, STIL)
    bas = "" if beklenen is None else re.split(r"\{\}", k.KADRAJLAR[beklenen][1])[0]
    assert p.startswith(bas) and (_ayrinti(metin) if beklenen == k.AYRINTI else k.KIMLIK) in p
    assert beklenen is not None or p.startswith(k.KIMLIK)
    assert metin.replace("An over-the-shoulder", "a rear three-quarter") in p


def test_uzun_promptta_stil_degil_kahraman_ayrintisi_duser():
    ayrinti = [f"He has detail number {i} described at length." for i in range(40)]
    p = k.sahne_promptu(" ".join([f"{KAHRAMAN}.", *ayrinti, f"{DUNYA}."]), "He runs.", f"{STIL}.")
    assert len(p) <= k.PROMPT_HARF and p.endswith(f"{DUNYA}. {STIL}.") and f"{KAHRAMAN}." in p and ayrinti[0] not in p


@pytest.mark.parametrize("kahraman,metin,beklenen", [
    ("A retired captain with a grey beard.", "Close-up of the captain's weathered face", 3),
    ("A small brass robot, one blue eye.", "A close-up of the robot's glowing eye", 3),
    ("A ragged white owl with one cracked silver wing.", "Close-up of the owl", 3),
    ("A ragged white owl with one cracked silver wing.", "Close-up of the owl's cracked wing", 1),
    ("A ragged white owl with one cracked silver wing.", "Close-up of its curved beak", 3),
    ("A thin red fox in a snowy coat.", "A close-up of the fox as it leaps", 3),
    ("A thin red fox in a snowy coat.", "A close-up of the lamp beside the fox", 1),
    ("An old lighthouse keeper with a lantern.", "Close-up on the old keeper", 3),
    ("An old lighthouse keeper with a lantern.", "Close-up on the lighthouse lens", 1),
    ("A robot named Kiko with round eyes.", "Close-up of Kiko, rain falling", 3),
    ("Selin is a tall woman with red hair.", "Close-up of Selin, rain falling", 3),
    ("Wooden crates and a small boat.", "Close-up of the wooden lid", 1),
    ("Two brothers with curly hair.", "Close-up of their faces", 3), ("Two brothers with curly hair.", "Close-up of the brothers", 3),
    ("A tired man.", "Close-up on the two of them", 3), ("A tired man.", "Close-up of his trembling lips", 3),
    ("A tired man.", "Close-up of the girl's wet cheek", 3), ("A tired man.", "The camera pushes in on their faces", 2),
    # Eşyanın yüzü, başı ve ağzı yüz değildir; kişinin eli de eldir
    ("A tired man.", "Close-up of the clock face", 1), ("A tired man.", "Close-up of the head of the hammer", 1),
    ("A tired man.", "Close-up of the mouth of the cave", 1), ("A tired man.", "Close-up of the hands of the man", 1),
    ("A tired man.", "Close-up of the back of the man's hand", 1), ("A tired man.", "Close-up of a couple of coins", 1),
    ("A tired man.", "Close-up of a photo of the couple", 1), ("A tired man.", "Close-up of the couple", 3),
    ("A tired man.", "Close-up of the silhouette of the man in the doorway", 3), ("A tired man.", "Close-up of the back of the girl", 3),
    ("Two brothers with curly hair.", "Close-up of the silhouettes of the brothers", 3)])
def test_kahramanin_kendisi_esya_sayilmaz(kahraman, metin, beklenen):
    assert k._kadraj_no(metin, kahraman) == beklenen


IKI = "Second character: the shepherd boy, a ten-year-old with short black hair, a brown wool tunic and rope sandals. "


def test_ikinci_kisi_ana_gorsele_ve_ortak_kisma_sizmaz():
    sahneler = [f"A golden eagle. A misty pass. {IKI}{e} {STIL}" for e in ("It dives.", "It climbs.", "It lands.")]
    temiz, kisiler = k.ikinci_ayir(sahneler)
    assert set(kisiler) == {IKI.removeprefix("Second character: ").strip()}
    kahraman, bas, ozel, son, yerler = k.yerlere_ayir(sahneler)
    assert (bas, ozel, son) == ("A golden eagle. A misty pass.", ["It dives.", "It climbs.", "It lands."], STIL)
    assert "boy" not in k.ana_prompt(bas, ozel, son)
    assert k.ikinci_ayir(["It dives. It lands."]) == (["It dives. It lands."], [""])


def test_ikinci_kisi_baska_yer_ayrimini_bozmaz():
    sahneler = [f"A golden eagle. A misty pass. {IKI}It dives. {STIL}", f"A golden eagle. A misty pass. It climbs. {STIL}",
                f"A golden eagle. Inside a stone hut at dusk. {IKI}It lands. {STIL}"]
    kahraman, bas, ozel, son, yerler = k.yerlere_ayir(sahneler)
    assert yerler == ["", "", "Inside a stone hut at dusk."]
    assert not any("boy" in o for o in ozel) and [bool(x) for x in k.ikinci_ayir(sahneler)[1]] == [True, False, True]


def test_ikinci_kisi_gectigi_sahneye_kendi_portresiyle_girer(tmp_path, monkeypatch):
    from PIL import Image

    promptlar, cizimler = [], []
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: promptlar.extend(p) or list(range(len(p))))
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [0.7] * len(a))

    def ciz(pipe, kod, w, h, tohum, cihaz, referanslar=None):
        gorsel = Image.new("RGB", (8, 8))
        cizimler.append((kod, referanslar, gorsel))
        return gorsel

    monkeypatch.setattr(k, "ciz", ciz)
    sahneler = [f"A golden eagle. A misty pass. {IKI}It dives. {STIL}", f"A golden eagle. A misty pass. It climbs. {STIL}",
                f"A golden eagle. A misty pass. {IKI}It lands. {STIL}"]
    sonuc = k.kareleri_uret(sahneler, 8, 8, 42, 4, str(tmp_path), "cpu")
    assert len(sonuc["kareler"]) == 3 and len(promptlar) == 5
    (portre_no, portre_ref, portre), (ana_no, _, ana), *kareler = cizimler
    assert (ana_no, portre_no, portre_ref) == (0, 4, None) and promptlar[4].startswith("Full-body portrait of the shepherd boy")
    assert [[id(x) for x in r] for _, r, _ in kareler] == [[id(ana), id(portre)], [id(ana)], [id(ana), id(portre)]]
    assert ["second reference image" in p for p in promptlar] == [False, True, False, True, False]


DAGCI, KARDES = "A man in his late 20s, athletic build. An ice cave.", "the younger brother, a teenage boy, pale face, wearing a cream sweater."


@pytest.mark.parametrize("olay, yalniz", [
    ("The younger brother looks upward toward the rope. The ice walls press in around him. Close-up of the face, 85mm lens.", True),
    ("Trembling in the dark, the younger brother reaches for the rope. Close-up of the face.", True),
    ("The younger brother looks up. Wide full-body shot.", False), ("He pulls the younger brother up. Close-up of the face.", False),
    ("The younger brother stares at him. Close-up of the face.", False), ("The younger brother cries in his arms. Close-up of the face.", False),
    ("The younger brother and the man pull the rope. Medium close-up.", False), ("The younger brother takes her hand. Close-up of the face.", False),
    ("The younger brother's hand slips from the rope. Close-up of the hand.", False), ("The younger brother wipes his nose with his sleeve. Close-up.", True),
    ("The younger brother clings to his back. Close-up of the face.", False), ("The younger brother whispers something in his ear. Close-up.", False),
    ("The younger brother stares at his rescuer. Close-up.", False), ("The younger brother reaches for the rope. Close-up, over-the-shoulder shot.", False),
    ("The younger brother reaches for the rope. Close-up from behind the man.", False),
    # Başındaki "He" kahramandır: yaşlı arıcı kendi yakın planından bütünüyle düşmüştü (31 Aralık)
    ("He halts abruptly, the younger brother walking closely beside him. Close-up of the face.", False), ("His hands shake, the younger brother standing beside him. Close-up of the face.", False),
    ("His lips blue, the younger brother reaches for the rope. Close-up of the face.", True)])
def test_yakin_planda_yalniz_ikinci_kisi_taninir(olay, yalniz):
    assert k.yalniz_ikinci(DAGCI, olay, KARDES) is yalniz and not k.yalniz_ikinci(DAGCI, olay, "")


@pytest.mark.parametrize("bas, ikinci, olay, beklenen", [
    ("dede", "torun", "The old man carries the little girl in his arms.", "The old man carries the granddaughter in his arms."),
    ("dede", "torun", "He lifts the sleeping girl. Close-up, focus on the girl.", "He lifts the sleeping granddaughter. Close-up, focus on the granddaughter."),
    ("tilki", "torun", "The fox licks the girl's cheek.", "The fox licks the granddaughter's cheek."), ("kadin", "komsu", "She hands the old man a cup.", "She hands the neighbor a cup."),
    ("dede", "torun", "A girl waves as the girl laughs.", ""), ("kiz", "torun", "The girl hugs the granddaughter.", ""), ("dede", "komsu", "The old man opens the door.", ""),
    ("dede", "torun", "The girls run.", "")])
def test_ikinci_kisi_genel_adiyla_anilinca_adi_yazilir(bas, ikinci, olay, beklenen):
    """"The girl" denen torunda kucaklama, kaldırma ve bakılan kişi kuralları hiç işlemiyordu (29 Aralık)."""
    bas = {"dede": "A retired tram driver of seventy-eight, stooped and thin.", "tilki": "A red fox with a white-tipped tail.", "kadin": "A young woman of twenty-five with red hair.",
           "kiz": "A girl of ten with red hair."}[bas]
    ikinci = {"torun": "the granddaughter, a girl of six with curly light brown hair.", "komsu": "the neighbor, an old man of seventy with a white beard."}[ikinci]
    [metin], [tarif] = k.ikinci_ayir([f"{bas} A small attic room. Second character: {ikinci} {olay}"])
    assert (metin, tarif) == (f"{bas} A small attic room. {beklenen or olay}", ikinci)


@pytest.mark.parametrize("bas, ikinci, olay, yalniz", [
    ("dede", "torun", "The granddaughter whispers into the old man's ear.", False), ("dede", "torun", "The granddaughter smiles at the old man.", False),
    ("dede", "torun", "The granddaughter tugs at her grandfather's sleeve.", False), ("postaci", "ogul", "The son looks up at his mother.", False),
    ("dede", "torun", "The granddaughter looks up at the ceiling.", True), ("dede", "torun", "The granddaughter, a little girl, bites into the bread.", True),
    ("dede", "ogul", "The son nods to the old man.", False), ("dede", "ogul", "The son stands up, a tired young man.", True),
    ("postaci", "kopek", "The stray dog licks the woman's cheek.", False), ("postaci", "kopek", "The stray dog watches the road.", True),
    ("kopek", "oglan", "The boy strokes the animal.", False), ("kopek", "oglan", "The boy blows on his cold hands.", True)])
def test_genel_adiyla_anilan_kahraman_sahnededir(bas, ikinci, olay, yalniz):
    """Tarifi "a retired tram driver" olan dede sahnede "the old man" diye anılınca torunun yanında hiç çizilmiyordu (29 Aralık)."""
    kim = {"dede": "A retired tram driver of seventy-eight, stooped and thin, with bushy white eyebrows, wearing a dark red cardigan.",
           "torun": "the granddaughter, a girl of six with curly light brown hair, wearing a pale green nightgown.",
           "ogul": "the son, a young man of twenty with short black hair, wearing a blue shirt.",
           "postaci": "A mountain postwoman in her thirties, with a round freckled face, wearing a bright yellow parka.",
           "kopek": "a large shaggy grey dog with one white front paw.", "oglan": "the boy, a boy of nine with red hair."}
    ikinci = kim[ikinci] if ikinci != "kopek" else f"the stray dog, {kim['kopek']}"
    assert k.yalniz_ikinci(kim[bas], f"{olay} Close-up of the face, 85mm lens at eye level.", ikinci) is yalniz
    assert not k.yalniz_ikinci(kim[bas], f"{olay} Waist-up medium shot, focus on both faces.", ikinci)


def test_cinsi_yazmayan_ikinci_kisi_zamiriyle_taninir():
    """"In a dark chapel, the monk shelters the flame with his palm. He is smiling" (mumcu kadın, 2 Ocak): yakın planda keşişin yanına dükkândaki kadın da çiziliyordu."""
    from otonom_kareler import yalniz_ikinci

    kesis, olay = "the monk, a tall gaunt monk of sixty with a tonsure, wearing a rough brown habit.", "In a dark chapel, the monk shelters the flame with his palm. He is smiling. Close-up, side view."
    assert yalniz_ikinci("A candle maker of forty-five, rosy, wearing a blue apron over a cream dress.", olay, kesis)
    assert not yalniz_ikinci("A candle maker of forty-five with a grey beard, wearing a blue apron.", olay, kesis)
    assert not yalniz_ikinci("A candle maker of forty-five, rosy, wearing a blue apron over a cream dress.", olay.replace("He is smiling", "She is smiling"), kesis)


def test_yalniz_ikinci_kisinin_sahnesi_kendi_portresinden_cizilir(tmp_path, monkeypatch):
    """Kahramanın tarifi ve görseli verilince yakın plana iki yüz sığdırılır. Aynı yerdeki sonraki sahne de bu kareye bakmaz: kahraman onda yok."""
    from PIL import Image

    promptlar, cizimler = [], []
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: promptlar.extend(p) or list(range(len(p))))
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [0.7] * len(a))

    def ciz(pipe, kod, w, h, tohum, cihaz, referanslar=None):
        cizimler.append((kod, referanslar, Image.new("RGB", (8, 8))))
        return cizimler[-1][2]

    monkeypatch.setattr(k, "ciz", ciz)
    kah, yer, iki = "A man in his late 20s, wearing a navy parka.", "Inside a dark cavern at dusk.", f"Second character: {KARDES} "
    sahneler = [f"{kah} An ice cave. He runs. {STIL}", f"{kah} An ice cave. He climbs. {STIL}",
                f"{kah} {yer} {iki}The younger brother looks up. Close-up of the face. {STIL}", f"{kah} {yer} He crawls in. {STIL}"]
    s = k.kareleri_uret(sahneler, 8, 8, 42, 1, str(tmp_path), "cpu")
    portre, ana = cizimler[0][2], cizimler[1][2]
    assert promptlar[5].startswith("Full-body portrait of the younger brother") and cizimler[0][0] == 5
    assert [[id(x) for x in r] for _, r, _ in cizimler[2:]] == [[id(ana)], [id(ana)], [id(portre)], [id(ana)]]
    assert "navy parka" not in promptlar[3] and "The younger brother, a teenage boy" in promptlar[3] and "second reference" not in promptlar[3]
    assert "completely different place" in promptlar[3] and "completely different place" in promptlar[4]
    assert s["yeni_yer"] == [False, False, False, True] and s["ayrinti"] == [False] * 4


@pytest.mark.parametrize("kahraman,beklenen", [
    ("An ancient golden eagle, muscular body, chest covered in bronze armor.", "A real living eagle"),
    ("A thin gray wolf with a red scarf.", "standing on all fours"),
    ("An old lighthouse keeper with a pet owl.", ""), ("A captain of the wolf guard.", ""),
    ("A small robot dog, dented steel body.", ""), ("An anthropomorphic fox, wearing a trench coat.", "")])
def test_hayvan_kahraman_kendi_bedeniyle_istenir(kahraman, beklenen):
    cumle = k.gercek_beden(kahraman)
    assert beklenen in cumle and bool(cumle) == bool(beklenen)
    assert not re.search(r"\b(hands?|arms?|legs?|feet|fingers?)\b", cumle)
    if cumle:
        assert k.ana_prompt(f"{kahraman} A pass.", ["It runs."], STIL).startswith(k.gercek_beden(kahraman, ana=True))
        assert cumle in k.sahne_promptu(f"{kahraman} A pass.", "It runs.", STIL)


def test_ana_gorselin_kopyasi_kabul_edilmez():
    assert not k.kabul(0.94) and not k.kabul(0.935) and k.kabul(0.92)
    assert k.en_iyi([0.97, 0.94, 0.95]) == 1
    assert k.en_iyi([0.94, 0.30, 0.33]) == 2


def test_celisen_kamera_cumleleri_ilk_kareden_duser():
    kartal = "An ancient golden eagle, sharp amber eyes."
    sahne = ("The eagle launches from a crag. Dust blows. Close-up of the eagle's eye, amber and focused. A veil of mist swirls. "
             "Over-the-shoulder tracking shot follows the eagle.")
    assert k.tek_olcek(sahne, kartal) == "The eagle launches from a crag. Dust blows. A veil of mist swirls."
    metin = k.sahne_promptu(kartal, sahne, STIL)
    assert not any(cumle and cumle in metin for _, cumle in k.KADRAJLAR)
    for ayni in ("It dives. Close-up of the boy's face, eyes wide. Close-up of the face captures the tension.",
                 "It dives. Medium waist-up shot captures the motion.", "It dives. It lands."):
        assert k.tek_olcek(ayni, kartal) == ayni
    acilis = "Wide shot of the pass, the eagle dives. It lands. Close-up of the eagle's eye."
    assert k.tek_olcek(acilis, kartal) == "Wide shot of the pass, the eagle dives. It lands."


def test_ikinci_kisili_uzun_sahnede_stil_sigar():
    kahraman = "An ancient golden eagle, " + "sharp amber eyes, dark feathers, " * 9 + "a scarred wing."
    dunya = "A misty mountain pass at twilight, " + "gray granite cliffs, cold fog, " * 11 + "deep indigo sky."
    sahne = "The eagle dives. " + "Pebbles scatter over the edge of the cliff. " * 13 + "Close-up of the boy's face."
    p = k.sahne_promptu(f"{kahraman} {dunya}", sahne, STIL, k.KIMLIK, IKI.removeprefix("Second character: ").strip())
    assert len(p) <= k.PROMPT_HARF and p.endswith(STIL) and "shepherd boy" in p and dunya in p and kahraman in p
    assert "The eagle dives." in p and "Close-up of the boy's face." in p and 0 < p.count("Pebbles scatter") < 13


def test_ikinci_kisi_ve_nesne_yeni_yerde_sinira_sigar():
    """Kimlik cümleleri uzun kalınca metin 554 token oldu, model sonundaki stili kesti; kahramanın gözü ve giysisi de düşmüştü."""
    bas = ("A man in his seventies with a short white beard, pale blue eyes and deep wrinkles, wearing a heavy dark navy wool sweater, "
           "brown canvas trousers and black rubber boots, with a bright yellow knitted cap on his head.")
    yer = "Inside the small round lantern room of the lighthouse, tall panes in iron frames, one massive glass lens on a brass stand."
    eylem = "He climbs the iron ladder with the storm lantern while the shepherd boy pushes him from below."
    doku = ("Cold spray bursts over the iron and runs down the steps from left to right.", "Tiny flakes of rust cling to the wet grain.",
            "A blurred coil of rope sits in the near corner and the darker wall falls away behind.")
    isik = "Light from the single window strikes from the side and leaves half of the face in shadow while mist drifts through it."
    kamera = "Over-the-shoulder tracking shot, 35mm lens at eye level, focus on the hands ahead."
    kisi = "the shepherd boy, a ten-year-old boy with short brown hair, a green wool vest, grey trousers and muddy boots."
    nesne = "the storm lantern, a small dented brass lantern with a round red glass and a thin wire handle, as big as a loaf of bread."
    for uzatma in (1, 4):
        p = k.sahne_promptu(bas, " ".join([yer, eylem, *doku * uzatma, isik, kamera]), STIL, k.YER_KIMLIK, kisi, nesne)
        assert len(p) <= k.PROMPT_HARF and p.endswith(STIL)
        assert all(x in p for x in (k.KISA_YER_KIMLIK, kisi, nesne, yer, eylem, isik, kamera.replace("Over-the-shoulder", "rear three-quarter"),
                                    "pale blue eyes", "yellow knitted cap"))
    assert k.KISA_IKINCI.format(tarif=kisi) in p and k.KISA_NESNE.format(sira="third", tarif=nesne) in p and p.count("coil of rope") < 4
    kisa = k.sahne_promptu(bas, f"{yer} {eylem} {kamera}", STIL, k.YER_KIMLIK, "", nesne)
    assert k.YER_KIMLIK in kisa and k.NESNE_KIMLIK.format(sira="second", tarif=nesne) in kisa      # sığan metin kısalmaz


def test_sinir_asilinca_sahnenin_eylem_kamera_ve_nesne_cumlesi_dusmez():
    cumleler = ["Inside a bakery, brick oven.", "She runs.", "The brass key falls.", "Dust hangs.", "Warm light falls.", "85mm lens."]
    assert k._dusecek_sahne(cumleler, "A tall woman.", ["", "the brass key, with a red ribbon."]) == 3
    assert k._dusecek_sahne(cumleler[:3] + cumleler[4:], "A tall woman.", ["", "the brass key, with a red ribbon."]) == 3
    assert k._dusecek_sahne(cumleler[:3] + cumleler[5:], "A tall woman.", ["", "the brass key, with a red ribbon."]) is None
    assert k._dusecek_sahne([], "", []) is None


def test_sinir_asilinca_kahramanin_isi_dokudan_ve_isiktan_sonra_duser():
    """Susuz Göçebe'nin finalinde suyu avuçlaması düşmüş, ıslak yağmurluk kalmıştı (29 Aralık)."""
    c = ["He arrives at the dark pool.", "The raincoat is soaked at the hem.", "Low sun strikes the water.", "He bends, cupping the clear water in his hands.", "85mm lens."]
    sira = []
    while (i := k._dusecek_sahne(c, "A nomad of 37, lean.", ["", ""])) is not None:
        sira.append(c.pop(i))
    assert sira == ["The raincoat is soaked at the hem.", "Low sun strikes the water.", "He bends, cupping the clear water in his hands."]
    for isi in ("Slowly, the nomad kneels.", "Her fingers close around the rope.", "With both hands, she lifts the lid.", "It lowers its head and drinks.", "He slowly opens the box."):
        assert k._isini_soyler(isi, "A nomad of 37, lean."), isi
    for degil in ("He is calm.", "She wears a red coat.", "His scarf flutters as he walks.", "A sugar cube sits in front, he runs in the middle.", "Dust rises while he digs.", "It has long ears."):
        assert not k._isini_soyler(degil, "A nomad of 37, lean."), degil


@pytest.mark.parametrize("stil", ["Pixar-style 3D animated film look.", "Anime film look, painted skies.", "Miniature world, tilt-shift."])
def test_cizgi_film_tarzinda_gercek_hayvan_istenmez(stil):
    tilki = "A small red fox with a blue jacket."
    assert "photographed in nature" not in k.ana_prompt(tilki, ["It runs."], stil) + k.sahne_promptu(tilki, "It runs.", stil)
    assert "photographed in nature" in k.ana_prompt(tilki, ["It runs."], STIL)


def test_yavru_hayvan_ve_giysisiz_hayvan():
    assert k.gercek_beden("A playful Bengal tiger cub, bright eyes.").startswith("A real living tiger cub")
    assert not k.gercek_beden("A clever boy scout cub.")
    assert "What it wears" not in k.gercek_beden("A lean gray wolf, torn ear.")
    assert "What it wears" in k.gercek_beden("A lean gray wolf with a red scarf.")


SELIN = ("Selin is a young android with white ceramic skin. Her face features soft blue eyes. Her hair is short and black. "
         "She wears a dark grey jumpsuit. Her hands are mechanical. " + "Her joints hum with quiet energy as she moves around. " * 24 +
         "The ground is cracked and wet. The only light is blue moonlight.")


def test_uzun_tarifte_goz_sac_ve_giysi_cumlesi_dusmez():
    p = k.sahne_promptu(SELIN, "She presses the button. " + "Light ripples over the city roofs. " * 12, STIL)
    assert len(p) <= k.PROMPT_HARF and p.endswith(STIL)
    assert "blue eyes" in p and "short and black" in p and "grey jumpsuit" in p and "blue moonlight" in p
    assert p.count("Her joints hum") < 24


def test_yuze_yaklasan_kamera_yakin_kadraj_ister():
    for c in ("The camera pushes in slowly on her face.", "Slow push in towards the eyes.", "The camera moves closer to his face."):
        assert k.kadraj(f"Selin reaches out. {c}") == k.KADRAJLAR[2][1], c
    for c in ("The camera pushes in on the tower.", "She moves into the dark hall. Her face is calm.", "The camera pulls back."):
        assert not k.kadraj(c), c


def test_yakin_kadrajda_zemin_cumlesi_yazilmaz():
    assert "The ground is" not in k.sahne_promptu(SELIN, "She waits. Waist-up medium shot.", STIL)
    assert "The ground is" in k.sahne_promptu(SELIN.replace("Her joints hum with quiet energy as she moves around. ", ""), "She waits.", STIL)


def test_omuz_ustu_cekim_tek_kiside_ikinci_kahraman_cizdirmez():
    sahne = "Selin dives. The camera tracks her in a dynamic over-the-shoulder shot."
    tek = k.sahne_promptu("Selin is an android.", sahne, STIL)
    assert "shoulder" not in tek and tek.startswith("The only character in the frame") and "rear three-quarter shot" in tek
    cift = k.sahne_promptu("Selin is an android.", sahne, STIL, ikinci="the old hunter, a man of seventy.")
    assert cift.startswith("Exactly two characters in the frame") and "only character" not in cift
    assert "rear three-quarter shot" in cift and not re.search("over-the-shoulder|fill the near side", cift, re.I)
    kardes = k.sahne_promptu("Two brothers with curly hair.", sahne, STIL)
    assert kardes.startswith("The brothers are seen from behind at a three-quarter angle.") and "only character" not in kardes


def test_hayvanin_kendi_tuyu_giysi_sayilmaz():
    assert "What it wears" not in k.gercek_beden("A lean wolf with a thick winter coat and a white ring around one eye.")
    assert "What it wears" in k.gercek_beden("A lean wolf in a torn coat.")


# --- ana nesne ----------------------------------------------------------------
KART = "Key object: the bank card, a thin deep blue plastic card with a small silver chip. "


def _sahte_cizim(monkeypatch, puan=lambda bakilan, aday: 0.7):
    """(promptlar, cizimler): cizimler (kod, referans görsellerin çizim sırası, tohum) listesidir."""
    from PIL import Image

    promptlar, cizimler = [], []
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: promptlar.extend(p) or list(p))
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [puan(ana, x) for x in a])

    def ciz(pipe, kod, w, h, tohum, cihaz, referanslar=None):
        gorsel = Image.new("RGB", (8, 8))
        cizimler.append((kod, [next(i for i, g in enumerate(ciz.hepsi) if g is r) for r in referanslar or []], tohum))
        ciz.hepsi.append(gorsel)
        return gorsel

    ciz.hepsi = []
    monkeypatch.setattr(k, "ciz", ciz)
    return promptlar, cizimler


def test_ana_nesne_ortak_kisma_sizmaz_ve_eski_duzen_degismez():
    sahneler = [f"{KAHRAMAN}. {DUNYA}. {KART}He lifts the card. {STIL}.", f"{KAHRAMAN}. {DUNYA}. {KART}He runs. {STIL}.",
                f"{KAHRAMAN}. {ODA}. {IKI}{KART}He hides the card. {STIL}.", f"{KAHRAMAN}. {DUNYA}. He falls. {STIL}."]
    kahraman, bas, ozel, son, yerler = k.yerlere_ayir(sahneler)
    assert (kahraman, bas, son) == (f"{KAHRAMAN}.", f"{KAHRAMAN}. {DUNYA}.", f"{STIL}.")
    assert ozel == ["He lifts the card.", "He runs.", f"{ODA}. He hides the card.", "He falls."] and yerler == ["", "", f"{ODA}.", ""]
    assert k.nesne_ayir(sahneler)[1] == [KART[12:-1]] * 3 + [""] and k.nesne_ayir(["It dives."]) == (["It dives."], [""])


@pytest.mark.parametrize("ele_alir", [True, False])
def test_ana_nesnenin_tek_gorseli_onu_anan_sahnelere_referans_olur(tmp_path, monkeypatch, ele_alir):
    promptlar, cizimler = _sahte_cizim(monkeypatch)
    sahneler = [f"{KAHRAMAN}. {DUNYA}. {KART}He {'lifts' if ele_alir else 'sees'} the card. {STIL}.", f"{KAHRAMAN}. {DUNYA}. {KART}He runs. {STIL}.",
                f"{KAHRAMAN}. {DUNYA}. {IKI}{KART}The shepherd boy points at the card. {STIL}."]
    k.kareleri_uret(sahneler, 8, 8, 42, 4, str(tmp_path), "cpu")
    portre, nesne, ana, bir, iki, uc = cizimler
    assert portre[0].startswith("Full-body portrait") and nesne[0].startswith("Product photograph of the bank card, a thin deep blue")
    assert portre[1] == nesne[1] == [] and (tmp_path / "nesne_01.png").is_file()
    # Ana görsel nesneye bakar, ele alınan nesneyi ise göstermez; kartı anmayan ikinci sahneye kart referansı verilmez, yoksa kareye girer
    assert [x[1] for x in (ana, bir, iki, uc)] == [[] if ele_alir else [1], [2, 1], [2], [2, 0, 1]]
    assert ("The reference image shows the key object: the bank card" in ana[0]) is not ele_alir
    assert "The second reference image shows the key object" in bir[0] and "key object" not in iki[0]
    assert "The second reference image shows another character" in uc[0] and "The third reference image shows the key object" in uc[0]
    assert not any("Key object:" in p for p in promptlar)


def test_portre_ve_nesne_dizinin_her_bolumunde_ayni_tohumla_cizilir(tmp_path, monkeypatch):
    tohumlar = []
    for tohum in (1, 2):
        _, cizimler = _sahte_cizim(monkeypatch)
        k.kareleri_uret([f"{KAHRAMAN}. {DUNYA}. {IKI}{KART}{o} the card and the shepherd boy. {STIL}." for o in ("He sees", "He lifts")],
                        8, 8, tohum, 1, str(tmp_path / str(tohum)), "cpu")
        tohumlar.append([t for _, _, t in cizimler])
    assert tohumlar[0][:2] == tohumlar[1][:2] and tohumlar[0][2:] != tohumlar[1][2:]


# --- yakın kadraj, ölçü, metin sınırı -----------------------------------------
@pytest.mark.parametrize("cumle,beklenen", [
    ("He wears a grey work shirt with rolled sleeves, faded blue jeans and scuffed black leather boots.", "He wears a grey work shirt with rolled sleeves."),
    ("She wears leather boots, a green wool cloak and grey trousers.", "She wears a green wool cloak."),
    ("He and the girl strain against the iron gate, shoulders heaving, legs digging into the stone.", "He and the girl strain against the iron gate, shoulders heaving."),
    ("The old baker and his son lift the crate, boots in the snow.", "The old baker and his son lift the crate."),
    ("The water laps at his boots, cold and relentless, urging him to act quickly.", ""),
    ("One thin plastic bank card, deep blue with a silver chip, lies on the wet concrete floor.", "One thin plastic bank card, deep blue with a silver chip."),
    ("A cramped room with cracked walls, a wet concrete floor, a rusted table and one vending machine, late afternoon.",
     "A cramped room with cracked walls, a rusted table and one vending machine, late afternoon."),
    ("Wooden floor, white walls, morning light.", "White walls, morning light."),
    ("Cracked wet asphalt covers the ground, glowing with neon.", ""), ("Rain puddles cover the ground.", ""),
    ("He is six feet two inches tall with broad shoulders.", "He is six feet two inches tall with broad shoulders."),
    ("A cramped third-floor apartment with peeling walls, late afternoon.", "A cramped third-floor apartment with peeling walls, late afternoon."),
    ("A valley at the foot of a mountain.", "A valley at the foot of a mountain."), ("He pants heavily.", "He pants heavily."), ("The boots shine.", ""), ("He is a 6'2\" man with broad shoulders.", "He is a 6'2\" man with broad shoulders."),
    ("The forest floor glows under tall pines.", "The forest floor glows under tall pines."), ("A bronze bell hangs from its left leg.", ""),
    ("It has two broad feathered wings and two yellow taloned feet, and wears a red ring on its left leg.", "It has two broad feathered wings."),
    ("Inside a cramped cockpit with a metal floor, red light.", "Inside a cramped cockpit, red light."),
    ("A narrow cave with a sandy floor, cold blue light.", "A narrow cave, cold blue light."),
    ("A dim corridor with a wet tiled floor and flickering lamps, night.", "A dim corridor with flickering lamps, night."),
    ("A barn with straw on the floor and a red door.", "A barn with straw, a red door."),
    ("The baby, a baby in a white onesie, snugly swaddled in a yellow blanket that covers both legs and feet.", "The baby, a baby in a white onesie, snugly swaddled in a yellow blanket."),
    ("A tall man in black boots.", "A tall man."), ("Soft light, dusk.", "Soft light, dusk.")])
def test_yakin_kadrajda_cumlenin_yalniz_alt_kismi_duser(cumle, beklenen):
    assert k._ustu(cumle) == beklenen


@pytest.mark.parametrize("kahraman,ad", [
    ("A grey wolf one metre tall at the shoulder with thick fur.", "wolf"), ("A bald eagle about ninety centimetres tall with a white head.", "eagle"),
    ("A brown bear two and a half metres long, dark eyes.", "bear"), ("A one-metre-tall grey wolf.", "wolf"), ("A grey wolf, 1.2 m long.", "wolf"),
    ("A snow-covered old wolf with torn ears.", "wolf")])
def test_olcu_yazan_hayvan_tarifinde_tur_bulunur(kahraman, ad):
    assert k._ad(kahraman) == ad and f"a true {ad}" in k.gercek_beden(kahraman)


@pytest.mark.parametrize("kahraman,ad", [
    ("A boy about ten years old with freckles", "boy"), ("A girl aged 12 with braids", "girl"), ("A boy (10) with messy hair", "boy"),
    ("A 12-year-old girl named Ela", "girl"), ("A 1.9-metre-tall, muscular man with a shaved head", "man"), ("A robot made of brass with one eye", "robot"),
    ("A puppet carved from pale wood", "puppet"), ("A doll stitched together from old cloth", "doll"), ("A cat sitting on a fence", "cat"),
    ("A mouse the size of a thumb, brown fur", "mouse"), ("A wolf as big as a horse", "wolf"), ("A retired sea captain in a navy coat", "captain"),
    ("A pair of twin sisters with red hair", "sisters"), ("Selin is a twenty-five-year-old female android with a slim body", "android"),
    ("Pıt, a small round copper robot with one eye", "robot"), ("Selin, green eyes, long hair", "selin"), ("A viking in a fur cloak", "viking"),
    ("A black and white cat with a torn ear", "cat"), ("A 6'2\" tall man with a scar", "man"), ("A 5’7” woman with red hair", "woman"),
    ("A 5ft 10in woman with red hair", "woman"), ("A 1.85m man with a scar", "man"), ("Kaan (35), a tired firefighter", "firefighter"),
    ("A red 1967 Mustang with a dented door", "mustang"), ("A 1950s jukebox with a cracked dome", "jukebox")])
def test_kahramanin_ne_oldugu_her_tarifte_bulunur(kahraman, ad):
    """"The old is the only person": adı yaştan, malzemeden ya da duruştan sonraki sözcük sanılınca denetçi ve düzeltme metni bozuluyordu."""
    assert k._ad(f"{kahraman}. A stone pier at dawn.") == ad


def test_oyuncak_tasiyan_cocuk_oyuncak_sayilmaz():
    for insan in ("A girl clutching a toy rabbit in her arms", "A boy riding a toy horse"):
        assert k._makine(k.ANATOMI, insan) == k.ANATOMI, insan
    for makine in ("A toy soldier made of tin with a red coat", "Pıt, a small copper robot with one eye"):
        assert k._makine(k.ANATOMI, makine) != k.ANATOMI, makine


def test_hayvanin_giysisi_yakin_planda_ve_bagli_diye_istenmez():
    kartal = "A bald eagle with a white head. It has two feathered wings and wears a red cloth ring on its left leg. A radio mast."
    genis, yakin = (k.sahne_promptu(kartal, f"The eagle calls. A {x} shot.", STIL) for x in ("wide full-body", "close-up"))
    assert "What it wears is small and clearly visible over the feathers." in genis and "strapped" not in genis
    # Yakın planda bacaktaki halka da insan omzu da istenmez: kartal halkayı göstermek için pençesini el gibi kaldırıyordu
    assert "What it wears" not in yakin and yakin.startswith("Close-up, the head and neck fill the frame") and "A real living eagle" in yakin
    cekis = "The eagle pulls at a wire. A {} shot."
    assert "holding things only with its beak" in k.sahne_promptu(kartal, cekis.format("close-up"), STIL) and "holding things" not in yakin
    assert "holding things" not in k.sahne_promptu(kartal, cekis.format("wide full-body"), STIL)
    assert "and strapped over the fur" in k.gercek_beden("A grey wolf in leather armor. A valley.")
    assert "What it wears" not in k.gercek_beden("A grey wolf with amber eyes. A red scarf hangs on the fence.")
    assert k.sahne_promptu("A tall man. A room.", "He nods. A close-up shot.", STIL).startswith("Close-up, the head and shoulders fill")


def test_sinir_asilinca_sahnede_gecen_esya_ve_goz_cumlesi_kalir():
    bas = ("A lean man in his thirties. He has a narrow jaw and long fingers with old burns from years of work. He has brown eyes. "
           "A cramped office with bare walls and one window over a parking lot full of cars. The bank card is thin blue plastic. Late afternoon, cold light.")
    p = k.sahne_promptu(bas, "He lifts the bank card. " + "Water runs down his sleeve and drips. " * 44, STIL)
    assert len(p) <= k.PROMPT_HARF and k.KISA_KIMLIK in p
    assert all(x in p for x in ("brown eyes", "The bank card is thin", "Late afternoon", STIL)) and "narrow jaw" not in p


def test_ayrinti_cekiminde_kareyi_dolduran_sey_adiyla_istenir():
    for metin, ad in (("Macro insert shot of the bank card pinched between two fingers.", "the bank card"),
                      ("Insert shot of a front paw of the wolf breaking through the snow.", "a front paw of the wolf"),
                      ("Close-up on her hands tying the rope.", "her hands"),
                      ("A close-up of the card shows the altered amount.", "the card"), ("Macro insert shot of the show ticket.", "the show ticket"),
                      ("A close-up of the work being done.", "the point where the action happens")):
        p = k.sahne_promptu("A grey wolf with amber eyes. A valley.", metin, STIL)
        assert p.startswith(f"Detail close-up from very near, the frame filled by {ad}. {_ayrinti(metin)}") and "A real living wolf" not in p


def test_bel_ustu_sahnede_eylemin_ayak_kismi_yazilmaz_eylem_kalir():
    ozel = "She climbs the stairs with the horn on her back, one boot after another, one hand on the wall. Her boots slip. A waist-up medium shot."
    p = k.sahne_promptu("A woman in a green cloak. A ruined tower.", ozel, STIL)
    assert "She climbs the stairs with the horn on her back, one hand on the wall." in p and "boot" not in p
    assert "one boot after another" in k.sahne_promptu("A woman in a green cloak. A ruined tower.", ozel.replace("waist-up medium", "wide"), STIL)
    # Eylemin tamamı ayaksa cümle durur
    assert "Her boots slide on the wet floor." in k.sahne_promptu("A woman. A tower.", "Her boots slide on the wet floor. A waist-up shot.", STIL)


def test_hava_cumlesi_kahraman_sayilmaz():
    bas = ["A grey wolf.", "It has amber eyes.", "Its fur is thick.", "The wolf limps.", "It is a stormy late afternoon with grey clouds.", "Pines rise."]
    assert k._dunya(bas) == bas[4:] and k._dunya([]) == []
    assert k._dunya(["Selin is a tall woman.", "Selin wears a coat.", "A wet roof."]) == ["A wet roof."]


def test_genis_ve_tam_boy_ayni_sahnede_celismez():
    ozel = "He runs. A wide shot opens the scene. A wide full-body shot tracks beside him."
    assert k.tek_olcek(ozel) == ozel


def test_ayrinti_planinda_kahraman_tarif_edilmez_ve_genis_plan_kabul_edilmez(tmp_path, monkeypatch):
    puan = iter([0.6, 0.6, 0.83, 0.42, 0.13, 0.9, 0.7, 0.8, 0.5])
    _, cizimler = _sahte_cizim(monkeypatch, lambda ana, aday: next(puan))
    bas = "A lean man in his thirties. He wears a grey shirt. The man has a scar. A cramped office, cold light."
    ara = "Macro insert shot of the bank card between two fingers"
    s = k.kareleri_uret([f"{bas} {KART}{o}. {STIL}." for o in ("He lifts the card", "He runs with the card", ara, ara + ", dust")],
                        8, 8, 1, 4, str(tmp_path), "cpu")
    p = cizimler[4][0]
    assert "A cramped office, cold light." in p and not any(x in p for x in ("lean man", "grey shirt", "scar"))
    assert "The second reference image shows the key object" in p and cizimler[4][1] == [1, 0]
    # 0,83 ve 0,42 kahramanı da gösteren geniş plandır; 0,13 doğru ayrıntıdır. Hepsi genişse en az benzeyen seçilir
    assert s["benzerlik"] == [0.6, 0.6, 0.13, 0.5] and s["ayrinti"] == [False, False, True, True]



def test_nottaki_benzerlik_yeni_yeri_ve_ayrintiyi_saymaz(tmp_path):
    def calistir(cmd, zaman, ortam):
        if cmd[0] != "bash":
            Path(cmd[cmd.index("--sonuc") + 1]).write_text(json.dumps({"kareler": ["x"] * 4, "benzerlik": [0.6, 0.12, 0.8, 0.07], "yeni_yer":
                                                                       [False, True, False, False], "ayrinti": [False, False, False, True]}))
        return 0, "ok"
    notlar = []
    assert u.sahne_kareleri("a ||| b", True, 1, str(tmp_path), calistir, notlar)
    assert notlar == ["4 sahne tek ana görselden (benzerlik 0.60-0.80), 1 yeni yer"]


def test_kare_adiminin_suresi_islere_ayrilir(monkeypatch):
    class Denetci:
        kutular = staticmethod(lambda x: [x])
        esik = 3

        def __call__(self, a, *, b=1):
            return a + b
    an = iter([0.0, 2.0, 10.0, 14.0, 20.0, 21.0])
    monkeypatch.setattr(k, "SURELER", {})
    monkeypatch.setattr(k.time, "monotonic", lambda: next(an))
    denet = k.Sureli(Denetci(), "denetçi")
    assert denet(1, b=4) == 5 and denet.kutular("x") == ["x"] and denet.esik == 3 and getattr(denet, "eller", None) is None
    with pytest.raises(ZeroDivisionError):
        k.Sureli(lambda: 1 / 0, "klein")()
    assert k.sure_dokumu(30) == {"denetçi": 6, "klein": 1, "öteki": 23}


def test_kare_adimi_kesilecegi_saniyeyi_bilir_ve_suresi_notta_yazar(tmp_path):
    cagri = []

    def calistir(cmd, zaman, ortam):
        if cmd[0] != "bash":
            cagri.append((cmd[cmd.index("--sure") + 1], zaman))
            Path(cmd[cmd.index("--sonuc") + 1]).write_text(json.dumps({"kareler": ["x"] * 2, "benzerlik": [0.6, 0.8], "sn": 512, "sureler": {"klein": 200, "denetçi": 90}, "sigmayan": 1,
                                                                       "gercek": {"kare": 2, "yuz": 1, "el": 0, "supheli_el": 3, "dustu": False}}))
        return 0, "ok"
    notlar = []
    assert u.sahne_kareleri("a ||| b", True, 1, str(tmp_path), calistir, notlar)
    assert len(cagri) == 1 and float(cagri[0][0]) == cagri[0][1] == 1500
    assert notlar == ["2 sahne tek ana görselden (benzerlik 0.60-0.80), 512 sn (klein 200, denetçi 90), süre daraldığı için 1 sahnede daha az deneme",
                      "2 kare gerçek fotoğraf modelinden geçti, 1 küçük yüz yakından çizildi, 3 el düzgün çıkmadı"]


@pytest.mark.parametrize("cizim, sozu", [
    ({"gercek": {}, "gercek_hata": ""}, None), ({"gercek": {}, "gercek_hata": "OSError"}, "UYARI: gerçek fotoğraf modeli açılamadı (OSError), kareler ondan geçmeden çizildi"),
    ({"gercek": {"kare": 1, "dustu": True}, "gercek_hata": "OutOfMemoryError"}, "1 kare gerçek fotoğraf modelinden geçti, UYARI: model yarıda düştü (OutOfMemoryError)"),
    ({"gercek": {"kare": 2}, "yargicsiz": True}, "2 kare gerçek fotoğraf modelinden geçti, UYARI: el yargıcı açılamadı, ellere bakılmadı"),
    ({"yazi": [0, 0]}, None), ({"yazi": [3, 0]}, "karelerde 3 uydurma yazı silindi"), ({"yazi": [1, 2]}, "karelerde 1 uydurma yazı silindi, 2 silinemedi")])
def test_calismayan_gercek_model_uretim_notunda_gorunur(tmp_path, cizim, sozu):
    def calistir(cmd, zaman, ortam):
        if cmd[0] != "bash":
            Path(cmd[cmd.index("--sonuc") + 1]).write_text(json.dumps({"kareler": ["x"] * 2, "benzerlik": [0.6, 0.8], **cizim}))
        return 0, "ok"
    notlar = []
    assert u.sahne_kareleri("a ||| b", True, 1, str(tmp_path), calistir, notlar)
    assert notlar[1:] == ([sozu] if sozu else [])


@pytest.mark.parametrize("dusen", [0, 1, 2])
def test_dusen_kare_adimi_gercek_model_olmadan_bir_kez_daha_calisir(tmp_path, dusen):
    """Karesiz iş Kandinsky ile çizilemez, bütün video Wan'a kalırdı."""
    ortamlar = []

    def calistir(cmd, zaman, ortam):
        if cmd[0] != "bash":
            ortamlar.append(ortam.get("MERT_GERCEK"))
            if len(ortamlar) <= dusen:
                return 1, "CUDA error: device-side assert"
            Path(cmd[cmd.index("--sonuc") + 1]).write_text(json.dumps({"kareler": ["x"] * 2, "benzerlik": [0.6, 0.8]}))
        return 0, "ok"
    notlar = []
    assert bool(u.sahne_kareleri("a ||| b", True, 1, str(tmp_path), calistir, notlar)) == (dusen < 2)
    assert ortamlar == [None, "0"][:max(1, min(2, dusen + 1))]
    assert sum("olmadan yeniden denendi: CUDA error" in n for n in notlar) == (dusen > 0) and any("ortak ana görsel çizilemedi" in n for n in notlar) == (dusen == 2)


def test_yeni_yerin_ilk_sahnesi_ayrintiysa_sonraki_sahne_ona_bakmaz(tmp_path, monkeypatch):
    _, cizimler = _sahte_cizim(monkeypatch, lambda ana, aday: 0.2)
    kulube = "Inside a wooden cabin with a stove"
    s = k.kareleri_uret([f"{KAHRAMAN}. {x}. {STIL}." for x in (
        f"{DUNYA}. He runs", f"{DUNYA}. He falls", f"{kulube}. The lid rattles. Close-up of the brass kettle",
        f"{kulube}. He sits by the stove, waist-up shot", f"{kulube}. He sleeps")], 8, 8, 1, 1, str(tmp_path), "cpu")
    assert s["yeni_yer"] == [False, False, False, True, False] and s["ayrinti"] == [False, False, True, False, False]
    # Çaydanlık (3) ve kulübenin ilk sahnesi (4) ana görsele (0) bakar; son sahne kahramanlı kulübe karesine
    assert [c[1] for c in cizimler[1:]] == [[0], [0], [0], [0], [4]]
    assert k.AYRI_YER.replace(", clothes", "") in cizimler[3][0] and "same face" not in cizimler[3][0] and k.YER_KIMLIK in cizimler[4][0]


def test_ikinci_kisili_dogru_kare_bosuna_yeniden_cizilmez(tmp_path, monkeypatch):
    # Kucağında köpek olan doğru kare ana görsele 0,10, köpeğin portresine 0,65 benzedi (24 Aralık denemesi)
    portre = []
    _, cizimler = _sahte_cizim(monkeypatch, lambda bakilan, aday: 0.65 if portre and bakilan is portre[0] else 0.1)
    asil = k.ciz
    monkeypatch.setattr(k, "ciz", lambda *a: (g := asil(*a), portre.append(g) if a[1].startswith("Full-body portrait") else None)[0])
    kopek = "Second character: the brown puppy, a small brown puppy with floppy ears. "
    s = k.kareleri_uret([f"{KAHRAMAN}. {DUNYA}. {x}. {STIL}." for x in (f"{kopek}He hugs the brown puppy", "He runs", "He falls")],
                        8, 8, 1, 4, str(tmp_path), "cpu")
    assert [c[2] for c in cizimler[2:]] == [1] + [101 + j for j in range(4)] + [201 + j for j in range(4)]     # yalnız tek kişilikler yinelenir
    assert s["benzerlik"] == [0.65, 0.1, 0.1]
    # Portrenin kopyası (düz duvar önünde tek başına köpek) yine kabul edilmez
    _, cizimler = _sahte_cizim(monkeypatch, lambda bakilan, aday: 0.99)
    k.kareleri_uret([f"{KAHRAMAN}. {DUNYA}. {x}. {STIL}." for x in (f"{kopek}He hugs the brown puppy", "He runs")], 8, 8, 1, 2, str(tmp_path), "cpu")
    assert len(cizimler) == 2 + 2 * 2


KOPEK, COBAN = "the brown puppy, a small brown puppy with wet fur.", "the shepherd boy, a thin boy of ten."


@pytest.mark.parametrize("sahne,ikinci,var", [
    ("He trudges up the steps, hugging the brown puppy tight against his chest.", KOPEK, True),
    ("The brown puppy shivers. He hugs it tight.", KOPEK, True), ("He scoops up the wet shivering puppy.", KOPEK, True),
    ("He lifts the boy onto his shoulders.", COBAN, True), ("He carries the shepherd boy on his back through the snow.", COBAN, True),
    ("He carries the brown puppy, both hands on its fur.", KOPEK, False), ("He hugs the shepherd boy with one arm.", COBAN, False),
    ("He holds the shepherd boy by the wrist.", COBAN, False), ("He carries the lantern while the shepherd boy runs.", COBAN, False),
    ("The shepherd boy carries a lamp and he follows.", COBAN, False), ("He lifts the brown puppy's chin.", KOPEK, False),
    ("He carries the brown puppy in his backpack and climbs.", KOPEK, False), ("He carries the brown puppy in a wicker basket.", KOPEK, False)])
def test_kucaklayan_kahramanin_iki_kolu_yazilir(sahne, ikinci, var):
    # "Hugging the brown puppy tight against his chest" üç kol çizdirdi (24 Aralık denemesi)
    p = k.sahne_promptu(f"{KAHRAMAN}. {DUNYA}.", sahne, f"{STIL}.", ikinci=ikinci)
    assert ("The main character has only two arms and both of them hold the " in p) is var


@pytest.mark.parametrize("kahraman", ["Two brothers with curly hair.", "A grey wolf with a scarf.", "A small copper robot with one eye."])
def test_iki_kol_cumlesi_yalniz_tek_insan_kahramana_yazilir(kahraman):
    assert "two arms" not in k.sahne_promptu(f"{kahraman} {DUNYA}.", "They hug the brown puppy.", f"{STIL}.", ikinci=KOPEK)


def test_robot_kahraman_canli_bedeni_istemez():
    # "A small round robot with one amber eye" bacaklı, iki gözlü bir insan gibi çizildi (24 Aralık denemesi)
    robot = f"A small round copper robot with one glowing amber eye and a red scarf. {DUNYA}."
    for p in (k.ana_prompt(robot, ["It rolls."], f"{STIL}."), k.sahne_promptu(robot, "It rolls along the bench.", f"{STIL}."),
              k.sahne_promptu(robot, "It rolls along the bench.", f"{STIL}.", k.YER_KIMLIK),
              k.sahne_promptu(robot, "It rolls. " + "Fine dust drifts through the cold air. " * 40, f"{STIL}.")):
        assert "one single glowing amber eye in the middle of its face" in p and "natomically correct" not in p, p
        assert "built exactly as described" in p and len(p) <= k.PROMPT_HARF
    for kahraman, goz in (("A clockwork owl with one blue eye and one green eye.", "one blue eye and one green eye"),
                          ("A small robot with one eye closed.", "one eye closed")):
        p = k.ana_prompt(kahraman, ["It turns."], f"{STIL}.")
        assert goz in p and k.MAKINE in p
    # Robotu tutan çocuk ve oyuncak yapan usta robot değildir
    for kahraman in ("A boy with a toy robot and one bruised eye.", "An old toy maker with one bruised eye.", "A drone pilot with one bruised eye.",
                     "A mechanical engineer with one bruised eye."):
        p = k.ana_prompt(kahraman, ["He runs."], f"{STIL}.")
        assert k.ANATOMI in p and "one bruised eye" in p


@pytest.mark.parametrize("cumle,var", [
    ("He strides up the track while hundreds of soldiers haul a huge ship behind him.", True), ("He runs past fleeing villagers.", True),
    ("A crowd parts before him.", True), ("Two guards block the door.", True), ("He pushes through the crowd.", True),
    ("Dozens of horses gallop past him.", True), ("Black wolves circle him in the snow.", False), ("An army of soldiers climbs the hill.", True),
    ("Hundreds of lanterns float up into the sky.", False), ("Dozens of papers fly up behind him.", False), ("An army of ants crosses the path.", False),
    ("The two men face each other.", False), ("The street is empty, no people in sight.", False), ("Children's laughter echoes.", False),
    ("He stacks toy soldiers on the shelf.", False), ("He runs along the wall.", False),
    # Eşya, giysi, resim, anı ve bulanık ön plan kalabalık değildir (denetim thread'inin cümleleri)
    ("He straightens his army jacket.", False), ("He holds a photograph of smiling children.", False), ("His knee guards scrape the stone.", False),
    ("He runs past statues of soldiers.", False), ("The street lies empty, the people long gone.", False), ("The ceiling fans spin.", False),
    ("Blurred pedestrians cross the near foreground.", False), ("Distant villagers watch.", False), ("Dozens of baseball bats lie there.", False),
    ("Hundreds of soldiers haul a ship toward the distant shore.", True)])
def test_kalabalik_ana_gorselden_kopyalanmaz(cumle, var):
    # Yüzlerce askerin gemi çektiği sahnede yalnız kahraman çizildi: ana görselde kimse yoktu (24 Aralık denemesi)
    p = k.sahne_promptu(f"{KAHRAMAN}. {DUNYA}.", f"{cumle} Dust rises.", f"{STIL}.")
    bas = k.BUYUK_BASI if any(x in cumle.lower() for x in ("hundreds", "crowd", "army", "dozens")) else k.KALABALIK_BASI
    bas = bas.format("horses" if "horses" in cumle else "other people")
    assert p.startswith(bas + cumle) is var and ("are new in this shot." in p) is var
    assert ("Same objects" in p) is not var and ("only once" in p) is not var and p.count(cumle) == 1 and "Dust rises." in p


def test_cogul_ikinci_kisi_ve_robotlar_kalabalikta_dogru_anilir():
    bas = f"{KAHRAMAN}. {DUNYA}."
    # 207. prova (1 Ocak): "many other animals" kuşların yanına koyun ve dana doldurdu
    assert k._kalabalik("Thousands of tiny glowing birds erupt from the shadows.", bas)[1] == "birds"
    assert k._kalabalik("Dozens of horses gallop past it.", "A black horse with a white star. A wide plain.")[1] == "other horses"
    cocuklar = "the village children, three small children in wool coats."
    assert k._kalabalik("The village children tug his sleeve.", bas, cocuklar) == ("", "")
    assert k._kalabalik("The men shake hands.", bas, COBAN) == ("", "")
    assert k._kalabalik("Robots march past him.", bas)[1] == "other robots"


@pytest.mark.parametrize("cumle,kimler", [
    ("Dark bodies crowd behind it.", "other penguins"), ("Warm breath of the crowd rises and snow melts.", "other penguins"),
    ("Penguins crowd the ridge.", "other penguins"), ("Tourists watch it from the ship.", "other people"), ("Ice blocks crowd the shore.", "")])
def test_hayvanin_kalabaligi_kendi_surusudur(cumle, kimler):
    # Penguen filminde "dark bodies crowd behind" kareye "many other people" yazdırıyordu (26 Aralık denemesi)
    bas = "An adult emperor penguin, sleek black head. A plain of sea ice. The dense huddle of penguins lies on the left."
    assert k._kalabalik(cumle, bas) == ((cumle, kimler) if kimler else ("", ""))


@pytest.mark.parametrize("cumle,var", [
    ("Boats crowd the harbor behind him.", False), ("Curious faces crowd around him.", True), ("Dark bodies crowd behind him.", True),
    ("Fishermen crowd the pier around him.", True), ("The glass crowd rises.", True), ("The crowd behind him cheers.", True)])
def test_crowd_fiilse_kalabalik_canlilardan_anlasilir(cumle, var):
    assert k._kalabalik(cumle, f"{KAHRAMAN}. {DUNYA}.") == ((cumle, "other people") if var else ("", ""))
    # Pazarda koşan tilkinin çevresindeki kalabalık insandır
    tilki = "A small red fox, bushy tail. A busy market street with stalls."
    assert k._kalabalik("It runs through the crowd.", tilki)[1] == "other people" and k._kalabalik("Dark bodies crowd behind.", tilki) == ("", "")


def test_kalabalik_sahnesinin_cercevesi():
    bas = f"{KAHRAMAN}. {DUNYA}."
    omuz = k.sahne_promptu(bas, "Soldiers jump aside. Over-the-shoulder shot, 35mm.", f"{STIL}.")
    assert "The main character is seen from behind" in omuz and "The only character" not in omuz
    ikili = k.sahne_promptu(bas, "The shepherd boy runs among soldiers. Over-the-shoulder shot, 35mm.", f"{STIL}.", ikinci=COBAN)
    assert "Exactly two characters" not in ikili and "the second character from the front" in ikili
    yeni_yer = k.sahne_promptu(f"{KAHRAMAN}.", "Elsewhere, on a crowded square. Soldiers march past him.", f"{STIL}.", k.YER_KIMLIK)
    assert yeni_yer.startswith(k.KALABALIK_BASI.format("other people") + "Soldiers march past him.") and "Elsewhere, on a crowded square." in yeni_yer
    assert "the place and everything in the background are new" in yeni_yer and "new in this shot" not in yeni_yer
    # Ayrıntı planında ve kalabalığı dünya tarifinde yazan hikâyede (ana görselde zaten var) hiçbir şey değişmez
    assert "other people" not in k.sahne_promptu(bas, "Soldiers wait. Macro insert shot of the coin.", f"{STIL}.")
    assert "other people" not in k.sahne_promptu(f"{KAHRAMAN}. A camp full of soldiers.", "Soldiers march.", f"{STIL}.")
    assert "other people" not in k.sahne_promptu(f"Two brothers with curly hair. {DUNYA}.", "The brothers run.", f"{STIL}.")
    uzun = k.sahne_promptu(bas, "Hundreds of soldiers haul a ship. " + "Fine dust drifts through the cold air. " * 50, f"{STIL}.")
    assert len(uzun) <= k.PROMPT_HARF and uzun.startswith(k.BUYUK_BASI.format("other people") + "Hundreds of soldiers haul a ship.") and uzun.endswith(f"{STIL}.")


def test_kalabalik_sahnesinde_benzerlik_alt_siniri_aranmaz(tmp_path, monkeypatch):
    _, cizimler = _sahte_cizim(monkeypatch, lambda bakilan, aday: 0.2)
    k.kareleri_uret([f"{KAHRAMAN}. {DUNYA}. {x}. {STIL}." for x in ("Hundreds of soldiers march behind him", "He runs")], 8, 8, 1, 3, str(tmp_path), "cpu")
    assert len(cizimler) == 1 + 1 + 3


def test_duran_sahnede_hareketin_ortasi_istenmez():
    """Kediye sarılan kız "in mid-action, weight shifting" yüzünden koşarken, iskelede oturan adam hamle yaparken çizildi."""
    adam = "A sixty-year-old fisherman with a short grey beard, a navy wool sweater."
    for olay in ("The fisherman sits on the edge of the stone pier and looks down at an old photograph.", "He hugs the brown puppy tight.",
                 "At dawn, he waits beside the boat.", "The old man stands still in the rain.", "Inside a small kitchen. He quietly watches the kettle.",
                 "The fisherman hugs the puppy with both arms and closes his eyes.", "He sits on the bench as the sun sets behind the hills.",
                 "He sits by the roaring fire in the evening, reading a letter.", "He gazes at the sea, his hands deep in his pockets."):
        assert k.duruyor(adam, olay), olay
        m = k.sahne_promptu(adam, f"{olay} Full-body wide shot.", "Epic film look.")
        # "settled in place" ayakta duranı yere oturtuyordu (uzaktaki atlılara bakan kapı bekçisi, iki tohumda da, 1 Ocak): yalnız oturan ve sarılan için
        oturan = bool(re.search(r"\b(?:sits|hugs)\b", olay))
        assert (k.DURGUN if oturan else k.DURGUN.replace("settled in place", "still")) in m and "mid-action" not in m and "mid-motion" not in m, olay
    for olay in ("He hugs the dog and runs down the pier.", "He sits at the oars, rowing hard.", "He stands up from the chair.", "He runs up the steps.",
                 "He stands on the pedals, legs driving.", "The old clock stands on the shelf.", "The dog sits beside him as he hauls the rope.",
                 "He sits up in bed.", "Wide shot, 24mm lens.", "He stands at the wheel, turning it hard against the storm.",
                 "He waits for the wave, then bolts across the deck.", "He rests his hand on the lever and yanks it down.",
                 "The fisherman hugs the mast as the boat rolls.", "He sits at the table and slices the bread.", "He stands ready to jump.",
                 "He stands braced against the wind.", "He smiles, spins on his heel and marches off.",
                 "He stands back up.", "He sits back up and looks around.", "He stands to his feet.", "He stands at the wheel, leaning hard into the turn.",
                 "He stands on the deck, leaning back with his whole weight on the rope.", "He sits on the galloping horse.",
                 "He stands with his axe raised high.", "He waits and is swept off his feet.", "He waits for the signal; sprints for the gate."):
        assert not k.duruyor(adam, olay), olay
        assert k.DOGAL in k.sahne_promptu(adam, olay, "Epic film look."), olay
    assert k.duruyor("Selin is a young woman with red hair.", "Selin sits by the fire.")
    assert k.duruyor("Two brothers with curly hair.", "The brothers sit on the floor.")
    # Gerçek işlerden iki duran sahne
    assert k.duruyor("A small copper robot with teal eyes.", "The robot stands proudly beside the glowing golden coin, its teal eyes shimmering with "
                     "triumph as the kitchen fills with a gentle, warm radiance.")
    assert k.duruyor("A young red fox with a white tail.", "The fox sits on the dirt path and lifts its nose toward a tiny glowing firefly hovering in "
                     "front of its face.")
    assert not k.duruyor("Two brothers with curly hair.", "The brothers hug the dog and run to the gate.")
    # Kimlik cümlesi kısalınca da hareket istenmez
    for uzun in (k.KIMLIK, k.YER_KIMLIK):
        m = k.sahne_promptu(f"{adam} {'A long pier of wet stone slabs with boats. ' * 30}", "He sits by the fire.", "Epic film look.", uzun)
        assert "mid-action" not in m and "in a quiet moment" in m


@pytest.mark.parametrize("metin,temiz", [
    ("A diminutive dragon named Lira, about the size of a large house cat, slender.", "A diminutive dragon named Lira, small, slender."),
    ("A cat the size of a lion with green eyes.", "A cat, huge, with green eyes."), ("A cat-sized dragon.", "A small dragon."),
    ("A robot no bigger than a sparrow, made of brass.", "A robot, small, made of brass."), ("A turtle as big as a horse.", "A turtle, huge."),
    ("A wolf bigger than a horse.", "A wolf, huge."), ("A beetle bigger than a cat, with blue wings.", "A beetle, large, with blue wings."),
    ("A pony smaller than a horse.", "A pony, medium-sized."), ("He is taller than the child.", "He is taller than the child."),
    ("A mouse the size of a thumb.", "A mouse the size of a thumb."), ("A beetle the size of a horse's head.", "A beetle the size of a horse's head."),
    ("A crystal the size of a chicken egg glows.", "A crystal the size of a chicken egg glows."), ("A gear twice the size of a horse-drawn cart.",) * 2,
    ("He is as tall as a bear cub.",) * 2, ("The dragon is no bigger than a cat.", "The dragon is small."),
])
def test_boy_baska_canliyla_anlatilmaz(metin, temiz):
    """Ev kedisi büyüklüğündeki ejderha bütün videoda kedi çizildi; aynı tohumla söz silinince ejderha çıktı (25 Aralık, ilk gerçek üretim)."""
    assert k.benzetmesiz(metin) == temiz
    assert k.ikinci_ayir([f"A man. Second character: {metin} He runs."])[1] == [temiz]


@pytest.mark.parametrize("olay, ortu", [
    ("Waist-deep in the water, he pushes forward. The water stays around his waist and hides his legs. Wide full-body shot.", "water"),
    ("He wades on. Thick fog hides his feet. Wide shot.", "fog"), ("Waist-deep in cold mud, he pulls. Wide full-body shot.", "mud")])
def test_suya_gomulu_kisinin_bacagi_istenmez(olay, ortu):
    bas = "A man in his 60s with a grey beard, wearing a navy raincoat and brown leather boots. A cottage with a stone floor and an oak door."
    m = k.sahne_promptu(bas, olay, "Moody look.")
    assert f"the opaque {ortu} covers everything below the waist" in m and "every limb" not in m
    assert "boots" not in m and "navy raincoat" in m and "stone floor" in m         # giysinin altı gider, mekânın zemini kalır


def test_suyun_derinligi_kadraja_gecer():
    m = k.sahne_promptu("A man in a navy raincoat. A gray harbor.", "Chest-deep in the water, he holds the rope. Wide full-body shot.", "Moody look.")
    assert "the opaque water covers everything below the chest" in m


@pytest.mark.parametrize("olay", ["He runs across the wet floor. Wide full-body shot.", "Knee-deep in the snow, he pulls the sled. Wide full-body shot.", "The water hides the boat. He waits. Wide full-body shot.",
                                  "Waist-deep in the water, he shouts. Close-up of the face."])
def test_suya_gomulu_olmayan_sahnenin_kadraji_degismez(olay):
    bas = "A man in his 60s with a grey beard, wearing a navy raincoat and brown leather boots. A cottage with a stone floor and an oak door."
    assert "opaque" not in k.sahne_promptu(bas, olay, "Moody look.")


@pytest.mark.parametrize("cumle, tutar", [
    ("The dragon turns toward the crystal.", False), ("A bitter wind blows past a picket fence.", False), ("The brass holder gleams.", False),
    ("She drags the rope.", True), ("The fox bites the rope.", True), ("Its jaws clamped on the strap.", True), ("It is carrying a letter.", True)])
def test_tutma_yalniz_fiilden_anlasilir(cumle, tutar):
    # "drag\w*" ejderhayı da tutuyordu: her ejderha yakın planına "holding things only with its jaws" ekleniyordu
    assert bool(k.TUTUS.search(cumle)) is tutar


@pytest.mark.parametrize("olay, tutar", [
    ("It drags the wire over the rail, head low.", True), ("It lifts the brass key to the lamp.", True), ("The owl carries the letter up the stairs.", True),
    ("It holds the lantern in its beak.", True), ("Claws digging into the ice, it pulls the rope.", True),
    ("The camera slowly pulls back over the pass.", False), ("It lifts its left wing toward the horizon.", False), ("Its talons grip the slick stone.", False),
    ("It snatches the boy with its talons, pulling him close.", False), ("It rocks from foot to foot, keeping the chick lifted off the ice.", False),
    ("It drags itself out of the water.", False), ("It holds still in the wind.", False), ("It carries the chick on its feet.", False)])
def test_agzinda_bir_sey_olmayan_hayvana_gagasiyla_tutar_yazilmaz(olay, tutar):
    # Ayaklarında yavru taşıyan penguene "holding things only with its beak" yazılıyordu (26 Aralık denemesi)
    p = k.sahne_promptu("An adult eagle with brown feathers. A stone ridge.", f"{olay} Close-up of the face, 85mm.", "Moody look.")
    assert ("holding things only with its beak" in p) is tutar


def test_yakin_planda_terlik_ve_takunya_yazilmaz():
    bas = "A boy of twelve with short black hair, wearing a wool vest over a cotton shirt, baggy brown trousers, worn leather slippers, and one turquoise sash."
    p = k.sahne_promptu(f"{bas} A steep narrow street.", "He shouts. Close-up of the face, 85mm.", "Moody look.")
    assert "slippers" not in p and "trousers" not in p and "wool vest" in p and "turquoise sash" in p


MUTFAK = "A warm kitchen counter of worn oak, sugar cubes and a tall copper kettle. Soft morning light."


@pytest.mark.parametrize("tarif, cumle", [
    ("A finger-high baker in his fifties with a round belly.", "tabletop level: the baker is a tiny person only as tall as a finger, and the everyday objects around him are huge and tower far above his head."),
    ("A girl, 12 cm tall, with red hair.", "the girl is a tiny person only as tall as a finger, and the everyday objects around her"),
    ("A thumb-high clockmaker with a grey beard.", "only as tall as a thumb, and the everyday objects around them are huge and tower far above their head."),
    ("Two finger-high brothers with red caps.", "the brothers are tiny people only as tall as a finger, and the everyday objects around them"),
    ("A palm-sized round robot with one amber eye.", "the robot is tiny, only as tall as a hand, and the everyday objects around it"),
    ("A woman no taller than a teacup, wearing a blue dress.", "only as tall as a teacup"),
    # Ölçü başka bir şeyin: yara izi, eldeki fener, küpe; normal boylu insan
    ("A man in his forties with a finger-long scar.", ""), ("A boy of ten holding a thumb-sized lantern.", ""), ("A man 180 cm tall.", ""),
    ("A woman in her sixties with cup-sized earrings.", ""), ("A boy of twelve with short black hair.", "")])
def test_parmak_boyundaki_kahraman_esyalardan_kucuk_cizilir(tarif, cumle):
    # Parmak boyundaki fırıncı, fincanın yanında normal boyda bir adam gibi çizildi (26 Aralık denemesi)
    stil = "Macro miniature diorama look, soft studio light."
    ana = k.ana_prompt(f"{tarif} {MUTFAK}", ["He runs."], stil)
    assert ana.startswith("Macro photograph taken from") is bool(cumle) and cumle in ana
    kosu = k.sahne_promptu(f"{tarif} {MUTFAK}", "He runs across the counter. Wide full-body shot, 28mm lens.", stil)
    assert kosu.startswith("Macro photograph taken from") is bool(cumle) and cumle in kosu and len(kosu) <= k.PROMPT_HARF


def test_olcek_cumlesi_yuz_planinda_ve_kendi_boyundaki_yerde_yazilmaz():
    stil, firinci = "Macro miniature diorama look, soft studio light.", "A finger-high baker in his fifties with a round belly."
    yok = [k.sahne_promptu(f"{firinci} {MUTFAK}", "He gasps. Close-up of the face, 85mm.", stil),
           k.sahne_promptu(f"{firinci} {MUTFAK}", "Coffee spreads. Macro insert shot of the coffee edge.", stil),
           k.sahne_promptu(firinci, "Inside the matchbox bakery, red walls. He kneads. Medium shot.", stil, k.YER_KIMLIK),
           k.ana_prompt(f"{firinci} A miniature village of clay houses.", ["He runs."], stil)]
    assert not [x for x in yok if "Macro photograph taken from" in x]
    assert "ground level" in k.ana_prompt("A thumb-sized knight in silver armor. A mossy forest floor.", ["He runs."], stil)


def test_ejderhanin_durusu_yazilmaz():
    # "Low horizontal body on four clawed legs" sahneye ikinci, küçük bir ejderha çizdirdi
    m = k.gercek_beden("A small dragon with black scales. A cave.")
    assert "covered in scales" in m and "all fours" not in m and "photographed in nature" not in m


def test_kahramanin_tuyu_ayrinti_planina_yazilmaz():
    bas = ("A diminutive dragon named Lira, about the size of a large house cat, covered in smooth scales. A single sapphire feather rests on its crown, the "
           "only saturated hue. The deep cavern stretches beneath the mountain, its floor a jagged mosaic of basalt.")
    ara = "Macro insert shot of the crystal fragment, a pale teal shard, shallow depth of field."
    _, bas, ozel, son, _ = k.yerlere_ayir([f"{bas} {o} Epic film look." for o in ("Lira pulls the crystal.", ara)])
    p = k.sahne_promptu(bas, ozel[1], son)
    assert "feather" not in p and "clothes" not in p and "cavern stretches beneath the mountain, its floor" in p
    assert "Same materials, clothes, place" in k.sahne_promptu(bas, "Macro insert shot of the crystal in its paws, shallow depth of field.", son)
    assert "feather" in k.ana_prompt(bas, ozel, son) and "house cat" not in k.ana_prompt(bas, ozel, son)


@pytest.mark.parametrize("bas, olay, yatan", [
    ("A small fox kit with ginger fur.", "The small fox kit collapses onto the parched earth, its head bowed.", True),
    ("A small fox kit with ginger fur.", "The kit lies motionless, but the sand begins to vibrate.", True),
    ("A man in a grey coat.", "He slumps to the floor.", True), ("A man in a grey coat.", "Exhausted, the man collapses face-down.", True),
    ("A man in a grey coat.", "He sleeps, one hand under his cheek.", True),
    ("A man in a grey coat.", "He collapses on the slick track, clutching his knee in pain.", True), ("A man in a grey coat.", "He falls onto the wet road.", True),
    ("A man in a grey coat.", "He collapses into the chair.", False), ("A man in a grey coat.", "He falls to his knees.", False),
    ("A man in a grey coat.", "He lies to the guard.", False), ("A man in a grey coat.", "The lantern lies on the floor.", False),
    ("A man in a grey coat.", "He falls to the ground, then jumps up and runs.", False), ("A man in a grey coat.", "He slumps against the wall.", False),
    ("A man in a grey coat.", "He slumps onto the stone bench.", False), ("A brown eagle.", "The eagle drops to the ground.", False),
    ("A man in a grey coat.", "He falls on his back and grabs the wolf's jaws.", True), ("A man in a grey coat.", "He lies in wait behind the crate.", False),
    ("A man in a grey coat.", "He falls to the ground but springs back up at once.", False), ("A man in a grey coat.", "He falls to the side as the door bursts open.", False),
    ("A man in a grey coat.", "He collapses, and she catches him in her arms.", False), ("A man in a grey coat.", "He slumps onto the ground, his back against the wall.", False),
    ("A man in a grey coat.", "He falls into the snow and slides down the slope.", False), ("Two brothers in pajamas.", "They collapse onto the snow.", False),
    # kızının filmindeki adam, balıkçı kadının kurtardığı oğlan: yatan kahraman değildir
    ("A man in a grey coat.", "She lies on the sofa, his jacket over her.", False), ("A fisherwoman in yellow oilskins.", "He sleeps under her coat.", False)])
def test_yatan_kahraman(bas, olay, yatan):
    """Yere yığılan tilkiye "kadrajı boydan doldursun" denince yedi çizimin yedisinde biri ayakta biri yerde iki tilki çıktı."""
    m = k.sahne_promptu(f"{bas} A dry riverbed.", f"{olay} Dust drifts. Wide full-body shot.", "Film look.")
    assert bool(k.yatan_olay(bas, olay)) is yatan
    assert ("fills most of the height" in m) is not yatan and m.startswith(olay) is yatan and ("weight shifting" in m) is not yatan
    assert m.count(olay) == 1


RAKIP, CIRAKLAR = "the rival, a man in his 20s, messy blonde hair, wearing a crimson running singlet", "the apprentice boys, two young boys, wearing canvas aprons"


@pytest.mark.parametrize("ikinci, olay, yeni", [
    (RAKIP, "The rival collapses on the slick track, clutching his knee.", "The rival lies on the slick track, clutching his knee."),
    (RAKIP, "He runs past. The rival crumples to the ground behind him.", "He runs past. The rival lies on the ground behind him."),
    (RAKIP, "The rival loses his footing and falls onto the wet road.", "The rival lies on the wet road."),
    (RAKIP, "The rival trips over the wire and falls to the ground.", "The rival lies on the ground."),
    (RAKIP, "The rival suddenly collapses.", "The rival lies on the ground."), (RAKIP, "The rival collapses in the mud.", "The rival lies in the mud."),
    (RAKIP, "The rival collapses face down on the track.", "The rival lies face down on the track."),
    (RAKIP, "He turns as the rival collapses on the track.", "He turns as the rival lies on the track."),
    (RAKIP, "The rival falls down onto the wet asphalt.", "The rival lies on the wet asphalt."),
    (CIRAKLAR, "The apprentice boys collapse on the floor, laughing.", "The apprentice boys lie on the floor, laughing."),
    ("the dog, a small terrier", "The dog falls into the snow.", "The dog lies in the snow."), ("the dog, a small terrier", "The dog falls on its side in the snow.", "The dog lies on its side in the snow.")]
    + [(RAKIP, x, x) for x in ("The rival falls to his knees.", "The rival collapses into her arms.", "The rival falls to the ground and gets up.", "He falls to the ground as the rival runs past.",
                               "He catches the rival as he falls to the ground.", "The rival's cap falls to the ground.", "Rain falls on the track.", "A shadow falls on the ground beside the rival.",
                               "The rival falls asleep on the floor.", "The rival slumps against the wall.", "The rival falls down the stairs.", "The rival falls behind.")]
    + [("", "The rival collapses on the track.", "The rival collapses on the track.")])
def test_dusen_yan_karakter_dusmus_haliyle_yazilir(ikinci, olay, yeni):
    """"The rival collapses on the slick track" iki kadrajda da iki rakip çizdirdi: biri ayakta, biri yerde (31 Aralık, film 29)."""
    assert k.yatan_ikinci(f"{olay} Wide shot.", ikinci) == f"{yeni} Wide shot."


KOSUCU, NINE = ("A man in his early 20s, athletic build, short dark hair, wearing a cobalt blue jersey.",
                "the grandmother, a woman of eighty with white hair, wearing a blue nightgown.")


@pytest.mark.parametrize("bas, ikinci, olay, durus", [
    (KOSUCU, RAKIP, "The rival lies on the slick track, clutching his knee.", "The man with short dark hair is on his feet beside him."),
    ("A boy of nine with curly red hair, wearing a green sweater.", NINE, "The grandmother lies in the bed, her eyes closed.", "The boy with curly red hair is on his feet beside her.")])
def test_yandaki_kisi_yatarken_olay_basa_alinir_kahraman_ayakta_yazilir(bas, ikinci, olay, durus):
    """Olay metnin ortasında kalınca iki tohumda da bir rakip yerde yatıyor, biri ayakta ya da koşuyordu; başta yazılınca tek rakip (31 Aralık, film 29)."""
    def metin(ozel, ucuncu=""):
        return k.sahne_promptu(f"{bas} A quiet wide place.", ozel, "Film look.", ikinci=ikinci, ucuncu=ucuncu)
    m = metin(f"{olay} Rain falls hard. Medium wide shot.")
    assert f"{olay} {durus} Candid frame" in m and m.count(olay) == 1 and m.index("act in this shot") < m.index(olay)
    assert durus not in metin(f"{olay} Close-up of the face.")
    assert durus not in metin(f"{olay} Medium wide shot.", "the coach, a man of sixty with grey hair, wearing a black coat.")


@pytest.mark.parametrize("olay", ["The rival lies on the track while the man kneels beside him.", "The rival lies on the track. He kneels beside him.", "The rival lies on the track as the hero runs past.",
                                  "The rival lies on the track. The runner stops.", "The rival lies on the track. Two medics rush in.", "The rival lies on the track, alone.",
                                  "The rival lies on the track. He looks down at the fallen rival."])
def test_kahramanin_isi_yaziliysa_ayakta_denmez(olay):
    assert k.yatanin_yaninda(KOSUCU, f"{olay} Wide shot.", RAKIP) == (olay.split(". ")[0].rstrip(".") + ".", "")


def test_tekerlekli_sandalyedeki_kahraman_ayaga_kaldirilmaz():
    bas = "A man in his early 20s, short dark hair, wearing a cobalt blue jersey, sitting in a red wheelchair."
    assert k.yatanin_yaninda(bas, "The rival lies on the track. Wide shot.", RAKIP) == ("The rival lies on the track.", "")


def test_yandaki_yatmiyorsa_sahne_sirasi_degismez():
    for ikinci, olay in ((RAKIP, "The rival stands on the track."), (RAKIP, "He stops. The rival lies on the track."), ("the dog, a large shaggy grey dog.", "The dog lies on the rug."),
                         (CIRAKLAR, "The apprentice boys lie on the floor."), ("", "He runs past.")):
        assert k.yatanin_yaninda(KOSUCU, f"{olay} Wide shot.", ikinci) == ("", "")


def test_kahraman_once_hareket_ederse_yatan_yan_karakter_yine_basa_alinir():
    """"He stops and looks back. The rival lies on the slick track." iki rakip çizdirdi; yatan önce, kahraman adıyla ardından yazılınca iki tohumda da tek rakip (31 Aralık)."""
    def metin(ozel, ucuncu="", ikinci=RAKIP):
        return k.sahne_promptu(f"{KOSUCU} A quiet wide place.", ozel, "Film look.", ikinci=ikinci, ucuncu=ucuncu)
    olay, yeni = "The rival lies on the slick track, clutching his knee.", "The man with short dark hair stops and looks back over his shoulder."
    m = metin(f"He stops and looks back over his shoulder. {olay} Rain falls hard. Medium wide shot.")
    assert f"{olay} {yeni} " in m and m.count(olay) == 1 and "He stops and looks back" not in m and m.index("act in this shot") < m.index(olay) and "Rain falls hard." in m
    assert yeni not in metin(f"He stops and looks back over his shoulder. {olay} Close-up of the face.")
    assert yeni not in metin(f"He stops and looks back over his shoulder. {olay} Medium wide shot.", "the coach, a man of sixty with grey hair, wearing a black coat.")


@pytest.mark.parametrize("olay, sonuc", [
    ("The man sprints past the rival. The rival lies on the track.", "The man with short dark hair sprints past the rival."),
    ("He kneels beside the rival. The rival lies on the track.", "The man with short dark hair kneels beside the rival.")]
    + [(x, "") for x in ("He pushes the rival. The rival lies on the track.", "He carries his rival to the bench. The rival lies on the bench.", "She smiles. The rival lies on the track.", "Rain falls. The rival lies on the track.",
                         "The man's shoes splash. The rival lies on the track.", "The man and the rival collide. The rival lies on the track.", "He stops. The rival stands on the track.", "He stops. He lies on the track.",
                         "He stops. He turns. The rival lies on the track.", "He stops.", "The rival lies on the track. He stops.")])
def test_yalniz_kahramanin_kendi_isi_yatanin_ardina_gecer(olay, sonuc):
    assert k.once_kahraman(KOSUCU, f"{olay} Wide shot.", RAKIP)[2] == sonuc
    assert k.once_kahraman(KOSUCU, f"{olay} Wide shot.", "the dog, a large shaggy grey dog.") == ("", "", "")


def test_ayakta_ya_da_oturarak_uyuyan_yere_yatirilmaz():
    for bas, olay in (("A man in a grey coat.", "He sleeps standing, forehead against the wall."), ("A man in a grey coat.", "He sleeps in the driver's seat."),
                      ("A barn owl with white feathers.", "The owl sleeps on a branch."), ("A grey horse with a white mane.", "The horse sleeps in the stable.")):
        assert not k.yatan_olay(bas, olay) and "Wide low frame" not in k.sahne_promptu(f"{bas} A quiet place.", f"{olay} Wide shot.", "Film look."), olay


def test_yakindan_gorunen_yatan_kahramanin_kadraji_degismez():
    m = k.sahne_promptu("A man in a grey coat. A dry riverbed.", "He lies motionless on the sand. Close-up of his face.", "Film look.")
    assert "outside the frame" in m and "The character lies on the ground with the full weight" in m and "Wide low frame" not in m
    m = k.sahne_promptu("A man in a grey coat. A bedroom.", "He lies in bed. Wide shot.", "Film look.")
    assert "the character lies down, the whole body visible" in m and "on the ground" not in m
    for olay, yer in (("He collapses on the marble floor.", "on the floor"), ("He lies on the wet deck.", "on the deck"), ("He lies in the shallow surf.", "down"),
                      ("He lies awake.", "down"), ("He collapses.", "on the ground")):
        assert f"the character lies {yer}, the whole body" in k.sahne_promptu("A man in a grey coat. A quiet place.", f"{olay} Wide shot.", "Film look."), olay


def test_hayvanin_esyasi_ana_karede_yerde_durur():
    """Tilkinin ağzındaki yaprak ana karede sırtına pelerin gibi yapıştı ve öteki sahnelere öyle geçti."""
    yaprak, sandal = "the large green leaf, a wide, waxy leaf, palm-sized.", "the blue rowboat, a man-long wooden rowboat."
    assert "The large green leaf lies on the ground beside the small fox kit and does not touch its body." in k.ana_prompt(
        "A small fox kit with ginger fur. A riverbed.", ["It runs."], "Film look.", yaprak)
    fener, atki, kristal = ("the old lighthouse, a tall white tower with a small window.", "the red scarf, a small knitted scarf around its neck.",
                            "the glowing crystal, a fist-sized blue crystal embedded in the cave wall.")
    kus, ates = "the baby bird, a small grey chick.", "the campfire, a small fire of dry twigs."
    for bas, nesne in (("A small fox kit with ginger fur.", sandal), ("A man in a grey coat.", yaprak), ("A small fox kit with ginger fur.", ""),
                       *(("A small fox kit with ginger fur.", x) for x in (fener, atki, kristal, kus, ates)), ("A sea turtle with a green shell.", yaprak)):
        assert "lies on the ground" not in k.ana_prompt(f"{bas} A riverbed.", ["It runs."], "Film look.", nesne)


@pytest.mark.parametrize("olay, nesne, elde", [
    ("He swings the neon orange climbing rope downward.", "the climbing rope, a thick nylon rope with a piton attached to its end.", True),
    ("He climbs the steps, both of his arms wrapped around the cracked lantern.", "the cracked lantern, a brass lantern.", True),
    ("The letter trembles in his hands.", "the letter, a yellowed envelope.", True), ("He takes the key from the box.", "the key, a small brass key.", True),
    ("He opens the heavy wooden door.", "the wooden door, a heavy oak door.", False), ("He holds the railing and looks at the clock.", "the clock, a tall clock.", False),
    ("He raises his hand toward the glowing crystal.", "the crystal, a blue crystal.", False), ("He holds the red scarf tight.", "the red scarf, a wool scarf.", False),
    ("He holds the crystal.", "the crystal, a blue crystal embedded in the cave wall.", False), ("He stares at the watch.", "the watch, a silver watch.", False),
    ("He opens the wooden box.", "the wooden box, a heavy waist-high box.", False), ("He opens the letter.", "the letter, a folded letter.", True),
    ("He carries the box past the watch.", "the watch, a silver watch.", False), ("He holds up the ring.", "the ring, a gold ring on his finger.", False)])
def test_elde_tasinan_esya_ana_kareye_konmaz(olay, nesne, elde):
    """Dağcının ipi ana karede bacaklarının arasından sarktı, sonraki sahne onu kopyalayıp eline ikinci bir ip verdi."""
    bas = "A man in a grey coat and a red scarf. A dusty attic."
    m = k.ana_prompt(bas, ["He walks.", olay], "Film look.", nesne)
    assert ("key object" not in m) is elde and "the whole body of the character is visible" in m
    assert k.ana_prompt("", [olay], "Film look.", nesne).startswith("The reference image shows the key object")
    assert "key object" not in k.ana_prompt(bas, ["He walks.", olay], "Film look.")          # senaryoda ana eşya yoksa uydurması istenmez


def test_elde_tasinan_esyayi_anan_dunya_sozu_ana_karede_onu_yere_cizdirmez():
    """Lira'nın mağarası "the only light pulsing from the crystal fragment" diyordu: kristal ana karede yere çizildi, onu eline alan ejderhanın
    karesinde iki kristal oldu."""
    bas = ("A diminutive dragon, covered in dark scales. The ancient stone door lies on the left. The cavern is dim, the only light pulsing from the "
           "crystal fragment.")
    kristal = "the crystal fragment, a palm-sized translucent crystal shard."
    m = k.ana_prompt(bas, ["Lira grips the glowing crystal fragment, claws digging into the basalt."], "Film look.", kristal)
    assert "crystal" not in m and "key object" not in m and "The cavern is dim. Wide master shot" in m and "stone door lies on the left" in m
    m = k.ana_prompt(bas, ["Lira stares at the glowing crystal fragment."], "Film look.", kristal)         # ele alınmıyorsa yerinde durur
    assert "key object is clearly visible exactly once" in m and "pulsing from the crystal fragment" in m
    # Tek sözcüklü ad dünyada malzeme de olur; kahramanın üstündeki eşya ana karede kalır
    kopru = "A man in a grey coat. Rain lashes the stone, the bridge is slick."
    assert kopru in k.ana_prompt(kopru, ["He grips the stone."], "Film look.", TAS_YALIN)
    assert "clearly visible exactly once" in k.ana_prompt("A man in a grey coat and a red scarf. A quay.", ["He holds the red scarf."], "Film look.", "the red scarf, a wool scarf.")


def test_zirhli_kus_ana_karede_insan_bedenli_cizilmez():
    """Zırhlı kartal ana karede kemerli, etekli bir insan bedeniyle çizildi ve sahneler onu kopyaladı. Duruş yalnız ana kareye yazılır: sahnede uçar."""
    kartal = "An ancient golden eagle, chest covered in weathered bronze armor plates. A mountain pass."
    assert "eagle, standing on its two scaled legs, its back sloping down to the tail feathers, covered in feathers." in k.ana_prompt(kartal, ["It flies."], "Epic film look.")
    assert "two scaled legs" not in k.sahne_promptu(kartal, "The eagle dives over the bridge. Wide shot.", "Epic film look.")
    # Pelerin kanada karışıp kaybolduğu için pelerinli ve çıplak kuşa, zırhlı kurda, çizgi film kahramanına yazılmaz
    for bas, son in (("An owl with a tattered brown cloak. A city.", "Film look."), ("A golden eagle. A mountain pass.", "Film look."),
                     ("A grey wolf wearing bronze armor plates. A mountain pass.", "Film look."), (kartal, "High-end stylized 3D animated feature look.")):
        assert "two scaled legs" not in k.ana_prompt(bas, ["It runs."], son), bas


TAS = ("the hanging stone, a single, ancient sandstone fragment, weathered and cracked, about the size of a palm, dangling from the bridge’s "
       "central arch.")
TAS_YALIN = "the stone, a single, ancient sandstone fragment, weathered and cracked, about the size of a palm."


@pytest.mark.parametrize("tarif, olay, beklenen", [
    (TAS, "He reaches into the widening gap, his fingers gripping the stone’s rough surface.", TAS_YALIN),
    (TAS, "He pushes the trembling stone, his shoulders tense.", TAS_YALIN),
    (TAS, "The stone swings above him.", TAS),                      # dokunulmayan taş asılı kalabilir
    ("the icicle, a long icicle hanging from the roof.", "He touches the icicle.", "the icicle, a long icicle hanging from the roof."),
    ("the orb, a glass orb floating above the altar.", "He studies the orb.", "the orb, a glass orb floating above the altar."),
    ("the lantern, a brass lantern hanging from an iron hook on the wall.", "He pushes the lantern.", "the lantern, a brass lantern hanging from an iron hook on the wall."),
    ("the bell, a bronze bell hanging from the tower beam.", "He grabs the bell.", "the bell, a bronze bell hanging from the tower beam."),
    ("the climbing rope, a thick rope hanging from the cliff.", "He grips the climbing rope.", "the climbing rope, a thick rope hanging from the cliff."),
    ("the lantern, a brass lantern hanging from an iron hook on the wall.", "He lifts the lantern.", "the lantern, a brass lantern."),
    ("the crystal, a blue crystal floating above the altar, with sharp edges.", "She grabs the crystal.", "the crystal, a blue crystal, with sharp edges."),
    ("the hanging lantern, a brass lantern.", "He lifts the lantern.", "the hanging lantern, a brass lantern."),
    ("the key, a rusty iron key hanging from a red ribbon.", "She holds the key.", "the key, a rusty iron key hanging from a red ribbon."),
    ("the locket, a silver locket, dangling from her neck.", "She holds the locket.", "the locket, a silver locket, dangling from her neck.")])
def test_ele_alinan_esya_havada_asili_cizilmez(tarif, olay, beklenen):
    """Portresi ipte asılı çizilen taş, onu tutan adamın elinin üstüne yapıştı, parmakları taşın içine girdi."""
    assert k.asilisiz([tarif, "", tarif], ["He runs.", olay]) == [beklenen, "", beklenen]


def test_ele_alinan_asili_esyanin_portresi_ve_sahnesi_ayni_tarifi_tasir(tmp_path, monkeypatch):
    _, cizimler = _sahte_cizim(monkeypatch)
    monkeypatch.setattr(k, "kucult", lambda gorsel, oran: gorsel)       # sahte çizim görseli kimliğinden tanıyor
    sahneler = [f"{KAHRAMAN}. {DUNYA}. Key object: {TAS} {olay} {STIL}." for olay in ("He grips the stone.", "The stone falls.")]
    k.kareleri_uret(sahneler, 8, 8, 42, 4, str(tmp_path), "cpu")
    portre, ana, bir, iki = (x[0] for x in cizimler)
    assert portre.startswith(f"Product photograph of {TAS_YALIN}") and all("dangling" not in x and "hanging" not in x for x in (portre, ana, bir, iki))
    assert k.AVUC_BOYU in bir and k.AVUC_BOYU not in iki


@pytest.mark.parametrize("bas, olay, nesne, var", [
    ("A man in a grey coat.", "He grips the stone.", TAS_YALIN, True), ("A man in a grey coat.", "He pushes the stone.", TAS_YALIN, True),
    ("A man in a grey coat.", "He holds the coin.", "the coin, a coin-sized gold disc.", True),
    ("A man in a grey coat.", "He runs past the stone.", TAS_YALIN, False), ("A man in a grey coat.", "He studies the stone.", TAS_YALIN, False),
    ("A man in a grey coat.", "Rain hits the clean stone.", TAS_YALIN, False), ("A man in a grey coat.", "He wedges the stone into the gap.", TAS_YALIN, True),
    ("A man in a grey coat.", "He lifts the anchor.", "the anchor, a hand-forged iron anchor.", False),
    ("A man in a grey coat.", "He lifts the box.", "the box, a box the size of a large suitcase.", False),
    ("A man in a grey coat.", "Close-up of the stone. He holds the stone.", TAS_YALIN, False),         # ayrıntı planı
    ("A small fox kit with ginger fur.", "It holds the stone.", TAS_YALIN, False), ("A small copper robot.", "It holds the stone.", TAS_YALIN, False),
    ("A robot maker in a grey coat.", "He holds the stone.", TAS_YALIN, True)])
def test_avuca_sigan_esyanin_boyu_elle_kiyaslanir(bas, olay, nesne, var):
    """"About the size of a palm" yazan taş bir sahnede yarım, ötekinde bir metrelik kaya çizildi."""
    assert (k.AVUC_BOYU in k.sahne_promptu(f"{bas} A stone bridge.", olay, "Film look.", nesne=nesne)) is var


@pytest.mark.parametrize("bas, olay, alcak", [
    ("A small fox kit with ginger fur.", "The fox kit crawls low across the cracked mud, its belly close to the ground.", True),
    ("A grey cat with white paws.", "The cat crouches behind the crate.", True), ("A grey cat with white paws.", "The cat creeps along the branch.", False),
    ("A grey cat with white paws.", "The cat crouches, then leaps at the bird.", False), ("A grey cat with white paws.", "The cat runs.", False),
    ("A hatchling sea turtle with a green shell.", "A tiny hatchling sea turtle crawls forward through the uneven sand.", True),
    ("A small fox kit with ginger fur.", "Another small fox kit crawls out of the den.", False),
    ("A small fox kit with ginger fur.", "The fox creeps toward the nest.", True), ("A tiny hatchling sea turtle.", "The hatchling crawls into the surf.", True),
    ("A grey cat with white paws.", "The cat crouches on the windowsill.", False), ("A grey cat with white paws.", "The cat crawls into the old man's lap.", False),
    ("A man in a grey coat.", "He crawls across the floor.", False), ("A small fox kit with ginger fur.", "A shadow creeps over the fox kit.", False)])
def test_yere_yakin_ilerleyen_hayvanin_kadraji(bas, olay, alcak):
    """Karnı yere yakın sürünen tilki de ikilendi: biri çömelmiş, biri üstünden zıplıyordu."""
    m = k.sahne_promptu(f"{bas} A dry riverbed.", f"{olay} Dust drifts. Wide full-body shot.", "Film look.")
    assert bool(k.alcak_olay(bas, olay)) is ("keeps its body low" in m) is m.startswith(olay) is alcak
    assert ("Full-body frame:" in m) is not alcak and m.count(olay) == 1


@pytest.mark.parametrize("bas, olay, o_mu", [
    ("A young woman with red hair.", "An old woman lies on the bed.", False), ("A young woman with red hair.", "The old woman lies on the bed.", False),
    ("A young climber in his twenties.", "A masked man lies on the floor.", False), ("A young climber in his twenties.", "A tired climber lies on the ledge.", True),
    ("A sixty-year-old fisherman.", "The old man lies on the deck.", True), ("A sixty-year-old fisherman.", "A young man lies on the deck.", False),
    ("A small fox kit with ginger fur.", "A mother fox lies in the den.", False), ("A small fox kit with ginger fur.", "The fox lies in the den.", True)])
def test_sahnenin_oznesi_baskasiysa_kahraman_sayilmaz(bas, olay, o_mu):
    assert bool(k.yatan_olay(bas, olay)) is o_mu


def test_yatan_hayvana_dort_ayak_ustunde_denmez():
    m = k.sahne_promptu("A red fox with ginger fur. A dry riverbed.", "The fox collapses onto the parched earth. Wide full-body shot.", "Real live-action film frame.")
    assert "A real living fox" in m and "standing on all fours" not in m


@pytest.mark.parametrize("metin, beklenen", [
    ("tanned skin with frost-nipped cheeks, wearing a parka", "tanned skin with flushed cheeks, wearing a parka"),
    ("his frostbitten red nose", "his flushed red nose"), ("a frosted window beside his face", "a frosted window beside his face"),
    ("a frost-covered beard", "a frost-covered beard"), ("frosted glass", "frosted glass")])
def test_ayazda_kizaran_yuz_kiragi_tutmaz(metin, beklenen):
    assert k.benzetmesiz(metin) == beklenen


@pytest.mark.parametrize("metin, beklenen", [
    ("a bald head and red cheeks, wearing an apron", "a bald head and a healthy complexion, wearing an apron"),
    ("a round belly, bright red cheeks, thick white moustache", "a round belly, a healthy complexion, thick white moustache"),
    ("round, rosy cheeks and a smile", "round cheeks and a smile"), ("chubby red cheeks", "chubby cheeks"),
    ("Her cheeks turn red.", "Her cheeks are flushed."), ("The child's cheeks glow pink.", "The child's cheeks are flushed."),
    ("Her cheeks are red, his brows pull together.", "Her cheeks are flushed, his brows pull together."), ("His rosy cheeks glow.", "His flushed cheeks glow."),
    ("cheeks and nose red from the cold", "cheeks and nose flushed from the cold"), ("A rosy-cheeked old man", "An old man"), ("two red-cheeked boys", "two boys"),
    ("blue eyes and cold, rosy cheeks, wearing a coat", "blue eyes and a healthy complexion, wearing a coat"), ("Her cold red cheeks shine.", "Her flushed cheeks shine."),
    ("A man with pink cheeks opens a painted door.", "A man with a healthy complexion opens a painted door."),
    ("A clown with red cheeks. A quiet street.", "A clown with red cheeks. A quiet street."), ("A geisha with a painted face and red cheeks.", "A geisha with a painted face and red cheeks."),
    ("Tiny red veins show on his cheeks.", "His cheeks are flushed."), ("red veins show on his cheeks", "his cheeks are flushed"), ("Fine broken veins spread across her round cheeks and nose.", "Her round cheeks and nose are flushed."),
    ("An old sailor, cheeks webbed with tiny red veins, a grey beard.", "An old sailor, flushed cheeks, a grey beard."), ("Veins stand out on his hands, his cheeks puff.", "Veins stand out on his hands, his cheeks puff."),
    ("a red scarf across her cheeks", "a red scarf across her cheeks")])
def test_yanaga_kirmizi_daire_boyanmaz(metin, beklenen):
    assert k.benzetmesiz(metin) == beklenen


@pytest.mark.parametrize("metin, beklenen", [
    ("A fish seller with a long hooked nose.", "A fish seller with an aquiline nose."), ("The judge has a hawk-like nose.", "The judge has an aquiline nose."),
    ("His long, crooked, hooked nose casts a shadow.", "His aquiline nose casts a shadow."), ("A baker with a big bulbous nose.", "A baker with a broad nose."),
    ("A monk with a long nose.", "A monk with a prominent nose."), ("A detective, a long straight nose, thin lips.", "A detective, a straight nose, thin lips."),
    ("A tailor with a long, thin nose.", "A tailor with a thin nose."), ("A sailor with a red nose.", "A sailor with a healthy complexion."), ("Snow falls and she rubs her red nose.", "Snow falls and she rubs her nose."),
    ("A woman with a big, red nose.", "A woman with a big nose."), ("A man with a giant nose pushes through the bustling market.", "A man with a broad nose pushes through the bustling market."),
    ("A carpenter with a red nose sands a wooden door for a dollar.", "A carpenter with a healthy complexion sands a wooden door for a dollar."),
    # doğal çizilen, insanın olmayan ve bilerek öyle istenen burun kalır
    *[(m,) * 2 for m in ("An old sailor with a slightly hooked nose.", "A man with a broken nose.", "A boxer with a flat nose.", "A witch with a long hooked nose.",
                         "A clown with a red nose.", "A man carves a wooden puppet with a long nose.", "The boy lifts the snowman's red nose.", "A fox with a long nose sniffs his hand.", "A rocket with a red nose.")]])
def test_burun_takma_burna_donmez(metin, beklenen):
    """"A long hooked nose" ağza kadar inen takma bir burun, "a red nose" palyaço burnu çizdirdi (28 Aralık)."""
    assert k.benzetmesiz(metin) == beklenen
    assert k.benzetmesiz(metin, cizim=True) == metin


_ALTIN = "straight white teeth with one small gold tooth at the side"


@pytest.mark.parametrize("metin, beklenen", [
    ("A female boxer with a shaved head, a flat nose and a gold tooth, wearing a purple top.", "A female boxer with a shaved head, a flat nose, wearing a purple top."),
    ("A female boxer, brown skin, a gold tooth, wearing a purple top.", "A female boxer, brown skin, wearing a purple top."),
    ("A pirate with a gold tooth and a long black beard.", "A pirate with a long black beard."), ("A pirate with one gold tooth.", "A pirate."),
    ("A man with a scar, a silver front tooth and a limp.", "A man with a scar and a limp."),
    ("Her eyes narrow, her gold tooth flashes as she grins.", f"Her eyes narrow, she grins, {_ALTIN}."), ("Her gold tooth flashes as she grins.", f"She grins, {_ALTIN}."),
    ("He grins, showing a gold tooth.", f"He grins, {_ALTIN}."),
    ("His back bends, teeth clenched, eyes on the wet edge.", f"His back bends, {k._SIKAR}, eyes on the wet edge."), ("His body leans back, his teeth gritted.", f"His body leans back, {k._SIKAR}."),
    ("She clenches her teeth and pulls the rope.", "She sets her jaw and pulls the rope."), ("He pulls, gritting his teeth, and the rope moves.", f"He pulls, {k._SIKAR}, and the rope moves."),
    ("He shouts through clenched teeth.", "He shouts with a set jaw."),
    # hayvanın, kuklanın dişi, dişle yapılan iş ve eşya olan diş kalır
    *[(m,) * 2 for m in ("A crocodile with a gold tooth.", "A wooden puppet with a gold tooth.", "The wolf growls at the boy, its teeth bared.", "The dog holds the rope with its teeth clenched.",
                         "She pulls the red glove onto her left hand with her teeth.", "A girl with a missing front tooth.", "A boy with a gap between his front teeth.",
                         "The tired captain finds a gold tooth in the sand.", "She laughs, white teeth showing.")]])
def test_dis_sari_ve_karisik_cizilmez(metin, beklenen):
    """"A gold tooth" boksörün bütün dişlerini sarı ve düzensiz, "teeth clenched" karışık çizdirdi (28 Aralık)."""
    assert k.benzetmesiz(metin) == beklenen == k.benzetmesiz(beklenen)
    assert k.benzetmesiz(metin, cizim=True) == metin


YORGUN = "tired and puffy, the lower lids swollen and pink"


@pytest.mark.parametrize("metin, beklenen", [
    ("His eyes are red from crying.", "His eyes are swollen from crying."), ("The old man turns, eyes red with tears, and smiles.", "The old man turns, eyes swollen from crying, and smiles."),
    ("Her eyes are red from lack of sleep and she yawns.", f"Her eyes are {YORGUN} and she yawns."), ("His eyes are swollen and red as he opens the letter.", f"His eyes are {YORGUN} as he opens the letter."),
    ("She looks down, her eyes red and swollen, and holds the photo.", f"She looks down, her eyes {YORGUN}, and holds the photo."),
    ("His eyes, red from the smoke, search the room.", f"His eyes, {YORGUN}, search the room."),
    ("His red eyes stare at the road.", "His tired, puffy eyes stare at the road."), ("Her tired red eyes follow the train.", "Her tired eyes follow the train."),
    ("A woman with red eyes and black hair.", "A woman with tired, puffy eyes and black hair."),
    *[(x, x) for x in ("Her eyes are red-rimmed and tired.", "Her red hair falls over her eyes.", "His eyes are fixed on the red door.", "His eyes glow red.",
                       "The robot's eyes are red and he blinks.", "The rabbit's red eyes shine, he hops.", "The vampire opens his red eyes.",
                       "A man with blue eyes, red scarf and boots.", "Her grey eyes and short copper-red hair.", "He wears a red cap, his eyes wet.")]])
def test_gozbebegi_kan_kirmizisi_cizilmez(metin, beklenen):
    """"His eyes are red from crying" taksicinin ve okullu kızın göz bebeğini kan kırmızısı parlattı (29 Aralık)."""
    assert k.benzetmesiz(metin) == beklenen == k.benzetmesiz(beklenen)
    assert k.benzetmesiz(metin, cizim=True) == metin


@pytest.mark.parametrize("metin, beklenen", [
    ("His eyes glow with hope.", "His eyes sparkle with hope."), ("She looks up, eyes glowing with wonder.", "She looks up, eyes sparkling with wonder."),
    ("The old man smiles, his eyes aglow with pride.", "The old man smiles, his eyes sparkling with pride."), ("Her glowing eyes follow the kite.", "Her sparkling eyes follow the kite."),
    ("Her dark eyes glow softly in the candlelight.", "Her dark eyes sparkle softly in the candlelight."), ("He glares with fiery eyes.", "He glares with fierce eyes."),
    ("Tears run down his cheeks and he wipes them with the back of his hand.", "A single tear runs down his cheek and he wipes it with the back of his hand."),
    ("She wipes the tears from her face with both hands.", "She wipes a tear from her cheek with her thumb."),
    *[(x, x) for x in ("His eyes glow red.", "Her eyes glow blue as she casts the spell.", "The wizard's eyes glow in his hood.", "The cat's eyes glow in the dark.", "The robot's eyes glow softly.",
                       "A vampire with glowing eyes watches him.", "The lantern glows in front of her eyes.", "Fiery red hair falls over her green eyes.", "The glowing lamp lights his eyes.",
                       "His eyes gleam with determination.", "Tears stream down his face as he cries.", "He wipes away his tears with his sleeve.")]])
def test_goz_lamba_gibi_isik_sacmaz(metin, beklenen):
    """"His eyes glow with hope" taksicinin gözüne sarı bir lamba çizdi, "fiery eyes" kor gibi yaktı (29 Aralık)."""
    assert k.benzetmesiz(metin) == beklenen == k.benzetmesiz(beklenen)
    assert k.benzetmesiz(metin, cizim=True) == metin


SAKIN_STIL = "Quiet cinematic drama look, 40mm lens, natural light."


@pytest.mark.parametrize("bas, ad", [
    ("A golden retriever", "dog"), ("A German shepherd", "dog"), ("A small beagle", "dog"), ("A shiba inu", "dog"), ("An old hound", "dog"), ("An orange tabby", "cat"), ("A Maine Coon", "cat"),
    ("A barn swallow", "bird"), ("A blue jay", "bird"), ("A small blue bird", "bird"), ("A kestrel", "kestrel"), ("A puffin", "puffin")])
def test_cins_adiyla_yazilan_hayvan_taninir(bas, ad):
    """"A golden retriever" hayvan sayılmıyor, "A German shepherd" mesleğinden insan sayılıyordu (29 Aralık)."""
    from otonom_denetci import _insan

    tarif = k.benzetmesiz(f"{bas} with bright eyes and a red collar. A snowy village.")
    assert k._ad(tarif) == ad and k.gercek_beden(tarif, SAKIN_STIL).startswith(f"A real living {ad}") and not _insan(tarif)
    assert k.benzetmesiz(tarif) == tarif


@pytest.mark.parametrize("metin, beklenen", [
    ("The golden retriever's tail wags.", "The golden retriever dog's tail wags."), ("The tabby jumps onto the wall.", "The tabby cat jumps onto the wall."),
    ("A German shepherd with a red collar. The shepherd holds a lantern.", "A German shepherd dog with a red collar. The shepherd dog holds a lantern."),
    *[(x, x) for x in ("A golden retriever puppy barks.", "A tabby cat sleeps.", "Two golden retrievers run.", "A man with a pug nose.", "A calico dress hangs on the door.", "He larks about.",
                       "Siamese twins stand on a stage.", "The bulldog clip holds the papers.", "A shepherd leans on his staff.", "The boy swallows hard.")]])
def test_turun_adi_cinsin_ardina_yazilir(metin, beklenen):
    assert k.benzetmesiz(metin) == beklenen


@pytest.mark.parametrize("bas, yapma", [
    ("A small origami crane", True), ("A wooden owl", True), ("A porcelain cat", True), ("A plush dog", True), ("A carved wooden horse", True), ("A bronze lion", True),
    ("A snow leopard", False), ("A sand cat", False), ("A wood pigeon", False), ("A golden eagle", False), ("A clay-colored sparrow", False), ("A cat with a wooden leg", False)])
def test_yapma_hayvandan_canli_beden_istenmez(bas, yapma):
    """Kâğıt turna, pelüş köpek "a real living dog photographed in nature, covered in fur" ile çizdiriliyordu (29 Aralık)."""
    bas += " with bright eyes. A snowy village."
    assert (k.gercek_beden(bas, SAKIN_STIL) == "") is yapma and (k._makine(k.ANATOMI, bas) == k.MAKINE) is yapma


def test_genel_adiyla_anilan_hayvan_isini_agziyla_yapar():
    """"The bird holds a key" ve "The animal pulls the rope"da gaga ve ağız kuralı hiç işlemiyordu (29 Aralık)."""
    baykus, tilki = "A barn owl with golden wings. A snowy village.", "A red fox with a white-tipped tail. A snowy village."
    oglan, kopek = "the boy, a boy of nine with red hair.", "the dog, a large shaggy grey dog."
    assert k.kusun_isi(baykus, "The bird holds a small key.", SAKIN_STIL) == "The bird stands with both wings folded at its sides, a small key held in its beak."
    assert k.agzinin_isi(tilki, "The animal holds a small key.", SAKIN_STIL, oglan) == "The animal stands with all four paws on the ground, a small key held in its mouth."
    assert k.agzinin_isi(tilki, "The animal holds a small key.", SAKIN_STIL, kopek) == "The animal holds a small key."        # iki hayvandan hangisi belli değil


def test_cizim_filminde_kirmizi_yanak_kalir():
    kisi, sahneler = "A baker with rosy cheeks.", ["He kneads the dough.", "He opens the oven."]
    film = lambda son: [f"{kisi} A small bakery. {s} {son}" for s in sahneler]
    assert k.yerlere_ayir(film("Pixar style 3D animation."))[0].startswith(kisi)
    assert k.yerlere_ayir(film("Warm cinematic film still."))[0].startswith("A baker with a healthy complexion.")


@pytest.mark.parametrize("metin, beklenen", [
    ("a large, jagged spiderweb crack across the pane", "a large, jagged branching crack across the pane"),
    ("A spider's web of fine cracks spreads over the ice.", "A branching network of fine cracks spreads over the ice."),
    ("The stone shudders, a thin crack spidering outward.", "The stone shudders, a thin crack branching outward."),
    ("The mirror is spiderwebbed with fine cracks.", "The mirror is covered with fine cracks."),
    ("Cracks spread like a spiderweb across the visor.", "Cracks spread across the visor."),
    ("A spider crawls out of the crack.",) * 2, ("A spiderweb hangs in the corner of the cracked window.",) * 2,
    ("an old spiderweb, cracked glass",) * 2, ("The spider in the crack moves toward him.",) * 2,
    ("the huddle fills the middle, the ice cliff stands darker behind.", "the huddle fills the middle, the ice cliff stands behind."),
    ("The towers rise slightly paler in the distance.", "The towers rise in the distance."),
    ("The sky grows darker behind the tower.",) * 2, ("One side of the door stands darker than the other.",) * 2])
def test_camdaki_catlak_orumcek_agi_cizilmez(metin, beklenen):
    """"A large, jagged spiderweb crack across the pane" diyen fenerin camına gerçek örümcek ağı çizildi (26 Aralık)."""
    assert k.benzetmesiz(metin) == beklenen
    assert k.nesne_ayir([f"A man. Key object: the lantern, {metin.rstrip('.')}. He runs."])[1] == [f"the lantern, {beklenen.rstrip('.')}."]


@pytest.mark.parametrize("olay, cekim, ayrinti", [
    ("The kit leaps joyfully into the splashing stream.", "Close-up of the splashing water, tracking the spray.", False),
    ("It plunges through the cold green waves.", "Extreme close-up of the foam.", False),
    ("The kit watches the puddle.", "Close-up of the splashing water, tracking the spray.", True),
    ("The kit leaps joyfully into the splashing stream.", "Close-up of the water flask on the stone.", True),
    ("A salmon leaps into the stream.", "Close-up of the splashing water.", True),
    ("The kit leaps over the stone.", "Close-up of the splashing water.", True)])
def test_suya_atlayan_kahraman_su_ayrintisi_sayilmaz(olay, cekim, ayrinti):
    """Suyun içine atlayan tilkinin sahnesi "splashing water" ayrıntısı sanıldı, tilkinin tarifi hiç yazılmadı (gemma_4_pixar, 26 Aralık)."""
    bas = "A small fox kit with soft ginger fur. It wears a cyan silk scarf."
    ozel = f"Cool water erupts from the sand. {olay} {cekim}"
    assert (k._kadraj_no(ozel, bas) == k.AYRINTI) is ayrinti
    m = k.sahne_promptu(f"{bas} A dry riverbed.", ozel, "Stylized 3D look.")
    assert ("soft ginger fur" in m) is not ayrinti and ("Detail close-up" in m) is ayrinti


CAKIL = "The bridge lies on the left; the night sky is a bruised indigo, rain lashes the stone, a faint blue glow from distant lightning flickers over the darkened horizon."


@pytest.mark.parametrize("metin, temiz", [
    (CAKIL, CAKIL.replace(" from distant lightning", "")),
    ("He runs up the wet steps as lightning splits the sky behind the lighthouse.", "He runs up the wet steps."),
    ("He runs up the wet steps, lightning flashing behind the tower.", "He runs up the wet steps, dark storm clouds fill the sky."),
    ("Distant lightning flickers behind the peaks.", "Dark storm clouds fill the sky."),
    ("A stormy sea, forked lightning over the water, a wooden pier on the left.", "A stormy sea, dark storm clouds fill the sky, a wooden pier on the left."),
    ("Lightning forks above the mast, a bolt of lightning cracks far away, his hands lock on the wheel.", "Dark storm clouds fill the sky, his hands lock on the wheel."),
    ("She stands under a sky torn by lightning and grips the rope with both hands.", "She stands under a sky and grips the rope with both hands."),
    ("The tower lit by distant lightning rises on the left, rain hammers the slate.", "The tower rises on the left, rain hammers the slate."),
    ("Lit by a flash of lightning, he turns the key.", "He turns the key."),
    ("In the brief flash of lightning he sees the open door.", "He sees the open door."),
    ("A flash of lightning reveals the open door.", "Cold light falls on the open door."),
    ("Heavy rain, thunder and lightning, a flooded street.", "Heavy rain, thunder, a flooded street."),
    ("A lighthouse in a lightning storm, the door on the right.", "A lighthouse in a storm, the door on the right."),
    ("Rain pours down, with lightning flashing far behind the hills, and he pulls the rope.", "Rain pours down, and he pulls the rope."),
    ("Storm clouds with lightning over a small village on the right.", "Storm clouds over a small village on the right."),
])
def test_gokteki_simsek_kareye_cizilmez(metin, temiz):
    """Kareye çizilen çatal klip boyunca gökte asılı kalıyordu (3fx2t8g5)."""
    assert k.simseksiz(metin) == temiz


@pytest.mark.parametrize("metin", [
    "Lightning strikes the old oak and the trunk splits in two.", "Zeus hurls a lightning bolt from his right hand toward the sea.",
    "Lightning crackles around him as the armor closes.", "An eagle with a single scar shaped like a lightning bolt across its left wing.",
    "The lightning scar on his cheek glows.", "A lightning-shaped crack runs down the wall.", "Blue lightning bolts dance inside the glass jar.",
    "He is lightning-fast, his hands a blur.", "A copper lightning rod stands on the roof.",
])
def test_olayin_kendisi_olan_simsek_kalir(metin):
    assert k.simseksiz(metin) == metin


@pytest.mark.parametrize("metin, temiz", [
    # 217. tur: buharla birlikte kutudaki fasulyeler de siliniyordu
    ("He lifts the lid, and his breath clouds over a dozen wrinkled beans. He picks one up.", "He lifts the lid, and he leans over a dozen wrinkled beans. He picks one up."),
    ("He leans into the wind, his breath fogging, the rain lashing his coat.", "He leans into the wind, the rain lashing his coat."),
    ("He climbs and his breath fogs in the cold, boots slipping.", "He climbs, boots slipping."),
    ("He stops, breath visible in the cold air, and listens.", "He stops, and listens."),
    ("She climbs on. Her breath hangs in white clouds before her face.", "She climbs on."),
    ("Its amber eye narrows, nostrils flaring, breath steaming in the chill.", "Its amber eye narrows, nostrils flaring."),
    *((x, x) for x in ("He runs hard, breath bursting from his mouth.", "She holds her breath and turns the key.", "Steam rises from the cup, his breath steady.",
                       "The dragon's breath clouds the glass, its claws scrape the sill.", "He whispers under his breath, mist rolling over the road.")),
])
def test_nefes_dumani_yuzu_ortmez(metin, temiz):
    assert k.dumansiz(metin) == temiz


def test_simseksiz_karede_gok_yine_gurler():
    """Yalnız karelerin metni değişir: gök gürültüsü iş metninden seçilir."""
    import otonom_ortam

    bas = "A man in his late thirties, salt-and-pepper hair cropped short, dark brown leather jacket."
    olay = ("He pushes the stone, shoulders tense.", "He leans into the wind, his breath fogging.", "He reaches into the gap.")
    _, ortak, ozel, son, _ = k.yerlere_ayir([f"{bas} {CAKIL} {o} A waist-up medium shot. Film look." for o in olay])
    kareler = [k.ana_prompt(ortak, ozel, son), *(k.sahne_promptu(ortak, o, son) for o in ozel)]
    assert not any("lightning" in p or "breath" in p for p in kareler) and all("glow flickers over the darkened horizon" in p for p in kareler)
    assert [a for a, *_ in otonom_ortam.sahne_sesleri(CAKIL, olay[0])] == ["firtina"]


@pytest.mark.parametrize("bas, ad", [
    ("A baby penguin with grey down.", "baby penguin"), ("A newborn foal with wet fur.", "newborn foal"), ("A baby-blue parrot with a bell.", "parrot"),
    ("A lone wolf with its newborn cub at its side.", "wolf"), ("A small fox kit with ginger fur.", "fox kit"), ("An old sea turtle with a scarred shell.", "turtle")])
def test_yavru_hayvan_kendi_adiyla_istenir(bas, ad):
    assert f"a true {ad}:" in k.gercek_beden(bas)


@pytest.mark.parametrize("bas, kum", [
    ("A hatchling sea turtle with four flippers. A vast moonlit sandy beach.", True), ("A sea turtle hatchling with a green shell.", False),
    ("A tiny baby tortoise with a cracked shell. A dry grass field.", False)])
def test_yumurtadan_yeni_cikan_kaplumbaga_yetiskin_cizilmez(bas, kum):
    """"A true turtle", "a true hatchling turtle" ve "no longer than a finger" yavruyu yetişkin çizdirdi (gemma_2_doga, 26 Aralık); oranlar yazılır."""
    m = k.gercek_beden(bas)
    deniz = "sea turtle" in bas
    assert f"newborn {'sea turtle' if deniz else 'tortoise'} hatchling, five centimeters long" in m and "a true" not in m
    assert ("grains of sand" in m) is kum and ("paddle flippers" in m) is deniz
    assert k.gercek_beden(bas, "High-end stylized 3D animated feature look") == ""


@pytest.mark.parametrize("tarif, ad", [
    ("A compact, silver\u2011copper robot about 30 cm tall, slender metallic frame.", "robot"), ("A small, red fox with a bushy tail.", "fox"),
    ("A tiny, rusty, one-eyed robot with a tin hat.", "robot"), ("Selin, a tall, slim woman with dark hair.", "woman"),
    ("A weathered, 60-year-old fisherman.", "fisherman"), ("A strong and tall, bearded blacksmith.", "blacksmith"),
    ("A postwoman, tall and slim, wearing a coat.", "postwoman"), ("A man, tall, strong, with a scar.", "man"), ("A wizard, old and wise.", "wizard"),
    ("A lean, with grey fur.", "lean"), ("A seed, small and brown.", "seed")])
def test_virgullu_sifatlar_kahramanin_adini_gizlemez(tarif, ad):
    """"A compact, silver-copper robot" kahramanının adı "compact" sanılıyordu: robota canlı bedeni isteniyor, denetçi türünü sormuyordu (zoqp57jf)."""
    assert k._ad(tarif) == ad


def test_virgullu_sifat_turu_ve_esyayi_da_gizlemez():
    assert "a true fox:" in k.gercek_beden("A small, red fox with a bushy tail.")
    assert k._makine(k.ANATOMI, "A compact, copper robot about 30 cm tall.") == k.MAKINE
    assert k._adi("the small, red key, with a paper tag.") == "key" and k._adi("the brass key, small and worn.") == "key"


@pytest.mark.parametrize("metin, beklenen", [
    ("Dust drifts, film grain emphasizes texture, while distant thunder rolls faintly.", "Dust drifts, film grain emphasizes texture."),
    ("Thunder rumbles overhead. He runs.", "He runs."), ("Heavy rain, thunder, a flooded street.", "Heavy rain, a flooded street."),
    ("He flinches at the crack of thunder.", "He flinches."), ("As thunder rolls he runs home.", "He runs home."),
    ("Low thunder growls in the distance, and the lamp swings.", "The lamp swings."), ("With each clap of thunder the walls tremble.", "The walls tremble."),
    ("The waves thunder against the cliff.",) * 2, ("Dark thunder clouds gather.",) * 2, ("The thunder god lifts his axe.",) * 2,
    ("His voice booms like thunder.",) * 2, ("A black stallion named Thunder. Thunder shakes his mane.",) * 2,
    ("Thunder, a black stallion, gallops over the hill.",) * 2])
def test_gok_gurultusunun_sesi_kareye_simsek_cizdirmez(metin, beklenen):
    """"While distant thunder rolls faintly" güneşli öğle göğüne çatal şimşek çizdirdi (zedvib8d, 26 Aralık)."""
    assert k.gurlemesiz(metin) == beklenen


def test_gok_gurultusu_kare_metnine_girmez():
    S = [f"A man in a red coat. A stone pier under grey clouds. {o} Realistic film still." for o in ("He runs while distant thunder rolls.", "He kneels.")]
    assert k.yerlere_ayir(S)[2] == ["He runs.", "He kneels."]


@pytest.mark.parametrize("metin, kalan", [
    ("The camera does a close-up of his hand gripping the wallet, then pulls back to a wide shot as he walks toward the exit, the light flickering.",
     "The camera does a close-up of his hand gripping the wallet."),
    ("Close-up of the ring and pulls back to reveal the bride.", "Close-up of the ring."),
    ("A low tracking shot follows the wolf, before panning up to the moon.", "A low tracking shot follows the wolf."),
    ("The crystal hovers beside Lira. The mist parts, leaving a clear view of the hall, where the crystal now rests on a pedestal, shining.",
     "The crystal hovers beside Lira. The mist parts, leaving a clear view of the hall.")])
def test_kare_tek_an_gosterir(metin, kalan):
    """Kameranın ve eşyanın sonraki anı ilk karede çizilince aynı adam iki yerde, tek kristal iki tane oldu (0x5t4fmc, 2tzx9lmn; 26 Aralık)."""
    assert k.tek_an(metin) == kalan


@pytest.mark.parametrize("metin", [
    "The robot grips the coin, then darts back to the mixing bowl, slamming the dough down.", "He pulls the rope hard, then pulls back his hand.",
    "A cave opens, where the king now sits on his throne.", "The camera then pulls back.", "Wide shot of the boy before the storm.",
    "Medium shot, the wolf pulls back its ears.", "The view opens before moving clouds."])
def test_kahramanin_isi_ve_ilk_kez_anilan_yer_kareden_cikmaz(metin):
    """Robotun ikinci işi atılınca hamur kasesi kayboldu, sıçrayan hamur havada kaldı."""
    assert k.tek_an(metin) == metin


def test_sonraki_an_kareye_girmez_klipte_kalir(tmp_path, monkeypatch):
    Image = pytest.importorskip("PIL.Image")
    bas = "A middle-aged man with short dark hair, wearing a grey work shirt. A concrete waiting room with a vending machine."
    S = [f"{bas} {o} Photorealistic cinematic film still." for o in (
        "He folds the card, tucking it into his wallet. The camera does a close-up of his hand gripping the wallet, then pulls back to a wide shot as he "
        "walks toward the exit.", "He stares at the ceiling.", "He sits down on the bench.")]
    promptlar = []
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: promptlar.extend(p) or p)
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [0.3])
    monkeypatch.setattr(k, "ciz", lambda pipe, kod, w, h, *_: Image.new("RGB", (w, h), (50, 0, 0)))
    k.kareleri_uret(S, 32, 32, 1, 1, str(tmp_path), "cpu")
    assert any("close-up of his hand gripping the wallet." in p for p in promptlar) and not any("toward the exit" in p for p in promptlar)
    assert "walks toward the exit" in otonom_hareket.hareket_metni(S)[S[0]]


SAHMERAN = ("A woman-headed serpent queen the length of a rowing boat, calm oval human face, long black braided hair, and from the shoulders down one thick "
            "snake body covered in emerald scales, a red coral pendant at the throat.")


def test_yari_insan_kahramanin_iki_yarisi_tek_beden_diye_basta_yazilir():
    """Şahmeran'ın yanına oduncu girince yılan bedeni düştü: üç karede oduncunun pantolonu ve bacaklarıyla çizildi. Bu cümleyle aynı tohumda düzeldi (26 Aralık)."""
    bas = f"{SAHMERAN} A limestone cavern with a pale sand floor."
    oduncu = "the young woodcutter, a thin man of twenty, a beige linen shirt, brown wool trousers"
    genis = k.sahne_promptu(bas, "She glides across the sand toward the young woodcutter. Wide full-body shot, 28mm lens.", "Film look.", ikinci=oduncu)
    ilk = k._cumleler(genis)[0]
    assert ilk.startswith("The main character is one single creature with a human head and face, and from the shoulders down one thick snake body covered in emerald scales")
    # Bel üstü çekimde giysi ve bacak yalnız bu ek cümleyle oduncuda kaldı
    assert k._cumleler(genis)[1] == "Only the young woodcutter wears clothes and walks on two legs."
    assert k._cumleler(k.sahne_promptu(bas, "She lifts the young woodcutter. Waist-up medium shot.", "Film look.", ikinci=oduncu))[:2] == k._cumleler(genis)[:2]
    assert "single creature" not in k.sahne_promptu(bas, "She lowers her face to the bowl. Close-up of the face, 85mm lens.", "Film look.")
    assert k.melez_beden(bas.replace("a red coral", "a linen tunic, a red coral"), oduncu).endswith("Only the young woodcutter walks on two legs.")
    assert "Only" not in k.melez_beden(bas, "the grey wolf, a lean wolf with a torn ear") and "Only" not in k.melez_beden(bas)
    assert "every limb" not in genis and "anatomically correct" not in genis and "built exactly as described" in genis
    assert "single creature" not in k.ana_prompt(bas, ["She glides."], "Film look.") and k.ANATOMI in k.ana_prompt(bas, ["She glides."], "Film look.")
    import otonom_denetci as d
    assert not [s for s in d.sahne_sorulari(bas, "She glides across the sand. Wide full-body shot, 28mm lens.") if s[0] in ("ayak", "el", "kisi")]
    yuz = k.sahne_promptu(bas, "She lowers her face toward the bowl. Close-up of the face, 85mm lens.", "Film look.")
    assert "single creature" not in yuz


@pytest.mark.parametrize("tarif,parca", [
    ("A mermaid in her twenties, long copper hair, and from the waist down a long silver fish tail with a wide fin.", "a human head, arms and chest, and from the waist down a long silver fish tail with a wide fin"),
    ("A young mermaid, long wet black hair, a shell necklace and one shimmering turquoise fish tail with a torn fin.", "from the waist down one shimmering turquoise fish tail"),
    ("A centaur in his forties with a grey beard, from the waist down the body of a chestnut horse with four legs.", "from the waist down the body of a chestnut horse with four legs"),
    ("A dancer in her twenties, from the waist down a long red skirt.", ""), ("A red dragon with a long spiked tail.", ""), ("A small tin robot with a fish tail.", ""),
    ("A fox with one bushy tail.", ""), ("A woman in her thirties carrying a fish tail in a basket.", ""), ("An old fisherman with a grey beard and a yellow coat.", ""),
])
def test_yari_insan_taninir_giysi_ve_hayvan_kuyrugu_karismaz(tarif, parca):
    beden = k.melez_beden(tarif)
    assert (parca in beden) if parca else beden == ""


# --- kameranın yeri: yukarıdan ve yana dönük sahneler -------------------------
AVLU = "A girl of seven, small and slim, in a navy pinafore. An old school courtyard. The iron gate lies on the left, the brick entrance with steps stands on the right."


@pytest.mark.parametrize("sahne, var", [
    ("She runs across the yard. High-angle wide full-body shot, 28mm lens from above, looking down.", True), ("She runs. Wide shot, high angle, lens wide.", True),
    ("She runs. Bird's-eye view, slow push-in.", True), ("She runs. Wide full-body shot, 28mm lens at eye level.", False), ("She lifts her chin. High-angle close-up of the face.", False),
    ("She lifts the bowl. High-angle waist-up medium shot.", False), ("She runs under the overhead lamp. Wide full-body shot.", False),
    ("The bell swings. High-angle macro insert shot of the bell.", False)])
def test_yukaridan_cekim_yalniz_genis_planda_basa_yazilir(sahne, var):
    p = k.sahne_promptu(AVLU, sahne, "Film look.")
    assert k.yuksek_aci(AVLU, sahne) is var and p.startswith(k.YUKSEK_KADRAJ.format("girl", "ground")) is var


def test_yukaridan_cekimde_minik_kahraman_ve_ikiler():
    minik = "A finger-high baker in a white apron. A kitchen counter with a tall coffee cup."
    assert not k.yuksek_aci(minik, "He runs. High-angle wide full-body shot.", "Macro look.")
    assert "looks steeply down at the characters, who" in k.sahne_promptu("Two brothers with curly hair. A yard.", "They run. High-angle wide full-body shot.", "Film look.")


def test_yan_bakis_sahnenin_andigi_yana_doner():
    sahneler = ["She walks toward the school steps.", "She grips the iron bars of the gate.", "She laughs.", "She jumps.", "She runs.", "From the gate she runs to the entrance."]
    assert k.yan_bakislar(AVLU, sahneler, [False, True, True, True, False, True]) == ["", "sol", "sag", "sol", "", "sag"]
    assert k.yan_bakislar("A girl. A yard.", ["She runs."] * 3, [False, True, True]) == ["", "sag", "sol"]


@pytest.mark.parametrize("dunya, kalan", [
    ("The iron gate lies on the left, the brick entrance stands on the right. Wet stones.", "Wet stones."),
    ("Interior of a cottage, stone floor, a heavy oak door on the left, a stone fireplace on the right.", "Interior of a cottage, stone floor."),
    ("Deep night, clear sky with a half moon, thin smoke drifts over the roofs.", "Deep night, clear sky, thin smoke drifts over the roofs."),
    ("One full moon hangs high above the waves. A moonlit bay, a moon-shaped pond.", "A moonlit bay, a moon-shaped pond."),
    ("A low sun hangs over the hill, amber haze. Midday with bright sun, clear sky.", "Amber haze. Midday with bright sun, clear sky.")])
def test_yana_donuk_metinde_yerin_duzeni_ve_ay_yazmaz(dunya, kalan):
    """Kalınca model eski açıya dönüyor, ay da her sahnede başka biçim alıyordu."""
    assert k.yana_donuk_yer(f"A boy. {dunya}") == f"A boy. {kalan}"
    assert k._AY_ISIGI.sub(k._gece_isigi, "The cold moonlight strikes from the left, moonlit dust.") == "Pale blue night light strikes from the left, moonlit dust."


def _yan_cizim(monkeypatch, puan=lambda no: 0.6):
    from PIL import Image

    cizimler = []
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: list(p))
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [puan(x.info.get("no", 0)) for x in a])

    def ciz(pipe, kod, w, h, tohum, cihaz, referanslar=None):
        gorsel = Image.new("RGB", (w, h), (90, 90, 90))
        gorsel.info["no"] = len(cizimler)
        cizimler.append((kod, referanslar or [], gorsel))
        return gorsel

    monkeypatch.setattr(k, "ciz", ciz)
    return cizimler


YAN_SAHNELER = [f"{AVLU} {IKI if i == 2 else ''}{x} Film look." for i, x in enumerate((
    "She walks in.", "She shouts. Close-up of the face, 85mm.", "She waves at the shepherd boy.", "She runs. High-angle wide full-body shot."))]


def test_ana_mekanin_sonraki_sahneleri_yana_donuk_cizilir(tmp_path, monkeypatch):
    """Model ana görselin arka planını kopyalıyor: yer ile kişi ayrı referans olur, yerin resmi boş ana görselin bir yanından kesilir."""
    cizimler = _yan_cizim(monkeypatch)
    s = k.kareleri_uret(YAN_SAHNELER, 16, 32, 42, 4, str(tmp_path), "cpu")
    ikinci, ana, portre, yer, bir, iki, uc, dort = cizimler
    assert s["donuk"] == [False, True, True, True]
    assert portre[0].startswith("The same girl as in the reference image") and yer[0].startswith("The same place with nobody in it: remove the girl.")
    assert portre[1] == yer[1] == [ana[2]] and (tmp_path / "yan_yer.png").is_file() and (tmp_path / "yan_portre.png").is_file()
    assert k.KIMLIK in bir[0] and [id(x) for x in bir[1]] == [id(ana[2])]                  # ilk sahne yeri karşıdan tanıtır
    assert all(k.YAN_KIMLIK in x[0] and x[1][0] is portre[2] and x[1][-1].size == (16, 32) for x in (iki, uc))
    assert len(iki[1]) == 2 and uc[1][1] is ikinci[2] and "The second reference image shows another character" in uc[0]
    assert "high" not in iki[0].lower()
    assert dort[0].startswith("High-angle shot") and [id(x) for x in dort[1]] == [id(ana[2])]


def test_yana_donuk_sahnede_yeri_yazi_degil_resim_anlatir(tmp_path):
    """"The ancient stone-paved courtyard of the old town ..." yazılınca model kum rengi yıkık avlu yerine gri evli bir kasaba çizdi (31 Aralık)."""
    adam = "A man in his late thirties in a long brown wool coat."
    avlu = f"{adam} The ancient stone-paved courtyard of the old town stretches beneath a pale blue sky, warm midday sun casting soft shadows. The gate stands on the left, the stone walls stand on the right."
    assert k.yeri_resimde(k.yana_donuk_yer(avlu)) == f"{adam} {k.AYNI_DUVAR} Warm midday sunlight."
    assert k.yeri_resimde(f"{adam} A narrow cobbled street; late afternoon, low warm sunlight from the left.") == f"{adam} {k.AYNI_DUVAR} Late afternoon, low warm sunlight."
    # İçerisi (kapısı açık atölye dış duvarlı sokağa döndü), kır (bina çizilir) ve kesimin göstermeyebileceği su, yağış, yangın yazıyla da kalır
    for yer in ("The whole house is flooded waist-deep with murky brown water.", "A narrow mountain road in a snowstorm.", "A wet street at night in heavy rain.", "A burning wooden house at night.",
                "The front seat of a yellow taxi, the black steering wheel in front.", "An old carpentry workshop on a narrow street, warm morning light.", "Interior of a small courtyard house.",
                "A dark stone cellar with cracked walls.", "A wide green meadow below the hills, late afternoon.", "A tidy kitchen; street noise outside."):
        assert k.yeri_resimde(f"{adam} {yer}") == f"{adam} {yer}"
    sahneler = [f"{adam} A dusty old courtyard with cracked walls, early morning. {x} {STIL}" for x in ("He opens the gate. Wide shot.", "He lifts the plank. Medium shot.", "He sits down. Medium shot.")]
    metinler = []
    with pytest.raises(StopIteration), pytest.MonkeyPatch.context() as mp:
        mp.setattr(k, "promptlari_kodla", lambda p, c: metinler.extend(p) or next(iter(())))
        k.kareleri_uret(sahneler, 352, 640, 1, 1, str(tmp_path), "cpu")
    yan = [x for x in metinler if "The last reference image shows the place" in x]
    assert yan and all(k.AYNI_DUVAR.split(",")[0] in x and "Early morning." in x and "dusty old courtyard" not in x for x in yan)
    assert any("dusty old courtyard" in x for x in metinler)            # ana görsel yeri yazıdan çizer


def test_yana_donuk_kare_tutmazsa_sahne_eskisi_gibi_cizilir(tmp_path, monkeypatch):
    cizimler = _yan_cizim(monkeypatch, lambda no: 0.1 if no in (4, 5) else 0.6)            # ana, portre, yer, ilk sahne, sonra iki dönük deneme
    s = k.kareleri_uret(YAN_SAHNELER[:2], 16, 32, 42, 4, str(tmp_path), "cpu")
    assert [k.YAN_KIMLIK in x[0] for x in cizimler[3:]] == [False, True, True, False] and len(s["kareler"]) == 2
    assert [id(x) for x in cizimler[-1][1]] == [id(cizimler[0][2])] and s["donuk"] == [False, False]


def test_bos_yerde_kahraman_kalirsa_sahneler_ana_gorselden_cizilir(tmp_path, monkeypatch):
    cizimler, sorulan = _yan_cizim(monkeypatch), []

    def denetci(cihaz):
        def sor(gorsel, soru):
            sorulan.extend(x for x in soru if x[0] == "bos")
            return [0.1 if x[0] == "bos" else 1.0 for x in soru]
        return sor

    k.kareleri_uret(YAN_SAHNELER[:2], 16, 32, 42, 4, str(tmp_path), "cpu", denetci=denetci)
    assert len(sorulan) == k.YAN_DENEME and sorulan[0][1:] == ("Can you see a girl in this image?", False)
    assert not any(k.YAN_KIMLIK in x[0] for x in cizimler) and not (tmp_path / "yan_yer.png").exists()


def test_basi_tuylu_portre_bastan_cizilir(tmp_path, monkeypatch):
    from otonom_denetci import PORTRE_BASI

    cizimler, tuylu = _yan_cizim(monkeypatch), []

    def denetci(cihaz):
        def sor(gorsel, soru):
            ilk = any(x[1] == PORTRE_BASI for x in soru) and not tuylu
            tuylu.extend([1] if ilk else [])
            return [0.0 if ilk and x[1] == PORTRE_BASI else 1.0 for x in soru]
        return sor

    s = k.kareleri_uret(YAN_SAHNELER[:2], 16, 32, 42, 1, str(tmp_path), "cpu", denetci=denetci)
    portreler = [x for x in cizimler if x[0].startswith("The same girl as in the reference image")]
    assert len(portreler) == 2 and s["donuk"] == [False, True]
    assert next(x for x in cizimler if k.YAN_KIMLIK in x[0])[1][0] is portreler[1][2]


@pytest.mark.parametrize("bas, giysi", [
    ("A strong swimmer in her thirties with short dark hair, wearing a plain dark blue swimsuit.", "materials: a plain dark blue swimsuit."),
    ("A small copper robot with a round head.", "materials."), ("A young red fox, lean.", "materials.")])
def test_yan_portrede_insanin_giysisi_adiyla_yazilir(tmp_path, monkeypatch, bas, giysi):
    """Yağmurda ıslanan düz lacivert mayo portrede çizgili çıktı, sonraki üç sahne de çizgili çizildi."""
    cizimler = _yan_cizim(monkeypatch)
    k.kareleri_uret([x.replace("A girl of seven, small and slim, in a navy pinafore.", bas) for x in YAN_SAHNELER[:2]], 16, 32, 42, 1, str(tmp_path), "cpu")
    portre = next(x[0] for x in cizimler if "plain light grey studio background" in x[0] and "as in the reference image" in x[0])
    assert f"the same colors and {giysi}" in portre


def test_saat_tamircisi_silinirken_saat_silinmez(tmp_path, monkeypatch):
    """"Remove the clock restorer" kadını bırakıp duvardaki saati sildi."""
    cizimler, sorulan = _yan_cizim(monkeypatch), []

    def denetci(cihaz):
        return lambda gorsel, soru: [sorulan.append(x) or 1.0 if x[2] is True else 0.0 for x in soru]

    k.kareleri_uret([x.replace("A girl of seven, small and slim,", "A tall clock restorer in her forties") for x in YAN_SAHNELER[:2]], 16, 32, 42, 1, str(tmp_path), "cpu",
                    denetci=denetci)
    yer = next(x[0] for x in cizimler if x[0].startswith("The same place with nobody in it"))
    assert "remove the person." in yer and "restorer" not in yer


@pytest.mark.parametrize("sahneler, boy, acik", [
    (YAN_SAHNELER, (32, 16), True), (YAN_SAHNELER, (16, 32), False),                                                 # yatay karede denenmedi
    ([x.replace("A girl of seven, small and slim, in a navy pinafore", "Two sisters with short hair") for x in YAN_SAHNELER], (16, 32), True),
    ([x.replace("A girl of seven, small and slim, in a navy pinafore", "A finger-high girl in a navy pinafore") for x in YAN_SAHNELER], (16, 32), True)])
def test_yana_donuk_cizim_yalniz_denendigi_yerde_acik(tmp_path, monkeypatch, sahneler, boy, acik):
    monkeypatch.setattr(k, "YAN_ACIK", acik)
    cizimler = _yan_cizim(monkeypatch)
    k.kareleri_uret(sahneler, *boy, 42, 1, str(tmp_path), "cpu")
    assert not any("with nobody in it" in x[0] or k.YAN_KIMLIK in x[0] for x in cizimler)


def test_yana_donuk_sahnenin_uzun_metni_sinira_sigar():
    p = k.sahne_promptu(AVLU, "She lifts the bank card. " + "Water runs down her sleeve and drips. " * 44, STIL, k.YAN_KIMLIK, IKI.removeprefix("Second character: ").strip(), KART[12:-1])
    assert len(p) <= k.PROMPT_HARF and k.KISA_YAN_KIMLIK in p and "The second reference image shows another" in p and "The third reference image shows the key object" in p


@pytest.mark.parametrize("kutular, beklenen", [
    ([[150, 250, 230, 440]], 0.62), ([[60, 200, 130, 420], [180, 120, 290, 440]], 0.81), ([[10, 560, 90, 636]], 0.62),
    ([[60, 60, 280, 600]], None), ([[0, 300, 350, 420]], None)])
def test_yukaridan_cekilen_kisi_butunuyle_kalarak_buyur(kutular, beklenen):
    kutu = k.boydan_kutu(352, 640, kutular)
    if beklenen is None:
        assert kutu is None
        return
    assert 0 <= kutu[0] and 0 <= kutu[1] and kutu[2] <= 352 and kutu[3] <= 640 and abs((kutu[3] - kutu[1]) / 640 - beklenen) < 0.12
    assert all(kutu[0] <= b[0] and kutu[1] <= b[1] and b[2] <= kutu[2] and b[3] <= kutu[3] for b in kutular)
    assert abs((kutu[2] - kutu[0]) / (kutu[3] - kutu[1]) - 352 / 640) < 0.01


def test_yukaridan_cekimde_sayi_tutmazsa_kesilmez():
    from PIL import Image

    kare = Image.new("RGB", (352, 640))
    bul = lambda *n: lambda g, soz: [(0.6, [40 + 90 * i, 300, 100 + 90 * i, 420]) for i in range(n[0] if "person" in soz else n[1])]  # noqa: E731
    assert k.boydan_yaklastir(kare, bul(1, 1), [("a person.", 1)], ["the red umbrella"]).size == (352, 640)
    assert k.boydan_yaklastir(kare, bul(2, 1), [("a person.", 1)], []) is None and k.boydan_yaklastir(kare, bul(1, 0), [("a person.", 1)], ["the red umbrella"]) is None


@pytest.mark.parametrize("bas, ozel, ikinci, nesne, plan", [
    (AVLU, "She runs.", "", "", ([("a person.", 1)], [])),
    (AVLU, "She lifts the red umbrella over the old caretaker.", "the old caretaker, a tall man of seventy.", "the red umbrella, a small red cloth umbrella.", ([("a person.", 2)], ["the red umbrella"])),
    ("A red fox with ginger fur. A dry riverbed.", "The fox runs.", "", "", ([("a fox.", 1)], [])),
    ("Two brothers with curly hair. A yard.", "They run.", "", "", None), ("A small copper robot. A kitchen.", "It rolls.", "", "", None),
    (AVLU, "Hundreds of soldiers march behind her.", "", "", None)])
def test_yukaridan_cekimde_kimin_aranacagi(bas, ozel, ikinci, nesne, plan):
    from otonom_denetci import boy_plani

    assert boy_plani(bas, ozel, ikinci, nesne) == plan


KIZ, PENGUEN = "A girl of nine with short curly red hair, wearing a green wool coat. A quiet garden.", "An adult emperor penguin about one meter tall, sleek black head. A plain of sea ice."


@pytest.mark.parametrize("bas, ikinci, oran", [
    (KIZ, "the sparrow, a small brown sparrow with a grey crown.", 0.22), (KIZ, "Minik, a white mouse with pink ears.", 0.22),
    (PENGUEN, "the chick, a tiny newly hatched penguin with fluffy pale grey down.", 0.27), ("A sea turtle with a green shell. A beach.", "the crab, a small red crab.", 1.0),
    ("A young red fox with a white chest. A forest.", "the robin, a small round robin with a bright orange breast.", 1.0),
    (KIZ, "the horse, a tall brown horse.", 1.0), (PENGUEN, "the old penguin, a scarred emperor penguin.", 1.0),
    (KIZ, "the old man, a tall man with a crow on his shoulder.", 1.0), (KIZ, "the robot mouse, a small brass clockwork mouse.", 1.0),
    (KIZ, "the spider, a giant spider with red eyes.", 1.0), (KIZ, "two sparrows with grey crowns.", 1.0),
    ("A finger-high baker in a white apron. A kitchen counter.", "the mouse, a grey mouse with round ears.", 1.0),
    ("A small copper robot. A kitchen.", "the mouse, a grey mouse.", 1.0),
    (KIZ, "the turtle, an old sea turtle with a mossy shell.", 1.0), (KIZ, "the turtle, a small green turtle.", 0.24),
    (KIZ, "the lizard, a grey monitor lizard.", 1.0), (KIZ, "the frog, a green frog the size of a car.", 1.0),
    (KIZ, "the moth, a white moth as big as an eagle.", 1.0), (KIZ, "the hedgehog, a hedgehog the size of a fist.", 0.22)])
def test_kucuk_hayvanin_portresi_gercek_orani_kadar(bas, ikinci, oran):
    """Model ikinci kişinin boyunu örnek görseldeki büyüklüğünden alıyor: portresi kareyi dolduran serçe güvercin kadar çizildi."""
    from otonom_denetci import portre_orani

    assert portre_orani(bas, ikinci) == oran


def test_kuculen_portre_duvari_bozmadan_ortada_durur():
    from PIL import Image, ImageDraw

    portre = Image.new("RGB", (120, 200), (120, 124, 130))
    ImageDraw.Draw(portre).rectangle((0, 150, 119, 199), fill=(180, 180, 180))
    ImageDraw.Draw(portre).ellipse((35, 80, 85, 170), fill=(150, 60, 20))
    kucuk = np.asarray(k.kucult(portre, 0.3)).astype(int)
    kizil = np.argwhere(kucuk[..., 0] - kucuk[..., 2] > 60)
    assert kucuk.shape == (200, 120, 3) and 20 <= np.ptp(kizil[:, 0]) <= 30 and abs(kizil[:, 1].mean() - 60) < 3 and kizil[:, 0].max() < 200 * k.PORTRE_ALTI
    assert np.abs(kucuk[5] - [120, 124, 130]).max() <= 2 and np.abs(kucuk[-5] - 180).max() <= 2


def test_kucuk_hayvan_sahnede_kuculmus_kendi_sahnesinde_tam_portresiyle(tmp_path, monkeypatch):
    cizimler = _yan_cizim(monkeypatch)
    serce = "Second character: the sparrow, a small brown sparrow with a grey crown. "
    sahneler = [f"{AVLU} {x} Film look." for x in ("She walks in.", f"{serce}She feeds the sparrow. Wide full-body shot.", "She waves.")]
    monkeypatch.setattr(k, "YAN_ACIK", False)
    k.kareleri_uret(sahneler, 16, 32, 42, 1, str(tmp_path), "cpu")
    portre, ana, *_ = cizimler
    iki = next(x for x in cizimler if "second reference image shows another" in x[0])
    assert iki[1][0] is ana[2] and iki[1][1] is not portre[2] and iki[1][1].size == portre[2].size


@pytest.mark.parametrize("bas, nesne, oran", [
    (KIZ, "the moon stone, a palm-sized round white stone with a thin silver crack.", k.AVUC_ORANI), (KIZ, "the lantern, a tall brass lantern.", 1.0),
    (KIZ, "the brass bell, a head-sized hand bell of dull brass.", 1.0), (PENGUEN, "the moon stone, a palm-sized white stone.", 1.0),
    ("A finger-high baker in a white apron. A kitchen counter.", "the walnut, a walnut-sized brown nut.", 1.0)])
def test_avuca_sigan_esyanin_gorseli_kuculur(bas, nesne, oran):
    """Kahramanın önünde duran "palm-sized" taş başı kadar çizildi: örnek görselde kareyi dolduruyordu."""
    assert k.esya_orani(bas, nesne) == oran


def test_avuca_sigan_esya_ayrinti_planinda_tam_gorseliyle(tmp_path, monkeypatch):
    cizimler = _yan_cizim(monkeypatch)
    tas = "Key object: the moon stone, a palm-sized round white stone. "
    sahneler = [f"{AVLU} {x} Film look." for x in ("She walks in.", f"{tas}She stares at the moon stone on the bench. Wide full-body shot.",
                                                   f"{tas}Extreme close-up of the moon stone on the wet bench.")]
    monkeypatch.setattr(k, "YAN_ACIK", False)
    k.kareleri_uret(sahneler, 16, 32, 42, 1, str(tmp_path), "cpu")
    tam = next(x[2] for x in cizimler if "Product photograph" in x[0])
    genis, yakin = (next(x[1] for x in cizimler if x[1] and soz in x[0]) for soz in ("She stares at", "Extreme close-up of the moon"))
    assert all(g is not tam for g in genis) and len(genis) == 2 and any(g is tam for g in yakin)


KARTAL = ("A grown golden eagle with dark brown feathers, two feathered wings folded against its body, standing on two taloned feet, "
          "with a small bright red ring on its left leg. A lighthouse.")
GUVERCIN = "Minik, a white dove with a red band on its leg."


@pytest.mark.parametrize("bas, olay, ikinci, ucan", [
    (KIZ, "The dove rises into the cold air above her.", GUVERCIN, "dove"), (KIZ, "Minik takes off from her open hands.", GUVERCIN, "dove"),
    (KIZ, "Minik sits on her hand.", GUVERCIN, ""), (KIZ, "The girl flies a kite over the dove.", GUVERCIN, ""), (KIZ, "Minik tries to fly.", GUVERCIN, ""),
    (KARTAL, "It beats its wings hard against the rain, rising along the wall.", "", "eagle"), (KARTAL, "The eagle slowly circles above the tower.", "", "eagle"),
    (KARTAL, "The eagle stands on the rail. It flies off.", "", ""),             # kare sahnenin başıdır
    (PENGUEN, "It glides on its belly.", "", ""), ("A red fox. A forest.", "The fox leaps into the air.", "", ""),
    (KIZ, "The messenger flies to the window.", "the messenger, a white pigeon with a red ring.", "messenger"),
    # Adında hayvan geçen insan kanatlanmaz
    ("A dragon hunter in his forties. A forest.", "He leaps into the air with his spear.", "", ""), ("A bird seller of sixty. A market.", "He flutters in the wind.", "", ""),
    ("A young eagle trainer. A hill.", "The trainer climbs into the mist.", "", ""), ("A bat-eared fox. A desert.", "The fox leaps into the air.", "", "")])
def test_ucan_kusun_kanatlari_acik(bas, olay, ikinci, ucan):
    """Portresinde duran kuş havada da kanatları kapalı, asılı gibi çizildi."""
    assert k.ucan_kus(bas, olay, ikinci) == ucan
    metin = k.sahne_promptu(bas, f"{olay} Wide full-body shot.", "Film look.", ikinci=ikinci)
    assert (f"The {ucan} is in full flight, both wings spread wide open." in metin) if ucan else "in full flight" not in metin


@pytest.mark.parametrize("kim, hayvan", [
    ("A horse rider in his forties", False), ("A dragon hunter with a scar", False), ("A dog trainer of thirty", False), ("A toy bird maker", False), ("A crane driver", False),
    ("A small orange cat", True), ("A tabby cat mother", True), ("A grey wolf king", True), ("A small fox kit", True)])
def test_hayvanla_isi_olan_insan_hayvan_sayilmaz(kim, hayvan):
    assert k._hayvan(f"{kim}. A yard.") == hayvan


def test_uyuyan_binici_at_gibi_ayakta_uyumaz():
    assert k.yatan_olay("A horse rider in his forties. A stable.", "He sleeps on the straw.") and not k.yatan_olay("A brown horse. A stable.", "It sleeps in the corner.")


def test_ucan_kartalin_tarifinde_kapali_kanat_kalmaz():
    ucan, duran = (k.sahne_promptu(KARTAL, f"{x} Wide full-body shot.", "Film look.") for x in ("It soars over the lighthouse.", "It waits on the rail."))
    assert "wings spread wide, with a small bright red ring" in ucan and "folded" not in ucan and "standing on" not in ucan
    assert "wings folded against its body, standing on two taloned feet" in duran
    yakin = k.sahne_promptu(KARTAL, "It soars with the wire in its beak. Medium shot.", "Film look.")
    assert "at its sides" not in yakin and "in full flight" not in yakin


KADIN = "the old woman, a thin woman of eighty with short white hair and a dark green wool coat."


@pytest.mark.parametrize("olay, yeni", [
    ("He looks up and sees the old woman, breath catching.", "He looks up and sees someone just outside the frame, breath catching."),
    ("He turns his face from the steps toward the old woman.", "He turns his face from the steps toward someone just outside the frame."),
    ("His eyes drift slowly to the old woman.", "His eyes drift slowly to someone just outside the frame."),
    ("He looks at the old woman. The old woman smiles.", ""), ("He presses his cheek against the old woman.", ""), ("He looks past the old woman at the door.", ""),
    ("He watches the old woman's hands.", ""), ("He turns the key toward the old woman.", ""), ("He sees the old woman, both smiling.", ""),
    ("He sees the old woman at the top of the stairs, breath catching.", "He sees someone just outside the frame, breath catching."),
    ("He looks up at the old woman and smiles.", "He looks up at someone just outside the frame and smiles."),
    # Bakılan kişi bir iş yapıyor ya da kahramanın yanında: kadrajın içindedir
    ("He turns to the old woman and she strokes his cheek.", ""), ("He sees the old woman and her hand touches his cheek.", ""),
    ("He looks at the old woman, who wipes his tears.", ""), ("He sees the old woman in the mirror.", ""), ("He looks at the old woman in his arms.", ""),
    ("He looks at the old woman beside him.", ""), ("He looks at the old woman and they laugh.", "")])
def test_yuzun_yakin_planinda_bakilan_kisi_kadrajin_disinda_kalir(olay, yeni):
    """Kadının görseli de verilince kadın adamın arkasında durdu: adam gördüğü kişiye sırtı dönük bakıyordu."""
    from otonom_denetci import sahne_sorulari

    cekim = " Close-up of the face, 85mm lens."
    assert k.bakilan_ikinci(f"{KAHRAMAN}. {DUNYA}.", olay + cekim, KADIN) == (yeni and yeni + cekim)
    assert k.bakilan_ikinci(f"{KAHRAMAN}. {DUNYA}.", f"{olay} Waist-up medium shot.", KADIN) == ""
    if yeni:
        assert "kisi" in {s[0] for s in sahne_sorulari(f"{KAHRAMAN}. {DUNYA}.", yeni + cekim)}


def test_bakilan_kisinin_gorseli_o_sahnede_verilmez(tmp_path, monkeypatch):
    from otonom_hareket import hareket_metni

    promptlar, cizimler = _sahte_cizim(monkeypatch)
    kisi = f"Second character: {KADIN} "
    sahneler = [f"{KAHRAMAN}. {DUNYA}. {x} {STIL}." for x in ("He runs.", f"{kisi}He sees the old woman. Close-up of the face, 85mm lens.",
                                                               f"{kisi}He holds the old woman by the arm. Waist-up medium shot.")]
    monkeypatch.setattr(k, "YAN_ACIK", False)
    k.kareleri_uret(sahneler, 8, 8, 42, 1, str(tmp_path), "cpu")
    yakin, orta = (next(x for x in cizimler if s in x[0]) for s in ("someone just outside the frame", "by the arm"))
    assert len(yakin[1]) == 1 and "old woman" not in yakin[0] and len(orta[1]) == 2 and "the old woman, a thin woman" in orta[0]
    klip = hareket_metni(sahneler)
    assert "someone just outside the frame" in klip[sahneler[1]] and "old woman" not in klip[sahneler[1]] and "old woman" in klip[sahneler[2]]


@pytest.mark.parametrize("soz, kalan", [
    ("The red cloth hangs in front, her face fills the middle, the grey yard lies behind.", "Her face fills the middle, the grey yard lies behind."),
    ("Ripples cross the near foreground, the pier rises behind.", "The pier rises behind."), ("A grey stone sits in the foreground.", ""),
    ("In the foreground, the book glints; behind, the wall shows soot.", "Behind, the wall shows soot."),
    ("His face is in the foreground, the sea behind.", "His face is in the foreground, the sea behind."), ("He stands in front of the door.", "He stands in front of the door.")])
def test_yuzun_yakin_planinda_onde_esya_durmaz(soz, kalan):
    """Yüzün önüne yazılan kırmızı kumaş kıza kırmızı yelek olarak çizildi."""
    assert k.on_plansiz(soz) == kalan
    yakin, genis = (k.sahne_promptu(f"{KAHRAMAN}. {DUNYA}.", f"He waits. {soz} {x}", STIL) for x in ("Close-up of the face, 85mm lens.", "Wide full-body shot."))
    assert soz in genis and (soz in yakin) is (soz == kalan)
    assert "in front" in k.on_plansiz("The red umbrella leans in front, he waits.", "the red umbrella, a small cloth umbrella.")


SAATLI = ("A tall clock restorer in her forties. A long hallway. The grandfather clock stands on the left, the staircase climbs on the right.")
DOLAPLI = "A boxer with a shaved head. A basement gym. The ring stands in the middle, the metal lockers stand on the left. A lamp hangs above."


@pytest.mark.parametrize("bas, olay, kalan", [
    (SAATLI, "She steps in. The grandfather clock stands dark behind her. Dust swirls.", "She steps in. Dust swirls."),
    (SAATLI, "She steps in. The clock face glows pale behind them.", "She steps in."),
    (SAATLI, "A rug lies in front, she walks in the middle, the staircase rises behind.", "A rug lies in front, she walks in the middle."),
    (SAATLI, "The staircase rises behind, she walks in the middle.", "She walks in the middle."), (DOLAPLI, "She jumps. The lockers stand far behind.", "She jumps."),
    # Kişi, başka bir şey ya da kahramanın kendi işi kalır
    (SAATLI, "The clock keeper walks behind her.", None), (SAATLI, "The green wallpaper fades behind her.", None), (SAATLI, "She hides behind the grandfather clock.", None),
    (SAATLI, "The clock strikes and she turns to look behind her.", None), ("A girl of nine. A yard.", "The clock stands behind her.", None)])
def test_solda_duran_saat_bir_de_arkada_cizilmez(bas, olay, kalan):
    """Ana görselde solda duran saatin arkada da durduğu yazılınca ikinci bir saat çizildi."""
    assert k.arkada_ayni(bas, olay) == (kalan or olay)


def test_solda_duran_saat_yalniz_ana_gorsele_bakan_sahnede_silinir(tmp_path, monkeypatch):
    cizimler = _yan_cizim(monkeypatch)
    k.kareleri_uret([f"{SAATLI} {x} behind her. Film look." for x in ("She steps in. The clock stands pale", "She kneels. The clock stands dark")], 16, 32, 42, 1, str(tmp_path), "cpu")
    ilk, donuk = (next(x[0] for x in cizimler if soz in x[0]) for soz in ("She steps in.", "She kneels."))
    assert k.KIMLIK in ilk and "behind her" not in ilk and k.YAN_KIMLIK in donuk and "The clock stands dark behind her." in donuk


def test_yalniz_bir_yani_yazilan_duzen_yana_donuk_sahnede_cikar():
    assert k._yan_adlari(DOLAPLI) == ("the metal lockers", "") and k._yan_adlari(SAATLI)[0] == "The grandfather clock"
    assert k.yana_donuk_yer(DOLAPLI) == "A boxer with a shaved head. A basement gym. A lamp hangs above."
    virgullu = "A frog. A dry pond. A last puddle of murky water lies on the left, while a cluster of withered, grey shrubs stands on the right."
    assert k._yan_adlari(virgullu) == ("A last puddle of murky water", "a cluster of withered, grey shrubs") and k.yana_donuk_yer(virgullu) == "A frog. A dry pond."


GEMI = "A small white paper boat with a tiny red flag. A narrow street after the rain, a fast stream along the curb. "


def test_esya_kahramana_beden_yuz_giysi_yazilmaz(tmp_path, monkeypatch):
    """Kâğıt geminin sahnesine "body", "limb", "face", "clothes" sözleri yüzünden senaryoda olmayan bir adam çizildi."""
    cizimler = _yan_cizim(monkeypatch)
    olaylar = ("The boat races down the stream. Full-body shot.", "The boat hits a stone. Medium shot.", "The boat spins. Close-up of the boat.", "The boat leaps into a puddle. Wide full-body shot.")
    k.kareleri_uret([f"{GEMI}{x} Film look." for x in olaylar], 16, 32, 42, 1, str(tmp_path), "cpu")
    metinler = [x[0] for x in cizimler]
    assert len(metinler) >= 5
    for m in metinler:
        assert not re.search(r"\b(?:limbs?|anatomically|body|face|clothes|hair|fur|shoulders|chest|weight|gaze|character)\b", m), m
    assert any("The same small white paper boat" in m and m.endswith("with a tiny red flag.") for m in metinler)


@pytest.mark.parametrize("tarif, esya", [
    ("A red balloon with a long white string.", True), ("An old brass lantern, dented on one side.", True), ("A yellow tram with a cracked window.", True),
    ("A blue butterfly with one torn wing.", True), ("A black spider with eight long legs.", True), ("A bee wearing a tiny crown.", False),
    ("A small paper boat with two round eyes and a smile.", False), ("A living teapot with thin arms.", False), ("A balloon seller in a striped shirt.", False),
    ("A boat builder of sixty.", False), ("A small copper robot.", False), ("A red fox.", False), ("A leaf insect on a twig.", False), ("A book lover in a green scarf.", False),
    ("A tram driver of fifty wearing a cap.", False), ("Two paper boats.", False),
    ("A thick bar of turquoise soap.", True), ("A round loaf of golden bread.", True), ("A tall stack of white dominoes.", True), ("A bar owner in his fifties.", False),
    ("A ribbon dancer in red.", False), ("A gingerbread baker of sixty.", False),
    ("A row of children in raincoats.", False), ("A pile of sleepy kittens.", False), ("A stack of three cats.", False), ("A row of children's shoes.", True), ("A pile of gold coins.", True)])
def test_esya_mi(tarif, esya):
    assert k._esya_mi(f"{tarif} A quiet street.") == esya
    metin = f"{k.KIMLIK} {k.YAN_KIMLIK}"
    assert (k.esya_yaz(metin, tarif) == metin) != esya


@pytest.mark.parametrize("bas, durus", [
    ("A tiny grey field mouse with round ears.", "walking on all fours, seen exactly from the side"), ("A young red fox with a white chest.", "standing at a three-quarter angle"),
    ("A brown river otter with long whiskers.", "walking on all fours, seen exactly from the side"), ("A red squirrel sitting on its hind legs.", "standing at a three-quarter angle"), ("A mouse in a tiny red cloak, a toy with button eyes.", "facing the camera")])
def test_dogrulan_kucuk_hayvan_dort_ayak_ustunde(bas, durus, tmp_path, monkeypatch):
    cizimler = _yan_cizim(monkeypatch)
    sahneler = [f"{bas} A narrow street after the rain. The curb lies on the left, the shop windows stand on the right. {x} Film look." for x in ("It runs.", "It leaps over the stream.")]
    k.kareleri_uret(sahneler, 16, 32, 42, 1, str(tmp_path), "cpu")
    assert any("plain light grey studio" in x[0] and f"the whole body visible, {durus}, on" in x[0] for x in cizimler)
    ana = next(x[0] for x in cizimler if "Wide master shot" in x[0])
    assert ("its back level and all four paws on the ground" in ana) == ("walking" in durus) and "all four paws" not in " ".join(x[0] for x in cizimler if "Wide master shot" not in x[0])


@pytest.mark.parametrize("metin, yeni", [
    ("An old farmer with a bushy white mustache, deep wrinkles and pale eyes. He walks.", "An old farmer with a bushy white mustache, a clean-shaven chin, deep wrinkles and pale eyes. He walks."),
    ("A courier with a thin moustache and a scar. Rain.", "A courier with a thin moustache, a clean-shaven chin and a scar. Rain."),
    ("A girl. A yard. Second character: the caretaker, a tall man with a grey moustache, a brown jacket. She waves.",
     "A girl. A yard. Second character: the caretaker, a tall man with a grey moustache, a clean-shaven chin, a brown jacket. She waves."),
    ("A man with a grey moustache and a short beard. He walks.", ""), ("A man with a moustache, stubble and blue eyes. He walks.", ""),
    ("A tall man. A yard. Drops run down his moustache, his chest rises.", ""), ("A walrus with a long moustache-like fringe. It dives.", ""),
    ("A walrus with a bushy white mustache and long tusks. An icy shore.", ""), ("A tin robot with a painted black mustache. A shop.", ""),
])
def test_yalniz_biyikliya_sakal_cizilmez(metin, yeni):
    assert k.yalniz_biyik(metin) == (yeni or metin) and k.yalniz_biyik(k.yalniz_biyik(metin)) == (yeni or metin)


_KISI = "A tall man in a grey coat. "


@pytest.mark.parametrize("yer, yazilan", [
    ("Interior of a small stone village library on a rainy evening, tall wooden shelves. Steady rain, warm brown and green palette. He reads.",
     "Interior of a small stone village library in the evening, tall wooden shelves, rain running down the closed window. "
     "Steady rain outside the closed window, warm brown and green palette. He reads."),
    ("A small café on a cold snowy winter night, a long counter and red stools. He sits.",
     "A small café on a cold winter night, a long counter and red stools, snow falling outside the closed window. He sits."),
    ("Interior of a barn during a fierce storm, hay bales. He waits.", "Interior of a barn, hay bales, a storm raging outside the closed window. He waits."),
    ("He walks home. Inside the small kitchen on a stormy night, a wooden table. The lamp swings.",
     "He walks home. Inside the small kitchen at night, a wooden table, a storm raging outside the closed window. The lamp swings."),
    ("Interior of a small cabin at night, a stove. Slow heavy snowflakes, blue and amber palette. He sits.",
     "Interior of a small cabin at night, a stove. Slow heavy snowflakes outside the closed window, blue and amber palette. He sits."),
    ("Inside an old yellow taxi on a rainy night, worn leather seats. He drives.", "Inside an old yellow taxi at night, worn leather seats, rain running down the closed window. He drives."),
    # dışarıda geçen, içini anlatmayan ya da havası olmayan yer aynen kalır
    ("A narrow street on a rainy evening, a small café with red stools. He walks.", ""),
    ("A lighthouse on a stormy night, a tall white tower. He climbs.", ""),
    ("A bookshop window on a rainy night, shelves of books. He looks in.", ""),
    ("An office worker on a rainy night, a wooden desk. He writes.", ""),
    ("Inside a jagged ice cave on a snowy night. He crawls.", ""),
    ("A yellow taxi on a rainy night, worn leather seats. He drives.", ""),
    ("A library in the rain forest, wooden shelves. He reads.", ""),
    ("Interior of a small bakery before dawn, a long counter. Rain begins as he opens the door and steps into the street.", ""),
])
def test_ic_mekanda_yagmur_pencerenin_disinda(yer, yazilan):
    assert k.ic_hava(_KISI + yer) == _KISI + (yazilan or yer)
    assert k.ic_hava(k.ic_hava(_KISI + yer)) == k.ic_hava(_KISI + yer)


@pytest.mark.parametrize("isik, yazilan", [
    ("Late afternoon, soft grey rain light and a warm lamp glow, a palette of mustard and oak brown.",
     "Late afternoon, soft grey light and a warm lamp glow, rain running down the closed window, a palette of mustard and oak brown."),
    ("Dim rainy evening, a warm lamp glow.", "Dim evening, rain running down the closed window, a warm lamp glow."),
    ("Cold snowy morning light.", "Cold morning light, snow falling outside the closed window."), ("Rain light.", "Overcast light, rain running down the closed window."),
    ("Grey rain-filtered light through the window.", "Grey light through the window."), ("A storm lantern light glows.", ""), ("She steps out into the rainy night.", ""), ("Soft light, rain against the glass.", "")])
def test_ic_mekanda_yagmurlu_isik_odaya_yagmur_yagdirmaz(isik, yazilan):
    """31 Aralık, saatçi provası: "soft grey rain light" dükkânın içinde, kadının önünde yağmur çizgileri çizdirdi."""
    dukkan = "A narrow repair shop with a worn oak workbench. A tall window stands on the left. "
    assert k.ic_hava(f"{dukkan}{isik} She smiles.") == f"{dukkan}{yazilan or isik} She smiles."
    assert k.ic_hava(f"{dukkan}{yazilan or isik} She smiles.") == f"{dukkan}{yazilan or isik} She smiles."
    assert k.ic_hava(f"A narrow city street at night. {isik} He runs.") == f"A narrow city street at night. {isik} He runs."


@pytest.mark.parametrize("metin, yeni", [
    ("A restorer with a long silver-streaked black braid, tall.", "A restorer with silver-streaked black hair in one single long braid, tall."),
    ("A girl with a braid.", "A girl with hair in one single braid."), ("A woman with red hair in a long braid.", "A woman with red hair in one single long braid."),
    ("A woman with black hair tied in a thick braid.", "A woman with black hair tied in one single thick braid."),
    ("A woman with long red hair in a single braid.", None), ("A girl with two short black braids.", None), ("A cook with a braid of garlic.", None), ("Her braid swings.", None)])
def test_tek_orgu_iki_orgu_cizilmez(metin, yeni):
    """"With a long black braid" iki yandan sarkan iki örgü çizdirdi."""
    from otonom_denetci import ana_sorulari

    assert k.tek_orgu(metin) == (yeni or metin) and k.tek_orgu(k.tek_orgu(metin)) == (yeni or metin)
    if yeni:
        assert any("braid" in str(x[1]) for x in ana_sorulari(f"{yeni} A yard."))


@pytest.mark.parametrize("metin, yeni", [
    ("A teenage girl with a long black ponytail, a yellow raincoat and blue jeans.", "A teenage girl with long black hair pulled back into a high ponytail, a yellow raincoat and blue jeans."),
    ("A woman with red hair tied back in a tight ponytail, tall.", "A woman with red hair pulled back into a tight high ponytail, tall."),
    ("A woman with blond hair in a low ponytail.", "A woman with blond hair pulled back into a low ponytail."), ("An old sailor with a thin grey ponytail.", "An old sailor with grey hair pulled back into a thin ponytail."),
    ("A girl with two blond ponytails.", None), ("Her ponytail swings behind her.", None), ("A man with long black hair pulled back into a ponytail.", None)])
def test_at_kuyrugu_iki_tutam_cizilmez(metin, yeni):
    """"With a long black ponytail" saçı iki yandan sarkan iki tutama böldü; "pulled back into a high ponytail" tek at kuyruğu verdi."""
    from otonom_denetci import ana_sorulari

    assert k.tek_orgu(metin) == (yeni or metin) and k.tek_orgu(k.tek_orgu(metin)) == (yeni or metin)
    if yeni:
        assert any("two ponytails" in str(x[1]) for x in ana_sorulari(f"{yeni} A yard."))


@pytest.mark.parametrize("olay, yan", [
    ("She runs down the hallway away from the staircase. Full-body tracking shot.", "sol"), ("She runs toward the staircase. Full-body tracking shot.", "sag"),
    ("She backs away from the old clock. Full-body shot.", "sag"), ("She kneels in front of the grandfather clock. Waist-up medium shot.", "sag"),
    ("She kneels in front of the grandfather clock. Wide full-body shot.", "sol"), ("She looks at the grandfather clock. Waist-up medium shot.", "sol")])
def test_kamera_kacilan_ya_da_onunde_durulan_seyin_karsisina_doner(olay, yan):
    """Merdivenden kaçan kadın merdivene koşarken çizildi, saatin önünde diz çökenin arkasında ikinci bir saat vardı."""
    assert k.yan_bakislar(SAATLI, ["She steps in.", olay], [False, True]) == ["", yan]


def test_onunde_durulan_saat_dunya_tarifinde_bir_daha_sayilmaz():
    bas = "A tall clock restorer in her forties. A long hallway, a wide staircase and a tall grandfather clock. The grandfather clock stands on the left, a bench lies on the right."
    olay = "She kneels in front of the grandfather clock. Waist-up medium shot."
    assert k.onundeki(bas, olay) == "clock" and k.onundeki(bas, olay.replace("Waist-up medium", "Wide full-body")) == ""
    assert k.esyasiz_yer(k.yana_donuk_yer(bas), "clock") == "A tall clock restorer in her forties. A long hallway, a wide staircase."
    assert k.esyasiz_yer(bas, "") == bas


@pytest.mark.parametrize("metin, yeni", [
    ("A mountain postwoman in her thirties, sturdy, with green eyes. A road.", "A mountain postwoman of 32 with smooth firm skin, sturdy, with green eyes. A road."),
    ("A lean woman in her 40s with a narrow jaw, brown eyes. A road.", "A lean woman of 46 with a narrow jaw, brown eyes. A road."),
    ("Second character: the inspector, a thin woman in her early forties.", "Second character: the inspector, a thin woman of 41."),
    ("A woman in her 30s with a narrow jaw.", "A woman of 32 with smooth firm skin, a narrow jaw."),
    ("A cook in her late thirties holding a tray, in a fur-lined coat.", "A cook, a woman of 37 with smooth firm skin holding a tray, in a fur-lined coat."),
    ("A village doctor in her forties, slim. A road.", "A village doctor, a woman of 46, slim. A road."), ("A female boxer in her 30s.", "A female boxer of 32 with smooth firm skin."),
    ("Second character: the inspector, a thin doctor in her early forties.", "Second character: the inspector, a thin doctor, a woman of 41."),
    ("A woman in her late thirties, weather-worn face.", None), ("A woman in her forties, short grey hair.", None), ("A lean man in his thirties, tall.", "A lean man of 34, tall."), ("A woman in her forties with a lined face.", None),
    ("A taxi driver in his forties, broad and tall. A road.", "A taxi driver, a man of 50, broad and tall. A road."), ("Second character: the mail clerk, a man in his early 40s with a mustache.", "Second character: the mail clerk, a man of 45 with a mustache."),
    ("A slim young doctor in his thirties with short hair.", None), ("A fisherman in his forties with a short grey beard.", None), ("A roman guard in his late thirties.", "A roman guard, a man of 37."),
    ("A newspaper boy of eleven, thin and quick. A road.", "A newspaper boy, a child of eleven, thin and quick. A road."), ("A girl of 9 in a red coat.", "A girl, a child of 9 in a red coat."),
    ("Second character: the granddaughter, a girl of six with a round face.", None), ("A boy of sixteen, tall.", None), ("A boy of ten or eleven.", None), ("A cowboy of thirteen.", None),
    ("A boxer in her late twenties, muscular.", None), ("A cook in his fifties, round.", None), ("A woman in her forties and her son.", None), ("A red fox runs.", None)])
def test_otuzlu_kirkli_yas_sayiyla_cizdirilir(metin, yeni):
    """"In her thirties" yazan postacı ellisinde, "in his forties" yazan taksici altmışına yakın çizildi. Yaşlı ya da yıpranmış yüzü yazan kahraman olduğu gibi kalır."""
    assert k.yas_sayisi(metin) == (yeni or metin) and k.yas_sayisi(k.yas_sayisi(metin)) == (yeni or metin)


@pytest.mark.parametrize("metin, yeni", [
    ("closed shops, a red neon pharmacy sign and tram wires above.", "closed shops, a red neon pharmacy sign that shows only a cross symbol and tram wires above."),
    ("Wet asphalt, glowing neon shop signs and a noodle stall.", "Wet asphalt, glowing neon pictures of a fish, a star and a teacup on the shopfronts and a noodle stall."),
    ("A yellow taxi and a bench. The yellow taxi stands on the left.", 'A yellow taxi with a roof light that reads "TAXI" and a bench. The yellow taxi stands on the left.'),
    ("An old wooden inn sign creaks.", "An old wooden inn sign that shows only a beer mug creaks."), ("a small bookshop sign, a baker's sign", "a small bookshop sign that shows only an open book, a baker's sign that shows only a loaf of bread"),
    ("painted shop signs, flower boxes", "painted shop signs that show only a loaf of bread, a key and a boot, flower boxes"),
    ("an old wooden signpost, a low wall", "an old wooden signpost with blank arrow boards, a low wall"),
    ("faded posters on the wall and a bench", "faded pictures of a mountain and a ship on the wall and a bench"), ("a movie poster behind the glass", "a picture of a mountain behind the glass"),
    ("a faded poster on the wall now showing a house", None), ("a wanted poster on the door", None), ("posters of old films", None), ("a four-poster bed", None), ("a poster-covered wall", None), ("a gold poster frame", None), ("a wooden signpost with two arrows", None),
    ("A neon sign that reads OPEN.", None), ("A pharmacy sign with a green cross.", None), ("A taxi driver in his forties.", None), ("He stands by a taxi stand.", None), ("A taxi with broken lights.", None),
    ("He waves a peace sign.", None), ("There is a stop sign by the road.", None), ("A sign of rain.", None), ("Under the pharmacy sign he waits.", None)])
def test_tabelada_harf_yerine_resim(metin, yeni):
    """Kuryenin sokağında eczane tabelasında "PAIHIKEN", taksicininkinde her tabelada anlamsız harfler vardı; boyalı tabelada, levhada, afişte de çıktı."""
    assert k.tabela_resmi(metin) == (yeni or metin) and k.tabela_resmi(k.tabela_resmi(metin)) == (yeni or metin)


@pytest.mark.parametrize("metin, yeni", [
    ("a newborn brown foal with a white star on its forehead and long thin legs", "a newborn brown foal with a small irregular patch of white hair on its forehead and long thin legs"),
    ("a black mare with one small white star between her eyes.", "a black mare with one small irregular patch of white hair between her eyes."),
    ("A pirate with a white star on his hat.", ""), ("A clown with a white star on his face.", ""), ("A foal looks up at the white star in the sky.", ""),
    ("a unicorn horse with a glowing star on its forehead", ""), ("a horse with a star-shaped scar on its forehead", ""), ("A horse rider with a white star on his face.", "")])
def test_atin_akitmasi_yildiz_cizilmez(metin, yeni):
    """Taya beş köşeli yıldız çizildi; atın akıtması alnındaki beyaz kıldır."""
    assert k.tabela_resmi(metin) == (yeni or metin)


CIFTCI = "An old farmer in his seventies, with a bushy white mustache, wearing a straw hat, a blue checkered shirt, a navy wool coat and muddy boots."


@pytest.mark.parametrize("olay, cikan", [
    ("He throws his straw hat into the air.", ["hat"]), ("He takes his hat off.", ["hat"]), ("He holds his hat against his chest.", ["hat"]), ("The wind tears his hat from his head.", ["hat"]),
    ("He puts his straw hat on the boy's head.", ["hat"]), ("His hat flies off.", ["hat"]), ("He takes off his coat and wraps it around the boy.", ["coat"]), ("He drapes his coat over her shoulders.", ["coat"]),
    ("He hands the boy his coat.", ["coat"]), ("He holds his hat to his head in the wind.", []), ("He puts his hat on his head.", []), ("He pulls his coat over his shoulders.", []),
    ("His hat falls over his eyes.", []), ("His coat trails behind him.", []), ("He lifts his hat.", []), ("He throws the hat back on his head.", []), ("He looks at the hat on the table.", []), ("He holds his hat in the strong wind.", []),
    ("He grips his hat against the wind and runs.", []), ("He holds his hat in place with one hand.", []), ("He twists his hat between his fingers.", ["hat"]), ("He holds his hat in both hands.", ["hat"]),
    ("He covers the sleeping boy with his coat.", ["coat"]), ("He wraps him up in his warm coat.", ["coat"]), ("He covers his face with his coat.", []), ("He ties his coat around the boy's waist.", ["coat"])])
def test_ustunden_cikan_giysi_taninir(olay, cikan):
    assert k.cikardigi(CIFTCI, "", olay) == cikan and k.cikardigi(CIFTCI, "the boy, a boy of seven in a hat and a coat.", olay) == []


@pytest.mark.parametrize("olay, yeni", [
    ("The snowman wraps his scarf around the cat.", "The snowman wraps his red wool scarf around the cat."), ("He puts his hat on the cat.", "He puts his black top hat on the cat.")])
def test_verilen_atki_ve_sapka_rengiyle_yazilir(olay, yeni):
    """Tarifinden düşen atkının rengi de düşüyordu: kedinin boynundaki kırmızı atkı başka renkte çizilebilirdi (1 Ocak)."""
    bas = "A small snowman with a carrot nose, wearing a red wool scarf and a black top hat. A street."
    kim, olan, _ = k.cikani_yaz(bas, olay, "the cat, a small grey kitten.")
    assert olan.startswith(yeni) and len(kim) < len(bas)


@pytest.mark.parametrize("tarif, ad, kalan", [
    (CIFTCI, "hat", CIFTCI.replace("a straw hat, ", "")), (CIFTCI, "coat", CIFTCI.replace(", a navy wool coat", "")), ("A man in a grey flat cap and a brown wool vest.", "cap", "A man in a brown wool vest."),
    ("A man wearing a red cap.", "cap", "A man."), ("He wears a navy wool coat, a red knitted cap and gold glasses.", "cap", "He wears a navy wool coat and gold glasses."),
    ("a tall man with a grey moustache, grey trousers and a flat dark green cap.", "cap", "a tall man with a grey moustache, grey trousers."), ("A man in a coat.", "cap", "A man in a coat.")])
def test_giysisiz_yalniz_o_parcayi_cikarir(tarif, ad, kalan):
    assert k.giysisiz(tarif, ad) == kalan


def test_sapkasini_atanin_basi_acik_cizilir():
    """Çiftçi şapkasını havaya atarken başında ikinci bir şapka kaldı."""
    bas = f"{CIFTCI} A small mountain farm at sunrise."
    atar = k.sahne_promptu(bas, "He throws his straw hat into the air. Mist swirls. Full-body shot, 35mm lens.", "Film look.")
    assert "into the air. The head of the farmer is bare. Mist swirls." in atar and "wearing a blue checkered shirt" in atar and "a small mountain farm" in atar.lower()
    yurur = k.sahne_promptu(bas, "He walks to the well. Full-body shot, 35mm lens.", "Film look.")
    assert "wearing a straw hat" in yurur and "is bare" not in yurur
    ikili = k.sahne_promptu(bas, "The boy waves his cap. Full-body shot, 35mm lens.", "Film look.", ikinci="the boy, a boy of seven with a red cap and a grey sweater.")
    assert "The head of the boy is bare." in ikili and "waves his red cap." in ikili and ikili.count("red cap") == 1 and "a straw hat" in ikili
    veren = k.sahne_promptu(bas, "He puts his straw hat on the boy's head. Full-body shot, 35mm lens.", "Film look.", ikinci="the boy, a boy of seven with a grey sweater and brown trousers.")
    assert "The head of the farmer is bare." in veren and "own clothes" not in veren


def test_sapkasini_atanin_klip_metninde_sapkasi_giyili_yazmaz():
    """İlk karede başı açık olan çiftçinin klip metni "wearing a straw hat" derse şapka başına geri konur."""
    from otonom_hareket import hareket_metni

    yer = "A small mountain farm at sunrise. The red barn stands on the left, the stone well lies on the right."
    sahneler = [f"{CIFTCI} {yer} {o} Full-body shot, 35mm lens. Film look." for o in ("He walks to the well.", "He throws his straw hat into the air.")]
    yurur, atar = hareket_metni(sahneler).values()
    assert "wearing a straw hat" in yurur and "wearing a straw hat" not in atar and "blue checkered shirt" in atar and "throws his straw hat" in atar


@pytest.mark.parametrize("tarif, tur", [
    ("The captain, an old grey cat with one eye.", "cat"), ("A fluffy yellow chick.", "chick"), ("A newborn calf with a pink nose.", "newborn calf"), ("A brown wolf cub.", "wolf cub"),
    ("A baby elephant calf.", ""), ("A small seal pup.", ""), ("The young man, a wolf at heart.", "")])
def test_gercek_beden_isiyle_anilan_ve_yavru(tarif, tur):
    beden = k.gercek_beden(tarif)
    assert (f"A real living {tur} photographed" in beden) if tur else not beden


@pytest.mark.parametrize("olay, yeni", [
    ("He lifts the lost boy up to the platform clock and the lost boy wipes the snow.", "He holds the lost boy high in both arms, the lost boy's feet far off the ground, next to the platform clock, and the lost boy wipes the snow."),
    ("He scoops the boy up into his arms, and the coat swings.", "He holds the boy high in both arms, the boy's feet far off the ground, and the coat swings."),
    ("He lifts him up, laughing.", "He holds him high in both arms, his feet far off the ground, laughing."),
    ("He lifts the lost boy onto his shoulders and they laugh.", "He carries the lost boy sitting high on his shoulders and they laugh."),
    *((x, x) for x in ("He lifts the boy's chin with one finger.", "He lifts the boy onto the horse.", "He lifts the lantern up to the boy.", "He lifts the lost boy.", "He picks up the pace and the boy follows."))])
def test_kaldirilan_cocuk_bir_kez_cizilir(olay, yeni):
    """"He lifts the lost boy up" çocuğu iki kez çizdirdi: biri yerde, öteki başsız havada."""
    bas, cocuk = "A railway guard in his fifties, tall and lean, wearing a navy coat. A snowy station at dusk.", "the lost boy, a boy of seven with curly black hair."
    assert k.kaldirdigi_yaz(bas, olay, cocuk) == yeni
    if olay != yeni:
        assert yeni in k.sahne_promptu(bas, f"{olay} Full-body shot, 35mm lens at eye level.", "", ikinci=cocuk) and "feet" not in k.kaldirdigi_yaz(bas, olay, cocuk, yakin=True)
    assert k.kaldirdigi_yaz(bas, "He lifts the kitten up to his face.", "the kitten, a small grey kitten.") == "He lifts the kitten up to his face."


def test_balik_kahramana_kol_bacak_istenmez():
    """Sudan sıçrayan sazana insan bacağı ve eli çizildi, havuzdaki sazan suyun üstünde durdu, yan portresi insan gibi dik çıktı."""
    bas = "A red and white koi carp with long whiskers. A clear garden pond in autumn, smooth stones."
    ana = k.ana_prompt(bas, ["The koi swims."], "")
    sahneler = [k.sahne_promptu(bas, f"The koi leaps out of the water. {olcek}", "") for olcek in ("Full-body shot, 35mm lens.", "Waist-up medium shot, 50mm lens.", "Close-up of its face.")]
    assert ana.startswith("Underwater photograph taken inside the pond, below the surface: the bright surface shimmers overhead and water surrounds the whole body of the carp. A red")
    assert "Underwater scene taken inside the sea, below the surface: water" in k.ana_prompt("A blue whale. A dark sea at night.", ["The whale swims."], "Pixar animation look.")
    for metin in (ana, *sahneler):
        assert not re.search(r"\blimbs?\b|\bshoulders\b|\bchest\b|weight shifting", metin)
    assert "the tail is outside the frame" in sahneler[1] and "seen exactly from the side" in k.ikinci_prompt("the koi, a red koi.", "")
    assert "every limb clearly visible" in k.sahne_promptu("A tall woman in a red coat. A quiet garden.", "She runs. Full-body shot, 35mm lens.", "")


@pytest.mark.parametrize("bas, suda", [
    ("A great white shark. A dark ocean floor with a sunken ship under the waves.", True), ("A dolphin with a scarred back. A blue lagoon with white sand.", True),
    ("A giant blue whale. A sky of pink clouds above a sleeping city.", False), ("A blue whale. A calm ocean at dawn, a small fishing boat.", False),
    ("A goldfish with a torn fin. A round glass bowl on a kitchen table.", False), ("A fish seller of fifty. A market by the sea.", False), ("A whale rider, a girl of ten. The ocean.", False),
    ("A pale grey dolphin with white scars. The open sea near a rocky strait, a black steamship with one tall smoking funnel and steep green hills.", False)])
def test_suda_yasayan_yalniz_su_dunyasinda_suya_konur(bas, suda):
    assert k._suda(bas).startswith("Underwater photograph") == suda


@pytest.mark.parametrize("bas, cumle", [
    ("A pale grey dolphin with white scars. The open sea near a rocky strait, a black steamship and steep green hills.", "The dolphin swims at the surface of the sea, its back and dorsal fin above"),
    ("A young bottlenose dolphin. A shallow sandy beach, low blue waves. The open sea lies on the right.", "The dolphin swims at the surface of the sea, its back and dorsal fin above"),
    ("A blue whale. A calm ocean at dawn, a small fishing boat.", "The whale swims at the surface of the ocean, its head and back above"),
    ("A whale. A sea of clouds above the mountains.", ""), ("A giant blue whale. A sky of pink clouds above a sleeping city.", ""), ("A goldfish. A bowl of water on a table.", ""),
    ("A dolphin trainer of thirty. A bay with boats.", ""), ("A mackerel shark. A market by the sea.", "")])
def test_gemili_denizde_yunus_yuzeyde_yuzer(bas, cumle):
    """Gemili denizde yunus suyun üstünde yatan şişmiş bir balon gibi çizildi, kumsalda karaya vurdu."""
    ana = k.ana_prompt(bas, ["The boat passes."], "")
    assert ana.startswith(cumle) and ("swims at the surface" in ana) is bool(cumle)


CAMBAZ = "A tightrope walker in his thirties, compact and muscular, wearing a pink silk tunic. A thick hemp rope stretched high across the giant waterfall, dark rocks."


@pytest.mark.parametrize("bas, olay, ip", [
    (CAMBAZ, "He walks along the rope with a long balance pole held across his body.", "rope"), (CAMBAZ, "He stands in the middle of the rope and lights the stove.", "rope"),
    (CAMBAZ, "The tightrope walker balances carefully on one foot on the rope.", "rope"), (CAMBAZ, "He crosses the rope slowly.", "rope"),
    ("A young acrobat with red hair. A circus tent at night, a thin steel wire strung high above the ring.", "She dances on the wire with a paper umbrella.", "wire"),
    ("A young acrobat with red hair. Two towers in the clouds, a steel cable hangs between them.", "She walks slowly, step by step, along the thin cable.", "cable"),
    (CAMBAZ, "He looks down past his feet at the foaming water.", ""), (CAMBAZ, "He steps from the rope onto the grassy cliff.", ""),
    ("A sailor of forty in a striped shirt. The wet deck of an old ship, ropes and barrels.", "He stands on the rope and shouts.", ""),
    ("A small grey squirrel. A black wire stretched between two poles.", "The squirrel runs along the wire.", ""),
    ("A boy of nine. A garden, a rope tied between two trees.", "The boy runs across the garden to the rope.", "")])
def test_gerili_ipteki_kahraman_ana_karede_ipe_basar(bas, olay, ip):
    """İp cambazı ana karede ipin yanında havada duruyordu, bütün sahneler o duruşu kopyaladı."""
    assert k.ip_ustunde(bas, [f"{olay} Wide full-body shot, 35mm lens."]) == ip
    ana = k.ana_prompt(bas, [f"{olay} Wide full-body shot, 35mm lens."], "")
    assert (f"stands on the {ip} with both feet, the {ip} running straight under the soles." in ana) is bool(ip) and ("under the soles" in ana) is bool(ip)


@pytest.mark.parametrize("metin, yeni", [
    ("A young doctor with a thin sunburnt face, a rough dark beard.", "A young doctor with a thin suntanned face, a rough dark beard."), ("His face is badly sunburnt.", "His face is suntanned."),
    ("A farmer with sunburned skin and a sun-burnt nose.", "A farmer with suntanned skin and a suntanned nose."), ("An old sunburnt fisherman.", "An old suntanned fisherman."),
    ("A climber with wind-burned cheeks.", "A climber with weathered cheeks."), ("He walks over the sunburnt grass.", None), ("The sunburnt hills glow behind the woman.", None),
    ("He rubs cream on his sunburn.", None)])
def test_gunes_yanigi_yuzu_kirmiziya_boyamaz(metin, yeni):
    """"A thin sunburnt face": alnı, burnu, yanağı kırmızı lekelerle kaplandı, ana karede yüz kıpkırmızı boyandı."""
    assert k.benzetmesiz(metin) == (yeni or metin) and k.benzetmesiz(metin, True) == metin


@pytest.mark.parametrize("metin, yeni", [
    (f"{CAMBAZ} He sits on the rope beside the iron stove and cracks an egg.", "He kneels on one knee on the rope beside the iron stove and cracks an egg."),
    (f"{CAMBAZ} The tightrope walker sits down on the taut rope and rests.", "The tightrope walker kneels on one knee on the taut rope and rests."),
    (f"{CAMBAZ} He sits calmly on the rope.", "He kneels calmly on one knee on the rope."), (f"{CAMBAZ} A bird sits near the rope.", ""),
    ("A boy of nine in a red shirt. A garden with a swing under an old tree. He sits on the rope swing.", ""),
    ("A black crow with a grey beak. A wire stretched between two poles. The crow sits on the wire.", ""),
    ("A boy of nine in a red shirt. A steel cable stretched over the valley and a small red cabin. He sits on the cable car roof.", "")])
def test_ipte_oturan_cambaz_diz_coker(metin, yeni):
    """"He sits on the rope and cracks an egg": cambaz ipin üstünde, havada oturdu; birinde üçüncü bacağı çıktı."""
    sonuc = k.benzetmesiz(metin)
    assert sonuc.endswith(yeni) if yeni else sonuc == metin


BOTTAKI, YUZUCU = "A young doctor with a rough beard, wearing a torn white shirt.", "A young woman of twenty, wearing a dark blue swimsuit and a red cap."
MANS = f"{YUZUCU} The open English Channel in the nineteen-twenties, cold grey waves and a small tugboat."


@pytest.mark.parametrize("bas, olaylar, cumle", [
    (f"{BOTTAKI} A small grey inflatable boat with one patched sail in the middle of the Atlantic.", ["He squeezes a small fish in a cloth."], "stands inside the boat"),
    (f"{BOTTAKI} A calm grey lake at dawn, a wooden rowing boat and thick fog.", ["He rows the boat through the fog."], "stands inside the boat"),
    (f"{BOTTAKI} A wooden raft on the open ocean, a torn sail and two barrels.", ["He sleeps on the raft."], "stands on the raft"),
    (f"{BOTTAKI} A long canoe on a wide brown river, green jungle on both sides.", ["He paddles the canoe."], "sits inside the canoe"),
    (MANS, ["She swims through the high waves.", "She shakes her head at the men on the tugboat.", "She keeps swimming."], "swims in the open sea"),
    (MANS, ["She stands on the tugboat.", "She swims.", "She laughs."], ""),
    (f"{BOTTAKI} A calm grey lake at dawn, a wooden rowing boat and thick fog.", ["He looks at the fog."], ""),
    (f"{BOTTAKI} A small fishing village, boats on the beach and the sea.", ["He sits in the boat and mends a net."], ""),
    (f"{BOTTAKI} The wet deck of an old ship on the stormy sea.", ["He pulls a rope."], ""), (f"{BOTTAKI} A gravy boat on a kitchen table, a bowl of water.", ["He eats."], ""),
    (f"{YUZUCU} A coral reef under the warm sea, bright fish.", ["She swims over the coral."], ""), (f"{YUZUCU} A bright swimming pool.", ["She swims fast."], ""),
    ("A black cat with green eyes. A small boat on a calm lake.", ["The cat sits in the boat."], "")])
def test_kiyisiz_suyun_ortasindaki_kahraman_suda_dikilmez(bas, olaylar, cumle):
    """Okyanustaki botun kahramanı ana karede botun yanında, diz boyu suda ayakta duruyordu; açık denizi geçen yüzücü de öyle."""
    ana = k.ana_prompt(bas, [f"{x} Wide full-body shot, 35mm lens." for x in olaylar], "")
    assert ((f"The character {cumle}" in ana) if cumle else not re.search(r"The character (?:stands|sits|swims)\b", ana)), ana


@pytest.mark.parametrize("bas, olay, zemin", [
    ("A pale grey dolphin. The open sea near a rocky strait, a black steamship.", "The dolphin leaps out of the water.", "water"),
    ("A young doctor with a dark beard. A small grey rubber boat in the middle of the Atlantic under a wide sky.", "He squeezes a small fish in a cloth.", "water"),
    ("A swimmer of twenty in a red cap. A cold grey bay at dawn, a small tugboat.", "She swims through the high waves.", "water"),
    ("A girl in a red coat. A cobbled square by the open sea, white houses.", "She runs across the square.", "ground"),
    ("A skater of sixteen in a white dress. A frozen lake in the mountains, clear blue ice.", "She glides across the ice.", "ground"),
    ("A sailor of forty. The wet deck of a ship on the stormy sea.", "He pulls the rope.", "ground")])
def test_tepeden_karede_denizin_ortasinda_zemin_sudur(bas, olay, zemin):
    """Açık denizdeki yunusa, sandaldaki adama tepeden bakan kareden "the ground fills the whole background" isteniyordu."""
    metin = k.sahne_promptu(bas, f"{olay} High-angle wide full-body shot, 35mm lens.", "")
    assert f"The {zemin} fills the whole background." in metin


def test_isiyle_anilan_hayvan_sahnede_isiyle_taninir():
    import otonom_kapak as kapak

    bas = "The captain, an old grey cat with one eye, wearing a blue jacket. The captain has a torn left ear. A foggy harbor at dawn."
    ozne = otonom_hareket._ozne(bas)
    assert k.adlari(bas) == ["cat", "captain"] and all(ozne.match(x) for x in ("The captain jumps down.", "The old cat yawns.")) and not ozne.match("The bell rings.")
    assert kapak._arkadan("The camera follows from behind the captain.", k.adlari(bas)) and not kapak._arkadan("Seen from behind the glass.", k.adlari(bas))
    assert k._ad(bas) == "cat" and "captain" in k._ozel_ad(bas) and k._dunya(k._cumleler(bas)) == ["A foggy harbor at dawn."]


def test_tabela_resmi_cizilen_metinde(tmp_path, monkeypatch):
    cizimler = _yan_cizim(monkeypatch)
    k.kareleri_uret([re.sub(r"(?<=\. )(?=[A-Z])", "A red neon pharmacy sign glows above. ", x, count=1) for x in YAN_SAHNELER], 16, 32, 42, 1, str(tmp_path), "cpu")
    assert sum("pharmacy sign that shows only a cross symbol glows" in x[0] for x in cizimler) >= 2 and all(len(x[0]) <= k.PROMPT_HARF for x in cizimler)


_SURUCU = "A retired tram driver of seventy-eight, stooped, with white hair. A tram depot, a wide door and a red tram. "


@pytest.mark.parametrize("tarif, olaylar, yeni", [
    (_SURUCU, ["He opens the door.", "He sits in the tram and rubs his knee."], "A male retired tram driver of seventy-eight, stooped"),
    (_SURUCU, ["She opens the door.", "Her hand rests on the lamp."], "A female retired tram driver of seventy-eight, stooped"),
    (_SURUCU, ["He opens the door.", "She sits in the tram."], ""), (_SURUCU, ["The driver opens the door.", "The driver sits in the tram."], ""),
    (_SURUCU.replace("driver", "driver in his seventies"), ["He opens the door.", "He sits in the tram."], ""),
    (_SURUCU.replace("A retired tram driver", "A fisherman"), ["He opens the door.", "He sits in the tram."], ""),
    (_SURUCU.replace("A retired tram driver", "A German pilot"), ["He opens the door.", "He sits in the tram."], "A male German pilot of seventy-eight, stooped"),
    (_SURUCU.replace("A retired tram driver of seventy-eight", "A young red fox"), ["He opens the door.", "He sits in the tram."], "")])
def test_tarifte_yazmayan_cins_zamirden_yazilir(tarif, olaylar, yeni):
    """Ana görsel yalnız tariften çizilir: orada cinsi yazmayan sürücüyü model istediği gibi çizebilir."""
    sahneler = [f"{tarif}{o} Waist-up medium shot." for o in olaylar]
    sonuc = k.cinsini_yaz(sahneler)
    assert all(x.startswith(yeni) for x in sonuc) and [x.replace(" male", "").replace(" female", "") for x in sonuc] == sahneler if yeni else sonuc == sahneler


@pytest.mark.parametrize("olay, ek", [("The navigator shakes his head.", "A male Polynesian"), ("The navigator takes off her necklace.", "A female Polynesian"), ("The navigator wipes his brow.", "A Polynesian"),
                                      ("The navigator hugs his grandson.", "A Polynesian")])
def test_torunu_hep_yaninda_olan_kahramanin_cinsi_yazilir(olay, ek):
    """Yıldız okuyan kılavuz (1 Ocak): her sahnede torunu da var, cinsi yazılmıyordu; ana görsel yalnız tariften çizilir. "his brow" torununki de olabilir."""
    bas = "A Polynesian navigator of seventy-three, long white hair, wearing a bark cloth wrap and a shell necklace. A canoe at dusk."
    torun = "Second character: the grandson, a restless boy of twelve, wearing a grass skirt."
    assert k.cinsini_yaz([f"{bas} {torun} The grandson waves. {olay}", f"{bas} {torun} The grandson rows."])[0].startswith(ek)


def test_insanin_metninde_post_ve_tuy_gecmez(tmp_path, monkeypatch):
    """"Hair, fur or feathers" sözü sihirbazın portresinde başına tüy, yeninin ucuna kürk çizdirdi. Hayvan kahramanda söz durur."""
    cizimler = _yan_cizim(monkeypatch)
    k.kareleri_uret(YAN_SAHNELER, 16, 32, 42, 1, str(tmp_path), "cpu")
    insan = [x[0] for x in cizimler]
    assert not any("fur or feathers" in x for x in insan) and sum("clothes and hair" in x for x in insan) >= 4
    cizimler.clear()
    k.kareleri_uret([x.replace("A girl of seven, small and slim,", "A young red fox with a white chest") for x in YAN_SAHNELER[:2]], 16, 32, 42, 1, str(tmp_path), "cpu")
    assert sum("clothes, hair, fur or feathers" in x[0] for x in cizimler) >= 2
    assert k.postlu("The fox licks her clothes and hair.", False) == "The fox licks her clothes and hair."


def test_yas_sayisi_yalniz_cizilen_metinde(tmp_path, monkeypatch):
    """Denetçi ve ölçek kahramanı kendi tarifinden okur: "in her thirties" onun insan olduğunu da söyler."""
    from otonom_denetci import ana_sorulari

    cizimler, sorulan = _yan_cizim(monkeypatch), []

    def denetci(cihaz):
        return lambda gorsel, soru: [sorulan.append(x) or (1.0 if x[2] is True else 0.0) for x in soru]

    s = [x.replace("A girl of seven, small and slim,", "A tall woman in her thirties") for x in YAN_SAHNELER[:2]]
    k.kareleri_uret(s, 16, 32, 42, 1, str(tmp_path), "cpu", denetci=denetci)
    assert any("woman of 32 with smooth firm skin" in x[0] for x in cizimler) and not any("in her thirties" in x[0] for x in cizimler)
    assert all(x in sorulan for x in ana_sorulari(k.yerlere_ayir(s)[1]))


KAMYONLU = ("A mail carrier in her thirties. A narrow mountain road, a wooden snow fence and a red mail truck with a round side mirror. "
            "The red mail truck stands on the left, a snow fence lies on the right.")


@pytest.mark.parametrize("olay, esya", [
    ("She sits behind the steering wheel inside the red mail truck. Medium close-up.", "truck"), ("She sleeps in the truck. Medium close-up.", "truck"),
    ("She wipes the frost off the round side mirror of the truck. Close-up shot of her face.", "truck"), ("She opens the truck's back door. Waist-up medium shot.", "truck"),
    ("She sits behind the steering wheel inside the red mail truck. Wide full-body shot.", ""), ("She walks past the truck. Waist-up medium shot.", ""),
    ("She looks in fear at the truck. Waist-up medium shot.", ""), ("She stops in the snow near a fence and the truck. Waist-up medium shot.", ""),
    ("She points in anger at a man behind the truck. Waist-up medium shot.", ""), ("She waits in the truck stop. Waist-up medium shot.", ""),
    ("She climbs into the truck and shuts the door. Medium close-up.", "truck"), ("She leans out of the truck window. Medium close-up.", "truck"),
    ("She laughs in the truck stopping at the fence. Medium close-up.", "truck")])
def test_icine_binilen_arac_arkada_ikinci_kez_durmaz(olay, esya):
    """Kamyonun direksiyonundaki postacının arkasında aynı kırmızı kamyon bir daha duruyordu."""
    assert k.onundeki(KAMYONLU, olay) == esya
    if esya:
        assert k.yan_bakislar(KAMYONLU, ["She steps in.", olay], [False, True]) == ["", "sag"]


def test_uzun_tarifli_arac_dunya_tarifinden_cikar():
    assert k.esyasiz_yer(k.yana_donuk_yer(KAMYONLU), "truck") == "A mail carrier in her thirties. A narrow mountain road, a wooden snow fence."


@pytest.mark.parametrize("olay, yeni", [
    ("She wipes the side mirror of the truck. Close-up shot of her face.", "She wipes the side mirror of the small red mail truck. Close-up shot of her face."),
    ("The dog sits on the seat inside the red truck. Medium close-up.", "The dog sits on the seat inside the small red mail truck. Medium close-up."),
    ("She pulls the truck's door and looks at the truck. Medium close-up.", "She pulls the small red mail truck's door and looks at the truck. Medium close-up."),
    ("She sits in a truck. Medium close-up.", None), ("She laughs in the snow. Medium close-up.", None)])
def test_dunyadan_cikan_aracin_rengini_olay_soyler(olay, yeni):
    """Kamyon dünya tarifinden çıkınca rengi de gidiyordu: sahne yalnız "the truck" diyorsa başka renkte çizilebilirdi."""
    assert k.esyali_olay(KAMYONLU.replace("a red mail truck", "a small red mail truck"), olay, "truck") == (yeni or olay)
    assert k.esyali_olay(KAMYONLU, olay, "") == olay and k.esyali_olay("A cook. A road.", olay, "truck") == olay


def test_aracin_icinde_baslayan_film_yana_donuk_baslar(tmp_path, monkeypatch):
    """İlk sahne yeri karşıdan tanıtır; kahraman aracın içindeyse karşıdaki araç yine ikinci kez görünürdü."""
    cizimler = _yan_cizim(monkeypatch)
    sahneler = [f"{KAMYONLU} {olay} Photorealistic film still." for olay in
                ("She sits behind the steering wheel inside the red mail truck. Medium close-up.", "She laughs in the snow. Wide full-body shot.")]
    assert k.kareleri_uret(sahneler, 16, 32, 42, 1, str(tmp_path), "cpu")["donuk"][0]
    ilk = next(x[0] for x in cizimler if "shows the place behind the action" in x[0])
    assert "steering wheel inside the red mail truck" in ilk and "a red mail truck" not in ilk


def test_sonradan_giyilen_esya_ana_kareye_konmaz():
    """İkinci sahnede takılan eldiven ana karede iki elde birden çizildi, boksör ip atlarken bile onunla kaldı."""
    eldiven, bas = "the red glove, an old cracked red leather boxing glove.", "A boxer with a shaved head. A basement gym."
    assert k.elde_tasinir(bas, ["She hits the bag.", "She pulls the red glove onto her hand."], eldiven)
    assert not k.elde_tasinir(bas, ["She wears the red glove.", "She hits the bag."], eldiven)
    assert not k.elde_tasinir("A king with a gold crown. A hall.", ["He sits.", "He nods."], "the gold crown, a heavy crown.")


@pytest.mark.parametrize("olay, tasinir", [("He crawls face-down along the silver aluminum ladder toward the hole.", True), ("Lying face-down on the ladder, he grips the collar.", True),
                                           ("He lies flat on his stomach on top of the silver aluminum ladder.", True),
                                           ("He climbs the ladder to the roof.", False), ("He stands beside the ladder.", False), ("He crawls along the wall beside the ladder.", False)])
def test_ustune_yatilan_merdiven_ana_kareye_dik_konmaz(olay, tasinir):
    """Ana karede dik çizilen merdiven buzdaki sahneye öyle geçti (224. deneme)."""
    assert k.elde_tasinir("A man in a navy coat. A frozen lake.", ["He walks.", olay], "the ladder, a long, silver aluminum ladder with scratched metal rungs") is tasinir
    assert k.ustune_yatilir("the ladder, a long, silver aluminum ladder with scratched metal rungs", ["He walks.", olay]) is tasinir
    foto = k.nesne_prompt("the ladder, a long ladder.", "Film still.", tasinir)
    assert ("lies flat on the floor" in foto) is tasinir and ("from a slight angle" in foto) is not tasinir


@pytest.mark.parametrize("nesne, olay, tasinir", [
    ("the red balloon, a shiny round red balloon on a long white string", "It holds the string of the red balloon.", True), ("the paper boat, a palm-sized boat folded from newspaper", "He holds the paper boat.", True),
    ("the toy car, a red tin car", "He holds the toy car up.", True), ("the model ship, a wooden model ship with canvas sails", "She lifts the model ship.", True), ("the toy car, a red tin car", "He looks at the toy car.", False),
    ("the brass lever, a hand-sized lever with a round knob", "He grips the brass lever.", False), ("the glowing rock, a walnut-sized blue rock", "She holds the glowing rock.", True),
    ("the hot air balloon, a huge striped balloon with a paper flag", "He holds the rope of the hot air balloon.", False), ("the balloon, a hot air balloon with a red ribbon", "He holds the balloon.", False), ("the wooden boat, a long blue boat", "He holds the wooden boat by its rope.", False)])
def test_oyuncak_boyu_esya_ana_kareye_konmaz(nesne, olay, tasinir):
    """Kırmızı balon taşıt sayılıp ana karede robotun kafasına bağlandı, balonsuz sahneye ve portresine de geçti."""
    bas = f"A small tin robot with a red scarf. {DUNYA}."
    assert k.elde_tasinir(bas, ["It walks.", olay], nesne) is tasinir
    assert ("key object" in k.ana_prompt(bas, ["It walks.", olay], "Film.", nesne)) is not tasinir


@pytest.mark.parametrize("nesne, olay, tasinir", [
    ("the bread dough, a round pale ball of dough", "She kneads the bread dough on the wooden table.", True), ("the thin white bandage, a cotton strip", "She is wrapping the thin white bandage around the wing.", True),
    ("the rusty metal box, a small box", "He hauls the rusty metal box upward from the mud.", True), ("the fishing net, a green net", "He mends the fishing net.", True),
    ("the rowing boat, a long blue boat", "He hauls the rowing boat onto the sand.", False), ("the oak table, a long table", "She polishes the oak table.", False),
    ("the violin, a dark mahogany violin", "He plays a gentle lullaby, the violin tucked under his chin.", True), ("the oil lamp, a brass lamp", "The oil lamp is pressed against her chest.", True),
    ("the oil lamp, a brass lamp", "The oil lamp is balanced on a wall.", False),
    ("the glass of water, a clear glass", "He leans toward the glass of water.", False), ("the iron stove, a small stove", "She wraps a shawl around the iron stove.", False),
    # Yerini değiştiren, bulunan, biçilen ve aletin kendisi olan eşya (1 Ocak, on sekiz el işi filmi)
    ("the razor, a folding steel razor", "He shaves the old man's cheek with the razor.", True), ("the saddle, a brown leather saddle", "He puts the saddle on the horse.", True),
    ("the glove, a single red knitted glove", "He finds the glove in the snow.", True), ("the wedding dress, a white lace dress", "She cuts a loose thread on the wedding dress.", True),
    ("the lamp, a green glass lamp", "She places the lamp on the sill.", True), ("the lamp, a green glass lamp", "She places her hand on the lamp.", False),
    ("the stone statue, a marble statue", "He lays flowers near the stone statue.", False), ("the clock tower, a tall brick tower", "He finds the clock tower in the fog.", False),
    ("the lantern, a brass lantern", "A woman with the lantern walks past.", False), ("the key, a long iron key", "He opens the gate with the key.", True)])
def test_elde_islenen_esya_ana_kareye_konmaz(nesne, olay, tasinir):
    """Yoğrulan hamur ana karede arkadaki masada da durdu, ilk sahnede iki hamur çizildi (201. deneme)."""
    assert k.elde_tasinir(f"A tall woman in a green dress. {DUNYA}.", ["She walks.", olay], nesne) is tasinir


@pytest.mark.parametrize("kahraman, olay, soz", [
    ("A newspaper boy of eleven, wearing a cap", "His inky finger slides across the page. Extreme close-up of his finger, 100mm macro lens.", "The hand in the shot is the small, smooth hand of a child."),
    ("A ten-year-old girl in a coat", "She cups both hands. Macro shot of her hands holding the coin.", "The hands in the shot are the small, smooth hands of a child."),
    ("A newspaper boy of eleven, wearing a cap", "Macro insert shot of the coin on the ground.", ""), ("A man of forty in a coat", "Macro shot of his hands.", ""),
    ("A newspaper boy of eleven, wearing a cap", "He rubs his hands. Full-body shot, 35mm lens.", "")])
def test_cocugun_eli_yakin_planda_cocuk_eli(kahraman, olay, soz):
    """On bir yaşındaki çocuğun gazeteyi gösteren parmağı kıllı bir yetişkin eli çıktı: ayrıntı planında kahramanın tarifi yazılmıyor."""
    metin = k.sahne_promptu(f"{kahraman}. {DUNYA}.", olay, "Film look.", k.KIMLIK)
    assert (soz in metin) if soz else "of a child" not in metin


@pytest.mark.parametrize("kahraman, nesne, tasinir", [
    ("A newspaper boy of eleven, wearing a cap", "the newspaper, a folded newspaper", True), ("A bell ringer in a black coat", "the brass bell, a hand bell", True),
    ("A lantern keeper with a brass lantern", "the brass lantern, a small lantern", False), ("A man with a gold watch", "the gold watch, a round watch", False)])
def test_isin_adindaki_esya_kahramanin_ustunde_sayilmaz(kahraman, nesne, tasinir):
    """"A newspaper boy": gazete kahramanın tarifinde geçiyor sanılıp ana kareye konuyordu."""
    assert k.elde_tasinir(f"{kahraman}. {DUNYA}.", ["He walks.", f"He holds {nesne.split(',')[0]}."], nesne) is tasinir


BALIKCI = ("A fish seller in his fifties, short and round, with a thick black mustache, wearing a white undershirt, a long blue rubber apron and yellow rubber boots. "
           "A quiet harbor with wooden stalls. Bright sun, turquoise and yellow palette.")
MUFETTIS = "the tax inspector, a tall thin man of forty with slicked blond hair, wearing a tight brown suit and a green tie."


def test_iki_kisilik_sahne_herkesi_kendi_giysisiyle_anar():
    genis = k.sahne_promptu(BALIKCI, "The fish seller and the tax inspector laugh on a crate. Wide full-body shot.", "Film look.", k.KIMLIK, MUFETTIS)
    assert genis.startswith("Two men act in this shot, each only in his own clothes: the fish seller in a white undershirt, a long blue rubber apron and yellow rubber boots, "
                            "the tax inspector with slicked blond hair in a tight brown suit and a green tie. ")
    yakin = k.sahne_promptu(BALIKCI, "The tax inspector writes in a notebook and the fish seller waves both arms. Waist-up medium shot.", "Film look.", k.KIMLIK, MUFETTIS)
    assert yakin.startswith("Two men act in this shot") and "boots" not in yakin.split(". ")[0] and len(yakin) <= k.PROMPT_HARF


@pytest.mark.parametrize("olay, ikinci, bas", [
    ("The tax inspector takes off his brown suit and throws it on the crate. Wide full-body shot.", MUFETTIS, BALIKCI),      # giysi çıkıyor
    ("He laughs loudly. Wide full-body shot.", "", BALIKCI),
    ("The fish seller chases the seagull. Wide full-body shot.", "the seagull, a large white seagull with a yellow beak.", BALIKCI),
    ("The tax inspector writes. Wide full-body shot.", "the tax inspector, a tall thin man of forty.", BALIKCI),              # giysisi yazılmamış
    ("The tax inspector follows it. Wide full-body shot.", MUFETTIS, "A small red fox with a white chest. A snowy forest. Pale light.")])
def test_iki_kisilik_cumle_gereksiz_yerde_yazilmaz(olay, ikinci, bas):
    assert "each only in" not in k.sahne_promptu(bas, olay, "Film look.", k.KIMLIK, ikinci)


@pytest.mark.parametrize("olay, yazilir", [
    ("The tax inspector points at the boat. Wind pulls at his suit.", True), ("The tax inspector pulls his suit tighter and shivers.", True),
    ("The fish seller lays his palm on the inspector's brown suit.", True), ("His hands grip the inspector's suit.", True),
    ("The tax inspector puts both hands into the pockets of his suit.", True),
    ("The tax inspector takes off his brown suit.", False), ("The tax inspector wraps his suit tight around the fish seller.", False),
    ("The tax inspector lays his arm on the crate and hands the suit to the fish seller.", False)])
def test_ustunde_kalan_giysi_iki_kisilik_cumleyi_dusurmez(olay, yazilir):
    """"Wind pulls at her coat" giysi değiştiriyor sanıldı: annesiyle oğlunun sahnesinde kimin ne giydiği yazılmadı (29 Aralık)."""
    assert ("each only in" in k.sahne_promptu(BALIKCI, f"{olay} Wide full-body shot.", "Film look.", k.KIMLIK, MUFETTIS)) == yazilir


_KAPTAN, _NINE = "A ferry captain in her forties with short curly red hair, wearing a navy coat. A wet deck.", "the grandmother, a small old woman with white hair, wearing a purple cardigan."


@pytest.mark.parametrize("bas, ikinci, olay, yeni", [
    (_KAPTAN, _NINE, "She kneels in front of the grandmother and wraps a blanket around her shoulders. The grandmother holds the bench. She smiles.",
     "The ferry captain kneels in front of the grandmother and wraps a blanket around her shoulders. The grandmother holds the bench. She smiles."),
    (_KAPTAN, _NINE, "Slowly she lifts the grandmother. She turns.", "Slowly the ferry captain lifts the grandmother. The ferry captain turns."),
    (_KAPTAN, _NINE, "Rain falls. Her hands grip the wheel. She looks up.", "Rain falls. Her hands grip the wheel. The ferry captain looks up."),
    (BALIKCI, MUFETTIS, "He pushes the crate toward the tax inspector.", "The fish seller pushes the crate toward the tax inspector."),
    # "A young doctor": cinsini tarif değil sahnedeki zamir söyler
    ("A young doctor in a white coat with short black hair. A bright ward.", "the patient, an old man of seventy, wearing striped pajamas.", "He lifts the patient onto the bed.",
     "The young doctor lifts the patient onto the bed."),
    ("A young doctor in a white coat with short black hair. A bright ward.", "the patient, an old man of seventy, wearing striped pajamas.", "She lifts the patient onto the bed.", None),
    ("A robot with a dented copper body. A yard.", "the boy, a boy of ten in a red sweater.", "He lifts the boy.", None),
    # İkinci özneyse sonraki zamir onun da olabilir; cinsler ayrıysa ya da ikinci yoksa zamir karışmaz; özel ada "the" gelmez
    (_KAPTAN, _NINE, "The old grandmother sits and she drinks. She smiles.", None), (_KAPTAN, "the son, a boy of eleven with black hair.", "She lifts the son.", None),
    (_KAPTAN, "", "She steers the ferry.", None), (_KAPTAN, "the rescue dog, a brown dog with a red collar.", "She pats the rescue dog.", None),
    ("Zeynep, a woman in her forties, wearing a navy coat. A wet deck.", _NINE, "She lifts the grandmother.", None)])
def test_ayni_cinsten_iki_kiside_kahraman_adiyla_yazilir(bas, ikinci, olay, yeni):
    """"She kneels in front of the grandmother" ikincinin tarifinden hemen sonra geliyordu: kaptan ayakta kaldı, büyükanne diz çöktü (29 Aralık)."""
    assert k.kahramani_adiyla(bas, olay, ikinci) == (yeni or olay)


@pytest.mark.parametrize("bas, ikinci, basi", [
    ("A clock restorer in her forties, wearing a mustard yellow wool cardigan. A dark hallway. Cold light.",
     "the caretaker, a gaunt bald man of seventy, wearing a long black coat and white gloves.",
     "A woman and a man act in this shot, each only in their own clothes: the clock restorer in a mustard yellow wool cardigan, the caretaker with a bald head in a long black coat and white gloves. "),
    ("A young woman with red hair. She wears a green apron. A narrow bakery. Warm light.", "the postwoman, a tall woman with short hair, a navy blue jacket and a leather bag.",
     "Two women act in this shot, each only in her own clothes: the young woman with red hair in a green apron, the postwoman with short hair in a navy blue jacket"),
    ("An old lighthouse keeper in his seventies, wearing a dark navy sweater. A stone tower. Pale light.", "the shepherd boy, a ten-year-old boy with short brown hair, a green wool vest.",
     "A man and a boy act in this shot, each only in his own clothes: the old lighthouse keeper in a dark navy sweater, the shepherd boy with short brown hair in a green wool vest"),
    ("A boy of ten with curly hair, wearing a red sweater. A kitchen. Warm light.", "his mother, a woman in her thirties with long black hair, wearing a green dress.",
     "A boy and a woman act in this shot, each only in their own clothes: the boy with curly hair in a red sweater, his mother with long black hair in a green dress. "),
    ("A bride of twenty-five with red curls, wearing a white wedding dress. A church. Soft light.", "the groom, a tall man of thirty, wearing a black suit and a white shirt.",
     "A woman and a man act in this shot, each only in their own clothes: the bride with red curls in a white wedding dress, the groom in a black suit and a white shirt. ")])
def test_iki_kisilik_cumlenin_kisileri(bas, ikinci, basi):
    ad = re.match(r"(?:the|his) ([\w ]+)", ikinci)[1]
    metin = k.sahne_promptu(bas, f"The {ad} laughs loudly. Wide full-body shot.", "Film look.", k.KIMLIK, ikinci)
    assert metin.startswith(basi)


@pytest.mark.parametrize("bas,ikinci,once,sonra", [
    ("A girl of seven, wearing a yellow raincoat.", "the father, a man in his 30s, wearing a grey t-shirt.", "Dad lifts her over the puddle, Daddy laughs.", "The father lifts her over the puddle, the father laughs."),
    ("A girl of seven, wearing a yellow raincoat.", "the grandmother, an old woman, wearing a shawl.", "She hugs Grandma. Her Granny smiles.", "She hugs the grandmother. Her grandmother smiles."),
    ("A lighthouse keeper, a man in his 70s, wearing a navy blue sweater.", "the captain, a man in his 50s, wearing a dark coat.", "The sailor shakes the keeper's hand.", "The captain shakes the keeper's hand."),
    # Eşyanın tarifindeki "child's" kişi sayılmaz
    ("An elderly shoemaker, a man in his 70s, wearing an apron. Key object: the boot, a small red child's boot.", "the little girl, a 6-year-old girl, wearing a yellow coat.",
     "He slips the boot onto the child's foot.", "He slips the boot onto the little girl's foot.")])
def test_ikinci_kisi_aile_ve_meslek_adiyla_da_odur(bas, ikinci, once, sonra):
    assert k.ikinciyi_adiyla(f"{bas} {once}", ikinci) == f"{bas} {sonra}"


@pytest.mark.parametrize("tarif, basi", [
    ("A female boxer in her late twenties, muscular, with a shaved head, wearing a purple top.", " with a shaved head"), ("A gaunt bald man of seventy, wearing a black coat.", " with a bald head"),
    ("A woman with her head shaved, wearing a robe.", " with a shaved head"), ("A boy with a buzz cut, wearing a shirt.", " with a buzz cut"),
    ("A bald eagle keeper, a man in his forties with short grey hair, wearing a green vest.", " with short grey hair"), ("A girl with two brown braids, wearing a coat.", " with two brown braids"),
    ("A nurse with a tight blond bun, wearing a dress.", " with a tight blond bun"), ("A little girl of six with brown pigtails, wearing a coat.", " with brown pigtails"),
    ("An old man with short grey hair and a thick white beard, wearing a coat.", " with short grey hair"), ("A man with a bald head and a long red beard, wearing a kilt.", " with a bald head"),
    ("An explorer, a woman in her 20s, freckled face, red braid, wearing a shirt.", " with a red braid"), ("A woman, auburn afro, wearing a coat.", " with an auburn afro"),
    ("the little girl, a 6-year-old girl, two brown pigtails, wearing a yellow coat.", " with two brown pigtails"), ("the boy, a small boy, one long black braid, wearing a vest.", " with one long black braid"),
    ("the baker, an old man eating a bun, wearing an apron.", ""), ("A woman wearing a coat with a braid on the sleeve.", "")])
def test_iki_kisilik_cumle_kazinmis_basi_soyler(tarif, basi):
    assert k._basi(tarif) == basi


@pytest.mark.parametrize("metin, yeni", [
    ("A motorcycle rider with a black braid and a scar on her chin. A road.", "A motorcycle rider with a black braid and a thin pale healed scar on her chin. A road."),
    ("A soldier with a small scar across his left cheek. A field.", "A soldier with a small pale healed scar across his left cheek. A field."),
    ("A girl. A yard. Second character: the captain, a tall man with a scar above his eye, a blue coat.",
     "A girl. A yard. Second character: the captain, a tall man with a thin pale healed scar above his eye, a blue coat."),
    ("A woman with a fresh red scar on her cheek. A bar.", ""), ("A boy with a scar shaped like a star on his forehead. A yard.", ""),
    ("An adult penguin with a small scar across its white belly. Ice.", ""), ("A man in a grey coat. A cliff with a scar in the rock. He runs.", ""),
])
def test_yara_izi_taze_yarik_gibi_cizilmez(metin, yeni):
    assert k.yara_yaz(metin) == (yeni or metin) and k.yara_yaz(k.yara_yaz(metin)) == (yeni or metin)


DALGIC = "A deep-sea diver in his forties with a grey-flecked beard, wearing a black wetsuit. A sunken wooden ship on a sandy seabed."


@pytest.mark.parametrize("bas, olay, yuzer", [
    (DALGIC, "The diver swims toward the ship and sweeps his lamp along the planks. Wide full-body shot.", "diver"),
    ("A freediver in her twenties, wearing a blue wetsuit and long fins. A coral reef.", "She dives down along the reef wall. Wide full-body shot.", "freediver"),
    (DALGIC, "He opens a rusted chest with both hands. Wide full-body shot.", ""), (DALGIC, "He swims up fast. Close-up of the face.", ""),
    (DALGIC, "A grey shark swims behind him. Wide full-body shot.", ""), (DALGIC, "He swims over the wreck. High-angle wide full-body shot.", ""),
    ("A swimmer in her twenties, wearing a red swimsuit. An indoor pool.", "She swims fast. Wide full-body shot.", ""),
    ("A mermaid with a green tail. A coral reef.", "She swims toward the light. Wide full-body shot.", ""),
    ("A red koi. A deep pond.", "The koi swims under the surface. Wide full-body shot.", ""),
])
def test_suyun_altinda_yuzen_insan_ayakta_durmaz(bas, olay, yuzer):
    """Dalgıç ana görseldeki gibi dik durdu, paletinin biri kumda kaldı."""
    m = k.sahne_promptu(bas, olay, "Film look.")
    assert (f"The {yuzer} is swimming, seen from the side: the body lies level" in m) if yuzer else "is swimming, seen from the side" not in m


_KURYE = "A young courier in his twenties, wearing an orange jacket. A dark alley."


@pytest.mark.parametrize("bas, olay, cikan, kose", [
    (_KURYE, "He runs up the stone stairway, one hand on the rail. Wide full-body shot, 35mm lens at eye level.", "courier", "right"),
    (_KURYE, "He climbs the steep wooden steps from right to left. Full-body shot.", "courier", "left"),
    (_KURYE, "He jumps off the fallen bicycle and runs up the stairs. Wide shot.", "courier", "right"),
    (_KURYE, "He carries the crate up the narrow stairs. Wide shot.", "courier", "right"),
    ("A horse rider in a red coat. A yard.", "The rider climbs the stairs, a scarf flying behind him. Wide shot.", "rider", "right"),
    (_KURYE, "He climbs down the stairs. Wide shot.", "", ""), (_KURYE, "He runs up to the stairs. Wide shot.", "", ""),
    (_KURYE, "He carries the lamp up to the stairs. Wide shot.", "", ""), (_KURYE, "He climbs the iron ladder. Wide shot.", "", ""),
    (_KURYE, "He climbs the wall over the steps. Wide shot.", "", ""), (_KURYE, "He looks up the stairs. Wide shot.", "", ""),
    (_KURYE, "He climbs the spiral staircase. Wide shot.", "", ""), (_KURYE, "The old woman climbs the stairs. Wide shot.", "", ""),
    (_KURYE, "He climbs the stairs. Close-up of his face.", "", ""), (_KURYE, "He climbs the stairs. Wide shot from behind.", "", ""),
    (_KURYE, "He runs up the stairs. Wide shot, the camera following him.", "", ""),
    (_KURYE, "He climbs the stairs. High-angle wide full-body shot.", "", ""),
    ("A small orange cat. A house.", "The cat climbs the stairs. Wide shot.", "", ""),
    ("Two brothers in red coats. A house.", "The brothers climb the stairs. Wide shot.", "", ""),
])
def test_merdiveni_cikan_yandan_cizilir(bas, olay, cikan, kose):
    """Merdiven arkada yükselince "runs up the stairs" kameraya doğru inen biri gibi çizildi."""
    m = k.sahne_promptu(bas, olay, "Film look.")
    assert (f"to the upper {kose} corner of the frame. The {cikan} climbs it toward the upper {kose}, the face in profile" in m) if cikan else "Side view of the staircase" not in m
    assert k.merdiven_cikan(bas, olay, "Film look.") == cikan


def test_merdiveni_iki_kisi_cikinca_yazim_degismez():
    ikinci = "the old woman, a woman in her seventies with a red shawl"
    assert "Side view of the staircase" not in k.sahne_promptu(_KURYE, "He climbs the stairs with the old woman. Wide shot.", "Film look.", ikinci=ikinci)


@pytest.mark.parametrize("metin, yeni", [
    ("A diver in his forties with a grey-flecked beard, wearing a black wetsuit. A seabed.", "A diver in his forties with dark brown hair, a grey-flecked beard, wearing a black wetsuit. A seabed."),
    ("A man in his early forties with a lean build, a short salt-and-pepper beard and brown eyes. He wears a coat.",
     "A man in his early forties with a lean build, dark brown hair, a short salt-and-pepper beard and brown eyes. He wears a coat."),
    ("A girl. A yard. Second character: the smith, a man in his thirties with grey stubble, a leather apron.",
     "A girl. A yard. Second character: the smith, a man in his thirties with dark brown hair, grey stubble, a leather apron."),
    ("A man in his forties with a shaved head and a grey beard. A dock.", ""), ("A man in his late thirties, salt-and-pepper hair cropped short, grey beard. A dock.", ""),
    ("An old man in his seventies with a short grey beard. A pier.", ""), ("A man in his forties with a black beard. A dock.", ""),
    ("A man in his forties, tall. He has short black hair and a grizzled beard. A dock.", ""),
])
def test_kir_sakalli_kirklik_adam_altmislik_cizilmez(metin, yeni):
    assert k.kir_sakalli_sac(metin) == (yeni or metin) and k.kir_sakalli_sac(k.kir_sakalli_sac(metin)) == (yeni or metin)


_BAYKUS, _BAYKUSLU = "An old owl with ragged white feathers and amber eyes. A ruined city square.", "the boy, a boy of twelve in a brown cloak"


@pytest.mark.parametrize("olay, yeni", [
    # Baykuşun ve kartalın gerçek senaryolarındaki cümleler: ikisinde de kuşun göğsünden kol ve el çıkmıştı
    ("It steadies its broken wing, touching the mirror one final time, sealing the new destiny.",
     "It leans forward with both wings folded at its sides, the tip of its beak touching the mirror one final time, sealing the new destiny."),
    ("The owl gently places the boy on a flat stone ledge, its talons releasing him as a golden glow rises.",
     "The boy stands on a flat stone ledge beside the owl, both wings of the owl folded at its sides, as a golden glow rises."),
    ("The owl gently puts him onto the roof.", "The boy stands on the roof beside the owl, both wings of the owl folded at its sides."),
    ("The owl steadies the boy as the bridge sways.", "The boy stands close beside the owl, both wings of the owl folded at its sides, as the bridge sways."),
    ("The owl pulls the thick rope with all its strength.",
     "The owl steps backward with both wings folded at its sides, the thick rope held in its beak with all its strength."),
    ("The owl hops down and pulls the frayed rope loose.",
     "The owl hops down with both wings folded at its sides, the frayed rope held in its beak."),
    ("The owl gently lays a letter on the stone.", "The owl bends down with both wings folded at its sides and lays a letter on the stone with its beak."),
    ("The owl pushes the glass door open.", "The owl leans its feathered shoulder against the glass door with both wings folded at its sides, the door standing half open."),
    ("The owl hops closer and picks up the coin while the boy holds the lamp.",
     "The owl hops closer with both wings folded at its sides, the coin held in its beak, while the boy holds the lamp."),
    ("The owl carries a lit oil lamp across the square, feathers ruffled by the wind.",
     "The owl walks across the square with both wings folded at its sides, a lit oil lamp held in its beak, feathers ruffled by the wind."),
    ("The owl grabs the end of the red ribbon and pulls.", "The owl stands with both wings folded at its sides, the end of the red ribbon held in its beak, and pulls."),
    ("The owl lifts the lid of the treasure chest.", "The owl stands with both wings folded at its sides, the lid of the treasure chest held in its beak."),
    ("The owl picks up a stone and drops it.", "The owl stands with both wings folded at its sides, a stone held in its beak, and drops it."),
    ("The owl raises its left wing and holds the lamp.", "The owl raises its left wing, the lamp held in its beak."),        # açık kanada kapalı yazılmaz
    ("The owl pulls the rope, wings spread wide.", "The owl steps backward, the rope held in its beak, wings spread wide."),
    ("The owl offers a silver ring.", "The owl stands with both wings folded at its sides, a silver ring held in its beak."),
    ("The owl drops down, pulling the silver feather free.",
     "The owl drops down with both wings folded at its sides, the silver feather held in its beak."),
    # "Held tight in its beak, pulling it across" zırhlı kartalın göğsünden yumruk çıkardı; geri adım atınca çıkmadı (28 Aralık)
    ("The owl drags the iron chain across the bridge.", "The owl steps backward across the bridge with both wings folded at its sides, the iron chain held in its beak."),
    ("The owl drags a small wooden sled up the hill.",
     "The owl steps backward up the hill with both wings folded at its sides, a small wooden sled in front of it, the pull rope of the sled held in its beak."),
    ("The owl pulls the bucket up the well.", "The owl steps backward with both wings folded at its sides, the bucket held in its beak."),       # kuyudan çıkan kova, kuş değil
    ("The owl pulls the curtain down over the window.", "The owl steps backward with both wings folded at its sides, the curtain held in its beak."),
    ("The owl holds the door shut.", "The owl stands with both wings folded at its sides, its feathered shoulder against the door, the door closed."),
    ("The owl tugs at the wire.", "The owl steps backward with both wings folded at its sides, the wire held in its beak."),
    ("The owl pulls the door open.", "The owl leans its feathered shoulder against the door with both wings folded at its sides, the door standing half open."),
    ("The owl hops closer and pulls it open.", "The owl hops closer with both wings folded at its sides, its feathered shoulder against it, it standing half open."),
    ("The owl picks up the key from the stone.", "The owl stands with both wings folded at its sides, the key held in its beak."),
    ("The owl lifts the letter up.", "The owl stands with both wings folded at its sides, the letter held in its beak."),
    ("It pushes the pebble over the ice.", "It leans forward with both wings folded at its sides, the tip of its beak touching the pebble as it slides over the ice."),
    ("The owl leans in, touching the boy on the shoulder.", "The owl leans in with both wings folded at its sides, its head lowered onto the boy's shoulder."),
    ("The owl taps him on the left shoulder.", "The owl stands beside him with both wings folded at its sides, its head lowered onto his left shoulder."),      # gagasını sürünce oğlanın elini tuttu
    ("The owl touches the boy's back.", "The owl stands beside the boy with both wings folded at its sides, its head lowered onto the boy's back."),
    ("The owl touches the horse's neck.", "The owl leans forward with both wings folded at its sides, the tip of its beak touching the horse's neck."),
    ("The owl sits on the old man's arm, touching his chest.", "The owl sits on the old man's arm with both wings folded at its sides, its head resting against his chest."),
    ("The owl perches on the boy's shoulder. It touches his cheek.", "The owl perches on the boy's shoulder. It leans forward with both wings folded at its sides, its head resting against his cheek."),   # omuzdaki kuş yanında durmaz
    ("The owl gently strokes the old man's cheek.", "The owl stands beside the old man with both wings folded at its sides, its head resting against the old man's cheek."),
    ("The owl touches the button on the wall.", "The owl leans forward with both wings folded at its sides, the tip of its beak touching the button on the wall."),
    *((x, "") for x in ("The boy pulls the rope.", "The owl holds the key in its beak.", "The owl grips the branch with its talons.", "The owl holds still on the branch.",
                        "The owl holds the boy's gaze.", "The owl gives the boy a slow nod.", "It lifts its wing toward the horizon.", "The owl pushes through the snow.",
                        "The owl flies over the roof, carrying the letter.", "The owl shifts its flight. It pulls the rope.", "The owl lifts the boy higher.",
                        "The owl lays on the soft grass.", "The owl picks up the pace.",
                        "The owl touches down on the ledge.", "The owl grips the slick stone, its talons scraping.",
                        # Kendi uzvunu gagasına almaz (28 Aralık, uçtan uca denemesi)
                        "The owl raises one wing to shield the nest.", "The owl lifts one leg.", "The owl lifts a wing.", "The owl places one foot on the stone.",
                        "The owl raises a claw.", "The owl pulls the injured wing close.", "The owl holds the pose.", "The owl raises the alarm.", "It holds both wings out.",
                        "The owl touches the ground.", "The owl lifts two broad wings toward the sun.")),
])
def test_kus_isini_gagasiyla_yapar(olay, yeni):
    """Kuş "tutunca", "dokununca", "itince" göğsünden tüylü bir insan kolu çıktı (28 Aralık, gerçek çizim)."""
    assert k.kusun_isi(_BAYKUS, olay, "Photorealistic film.", _BAYKUSLU) == (yeni or olay)
    assert k.kusun_isi(_BAYKUS, yeni or olay, "Photorealistic film.", _BAYKUSLU) == (yeni or olay), "ikinci geçişte değişmez"


_OGLAN, _YANDAKI = "A boy of twelve in a brown wool vest. A narrow old street.", "the owl, a large brown owl with golden eyes and mottled feathers."
_KAPALI = "with both wings folded at its sides"


@pytest.mark.parametrize("olay, yeni", [
    ("The owl pulls the thick rope while the boy watches.", f"The owl steps backward {_KAPALI}, the thick rope held in its beak, while the boy watches."),
    ("The owl holds a small key and the boy reaches for it.", f"The owl stands {_KAPALI}, a small key held in its beak, and the boy reaches for it."),
    ("The boy kneels and the owl touches his shoulder.", f"The boy kneels and the owl stands beside him {_KAPALI}, its head lowered onto his shoulder."),
    ("He looks up when the owl taps the window.", f"He looks up when the owl leans forward {_KAPALI}, the tip of its beak touching the window."),
    ("The boy smiles and the owl drags the chain away.", f"The boy smiles and the owl steps backward {_KAPALI}, the chain held in its beak."),
    # Kapıyı, zili çalan, işaret eden, ip atan, karı kazan, el sallayan baykuşun altısında da insan eli çıktı (28 Aralık, gerçek çizim)
    ("The owl knocks on the old wooden door.", f"The owl leans forward {_KAPALI}, the tip of its beak touching the old wooden door."),
    ("The owl rings the small brass bell on the wall.", f"The owl leans forward {_KAPALI}, the tip of its beak touching the small brass bell on the wall."),
    ("The owl points at the open window in the tower and hoots.", f"The owl stands {_KAPALI}, its head and beak turned toward the open window in the tower, and hoots."),
    ("The owl hops closer, pointing at the map.", f"The owl hops closer {_KAPALI}, its head and beak turned toward the map."),
    ("The owl throws a rope to the boy.", f"The owl stands beside the boy {_KAPALI}, a rope held in its beak."),
    ("The owl shows the boy an old map.", f"The owl stands beside the boy {_KAPALI}, an old map held in its beak."),
    ("The owl digs a small key out of the snow.", f"The owl stands {_KAPALI}, a small key held in its beak."),
    ("The owl waves goodbye to the boy.", "The owl stretches one wide wing out to the side, its long flight feathers spread."),
    ("The owl raises one wing and waves goodbye.", "The owl raises one wing."),
    ("The owl knocks three times on the door.", f"The owl leans forward {_KAPALI}, the tip of its beak touching the door."),
    # "The owl keeps with both wings folded" kalıyordu
    ("The owl keeps holding the key.", f"The owl stands {_KAPALI}, the key held in its beak."),
    ("The owl begins to slowly pull the rope.", f"The owl steps backward {_KAPALI}, the rope held in its beak."),
    # İş oğlanınsa oğlanda kalır: anahtar baykuşun gagasına geçiyordu
    *((x, "") for x in ("The owl watches the boy holding a key.", "The owl stands beside the boy holding a lit lantern.", "The owl hears someone knocking on the door.", "The owl watches him pulling the rope.",
                        "The owl waits behind the man opening the door.", "The owl sees the boy sitting on the wall holding a key.", "The owl follows the man pointing at the old map.", "The owl stands still, its head pointing at the tower.")),
    ("The owl holds a key beside the boy holding a lantern.", f"The owl stands {_KAPALI}, a key held in its beak beside the boy holding a lantern."),
    ("The owl offers the boy a silver ring.", f"The owl stands beside the boy {_KAPALI}, a silver ring held in its beak."),
    ("The boy leaves and the owl waves back.", "The boy leaves and the owl stretches one wide wing out to the side, its long flight feathers spread."),
    *((x, "") for x in ("The owl knocks over the glass.", "The owl knocks the glass off the table.", "The owl rings the alarm.", "The bell rings and the owl wakes.", "The owl points its beak at the door.",
                        "The owl points with one wing toward the tower.", "The boy points at the owl.", "The owl throws the stone into the river.", "The owl shows him the hidden door.",
                        "The owl digs a hole.", "The owl digs in the snow.", "The owl rides the waves.", "The boy waves at the owl.")),
    # "The owl opens the heavy wooden door": kapıya insan kolu uzandı; kitap ve kutu açarken çıkmadı (28 Aralık)
    ("The owl opens the heavy wooden door.", f"The owl leans its feathered shoulder against the heavy wooden door {_KAPALI}, the door standing half open."),
    ("The owl opens the door of the old tower for the boy.", f"The owl leans its feathered shoulder against the door of the old tower {_KAPALI}, the door standing half open for the boy."),
    ("The owl hops closer, closing the gate.", f"The owl hops closer {_KAPALI}, its feathered shoulder against the gate, the gate closed."),
    *((x, "") for x in ("The owl opens the old book.", "The owl opens its wings.", "The owl opens a tiny box.", "The door opens.", "The boy opens the door for the owl.", "The owl closes in on the door.")),
    ("The owl takes the small key from the boy's hand.", f"The owl stands {_KAPALI}, the small key held in its beak."),         # anahtarı göğsünden çıkan elle aldı (28 Aralık)
    ("The owl catches the falling key.", f"The owl stands {_KAPALI}, the falling key held in its beak."),
    ("The owl takes the letter to the old tower.", f"The owl walks to the old tower {_KAPALI}, the letter held in its beak."),
    ("The owl takes the old man's hat.", f"The owl stands {_KAPALI}, the old man's hat held in its beak."),
    ("The owl takes the boy's hand.", f"The owl stands beside the boy {_KAPALI}, its head lowered onto the boy's hand."),      # elini gagasına almaz
    *((x, "") for x in ("The owl takes a slow step toward the boy.", "The owl takes flight.", "The owl takes its place on the wall.", "The owl takes a long look at the boy.",
                        "The owl catches the boy's eye.", "The owl catches the moonlight.", "The owl takes the stairs.", "The boy takes the owl home.")),
    # "The owl gives the letter to the boy": mektubu göğsünden çıkan iki tüylü elle uzattı (28 Aralık, gerçek çizim)
    *((x, f"The owl stands beside the boy {_KAPALI}, the letter held in its beak.") for x in (
        "The owl gives the letter to the boy.", "The owl gently hands the boy the letter.", "The owl picks up the letter and gives it to the boy.")),
    ("The owl brings him a small silver key on a string.", f"The owl stands beside him {_KAPALI}, a small silver key on a string held in its beak."),
    ("The owl hands the boy's hat back to him.", f"The owl stands beside him {_KAPALI}, the boy's hat held in its beak."),
    ("The owl gives the letter to the boy on the bridge, its eyes glowing.", f"The owl stands beside the boy on the bridge {_KAPALI}, the letter held in its beak, its eyes glowing."),
    ("The owl hops closer and gives him the letter.", f"The owl hops closer {_KAPALI}, the letter held in its beak."),
    ("The boy kneels as the owl offers it to him.", f"The boy kneels as the owl stands beside him {_KAPALI}, holding it in its beak."),
    ("The owl steadies its broken wing and gives him the ring.", f"The owl stands {_KAPALI}, the ring held in its beak."),
    ("The owl spreads its wings and gives him the ring.", "The owl spreads its wings, the ring held in its beak."),        # açık kanada kapalı yazılmaz
    *((x, "") for x in ("The owl gives a slow nod to the boy.", "The owl offers its wing to the boy.", "The owl brings its head close to the boy.", "The boy hands the letter to the owl.",
                        "The owl passes the gate to the garden.", "The owl brings the boy to the river.", "The owl brings warmth to the boy.", "The owl brings the light to the village.",
                        "The owl flies down and gives him the letter.", "The boy gives the owl the letter.")),
    *((x, "") for x in ("The boy pulls the rope while the owl watches.", "He holds the owl against his chest.", "The owl lands on the boy's arm.", "The owl and the boy pull the rope together.",
                        "The owl drops a silver key into the boy's open palm.", "The boy opens the door and the owl flies in.", "He pulls the rope.")),
])
def test_ikinci_karakter_kus_da_isini_gagasiyla_yapar(olay, yeni):
    """Oğlanın yanındaki baykuş ipi "çekince" yerine ikinci bir çocuk çizildi, anahtarı "tutunca" göğsünden yumruk çıktı (28 Aralık, gerçek çizim)."""
    son = "Photorealistic film."
    assert k.kuslarin_isi(_OGLAN, olay, son, _YANDAKI) == (yeni or olay) == k.kuslarin_isi(_OGLAN, yeni or olay, son, _YANDAKI)
    assert (yeni or olay) in k.sahne_promptu(_OGLAN, f"{olay} Full-body shot, 35mm lens.", son, ikinci=_YANDAKI)
    assert k.kuslarin_isi(_OGLAN, olay, "Pixar style animation.", _YANDAKI) == olay


@pytest.mark.parametrize("olay", [
    "The boy holds the owl in his arms.", "The boy carries the owl through the snow.", "He holds the owl close to his chest.", "The boy opens the cage and lifts the owl out.",
    "The boy pulls the owl from the net.", "The boy gently holds the small owl in both hands.", "The boy pushes his owl toward the window.", "The boy smiles and lifts one tired owl.",
])
def test_kusu_tutan_insan_kusa_donusmez(olay):
    """"The boy walks through the snow with both wings folded at its sides, the owl held in its beak": "boy carries the" kuşun sıfatı sanılıyordu (28 Aralık)."""
    son = "Photorealistic film."
    assert k.kuslarin_isi(_OGLAN, olay, son, _YANDAKI) == olay == k.kuslarin_isi(_BAYKUS, olay, son, "the boy, a boy of twelve in a brown wool vest.")
    assert "beak" not in k.sahne_promptu(_OGLAN, f"{olay} Full-body shot, 35mm lens.", son, ikinci=_YANDAKI)


_KEDI = "the grey cat, a skinny grey cat with one torn ear and green eyes."


@pytest.mark.parametrize("olay, ikinci, yeni", [
    ("He breaks a bread roll in half for the grey cat. The cat stretches its neck and sniffs his fingers.", _KEDI, "He holds out a small piece of bread to the grey cat. The cat {}."),
    ("He holds out a small piece of fish to the grey cat. The cat sniffs the fish.", _KEDI, "He holds out a small piece of fish to the grey cat. The cat {}."),
    ("He feeds the grey cat a piece of bread.", _KEDI, "He holds out a piece of bread to the grey cat. The cat {}."),
    ("He offers a sausage to the grey cat, and the cat cautiously takes it.", _KEDI, "He holds out a sausage to the grey cat, and the cat {}."),
    ("He kneels, tearing a loaf of bread into pieces for the cat. The cat eats the bread.", _KEDI, "He kneels, holding out a small piece of bread to the cat. The cat {}."),
    ("He opens his hands and gives the cat a small sardine. The cat takes it.", _KEDI, "He opens his hands and holds out a small sardine to the cat. The cat {}."),
    ("He holds out a biscuit. It creeps closer and licks his hand while snow falls.", _KEDI, "He holds out a biscuit. The cat {} while snow falls."),
    ("He offers the grey cat a chicken leg. The cat sniffs it.", _KEDI, "He holds out a chicken leg to the grey cat. The cat {}."),      # iki sözcüklü yiyecek bölünmez
    ("He tears the bread into pieces and feeds the grey cat.", _KEDI, "He holds out a small piece of bread to the grey cat. The cat {}."),
    ("He breaks the bread and gives it to the cat while it rains.", _KEDI, "He holds out a small piece of bread to the cat while it rains. The cat {}."),
    ("He offers the grey cat a fish. The cat runs away.", _KEDI, ""),                              # kendi işi olan kedi oturtulmaz
    ("He offers the grey cat a fish. It leaps onto the wall.", _KEDI, ""),
    ("He gives his sister a cake. The cat takes a nap.", _KEDI, ""),
    ("He offers the grey cat a roll of tape. The cat sniffs it.", _KEDI, ""),
    ("He holds out his hand. The cat sniffs his fingers.", _KEDI, ""),                              # yiyecek yok
    ("He offers a sausage to the stray dog. The dog sniffs it.", "the stray dog, a large shaggy grey dog with brown eyes.", ""),      # köpek zaten doğru çiziliyor
    ("He breaks the bread. The cat sleeps on the wall.", _KEDI, ""),
    ("He holds out a piece of cheese. The cat jumps off the wall and sniffs it.", _KEDI, ""),        # atlayan kedi oturtulmaz
    ("He holds out the fish. The cat puts its paw on it.", _KEDI, ""),
    ("He holds the grey cat in his arms and offers it a biscuit. The cat sniffs it.", _KEDI, ""),
    ("He gives the cat a fish-shaped toy. The cat sniffs it.", _KEDI, ""),
    ("The cat takes the fish and runs away.", _KEDI, "The cat runs away, the fish held in its mouth."),        # oturtulmaz, balık da patisinde kalmaz
])
def test_uzatilan_yiyecegi_kedi_patisiyle_tutmaz(olay, ikinci, yeni):
    """Kedi ekmeği insan gibi iki koluyla tuttu, balığı koluyla aldı (28 Aralık, üç karede üç); patileri yerde otururken burnunu uzatması yazılınca çıkmadı.
    "Breaks ... in half for the cat" yazan oğlanın ekmeği yine kedinin iki elinde çıktı: yiyeceği o uzatır."""
    son = "Photorealistic film."
    yeni = yeni.format("sits with both front paws on the ground, its tail curled around them, and lifts its nose to his hand") or olay
    assert k.kuslarin_isi(_OGLAN, olay, son, ikinci) == yeni == k.kuslarin_isi(_OGLAN, yeni, son, ikinci)
    assert k.kuslarin_isi(_OGLAN, olay, "Pixar style animation.", ikinci) == olay


def test_yemegi_yiyen_kahramansa_da_patisiyle_tutmaz():
    kedi = "sits with both front paws on the ground, its tail curled around them, and lifts its nose to the biscuit."
    for olay in ("He gives a biscuit to the girl.", "He gives the girl a biscuit."):            # yiyecek artık kızda
        assert k.kuslarin_isi(_OGLAN, f"{olay} The cat sniffs it.", "Photorealistic film.", _KEDI) == f"{olay} The cat {kedi}"
    olay = "An old man holds out a piece of fish to the kitten. The kitten sniffs it."
    assert k.kuslarin_isi("A small orange kitten with green eyes. A street.", olay, "Photorealistic film.", "the old man, a baker of seventy with a white beard.") == (
        "An old man holds out a piece of fish to the kitten. The kitten sits with both front paws on the ground, its tail curled around them, and lifts its nose to his hand.")


def test_ikinci_kus_kahramanin_isini_almaz():
    kopek, son = "A brown farm dog with a red collar. A farm yard.", "Photorealistic film."
    assert k.kuslarin_isi(kopek, "It pulls the rope while the owl watches.", son, _YANDAKI) == (             # "it" köpektir
        "It leans back with all four paws on the ground, the rope held in its teeth, while the owl watches.")
    assert k.kuslarin_isi(_OGLAN, "It pulls the rope.", son, _YANDAKI) == f"It steps backward {_KAPALI}, the rope held in its beak."                # oğlan "it" değildir
    assert k.kuslarin_isi(_BAYKUS, "The boy smiles as the owl gently places the girl on the ledge.", son, "the girl, a girl of six.") == (
        "The boy smiles as the girl stands on the ledge beside the owl, both wings of the owl folded at its sides.")
    assert k.kuslarin_isi(_OGLAN, "The robot holds a lantern.", son, "the robot, a small copper robot.") == "The robot holds a lantern."


@pytest.mark.parametrize("ikinci, ad, ortu", [
    (_YANDAKI, "owl", "feathers"), ("the stray dog, a large shaggy grey dog with one white front paw.", "dog", "fur"), ("the brown puppy, a small brown puppy.", "puppy", "fur"),
    ("the chick, a tiny newly hatched penguin with fluffy pale grey down.", "penguin chick", "feathers"),     # yalnız "chick" sarı civciv çizdirir
    ("the wolf cub, a grey wolf cub with blue eyes.", "wolf cub", "fur"), ("the turtle, an old green sea turtle.", "turtle", "leathery skin"),
])
def test_ikinci_karakter_hayvansa_insan_diye_anlatilmaz(ikinci, ad, ortu):
    """"Same face, hair, age, body and clothes" baykuşu ikinci bir çocuğa çevirdi; "the boy" ile "the character" da iki ayrı çocuk çizdirdi (28 Aralık)."""
    olay, son = "The boy runs to it. Full-body shot, 35mm lens.", "Photorealistic film."
    metin = k.sahne_promptu(_OGLAN, olay, son, ikinci=ikinci)
    assert metin.startswith(f"One boy and one real living {ad} act in this shot. ")
    assert f"{ikinci} It is a real living {ad} exactly as in that image" in metin and f", covered in {ortu}" in metin
    assert "Same face, hair" not in metin and "wearing nothing of the main character" not in metin


def test_insan_ve_hayvan_sayimi_gereksiz_yerde_yazilmaz():
    olay, son = "The boy runs to it. Full-body shot, 35mm lens.", "Photorealistic film."
    for bas, o, ikinci, stil in [
        (_OGLAN, olay, _YANDAKI, "Pixar style animation."),
        (_OGLAN, olay, "Two grey wolves, thin and wet.", son), ("Two brothers of ten in red coats. A narrow old street.", olay, _YANDAKI, son),
        ("A young red fox with thick fur. A snowy forest.", olay, _YANDAKI, son), (_OGLAN, f"A crowd of people claps around the boy. {olay}", _YANDAKI, son), (_OGLAN, olay, "", son),
    ]:
        assert " act in this shot" not in k.sahne_promptu(bas, o, stil, ikinci=ikinci), (bas, ikinci)
    kiz = k.sahne_promptu(_OGLAN, olay, son, ikinci="the girl, a girl of nine in a red coat.")
    assert kiz.startswith("A boy and a girl act in this shot, each only in their own clothes: ") and "Same face, hair, age, body and clothes" in kiz      # iki insan: hayvan cümlesi değil
    uzun = k.sahne_promptu(f"{_OGLAN} {'Dark timber houses lean over the wet cobblestones. ' * 24}", olay, son, ikinci=_YANDAKI)
    assert "It is a real living owl exactly as there, covered in feathers" in uzun and len(uzun) <= k.PROMPT_HARF


def test_kusun_gagayla_isi_yalniz_gercek_kusta_ve_karede_klipte_ayni():
    olay = "The owl pulls the thick rope."
    assert "the thick rope held in its beak" in k.sahne_promptu(_BAYKUS, olay, "Photorealistic film.")
    assert k.kusun_isi(_BAYKUS, olay, "Pixar style animation.") == olay        # çizgi filmde kanat el gibi kullanılır
    for kahraman in ("A young woman in a red coat. A square.", "A grey cat with green eyes. A square.", "Two owls with white feathers. A square."):
        assert k.kusun_isi(kahraman, "She pulls the thick rope.", "Photorealistic film.") == "She pulls the thick rope."
    penguen = "It leans forward with both flippers at its sides, the tip of its beak touching the grey pebble."
    assert k.kusun_isi("An emperor penguin with a black head. Ice.", "It pushes the grey pebble.", "Photorealistic film.") == penguen


_TILKI, _KOPEK, _DORT = "A young red fox with thick orange fur. A snowy forest.", "the dog, a large brown dog with floppy ears.", "with all four paws on the ground"


@pytest.mark.parametrize("olay, yeni", [
    # Tilki feneri ve ipi insan gibi ön patisiyle tuttu; ağzında durduğu yazılınca tutmadı (28 Aralık, gerçek çizim)
    ("The fox holds a lit brass lantern and looks into the forest.",
     f"The fox stands {_DORT}, a lit brass lantern hanging from its mouth by the handle, and looks into the forest."),
    ("The fox pulls the thick rope.", f"The fox leans back {_DORT}, the thick rope held in its teeth."),
    ("The fox picks up a small silver key from the snow.", f"The fox stands {_DORT}, a small silver key held in its mouth."),
    ("The fox carries a folded letter across the snow.", "The fox walks across the snow, a folded letter held in its mouth."),
    ("The fox grabs the bread and runs into the forest, its tail raised.", "The fox runs into the forest, the bread held in its mouth, its tail raised."),
    ("It trots closer and picks up the red glove, its tail raised.", "It trots closer, the red glove held in its mouth, its tail raised."),
    # Kapıyı iten tilki kameraya döndü, yüzü gözsüz çıktı; burnunu kapıya dayayınca doğal çıktı (28 Aralık)
    ("The fox pushes the wooden cabin door open.", "The fox leans forward, its nose pressed against the wooden cabin door, the door standing half open."),
    ("The fox opens the door of the old mill as snow falls.", "The fox leans forward, its nose pressed against the door of the old mill, the door standing half open, as snow falls."),
    ("The fox creeps closer and pushes the gate shut behind it.", "The fox creeps closer, its nose pressed against the gate, the gate closed behind it."),
    # Patisi doğal olan, ağza gitmeyen ve soyut olan işler aynen kalır
    *((x, "") for x in ("The fox opens the lid of a small wooden box.", "The fox lifts the lid of the box.", "The fox lifts its head.", "The fox raises one paw.", "The fox holds its breath.",
                        "The fox touches the cracked mirror.", "The fox takes a step forward.", "The fox catches the scent of smoke.", "The fox pulls a small sled up the hill.",
                        "The fox grips the branch.", "The fox holds the key in its teeth.", "The fox holds the bone between its paws.", "The fox drops the key into the river.",
                        "The fox snatches the bread and runs into the forest.", "The fox bites the strap of the bag and pulls it out of the snow.",
                        "The fox digs the old key out of the snow.", "The fox watches the boy holding a key.", "The fox waits behind the man opening the door.")),
    ("The fox starts pulling the rope.", "The fox leans back with all four paws on the ground, the rope held in its teeth."),
])
def test_kopek_ve_tilki_esyayi_agziyla_tutar(olay, yeni):
    son = "Photorealistic film."
    assert k.kuslarin_isi(_TILKI, olay, son) == (yeni or olay) == k.kuslarin_isi(_TILKI, yeni or olay, son)
    assert (yeni or olay) in k.sahne_promptu(_TILKI, f"{olay} Full-body shot, 35mm lens.", son)
    for baska in ("A white horse with a long mane. A field.", "A brown bear with thick fur. A river.", "A humanoid fox in a coat. A room.", "Two grey wolves with yellow eyes. A forest."):
        assert k.agzinin_isi(baska, "It holds the thick rope.", son) == "It holds the thick rope."
    assert k.kuslarin_isi(_TILKI, olay, "Pixar style animation.") == olay


@pytest.mark.parametrize("olay, yeni", [
    ("The dog brings the boy a red ball.", f"The dog stands beside the boy {_DORT}, a red ball held in its mouth."),
    ("The boy smiles as the dog tugs at his sleeve.", f"The boy smiles as the dog leans back {_DORT}, his sleeve held in its teeth."),
    ("The dog opens the garden gate and barks.", "The dog leans forward, its nose pressed against the garden gate, the gate standing half open, and barks."),
    ("The dog carries the boy's shoe to the old man.", "The dog walks to the old man, the boy's shoe held in its mouth."),
    *((x, "") for x in ("The dog gives him its paw.", "The dog gives the boy a gentle nudge.", "The boy throws the stick and the dog catches it.", "The dog pulls the boy out of the water.",
                        "The dog pulls at the leash.", "The boy holds the dog in his arms.", "The boy gives the dog a bone.", "The dog licks his hand.", "The boy pulls the rope.",
                        "The boy opens the door and the dog runs in.", "The boy opens the door for the dog.", "The dog pushes through the snow.", "The dog pushes the ball with its nose.")),
])
def test_yandaki_kopek_esyayi_agziyla_tutar(olay, yeni):
    son = "Photorealistic film."
    assert k.kuslarin_isi(_OGLAN, olay, son, _KOPEK) == (yeni or olay) == k.kuslarin_isi(_OGLAN, yeni or olay, son, _KOPEK)


def test_cizilen_gorunumun_adi_basa_yazilir_gercek_cekime_dokunulmaz():
    kaynak = (Path(__file__).parents[1] / "video/telegram/tarz.js").read_text(encoding="utf-8")
    gorunumler = re.findall(r'gorsel: "(Animated [^"]+)"', kaynak)
    assert len(gorunumler) > 25
    for son in gorunumler:
        metin = k.cizim_dili(k.ana_prompt("A small orange fox. A snowy forest.", ["The fox runs."], f"{son}."), f"{son}.")
        ad = metin.split(". ")[0]
        assert ad.lower() in son.lower() and 5 < len(ad) <= 60 and not ad.lower().startswith("animated"), son
        assert k.ANATOMI not in metin and k.ANATOMI_CIZIM in metin
    assert k.cizim_dili("An old man runs.", "Animated shadow puppet theatre look, black paper silhouettes.") == "Shadow puppet theatre. An old man runs."
    for son in ("Real live-action film frame shot on 35mm, natural light.", "High-end stylized 3D animated feature look, warm light.", ""):
        assert k.cizim_dili(k.ANATOMI, son) == k.ANATOMI


def test_cizilen_gorunumde_esya_ve_minik_kahraman_fotograf_diye_istenmez():
    son = "Animated watercolor storybook illustration look, loose ink lines."
    assert "hotograph" not in k.nesne_prompt("a brass lantern.", son) and "Product photograph of" in k.nesne_prompt("a brass lantern.", "Real film frame.")
    minik = "A finger-high baker in his fifties, a blue apron. A wooden kitchen counter beside a coffee cup."
    assert k.minik_olcek(minik, son).startswith("Macro view from") and k.minik_olcek(minik, "Real film frame.").startswith("Macro photograph taken from")


def test_boyundaki_damar_catlak_diye_cizilmez():
    """"Veins bulge on his neck" kırmızı çatlak, "a vein throbs at his temple" siyah çatlak çizdirdi (29 Aralık)."""
    for eski, yazilan in {
        "Veins bulge on his neck and forehead as he shouts.": "His neck and jaw are tense as he shouts.",
        "A vein throbs at his temple, his jaw set.": "His neck and jaw are tense, his jaw set.",
        "Her lips press together, a vein beats in her neck.": "Her lips press together, her neck and jaw are tense.",
        "He pulls the rope, the veins on his neck standing out.": "He pulls the rope, his neck and jaw tense.",
        "He lifts the stone with bulging veins in his neck.": "He lifts the stone with his neck and jaw tense.",
        "His neck veins bulge as he screams.": "His neck and jaw are tense as he screams.",
        "The veins of his forehead are swollen and he screams.": "His neck and jaw are tense and he screams.",
        "She watches a vein throb in his temple.": "She watches his neck and jaw tense.",
        "Veins stand out on his neck, his forehead and his temples.": "His neck and jaw are tense.",
    }.items():
        assert k.benzetmesiz(eski) == yazilan
    for kalan in ("Glowing blue veins spread across her face.", "Black veins crawl up his neck.", "A vein of gold runs through the rock beside his head.",
                  "The horse gallops, veins standing out on its neck.", "The marble veins shine beside his face.", "The leaf veins glow near her face."):
        assert k.benzetmesiz(kalan) == kalan


def test_kan_deyimi_yuzden_kan_akitmaz():
    """"The blood drains from his face" taksicinin gözünden çenesine kan akıttı (29 Aralık)."""
    for eski, yazilan in {
        "The blood drains from his face.": "His face goes pale.",
        "She reads the letter, the color draining from her cheeks.": "She reads the letter, her face going pale.",
        "Every drop of blood leaves the old man's face.": "The old man's face goes pale.",
        "The blood slowly drains from the boy's face.": "The boy's face goes pale.",
        "His face drains of blood and he steps back.": "His face goes pale and he steps back.",
        "Their faces drain of color.": "Their faces go pale.",
        "Blood rushes to her cheeks.": "Her cheeks are flushed.",
        "He bows, blood rushing to his head.": "He bows, his cheeks flushed.",
        "His blood runs cold.": "His eyes widen with fear.",
        "Her blood freezes in her veins as the door opens.": "Her eyes widen with fear as the door opens.",
        "His blood boils with rage and he shouts.": "His jaw is set with anger and he shouts.",
        "His bloodless lips move.": "His pale lips move.",
    }.items():
        assert k.benzetmesiz(eski) == yazilan == k.benzetmesiz(eski, cizim=True)
    for kalan in ("A drop of blood falls on the snow.", "Blood runs down his arm.", "Blood runs from his lips.", "The color of her dress fades from red to pink.",
                  "Color fades from the sky.", "The last color leaves the sky behind her face.", "Heat rises from the road."):
        assert k.benzetmesiz(kalan) == kalan


def test_cocuklu_sahnede_opmek_kucaklamaya_doner():
    """"The granddaughter kisses the old man on the cheek" iki dudağı değdirdi, "kisses ... on the forehead" burunları (29 Aralık)."""
    dede = "A retired tram driver of seventy-eight, stooped and thin, wearing a dark red cardigan."
    torun = "the granddaughter, a girl of six with curly light brown hair, wearing a pale green nightgown."

    def sahne(cumle, kahraman=dede, ikinci=torun):
        return k.ikinci_ayir([f"{kahraman} Second character: {ikinci} {cumle}"])[0][0].removeprefix(kahraman).strip()

    for eski, yazilan in {
        "The old man kisses the granddaughter on the forehead.": "The old man hugs the granddaughter tightly.",
        "The granddaughter kisses the old man on the cheek.": "The granddaughter hugs the old man tightly.",
        "He kisses the top of her head.": "He hugs her tightly.",
        "He leans down to kiss the girl's cheek.": "He leans down to hug the granddaughter tightly.",
        "He plants a gentle kiss on her forehead.": "He hugs her tightly.",
        "The granddaughter gives him a kiss on the cheek.": "The granddaughter hugs him tightly.",
        "He presses his lips to the top of her curly hair.": "He hugs her tightly.",
        "He kisses her goodnight.": "He hugs her tightly.",
        "He holds the girl, kissing her on the head.": "He holds the granddaughter, hugging her tightly.",
        "They kiss each other on both cheeks.": "They hug each other tightly.",
    }.items():
        assert sahne(eski) == yazilan
    for kalan in ("The granddaughter kisses the old man's hand.", "She blows a kiss toward the window.", "He kisses the old medal.", "He presses his lips together."):
        assert sahne(kalan) == kalan
    yetiskin = "He kisses her on the cheek."
    assert sahne(yetiskin, "A soldier in his thirties with brown hair.", "the nurse, a woman in her twenties with red hair.") == yetiskin


def test_gozdeki_ates_alev_diye_cizilmez():
    """"Fire burns in his eyes" taksicinin tek gözüne alev çizdi (29 Aralık)."""
    for eski, yazilan in {
        "Fire burns in his eyes.": "His eyes are fierce and determined.",
        "He steps forward with fire in his eyes.": "He steps forward with fierce, determined eyes.",
        "She stands up, a fire blazing in her eyes.": "She stands up, her eyes fierce and determined.",
        "The fire of anger burns in his eyes.": "His eyes are fierce and determined.",
        "A light returns to her eyes.": "Her eyes sparkle.",
    }.items():
        assert k.benzetmesiz(eski) == yazilan
    for kalan in ("The fire burns in the stove and he opens his eyes.", "Embers glow in the dark, his eyes follow them.", "The dragon has fire burning in its eyes.",
                  "The light shines into his eyes and he squints.", "He watches the fire with tired eyes."):
        assert k.benzetmesiz(kalan) == kalan


def test_koruyan_kopegin_cevresine_nobetci_eklenmez():
    """"The dog sits on the mail bags and guards them": "guards" nöbetçi sanılıp sahneye "other people" isteniyordu (29 Aralık)."""
    kopek = "A scruffy brown terrier mix dog with wiry fur, wearing a leather collar."
    for fiil in ("The dog sits on the mail bags and guards them.", "He guards the gate all night.", "He fans the flames with his hat.", "The peacock fans out its tail.",
                 "He soldiers on through the snow."):
        assert k._kalabalik(fiil, kopek) == ("", "")
    for kisiler in ("The guards run after him.", "Two guards block the gate.", "The guards, his old friends, wave.", "The fans cheer in the stands.", "Soldiers on horseback cross the bridge."):
        assert k._kalabalik(kisiler, kopek)[1] == "other people"


def test_eldeki_mavi_damar_dovme_gibi_cizilmez():
    """"Thick blue veins stand out on the backs of his hands" çiftçinin eline mavi çatlaklar çizdi, rengi yazılmayan damar doğal kabardı (29 Aralık)."""
    for eski, yazilan in {
        "Thick blue veins stand out on the backs of his hands.": "Veins stand out on the backs of his hands.",
        "An old farmer with thick blue veins on his hands, wearing a hat.": "An old farmer with veins on his hands, wearing a hat.",
        "His blue-veined hands shake.": "His veined hands shake.",
    }.items():
        assert k.benzetmesiz(eski) == yazilan
    for kalan in ("Glowing blue veins run down his arms.", "The blue-veined cheese lies on the table.", "Veins stand out on her arms as she grips the ropes."):
        assert k.benzetmesiz(kalan) == kalan


def test_sac_oren_iki_eliyle_orer():
    """"Sits behind the granddaughter and braids her hair"de dedenin eli boş durdu, torun kendi saçını tuttu (29 Aralık)."""
    torun = "the granddaughter, a girl of six with curly light brown hair, wearing a pale green nightgown."

    def sahne(cumle, kahraman="A retired tram driver of seventy-eight, stooped and thin, wearing a dark red cardigan."):
        return k.ikinci_ayir([f"{kahraman} Second character: {torun} {cumle}"])[0][0].removeprefix(kahraman).strip()

    assert sahne("The old man sits behind the granddaughter and braids her hair.") == (
        "The old man sits behind the granddaughter, braiding her hair with both hands, while she looks ahead with her hands resting in her lap.")
    assert sahne("The granddaughter stands behind him and gently braids his long hair. Rain falls.") == (
        "The granddaughter stands behind him, braiding his hair with both hands, while he looks ahead with his hands resting in his lap. Rain falls.")
    for kalan in ("She braids a rope beside the window.", "He sits behind the granddaughter and reads a book."):
        assert sahne(kalan) == kalan
    at = "The old man stands behind the horse and braids her hair."
    assert k.ormeyi_yaz(f"A farmer of seventy. {at}", "the horse, a brown mare with a black mane.") == f"A farmer of seventy. {at}"


@pytest.mark.parametrize("metin,beklenen", [
    ("A twelve-year-old Siberian husky with a dark grey and white coat, blue eyes and one torn ear, wearing a red leather harness.",
     "A twelve-year-old Siberian husky with dark grey and white fur, blue eyes and one torn ear, wearing a red leather harness."),
    ("An old wolf with a thick grey coat. Snow sticks to its coat.", "An old wolf with thick grey fur. Snow sticks to its fur."),
    ("A border collie with a black and white coat.", "A border collie dog with black and white fur."),
    ("A husky with a red scarf and a silver coat.", "A husky with a red scarf and silver fur."),
    ("A fox with a bright red coat.", "A fox with bright red fur."),
    ("The horse shakes its wet coat.", "The horse shakes its wet fur."),
    ("The dog sits in the snow with frost on its coat.", "The dog sits in the snow with frost on its fur."),
    ("A harbor seal with a smooth dark grey coat and big black eyes.", "A harbor seal with smooth dark grey fur and big black eyes."),
    *((x, x) for x in ("A small dog in a yellow raincoat.", "A dog wearing a green coat.", "A dog with a red coat.", "A bear with a blue coat.", "A brown bear in a blue coat. Its coat flaps.",
                       "The dog looks at the man with a grey coat.", "The horse trainer with a long brown coat waves.", "A shepherd with a long brown coat and his dog.",
                       "A cat with a brown coat with pockets.", "A man with a brown coat."))])
def test_hayvanin_tuyu_palto_sayilmaz(metin, beklenen):
    assert k.benzetmesiz(metin) == beklenen


def test_tuylu_hayvana_palto_sorulmaz():
    import otonom_denetci
    son = "Film look, 40mm lens."
    bas = "An old wolf with a thick grey coat and yellow eyes. A snowy forest, tall pines and a frozen stream."
    sahneler = [f"{bas} {x} {son}" for x in ("The wolf walks over the snow. Full-body shot, 35mm lens at eye level.", "The wolf drinks from the stream. Medium shot, 50mm lens at eye level.")]
    _, bas, ozel, *_ = k.yerlere_ayir(sahneler)
    assert "thick grey fur" in bas
    assert not [s for o in ozel for s in otonom_denetci.sahne_sorulari(bas, o) if s[0] == "gorunum"]
    assert "What it wears" not in k.sahne_promptu(bas, ozel[0], son, k.KIMLIK)


def test_uzun_sozde_kalip_arama_kilitlenmez():
    """"The owl carries the extraordinarily beautiful letter!": sözler arasındaki boşluk zorunlu değildi, arama hiç bitmiyor, hazırlık podda asılı kalıyordu (29 Aralık)."""
    import signal

    def dur(*_):
        raise TimeoutError
    eski = signal.signal(signal.SIGALRM, dur)
    signal.setitimer(signal.ITIMER_REAL, 5)
    try:
        yazilan = k.kusun_isi(_BAYKUS, "The owl carries the extraordinarily beautiful letter!", "Photorealistic film.", _BAYKUSLU)
        assert yazilan == "The owl stands with both wings folded at its sides, the extraordinarily beautiful letter held in its beak."
        k.kusun_isi(_BAYKUS, 'The owl holds a watercolour-paintbrush-extraordinarily "gently".', "Photorealistic film.", _BAYKUSLU)
        k.benzetmesiz("A wolf with a " + "grey white black brown " * 8 + "pelt. A coat hangs.")
        otonom_hareket._HALI.sub("", "a jar filled with unbelievablycrystallineextraordinarily\twater")
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, eski)


def test_gemideki_adamlar_denizde_dikilmez():
    """"The men on the tugboat shout and wave at her": adamlar yüzücünün yanında, diz boyu suda çizildi (29 Aralık)."""
    bas = "A strong young woman in a red swimming cap, in the middle of the open sea."
    for sahne, gemi in (("She swims on through the waves. The men on the tugboat shout and wave at her.", "tugboat"),
                        ("She shakes her head at the men on the tugboat and keeps swimming.", "tugboat"),
                        ("The sailors on board the small wooden boat cheer as she swims.", "small wooden boat"),
                        ("She treads water and waves at the passengers on the ferry.", "ferry")):
        metin = k.sahne_promptu(bas, sahne, "Cinematic film still.")
        assert metin.startswith(k.GEMIDE_BASI.format(gemi)) and "all of them clearly visible" not in metin
    for kim, sahne in ((bas, "She climbs up to the men on the boat."), (bas, "She swims hard. The people on the beach cheer."),
                       ("A sailor in a blue coat, on the deck of a ship.", "He adjusts his swimming goggles while the men on the ship laugh.")):
        assert "small figures stand on the deck" not in k.sahne_promptu(kim, sahne, "Cinematic film still.")


def test_trapezci_ana_karede_bara_asilidir():
    """Trapezci ana karede dört kollu çizildi: iki eli iplerde, iki kolu yanda (29 Aralık)."""
    bas = "A trapeze artist in her twenties, wearing a silver leotard. The top of a circus tent, two swinging trapeze bars and hot spotlights."
    havada = ["She swings high above the ring, both hands on the trapeze bar.", "She lets go of the bar and somersaults through the air.", "She bows to the crowd."]
    assert k.TRAPEZDE in k.ana_prompt(bas, havada, "Cinematic film still.")
    yerde = ["She ties her shoes on the floor of the tent.", "She walks through the ring.", "She swings high above the ring."]
    assert k.TRAPEZDE not in k.ana_prompt(bas, yerde, "Cinematic film still.")
    assert k.TRAPEZDE not in k.ana_prompt("A baker in a white apron. A small bakery.", ["He swings the oven door open."], "Cinematic film still.")


def test_supurgeye_ve_ejderhaya_binen_goktedir():
    """Süpürgesine binen cadı yerde koştu, ejderhasına binen kız yerde gitti (29 Aralık)."""
    for once, sonra in (
            ("She rides her wooden broom past the moon, her dress flapping.", "She sits astride her wooden broom and flies through the air past the moon, her dress flapping."),
            ("Riding her old, crooked broom through the night sky, she waves.", "Sitting astride her old, crooked broom and flying through the night sky, she waves."),
            ("She is riding a broomstick high above the village.", "She sits astride a broomstick and flies high above the village."),
            ("She rides on the back of a young green dragon over the ruined castle.", "She sits astride the back of a young green dragon as it flies over the ruined castle."),
            ("The boy rides a giant white owl through the pink clouds.", "The boy sits astride the back of a giant white owl as it flies through the pink clouds.")):
        assert k.benzetmesiz(once) == sonra
    for ayni in ("He rides his dragon through the forest.", "He rides a white horse over the hill.", "The dragon rides the wind above the hills.",
                 "She stands next to the broom closet.", "The knight rides the red dragon into battle."):
        assert k.benzetmesiz(ayni) == ayni


def test_kiragi_kaslari_ortmez():
    """"Frost in his eyebrows": iki kar topağı gözlerini örttü, denetçi adamı yaşlı buldu (29 Aralık)."""
    for once, sonra in (("a man in his forties with frost in his eyebrows, wearing a parka", "a man in his forties with frosty eyebrows, wearing a parka"),
                        ("A woman with blue eyes and frost on her eyelashes.", "A woman with blue eyes and dark eyelashes."),
                        ("Frost clings to his eyebrows and beard.", "Frost clings to his beard."), ("Snow sticks to his muzzle and eyelashes as he stares ahead.", "Snow sticks to his muzzle as he stares ahead."),
                        ("Ice hangs from his beard and his eyebrows.", "Ice hangs from his beard."),
                        ("She wipes the snow from her eyebrows.", "She wipes the snow from her hair."), ("A few snowflakes on her long eyelashes melt.", "A few snowflakes on her hair melt.")):
        assert k.benzetmesiz(once) == sonra
    for ayni in ("He raises his eyebrows in the snow.", "Snow falls. Her eyelashes flutter.", "A man with a frost-covered beard and thick eyebrows."):
        assert k.benzetmesiz(ayni) == ayni
    assert k.benzetmesiz("A man with frost in his eyebrows.", cizim=True) == "A man with frost in his eyebrows."


def test_sofor_aracin_icindedir():
    """"He sits behind the steering wheel inside the truck": geniş çekimde kamyonun tamponunda oturdu; "turns the steering wheel": elinde direksiyonla yürüdü (29 Aralık)."""
    genis = " Wide full-body shot, 35mm lens at eye level, static shot."
    bas = "A taxi driver in his forties, wearing a brown leather jacket and black jeans. A rainy city street at night."
    for once, sonra, arac in (
            ("He sits behind the steering wheel inside the yellow taxi and glances up at the mirror.", "He sits behind the steering wheel inside the yellow taxi, seen through the open side window, and glances up at the mirror.", "taxi"),
            ("He drives the old truck up the mountain road.", "He sits in the driver's seat inside the old truck, seen through the open side window, and drives it up the mountain road.", "truck"),
            ("He turns the steering wheel with both hands.", "He sits in the driver's seat inside the taxi, seen through the open side window, and turns the steering wheel with both hands.", "taxi")):
        metin = k.sahne_promptu(bas, once + genis, "Cinematic film still.")
        assert sonra in metin and k.GIZLI_KADRAJ.format(f"door of the {arac}", "waist") in metin and "black jeans" not in metin
    for ayni in ("He washes the yellow taxi.", "He drives a nail into the wall.", "The old woman sits in the back seat of the taxi.", "He drives his toy car over the floor.", "He steers the boat."):
        assert k.sofor_yaz(bas, ayni) == (ayni, "")
    # Yakın planda kamera zaten içeridedir
    assert "side window" not in k.sahne_promptu(bas, "He sits behind the steering wheel inside the yellow taxi. Waist-up medium shot, 40mm lens.", "Cinematic film still.")


def test_tek_kollu_kahramanin_bos_kolu_cebindedir():
    """On yazımın hiçbirinde model kolu eksiltmedi; boş kolun ucu cepte yazılınca üç karede de yalnız öbür eli göründü (29 Aralık)."""
    son = ", the end of his left sleeve tucked deep into his trouser pocket."
    for once, sonra in (
            ("A one-armed fisherman of fifty with a grey beard, his left sleeve pinned up at the shoulder, wearing a dark blue sweater.", "A fisherman of fifty with a grey beard, wearing a dark blue sweater" + son),
            ("A fisherman of fifty with only one arm and a grey beard, wearing a sweater. He waves.", "A fisherman of fifty with a grey beard, wearing a sweater" + son + " He waves."),
            ("A one-armed old sailor, wearing brown trousers.", "An old sailor, wearing brown trousers" + son),
            ("A pianist of thirty, wearing a black suit, his right sleeve empty and pinned to the shoulder.", "A pianist of thirty, wearing a black suit" + son.replace("left", "right")),
            ("A one-armed monk, wearing a brown robe.", "A monk, wearing a brown robe, the end of his left sleeve tucked deep into his pocket."),
            ("A woman of thirty with a missing left arm, wearing a red dress.", "A woman of thirty, wearing a red dress, the end of her left sleeve tucked deep into her pocket.")):
        assert k.benzetmesiz(once) == sonra
    for ayni in ("A one-armed bandit stands in the casino.", "He puts one arm around his son.", "A tall man with one arm around his dog.", "An empty sleeve flaps.", "The old man looks at the empty sleeve.",
                 "A boy with a cast on his left arm, wearing a shirt with a torn sleeve.", "A man in his fifties, his left arm wrapped in a bandage."):
        assert k.benzetmesiz(ayni) == ayni


def test_yanina_koydugu_sapka_basinda_kalmaz():
    """"The cat sleeps on a wooden bench with the cap beside her paws": kasket başındaydı (29 Aralık)."""
    kedi, denizci = "A calico cat, wearing a small dark blue cap with a gold badge. A tiny station.", "An old sailor with a white beard, wearing a blue cap and a grey coat. A harbor."
    for bas, olay in ((kedi, "The cat sleeps on a wooden bench with the cap beside her paws."), (denizci, "He sits on the bench, his cap on his lap."), (denizci, "His cap lies on the wet floor."),
                      (denizci, "He sleeps with his cap next to him."), (denizci, "The cap rests on the table beside him.")):
        tarif, yeni, _ = k.cikani_yaz(bas, olay)
        assert "is bare." in yeni and " cap" not in tarif
    for olay in ("His cap sits low on his forehead.", "He walks with his cap on his head.", "He stands, his cap on the back of his head.", "He runs, his cap in the wind.", "A cap hangs on the hook."):
        assert k.cikani_yaz(denizci, olay) == (denizci, olay, "")


def test_hayvanin_tuyu_tasma_olmaz():
    """"A white collar of fur": köpeğin boynuna beyaz tasma takıldı (29 Aralık)."""
    for once, sonra in (("A brown mongrel dog with white socks and a white collar of fur.", "A brown mongrel dog with white socks and white fur around the neck."),
                        ("An old vulture with a collar of soft white feathers.", "An old vulture with soft white feathers around the neck."),
                        ("A grey cat with a bib of white fur. It runs.", "A grey cat with white fur on the chest. It runs.")):
        assert k.benzetmesiz(once) == sonra
    for ayni in ("A tall man wearing a coat with a white collar of fur. A dog runs.", "A brown dog with a red leather collar.", "A woman with a scarf of feathers."):
        assert k.benzetmesiz(ayni) == ayni


def test_araca_binen_kapisi_acik_aracin_koltugundadir():
    """"He climbs into the yellow taxi": adam taksinin yanından yürüyüp geçti, "sits sideways on the front seat" çamurluğa oturttu (29 Aralık)."""
    bas = "A taxi driver in his forties, wearing a brown leather jacket and black jeans. A rainy city street at night."
    metin = k.sahne_promptu(bas, "He climbs into the yellow taxi, shivering. Full-body shot, 35mm lens, static shot.", "Cinematic film still.")
    assert ("He sits in the driver's seat of the yellow taxi, seen through the open side window, the door beside him wide open, one foot on the ground, shivering." in metin
            and "climbs" not in metin and k.GIZLI_KADRAJ.format("door of the taxi", "waist") in metin)
    yakin = k.sahne_promptu(bas, "He climbs into the yellow taxi. Waist-up medium shot, 40mm lens.", "Cinematic film still.")
    assert "He sits in the driver's seat of the yellow taxi, the door beside him wide open." in yakin and "side window" not in yakin
    kadin = "A young woman with short black hair, wearing a green raincoat. A rainy city street at night."
    assert k.araca_biner(kadin, "She gets back into the old truck.", True) == "She sits in the front seat of the old truck, the door beside her wide open, one foot on the ground."
    assert k.araca_biner(kadin, "She climbs up into the cab of the red truck.", False) == "She sits in the front seat of the red truck, the door beside her wide open."
    for ayni in ("He gets into the car and drives away.", "The old woman gets into the taxi.", "He jumps into the truck bed.", "He climbs into the back of the van.", "He gets into his toy car."):
        assert k.araca_biner(bas, ayni, True) == ayni
    assert k.araca_biner("A small brown dog with floppy ears. A street.", "He jumps into the car.", True) == "He jumps into the car."


def test_kokpit_sepet_ve_kabin_ana_karesi():
    """Pilot uçağın dışında pervanenin yanında, balondaki çocuk sepetin önünde, kamyoncu yolda çizildi (29 Aralık)."""
    for bas, sahne, parca in (("A pilot in her thirties, wearing goggles. The open cockpit of a small red biplane high above green fields.", "She pulls the stick.", "sits inside the open cockpit"),
                              ("A boy of ten, wearing a scarf. A hot air balloon basket high above snowy mountains.", "He waves.", "stands inside the basket"),
                              ("A truck driver in his fifties. The cab of an old truck on a mountain road.", "He hums.", "driver's seat inside the cab"),
                              ("An airline captain in his fifties. The cockpit of a passenger plane at night.", "He flips a switch.", "pilot's seat inside the cockpit"),
                              ("A woman in her thirties. The front seat of her small red car in the rain.", "She grips the steering wheel.", "driver's seat inside the car")):
        assert parca in k.ana_prompt(bas, [sahne], "Cinematic film still.")
    for bas in ("A girl of six. The cab of an old truck on a mountain road.", "A farmer of sixty. A green field, a hot air balloon in the sky.", "A train driver of fifty. The cab of a steam locomotive at night.",
                "A cabin boy of ten. The cabin of a wooden ship.", "A girl of six. The cockpit of a passenger plane."):
        assert k.aracta(bas, ["He looks up."]) == ""


def test_atlayici_suyun_ustunde_durmaz():
    """Ana karede atlayıcı havuzun suyunun üstünde ayakta duruyordu (29 Aralık)."""
    kisi, stil = "A diver in his twenties with short hair, wearing red swim shorts. ", "Cinematic film still."
    assert k.ATLAMA_KULESI in k.ana_prompt(kisi + "The top of a high diving tower above a blue pool, bright stadium lights.", ["He jumps from the tower.", "He swims to the edge."][:1], stil)
    assert k.HAVUZ_KENARI in k.ana_prompt(kisi + "An indoor swimming pool with green tiles.", ["He ties his towel.", "He swims across the pool.", "He laughs."], stil)
    for yer, sahne in (("An indoor swimming pool with green tiles.", "He swims across the pool."), ("An empty swimming pool full of leaves.", "He walks."), ("A smoky bar with a blue pool table.", "He laughs."),
                       ("A dark street with a pool of light.", "He walks.")):
        assert k.havuzda(kisi + yer, [sahne]) == ""


def test_balondaki_cocuk_bacagini_disari_atmaz():
    assert k.benzetmesiz("He leans out over the edge of the basket and waves.") == "He leans on the edge of the basket and waves."
    for ayni in ("She leans over the balcony rail.", "He leans over the basket of apples."):
        assert k.benzetmesiz(ayni) == ayni


def test_dort_ayakli_kahramanin_tam_boy_kadraji():
    """İnsan için yazılmış tam boy cümlesi ("every limb ... in mid-motion") kediye beşinci bacak ve ikinci kuyruk çizdirdi (29 Aralık)."""
    yer, tam = " A tiny station, one platform.", "The {} walks along the platform. Full-body shot, 35mm lens."
    for bas, ad in (("A calico cat with green eyes.", "cat"), ("A brown dog with a leather satchel.", "dog"), ("A tiny brown mouse.", "mouse"), ("An old wolf with thick grey fur.", "wolf")):
        m = k.sahne_promptu(bas + yer, tam.format(ad), "Film look.")
        assert m.startswith(k.DORT_AYAK_KADRAJ) and "fills most of the height" not in m
    for bas, olay in (("A calico cat with green eyes.", "The cat stands on its hind legs. Full-body shot."), ("A wild horse with a black mane.", "The horse rears up. Full-body shot."),
                      ("A snowy owl with yellow eyes.", tam.format("owl")), ("A girl of ten in a red coat.", "She walks along the platform. Full-body shot, 35mm lens."),
                      ("A calico cat with green eyes.", "The cat walks along the platform. Medium shot, 50mm lens.")):
        assert k.DORT_AYAK_KADRAJ not in k.sahne_promptu(bas + yer, olay, "Film look.")


def test_kucuk_hayvanin_boyu_yanindaki_insana_gore_yazilir():
    """"The railway man kneels ... on the cat's head": kedi diz çöken adam kadar çizildi (29 Aralık)."""
    yer = " A tiny station, one platform."
    kedi, adam = "A calico cat with green eyes.", "the railway man, a man in his fifties with short grey hair, wearing a dark blue uniform."
    yakin = k.sahne_promptu(kedi + yer, "The railway man kneels and places the cap on the cat's head. Medium shot, 50mm lens.", "Film look.", ikinci=adam)
    tam = k.sahne_promptu(kedi + yer, "The railway man walks along the platform and the cat trots beside him. Full-body shot, 35mm lens.", "Film look.", ikinci=adam)
    genis = k.sahne_promptu(kedi + yer, "The cat runs past the railway man. Wide shot, 24mm lens.", "Film look.", ikinci=adam)
    assert yakin.startswith("Medium two-shot: the whole small cat and the upper body of the railway man fit in the frame together.")
    assert tam.startswith("Full two-shot: the small cat and the whole figure of the railway man fit in the frame together")
    assert "two-shot" not in genis and all(m.count("of the railway man.") == 1 and "The cat is " in m for m in (yakin, tam, genis))
    for bas, ikinci, olay in ((kedi, "", "The cat walks along the platform. Medium shot."), ("A big brown bear with small ears.", adam, "The railway man feeds the bear. Medium shot."),
                              ("A girl of ten in a red coat.", adam, "The railway man hands the girl a ticket. Medium shot."), ("A giant cat as tall as a house.", adam, "The railway man looks up at the cat. Medium shot."),
                              (kedi, adam, "Close-up of the cap on the cat's head. Macro insert shot."), ("A house sparrow with brown wings.", adam, "The sparrow eats the seeds that the railway man holds. Medium shot.")):
        m = k.sahne_promptu(bas + yer, olay, "Film look.", ikinci=ikinci)
        assert "two-shot: the" not in m and "of the railway man." not in m


def test_adi_yaniltan_hayvana_baska_beden_yazilmaz():
    """"A young sea lion" için "a true lion ... standing on all fours, covered in fur" yazılıyordu (29 Aralık)."""
    for bas in ("A young sea lion with brown fur.", "A sea lion pup with big eyes.", "A sea-horse with a yellow body.", "A flying fox with brown fur.", "A flying squirrel."):
        assert k.gercek_beden(bas) == ""
    for bas, ad in (("A mountain lion with tan fur.", "mountain lion"), ("A mountain lion cub.", "mountain lion cub"), ("A prairie dog.", "prairie dog"), ("An old lion by the sea.", "lion"),
                    ("A fox cub that looks at the flying birds.", "fox cub"), ("A horse on the sea shore.", "horse")):
        assert k.gercek_beden(bas).startswith(f"A real living {ad} photographed in nature, a true {ad}:")


def test_tur_adindaki_renk_boya_degildir():
    """"A calm yellow baboon with olive brown fur" limon sarısı çizildi (29 Aralık)."""
    for once, sonra in (("A calm yellow baboon with olive brown fur, a long dark muzzle.", "A calm baboon with olive brown fur, a long dark muzzle."), ("The Yellow baboon sits.", "The baboon sits."),
                        ("A blue monkey with thick grey fur and a white brow.", "A monkey with thick grey fur and a white brow."), ("A flying fox with ginger fur and leathery wings.", "A fruit bat with ginger fur and leathery wings.")):
        assert k.turunu_yaz(once) == sonra
    for ayni in ("A small blue monkey with a red hat.", "A yellow monkey toy.", "A red fox with white paws.", "The flying fox lands in the snow.", "A golden eagle with brown feathers.", "A green parrot."):
        assert k.turunu_yaz(ayni) == ayni


def test_uzun_favori_saci_uzatmaz():
    """"Short dark brown hair, long sideburns": doktorun saçı bütün karelerde omzuna indi (29 Aralık)."""
    assert k.benzetmesiz("A young doctor with short dark brown hair, long sideburns, wearing a tailcoat.") == "A young doctor with short dark brown hair, sideburns, wearing a tailcoat."
    assert k.benzetmesiz("A man with long, bushy grey sideburns.") == "A man with bushy grey sideburns."
    for ayni in ("A man with long hair and sideburns.", "A man with long grey hair, thick sideburns.", "A man with bushy sideburns."):
        assert k.benzetmesiz(ayni) == ayni


def test_kiyi_hayvani_suyun_ustunde_durmaz():
    """Fok ana karede havuzun suyunun üstünde duruyordu, onu taşıyan balıkçı da sahnede suyun üstünde yürüdü (29 Aralık)."""
    stil, fok = "Cinematic film still.", "A young grey seal with round black eyes. "
    ana = k.ana_prompt(fok + "An aquarium pool with wet grey rocks and a glass wall.", ["The fisherman carries the seal.", "The seal claps.", "The seal swims."], stil)
    assert "The seal rests on the wet grey rocks at the edge of the water, its whole belly on the rocks." in ana
    assert "The hippo stands on the muddy bank at the edge of the water, all four feet on the bank." in k.ana_prompt("A baby hippo with grey skin. A river with a muddy bank.", ["The hippo walks."], stil)
    assert "The sea lion rests on the ice floe" in k.kiyida("An old sea lion. The Arctic sea with ice floes.", ["The sea lion barks."])
    for bas, sahne in ((fok + "An aquarium pool with wet grey rocks.", "The seal swims to the glass."), (fok + "The seabed under the ice, dark water.", "The seal turns."), (fok + "A small kitchen with a wooden table.", "The seal barks."),
                       ("A young fisherman in a yellow coat. A river with a muddy bank.", "He walks."), ("A brown dog with floppy ears. A sandy beach by the sea.", "The dog runs."), ("Two grey seals. A sandy beach by the sea.", "The seals bark.")):
        assert k.kiyida(bas, [sahne]) == ""


@pytest.mark.parametrize("giyer, giysiler", [
    ("a sand-colored, knee-length raincoat with a wide flat collar, its fabric mottled with dust, and weathered brown boots", ["a sand-colored, knee-length raincoat", "weathered brown boots"]),
    ("a thick, dark green, cable-knit sweater, blue jeans, and white sneakers", ["a thick, dark green, cable-knit sweater", "blue jeans", "white sneakers"]),
    ("a white shirt, black trousers and a red cap", ["a white shirt", "black trousers", "a red cap"])])
def test_virgulle_ayrilan_sifat_giysiden_kopmaz(giyer, giysiler):
    """Göçebenin portresi "knee-length raincoat" diyordu, rengi düşmüştü (29 Aralık)."""
    assert k._giydikleri(f"A nomad in his late thirties, wearing {giyer}. A quiet desert.", False) == giysiler


def test_seyrek_giysi_iki_kisilik_cumlede_gecer():
    assert k._giydikleri("A judoka in his twenties, wearing a white judogi with a black belt.", True) == ["a white judogi"]
    # Kişiyi tanıtan tek parlak renk gömleğin eki diye düşünce kayış final karesinin özetinde hiç geçmedi (b5t229ac, 31 Aralık)
    kayisli = "A man in his forties, wearing a faded charcoal work shirt with a bright green leather strap across his chest, dark denim trousers and brown boots."
    assert k._giydikleri(kayisli, True) == ["a faded charcoal work shirt", "a bright green leather strap"]
    assert k._giydikleri("A dancer in her twenties with a dark bun, wearing a pale pink tutu, white tights and satin shoes.", False) == ["a pale pink tutu", "white tights", "satin shoes"]
    for tarif in ("A man in his thirties, wearing glasses and a hat.", "A baker in his fifties on a fleece blanket."):
        assert k._giydikleri(tarif, True) == []


def test_cinsi_yazilmayan_kisi_de_iki_kisilik_cumlede_gecer():
    """"A nurse of thirty": cinsi yazılmayınca cümle hiç kurulmuyor, giysiler karışabiliyordu (29 Aralık)."""
    hemsire = "A nurse of thirty with a blonde ponytail, wearing a white nurse uniform and a small cap."
    hoca = "the coach, a stocky man of fifty with a grey crew cut, wearing a red tracksuit"
    assert k.iki_kisilik(hemsire, "She talks to the coach.", hoca, False) == (
        "Two people act in this shot, each only in their own clothes: the nurse with a blonde ponytail in a white nurse uniform and a small cap, the coach with a grey crew cut in a red tracksuit.")


@pytest.mark.parametrize("tarif, giysiler", [
    ("wearing a white headscarf, a dark blue wool shawl over a long grey dress and black leather boots",
     ["a white headscarf", "a dark blue wool shawl over a long grey dress", "black leather boots"]),
    ("wearing a white apron over a brown linen dress", ["a white apron over a brown linen dress"]),
    ("wearing a white apron over a blue shirt and black shoes", ["a white apron", "black shoes"]),
    ("wearing a red cardigan over her shoulders and a green wool dress", ["a red cardigan", "a green wool dress"])])
def test_salin_altindaki_elbise_ozetten_dusmez(tarif, giysiler):
    """Üç kişilik karede kimin ne giydiği yalnız ilk cümlede yazılır: elbise düşünce ninenin altını model uyduruyordu (31 Aralık provası)."""
    tam = f"The grandmother, a woman of seventy, {tarif}."
    assert k._etegiyle(tam, k._giydikleri(tam, False)) == giysiler


def test_yelegin_altindaki_gomlek_yalniz_tek_basina_portrede_yazilir():
    tam = "A man of forty wearing a brown wool vest over a cream linen shirt, dark brown trousers and brown boots."
    giydigi = k._giydikleri(tam, False, True)
    assert k._etegiyle(tam, giydigi, True) == ["a brown wool vest over a cream linen shirt", "dark brown trousers", "brown boots"]
    assert k._etegiyle(tam, giydigi) == giydigi and "shirt" not in " ".join(giydigi)


def test_verilen_salin_altindaki_elbise_giysinin_el_degistirdigini_gizlemez():
    bas = "A 10-year-old boy with black hair, wearing a beige shirt and brown trousers. A muddy road."
    nine = "the grandmother, a woman of seventy, wearing a dark blue wool shawl over a long grey dress."
    assert "a dark blue wool shawl over a long grey dress" in k.iki_kisilik(bas, "He pushes the cart with the grandmother.", nine, False)
    assert "shawl" not in k.iki_kisilik(bas, "The grandmother wraps her blue shawl around the crate as he waits.", nine, False)


def test_sac_adindaki_baska_kisi_sayilmaz():
    """"A stocky man with a grey crew cut": "crew" mürettebat sanılınca elleri, kişi sayısı ve giysisi bütün filmde sorulmuyordu (29 Aralık)."""
    from otonom_denetci import _insan
    for tarif, basi in (("the coach, a stocky man of fifty with a grey crew cut, wearing a red tracksuit", " with a grey crew cut"), ("A woman of thirty with a boy cut, wearing a red shirt.", " with a boy cut"),
                        ("A man of thirty with a thick black afro, wearing a yellow shirt.", " with a thick black afro"), ("A woman of forty with a baby face, wearing a red coat.", ""),
                        ("A man of forty with curls of smoke around him, wearing a grey coat.", "")):
        assert _insan(tarif) == 1 and k._basi(tarif) == basi, tarif
    for giysi in ("a boy scout uniform", "a baby carrier", "a mirror-polished breastplate", "a mermaid skirt", "a baby-blue shirt", "a granny shawl", "a crew neck sweater"):
        assert _insan(f"A woman of fifty with grey hair and {giysi}, wearing black boots.") == 1, giysi
    for tarif in ("A captain with his crew, wearing a blue coat.", "A young mother with her baby, wearing a blue dress.", "A man of sixty with his friend Tom, wearing a grey coat.",
                  "A woman with a boy next to her, wearing a coat.", "A father hugging his daughter tightly.", "A man of forty and his brother-in-law, wearing coats."):
        assert _insan(tarif) == 0, tarif


def test_ozel_adli_yan_kisi_cizene_kim_oldugunu_soyler():
    """b5t229ac: "the Mira with short brown hair" ve "the face of the mira" çizene bir kız çocuğu olduğunu söylemiyordu; "the girl Mira" olaydaki adı da bağlar."""
    bas, mira = "A man of 49, short graying hair, wearing a faded charcoal work shirt.", "the Mira, 5-year-old girl with short brown hair, wearing a tiny red sweater."
    metin = k.sahne_promptu(bas, "Mira pulls him upward by the wrist. Waist-up medium shot.", "Film look.", k.KIMLIK, mira)
    assert metin.startswith("A man and a girl act in this shot") and "the girl Mira with short brown hair in a tiny red sweater" in metin
    assert [k._yan_adi(x) for x in (mira, "The old Woman, 80, grey hair", "his son Can, 8", "the Zorp, a green blob")] == ["the girl Mira", "the old woman", "his son can", "the zorp"]


def test_cinsini_adi_soyleyen_kisi():
    """"A bride of twenty-five": cinsi bilinmeyince iki kişilik cümle hiç yazılmıyordu (29 Aralık)."""
    from otonom_denetci import adindan_cinsi
    for tarif, cins in (("A bride of twenty-five with red curls.", "woman"), ("his mother, a tired nurse.", "woman"), ("An old fisherman with a beard.", "man"), ("A prince of twenty-one.", "man"),
                        ("A princess of ten with a crown.", "girl"), ("A ten-year-old prince.", "boy"), ("A shaman with a drum.", ""), ("A snowman with a carrot nose.", ""), ("A king penguin.", ""), ("A queen bee.", "")):
        assert adindan_cinsi(tarif) == cins, tarif


def test_yuze_tutulan_esyayi_bir_el_tutar():
    """"His mouth opens with the paper tube at his ear": boru kulağının yanında havada durdu (29 Aralık)."""
    for once, sonra in (("His mouth opens with the paper tube at his ear.", "His mouth opens as he holds the paper tube to his ear with one hand."),
                        ("She stands by the window with her old red phone pressed to her ear and cries.", "She stands by the window, holding her old red phone to her ear with one hand, and cries."),
                        ("With a phone at her ear, she runs.", "Holding a phone to her ear with one hand, she runs."), ("The boy leans on the rail with binoculars at his eyes.", "The boy leans on the rail, holding binoculars to his eyes with both hands."),
                        ("A captain with a brass spyglass at his eye stands on the deck.", "A captain who holds a brass spyglass to his eye with one hand stands on the deck."),
                        ("He laughs with a cup of tea at his lips.", "He laughs, holding a cup of tea to his lips with one hand.")):
        assert k.benzetmesiz(once) == sonra and k.elinde_tutar(sonra) == sonra
    for ayni in ("He waits with a phone held to his ear with one hand.", "She walks with a smile on her lips.", "A referee with a whistle at his lips runs.", "He walks with a cigarette at his lips.",
                 "A woman with a scar near her eye stands.", "The dog sits with a phone near its ear.", "He rests with a glass of water by his bed.", "He holds the receiver with the radio at his ear."):
        assert k.elinde_tutar(ayni) == ayni


@pytest.mark.parametrize(("cumle", "kalan"), [
    ("He wears a grey wool coat, faded blue jeans, black leather boots and one bright red scarf.", "He wears a grey wool coat, one bright red scarf."),
    ("He wears a grey wool coat, faded blue jeans, black leather boots with a single vivid red scarf.", "He wears a grey wool coat, a single vivid red scarf."),
    ("She wears black boots with a red lining and one yellow glove.", "She wears one yellow glove."),
    ("He wears a coat, leather boots with one missing button.", "He wears a coat."),
])
def test_yakin_planda_tek_parlak_esya_cizmeyle_birlikte_atilmaz(cumle, kalan):
    assert k._ustu(cumle) == kalan


@pytest.mark.parametrize(("tarif", "esya"), [
    ("the camel hoofprints, a faint line of moist hoofprints, about a hand-wide across.", False),
    ("the paw prints, small muddy marks.", False), ("the oil stain, a dark blot on the floor.", False), ("the crack in the wall, a thin line.", False),
    ("the blueprint, a folded blue sheet.", True), ("the cracked lantern, a palm-sized glass lantern.", True), ("the shadow puppet, a thin paper figure.", True),
])
def test_yerdeki_iz_ayrica_esya_diye_cizilmez(tarif, esya):
    ad = tarif.split(",")[0].split(" in ")[0]
    assert k._bakilan_nesne(tarif, f"He kneels beside {ad}.") == (tarif if esya else "")


def test_kisalan_metinde_bosuna_dusen_cumle_geri_gelir(monkeypatch):
    """Sondaki kısa cümle düşüp yetmeyince uzun cümle de düşüyordu; uzunu gidince kısaya yer açılıyor ama geri konmuyordu (29 Aralık)."""
    bas = "A tall woman in her thirties, wearing a grey wool coat and blue jeans. A cobbled harbour street with red brick houses under a pale sky."
    kisa, uzun = "Rain drops shine on her sleeve.", "Loose paper bags, wet rope ends, broken crates and " + "torn yellow nets " * 9 + "lie along the wall behind."
    ozel = f"She lifts a small wooden box. {uzun} {kisa}"
    monkeypatch.setattr(k, "PROMPT_HARF", len(k.sahne_promptu(bas, ozel, "Natural light.")) - 300)
    metin = k.sahne_promptu(bas, ozel, "Natural light.")
    assert uzun not in metin and len(metin) <= k.PROMPT_HARF
    assert metin.index("She lifts a small wooden box.") < metin.index(kisa) < metin.index("cobbled harbour")


@pytest.mark.parametrize(("giyer", "giysiler"), [
    ("wearing plain dark trousers, a sand-colored, knee-length raincoat with a wide flat collar, its fabric mottled with dust, and weathered brown leather ankle boots; a single bright crimson scarf hangs loosely around his neck",
     ["plain dark trousers", "a sand-colored, knee-length raincoat", "weathered brown leather ankle boots", "a single bright crimson scarf"]),
    ("wearing a heavy, oil-stained navy blue canvas fishing jacket, worn grey denim trousers and sturdy brown leather boots caked in wet sand",
     ["a heavy, oil-stained navy blue canvas fishing jacket", "worn grey denim trousers", "sturdy brown leather boots caked in wet sand"]),
    ("wearing a grey coat and one bright red scarf", ["a grey coat", "one bright red scarf"]),
])
def test_boydan_portrede_giysinin_hepsi_yazilir(giyer, giysiler):
    """Uzun listede yalnız ceket ve çizme yazılıyordu: göçebenin portresi dizde biten paçayla, ondan çizilen sahne çıplak ayakla çıktı (29 Aralık)."""
    bas = f"A nomad in his late thirties, lean, {giyer}. Endless dunes under an orange sky."
    assert k._giydikleri(bas, False, True) == giysiler
    assert len(k._giydikleri(bas, False)) == 2          # iki kişilik cümle kısa kalır


@pytest.mark.parametrize(("olay", "yurur"), [
    ("He rises, dust clinging to his raincoat, and follows the damp camel hoofprints.", True), ("Soaked, he trudges up the stone steps.", True), ("The nomad quickly walks along the wall.", True),
    ("The old caretaker sweeps wet leaves while she runs toward him.", False), ("He runs his hand along the wall.", False), ("He follows the bird with his eyes.", False), ("Water runs down his face.", False),
    ("He kneels beside the box.", True), ("He bends, cupping the clear water in his hands.", True), ("He bends his knees and reaches down to the puppy.", True), ("Slowly, he crouches at the water's edge.", True), ("He bends his head over the letter.", False),
    ("He bends over the workbench.", False), ("He stands waist-deep in the river and bends down.", False)])
def test_yakin_planda_yuruyenin_pantolonu_yazilir(monkeypatch, olay, yurur):
    """"Close-up" istenen sahnede yürüyen göçebe boydan çizildi; pantolonu ve çizmesi metinden çıkınca çıplak bacakla, yalın ayak yürüdü (29 Aralık).
    Bel üstü istenen sahnede suya eğilen göçebenin de ayağı göründü, çıplaktı (30 Aralık)."""
    bas = "A nomad in his late thirties, wearing a grey wool coat, blue jeans and brown boots. Endless dunes under an orange sky. A crate stands on the right."
    ozel = f"{olay} The wind blows softly. A close-up shot of his face."
    metin = k.sahne_promptu(bas, ozel, "Natural light.")
    assert "outside the frame" in metin and "grey wool coat" in metin
    assert ("blue jeans and brown boots" in metin) == yurur
    assert ("blue jeans and brown boots" in k.gercek_sozu(bas, ozel, "Natural light.")) == yurur     # gerçek fotoğraf modeli çizmeli ayağı çıplak ayağa çevirdi
    if yurur:           # yer kalmayınca önce pantolon gider, hiçbir cümlenin yerini almaz
        monkeypatch.setattr(k, "PROMPT_HARF", len(k.sahne_promptu(bas, ozel, "Natural light.")) - 20)
        kisa = k.sahne_promptu(bas, ozel, "Natural light.")
        assert all(x in kisa for x in ("The wind blows softly.", "Endless dunes", "A crate stands")) and len(kisa) <= k.PROMPT_HARF


# Üç kişi aynı karede: kaptan, oğlu ve büyükanne. Worker üçüncüyü ikincinin hemen ardına "Third character: ..." diye yazar.
_UC_BAS = "A ferry captain in her forties, a strong woman with short curly red hair, wearing a navy wool captain's coat and black boots. The wet deck of an old white ferry at night, a white railing."
_UC_OGUL = "the son, a thin boy of eleven with straight black hair, wearing an orange life vest over a grey hoodie and blue jeans."
_UC_NINE = "the grandmother, a small old woman of seventy-five with white hair in a low bun, wearing a long purple cardigan, a brown skirt and flat brown shoes."
_UC_KOPEK = "the brown dog, a large brown dog with floppy ears."
_UC_SON = "Realistic family drama look, 40mm lens, natural light."
_UC_BABA = "the father, a tall man of fifty with a grey beard, wearing a green raincoat, black trousers and brown boots."


def _uclu(ikinci, ucuncu, olay):
    return [f"{_UC_BAS} She opens the heavy door. Wide shot, eye level. {_UC_SON}",
            f"{_UC_BAS} Second character: {ikinci} She waves. Wide shot, eye level. {_UC_SON}",
            f"{_UC_BAS} Second character: {ikinci} Third character: {ucuncu} {olay} {_UC_SON}"]


def test_ucuncu_kisi_ortak_kisma_sizmaz_ve_kadraj_ucune_gore_acilir():
    sahneler = _uclu(_UC_OGUL, _UC_NINE, "She hugs the boy and the grandmother. Medium shot, 50mm lens at eye level.")
    _, bas, ozel, son, yerler = k.yerlere_ayir(sahneler)
    assert (bas, son, yerler) == (_UC_BAS, _UC_SON, [""] * 3)
    assert ozel[2] == "She hugs the son and the grandmother. Medium wide shot from the knees up, 50mm lens at eye level."
    assert k.ikinci_ayir(sahneler)[1] == ["", _UC_OGUL, _UC_OGUL] and k.ucuncu_ayir(sahneler)[1] == ["", "", _UC_NINE]
    assert k.ucuncu_ayir(sahneler)[0][:2] == sahneler[:2]                   # iki kişilik sahnenin kadrajı değişmez


@pytest.mark.parametrize("cekim, yeni", [
    ("Close-up of her face, 85mm lens.", "Medium wide shot from the knees up, 85mm lens."), ("Medium close-up at eye level.", "Medium wide shot from the knees up at eye level."),
    ("Over-the-shoulder shot, 35mm lens.", "Medium wide shot from the knees up, 35mm lens."), ("Slow waist-up shot, 50mm lens.", "Slow medium wide shot from the knees up, 50mm lens."),
    ("Wide shot, 24mm lens.", None), ("Medium wide shot, 24mm lens.", None), ("Macro insert shot of the key, 100mm lens.", None), ("She walks close to the shore.", None)])
def test_ucuncu_kisiyle_yakin_cekim_acilir(cekim, yeni):
    assert k._ucluye_genis(cekim) == (yeni or cekim)


_KALAS_YERI = "A man of forty. The old stone courtyard lies in the sun. The wooden plank lies across the gap, its rough brown surface gleaming in the light. A breeze stirs the dust."


@pytest.mark.parametrize("olay, kalan", [
    ("He steadies the rough brown plank across the dark ravine.", ""), ("He pushes the plank as the goat steps onto it.", " A deep gap splits the ground under the plank."),
    ("They step off the plank together.", None), ("He lifts the boy.", None), ("He lays a second plank beside it.", None), ("He carries the plank's owner.", None)])
def test_elindeki_esya_mekanda_bir_daha_cizilmez(olay, kalan):
    """15:00 videosu (31 Aralık): "The wooden plank lies across the gap" mekân sözü ile elindeki kalas iki kalas oldu, ikincisi havada belirdi."""
    cumle = " The wooden plank lies across the gap, its rough brown surface gleaming in the light."
    assert k.elindeki_esya(_KALAS_YERI, olay) == (_KALAS_YERI if kalan is None else _KALAS_YERI.replace(cumle, kalan))
    assert ("lies across the gap" in k.sahne_promptu(_KALAS_YERI, f"{olay} Medium wide shot, eye level.", "Real film frame.")) is (kalan is None)


_KUYU_YERI = ("A boy of ten. Interior of a stone well chamber, damp earthen floor. The wooden bucket hangs from a rope at the mouth, the rope lies coiled on the left, the stone steps lead up on the right. "
              "A faint sky filters through.")


@pytest.mark.parametrize("olay, kalan", [
    ("He lifts the wooden bucket with both arms, pulling the hemp rope upward.", "The stone steps lead up on the right."), ("He climbs the steps.", None), ("He looks at the bucket.", None),
    ("He pulls the rope.", "The wooden bucket hangs from a rope at the mouth, the stone steps lead up on the right."),
    ("He tips the bucket over the puppy.", "The rope lies coiled on the left, the stone steps lead up on the right.")])
def test_elindeki_esyanin_yeri_cumlenin_ortasindan_kesilmez(olay, kalan):
    """Kuyudaki çocuk (1 Ocak, 21:00): kalıp "at the mouth, the rope lies" sözünün ortasından tutmuş, metinde "The wooden bucket hangs from a rope at A faint, dull gray sky" kalmıştı."""
    cumle = "The wooden bucket hangs from a rope at the mouth, the rope lies coiled on the left, the stone steps lead up on the right."
    assert k.elindeki_esya(_KUYU_YERI, olay) == (_KUYU_YERI.replace(cumle, kalan) if kalan else _KUYU_YERI)
    assert k.elindeki_esya(_KUYU_YERI, olay, True) == _KUYU_YERI


@pytest.mark.parametrize("olay, tek", [
    ("He lifts the wooden bucket with both arms. Water drips.", True), ("He steadies himself on the ledge, the bucket now empty, and lets it descend.", True), ("He pulls the rope.", False), ("He looks at the bucket.", False)])
def test_askidan_alinan_kova_karede_tek_kalir(olay, tek):
    """21:00 videosu (1 Ocak): yer cümlesi düşse de ana karede asılı duran kova, elindekinin yanında bir daha çizildi."""
    kare = k.sahne_promptu(_KUYU_YERI, f"{olay} Medium wide shot, eye level.", "Real film frame.")
    ilk = re.split(r"(?<=[.])\s", olay)[0]
    assert (f"{ilk} The frame shows one single wooden bucket, the one in his hands; the place where it hung is empty." in kare) is tek
    assert ("The wooden bucket hangs" in kare) is not tek


def test_asili_duran_kapi_ve_ip_yerinde_kalir():
    yer = "A man. The heavy rope hangs from the beam. The old lantern hangs from a hook by the door. The gate hangs on its hinges."
    assert k.elindeki_esya(yer, "He pulls the rope and pushes the gate.") == yer
    assert k.elindeki_esya(yer, "He raises the lantern.") == yer.replace(" The old lantern hangs from a hook by the door.", "")


@pytest.mark.parametrize("ikinci, ucuncu, olay, gorunur", [
    (_UC_NINE, _UC_KOPEK, "She tightens the strap while the grandmother strokes the dog's neck.", True), (_UC_KOPEK, _UC_NINE, "The dog stops and the grandmother kneels beside the tired dog.", True),
    (_UC_NINE, _UC_KOPEK, "The dog digs in the sand and the grandmother watches.", False), (_UC_NINE, _UC_KOPEK, "The dog hides behind the grandmother.", False),
    (_UC_NINE, _UC_KOPEK, "She wraps the dog's head in a scarf that covers its eyes.", False), (_UC_NINE, _UC_KOPEK, "She pushes the bone through the gap, the dog barking.", False),
    (_UC_NINE, _UC_KOPEK, "She ties the dog to the rail while the grandmother waits.", True),
    (_UC_NINE, _UC_KOPEK, "She lifts the bag, the grandmother’s hands clutching the dog’s fur.", True), (_UC_NINE, _UC_KOPEK, "The grandmother clings to the dog.", True),
    (_UC_NINE, _UC_KOPEK, "The grandmother strokes the dog's neck. Dust trails behind their feet.", True),
    (_UC_NINE, _UC_KOPEK, "She walks along the deck with the grandmother and the dog trots beside them.", False),
    (_UC_NINE, _UC_OGUL, "She hugs the grandmother and the son.", False)])
def test_iki_kisinin_arasindaki_hayvanin_basi_gorunur(ikinci, ucuncu, olay, gorunur):
    """15:00 provası (31 Aralık): dede kayışı sıkarken eşeğin başı önlüğün arkasında kaldı."""
    metin = k.sahne_promptu(_UC_BAS, f"{olay} Medium wide shot, eye level.", _UC_SON, ikinci=ikinci, ucuncu=ucuncu)
    assert ("The whole head of the dog, with both eyes and both ears, is in plain sight, in front of everyone's clothes." in metin) is gorunur and len(metin) <= k.PROMPT_HARF
    yakin = k.sahne_promptu(_UC_BAS, f"{olay} A close-up shot.", _UC_SON, ikinci=ikinci, ucuncu=ucuncu)
    assert "in plain sight" not in yakin


@pytest.mark.parametrize("ikinci, ucuncu, ilk", [
    (_UC_OGUL, _UC_NINE, "Three people, two women and one boy, act in this shot, each only in their own clothes: the ferry captain with short curly red hair in a navy wool captain's coat and black boots, the son with straight "
     "black hair in an orange life vest and blue jeans and the grandmother with white hair in a long purple cardigan, a brown skirt and flat brown shoes."),
    (_UC_KOPEK, _UC_NINE, "Two women and one real living dog act in this shot, each person only in their own clothes: the ferry captain with short curly red hair in a navy wool captain's coat and black "
     "boots and the grandmother with white hair in a long purple cardigan, a brown skirt and flat brown shoes."),
    (_UC_NINE, _UC_KOPEK, "Two women and one real living dog act in this shot, each person only in their own clothes: the ferry captain with short curly red hair in a navy wool captain's coat and black "
     "boots and the grandmother with white hair in a long purple cardigan, a brown skirt and flat brown shoes.")])
def test_uc_kisilik_metin_herkesi_kendi_giysisi_ve_referansiyla_anar(ikinci, ucuncu, ilk):
    metin = k.sahne_promptu(_UC_BAS, "The ferry captain leads them along the deck. Wide shot, eye level.", _UC_SON, ikinci=ikinci, nesne="the brass lantern, a small brass lantern.",
                            yuzler=("the main character",), ucuncu=ucuncu)
    assert metin.startswith(ilk) and len(metin) <= k.PROMPT_HARF
    assert f"The second reference image shows another character: {ikinci}" in metin and f"The third reference image shows one more character: {ucuncu}" in metin
    assert metin.index("The second reference") < metin.index("The third reference") < metin.index("The fourth reference") < metin.index("The fifth reference image is the face of the main character")
    assert "The ferry captain leads them along the deck." in metin


@pytest.mark.parametrize("olay, sira", [
    ("The ferry captain sits on the wooden bench between the son and the grandmother, one arm around each of them.", 0), ("The son stands between her and the grandmother.", 1),
    ("The grandmother sits between the ferry captain and the son.", 2), ("She hugs the son while the grandmother stands between them.", 2), ("She walks between the two, holding their hands.", 0),
    ("She looks between the trees and the boat.", None), ("She holds the lantern between her hands and the rail.", None), ("She leads the son and the grandmother.", None),
    ("She leads the son and the grandmother across the deck, holding their hands.", 0), ("The grandmother embraces her and the son.", 2), ("She hugs the son and smiles.", None)])
def test_ortadaki_kisi_ilk_cumlede_de_ortada_sayilir(olay, sira):
    """Model üç kişiyi sayıldıkları sırayla soldan sağa dizdi: ortada oturacak kaptan en sola geçti (29 Aralık)."""
    assert k.ortadaki(_UC_BAS, olay, _UC_OGUL, _UC_NINE) == sira
    ilk = k.iki_kisilik(_UC_BAS, olay, _UC_OGUL, False, _UC_NINE).split(": ")[1]
    yerler = [ilk.index(x) for x in ("ferry captain", "the son", "the grandmother")]
    assert sorted(range(3), key=yerler.__getitem__)[1] == (1 if sira is None else sira)


@pytest.mark.parametrize("olay, cumle", [
    ("The ferry captain sits between the son and the grandmother, one arm around each of them.", "The main character has only two arms: one lies around the son, the other lies around the grandmother."),
    ("She hugs the crying son and the old grandmother close.", "The main character has only two arms: one lies around the son, the other lies around the grandmother."),
    ("She wraps her arms around both of them.", "The main character has only two arms: one lies around the son, the other lies around the grandmother."),
    ("The grandmother embraces her and the son.", "The grandmother has only two arms: one lies around the main character, the other lies around the son."),
    ("She leads the son and the grandmother across the deck, holding their hands.", "The main character has only two hands: one holds the hand of the son, the other holds the hand of the grandmother."),
    ("She holds the son and the grandmother by the hand.", "The main character has only two hands: one holds the hand of the son, the other holds the hand of the grandmother."),
    ("She hugs the son and smiles.", ""), ("She hugs the son while the grandmother holds the cup.", ""), ("All three hug each other.", ""), ("She holds the son's hand.", ""), ("The son hugs her.", "")])
def test_ikisine_birden_sarilanin_kollari_sayilir(olay, cumle):
    """İki kolu omuzlarda olan kaptanın kucağında iki eli daha duruyordu (29 Aralık)."""
    assert k.ikisini_tutan(_UC_BAS, olay, _UC_OGUL, _UC_NINE) == cumle
    metin = k.sahne_promptu(_UC_BAS, olay, _UC_SON, ikinci=_UC_OGUL, ucuncu=_UC_NINE)
    assert metin.count("has only two") == (1 if cumle or "She hugs the son" in olay else 0) and cumle in metin


@pytest.mark.parametrize("tarif, giysiler", [
    ("the granddaughter, a seven-year-old girl with two black braids, a round freckled face, a bright red knitted sweater, blue jeans and white sneakers.",
     "in a bright red knitted sweater, blue jeans and white sneakers"),
    ("the old caretaker, a tall man of seventy with a grey moustache, a worn brown corduroy jacket, grey trousers and a flat dark green cap.",
     "in a worn brown corduroy jacket, grey trousers and a flat dark green cap"),
    ("the old woman, a thin woman of eighty with short white hair, a dark green wool coat and a wooden cane.", "in a dark green wool coat"),
    ("the nurse, a woman of forty with short hair in a white uniform and black and gold shoes.", "in a white uniform and black and gold shoes"),
    ("the little brother, a boy of seven with straight brown hair and freckles, wearing a red and white striped sweater, beige shorts and white sneakers.",
     "in a red and white striped sweater, beige shorts and white sneakers"),
    ("the guard, a man of fifty with grey hair, a long, heavy grey coat, black trousers and a rifle.", "in a long, heavy grey coat and black trousers")])
def test_yan_kisinin_butun_giysisi_ilk_cumlede_yazar(tarif, giysiler):
    """Uzayan üç kişilik metinde yan kişinin giysisi yalnız ilk cümlede kalır; "wearing" yazılmayan tarifin pantolonu ve ayakkabısı orada yoktu (29 Aralık)."""
    for ikinci, ucuncu in ((tarif, _UC_NINE), (_UC_NINE, tarif)):
        assert giysiler in k.iki_kisilik(_UC_BAS, "She waves.", ikinci, False, ucuncu)


def test_ucuncu_karakter_hayvansa_insan_sozcukleriyle_tanitilmaz():
    """"Same face, hair, age, body and clothes" baykuşun yerine çocuk çizdirmişti (24 Aralık); üçüncü karakter köpekken yine yazılıyordu."""
    kopek = "the dog, a large shaggy brown sheepdog with floppy ears, a white chest and a worn green leather collar."
    for yuzler in ((), ("the main character", "the son")):
        metin = k.sahne_promptu(_UC_BAS, "She pulls the son and the dog close on the stone bench, one arm around each of them. The son leans his head on her shoulder.", _UC_SON,
                                ikinci=_UC_OGUL, ucuncu=kopek, yuzler=yuzler)
        kopeginki = metin[metin.index("The third reference image"):].split("The fourth")[0]
        assert "It is a real living dog exactly as" in kopeginki and "clothes" not in kopeginki.split("The main character")[0] and "Both keep" not in metin
        assert "one lies around the son, the other lies around the dog" in metin and len(metin) <= k.PROMPT_HARF


def test_hayvanin_eli_sayilmaz():
    kopek = "the dog, a brown medium-sized dog with a white chest and a red collar."
    for ikinci, ucuncu in ((_UC_OGUL, kopek), (kopek, _UC_OGUL)):
        assert k.ikisini_tutan(_UC_BAS, "She leads the son and the dog across the deck, holding their hands.", ikinci, ucuncu) == ""
        assert "one lies around the son" in k.ikisini_tutan(_UC_BAS, "She pulls the son and the dog close on the bench, one arm around each of them.", _UC_OGUL, kopek)
        metin = k.sahne_promptu(_UC_BAS, "She leads the son and the dog across the deck, holding their hands.", _UC_SON, ikinci=ikinci, ucuncu=ucuncu)
        assert "hand of the dog" not in metin and "one real living dog" in metin


def test_kucaklayan_kahraman_degilse_onun_kollari_yazilmaz():
    kol = "The main character has only two arms and both of them hold the {}."
    for olay, kim in (("She hugs the grandmother while the son waves.", "grandmother"), ("She carries the son in her arms.", "son"), ("The grandmother hugs the son.", ""), ("The son hugs her.", "")):
        metin = k.sahne_promptu(_UC_BAS, olay, _UC_SON, ikinci=_UC_OGUL, ucuncu=_UC_NINE)
        assert (kol.format(kim) in metin) if kim else "has only two arms" not in metin, olay
    assert "has only two arms" not in k.sahne_promptu(_UC_BAS, "The son hugs her.", _UC_SON, ikinci=_UC_OGUL)
    assert kol.format("son") in k.sahne_promptu(_UC_BAS, "She kneels and hugs him.", _UC_SON, ikinci=_UC_OGUL)


@pytest.mark.parametrize("yer, kalan", [
    ("The wet deck of an old white river ferry at night in heavy rain, a white steel railing, wooden benches and a round life ring on the wall.", "The wet deck of an old white river ferry at night in heavy rain"),
    ("A narrow mountain road in a snowstorm, tall black pines, a broken wooden fence, deep tyre tracks and a small stone bridge over a frozen stream.", "A narrow mountain road in a snowstorm")])
def test_uc_kisilik_uzun_metinde_yer_ve_hava_kalir(yer, kalan):
    """Yerin cümlesi metin sınırının dışında kalınca sağanakta geçen filmin finali kuru güvertede çizildi (29 Aralık)."""
    bas = ("A ferry captain in her forties, a strong woman with short curly red hair, freckles and green eyes, wearing a navy wool captain's coat with brass buttons, dark grey trousers and "
           f"black rubber boots. {yer} The wheelhouse door stands on the left, the orange lifeboat hangs on the right. Cold blue night with yellow deck lamps, navy, white and orange palette.")
    for olay in ("She leads the son and the grandmother across the wet deck, holding their hands. The son looks up at her. Yellow lamp light strikes from the left. Full-body shot, 35mm lens at eye level.",
                 "She sits on the bench between the son and the grandmother, one arm around each of them. The son leans his head on her shoulder. The grandmother holds a steaming tin cup. Medium shot."):
        for kimlik in (k.KIMLIK, k.YAN_KIMLIK):
            metin = k.sahne_promptu(bas, olay, "Realistic family rescue drama look, 40mm lens, handheld camera, natural light, fine skin and fabric texture.", kimlik, ikinci=_UC_OGUL, ucuncu=_UC_NINE,
                                    yuzler=("the main character", "the son", "the grandmother"))
            assert kalan in metin and len(metin) <= k.PROMPT_HARF
            assert metin.count("as there, wearing nothing of the main character") == 1 and "Both keep the same face" in metin


def test_iki_kisilik_uzun_metinde_yerin_ilk_parcasi_kalir():
    """Yerin cümlesi bütün sığmayınca büsbütün düşüyordu: gece ve sağanak metinde hiç yoktu (31 Aralık)."""
    yer = "A narrow old city street at night in heavy rain"
    bas = ("A bicycle courier in her twenties, a wiry woman with short curly red hair, freckles and green eyes, wearing a yellow rain jacket with a reflective stripe, dark grey trousers and black "
           f"trainers. {yer}, wet cobblestones, closed shops with metal shutters, a red neon pharmacy sign and a row of bare plane trees along the kerb. The bus stop stands on the left, the pharmacy "
           "stands on the right. Cold blue night with yellow street lamps, navy, white and orange palette.")
    olay = ("She holds the glass bottle in both hands and offers it to the old woman, rain dripping from her sleeves. The old woman reaches out with trembling fingers and her eyes fill with relief. "
            "Yellow lamp light strikes from the left. Full-body shot, 35mm lens at eye level.")
    metin = k.sahne_promptu(bas, olay, "Realistic drama look, 40mm lens, handheld camera, natural light, fine skin and fabric texture.", k.KIMLIK, yuzler=("the main character", "the old woman"),
                            ikinci="the old woman, a small woman of seventy-five with white hair in a low bun, wearing a dark green wool coat with large buttons, a grey scarf and black boots.",
                            nesne="the glass bottle, a palm-sized round glass medicine bottle with a cork and a paper label.")
    assert f"{yer}. " in metin and "bare plane trees" not in metin and len(metin) <= k.PROMPT_HARF


def test_uc_kisinin_cinsi_ilk_cumlede_yazar():
    """"The ferry captain with short curly red hair" kadını söylemiyordu, kaptan bir denemede erkek yüzlü çizildi (29 Aralık)."""
    def ilk(ikinci, ucuncu):
        return k.iki_kisilik(_UC_BAS, "She waves.", ikinci, False, ucuncu).split(" act in this shot")[0]
    assert ilk(_UC_NINE, _UC_OGUL) == "Three people, two women and one boy," and ilk(_UC_OGUL, _UC_BABA) == "Three people, one woman, one boy and one man,"
    assert ilk(_UC_NINE, _UC_NINE.replace("grandmother", "aunt")) == "Three women" and ilk(_UC_OGUL, _UC_KOPEK) == "Two people, one woman and one boy, and one real living dog"
    assert ilk(_UC_OGUL, "the traveler, a slim teenager with black hair, wearing a green jacket.") == "Three people"


def test_uc_kisilik_uzun_metinde_yer_ve_isik_kalir_kisi_tarifi_kisalir():
    """Giysiler ilk cümlede, görünüşler portrelerdedir; tarifler uzun kalınca mekânın ve ışığın cümlesi düşüyordu."""
    olay = "The ferry captain leads the son and the grandmother across the wet deck. Yellow lamp light strikes from the left. Wide shot, 35mm lens at eye level."
    metin = k.sahne_promptu(_UC_BAS.replace("a white railing.", "a white steel railing, wooden benches and a round life ring on the wall. The wheelhouse door stands on the left, the orange lifeboat hangs on the right. "
                                            "Cold blue night with yellow deck lamps, navy, white and orange palette."), olay, _UC_SON, ikinci=_UC_OGUL, ucuncu=_UC_NINE,
                            nesne="the brass lantern, a palm-sized round brass lantern with scratched glass.", yuzler=("the main character", "the son", "the grandmother"))
    assert len(metin) <= k.PROMPT_HARF and "another character: the son, a thin boy of eleven with straight black hair. " in metin
    assert "one more character: the grandmother, a small old woman of seventy-five with white hair in a low bun. " in metin
    assert "Yellow lamp light strikes from the left." in metin and "The wet deck of an old white ferry at night" in metin and "the seventh is the face of the grandmother" in metin
    kisa = k.sahne_promptu(_UC_BAS, "The ferry captain waves.", _UC_SON, ikinci=_UC_OGUL, ucuncu=_UC_NINE)
    assert _UC_OGUL in kisa and _UC_NINE in kisa                              # yer varsa tarifler tam kalır


@pytest.mark.parametrize("tarif, yeni", [
    ("the grandmother, a small old woman of seventy-five with white hair in a low bun and round glasses, wearing a long purple cardigan, a brown skirt and flat brown shoes.",
     "the grandmother, a small old woman of seventy-five with white hair in a low bun and round glasses."),
    ("the granddaughter, a seven-year-old girl with two black braids, a round freckled face, a bright red knitted sweater, blue jeans and white sneakers.",
     "the granddaughter, a seven-year-old girl with two black braids and a round freckled face."),
    ("the mail clerk, a man in his forties with a brown mustache and round glasses, wearing a dark blue uniform, a flat cap and black boots.",
     "the mail clerk, a man in his forties with a brown mustache, round glasses and a flat cap."),
    ("the caretaker, a tall man in a long, worn coat.", "the caretaker, a tall man."), ("the brown dog, a large brown dog with floppy ears and a green leather collar.", None),
    ("the ghost, a pale thin girl.", None)])
def test_giysileri_dusen_tarifte_yuz_ve_gozluk_kalir(tarif, yeni):
    """Büyükannenin portresinde gözlük vardı, kısalan metinde yazmayınca karede gözlüksüz çizildi (29 Aralık)."""
    assert k.giysileri_dusen(tarif) == (yeni or tarif)


def test_ucuncu_kisi_sahneye_kendi_portresiyle_girer(tmp_path, monkeypatch):
    from PIL import Image

    promptlar, cizimler = [], []
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: promptlar.extend(p) or list(range(len(p))))
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [0.7] * len(a))

    def ciz(pipe, kod, w, h, tohum, cihaz, referanslar=None):
        gorsel = Image.new("RGB", (64, 64))
        cizimler.append((promptlar[kod], referanslar, gorsel))
        return gorsel

    monkeypatch.setattr(k, "ciz", ciz)
    monkeypatch.setattr(k, "OLCEK_ACIK", False)
    sahneler = [*_uclu(_UC_OGUL, _UC_NINE, "She hugs the son and the grandmother. Wide shot, eye level."),
                f"{_UC_BAS} Second character: {_UC_NINE} She waves at the grandmother. Wide shot, eye level. {_UC_SON}"]
    sonuc = k.kareleri_uret(sahneler, 64, 64, 42, 1, str(tmp_path), "cpu")
    portreler = {("ogul" if "son" in p.split(",")[0] else "nine"): id(g) for p, r, g in cizimler if p.startswith("Full-body portrait of")}
    assert len(portreler) == 2 and len(sonuc["kareler"]) == 4                # büyükanne iki sahnede de aynı portreden
    ana = next(id(g) for p, r, g in cizimler if r is None and not p.startswith("Full-body portrait of"))
    assert [[id(x) for x in r] for p, r, _ in cizimler[-4:]] == [[ana], [ana, portreler["ogul"]], [ana, portreler["ogul"], portreler["nine"]], [ana, portreler["nine"]]]


def test_yan_kisinin_yarasi_ve_biyigi_ucuncu_yazilinca_da_ayni_metni_alir():
    tarif = "the smith, a man in his thirties with a bushy mustache and a scar on his chin, wearing a leather apron."
    for islev in (k.yara_yaz, k.yalniz_biyik, k.kir_sakalli_sac):
        iki, uc = (islev(f"A girl. A yard. {ad} character: {tarif} She waves.") for ad in ("Second", "Third"))
        assert uc == iki.replace("Second", "Third")


def test_yana_donuk_yerde_cift_noktalama_kalmaz():
    """Soldaki çeşme ile sağdaki kapı çıkınca "wooden shutters; ; late afternoon" kalıyordu."""
    bas = ("A man in a yellow jacket. A narrow cobbled street, stone houses with wooden shutters; a stone fountain on the left, a blue wooden door on the right; "
           "late afternoon, low warm sunlight from the left.")
    yeni = k.yana_donuk_yer(bas)
    assert "wooden shutters; late afternoon" in yeni and "fountain" not in yeni and "door" not in yeni


@pytest.mark.parametrize("tarif, tur, adi", [
    ("the Luna, small white cat with blue eyes.", "cat", "luna"), ("the Rex, German shepherd with a scar on its ear.", "dog", "rex"), ("the Zeus, tall white stallion.", "stallion", "zeus"),
    ("the Boncuk, 3-year-old golden retriever with a green scarf.", "dog", "boncuk")])
def test_adiyla_yazilan_hayvan_hayvan_sayilir(tarif, tur, adi):
    """Bot adlı hayvanı "a" koymadan yazar: "the Luna, small white cat ..." ne hayvan ne insan sayılıyor, gerçek bedeni istenmiyor, ikincisi sorulmuyordu."""
    tarif = k.turunu_yaz(tarif)
    assert k.adlari(tarif) == [tur, adi] and k.gercek_beden(tarif).startswith(f"A real living {tur}")


@pytest.mark.parametrize("tarif", ["the Mira, 5-year-old girl with a dog in her arms.", "the Ali, old shepherd with a dog.", "the Kaan, 30-year-old man in a wolf mask.", "the Can, dog walker in a red cap.",
                                   "the Ada, girl who feeds the cat."])
def test_adiyla_yazilan_insan_hayvan_sayilmaz(tarif):
    assert not k.gercek_beden(tarif) and k.adlari(tarif) == [tarif.split(",")[0][4:].lower()]


def test_kucaklanan_adli_kisi_cinsiyle_anilir():
    assert k.kucaktaki("A woman in a red coat.", "She carries Deniz out of the house.", "the Deniz, 6-year-old boy in blue pajamas.") == "the boy Deniz"
    assert k.kucaktaki("A woman in a red coat.", "She hugs the dog.", "the dog, a small white terrier.") == "the dog"


def test_robot_yan_karakterden_insan_yuzu_istenmez():
    """Altı tekerlekli keşif robotuna "same face, hair, age, body and clothes" yazılıyordu."""
    rover, adam = "the rover, a small six-wheeled robot with one round camera eye.", "An astronaut, a man of 50, wearing a white spacesuit."
    assert k.makine_mi(rover) and k.insan_ve_hayvan(adam, {}, rover) == "One man and one small six-wheeled robot act in this shot."
    metin = k.sahne_promptu(_OGLAN, "The boy runs to it. Full-body shot, 35mm lens.", "Photorealistic film.", ikinci=rover)
    assert metin.startswith("One boy and one small six-wheeled robot act in this shot. ") and f"{rover} It is built exactly as in that image" in metin and "Same face, hair" not in metin
    for insan in ("the Mira, 5-year-old girl with a toy robot.", "the engineer, a robot engineer in a blue coat.", "the dog, a small white terrier.", ""):
        assert not k.makine_mi(insan) and not k.insan_ve_hayvan(adam, {}, insan)


# On bir konunun metin provası (31 Aralık)
PIGLET = "the piglet, a small pink piglet with a black spot on its back."
AVCI = "the hunter, a bearded man of fifty, wearing a brown fur coat."
KURT = "A grey wolf with a torn left ear and yellow eyes. A frozen lake. Second character: " + AVCI + " "


def test_olculmemis_hayvandan_insan_yuzu_ve_giysisi_istenmez():
    assert k._ikinci_hayvan(PIGLET, "") == {"ad": "piglet", "ortu": ""}
    assert not any(k._ikinci_hayvan(x, "") for x in ("the monkey, a toy monkey.", "the robot, a small robot.", "the boy, a boy of six."))
    assert k.makine_mi("the monkey, a toy monkey.") and not any(map(k.makine_mi, ("the girl, a doll-like girl of six.", "the monkey, a small brown monkey.", "the man, a toy maker of sixty.")))
    assert k._ikinci_hayvan("the monkey, a small brown monkey.", "Pixar style 3D animation.") == {}


@pytest.mark.parametrize("olay, kadraj", [
    ("The hunter kneels and opens the trap with both hands. A medium shot from the side.", "A medium wide shot from the knees up from the side."),
    ("The hunter kneels and opens the trap with both hands. A close-up shot.", "A close-up shot."),
    ("The hunter hugs the wolf. A medium shot from the side.", "A medium shot from the side."),                   # sarılan ikili bel planına sığar
    ("The hunter kneels and opens the trap. A medium close-up shot.", "A medium close-up shot.")])
def test_hayvana_yardim_eden_kisinin_elleri_kadrajda_kalir(olay, kadraj):
    assert k.ikinci_ayir([KURT + olay])[0][0].endswith(kadraj)


def test_ortusu_yazilmayan_hayvanin_cumlesi_yarim_kalmaz():
    for x in (k.IKINCI_HAYVAN, k.KISA_IKINCI_HAYVAN, k.UCUNCU_HAYVAN, k.KISA_UCUNCU_HAYVAN):
        m = k._ortusuz(x.format(tarif="{tarif}", ad="piglet", ortu=""))
        assert "covered in" not in m and "{tarif}" in m and " ," not in m and " ;" not in m


def test_insan_kahramanin_bel_plani_degismez():
    m = "A man of forty, wearing a red coat. A field. Second character: the dog, a white terrier. He feeds the dog. A medium shot."
    assert k.ikinci_ayir([m])[0][0].endswith("A medium shot.")


def test_bebek_ayakta_durmaz():
    p = k.ikinci_prompt("the baby, a 6-month-old baby wrapped in a yellow blanket.", "Real film frame.")
    assert "Standing" not in p and "Lying alone on its back" in p
    assert "Standing alone" in k.ikinci_prompt("the toddler, a two-year-old toddler in a red coat.", "Real film frame.")


DUELLO_RAKIBI = "the rival, a tall man of thirty with long white hair, wearing a black kimono and a red scarf."


def test_kucaktaki_bebek_ikinci_kez_sayilmaz():
    """"Two people act in this shot: ... the baby in a white onesie" kucağa ikinci bir bebek çizdirdi (31 Aralık, bebek provası, tohum 11)."""
    dede = "An old man of seventy-two, wearing a grey wool cardigan and brown trousers. A small wooden cabin."
    olay = "He lifts the baby out of the cradle and holds it against his chest. A medium shot."
    assert k.iki_kisilik(dede, olay, "the baby, a 6-month-old baby in a white long-sleeved onesie.", True) == ""
    m = k.sahne_promptu(dede, olay, "Film look.", ikinci="the baby, a 6-month-old baby in a white long-sleeved onesie.")
    assert "act in this shot" not in m and k.BEBEK_KOL.format("the baby") in m
    assert k.IKI_KOL.format("the puppy") in k.sahne_promptu(dede, "He holds the puppy against his chest. A medium shot.", "Film look.", ikinci="the puppy, a small brown puppy.")
    assert k.iki_kisilik(dede, "He lifts the boy. A medium shot.", "the boy, a 6-year-old boy in a red coat.", True).startswith("A man and a boy act in this shot")


@pytest.mark.parametrize("bas, yan, olay, yalniz", [
    ("A samurai of forty with a black topknot, wearing a blue kimono.", DUELLO_RAKIBI, "The rival kneels in the snow and he lowers the sword.", False),
    ("A man of forty, wearing a blue kimono.", DUELLO_RAKIBI, "The rival falls, but he catches the sword.", False),
    ("A woman of forty, wearing a blue kimono.", DUELLO_RAKIBI, "The rival kneels in the snow and he lowers his head.", True),            # rakip erkek, kahraman kadın
    ("A man of forty, wearing a blue kimono.", DUELLO_RAKIBI, "The rival kneels in the snow and lowers his head.", True)])
def test_baglactan_sonraki_yeni_ozne_kahramandir(bas, yan, olay, yalniz):
    assert k.ikincinin_isi(bas, olay + " A medium shot.", yan) == yalniz


GOL_BALIKCISI = "An old fisherman of seventy with a white beard, wearing a navy sweater. A small rowing boat on a calm lake. "
TORUNU = "the grandson, a 9-year-old boy with short brown hair, wearing an orange life vest."


@pytest.mark.parametrize("olay, birlikte", [
    ("They lift a big silver fish out of the water together and laugh. A close-up shot.", True), ("Their hands pull the rod up. A close-up shot.", True),
    ("Key object: the rod, a bamboo fishing rod. They pull the rod up. A wide shot.", True),
    ("He lifts a big silver fish out of the water. A close-up shot.", False), ("The wolves circle the boat. They howl. A wide shot.", False)])
def test_ikisi_birlikte_olan_sahne_yan_kisiyi_unutmaz(olay, birlikte):
    s = [f"{GOL_BALIKCISI}Second character: {TORUNU} He hands the rod to his grandson. A medium shot.", GOL_BALIKCISI + olay]
    assert k.ikinci_ayir(s)[1] == [TORUNU, TORUNU if birlikte else ""]


@pytest.mark.parametrize("kahraman, yan, olay, birlikte", [
    ("A dentist, a woman in her 30s, wearing a blue tunic.", "the boy, a boy of eight, wearing jeans.", "She gives him a high five.", True),
    ("A dentist, a woman in her 30s, wearing a blue tunic.", "the boy, a boy of eight, wearing jeans.", "She reads his letter.", False),
    ("A dentist, a woman in her 30s, wearing a blue tunic.", "the boy, a boy of eight, wearing jeans.", "She thinks about him.", False),
    ("A man of forty, wearing a grey coat.", "the wife, a woman in her 30s, wearing a red dress.", "He lifts her into the air.", True),
    ("A man of forty, wearing a grey coat.", "the wife, a woman in her 30s, wearing a red dress.", "He looks at her photo.", False),
    ("A woman of forty, wearing a grey coat.", "the daughter, a girl of eight, wearing jeans.", "She tickles her, they both laugh.", True),
    ("A woman of forty, wearing a grey coat.", "the daughter, a girl of eight, wearing jeans.", "She and the dog look at each other.", False),
    ("A man of forty, wearing a grey coat.", "the son, a boy of eight, wearing jeans.", "He shows him the sea.", True),          # ikisi de erkek: fiilin hemen ardındaki "him" kahramanın kendisi olamaz
    ("A man of forty, wearing a grey coat.", "the son, a boy of eight, wearing jeans.", "He closes the door behind him.", False)])
def test_yan_kisi_zamirle_anilinca_sahnede_kalir(kahraman, yan, olay, birlikte):
    """"She gives him a high five" (1 Ocak): çocuğun adı geçmeyen sahnede dişçi tek başına çiziliyordu."""
    s = [f"{kahraman} A bright room. Second character: {yan} The {yan.split(',')[0][4:]} waves. A medium shot.", f"{kahraman} A bright room. {olay} A medium shot."]
    assert k.ikinci_ayir(s)[1][1] == (yan if birlikte else "")


def test_ikisi_kim_belli_degilse_yan_kisi_eklenmez():
    s = [f"{GOL_BALIKCISI}Second character: {TORUNU} He hands the rod to his grandson. A medium shot.", f"{GOL_BALIKCISI}Second character: {DUELLO_RAKIBI} The rival waves. A medium shot.", f"{GOL_BALIKCISI}They laugh. A wide shot."]
    assert k.ikinci_ayir(s)[1][2] == ""
    ikiz = "Two twin sisters of eight, wearing green overalls. A farmyard. "
    s = [f"{ikiz}Second character: {PIGLET} They chase the piglet. A wide shot.", f"{ikiz}They laugh. A wide shot."]
    assert k.ikinci_ayir(s)[1][1] == ""


@pytest.mark.parametrize("kahraman, genis", [
    ("A huge grey elephant with a broken left tusk.", True), ("A tall silver robot with one round blue eye and long thin arms.", True), ("A tiny fairy with transparent wings.", False)])
def test_fil_ve_robotla_insan_dizden_yukari_cizilir(kahraman, genis):
    s = f"{kahraman} An attic. Second character: {TORUNU} The grandson winds the music box. A medium shot, static camera."
    assert k.ikinci_ayir([s])[0][0].endswith("A medium wide shot from the knees up, static camera." if genis else "A medium shot, static camera.")


def test_beden_sifati_sacin_onune_yazilmaz():
    m = k.sahne_promptu("A samurai of forty, stocky, black topknot, wearing a dark blue kimono. A snowy grove.", "The samurai faces the rival. A wide shot.", "Film look.", k.KIMLIK, DUELLO_RAKIBI)
    assert "with a black topknot in a dark blue kimono" in m and "stocky, black topknot in" not in m


def test_hayvanli_sahnede_yuzun_insan_oldugu_soruyla_sorulur():
    """Aşağıdaki bulucu sözü ("a human face.") sorunun adını ezmişti."""
    assert k.INSAN_MI.endswith("?") and not k.INSAN_YUZU.endswith("?")
    assert '("insan", INSAN_MI, True)' in Path(k.__file__).read_text(encoding="utf-8")


def test_ana_gorselde_ucurumun_ustundeki_kalas_cizilmez():
    """Mekân sözündeki kalas ana görselde avluyu kaplayan tahta yola döndü, boş yerin karesine ve sahnelere geçti (31 Aralık). Uçurum kalır; kalası kimse kaldırmıyorsa o da kalır."""
    olay = "He steadies the rough brown plank across the dark ravine."
    m = k.ana_prompt(_KALAS_YERI, ["He looks around.", olay], "Film look.")
    assert "plank" not in m and "A deep gap splits the ground across the place." in m
    assert "The wooden plank lies across the gap" in k.ana_prompt(_KALAS_YERI, ["He walks over the plank."], "Film look.")
    # Uçurumsuz eşya yerinde durur: "The chest stands by the wall" ana görselde sonraki sahnelere örnektir
    sandik = _KALAS_YERI.replace("The wooden plank lies across the gap", "The wooden chest stands by the wall")
    assert "The wooden chest stands by the wall" in k.ana_prompt(sandik, ["He opens the chest and lifts the chest."], "Film look.")


@pytest.mark.parametrize("dunya, kalan", [
    ("A muddy mountain road outside a stone village in 1921, a wooden ox cart loaded with crates stands on the left, a low stone wall runs along the right, snowy peaks behind, cold pale morning light.",
     "A muddy mountain road outside a stone village in 1921, snowy peaks behind, cold pale morning light."),
    ("A small village bakery with a stone oven on the left, wooden shelves of bread on the right, flour on the table, warm morning light.",
     "A small village bakery, flour on the table, warm morning light."),
    ("A flooded jungle river, broken bridge on the left, tall green trees on the right, heavy rain.", "A flooded jungle river, heavy rain."),
    ("A grand auction hall with crystal chandeliers, rows of red chairs, a wooden podium on the left.", "A grand auction hall with crystal chandeliers, rows of red chairs."),
    # Baştan sona düzeni anlatan ya da öznesi önceki parçada kalan cümle eskisi gibi bütünüyle düşer
    ("The hoop stands on the right, the court floor lies on the left.", ""), ("The wooden counter stands on the right.", ""),
    ("The goal, a safe crossing, lies on the left, and a gentle breeze stirs the dust.", ""),
    ("A dried-up hollow with a floor of flat, cracked bare clay sits on the left, the distant mirage of water glimmering faintly.", ""),
    ("The only structure is a lone, weathered wooden crate on the right, half-buried in sand.", ""),
    # Noktalı virgülden sonrası eskisi gibi kalır
    ("The bridge lies on the left, the mountain pass stands on the right; the night sky is a bruised indigo, rain lashes the stone.", "The night sky is a bruised indigo, rain lashes the stone.")])
def test_yan_sahnede_yerin_adi_ve_isigi_duzenle_birlikte_dusmez(dunya, kalan):
    """Prova (31 Aralık): dağ yolundaki çocukla nine beton duvarın önünde çizildi; yerin bütün cümlesi "on the left" yüzünden atılmıştı."""
    assert k.yana_donuk_yer(f"A 10-year-old boy with black hair. {dunya}") == f"A 10-year-old boy with black hair. {kalan}".strip()


@pytest.mark.parametrize("olay, bakilir", [("She lifts the loaf off the table with both hands.", True), ("The loaf is already broken in two: she holds one half of the loaf in each hand.", False),
                                           ("She hands one half of the warm loaf to the old neighbour.", False), ("Half of the village watches the loaf in her hands.", True)])
def test_bolunmus_ekmegin_butun_fotografina_bakilmaz(olay, bakilir):
    tarif = "the loaf, a big round golden loaf of bread with a cross cut on top."
    assert k._bakilan_nesne(tarif, olay) == (tarif if bakilir else "")


def test_esyanin_ve_ikinci_kisinin_gorselinde_filmin_manzarasi_yok():
    """223. deneme: "sweeping natural landscape" ilaç kesesinin ürün fotoğrafına dağ manzarası koydu."""
    macera = "Real live-action adventure film frame, sweeping natural landscape, warm natural sunlight, true-to-life colors, crisp detail, natural film grain."
    for m in (k.nesne_prompt("the medicine, a small brown leather pouch.", macera), k.ikinci_prompt("the sick child, a pale 6-year-old boy with messy blonde hair.", macera)):
        assert "landscape" not in m and "warm natural sunlight, true-to-life colors, crisp detail, natural film grain." in m
    kara = "Real live-action 1940s film noir frame in black and white, hard side light, deep shadows, wet reflective streets, drifting smoke, film grain"
    assert k.mekansiz_stil(kara) == "Real live-action 1940s film noir frame in black and white, hard side light, deep shadows, film grain"
    gece = "Real live-action neon-lit night city film frame, wet streets, glowing magenta and cyan reflections, light rain, film grain"
    assert k.mekansiz_stil(gece) == "Real live-action film frame, glowing magenta and cyan reflections, film grain"
    for ayni in ("Animated shadow puppet theatre look, black paper silhouettes with cut-out details, city skyline, amber light", "Real live-action film frame, soft snow white and mist grey colors, film grain"):
        assert k.mekansiz_stil(ayni) == ayni


@pytest.mark.parametrize("nesne, olay", [
    ("the cane, a dark walnut walking cane with a curved handle", "He brushes glue onto the broken end of the cane and presses the two halves together."),
    ("the cane, a dark walnut walking cane with a curved handle", "He wraps a strip of white cloth around the middle of the cane."),
    ("the kite, a red paper kite with a long tail", "He ties the string to the wooden frame of the kite."),
    ("the doll, an old rag doll with yarn hair", "He sits down and stuffs white cotton into the torn side of the doll."),
    ("the radio, an old wooden radio", "He unscrews the back of the old radio."),
    ("the letter, a small folded yellow letter", "He hides the letter inside the dough."),
    ("the bowl, a black ceramic bowl", "He sets the bowl in front of the customer."), ("the watering can, a dented green watering can", "He waters a small sunflower."),
    ("the newspapers, a bundle of folded newspapers", "He waves a newspaper and shouts to the passers-by."),
    ("the brush, a round black chimney brush on a long stick", "He pulls the brush out of a chimney."),
    ("the harpoon, a long bone harpoon", "He crouches over a hole in the ice with the harpoon raised."),
    ("the sword, a short straight sword", "He draws the sword from his back."), ("the dice, two red dice", "He blows on the dice and throws them on the table."),
    ("the teapot, a black iron teapot", "He kneels and pours green tea from the teapot into a small cup."), ("the ball, a ball made of rags and string", "He kicks the ball hard with his bare foot."),
    # 09:00 videosu (1 Ocak): bez ana karede tulumun göğüs cebine yapıştı
    ("the soaked cloth, a grey linen cloth", "He leans over the crack, both arms pressing the soaked cloth deep into the gap."), ("the key, a rusty iron key", "He turns the key in the lock."),
])
def test_ustunde_calisilan_esya_ana_kareye_konmaz(nesne, olay):  # 1 Ocak: el işi yapılan hamur gibi, ana karedeki ikincisi sahneye kopyalanmasın
    assert k.elde_tasinir("An old man in his late 60s, short white beard, wearing a brown wool sweater. A small village workshop with stone walls.", [olay, "He smiles."], nesne)


@pytest.mark.parametrize("nesne, olay", [
    ("the clock, a round wooden wall clock", "He winds the key of the clock."), ("the lamp, a tall street lamp", "He paints the post of the lamp."),
    ("the mirror, a tall silver mirror", "He pulls the boy away from the mirror."), ("the box, a large wooden box", "He pushes the box across the floor."),
    ("the carpet, a red wool carpet", "He knots new red wool into the burned hole of the carpet."), ("the cane, a dark walnut cane", "He leans on the cane."),
    ("the lantern, a small brass lantern", "He wipes his hands and walks past the lantern."),
    ("the watering can, a green watering can", "He looks at the water in the pond."), ("the newspapers, a bundle of folded newspapers", "He sits beside a stack of old newspapers."),
    ("the bowl, a wide stone bowl", "He takes a coin from the table beside the bowl."),
    ("the sword, a long steel sword", "He draws a map beside the sword."), ("the boat, a long wooden boat", "He pulls the boat out of the water."), ("the dice, two red dice", "He looks at the dice and walks away from them."),
])
def test_yerinde_duran_esya_ana_karede_kalir(nesne, olay):
    assert not k.elde_tasinir("An old man in his late 60s, short white beard, wearing a brown wool sweater. A small village workshop with stone walls.", [olay, "He smiles."], nesne)


def test_ustunden_gecilen_halat_ana_kareye_degil_sahnesine_yazilir():  # 223. prova, 1 Ocak: halatlar ana karede adamın arkasından geçti, ilk sahnede adam kayada durdu
    kisi, yer = "A man in his late 30s, short dark brown hair, wearing a navy blue jacket.", "A deep river canyon with steep rocky cliffs."
    halat, hava, stil = "Two thick hemp ropes are stretched level across the canyon, one above the other.", "The sky is pale grey.", "Real live-action adventure film frame, natural film grain."
    sahneler = [f"{kisi} {yer} {halat} {hava} {x} {stil}" for x in (
        "Key object: the medicine, a small brown leather pouch. He crosses the canyon, both boots on the lower rope, both hands gripping the upper rope.",
        "He stops in the middle, both boots on the lower rope.", "He kneels in front of the sick child.")]
    bas, ozel, son = k.ortak_ayir(sahneler)
    assert bas == f"{kisi} {yer} {hava}" and son == stil
    assert ozel[0].startswith(f"Key object: the medicine, a small brown leather pouch. {halat} He crosses")
    assert ozel[1].startswith(f"{halat} He stops") and "ropes" not in ozel[2]
    assert [bool(k._HALATTA.search(x)) for x in ozel] == [True, True, False]


@pytest.mark.parametrize("dunya, olay", [
    ("A rope bridge stretches across the gorge.", "He walks along the rope bridge."), ("Power cables run above the street.", "He walks down the street."),
    ("A thick rope is stretched across the yard.", "He ties a knot on the rope."), ("A cable runs across the floor.", "He steps over the cable."),
])
def test_ustunden_gecilmeyen_halat_yerin_esyasidir(dunya, olay):
    bas, ozel, _ = k.ortak_ayir([f"A man, short hair, wearing a blue jacket. A wide yard. {dunya} {x} Film grain." for x in (olay, "He smiles.")])
    assert dunya in bas and dunya not in ozel[0]


@pytest.mark.parametrize("hayvan, olay, agizda", [
    ("the lion, a large male lion with a dark mane.", "The lion leaps at him, he holds it off with his round shield.", False),
    ("the dog, a brown dog.", "The dog barks, she takes the letter from the box.", False), ("the dog, a brown dog.", "The dog barks, the man takes the letter from the box.", False),
    ("the dog, a brown dog.", "The dog runs closer and takes the letter from the box.", True), ("the dog, a brown dog.", "The dog grabs the rope, he pulls it from the other end.", True)])
def test_virgulden_sonraki_insanin_isi_hayvana_gecmez(hayvan, olay, agizda):
    """Aslana kalkan tutan adam "stands with all four paws on the ground, holding it in its mouth" oldu (1 Ocak)."""
    yeni = k.agzinin_isi(hayvan, olay, "Real live-action film frame.", "A man in his 30s, short beard.", True)
    assert ("in its mouth" in yeni) if agizda else yeni == olay
    assert "pulls it from the other end" in yeni or "other end" not in olay


def test_virgulden_sonraki_insanin_isi_kusa_gecmez():
    olay = "The crow lands on the fence, he holds out a piece of bread."
    assert k.kusun_isi("the crow, a black crow.", olay, "Real live-action film frame.", "A man in his 30s, short beard.", True) == olay


@pytest.mark.parametrize("olay, sonuc", [
    ("She crouches and holds her hand out, the duckling climbs onto her palm.", "She crouches and holds her hand out, the duckling climbs onto her palm."),
    ("The girl opens the window, the duckling holds a letter.", "The girl opens the window, the duckling stands with both wings folded at its sides, a letter held in its beak."),
    ("Snow falls, the duckling holds a letter.", "Snow falls, the duckling stands with both wings folded at its sides, a letter held in its beak.")])
def test_virgulden_onceki_insanin_eli_kanat_olmaz(olay, sonuc):
    """Elini uzatan kız "crouches with both wings folded at its sides" oldu (1 Ocak)."""
    assert k.kusun_isi("the duckling, a tiny yellow duckling.", olay, "Real live-action film frame.", "A girl of 8, black bob.", True) == sonuc


@pytest.mark.parametrize("uzun, kisa, en_kisa", [
    ("Interior of a vast, ancient sand-filled cavern, floor covered in fine golden silt.", "Interior of a vast, ancient sand-filled cavern.", "Interior of a cavern."),
    ("The wet deck of an old white river ferry at night in heavy rain, lights.", "The wet deck of an old white river ferry at night in heavy rain.", "The wet deck of an old white river ferry at night in heavy rain."),
    ("Interior of a small, dim, dusty attic, wooden beams.", "Interior of a small, dim, dusty attic.", "Interior of an attic."), ("A forest, tall pines.", "A forest.", "A forest.")])
def test_kisalan_yer_cumlesi_mekanin_adini_dusurmez(uzun, kisa, en_kisa):
    """217. prova (1 Ocak): mağaranın adı düşünce son sahnenin metninde "Interior of a vast." kaldı."""
    assert k._mekan_basi(uzun) == kisa and k._mekan_basi(kisa) == en_kisa and k._mekan_basi(en_kisa) == en_kisa



def test_sinira_sigmayan_metinde_mekanin_adi_kalir():
    """217. prova (1 Ocak): "Interior of a vast, ancient sand-filled cavern" düşüyor, yüzdeki ışığı anlatan cümle kalıyordu."""
    bas = ("A man in his mid 20s, athletic build, tan skin, short dark hair, intense amber eyes, wearing a dusty teal linen shirt with a high collar, rugged brown canvas trousers, and worn leather boots, an orange scarf around his neck. "
           "Interior of a vast, ancient sand-filled cavern, floor covered in fine golden silt. The magic lamp lies on the central stone pedestal. The tunnel lies on the left, the limestone wall stands on the right. Pale daylight, dusty air.")
    sahne = ("He is lifted high, enveloped by the smoke spirit, shoulders trembling. His boots are off the ground, held up by the smoke spirit's two large smoke hands. His expression shifts to profound awe, eyes brimming with wonder. "
             "The smoke spirit rises upward, its lower half dissolving into ethereal smoke. The magic lamp glimmers on the central stone pedestal. The shaded side of his face is still softly lit. Medium wide shot, eye-level, gentle push-in.")
    cin = "the smoke spirit, a colossal man with smoky blue skin, broad bare shoulders, below the waist only blue smoke trailing from the lamp."
    lamba = "the magic lamp, a palm-sized, long-necked brass magic lamp with intricate worn patterns etched on its surface."
    metin = k.sahne_promptu(bas, sahne, "Real live-action fantasy film frame, soft natural backlight, real costume fabric and creature detail, true-to-life colors, film grain.", k.KIMLIK, cin, lamba)
    assert "Interior of a vast, ancient sand-filled cavern" in metin and len(metin) <= k.PROMPT_HARF
    assert "The tunnel lies on the left" in metin          # önce sahnenin aynen söylediği lamba cümlesi düşer


@pytest.mark.parametrize("nesne, olay, var", [
    ("the dough, a large soft ball of pale dough", "She slides the baked loaf out of the oven.", False), ("the dough, a large soft ball of pale dough", "She shapes the dough into a loaf.", True),
    ("the dough, a large soft ball of pale dough", "She wipes her hands.", True), ("the clay, a wet lump of brown clay", "He lifts the finished vase to the light.", False),
    ("the yarn, a ball of blue yarn", "She wraps the scarf around the boy.", False), ("the bell, a small bronze bell", "He rings it under the tree.", True)])
def test_donusen_esya_yeni_halinin_yaninda_durmaz(nesne, olay, var):
    sahne = f"A baker, a woman in her 50s, wearing a blue apron. Interior of an old bakery with a tree at the door. Key object: {nesne}. {olay} Medium wide shot, eye-level."
    assert bool(k.nesne_ayir([sahne])[1][0]) is var


@pytest.mark.parametrize("olay, var", [
    ("A ship's horn answers and they hug.", True), ("The lamp shines as they both smile.", True), ("He pins the hem of her dress.", True), ("He buttons up her coat.", True),
    ("The dogs bark and they run.", False), ("He holds her scarf in his hands.", False), ("He sews her dress.", False), ("He waves.", False)])
def test_cumlenin_sonunda_ya_da_ustundeki_giysiyle_anilan_kisi_sahnededir(olay, var):
    """Fener bekçisiyle çocuğun kucaklaştığı sahnede çocuk, eteği iğnelenen gelinin sahnesinde gelin yoktu (uydurma filmler, 1 Ocak)."""
    bas, yan = "A tailor, a man in his 40s, wearing a grey vest. A small shop.", "the bride, a woman in her 20s, wearing a white wedding dress."
    sahneler = [f"{bas} Second character: {yan} The bride laughs.", f"{bas} {olay}"]
    assert k.ikinci_ayir(sahneler)[1] == [yan, yan if var else ""]


_YAGMURLUKLU_KIZ, _SAKALLI_DENIZCI = "the girl, a girl of six, wearing a red raincoat.", "the sailor, a man in his 30s, short beard, wearing a white shirt."
_SOKAK_KOPEGI, _BAHCE_ROBOTU = "A street dog, a scruffy brown dog. A rainy alley.", "A robot gardener, a tall rusty robot. A greenhouse."
_TURKUAZ_DENIZKIZI = "A mermaid, a young woman with long turquoise hair and a shimmering green fish tail. An underwater cave."
_PIYANO_OGRETMENI, _PIYANO_OGRENCISI = "A teacher, a woman in her 60s, wearing a navy cardigan. A room.", "the student, a boy of seven, wearing a striped shirt."


@pytest.mark.parametrize("bas, yan, olay, var", [
    (_TURKUAZ_DENIZKIZI, _SAKALLI_DENIZCI, "She drags him onto the beach.", True),
    (_TURKUAZ_DENIZKIZI, _SAKALLI_DENIZCI, "She swims away.", False), (_SOKAK_KOPEGI, _SAKALLI_DENIZCI, "The dog licks his face.", True), (_SOKAK_KOPEGI, _SAKALLI_DENIZCI, "The dog shakes his head.", False),
    (_SOKAK_KOPEGI, _SAKALLI_DENIZCI, "He runs.", False),
    (_SOKAK_KOPEGI, _YAGMURLUKLU_KIZ, "The dog leads her home.", True), (_SOKAK_KOPEGI, _YAGMURLUKLU_KIZ, "The dog wags her tail.", False), (_BAHCE_ROBOTU, _YAGMURLUKLU_KIZ, "The robot lifts her up.", True),
    (_BAHCE_ROBOTU, _YAGMURLUKLU_KIZ, "The robot waits for her.", False), (_PIYANO_OGRETMENI, _PIYANO_OGRENCISI, "She places her hands over his on the keys.", True), (_PIYANO_OGRETMENI, _PIYANO_OGRENCISI, "At dawn they shake hands.", True),
    (_PIYANO_OGRETMENI, _PIYANO_OGRENCISI, "As the sun sets, they walk home.", True),
    (_PIYANO_OGRETMENI, _PIYANO_OGRENCISI, "At dawn the dogs bark and they run.", False), (_PIYANO_OGRETMENI, _PIYANO_OGRENCISI, "In the garden she waters her roses.", False)])
def test_insan_olmayan_kahramanin_yanindaki_ve_zaman_sozuyle_acilan_sahne(bas, yan, olay, var):
    """Deniz kızının kumsala çektiği denizci, köpeğin yaladığı adam o sahnede yoktu (uydurma filmler, 1 Ocak)."""
    ad = yan.split(",")[0]
    assert k.ikinci_ayir([f"{bas} Second character: {yan} A light shines on {ad}.", f"{bas} {olay}"])[1] == [yan, yan if var else ""]


@pytest.mark.parametrize("olay, var", [
    ("She sniffs the lens and sits down next to him.", True), ("He lowers the camera and they watch the sunset side by side.", True), ("It licks his hand.", True), ("At night, it curls up at his feet.", True),
    ("He strokes it gently.", True), ("He feeds it a piece of meat.", True), ("He picks it up.", False), ("He feeds it into the fire.", False),
    ("He sits down in the grass.", False), ("It falls into the water.", False), ("She is gone.", False)])
def test_zamirle_anilan_hayvan_sahnededir(olay, var):
    """Fotoğrafçının yanına oturan dişi aslan iki sahnede de yoktu (uydurma film, 1 Ocak)."""
    bas, yan = "A photographer, a man in his 40s, wearing a khaki vest. A savanna at golden hour.", "the lioness, a large tawny lioness."
    assert k.ikinci_ayir([f"{bas} Second character: {yan} The lioness walks.", f"{bas} {olay}"])[1] == [yan, yan if var else ""]


def test_esyanin_fotografinda_ten_ve_kamera_aleti_yazmaz():
    """Gerçek fotoğraf modeli "gentle handheld movement, natural skin tones, visible skin pores" yazan iki filmin eşyasını bir elin içinde çizdi (1 ve 2 Ocak)."""
    from otonom_denetci import ELSIZ, elsiz_sorusu

    sepet = "the basket, a tiny woven willow basket."
    for son, kalan in (("Real live-action drama film frame, 50mm lens, gentle handheld movement, soft warm light, natural skin tones, visible skin pores, natural film grain.", "Real live-action drama film frame, soft warm light, natural film grain."),
                       ("Real live-action film frame, motivated natural light, visible skin and surface texture, natural film grain.", "Real live-action film frame, motivated natural light, natural film grain."),
                       ("Real live-action period film frame, muted earthy colors, natural film grain.", "Real live-action period film frame, muted earthy colors, natural film grain.")):
        assert k.nesne_prompt(sepet, son).endswith(kalan)
    assert elsiz_sorusu(sepet) == [("bos", ELSIZ, False)] and not elsiz_sorusu("the doll, a porcelain doll.") and not elsiz_sorusu("the red glove, a wool glove.")


def test_ucuncu_kisinin_adi_ikinciye_gecmez():
    """"The master holds the pages ... The gentleman drums his fingers" (ciltçi dükkânı, 207. tur): üçüncünün tarifi ayrılınca filmin tek beyefendisi usta sanılıyor, "The master drums his fingers" oluyordu."""
    bas = "A girl of fifteen, wearing a brown wool dress. A bookbinder's shop."
    usta, bey = "Second character: the master, a bald man of sixty-five, wearing a dark waistcoat.", "Third character: the gentleman, a tall man of forty in a white wig, wearing a wine-red coat."
    metin = k.ikinci_ayir(k.ucuncu_ayir([f"{bas} {usta} {bey} The master holds the pages. The gentleman drums his fingers. Medium wide shot."])[0])[0][0]
    assert "The gentleman drums" in metin and "Third character" not in metin
    assert "The master drums" in k.ikinci_ayir([f"{bas} {usta} The gentleman drums his fingers. Medium wide shot."])[0][0]


def test_yerde_oturanin_botu_ve_ilk_cumlenin_isi_yakin_kadrajda_kalir():
    """Uçurtma denemesi (2 Ocak): bel üstü planda bağdaş kuran adamın botu metinden düştü, çıplak ayaklı çizildi; "both hands steady" kalınca diktiği de yazılmıyordu."""
    bas = "A man in his thirties, wearing a teal shirt, dark denim jeans, and worn brown leather boots. A beach beside a stone wall."
    metin = k.sahne_promptu(bas, "He sits on the sand with the kite across his knees, both hands steady. Waist-up medium shot.", "")
    assert "He sits on the sand with the kite across his knees, both hands steady." in metin and "worn brown leather boots" in metin
    assert "leather boots" not in k.sahne_promptu(bas, "He sews the patch with a needle. Waist-up medium shot.", "")
    assert k.belden_yukari(["He leans on the rail, his boots wet.", "He smiles."]) == "He leans on the rail. He smiles."


def test_baska_esyaya_dikili_yama_ana_kareye_girmez():
    bas = "A man in his thirties, wearing a teal shirt. A beach beside a stone wall."
    assert k.elde_tasinir(bas, ["He runs along the sand."], "the patch, a small square of teal fabric, sewn onto the kite's sail.")
    assert not k.elde_tasinir(bas, ["He runs along the sand."], "the star, a small yellow star sewn onto his shirt.")


def test_elinde_ezilen_fes_basinda_sayilmaz_ve_benzetmedeki_cocuk_cizilmez():
    """Kapadokya'da mektup, ayakkabı tamircisi, kürek (256-257. tur): fes hem elinde hem başında, "as if tucking in a child" kareye çocuk çağırıyordu."""
    bas = "An elderly woman of eighty-two, small, grey hair beneath a black headscarf, wearing a long black wool dress. A stone courtyard has a clay oven in the middle and a low blue door on the right."
    asker = "the soldier, a weary young man of twenty-three, black moustache, wearing a dusty brown wool uniform and a red fez."
    postaci = "the postman, a round man of fifty, wearing a grey coat."
    metin = k.sahne_promptu(bas, "The soldier stands in the doorway, his fez crushed in his hands. Medium wide shot, side view, all three of them whole in the frame.", "", k.KIMLIK, asker, "", (), postaci)
    assert "his red fez crushed in his hands" in metin and "The head of the soldier is bare." in metin and metin.count("fez") == 1
    assert "a red fez" in k.sahne_promptu(bas, "The soldier stands in the doorway. Medium wide shot, side view, all three of them whole in the frame.", "", k.KIMLIK, asker, "", (), postaci)
    assert k.benzetmesiz("She wraps the shoe, folding the edges slowly, as if tucking in a child.") == "She wraps the shoe, folding the edges slowly."
    assert k.benzetmesiz("The fish darkens, as if slipping underwater.") == "The fish darkens."
    assert k.benzetmesiz("He tilts his head as if listening.") == "He tilts his head as if listening."


def test_konan_esya_ilk_karede_daha_eldedir():
    """"She sets the small clay bird on the windowsill": pencerede bir, elinde bir kuş daha çiziliyordu. "just above ..., lowering it" altı çizimin altısında tek eşya verdi (2 Ocak)."""
    adam, baker, baykus = "A man in his sixties, grey beard, wearing a green wool sweater and brown trousers.", "the baker, a woman of fifty, short grey hair, wearing a white apron", "the owl, a small brown owl with round eyes"
    for once, sonra in [
        ("He gently places the fledgling into the woven basket, its tiny claws gripping the white cloth. Medium shot, eye-level.", "He holds the fledgling in both hands just above the woven basket, lowering it. Medium shot, eye-level."),
        ("He lays the sleeping baby into the cradle, his face soft with relief. Medium shot.", "He leans over the cradle in front of him, the sleeping baby in both his arms, just above the white blanket inside the cradle, his face soft with relief. Medium shot."),
        ("The baker puts the last loaf on the table. He watches her.", "The baker holds the last loaf in both hands just above the table, lowering it. He watches her."),
        ("He sets the ring on the saucer and looks at the door.", "He holds the ring between two fingers just above the saucer, lowering it, and looks at the door."),
    ]:
        assert k.birakma_ani(once, adam, baker, baykus) == sonra and k.birakma_ani(sonra, adam, baker, baykus) == sonra
    # Hayvanın eli yok; eli zaten yazılı; arkasından başka iş gelen ya da sonra anılan eşya; elin kendisi, ayaktaki ayakkabı, çocuk, iki bardak, serilen örtü, yer
    for olay in ("The owl puts the hat on the table.", "He sets the cup on the table, his fingers still around it.", "He sets the cup on the table. He opens the letter.", "He sets the cup on the table. It falls off.", "He puts his hand on the table.",
                 "He puts his shoe on the box.", "He lays the boy on the bed.", "He puts two cups on the tray.", "He lays the cloth on the table.", "He puts the rifle on the ground."):
        assert k.birakma_ani(olay, adam, baker, baykus) == olay
    assert "holds the fledgling in both hands just above" in k.sahne_promptu(adam, "He places the fledgling into the basket. Medium shot, eye-level.", "")
    from otonom_denetci import sahne_sorulari
    assert any(x[0] == "eylem" and "just above the basket, lowering it" in x[1] for x in sahne_sorulari(adam, "He places the fledgling into the basket. Medium shot, eye-level."))


def test_besige_konan_bebek_ve_denize_inen_gemi():
    """265. tur: "just above the wooden cradle" beşiği çizdirmiyordu; biten gemi denize inerken dünya cümlesi yarım gemiyi de çizdiriyordu."""
    kadin = "A woman of forty, black hair in a low ponytail, wearing a plum corduroy shirt."
    assert k.birakma_ani("She lays the swaddled baby into the wooden cradle.", kadin) == (
        "She leans over the wooden cradle in front of her, the swaddled baby in both her arms, just above the white blanket inside the cradle.")
    assert k.birakma_ani("She sets the clay bird on the windowsill.", kadin) == "She holds the clay bird in both hands just above the windowsill, lowering it."
    dunya = "A man in a red caftan. An Ottoman shipyard in 1555, the ribs of a half-built galley on the left, stacks of oak planks in the middle."
    assert "an empty wooden slipway on the left" in k.biten_yapi(dunya, "The admiral smiles as the finished galley slides into the harbor behind them.")
    assert k.biten_yapi(dunya, "He strokes the curved rib of the galley.") == dunya


def test_kucaktaki_hayvan_ilk_karede_daha_kucaktadir_ve_bandana_tek_kalir():
    """266. tur: "the cat draped over her arm ... The cat leaps down": karede iki kedi; katırın gözüne bağlanan bandana adamın başında da duruyordu."""
    kedi, pelikan = "the cat, a fat orange tabby cat with one torn ear", "the pelican, a large white pelican with an orange pouch"
    assert k.kucaktan_inen("The grandmother pushes the gate with the cat draped over her arm. The cat leaps down and rolls in the grass. Medium shot.", "the grandmother, a short woman", kedi) == (
        "The grandmother pushes the gate with the cat draped over her arm. Medium shot.")
    assert k.kucaktan_inen("She sits with the pelican pinned gently under one arm. It steals a fish and flaps away. They laugh.", pelikan) == "She sits with the pelican pinned gently under one arm. They laugh."
    for ayni in ("The cat sits on the wall. The cat leaps down.", "She holds the cat. The cat purrs.", "She holds the lamp. The cat leaps down."):
        assert k.kucaktan_inen(ayni, kedi) == ayni
    from otonom_ayni import giysi_hafizasi
    bas = "A man in his fifties, tall, wearing grey trousers, a faded red bandana and brown boots. A canyon railway with a red cliff on the right. Second character: the mule, a dark brown mule with a white nose."
    film = giysi_hafizasi(" ||| ".join(f"{bas} {x} Medium wide shot. Real film frame." for x in ("He covers the mule's eyes with his bandana.", "He sinks onto the steps beside the mule.", "He strokes the mule."))).split(" ||| ")
    assert "The man is without the bandana." in film[1] and "The man is without the bandana." in film[2]


def test_yavru_hayvan_ilk_cumlede_turuyle_sayilir():
    """"one real living calf" inek buzağısı, "pup" köpek yavrusu çizdirirdi (267. tur)."""
    for tarif, ad in (("the hippo calf, a baby hippopotamus with pink ears", "hippo calf"), ("the seal pup, a small white seal pup with big black eyes", "seal pup"),
                      ("the calf, a baby hippopotamus with pink ears", "baby hippopotamus"), ("the calf, a brown calf with a white face", "calf"),
                      ("the joey, a baby kangaroo", "kangaroo"), ("the falcon, a gray falcon", "falcon"), ("the foal, a chestnut foal", "foal")):
        assert k.yavru_adi(tarif) == ad
    assert k._ikinci_hayvan("the seal pup, a small white seal pup with big black eyes", "Real film frame.")["ad"] == "seal pup"


def test_gorunmeyen_ve_daha_olmayan_esyanin_gorseli_verilmez():
    """Montun içindeki yumurta ve daha hamur olan ekmek (268. tur): görseli verilen eşya karede ikinci kez çizilirdi."""
    yumurta = "Key object: the egg, a speckled blue egg as large as a melon."
    _, tarifler = k.nesne_ayir([f"{yumurta} He inches across the bridge with the egg zipped inside his windbreaker.", f"{yumurta} He holds the egg against his chest.", f"{yumurta} The plank breaks, the egg bulging against the zipper."])
    assert [bool(x) for x in tarifler] == [False, True, False]
    ekmek = "Key object: the bread, a round sourdough loaf with a leaf pattern cut into its crust."
    _, tarifler = k.nesne_ayir([f"{ekmek} She folds the dough over itself.", f"{ekmek} She breaks the bread in half."])
    assert [bool(x) for x in tarifler] == [False, True]
    vazo = "Key object: the vase, a tall blue vase."
    _, tarifler = k.nesne_ayir([f"{vazo} She centers a lump of wet clay on the wheel.", f"{vazo} She smooths the clay rim of the vase."])
    assert [bool(x) for x in tarifler] == [False, True]
