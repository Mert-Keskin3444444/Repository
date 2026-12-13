"""Konuşma metni de ses efekti de yoksa video tamamen sessiz gitmez: otomatik ortam sesi + açık uyarı. GPU'suz."""
import os
import sys
from pathlib import Path

import pytest

pytest.importorskip("torch")
pytest.importorskip("fastapi")

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"


@pytest.fixture
def sm(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui", "qc_kapisi"):
        sys.modules.pop(m, None)
    import server_main
    monkeypatch.delenv("OTO_ORTAM_SESI", raising=False)
    monkeypatch.setattr(server_main, "_PROMPT_PARSER_OK", False)  # ayrıştırıcıdan bağımsız sına
    return server_main


def _req(sm, **kw):
    r = sm.GenerateRequest(prompt="karlı ormanda koşan bir tilki, rüzgar", duration=10, **kw)
    sm._validate_generate_request(r)
    return r


def test_metin_ve_efekt_yoksa_ortam_sesi_eklenir(sm):
    r = _req(sm)
    assert r._oto_ortam is True
    assert r.sfx_events == [{"sfx": "karlı ormanda koşan bir tilki, rüzgar", "mod": "ortam", "hafif": False,
                             "pencere": None, "kesim": False, "mekan": sm._mekan(r.prompt), "yasak": [],
                             "oto": True, "etiket": ["wind", "forest_ambience"]}]
    assert sm._ses_bekleniyor(r)  # QC artık ses kanalı bekler: sessiz çıktı yakalanır


def test_konusma_varsa_da_tam_sure_yatak_eklenir_uyarisiz(sm):
    """FAZ C: TTS 3.7 sn'de bitip 10 sn videonun kalanı sessiz kalıyordu: konuşmada da ortam yatağı eklenir."""
    r = _req(sm, speech="Merhaba")
    assert r._oto_ortam is False                         # 'konuşma yok' uyarısı verilmez
    assert len(r.sfx_events) == 1 and r.sfx_events[0]["mod"] == "ortam"
    assert r.sfx_events[0]["sfx"] == "karlı ormanda koşan bir tilki, rüzgar"


def test_yalniz_an_efekti_varsa_yatak_eklenir(sm, monkeypatch):
    # ayrıştırıcının bulduğu tek seferlik efekt (istemci göndermedi): aralar sessiz kalmasın
    def sahte_dogrula(req):
        req.sfx_events = [{"sfx": "thunder", "mod": "an", "hafif": False, "pencere": None, "kesim": False,
                           "mekan": None, "yasak": []}]
    monkeypatch.setattr(sm, "_sahne_ve_sfx_dogrula", sahte_dogrula)
    r = _req(sm)
    assert [e["mod"] for e in r.sfx_events] == ["an", "ortam"] and r._oto_ortam is False


def test_ortam_efekti_zaten_varsa_ikinci_yatak_eklenmez(sm, monkeypatch):
    def sahte_dogrula(req):
        req.sfx_events = [{"sfx": "rain", "mod": "ortam", "hafif": False, "pencere": None, "kesim": False,
                           "mekan": None, "yasak": []}]
    monkeypatch.setattr(sm, "_sahne_ve_sfx_dogrula", sahte_dogrula)
    r = _req(sm, speech="Merhaba")
    assert [e["sfx"] for e in r.sfx_events] == ["rain"]


def test_ic_mekan_yatagi_mekan_izi_tasir(sm):
    r = sm.GenerateRequest(prompt="stüdyoda dans eden kadın", duration=5, speech="Merhaba")
    sm._validate_generate_request(r)
    assert r.sfx_events[-1]["mekan"] in ("ic", None)    # ayrıştırıcı varsa 'ic' (dış ortam sesi yasaklanır)


def test_mekan_izi(sm):
    if sm._mekan("ormanda") is None:
        pytest.skip("mert_engine ayrıştırıcısı yok")
    assert sm._mekan("stüdyoda dans eden kadın") == "ic"
    assert sm._mekan("karlı ormanda koşan bir tilki") == "dis"


def test_istemci_efekt_verdiyse_dokunulmaz(sm):
    r = _req(sm, sfx_events=[{"sfx": "kuş cıvıltısı", "mod": "an"}])
    assert r._oto_ortam is False and r.sfx_events[0]["sfx"] == "kuş cıvıltısı"


def test_bos_efekt_listesi_bilincli_sessizlik(sm):
    r = _req(sm, sfx_events=[])
    assert r._oto_ortam is False and not r.sfx_events


def test_ortamdan_kapatilir(sm, monkeypatch):
    monkeypatch.setenv("OTO_ORTAM_SESI", "0")
    r = _req(sm)
    assert r._oto_ortam is False and not r.sfx_events


def test_istemci_ic_alani_gonderemez(sm):
    """_oto_ortam iç durum: istek gövdesinden ayarlanamaz."""
    r = sm.GenerateRequest.model_validate({"prompt": "x", "speech": "merhaba"})
    sm._validate_generate_request(r)
    assert r._oto_ortam is False
    assert "_oto_ortam" not in sm.GenerateRequest.model_fields


def test_uzun_prompt_80_karaktere_kirpilir(sm):
    r = sm.GenerateRequest(prompt="a " * 100, duration=5)
    sm._validate_generate_request(r)
    assert len(r.sfx_events[0]["sfx"]) <= 80


def test_ortam_tarifine_konusma_metni_girmez(sm):
    """FAZ D Madde 1: TTS metni ses modeline girerse anlamsız konuşma üretir."""
    assert sm._ortam_tarifi('parkta yürüyen kadın "merhaba dostlar" diyor') == "parkta yürüyen kadın diyor"
    assert sm._ortam_tarifi("sahilde koşan adam merhaba dostlar nasılsınız", "Merhaba dostlar nasılsınız") \
        == "sahilde koşan adam"
    r = _req(sm, speech="Bugün hava çok güzel")
    assert "güzel" not in r.sfx_events[-1]["sfx"]


def test_turkce_ses_tarifi_ingilizceye_cevrilir(sm, monkeypatch):
    """MMAudio/CLAP İngilizce: Türkçe tarif CLAP'ta 0.0998 aldı (Faz C). Kanonik/İngilizce tarif dokunulmaz."""
    if not sm._GELISTIR_OK:
        pytest.skip("prompt_gelistir yok")
    cagri = []
    monkeypatch.setattr(sm, "_cevir", lambda m: (cagri.append(m) or "a man walking in the city center", "sahte"))
    olaylar = [{"sfx": "şehir merkezinde yürüyen bir adam", "mod": "ortam", "mekan": "dis"},
               {"sfx": "forest_ambience", "mod": "ortam"}, {"sfx": "thunder", "mod": "an"},
               {"sfx": "rain on a tin roof", "mod": "ortam"}]
    s = sm._ses_tarifleri_ingilizce(olaylar)
    assert [o["sfx"] for o in s] == ["a man walking in the city center", "forest_ambience", "thunder",
                                     "rain on a tin roof"]
    assert s[0]["mekan"] == "dis" and cagri == ["şehir merkezinde yürüyen bir adam"]
    assert olaylar[0]["sfx"] == "şehir merkezinde yürüyen bir adam"      # girdi değişmez

    monkeypatch.setattr(sm, "_cevir", lambda m: (_ for _ in ()).throw(RuntimeError("model yok")))
    assert sm._ses_tarifleri_ingilizce(olaylar[:1])[0]["sfx"] == "şehir merkezinde yürüyen bir adam"


# --- Faz E PR-A: sahne bazlı ayrı ortam sesi -------------------------------------------------
def test_cok_sahnede_sahne_basina_ortam_olayi(sm):
    r = _req(sm, scenes=[[0, 5, "ormanda yürüyen adam, yaprak hışırtısı"], [5, 10, "sahilde kırılan dalgalar"]])
    ortam = [e for e in r.sfx_events if e["mod"] == "ortam"]
    assert [(e["sfx"], e["pencere"], e["sahne"]) for e in ortam] == [
        ("ormanda yürüyen adam, yaprak hışırtısı", [0.0, 5.0], 0), ("sahilde kırılan dalgalar", [5.0, 10.0], 1)]


def test_tek_sahnede_tek_tam_sure_yatak(sm):
    r = _req(sm, scenes=[[0, 10, "ormanda yürüyen adam"]])
    assert len(r.sfx_events) == 1 and r.sfx_events[0]["pencere"] is None and "sahne" not in r.sfx_events[0]


def test_sahne_ortamlari_klip_sinirina_hizalanir(sm):
    olaylar = sm._sahne_ortamlari([[0, 3, "orman"], [3, 10, "sahil dalgaları"]], None)
    # 2 klip x 5 sn: 0-3 sn sahne klip 0'ın %60'ı, 3-10 sn sahne klip 0'ın %40'ı + klip 1
    esli = sm._sfx_pencerelerini_klibe_esle(olaylar, [[0, 3, "orman"], [3, 10, "sahil dalgaları"]], 2, 5.0)
    assert [(e["sfx"], e["pencere"], e["sahne"]) for e in esli] == [
        ("orman, sahil dalgaları", [0.0, 5.0], 0), ("sahil dalgaları", [5.0, 10.0], 1)]


def test_tek_klipte_sahne_ortamlari_tek_yataga_doner(sm):
    sahneler = [[0, 2.5, "orman"], [2.5, 5, "sahil"]]
    esli = sm._sfx_pencerelerini_klibe_esle(sm._sahne_ortamlari(sahneler, None), sahneler, 1, 5.0)
    assert len(esli) == 1 and esli[0]["pencere"] is None and "sahne" not in esli[0]
    assert esli[0]["sfx"] == "orman, sahil"


def test_sahne_tarifinden_konusma_cikar(sm):
    olaylar = sm._sahne_ortamlari([[0, 5, 'adam "Merhaba dostlar" diyor, şehir'], [5, 10, "gece yağmur"]],
                                  "Merhaba dostlar")
    assert "Merhaba" not in olaylar[0]["sfx"] and olaylar[1]["sfx"] == "gece yağmur"


def test_oto_ortam_olaylari_isaretli(sm):
    r = _req(sm, scenes=[[0, 5, "batan güneş"], [5, 10, "sahilde dalgalar"]])
    assert all(e.get("oto") is True for e in r.sfx_events)
    esli = sm._sfx_pencerelerini_klibe_esle(r.sfx_events, r.scenes, 2, 5.0)
    assert all(e.get("oto") is True for e in esli)


# --- Faz F: erken dönüş hatası + ses etiketi taşınması (#271) ----------------------------------
def test_sahne_yataklari_tek_ortam_olayina_ezilmez(sm, monkeypatch):
    """HATA: ayrıştırıcı tek bir sahneden ortam olayı bulduğunda (2. sahnedeki "dalgalar")
    _oto_ortam_sesi erken dönüyordu: sahne bazlı yataklar hiç kurulmuyor, tüm videoya o tek yatak
    gidiyordu, yani park sahnesi de dalga sesi alıyordu."""
    def sahte_dogrula(req):
        req.sfx_events = [{"sfx": "ocean_waves", "mod": "ortam", "hafif": False, "pencere": None,
                           "kesim": False, "mekan": None, "yasak": []}]
    monkeypatch.setattr(sm, "_sahne_ve_sfx_dogrula", sahte_dogrula)
    r = sm.GenerateRequest(prompt="parkta yürüyen adam | sahilde dalgalar", duration=10,
                           scenes=[[0, 5, "parkta yürüyen adam"], [5, 10, "sahilde dalgalar"]])
    sm._validate_generate_request(r)
    ortam = [e for e in r.sfx_events if e["mod"] == "ortam"]
    assert [(e["sfx"], e["pencere"]) for e in ortam] == [
        ("parkta yürüyen adam", [0.0, 5.0]), ("sahilde dalgalar", [5.0, 10.0])]
    park = ortam[0]
    assert "dalga" not in park["sfx"] and "ocean_waves" not in (park.get("etiket") or [])
    assert park["etiket"] == ["footsteps"] and "ocean_waves" in ortam[1]["etiket"]


def test_sahne_ortam_olaylari_ses_etiketi_tasir(sm):
    r = _req(sm, scenes=[[0, 5, "parkta yürüyen adam"], [5, 10, "batan güneş"]])
    esli = sm._sfx_pencerelerini_klibe_esle(r.sfx_events, r.scenes, 2, 5.0)
    assert [e.get("etiket") for e in esli] == [["footsteps"], []]   # görsel cümleden etiket çıkmaz


def test_etiket_turetilemezse_sessiz_kalinmaz(sm, monkeypatch, capsys):
    """KK engelleyicisi (#278): ayrıştırıcı patlarsa etiket boş döner, CLAP gerekli listesi boşalır ve
    kapı her şeyi onaylar. Sessizce yutulmaz: log + SFX_UYARI= + istek üzerinde uyarı."""
    import mert_engine.prompt.parser as P
    def patla(metin):
        raise RuntimeError("ayrıştırıcı çöktü")
    monkeypatch.setattr(P, "ses_etiketleri", patla)
    req = sm.GenerateRequest(prompt="parkta yürüyen adam", duration=5)
    assert sm._ses_etiketleri("parkta yürüyen adam", req) == []
    kayit = capsys.readouterr().out
    assert "SFX_UYARI=" in kayit and "ses etiketleri türetilemedi" in kayit
    assert "RuntimeError" in req._etiket_uyarisi
    assert "CLAP gerekli listesi boş kalacak" in req._etiket_uyarisi


def test_esanli_istekler_etiket_uyarisini_paylasmiyor(sm, monkeypatch):
    """H4 engelleyicisi (#278): ETIKET_UYARISI modül global'iydi, eşzamanlı isteklerde B'nin
    validate()'i A'nın henüz okunmamış uyarısını ezebiliyordu. Şimdi uyarı istek başına
    (req._etiket_uyarisi PrivateAttr): iki ayrı req birbirinin uyarısını görmez."""
    import mert_engine.prompt.parser as P

    cagri_sayisi = [0]
    def bazen_patla(metin):
        cagri_sayisi[0] += 1
        if cagri_sayisi[0] <= 1:
            raise RuntimeError("ilk istek patladı")
        return ["footsteps"]
    monkeypatch.setattr(P, "ses_etiketleri", bazen_patla)

    req_a = sm.GenerateRequest(prompt="parkta yürüyen adam", duration=5)
    req_b = sm.GenerateRequest(prompt="sahilde koşan kadın", duration=5)

    sm._ses_etiketleri("parkta yürüyen adam", req_a)
    sm._ses_etiketleri("sahilde koşan kadın", req_b)

    assert req_a._etiket_uyarisi is not None, "A'nın uyarısı kaybolmamalı"
    assert "RuntimeError" in req_a._etiket_uyarisi
    assert req_b._etiket_uyarisi is None, "B hatasız; A'nın uyarısını taşımamalı"


def test_sahne_metni_promptta_birebir_yoksa_sahne_yataklari_kazanir(sm, monkeypatch):
    """Y2 (#278): prompt çift boşluk ya da tırnaklı konuşma taşıdığında sahne metni promptta birebir
    bulunmuyordu; eski kodda sahne yatakları hiç kurulmuyor, tek yatak tüm videoya yayılıyordu."""
    def sahte_dogrula(req):
        req.sfx_events = [{"sfx": "ocean_waves", "mod": "ortam", "hafif": False, "pencere": None,
                           "kesim": False, "mekan": None, "yasak": []}]
    monkeypatch.setattr(sm, "_sahne_ve_sfx_dogrula", sahte_dogrula)
    r = sm.GenerateRequest(prompt='parkta yürüyen adam "Merhaba dostlar" diyor | sahilde dalgalar', duration=10,
                           scenes=[[0, 5, "parkta yürüyen adam diyor"], [5, 10, "sahilde  dalgalar"]])
    sm._validate_generate_request(r)
    ortam = [e for e in r.sfx_events if e["mod"] == "ortam"]
    assert [e["pencere"] for e in ortam] == [[0.0, 5.0], [5.0, 10.0]]
    assert "ocean_waves" not in (ortam[0].get("etiket") or [])


def test_cift_bosluklu_sahne_metni_eslesir(sm, monkeypatch):
    def sahte_dogrula(req):
        req.sfx_events = [{"sfx": "wind", "mod": "ortam", "hafif": False, "pencere": None,
                           "kesim": False, "mekan": None, "yasak": []}]
    monkeypatch.setattr(sm, "_sahne_ve_sfx_dogrula", sahte_dogrula)
    # "SES" bölümünde açıkça istenen rüzgâr: sahne metinleri (boşluk normalize edilerek) eşleşir,
    # rüzgâr sahne dışından geldiği için tüm süreye serilir ve sahne yatakları eklenmez
    r = sm.GenerateRequest(prompt="ormanda  yürüyen adam | dağ manzarası. SES: kısık rüzgâr sesi", duration=10,
                           scenes=[[0, 5, "ormanda yürüyen adam"], [5, 10, "dağ manzarası"]])
    sm._validate_generate_request(r)
    assert [e["sfx"] for e in r.sfx_events] == ["wind"] and r.sfx_events[0]["pencere"] is None


# --- Faz F: MMAudio koşullandırma kaynağı büyütme öncesinden ------------------------------------
def test_sfx_kaynagi_buyutme_silmesine_dayanir(sm, tmp_path):
    """workers._hd60_worker büyütme biter bitmez girdiyi siliyor (workers.py:893): sabit bağlantı
    olmadan koşullandırma kaynağı SFX çağrıldığı anda diskte olmuyordu."""
    v = tmp_path / "wan.mp4"
    v.write_bytes(b"x" * 64)
    kaynak = sm._sfx_kaynagi_sakla(str(v))
    assert kaynak and kaynak.endswith("_sfxkaynak.mp4") and os.path.isfile(kaynak)
    os.remove(str(v))                                  # büyütme girdiyi sildi
    assert os.path.isfile(kaynak) and os.path.getsize(kaynak) == 64
    sm._sfx_kaynagini_birak(kaynak)
    assert not os.path.exists(kaynak)


def test_sfx_kaynagi_saklanamazsa_uyarir(sm, tmp_path, monkeypatch, capsys):
    """Şart 3: sessizce büyütülmüş videoya düşme yok."""
    v = tmp_path / "wan.mp4"
    v.write_bytes(b"x" * 8)
    def patla(*a, **k):
        raise OSError("cross-device link")
    monkeypatch.setattr(sm.os, "link", patla)
    monkeypatch.setattr(sm.shutil, "copy2", patla)
    req = sm.GenerateRequest(prompt="x")
    assert sm._sfx_kaynagi_sakla(str(v), req) is None
    kayit = capsys.readouterr().out
    assert "SFX_UYARI=" in kayit and "koşullandırma kaynağı saklanamadı" in kayit
    assert req._etiket_uyarisi                         # iş uyarısına da taşınır


def test_sfx_kaynagi_yoksa_none(sm, tmp_path):
    assert sm._sfx_kaynagi_sakla(str(tmp_path / "yok.mp4")) is None
    sm._sfx_kaynagini_birak(None)                      # hata vermemeli


def test_mekan_belirlenemezse_sessiz_kalinmaz(sm, monkeypatch, capsys):
    import mert_engine.prompt.parser as P
    def patla(metin):
        raise RuntimeError("mekân çöktü")
    monkeypatch.setattr(P, "mekan_bul", patla)
    req = sm.GenerateRequest(prompt="x")
    assert sm._mekan("stüdyoda dans eden kadın", req) is None
    kayit = capsys.readouterr().out
    assert "SFX_UYARI=" in kayit and "mekân izi belirlenemedi" in kayit
    assert req._etiket_uyarisi
