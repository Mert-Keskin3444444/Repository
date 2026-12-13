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
    ("TRT ve THY, 3D film, 5G ağı", "Te re te ve Te ha ye, üç De film, beş Ge ağı"),
    ("Faz D'de PR açıldı", "Faz De'de Pe re açıldı"),
    ("ODTÜ ve İTÜ öğrencileri USB taktı", "O de te ü ve İ te ü öğrencileri U se be taktı"),
    ("Bu ÇOK güzel ama CHP ve AKP toplandı", "Bu ÇOK güzel ama Ce ha pe ve A ka pe toplandı"),
])
def test_kisaltma_harf_adiyla_okunur(tts, girdi, beklenen):
    assert tts.metni_hazirla(girdi) == beklenen


@pytest.mark.parametrize("girdi", ["O da geldi. A, bu ne?", "II. Dünya Savaşı ve V. Karl",
                                   "DİKKAT BU ÇOK ÖNEMLİ", "NASA ve NATO", "iPhone aldım",
                                   "Bu ÇOK güzel oldu", "Bunu BEN yaptım", "Sen NE dedin?", "Hadi GEL buraya"])
def test_kisaltma_olmayan_dokunulmaz(tts, girdi):
    assert tts.metni_hazirla(girdi) == girdi
