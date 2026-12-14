"""Karakter LoRA kimlik kilidi (Faz J Madde 2).

Kök sebep (Mert, Keko Shorts final izleme): keko_v1 LoRA seçiliyken tetikleyici kelime VE
sabit fiziksel kimlik tarifi (ten, saç, bıyık, yaş/milliyet) İngilizce sahne promptunun başına
hiç basılmıyordu — model her sahnede "benzer ama farklı" bir yüz üretip devamlılığı kırıyordu.
LoRA ağırlığı tek başına yetmiyor: Wan2.1 karakter LoRA'ları metin tetikleyicisi + açık kimlik
tarifi olmadan rastgele kimliğe doğru sürükleniyor (bilinen bir LoRA sınırlaması).

Katalog: LORA_DIR/karakterler.json
  {"keko_v1.safetensors": {"tetikleyici": "keko_v1",
                            "kimlik": "fair Mediterranean skin, straight dark short hair, "
                                      "thin mustache, young Turkish man, exact same face"}}

Dosya yoksa ya da kayıt bulunamazsa onek boş string döner — sessizce atlanır, hata fırlatmaz
(yalnızca bilinen/kataloglanmış karakterler için kilitlenir; kataloglanmamış bir LoRA seçilirse
eskisi gibi davranılır)."""
import json
import logging
import os
import re

log = logging.getLogger(__name__)

KATALOG_ADI = "karakterler.json"

# Faz K Madde 4 (Mert, Keko v2 viralite incelemesi sonrası): çok sahneli yüz devamlılığı ~%75 —
# kimlik tarifi çok genel kalınca ("young Turkish man, exact same face" gibi) model tek bir
# geometrik yüz yerine "o tipe benzeyen" farklı yüzler üretiyor. Beş yüz çapası kategorisinden en
# az ikisi tarif edilmemişse log.warning ile görünür kılınır (kayıtsız-LoRA uyarısıyla aynı sınıf:
# sessizce zayıf kilit, fark edilmeden düşük yüz tutarlılığına yol açar).
# Mert #312 onay notu (14 Ara): "chin\w*" kelime sınırı yok, "Chinese" kelimesiyle de eşleşiyordu
# (yanlış pozitif -> uyarı eşiği yanlışlıkla aşılıp zayıf kimlik fark edilmeyebilirdi); "beard\w*"
# da "bearded dragon" gibi hayvan türü adlarıyla çakışabilir (#290/#297'deki kısa-kök sınıfı).
_YUZ_CAPASI_KATEGORILERI = {
    "çene hattı": re.compile(r"jaw\w*|\bchin\b", re.I),
    "burun": re.compile(r"\bnose\w*", re.I),
    "kaş": re.compile(r"eyebrow\w*|brow\w*", re.I),
    "bıyık/sakal kalınlığı": re.compile(
        r"mustache\w*|moustache\w*|bearded\w*(?!\s+dragon\w*)|\bbeard\b|stubble\w*", re.I),
    "saç ayrımı": re.compile(r"hair\w*", re.I),
}

_onbellek = None
_onbellek_yol = None


def _katalog_yukle(dizin):
    global _onbellek, _onbellek_yol
    yol = os.path.join(dizin, KATALOG_ADI)
    if _onbellek is not None and _onbellek_yol == yol:
        return _onbellek
    try:
        with open(yol, "r", encoding="utf-8") as f:
            _onbellek = json.load(f)
    except (OSError, ValueError):
        _onbellek = {}
    _onbellek_yol = yol
    return _onbellek


def _onbellegi_temizle():
    """Yalnız testler için: katalog önbelleğini sıfırlar."""
    global _onbellek, _onbellek_yol
    _onbellek, _onbellek_yol = None, None


def kimlik_onek(lora_path, lora_dir=None):
    """Seçili LoRA için 'tetikleyici, kimlik' önekini döner; kayıt yoksa "" (sessiz atlama,
    ama GM'in isteği üzerine (2026-12-14) artık log.warning ile görünür kılınıyor — bir
    karakter LoRA seçilmişken katalogda kaydı yoksa kimlik kilidi fark edilmeden devre dışı
    kalmasın diye)."""
    if not lora_path:
        return ""
    ad = os.path.basename(lora_path)
    dizin = lora_dir or os.path.dirname(lora_path) or "/workspace/loras"
    kayit = _katalog_yukle(dizin).get(ad)
    if not kayit:
        log.warning(
            "[karakter_kutuphanesi] '%s' icin karakterler.json'da kayit bulunamadi "
            "(dizin: %s) - kimlik kilidi bu LoRA icin DEVRE DISI.", ad, dizin)
        return ""
    tetikleyici = (kayit.get("tetikleyici") or "").strip().strip(",")
    kimlik = (kayit.get("kimlik") or "").strip().strip(",")
    _kimlik_zayifligini_denetle(ad, kimlik)
    return ", ".join(p for p in (tetikleyici, kimlik) if p)


def _kimlik_zayifligini_denetle(ad, kimlik):
    """Faz K Madde 4: kimlik tarifi beş yüz çapası kategorisinden (çene hattı, burun, kaş,
    bıyık/sakal kalınlığı, saç ayrımı) ikiden azını belirtiyorsa uyarı loglanır — çok genel bir
    tarif ("exact same face" gibi) tek başına tutarlı yüz üretimi için yeterli bir çapa değildir."""
    eksik = [ad_kat for ad_kat, desen in _YUZ_CAPASI_KATEGORILERI.items() if not desen.search(kimlik or "")]
    bulunan_sayisi = len(_YUZ_CAPASI_KATEGORILERI) - len(eksik)
    if bulunan_sayisi < 2:
        log.warning(
            "[karakter_kutuphanesi] '%s' kimlik tarifi zayıf (yalnız %d/%d yüz çapası kategorisi "
            "var, eksik: %s) - çok sahneli yüz tutarlılığı düşük olabilir.",
            ad, bulunan_sayisi, len(_YUZ_CAPASI_KATEGORILERI), ", ".join(eksik))


def onek_uygula(metin, onek):
    """onek'i metnin EN BAŞINA ekler; onek boşsa metni, metin boşsa öneki aynen döner.

    KK incelemesi (#300): eskiden "tetikleyici kelime metinde HERHANGİ bir yerde geçiyorsa
    önek tamamen atlanır" kontrolü vardı — bu, kullanıcının sahne promptunda karakteri kendi
    tetikleyici adıyla anması gibi en gerçekçi senaryoda kimlik bloğunun TAMAMEN düşmesine
    sebep oluyordu (PR'ın çözmeye çalıştığı hatayı tam da bu durumda çözmüyordu).
    `_kimlik_kilidi_uygula` (server_main.py) zaten istek başına TAM OLARAK BİR KEZ çağrılıyor
    (üç dönüş yolundan yalnız biri çalışır, hiçbiri tekrar/iç içe çağırmaz) — yani zaten-önek-
    eklenmiş bir metin üzerinde ikinci kez çalışma riski yok, idempotency kontrolüne gerek yok.
    Yalnızca onek metnin BAŞINDA zaten varsa (örn. üst katman tarafından önceden eklenmişse)
    tekrar eklenmez; metnin ortasında geçen tetikleyici önekin eklenmesini engellemez."""
    if not onek:
        return metin
    if not metin:
        return onek
    if metin.lower().startswith(onek.lower()):
        return metin
    return f"{onek}, {metin}"
