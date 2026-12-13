"""Süre -> kare hesabı (pod testi 12 Ara "1 saniye" bulgusu). GPU'suz.

Pod testindeki ~1 sn video kodda bir latent hesap hatasından değil istekten çıktı: gövdede num_frames=81
vardı (böyle bir alan yok, artık 422) ve duration yoktu -> duration=0 -> tek klip frames=17 (~1 sn); varsayılan artık 5 sn.
duration=10 verilince 2 klip x 81 kare üretilir ve birleştirme 10 sn'ye (60 fps'te 600 kare) kesilir.

FAZ H Madde 4a (13 Ara, H2): zincir+RIFE+hd60+lipsync'teki kümülatif yuvarlama (_rife_plani'nin dahil
uç nokta örneklemesi) Faz F ölçümünde 10 sn istekte 602 kare/10.034 sn üretti (Y1 kanıtı). Teslimden
hemen önce workers._sure_kilitle_worker tek noktada tam hedef kare sayısına kilitler.
"""
import asyncio
import math
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("torch")
pytest.importorskip("fastapi")

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"
FFMPEG = shutil.which("ffmpeg") and shutil.which("ffprobe")


@pytest.fixture
def sm(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui", "qc_kapisi"):
        sys.modules.pop(m, None)
    import server_main
    monkeypatch.setattr(server_main.config, "OUTPUT_DIR", str(tmp_path / "out"))
    monkeypatch.setattr(server_main.state, "PIPE", object())
    monkeypatch.setattr(server_main.state, "_GPU_LOCK", asyncio.Lock(), raising=False)
    monkeypatch.setattr(server_main, "_PROMPT_PARSER_OK", False)
    return server_main


def _yakala(sm, monkeypatch, govde):
    gelen = {}

    async def uret(final_prompt, negative, w, h, clip_frames, n_clips, *a):
        gelen.update(clip_frames=clip_frames, n_clips=n_clips, actual_dur=a[-2])
        raise RuntimeError("yakalandı")

    monkeypatch.setattr(sm, "_uret_birlestir_vision", uret)
    from fastapi.testclient import TestClient
    c = TestClient(sm.app)
    r = c.post("/generate", json=govde)
    assert r.status_code == 500 and "yakalandı" in r.text
    return gelen


@pytest.mark.parametrize("sure", [5, 10, 20])
def test_duration_klip_ve_kare_sayisi(sm, monkeypatch, sure):
    g = _yakala(sm, monkeypatch, {"prompt": "karlı orman", "duration": sure, "resolution": "4k", "sfx_events": []})
    spc = (sm.config.MAX_FRAMES - 1) / 16  # klip başına saniye (81 kare @16 fps = 5 sn)
    assert g["clip_frames"] == sm.config.MAX_FRAMES == 81
    assert g["n_clips"] == math.ceil(sure / spc)
    assert g["n_clips"] * spc >= sure            # üretilen içerik istenen süreyi karşılar
    assert g["actual_dur"] == sure               # birleştirme bu süreye kesilir


def test_duration_verilmezse_varsayilan_5_sn(sm, monkeypatch):
    """duration unutulursa artık 5 sn (eskiden 0 -> tek 17 karelik klip, ~1 sn; pod testindeki çıktı)."""
    g = _yakala(sm, monkeypatch, {"prompt": "karlı orman", "sfx_events": []})
    assert (g["n_clips"], g["clip_frames"], g["actual_dur"]) == (1, 81, 5.0)


def test_yalniz_frames_verilirse_kare_modu_korunur(sm, monkeypatch):
    g = _yakala(sm, monkeypatch, {"prompt": "karlı orman", "frames": 33, "sfx_events": []})
    assert (g["n_clips"], g["clip_frames"], g["actual_dur"]) == (1, 33, 0.0)


def test_duration_sifir_acikca_kare_modu(sm, monkeypatch):
    g = _yakala(sm, monkeypatch, {"prompt": "karlı orman", "duration": 0, "sfx_events": []})
    assert (g["n_clips"], g["clip_frames"]) == (1, 17)


def test_birlestirme_10sn_60fps_600_kare(sm, monkeypatch, tmp_path):
    """Birleştirme süreyi kare sayısıyla keser: 10 sn @ 60 fps -> -frames:v 600."""
    w = sm.workers
    komutlar = []

    class _R:
        returncode = 0
        stderr = b""
        stdout = b""

    def kos(cmd, *a, **k):
        komutlar.append(list(cmd))
        if cmd and cmd[-1].endswith(".mp4"):
            Path(cmd[-1]).write_bytes(b"x")
        return _R()

    monkeypatch.setattr(w.subprocess, "run", kos)
    monkeypatch.setattr(w, "_video_fps", lambda yol: 60.0)  # RIFE sonrası klipler 60 fps
    Path(sm.config.OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
    klipler = []
    for i in range(2):
        p = tmp_path / f"k{i}.mp4"
        p.write_bytes(b"x")
        klipler.append(str(p))
    w._concat_and_postprocess_worker(klipler, [], str(tmp_path / "son.mp4"), 10.0, "ts", "u", "4k")
    birlestir = next(c for c in komutlar if "concat" in c)
    assert birlestir[birlestir.index("-frames:v") + 1] == "600"


def _testsrc_mp4(path: Path, n_kare: int, fps: int = 60) -> None:
    """lavfi testsrc ile tam n_kare karelik gerçek bir mp4 üretir (GPU yok, saf ffmpeg)."""
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi",
         "-i", f"testsrc=size=64x64:rate={fps}", "-frames:v", str(n_kare),
         "-c:v", "libx264", "-pix_fmt", "yuv420p", str(path)],
        check=True, capture_output=True,
    )


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg/ffprobe yok")
def test_sure_kilitle_worker_fazla_kareyi_tam_hedefe_kirpar(sm, tmp_path):
    """FAZ H Madde 4a: 602 kare/10 sn hedefte -> tam 600 kareye kırpılır (gerçek ffmpeg, GPU'suz kanıt)."""
    w = sm.workers
    kaynak = tmp_path / "ham.mp4"
    _testsrc_mp4(kaynak, 602, fps=60)
    assert w._video_frame_count(str(kaynak)) == 602

    sonuc = w._sure_kilitle_worker(str(kaynak), 10.0, 60)

    assert sonuc != str(kaynak)
    assert not kaynak.exists()                      # eski (kırpılmamış) dosya silindi
    assert w._video_frame_count(sonuc) == 600
    assert abs(w._video_duration(sonuc) - 10.0) < 0.05


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg/ffprobe yok")
def test_sure_kilitle_worker_hedef_altindaysa_dokunmaz(sm, tmp_path):
    """Kare sayısı hedefin altındaysa (üretim eksik kaldıysa) kilit dosyaya dokunmaz; QC bunu yakalar."""
    w = sm.workers
    kaynak = tmp_path / "ham.mp4"
    _testsrc_mp4(kaynak, 598, fps=60)

    sonuc = w._sure_kilitle_worker(str(kaynak), 10.0, 60)

    assert sonuc == str(kaynak)
    assert kaynak.exists()


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg/ffprobe yok")
def test_sure_kilitle_worker_tam_hedefteyse_dokunmaz(sm, tmp_path):
    kaynak = tmp_path / "ham.mp4"
    _testsrc_mp4(kaynak, 600, fps=60)
    w = sm.workers

    sonuc = w._sure_kilitle_worker(str(kaynak), 10.0, 60)

    assert sonuc == str(kaynak)
    assert kaynak.exists()


def test_sure_kilitle_worker_cagri_qc_oncesi_sync_generate(sm, monkeypatch):
    """Sync /generate: _sure_kilitle_worker, _apply_qc'den ÖNCE actual_dur ve uretim_fps ile çağrılır."""
    sirali = []

    async def sahte_vision(final_prompt, negative, w, h, clip_frames, n_clips, *a):
        return "yol.mp4", {"pass": True}

    monkeypatch.setattr(sm, "_uret_birlestir_vision", sahte_vision)

    orijinal_in_thread = sm.workers._in_thread

    async def sahte_in_thread(fn, *args, **kwargs):
        if fn is sm.workers._sure_kilitle_worker:
            path, hedef_sure, fps = args
            sirali.append(("kilit", path, hedef_sure, fps))
            return path
        return await orijinal_in_thread(fn, *args, **kwargs)

    monkeypatch.setattr(sm.workers, "_in_thread", sahte_in_thread)

    async def sahte_qc(path, actual_dur, resolution, **kw):
        sirali.append(("qc", path, actual_dur))
        return {}

    monkeypatch.setattr(sm, "_apply_qc", sahte_qc)
    monkeypatch.setattr(sm.os.path, "isfile", lambda p: True)
    monkeypatch.setattr(sm.os.path, "getsize", lambda p: 1)

    from fastapi.testclient import TestClient
    c = TestClient(sm.app)
    # Dosya gerçekte yok (FileResponse 500/istisna verebilir); test yalnız kilit/QC çağrı sırasını doğrular.
    try:
        c.post("/generate", json={"prompt": "orman", "duration": 10, "resolution": "720p", "sfx_events": []})
    except Exception:
        pass

    assert [s[0] for s in sirali].count("kilit") == 1 and [s[0] for s in sirali].count("qc") == 1
    etiketler = [s[0] for s in sirali]
    assert etiketler.index("kilit") < etiketler.index("qc")
    kilit = next(s for s in sirali if s[0] == "kilit")
    assert kilit[2] == 10.0 and kilit[3] == 60
