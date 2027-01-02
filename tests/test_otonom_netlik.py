"""Bulanıklık isteyen sözler sahne metninden çıkar, üretime net görüntü isteği gider."""
import json
import re
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "video"), str(KOK / "video/runpod")]

import otonom_kareler as k  # noqa: E402
import otonom_netlik as k_netlik  # noqa: E402
import otonom_uretim as u  # noqa: E402
from otonom_netlik import aile_adiyla, arabanin_icinde, aletle_isler, tekerlekli, dusen_esya, eksik_yan, hep_birlikte, ikiye_bolen, yatik_merdiven  # noqa: E402
from otonom_netlik import evladin_yasi  # noqa: E402
from otonom_netlik import (tezgahta, yerindeki_esya, agir_is, sargili_hayvan, ayak_renkli, ayakkabili, boynuzlu, damlali_su, esli_giysi, dokmeden, DERIN, cizilir, gelip_sarilan, lifsiz, elinde_kalir,  # noqa: E402
                           genc_yuz, giyen, havadaki_el, havuz_disinda, hayvan_izi, hayvandan_sonra, hayvanla_yuz_yuze, iki_yuz, koyu_gri, kucakta_oturan, netlestir, pantolonlu, renk_notu, tirmanan,  # noqa: E402
                           su_halkasi, takili_esya, tam_boy, tozsuz, ustunde_duran, virgullu, yasiyla_anilan, yatan_kalir)

BULANIK = re.compile(r"shallow|blur|bokeh|out[- ]of[- ]focus|soft[- ]focus|tilt[- ]shift|rack focus", re.I)


@pytest.mark.parametrize("metin,yeni", [
    ("A close-up shot pushes in on the action, shallow depth of field.", f"A close-up shot pushes in on the action, {DERIN}."),
    ("A medium profile shot drifts with the action, the background softly blurred.", "A medium profile shot drifts with the action, the background in sharp focus."),
    ("Macro miniature diorama look, tilt-shift depth of field, tiny realistic props", f"Macro miniature diorama look, {DERIN}, tiny realistic props"),
    ("Shallow depth of field, eye-level.", "Deep focus from the foreground to the background, eye-level."),
    ("Close-up over the old man's blurred shoulder, the girl's face sharp.", "Close-up over the old man's shoulder, the girl's face sharp."),
    ("A blurred coil of rope sits in the corner beside an out-of-focus lantern.", "A coil of rope sits in the corner beside a lantern."),
    ("She stands against a heavily blurred background.", "She stands against a sharp background."),
    ("The dark pine thicket is blurred in the distance.", "The dark pine thicket is in sharp focus in the distance."),
    ("The background is out of focus, the crowd is blurred behind him.", "The background in sharp focus, the crowd is in sharp focus behind him."),
    ("A quick rack focus to the key, with soft creamy bokeh.", f"A quick push-in to the key, with {DERIN}."),
    ("He sprints past with natural motion blur.", "He sprints past with crisp movement."),
    ("A stalagmite stands blurred in front, she moves in the middle.", "A stalagmite stands in front, she moves in the middle."),
    ("A wooden post slides softly blurred in front, the lights hang out of focus behind him.", "A wooden post slides in front, the lights hang behind him."),
    ("He runs. Blurred ripples cross the near foreground.", "He runs. Ripples cross the near foreground."),
    ("The background remains out of focus. Dust drifts.", "The background in sharp focus. Dust drifts."), ("The barn behind him remains out of focus.", "The barn behind him remains in sharp focus."),
    ("The background remains dark and out of focus.", "The background remains dark."), ("The background dissolves into soft bokeh.", "The background in sharp focus."),
    ("The background looks blurry, the lamp flickers.", "The background in sharp focus, the lamp flickers."),
])
def test_bulaniklik_isteyen_soz_net_goruntuye_cevrilir(metin, yeni):
    assert netlestir(metin) == yeni == netlestir(yeni) and not BULANIK.search(yeni)


@pytest.mark.parametrize("metin", [
    "Her vision remains blurred.",
    "Her vision is blurred by tears.", "He runs. Blurred by tears, her eyes close.", "The train passes blurred by speed.", "Tears blur her eyes.", "The world blurs past the train window.", "Slow push-in, focus on the eyes.",
    "Natural sunlight, wide depth of field.", "He walks out of the background, focus on what lies ahead.", "Drifting mist hides the shallow stream.",
    "In the background focus shifts to the old lighthouse."])
def test_olay_ve_net_cekim_sozu_degismez(metin):
    assert netlestir(metin) == metin


def test_botun_kendi_cekim_ve_stil_sozleri_bulaniklik_istemez():
    """Bot dosyası başka sözle gelse de üretime net hâli gider: hazır kamera cümleleri ve stiller oradan okunur."""
    bot = "".join((KOK / "video/telegram" / x).read_text(encoding="utf-8") for x in ("tarz.js", "cloudflare_worker.js"))
    sozler = re.findall(r'gorsel: "([^"]+)"', bot) + [x for x in re.findall(r"`([^`]+)`", re.search(r"const uygunKamera = (.+?)\n};", bot, re.S)[1]) if re.search(r"\bshot\b|Close-up of the", x)]
    assert len(sozler) > 50
    assert not [x for x in sozler if BULANIK.search(netlestir(x))]


def test_ortak_bas_ve_son_ayrimi_bozulmaz():
    """Kare ve klip kodu kahramanı ve stili sahnelerin ortak cümlelerinden bulur: dönüşüm bütün sahnelerde aynı olmalı."""
    bas, son = "A tall old man in a yellow coat. A stone pier over a gray sea.", "Film frame shot on 35mm, shallow depth of field, natural film grain."
    sahne = [f"{bas} {x} {son}" for x in ("He lifts a rope. Close-up shot, the background softly blurred.", "He runs home. Wide shot, 24mm lens.")]
    (_, _, eski, eski_son, _), (_, _, yeni, yeni_son, _) = k.yerlere_ayir(sahne), k.yerlere_ayir([netlestir(x) for x in sahne])
    assert yeni_son == netlestir(eski_son) != eski_son and yeni == [netlestir(x) for x in eski]


def test_uretime_giden_metinde_bulaniklik_istegi_kalmaz(tmp_path, monkeypatch):
    """Kuyrukta bekleyen eski iş ve ara plan da temizlenir, nota yazılır."""
    giden = []
    monkeypatch.setattr(u, "CIKTI", str(tmp_path))
    monkeypatch.setattr(u, "_paralel_ses_olur", lambda: False)
    monkeypatch.setattr(u, "goruntu_uret", lambda prompt, *_: giden.append(prompt))
    bas, son = "A tall old man in a yellow coat. A stone pier.", "Film frame, shallow depth of field."
    sahne = [f"{bas} {x} {son}" for x in ("He lifts a rope.", "He runs home.", "He opens the door.")]
    ara = [{"sahne": 2, "prompt": f"{bas} His hand grips a rope, the background softly blurred. {son}"}]

    def yap(sahne, ara):
        return u.uret_video("7", " ||| ".join(sahne), "Bir. ||| İki. ||| Üç.", 15, "720p60", "oto", True, "Deniz", sys.executable, None, lambda _: None,
                            ara_cekimler=ara)["notlar"]
    notlar = yap(sahne, ara)
    assert len(giden[0].split("|||")) == 4 and not BULANIK.search(giden[0]) and giden[0].count(DERIN) == 4
    assert [n for n in notlar if "bulanıklık isteği" in n] and not [n for n in yap(["a", "b", "c"], None) if "bulanıklık isteği" in n]


def test_klip_metni_hareketin_net_kalmasini_ister(tmp_path):
    kareler = []
    for i in range(2):
        kareler.append(str(tmp_path / f"{i}.png"))
        Path(kareler[-1]).write_bytes(bytes([i]))
    (tmp_path / "kareler.json").write_text(json.dumps({"kareler": kareler}))
    prompt = " ||| ".join(f"A brown dog with white paws. A sunny park. {x} 35mm film." for x in ("The dog runs. Wide shot.", "The dog sleeps. Close-up shot."))
    for i in u.kandinsky.isler_yap(prompt, 2, str(tmp_path / "kareler.json"), 7, "is1", str(tmp_path)):
        assert i["metin"].count(u.kandinsky.NET + u.kandinsky.MEKAN) == 1


def test_su_yuzundeki_halka_dalgacik_diye_yazilir():
    """"Rings spread on the water around him": fokun çevresine altı metal halka çizildi (29 Aralık)."""
    for once, sonra in (("Rings spread on the water around him.", "Ripples spread on the water around him."), ("The stone sinks and slow rings widen across the pond.", "The stone sinks and slow ripples widen across the pond."),
                        ("A leaf drops into the lake in wide, soft rings.", "A leaf drops into the lake in wide, soft ripples."), ("The puddle trembles, a ring spreads from the drop.", "The puddle trembles, a ripple spreads from the drop."),
                        ("Her finger sends small rings across the milk.", "Her finger sends small ripples across the milk."), ("Rings of water close over the stone.", "Ripples close over the stone.")):
        assert su_halkasi(once) == sonra and su_halkasi(sonra) == sonra
    for ayni in ("Smoke rings drift over the river.", "Iron rings hang on the pier wall above the water.", "A ring falls into the well.", "Rings spread on the wooden table.", "Gold rings glitter in the water.",
                 "He rings the bell by the sea.", "The phone rings by the pool.", "Two boxing rings. The river runs.", "She takes off her rings and washes her hands in the river."):
        assert su_halkasi(ayni) == ayni


GOCEBE = ("A weathered nomad in his late thirties, lean and sun-scorched, dark brown eyes, sun-bleached hair tied back, wearing a sand-colored raincoat and weathered brown "
          "leather ankle boots. A weathered wooden crate stands on the right.")


def test_elliden_genc_kisi_yasli_cizdiren_sozlerle_anlatilmaz():
    """Susuz Göçebe otuz sekiz yaşında yazıldı, ak saçlı ve altmışında çizildi (29 Aralık)."""
    for once, sonra in (
            (GOCEBE, "A nomad in his late thirties, lean and suntanned, dark brown eyes, light brown hair tied back, wearing a sand-colored raincoat and weathered brown "
                     "leather ankle boots. A weathered wooden crate stands on the right."),
            ("X. ||| A weathered old fisherman of forty-two, weathered face, sun-bleached brown hair.", "X. ||| An old fisherman of forty-two, suntanned face, sun-bleached brown hair."),
            ("A lean, weathered man of forty with a weathered olive skin tone.", "A lean man of forty with a suntanned olive skin tone."),
            ("A weathered desert guide, 45 years old, in a weathered coat.", "A desert guide, 45 years old, in a weathered coat."),
            ("A weathered 38-year-old sailor with sun-bleached hair.", "A 38-year-old sailor with light brown hair."),
            ("A shepherd in her forties, hair bleached by the desert sun, weathered and thin.", "A shepherd in her forties, light brown hair, suntanned and thin.")):
        assert genc_yuz(once) == sonra and genc_yuz(sonra) == sonra and cizilir(once) == sonra
    for ayni in ("A weathered nomad in his late sixties, sun-scorched, sun-bleached hair.", "A wooden boat of twenty feet, weathered and grey.", "A weathered statue of thirty soldiers.",
                 "A weathered boat carries a boy of fourteen.", "A man in his thirties wearing a weathered leather jacket.", "A weathered old sailor with white hair."):
        assert genc_yuz(ayni) == ayni


def test_hayvanin_izi_insan_ayagi_cizdirmez():
    """"The camel tracks, a faint line of moist footprints" beş parmaklı insan ayağı çizdirdi (29 Aralık)."""
    for once, sonra in (
            ("Key object: the camel tracks, a faint line of moist footprints, the sand within the tracks dark. The tracks end at the water.",
             "Key object: the camel hoofprints, a faint line of moist hoofprints, the sand within the hoofprints dark. The hoofprints end at the water."),
            ("The wolf's fresh tracks cross the snow. He follows the tracks.", "The wolf's fresh paw prints cross the snow. He follows the paw prints."),
            ("The bear leaves deep footprints.", "The bear leaves deep paw prints."),
            ("She finds the footprints of a small fox.", "She finds the paw prints of a small fox."), ("Bear tracks in the mud, his own footprints beside them.", "Bear paw prints in the mud, his own footprints beside them.")):
        assert hayvan_izi(once) == sonra and hayvan_izi(sonra) == sonra and cizilir(once) == sonra
    for ayni in ("The wolf tracks the scent.", "The dog tracks it down.", "Train tracks cross the snow.", "His footprints cross the sand.", "The camera tracks the horse.", "A horse stands by the railway tracks.",
                 "The dog runs along the train tracks.", "Bird tracks in the snow.", "The dog finds boot prints in the mud.", "The cow stands on the tracks."):
        assert hayvan_izi(ayni) == ayni, hayvan_izi(ayni)


def test_boyu_yazan_montun_altina_pantolon_yazilir():
    """Göçebe diz boyu yağmurluğun altında çıplak bacakla çizildi: tarifinde pantolon yoktu (29 Aralık)."""
    once = "A nomad in his late thirties, lean, wearing a sand-colored, knee-length raincoat with a wide collar and brown ankle boots. A desert."
    sonra = once.replace("wearing a", "wearing plain dark trousers, a")
    assert pantolonlu(once) == sonra and pantolonlu(sonra) == sonra and cizilir(once) == sonra.replace("dark", "dark grey")
    for ayni in ("A woman in her thirties, wearing a knee-length coat and boots.", "A man of 40 wearing a knee-length coat over black trousers.", "A man wearing a long black coat.",
                 "A lean man wearing a blue judogi and a waist-length vest over his uniform.", "A robot wearing a waist-length cape.", "A man walks past a knee-length coat on a hanger."):
        assert pantolonlu(ayni) == ayni


@pytest.mark.parametrize("once,sonra", [
    ("Second character: the Mira, 5-year-old girl with short brown hair, wearing a tiny red sweater and muddy shoes, small and fragile, clutching a worn stuffed rabbit.",
     "Second character: the Mira, 5-year-old girl with short brown hair, wearing plain dark trousers, a tiny red sweater and muddy shoes, small and fragile, clutching a worn stuffed rabbit."),
    ("A courier in his twenties, about 1.78 m tall, wearing a bright orange rain jacket.", "A courier in his twenties, about 1.78 m tall, wearing plain dark trousers, a bright orange rain jacket."),
    ("A postwoman of 32, wearing a yellow parka and a red hat.", "A postwoman of 32, wearing plain dark trousers, a yellow parka and a red hat."),
])
def test_alti_yazmayan_insana_pantolon_yazilir(once, sonra):
    """Çocuğun altında ne olduğu yazmıyordu: bir sahnede kırmızı etek, ötekinde bej şort çizildi (b5t229ac, 31 Aralık)."""
    assert pantolonlu(once) == sonra and pantolonlu(sonra) == sonra


@pytest.mark.parametrize("ayni", [
    "A girl of seven, wearing a red sweater and a blue skirt.", "A man in his 40s, wearing a linen shirt and beige chinos.", "A woman wearing a red summer dress and a denim jacket.",
    "The mouse, a tiny brown field mouse, wearing a miniature yellow knitted sweater.",
    "A baby boy wearing a yellow knitted sweater.", "A woman in her forties, wearing a long flowing wool coat over a white blouse.",
    "A boy of six, wearing a long oversized sweater, barefoot.", "A robot with a man's voice, wearing a red vest.",
    "A man in his 40s, wearing a wet shirt and swimming goggles.", "A cat in his prime, wearing a silk vest.",
])
def test_alti_yazan_hayvan_ve_bebek_oldugu_gibi_kalir(ayni):
    assert pantolonlu(ayni) == ayni


def test_olaydaki_koyu_pantolon_tarifteki_rengini_korur():
    """226. prova, 1 Ocak: kahverengi pantolonlu kadının sahnesine "dark grey canvas trousers" yazılıyordu."""
    film = "A woman, wearing a linen tunic, dark brown canvas trousers and boots. She pushes. Mud splatters against the dark canvas trousers."
    assert koyu_gri(film) == film
    assert koyu_gri("A man, wearing black boots and dark trousers. He wipes his dark trousers.") == "A man, wearing black boots and dark grey trousers. He wipes his dark grey trousers."


def test_rengi_yazmayan_koyu_pantolon_koyu_gri_yazilir():
    """"Plain dark trousers" ana karede gri, yan portrede lacivert çizildi (30 Aralık): giysinin rengi filmin her karesinde aynı olsun."""
    for once, sonra in (("wearing plain dark trousers, a coat", "wearing plain dark grey trousers, a coat"), ("a coat, dark wool trousers and boots", "a coat, dark grey wool trousers and boots"),
                        ("in a long plain dark skirt", "in a long plain dark grey skirt"), ("Dark, loose cotton pants", "Dark grey, loose cotton pants"), ("dark-colored trousers", "dark grey trousers")):
        assert koyu_gri(once) == sonra and koyu_gri(sonra) == sonra and cizilir(once) == sonra
    for ayni in ("dark blue trousers", "dark leather trousers", "dark brown wool trousers", "black trousers", "a dark coat over grey trousers", "He walks into the dark. His trousers are wet.", "dark eyes, brown trousers",
                 "dark-haired, in grey trousers", "the dark hem of the skirt"):
        assert koyu_gri(ayni) == ayni


def test_uretim_su_halkasini_dalgacik_diye_cizdirir(monkeypatch, tmp_path):
    giden = []
    monkeypatch.setattr(u, "CIKTI", str(tmp_path))
    monkeypatch.setattr(u, "_paralel_ses_olur", lambda: False)
    monkeypatch.setattr(u, "goruntu_uret", lambda prompt, *_: giden.append(prompt))
    sahne = [f"An old fisherman in a yellow coat. A stone pier. {x} Film frame." for x in ("Rings spread on the water around him.", "He runs home.", "He opens the door.")]
    u.uret_video("7", " ||| ".join(sahne), "Bir. ||| İki. ||| Üç.", 15, "720p60", "oto", True, "Deniz", sys.executable, None, lambda _: None)
    assert "Ripples spread on the water" in giden[0] and "Rings" not in giden[0]


@pytest.mark.parametrize("metin, beklenen", [
    ("A shallow basin of dry clay sits on the left.", "A dried-up hollow with a floor of flat, cracked bare clay sits on the left."),
    ("He kneels in a wide, empty basin of cracked, dry mud. He climbs out of the basin.",
     "He kneels in a dried-up hollow with a floor of flat, cracked bare mud. He climbs out of the dried-up hollow."),
    ("An old dried-up basin lies ahead.", "A dried-up hollow with a floor of flat, cracked bare clay lies ahead."),
    ("She walks across the parched clay basin.", "She walks across the dried-up hollow with a floor of flat, cracked bare clay.")])
def test_kuru_havuz_sulu_canak_diye_yazilmaz(metin, beklenen):
    """Susuz Göçebe'de "a shallow basin of dry clay" su dolu bir havuz çizildi."""
    assert cizilir(metin) == beklenen
    assert cizilir(beklenen) == beklenen


@pytest.mark.parametrize("metin", [
    "He washes his hands in a clay basin.", "A marble basin of clear water stands in the courtyard.", "She dries the basin with a cloth.",
    "A potter fills the basin with dry clay.", "A dry towel hangs over the basin.",
    "Leaves lie in the cracked basin of the old fountain.", "A cracked basin stands on the kitchen shelf.", "An old dry basin stands by the well."])
def test_gercek_legen_cukur_olmaz(metin):
    assert cizilir(metin) == metin


@pytest.mark.parametrize("metin, beklenen", [
    ("Walls of rough stone with iron hooks and a single brass lantern hanging unlit on its hook; the pot lies on the left.",
     "Walls of rough stone with iron hooks and a single dark, unlit brass lantern with empty black glass and no flame hanging on its hook; the pot lies on the left."),
    ("An unlit oil lamp stands on the table.", "A dark, unlit oil lamp with empty black glass and no flame stands on the table."),
    ("He carries an unlit iron lantern with cracked green glass.", "He carries a dark, unlit iron lantern with cracked green glass and no flame."),
    ("Soft lantern light fills the room. An unlit lantern hangs by the door.",
     "Soft lantern light fills the room. A dark, unlit lantern with empty black glass and no flame hangs by the door.")])
def test_sonuk_fener_karanlik_camla_yazilir(metin, beklenen):
    """30 Aralık'ın H100 filminde "hanging unlit" fener iki sahnede yandı; camı karanlık yazılınca dört çizimin dördünde sönük."""
    assert cizilir(metin) == beklenen
    assert cizilir(beklenen) == beklenen
    # Yeniden çizilen sahnenin ham metni, düzeltilmiş öteki sahnelerle aynı olur
    assert cizilir(f"{beklenen} ||| {metin}") == f"{beklenen} ||| {beklenen}"


@pytest.mark.parametrize("metin", [
    "An unlit lantern hangs by the door. ||| He lights the lantern with a match.", "An unlit lantern hangs by the door. ||| He strikes a match and warm light fills the hut.",
    "An unlit lantern hangs by the door. ||| The lantern flickers to life.", "He lifts the unlit lantern and lights it.", "An unlit paper lantern sways in the wind.",
    "An unlit candle stands on the table.", "A brass lantern hangs on its hook.", "A lit lantern hangs by the door.", "One tall iron lamp, dark and unlit."])
def test_yanan_ya_da_camsiz_fenere_dokunulmaz(metin):
    assert cizilir(metin) == metin


@pytest.mark.parametrize("metin, beklenen", [
    ("wearing a coarse charcoal wool shirt with a high collar, faded brown trousers", "wearing a coarse charcoal wool shirt with a small folded collar, faded brown trousers"),
    ("a heavy navy blue technical parka with a high stiff collar", None),
    ("a white high-collared shirt and a white cravat", None),
    ("a white shirt with a high collar and a black cravat", None),
    ("a linen shirt with a white collar", None)])
def test_gomlegin_dik_yakasi_devrik_yazilir(metin, beklenen):
    """Bütün kareler devrik yaka verdi, klip metnindeki "high" yakayı klip içinde büyüttü (30 Aralık, alz5c0g9)."""
    assert cizilir(metin) == (beklenen or metin)


@pytest.mark.parametrize("metin, beklenen", [
    ("A man, short salt-and-pepper hair; long dark brown canvas coat, worn boots. He stops; the dog barks.",
     "A man, short salt-and-pepper hair, long dark brown canvas coat, worn boots. He stops; the dog barks."),
    ("A boy. He runs. Second character: the girl, blonde hair; a red coat. Key object: the box, small; brass. ||| A boy; a cap. The sky; the sea.",
     "A boy. He runs. Second character: the girl, blonde hair, a red coat. Key object: the box, small, brass. ||| A boy, a cap. The sky; the sea."),
])
def test_tarifteki_noktali_virgul_virgul_olur(metin, beklenen):
    """31 Aralık, iki avcı provası: saçla mont tek parça sayıldı, avcının el kırpığının metninden mont da düştü."""
    assert virgullu(metin) == beklenen


@pytest.mark.parametrize("cumle, kalan", [
    ("The dim light from the window illuminates the dust in the air.", ""),
    ("The light catches the floating dust motes in the air.", ""), ("Tiny dust motes dance in the shafts of pale blue light.", ""),
    ("Dust particles swirl in the stale air, catching the faint light.", ""), ("Dust particles dance in the heavy, hot air.", ""),
    ("The air is thick with dust motes in the warm, low-light atmosphere.", ""), ("The atmosphere is dusty and calm.", "The atmosphere is calm."),
    ("Pale blue daylight filters through high cracks, dusty air, soft natural light.", "Pale blue daylight filters through high cracks, soft natural light."),
    ("Lamplight strikes from the right, one half of her face stays in shadow, dust drifts through it.", "Lamplight strikes from the right, one half of her face stays in shadow."),
    ("The window leaves half of his face in shadow while dust drifts across the beam.", "The window leaves half of his face in shadow."),
    ("Dust swirls, soft film grain adds melancholy.", "Soft film grain adds melancholy."),
    *((x, x) for x in ("Dust rises from the dry ground under their weight.", "Dust swirls around her boots.", "He walks through the dust.", "The sunlight catches the dust on his coat.",
                       "A dusty lamp hangs in the light.", "Snow particles spray from the impact point.", "He blows on the book. Dust floats in the light.",
                       "Golden dust particles sparkle in the air.", "He hammers the stone. Dust hangs in the air.", "She sweeps the floor. Dust floats in the light.")),
])
def test_isikta_ucusan_toz_yazilmaz_olayin_kaldirdigi_kalir(cumle, kalan):
    """31 Aralık, iki avcı provası: uçuşan toz sözü kareyi soldurdu, montun üstüne beyaz benekler serpti."""
    dolu = f"A man in a coat. He sits by the golden lamp. {cumle} She waits; the rain falls. Close-up shot."
    assert tozsuz(dolu) == cizilir(dolu) == " ".join(x for x in ("A man in a coat. He sits by the golden lamp.", kalan, "She waits; the rain falls. Close-up shot.") if x)


def test_tozsuz_sahneler_ayri_okunur():
    """Bir sahnede üflenen toz ötekinin uçuşan tozunu tutmaz; tozu anmayan metin olduğu gibi döner."""
    assert tozsuz("He sits. Dust floats in the lamp light. ||| He blows on the book. Dust floats in the lamp light.") == "He sits. ||| He blows on the book. Dust floats in the lamp light."
    # Tozu kaldıran sahnede de yer cümlesi ötekilerle aynı çıkar
    yer, temiz = "A man. The attic is old. The atmosphere is dusty and calm.", "A man. The attic is old. The atmosphere is calm."
    olaylar = ("He sits.", "He sweeps the floor. Dust floats in the light.", "He runs.")
    assert [" ".join(x.split()) for x in tozsuz(" ||| ".join(f"{yer} {x}" for x in olaylar)).split("|||")] == [f"{temiz} {x}" for x in olaylar]
    assert tozsuz("Dust floats in the lamp light. Adventure film frame, sweeping natural landscape.") == "Adventure film frame, sweeping natural landscape."
    assert tozsuz("He sits.  Rain falls ||| He runs") == "He sits.  Rain falls ||| He runs"


_KIZ = "Second character: the girl, a seven-year-old girl, blonde braided hair, a pale yellow cotton dress."


@pytest.mark.parametrize(("ikinci", "olay", "cekim", "yeni"), [
    # Köpekli çocuklar provası (31 Aralık): tek yüz istenince kız çizilmedi, örgüsü oğlana geçti
    (_KIZ, "He and the girl strain against the gate, legs digging into the stone.", "A close-up of the face, handheld shot.", "A medium two-shot of both faces, handheld shot."),
    (_KIZ, "The boy and the girl push the door.", "Close-up shot, eye level.", "Medium two-shot of both faces, eye level."),
    (_KIZ, "They push the gate together.", "Close-up of their faces, low light.", "Medium two-shot of both faces, low light."),
    (_KIZ, "He and the girl run.", "The camera holds an extreme close-up of his face, low light.", "The camera holds a medium two-shot of both faces, low light."),
    # Kız başka iş görüyorsa, yalnız karede olduğu yazıyorsa, ikinci hayvansa ya da çekim zaten genişse olduğu gibi kalır
    (_KIZ, "He strains against the gate. The girl watches him.", "A close-up of the face, handheld shot.", ""),
    (_KIZ, "He kneels. He and the girl are both in the frame.", "Close-up of his face, eye level.", ""),
    ("Second character: the dog, a small golden puppy.", "He and the dog run.", "Close-up of the face, eye level.", ""),
    (_KIZ, "He and the girl run.", "Waist-up medium shot, eye level.", ""),
    ("", "He and the girl run.", "Close-up of the face, eye level.", ""),
])
def test_iki_kisi_birlikte_is_gorurken_iki_yuz_istenir(ikinci, olay, cekim, yeni):
    def sahne(x):
        return " ".join(y for y in ("A boy in a teal tunic.", ikinci, olay, x, "Film frame.") if y)
    tek = "A boy in a teal tunic. He sits alone. A close-up of the face, still."
    assert iki_yuz(f"{sahne(cekim)} ||| {tek}") == f"{sahne(yeni or cekim)} ||| {tek}"
    assert (yeni or cekim) in cizilir(sahne(cekim))


KUNDAK = "in a white long-sleeved onesie, snugly swaddled in a {} blanket that covers both legs and feet"


@pytest.mark.parametrize("cumle, yeni", [
    ("Second character: the baby, a 6-month-old baby wrapped in a yellow blanket.", f"Second character: the baby, a 6-month-old baby {KUNDAK.format('yellow')}."),
    ("A newborn girl, warmly wrapped up in a soft pink blanket, sleeps in the cradle.", f"A newborn girl, {KUNDAK.format('soft pink')}, sleeps in the cradle."),
    ("The baby is swaddled in a grey wool blanket and smiles.", f"The baby is {KUNDAK.format('grey wool')} and smiles."),
    *((x, None) for x in ("A baby in blue pajamas wrapped in a yellow blanket.", "A baby fox wrapped in a yellow blanket.", "An old man wrapped in a yellow blanket.",
                          "A baby wrapped in a yellow blanket and a white wool hat.", "He wraps the baby in a yellow blanket.", "A baby wearing a red sweater, wrapped in a yellow blanket."))])
def test_kundaktaki_bebek_giyinik_cizilir(cumle, yeni):
    """Bebek provası (31 Aralık): giysisi yazılmayan bebek çıplak omuzlu, battaniyesi bir sahnede pantolon, ötekinde havlu olarak çizildi."""
    metin = cizilir(f"A small cabin. {cumle} Film look.")
    assert metin == f"A small cabin. {yeni or cumle} Film look." and cizilir(metin) == metin
    if yeni:                    # tarifte yazılınca olayda bir daha yazılmaz, her sahnede yazılır
        olay = "He rocks the baby wrapped in a yellow blanket."
        assert cizilir(f"{cumle} {olay} ||| {cumle} {olay}") == f"{yeni} {olay} ||| {yeni} {olay}"


@pytest.mark.parametrize("cumle, yeni", [
    ("He pours hot water from the kettle into a tin cup while the wind shakes the window.",
     "He holds the kettle by its handle in one hand and a tin cup in the other, his eyes on the cup, while the wind shakes the window. The kettle has only one spout."),
    ("The chemist pours blue liquid from a glass flask into the beaker, his eyes narrow.", "The chemist holds a glass flask of blue liquid in one hand and the beaker in the other, his eyes narrow."),
    ("He lifts the clay jug and pours cold milk into a mug.", "He holds the clay jug by its handle in one hand and a mug in the other, his eyes on the mug."),
    ("She lifts the old copper teapot and slowly pours the steaming tea into two small glass cups.", "She holds the old copper teapot by its handle above two small glass cups, her eyes on the cups. The teapot has only one spout."),
    ("He tilts the clay jug, pouring cold milk into the wooden bowl on the table.", "He holds the clay jug by its handle above the wooden bowl on the table, his eyes on the bowl."),
    ("He pours water from the jug into a wooden bowl held by the granddaughter, and the donkey drinks from the bowl.",
     "He holds the jug by its handle above a wooden bowl held by the granddaughter, his eyes on the bowl, and the donkey drinks from the bowl."),
    ("The smith pours the molten bronze from the crucible into the stone mould.", "The smith holds the crucible of molten bronze above the stone mould."),
    ("He pours hot soup into the bowl from the steel pot, steam rising.", "He holds the steel pot by its handle above the bowl, his eyes on the bowl, steam rising."),
    ("A tin cup stands on the windowsill. He pours water from the kettle into the cup.", "A tin cup stands on the windowsill. He holds the kettle by its handle above the cup, his eyes on the cup. The kettle has only one spout."),
    ("He slowly pours wine from the bottle into her glass and smiles.", "He holds the bottle of wine in one hand and her glass in the other, his eyes on the glass, and smiles."),
    *((x, None) for x in ("Rain pours down the window.", "Golden light pours from the lamp into the room.", "He pours sand from the bucket into the hole.", "She pours water into the cup.",
                          "He pours the water from one cup into another cup.", "He raises the bucket and pours the water over his head.", "They pour milk from the jug into the bowl.",
                          "She pours the water from the jug onto her hands."))])
def test_kare_dokmeden_onceki_ani_gosterir(cumle, yeni):
    """Bebek provası (31 Aralık): kare suyu dökülürken gösterince altı karenin altısında su çaydanlığın gövdesinden ya da sapından aktı."""
    kamera = "A close-up shot of his hands."
    assert dokmeden(f"{cumle} {kamera}") == f"{yeni or cumle} {kamera}"
    assert "pour" in cizilir(f"A small cabin. {cumle} Film look.")          # klibin metni değişmez, suyu o döker


@pytest.mark.parametrize("once,sonra", [
    ("Second character: the Yusuf, 8-year-old boy with messy black hair, wearing a cream linen tunic and brown trousers.",
     "Second character: the Yusuf, 8-year-old boy with messy black hair, wearing plain brown leather shoes, a cream linen tunic and brown trousers."),
    ("The captain, a tall woman in her forties, wearing a navy blue wool coat with brass buttons.",
     "The captain, a tall woman in her forties, wearing plain brown leather shoes, a navy blue wool coat with brass buttons."),
    ("A shepherd, a man of fifty, wearing a thick sweater and grey trousers. Deep snow covers the hill.",
     "A shepherd, a man of fifty, wearing plain brown leather boots, a thick sweater and grey trousers. Deep snow covers the hill."),
    # Kar pencerenin dışında: evdeki dede bot giymez
    ("An old man of seventy, wearing a grey cardigan and brown trousers. Snow falls outside the window.",
     "An old man of seventy, wearing plain brown leather shoes, a grey cardigan and brown trousers. Snow falls outside the window."),
    # Tuz düzlüğü ayakkabı değildir
    ("A boy of nine from the salt flats, wearing a red shirt and brown shorts.", "A boy of nine from the salt flats, wearing plain brown leather shoes, a red shirt and brown shorts."),
])
def test_ayagi_yazmayan_insana_ayni_ayakkabi_yazilir(once, sonra):
    """Liman ustasının provası (31 Aralık): ayağında ne olduğu yazmayan çocuk yalınayak, eski çağın kaptanı bugünün topuklu ayakkabısıyla çizildi."""
    assert ayakkabili(once) == sonra and ayakkabili(sonra) == sonra


@pytest.mark.parametrize("ayni", [
    "A boy of nine, wearing a red shirt, brown shorts and muddy shoes.", "A girl of seven, barefoot, wearing a yellow dress.", "A boy of nine, wearing a red shirt and shorts. He walks along the beach.",
    "A woman of thirty, wearing a white nightgown. She sits up in bed.", "The mouse, a tiny brown field mouse, wearing a yellow knitted sweater.", "A baby boy wearing a yellow knitted sweater.",
    "A robot with a man's voice, wearing a red vest.", "An astronaut, a woman in her thirties, wearing a white space suit.", "A man of fifty with a grey beard and deep brown eyes.",
    "A boy of nine, wearing a red cap.", "An old man of seventy, wearing a grey robe. The barefoot runner passes him.",
    # 215. prova: "plain brown leather boots, a silk blouse, ... and black leather flats" iki ayrı ayakkabı yazıyordu
    "A woman in her late 20s, wearing a green silk blouse, dark wool trousers, and black leather flats.", "An old man of eighty, wearing a wool vest, baggy trousers and valenki."])
def test_ayagi_yazan_ya_da_ciplak_olan_oldugu_gibi_kalir(ayni):
    assert ayakkabili(ayni) == ayni


@pytest.mark.parametrize("once, sonra", [
    ("A man, wearing a long wool coat; a single teal scarf wraps around his neck, the only color not found in nature. He runs.", "A man, wearing a long wool coat, a teal scarf around his neck. He runs."),
    ("A man of forty, wearing a grey coat, a red scarf is wrapped loosely around his neck, his only distinct color.", "A man of forty, wearing a grey coat, a red scarf around his neck."),
    ("A man, sturdy, wearing an apron, and boots; his only distinct hue is the green strap. He runs.", "A man, sturdy, wearing an apron, and boots. He runs."),
    ("A girl, the only child in the village, wearing a dress, the only one in blue.", "A girl, the only child in the village, wearing a dress, the only one in blue."),
    ("A woman, wearing a black coat with a gold pendant.", "A woman, wearing a black coat with a gold pendant.")])
def test_renk_kurali_tarife_gecmez(once, sonra):
    """15:00 videosu (31 Aralık): kare metni "in a long wool coat and the only color not found in nature" dedi, atkı kayboldu."""
    assert renk_notu(once) == sonra and renk_notu(sonra) == sonra


@pytest.mark.parametrize("once, sonra", [
    ("Second character: the goat, a sturdy white goat with a brown patch.", "Second character: the goat, a sturdy white goat with two short horns curving back and a brown patch."),
    ("Third character: his goat, a white nanny goat.", "Third character: his goat, a white nanny goat with two short horns curving back."),
    ("The bull, a massive black bull with a scar.", "The bull, a massive black bull with two short curved horns and a scar."),
    *((x, x) for x in ("Second character: the goat, an old goat with long curled horns.", "Second character: the baby goat, a small white kid with floppy ears.", "A goat herder, a man of fifty.",
                       "A shepherd with a goat on his shoulders.", "A stone goat statue stands.", "The dog, a brown dog. The goat runs."))])
def test_hayvanin_boynuzu_hep_ayni(once, sonra):
    """15:00 videosu (31 Aralık): aynı keçi üç sahnede üç ayrı boynuzla çizildi."""
    assert boynuzlu(once) == sonra and boynuzlu(sonra) == sonra


def test_hayvanin_cani_boynunda_durur():
    """15:00 videosu (31 Aralık): "Key object: the silver bell" adamın elinde ve keçinin ağzında yumruk kadar çizildi. Çan keçinin tarifine girer, bütün sahnelerde aynıdır."""
    keci = "Second character: the goat, a white goat."
    film = f"A man. {keci} He runs. ||| A man. {keci} Key object: the silver bell, a small silver bell, about the size of a walnut, bright against the goat's white fur. The goat's bell jingles."
    canli = "Second character: the goat, a white goat, a small silver bell hanging from a thin leather collar around its neck."
    assert re.sub(r" +", " ", takili_esya(film)) == f"A man. {canli} He runs. ||| A man. {canli} The goat's bell jingles."
    for ayni in ("Second character: the goat, a white goat. Key object: the silver bell, a tiny bell. The bell falls from the goat's neck.",
                 "Second character: the dog, a brown dog. Key object: the brass bell, a heavy brass bell. The dog's bell rings. He rings the brass bell.",
                 "Second character: the dog, a brown dog. Key object: the ship bell, a heavy brass bell. The dog sleeps under it.",
                 "Second character: the dog, a brown dog. Key object: the lost collar, a red collar. He holds the red collar. The dog's collar is gone."):
        assert takili_esya(ayni) == ayni


def test_paltolu_kadinin_bacagi_ciplak_kalmaz():
    kaptan = "The captain, a tall woman in her forties, wearing a navy blue wool coat with brass buttons."
    assert "wearing plain dark trousers, a navy blue wool coat" in pantolonlu(kaptan)
    for ayni in ("A woman in her forties, wearing a grey wool coat over a long dress.", "A man of forty, wearing a wool coat."):
        assert pantolonlu(ayni) == ayni


@pytest.mark.parametrize("once, sonra", [
    ("He lifts the grandson into his arms, the boy’s small hands clutching the goat’s fur as they step off the plank. The goat’s bell jingles.",
     "He lifts the grandson into his arms, the goat standing beside them as they step off the plank. The goat’s bell jingles."),
    ("He lifts the girl up, her hand stroking the donkey while the donkey stands still.", "He lifts the girl up while the donkey stands still."),
    ("He lifts the grandson up onto the horse, the boy gripping the horse's mane.", None),
    ("He lifts the boy up, the boy hugging the puppy.", None),
    ("He lifts the boy into his arms and the boy holds the wooden toy horse.", None),
    ("He lifts his hand and strokes the goat's neck.", None),
    ("He picks the boy up, one hand holding the donkey's rope.", None),
])
def test_kucaga_alinan_cocuk_yerdeki_hayvani_tutmaz(once, sonra):
    """Havadaki çocuk keçinin kürkünü tutsun diye keçi de adamın kucağına çıktı, yerde ikinci bir çocuk belirdi (15:00 videosu, 31 Aralık)."""
    assert havadaki_el(once) == (sonra or once)
    assert (sonra or once) in cizilir(once)


@pytest.mark.parametrize("once, sonra", [
    ("He kneels at the fountain and presses the compass into the rim.", "He kneels on the ground in front of the fountain, outside its basin, and presses the compass into the rim."),
    ("She crouches down beside the old stone fountain. Wide shot.", "She crouches down on the ground in front of the old stone fountain, outside its basin. Wide shot."),
    ("He kneels by the fountain, his hand in the water.", "He kneels on the ground in front of the fountain, outside its basin, his hand in the water."),
    ("They kneel before a fountain", "They kneel on the ground in front of a fountain, outside its basin"),
    ("He kneels at the edge of the fountain.", ""), ("He kneels beside the fountain steps.", ""), ("He sits by the fountain.", ""), ("He kneels near the fountain pen.", ""), ("She stands by the fountain.", ""),
])
def test_cesmenin_basinda_diz_coken_suya_girmez(once, sonra):
    """Yana dönük sokak sahnesinde adam iki tohumun ikisinde de çeşmenin havuzuna, suya diz çöktü (31 Aralık)."""
    assert havuz_disinda(once) == (sonra or once)
    assert havuz_disinda(havuz_disinda(once)) == (sonra or once)


KISI = "A young apprentice boy, about ten, wearing a linen shirt. A quiet riverbank, the shore on the left."


@pytest.mark.parametrize("olay,ne,disinda", [
    ("He shoves the massive boat forward, his face tight. Three-quarter front tracking shot showing the whole face, handheld.", "boat", True),    # 21:00 videosu, 31 Aralık
    ("He pulls the boat onto the sand. His shoulders slump. Waist-up medium shot, handheld.", "boat", True),
    ("He pushes the muddy wheel of the ox cart with both hands. Full-body shot, eye-level.", "cart", True),
    ("She pushes the broken car down the road. Medium shot.", "car", True),
    ("The boy drags the wooden sled up the snowy hill. A wide shot, slow push-in.", "sled", True),
    ("He strains and pushes the boulder up the hill. Close-up of the face. The camera shakes.", "boulder", False),
    ("The waves rise as he drags the heavy anchor across the deck. Close-up shot.", "anchor", False),
])
def test_agir_seyi_iten_yandan_ve_butun_gorunur(olay, ne, disinda):
    y = agir_is(f"{KISI} {olay}")
    assert f"Medium wide shot from the side: the whole {ne} and the whole character in the frame, seen in profile" in y
    assert (f"the character on the ground outside the {ne}." in y) == disinda
    assert y.count("shot") == 1 and "lose-up" not in y and agir_is(y) == y
    assert y.startswith(f"{KISI} {olay.split('.')[0]}.")


@pytest.mark.parametrize("olay", [
    "The wind pushes the boat toward the shore. Medium shot.",                     # iten kişi değil
    "The horse pulls the cart. Medium shot.",
    "He pulls the car over to the curb. Medium shot.",                             # sürüyor
    "He sits in the boat and pushes the boat off. Medium shot.",
    "He pushes the boat off the shore with an oar. Medium shot.",
    "He pushes the toy car across the floor. Close-up shot.",
    "He pushes the car door open. Medium shot.",
    "He pulls the boat's rope. Medium shot.",
    "He pushes the cart. Wide shot from behind.",                                  # yönü zaten yazılı
    "He pulls the thick waxed thread through the sole of the small shoe. Close-up shot.",
    "He pushes the wooden crate. Medium shot.",                                    # ağır olduğu yazmıyor
    "He pushes the boat into the water.",                                          # çekim cümlesi yok
])
def test_agir_olmayan_iste_cekim_degismez(olay):
    assert agir_is(f"{KISI} {olay}") == f"{KISI} {olay}"


def test_agir_isi_birlikte_yapanlarin_hepsi_karede():
    y = cizilir(f"{KISI} The two friends haul the fishing boat onto the beach. Medium two-shot, handheld. ||| {KISI} He looks at the sea. Close-up shot.")
    assert "the whole boat and every character in the frame, seen in profile, the characters on the ground outside the boat." in y
    assert y.endswith("He looks at the sea. Close-up shot.")                       # öteki sahne değişmez


@pytest.mark.parametrize("eski,yeni", [
    ("a linen shirt, dark brown wool trousers, and worn leather boots", "a linen shirt, dark brown wool trousers, and worn brown leather boots"),   # 21:00 videosu, 31 Aralık
    ("a khaki uniform and polished combat boots", "a khaki uniform and polished black combat boots"),
    ("a red raincoat and rubber boots", "a red raincoat and dark green rubber boots"),
    ("a green hoodie, blue jeans and running shoes", "a green hoodie, blue jeans and grey running shoes"),
    ("a pair of leather sandals and a white tunic", "a pair of brown leather sandals and a white tunic"),
    ("dark trousers tucked into tall leather boots", "dark trousers tucked into tall brown leather boots"),
])
def test_rengi_yazmayan_ayakkabiya_renk_yazilir(eski, yeni):
    assert ayak_renkli(f"A boy of ten, wearing {eski}. A shed.") == f"A boy of ten, wearing {yeni}. A shed."


@pytest.mark.parametrize("metin", [
    "A woman, wearing a blue dress and black leather boots. A street.",
    "A man, wearing boots of black leather and a hat. A street.",
    "A woman in her twenties, wearing a tutu and ballet slippers. A stage.",
    "A tabby cat wearing tall leather boots. A castle.",                           # insan değil
    "A man, wearing a red scarf and leather boots. A hall. He pulls on his black boots.",      # olay rengini söylüyor
    "A boy of ten, wearing a linen shirt. The water laps at his boots.",
])
def test_ayakkabinin_rengi_yazili_ya_da_belirsizse_dokunulmaz(metin):
    assert ayak_renkli(metin) == metin


def test_ayakkabinin_rengi_her_sahnede_ayni_yazilir():
    kisi = "A boy of ten, wearing a linen shirt, grey trousers and worn leather boots."
    y = cizilir(f"{kisi} A shed. He opens the door. Medium shot. ||| {kisi} A shed. He runs. Close-up shot.")
    assert y.count("worn brown leather boots") == 2 and cizilir(y) == y


def test_noktali_boy_olcusu_tarifi_bolmez():
    """b5t229ac (31 Aralık 09:00): "about 1.78 m tall" tarifi "1." yerinde kesti, ne renk notu silindi ne ayakkabıya bakıldı."""
    kisi = ("A man in his mid-forties, about 1.78 m tall, wearing a charcoal work shirt with a bright green leather strap across his chest, sturdy dark denim trousers, and scuffed leather work boots; "
            "his only distinct hue is the green strap.")
    y = cizilir(f"{kisi} An attic. He lifts the beam. Medium shot.")
    assert y.startswith("A man in his mid-forties, about 178 cm tall, wearing a charcoal work shirt with a bright green leather strap across his chest, sturdy dark denim trousers, "
                        "and scuffed brown leather work boots. An attic.")
    assert cizilir(y) == y


@pytest.mark.parametrize("eski,yeni", [
    ("a 1.8-meter-tall woman", "a 180-cm-tall woman"), ("a girl, 1.2 metres tall", "a girl, 120 cm tall"), ("a robot, 2.05m tall", "a robot, 205 cm tall"),
    ("the clock says 5.30 minutes", None), ("a 1.4 mm gap", None), ("a 12.5 m wall", None), ("shot at f/1.8, mid-morning", None)])
def test_boy_olcusu_santim_yazilir(eski, yeni):
    assert tam_boy(eski) == (yeni or eski)


@pytest.mark.parametrize("eski,yeni", [
    ("A girl, wearing a blue jersey, navy shorts, and white sneakers; she wears a worn leather bracelet on her wrist. A hall.",
     "A girl, wearing a blue jersey, navy shorts, and white sneakers, a worn leather bracelet on her wrist. A hall."),
    ("A boy, wearing a red coat; he wears a green hat. A yard.", "A boy, wearing a red coat and a green hat. A yard."),
    ("A boy, slender; he wears a green hat. A yard.", "A boy, slender; he wears a green hat. A yard."),
])
def test_noktali_virgulden_sonraki_giysi_siralamaya_girer(eski, yeni):
    assert virgullu(eski) == yeni


@pytest.mark.parametrize("eski,yeni", [
    ("A man in his 50s with long gray hair, a long gray beard, a dark red wool tunic with a high collar and leather boots; a soft flat cap sits on his head. A cliff.",
     "A man in his 50s with long gray hair, a long gray beard, wearing a dark red wool tunic with a high collar and leather boots, a soft flat cap on his head. A cliff."),
    ("A cliff. Second character: the conqueror, a young man with wavy hair, no beard, a bronze breastplate and a short red cloak. He walks.",
     "A cliff. Second character: the conqueror, a young man with wavy hair, no beard, wearing a bronze breastplate and a short red cloak. He walks."),
    ("A girl of six with two blond pigtails, freckles, a mustard yellow coat and white mittens. A yard.", "A girl of six with two blond pigtails, freckles, wearing a mustard yellow coat and white mittens. A yard."),
    ("A tiny woman with a white bun, round glasses and a long purple coat. A yard.", "A tiny woman with a white bun, round glasses, wearing a long purple coat. A yard."),
    ("A boy of seven with a red coat. A yard.", "A boy of seven wearing a red coat. A yard."),
    ("A man in his late 40s, short hair; long dark brown canvas coat, grey trousers. A yard.", "A man in his late 40s, short hair, wearing long dark brown canvas coat, grey trousers. A yard."),
])
def test_wearing_yazmayan_giysi_siralamasi(eski, yeni):
    assert giyen(eski) == yeni and giyen(yeni) == yeni


@pytest.mark.parametrize("ayni", [
    "A woman of thirty, wearing a blue apron. Key object: the coat, a small red wool child's coat with one missing button. She sews.",
    "Key object: the hat, an old woman's straw hat, a wide brim. She smiles."])
def test_dikilen_giysi_kisi_sayilmaz(ayni):
    """d2 provası (1 Ocak): "the coat, wearing a small red wool child's coat" yazılıyordu, montun portresi mont giyen çocuğa dönüyordu."""
    assert giyen(ayni) == ayni


@pytest.mark.parametrize("eski,yeni", [
    ("Second character: the boy, a 7-year-old boy, red sweater, blue jeans. He runs.", "Second character: the boy, a 7-year-old boy, wearing red sweater, blue jeans. He runs."),
    ("The fisherman, a man in his 60s, sun-tanned skin, yellow raincoat, rubber boots. He rows.",
     "The fisherman, a man in his 60s, sun-tanned skin, wearing yellow raincoat, rubber boots. He rows.")])
def test_wearing_kisinin_adindan_sonra_gelir(eski, yeni):
    assert giyen(eski) == yeni and giyen(yeni) == yeni


def test_onarilan_ayakkabi_kahramaninkine_benzemez():
    film = "A man in his 50s, wearing a brown vest and grey trousers. Key object: the shoes, a pair of worn brown leather children's shoes. He polishes the shoes with a cloth."
    assert "wearing plain black leather boots, a brown vest" in ayakkabili(film)
    assert "the cloth touching them, his other hand resting on them." in cizilir(film)


@pytest.mark.parametrize("metin", [
    "A man in a long grey coat and leather boots, a red scarf around his neck. A yard.", "A harbor seal with a smooth dark grey coat, pale spots. A shore.", "A tiny robot with a leather vest. A hall.",
    "A woman, dressed in a blue robe. A hall.", "A boy of ten, short hair, a coat rack behind him. A hall.", "A golden retriever, a dog with a thick coat. A yard.", "A barefoot man, shirtless, torn trousers. A yard."])
def test_giyinmis_ya_da_insan_olmayana_dokunulmaz(metin):
    assert giyen(metin) == metin


@pytest.mark.parametrize("eski,yeni", [
    ("wearing a wool coat, patched trousers, and worn boots; a single mustard yellow scarf provides a single vivid accent among the earthy tones",
     "wearing a wool coat, patched trousers, and worn boots, a mustard yellow scarf around his neck"),
    ("wearing a linen shirt with an orange wool collar and worn boots; a single bright orange wool collar stands out against the muted earth tones", "wearing a linen shirt with an orange wool collar and worn boots"),
    ("wearing a grey suit, a red tie that adds a splash of color", "wearing a grey suit, a red tie"),
])
def test_vurgu_rengi_notu_giysiye_doner(eski, yeni):
    assert renk_notu(f"A boy of ten, {eski}. A field.") == f"A boy of ten, {yeni}. A field."


_DIYOJEN = "A thin elderly man with a long gray beard, wearing a brown cloth. A stone city square. "


@pytest.mark.parametrize("ilk, sonra, beklenen", [
    ("He lies motionless on the sun-drenched stone, his eyes shut.", "The conqueror walks toward him. Wide shot.", "He still lies on the sun-drenched stone. The conqueror walks toward him. Wide shot."),
    ("He lies on the old bed.", "He lifts his head slightly. His shoulders relax.", "He still lies on the old bed. He lifts his head slightly. His shoulders relax."),
    ("He sleeps deeply on the warm sand.", "He opens his eyes and smiles.", "He still lies on the warm sand. He opens his eyes and smiles."),
    ("He lies on the stone. He stands up slowly.", "The conqueror walks toward him.", ""), ("He lies on the stone.", "He walks to the gate.", ""),
    ("He lies on the stone.", "He opens his eyes and stands up.", ""), ("He lies on the stone.", "The conqueror walks through the gate.", ""),
    ("He lies on the stone.", "Hours later, the conqueror walks toward him.", ""), ("He lies on the stone.", "Elsewhere, in a palace, a guard speaks to him.", ""),
    ("He lies on his back.", "The conqueror walks toward him.", ""), ("The jar lies on the stone.", "The conqueror walks toward him.", ""), ("He lies to the guard on the bridge.", "The guard looks at him.", "")])
def test_yatan_kahraman_kalkmadiysa_sonraki_sahnede_de_yatar(ilk, sonra, beklenen):
    """Diyojen provası (31 Aralık): yattığı ikinci sahnede yazmayınca ihtiyar askerlerin arasında, onların zırhıyla ayakta çizildi."""
    film = f"{_DIYOJEN}{ilk} ||| {_DIYOJEN}{sonra}"
    assert yatan_kalir(film) == (f"{_DIYOJEN}{ilk} ||| {_DIYOJEN}{beklenen}" if beklenen else film)


def test_uc_sahne_boyunca_yatan_her_sahnede_yatar():
    film = cizilir(f"{_DIYOJEN}He lies on the warm stone. ||| {_DIYOJEN}The conqueror looks at him. ||| {_DIYOJEN}His eyes open. He smiles.").split("|||")
    assert "still lies" not in film[0] and all("He still lies on the warm stone." in x for x in film[1:])


@pytest.mark.parametrize("kahraman, dunya, olay, ayak", [
    ("bare feet, wearing a brown cloth", "Ancient Greek square with marble columns", "The conqueror walks closer, his heavy sandals clicking on the stone.", "sandals"),
    ("wearing a white toga and rope sandals", "Ancient Rome, a wide forum", "The conqueror walks closer.", "sandals"),
    ("wearing a grey suit and black shoes", "A quiet street", "The conqueror stamps his muddy boots on the step.", "boots"),
    ("wearing a grey suit and black shoes", "A quiet street", "The conqueror walks closer.", "shoes"),
    ("wearing a grey suit and black shoes", "A quiet street", "The conqueror walks barefoot.", ""),
    ("wearing a grey suit and black shoes", "A sunny beach", "The conqueror walks closer.", "")])
def test_ayakkabi_olaydan_ve_cagdan_gelir(kahraman, dunya, olay, ayak):
    """Diyojen provası (31 Aralık): İskender bir sahnede sandaletli, ötekinde çizmeliydi; ihtiyarın çıplak ayağı kuralı bütün filmde susturuyordu."""
    yeni = ayakkabili(f"A thin man, {kahraman}. {dunya}. Second character: the conqueror, a young man, wearing a bronze breastplate and a short red cloak. {olay}")
    assert (f"young man, wearing plain brown leather {ayak}, a bronze" in yeni) if ayak else "plain brown" not in yeni


@pytest.mark.parametrize("bas, yan, olay, olan, olmayan", [
    ("A farmer in her 30s, blond braid, wearing a straw hat and denim overalls", "", "She dances barefoot in the mud.", ["braid, barefoot, wearing a straw hat"], ["plain"]),
    ("A monk in his 50s, shaved head, wearing an orange robe", "the girl, a girl of eight, black braids, wearing a red shirt and blue trousers", "The girl runs barefoot toward him.",
     ["braids, barefoot, wearing a red shirt"], ["head, barefoot", "leather shoes, a red"]),
    ("A fisherman in his 60s, grey beard, wearing a blue shirt and trousers", "the woman, a woman in her 60s, wearing a green dress", "His bare feet sink into the sand.",
     ["beard, barefoot, wearing a blue shirt", "60s, wearing plain brown leather shoes, a green dress"], ["60s, barefoot, wearing a green"]),
    ("A bride in her 20s, long black hair, wearing a white lace wedding dress", "the groom, a man in his 20s, wearing a grey suit", "She kicks off her shoes and runs barefoot across the grass.",
     ["hair, wearing plain white shoes, a white lace", "20s, wearing plain black leather shoes, a grey suit"], ["barefoot, wearing"]),
    ("A woman in her 40s, wearing a blue dress", "", "The barefoot runner passes her.", [], ["barefoot, wearing", "plain"]),
    ("A nurse, a man in his 30s, wearing light green scrubs", "the patient, an old woman, wearing a pale blue hospital gown", "He sits beside the hospital bed.",
     ["30s, wearing plain white sneakers, light green scrubs"], ["shoes, a pale blue", "sneakers, a pale blue"])])
def test_yalinayak_olan_butun_filmde_yalinayaktir_otekiler_ayakkabili(bas, yan, olay, olan, olmayan):
    """14. uydurma film takımı (1 Ocak): bir sahnede çıplak ayak ya da hastane yatağı geçince kimsenin ayağında ne olduğu yazılmıyor, kişi sahneden sahneye ayakkabı değiştiriyordu."""
    film = cizilir(f"{bas}. A quiet place. He waits. ||| {bas}. A quiet place. " + (f"Second character: {yan}. " if yan else "") + f"{olay} ||| {bas}. A quiet place. The sun sets.")
    assert all(x in film for x in olan) and not any(x in film for x in olmayan), film


_KOMUTAN = "Second character: the conqueror, a young man with wavy golden-brown hair, no beard, wearing a bronze breastplate and a short red cloak. "


@pytest.mark.parametrize("ilk, ikinci, yeni", [
    ("A man in his late 60s, a thin elderly man", _KOMUTAN, "An old man in his late 60s, a thin elderly man"), ("A man in his mid 20s", _KOMUTAN, "A man in his mid 20s"),
    ("A man in his mid 20s", _KOMUTAN.replace("a young man", "a tall man"), "A young man in his mid 20s"), ("A woman in her seventies", "Second character: the nurse, a slim woman with short hair. ", "An old woman in her seventies"),
    ("A woman in her seventies", _KOMUTAN, "A woman in her seventies"), ("A man in his 60s", "Second character: the boy, a ten-year-old boy, his hair short. ", "A man in his 60s"),
    ("A man in his 60s", "Second character: the neighbor, an old man in a grey coat. ", "A man in his 60s"), ("A man in his 40s", _KOMUTAN, "A man in his 40s"), ("A man in his 60s", "", "A man in his 60s")])
def test_ayni_cinsten_iki_kiside_kahraman_yasiyla_anilir(ilk, ikinci, yeni):
    """Diyojen provası (31 Aralık): iki adama da "the man" denince yerde yatan İskender, ayaktaki zırhlı ihtiyar çizildi."""
    film = f"{ilk}, wearing a brown cloak. A square. He sits. ||| {ilk}, wearing a brown cloak. A square. {ikinci}He stands."
    assert yasiyla_anilan(film) == film.replace(ilk, yeni)


def test_bedene_sarili_bez_giysidir_beden_sozu_onune_gecer():
    assert giyen("A man in his 60s with a long gray beard, bare feet and a single worn brown cloth around his body; weathered skin. A square.") == \
        "A man in his 60s with a long gray beard, bare feet, weathered skin, wearing a single worn brown cloth around his body. A square."


def test_eldeki_ana_esya_aradaki_sahnede_de_eldedir():
    """192. deneme (31 Aralık): sağ elindeki papatya buharın içinden koştuğu sahnede anılmadı, üçüncüde yine elindeydi."""
    papatya = "Key object: the white daisy, a small white daisy with a bright yellow center. "
    bas = "A 10-year-old boy with dark hair, wearing a grey wool coat. "
    kosar, uzatir = f"{bas}{papatya}He runs through the mud, clutching the white daisy carefully in his right hand.", f"{bas}{papatya}He extends the white daisy toward the passenger."

    def orta(x, ilk=kosar, son=uzatir):
        return elinde_kalir(" ||| ".join([ilk, bas + x, son])).split(" ||| ")[1]
    assert orta("He bursts through the steam. Dust rises.") == f"{bas}{papatya}He bursts through the steam. He still holds the white daisy in his right hand. Dust rises."
    for x in ("He climbs the ladder.", "He covers his face with both hands.", "The train stops. He looks up.", "He smells the daisy.", "Elsewhere, in a dark hall. He walks."):
        assert "still holds" not in orta(x)
    assert "still holds" not in orta("He walks on.", ilk=kosar + " He drops it into the mud.")
    assert "still holds" not in orta("He walks on.", son=f"{bas}{papatya}He finds the white daisy on the rails.")
    assert "still holds" not in orta("He walks on.", son=f"{bas}He sits down.")


@pytest.mark.parametrize("olay, ek", [
    ("She strokes the cat's fur on the velvet sofa. The cat purrs against her lap.", "She sits on the velvet sofa, both feet on the floor. "), ("He holds the drum on his lap on the wooden pier.", "He sits on the wooden pier. "),
    ("She sits on the velvet sofa. The cat purrs on her lap.", ""), ("She strokes the cat on the velvet sofa.", ""), ("The cat jumps on her lap. She smiles.", "")])
def test_kucaginda_bir_sey_olan_oturur(olay, ek):
    """197. deneme (31 Aralık): kedi kucağındaydı ama oturduğu yazılmadı, kadın kanepenin ucuna yarım ilişmiş çizildi."""
    bas = "A woman in her 20s, wearing a blue blouse. A warm room. "
    assert kucakta_oturan(bas + olay) == bas + ek + olay


@pytest.mark.parametrize("olay, yeni", [
    ("She leans her head closer to the cat's ear. Close-up shot, eye-level, the whole face and both hands in the frame.",
     "She leans her head closer to the cat's ear. Medium two-shot, eye-level, her whole face and the whole head of the cat side by side in the frame."),
    ("She kisses the grey cat. A close-up of her face, 35mm lens.", "She kisses the grey cat. A medium two-shot, 35mm lens, her whole face and the whole head of the cat side by side in the frame."),
    ("She watches the cat from the window. Close-up shot, eye-level.", None), ("She strokes the cat. Medium shot, eye-level.", None), ("She presses the button. Close-up shot, eye-level.", None)])
def test_hayvana_sokulanin_yuz_cekimi_ikisini_gosterir(olay, yeni):
    """197. deneme (31 Aralık): yüz çekiminde kedi iki gövdeli ve kadının mavi koluyla çizildi."""
    bas = "A woman in her 20s, wearing a blue blouse. A warm room. Second character: the grey cat, a slim tabby cat with white paws. "
    assert hayvanla_yuz_yuze(bas + olay) == bas + (yeni or olay)
    assert hayvanla_yuz_yuze(bas.replace("the grey cat, a slim tabby cat", "the boy, a small boy") + olay).endswith(olay)


_KIRMIZILI = "A tall man in a red coat. A windy cliff"
_GERI_KAMERA = "Three-quarter front tracking shot showing the whole face, moving back in front of {} at walking speed, eye-level."


@pytest.mark.parametrize("olay,onu,yeni", [
    ("He climbs the wooden scaffolding of the winged machine toward the cliff edge.", "him", "on the wooden scaffolding, the camera rising slowly with him."),
    ("She climbs up the rope ladder, her hair wet.", "her", "both hands and both feet on the rope ladder, the camera rising slowly with her."),
    ("The boy climbs down the old oak tree.", "him", "on the old oak tree, the camera sinking slowly with him."),
    ("The cat climbs the tree trunk.", "it", "all its feet on the tree trunk, the camera rising slowly with it."),
])
def test_dik_seye_tirmananin_onunden_yurunmez(olay, onu, yeni):
    """Uçan makinenin iskelesine tırmanan, yürüyüş kamerasıyla iki kişi çizildi: biri tırmanıyor, biri kameraya yürüyordu (193. deneme)."""
    y = tirmanan(f"{_KIRMIZILI}. {olay} {_GERI_KAMERA.format(onu)} Real film. ||| {_KIRMIZILI}. He sits.")
    assert f"{olay} Medium wide shot from the side, eye-level, " in y and yeni in y and "walking speed" not in y and y.endswith(f"Real film. ||| {_KIRMIZILI}. He sits.")


@pytest.mark.parametrize("olay", ["He climbs the stone stairs to the tower.", "He climbs the snowy hill toward the wall.", "He climbs into the machine.", "He walks to the ladder.",
                                  "He climbs the mountain path between rock walls.", "He climbs the rope bridge."])
def test_yuruyerek_cikanin_kamerasi_kalir(olay):
    metin = f"{_KIRMIZILI}. {olay} {_GERI_KAMERA.format('him')}"
    assert tirmanan(metin) == metin


@pytest.mark.parametrize("olay,yeni", [
    ("The peregrine falcon dives. The wind from the falcon's passage stirs the yellow scarf around his neck. A feather drifts past his shoulder.",
     "The peregrine falcon dives. The wind from the falcon's passage stirs the yellow scarf around the man's neck. A feather drifts past the man's shoulder."),
    ("The dog barks. His scarf flutters. He runs. The wind moves his coat.", "The dog barks. The man's scarf flutters. He runs. The wind moves his coat."),
    ("Second character: the dog, a small dog with a blue scarf. The dog runs. The wind lifts his scarf. A leaf lands on his shoulder.",
     "Second character: the dog, a small dog with a blue scarf. The dog runs. The wind lifts his scarf. A leaf lands on the man's shoulder."),
])
def test_hayvanin_ardindan_kisinin_boynu_adiyla_yazilir(olay, yeni):
    """Kuş cümlesinin ardından gelen "around his neck" ile sarı atkı bir de şahinin boynuna çizildi (198. deneme)."""
    assert hayvandan_sonra(f"{_KIRMIZILI}. {olay}") == f"{_KIRMIZILI}. {yeni}"


@pytest.mark.parametrize("metin", [
    f"{_KIRMIZILI}. Second character: the boy, a small boy. The dog runs. The wind lifts his hat.",
    f"{_KIRMIZILI}. The bull charges. Medium shot, his whole face and both hands in the frame.",
    f"{_KIRMIZILI}. The horse stops. The woman takes the reins. Rain falls on her shoulders.",
    "A small brown dog with a red scarf. The cat jumps. The wind lifts his scarf.",
])
def test_kimin_oldugu_belli_olan_zamir_kalir(metin):
    assert hayvandan_sonra(metin) == metin


def test_masadaki_bardak_yerde_yazilmaz():
    """"The glass lies on the left, a desk stands on the right" ile "The glass sits on the desk" bir aradayken bardak yerde, diz boyunda çizildi (196. deneme)."""
    olay = "He leans forward. The glass of water sits on the dark oak desk."
    y = ustunde_duran(f"A boy. A dim bedroom. The glass of water lies on the left, a wooden desk stands on the right. {olay} ||| A boy. A dim bedroom. "
                      "The glass of water lies on the left, a wooden desk stands on the right. He sits.")
    assert y.count("The glass of water stands on a wooden desk on the right.") == 2 and olay in y and "on the left" not in y
    ayri = "A boy. The vase stands on the left, an old piano stands on the right. He lifts the vase from the table."
    assert ustunde_duran(ayri) == ayri


@pytest.mark.parametrize("eski,yeni", [
    ("a clear glass filled with water and a few drops of thick white milk, palm-sized",
     "a clear glass filled with clear see-through water, one thin wispy cloud of white milk drifting in the middle of it, palm-sized"),
    ("a jar of water with two drops of blue ink", "a jar of clear see-through water, one thin wispy cloud of blue ink drifting in the middle of it"),
    ("a glass full of milk and a few drops of water", "a glass full of milk and a few drops of water"),
])
def test_birkac_damla_sut_suyu_sut_yapmaz(eski, yeni):
    """Bardak ağzına kadar süt çizildi (196. deneme)."""
    assert damlali_su(eski) == yeni


@pytest.mark.parametrize("eski,yeni", [
    ("A girl wearing a yellow tunic and dark navy trousers, paired with worn brown leather sandals; she smiles.", "A girl wearing a yellow tunic and dark navy trousers, and worn brown leather sandals; she smiles."),
    ("A woman wearing a navy dress paired with a straw hat, white gloves, and a red belt.", "A woman wearing a navy dress, a straw hat, white gloves, and a red belt."),
    ("A man wearing a grey coat layered over a white shirt and dark trousers.", "A man wearing a grey coat over a white shirt and dark trousers."),
    ("A man wearing a denim shirt, suspenders holding up brown work trousers, and leather shoes.", "A man wearing a denim shirt, suspenders, brown work trousers, and leather shoes."),
    ("A man wearing a shirt along with his dog.", None), ("She wears a shawl draped over her shoulders.", None), ("A cup paired with a hat stands there. He is wearing a coat.", None),
])
def test_giysi_listesi_bag_sozunde_kesilmez(eski, yeni):
    """"Paired with worn brown leather sandals" portrede "paired" kalıyor, sandalet hiç yazılmıyordu (205. deneme)."""
    assert esli_giysi(eski) == (yeni or eski) and esli_giysi(esli_giysi(eski)) == esli_giysi(eski)


@pytest.mark.parametrize("metin, sonuc", [
    # 205. prova (31 Aralık): sarılı kanat ikinci sahnede sargısız çizildi
    ("The gull tries to hobble forward with its bandaged wing.", "The gull tries to hobble forward with a wide band of white cotton bandage wrapped around its body and folded wing."),
    ("She strokes the dog's bandaged paw.", "She strokes the dog's paw wrapped in a wide band of white cotton bandage."),
    ("Its bandaged leg trembles.", "Its leg wrapped in a wide band of white cotton bandage trembles."),
    ("He raises his bandaged hand.", None), ("The boy's bandaged knee is dusty.", None), ("The bandage lies on the table.", None)])
def test_hayvanin_sargisi_yazilir(metin, sonuc):
    assert sargili_hayvan(metin) == (sonuc or metin)
    assert cizilir(f"A girl of ten in a yellow tunic. {metin} Medium shot.").count("bandage") == metin.count("bandage")


def test_aletle_isleyen_egilir_ve_aleti_esyaya_degdirir():
    """221. deneme: usta tutkal fırçasını kemandan uzakta, havada tutuyordu; keman "on the left" durunca ona hiç dokunmadı."""
    m = aletle_isler("He carefully applies thin, clear glue to the broken violin using a small brush, hands trembling slightly. The broken violin lies on the wooden workbench on the left.")
    assert "He bends close over the broken violin, the tip of the small brush touching it, his other hand resting on it." in m
    assert m.endswith("The broken violin lies on the wooden workbench right under his hands.")
    assert "over the ship model, the tip of the small chisel" in aletle_isler("He carves the hull of the ship model with a small chisel while Yusuf holds the lantern beside him.")
    assert "the soft cloth touching it, her other" in aletle_isler("She polishes the brass lamp with a soft cloth.")
    assert "over the small red coat, the tip of the thin needle" in aletle_isler("She sews a round black button onto the small red coat with a thin needle, the coat spread on the table.")
    assert cizilir(m) == m


@pytest.mark.parametrize("ayni", ["He brushes the horse with a stiff brush.", "She cleans the wound with a cloth.", "He cleans the dog with a sponge.", "He paints the wall with a brush.", "He cleans the old man with a cloth.",
                                  "She wipes the frost off the mirror with her sleeve.", "She sews the torn sail with a thick needle. She leans closer.",
                                  "He carries the milk bucket with one hand.", "He scrubs the deck with a brush.", "She sews a patch onto the boy's sleeve with a needle."])
def test_insan_hayvan_duvar_ve_zaten_egilen_oldugu_gibi_kalir(ayni):
    assert aletle_isler(ayni) == ayni


def test_ikiye_bolunen_ekmek_iki_elde_iki_yarim():
    """201. deneme: "breaks the bread in half" bir elde bütün, öbüründe yarım ekmek çizdirdi."""
    assert ikiye_bolen("She breaks the warm golden bread in half with both hands, steam rising between the two pieces.") == (
        "The warm golden loaf is already broken in two: she holds one half of the loaf in each hand, golden crust outside, soft white crumb inside, steam rising between the two halves.")
    m = ikiye_bolen("He crouches beside the stacks of newspapers and breaks a bread roll in half for the grey cat.")
    assert m.startswith("He crouches beside the stacks of newspapers. The bread roll is already broken in two: he holds one half of the roll in each hand,") and m.endswith("One half is for the grey cat.")
    assert "in one hand and holds the other half out to the boy," in ikiye_bolen("He tears the flatbread in two and hands a piece to the boy.")


@pytest.mark.parametrize("ayni", ["She breaks a piece of bread for the bird.", "She tears the letter in half.", "He pulls the rolls of cloth apart.", "He breaks the silence in the bread shop.", "The loaf breaks in half."])
def test_bolunmeyen_ekmek_oldugu_gibi_kalir(ayni):
    assert ikiye_bolen(ayni) == ayni


def test_dusen_kucuk_esya_havadadir():
    """222. deneme: "falls from the mesh onto the sandy floor" bir düğmeyi havada, bir düğmeyi yerde çizdirdi."""
    assert dusen_esya("He stops as the father's button, a small round polished brass button, falls from the mesh onto the sandy floor.") == (
        "He stops as the father's button, a small round polished brass button, is in mid-air, falling from the mesh toward the sandy floor.")
    assert dusen_esya("The coin slips out of his fingers onto the wet cobblestones.") == "The coin is in mid-air, falling out of his fingers toward the wet cobblestones."


@pytest.mark.parametrize("ayni", ["Dust falls from the wood onto her sleeve.", "Snow falls from the roof to the ground.", "The boy falls from the tree onto the ground.", "The cup drops from her hand to the floor and breaks.",
                                  "The stone falls."])
def test_toz_kar_kisi_ve_kirilan_oldugu_gibi_duser(ayni):
    assert dusen_esya(ayni) == ayni


@pytest.mark.parametrize("olay, cizilen", [
    ("He crawls face-down along the silver aluminum ladder toward the hole of dark water from right to left.",
     "He lies flat on his stomach on top of the silver aluminum ladder, stretched out low along the ice, both arms reaching forward toward the hole of dark water. "
     "The silver aluminum ladder lies flat on the ice, under the body."),
    ("Lying face-down on the ladder, he grips the dog's collar.",
     "He lies flat on his stomach on top of the ladder, his chest, belly and legs down on it, and grips the dog's collar. The ladder lies flat on the ice, under the body."),
    ("She inches on her belly across the plank toward the cat, eyes wide.",
     "She lies flat on her stomach on top of the plank, stretched out low along the ice, both arms reaching forward toward the cat, eyes wide. The plank lies flat on the ice, under the body."),
    ("The firefighter crawls along the ladder toward the hole.", "The firefighter crawls along the ladder toward the hole. The ladder lies flat on the ice, under the body."),
    ("He crawls along the ladder and grabs the dog.", "He crawls along the ladder and grabs the dog. The ladder lies flat on the ice, under the body.")])
def test_ustunde_surunulen_merdiven_yerde_yatar(olay, cizilen):
    """224. deneme: iki ayağı açık, dik duran merdivenin üstünden aşan adam çizildi; "crawls" ikinci bir köpek de getirdi."""
    sahne = f"The ice is thin. {olay} The dog looks up."
    assert yatik_merdiven(sahne) == f"The ice is thin. {cizilen} The dog looks up."
    assert yatik_merdiven(yatik_merdiven(sahne)) == yatik_merdiven(sahne)
    assert yatik_merdiven(f"He runs. ||| {sahne}") == f"He runs. ||| {yatik_merdiven(sahne)}"


@pytest.mark.parametrize("ayni", ["He climbs the ladder to the roof.", "The ladder lies abandoned on the ice.", "He lies on the boardwalk.", "The cat crawls along the wall beside the ladder.",
                                  "He crawls along the ladder, which lies flat on the ice. The ladder lies flat on the ice.", "She crawls across the floor."])
def test_tirmanilan_merdiven_dik_kalir(ayni):
    assert yatik_merdiven(ayni) == ayni


@pytest.mark.parametrize("olay, ek", [
    ("He splices the frayed end of the rope, twisting the three strands together with his fingers.", " The rope lies across both his hands, his fingers closed around it."),
    ("She slowly untangles the thin fishing line with both hands.", " The line lies across both her hands, her fingers closed around it."),
    ("He unties the boat's ropes.", " The ropes lie across both his hands, his fingers closed around them."),
    ("She loosens the knot in the red cord.", " The cord lies across both her hands, her fingers closed around it."),
])
def test_ipi_isleyen_elin_parmaklari_ipin_cevresindedir(olay, ek):  # d1 provası, 1 Ocak: iki el halatın yanında, boşlukta durdu
    from otonom_netlik import elde_isleyen
    son = " His brow furrows. Medium shot, eye-level."
    assert elde_isleyen(olay + son) == olay + ek + son
    assert elde_isleyen(elde_isleyen(olay + son)) == olay + ek + son


@pytest.mark.parametrize("metin", [
    "He ties the rope around the iron post, pulling the knot tight with both hands.", "He knots the rope to the saddle.", "She braids her long hair.", "She unties her shoelaces.",
    "She braids three strands of dough into a loaf, her fingers folding one strand over the other.", "He twists the cap.", "The boy unties the rope.",
    "He untangles the net line by line.", "He splices the rope. He holds its end between his knees.", "He untangles the cord, one hand on the spool.",
])
def test_baglanan_ip_ve_zaten_tutulan_esya_oldugu_gibi_kalir(metin):
    from otonom_netlik import elde_isleyen
    assert elde_isleyen(metin) == metin


_USTA = ("An old man in his late 60s, wearing a brown wool sweater and dark grey trousers. A small village workshop with stone walls, "
         "the wooden workbench stands on the right, a small window on the left. Key object: {}. {} Medium wide shot, eye-level.")


@pytest.mark.parametrize("esya,olay,cumle", [
    ("the cane, a dark walnut walking cane with a curved handle", "He brushes glue onto the broken end of the cane and presses the two halves together.", "He sits at the wooden workbench, the cane lying on it right under his hands."),
    ("the shoes, a pair of worn brown leather children's shoes", "He hammers a nail. He waits.", ""),
    ("the watch, a gold pocket watch", "He carefully screws the lid of the watch shut.", "He sits at the wooden workbench, the watch lying on it right under his hands."),
    ("the boot, a small red child's boot", "He pushes a thick needle through the sole of the boot.", "He sits at the wooden workbench, the boot lying on it right under his hands."),
    ("the wall clock, a round wooden wall clock", "The wall clock lies on the workbench. He carefully takes the wall clock apart with a screwdriver.", "He sits at the wooden workbench, the wall clock lying on it right under his hands."),
    ("the music box, a small walnut music box", "He removes the tiny cylinder from the music box with tweezers.", "He sits at the wooden workbench, the music box lying on it right under his hands."),
    ("the coat, a red wool coat", "He removes the coat from the hook.", ""), ("the vase, a blue vase", "He cleans his hands and looks at the vase.", ""),
    ("the wall clock, a round wooden wall clock", "He takes the wall clock apart with a screwdriver.", ""), ("the boot, a small red child's boot", "He pulls the boot over his foot.", ""),
    # Duruşu yazan, eşyayı giydiren, başka yerde ya da elde yapılan iş olduğu gibi kalır
    ("the cane, a dark walnut walking cane", "He wraps a cloth around the cane, sitting on a low stool.", ""), ("the cane, a dark walnut walking cane", "He stands up and leans on the cane.", ""),
    ("the scarf, a red wool scarf", "He wraps the scarf around the boy's neck.", ""), ("the boat, a long wooden fishing boat", "He paints the hull of the boat.", ""),
    ("the clock, a tall grandfather clock", "He winds the clock.", ""), ("the kite, a red paper kite", "He ties the string of the kite and walks to the window.", ""), ("the cane, a walnut cane", "He lifts the cane up to the light.", "")])
def test_tezgahi_olan_usta_esyayi_onunde_onarir(esya, olay, cumle):
    """Baston provası (1 Ocak): usta atölyenin ortasında ayakta durdu, yapıştırma hiç görünmedi."""
    film = _USTA.format(esya, olay)
    yeni = tezgahta(film)
    assert (yeni == film) if not cumle else (cumle in yeni and yeni.index(cumle) < yeni.index("Medium wide"))
    assert tezgahta(yeni) == yeni


def test_ucurtmanin_citasi_resim_cercevesi_sanilmaz():
    film = _USTA.format("the kite, a red paper kite", "He ties the string to the wooden frame of the kite.")
    yeni = tezgahta(film)
    assert "He ties the string to the kite. He sits at the wooden workbench, the kite lying on it" in yeni and "frame of" not in yeni
    resim = _USTA.format("the picture, an old oil painting", "He polishes the wooden frame of the picture.")
    assert "the wooden frame of the picture" in tezgahta(resim)


def test_masasiz_yerde_tezgah_uydurulmaz():
    film = _USTA.format("the cane, a dark walnut walking cane", "He brushes glue onto the cane.").replace("the wooden workbench stands on the right", "an old boat lies on the right")
    assert tezgahta(film) == film


@pytest.mark.parametrize("giysi,ayak", [
    ("a grey tracksuit", "plain white sneakers"), ("a green hoodie and grey sweatpants", "plain white sneakers"), ("a red basketball jersey and white shorts", "plain white sneakers"),
    ("a blue boxing robe and red boxing gloves", "plain black boxing boots"), ("a brown suit and a striped tie", "plain brown leather shoes"),
    ("a white wedding dress with a lace coat", "plain white shoes"), ("a black top hat and a black frock coat", "plain black leather shoes"), ("a black suit jacket and trousers", "plain black leather shoes"),
    ("a green hoodie and white running shoes", ""),
    ("a blue football uniform with shoulder pads", "black cleats"), ("a grey school uniform with a red tie", "plain black leather shoes"), ("a green army uniform", "plain brown leather boots"),
    ("a red racing suit with white stripes", "plain black boots"),
    ("a grey t-shirt, a leather apron and dark jeans", "plain dark brown leather boots"), ("a white beekeeping suit", "plain dark brown leather boots"),
    ("a black tuxedo, a white shirt and a black bow tie", "plain black leather shoes"),
    ("a long black dress", "plain black leather shoes"), ("a yellow dress", "plain brown leather shoes"), ("a white T-shirt splattered with paint and blue jeans", "plain white sneakers"),
    ("a yellow raincoat over a grey hoodie and black trousers", "plain brown leather boots")])
def test_ayakkabi_giysinin_turune_uyar(giysi, ayak):
    film = f"A man in his 30s, short beard, wearing {giysi}. A brick hall. He raises one hand."
    yeni = ayakkabili(film)
    assert (f"wearing {ayak}, {giysi}." in yeni) if ayak else yeni == film


def test_karda_spor_giyen_cizme_giyer():
    assert "plain brown leather boots" in ayakkabili("A man in his 30s, wearing a grey tracksuit. A street under deep snow. He raises one hand.")


def test_projektor_sel_degildir_ve_kayikta_balik_ceken_kayigin_disina_konmaz():
    stat = "A man of 18, short brown hair, wearing a blue football uniform and a white helmet. A stadium at night, bright floodlights. He raises one hand."
    assert "wearing black cleats, a blue football uniform" in ayakkabili(stat)
    for olay in ("He hauls the fish over the side of the boat with both arms.", "She pulls the net into the boat.", "He drags the sack toward the cart."):
        film = f"An old man in his 70s, wearing a yellow coat. {olay} Medium wide shot, eye-level."
        assert agir_is(film) == film
    assert "outside the cart" in agir_is("An old man in his 70s, wearing a yellow coat. He pushes the back of the cart. Medium wide shot, eye-level.")


@pytest.mark.parametrize("giysi, beklenen", [
    ("a black tailcoat, a white shirt and a top hat", "plain black trousers, a black tailcoat"), ("a white shirt, a checkered cloth around his waist and worn sandals", "wearing a white shirt, a checkered cloth"),
    ("a fur parka, fur trousers and sealskin boots", "fur trousers and brown sealskin boots")])
def test_fraginin_pantolonu_siyah_beldeki_ortu_alt_giysidir(giysi, beklenen):
    assert beklenen in cizilir(f"A man in his 40s, short beard, wearing {giysi}. A street. He walks.")


def test_yukari_kaldirilan_fener_sapindan_tutulur():
    """Fenerli kervancı provası (1 Ocak): yanan fener havada avucun üstünde, tabanından duruyordu."""
    assert "He holds the single lantern high by its top handle, the light blazing." in cizilir("A man in his 70s. Dunes. He holds the single lantern high, the light blazing.")
    for ayni in ("He holds the lantern high by its handle.", "He holds the lantern close to his chest.", "He raises the red flag high."):
        assert "top handle" not in cizilir(f"A man in his 70s. Dunes. {ayni}")


@pytest.mark.parametrize("olay, yazilir", [
    ("The metal surface ripples with rapid tremors.", True), ("A shower of sparks falls on the bench.", True), ("The small grey cat curls up asleep.", True), ("He kneels beside the flower bed.", True),
    ("The falcon dives.", True), ("He carries the sleeping baby.", True), ("He sleeps on the sofa.", False), ("He surfs the wave.", False), ("He takes a shower.", False),
    ("He dives after the dog.", False), ("The dog watches him swim.", False), ("He lies in bed.", False)])
def test_yuzey_kivilcim_ve_uyuyan_kedi_ayakkabiyi_dusurmez(olay, yazilir):
    """204. prova (1 Ocak): "surface" sözü sörf sanıldı, filmin hiçbir kişisine ayakkabı yazılmadı, çocuk babasının makosenleriyle çizildi."""
    kisi = "A man of forty, wearing a grey shirt and blue trousers. A workshop. "
    assert ("plain brown leather shoes" in ayakkabili(kisi + olay)) is yazilir


def test_uyuyan_bebegin_tarifi_ninenin_ayakkabisini_dusurmez():
    """228. prova: "Second character: the baby, ..., sleeping peacefully" örgü ören nineyi yalınayak bıraktı."""
    assert "wearing plain brown leather shoes, a long blue dress" in ayakkabili("A woman of seventy, wearing a long blue dress. Second character: the baby, a newborn infant, sleeping peacefully. She rocks the baby.")


@pytest.mark.parametrize("eski, yeni", [
    ("He sets the empty pea box down on the desk as the little boy enters the frame, hugging him tightly.",
     "The little boy hugs him tightly around the waist, his own arms wrapped around the little boy's shoulders. The empty pea box lies on the desk."),
    ("She drops the bag as her husband rushes in and hugs her.", "Her husband hugs her tightly, her own arms wrapped around her husband's back."),
    ("He watches as the dog runs in, hugging her toy.", "He watches as the dog runs in, hugging her toy."), ("He waves while the crowd enters the hall.", "He waves while the crowd enters the hall.")])
def test_gelip_sarilan_tek_anda_cizilir(eski, yeni):
    """204. prova (1 Ocak): bırakma, girme ve sarılma tek karede istendi, sarılma çizilmedi, adamın elleri çocuğun boynunda durdu."""
    assert gelip_sarilan(eski) == yeni and gelip_sarilan(yeni) == yeni


def test_atkinin_lifi_degil_kendisi_ucusur():
    """207. prova (1 Ocak): yolun üstünde havada duran turuncu bir iplik çizildi."""
    assert cizilir("A boy of twelve. Tiny fibers of his amber scarf flutter violently in the wind.").endswith("His amber scarf flutters violently in the wind.")
    assert lifsiz("He sews loose threads of the shirt with a needle.") == "He sews loose threads of the shirt with a needle."



_LAMBA = ("A man in his mid 20s, wearing a teal shirt. Interior of a sand-filled cavern. The magic lamp lies on the central stone pedestal. Key object: the magic lamp, a palm-sized brass lamp. {} Medium wide shot. ||| "
          "A man in his mid 20s, wearing a teal shirt. Interior of a sand-filled cavern. The magic lamp lies on the central stone pedestal. Key object: the magic lamp, a palm-sized brass lamp. {} Medium wide shot.")


@pytest.mark.parametrize("bir,iki,sonuc", [
    ("He strikes the magic lamp with a stone.", "The broken magic lamp glimmers on the ground below.", "The broken magic lamp glimmers on the central stone pedestal."),
    ("He walks in.", "The magic lamp lies on the sandy floor, smoke rising.", "The magic lamp lies on the central stone pedestal, smoke rising."),
    # Düşen, alınan, yere konan lamba yerdedir; başka yerde duran da kendi yerinde kalır
    ("The magic lamp falls from the pedestal.", "The magic lamp lies on the ground.", "The magic lamp lies on the ground."), ("He picks up the magic lamp.", "The magic lamp lies on the ground.", "The magic lamp lies on the ground."),
    ("He walks in.", "The magic lamp glows in his hand.", "The magic lamp glows in his hand."), ("He walks in.", "The stone lies on the ground.", "The stone lies on the ground.")])
def test_dokunulmayan_esya_yerinde_kalir(bir, iki, sonuc):
    """217. prova (1 Ocak): son karede iki sihirli lamba vardı, biri kaidede biri kumda."""
    yeni = yerindeki_esya(_LAMBA.format(bir, iki))
    assert yeni == _LAMBA.format(bir, sonuc) and yerindeki_esya(yeni) == yeni


_AILE = "A {}. A room. Second character: the {}. Third character: the {}. {}"


@pytest.mark.parametrize("kahraman, iki, uc, once, sonra", [
    ("newborn baby", "father, a man in his 30s", "mother, a woman in her 30s", "The newborn sleeps between its parents.", "The newborn sleeps between the father and the mother."),
    ("farmer, a man in his 40s", "son, a boy of six", "daughter, a girl of nine", "The children run ahead. He hugs his kids.", "The son and the daughter run ahead. He hugs the son and the daughter."),
    ("farmer, a man in his 40s", "son, a boy of six", "dog, a brown dog", "He hugs his children.", "He hugs his children."),
    ("farmer, a man in his 40s", "son, a boy of six", "daughter, a girl of nine", "A crowd of children waves.", "A crowd of children waves.")])
def test_anne_baba_ve_cocuklar_adlariyla_yazilir(kahraman, iki, uc, once, sonra):
    """"Parents" ve "children" kalabalık sözüdür: sahneye yeni insanlar isteniyordu (1 Ocak)."""
    assert aile_adiyla(_AILE.format(kahraman, iki, uc, once)) == _AILE.format(kahraman, iki, uc, sonra)


_YARISCI = "A racer, a woman in her 20s, short blonde hair{}, wearing a yellow top. A track. {} ||| A racer, a woman in her 20s, short blonde hair{}, wearing a yellow top. A track. {}"


@pytest.mark.parametrize("bir, iki, sandalye", [
    ("She sits in her racing wheelchair.", "She throws her arms up.", ", sitting in a racing wheelchair"), ("She sits in her wheelchair.", "She stands up and walks.", ""),
    ("She pushes her father's empty wheelchair.", "She smiles.", ""), ("She sits on the grass.", "She smiles.", "")])
def test_tekerlekli_sandalye_her_sahnede_yazilir(bir, iki, sandalye):
    yeni = tekerlekli(_YARISCI.format("", bir, "", iki))
    assert yeni == _YARISCI.format(sandalye, bir, sandalye, iki) and tekerlekli(yeni) == yeni


@pytest.mark.parametrize("giyen, ayak", [
    ("knight, a man in his 30s, wearing {}chainmail under a blue tabard", "plain brown leather boots, "), ("nurse, a woman in her 30s, wearing {}white scrubs", "plain white sneakers, "),
    ("mechanic, a man in his 30s, wearing {}blue overalls and a cap", "plain dark brown leather boots, "), ("baby, a baby boy, wearing {}blue overalls", ""),
    ("farmer, a man in his 50s, wearing {}denim overalls over a shirt and black boots", "")])
def test_tanimliksiz_baslayan_giyside_de_ayakkabi_yazilir(giyen, ayak):
    """"Wearing white scrubs", "wearing chainmail": "a" ile başlamayan giyside ayakkabı hiç yazılmıyordu (1 Ocak)."""
    film = "A boy of eight, wearing a brown tunic and brown leather shoes. A castle yard. Second character: the {}. He waves."
    assert ayakkabili(film.format(giyen.format(""))) == film.format(giyen.format(ayak))


@pytest.mark.parametrize("olay, giyer", [("He falls asleep in the old armchair.", True), ("He sleeps at his desk.", True), ("He sleeps in his bed.", False), ("He is asleep.", False)])
def test_koltukta_uyuyanin_ayakkabisi_yazilir(olay, giyer):
    assert ("leather shoes" in ayakkabili(f"A man in his 60s, wearing a grey sweater and dark trousers. An old house. {olay}")) is giyer


@pytest.mark.parametrize("kisi, ayak", [
    ("A detective in his mid 40s, wearing {}a long grey trench coat, a dark suit and a grey fedora", "plain black leather shoes, "), ("A woman in her 30s, wearing {}a red evening dress and a white fur stole", "plain black leather shoes, "),
    ("A hunter in his 40s, wearing {}a fur coat and a cap", "plain brown leather boots, "), ("A man in his 40s, wearing {}a grey diving suit", "")])
def test_uzun_palto_ve_kurk_etol_ayakkabiyi_bozmaz(kisi, ayak):
    """Uzun paltolu dedektife ayakkabı yazılmıyor, kürk etollü gece elbisesine çizme yazılıyordu (1 Ocak)."""
    film = kisi + ". A street. The child sleeps curled up on the last seat."
    assert ayakkabili(film.format("")) == film.format(ayak)


@pytest.mark.parametrize("once, sonra", [
    ("He pushes his father's wheelchair along the path.", "He pushes the wheelchair, his father sitting in it, along the path."), ("She pushes the old man's black wheelchair.", "She pushes the black wheelchair, the old man sitting in it."),
    ("He pushes his father's empty wheelchair.", "He pushes his father's empty wheelchair."), ("He pushes his father's car.", "He pushes his father's car.")])
def test_itilen_tekerlekli_sandalyede_oturan_yazilir(once, sonra):
    film = "A man in his 40s, wearing plain brown leather shoes, a blue shirt and brown trousers. A park. {}"
    assert tekerlekli(film.format(once)) == film.format(sonra) and "leather shoes" in ayakkabili(film.format(once).replace("plain brown leather shoes, ", ""))
    assert "leather shoes" in ayakkabili("A man in his 40s, wearing a blue shirt and jeans. A bar. They arm-wrestle on a table.")


_TAKSI = "A taxi driver, a man in his 50s, wearing a shirt. A night street. {} ||| A taxi driver, a man in his 50s, wearing a shirt. A night street. Second character: the passenger, a woman in her 30s, wearing a red coat. {}"


@pytest.mark.parametrize("bir, iki, sonuc", [
    ("He drives the yellow taxi.", "The passenger sits in the back seat and cries, the driver turns around. Medium wide shot, eye-level, both whole in the frame. Film look.",
     "Inside the yellow taxi, seen from the side through its open windows, he sits in the driver's seat at the steering wheel. The passenger sits in the back seat behind him and cries, the driver turns around. "
     "Medium shot, eye-level, static shot, both faces in the frame. Film look."),
    ("He waits.", "Rain falls. The passenger gets into the front seat.",
     "Rain falls. Inside the taxi, seen from the side through its open windows, he sits in the driver's seat at the steering wheel. The passenger sits in the front seat beside him."),
    ("He waits.", "The passenger looks at the back seat.", "The passenger looks at the back seat."), ("He rides a motorcycle.", "The passenger sits on the back seat.", "The passenger sits on the back seat.")])
def test_arka_koltuktaki_yolcu_aracin_icindedir(bir, iki, sonuc):
    """Taksi provası (1 Ocak): taksi çizilmedi, yolcu yağmurda yolun ortasında bir sandalyede oturdu."""
    yeni = arabanin_icinde(_TAKSI.format(bir, iki))
    assert yeni == _TAKSI.format(bir, sonuc) and arabanin_icinde(yeni) == yeni


_NINE = "A grandmother in her 80s, white headscarf, wearing a grey cardigan. A village courtyard, a clay oven. {} Film look."
_ASKER, _TORUN = "the soldier, a man in his 20s, wearing a green uniform.", "the boy, a boy of five, wearing a red sweater."


def test_hepsi_diyen_sahnede_uc_kisi_de_yazilir():
    """Uydurma film (1 Ocak): "They all eat bread" sahnesinde torun yoktu, denetçi iki kişi arıyordu."""
    film = " ||| ".join(_NINE.format(x) for x in (
        "She sits under the fig tree.", f"Second character: {_ASKER} Third character: {_TORUN} The soldier lifts the boy.", "They all eat bread at a low table.", "They both laugh."))
    yeni = hep_birlikte(film)
    assert yeni.split(" ||| ")[2] == _NINE.format(f"Second character: {_ASKER} Third character: {_TORUN} They all eat bread at a low table.") and hep_birlikte(yeni) == yeni
    assert [x for i, x in enumerate(yeni.split(" ||| ")) if i != 2] == [x for i, x in enumerate(film.split(" ||| ")) if i != 2]
    ayri = " ||| ".join(_NINE.format(x) for x in (f"Second character: {_TORUN} The boy runs.", f"Second character: {_ASKER} The soldier waves.", f"Second character: {_ASKER} All three hug."))
    assert hep_birlikte(ayri).split(" ||| ")[2] == _NINE.format(f"Second character: {_TORUN} Third character: {_ASKER} All three hug.")
    iki = " ||| ".join(_NINE.format(x) for x in (f"Second character: {_TORUN} The boy runs.", "They all laugh."))
    assert hep_birlikte(iki) == iki


def test_yer_degisen_filmde_dunya_cumlesi_olay_sanilmaz():
    """Başka yerde geçen sahnede dünya cümlesi yoktur; film boyu süren işler o filmlerde yazılmıyordu (1 Ocak)."""
    bas, dunya = "A man in his 30s, wearing a grey coat.", "A quiet room with a bed."
    film = f"{bas} {dunya} He lies on the bed. ||| {bas} {dunya} The cat walks toward him. ||| {bas} Elsewhere, a sunny park. He walks. ||| {bas} Elsewhere, a sunny park. He waves."
    assert yatan_kalir(film).split(" ||| ")[1] == f"{bas} {dunya} He still lies on the bed. The cat walks toward him."


def test_bale_giysisine_patik_yazilir():
    assert "soft white ballet slippers" in cizilir("A ballerina, a girl of twelve, black hair, wearing a pink tutu. An empty old theatre. She dances. Wide full-body shot, eye-level.")


def test_yatakta_uyumayanin_ayakkabisi_yazilir():
    """Torunun el arabasında uyuduğu filmde dedenin de ayağı çıplaktı (uydurma film, 1 Ocak)."""
    film = "A gardener, a man in his 70s, wearing blue overalls and a checkered shirt. A {}. The boy falls asleep {}. Wide full-body shot, eye-level."
    assert "plain dark brown leather boots" in cizilir(film.format("rose garden", "in the wheelbarrow")) and "boots" not in cizilir(film.format("small bedroom", "on the bed"))


@pytest.mark.parametrize("film, ayak", [
    ("A goalkeeper, a boy of eleven, wearing a green jersey and black shorts. A muddy football field. He dives and stops the ball.", "black cleats"),
    ("A monk, an old man with a shaved head, wearing an orange robe. A mountain temple. He sweeps the yard.", "plain brown leather sandals"),
    ("A diver, a man in his 40s, wearing a grey shirt and blue shorts. A wooden pier. He dives into the sea.", "")])
def test_sahadaki_ve_tapinaktaki_ayakkabi(film, ayak):
    """Kalecinin dalışı yüzme sanılıyor, iki çocuk da ayakkabısız kalıyordu; keşişe deri ayakkabı yazılıyordu (uydurma filmler, 1 Ocak)."""
    yeni = cizilir(f"{film} Wide full-body shot, eye-level.")
    assert f"wearing {ayak}," in yeni if ayak else not re.search(r"shoes|boots|sandals|cleats", yeni)


_LIMAN = "An old fisherman, a man of 70, white beard, wearing a blue coat and grey trousers. A stone harbor. {} Medium wide shot, eye-level."
_KIZ_TARIF, _KOPEK_TARIF = "the girl, a girl of nine, long black hair, wearing a yellow dress.", "the dog, a small white terrier."
_FIRINCI_TARIF = "the baker, a large man with a brown beard, wearing a white apron and dark trousers."


@pytest.mark.parametrize("oteki,once,sahne,beklenen", [
    (_KOPEK_TARIF, "1 The girl waves.", "2 The dog finds them asleep in the boat.", "12"),
    (_KOPEK_TARIF, "12 The girl drops his keys in the snow near the dog.", "2 The dog finds them under the bench.", "2"),
    (_KOPEK_TARIF, "1 The girl waves.", "2 The dog buries the bones and sits on them.", "2"),
    (_KOPEK_TARIF, "12 The girl pets the dog.", " They walk home along the pier.", "12"),
    (_KOPEK_TARIF, "1 The girl waves.", "2 They sit on the pier and the dog sleeps.", "12"),
    (_KOPEK_TARIF, "1 The girl waves.", "2 They run along the pier.", "2"),
    (_FIRINCI_TARIF, "12 The girl hides behind the baker.", " He hands her a warm bun.", "1"),
    (_FIRINCI_TARIF, "12 The girl hides behind the baker.", "2 The baker gives her a bun.", "12"),
    (_FIRINCI_TARIF, "12 The girl hides behind the baker.", "2 The baker gives him a bun.", "2"),
    (_FIRINCI_TARIF, "1 The girl waves.", "2 The baker brings bread and the three of them eat.", "12"),
    (_FIRINCI_TARIF, "1 The girl waves.", "2 The baker shows him the three loaves of bread.", "2"),
    (_FIRINCI_TARIF, "1 The girl waves.", "2 The baker lifts two loaves and carries them to the cart.", "2"),
    (_FIRINCI_TARIF, "12 The girl hides.", " He holds her photo and cries.", ""),
    (_KOPEK_TARIF, "2 The dog grabs his hat and runs away.", "1 The girl chases it down the steps.", "12"),
    (_FIRINCI_TARIF, "1 The girl waves.", "2 The baker hugs both of them on the hilltop.", "12"),
    (_FIRINCI_TARIF, "1 The girl waves.", "2 The baker waves with both hands.", "2"),
    (_KOPEK_TARIF, "1 The girl waves.", "2 The dog drops the map on his head and they laugh.", "12"),
    (_KOPEK_TARIF, "2 The dog finds a bone.", "1 The girl picks it up.", "1"),
    (_KOPEK_TARIF, "2 The dog sits down.", "1 The girl whispers in its ear and gives it a piece of bread.", "12"),
    (_KOPEK_TARIF, "2 The dog stops.", "1 The girl carries it in her arms.", "12"),
    (_KOPEK_TARIF, "2 The dog drops a bone.", "1 The girl carries it home.", "1"),
    (_KOPEK_TARIF, "2 The dog limps.", "1 The girl walks beside it.", "12"),
    (_KOPEK_TARIF, "1 The girl waves.", "2 They walk down the pier, the dog at their feet.", "12"),
    (_KOPEK_TARIF, "1 The girl waves.", "2 He shows her the photo and the dog barks.", "12"),
    (_FIRINCI_TARIF, "12 The girl hides behind the baker.", " He hands the letter to her and she reads it.", "1"),
    ("the baby, a baby wrapped in a white cloth.", "12 The girl hands the baby to him.", "2 He holds the baby and smiles, she stands beside him.", "12"),
])
def test_uc_karakterli_filmde_zamirle_anilan_sahneye_yazilir(oteki, once, sahne, beklenen):
    """"The dog leads them to the garden": iki yan karakterli filmde adı geçmeyen çocuk karede yoktu (üç karakterli uydurma filmler, 1 Ocak)."""
    def yaz(x):
        kim, olay = x.split(" ", 1)
        return _LIMAN.format(" ".join([f"{sira} character: {t}" for sira, t in zip(("Second", "Third"), [t for no, t in (("1", _KIZ_TARIF), ("2", oteki)) if no in kim])] + [olay]))

    yeni = eksik_yan(" ||| ".join(map(yaz, (once, sahne))))
    son = yeni.split(" ||| ")[1]
    assert "".join(no for no, t in (("1", _KIZ_TARIF), ("2", oteki)) if t in son) == beklenen
    assert son.count("Second character:") == bool(beklenen) and son.count("Third character:") == (len(beklenen) == 2) and eksik_yan(yeni) == yeni


def test_kovalanan_hayvanin_ardindaki_iki_insan_sahnededir():
    """"The fox snatches the map. ||| They chase it": kovalayan iki insan, tilki ise kaçandır; kardeş karede yoktu (uydurma film, 1 Ocak)."""
    s = [_LIMAN.format(f"Second character: {_KOPEK_TARIF} The dog snatches his hat and runs up the stairs."), _LIMAN.format("They chase it over the wet stones."),
         _LIMAN.format(f"Second character: {_KIZ_TARIF} The girl laughs.")]
    son = eksik_yan(" ||| ".join(s)).split(" ||| ")[1]
    assert _KOPEK_TARIF in son and _KIZ_TARIF in son and "They chase the dog over the wet stones." in son


@pytest.mark.parametrize("yan, sahneler, sonuc", [
    ("the foal, a newborn brown foal.", ["The foal falls into the straw.", "He strokes its wet neck and lifts it on its feet."], "He strokes the foal's wet neck and lifts it on its feet."),
    ("the monster, a small furry purple monster with one eye.", ["The monster blinks at him.", "He offers it a cookie.", "It eats the cookie and purrs."], "The monster eats the cookie and purrs."),
    ("the lamb, a small white lamb.", ["The lamb bleats.", "He opens the box and looks into it."], ""),
    ("the girl, a girl of five.", ["The girl waves.", "He strokes its neck."], "")])
def test_tek_hayvanli_filmde_it_diye_anilan_hayvan_yazilir(yan, sahneler, sonuc):
    """"He strokes its wet neck" (tay), "It eats the cookie" (canavar): yalnız zamirle anılan hayvan karede yoktu (uydurma filmler, 1 Ocak)."""
    once = [_LIMAN.format(f"Second character: {yan} {sahneler[0]}"), *map(_LIMAN.format, sahneler[1:])]
    son = eksik_yan(" ||| ".join(once)).split(" ||| ")[-1]
    assert (yan in son and sonuc in son) if sonuc else son == once[-1]


def _uclu(bas, yanlar, sahneler):
    """sahneler: (olay, yazılı yan kişilerin sırası); dönen: sahnede tarifi olan yan kişilerin sırası ve olay."""
    metin = " ||| ".join(f"{bas} A hall. " + "".join(f"{'Third' if s else 'Second'} character: {yanlar[s]} " for s in kim) + f"{olay} Medium shot, eye-level." for olay, kim in sahneler)
    return [("".join(str(j) for j, y in enumerate(yanlar) if y in x), x) for x in eksik_yan(metin).split(" ||| ")]


def test_uc_kisilik_filmde_zamirle_anilan_oteki_kisi_sahnededir():
    """Tarih konulu uydurma filmler (1 Ocak): "lets him touch his sword", "bows to both of them", "sees her bleeding feet" diyen sahnelerde anılan kişi karede yoktu."""
    viking = ("A Viking mother, a woman in her 30s, wearing a fur cloak.", ("the son, a boy of eight, wearing a grey tunic.", "the chief, a huge man with a grey beard, wearing chainmail."))
    assert [x[0] for x in _uclu(*viking, [("The son shows the axe to the chief.", (0, 1)), ("The chief kneels and lets him touch his real sword.", (1,)), ("The chief scratches his beard.", (1,)),
                                          ("The chief lifts him onto his shoulders.", (1,)), ("She smiles at them.", ()), ("The son hugs her.", (0,)), ("The chief gives her a fish.", (1,))])] == ["01", "01", "1", "01", "01", "0", "1"]
    asker = ("An old soldier, a man in his 90s, wearing a beret.", ("the great-grandson, a boy of seven, wearing a grey coat.", "the nurse, a woman in her 40s, wearing a white uniform."))
    assert [x[0] for x in _uclu(*asker, [("The great-grandson lays a flower on the stone.", (0,)), ("He gives him the harmonica and the nurse wipes her eyes.", (1,)), ("The nurse gives him a pill.", (1,)),
                                         ("He waves at both of them.", ())])] == ["0", "01", "1", "01"]
    tuccar = ("A silk merchant, a man in his 50s, wearing a blue silk robe.", ("the thief, a girl of twelve, wearing a torn brown dress.", "the guard, a tall man with a scar, wearing leather armor."))
    assert [x[0] for x in _uclu(*tuccar, [("The guard catches the thief.", (0, 1)), ("He sees her bleeding feet and sends the guard away.", (1,)), ("The guard bows to him.", (1,)), ("He remembers her photo.", ())])] == ["01", "01", "1", ""]
    kiz = ("A samurai's daughter, a girl of eleven, wearing a pink kimono.", ("the father, a man in his 40s, wearing a dark blue kimono.", "the grandmother, an old woman with white hair, wearing a purple kimono."))
    assert [x[0] for x in _uclu(*kiz, [("The father takes her hands.", (0,)), ("She bows to both of them under the falling petals.", ()), ("The grandmother pours tea for them.", (1,)), ("The grandmother gives her a fan.", (1,))])] \
        == ["0", "01", "01", "1"]


def test_uc_kisilik_filmde_zamirle_anilan_robot_ve_aslan_sahnededir():
    mucit = ("An inventor, a man in his 60s, wearing a brown coat.", ("the daughter, a young woman with a long braid, wearing a white blouse.", "the robot, a small brass robot with round blue eyes."))
    yeni = _uclu(*mucit, [("The robot opens its eyes and raises its hand.", (1,)), ("The daughter shakes its hand and it bows.", (0,)), ("It carries a tea tray to them and they applaud.", ()), ("He repairs its arm.", ())])
    assert [x[0] for x in yeni] == ["1", "01", "01", "1"] and "shakes the robot's hand" in yeni[1][1] and "The robot carries a tea tray to them" in yeni[2][1] and "repairs the robot's arm" in yeni[3][1]
    gladyator = ("A gladiator, a man in his 30s, wearing a leather skirt and a bronze shoulder guard.", ("the boy, a slave boy of ten, wearing a rough brown tunic.", "the lion, a huge male lion with a dark mane."))
    yeni = _uclu(*gladyator, [("The lion circles him and roars.", (1,)), ("He sees a thorn in its paw and drops his sword.", ()), ("He pulls out the thorn while the boy holds his breath.", (0,)),
                              ("The lion lies down beside them and the crowd falls silent.", (1,)), ("He opens the gate.", ())])
    assert [x[0] for x in yeni] == ["1", "1", "01", "01", ""] and "a thorn in the lion's paw" in yeni[1][1]


@pytest.mark.parametrize("metin, soz", [
    ("A king, a small boy of nine, wearing a golden crown, a red velvet robe and white tights. A huge throne room. He laughs.", "wearing plain brown leather shoes, a golden crown"),
    ("A pharaoh's scribe, a man in his 40s, wearing a white linen kilt and a gold collar. A pyramid. He writes.", "wearing plain brown leather sandals, a white linen kilt"),
    ("A piper, a man in his 50s, wearing a tartan kilt and a white shirt. A castle yard. He plays.", "wearing cream wool knee socks and black leather shoes, a tartan kilt"),
    ("A guard, a tall man with a scar, wearing leather armor. A market. He stands.", "wearing plain brown leather shoes, leather armor"),
    ("An inventor, a man in his 60s, wearing goggles on his forehead, a brown coat and grey trousers. An attic. He smiles.", "wearing plain brown leather shoes, goggles on his forehead"),
    ("A baker, a fat man in his 50s, wearing a white apron and a cloth cap. A narrow street. He smiles.", "wearing plain brown leather shoes, a white apron"),
    ("A beggar, an old woman, wearing ragged grey clothes. A narrow street. She smiles.", "wearing plain brown leather shoes, ragged grey clothes"),
    ("A Mongol girl, a girl of thirteen, wearing a blue deel. The steppe. She smiles.", "wearing plain brown leather boots, a blue deel"),
    ("An architect, an old man, wearing a long white robe. A dusty pyramid building site. He shapes the model from mud.", "wearing plain brown leather sandals, a long white robe"),
    ("An Egyptian queen, a woman in her 40s, wearing a white pleated dress. A palace terrace. She smiles.", "wearing plain brown leather sandals, a white pleated dress"),
    ("A general, a strong man, wearing a leather breastplate and a blue helmet. A field. He smiles.", "leather shoes, a leather breastplate"),
    ("A senator, an old man, wearing a white toga. An ancient Roman forum. He speaks.", "wearing plain brown leather sandals, a white toga"),
    ("A shepherd boy, a boy of ten, wearing a brown tunic. A hill at night. He sleeps by the fire.", "leather boots, a brown tunic")])
def test_taytli_kral_ve_zirhli_muhafizin_ayakkabisi_yazilir(metin, soz):
    assert soz in cizilir(metin)


def test_kanayan_ayakli_hirsiz_yalinayaktir_tuccar_degil():
    metin = ("A silk merchant, a man in his 50s, wearing a blue silk robe and a white turban. A caravan camp at night. Second character: the thief, a girl of twelve, wearing a torn brown dress. He sees her bleeding feet. ||| "
             "A silk merchant, a man in his 50s, wearing a blue silk robe and a white turban. A caravan camp at night. Second character: the thief, a girl of twelve, wearing a torn brown dress. She sleeps by the fire wrapped in the silk.")
    yeni = cizilir(metin)
    assert yeni.count("the thief, a girl of twelve, barefoot, wearing") == 2 and yeni.count("wearing plain brown leather sandals, a blue silk robe") == 2


def test_tarihi_filmde_kartal_katir_ve_ikinci_kisi_sahnededir():
    """"ties its hood", "throws it into the sky", "puts it on his shoulders", "wraps them both in his coat" (uydurma filmler, 1 Ocak): kartal, katır, titreyen er ve köpek karede yoktu."""
    kartal = ("A Mongol girl, a girl of thirteen, wearing a blue deel and a fur hat.", ("the eagle, a huge golden eagle.", "the grandfather, an old man with a wrinkled face, wearing a brown deel."))
    yeni = _uclu(*kartal, [("The eagle lands on her arm.", (0,)), ("The grandfather laughs and ties its hood.", (1,)), ("She throws it into the sky.", ()), ("It comes back with a fox and he hugs her.", ())])
    assert [x[0] for x in yeni] == ["0", "01", "0", "01"] and "ties the eagle's hood" in yeni[1][1] and "The eagle comes back" in yeni[3][1]
    katir = ("A centurion, a man in his 40s, wearing a red cape and bronze armor.", ("the recruit, a boy of sixteen, wearing a brown tunic.", "the mule, a grey mule loaded with sacks."))
    yeni = _uclu(*katir, [("The mule refuses to move.", (1,)), ("The recruit pulls its rope and slips in the snow.", (0,)), ("He takes off his cape and puts it on his shoulders.", ()), ("They lead it over the pass at dawn.", ())])
    assert [x[0] for x in yeni] == ["1", "01", "0", "01"] and "puts it on the recruit's shoulders" in yeni[2][1]
    yetim = ("An orphan, a girl of eight, wearing a torn grey dress.", ("the lamplighter, a tall thin man, wearing a long black coat.", "the dog, a scruffy white terrier."))
    assert [x[0] for x in _uclu(*yetim, [("The lamplighter greets her.", (0,)), ("The dog barks at their shadows.", (1,)), ("He wraps them both in his coat.", ())])] == ["0", "1", "01"]
    firinci = ("A baker, a fat man in his 50s, wearing a white apron.", ("the beggar, an old woman with one tooth, wearing ragged grey clothes.", "the knight, a young man in shining armor."))
    assert [x[0] for x in _uclu(*firinci, [("The beggar stares at the bread.", (0,)), ("The knight pushes her aside.", (1,)), ("He gives her the bread and glares at him.", (0,)), ("The knight kneels and kisses her hand.", (1,))])] \
        == ["0", "01", "01", "01"]
    kole = ("A slave boy, a boy of twelve, wearing a dirty loincloth.", ("the overseer, a big man with a whip, wearing a white kilt.", "the architect, an old man with a walking stick, wearing a long white robe."))
    assert [x[0] for x in _uclu(*kole, [("The overseer raises his whip.", (0,)), ("The architect grabs his arm and stops him.", (1,)), ("The architect shows him the plans.", (1,))])] == ["0", "01", "1"]


def test_yatakta_yatan_yan_kisi_hekimin_ayakkabisini_sildirmez():
    """Veba hekimi (uydurma film, 1 Ocak): hasta yatakta, hekim ve çırağı ayakta; üçünün de ayağında ne olduğu yazmıyordu."""
    bas = "An apprentice, a boy of fifteen, wearing a black cloak and a wide hat. A dark alley."
    hekim, anne = "Second character: the doctor, a tall man, wearing a long black coat.", "Third character: the mother, a weak woman in her 30s, wearing a white nightgown."
    yeni = cizilir(f"{bas} {hekim} The doctor knocks on a door. ||| {bas} {hekim} {anne} The mother lies in bed and coughs. The doctor opens his bag. ||| {bas} {hekim} {anne} The doctor kneels by her bed.")
    assert yeni.count("wearing plain brown leather shoes, a black cloak") == 3 and yeni.count("wearing plain brown leather shoes, a long black coat") == 3 and yeni.count("wearing a white nightgown") == 2
    yeni = cizilir(f"{bas} {hekim} {anne.replace('a white nightgown', 'a blue sweater and trousers')} The mother lies in her bed and coughs.")
    assert "wearing a blue sweater" in yeni and "shoes, a black cloak" in yeni


def test_gulen_ogulun_taktigi_migfer_generalindir():
    kralice = ("An Egyptian queen, a woman in her 40s, wearing a white dress.", ("the son, a boy of four, wearing a small white kilt.", "the general, a strong man in his 40s, wearing a leather breastplate and a blue helmet."))
    assert [x[0] for x in _uclu(*kralice, [("She holds her son on her lap.", (0,)), ("The general kneels and offers her a scroll.", (1,)),
                                               ("The son pulls off his helmet and puts it on.", (0,)), ("The son grabs his wooden horse.", (0,))])] \
        == ["0", "1", "01", "0"]


def test_geri_getirilen_ve_asilan_esya_ile_guguklu_saat():
    """"The girl brings it back", "He lifts the grandson to hang it on the wall", "The cuckoo jumps out" (uydurma filmler, 1 Ocak): asa ve saat karede yoktu, guguk canlı kuş sanılıyordu."""
    bas, asa = "A storyteller, an old man, wearing a brown robe. A village square.", "Key object: the staff, a tall wooden staff."
    esek = "Second character: the donkey, a small brown donkey."
    yeni = cizilir(f"{bas} {asa} He leans on the staff. ||| {bas} {esek} {asa} The donkey steals the staff and runs. ||| {bas} The girl brings it back and he pats her head.").split(" ||| ")
    assert "The girl brings the staff back" in yeni[2] and asa in yeni[2]
    bas, saat = "A watchmaker, an old man, wearing a black vest and a white shirt. A small workshop.", "Key object: the clock, an old wooden cuckoo clock."
    yeni = cizilir(f"{bas} {saat} He opens the back of the clock. ||| {bas} The cuckoo jumps out and they both laugh. ||| {bas} {saat} He cleans the clock. ||| {bas} He lifts the grandson to hang it on the wall.").split(" ||| ")
    assert "The little carving of the clock jumps out" in yeni[1] and saat in yeni[1] and "to hang the clock on the wall" in yeni[3] and saat in yeni[3]


@pytest.mark.parametrize("bas, esya, olaylar, yeni", [
    ("A chef, a man in his 30s, wearing a white jacket. A kitchen.", "the knife, a long Japanese knife.", ("He sharpens the knife on a wet stone.", "He slices a tomato so thin that light passes through."),
     "He slices a tomato with the knife so thin that"),
    ("A mother, a woman in her 20s, wearing blue jeans. A kitchen.", "the cake, a small chocolate cake.", ("She spreads the cream on the cake.", "She licks her finger.", "She sticks three candles into it."), "candles into the cake."),
    ("A mother, a woman in her 20s, wearing blue jeans. A kitchen.", "the cake, a small chocolate cake.", ("She spreads the cream on the cake.", "She licks her finger and looks at the clock.", "She carries it into the dark bedroom."),
     "carries the cake into"),
    ("A guide, a man in his 40s, wearing an orange jacket. A snowy ridge.", "the rope, a red climbing rope.", ("He ties a knot in the rope.", "He anchors it around a rock."), "He anchors the rope around a rock."),
    ("A guide, a man in his 40s, wearing an orange jacket. A snowy ridge.", "the rope, a red climbing rope.", ("He ties a knot in the rope.", "He climbs down the icy wall."), "climbs down the icy wall on the rope."),
    ("A boxer, a man in his 60s, wearing a grey hoodie. A gym.", "the gloves, a pair of red boxing gloves.", ("He takes the gloves out of a bag.", "He laces them slowly with his teeth."), "laces the gloves slowly"),
    ("A boxer, a man in his 60s, wearing a grey hoodie. A gym.", "the gloves, a pair of red boxing gloves.", ("He takes the gloves out of a bag.", "He hits the heavy bag and dust flies."), "hits the heavy bag with the gloves and"),
    ("A nurse, a woman in her 30s, wearing blue scrubs. A corridor.", "the letter, a folded paper letter.", ("She reads the letter.", "Tears fall on the paper."), "Tears fall on the letter."),
    ("A cook, an old man, wearing a white coat. A sushi bar.", "the fish, a silver mackerel.", ("He washes the fish.", "He cuts it with one long stroke."), "He cuts the fish with one long stroke."),
    ("A tailor, a woman in her 50s, wearing a black dress. A sewing room.", "the jacket, a grey jacket.", ("The jacket hangs by the window.", "She cuts the last thread with her teeth."), "the last thread of the jacket with her teeth"),
    ("A widower, a man in his 70s, wearing a brown cardigan. A kitchen.", "the teapot, a blue teapot.", ("He fills the teapot.", "He puts two cups on the table.", "He pours tea into both cups."),
     "pours tea into both cups from the teapot."),
    ("A musician, an old man, wearing a brown coat. A subway entrance.", "the accordion, a red accordion.", ("He wipes the accordion.", "He smiles and plays louder."), "plays the accordion louder."),
    ("A potter, a woman in her 50s, wearing a blue dress. A courtyard.", "the bowl, a wide clay bowl.", ("The bowl collapses under her hands.", "She laughs and starts again."), "starts again on the bowl."),
    ("A father, a man in his 60s, wearing a black suit. A bedroom.", "the tie, a dark blue silk tie.", ("He struggles with the tie.", "He finally makes a perfect knot."), "a perfect knot in the tie.")])
def test_el_isi_filminde_alet_ve_esya_her_sahnede_adiyla(bas, esya, olaylar, yeni):
    """Tek yetişkinli el işi filmleri (1 Ocak): bıçaksız doğranan domates, boşluğa dikilen mum, ipsiz inilen buz duvarı."""
    son = cizilir(" ||| ".join(f"{bas} {'Key object: ' + esya + ' ' if esya.partition(',')[0] in o.lower() else ''}{o} Medium shot, eye-level." for o in olaylar)).split(" ||| ")[-1]
    assert yeni in son and f"Key object: {esya}" in son


@pytest.mark.parametrize("olaylar", [("He sharpens the knife.", "He cuts his finger and wraps it in a cloth."),
                                     ("He sharpens the knife.", "He cuts the rope with an axe."), ("He sharpens the knife.", "He finds a letter.", "He holds it up.")])
def test_baska_aletle_kesen_ve_baska_esyayi_tutan_kisiye_bicak_verilmez(olaylar):
    bas = "A sailor, a man in his 30s, wearing a white shirt. A ship deck."
    son = cizilir(" ||| ".join(f"{bas} {'Key object: the knife, a long knife. ' if 'the knife' in o else ''}{o} Medium shot, eye-level." for o in olaylar)).split(" ||| ")[-1]
    assert "knife" not in son


def test_tekerlekli_sandalye_basketbolcusu_sandalyesindedir():
    """Sandalye yalnız işinin adında geçiyordu (uydurma film, 1 Ocak): oyuncu ayakta çiziliyordu."""
    bas = "A wheelchair basketball player, a woman in her 20s, wearing a yellow jersey and black shorts. An empty indoor court."
    yeni = cizilir(f"{bas} She spins the ball on her finger. ||| {bas} She falls sideways and lies on the floor. ||| {bas} She climbs back into the chair and smiles.").split(" ||| ")
    assert "She sits in her sports wheelchair." in yeni[0] and "Her sports wheelchair lies on its side next to her." in yeni[1] and "back into the sports wheelchair" in yeni[2] and "white sneakers" in yeni[0]


IS_ADIYLA = [
    ("A river ranger, a man in his 50s, wearing a green shirt. A river. Second character: the boy, a ten-year-old boy, wearing a red shirt. Third character: the elephant, a young grey elephant.",
     ("The boy clings to a branch.", "The ranger throws him a rope.", "The elephant walks into the water and stretches out its trunk to him."), ("the boy", "the boy", "trunk to the boy")),
    ("A monk, a young man, wearing an orange robe. A bridge. Second character: the merchant, a fat man, wearing a green robe. Third character: the monkey, a small brown monkey.",
     ("The merchant chases the monkey.", "The monk grabs him by the wrist.", "The monkey drops the purse."), ("the merchant", "the merchant", "the monkey")),
    ("A nomad, an old man, wearing a blue robe. Dunes. Second character: the pilot, a woman in her 30s, wearing a brown jacket. Third character: the camel, a tall brown camel.",
     ("The pilot crawls out of the plane.", "He helps her climb onto the camel.", "He leads the camel."), ("the pilot", "the pilot", "the camel")),
    ("A cave explorer, a man in his 40s, wearing grey overalls. A cave. Second character: the girl, an eight-year-old girl, wearing a yellow raincoat. Third character: the bat, a small brown bat.",
     ("The bat flies over the girl.", "They follow the bat toward the light.", "The girl waves at the bat."), ("the girl", "the girl", "the bat")),
    ("A mail carrier, a man in his 20s, wearing a blue uniform. A road. Second character: the widow, an old woman, wearing a black dress. Third character: the wolf, a lean grey wolf.",
     ("The wolf blocks his way.", "He breaks his bread in two and throws it half.", "The widow strokes the wolf."), ("the wolf", "throws the wolf half", "the widow")),
]


@pytest.mark.parametrize("bas, olaylar, beklenen", IS_ADIYLA)
def test_kahraman_isiyle_anilinca_yanindaki_sahnededir(bas, olaylar, beklenen):
    """"The ranger throws him a rope" (uydurma macera filmleri, 1 Ocak): "him" kahramanın kendisi sanılıyor, oğlan sahneye girmiyordu."""
    tarif, *yan = re.split(r" (?=(?:Second|Third) character:)", bas)
    adlar = [re.search(r": the ([\w-]+),", y)[1] for y in yan]
    yeni = cizilir(" ||| ".join(" ".join([tarif, *(y for y, a in zip(yan, adlar) if re.search(rf"\b{a}\b", o)), o]) for o in olaylar)).split(" ||| ")
    for sahne, soz in zip(yeni, beklenen):
        assert soz in sahne, sahne
    assert all(f": {b}," in y for b, y in zip(beklenen[:2], yeni) if b.count(" ") == 1)


KAYIKTA = ("A man in his forties, short hair, wearing a navy work shirt with a single amber stripe on the left cuff, denim overalls, and brown boots. The small wooden dock stretches over gentle rippling water under a pale sky. "
           "The dock planks are weathered gray wood. The water lies on the left, the dock stands on the right. Key object: the soaked cloth, a damp, feather-covered cloth, pale gray with a few brown hairs, slightly frayed.")


def test_kayikta_gecen_filmin_dunyasi_kayiktir():
    """1 Ocak 09:00 videosu: olaylar kayıkta, dünya cümlesi iskelede; kayık ikinci sahnede yok oldu, bez tahtanın üstüne çizildi, şerit her sahnede başka yerdeydi."""
    olay = ["He presses the soaked cloth deep into the crack of the boat’s hull and water splashes back.",
            "He slides a heavy wooden board over the soaked cloth, the cloth bulging and tiny feathers puffing from its surface, gentle sway of the vessel.",
            "He pulls the oars and smiles."]
    yeni = cizilir(" ||| ".join(f"{KAYIKTA} {x}" for x in olay)).split(" ||| ")
    assert all("rowboat" in x and "dock" not in x and "amber" not in x and "hairs" not in x and "feather" not in x for x in yeni), yeni
    assert "He kneels on both knees" in yeni[0] and "long dark crack" in yeni[0] and "The board lies flat on top of the cloth" in yeni[1] and "out on gentle rippling water under a pale sky." in yeni[2]


def test_kayiktaki_catlagi_tikayan_diz_coker():
    """Deneme çizimi: "He lunges forward" yazınca adam ana karedeki gibi oturup kaldı. Duruşu yazılmışsa ya da yalnız bakıyorsa diz çöktürülmez."""
    def ilk(is_):
        return cizilir(f"{KAYIKTA} {is_} Water rises. ||| {KAYIKTA} He pulls the oars.").split(" ||| ")[0]
    assert "He kneels on both knees" in ilk("He lunges forward, both arms pressing the soaked cloth deep into the crack of the boat’s hull.")
    for x in ("He crouches and presses the soaked cloth into the crack of the boat’s hull.", "He looks at the water inside the crack of the boat’s hull."):
        assert "both knees" not in ilk(x) and "long dark crack" in ilk(x), x


@pytest.mark.parametrize("olaylar", [("He ties the boat to the dock.", "He pulls the oars.", "He climbs into the boat."), ("He sits on the dock.", "He looks at the water.", "He closes the crack of the boat’s hull.")])
def test_iskelede_gecen_filmin_dunyasi_degismez(olaylar):
    assert "The small wooden dock stretches over" in cizilir(" ||| ".join(f"{KAYIKTA} {x}" for x in olaylar))


KASIF = ("An explorer, a man in his 40s, wearing a khaki shirt. A jungle. Second character: the guide, a young woman with a long braid, wearing a green vest. "
         "Third character: the jaguar, a spotted jaguar.")
MACERA = [
    ("A diver, a woman in her 20s, wearing a black wetsuit. A reef. Second character: the photographer, a man in his 40s, wearing a blue wetsuit. Third character: the dolphin, a grey dolphin.",
     ("The photographer waves at the dolphin.", "The diver cuts the net and frees his foot."), "the photographer,"),
    ("A surfer, a young man, wearing a green wetsuit. A beach. Second character: the girl, a six-year-old girl, wearing a pink dress. Third character: the turtle, a small sea turtle.",
     ("The girl finds the turtle upside down on the sand.", "The surfer turns it over gently."), "turns the turtle over"),
    ("A surfer, a young man, wearing a green wetsuit. A beach. Second character: the girl, a six-year-old girl, wearing a pink dress. Third character: the turtle, a small sea turtle.",
     ("The girl lifts the turtle.", "A gull dives at it and the girl shields it with her body."), "dives at the turtle"),
    ("A surfer, a young man, wearing a green wetsuit. A beach. Second character: the girl, a six-year-old girl, wearing a pink dress. Third character: the turtle, a small sea turtle.",
     ("The girl lifts the turtle.", "The surfer and the girl watch it swim away."), "watch the turtle swim"),
    ("A guard, a woman in her 30s, wearing silver armor. A forest. Second character: the princess, a seven-year-old girl, wearing a white dress. Third character: the bear, a huge brown bear.",
     ("The princess picks a flower.", "The bear rises on its hind legs in front of them."), "the princess,"),
    ("A driver, a man in his 50s, wearing an orange jacket. A road. Second character: the grandmother, an old woman, wearing a long brown coat. Third character: the cat, a fat orange cat.",
     ("The grandmother waves a lantern.", "The cat sleeps on the dashboard while they drive through the snow."), "the grandmother,"),
    ("An astronaut, a woman in her 40s, wearing a white spacesuit. A planet. Second character: the engineer, a young man, wearing a white spacesuit. Third character: the alien, a small green alien.",
     ("The engineer waves at the alien.", "It leads them to a hidden spring."), "The alien leads them"),
    (KASIF, ("The jaguar steps onto the bridge in front of the guide.", "He lowers the map and looks it in the eyes."), "looks the jaguar in the eyes"),
    (KASIF, ("The jaguar looks at the guide.", "It turns around and disappears, and she lets out her breath."), "Second character: the guide, a young woman with a long braid"),
    (KASIF, ("The jaguar looks at the guide.", "It turns around and disappears, and she lets out her breath."), "The jaguar turns around"),
    (KASIF, ("The jaguar looks at the guide.", "The guide scares it away with a torch."), "scares the jaguar away"),
    (KASIF, ("The jaguar lies on the ground.", "He binds its paw while the guide holds the lamp."), "binds the jaguar's paw"),
    (KASIF, ("The guide opens a thermos.", "The jaguar sleeps.", "He pours her tea."), "the guide, a young woman"),
    (KASIF, ("The guide feeds the jaguar.", "At sunrise they wave at him from the hill."), "the guide, a young woman"),
    (KASIF, ("The guide feeds the jaguar.", "At sunrise they wave at him from the hill."), "the jaguar, a spotted"),
    (KASIF, ("The guide feeds the jaguar.", "The balloon rises and they stare after it."), "the guide, a young woman"),
    (KASIF, ("The guide feeds the jaguar.", "She secretly puts it into the cage."), "puts the jaguar into the cage"),
    ("A surfer, a young woman, wearing a blue wetsuit. A bay. Second character: the father, a man in his 50s, wearing swim shorts. Third character: the seal, a young grey seal. Key object: the surfboard, a yellow surfboard.",
     ("The seal pops up next to her.", "Her father swims towards them, shouting.", "It climbs onto the surfboard and she laughs."), "The seal climbs onto the surfboard"),
    ("A surfer, a young woman, wearing a blue wetsuit. A bay. Second character: the father, a man in his 50s, wearing swim shorts. Third character: the seal, a young grey seal.",
     ("The seal climbs onto the board.", "They ride the last wave together, the father clapping in the shallows."), "the seal, a young grey seal"),
    ("A soldier, a young man, wearing a green uniform. A field. Second character: the enemy, a young man with blond hair, wearing a grey uniform. Third character: the horse, a brown horse.",
     ("The enemy crawls towards the horse.", "He holds its head while the other one cuts the wire."), "He holds the horse's head while the enemy cuts the wire."),
]


@pytest.mark.parametrize("bas, olaylar, beklenen", MACERA)
def test_macera_filminde_zamirle_anilan_sahnededir(bas, olaylar, beklenen):
    """Yunuslu, kaplumbağalı, ayılı, kedili uydurma filmler (1 Ocak): adı geçmeyen kişi ya da hayvan karede yoktu."""
    tarif, *yan = re.split(r" (?=(?:Second|Third) character:)", bas)
    adlar = [re.search(r": the ([\w-]+),", y)[1] for y in yan]
    assert beklenen in cizilir(" ||| ".join(" ".join([tarif, *(y for y, a in zip(yan, adlar) if re.search(rf"\b{a}\b", o)), o]) for o in olaylar)).split(" ||| ")[-1]


FENER = ("A lighthouse keeper, a man in his 60s, wearing a navy sweater. A rocky island. Second character: the girl, a ten-year-old girl, wearing a yellow raincoat. "
         "Third character: the puffin, a small puffin with an orange beak.")
AGAC = ("A boy, eleven years old, wearing an orange T-shirt. A village. Second character: the ranger, a tall woman, wearing a green uniform. Third character: the giraffe, a young giraffe.")
OLTACI = ("A fisherwoman, 35 years old, wearing yellow oilskins. A boat on a grey sea. Second character: the boy, a shipwrecked boy of eight, wearing a torn white shirt.")
POSTACI = ("A postman, a man in his 50s, wearing a blue uniform. A snowy road. Second character: the widow, an old woman, wearing a black shawl.")
NINE = ("A grandmother, 78 years old, wearing a grey dress. A garden. Second character: the granddaughter, a five-year-old girl, wearing a red dress.")
MAHKUM = ("A prisoner, a man in his 30s, wearing a grey uniform. A cell. Second character: the guard, a heavy man with a beard, wearing a black uniform.")
KEMANCI = ("A violin maker, a man in his 50s, wearing a leather apron. A workshop. Second character: the girl, a deaf twelve-year-old girl, wearing a green cardigan. "
           "Third character: the mother, a tired woman in her 30s, wearing a nurse uniform.")

SAMURAY = ("An old samurai, 70 years old, grey topknot, wearing a faded blue kimono. A forest. Second character: the boy, a ten-year-old orphan, wearing ragged brown clothes.")
YAZICI = ("An old pharaoh's scribe, 65 years old, bald, wearing a white linen kilt. A hall. Second character: the girl, a servant girl of nine, wearing a beige dress.")
VIKING = ("A Viking woman in her 30s, blond braids, wearing a grey wool dress. A harbor. Second character: the son, a boy of eight, wearing a brown fur hat. "
          "Third character: the blacksmith, a huge man, wearing a leather apron.")
FIRINCI = ("A medieval baker, a fat man in his 50s, wearing a white apron. A street. Second character: the beggar, an old woman with one tooth, wearing ragged grey clothes. "
           "Third character: the knight, a young man, wearing shining armor.")
KAZICI = ("An archaeologist, a woman in her 20s, wearing a beige shirt. A temple. Second character: the uncle, a man in his 50s, wearing a white linen suit. Third character: the monkey, a small brown monkey.")
CIRAK = ("A plague doctor's apprentice, a boy of fifteen, wearing a black cloak. An alley. Second character: the doctor, a tall figure in a beaked mask, wearing a long black coat. "
         "Third character: the mother, a weak woman in her 30s, wearing a white nightgown.")
TERZI = ("A tailor, a man in his 60s, wearing a black vest. A shop. Second character: the bride, a young woman with red hair, wearing a grey dress. Third character: the soldier, a young man, wearing an olive uniform.")
ARICI = ("A beekeeper, a woman in her 50s, wearing a white suit. A hillside. Second character: the neighbor, a bald man in his 40s, wearing a red shirt. Third character: the bear, a big brown bear.")
DALGIC = ("A diver, a woman in her 20s, wearing a black wetsuit. A reef. Second character: the turtle, a large green sea turtle. Third character: the brother, a man in his 30s, wearing a red wetsuit.")


@pytest.mark.parametrize("film, olaylar, olan, olmayan", [
    (TERZI, ("The bride stands in front of the mirror.", "The bell rings. A soldier stands in the door. She drops the dress and runs to him."), ("bride", "soldier"), ()),
    (TERZI, ("The bride runs to the soldier.", "They dance between the bolts of cloth. He turns the handle and smiles."), ("bride", "soldier"), ()),
    (TERZI, ("The bride stands in front of the mirror.", "The bell rings. A nurse stands in the door. She drops the dress."), (), ("bride",)),
    (ARICI, ("The bear rises on its hind legs.", "The neighbor bursts out of the bushes. She raises her hand. Slowly she rolls the jar towards it.",
             "It licks the jar clean. He sits down and laughs with her."), ("neighbor", "bear"), ()),
    (DALGIC, ("The turtle is caught in a net.", "Her brother holds the shell while she cuts."), ("turtle", "brother"), ()),
    (DALGIC, ("Her brother waves from the boat.", "Her brother holds the shell of a clam."), ("brother",), ("turtle",)),
    # Anılan, sahnenin ilk cümlesinde değil sonrakilerinde
    (FENER, ("The girl kneels, a puffin trembling in her hands. She looks up.", "The sea lies flat. She opens her hands, and it flutters up to the window."), ("girl", "puffin"), ()),
    (FENER, ("The girl kneels, a puffin trembling in her hands.", "He wraps her in his sweater and tucks the bird under his chin."), ("girl", "puffin"), ()),
    (FENER, ("The girl looks at the puffin.", "The sea lies flat. He lifts the lamp. Rain streams down his face."), (), ("girl", "puffin")),
    (FENER, ("The girl looks at the puffin.", "A nurse comes down the steps. She hands him a letter."), (), ("girl", "puffin")),
    (FENER, ("The girl looks at the puffin.", "The gulls circle the tower. They land on the roof."), (), ("girl", "puffin")),
    (AGAC, ("The giraffe's head is stuck in a tree.", "The ranger holds the ladder while he climbs. He saws through the branch above its neck.",
            "It pulls free and bends down to him. Its tongue knocks the cap off her head."), ("ranger", "giraffe"), ()),
    (AGAC, ("The ranger looks up at the tree.", "The giraffe walks ahead and looks back. They follow its tracks to the village."), ("ranger", "giraffe"), ()),
    (KEMANCI, ("The girl presses her cheek against the glass.", "She plays with closed eyes while her mother covers her mouth and cries."), ("girl", "mother"), ()),
    # Tek yan kişili film
    (OLTACI, ("The boy clings to a plank.", "She leans over the edge and grabs his wrist. He coughs up water."), ("boy",), ()),
    (OLTACI, ("The boy clings to a plank.", "The sea is calm. She pulls in the net. Water runs over her boots."), (), ("boy",)),
    (POSTACI, ("The widow waits.", "A small house glows in the dark. He knocks. She opens the door a crack."), ("widow",), ()),
    (POSTACI, ("The widow waits.", "The fire crackles. She pours him tea and reads the letter aloud."), ("widow",), ()),
    (POSTACI, ("The widow waits.", "The wind howls. He reads the letter of a girl. His hands shake."), (), ("widow",)),
    (NINE, ("The granddaughter falls asleep.", "A green tip breaks through. She shakes her grandmother awake. They laugh."), ("granddaughter",), ()),
    (MAHKUM, ("The guard shines a lamp into his face.", "He lifts the blanket. Their eyes meet. He puts it back and leaves."), ("guard",), ()),
    (MAHKUM, ("The guard shines a lamp into his face.", "The crowd waits in the yard. They shout. He covers his ears."), (), ("guard",)),
    # Tarifinde cinsiyet yazmayan kahraman, "the old man" diye anılan kahraman
    (SAMURAY, ("He kneels in front of a stone.", "The boy runs.", "The old man catches him by the collar. He does not shout."), ("boy",), ()),
    (YAZICI, ("He writes with a reed pen.", "The girl stops and looks over his shoulder.", "He turns around. She can read it."), ("girl",), ()),
    (YAZICI, ("He writes with a reed pen.", "The girl stops and looks over his shoulder.", "He turns around. He yawns."), (), ("girl",)),
    # İki yan kişi
    (VIKING, ("The blacksmith winks at the son.", "He sits on the blacksmith's shoulders and points at the sea."), ("son", "blacksmith"), ()),
    (FIRINCI, ("The beggar stares at the bread.", "The knight pushes her aside.", "He gives her the bread and glares at him."), ("beggar", "knight"), ()),
    (KAZICI, ("Her uncle holds the torch. The monkey sits on his hat.", "The floor opens. They slide down a long ramp."), ("uncle", "monkey"), ()),
    (CIRAK, ("The doctor knocks.", "The doctor looks at the mother.", "The doctor takes off his mask and kneels by her bed."), ("doctor", "mother"), ()),
    (KEMANCI, ("The girl presses her cheek against the glass.", "The mother opens the door while he sands the wood."), ("mother",), ("girl",))])
def test_sonraki_cumlelerde_anilan_da_sahnededir(film, olaylar, olan, olmayan):
    tarif, *yan = re.split(r" (?=(?:Second|Third) character:)", film)
    adi = re.compile(r": the ([\w-]+),")
    metin = " ||| ".join(" ".join([tarif, *(y for y in yan if adi.search(y)[1] in re.findall(r"\w+", o)), o, "Medium wide shot, eye-level."]) for o in olaylar)
    son = cizilir(metin).split(" ||| ")[-1]
    assert [a for a in (*olan, *olmayan) if f"character: the {a}," in son] == list(olan)
    assert not olan or son.rindex("character:") < son.index(re.split(r"(?<=[.!?]) ", olaylar[-1])[0][-12:])          # tarif olaydan önce yazılır


@pytest.mark.parametrize("film", [
    KASIF + " He lowers the map and looks it in the eyes. ||| " + KASIF.split(" Second")[0] + " It turns around and disappears, and she lets out her breath.",
    "A woman in her 60s, wearing a green blouse. A kitchen. Key object: the bread, a big round golden loaf of bread. She breaks the bread in half with both hands. ||| "
    "A woman in her 60s, wearing a green blouse. A kitchen. Key object: the bread, a big round golden loaf of bread. She smiles at the bread.",
    "An old man with a beard, wearing a brown cloth. A square. He lies on the warm stone. ||| An old man with a beard, wearing a brown cloth. A square. Second character: the conqueror, a young man, "
    "wearing a red cloak. The conqueror walks toward him.",
    "A man, wearing a brown coat. A yard. Second character: the goat, a white goat. Key object: the silver bell, a small silver bell, bright against the goat's fur. The goat's bell jingles. ||| "
    "A man, wearing a brown coat. A yard. Second character: the goat, a white goat. Key object: the silver bell, a small silver bell, bright against the goat's fur. The goat's neck stretches."])
def test_kurallar_ikinci_geciste_bir_sey_degistirmez(film):
    """Sade tarif (otonom_sadelestir) işlenmiş filmi kurallardan bir daha geçirir: metin orada değişirse sahne hiç sadeleşemez."""
    bir = cizilir(film)
    assert cizilir(bir) == bir


@pytest.mark.parametrize("olaylar, olmayan", [
    (("The guide looks at the jaguar.", "He lifts one bucket and the other one falls."), "the guide"),
    (("The guide looks at the jaguar.", "The birds circle the trees and they stare at the sky."), "the guide"),
    (("The guide looks at the jaguar.", "He opens the map and smiles."), "the jaguar"),
    (("The guide looks at the jaguar.", "They walk home and the guide carries the map."), "the jaguar")])
def test_olmayan_kisi_sahneye_yazilmaz(olaylar, olmayan):
    tarif, *yan = re.split(r" (?=(?:Second|Third) character:)", KASIF)
    son = cizilir(" ||| ".join(" ".join([tarif, *(y for y in yan if re.search(r": the ([\w-]+),", y)[1] in o), o]) for o in olaylar)).split(" ||| ")[-1]
    assert f"character: {olmayan}," not in son


@pytest.mark.parametrize("olaylar, yeni", [
    (("She kneads the dough with her fists.", "She slashes a cross into the dough with a blade.", "She slides it into the stone oven on a long paddle."), "She slides the dough into the stone oven"),
    (("He turns the glowing glass at the end of a long pipe.", "He blows into the pipe and the glass swells.", "He shapes it with wet paper in his bare hand."), "He shapes the glass with wet paper"),
    (("The door is old.", "He finds a silver coin.", "He polishes it on his sleeve."), "He polishes the silver coin on his sleeve"),
    (("The wind howls.", "The rain falls on the roof.", "He likes it."), "He likes it."),
    (("The wind howls.", "He lifts a stone and a shovel.", "He drops it."), "He drops it."),
    (("He opens the old piano.", "A string snaps and cuts his finger.", "He sits down and plays a chord."), "plays a chord on the piano."),
])
def test_onceki_sahnenin_esyasi_adiyla_yazilir(olaylar, yeni):
    """Her kare yalnız kendi metniyle çizilir: ana eşya olmayan hamur, cam ve para "it" diye kalınca sahnede yoktu (uydurma el işi filmleri, 1 Ocak)."""
    bas = "A worker, a man in his 60s, wearing a grey vest and a white shirt. An empty hall."
    assert yeni in cizilir(" ||| ".join(f"{bas if o.startswith(('He', 'The', 'A ')) else bas.replace('a man', 'a woman')} {o}" for o in olaylar)).split(" ||| ")[2]


def test_botun_tabani_ve_civi_cakan_cekic():
    bas = "A cobbler, an old man, wearing a leather apron and a checked shirt. A tiny shop."
    yeni = cizilir(" ||| ".join(f"{bas} Key object: the boots, a pair of worn black boots. {x}" for x in ("He opens the boots.", "He hammers tiny nails into the new sole.", "He brushes them until they shine."))).split(" ||| ")
    assert "into the new sole of the boots." in yeni[1] and "He brushes the boots until" in yeni[2]
    yeni = cizilir(" ||| ".join(f"{bas} Key object: the hammer, a heavy steel hammer. {x}" for x in ("He lifts the hammer.", "He nails down a new tile."))).split(" ||| ")
    assert "nails down a new tile with the hammer." in yeni[1]


def test_onlari_cikaran_ne_cikardigi_yazilir():
    bas = "An old fisherman, in his 70s, wearing a yellow raincoat and rubber boots. A hospital corridor."
    def sahne(*x):
        return cizilir(" ||| ".join(f"{bas} {y} Medium shot, eye-level." for y in x)).split(" ||| ")[-1]
    assert "He takes off his boots and tiptoes" in sahne("The nurse blocks his way and points at his muddy boots.", "He takes them off and tiptoes to the bed.")
    assert "them off" in sahne("He carries two boxes.", "He takes them off and tiptoes to the bed.")


@pytest.mark.parametrize("olay", ["The baker opens the cellar door and lets them in.", "Her brother's baker friend smiles.", "The baker opens the boxes and takes them out."])
def test_ikisini_iceri_alanin_yaninda_ikisi_de_var(olay):
    """"The baker opens the cellar door and lets them in": kardeş karede yoktu."""
    bas = "A girl, eleven years old, wearing a blue school uniform. A bombed street."
    kardes, firinci = "Second character: the brother, a four-year-old boy, wearing a knitted sweater.", "Second character: the baker, an old man with a mustache, wearing a white apron."
    son = cizilir(f"{bas} {kardes} She carries her brother on her back. Medium shot. ||| {bas} {firinci} {olay} Medium shot. ||| {bas} She smiles. Medium shot.").split(" ||| ")[1]
    assert ("the brother, a four-year-old boy" in son) is ("lets them in" in olay)


def test_ilk_sahnede_zamire_uyan_iki_kisiden_cocuk_secilir():
    """"She ties the cloak under his chin" (Viking anne, oğlu ve demirci, uydurma film, 1 Ocak): oğlan karede yoktu, ilk sahnede iki kişi de uyuyorsa hiçbiri yazılmıyordu."""
    tarif, oglan, demirci = re.split(r" (?=(?:Second|Third) character:)", VIKING)
    ilk = cizilir(f"{tarif} She ties the cloak under his chin. He looks at the ship. ||| {tarif} {oglan} {demirci} The blacksmith gives the son a small wooden shield.").split(" ||| ")[0]
    assert "character: the son," in ilk and "blacksmith" not in ilk


@pytest.mark.parametrize("esya, olaylar, beklenen", [
    ("the bucket, a blue plastic bucket", ("His father sharpens a knife on a stone. He nods at the bucket.", "The boy clutches it to his chest and runs along the pier."), "The boy clutches the bucket to his chest"),
    ("the sword, a long sword in a black sheath", ("He lays the sword on the ground.", "He sneaks up and snatches it. He runs."), "snatches the sword."),
    ("the sword, a long sword in a black sheath", ("He lays the sword on the ground.", "He does not shout. He closes the small fingers around the handle."), "around the handle of the sword."),
    ("the shoe, a small red shoe with a torn sole", ("She turns the shoe over in her hands.", "She pulls the old stitches out with pliers.", "The hammer comes down three times.", "She places it in the window."),
     "She places the shoe in the window."),
    ("the knife, a long thin knife", ("He draws the knife over a wet stone.", "A whole tuna lies on the board. He cuts it in one long stroke."), "He cuts it with the knife in one long stroke."),
    # Önce başka bir şey anıldıysa "it" odur
    ("the watch, a silver pocket watch", ("He winds the watch.", "The mouse drags a gear out of a crack and drops it in front of him."), "drops it in front"),
    ("the knife, a long thin knife", ("He sharpens the knife.", "He cuts his finger and wraps it in a cloth."), "wraps it in a cloth"),
    ("the letter, a yellow letter", ("He reads the letter.", "Smoke fills the room. He waves it away."), "waves it away")])
def test_adi_gecmeyen_ana_esya_sonraki_cumlede_de_bulunur(esya, olaylar, beklenen):
    """Kovalı çocuk, kunduracı ve suşi ustası (uydurma filmler, 1 Ocak): eşya sahnede yalnız "it" ya da parçasıyla anılınca çizilmiyordu, vitrine ayakkabı yerine çekiç konuyordu."""
    bas = f"A {'woman' if olaylar[0].startswith('She') else 'man'} in {'her' if olaylar[0].startswith('She') else 'his'} 50s, wearing a grey shirt. A harbor."
    ad = esya.split(",")[0].split()[-1]
    son = cizilir(" ||| ".join(f"{bas} {f'Key object: {esya}. ' if ad in o else ''}{o} Medium wide shot, eye-level." for o in olaylar)).split(" ||| ")[-1]
    assert beklenen in son and (("Key object:" in son) is (f"the {ad}" in beklenen))


def test_hayvanin_elinden_alinan_esya_hayvanin_kendisi_degildir():
    tarif, dayi, maymun = re.split(r" (?=(?:Second|Third) character:)", KAZICI)
    son = cizilir(f"{tarif} {dayi} {maymun} The monkey grabs a jewel and the uncle screams. ||| {tarif} She takes it out of its paws and puts it back on the altar.").split(" ||| ")[-1]
    assert "She takes the jewel out of the monkey's paws and puts it back on the altar." in son


def test_kesme_tahtasindaki_balik_yere_yatirilmaz_pedal_cevirenin_bisikleti_yazilir():
    asci = "A sushi chef, a man in his 50s, wearing a white jacket. A small counter."
    assert "flat on the ground" not in cizilir(f"{asci} A whole tuna lies on the board. ||| {asci} He bows.")
    surucu = "A delivery rider, a woman in her 20s, wearing a yellow raincoat. A rainy city."
    assert "She pedals her bicycle against the wind." in cizilir(f"{surucu} She pedals against the wind. ||| {surucu} She climbs the stairs.")
    assert "pedals her bicycle" not in cizilir(f"{surucu} She pedals against the wind. ||| {surucu} She locks the bike.")


def test_inci_avcisi_yalinayaktir():
    avci = "A pearl diver, a boy of fourteen, wearing white shorts. A turquoise bay with one wooden boat."
    assert "barefoot, wearing white shorts" in cizilir(f"{avci} He takes a deep breath and jumps. ||| {avci} He gasps.")


def _kisiler(sahne: str) -> list[str]:
    return re.findall(r"character: the ([\w-]+(?: [\w-]+)?),", sahne)


def test_iki_kisi_sozu_ve_adi_sonra_gecen_kisi():
    """"The two fighters walk out", "He holds the blade at his throat. The emperor lowers his thumb" (1 Ocak): rakip karede yoktu, kılıç imparatorun boğazındaydı."""
    bas = "A Roman gladiator, a man in his 30s, wearing a leather skirt and sandals. A huge sandy arena."
    rakip, kral = "Second character: the opponent, a tall man, wearing a bronze helmet.", "Second character: the emperor, a pale old man, wearing a purple toga."
    film = f"{bas} {rakip} The opponent swings his net. ||| {bas} {kral} He holds the blade at his throat. The emperor lowers his thumb. ||| {bas} {kral} The two fighters walk out side by side. The emperor stands up."
    _, iki, uc = cizilir(film).split(" ||| ")
    assert _kisiler(iki) == _kisiler(uc) == ["opponent", "emperor"] and "He holds the blade at the opponent's throat." in iki
    hoca = "A dance teacher, a woman in her 70s, wearing a black dress. A hall."
    ogrenci, calan = "Second character: the student, a boy of sixteen, wearing a white shirt.", "Second character: the pianist, a fat man, wearing a brown suit."
    film = f"{hoca} {ogrenci} The student falls. ||| {hoca} {calan} He jumps. The pianist forgets to play. ||| {hoca} He pulls her into the light."
    _, iki, uc = cizilir(film).split(" ||| ")
    assert sorted(_kisiler(iki)) == ["pianist", "student"] and "The student jumps." in iki and _kisiler(uc) == ["student"]          # zıplayan, önceki sahnede düşen öğrencidir; adıyla yazılır


def test_agacin_altinda_bekleyen_ve_saldiran_hayvan_sahnededir():
    bas = "A park ranger, a man in his 40s, wearing a khaki uniform. A savanna with one big tree."
    gergedan, avci = "Second character: the rhino, a young grey rhino.", "Second character: the poacher, a thin man in his 20s, wearing a green jacket."
    film = (f"{bas} {gergedan} The rhino drinks. ||| {bas} {avci} The poacher raises his rifle. ||| {bas} It charges at the two men. They climb up the same tree. ||| "
            f"{bas} {gergedan} They sit on the branch until dark. The rhino sleeps below.")
    son = cizilir(film).split(" ||| ")
    assert _kisiler(son[2]) == _kisiler(son[3]) == ["rhino", "poacher"] and "The rhino charges at the two men." in son[2]
    assert "The rhino sleeps on the ground right under the branch." in son[3] and "plain brown leather boots" in son[0]
    assert "The boy waits below." in cizilir(f"{bas} A kitchen. The boy waits below.")


def test_ikisine_birden_sarilan_omza_alinan_ve_ayrica_anilan_hayvan():
    bas = "A sled driver, a woman in her 30s, wearing a red parka. A frozen river."
    oglan, kopek = "Second character: the boy, a boy of nine, wearing a blue snowsuit.", "Third character: the dog, a white husky."
    film = f"{bas} {oglan} {kopek} The boy climbs onto the sled behind the dog. ||| {bas} He opens his eyes and laughs. She hugs them both."
    assert _kisiler(cizilir(film).split(" ||| ")[-1]) == ["boy", "dog"]
    arici = "A beekeeper, a man in his 40s, wearing a white suit. A meadow."
    kiz, ayi = "Second character: the daughter, a girl of six, wearing a yellow dress.", "Second character: the bear, a brown bear cub."
    film = f"{arici} {kiz} The daughter points at the bushes. ||| {arici} {ayi} The bear sits in the meadow. ||| {arici} They eat bread on the porch. It licks its paws under the table."
    assert _kisiler(cizilir(film).split(" ||| ")[-1]) == ["daughter", "bear"]
    kemanci = "A violinist, a young woman, wearing a dark red dress. An old opera house."
    asker, cocuk = "Second character: the soldier, a young man, wearing a grey uniform.", "Third character: the girl, a girl of seven, wearing a brown coat."
    film = f"{kemanci} {asker} {cocuk} The girl sits down beside the soldier. ||| {kemanci} She claps, and he lifts her onto his shoulders."
    son = cizilir(film).split(" ||| ")[-1]
    assert _kisiler(son) == ["soldier", "girl"] and "the soldier lifts the girl onto his shoulders" in son
    bekci = "Second character: the guard, a tall man, wearing chainmail and a helmet."
    oglu = "A baker's son, eleven years old, flour in his hair, wearing a patched tunic and wooden clogs. A walled town."
    assert "puts it on the boy's head" in cizilir(f"{oglu} {bekci} The guard takes off his helmet and puts it on his head.")


def test_adi_gecmeyen_besik_takim_elbise_ve_korna():
    usta = "A carpenter, a man in his 50s, wearing a plaid shirt and trousers. A small workshop."
    besik = "Key object: the crib, a small white wooden crib."
    son = cizilir(f"{usta} {besik} He fits the last bar into the crib. It rocks without a sound. ||| {usta} He sits beside it in the dark. ||| {usta} A tiny hand grips his finger through the bars.").split(" ||| ")
    assert f"{besik} He sits beside the crib in the dark." in son[1] and "through the bars of the crib." in son[2]
    terzi, takim = "A tailor, a small man in his 60s, wearing a grey vest over a white shirt. A narrow shop.", "Key object: the suit, a dark green velvet suit."
    son = cizilir(f"{terzi} {takim} He pins a sleeve of the suit. ||| {terzi} He brushes a thread from the shoulder. He buttons it up. ||| {terzi} He puts it on and bows.").split(" ||| ")
    assert "He buttons the suit up." in son[1] and f"{takim} He puts the suit on and bows." in son[2]
    oglan, boynuz = "A shepherd boy, ten years old, wearing a vest. A green mountain.", "Key object: the horn, a curved ram's horn."
    nine = "Second character: the grandmother, a tiny old woman, wearing a grey dress."
    son = cizilir(f"{oglan} {boynuz} He blows into the horn. A sheep stares at him. ||| {oglan} {nine} The grandmother takes it from him. ||| {oglan} She calls his name.").split(" ||| ")
    assert f"{boynuz} The grandmother takes the horn from him." in son[1] and _kisiler(son[2]) == ["grandmother"]


def test_iki_sahne_once_gorulen_hayvan_ve_arkadas():
    """"Fog hides the cliffs. It flies ahead. They row after the sound of its voice" (1 Ocak): kuzgun da kürek çeken kardeş de karede yoktu."""
    bas = "A Viking girl, thirteen years old, wearing a grey wool dress. A steep fjord."
    kuzgun, kardes = "Second character: the raven, a black raven.", "Second character: the brother, a boy of eight, wearing a brown tunic."
    film = (f"{bas} {kuzgun} The raven lands on the mast. ||| {bas} {kardes} The brother leans over the rail. Her own braid touches the water. ||| "
            f"{bas} Fog hides the cliffs. It flies ahead. They row after the sound of its voice. ||| {bas} They jump into the water.")
    son = cizilir(film).split(" ||| ")
    assert _kisiler(son[2]) == ["raven", "brother"] and "The raven flies ahead." in son[2] and _kisiler(son[3]) == ["brother"]
    kasif = "A polar explorer, a man in his 40s, wearing a thick orange parka. A white plain."
    dost, ayi = "Second character: the friend, a man in his 40s, wearing a blue parka.", "Second character: the polar bear, a huge polar bear."
    film = f"{kasif} {dost} The friend pulls the sled. ||| {kasif} The tent glows in the dark. ||| {kasif} {ayi} The polar bear stands in the morning light and looks at them."
    assert _kisiler(cizilir(film).split(" ||| ")[-1]) == ["friend", "polar bear"]
    sihirbaz = "A street magician, a young man, wearing a black tailcoat. A square."
    kiz, tavsan = "Second character: the girl, a girl of five, wearing a green coat.", "Third character: the rabbit, a white rabbit."
    film = f"{sihirbaz} {kiz} {tavsan} The girl laughs and the rabbit looks out. Her eyes grow round. ||| {sihirbaz} She walks home with it in her arms."
    son = cizilir(film).split(" ||| ")[-1]
    assert _kisiler(son) == ["girl", "rabbit"] and "She walks home with the rabbit in her arms." in son


def test_surulen_arac_ve_cildin_yapraklari():
    pilot, ucak = "A pilot, a woman in her 30s, wearing a leather jacket. A small airfield in the desert.", "Key object: the plane, an old yellow biplane."
    son = cizilir(f"{pilot} {ucak} She kicks the wheel of the plane. ||| {pilot} The propeller blurs. ||| {pilot} She loops over the dunes.").split(" ||| ")
    assert "The propeller of the plane blurs." in son[1] and f"{ucak} She loops over the dunes in the plane." in son[2]
    surucu, araba = "A driver, a man in his 30s, wearing a red racing suit. A race track.", "Key object: the car, a low blue race car."
    son = cizilir(f"{surucu} {araba} He climbs into the car. ||| {surucu} He brakes hard and grins. ||| {surucu} He rides away on a horse.").split(" ||| ")
    assert "He brakes hard in the car and grins." in son[1] and "car" not in son[2].split("track.")[1]
    ciltci, kitap = "A bookbinder, a woman in her 50s, wearing a brown apron over a white blouse. A quiet workshop.", "Key object: the book, a thick book with a torn red cover."
    son = cizilir(f"{ciltci} {kitap} She lifts the cover of the book. ||| {ciltci} She presses gold letters into the new spine. She blows the dust away. ||| "
                  f"{ciltci} A boy reaches across the counter. She lays it in his hands.").split(" ||| ")
    assert "into the new spine of the book." in son[1] and "She lays the book in his hands." in son[2]


def test_bale_hocasi_ve_uyuyan_bekci_ayakkabilidir():
    son = cizilir("A ballet teacher, a woman in her 70s, wearing a black dress. A hall. Second character: the student, a boy of sixteen, wearing a white t-shirt and grey leggings. The student falls.")
    assert "wearing plain black leather shoes, a black dress" in son and "wearing soft white ballet slippers, a white t-shirt" in son
    assert "barefoot" not in son
    bekci = "A guard, a tall man, wearing a grey shirt and black trousers."
    assert "leather" in cizilir(f"{bekci} A gate. He sleeps with his mouth open.")
    assert "leather" not in cizilir(f"{bekci} A bedroom. He sleeps with his mouth open.")


def test_iki_sahnede_yatan_ikinci_gecise_dayanir_guguklu_saat_torunu_dusurmez():
    """"He still lies on the stone" iki sahnede aynen geçince dünya cümlesi sanılıyor, ikinci geçişte (sahne sadeleştirilirken) bir kez daha yazılıyordu (1 Ocak)."""
    bas = "An old man with a beard, wearing a brown cloth. A square."
    bir = cizilir(f"{bas} He lies on the warm stone. ||| {bas} The crowd looks at him. ||| {bas} The sun sets on him.")
    assert bir.count("He still lies on the warm stone.") == 2 and cizilir(bir) == bir
    usta = "A watchmaker, an old man, wearing a black vest. A workshop."
    torun, saat = "Second character: the grandson, a boy of nine, wearing a grey sweater.", "Key object: the clock, an old wooden cuckoo clock."
    son = cizilir(f"{usta} {torun} {saat} The grandson hands him the clock. ||| {usta} The cuckoo jumps out and they both laugh.").split(" ||| ")[-1]
    assert "character: the grandson," in son and "The little carving of the clock jumps out" in son


_ADAM, _KADIN = "A {}, a man in his 50s, wearing a brown wool coat. A wide hall.", "A {}, a woman in her 40s, wearing a dark blue dress. A wide hall."


@pytest.mark.parametrize("bas, yanlar, sahneler, kisiler, soz", [
    # hayvan yalnız uzvuyla, üstünde durduğu yerle ya da işiyle anılıyor (54-59. tur uydurma filmler, 1 Ocak)
    (_ADAM.format("fisherman"), ["the boy, a boy of nine, wearing a yellow raincoat.", "the dog, a large brown dog."],
     ["12 The boy holds the dog.", "1 The boy grabs its fur with both hands. He pulls them in."], ["boy", "dog"], ""),
    (_ADAM.format("shepherd"), ["the lamb, a white lamb.", "the grandfather, a man in his 70s, wearing a felt cloak."],
     ["1 The lamb bleats.", "2 The grandfather holds him by the ankles. His fingers close around one thin leg."], ["lamb", "grandfather"], "close around the lamb's thin leg."),
    (_ADAM.format("prince"), ["the turtle, a small green turtle.", "the gardener, an old man, wearing a straw hat."],
     ["1 The turtle carries a leaf.", "2 The gardener stops his rake. He stands in the mud, and it sits on his palm."], ["turtle", "gardener"], "the turtle sits on his palm"),
    (_ADAM.format("lumberjack"), ["the squirrel, a red squirrel."], ["1 The squirrel folds its paws.", "0 He walks to the next tree. It is already there."], ["squirrel"], ""),
    (_ADAM.format("lumberjack"), ["the squirrel, a red squirrel."], ["1 The squirrel folds its paws.", "0 He tries a third tree and it throws a cone at him."], ["squirrel"], "and the squirrel throws a cone"),
    (_ADAM.format("guard"), ["the sparrow, a brown sparrow."], ["1 The sparrow chirps.", "0 He finds it on the stones with a hanging wing."], ["sparrow"], "He finds the sparrow on the stones"),
    # bırakılan, araya oturulan, "the guard" diye anılanın karşısındaki, ikisi birden
    (_KADIN.format("queen"), ["the guard, a tall man, wearing a steel breastplate.", "the boy, a thin boy of eleven, wearing an apron."],
     ["12 The boy drops the tray. The guard takes him by the collar.", "1 She raises one finger. He lets go."], ["guard", "boy"], ""),
    (_KADIN.format("queen"), ["the guard, a tall man, wearing a steel breastplate.", "the boy, a thin boy of eleven, wearing an apron."],
     ["12 The boy looks at the guard.", "1 She breaks the bread. He looks at the guard first. The guard looks up."], ["guard", "boy"], ""),
    (_KADIN.format("queen"), ["the guard, a tall man, wearing a steel breastplate.", "the boy, a thin boy of eleven, wearing an apron."],
     ["12 The boy looks at the guard.", "0 She sits on the kitchen floor between them."], ["guard", "boy"], ""),
    (_KADIN.format("nurse"), ["the soldier, a young man, wearing a khaki uniform.", "the captain, a man in his 50s, wearing a dark coat."],
     ["12 The soldier salutes the captain.", "2 The bandage falls. The captain salutes them both from the door."], ["soldier", "captain"], ""),
    (_ADAM.format("sailor"), ["the boy, a boy of seven, wearing red boots.", "the sister, a girl of fourteen, wearing a denim jacket."],
     ["1 The boy points at his arm.", "2 The sister stands at the door. Neither of them looks up."], ["boy", "sister"], ""),
    (_ADAM.format("slave"), ["the lion, an old lion.", "the keeper, a broad man, wearing a leather vest."],
     ["1 The lion lowers its head.", "2 They walk out through the gate. The keeper steps aside."], ["lion", "keeper"], ""),
    # sahnedeki yabancı karşı cinsten ya da kalabalık: zamir yine yan kişinindir
    (_ADAM.format("ferryman"), ["the bride, a young woman, wearing a red dress."], ["1 The bride steps into the boat.", "0 The groom waits on the other bank. She jumps before the boat stops."], ["bride"], ""),
    (_KADIN.format("sculptor"), ["the model, a young man, wearing a white shirt."], ["1 She touches the model.", "0 Visitors walk around it. He stands in the last row."], ["model"], ""),
    (_ADAM.format("driver"), ["the bride, a young woman, wearing a red dress."], ["1 The bride laughs.", "0 A nurse comes in. She hands him a letter."], [], ""),
    # yalnız birinde olan özellik, kahramanın adıyla anıldığı sahne, tıraş olan müşteri
    (_ADAM.format("pianist"), ["the soldier, a young soldier with a bandaged head, wearing a brown uniform."],
     ["1 The soldier lowers his rifle.", "0 People come out of the ruins. Snow falls on his bandage."], ["soldier"], ""),
    (_ADAM.format("guard"), ["the prisoner, an old man, wearing a striped shirt."], ["1 The prisoner smiles. The guard watches.", "0 He stands with his open hand. The guard takes off his cap."], ["prisoner"], ""),
    (_ADAM.format("barber"), ["the giant, a huge man, wearing a checkered shirt."], ["1 The giant sits down.", "0 Foam covers everything but his eyes. It is quiet."], ["giant"], ""),
    (_ADAM.format("barber"), ["the giant, a huge man, wearing a checkered shirt."], ["1 The giant sits down.", "0 The door opens. He lifts the barber off the ground."], ["giant"], ""),
    # "it" diye anılan bebek
    (_ADAM.format("driver"), ["the mother, a woman in her 20s, wearing a green coat.", "the baby, a baby in a yellow snowsuit."],
     ["12 The mother hands him the baby.", "0 He gives it back to her at the door. It holds on to his finger."], ["mother", "baby"], "The baby holds on to his finger."),
    # bakışan iki kişi sahnededir: arkadaki kadın eklenmez
    (_ADAM.format("driver"), ["the woman, a woman in her 20s, wearing a yellow raincoat.", "the policeman, a young policeman, wearing a uniform."],
     ["1 The woman grips the seat.", "2 The policeman holds a cup.", "0 The two men sit on plastic chairs. They look at each other."], ["policeman"], ""),
    # kahramanı hayvan ya da robot olan film
    ("A robot, a small round robot with a copper body. A greenhouse.", ["the girl, a girl of seven, wearing a green sweater."],
     ["1 The girl waves. It hides behind the pot.", "0 She wipes the glass with her sleeve. It copies her."], ["girl"], ""),
    ("A monkey, a small brown monkey. A spice market.", ["the merchant, a fat man, wearing a purple robe.", "the thief, a boy of eleven, wearing a green shirt."],
     ["1 It watches the merchant.", "2 The thief jumps.", "2 He grabs him by the ear. The thief cries."], ["merchant", "thief"], ""),
    ("A monkey, a small brown monkey. A spice market.", ["the merchant, a fat man, wearing a purple robe.", "the thief, a boy of eleven, wearing a green shirt."],
     ["1 It watches the merchant.", "2 The thief jumps.", "0 It puts the coin into his hand."], ["thief"], ""),
    # 60-63. tur: "they" insansız filmde önceki sahnedekilerdir; "he" diye ağlayan bebektir; kapıdaki baba yatanlardan değildir
    ("A cat, a fat black cat. A tower full of books.", ["the wizard, an old man, wearing a dark blue robe.", "the apprentice, a boy of twelve, wearing a brown tunic."],
     ["12 The wizard points at the apprentice.", "0 They mop the floor together until midnight. It sits on the windowsill."], ["wizard", "apprentice"], ""),
    ("A beaver, a young brown beaver. A quiet river.", ["the otter, a slim dark otter."], ["1 The otter dives after him.", "0 A small lake shines where the river was. They sit on the dam side by side."], ["otter"], ""),
    ("A robot, a tall white robot with a screen for a face. A nursery.", ["the baby, a chubby baby with one curl, wearing a yellow romper.", "the father, a man in his 30s, wearing grey pajamas."],
     ["1 The baby cries in the crib. It tilts its head.", "2 The father opens the door.", "1 The baby laughs.", "0 It juggles three rattles. He stops and stares."], ["baby"], ""),
    ("A robot, a tall white robot with a screen for a face. A nursery.", ["the baby, a chubby baby with one curl, wearing a yellow romper.", "the father, a man in his 30s, wearing grey pajamas."],
     ["1 The baby laughs. It waves.", "2 The father opens the door with a bottle in his hand. They both lie on the carpet."], ["baby", "father"], ""),
    ("A robot, a tall white robot with a screen for a face. A nursery.", ["the baby, a chubby baby with one curl, wearing a yellow romper.", "the father, a man in his 30s, wearing grey pajamas."],
     ["1 The baby laughs. It waves.", "2 The father opens the door.", "0 He sits down on the floor and leans against it. It covers them with a blanket."], ["baby", "father"], ""),
    # kuş, buzağı, deve: dalıp konan, kalbi dinlenen, karnının arkasına sığınılan, eyeri olan
    (_ADAM.format("falconer"), ["the apprentice, a girl of sixteen, wearing a red felt vest.", "the falcon, a grey falcon."],
     ["12 The falcon stares at the apprentice.", "1 It drops like a stone and lands on her fist. The apprentice laughs."], ["apprentice", "falcon"], "The falcon drops like a stone"),
    (_KADIN.format("climber"), ["the partner, a man in his 30s, wearing a blue jacket.", "the eagle, a golden eagle."],
     ["12 The eagle sweeps past the partner.", "1 The partner finds the ice.", "0 They reach the top at sunset. It circles below them. He pours her a cup."], ["partner", "eagle"], "The eagle circles below them."),
    (_KADIN.format("doctor"), ["the farmer, a man in his 50s, wearing a green coat.", "the calf, a small brown calf."],
     ["12 The farmer carries the calf.", "1 She listens to its heart with the stethoscope. The farmer bites his nails."], ["farmer", "calf"], "the calf's heart"),
    (_KADIN.format("doctor"), ["the farmer, a man in his 50s, wearing a green coat.", "the calf, a small brown calf."],
     ["12 The farmer carries the calf.", "1 The farmer waves.", "0 The sun comes out over the roofs. It stands up on its thin legs. They laugh."], ["farmer", "calf"], "The calf stands up"),
    (_ADAM.format("nomad"), ["the camel, a tall brown camel with a red saddle.", "the merchant, a fat man, wearing a purple robe."],
     ["12 The merchant feeds the camel.", "2 The merchant gets down from the saddle."], ["camel", "merchant"], "the camel's saddle"),
    (_KADIN.format("chimney sweep"), ["the kitten, a grey kitten.", "the old lady, a woman in her 80s, wearing a lilac robe."],
     ["1 The kitten sneezes.", "2 She climbs down the ladder with it inside her hat. The old lady waits."], ["kitten", "old lady"], "with the kitten inside her hat"),
    (_KADIN.format("astronaut"), ["the robot, a round yellow robot."], ["1 The robot waves.", "0 She puts on her helmet. It opens the hatch for her."], ["robot"], "The robot opens the hatch"),
    # "They" öteki koşucudur; arkasına saklanılan baba; kucağına bırakılan asker; cinsiyeti tamlayan söylemez; "the fat man"; dövmeci
    (_ADAM.format("runner"), ["the young runner, a woman in her 20s, wearing a pink shirt.", "the child, a boy of eight, wearing a yellow raincoat."],
     ["12 They walk arm in arm. The young runner laughs. The child claps.", "2 The child holds up his scarf between two poles. They run through it together."], ["young runner", "child"], ""),
    (_KADIN.format("painter"), ["the father, a thin man, wearing a brown cardigan.", "the landlord, a fat man, wearing a black fur coat."],
     ["1 The father carves a nose.", "2 The landlord kicks the door open. He empties his pockets. She hides behind his back."], ["father", "landlord"], ""),
    (_KADIN.format("painter"), ["the father, a thin man, wearing a brown cardigan.", "the landlord, a fat man, wearing a black fur coat."],
     ["1 The father carves a nose.", "2 The landlord shouts.", "0 The fat man stops with one foot in the air."], ["landlord"], ""),
    (_ADAM.format("bread seller"), ["the soldier, a young man on crutches, wearing a green uniform.", "the baker, a woman in her 60s, wearing a white apron."],
     ["12 The soldier looks at the baker.", "1 The soldier sits on the steps.", "0 He puts one ring in his lap and runs off. She sees it from the corner."], ["soldier", "baker"], "in the soldier's lap"),
    ("An old fisherman's widow, 70 years old, a black headscarf, wearing a black wool dress. A small harbor.", ["the boy, a boy of eight, wearing a brown jacket.", "the captain, a tall man, wearing a navy coat."],
     ["12 The captain looks at the boy. She stops knotting.", "0 He takes the cap and puts it on his head. She turns away."], ["boy"], ""),
    ("An old farmer, 75 years old, bent back, wearing a faded blue shirt. A dry field.", ["the granddaughter, a girl of seven, wearing a white dress.", "the donkey, a grey donkey."],
     ["12 The donkey pulls the plow. He wipes his neck. The granddaughter waits.", "0 He gives the last cup to the animal. She looks at the empty jug."], ["granddaughter", "donkey"], ""),
    (_KADIN.format("tattoo artist"), ["the sailor, a man in his 80s, wearing a striped shirt."], ["1 The sailor rolls up his sleeve.", "0 She wipes the skin with a cloth."], ["sailor"], "the sailor's skin"),
    (_ADAM.format("ferryman"), ["the bride, a young woman with freckles, wearing a white wedding dress.", "the goose, a loud white goose."],
     ["12 The bride runs down the bank. The goose hisses.", "1 The bride takes off her veil.", "2 The wedding guests stand on the other bank. They row the last meters with one oar. The goose arrives first."], ["bride", "goose"], ""),
    (_ADAM.format("old tailor"), ["the groom, a nervous young man with big ears, wearing a white shirt.", "the grandmother, a tiny old woman, wearing a black coat."],
     ["12 The groom stands on the stool. The grandmother shakes her head.", "12 The grandmother looks at the groom.", "0 He turns in front of the mirror. It fits. She reaches up and pinches his cheek, and the tailor wipes his glasses."],
     ["groom", "grandmother"], ""),
    (_ADAM.format("sand sculptor"), ["the boy, a boy of five, wearing red swimming trunks.", "the dog, a wet black dog."],
     ["12 The boy squats. The dog shakes itself.", "12 The boy digs a trench and the dog digs too.", "0 The sea takes one tower after the other. They sit side by side in the wet sand."], ["boy", "dog"], ""),
    ("A mother bear, a huge brown bear with a pale muzzle. A mountain forest.", ["the cub, a small brown cub.", "the forester, a woman in her 30s, wearing a green jacket."],
     ["1 The cub puts its head into the jar.", "2 The forester climbs down. She holds a stone in her hand.", "0 The glass cracks. It shakes its head and runs to its mother. The bear looks at her for a long time and then turns around."],
     ["cub", "forester"], ""),
    ("A clockwork soldier, a small tin soldier with a key in its back. A child's bedroom.", ["the ballerina, a porcelain ballerina in a pink skirt.", "the spider, a big black spider."],
     ["12 The ballerina stands on one leg. The spider lowers itself on a thread.", "1 It wraps her foot in silk. The ballerina cannot turn."], ["ballerina", "spider"], "The spider wraps her foot in silk."),
    ("A lighthouse keeper's daughter, a girl of eight with two braids, wearing a yellow raincoat. A rocky island.", ["the father, a tall man, wearing a blue sweater.", "the seal, a grey seal pup."],
     ["1 The father climbs the stairs.", "2 The seal lies between the stones with a rope around its neck. She calls up to him.", "0 He kneels and cuts it with his knife. It does not move. She rubs its back with her sleeve."],
     ["father", "seal"], "He kneels and cuts the rope with his knife. The seal does not move."),
    (_ADAM.format("beekeeper"), ["the granddaughter, a girl of six with two braids, wearing a yellow dress.", "the bear, a young brown bear."],
     ["1 The granddaughter covers her ears.", "12 The bear comes out of the bushes. The granddaughter grabs his sleeve.", "2 The bear licks the grass. They watch from behind the shed."], ["granddaughter", "bear"], ""),
    (_KADIN.format("surgeon"), ["the nurse, a young man with round glasses, wearing blue scrubs.", "the boy, a boy of seven, wearing a hospital gown."],
     ["12 The boy lies on the table. The nurse pushes the lamp aside.", "1 He counts backwards from ten. The nurse takes the mask out of his hands."], ["nurse", "boy"], ""),
    (_ADAM.format("sign painter"), ["the baker, a round woman in her 50s, wearing a white apron.", "the cat, a fat orange cat."],
     ["2 The cat sits on the lowest step. He asks it politely to move. It closes its eyes.", "1 He climbs over it with the bucket in his hand. The baker comes out with a plate."], ["cat", "baker"], "He climbs over the cat with the bucket"),
    (_ADAM.format("mountain guide"), ["the client, a thin man in his 60s, wearing a blue jacket.", "the raven, a large black raven."],
     ["12 The guide checks the client's harness. The raven watches from a rock.", "2 The snow breaks away under him. The guide throws himself on the other side of the ridge. The raven flies up."], ["client", "raven"], ""),
    (_KADIN.format("shepherd"), ["the brother, a boy of twelve, wearing a grey vest.", "the wolf, a grey wolf with a torn ear."],
     ["12 The brother counts the sheep. The wolf stands on the ridge. It turns around.", "2 In the evening they sit by the fire. Somewhere far away the wolf howls back."], ["brother"], ""),
    (_ADAM.format("diver"), ["the captain, a woman in her 60s, wearing a white shirt.", "the turtle, a large green sea turtle."],
     ["1 The captain starts the stopwatch.", "2 A turtle hangs in an old net. It paddles with one flipper.", "0 He cuts one rope after the other. His air is running out."], ["turtle"], ""),
    (_ADAM.format("diver"), ["the captain, a woman in her 60s, wearing a white shirt.", "the turtle, a large green sea turtle."],
     ["2 The turtle hangs in an old net.", "1 The captain grabs him by the arm. Behind him it breathes in, looks at both of them and dives."], ["turtle", "captain"], "Behind him the turtle breathes in"),
    ("A chess champion, a girl of eleven, wearing a grey dress. A big hall.", ["the opponent, a man in his 50s with a bow tie, wearing a black suit.", "the grandfather, an old man with a cane, wearing a brown sweater."],
     ["12 The opponent rubs his chin. The grandfather stands behind the rope.", "0 He moves his queen. She does not look at the board, she looks at him."], ["opponent"], ""),
    ("A snowman, a tall snowman with a carrot nose. A small garden in winter.", ["the girl, a girl of five, wearing a blue snowsuit.", "the rabbit, a hungry brown rabbit."],
     ["1 The girl kisses his cold cheek.", "2 The rabbit comes through the fence. It looks up at his nose.", "0 He bends down and lets it eat. The carrot crunches."], ["rabbit"], "He bends down and lets the rabbit eat."),
    (_ADAM.format("wildlife photographer"), ["the ranger, a tall woman with short hair, wearing a green uniform.", "the elephant, a huge old elephant."],
     ["12 The ranger points. The elephant stands behind them.", "0 It puts it down in the grass and walks away. She laughs.", "0 In the tent they look at the last picture."],
     ["ranger"], "The elephant puts it down in the grass and walks away."),
    (_ADAM.format("storm chaser"), ["the daughter, a girl of seventeen, wearing a grey hoodie.", "the dog, a small black dog."],
     ["12 The dog barks at the daughter.", "1 The daughter runs.", "0 Silence. She films it, then she lowers the camera and hugs him."], ["daughter"], ""),
    ("A lion tamer's son, nine years old, wearing a gold vest. A circus tent.", ["the lion, an old lion.", "the lion tamer, a man in his 50s, wearing a red tailcoat."],
     ["12 The lion tamer feeds the lion.", "0 He stamps on his hat. The boy looks through a gap in the curtain."], ["lion tamer"], ""),
])
def test_son_sahnede_kim_var(bas, yanlar, sahneler, kisiler, soz):
    """Adı geçmeden olayda bulunan kişi ve hayvan karede yazılır; sahnenin başındaki rakamlar orada adı geçen yan kişilerdir."""
    film = []
    for s in sahneler:
        sira, olay = s.split(" ", 1)
        tarifler = [yanlar[int(x) - 1] for x in sira if x != "0"]
        film.append(" ".join([bas, *(f"{a} character: {t}" for a, t in zip(("Second", "Third"), tarifler)), olay]))
    son = cizilir(" ||| ".join(film))
    assert _kisiler(son.split(" ||| ")[-1]) == kisiler and soz in son and cizilir(son) == son


def test_biri_ve_otekisi_adiyla_yazilir():
    bas = "A juggler, a woman in her 20s, wearing a yellow vest. A big circus tent."
    fok = "Second character: the seal, a shiny black seal."
    son = cizilir(f"{bas} She drops all five balls at once. ||| {bas} {fok} The seal catches one on its nose. She throws it another. It catches that one too.").split(" ||| ")[-1]
    assert "The seal catches one ball on its nose. She throws it another ball. It catches that one too." in son
    balikci, kiz = "A fisherman, a man in his 70s, wearing a blue shirt. A harbor.", "Second character: the granddaughter, a girl of six, wearing a red dress."
    pelikan = "Second character: the pelican, a white pelican."
    son = cizilir(f"{balikci} {pelikan} The pelican steals a fish from his basket. He shakes his fist. ||| {balikci} {kiz} The granddaughter holds out another one by the tail. She hides it behind her back.").split(" ||| ")[-1]
    assert "holds out another fish by the tail. She hides it behind her back." in son
    terzi = "A tailor, a woman in her 30s, wearing a dark red dress. An attic room."
    son = cizilir(f"{terzi} She threads the needle. ||| {terzi} Gold buttons lie in a row on the table. She picks one and holds it against the cloth.").split(" ||| ")[-1]
    assert "She picks one button and holds it" in son
    assert "one by one" in cizilir(f"{terzi} She drops all five balls. ||| {terzi} She picks them up one by one.")


def test_ayni_sahnede_hem_bekleyip_hem_giden_hayvan():
    bas, keci = "A mountain guide, a woman in her 40s, wearing a red jacket. A snowy pass.", "Second character: the goat, a white goat."
    son = cizilir(f"{bas} {keci} The goat waits at every bend. At the last one it is gone. ||| {bas} She looks around.")
    assert "gone" not in son and "The goat waits at every bend." in son
    assert "The goat is gone." in cizilir(f"{bas} {keci} The goat is gone. ||| {bas} She looks around.")


def test_parcasiyla_ve_isiyle_anilan_ana_esya():
    usta = "A watch repairer, a man in his 70s, wearing a grey waistcoat. A tiny shop."
    saat = "Key object: the watch, a round silver pocket watch."
    son = cizilir(f"{usta} {saat} He opens the watch. ||| {usta} His tweezers lift a wheel. ||| {usta} He winds the crown between two fingers. ||| {usta} The hands begin to move. ||| {usta} He holds it to his ear.").split(" ||| ")
    assert f"{saat} He winds the small winding knob on the side of the watch between two fingers." in son[2] and "The hands of the watch begin to move." in son[3] and "He holds the watch to his ear." in son[4]
    kanat = "Key object: the wings, a pair of homemade wings."
    kiz = "An inventor, a girl of eleven, wearing blue overalls. A barn."
    son = cizilir(f"{kiz} {kanat} She straps the wings to her back. ||| {kiz} She jumps. Her shadow slides over the hay. ||| {kiz} She lies in the haystack.").split(" ||| ")
    assert f"{kanat} She jumps with the wings on her back." in son[1] and "wings" not in son[2]
    kunduraci, pabuc = "A shoemaker, a young man, wearing a brown apron. A narrow street.", "Key object: the shoes, a pair of red dancing shoes."
    dansci = "Second character: the dancer, a woman in her 20s, wearing a pink coat."
    son = cizilir(f"{kunduraci} {dansci} {pabuc} The dancer hands him the shoes. ||| {kunduraci} She slips one foot into the shoe.").split(" ||| ")[-1]
    assert _kisiler(son) == ["dancer"] and pabuc in son
    kemanci, keman = "A violin maker, a man in his 60s, wearing a green apron. A workshop.", "Key object: the violin, a dark red violin."
    son = cizilir(f"{kemanci} {keman} He planes the top of the violin. ||| {kemanci} He brushes the varnish on in long strokes. ||| {kemanci} He tucks it under his chin.").split(" ||| ")
    assert "He brushes the varnish onto the violin in long strokes." in son[1] and "He tucks the violin under his chin." in son[2]
    mumcu, mum = "A candle maker, a man in his 50s, wearing an apron. A cellar.", "Key object: the candle, a tall beeswax candle."
    assert f"{mum} The candle grows thicker" in cizilir(f"{mumcu} He dips the wick into the hot wax. ||| {mumcu} It grows thicker with every dip. ||| {mumcu} {mum} He smells the candle.")
    firinci, somun = "A baker, a woman in her 60s, wearing a white apron. A bakery.", "Key object: the loaf, a round dark loaf."
    son = cizilir(f"{firinci} Her knuckles push into the dough. ||| {firinci} She shapes it into a ball. ||| {firinci} She slashes a cross into the top. ||| {firinci} {somun} She breaks the loaf open.").split(" ||| ")
    assert "She shapes the dough into a ball." in son[1] and "into the top of the loaf." in son[2]
    copcu, supurge = "A street cleaner, an old man, wearing an orange vest. A wide boulevard.", "Key object: the broom, a long broom."
    assert "He sweeps yellow leaves into a pile with the broom." in cizilir(f"{copcu} He sweeps yellow leaves into a pile. ||| {copcu} {supurge} He leans on the broom.")
    assert "with the broom" not in cizilir(f"{copcu} He sweeps yellow leaves into a pile. ||| {copcu} {supurge} He finds the broom.")


def test_it_salyangozun_kendisiyse_esya_yazilmaz_bas_asagi_mektup():
    salyangoz, bahcivan = "A snail, a tiny snail with a cracked shell. A garden.", "Second character: the gardener, an old woman, wearing a green raincoat."
    son = cizilir(f"{salyangoz} {bahcivan} The gardener lifts a cabbage leaf and finds it. ||| {salyangoz} {bahcivan} She carries it past the fence.").split(" ||| ")[-1]
    assert "She carries it past the fence." in son
    hemsire, asker = "A nurse, a woman in her 30s, wearing a white dress. A tent.", "Second character: the soldier, a young man, wearing a khaki uniform."
    assert "upside to" not in cizilir(f"{hemsire} {asker} The soldier holds a letter upside down. ||| {hemsire} {asker} She reads it to him.")


@pytest.mark.parametrize("bas, esya, sahneler, olaylar", [
    # eşya: boş değilse o sahnede ana eşyanın tarifi de olmalı (60-63. tur uydurma filmler, 1 Ocak)
    (_KADIN.format("climber"), "the lantern, an old brass lantern.", ["He hands her the lantern.", "The big lamp is dark. Rain beats the glass. She holds it up as high as she can.", "His foot slips. She puts it down and runs."],
     ["", "She holds the lantern up", "She puts the lantern down"]),
    (_KADIN.format("photographer"), "the camera, an old silver camera.", ["She raises the camera.", "He pours tea without spilling a drop. She drinks.", "She lifts it again. The shutter clicks."], ["", None, "She lifts the camera again."]),
    (_KADIN.format("net maker"), "the net, a large old net.", ["She mends the net by the window.", "She looks at the sea.", "Spring. The three of them stand in the boat. They throw it out together."],
     ["", None, "They throw the net out together."]),
    (_ADAM.format("puppeteer"), "the puppet, a leather dragon puppet on two sticks.", ["The dragon's shadow opens its mouth.", "A wing tears. He sighs.", "He moves it again, very slowly.", "He lays the puppet in a box."],
     ["The dragon puppet's shadow", "A wing of the puppet tears.", "He moves the puppet again", ""]),
    (_ADAM.format("collector"), "the train, a small red tin train.", ["The train hits the wall.", "He presses a wheel back on. He holds his breath. He winds it again.", "It runs in a circle around his feet."],
     ["", "He winds the tin train again.", "The tin train runs in a circle"]),
    (_ADAM.format("taxi driver"), "the cello, a large cello in a black case.",
     ["He runs with the cello on his back. The taxi stops in a puddle.", "It does not fit into the trunk. He pushes.", "Now it sits in the front seat with a seat belt.",
                                                                     "The hall is empty. He plays for one man in the first row."],
     ["", "The cello does not fit", "Now the cello sits in the front seat", "He plays the cello for one man"]),
    (_KADIN.format("witch"), "the broom, an old twig broom.", ["She sits on the broom.", "She shakes it and it shoots away.", "She picks it up and sighs.", "They fly over the chimney."],
     ["", "She shakes the broom", "She picks the broom up", "They fly over the chimney on the broom."]),
    (_ADAM.format("bread seller"), "the basket, a flat basket full of bread rings.", ["He carries the basket.", "He looks at the bread and looks away.", "In the evening it is empty."], ["", "", "In the evening the basket is empty."]),
    (_ADAM.format("storm chaser"), "the car, an old red pickup truck.", ["The car will not start.", "Silence. The pickup hangs in a tree."], ["", "The car hangs in a tree."]),
    (_KADIN.format("lace maker"), "the veil, a long white lace veil.", ["She holds the veil up to the light.", "Bells ring outside. It flies behind her like a white bird."], ["", "The veil flies behind her"]),
    # 64-65. tur
    (_KADIN.format("widow"), "the chair, an old wooden chair with one short leg.",
     ["She sits down on the chair and it tilts.", "She cuts a thin slice from a cork and glues it on. She blows on it.", "It stands straight. She sits down."], ["", "glues it onto the chair.", "The chair stands straight."]),
    (_KADIN.format("seamstress"), "the coat, a small red coat with one sleeve.",
     ["She looks up from the coat.", "She measures the air with her hands. She cuts the second sleeve out of her own curtain.", "She bites the thread off. She holds it up by the shoulders and turns it around.",
      "In the morning it hangs outside on the railing."], ["", "the second sleeve of the coat out of", "She bites the thread off. She holds the coat up by the shoulders", "In the morning the coat hangs outside"]),
    (_KADIN.format("cartographer"), "the map, a large unfinished map.", ["She unrolls the map.", "She draws a bend of the river. Rain falls.", "On the shore she follows the footprints with her finger.", "She draws the curtain and sleeps."],
     ["", "She draws a bend of the river on the map.", "she follows the footprints on the map with her finger", None]),
    (_ADAM.format("rickshaw puller"), "the rickshaw, a green rickshaw.", ["He pulls the rickshaw.", "He rings the bell. He claps his hands."], ["", "He rings the bell of the rickshaw."]),
    (_ADAM.format("trapper"), "the trap, a rusty iron trap.", ["The iron jaws lie open under the snow.", "He kneels. It snaps shut.", "He shows his teeth and steps on the spring with both boots.", "He throws the trap away."],
     ["The iron jaws of the trap", "The trap snaps shut.", "He shows his teeth and steps on the spring of the trap", ""]),
    (_ADAM.format("puppeteer"), "the puppet, a wooden knight on strings.",
     ["The puppet bows.", "The mayor points at the road with his stick. He lowers the knight.", "He takes off his hat and puts it on its head.", "He points with a stick."],
     ["", "with his stick. He lowers the knight puppet.", "puts it on the puppet's head.", None]),
    (_ADAM.format("ferryman"), "the oar, a long worn wooden oar.", ["He leans on the oar.", "The goose steps aside.", "In the middle of the river it breaks. He looks at the two halves."],
     ["", None, "In the middle of the river the oar breaks."]),
    (_ADAM.format("glass blower"), "the pipe, a long iron blowpipe.", ["He turns the pipe in the fire.", "He hides his face in his hands.", "He blows again. This time it stays round.", "He blows on his hands."],
     ["", None, "He blows into the pipe again.", None]),
    (_ADAM.format("retired boxer"), "the gloves, a pair of old red boxing gloves.", ["He takes the gloves off the wall.", "He kneels in front of her and laces them. They are far too big."],
     ["", "He kneels in front of her and laces the gloves."]),
    (_ADAM.format("sand sculptor"), "the castle, a sand castle with seven towers.", ["He builds the castle.", "He smooths the last tower with a spoon."], ["", "He smooths the last tower of the sand castle with a spoon."]),
    (_KADIN.format("snow plow driver"), "the plow, a yellow snow plow.", ["The plow pushes through the white.", "She climbs down.", "Morning. It drives slowly into the village with the truck behind it."],
     ["", None, "The plow drives slowly into the village"]),
    (_ADAM.format("mountain guide"), "the rope, a green climbing rope.", ["He pulls the rope twice.", "The snow breaks away under him. It snaps tight.", "Nobody moves. Then it jerks three times."],
     ["", "The rope snaps tight.", "Then the rope jerks three times."]),
    (_ADAM.format("window washer"), "the sponge, a big yellow sponge.", ["He dips the sponge into the bucket.", "The wind pushes him against the glass. It slips out of his hand and falls twenty floors. He shows her his thumb.",
                                                                              "In the evening he waits. She comes out of the elevator and hands it to him, dry and clean."],
     ["", "The sponge slips out of his hand", "hands the sponge to him"]),
    (_ADAM.format("bus driver"), "the bus, a red city bus.", ["The bus stops at the last stop.", "He waves. He closes the door, opens it again and sighs.",
                                                                "He drives more slowly in the curves.", "He sleeps in his bed at home. The door is open."],
     ["", "He closes the door of the bus", "He drives the bus more slowly", None]),
    (_KADIN.format("violin maker"), "the violin, an unfinished violin without varnish.", ["The violin hangs over the workbench.", "She shakes her head.", "She takes it down and lays it in his arms."],
     ["", None, "She takes the violin down"]),
    (_ADAM.format("gardener"), "the scarf, a long red knitted scarf.", ["He ties the scarf around his neck.", "He has no hat and no scarf. He looks at the tracks."], ["", None]),
    ("A chess champion, a girl of eleven, wearing a grey dress. A big hall.", "the clock, a wooden chess clock.", ["The girl presses the clock.", "She puts the knight down very softly. Then she hits it."], ["", "Then she hits the clock."]),
    (_KADIN.format("surgeon"), "the rabbit, a worn cloth rabbit.", ["She puts a tiny mask on the rabbit too.", "At seven his eyes close. The nurse takes it out of his arms."], ["", "The nurse takes the cloth rabbit out of his arms."]),
    (_KADIN.format("astronaut"), "the photo, a small photo of a dog.", ["The photo floats away.", "The capsule shakes and burns. She presses it against her chest."], ["", "She presses the photo against her chest."]),
])
def test_ana_esya_it_diye_anilinca(bas, esya, sahneler, olaylar):
    son = cizilir(" ||| ".join(f"{bas} {f'Key object: {esya} ' if esya.split(',')[0][4:] in x else ''}{x}" for x in sahneler))
    for x, olay in zip(son.split(" ||| "), olaylar):
        assert ("Key object:" in x) is (olay is not None) and (olay or "") in x, x
    assert cizilir(son) == son


def test_hayvanli_filmde_devrilen_kovan_ve_uzatilan_boru():
    """"It knocks it over": deviren ayı, devrilen kovandır; "She holds it out to him": uzatılan kurt değil borudur (69-70. tur, 1 Ocak)."""
    bas, torun, ayi, kovan = _ADAM.format("beekeeper"), "Second character: the granddaughter, a girl of six, wearing a yellow dress.", "Second character: the bear, a young brown bear.", "Key object: the hive, a blue wooden beehive."
    son = cizilir(f"{bas} {torun} {kovan} The granddaughter stands beside the hive. ||| {bas} {ayi} The bear sniffs the air. ||| {bas} It knocks it over with one paw. Honey runs into the grass. ||| "
                  f"{bas} {ayi} The bees find it. The bear runs down the hill. She sets it upright again.").split(" ||| ")
    assert "knocks the hive over" in son[2] and kovan in son[2] and "She sets the hive upright again." in son[3] and "The bees find it." in son[3]
    bas, kardes, kurt, boru = _KADIN.format("shepherd"), "Second character: the brother, a boy of twelve, wearing a grey vest.", "Third character: the wolf, a grey wolf.", "Key object: the horn, a curved ram's horn."
    son = cizilir(f"{bas} {boru} She lifts the horn to her lips. ||| {bas} {kardes} {kurt} The wolf stands on the ridge. The brother hides. She takes a deep breath and blows once more. |||"
                  f" {bas} {kardes} The brother sits by the fire. She holds it out to him.").split(" ||| ")
    assert "blows into the horn once more" in son[1] and "She holds the horn out to him." in son[2]


def test_hayvanli_filmde_esya_ve_indirilen_tufek():
    kadi, kurbaga, supurge = "A little witch, a girl of eight, wearing a purple dress and brown boots. A crooked house.", "Second character: the dog, a small brown dog.", "Key object: the broom, an old twig broom."
    son = cizilir(f"{kadi} {kurbaga} {supurge} She sits on the broom. The dog yawns. ||| {kadi} She shakes it and it shoots away. ||| {kadi} She throws it on the ground.").split(" ||| ")
    assert "She shakes the broom" in son[1] and "She throws the broom on the ground." in son[2]
    kunduz, samur, kutuk = "A beaver, a young brown beaver. A quiet river.", "Second character: the otter, a slim dark otter.", "Key object: the log, a thick birch log."
    son = cizilir(f"{kunduz} {samur} {kutuk} The log rolls into the river. The otter dives after him. ||| {kunduz} He pushes from behind. They wedge it between two rocks.").split(" ||| ")[-1]
    assert kutuk in son and "They wedge the log between two rocks." in son and "character: the otter," in son
    uzay, robot, foto = "An astronaut, a woman in her 40s, wearing a white spacesuit. A space station.", "Second character: the robot, a round yellow robot.", "Key object: the photo, a small photo of a dog."
    assert "The robot turns the photo over and over." in cizilir(f"{uzay} {robot} {foto} The robot catches the photo. ||| {uzay} {robot} The robot turns it over and over.")
    ayi, korucu = "A bear, a big brown bear. A snowy forest.", "Second character: the ranger, a man in his 40s, wearing a green parka."
    assert "He lowers the rifle." in cizilir(f"{ayi} {korucu} The ranger raises his rifle. ||| {ayi} {korucu} He lowers it. The ranger smiles.")


def test_oyuncakci_torunu_insandir_ve_eldeki_kamera_olaydir():
    """"A toy maker's grandson, seven years old" (1 Ocak): torun oyuncak sanılıyor, bedeni ve kişi sayısı hiç sorulmuyordu."""
    from otonom_denetci import _cinsi, _insan

    for t in ("A toy maker's grandson, seven years old, freckles, wearing a striped sweater.", "A puppet maker's daughter, ten years old, wearing a red dress."):
        assert _insan(t) == 1 and k._makine(k.ANATOMI, t) == k.ANATOMI, t
    for t in ("A toy soldier, a small tin soldier with a red coat.", "A robot, a tall white robot."):
        assert _insan(t) == 0, t
    assert k._ERIL.search("The king's daughter") is None and k._DISIL.search("A fisherman's widow's son, a boy") is None and k._ERIL.search("he's asleep")
    assert _cinsi("A lion tamer's son, nine years old, thin arms, wearing a gold vest.") == "boy" and _cinsi("A queen's niece, seven years old, wearing a dress.") == "girl"
    assert k.olaylar("She lowers the camera and hugs him. The camera moves closer.") == ["She lowers the camera and hugs him."]
    yan = "the landlord, a fat man in his 50s with a gold chain, wearing a black fur coat."
    assert k.ikinciyi_adiyla("A painter, a thin woman. Second character: " + yan + " The fat man stops.", yan).endswith("The landlord stops.")


def test_altmis_dort_ve_altmis_besinci_tur():
    """Başka sözle anılan kişi, yavru, kapan ve kova (64-65. tur uydurma filmler, 1 Ocak)."""
    firavun, rahip, bahcivan = "A young pharaoh, a boy of ten, wearing a white linen kilt and sandals. A palace garden.", "the priest, a tall man in his 40s, wearing a white robe.", "the gardener, an old man, wearing a brown loincloth."
    son = cizilir(f"{firavun} Second character: {rahip} The priest comes back. He lifts a stone. |||"
                  f" {firavun} Second character: {bahcivan} He falls into the pond with his arms wide. The boy and the old man hold on to each other.").split(" ||| ")[-1]
    assert _kisiler(son) == ["priest", "gardener"] and "The priest falls into the pond" in son
    kaptan, balikci, keci = "A captain, a woman in her 50s, wearing an orange oilskin coat and boots. A stormy sea.", "the fisherman, a young man, wearing a blue sweater.", "the goat, a small white goat."
    ip = "Key object: the rope, a thick yellow rope."
    son = cizilir(f"{kaptan} Second character: {balikci} Third character: {keci} {ip} The fisherman clings to the mast. The goat bleats. The captain swings the rope. ||| {kaptan} Second character: {balikci} Third character: {keci} "
                  f"He catches it with one hand. He ties it around the goat. ||| {kaptan} Second character: {keci} A hand grips the edge of the lifeboat. She seizes it. The goat licks the salt from his face.").split(" ||| ")
    assert ip in son[1] and "He ties the rope around the goat." in son[1] and _kisiler(son[2]) == ["fisherman", "goat"]
    dede, torun, tilki, kova = ("A fisherman, a man in his 60s, wearing a brown fur coat and boots. A frozen lake.",
                                "the grandson, a boy of seven, wearing a red snowsuit.", "the fox, a thin orange fox.", "Key object: the bucket, a dented tin bucket.")
    son = cizilir(f"{dede} Second character: {torun} Third character: {tilki} {kova} The fox puts its head into the bucket. The boy drops his mitten. |||"
                  f" {dede} Second character: {tilki} The old man sits on it and pulls. It comes off with a "
                  f"jerk. The fox blinks. ||| {dede} Second character: {torun} The boy lays a fish on the snow and steps back. It takes it and walks away slowly.").split(" ||| ")
    assert kova in son[1] and "The bucket comes off with a jerk." in son[1] and _kisiler(son[2]) == ["grandson", "fox"] and "The fox takes it" in son[2]
    kurt, yavru, avci = "A wolf mother, a grey wolf with a torn ear. A birch forest.", "the pup, a small dark pup.", "the trapper, a young man, wearing a long brown coat and boots."
    son = cizilir(f"{kurt} Second character: {yavru} The pup jumps after a leaf. ||| {kurt} Second character: {avci} The trapper kneels. |||"
                  f" {kurt} Second character: {avci} She limps away between the trees. It runs back, sniffs at his boot and runs "
                  "after her. He throws the trapper's axe away.").split(" ||| ")[-1]
    assert _kisiler(son) == ["pup", "trapper"] and "The pup runs back" in son and k.canli_hayvan(yavru) and not k.canli_hayvan("the cub, a small toy cub.")
    goz = "A glass eye maker, a woman in her 60s, wearing a white coat and shoes. A workshop."
    son = cizilir(f"{goz} Key object: the eye, a small glass eye. She opens a drawer and a hundred eyes look at her. ||| {goz} She holds a green one next to his face. She holds another. |||"
                  f" {goz} The crocodiles open their mouths. She pushes one away.")
    assert "She holds a green eye next to" in son and "She holds another eye." in son


def test_altmis_alti_ve_altmis_yedinci_tur():
    """Ana eşyanın kendi işi, yabancı, bebek ve çocuk eli (66-67. tur uydurma filmler, 1 Ocak)."""
    ucurtmaci, kiz, guvercin, ucurtma = ("A kite maker, a man in his 30s, wearing a blue shirt and shoes. A flat roof.", "the sister, a girl of ten, wearing a yellow dress and sandals.",
                                         "the pigeon, a white pigeon.", "Key object: the kite, a huge red kite.")
    son = cizilir(f"{ucurtmaci} Second character: {kiz} Third character: {guvercin} {ucurtma} The kite lies across the roof. The sister sits on the wall. The pigeon struts over the paper. |||"
                  f" {ucurtmaci} Second character: {kiz} The wind comes. He puts the string in her hand. It pulls her to her feet. ||| {ucurtmaci} She runs. It climbs over the towers, and the bird circles around its tail.").split(" ||| ")
    assert "The kite pulls her to her feet." in son[1] and "pigeon" not in son[1] and "The kite climbs over the towers" in son[2] and "pigeon" in son[2]
    dalgic, ahtapot, balikci, yuzuk = ("A diver, a woman in her 30s, wearing a black wetsuit. A coral reef.", "the octopus, a small orange octopus.",
                                       "the fisherman, an old man, wearing a white shirt, trousers and boots.", "Key object: the ring, a thin gold ring.")
    son = cizilir(f"{dalgic} Second character: {ahtapot} {yuzuk} The ring sinks. The octopus takes it. |||"
                  f" {dalgic} Second character: {balikci} On the boat the fisherman kisses it and pushes it onto his swollen finger. She points at the water.").split(" ||| ")[-1]
    assert yuzuk in son and "kisses the ring and pushes it onto his swollen finger" in son and _kisiler(son) == ["fisherman"]
    yagmurcu, bilgin, esek, davul = ("A rain maker, an old man, wearing a red blanket and sandals. A dry plain.", "the scientist, a woman in her 30s, wearing a khaki shirt, trousers and boots.",
                                     "the donkey, a grey donkey.", "Key object: the drum, a flat drum.")
    son = cizilir(f"{yagmurcu} Second character: {bilgin} Third character: {esek} {davul} The old man beats the drum. The scientist shakes her head. The donkey pricks up its ears. |||"
                  f" {yagmurcu} He holds it out to her. She laughs. ||| {yagmurcu} Now they both beat it. It brays in the rhythm. |||"
                  f" {yagmurcu} {davul} The first drop hits her glasses. The second hits the drum. They drink the sky.").split(" ||| ")
    assert "He holds the drum out to the scientist." in son[1] and "they both beat the drum. The donkey brays" in son[2] and _kisiler(son[3]) == ["scientist", "donkey"]
    nine, torun, yabanci, kapi = ("A Viking grandmother, a woman in her 70s, wearing a brown wool dress and boots. A wooden longhouse.", "the grandson, a boy of eight, wearing a leather tunic, trousers and boots.",
                                  "the stranger, a tall man with a frozen beard, wearing a black cloak, trousers and boots.", "Key object: the door, a heavy oak door.")
    son = cizilir(f"{nine} Second character: {torun} Someone knocks. The grandson hides behind her skirt. |||"
                  f" {nine} Second character: {torun} Third character: {yabanci} {kapi} He opens the door a crack. The stranger falls in with the snow. "
                  f"He holds a bundle against his chest. ||| {nine} She unwraps it. It is a loaf of bread. He has carried it over the whole mountain. |||"
                  f" {nine} Second character: {torun} They close it together against the wind. He sits by the fire. The boy counts his toes.").split(" ||| ")
    assert "She unwraps the bundle." in son[2] and _kisiler(son[2]) == ["stranger"] and kapi not in son[2]
    assert "They close the door together" in son[3] and "The stranger sits by the fire." in son[3] and _kisiler(son[3]) == ["grandson", "stranger"]
    surucu, baba, bebek = ("A snow plow driver, a woman in her 50s, wearing an orange jacket, trousers and boots. A mountain road.",
                            "the father, a man in his 30s, wearing pajamas, a parka and boots.", "the baby, a newborn wrapped in a green towel.")
    son = cizilir(f"{surucu} A man stands in the headlights and waves both arms. She brakes. ||| {surucu} Second character: {baba} Third character: {bebek} The father climbs into the cab with the baby. |||"
                  f" {surucu} Second character: {baba} It screams. He laughs. ||| {surucu} Second character: {baba} He turns around. He lifts its tiny hand and waves with it.").split(" ||| ")
    assert _kisiler(son[0]) == ["father"] and "The father stands in the headlights" in son[0] and "The baby screams." in son[2] and "the baby's tiny hand" in son[3] and _kisiler(son[3]) == ["father", "baby"]
    akortcu, oglan, piyano = "A blind piano tuner, a man in his 40s, wearing a grey suit and shoes. A ballroom.", "the boy, a boy of six, wearing a white shirt, shorts and shoes.", "Key object: the piano, a black grand piano."
    son = cizilir(f"{akortcu} Second character: {oglan} {piyano} The cane touches the piano. The boy sits under it. ||| {akortcu} He strikes a key and listens. ||| {akortcu} A small hand puts a marble into it. He smiles. |||"
                  f" {akortcu} Now he sits on his knees and presses the keys with two fingers. The tuner plays the rest.").split(" ||| ")
    assert piyano in son[1] and "strikes a key of the piano" in son[1] and "The boy's small hand" in son[2] and _kisiler(son[2]) == _kisiler(son[3]) == ["boy"]
    fare, kedi = "A tailor mouse, a small brown mouse in a green vest. An attic.", "the cat, an old grey cat with one eye."
    son = cizilir(f"{fare} Second character: {kedi} Key object: the button, a big golden button. The mouse rolls the button. The cat opens its eye. He stops. ||| {fare} It puts a paw on it. He pulls from the other side.").split(" ||| ")[-1]
    assert _kisiler(son) == ["cat"] and "The cat puts a paw on" in son


def test_66_turda_iki_erkekten_son_anilan_zamirin_sahibidir():
    """"He takes the cap": bir önceki sahnede en son adı geçip ardından "He" denen kişi; adı ardından "He" gelmeden anılanla karışmaz (1 Ocak)."""
    dul, oglan, kaptan = ("A widow, a woman in her 70s, wearing a black dress and shoes. A hut.",
                          "the boy, a boy of eight, wearing a brown jacket, trousers and shoes.", "the captain, a tall man in his 50s, wearing a navy blue coat, trousers and shoes.")
    son = cizilir(f"{dul} Second character: {oglan} The boy counts the knots. He falls asleep. |||"
                  f" {dul} Second character: {oglan} Third character: {kaptan} The captain stands in the doorway. He puts a wet cap on the table. The boy wakes up. |||"
                  f" {dul} He takes the cap and puts it on his head. She turns away to the stove.").split(" ||| ")[-1]
    assert _kisiler(son) == ["boy"]


def test_66_turda_cocuk_kral_ve_mamut():
    import otonom_denetci as d

    assert d._cinsi("A boy king, nine years old, thin and pale, wearing a purple cloak.") == "boy" and d._cinsi("A farmer with a boy scout badge, wearing a hat.") != "boy"
    assert k.canli_hayvan("the calf, a baby mammoth with reddish hair.") and k.canli_hayvan("the mammoth, an old woolly mammoth.")


def test_yetmis_birinci_tur_botun_uzun_yazimi():
    """Botun gerçek yazımıyla (sahnede beş altı cümle, eş anlamlı sözler) uydurma filmler: hayvan türüyle, çöken öteki kişi, yara izinin sahibi, çizmesiyle giren asker (1 Ocak)."""
    kurtaran, balikci, husky = ("A rescuer, a woman in her 30s, wearing an orange jacket, black trousers and boots. A frozen lake.", "the fisherman, a man in his 60s with a grey beard, wearing a wool coat, trousers and boots.",
                                "the husky, a grey husky with blue eyes.")
    son = cizilir(f"{kurtaran} Second character: {balikci} Third character: {husky} The husky digs its claws into the ice. The fisherman holds on to the edge. ||| {kurtaran} Second character: {balikci} The dog pulls hard. "
                  f"She holds the fisherman by the collar. ||| {kurtaran} Second character: {husky} It lowers its head and licks her hand. She laughs.").split(" ||| ")
    assert "The husky pulls hard." in son[1] and _kisiler(son[1]) == ["fisherman", "husky"] and "The husky lowers its head" in son[2]
    # filmde ikinci bir köpek varsa "the dog" o olabilir
    son = cizilir(f"{kurtaran} Second character: {husky} A stray dog barks at the husky. ||| {kurtaran} The dog runs away. She waves.").split(" ||| ")[1]
    assert "The dog runs away." in son and "husky" not in son
    cocuk, kaptan, harita = ("A harbor boy, a boy of eleven, wearing a patched shirt, brown trousers and worn shoes. An old harbor.",
                             "the captain, a tall man in his fifties with a scar on his cheek, wearing a blue coat, trousers and boots.",
                             "Key object: the map, a folded yellow map with a red seal.")
    son = cizilir(f"{cocuk} Second character: {kaptan} {harita} The boy holds the map out. The captain takes it. |||"
                  f" {cocuk} Second character: {kaptan} He kneels in front of him and points at a small cross on the parchment. The boy nods. |||"
                  f" {cocuk} Second character: {kaptan} His scar twitches as he smiles. The boy salutes.").split(" ||| ")
    assert "The captain kneels in front of him and points at a small cross on the map." in son[1] and harita in son[1] and "The captain's scar twitches" in son[2]
    kiz, asker = "A girl, seven years old, wearing a red coat, a grey skirt and black shoes. A railway station.", "the soldier, a man in his thirties, wearing a dusty green uniform and boots."
    son = cizilir(f"{kiz} Her eyes search the faces. The last carriage door opens and a pair of dusty boots steps onto the platform. He puts down his bag. |||"
                  f" {kiz} Second character: {asker} The soldier falls to his knees. She runs to him.").split(" ||| ")
    assert "the soldier steps onto the platform. The soldier puts down his bag." in son[0] and _kisiler(son[0]) == ["soldier"]
    # korkuluk hayvan değildir, "It" kendisidir; kovanın çıkması tilkinin işi değildir
    son = cizilir("A scarecrow with a straw hat and a brown coat. A wheat field. Second character: the crow, a black crow. The crow lands on its arm. ||| "
                  "A scarecrow with a straw hat and a brown coat. A wheat field. Second character: the crow, a black crow. It climbs down from its pole. The crow caws.").split(" ||| ")[1]
    assert "It climbs down from its pole." in son
    son = cizilir(f"{kurtaran} Second character: the fox, a red fox. The fox has its head in a bucket. ||| {kurtaran} Second character: the fox, a red fox. She pulls at the bucket. It comes off with a jerk.").split(" ||| ")[1]
    assert "The fox comes off" not in son


def test_yetmis_ikinci_tur_es_anlamli_sozler():
    """Ana eşya ve yan kişi yalnız ona uyan başka bir sözle anılınca sahneye tarifiyle gelir; söz başka bir şeye de uyuyorsa dokunulmaz (1 Ocak)."""
    gezgin, uzman, maymun, muska = ("An explorer, a man in his 20s, wearing a torn linen shirt, brown trousers and boots. A dense jungle.", "the archaeologist, a woman in her forties, wearing a khaki shirt, trousers and hiking boots.",
                                    "the monkey, a small capuchin monkey with a white face.", "Key object: the amulet, a round golden amulet on a leather cord.")
    film = cizilir(f"{gezgin} Second character: {uzman} Third character: {maymun} {muska} The monkey snatches the amulet from his belt. The archaeologist gasps. |||"
                   f" {gezgin} He climbs up the thick root. The little thief sits above him and bites into "
                   f"the gold. It tilts its head. Down below she holds up a banana. |||"
                   f" {gezgin} Second character: {uzman} Third character: {maymun} The monkey hops onto her shoulder. The pendant swings from its neck. She reaches for the cord.")
    son = film.split(" ||| ")
    assert muska in son[1] and muska in son[2] and "The monkey sits above him and bites into the amulet." in son[1] and _kisiler(son[1]) == ["archaeologist", "monkey"] and "The amulet swings from its neck." in son[2]
    assert cizilir(film) == film
    dede, hemsire, torun, mizika = ("A man in his eighties, wearing a light blue pajama shirt, grey trousers and slippers. A hospital room.", "the nurse, a young woman with black hair, wearing green scrubs and white sneakers.",
                                    "the great-granddaughter, a toddler of two, wearing a pink dress and white socks.", "Key object: the harmonica, a small silver harmonica with a dent.")
    son = cizilir(f"{dede} Second character: {hemsire} {mizika} He turns the harmonica over in his fingers. The nurse smiles. |||"
                  f" {dede} Second character: {hemsire} He takes a shallow breath and a thin note trembles in the air. She rubs his back. |||"
                  f" {dede} Second character: {hemsire} The little one toddles across the floor. She points at the silver thing. The nurse kneels behind her. ||| "
                  f"{dede} Second character: {hemsire} Third character: {torun} He plays, his cheeks puffing out. The great-granddaughter claps.").split(" ||| ")
    assert all(mizika in x for x in son) and "a thin note of the harmonica trembles" in son[1] and "points at the harmonica" in son[2] and _kisiler(son[2]) == ["nurse", "great-granddaughter"]
    assert "He plays the harmonica, his cheeks" in son[3]
    denizci, gelin, fener = ("A woman in her sixties, wearing a yellow oilskin coat, dark trousers and rubber boots. A stormy harbor at night.",
                             "the fisherman's wife, a pregnant woman in her twenties with wet black hair, wearing a long blue dress and boots.",
                             "Key object: the lantern, a red iron lantern.")
    son = cizilir(f"{denizci} {fener} She fights her way along the pier, the lantern raised above her head. The young woman clings to her arm. ||| {denizci} Second character: {gelin} The fisherman's wife screams into the storm. |||"
                  f" {denizci} Both women turn their heads. She swings the light in wide circles.").split(" ||| ")
    assert "The fisherman's wife clings to her arm." in son[0] and all("Second character: the fisherman's wife," in x for x in son) and "She swings the lantern in wide circles." in son[2] and fener in son[2]
    yazici, kesis, tuy = ("A boy of twelve, wearing a brown tunic, grey hose and leather shoes. A scriptorium.", "the monk, a round monk in his sixties, wearing a dark brown habit and sandals.",
                          "Key object: the quill, a long white goose quill.")
    son = cizilir(f"{yazici} {tuy} Second character: {kesis} He dips the quill into the ink. The monk snores. ||| {yazici} Second character: {kesis} The monk takes the feather from the inkwell.").split(" ||| ")[1]
    assert "takes the quill from the inkwell" in son and tuy in son
    # dünyada ya da olayda başka bir tüy varsa söz kalem değildir; örste dövülen demir daha kılıç değildir
    son = cizilir(f"{yazici} {tuy} Second character: {kesis} He dips the quill into the ink. The monk finds a feather on the floor. ||| {yazici} Second character: {kesis} The monk blows the feather into the air.").split(" ||| ")[1]
    assert "blows the feather" in son and tuy not in son
    demirci, kilic = "A blacksmith, a man in his 40s, wearing a leather apron, trousers and boots. A smithy.", "Key object: the katana, a long katana with a white wrapped hilt."
    son = cizilir(f"{demirci} He hammers the glowing blade on the anvil. ||| {demirci} {kilic} He holds the katana up to the light.").split(" ||| ")[0]
    assert "hammers the glowing blade on the anvil" in son and kilic not in son


def test_kiz_kahramanin_filmindeki_oglan_ikinci_kisidir():
    """"The little boy bends over the water" (Nil'deki kız ve kardeşi, 1 Ocak): kahraman da çocuk diye oğlan yabancı sanılıyor, kişi sorusu düşüyordu."""
    kardes = "the brother, a boy of five with a shaved head, wearing a white loincloth."
    assert "The brother bends over the water" in k.ikinciyi_adiyla("A girl of nine, slim, wearing a white dress. The little boy bends over the water.", kardes)
    assert "The little boy bends" in k.ikinciyi_adiyla("A boy of nine, slim, wearing a white shirt. The little boy bends over the water.", kardes)


def test_yetmis_ucuncu_tur_cins_adi_ve_ilk_gorunen():
    """Cins adıyla tarif edilen hayvan, tacı takan torun, adsız girip tarifi yazılan kişi, malzemesiyle anılan eşya (73. tur uydurma filmler, 1 Ocak)."""
    kurtaran, kayakci, kopek = ("A mountain rescuer, a man in his forties, wearing a red jacket, black trousers and boots. A snowy slope.", "the skier, a young woman with blonde hair, wearing a turquoise ski suit and white boots.",
                                "the Saint Bernard, a huge brown and white Saint Bernard with a red collar.")
    son = cizilir(f"{kurtaran} Second character: {kopek} The Saint Bernard digs in the snow. He drops to his knees. ||| {kurtaran} Second character: {kayakci} He pulls the skier out of the snow. The huge dog lies down against her side. |||"
                  f" {kurtaran} She holds the cup and drinks. The dog rests its head on her knees.").split(" ||| ")
    assert "the Saint Bernard dog, a huge brown and white Saint Bernard dog with" in son[0] and all("Saint Bernard dog" in x and "blonde hair" in x for x in son[1:]) and "The dog rests its head" in son[2]
    kadin, kedi = "A woman in her twenties, wearing a grey hoodie, blue jeans and white sneakers. A rooftop at night.", "the cat, a fat orange tabby with a torn ear."
    son = cizilir(f"{kadin} The tabby pushes its head against her elbow. She shoves it away gently. ||| {kadin} Second character: {kedi} The cat jumps onto the wall. She laughs.").split(" ||| ")[0]
    assert "The cat pushes its head against her elbow." in son and _kisiler(son) == ["cat"] and "cat cat" not in son
    kral, soytari, torun = ("An old king in his seventies, wearing a purple velvet robe and black leather shoes. A castle hall.", "the jester, a small man in his forties, wearing a red and yellow costume and pointed shoes.",
                            "the granddaughter, a girl of five with blonde braids, wearing a white nightgown and felt slippers.")
    son = cizilir(f"{kral} Second character: {soytari} Third character: {torun} The granddaughter hits the plate with a spoon. The jester falls over. |||"
                  f" {kral} Second character: {soytari} They march around the table, the little queen in front. The fool blows an invisible trumpet.").split(" ||| ")[1]
    assert "the granddaughter in front" in son and _kisiler(son) == ["jester", "granddaughter"]
    usta, cirak, dul, can = ("A man in his sixties, bald, wearing a blue overall and black work boots. An old tram depot.", "the apprentice, a girl of seventeen, wearing a grey overall and sneakers.",
                             "the widow, an elderly woman with a walking stick, wearing a black coat, a grey hat and laced shoes.", "Key object: the bell, a round brass tram bell.")
    son = cizilir(f"{usta} Second character: {cirak} He wipes the dust off the brass with his sleeve. The apprentice leans over his shoulder. |||"
                  f" {usta} Second character: {dul} The depot door opens. An elderly woman stands in the light. |||"
                  f" {usta} Second character: {cirak} Third character: {dul} {can} The widow sits at the window. The apprentice rings the bell.").split(" ||| ")
    assert can in son[0] and "wipes the dust off the bell with his sleeve" in son[0] and "The widow stands in the light." in son[1]
    # başka bir kadın da varsa adsız kadın o olabilir
    son = cizilir(f"{usta} Second character: {dul} The depot door opens. An elderly woman stands in the light. Another woman waits outside. ||| {usta} Second character: {dul} The widow smiles.").split(" ||| ")[0]
    assert "An elderly woman stands in the light." in son


def test_yetmis_dorduncu_tur_es_adlar_ve_ikizler():
    """Benzetmeyle, malzemesiyle ve gövdesinin adıyla anılan eşya, ucundan çekilen battaniye, iri usta, yalnız "them" diye anılan ikizler (74. tur uydurma filmler, 1 Ocak)."""
    adam, kadin, kapi = ("A man in his thirties, wearing a yellow raincoat, black trousers and rubber boots. A flooded street at dawn.", "the old woman, a woman in her eighties with white hair, wearing a grey shawl and a long black dress.",
                         "Key object: the door, a wooden door painted green.")
    son = cizilir(f"{adam} {kapi} He pushes the green door in front of him like a raft. Rain whips his face. ||| {adam} Second character: {kadin} The old woman leans out. He lays her down on the wood. |||"
                  f" {adam} Second character: {kadin} He pulls the raft toward the church tower. The old woman holds a candle.").split(" ||| ")
    assert "He lays her down on the door." in son[1] and "He pulls the door toward the church tower." in son[2] and all(kapi in x for x in son)
    hekim, korucu, battaniye = ("A tall woman in her forties, wearing a green dress and brown boots. A muddy waterhole.",
                                "the ranger, a man in his fifties with glasses, wearing a khaki uniform and black boots.", "Key object: the blanket, a striped woven blanket.")
    son = cizilir(f"{hekim} Second character: {korucu} {battaniye} The ranger pushes the blanket under the branch. She digs with her hands. |||"
                  f" {hekim} Second character: {korucu} They pull at both ends, their heels digging into the ground. The ranger falls. ||| {hekim} Second character: {korucu} In the end the ranger laughs.").split(" ||| ")
    assert battaniye in son[1] and "They pull at both ends of the blanket" in son[1] and "blanket" not in son[2]
    kiz, usta, piskopos, heykel = ("A girl of ten, wearing a brown dress, a white apron and wooden clogs. A cathedral building site in the rain.",
                                   "the stonemason, a broad man in his forties with a dusty beard, wearing a grey tunic and brown boots.",
                                   "the bishop, a thin man in his sixties, wearing a purple robe and black shoes.", "Key object: the figure, a small stone angel with one broken wing.")
    son = cizilir(f"{kiz} {heykel} She picks up the small stone angel from the mud. The mason throws a beam onto the heap. She hides the figure under her shawl. |||"
                  f" {kiz} Second character: {usta} Third character: {piskopos} The bishop turns to the stonemason. The big man shakes his head and points at the girl. |||"
                  f" {kiz} Second character: {piskopos} The mason lifts her onto his shoulders. She sets the angel into the niche. The bishop folds his hands.").split(" ||| ")
    assert "She picks up the figure from the mud." in son[0] and "stonemason" in _kisiler(son[0]) and "The stonemason shakes his head" in k._es_adiyla(son[1], usta)
    assert set(_kisiler(son[2])) == {"bishop", "stonemason"} and heykel in son[2] and "sets the figure into the niche" in son[2]
    # ikisi de iri ise "the big man" hangisi bilinmez
    iri = piskopos.replace("a thin man in his sixties", "a stout man in his sixties")
    film = cizilir(f"{kiz} She picks up the angel. ||| {kiz} Second character: {usta} Third character: {iri} The bishop turns to the stonemason. The big man shakes his head and points at the girl.").split(" ||| ")
    assert "The big man shakes his head" in k._es_adiyla(film[1], usta)
    nine, ikizler, tren = ("A grandmother in her seventies, wearing a purple cardigan, a long grey skirt and brown shoes. A cozy attic with trunks and old toys.",
                           "the twins, two boys of six with red curly hair, wearing green sweaters, jeans and socks.", "Key object: the train, a tin toy train with a red engine.")
    son = cizilir(f"{nine} Second character: {ikizler} The twins pull at the lid. She winds up the red engine with a tiny key. ||| {nine} Second character: {ikizler} The toy runs under the cupboard. Both boys crawl after it. |||"
                  f" {nine} {tren} She sits between them on the floor, an arm around each. The train circles around their legs.").split(" ||| ")
    assert all(tren in x and _kisiler(x) == ["twins"] for x in son) and "winds up the toy train" in son[0] and "The toy train runs under the cupboard." in son[1]


@pytest.mark.parametrize("tarif, olay, beklenen", [
    ("the rusty baseball bat, a heavy, arm-long iron baseball bat with deep orange rust.", "The heavy iron bat strikes the ball.", "The heavy iron bat strikes the ball."),
    ("the lighthouse lens, a massive, multi-layered glass lighthouse lens with heavy brass frames.", "The massive glass structure groans.", "The massive glass structure groans."),
    ("the medicine, a small dark brown leather pouch, worn at the edges.", "The light hits the strap of the pouch.", "The light hits the strap of the medicine pouch."),
    ("the violin, an unfinished violin without strings.", "He stretches the strings over the bridge.", "He stretches the strings over the violin's small wooden bridge."),
    ("the ladder, a tall wooden ladder.", "In the end only the roof is still red.", "In the end only the roof is still red."),
])
def test_esyanin_sifati_adi_sayilmaz(tarif, olay, beklenen):
    """Virgülden önceki sıfat eşyanın adı sanılıp "the rusty baseball bat iron bat" yazıyordu; kabın sözü kalır, "without strings" diye tarif edilen kemana "the strings" denmez (gerçek bot metinleri, 1 Ocak)."""
    adam = "A man in his forties, wearing a grey shirt, blue trousers and brown boots. A dusty yard."
    ad = tarif.split(",")[0]
    assert beklenen in cizilir(f"{adam} Key object: {tarif} He holds {ad} with both hands. ||| {adam} {olay} He breathes out. ||| {adam} Key object: {tarif} He puts down {ad}.").split(" ||| ")[1]


def test_yetmis_besinci_tur_yabanci_dev_ve_kagit():
    """Gagasındaki kâğıt, rengiyle anılan kuş, adsız gelen yolcu, tezgâhın ardındaki dev, kenarından tutulan teker, askısı bağlanan çan (75. tur uydurma filmler, 1 Ocak)."""
    postaci, papagan, mektup = ("A postman in his forties, wearing a navy blue jacket, grey trousers and black leather shoes. A steep cobbled lane.",
                                "the parrot, a green parrot with a yellow head.", "Key object: the letter, a cream envelope with a red stamp.")
    son = cizilir(f"{postaci} Second character: {papagan} {mektup} The parrot snatches the letter from his fingers. He stretches. ||| {postaci} Second character: {papagan} The bird steps sideways, the paper in its beak. He waits. |||"
                  f" {postaci} {mektup} He reads the letter and smiles. The green bird preens its wing.").split(" ||| ")
    assert mektup in son[1] and "The parrot steps sideways, the letter in its beak." in son[1] and "The parrot preens its wing." in son[2] and _kisiler(son[2]) == ["parrot"]
    coban, yolcu, kuzu, can = ("A shepherd girl of twelve, wearing a brown wool vest, a red skirt and leather shoes. A high mountain meadow under storm clouds.",
                               "the traveler, a tall man in his thirties with a short brown beard, wearing a long grey coat and muddy boots.",
                               "the lamb, a white lamb with a black ear.", "Key object: the bell, a small bronze sheep bell on a leather strap.")
    film = (f"{coban} Second character: {kuzu} The lamb stands on a rock. A stranger in a long coat leans against the hut. |||"
            f" {coban} Second character: {yolcu} Third character: {kuzu} {can} She lifts the lamb. The traveler takes the bell from his pocket. |||"
            f" {coban} Second character: {kuzu} She ties the strap around the lamb's neck.")
    son = cizilir(film).split(" ||| ")
    assert "The traveler leans against the hut." in son[0] and set(_kisiler(son[0])) == {"lamb", "traveler"} and can in son[2] and "the strap of the bell around the lamb's neck" in son[2]
    # giysisi uymayan yabancı o değildir
    assert "A stranger in a red cape leans" in cizilir(film.replace("in a long coat", "in a red cape")).split(" ||| ")[0]
    cocuk, demirci, teker = ("A boy of eleven, wearing a beige shirt, brown shorts and sandals. A dusty village square.", "the blacksmith, a huge bald man in his fifties with a burn scar, wearing a leather apron, a dark tunic and boots.",
                             "Key object: the wheel, an old wooden cart wheel with a cracked rim.")
    son = cizilir(f"{cocuk} Second character: {demirci} {teker} The boy rolls the wheel into the blacksmith's stall. ||| {cocuk} Second character: {demirci} The blacksmith grabs the rim with one hand.").split(" ||| ")[1]
    assert teker in son and "grabs the rim of the wheel with one hand" in son
    dev = f"{cocuk} Second character: {demirci} The giant rises slowly behind the anvil."
    assert "The blacksmith rises slowly behind the anvil." in k._es_adiyla(dev, demirci) and "A giant rises" in k._es_adiyla(dev.replace("The giant", "A giant"), demirci)
    tayfa = "the deckhand, a lanky boy of seventeen with black curly hair, wearing a yellow jacket, jeans and boots."
    kaptan = "A woman in her thirties, wearing a white sweater, orange trousers and green rubber boots. A trawler deck."
    assert "The deckhand waves." in k._es_adiyla(f"{kaptan} Second character: {tayfa} The young man waves.", tayfa)
    assert "The young man waves." in k._es_adiyla(f"{kaptan} Second character: {tayfa} Third character: the mate, a young man with a beard, wearing a blue coat. The young man waves.", tayfa)
    comlekci, vazo = "A woman in her sixties, wearing a blue shirt, grey trousers and boots. A pottery workshop.", "Key object: the vase, a tall white clay vase with a narrow neck."
    son = cizilir(f"{comlekci} {vazo} She slides the vase into the kiln. ||| {comlekci} She turns the finished piece in the morning light.").split(" ||| ")[1]
    assert vazo in son and "She turns the finished vase in the morning light." in son
    # adı aynı cümlede geçen eşyanın parçası parça olarak kalır
    bicak = "Key object: the knife, a short folding knife with a wooden handle."
    assert "She draws the knife and slides the blade under the mesh." in cizilir(f"{kaptan} {bicak} She draws the knife and slides the blade under the mesh. ||| {kaptan} She waits. ||| {kaptan} {bicak} She folds the knife.")


@pytest.mark.parametrize("bas, esya, olay, beklenen", [
    ("A page boy of nine, wearing a green tunic, brown tights and leather shoes. A castle armory.", "the helmet, a dented steel helmet with a red plume.", "The knight picks up the headpiece.", "The knight picks up the helmet."),
    ("A page boy of nine, wearing a green tunic, brown tights and leather shoes. A castle armory.",
     "the helmet, a dented steel helmet with a red plume.", "She lifts the visor with one finger.", "She lifts the visor of the helmet with one finger."),
    ("A page boy of nine, wearing a green tunic, brown tights and leather shoes. A castle armory.", "the helmet, a dented steel helmet with a red plume.", "He sets the heavy thing on a stool.", "He sets the helmet on a stool."),
    ("A stonecutter in his thirties, wearing a white linen kilt and sandals. A half-built pyramid.", "the chisel, a bronze chisel with a worn tip.", "He drives the bronze into the stone.", "He drives the chisel into the stone."),
    ("A stonecutter in his thirties, wearing a white linen kilt and sandals. A half-built pyramid.", "the chisel, a bronze chisel with a worn tip.", "He puts down his tool and stands up.", "He puts down his chisel and stands up."),
    ("A mountain biker in her twenties, wearing a purple helmet, a grey jersey, black shorts and sneakers. A forest trail.",
     "the bike, a bright orange mountain bike.", "She yanks the handlebars to the side.", "She yanks the handlebars of the bike to the side."),
    ("A mountain biker in her twenties, wearing a purple helmet, a grey jersey, black shorts and sneakers. A forest trail.", "the bike, a bright orange mountain bike.", "He pushes the orange machine along.", "He pushes the bike along."),
    ("A calligrapher in her seventies, wearing a grey kimono and straw sandals. A studio with paper screens.", "the scroll, a long white paper scroll.", "The brush touches the paper.", "The brush touches the scroll."),
    ("A mother in her thirties, wearing a yellow nightshirt, grey trousers and wool socks. A bedroom.", "the blanket, a soft knitted blue blanket.", "Her hand rests on the blue wool.", "Her hand rests on the blanket."),
    ("A widow in her sixties, wearing a black dress and black shoes. A narrow clock shop.",
     "the pocket watch, an old silver pocket watch on a chain.", "She opens the silver case with her thumbnail.", "She opens the silver case of the pocket watch with her thumbnail."),
])
def test_ilk_sahnede_parcasiyla_anilan_esya(bas, esya, olay, beklenen):
    """Adı daha anılmamış ilk sahnede parçası, malzemesi ya da başka bir sözle geçen ana eşya da tarifiyle gelir (76. tur uydurma filmler, 1 Ocak)."""
    ad = esya.split(",")[0]
    ilk, son = cizilir(f"{bas} {olay} A lamp glows. ||| {bas} Key object: {esya} {ad[0].upper()}{ad[1:]} lies on the ground. ||| {bas} Somebody waits.").split(" ||| ")[:2]
    assert beklenen in ilk and f"Key object: {esya}" in ilk and cizilir(ilk + " ||| " + son).split(" ||| ")[0] == ilk


def test_cinsi_listede_olmayan_kopek_ve_kara_dev():
    """"The Newfoundland races ahead", "The black giant shakes himself" (fener bekçisi, 1 Ocak): film tek köpeğini tanımıyordu."""
    bas, kopek = "A lighthouse keeper in his fifties, wearing a navy coat, dark trousers and rubber boots. A rocky shore.", "the dog, a big black Newfoundland dog."
    son = cizilir(f"{bas} The Newfoundland races ahead and barks at the waves. ||| {bas} Second character: {kopek} The dog leaps into the water. ||| {bas} He adds a log to the fire. The black giant shakes himself.").split(" ||| ")
    assert "The dog races ahead" in son[0] and "The dog shakes himself." in son[2] and all(_kisiler(x) == ["dog"] for x in son)
    # filmde gerçek bir dev varsa o değildir
    assert "The black giant shakes" in cizilir(f"{bas} Second character: {kopek} The dog barks at a giant. ||| {bas} The black giant shakes himself.")


_ONUN = "Gemi: The deck of an old wooden sailing ship on a calm green sea at sunset."


@pytest.mark.parametrize("bas, yan, olay, olan", [
    ("An old elephant with grey wrinkled skin and one broken tusk.", "Second character: The meerkat, a small meerkat with sandy brown fur.",
     "The little scout hides behind a big ear.", "The meerkat hides behind a big ear."),
    ("An old elephant with grey wrinkled skin and one broken tusk.", "Second character: The lion, a young lion with a short golden mane.",
     "The young cat lifts his paw.", "The lion lifts his paw."),
    (_ADAM.format("firefighter"), "Second character: The cat, a white Persian cat with blue eyes.", "The Persian hisses at his glove.", "The cat hisses at his glove."),
    (_ADAM.format("firefighter"), "Second character: The cat, a white Persian cat with blue eyes.", "He carries the small pet down the stairs.", "He carries the cat down the stairs."),
])
def test_takma_adiyla_anilan_hayvan(bas, yan, olay, olan):
    """ "the little scout", "the young cat", "the Persian" (77. tur, 1 Ocak): yalnız birine uyan söz hayvanın adıyla yazılır."""
    ad = yan.split("The ")[1].split(",")[0]
    film = " ||| ".join(f"{bas} {yan} The {ad} looks around. {olay if i == 1 else f'The {ad} yawns.'} The air is warm. Wide shot, eye-level, static shot." for i in range(3))
    yeni = cizilir(film).split(" ||| ")
    assert olan in yeni[1] and olay not in yeni[1], yeni[1]


def test_takma_ad_iki_hayvana_uyuyorsa_kalir():
    film = " ||| ".join("An old elephant with grey wrinkled skin. Second character: The meerkat, a small meerkat with sandy fur. Third character: The mouse, a tiny grey mouse. "
                        "The meerkat and the mouse look around. The little scout hides behind a big ear. Wide shot, eye-level, static shot." for _ in range(3))
    assert "The little scout hides" in cizilir(film)


def test_adi_gecmeyen_yasli_adam_tarifi_yazilan_babadir():
    """ "The groom carries an old man on his back" (77-7, 1 Ocak): babanın tarifi o sahnedeyse yaşlı adam odur."""
    bas = _KADIN.format("bride")
    damat, baba = "Second character: The groom, a man in his early thirties with a short dark beard, wearing a soaked black suit and black shoes.", \
        "Third character: The father, an elderly man in his seventies with white hair, wearing a grey suit and brown shoes."
    film = " ||| ".join([f"{bas} She turns the ring between her fingers. Wide shot, eye-level, static shot.",
                         f"{bas} {damat} {baba} The groom carries an old man on his back. Wide shot, eye-level, static shot.",
                         f"{bas} {baba} He sets her father down on the front bench and falls to his knees. She runs to them. Wide shot, eye-level, static shot.",
                         f"{bas} {damat} {baba} The father takes the groom by the hand. Wide shot, eye-level, static shot."])
    yeni = cizilir(film).split(" ||| ")
    assert "The groom carries the father on his back." in yeni[1], yeni[1]
    assert "character: The groom" in yeni[2], yeni[2]          # babayı indiren damattır, sahnede durur
    resim = film.replace("The groom carries an old man on his back.", "The groom draws an old man on the wall.")
    assert "draws an old man" in cizilir(resim)


_COBAN = "A shepherd boy of ten, skinny, shaggy blond hair, grey eyes, wearing a brown sheepskin vest, a linen shirt, patched trousers and leather sandals. A mountain pasture above the clouds at dawn in ancient times."
_DEDE = "Second character: the grandfather, a bent man in his eighties with a long white beard, wearing a grey wool cloak, a brown tunic and sandals."
_YARALI_ASKER = "character: the soldier, a broad man in his thirties with a scar on his chin, wearing a bronze breastplate, a red cloak and high sandals."


def test_yarali_savasci_sonraki_sahnedeki_askerdir():
    """Borazan çalan çoban çocuk (78-2, 1 Ocak): "A wounded warrior" ve "The old shepherd" karede tarifsizdi, yaradaki kol dedenin sanılıyordu."""
    film = " ||| ".join([f"{_COBAN} {_DEDE} The boy blows into the horn. His grandfather chuckles. Wide shot, eye-level, static shot.",
                         f"{_COBAN} {_DEDE} A wounded warrior staggers up the slope and sinks to his knees. The grandfather catches him by the shoulders. Wide shot, eye-level, static shot.",
                         f"{_COBAN} Second {_YARALI_ASKER} The soldier points down at the valley. Wide shot, eye-level, static shot.",
                         f"{_COBAN} Second {_YARALI_ASKER} The soldier kneels before the boy. The old shepherd wipes his eyes. Wide shot, eye-level, static shot."])
    yeni = cizilir(film).split(" ||| ")
    assert "The wounded soldier staggers up the slope" in yeni[1] and "the soldier, a broad man" in yeni[1]
    assert "The grandfather wipes his eyes." in yeni[3] and "the grandfather, a bent man" in yeni[3]
    baska = film.replace("The old shepherd", "An old shepherd")
    assert "An old shepherd wipes" in cizilir(baska)


def test_hukumdar_kraldir():
    asci = "A royal cook in her fifties, plump, chestnut hair under a white linen cap, wearing a brown woolen dress, a white apron and wooden clogs. A huge medieval castle kitchen."
    kral = "Second character: the king, a tall man in his forties with a dark beard, wearing a purple robe, a golden crown and black boots."
    film = " ||| ".join(f"{asci} {kral if i == 2 else ''} {'The ruler stands in the doorway.' if i == 1 else 'The king laughs.' if i else 'She stirs the soup.'} Wide shot, eye-level, static shot." for i in range(3))
    assert "The king stands in the doorway." in cizilir(film).split(" ||| ")[1]


def test_ilk_gorunen_ahtapot_ve_kolu():
    """ "Something orange moves", "One arm curls around her finger" (78-3, 1 Ocak): insan kolu çizilirdi."""
    bas = _KADIN.format("marine biologist")
    yan = "Second character: the octopus, a small orange octopus with curled arms."
    film = " ||| ".join([f"{bas} She steps from rock to rock. Something orange moves in a shrinking pool. Wide shot, eye-level, static shot.",
                         f"{bas} {yan} The octopus presses itself into a crack. One arm curls around her finger. Wide shot, eye-level, static shot.",
                         f"{bas} {yan} The octopus lets go. Wide shot, eye-level, static shot."])
    yeni = cizilir(film).split(" ||| ")
    assert yan in yeni[0] and "The octopus moves in a shrinking pool." in yeni[0]
    assert "One arm of the octopus curls around her finger." in yeni[1]
    assert "Something green moves" in cizilir(film.replace("Something orange", "Something green"))


def test_robotun_kutusu_ve_kolu_robotundur():
    """Teslimat robotu (78-4, 1 Ocak): "the white box" robotun taşıdığı bir kutu, "the metal hand" sahipsiz bir el çizdirirdi."""
    robot = "A delivery robot with a boxy white body, a round blue display face, two short arms and three wheels on each side. A steep old town in autumn rain."
    cocuk = "Second character: the boy, a boy of seven with black curly hair, wearing a yellow raincoat, blue jeans and red rubber boots."
    sahne = "The boy looks at the machine. One wheel grabs the edge and lifts the white box onto the next step. He pats the white lid."
    yeni = cizilir(" ||| ".join(f"{robot} {cocuk} {sahne if i == 1 else 'The boy waves at the robot.'} Wide shot, eye-level, static shot." for i in range(3))).split(" ||| ")[1]
    assert "looks at the robot." in yeni and "One wheel of the robot grabs the edge and lifts the robot onto the next step." in yeni and "pats the robot's white lid." in yeni
    dikis = cizilir(" ||| ".join(f"{robot} {cocuk} An old sewing machine stands on the left. The boy looks at the machine. He gives him a box. Wide shot, eye-level, static shot." for i in range(3)))
    assert "looks at the machine" in dikis


@pytest.mark.parametrize("esya, olay, olan", [
    ("the map, a hand-drawn paper map with red ink lines.", "The sheet sails through the air and lands on the lake.", "The map sails through the air"),
    ("the pie, a round golden pie with a pastry crown on top.", "The pastry steams between them.", "The pie steams between them."),
    ("the bucket, a yellow plastic bucket with a white handle.", "She climbs over the rocks with the full pail pressed to her belly.", "with the bucket pressed to her belly"),
    ("the horn, a curved ram's horn with a leather strap.", "She clutches the instrument to her chest.", "She clutches the horn to her chest."),
    ("the coat, an unfinished dark green wool coat with brass buttons.", "She pushes the fabric under the needle.", "She pushes the fabric of the coat under the needle."),
])
def test_yetmis_sekizinci_tur_esya_es_adlari(esya, olay, olan):
    bas, ad = _KADIN.format("cook"), esya.split(",")[0]
    film = " ||| ".join(f"{bas} {'' if i == 1 else f'Key object: {esya} '}{olay if i == 1 else f'She looks at {ad}.'} Wide shot, eye-level, static shot." for i in range(3))
    yeni = cizilir(film).split(" ||| ")[1]
    assert olan in yeni and f"Key object: {esya}" in yeni, yeni


def test_ciplak_yumrukla_vurana_eldiven_giydirilmez():
    bas = _KADIN.format("boxer")
    eldiven = "Key object: the gloves, a pair of cracked red leather boxing gloves. "
    film = " ||| ".join(f"{bas} {eldiven if i else ''}{'She looks at the gloves.' if i else 'She hits the bag with bare fists, her knuckles red.'} Wide shot, eye-level, static shot." for i in range(3))
    assert "bare fists, her knuckles" in cizilir(film)


_TAVSAN, _BAYKUS = "the hare, a white snow hare with black ear tips.", "the owl, a large grey owl with yellow eyes."


@pytest.mark.parametrize("bas, yanlar, olay, olan", [
    ("A red fox with a thick white-tipped tail and amber eyes.", [_TAVSAN, _BAYKUS], "The hunter creeps closer, belly in the snow.", "The fox creeps closer, belly in the snow."),
    ("A red fox with a thick white-tipped tail and amber eyes.", [_TAVSAN, _BAYKUS], "The great bird dives with open claws.", "The owl dives with open claws."),
    ("A red fox with a thick white-tipped tail and amber eyes.", [_TAVSAN], "The white one thumps its hind leg.", "The hare thumps its hind leg."),
])
def test_avci_buyuk_kus_ve_beyaz_olan(bas, yanlar, olay, olan):
    """Yalnız hayvanlı film (79-4, 1 Ocak): "The hunter" kareye bir insan avcı koyardı."""
    tarif = " ".join(f"{s} character: {y}" for s, y in zip(("Second", "Third"), yanlar))
    film = " ||| ".join(f"{bas} {tarif} {olay if i == 1 else 'The fox looks at the hare.'} Wide shot, eye-level, static shot." for i in range(3))
    assert olan in cizilir(film).split(" ||| ")[1]


def test_avci_insan_olan_filmde_kalir():
    film = " ||| ".join("A red fox with a thick tail. Second character: the man, an old man in his sixties, wearing a green coat and brown boots. The hunter creeps closer. Wide shot, eye-level, static shot." for _ in range(3))
    assert "The hunter creeps closer" in cizilir(film)


def test_yenisi_alinan_kopan_teldir():
    """ "turns the peg. It snaps ... He takes a new one" (79-7, 1 Ocak): yeni burgu değil yeni tel."""
    bas = _ADAM.format("violin maker")
    film = " ||| ".join(f"{bas} {'He stretches the first string over the bridge and turns the peg. It snaps and whips across his hand. He takes a new one from the drawer.' if i == 1 else 'He smiles.'} Medium shot." for i in range(3))
    assert "takes a new string from the drawer" in cizilir(film)


def test_vikingin_kizinin_filminde_viking_babasidir():
    kiz = "A Viking girl of twelve, strong, freckled fair skin, two thick red braids, wearing a brown leather tunic, woolen trousers and fur boots. A stormy beach under black cliffs in the Viking age."
    baba = "Second character: the father, a huge man in his forties with a braided red beard, wearing a chainmail shirt, brown trousers and leather boots."
    film = " ||| ".join(f"{kiz} {'' if i == 1 else baba} {'The Viking lifts the girl onto his shoulders.' if i == 1 else 'The father looks at his daughter.'} Wide shot, eye-level, static shot." for i in range(3))
    yeni = cizilir(film).split(" ||| ")[1]
    assert "The father lifts the girl onto his shoulders." in yeni and "the father, a huge man" in yeni
    assert "A Viking steps out" in cizilir(film.replace("The Viking lifts the girl onto his shoulders.", "A Viking steps out of the ship. The Viking laughs."))


@pytest.mark.parametrize("esya, olay, olan", [
    ("the flashlight, a heavy black metal flashlight.", "The torch flickers and dies.", "The flashlight flickers and dies."),
    ("the flashlight, a heavy black metal flashlight.", "The beam flares up again.", "The beam of the flashlight flares up again."),
    ("the tomato, a single ripe red tomato on a green vine.", "Her nose almost touches the red fruit.", "Her nose almost touches the tomato."),
    ("the wok, a large blackened iron wok.", "The pan tilts toward the flames.", "The wok tilts toward the flames."),
    ("the axe, a short iron axe with a carved handle.", "She rams the weapon into the sand.", "She rams the axe into the sand."),
])
def test_yetmis_dokuzuncu_tur_esya_es_adlari(esya, olay, olan):
    bas, ad = _KADIN.format("watchman"), esya.split(",")[0]
    film = " ||| ".join(f"{bas} {'' if i == 1 else f'Key object: {esya} '}{olay if i == 1 else f'She looks at {ad}.'} Wide shot, eye-level, static shot." for i in range(3))
    yeni = cizilir(film).split(" ||| ")[1]
    assert olan in yeni and f"Key object: {esya}" in yeni, yeni


def test_tahtaya_kalemle_yazilmaz():
    """Köy okulu (80-0, 1 Ocak): kara tahtaya kurşun kalemle yazdırılıyordu; "a stub", "the pupil" kalem ve çocuktur."""
    bas = _KADIN.format("village teacher")
    cocuk = "Second character: the boy, a thin boy of nine with a shaved head, wearing a torn brown sweater, grey trousers and rubber shoes."
    kalem = "Key object: the pencil, a short yellow pencil with a chewed end."
    film = " ||| ".join([f"{bas} {cocuk} {kalem} She writes on the blackboard. The boy looks at the pencil. Wide shot, eye-level, static shot.",
                         f"{bas} {cocuk} He holds a stub so short that it slips from his fingers. Wide shot, eye-level, static shot.",
                         f"{bas} The pupil stands on tiptoe at the blackboard and writes a big word. Wide shot, eye-level, static shot."])
    yeni = cizilir(film).split(" ||| ")
    assert "writes on the blackboard." in yeni[0]
    assert "He holds the pencil so short" in yeni[1] and kalem in yeni[1]
    assert "The boy stands on tiptoe" in yeni[2] and "the boy, a thin boy of nine" in yeni[2] and "with the pencil" not in yeni[2]


def test_kirlangic_bros_kus_diye_anilir():
    bas = _ADAM.format("goldsmith")
    bros = "Key object: the brooch, a golden brooch shaped like a swallow with a blue stone."
    film = " ||| ".join(f"{bas} {bros if i != 1 else ''} {'He turns the bird toward the lamp.' if i == 1 else 'He looks at the brooch.'} A real swallow darts past the window. Medium shot." for i in range(3))
    yeni = cizilir(film).split(" ||| ")[1]
    assert "turns the brooch toward the lamp" in yeni and bros in yeni and "A real swallow darts past" in yeni


def test_ejderhaya_yaratik_dedeye_ihtiyar_denir():
    kiz = "Second character: the girl, a fearless girl of six with short brown hair, wearing a red dress, white socks and brown shoes."
    ejder = "A dragon with emerald green scales, a long tail and golden eyes. A misty mountain valley."
    film = " ||| ".join(f"{ejder} {kiz} {'The girl stands in front of the scaly beast. The creature yawns.' if i == 1 else 'The girl laughs.'} Wide shot, eye-level, static shot." for i in range(3))
    yeni = cizilir(film).split(" ||| ")[1]
    assert "in front of the dragon." in yeni and "The dragon yawns." in yeni
    dede = "A grandfather in his late seventies, white mustache, wearing a brown cardigan, corduroy trousers and brown shoes. A small train station."
    film = " ||| ".join(f"{dede} {kiz} {'The old railwayman drops onto his knees.' if i == 1 else 'The girl laughs.'} Wide shot, eye-level, static shot." for i in range(3))
    assert "The grandfather drops onto his knees." in cizilir(film)
    assert "An old railwayman waves" in cizilir(film.replace("The girl laughs.", "An old railwayman waves."))


def test_sari_ceketli_adam_sonraki_sahnedeki_balikcidir():
    bas = _KADIN.format("baker")
    yan = "Second character: the fisherman, a broad man in his late sixties with a white full beard, wearing a yellow oilskin coat, a knitted blue cap and high black boots."
    film = " ||| ".join([f"{bas} She stands on the pier. Wide shot, eye-level, static shot.", f"{bas} A man in a yellow coat stands at the oars, ice in his beard. Wide shot, eye-level, static shot.",
                         f"{bas} {yan} The fisherman climbs up the ladder. Wide shot, eye-level, static shot."])
    yeni = cizilir(film).split(" ||| ")[1]
    assert "The fisherman stands at the oars" in yeni and "the fisherman, a broad man" in yeni
    assert "A man in a red coat stands" in cizilir(film.replace("A man in a yellow coat", "A man in a red coat"))


def test_robot_kopegin_metal_sirti():
    bas = _KADIN.format("hacker")
    yan = "Second character: the robot, a knee-high robot dog with a grey metal body and one blue camera eye."
    film = " ||| ".join([f"{bas} {yan} The robot lies under the desk. Medium shot.", f"{bas} She unscrews the flap on the metal back. Medium shot.", f"{bas} The mechanical dog staggers to its feet. Medium shot."])
    yeni = cizilir(film).split(" ||| ")
    assert "on the robot's metal back" in yeni[1] and yan in yeni[1]
    assert "The robot staggers to its feet." in yeni[2] and yan in yeni[2]


def _seksen_bir(bas, tarif, *olaylar, hep="Wide shot, eye-level, static shot."):
    """Tarif yalnız adı geçen sahnede yazılır, gerçek botta olduğu gibi."""
    ad = re.match(r"[^:]*: the ([^,]+),", tarif)[1].split()[-1]
    return cizilir(" ||| ".join(f"{bas} {tarif + ' ' if re.search(rf'{ad}', x) else ''}{x} {hep}" for x in olaylar)).split(" ||| ")


def test_kizil_sacli_otostopcu_ve_motosikletin_parcalari():
    """Motorcu kadın (81-0, 1 Ocak): "the redhead" ve "the machine" diye anılınca ikisi de karede yoktu."""
    genc = "Second character: the hitchhiker, a lanky boy of sixteen with curly red hair and freckles, wearing a denim jacket, grey trousers and torn white sneakers."
    motor = "Key object: the motorcycle, a heavy black motorcycle with a chrome tank."
    yeni = _seksen_bir(_KADIN.format("biker"), genc, "The hitchhiker sits on the bench.", "The redhead stands up and holds out a bill.", "She throws him a helmet to the hitchhiker.")
    assert "The hitchhiker stands up" in yeni[1] and genc in yeni[1]
    yeni = _seksen_bir(_KADIN.format("biker"), motor, "She kneels beside the machine, oil on her knuckles.", "She swings her leg over the saddle and kicks the starter.", "The motorcycle races along the road.")
    assert "beside the motorcycle" in yeni[0] and motor in yeni[0]
    assert "the saddle of the motorcycle" in yeni[1] and motor in yeni[1]
    assert "over the saddle and" in cizilir(" ||| ".join(f"{_KADIN.format('rider')} She swings her leg over the saddle and rides off. {x}" for x in ("Medium shot.", "Wide shot.")))


def test_fidan_saksida_para_ve_kamera():
    fidan = "Key object: the seedling, a tiny green seedling in a clay pot."
    yeni = _seksen_bir(_KADIN.format("gardener"), fidan, "She picks up a clay pot and brushes off the dust.", "She hides the seedling behind her back.", "The girl pours water onto the little plant.")
    assert "picks up the seedling in its clay pot and" in yeni[0] and fidan in yeni[0]
    assert "onto the seedling" in yeni[2] and fidan in yeni[2]
    assert "picks up a clay pot" in _seksen_bir(_KADIN.format("gardener"), fidan, "She picks up a clay pot.", "She hides the seedling between the pots.")[0]
    para = "Key object: the coin, a large worn silver coin with a smooth rim."
    yeni = _seksen_bir(_ADAM.format("magician"), para, "He rolls a silver piece over his knuckles.", "The conjurer lays the coin in the small palm.", "He bites into a piece of silver cake.")
    assert "rolls the coin over his knuckles" in yeni[0] and para in yeni[0] and "a piece of silver cake" in yeni[2]
    kamera = "Key object: the camera, a black film camera on a wooden tripod."
    yeni = _seksen_bir(_ADAM.format("hunter"), kamera, "He stops in front of a black thing on three legs.", "He wipes the lens with his sleeve.", "The fallen camera blinks red.")
    assert "in front of the camera on three legs" in yeni[0] and "the lens of the camera" in yeni[1]
    pense = "Key object: the pliers, a pair of long red bolt pliers."
    assert "clamps the pliers around the wire" in _seksen_bir(_KADIN.format("vet"), pense, "She clamps the red tool around the wire.", "She slips the pliers into her belt.")[0]


def test_papagan_ve_iri_muhafiz_baska_sozle():
    """Saraydaki prens (81-3, 1 Ocak): "The macaw screeches and spreads the parrot's wings" iki kuş, "the giant" bir dev çizdirirdi."""
    bas = "A young prince of eleven, slight, dark wavy hair, wearing a turquoise silk tunic, white trousers and golden slippers. A palace balcony at night."
    kus = "Second character: the parrot, a scarlet macaw with blue wing tips and a long red tail."
    yeni = _seksen_bir(bas, kus, "The parrot perches on his shoulder.", "The macaw screeches and spreads its wings.", "The prince laughs.")
    assert "The parrot screeches and spreads its wings" in yeni[1] and kus in yeni[1]
    dev = "Second character: the guard, a huge guard in his forties with a black full beard, wearing a white turban, a crimson coat, wide black trousers and brown boots."
    yeni = _seksen_bir(bas, dev, "The guard bows.", "The giant lunges over the railing.", "The prince crouches. Far below, the big man searches with a torch.")
    assert "The guard lunges over the railing" in yeni[1] and dev in yeni[1]
    assert "the guard searches with a torch" in yeni[2]


def test_penguen_yavrusu_kus_diye_anilir():
    bas = "A small emperor penguin with fluffy grey down, a black head and a white face. A vast ice shelf."
    film = cizilir(f"{bas} The chick waddles across the snow. Wide shot. ||| {bas} The bird tilts its head. Medium shot. ||| {bas} A huge penguin calls. The chick runs toward its mother. Wide shot.").split(" ||| ")
    assert "The penguin waddles" in film[0] and "The penguin tilts its head" in film[1]
    assert "The chick runs toward its mother" in film[2]
    zurafa = "Second character: the giraffe, a young giraffe with pale brown patches and a wire snare around its leg."
    yeni = _seksen_bir(_KADIN.format("veterinarian"), zurafa, "The giraffe limps through the grass.", "The calf staggers to its feet.")
    assert "The giraffe staggers to its feet" in yeni[1] and zurafa in yeni[1]


def test_yesil_makine_robottur():
    bas = "A gardening robot with a rounded green metal body, two thin arms and a single amber eye. An abandoned greenhouse."
    kiz = "Second character: the girl, a pale girl of eight with a long black braid, wearing a blue raincoat, grey leggings and red rubber boots."
    yeni = _seksen_bir(bas, kiz, "The robot rolls between the beds.", "A girl in a blue raincoat climbs through the window frame.", "The green machine lowers its head. The girl laughs.")
    assert "The robot lowers its head" in yeni[2]


_KAPI_FILMI = ("A man in his late sixties, short white hair, wearing a long dark brown wool coat with a teal collar, dark gray trousers, sturdy brown leather boots. {yer} {ek}{olay} Medium wide shot, eye-level, static shot. "
               "Real live-action film frame.")
_SOKAK = "The ancient stone gate stands at the edge of a narrow cobblestone street in the old city, its massive arches dark gray with mossy green veins."
_KAPALI = "A huge wooden castle door with black iron bands fills its arch completely, up to the pointed top."


def _kapi_filmi(*olaylar, yer=_SOKAK, son_yer=None, ek=""):
    return cizilir(" ||| ".join(_KAPI_FILMI.format(yer=son_yer if son_yer and i == len(olaylar) - 1 else yer, olay=x, ek=ek) for i, x in enumerate(olaylar))).split(" ||| ")


def test_itilen_kent_kapisi_acilana_kadar_kapalidir():
    """cy4ya4ut (1 Ocak, 15:00): kapı açık kemer çizildi, adam kapı yerine torununu itti, sonraki sahnede kapı yoktu, açılan kapı başka bir kapıydı."""
    film = _kapi_filmi("He thrusts his shoulder against the massive stone gate. Dust drifts from the cracks.", "He shifts his grip as he leans harder, the teal collar catching light.",
                       "He finally feels the gate give way, a relieved smile spreads across his face. The gate now stands ajar, revealing a dark interior.",
                       son_yer="Inside the dim interior of the ancient gate, a narrow stone chamber with faint light.")
    assert all(f"{_SOKAK} {_KAPALI}" in s for s in film)
    assert "Inside the dim interior" not in film[2]
    assert "He leans hard into the shut wooden castle door, his back to the camera, his shoulder and both palms pressed flat on it. Dust drifts" in film[0]
    assert "as he leans hard into the shut wooden castle door, his back to the camera, his shoulder and both palms pressed flat on it, the teal collar" in film[1]
    assert all("Medium wide shot from behind" in s for s in film[:2]) and "from behind" not in film[2] and "leans hard" not in film[2] and "The huge wooden castle door in the arch stands half open." in film[2]


@pytest.mark.parametrize("olay", ["He leans against the massive stone gate and eats an apple.", "He walks through the massive stone gate.", "He pushes the heavy gate and it swings open.",
                                  "He looks at the massive stone gate. The gate opens slowly."])
def test_dayanilan_ya_da_acilan_kapi_zorlanmis_sayilmaz(olay):
    assert _KAPALI not in " ".join(_kapi_filmi(olay, "He sits down on a step."))


def test_torunuyla_kapiyi_iten_adam_arkadan_cekilir():
    """Yandan istenince ikisi yüz yüze durup el ele tutuştu (dört çizim); arkadan istenince ikisi de kapıya dönüp itti."""
    torun = "Second character: the grandson, a boy of about ten, messy brown hair, wearing a light blue shirt, dark denim shorts and grey canvas sneakers. "
    film = _kapi_filmi("He thrusts his shoulder against the massive stone gate, his grandson beside him bracing for the effort.", "The grandson cheers as the gate swings open.", ek=torun)
    assert "The man and the grandson stand side by side right at the shut wooden castle door with their backs to the camera" in film[0]
    assert "Medium wide shot from behind, eye-level, static shot" in film[0] and "Medium wide shot, eye-level" not in film[0] and "from behind" not in film[1]
    assert cizilir(" ||| ".join(film)).split(" ||| ") == film


def test_icine_girilen_kapinin_mekani_degismez():
    film = _kapi_filmi("He thrusts his shoulder against the massive stone gate.", "He feels the gate give way and steps inside.", son_yer="Inside the dim interior of the ancient gate, a narrow stone chamber with faint light.")
    assert "Inside the dim interior" in film[1]


def test_demir_kapi_kale_kapisi_olmaz():
    film = _kapi_filmi("He pushes hard against the rusty iron gate.", "He looks up.", yer="A narrow iron gate stands in a low garden wall.")
    assert "leans hard into the shut gate, his back to the camera" in film[0] and "castle" not in " ".join(film)


def test_sal_gibi_itilen_kapi_kapali_kapi_degildir():
    film = _kapi_filmi("He wades through the water and pushes the green door in front of him like a raft.", "He lays a blanket on the door.",
                       yer="A flooded village street at night.", ek="Key object: the door, a wooden door painted green. ")
    assert "leans hard into" not in " ".join(film)


def test_kitap_kapagina_uydurma_yazi_istenmez():
    kitap = "Key object: the history book, a thick leather-bound history book, deep maroon cover, {}, worn edges. "
    film = _kapi_filmi("He holds the book under his arm.", "He opens the book.", yer="A library at dusk.", ek=kitap.format("gold-embossed title"))
    assert all("deep maroon cover, gold-embossed border, worn edges" in s for s in film)
    assert "gold-embossed title" in _kapi_filmi("He reads the title on the book.", "He opens it.", yer="A library at dusk.", ek=kitap.format("gold-embossed title"))[0]
    tabela = "Key object: the sign, a wooden sign with white painted letters. "
    assert "white painted letters" in _kapi_filmi("He hangs up the sign.", "He steps back.", yer="A village shop.", ek=tabela)[0]


def test_denizaltidaki_tayfa_ve_kaptan_baska_sozle():
    """82-0 (1 Ocak): "The boy throws himself against the wheel", "The commander", "a brass thing" diye anılanların görseli ve tarifi sahneye gelmiyordu."""
    tayfa = "Second character: the sailor, a freckled young sailor of nineteen with short ginger hair, wearing a striped shirt, blue trousers and black boots."
    yeni = _seksen_bir(_ADAM.format("captain"), tayfa, "The sailor grips a pipe.", "The boy throws himself against the wheel of the valve.", "The commander pulls the youngster up by the wrist.")
    assert "The sailor throws himself" in yeni[1] and tayfa in yeni[1]
    assert "the sailor up by the wrist" in yeni[2]
    pusula = "Key object: the compass, a brass pocket compass with a cracked glass."
    yeni = _seksen_bir(_ADAM.format("captain"), pusula, "He pulls a brass thing from his pocket.", "He puts the compass on the table.")
    assert "pulls the compass from his pocket" in yeni[0] and pusula in yeni[0]


def test_dogum_yapan_filin_adi_anne():
    fil = "Second character: the elephant, a grey mother elephant with a torn left ear."
    yeni = _seksen_bir(_ADAM.format("zookeeper"), fil, "The elephant rumbles.", "The mother sways from foot to foot. The keeper waits.")
    assert "The elephant sways" in yeni[1] and fil in yeni[1]


def test_evcil_kopegin_tasmasi_her_sahnede_ayni():
    """cy4ya4ut (1 Ocak): paltonun turkuaz yakası yüzünden köpekte bir sahnede turkuaz tasma vardı, öbürlerinde yoktu."""
    kopek = "character: the dog, a loyal brown Labrador Retriever dog, short glossy fur"
    film = _kapi_filmi("He strokes the dog.", "He walks on with the dog.", ek=f"Third {kopek}. ").copy()
    film = cizilir(" ||| ".join([film[0], film[1].replace("Third", "Second")])).split(" ||| ")
    assert all(s.count("short glossy fur, with a plain brown leather collar around its neck.") == 1 for s in film)
    for baska in ("a stray brown dog, loyal eyes", "a loyal brown dog with a red collar"):
        assert "plain brown leather collar" not in _kapi_filmi("He strokes the dog.", "He walks on.", ek=f"Second character: the dog, {baska}. ")[0]


_INSAAT = "The courtyard of a half-built stone mosque in the sixteenth century, rough wooden scaffolding, piles of cut limestone on packed earth. A tall wooden crane stands on the left, the unfinished pointed arch rises on the right."


def test_eski_insaatin_vinci_kalastan_iskelesi_sirik():
    """1 Ocak provası: on altıncı yüzyıl inşaatına kafes kirişli çelik kule vinç ve boru iskele çizildi."""
    film = _kapi_filmi("He runs his palm over the crack.", "He looks up.", yer=_INSAAT)
    vinc = "A tall wooden hoist of tree trunks tied with rope, a hemp rope hanging from its pulley, stands on the left"
    assert all(vinc in s and "scaffolding of wooden poles tied with rope, piles of" in s for s in film)
    assert cizilir(" ||| ".join(film)).split(" ||| ") == film
    bugun = _INSAAT.replace("mosque in the sixteenth century", "school")
    assert "A tall wooden crane stands" in _kapi_filmi("He runs his palm over the crack.", "He looks up.", yer=bugun)[0]
    assert "A tall grey crane wades" in _kapi_filmi("He sits down.", "He looks up.", yer="An ancient marsh. A tall grey crane wades on the left.")[0]


def test_cami_kubbesi_ve_minaresiyle_yazilir():
    """Aynı prova: "stone mosque" tepesinde haç olan, üçgen alınlıklı bir kilise çizdirdi."""
    film = _kapi_filmi("He runs his palm over the crack.", "He looks up.", yer=_INSAAT)
    assert all(s.count("stone mosque with a stone dome and one minaret in the sixteenth century") == 1 for s in film)
    avlu = _kapi_filmi("He sits down.", "He looks up.", yer="An old mosque courtyard with a marble fountain.")
    assert "The courtyard of an old mosque with a stone dome and one minaret, with a marble fountain." in avlu[0]
    assert "mosque with a stone dome, one minaret and white walls" in _kapi_filmi("He sits down.", "He looks up.", yer="A small mosque with white walls.")[0]
    for ic in ("Inside a quiet mosque with a red carpet.", "The interior of an old mosque, soft light.", "A mosque with a blue dome."):
        assert "one minaret" not in _kapi_filmi("He sits down.", "He looks up.", yer=ic)[0]


def test_lakabiyla_anilan_hayvan_karede():
    """83. tur (1 Ocak): "The grey hunter", "The ring-tailed guest", "the white ball of fur", "the tiny friend" diye anılan hayvan karede yoktu, denetçi de kişileri saymıyordu."""
    kedi = "Second character: the cat, a thin grey cat with yellow eyes and a white chest."
    yeni = _seksen_bir(_ADAM.format("monk"), kedi, "The grey hunter leaps after a moth. The feline sits down.", "He turns one print into a flower, the next into a bird. The whiskered artist watches his hand.", "The cat yawns.")
    assert "The cat leaps after a moth. The cat sits down." in yeni[0] and kedi in yeni[0]
    assert "The cat watches his hand" in yeni[1] and kedi in yeni[1]
    yeni = _seksen_bir(_ADAM.format("monk"), kedi, "A grey hunter steps out of the trees.", "The grey hunter lowers his bow.", "The cat yawns.")
    assert "The grey hunter lowers his bow" in yeni[1]
    yavru = "Second character: the cub, a polar bear cub with black eyes and matted fur."
    yeni = _seksen_bir(_KADIN.format("hunter"), yavru, "The small bear sniffs at the fish.", "The white ball of fur squeezes in after her.", "The bear child runs. The cub squeaks.")
    assert "The cub sniffs" in yeni[0] and "The cub squeezes" in yeni[1] and "The cub runs" in yeni[2] and all(yavru in s for s in yeni)
    fare = "Second character: the mouse, a tiny brown mouse with large ears."
    yeni = _seksen_bir(_ADAM.format("watchmaker"), fare, "The mouse drags a key.", "He holds out his hand, and the tiny friend climbs onto it.", "The rodent waves.")
    assert "and the mouse climbs onto it" in yeni[1] and "The mouse waves" in yeni[2]


def test_ninenin_kisa_adi_kahramanindir():
    """83-5 (1 Ocak): "Nana hangs a hide over the entrance", "His granny lays her arm": kahramanın kendisi başkası sanılıp kişi, el ve ayak soruları düşüyordu."""
    nine = "An Inuit grandmother in her seventies, small, deeply wrinkled, wearing a sealskin parka, dark trousers and fur boots."
    torun = "Second character: the boy, a round-faced boy of eight with black hair, wearing a brown fur parka, dark trousers and fur boots."
    yeni = _seksen_bir(nine, torun, "The boy crawls in. Nana hangs a hide over the entrance.", "The boy waves. His granny lays her arm around his shoulders.", "The old lady holds the boy back by the hood.")
    assert "The grandmother hangs a hide" in yeni[0] and "The grandmother lays her arm" in yeni[1] and "The grandmother holds the boy" in yeni[2]
    yan = "Second character: the grandmother, a bent old woman in her eighties with white hair, wearing a black dress, a grey shawl and black shoes."
    yeni = _seksen_bir(_ADAM.format("walker"), yan, "An old lady at the window on the second floor does not look up.", "The grandmother opens the window.")
    assert "The grandmother at the window" in yeni[0] and yan in yeni[0]


def test_kahraman_isinin_oteki_adiyla_anilir():
    """83. tur (1 Ocak): "The showman lifts her", "The redbeard stands waist-deep", "The acrobat unbuckles his wooden legs"."""
    for bas, olay, beklenen in (("A carousel operator in his sixties, thin.", "The showman lifts her into the saddle.", "The operator lifts her"),
                                ("A Viking shipbuilder in his forties, braided red beard.", "The shipwright stops. The redbeard laughs.", "The shipbuilder stops. The shipbuilder laughs."),
                                ("A stilt walker in his twenties, wiry.", "The acrobat sits down.", "The stilt walker sits down."),
                                ("A medieval monk in his thirties, pale.", "The brother dips his quill. The scribe sighs.", "The monk dips his quill. The monk sighs.")):
        assert beklenen in k._kahraman_esi(f"{bas} {olay}")
    assert "The brother waves" in k._kahraman_esi("A medieval monk in his thirties. The brother waves.", "Second character: the brother, a man of thirty.")
    assert "The redbeard waves" in k._kahraman_esi("A cook with a red beard. The redbeard waves.", "Second character: the pirate, a man with a long red beard.")


def test_gelmemis_ucuncu_kisi_sahneye_yazilmaz():
    """84. tur (1 Ocak): mimar "The old master", "The builder" diye anılınca bot padişahı da sahneye yazıyordu; padişah finalden önce üç karede de çiziliyordu."""
    bas = "An old Ottoman architect in his late seventies, long white beard, wearing a white turban and a dark blue kaftan. A stone aqueduct in a green valley."
    cirak = "Second character: the apprentice, a boy of about ten, curly brown hair, wearing a beige linen shirt and brown trousers."
    padisah = "Third character: the sultan, a broad-shouldered man in his forties, short black beard, wearing a white turban with a red feather."

    def film(*olaylar, son="The architect, the apprentice and the sultan stand beside the bridge."):
        return cizilir(" ||| ".join(f"{bas} {cirak} {padisah} {x} Medium wide shot, eye-level, static shot." for x in (*olaylar, son))).split(" ||| ")
    yeni = film("The old master draws a line. The apprentice holds the paper. Worry tightens his brow.", "The boy slips on the wet planks. The builder grabs him by the vest.",
                "The architect waits beside the apprentice. Dust drifts behind them.")
    assert all("sultan" not in s and "the apprentice, a boy of about ten" in s for s in yeni[:3]) and "the sultan, a broad" in yeni[3]
    for olay in ("The apprentice looks up. The king raises his hand.", "The architect bows to him.", "All three walk along the river.", "The apprentice waves. A man steps out of the tent.",
                 "The apprentice straightens the red feather of his turban.", "He sets the cap on the architect's head. The apprentice laughs."):
        assert "the sultan, a broad" in film(olay)[0], olay
    ulak = "A Hittite messenger boy of about twelve, dark curls, wearing a short brown wool tunic. A stone gate."
    bekci = "Second character: the guard, a tall man in his thirties, wearing a bronze helmet and a grey tunic."
    kral = "Third character: the king, an old man with a grey beard, wearing a long white robe."
    yeni = cizilir(" ||| ".join(f"{ulak} {bekci} {kral} {x} Medium wide shot, eye-level, static shot." for x in (
        "The messenger runs up the road. Dust trails behind him. The sentry crosses his spear.", "The guard lifts the child. He shouts.", "The king bows his head."))).split(" ||| ")
    assert all("the king" not in s and "the guard, a tall man" in s for s in yeni[:2]) and "the king, an old man" in yeni[2]


def test_isiyle_anilan_dede_ve_gelmeyen_hayvan():
    """85. tur (1 Ocak): "The old shipwright" dededir, kaptan o sahnede yoktur; kılavuz suya girerken susamuru adı geçmeden çiziliyordu."""
    bas = "A shipyard carpenter's daughter of about nine, two brown braids, wearing a grey linen dress. A Roman harbor."
    dede = "Second character: the grandfather, a stooped man in his seventies with a bald head, wearing a brown wool tunic."
    kaptan = "Third character: the captain, a tall man in his forties with short grey hair, wearing a red cloak and a bronze breastplate."
    yeni = cizilir(" ||| ".join(f"{bas} {dede} {kaptan} {x} Medium wide shot, eye-level, static shot." for x in (
        "The old shipwright throws his shoulder under the beam.", "The old sailor waves.", "The girl, the grandfather and the captain stand on the deck. The officer bows."))).split(" ||| ")
    assert "the captain" not in yeni[0] and "the grandfather, a stooped man" in yeni[0] and "the captain, a tall man" in yeni[2]
    assert k._es_adiyla(f"{bas} {kaptan} The old shipwright throws his shoulder under the beam.", dede[18:]).endswith("The grandfather throws his shoulder under the beam.")
    bas = "A river guide in his forties, wiry, wearing a faded blue shirt. A wide jungle river."
    kadin, hayvan = "Second character: the photographer, a slim woman in her twenties, wearing a beige vest.", "Third character: the otter, a giant otter with wet dark fur."
    yeni = cizilir(" ||| ".join(f"{bas} {kadin} {hayvan} {x} Medium wide shot, eye-level, static shot, {y}." for x, y in (
        ("The guide wades into the water. The young woman screams.", "both of them whole in the frame"), ("The photographer points. Its tail slaps the water.", "both of them whole in the frame"),
        ("The boatman pulls the photographer back. The sleek swimmer dives.", "all three whole in the frame"), ("The guide pulls out the thorn.", "static camera")))).split(" ||| ")
    assert "the otter" not in yeni[0] and all("the otter" in s for s in yeni[1:]) and "The otter dives" in yeni[2]
    assert "The guide pulls" in k._kahraman_esi(f"{bas} The boatman pulls the photographer back.")


def test_kahraman_ninesi_ve_ceketinin_rengiyle_anilir():
    """85. tur (1 Ocak): "Grandma holds the doll", "The woman in orange throws herself flat", "under the man's boots" diyen sahnelerde denetçi kişileri saymıyor, dağcı karede olmuyordu."""
    terzi = "A retired seamstress in her eighties, white hair in a loose bun, wearing a lilac housedress. A sunny kitchen."
    bebek = "Key object: the doll, a small rag doll with one button eye."
    yeni = _seksen_bir(terzi, bebek, "The seamstress picks up the doll.", "Grandma holds the toy up to the light.", "The old lady sits the ragdoll on the windowsill.")
    assert "The seamstress holds the" in yeni[1] and "sits the doll on" in yeni[2] and "ragdoll cat" not in yeni[2]
    dagci = "Second character: the hiker, a chubby man in his fifties with a grey beard, wearing a green rain jacket and brown shorts."
    kadin = "A mountain rescuer in her thirties, freckled face, wearing an orange jacket and a white helmet. A rock ledge."
    yeni = _seksen_bir(kadin, dagci, "The hiker clings to the rock.", "The ledge breaks away under the man's boots. The woman in orange grabs his wrist.", "She smiles.")
    assert "under the hiker's boots. The rescuer grabs his wrist" in yeni[1] and "the hiker, a chubby man" in yeni[1]
    assert "the man's boots" in _seksen_bir(kadin, dagci, "The hiker waves.", "A man sits on the ledge. Snow covers the man's boots.", "She smiles.")[1]


def test_gorme_engelli_mimar_ve_bekci_oteki_adiyla():
    """84. tur (1 Ocak): "The blind man smiles", "The builder kneels", "The sentry crosses his spear" diyen sahnede o kişi yoktu."""
    baba = "Second character: the father, a thin man in his sixties with clouded blind eyes, wearing a grey robe."
    assert "The father smiles" in _seksen_bir(_KADIN.format("painter"), baba, "The father sits.", "The blind man smiles.", "He takes the father's hand.")[1]
    for bas, olay, beklenen in (("An Ottoman architect in his seventies.", "The builder kneels.", "The architect kneels."), ("A galley slave in his twenties.", "The rower looks up.", "The slave looks up."),
                                ("A Hittite messenger boy of about twelve.", "The runner points at the smoke.", "The messenger points at the smoke.")):
        assert beklenen in k._kahraman_esi(f"{bas} {olay}")


def test_yan_kisi_cocugu_ve_rengiyle_anilir():
    """83. tur (1 Ocak): "His boy drags a plank", "the youth", "The lad", "The guy in white" diye anılan yan kişi sahneye tarifiyle gelmiyordu."""
    ogul = "Second character: the son, a lanky boy of thirteen with straight blond hair, wearing a blue wool tunic, brown trousers and brown leather shoes."
    yeni = _seksen_bir(_ADAM.format("shipbuilder"), ogul, "His boy drags a plank through the snow.", "The son raises the axe.", "The lad climbs to the dragon head.")
    assert "The son drags a plank" in yeni[0] and "The son climbs" in yeni[2] and all(ogul in s for s in yeni)
    surucu = "Second character: the driver, a slim man in his thirties with a dark goatee, wearing a white racing suit and white boots."
    yeni = _seksen_bir(_KADIN.format("mechanic"), surucu, "The racer pulls off his helmet.", "The guy in white jumps out.", "The driver laughs.")
    assert "The driver pulls off" in yeni[0] and "The driver jumps out" in yeni[1] and all(surucu in s for s in yeni)


def test_eldeki_alet_ve_sey_esyanin_kendisidir():
    """83-3, 83-1 (1 Ocak): "She shakes the orange tool", "She throws the thing aside", "swings the blade into a beam": eşyanın fotoğrafı ve tarifi sahneye gelmiyordu."""
    tabanca = "Key object: the wheel gun, a heavy orange air gun with a black hose."
    yeni = _seksen_bir(_KADIN.format("mechanic"), tabanca, "She presses the gun onto the nut.", "She shakes the orange tool.", "She throws the thing aside.")
    assert "shakes the wheel gun" in yeni[1] and "throws the wheel gun aside" in yeni[2] and all(tabanca in s for s in yeni)
    balta = "Key object: the axe, a broad iron axe with a carved ash handle."
    yeni = _seksen_bir(_ADAM.format("shipbuilder"), balta, "He swings the blade into a beam.", "He lifts the axe.")
    assert "swings the axe into a beam" in yeni[0] and balta in yeni[0]


def test_karga_paltonun_icine_alininca_palto_ustunde_kalir():
    """Korkuluk filmi (1 Ocak): paltosunu kargaya sarınca çıkarmış sayılıyor, sahne onu paltosuz istiyordu."""
    korkuluk, karga = "A scarecrow with a burlap face, wearing a long brown coat, a straw hat and black trousers.", "the crow, a small black crow with a bent wing."
    assert k.cikardigi(korkuluk, karga, "The scarecrow wraps its coat around the crow.") == []
    assert k.cikardigi(korkuluk, karga, "He takes off his coat and wraps it around the crow.") == ["coat"]
    assert k.cikardigi(korkuluk, "the girl, a girl of eight with braids, wearing a white dress.", "He wraps his coat around the girl.") == ["coat"]


def test_finalde_biten_kemer_bitmis_yazilir():
    """Yapı ustası ve çırağı (1 Ocak provası): "stand under the finished arch" finalinde dünya cümlesi "the unfinished pointed arch" diyordu."""
    bas = "An old master builder in a white turban. A tall tripod stands on the left, the unfinished pointed arch rises on the right. A half-built stone mosque."
    assert "the finished pointed arch rises" in k.biten_yapi(bas, "They stand under the finished arch.") and "A half-built stone mosque" in k.biten_yapi(bas, "They stand under the finished arch.")
    assert "A completed stone mosque" in k.biten_yapi(bas, "The sun rises behind the completed mosque.")
    assert k.biten_yapi(bas, "He looks at the unfinished arch. He holds the finished bowl in his hands.") == bas
    assert "the finished pointed arch" in k.sahne_promptu(bas, "They stand under the finished arch. Wide shot, eye-level, static shot.", "Real live-action film frame.")


def test_evladin_tarifi_kendisiyle_baslar():
    """86. tur (1 Ocak): "A Cappadocian potter's son of about ten" diye başlayan tarifte "the boy" başkası sanılıyor, tüccar gelmediği sahnelerde de çiziliyordu."""
    yeni = cizilir("A Cappadocian potter's son of about ten, lean, wearing a linen shirt. A cave workshop. The boy kicks the wheel. Medium shot. ||| "
                   "A Cappadocian potter's son of about ten, lean, wearing a linen shirt. A cave workshop. He grins. Medium shot.")
    assert all(s.startswith("A boy of about ten, a Cappadocian potter's son, lean") for s in yeni.split(" ||| ")) and cizilir(yeni) == yeni
    assert evladin_yasi("A king's daughter, nine years old, wearing a red dress. A hall. She sings.") == "A girl, nine years old, a king's daughter, wearing a red dress. A hall. She sings."
    ulak = "A young Inca messenger of about thirteen, wiry, wearing a red tunic. A rope bridge."
    assert evladin_yasi(f"{ulak} The messenger hangs the cord around his neck. ||| {ulak} The boy crawls forward.").count("messenger boy of about thirteen") == 2
    for ayni in (f"{ulak} Mist rises.", "A farmer's son of about forty, wearing a coat. A barn. He sits.", "A baker's son of few words, wearing a coat. A barn.", "A young woman of seventeen, wearing a coat. A barn. He sits."):
        assert evladin_yasi(ayni) == ayni


def test_evlat_kahraman_isiyle_ve_yakiniyla_anilir():
    """86. ve 87. tur (1 Ocak): "The little baker curtsies", "the pastry cook catches it", "Her uncle heaves himself aboard", "The old keeper", "the tramway veteran" başkası sanılıyor, kişi soruları düşüyordu."""
    kiz = "A Viennese pastry cook's daughter of eleven, blue eyes, wearing a pink dress. A palace kitchen."
    baba = "Second character: the father, a stout man in his forties with a brown mustache, wearing a white jacket, white trousers and black shoes."
    yeni = _seksen_bir(kiz, baba, "The daughter sets a violet on the cake.", "The pastry cook catches the plate with his bare hands.", "The father takes a bite. The little baker curtsies.")
    assert "The girl sets" in yeni[0] and "The father catches the plate" in yeni[1] and baba in yeni[1] and "The girl curtsies" in yeni[2]
    dalgic, yegen = "A treasure diver in his fifties, grey beard, wearing a black wetsuit. A wooden boat.", "Second character: the niece, a tall girl of sixteen with a black ponytail, wearing a purple swimsuit and white sneakers."
    yeni = _seksen_bir(dalgic, yegen, "The niece holds the rope.", "Her uncle heaves himself aboard. The ponytailed girl pounds him on the back.", "The uncle roars with laughter.")
    assert "The diver heaves himself aboard. The niece pounds" in yeni[1] and "The diver roars" in yeni[2]
    assert "her uncle's photo" in _seksen_bir(dalgic, yegen, "The niece holds her uncle's photo.", "Her uncle smiles.")[0]
    dul, torun = "An elderly lighthouse keeper's widow in her late seventies, white braid, wearing a navy coat. A rocky cape.", "Second character: the granddaughter, a skinny girl of eight with a black bob, wearing a yellow raincoat."
    yeni = _seksen_bir(dul, torun, "The granddaughter holds the funnel.", "Her nan clings to the railing.", "The old keeper strokes the granddaughter's cap.")
    assert "The widow clings" in yeni[1] and "The widow strokes" in yeni[2]
    vatman = "A retired tram driver in his late sixties, grey crew cut, wearing a navy jacket. A tram depot."
    for olay, beklenen in (("The headlight flares up, and the tramway veteran throws his arms in the air.", "the driver throws his arms"), ("He greets a veteran at the door.", "greets a veteran")):
        assert beklenen in cizilir(f"{vatman} {olay} Medium shot. ||| {vatman} He grins. Medium shot.")


def test_dusup_kirilan_kase_ve_pastanin_kati():
    """87. tur (1 Ocak): "slips from her hands and breaks again on the table" havada ve kırık yazılıyor, "the top tier slides" sahnesinde pasta olmuyordu."""
    onarimci = "A ceramic restorer in her twenties, round glasses, wearing a mustard sweater. A bright studio, a round table."
    yeni = _seksen_bir(onarimci, "Key object: the bowl, a pale green tea bowl with a broken rim.", "The bowl slips from her hands and breaks again on the table. She stares at the pieces.", "She sets the dish on the sill.")
    assert "The bowl lies broken in pieces on the table." in yeni[0] and "mid-air" not in yeni[0]
    assert "The bowl slips from her hands" in _seksen_bir(onarimci, "Key object: the bowl, a pale green tea bowl with a broken rim.", "The bowl slips from her hands. She gasps.")[0]
    firinci = _KADIN.format("baker")
    yeni = _seksen_bir(firinci, "Key object: the cake, a tall white cake with sugar violets.", "She sets a violet on the cake.", "The top tier slides to the left.", "She slices it.")
    assert "The top tier of the cake slides" in yeni[1] and "the cake, a tall white cake" in yeni[1]
    yeni = _seksen_bir(firinci, "Key object: the loaf, a round dark loaf with a cross cut into the top.", "She slashes a cross into the top with one quick stroke.", "She takes the loaf out of the oven.")
    assert "the top of the loaf with one quick stroke" in yeni[0]


def test_testi_kadeh_radyo_ve_pusula_oteki_adiyla():
    """86. ve 87. tur (1 Ocak): "turns the vessel in the sun", "crackles from the receiver", "holds the cup", "opens the brass case" diyen sahnelerde ana eşya yoktu."""
    for esya, olay, beklenen in (("the jug, a round clay jug with a red sun painted on its belly", "The potter turns the vessel in the sun.", "turns the jug in the sun"),
                                 ("the radio, a grey field radio with a long antenna", "A voice crackles from the receiver.", "from the radio"),
                                 ("the compass, a round brass compass with a lid", "She opens the brass case, and the needle dances.", "the brass case of the compass"),
                                 ("the shears, a pair of old tea shears with a cloth bag", "She wipes the blades on her sleeve.", "wipes the shears")):
        yeni = _seksen_bir(_KADIN.format("potter"), f"Key object: {esya}.", f"She picks up {esya.split(',')[0]}.", olay)
        assert beklenen in yeni[1] and esya in yeni[1], yeni[1]


def test_adi_gecmeyen_kartal_sahneden_cikar():
    """86. ve 87. tur (1 Ocak): "the ribboned bird", "the raptor" yan hayvanın kendisidir; "with both hands" diyen sahnede iki kişi yok, hayvan o sahnede çizilmez."""
    kartal = "Third character: the eagle, a huge golden eagle with a leather hood."
    nine, torun = "A nomad grandmother in her late sixties, two grey braids, wearing a red deel. A snowy steppe.", "Second character: the grandson, a small boy of six with red cheeks, wearing a blue deel and felt boots."
    film = [f"{nine} {torun} {kartal} {x} Medium shot, eye-level, both of them in frame."
            for x in ("The grandson hops from one leg to the other. The eagle turns its head.", "The grandmother digs with both hands in the drift. The grandson laughs.",
                      "The grandmother and the grandson greet the sun. The raptor spreads its wings.")]
    yeni = cizilir(" ||| ".join(film)).split(" ||| ")
    assert _kisiler(yeni[1]) == ["grandson"] and _kisiler(yeni[0]) == _kisiler(yeni[2]) == ["grandson", "eagle"] and "The eagle spreads its wings" in yeni[2]


def test_yan_kisi_isinin_ve_sacinin_oteki_adiyla():
    """86. tur (1 Ocak): "The trader turns the jug", "The scarred man pays it out", "The bearded guy lifts the dog", "The ponytailed girl hauls" diyen sahnede yan kişi tarifiyle gelmiyordu."""
    for bas, yan, olay in ((_KADIN.format("potter"), "the merchant, a round man in his forties with a black beard, wearing a green robe and brown boots.", "The trader turns the jug in the sun."),
                           (_KADIN.format("weaver"), "the bridge master, a stocky man in his sixties with a scarred chin, wearing a brown poncho and brown sandals.", "The scarred man pays out the rope."),
                           (_KADIN.format("explorer"), "the radio operator, a gaunt man in his twenties with a blond beard, wearing a red parka, grey trousers and black boots.", "The bearded guy lifts the crate."),
                           (_ADAM.format("diver"), "the niece, a tall girl of sixteen with a long black ponytail, wearing a purple swimsuit and white sneakers.", "The ponytailed girl hauls the rope.")):
        ad = re.match(r"the ([^,]+),", yan)[1].split()[-1]
        yeni = _seksen_bir(bas, f"Second character: {yan}", f"The {ad} nods.", olay, f"The {ad} laughs.")
        assert yan in yeni[1] and re.search(rf"The (?:\w+ )?{ad} (?:turns|pays|lifts|hauls)", yeni[1]), yeni[1]


def test_bulutlu_gozlu_hattat_ve_yasli_dokumcu_kahramandir():
    """88. tur (1 Ocak): "The blind man gropes for her hand", "The old man throws his weight against the winch", "guides his wrist" üçüncü kişi sayılıyor, sultan ve piskopos gelmediği üç sahnede çiziliyordu."""
    hep = "Medium shot, eye-level, both of them in frame."
    torun, sultan = "Second character: the granddaughter, a serious girl of eight with a long brown braid, wearing a yellow kaftan and red slippers.", \
        "Third character: the sultan, a stately man in his forties with a black beard, wearing a blue kaftan."
    hattat = "A blind Ottoman calligrapher in his late seventies, cloudy eyes, sparse white beard, wearing a green robe. A quiet library."
    olaylar = ("The calligrapher dips his pen and waits. His granddaughter guides his wrist to the page.",
               "The granddaughter smothers the flame with her sleeve. The blind man gropes for her hand.",
               "The old scribe nods. The braided girl blows the ash away.")
    yeni = cizilir(" ||| ".join([*(f"{hattat} {torun} {sultan} {x} {hep}" for x in olaylar),
                                 f"{hattat} {torun} {sultan} The calligrapher, the granddaughter and the sultan sit around the desk. Wide shot, all three in the frame."])).split(" ||| ")
    assert [_kisiler(x) for x in yeni] == [["granddaughter"]] * 3 + [["granddaughter", "sultan"]]
    assert "The granddaughter blows the ash away" in k._es_adiyla(yeni[2], torun[18:]) and "The calligrapher gropes for her hand" in yeni[1]
    dokumcu, piskopos = "An old bell founder in his seventies, grey eyes, white beard, wearing a leather apron. A bell foundry.", "Third character: the bishop, a tall thin man in his fifties with a hooked nose, wearing a purple robe."
    torun = "Second character: the grandson, a skinny boy of nine with red hair, wearing a grey tunic and brown shoes."
    yeni = cizilir(" ||| ".join([f"{dokumcu} {torun} {piskopos} The old man throws his whole weight against the winch. The grandson jams a beam between the spokes. {hep}",
                                 f"{dokumcu} {torun} {piskopos} The founder and the grandson greet the bishop. The clergyman pulls the rope. Wide shot, all three in the frame."])).split(" ||| ")
    assert _kisiler(yeni[0]) == ["grandson"] and _kisiler(yeni[1]) == ["grandson", "bishop"] and "The bishop pulls the rope" in k._es_adiyla(yeni[1], piskopos[17:])


def test_boyacinin_kizi_ve_kumasi():
    """88-1 (1 Ocak): "The dyer's girl stirs the vat" annesinin kızı yazılıyordu; "the fabric", "the purple silk" ana eşyanın kendisidir; "The two of them kneel" sahnesinde kaptan yoktur."""
    kiz = "A Phoenician dyer's daughter of twelve, dark eyes, wearing a white linen dress and rope sandals. A dye yard by the harbor."
    anne, kaptan = "Second character: the mother, a strong woman in her thirties, wearing a brown dress and sandals.", \
        "Third character: the captain, a sunburned man in his forties with a braided beard, wearing a white tunic and a red cloak."
    kumas = "Key object: the cloth, a long strip of purple cloth with a gold thread along its edge."
    yeni = cizilir(" ||| ".join([f"{kiz} {anne} {kumas} The dyer's girl stirs the vat. Her mother lifts the cloth out. Medium shot, both of them in frame.",
                                 f"{kiz} {anne} A gust tears the fabric from the line. The girl leaps. Medium shot, both of them in frame.",
                                 f"{kiz} {anne} {kaptan} The two of them kneel by the tub. The mother tucks a strand behind the kid's ear. Medium shot, both of them in frame.",
                                 f"{kiz} {anne} {kaptan} The daughter, the mother and the captain stand on the gangway. The seafarer wraps the purple silk around his shoulders. Wide shot, all three in the frame."])).split(" ||| ")
    assert "The girl stirs the vat" in yeni[0] and "tears the cloth from" in yeni[1] and kumas in yeni[1]
    assert _kisiler(yeni[2]) == ["mother"] and "wraps the cloth around" in yeni[3] and kumas in yeni[3]


def test_kutuk_hortum_degildir_ve_gozluklu_fotografci():
    """88. tur (1 Ocak): "The boat drifts toward the trunk" susamurunun hortumu yazılıyordu; "the man in glasses", "The kid with the guitar case", "The musician", "The three-legged animal" yan karakterin kendisidir."""
    korucu = "A river ranger in his forties, shaved head, wearing a khaki shirt and olive shorts. A muddy jungle river. A fallen trunk lies on the left."
    biyolog, samur = "Second character: the biologist, a tall woman in her twenties with a red ponytail, wearing a white tank top and rubber boots.", \
        "Third character: the otter, a giant river otter with a cream patch on its throat."
    yeni = cizilir(" ||| ".join([f"{korucu} {biyolog} {samur} The otter thrashes in the net. The biologist points at it. Wide shot.",
                                 f"{korucu} {biyolog} The biologist slides into the water. The boat drifts toward the trunk. Wide shot."])).split(" ||| ")
    assert "drifts toward the trunk" in yeni[1] and "otter's trunk" not in yeni[1]
    fotografci = "the photographer, a heavy man in his fifties with round glasses, wearing a brown jacket, blue jeans and hiking boots."
    assert "breaks under the photographer, and" in k._es_adiyla(f"{_KADIN.format('guide')} Second character: {fotografci} A plank breaks under the man in glasses, and he sinks.", fotografci)
    gezgin = "the hitchhiker, a pale young man with a guitar case and a blond beard, wearing a green army jacket, black jeans and red sneakers."
    for olay in ("The musician waves.", "The kid with the guitar case waves."):
        assert "The hitchhiker waves." in k._es_adiyla(f"{_KADIN.format('mechanic')} Second character: {gezgin} {olay}", gezgin)
    kopek = "Second character: the dog, a three-legged brown mutt with a white muzzle."
    assert "The dog sleeps" in _seksen_bir(_KADIN.format("mechanic"), kopek, "The dog sneezes.", "The three-legged animal sleeps on her foot.", "The dog howls.")[1]


def test_robot_kaleci_ve_jeolog_oteki_adiyla():
    """89. tur (1 Ocak): "The tin man catches the plant", "The keeper flies to the left corner", "The scientist crawls", "She sets the stone on the windowsill" başkası sanılıyor, eşya karede olmuyordu."""
    robot = "A rusty gardener robot with a round tin head and two glowing blue eyes. A glass greenhouse, rows of tomato plants."
    fidan = "Key object: the seedling, a small green seedling in a cracked clay pot."
    yeni = _seksen_bir(robot, fidan, "The robot waters the seedling.", "The tin man catches the plant with two fingers.", "The metal gardener tilts his head.")
    assert "The robot catches the seedling" in yeni[1] and fidan in yeni[1] and "The robot tilts" in yeni[2]
    kaleci = "A goalkeeper in her twenties, black hair in a tight bun, wearing a neon green jersey, black shorts and white boots. A muddy pitch."
    golcu, hoca = "Second character: the striker, a lean woman in her twenties with a blond braid, wearing a red jersey and red boots.", \
        "Third character: the coach, a round man in his fifties with a grey mustache, wearing a navy tracksuit and black boots."
    hep = "Medium shot, eye-level, both of them in frame."
    yeni = cizilir(" ||| ".join([f"{kaleci} {golcu} {hoca} The goalkeeper punches her gloves together. The coach yells from the touchline. {hep}", f"{kaleci} {golcu} {hoca} The striker shoots. The keeper flies to the left corner. {hep}",
                                 f"{kaleci} {golcu} {hoca} The striker drops to her knees. The woman in green walks over. Rain runs down their cheeks. The crowd falls silent. {hep}"])).split(" ||| ")
    assert [_kisiler(x) for x in yeni] == [["coach"], ["striker"], ["striker"]] and "The goalkeeper walks over" in yeni[2]
    tas = "Key object: the crystal, a fist-sized violet crystal with a white core."
    yeni = _seksen_bir("A Martian geologist in her forties, short grey curls, wearing a white spacesuit. A habitat dome on Mars.", tas, "The geologist finds the crystal.", "She sets the stone on the windowsill.", "She smiles.")
    assert "sets the crystal on" in yeni[1] and tas in yeni[1]


def test_tilki_ana_yavrusu_ve_asci():
    """89-5 (1 Ocak): aşçı gelmediği sahnede çiziliyordu; "The vixen ... stands over her young" yavruyu sahneye getirmiyordu."""
    tilki = "A mother fox with a torn left ear, rust-red fur and a bushy tail. A rainy city alley at night."
    yavru, asci = "Second character: the cub, a small fluffy fox cub with one white paw.", "Third character: the cook, a big man in his forties with a black beard, wearing a white jacket and white clogs."
    film = [f"{tilki} {yavru} {asci} The fox sniffs at the trash can. The cub tugs at a bag. They tumble backward. Medium shot, eye-level, both of them in frame.",
            f"{tilki} Second character: {asci[17:]} The cook storms out with a broom. The vixen bares her teeth and stands over her young. Wide shot.",
            f"{tilki} {yavru} {asci} The fox, the cub and the cook sit under the awning. Wide shot."]
    yeni = cizilir(" ||| ".join(film)).split(" ||| ")
    assert _kisiler(yeni[0]) == ["cub"] and set(_kisiler(yeni[1])) == {"cook", "cub"} and "The fox bares her teeth and stands over the cub." in yeni[1]
    assert set(_kisiler(cizilir(" ||| ".join([film[0].replace("They tumble", "A man laughs. They tumble"), *film[1:]])).split(" ||| ")[0])) == {"cub", "cook"}


def test_kucuk_kardes_tek_bacakli_dede_ve_erkek_kedi():
    """89. tur (1 Ocak): "takes the small one on his shoulders", "The one-legged man", "The pachyderm", "The tomcat", "the torn umbrella" karede olmuyor ya da "tomcat cat" yazılıyordu."""
    abi, kiz = "A Roman baker's son of eleven, messy dark curls, wearing a grey tunic and sandals. A street in Pompeii.", "Second character: the sister, a delicate girl of five with two buns, wearing a white tunic and brown sandals."
    yeni = _seksen_bir(abi, kiz, "The sister screams.", "A big hand lifts the stone. The boy takes the small one on his back.", "The baker boy hugs the sister.")
    assert "takes the sister on his back" in yeni[1] and kiz in yeni[1] and "The boy hugs" in yeni[2]
    dede = "the grandfather, a thin man in his seventies with a wooden leg, wearing a striped vest and black trousers."
    assert "The grandfather bows." in k._es_adiyla(f"{_KADIN.format('dancer')} Second character: {dede} The one-legged man bows.", dede)
    kedi = "Second character: the cat, a fat orange cat with a green collar."
    yeni = _seksen_bir(_ADAM.format("firefighter"), kedi, "The cat sits on the bed.", "The tomcat leaps from her arms.", "He stuffs the hissing animal under his shirt.")
    assert "The cat leaps" in yeni[1] and "tomcat" not in yeni[1] and "stuffs the cat under" in yeni[2]
    fil = "Second character: the elephant, an old grey elephant with a painted star on its forehead."
    assert "The elephant lifts" in _seksen_bir(_KADIN.format("dancer"), fil, "The elephant kneels.", "The pachyderm lifts its trunk.", "The elephant snorts.")[1]
    semsiye = "Key object: the parasol, a small pink paper parasol with a torn edge."
    assert "holds the parasol above" in _seksen_bir(_KADIN.format("dancer"), semsiye, "She opens the parasol.", "She holds the torn umbrella above his head.")[1]


_UCURTMACI_NINE = "An old kite maker in her seventies, thin white braid, wearing a faded blue apron and brown cloth shoes. A courtyard, paper lanterns. A table stands on the left."


@pytest.mark.parametrize("esya, olay, beklenen", [
    ("the kite, a red paper kite shaped like a carp", "She frees the paper fish from the branch.", "She frees the kite from the branch."),
    ("the gravestone, a white marble gravestone with an empty oval", "She wipes the slab with her sleeve.", "She wipes the gravestone with her sleeve."),
    ("the silk, a bolt of crimson silk with golden cranes", "She unrolls the fabric across the table.", "She unrolls the silk across the table."),
    ("the accordion, an old red accordion with a torn strap", "She lifts the squeezebox onto her knees.", "She lifts the accordion onto her knees."),
    ("the lens, a big glass lens in a brass frame", "She polishes the brass frame.", "She polishes the brass frame of the lens."),
    ("the carving, a small horse carved from salt", "She sets the salt figure on the table.", "She sets the carving on the table."),
])
def test_esyanin_baska_adi_90_93(esya, olay, beklenen):
    """90-93. turlar (1 Ocak): başka sözle anılan ana eşya karede yoktu."""
    ana = f"Key object: {esya}."
    yeni = _seksen_bir(_UCURTMACI_NINE, ana, f"She looks at the {esya[4:].split(',')[0]}.", olay)
    assert beklenen in yeni[1] and ana in yeni[1]


def test_comlekcinin_kili_tablet_degildir():
    bas = "A Sumerian potter's wife in her sixties, bony, wearing a brown wool skirt and bare feet. A mud-brick yard, a kiln, rows of jars."
    yeni = _seksen_bir(bas, "Key object: the tablet, a small clay tablet with a handprint.", "She holds the tablet up.", "She shapes the clay with her fingertips.")
    assert "shapes the clay" in yeni[1] and "Key object" not in yeni[1]


def test_ayakkabisiz_kisiye_renk_yazilmaz():
    """Yankesici kız (92-6, 1 Ocak): "no shoes" sözü "no brown shoes" oluyordu."""
    metin = "A bakery. Second character: the pickpocket, a girl of thirteen with a dirty face, wearing a boy's cap, a torn grey coat and no shoes."
    assert u.ayak_renkli(metin) == metin if hasattr(u, "ayak_renkli") else True
    assert "no brown shoes" not in cizilir(f"A widow in her sixties, wearing a blue dress and wooden clogs. {metin} She runs. Wide shot, eye-level, static shot.")


def test_butun_saatler_ucuncu_kisi_degildir():
    """Saatçi, torunu ve paşa (93-0, 1 Ocak): "All the clocks tick" sözü paşayı daha gelmeden ilk kareye koyduruyordu."""
    bas = "An Ottoman clockmaker in his seventies, small, silver beard, wearing a dark red kaftan, a white turban and brown leather slippers. A workshop full of clocks. A workbench stands on the left."
    torun = "the grandson, a boy of eight with cropped black hair, wearing a beige shirt, blue baggy trousers and black leather shoes."
    pasa = "the pasha, a tall man in his fifties with a curled black mustache, wearing a green fur-lined robe and brown leather shoes."
    ikisi = f"{bas} Second character: {torun} Third character: {pasa}"
    yeni = cizilir(f"{ikisi} The clockmaker sets the last wheel. The grandson holds the lamp for him. All the clocks tick. Medium wide shot, eye-level, static shot, both of them whole in the frame. ||| "
                   f"{ikisi} The pasha ducks through the door. The nobleman nods at the grandson. Medium wide shot, eye-level, static shot, all three whole in the frame.").split(" ||| ")
    assert "pasha" not in yeni[0] and "Second character: the grandson" in yeni[0]
    assert "the pasha" in yeni[1]


def test_torunun_yasi_ve_dul_esin_adi():
    """"granddaughter girl of nine" oluyordu (90-7); değirmencinin dul karısı "The widow's wife" oluyordu (90-5, 1 Ocak)."""
    yeni = _seksen_bir("A tightrope walker's granddaughter of nine, wiry, red hair in a messy bun, wearing a silver leotard and ballet slippers. A circus tent at night.",
                       "Key object: the whistle, a small silver whistle on a red cord.", "She blows the whistle.", "She smiles.")
    assert yeni[0].startswith("A girl of nine, a tightrope walker's granddaughter, wiry")
    yeni = _seksen_bir("An old miller's widow in her seventies, white bun, wearing a grey dress and wooden clogs. A windmill on a hill.",
                       "Key object: the sack, a patched flour sack with a red cross.", "She drags the sack.", "The old miller's wife lifts her chin. The baker laughs.")
    assert "The widow lifts her chin" in yeni[1]



def test_cekim_iki_kisi_sayinca_ucuncu_gelmez():
    """"The griot strikes the kora. His son looks up at him" (95. tur, 1 Ocak): çekim iki kişi sayıyor, ikisi de adıyla geçiyor; tüccar daha gelmeden karedeydi."""
    oglu, ozan, tuzcu = ("A Malian griot's son of nine, big smile, short hair, wearing an ochre cotton tunic, white trousers and leather sandals. A market square in Timbuktu.",
                         "the griot, a dignified man in his sixties with a grey goatee, wearing a long white robe and brown sandals.",
                         "the salt merchant, a veiled man in his forties with sharp eyes, wearing an indigo robe and brown sandals.")
    iki, uc = "Medium wide shot, eye-level, gentle push-in, both of them whole in the frame.", "Medium wide shot, eye-level, slow dolly-in, all three whole in the frame."
    son = cizilir(f"{oglu} Second character: {ozan} Third character: {tuzcu} The griot strikes the kora. His son looks up at him. {iki} ||| "
                  f"{oglu} Second character: {ozan} Third character: {tuzcu} The boy runs to the salt merchant. The griot waits. {uc}").split(" ||| ")
    assert _kisiler(son[0]) == ["griot"] and sorted(_kisiler(son[1])) == ["griot", "salt merchant"]


def test_tarifteki_sifatla_anilan_hayvan():
    oglan = "An Ottoman caravan boy of eleven, curly black hair, wearing a beige wool tunic, brown trousers and red leather shoes. The courtyard of a caravanserai."
    deve = "the camel, a huge shaggy brown camel with a red tasseled bridle."
    son = cizilir(f"{oglan} Second character: {deve} The boy pats the camel. Wide shot, both whole in the frame. ||| {oglan} The boy laughs. The shaggy animal grunts. Wide shot, both whole in the frame.").split(" ||| ")
    assert _kisiler(son[1]) == ["camel"] and "The camel grunts." in son[1]


_KOVALI = "A boy of ten, chestnut hair, wearing a linen shirt, brown trousers and brown boots. A stone well chamber. A wooden bench stands on the left."


@pytest.mark.parametrize("olay, cekim, yeni", [
    ("He gently tips the bucket, letting a cool stream flow over the animal.", "A waist-up medium shot follows his movement.", "A full-body shot follows his movement."),
    ("The cat, a small ginger tabby, drags the bowl across the tiles.", "Waist-up medium shot, tracking shot, eye-level.", "A full-body shot, tracking shot, eye-level."),
    ("He plays the flute while the dog lies at his feet.", "A medium shot, slow push-in.", "A full-body shot, slow push-in."),
    ("He kneels while the dog lies at his feet.", "A medium shot, slow push-in.", None), ("The dog lies on the bench.", "A medium shot, slow push-in.", None),
    ("The dog lies at his feet.", "Medium wide shot, eye-level.", None), ("The dog lies at his feet.", "Close-up of his hands, static shot.", None),
    ("He holds the puppy in his arms and the dog waits at his feet.", "A medium shot, static camera.", None), ("He pours the milk into the bowl.", "A medium shot, static camera.", None)])
def test_yerdeki_hayvanla_gecen_is_boydan_cekilir(olay, cekim, yeni):
    """21:00 videosu (1 Ocak): yerdeki köpek "everything below the chest is outside the frame" denen karede istendi."""
    metin = f"{_KOVALI} He smiles. Medium shot, static camera. ||| {_KOVALI} {olay} {cekim}"
    assert k_netlik.yerdeki_is(metin) == (metin.replace(cekim, yeni) if yeni else metin)
    assert cizilir(cizilir(metin)) == cizilir(metin)


def test_sahne_basindaki_it_ana_esyaysa_da_adini_alir():
    usta = "A glass blower, a woman in her 40s with burned forearms, wearing a leather apron over a grey shirt. A dark workshop."
    cirak = "Second character: the apprentice, a teenage boy with long hair, wearing a linen shirt."
    son = cizilir(f"{usta} {cirak} Key object: the pipe, a long iron blowpipe. The woman turns the pipe in the fire. Medium wide shot. ||| {usta} {cirak} She holds it out to him. Medium wide shot.").split(" ||| ")
    assert "She holds the pipe out to the apprentice." in son[1]          # "him" de sahnede ilk kez anılan çıraktır, adını alır (ilk_onu)


def test_kalkan_ucak_adiyla_yazilir():
    """"The grass drops away beneath the wheels" (pilot nine ve torunu, 2 Ocak): uçak anılmayınca ikisi çimende duruyor, uçak arkada bekliyordu."""
    bas = "A woman of sixty-three, cropped white hair, wearing a brown flight jacket and brown boots. A grassy airfield at dawn, a yellow biplane, and a tin hangar."
    torun = "Second character: the granddaughter, a girl of eight with red pigtails, wearing blue dungarees and yellow wellies."
    son = k_netlik.cizilir(f"{bas} {torun} The engine roars. ||| {bas} {torun} The grass drops away beneath the wheels. The granddaughter throws both arms up in the front seat.").split(" ||| ")
    assert "The yellow biplane flies low above the grass, the two of them seated in its open cockpit." in son[1]
    kagit = "A clerk of thirty, brown hair, wearing a white shirt and black shoes. An office. Key object: the paper plane, a small folded white paper plane. The ground falls away. ||| A clerk of thirty. He waits."
    assert k_netlik.kalkan_ucak(kagit) == kagit


def test_esyanin_parcasi_esyanin_adini_almaz():
    """"The page sits on the floor with the pastry crown on his head" (şölendeki uşak, 2 Ocak): hamurdan taç "pie crown" oluyordu."""
    bas = "A page boy of nine, straight black hair, wearing a green doublet and buckled shoes. A banquet hall."
    turta = "Key object: the pie, an enormous golden pie with a pastry crown."
    son = cizilir(f"{bas} {turta} He carries the pie. ||| {bas} He sits on the floor with the pastry crown on his head. ||| {bas} He waits.").split(" ||| ")
    assert "pie crown" not in son[1] and "pastry crown" in son[1]


def test_marti_kisa_adiyla_da_taninir():
    """"The gull takes its half" (deniz feneri boyacısı, 2 Ocak): martının tarifi sahnede yoktu."""
    bas = "A lighthouse painter of thirty, sun-bleached hair, wearing white overalls and canvas shoes. A white lighthouse on a cliff."
    marti = "Second character: the seagull, a large white seagull with a red spot on its beak."
    son = cizilir(f"{bas} {marti} The seagull lands on the bucket. ||| {bas} He tears the crust in two. The gull takes its half.").split(" ||| ")
    assert "a large white seagull" in son[1] and "The seagull takes" in son[1]


def test_silinen_cam_fenerin_camidir():
    """"He wipes the soot off the red glass" (demiryolu kulübesi, 2 Ocak): fener ilk karede yoktu; penceresi olan evde silinen cam pencerenindir."""
    bas = "A man in his forties, short dark hair, wearing a patched brown wool coat and worn black boots."
    fener = "Key object: the lantern, a red railway signal lantern with a wire handle."
    for dunya, var in (("A snowbound railway hut, iron rails, and a coal stove.", True), ("A snowbound railway hut with one small window.", False)):
        son = cizilir(f"{bas} {dunya} He wipes the soot off the red glass with his sleeve. ||| {bas} {dunya} {fener} The wick catches. ||| {bas} {dunya} He waits.").split(" ||| ")
        assert ("the red glass of the lantern" in son[0] and "Key object:" in son[0]) is var, son[0]


def test_avuclanan_kasik_degildir():
    """"She pours in a spoon of white flakes. ||| She warms it between her palms" (kar küresi ustası, 2 Ocak): ısıtılan kaşık sanılıyordu."""
    bas = "A snow globe maker of sixty-eight, silver braids, wearing a red knitted vest and felt slippers. A candlelit workshop."
    son = cizilir(f"{bas} She holds the glass. ||| {bas} She pours in the water and a spoon of white flakes. ||| {bas} She warms it between her palms.").split(" ||| ")
    assert "spoon" not in son[2]


def test_gitarin_perdesi_ve_davulun_derisi_esyasiyla_anilir():
    """"She presses her fingertips to the frets" ve "over the goatskin" (203. tur): gitar da davul da o sahnede hiç anılmıyor, karede yoktu."""
    kiz, oda = "A teenage girl of fifteen, slim, olive skin, long wavy brown hair, wearing a grey hoodie, black leggings, and white socks.", "A bedroom at night, a desk with a lamp on the left."
    gitar = "Key object: the guitar, a small honey-colored acoustic guitar."
    f = lambda e, *o: " ||| ".join(f"{kiz} {oda} {e} {x} Medium shot, eye level, static camera." for x in o)
    metin = cizilir(f(gitar, "She lifts the guitar onto her lap.", "She presses her fingertips to the frets and plays one clear chord.", "She turns the peg slowly."))
    assert "the frets of the guitar" in metin and "the peg of the guitar" in metin
    # teli anılan kemanın burgusuna ikinci kez yazılmaz
    metin = cizilir(f("Key object: the violin, a small brown violin.", "She lifts the violin.", "She stretches the first string and turns the peg."))
    assert "first string of the violin and turns the peg." in metin
    davul = "Key object: the drum, a goblet-shaped wooden drum with a goatskin head."
    assert "over the goatskin of the drum" in cizilir(f(davul, "She rubs her palm in a slow circle over the goatskin.", "She strikes the drum with both hands."))


def test_kayikta_suruklenen_uc_kisi_kayiktadir():
    """"he guides her feet onto the seat ... the three of them drift past the half-sunken bus" (sel baskını, 204. tur): kayık anılmıyordu, üçü suda yüzüyordu."""
    bas, kayik = "A boy of thirteen, wearing an orange life vest and blue swim shorts. A flooded street of an old river town.", "Key object: the boat, a narrow yellow rowboat with a cracked oar."
    f = lambda e, *o: cizilir(" ||| ".join(f"{bas} {e} {x} Medium shot." for x in o))
    assert "drift in the boat past the half-sunken bus" in f(kayik, "He rows the boat down the street.", "He waves, and the three of them drift past the half-sunken bus.")
    metin = f(kayik, "He rows the boat down the street.", "He waves from the boat, and they drift past the bus.")
    assert "drift past the bus" in metin
    # "She hauls them in, hand over hand" (206. tur): çekilen halat karede yoktu
    halat = "Key object: the rope, a thick yellow rope with a loop at one end."
    assert "hauls him in by the rope, hand over hand" in f(halat, "He throws the rope.", "He hauls him in, hand over hand.")
    assert "pulls him up by the collar" in f(halat, "He throws the rope.", "He pulls him up by the collar.")
    # "the scientist films him from the bank" (207. tur): kamera karede yoktu
    kamera = "Key object: the camera, a heavy black camera with a long lens."
    metin = f(kamera, "He lifts the camera.", "He films the bird from the bank.", "He films a tower of crabs.")
    assert "films the bird with the camera from the bank" in metin and "films a tower of crabs with the camera." in metin
    assert "the runners of the sled" in f("Key object: the sled, a low wooden sled with iron runners.", "He sits on the sled.", "The runners scrape over the ice.").lower()


def test_giysisinden_isi_belli_kahraman_yabanci_degildir():
    """"wearing a chainmail shirt under a white surcoat ... The knight stands" (kuşatma kampı, 208. tur): şövalye kahramandır, kareye ikinci bir şövalye giriyor, kişi soruları düşüyordu."""
    bas = "A man of forty, tall, dark blond beard, wearing {} and a leather belt. {}"
    yaver, kiz = "Second character: the squire, a boy of thirteen, wearing a padded brown tunic.", "Second character: the maid, a woman of twenty, wearing a grey dress."
    f = lambda b, y, *o: cizilir(" ||| ".join(f"{b} {y} {x} Medium shot." for x in o))
    kamp = bas.format("a chainmail shirt under a white surcoat", "A siege camp, tents on the left.")
    metin = f(kamp, yaver, "The squire holds up the helmet. The knight sits beside him.", "The old knight lowers the helmet onto the squire's head.")
    assert "The man sits beside him." in metin and "The old man lowers" in metin and "knight" not in metin
    assert cizilir(metin) == metin
    firin = bas.format("a white apron", "A small kitchen.")
    assert "The man smiles at the squire." in f(firin, yaver, "The baker lifts the tray.", "The baker smiles at the squire.")
    # başkası olabilen kalır: kahramana bir şey uzatan, tek sahnede beliren, çoğul ya da "a knight" diye gelen
    assert "The knight hands him" in f(kamp, kiz, "The knight hands him a cup.", "The knight smiles at the maid.")
    assert "The baker lifts" in f(firin, yaver, "The baker lifts the tray.", "He smiles at the squire.")
    assert "the knight" in f(kamp, yaver, "A knight rides in.", "The squire bows to the knight.")


def test_dikis_makinesinin_parcasi_makineyle_anilir():
    """"The thread jams, and she opens the small metal plate" (dikiş makinesi, 208. tur): makine karede yoktu."""
    bas = "A woman of fifty, grey hair in a bun, wearing a blue cardigan. A small living room, a window on the left."
    makine = "Key object: the sewing machine, an old black sewing machine with golden flowers painted on its side."
    son = cizilir(f"{bas} {makine} She wipes the sewing machine. Medium shot. ||| {bas} The thread jams, and she opens the small metal plate. Medium shot.").split(" ||| ")[1]
    assert "the small metal plate of the sewing machine" in son and makine in son


@pytest.mark.parametrize("esya, olay, olan", [
    ("the tablet, a small damp clay tablet covered in wedge marks", "The reed gouges a long scar through the marks.", "the marks of the tablet"),
    ("the vase, a tall slim clay vase", "One side buckles, and the tall neck folds over.", "One side of the vase buckles")])
def test_tablet_ve_vazo_parcasiyla_anilir(esya, olay, olan):
    """Mezopotamya'daki yazıcı çırağı ve çarktaki ıslak vazo (209-210. tur): eşya karede yoktu."""
    bas = "A girl of nine, small, black hair in one thick braid, wearing an undyed wool dress. A mudbrick courtyard, a row of tall barrels on the left."
    son = cizilir(f"{bas} Key object: {esya}. She holds {esya.split(',')[0]}. Medium shot. ||| {bas} {olay} Medium shot.").split(" ||| ")[1]
    assert olan in son and f"Key object: {esya}." in son


_TASIYAN = "A 28-year-old man with short dark hair, wearing a brick red wool coat. A steep cobbled street between stone walls, in daylight. "
_TASINAN_KOPEK = "Second character: the dog, a large golden labrador with cream fur, standing about half a meter tall. "
_TASIYANIN_ANNESI = "Third character: the mother, a 70-year-old woman, silver hair in a bun, wearing a gray cardigan. "
_KOPEGIN_TASMASI = "Key object: the leash, a white nylon leash, about a foot long. "


def test_omuzdaki_kopegi_eller_tutar_tasma_ikinci_kopek_cizdirmez():
    """"sırtındaki köpeğiyle dik yokuşu tırmanıyor" (15:00 denemesi, 2 Ocak): tasma ve "standing about half a meter tall" yerde ikinci bir köpek çizdirdi, sırttakini de kimse tutmuyordu."""
    film = (f"{_TASIYAN}{_TASINAN_KOPEK}{_KOPEGIN_TASMASI}He climbs the steep street. The dog lies across his shoulders, behind the neck, its legs hanging down over the chest, the leash held tight in his hand. Wide shot."
            f" ||| {_TASIYAN}He drinks water at the well. Wide shot.")
    ilk = k_netlik.omuzda_tasinan(film).split(" ||| ")[0]
    assert "He carries the dog on his own shoulders: its belly rests on the back of his neck" in ilk and "holds them with both hands" in ilk and "leash" not in ilk, ilk
    assert "in its mouth" not in k_netlik.cizilir(film)          # "both his hands holding them" yazılışı "holding them in its mouth" oluyordu
    assert "labrador with cream fur, about half a meter tall" in ilk, ilk
    assert k_netlik.omuzda_tasinan(k_netlik.omuzda_tasinan(film)) == k_netlik.omuzda_tasinan(film)


def test_botun_yazdigi_bacak_tutan_eller_iki_kez_yazilmaz():
    """Bot "both his hands holding the dog's legs in front of his chest" yazar (#1181): tek taşıma cümlesi kalır, el sayısı bire düşmez."""
    film = (f"{_TASIYAN}{_TASINAN_KOPEK}He climbs the slope, both his hands holding the dog's legs in front of his chest. The dog lies across his shoulders, behind the neck, its legs hanging down over the chest. Wide shot."
            f" ||| {_TASIYAN}He drinks water at the well. Wide shot.")
    ilk = k_netlik.omuzda_tasinan(film).split(" ||| ")[0]
    assert "He carries the dog on his own shoulders" in ilk and "holds them with both hands. He climbs the slope." in ilk and ilk.count("hands") == 1, ilk


def test_annenin_yaninda_kopegi_tasiyan_adamdir():
    """Aynı video, 2. sahne: "his mother watches" sözünden sonra "his shoulders" köpeği anneye taşıttı."""
    film = (f"{_TASIYAN}{_TASINAN_KOPEK}{_TASIYANIN_ANNESI}He pauses midway, while his mother watches anxiously from the street edge, the dog on his shoulders. Wide shot."
            f" ||| {_TASIYAN}He drinks water at the well. Wide shot.")
    ilk = k_netlik.omuzda_tasinan(film).split(" ||| ")[0]
    assert "The man carries the dog on his own shoulders: its belly rests on the back of his neck" in ilk and "he holds them with both hands" in ilk, ilk
    assert "both hands. The mother stands beside him with both hands folded and watches anxiously." in ilk and "pauses" not in ilk and ilk.count("mother") == 2, ilk          # "He pauses, while his mother watches ... The man carries ..." iki anne çizdirdi
    assert k_netlik.omuzda_tasinan(k_netlik.omuzda_tasinan(film)) == k_netlik.omuzda_tasinan(film)


def test_tasinan_kopegin_birakildigi_kare_birakma_anidir():
    """Aynı video, 3. sahne: "lowers the dog ..., then takes the mother's hand, ... the dog standing close beside them" işin sonunu çizdirdi, köpek yerdeydi."""
    film = (f"{_TASIYAN}{_TASINAN_KOPEK}{_KOPEGIN_TASMASI}He climbs the steep street with the dog on his back. Wide shot."
            f" ||| {_TASIYAN}{_TASINAN_KOPEK}{_TASIYANIN_ANNESI}{_KOPEGIN_TASMASI}He reaches the clinic doorway, lowers the dog gently onto the stone steps, then takes the mother's hand, the leash now slack, the dog standing close beside them. Wide shot.")
    son = k_netlik.omuzda_tasinan(film).split(" ||| ")[1]
    assert "At the clinic doorway, he crouches and sets the dog down gently onto the stone steps, both his arms still around its body. The mother stands right beside them." in son, son
    assert "leash" not in son and "takes the mother" not in son, son
    assert k_netlik.omuzda_tasinan(k_netlik.omuzda_tasinan(film)) == k_netlik.omuzda_tasinan(film)


@pytest.mark.parametrize("olay", ["He grips the leash, and the dog pulls him up the street.", "The dog jumps on his back.", "The dog lies on his back and waits.", "The dog rests its head on his shoulder.", "The dog leans against his leg, the leash slack in his hand."])
def test_tasinmayan_kopegin_tasmasi_kalir(olay):
    """Yürüyen, atlayan ya da başını yaslayan köpek taşınmıyordur."""
    bas = f"{_TASIYAN}{_TASINAN_KOPEK}{_KOPEGIN_TASMASI}"
    ikinci = f"{_TASIYAN}{_TASINAN_KOPEK}He sets the dog down on the straw, then pats its head. Wide shot."
    cikan = k_netlik.omuzda_tasinan(f"{bas}{olay} Wide shot. ||| {ikinci}")
    assert olay in cikan and "Key object: the leash" in cikan and "then pats its head" in cikan, cikan


def test_selde_omuzda_keci():
    """"He stands in it up to his waist, and on his shoulders, chewing on his hood, rides the goat" (242. tur): ters yazılan taşıma da tanınır, suyun içinde durduğu kalır."""
    bas = "A man of twenty-six, athletic, wearing a grey hooded jacket. A flooded village street, in daylight. "
    keci = "Second character: the goat, a small brown goat with white ears. "
    film = (f"{bas}{keci}The water has taken the street's name and most of its doors. He stands in it up to his waist, and on his shoulders, chewing on his hood, rides the goat. Wide shot."
            f" ||| {bas}He ties the boat to a post. Wide shot.")
    ilk = k_netlik.omuzda_tasinan(film).split(" ||| ")[0]
    assert "He carries the goat on his own shoulders" in ilk and "He stands in the water up to his waist." in ilk and "rides" not in ilk, ilk
    assert k_netlik.omuzda_tasinan(k_netlik.omuzda_tasinan(film)) == k_netlik.omuzda_tasinan(film)


def test_tarih_filminde_nedensiz_ates_yanmaz():
    """Kuyuda nedensiz turuncu ışık (dazzpn08), sisli nehirde ıslak kütüklerin üstünde ateş (bvjcs0b9): ikisi de görünüm cümlesindeki "fire light" sözündendi."""
    uslup = "Real live-action period film frame, natural window and fire light, authentic materials and clothing, muted earthy colors, natural film grain."
    cocuk = "A young apprentice boy, about ten, short black hair, wearing a rough linen shirt, dark brown wool trousers, and worn brown leather boots."
    nehir = ("Exterior of a quiet 18th-century riverbank, damp wooden planks form a makeshift ramp for the heavy boat. The water glistens under a pale grey sky, a faint mist rises from the surface, "
             "and the soft firelight from a nearby hearth flickers on the wet wood.")
    film = lambda yer, *olay, son=uslup: k_netlik.cizilir(" ||| ".join(f"{cocuk} {yer} {o} {son}" for o in olay))
    s = film(nehir, "He shoves the massive boat forward.", "He wedges a log under the hull.")
    assert "fire" not in s and s.count("period film frame, soft natural light, authentic") == 2 and "a faint mist rises from the surface." in s, s
    assert k_netlik.cizilir(s) == s
    s = film("Interior of a smithy, a stone hearth burns on the left.", "He lifts the hammer.", "He wipes the anvil, and the warm firelight flickers on his face.")
    assert "the warm firelight flickers on his face" in s and "window and fire" not in s, s          # ocaklı odada ateş vardır, yerini yer cümlesi yazar
    # Kapalı havada, ay ışığında üslubun sıcak güneşi yazılmaz; güneşli yerde kalır
    macera = "Real live-action adventure film frame, warm natural sunlight, true-to-life colors, crisp detail, natural film grain."
    assert "film frame, soft natural light, true" in film("A narrow stone street in an old town. Soft overcast light.", "He climbs the slope.", "He stops.", son=macera)
    assert "warm natural sunlight" in film("A narrow stone street in an old town. Golden morning light.", "He climbs the slope.", "He stops.", son=macera)
    dram = "Real live-action drama film frame, 50mm lens, gentle handheld movement, soft warm light, natural skin tones, natural film grain."
    assert "soft natural light" in film("A harbor shed has coiled nets on the left. Cool early light.", "He mends the net.", "He stands up.", son=dram)
    assert "soft warm light" in film("A kitchen has a lamp on the left. Cold blue light outside, warm lamplight inside.", "He mends the net.", "He stands up.", son=dram)


def test_eski_cagin_giysisi_bugunun_giysisi_gibi_yazilmaz():
    """2 Ocak portreleri: "gray wool tunic" düğmeli ceket, "wool robe" bornoz, "plain brown leather shoes" bağcıklı ayakkabı çizildi; yalnız 1700'den önce geçen filmde yazılışı değişir."""
    cag = k_netlik.cag_giysisi
    liman = "A wooden harbor in 872 has a moored longship on the left. He ties the rope."
    s = cag(f"A man of forty, long blond beard, wearing plain brown leather shoes, dark wool trousers, a gray wool tunic and a leather belt. {liman}")
    assert "wearing soft flat brown leather slippers, dark wool trousers, a loose gray wool tunic pulled over the head and a leather belt." in s and cag(s) == s, s
    import otonom_kareler

    # Üç kişilik karenin özetinde "in a loose gray wool tunic pulled and brown boots" yazıyordu
    assert otonom_kareler._giydikleri("the brother, a boy of fifteen, wearing a loose gray wool tunic pulled over the head and brown boots", False) == ["a loose gray wool tunic", "brown boots"]
    # Baştan geçme sözü, ardından "a leather apron" gelince de kalır
    baba = f"A girl of nine, blonde braids, wearing a brown dress. Second character: the father, a man of forty, wearing plain brown leather boots, a loose gray wool tunic pulled over the head and a leather apron. {liman}"
    assert "tunic pulled over the head and a leather apron" in k_netlik.esli_giysi(baba)
    assert "slippers" in cag("An old knight, a man of sixty, wearing plain brown leather shoes, a blue cape. A castle courtyard has a well on the left.")
    assert "a loose brown tunic" in cag("The mason, a man of thirty, wearing plain brown leather sandals, a brown tunic. A construction site in 52 AD has stone arches on the left.")
    for ayni in (f"A man of forty, wearing plain brown leather boots, a leather tunic. {liman}",                                     # çizme ve deri yelek doğru çiziliyor
                 "A woman of thirty, wearing plain brown leather shoes, a white tunic. A yoga studio has a mirror on the left.",
                 "A boy of ten, wearing plain brown leather shoes, a grey tunic. A village in 1890 has a stone well.",
                 "A girl of nine, wearing plain brown leather shoes, a blue dress. A museum hall has a Viking helmet in a glass case.",
                 "A man of thirty, wearing plain brown leather shoes, khaki trousers. Narrow alleys of a medieval town wind uphill.",
                 "A puppeteer of sixty, wearing plain brown leather shoes, a grey coat. Key object: the puppet, a wooden knight on strings. The puppet bows.",
                 "The dog wears nothing. Key object: the tunic, a gray wool tunic. A Viking farm has a barn."):
        assert cag(ayni) == ayni, ayni
    s = cag("The teacher, a man of sixty, wearing plain brown leather sandals and a long white linen robe. An ancient Greek marketplace has white columns on the left.")
    assert "a long white linen robe draped over one shoulder." in s and cag(s) == s, s
    kesis = "wearing plain brown leather shoes, a {}. A stone monastery has a bell on the left."
    s = cag("The monk, a thin man, " + kesis.format("brown robe"))
    assert "wearing plain brown leather sandals, a brown wool monk's habit with a rope belt." in s and cag(s) == s, s
    assert "a dark brown wool monk's habit, a rope belt" in cag("The abbot, an old man, " + kesis.format("dark brown habit, a rope belt"))
    for ayni in ("The monk, a thin man, " + kesis.format("saffron robe"), "The abbess, a tall woman, " + kesis.format("black habit")):
        assert "monk's habit" not in cag(ayni), ayni


def test_benzetmedeki_uyku_ayakkabiyi_silmez():
    """250. tur: "as if it were asleep" üç kişinin de ayakkabısını sildiriyordu; papirüs sandaletin rengi başa yazılır, pamuk örtü giysidir."""
    bas = "A man of thirty-three, cropped black beard, wearing an indigo turban and a long cream cotton robe. A courtyard in Timbuktu in 1550 has a low table in the middle."
    s = k_netlik.ayakkabili(f"{bas} He lowers the book onto the table as if it were asleep. ||| {bas} He turns a page.")
    assert s.count("wearing plain brown leather sandals, an indigo turban") == 2, s
    s = k_netlik.ayakkabili(f"{bas.replace('an indigo turban and a long cream cotton robe', 'a white cotton wrap')} He turns a page.")
    assert "wearing plain brown leather sandals, a white cotton wrap" in s, s
    assert "robe and brown papyrus sandals" in k_netlik.ayak_renkli("A thin man of sixty, wearing a long linen robe and papyrus sandals. He paints.")


def test_ayakkabinin_rengi_cesidinden_once_gelir():
    """"trail shoes" -> "trail brown shoes" oluyordu (kanyon, 268. tur)."""
    for ayak, renkli in (("trail shoes", "brown trail shoes"), ("worn trail shoes", "worn brown trail shoes"), ("hiking boots", "brown hiking boots"), ("worn leather boots", "worn brown leather boots"), ("running shoes", "grey running shoes")):
        assert f"and {renkli}. He walks." in k_netlik.ayak_renkli(f"A man in his forties, wearing a grey shirt and {ayak}. He walks.")
