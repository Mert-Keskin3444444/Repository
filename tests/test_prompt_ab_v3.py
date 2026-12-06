"""A/B kör değerlendirmesi (ab07 dans keskinliği, ab09 titreme) düzeltmeleri ve A/B üreticisinin
yarıda kalınca gizli eşleşmeyi bozmaması."""
import json
import os
import sys

KOK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, os.path.join(KOK, "video"))
sys.path.insert(0, os.path.join(KOK, "video", "runpod"))
import ab_uret  # noqa: E402
import prompt_gelistir as g  # noqa: E402
import prompt_zenginlestir as z  # noqa: E402


# ---------------------------------------------------------------- prompt_gelistir (canlı site)
def test_dans_tam_boy_ve_tum_vucut_odakta():
    s = g.gelistir("çatıda dans eden genç adam", dikey=True)["prompt"]
    assert "full shot" in s.lower()
    assert "85mm" not in s and "shallow depth of field" not in s
    assert "whole body in sharp focus" in s
    assert "body-roll" not in s and "trace fluid paths" not in s


def test_kosu_ve_ziplama_tam_boy():
    for fikir in ("parkta koşan genç kadın", "trambolinde zıplayan çocuk"):
        s = g.gelistir(fikir)["prompt"]
        assert "whole body" in s and "85mm" not in s, fikir


def test_kullanicinin_kamera_istegi_aktiviteyi_ezer():
    s = g.gelistir("dans eden kadın, sabit kamera")["prompt"]
    assert "Fixed camera on a tripod" in s
    s = g.gelistir("dans eden kadın, etrafında dönen kamera")["prompt"]
    assert "orbits around" in s and "chest height" not in s


def test_oturan_kisi_portre_kalibinda_kalir():
    s = g.gelistir("sandalyede oturan kadın kitap okuyor")["prompt"]
    assert "85mm" in s and "full shot" not in s.lower()


def test_dalgalar_sabit_pozlama_ister():
    s = g.gelistir("fırtınalı denizde dev dalgalar kayalara çarpıyor")["prompt"]
    assert "exposure stay even" in s
    assert "twice the height" not in s


def test_dalga_aktivitesi_insana_uygulanmaz():
    s = g.gelistir("sahilde dalgalara bakan kadın")["prompt"]
    assert "waves roll in at a steady rhythm" not in s


# ---------------------------------------------------------------- prompt_zenginlestir (generate.py)
def test_zenginlestir_dans_portre_degil():
    assert z._tespit_sahne("A young man dances on a rooftop") == "human_action"
    s = z.zenginlestir("A young man dances on a rooftop")
    assert "85mm" not in s and "shallow depth of field" not in s and "whole body" in s


def test_zenginlestir_portre_degismedi():
    assert z._tespit_sahne("A portrait of a woman smiling") == "portrait"


def test_zenginlestir_kamera_tekrar_eklenmez():
    s = z.zenginlestir("Storm waves crash against rocks, fixed camera on a tripod")
    assert s.lower().count("camera") == 1, s
    assert "aerial drift" not in s and "dolly" not in s and "tracking shot" not in s


def test_zenginlestir_titreme_istemez():
    for p in ("A robot in a futuristic lab", "Ocean waves at sunset", "A spaceship over a planet"):
        assert "flicker" not in z.zenginlestir(p), p


# ---------------------------------------------------------------- A/B listesi ve üretici
def _liste():
    with open(os.path.join(KOK, "video", "promptlar", "ab_test_listesi.json"), encoding="utf-8") as f:
        return json.load(f)


def test_ab_listesi_20_cift():
    t = _liste()["testler"]
    assert len(t) == 20 and len({x["id"] for x in t}) == 20
    for x in t:
        assert x["eski"].strip() and x["yeni"].strip() and x["eski"] != x["yeni"], x["id"]


def test_ab09_ve_ab07_revize():
    t = {x["id"]: x for x in _liste()["testler"]}
    assert "twice the height" not in t["ab09"]["yeni"]
    assert "body-roll" not in t["ab07"]["yeni"] and "whole body in sharp focus" in t["ab07"]["yeni"]


def _sahte_uret(kayit):
    def uret(prompt, yol, seed=42):
        kayit.append((os.path.basename(yol), prompt, seed))
        with open(yol, "wb") as f:
            f.write(b"0" * 20_000)
    return uret


def test_yarida_kalan_calisma_eslesmeyi_korur(tmp_path, monkeypatch):
    monkeypatch.setattr(ab_uret, "CIKTI", str(tmp_path))
    test = {"id": "ab99", "baslik": "x", "eski": "ESKI", "yeni": "YENI", "seed": 7}
    eslesme, kayit = {}, []
    ab_uret.cift_uret(test, eslesme, _sahte_uret(kayit))
    ilk = dict(eslesme["ab99"])
    assert {p for _, p, _ in kayit} == {"ESKI", "YENI"} and {s for *_, s in kayit} == {7}
    assert kayit[0][1] == test[ilk["A"]]

    for _ in range(20):  # tekrar çalıştırmalar atamayı değiştirmemeli, video üretmemeli
        kayit.clear()
        ab_uret.cift_uret(test, eslesme, _sahte_uret(kayit))
        assert kayit == [] and eslesme["ab99"]["A"] == ilk["A"]


def test_prompt_degisince_cift_yeniden_uretilir(tmp_path, monkeypatch):
    monkeypatch.setattr(ab_uret, "CIKTI", str(tmp_path))
    test = {"id": "ab98", "baslik": "x", "eski": "ESKI", "yeni": "YENI"}
    eslesme, kayit = {}, []
    ab_uret.cift_uret(test, eslesme, _sahte_uret(kayit))
    kayit.clear()
    ab_uret.cift_uret(dict(test, yeni="YENI v3"), eslesme, _sahte_uret(kayit))
    assert len(kayit) == 2 and "YENI v3" in {p for _, p, _ in kayit}
    a = eslesme["ab98"]["A"]
    assert next(p for n, p, _ in kayit if n.endswith("_A.mp4")) == dict(test, yeni="YENI v3")[a]


def test_eski_surum_eslesme_yalnizca_revize_ciftleri_yeniden_uretir(tmp_path, monkeypatch):
    monkeypatch.setattr(ab_uret, "CIKTI", str(tmp_path))
    for ad in ("ab01_A.mp4", "ab01_B.mp4", "ab07_A.mp4", "ab07_B.mp4"):
        (tmp_path / ad).write_bytes(b"0" * 20_000)
    eslesme = {"ab01": {"A": "eski", "B": "yeni", "baslik": "x"},
               "ab07": {"A": "yeni", "B": "eski", "baslik": "y"}}
    kayit = []
    ab_uret.cift_uret({"id": "ab01", "baslik": "x", "eski": "E", "yeni": "Y"}, eslesme, _sahte_uret(kayit))
    assert kayit == [] and eslesme["ab01"]["A"] == "eski"
    ab_uret.cift_uret({"id": "ab07", "baslik": "y", "eski": "E", "yeni": "Y3", "revizyon": 3},
                      eslesme, _sahte_uret(kayit))
    assert len(kayit) == 2
