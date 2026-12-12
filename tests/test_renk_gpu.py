"""Faz C Görev 3: 4K renk zinciri GPU'da (video/runpod/renk_gpu.py) ffmpeg -vf zinciriyle aynı görüntüyü verir.

Kanıt ölçüsü: ffmpeg'in kendi zinciri 8 bit (rgb24) ile 16 bit (rgb48le) çalıştırıldığında 4K karede ortalama
~1.0-1.15, en çok 11-13 seviye farklı çıkıyor (her filtre arası yuv<->rgb yuvarlaması). GPU yolu 8 bit ffmpeg'e
bundan daha yakın (ortalama ~0.7-0.9, en çok 6-10). Burada aynı ölçü küçük bir dokulu karede, gren 0 ile.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
torch = pytest.importorskip("torch")
pytestmark = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg yok")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "video" / "runpod"))
import renk_duzenle  # noqa: E402
import renk_gpu  # noqa: E402

W, H = 320, 180


def _kare():
    """Doğal görüntüye benzer: yumuşak geçişler + keskin kenarlar + doku (unsharp ve renk dengesi sınansın)."""
    r = np.random.default_rng(7)
    yy, xx = np.mgrid[0:H, 0:W]
    taban = np.stack([xx / W, yy / H, (xx + yy) / (W + H)], -1) * 200 + 20
    taban[40:120, 60:140] = [230, 40, 30]  # doygun kırmızı blok (kenar + doygunluk)
    taban[100:170, 200:300] = [15, 20, 25]  # koyu blok (karanlık kenarda unsharp aşımı)
    taban += r.normal(0, 6, taban.shape)
    return np.clip(taban, 0, 255).astype(np.uint8)[None]


def _ffmpeg(x, filtreler, fmt="rgb24"):
    giris = x.tobytes() if fmt == "rgb24" else (x.astype("<u2") * 257).tobytes()
    o = subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", fmt, "-s", f"{W}x{H}",
                        "-i", "-", "-vf", ",".join(filtreler), "-f", "rawvideo", "-pix_fmt", fmt, "-"],
                       input=giris, capture_output=True, check=True).stdout
    a = np.frombuffer(o, np.uint8 if fmt == "rgb24" else "<u2").reshape(x.shape).astype(float)
    return a if fmt == "rgb24" else a / 257


def _gpu(x, filtreler):
    t = torch.from_numpy(x).permute(0, 3, 1, 2).float() / 255
    return (renk_gpu.RenkGPU(filtreler, cihaz="cpu")(t) * 255).round().permute(0, 2, 3, 1).numpy()


@pytest.mark.parametrize("profil", sorted(renk_duzenle.PROFILLER))
def test_profil_ffmpeg_ile_ayni(profil):
    x = _kare()
    f = renk_duzenle.renk_filtreleri(renk_duzenle.PROFILLER[profil], 0)
    ref8, ref16, g = _ffmpeg(x, f), _ffmpeg(x, f, "rgb48le"), _gpu(x, f)
    d = abs(g - ref8)
    ffmpeg_kendi = abs(ref8 - ref16).mean()
    assert d.max() <= 12, (profil, d.max())
    assert d.mean() <= ffmpeg_kendi * 1.1, (profil, d.mean(), ffmpeg_kendi)
    # filtre gerçekten uygulanıyor (kimlik değil)
    assert abs(x.astype(float) - ref8).mean() > 2 * d.mean()


@pytest.mark.parametrize("filtre", [
    "unsharp=5:5:0.90:5:5:0",  # vf_unsharp binom çekirdeği ([1,4,6,4,1]); kutu bulanık max 13 sapıyordu
    "colorbalance=rs=0.040:gs=0.016:bs=-0.040:rm=0.020:gm=0.008:bm=-0.020",
    "eq=saturation=1.350",
])
def test_tek_filtre_ffmpeg_ile_ayni(filtre):
    x = _kare()
    ref8 = _ffmpeg(x, [filtre])
    d = abs(_gpu(x, [filtre]) - ref8)
    ffmpeg_kendi = abs(ref8 - _ffmpeg(x, [filtre], "rgb48le")).mean()
    assert d.max() <= 5 and d.mean() <= ffmpeg_kendi * 1.1, (filtre, d.max(), d.mean(), ffmpeg_kendi)


def test_gren_dagilimi():
    x = np.full((1, H, W, 3), 128, np.uint8)
    t = torch.from_numpy(x).permute(0, 3, 1, 2).float() / 255
    y = renk_gpu.RenkGPU(["noise=c0s=4:c0f=t+u"], cihaz="cpu")(t) * 255 - 128
    assert abs(float(y.mean())) < 0.1 and 3.5 < float(y.abs().max()) <= 4.01
    y2 = renk_gpu.RenkGPU(["noise=c0s=4:c0f=t+u"], cihaz="cpu")(t) * 255 - 128
    assert not torch.equal(y, y2)  # her karede yeni gren (t bayrağı)


@pytest.mark.parametrize("filtre", ["hue=s=0", "unsharp=5:5", "noise=alls=4"])
def test_desteklenmeyen_filtre_kurulmaz(filtre):
    with pytest.raises(ValueError):
        renk_gpu.RenkGPU(["eq=saturation=1.1", filtre], cihaz="cpu")


def _cevir(veri, giris, cikis):
    return np.frombuffer(subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", giris, "-s", f"{W}x{H}", "-i", "-",
         "-f", "rawvideo", "-pix_fmt", cikis, "-"], input=veri, capture_output=True, check=True).stdout, np.uint8)


def test_yuv420p_ffmpeg_donusumuyle_ayni():
    """Y birebir (en çok 1). Renk (U/V): ffmpeg dikeyde daha geniş süzgeçle altörnekliyor, GPU 2x2 ortalama;
    fark yalnız keskin renk kenarlarında. Ölçü: geri RGB'ye çevrilince GPU yolu ffmpeg'inkinden kötü değil."""
    x = _kare()
    ref = _cevir(x.tobytes(), "rgb24", "yuv420p").astype(int)
    g = renk_gpu.yuv420p(torch.from_numpy(x).permute(0, 3, 1, 2).float() / 255).numpy()[0]
    n = W * H
    assert g.shape == ref.shape
    assert abs(g[:n].astype(int) - ref[:n]).max() <= 1  # Y
    assert abs(g[n:].astype(int) - ref[n:]).mean() < 0.6  # U, V
    xr = x.reshape(-1).astype(int)
    hata_ffmpeg = abs(_cevir(ref.astype(np.uint8).tobytes(), "yuv420p", "rgb24").astype(int) - xr).mean()
    hata_gpu = abs(_cevir(g.tobytes(), "yuv420p", "rgb24").astype(int) - xr).mean()
    assert hata_gpu <= hata_ffmpeg * 1.02, (hata_gpu, hata_ffmpeg)


def _hd60(tmp_path, cikis, env=None):
    sys.path.insert(0, str(Path(__file__).parent))
    import test_hd60_hiz as h
    giris = tmp_path / "x.mp4"
    if not giris.exists():
        h._kaynak(giris, n=6, ses=False)
    r = subprocess.run([sys.executable, "-c", h._SAHTE, "--video", str(giris), "--out", str(cikis), "--hedef", "4k",
                        "--fps", "24", "--gren", "0"], capture_output=True, text=True, cwd=tmp_path, timeout=600,
                       env={**os.environ, **(env or {})})
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    return r.stdout


def test_hd60_4k_gpu_yolu_eski_vf_yoluyla_ayni_goruntu(tmp_path):
    yeni, eski = tmp_path / "gpu.mp4", tmp_path / "vf.mp4"
    log = _hd60(tmp_path, yeni)
    assert "Renk zinciri GPU'da" in log and "boru yuv420p" in log
    assert "KODLAYICI=" in log and "HD60_ZAMAN=okuma_bekleme:" in log
    log_eski = _hd60(tmp_path, eski, {"HD60_RENK_GPU": "0"})
    assert "Renk zinciri GPU'da" not in log_eski and "renk ffmpeg -vf" in log_eski
    r = subprocess.run(["ffmpeg", "-i", str(yeni), "-i", str(eski), "-lavfi", "psnr", "-f", "null", "-"],
                       capture_output=True, text=True)
    psnr = float(r.stderr.split("average:")[1].split()[0])
    assert psnr > 42, psnr
