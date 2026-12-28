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


def _uret(tmp_path, monkeypatch, sahneler, iz, deneme=4, yukle=None):
    """iz(no, kod): çizilen görseldeki yüzlerin izleri, büyükten küçüğe. Dönen: (sonuç, [(metin, referans görseller, görsel)])."""
    from PIL import Image

    monkeypatch.setenv("MERT_YUZ_KIMLIK", "1")
    cizimler, izler = [], {}
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: list(p))
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [0.6 for _ in a])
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
    return k.kareleri_uret(sahneler, 16, 16, 7, deneme, str(tmp_path), "cpu"), cizimler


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
