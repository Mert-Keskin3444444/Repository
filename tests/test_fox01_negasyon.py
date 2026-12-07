"""ERR-FOX-01 regresyon testleri: ses negasyonu sınıfı

Tekil (?<!başka ) lookbehind yaması silindi; bağlamsal _sessiz_mi() ile
tüm istisna yapıları kapatıldı. Bu testler regresyona karşı korur.
"""
import pytest

from mert_engine.prompt.parser import _sessiz_mi, ses_yasaklari


# ─── _sessiz_mi() birim testleri ─────────────────────────────────────────────

def test_hic_ses_olmasin_sessiz():
    """'hiç ses olmasın' → sessiz=True"""
    assert _sessiz_mi("hiç ses olmasın") is True


def test_baska_ses_olmasin_sessiz_degil():
    """'kar sesi dışında başka ses olmasın' → sessiz=False"""
    assert _sessiz_mi("kar sesi dışında başka ses olmasın") is False


def test_baska_bir_ses_olmasin_sessiz_degil():
    """'kar sesi hariç başka bir ses olmasın' → sessiz=False"""
    assert _sessiz_mi("kar sesi hariç başka bir ses olmasın") is False


def test_diger_ses_olmasin_sessiz_degil():
    """'rüzgar sesi dışında diğer ses olmasın' → sessiz=False"""
    assert _sessiz_mi("rüzgar sesi dışında diğer ses olmasın") is False


def test_tilki_promptu_sessiz_degil():
    """Orijinal tilki promptu: 'kar sesi dışında başka ses olmasın — kuş sesi, ateş sesi yok' → sessiz=False"""
    prompt = (
        "Kar yağan bir ormanda, kırmızı tilki kamerada yavaşça koşuyor, "
        "kar sesi dışında başka ses olmasın — kuş sesi, ateş sesi yok."
    )
    assert _sessiz_mi(prompt) is False


def test_ek_ses_olmasin_sessiz_degil():
    """'müzik veya ek ses olmasın' → sessiz=False"""
    assert _sessiz_mi("müzik veya ek ses olmasın") is False


def test_tek_ses_olmasin_sessiz():
    """'lütfen ses olmasın' (önünde istisna yok) → sessiz=True"""
    assert _sessiz_mi("lütfen ses olmasın") is True


def test_ses_istemiyorum_sessiz():
    """'hiç ses istemiyorum' → sessiz=True"""
    assert _sessiz_mi("hiç ses istemiyorum") is True


# ─── ses_yasaklari() entegrasyon testleri ────────────────────────────────────

def test_ses_yasaklari_hic_ses_olmasin():
    """ses_yasaklari: 'hiç ses olmasın' sessiz=True döndürür"""
    _yasak, sessiz = ses_yasaklari("hiç ses olmasın", [])
    assert sessiz is True


def test_ses_yasaklari_tilki_sessiz_degil():
    """ses_yasaklari: tilki promptu sessiz=False döndürür"""
    prompt = (
        "Kar yağan bir ormanda, kırmızı tilki kamerada yavaşça koşuyor, "
        "kar sesi dışında başka ses olmasın — kuş sesi, ateş sesi yok."
    )
    _yasak, sessiz = ses_yasaklari(prompt, ["snow_wind"])
    assert sessiz is False
