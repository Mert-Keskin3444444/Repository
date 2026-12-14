"""Faz J Madde 5: çok sahneli skeçte 1. sahnenin repliği 2. sahnenin görüntüsüne taşmamalı."""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video" / "runpod"))
import sahne_ses as SS  # noqa: E402

SR = SS.SR


def _ton(sure, f=220.0, genlik=0.3):
    t = np.arange(int(sure * SR)) / SR
    return (genlik * np.sin(2 * np.pi * f * t)).astype(np.float32)


def _son_ses_sn(y):
    """Birleşik sesteki son anlamlı örnek (sn)."""
    idx = np.nonzero(np.abs(y) > 0.01)[0]
    return idx[-1] / SR if len(idx) else 0.0


def test_pencereler_sonraki_sahne_sinirina_kadar():
    p = SS.pencereler([0.0, 5.0], [0.0, 5.0])
    assert p[0][0] == 0.0 and abs(p[0][1] - (5.0 - SS.BOSLUK_SN)) < 1e-9
    assert p[1] == (5.0, None)              # son sahne sınırsız


def test_kisa_replik_dokunulmaz():
    x = _ton(3.0)
    y, b = SS.pencereye_sigdir(x, 4.85)
    assert len(y) == len(x) and b["hiz"] == 1.0 and not b["kesildi"]


def test_hafif_tasma_hizlandirilarak_sigar_kesilmez():
    x = _ton(5.6)                            # pencere 4.85: oran 1.15 < 1.25
    y, b = SS.pencereye_sigdir(x, 4.85)
    assert len(y) / SR <= 4.85 + 0.02 and b["hiz"] > 1.1 and not b["kesildi"]


def test_cok_uzun_replik_kesilir_ve_sonum_olur():
    x = _ton(8.0)                            # oran 1.65 > ATEMPO_MAX
    y, b = SS.pencereye_sigdir(x, 4.85)
    assert abs(len(y) / SR - 4.85) < 0.01 and b["kesildi"] and abs(b["hiz"] - SS.ATEMPO_MAX) < 1e-6
    assert abs(float(y[-1])) < 1e-3          # sönümlü: tık yok


def test_keko_senaryosu_sahne1_konusmasi_sahne2_goruntusune_tasmaz():
    """~1.5 sn taşan 1. replik: birleşik sesin 1. sahne bölümü 2. sahne başlangıcından (5.06) önce biter,
    2. replik tam kendi başlangıcında girer."""
    s2 = 5.0625
    r1, r2 = _ton(6.5, 220.0), _ton(3.0, 440.0)          # r1 pencereyi (4.91) ~1.6 sn aşıyor
    y, bilgiler = SS.sahneli_ses([(0.0, r1), (s2, r2)], [0.0, s2])
    ilk = y[:int(s2 * SR)]
    # 2. sahne penceresinde 220 Hz (1. replik) kalmamalı
    ikinci = y[int(s2 * SR):int((s2 + 1.0) * SR)]
    def genlik(x, f):
        n = np.arange(len(x))
        return 2 * abs(np.sum(x * np.hanning(len(x)) * np.exp(-2j * np.pi * f * n / SR))) / np.sum(np.hanning(len(x)))
    assert genlik(ikinci, 220.0) < 0.01 and genlik(ikinci, 440.0) > 0.2
    assert float(np.max(np.abs(ilk[-int(0.1 * SR):]))) < 0.02          # 1. sahne sonunda boşluk (nefes payı)
    assert abs(bilgiler[1]["bas"] - s2) < 1e-9 and bilgiler[0]["kesildi"]
    assert "sahne 1" in SS.uyari_metni(bilgiler)
    assert abs(_son_ses_sn(y) - (s2 + 3.0)) < 0.1


def test_uyari_yoksa_none():
    y, b = SS.sahneli_ses([(0.0, _ton(2.0)), (5.0, _ton(2.0))], [0.0, 5.0])
    assert SS.uyari_metni(b) is None and abs(_son_ses_sn(y) - 7.0) < 0.1


def test_oku_yaz_gidis_donus(tmp_path):
    x = _ton(1.0)
    SS.yaz(x, str(tmp_path / "a.wav"))
    y = SS.oku(str(tmp_path / "a.wav"))
    assert abs(len(y) - len(x)) < 5 and float(np.max(np.abs(y))) > 0.25


# --------------------------------------------------------------- sunucu entegrasyonu

import asyncio  # noqa: E402
import subprocess  # noqa: E402
import types  # noqa: E402

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"


@pytest.fixture
def srv(monkeypatch):
    pytest.importorskip("torch")
    pytest.importorskip("fastapi")
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui", "qc_kapisi"):
        sys.modules.pop(m, None)
    import server_main
    return server_main


SKEC = ('[BASLIK: SABAH] bir adam mutfakta kahve yapıyor, "Günaydın dostlar, bugün size çok önemli bir şey '
        'anlatacağım" diyor | [BASLIK: AKŞAM] aynı adam parkta oturuyor, "Peki ya yarın ne olacak, hiç düşündünüz mü" diyor')


def test_prompttan_sahne_konusmasi_turetilir(srv):
    if not srv._PROMPT_PARSER_OK:
        pytest.skip("mert_engine yok")
    req = srv.GenerateRequest(prompt=SKEC, duration=10, enhance=False)
    srv._validate_generate_request(req)
    assert len(req.scenes) == 2 and req.scene_speech and len(req.scene_speech) == 2
    assert "Günaydın" in req.scene_speech[0][1] and "yarın" in req.scene_speech[1][1]
    plan = srv._sahneli_konusma(req)
    assert [j for j, _ in plan] == [0, 1]
    # sahne başlangıçları klip sınırlarına çevrilir: 0 ve 5.06 sn
    spc = srv.config.MAX_FRAMES / srv.config.SRC_FPS
    assert srv._sahne_baslangic_sn(req.scenes, 2, spc) == [0.0, spc]


def test_istemci_speech_degistirirse_eski_tek_parca_davranisi(srv):
    if not srv._PROMPT_PARSER_OK:
        pytest.skip("mert_engine yok")
    req = srv.GenerateRequest(prompt=SKEC, duration=10, enhance=False)
    srv._validate_generate_request(req)
    req.speech = "tamamen başka bir metin"
    assert srv._sahneli_konusma(req) is None


def test_gecersiz_scene_speech_400(srv):
    req = srv.GenerateRequest(prompt="x y z", scene_speech=[["a", "b"]])
    with pytest.raises(Exception) as e:
        srv._validate_generate_request(req)
    assert "scene_speech" in str(e.value.detail)


def test_tts_pre_uret_sahne_basina_ayri_uretir_ve_tasmayi_onler(srv, monkeypatch, tmp_path):
    spc = srv.config.MAX_FRAMES / srv.config.SRC_FPS
    req = srv.GenerateRequest(prompt="x", duration=10, speech="Birinci replik. İkinci replik.",
                              scenes=[[0.0, 5.0, "bir"], [5.0, 10.0, "iki"]],
                              scene_speech=[[0.0, "Birinci replik."], [5.0, "İkinci replik."]])
    uretilen = []

    def sahte_tts(metin, out, lang, exag, cfg, script, py, ref, stil=None, motor="oto"):
        f, sure = (220, 6.5) if metin.startswith("Birinci") else (440, 3.0)     # 1. replik pencereyi aşıyor
        uretilen.append(metin)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=f={f}:d={sure}:r=24000",
                        "-af", "volume=0.9", out], check=True)
        return types.SimpleNamespace(returncode=0, stderr="")

    async def sahte_in_thread(fn, *a, **k):
        return fn(*a, **k)
    monkeypatch.setattr(srv.workers, "_tts_worker", sahte_tts)
    monkeypatch.setattr(srv.workers, "_in_thread", sahte_in_thread)
    monkeypatch.setattr(srv.state, "_GPU_LOCK", asyncio.Lock())
    cikti = tmp_path / "tts_pre.wav"
    r = asyncio.run(srv._tts_pre_uret(req, str(cikti), srv.config.EMOTION_PARAMS["nötr"], "nötr", "tts.py", "py", None))
    assert r.returncode == 0 and uretilen == ["Birinci replik.", "İkinci replik."]
    y = SS.oku(str(cikti))
    ikinci = y[int((spc + 0.05) * SR):int((spc + 1.0) * SR)]
    n = np.arange(len(ikinci))
    g220 = 2 * abs(np.sum(ikinci * np.hanning(len(ikinci)) * np.exp(-2j * np.pi * 220 * n / SR))) / np.sum(np.hanning(len(ikinci)))
    g440 = 2 * abs(np.sum(ikinci * np.hanning(len(ikinci)) * np.exp(-2j * np.pi * 440 * n / SR))) / np.sum(np.hanning(len(ikinci)))
    assert g220 < 0.005 and g440 > 0.08, (g220, g440)         # 1. replik 2. sahneye taşmadı, 2. replik kendi başında
    assert abs(_son_ses_sn(y) - (spc + 3.0)) < 0.15
    assert req._tts_uyarisi and "sahne 1" in req._tts_uyarisi
    assert not list(tmp_path.glob("*.sahne*.wav"))          # geçici dosyalar temizlendi


def test_scene_speech_yoksa_tek_parca_tts(srv, monkeypatch, tmp_path):
    req = srv.GenerateRequest(prompt="x", duration=5, speech="Merhaba dünya.")
    cagrilar = []

    def sahte_tts(metin, out, *a, **k):
        cagrilar.append(metin)
        return types.SimpleNamespace(returncode=0, stderr="")

    async def sahte_in_thread(fn, *a, **k):
        return fn(*a, **k)
    monkeypatch.setattr(srv.workers, "_tts_worker", sahte_tts)
    monkeypatch.setattr(srv.workers, "_in_thread", sahte_in_thread)
    monkeypatch.setattr(srv.state, "_GPU_LOCK", asyncio.Lock())
    asyncio.run(srv._tts_pre_uret(req, str(tmp_path / "a.wav"), srv.config.EMOTION_PARAMS["nötr"], "nötr", "t", "p", None))
    assert cagrilar == ["Merhaba dünya."] and req._tts_uyarisi is None


# ------------------------------------------- scene_speech VERİLMEDEN otomatik bölme (Keko v2 regresyonu)

KEKO_KONUSMA = ("Selam dostlar, ben Keko. Bugün size mutfaktaki en büyük sırrı anlatacağım. "
                "Peki ya akşam olunca parkta ne oluyor? Gelin birlikte bakalım. Kimse bunu beklemiyordu!")


def test_scene_speech_yokken_speech_sahne_surelerine_gore_bolunur(srv):
    req = srv.GenerateRequest(prompt="x", duration=10, speech=KEKO_KONUSMA,
                              scenes=[[0.0, 5.0, "mutfakta kahve"], [5.0, 10.0, "parkta oturuyor"]])
    plan = srv._sahneli_konusma(req)
    assert plan and [j for j, _ in plan] == [0, 1]
    assert " ".join(m for _, m in plan) == KEKO_KONUSMA        # hiçbir cümle kaybolmaz / tekrarlanmaz
    assert plan[0][1].startswith("Selam dostlar") and req._sahne_konusma_otomatik is True


def test_sahne_metnindeki_tirnakli_replikler_oncelikli(srv):
    req = srv.GenerateRequest(prompt="x", duration=10, speech="Günaydın dostlar. İyi akşamlar dostlar.",
                              scenes=[[0.0, 5.0, 'adam "Günaydın dostlar." diyor'],
                                      [5.0, 10.0, 'adam "İyi akşamlar dostlar." diyor']])
    assert srv._sahneli_konusma(req) == [(0, "Günaydın dostlar."), (1, "İyi akşamlar dostlar.")]


def test_tek_cumle_ya_da_tek_sahne_bolunmez(srv):
    r1 = srv.GenerateRequest(prompt="x", duration=10, speech="Tek uzun cümle ama bölünemez",
                             scenes=[[0.0, 5.0, "a"], [5.0, 10.0, "b"]])
    assert srv._sahneli_konusma(r1) is None
    r2 = srv.GenerateRequest(prompt="x", duration=5, speech=KEKO_KONUSMA, scenes=[[0.0, 5.0, "a"]])
    assert srv._sahneli_konusma(r2) is None and r2._sahne_konusma_otomatik is False


def test_otomatik_bolme_sure_orani_dengesiz_sahnelerde_de_siralidir(srv):
    req = srv.GenerateRequest(prompt="x", duration=10, speech=KEKO_KONUSMA,
                              scenes=[[0.0, 2.0, "kısa"], [2.0, 10.0, "uzun"]])
    plan = srv._sahneli_konusma(req)
    assert plan is None or ([j for j, _ in plan] == sorted(j for j, _ in plan) and
                            " ".join(m for _, m in plan) == KEKO_KONUSMA)


def test_otomatik_bolunmus_konusma_pencereye_sigdirilir_ve_uyari_yazar(srv, monkeypatch, tmp_path):
    spc = srv.config.MAX_FRAMES / srv.config.SRC_FPS
    req = srv.GenerateRequest(prompt="x", duration=10, speech=KEKO_KONUSMA,
                              scenes=[[0.0, 5.0, "bir"], [5.0, 10.0, "iki"]])

    def sahte_tts(metin, out, lang, exag, cfg, script, py, ref, stil=None, motor="oto"):
        f, sure = (220, 6.5) if metin.startswith("Selam") else (440, 3.0)      # 1. parça pencereyi aşıyor
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=f={f}:d={sure}:r=24000", out],
                       check=True)
        return types.SimpleNamespace(returncode=0, stderr="")

    async def sahte_in_thread(fn, *a, **k):
        return fn(*a, **k)
    monkeypatch.setattr(srv.workers, "_tts_worker", sahte_tts)
    monkeypatch.setattr(srv.workers, "_in_thread", sahte_in_thread)
    monkeypatch.setattr(srv.state, "_GPU_LOCK", asyncio.Lock())
    cikti = tmp_path / "t.wav"
    asyncio.run(srv._tts_pre_uret(req, str(cikti), srv.config.EMOTION_PARAMS["nötr"], "nötr", "t", "p", None))
    y = SS.oku(str(cikti))
    # 1. sahne sesi 2. sahne başlangıcından (5.06) önce biter; ardından 2. sahne başlar
    assert float(np.max(np.abs(y[int((spc - 0.12) * SR):int(spc * SR)]))) < 0.02
    assert "otomatik bölündü" in req._tts_uyarisi and "sahne 1" in req._tts_uyarisi
