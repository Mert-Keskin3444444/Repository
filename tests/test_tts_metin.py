"""video/runpod/tts.py metin hazırlama: sıra sayıları ("2. oldu") yazıya doğru okunmalı."""
import importlib.util
from pathlib import Path

import pytest

pytest.importorskip("numpy")
TTS = Path(__file__).resolve().parents[1] / "video" / "runpod" / "tts.py"


@pytest.fixture(scope="module")
def tts():
    spec = importlib.util.spec_from_file_location("runpod_tts", TTS)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.mark.parametrize("n,beklenen", [
    (1, "birinci"), (2, "ikinci"), (3, "üçüncü"), (4, "dördüncü"), (6, "altıncı"),
    (9, "dokuzuncu"), (10, "onuncu"), (21, "yirmi birinci"), (24, "yirmi dördüncü"),
    (40, "kırkıncı"), (60, "altmışıncı"), (100, "yüzüncü"), (1000, "bininci"),
])
def test_sira_yaz(tts, n, beklenen):
    assert tts.sira_yaz(n) == beklenen


def test_metinde_sira_sayisi(tts):
    # Eskiden "iki. oldu" okunuyordu (rakam + nokta kardinal kalıyordu)
    assert tts.metni_hazirla("Ali 2. oldu, 21. yüzyıl.") == "Ali ikinci oldu, yirmi birinci yüzyıl."


def test_cumle_sonu_sayi_sira_olmaz(tts):
    assert tts.metni_hazirla("Yaşım 25. Sonra geldim.") == "Yaşım yirmi beş. Sonra geldim."
    assert tts.metni_hazirla("Fiyat 3,5 TL ve 1.250 kişi") == "Fiyat üç virgül beş lira ve bin iki yüz elli kişi"  # TL: Faz E kısaltma okunuşu
    assert tts.metni_hazirla("28.000 TL'yi 8 TL’ye çevirdi, 10TL'si kaldı.") == "yirmi sekiz bin lirayı sekiz liraya çevirdi, on lirası kaldı."
    assert tts.metni_hazirla("TL'nin değeri 50 TL'den düştü.") == "liranın değeri elli liradan düştü."


def test_saat_noktali(tts):
    # "Saat 14.30" ondalık değil saat: "on dört virgül otuz" okunuyordu
    assert tts.metni_hazirla("Saat 14.30 da geldi") == "Saat on dört otuz da geldi"
    assert tts.metni_hazirla("saat 9.05") == "saat dokuz sıfır beş"
    assert tts.metni_hazirla("oran 14.30 oldu") == "oran on dört virgül otuz oldu"


@pytest.mark.parametrize("metin,beklenen", [
    ("14:30da gel", "on dört otuzda gel"),
    ("saat 14.30da gel", "saat on dört otuzda gel"),
    ("saat 9.05te", "saat dokuz sıfır beşte"),
    ("9:05te", "dokuz sıfır beşte"),
    ("Saat 14.30'da", "Saat on dört otuzda"),
])
def test_saat_bitisik_ek(tts, metin, beklenen):
    assert tts.metni_hazirla(metin) == beklenen


# --- Faz E PR-C: kısaltma okunuşu ------------------------------------------------------------
@pytest.mark.parametrize("girdi,beklenen", [
    ("Faz D tamamlandı.", "Faz De tamamlandı."),
    ("Faz C bitti, 4K.", "Faz Ce bitti, dört Ka."),
    ("4K videoyu 1080p yerine 4K60 ürettik.", "dört Ka videoyu bin seksen pe yerine dört Ka altmış ürettik."),
    ("8K, 4K'da çalışır", "sekiz Ka, dört Ka'da çalışır"),
    ("ABD'ye gitti, NATO toplandı.", "A be de'ye gitti, NATO toplandı."),
    ("TRT ve THY, 3D film, 5G ağı", "Te re te ve Te he ye, üç De film, beş Ge ağı"),
    ("Faz D'de PR açıldı", "Faz De'de Pe re açıldı"),
    ("ODTÜ ve İTÜ öğrencileri USB taktı", "O de te ü ve İ te ü öğrencileri U se be taktı"),
    ("Bu ÇOK güzel ama CHP ve AKP toplandı", "Bu ÇOK güzel ama Ce he pe ve A ka pe toplandı"),
])
def test_kisaltma_harf_adiyla_okunur(tts, girdi, beklenen):
    assert tts.metni_hazirla(girdi) == beklenen


@pytest.mark.parametrize("girdi", ["O da geldi. A, bu ne?", "X. Faz", "MİX. Karışık",
                                   "DİKKAT BU ÇOK ÖNEMLİ", "NASA ve NATO", "iPhone aldım",
                                   "Bu ÇOK güzel oldu", "Bunu BEN yaptım", "Sen NE dedin?", "Hadi GEL buraya"])
def test_kisaltma_olmayan_dokunulmaz(tts, girdi):
    assert tts.metni_hazirla(girdi) == girdi


@pytest.mark.parametrize("girdi,beklenen", [
    ("II. Dünya Savaşı ve V. Karl", "ikinci Dünya Savaşı ve beşinci Karl"),
    ("Son sultan II. Abdülhamid'in kapısı", "Son sultan ikinci Abdülhamid'in kapısı"),
    ("XIV. Louis, XX. yüzyılda, X. yüzyıl", "on dördüncü Louis, yirminci yüzyılda, onuncu yüzyıl"),
    ("M.Ö. 300'de yapıldı, MÖ 44'te yıkıldı, M.S. 79'da", "milattan önce üç yüzde yapıldı, milattan önce kırk dörtte yıkıldı, milattan sonra yetmiş dokuzda"),
    ("Dr. Kaya sustu. Prof. Dr. Ali geldi.", "Doktor Kaya sustu. Profesör Doktor Ali geldi."),
    ("Altın, inci vb. eşyalar. Elma vb. Sonra gitti.", "Altın, inci ve benzeri eşyalar. Elma ve benzeri. Sonra gitti."),
    ("21. yy'da su bitti", "yirmi birinci yüzyılda su bitti"),
])
def test_noktali_kisaltma_ve_roma_sayisi_sozuyle_okunur(tts, girdi, beklenen):
    assert tts.metni_hazirla(girdi) == beklenen


@pytest.mark.parametrize("girdi,beklenen", [
    ("22.12.2026 tarihinde", "yirmi iki aralık iki bin yirmi altı tarihinde"),
    ("29/10/1923'te kuruldu", "yirmi dokuz ekim bin dokuz yüz yirmi üçte kuruldu"),
    ("2026-01-05", "beş ocak iki bin yirmi altı"),
    ("1. Dünya Savaşı", "birinci Dünya Savaşı"),
    ("Savaştan sonra 2. Dünya Savaşı çıktı.", "Savaştan sonra ikinci Dünya Savaşı çıktı."),
    ("Kral 15. Louis öldü.", "Kral on beşinci Louis öldü."),
    ("Yaşım 25. Sonra geldim.", "Yaşım yirmi beş. Sonra geldim."),
    ("4'ü kaldı, 4'e indi, 24'ünde, 4'te", "dördü kaldı, dörde indi, yirmi dördünde, dörtte"),
    ("3-5 kişi", "üç ila beş kişi"),
    ("1914-1918 arası", "bin dokuz yüz on dört ile bin dokuz yüz on sekiz arası"),
    ("%20-30 arttı", "yüzde yirmi ila otuz arttı"),
    ("Maç 2-1 bitti, 7/24 açık", "Maç iki bir bitti, yedi yirmi dört açık"),
    ("Hava -5 derece", "Hava eksi beş derece"),
    ("1/2 pay", "bir bölü iki pay"),
    ("%3,5'i ve 1,4'ü", "yüzde üç virgül beşi ve bir virgül dördü"),
    ("Apollo-11 indi", "Apollo on bir indi"),
    ("1939-1945 yılları arasında", "bin dokuz yüz otuz dokuz ile bin dokuz yüz kırk beş yılları arasında"),
    ("saat 10:00'da, 9:00-17:30", "saat onda, dokuz ila on yedi otuz"),
    ("-40°C soğuk, 5 km'lik yol, 100 m² alan", "eksi kırk derece soğuk, beş kilometrelik yol, yüz metrekare alan"),
    ("120 km/sa hızla, 3x hızlı", "saatte yüz yirmi kilometre hızla, üç kat hızlı"),
    ("$5 milyon, 5₺, 3,5€", "beş milyon dolar, beş lira, üç virgül beş avro"),
    ("5₺'ye aldı, $5'ı verdi, 5 km'deki köy", "beş liraya aldı, beş doları verdi, beş kilometredeki köy"),
    ("Işık 300.000 km/s, 5 m/s rüzgar", "Işık saniyede üç yüz bin kilometre, saniyede beş metre rüzgar"),
    ("A4 kağıdı, F16 uçağı, 5 masa", "A dört kağıdı, Fe on altı uçağı, beş masa"),
    ("1000000000000000", "bir katrilyon"),
    ("1234567890123456789", "bir iki üç dört beş altı yedi sekiz dokuz sıfır bir iki üç dört beş altı yedi sekiz dokuz"),
    ("10.000-20.000 yıl", "on bin ila yirmi bin yıl"),
])
def test_tarih_sira_aralik_eksi_ve_ek(tts, girdi, beklenen):
    assert tts.metni_hazirla(girdi) == beklenen


def test_okunus_defteri_yazilisi_soze_cevirir_altyazi_kelimesi_yerinde_kalir(tts, monkeypatch):
    import json
    import sys

    sys.path.insert(0, str(TTS.parents[1]))
    import otonom_hizala as h
    defter = [["York", "Yörk"], ["Shakespeare", "Şekspir"], ["New York", "Nüv York"], ["pizza", "pitsa"], ["AI", "ey ay"], ["iPhone 15", "ayfon on beş"], ["C++", "si artı artı"]]
    monkeypatch.setenv("MERT_OKUNUS", json.dumps(defter))
    for yazi, okunan in (("Shakespeare’in evi NEW YORK'ta, York küçük.", "Şekspir'in evi Nüv York'ta, Yörk küçük."),
                         ("Pizzayı AI yaptı, AIDS değil.", "pitsayı ey ay yaptı, AIDS değil."), ("iPhone 15'te C++ zor.", "ayfon on beş'te si artı artı zor.")):
        assert tts.metni_hazirla(yazi) == okunan
        kelimeler = h.okunuslar(yazi)                                       # altyazı yazılışı gösterir, seste okunuşu arar
        assert len(kelimeler) == len(yazi.split()) and "".join(kelimeler) == h.harfleri(okunan)
    for bozuk in ("", "[]", "{", "[1]", "null"):
        monkeypatch.setenv("MERT_OKUNUS", bozuk)
        assert tts.metni_hazirla("Shakespeare 3 kez güldü.") == "Shakespeare üç kez güldü."
