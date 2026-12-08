"""
tests/test_v40_universal_director.py

V4.0 Evrensel Yönetmen Beyni — 12 genre profili, 6 katman derleyici, zincir planı.
Tüm testler GPU/model gerektirmez (sözlük tabanlı çeviri, AST bazı kontroller).
"""
import json
import ast
import textwrap
from pathlib import Path

import pytest

# ---------------------------------------------------------------------------
# Yardımcılar
# ---------------------------------------------------------------------------
KUTUPHANE_PATH = Path(__file__).parent.parent / "video" / "promptlar" / "kutuphane.json"
GELISTIR_PATH = Path(__file__).parent.parent / "video" / "prompt_gelistir.py"
ZINCIR_PATH = Path(__file__).parent.parent / "video" / "zincir.py"


def _kut():
    with open(KUTUPHANE_PATH, encoding="utf-8") as f:
        return json.load(f)


def _v40_derle(fikir, **kwargs):
    from video.prompt_gelistir import v40_derle
    return v40_derle(fikir, **kwargs)


def _olaylari_bol(fikir, **kwargs):
    from video.zincir import olaylari_bol
    return olaylari_bol(fikir, **kwargs)


def _zincir_planla(fikir, **kwargs):
    from video.zincir import zincir_planla
    return zincir_planla(fikir, **kwargs)


# ---------------------------------------------------------------------------
# 1. kutuphane.json — 12 genre profili varlığı
# ---------------------------------------------------------------------------

def test_genre_profilleri_mevcut():
    """kutuphane.json 'genre_profilleri' anahtarını içermeli."""
    k = _kut()
    assert "genre_profilleri" in k, "genre_profilleri anahtarı eksik"


def test_genre_profil_sayisi():
    """12 genre profili tanımlı olmalı."""
    k = _kut()
    profiller = k["genre_profilleri"]
    assert len(profiller) == 12, f"Beklenen 12, bulunan {len(profiller)}: {list(profiller.keys())}"


def test_genre_tum_adlar():
    """Beklenen 12 genre adlarının tamamı mevcut olmalı."""
    beklenen = {
        "sinematik", "belgesel", "korku", "fantastik", "bilim_kurgu",
        "aksiyon", "romantik", "spor", "doga", "kent", "dans", "yemek",
    }
    k = _kut()
    bulunan = set(k["genre_profilleri"].keys())
    eksik = beklenen - bulunan
    assert not eksik, f"Eksik genre(ler): {eksik}"


def test_genre_profil_zorunlu_alanlar():
    """Her genre profilinde 'anahtar', 'cekim', 'isik', 'negatif' alanları olmalı."""
    k = _kut()
    zorunlu = ["anahtar", "cekim", "isik", "negatif"]
    for ad, profil in k["genre_profilleri"].items():
        for alan in zorunlu:
            assert alan in profil, f"Genre '{ad}': '{alan}' alanı eksik"


def test_genre_anahtar_listeler():
    """Her genre 'anahtar' alanı en az 1 kelime içeren liste olmalı."""
    k = _kut()
    for ad, profil in k["genre_profilleri"].items():
        anahtar = profil.get("anahtar", [])
        assert isinstance(anahtar, list) and len(anahtar) >= 1, \
            f"Genre '{ad}': anahtar listesi boş veya liste değil"


# ---------------------------------------------------------------------------
# 2. prompt_gelistir.py — _genre_bul, _butce_denetle, v40_derle fonksiyonları
# ---------------------------------------------------------------------------

def test_genre_bul_fonksiyonu_mevcut():
    """prompt_gelistir.py'de _genre_bul fonksiyonu tanımlı olmalı."""
    kaynak = GELISTIR_PATH.read_text(encoding="utf-8")
    assert "def _genre_bul(" in kaynak, "_genre_bul fonksiyonu bulunamadı"


def test_butce_denetle_fonksiyonu_mevcut():
    """prompt_gelistir.py'de _butce_denetle fonksiyonu tanımlı olmalı."""
    kaynak = GELISTIR_PATH.read_text(encoding="utf-8")
    assert "def _butce_denetle(" in kaynak, "_butce_denetle fonksiyonu bulunamadı"


def test_v40_derle_fonksiyonu_mevcut():
    """prompt_gelistir.py'de v40_derle fonksiyonu tanımlı olmalı."""
    kaynak = GELISTIR_PATH.read_text(encoding="utf-8")
    assert "def v40_derle(" in kaynak, "v40_derle fonksiyonu bulunamadı"


def test_butce_denetle_uzun_kisaltir():
    """_butce_denetle 120 kelimeyi aşan metni kısaltmalı."""
    from video.prompt_gelistir import _butce_denetle
    uzun = " ".join(["word"] * 150)
    sonuc = _butce_denetle(uzun)
    from video.prompt_gelistir import kelime_sayisi
    assert kelime_sayisi(sonuc) <= 120, f"Kısaltma başarısız: {kelime_sayisi(sonuc)} kelime"


def test_butce_denetle_kisa_zenginlestirir():
    """_butce_denetle 80 kelimenin altında kalan metni uzatmalı."""
    from video.prompt_gelistir import _butce_denetle, kelime_sayisi
    kisa = "A person walks in the rain."
    sonuc = _butce_denetle(kisa, min_k=80)
    assert kelime_sayisi(sonuc) >= 80, f"Zenginleştirme başarısız: {kelime_sayisi(sonuc)} kelime"


def test_butce_denetle_80_120_araliginda_dokunmaz():
    """80-120 kelime arasındaki metin değiştirilmemeli."""
    from video.prompt_gelistir import _butce_denetle, kelime_sayisi
    tam = " ".join(["word"] * 100)
    sonuc = _butce_denetle(tam)
    assert kelime_sayisi(sonuc) == 100


# ---------------------------------------------------------------------------
# 3. v40_derle — çıktı yapısı ve bütçe
# ---------------------------------------------------------------------------

def test_v40_derle_temel_cikti_yapisi():
    """v40_derle beklenen anahtarları döndürmeli."""
    r = _v40_derle("yağmurda yürüyen adam")
    zorunlu = ["prompt", "negatif_turu", "tur", "genre", "mod", "kelime_sayisi", "katmanlar"]
    for anahtar in zorunlu:
        assert anahtar in r, f"'{anahtar}' anahtarı eksik çıktıda"


def test_v40_derle_butce_araliginda():
    """v40_derle çıktısı 80-120 kelime arasında olmalı."""
    r = _v40_derle("sahilde koşan genç kadın")
    ks = r["kelime_sayisi"]
    assert 80 <= ks <= 120, f"Bütçe dışı: {ks} kelime"


def test_v40_derle_mod_t2v():
    """mod='t2v' çıktıda 't2v' döndürmeli."""
    r = _v40_derle("ormanda yürüyen adam", mod="t2v")
    assert r["mod"] == "t2v"


def test_v40_derle_mod_i2v():
    """mod='i2v' çıktıda 'i2v' döndürmeli."""
    r = _v40_derle("ormanda yürüyen adam", mod="i2v")
    assert r["mod"] == "i2v"


def test_v40_derle_katmanlar_yapisi():
    """katmanlar sözlüğü 6 katman anahtarını içermeli."""
    r = _v40_derle("dağda oturan yaşlı adam")
    katmanlar = r.get("katmanlar", {})
    beklenen_k = ["k1_ozne", "k2_sinematografi", "k3_kamera", "k4_isik", "k5_fizik", "k6_sfx"]
    for k in beklenen_k:
        assert k in katmanlar, f"Katman '{k}' eksik"


def test_v40_derle_bos_fikir_hata():
    """Boş fikir ValueError fırlatmalı."""
    with pytest.raises(ValueError):
        _v40_derle("")


def test_v40_derle_genre_otomatik_algi():
    """Korku anahtar kelimesi içeren fikir 'korku' genre'si seçmeli."""
    r = _v40_derle("karanlık ormanda korkunç gölge")
    assert r["genre"] == "korku", f"Beklenen 'korku', bulunan '{r['genre']}'"


def test_v40_derle_genre_manuel_gecersiz_fallback():
    """Var olmayan genre adı verilince 'genel' döndürmeli."""
    r = _v40_derle("sahilde yürüyen adam", genre="olmayan_genre")
    assert r["genre"] == "genel", f"Beklenen 'genel', bulunan '{r['genre']}'"


# ---------------------------------------------------------------------------
# 4. 12 Genre — her biri için en az 1 smoke testi
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("genre_adi,fikir", [
    ("sinematik", "dramatik sinematik sahne epik manzara"),
    ("belgesel", "gerçek hayattan belgesel röportaj"),
    ("korku", "karanlıkta korkunç gölge gerilim"),
    ("fantastik", "büyülü fantastik orman ejderha"),
    ("bilim_kurgu", "gelecekte uzay gemisi robot yapay zeka"),
    ("aksiyon", "dövüş sahnesi aksiyon kovalama patlama"),
    ("romantik", "romantik gün batımında sevgililer aşk"),
    ("spor", "stadyumda futbol maçı spor gol"),
    ("doga", "vahşi doğa orman dağ okyanus fauna"),
    ("kent", "şehir merkezi kentsel sokak metro kalabalık"),
    ("dans", "sahne üzerinde dans koreografi bale ritim"),
    ("yemek", "restoranda lezzetli yemek mutfak pişirme"),
])
def test_genre_smoke(genre_adi, fikir):
    """Her genre için v40_derle çalışmalı ve bütçe aralığında olmalı."""
    r = _v40_derle(fikir, genre=genre_adi)
    assert r["genre"] == genre_adi, f"Genre eşleşmedi: beklenen '{genre_adi}', bulunan '{r['genre']}'"
    ks = r["kelime_sayisi"]
    assert 80 <= ks <= 120, f"Genre '{genre_adi}': bütçe dışı {ks} kelime"
    assert len(r["prompt"]) > 10, f"Genre '{genre_adi}': prompt çok kısa"


# ---------------------------------------------------------------------------
# 5. zincir.py — olaylari_bol ve zincir_planla
# ---------------------------------------------------------------------------

def test_zincir_py_mevcut():
    """video/zincir.py dosyası mevcut olmalı."""
    assert ZINCIR_PATH.exists(), "video/zincir.py bulunamadı"


def test_olaylari_bol_tekli():
    """Ayırıcı olmayan fikir tek olay döndürmeli."""
    sonuc = _olaylari_bol("yağmurda yürüyen adam")
    assert len(sonuc) == 1
    assert sonuc[0]["coklu"] is False


def test_olaylari_bol_once_sonra():
    """'önce ... sonra ...' kalıbını 2 olaya bölmeli."""
    sonuc = _olaylari_bol("önce yürüdü sonra durdu")
    assert len(sonuc) == 2
    assert all(o["coklu"] for o in sonuc)


def test_olaylari_bol_numarali():
    """'1. X 2. Y 3. Z' kalıbını 3 olaya bölmeli."""
    sonuc = _olaylari_bol("1. koştu 2. durdu 3. döndü")
    assert len(sonuc) == 3


def test_olaylari_bol_ayirici():
    """'ardından', 'akabinde' ayırıcılarını tanımalı."""
    sonuc = _olaylari_bol("yürüdü ardından koştu akabinde durdu")
    assert len(sonuc) == 3


def test_olaylari_bol_maks_olay():
    """maks_olay sınırını aşmamalı."""
    uzun = "1. a 2. b 3. c 4. d 5. e 6. f 7. g 8. h"
    sonuc = _olaylari_bol(uzun, maks_olay=4)
    assert len(sonuc) <= 4


def test_olaylari_bol_olay_numaralari():
    """Olay numaraları 1'den başlayıp sıralı olmalı."""
    sonuc = _olaylari_bol("önce yürüdü sonra koştu")
    numaralar = [o["olay"] for o in sonuc]
    assert numaralar == list(range(1, len(numaralar) + 1))


def test_zincir_planla_cikti_yapisi():
    """zincir_planla her olayda 'prompt_sonuc' anahtarı döndürmeli."""
    plan = _zincir_planla("yürüyen adam")
    assert len(plan) >= 1
    for adim in plan:
        assert "prompt_sonuc" in adim, "prompt_sonuc eksik"


def test_zincir_planla_cogul():
    """Çok olaylı fikir için plan uzunluğu olay sayısıyla eşleşmeli."""
    plan = _zincir_planla("önce yürüdü sonra durdu")
    assert len(plan) == 2
    for adim in plan:
        assert "hata" not in adim.get("prompt_sonuc", {}), \
            f"Olay {adim['olay']} hata içeriyor: {adim['prompt_sonuc'].get('hata')}"
