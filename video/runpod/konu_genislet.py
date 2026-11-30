#!/usr/bin/env python3
"""
Kısa bir konuyu/temayı TTS'e uygun, karaktere ve videoya yaraşır bir konuşma metnine genişletir.

Öncelik sırası:
  1. STUDYO_LLM_KEY ortam değişkeni varsa → Anthropic Claude API (claude-haiku-5-5)
  2. Yok ise → şablon tabanlı genişletme (yerel, API gerekmez)

Kullanım:
    from konu_genislet import genislet
    metin = genislet("kekonun 1 gününü anlatan")
    # → "Sabah 7'de alarm çalıyor ama keko zaten uyanık..."
"""
from __future__ import annotations

import os
import random
import re

# ---------------------------------------------------------------------------
# LLM yolu (opsiyonel)
# ---------------------------------------------------------------------------

_LLM_KEY   = os.environ.get("STUDYO_LLM_KEY", "")
_LLM_MODEL = os.environ.get("STUDYO_LLM_MODEL", "claude-haiku-5-5")

_SYSTEM_PROMPT = (
    "Sen bir video anlatıcısısın. Kullanıcı sana kısa bir konu veya tema verir, "
    "sen bunu videoya uygun, enerjik, akıcı ve 'efsane' tarzda 2-5 cümlelik Türkçe bir konuşma metnine çevirirsin. "
    "Metin TTS ile seslendirilecek; teknik terim, URL veya madde imi kullanma. "
    "Sadece konuşma metnini yaz, başka hiçbir şey ekleme."
)


def _llm_genislet(konu: str) -> str | None:
    """Anthropic API ile konu → konuşma. Hata olursa None döner."""
    try:
        import anthropic  # pip install anthropic
        client = anthropic.Anthropic(api_key=_LLM_KEY)
        msg = client.messages.create(
            model=_LLM_MODEL,
            max_tokens=300,
            system=_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": konu.strip()}],
        )
        text = msg.content[0].text.strip()
        return text if text else None
    except Exception as e:
        print(f"[konu_genislet] LLM hatası, şablona düşülüyor: {e}")
        return None


# ---------------------------------------------------------------------------
# Şablon yolu (her zaman çalışır)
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
]

_KAPANIS = [
    "Ve bu, sadece başlangıçtı.",
    "Bunu unutmak mümkün değil.",
    "İşte bu yüzden her an önemli.",
    "Bir daha olmayabilir; ama bu an gerçekti.",
    "Bu sahne, uzun süre konuşulacak.",
    "Hayat böyle anlarda güzel.",
]


def _sablon_genislet(konu: str) -> str:
    """Kısa konuyu basit şablonla 2-3 cümlelik konuşmaya çevirir."""
    konu = konu.strip().rstrip(".")

    # Küçük harf ise başlangıç büyüt
    konu_duz = konu[0].upper() + konu[1:] if konu else konu

    acilis  = random.choice(_ACILIS)
    kapanis = random.choice(_KAPANIS)

    # Konu zaten fiil içeriyorsa ("koşan", "anlatan" gibi) farklı bağla
    fiil_ekler = ("an", "ıyor", "iyor", "uyor", "üyor", "dı", "di", "du", "dü",
                  "yor", "mış", "miş", "muş", "müş")
    son_kelime = konu.split()[-1].lower() if konu.split() else ""
    fiilsiz = not any(son_kelime.endswith(e) for e in fiil_ekler)

    if fiilsiz:
        orta = f"{konu_duz} hakkında her şey bu videoda. Gözlerinizi ayırmayın."
    else:
        orta = f"{konu_duz} — her detay burada, tam anlamıyla."

    return f"{acilis} {orta} {kapanis}"


# ---------------------------------------------------------------------------
# Ana fonksiyon
# ---------------------------------------------------------------------------

def genislet(konu: str, max_chars: int = 400) -> str:
    """
    Kısa konuyu TTS'e hazır konuşma metnine çevirir.

    Args:
        konu:      Kısa tema/konu cümlesi (örn. "kekonun 1 gününü anlatan")
        max_chars: Maksimum karakter sınırı (TTS limiti)

    Returns:
        Genişletilmiş Türkçe konuşma metni
    """
    if not (konu or "").strip():
        return ""

    metin = None
    if _LLM_KEY:
        metin = _llm_genislet(konu)

    if not metin:
        metin = _sablon_genislet(konu)

    # Güvenlik: TTS karakter sınırını aş
    if len(metin) > max_chars:
        # Cümle sonunda kes
        metin = metin[:max_chars]
        son_nokta = max(metin.rfind("."), metin.rfind("!"), metin.rfind("?"))
        if son_nokta > max_chars // 2:
            metin = metin[: son_nokta + 1]

    return metin.strip()
