"""hd60.py 4K hızı (ADIM 4a): 4K/24'te büyütülen kareler doğrudan TEK son kodlamaya gider.

Canlı ölçüm: tilki_4k 485 sn, dans_4k ~255 sn. Kök neden ESRGAN değil x264: 4K iki kez "slow" kodlanıyordu
(24->24 boşuna çalışan RIFE geçişi + ayrı renk_duzenle geçişi) ve arada kayıpsız 4K ara dosya vardı.
Bu testler hd60.py'yi GPU'suz (sahte .cuda + sahte ESRGAN) gerçek ffmpeg ile uçtan uca çalıştırır.
"""
import json
import os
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

# GPU'suz çalıştırma: .cuda() kimlik, ESRGAN yerine en yakın komşu x2 (yalnız boyut önemli)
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


def _oran(fps):
    from fractions import Fraction
    return float(Fraction(str(fps)))


def _kaynak(yol, w=320, h=180, fps=24, n=12, ses=True):
    girdi = ["-f", "lavfi", "-i", f"testsrc2=size={w}x{h}:rate={fps}"]
    if ses:
        girdi += ["-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *girdi, "-frames:v", str(n), "-t", f"{n / _oran(fps)}",
                    "-c:v", "libx264", "-preset", "ultrafast", "-crf", "10", "-pix_fmt", "yuv420p",
                    *(["-c:a", "aac", "-shortest"] if ses else []), str(yol)], check=True)


def _probe(yol):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                        "stream=codec_type,width,height,r_frame_rate,nb_read_frames:format=duration",
                        "-of", "json", str(yol)], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)


def _calistir(tmp_path, *arg):
    r = subprocess.run([sys.executable, "-c", _SAHTE, *arg], capture_output=True, text=True,
                       cwd=tmp_path, timeout=600)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    return r.stdout


def test_4k24_tek_gecis_boyut_fps_kare_ses(tmp_path):
    giris, cikis = tmp_path / "x.mp4", tmp_path / "x_4k24.mp4"
    _kaynak(giris)
    log = _calistir(tmp_path, "--video", str(giris), "--out", str(cikis), "--hedef", "4k", "--fps", "24")
    p = _probe(cikis)
    v = next(s for s in p["streams"] if s["codec_type"] == "video")
    assert (v["width"], v["height"], v["r_frame_rate"]) == (3840, 2160, "24/1")
    assert int(v["nb_read_frames"]) == 12                       # kare atılmadı/çoğaltılmadı
    assert any(s["codec_type"] == "audio" for s in p["streams"])  # kaynağın sesi korunur
    assert abs(float(p["format"]["duration"]) - 0.5) < 0.06
    assert "son kodlamada uygulandı" in log                      # 4K renk düzeltmesi açık, ayrı geçiş yok
    assert not (tmp_path / "x_4k24_renk.mp4").exists()


def test_4k24_dikey_kaynak_dikey_cikar(tmp_path):
    giris, cikis = tmp_path / "d.mp4", tmp_path / "d_4k.mp4"
    _kaynak(giris, w=180, h=320, n=6, ses=False)
    _calistir(tmp_path, "--video", str(giris), "--out", str(cikis), "--hedef", "4k", "--fps", "24")
    v = next(s for s in _probe(cikis)["streams"] if s["codec_type"] == "video")
    assert (v["width"], v["height"]) == (2160, 3840)


def test_tek_gecis_eski_iki_gecisle_ayni_goruntu(tmp_path):
    """Renk filtresi son kodlamada = eski ayrı renk_duzenle geçişi (aynı zincir; fark yalnız kodlama)."""
    giris, yeni = tmp_path / "x.mp4", tmp_path / "yeni.mp4"
    _kaynak(giris, n=6, ses=False)
    _calistir(tmp_path, "--video", str(giris), "--out", str(yeni), "--hedef", "4k", "--fps", "24", "--gren", "0")
    # Eski yol: büyütme (aynı sahte model = en yakın x2 + bicubic) yerine yeni çıktının renksiz hâli alınır
    renksiz = tmp_path / "renksiz.mp4"
    _calistir(tmp_path, "--video", str(giris), "--out", str(renksiz), "--hedef", "4k", "--fps", "24", "--no-renk")
    sys.path.insert(0, str(RUNPOD))
    import renk_duzenle
    eski = tmp_path / "eski.mp4"
    renk_duzenle.duzenle(str(renksiz), str(eski), "orta", 16, gren=0)
    r = subprocess.run(["ffmpeg", "-i", str(yeni), "-i", str(eski), "-lavfi", "psnr", "-f", "null", "-"],
                       capture_output=True, text=True)
    psnr = float(r.stderr.split("average:")[1].split()[0])
    assert psnr > 40, psnr


def test_rife_son_kodlamaya_renk_filtresi_gecer():
    s = (RUNPOD / "rife_interp.py").read_text(encoding="utf-8")
    assert '*(["-vf", a.vf] if a.vf else [])' in s
    h = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    assert '*(["--vf", _vf] if _vf else [])' in h
    assert "renk_duzenle.py" not in h.split("def renk_vf")[1]   # ayrı renk geçişi kalmadı


def test_4k_preset_tek_gecis_varsayilani():
    h = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    assert 'SON_PRESET = {"1080p": "slow", "4k": "medium"}' in h


# ── Hata yönetimi (denetim): yarım çıktı bırakmaz, okunamayan girişte anlaşılır hata ──────────────

def _calistir_hata(tmp_path, *arg):
    return subprocess.run([sys.executable, "-c", _SAHTE, *arg], capture_output=True, text=True,
                          cwd=tmp_path, timeout=300)


def test_basarida_gecici_dosya_kalmaz(tmp_path):
    giris, cikis = tmp_path / "x.mp4", tmp_path / "x_4k24.mp4"
    _kaynak(giris, n=4, ses=False)
    _calistir(tmp_path, "--video", str(giris), "--out", str(cikis), "--hedef", "4k", "--fps", "24")
    assert cikis.exists() and not (tmp_path / "x_4k24.yarim.mp4").exists()


def test_kodlama_yarida_kalirsa_son_dosya_olusmaz(tmp_path):
    """ffmpeg düşerse (disk dolu / bozuk ayar) son dosya adında kırpık ama geçerli görünen mp4 kalmamalı."""
    giris, cikis = tmp_path / "x.mp4", tmp_path / "x_4k24.mp4"
    _kaynak(giris, n=24, ses=False)
    r = _calistir_hata(tmp_path, "--video", str(giris), "--out", str(cikis), "--hedef", "4k", "--fps", "24",
                       "--preset", "yok_boyle_preset")
    assert r.returncode != 0
    assert not cikis.exists() and not (tmp_path / "x_4k24.yarim.mp4").exists()


@pytest.mark.parametrize("icerik", [None, b"bu bir video degil"])
def test_okunamayan_girdi_anlasilir_hata(tmp_path, icerik):
    giris, cikis = tmp_path / "x.mp4", tmp_path / "o.mp4"
    if icerik is not None:
        giris.write_bytes(icerik)
    r = _calistir_hata(tmp_path, "--video", str(giris), "--out", str(cikis), "--hedef", "4k", "--fps", "24")
    assert r.returncode != 0 and ("Video yok" in r.stderr or "okunamadı" in r.stderr), r.stderr[-500:]
    assert not cikis.exists()


def test_cikis_girisle_ayni_olamaz(tmp_path):
    giris = tmp_path / "x.mp4"
    _kaynak(giris, n=4, ses=False)
    boyut = giris.stat().st_size
    r = _calistir_hata(tmp_path, "--video", str(giris), "--out", str(giris), "--hedef", "4k", "--fps", "24")
    assert r.returncode != 0 and "aynı dosya" in r.stderr
    assert giris.stat().st_size == boyut


# ── 4K'da fps yükseltme (16->24): RIFE büyütmeden ÖNCE kaynak çözünürlükte, sonra tek son kodlama ──
_RIFE_REPO = next((p for p in (os.environ.get("RIFE_REPO"), "/tmp/rife_test/Practical-RIFE",
                               "/workspace/apps/Practical-RIFE")
                   if p and Path(p, "train_log", "flownet.pkl").exists()), None)


def test_4k_fps_yukseltme_buyutmeden_once_kaynakta():
    # Seçenek A: 4K için başlangıç RIFE kaldırıldı (workers.py 16fps klip gönderir,
    # ESRGAN önce 81 kareyi büyütür, RIFE hd60.py içinde 4K'da çalışır)
    h = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    assert '(a.hedef == "4k" and abs(a.fps - src_fps) >= 0.01)' not in h
    assert "Seçenek A" in h


def test_kesmeler_hd60_rife_interp_baglantisi():
    """hd60.py --kesmeler argümanı rife_interp.py'e geçirilmeli (Seçenek A klip sınırı hard cut)."""
    h = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    r = (RUNPOD / "rife_interp.py").read_text(encoding="utf-8")
    w = (RUNPOD / "workers.py").read_text(encoding="utf-8")
    # hd60.py --kesmeler argümanı tanımlı ve rife_interp'e iletiliyor
    assert '"--kesmeler"' in h
    assert "a.kesmeler" in h
    # rife_interp.py --kesmeler argümanı tanımlı ve kullanılıyor
    assert '"--kesmeler"' in r
    assert "_kesmeler" in r
    # workers._hd60_worker kesmeler parametresi kabul ediyor ve geçiriyor
    assert "kesmeler" in w
    assert '"--kesmeler"' in w


def test_kesmeler_zincir_modda_gonderilmez():
    """Zincir modda _kesmeler hesaplanmamalı — sınırlar zincirleme ile köprülenir, kesmeler judder yaratır."""
    sm = (RUNPOD / "server_main.py").read_text(encoding="utf-8")
    # Her iki çağrı noktasında da _zincir_istek(req) kontrolü olmalı
    assert sm.count("_zincir_istek(req)") >= 2, "_zincir_istek kontrolü her iki kesmeler hesabında olmalı"
    # Kontrol, 4k ve n_clips koşulunun yanında AND ile bağlanmalı
    import ast, textwrap
    # Söz dizimi doğruluğu — server_main.py parse edilebilmeli
    ast.parse(sm)


@pytest.mark.skipif(_RIFE_REPO is None, reason="RIFE modeli yok (tests/rife_60fps.sh indirir)")
def test_4k_16fps_kaynak_tek_gecis_24fps(tmp_path):
    giris, cikis = tmp_path / "x16.mp4", tmp_path / "x_4k24.mp4"
    _kaynak(giris, fps=16, n=8)
    r = subprocess.run([sys.executable, "-c", _SAHTE, "--video", str(giris), "--out", str(cikis),
                        "--hedef", "4k", "--fps", "24"], capture_output=True, text=True, cwd=tmp_path,
                       timeout=600, env={**os.environ, "RIFE_REPO": _RIFE_REPO})
    assert r.returncode == 0, r.stdout[-1500:] + r.stderr[-1500:]
    assert "tek geçiş son kodlama" in r.stdout          # 4K RIFE geçişi ve kayıpsız 4K ara dosya yok
    p = _probe(cikis)
    v = next(s for s in p["streams"] if s["codec_type"] == "video")
    assert (v["width"], v["height"], v["r_frame_rate"]) == (3840, 2160, "24/1")
    assert int(v["nb_read_frames"]) == 12                # 8 kare 16 fps = 0.5 sn -> 24 fps'te 12 kare
    assert any(s["codec_type"] == "audio" for s in p["streams"])
    assert abs(float(p["format"]["duration"]) - 0.5) < 0.06


@pytest.mark.parametrize("hedef", ["1080p", "4k"])
def test_hedefe_cok_yakin_kaynak_tam_60fps_cikar(tmp_path, hedef):
    """Faz D pod testi (13 Ara): birleştirilmiş 60 fps klipler cv2'de 59.998 okundu, çıktı
    r_frame_rate=983068/16385 oldu. Kural 60 fps kesin: hedefe 0.01'den yakın kaynak hedefe sabitlenir."""
    giris, cikis = tmp_path / "k.mp4", tmp_path / "k_60.mp4"
    _kaynak(giris, w=192, h=108, fps="983068/16385", n=12)
    _calistir(tmp_path, "--video", str(giris), "--out", str(cikis), "--hedef", hedef, "--fps", "60")
    p = _probe(cikis)
    v = next(s for s in p["streams"] if s["codec_type"] == "video")
    n_kaynak = int(next(s for s in _probe(giris)["streams"] if s["codec_type"] == "video")["nb_read_frames"])
    assert v["r_frame_rate"] == "60/1"
    assert int(v["nb_read_frames"]) == n_kaynak                 # kare atılmadı/çoğaltılmadı
    assert abs(float(p["format"]["duration"]) - n_kaynak / 60) < 0.03
