"""Açık adresler anahtarsız cevap vermemeli; üretim adımları loga akmalı ve takılan alt süreç pod'u kilitlememeli."""
import importlib.util
import os
import sys
import time
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "video"))


def _daemon():
    import otonom_daemon as d
    return d


def test_adim_ciktisi_loga_akar_ilerleme_cubugu_akmaz(capfd):
    d = _daemon()
    rc, kuyruk = d._run_step([sys.executable, "-c",
                              "import sys; print('parca 1/2'); print(' 45%|####', file=sys.stderr); print('hata', file=sys.stderr); sys.exit(3)"], 30)
    log = capfd.readouterr().out
    assert rc == 3 and "parca 1/2" in kuyruk and "hata" in kuyruk
    assert "parca 1/2" in log and "rc=3" in log and "45%" not in log


def test_ilerleme_satiri_telegrama_gider_hata_metnine_karismaz(monkeypatch):
    d, giden = _daemon(), []
    monkeypatch.setattr(d, "bildir", lambda p, deneme=3: giden.append(p["ilerleme"]))
    kod = "print('gerçek hata'); [print(f'ILERLEME=1/2 60 fps: %{n} bitti') for n in range(50)]"
    monkeypatch.delenv("MERT_IS_ID", raising=False)
    assert d._run_step([sys.executable, "-c", kod], 30) == (0, "gerçek hata") and not giden
    monkeypatch.setenv("MERT_IS_ID", "a1")
    monkeypatch.setenv("MERT_IS_BASLIK", "Fener")
    assert d._run_step([sys.executable, "-c", kod], 30) == (0, "gerçek hata")
    assert len(giden) == 50 and giden[7] == {"is_id": "a1", "baslik": "Fener", "asama": "1/2 60 fps: %7 bitti"}


def test_zaman_asiminda_torun_surec_de_olur(monkeypatch, tmp_path):
    d = _daemon()
    monkeypatch.setattr(d, "_is_bitis", float("inf"))
    pid = tmp_path / "pid"
    t0 = time.time()
    rc, kuyruk = d._run_step(["bash", "-c", f"sleep 60 & echo $! > {pid}; wait"], 1)
    assert rc == 1 and "süre sınırı" in kuyruk and time.time() - t0 < 8
    time.sleep(0.2)
    durum = Path(f"/proc/{pid.read_text().strip()}/stat")
    assert not durum.exists() or durum.read_text().split()[2] == "Z"


def test_adimlar_podun_islemci_payi_kadar_is_parcacigi_acar(monkeypatch, tmp_path):
    """Pod 96 çekirdek gösterir, payı 7,65: fazlasını açan program bütün podu kısıtlatır."""
    d = _daemon()
    (tmp_path / "cpu.max").write_text("765000 100000\n")
    assert d.islemci_payi(str(tmp_path)) == 8
    (tmp_path / "cpu.max").write_text("max 100000\n")
    assert d.islemci_payi(str(tmp_path)) is None and d.islemci_payi(str(tmp_path / "yok")) is None
    (tmp_path / "cpu.max").unlink()
    (tmp_path / "cpu").mkdir()
    (tmp_path / "cpu/cpu.cfs_quota_us").write_text("400000\n")
    (tmp_path / "cpu/cpu.cfs_period_us").write_text("100000\n")
    assert d.islemci_payi(str(tmp_path)) == 4

    def adimdaki():
        return d._run_step([sys.executable, "-c", "import os; print(os.environ.get('OMP_NUM_THREADS'))"], 30)[1]
    monkeypatch.delenv("OMP_NUM_THREADS", raising=False)
    monkeypatch.setattr(d, "islemci_payi", lambda: 8)
    assert adimdaki() == "8"
    monkeypatch.setattr(d, "islemci_payi", lambda: None)
    assert adimdaki() == "None"
    monkeypatch.setenv("OMP_NUM_THREADS", "3")
    monkeypatch.setattr(d, "islemci_payi", lambda: 8)
    assert adimdaki() == "3"                    # elle verilen ayar geçerli kalır


def test_eski_ara_dosyalar_silinir_videolar_kalir(tmp_path):
    d = _daemon()
    (tmp_path / "ara_x").mkdir()
    (tmp_path / "ara_x" / "parcalar.json").write_text("[]")
    (tmp_path / "ara_baskasinin").mkdir()
    (tmp_path / "ara_0x5t4fmc").mkdir()          # ilk parça bitmeden kapanan pod: parcalar.json yok
    (tmp_path / "ara_0x5t4fmc" / "tts_voxcpm2.json").write_text("{}")
    (tmp_path / "ara_1x5t4fmc_yeni").mkdir()
    for ad in ("otonom_chunk_x_00.mp4", "otonom_x_720p60.mp4", "otonom_chunk_yeni_00.mp4", "otonom_x_1798_gunluk.txt.gz"):
        (tmp_path / ad).touch()
    eski = time.time() - 8 * 86400
    for g in tmp_path.iterdir():
        if "yeni" not in g.name:
            os.utime(g, (eski, eski))
    assert d.eski_ara_dosyalari_sil(str(tmp_path)) == 4
    assert {g.name for g in tmp_path.iterdir()} == {"ara_baskasinin", "ara_1x5t4fmc_yeni", "otonom_x_720p60.mp4", "otonom_chunk_yeni_00.mp4"}


@pytest.fixture
def vds(tmp_path, monkeypatch):
    pytest.importorskip("fastapi")
    pytest.importorskip("httpx")
    from fastapi.testclient import TestClient

    def kur(anahtar="gizli"):
        monkeypatch.setenv("QUEUE_DB", str(tmp_path / "jobs.db"))
        monkeypatch.setenv("OUTPUT_DIR", str(tmp_path))
        monkeypatch.setenv("RUNPOD_API_KEY", anahtar)
        monkeypatch.setenv("RUNPOD_POD_ID", "pod1")
        for ad in ("VDS_API_KEY", "WEBHOOK_SECRET"):
            monkeypatch.delenv(ad, raising=False)
        spec = importlib.util.spec_from_file_location("vds_test", KOK / "docs/deploy/vds_server.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m, TestClient(m.app)
    (tmp_path / "otonom_a_720p60.mp4").write_bytes(b"video")
    (tmp_path / "film_b_720p60.mp4").write_bytes(b"film")
    (tmp_path / "tts_gizli.wav").write_bytes(b"x")
    return kur


def test_vds_anahtarsiz_kapali(vds):
    m, c = vds()
    assert c.get("/health").status_code == 200
    ana = c.get("/")
    assert ana.status_code == 200 and "otonom_a" not in ana.text
    assert c.get("/jobs").status_code == c.get("/status/x").status_code == 401
    assert c.post("/generate", json={"prompt": "x"}).status_code == 401
    assert c.get("/video/otonom_a_720p60.mp4").status_code == 401
    assert c.post("/webhook/job_done", json={"job_id": "x"}).status_code == 403
    assert c.get("/docs").status_code == c.get("/openapi.json").status_code == 404


def test_vds_anahtarla_calisir_izleme_kodu_yalniz_izletir(vds):
    m, c = vds()
    assert c.get("/jobs", headers={"x-mert-key": "gizli"}).status_code == 200
    k = m.izleme_kodu()
    assert f"/video/otonom_a_720p60.mp4?k={k}" in c.get(f"/?k={k}").text
    assert c.get(f"/video/otonom_a_720p60.mp4?k={k}").content == b"video"
    assert f"/video/film_b_720p60.mp4?k={k}" in c.get(f"/?k={k}").text       # birleştirilen film de poddan izlenir
    assert c.get(f"/video/film_b_720p60.mp4?k={k}").content == b"film"
    assert c.get(f"/video/tts_gizli.wav?k={k}").status_code == 404
    assert c.get(f"/video/..%2Fotonom_a_720p60.mp4?k={k}").status_code == 404
    assert c.get(f"/jobs?k={k}").status_code == 401


def test_vds_anahtar_tanimsizsa_acik_kalmaz(vds):
    _, c = vds(anahtar="")
    assert c.get("/jobs", headers={"x-mert-key": ""}).status_code == 401
    assert "otonom_a" not in c.get("/?k=").text
    assert c.get("/video/otonom_a_720p60.mp4?k=").status_code == 401


def test_web_sunucusu_sifre_kapisi(monkeypatch):
    pytest.importorskip("torch")
    pytest.importorskip("httpx")
    sys.path.insert(0, str(KOK / "video" / "runpod"))
    sm = pytest.importorskip("server_main")
    from fastapi import FastAPI
    from fastapi.testclient import TestClient
    app = FastAPI()
    app.add_middleware(sm.SifreKapisi)
    app.get("/")(lambda: "ic")
    app.get("/health")(lambda: "ok")
    monkeypatch.setenv("MERT_WEB_SIFRE", "s3")
    c = TestClient(app)
    assert c.get("/health").status_code == 200
    r = c.get("/")
    assert r.status_code == 401 and "Basic" in r.headers["www-authenticate"]
    assert c.get("/", auth=("mert", "yanlış")).status_code == 401
    assert c.get("/", auth=("mert", "s3")).status_code == 200
    ic = TestClient(app, client=("127.0.0.1", 1))
    assert ic.get("/").status_code == 200
    assert ic.get("/", headers={"cf-connecting-ip": "8.8.8.8"}).status_code == 401
    monkeypatch.delenv("MERT_WEB_SIFRE")
    assert c.get("/").status_code == 200


def test_start_betigi_loglari_internete_acmaz():
    assert "http.server" not in (KOK / "video/start_otonom.sh").read_text(encoding="utf-8")
