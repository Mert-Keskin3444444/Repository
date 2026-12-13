"""Faz C Görev 6a/6b: araç/yapı/nesne fizik ipuçları ve varsayılan fizik negatifi.

6a: tekerlekli araç + hareket -> tekerlek dönüşü/çekiş; araç/nesne + durma ya da yapı -> zemine oturma.
    Duran araçta araç şablonunun "ilerliyor + tekerlekte hareket bulanıklığı" cümlesi de kalkar (çelişki).
6b: WAN_NEGATIVE'e zemine gömülme/tekerlek/yazı bozulması terimleri; istenen süzülme/kayma/batma
    sahnelerinde çelişen terim çıkarılır (CFG 5'te tam istenen hareketi bastırmasın).
"""
import ast
import os
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "video"))
sys.path.insert(0, str(KOK / "video" / "runpod"))
import prompt_gelistir as pg  # noqa: E402
import config  # noqa: E402

HAREKET = "consistent physical motion, realistic wheel rotation and traction"
DURAN = "firmly grounded, stationary on solid surface, realistic weight and contact shadows"


def _nf(metin):
    return pg._nesne_fizigi(" " + pg.kucuk(metin) + " ")


@pytest.mark.parametrize("metin,beklenen", [
    ("kırmızı bir araba dağ yolunda hızla gidiyor", [HAREKET]),
    ("bir adam bisiklet sürüyor", [HAREKET]),
    ("a red car driving on a coastal road", [HAREKET]),
    ("otobüs köprünün üstünden geçiyor", [HAREKET, DURAN]),
    ("eski bir araba sokakta park etmiş duruyor", [DURAN]),
    ("masada duran bir şişe parfüm", [DURAN]),
    ("gün batımında bir köprü", [DURAN]),
    ("a vintage car parked by the old house", [DURAN]),
    ("sadece bir araba", []),  # bağlam yok: yanlış ipucu vermektense hiç
    ("karda koşan tilki", []),
])
def test_nesne_fizigi(metin, beklenen):
    assert _nf(metin) == beklenen


@pytest.mark.parametrize("metin", [
    "dedem bana masal anlatıyor",  # masa- değil
    "taksitle telefon aldım ve bekliyor",  # taksi- değil
    "cips yiyen çocuk oturuyor",  # cip değil
    "yeni moda trend duruyor",  # tren değil
    "a career woman waits standing still",  # car değil
    "kadın evet dedi ve hareketsiz bekliyor",  # ev değil
])
def test_yanlis_eslesme_yok(metin):
    assert _nf(metin) == []


@pytest.fixture
def ceviri(monkeypatch):
    def kur(en):
        monkeypatch.setattr(pg, "cevir", lambda m, cihaz="cpu": (en, "test"))
    return kur


def test_duran_araba_hareket_sablonu_kalkar(ceviri):
    ceviri("an old car parked in the street")
    p = pg.kural_gelistir("eski bir araba sokakta park etmiş duruyor")["prompt"]
    assert "Firmly grounded" in p and "motionless" in p
    assert "moves forward" not in p and "motion blur on the wheels" not in p and "tracks alongside" not in p


def test_giden_araba_tekerlek_eki_ve_sablon(ceviri):
    ceviri("a red car speeding along the mountain road")
    p = pg.kural_gelistir("kırmızı bir araba dağ yolunda hızla gidiyor")["prompt"]
    assert "Consistent physical motion, realistic wheel rotation and traction." in p
    assert "moves forward" in p and "stationary" not in p


def test_dikey_kadraj_yine_kameradan_once(ceviri):
    ceviri("an old car parked in the street")
    p = pg.kural_gelistir("eski bir araba sokakta park etmiş duruyor", dikey=True)["prompt"]
    assert p.index("Firmly grounded") < p.index("vertical frame") < p.index("The camera steadily glides")


def test_v40_de_ekler(ceviri):
    ceviri("a red car speeding along the mountain road")
    sonuc = pg.v40_derle("kırmızı bir araba dağ yolunda hızla gidiyor")
    p = sonuc["prompt"] if isinstance(sonuc, dict) else sonuc
    assert "wheel rotation and traction" in p


# ---------------------------------------------------------------- 6b
FIZIK_NEG = ["sinking into ground", "clipping through surface", "morphing wheels", "floating objects",
             "sliding in place", "unnatural physics", "distorted geometry", "warping architecture",
             "gibberish text", "deformed signs", "melting textures"]


def _negatif(yol):
    for d in ast.parse(yol.read_text(encoding="utf-8")).body:
        if isinstance(d, ast.Assign) and getattr(d.targets[0], "id", "") == "WAN_NEGATIVE":
            return ast.literal_eval(d.value)
    raise AssertionError(yol)


def test_varsayilan_negatifte_fizik_terimleri():
    neg = _negatif(KOK / "video" / "runpod" / "config.py")
    assert neg == _negatif(KOK / "video" / "generate.py")
    for t in FIZIK_NEG:
        assert t in neg, t
    assert config.varsayilan_negatif("kırmızı araba yolda gidiyor") == config.WAN_NEGATIVE


@pytest.mark.parametrize("prompt,cikan", [
    ("renkli balonlar havada süzülüyor", "floating objects"),
    ("astronot uzayda yerçekimsiz ortamda", "floating objects"),
    ("a leaf floating on the river", "floating objects"),
    ("kartal gökyüzünde uçuyor", "floating objects"),
    ("kayakçı karlı dağdan kayarak iniyor", "sliding in place"),
    ("a skateboarder slides down the rail", "sliding in place"),
    ("eski gemi okyanusta batıyor", "sinking into ground"),
])
def test_istenen_hareketle_celisen_terim_cikar(prompt, cikan):
    neg = config.varsayilan_negatif(prompt)
    assert cikan not in neg
    diger = [t for t in FIZIK_NEG if t != cikan]
    assert all(t in neg for t in diger)
    assert ", ," not in neg and not neg.rstrip().endswith(",")


@pytest.mark.parametrize("prompt", ["uçurumun kenarında duran ev", "batı yakasında bir köprü",
                                    "yüzü güneşe dönük kadın", "spacious kitchen"])
def test_celiski_yanlis_tetiklenmez(prompt):
    # uçurum (uç-), batı (bat-), yüz (yüz-) ve "spacious" bu terimleri düşürmemeli
    assert config.varsayilan_negatif(prompt) == config.WAN_NEGATIVE


def test_sunucu_varsayilan_negatifi_kullanir():
    kod = (KOK / "video" / "runpod" / "server_main.py").read_text(encoding="utf-8")
    assert "or config.WAN_NEGATIVE" not in kod
    assert kod.count("config.varsayilan_negatif(prompt_stripped)") == 3


# --- Faz E PR-C: arka plan titreşimi negatifi ------------------------------------------------
TITRESIM_NEG = ("background window shimmer", "flickering blinds", "random hanging cloth")


def test_arka_plan_titresim_terimleri_iki_kopyada():
    neg = _negatif(KOK / "video" / "runpod" / "config.py")
    assert neg == _negatif(KOK / "video" / "generate.py")
    for t in TITRESIM_NEG:
        assert t in neg, t


@pytest.mark.parametrize("prompt", ["rüzgarda dalgalanan beyaz perde", "balkonda asılı çamaşırlar",
                                    "a red flag waving on the pole", "silk curtains in the morning breeze"])
def test_istenen_kumasta_asili_kumas_negatifi_cikar(prompt):
    neg = config.varsayilan_negatif(prompt)
    assert "random hanging cloth" not in neg
    assert "background window shimmer" in neg and "flickering blinds" in neg
    assert ", ," not in neg and not neg.rstrip().endswith(",")


@pytest.mark.parametrize("prompt", ["a woman with crisp clothing detail walks", "close the door slowly",
                                    "ofiste çalışan adam"])
def test_kumas_celiskisi_yanlis_tetiklenmez(prompt):
    assert config.varsayilan_negatif(prompt) == config.WAN_NEGATIVE



# --- Faz F Görev 2: köşe artefaktı negatifi ---------------------------------------------------
KOSE_NEG = ("dark corner artifacts", "black shadow creeping from edge", "heavy vignetting", "phantom dark shapes",
            "random floating cloth")


def test_kose_artefakt_terimleri_iki_kopyada():
    neg = _negatif(KOK / "video" / "runpod" / "config.py")
    assert neg == _negatif(KOK / "video" / "generate.py")
    for t in KOSE_NEG:
        assert t in neg, t


def test_istenen_kumasta_suzulen_kumas_negatifi_de_cikar():
    neg = config.varsayilan_negatif("rüzgarda dalgalanan beyaz perde")
    assert "random floating cloth" not in neg and "random hanging cloth" not in neg
    assert "dark corner artifacts" in neg and ", ," not in neg and not neg.rstrip().endswith(",")


KOSE_KARANLIK = ("dark corner artifacts", "black shadow creeping from edge", "heavy vignetting", "phantom dark shapes")


@pytest.mark.parametrize("prompt", ["low angle extreme close-up, harsh shadows, single motivated light source, deep blacks",
                                    "wide angle 24mm, slight distortion, vignette", "karanlık koridorda korku",
                                    "eerie haunted house at night", "film noir detective", "eski film vinyet efekti"])
def test_korku_stilinde_kose_negatifi_cikar(prompt):
    neg = config.varsayilan_negatif(prompt)
    for t in KOSE_KARANLIK:
        assert t not in neg, (prompt, t)
    assert "random floating cloth" in neg and ", ," not in neg and not neg.rstrip().endswith(",")


@pytest.mark.parametrize("prompt", ["güneşli parkta yürüyen adam", "a woman walking on a sunny beach"])
def test_kose_negatifi_normal_sahnede_kalir(prompt):
    neg = config.varsayilan_negatif(prompt)
    for t in KOSE_KARANLIK:
        assert t in neg, (prompt, t)


def test_wan_negatifi_turboda_olu_uyarisi_var():
    """Faz F: Turbo'da (CFG 1) negatif hiç uygulanmıyor. Yeni ölü negatif yazılmasın diye uyarı şart."""
    for yol in (KOK / "video" / "runpod" / "config.py", KOK / "video" / "generate.py"):
        s = yol.read_text(encoding="utf-8")
        bas = s.index("WAN_NEGATIVE = (")
        assert "Turbo" in s[max(0, bas - 1200):bas], yol
