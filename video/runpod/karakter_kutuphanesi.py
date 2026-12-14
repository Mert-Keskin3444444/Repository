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
import os

KATALOG_ADI = "karakterler.json"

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
    """Seçili LoRA için 'tetikleyici, kimlik' önekini döner; kayıt yoksa "" (sessiz atlama).

    lora_path: tam dosya yolu ya da bare dosya adı (server_main zaten tam yola çözüyor)."""
    if not lora_path:
        return ""
    ad = os.path.basename(lora_path)
    dizin = lora_dir or os.path.dirname(lora_path) or "/workspace/loras"
    kayit = _katalog_yukle(dizin).get(ad)
    if not kayit:
        return ""
    tetikleyici = (kayit.get("tetikleyici") or "").strip().strip(",")
    kimlik = (kayit.get("kimlik") or "").strip().strip(",")
    return ", ".join(p for p in (tetikleyici, kimlik) if p)


def onek_uygula(metin, onek):
    """onek'i metnin EN BAŞINA ekler; onek boşsa metni, metin boşsa öneki aynen döner.
    Tetikleyici kelime zaten metinde geçiyorsa çifte eklemeyi önler."""
    if not onek:
        return metin
    if not metin:
        return onek
    ilk_sozcuk = onek.split(",")[0].strip().lower()
    if ilk_sozcuk and ilk_sozcuk in metin.lower():
        return metin
    return f"{onek}, {metin}"
