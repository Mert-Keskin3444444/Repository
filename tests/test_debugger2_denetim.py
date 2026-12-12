"""H2 denetimi: workers.py + server_main.py (güvenlik, dosya sızıntıları, birleştirme süresi, ara kodlama).

GPU'suz. ffmpeg gereken testler ffmpeg yoksa atlanır.
"""
import asyncio
import io
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("torch")
pytest.importorskip("PIL")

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
    os.makedirs(tmp_path / "out", exist_ok=True)
    return server_main


@pytest.fixture
def w(sm):
    return sm.workers


# --- güvenlik: ses referansı -------------------------------------------------------------------

def test_ses_ref_yol_asimi_ve_mutlak_yol_reddedilir(sm, monkeypatch, tmp_path):
    sesler = tmp_path / "sesler"
    sesler.mkdir()
    (sesler / "mert.wav").write_bytes(b"RIFF")
    gizli = tmp_path / "gizli.wav"
    gizli.write_bytes(b"RIFF")
    monkeypatch.setattr(sm.config, "SES_KLASORU", str(sesler))
    monkeypatch.setattr(sm.config, "VOICE_REFS", {})
    assert sm._resolve_voice_ref("mert") == os.path.realpath(sesler / "mert.wav")
    assert sm._resolve_voice_ref(str(gizli)) is None          # eskiden mutlak yol kabul ediliyordu
    assert sm._resolve_voice_ref(str(gizli)[:-4]) is None
    assert sm._resolve_voice_ref("../gizli") is None          # eskiden sesler/../gizli.wav okunuyordu
    assert sm._resolve_voice_ref("/etc/passwd") is None


def test_ses_ref_klasor_disina_sembolik_bag_reddedilir(sm, monkeypatch, tmp_path):
    sesler = tmp_path / "sesler"
    sesler.mkdir()
    gizli = tmp_path / "gizli.wav"
    gizli.write_bytes(b"RIFF")
    os.symlink(gizli, sesler / "kacak.wav")
    monkeypatch.setattr(sm.config, "SES_KLASORU", str(sesler))
    monkeypatch.setattr(sm.config, "VOICE_REFS", {})
    assert sm._resolve_voice_ref("kacak") is None


def test_tts_gecersiz_motor_ve_dil_400(sm):
    for kw in ({"motor": "rm -rf"}, {"lang": "../x"}, {"lang": ""}):
        req = sm.TTSRequest(text="merhaba", **kw)
        with pytest.raises(sm.HTTPException) as e:
            asyncio.run(sm.tts(req))
        assert e.value.status_code == 400


def test_generate_konusmada_gecersiz_motor_400(sm):
    req = sm.GenerateRequest(prompt="bir kedi", motor="yok")
    with pytest.raises(sm.HTTPException) as e:
        sm._validate_generate_request(req)
    assert e.value.status_code == 400


# --- yükleme sınırı ------------------------------------------------------------------------------

class _SahteYukleme:
    def __init__(self, veri: bytes):
        self._b = io.BytesIO(veri)
        self.okunan = 0

    async def read(self, n=-1):
        parca = self._b.read(n)
        self.okunan += len(parca)
        return parca


def test_yukleme_sinirda_kesilir(sm):
    y = _SahteYukleme(b"x" * (5 << 20))
    with pytest.raises(sm.HTTPException) as e:
        asyncio.run(sm._yukleme_oku(y, 2 << 20, "büyük"))
    assert e.value.status_code == 413
    assert y.okunan <= (3 << 20)  # tamamı belleğe alınmadı
    assert asyncio.run(sm._yukleme_oku(_SahteYukleme(b"abc"), 10, "x")) == b"abc"


def test_lipsync_istisnada_girdi_dosyalari_silinir(sm, monkeypatch, tmp_path):
    gercek = os.path.exists
    monkeypatch.setattr(os.path, "exists",
                        lambda p: True if ("LatentSync" in str(p) or str(p).endswith("lipsync.sh")) else gercek(p))
    monkeypatch.setattr(sm.state, "PIPE", None)
    monkeypatch.setattr(sm.state, "_PIPE_RELOAD_FAILED", False)
    monkeypatch.setattr(sm.state, "_MODEL_LOADING", False)
    monkeypatch.setattr(sm.state, "_GPU_LOCK", asyncio.Lock())

    def patla(*a):
        raise RuntimeError("bash yok")

    monkeypatch.setattr(sm.workers, "_lipsync_worker", patla)
    with pytest.raises(RuntimeError):
        asyncio.run(sm.lipsync(video=_SahteYukleme(b"v"), audio=_SahteYukleme(b"a")))
    assert os.listdir(sm.config.OUTPUT_DIR) == []


# --- birleştirme ---------------------------------------------------------------------------------

def _klip(yol, sn, fps=60):
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"testsrc=s=128x96:r={fps}:d={sn}",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(yol)], check=True)


def _kare_sayisi(yol):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                        "-show_entries", "stream=nb_read_frames", "-of", "default=nw=1:nk=1", str(yol)],
                       capture_output=True, text=True, check=True)
    return int(r.stdout.strip())


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg yok")
def test_birlestirme_suresi_kare_tam_ve_tirnakli_yol(w, tmp_path):
    d = tmp_path / "mert'in klasörü"
    d.mkdir()
    a, b = d / "a.mp4", d / "b.mp4"
    _klip(a, 3.5)
    _klip(b, 3.5)
    cikis = tmp_path / "out" / "son.mp4"
    w._concat_and_postprocess_worker([str(a), str(b)], [], str(cikis), 6.0, "ts", "uid", "720p")
    # "-t 6 -c copy" 362 kare / 6.033 s veriyordu
    assert _kare_sayisi(cikis) == 360
    assert not a.exists() and not b.exists()
    assert not list((tmp_path / "out").glob("*_list.txt"))


def test_birlestirme_hatasinda_ara_dosyalar_silinir(w, tmp_path, monkeypatch):
    a, b = tmp_path / "a.mp4", tmp_path / "b.mp4"
    a.write_bytes(b"x")
    b.write_bytes(b"x")

    def calistir(cmd, **k):
        if cmd[0] == "ffmpeg":
            Path(cmd[-1]).write_bytes(b"yarim")
            raise subprocess.CalledProcessError(1, cmd, stderr=b"bozuk")
        return subprocess.CompletedProcess(cmd, 0, "60/1", "")

    monkeypatch.setattr(w.subprocess, "run", calistir)
    cikis = tmp_path / "out" / "son.mp4"
    with pytest.raises(RuntimeError):
        w._concat_and_postprocess_worker([str(a), str(b)], [], str(cikis), 6.0, "ts", "uid", "720p")
    assert not a.exists() and not b.exists() and not cikis.exists()
    assert not list((tmp_path / "out").iterdir())


def test_concat_satiri_tirnak_kacirir(w):
    assert w._concat_satiri("/a/b'c.mp4") == "file '/a/b'\\''c.mp4'\n"


# --- RIFE geri dönüşü ----------------------------------------------------------------------------

def test_subprocess_rife_hedef_fps_tek_gecis(w, monkeypatch, tmp_path):
    cagri = []

    def calistir(cmd, **k):
        cagri.append(cmd)
        Path(cmd[cmd.index("--out") + 1]).write_bytes(b"x")
        return subprocess.CompletedProcess(cmd, 0, b"", b"")

    monkeypatch.setattr(w.subprocess, "run", calistir)
    monkeypatch.setattr(w.config, "RIFE_SCRIPT", __file__)
    hedef = tmp_path / "c_60fps.mp4"
    assert w._rife_to_60("raw.mp4", "c_32.mp4", str(hedef), dst_fps=24)
    assert len(cagri) == 1  # eskiden 2x RIFE + ffmpeg fps=60 (kare tekrarı)
    cmd = cagri[0]
    assert cmd[cmd.index("--fps") + 1] == "24"
    assert cmd[cmd.index("--crf") + 1] == w.ARA_CRF
    assert "--multi" not in cmd


def test_rife_yoksa_klip_yine_hedef_fpste(w, monkeypatch, tmp_path):
    monkeypatch.setattr(w.config, "OUTPUT_DIR", str(tmp_path))
    monkeypatch.setattr(w, "_clip_to_60fps", lambda *a, **k: False)
    monkeypatch.setattr(w, "_frames_to_mp4_pipe", lambda k, yol, a, b: Path(yol).write_bytes(b"raw"))
    monkeypatch.setattr(w, "_rife_to_60", lambda *a, **k: False)
    fpsler = []
    monkeypatch.setattr(w, "_fps_kopyala", lambda gir, cik, fps, **k: (fpsler.append(fps), Path(cik).write_bytes(b"x")))
    yollar, ara = [], []
    w._klip_yaz([], 0, 1, "ts", "u", 32, 16, 24, yollar, ara)
    assert fpsler == [24]  # eskiden 16 fps ham klip olduğu gibi taşınıyordu (concat'ta fps karışır)
    assert yollar == [str(tmp_path / "wan_ts_u_c0_60fps.mp4")]


def test_ara_kodlama_kalitesi(w, monkeypatch, tmp_path):
    cagri = []

    class _Popen:
        def __init__(self, cmd, **k):
            cagri.append(cmd)
            self.stdin = io.BytesIO()

        def wait(self):
            return 0

    monkeypatch.setattr(w.subprocess, "Popen", _Popen)
    w._frames_to_mp4_pipe([np.zeros((4, 4, 3), np.uint8)], str(tmp_path / "x.mp4"), 4, 4)
    cmd = cagri[0]
    assert cmd[cmd.index("-crf") + 1] == w.ARA_CRF == "12"
    assert cmd[cmd.index("-preset") + 1] == w.ARA_PRESET


# --- üretim istisnasında klip sızıntısı ----------------------------------------------------------

def test_uretim_patlarsa_onceki_klipler_silinir(w, monkeypatch, tmp_path):
    monkeypatch.setattr(w.config, "OUTPUT_DIR", str(tmp_path))
    monkeypatch.setattr(w.torch.cuda, "empty_cache", lambda: None)
    monkeypatch.setattr(w.state, "PIPE", object(), raising=False)
    monkeypatch.setattr(w.state, "PIPE_IS_I2V", False, raising=False)
    monkeypatch.setattr(w.state, "ACTIVE_MODEL", "Wan-AI/Wan2.1-T2V-14B-Diffusers", raising=False)
    monkeypatch.setattr(w.state, "USING_LORA", False, raising=False)
    monkeypatch.setattr(w.hizlandir, "metin_kodla", lambda pipe, p, n, cfg_var=False: {"prompt": p})
    sayac = {"n": 0}

    def calistir(pipe, kw, vae_turu="tam"):
        sayac["n"] += 1
        if sayac["n"] == 3:
            raise RuntimeError("CUDA out of memory")
        return [np.zeros((16, 32, 3), np.uint8)] * kw["num_frames"]

    monkeypatch.setattr(w.hizlandir, "calistir", calistir)
    monkeypatch.setattr(w, "_clip_to_60fps", lambda fr, yol, *a, **k: (Path(yol).write_bytes(b"x"), True)[1])
    with pytest.raises(RuntimeError):
        w._generate_clips_worker("p", "n", 32, 16, 5, 4, 4, 1.0, 1, "ts", "u")
    assert sayac["n"] == 3
    assert list(tmp_path.glob("*.mp4")) == []  # klip 1 ve 2 silindi


# --- QC kapısı: ses ölçümü görüntüyü çözmez ---------------------------------------------------------

@pytest.mark.skipif(not FFMPEG, reason="ffmpeg yok")
def test_qc_ses_olcumu_goruntu_cozmez_sonuc_ayni(sm, tmp_path, monkeypatch):
    import qc_kapisi
    v = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=320x240:r=30:d=3",
                    "-f", "lavfi", "-i", "sine=f=440:d=3", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", str(v)], check=True)
    gercek = qc_kapisi._run
    komutlar = []

    def izle(cmd, timeout=25):
        komutlar.append(cmd)
        return gercek(cmd, timeout)

    monkeypatch.setattr(qc_kapisi, "_run", izle)
    yeni = qc_kapisi.check_audio(str(v), dict(qc_kapisi.DEFAULT_THRESHOLDS), audio_bekleniyor=True)
    ff = next(c for c in komutlar if c[0] == "ffmpeg")
    assert "-vn" in ff
    # aynı ölçüm görüntü çözülerek (eski komut) yapılınca sonuç değişmemeli
    eski_cmd = [x for x in ff if x != "-vn"]
    _, stderr, _ = gercek(eski_cmd, 25)
    import re as _re
    eski_i = float(_re.search(r'"input_i" : "(-?[\d.]+)"', stderr).group(1))
    assert yeni["has_audio"] and yeni["integrated_lufs"] == round(eski_i, 1)
