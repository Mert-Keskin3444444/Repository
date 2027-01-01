"""Önceki sahnede giyilen şapka, mont ve ayakkabı karenin metninde ve denetçinin sorularında (otonom_giyilen'in yazdığı "The guard wears the steel helmet.")."""
import sys
from pathlib import Path

import pytest

sys.path[:0] = [str(Path(__file__).resolve().parent.parent / "video")]
import otonom_denetci as d  # noqa: E402
import otonom_kareler as k  # noqa: E402
import otonom_netlik as netlik  # noqa: E402

BEKCI = "A guard, a man in his 50s, grey mustache, wearing black boots, a blue uniform and a red cap. A palace gate."
MUSTERI = "the customer, a woman in her 20s, long black hair, wearing plain black leather boots, a red coat."
COCUK = "A boy of eight, thin, barefoot, wearing a torn shirt and brown shorts. A dusty street."


@pytest.mark.parametrize("olay, kalan", [
    ("The guard wears the steel helmet. He runs.", "wearing black boots, a blue uniform."), ("He puts on a black hat.", "wearing black boots, a blue uniform."), ("He puts on his cap.", "a blue uniform and a red cap."),
    ("He puts on his boots.", "wearing black boots, a blue uniform and a red cap."), ("He waves.", "a blue uniform and a red cap.")])
def test_yenisini_giyenin_eskisi_tariften_duser(olay, kalan):
    """Bekçinin hem kırmızı kasketi hem kaskı isteniyordu (1 Ocak)."""
    bas, ozel, _ = k.cikani_yaz(BEKCI, f"{olay} Wide full-body shot.")
    assert kalan in bas and bas.endswith("A palace gate.") and ozel == f"{olay} Wide full-body shot."


def test_yeni_ayakkabi_giyen_ne_eski_botla_ne_yalinayak_yazilir():
    assert "boots" not in k.cikani_yaz(BEKCI, "The customer wears the red dancing shoes. Wide full-body shot.", MUSTERI)[2]
    assert "black boots" in k.cikani_yaz(BEKCI, "The customer wears the red dancing shoes. Wide full-body shot.", MUSTERI)[0]
    bas = k.cikani_yaz(COCUK, "The boy wears the new white sneakers. He runs. Wide full-body shot.")[0]
    assert "barefoot" not in bas and "wearing a torn shirt and brown shorts" in bas


def _giysi(olay: str, ikinci: str = "", nesne: str = "") -> list[str]:
    return [x[1] for x in d.sahne_sorulari(BEKCI, f"{olay} Waist-up shot, eye-level.", ikinci, nesne, "Film look.") if x[0] in ("gorunum", "nesne")]


def test_giyilen_sapka_ve_mont_sorulur_altta_kalan_sorulmaz():
    sorular = _giysi("The guard opens the door for the customer. The customer wears the wide black hat and the glossy orange raincoat.", MUSTERI)
    assert "Is the woman wearing a black hat?" in sorular and "Is the woman wearing an orange raincoat?" in sorular and "Is the woman wearing a red coat?" not in sorular
    assert "Is the man wearing a red cap?" in sorular


def test_kask_takanin_eski_kasketi_sorulmaz_ana_esya_iki_kez_sorulmaz():
    assert _giysi("He runs. The guard wears the steel helmet.") == ["Is the man wearing a blue uniform?", "Is the man wearing a helmet?"]
    assert not any("wearing" in x and "helmet" in x for x in _giysi("He runs. The guard wears the glossy red motorcycle helmet.", "", "the helmet, a glossy red motorcycle helmet."))


def _film(bas: str, *isler: str) -> str:
    return " ||| ".join(f"{bas} {x} Wide shot, eye-level." for x in isler)


@pytest.mark.parametrize("bas, ilk, sonra, beklenen", [
    ("A surfer, a young man, wearing blue board shorts. A wide beach.", "Key object: the surfboard, a yellow surfboard. He runs into the sea with the surfboard.", "He rides inside the curling wave.",
     "Key object: the surfboard, a yellow surfboard. He rides inside the curling wave on the surfboard."),
    ("A fisherman, a man of 60, wearing a blue sweater. A lake.", "Key object: the kayak, a long yellow kayak. He patches a hole in the kayak.", "He covers the hole with a cloth.", "He covers the hole in the kayak with a cloth."),
    ("A glass artist, a woman in her 40s, wearing a denim apron. A studio.", "Key object: the lamp, a stained glass lamp. A crack runs through the lamp.", "She fills the crack with gold.", "She fills the crack in the lamp with gold."),
    ("A detective, a woman in her 40s, wearing a beige coat. A street.", "Key object: the umbrella, a broken black umbrella. She picks up the umbrella.", "She finds a key hidden in the handle.",
     "Key object: the umbrella, a broken black umbrella. She finds a key hidden in the handle of the umbrella."),
    ("A violinist, an old man, wearing a black tuxedo. A hall.", "Key object: the violin, an old brown violin. He plays the violin.", "A string snaps and he keeps playing.", "A string of the violin snaps and he keeps playing."),
    ("A robot, a small rusty robot. A greenhouse.", "Second character: the child, a girl of five, wearing a blue dress. Key object: the seedling, a tiny green seedling. The robot waters the seedling.", "They plant it under the rain.",
     "They plant the seedling under the rain."),
])
def test_adi_gecmeyen_esya_sahneye_yazilir(bas, ilk, sonra, beklenen):
    """Uydurma filmler, 1 Ocak: sörfçü tahtasız, çatlak lambasız, kulp şemsiyesiz çiziliyordu."""
    son = netlik.anilmayan_esya(_film(bas, ilk, sonra)).split(" ||| ")[1]
    assert beklenen in son and "Key object: the " in son


@pytest.mark.parametrize("bas, ilk, sonra", [
    ("A girl, a girl of nine, wearing a red coat. A snowy hill.", "Key object: the sled, an old sled. She pulls the sled up.", "She races her brother on foot."),
    ("A boy, a boy of ten, wearing jeans. A street.", "Key object: the bike, a red bike. He fixes the bike.", "He rides away on a horse."),
    ("A boy, a boy of ten, wearing jeans. A street.", "Key object: the bike, a red bike. He fixes the bike.", "Elsewhere, a harbor. He rides along the pier."),
    ("A boy, a boy of ten, wearing jeans. A yard.", "Second character: the dog, a brown dog. Key object: the ball, a red ball. He throws the ball.", "He hugs it tightly."),           # köpeğe sarılıyor
    ("A detective, a woman in her 40s, wearing a beige coat. A street.", "Key object: the letter, a folded letter. She reads the letter.", "She turns the handle of a red door."),
    ("A boy, a boy of ten, wearing jeans. A street.", "Key object: the bike, a red bike. He fixes the bike.", "The wolf races down the hill."),
])
def test_baska_seye_binen_ya_da_hayvani_tutan_sahneye_esya_eklenmez(bas, ilk, sonra):
    film = _film(bas, ilk, sonra)
    assert netlik.anilmayan_esya(film) == film


def test_takim_deneyenin_uniformasi_tarifinden_duser():
    """"The soldier tries on the suit" (1 Ocak): üniforma ile takım üst üste isteniyordu."""
    terzi, asker = "A tailor, an old man of 80, wearing a grey vest.", "the soldier, a young man in his 20s, shaved head, wearing plain brown leather boots, a green army uniform."
    assert k.yeni_kilik(asker, terzi, "The soldier tries on the suit in front of a mirror.") == "the soldier, a young man in his 20s, shaved head, wearing plain brown leather boots and the suit."
    assert k.yeni_kilik(terzi, asker, "The soldier tries on the suit in front of a mirror.") == terzi
    for ayni in ("The soldier pins a medal on the suit.", "The soldier stands in his green uniform.", "He cuts the cloth for the suit.", "The soldier points at a hole in the suit."):
        assert k.yeni_kilik(asker, terzi, ayni) == asker
    gelin = "A bride, a woman of 25, wearing plain white sneakers, blue jeans and a grey hoodie."
    assert k.yeni_kilik(gelin, "", "She twirls in the wedding dress.") == "A bride, a woman of 25, wearing plain white sneakers and the wedding dress."


def test_mirrors_sozu_ayna_sayilmaz():
    dansci, rakip = "A dancer, a woman in her 20s, blonde bun, wearing a white tutu.", "the rival, a woman in her 20s, black bun, wearing a black tutu."
    olay = netlik.aynilayan("The rival steps out of the dark and mirrors her moves.")
    assert olay == "The rival steps out of the dark and makes the same moves as her."
    sorular = d.sahne_sorulari(dansci, olay, rakip, "", "", "")
    assert ("kisi" in {t for t, _, _ in sorular}) and any("black tutu" in str(s) for _, s, _ in sorular)
    assert netlik.aynilayan("She looks into the mirror and smiles.") == "She looks into the mirror and smiles."


def test_kaykayla_inen_sahnede_kaykay_sorulur():
    kiz = "A skater, a girl of fourteen, wearing a black hoodie."
    assert any(t == "nesne" for t, _, _ in d.sahne_sorulari(kiz, "She drops into the bowl on the skateboard.", "", "the skateboard, a worn skateboard.", "", ""))
    assert not any(t == "nesne" for t, _, _ in d.sahne_sorulari(kiz, "The skateboard drops into the river.", "", "the skateboard, a worn skateboard.", "", ""))


def test_salondaki_tirmanici_ve_karda_smokinli():
    tirmanan = netlik.ayakkabili("A climber, a boy of sixteen, wearing a blue t-shirt and grey shorts. An indoor climbing hall. He grabs a hold.")
    assert "wearing snug black climbing shoes, a blue t-shirt" in tirmanan
    assert "wearing plain black leather boots, a black tuxedo" in netlik.ayakkabili("A violinist, an old man, wearing a black tuxedo. A hall with snow falling inside. He plays.")
    assert "leather" in netlik.ayakkabili("A boy, a boy of eight, wearing a blue shirt and brown trousers. A pier. The seal steals the bucket and swims away with it.")


def test_fotograf_gosteren_yan_kisi_sahnededir():
    """"She shows him a photo of a young man" (1 Ocak): yaşlı kadın tarifsiz kalıyor, garson tek başına çiziliyordu."""
    bas = "A barista, a young man of nineteen, wearing a green apron and black jeans. A coffee shop."
    film = [f"{bas} Second character: the old woman, a woman in her 80s, wearing a pink coat. He sets the cup in front of the old woman. Wide shot.", f"{bas} She shows him an old photo of a young man. Wide shot."]
    assert "pink coat" in k.ikinci_ayir(film)[1][1]
