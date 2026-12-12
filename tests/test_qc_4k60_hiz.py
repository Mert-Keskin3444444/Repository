"""QC kapısı 4K60'ta (#221) zaman aşımına düşüp sessizce atlanmasın.

30 sn 4K60 (1800 kare) ölçümü, 4 çekirdek: titreme (showinfo) 23.7 sn / 28 sn sınır, parlaklık
salınımı 91.6 sn / 120, bulanıklık 120.1 sn -> ZAMAN AŞIMI, "blurdetect_yok" diye atlanıyordu.
"""
import re
import shutil
import subprocess
import sys
from pathlib import Path
from unittest import mock

import pytest

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"
sys.path.insert(0, str(RUNPOD))
import qc_kapisi  # noqa: E402

FFMPEG = shutil.which("ffmpeg") and shutil.which("ffprobe")
THR = dict(qc_kapisi.DEFAULT_THRESHOLDS)


def _showinfo_aralik(path):
    """Eski yöntem: tüm kareleri çözüp showinfo pts_time."""
    r = subprocess.run(["ffmpeg", "-i", str(path), "-t", "30", "-vf", "showinfo", "-f", "null", "-"],
                       capture_output=True, text=True)
    pts = [float(m) for m in re.findall(r"pts_time:([\d.]+)", r.stderr)]
    return [b - a for a, b in zip(pts, pts[1:])]


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg yok")
def test_titreme_paket_zamanlariyla_eski_yontemle_ayni(tmp_path):
    duzgun, takilan = tmp_path / "d.mp4", tmp_path / "t.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=160x120:r=60:d=3",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(duzgun)], check=True)
    # her 10 karede 1'i at, zaman damgaları korunsun: gerçek takılma
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(duzgun), "-vf", "select='not(eq(mod(n\\,10)\\,5))'",
                    "-fps_mode", "passthrough", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(takilan)], check=True)
    for yol in (duzgun, takilan):
        r = qc_kapisi.check_stutter(str(yol), THR)
        beklenen = sum(1 for iv in _showinfo_aralik(yol) if abs(iv - 1 / 60) > 0.5 / 60)
        assert r["stutter_frames"] == beklenen, (yol.name, r)
    assert qc_kapisi.check_stutter(str(takilan), THR)["pass"] is False


def test_titreme_kareleri_cozmez():
    komutlar = []

    def sahte(cmd, timeout=25):
        komutlar.append(cmd)
        if "stream=r_frame_rate" in cmd:
            return '{"streams":[{"r_frame_rate":"60/1"}]}', "", 0
        return "\n".join(f"{i / 60:.6f}" for i in (2, 0, 1, 3)), "", 0   # B-kare sırası

    with mock.patch.object(qc_kapisi, "_run", side_effect=sahte):
        r = qc_kapisi.check_stutter("x.mp4", THR)
    assert r["pass"] and r["stutter_frames"] == 0 and r["sampled_frames"] == 3
    assert not any(c[0] == "ffmpeg" for c in komutlar)


@pytest.mark.parametrize("kontrol", ["check_sharpness", "check_flicker", "check_dup_frames"])
def test_zaman_asimi_sebebi_dogru_yazilir(kontrol):
    def sahte(cmd, timeout=25):
        if cmd[0] == "ffprobe":
            return '{"format":{"duration":"30"}}', "", 0
        assert timeout >= qc_kapisi.QC_COZME_SURESI
        return "", "TIMEOUT", -1

    with mock.patch.object(qc_kapisi, "_run", side_effect=sahte):
        r = getattr(qc_kapisi, kontrol)("x.mp4", THR)
    sebep = r.get("reason") or r.get("skipped")
    assert r["pass"] and sebep == f"timeout_{qc_kapisi.QC_COZME_SURESI}s"


def test_bulaniklik_ornekler_parlaklik_kucultur():
    komutlar = []

    def sahte(cmd, timeout=25):
        komutlar.append(" ".join(cmd))
        return "", "", 1

    with mock.patch.object(qc_kapisi, "_run", side_effect=sahte):
        qc_kapisi.check_sharpness("x.mp4", THR)
        qc_kapisi.check_flicker("x.mp4", THR)
    assert f"fps={qc_kapisi.BULANIKLIK_ORNEK_FPS},blurdetect" in komutlar[0]
    assert f"{qc_kapisi.TITREME_OLCEK},signalstats" in komutlar[1]


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg yok")
def test_kucuk_karede_parlaklik_salinimi_hala_yakalanir(tmp_path):
    v = tmp_path / "f.mp4"
    # her kare koyu/açık yer değiştirir: gerçek titreme
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=640x360:r=30:d=2",
                    "-vf", "eq=brightness='if(mod(n,2),0.3,-0.3)':eval=frame", "-c:v", "libx264", "-pix_fmt",
                    "yuv420p", str(v)], check=True)
    r = qc_kapisi.check_flicker(str(v), THR)
    assert r["pass"] is False and r["flicker_pct"] > 50
