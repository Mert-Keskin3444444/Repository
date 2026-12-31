"""Kareleri gerçek fotoğrafa çeviren adım (otonom_gercek): yüz, ten ve el gerçek görünsün; model yoksa kareler eskisi gibi çizilsin."""
import os
import subprocess
import sys
import types
import weakref

import numpy as np
import pytest
from conftest import RUNPOD_DIR, VIDEO_ROOT
from PIL import Image

sys.path[:0] = [str(VIDEO_ROOT), str(RUNPOD_DIR)]

import otonom_el  # noqa: E402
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


BALIKCI = "A fisherman in his forties, with a short grey beard, wearing a mustard yellow raincoat, dark wool trousers and brown leather boots. A stone pier on a grey sea."


@pytest.mark.parametrize("olay, gorunen, gizli", [
    ("He hauls the rope, boots digging into the stones. Waist-up medium shot at eye level.", ["yellow raincoat", "hauls the rope"], ["trousers", "boots"]),
    ("He wades waist-deep through the churning water. Full-body shot at eye level.", ["yellow raincoat", "waist-deep"], ["trousers", "boots"]),
    ("He runs along the pier. Full-body shot at eye level.", ["yellow raincoat", "trousers", "leather boots"], []),
    ("His fingers tie the wet rope. Extreme close-up of his fingers, macro shot.", ["fisherman", "yellow raincoat"], ["trousers", "boots"]),
    ("The wet rope tightens around the iron ring. Extreme close-up of the ring, macro shot.", ["stone pier", "iron ring"], ["fisherman", "raincoat"]),
    ("He throws his raincoat over the girl. Waist-up medium shot at eye level.", ["The girl, a child of six", "red sweater"], ["jeans", "boots"]),
])
def test_kadrajda_gorunmeyen_giysi_gercek_modele_de_yazilmaz(olay, gorunen, gizli):
    """Beline kadar sudaki balıkçının tarifindeki bot, suyun üstüne bir bot çizdirdi (29 Aralık denemesi)."""
    kiz = "the girl, a child of six in a red sweater, blue jeans and white shoes." if "girl" in olay else ""
    metin = k.gercek_sozu(BALIKCI, olay, STIL, kiz)
    assert metin.startswith(g.FOTOGRAF) and metin.endswith(STIL) and "stone pier" in metin
    assert all(x in metin for x in gorunen) and not any(x in metin for x in gizli), metin


def test_elin_ayrinti_cekiminde_yuz_tarifi_yazilmaz():
    """Bebek provası (31 Aralık): "bald with a white mustache" çaydanlığı döken elin karesinin köşesine şapkalı bir baş çizdirdi."""
    dede = "An old man of seventy-two, thin, bald with a white mustache, wearing a grey wool cardigan and brown trousers. A small wooden cabin."
    metin = k.gercek_sozu(dede, "He pours hot water from the kettle into a tin cup. A close-up shot of his hands.", STIL)
    assert f"{k.EL_AYRINTISI} an old man of seventy-two, thin, wearing a grey wool cardigan" in metin and "mustache" not in metin and "wooden cabin" in metin
    bebek = "the baby, a 6-month-old baby wrapped in a yellow blanket."
    for olay, ikinci in (("The baby grabs the spoon. A close-up shot of the baby's hand.", bebek), ("They pull the rope. A close-up shot of their hands.", bebek),
                         ("She ties the rope. A close-up shot of her hands.", "the nurse, a woman in a white coat."), ("The hot water fills the cup. A close-up shot of the tin cup.", "")):
        assert k.EL_AYRINTISI not in k.gercek_sozu(dede, olay, STIL, ikinci), olay
    assert k.EL_AYRINTISI not in k.gercek_sozu("A small brown dog with a red collar. A stone street.", "He digs the soil. A close-up shot of his paws.", STIL)
    assert "mustache" in k.gercek_sozu(dede, "He pours hot water into a tin cup. Medium shot.", STIL)           # yüzün göründüğü çekimde tarif durur
    # Şapka, kask, gözlük de başı çağırır; eldiven ve mont kalır
    for tarif, kalan in (("A miner with a yellow helmet and a headlamp, wearing dirty orange overalls.", "a miner, wearing dirty orange overalls."),
                         ("A climber wearing a red helmet, a blue jacket and black gloves.", "a climber wearing a blue jacket and black gloves."),
                         ("A fisherman of forty, with a short grey beard, wearing a yellow raincoat and a navy wool cap.", "a fisherman of forty, wearing a yellow raincoat.")):
        assert f"{k.EL_AYRINTISI} {kalan} A stone pier." in k.gercek_sozu(f"{tarif} A stone pier.", "He ties a rope. A close-up shot of his hands.", STIL)


class Sahte(g.Gercek):
    """Ağı olmayan çizen: çizdiği karenin rengi (200, sıra, 0)."""

    def __init__(self, metinler, bozuk=()):
        self.cihaz, self.dustu, self.dokunulan, self.yuz, self.el, self.supheli, self.bozuk = "cpu", False, 0, 0, 0, 0, bozuk
        self.kod, self.cagri, self.metinden, self.kareden = metinler, [], "metin", "kare"

    def _ciz(self, pipe, ad, w, h, tohum, **ek):
        if self.dustu:
            return None
        self.cagri.append((getattr(self, pipe), ad, w, h, ek.get("strength")))
        if ad in self.bozuk or ad[0] in self.bozuk:
            self.dustu = True
            return None
        return Image.new("RGB", (w, h), (200, len(self.cagri), 0))


_OLCER = 0.6           # yakından çizilen kırpığın eskisine benzerliği
_SARAN = {}            # "klein", "olcer": çizeni ya da ölçeri saran


def _uret(tmp_path, monkeypatch, sahneler, yuzler=lambda kare: [], bozuk=(), yargic=None, deneme=1, **ek):
    """(sonuç, sahte çizen, klein'e giden [(metin, örnek sayısı)])"""
    monkeypatch.setenv("MERT_GERCEK", "1")
    monkeypatch.setenv("MERT_YUZ_KIMLIK", "1")
    klein, cizen = [], []
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: list(p))
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    olcer, ciz = lambda ana, a: [_OLCER if x.size == (g.YUZ_BOY, g.YUZ_BOY) else 0.6 for x in a], lambda pipe, kod, w, h, tohum, cihaz, ref=None: (
        klein.append((kod, len(ref or []))) or Image.new("RGB", (w, h), (0, 0, 200)))
    monkeypatch.setattr(k, "olcer_yukle", lambda c: _SARAN.get("olcer", lambda x: x)(olcer))
    monkeypatch.setattr(k, "rengi_koru", lambda yeni, eski: yeni)
    monkeypatch.setattr(k, "ciz", _SARAN.get("klein", lambda x: x)(ciz))
    monkeypatch.setattr(kimlik, "kiyas_yukle", lambda: yuzler)
    monkeypatch.setattr(otonom_el, "hazir", lambda: bool(yargic))
    monkeypatch.setattr(otonom_el, "puan", yargic)
    monkeypatch.setattr(g, "Gercek", lambda metinler, cihaz: cizen.append(Sahte(metinler, bozuk)) or cizen[0])
    monkeypatch.setattr(k, "BASLADI", 0.0)
    monkeypatch.setattr(k, "time", types.SimpleNamespace(monotonic=lambda: 100.0 * len(klein)))          # klein'in her çizimi 100 saniye
    s = k.kareleri_uret(sahneler, 64, 112, 7, deneme, str(tmp_path), "cpu", **ek)
    return s, cizen[0] if cizen else None, klein


def test_ana_nesnenin_tarifi_gercek_modele_de_yazilir():
    """31 Aralık, saatçi provası: "the watch" yalnız adıyla gidince kadının elindeki cep saati kaşığa ve telefona benzer bir levhaya döndü."""
    saat = "the watch, a round silver pocket watch with a white dial."
    metin = k.gercek_sozu(BALIKCI, "He leans in. He opens the watch with a thin tool. His eyes narrow. Medium shot.", STIL, "", "", saat)
    assert "He opens the watch with a thin tool. The watch is a round silver pocket watch with a white dial. His eyes narrow." in metin
    for olay in ("He looks at the sea. Medium shot.", "He opens the box. Close-up."):              # sahnede geçmeyen nesne karede belirmesin
        assert k.gercek_sozu(BALIKCI, olay, STIL, "", "", saat) == k.gercek_sozu(BALIKCI, olay, STIL)
    assert "The gloves, a pair of worn leather gloves." in k.gercek_sozu(BALIKCI, "He pulls on the gloves. Medium shot.", STIL, "", "", "the gloves, a pair of worn leather gloves.")


def test_ana_kare_ve_portre_bastan_sahneler_kleinden_sonra_cizilir(tmp_path, monkeypatch):
    s, cizen, klein = _uret(tmp_path, monkeypatch, SAHNELER)
    adlar = [(x[0], x[1] if isinstance(x[1], str) else x[1][0]) for x in cizen.cagri]
    assert adlar == [("metin", "ek"), ("metin", "ana"), ("kare", "sahne"), ("kare", "sahne")]
    assert not any("Wide master shot" in m for m, _ in klein) and all(n for _, n in klein)          # klein yalnız örneğe bakarak çizer
    assert all(Image.open(y).getpixel((5, 5))[0] == 200 for y in [s["ana"], *s["kareler"]])
    assert s["gercek"] == {"kare": 2, "yuz": 0, "el": 0, "supheli_el": 0, "dustu": False}
    assert s["son"] == STIL and s["metinler"] == [cizen.kod["sahne", i] for i in range(2)]          # klip yolu bunlarla aynı modelden geçer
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
    assert g.hazirla(STIL, {"ana": "x"}, "cpu") is None and "açılamadı" in capsys.readouterr().out and g.hata == "OSError"
    assert g.hazirla("Animated 2D cartoon film look.", {}, "cpu") is None and g.hata == ""


def test_acilamayan_modelin_nedeni_kare_kaydina_girer(tmp_path, monkeypatch):
    """Podun günlüğüne giren yok: not yazılmazsa yüzler yine yapay çıkınca modelin hiç çalışmadığı anlaşılmaz."""
    s, _, _ = _uret(tmp_path / "a", monkeypatch, SAHNELER)
    assert s["gercek_hata"] == "" and s["gercek"] and not s["yargicsiz"]
    asil = g.hazirla

    def hazirla(*a):
        monkeypatch.setattr(g, "Gercek", lambda *_: (_ for _ in ()).throw(OSError("ağırlık yok")))
        return asil(*a)
    monkeypatch.setattr(g, "hazirla", hazirla)
    s, _, _ = _uret(tmp_path / "b", monkeypatch, SAHNELER)
    assert s["gercek_hata"] == "OSError" and s["gercek"] == {} and len(s["kareler"]) == 2


def test_kartta_dusen_cizim_kareyi_geri_verir(monkeypatch):
    c = object.__new__(g.Gercek)
    c.cihaz, c.dustu, c.dokunulan, c.yuz, c.kod, c.metinden, c.kareden = "cpu", False, 0, 0, {"ana": 1}, None, None
    kac = []
    monkeypatch.setattr(g, "cizdir", lambda *a, **b: kac.append(1) or (_ for _ in ()).throw(RuntimeError("out of memory")))
    kare = Image.new("RGB", (32, 48))
    assert c.dokun(kare, "ana", 1) is kare and c.ciz("ana", 32, 48, 1) is None and c.yuzleri_ciz(kare, [(_yuz(), "ana")], 1) is kare
    assert c.dustu and len(kac) == 1 and c.dokunulan == c.yuz == 0          # düşen model bir daha denenmez


@pytest.mark.parametrize("nerede", ["ciz", "dokun", "yuz", "el"])
def test_dusen_modelin_agi_karttan_iner(monkeypatch, nerede):
    """Kartta yer bitince ağ (7 GB) orada kalırsa sıradaki kareyi çizen klein de düşer ve bütün kare adımı onunla gider."""
    class Boru:
        def __init__(self, ag):
            self.ag, self.kendisi = ag, self             # diffusers borusu gibi kendine bakan nesne: sayaçla değil gc ile silinir

    class Ag:
        pass
    ag, kare = Ag(), Image.new("RGB", (704, 1280))
    c = object.__new__(g.Gercek)
    c.cihaz, c.dustu, c.dokunulan, c.yuz, c.el, c.supheli, c.kod, c.metinden, c.kareden = "cpu", False, 0, 0, 0, 0, {"x": 1}, Boru(ag), Boru(ag)
    iz = weakref.ref(ag)
    del ag
    monkeypatch.setattr(g, "cizdir", lambda boru, *a, **b: boru.ag and 1 / 0)
    {"ciz": lambda: c.ciz("x", 704, 1280, 1), "dokun": lambda: c.dokun(kare, "x", 1), "yuz": lambda: c.yuzleri_ciz(kare, [(_yuz(kutu=(300, 300, 90, 100)), "x")], 1),
     "el": lambda: c.elleri_ciz(kare, [[300, 600, 380, 680]], "x", 1, lambda a, b: [0.6], lambda k, el: 0.0)}[nerede]()
    assert c.dustu and iz() is None
    assert c.dokun(kare, "x", 1) is kare and c.ciz("x", 704, 1280, 1) is None


def _yuz(boy=0.08, kutu=(20, 20, 9, 9), iz=(1, 0, 0)):
    return {"boy": boy, "kutu": kutu, "donuk": 0.0, "iz": np.array(iz, np.float32)}


def test_kucuk_yuz_yakindan_cizilir_buyuk_ve_okunmayan_yuze_dokunulmaz():
    c = Sahte({})
    kare = c.yuzleri_ciz(Image.new("RGB", (64, 112), (0, 0, 200)), [(_yuz(0.3), "a"), (_yuz(), "b"), (_yuz(0.01), "c")], 1)
    assert [x[1:] for x in c.cagri] == [("b", g.YUZ_BOY, g.YUZ_BOY, g.YUZ_GUC)] and c.yuz == 1
    assert kare.getpixel((24, 24))[0] == 200 and kare.getpixel((45, 24)) == (0, 0, 200) and kare.getpixel((24, 60)) == (0, 0, 200)


def test_kisinin_yuzu_klein_karesinden_gecenin_yuzu_kareden_alinir():
    """Bütün kare geçişinden alınan yüz kızarmış ve on yaş yaşlı çıkıyordu (30 Aralık): kahramanınki klein'in karesinden, onun ağzı ve bakışıyla başlar."""
    c, baslangic = Sahte({}), []
    asil = c._ciz
    c._ciz = lambda *x, **ek: baslangic.append((x[1], ek["image"].getpixel((320, 320)), ek["strength"])) or asil(*x, **ek)
    kare = c.yuzleri_ciz(Image.new("RGB", (64, 112), (90, 0, 0)), [(_yuz(), ("kisi", "a")), (_yuz(kutu=(40, 60, 9, 9)), "yuz")], 1, ilk=Image.new("RGB", (64, 112), (0, 0, 200)))
    assert baslangic == [(("kisi", "a"), (0, 0, 200), g.YUZ_ILK_GUC), ("yuz", (90, 0, 0), g.YUZ_GUC)]
    assert kare.getpixel((24, 24))[0] == 200 and kare.getpixel((5, 100)) == (90, 0, 0)          # yüzün dışı karenin kendisidir


def test_duzelen_el_yuzle_birlikte_geri_bozulmaz():
    """Yanağa yaslanan el yakından düzeltildikten sonra yüz klein'in karesinden çizilir: düzelen yer o kareye de taşınır."""
    ilk, once = Image.new("RGB", (64, 112), (0, 0, 200)), Image.new("RGB", (64, 112), (90, 0, 0))
    sonra = once.copy()
    sonra.paste((0, 250, 0), (10, 10, 20, 20))
    yeni = g.degiseni_tasi(ilk, once, sonra)
    assert yeni.getpixel((15, 15)) == (0, 250, 0) and yeni.getpixel((25, 15)) == (0, 0, 200) and g.degiseni_tasi(ilk, once, once) is ilk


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
    """Sahnelerde yakından çizilenler; ilk ikisi portrelerin kırpıldığı görsellerdeki yüzlerdir."""
    hepsi = [x[1] if isinstance(x[1], str) else x[1][1].split(",")[0] for x in cizen.cagri if x[1] == "yuz" or x[1][0] == "kisi"]
    assert hepsi[:2] == ["A courier in his twenties", "the old woman"]
    return hepsi[2:]


def test_her_yuz_kendi_kisisinin_tarifiyle_cizilir(tmp_path, monkeypatch):
    """Kim olduğu yazılmayınca kadın kaptanın yüzü erkek çizilmişti. Bozuk yüz de sahibini bulur: karede sahnenin kişilerinden başkası yoktur."""
    sahne = [_yuz(0.1, iz=KADIN_YUZU), _yuz(0.09, (40, 60, 9, 9), BOZUK)]
    s, cizen, _ = _uret(tmp_path, monkeypatch, IKILI, _iki_portre(sahne))
    assert _kimler(cizen) == ["the old woman", "A courier in his twenties"] * 2 and s["gercek"]["yuz"] == 4          # iki portrenin yüzü sayılmaz
    assert [x[4] for x in cizen.cagri if x[1][0] == "kisi"] == [g.YUZ_GUC] * 2 + [g.YUZ_ILK_GUC] * 4            # portrelerin kaynağı ana karedir
    metin = next(m for ad, m in cizen.kod.items() if ad[0] == "kisi" and ad[1].startswith("the old woman"))
    assert "woman of eighty" in metin and "short white hair" in metin and "coat" not in metin and STIL in metin


def test_kalabalikta_gecenler_kahramana_benzetilmez(tmp_path, monkeypatch):
    sahne = [_yuz(0.1, iz=KADIN_YUZU), _yuz(0.09, (40, 60, 9, 9), BOZUK), _yuz(0.08, (5, 60, 9, 9), BOZUK)]
    _, cizen, _ = _uret(tmp_path, monkeypatch, IKILI, _iki_portre(sahne))
    assert _kimler(cizen) == ["the old woman", "yuz", "yuz"] * 2


@pytest.mark.parametrize("deneme, sure, yuz", [(1, 0, 12), (3, 0, 12), (1, 1, 4)])
def test_kalabaligin_kalan_yuzleri_yalniz_secilen_karede_cizilir(tmp_path, monkeypatch, deneme, sure, yuz):
    """Ringin çevresindeki on iki seyirciden dördü düzeliyor, ötekilerin ağzı burnu kaymış kalıyordu. Süre daraldıysa yalnız dördü çizilir."""
    sahne = [_yuz(0.1 - n / 1000, (4 * n, 60, 9, 9), BOZUK) for n in range(14)]
    reddeden = lambda cihaz: lambda kare, soru: [0.0] * len(soru)       # noqa: E731
    s, cizen, _ = _uret(tmp_path, monkeypatch, IKILI, _iki_portre(sahne), deneme=deneme, denetci=reddeden, sure=sure)
    denenen = len(cizen.cagri and [x for x in cizen.cagri if x[1] == ("sahne", 0)])
    assert denenen == deneme and _kimler(cizen).count("yuz") == 2 * (4 * deneme + yuz - 4)
    assert s["gercek"]["yuz"] == 2 * yuz


def test_hayvanli_sahnede_taninmayan_yuze_dokunulmaz(tmp_path, monkeypatch):
    """Yüz bulucu köpeği de yüz sayar: köpeğe insan yüzü çizilmesin."""
    sahne = [_yuz(0.1, iz=KURYE_YUZU), _yuz(0.09, (40, 60, 9, 9), BOZUK)]
    kopekli = [x.replace(KADIN, f"{KADIN}A shaggy brown dog follows them. ") for x in IKILI]
    _, cizen, _ = _uret(tmp_path, monkeypatch, kopekli, _iki_portre(sahne))
    assert _kimler(cizen) == ["A courier in his twenties"] * 2


@pytest.mark.parametrize("cevaplar, cizilen", [([0.99, 0.04, 0.5], ["A courier in his twenties", "the old woman"]), (None, ["A courier in his twenties"])])
def test_hayvanin_yanindaki_kisinin_bozuk_yuzu_de_duzelir(tmp_path, monkeypatch, cevaplar, cizilen):
    """Bozuk yüz portresine benzemediği için tam da düzelmesi gereken kişi köpekle birlikte atlanıyordu. Denetçi hangisinin insan olduğunu söyler."""
    sorulan = []

    def denet(kare, soru):
        if soru and soru[0][0] == "insan":
            if not cevaplar:
                raise RuntimeError("x")
            sorulan.append(kare.size)
            return [cevaplar[(len(sorulan) - 1) % 3]]
        return [1.0] * len(soru)
    sahne = [_yuz(0.1, iz=KURYE_YUZU), _yuz(0.09, (40, 60, 9, 9), BOZUK), _yuz(0.08, (5, 60, 9, 9), BOZUK)]
    kopekli = [x.replace(KADIN, f"{KADIN}A shaggy brown dog follows them. ") for x in IKILI]
    _, cizen, _ = _uret(tmp_path, monkeypatch, kopekli, _iki_portre(sahne), denetci=lambda cihaz: denet)
    assert _kimler(cizen) == cizilen * 2 and len(sorulan) == (6 if cevaplar else 0)
    sorulan.clear()
    _uret(tmp_path, monkeypatch, IKILI, _iki_portre(sahne), denetci=lambda cihaz: denet)
    assert not sorulan                                              # hayvansız sahnede sorulmaz


def test_portre_kirpilmadan_once_kaynagindaki_yuz_yakindan_cizilir(tmp_path, monkeypatch):
    """Ana karede yüz 80 pikseldir: portre bozuk yüzden kırpılırsa bütün film o yüzü taşır. Sahnelerin baktığı ana kare de düzelir."""
    s, cizen, _ = _uret(tmp_path, monkeypatch, IKILI, _iki_portre([]))
    sira = [x[1] if isinstance(x[1], str) else x[1][0] for x in cizen.cagri]
    assert sira == ["ek", "ana", "kisi", "portre", "kisi", "portre", "sahne", "sahne"]
    ana, ikinci = Image.open(s["ana"]), Image.open(s["portreler"][0]["yol"])
    assert ana.getpixel((24, 24))[1] == 3 and ana.getpixel((60, 100))[1] == 2
    assert ikinci.getpixel((24, 24))[1] == 5 and ikinci.getpixel((60, 100))[1] == 1


def _elli(*eller):
    """Elleri bulan sahte denetçi."""
    def denet(kare, soru):
        return [1.0] * len(soru)
    denet.eller = lambda kare: list(eller)
    denet.kutular = lambda kare, metin: []
    return lambda cihaz: denet


def _yargic(ilk, *sonra):
    """Klein'in elinin puanı ilk; yakından çizilenlerin puanları sırayla (her karede baştan)."""
    kalan = []

    def puan(kare, kutu):
        if kare.getpixel(((kutu[0] + kutu[2]) // 2, (kutu[1] + kutu[3]) // 2))[1] == kare.getpixel((60, 5))[1]:
            kalan[:] = sonra
            return ilk
        return kalan.pop(0)
    return puan


@pytest.mark.parametrize("puan, olur", [(0.5, True), (0.06, False)])
def test_bozuk_el_sahnenin_sozleriyle_yakindan_cizilir(tmp_path, monkeypatch, puan, olur):
    """"A person's hand" metni kucaktaki köpeği silip yerine boş bir avuç çizmişti: el sahnenin sözleriyle çizilir, kırpığın içeriği değiştiyse eski hâli kalır."""
    monkeypatch.setattr(sys.modules[__name__], "_OLCER", puan)
    s, cizen, _ = _uret(tmp_path, monkeypatch, SAHNELER, denetci=_elli([24, 90, 32, 100], [2, 2, 40, 60]), yargic=_yargic(0.02, 0.95))
    assert [x[1:] for x in cizen.cagri if x[1][0] == "el"] == [(("el", i), g.YUZ_BOY, g.YUZ_BOY, x) for i in range(2) for x in g.EL_GUCLER[:1 if olur else 3]]     # kareyi dolduran el karenin kendi çiziminde de ayrıntılıdır
    assert s["gercek"]["el"] == 2 * olur
    kareler = [Image.open(x) for x in s["kareler"]]
    assert all((x.getpixel((28, 95)) != x.getpixel((60, 20))) == olur for x in kareler)
    metin = cizen.kod["el", 1]
    assert "helps the old woman down the stairs" in metin and "orange rain jacket" in metin and "knuckles" in metin and STIL in metin


def test_yargic_yoksa_ele_dokunulmaz(tmp_path, monkeypatch):
    """Yatakta duran yumruğun üstüne yüz çizilmişti, onu yalnız yargıç eledi."""
    s, cizen, _ = _uret(tmp_path, monkeypatch, SAHNELER, denetci=_elli([24, 90, 32, 100]))
    assert s["gercek"]["el"] == 0 and not any(x[1][0] == "el" for x in cizen.cagri) and s["yargicsiz"]


@pytest.mark.parametrize("cumle, kalan", [
    ("A tram driver of seventy-eight, stooped and thin, with a deeply wrinkled face, bushy white eyebrows, thin white hair and pale blue eyes, wearing a red cardigan.",
     "A tram driver of seventy-eight, stooped and thin, wearing a red cardigan."),
    ("A strong woman with short curly red hair, freckles and green eyes, wearing a navy coat with brass buttons.", "A strong woman, wearing a navy coat with brass buttons."),
    ("He has a weathered olive skin tone, and short, messy black hair.", "He has a weathered olive skin tone."),
    ("A watchmaker with round glasses, dark brown skin and white curly hair.", "A watchmaker with dark brown skin."),
    ("His brows pull together.", ""), ("He sits on the bed and lays his palm on her forehead.", "He sits on the bed and lays his palm on her forehead."),
    ("Her cheeks are flushed, he wipes his eyes with a cloth.", "He wipes his eyes with a cloth."), ("Rain runs down the wall.", "Rain runs down the wall.")])
def test_el_metninde_yuz_anlatilmaz(cumle, kalan):
    metin = g.el_metni(g.sahne_metni(cumle, "She holds the cup.", STIL), STIL)
    assert f"in this moment. {kalan} She holds the cup.".replace("  ", " ") in metin, metin


@pytest.mark.parametrize("puanlar, cizim, duzelen, supheli", [
    ((0.9,), 0, 0, 0),                      # sağlam el olduğu gibi kalır
    ((0.02, 0.95), 1, 1, 0),
    ((0.02, 0.3, 0.6, 0.55), 3, 1, 0),      # hiçbiri sağlam değilse en iyisi
    ((0.3, 0.1, 0.35, 0.2), 3, 0, 1),       # düzelmediyse eskisi
])
def test_duzgun_olmayan_el_duzelene_kadar_yeniden_cizilir(tmp_path, monkeypatch, puanlar, cizim, duzelen, supheli):
    """Mert, 29 Aralık: "her an bakılsın düzgün değilse gene yapılsın"."""
    for el in ([24, 90, 32, 100], [20, 70, 40, 100]):
        s, cizen, _ = _uret(tmp_path, monkeypatch, SAHNELER, denetci=_elli(el), yargic=_yargic(*puanlar))
        assert [x[-1] for x in cizen.cagri if x[1] == ("el", 0)] == list(g.EL_GUCLER[:cizim])
        assert (s["gercek"]["el"], s["gercek"]["supheli_el"]) == (2 * duzelen, 2 * supheli)
        kare = Image.open(s["kareler"][0])
        assert (kare.getpixel((28, 95)) != kare.getpixel((60, 20))) == bool(duzelen)


def test_cizim_hakki_butun_ellere_sirayla_dagilir():
    """Hiçbir zaman sağlam sayılmayan örtülü bir el, düzelebilecek ellerin hakkını yemez."""
    cizen, kare = Sahte({"el": ""}), Image.new("RGB", (704, 1280))
    eller = [[60 * i, 600, 60 * i + 50, 650] for i in range(6)]
    cizen.elleri_ciz(kare, eller, "el", 7, lambda a, b: [0.6], lambda k, el: 0.0)
    assert len(cizen.cagri) == g.EL_HAK and cizen.supheli == 6 and cizen.el == 0
    cizen = Sahte({"el": ""}, bozuk=("el",))
    assert cizen.elleri_ciz(kare, eller, "el", 7, lambda a, b: [0.6], lambda k, el: 0.0) is kare and len(cizen.cagri) == 1


def test_cizilince_el_kaybolursa_ya_da_cogalirsa_eski_kare_kalir(tmp_path, monkeypatch):
    eller, sayi = ([24, 90, 32, 100], [10, 60, 18, 68]), []
    monkeypatch.setattr(Sahte, "elleri_ciz", lambda self, kare, *_: setattr(self, "el", self.el + 2) or Image.new("RGB", kare.size, (90, 0, 0)))

    def yukle(cihaz):
        denet = _elli()(cihaz)
        denet.eller = lambda kare: list(eller) if kare.getpixel((30, 100)) != (90, 0, 0) else sayi.append(1) or [*eller, eller[0]]
        return denet
    s, cizen, _ = _uret(tmp_path, monkeypatch, SAHNELER, denetci=yukle, yargic=_yargic(0.02, 0.95))
    assert len(sayi) == 2 and s["gercek"]["el"] == 0 and all(Image.open(x).getpixel((30, 100))[0] == 200 for x in s["kareler"])


@pytest.mark.parametrize("tilki, ad", [([2, 80, 12, 110], "el_yalniz"), ([26, 92, 40, 110], "el"), ([14, 108, 40, 116], "el_yalniz"), (None, "el")])
def test_hayvan_elin_yaninda_degilse_el_onsuz_metinle_cizilir(tmp_path, monkeypatch, tilki, ad):
    """31 Aralık, iki avcı provası: tüfeği tutan elin üç yakın çiziminin üçünde de tüfeklerin arkasına ikinci bir tilki geldi. Köpekli çocuklarda
    kırpığa yalnız kuyruğunun ucu giren köpeğin yüzü kızın eteğine çizildi."""
    def yukle(cihaz):
        denet = _elli([40, 40, 46, 48] if tilki and tilki[0] == 2 else [24, 90, 32, 100])(cihaz)
        denet.kutular = lambda kare, metin: [(0.6, tilki)] if tilki and metin == "a fox." else []
        return denet
    olay = "Second character: the fox, a small wild fox with thick orange fur. He clutches the two rifles with both hands. The fox darts between the shadows. "
    s, cizen, _ = _uret(tmp_path, monkeypatch, [SAHNELER[0], f"{KURYE}. {YER}. {olay}{STIL}"], denetci=yukle, yargic=_yargic(0.02, 0.95))
    assert ad in {x[1][0] for x in cizen.cagri if x[1][1:] == (1,) and x[1][0].startswith("el")}
    assert "fox" in cizen.kod[("el", 1)] and "fox" not in cizen.kod[("el_yalniz", 1)] and "clutches the two rifles with both hands" in cizen.kod[("el_yalniz", 1)]
    assert ("el_yalniz", 0) not in cizen.kod


@pytest.mark.parametrize("olay, kalan", [
    ("He kneels beside the dog and ties the knot. He looks up.", "He ties the knot. He looks up."),
    ("He pulls the rope with both hands while the dog watches. It wags its tail. Rain falls.", "He pulls the rope with both hands. Rain falls."),
    ("As the dog sleeps, he carves the wood.", "He carves the wood."), ("He runs with the dog, holding the rope tight.", "He is holding the rope tight."),
    ("He whispers to the dog, his hand on the gate. The dog barks. She lifts the lid. It opens slowly.", "She lifts the lid. It opens slowly."),
    ("He and the dog run toward the gate.", ""),
])
def test_olaydan_hayvan_cikar_elin_isi_kalir(olay, kalan):
    assert k.hayvansiz(olay, ["the dog, a small terrier"]) == kalan


def test_insansiz_sahnede_ele_bakilmaz_dusen_el_olcumu_isi_durdurmaz(tmp_path, monkeypatch, capsys):
    kopek = [f"A brown puppy with floppy ears. {YER}. {x} {STIL}" for x in ("It looks at the door.", "It runs along the wall.")]
    s, cizen, _ = _uret(tmp_path, monkeypatch, kopek, denetci=_elli([24, 90, 32, 100]), yargic=_yargic(0.02, 0.95))
    assert not any(x[1][0] == "el" for x in cizen.cagri) and not any(x[0] == "el" for x in cizen.kod)

    def yukle(cihaz):
        denet = _elli()(cihaz)
        denet.eller = lambda kare: 1 / 0
        return denet
    s, cizen, _ = _uret(tmp_path, monkeypatch, SAHNELER, denetci=yukle, yargic=_yargic(0.02))
    assert len(s["kareler"]) == 2 and "eller yakından çizilemedi" in capsys.readouterr().out


@pytest.mark.parametrize("cumle, kalan", [
    ("A small wooden cabin at night, a snowstorm outside the window on the left, a burning iron stove on the right.", "A small wooden cabin at night, a burning iron stove on the right."),
    ("A kitchen; heavy rain streams down the window on the left; a wooden table on the right.", "A kitchen; a wooden table on the right."),
    ("He pours hot water into a tin cup while the rain beats against the window.", "He pours hot water into a tin cup."), ("Snow falls outside the window while he ties the rope.", "He ties the rope."),
    ("A lighthouse room with a storm raging beyond the wide glass, a brass lamp in the middle.", "A lighthouse room, a brass lamp in the middle."), ("Snow falls outside the window.", ""),
    *((x, x) for x in ("He reaches through the window into the rain.", "Rain runs down the glass of the lantern in his hand.", "She wipes the snow off the window with her sleeve.",
                       "A snowy street, snow falling on the roofs, a shop window on the right.", "Snow covers his gloves as he presses his palm on the window.",
                       "A dark room, snow drifting in through the broken window onto the floor, a bed on the right."))])
def test_camin_disindaki_hava_elin_yakin_cizimine_yagmaz(cumle, kalan):
    """Bebek provası (31 Aralık): pencerenin dışındaki kar fırtınası elin yakın çiziminde hırkanın koluna yağdı. Sahnenin kendisinde pencere görünür, orada kalır."""
    sahne = g.sahne_metni(f"A man in a grey cardigan. {cumle}", "He holds the cup.", STIL)
    assert cumle in sahne
    metin = g.el_metni(sahne, STIL)
    assert f"A man in a grey cardigan. {kalan} He holds the cup.".replace("  ", " ") in metin


def test_el_metni_kadraj_soylemez_eldiveni_bilir():
    metin = g.el_metni(g.sahne_metni("A man in a red coat. A stone pier.", "He pulls the rope. Waist-up medium tracking shot, 35mm lens. Rain falls.", STIL, "the boy, a child in a grey hoodie."), STIL)
    assert "He pulls the rope. Rain falls." in metin and "tracking" not in metin and "grey hoodie" in metin and metin.count("Real unretouched") == metin.count(STIL) == 1 and metin.endswith(STIL)
    assert "nails" in metin and "nails" in g.el_metni("A man in fingerless gloves runs.", STIL)
    eldivenli = g.el_metni("A man in black leather gloves runs.", STIL)
    assert "in the same gloves" in eldivenli and "nails" not in eldivenli
    ikili = g.el_metni("A woman wearing a red coat and black gloves. A boy wearing a grey hoodie.", STIL)            # çocuğun eli çıplak
    assert "gloved or bare exactly as it already is" in ikili and "same gloves" not in ikili and "nails" not in ikili


def test_mertin_fotografindaki_yuze_dokunulmaz(tmp_path, monkeypatch):
    """Karenin geri kalanı gerçek fotoğraf olur, fotoğraftaki kişinin yüzü klein'in fotoğraftan çizdiği hâliyle kalır."""
    foto = tmp_path / "foto.jpg"
    Image.new("RGB", (64, 64)).save(foto)

    def yuzler(kare):
        return [_yuz(0.25)] if kare.width == kare.height else [_yuz(0.1)]
    s, cizen, _ = _uret(tmp_path, monkeypatch, [x.replace(KADIN, "").replace("helps the old woman", "runs") for x in SAHNELER], yuzler, referans=str(foto), foto=True)
    assert s["yuzler"] and {x[1][0] if isinstance(x[1], tuple) else x[1] for x in cizen.cagri} == {"ana", "sahne"}
    for yol in [s["ana"], *s["kareler"]]:
        assert Image.open(yol).getpixel((24, 24)) == (0, 0, 200) and Image.open(yol).getpixel((60, 100))[0] == 200
    s, cizen, _ = _uret(tmp_path, monkeypatch, SAHNELER, yuzler)
    assert any(x[1][0] == "portre" for x in cizen.cagri) and any(x[1][0] == "kisi" for x in cizen.cagri)


@pytest.mark.parametrize("sure", [1, 700, 1000, 1200, 1500, 9000])
def test_sure_daralinca_her_sahnenin_karesi_yine_yetisir(tmp_path, monkeypatch, sure):
    """Süresi dolan program dışarıdan kesiliyor, çizilmiş bütün kareler çöpe gidiyordu. Hiçbir kare beğenilmezse bile her sahneye bir deneme kalır."""
    def begenmez(cihaz):
        denet = lambda kare, soru: [0.0] * len(soru)  # noqa: E731
        denet.eller, denet.kutular = lambda kare: [[24, 90, 32, 100]], lambda kare, metin: []
        return denet
    sahneler = [*SAHNELER, f"{KURYE}. {YER}. He sits down. {STIL}", f"{KURYE}. {YER}. He runs away. {STIL}"]
    s, _, hepsi = _uret(tmp_path / "a", monkeypatch, sahneler, denetci=begenmez, deneme=4)
    assert s["sigmayan"] == 0
    taban = len(hepsi) - 4 * 4           # sahnelerden önceki çizimler
    s, cizen, klein = _uret(tmp_path / "b", monkeypatch, sahneler, denetci=begenmez, deneme=4, sure=sure, yargic=_yargic(0.02, *[0.01] * 3))
    assert len(s["kareler"]) == 4 and all(os.path.isfile(x) for x in s["kareler"])
    assert 100 * len(klein) <= max(sure - k.SURE_PAYI, 100 * (taban + 4)), (taban, len(klein))
    assert (s["sigmayan"] == 0) == (len(klein) == len(hepsi)) == (sure == 9000)
    assert any(x[1][0] == "el" for x in cizen.cagri) == (100 * (taban + 1) < sure - k.SURE_PAYI)          # vakit hiç yoksa elin yakın çizimi de atlanır


class OutOfMemoryError(RuntimeError):
    """torch.cuda.OutOfMemoryError'ın adaşı."""


@pytest.mark.parametrize("kac, dustu", [(0, False), (1, False), (2, True)])
@pytest.mark.parametrize("nerede", ["klein", "olcer"])
def test_kart_dolunca_once_yer_acilir_sonra_model_iner_is_surer(tmp_path, monkeypatch, nerede, kac, dustu):
    """Klein'in ya da benzerlik ölçerinin bellek hatasını tutan yoktu: çizilen bütün kareler gider, video karesiz çizilirdi."""
    kalan = [kac]

    def doldur(asil):
        def sarili(*a, **b):
            if kalan[0]:
                kalan[0] -= 1
                raise OutOfMemoryError("CUDA out of memory")
            return asil(*a, **b)
        return sarili
    monkeypatch.setattr(sys.modules[__name__], "_SARAN", {nerede: doldur})
    s, cizen, _ = _uret(tmp_path, monkeypatch, SAHNELER)
    assert len(s["kareler"]) == 2 and not kalan[0] and cizen.dustu == s["gercek"]["dustu"] == dustu
    assert s["gercek"]["kare"] == (0 if dustu and nerede == "klein" else 1 if dustu else 2)


@pytest.mark.parametrize("nerede", ["klein", "olcer"])
def test_kart_hic_acilmazsa_ya_da_hata_bellekten_degilse_hata_gizlenmez(tmp_path, monkeypatch, nerede):
    for hata in (OutOfMemoryError("CUDA out of memory"), ValueError("bozuk")):
        def dusur(asil, hata=hata):
            def sarili(*a, **b):
                raise hata
            return sarili
        monkeypatch.setattr(sys.modules[__name__], "_SARAN", {nerede: dusur})
        with pytest.raises(type(hata)):
            _uret(tmp_path, monkeypatch, SAHNELER)


def test_denetci_kart_dolunca_bir_kez_daha_sorulur_gercek_model_inmez(tmp_path, monkeypatch):
    kalan = [1]

    def denet(kare, soru):
        if kalan[0]:
            kalan[0] -= 1
            raise OutOfMemoryError("CUDA out of memory")
        return [1.0] * len(soru)
    s, cizen, _ = _uret(tmp_path, monkeypatch, SAHNELER, denetci=lambda cihaz: denet)
    assert not s["denetim_dustu"] and not cizen.dustu
    kalan[0] = 9
    s, cizen, _ = _uret(tmp_path, monkeypatch, SAHNELER, denetci=lambda cihaz: denet)
    assert s["denetim_dustu"] and not cizen.dustu and kalan[0] == 7          # iki denemeden sonra kareler denetlenmeden çizilir


def test_gercek_model_kart_dolunca_bir_kez_daha_denenir(monkeypatch):
    c = object.__new__(g.Gercek)
    c.cihaz, c.dustu, c.dokunulan, c.kod, c.metinden, c.kareden = "cpu", False, 0, {"x": 1}, "m", "k"
    kare, dusen = Image.new("RGB", (64, 64)), [1]

    def cizdir(*a, **b):
        if dusen[0]:
            dusen[0] -= 1
            raise OutOfMemoryError("CUDA out of memory")
        return Image.new("RGB", (64, 64), (9, 9, 9))
    monkeypatch.setattr(g, "cizdir", cizdir)
    assert c.dokun(kare, "x", 1) is not kare and not c.dustu
    dusen[0] = 2
    assert c.dokun(kare, "x", 1) is kare and c.dustu and c.kareden is None and g.hata == "OutOfMemoryError"


def test_not_yalniz_videoya_giren_kareleri_sayar(tmp_path, monkeypatch):
    """Üç sahnelik denemede atılan çizimlerle birlikte on iki düzelmeyen el yazıldı."""
    def begenmez(cihaz):
        denet = lambda kare, soru: [0.0] * len(soru)  # noqa: E731
        denet.eller, denet.kutular = lambda kare: [[24, 90, 32, 100]], lambda kare, metin: []
        return denet
    s, cizen, _ = _uret(tmp_path, monkeypatch, SAHNELER, denetci=begenmez, deneme=4, yargic=_yargic(0.02, *[0.01] * 3))
    assert s["gercek"] == {"kare": 2, "yuz": 0, "el": 0, "supheli_el": 2, "dustu": False} and cizen.dokunulan > 2 < cizen.supheli


def test_kurulum_surumleri_koddan_alir_ve_yer_yoksa_isi_durdurmaz(tmp_path):
    betik = RUNPOD_DIR / "gercek_kurulum.sh"
    m = betik.read_text(encoding="utf-8")
    assert "g.MODEL_SURUM" in m and "g.AGIRLIK_SURUM" in m and len(g.MODEL_SURUM) == len(g.AGIRLIK_SURUM) == 40 and "gguf==" in m and "clear" not in m
    ortam = {**os.environ, "MERT_GERCEK": "0", "GORSEL_ENV": str(tmp_path / "yok"), "HF_HOME": str(tmp_path / "hf")}
    assert subprocess.run(["bash", str(betik)], env=ortam, capture_output=True).returncode == 0          # kapalıyken hiçbir şey inmez


@pytest.mark.parametrize("inmeyen, rc, isaret", [("", 0, True), ("sam2", 0, False), ("Z-Image", 1, False)])
def test_kurulum_insani_ayiran_model_yuzunden_dusmez(tmp_path, inmeyen, rc, isaret):
    """Klipteki insanı arka plandan ayıran model inmezse kareleri çizen model yine kullanılır; sonraki iş, 12 GB yer istemeden bir daha dener."""
    import otonom_denetci as d
    ortam, hf, bin_ = tmp_path / "ortam", tmp_path / "hf", tmp_path / "bin"
    for y in (ortam / "bin", ortam / "lib/python3.11/site-packages/gguf", hf, bin_, tmp_path / "sahte"):
        y.mkdir(parents=True)
    for y, metin in ((ortam / "bin/python", f'exec "{sys.executable}" "$@"'), (bin_ / "df", f"echo baslik\necho disk 1 1 {30 * 1048576} 1% /")):
        y.write_text(f"#!/bin/sh\n{metin}\n")
        y.chmod(0o755)
    (tmp_path / "sahte/huggingface_hub.py").write_text(
        f"def snapshot_download(m, *_, **ek):\n    if {inmeyen!r} and {inmeyen!r} in m:\n        raise OSError(m)\n    print('indi', m, ek['revision'])\n    return ''\nhf_hub_download = snapshot_download\n")
    betik = tmp_path / "gercek_kurulum.sh"
    betik.write_text((RUNPOD_DIR / "gercek_kurulum.sh").read_text(encoding="utf-8").replace('PYTHONPATH="$BURASI/.."', f'PYTHONPATH="{tmp_path}/sahte:{RUNPOD_DIR}/.."'))
    kos = lambda: subprocess.run(["bash", str(betik)], capture_output=True, text=True, env={  # noqa: E731
        **os.environ, "MERT_GERCEK": "1", "GORSEL_ENV": str(ortam), "HF_HOME": str(hf), "PATH": f"{bin_}:{os.environ['PATH']}"})
    r, dosya = kos(), hf / ".gercek_hazir"
    yazan = dosya.read_text().strip() if dosya.is_file() else ""
    assert r.returncode == rc and yazan[:2] == {"": "v1", "sam2": "ek"}.get(inmeyen, ""), r.stdout + r.stderr
    if inmeyen == "sam2":
        (bin_ / "df").write_text((bin_ / "df").read_text().replace(str(30 * 1048576), str(5 * 1048576)))
        assert "eski yoldan" in kos().stdout and dosya.read_text() == "eksik\n"
    assert (f"indi {d.INSAN_MODEL} {d.INSAN_SURUM}" in r.stdout) == isaret and len(d.INSAN_SURUM) == 40 and ("eski yoldan" in r.stdout) == (inmeyen == "sam2")


@pytest.mark.parametrize("metin,beklenen", [
    ("Baran runs. Wide shot, tracking shot.", "Baran runs. Wide shot."),
    ("Medium wide shot from the knees up, static camera.", "Medium wide shot from the knees up."),
    ("Close-up, the camera pushes in slowly on her face.", "Close-up."),
    ("He kneels. The camera pushes in slowly.", "He kneels."),
    ("Over-the-shoulder tracking shot of the fox.", "Over-the-shoulder shot of the fox."),
    ("Low-angle tracking shot, 35mm lens at eye level, focus on the eyes.", "Low-angle shot, focus on the eyes."),
    ("Documentary look, long telephoto lens, natural colors.", "Documentary look, natural colors."),
    ("Real live-action film frame shot on 35mm film, 50mm lens, natural light.", "Real live-action film frame shot on 35mm film, natural light."),
])
def test_cekim_aletinin_adi_z_metnine_girmez(metin, beklenen):
    """Macera provasında "tracking shot" ile "long telephoto lens" çeşmenin taş başlığını üç ayaklı kameraya çevirdi."""
    assert g.aletsiz(metin) == beklenen == g.aletsiz(beklenen)


def test_gorunum_sozunden_mercek_ve_elde_tasima_cikar():
    son = "Real live-action drama film frame, 50mm lens, gentle handheld movement, soft warm light, natural film grain."
    temiz = "Real live-action drama film frame, soft warm light, natural film grain."
    assert g.aletsiz(son, True) == temiz and g.aletsiz("Handheld documentary footage, 35mm lens, dusty light.", True) == "Handheld documentary footage, dusty light."
    sahne = g.sahne_metni("A man in a red coat.", "He pulls the rope. Wide shot, tracking shot.", son)
    assert sahne.endswith(f"He pulls the rope. Wide shot. {temiz}") and g.el_metni(sahne, son).endswith(temiz) and g.el_metni(sahne, son).count("film grain") == 1


@pytest.mark.parametrize("metin", [
    "She lifts her old camera.", "The camera slips from her hands.", "He looks at the crane, the lens in his hand.", "Extreme close-up of the lens of the lighthouse.",
    "Wide shot, a crane lifts the beam behind him.", "Close-up, the frying pan in his hand, the lens of the lighthouse glowing.", "The guard shot at him from a crane.",
    "The old look-out tower stands, a crane beside it.", "Medium shot, a photographer with two cameras behind her.", "Anime style, hand-drawn look, soft colors."])
def test_filmin_kendi_makinesi_metinde_kalir(metin):
    assert g.aletsiz(metin) == metin
