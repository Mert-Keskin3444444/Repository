"""Kalıcı çıktı yolu: videolar network volume'da (/workspace/outputs) tutulur ve teslimde silinmez.

/root konteyner diskidir; pod kapanınca/yeniden yaratılınca çıktılar kayboluyordu. Ayrıca /video
indirme sonrası dosyayı siliyordu, tekrar indirme 404 veriyordu. GPU'suz.
"""
import asyncio
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("torch")
pytest.importorskip("fastapi")

KOK = Path(__file__).resolve().parent.parent
RUNPOD = KOK / "video" / "runpod"


@pytest.fixture
def sm(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui", "qc_kapisi"):
        sys.modules.pop(m, None)
    import server_main
    monkeypatch.setattr(server_main.config, "OUTPUT_DIR", str(tmp_path / "out"))
    return server_main


def test_config_varsayilan_workspace_outputs():
    """OUTPUT_DIR env yoksa /workspace/outputs; env ile değiştirilebilir. /root'a asla varsayılan değil."""
    kod = ("import sys; sys.path.insert(0, %r); import config; print(config.OUTPUT_DIR)" % str(RUNPOD))
    env = {k: v for k, v in os.environ.items() if k != "OUTPUT_DIR"}
    r = subprocess.run([sys.executable, "-c", kod], capture_output=True, text=True, env=env, timeout=60)
    assert r.returncode == 0, r.stderr
    assert r.stdout.strip() == "/workspace/outputs"
    env["OUTPUT_DIR"] = "/tmp/baska"
    r = subprocess.run([sys.executable, "-c", kod], capture_output=True, text=True, env=env, timeout=60)
    assert r.stdout.strip() == "/tmp/baska"


def test_root_outputs_kodda_kalmadi():
    """video/runpod altında (kod ve betikler) /root/outputs referansı kalmamalı."""
    kalanlar = [str(p) for p in RUNPOD.rglob("*") if p.suffix in (".py", ".sh")
                and "/root/outputs" in p.read_text(encoding="utf-8", errors="ignore")]
    assert kalanlar == []


def test_video_indirme_dosyayi_silmez(sm):
    """/video/{ad} dosyayı servis eder ama silmez; ikinci indirme de çalışır."""
    os.makedirs(sm.config.OUTPUT_DIR, exist_ok=True)
    yol = Path(sm.config.OUTPUT_DIR) / "wan_test.mp4"
    yol.write_bytes(b"\x00" * 64)
    from fastapi.testclient import TestClient
    c = TestClient(sm.app)  # lifespan'sız: model yüklenmesin
    for _ in range(2):
        r = c.get("/video/wan_test.mp4")
        assert r.status_code == 200
        assert yol.exists()


def test_lifespan_cikti_klasorunu_olusturur(sm, monkeypatch):
    """Sunucu açılışında OUTPUT_DIR yoksa oluşturulur."""
    monkeypatch.setattr(sm.model_loader, "load_model_tracked", lambda: None)
    async def _bos():
        return None
    monkeypatch.setattr(sm.jobs_module, "cleanup_jobs_loop", _bos)
    assert not os.path.isdir(sm.config.OUTPUT_DIR)

    async def _calis():
        async with sm.lifespan(sm.app):
            assert os.path.isdir(sm.config.OUTPUT_DIR)
    monkeypatch.setattr(sm.torch.cuda, "empty_cache", lambda: None)
    asyncio.run(_calis())


def test_lifespan_klasor_olusturulamazsa_sunucu_acilir(sm, monkeypatch, tmp_path):
    """OUTPUT_DIR oluşturulamazsa (izin yok / volume yok) lifespan çökmez, uyarı basar."""
    engel = tmp_path / "dosya"
    engel.write_text("x")
    monkeypatch.setattr(sm.config, "OUTPUT_DIR", str(engel / "outputs"))  # dosyanın altına klasör açılamaz
    monkeypatch.setattr(sm.model_loader, "load_model_tracked", lambda: None)
    async def _bos():
        return None
    monkeypatch.setattr(sm.jobs_module, "cleanup_jobs_loop", _bos)
    monkeypatch.setattr(sm.torch.cuda, "empty_cache", lambda: None)

    async def _calis():
        async with sm.lifespan(sm.app):
            pass
    asyncio.run(_calis())


def test_senkron_generate_teslimde_dosyayi_silmez(sm, monkeypatch):
    """Senkron /generate de (async /video gibi) teslim edilen videoyu silmemeli."""
    os.makedirs(sm.config.OUTPUT_DIR, exist_ok=True)
    teslim = {}

    async def uret(final_prompt, negative, w, h, cf, n, steps, g, seed, ts, uid, job, req, path, dur, etiket):
        Path(path).write_bytes(b"\x00" * 64)
        teslim["yol"] = path
        return path, {}

    async def qc_yok(*a, **k):
        return None

    monkeypatch.setattr(sm, "_uret_birlestir_vision", uret)
    monkeypatch.setattr(sm, "_apply_qc", qc_yok)
    monkeypatch.setattr(sm.state, "PIPE", object())
    monkeypatch.setattr(sm.state, "_GPU_LOCK", asyncio.Lock(), raising=False)
    from fastapi.testclient import TestClient
    c = TestClient(sm.app)
    r = c.post("/generate", json={"prompt": "a red car", "resolution": "720p", "enhance": False})
    assert r.status_code == 200, r.text
    assert r.content == b"\x00" * 64
    assert Path(teslim["yol"]).exists()


def test_disk_durumu_esik_ve_eksik_yol(sm, monkeypatch, tmp_path):
    """Doluluk bilgi amaçlı ölçülür; yol yoksa üst dizin ölçülür, eşik env'den gelir. Hiçbir şey silinmez."""
    (tmp_path / "x.bin").write_bytes(b"1")
    monkeypatch.setenv("DISK_UYARI_YUZDE", "0")
    d = sm._disk_durumu(str(tmp_path / "olmayan" / "outputs"))
    assert d is not None and d["uyari"] is True and d["esik_yuzde"] == 0.0
    assert 0.0 <= d["dolu_yuzde"] <= 100.0 and d["toplam_gb"] > 0
    monkeypatch.setenv("DISK_UYARI_YUZDE", "100.1")
    assert sm._disk_durumu(str(tmp_path))["uyari"] is False
    monkeypatch.setenv("DISK_UYARI_YUZDE", "bozuk")
    assert sm._disk_durumu(str(tmp_path))["esik_yuzde"] == 85.0
    assert (tmp_path / "x.bin").exists()


def test_health_disk_bilgisi_doner(sm, monkeypatch):
    monkeypatch.setattr(sm.state, "_GPU_LOCK", asyncio.Lock(), raising=False)
    from fastapi.testclient import TestClient
    r = TestClient(sm.app).get("/health")
    assert r.status_code == 200
    assert "disk" in r.json()
    d = r.json()["disk"]
    assert d is None or {"dolu_yuzde", "bos_gb", "uyari"} <= set(d)


def test_lifespan_disk_doluysa_uyari_basar(sm, monkeypatch, capsys):
    monkeypatch.setattr(sm.model_loader, "load_model_tracked", lambda: None)
    async def _bos():
        return None
    monkeypatch.setattr(sm.jobs_module, "cleanup_jobs_loop", _bos)
    monkeypatch.setattr(sm.torch.cuda, "empty_cache", lambda: None)
    monkeypatch.setenv("DISK_UYARI_YUZDE", "0")

    async def _calis():
        async with sm.lifespan(sm.app):
            pass
    asyncio.run(_calis())
    assert "çıktı diski" in capsys.readouterr().out


@pytest.mark.parametrize("mod,kod", [("sinema", 400), ("bozuk", 400)])
def test_shorts_mod_sessizce_yok_sayilmaz(sm, monkeypatch, mod, kod):
    """/shorts mod alanı: sinema/bilinmeyen mod açıkça reddedilir (eskiden yok sayılıp turbo üretiliyordu)."""
    monkeypatch.setattr(sm.state, "PIPE", object())
    from fastapi.testclient import TestClient
    r = TestClient(sm.app).post("/shorts", json={"prompt": "a cat", "mod": mod})
    assert r.status_code == kod
    if mod == "sinema":
        assert "/jobs/generate" in r.json()["detail"]


def test_shorts_turbo_modu_kabul_edilir(sm, monkeypatch):
    monkeypatch.setattr(sm.state, "PIPE", object())
    monkeypatch.setattr(sm.state, "_GPU_LOCK", asyncio.Lock(), raising=False)
    gelen = {}

    def inference(prompt, neg, w, h, n, steps, g, seed):
        gelen["steps"] = steps
        return ["kare"]

    def encode(frames, path):
        Path(path).write_bytes(b"\x00" * 32)

    monkeypatch.setattr(sm.workers, "_shorts_inference_worker", inference)
    monkeypatch.setattr(sm.workers, "_shorts_encode_worker", encode)
    monkeypatch.setattr(sm.state, "USING_LORA", True)
    from fastapi.testclient import TestClient
    r = TestClient(sm.app).post("/shorts", json={"prompt": "a cat", "mod": "turbo"})
    assert r.status_code == 200, r.text
    assert gelen["steps"] == sm.TURBO_ADIM


def _senkron_uret(sm, monkeypatch, qc_sonucu, istek):
    """/generate'i sahte üretimle çağırır; ses adımı (SFX) istenirse patlar."""
    os.makedirs(sm.config.OUTPUT_DIR, exist_ok=True)

    async def uret(final_prompt, negative, w, h, cf, n, steps, g, seed, ts, uid, job, req, path, dur, etiket):
        Path(path).write_bytes(b"\x00" * 64)
        return path, {}

    async def qc(*a, **k):
        return qc_sonucu

    async def sfx_patlar(*a, **k):
        raise RuntimeError("MUZIK_YOK")

    monkeypatch.setattr(sm, "_uret_birlestir_vision", uret)
    monkeypatch.setattr(sm, "_apply_qc", qc)
    monkeypatch.setattr(sm, "_sfx_uygula", sfx_patlar)
    monkeypatch.setattr(sm.state, "PIPE", object())
    monkeypatch.setattr(sm.state, "_GPU_LOCK", asyncio.Lock(), raising=False)
    from fastapi.testclient import TestClient
    r = TestClient(sm.app).post("/generate", json={"prompt": "a red car", "resolution": "720p",
                                                   "enhance": False, **istek})
    return r, sorted(os.listdir(sm.config.OUTPUT_DIR))


def test_senkron_generate_qc_reddinde_video_saklanir(sm, monkeypatch):
    """Hata mesajı "incelemek için saklandı" diyor; dosya gerçekten kalmalı."""
    r, kalan = _senkron_uret(sm, monkeypatch, {"pass": False, "p0": ["RIFE_FALLBACK"]}, {"sfx_events": []})
    assert r.status_code == 500 and "saklandı" in r.json()["detail"]
    assert len(kalan) == 1 and kalan[0] in r.json()["detail"]


def test_senkron_generate_ses_hatasinda_cop_kalmaz(sm, monkeypatch):
    """Ses adımı patlayınca ses için saklanan kopya da silinmeli (diskte görünmeden birikiyordu)."""
    r, kalan = _senkron_uret(sm, monkeypatch, {}, {"sfx_events": [{"sfx": "rain", "mod": "ortam"}]})
    assert r.status_code == 500
    assert kalan == []


def test_is_kaydi_calisirken_silinmez(sm):
    """2 saatten uzun süren/bekleyen işin kaydı durmalı; süre iş bittikten sonra sayılır."""
    j = sm.jobs_module
    sm.state._jobs.clear()
    simdi = 100_000.0
    kayitlar = {"calisan": ("running", None), "bekleyen": ("queued", None),
                "yeni_biten": ("done", simdi - 60), "eski_biten": ("error", simdi - 7300)}
    for ad, (durum, bitis) in kayitlar.items():
        sm.state._jobs[ad] = {"status": durum, "created_at": simdi - 9000, **({"bitis": bitis} if bitis else {})}
    assert j.eski_kayitlari_sil(simdi) == 1
    assert set(sm.state._jobs) == {"calisan", "bekleyen", "yeni_biten"}


def test_yardimci_betikler_gecerli_cozunurluk_ister(sm):
    """Duman testi "small", A/B betiği "480p" istiyordu; sunucu ikisini de 400 ile reddediyor."""
    import re
    duman = (KOK / "tools" / "test_endpoints.sh").read_text(encoding="utf-8")
    ab = (KOK / "video" / "ab_uret.py").read_text(encoding="utf-8")
    istenen = re.findall(r'"resolution":"(\w+)"', duman) + re.findall(r'^RESOLUTION = "(\w+)"', ab, re.M)
    assert len(istenen) == 2
    assert set(istenen) <= sm.config._VALID_RESOLUTIONS
