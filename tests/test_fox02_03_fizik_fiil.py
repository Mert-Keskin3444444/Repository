"""ERR-FOX-02 ve ERR-FOX-03 regresyon testleri

ERR-FOX-02: İkincil fizik zenginleştirmesi — zemin + hareket → fizik ek metni
ERR-FOX-03: Hareket fiili kilidi — koş-/atl-/zıpl-/dön-/hızlan- çeviride yumuşamamalı
"""
import sys
import os
import re

import pytest

# video/ dizinini path'e ekle
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "video"))

from prompt_gelistir import (
    _fizik_zenginlestir,
    _hareket_fiili_koru,
    kural_gelistir,
    kutuphane,
)


# ---------------------------------------------------------------------------
# TEST 1: Kar zemini + koşma → kar tozu fizik metni eklendi
# ---------------------------------------------------------------------------
def test_kar_kosmada_toz_cikiyor():
    """Kar zemini + koşma → kar tozu fizik metni eklendi (ERR-FOX-02)."""
    tr = " karda koşan tilki "
    fizik = _fizik_zenginlestir(tr, "hayvan", "fox")
    assert fizik, "Kar + koşma için fizik eki boş döndü"
    assert "snow" in fizik.lower() or "puff" in fizik.lower() or "crystal" in fizik.lower(), (
        f"Fizik metni kar içermiyor: {fizik!r}"
    )


# ---------------------------------------------------------------------------
# TEST 2: "yavaşça koşuyor" → walking değil, slow-motion running
# ---------------------------------------------------------------------------
def test_yavasca_kosuyor_walking_degil():
    """'yavaşça koşuyor' → çeviride 'running' var, 'walking' yok (ERR-FOX-03)."""
    tr = " yavaşça koşuyor "
    # Tipik çeviri hatası: opus-mt "walking slowly" ya da "walking" üretir
    bozuk_ceviri = "The fox is walking slowly through the snow."
    duzeltilmis = _hareket_fiili_koru(tr, bozuk_ceviri)
    assert "walking" not in duzeltilmis.lower(), (
        f"'walking' hâlâ var: {duzeltilmis!r}"
    )
    assert "running" in duzeltilmis.lower() or "slow-motion" in duzeltilmis.lower(), (
        f"'running' veya 'slow-motion' bulunamadı: {duzeltilmis!r}"
    )


# ---------------------------------------------------------------------------
# TEST 3: Tilki promptu — hem kar tozu hem koşma koruması
# ---------------------------------------------------------------------------
def test_tilki_promptu_kar_tozu_ve_running():
    """Orijinal tilki promptu: kar tozu var + running var + walking yok (ERR-FOX-02 + FOX-03)."""
    prompt_tr = (
        "Kar yağan bir ormanda, kırmızı tilki kamerada yavaşça koşuyor, "
        "pençeleri tazecik kara bastıkça beyaz toz havalanıyor."
    )
    sonuc = kural_gelistir(prompt_tr)
    prompt_en = sonuc["prompt"].lower()

    # ERR-FOX-03: "walking" çevirisi engellenmeli
    assert "walking" not in prompt_en, (
        f"Prompt'ta 'walking' var (koşma koruması devre dışı): {sonuc['prompt']!r}"
    )

    # ERR-FOX-02: Kar tozu fizik eki eklenmiş olmalı
    kar_fizik = any(
        kw in prompt_en
        for kw in ["snow", "puff", "crystal", "footfall", "spray"]
    )
    assert kar_fizik, (
        f"Kar tozu fizik ifadesi bulunamadı: {sonuc['prompt']!r}"
    )


# ---------------------------------------------------------------------------
# TEST 4: Çamur sıçrama fiziği
# ---------------------------------------------------------------------------
def test_camur_atlama_fizigi():
    """'çamurda atlayan köpek' → çamur sıçrama fizik metni var (ERR-FOX-02)."""
    tr = " çamurda atlayan köpek "
    fizik = _fizik_zenginlestir(tr, "hayvan", "dog")
    assert fizik, "Çamur + atlama için fizik eki boş döndü"
    assert "mud" in fizik.lower() or "splash" in fizik.lower() or "droplet" in fizik.lower(), (
        f"Fizik metni çamur içermiyor: {fizik!r}"
    )


# ---------------------------------------------------------------------------
# TEST 5: Ateş kıvılcımı
# ---------------------------------------------------------------------------
def test_ates_kivilcim_fizigi():
    """'ateş yanında koşan at' → kıvılcım ve kor izi var (ERR-FOX-02)."""
    tr = " ateş yanında koşan at "
    fizik = _fizik_zenginlestir(tr, "hayvan", "horse")
    assert fizik, "Ateş + koşma için fizik eki boş döndü"
    assert any(kw in fizik.lower() for kw in ["ember", "spark", "shimmer", "heat"]), (
        f"Fizik metni kıvılcım/kor içermiyor: {fizik!r}"
    )


# ---------------------------------------------------------------------------
# TEST 6: Atlama fiili koruması — "leaping" üretmeli, "walking" değil
# ---------------------------------------------------------------------------
def test_atlama_leaping_degil_walking():
    """'atlıyor' → 'leaping' çevirisi, 'walking' değil (ERR-FOX-03)."""
    tr = " atlıyor "
    bozuk_ceviri = "The person is walking and jumping near the cliff."
    duzeltilmis = _hareket_fiili_koru(tr, bozuk_ceviri)
    assert "leaping" in duzeltilmis.lower(), (
        f"'leaping' bulunamadı: {duzeltilmis!r}"
    )


# ---------------------------------------------------------------------------
# TEST 7: Negatif prompt zehirlenmesi olmadığını kontrol
# ---------------------------------------------------------------------------
def test_kar_tanesi_negatife_girmiyor():
    """'kar tanesi' güzel bir görsel detay — negatif prompt'a GİRMEMELİ (Kara Liste #9)."""
    prompt_tr = "Kar taneleri yavaşça yağarken orman sessizliği"
    sonuc = kural_gelistir(prompt_tr)

    negatif_tur = sonuc.get("negatif_turu", "gercekci")
    kut = kutuphane()
    negatif_metin = kut["negatifler"].get(negatif_tur, "").lower()
    negatif_ek = sonuc.get("negatif_ek", "").lower()
    tam_negatif = negatif_metin + " " + negatif_ek

    # "snowflake" veya "kar tanesi" gibi güzel görsel unsurlar negatife girip girmediğini kontrol et
    assert "snowflake" not in tam_negatif, (
        f"'snowflake' negatif prompt'ta var: {tam_negatif!r}"
    )
    # "snow" kalitesiz bir unsur değil — negatif kütüphanenin standart içeriğinde olmamalı
    # (temel/gercekci/karakter negatif setlerinde "snow" yoktur)
    assert "snow" not in negatif_metin, (
        f"'snow' temel negatif sette var (negatif prompt zehirlenmesi): {negatif_metin!r}"
    )


# ---------------------------------------------------------------------------
# TEST 8: Duman/sis fizik şablonu
# ---------------------------------------------------------------------------
def test_duman_sis_fizigi():
    """Duman ortamında hareket → duman kıvrılma fizik metni (ERR-FOX-02 genişletme)."""
    tr = " duman içinde yürüyen adam "
    fizik = _fizik_zenginlestir(tr, "insan", "man")
    assert fizik, "Duman + yürüme için fizik eki boş döndü"
    assert any(kw in fizik.lower() for kw in ["smoke", "curl", "drift", "tendril"]), (
        f"Fizik metni duman içermiyor: {fizik!r}"
    )


# ---------------------------------------------------------------------------
# TEST 9: Kum/toz fizik şablonu
# ---------------------------------------------------------------------------
def test_kum_toz_fizigi():
    """Kum zemininde koşma → toz/kum serpme fizik metni (ERR-FOX-02 genişletme)."""
    tr = " kumda koşan çita "
    fizik = _fizik_zenginlestir(tr, "hayvan", "cheetah")
    assert fizik, "Kum + koşma için fizik eki boş döndü"
    assert any(kw in fizik.lower() for kw in ["dust", "sand", "spray", "footfall"]), (
        f"Fizik metni kum/toz içermiyor: {fizik!r}"
    )
