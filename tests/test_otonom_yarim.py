"""Yapılmakta olan ana eşya bitene kadar yarım çizilir (09:00 videosu, 2 Ocak 2027: daha örülürken kulpuna kadar bitmiş sepet)."""
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "video"), str(KOK / "video/runpod")]

from otonom_acik import acik_hafizasi  # noqa: E402
from otonom_kareler import nesne_ayir, onarilmis  # noqa: E402
from otonom_yarim import yarim_hafizasi  # noqa: E402

USTA = "A man in his thirties, short black hair, wearing a brick red wool shirt, dark green trousers, brown leather boots. The garden corner is a small grassy patch beside a stone path."
SEPET = "Key object: the basket, a tiny round basket of thin willow twigs with a small handle, pale brown."


def _film(esya, *isler, cekim="Medium wide shot, eye-level."):
    return " ||| ".join(f"{USTA} {esya + ' ' if esya else ''}{x} {cekim}" for x in isler)


def _haller(film):
    return ["still only half" in t for t in nesne_ayir([s.strip() for s in film.split("|||")])[1]]


def test_orulen_sepet_bitene_kadar_yarim_cizilir():
    film = _film(SEPET, "He weaves the slender willow twigs together, his hands moving deftly as he forms the tiny basket.",
                 "He lifts the half-finished basket, trembling fingers tightening the final knot.", "He hangs the basket on a branch.")
    yeni, _ = yarim_hafizasi(film)
    assert _haller(yeni) == [True, False, False]
    ilk, ikinci, _ = yeni.split(" ||| ")
    assert "many long loose twigs sticking straight up all around its open rim" in ilk and "with a small handle" not in ilk
    assert "He lifts the basket, trembling fingers" in ikinci and "with a small handle" in ikinci        # son düğüm atıldı: artık yarım değil
    assert yarim_hafizasi(yeni)[0] == yeni


def test_tarifi_yarim_olan_esya_bittigi_sahnede_tam_cizilir():
    film = _film("Key object: the basket, a half-finished willow basket with long loose ends.", "He bends a willow twig around the rim of the basket.", "A twig snaps and scratches his thumb.",
                 "He hangs the finished basket on a hook by the door.")
    yeni, _ = yarim_hafizasi(film)
    assert _haller(yeni) == [True, True, False]
    assert "Key object: the basket, a willow basket." in yeni.split(" ||| ")[2]
    assert yarim_hafizasi(yeni)[0] == yeni


def test_yapilmayan_onarilan_ya_da_bilinmeyen_esyada_hicbir_sey_degismez():
    for esya, is_ in ((SEPET, "He weaves a daisy into the basket."), (SEPET, "He carries the basket home."), ("Key object: the coat, a small red wool coat.", "She sews a button onto the coat."),
                      ("Key object: the coat, a red wool coat with a torn sleeve.", "She sews the coat by the lamp."), ("Key object: the horse, a small clear glass horse.", "He carves the horse slowly."),
                      ("Key object: the kettle, a dented copper kettle.", "He makes the kettle shine."), ("Key object: the dress, a small yellow cotton dress.", "She sews a white collar onto the dress with tiny stitches.")):
        film = _film(esya, is_, "He looks out of the window.")
        assert yarim_hafizasi(film) == (film, []), is_


def test_tas_ve_ahsap_oyma_ile_malzemesiyle_anlatilan_is_de_yarimdir():
    for esya, is_, soz in (("Key object: the puppet, a small wooden puppet with blue eyes.", "He carves the face of the puppet with a small knife.", "raw piece of wood"),
                           ("Key object: the statue, a white marble statue of an athlete.", "He carves the arm of the statue with a chisel.", "rough raw block of stone"),
                           ("Key object: the scarf, a long grey wool scarf.", "She knits row after row by the stove.", "two long knitting needles"),
                           ("Key object: the carpet, a red wool carpet with a blue bird.", "The weaver knots red wool and beats it down with a comb.", "bare stretched threads"),
                           ("Key object: the sword, a long steel sword with a brass hilt.", "He hammers the glowing sword on the anvil.", "glowing orange bar of hot metal"),
                           ("Key object: the jug, a brown clay jug with a round belly.", "She shapes the half-shaped jug with wet hands.", "wet dark clay"),
                           ("Key object: the vest, a thick green wool vest.", "She knits the vest by the window.", "two long knitting needles"),
                           ("Key object: the vest, a brown leather vest.", "She sews the vest by the window.", "one side open and held with pins"),
                           ("Key object: the scarf, a long grey wool scarf.", "She knits by the window.", "two long knitting needles"),
                           ("Key object: the horse, a small wooden horse.", "She lifts the small half-carved wooden horse to the light.", "raw piece of wood"),
                           ("Key object: the axe, an iron axe with an ash handle.", "He hammers a half-forged axe.", "glowing orange bar"),
                           ("Key object: the boat, a small blue wooden fishing boat.", "He nails the planks of the boat.", "its curved ribs bare")):
        yeni, _ = yarim_hafizasi(_film(esya, is_, "He looks out of the window."))
        assert _haller(yeni) == [True, False] and soz in yeni, is_


def test_ara_plan_kendi_sahnesinin_halini_alir():
    film = _film(SEPET, "He weaves the willow twigs into a small basket.", "He hangs the basket on a branch.")
    ara = f"{SEPET} A twig bends in the sunlight. Close-up of the basket."
    _, aralar = yarim_hafizasi(film, [(0, ara), (1, ara)])
    assert "still only half woven" in aralar[0][1] and aralar[1][1] == ara


def test_acik_hafizasi_yarim_hali_de_yazar():           # yeniden çizim ve sadeleştirme yalnız onu çağırır
    film = _film(SEPET, "He weaves the willow twigs into a small basket.", "He hangs the basket on a branch.")
    assert acik_hafizasi(film)[0] == yarim_hafizasi(film)[0] != film


def test_yari_bitmis_esya_onarilmis_sayilmaz():
    tarif = "the basket, a tiny willow basket with slightly frayed edges."
    assert onarilmis(tarif, "He lifts the half-finished basket.") == tarif
    assert onarilmis(tarif, "He lifts the finished basket.") == "the basket, a tiny willow basket, now mended, whole and complete."
