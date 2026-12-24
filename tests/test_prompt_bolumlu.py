"""Bölümlü (SAHNE AKIŞI / GÖRSEL STİL / KAMERA / SES / KAÇINILACAKLAR) prompt ayrıştırma.

Kaynak: Mert'in şimşek videosu (6 Ara). Eski davranış:
  - SES bölümündeki "anlatıcı" portre/dudak senkronu modunu açtı -> ekranda kadın yüzü,
  - "yağmur perdesi olmasın", "kalabalık ... olmasın", "kare", "sade" -> yanlış efektler
    (rain, crowd_chatter, snow_wind, music_sad),
  - sahne akışı yok sayıldı, iki klibe aynı prompt gitti.
"""
from pathlib import Path

import pytest

from mert_engine.prompt.parser import bolumlere_ayir, parse, sahneleri_ayir

SIMSEK = (Path(__file__).parent / "fixtures" / "simsek_prompt.txt").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def simsek():
    return parse(SIMSEK)


def test_bolumler_ayrilir():
    b = bolumlere_ayir(SIMSEK)
    assert set(b) == {"giris", "sahne", "stil", "kamera", "ses", "kacin"}
    assert "Fotogerçekçi" in b["stil"] and "anlatıcı" in b["ses"] and "olmasın" in b["kacin"]


def test_basliksiz_prompt_bolumlenmez():
    assert bolumlere_ayir("yağmurlu bir sokakta yürüyen kadın") == {}
    assert bolumlere_ayir("Ses getiren bir patlama ile başlayan film sahnesi") == {}


def test_satir_ici_baslik():
    b = bolumlere_ayir("Sahne: deniz kenarında gün batımı\nSes: hafif dalga sesi")
    assert b["sahne"] == "deniz kenarında gün batımı" and b["ses"] == "hafif dalga sesi"


def test_buyuk_harfli_ingilizce_basliklar_taninir():
    p = parse('SCENE:\n0-5: a man walks in the rain\n5-10: he stops\nVISUAL STYLE:\ncinematic, 35mm\n'
              'AUDIO:\nsoft rain\nCINEMATOGRAPHY: slow push in\nAVOID:\ncrowds')
    assert set(p.sections) == {"sahne", "stil", "ses", "kamera", "kacin"}
    assert [t for _, _, t in p.scenes] == ["a man walks in the rain", "he stops"] and p.sfx_triggers == ["rain"]


def test_konusma_yalniz_ses_bolumunden(simsek):
    assert simsek.speech_text == ("Bulutun içinde çarpışan buz parçacıkları elektrik yükü biriktirir. "
                                  "Yük yeterince büyüdüğünde, şimşek olarak bir anda yere boşalır.")


def test_efektler_dogru_ve_olumsuzlar_haric(simsek):
    assert sorted(simsek.sfx_triggers) == ["thunder", "wind"]
    for yanlis in ("rain", "crowd_chatter", "snow_wind", "music_sad", "music_dramatic", "storm"):
        assert yanlis not in simsek.sfx_triggers


def test_efekt_zamanlamasi(simsek):
    an = [e for e in simsek.sfx_events if e["mod"] == "an"]
    ortam = {(e["sfx"], e["hafif"]) for e in simsek.sfx_events if e["mod"] == "ortam"}
    assert ortam == {("wind", True), ("thunder", True)}
    # "Şimşek indiği anda tek bir net gök gürültüsü" -> şimşeğin geçtiği sahneye (7-10 sn) bağlı
    assert [{k: v for k, v in e.items() if k != "yasak"} for e in an] == [
        {"sfx": "thunder", "mod": "an", "hafif": False, "pencere": (7.0, 10.0)}]
    # KAÇINILACAKLAR (yağmur, insan) her olayda MMAudio negatifi olarak taşınır (sfx_miks #161)
    assert all(e["yasak"] == ["crowd chatter", "rain"] for e in simsek.sfx_events)


def test_gorselde_ses_ve_kacinilacaklar_yok(simsek):
    v = simsek.visual_prompt.lower()
    for kelime in ("anlatıcı", "olmasın", "insan", "yağmur perdesi", "4k", "24 kare", "16:9", "yoktur"):
        assert kelime not in v, kelime
    assert "fırtına bulutu" in v and "şimşek" in v


def test_sahneler(simsek):
    assert [(b, e) for b, e, _ in simsek.scenes] == [(0.0, 3.0), (3.0, 7.0), (7.0, 10.0)]
    assert "fırtına bulutu" in simsek.scenes[0][2]
    assert "buz kristalleri" in simsek.scenes[1][2]
    assert "şimşek" in simsek.scenes[2][2]
    assert "Fotogerçekçi" in simsek.shared_visual and "Ani kesme" not in simsek.shared_visual


def test_anlatici_ekran_disi(simsek):
    assert simsek.on_camera_speaker is False
    assert simsek.voice_gender is None


@pytest.mark.parametrize("satir,beklenen", [
    ("0-3. saniye: bulut", (0.0, 3.0, "bulut")),
    ("3–7 sn: içeri", (3.0, 7.0, "içeri")),
    ("7-10s: şimşek", (7.0, 10.0, "şimşek")),
    ("0,5-2 saniye) giriş", (0.5, 2.0, "giriş")),
])
def test_sahne_satiri_bicimleri(satir, beklenen):
    assert sahneleri_ayir(satir) == [beklenen]


@pytest.mark.parametrize("metin,yok", [
    ("kare kare çekilmiş sade bir oda", {"snow_wind", "music_sad"}),
    ("adam \"merhaba\" diyor, yağmur yağmasın", {"rain"}),
    ("sokak. Kalabalık olmasın.", {"crowd_chatter"}),
    ("no rain, a quiet street", {"rain"}),
])
def test_olumsuz_ve_yanlis_eslesme_efekt_vermez(metin, yok):
    assert not yok & set(parse(metin).sfx_triggers)


def test_olumlu_efekt_korunur():
    assert "rain" in parse("yağmurlu bir sokakta yürüyen kadın").sfx_triggers
    assert "thunder" in parse("Uzaktan gök gürültüsü duyulur.").sfx_triggers


def test_konusma_metni_efekt_tetiklemez():
    assert parse('anlatıcı der: "Şimşek çaktı ve yağmur başladı"').sfx_triggers == []


@pytest.mark.parametrize("metin,cinsiyet,ekranda", [
    ('Kadın kameraya bakıp "Hoş geldiniz" diyor', "kadın", True),
    ('Yaşlı bir adam "Merhaba evlat" diyor', "erkek", True),
    ('Erkek anlatıcı sesiyle: "Bu bir hikâye"', "erkek", False),
    ('Sakin bir kadın sesiyle dış ses: "Deniz sakin"', "kadın", False),
    ('Ormanda yürüyüş. "Ne güzel bir gün"', None, True),
])
def test_ses_cinsiyeti_ve_ekranda_konusan(metin, cinsiyet, ekranda):
    p = parse(metin)
    assert p.voice_gender == cinsiyet
    assert p.on_camera_speaker is ekranda


def test_bolumlu_ses_cinsiyeti():
    p = parse("SAHNE\nKadın bir sunucu stüdyoda kameraya bakıyor.\n\nSES\n"
              "Kadın sesi şunu söyler: \"Hoş geldiniz\"")
    assert p.voice_gender == "kadın" and p.on_camera_speaker is True


def test_gunun_saati_tum_kliplere_yayilir(simsek):
    # yalnızca 0-3 sn sahnesinde "alacakaranlık" yazıyor; ortak metin her klibe taşır
    assert simsek.shared_visual.startswith("Tüm sahnelerde zaman ve ışık aynı: alacakaranlık.")
    assert "zaman ve ışık" not in parse("SAHNE\n0-2 sn: gece sokak\n2-4 sn: gece meydan").shared_visual


def test_kacinilacaklar_olumlu_karsiligi(simsek):
    # CFG 1'de negatif prompt yok: yasak pozitif metne olumlu karşılığıyla yazılır
    for c in ("Yağmursuz kuru bir fırtına; hava kuru ve berraktır.",
              "Yerle bulut arasındaki hava tamamen kurudur.",
              "Gökyüzünde yalnızca tek bir şimşek vardır.", "Manzara tamamen ıssızdır."):
        assert c in simsek.shared_visual
    # fırtına olmayan sahnede genel kuru hava cümlesi
    p = parse("SAHNE\nboş bir sokak\n\nKAÇINILACAKLAR\nyağmur olmasın")
    assert "Hava kuru ve berraktır." in p.shared_visual and "fırtına" not in p.shared_visual
    p = parse("SAHNE\nyağmurlu bir sokak\n\nKAÇINILACAKLAR\nyağmur olmasın")
    assert "kuru" not in p.shared_visual      # görsel yağmur istiyorsa çelişen cümle eklenmez


@pytest.mark.parametrize("cumle", [
    "Dünyayı yok eden dev meteor düşüyor.", "Kaçınılmaz son yaklaşıyor.", "Asla durmayan at koşuyor.",
    "Kadın not yazıyor.", "Elmasın ışığı odaya yayılıyor."])
def test_olumsuz_gorunen_ama_olmayan_cumle_sahnede_kalir(cumle):
    # bu cümleler sahneden silinip kaçınılacaklara (negatif) yazılıyordu
    p = parse(f"SAHNE\n{cumle}\n\nKAÇINILACAKLAR\nyağmur olmasın")
    assert cumle.rstrip(".") in p.visual_prompt
    assert cumle.rstrip(".") not in p.avoid_text
