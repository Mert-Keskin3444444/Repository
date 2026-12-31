"""Senaryo yazarı ton seçmediğinde anlatıcının sesi ve müzik (otonom_audio.ruh_bul): seçilen tarz, anlatımda bir kez geçen sözden güçlüdür."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video"))
import otonom_audio as oa

DUZ = "A calm sea lies under fog. A small robot walks past the ancient wall."


@pytest.mark.parametrize("tarz, soz, beklenen", [
    # Köprü çökerken huzur müziği çalıyordu: "nefes aldı" gevşeme çağrısı değildir
    ("macera", "Köprü yıkılırken neden gaza bastı? Altında on metre boşluk vardı! Dumanın içinde kapıyı buldu. Yaşlı adam yeniden nefes aldı.", "macera"),
    # Eski kentte geçen macera belgesel, çocuklu macera masal sesiyle okunuyordu
    ("macera", "Antik bir kentin taş zemininde iki çocuk koşuyor. Küçük kardeşi ırmakta sürükleniyordu! Yüzen bir kapıya tutunup uzandı.", "macera"),
    # "Gece yarısı" yarış, "ağlarını" ağlamak sayılıyordu
    ("korku", "Gece yarısı tünele su doluyordu, neden kaçmadı? Paslı vanaya asıldı ama vana kıpırdamadı! Bütün gücüyle bir daha asıldı.", "korku"),
    ("sinematik", "Fırtına koparken yaşlı balıkçı tüm ağlarını denize fırlatıyordu! Ağları olmadan ne yapacaktı? Sandal hafifleyip dalgayı aştı.", "sinematik"),
    ("korku", "Gece yarısı bir çocuk yatağında yoktu! Asansörden bir tıkırtı geliyordu. Kapıyı zorladı! Tavşanını düşürdüğü için inmişti.", "korku"),
    ("tarih", "Kale kapısının zinciri koptu, neden o koştu? Kapıyı omzuyla tuttu! Bileziği ona o çocuk hediye etmişti, şimdi zincire çaktı.", "belgesel"),
    # Anlatımın tamamı başka bir duyguyu söylüyorsa söz kazanır
    ("tarih", "Yalnız kalan dede her akşam aynı bankta oturuyordu. Eşine veda edemediği güne özlem duyuyordu. Bugün ilk kez ağlıyor, çünkü mektup geldi.", "huzun"),
])
def test_uzun_anlatimda_tek_soz_tarzin_tonunu_degistirmez(tarz, soz, beklenen):
    assert oa.ruh_bul(soz, DUZ, "", tarz) == beklenen


def test_kisa_konuda_tek_ipucu_yeter_ve_yazarin_secimi_her_seyin_onundedir():
    assert oa.ruh_bul("Antik kentte minik bir çocuk", DUZ, "", "") == "masal"
    assert oa.ruh_bul("Karanlık bir evde", "", "", "pixar") == "korku"
    assert oa.ruh_bul("Antik kentte minik bir çocuk", DUZ, "huzun", "macera") == "huzun"


def test_ayni_tarifin_her_sahnede_yinelenmesi_ipucunu_cogaltmaz():
    sahne = "A peaceful old harbour with stone steps and a red boat at the pier."
    assert oa.ruh_bul("Bir mektup", " ".join(f"{sahne} He lifts rope number {i}." for i in range(4)), "", "sinematik") == "sinematik"


def test_buyuk_harfli_konuda_ipucu_kaybolmaz():
    assert oa.ruh_bul("IŞIKSIZ KARANLIK EVDE HAYALET") == oa.ruh_bul("HAUNTED INN") == "korku"
