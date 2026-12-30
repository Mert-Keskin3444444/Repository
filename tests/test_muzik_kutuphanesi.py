"""Fon müziği: CC0 katalog kapısı, tür çözme, süreye uydurma, 3 katmanlı miks (ducking/fade/seviye), API. GPU'suz."""
import importlib.util
import json
import pathlib
import subprocess
import sys

import numpy as np
import pytest

RUNPOD = pathlib.Path(__file__).resolve().parent.parent / "video" / "runpod"
sys.path.insert(0, str(RUNPOD))
import muzik_kutuphanesi as MK  # noqa: E402

SR = 48000


@pytest.fixture(scope="module")
def sm():
    spec = importlib.util.spec_from_file_location("sfx_miks", RUNPOD / "sfx_miks.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _flac(yol, sure=20.0, f=330):
    yol.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=f={f}:d={sure}", "-ar", "48000",
                    "-ac", "1", "-c:a", "flac", str(yol)], check=True)


def _kayit(dosya, tur="sakin_ambiyans", lisans="CC0-1.0", kaynak_url="https://archive.org/details/x",
           id_="archive:x:1", sure=20.0):
    return {"dosya": dosya, "tur": tur, "lisans": lisans, "kaynak_url": kaynak_url, "id": id_, "sure": sure}


def _kutuphane(tmp_path, kayitlar, dosyalar):
    for d in dosyalar:
        _flac(tmp_path / d)
    (tmp_path / "katalog.json").write_text(json.dumps(kayitlar))
    return str(tmp_path)


# ---------------------------------------------------------------- tür çözme

def test_deger_listesi_ve_gecerlilik():
    assert MK.DEGERLER == ("yok", "oto", "komik_neseli", "sinematik_epik", "gerilim_gizem", "sakin_ambiyans")
    assert MK.gecerli_deger(None) and MK.gecerli_deger("OTO") and MK.gecerli_deger("sinematik_epik")
    assert not MK.gecerli_deger("rock")


def test_tur_coz_yok_dogrudan_ve_oto():
    assert MK.tur_coz(None) is None and MK.tur_coz("yok") is None and MK.tur_coz("") is None
    assert MK.tur_coz("gerilim_gizem") == "gerilim_gizem"
    assert MK.tur_coz("oto", "epik bir savaş sahnesi, kahraman ordusu") == "sinematik_epik"
    assert MK.tur_coz("oto", "komik bir kedi, eğlenceli ve neşeli") == "komik_neseli"
    assert MK.tur_coz("oto", "karanlık bir malikanede gizem ve gerilim") == "gerilim_gizem"
    assert MK.tur_coz("oto", "sakin bir sahil, gün batımı") == "sakin_ambiyans"
    with pytest.raises(ValueError):
        MK.tur_coz("rock")


def test_oto_ipucu_yoksa_duygudan_yoksa_varsayilan():
    assert MK.tur_coz("oto", "bir masa", "korku") == "gerilim_gizem"
    assert MK.tur_coz("oto", "bir masa", "nötr") == MK.VARSAYILAN_TUR
    assert MK.tur_coz("oto", "komik ama epik", "korku") in ("komik_neseli", "sinematik_epik", "gerilim_gizem")


# ------------------------------------------------------------- katalog kapısı

def test_katalog_yalniz_cc0_belgeli_dosyali_uzun_kayit_alir(tmp_path):
    kayitlar = [
        _kayit("sakin_ambiyans/a.flac", id_="archive:a:1"),
        _kayit("sakin_ambiyans/pdm.flac", lisans="PDM-1.0", id_="archive:p:1"),
        _kayit("sakin_ambiyans/ccby.flac", lisans="CC-BY-4.0", id_="archive:c:1"),
        _kayit("sakin_ambiyans/kaynaksiz.flac", kaynak_url="", id_="archive:k:1"),
        _kayit("sakin_ambiyans/yok.flac", id_="archive:y:1"),
        _kayit("sakin_ambiyans/kisa.flac", sure=5.0, id_="archive:s:1"),
        _kayit("rock/r.flac", tur="rock", id_="archive:r:1"),
    ]
    dizin = _kutuphane(tmp_path, kayitlar, ["sakin_ambiyans/a.flac", "sakin_ambiyans/pdm.flac",
                                           "sakin_ambiyans/ccby.flac", "sakin_ambiyans/kaynaksiz.flac",
                                           "sakin_ambiyans/kisa.flac", "rock/r.flac"])
    katalog, uyarilar = MK.katalog_yukle(dizin)
    assert [k["dosya"] for k in katalog["sakin_ambiyans"]] == ["sakin_ambiyans/a.flac"]
    assert uyarilar and "2 lisans" in uyarilar[0] and "1 kaynak" in uyarilar[0] and "1 dosya" in uyarilar[0]


def test_katalog_yoksa_kodlu_hata(tmp_path):
    with pytest.raises(MK.MuzikHatasi) as e:
        MK.katalog_yukle(str(tmp_path))
    assert e.value.kod == "MUZ_KATALOG_YOK"


def test_sec_deterministik_ve_bos_tur_hata(tmp_path):
    dizin = _kutuphane(tmp_path, [_kayit("sakin_ambiyans/a.flac", id_="a"), _kayit("sakin_ambiyans/b.flac", id_="b")],
                       ["sakin_ambiyans/a.flac", "sakin_ambiyans/b.flac"])
    katalog, _ = MK.katalog_yukle(dizin)
    assert MK.sec(katalog, "sakin_ambiyans", 0)["dosya"] == MK.sec(katalog, "sakin_ambiyans", 0)["dosya"]
    assert {MK.sec(katalog, "sakin_ambiyans", t)["dosya"] for t in (0, 1)} == {"sakin_ambiyans/a.flac",
                                                                              "sakin_ambiyans/b.flac"}
    with pytest.raises(MK.MuzikHatasi) as e:
        MK.sec(katalog, "komik_neseli", 0)
    assert e.value.kod == "MUZ_TUR_BOS"


# ------------------------------------------------------------ süreye uydurma

def test_kisa_klip_donguyle_tam_sureye_uzar_ve_dikis_tiksiz():
    t = np.arange(SR * 8) / SR
    x = (0.4 * np.sin(2 * np.pi * 300 * t)).astype(np.float32)
    y = MK.sureye_uydur(x, 23.0)
    assert len(y) == 23 * SR
    # çapraz geçişli dikişlerde örnekten örneğe sıçrama sinüsün doğal adımından büyük olmamalı
    dogal = float(np.max(np.abs(np.diff(x))))
    assert float(np.max(np.abs(np.diff(y)))) < 2.0 * dogal
    assert float(np.max(np.abs(y))) < 0.85                  # eşit güç geçişi taşma yapmaz


def test_uzun_klip_kirpilir():
    x = np.random.default_rng(0).normal(0, 0.1, SR * 30).astype(np.float32)
    y = MK.sureye_uydur(x, 10.0, tohum=3)
    assert len(y) == 10 * SR
    assert not np.array_equal(MK.sureye_uydur(x, 10.0, tohum=3), MK.sureye_uydur(x, 10.0, tohum=4))


# ------------------------------------------------------------ kurguya uydurma
def _ritim(sure, vuruslar, son_sonme=0.0):
    """Zayıf uğultu üstünde verilen anlarda vuruş; son_sonme: sonda sönen süre (sn)."""
    rng = np.random.default_rng(1)
    x = rng.normal(0, 0.004, int(sure * SR)).astype(np.float32)
    darbe = (0.5 * rng.normal(0, 1, SR // 5) * np.exp(-np.arange(SR // 5) / (0.05 * SR))).astype(np.float32)
    for v in vuruslar:
        b = int(v * SR)
        x[b:b + len(darbe)] += darbe[:len(x) - b]
    if son_sonme:
        x[-int(son_sonme * SR):] *= np.linspace(1, 0, int(son_sonme * SR), dtype=np.float32) ** 6
    return x


def test_muzik_vurusla_girer_ve_kesmeler_vurusa_denk_gelir():
    # 0,75 sn'de bir vuruş; 5 sn arayla iki kesme yalnız bazı başlangıçlarda birlikte vuruşa düşer
    x = _ritim(42, [0.31 + 0.75 * i for i in range(55)] + [0.31 + 0.75 * i + 0.5 for i in range(20, 34)])
    y = MK.kurguya_uydur(x, 15.0, [5.0, 10.0])
    guc = MK.vuruslar(y)[0]
    assert len(y) == 15 * SR and np.array_equal(y, MK.kurguya_uydur(x, 15.0, [5.0, 10.0]))
    assert guc[:4].max() > 0.5 and all(guc[k - 4:k + 5].max() > 0.5 for k in (500, 1000))


@pytest.mark.parametrize("sure", [15.2, 45.2])
def test_basa_donen_videoda_muzik_kesilmeden_ve_vurusta_doner(sure):
    """45 sn'lik videoda 42 sn'lik parça önce kendi içinde döner. 0,75 sn'lik vuruş 15,2 ve 45,2 sn'ye tam sığmaz."""
    x = _ritim(42, [0.31 + 0.75 * i for i in range(20)] + [15.51 + 0.75 * i for i in range(35)])
    y = MK.kurguya_uydur(x, sure, [5.0, 10.0], dikis=0.45)
    assert len(y) == round(sure * SR)
    bas = next(i for i in np.flatnonzero(np.isclose(x, y[0], atol=1e-7)) if np.allclose(x[i:i + SR], y[:SR], atol=1e-6))
    assert np.allclose(y[-48:], x[bas - 48:bas], atol=2e-3) and not np.allclose(y[-SR // 2 - 48:-SR // 2], x[bas - SR // 2 - 48:bas - SR // 2], atol=2e-3)
    if sure < 20:
        guc = MK.vuruslar(np.concatenate([y, y]))[0]
        k = len(y) // (SR // 100)
        assert guc[k - 4:k + 5].max() > 0.5 and guc[k - 50:k - 10].max() < 0.1 * guc[k - 4:k + 5].max()         # dönüşte tek vuruş, çift değil


@pytest.mark.parametrize("kanal", [1, 2])
def test_sonen_kisa_klip_videonun_sonunda_susmaz(kanal):
    x = _ritim(20, [0.2 + 0.5 * i for i in range(39)], son_sonme=6)
    if kanal == 2:
        x = np.stack([x, x * 0.5], 1)
    y = MK.kurguya_uydur(x, 30.0, [5.0 * i for i in range(1, 6)], 1)
    assert y.shape == (30 * SR, *x.shape[1:])
    db = MK._yumusat(MK.vuruslar(y)[1], 100)
    assert db[50:-50].min() > np.median(db) - 8             # ne sonda ne dikişte boşluk
    if kanal == 2:
        assert np.allclose(y[:, 1], y[:, 0] * 0.5, atol=1e-6)


def test_depodaki_butun_muzikler_her_surede_dolu():
    sys.path.insert(0, str(RUNPOD.parent))
    import otonom_audio as oa
    for ruh, bilgi in oa.RUHLAR.items():
        for tohum in range(len(bilgi.muzik)):
            for sure in (15.8, 30.9):
                y, ad = oa.muzik_sec(ruh, sure, tohum, [5.0 * i for i in range(1, int(sure // 5))])
                db = MK._yumusat(MK.vuruslar(y)[1], 50)
                assert len(y) == round(sure * SR) and y.shape[1] == 2, ad
                assert db[-150:-25].mean() > np.median(db) - 8 and db[10:60].mean() > np.median(db) - 6, (ad, sure)


def _duyulan_db(x):
    guc = (np.abs(np.fft.rfft(x, axis=0)) ** 2).sum(1)
    return 10 * np.log10(guc[np.fft.rfftfreq(len(x), 1 / SR) >= 250].sum() / guc.sum())


def _telefonda_db(x):
    """Telefon tek ses çalar: iki kanalın toplamının 250 Hz üstü, parçanın bütününe göre."""
    guc = (np.abs(np.fft.rfft(x, axis=0)) ** 2).sum()
    return 10 * np.log10(2 * (np.abs(np.fft.rfft(x.mean(1))[np.fft.rfftfreq(len(x), 1 / SR) >= 250]) ** 2).sum() / guc)


def test_pesi_baskin_parca_telefonda_da_duyulur():
    sys.path.insert(0, str(RUNPOD.parent))
    import otonom_audio as oa
    t = np.arange(10 * SR) / SR
    pes, ezgi = np.sin(2 * np.pi * 70 * t), np.sin(2 * np.pi * 900 * t)
    x = np.stack([pes * .3 + ezgi * .03] * 2, 1).astype(np.float32)
    y = oa.duyulur(x)
    assert _duyulan_db(x) < -15 and abs(_duyulan_db(y) - oa.DUYULAN_DB) < 0.5 and y.shape == x.shape and y.dtype == np.float32
    assert abs(np.abs(y[SR:-SR, 0] @ ezgi[SR:-SR]) / np.abs(x[SR:-SR, 0] @ ezgi[SR:-SR]) - 1) < 0.02      # ezginin kendisi değişmez
    dengeli = np.stack([pes * .1 + ezgi * .1] * 2, 1).astype(np.float32)
    assert oa.duyulur(dengeli) is dengeli and not oa.duyulur(np.zeros((SR, 2), np.float32)).any()
    for ruh, bilgi in oa.RUHLAR.items():
        for tohum in range(len(bilgi.muzik)):
            for sure in (15.0, 30.0):
                z, ad = oa.muzik_sec(ruh, sure, tohum)
                assert _duyulan_db(z) > -9 and _telefonda_db(z) > -8, (ad, sure, _telefonda_db(z))


def test_iki_kanala_yayilmis_ezgi_telefonda_da_duyulur():
    """8j963kz3 (29 Aralık): ezgi iki kanala yayılmıştı, stereo ölçü yeterli diyordu; telefonun tek sesinde müzik rüzgârın altında kaldı."""
    sys.path.insert(0, str(RUNPOD.parent))
    import otonom_audio as oa
    t = np.arange(10 * SR) / SR
    s = lambda hz: np.sin(2 * np.pi * hz * t)
    pes, orta, yan = s(70), s(900) * .3, s(1300) * .42
    x = np.stack([pes * .8 + orta + yan, pes * .8 + orta - yan], 1).astype(np.float32)
    y = oa.duyulur(x)
    assert _duyulan_db(x) > oa.DUYULAN_DB and _telefonda_db(x) < -9 and abs(_telefonda_db(y) - oa.DUYULAN_DB) < 0.3
    ters = np.stack([pes * .3 + yan, pes * .3 - yan], 1).astype(np.float32)       # tek seste tümüyle kaybolan ezgi: pesi boşuna kısılmaz
    assert oa.duyulur(ters) is ters


def test_bir_tonda_ayni_parca_iki_kez_yok():
    sys.path.insert(0, str(RUNPOD.parent))
    import otonom_audio as oa
    kimlik = {k["dosya"]: k["id"] for k in json.loads((pathlib.Path(oa.MUZIK_DIZIN) / "katalog.json").read_text(encoding="utf-8"))}
    for ruh, bilgi in oa.RUHLAR.items():
        assert len({kimlik[m + ".opus"] for m in bilgi.muzik}) == len(bilgi.muzik), ruh


def test_parca_uret_uctan_uca(tmp_path):
    dizin = _kutuphane(tmp_path, [_kayit("sakin_ambiyans/a.flac")], ["sakin_ambiyans/a.flac"])
    x, bilgi, uyarilar = MK.parca_uret("sakin_ambiyans", 12.0, 0, dizin)
    assert len(x) == 12 * SR and bilgi["lisans"] == "CC0-1.0" and bilgi["kaynak_url"] and not uyarilar
    assert float(np.sqrt(np.mean(x ** 2))) > 0.05


# --------------------------------------------------------------- 3 katmanlı miks

def _konusmali_video(yol, sure=6.0, konusma_sn=2.0):
    """6 sn video: ilk 2 sn'de 220 Hz 'konuşma' (TTS yerine ton), sonrası sessiz."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=gray:s=64x64:d={sure}:r=25",
                    "-f", "lavfi", "-i", f"sine=f=220:d={konusma_sn},volume=1.0,apad=whole_dur={sure}",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", str(yol)], check=True)


def _cikti_sesi(yol):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(yol), "-f", "f32le", "-ar", "48000", "-ac", "1", "-"],
                       capture_output=True, check=True)
    return np.frombuffer(r.stdout, np.float32)


def _genlik(x, f, bas, son):
    """[bas, son) sn aralığında f Hz bileşeninin genliği (tek bin DFT)."""
    seg = x[int(bas * SR):int(son * SR)]
    n = np.arange(len(seg))
    return 2 * abs(np.sum(seg * np.hanning(len(seg)) * np.exp(-2j * np.pi * f * n / SR))) / np.sum(np.hanning(len(seg)))


def _muzik_440(tur, sure, tohum):
    t = np.arange(int(round(sure * SR))) / SR
    return (0.3 * np.sin(2 * np.pi * 440 * t)).astype(np.float32), {
        "tur": tur, "dosya": "sentetik.flac", "lisans": "CC0-1.0", "kaynak_url": "test://x", "klip_sure": 6.0}, []


def test_miks_ducking_fade_ve_yayin_seviyesi(sm, tmp_path, capsys):
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    _konusmali_video(v)
    sm.karistir(str(v), [], str(out), muzik_turu="sakin_ambiyans", muzik_uretici=_muzik_440)
    kayit = capsys.readouterr().out
    assert "MUZIK: sakin_ambiyans" in kayit and "CC0-1.0" in kayit
    assert "limitli loudnorm" not in kayit, kayit              # doğrusal kazanç yetmeli: oranlar bozulmaz
    y = _cikti_sesi(out)
    konusma = _genlik(y, 220, 0.4, 1.8)                        # konuşma genliği (referans)
    muzik_konusma = _genlik(y, 440, 0.6, 1.7)                  # konuşurken müzik
    muzik_ara = _genlik(y, 440, 3.0, 4.5)                      # konuşma bitti, ducking toparlandı
    db = lambda a, b: 20 * np.log10(a / b)
    print(f"[olcum] müzik/konuşma: konuşurken {db(muzik_konusma, konusma):.1f} dB (hedef {sm.MUZIK_KONUSMA_DB:g}), "
          f"aralarda {db(muzik_ara, konusma):.1f} dB (hedef {sm.MUZIK_ARA_DB:g})")
    assert abs(db(muzik_konusma, konusma) - sm.MUZIK_KONUSMA_DB) < 2.5
    assert abs(db(muzik_ara, konusma) - sm.MUZIK_ARA_DB) < 2.5
    assert db(muzik_ara, muzik_konusma) > 3.0                  # konuşma bitince müzik DOĞAL YÜKSELİR
    # 0.8 sn fade-out: son 0.2 sn, fade başlamadan önceki 0.6 sn'den en az 12 dB kısık; son örnek ~0
    assert db(_genlik(y, 440, 5.8, 5.98), _genlik(y, 440, 4.4, 5.0)) < -12.0
    assert float(np.max(np.abs(y[-96:]))) < 0.02 * float(np.max(np.abs(y)))
    # yayın seviyesi: -16 LUFS (±1), tepe -1.5 dBTP, kırpma yok
    lufs, tp = sm.ses_olc(y)
    print(f"[olcum] çıktı {lufs:.2f} LUFS, {tp:.2f} dBTP, tepe {float(np.max(np.abs(y))):.3f}")
    assert abs(lufs - sm.HEDEF_LUFS) <= 1.0 and tp <= -1.4
    assert float(np.max(np.abs(y))) < 0.99 and int(np.sum(np.abs(y) >= 0.999)) == 0


def test_kutuphane_yoksa_gorunur_uyari_video_muziksiz_teslim(sm, tmp_path, capsys, monkeypatch):
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    _konusmali_video(v)
    monkeypatch.setattr(MK, "VARSAYILAN_DIZIN", str(tmp_path / "yok"))
    sm.karistir(str(v), [], str(out), muzik_turu="komik_neseli")
    kayit = capsys.readouterr().out
    assert "SFX_UYARI=" in kayit and "fon müziği eklenemedi" in kayit and "MUZ_KATALOG_YOK" in kayit
    assert out.exists() and out.stat().st_size > 0


def test_muzik_yokken_karisim_degismez(sm, tmp_path, capsys):
    v = tmp_path / "v.mp4"
    _konusmali_video(v)
    assert sm.muzik_hazirla(None, 6.0) is None
    assert sm.muzik_hazirla("", 6.0) is None


def test_cli_olay_yoksa_ve_muzik_yoksa_reddeder(sm, tmp_path, monkeypatch):
    monkeypatch.setattr(sys, "argv", ["sfx_miks.py", "--video", "x", "--olaylar", "[]", "--out", "y"])
    with pytest.raises(SystemExit) as e:
        sm.main()
    assert "olay yok" in str(e.value)


# ------------------------------------------------------------------------ API

@pytest.fixture
def srv(monkeypatch):
    pytest.importorskip("torch")
    pytest.importorskip("fastapi")
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui", "qc_kapisi"):
        sys.modules.pop(m, None)
    import server_main
    monkeypatch.setattr(server_main, "_PROMPT_PARSER_OK", False)
    return server_main


def test_api_gecersiz_muzik_turu_400(srv):
    from fastapi import HTTPException
    r = srv.GenerateRequest(prompt="bir kedi", duration=10, muzik_turu="rock")
    with pytest.raises(HTTPException) as e:
        srv._validate_generate_request(r)
    assert e.value.status_code == 400 and "muzik_turu" in str(e.value.detail)


@pytest.mark.parametrize("deger,beklenen", [
    (None, None), ("yok", None), ("sinematik_epik", "sinematik_epik"), ("gerilim_gizem", "gerilim_gizem")])
def test_api_muzik_turu_cozumu(srv, deger, beklenen):
    r = srv.GenerateRequest(prompt="bir kedi", duration=10, muzik_turu=deger)
    srv._validate_generate_request(r)
    assert srv._muzik_turu(r) == beklenen


def test_api_oto_prompttan_turetir(srv):
    r = srv.GenerateRequest(prompt="epik bir savaş, kahraman ordusu ilerliyor", duration=10, muzik_turu="oto")
    srv._validate_generate_request(r)
    assert srv._muzik_turu(r) == "sinematik_epik"


def test_api_muzik_sfx_olmadan_da_calisir_ve_worker_argumani_gecer(srv, monkeypatch):
    import asyncio
    cagri = {}

    async def sahte_in_thread(fn, *a):
        if fn is srv.workers._sfx_worker:
            cagri["args"] = a
            return None
        return fn(*a)
    monkeypatch.setattr(srv.workers, "_in_thread", sahte_in_thread)
    monkeypatch.setattr(srv, "_GELISTIR_OK", False)
    monkeypatch.setattr(srv.state, "PIPE", None)
    monkeypatch.setattr(srv.state, "_GPU_LOCK", asyncio.Lock())
    monkeypatch.setenv("MERT_MUZIK_ZORUNLU", "0")      # worker None döner: zorunlu modda iş reddedilir (aşağıdaki test)
    yol, uyari = asyncio.run(srv._sfx_uygula("/tmp/x.mp4", [], None, "gerilim_gizem"))
    assert cagri["args"][-2] == "gerilim_gizem" and cagri["args"][1] == []


def test_worker_komut_satirina_muzik_turu_eklenir(srv, monkeypatch, tmp_path):
    kayit = {}

    def sahte_run(cmd, **kw):
        kayit["cmd"] = cmd
        return subprocess.CompletedProcess(cmd, 0, "", "")
    monkeypatch.setattr(srv.workers.subprocess, "run", sahte_run)
    monkeypatch.setattr(srv.workers.os.path, "exists", lambda p: True)
    srv.workers._sfx_worker("v.mp4", [], "o.mp4", None, "sakin_ambiyans")
    assert kayit["cmd"][-2:] == ["--muzik-turu", "sakin_ambiyans"]
    srv.workers._sfx_worker("v.mp4", [], "o.mp4", None, None)
    assert "--muzik-turu" not in kayit["cmd"]


def test_ses_bekleniyor_yalniz_muzik_istenince_de_true():
    """Yalniz muzik istenip muzik sessizce dusse QC AUDIO_STREAM_ZERO ile reddetmeli (KK/Y2 bulgusu)."""
    from types import SimpleNamespace
    import server_main
    mk = lambda m: SimpleNamespace(sfx_events=None, speech=None, muzik_turu=m)
    assert server_main._ses_bekleniyor(mk("oto")) is True
    assert server_main._ses_bekleniyor(mk("gerilim_gizem")) is True
    assert server_main._ses_bekleniyor(mk("yok")) is False
    assert server_main._ses_bekleniyor(mk(None)) is False
    assert server_main._ses_bekleniyor(mk("")) is False


class _Ton880:
    """Ortam (yatak) katmanı yerine geçen 880 Hz sentetik üretici."""
    def uret(self, metin, saniye, tohum, bant=None):
        t = np.arange(int(round(saniye * SR))) / SR
        return (0.3 * np.sin(2 * np.pi * 880 * t)).astype(np.float32)


def test_uc_katman_gomulu_ve_muzik_a_b_farki_olculur(sm, tmp_path):
    """Faz J Madde 1 kanıtı: konuşma (220 Hz) + ortam yatağı (880 Hz) + müzik (440 Hz) AYNI dosyada duyulur;
    müzik açıkken 440 Hz bandı müziksiz koşuya göre en az 25 dB yüksek (spektrum farkı), konuşma bandı bozulmaz."""
    v = tmp_path / "v.mp4"
    _konusmali_video(v)
    olay = [{"sfx": "rüzgar", "mod": "ortam"}]
    a, b = tmp_path / "muziksiz.mp4", tmp_path / "muzikli.mp4"
    sm.karistir(str(v), olay, str(a), _Ton880(), mmaudio=False, denetle=False)
    sm.karistir(str(v), olay, str(b), _Ton880(), mmaudio=False, denetle=False,
                muzik_turu="komik_neseli", muzik_uretici=_muzik_440)
    ya, yb = _cikti_sesi(a), _cikti_sesi(b)
    db = lambda p, q: 20 * np.log10(max(p, 1e-9) / max(q, 1e-9))
    # 3 katman da var (müzikli dosyada)
    assert _genlik(yb, 220, 0.4, 1.8) > 0.05                       # konuşma
    assert _genlik(yb, 880, 3.0, 4.5) > 0.002                      # ortam yatağı
    assert _genlik(yb, 440, 3.0, 4.5) > 0.01                       # müzik, konuşma aralarında
    # A/B spektrum farkı: müzik bandı müziksizde yok denecek kadar az, müzikli koşuda belirgin
    fark = db(_genlik(yb, 440, 3.0, 4.5), _genlik(ya, 440, 3.0, 4.5))
    print(f"[olcum] 440 Hz bandı müzikli/müziksiz: +{fark:.1f} dB")
    assert fark >= 25.0
    # müzik konuşmayı gömmez: konuşurken müzik konuşmadan en az 15 dB kısık
    assert db(_genlik(yb, 440, 0.6, 1.7), _genlik(yb, 220, 0.4, 1.8)) < -15.0


# ------------------------------------------------- çıktıda müzik doğrulaması (Keko v2 "sessiz pass")

def test_korelasyon_muzik_varken_yuksek_yokken_sifira_yakin(sm):
    rng = np.random.default_rng(1)
    konusma = (0.3 * np.sin(2 * np.pi * 220 * np.arange(6 * SR) / SR) * (np.arange(6 * SR) < 2 * SR)).astype(np.float32)
    muzik = rng.normal(0, 0.05, 6 * SR).astype(np.float32)
    c_var, _ = sm.muzik_korelasyonu(konusma + muzik, muzik)
    c_yok, db_yok = sm.muzik_korelasyonu(konusma + rng.normal(0, 0.05, 6 * SR).astype(np.float32), muzik)
    assert c_var > 0.3 and c_yok < 0.01 and db_yok < -40
    # AAC/ffmpeg gecikmesi (~2048 örnek) ölçümü bozmaz
    gecikmeli = np.concatenate([np.zeros(2048, np.float32), konusma + muzik])[:6 * SR]
    assert sm.muzik_korelasyonu(gecikmeli, muzik)[0] > 0.25


def test_karistir_muzikli_cikti_dogrulanir_OK(sm, tmp_path, capsys):
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    _konusmali_video(v)
    sm.karistir(str(v), [], str(out), muzik_turu="komik_neseli", muzik_uretici=_muzik_440)
    kayit = capsys.readouterr().out
    satir = [x for x in kayit.splitlines() if x.startswith("MUZIK_DOGRULA=")]
    assert satir and satir[-1].startswith("MUZIK_DOGRULA=OK"), kayit


def test_keko_v2_senaryosu_muziksiz_cikti_YOK_der(sm, tmp_path, capsys):
    """Müzik miks'e hiç girmediyse (kütüphane yok / çıktı müziksiz) doğrulama YOK döner."""
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    _konusmali_video(v)
    sm.karistir(str(v), [], str(out), muzik_turu=None)
    ref, _, _ = _muzik_440("komik_neseli", 6.0, 0)
    capsys.readouterr()
    assert sm.muzik_dogrula_bildir(str(out), ref, "komik_neseli") is False      # müziksiz dosya + referans
    assert "MUZIK_DOGRULA=YOK" in capsys.readouterr().out
    assert sm.muzik_dogrula_bildir(str(out), None, "komik_neseli") is False     # müzik hiç üretilemedi
    assert "hiç girmedi" in capsys.readouterr().out


def test_kutuphane_yoksa_dogrulama_YOK_basar(sm, tmp_path, capsys, monkeypatch):
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    _konusmali_video(v)
    monkeypatch.setattr(MK, "VARSAYILAN_DIZIN", str(tmp_path / "yok"))
    sm.karistir(str(v), [], str(out), muzik_turu="komik_neseli")
    kayit = capsys.readouterr().out
    assert "MUZIK_DOGRULA=YOK" in kayit and "SFX_UYARI=" in kayit


def _sfx_sahte(srv, monkeypatch, tmp_path, sonuc, stdout="", rc=0):
    import asyncio
    import types
    out = tmp_path / "x_sfx.mp4"

    async def sahte_in_thread(fn, *a):
        if fn is srv.workers._sfx_worker:
            if sonuc is None:
                return None
            out.write_bytes(b"x" * 100)
            return types.SimpleNamespace(returncode=rc, stdout=stdout, stderr="hata")
        return fn(*a)
    monkeypatch.setattr(srv.workers, "_in_thread", sahte_in_thread)
    monkeypatch.setattr(srv, "_GELISTIR_OK", False)
    monkeypatch.setattr(srv.state, "PIPE", None)
    monkeypatch.setattr(srv.state, "_GPU_LOCK", asyncio.Lock())
    (tmp_path / "x.mp4").write_bytes(b"v" * 100)
    return str(tmp_path / "x.mp4")


def test_sunucu_istenen_muzik_olculemezse_isi_reddeder(srv, monkeypatch, tmp_path):
    import asyncio
    yol = _sfx_sahte(srv, monkeypatch, tmp_path, True, stdout="MUZIK_DOGRULA=YOK komik_neseli: korelasyon 0.001\n")
    with pytest.raises(RuntimeError, match="MUZIK_YOK"):
        asyncio.run(srv._sfx_uygula(yol, [], None, "komik_neseli"))


def test_sunucu_dogrulama_satiri_yoksa_da_reddeder(srv, monkeypatch, tmp_path):
    import asyncio
    yol = _sfx_sahte(srv, monkeypatch, tmp_path, True, stdout="[sfx] tamam\n")      # eski sfx_miks: sessiz pass olmasın
    with pytest.raises(RuntimeError, match="doğrulama satırı yok"):
        asyncio.run(srv._sfx_uygula(yol, [], None, "komik_neseli"))


def test_sunucu_worker_yoksa_veya_basarisizsa_muzik_istenen_is_reddedilir(srv, monkeypatch, tmp_path):
    import asyncio
    yol = _sfx_sahte(srv, monkeypatch, tmp_path, None)
    with pytest.raises(RuntimeError, match="MUZIK_YOK"):
        asyncio.run(srv._sfx_uygula(yol, [], None, "komik_neseli"))


def test_sunucu_dogrulama_OK_ise_gecer_ve_zorunlu_kapaliysa_yalniz_uyarir(srv, monkeypatch, tmp_path):
    import asyncio
    yol = _sfx_sahte(srv, monkeypatch, tmp_path, True, stdout="MUZIK_DOGRULA=OK komik_neseli: korelasyon 0.4\n")
    cikti, uyari = asyncio.run(srv._sfx_uygula(yol, [], None, "komik_neseli"))
    assert cikti.endswith("_sfx.mp4")
    monkeypatch.setenv("MERT_MUZIK_ZORUNLU", "0")
    yol = _sfx_sahte(srv, monkeypatch, tmp_path, True, stdout="MUZIK_DOGRULA=YOK komik_neseli: x\n")
    cikti, uyari = asyncio.run(srv._sfx_uygula(yol, [], None, "komik_neseli"))
    assert cikti.endswith("_sfx.mp4")


def test_muzik_istenmediyse_dogrulama_aranmaz(srv, monkeypatch, tmp_path):
    import asyncio
    yol = _sfx_sahte(srv, monkeypatch, tmp_path, True, stdout="")
    cikti, uyari = asyncio.run(srv._sfx_uygula(yol, [{"sfx": "rain", "mod": "ortam"}], None, None))
    assert cikti.endswith("_sfx.mp4")


def test_tur_coz_sozcuk_ortasinda_ipucu_aramaz():
    # "düşen" -> şen, "koşuyordu" -> ordu, "performans" -> orman
    for metin in ("düşen yapraklar", "adam koşuyordu", "sahne performansı"):
        assert MK.tur_coz("oto", metin, duygu="korku") == "gerilim_gizem"
