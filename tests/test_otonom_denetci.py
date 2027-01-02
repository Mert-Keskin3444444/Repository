"""Kare denetçisi: sahne metninden sorular, not ve yeniden çizme kararı. Model yüklenmez."""
import json
import os
import re
import subprocess
import sys
import zlib
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "video"))

import otonom_denetci as d  # noqa: E402
import otonom_kareler as k  # noqa: E402
import otonom_netlik as n  # noqa: E402
import otonom_uretim as u  # noqa: E402

ADAM = "A tall man in a grey coat"
DUNYA = "A ruined city, one brass compass, sunset"
KOPEK, COBAN = "the brown puppy, a small brown puppy with wet fur.", "the shepherd boy, a thin boy of ten in a red shawl."


def _turler(bas, ozel, ikinci=""):
    return {tur: (soru, evet) for tur, soru, evet in d.sahne_sorulari(bas, ozel, ikinci)}


def test_aracin_icindeki_kahramana_cizilen_cumle_sorulur():
    """"He climbs into the yellow taxi" sorulunca koltuğunda oturan dört doğru kare 0,27-0,35 alıp eleniyordu; çizilen cümleyle 0,71-0,95 (29 Aralık)."""
    bas = "A taxi driver in his forties, wearing a brown leather jacket and black jeans. A rainy city street at night, a yellow taxi."
    for olay, sorulan in (("He climbs into the yellow taxi. Full-body shot, 35mm lens.", "He sits in the driver's seat of the yellow taxi, seen through the open side window, the door beside him wide open, one foot on the ground."),
                          ("He drives the yellow taxi through the rain. Wide full-body shot, 28mm lens.", "He sits in the driver's seat inside the yellow taxi, seen through the open side window, and drives it through the rain."),
                          ("He climbs into the yellow taxi. Waist-up medium shot, 40mm lens.", "He sits in the driver's seat of the yellow taxi, the door beside him wide open."),
                          ("He sits behind the wheel. Waist-up medium shot, 40mm lens.", "He sits behind the wheel.")):
        assert f'"{sorulan}"' in _turler(bas, olay)["eylem"][0]
        assert sorulan in k.sahne_promptu(bas, olay, "Cinematic film still.")


def test_eylem_sorusu_ilk_cumleyi_sorar():
    s = _turler(f"{ADAM}. {DUNYA}.", 'Elsewhere, on a pier. He runs past a sign that says "stop". Rain falls. A wide shot, 35mm lens.')
    assert s["eylem"] == (d.EYLEM.format("He runs past a sign that says 'stop'."), True)
    # Kameraya doğru koşmak çekim tarifi değil, sahnenin olayıdır; kameranın kendi hareketi sorulmaz
    for x in ("He sprints straight toward the camera, arms pumping.", "The camera pushes in. He sprints straight toward the camera, arms pumping."):
        assert _turler(f"{ADAM}. {DUNYA}.", f"{x} Rain falls. A wide shot, 35mm lens.")["eylem"][0] == d.EYLEM.format(
            "He sprints straight toward the camera, arms pumping.")
    # Yakın kadrajda görünmeyen ayak sorulmaz; ayrıntı planında kahramanın koşusu değil ayrıntının hareketi sorulur
    s = _turler(f"{ADAM}. {DUNYA}.", "He strains against the rope, boots sliding on the wet stones. A waist-up shot, 35mm lens.")
    assert "strains against the rope" in s["eylem"][0] and "boots" not in s["eylem"][0]
    assert not _turler(f"{ADAM}. {DUNYA}.", "Suddenly he runs. Macro insert shot of the brass key.")
    assert "key turns" in _turler(f"{ADAM}. {DUNYA}.", "The brass key turns in the lock. Macro insert shot of the brass key.")["eylem"][0]


def test_yakin_cekimde_gorunen_eller_tek_kisinin_mi_sorulur():
    """09:00 videosu (2 Ocak 2027): sepeti tutan üç kol, yakın çekimde yalnız eşya sorulduğu için geçti."""
    yakin = "Close-up of his hands and the basket."
    for ozel, ikinci, sorulur in ((f"He lifts the basket, trembling fingers tightening the final knot. {yakin}", "", True), ("He turns the key. Macro insert shot of the key.", "", True),
                                  (f"He lifts the basket. {yakin}", KOPEK, True), (f"He takes the basket from the shepherd boy. {yakin}", COBAN, False),
                                  (f"A stranger grabs his hand. {yakin}", "", False), ("He paints the face of the puppet. Close-up of the hands.", "", False),
                                  ("The brass key turns in the lock. Macro insert shot of the brass key.", "", False)):
        sorular = d.sahne_sorulari(f"{ADAM}. {DUNYA}.", ozel, ikinci)
        assert (("kisi", d.IKI_KISI_ELI, False) in sorular) == (("el", 2, False) in sorular) == sorulur, ozel
    assert d.onarim_metni(f"{ADAM}. {DUNYA}.", ("kisi", d.IKI_KISI_ELI, False)) == ""           # hangi elin fazla olduğu söylenemez: kare baştan çizilir


def test_dikilen_cocuk_gomlegi_cocuk_sayilmaz():
    """"She sews a button on a boy's blue shirt" (yama diken kadın, 2 Ocak): gömleğin sahibi karede değildir, kişi ve el soruları düşüyordu."""
    assert {"el", "kisi"} <= {x[0] for x in d.sahne_sorulari(f"{ADAM}. {DUNYA}.", "He sews a button on a boy's small blue shirt. Medium shot.")}


def test_sayfadaki_cocuk_resminde_kisi_sayilmaz_eller_sorulur():
    """"a child's pencil drawing of two figures appears" (ciltçi kadın, 2 Ocak): kişi ve el soruları birlikte düşüyordu."""
    turler = {x[0] for x in d.sahne_sorulari(f"{ADAM}. {DUNYA}.", "He opens the book on the last page, where a child's pencil drawing of two figures appears. Medium close-up.")}
    assert "el" in turler and "kisi" not in turler


@pytest.mark.parametrize("bas,ozel,ikinci,soru", [
    (f"{ADAM}. {DUNYA}.", "He runs.", "", d.KAC_KISI[1]),
    (f"{ADAM}. {DUNYA}.", "He hugs the brown puppy.", KOPEK, d.KAC_KISI[1]),
    (f"{ADAM}. {DUNYA}.", "He sees the shepherd boy.", COBAN, d.KAC_KISI[2]),
    (f"Two brothers with curly hair. {DUNYA}.", "They run.", "", d.KAC_KISI[2]),
    (f"Two brothers with curly hair. {DUNYA}.", "They run, one brother looking back.", "", d.KAC_KISI[2]),
    (f"Three sisters in white. {DUNYA}.", "They run.", "", None),
    (f"{ADAM}. {DUNYA}.", "Hundreds of soldiers march behind him.", "", None),
    (f"{ADAM}. A camp full of soldiers.", "He runs.", "", None),
    (f"{ADAM}. {DUNYA}.", "A stranger grabs his arm.", "", None),
    (f"{ADAM}. {DUNYA}.", "He sees his own face in the mirror.", "", None),
    (f"{ADAM}. {DUNYA}.", "The man runs.", "", d.KAC_KISI[1]),
    (f"{ADAM}. {DUNYA}.", "He sees the shadow.", "the shadow, a tall dark shape.", None),
    (f"A small copper robot with one amber eye. {DUNYA}.", "It rolls.", "", None),
    (f"A grey wolf with a torn ear. {DUNYA}.", "It runs.", "", None),
    (f"{ADAM}. {DUNYA}.", "The key turns. Macro insert shot of the key.", "", None)])
def test_kisi_sayisi_yalniz_kesin_bilinince_sorulur(bas, ozel, ikinci, soru):
    s = _turler(bas, ozel, ikinci)
    assert s.get("kisi") == (soru and (soru, True))
    # Köpeğin patisi el sayılabildiği için onunla çizilen sahnede patiler ayrı aranır
    assert s.get("el") == (soru and (2 if soru == d.KAC_KISI[1] else 4, d.PATILI if ikinci == KOPEK else True))


@pytest.mark.parametrize("bas,ozel", [
    *((f"{ADAM}. {x}.", "He runs.") for x in (
        "A square with a tall marble statue of a king on the right", "A hall of tall mirrors", "A tailor shop with two mannequins in suits",
        "A church with painted saints over the altar")),
    ("A young mother in a red dress holding her baby son. A small kitchen.", "She turns to the window."),
    ("An old fisherman with his grandson beside him. A pier.", "He pulls the rope."),
    *((f"{ADAM}. {DUNYA}.", x) for x in (
        "He carries an old man out of the smoke.", "The kidnapper drags the bag past him.", "He sees her at the end of the pier.",
        "A hand grabs his sleeve from the dark.", "He throws the ball to a dog walker.",
        "He runs from the policemen.", "The villain blocks the pier.", "He runs past the wizard.", "The postman waves.",
        "He overtakes a cyclist.", "The others wait at the gate.", "Two strangers stare at him.", "He meets his double in the fog.",
        *(f"He runs past the {x}." for x in ("family", "guards", "guide", "bishop", "landladies", "boss", "witnesses", "heroes", "passersby", "stepmother",
                                             "school girls", "goldsmith", "deputies", "wives", "chess player", "teammates"))))])
def test_gorunebilecek_baska_kisi_varsa_sayi_sorulmaz(bas, ozel):
    # Sorulsaydı sağlam kare boşuna dört kez çizilir, kişisi eksik olan aday öne geçerdi
    assert not {"kisi", "el"} & set(_turler(bas, ozel))


@pytest.mark.parametrize("bas,ozel", [
    (f"A young firefighter with a soot-streaked face. {DUNYA}.", "He wipes the rain from his face."),
    (f"A tired courier in a yellow helmet. {DUNYA}.", "He drops the hammer beside the red door."),
    (f"A woman in her thirties with red hair. She wears a green apron. {DUNYA}.", "She climbs the ladder to the tower."),
    # Çoğul eşya, "her" ve fiil kişi değildir; adı mesleği olan kahraman insandır
    *((f"A young woman with red hair. She wears a green coat with trousers and boots. {DUNYA}.", x) for x in (
        "She runs past the shutters as the camera tracks her.", "She stops at a sheer cliff, the tension in her shoulders easing.",
        "She ducks while the bulb flickers.", "She jumps between the boulders of a Victorian garden.",
        "She reaches the other side of the bridge.", "She pushes a painted green door.", "She bursts through the double doors.",
        "She guides the boat past the rocks.", "She judges the distance and jumps a couple of steps.", "She holds the rope in the crook of her arm.",
        "She freezes as a police siren wails.")),
    (f"A knight in battered steel armour with a red cloak. {DUNYA}.", "He raises the sword."),
    *((f"{x} with a soot-streaked face. {DUNYA}.", "He runs along the wall.") for x in (
        "A young surgeon", "An old wizard", "A tired policeman", "A 40-year-old photographer"))])
def test_tek_kahramanda_sayi_sorulur(bas, ozel):
    assert {"kisi", "el", "ayak"} <= set(_turler(bas, ozel)) and {"kisi", "el", "ayak"} == {t for t, *_ in d.ana_sorulari(bas)} - {"gorunum", "yas", "orta", "cins", "bacak"}


@pytest.mark.parametrize("bas", ["A Viking longship with a red sail", "An old oak tree 300 years old", "A tiny dragon, 300 years old, with green scales",
                                 "A wizard's pointed hat with a silver star"])
def test_insan_olmayan_kahramanda_sayi_sorulmaz(bas):
    assert not {t for t, *_ in d.ana_sorulari(f"{bas}. {DUNYA}.")} - {"tur", "ikiz", "kimse"}


def test_ayak_yalniz_gorunecekse_ve_bos_ayakkabi_yoksa_sayilir():
    bas = f"{ADAM}. {DUNYA}."
    giyimli = f"{ADAM}. He wears dark wool trousers and brown leather boots. {DUNYA}."
    assert ("ayak", 2, True) in d.ana_sorulari(giyimli) and "ayak" in _turler(giyimli, "He sprints along the pier, boots striking the wet slabs.")
    for giysi in ("He wears dark trousers and a pair of worn leather boots.", "His trousers are tucked into a pair of tall boots.",
                  "He wears scuffed boots under his long coat.", "He wears heavy boots left unlaced."):
        assert "ayak" in _turler(f"{ADAM}. {giysi} {DUNYA}.", "He ducks under the beam and bears the weight."), giysi
    for olay in ("He runs through the puddles, his red rubber boots splashing.", "He walks in heavy leather boots.",
                 "He runs in a pair of old boots."):
        assert _turler(bas, olay)["ayak"] == (2, True), olay
    for olay in ("He steps over a pair of old shoes by the door.", "He laces the boots on the table.", "Close-up of his face. He smiles.",
                 "He picks up the lost boot.", "He hugs a small white cat.", "He runs from three grey wolves.",
                 "A single boot floats in the water.", "He stares at the empty shoes on the step.", "He feeds an elephant."):
        assert "ayak" not in _turler(bas, olay), olay
    assert _turler(bas, "He runs.", COBAN)["ayak"] == (4, True) and "ayak" not in _turler(bas, "He runs.", KOPEK)
    assert "ayak" not in [t for t, *_ in d.ana_sorulari(f"{ADAM}. A hallway with muddy boots by the door.")]


def test_kucaklayan_kahramanin_sarkan_kolu_sorulur():
    bas = f"{ADAM}. {DUNYA}."
    soru, evet = _turler(bas, "He carries the brown puppy, both hands on its fur.", KOPEK)["kol"]
    assert soru == "One arm of the man holds the brown puppy. Is another arm of the same man hanging down free at the side of the body?" and not evet
    assert "kol" not in _turler(bas, "He runs beside the brown puppy.", KOPEK) and "kol" not in _turler(bas, "He runs.")


@pytest.mark.parametrize("goz, var", [
    ("one large round blue glass eye", True), ("one big blue eye in the middle of its face", True), ("one round eye", True), ("two blue eyes", False), ("one hand on its eye", False),
    ("one blue eye and one green eye", False)])
def test_tek_goz_uzun_tarifte_de_sorulur(goz, var):
    """Üçten çok sıfatlı tek göz ne çizilen metinde ne denetçide tanınıyordu."""
    bas = f"A waist-high tin robot with a dented head, {goz} and a red scarf. {DUNYA}."
    assert ("goz" in {t for t, *_ in d.ana_sorulari(bas)}) is var
    cizilen = k._makine(k.ANATOMI + " " + bas, bas)
    assert ("one single" in cizilen) is (var and "in the middle" not in goz) and cizilen.count("in the middle of its face") == var
    if var:
        assert f"one single large {'round ' if 'round' in goz else ''}" in d.onarim_metni(bas, ("goz", "", True)) and "large large" not in d.onarim_metni(bas, ("goz", "", True))


@pytest.mark.parametrize("olay, nesne, sorulur", [
    ("He opens the newspaper and stops at one page, his mouth falling open.", "the newspaper, a folded newspaper.", True), ("She lowers her face to the honey bowl, her lips moving without a pause.", "the honey bowl, a shallow bowl.", True),
    ("He sinks down on the step and lowers the brass bell onto his knees.", "the brass bell, a hand bell.", True), ("He pulls the blue rowboat behind him by the short broken rope.", "the blue rowboat, a wooden rowboat.", True),
    ("He looks into the empty top hat.", "the top hat, a tall black hat.", True), ("The brass lantern burns low.", "the brass lantern, a small lantern.", True), ("The letter burns in the fire.", "the letter, a white letter.", False),
    ("The brass lantern slips from his hand and shatters.", "the brass lantern, a small lantern.", False), ("He reaches for the brass lantern but it vanishes.", "the brass lantern, a small lantern.", False),
    ("He walks on without the brass lantern.", "the brass lantern, a small lantern.", False), ("He searches for the brass lantern.", "the brass lantern, a small lantern.", False)])
def test_gorunen_esya_baska_soz_yuzunden_sorulmadan_gecmez(olay, nesne, sorulur):
    """"His mouth falling open" gazeteyi, "without a pause" kâseyi sormadan geçirtiyordu (beş gerçek senaryo)."""
    bas = f"{ADAM}. {DUNYA}."
    assert ("nesne" in {t for t, *_ in d.sahne_sorulari(bas, f"{olay} Full-body shot, 35mm lens.", "", nesne)}) is sorulur


@pytest.mark.parametrize("kahraman, var", [
    ("A newspaper boy of eleven, thin and quick, wearing a grey flat cap", True), ("A girl of seven with two short black braids", True), ("The shepherd boy, a ten-year-old boy with short brown hair", True),
    ("A teenage boy with a pale face", False), ("A man in his forties with a boy of ten", False), ("A cowboy of thirty", False), ("A boy of sixteen in a coat", False), ("Two boys of ten", False)])
def test_cocuk_yetiskin_cizilmis_mi_sorulur(kahraman, var):
    """On bir yaşındaki gazeteci çocuk ana görselde yirmi beşinde bir adamdı, bütün filme öyle geçerdi."""
    soru = ("cocuk", d.YETISKIN, False)
    assert (soru in d.ana_sorulari(f"{kahraman}. A busy city street, a red tram.")) is var
    assert (soru in d.sahne_sorulari(f"{kahraman}. {DUNYA}.", f"{'She' if 'girl' in kahraman else 'He'} runs. Full-body shot, 35mm lens.")) is var
    assert soru not in d.sahne_sorulari(f"{kahraman}. {DUNYA}.", "He runs beside his father. Full-body shot, 35mm lens.", "the father, a man in his forties with a beard.")
    assert d.onarim_metni(f"{kahraman}. {DUNYA}.", soru) == "" and 0.29 < 1 - d.ESIK["cocuk"] < 0.77


@pytest.mark.parametrize("olay, sorulan, atlanan", [
    ("His navy coat trails behind him, jaw clenched.", "coat", ""), ("His coat snaps in the wind.", "coat", ""), ("Snow streams across his navy coat.", "coat", ""), ("He nods, his grey beard trembling.", "beard", ""),
    ("His beard lifts as he smiles.", "beard", ""), ("His red cap bends in the wind.", "cap", ""), ("He takes off his navy coat.", "", "coat"), ("His cap falls to the canvas.", "", "cap"),
    ("He throws his red cap into the air.", "coat", "cap"), ("He wraps his coat around the child.", "cap", "coat"), ("He shaves his beard in the mirror.", "", "beard"), ("He holds his cap in both hands.", "beard", "cap"),
    ("Crumbs fall on his coat.", "coat", ""), ("Rain droplets explode off his coat.", "coat", ""), ("He pulls a letter out of his coat.", "coat", ""), ("He presses the map against his coat.", "coat", ""),
    ("He slips out of his coat.", "", "coat"), ("He puts on another coat.", "", "coat"), ("He wipes his eyes with his cap.", "coat", "cap"), ("He hands the boy his coat.", "cap", "coat"),
    ("His coat hangs on the hook behind him.", "", "coat"), ("He shrugs off his coat.", "", "coat"), ("He holds his fist against his coat.", "coat", "")])
def test_adi_gecen_giysi_degismedikce_sorulur(olay, sorulan, atlanan):
    """"His coat trails behind him" yazınca palto hiç sorulmuyordu: kırk üç gerçek filmde giysinin en çok göründüğü otuz sahne."""
    bas = f"An old man with a short grey beard, wearing a navy wool coat and a red knitted cap. {DUNYA}."
    sorular = " ".join(s for t, s, _ in d.sahne_sorulari(bas, f"{olay} Full-body shot, 35mm lens.") if t == "gorunum")
    assert (not sorulan or sorulan in sorular) and (not atlanan or atlanan not in sorular)


@pytest.mark.parametrize("olay, sorulmaz, sorulur", [
    ("He takes off his navy coat and wraps it around the lost boy's shoulders.", ["grey sweater", "navy coat"], ["curly black hair", "red cap"]),
    ("He puts his red cap on the lost boy's head and smiles.", ["curly black hair", "a red cap?"], ["the boy wearing a grey sweater", "the man wearing a navy coat"]),
    ("He lifts the lost boy onto his shoulders.", [], ["grey sweater", "navy coat", "curly black hair", "red cap"])])
def test_giydirilen_montun_altinda_kalan_sorulmaz(olay, sorulmaz, sorulur):
    """Bekçi montunu çocuğa sarınca çocuğun kazağı montun altında kalır, "the man in the navy coat" da artık çocuğu anlatır."""
    bas = f"A railway guard in his fifties with a short grey beard, wearing a long navy coat and a red cap. {DUNYA}."
    cocuk = "the lost boy, a boy of seven with curly black hair, a thin grey sweater and brown trousers."
    sorular = " ".join(s for t, s, _ in d.sahne_sorulari(bas, f"{olay} Full-body shot, 35mm lens.", cocuk) if t in ("gorunum", "ters"))
    assert not [x for x in sorulmaz if x in sorular] and not [x for x in sorulur if x not in sorular]


@pytest.mark.parametrize("tarif, tur, sorulan", [
    ("The captain, an old grey cat with one eye, wearing a blue jacket.", "cat", "a cat"), ("the innkeeper, a badger with a green vest.", "badger", "a badger"),
    ("the old teacher, a slow tortoise with round glasses.", "tortoise", "a tortoise"), ("The tailor, a robot with thin silver fingers.", "robot", "a robot"), ("A young wizard, a frog in a purple hat.", "frog", "a frog"), ("The captain, a green snake with a torn hat.", "snake", "a snake"),
    ("A red and white koi carp with long whiskers.", "carp", "a carp"), ("A black jaguar with golden eyes.", "jaguar", "a jaguar"), ("A squid fisherman with a beard.", "", ""),
    ("A fluffy yellow chick.", "chick", "a chick"), ("A white pony with a long mane.", "pony", "a pony"),
    ("the old caretaker, a tall man of seventy with a grey moustache.", "", ""), ("The young man, a wolf at heart, in a grey coat.", "", ""), ("The rider, a dragon hunter in his forties.", "", "")])
def test_isiyle_anilan_hayvan_insan_sayilmaz(tarif, tur, sorulan):
    """"The captain, an old grey cat" insan sayılıyordu: iki el, iki ayak ve "tek kişi" soruluyor, her kare boşuna eleniyordu."""
    sorular = [s for t, s, _ in d.ana_sorulari(f"{tarif} {DUNYA}.")]
    assert d._tur(tarif) == tur and d._insan(tarif) == (0 if tur else 1)
    assert (f"Is the main character in this image {sorulan}?" in sorular) == bool(tur) and ("Is there exactly one person in this image?" in sorular) != bool(tur)


def test_isini_gagasiyla_yapan_kusa_cizilen_cumle_ve_kol_sorulur():
    """Senaryonun cümlesi sorulunca doğru kuş geri çevriliyor, göğsünden kol çıkan kuş geçiyordu."""
    bas, son, kol = "A large brown owl with golden eyes and mottled feathers. A ruined city.", "Photorealistic film.", ("kol", "Is the owl reaching forward with a limb?", False)
    iten = "The owl pushes the wooden door open. Full-body shot, 35mm lens."
    s = d.sahne_sorulari(bas, iten, son=son)
    eylem = next(x for t, x, _ in s if t == "eylem")
    assert "leans its feathered shoulder against the wooden door" in eylem and "pushes" not in eylem and kol in s
    assert "leans its feathered shoulder" in d.onarim_metni(bas, ("eylem", eylem, True)) and d.onarim_metni(bas, kol) == ""
    assert 0.16 < d.ESIK["kol"] < 0.70                                          # kollu kareler 0,84 ve üstü, kolsuzlar en çok 0,30 verdi
    for b, o, sonu in [(bas, "The owl flies over the city and holds a key. Full-body shot, 35mm lens.", son), (bas, "The owl walks along the wall. Full-body shot, 35mm lens.", son),
                    (bas, iten, "2D cartoon animation."), ("A tall man in a grey coat. A street.", "The man pushes the wooden door open. Full-body shot, 35mm lens.", son)]:
        s = d.sahne_sorulari(b, o, son=sonu)
        assert not any(t == "kol" for t, *_ in s) and ("eylem", d.EYLEM.format(next(iter(d.k.olaylar(o)))), True) in s
    s = d.sahne_sorulari(bas, "The owl waves goodbye to the boy. Full-body shot, 35mm lens.", son=son)          # açtığı kanat da uzuvdur: "kol uzatıyor mu" doğru kuşu eletirdi
    assert not any(t == "kol" for t, *_ in s) and any("stretches one wide wing out to the side" in x for t, x, _ in s if t == "eylem")
    cocuk, yanda = "A boy of twelve in a brown vest. A narrow street.", "the owl, a large brown owl with mottled feathers."
    s = d.sahne_sorulari(cocuk, "The owl holds a small key and the boy reaches for it. Full-body shot, 35mm lens.", yanda, son=son)
    assert kol in s and any(t == "eylem" and "a small key held in its beak" in x for t, x, _ in s) and d.onarim_metni(cocuk, kol, yanda) == ""


def test_uzatilan_yiyecekte_patiye_bakilir():
    """Kedi ekmeği insan gibi iki koluyla tuttu, denetçi geçirdi (28 Aralık): çizilen cümle ve patisi sorulur, geçmeyen kare baştan çizilir."""
    bas, son, kedi = "A newspaper boy of eleven in a grey flat cap. A busy city street.", "Warm period drama look.", "the grey cat, a skinny grey cat with green eyes."
    pati = ("pati", "Is the cat holding something with its front paws?", False)
    sor = lambda ozel, stil=son: d.sahne_sorulari(bas, ozel, kedi, son=stil)
    s = sor("He holds out a piece of bread, and the cat sniffs it. Full-body shot.")
    assert pati in s and "the cat sits with both front paws on the ground" in s[0][1]
    assert d.onarim_metni(bas, pati, kedi) == "" and d.kusur([0.2], [pati]) == 0 and d.kusur([0.83], [pati]) is None
    assert pati not in sor("He holds out a piece of bread, and the cat sniffs it. Full-body shot.", "Pixar style animation.")
    assert pati not in sor("The cat sleeps beside him. Full-body shot.")


def test_agziyla_tutan_hayvanin_patisine_bakilir():
    """Feneri insan gibi patisiyle tutan tilki (28 Aralık): çizilen cümle ve patisi sorulur; patisini doğal kullanan işte sorulmaz."""
    tilki, son, kopek = "A young red fox with thick orange fur. A snowy forest.", "Photorealistic film.", "the dog, a large brown dog with floppy ears."
    s = d.sahne_sorulari(tilki, "The fox holds a lit brass lantern. Full-body shot, 35mm lens.", son=son)
    assert ("pati", d.PATI.format("fox"), False) in s and any(t == "eylem" and "hanging from its mouth" in x for t, x, _ in s)
    assert not any(t == "pati" for t, *_ in d.sahne_sorulari(tilki, "The fox opens a small wooden box. Full-body shot, 35mm lens.", son=son))
    s = d.sahne_sorulari("A boy of twelve in a brown vest. A street.", "The dog brings the boy a red ball. Full-body shot, 35mm lens.", kopek, son=son)
    assert ("pati", d.PATI.format("dog"), False) in s and any(t == "eylem" and "a red ball held in its mouth" in x for t, x, _ in s)


def test_balikta_insan_bacagi_sorulur():
    soru = ("uzuv", "Does the carp have human arms or legs?", False)
    bas = "A red and white koi carp with long whiskers. A clear garden pond in autumn."
    assert soru in d.ana_sorulari(bas) and soru in d.sahne_sorulari(bas, "The koi leaps out of the water. Full-body shot, 35mm lens.")
    assert soru not in d.sahne_sorulari(bas, "The girl touches the koi. Full-body shot, 35mm lens.", "the girl, a girl of nine in a red coat.")
    assert not any(t == "uzuv" for t, *_ in d.ana_sorulari("A brown wolf. A forest.") + d.ana_sorulari("A tall man in a grey coat. A street."))
    assert 0.61 < d.ESIK["uzuv"] < 0.99 and d.onarim_metni(bas, soru) == ""


def test_basi_olmayan_govde_geri_cevrilir():
    """Başı silinen on dört karenin hepsi en çok 0,47, insanlı sağlam kareler en az 0,68 aldı (30 Aralık)."""
    bas = "A weathered man of thirty with a red scarf and a beige linen coat. A dry desert."
    sorulur = lambda bas, ozel, *a: ("bassiz", d.BASSIZ, True) in d.sahne_sorulari(bas, ozel, *a)
    assert sorulur(bas, "He kneels on the cracked clay, digging with both hands. Medium shot.")
    assert sorulur(bas, "He looks up at the sky. Close-up on his face.")
    assert sorulur(bas, "He hugs the boy. Medium shot.", "A boy of nine with curly hair and a blue shirt")
    # Başı işi gereği görünmeyen kişi başsız sayılmaz, hayvanda insan başı aranmaz
    for ozel in ("He dives into the lake.", "He leans into the engine, turning a wrench.", "He buries his head in his hands.", "He opens the umbrella.", "He crawls under the truck."):
        assert not sorulur(bas, f"{ozel} Medium shot."), ozel
    assert not sorulur("A small red fox with a white tail. A snowy forest.", "The fox runs across the snow. Wide shot.")
    assert 0.47 < d.ESIK["bassiz"] < 0.68


def test_sonuk_yazilan_fener_yanarsa_geri_cevrilir():
    """alz5c0g9'da yanan fenerli iki kare doğru cevaba 0,04 ve 0,05, sönük fenerli sekiz çizim en az 0,62 verdi."""
    assert d.lamba_sorusu("A stone forge with a single dark, unlit brass lantern with empty black glass and no flame hanging on its hook.") == [("sonuk", d.LAMBA.format("lantern"), False)]
    assert d.lamba_sorusu("A dark, unlit oil lamp with empty black glass and no flame.") == [("sonuk", d.LAMBA.format("lamp"), False)]
    assert not d.lamba_sorusu("A brass lantern hangs on its hook.") and not d.lamba_sorusu("A dark, unlit room. A lantern glows.")


def test_karede_film_ekipmani_aranir():
    """Macera provasında çeşmenin taş başlığı üç ayaklı bir film kamerasına döndü. Konusu kamera ya da sahne olan filmde o alet yerindedir."""
    sorulan = [("iki", d.CEKIM_ALETI, False)]
    for x in ("A stone fountain on the left. He runs straight toward the camera. Wide shot, static camera.", "The camera pushes in slowly on her face.", "The stagecoach rolls away.",
              "Wide shot with a static camera.", "He looks into the camera."):
        assert d.cekim_sorusu(x) == sorulan, x
    for x in ("She lifts her old camera.", "A photographer in a black coat.", "The old man climbs the stage.", "A camera on the table, a red book.", "He sings into the microphone.",
              "the camera, a black film camera with a leather strap."):
        assert not d.cekim_sorusu(x), x
    assert d.kusur([0.27], sorulan) == 0 and d.kusur([0.59], sorulan) is None and not d.onarim_metni("A man in a coat.", sorulan[0])      # baştan çizilir
    assert 0.05 < d.ESIK["sonuk"] < 0.62 and d.onarim_metni("An old man. A forge.", ("sonuk", d.LAMBA.format("lantern"), False)) == ""


def test_pantolonu_yazan_kahraman_ciplak_bacakli_cizilirse_geri_cevrilir():
    """Göçebe tarifinde pantolon yazarken montunun altında çıplak bacakla çizildi, denetçi geçirdi (29 Aralık): kusurlu on dokuz kare en çok 0,67."""
    gocebe = "A nomad in his thirties, his long fair hair tied back, wearing plain dark trousers, a sand-colored raincoat and dusty leather boots. A wide desert."
    soru = ("bacak", "Does the man have bare legs?", False)
    assert soru in d.ana_sorulari(gocebe) and soru in d.sahne_sorulari(gocebe, "He walks along the tracks.")
    assert soru in d.sahne_sorulari(gocebe, "He kneels beside the camel.", "the camel, a tall brown camel with a red saddle")
    for ozel in ("He rolls up his trousers and wades into the pool.", "He walks barefoot over the sand.", "He stands knee-deep in the pool.", "He pulls off his boots.",
                 "He rolls his dark trousers up to the knee.", "He crawls across the stone floor.", "The rushing water swirls around his waist and hides his legs."):
        assert not any(t == "bacak" for t, *_ in d.sahne_sorulari(gocebe, ozel)), ozel
    for ozel in ("He rolls up his sleeves.", "He takes off his hat.", "He pulls the torn map out of the coat."):
        assert soru in d.sahne_sorulari(gocebe, ozel), ozel
    for tarif in (gocebe.replace("plain dark trousers, ", ""), gocebe.replace("plain dark trousers", "torn trousers rolled to the knee"), "A brown wolf. A forest.",
                  "Two men in dark trousers and grey coats. A street."):
        assert not any(t == "bacak" for t, *_ in d.ana_sorulari(tarif)), tarif
    assert not any(t == "bacak" for t, *_ in d.sahne_sorulari(gocebe, "She hands him the cup.", "Mara, a woman of thirty with black hair in a short green dress"))
    assert 0.60 < d.ESIK["bacak"] < 0.80 and d.onarim_metni(gocebe, soru) == ""


@pytest.mark.parametrize("isi", ["bird watcher", "luthier", "piano tuner", "chimney sweep", "stonemason", "cartographer", "gondolier", "bell ringer", "kite maker", "outlaw", "drifter",
                                 "lion tamer", "snake charmer", "goat herder", "dragon slayer", "fire eater", "knife thrower", "gold prospector", "choreographer", "shipwright", "sherpa",
                                 "headmaster", "husband", "wife", "octogenarian", "ski jumper", "town crier", "organ grinder", "pole vaulter", "rickshaw puller", "milliner", "news anchor", "angel"])
def test_seyrek_meslek_insan_sayilir(isi):
    assert d._insan(f"A {isi} with white hair, wearing a khaki vest.") == 1


@pytest.mark.parametrize("tarif", ["A giant anteater with a long snout.", "A ship model with white sails.", "A laser printer with a red light.",
                                   "A coffee grinder with a brass handle.", "A rusty anchor with a chain.", "A goat with a bell.", "An elephant matriarch with long tusks."])
def test_meslege_benzeyen_ad_insan_sayilmaz(tarif):
    assert not d._insan(tarif)


@pytest.mark.parametrize("bas, soru", [
    ("A friendly skeleton with a black top hat.", "a skeleton"), ("A zombie with grey skin and a torn brown suit.", "a zombie"), ("A green alien with large black eyes.", "an alien"),
    ("A blue genie with a black goatee.", "a genie"), ("A two-headed ogre with green skin.", "an ogre"), ("A white unicorn with a silver horn.", "a unicorn"), ("An old owl with one eye.", "an owl")])
def test_masal_yaratiginin_turu_sorulur(bas, soru):
    """İskelet, zombi, uzaylı ve cin kahramanda denetçi hiçbir şey sormuyordu: kare insan ya da başka bir yaratık çıksa da geçiyordu."""
    sorular = d.ana_sorulari(f"{bas} A misty forest clearing at dawn.")
    assert ("tur", f"Is the main character in this image {soru}?", True) in sorular and any(t == "ikiz" for t, *_ in sorular)


def test_kayakla_atlayan_kazakli_sanilmaz():
    """"A ski jumper ..." tarifinde denetçi "Is the man wearing a jumper?" diye soruyor, kırmızı tulumlu doğru kareyi eliyordu."""
    bas = "A ski jumper in his twenties with short brown hair, wearing a red suit and a white helmet. A steep white slope in the Alps."
    assert not any("jumper" in str(x[1]) for x in d.ana_sorulari(bas))
    assert any("green jumper" in str(x[1]) for x in d.ana_sorulari("A man in his twenties with brown hair, wearing a green wool jumper. A quiet street."))


def test_tek_goz_sahnelerde_iki_goz_diye_sorulur():
    """Ana görselde tek olan göz sahnede ikilenince soran yoktu; yandan görünen doğru kareye "exactly one eye" 0,36 verdi."""
    bas = f"A small tin robot with one round blue glass eye and a red scarf. {DUNYA}."
    soru = ("goz", "Does the robot have two eyes?", False)
    for kadraj in ("Close-up of its head, 85mm lens.", "Waist-up medium shot, 50mm lens.", "Full-body shot, 35mm lens."):
        assert soru in d.sahne_sorulari(bas, f"It looks up. {kadraj}")
    assert soru not in d.sahne_sorulari(bas, "It looks up. Over-the-shoulder shot, 50mm lens.") and soru not in d.sahne_sorulari(bas, "It looks up. Wide establishing shot, 24mm lens.")
    assert "one single large round blue glass eye" in d.onarim_metni(bas, soru)
    assert not [t for t, *_ in d.sahne_sorulari(f"A small tin robot with two blue eyes. {DUNYA}.", "It looks up. Close-up.") if t == "goz"]


@pytest.mark.parametrize("tarif, sac", [
    ("a girl of six with two blond pigtails, freckles and a yellow coat", "blond hair"), ("a woman with a long silver braid and a blue coat", "silver hair"), ("a tiny woman with a white bun, a purple coat", "white hair"),
    ("a man with a black topknot and a grey robe", "black hair"), ("a woman with her auburn hair in a loose braid", "auburn hair"), ("a woman with a long silver-streaked black braid", None),
    ("a woman with a thick blond braid and a red beanie", None), ("a girl with a red ribbon on her braid", None), ("a woman with a brown bun in her hand", None), ("a woman with white buns on a tray", None)])
def test_orgunun_rengi_sac_rengi_diye_sorulur(tarif, sac):
    """"Two blond pigtails" yazan kızın saçı hiç sorulmuyordu."""
    sorular = [s for t, s, _ in d.ana_sorulari(f"{tarif[:1].upper()}{tarif[1:]}. {DUNYA}.") if "hair" in str(s)]
    assert sorular == ([f"Does the {'girl' if 'girl' in tarif else 'man' if ' man ' in tarif else 'woman'} have {sac}?"] if sac else [])


def test_tek_goz_onariminda_rengi_ve_cami_kalir():
    bas = f"A waist-high tin robot with one big blue glass eye in the middle of its face. {DUNYA}."
    assert "one single large blue glass eye in the middle of its face" in d.onarim_metni(bas, ("goz", "", True))


def test_ana_gorselin_sorulari():
    tek = "A small copper robot with one glowing amber eye"
    robot = [("tur", "Is the main character in this image a robot?", True), ("ikiz", "Can you see more than one robot in this image?", False)]
    assert d.ana_sorulari(f"{tek}. {DUNYA}.") == [("goz", "Does the robot have exactly one eye?", True), *robot]
    assert d.ana_sorulari(f"{tek} and one blue eye. {DUNYA}.") == robot
    kisi = [("kisi", d.KAC_KISI[1], True), ("el", 2, True), ("ayak", 2, True), ("cins", "Is this person a woman?", False)]
    assert [x for x in d.ana_sorulari(f"{ADAM}. {DUNYA}.") if x[0] != "gorunum"] == kisi
    assert [x for x in d.ana_sorulari(f"{ADAM}. A camp full of soldiers.") if x[0] != "gorunum"] == []
    assert d.ana_sorulari(f"A grey wolf. {DUNYA}.")[0] == ("tur", "Is the main character in this image a wolf?", True)
    assert d.ana_sorulari(f"A tired old eagle. {DUNYA}.")[0][1] == "Is the main character in this image an eagle?"


LIRA = ("A diminutive dragon named Lira, slender and covered in smooth midnight-scaled hide. It wears a tattered kelp-green cloak draped over its back and rough "
        "bark-brown boots. A single sapphire feather rests on its crown, the only saturated hue. The deep cavern stretches beneath the mountain, its floor a "
        "jagged mosaic of basalt. The ancient stone door lies on the left.")
POSTACI = "A postwoman in her thirties with a long auburn braid, wearing a navy uniform coat, a red striped scarf and a brown leather satchel. A stone village."
FIRINCI = "An old baker with curly silver hair, wearing a green apron over a brown dress."


def test_tek_olan_esya_iki_mi():
    """Tek tüy iki kulakta birer tüy, tek örgü koşarken iki örgü çizildi (25 Aralık)."""
    def tek(bas):
        return [s for t, s, _ in d.sahne_sorulari(bas, "She looks up.") if t == "tek"]
    assert tek(LIRA) == ["Are there two feathers on the head of the character?"]
    assert tek(POSTACI) == ["Are there two braids on the postwoman?"]
    assert tek(f"{ADAM}, a single vibrant crimson scarf around his neck. {DUNYA}.") == ["Are there two scarves on the man?"]
    # gömleğin yakası iki parçadır (31 Aralık 21.00: sekiz sağlam kare "iki yakalı" diye elendi); köpeğin tasması yine sorulur
    assert tek(f"{ADAM}, wearing a linen shirt; a single bright orange wool collar stands out against the muted earth tones. {DUNYA}.") == []
    assert tek(f"A small brown dog, a single red collar around its neck. {DUNYA}.") == ["Are there two collars on the character?"]
    for bas in ("A girl with two long braids and a wool hat", "A man with one green eye and one blue eye, a bag of apples", "A robot with one arm and a cloak",
                "Two brothers, each with a single feather"):
        assert tek(f"{bas}. {DUNYA}.") == []
    assert tek(f"{ADAM}. One single tie hangs from the lamp post.") == []         # dünyanın eşyası kahramanın üstünde değildir
    assert ("tek", "Are there two feathers on the head of the character?", False) in d.ana_sorulari(LIRA)
    # İki tüyden birini sildiren cümle ikisini de sildi: o kare baştan çizilir. Örgüde aynı cümle işe yaradı.
    assert d.onarim_metni(LIRA, ("tek", tek(LIRA)[0], False)) == ""
    assert d.onarim_metni(POSTACI, ("tek", tek(POSTACI)[0], False)).startswith("The postwoman has exactly one braid. Remove the extra braid. Keep everything")


def test_kahramanin_esyasi_baskasina_gecti_mi():
    """Postacının çantası fırıncının omzunda, ejderhanın tüyü ara plandaki kristalin içinde çizildi (25 Aralık)."""
    def sizma(bas, ozel, ikinci=""):
        return [s for t, s, _ in d.sahne_sorulari(bas, ozel, ikinci) if t == "sizma"]
    mont = "Can you see the navy coat on the old baker?"
    assert sizma(POSTACI, "She holds out the letter.", FIRINCI) == [
        "Can you see the red striped scarf on the old baker?", "Can you see the brown leather satchel on the old baker?", mont]
    assert sizma(POSTACI, "She hands the satchel to the old baker, tears on her scarf and her coat.", FIRINCI) == []        # eylem eşyayı ona veriyor olabilir
    assert sizma(POSTACI, "She holds out the letter.", FIRINCI.replace("green apron", "wool scarf, a green apron")) == [
        "Can you see the brown leather satchel on the old baker?", mont]
    # Giysileri benzeyen ya da ikincinin giysisi yazılmamış sahnede mont sorulmaz: evet cevabı kusur olmaz
    for ikinci in (FIRINCI.replace("green apron", "navy apron"), "An old baker with curly silver hair.", KOPEK):
        assert mont not in " ".join(sizma(POSTACI, "She holds out the letter.", ikinci))
    assert sizma(POSTACI, "She holds out the letter.") == []
    ara = "Macro insert shot of the crystal fragment, a pale teal shard, shallow depth of field."
    assert sizma(LIRA, ara) == ["Can you see the tattered kelp-green cloak in this image?", "Can you see the sapphire feather in this image?"]
    assert sizma(LIRA, "Macro insert shot of the crystal in its paws, shallow depth of field.") == []
    canta, tuy = (d.onarim_metni(b, ("sizma", s, False), i) for b, s, i in (
        (POSTACI, "Can you see the brown leather satchel on the old baker?", FIRINCI), (LIRA, "Can you see the sapphire feather in this image?", "")))
    assert canta.startswith("Remove the brown leather satchel from the old baker. Keep everything else") and "same postwoman and the same baker" in canta
    assert tuy.startswith("Remove the sapphire feather from the image.") and "dragon" not in tuy
    assert d.onarim_metni(POSTACI, ("sizma", mont, False), FIRINCI) == ""          # düzeltilince postacının da montu gitti: baştan çizilir


def test_kahramanin_turu_sorulur():
    tur = d.ana_sorulari(LIRA)[0]
    assert tur == ("tur", "Is the main character in this image a dragon?", True)
    assert d.onarim_metni(LIRA, tur) == ""         # düzeltilen kedi kanatsız, iki ayaklı bir kertenkele oldu: ana görsel baştan çizilir
    assert "tur" not in [t for bas in (ADAM, POSTACI, "Two wolves", "A strange creature", "A wolf hunter") for t, *_ in d.ana_sorulari(f"{bas}. {DUNYA}.")]
    for bas, ad in (("A small fox kit with ginger fur", "a fox kit"), ("A small red panda with a bushy tail", "a red panda"), ("A brown guinea pig", "a guinea pig"),
                    ("A rusty robot dog", "a robot dog"), ("A golden eagle", "an eagle")):
        assert d.ana_sorulari(f"{bas}. {DUNYA}.")[0][1] == f"Is the main character in this image {ad}?"


def test_hayvan_ikilendi_mi():
    """Sahnede ikinci bir küçük ejderha, ikinci bir kartal çizildi; insanı kişi sayısı sorusu tutar."""
    def ikiz(bas, ozel, ikinci=""):
        return [s for t, s, _ in d.sahne_sorulari(f"{bas}. {DUNYA}.", ozel, ikinci) if t == "ikiz"]
    assert ikiz("A hatchling sea turtle with an olive shell", "The hatchling crawls toward the sea.") == ["Can you see more than one sea turtle in this image?"]
    assert ikiz("A golden eagle", "The eagle dives toward the river.", COBAN) == ["Can you see more than one eagle in this image?"]
    for bas, ozel, ikinci in (("A golden eagle", "Two eagles circle above it.", ""), ("A golden eagle", "It lands beside another eagle.", ""),
                              ("A golden eagle", "A crow chases it.", ""), ("A small dragon", "It stares at its own reflection.", ""),
                              ("A small dragon", "It nudges the cracked egg.", ""), ("A small dragon", "It runs to her.", "the mother dragon, huge and grey."),
                              ("Two wolves", "They run.", ""), (ADAM, "He runs.", "")):
        assert ikiz(bas, ozel, ikinci) == [], (bas, ozel)
    # "Remove the other eagle" kahramanı sildi: kare baştan çizilir
    assert d.onarim_metni("A golden eagle. A cliff.", ("ikiz", "Can you see more than one eagle in this image?", False)) == ""


def test_kahramanin_gorunusu_sorulur():
    """Saç, sakal, giysi ve başlık her karede tarifteki gibi mi."""
    def gor(tarif, ozel="He looks up.", ikinci=""):
        return [s for t, s, _ in d.sahne_sorulari(f"{tarif}. {DUNYA}.", ozel, ikinci) if t == "gorunum"]
    balikci = "A man in his forties with a short salt-and-pepper beard and messy black hair. He wears a mustard yellow oilskin raincoat over a wool sweater"
    sakal, sac, mont = ("Does the man have a short salt-and-pepper beard?", "Does the man have messy black hair?",
                        "Is the man wearing a mustard yellow raincoat?")
    assert gor(balikci) == [sakal, sac, mont]
    assert gor(balikci.replace("sweater", "sweater, and a red knitted beanie")) == [sakal, mont, "Is the man wearing a red beanie?"]      # şapkalıda saç
    assert gor(balikci, "He takes off his raincoat.") == [sakal, sac]              # sahnede adı geçen değişiyor olabilir
    for ozel in ("He pulls up his hood.", "He buries his face in the scarf.", "Years later, the man sits by the fire.", "He turns his back to the sea."):
        assert gor(balikci, ozel) == []
    assert gor("A boy, wearing a wool sweater and a dark blue puffer jacket") == ["Is the boy wearing a dark blue jacket?"]            # üstteki
    assert gor("A girl of seven, wearing a knee-length navy school pinafore with a white collar") == ["Is the girl wearing a navy pinafore?"]
    assert gor("A small robot with a tiny, bright red scarf and curly hair") == ["Is the robot wearing a bright red scarf?"]
    assert gor(balikci, "He shields a tiny candle flame.") == [sakal, sac, mont]
    assert gor("A bald man without a beard. He holds a grey coat") == []            # giymediği giysi
    assert gor("Two brothers with black hair") == [] and gor("A grey wolf with thick fur") == []
    assert gor(POSTACI.split(".")[0], "She holds out the letter.", FIRINCI)[-2:] == [
        "Does the old baker have curly silver hair?", "Is the old baker wearing a green apron?"]
    m = d.onarim_metni(f"{balikci}. {DUNYA}.", ("gorunum", sakal, True))
    assert m.startswith("Give the man a short salt-and-pepper beard. Keep everything else") and "same face" in m and "same clothes" not in m
    assert d.onarim_metni(POSTACI, ("gorunum", "Is the old baker wearing a green apron?", True), FIRINCI).startswith("Dress the old baker in a green apron. Keep")


def test_ana_esya_karede_mi():
    """Sahnenin eylemi ana eşyayı anıyorsa eşya karede ve kendi renginde olmalı."""
    zarf = "the cream envelope, a hand-sized cream paper envelope with a red wax seal."
    def esya(ozel):
        return [s for t, s, _ in d.sahne_sorulari(POSTACI, ozel, "", zarf) if t == "nesne"]
    assert esya("She holds out the envelope.") == ["Can you see the cream envelope in this image?"]
    assert esya("Macro insert shot of the envelope on the snow, shallow depth of field.") == ["Can you see the cream envelope in this image?"]
    # Anılmayan, kaybolan ya da yüzün yakın planında kadraj dışında kalan eşya sorulmaz
    for ozel in ("She climbs the stairs.", "She searches for the lost envelope.", "She throws the envelope into the fire.",
                 "She hides the envelope inside her coat.", "She grips the envelope. Close-up of her face."):
        assert esya(ozel) == [], ozel
    assert d.onarim_metni(POSTACI, ("nesne", "Can you see the cream envelope in this image?", True)) == ""


def test_omuz_ustunden_gorunen_kisinin_yuzu_sorulmaz():
    bas = f"A man in his forties with black hair, a grey beard and round glasses. He wears a green raincoat. {DUNYA}."
    s = [x for t, x, _ in d.sahne_sorulari(bas, "He looks at the sea. Over-the-shoulder shot.") if t == "gorunum"]
    assert s == ["Does the man have black hair?", "Is the man wearing a green raincoat?"]


def test_duzeltilemeyen_kusurda_kare_bastan_cizilir(tmp_path, monkeypatch):
    # Yanlış tür düzeltilmez: ikinci deneme de tarife göre, başka tohumla çizilir
    kurt = [x.replace(SAHNELER[0].split(". ")[0], "A grey wolf") for x in SAHNELER]
    istek = []
    s, tohumlar = _ciz(monkeypatch, lambda g, q: [0.1 if t == "tur" and g.info["tohum"] == 7 else 0.9 for t, *_ in q], kurt, tmp_path, istek=istek)
    assert tohumlar[:2] == [7, 8] and istek[0] == istek[1]


DURAN = """She passes the shuttle through the warp threads.
He pushes the saw across the plank, sawdust falling.
He slides the plane down the plank.
He huddles in the corner, soaked, both of his arms wrapped around a tiny candle. He shields the flame, chest heaving, eyes wide and desperate.
He watches as the tiny candle flame dies, his face falling into shadow. The cracked lantern lies dark on the floor beside him.
He leans over the low stone wall and stretches his whole arm down toward the envelope. His fingertips tremble above the paper, teeth gritted.
The old baker throws both arms around his neck and he hugs her back, his eyes closing. Tears run into the striped scarf.
He sits on a crate and hugs the brown puppy. The boat rocks behind him.
He grips the ship's wheel with both hands, knuckles white. Waves crash over the bow behind him.
He plays the old violin with closed eyes, bow gliding over the strings.
He runs his fingers along the crack in the wall, lips parted.
He pulls the scarf tighter around his neck, shivering. Snow gathers on his shoulders.
Hands trembling, he unfolds the yellowed map.
He holds the letter, creased and yellowed, and reads it by the candle.
His face falls, lit by the fire, and tears run into his beard.""".splitlines()
GIDEN = """He pushes the plane into the hangar.
He pulls the cord through the forest.
He pushes the cart across the yard.
He squeezes between two crowded stalls toward the camera, both arms wrapped around the music box.
He climbs the final wet steps, shivering, both of his arms wrapped around the cracked lantern.
He holds his hat and runs.
He holds the lantern as the boat drifts past the pier.
He grips the reins as the horse gallops through the storm.
He clutches the mast. A huge wave sweeps him across the deck.
He is dragged across the floor by the rope, fingers clawing at the boards.
He stares ahead, legs pumping, breath tearing from his chest.
He looks over his shoulder, then lunges for the key.
He leans into the storm and trudges on, scarf over his mouth.
He turns on his heel and storms out of the room.
He places one foot after another on the ice.
He lifts the sulfur bottle, wrapped in a cloth, from the bench and walks deliberately toward the glowing forge, shoulders straining.
He takes the lantern, cracked and dark, and climbs the stairs.
The old man shuffles toward the window. He looks at the sky.
Rain falls on the pier.""".splitlines()


def test_yerinde_duran_kisi():
    """Kamera yalnız kişi olduğu yerde kalıyorsa kilitlenir: ölen alevin, çarpan dalganın işi kişinin işi değildir; emin olunmayan sahnede kilit yok."""
    bas = f"{ADAM}. {DUNYA}."
    assert [x for x in DURAN if not d.yerinde_duruyor(bas, x, FIRINCI if "baker" in x else "")] == []
    assert [x for x in GIDEN if d.yerinde_duruyor(bas, x)] == []
    tilki = f"A small red fox with amber eyes. {DUNYA}."
    assert d.yerinde_duruyor(tilki, "It lifts its head and listens, one paw raised. Leaves rustle behind it.")
    assert not d.yerinde_duruyor(tilki, "It holds the key in its jaws and trots toward the light.")
    assert not d.yerinde_duruyor(bas, "")
    assert d.yerinde_duruyor(bas, "He leans in, both arms pressing the soaked cloth into the crack of the boat's hull.")          # kayık özne değil (1 Ocak 09:00)
    assert not d.yerinde_duruyor(bas, "He holds the rail as the boat speeds across the bay.")
    for x in ("She buries her face in the scarf.", "She coils the rope around her wrist, breathing slowly.", "She pauses as she senses a movement in the dark."):
        assert d.yerinde_duruyor(bas, x), x
    for x in ("She buries the box in the sand and runs.", "She twists through the air."):
        assert not d.yerinde_duruyor(bas, x), x


def test_not_ve_esik():
    soru = [("eylem", "a", True), ("kol", "b", False), ("el", 2, True)]
    assert d.notu([0.9, 0.8, 1.0], soru) == (pytest.approx(0.9), True) and d.notu([], []) == (1.0, True)
    # Üçüncü kol yanda sarkıyor; üç el var; anlatılan olay yok
    assert not any(d.notu(x, soru)[1] for x in ([0.9, 0.18, 1.0], [0.9, 0.8, 0.0], [0.1, 0.9, 1.0]))


def test_uzuv_sayimi_pod_karelerinin_kutulariyla():
    # 24 Aralık'ta podda çizilen koşu sahnesinin iki adayı: ilki üç elli, ikincisi sağlam
    uc = [(0.89, [365, 350, 625, 935], "a person"), (0.41, [363, 593, 399, 633], "a human hand"), (0.41, [466, 585, 520, 629], "a human hand"),
          (0.35, [577, 637, 622, 672], "a human hand"), (0.33, [364, 350, 627, 937], "a human hand")]
    assert d.uzuv_say(uc, 704, 1280) == 3 and d.uzuv_say(uc[:3], 704, 1280) == 2
    assert d.uzuv_say(uc[1:2] + [(0.32, [360, 590, 405, 640], "a human hand"), (0.21, [10, 10, 50, 50], "a human hand")], 704, 1280) == 1
    # Aynı sahnenin üç ayaklı adayı ve sağlam adayı; bulucu adları birleştirerek yazıyor
    ad = "a foot a shoe a boot"
    uc = [(0.384, [411, 984, 522, 1049], ad), (0.288, [598, 875, 649, 985], ad), (0.275, [414, 951, 467, 989], ad), (0.221, [408, 950, 525, 1052], ad)]
    iki = [(0.4, [373, 887, 465, 938], ad), (0.297, [590, 763, 627, 861], ad), (0.261, [365, 873, 473, 949], ad), (0.229, [578, 756, 637, 867], ad)]
    assert d.uzuv_say(uc, 704, 1280, "ayak") == 3 and d.uzuv_say(iki, 704, 1280, "ayak") == 2 and d.uzuv_say(uc, 704, 1280) == 0
    # Diz çöken 3B çocuk: çıplak dizi yalnız "a foot"; ayakkabı görünmeyen karede çıplak ayak yine sayılır
    diz = [(0.399, [127, 449, 189, 521], ad), (0.272, [29, 451, 93, 517], ad), (0.232, [87, 483, 128, 521], "a foot")]
    assert d.uzuv_say(diz, 352, 640, "ayak") == 2 and d.uzuv_say([(p, b, "a foot") for p, b, _ in diz], 352, 640, "ayak") == 3


def test_sahipsiz_el_ucuncu_kolu_yakalar():
    """28 Aralık kareleri: iki kişide toplam dört el sayıyı aşmıyordu ama kızın üçüncü eli hiçbir bileğe düşmüyor."""
    eller, bilekler = [[177, 358, 200, 383], [289, 357, 309, 385], [83, 431, 98, 453], [63, 361, 82, 376]], [(305, 351, 0.94), (188, 351, 0.96), (179, 374, 0.96), (78, 374, 0.91)]
    assert d.sahipsiz_el(eller, bilekler)
    # Kaldırdığı kolu ve iki sarkan eli olan çocuk: üç el, dört bilek
    assert d.sahipsiz_el([[177, 250, 229, 302], [266, 534, 303, 576], [198, 508, 220, 551]], [(253, 369, 0.43), (181, 287, 0.96), (291, 534, 0.97), (188, 305, 0.8)])
    # Sağlam kareler: el kutusunun biraz dışındaki bilek; biri zor görünen bilekler
    assert not d.sahipsiz_el([[177, 286, 236, 358], [195, 618, 223, 638]], [(336, 622, 0.86), (211, 607, 0.91), (246, 402, 0.81), (193, 359, 0.93)])
    assert not d.sahipsiz_el([[250, 412, 269, 433], [304, 443, 319, 461]], [(223, 625, 0.55), (179, 625, 0.21), (314, 433, 0.93), (251, 416, 0.96)])
    # Bir bilek iki elin sahibi olamaz; ilk el öteki bileğe kayınca ikisi de yerini bulur; yeri bilinmeyen bilek her ele yeter
    iki = [[0, 0, 20, 20], [10, 0, 30, 20]]
    assert d.sahipsiz_el(iki, [(15, 5, 0.9), (200, 200, 0.9)]) and not d.sahipsiz_el(iki, [(15, 5, 0.9), (0, 5, 0.9)])
    assert not d.sahipsiz_el(iki, [(15, 5, 0.9), (200, 200, 0.1)]) and not d.sahipsiz_el([], [])
    # Dalgıcın beyaz paleti 0,44 ile el sanıldı: ayak bileğinin ucunda; yeri bilinmeyen ayak bileği elin yerini tutmaz
    palet, el, bilek = [240, 274, 287, 313], [130, 395, 144, 409], [(140, 406, 0.91), (149, 401, 0.58)]
    assert d.sahipsiz_el([palet, el], bilek) and not d.sahipsiz_el([palet, el], bilek, [(238, 312, 0.8)]) and d.sahipsiz_el([palet, el], bilek, [(238, 312, 0.1)])


def test_kisi_kutulari_ufak_ve_yinelenen_kisiyi_saymaz():
    adam, kadin = [100, 200, 300, 900], [350, 220, 520, 910]
    kutular = [(0.9, adam, "a person"), (0.5, [105, 210, 300, 890], "a person"), (0.6, kadin, "a person"), (0.4, [600, 300, 630, 400], "a person"),
               (0.2, [560, 100, 700, 900], "a person"), (0.5, [0, 0, 90, 900], "a human hand")]
    assert d.kisi_kutulari(kutular, 1280) == [adam, kadin]


@pytest.mark.parametrize("kisi, en_cok, bilekler, dogru", [
    (2, 4, [(20, 20), (120, 20), (220, 20), (900, 900)], 1.0), (2, 4, [(20, 20), (120, 20), (900, 900), (950, 900)], 0.0),
    (1, 2, [(20, 20), (120, 20)], 1.0), (1, 2, [(20, 20), (900, 900)], 0.0), (1, 2, [(20, 20), (120, 20), "uzakta"], 1.0),
    (-1, 2, [(20, 20), (900, 900)], 1.0),       # eksi: kadrajda hayvan var
    (1, 4, [(900, 900)] * 4, 1.0),              # ikinci kişi görünmüyor: elin kimin olduğu bilinmez
    (2, 4, None, 1.0), (2, 4, "düştü", 1.0)])   # poz modeli yok ya da ölçüm düştü: eller yalnız sayılır, denetim sürer
def test_her_el_bir_bilege_dusmeli(monkeypatch, kisi, en_cok, bilekler, dogru):
    torch = pytest.importorskip("torch")
    from types import SimpleNamespace

    from PIL import Image

    hayvan, kisi = kisi < 0, abs(kisi)
    eller = [[x, 0.0, x + 40, 40] for x in (0, 100, 200)[:3 if kisi == 2 else 2]]
    if bilekler and bilekler[-1] == "uzakta":           # kişinin kutusu dışındaki el (robotun eli) onun üçüncü eli değildir
        bilekler = bilekler[:-1]
        eller.append([600.0, 1000.0, 640.0, 1040.0])

    class Isle:
        tokenizer = SimpleNamespace(encode=lambda x, add_special_tokens: [0])

        def __call__(self, **_):
            class Girdi(dict):
                input_ids = None

                def to(self, _):
                    return self
            return Girdi()

        def post_process_grounded_object_detection(self, *_, **__):
            kisiler = [[300.0 * i, 0.0, 300.0 * i + 250, 900.0] for i in range(kisi)]
            return [{"scores": torch.tensor([0.26] * len(eller) + [0.8] * kisi), "boxes": torch.tensor(eller + kisiler),
                     "text_labels": ["a human hand"] * len(eller) + ["a person"] * kisi}]

    def olc(g, kisiler):
        assert len(kisiler) == kisi and g.size == (704, 1280)
        if bilekler == "düştü":
            raise RuntimeError("bellek")
        return [([(x, y, 0.9) for x, y in bilekler], [])] * 2
    yuklenen = []
    monkeypatch.setattr(d, "_modeller", lambda c: (Isle(), None, Isle(), lambda **_: None))
    monkeypatch.setattr(d, "bilek_yukle", lambda c: yuklenen.append(c) or (olc if bilekler else None))
    denet = d.denetci_yukle("cpu")
    assert [denet(Image.new("RGB", (704, 1280)), [("el", en_cok, not hayvan)]) for _ in range(2)] == [[dogru]] * 2 and len(yuklenen) == (2 * kisi == en_cok and not hayvan)


@pytest.mark.parametrize("bilekler, sayilan", [
    ([(320, 420, 0.9), (120, 420, 0.9)], 2), ([(320, 420, 0.9), (120, 420, 0.1)], 1),       # görünmeyen bileğin ucundaki el kucaktaki köpeğin patisi olabilir
    ([(320, 900, 0.9), (600, 420, 0.9)], 0), (None, 2)])                                    # poz modeli yoksa bileğe bakılmaz
def test_yakindan_cizilecek_elin_bilegi_gorunur(monkeypatch, bilekler, sayilan):
    torch = pytest.importorskip("torch")
    from types import SimpleNamespace

    from PIL import Image

    eller = [[300.0, 400.0, 360.0, 460.0], [100.0, 400.0, 150.0, 450.0], [500.0, 1100.0, 540.0, 1140.0]]           # sonuncusu kimsenin kutusunda değil

    class Isle:
        tokenizer = SimpleNamespace(encode=lambda x, add_special_tokens: [0])

        def __call__(self, **_):
            return type("Girdi", (dict,), {"input_ids": None, "to": lambda self, _: self})()

        def post_process_grounded_object_detection(self, *_, **__):
            return [{"scores": torch.tensor([0.5] * 3 + [0.9]), "boxes": torch.tensor([*eller, [0.0, 0.0, 400.0, 1000.0]]), "text_labels": ["a human hand"] * 3 + ["a person"]}]
    monkeypatch.setattr(d, "_modeller", lambda c: (Isle(), None, Isle(), lambda **_: None))
    monkeypatch.setattr(d, "bilek_yukle", lambda c: bilekler and (lambda g, kisiler: [(bilekler, [])]))
    assert d.denetci_yukle("cpu").eller(Image.new("RGB", (704, 1280))) == eller[:sayilan]


def test_bilekler_karedeki_yerine_doner(monkeypatch):
    torch = pytest.importorskip("torch")
    from types import SimpleNamespace

    from PIL import Image

    def model(pixel_values, dataset_index):
        """Bilek, karedeki beyaz lekenin olduğu yerdir; ikincisi hiçbir yerde görünmez."""
        assert pixel_values.shape[1:] == (3, 256, 192) and len(dataset_index) == len(pixel_values)
        isi = torch.zeros(len(pixel_values), 17, 64, 48)
        isi[:, [9, 16]] = torch.nn.functional.avg_pool2d(pixel_values.mean(1, keepdim=True), 4).clamp(min=0) / 3
        isi[:, 5] = 9                   # omuz: yalnız bilekler ve ayak bilekleri okunmalı
        return SimpleNamespace(heatmaps=isi)

    model.to, model.eval = lambda c: model, lambda: model
    monkeypatch.setitem(sys.modules, "transformers", SimpleNamespace(VitPoseForPoseEstimation=SimpleNamespace(from_pretrained=lambda *_, **__: model)))
    kare = Image.new("RGB", (704, 1280))
    kare.paste((200, 200, 200), (90, 600, 120, 630))            # daha sönük: ikinci kişinin geniş kırpığına da giriyor
    kare.paste((255, 255, 255), (600, 400, 630, 430))
    olcumler = d.bilek_yukle("cpu")(kare, [[50, 300, 300, 1100], [450, 200, 700, 1270]])       # ikinci kişi karenin kenarına taşıyor
    assert len(olcumler) == 2
    for (sol, gizli, sag, _), ayaklar in olcumler:
        assert ayaklar[1] == sol and ayaklar[3] == sag and ayaklar[0][2] == 0
        assert sol[:2] == pytest.approx((105, 615), abs=16) and sag[:2] == pytest.approx((615, 415), abs=16) and sol[2] > 0.3 and gizli[2] == 0


def test_hayvan_varken_patiler_ayri_aranir(monkeypatch):
    """Adamın kucağındaki yavrunun sarkan patisi sahipsiz el sanıldı; kediyi seven kadının üçüncü eli hiç sayılmadı (197. deneme). Maymunun eli insanınkine benzer."""
    for ozel, bilekten in (("He walks along the pier.", True), ("He walks along the pier, a dog trotting beside him.", d.PATILI), ("He ducks under the beam.", True),
                           ("He walks along the pier, a monkey running beside him.", False)):
        assert _turler(f"{ADAM}. {DUNYA}.", ozel)["el"] == (2, bilekten), ozel
    assert _turler(f"{ADAM}. {DUNYA}.", "He lifts the puppy out of the boat.", KOPEK)["el"] == (2, d.PATILI)
    assert _turler(f"{ADAM}. {DUNYA}.", "He walks beside the baboon.", "the baboon, a large brown baboon with a grey mane.").get("el") is None


def test_poz_modeli_yoksa_bilek_olculmez(monkeypatch):
    monkeypatch.setitem(sys.modules, "transformers", None)
    assert d.bilek_yukle("cpu") is None


def test_denetci_dogru_cevabin_olasiligini_verir(monkeypatch):
    torch = pytest.importorskip("torch")
    from types import SimpleNamespace

    from PIL import Image

    class Girdi(dict):
        input_ids = None

        def to(self, _):
            return self

    class Isle:
        tokenizer = SimpleNamespace(encode=lambda x, add_special_tokens: [1 if "es" in x else 0])

        def __call__(self, text="", **_):
            sorulan.append(text)
            return Girdi()

        def apply_chat_template(self, mesaj, **_):
            assert mesaj[0]["content"][0]["image"].size == (528, 960)
            return Girdi()

        def post_process_grounded_object_detection(self, *_, **b):
            assert b["target_sizes"] == [(1280, 704)]
            return [{"scores": torch.tensor([0.5, 0.5, 0.5]), "boxes": torch.tensor([[x, 0.0, x + 40, 40] for x in (0, 100, 200)]),
                     "text_labels": ["a human hand"] * 3}]

    sorulan = []
    evet_diyen = lambda **_: SimpleNamespace(logits=torch.tensor([[[0.0, 1.0]]]))  # noqa: E731
    monkeypatch.setattr(d, "_modeller", lambda c: (Isle(), evet_diyen, Isle(), lambda **_: None))
    p = d.denetci_yukle("cpu")(Image.new("RGB", (704, 1280)), [("eylem", "a", True), ("kol", "b", False), ("el", 2, True), ("el", 4, True),
                                                                      ("ayak", 2, True), ("el", 2, d.PATILI)])
    assert p == pytest.approx([0.731, 0.269, 0.0, 1.0, 1.0, 0.0], abs=1e-3)
    assert sorulan[-1] == d.PATILI_METIN and d.PATILI_METIN not in sorulan[:-1]


def _ciz(monkeypatch, denet, sahneler, tmp_path, deneme=4, puan=0.7, istek=None, son_kare=False, degisim=0.3):
    from PIL import Image

    tohumlar = []
    monkeypatch.setattr(k, "rengi_koru", lambda yeni, eski: yeni)
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: list(p))
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [puan] * len(a))
    monkeypatch.setattr(k, "degisen", lambda ilk, son: degisim)

    def ciz(pipe, kod, w, h, tohum, cihaz, ref=None):
        g = Image.new("RGB", (8, 8))
        g.info["tohum"] = tohum
        tohumlar.append(tohum)
        if istek is not None:
            istek.append((kod, [r.info["tohum"] for r in ref or []]))
        return g
    monkeypatch.setattr(k, "ciz", ciz)
    return k.kareleri_uret(sahneler, 8, 8, 7, deneme, str(tmp_path), "cpu", denetci=denet and (lambda c: denet), son_kare=son_kare), tohumlar


SAHNELER = [f"{ADAM}. {DUNYA}. {x}. Epic film look." for x in ("He runs", "He falls")]


def test_yanan_fenerli_ana_gorsel_ve_kare_yeniden_cizilir(tmp_path, monkeypatch):
    from otonom_netlik import cizilir

    film = cizilir(" ||| ".join(f"{ADAM}. Interior of a stone forge with a single brass lantern hanging unlit on its hook. {x}. Epic film look."
                                for x in ("He runs", "He falls", "Close-up of the hot coals"))).split(" ||| ")
    soran = {}

    def denet(g, q):
        soran.setdefault(g.info["tohum"], []).extend(q)
        return [0.05 if x[0] == "sonuk" and g.info["tohum"] == 107 else 0.9 for x in q]                # ikinci sahnede fener yanıyor
    _, tohumlar = _ciz(monkeypatch, denet, film, tmp_path)
    lamba = ("sonuk", d.LAMBA.format("lantern"), False)
    assert lamba in soran[7] and lamba in soran[107] and 108 in tohumlar and 109 not in tohumlar
    assert not any(lamba in q for t, q in soran.items() if t >= 207)                                    # ayrıntı planında fener kadrajda değildir


def test_acilan_kutu_kapali_cizilirse_kare_yeniden_cizilir(tmp_path, monkeypatch):
    from otonom_acik import acik_hafizasi

    film = acik_hafizasi(" ||| ".join(f"{ADAM}. {DUNYA}. Key object: the music box, a small closed walnut music box. {x}. Epic film look."
                                      for x in ("He opens the music box", "He listens to the music box")))[0].split(" ||| ")
    acik, soran = ("acik", "Is the box in this image open?", True), {}

    def denet(g, q):
        soran.setdefault(g.info["tohum"], []).extend(q)
        return [0.05 if x == acik and g.info["tohum"] == 107 else 0.9 for x in q]                          # ikinci sahnede kutu kapalı
    _, tohumlar = _ciz(monkeypatch, denet, film, tmp_path)
    assert acik in soran[107] and 108 in tohumlar and 109 not in tohumlar
    assert acik not in soran[7]


def test_metne_uymayan_kare_yeniden_cizilir_en_iyisi_secilir(tmp_path, monkeypatch):
    notlar = {7: 0.9, 107: 0.1, 108: 0.2, 109: 0.8, 8: 0.9}                              # ikinci sahne üçüncü denemede tutuyor
    s, tohumlar = _ciz(monkeypatch, lambda g, q: [notlar[g.info["tohum"]]] * len(q), SAHNELER, tmp_path)
    assert tohumlar == [7, 7, 107, 108, 109] and s["uyum"] == [0.9, 0.8]
    notlar = {7: 0.9, 107: 0.1, 108: 0.3, 109: 0.2, 110: 0.0}                            # hiçbiri tutmadı: notu en yüksek olan
    s, tohumlar = _ciz(monkeypatch, lambda g, q: [notlar[g.info["tohum"]]] * len(q), SAHNELER, tmp_path)
    assert tohumlar == [7, 7, 107, 108, 109, 110] and s["uyum"] == [0.9, 0.3]


def test_fazladan_kisili_kare_yalniz_isi_eksik_karenin_onune_gecmez(tmp_path, monkeypatch):
    """15:00 videosu (edlce93w, 2 Ocak): iki köpekli kare 0,84 notla, yalnız işi eksik olan 0,81'lik kareyi geçip videoya girdi."""
    film = [f"{SAHNELER[0]} He climbs the stone stairs.", f"{SAHNELER[1]} He opens the iron gate."]
    bozuk = {107: {"kisi": 0.1}, 108: {"eylem": 0.0, "nesne": 0.0}, 109: {"kisi": 0.1}, 110: {"kisi": 0.1}}
    s, _ = _ciz(monkeypatch, lambda g, q: [bozuk.get(g.info["tohum"], {}).get(t, 0.9) for t, *_ in q], film, tmp_path)
    assert s["gecmeyen"][1] == "eylem"
    s, _ = _ciz(monkeypatch, lambda g, q: [0.1 if t == "kisi" and g.info["tohum"] > 100 else 0.9 for t, *_ in q], film, tmp_path)
    assert s["gecmeyen"][1] == "kisi" and 0.5 < s["uyum"][1] < 0.9          # hepsi öyleyse yine notu en yüksek olan


def test_hicbir_denemede_gecmeyen_sahnenin_kusuru_nota_yazilir(tmp_path, monkeypatch):
    def denet(bozuk):
        return lambda g, q: [0.0 if t == bozuk.get(g.info["tohum"]) else 0.9 for t, *_ in q]
    el = dict.fromkeys((107, 108, 109, 110), "el")
    s, _ = _ciz(monkeypatch, denet(el), SAHNELER, tmp_path)
    assert s["gecmeyen"] == ["", "el"] and s["ana_gecmeyen"] == ""
    s, _ = _ciz(monkeypatch, denet({**el, 110: ""}), SAHNELER, tmp_path)                  # son denemede düzeldi: kusur yok
    assert s["gecmeyen"] == ["", ""]
    s, _ = _ciz(monkeypatch, denet(dict.fromkeys((7, 8, 9, 10), "kisi")), SAHNELER, tmp_path)
    assert s["ana_gecmeyen"] == "kisi"
    assert _ciz(monkeypatch, denet({}), SAHNELER, tmp_path, puan=0.05)[0]["gecmeyen"] == ["benzerlik"] * 2
    assert _ciz(monkeypatch, None, SAHNELER, tmp_path)[0]["gecmeyen"] == ["", ""]
    monkeypatch.setattr(k, "renk_orani", lambda yeni, eski: 3.0 if yeni.info["tohum"] > 100 else 1.0)
    assert _ciz(monkeypatch, denet({}), SAHNELER, tmp_path)[0]["gecmeyen"] == ["", "renk"]


@pytest.mark.parametrize("cizim, not_", [
    ({"gecmeyen": ["", "kisi", "", "", "el"], "ana_gecmeyen": ""}, "denetçinin geçiremediği: 2. sahne kisi, 5. sahne el"),
    ({"gecmeyen": ["", "renk"], "ana_gecmeyen": "yas"}, "denetçinin geçiremediği: ana görsel yas, 2. sahne renk"),
    ({"gecmeyen": ["", ""], "ana_gecmeyen": ""}, ""), ({}, "")])
def test_botun_okudugu_kusur_satiri(tmp_path, cizim, not_):
    def calistir(cmd, zaman, ortam):
        if "otonom_kareler.py" in cmd[1]:
            Path(cmd[cmd.index("--sonuc") + 1]).write_text(json.dumps({"kareler": ["x", "y"], "benzerlik": [0.8, 0.7], **cizim}))
        return 0, "ok"
    notlar = []
    assert u.sahne_kareleri("a ||| b", True, 1, str(tmp_path), calistir, notlar)
    assert [n for n in notlar if "geçiremediği" in n] == [not_] * bool(not_)


def test_kusurlu_karenin_once_yalniz_kusuru_duzeltilir(tmp_path, monkeypatch):
    # İkinci sahne üç elli çıkıyor: sıradaki deneme o kareye bakıp eli siler, olmazsa baştan çizer, o da kusurluysa yine düzeltir
    def denet(g, q):
        return [0.0 if t == "el" and g.info["tohum"] in (107, 108, 109) else 0.9 for t, *_ in q]
    istek = []
    s, tohumlar = _ciz(monkeypatch, denet, SAHNELER, tmp_path, istek=istek)
    assert tohumlar == [7, 7, 107, 108, 109, 110] and s["uyum"] == [0.9, 0.9]
    (cizim, ref), (duzelt, bakilan), (yeni, ref2), (duzelt2, bakilan2) = istek[2:]
    assert cizim == yeni and ref == ref2 == [7] and duzelt == duzelt2 and bakilan == bakilan2 == [107]
    assert duzelt.startswith("The man has exactly two arms and two hands. Remove the extra hand") and "same face" in duzelt
    # Ana görselde de aynı; denetçi yoksa düzeltme metni kodlanmaz
    istek = []
    _ciz(monkeypatch, lambda g, q: [0.0 if len(istek) == 1 and t == "kisi" else 0.9 for t, *_ in q], SAHNELER, tmp_path, istek=istek)
    assert istek[1][0].startswith("The man is the only person in the image.") and istek[1][1] == [7]
    kodlanan = []
    ciz = _ciz(monkeypatch, None, SAHNELER, tmp_path)[0]
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: kodlanan.extend(p) or list(p))
    assert k.kareleri_uret(SAHNELER, 8, 8, 7, 4, str(tmp_path), "cpu")["kareler"] == ciz["kareler"] and len(kodlanan) == 3


def test_rengi_patlayan_kare_elenir(tmp_path, monkeypatch, capsys):
    """Dördüncü denemede düzeltilen karenin kayaları yeşile, gölgesi mora döndü ve notu yüksek diye seçildi (25 Aralık, ilk gerçek üretim)."""
    def denet(g, q):
        return [0.0 if t == "el" and g.info["tohum"] == 107 else 0.9 for t, *_ in q]
    monkeypatch.setattr(k, "renk_orani", lambda yeni, eski: 3.1 if yeni.info["tohum"] == 108 else 1.0)
    s, tohumlar = _ciz(monkeypatch, denet, SAHNELER, tmp_path)
    assert tohumlar == [7, 7, 107, 108, 109] and s["uyum"] == [0.9, 0.9]
    iz = capsys.readouterr().out
    assert re.search(r"Sahne 2, 1\. deneme: benzerlik 0\.70, ana kareye göre renk 1\.00, not 0\.\d\d, kusur: el\n", iz)
    assert "Sahne 2, 2. deneme (düzeltme, renk 3.10 kat): benzerlik 0.70, ana kareye göre renk 3.10, elendi" in iz


def test_butun_denemelerin_rengi_yayilirsa_metne_uyan_secilir(tmp_path, monkeypatch):
    """Havai fişekli sahnede renk gerçekten yayılır: kare benzerliğe göre değil, denetçinin notuna göre seçilir ve düzeltmeye kaynak olmaz."""
    notlar = {107: 0.6, 108: 0.9, 109: 0.7, 110: 0.5}
    monkeypatch.setattr(k, "renk_orani", lambda yeni, eski: 3.0 if yeni.info["tohum"] in notlar else 1.0)
    s, tohumlar = _ciz(monkeypatch, lambda g, q: [notlar.get(g.info["tohum"], 0.9)] * len(q), SAHNELER, tmp_path)
    assert tohumlar == [7, 7, 107, 108, 109, 110] and s["uyum"] == [0.9, 0.9]
    notlar.pop(110)                                  # rengi yerinde olan tek kare, notu düşük de olsa öne geçer
    s, _ = _ciz(monkeypatch, lambda g, q: [{**notlar, 110: 0.55}.get(g.info["tohum"], 0.9)] * len(q), SAHNELER, tmp_path)
    assert s["uyum"] == [0.9, 0.55]


def test_renk_orani_patlamayi_gun_batimindan_ayirir():
    np = pytest.importorskip("numpy")
    from PIL import Image

    gri = np.random.default_rng(5).normal(90, 25, (160, 88, 1)).clip(20, 200) + np.random.default_rng(6).normal(0, 9, (160, 88, 3))

    def g(a):
        return Image.fromarray(a.clip(0, 255).round().astype(np.uint8))
    batim, patlak, fener = gri * (1.35, 0.95, 0.45), gri.copy(), gri.copy()
    patlak[:, ::2] += (120, 60, -90)
    patlak[:, 1::2] += (-80, 90, 110)
    patlak = np.repeat(np.repeat(patlak[::8, ::8], 8, 0), 8, 1) + np.tile(np.repeat([[-90, 0, 90], [90, 60, -90]], 40, 0), (2, 1))[:160, None]
    fener[:24, :20] = (250, 200, 80)             # köşede yanan fener
    assert k.renk_orani(g(batim), g(gri)) < k.RENK_ONARIM and k.renk_orani(g(fener), g(gri)) < k.RENK_ONARIM
    assert k.renk_orani(g(patlak), g(gri)) > k.RENK_KABUL


def test_duzeltilen_karenin_rengi_kaynagina_doner():
    np = pytest.importorskip("numpy")
    from PIL import Image

    eski = np.random.default_rng(3).integers(30, 200, (80, 44, 3)).astype(np.float32)
    yeni = eski * 1.04 + (9, 8, -5)             # kare bütünüyle açılıp sararmış
    yeni[:30, :30] = (250, 220, 90)             # sandıktan yeni çıkan altın ışık
    def g(a):
        return Image.fromarray(a.clip(0, 255).round().astype(np.uint8))
    s = np.asarray(k.rengi_koru(g(yeni), g(eski)), np.float32)
    assert np.abs(s[30:] - eski[30:]).max() <= 3 and np.abs(yeni[30:] - eski[30:]).mean() > 6
    assert s[:30, :30].mean(axis=(0, 1))[0] > 220       # yeni ışık yerinde durur
    duz = Image.new("RGB", (352, 640), (90, 90, 90))
    assert k.rengi_koru(duz, duz).getpixel((5, 5)) == (90, 90, 90)


def test_onarim_metinleri():
    bas = f"{ADAM}. {DUNYA}."
    eylem, *_ = d.sahne_sorulari(bas, 'He runs past a sign that says "stop".')
    assert d.onarim_metni(bas, eylem).startswith("Change the image so that it shows this: He runs past a sign that says 'stop'. Keep everything")
    assert d.onarim_metni(bas, ("el", 4, True), COBAN).startswith("Each person has exactly two arms")
    assert d.onarim_metni(bas, ("ayak", 2, True)).startswith("The man has exactly two legs and two feet. Remove the extra foot and the extra leg.")
    assert d.onarim_metni(bas, ("kisi", d.KAC_KISI[2], True), COBAN).startswith(
        "The man and the boy both stay exactly where they are. Erase only the third person.")
    assert d.onarim_metni("Two brothers in pajamas. An attic.", ("kisi", d.KAC_KISI[2], True)).startswith("The two brothers both stay")
    kol = next(q for q in d.sahne_sorulari(bas, "He carries the brown puppy.", KOPEK) if q[0] == "kol")
    assert d.onarim_metni(bas, kol, KOPEK).startswith("The man holds the brown puppy with both arms")
    assert "the same man and the same puppy" in d.onarim_metni(bas, kol, KOPEK)
    robot = "A small copper robot with one glowing amber eye. A workshop."
    assert "one single large glowing amber eye in the middle of its face" in d.onarim_metni(robot, d.ana_sorulari(robot)[0])
    # İki kişinin de adı "man": hangisi giydirilecek belli değil, kare baştan çizilir. Kare çizimi burada istisnayla düşüyordu
    oteki = "the man, a tall stranger in his forties with black hair, wearing a long black coat."
    gorunum = [q for q in d.sahne_sorulari(bas, "He runs up the wet steps.", oteki) if q[0] == "gorunum"]
    assert len(gorunum) > 2 and not any(d.onarim_metni(bas, q, oteki) for q in gorunum)
    soru = [("eylem", "a", True), ("kol", "b", False), ("el", 2, True)]
    assert d.kusur([0.4, 0.8, 0.0], soru) == 2 and d.kusur([0.4, 0.8, 1.0], soru) == 0 and d.kusur([0.9, 0.8, 1.0], soru) is None


@pytest.mark.parametrize("olay,sorulan", [
    ("He runs across the pier. Wide shot.", ["Is the fisherman wearing a navy coat?"]), ("He runs across the pier, tiny in the vast storm. Extreme wide shot.", []),
    ("He lies face down on the sand. Medium shot.", []), ("He leaps, his back to the camera. Full-body shot.", []), ("He lowers his visor. Medium shot.", ["Is the fisherman wearing a navy coat?"]),
    ("He freezes in pitch-black darkness. Medium shot.", []), ("He crawls through the mud, only his eyes visible. Close-up.", [])])
def test_gorunmeyen_ya_da_kucuk_kalan_kisinin_gorunusu_sorulmaz(olay, sorulan):
    """Doğru kare elenip boşuna yeniden çizilmesin: sakal geniş planda birkaç pikseldir, sırtı dönük kişide hiç yoktur."""
    bas = "An old fisherman with a short grey beard. He wears a navy wool coat, a red knitted cap and gold glasses. A windswept harbor at dusk."
    assert [s for t, s, _ in d.sahne_sorulari(bas, olay) if t == "gorunum"] == sorulan


def test_maske_ve_migfer_yalniz_basi_orter_giysi_yine_sorulur():
    """Dalgıcın iki sahnesinde, astronotun bir sahnesinde "mask" ve "helmet" geçince hiçbir görünüm sorusu kalmıyordu."""
    dalgic = "A deep-sea diver in his forties with a grey-flecked beard, wearing a black wetsuit with yellow stripes, a clear diving mask. A sunken ship."
    soru = lambda olay: [s for t, s, _ in d.sahne_sorulari(dalgic, olay) if t == "gorunum"]       # noqa: E731
    assert soru("Bubbles rise from his mask. Medium shot.") == ["Is the man wearing a black wetsuit?"]
    assert soru("The diver turns his mask toward the light, his back to the camera. Medium shot.") == []
    assert len(soru("The diver looks up. Medium shot.")) == 2


@pytest.mark.parametrize("tarif,sorulan", [
    ("A boy with a striped red and white shirt.", "Is the boy wearing a striped shirt?"), ("A man in a black and white checkered coat.", "Is the man wearing a checkered coat?"),
    ("A knight in polished bronze armor.", "Is the knight wearing bronze armor?"), ("A woman in a navy coat and white scarf.", "Is the woman wearing a navy coat?")])
def test_iki_renkli_giyside_tek_renk_sorulmaz(tarif, sorulan):
    assert sorulan in [s for _, s, _ in d.ana_sorulari(f"{tarif} A windswept harbor at dusk.")]
    assert "red" not in str(d.ana_sorulari("A knight in a red and gold tunic. A windswept harbor at dusk."))


def test_ana_gorsel_de_denetlenir(tmp_path, monkeypatch):
    # Ana görselde iki kişi çıkarsa ikinci kişi bütün sahnelere kopyalanırdı
    ilk = []
    s, tohumlar = _ciz(monkeypatch, lambda g, q: [0.1 if g.info["tohum"] == 7 and not ilk.append(1) and len(ilk) == 1 else 0.9] * len(q),
                       SAHNELER, tmp_path)
    assert tohumlar == [7, 8, 7, 107] and s["uyum"] == [0.9, 0.9]


def test_denetci_yoksa_ya_da_duserse_is_surer(tmp_path, monkeypatch):
    s, tohumlar = _ciz(monkeypatch, None, SAHNELER, tmp_path)
    assert tohumlar == [7, 7, 107] and s["uyum"] == [None, None]
    cagri = []

    def dusen(g, q):
        cagri.append(1)
        raise RuntimeError("CUDA out of memory")
    s, tohumlar = _ciz(monkeypatch, dusen, SAHNELER, tmp_path)
    assert tohumlar == [7, 7, 107] and s["uyum"] == [None, None] and len(cagri) == 1 and s["denetim_dustu"]


def test_son_kare_metinleri_ayni_cekimin_devamidir():
    bas = f"{ADAM}. {DUNYA}."
    kopek = "the brown puppy, a small brown puppy with floppy ears."
    olay = ("Soaked, he carries the brown puppy up the stone steps. A tired smile loosens his jaw. Behind him the rowboat rocks. "
            "Waist-up medium shot, 50mm lens, steady push-in following him up.")
    m, duzelt = d.son_kare_metinleri(bas, olay, "Epic film look.", kopek)
    assert "The same man and the same puppy with the same face" in m and "Soaked, he carries" in m and "A tired smile" in m
    assert "rowboat rocks" not in m and "50mm" not in m and DUNYA not in m and m.endswith("Epic film look.")
    assert "the man is exactly as large in the frame as in the reference image" in m
    # Boş tarlaya ev çizdiren ve yatay kareyi ikiye bölen sözler
    assert not any(x in m for x in ("building", "door", "object", "close-up"))
    ikizler = d.son_kare_metinleri(f"Two twins in red coats. {DUNYA}.", "They lift their heads. Waist-up medium shot.", "")
    assert "the twins are exactly as large" in ikizler[0]
    assert d.son_kare_metinleri("", olay, "") == d.son_kare_metinleri(bas, "Wide shot, 24mm lens.", "") == []
    # İkinci deneme ilk karede yalnız duruşu değiştirir
    assert duzelt.startswith("A moment later in the same shot: Soaked, he carries") and "reference" not in duzelt and "rowboat rocks" not in duzelt
    assert "Keep everything else exactly the same: the same man and the same puppy with the same face" in duzelt and duzelt.endswith("Epic film look.")


def test_son_kare_yalniz_duran_eylemde_cizilir():
    bas = f"{ADAM}. {DUNYA}."
    for x in ("He sprints toward the camera.", "Waist-deep in the water, he wades heavily through the waves.", "He rides his horse.", "She rows her boat.",
              "He looks back, running for his life.", "Running hard, he looks back.", "He grips the rail. The boat sways.", "He keeps walking.",
              "He is still running.", "He climbs the ladder.", "He chases the thief.", "He pulls the rope hand over hand.", "The eagle glides over the valley.",
              "He opens the door and steps inside.", "He holds the reins as the horse gallops.", "With his head down he runs home.",
              "He lifts his head. A smile softens his face. He jumps over the wall.", "He zorbs the hill.",
              "He turns the corner.", "He turns into the alley.", "He picks up speed.", "He draws closer to the camera.", "The man heads home.",
              "He lifts his knees high with every stride.", "He places one foot after another on the ice.", "He carries the box across the bridge."):
        assert d.son_kare_metinleri(bas, f"{x} Waist-up medium shot.", "Epic film look.") == [], x
    for x in ("Soaked, he carries the brown puppy up the stone steps, both of his arms wrapped around it. A small tired smile loosens his jaw. The puppy "
              "shakes its wet head. Behind him the blue rowboat rocks.",
              "The man sits on the dirt path and lifts his nose toward a tiny glowing firefly hovering in front of his face. His ears rise, his mouth "
              "opens into a soft smile.", "He holds the dog close and closes his eyes.", "He lowers the letter, tears on his cheeks.",
              "He is slowly opening the old box.", "He looks past rows of shelves.", "Sobbing, he hugs the puppy.", "He leans over the map and traces a line.",
              "He turns his head toward the sea.", "He looks across the valley, his mouth open.", "He lifts his head to the sky."):
        assert d.son_kare_metinleri(bas, f"{x} Waist-up medium shot.", "Epic film look."), x


YAKINLAR = [f"{ADAM}. {DUNYA}. {x}. Epic film look." for x in ("He lifts the lamp. Waist-up medium shot", "He lowers his head. Close-up of his face")]


def test_son_kare_yalniz_ilk_kareye_bakarak_cizilir(tmp_path, monkeypatch):
    istek = []
    s, tohumlar = _ciz(monkeypatch, None, YAKINLAR, tmp_path, istek=istek, son_kare=True)
    assert tohumlar == [7, 7, 57, 107, 157]
    # Ana görsel verilmez: kamerayı oradaki yere çekiyor, klipte bina kayıyordu
    assert [ref for m, ref in istek if "The same shot a few seconds later" in m] == [[7], [107]]
    assert [Path(y).name for y in s["sonlar"]] == ["sahne_00_son.png", "sahne_01_son.png"] and all(Path(y).is_file() for y in s["sonlar"])
    # Akan şey son karedeki şekline bağlanır, deniz donar: o sahnede çizilmez. Ateş böceği ve buğday akmaz
    for yer, var in (("Rough gray sea behind the pier", False), ("Rain runs down the window", False), ("A campfire burns in the clearing", False), ("The path follows the riverbank", False),
                     ("A glowing firefly hovers over the wheat field", True), ("A yellow raincoat and a snow-white scarf hang on the wall", True)):
        s, _ = _ciz(monkeypatch, None, [x.replace(DUNYA, f"{DUNYA}. {yer}") for x in YAKINLAR], tmp_path, son_kare=True)
        assert [bool(y) for y in s["sonlar"]] == [var, var], yer
    # Tarzın kendi cümlesindeki sis sahnede akan bir şey değildir
    sisli = [x.replace("Epic film look.", "Stylized 3D animated feature look, soft volumetric fog.") for x in YAKINLAR]
    assert all(_ciz(monkeypatch, None, sisli, tmp_path, son_kare=True)[0]["sonlar"])
    # İstenmezse çizilmez, metni de kodlanmaz
    istek = []
    s, tohumlar = _ciz(monkeypatch, None, YAKINLAR, tmp_path, istek=istek)
    assert tohumlar == [7, 7, 107] and s["sonlar"] == [None, None]


def test_tutmayan_son_kare_verilmez(tmp_path, monkeypatch):
    # İkinci sahnenin son karesi iki denemede de kusurlu: o sahne yalnız ilk kareyle çizilir, düzeltme metinleri yerini şaşırmaz
    def denet(g, q):
        return [0.0 if g.info["tohum"] in (107, 157, 158) and t == "kisi" else 0.9 for t, *_ in q]
    istek = []
    s, tohumlar = _ciz(monkeypatch, denet, YAKINLAR, tmp_path, istek=istek, son_kare=True)
    assert tohumlar == [7, 7, 57, 107, 108, 157, 158] and s["sonlar"][0] and s["sonlar"][1] is None
    assert istek[4][0].startswith("The man is the only person in the image.") and istek[4][1] == [107]
    # Son kare, düzeltilmiş ilk kareye bakar; ikinci deneme yalnız duruşu değiştirir
    assert istek[5][1] == istek[6][1] == [108] and istek[6][0].startswith("A moment later in the same shot:")
    # Kamerası geri çekilen ya da ikiye bölünen son kare verilmez; ilk karelere bu sorulmaz
    sorulan = []
    s, _ = _ciz(monkeypatch, lambda g, q: [0.0 if t == "kayma" else 0.9 for t, *_ in q if not sorulan.append((g.info["tohum"], t))], YAKINLAR, tmp_path,
                son_kare=True)
    assert s["sonlar"] == [None, None] and {n for n, t in sorulan if t == "kayma"} == {57, 58, 157, 158}
    # Binası ilk kareyle aynı yerde durmayan son kare verilmez
    monkeypatch.setattr(k, "yerinde", lambda ilk, son: 0.9 if son.info["tohum"] in (58, 157) else 0.4)
    s, tohumlar = _ciz(monkeypatch, None, YAKINLAR, tmp_path, son_kare=True)
    assert tohumlar == [7, 7, 57, 58, 107, 157] and all(s["sonlar"])
    monkeypatch.undo()
    # İlk karenin kopyası klibi dondurur. Eşyası çok olan yerde bütün kare benzer çıkar, kopya olduğu yalnız kişiden anlaşılır
    assert _ciz(monkeypatch, None, YAKINLAR, tmp_path, puan=0.98, son_kare=True, degisim=0.04)[0]["sonlar"] == [None, None]
    assert all(_ciz(monkeypatch, None, YAKINLAR, tmp_path, puan=0.98, son_kare=True, degisim=0.11)[0]["sonlar"])
    assert _ciz(monkeypatch, None, YAKINLAR, tmp_path, puan=0.5, son_kare=True)[0]["sonlar"] == [None, None]


def test_son_karesi_olmayan_sahneler(tmp_path, monkeypatch):
    """Geniş planda, ayrıntı planında ve kalabalıkta çizilmez; yeni yerde ana görsele bakılmaz, orası başka bir yerdir."""
    ozel = ["He runs. Wide shot", "Macro insert shot of the brass key turning in the lock",
            "Inside a dark cellar with stone walls. He holds the ladder. Waist-up medium shot",
            "Hundreds of soldiers wait behind him as he looks up. Waist-up medium shot", "He turns his head. Close-up of his face"]
    istek = []
    s, _ = _ciz(monkeypatch, None, [f"{ADAM}. {'' if x.startswith('Inside') else DUNYA + '. '}{x}. Epic film look." for x in ozel], tmp_path,
                deneme=1, istek=istek, son_kare=True)
    assert [bool(y) for y in s["sonlar"]] == [False, False, True, False, True]


def test_arka_plan_ayni_pikselde_mi():
    """Balıkçı klibinde depo son karede başka yerdeydi, klip boyunca oraya kaydı."""
    import numpy as np
    from PIL import Image, ImageDraw

    tugla = np.random.default_rng(3).integers(0, 255, (60, 20), np.uint8)

    def kare(bina, kisi=0, parlak=0):
        g = Image.new("RGB", (480, 864), (190, 200, 205))
        duvar = Image.fromarray(tugla).resize((160, 480), Image.NEAREST).convert("RGB")
        g.paste(duvar, (bina, 0))
        ImageDraw.Draw(g).ellipse((180 + kisi, 330, 300 + kisi, 800), fill=(200, 150, 20))
        return g.point(lambda v: min(255, v + parlak))
    assert k.yerinde(kare(330), kare(330, kisi=40, parlak=12)) == 1.0           # kişi kımıldar, ışık açılır, bina durur
    assert k.yerinde(kare(330), kare(310)) < k.YER_KABUL > k.yerinde(kare(330), kare(470))
    # İlk karede olmayan bina yandan girdi: yerinde duran bina onu gizleyemez
    iki = kare(330)
    iki.paste(kare(330).crop((330, 0, 420, 300)), (0, 0))
    assert k.yerinde(kare(330), iki) == 0.0 == k.yerinde(kare(480), kare(400))
    duz = Image.new("RGB", (480, 864), (190, 200, 205))
    assert k.yerinde(duz, duz) == 1.0                                          # dokusuz arka planda kayacak bir şey yok
    assert k.degisen(duz, duz) == k.degisen(kare(330), kare(330, parlak=12)) == 0.0 < k.DEGISIM < k.degisen(kare(330), kare(330, kisi=40))


def test_masada_beliren_esya_gorulur():
    """Saat ustasının son karesinde masada ikinci bir saat vardı; kadrajın kenarına uzanan kendi kolu ise eşya değildir."""
    import numpy as np
    from PIL import Image, ImageDraw

    doku = Image.fromarray(np.random.default_rng(5).integers(60, 200, (36, 20), np.uint8)).resize((480, 864), Image.NEAREST).convert("RGB")

    def kare(*kutu):
        g = doku.copy()
        for yer in kutu:
            ImageDraw.Draw(g).ellipse(yer, fill=(235, 235, 240))
        return g
    assert k.yerinde(doku, kare((400, 560, 465, 610))) == 0.0
    assert k.yerinde(doku, kare((200, 540, 465, 610))) > k.YER_KABUL


def test_son_kare_ancak_istenince_acilir(tmp_path, monkeypatch):
    komutlar = []

    def calistir(cmd, zaman, ortam):
        if "otonom_kareler.py" in cmd[1]:
            komutlar.append(cmd)
            Path(cmd[cmd.index("--sonuc") + 1]).write_text(json.dumps({"kareler": ["x", "y"], "benzerlik": [0.8, 0.7], "sonlar": ["z", None]}))
        return 0, "ok"
    for deger, acik in ((None, False), ("0", False), ("1", True)):          # aynı klasör: ayar değişince kareler yeniden çizilir
        monkeypatch.delenv("MERT_SON_KARE", raising=False)
        if deger:
            monkeypatch.setenv("MERT_SON_KARE", deger)
        notlar = []
        assert u.sahne_kareleri("a ||| b", True, 1, str(tmp_path), calistir, notlar)
        assert ("--son-kare" in komutlar[-1]) == acik == ("1 sahnenin son karesi de çizildi" in notlar)
    assert len(komutlar) == 2


def test_model_yoksa_denetci_none(monkeypatch):
    monkeypatch.setattr(d, "_modeller", lambda c: (_ for _ in ()).throw(OSError("diskte yok")))
    assert d.denetci_yukle("cpu") is None


@pytest.mark.parametrize("rc", [0, 1])
def test_hat_denetciyi_kurar_kurulamazsa_kareler_yine_cizilir(tmp_path, rc):
    cagri, notlar, sureler = [], [], []

    def calistir(cmd, zaman, ortam):
        cagri.append(Path(cmd[1]).name)
        sureler.append(zaman)
        if "otonom_kareler.py" in cmd[1]:
            Path(cmd[cmd.index("--sonuc") + 1]).write_text(json.dumps({"kareler": ["x", "y"], "benzerlik": [0.8, 0.7], "uyum": [None, 0.91]}))
            return 0, "ok"
        return (rc if "denetci" in cmd[1] else 0), "ok"
    assert u.sahne_kareleri("a ||| b", True, 1, str(tmp_path), calistir, notlar)
    assert cagri == ["gorsel_kurulum.sh", "denetci_kurulum.sh", "gercek_kurulum.sh", "otonom_kareler.py"]
    assert sureler[-1] == 1200 + 2 * 150          # uzun hikâyede yeniden çizimler süre sınırına takılıp bütün kareleri düşürmesin
    assert "kareler metinle denetlendi (uyum 0.91-0.91)" in notlar and any("denetçisi kurulamadı" in n for n in notlar) == bool(rc)


def test_dusen_denetci_is_notunda_gorunur(tmp_path):
    for dustu in (False, True):
        notlar = []

        def calistir(cmd, zaman, ortam, dustu=dustu):
            if "otonom_kareler.py" in cmd[1]:
                sonuc = {"kareler": ["x", "y"], "benzerlik": [0.8, 0.7], "uyum": [None, None], "denetim_dustu": dustu}
                Path(cmd[cmd.index("--sonuc") + 1]).write_text(json.dumps(sonuc))
            return 0, "ok"
        assert u.sahne_kareleri("a ||| b", True, int(dustu), str(tmp_path), calistir, notlar)      # başka tohum: eski kareler kullanılmaz
        assert any("denetçisi çalışmadı" in n for n in notlar) == dustu


def test_kurulum_surumu_koddan_alir():
    m = (KOK / "video/runpod/denetci_kurulum.sh").read_text(encoding="utf-8")
    assert "d.MODEL_SURUM" in m and "d.EL_SURUM" in m and len(d.MODEL_SURUM) == len(d.EL_SURUM) == 40 and "clear" not in m
    assert "d.POZ_SURUM" in m and len(d.POZ_SURUM) == 40


@pytest.mark.parametrize("bos, eski, inmeyen, rc", [
    (30, False, "", 0), (20, False, "", 1),                 # ilk kurulum 10 GB indirir
    (20, True, "", 0), (2, True, "", 1),                    # büyük ağırlıklar diskteyken yalnız eklenen model iner
    (30, True, "vitpose", 0), (30, True, "Qwen", 1)])       # poz modeli inmezse denetim onsuz sürer
def test_kurulum_eklenen_model_yuzunden_denetimi_dusurmez(tmp_path, bos, eski, inmeyen, rc):
    ortam, hf, bin_ = tmp_path / "ortam", tmp_path / "hf", tmp_path / "bin"
    for y in (ortam / "bin", ortam / "lib/python3.11/site-packages/cv2", hf, bin_, tmp_path / "sahte"):
        y.mkdir(parents=True)
    for y, metin in ((ortam / "bin/python", f'exec "{sys.executable}" "$@"'), (bin_ / "df", f"echo baslik\necho disk 1 1 {bos * 1048576} 1% /")):
        y.write_text(f"#!/bin/sh\n{metin}\n")
        y.chmod(0o755)
    (tmp_path / "sahte/huggingface_hub.py").write_text(
        f"def snapshot_download(m, **_):\n    if {inmeyen!r} and {inmeyen!r} in m:\n        raise OSError(m)\n    print('indi', m)\n")
    if eski:
        (hf / ".denetci_hazir").write_text("v1 eski\n")
    kurulum = (KOK / "video/runpod/denetci_kurulum.sh").read_text(encoding="utf-8").replace('PYTHONPATH="$BURASI/.."', f'PYTHONPATH="{tmp_path}/sahte:$BURASI/.."')
    (tmp_path / "video/runpod").mkdir(parents=True)
    for y in (KOK / "video").glob("otonom_*.py"):
        (tmp_path / "video" / y.name).symlink_to(y)
    betik = tmp_path / "video/runpod/denetci_kurulum.sh"
    betik.write_text(kurulum)
    r = subprocess.run(["bash", str(betik)], capture_output=True, text=True, env={**os.environ, "GORSEL_ENV": str(ortam), "HF_HOME": str(hf), "PATH": f"{bin_}:{os.environ['PATH']}"})
    assert r.returncode == rc, r.stdout + r.stderr
    assert ("indi usyd-community" in r.stdout) == (rc == 0 and not inmeyen) and ("poz modeli inmedi" in r.stdout) == (inmeyen == "vitpose")
    assert ((hf / ".denetci_hazir").is_file() and "eski" not in (hf / ".denetci_hazir").read_text()) == (rc == 0)


@pytest.mark.parametrize("tarif, yas", [
    ("A man in his late 20s, athletic build, short messy dark hair", "younger than 35"), ("A 24-year-old nurse in a white coat", "younger than 35"),
    ("the younger brother, a teenage boy, pale face, wearing a sweater", "younger than 35"), ("A young woman with red hair", "younger than 35"),
    ("A man in his late 60s, lean and weathered, with silver stubble", "older than 50"), ("An elderly watchmaker with a white mustache", "older than 50"),
    ("An old lighthouse keeper man in a coat", "older than 50"), ("A man in a grey coat", ""),
    ("A young mother holding her baby son", ""), ("A young fox with ginger fur", ""), ("A 300-year-old oak tree", ""), ("Two young men in red coats", ""),
    ("A man in a coat from the 20s", "")])
def test_yas_sorusu(tarif, yas):
    """"In his late 20s" yazan dağcı ak sakallı ve kırk yaşında çizildi."""
    sorular = [s for t, s, _ in d.ana_sorulari(f"{tarif}. {DUNYA}.") if t == "yas"]
    assert sorular == ([d.YAS.format(yas)] if yas else [])
    assert not yas or d.onarim_metni(f"{tarif}. {DUNYA}.", ("yas", sorular[0], True)) == ""


def test_kusurlu_portre_bastan_cizilir(tmp_path, monkeypatch):
    """İkinci kişinin ve ana eşyanın kendi görseli bütün sahnelere referans olur: denetimsiz çizilince kusuru hepsine geçiyordu."""
    tohum, istek = zlib.crc32(COBAN.encode()), []
    sahneler = [f"{ADAM}. {DUNYA}. Second character: {COBAN} He waves at the shepherd boy. Epic film look." for _ in range(2)]
    denet = lambda g, q: [0.0 if g.info["tohum"] == tohum else 0.9] * len(q)  # noqa: E731
    s, tohumlar = _ciz(monkeypatch, denet, sahneler, tmp_path, istek=istek)
    assert tohumlar[:3] == [tohum, tohum + 1, 7] and all(tohum + 1 in r for _, r in istek[3:])
    _, tohumlar = _ciz(monkeypatch, None, sahneler, tmp_path)
    assert tohumlar[:2] == [tohum, 7]


@pytest.mark.parametrize("olay, soru", [
    ("The small fox kit halts mid-stride, chest heaving, its tiny paws trembling on the sun-baked mud.", "The small fox kit halts mid-stride."),
    ("The hatchling turtle pauses, its large dark eyes widening as it senses movement.", "The hatchling turtle pauses."),
    ("He runs up the steep stairs, soaked, legs driving, boots striking each step.", "He runs up the steep stairs, soaked."),
    ("The turtle struggles forward, its small body bumping into a hard surface.", ""), ("He climbs the steps, both of his arms wrapped around the lantern.", ""),
    ("He lifts the rope, his hands shaking, and ties the knot.", "He lifts the rope, and ties the knot."), ("She opens the door, her eyes fixed on the light.", "")])
def test_karede_gorunmeyen_is_sorulmaz(olay, soru):
    """Göğsün inip kalkması tek karede görünmez: doğru kare 0,27 alıp boşuna baştan çiziliyordu."""
    eylem = next(s for t, s, _ in d.sahne_sorulari(f"{ADAM}. {DUNYA}.", f"{olay} Wide shot.") if t == "eylem")
    assert eylem == d.EYLEM.format(soru or olay)


@pytest.mark.parametrize("tarif, yas", [
    ("A young Turkish baker in a white apron.", "younger than 35"), ("An old lighthouse keeper with a navy coat.", "older than 50"), ("A sixty-year-old fisherman with a grey beard.", "older than 50"),
    ("Selin, a 25-year-old woman with long black hair.", "younger than 35"), ("A boy in an old man's coat.", ""), ("A girl in the old sailor coat with brass buttons.", ""), 
    ("A woman in her 50s, once a young woman of great beauty.", ""), ("The old baker's daughter, a girl with red hair.", ""), ("A man in his fifties with a 25-year-old leather jacket.", "")])
def test_yas_kahramanin_kendi_adindan_okunur(tarif, yas):
    s = d._yas_sorulari(tarif)
    assert (yas in s[0][1]) if yas else not s


@pytest.mark.parametrize("tarif, var", [
    ("A street magician in his forties, slicked black hair.", True), ("A man with a furrowed brow in a grey coat.", True), ("A hunter in a brown fur hat.", False),
    ("A dancer with a red feather in her hair.", False), ("A young red fox with orange fur.", False), ("A small brass robot.", False), ("Two sisters with short hair.", False)])
def test_portrenin_basindaki_tuy_sorulur(tarif, var):
    """Sihirbazın portresinin başında tüyler vardı, yakın planlara da geçti: portreye yalnız saçı ve giysisi soruluyordu."""
    s = d.yan_portre_sorulari(f"{tarif} {DUNYA}.")
    assert s == ([("bas", d.PORTRE_BASI, False)] if var else []) and 1 - 0.41 < d.ESIK["bas"] < 1 - 0.01
    assert not var or d.onarim_metni(tarif, s[0]) == ""


@pytest.mark.parametrize("sac, soru", [
    ("slicked black hair", "black hair"), ("slicked-back dark brown hair", "dark brown hair"), ("neatly combed, short grey hair", "short grey hair"), ("short parted blond hair", "short blond hair"),
    ("long black hair", "long black hair"), ("short curly red hair", "short curly red hair")])
def test_sacin_taranisi_sorulmaz(sac, soru):
    """Geriye taranmış siyah saçlı doğru kareler "slicked black hair" sorusuna hayır aldı, boşuna baştan çizilirdi."""
    sorular = [s for _, s, _ in d.ana_sorulari(f"A street magician, slim, {sac} and a short black goatee. {DUNYA}.")]
    assert d.KIL.format("magician", soru) in sorular


@pytest.mark.parametrize("ikinci, olay, soru", [
    ("the stray dog, a large shaggy grey dog with one white paw.", "She hugs the stray dog. Waist-up medium shot.", "dog"),
    ("the brown puppy, a small wet puppy.", "She carries the brown puppy up the steps. Wide full-body shot.", "puppy"),
    ("the stray dog, a large shaggy grey dog.", "She hugs the stray dog while other dogs bark. Waist-up medium shot.", ""),
    ("the shepherd boy, a thin boy in a brown vest.", "She waves at the shepherd boy. Wide full-body shot.", ""), ("", "She runs. Wide full-body shot.", "")])
def test_yandaki_hayvan_ikilenince_sorulur(ikinci, olay, soru):
    """Kadının omzuna yaslanan köpeğin yanında ikinci bir köpek oturuyordu, denetçi yalnız kahramanın ikizini soruyordu."""
    ikizler = [s for t, s, _ in d.sahne_sorulari(f"A tall woman in a red coat. {DUNYA}.", olay, ikinci) if t == "ikiz"]
    assert ikizler == ([d.IKIZ.format(soru)] if soru else [])


@pytest.mark.parametrize("tarif, var", [
    ("A mountain postwoman in her thirties, sturdy, with green eyes.", True), ("A man in his 40s with a 25-year-old leather jacket.", True), ("A 35-year-old nurse in a white coat.", True),
    ("A man in his 30s, a photo of a young woman in his pocket.", True), ("A woman in her early 40s with short hair.", True), ("A man in his late thirties, weather-worn face.", False),
    ("A man in his forties, short grey hair.", False), ("Two women in their forties.", False), ("A cook in his fifties, round.", False)])
def test_otuzlu_kirkli_kahraman_elliyi_gecmis_gorunmez(tarif, var):
    """Otuzlarındaki postacı ellisinde çizildi, denetçi sormadığından bütün sahnelere öyle geçti."""
    s = d._yas_sorulari(tarif)
    assert s == ([("orta", d.YAS.format("older than 50"), False)] if var else [])
    assert not var or d.onarim_metni(tarif, s[0]) == "" and 1 - 0.78 < d.ESIK["orta"] < 1 - 0.71


_ORTULU = """He pulls up his hood.|She pulls the hood over her eyes.|His eyes glow under the hood.|He buries his face in the scarf.|The snow covers him completely.|He covers her with a blanket.
She covers her mouth with her hand.|He is covered in mud.|His face is half hidden by the scarf.|She hides behind the barrel.|The man quietly hides under the table.|He stays hidden behind the curtain.
He stands in silhouette against the fire.|Her dark silhouette fills the doorway.|The silhouette of the man stands on the hill.|He takes cover behind the wall.|Covered in ash, he crawls out.|He lies buried in snow.|She pulls the covers up.
The dust covers her hair.|A shot of the man from high above.|Seen from far above, he runs.|Years later, the man sits by the fire."""
_ACIKTA = """Sparkling grains cover the sugar near his hands.|He leans on the hood of the taxi.|He slams the hood shut.|He climbs onto the truck's hood.|A hidden panel slides open.|A thin veil of mist swirls.
The rushing water hides his legs.|The water hides its lower body.|A dark silhouette is in the foreground.|The city silhouette glows.|The dark silhouette of the train emerges from the mist.|The silhouette of a tall pine tree stands behind him.|She takes off her helmet and shakes her hair.|He checks the strap of the saddle blanket.|Dim blue light filters from far above.|Rain drips from far above.
The iron bars are covered in frost.|He opens the canvas cover.|He covers the pot with a lid.|He buries the box in the sand.|Old tool marks cover the timber.|He closes the book cover.
The map is hidden under the stone.|He buries his hands in his pockets.|Snow covers the street."""


@pytest.mark.parametrize("olay, sorulur", [(x, v) for m, v in ((_ORTULU, False), (_ACIKTA, True)) for x in re.split(r"[|\n]", m)])
def test_giysi_yalniz_kahraman_ortulunce_sorulmaz(olay, sorulur):
    """"Grains cover the sugar", "the hood of the taxi" ve "a veil of mist" geçen on gerçek sahnede kahramanın saçı ve giysisi hiç sorulmuyordu."""
    turler = {t for t, *_ in d.sahne_sorulari(f"A tall man in a green sweater with short red hair. {DUNYA}.", f"{olay} Waist-up medium shot.")}
    assert ("gorunum" in turler) is sorulur


@pytest.mark.parametrize("tarif, oteki", [
    ("A village doctor in her forties, slim, with grey eyes.", "man"), ("A female boxer, muscular, with brown skin.", "man"), ("A girl of seven, small and slim.", "man"),
    ("A tall man in a brown suit.", "woman"), ("A male retired tram driver of seventy-eight, stooped.", "woman"), ("Male, mid-30s, 180 cm, lean build.", "woman"),
    ("A street magician in his forties, slim.", "woman"), ("A male child of nine with red hair.", "woman"), ("A retired tram driver of seventy-eight, stooped.", ""),
    ("A male teenager with red hair.", ""), ("Two women in their forties.", ""), ("A female fox with a white chest.", ""), ("A male lion with a dark mane.", ""), ("A small copper robot.", "")])
def test_ana_gorselde_karsi_cins_sorulur(tarif, oteki):
    """Kadın doktor ana görselde erkek çizildi, ilk sahneye öyle geçti; hiçbir soru cinsini sormuyordu."""
    s = [x for x in d.ana_sorulari(f"{tarif} {DUNYA}.") if x[0] == "cins"]
    assert s == ([("cins", d.CINS.format(oteki), False)] if oteki else [])
    assert not s or d.onarim_metni(tarif, s[0]) == "" and 1 - 0.68 < d.ESIK["cins"] < 1 - 0.04


@pytest.mark.parametrize("olay, ikinci, var", [
    ("She climbs the ladder. Full-body shot.", "", True), ("She looks up. Close-up of her face, 85mm lens.", "", True), ("She runs through a crowd of people. Wide full-body shot.", "", False),
    ("She waves at the inspector. Full-body shot.", "the inspector, a thin man in a brown suit.", False), ("Extreme close-up of the brass key in her palm, 100mm macro lens.", "", False)])
def test_tek_kisilik_sahnede_karsi_cins_sorulur(olay, ikinci, var):
    sorular = [ne for t, ne, _ in d.sahne_sorulari(f"A village doctor in her forties, slim. {DUNYA}.", olay, ikinci) if t == "cins"]
    assert sorular == ([d.CINS.format("man")] if var else [d.KISI_CINSI.format("brown suit", "woman")] if ikinci else [])


_KAPTAN = "A ferry captain in her forties, a strong woman with short curly red hair, wearing a navy wool captain's coat, dark grey trousers and black rubber boots."
_OGUL = "the son, a thin boy of eleven with straight black hair, wearing an orange life vest over a grey hoodie and blue jeans."
_NINE = "the grandmother, a small old woman of seventy-five with white hair, wearing a long purple cardigan, a brown skirt and flat brown shoes."


@pytest.mark.parametrize("olay, ikinci, ucuncu, sorulan", [
    ("She hugs the son.", _OGUL, "", [("navy coat", "man"), ("orange vest", "woman")]), ("She hugs the grandmother.", _NINE, "", [("navy coat", "man"), ("purple cardigan", "man")]),
    ("She hugs the son and the grandmother.", _OGUL, _NINE, [("navy coat", "man"), ("orange vest", "woman"), ("purple cardigan", "man")]),
    ("She hugs the son and the dog.", _OGUL, "the dog, a brown medium-sized dog with a white chest and a red collar.", [("navy coat", "man"), ("orange vest", "woman")]),
    ("She waves at the dog.", "the dog, a brown medium-sized dog with a white chest and a red collar.", "", [("navy coat", "man")]),
    ("She takes off her coat and wraps it around the son.", _OGUL, "", [("orange vest", "woman")]),
    ("She waves at the officer.", "the officer, a tall man of fifty with grey hair, wearing a navy uniform jacket and black shoes.", "", []),
    ("She waves at the guard.", "the guard, a tall man of fifty with grey hair, wearing a dark green coat and black shoes.", "", [("navy coat", "man"), ("dark green coat", "woman")])])
def test_birden_cok_kisilik_karede_herkesin_cinsi_giysisiyle_sorulur(olay, ikinci, ucuncu, sorulan):
    """Kadın kaptan üç kişilik karede erkek yüzüyle çizildi (29 Aralık); cins yalnız tek kişilik karede soruluyordu."""
    s = [x for x in d.sahne_sorulari(f"{_KAPTAN} {DUNYA}.", f"{olay} Full-body shot, eye level.", ikinci, "", "", ucuncu) if x[0] == "cins"]
    assert s == [("cins", d.KISI_CINSI.format(*x), False) for x in sorulan]
    assert all(d.onarim_metni(_KAPTAN, x, ikinci) == "" for x in s)


_COCUK_MU, _YASLI_MI = ("cocuk", d.KISI_YETISKIN, False), ("yas", d.KISI_YASLI, True)
_ORTA_MI = ("orta", d.KISI_YASLI, False)


@pytest.mark.parametrize("bas, ikinci, ucuncu, sorulan", [
    (_KAPTAN, _OGUL, "", [(_COCUK_MU, "orange vest"), (_ORTA_MI, "navy coat")]), (_KAPTAN, _NINE, "", [(_ORTA_MI, "navy coat"), (_YASLI_MI, "purple cardigan")]),
    (_KAPTAN, _OGUL, _NINE, [(_COCUK_MU, "orange vest"), (_ORTA_MI, "navy coat"), (_YASLI_MI, "purple cardigan")]),
    ("A boy of nine with short brown hair, wearing a green wool sweater and grey trousers.", _NINE, "", [(_COCUK_MU, "green sweater"), (_YASLI_MI, "purple cardigan")]),
    ("A boy of nine with short brown hair, wearing an orange raincoat and grey trousers.", _OGUL, "", []),
    (_KAPTAN, "the son, a thin boy of sixteen with straight black hair, wearing an orange life vest over a grey hoodie.", "", [(_ORTA_MI, "navy coat")]),
    (_KAPTAN, "the officer, a tall man of fifty with grey hair, wearing a green jacket and black shoes.", "", [(_ORTA_MI, "navy coat")])])
def test_birden_cok_kisilik_karede_herkesin_yasi_giysisiyle_sorulur(bas, ikinci, ucuncu, sorulan):
    """Çocuğun yetişkin, dedenin genç çizildiği yalnız ana görselde soruluyordu. Ötekiyle aynı renkte giyinene ve ellilerindekine sorulmaz."""
    kim = [re.match(r"the (\w+),", x)[0][:-1] for x in (ikinci, ucuncu) if x]
    olay = f"{'He' if bas.startswith('A boy') else 'She'} hugs {' and '.join(kim)}. Full-body shot, eye level."
    s = [x for x in d.sahne_sorulari(f"{bas} {DUNYA}.", olay, ikinci, "", "", ucuncu) if x[0] in ("cocuk", "yas", "orta")]
    assert s == [(tur, soru.format(x), beklenen) for (tur, soru, beklenen), x in sorulan]
    assert all(d.onarim_metni(bas, x, ikinci) == "" for x in s)


@pytest.mark.parametrize("olay, kalan", [
    ("He stands on the deck, chest heaving as he lifts the anchor.", "He stands on the deck as he lifts the anchor."),
    ("The turtle swims upward, eyes widening as it senses the shark.", "The turtle swims upward."),
    ("He leans on the wheel, both hands pushing the heavy door open.", None), ("The wolf lunges, its jaws tightening around the rope.", None),
    ("The robot wakes, its eyes flickering blue.", None), ("The horse gallops on, hooves striking the water into spray.", None)])
def test_gorunen_is_eylem_sorusunda_kalir(olay, kalan):
    assert d._GORUNMEZ_IS.sub("", olay) == (kalan or olay)


@pytest.mark.parametrize("tarif, sac", [
    ("salt-and-pepper hair cropped short", "salt-and-pepper hair cropped short"), ("grey hair cropped close to the scalp", "grey hair cropped close to the scalp"),
    ("curly hair cut very short", "curly hair cut very short"), ("long black hair falling to his waist", "long black hair"), ("grey hair slicked back", "grey hair"),
    ("red hair cut in a sharp bob", "red hair"), ("short white hair", "short white hair"), ("wet hair plastered to his forehead", None)])
def test_sacin_kesimi_sorulur(tarif, sac):
    """"hair"dan sonra söz gelince saç hiç sorulmuyordu: kısa saçlı kahramanın saçı bir sahnede omzuna indi, kare geçti (3fx2t8g5)."""
    bas = f"A man in his late thirties, {tarif}, a dark brown leather jacket."
    sorular = [s for t, s, _ in d.sahne_sorulari(bas, "He leans into the wind. A close-up shot pushes in.", "", "") if t == "gorunum" and "hair" in s]
    assert sorular == ([f"Does the man have {sac}?"] if sac else [])
    # Saçı kazıyıp yüzü gençleştiren düzeltme istenmez, kare baştan çizilir
    assert all(bool(d.onarim_metni(bas, ("gorunum", s, True))) == (" short" not in sac.split("hair")[1] and "close" not in sac) for s in sorular)


def test_yuzun_yakin_planinda_yalniz_yonu_yazilan_ikinci_kisi_aranmaz():
    """Okul avlusu denemesi (26 Aralık): kızın tek yüzlü doğru yakın planına "tam iki kişi" soruluyordu."""
    bas = "A girl of seven, two short black braids, a navy pinafore. A brick school courtyard in the rain."
    ikinci = "the old caretaker, a tall man of seventy with a grey moustache, a worn brown corduroy jacket"

    def turler(ozel):
        return {s[0] for s in d.sahne_sorulari(bas, ozel, ikinci)}
    yuz = " Close-up of the face, 85mm lens at eye level, focus on her eyes."
    assert turler("She turns her face toward the old caretaker, brows lifting." + yuz) == {"eylem", "gorunum"}
    for ozel in ("The old caretaker bends toward her, smiling." + yuz, "She presses her cheek against the old caretaker." + yuz,
                 "She turns toward the old caretaker. Close-up of both faces, 85mm lens.", "She turns toward the old caretaker. Waist-up medium shot, 50mm lens."):
        assert {"kisi", "el", "gorunum"} <= turler(ozel), ozel


@pytest.mark.parametrize("bas, ozel, nesne, soru", [
    (ADAM, "She holds the red umbrella over the boy. Medium shot, 50mm.", "the red umbrella, a small red cloth umbrella with a curved wooden handle.", "red umbrellas"),
    (ADAM, "He lifts the brass bell. Wide full-body shot, 28mm.", "the brass bell, a head-sized hand bell of dull brass.", "brass bells"),
    (ADAM, "He holds the green leaf up. Wide full-body shot, 28mm.", "the green leaf, a wide waxy leaf.", "green leaves"),
    # Halatın iki ucu, "two umbrellas" isteyen sahne, ayna, kırılan ve kaybolan eşya, çoğul eşya
    (ADAM, "He pulls the climbing rope. Wide full-body shot, 28mm.", "the climbing rope, a thick nylon rope.", ""),
    (ADAM, "He carries the red umbrella and another umbrella. Wide shot.", "the red umbrella, a small cloth umbrella.", ""),
    (ADAM, "He holds the brass bell in front of the mirror. Wide shot.", "the brass bell, a hand bell of dull brass.", ""),
    (ADAM, "The glass jar shatters at his feet. Wide shot.", "the glass jar, a clear jar.", ""),
    (ADAM, "He laces the old boots. Wide shot.", "the old boots, a pair of brown leather boots.", ""),
    (ADAM, "He climbs the wall. Wide shot.", "the brass bell, a hand bell of dull brass.", "")])
def test_ana_esya_iki_tane_cizilirse_sorulur(bas, ozel, nesne, soru):
    # Elindeki kırmızı şemsiyenin yanında ikinci bir şemsiye yerde duruyordu (26 Aralık denemesi)
    sorular = [q for q in d.sahne_sorulari(f"{bas}. {DUNYA}.", ozel, "", nesne) if q[0] == "cift"]
    assert sorular == ([("cift", f"Are there two {soru} in this image?", False)] if soru else [])


def test_cevrede_benzeri_olan_esya_iki_mi_diye_sorulmaz():
    kristal = "the crystal fragment, a palm-sized translucent crystal shard."
    assert not d.cift_sorulari(f"{ADAM}. A cave full of crystals, each fragment glowing.", "He lifts the crystal fragment.", kristal)
    soru = d.cift_sorulari(f"{ADAM}. {DUNYA}.", "", kristal)
    assert soru == [("cift", "Are there two crystal fragments in this image?", False)] and d.onarim_metni(ADAM, soru[0]) == ""
    # Tek eşyaya en çok 0,56, iki eşyaya en az 0,89 "evet" verildi
    assert d.notu([1 - 0.56], soru)[1] and not d.notu([1 - 0.89], soru)[1] and d.cift_sorulari(ADAM, "", "") == []


# Yüze yaklaştırma: kutular 26 Aralık'ta çizilen 352x640 karelerden, bulucunun verdiği gibi
@pytest.mark.parametrize("bulunan, yuzler", [
    ([(0.61, [180, 140, 236, 216]), (0.27, [29, 112, 272, 636])], [[180, 140, 236, 216]]),          # ikincisi gövdenin tamamı
    ([(0.56, [146, 323, 239, 423]), (0.62, [26, 298, 350, 496])], [[146, 323, 239, 423]]),          # kaplumbağa: başı ve bütün bedeni
    ([(0.40, [97, 103, 246, 199]), (0.79, [1, 103, 245, 532]), (0.30, [123, 104, 245, 194]), (0.25, [63, 103, 246, 293])], [[97, 103, 246, 199]]),
    ([(0.46, [219, 278, 257, 335]), (0.37, [132, 281, 177, 328]), (0.3, [142, 263, 333, 550])], [[219, 278, 257, 335], [132, 281, 177, 328]]),
    ([(0.39, [90, 277, 200, 400])], []), ([], [])])
def test_yuz_govdeden_ve_oteki_yuzden_ayrilir(bulunan, yuzler):
    assert k.yuz_kutulari(bulunan, 640) == yuzler


def _yaklas(yuz, kalacak=(), no=2, **bulunan):
    from PIL import Image

    sonuc = {k.INSAN_YUZU: yuz, **{f"{ad.replace('_', ' ')}.": x for ad, x in bulunan.items()}}
    g = k.yaklastir(Image.new("RGB", (352, 640)), no, lambda g, soz: sonuc[soz], k.INSAN_YUZU, list(kalacak))
    return g and g.size


def test_kare_ancak_taninan_kisilere_ve_esyaya_gore_kesilir():
    tek, ikinci = (0.61, [180, 140, 236, 216]), (0.37, [60, 150, 110, 215])
    assert _yaklas([tek]) == (352, 640) and _yaklas([]) is None and _yaklas([tek], no=4) is None
    assert _yaklas([tek, ikinci]) is None and _yaklas([tek, (0.3, [60, 150, 75, 170])]) == (352, 640)        # arkadaki küçük resim engel değil
    assert _yaklas([tek], ["The brass lantern"], the_brass_lantern=[(0.9, [150, 260, 210, 340])]) == (352, 640)
    assert _yaklas([tek], ["the brass lantern"], the_brass_lantern=[(0.3, [150, 260, 210, 340])]) is None    # nerede olduğu bilinmiyor
    # Şemsiyenin altında yürüyen kız ve yaşlı adam: ikisinin de gövdesi kadrajda kalır; biri bulunamazsa ya da üçüncü biri varsa dokunulmaz
    yuzler = [(0.47, [108, 286, 143, 320]), (0.39, [65, 284, 198, 569]), (0.3, [213, 187, 247, 227])]
    kisiler = [(0.48, [177, 165, 317, 562]), (0.31, [66, 284, 198, 570])]
    assert _yaklas(yuzler, [k.IKI_KISI], a_person=kisiler) == (352, 640) and _yaklas(yuzler, [k.IKI_KISI], a_person=kisiler[:1]) is None
    assert _yaklas([*yuzler, (0.4, [20, 180, 50, 215])], [k.IKI_KISI], a_person=kisiler) is None
    # Yan yana iki kişi kareyi boydan boya dolduruyor
    assert _yaklas([(0.46, [219, 278, 257, 335]), (0.37, [132, 281, 177, 328])], [k.IKI_KISI],
                   a_person=[(0.42, [142, 263, 333, 551]), (0.34, [10, 240, 141, 555])]) is None
    # Dökümhane provası (31 Aralık): torunun omzu sağ kenara değiyordu, halat gibi yarısı yeter sayıldı ve yüzü kesik kaldı
    assert _yaklas([(0.5, [252, 308, 321, 386]), (0.6, [109, 119, 192, 214])], [k.IKI_KISI], a_person=[(0.45, [1, 74, 225, 634]), (0.31, [214, 264, 351, 637])]) is None
    # Kenara değen kişi dar yer kaplıyorsa kesim onu bütün alır
    assert _yaklas([(0.5, [262, 208, 310, 270]), (0.6, [169, 199, 222, 264])], [k.IKI_KISI], a_person=[(0.45, [141, 174, 235, 634]), (0.31, [244, 184, 351, 637])]) == (352, 640)


def test_kenara_degen_kopegin_basi_kesilmez():
    yuz, kopek, ip = (0.61, [150, 140, 206, 216]), [(0.8, [205, 330, 351, 560])], [(0.8, [1, 330, 351, 400])]
    assert _yaklas([yuz], ["a dog"], a_dog=kopek) == (352, 640) and _yaklas([yuz], ["the rope"], the_rope=ip) == (352, 640)
    assert _yaklas([yuz], ["a dog"], a_dog=ip) is None          # kareyi boydan boya dolduran hayvan kesilemez, halat kesilir


def _pay(kutu, yuz):
    return (yuz[3] - yuz[1]) / (kutu[3] - kutu[1])


@pytest.mark.parametrize("no, yuz, kalacak, oran", [
    (2, [180, 140, 236, 216], [], 0.62), (2, [158, 190, 211, 272], [], 0.66), (k.YAKIN_YUZ, [148, 71, 214, 179], [], 0.62),
    (2, [227, 290, 252, 322], [], 0.62),                                                            # uzaktaki yüz: kesim sınırda durur
    (2, [127, 122, 222, 224], [], 0.82), (k.YAKIN_YUZ, [90, 200, 221, 385], [], None), (2, [130, 150, 230, 268], [], None),  # son ikisinde yüz zaten istenen boyda
    (4, [180, 140, 236, 216], [], None), (5, [180, 140, 236, 216], [], None), (0, [180, 140, 236, 216], [], None), (None, [180, 140, 236, 216], [], None),
    (k.YAKIN_YUZ, [125, 102, 209, 239], [[183, 238, 275, 429]], 0.71),                             # göğüs hizasındaki fener
    (k.YAKIN_YUZ, [127, 124, 221, 251], [[204, 351, 313, 556]], 0.84),                             # kucaktaki kavanoz: kesim onu da alır
    (k.YAKIN_YUZ, [148, 71, 214, 179], [[202, 429, 301, 620]], None),                              # fener yerde: kesilirse kaybolur
    (2, [190, 229, 248, 315], [[1, 294, 278, 637]], 0.69)])                                        # kareden taşan ip: yarısı görünsün yeter
def test_kesim_yuzu_istenen_plana_getirir_esyayi_kesmez(no, yuz, kalacak, oran):
    kutu = k.yaklasma_kutusu(352, 640, no, yuz, kalacak)
    if oran is None:
        assert kutu is None
        return
    sol, ust, sag, alt = kutu
    assert 0 <= sol < sag <= 352 and 0 <= ust < alt <= 640 and (sag - sol) / 352 == pytest.approx((alt - ust) / 640, abs=0.006)
    assert (alt - ust) / 640 == pytest.approx(oran, abs=0.02) and _pay(kutu, yuz) <= k.YUZ_PAYI[no] + 0.005
    assert ust <= max(0, yuz[1] - 0.6 * (yuz[3] - yuz[1])) and sol <= yuz[0] and yuz[2] <= sag          # saç ve şapka kesilmez
    assert all(sol <= b[0] + 6 and b[2] - 6 <= sag and ust <= b[1] + 10 and b[3] - 10 <= alt for b in kalacak if b[3] < 630)


def test_calisan_eller_ve_isledigi_sey_kesilmez():
    """Fırıncı provası (31 Aralık): hamur yoğurma karesi yüze yaklaşınca hamurun yarısı, örgü çöreğin karesinde ellerin ikisi de kadrajdan çıktı."""
    yogurma, eller = [164, 151, 254, 256], [[153, 512, 247, 584], [228, 503, 299, 575]]
    assert k.yaklasma_kutusu(352, 640, 2, yogurma, [])[3] < 592                                 # hamurun altı 592'de
    sol, ust, sag, alt = k.yaklasma_kutusu(352, 640, 2, yogurma, [], eller=eller)
    assert alt >= 610 and sol <= 130 and sag >= 320 and ust <= 151 - 50
    orgu, el = [152, 133, 275, 271], [[221, 443, 327, 542]]
    assert k.yaklasma_kutusu(352, 640, k.YAKIN_YUZ, orgu, [])[3] < 480
    sol, ust, sag, alt = k.yaklasma_kutusu(352, 640, k.YAKIN_YUZ, orgu, [], eller=el)
    assert alt >= 570 and sag >= 348 and (alt - ust) / 640 < 0.92
    assert k.yaklasma_kutusu(352, 640, k.YAKIN_YUZ, [148, 71, 214, 179], [], eller=[[150, 560, 210, 620]]) is None      # sığmıyorsa kare bütün kalır


@pytest.mark.parametrize("olay, calisir", [
    ("She kneads a ball of dough on the wooden table. Medium shot.", True), ("She braids three strands of dough into a loaf. Close-up.", True), ("He holds the old key in the light. Close-up.", True),
    ("He looks at the ring in his left palm. Close-up.", True), ("He ties the ribbon. Close-up.", True), ("He repairs the watch. Close-up.", True), ("He holds his breath. Close-up.", False),
    ("She holds back tears. Close-up.", False), ("He stares at the storm. Medium shot.", False), ("A woman with a long braid smiles. Close-up.", False)])
def test_isin_ellerde_gectigi_olaydan_anlasilir(olay, calisir):
    assert k.eliyle_calisir(olay) is calisir


def test_eller_yalniz_is_ellerdeyken_aranir(monkeypatch):
    from PIL import Image

    def bul(g, soz):
        return [(0.6, [164, 151, 254, 256])]
    kare, eller = Image.new("RGB", (352, 640)), lambda g: [[153, 512, 247, 584], [228, 503, 299, 575]]
    kareden = []
    monkeypatch.setattr(Image.Image, "crop", lambda g, kutu: kareden.append(kutu) or g)
    k.yaklastir(kare, 2, bul, k.INSAN_YUZU, [])
    k.yaklastir(kare, 2, bul, k.INSAN_YUZU, [], eller=eller)
    assert kareden[0][3] < 592 < 610 <= kareden[1][3]


def test_yatay_kare_kesilmez():
    assert k.yaklasma_kutusu(1280, 704, 2, [600, 200, 680, 290], []) is None


KAPTAN = ("A lighthouse keeper in his sixties, short grey hair, a red scarf, a navy raincoat. A small round lantern room, tall panes in "
          "iron frames.")


@pytest.mark.parametrize("olay, ikinci, nesne, kalacak", [
    ("He lifts the brass lantern. Close-up of his face, 85mm lens.", "", "the brass lantern, a round glass body.", ["the brass lantern"]),
    ("He runs. Medium shot, 50mm lens.", "", "", []), ("He runs. Medium shot, 50mm lens.", "", "the brass lantern, a round glass body.", []),
    ("He hugs the puppy. Medium shot, 50mm lens.", "the puppy, a small brown dog with floppy ears", "", ["a puppy"]),
    ("He hugs the boy. Medium shot, 50mm lens.", "the boy, a thin child of eight in a yellow coat", "", [k.IKI_KISI]),
    ("He turns his face toward the boy. Close-up of the face, 85mm lens.", "the boy, a thin child of eight in a yellow coat", "", []),
    ("He follows the shadow. Medium shot, 50mm lens.", "the shadow, a tall smoky shape", "", None),
    ("He runs. Wide full-body shot, 35mm lens.", "", "", None), ("He runs. Over-the-shoulder shot.", "", "", None),
    ("Sailors crowd around him. Medium shot.", "", "", None), ("Macro insert shot of the brass key.", "", "", None)])
def test_yalniz_yakin_plan_kesilir_metindekiler_kadrajda_kalir(olay, ikinci, nesne, kalacak):
    assert d.yakin_plan(KAPTAN, olay, ikinci, nesne) == (None if kalacak is None else (k.INSAN_YUZU, kalacak))
    minik = "A finger-high baker in his fifties, a blue apron. A wooden kitchen counter beside a coffee cup."
    assert k.minik_olcek(minik) and d.yakin_plan(minik, olay, ikinci, nesne) is None        # boyunu çevresindeki eşya gösterir
    assert d.yakin_plan("", olay) is None and d.yakin_plan("A small silver robot, two round eyes. A snowy forest.", olay, ikinci, nesne) is None


def test_hayvan_kahramanin_basina_yaklasilir():
    tilki = "A red fox with a white chest and a bushy tail. A snowy forest."
    assert d.yakin_plan(tilki, "It sniffs the snow. Close-up of its face.") == ("the head of a fox.", [])
    assert d.yakin_plan("Two red foxes with bushy tails. A snowy forest.", "They sniff the snow. Close-up.") is None
    assert d.yakin_plan(tilki, "It licks the girl's hand. Medium shot.", "the girl, a thin child of eight in a yellow coat") is None


def test_male_diye_yazilan_kahraman_insandir():
    assert d._insan("male, mid-30s, 180 cm, lean build, short dark hair.") == d._insan("A Turkish male, lean build.") == 1
    assert d._insan("A male lion with a dark mane.") == d._insan("A female android with white skin.") == 0


def test_karenin_eski_kusuru_kesmeye_engel_degil():
    soru = [("eylem", "a", True), ("kisi", "b", True), ("el", 2, True)]
    puan = {"kare": [0.3, 0.9, 1.0], "kesik": [0.1, 0.9, 1.0], "bozuk": [0.9, 0.4, 1.0]}
    denet = lambda g, q: [puan[g][soru.index(x)] for x in q]  # noqa: E731
    assert d.kesince_bozulan(denet, "kare", "kesik", soru) == "" and d.kesince_bozulan(denet, "kare", "bozuk", soru) == "kisi"
    assert d.kesince_bozulan(denet, "kare", "bozuk", []) == ""
    puan |= {"kare": [0.65, 0.9, 1.0], "kesik": [0.38, 0.9, 1.0], "bozuk": [0.05, 0.9, 1.0]}
    assert d.kesince_bozulan(denet, "kare", "kesik", soru) == "" and d.kesince_bozulan(denet, "kare", "bozuk", soru) == "eylem"


def test_yakin_planin_ilk_karesi_yuze_kesilir_sonraki_sahne_butun_kareye_bakar(tmp_path, monkeypatch):
    from PIL import Image

    sahneler = [f"{KAPTAN} {x} Epic film look." for x in ("He runs. Wide full-body shot.", "He stares at the storm. Medium shot, 50mm lens.",
                                                          "He walks along the pier from left to right. Medium shot, 50mm lens.")]
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: list(p))
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [0.7] * len(a))
    bakilan, sorulan = [], []

    def ciz(pipe, kod, w, h, tohum, cihaz, ref=None):
        bakilan.append([r.size + r.getpixel((w // 2, 10)) for r in ref or []])
        g = Image.new("RGB", (w, h), (90, 90, 90))
        g.paste((200, 0, 0), (180, 140, 236, 216))
        return g
    monkeypatch.setattr(k, "ciz", ciz)

    def denet(g, q):
        kesilmis = g.getpixel((205, 240))[0] > 150
        sorulan.append(kesilmis)
        return [0.0 if kesilmis and bozar and t == "eylem" else 0.9 for t, *_ in q]

    def kutular(g, metin):
        assert metin == "a human face."
        if dusur:
            raise RuntimeError("CUDA out of memory")
        return [(0.6, [180, 140, 236, 216]), (0.3, [29, 112, 272, 636])]
    bozar = dusur = False
    uret = lambda: k.kareleri_uret(sahneler, 352, 640, 7, 1, str(tmp_path), "cpu", denetci=lambda c: denet)  # noqa: E731
    boy = lambda yol: sum(Image.open(yol).convert("RGB").getpixel((205, y))[0] > 150 for y in range(640))  # noqa: E731
    assert uret()["yaklasan"] == [False] * 3            # bulucusu olmayan denetçi
    denet.kutular = kutular
    bakilan.clear()
    s = uret()
    assert s["yaklasan"] == [False, True, True] and [boy(y) for y in s["kareler"]] == [76, pytest.approx(122, abs=3), pytest.approx(122, abs=3)]
    assert Image.open(s["kareler"][1]).size == (352, 640) and all(b == (352, 640, 90, 90, 90) for r in bakilan for b in r) and True in sorulan
    bozar = True            # kesilince duran adamın işi görünmüyor: bütün kare kalır; yürüyenin bacakları zaten kadraj dışında
    assert uret()["yaklasan"] == [False, False, True]
    bozar, dusur = False, True
    s = uret()
    assert s["yaklasan"] == [False] * 3 and not s["denetim_dustu"]
    dusur = False
    monkeypatch.setattr(k, "KADRAJ_ACIK", False)
    assert uret()["yaklasan"] == [False] * 3


@pytest.mark.parametrize("bas, ikinci, soru", [
    ("A young red fox with a white chest.", "the robin, a small round robin with an orange breast.", "Does the robin have the face of a fox instead of a beak?"),
    ("A fox hunter in his fifties.", "the falcon, a grey falcon.", ""), ("A dog walker of twenty.", "the pigeon, a grey pigeon.", ""),
    ("A golden eagle.", "the owl, a white owl.", ""), ("A young red fox.", "the hare, a grey hare.", ""), (ADAM, "the robin, a small robin.", "")])
def test_hayvanin_yanindaki_kusa_onun_yuzu_cizilmez(bas, ikinci, soru):
    """Kızılgerdan iki karede tilki yüzüyle çizildi, denetçi sormuyordu."""
    assert [s for t, s, dogru in d.sahne_sorulari(f"{bas} A snowy forest.", "It waits. Wide shot.", ikinci) if "instead of a beak" in str(s) and not dogru] == ([soru] if soru else [])


@pytest.mark.parametrize("ozel, sorulur", [
    ("He grips the brass bell in one hand. Waist-up medium shot, 50mm lens.", True), ("He grips the brass bell. Close-up of the face, 85mm lens.", False),
    ("He turns to the door. The brass bell hangs at his hip. Waist-up medium shot, 50mm lens.", False), ("He turns. The brass bell lies at his feet. Wide full-body shot.", True)])
def test_bel_ustu_planda_olayin_esyasi_sorulur(ozel, sorulur):
    """Kuşun yanında yattığı palamut bel üstü karede hiç çizilmemişti, denetçi sormuyordu."""
    turler = [t for t, *_ in d.sahne_sorulari(f"{ADAM}. {DUNYA}.", ozel, "", "the brass bell, a head-sized hand bell of dull brass.")]
    assert ("nesne" in turler) is sorulur


@pytest.mark.parametrize("tarif, sayi", [
    ("A lean horse rider in his forties", 1), ("A pale goth in her late twenties", 1), ("A tall DJ with short hair", 1), ("A kickboxer with a shaved head", 1),
    ("A mail carrier with a grey beard", 1), ("A steam train", 0), ("An oak tree", 0), ("A grey horse", 0), ("A small copper robot", 0)])
def test_isi_ya_da_yasi_yazilan_kahraman_insandir(tarif, sayi):
    """Binicinin elleri, kişi sayısı ve giysisi hiç sorulmuyordu."""
    assert d._insan(f"{tarif}, wearing a green coat. A yard.") == sayi
    if sayi:
        assert ("kisi", "Is there exactly one person in this image?", True) in d.ana_sorulari(f"{tarif}, wearing a green coat. A yard.")


@pytest.mark.parametrize("tarif, sayi", [
    ("A young bicycle courier, wearing white sneakers and a grey messenger bag", 1), ("A tall woman with a cowboy hat", 1), ("A thin man with a soldier's coat", 1),
    ("A boxer with a shaved head and boxer shorts", 1), ("A girl holding a baby doll", 1), ("A girl holding a baby", 0), ("A young mother holding her baby son", 0),
    ("A tall man with a small boy on his shoulders", 0), ("A nurse with an old sailor beside her", 0)])
def test_adinda_meslek_gecen_esya_ikinci_kisi_degildir(tarif, sayi):
    """"A grey messenger bag" yüzünden kurye tek kişi sayılmıyor, bütün film boyunca elleri ve kişi sayısı sorulmuyordu."""
    assert d._insan(f"{tarif}. A yard.") == sayi


def test_palanga_ve_isiyle_anilan_cocuk_baskasi_sanilmaz():
    """84. tur (1 Ocak): "hoist" -ist ile bittiği için bir meslek sanılıyordu, eski inşaat filminin hiçbir karesinde kişi ve el sorulmuyordu. "A messenger boy" filminde "the messenger" da öyle."""
    dunya = "A half-built stone bridge. A tall wooden hoist of tree trunks stands on the left."
    assert not d._baskasi(f"{ADAM}. {dunya}", "The wooden hoist creaks in the wind.") and d._baskasi(f"{ADAM}. {dunya}", "The tourist waves.")
    ulak = "A Hittite messenger boy of about twelve, dark curls, wearing a short brown wool tunic. A stone gate."
    assert not d._baskasi(ulak, "The messenger points at the smoke.") and d._baskasi(ulak, "The messenger points at the soldier.")


def test_duyulan_cocuklar_karede_degildir():
    """85. tur (1 Ocak): "Children's voices ring up from the street" diyen sahnede kişi ve el hiç sorulmuyordu; "A carpenter's daughter of about nine" filminde "the girl" da başkası sanılıyordu."""
    assert not d._baskasi(f"{ADAM}. {DUNYA}.", "Children's voices ring up from the street.") and d._baskasi(f"{ADAM}. {DUNYA}.", "The children run past him.")
    kiz = "A shipyard carpenter's daughter of about nine, two brown braids, wearing a grey linen dress. A harbor."
    assert d._cinsi(kiz) == "girl" and not d._baskasi(kiz, "The girl hammers a peg into the hull.")
    assert d._cinsi("A carpenter's son aged thirty, tall. A harbor.") != "boy"


@pytest.mark.parametrize("olay, baskasi", [
    ("He grabs his messenger bag.", False), ("He picks up the soldier helmet.", False), ("He greets the messenger.", True), ("A soldier walks behind him.", True)])
def test_sahnede_adinda_meslek_gecen_esya_baskasi_degildir(olay, baskasi):
    assert d._baskasi("A man in his forties, wearing a grey coat. A quiet yard.", f"{olay} Wide shot.") == baskasi


KADIN_USTA = "A clock restorer in her forties, tall, wearing a mustard yellow cardigan. A long hallway. The grandfather clock stands on the left, the staircase climbs on the right."
BEKCI = "the caretaker, a gaunt bald man of seventy, wearing a black coat and white gloves."


@pytest.mark.parametrize("bas, olay, ikinci, sorular", [
    (KADIN_USTA, "She lays the key on his palm.", BEKCI, ["Is the woman wearing white gloves?"]),
    (KADIN_USTA, "The caretaker holds out his open white glove.", BEKCI, ["Is the woman wearing white gloves?"]),
    (KADIN_USTA, "The caretaker puts his white gloves on her hands.", BEKCI, []),                         # sahnenin kendisi veriyor
    (KADIN_USTA, "She nods.", "the old woman, a thin woman of eighty in a grey coat and white gloves.", []),      # iki kadında hangisi olduğu belli olmaz
    (KADIN_USTA.replace("cardigan.", "cardigan and black gloves."), "She nods.", BEKCI, []), (KADIN_USTA, "She nods.", "", []),
    ("A female boxer in her late twenties, wearing a purple top. A gym.", "She punches the pad.", "the coach, a short man of sixty with a grey flat cap.",
     ["Is the woman wearing a grey flat cap?"])])
def test_ikinci_kisinin_eldiveni_kahramana_gecmez(bas, olay, ikinci, sorular):
    """Bekçinin beyaz eldiveni kadının eline de çizildi, denetçi yalnız ters yönü soruyordu."""
    assert [q for t, q, dogru in d.sahne_sorulari(bas, f"{olay} Waist-up medium shot.", ikinci) if t == "ters" and not dogru and " in the " not in q] == sorular


BALIKCI = "A fish seller in his fifties with a black mustache, wearing a white undershirt, a long blue rubber apron and yellow boots. A quiet harbor."
MUFETTIS = "the tax inspector, a tall thin man of forty, wearing a tight brown suit and a green tie."


@pytest.mark.parametrize("bas, olay, ikinci, beklenen", [
    (BALIKCI, "He waves both arms.", MUFETTIS, ["Is the man in the blue apron wearing a brown suit?", "Is the man in the brown suit wearing a blue apron?"]),
    (BALIKCI, "The inspector takes off his suit.", MUFETTIS, ["Is the man in the brown suit wearing a blue apron?"]), (BALIKCI, "He waves both arms.", "", []),
    (BALIKCI, "He waves both arms.", MUFETTIS.replace("brown suit", "blue suit"), []),           # aynı renk: soru iki kişiyi ayıramaz
    (BALIKCI, "He waves both arms.", "the seagull, a white bird with a yellow beak.", []),
    (KADIN_USTA, "She nods.", BEKCI, ["Is the woman in the mustard yellow cardigan wearing a black coat?", "Is the man in the black coat wearing a mustard yellow cardigan?"]),
    # Paltosunun altında beyaz gömleği olan adama torununun açık mavi gömleği sorulunca doğru kare elendi (cy4ya4ut, 1 Ocak)
    ("A man in his late sixties, short white hair, wearing a long dark brown wool coat, crisp white shirt underneath. A street.", "He waves both arms.",
     "the grandson, a boy of about ten, wearing a light blue shirt.", ["Is the boy in the light blue shirt wearing a dark brown coat?"]),
    # Erkek olduğu yalnız mesleğinin adından anlaşılan kahraman
    ("A bicycle repairman of twenty-six with a thin black beard, wearing a mustard yellow shirt. A workshop.", "He waves both arms.", MUFETTIS,
     ["Is the man in the mustard yellow shirt wearing a brown suit?", "Is the man in the brown suit wearing a mustard yellow shirt?"])])
def test_iki_kisinin_giysisi_karismaz(bas, olay, ikinci, beklenen):
    """Müfettişin ceketi balıkçının önlüğünün altına çizildi, bunu soran yoktu; tersini soran eski kalıp da siyah paltolu bekçiye yanlış alarm veriyordu."""
    tum = d.sahne_sorulari(bas, f"{olay} Medium shot.", ikinci)
    sorular = [q for q in tum if q[0] == "ters" and " in the " in q[1]]
    assert [q[1] for q in sorular] == beklenen and all(not q[2] and d.onarim_metni(bas, q, ikinci) == "" for q in sorular)
    assert not beklenen or not any(q[0] == "sizma" and re.search(r"blue apron|cardigan", str(q[1])) for q in tum)


_VAPURCU = "A ferry captain in her forties, a strong woman with short curly red hair, wearing a navy wool coat. A wet ferry deck at night."
_TOPUZLU_NINE = "the grandmother, a small old woman of seventy-five with white hair in a bun, wearing a purple cardigan."


@pytest.mark.parametrize("bas, olay, ikinci, sorulur", [
    (_VAPURCU, "The ferry captain carries the grandmother on her back across the deck.", _TOPUZLU_NINE, True),
    (_VAPURCU, "The ferry captain wraps a thick orange blanket around the grandmother's shoulders.", _TOPUZLU_NINE, True),
    (_VAPURCU, "She carries the son.", "the son, a thin boy of eleven with straight black hair, wearing an orange vest.", False),       # cins ayrı: saçı kendi sorusu sorar
    (_VAPURCU, "She lifts the grandmother.", _TOPUZLU_NINE.replace("white hair in a bun", "short auburn hair"), False),                         # ikisi de kızıl
    (_VAPURCU, "She lifts the grandmother.", _TOPUZLU_NINE.replace(" with white hair in a bun", ""), False), (_VAPURCU, "She lifts the lamp.", "", False),
    (_VAPURCU, "She puts on a diving helmet and lifts the grandmother.", _TOPUZLU_NINE, False),
    (_VAPURCU, "She takes off her navy wool coat and wraps it around the grandmother's shoulders.", _TOPUZLU_NINE, False),
    (_VAPURCU.replace("red hair", "black hair"), "She lifts the grandmother.", _TOPUZLU_NINE.replace("white hair", "dark brown hair"), False)])       # gecede ayırt edilmez
def test_ayni_cinsten_iki_kisinin_yuzu_yer_degistirmez(bas, olay, ikinci, sorulur):
    """Lacivert paltonun içinde büyükannenin başı çizildi; giysi sorusu iki giysiyi de yerinde gördü."""
    sorular = [q for q in d.sahne_sorulari(bas, f"{olay} Full-body shot.", ikinci) if q[0] == "ters" and " have " in q[1]]
    assert [q[1] for q in sorular] == (["Does the woman in the navy coat have white hair?", "Does the woman in the purple cardigan have short curly red hair?"] if sorulur else [])
    assert all(not q[2] and d.onarim_metni(bas, q, ikinci) == "" for q in sorular)


@pytest.mark.parametrize("yer, sorulur", [
    ("A busy harbor fish market in the morning, wet cobblestones.", False), ("A crowded old train station at noon.", False), ("A bustling street with yellow cabs.", False),
    ("A quiet harbor fish market at dawn.", True), ("An ice cave, floor of hard packed white snow.", True), ("A small kitchen, lively colors, a busy patterned wallpaper.", True)])
def test_kalabalik_yerde_tek_kisi_sorulmaz(yer, sorulur):
    """"Busy harbor fish market" tezgâhların başında insanlarla çizildi; doğru kareler "tam bir kişi" sorusundan 0,00-0,13 aldı."""
    bas = f"A fish seller in his fifties, wearing a blue apron. {yer}"
    assert [any(q[0] == "kisi" for q in s) for s in (d.ana_sorulari(bas), d.sahne_sorulari(bas, "He laughs. Medium shot."))] == [sorulur] * 2


def test_kalabalik_yerde_el_ve_ayak_yine_sayilir():
    """"Busy city street" filminde gazeteci çocuk üç ayaklı çizildi, hiçbir soru sormadığı için geçiyordu."""
    bas = "A newspaper boy of twelve with red hair, wearing a brown vest. A busy city street in the morning."
    turler = lambda ozel, ikinci="": [t for t, *_ in d.sahne_sorulari(bas, f"{ozel} Full-body shot.", ikinci)]
    assert {"el", "ayak"} <= set(turler("He runs beside the tram.")) and "kisi" not in turler("He runs beside the tram.")
    assert ("el", 4, True) in d.sahne_sorulari(bas, "He laughs. Full-body shot.", "The baker, a stout man in a white apron.")
    assert {"el", "ayak"} <= {t for t, *_ in d.ana_sorulari(bas)} and not {"kisi", "cins"} & {t for t, *_ in d.ana_sorulari(bas)}
    for ozel in ("The crowd around him claps.", "He bows to the audience.", "A stranger grabs his arm."):          # onların elleri de sayılırdı
        assert not {"el", "ayak"} & set(turler(ozel))


def test_onluk_gomlegin_ustunde_sorulur():
    assert ("gorunum", "Is the man wearing a blue apron?", True) in d.ana_sorulari(BALIKCI)


@pytest.mark.parametrize("bas, ikinci, ikisi", [
    ("A taxi driver in his forties with curly dark brown hair, wearing a brown leather jacket.", "the old woman, a tiny woman in a long purple coat.", {"the man", "the woman"}),
    ("A taxi driver in his forties with curly dark brown hair, wearing a brown leather jacket.", "", {"the man"}),
    ("A fish seller in his fifties with a black mustache, wearing a blue apron.", "the inspector, a tall man in a brown suit.", {"the seller", "the inspector"}),
    ("A fish seller in his fifties with a black mustache, wearing a blue apron.", "the inspector, a tall figure in a brown suit.", {"the seller", "the inspector"}),
    ("A taxi driver of forty with curly dark brown hair, wearing a brown leather jacket.", "", {"the driver"}),
    ("A small copper robot in a red scarf and a blue coat.", "the stationmaster, a tall man in a black coat.", {"the robot", "the man"})])
def test_gorunum_sorusunda_kisi_cinsiyle_anilir(bas, ikinci, ikisi):
    """Taksicinin doğru karesinde "the driver" 0,38, "the man" 0,89 aldı. İki kişi aynı cinstense ya da cinsi yazılmamışsa meslek adı kalır; düzeltme
    metni de sorudaki adla herkesin kendi giysisini bulur."""
    sorular = [x for x in d.sahne_sorulari(f"{bas} {DUNYA}.", "He waves. Waist-up medium shot.", ikinci) if x[0] == "gorunum"]
    assert {re.search(r"the [\w ]+?(?= have| wearing)", q)[0] for _, q, _ in sorular} == ikisi
    for x in sorular:
        metin = d.onarim_metni(f"{bas} {DUNYA}.", x, ikinci)
        assert not metin or x[1].split()[-1].rstrip("?") in metin.split(".")[0]


@pytest.mark.parametrize("yer, var", [
    ("A rainy city street at night, a small noodle stall and a yellow taxi.", False), ("A night market street with paper lanterns.", False), ("An abandoned night market.", True),
    ("A narrow street, one closed food stall.", True), ("A quiet fish market.", True), ("A wooden shed, a market town far below.", True), ("A stone yard, a fruit bowl.", True)])
def test_tezgahta_satici_beklenir(yer, var):
    """Yağmurlu caddedeki çorba tezgâhının satıcısı yüzünden temiz ana kare "tek kişi" sorusunda 0,06 aldı, iki sahne de öyle elenirdi."""
    bas = f"A tall man in a brown suit. {yer}"
    for turler in ({t for t, *_ in d.ana_sorulari(bas)}, {t for t, *_ in d.sahne_sorulari(bas, "He waves. Full-body shot.")}):
        assert ("kisi" in turler) is var and {"el", "ayak", "cins"} <= turler


def test_gecen_eldiven_yalniz_kahramandan_cikarilir():
    """"Remove the white gloves from the restorer" iki kişinin de eldivenini çıkardı."""
    metin = d.onarim_metni(KADIN_USTA, ("ters", "Is the woman wearing white gloves?", False), BEKCI)
    assert metin.startswith("The woman in the mustard yellow cardigan has bare hands with natural skin. Change only her hands: take the white gloves off her. "
                            "The man in the black coat keeps his white gloves.")
    assert d.onarim_metni(KADIN_USTA, ("ters", "Is the woman wearing a grey cap?", False), BEKCI) == ""        # denenmedi: kare baştan çizilir


@pytest.mark.parametrize("bas, olay, soru", [
    (KADIN_USTA, "She kneels.", "Are there two grandfather clocks in this image?"), (KADIN_USTA, "Other clocks tick around her.", None),
    (KADIN_USTA.replace("grandfather clock", "wooden door"), "She kneels.", None), (KADIN_USTA, "She looks into the mirror.", None)])
def test_yandaki_buyuk_saat_karede_ikilenmez(bas, olay, soru):
    sorular = [q for t, q, dogru in d.sahne_sorulari(bas, f"{olay} Wide full-body shot.") if t == "iki" and not dogru]
    assert sorular == ([soru] if soru else []) and all(d.onarim_metni(bas, ("iki", q, False)) == "" for q in sorular)


@pytest.mark.parametrize("giysi, soru", [
    ("a dark green football jersey", "a dark green jersey"), ("a black tuxedo", "a black tuxedo"), ("a red tank top", "a red top"),
    ("blue scrubs", "blue scrubs"), ("a white nightgown", "a white nightgown"),
    # giysiden sonra virgülsüz fiil gelince giysi hiç sorulmuyordu; açık ceketin altındaki gömlek değil ceket sorulur
    ("a yellow shirt sitting on the top step", "a yellow shirt"), ("a long grey coat reaching his ankles", "a grey coat"),
    ("a tattered kelp-green cloak pinned at the neck", "a kelp-green cloak"), ("a black jacket open over a white shirt", "a black jacket"),
    # bunlar giysi değildir
    ("a red ribbon on top of the hat box", None), ("a jacket lining", None), ("a coat hanger", None)])
def test_giysi_adi_ve_ardindan_gelen_soz(giysi, soru):
    sorular = [q for t, q, _ in d.ana_sorulari(f"A man in his forties wearing {giysi}. A yard.") if t == "gorunum"]
    assert sorular == ([f"Is the man wearing {soru}?"] if soru else [])


def test_onarim_cumlesinde_an_yazilir():
    bas = "A tall man in his forties, oil-stained blue jacket, grey hair. A yard."
    soru = next(q for q in d.ana_sorulari(bas) if q[0] == "gorunum" and "jacket" in q[1])
    assert soru[1] == "Is the man wearing a blue jacket?" and d.onarim_metni(bas, soru).startswith("Dress the man in an oil-stained blue jacket.")


@pytest.mark.parametrize("son, sayilir", [("focus on both men", True), ("The two men laugh", True), ("Two men laugh", False), ("Three other men laugh", False)])
def test_ikisi_birden_anilinca_kisi_sayilir(son, sayilir):
    bas = "A fish seller in his fifties with a black mustache, wearing a blue apron. A quiet harbor."
    turler = {q[0] for q in d.sahne_sorulari(bas, f"He waves both arms. {son}. Medium shot.", "the tax inspector, a tall thin man of forty, wearing a brown suit.")}
    assert ({"kisi", "el"} <= turler) == sayilir and ("kisi" in turler) == sayilir


@pytest.mark.parametrize("yer, sorulur", [
    ("A tall grandfather clock stands on the left.", True), ("A captain's wheel and a barber chair.", True), ("A passenger train waits.", True), ("A soldier's helmet lies in the mud.", True),
    ("A soldier's body lies by the wall.", False), ("A painter's wife sews.", False), ("A king's guard stands at the gate.", False), ("A guard towers over the gate.", False),
    ("A tailor's dummy.", False), ("A captain's portrait hangs above.", False), ("A baker stands behind the counter.", False)])
def test_adinda_insan_gecen_esya_kisi_sayimini_kapatmaz(yer, sorulur):
    """Duvarında "grandfather clock" olan korku filminin altı sahnesinde kişi ve el sayısı hiç sorulmamıştı."""
    bas = f"A tall man in his forties with short grey hair, wearing a blue coat. A long hallway. {yer}"
    assert any(q[0] == "kisi" for q in d.sahne_sorulari(bas, "He runs. Wide full-body shot.")) == sorulur
    assert any(q[0] == "kisi" for q in d.sahne_sorulari(bas.replace(yer, ""), "He winds the grandfather clock. Medium shot."))


@pytest.mark.parametrize("kahraman, olay, sorulur", [
    ("male, mid-30s, 180 cm, lean build, short dark hair, wears a worn grey work shirt", "The man reaches for his wallet.", True),
    ("A fish seller in his fifties with a black mustache", "The man laughs.", True), ("An old lighthouse keeper with his white beard in two braids", "The man climbs the stairs.", True),
    ("A fish seller in his fifties with a black mustache", "A man laughs behind him.", False), ("A fish seller in his fifties with a black mustache", "The boy steps closer.", False),
    ("A fish seller in his fifties with a black mustache", "The woman laughs.", False), ("A ten-year-old boy with his red cap", "The man steps closer.", False),
    ("A twelve-year-old with his red cap", "The man steps closer.", False)])
def test_kahraman_sahnede_adam_diye_anilinca_kisi_sorulur(kahraman, olay, sorulur):
    assert any(q[0] == "kisi" for q in d.sahne_sorulari(f"{kahraman}. A small office with a metal desk.", f"{olay} Medium shot.")) == sorulur


@pytest.mark.parametrize("tarif, olay, sorulur", [
    ("A female boxer in her late twenties with a shaved head, wearing a purple top", "She punches. Medium shot.", True), ("A monk in his forties, his head shaved, in an orange robe", "He nods. Medium shot.", True),
    ("A female boxer in her late twenties with a shaved head, wearing a purple top", "She pulls up her hood. Medium shot.", False),
    ("A female boxer in her late twenties with a shaved head, wearing a purple top and a red cap", "She punches. Medium shot.", False),
    ("A gaunt bald man of seventy in a black coat", "He nods. Medium shot.", False), ("A man in his forties with short hair and a shaved chin", "He nods. Medium shot.", False)])
def test_kazinmis_bas_sorulur(tarif, olay, sorulur):
    bas = f"{tarif}. A stone yard."
    sorular = [q for q in d.sahne_sorulari(bas, olay) if q[0] == "gorunum" and q[1].endswith("have a shaved head?")]
    assert bool(sorular) == sorulur and all(d.onarim_metni(bas, q) == "" for q in sorular)


def test_alna_yapisan_sac_sorulur():
    assert d._gorunum("A fisherman in his fifties, brown hair plastered to his forehead, grey coat")["sac"] == "brown hair"


_VATMAN = "A retired tram driver of seventy-eight, stooped and thin, with thin white hair, wearing a dark red cardigan"
_TORUN = "the granddaughter, a girl of six with curly brown hair, wearing a pale green nightgown."


@pytest.mark.parametrize("kahraman, olay, ikinci, kac", [
    (_VATMAN, "The granddaughter lies asleep in her bed and the old man lays his palm on her forehead.", _TORUN, 2),
    (_VATMAN, "The granddaughter throws her arms around the old man's waist.", _TORUN, 2),
    (_VATMAN, "The old man sits down on the bed.", "", 1),
    (_VATMAN, "The grandson pulls his blanket up and the old man smiles.", "the grandson, a boy of six in a blue shirt.", 2),
    (_VATMAN, "He hands the old man a ticket.", "", 0),                      # adam başka biridir
    (_VATMAN, "The driver hands the old man a ticket.", "", 0),
    (_VATMAN, "An old man boards the tram and the driver nods.", "", 0),
    (_VATMAN, "The old woman takes her ticket and he nods.", "", 0),
    ("A retired teacher of seventy with short white hair", "The old woman closes the book.", "", 1),
    ("A seven-year-old in a red coat", "The old man steps closer.", "", 0)])
def test_cinsi_yazilmayan_kahraman_sahnede_adam_diye_anilir(kahraman, olay, ikinci, kac):
    """"The old man" başka biri sanılınca kişi ve el sorulmuyor, üç elli kare geçiyordu (27 Aralık)."""
    sorular = d.sahne_sorulari(f"{kahraman}. A small attic room with a round window.", f"{olay} Medium shot.", ikinci)
    assert [q[1] for q in sorular if q[0] == "kisi"] == ([d.KAC_KISI[kac]] if kac else [])
    assert [q[1] for q in sorular if q[0] == "el"] == ([2 * kac] if kac else [])


@pytest.mark.parametrize("cumle, son", [
    ("He jumps off the fallen bicycle and runs up the stone stairway, one hand on the rail.", "He runs up the stone stairway, one hand on the rail."),
    ("The granddaughter runs across the wooden floor and throws her arms around the old man's waist.", "The granddaughter throws her arms around the old man's waist."),
    ("The young princess lifts the lamp and slowly steps back.", "The young princess slowly steps back."),
    ("He lifts the bucket and the boy pulls the rope.", ""), ("She lifts the lid, the steam rises, and pulls her hand back.", ""),      # işi yapan değişiyor
    ("He climbs over rocks and waves of sand.", ""), ("He holds the ropes and hands of the climbers.", ""),                      # ad, eylem değil
    ("She breathes hard and looks straight ahead.", ""), ("He runs down the hall and stops.", ""),                              # her karede doğru çıkar
    ("He runs down the hall.", ""), ("", "")])
def test_iki_isli_cumlenin_son_isi(cumle, son):
    assert d.son_is(cumle) == son


@pytest.mark.parametrize("cumle, yalin", [
    ("The sick child reaches for the pouch with both hands.", "The child reaches for the pouch with both hands."),
    ("She carefully lays her fingertips on the cat's neck, feeling the rapid vibration.", "She lays her fingertips on the cat's neck."),
    ("He watches the descent from the cliff, shoulders dropping in sudden realization.", "He watches the descent from the cliff."),
    ("The girl watches the gull from below, her shoulders relaxing with a sudden, joyful relief.", "The girl watches the gull from below."),
    ("He pulls the bow across the strings, producing a sharp, resonant note.", "He pulls the bow across the strings."),
    ("He stands in the light, shoulders dropping as tiny birds fly up.", "He stands in the light as tiny birds fly up."),
    ("He holds the map with both hands, trembling slightly.", "He holds the map with both hands, trembling."),
    # karede görünen söz kalır
    ("A burst of water erupts from the sand, soaking the small fox.", ""), ("He runs from left to right, clutching the tightly closed box.", ""),
    ("She smiles with her eyes wide open.", ""), ("He walks in the rain with care packages.", ""), ("", ""),
    ("He watches the descent, shoulders dropping in sudden realization.", ""), ("The cat blinks slowly.", "")])      # geriye kalan her kareye uyar
def test_karede_gorunmeyen_soz_sorudan_cikar(cumle, yalin):
    """Doğru kare "the sick child", "in sudden realization" yüzünden kalıyordu: karede görünmeyen söz aranmaz (1 Ocak)."""
    assert d.yalin_is(cumle) == yalin
    assert d.baska_soz(cumle) == ([yalin] if yalin else [])


def test_iki_isin_sonuncusu_da_yalin_sorulur():
    assert d.baska_soz("He jumps off the bicycle and quickly runs up the stone stairway.") == [
        "He quickly runs up the stone stairway.", "He jumps off the bicycle and runs up the stone stairway.", "He runs up the stone stairway."]


def test_iki_isten_yalniz_sonunu_gosteren_kare_geri_cevrilmez(monkeypatch):
    """Tek kare iki işten birini gösterir: bütün cümle kalırsa son iş sorulur, geçerse ikinci soru sorulmaz (27 Aralık)."""
    torch = pytest.importorskip("torch")
    from types import SimpleNamespace

    from PIL import Image

    sorulan = []

    class Girdi(dict):
        def to(self, _):
            return self

    class Isle:
        tokenizer = SimpleNamespace(encode=lambda x, add_special_tokens: [1 if "es" in x else 0])

        def apply_chat_template(self, mesaj, **_):
            sorulan.append(mesaj[0]["content"][1]["text"])
            return Girdi()

    def model(**_):         # yalnız "He runs up" diye başlayan cümleye evet der
        return SimpleNamespace(logits=torch.tensor([[[0.0, 4.0 if '"He runs up' in sorulan[-1] else -4.0]]]))

    monkeypatch.setattr(d, "_modeller", lambda c: (Isle(), model, None, None))
    denet, kare = d.denetci_yukle("cpu"), Image.new("RGB", (704, 1280))
    sor = lambda cumle: denet(kare, [("eylem", d.EYLEM.format(cumle), True)])[0]  # noqa: E731
    assert sor("He jumps off the bicycle and runs up the stairway.") > 0.9 and len(sorulan) == 2
    assert sor("He runs up the stairway and jumps over the wall.") > 0.9 and len(sorulan) == 3
    assert sor("He jumps off the bicycle.") < 0.1 and len(sorulan) == 4


@pytest.mark.parametrize("bas, ozel, sorulur", [
    ("A small white paper boat with a tiny red flag. A narrow street after the rain.", "The boat races down the stream.", True),
    ("A blue butterfly with one torn wing. A wild meadow.", "The butterfly flies over the thistles.", True),
    ("A young red fox, lean. A pine forest.", "The fox leaps over a log.", True),
    ("A young red fox, lean. A pine forest.", "The fox watches a hunter behind the trees.", False),
    ("A red balloon with a white string. A crowded market square.", "The balloon rises.", False),
    ("A small white paper boat. A narrow street after the rain.", "A boy lifts the boat out of the water.", False),
    ("A tall man in a grey coat. A pine forest.", "He runs.", False), ("A small copper robot. A pine forest.", "The robot runs.", False)])
def test_kimsesiz_filmde_insan_sorulur(bas, ozel, sorulur):
    """Kâğıt geminin ve kelebeğin sahnesine senaryoda olmayan bir adam çizildi."""
    soru = ("kimse", d.KIMSE, False)
    assert (soru in d.sahne_sorulari(bas, ozel)) == sorulur
    assert soru not in d.sahne_sorulari(bas, ozel, "An old shepherd with a grey beard.")
    if sorulur:
        assert soru in d.ana_sorulari(bas) and 0.35 < d.ESIK["kimse"] < 0.95
        onarim = d.onarim_metni(bas, soru)
        assert onarim.startswith("Remove the person") and "clothes" not in onarim


@pytest.mark.parametrize("hayvan, sorulur", [("elephant", True), ("humpback whale", True), ("snake", True), ("octopus", True), ("hermit crab", True), ("monkey", False),
                                            ("humanoid frog", False)])
def test_kimsesiz_film_beden_cumlesi_olmayan_hayvanda_da_sorulur(hayvan, sorulur):
    bas = f"A small {hayvan} with dark eyes and a red scarf. A quiet shore."
    assert (("kimse", d.KIMSE, False) in d.sahne_sorulari(bas, "It moves along the shore.")) == sorulur
    assert ("kimse", d.KIMSE, False) not in d.sahne_sorulari(bas, "It moves toward the fisherman.")


KAHVE_PALTOLU = "A man of forty with short grey hair, wearing a brown coat. A quiet yard."


@pytest.mark.parametrize("ozel", [
    *(f"He lifts it. Key object: the box, {t} with a lid." for t in (
        "a hand-sized box", "an arm-long oar", "a man-long boat", "a man-high clock", "a hand-held lamp", "a hand-carved box", "a hand drill", "a voice recorder",
        "a newspaper with a photo of a ship", "a poster of a red racing car", "a statue-like vase")),
    "He knocks on the neighbor's door.", "He reads his father's letter.", "He turns the captain's wheel.", "He sits in the driver's seat.", "He closes the photo album.",
    "He feeds the baby elephant.", "The guard dog barks at him.", "He takes the baby turtle to the sea.",
    "He stops as the father's button, a small round polished brass button, falls from the mesh onto the sand.", "He puts on his late father's heavy wool coat.",
    "The grandfather's old fishing net hangs on the wall.", "He opens his grandmother's sewing machine."])
def test_olcu_sahipli_esya_ve_kisisiz_resim_baskasi_degildir(ozel):
    """Senaryo büyük eşyaya hep "arm-long", "man-high" yazar: o filmlerde kişi ve el sayısı hiç sorulmuyordu."""
    assert not d._baskasi(KAHVE_PALTOLU, ozel)
    assert {"kisi", "el"} <= {t for t, *_ in d.sahne_sorulari(KAHVE_PALTOLU, f"{ozel} Medium shot from the waist up.")}


@pytest.mark.parametrize("ozel", [
    "A hand reaches out of the fog.", "A pale hand grabs his sleeve.", "A voice calls him.", "He looks at a photo of his wife.", "He holds a photograph of two children.",
    "He looks at a photo of Emily.", "He studies a portrait of an old sailor.", "He looks at the photo.", "He enters the baker's shop.", "He takes his son's hand.",
    "He hugs his father-in-law.", "He meets a mother-daughter pair.", "The neighbor opens the neighbor's door.", "He looks into the hand mirror.",
    "He hands his father's letter to the clerk.", "He lifts a crying baby.", "A guard sits by the door.", "He opens his son's door and sees him asleep.",
    "He finds a soldier's helmet.", "He wraps his daughter's scarf around her.", "He grips the father's hand.", "He hears his mother's voice."])
def test_gercekten_baska_biri_olabilen_sahne_yine_sayilir(ozel):
    assert d._baskasi(KAHVE_PALTOLU, ozel)


def test_cikan_sapka_hala_basta_mi():
    """"He throws his straw hat into the air" karesinde iki şapka vardı: biri havada, biri başında."""
    ciftci = "An old farmer in his seventies wearing a straw hat and a blue checkered shirt. A green farm at sunrise."
    torun = "The granddaughter, a girl of sixteen in a yellow raincoat."
    soru = ("cikan", "Is the man wearing a hat?", False)
    assert soru in d.sahne_sorulari(ciftci, "He throws his straw hat into the air. Wide full-body shot.")
    assert soru in d.sahne_sorulari(ciftci, "He takes off his hat and hugs the granddaughter.", torun)
    for ozel in ("He walks to the gate.", "He pulls his straw hat down over his eyes.", "He throws his straw hat into the air and a cheering crowd claps."):
        assert not any(t == "cikan" for t, *_ in d.sahne_sorulari(ciftci, ozel))
    ikinci = "The brother, an old man wearing a black cap and a grey coat."            # "the man" hangisi belli değil
    assert not any(t == "cikan" for t, *_ in d.sahne_sorulari(ciftci, "He takes off his straw hat.", ikinci))
    assert d.onarim_metni(ciftci, soru) == ""


def test_iki_sozlu_turun_yavrusu_tam_adiyla_sorulur():
    """"A sea lion pup" için "Is the main character in this image a lion pup?" soruluyordu (29 Aralık)."""
    for bas, tur in (("A sea lion pup with big eyes.", "sea lion pup"), ("A mountain lion cub.", "mountain lion cub"), ("A lion cub.", "lion cub"), ("A small fox kit.", "fox kit"),
                     ("A young sea lion with brown fur.", "sea lion"), ("An old lion.", "lion"), ("A bear cub near the sea.", "bear cub")):
        assert d._tur(bas) == tur


_BABA = "the father, a tall man of fifty with a grey beard, wearing a green raincoat, black trousers and brown boots."


def test_uc_kisilik_sahnede_uc_kisi_sayilir_ve_kimse_otekinin_giysisiyle_sorulur():
    """Eskiden "exactly two people" sorulur, üçü de doğru çizilen kare elenirdi."""
    sorular = d.sahne_sorulari(_VAPURCU, "The ferry captain hugs the son and the grandmother on the deck. Wide shot.", _OGUL, "", "Film look.", _TOPUZLU_NINE)
    metin = [x[1] for x in sorular]
    assert sorular[0][0] == "eylem" and d.UC_KISI in metin and d.KAC_KISI[2] not in metin and ("el", 6, True) in sorular and ("el", 4, True) not in sorular
    assert {"Is the woman in the navy coat wearing a purple cardigan?", "Is the boy in the orange vest wearing a purple cardigan?", "Is the woman in the purple cardigan wearing an orange vest?"} <= {*metin}
    assert not any(x[0] == "gorunum" for x in sorular)                      # "Does the woman have ...": iki kadından hangisi belli değil
    ucu_ayri = d.sahne_sorulari(_VAPURCU, "The ferry captain leads the son and the father along the deck. Wide shot.", _OGUL, "", "Film look.", _BABA)
    assert {"Is the man wearing a green raincoat?", "Is the boy wearing an orange vest?"} <= {x[1] for x in ucu_ayri if x[0] == "gorunum"}


@pytest.mark.parametrize("ucuncu, olay, soru", [
    ("the brown dog, a large brown dog with floppy ears.", "The ferry captain leads the son and the dog along the deck. Wide shot.", 2), (_TOPUZLU_NINE, "All three of them walk along the deck. Wide shot.", 3),
    (_TOPUZLU_NINE, "The ferry captain leads the son and the grandmother through a crowd of passengers. Wide shot.", None)])
def test_uc_kisilik_sahnenin_kisi_sayisi(ucuncu, olay, soru):
    kisi = [x[1] for x in d.sahne_sorulari(_VAPURCU, olay, _OGUL, "", "Film look.", ucuncu) if x[0] == "kisi"]
    assert kisi == ([] if soru is None else [{2: d.KAC_KISI[2], 3: d.UC_KISI}[soru]])


@pytest.mark.parametrize("tarif,cins", [
    ("the Mira, 5-year-old girl with short brown hair", "girl"), ("the grandson, boy of eight with curls", "boy"), ("the rival, lean young man with a buzz cut", "man"),
    ("his daughter, 7, red hair", "girl"), ("his grandson Ali, a 9-year-old with freckles", "boy"), ("his son, a tall man of thirty", "man"), ("his wife Selin, grey hair", "woman"),
    ("the little princess, long hair", "girl"), ("the old uncle, grey beard", "man"), ("the bride, twenty-five", "woman"),
    # Söylemeyen, başkasınınkini söyleyen ve insan olmayan
    ("his wife Selin, holding a baby", ""), ("the captain, loved by a woman", ""), ("the nurse, with a boy's cap", ""), ("the dog, 5-year-old golden retriever", ""),
    ("the puppy, a girl's pet, brown", ""), ("the robot, 3-year-old machine", ""), ("the baker, 60-year-old, grey hair", ""), ("the season", ""),
])
def test_yan_kisinin_cinsi_botun_yazdigi_tariften_bilinir(tarif, cins):
    """b5t229ac: bot yan kişiyi "the Mira, 5-year-old girl ..." diye yazıyor; cinsi bilinmeyince denetçi "Does the Mira have short brown hair?" diye soruyordu."""
    assert d.adindan_cinsi(tarif) == cins


def test_akrabanin_adi_onu_insan_olmaktan_cikarmaz():
    assert [d._insan(x) for x in ("his wife Selin, grey hair", "the baker Hasan, grey beard", "the nurse Ayşe", "his dog Karabaş", "the ship Selin", "the robot Zorp")] == [1, 1, 1, 0, 0, 0]
    assert d.adindan_cinsi("The old woman Fatma, 80, grey hair") == "woman"


def test_ozel_adli_cocuk_denetcide_kiz_diye_sorulur():
    bas = "A man in his mid-forties, short graying hair, wearing a faded charcoal work shirt."
    s = [q for _, q, _ in d.sahne_sorulari(bas, "She pulls him toward the opening. Medium shot.", "the Mira, 5-year-old girl with short brown hair, wearing a tiny red sweater.")]
    assert "Does the girl have short brown hair?" in s and not any("the Mira" in str(q) for q in s)


_KASABA = ("A man in his late thirties, with short black curly hair, wearing a mustard yellow canvas jacket and dark blue jeans. A narrow cobbled street in an old hill town; "
           "a stone fountain on the left, a blue wooden door on the right.")
_ORGULU_KADIN = "the Elif, 24-year-old woman with a long copper braid, wearing a white linen shirt and black trousers"
_KOPEK = "the dog, a lean black and white border collie with a red collar"


def test_iki_kisi_ve_hayvan_sahnesinde_insanlar_eksiksiz_sorulur():
    olay = "He runs down the street while Elif runs behind him, and the dog bounds ahead of them. Wide shot."
    for ikinci, ucuncu in ((_ORGULU_KADIN, _KOPEK), (_KOPEK, _ORGULU_KADIN)):
        s = d.sahne_sorulari(_KASABA, olay, ikinci, "", "", ucuncu)
        assert ("kisi", "Are there exactly two people in this image?", True) in s
        assert ("gorunum", "Is the woman wearing a white shirt?", True) in s and ("gorunum", "Is the man wearing a mustard yellow jacket?", True) in s
        assert ("ikiz", "Can you see more than one dog in this image?", False) in s and ("tur", "Can you see a dog in this image?", True) in s
        assert not {"el", "ayak"} & {x[0] for x in s}         # pati el sayılabilir
        assert len(s) == len(set(s))


@pytest.mark.parametrize("olay, sorulur", [
    ("The dog digs under the step. Medium wide shot from the knees up.", True), ("He laughs while the small dog barks. Wide shot.", True),
    ("He kneels at the fountain. Wide shot.", False), ("He looks at the dog. Wide shot.", False), ("The dog licks his cheek. Close-up.", False), ("The dog sits beside him. Medium close-up.", False)])
def test_kendi_isi_olan_hayvan_karede_aranir(olay, sorulur):
    assert (("tur", "Can you see a dog in this image?", True) in d.sahne_sorulari(_KASABA, olay, _KOPEK)) is sorulur


@pytest.mark.parametrize("bas, ikinci, olay, soru", [
    (_KASABA, _ORGULU_KADIN, "He runs beside her. Wide shot.", "Does the man have braided hair?"),
    ("The girl, an eight-year-old girl with two blonde braids, wearing a yellow dress. A stone hall.", "the boy, a ten-year-old boy with messy brown hair, wearing a teal tunic", "They run. Wide shot.", "Does the boy have braided hair?"),
    (_KASABA, "the girl, a seven-year-old girl with short brown hair, wearing a red sweater", "He runs beside her. Wide shot.", None),
    ("A man with long braided hair, wearing a brown coat. A stone hall.", _ORGULU_KADIN, "He runs beside her. Wide shot.", None),
    (_KASABA, _ORGULU_KADIN, "Her braid falls over his shoulder. Wide shot.", None),
    ("A woman with short black hair, wearing a green coat. A stone hall.", _ORGULU_KADIN, "She runs beside her. Wide shot.", None)])        # "the woman" ikisi de olur
def test_orgu_oteki_kisiye_gecmis_mi(bas, ikinci, olay, soru):
    assert [x[1] for x in d.sahne_sorulari(bas, olay, ikinci) if "braided" in str(x[1])] == ([soru] if soru else [])


def test_uc_kisilik_karede_bas_ve_ayak_da_sorulur():
    """Üçüncünün adı ilk çiftin sorularında "başkası" sayıldığı için başsız gövde ve ayak hiç sorulmuyordu."""
    s = d.sahne_sorulari("A man in his early seventies with thinning white hair, wearing a dark brown wool robe. A ship workshop, sawdust on the floor.",
                         "The captain takes the ship model from the old man and smiles. Yusuf jumps with joy beside them. Full-body shot, eye level.",
                         "the Yusuf, 8-year-old boy with messy black hair, wearing a cream linen tunic", "", "", "the captain, a tall woman in her forties with dark hair, wearing a navy blue wool coat")
    assert {("kisi", "Are there exactly three people in this image?", True), ("el", 6, True), ("ayak", 6, True), ("bassiz", d.BASSIZ, True)} <= set(s)
    assert len(s) == len(set(s))


# Özel adı model bilemez: "Can you see the yellow helmet on the Deniz?" yerine cinsiyle ve giysisiyle sorulur
ITFAIYECI = "A firefighter in her early thirties, tall and athletic, short blonde hair under a yellow helmet, wearing a heavy tan turnout coat, matching trousers and black rubber boots."
DENIZ = "the Deniz, 6-year-old boy with curly black hair, wearing blue striped pajamas and bare feet."
AYLA = "the Ayla, 28-year-old woman with a short brown bob, wearing a long beige trench coat and black ankle boots."


@pytest.mark.parametrize("olay, yan, yeni", [
    ("She carries Deniz out of the house", DENIZ, "She carries the boy out of the house"),
    ("Deniz's hand slips as little Deniz cries", DENIZ, "The boy's hand slips as the little boy cries"),
    ("She calls her son Deniz from the wet street near Deniz", DENIZ, "She calls her son from the wet street near the boy"),
    ("The woman runs across the wet street toward Ayla, waving", AYLA, "The woman runs across the wet street toward the other woman, waving"),
    ("She hugs the dog", "the dog, a small white terrier.", "She hugs the dog"),
    ("She hugs Karabas", "the Karabas, a big black dog with a red collar.", "She hugs the dog"),
    ("She waves to Deniz", "the Deniz, a tall figure in a grey cloak.", "She waves to Deniz")])          # cinsi belli değil
def test_ozel_ad_denetciye_cinsiyle_sorulur(olay, yan, yeni):
    assert d._adi_kim(olay, ITFAIYECI, yan) == yeni


def test_uc_kiside_ayni_cinsten_ikinci_ad_kalir():
    assert d._adi_kim("Deniz pulls Mert away", ITFAIYECI, DENIZ, "the Mert, 7-year-old boy in a green coat.") == "The boy pulls Mert away"


def test_ozel_adli_yan_kisinin_sorulari():
    s = [x[1] for x in d.sahne_sorulari(ITFAIYECI, "She carries Deniz out of the house in her arms. A wide shot, static camera.", DENIZ, son="Real live-action drama film frame.")]
    assert 'Does this image show what this sentence describes? "She carries the boy out of the house in her arms."' in s
    assert "Can you see the yellow helmet on the boy in the blue striped pajamas?" in s and not any("the Deniz" in str(x) for x in s)
    s = [x[1] for x in d.sahne_sorulari(ITFAIYECI, "She runs toward Ayla. A wide shot, static camera.", AYLA, son="Real live-action drama film frame.")]
    assert "Is the other woman wearing a beige trench coat?" in s and not any("Ayla" in str(x) for x in s)


def test_uc_kisilik_sahnede_adlar_cinsiyle_sorulur():
    s = d.sahne_sorulari(ITFAIYECI, "She lifts Deniz while Karabas barks. A wide shot, static camera.", DENIZ, son="Real live-action drama film frame.", ucuncu="the Karabas, a big black dog with a red collar.")
    assert s[0][1] == 'Does this image show what this sentence describes? "She lifts the boy while the dog barks."'


# On bir konunun metin provası (31 Aralık): bebek, domuz yavrusu, robot ya da kurt olan karede kişiler hiç sayılmıyordu
@pytest.mark.parametrize("tarif, bebek", [
    ("the baby, a 6-month-old baby wrapped in a yellow blanket.", True), ("the Ali, 8-month-old baby boy with dark curls, wearing a white romper.", True),
    ("A newborn baby, wrapped in white cloth.", True), ("the baby, a sleeping baby in a wicker basket.", True),
    ("the baby, a newborn elephant calf.", False), ("A baby seal with white fur.", False), ("the baby seal, a white seal pup.", False),
    ("A young mother holding her baby.", False), ("the baby doll, an old doll.", False), ("A baby dragon with green scales.", False), ("Two babies in a crib.", False)])
def test_bebek_insan_sayilir_yavru_hayvan_sayilmaz(tarif, bebek):
    assert k.bebek(tarif) == bebek and d._insan(tarif) == int(bebek)


def _sorular(bas, ozel, yan):
    return d.sahne_sorulari(bas, ozel, yan, son="Real live-action drama film frame.")


@pytest.mark.parametrize("bas, ozel, yan, soru", [
    ("An old man of seventy-two, bald, wearing a grey cardigan.", "He lifts the baby out of the cradle. A wide shot, static camera.", "the baby, a 6-month-old baby wrapped in a yellow blanket.", 2),
    ("Two twin sisters of eight, thin, wearing green overalls.", "They chase the piglet across the mud. A wide shot, static camera.", "the piglet, a small pink piglet with a black spot.", 2),
    ("An astronaut, a man of forty with a short beard, wearing a white spacesuit.", "He digs in the red soil while the rover watches. A wide shot, static camera.", "the rover, a small six-wheeled robot.", 1),
    ("A grey wolf with a torn left ear and yellow eyes.", "The hunter kneels and opens the trap with both hands. A medium wide shot from the side.", "the hunter, a bearded man of fifty, wearing a brown fur coat.", 1)])
def test_bebekli_hayvanli_robotlu_sahnede_insan_sayilir(bas, ozel, yan, soru):
    s = _sorular(bas, ozel, yan)
    assert ("kisi", d.KAC_KISI[soru], True) in s and ("bassiz", d.BASSIZ, True) in s


@pytest.mark.parametrize("bas, ozel, yan", [
    ("A grey wolf with a torn left ear.", "The wolf looks back at the hunter from the trees. A wide shot, static camera.", "the hunter, a bearded man of fifty, wearing a brown fur coat."),      # avcı kadrajda olmayabilir
    ("A grey wolf with a torn left ear.", "The hunter strokes its head. A close-up shot.", "the hunter, a bearded man of fifty, wearing a brown fur coat."),
    ("A man of forty, wearing a white coat.", "He repairs the android. A wide shot, static camera.", "the android, a humanoid robot with a smooth white face.")])        # insana benzer, kişi sayılabilir
def test_kisi_sayisi_belirsizse_sorulmaz(bas, ozel, yan):
    assert "kisi" not in {x[0] for x in _sorular(bas, ozel, yan)}


def test_cinsi_belli_olmayan_ozel_ad_isiyle_sorulur():
    emre = "the Emre, 19-year-old soldier with a shaved head, wearing a torn khaki uniform."
    assert d.isinden(emre) == "soldier" and d.isinden("the Deniz, a tall figure in a grey cloak.") == ""
    s = [x[1] for x in _sorular("A surgeon, a woman of forty with a black bun, wearing a white coat.", "She bandages Emre on the table. A wide shot, static camera.", emre)]
    assert 'Does this image show what this sentence describes? "She bandages the soldier on the table."' in s and not any("Emre" in str(x) for x in s)


OGLAN = "A 10-year-old boy with messy short black hair, wearing a cobalt blue t-shirt."
OTEKI_OGLAN = "the second boy, a 10-year-old boy with curly blonde hair, wearing a striped yellow shirt."
DEDE = "the old man, a man of seventy with wispy white hair, wearing a beige cardigan."


def test_iki_oglana_cogul_soz_baska_cocuk_sayilmaz():
    olay = "He steps back from the window, the second boy beside him. The old man smiles at the boys from the doorway. A wide shot, static camera."
    s = d.sahne_sorulari(OGLAN, olay, OTEKI_OGLAN, son="Real live-action drama film frame.", ucuncu=DEDE)
    assert ("kisi", d.UC_KISI, True) in s
    assert ("kisi", d.KAC_KISI[2], True) in _sorular(OGLAN, "He kneels with the second boy. The children laugh. A wide shot, static camera.", OTEKI_OGLAN)


@pytest.mark.parametrize("olay, yan", [
    ("The boys laugh at him and the old man. A wide shot, static camera.", DEDE), ("The other boys laugh at the second boy. A wide shot, static camera.", OTEKI_OGLAN),
    ("Two of the boys laugh at the second boy. A wide shot, static camera.", OTEKI_OGLAN)])
def test_baska_cocuklar_varsa_kisi_sayilmaz(olay, yan):
    assert "kisi" not in {x[0] for x in _sorular(OGLAN, olay, yan)}


@pytest.mark.parametrize("olay,ikinci,hayvan", [
    ("He lowers the flashlight. The cat, a small ginger tabby cat with soft fur, approaches him. Medium wide shot.", "", "a cat"),
    ("The old horse slowly pulls the cart. Wide shot.", "", "a horse"), ("A crow lands on the railing. Full-body shot.", "", "a crow"),
    ("He kneels. The dog runs to him. Medium wide shot from the knees up.", "the dog, a brown dog", "a dog"),
    ("The dog tags clink on his chest. Wide shot.", "", ""), ("The horse cart rolls by. Wide shot.", "", ""), ("The fish market opens. Wide shot.", "", ""),
    ("The cat's fur glows. Wide shot.", "", ""), ("The bird sings on the sill. Close-up of the face.", "", "")])
def test_karakter_diye_yazilmayan_hayvan_da_karede_aranir(olay, ikinci, hayvan):
    """Terk edilmiş hastane senaryosu: korkulan sesin kaynağı kediydi, yan karakter diye yazılmadığı için karede olmadığı sorulmuyordu."""
    s = d.sahne_sorulari("A man in his late 40s, short salt-and-pepper hair, wearing a dark navy jacket. An old hospital corridor.", olay, ikinci)
    assert [x[1] for x in s if x[0] == "tur"] == ([d.NESNE.format(hayvan)] if hayvan else [])


CIRAK_KIZ = "the granddaughter, an 8-year-old girl with a red ribbon in her hair, wearing a yellow dress."
ESEK = "the donkey, a small grey donkey with a woven saddle blanket."
COMLEKCI = "A 68-year-old potter, a man with a short white beard, wearing a brown linen shirt and a leather apron."
GENIS = " A medium wide shot, static camera."


@pytest.mark.parametrize("bas, olay, yanlar, isler", [
    (COMLEKCI, "The donkey stops at the foot of the stairs and lowers its head. The granddaughter strokes the donkey's neck.", (CIRAK_KIZ, ESEK), ["The granddaughter strokes the donkey's neck."]),
    (COMLEKCI, "The donkey stops at the foot of the stairs. He tightens the leather strap.", (CIRAK_KIZ, ESEK), ["He tightens the leather strap."]),
    # "He" iki erkekten hangisi, belli değil
    (COMLEKCI, "The donkey stops at the foot of the stairs. He tightens the leather strap.", (DEDE, ESEK), []),
    (COMLEKCI, "He carries the jars. The apprentice boys run toward the barrel from the right side of the frame.", ("the apprentice boys, two 12-year-old boys in grey aprons",), ["The apprentice boys run toward the barrel."]),
    (OGLAN, "The old man lifts the lid. Yusuf jumps with joy beside them.", ("the Yusuf, a 9-year-old boy with curly hair, wearing a red vest.", DEDE), ["The other boy jumps with joy beside them."]),
    # Aynı kişinin art arda iki işi, yüzündeki iş ve ilk cümlede zaten sorulan iş yeniden sorulmaz
    (COMLEKCI, "He ties the rope to the ring. He pulls the rope with both hands.", (CIRAK_KIZ,), []),
    (COMLEKCI, "He ties the rope to the ring. The granddaughter smiles at the old donkey.", (CIRAK_KIZ, ESEK), []),
    (COMLEKCI, "He ties the rope while the granddaughter strokes the donkey. The granddaughter lifts the red ribbon.", (CIRAK_KIZ, ESEK), []),
    (COMLEKCI, "He ties the rope to the ring. The donkey's saddle blanket slides to the ground.", (CIRAK_KIZ, ESEK), [])])
def test_yandakinin_kendi_cumlesindeki_isi_de_sorulur(bas, olay, yanlar, isler):
    """15.00 provası: ikinci cümlede torun eşeğin boynunu okşar; yalnız ilk cümle sorulduğu için okşamayan torun geçiyordu."""
    s = [x[1] for x in d.sahne_sorulari(bas, olay + GENIS, yanlar[0], son="Real live-action drama film frame.", ucuncu=yanlar[1] if len(yanlar) > 1 else "") if x[0] == "eylem"]
    assert s[1:] == [d.EYLEM.format(x) for x in isler]


def test_yandakinin_isi_yakin_planda_sorulmaz():
    olay = "He ties the rope to the ring. The granddaughter strokes the donkey's neck. Close-up of his face, static camera."
    assert sum(x[0] == "eylem" for x in d.sahne_sorulari(COMLEKCI, olay, CIRAK_KIZ)) <= 1


@pytest.mark.parametrize("sac, soru", [
    ("short black hair with a few gray strands", "short black hair streaked with gray"),
    ("short dark hair streaked with silver", "short dark hair streaked with gray"),
    ("short black hair graying at the temples", "short black hair streaked with gray"),
    ("black hair, with some grey streaks at the temples", "black hair streaked with gray"),
    ("shoulder-length brown hair with a single white streak", "shoulder-length brown hair streaked with white"),
    ("short graying hair with a thin beard", "short graying hair"),
    ("long black hair with white flowers", "long black hair"),
    ("short white hair", "short white hair")])
def test_akli_sac_akiyla_sorulur(sac, soru):
    """Kemal'in "short black hair with a few gray strands" saçı yalnız siyah soruldu: dört portre elendi, akı kaybolan sahne seçildi (31 Aralık)."""
    tarif = f"A man in his late thirties, sturdy build, dark brown eyes, {sac}, wearing a long brown wool coat."
    assert ("gorunum", f"Does the man have {soru}?", True) in d.yuz_portre_sorulari(tarif)


def test_elden_ele_gecen_esya_cocugun_yuzunu_ortuyor_mu_sorulur():
    dede, oglan, kaptan = "A man in his early seventies, lean, with a short white beard.", "the Yusuf, an 8-year-old boy with messy black hair.", "the captain, a tall woman in her forties with dark hair."
    gemi = "the wooden ship model, a hand-carved sailing ship model with one red sail."
    soru = ("bas", d.ORTULEN_YUZ.format("boy"), False)

    def sor(olay, *yan):
        return d.sahne_sorulari(dede, olay, yan[0], gemi, "", *yan[1:])
    verir = "The captain takes the ship model from the old man and smiles. Yusuf jumps with joy beside them. Medium wide shot, slow push-in."
    assert sor(verir, oglan, kaptan).count(soru) == sor(verir, kaptan, oglan).count(soru) == 1
    assert soru in sor("The old man hands the ship model to Yusuf. Waist-up medium shot, both faces in the frame.", oglan)
    assert soru not in sor(verir, kaptan) and soru not in sor("The old man walks along the pier with Yusuf. Medium wide shot.", oglan)
    assert soru not in sor("Yusuf throws the ship model into the air and it lands on his head. Medium wide shot.", oglan)
    assert soru not in sor("Yusuf hides behind the ship model. The old man smiles. Medium wide shot.", oglan)           # yüzünü olay örtüyor
    assert soru not in sor(verir, oglan, "the friend, a 9-year-old boy with red hair.")                                 # hangi oğlan belli değil
    # Ölçülen kareler: örtülen en az 0,35, görünen en çok 0,13 "evet"
    assert 1 - .35 < d.ESIK["bas"] < 1 - .13


def test_adiyla_yazilan_yan_karakter_de_cocuktur():
    assert all(map(k.cocuk_mu, ("the Yusuf, an 8-year-old boy with black hair", "the Yusuf, 8-year-old boy with black hair", "the boy, a boy of seven", "the little grandson, a boy of seven")))
    assert not any(map(k.cocuk_mu, ("the Emre, a 19-year-old soldier", "the Elif, a tall woman with a girl of six")))


def test_kucaga_kalkan_cocuk_hayvanin_sirtinda_mi_sorulur():
    """Dedenin kucağına aldığı çocuk keçinin sırtında çizildi (15:00 videosu, 31 Aralık); hayvana bindirilene sorulmaz."""
    adam, oglan, keci = "A man in his late thirties with short black hair, wearing a brown wool coat.", "the grandson, a boy of eight with light brown hair.", "the goat, a sturdy white goat."

    def sor(olay, *yan):
        return [x for x in d.sahne_sorulari(adam, olay, *yan[:1], "", "", *yan[1:]) if "sitting on" in str(x[1])]
    beklenen = [("bas", d.KUCAKTAKI.format("boy", "goat"), False)]
    for olay in ("He lifts the grandson into his arms, the goat standing beside them. Medium wide shot.", "He scoops the boy up in his arms while the goat bleats. Medium wide shot."):
        assert sor(olay, oglan, keci) == beklenen, olay
        assert sor(olay, oglan) == beklenen, olay
    for olay in ("He lifts the boy up onto the goat. Medium wide shot.", "He lifts the boy high and sets him on the back of the horse. Medium wide shot.", "He lifts the boy into his arms. Medium wide shot.",
                 "He lifts the plank while the goat waits. Medium wide shot.", "He picks the boy up from the ground and the boy rides the donkey. Medium wide shot."):
        assert not sor(olay, oglan), olay
    assert not sor("He lifts the goat into his arms. Medium shot.", keci)


def test_agizda_cikan_cop_sorulur():
    """Yüz yakından çizilirken paltonun yaka ucu adamın dudaklarında bir çöpe döndü (31 Aralık)."""
    adam, oglan, keci = "A man in his late thirties with short black hair, wearing a brown wool coat.", "the grandson, a boy of eight with light brown hair.", "the goat, a sturdy white goat."

    def sor(olay, *yan, bas=adam):
        return [x for x in d.sahne_sorulari(bas, olay, *yan[:1], "", "", *yan[1:]) if "lips" in str(x[1])]
    erkek, cocuk = ("bas", d.AGIZDAKI.format("man", "his"), False), ("bas", d.AGIZDAKI.format("boy", "his"), False)
    kaldirir = "He lifts the boy up in both arms while the goat stands beside them. Medium wide shot, slow push-in."
    assert sor(kaldirir, oglan) == sor(kaldirir, oglan, keci) == [erkek, cocuk]
    assert sor("She opens the letter. Waist-up medium shot.", bas="A woman in her forties with red hair, full lips and a green dress.") == [("bas", d.AGIZDAKI.format("woman", "her"), False)]
    # Ağzıyla iş yapan, sırtı dönük, çok uzaktaki ve yüzü örtülü kişiye, insan olmayana sorulmaz
    for olay in ("He plays the flute by the fire. Medium shot.", "He bites into an apple. Medium shot.", "He blows on the embers. Medium shot.", "He walks away from the camera. Medium wide shot.",
                 "He opens the gate, seen from behind.", "He crosses the field. Extreme wide shot."):
        assert not sor(olay), olay
    assert not sor("He opens the gate. Medium shot.", bas="An old man with a white beard and a wooden pipe, wearing a blue coat.")
    assert not sor("It crosses the yard. Medium shot.", bas="A white goat with two short horns.")
    assert sor("He rocks the baby. Medium shot.", "the Ali, a baby boy in a yellow romper.") == [erkek]                      # bebeğin eli hep ağzındadır


@pytest.mark.parametrize("tarif, sorulan", [
    ("the grandmother, a woman of seventy with a wrinkled face, wearing a white headscarf.", [("yas", d.YAS.format("older than 50"), True)]),
    ("A potter of sixty-four, a man with short grey hair.", [("yas", d.YAS.format("older than 50"), True)]),
    ("the soldier, a man of thirty with a black mustache.", [("orta", d.YAS.format("older than 50"), False)]),
    ("A girl of twenty with braids.", [("yas", d.YAS.format("younger than 35"), True)]),
    ("the officer, a tall man of fifty with grey hair.", []), ("the grandson, a boy of seven.", []),
    ("A captain of twenty ships with a red coat.", []), ("A woman in the city of sixty bridges, wearing red.", [])])
def test_isimden_sonra_yazilan_yas_da_sorulur(tarif, sorulan):
    """"a woman of seventy" yazan ninenin genç çizildiği hiç sorulmuyordu (21.00 provası, 31 Aralık)."""
    assert d._yas_sorulari(tarif) == sorulan


def test_kisa_sactaki_ip_sorulur():
    """31 Aralık 21:00 videosu: yakın plandaki çocuğun saçında mavi, ip gibi halkalar vardı."""
    oglan = "A young boy, about ten, short messy black hair, wearing a linen shirt."

    def sor(olay, bas=oglan, *yan):
        return [x for x in d.sahne_sorulari(bas, olay, *yan) if "string or a wire" in str(x[1])]
    assert sor("He slides his fingers along the planks. A close-up of the face.") == [("islak", d.SACTAKI_IP.format("boy"), False)]
    assert sor("He looks up. Medium shot.", "A man in his late thirties with short black hair, wearing a brown wool coat.") == [("islak", d.SACTAKI_IP.format("man"), False)]
    # Örgülü, uzun ve örtülü saça, saçına bir şey takılana, sırtı dönük ve uzaktakine, insan olmayana sorulmaz
    for bas in ("A woman of forty with short brown hair, wearing a coat.", "A man in his thirties with long black hair, wearing a coat.", "An old man with grey hair, wearing a wool cap and a coat.",
                "A young boy, about ten, black hair tied with a red ribbon.", "A white goat with short hair."):
        assert not sor("He looks up. Medium shot.", bas), bas
    for olay in ("Dry leaves fall on him as he looks up. Medium shot.", "He crosses the field. Extreme wide shot.", "He walks away from the camera. Medium wide shot."):
        assert not sor(olay), olay


def test_kayigi_iten_kisi_kayigin_icinde_mi():
    """Aynı video: "He shoves the massive boat" sahnesinde çocuk kayığın içinde duruyordu (0,79); kıyıda itenler 0,08 ve 0,17."""
    oglan, dede = "A young boy, about ten, short black hair, wearing a linen shirt.", "the grandfather, a man of seventy with a white beard, wearing a blue wool coat."
    olay = n.agir_is(f"{oglan} He shoves the massive boat forward. Three-quarter front tracking shot.").removeprefix(f"{oglan} ")
    soru = ("eylem", "Is the boy standing inside a boat?", False)
    assert soru in d.sahne_sorulari(oglan, olay) and soru in d.sahne_sorulari(oglan, olay, dede)
    assert d.sahne_sorulari(oglan, olay, dede, "", "", "the farmer, a man of forty with a black mustache, wearing a green vest.").count(soru) == 1
    assert d.onarim_metni(oglan, soru) == ""                                       # yerinde düzeltilmez, baştan çizilir
    assert soru not in d.sahne_sorulari(oglan, "He stands in the boat and waves. Medium shot.")


@pytest.mark.parametrize("cumle, sayilir", [
    ("The dark silhouette of the train emerges from the mist in the background.", True), ("The silhouette of a tall pine tree stands behind him.", True),
    ("The silhouette of a man stands on the platform.", False), ("A silhouette waits on the platform.", False)])
def test_esyanin_karaltisi_ikinci_kisi_degildir(cumle, sayilir):
    """Çanakkale provası (31 Aralık): trenin karaltısı yüzünden trene koşan çocuğun kaç kişi, kaç el, çocuk mu yetişkin mi olduğu hiç sorulmuyordu."""
    turler = {t for t, *_ in d.sahne_sorulari(f"A boy of ten with dark hair, wearing a grey coat. {DUNYA}.", f"He runs toward the platform. {cumle} Medium wide shot.")}
    assert ({"kisi", "cocuk"} <= turler) is sayilir


@pytest.mark.parametrize("dunya, olay, sayilir", [
    ("Interior of a dim cobbler workshop with wooden shelves.", "He lifts a red shoe.", True), ("A striped fortune teller tent stands on the left.", "He lifts a red shoe.", True),
    ("A quiet stone street.", "The shaded side of his face is softly lit by reflected light.", True), ("A quiet stone street.", "He lifts a red shoe. Photorealistic, natural light.", True),
    ("A quiet stone street.", "He sees his face reflected in the window.", False), ("A cobbler stands in the workshop.", "He lifts a red shoe.", False)])
def test_yerin_adi_ve_isik_sozu_baska_kisi_degildir(dunya, olay, sayilir):
    """Kunduracının atölyesinde geçen dört sahnede ve Diyojen'in yansıyan ışıkla aydınlanan yüzünde kişi ile el hiç sayılmıyordu."""
    turler = {t for t, *_ in d.sahne_sorulari(f"A man in his thirties with short dark hair, wearing a grey coat. {dunya}", f"{olay} Medium wide shot.")}
    assert ({"kisi", "el"} <= turler) is sayilir


@pytest.mark.parametrize("cumle, sayilir", [
    ("The cat's eyes half-open, revealing deep amber pupils.", True), ("He draws a line with the wooden ruler.", True), ("His muddy trainers splash through the puddle.", True),
    ("A tin soldier falls from the shelf.", True), ("The sled's runners cut the snow.", True), ("The husky pulls hard, the runners scraping over the ice.", True), ("The runners pass her in the park.", False),
    ("He takes off his hat and fans it.", True), ("The fans cheer for him.", False), ("The black queen falls over on the chess board.", True),
    ("The pupils listen to the lesson.", False), ("A soldier falls to the ground.", False), ("The old queen looks at him.", False), ("The runner passes him.", False)])
def test_kisi_adina_benzeyen_esya_baska_kisi_degildir(cumle, sayilir):
    """197. deneme (31 Aralık): kedinin "deep amber pupils"i öğrenci sanıldı, kadının sahnesinde kişi sayısı hiç sorulmadı."""
    turler = {t for t, *_ in d.sahne_sorulari(f"A man in his thirties with short dark hair, wearing a grey coat. {DUNYA}.", f"He walks slowly. {cumle} Medium wide shot.")}
    assert ({"kisi", "el"} <= turler) is sayilir


def test_kabin_adi_verilen_esyada_gorunen_kap_sorulur():
    """"the medicine, a small dark brown leather pouch": doğru çizilmiş keseye "the medicine" sorulunca 0,01-0,10 çıkıyor, kare boşuna yeniden çiziliyordu (1 Ocak)."""
    ilac = "the medicine, a small rectangular dark brown leather pouch, worn at the edges"
    assert d.portre_sorulari(ilac) == [("nesne", "Can you see a small rectangular dark brown leather pouch in this image?", True)]
    assert d.cift_sorulari("A man in a coat.", "He holds the medicine.", ilac) == [("cift", "Are there two small rectangular dark brown leather pouches in this image?", False)]
    for nesne, ad in (("the mail bag, a worn brown leather mail bag with a brass buckle", "the mail bag"), ("the plant, a tiny green seedling in a glass jar", "the plant"),
                      ("the seeds, a small, round, dented tin of seeds", "the seeds"), ("the heavy steel axe, a large, arm-long tool", "the heavy steel axe"), ("the brass bell", "the brass bell"),
                      ("the milk bucket, a dented tin bucket with a wire handle", "the milk bucket"), ("the old map, a torn paper map", "the old map"), ("the father's letter", "the father's letter"),
                      # kimin olduğu ve kaybolduğu karede görünmez: doğru düğme 0,53, tarifiyle 0,94
                      ("the father's button, a small round polished brass button, scratched", "a small round polished brass button"), ("the lost key, a long rusty iron key", "a long rusty iron key")):
        assert d.portre_sorulari(nesne) == [("nesne", f"Can you see {ad} in this image?", True)]


@pytest.mark.parametrize("kahraman", ["A small elephant wearing a captain's hat.", "A chimpanzee wearing a small astronaut suit without a helmet.", "A frog in a tiny doctor's coat.", "A monkey with a soldier's helmet.",
                                      "A round hamster chef wearing a white chef hat.", "A panda monk in a robe.", "A frog detective in a trench coat.",
                                      "A tiny mouse knight in silver armor.", "A penguin captain with a yellow beak."])
def test_insan_kiligindaki_hayvan_kisi_sayilmaz(kahraman):
    """"astronaut", "captain" hayvanın giysisini anlatır: "Is there exactly one person?" doğru kareyi düşürüyordu (1 Ocak)."""
    tur = {s[0] for s in d.sahne_sorulari(f"{kahraman} A wooden ship deck.", "It presses a big red button.")}
    assert not tur & {"kisi", "cins"}


@pytest.mark.parametrize("kahraman", ["A lion tamer in his 40s wearing a red coat.", "A boy in a dinosaur costume.", "A wolf warrior in a fur cloak.",
                                      "A dog trainer in a red cap.", "A fish market cook in an apron.", "A horse-faced teacher in a grey suit.", "A crane operator in an orange vest."])
def test_hayvanla_calisan_ve_hayvan_kiligindaki_insan_kisi_sayilir(kahraman):
    assert d._insan(kahraman) == 1


def test_oglak_cocuk_degildir():
    assert d._insan("the kid, a tiny white baby goat.") == 0 and d._insan("the kid, a 7-year-old boy.") == 1 and d._insan("the kid, a young goat herder.") == 1


@pytest.mark.parametrize("olay, sorulur", [
    ("He ties the rope to the iron bollard with a sailor's knot.", True), ("He holds a shepherd's crook.", True), ("He opens an old captain's chest.", True),
    ("He puts on the captain's hat.", False), ("He shakes the sailor's hand.", False), ("He holds a sailor's hand.", False)])
def test_meslegin_adini_tasiyan_esya_kisi_degildir(olay, sorulur):
    """"a sailor's knot" denizci sayılıyor, o sahnede kişi ve el hiç sorulmuyordu (1 Ocak)."""
    sorular = d.sahne_sorulari("A man in his 50s, short grey beard, wearing a navy sweater and black trousers.", olay + " Medium shot, eye-level.")
    assert any(x[0] == "kisi" for x in sorular) is sorulur


def test_tek_kisilik_masa_ve_asansordeki_yabanci_baskasi_degildir():
    """213. ve 215. provalar (1 Ocak): "single-person wooden table" ile "comfort from the stranger" yüzünden kişi ve el hiç sorulmuyordu."""
    terzi = "An elderly man in his 70s, wearing a grey wool coat. Interior of a tailor shop. The empty single-person wooden table stands on the left."
    kadin, yasli = "A woman in her late 20s, wearing a green silk blouse. Interior of an elevator.", "the old man, an elderly man in his 70s, wearing a navy sweater."
    soru = "She leans her head against the old man's shoulder, seeking comfort from {} stranger. Medium shot."
    salon = "A young woman in her early 20s, wearing a red jersey. Interior of a basketball arena, bright white spectator seating in the background."
    assert not d._baskasi(salon, "She dribbles the basketball. Medium shot.")
    assert not d._baskasi(terzi, "He sews a small piece of fabric. Medium shot.") and not d._baskasi(kadin, soru.format("the"), yasli)
    assert d._baskasi(kadin, soru.format("a"), yasli) and d._baskasi(kadin, "The stranger looks at her. Medium shot.")


def test_yavru_hayvan_turuyle_sorulur():
    """"the cub, a tiny fluffy snow leopard cub": türü virgülden sonra yazar; karede olup olmadığı hiç sorulmuyordu (1 Ocak)."""
    yavru = "the cub, a tiny fluffy snow leopard cub."
    sorular = d.sahne_sorulari("A snow leopard, thick grey fur. A snowy cliff.", "The cub slips, the big cat grabs it. Medium wide shot, eye-level.", yavru)
    assert d._tur(yavru) == "snow leopard cub" and ("tur", d.NESNE.format("a snow leopard cub"), True) in sorular
    assert d._tur("the kid, a young boy of eight.") == d._tur("the baby, a 6-month-old baby in a blanket.") == ""


def test_ikizler_ve_yeni_evliler_kendileridir():
    ikiz = "Two brothers, 8-year-old twin boys with curly red hair, both wearing blue overalls. A dusty attic."
    assert not d._baskasi(ikiz, "The twins push the lid open. Both kids laugh.") and d._baskasi(ikiz, "A man opens the door.")
    assert not d._baskasi("A bride, a woman in her 20s, wearing a white dress. A village square.", "The newlyweds dance.", "the groom, a man in his 20s, wearing a dark blue suit.")
    for ikisi in ("The elderly couple sit side by side.", "The two of them dance slowly.", "Both of them laugh.", "The pair of them wave."):
        assert not d._baskasi("A bride, a woman in her 20s, wearing a white dress. A village square.", ikisi, "the groom, a man in his 20s, wearing a dark blue suit."), ikisi


def test_giysisinden_bilinen_meslek_kahramanin_kendisidir():
    bas = "A woman in her 40s, curly black hair, wearing a white doctor's coat and blue trousers. A log cabin."
    anne = "the mother, a woman in her 30s, brown hair, wearing a grey shawl."
    assert not d._baskasi(bas, "The mother hugs the doctor.", anne) and d._baskasi(bas, "The mother hugs the nurse.", anne)


@pytest.mark.parametrize("olay", ["The child claps.", "The kid jumps over the puddle."])
def test_tek_cocuk_kahraman_cocuk_diye_anilinca_sayilir(olay):
    bas = "A 10-year-old girl, brown hair, wearing a red coat. A workshop."
    assert not d._baskasi(bas, olay) and d._baskasi(bas, "Another child claps.")


def test_iki_yaslinin_birlikte_anilmasi_baska_kisi_degildir():
    bas, yan = "An elderly man in his 70s, wearing a green sweater. A workshop.", "the old friend, an elderly man in his 70s, wearing a cap."
    assert not d._baskasi(bas, "Both elders laugh. The two old friends hug.", yan)


def test_kiz_kardes_ikinci_kopek_sayilmaz():
    """"He and his sister follow the dog": "sister" hayvanın kardeşi sanılıp tek köpek sorusu düşüyordu (1 Ocak)."""
    bas, kiz, kopek = "A man in his 30s, wearing a beige shirt. A maze of stone alleys.", "the sister, a woman in her 20s, wearing a white blouse.", "the dog, a scruffy brown terrier."
    sorular = [s[1] for s in d.sahne_sorulari(bas, "He and his sister follow the dog through the alley.", kiz, "", "", kopek) if s[0] == "ikiz"]
    assert sorular == ["Can you see more than one dog in this image?"]
    assert not [s for s in d.sahne_sorulari(bas, "The dog plays with another dog.", kiz, "", "", kopek) if s[0] == "ikiz"]


@pytest.mark.parametrize("olay, baskasi", [
    ("The coach puts a hand on the boy's shoulder and points at the goal.", False), ("The coach throws an arm around him.", False), ("He holds out a hand to the coach.", False),
    ("A hand lands on his shoulder.", True), ("He holds a hand.", True), ("The two footballers hug.", False), ("The two friends laugh.", False), ("The siblings chase the goat.", False),
    ("He waves to the friends.", True), ("The two soldiers look at him.", True)])
def test_elini_uzatan_ve_ikisi_baskasi_degildir(olay, baskasi):
    """"The coach puts a hand on his shoulder": sahipsiz el sanılıp kişi, el ve ayak soruları hiç sorulmuyordu (1 Ocak)."""
    bas, koc = "A footballer, a teenage boy of sixteen, wearing a red jersey. A muddy pitch.", "the coach, a man in his 50s, wearing a navy tracksuit."
    assert d._baskasi(bas, olay, koc) is baskasi


def test_satranc_tasi_ve_yenidogan_baskasi_degildir():
    """"He moves the knight": taş şövalye, "the newborn" başka bir bebek sanılıp kişi ve el soruları düşüyordu (1 Ocak)."""
    usta, oglan = "An old chess player, a man in his 80s, wearing a cardigan. A park with stone chess tables.", "the boy, a 9-year-old boy, wearing a green hoodie."
    assert not d._baskasi(usta, "He moves the knight and leans back.") and not d._baskasi(usta, "The boy knocks over the king and laughs.", oglan)
    assert d._baskasi("A farmer, a man in his 40s, wearing a shirt. A castle yard.", "The knight rides toward him.")
    bebek, baba, anne = "A newborn baby, chubby cheeks, wrapped in a white blanket. A hospital room.", "the father, a man in his 30s, wearing a shirt.", "the mother, a woman in her 30s, wearing a gown."
    sorular = d.sahne_sorulari(bebek, "The three of them lie on the bed, the newborn asleep between the father and the mother. Wide shot, eye-level.", baba, "", "", anne)
    assert {"kisi", "el"} <= {x[0] for x in sorular}
    assert "kisi" in {x[0] for x in d.sahne_sorulari(bebek, "The whole family laughs. Wide shot, eye-level.", baba, "", "", anne)}


def test_discinin_aynasi_kisi_sorusunu_dusurmez():
    disci, cocuk = "A dentist, a woman in her 30s, wearing a light blue tunic.", "the boy, a boy of eight, wearing jeans."
    assert not d._baskasi(disci, "The boy sits in the chair, she looks at his teeth with a small mirror.", cocuk)
    assert d._baskasi(disci, "She looks at the boy in the mirror.", cocuk)


def test_ikiye_kirilan_esya_iki_tane_sanilmaz():
    bas, kaykay = "A boy of fifteen, wearing a yellow t-shirt. A skate park.", "the skateboard, a worn wooden skateboard with red wheels."
    assert d.cift_sorulari(bas, "He rolls down the ramp on his skateboard.", kaykay)
    for olay in ("The skateboard snaps in two.", "He holds the two halves of the skateboard.", "The skateboard breaks apart.", "He saws the skateboard in half."):
        assert not d.cift_sorulari(bas, olay, kaykay), olay
    assert d.cift_sorulari(bas, "He falls in the grass with his skateboard.", kaykay)


@pytest.mark.parametrize("tarif, yapma", [
    ("the teddy bear, a brown teddy bear with one button eye.", True), ("the bear, a stuffed bear.", True), ("the cat, a porcelain cat.", True), ("the horse, a white rocking horse.", True),
    ("the horse, an iron grey horse.", False), ("the dog, a small white toy poodle.", False), ("the cat, a black cat sitting on a rocking chair.", False), ("the bear, a huge brown bear.", False)])
def test_oyuncak_ayi_gercek_ayi_sanilmaz(tarif, yapma):
    """"The teddy bear hugs the robot" filminde metin "a real living bear covered in fur" istiyordu (1 Ocak)."""
    assert d.k._yapma(tarif) == yapma
    assert bool(d.k.gercek_beden(tarif)) == (not yapma and "poodle" not in tarif)
    assert d._insan("A gingerbread man with icing buttons.") == 0


def test_cikarilan_yagmurluk_ustunde_aranmaz():
    """Aynı karede hem "yağmurluk giyiyor mu: hayır" hem "mavi yağmurluk giyiyor mu: evet" soruluyordu (1 Ocak)."""
    kiz, tilki = "A girl of nine, red curly hair, wearing a blue raincoat and yellow rubber boots. A forest path.", "the fox, a small injured red fox."
    def yagmurluk(olay):
        return [x[2] for x in d.sahne_sorulari(kiz, f"{olay} Medium wide shot, eye-level.", tilki, "", "Film look.") if "raincoat" in str(x[1]) and x[0] in ("cikan", "gorunum")]
    assert yagmurluk("She wraps the fox in her raincoat.") == [False]
    assert yagmurluk("She feeds the fox.") == [True]


def test_tahta_cocuk_gercek_cocuk_sayilmaz():
    tahta = "the wooden boy, a wooden puppet boy with a long nose."
    assert d._insan(tahta) == 0 and d.k.makine_mi(tahta)
    assert d._insan("the wood carver's boy, a boy of six in a red coat.") == 1
    assert "in the middle of its face" not in d.k._makine("x", "the teddy bear, a brown teddy bear with one button eye.")



@pytest.mark.parametrize("bas, olay, ikinci, nesne", [
    ("A chess player, a girl of ten, blonde hair, wearing a yellow sweater. A park with stone tables.", "She moves her queen and smiles.", "", ""),
    ("A glassblower, a man in his 50s, wearing a leather apron. A hot workshop.", "The glass horse slips from his hand and shatters on the floor.", "", "the glass horse, a small blue glass horse."),
    ("A glassblower, a man in his 50s, wearing a leather apron. A hot workshop.", "He holds the horse up to the light.", "", "the horse, a small blue glass horse.")])
def test_satranc_tasi_ve_cam_at_kisi_sayimini_bozmaz(bas, olay, ikinci, nesne):
    """Uydurma filmler (1 Ocak): vezir ikinci kişi, cam at patili hayvan sanılıyordu."""
    sorular = d.sahne_sorulari(bas, f"{olay} Wide full-body shot, eye-level.", ikinci, nesne, "Film look.")
    assert ("el", 2, True) in sorular and ("ayak", 2, True) in sorular and any(x[0] == "kisi" for x in sorular) and not any(x[0] == "tur" for x in sorular)


@pytest.mark.parametrize("olay, var", [
    ("The dog follows the girl through the puddles.", True), ("The dog sits beside the girl.", True), ("The dog jumps into the girl's arms.", True), ("The girl runs.", True),
    ("The dog waits for the girl at the door.", False), ("The dog sniffs the girl's shoe.", False)])
def test_hayvanin_yanindaki_kisi_sayilir(olay, var):
    sorular = d.sahne_sorulari("A street dog, a scruffy brown dog with one white ear. A rainy alley.", f"{olay} Wide full-body shot, eye-level.", "the girl, a girl of six, wearing a red raincoat.", "", "Film look.")
    assert any(x[0] == "kisi" for x in sorular) is var


def test_pelus_ayinin_patisi_ve_okuz_arabasi_eskisi_gibi():
    assert d._biblosuz("a plush brown bear, a wooden ox cart, an iron grey horse") == "a plush brown bear, a wooden ox cart, an iron grey horse"


def test_kovalanan_tavsan_karede_aranir():
    """Uydurma film (1 Ocak): "The fox chases the rabbit" sahnesinde tavşanın olup olmadığı sorulmuyordu."""
    def tur(olay):
        return [x[1] for x in d.sahne_sorulari("A fox, a red fox with a white-tipped tail. A snowy forest.", f"{olay} Wide full-body shot, eye-level.", "the rabbit, a small white rabbit.", "", "Film look.") if x[0] == "tur"]
    assert tur("The fox chases the rabbit between the trees.") == ["Can you see a rabbit in this image?"] and tur("The fox looks for the rabbit.") == []


@pytest.mark.parametrize("tarif, kisi", [("A gladiator, a man in his 30s, wearing a leather skirt and a bronze shoulder guard.", 1), ("A boxer, a man, wearing red shorts and a white mouth guard.", 1),
                                         ("the jester, a young woman with a painted face, wearing a green costume with bells.", 1),
                                         ("the model, a young athlete, wearing a white cloth around his waist.", 1), ("the scout, an old hunter dog.", 0),
                                         ("A man with a dog and a guard.", 0), ("A soldier and a nurse, both smiling.", 0)])
def test_omuzluk_muhafiz_boyali_yuz_ikinci_kisi_sayilmaz(tarif, kisi):
    """"a bronze shoulder guard" (uydurma film, 1 Ocak): gladyatör insan sayılmıyor, kişi, el ve ayak soruları hiç sorulmuyordu."""
    assert d._insan(tarif) == kisi


@pytest.mark.parametrize("hayvan", ["elephant", "monkey", "bat", "dolphin", "wolf"])
def test_yanda_tur_cumlesi_olmayan_hayvan_varken_de_kisiler_sayilir(hayvan):
    """Fil, maymun ya da yarasa üçüncü karakterken kişi sayısı sorulmuyor, "Two people and one real living ..." cümlesi yazılmıyordu (uydurma macera filmi, 1 Ocak)."""
    bas, olay = "A river ranger, a man in his 50s, wearing brown boots, a green shirt and khaki trousers. A wide river.", f"The boy points at the {hayvan} and the ranger laughs. Medium wide shot, eye-level."
    oglan, ucuncu = "the boy, a ten-year-old boy, wearing white sneakers, a red shirt and blue shorts.", f"the {hayvan}, a young grey {hayvan}."
    sorular = d.sahne_sorulari(bas, olay, oglan, "", "Real live-action film frame.", ucuncu)
    assert ("kisi", d.KAC_KISI[2], True) in sorular
    assert f"one real living {hayvan}" in k.sahne_promptu(bas, olay, "Real live-action film frame.", k.KIMLIK, oglan, "", (), ucuncu)


@pytest.mark.parametrize("tarif, beklenen", [("the elephant, a young grey elephant.", True), ("the monkey, a small brown monkey.", True), ("the monkey, a wind-up toy monkey.", False), ("the robot, a small robot.", False),
                                             ("the boy, a ten-year-old boy.", False), ("the wolf, a lean grey wolf.", True)])
def test_canli_hayvan(tarif, beklenen):
    assert k.canli_hayvan(tarif) is beklenen


def test_benzetmedeki_cocuk_ve_kizin_annesi():
    """"It cries like a child" benzetmedir; "Her mother waves from a small island" on iki yaşındaki kızın kendisi değildir, kişi sayısı sorulmaz (1 Ocak)."""
    bas = "An old lighthouse keeper, a man of 80, wearing a navy sweater. A rocky island."
    assert not d._baskasi(bas, "The seal cries like a child.", "the seal, a grey baby seal.")
    assert d._baskasi(bas, "A child cries.", "the seal, a grey baby seal.")
    kiz = "A girl of twelve, black bob, wearing a red raincoat. A harbor town."
    assert d._baskasi(kiz, "Her mother waves from a small island.", "the captain, an old man, wearing a navy coat.")
    assert d.adindan_cinsi("A medieval baker's son, eleven years old, flour in his brown hair, wearing a patched tunic.") == "boy"
    usta = "A chess master, a man in his 70s, wearing a grey suit. A smoky café."
    assert d._baskasi(usta, "He lifts her onto the table and everybody claps.", "the girl, a girl of ten, wearing a sailor dress.")


def test_benzetmedeki_ogrenci_karede_sayilmaz():
    """"He hides the trumpet behind his back like a schoolboy" (hastanedeki yaşlı asker, 1 Ocak): benzetmedeki çocuk yüzünden kişi, el ve ayak soruları düşüyordu."""
    bas = "A nurse, a woman in her twenties, wearing a light blue uniform dress and white shoes. A hospital corridor at night."
    asker = "the soldier, a thin man in his nineties with a grey beard, wearing striped pajamas and brown slippers"
    assert not d._baskasi(bas, "The nurse puts a finger to her lips. He hides the trumpet behind his back like a schoolboy.", asker)
    assert d._baskasi(bas, "The nurse puts a finger to her lips. A schoolboy stands at the door.", asker)


def test_isigin_yansidigi_su_birikintisi_ayna_sayilmaz():
    """ "Light mirrors in the puddles" (77-6, 1 Ocak): ayna sanılınca kişi sorusu düşüyordu."""
    bas = "A teenage boy of sixteen, tall and lanky, dark skin, short hair, wearing an orange jersey, black shorts and white sneakers."
    ozel = "The boy throws the ball at the hoop. Light mirrors in the puddles. Wide shot, eye-level, static shot, the whole body in the frame."
    sorular = [s for s in d.sahne_sorulari(bas, ozel, "", "", "", "")]
    assert any(t[0] == "kisi" for t in sorular), sorular
    aynali = ozel.replace("Light mirrors in the puddles.", "He looks at his reflection in the mirror.")
    assert not any(t[0] == "kisi" for t in d.sahne_sorulari(bas, aynali, "", "", "", ""))


def test_kaygan_tastaki_kova_kaybolmus_sayilmaz():
    """ "climbs over the slippery rocks with the bucket" (78-3, 1 Ocak): "slip" sözü yüzünden elindeki kova hiç sorulmuyordu."""
    kova = "the bucket, a yellow plastic bucket with a white handle."
    assert d._nesne_sorulari("She climbs over the slippery rocks with the bucket pressed to her belly.", kova)
    assert not d._nesne_sorulari("The bucket slips from her hand.", kova)


def test_kucuk_kopek_filmdeki_yavru_kopektir():
    yan = "the puppy, a shivering brown puppy with one white paw."
    assert "The puppy sniffs" in k._es_adiyla("A boy of seven with black curly hair. The puppy barks. The little dog sniffs at the hand.", yan).replace("little ", "")


def test_viking_caginda_yabanci_aranmaz():
    """ "in the Viking age" (79-6, 1 Ocak): çağın adı bir insan sanılıyor, kişi sorusu düşüyordu."""
    bas = "A girl of twelve, two thick red braids, wearing a brown leather tunic, woolen trousers and fur boots. A stormy beach in the Viking age."
    assert not d._baskasi(bas, "The girl smiles.")
    assert d._baskasi(bas.replace("in the Viking age", "full of Vikings"), "The girl smiles.")


def test_sarisin_adam_ve_kirmizi_yelekli_rakiptir():
    yan = "the rival, a muscular man in his thirties with a blond ponytail, wearing a red running vest, white shorts and blue running shoes."
    bas = "A marathon runner in his late twenties, short black hair, wearing a green running vest and black shorts. Second character: " + yan
    assert "pulls the rival up" in k._es_adiyla(f"{bas} He pulls the blond man up.", yan)
    assert "The rival grabs his thigh" in k._es_adiyla(f"{bas} The man in the red vest grabs his thigh.", yan)
    assert "the man in the green vest" in k._es_adiyla(f"{bas} She waves at the man in the green vest.", yan)


def test_sarilan_battaniye_de_sorulur():
    assert d._GIYDIRILEN_CUMLE.match("The son is wrapped in the soft blue blanket.")["liste"] == "soft blue blanket"


def test_ucurumdan_cikan_el_arkadasinindir():
    """ "A yellow boot appears below the edge, then a hand in a grey glove" (80-7, 1 Ocak): yabancı sayılınca kişi ve el soruları düşüyordu."""
    bas = "A mountaineer in his mid-forties, wearing a red down jacket, black snow pants and orange climbing boots. A steep icy ridge."
    yan = "the partner, a woman in her thirties with a long black braid, wearing a green down jacket, grey snow pants and yellow climbing boots."
    ozel = "A yellow boot appears below the edge, then a hand in a grey glove. He grabs her wrist."
    assert not d._baskasi(bas, ozel, yan)
    assert d._baskasi(bas, "A hand lands on his shoulder.", "")


def test_kromdaki_yansima_ayna_prens_de_oglan_cocugudur():
    """Motorcu ve saraydaki prens (81. tur, 1 Ocak): "the chrome mirrors the last light" ve "the boy" başkası sanılıp kişi sorusu düşüyordu."""
    bas = "A biker in her early fifties, short silver hair, wearing a black leather jacket, blue jeans and heavy black boots. A lonely desert road at dusk."
    assert not d._baskasi(bas, "The chrome mirrors the last light.")
    assert not d._baskasi(bas, "Her dark glasses mirror the window.")
    assert d._baskasi(bas, "In the cracked mirror the old man smiles.")
    prens = "A young prince of eleven, slight, dark wavy hair, wearing a turquoise silk tunic, white trousers and golden slippers. A palace balcony at night."
    assert d._cinsi(prens) == "boy" and not d._baskasi(prens, "The boy stuffs the letter into his sleeve.")
    assert d._cinsi("A prince of Persia, tall, wearing a blue cloak.") == ""
    penguen = "A small emperor penguin with fluffy grey down, a black head and a white face. A vast ice shelf."
    assert not d._baskasi(penguen, "The chick slides down her arm and runs toward its mother.")
    assert d._baskasi(penguen, "The chick runs toward a woman.")


def test_kapiyi_itenin_eli_kapida_mi():
    """cy4ya4ut (1 Ocak): adam açık kemerin önünde torununu itti, kare bütün sorulardan geçti."""
    bas = "A man in his late sixties, short white hair, wearing a long dark brown wool coat. A street."
    torun = "the grandson, a boy of about ten, wearing a light blue shirt."
    yalniz = "He leans hard into the shut wooden castle door, his back to the camera, his shoulder and both palms pressed flat on it. Medium wide shot from behind."
    ikisi = "The man and the grandson stand side by side right at the shut wooden castle door with their backs to the camera, pushing with all their weight. Medium wide shot from behind."
    soru = ("itis", "Is the man facing a closed door with his hands on it?", True)
    assert d.sahne_sorulari(bas, yalniz).count(soru) == 1 and d.sahne_sorulari(bas, ikisi, torun).count(soru) == 1
    assert d.sahne_sorulari(bas, ikisi, torun, ucuncu="the dog, a brown dog with short fur.").count(soru) == 1
    assert d.onarim_metni(bas, soru, torun) == ""          # kare baştan çizilir
    assert d.ESIK["itis"] == 0.70 and not any(q[0] == "itis" for q in d.sahne_sorulari(bas, "He leans against the door and eats an apple. Medium shot."))
    assert ("itis", "Is the woman facing a closed door with her hands on it?", True) in d.sahne_sorulari("A woman in her forties, wearing a red coat. A street.", yalniz.replace("He", "She").replace("his", "her"))


def test_telsizden_gelen_ses_kisi_sorusunu_dusurmez():
    """86. tur (1 Ocak): "A voice crackles from the receiver" diyen sahnede ses başkası sanılıp kişi sorusu düşüyordu; "the lad" çocuk kahramanın kendisidir."""
    kasif = "A polar explorer in her late thirties, red braid, wearing a dark blue parka, black snow trousers and grey fur boots. A cracked ice field."
    turler = {t for t, *_ in d.sahne_sorulari(kasif, "A voice crackles from the radio. The explorer raises the antenna. Medium shot, eye-level, static shot.")}
    assert "kisi" in turler
    assert "kisi" not in {t for t, *_ in d.sahne_sorulari(kasif, "A voice answers from the dark. A man steps out of the tent. Medium shot, eye-level, static shot.")}
    ulak = "A messenger boy of about thirteen, black hair, wearing a red tunic and straw sandals. A rope bridge over a canyon."
    assert "kisi" in {t for t, *_ in d.sahne_sorulari(ulak, "The lad leans on the railing and laughs. Medium shot, eye-level, static shot.")}


@pytest.mark.parametrize("ad", "shoebill cassowary okapi tapir capybara wallaby ibex chamois kudu wildebeest caribou bobcat serval marmot gopher marten wolverine aardvark warthog baboon gibbon pangolin quetzal".split())
def test_az_bilinen_hayvan_da_hayvandir(ad):
    """Sazlıktaki pabuçgaga ve kervansaraydaki marmot (1 Ocak): listede olmayan hayvan yanındaki kişiyle sayılıyor ya da kişi sorusu düşüyordu."""
    yan = f"the {ad}, a small grey {ad} with dark eyes."
    assert k.canli_hayvan(yan)
    sorular = d.sahne_sorulari("A fisherman of sixty, white hair, wearing a red shirt, blue trousers and brown boots.", f"The fisherman kneels on the bank. The {ad} looks at him.", yan)
    assert [s[1] for s in sorular if s[0] == "kisi"][0].startswith("Is there exactly one person")


_KUYUCU = "A boy of ten, slight build, dark brown eyes, short tousled chestnut hair, wearing a faded linen shirt and worn brown leather boots. Interior of a stone well chamber."
_KUYU_ELI = ("itis", "Is the boy holding a bucket in his hands?", True)


@pytest.mark.parametrize("olay, sorulur", [
    ("He lifts the wooden bucket with both arms, pulling the hemp rope upward.", True), ("The boy carries the heavy wooden bucket up the steps.", True), ("He tips the bucket with both hands over the puppy.", True),
    ("He lifts the bucket with a long pole.", False), ("He carries the bucket on his head.", False), ("He lifts the lid off the bucket.", False), ("He lifts the bucket's lid.", False),
    ("He looks at the bucket and lifts his hand.", False), ("The dog carries the bucket.", False), ("He raises the bucket by its rope.", False)])
def test_kaldirilan_esya_gercekten_elinde_mi(olay, sorulur):
    """Kuyudaki çocuk (1 Ocak, 21:00): "He lifts the wooden bucket" karesinde kova asılıydı, elinde ip vardı; kare 0,93 ile geçti, klip eksik kovayı dışarıdan uçurdu."""
    assert (_KUYU_ELI in d.sahne_sorulari(_KUYUCU, f"{olay} Medium wide shot, eye level.")) is sorulur
    assert _KUYU_ELI not in d.sahne_sorulari(_KUYUCU, f"{olay} Extreme close-up of his face.")
    assert d.ESIK["itis"] == 0.70 and d.onarim_metni(_KUYUCU, _KUYU_ELI) == ""


def test_yandaki_kisinin_elindeki_de_sorulur():
    nine, kopek = "the grandmother, a tiny old woman with a white bun, wearing a black dress and black shoes.", "the dog, a brown dog with one white ear."
    olay = "The grandmother holds the lantern high. The boy waits. Medium wide shot, eye level."
    soru = ("itis", "Is the grandmother holding a lantern in her hands?", True)
    assert soru in d.sahne_sorulari(_KUYUCU, olay, nine) and soru in d.sahne_sorulari(_KUYUCU, olay, nine, ucuncu=kopek)
    assert not any(q[0] == "itis" for q in d.sahne_sorulari("Two boys of ten, wearing linen shirts. A well.", "They lift the bucket. Medium wide shot."))


@pytest.mark.parametrize("olay, cizim", [("He pours water over the trembling puppy", 1), ("He falls", 4)])
def test_benzerligi_dusuk_kare_denetlenmeden_kalmaz(tmp_path, monkeypatch, olay, cizim):
    """Kuyudaki çocuk (1 Ocak, 21:00): köpek kadraja girince dört doğru kare 0,13-0,24 ile elendi, hiçbiri denetlenmedi, videoya "metne uyum -1.0" ile biri girdi. Köpekli sahnede alt sınır
    aranmaz; ötekinde dört deneme de sorulur, metne en çok uyan seçilir."""
    film, puanlar = [f"{ADAM}. {DUNYA}. {x}. Epic film look." for x in ("He runs", olay)], {107: 0.7, 108: 0.9, 109: 0.8, 110: 0.75}

    def denet(g, q):
        return [0.9 if x[0] != "eylem" or cizim == 1 else puanlar.get(g.info["tohum"], 0.9) for x in q]
    sonuc, tohumlar = _ciz(monkeypatch, denet, film, tmp_path, puan=0.2)
    assert len([t for t in tohumlar if 107 <= t < 150]) == cizim
    assert sonuc["uyum"][1] > 0 and sonuc["gecmeyen"][1] == ("" if cizim == 1 else "benzerlik")


def test_sahneye_giren_hayvan_ana_karede_olmayandir():
    assert k.giren_hayvan("A boy of ten. A well.", "He pours water over the trembling puppy. Medium shot.") and k.giren_hayvan("A boy of ten. A well.", "Two dogs bark.")
    assert not k.giren_hayvan("A boy of ten. A dog sleeps by the well.", "He pats the dog.") and not k.giren_hayvan("A boy of ten. A well.", "He lifts the bucket.")


def test_resim_masasi_kisi_sorusunu_dusurmez():
    """Porselen ressamı (1 Ocak): "painting table" duvardaki resim sanılınca karede kaç kişi var diye sorulmuyordu."""
    bas = "A Ming dynasty porcelain painter of nineteen, a slim young man with a topknot, wearing a grey robe and brown cloth shoes. A porcelain workshop. A painting table stands on the left."
    yan, olay = "the master, an old woman with a bent back and white hair, wearing a dark green robe and brown cloth shoes.", "The painter sits at the painting table. The master stands behind the painter. Medium wide shot."
    assert any(q[0] == "kisi" for q in d.sahne_sorulari(bas, olay, yan))


def test_bronz_hindi_canlidir():
    """"Bronze turkey" bir hindi soyudur (1 Ocak); "a bronze eagle" heykel kalır."""
    assert k.canli_hayvan("the turkey, a big bronze turkey with a red wattle.") and not k.canli_hayvan("the eagle, a big bronze eagle with open wings.")


@pytest.mark.parametrize("dunya", [
    "A misty rice terrace at sunrise, mirrored water, and a bamboo hut.",
    "A pearl diver's wooden dhow on a turquoise gulf. The mast rises on the left, the baskets of oysters crowd the right.",
    "A smoky Viking forge, glowing coals, and racks of axes.",
])
def test_dunya_sozu_kisi_sorusunu_dusurmez(dunya):
    """162-166. tur, 2 Ocak: durgun su ayna, "crowd the right" kalabalık, "Viking forge" bir Viking sanılıyor, filmin bütün kişi ve el soruları düşüyordu."""
    bas = "A man in his forties, lean, black beard, wearing a white shirt, grey trousers and brown sandals. "
    assert "kisi" in {x[0] for x in d.sahne_sorulari(bas + dunya, "He waits. Medium wide shot, side view.")}
    assert "kisi" not in {x[0] for x in d.sahne_sorulari(bas + "A square. Spectators crowd the left.", "He waits. Medium wide shot, side view.")}


@pytest.mark.parametrize("olay,yabanci", [
    ("The cabin boy claps a hand over his mouth.", False), ("He holds a hand out.", False), ("He cups a hand around his ear.", False), ("He dips a hand into the water.", False),
    ("A hand grabs his collar.", True), ("He feels a hand on his shoulder.", True), ("He holds a hand.", True),
])
def test_agzina_goturdugu_el_baskasinin_degildir(olay, yabanci):
    """"claps a hand over his mouth" (gemi aşçısı ve miço, 2 Ocak): kişi ve el soruları sessizce düşüyordu."""
    from otonom_denetci import _baskasi

    assert bool(_baskasi("A tugboat cook of forty-six, wearing an apron.", olay, "the cabin boy, a boy of sixteen, wearing a yellow raincoat.")) == yabanci


def test_golge_ve_kalip_eli_kisi_degildir():
    """"A guard's shadow slides across the wall" (hücredeki dövmeci), "slips the glove onto a wooden hand" (eldivenci, 2 Ocak): kişi ve el soruları sessizce düşüyordu."""
    from otonom_denetci import _baskasi

    bas = "A glove maker of fifty-eight, wearing a charcoal wool dress."
    for olay in ("A guard's shadow slides across the wall.", "She slips the glove onto a wooden hand.", "She sets the ring on a porcelain hand."):
        assert not _baskasi(bas, olay, "")
    assert _baskasi(bas, "A guard slides across the wall.", "")


def test_kendini_yelpazeleyen_kadin_ve_bekleyen_yaylar_kisi_sorusunu_dusurmez():
    """"The lady fans herself by the door" (Murano'da cam ustası), "where two others already wait" (yay ustası, 2 Ocak): seyirci ve başka insanlar sanılınca kişi sorusu hiç sorulmuyordu."""
    bas = "A man in his fifties, grey ponytail, wearing a black turtleneck, a leather apron, and grey jeans. A narrow workshop, and a gas flame."
    for olay in ("He fans the coals.", "He hangs it on the nail, where two others already wait.", "He fans himself by the door.", "There is a child's pencil mark on it.", "He leans out and nods to somebody below.",
                 "A voice reads names, one after another.", "A voice from the radio reads names.", "A tiny painted horseman appears on the egg under the tip.", "The shadows of the painted riders begin to gallop over the wall."):
        assert not d._baskasi(bas, olay), olay
    assert d._baskasi(bas, "He waves at the fans."), "gerçek seyirci"


@pytest.mark.parametrize("olay", [
    "He ties the thin stem to its support, his knuckles swollen, his fingertips patient.",
    "He rubs the pot with a cloth, his gaze lost in the curved reflection."])
def test_sabirli_parmak_hasta_degil_bakirdaki_parilti_ayna_degil(olay):
    """Orkideli kadın ve bakır cezve (2 Ocak): "fingertips patient" hastane hastası, "the curved reflection" ayna sanılıyor, kişi sorusu düşüyordu."""
    assert "kisi" in {x[0] for x in d.sahne_sorulari(f"{ADAM}. {DUNYA}.", f"{olay} Medium close-up.")}
    assert "kisi" not in {x[0] for x in d.sahne_sorulari(f"{ADAM}. {DUNYA}.", "He washes the patient. Medium close-up.")}


def test_yeni_tokmak_ikinci_tokmaktir():
    bas = f"{ADAM}. {DUNYA}."
    tokmak = "the mallet, a heavy wooden mallet bound in iron."
    assert "cift" not in {x[0] for x in d.sahne_sorulari(bas, "He stares at the mallet while the smith holds out a new mallet.", "", tokmak)}
    assert "cift" in {x[0] for x in d.sahne_sorulari(bas, "He raises the mallet.", "", tokmak)}


def test_viking_kuzeyi_yer_adidir():
    """"A longhouse in the Viking north" (203. tur): yer adı ikinci kişi sanılıyor, filmin bütün kişi ve el soruları düşüyordu."""
    for yer in ("A longhouse in the Viking north.", "A village in Viking country.", "A harbor in the Viking age."):
        assert not d._baskasi(f"{ADAM}. {yer}", "He smiles."), yer
    for yer in ("A guard lands on the roof.", "The captain stands south of town."):
        assert d._baskasi(f"{ADAM}. {yer}", "He smiles."), yer


def test_kalabalik_tren_gari_vagon_doludur():
    """"A crowded train yard at sunset, freight cars on the left" (203-205. tur): kalabalık vagonlarındır, filmin bütün kişi soruları düşüyordu."""
    assert not d._baskasi(f"{ADAM}. A crowded train yard at sunset.", "He smiles.")
    assert d._baskasi(f"{ADAM}. A crowded train station at sunset.", "He smiles.")


@pytest.mark.parametrize("olay", ["He steps back to judge it.", "He sits down to guard the fire.", "He carefully bends to guide the rope.", "He guards the small fire.", "He stays up to nurse the lamb."])
def test_meslek_adli_fiil_ikinci_kisi_degildir(olay):
    """"She steps back to judge it" (208. tur): yargıç ikinci kişi sanılıyor, kişi ve el soruları düşüyordu."""
    assert "kisi" in {x[0] for x in d.sahne_sorulari(f"{ADAM}. {DUNYA}.", f"{olay} Medium shot.")}
    for baskasi in ("He hands it to the judge.", "He waves to the guard.", "He follows the guide."):
        assert d._baskasi(f"{ADAM}. {DUNYA}.", baskasi), baskasi


def test_robotlu_uc_kisilik_sahnede_iki_insan_sayilir():
    """Hurdacı, çocuk ve robotu (208. tur): çocuk başkası sanılıyor, karede kaç kişi olduğu hiç sorulmuyordu."""
    robot, cocuk = "the robot, a small round robot with one blue eye and little metal arms.", "the boy, a boy of nine, wearing a yellow raincoat."
    for ikinci, ucuncu in ((robot, cocuk), (cocuk, robot)):
        s = d.sahne_sorulari(f"{ADAM}. {DUNYA}.", "The boy throws himself on his knees beside it. Wide shot.", ikinci, "", "", ucuncu)
        assert ("kisi", d.KAC_KISI[2], True) in s
    s = d.sahne_sorulari(f"{ADAM}. {DUNYA}.", "The boy waves. Wide shot.", "the android, a humanoid robot with a smooth white face.", "", "", cocuk)
    assert ("kisi", d.KAC_KISI[2], True) not in s


@pytest.mark.parametrize("yer, olay, ikinci, sorulur", [
    ("a wide mirror on the left", "He wipes the chair with a cloth. Medium wide shot.", "", True),
    ("a wide mirror on the left", "He strokes the cat. Medium wide shot.", "the cat, a fat orange cat with green eyes", True),
    ("a wide mirror on the left", "He shaves the old man. Medium wide shot.", "the old man, a man in his seventies, white beard, wearing a grey coat", False),
    ("a wide mirror on the left", "He shaves a customer. Medium wide shot.", "", False),
    ("a wide mirror on the left", "He looks into the mirror. Close-up of the face.", "", False),
    ("a wide window on the left", "He wipes the chair with a cloth. Medium wide shot.", "", False)])
def test_aynali_odada_yansima_sayilmadan_tek_kisi_sorulur(yer, olay, ikinci, sorulur):
    """Aynalı odada kişi hiç sayılmıyordu. 15 çizimde (2 Ocak) iki gerçek adam en çok 0,11, aynada yansıyan tek kişi orta ve geniş planda en az 0,59 verdi."""
    bas = f"A man in his thirties, lean, short brown hair, wearing a teal shirt and beige trousers. A narrow barbershop, {yer}, a red chair on the right."
    sorular = d.sahne_sorulari(bas, olay, ikinci)
    assert (("ikiz", d.AYNADA_TEK, True) in sorular) is sorulur and 0.11 < d.ESIK["ikiz"] < 0.59
    assert not d.onarim_metni(bas, ("ikiz", d.AYNADA_TEK, True), ikinci)          # kişi silinmez, kare başka tohumla yeniden çizilir


@pytest.mark.parametrize("yer, olay, ikinci, soru", [
    ("a grey stone statue of a king on a pedestal on the left", "He tips a tin bucket onto the cobbles. Medium wide shot.", "", "HEYKELDEN_BASKA_TEK"),
    ("a bronze statue on the left", "He climbs onto the pedestal and hugs the statue. Medium wide shot.", "", "HEYKELDEN_BASKA_TEK"),
    ("six framed photographs of people on the wall", "He sits down at the piano. Medium shot.", "", "DUVARDAKINDEN_BASKA_TEK"),
    ("old photographs of soldiers hanging on the back wall", "He sits down at the piano. Medium shot.", "", "DUVARDAKINDEN_BASKA_TEK"),
    ("a faded fresco of a woman and an angel on the left wall", "He brushes dust from a small bowl. Medium shot.", "", "RESIMDEKINDEN_BASKA_TEK"),
    ("three mannequins in white lace gowns on the left", "He takes a long white veil off the rail. Medium wide shot.", "", "MANKENDEN_BASKA_TEK"),
    ("three mannequins in white lace gowns on the left", "The customer takes a long white veil off the rail. Medium wide shot.", "", ""),
    ("a grey stone statue of a king on the left", "He hands the bucket to the boy. Medium wide shot.", "the boy, a boy of ten, black hair, wearing a green shirt", ""),
    ("a grey stone statue of a king on the left", "A customer walks in. Medium wide shot.", "", ""),
    ("a grey stone statue of a king on the left", "He looks up. Close-up of the face.", "", "")])
def test_heykel_ya_da_duvardaki_fotograf_varken_tek_kisi_sorulur(yer, olay, ikinci, soru):
    """Dünyada heykel ya da duvarda fotoğraf varsa kişi hiç sayılmıyordu. 12 çizimde (2 Ocak) tek kişi en az 0,73 ve 0,78, iki kişi en çok 0,10 ve 0,01 verdi."""
    bas = f"A man in his sixties, wiry, short silver beard, wearing a red flat cap, a white shirt, and dark blue trousers. An old quiet room, {yer}, stacked traps on the right."
    sorular = [s for t, s, _ in d.sahne_sorulari(bas, olay, ikinci) if t == "ikiz" and "not counting" in s]
    assert sorular == ([getattr(d, soru)] if soru else []) and 0.10 < d.ESIK["ikiz"] < 0.73, sorular


def test_mekanda_yazan_tezgahin_adi_kimse_degildir():
    """"The goat springs onto the coppersmith's stall" (Mostar, 216. tur): bakırcı kareye girmez, kişi sorusu düşüyordu."""
    bas = "A woman in her thirties, athletic, tan skin, short black hair, wearing a green jacket, grey trousers, and yellow boots. A narrow bridge street, a coppersmith's stall on the left, a stone parapet on the right."
    assert not d._baskasi(bas, "The goat springs onto the coppersmith's stall. Medium wide shot.", "the goat, a small brown goat")
    assert d._baskasi(bas, "The coppersmith waves from the stall. Medium wide shot.") and d._baskasi(bas, "She walks into the baker's shop. Medium wide shot.")


def test_arac_aynasi_kisi_sorusunu_dusurmez():
    """"A taxi interior at night, a rearview mirror above" (2 Ocak): avuç kadar cam kimseyi çoğaltmaz."""
    bas = "A man in his thirties, lean, short brown hair, wearing a teal shirt and beige trousers. A narrow taxi interior at night, a rearview mirror above."
    assert {"kisi", "el"} <= {x[0] for x in d.sahne_sorulari(bas, "He grips the steering wheel. Medium shot.")}


@pytest.mark.parametrize("yer,yabanci", [("A frozen fjord in the age of the Vikings has a longship locked in the ice.", False), ("Pink dawn, the sky mirrored underfoot.", False), ("A Viking shipyard by a grey fjord.", False),
                                         ("A hall full of Vikings.", True), ("A room with a tall mirror.", True)])
def test_cagin_adi_ve_gokyuzunun_yansimasi_kimseyi_gostermez(yer, yabanci):
    assert d._baskasi(f"A man in his forties, scarred, wearing a mail shirt and boots. {yer}", "") is yabanci


def test_yikik_panoda_yuz_yoktur_kisi_sorulari_dusmez():
    """245. tur: "a collapsed billboard" geçen çatıda filmin bütün kişi soruları düşüyordu; üstünde yüz olabilen panoda yine sorulmaz."""
    tek = lambda yer: {x[0] for x in d.sahne_sorulari(f"{ADAM}. {yer}", "He climbs onto the ledge. Medium shot.")}
    assert tek("A flooded rooftop has water tanks on the left, a collapsed billboard on the right.") == tek("A flooded rooftop has water tanks on the left, a metal frame on the right.")
    assert "kisi" in tek("A flooded rooftop has a collapsed billboard on the right.") and "kisi" not in tek("A busy avenue has a giant billboard on the right.")


def test_hayvan_heykeli_insan_sanilmaz():
    """"holds the cat statue behind his back" (246. tur): "statue" sözü filmin bütün kişi ve el sorularını düşürüyordu; heykel kedinin patisi de yoktur."""
    kedi = "the cat, a small striped cat statue, carved from alabaster."
    bas = "A boy of ten, tan skin, shaved head, wearing a white linen kilt. A riverside granary has mudbrick walls on the left."
    sorular = d.sahne_sorulari(bas, "The boy holds the cat statue behind his back. Medium wide shot.", "", kedi)
    assert any(t == "kisi" and "exactly one person" in str(s) for t, s, _ in sorular), sorular
    assert d._biblosuz("The boy holds the cat. The cat statue gleams.", kedi) == "The boy holds the figurine. The figurine gleams."
    assert d.k._yapma(kedi) and not d.k.canli_hayvan(kedi) and not d.k._yapma("A jade green parrot with a red beak.") and not d.k._yapma("A stone marten with a white throat.")
    assert not any(t == "kisi" for t, s, _ in d.sahne_sorulari(bas, "The boy stands beside the statue of a king. Medium wide shot.", ""))          # insan heykeli karıştırır


def test_ana_gorselde_paltonun_dugme_duzeni_sorulur():
    """15:00 videosu (2 Ocak): metin tek sıra derken ana görsel çift sıra düğmeli çizildi, palto sahneden sahneye değişti."""
    bas = "A 28-year-old man, short dark hair, wearing a single-breasted brick red wool coat with a high collar, dark denim trousers. A narrow stone street."
    soru = ("cikan", d.DUGME, False)
    assert soru in d.ana_sorulari(bas)
    onarim = d.onarim_metni(bas, soru)
    assert "man's single-breasted brick red wool coat" not in onarim and "brick red wool coat: the coat is single-breasted" in onarim and "same face" in onarim
    assert "man's long grey overcoat: the coat is single-breasted" in d.onarim_metni("An old man, wearing a long single-breasted grey overcoat, black boots. A pier.", soru)
    assert soru in d.ana_sorulari("An old man, wearing a long single-breasted grey overcoat, black boots. A pier.")
    # Düğmesi yazılmayan giyside ve yalnız ikinci kişinin paltosunda kahramana sorulmaz
    assert not any(x[1] == d.DUGME for x in d.ana_sorulari("A man, wearing a yellow raincoat. A harbor.") + d.ana_sorulari("A man, wearing a grey shirt. Second character: the father, a man in a single-breasted navy coat. A harbor."))


@pytest.mark.parametrize("olay, yabanci", [("She leans against the doorframe with a hand over her heart.", False), ("She stands still, a hand on her hip.", False), ("She feels a hand on her shoulder.", True), ("A hand reaches in from the dark.", True)])
def test_kendi_gogsundeki_el_baskasinin_degildir(olay, yabanci):
    assert d._baskasi(f"A woman of sixty, silver cropped hair, wearing a long burgundy coat. {DUNYA}", olay) is yabanci


@pytest.mark.parametrize("olay, yabanci", [("She writes her own name under three others.", False), ("She sits down beside three others.", True), ("She carves a small hand into the last stone.", False),
                                           ("A small hand reaches for the stone.", True), ("She drags the bronze mirror across the terrace.", False), ("She looks into the mirror.", True)])
def test_listedeki_ad_oyulan_el_ve_tunc_ayna_baska_kisi_degildir(olay, yabanci):
    """251. tur: bu sözler kişi sayısı sorusunu bütün sahnede düşürüyordu."""
    assert d._baskasi(f"A woman of sixty, silver cropped hair, wearing a long burgundy coat. {DUNYA}", olay) is yabanci


def test_kagit_yildiz_ve_art_arda_kesilen_ipler_baska_kisi_degildir():
    """255. tur: "a child's paper star" ve "one strand after another while the girl" kişi sayısı sorusunu düşürüyordu."""
    assert not d._baskasi(f"{ADAM} {DUNYA}", "Inside, a child's paper star is taped to the frame.")
    kiz = "the girl, a sturdy girl of fourteen, wearing a yellow raincoat."
    assert not d._baskasi(f"{ADAM} {DUNYA}", "He slides the blade under the net, cutting one strand after another while the girl holds the net.", kiz)
    assert d._baskasi(f"{ADAM} {DUNYA}", "He cuts the net while another girl holds it.", kiz)
