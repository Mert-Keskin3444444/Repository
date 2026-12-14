"""'|' ile ayrılmış sahneler ayrı klip olur.

Hata (Faz A, bug 2): "Sahne 1 manzara | Sahne 2 yakın çekim" tek prompt olarak, çizgi ve
"Sahne N" etiketleriyle birlikte her klibe aynen gidiyordu.
"""
import importlib
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNPOD = ROOT / "video" / "runpod"
sys.path.insert(0, str(ROOT))

from mert_engine.prompt.parser import (  # noqa: E402
    ayracli_sahneler, kiyafet_devamliligini_tasi, parse, sahne_basliklariyla_ayir, sahneleri_ayir,
)

IKI = "Sahne 1 manzara: karlı dağlar, gün doğumu | Sahne 2 yakın çekim: bir kartal süzülüyor"


def test_iki_sahne_ayrilir_etiketler_atilir():
    p = parse(IKI)
    assert [(b, s) for b, s, _ in p.scenes] == [(0.0, 1.0), (1.0, 2.0)]
    assert "karlı dağlar" in p.scenes[0][2] and "kartal" not in p.scenes[0][2]
    assert "kartal" in p.scenes[1][2] and "dağlar" not in p.scenes[1][2]
    for _, _, t in p.scenes:
        assert "|" not in t and not t.lower().startswith("sahne")
    assert "|" not in p.visual_prompt


def test_sahnedeki_konusma_gorselden_cikar_speech_olur():
    p = parse('Sahne 1: sahilde yürüyen kadın | Sahne 2: kadın "Merhaba" diyor | Sahne 3: deniz')
    assert len(p.scenes) == 3
    assert p.speech_text == "Merhaba"
    assert "Merhaba" not in p.scenes[1][2] and "diyor" not in p.scenes[1][2]


@pytest.mark.parametrize("metin", ["bir kedi kanepede uyuyor", "a | b", "kedi |", "| köpek"])
def test_tek_sahne_ya_da_anlamsiz_parca_bolunmez(metin):
    assert parse(metin).scenes == []
    assert ayracli_sahneler(metin) == []


def test_zamanli_sahneler_oncelikli():
    metin = "0-3 sn: bulut | sis\n3-6 sn: şimşek"
    assert [(b, s) for b, s, _ in sahneleri_ayir(metin)] == [(0.0, 3.0), (3.0, 6.0)]


def test_bolumlu_prompttaki_ayracli_sahne_akisi():
    p = parse("SAHNE AKIŞI: orman | şelale\nKAMERA: yavaş dolly")
    assert [t for _, _, t in p.scenes] == ["orman", "şelale"]


@pytest.fixture
def sm(monkeypatch):
    pytest.importorskip("fastapi")
    pytest.importorskip("torch")
    monkeypatch.syspath_prepend(str(RUNPOD))
    monkeypatch.syspath_prepend(str(ROOT))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui"):
        sys.modules.pop(m, None)
    return importlib.import_module("server_main")


def test_kiyafet_devamliligi_sonraki_sahnelere_tasinir():
    """Faz H M3 (Mert): 1. sahnede geçen kıyafet/ayakkabı, kendi tarifi olmayan sonraki sahnelere taşınır
    (bulgu: sahne 1 siyah spor ayakkabı + kargo pantolon, sahne 2 aniden kahverengi bot + kot)."""
    metin = ("Sahne 1: siyah spor ayakkabı ve kargo pantolon giyen adam parkta yürüyor | "
             "Sahne 2: adam koşuyor | Sahne 3: aynı adam bankta oturuyor")
    p = parse(metin)
    assert len(p.scenes) == 3
    assert "siyah spor ayakkabı" in p.scenes[0][2]
    for _, _, t in p.scenes[1:]:
        assert "siyah spor ayakkabı" in t and "kargo pantolon" in t


def test_kiyafet_devamliligi_kendi_tarifi_olan_sahneye_dokunmaz():
    metin = "Sahne 1: siyah ayakkabılı adam yürüyor | Sahne 2: adam artık kahverengi bot giyiyor"
    sahneler = sahneleri_ayir(metin)
    assert "siyah ayakkabı" in sahneler[0][2]
    assert "kahverengi bot" in sahneler[1][2] and "siyah ayakkabı" not in sahneler[1][2]


def test_kiyafet_devamliligi_cok_kisili_sahnede_kilitlenmez():
    metin = "Sahne 1: siyah ayakkabılı iki kişi yürüyor | Sahne 2: ikisi koşuyor"
    sahneler = sahneleri_ayir(metin)
    assert "siyah ayakkabı" not in sahneler[1][2]


def test_kiyafet_devamliligini_tasi_tek_sahnede_dokunmaz():
    assert kiyafet_devamliligini_tasi([(0.0, 1.0, "tek sahne")]) == [(0.0, 1.0, "tek sahne")]


def test_kiyafet_turkce_yanlis_pozitif_olmaz():
    """KK incelemesi (#290): kısa kökler (hat/cap/bag/bot/kot/mont/kaban/kemer) gerçek Türkçe/İngilizce
    kelimelerle yanlış eşleşmesin — SFX anahtar kelime çakışmasıyla aynı hata sınıfı."""
    for cumle in ("tren hattı boyunca yürüyen adam", "arabanın bagajını açan adam",
                  "capture the moment", "video montajı yapan editör",
                  "botanik bahçesinde yürüyen kadın", "kota aşan kullanıcı",
                  "kemerde tatil yapan aile", "kabanada oturan çocuk"):
        assert kiyafet_devamliligini_tasi([(0.0, 1.0, cumle), (1.0, 2.0, "ikinci sahne")])[1][2] == "ikinci sahne"


def test_yuz_devamliligi_sonraki_sahnelere_tasinir():
    """Faz I Madde 3 genişlemesi: kıyafet gibi yüz/saç/göz tarifi de taşınır."""
    metin = "Sahne 1: sarışın, mavi gözlü kadın kahve içiyor | Sahne 2: kadın artık sokakta yürüyor"
    sahneler = sahneleri_ayir(metin)
    assert "sarışın" in sahneler[0][2] and "mavi gözlü" in sahneler[0][2]
    assert "hâlâ" in sahneler[1][2] and "sarışın" in sahneler[1][2] and "mavi gözlü" in sahneler[1][2]


def test_yuz_devamliligi_hayvan_turu_adiyla_yanlis_tetiklenmez():
    """'bald eagle'/'bearded dragon'/'bıyıklı balina' tür adları insan yüz tarifi sayılmaz."""
    for cumle in ("bald eagle flying over the canyon", "a bearded dragon lizard on a rock",
                  "bıyıklı balina okyanusta yüzüyor"):
        assert kiyafet_devamliligini_tasi([(0.0, 1.0, cumle), (1.0, 2.0, "ikinci sahne")])[1][2] == "ikinci sahne"


def test_sahne_basligi_etiketi_ayiklanir_ve_gorselden_cikar():
    metin = ("[BASLIK: SABAH 08:00] bir adam kahve içerken pencereden dışarı bakıyor | "
             "[BASLIK: ÖĞLE 12:00] aynı adam parkta yürüyor")
    sahneler, basliklar = sahne_basliklariyla_ayir(metin)
    assert basliklar == ["SABAH 08:00", "ÖĞLE 12:00"]
    assert "BASLIK" not in sahneler[0][2] and "[" not in sahneler[0][2]
    assert "BASLIK" not in sahneler[1][2] and "[" not in sahneler[1][2]


def test_sahne_basligi_etiketi_olmayinca_none_doner():
    sahneler, basliklar = sahne_basliklariyla_ayir(IKI)
    assert basliklar == [None, None]
    assert len(sahneler) == 2


def test_10_sn_iki_sahne_iki_klip_her_klip_kendi_sahnesi(sm):
    if not sm._PROMPT_PARSER_OK:
        pytest.skip("mert_engine yok")
    req = sm.GenerateRequest(prompt=IKI, duration=10, enhance=False)
    sm._validate_generate_request(req)
    assert len(req.scenes) == 2
    spc = sm.config.MAX_FRAMES / sm.config.SRC_FPS
    n_clips = -(-10 // spc)
    m = sm._klip_promptlari(req, req.prompt, int(n_clips), spc, False, "test")
    assert len(m) == 2
    assert "dağlar" in m[0] and "kartal" not in m[0]
    assert "kartal" in m[1] and "dağlar" not in m[1]


def test_sahne_basligi_etiketi_req_baslik_alanini_otomatik_doldurur(sm):
    """Faz I Madde 3: prompt içi [BASLIK: ...] etiketi, kullanıcı kendi baslik alanını
    vermediyse req.baslik'i otomatik doldurur (hd60/shorts şu an tek global başlık uyguluyor)."""
    if not sm._PROMPT_PARSER_OK:
        pytest.skip("mert_engine yok")
    metin = "[BASLIK: SABAH 08:00] bir adam kahve içiyor | aynı adam yürüyor"
    req = sm.GenerateRequest(prompt=metin, duration=10, enhance=False)
    sm._validate_generate_request(req)
    assert req.baslik == "SABAH 08:00"
    assert "BASLIK" not in (req.prompt or "")


def test_sahne_basligi_kullanicinin_kendi_baslik_alanini_ezmez(sm):
    if not sm._PROMPT_PARSER_OK:
        pytest.skip("mert_engine yok")
    metin = "[BASLIK: SABAH 08:00] bir adam kahve içiyor | aynı adam yürüyor"
    req = sm.GenerateRequest(prompt=metin, duration=10, enhance=False, baslik="KENDİ BAŞLIĞIM")
    sm._validate_generate_request(req)
    assert req.baslik == "KENDİ BAŞLIĞIM"


def test_cizgili_kiyafet_gercekcilik_cipasi_tum_sahnelere_eklenir():
    """Faz J Madde 3 (Mert, Keko Shorts): 'sade siyah 3 çizgili eşofman' sahne 2'de zebra/hapishane
    desenine kayıyordu. Desen geçen her sahneye (kendi tarifi ya da taşınmış) kısa bir gerçekçilik
    çıpası eklenir."""
    metin = ("Sahne 1: sade siyah 3 çizgili eşofman giyen genç adam yürüyor | "
             "Sahne 2: adam koşuyor | Sahne 3: aynı adam oturuyor")
    sahneler = sahneleri_ayir(metin)
    for _, _, t in sahneler:
        assert "gerçekçi kumaş dokusu" in t and "hayvan deseni değil" in t
        assert "kumaş kıvrımını doğal takip ediyor" in t
        # Faz K Madde 1: çizgi gövdenin tamamına yayılıp zebra/hakem forması olmasın
        assert "zero zebra/referee stripes" in t
    assert "eşofman" in sahneler[0][2]
    assert "hâlâ siyah 3 çizgili eşofman giyiyor" in sahneler[1][2]


def test_desensiz_kiyafette_cizgili_cipasi_eklenmez():
    metin = "Sahne 1: siyah ayakkabılı adam yürüyor | Sahne 2: adam koşuyor"
    sahneler = sahneleri_ayir(metin)
    for _, _, t in sahneler:
        assert "gerçekçi kumaş dokusu" not in t
