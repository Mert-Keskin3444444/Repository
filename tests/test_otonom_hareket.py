import os, re, sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "video"))
import otonom_hareket as oh  # noqa: E402

BAS = "A young man in a blue jacket. A stormy harbor with wet stone. "
SON = " Real live-action film frame, natural light."
A = BAS + "He runs up the steps. The camera slowly pushes in on his face." + SON
B = BAS + "Second character: a boy in a red coat. He throws the door open with a slow, heavy push." + SON


def test_eylem_basa_gelir_gorunum_kaybolmaz():
    m = oh.hareket_metni([A, B, A])
    assert m[A].startswith("He runs up the steps. The camera pushes in on his face. " + oh.TEMPO)
    assert m[B].startswith("The young man throws the door open")
    assert "blue jacket" in m[A] and "stormy harbor" in m[A] and "a boy in a red coat" in m[B]


def test_uzun_sahnede_eylem_giysi_ve_yer_kalir_susler_gider():
    bas = ("A rugged man in his twenties, tall and lean. He has hazel eyes and damp brown hair. He wears a navy canvas jacket and leather boots. "
           "A stone village at night, fishing boats in the harbor. The ground is slick with seawater. The palette is cold blue. ")
    uzun = bas + ("He sprints up the steps. The texture of the stone shows cracks. " + "He leaps over a broken step and lands hard. " * 12
                  + "The camera tracks beside him.") + SON
    m = oh.hareket_metni([uzun, bas + "He opens the door." + SON])[uzun]
    assert m.startswith("He sprints up the steps. He leaps over") and "The camera tracks beside him. " + oh.TEMPO in m
    assert "navy canvas jacket" in m and "hazel eyes" in m and "stone village" in m
    assert "texture of the stone" not in m and "palette" not in m
    assert len(m.split()) < 160


def test_baska_yerdeki_ikinci_kisili_sahne_de_kisalir():
    kisi = "A young woman with a narrow face, thirty years old. She wears a red coat. She has green eyes. "
    ana = kisi + "A stone village at night. "
    son = " Photorealistic film still."
    x = kisi + "Inside a small lamp room at night, warm lamp light. Second character: the old keeper, in a grey coat. She leaps at the lever and pulls it down." + son
    m = oh.hareket_metni([ana + "She runs up the path." + son, ana + "She jumps the wall." + son, x])[x]
    assert m.startswith("She leaps at the lever and pulls it down. " + oh.TEMPO)
    assert m.endswith("Second character: the old keeper, in a grey coat. Inside a small lamp room at night, warm lamp light.")
    assert "red coat" in m and "stone village" not in m and "film still" not in m


def test_sakin_sahne_hizlandirilmaz():
    m = oh.hareket_metni([BAS + "He sits by the fire and gazes at the sea." + SON, A])
    assert [oh.TEMPO in x for x in m.values()] == [False, True]
    m = oh.hareket_metni([BAS + "She looks at the letter. Slow push in on her face." + SON, A])
    assert [oh.TEMPO in x for x in m.values()] == [False, True]


def test_kisaltma_virgulde_biter():
    assert oh._kisalt("one, two three, four five six", 5) == "one, two three."
    assert oh._kisalt("one two", 5) == "one two"


def test_durgunluk_isteyen_sozler_gider():
    for x in oh.hareket_metni([A, B]).values():
        assert "slow" not in x.lower() and "film frame" not in x and "film footage" in x


def test_tek_sahne_ve_bozuk_metin():
    assert oh.hareket_metni(["A fox runs slowly."]) == {"A fox runs slowly.": "A fox runs. " + oh.TEMPO}
    assert oh._temizle("An slow owl turns in slow motion.") == "An owl turns."
    assert oh._temizle("It makes a slow arc, slowly rising.") == "It makes an arc, rising."


def test_birlesik_sozcuk_ve_baglac_bozulmaz():
    assert oh._temizle("A slow-moving river glows.") == "A river glows."
    assert oh._temizle("A slow-burning candle, slowly.") == "A candle."
    assert oh._temizle("He walks slowly and carefully.") == "He walks carefully."
    assert oh._temizle("It turns in slow-motion.") == "It turns."


def test_hizli_cumle_yalniz_enerjik_eyleme_gider():
    for x in ("Rain forms a stream that runs down the glass.", "He looks up, eyes wide.", "It peers into the mirror.", "He opens the door, fingers trembling."):
        assert oh.TEMPO not in oh.hareket_metni([BAS + x + SON, A])[BAS + x + SON]


def test_android_turu_ve_teni_dusmez():
    bas = "Selin is a female android with matte white ceramic skin. She has blue eyes. She wears a grey jumpsuit. A rooftop at twilight. "
    m = oh.hareket_metni([bas + "She dives off the edge." + SON, bas + "She lands." + SON])
    assert all("ceramic skin" in x and "blue eyes" in x and "jumpsuit" in x and "rooftop" in x for x in m.values())


def test_ana_mekanda_tek_sahne_kalinca_da_eylem_basta():
    kisi = "A stocky baker in his fifties, wearing a linen shirt. "
    a = kisi + "A brick bakery before dawn, rain outside. Amber light on the oven. He runs to the oven." + SON
    b = kisi + "Elsewhere, on a narrow street at dawn. The baker sprints past the houses." + SON
    m = oh.hareket_metni([a, b])
    assert m[a].startswith("He runs to the oven. " + oh.TEMPO) and m[a].endswith("A brick bakery before dawn, rain outside.")
    assert m[b].startswith("The baker sprints past the houses. ") and m[b].endswith("Elsewhere, on a narrow street at dawn.")


def test_stil_cumlesindeki_slow_da_gider():
    m = oh.hareket_metni([BAS + x + " Macro footage, slow precise motion." for x in ("He cuts the soap.", "He folds the paper.")])
    assert all("slow" not in x and "precise motion" in x for x in m.values())


def test_atilan_ve_acele_eden_de_hizli():
    for x, hizli in (("He lunges across the wet floor.", True), ("She hurries down the hall.", True), ("He turns the rusty bolts.", False)):
        assert (oh.TEMPO in oh.hareket_metni([BAS + x + SON, A])[BAS + x + SON]) is hizli


def test_hizli_yalniz_oznenin_isidir():
    for x in ("He grips the tray as he fights the heat.", "She runs her fingers over the map.", "With the storm crashing around him, he stands on the deck.",
              "The guard walks past a swinging sign.", "Light falls across her face.", "She falls asleep.", "His run ends at the door."):
        assert not oh._hizli(x), x
    for x in ("As the wave breaks behind her, she sprints along the pier.", "Breathing hard, he vaults over the rail.", "He grabs the rail, leaps over it.",
              "They run toward the gate.", "The two brothers sprint across the field.", "She skids around the corner.", "The fox begins to run."):
        assert oh._hizli(x), x


def test_sabit_kamerada_kamera_hareketi_istenmez():
    x = BAS + "He runs across the pier. A static wide shot holds the harbor." + SON
    m = oh.hareket_metni([x, A])
    assert "Fast, energetic" in m[x] and oh.KAMERA_TEMPO not in m[x] and oh.KAMERA_TEMPO in m[A]


def test_silinen_sozun_disindaki_metin_degismez():
    assert oh._temizle("He waits an hour in a slow arc. A one-eyed cat blinks.") == "He waits an hour in an arc. A one-eyed cat blinks."


def test_dorduncu_cumleden_sonrasi_yalniz_kamera():
    x = BAS + "He runs. His coat snaps. The boy flinches. Rust flakes shine. Stairs sink behind him. A tracking shot follows." + SON
    assert oh.hareket_metni([x, A])[x].startswith("He runs. His coat snaps. The boy flinches. A tracking shot follows. ")


def test_tek_sahnede_kare_yoksa_hicbir_cumle_dusmez():
    kisi = "Selin is a tall woman with green eyes. She has short black hair. Wears a yellow raincoat. "
    x = kisi + "A stone pier at night, heavy rain. Second character: the boy, a child in a red hat. She runs slowly along the pier. Rust flakes shine. A static shot holds." + SON
    kahraman, bas, ozel, son, _ = oh.sahneleri_ayir([x])
    assert kahraman == kisi.strip() and bas.endswith("heavy rain.") and ozel[0].startswith("She runs slowly along") and son == SON.strip()
    m = oh.hareket_metni([x], False)[x]
    assert m.startswith(kisi) and "Rust flakes shine" in m and "a child in a red hat. She runs along the pier." in m
    assert "film footage" in m and m.endswith("within a second or two.")


def test_tek_sahne_olculu_kahraman():
    x = "A sea turtle one metre long with dark eyes. A coral reef at midday. The turtle strokes hard. Sand lifts." + SON
    assert oh.sahneleri_ayir([x])[2] == ["The turtle strokes hard. Sand lifts."]


NESNE = "Key object: the bank card, a thin blue plastic card. "


def test_ayrinti_planinda_kisiler_yazilmaz_yer_kalir():
    x = BAS + "Second character: a boy in a red coat. " + NESNE + "The card slides into the slot. Macro insert shot of the bank card, gentle push-in." + SON
    m = oh.hareket_metni([x, A])
    assert m[x].startswith("The card slides into the slot. Macro insert shot of the bank card") and m[x].endswith("A stormy harbor with wet stone.")
    assert "blue jacket" not in m[x] and "red coat" not in m[x] and "Key object: the bank card, a thin blue plastic card. A stormy" in m[x] and "blue jacket" in m[A]
    # Yüz yakın planı ayrıntı değildir: kahraman yazılır
    y = BAS + "He strains against the rope. A close-up of the face, 85mm lens." + SON
    assert "blue jacket" in oh.hareket_metni([y, A])[y]


def test_tek_sahnede_onunde_soz_olan_ya_da_turuyle_anilan_eylem_kaybolmaz():
    erkek, kadin = "An old keeper with grey eyes. He wears a brown coat. ", "A young android woman with silver eyes. She wears a grey suit. "
    for kisi, eylem in ((erkek, "Suddenly he sprints toward the red door. He"), (erkek, "Gripping the iron rail, he climbs the wet steps. He"),
                        (kadin, "The android leaps across the gap. She"), (kadin, "At the last second, the android grabs the ledge. She")):
        s = kisi + "A stone tower on a black cliff at dusk. Wet planks reflect the lamp. " + eylem + " looks up." + SON
        m = oh.hareket_metni([s])[s]
        assert m.startswith(eylem[:12]) and "stone tower" in m and "Wet planks" not in m, m


def test_oznesi_ortada_olan_eylem_yer_tarifine_karismaz():
    kisi, dunya = "An old keeper with grey eyes. He wears a brown coat. ", "A stone tower on a black cliff at dusk. The old man's hut leans on it. "
    baska = kisi + "Inside the round lamp room, brass rails, at dusk. He turns the wheel. The camera pushes in." + SON
    for eylem in ("Suddenly he sprints toward the red door", "Gripping the iron rail, he climbs the wet steps", "With one hand he grabs the rope and pulls",
                  "Rain hammers the planks as he runs for the boat", "Behind the crates the keeper crouches low", "The old man sprints toward the red door", "His hands pull the rope hard"):
        ana = kisi + dunya + eylem + ". He looks up, eyes wide." + SON
        for metin in (oh.hareket_metni([ana, baska])[ana], oh.hareket_metni([ana])[ana]):
            assert metin.startswith(eylem) and "stone tower" in metin and "hut leans" not in metin, metin


def test_hepsi_ayni_cumleyle_acilan_sahnelerde_eylem_kaybolmaz():
    bas = "An old keeper with grey eyes. He wears a brown coat. A stone tower on a black cliff at dusk. "
    ana = [bas + f"The keeper runs down the wet steps. {x}" + SON for x in ("A lamp swings.", "Dust falls.")]
    baska = "An old keeper with grey eyes. He wears a brown coat. Inside a small cabin at night. He opens the box." + SON
    for sahneler in (ana, [*ana, baska]):
        m = oh.hareket_metni(sahneler)
        assert all(m[x].startswith("The keeper runs down the wet steps. ") and "stone tower" in m[x] and m[x].count("The keeper runs") == 1 for x in ana), m
    assert m[baska].startswith("He opens the box.")


def test_tek_sahnede_ana_nesne_mekana_karismaz():
    for ek, kim in ((NESNE, "He"), ("Second character: the boy, a child in a red coat. " + NESNE, "The young man")):
        x = BAS + ek + "He pushes the card into the lock. A tracking shot follows." + SON
        kahraman, bas, ozel, _, _ = oh.sahneleri_ayir([x])
        assert (kahraman, bas) == ("A young man in a blue jacket.", BAS.strip())
        assert ozel == ["He pushes the card into the lock. A tracking shot follows."]
        assert oh.hareket_metni([x])[x].startswith(f"{kim} pushes the thin blue plastic card into the lock.") and "Key object" not in oh.hareket_metni([x])[x]


def test_ana_nesne_klip_boyunca_ayni_kalsin_diye_yazilir(monkeypatch):
    """Balıkçının sandalındaki branda klibin metninde geçmiyordu, klibin ortasında kayboldu."""
    kutu = "Key object: the wooden box, a palm-sized closed cedar box with a brass clasp, as big as a loaf of bread."
    bas = "An old man in his seventies with a white beard. He wears a brown wool coat. A narrow stone street with a red door at night."
    son = "Real live-action film frame shot on 35mm."

    def metin(*olaylar):
        s = [f"{bas} {kutu} {x} Waist-up medium shot, 50mm lens. {son}" for x in olaylar]
        return [oh.hareket_metni(s, tam_yer=True)[x] for x in s]
    olaylar = ("He holds the wooden box against his chest and smiles.", "He opens the wooden box and gasps.", "He looks up at the sky and waits.",
               "He leans back. He laughs. He nods. The box lies on the ground with its brass clasp broken.", "He pulls it closer and shivers.")
    monkeypatch.setenv("MERT_NESNE_METNI", "0")
    kapali = metin(*olaylar)
    assert not any("clasp" in x or "Key object" in x for x in kapali)
    monkeypatch.delenv("MERT_NESNE_METNI")
    duran, acilan, gorunmeyen, anlatan, zamir = metin(*olaylar)
    # Boyu yazılmaz: ekmekten söz etmek klibe ekmek getirebilir. Hâli (closed) de yazılmaz: ilk karede zaten görünür
    assert "Key object: the wooden box, a palm-sized cedar box with a brass clasp. A narrow stone street" in duran and "bread" not in duran
    # Hâli değişen, karede olmayan ya da yalnız zamirle anılan nesnenin tarifi yazılmaz; sahnenin kendi cümlesi varsa o yazılır
    assert (acilan, gorunmeyen, zamir) == (kapali[1].replace("the wooden box", "the cedar wooden box"), kapali[2], kapali[4])
    assert "The box lies on the ground with its brass clasp broken. A narrow stone street" in anlatan and "Key object" not in anlatan


def test_nesnenin_hali_nesnenin_kendi_isidir():
    kutu = "the wooden box, a palm-sized closed cedar box with a brass clasp and a carved lid."
    for x in ("He slides the wooden box open.", "The box falls and bursts apart.", "The box slips from his hands, cracking on the stone.", "Its lid snaps shut.",
              "He stares at the empty box.", "He breaks the old brass clasp.", "He yanks the lid off the box."):
        assert oh._nesne_cumlesi(kutu, f"{x} Close-up, focus on the box.", "") in (x, ""), x
    for x in ("He carries the box across the bridge while the wind tears the flags.", "He runs with the box as rain breaks over the roofs.",
              "He pulls the box behind him by the short broken rope.", "He turns the box and the brass clasp glints.",
              "He waits, eyes locked on the box."):
        assert oh._nesne_cumlesi(kutu, x, x) == f"Key object: {kutu.replace(' closed', '')}", x


def test_nesnenin_hali_tarife_yazilmaz():
    """Hâli bozan fiillerin listesi bitmez ("The lantern glows", "She reads the letter"): tarifte hâl sözü kalmazsa hiçbiri çelişmez."""
    for tarif, olay, beklenen in (
            ("the oil lantern, an unlit iron oil lantern with cracked green glass.", "The oil lantern glows in his hand.", "an iron oil lantern with cracked green glass."),
            ("the letter, a folded yellow paper letter sealed with red wax.", "She reads the letter aloud.", "a yellow paper letter."),
            ("the clay vase, an intact red clay vase with a thin white crack.", "He glues the clay vase back together.", "a red clay vase with a thin white crack."),
            ("the backpack, a red canvas backpack stuffed full with two leather straps.", "He unzips the backpack.", "a red canvas backpack with two leather straps."),
            ("the broken compass, a brass compass with a cracked face.", "He holds the broken compass.", "a brass compass with a cracked face.")):
        assert oh._nesne_cumlesi(tarif, olay, olay).split(" The ")[0] == f"Key object: {tarif.partition(',')[0]}, {beklenen}", tarif


def test_sarilan_kisi_acele_etmez():
    assert not oh._hizli("The old baker throws both arms around her neck and she hugs her back.")
    assert not oh._hizli("He throws an arm around his old friend.")
    assert oh._hizli("He throws both arms around the mast while the wave crashes over the deck.")
    assert oh._hizli("He throws the rope across the gap.") and oh._hizli("She throws herself over the wall.")


def test_yalniz_ikinci_kisinin_yakin_plani_kahramani_anlatmaz():
    """İlk kare kardeşin portresinden çizilir (otonom_kareler.yalniz_ikinci); metin de onu anlatır, yoksa yüzü klipte kahramana döner."""
    kahraman = "A man in his late 20s with short messy dark hair. He wears a heavy navy blue parka and orange gloves."
    dunya = "A jagged ice cave, walls of translucent blue ice, floor of hard packed white snow."
    ikinci = "Second character: the younger brother, a teenage boy, pale face, wearing a thick cream-colored wool sweater."
    stil = "Real live-action film frame shot on 35mm, natural film grain, restrained color."
    sahneler = [f"{kahraman} {dunya} {o} {stil}" for o in (
        "He swings the climbing rope toward the dark entrance. Wide shot, 35mm lens.",
        f"{ikinci} The younger brother looks upward from the darkness. His wide eyes search the ceiling. Close-up of the face, 85mm lens.",
        f"{ikinci} He pulls the younger brother out of the crevice with both hands. Medium shot, 50mm lens.")]
    for tam_yer in (False, True):
        genis, kardes, birlikte = oh.hareket_metni(sahneler, tam_yer=tam_yer).values()
        assert "The younger brother, a teenage boy, pale face, wearing a thick cream-colored wool sweater." in kardes and "ice cave" in kardes
        assert not re.search(r"late 20s|parka|gloves|Second character", kardes)
        assert "parka" in genis and "parka" in birlikte and "Second character: the younger brother" in birlikte


def test_ic_mekandaki_yagmur_klipte_de_pencerenin_disinda():
    bas = "A tall man in a grey coat. Interior of a small stone library on a rainy evening, tall wooden shelves. "
    a, b = (f"{bas}{x} Film look, 40mm lens." for x in ("He opens a heavy book.", "He walks from left to right past the shelves."))
    for kare in (True, False):
        m = oh.hareket_metni([a, b], kare)
        assert set(m) == {a, b} and all("rainy" not in x and "in the evening" in x for x in m.values())


def test_biyigin_iki_yazimi_da_yuzdur():
    assert all(oh._YUZUN.search(f"a thin {x}") for x in ("mustache", "moustache"))


def test_merdiveni_cikanin_onunde_kamera_geri_gitmez():
    """İlk karede merdiven yandan görünür: "moving in front of him" klipte kişiyi kameraya çevirirdi."""
    son = " Full-body tracking shot, 35mm lens, eye-level, moving in front of him at running speed. Film look."
    bas = "A young courier in his twenties, wearing an orange jacket. A dark alley with stone stairs. "
    s = [bas + "He runs up the stone stairs, boots striking each step." + son, bas + "He runs along the wet alley, boots striking the stones." + son,
         bas + "He sits down on the lowest step and wipes his face. Full-body shot. Film look."]
    m = oh.hareket_metni(s)
    assert "moving up beside him at running speed" in m[s[0]] and "in front of him" not in m[s[0]]
    assert "moving in front of him at running speed" in m[s[1]]


def test_kusun_isi_klipte_de_gagasinda():
    """İlk karede kanatları kapalı duran kuşa klip metni "pulls the rope" derse hareket ederken kol çıkarır."""
    from otonom_hareket import hareket_metni
    bas, son = "An old owl with ragged white feathers and amber eyes. A ruined city square at dawn.", "Photorealistic cinematic film."
    sahneler = [f"{bas} {x} {son}" for x in ("The owl pulls the thick rope of the bell.", "The owl glides over the roofs.")]
    m = hareket_metni(sahneler)
    assert "the thick rope of the bell held in its beak" in m[sahneler[0]] and "beak" not in m[sahneler[1]]


def test_kahramanin_sonraki_isi_klip_metninden_dusmez():
    """Susuz Göçebe'nin finali (29 Aralık): "He bends, cupping the clear water" dördüncü cümleydi, klip metnine girmedi, göçebe suda elleri boş durdu."""
    bas = "A nomad in his late thirties, lean, wearing a red scarf. Endless dunes under an orange sky. A wooden crate stands on the right."
    son = "Natural light, fine texture."
    varis = ("He arrives at the edge of a dark pool. The raincoat is soaked at the hem. The crate stands unchanged on his right. He bends, cupping the clear water in his hands. "
             "The tracks end at the water. A waist-up medium shot moves alongside the action.")
    metin = oh.hareket_metni([f"{bas} He kneels on the sand. A wide shot. {son}", f"{bas} {varis} {son}"])
    klip = metin[f"{bas} {varis} {son}"]
    assert klip.startswith("He arrives at the edge of a dark pool. The raincoat is soaked at the hem. He bends, cupping the clear water in his hands. A waist-up medium shot")
    assert "The tracks end" not in klip and "stands unchanged" not in klip


def test_ayni_cinsten_iki_kiside_klip_de_kahramani_adiyla_anar():
    """İlk kare "The ferry captain kneels" diye çizilir; klipte "She" kalırsa hareketi büyükanne yapabilir."""
    bas, son = "A ferry captain in her forties with short curly red hair, wearing a navy coat. A wet ferry deck at dusk, white railings.", "Film look, warm light."
    ikinci = "Second character: the grandmother, a small old woman with white hair, wearing a purple cardigan."
    sahneler = [f"{bas} She steers the ferry. Medium shot, 50mm lens. {son}",
                f"{bas} {ikinci} She kneels in front of the grandmother and wraps a blanket around her shoulders. Medium shot, 50mm lens. {son}",
                f"{bas} {ikinci} The grandmother drinks from a cup. She laughs. Medium shot, 50mm lens. {son}"]
    tek, iki, kendi = oh.hareket_metni(sahneler).values()
    assert tek.startswith("She steers the ferry.") and iki.startswith("The ferry captain kneels in front of the grandmother")
    assert kendi.startswith("The grandmother drinks from a cup. She laughs.")


def test_uc_kisilik_sahnenin_klibi_ucunu_de_anlatir():
    bas, son = "A ferry captain in her forties with short curly red hair, wearing a navy coat. A wet ferry deck at dusk, white railings.", "Film look, warm light."
    ogul, nine = "the son, a boy of eleven with black hair, wearing an orange vest.", "the grandmother, a small old woman with white hair, wearing a purple cardigan."
    sahneler = [f"{bas} She steers the ferry. Medium shot, 50mm lens. {son}",
                f"{bas} Second character: {ogul} Third character: {nine} She hugs the boy and the grandmother. Medium shot, 50mm lens. {son}"]
    klip = oh.hareket_metni(sahneler)[sahneler[1]]
    assert klip.startswith("The ferry captain hugs the son and the grandmother. Medium wide shot from the knees up, 50mm lens.")
    assert f"Second character: {ogul} Third character: {nine}" in klip
    tek = oh.hareket_metni(sahneler[1:])[sahneler[1]]                      # tek sahneli video da işareti olaya karıştırmaz
    assert "hugs the boy and the grandmother. Medium wide shot from the knees up" in tek and tek.count("Third character:") == 1


@pytest.mark.parametrize("tarif, olay, beklenen", [
    ("the sulfur bottle, a short thick glass bottle, deep amber, with a single cracked seam.", "He snaps the bottle, crushing it against the rim. The bottle is gone.",
     "He snaps the short thick glass bottle, crushing it against the rim. The bottle is gone."),
    ("the sulfur bottle, a short thick glass bottle, deep amber.", "He pours the last drop from the broken bottle.", "He pours the last drop from the broken short thick glass bottle."),
    ("the bank card, a thin deep blue plastic card with a silver chip.", "He breaks the bank card in two.", "He breaks the thin deep blue plastic bank card in two."),
    ("the oil lantern, an unlit iron lantern with green glass.", "The oil lantern goes out.", "The iron oil lantern goes out."),
    ("the paper tube, a sheet of cream paper rolled into a tight narrow tube.", "He opens the paper tube.", "He opens the paper tube."),
    ("the sulfur bottle, a short thick glass bottle.", "He snaps the bottle cap off.", "He snaps the bottle cap off."),
    ("the medicine box, a palm-sized box.", "He opens the medicine box.", "He opens the medicine box.")])
def test_hali_degisen_esya_bicimiyle_anilir(tarif, olay, beklenen):
    """Kırılan kısa şişe klibin sonunda uzun boyunlu bir bira şişesi olarak geri geldi (30 Aralık, alz5c0g9)."""
    assert oh._bicimiyle(tarif, olay) == beklenen


def test_nesne_cumlesi_yarim_kalmaz():
    assert oh._nesne_cumlesi("the honey bowl, a shallow bronze bowl with a dented rim, half filled with thick honey.", "She lifts the honey bowl.", "She lifts the honey bowl.") == (
        "Key object: the honey bowl, a shallow bronze bowl with a dented rim. The honey bowl keeps exactly the same shape, size and parts from start to end.")
    assert "rolled into a tight narrow tube" in oh._nesne_cumlesi("the paper tube, a sheet of paper rolled into a tight narrow tube.", "He holds the paper tube.", "")


@pytest.mark.parametrize("tarif, kalan", [("a curved steel katana with a green cloth-wrapped handle", "a green cloth-wrapped handle"), ("a small gold-filled locket on a thin chain", "a small gold-filled locket"),
                                          ("a clear glass jar filled with sand", "a clear glass jar.")])
def test_tireli_sifatin_parcasi_hal_sayilmaz(tarif, kalan):
    assert kalan in oh._nesne_cumlesi(f"the thing, {tarif}.", "He holds the thing.", "")


DEMIRCI = ("A weathered old blacksmith in his late seventies, standing about five foot eight, lean and slightly stooped, deep-set brown eyes, a thin white beard framing a lined face, "
           "hair sparse and gray, wearing a coarse charcoal wool shirt with a small folded collar, faded brown leather apron bearing a single orange patch on the left chest, "
           "rough brown trousers, sturdy black leather boots with worn soles.")


def test_uzun_tarifte_sondaki_renkli_isaret_kalir():
    """45 sözcükte kesilen tarifte önlük ve yama yoktu, yama klip içinde kayboldu (30 Aralık, alz5c0g9)."""
    assert oh._kisi_kisalt(DEMIRCI) == DEMIRCI
    uzun = DEMIRCI.replace("rough brown trousers", "rough brown wool trousers patched at both knees, a wide belt of cracked black leather").replace(".", ", one bright crimson scarf around his neck.")
    kisa = oh._kisi_kisalt(uzun)
    assert "orange patch" in kisa and kisa.endswith("one bright crimson scarf around his neck.") and len(kisa.split()) <= oh.KISI_SOZCUK


def test_kahramanin_uzun_isi_dusmez_kisalir():
    """Kükürdü tencereye dökmesi sınıra sığmayınca klip metninden bütünüyle düşüyordu."""
    m = oh._eylem("He steps forward, planting both feet firmly on the soot-blackened floor, and thrusts his torso toward the heavy iron pot. With both hands he steadies the rim, then pours "
                  "the remaining sulfur vapor from the jagged broken piece of deep amber glass onto the bubbling mixture, his arms extending and shoulders straining under the effort. "
                  "A waist-up medium shot follows his focused gaze, while soft lantern light reflects off the pot’s surface.", DEMIRCI)
    assert "deep amber glass onto the bubbling mixture. A waist-up medium shot" in m and "shoulders straining" not in m


@pytest.mark.parametrize("eylem, sahne, yalniz, beklenen", [
    ("He lifts the bottle from the bench.", "He lifts the bottle from the bench. His weathered face stays fixed on the flame.", False, "He lifts the bottle from the bench. His eyes stay on the flame."),
    ("He pours the oil into the lamp. A close-up shot holds.", "", True, "He pours the oil into the lamp. His eyes stay on what his hands are doing. A close-up shot holds."),
    ("He pours the oil into the lamp.", "", False, None),
    ("He pours the oil and looks up at the door.", "", True, None),
    ("He walks along the pier and folds the map.", "", True, None),
    ("He wipes the dust from his chin.", "", True, None),
    *[(x, "", True, None) for x in ("He opens the door.", "He opens the curtains.", "He opens the umbrella.", "He fills his lungs with cold air.",
                                    "He brushes the snow off his shoulders.", "He folds his arms.", "He cuts through the field.", "He weaves between the stalls.",
                                    "He wraps the scarf tighter.", "He hammers on the gate.")],
    *[(x, "", True, x + " His eyes stay on what his hands are doing.") for x in ("He opens the old wooden box.", "He rolls the dough thin.", "He fills the kettle.", "He brushes mud from a spiral stone.",
                                                                                "He ties the red ribbon.", "He ties the horse to the post.", "He carves a small wooden bird.", "He turns the brass key.")],
    *[(x, "", True, x + " His eyes stay on what his hands are doing.") for x in (
        "He grips the medicine box in one hand and wipes the rain from it with his thumb.", "He slides a round loaf into the brick oven with a long wooden peel.", "He tightens a bolt with a wrench.",
        "He lifts the golden fish out of the crushed ice with both hands.", "He brushes mud from a spiral stone with his fingers.", "He digs with both hands.", "He picks up the letter.",
        "He sets the kettle on the stove.", "He reaches into the narrow gap.", "He lights the lantern.")],
    *[(x, "", True, None) for x in ("He wipes the rain off his face with his sleeve.", "He puts the cap on his head.", "He picks up the pace.", "He takes the stairs down to the sea.", "He pulls the cart out of the mud.",
                                    "He reaches into his coat pocket.", "He presses the violin against his chest.", "He slides across the ice.", "He takes the lantern from the shelf and walks out.")],
    ("He pulls the heavy boat onto the sand. His shoulders slump, eyes widened with relief.", "", True, "He pulls the heavy boat onto the sand. His eyes stay on the boat. His shoulders slump, eyes widened with relief."),
    ("He rolls the barrel across the floor.", "", True, "He rolls the barrel across the floor. His eyes stay on the barrel."),
    ("He pushes the lever down.", "", True, "He pushes the lever down. His eyes stay on the lever."),
    ("He pulls the cart up the hill.", "", True, None),
    ("He pours the oil into the lamp. Drops run down the glass.", "", True, "He pours the oil into the lamp. His eyes stay on what his hands are doing. Drops run down the glass."),
    ("He carves a wooden bird with a small knife.", "He carves a wooden bird with a small knife. Dust drifts in the air. Shavings fall. His eyes are closed.", True, None),
    ("He pours tea into a cup.", "He pours tea into a cup. Steam rises. His gaze drifts to the photograph on the wall.", True, None),
    ("Rain hammers the roof.", "", True, None)])
def test_bakisin_yeri_klip_metninde_kalir(eylem, sahne, yalniz, beklenen):
    """Bakış cümlesi düşünce demirci klip boyunca kameraya baktı (30 Aralık, alz5c0g9, 1,5-4,6. saniye)."""
    assert oh._bakisli(eylem, sahne or eylem, DEMIRCI, yalniz) == (beklenen or eylem)


@pytest.mark.parametrize("eylem, beklenen", [
    ("He lifts the grandson into his arms. His smile widens, eyes bright with relief.", "He lifts the grandson into his arms. His eyes stay on the grandson. His smile widens, eyes bright with relief."),
    ("He feeds the small white goat.", "He feeds the small white goat. His eyes stay on the goat."),
    ("He runs from the goat, eyes wide with fear.", None),
    ("He holds the goat’s rope.", "He holds the goat’s rope. His eyes stay on the goat."),
    ("He lifts the grandson and looks up at the sky.", None),
    ("He holds the grandson. His eyes brighten at the sight of the sea.", None)])
def test_kucagina_aldigina_bakar(eylem, beklenen):
    """"Eyes bright with relief" bakışın yeri değildir: torununu kucağına alan adam son üç saniye kameraya gülümsedi (31 Aralık, bipddbg3)."""
    assert oh._bakisli(eylem, eylem, DEMIRCI, False, ["boy", "grandson", "goat"]) == (beklenen or eylem)


@pytest.mark.parametrize("eylem, bakis", [
    ("He straightens and exhales. His shoulders relax as a relieved smile spreads across his face. The dog sits at his feet.", (1, "His", "the dog")),
    ("The dog barks. He reaches for the rusted chain.", (2, "His", "what his hands are doing")),       # elindeki iş yanındakinden öncedir
    ("The dog barks. He grips the rusted chain.", (2, "The blacksmith's", "the dog")),                              # bir şeyi yalnız tutan yanındakine bakar
    ("He stands at the rail, eyes narrowed against the wind, fixed on the distant light.", (1, "His", "the distant light")),
    ("He braces the beam. The dog waits.", (1, "His", "what his hands are doing")),
    *[(x, None) for x in ("He stands still. His shoulders relax.", "He pulls the sled behind him. The dog runs ahead.", "He rides the horse. The dog follows.", "He rows the boat. The dog sits at the bow.",
                          "He listens to the wind. The dog sits.", "He smiles at the camera. The dog sits.", "She grips the rusted chain. The dog sits.", "He hugs the dog and the boy.")]])
def test_bakacagi_yer_yazilmamis_kisi_isine_ya_da_yanindakine_bakar(eylem, bakis):
    """Son sahnede nereye baktığı yazılmıyordu: adam bir saniyede kameraya dönüp dört saniye poz verdi (1 Ocak, cy4ya4ut)."""
    c = oh._cumleler(eylem)
    if bakis:
        c.insert(bakis[0], f"{bakis[1]} eyes stay on {bakis[2]}.")
    assert oh._bakisli(eylem, eylem, DEMIRCI, False, ["dog"]) == " ".join(c)


DOKUMACI = "An elderly woman in her seventies, slight and stooped, wearing a long moss-green wool dress."


@pytest.mark.parametrize("eylem, bakis", [
    ("She ties the two ends into a small knot.", "what her hands are doing"),
    ("She kneads the dough while Yusuf sprinkles flour.", "what her hands are doing"),
    ("She pours tea into three cups. Yusuf and Emine laugh.", "what her hands are doing"),
    ("She braids Emine's hair with quick fingers.", "what her hands are doing"),
    ("The elderly woman drapes the red blanket over Yusuf's shoulders as Emine watches from the doorway.", "Yusuf"),
    ("She places the crown on the boy's head.", "the boy"),
    ("She hands the warm bread to Yusuf.", "Yusuf"),
    ("She gives the boy a wooden horse.", "the boy"),
    ("She wipes the tear from the boy's cheek.", "the boy"),
    ("She laughs with Yusuf over the map.", "Yusuf"),
    ("She holds the boy's hand.", "the boy"),
    *[(x, None) for x in ("She walks beside Yusuf through the bazaar.", "She embraces Yusuf and Emine.", "She passes the bread to the left side of the table.",
                          "She puts her hand on Yusuf's shoulder and points at the hills.", "She looks at Emine and pours the tea.")]])
def test_yaninda_biri_varken_de_isine_bakar(eylem, bakis):
    """Bakış yalnız tek kişilik sahnede yazılıyordu; üç kişilik karede işi yapan kişinin yüzü kameraya kalıyordu."""
    c = oh._cumleler(eylem)
    beklenen = " ".join([c[0], f"{'The elderly woman' + chr(39) + 's' if c[0][:3] == 'The' else 'Her'} eyes stay on {bakis}.", *c[1:]]) if bakis else eylem
    assert oh._bakisli(eylem, eylem, DOKUMACI, False, ["yusuf", "boy", "emine"]) == beklenen


def test_yanindakinin_adlari():
    assert oh._anilanlar("Yusuf, an 8-year-old boy with curly brown hair.", DOKUMACI) == ["yusuf", "boy"]
    assert oh._anilanlar("Emine, a woman in her thirties.", DOKUMACI) == ["emine"]           # "the woman" kahramanın kendisi de olabilir


_ALI = "Second character: Ali, a boy of nine wearing a cap."


@pytest.mark.parametrize("sahne, beklenen", [
    ("Second character: the grandson, a boy of six with short brown hair. Third character: the goat, a sturdy white goat. The man lifts the grandson into his arms, the grandson's small hands clutching "
     "the goat's fur as they step off the plank together.", " The grandson's face stays turned toward the man from start to end."),
    (f"{_ALI} He repairs the wheel. Ali hands him the hammer.", " Ali's face stays turned toward the man's hands from start to end."),
    (f"{_ALI} He holds the lamp while Ali sews the torn sail.", " Ali's face stays turned down toward the work from start to end."),
    (f"{_ALI} Third character: Emine, a woman in her thirties. He kneads the dough beside them.", " Ali and Emine keep their faces turned toward the man's hands from start to end."),
    ("Second character: Hasan, a man in his seventies with a white beard. He gives Hasan the letter.", " Hasan's face stays turned toward the man from start to end."),
    (f"{_ALI} He repairs the wheel. Ali picks up the fallen nails.", " Ali's face stays turned toward the work from start to end."),
    (f"{_ALI} He slides the loaf into the oven beside Ali.", " Ali's face stays turned toward the man's hands from start to end."),
    (f"{_ALI} He hugs Ali. They gaze at a small wooden box containing an old collar.", " They keep their faces turned toward a small wooden box from start to end."),
    (f"{_ALI} He repairs the wheel. Ali looks at the road.", None),
    (f"{_ALI} He walks beside Ali through the market.", None),
    (f"{_ALI} He holds the gate. Ali runs across the yard.", None),
    ("Second character: the dog, a small black dog. He repairs the wheel. The dog sits beside him.", None),
    ("He repairs the wheel.", None)])
def test_yandaki_kisinin_yuzu_kameraya_donmez(sahne, beklenen):
    """Metin yalnız kahramanın yüzünü anlatınca torun 12. saniyede kameraya döndü (31 Aralık, bipddbg3)."""
    bas = "A man in his late thirties, sturdy build, wearing a long brown wool coat. An ancient courtyard."
    s = f"{bas} {sahne} Medium shot. Film look."
    assert oh.yandakilerin_yuzu([s, f"{bas} He sits on the steps. Wide shot. Film look."]).get(s) == beklenen


@pytest.mark.parametrize("eylem, beklenen", [
    ("He bends over the table, jaw set, eyes on the flour.", ("the flour", "his")),
    ("His eyes scan the faint, moist camel tracks that glisten.", ("the faint moist camel tracks", "his")),
    ("She looks down at the letter in her hands.", ("the letter in her hands", "her")),
    ("She looks at the letter, jaw tight.", ("the letter", "her")),
    ("She watches the kite rise.", ("the kite", "her")),
    ("Yusuf looks at her, and she looks at the bread.", ("the bread", "her")),
    ("Her eyes stay on Yusuf.", ("Yusuf", "her")),
    ("The elderly woman's eyes stay on Yusuf. He smiles.", ("Yusuf", "The elderly woman's")),
    ("It watches the door.", ("the door", "its")),
    ("The boy looks at the needle.", ("the needle", "The boy's")),
    ("He mends the net and the boy watches the sea.", ("the sea", "the boy's")),
    ("The patient sits still on the bed and looks at him.", ("him", "The patient's")),
    ("The dog guards the bags, looking toward the open door.", ("the open door", "The dog's")),
    ("She floats on her back between two waves and looks up at the rain.", ("the rain", "her")),
    *[(x, None) for x in ("She turns and looks at the door.", "He glances at the clock.", "He looks up, eyes wide.", "She looks over her shoulder at the gate.", "The window looks over the valley.", "He looks tired.",
                              "He stops and looks at the tower.",
                          "She lifts her head and looks at the sky.")]])
def test_bakilan_yer(eylem, beklenen):
    """"Eyes on the lever", "looks down at the letter" bakışın yeridir; bir anlık bakış klip boyunca sürmez."""
    assert oh.baktigi(eylem) == beklenen


@pytest.mark.parametrize("yer, olay, kalan", [
    ("The wooden plank lies across the gap, its rough brown surface gleaming in the light. The walls crumble.", "He steadies the rough plank, both hands gripping its ends as he pushes it into place.", "The walls crumble."),
    ("The wooden plank lies across the gap.", "He steadies the plank as the goat steps onto it.", None),
    ("The wooden plank lies across the gap.", "He lifts the heavy lantern above the plank.", None),
    ("The iron door stands at the end of the hall.", "He pushes the iron door.", None),
    ("The stone bridge spans the gorge; a river runs below.", "He carries the boy across the stone bridge.", None),
    ("A ladder leans against the wall; the roof is torn open.", "She sets the ladder upright and climbs.", "The roof is torn open.")])
def test_yerine_koyulan_esya_yerde_bir_daha_yazilmaz(yer, olay, kalan):
    """Yer tarifinde kalas çukurun üstünde, olayda adamın elindeydi: klipte iki kalas çıktı (31 Aralık, bipddbg3)."""
    assert oh.yerine_koyulan(yer, olay) == (yer if kalan is None else kalan)


@pytest.mark.parametrize("yer, yonsuz, beklenen", [
    ("The goal, a safe crossing, lies on the left, the crumbling stone walls stand on the right.", True, "The crumbling stone walls."),
    ("The goal, a safe crossing, lies on the left, the crumbling stone walls stand on the right.", False, "The crumbling stone walls stand on the right."),
    ("The goal, the old lighthouse, lies on the left, the sea on the right.", True, "The old lighthouse, the sea."),
    ("The goal, the old lighthouse, lies on the left, the sea on the right.", False, "The old lighthouse lies on the left, the sea on the right.")])
def test_hedef_sozu_yerde_esyasiyla_yazilir(yer, yonsuz, beklenen):
    """"The goal, a safe crossing,, the crumbling stone walls" klip metnine öyle giriyordu (31 Aralık, bipddbg3)."""
    assert oh._gorunum("", "", yer, tam_yer=True, yonsuz=yonsuz) == beklenen


@pytest.mark.parametrize("olay, beklenen", [
    ("He lunges forward, both arms pressing the soaked cloth deep into the crack.", "He leans forward, both arms pressing the soaked cloth deep into the crack."),
    ("He lunges toward the ground, his fingers grasping the toy stone.", "He leans toward the ground, his fingers grasping the toy stone."),
    ("The old man lunges forward, both of his arms wrapped around the leather reins.", "The old man leans forward, both of his arms wrapped around the leather reins."),
    ("She surges forward, shoving the cart uphill.", "She leans forward, shoving the cart uphill."),
    # Gerçek hamle: uzanır, silahla atılır, koşar
    ("He lunges forward, his hand reaching for the falling lantern.", None),
    ("He lunges forward, both hands gripping the spear.", None),
    ("He lunges across the gap and grabs the rope.", None),
    ("A wave surges over the deck, pushing the barrels aside.", None)])
def test_elleri_is_basinda_olan_kisi_hamle_yapmaz(olay, beklenen):
    """Bez bastıran adamın klip metni "He lunges forward" diyordu: bacağı suyun üstüne savruldu (1 Ocak, clbi6f7x)."""
    x = DEMIRCI + f" A stone forge with a dirt floor. {olay} Medium shot at eye level." + SON
    y = DEMIRCI + " A stone forge with a dirt floor. He walks to the door. Medium shot at eye level." + SON
    metin = oh.hareket_metni([x, y])[x]
    assert metin.startswith(beklenen or olay) and ("Fast, energetic" in metin) == (beklenen is None and "surges" not in olay)


@pytest.mark.parametrize("yerler, beklenen", [
    (["A small wooden dock stretches over the water.", "The target water lies on the left, the dock stands on the right."], ["A small wooden dock stretches over the water."]),
    (["A wide meadow under a grey sky.", "The old house stands on the left, a wooden fence on the right."], ["A wide meadow under a grey sky.", "The old house, a wooden fence."]),
    (["A stone house by the road.", "The old house stands on the left."], ["A stone house by the road.", "The old house."]),
    (["A wide meadow.", "A wide meadow."], ["A wide meadow.", "A wide meadow."])])
def test_yonu_dusen_cumlede_anlatilmis_ad_yinelenmez(yerler, beklenen):
    """Klip metninde "The target water, the dock." kalıyordu; başka yerde yazmayan ev ise düşmez (25 Aralık'ta kaybolmuştu)."""
    assert oh._yonsuz(yerler) == beklenen


def test_konusan_kisinin_bakisi_yazilmaz():
    x = DEMIRCI + " A stone forge with a dirt floor. He pours the oil into the lamp. Medium shot at eye level." + SON
    y = DEMIRCI + " A stone forge with a dirt floor. He walks to the door. Medium shot at eye level." + SON
    assert "His eyes stay on what his hands are doing." in oh.hareket_metni([x, y])[x]
    assert "eyes stay" not in oh.hareket_metni([x, y], konusan={x})[x]


@pytest.mark.parametrize("kisi", ["A blind old carpenter in a brown shirt.", "An old man with bandaged eyes and a grey coat.", "A young man in dark glasses and a black suit."])
def test_gormeyen_kisi_eline_bakmaz(kisi):
    assert oh._bakisli("He carves a wooden bird.", "He carves a wooden bird.", kisi, True) == "He carves a wooden bird."


KENAN = ("A man in his mid-forties, lean and weathered, short graying hair with a thin beard, wearing a faded charcoal work shirt with a bright green leather strap across his chest, "
         "sturdy dark denim trousers, and scuffed brown leather work boots. ")
TAVAN = ("Interior of a cramped attic room, wooden beams darkened by age, plaster walls cracked, floor slick with rising flood water that glistens under a soft warm light; "
         "the water lies on the left, the wooden rafters stand on the right; late afternoon sky visible through a small cracked window. ")
BALTA = "Key object: the axe, a heavy steel-head axe with a worn wooden handle. "


@pytest.mark.parametrize("cumle, yer", [
    ("He swings the axe upward, water splashing over his boots as he strikes the wooden beam.", "the wooden beam"),
    ("She swings the pickaxe hard at the frozen ground.", "the frozen ground"), ("He hammers the glowing blade on the anvil.", "the glowing blade"),
    ("He swings the heavy axe.", "the same spot"),
    ("He strikes the beam with the axe and it breaks.", ""), ("He swings the axe one last time.", ""), ("He strikes a match.", ""), ("She swings the lantern.", ""),
    ("Rain hammers the roof as he runs.", ""), ("He swings the axe at the wolf.", ""), ("His heart pounds.", ""), ("He throws the axe into the lake.", ""), ("He hits the brakes.", ""),
    ("He chops vegetables on a wooden board.", "the vegetables"), ("He pounds on a heavy wooden door with both fists.", "the heavy wooden door"), ("The hammer strikes the anvil.", "the anvil"),
    ("He hammers the nail into the hull.", "the nail"), ("She keeps hammering the loose plank.", "the loose plank"), ("He runs through the pounding rain.", ""), ("He puts the bread on the chopping board.", ""),
    ("The hammering wind shakes the house.", ""), ("He hacks into the server.", ""), ("He hacks the terminal while alarms flash.", ""), ("He swings the axe over his shoulder and walks into the forest.", ""),
    ("He brings the hammer to the old man.", ""), ("He hits the brakes as the hammer slides off the seat.", ""), ("He slams the door, the axe in his other hand.", ""), ("Feet pounding on the road, he runs.", ""),
    ("The horse pounds along the track.", ""), ("He hits the button with the hammer.", ""), ("The rain hammers the roof as he waits.", ""), ("The boxer hits the heavy bag.", "")])
def test_aletle_vurulan_yer(cumle, yer):
    assert oh.vurulan(cumle) == yer


def test_vurus_klibin_sonuna_kadar_surer():
    """Balta "bir iki saniyede biten hızlı hareket" istenince 1,5. saniyede indi, adam kalan sürede boş durdu (31 Aralık, b5t229ac)."""
    x = KENAN + TAVAN + BALTA + "He swings the axe upward as he strikes the wooden beam. He thinks of Mira, trapped above. Dust falls on his sleeve." + SON
    m = oh.hareket_metni([x, KENAN + TAVAN + "He runs up the stairs." + SON], tam_yer=True)[x]
    assert m.startswith("He swings the axe upward as he strikes the wooden beam. Blow after blow lands on the wooden beam, and the work goes on until the very last moment. ")
    assert oh.SAKIN_TEMPO in m and "within a second or two" not in m and "Mira" not in m
    assert "a heavy steel-head single-bladed axe with a worn wooden handle. The axe keeps exactly the same shape" in m


def test_uzun_yazilan_kayis_pantolonu_dusurmez():
    """Çapraz kayışın yolu yazılınca tarif 70 sözcüğü geçti, geniş planda görünen pantolon klip metninden düştü (31 Aralık)."""
    kisi = ("A man in his mid-forties, lean and weathered, short graying hair with a thin beard, deep-set brown eyes, a small scar over his left eyebrow, wearing a faded charcoal work shirt with rolled sleeves "
            "under a bright green leather strap running diagonally over the outside of his clothes from the left shoulder down to the right hip, sturdy dark denim trousers, "
            "worn brown leather boots, one bright crimson scarf around his neck.")
    assert 70 < len(kisi.split()) <= oh.KISI_SOZCUK and oh._kisi_kisalt(kisi) == kisi


def test_eriyen_ya_da_bukulen_esyanin_bicimi_ayni_kalir_denmez():
    for sahne, sert in (("He bends the key in the fire until it glows.", False), ("The key slowly melts in the crucible.", False), ("He holds the key against his chest.", True)):
        assert ("keeps exactly the same shape" in oh._nesne_cumlesi("the key, a small brass key with a round head.", sahne, sahne)) is sert, sahne


def test_cekilemeyen_cumle_klibe_girmez():
    m = oh._eylem("He opens the letter. He feels the weight of the years. She remembers the war. His hands shake. A close-up shot holds.", KENAN)
    assert m == "He opens the letter. His hands shake. A close-up shot holds."
    assert "feels along the wall" in oh._eylem("He opens the door. He feels along the wall for the switch.", KENAN)
    assert oh._eylem("He hears a faint cry.", KENAN) == "He hears a faint cry."                 # tek cümle kalır


def test_yakin_planda_kadrajin_altindaki_yazilmaz():
    """Kilitli yakın planda metin pantolonu ve botları anlatınca görüntü yüzden bacaklara indi (31 Aralık, b5t229ac, 6-10. saniye)."""
    x = KENAN + TAVAN + "He strikes the beam, water splashing over his boots. A close-up shot, shallow depth of field." + SON
    y = KENAN + TAVAN + "He walks to the window. Wide shot." + SON
    eski, yeni = (oh.hareket_metni([x, y], tam_yer=True, yakin=yk, kilitli={x})[x] for yk in ((), {x}))
    assert all(s in eski for s in ("boots", "trousers", "floor slick", "the water lies on the left"))
    assert not any(s in yeni for s in ("boots", "trousers", "floor", "water")) and "bright green leather strap across his chest" in yeni and "cracked window" in yeni


def test_su_basan_ev_kuru_anlatilmaz_yonler_yuruyen_kamerada_duser():
    x, y = (KENAN + TAVAN + e + SON for e in ("He walks to the window.", "He runs up the stairs."))
    m = oh.hareket_metni([x, y], tam_yer=True, kilitli={y})
    assert all("floor slick with rising flood water" in s for s in m.values())
    assert "; the water, the wooden rafters; late afternoon sky" in m[x] and "the water lies on the left" in m[y]
