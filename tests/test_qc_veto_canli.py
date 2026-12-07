"""V3.1 Veto Kuralı uçtan uca: her kural GERÇEK videoda tetiklenebiliyor mu (fox-06).

Önceki testler veto_kuralı_uygula'ya elle değer veriyordu; run_qc ise sessizlik, ses/görüntü kayması,
FPS ve kare anomalisini hiç hesaplamıyordu (4 ölü kural). Burada videolar ffmpeg ile üretilir ve
run_qc'den geçirilir: kural tetiklenmezse test kırmızı.
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

import pytest

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"
sys.path.insert(0, str(RUNPOD))
import qc_kapisi as q  # noqa: E402

ffmpeg_gerek = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")


def _video(yol, sure=3.0, fps=24, ses=None, ses_sure=None, renk="gray", siyah_aralik=None):
    """ses: None | 'sessiz' | 'ton'. siyah_aralik: (bas, son) sn arası siyah kare."""
    vf = []
    if siyah_aralik:
        vf = ["-vf", f"drawbox=t=fill:c=black:enable='between(t,{siyah_aralik[0]},{siyah_aralik[1]})'"]
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c={renk}:s=64x64:d={sure}:r={fps}"]
    if ses:
        kaynak = "anullsrc=r=48000:cl=mono" if ses == "sessiz" else "sine=f=440:r=48000"
        cmd += ["-f", "lavfi", "-t", str(ses_sure or sure), "-i", kaynak]
    cmd += vf + ["-c:v", "libx264", "-pix_fmt", "yuv420p"]
    if ses:
        cmd += ["-c:a", "aac", "-af", "volume=-14dB"] if ses == "ton" else ["-c:a", "aac"]
    subprocess.run(cmd + [str(yol)], check=True)
    return str(yol)


@ffmpeg_gerek
def test_sessiz_ses_izi_ses_beklenince_p0(tmp_path):
    v = _video(tmp_path / "s.mp4", ses="sessiz")
    r = q.run_qc(v, 3.0, audio_bekleniyor=True)
    assert r["checks"]["audio"]["sessizlik_yuzdesi"] > 90
    assert r["karar"] == "RED" and "AUDIO_90PCT_SILENT" in r["p0"]
    # ses istenmeyen videonun sessiz izi meşru: sessizlik vetosu yok
    assert "AUDIO_90PCT_SILENT" not in q.run_qc(v, 3.0, audio_bekleniyor=False)["p0"]


@ffmpeg_gerek
def test_sesli_video_sessizlik_dusuk(tmp_path):
    v = _video(tmp_path / "t.mp4", ses="ton")
    a = q.run_qc(v, 3.0, audio_bekleniyor=True)["checks"]["audio"]
    assert a["sessizlik_yuzdesi"] < 5
    assert a["ses_goruntuyu_asıyor_sn"] < 0.1


@ffmpeg_gerek
def test_ses_goruntuden_uzun_p1_desync(tmp_path):
    v = _video(tmp_path / "d.mp4", sure=3.0, ses="ton", ses_sure=4.2)
    r = q.run_qc(v, None, audio_bekleniyor=True)
    assert r["checks"]["audio"]["ses_goruntuyu_asıyor_sn"] > 1.0
    assert r["karar"] == "RED" and "AUDIO_VIDEO_DESYNC" in r["p1"]


@ffmpeg_gerek
def test_yanlis_fps_p0(tmp_path):
    v = _video(tmp_path / "f.mp4", fps=16)
    r = q.run_qc(v, 3.0, target_fps=24)
    assert r["checks"]["fps"]["fps"] == pytest.approx(16, abs=0.1)
    assert r["karar"] == "RED" and "WRONG_FPS" in r["p0"]
    assert "WRONG_FPS" not in q.run_qc(v, 3.0, target_fps=16)["p0"]


@ffmpeg_gerek
def test_kare_taramasi_siyah_kareleri_yakalar_p1(tmp_path):
    v = _video(tmp_path / "k.mp4", sure=4.0, siyah_aralik=(1.0, 2.6))
    r = q.run_qc(v, 4.0)
    fs = r["checks"]["frame_scan"]
    assert fs["toplam_kare"] == 8 and fs["anomali_kareler"] >= 3
    assert r["karar"] == "RED" and "VISION_ANOMALY" in r["p1"]
    temiz = q.run_qc(_video(tmp_path / "temiz.mp4", sure=4.0), 4.0)
    assert temiz["karar"] == "ONAYLANDI" and temiz["checks"]["frame_scan"]["anomali_kareler"] == 0
    beyaz = q.run_qc(_video(tmp_path / "b.mp4", sure=2.0, renk="white"), 2.0)
    assert beyaz["checks"]["frame_scan"]["anomali_kareler"] == 4 and "VISION_ANOMALY" in beyaz["p1"]


def test_kare_listesi_son_damgayi_atlar():
    cikti = json.dumps({"streams": [{"codec_type": "video", "duration": "5.0"}], "format": {}})
    with patch.object(q, "_run", return_value=(cikti, "", 0)):
        ts = q._kare_listesi_al("x.mp4")
    assert ts[0] == 0.0 and ts[-1] == 4.5 and len(ts) == 10      # 5.0'da kare yok, anomali sayılmaz


def test_kare_listesi_akis_suresi_yoksa_kap_suresi():
    cikti = json.dumps({"streams": [{"codec_type": "video"}], "format": {"duration": "2.0"}})
    with patch.object(q, "_run", return_value=(cikti, "", 0)):
        assert q._kare_listesi_al("x.mp4") == [0.0, 0.5, 1.0, 1.5]


def test_okunamayan_kare_ve_olcum_anomali_sayilir():
    with patch.object(q, "_run", return_value=("", "boom", 1)):
        assert q._kare_qc_kontrol("x.mp4", 1.0)["anomali"] is True
    cagri = iter([("", "", 0), ("bozuk json", "", 0)])
    with patch.object(q, "_run", side_effect=lambda *a, **k: next(cagri)), \
            patch.object(q.os.path, "isfile", return_value=True):
        r = q._kare_qc_kontrol("x.mp4", 1.0)
    assert r["anomali"] is True and r["sebep"].startswith("olcum_okunamadi")


@ffmpeg_gerek
def test_sure_okunamazsa_uyum_denetimi_gecmez(tmp_path):
    v = _video(tmp_path / "a.mp4")
    with patch.object(q, "_video_suresi", return_value=0.0):
        r = q.check_alignment(v, "a cat", q.DEFAULT_THRESHOLDS, scorer=lambda k, p: 0.5)
    assert r["pass"] is False and "vision_frames_unreadable" in r["error"]
    assert q._poz_yok_sonucu("kare_cikarilamadi")["pass"] is False
    assert q._poz_yok_sonucu("poz_hatasi: x")["pass"] is True        # model sorunu videoyu düşürmez


def test_sunucu_ses_beklentisi_konusmayi_sayar_ve_iki_akista_gecer():
    kaynak = (RUNPOD / "server_main.py").read_text(encoding="utf-8")
    # hem iş kuyruğu hem senkron /generate akışı ses beklentisini veriyor
    assert len(re.findall(r"audio_bekleniyor=_ses_bekleniyor\(req\)", kaynak)) == 2
    assert "target_fps=workers.uretim_fps(resolution)" in kaynak
    assert 'urllib.parse.quote("; ".join(qc_result["errors"])' in kaynak
    pytest.importorskip("torch")
    pytest.importorskip("fastapi")
    sys.path.insert(0, str(RUNPOD.parent))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui"):
        sys.modules.pop(m, None)
    import server_main as sm
    from types import SimpleNamespace as N
    assert sm._ses_bekleniyor(N(speech="merhaba", sfx_events=None))
    assert sm._ses_bekleniyor(N(speech="", sfx_events=[{"sfx": "rain"}]))
    assert not sm._ses_bekleniyor(N(speech="  ", sfx_events=None))
