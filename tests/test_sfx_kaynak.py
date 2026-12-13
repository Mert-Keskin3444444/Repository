"""SFX koşullandırma kaynağı: MMAudio büyütülmüş 4K videoyla değil, büyütme öncesi kopyayla beslenir."""
import importlib.util
import os
import shutil
import subprocess
from pathlib import Path

import pytest

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"
pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")


@pytest.fixture(scope="module")
def sm():
    spec = importlib.util.spec_from_file_location("sfx_miks", RUNPOD / "sfx_miks.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _video(yol, s="854x480", sure=2.0, fps=25):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=gray:s={s}:d={sure}:r={fps}",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(yol)], check=True)
    return str(yol)


def _yukseklik(yol):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=height",
                        "-of", "csv=p=0", yol], capture_output=True, text=True)
    return int(r.stdout.strip().splitlines()[0])


def test_kosullandirma_buyutulmus_video_degil(sm, tmp_path):
    """Bugün sessizce yanlıştı: SFX büyütmeden sonra çalıştığı için model 720p -> 4K -> 720p turundan
    geçmiş görüntü görüyordu. Test, MMAudio'ya giden videonun 4K dosyası OLMADIĞINI kilitler."""
    buyutulmus = _video(tmp_path / "4k.mp4", s="1920x1080")      # "büyütülmüş" teslim dosyası
    kaynak = _video(tmp_path / "kaynak.mp4", s="854x480")        # büyütme öncesi
    goren = []

    def sahte_v2a(video, olaylar, sure, tohum=42):
        goren.append(_yukseklik(video))
        import numpy as np
        return np.random.default_rng(1).normal(0, 0.05, int(round(sure * 48000))).astype("float32")

    sm.karistir(buyutulmus, [{"sfx": "ocean_waves", "mod": "ortam"}], str(tmp_path / "o.mp4"),
                mmaudio=sahte_v2a, kaynak=kaynak)
    assert goren and all(y != 1080 for y in goren), goren      # büyütülmüş dosya modele gitmedi
    assert goren == [480], goren                               # büyütme öncesi kaynak gitti


def test_kaynak_suresi_uymazsa_uyarir_ve_videoya_doner(sm, tmp_path, capsys):
    """Şart 3: sessizce büyütülmüş videoya düşme yok."""
    video = _video(tmp_path / "v.mp4", s="854x480", sure=2.0)
    kisa = _video(tmp_path / "kisa.mp4", s="854x480", sure=1.0)
    goren = []

    def sahte_v2a(v, olaylar, sure, tohum=42):
        goren.append(os.path.basename(v))
        import numpy as np
        return np.random.default_rng(1).normal(0, 0.05, int(round(sure * 48000))).astype("float32")

    sm.karistir(video, [{"sfx": "ocean_waves", "mod": "ortam"}], str(tmp_path / "o.mp4"),
                mmaudio=sahte_v2a, kaynak=kisa)
    kayit = capsys.readouterr().out
    assert "SFX_UYARI=" in kayit and "koşullandırma kaynağı kullanılamadı" in kayit
    assert goren == ["v.mp4"], goren


def test_kaynak_verilmezse_video_kullanilir(sm, tmp_path):
    video = _video(tmp_path / "v.mp4")
    goren = []

    def sahte_v2a(v, olaylar, sure, tohum=42):
        goren.append(os.path.basename(v))
        import numpy as np
        return np.random.default_rng(1).normal(0, 0.05, int(round(sure * 48000))).astype("float32")

    sm.karistir(video, [{"sfx": "wind", "mod": "ortam"}], str(tmp_path / "o.mp4"), mmaudio=sahte_v2a)
    assert goren == ["v.mp4"]


def test_cli_kaynak_parametresi_tasir(sm, monkeypatch, tmp_path):
    cagri = {}
    monkeypatch.setattr(sm, "karistir", lambda *a, **k: cagri.update(args=a, kw=k))
    monkeypatch.setattr(sm.sys, "argv", ["sfx_miks.py", "--video", "v.mp4", "--olaylar", '[{"sfx": "wind"}]',
                                         "--out", "o.mp4", "--kaynak", "k.mp4"])
    sm.main()
    assert cagri["kw"]["kaynak"] == "k.mp4"


def test_vekil_kare_hizini_her_cozunurlukte_normalize_eder(sm, tmp_path):
    """Ölçülen kusur: 480p/60 işlerinde vekil hiç üretilmiyordu, MMAudio 60 fps görüyordu; 4K'da 25.
    Koşullandırma kare hızı çözünürlüğe göre değişmemeli."""
    for ad, boyut in (("480p", "854x480"), ("4k", "1280x720")):
        v = _video(tmp_path / f"{ad}.mp4", s=boyut, fps=60)
        k = sm.mmaudio_kaynagi(v, str(tmp_path))
        assert k != v, (ad, "vekil üretilmedi")
        assert sm.video_fps(k) == pytest.approx(25, abs=0.05), (ad, sm.video_fps(k))
        assert _yukseklik(k) <= 720
    # zaten 720p/25 ise kopya çıkarılmaz
    hazir = _video(tmp_path / "hazir.mp4", s="1280x720", fps=25)
    assert sm.mmaudio_kaynagi(hazir, str(tmp_path)) == hazir


def test_kaynak_olculemezse_uyarir(sm, tmp_path, capsys):
    bozuk = tmp_path / "bozuk.mp4"
    bozuk.write_bytes(b"not a video")
    assert sm.mmaudio_kaynagi(str(bozuk), str(tmp_path)) == str(bozuk)
    kayit = capsys.readouterr().out
    assert "SFX_UYARI=" in kayit and "MMAudio kaynağı ölçülemedi" in kayit
