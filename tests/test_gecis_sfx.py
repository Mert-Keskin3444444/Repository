"""Faz K M5: çok sahneli videoda her sahne kesim anına hafif geçiş SFX'i (whoosh). GPU'suz; gerçek ffmpeg."""
import importlib.util
import pathlib
import shutil
import subprocess
import sys

import numpy as np
import pytest

if not shutil.which("ffmpeg"):
    pytest.skip("ffmpeg yok", allow_module_level=True)

RUNPOD = pathlib.Path(__file__).resolve().parent.parent / "video" / "runpod"
SR = 48000


@pytest.fixture(scope="module")
def sm():
    spec = importlib.util.spec_from_file_location("sfx_miks", RUNPOD / "sfx_miks.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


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


def _rms(x):
    return float(np.sqrt(np.mean(np.square(x, dtype=np.float64))))


def test_gecis_sesi_ozellikleri(sm):
    w = sm.gecis_sesi()
    assert w.shape == (int(round(sm.GECIS_SN * SR)), 2)
    assert _rms(w) == pytest.approx(1.0, abs=0.01)
    assert np.abs(w[[0, -1]]).max() < 0.05                   # başı/sonu sıfıra iner: tık yok
    assert np.allclose(w, sm.gecis_sesi())                   # tohumlu: tekrarlanabilir
    # süpürme: ses kesmeye doğru hem yükselir hem tizleşir, soldan sağa geçer; sıradaki kesmede ters yöne
    orta = w.sum(1)
    dilim = [orta[int(a * len(w)):int((a + 0.2) * len(w))] for a in (0.2, 0.6)]
    assert _rms(dilim[1]) > 3 * _rms(dilim[0])
    assert _rms(np.diff(dilim[1])) / _rms(dilim[1]) > 1.3 * _rms(np.diff(dilim[0])) / _rms(dilim[0])
    yon = lambda a: _rms(a[:, 1]) / _rms(a[:, 0])
    n = len(w)
    for tohum, ters in ((76, 1), (77, -1)):
        v = sm.gecis_sesi(tohum=tohum)
        assert yon(v[:n // 3]) ** ters < 0.8 and yon(v[-n // 4:]) ** ters > 1.3


def test_gecis_izi_yer_ve_seviye(sm):
    n = 10 * SR
    ses = (0.1 * np.sin(2 * np.pi * 220 * np.arange(n) / SR)).astype(np.float32)
    iz = sm.gecis_izi(ses, n, [5.06], True)
    assert iz.shape == (n, 2)
    aktif = np.nonzero(np.abs(iz).max(1) > 1e-6)[0]
    assert aktif[0] / SR >= 5.06 - sm.GECIS_SN and aktif[-1] / SR <= 5.06 + sm.GECIS_SON
    zarf = np.convolve(np.abs(iz).sum(1), np.ones(480), "same")
    assert -0.12 < np.argmax(zarf) / SR - 5.06 < 0.02         # en güçlü an kesmenin hemen önünde
    beklenen = _rms(ses) * 10 ** (sm.GECIS_DB / 20)
    assert _rms(iz[aktif[0]:aktif[-1] + 1]) == pytest.approx(beklenen, rel=0.15)


def test_gecis_izi_gecersiz_anlari_atlar(sm):
    n = 4 * SR
    ses = np.zeros(n, np.float32)
    assert not np.any(sm.gecis_izi(ses, n, [0.0, 0.1, 3.95, 9.0], False))
    iki = sm.gecis_izi(ses, n, [1.0, 3.0], False)
    assert not np.allclose(iki[int(0.6 * SR):SR], iki[int(2.6 * SR):3 * SR], atol=1e-3)      # her kesmenin sesi başka
    iz = sm.gecis_izi(ses, n, [2.0, 2.0], False)             # tekrar eden an bir kez
    assert _rms(iz[iz != 0]) == pytest.approx(sm.GECIS_REF_RMS * 10 ** (sm.GECIS_DB / 20), rel=0.15)


def test_karistir_yalniz_gecisle_calisir(sm, tmp_path):
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=64x64:d=6:r=25",
                    "-f", "lavfi", "-i", "sine=f=220:d=6", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest", str(v)], check=True)
    sm.karistir(str(v), [], str(out), mmaudio=False, gecis_sn=[3.0])
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-f", "f32le", "-ar", "48000", "-ac", "1", "-"],
                       capture_output=True, check=True)
    x = np.frombuffer(r.stdout, np.float32)
    # whoosh penceresi (2.76-3.04 sn) yalnız-ton karışımından belirgin farklı (geniş bant gürültü eklendi)
    ton = np.sin(2 * np.pi * 220 * np.arange(len(x)) / SR)
    pen = slice(int(2.8 * SR), int(3.0 * SR))
    kalan = x[pen] - np.dot(x[pen], ton[pen]) / np.dot(ton[pen], ton[pen]) * ton[pen]
    disi = slice(int(1.0 * SR), int(1.2 * SR))
    kalan_disi = x[disi] - np.dot(x[disi], ton[disi]) / np.dot(ton[disi], ton[disi]) * ton[disi]
    assert _rms(kalan) > 3 * _rms(kalan_disi)


def test_main_gecis_tek_basina_olay_yok_hatasi_vermez(sm, monkeypatch, tmp_path):
    cagri = {}
    monkeypatch.setattr(sm, "karistir", lambda *a, **k: cagri.update(k))
    monkeypatch.setattr(sys, "argv", ["sfx_miks.py", "--video", "v", "--olaylar", "[]", "--out", "o",
                                      "--gecis", "5.06,8.1"])
    sm.main()
    assert cagri["gecis_sn"] == [5.06, 8.1]
    monkeypatch.setattr(sys, "argv", ["sfx_miks.py", "--video", "v", "--olaylar", "[]", "--out", "o"])
    with pytest.raises(SystemExit):
        sm.main()


def test_sunucu_gecis_anlari_sahne_sinirlarindan(srv, monkeypatch):
    spc = 5.0
    sahneler = [(0, 5, "a"), (5, 10, "b")]
    monkeypatch.delenv("MERT_GECIS_SFX", raising=False)
    assert srv._gecis_hesapla(sahneler, 2, spc) == [5.0]
    assert srv._gecis_hesapla(sahneler[:1], 1, spc) is None            # tek sahne: geçiş yok
    assert srv._gecis_hesapla([(0, 4, "a"), (4, 8, "b"), (8, 12, "c")], 3, spc) == [5.0, 10.0]
    monkeypatch.setenv("MERT_GECIS_SFX", "0")
    assert srv._gecis_hesapla(sahneler, 2, spc) is None


def test_sunucu_yalniz_gecisle_wan_bosaltilmaz(srv, monkeypatch, tmp_path):
    import asyncio
    import types
    cagri = []

    async def sahte(fn, *a):
        if fn is srv.workers._sfx_worker:
            cagri.append(a)
            (tmp_path / "x_sfx.mp4").write_bytes(b"x" * 100)
            return types.SimpleNamespace(returncode=0, stdout="", stderr="")
        cagri.append(("diger", fn.__name__))
        return fn(*a)

    monkeypatch.setattr(srv.workers, "_in_thread", sahte)
    monkeypatch.setattr(srv, "_GELISTIR_OK", False)
    monkeypatch.setattr(srv.state, "PIPE", object())
    monkeypatch.setattr(srv.state, "_GPU_LOCK", asyncio.Lock())
    (tmp_path / "x.mp4").write_bytes(b"v" * 100)
    yol, uyari = asyncio.run(srv._sfx_uygula(str(tmp_path / "x.mp4"), [], None, None, [5.06]))
    assert yol.endswith("_sfx.mp4")
    assert cagri[0][-1] == [5.06]                                   # geçiş anları işçiye iletildi
    assert not any(c[0] == "diger" for c in cagri)                  # Wan boşaltma/geri yükleme çağrılmadı


def test_isci_gecis_argumani(srv, monkeypatch, tmp_path):
    import types
    w = srv.workers
    cmd = {}
    betik = tmp_path / "sfx_miks.py"
    betik.write_text("")
    monkeypatch.setattr(w.config, "RUNPOD_DIR", str(tmp_path))
    monkeypatch.setattr(w.subprocess, "run", lambda c, **k: cmd.update(c=c) or types.SimpleNamespace(
        returncode=0, stdout="", stderr=""))
    w._sfx_worker("v.mp4", [], "o.mp4", None, None, [5.06, 8.1])
    assert cmd["c"][cmd["c"].index("--gecis") + 1] == "5.060,8.100"
    w._sfx_worker("v.mp4", [], "o.mp4")
    assert "--gecis" not in cmd["c"]
