#!/usr/bin/env python3
"""
Kısa bir konuyu/temayı TTS'e uygun, karaktere ve videoya yaraşır bir konuşma metnine genişletir.

Tamamen yerel çalışır — dışarıya istek atmaz, API anahtarı gerekmez.
Wan/video altyapısının kendi şablon motoru kullanılır.

Kullanım:
    from konu_genislet import genislet
    metin = genislet("kekonun 1 gününü anlatan")
    # → "Sabah 7'de alarm çalıyor ama keko zaten uyanık..."
"""
from __future__ import annotations

import hashlib
import re

# ---------------------------------------------------------------------------
# Şablon havuzu — konu içeriğine göre varyasyon seçilir (hash ile sabit)
# ---------------------------------------------------------------------------

_ACILIS = [
    "Ve işte o an geldi.",
    "Bugün farklı bir gün.",
    "Hazır mısınız? Çünkü bu inanılmaz.",
    "Kimse tahmin etmiyordu ama oldu.",
    "İşte bu yüzden efsane deniyor.",
    "Her şey bir anda değişebilir.",
    "Bazen hayat sürprizlerle dolu olur.",
    "Bunu görmek için buraya kadar gelmek zorundaydınız.",
    "Şimdi dikkatlice izleyin.",
    "Bu sahne her şeyi değiştiriyor.",
]

_ORTA_FIILLI = [
    "{konu} — her detay burada, tam anlamıyla.",
    "{konu}; bunu kaçırırsanız pişman olursunuz.",
    "{konu} ve bu an tarihe geçiyor.",
    "İşte {konu}. Hiçbir şey göründüğü gibi değil.",
]

_ORTA_ISIM = [
    "{konu} hakkında her şey bu videoda. Gözlerinizi ayırmayın.",
    "{konu} — tüm gerçekler, tüm detaylar, sadece burada.",
    "{konu} üzerine söylenecek en özel şeyler bu karede gizli.",
    "Bugün {konu} konusunu ele alıyoruz; hazır olun.",
]

_KAPANIS = [
    "Ve bu, sadece başlangıçtı.",
    "Bunu unutmak mümkün değil.",
    "İşte bu yüzden her an önemli.",
    "Bir daha olmayabilir; ama bu an gerçekti.",
    "Bu sahne, uzun süre konuşulacak.",
    "Hayat böyle anlarda güzel.",
    "Sonraki sahneyi merak ediyorsanız, bekleyin.",
    "Daha iyisi gelecek — ama bu an efsane.",
]

_EKSTRA = [
    "Hiç kimsenin görmediği açıları yakalıyoruz.",
    "Kamera her şeyi kaydetti.",
    "Sesi kapatmayın — ses de bir o kadar önemli.",
    "Yorum yazmayı unutmayın.",
    "",  # bazen ek cümle yok
    "",
]


def _pick(lst: list, konu: str, offset: int = 0) -> str:
    """Konuya göre sabit (tekrarlanabilir) ama çeşitli seçim yapar."""
    idx = int(hashlib.md5((konu + str(offset)).encode()).hexdigest(), 16) % len(lst)
    return lst[idx]


# Fiil ekleri: son kelime bu eklerden biriyle bitiyorsa "fiilli" şablon kullanılır
_FIIL_EKLER = (
    "an", "en", "ıyor", "iyor", "uyor", "üyor",
    "dı", "di", "du", "dü", "tı", "ti", "tu", "tü",
    "yor", "mış", "miş", "muş", "müş", "ar", "er",
)


def _sablon_genislet(konu: str) -> str:
    """Kısa konuyu yerel şablonla 2-4 cümlelik konuşmaya çevirir."""
    konu = konu.strip().rstrip(".")
    konu_duz = konu[:1].replace("i", "İ").upper() + konu[1:]

    son_kelime = konu.split()[-1].lower() if konu.split() else ""
    fiilsiz = not any(son_kelime.endswith(e) for e in _FIIL_EKLER)

    acilis  = _pick(_ACILIS, konu, 0)
    kapanis = _pick(_KAPANIS, konu, 1)
    ekstra  = _pick(_EKSTRA, konu, 2)

    if fiilsiz:
        orta_sablonu = _pick(_ORTA_ISIM, konu, 3)
    else:
        orta_sablonu = _pick(_ORTA_FIILLI, konu, 3)

    orta = orta_sablonu.replace("{konu}", konu_duz)

    parcalar = [acilis, orta]
    if ekstra:
        parcalar.append(ekstra)
    parcalar.append(kapanis)

    return " ".join(parcalar)


# ---------------------------------------------------------------------------
# Ana fonksiyon
# ---------------------------------------------------------------------------

def tam_metin_mi(metin: str) -> bool:
    """Girdi kısa bir konu değil, hazır bir konuşma metni mi?
    8 kelimeden uzun ya da içinde cümle sonu noktalaması (. ! ?) varsa evet."""
    m = (metin or "").strip()
    return len(m.split()) > 8 or any(c in m.rstrip(".!?…") for c in ".!?")


def genislet(konu: str, max_chars: int = 400) -> str:
    """
    Kısa konuyu TTS'e hazır konuşma metnine çevirir. Tamamen yereldir.

    Args:
        konu:      Kısa tema/konu cümlesi (örn. "kekonun 1 gününü anlatan")
        max_chars: Maksimum karakter sınırı (TTS limiti)

    Returns:
        Genişletilmiş Türkçe konuşma metni
    """
    if not (konu or "").strip():
        return ""

    if tam_metin_mi(konu):
        # Kullanıcı hazır konuşma metni yazmış: şablona sarmadan AYNEN kullan
        metin = konu.strip()
    else:
        metin = _sablon_genislet(konu)

    if len(metin) > max_chars:
        metin = metin[:max_chars]
        son_nokta = max(metin.rfind("."), metin.rfind("!"), metin.rfind("?"))
        if son_nokta > max_chars // 2:
            metin = metin[: son_nokta + 1]
        elif " " in metin:   # cümle sonu yoksa sözcüğün ortasından kesme
            metin = metin[: metin.rfind(" ")]

    return metin.strip()
