"""V3.1 sprint denetimi (H1, 7 Ara): _sessiz_mi alt dize hatası, ölü veto anahtarları, timing/ses beklentisi."""
import asyncio
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
RUNPOD = KOK / "video" / "runpod"
sys.path.insert(0, str(KOK))

from mert_engine.prompt.parser import _sessiz_mi  # noqa: E402


# ─── 1) _sessiz_mi: istisna sözcük olarak ve aynı cümlecikte aranır ──────────────────────
@pytest.mark.parametrize("metin", [
    "Bir erkek koşuyor, ses olmasın",          # "erkek" içinde "ek"
    "Karanlık bir oda, ses olmasın",           # "karanlık" içinde "kar"
    "Kartal süzülüyor, hiç ses olmasın",       # "kartal" içinde "kar"
    "Tek kişi dans ediyor, ses istemiyorum",   # "tek" içinde "ek"
    "Kuş uçuyor. Ses olmasın.",                # istisna önceki cümlede
    "Güneş batıyor, ses olmasın",
])
def test_sessiz_alt_dize_ve_onceki_cumle_istisna_sayilmaz(metin):
    assert _sessiz_mi(metin) is True


@pytest.mark.parametrize("metin", [
    "başka ses olmasın",
    "yağmur yağıyor, başka ses olmasın",
    "kar sesi hariç başka bir ses olmasın",
    "kuş sesi dışında ses olmasın",
    "müzik veya ek ses olmasın",
    "no music, no extra sound except rain, ses olmasın",
])
def test_gercek_istisnalar_sessiz_degil(metin):
    assert _sessiz_mi(metin) is False


# ─── 2) Veto anahtarları ölçülüyor (eskiden check_audio hiç üretmiyordu) ───────────────────
def _ffmpeg():
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg yok")


@pytest.fixture
def qc(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD))
    sys.modules.pop("qc_kapisi", None)
    import qc_kapisi
    return qc_kapisi


def _video(tmp_path, ses: str, ses_sure: float, ad="v.mp4"):
    yol = tmp_path / ad
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=320x240:r=16:d=3",
                    "-f", "lavfi", "-t", str(ses_sure), "-i", ses,
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(yol)], check=True)
    return str(yol)


def test_sessiz_ses_izi_p0_red(qc, tmp_path):
    """Sessiz mux fallback (anullsrc) artık P0 AUDIO_90PCT_SILENT ile reddedilir."""
    _ffmpeg()
    v = _video(tmp_path, "anullsrc=r=48000:cl=stereo", 3)
    a = qc.check_audio(v, qc.DEFAULT_THRESHOLDS)
    assert a["sessizlik_yuzdesi"] >= 90, a
    r = qc.run_qc(v, audio_bekleniyor=True)
    assert r["karar"] == "RED" and "AUDIO_90PCT_SILENT" in r["p0"], r


def test_ses_goruntuyu_asarsa_p1_red(qc, tmp_path):
    _ffmpeg()
    v = _video(tmp_path, "sine=f=440:r=48000", 4.5)  # görüntü 3 sn, ses 4.5 sn
    a = qc.check_audio(v, qc.DEFAULT_THRESHOLDS)
    assert a["ses_goruntuyu_asıyor_sn"] > 1.0, a
    assert "AUDIO_VIDEO_DESYNC" in qc.run_qc(v)["p1"]


def test_normal_ses_veto_yok(qc, tmp_path):
    _ffmpeg()
    v = _video(tmp_path, "sine=f=440:r=48000", 3)
    a = qc.check_audio(v, qc.DEFAULT_THRESHOLDS)
    assert a["sessizlik_yuzdesi"] < 5 and a["ses_goruntuyu_asıyor_sn"] < 0.35, a
    r = qc.run_qc(v)
    assert "AUDIO_90PCT_SILENT" not in r["p0"] and "AUDIO_VIDEO_DESYNC" not in r["p1"], r


# ─── 3) server_main: ses beklentisi konuşmayı kapsar, retry sayısı gerçek ─────────────────
@pytest.fixture
def sm(monkeypatch):
    monkeypatch.syspath_prepend(str(KOK / "video"))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui", "qc_kapisi"):
        sys.modules.pop(m, None)
    import server_main
    return server_main


class _R:
    def __init__(self, **k):
        self.__dict__.update(k)


def test_ses_bekleniyor_konusma_ve_sfx(sm):
    assert sm._ses_bekleniyor(_R(sfx_events=None, speech="Merhaba")) is True
    assert sm._ses_bekleniyor(_R(sfx_events=[{"sfx": "rain"}], speech=None)) is True
    assert sm._ses_bekleniyor(_R(sfx_events=None, speech="  ")) is False
    s = (RUNPOD / "server_main.py").read_text(encoding="utf-8")
    assert s.count("audio_bekleniyor=_ses_bekleniyor(req)") == 2  # iş kuyruğu + senkron /generate


def test_retry_sayisi_vision_denemesinden(sm):
    s = (RUNPOD / "server_main.py").read_text(encoding="utf-8")
    assert 'job.get("_deneme"' not in s  # hiç yazılmayan anahtar
    job = {"vision_qc": {"deneme": 3}}
    assert max(0, int((job.get("vision_qc") or {}).get("deneme") or 1) - 1) == 2
    assert 'job["_retry_count"] = max(0, int((job.get("vision_qc") or {}).get("deneme") or 1) - 1)' in s


# ─── 4) Hareket fiili koruma: tüm çekim ekleri (eskiden 5 ek) ───────────────────────────
@pytest.fixture
def pg(monkeypatch):
    monkeypatch.syspath_prepend(str(KOK / "video"))
    sys.modules.pop("prompt_gelistir", None)
    import prompt_gelistir
    return prompt_gelistir


@pytest.mark.parametrize("tr,beklenen", [
    ("tilki karda koşarken", "running"),
    ("köpek koşuyordu", "running"),
    ("kedi koşmaya başladı", "running"),
    ("atlar koşuyor", "running"),
    ("çocuk atlayarak geçti", "leaping"),
    ("çocuk atlarken düştü", "leaping"),
])
def test_hareket_fiili_cekimleri(pg, tr, beklenen):
    assert beklenen in pg._hareket_fiili_koru(tr, "a fox walking, jumping")


def test_zipla_cekimi_yumusamayi_duzeltir(pg):
    # #182 tasarımı: zıpl- doğru çeviri "jump"ı korur, yalnız step/hop yumuşamasını düzeltir
    assert pg._hareket_fiili_koru("kız zıplıyorlardı", "a girl hopping") == "a girl jumping"


@pytest.mark.parametrize("tr", ["iş koşulu", "koşum takımı", "atlas önünde", "atlı süvari"])
def test_hareket_fiili_benzer_sozcukler_dokunulmaz(pg, tr):
    assert pg._hareket_fiili_koru(tr, "a fox walking, jumping") == "a fox walking, jumping"


def test_timing_load_sn_yaziliyor():
    s = (RUNPOD / "server_main.py").read_text(encoding="utf-8")
    assert 'job["_t_load"] = round(_t0_diffusion - t0, 1)' in s
    assert s.index('job["_t_load"]') < s.index('job["timing"] = {')
