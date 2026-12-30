"""hd60.py 4K hızı (ADIM 4a): 4K/24'te büyütülen kareler doğrudan TEK son kodlamaya gider.

Canlı ölçüm: tilki_4k 485 sn, dans_4k ~255 sn. Kök neden ESRGAN değil x264: 4K iki kez "slow" kodlanıyordu
(24->24 boşuna çalışan RIFE geçişi + ayrı renk_duzenle geçişi) ve arada kayıpsız 4K ara dosya vardı.
Bu testler hd60.py'yi GPU'suz (sahte .cuda + sahte ESRGAN) gerçek ffmpeg ile uçtan uca çalıştırır.
"""
import json
import os
import re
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
    def __init__(self):
        super().__init__()
        self.conv = torch.nn.Conv2d(3, 3, 3)
    def forward(self, x):
        assert self.conv.weight.is_contiguous(memory_format=torch.channels_last)    # GPU'da %%39 hızlı düzen
        return torch.nn.functional.interpolate(x.float(), scale_factor=2, mode="nearest")
class _Tanim:                       # spandrel'in ImageModelDescriptor'ı: nn.Module değildir, ağ .model'dedir
    def __init__(self):
        self.model = _X2()
    def __call__(self, x):
        return self.model(x)
    cuda = eval = half = lambda self, *a: self
class _Yukleyici:
    def load_from_file(self, yol):
        return _Tanim()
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


def test_uzun_adim_ilerlemesini_yazar(tmp_path, monkeypatch):
    giris = tmp_path / "x.mp4"
    _kaynak(giris, n=24, ses=False)
    monkeypatch.setenv("MERT_ILERLEME_SN", "0")
    log = _calistir(tmp_path, "--video", str(giris), "--out", str(tmp_path / "y.mp4"), "--hedef", "1080p", "--fps", "24")
    yuzdeler = [int(x) for x in re.findall(r"^ILERLEME=1/2 60 fps: %(\d+) bitti", log, re.M)]
    assert yuzdeler == [33, 66]             # 8'erli partiler; biten iş için haber yok


def test_yuz_netlestirme_calismazsa_video_yine_cikar(tmp_path, monkeypatch):
    monkeypatch.setenv("MERT_YUZ_KLASOR", "/dev/null/yok")      # ağırlık inemiyor
    giris, cikis = tmp_path / "x.mp4", tmp_path / "x_4k24.mp4"
    _kaynak(giris, n=6, ses=False)
    log = _calistir(tmp_path, "--video", str(giris), "--out", str(cikis), "--hedef", "4k", "--fps", "24", "--yuz-net")
    assert "Yüz netleştirme atlandı" in log and "YUZ_NET=-1" in log[-700:] and cikis.exists()


def test_yuz_yerine_konurken_hata_buyutmeyi_dusurmez(tmp_path):
    """Yüz eki ESRGAN'ın içinde çalışır: orada düşerse video yalnız RIFE ile yumuşak çıkardı."""
    (tmp_path / "sahte").mkdir()
    (tmp_path / "sahte" / "yuz_netlik.py").write_text(
        "kesme_tasi = None\nclass YuzNet:\n    kare = 6\n    def __init__(self, *a): pass\n"
        "    def yerine_koy(self, y, ilk): raise RuntimeError('kart belleği')\n", encoding="utf-8")
    giris, cikis = tmp_path / "x.mp4", tmp_path / "x_4k24.mp4"
    _kaynak(giris, n=12, ses=False)
    r = subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {str(tmp_path / 'sahte')!r}); import yuz_netlik\n" + _SAHTE,
                        "--video", str(giris), "--out", str(cikis), "--hedef", "4k", "--fps", "24", "--yuz-net"],
                       capture_output=True, text=True, cwd=tmp_path, timeout=600)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    assert r.stdout.count("[!] Yüz netleştirme") == 1                                   # bir kez yazar, kalan kareler yüzsüz
    son = r.stdout[-700:]                                                               # neden ve süreler üretimin gördüğü sonda da var
    assert "YUZ_NET=-1" in son and "ATLANAN=Yüz netleştirme 0. karede bırakıldı: RuntimeError kart belleği\n" in son and "\nADIM_SN=" in son
    assert int(next(s for s in _probe(cikis)["streams"] if s["codec_type"] == "video")["nb_read_frames"]) == 12


def test_hareket_netlestirme_calismazsa_video_yine_cikar(tmp_path, monkeypatch):
    monkeypatch.setenv("MERT_YUZ_KLASOR", "/dev/null/yok")      # ağırlık inemiyor
    giris, cikis = tmp_path / "x.mp4", tmp_path / "x_4k24.mp4"
    _kaynak(giris, n=6, ses=False)
    log = _calistir(tmp_path, "--video", str(giris), "--out", str(cikis), "--hedef", "4k", "--fps", "24", "--hareket-net")
    assert "Hareket netleştirme atlandı" in log and cikis.exists()
    assert "HAREKET_NET=-1,0" in log[-700:]                       # üretim çıktının yalnız sonunu görür


def test_netlestirilen_kareler_buyutulur_ses_asil_videodan_gelir(tmp_path):
    (tmp_path / "sahte").mkdir()
    (tmp_path / "sahte" / "hareket_netlik.py").write_text(
        "import subprocess\ndef netlestir(video, cikti, kesmeler):\n    assert kesmeler == [4]\n"
        "    subprocess.run(['ffmpeg', '-v', 'error', '-i', video, '-an', '-vf', 'negate', '-c:v', 'ffv1', '-pix_fmt', 'bgr0', cikti], check=True)\n"
        "    return 12, 1\n", encoding="utf-8")
    import cv2
    giris, kare = tmp_path / "x.mp4", {}
    _kaynak(giris)
    for ad, ek in (("asil", []), ("net", ["--hareket-net"])):
        cikis = tmp_path / f"{ad}.mp4"
        r = subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {str(tmp_path / 'sahte')!r}); import hareket_netlik\n" + _SAHTE,
                            "--video", str(giris), "--out", str(cikis), "--hedef", "720p", "--fps", "24", "--kesmeler", "4", *ek],
                           capture_output=True, text=True, cwd=tmp_path, timeout=600)
        assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
        assert any(s["codec_type"] == "audio" for s in _probe(cikis)["streams"])
        kare[ad] = cv2.VideoCapture(str(cikis)).read()[1].astype(int)
    assert "HAREKET_NET=12,1" in r.stdout[-700:]
    assert abs(kare["asil"] + kare["net"] - 255).mean() < 6     # büyütülen, netleştirilmiş (burada ters çevrilmiş) karedir


def test_yeniden_cizilen_yerlerin_klasoru_netlestirmeye_gecer(tmp_path):
    (tmp_path / "sahte").mkdir()
    (tmp_path / "sahte" / "hareket_netlik.py").write_text(
        "def netlestir(video, cikti, kesmeler, yama=None):\n    print('YAMA', yama)\n    return 0, 0\n", encoding="utf-8")
    giris = tmp_path / "x.mp4"
    _kaynak(giris, n=6, ses=False)
    for ek, beklenen in ((["--hizli-yama", "/a/hizli"], "YAMA /a/hizli"), ([], "YAMA None")):
        r = subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {str(tmp_path / 'sahte')!r}); import hareket_netlik\n" + _SAHTE,
                            "--video", str(giris), "--out", str(tmp_path / "y.mp4"), "--hedef", "720p", "--fps", "24", "--hareket-net", *ek],
                           capture_output=True, text=True, cwd=tmp_path, timeout=600)
        assert r.returncode == 0 and beklenen in r.stdout, r.stdout[-2000:] + r.stderr[-2000:]


def test_cizilen_doku_buyutulmus_kareye_islenir_bozuk_plan_videoyu_dusurmez(tmp_path, monkeypatch):
    import cv2
    import numpy as np
    sys.path.insert(0, str(RUNPOD))
    import doku_tazele
    monkeypatch.setattr(doku_tazele, "_yuz_bulucu", lambda: lambda k, esik: [])       # YuNet dosyası testte inmez
    giris, plan = tmp_path / "x.mp4", tmp_path / "plan"
    _kaynak(giris, n=6, ses=False)
    assert doku_tazele.planla(str(giris), str(plan)) >= 2
    desen = (np.random.default_rng(0).normal(0, 1, (720, 1280, 1)) * 40).astype(int)
    for g in plan.glob("g_*.png"):
        cv2.imwrite(str(plan / g.name.replace("g_", "o_")), (cv2.imread(str(g)) + desen).clip(0, 255).astype(np.uint8))
    (tmp_path / "bozuk").mkdir()
    ince = {}
    for ad, beklenen in (("plan", "DOKU=6"), ("bozuk", "DOKU=-1")):
        cikis = tmp_path / f"{ad}.mp4"
        r = subprocess.run([sys.executable, "-c", f"import sys; sys.path.insert(0, {str(RUNPOD)!r}); import doku_tazele; doku_tazele.yeni_yuz_bulan = lambda: None\n" + _SAHTE,
                            "--video", str(giris), "--out", str(cikis), "--hedef", "720p", "--fps", "24", "--doku", str(tmp_path / ad)],
                           capture_output=True, text=True, cwd=tmp_path, timeout=600)
        assert r.returncode == 0 and beklenen in r.stdout[-700:], r.stdout[-2000:] + r.stderr[-2000:]
        k = cv2.VideoCapture(str(cikis)).read()[1].astype(np.float32)
        ince[ad] = float(np.abs(k - cv2.GaussianBlur(k, (0, 0), 2)).mean())
    assert ince["plan"] > 1.5 * ince["bozuk"]


def test_4k_60_fps_videoda_da_doku_islenir(tmp_path, monkeypatch):
    """Çizimler kaynağın karelerine bağlıdır: 4K'da ara kareler önce üretilince insanlar boyalı tenle, portresinden kayan yüzle kalıyordu."""
    import cv2
    sys.path.insert(0, str(RUNPOD))
    import doku_tazele
    monkeypatch.setattr(doku_tazele, "_yuz_bulucu", lambda: lambda k, esik: [])
    giris, plan = tmp_path / "x.mp4", tmp_path / "plan"
    _kaynak(giris, n=4, ses=False)
    assert doku_tazele.planla(str(giris), str(plan)) >= 2
    for g in plan.glob("g_*.png"):
        cv2.imwrite(str(plan / g.name.replace("g_", "o_")), cv2.imread(str(g)))
    rife = tmp_path / "rife.py"                                               # ara kare ağının yerine: gelen kareleri sayar
    rife.write_text("import sys\nn = len(sys.stdin.buffer.read())\nopen(sys.argv[sys.argv.index('--out') + 1], 'w').write('x')\n"
                    "print('RIFE', n / (3840 * 2160 * 3), *sys.argv, flush=True)\n")
    yonelt = (f"import sys, subprocess\nsys.path.insert(0, {str(RUNPOD)!r})\nimport doku_tazele\ndoku_tazele.yeni_yuz_bulan = lambda: None\nasil = subprocess.Popen\n"
              f"class Popen(asil):\n    def __init__(self, k, *a, **e):\n        super().__init__([{str(rife)!r} if 'rife_interp' in str(x) else x for x in k], *a, **e)\n"
              "subprocess.Popen = Popen\n")
    r = subprocess.run([sys.executable, "-c", yonelt + _SAHTE, "--video", str(giris), "--out", str(tmp_path / "y.mp4"), "--hedef", "4k", "--fps", "60",
                        "--doku", str(plan)], capture_output=True, text=True, cwd=tmp_path, timeout=600)
    komut = next((x for x in r.stdout.splitlines() if x.startswith("RIFE")), r.stdout + r.stderr)
    assert komut.startswith("RIFE 4.0 ") and "--ham 3840x2160" in komut and "--fps 60" in komut and "DOKU=4,0" in r.stdout, r.stdout + r.stderr


def test_netlestirilen_etiketsiz_kopya_once_rife_giderse_rengi_kaymaz(tmp_path):
    """Kopya etiketsiz RGB'dir: büyütmeden önceki RIFE'a asıl videonun matrisi verilmezse kareler koyulaşıp yeşile kayar."""
    (tmp_path / "sahte").mkdir()
    (tmp_path / "sahte" / "hareket_netlik.py").write_text("def netlestir(video, cikti, kesmeler):\n    return 12, 0\n", encoding="utf-8")
    giris = tmp_path / "x.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=320x180:rate=24", "-frames:v", "12", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", str(giris)], check=True)
    dur = ("import subprocess, sys\nasil = subprocess.run\ndef kos(k, *a, **e):\n    if any('rife_interp' in str(x) for x in k):\n"
           "        print('RIFE', *k); sys.exit(0)\n    return asil(k, *a, **e)\nsubprocess.run = kos\n")
    r = subprocess.run([sys.executable, "-c", f"{dur}sys.path.insert(0, {str(tmp_path / 'sahte')!r}); import hareket_netlik\n" + _SAHTE, "--video",
                        str(giris), "--out", str(tmp_path / "y.mp4"), "--hedef", "4k", "--fps", "60", "--hareket-net"],
                       capture_output=True, text=True, cwd=tmp_path, timeout=600)
    komut = next((x for x in r.stdout.splitlines() if x.startswith("RIFE")), r.stdout + r.stderr)
    assert "net.mkv" in komut and "--matris bt709" in komut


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
    assert 'vf = ",".join(filter(None, [a.vf, renk_vf]))' in s and '*(["-vf", vf] if vf else [])' in s
    h = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    assert '*(["--vf", vf] if vf else [])' in h
    assert "renk_duzenle.py" not in h.split("def renk_vf")[1]   # ayrı renk geçişi kalmadı


def test_borudan_gelen_kareler_dosyadan_okunanla_ayni_videoyu_verir(tmp_path):
    """1080p60'ta büyütülen kareler ara dosyaya yazılmaz, ham olarak RIFE'ın standart girdisine akar."""
    import cv2
    import torch
    model = tmp_path / "rife" / "train_log"
    model.mkdir(parents=True)
    torch.save({}, model / "flownet.pkl")
    (model / "IFNet_HDv3.py").write_text(
        "import torch\nclass IFNet(torch.nn.Module):\n    def forward(self, x, t, s):\n"
        "        return [torch.zeros(len(x), 4, *x.shape[-2:])], None, [x[:, :3] * (1 - t) + x[:, 3:6] * t]\n", encoding="utf-8")
    giris = tmp_path / "x.mp4"
    _kaynak(giris, w=160, h=96)
    c, ham = cv2.VideoCapture(str(giris)), b""
    while (o := c.read())[0]:
        ham += o[1].tobytes()
    ozet = []
    for ad, ek, girdi in (("dosya", [], b""), ("boru", ["--ham", "160x96"], ham)):
        cikis = tmp_path / f"{ad}.mp4"
        r = subprocess.run([sys.executable, str(RUNPOD / "rife_interp.py"), "--video", str(giris), "--out", str(cikis), "--fps", "60",
                            "--kesmeler", "5", "--cpu", *ek], input=girdi, capture_output=True, env={**os.environ, "RIFE_REPO": str(model.parent)})
        assert r.returncode == 0, r.stderr[-2000:]
        assert int(next(s for s in _probe(cikis)["streams"] if s["codec_type"] == "video")["nb_read_frames"]) == 30
        ozet.append(subprocess.run(["ffmpeg", "-v", "error", "-i", str(cikis), "-f", "md5", "-"], capture_output=True, check=True).stdout)
    assert ozet[0] == ozet[1]


def test_4k_preset_tek_gecis_varsayilani():
    h = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    assert 'SON_PRESET = {"720p": "slow", "1080p": "slow", "4k": "medium"}' in h


def test_kalite_iki_kodlama_yolunda_da_disaridan_verilir():
    """Üretimde bu dosya bir kez daha kodlanır; otonom_uretim iki kayıplı kuşak birikmesin diye düşük crf ister."""
    h = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    assert "*_video_kodlayici(a.crf, a.preset)" in h and '"--crf", str(a.crf)' in h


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
    h = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    assert '(a.hedef == "4k" and not a.doku and abs(a.fps - src_fps) >= 0.01)' in h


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


def test_iki_gpu_tek_gpu_ile_ayni_goruntu(tmp_path):
    """Kareler kartlara dağılınca sıra, sayı ve içerik değişmemeli."""
    giris = tmp_path / "x.mp4"
    _kaynak(giris, w=320, h=180, n=12, ses=False)
    ozet = []
    for kart in (1, 2):
        cikis = tmp_path / f"{kart}.mp4"
        kod = _SAHTE.replace("import sys, types, runpy, torch", f"import sys, types, runpy, torch\ntorch.cuda.device_count = lambda: {kart}")
        r = subprocess.run([sys.executable, "-c", kod, "--video", str(giris), "--out", str(cikis), "--hedef", "4k", "--fps", "24", "--gren", "0"],
                           capture_output=True, text=True, cwd=tmp_path, timeout=600, env={**os.environ, "MERT_ESRGAN_TOP": "2"})
        assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
        assert f"{kart} GPU" in r.stdout
        ozet.append(subprocess.run(["ffmpeg", "-v", "error", "-i", str(cikis), "-f", "framemd5", "-"], capture_output=True, text=True).stdout)
    assert ozet[0] == ozet[1] and ozet[0].count("\n0,") == 12
