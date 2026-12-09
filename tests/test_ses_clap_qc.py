"""CLAP ses denetimi + otomatik yeniden üretim (V2 Madde 2).

MMAudio yatağı sahneye uymayan ses (ör. karda ateş çıtırtısı) ya da eksik istenen ses taşırsa yeni
seed ile yeniden üretilir; geçen ilk yatak, hiçbiri geçmezse en az kusurlu olan kullanılır ve kırmızı
uyarı işin raporuna taşınır. Denetim hatası/CLAP yokluğu üretimi asla durdurmaz.
"""
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"
SR = 48000


@pytest.fixture
def sm(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD))
    sys.modules.pop("qc_kapisi", None)
    spec = importlib.util.spec_from_file_location("sfx_miks_clap", RUNPOD / "sfx_miks.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_listeler_sahne_kilidinden_gelir(sm):
    gerekli, yasak = sm.ses_qc_listeleri([{"sfx": "snow_wind", "mod": "ortam", "mekan": "dis"}])
    assert gerekli == ["cold wind"]
    assert "fire crackling" in yasak and "metallic clanking" in yasak
    gerekli, yasak = sm.ses_qc_listeleri([{"sfx": "rain", "mod": "ortam", "mekan": "ic",
                                           "yasak": ["horse neighing"]}])
    assert gerekli == ["rain"]
    assert yasak[0] == "horse neighing"                    # kullanıcının açık yasağı başta (CLIP 77 token)
    assert any(y.startswith("bird") for y in yasak)
    assert not any(y.split()[0] == "water" for y in yasak)  # yağmur sudur: yağmuru yasak saymaz
    assert len({sm._kok(y) for y in yasak}) == len(yasak)    # aynı kökten tek terim
    # açıkça istenen ses yasak listesine girmez (ilk kelime eşleşmesi)
    _, yasak = sm.ses_qc_listeleri([{"sfx": "forest_ambience", "mod": "ortam", "mekan": "ic"}])
    assert not any(y.split()[0] == "forest" for y in yasak)


def test_kullanicinin_acik_yasagi_muafiyetle_dusmez(sm):
    # "karlı orman, kuş sesi olmasın": orman ambiyansı kuşu doğal sayar ama kullanıcı kapattı
    _, yasak = sm.ses_qc_listeleri([{"sfx": "forest_ambience", "mod": "ortam", "yasak": ["birds chirping"]}])
    assert yasak[0] == "birds chirping"
    _, yasak = sm.ses_qc_listeleri([{"sfx": "forest_ambience", "mod": "ortam", "mekan": "ic"}])
    assert not any(y.startswith("bird") for y in yasak)      # otomatik yasak: ormanın kuşu muaf


def test_negatif_ile_denetim_ayni_yasak_listesini_kullanir(sm):
    olaylar = [{"sfx": "ocean_waves", "mod": "ortam", "yasak": ["seagulls"]}]
    neg = sm.mmaudio_negatifi(olaylar)
    assert neg.startswith(sm.MMAUDIO_NEGATIF)
    for y in sm.yasak_sesler(olaylar):
        assert y in neg
    assert sm.mmaudio_negatifi([{"sfx": "thunder", "mod": "an"}]) == sm.MMAUDIO_NEGATIF


class _Motor:
    def __init__(self, n_none=()):
        self.tohumlar = []
        self.n_none = set(n_none)

    def __call__(self, video, olaylar, sure, tohum=42):
        self.tohumlar.append(tohum)
        if len(self.tohumlar) - 1 in self.n_none:
            return None
        return np.full(int(sure * SR), float(tohum), np.float32)


def _denetim(sonuclar):
    it = iter(sonuclar)
    cagri = []

    def denetle(x, olaylar):
        cagri.append(float(x[0]))
        return next(it)
    return denetle, cagri


OLAY = [{"sfx": "snow_wind", "mod": "ortam"}]
GECTI = {"pass": True, "gerekli": {"cold wind": 0.12}, "yasak": {"fire crackling": 0.01}}
ATES = {"pass": False, "error": "audio_forbidden: fire crackling", "fazla": ["fire crackling"],
        "gerekli": {"cold wind": 0.10}, "yasak": {"fire crackling": 0.09}}


def test_yasak_ses_yakalaninca_yeni_seed_ile_yeniden_uretilir(sm, capsys):
    motor = _Motor()
    denetle, cagri = _denetim([ATES, GECTI])
    x = sm.denetimli_v2a(motor, "v.mp4", OLAY, 1.0, denetle)
    assert motor.tohumlar == [42, 42 + sm.SES_QC_SEED_ADIMI]
    assert float(x[0]) == 42 + sm.SES_QC_SEED_ADIMI       # ikinci (geçen) yatak
    out = capsys.readouterr().out
    assert "deneme 1" in out and "audio_forbidden" in out and "deneme 2" in out
    assert "SFX_UYARI" not in out


def test_hicbiri_gecmezse_en_az_kusurlu_secilir_ve_uyarilir(sm, capsys):
    motor = _Motor()
    kotu = {**ATES, "yasak": {"fire crackling": 0.20}}
    eksik = {"pass": False, "error": "audio_missing: cold wind", "eksik": ["cold wind"],
             "gerekli": {"cold wind": 0.01}, "yasak": {"fire crackling": 0.0}}
    denetle, _ = _denetim([kotu, ATES, eksik])
    x = sm.denetimli_v2a(motor, "v.mp4", OLAY, 1.0, denetle, ek_deneme=2)
    assert len(motor.tohumlar) == 3                       # ek deneme sınırı aşılmaz
    assert float(x[0]) == 42 + 2 * sm.SES_QC_SEED_ADIMI  # yasak ses taşımayan (yalnız eksik) en iyi
    out = capsys.readouterr().out
    assert "SFX_UYARI=ses denetimi 3. denemeyi seçti" in out


def test_mmaudio_ilk_denemede_calismazsa_yedek_motora_birakilir(sm):
    motor = _Motor(n_none={0})
    denetle, cagri = _denetim([])
    assert sm.denetimli_v2a(motor, "v.mp4", OLAY, 1.0, denetle) is None
    assert cagri == [] and motor.tohumlar == [42]


def test_yeniden_denemede_mmaudio_dusarse_eldeki_en_iyi_kalir(sm):
    motor = _Motor(n_none={1, 2})
    denetle, _ = _denetim([ATES])
    x = sm.denetimli_v2a(motor, "v.mp4", OLAY, 1.0, denetle, ek_deneme=2)
    assert float(x[0]) == 42 and len(motor.tohumlar) == 3


def test_denetim_hatasi_uretimi_durdurmaz(sm):
    def patla(x, olaylar):
        raise RuntimeError("cuda oom")
    x = sm.denetimli_v2a(_Motor(), "v.mp4", OLAY, 1.0, patla)
    assert float(x[0]) == 42


def test_denetim_kapaliyken_tek_uretim(sm, monkeypatch):
    motor = _Motor()
    assert float(sm.denetimli_v2a(motor, "v.mp4", OLAY, 1.0, False)[0]) == 42
    assert motor.tohumlar == [42]
    monkeypatch.setenv("MERT_SFX_CLAP", "0")
    assert sm.ses_denetleyici() is None


def _video(yol, sure=3.0):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=gray:s=64x64:d={sure}:r=16",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(yol)], check=True)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_karistir_denetimli_yatagi_kullanir(sm, tmp_path, capsys):
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    _video(v)
    rng = np.random.default_rng(3)
    yataklar = {}

    def motor(video, olaylar, sure, tohum=42):
        yataklar[tohum] = rng.normal(0, 0.05, int(round(sure * SR))).astype(np.float32)
        return yataklar[tohum]

    denetle, cagri = _denetim([ATES, GECTI])
    sm.karistir(str(v), OLAY, str(out), mmaudio=motor, denetle=denetle)
    assert sorted(yataklar) == [42, 42 + sm.SES_QC_SEED_ADIMI] and len(cagri) == 2
    assert "MMAudio" in capsys.readouterr().out
    assert out.exists()


def test_clap_denetleyici_gercek_kapi_ile(sm, monkeypatch):
    """qc_kapisi.check_audio_content (#159) ile uçtan uca: skorlayıcı sahte, WAV/pencere yolu gerçek."""
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg yok")
    import qc_kapisi
    if not hasattr(qc_kapisi, "check_audio_content"):
        pytest.skip("qc_kapisi.check_audio_content henüz main'de yok (#159)")
    pytest.importorskip("torch")

    def sahte_yukle(device="cpu", **kw):
        def skorla(yollar, metin):
            taban = 0.20
            if "fire" in metin:
                return [taban + 0.15] + [taban] * (len(yollar) - 1)   # 1. pencerede ateş
            if "cold wind" in metin:
                return [taban + 0.10] * len(yollar)
            return [taban] * len(yollar)
        return skorla

    monkeypatch.setattr(qc_kapisi, "clap_skorlayici", sahte_yukle)
    sm._CLAP.clear()
    denetle = sm.ses_denetleyici()
    assert denetle is not None
    x = np.random.default_rng(0).normal(0, 0.1, SR * 5).astype(np.float32)
    sonuc = denetle(x, OLAY)
    assert sonuc["pass"] is False and "fire crackling" in sonuc["fazla"]
    assert sonuc["windows"] >= 2
    sm._CLAP.clear()
