"""Yüz portresi ve kimlik ölçüsü (otonom_kimlik, otonom_kareler): aynı kişi her karede aynı yüzle çizilsin."""
import sys

import numpy as np
import pytest
from conftest import RUNPOD_DIR, VIDEO_ROOT

sys.path[:0] = [str(VIDEO_ROOT), str(RUNPOD_DIR)]

import otonom_denetci as d  # noqa: E402
import otonom_kareler as k  # noqa: E402
import otonom_kimlik as kimlik  # noqa: E402

KURYE = "A courier in his twenties, a wiry man with short black hair, a thin moustache and an orange rain jacket"
KADIN = "Second character: the old woman, a thin woman of eighty with short white hair, a dark green wool coat and a wooden cane. "
KUTU = "Key object: the medicine box, a small white cardboard box. "
YER = "A narrow street at night. The stairway stands on the left, the shops stand on the right"
STIL = "Film still, 35mm."


@pytest.mark.parametrize("tarif, kalan", [
    ("The old woman, a thin woman of eighty with short white hair, a dark green wool coat and a wooden cane.", "The old woman, a thin woman of eighty with short white hair."),
    ("A female boxer in her late twenties, muscular, with a shaved head, brown skin, a gold tooth and red gloves.", "A female boxer in her late twenties, with a shaved head, brown skin."),
    ("A fish seller in his fifties, short and round, with a thick black mustache and a white apron.", "A fish seller in his fifties, with a thick black mustache."),
    ("A man in his early forties with a lean, weathered build, dark brown hair and deep-set brown eyes.", "A man in his early forties, dark brown hair, deep-set brown eyes."),
    ("A man of sixty with salt and pepper hair and a cane.", "A man of sixty with salt and pepper hair.")])
def test_portrede_yalniz_yuz_anlatilir(tarif, kalan):
    """Elindeki baston yazılınca kadının iki omzunda iki baston, "gold tooth" yazılınca kapalı dudakta altın leke çizildi."""
    assert k.yuz_tarifi(tarif) == kalan


@pytest.mark.parametrize("tarif, son, var", [
    (KURYE, STIL, True), ("A copper robot with a round head", STIL, False), ("An astronaut, a woman in a white space suit", STIL, False),
    ("Two brothers, two men in grey coats", STIL, False), (KURYE, "2D animation, hand-drawn cartoon.", False), ("", STIL, False)])
def test_yuzu_portreye_uygun_kisi(tarif, son, var):
    assert k.yuzu_olan(tarif, son) is var


def test_ayni_yuz_iki_kisiye_verilmez():
    yuz = lambda *v: {"iz": np.array(v, np.float32) / np.linalg.norm(v)}  # noqa: E731
    genc, yasli = yuz(1, 0.0), yuz(0.6, 0.8)
    a, b = kimlik.eslestir([yuz(1, 0.1), yuz(0.5, 0.8)], [yasli, genc])
    assert a[0]["iz"][1] > 0.8 and b[0]["iz"][0] > 0.9 and a[1] > 0.9 < b[1]
    assert kimlik.eslestir([yuz(1, 0.1)], [yasli, genc])[0] is None


def test_yandan_gorunen_yuz_donuktur():
    assert kimlik.donuklugu([(10, 10), (30, 10), (20, 20), (13, 30), (27, 30)]) == pytest.approx(0)
    assert kimlik.donuklugu([(10, 10), (30, 10), (33, 20), (13, 30), (27, 30)]) > kimlik.DONUK
    egik = [(10, 10), (24.1, 24.1), (10, 24.1), (3, 24), (13, 34)]                            # başını omzuna eğmiş kişi yandan görünmüyor
    assert kimlik.donuklugu(egik) < 0.1


def test_kare_ortamina_opencv_eklenir():
    m = (RUNPOD_DIR / "denetci_kurulum.sh").read_text(encoding="utf-8")
    assert m.index("opencv-python-headless==") < m.index("exit 0") and "--no-deps" in m         # ağırlıklar hazırken de denetlenir


def _uret(tmp_path, monkeypatch, sahneler, iz, deneme=4, yukle=None, denetci=None, puan=0.6):
    """iz(no, kod): çizilen görseldeki yüzlerin izleri, büyükten küçüğe. Dönen: (sonuç, [(metin, referans görseller, görsel)])."""
    from PIL import Image

    monkeypatch.setenv("MERT_YUZ_KIMLIK", "1")
    cizimler, izler = [], {}
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: list(p))
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [puan for _ in a])
    monkeypatch.setattr(k, "rengi_koru", lambda yeni, eski: yeni)

    def ciz(pipe, kod, w, h, tohum, cihaz, ref=None):
        g = Image.new("RGB", (w, h), (90, 90, 90))
        izler[id(g)] = iz(len(cizimler), kod)
        cizimler.append((kod, ref or [], g))
        return g

    def yuzler(g):
        return [{"boy": 0.3 - 0.1 * n, "kutu": (2, 2, 4, 4), "donuk": 0.0, "iz": np.array(v, np.float32)} for n, v in enumerate(izler[id(g)])]
    monkeypatch.setattr(k, "ciz", ciz)
    monkeypatch.setattr(kimlik, "kiyas_yukle", yukle or (lambda: yuzler))
    return k.kareleri_uret(sahneler, 16, 16, 7, deneme, str(tmp_path), "cpu", denetci=denetci), cizimler


SAHNELER = [f"{KURYE}. {YER}. {x} {STIL}" for x in ("He looks at the door. Close-up of the face.", f"{KADIN}{KUTU}He gives the medicine box to the old woman.",
                                                       "He walks away from the camera, seen from behind.")]


def test_yuz_portresi_yuzun_gorundugu_sahneye_ornek_olur(tmp_path, monkeypatch):
    kadin = [(0, 1)]
    s, cizimler = _uret(tmp_path, monkeypatch, SAHNELER, lambda no, kod: kadin if "eighty" in kod and "reference image shows another" not in kod else [(1, 0), (0, 1)])
    portre = [x for x in cizimler if x[0].startswith("Close-up portrait")]
    assert [x["kim"] for x in s["yuzler"]] == ["kahraman", "ikinci_01"] and len(portre) == 2 and "cane" not in portre[1][0]
    assert all(x[1][0].size == (kimlik.PORTRE,) * 2 for x in portre) and (tmp_path / "yuz_kahraman.png").is_file() and (tmp_path / "yuz_ikinci_01.png").is_file()
    assert s["kisiler"] == [["kahraman"], ["kahraman", "ikinci_01"], []]
    bir, iki, uc = cizimler[-3:]
    assert bir[1][1:] == [portre[0][2]] and "The second reference image is the face of the main character up close: exactly these eyes" in bir[0]
    assert iki[1][3:] == [x[2] for x in portre] and "The fourth reference image is the face of the main character" in iki[0] and "the fifth is the face of the old woman" in iki[0]
    assert len(uc[1]) == 1 and "up close" not in uc[0]                                        # sırtı dönük kişinin yüzü yok


BEKCI = "A railway guard in his fifties, a lean man with a short grey beard and short grey hair, wearing a navy coat, a red cap and black trousers"
SAPKALI = [f"{BEKCI}. {YER}. {x} {STIL}" for x in ("He looks at the door. Close-up of the face.", f"{KADIN}He puts his red cap on the old woman's head and smiles.")]


def test_sapkasini_verenin_o_sahnedeki_portresi_sapkasizdir(tmp_path, monkeypatch):
    """Şapkalı portreye bakan karede bekçinin kendi başında ikinci bir şapka kaldı; öteki sahneler şapkalı portreyle çizilir."""
    s, cizimler = _uret(tmp_path, monkeypatch, SAPKALI, lambda no, kod: [(0, 1)] if "eighty" in kod and "reference image shows another" not in kod else [(1, 0), (0, 1)])
    sapkali, kadin, acik = (x for x in cizimler if x[0].startswith("Close-up portrait"))
    assert "wears no hat: short grey hair covers the top of the head." in acik[0] and "no hat" not in sapkali[0] + kadin[0] and "cap" not in acik[0]
    assert [x["kim"] for x in s["yuzler"]] == ["kahraman", "ikinci_01", "kahraman_acik"] and s["kisiler"] == [["kahraman"], ["kahraman_acik", "ikinci_01"]]
    bir, iki = cizimler[-2:]
    assert bir[1][1] is sapkali[2] and [x is y for x, y in zip(iki[1][-2:], (acik[2], kadin[2]))] == [True, True]


@pytest.mark.parametrize("tarif, son", [
    ("A man of sixty with salt and pepper hair and a straw hat.", "no hat: salt and pepper hair covers the top of the head."),
    ("A woman in her thirties, freckled fair skin, long red hair, a wool beanie.", "no hat: long red hair covers the top of the head."),
    ("A girl of nine with long, curly red hair and a hat.", "no hat: long, curly red hair covers the top of the head."),
    ("A bald man in his fifties in a cap.", "no hat and the top of the head is visible.")])
def test_basi_acik_portrede_kendi_saci_yazilir(tarif, son):
    """Yalnız "the head is bare" denince kır saçlı bekçi kel çizildi."""
    assert k.basi_acik(tarif).endswith(son)


def test_yalniz_sapkasi_cikarken_gorunen_ikinci_kisi(tmp_path, monkeypatch):
    kadin = KADIN.replace("a dark green wool coat", "a blue wool hat, a dark green wool coat")
    s, cizimler = _uret(tmp_path, monkeypatch, [f"{KURYE}. {YER}. {x} {STIL}" for x in ("He looks at the door. Close-up of the face.", f"{kadin}The old woman takes off her blue wool hat.")],
                        lambda no, kod: [(0, 1)] if "eighty" in kod and "reference image shows another" not in kod else [(1, 0), (0, 1)])
    assert s["kisiler"] == [["kahraman"], ["kahraman", "ikinci_01_acik"]] and (tmp_path / "yuz_ikinci_01_acik.png").is_file()
    assert [x["tarif"] for x in s["yuzler"]][1].startswith("the old woman") and "hat" not in s["yuzler"][1]["tarif"]


def test_sapkasi_cikmayan_portre_kullanilmaz(tmp_path, monkeypatch):
    s, cizimler = _uret(tmp_path, monkeypatch, SAPKALI, lambda no, kod: [(1, 0), (0, 1)],
                        denetci=lambda c: lambda g, soru: [0.05 if x[1] == "Is the man wearing a cap?" else 1.0 for x in soru])
    assert sum("wears no hat" in x[0] for x in cizimler) == 4 and "kahraman_acik" not in [x["kim"] for x in s["yuzler"]]
    assert "up close" not in cizimler[-1][0]            # portresiz, eskisi gibi çizilir


@pytest.mark.parametrize("tarif, sorulan", [
    (KURYE, {"ten", "bozuk"}), ("A woman in her thirties, freckled fair skin, long red hair, a green raincoat", {"ten", "bozuk"}),
    ("A fisherman in his sixties, a scar across the left eyebrow, a grey beard, a glass of tea", {"ten", "bozuk"}),
    ("A young woman android with smooth porcelain skin, short silver hair, a white coat", {"bozuk"}), ("A boy with a wooden face, a red hat", {"bozuk"}),
    ("A man in his forties with a burnt, swollen face, a torn grey shirt", {"ten"}), ("A tall undead soldier with a deformed jaw, a rusty helmet", {"ten"}),
])
def test_portrede_oyuncak_gibi_ten_ve_yamuk_yuz_sorulur_tarifte_isteniyorsa_sorulmaz(tarif, sorulan):
    assert {x[0] for x in d.yuz_portre_sorulari(f"{tarif}.")} & {"ten", "bozuk"} == sorulan


@pytest.mark.parametrize("evet, gecer", [((0.38, 0.33), True), ((0.12, 0.10), True), ((0.91, 0.30), False), ((0.56, 0.30), False), ((0.20, 0.61), False)])
def test_ten_ve_yuz_sinirlari_olculen_portreleri_ayirir(evet, gecer):
    """Bilerek plastikleştirilen portreler 0,91 ve üstü, boyalı bebek gibi çizilen balıkçı 0,56, doğal çizilenler en çok 0,38 aldı."""
    assert d.notu([1 - p for p in evet], [d.TEN, d.BOZUK])[1] is gecer


def test_plastik_tenli_portre_ve_sahne_yuzu_baska_tohumla_yeniden_cizilir(tmp_path, monkeypatch):
    """Oyuncak gibi ten portrede kalırsa bütün sahnelere geçer; sahnenin kendi yüzüne de kırpılmış görüntüsünden bakılır."""
    portreler, yuzler = [], []

    def denet(gorsel, soru):
        if d.TEN not in soru:
            return [1.0] * len(soru)
        bakilan = yuzler if soru == [d.TEN] else portreler
        bakilan.append(gorsel)
        return [0.07 if x is d.TEN and len(bakilan) == 1 else 1.0 for x in soru]
    s, cizimler = _uret(tmp_path, monkeypatch, SAHNELER[:1] + SAHNELER[2:], lambda no, kod: [(1, 0)], denetci=lambda c: denet)
    portre = [x[2] for x in cizimler if x[0].startswith("Close-up portrait")]
    sahne = [x for x in cizimler if "face of the main character up close" in x[0]]
    assert portreler == portre and len(portre) == 2 and len(s["yuzler"]) == 1
    assert len(sahne) == len(yuzler) == 2 and all(x[1][1] is portre[1] for x in sahne) and yuzler[0].size == (kimlik.PORTRE,) * 2
    assert s["gecmeyen"] == ["", ""]                    # sırtı dönük sahnede yüz sorulmaz


def test_portresi_duzelmeyen_kisinin_sahnesi_bosuna_yeniden_cizilmez(tmp_path, monkeypatch):
    s, cizimler = _uret(tmp_path, monkeypatch, SAHNELER[:1] + SAHNELER[2:], lambda no, kod: [(1, 0)], denetci=lambda c: lambda g, soru: [0.07 if x is d.TEN else 1.0 for x in soru])
    assert sum(x[0].startswith("Close-up portrait") for x in cizimler) == 4 and len(s["yuzler"]) == 1
    assert sum("face of the main character up close" in x[0] for x in cizimler) == 1 and s["gecmeyen"] == ["", ""]


def test_plastik_ten_istenen_kiside_sahnede_de_sorulmaz(tmp_path, monkeypatch):
    sorulan = []
    kisi = "A young woman android with smooth porcelain skin, short silver hair, a white coat"
    s, _ = _uret(tmp_path, monkeypatch, [f"{kisi}. {YER}. She looks at the door. Close-up of the face. {STIL}"], lambda no, kod: [(1, 0)],
                 denetci=lambda c: lambda g, soru: sorulan.extend(x[0] for x in soru) or [1.0] * len(soru))
    assert "ten" not in sorulan


def test_baskasina_benzeyen_yuz_portreyle_duzeltilir(tmp_path, monkeypatch):
    """Üç sahnede üç ayrı kurye çiziliyordu: yüzü tutmayan kare kabul edilmez. Düzeltme bakışı kameraya çevirdiği için son denemeye kalır."""
    sahne = lambda kod: kod.startswith("Close-up") and "portrait photograph of the same" not in kod  # noqa: E731
    s, cizimler = _uret(tmp_path, monkeypatch, SAHNELER[:1] + SAHNELER[2:], lambda no, kod: [(0.1, 0.99)] if sahne(kod) else [(1, 0)])
    i = next(n for n, x in enumerate(cizimler) if sahne(x[0]))
    kare, onarim = cizimler[i], cizimler[i + 3]
    assert cizimler[i][0] == cizimler[i + 1][0] == cizimler[i + 2][0] and onarim[0] == d.yuz_onarim_metni(KURYE + ".") and onarim[1] == [kare[2], cizimler[1][2]]
    assert "The man in the orange" in onarim[0] and s["gecmeyen"] == ["", ""]


def test_ana_karede_yuz_okunmazsa_ya_da_opencv_yoksa_eskisi_gibi_cizilir(tmp_path, monkeypatch):
    def yok():
        raise ImportError("cv2")
    s, cizimler = _uret(tmp_path / "a", monkeypatch, SAHNELER, lambda no, kod: [])
    t, cizimler2 = _uret(tmp_path / "b", monkeypatch, SAHNELER, lambda no, kod: [], yukle=yok)
    monkeypatch.setattr(kimlik, "acik", lambda: False)
    k.kareleri_uret(SAHNELER, 16, 16, 7, 4, str(tmp_path / "c"), "cpu")
    metin = [x[0] for x in cizimler]
    assert s["yuzler"] == t["yuzler"] == [] and s["kisiler"] == [[], [], []] and len(metin) == len(set(metin))
    assert metin == [x[0] for x in cizimler2[:len(metin)]] == [x[0] for x in cizimler2[len(metin):]]


@pytest.mark.parametrize("sahnede, cizim, kusur", [((1.0, 0.0), 1, ""), ((0.0, 1.0), 4, "yuz")])
def test_yuzu_taninan_kare_benzerligi_dusuk_diye_elenmez(tmp_path, monkeypatch, sahnede, cizim, kusur):
    """Eğilen çocuğun karesi ana kareye 0,13-0,24 benziyordu, yüzü ise portresinin yüzüydü (1 Ocak, 21:00)."""
    yuzu, film = "The second reference image is the face of the main character up close", [SAHNELER[0], SAHNELER[0].replace("looks at the door", "turns to the window")]
    sonuc, cizimler = _uret(tmp_path, monkeypatch, film, lambda no, kod: [sahnede if yuzu in kod else (1.0, 0.0)], denetci=lambda c: lambda g, q: [0.95 for _ in q], puan=0.2)
    assert len([x for x in cizimler if yuzu in x[0]]) == 2 * cizim and sonuc["gecmeyen"] == [kusur] * 2
