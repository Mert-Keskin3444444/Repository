"""Kareleri gerçek fotoğrafa çeviren adım (otonom_gercek): yüz, ten ve el gerçek görünsün; model yoksa kareler eskisi gibi çizilsin."""
import os
import subprocess
import sys

import numpy as np
import pytest
from conftest import RUNPOD_DIR, VIDEO_ROOT
from PIL import Image

sys.path[:0] = [str(VIDEO_ROOT), str(RUNPOD_DIR)]

import otonom_gercek as g  # noqa: E402
import otonom_kareler as k  # noqa: E402
import otonom_kimlik as kimlik  # noqa: E402

KURYE = "A courier in his twenties, a wiry man with short black hair, a thin moustache and an orange rain jacket"
KADIN = "Second character: the old woman, a thin woman of eighty with short white hair and a dark green wool coat. "
YER = "A narrow street at night. The stairway stands on the left, the shops stand on the right"
STIL = "Film still, 35mm."
SAHNELER = [f"{KURYE}. {YER}. {x} {STIL}" for x in ("He looks at the door. Close-up of the face.", f"{KADIN}He helps the old woman down the stairs.")]


@pytest.mark.parametrize("son, olur", [("Real live-action film frame shot on 35mm.", True), ("Animated 2D cartoon film look.", False), ("Hand-painted anime film look.", False),
                                       ("High-end stylized 3D animated feature look.", False), ("Macro miniature diorama look.", False)])
def test_yalniz_gercekci_tarzda_calisir(monkeypatch, son, olur):
    monkeypatch.setenv("MERT_GERCEK", "1")
    assert g.acik(son) == olur
    monkeypatch.setenv("MERT_GERCEK", "0")
    assert not g.acik(son)


class Sahte(g.Gercek):
    """Ağı olmayan çizen: çizdiği karenin rengi (200, sıra, 0)."""

    def __init__(self, metinler, bozuk=()):
        self.cihaz, self.dustu, self.dokunulan, self.yuz, self.bozuk = "cpu", False, 0, 0, bozuk
        self.kod, self.cagri, self.metinden, self.kareden = metinler, [], "metin", "kare"

    def _ciz(self, pipe, ad, w, h, tohum, **ek):
        if self.dustu:
            return None
        self.cagri.append((pipe, ad, w, h, ek.get("strength")))
        if ad in self.bozuk or ad[0] in self.bozuk:
            self.dustu = True
            return None
        return Image.new("RGB", (w, h), (200, len(self.cagri), 0))


def _uret(tmp_path, monkeypatch, sahneler, yuzler=lambda kare: [], bozuk=(), **ek):
    """(sonuç, sahte çizen, klein'e giden [(metin, örnek sayısı)])"""
    monkeypatch.setenv("MERT_GERCEK", "1")
    monkeypatch.setenv("MERT_YUZ_KIMLIK", "1")
    klein, cizen = [], []
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: list(p))
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [0.6 for _ in a])
    monkeypatch.setattr(k, "rengi_koru", lambda yeni, eski: yeni)
    monkeypatch.setattr(k, "ciz", lambda pipe, kod, w, h, tohum, cihaz, ref=None: klein.append((kod, len(ref or []))) or Image.new("RGB", (w, h), (0, 0, 200)))
    monkeypatch.setattr(kimlik, "kiyas_yukle", lambda: yuzler)
    monkeypatch.setattr(g, "Gercek", lambda metinler, cihaz: cizen.append(Sahte(metinler, bozuk)) or cizen[0])
    s = k.kareleri_uret(sahneler, 64, 112, 7, 1, str(tmp_path), "cpu", **ek)
    return s, cizen[0] if cizen else None, klein


def test_ana_kare_ve_portre_bastan_sahneler_kleinden_sonra_cizilir(tmp_path, monkeypatch):
    s, cizen, klein = _uret(tmp_path, monkeypatch, SAHNELER)
    adlar = [(x[0], x[1] if isinstance(x[1], str) else x[1][0]) for x in cizen.cagri]
    assert adlar == [("metin", "ek"), ("metin", "ana"), ("kare", "sahne"), ("kare", "sahne")]
    assert not any("Wide master shot" in m for m, _ in klein) and all(n for _, n in klein)          # klein yalnız örneğe bakarak çizer
    assert all(Image.open(y).getpixel((5, 5))[0] == 200 for y in [s["ana"], *s["kareler"]])
    assert s["gercek"] == {"kare": 2, "yuz": 0, "dustu": False}
    metin = cizen.kod["sahne", 1]
    assert metin.startswith(g.FOTOGRAF) and "a wiry man with short black hair" in metin and "thin woman of eighty" in metin and "helps the old woman" in metin and "reference" not in metin
    assert all(x[4] == g.GUC for x in cizen.cagri if x[0] == "kare")


def test_cizgi_filmde_model_hic_acilmaz(tmp_path, monkeypatch):
    s, cizen, klein = _uret(tmp_path, monkeypatch, [x.replace(STIL, "Animated 2D cartoon film look.") for x in SAHNELER])
    assert cizen is None and s["gercek"] == {} and any("Wide master shot" in m for m, _ in klein)


@pytest.mark.parametrize("bozuk", ["ana", "sahne"])
def test_model_duserse_kareler_eskisi_gibi_cikar(tmp_path, monkeypatch, bozuk):
    s, cizen, klein = _uret(tmp_path, monkeypatch, SAHNELER, bozuk=(bozuk,))
    assert s["gercek"]["dustu"] and len(s["kareler"]) == 2 and all(Image.open(y).getpixel((5, 5)) == (0, 0, 200) for y in s["kareler"])
    assert any("Wide master shot" in m for m, _ in klein) == (bozuk == "ana")


def test_model_acilamazsa_is_surer(monkeypatch, capsys):
    monkeypatch.setenv("MERT_GERCEK", "1")

    def patla(*_):
        raise OSError("ağırlık yok")
    monkeypatch.setattr(g, "Gercek", patla)
    assert g.hazirla(STIL, {"ana": "x"}, "cpu") is None and "açılamadı" in capsys.readouterr().out


def test_kartta_dusen_cizim_kareyi_geri_verir(monkeypatch):
    c = object.__new__(g.Gercek)
    c.cihaz, c.dustu, c.dokunulan, c.yuz, c.kod, c.metinden, c.kareden = "cpu", False, 0, 0, {"ana": 1}, None, None
    kac = []
    monkeypatch.setattr(g, "cizdir", lambda *a, **b: kac.append(1) or (_ for _ in ()).throw(RuntimeError("out of memory")))
    kare = Image.new("RGB", (32, 48))
    assert c.dokun(kare, "ana", 1) is kare and c.ciz("ana", 32, 48, 1) is None and c.yuzleri_ciz(kare, [(_yuz(), "ana")], 1) is kare
    assert c.dustu and len(kac) == 1 and c.dokunulan == c.yuz == 0          # düşen model bir daha denenmez


def _yuz(boy=0.08, kutu=(20, 20, 9, 9), iz=(1, 0, 0)):
    return {"boy": boy, "kutu": kutu, "donuk": 0.0, "iz": np.array(iz, np.float32)}


def test_kucuk_yuz_yakindan_cizilir_buyuk_ve_okunmayan_yuze_dokunulmaz():
    c = Sahte({})
    kare = c.yuzleri_ciz(Image.new("RGB", (64, 112), (0, 0, 200)), [(_yuz(0.3), "a"), (_yuz(), "b"), (_yuz(0.01), "c")], 1)
    assert [x[1:] for x in c.cagri] == [("b", g.YUZ_BOY, g.YUZ_BOY, g.YUZ_GUC)] and c.yuz == 1
    assert kare.getpixel((24, 24))[0] == 200 and kare.getpixel((45, 24)) == (0, 0, 200) and kare.getpixel((24, 60)) == (0, 0, 200)


def test_yuz_kare_kenarindaysa_kirpik_tasmaz():
    for kutu in ((0, 0, 30, 36), (170, 300, 30, 40), (60, 100, 140, 170)):
        sol, ust, sag, alt = g.yuz_yeri(kutu, 200, 340)
        assert 0 <= sol and 0 <= ust and sag <= 200 and alt <= 340 and sag - sol == alt - ust
        yeni = g.yuzu_koy(Image.new("RGB", (200, 340)), Image.new("RGB", (640, 640), "white"), (sol, ust, sag, alt), kutu)
        assert yeni.size == (200, 340) and yeni.getpixel((int(kutu[0] + kutu[2] / 2), int(kutu[1] + kutu[3] / 2))) == (255, 255, 255)


def test_yandaki_yuze_degmez():
    """Omuz omuza duran üç kişide birinin kırpığında ötekinin yarım yüzü de vardır; o yeniden çizilirken bozulmuştu."""
    kare, kutu = Image.new("RGB", (400, 400)), (100, 100, 40, 50)
    yeni = np.asarray(g.yuzu_koy(kare, Image.new("RGB", (640, 640), "white"), g.yuz_yeri(kutu, 400, 400), kutu))
    assert yeni[:, 162:].max() == 0 and yeni[:, :78].max() == 0 and yeni[110:140, 105:135].min() == 255


KURYE_YUZU, KADIN_YUZU, BOZUK = (1, 0, 0), (0, 1, 0), (0.1, 0.05, 0.99)


IKILI = [SAHNELER[1], SAHNELER[1].replace("helps the old woman down the stairs", "holds the arm of the old woman")]


def _iki_portre(kucuk):
    """Portre çizimleri sırayla kuryenin ve yaşlı kadının yüzünü verir; ana karede kurye vardır, sahnelerde kucuk'teki yüzler."""
    portre = []

    def yuzler(kare):
        if kare.width == kare.height:
            portre.append(1)
            return [_yuz(0.3, iz=KURYE_YUZU if len(portre) == 1 else KADIN_YUZU)]
        return kucuk if len(portre) > 1 else [_yuz(0.1, iz=KURYE_YUZU if not portre else KADIN_YUZU)]
    return yuzler


def _kimler(cizen):
    return [x[1] if isinstance(x[1], str) else x[1][1].split(",")[0] for x in cizen.cagri if x[1] == "yuz" or x[1][0] == "kisi"]


def test_her_yuz_kendi_kisisinin_tarifiyle_cizilir(tmp_path, monkeypatch):
    """Kim olduğu yazılmayınca kadın kaptanın yüzü erkek çizilmişti. Bozuk yüz de sahibini bulur: karede sahnenin kişilerinden başkası yoktur."""
    sahne = [_yuz(0.1, iz=KADIN_YUZU), _yuz(0.09, (40, 60, 9, 9), BOZUK)]
    s, cizen, _ = _uret(tmp_path, monkeypatch, IKILI, _iki_portre(sahne))
    assert _kimler(cizen) == ["the old woman", "A courier in his twenties"] * 2 and s["gercek"]["yuz"] == 4
    metin = next(m for ad, m in cizen.kod.items() if ad[0] == "kisi" and ad[1].startswith("the old woman"))
    assert "woman of eighty" in metin and "short white hair" in metin and "coat" not in metin and STIL in metin


def test_kalabalikta_gecenler_kahramana_benzetilmez(tmp_path, monkeypatch):
    sahne = [_yuz(0.1, iz=KADIN_YUZU), _yuz(0.09, (40, 60, 9, 9), BOZUK), _yuz(0.08, (5, 60, 9, 9), BOZUK)]
    _, cizen, _ = _uret(tmp_path, monkeypatch, IKILI, _iki_portre(sahne))
    assert _kimler(cizen) == ["the old woman", "yuz", "yuz"] * 2


def test_hayvanli_sahnede_taninmayan_yuze_dokunulmaz(tmp_path, monkeypatch):
    """Yüz bulucu köpeği de yüz sayar: köpeğe insan yüzü çizilmesin."""
    sahne = [_yuz(0.1, iz=KURYE_YUZU), _yuz(0.09, (40, 60, 9, 9), BOZUK)]
    kopekli = [x.replace(KADIN, f"{KADIN}A shaggy brown dog follows them. ") for x in IKILI]
    _, cizen, _ = _uret(tmp_path, monkeypatch, kopekli, _iki_portre(sahne))
    assert _kimler(cizen) == ["A courier in his twenties"] * 2


def test_mertin_fotografindaki_yuze_dokunulmaz(tmp_path, monkeypatch):
    foto = tmp_path / "foto.jpg"
    Image.new("RGB", (64, 64)).save(foto)
    s, cizen, _ = _uret(tmp_path, monkeypatch, SAHNELER, lambda kare: [_yuz(0.25)], referans=str(foto), foto=True)
    assert s["yuzler"] and not any(x[1][0] == "portre" for x in cizen.cagri)
    s, cizen, _ = _uret(tmp_path, monkeypatch, SAHNELER, lambda kare: [_yuz(0.25)])
    assert any(x[1][0] == "portre" for x in cizen.cagri)


def test_kurulum_surumleri_koddan_alir_ve_yer_yoksa_isi_durdurmaz(tmp_path):
    betik = RUNPOD_DIR / "gercek_kurulum.sh"
    m = betik.read_text(encoding="utf-8")
    assert "g.MODEL_SURUM" in m and "g.AGIRLIK_SURUM" in m and len(g.MODEL_SURUM) == len(g.AGIRLIK_SURUM) == 40 and "gguf==" in m and "clear" not in m
    ortam = {**os.environ, "MERT_GERCEK": "0", "GORSEL_ENV": str(tmp_path / "yok"), "HF_HOME": str(tmp_path / "hf")}
    assert subprocess.run(["bash", str(betik)], env=ortam, capture_output=True).returncode == 0          # kapalıyken hiçbir şey inmez
