"""FAZ I Madde 4: çoklu zamanlanmış sahne başlığı ("SABAH 08:00" -> "ÖĞLE 12:00"), her biri kendi
anında/süresince; hd60.py'nin tek NVENC son kodlama geçişine eklenir (fps kaybı yok). Ayrıca
server_main.py'nin sahne/klip sınırına kaydırma (_baslik_listesini_klibe_esle) ve API doğrulaması.
"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNPOD = ROOT / "video" / "runpod"
pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg yok")
pytest.importorskip("cv2")
pytest.importorskip("torch")

sys.path.insert(0, str(RUNPOD))
import shorts  # noqa: E402

_SAHTE = r"""
import sys, types, runpy, torch
torch.Tensor.cuda = lambda self, *a, **k: self
torch.nn.Module.cuda = lambda self, *a, **k: self
torch.cuda.empty_cache = lambda: None
class _X2(torch.nn.Module):
    def forward(self, x):
        return torch.nn.functional.interpolate(x.float(), scale_factor=2, mode="nearest")
class _Yukleyici:
    def load_from_file(self, yol):
        return _X2()
sys.modules["spandrel"] = types.SimpleNamespace(ModelLoader=_Yukleyici)
sys.argv = ["hd60.py"] + sys.argv[1:]
runpy.run_path(%r, run_name="__main__")
""" % str(RUNPOD / "hd60.py")


def _kaynak(yol, w=320, h=180, fps=24, n=12, ses=True):
    girdi = ["-f", "lavfi", "-i", f"testsrc2=size={w}x{h}:rate={fps}"]
    if ses:
        girdi += ["-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *girdi, "-frames:v", str(n), "-t", f"{n / fps}",
                    "-c:v", "libx264", "-preset", "ultrafast", "-crf", "10", "-pix_fmt", "yuv420p",
                    *(["-c:a", "aac", "-shortest"] if ses else []), str(yol)], check=True)


def _probe(yol):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height",
                        "-of", "json", str(yol)], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _calistir(tmp_path, *arg):
    r = subprocess.run([sys.executable, "-c", _SAHTE, *arg], capture_output=True, text=True,
                       cwd=tmp_path, timeout=600)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    return r.stdout


# --- shorts.build_ass: çoklu başlık (saf Python) --------------------------------------------

def test_build_ass_coklu_baslik_her_biri_kendi_zamaninda(tmp_path):
    ass = tmp_path / "a.ass"
    shorts.build_ass([], ass, 3, True, None, 3.0, "DejaVu Sans Bold", "sari", width=1080, height=1920,
                      titles=[(0.0, "SABAH 08:00", 3.0), (5.0, "ÖĞLE 12:00", 2.5)])
    t = ass.read_text(encoding="utf-8")
    assert t.count("Baslik,,0,0,0,,") == 2
    assert "SABAH 08:00" in t and "ÖĞLE 12:00" in t
    # ikinci başlığın başlangıcı birincininkinden sonra olmalı (ass_time biçimi saat:dk:sn.cs)
    ilk_satir = next(s for s in t.splitlines() if "SABAH 08:00" in s)
    ikinci_satir = next(s for s in t.splitlines() if "ÖĞLE 12:00" in s)
    assert ilk_satir.split(",")[1] == "0:00:00.00"
    assert ikinci_satir.split(",")[1] == "0:00:05.00"


def test_build_ass_titles_verilince_tekil_title_yok_sayilir(tmp_path):
    ass = tmp_path / "a.ass"
    shorts.build_ass([], ass, 3, True, "ESKİ TEKİL BAŞLIK", 3.0, "DejaVu Sans Bold", "sari",
                      titles=[(0.0, "YENİ LİSTE BAŞLIĞI", 2.0)])
    t = ass.read_text(encoding="utf-8")
    assert "YENİ LİSTE BAŞLIĞI" in t
    assert "ESKİ TEKİL BAŞLIK" not in t
    assert t.count("Baslik,,0,0,0,,") == 1


def test_build_ass_titles_bos_metin_atlanir(tmp_path):
    ass = tmp_path / "a.ass"
    shorts.build_ass([], ass, 3, True, None, 3.0, "DejaVu Sans Bold", "sari",
                      titles=[(0.0, "", 2.0), (1.0, None, 2.0), (2.0, "GERÇEK", 2.0)])
    t = ass.read_text(encoding="utf-8")
    assert t.count("Baslik,,0,0,0,,") == 1
    assert "GERÇEK" in t


# --- hd60.py uçtan uca: --baslik-listesi ------------------------------------------------------

def test_baslik_listesi_son_kodlamaya_girer(tmp_path):
    giris, cikis = tmp_path / "x.mp4", tmp_path / "x_4k24.mp4"
    _kaynak(giris, fps=24, n=8, ses=False)
    liste = json.dumps([[0.0, "SABAH 08:00", 1.0], [0.2, "ÖĞLE 12:00", 1.0]])
    log = _calistir(tmp_path, "--video", str(giris), "--out", str(cikis), "--hedef", "4k", "--fps", "24",
                    "--baslik-listesi", liste, "--baslik", "BU GORMEZ")
    assert "Başlık/altyazı ASS hazır" in log
    assert cikis.exists()
    p = _probe(cikis)
    v = next(s for s in p["streams"] if s["codec_type"] == "video")
    assert (v["width"], v["height"]) == (3840, 2160)
    assert not list(tmp_path.glob("*.ass"))


def test_baslik_listesi_yoksa_tekil_baslik_calisir(tmp_path):
    """--baslik-listesi verilmezse eski tek-başlık davranışı (geriye uyumluluk) bozulmamalı."""
    giris, cikis = tmp_path / "x.mp4", tmp_path / "x_4k24.mp4"
    _kaynak(giris, fps=24, n=8, ses=False)
    log = _calistir(tmp_path, "--video", str(giris), "--out", str(cikis), "--hedef", "4k", "--fps", "24",
                    "--baslik", "SABAH 08:00")
    assert "Başlık/altyazı ASS hazır" in log
    assert cikis.exists()


# --- server_main.py: klip sınırına kaydırma + API doğrulama -----------------------------------

RUNPOD_SRV = ROOT / "video" / "runpod"


@pytest.fixture
def sm(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD_SRV.parent))
    monkeypatch.syspath_prepend(str(RUNPOD_SRV))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui", "qc_kapisi"):
        sys.modules.pop(m, None)
    import server_main
    monkeypatch.setattr(server_main, "_PROMPT_PARSER_OK", False)
    return server_main


def test_baslik_listesi_klibe_kaydirilir(sm):
    """Sahne saniyesi (7) ile gerçek klip sınırı (5) farklıysa başlık klip sınırına kayar
    (bkz. _sfx_pencerelerini_klibe_esle ile aynı mantık)."""
    sahneler = [(0.0, 7.0, "sahne 1"), (7.0, 10.0, "sahne 2")]
    baslik_listesi = [[0.0, "SABAH 08:00", 3.0], [7.0, "ÖĞLE 12:00", 3.0]]
    # n_clips=2, secs_per_clip=5: klip0=[0,5), klip1=[5,10) -> sahne1 (0-7) her iki klibe de taşar
    # (>=%25 örtüşme), sahne2 (7-10) yalnız klip1'e düşer. Başlık 2'nin 7.0 sn'si klip1 sınırına (5.0) kayar.
    sonuc = sm._baslik_listesini_klibe_esle(baslik_listesi, sahneler, 2, 5.0)
    assert sonuc[0][0] == 0.0  # sahne1 -> klip0 (ilk eşleşen klip sınırı 0)
    assert sonuc[1][0] == 5.0  # sahne2 -> klip1 sınırı (5.0), ham sahne saniyesi (7.0) değil
    assert sonuc[0][1] == "SABAH 08:00" and sonuc[1][1] == "ÖĞLE 12:00"


def test_baslik_listesi_sahnesiz_degismez(sm):
    assert sm._baslik_listesini_klibe_esle([[1.0, "x", 2.0]], [], 2, 5.0) == [[1.0, "x", 2.0]]
    assert sm._baslik_listesini_klibe_esle(None, [(0.0, 1.0, "s")], 2, 5.0) is None


def test_baslik_listesi_api_dogrulama_gecerli(sm):
    r = sm.GenerateRequest(prompt="x", baslik_listesi=[[0.0, "SABAH", 3.0], [5.0, "ÖĞLE", 2.0]])
    sm._validate_generate_request(r)
    assert r.baslik_listesi == [[0.0, "SABAH", 3.0], [5.0, "ÖĞLE", 2.0]]


def test_baslik_listesi_api_dogrulama_gecersiz_sure_reddedilir(sm):
    from fastapi import HTTPException
    r = sm.GenerateRequest(prompt="x", baslik_listesi=[[0.0, "SABAH", 100.0]])
    with pytest.raises(HTTPException):
        sm._validate_generate_request(r)


def test_baslik_listesi_api_dogrulama_20den_fazla_reddedilir(sm):
    from fastapi import HTTPException
    r = sm.GenerateRequest(prompt="x", baslik_listesi=[[float(i), "x", 1.0] for i in range(21)])
    with pytest.raises(HTTPException):
        sm._validate_generate_request(r)


def test_baslik_listesi_api_dogrulama_bos_metin_reddedilir(sm):
    from fastapi import HTTPException
    r = sm.GenerateRequest(prompt="x", baslik_listesi=[[0.0, "   ", 2.0]])
    with pytest.raises(HTTPException):
        sm._validate_generate_request(r)


def test_baslik_listesi_varsayilan_none(sm):
    r = sm.GenerateRequest(prompt="x")
    sm._validate_generate_request(r)
    assert r.baslik_listesi is None
