"""qc_kapisi görsel QC (2. katman): titreme, bulanıklık, prompt uyumu ve yeniden üretim kararı.
Sentetik ffmpeg klipleriyle gerçek filtreler üzerinden test edilir."""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "video" / "runpod"))
import qc_kapisi as q  # noqa: E402

ffmpeg_yok = pytest.mark.skipif(not (shutil.which("ffmpeg") and shutil.which("ffprobe")),
                                reason="ffmpeg/ffprobe yok")
THR = dict(q.DEFAULT_THRESHOLDS)


def _klip(yol, vf=None):
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=320x240:r=16:d=3"]
    if vf:
        cmd += ["-vf", vf]
    subprocess.run(cmd + ["-pix_fmt", "yuv420p", str(yol)], check=True)
    return str(yol)


@pytest.fixture(scope="module")
def klipler(tmp_path_factory):
    d = tmp_path_factory.mktemp("qcv")
    return {
        "duz": _klip(d / "duz.mp4"),
        "titrek": _klip(d / "titrek.mp4", "eq=brightness='0.25*mod(n,2)':eval=frame"),
        "kararma": _klip(d / "kararma.mp4", "fade=t=out:st=0:d=3"),
        "bulanik": _klip(d / "bulanik.mp4", "gblur=sigma=8"),
    }


@ffmpeg_yok
def test_titreme_yakalanir_duz_gecer(klipler):
    assert q.check_flicker(klipler["duz"], THR)["pass"]
    r = q.check_flicker(klipler["titrek"], THR)
    assert not r["pass"] and r["flicker_pct"] > 50 and "flicker" in r["error"]


@ffmpeg_yok
def test_yavas_kararma_titreme_sayilmaz(klipler):
    assert q.check_flicker(klipler["kararma"], THR)["pass"]


@ffmpeg_yok
def test_bulaniklik(klipler):
    duz = q.check_sharpness(klipler["duz"], THR)
    if duz.get("skipped"):
        pytest.skip("ffmpeg blurdetect yok")
    assert duz["pass"]
    assert not q.check_sharpness(klipler["bulanik"], THR)["pass"]


@ffmpeg_yok
def test_uyum_skorlayicisiz_atlanir_skorlayici_ile_karar_verir(klipler):
    assert q.check_alignment(klipler["duz"], "a cat", THR)["skipped"]
    gorulen = []

    def skor(kareler, prompt):
        gorulen.append((len(kareler), prompt))
        return 0.05
    r = q.check_alignment(klipler["duz"], "a cat", THR, scorer=skor)
    assert not r["pass"] and gorulen == [(4, "a cat")]
    assert q.check_alignment(klipler["duz"], "a cat", THR, scorer=lambda k, p: 0.3)["pass"]


@ffmpeg_yok
def test_skorlayici_hatasi_sessizce_gecmez(klipler):
    """Mert kararı (V3.1, Kara Liste #2): skorlayıcı hatası videoyu geçirmez, RED + reroll."""
    def bozuk(k, p):
        raise RuntimeError("cuda oom")
    r = q.check_alignment(klipler["duz"], "x", THR, scorer=bozuk)
    assert not r["pass"] and "vision_scorer_error: RuntimeError: cuda oom" in r["error"]
    v = q.run_vision_qc(klipler["duz"], prompt="x", scorer=bozuk)
    assert not v["pass"] and v["reroll"]


@ffmpeg_yok
def test_run_vision_qc_ve_reroll(klipler):
    iyi = q.run_vision_qc(klipler["duz"])
    assert iyi["pass"] and not iyi["reroll"] and set(iyi["checks"]) == {"collapse", "flicker", "sharpness", "alignment", "audio_content",
                                                                       "head_crop", "anatomy"}
    kotu = q.run_vision_qc(klipler["titrek"])
    assert not kotu["pass"] and kotu["reroll"]
    assert q.reroll_karari(kotu, deneme=1, max_deneme=2)
    assert not q.reroll_karari(kotu, deneme=2, max_deneme=2)
    assert not q.reroll_karari(iyi, deneme=1)


def test_olmayan_dosya_reroll(tmp_path):
    r = q.run_vision_qc(str(tmp_path / "yok.mp4"))
    assert not r["pass"] and r["reroll"] and r["errors"] == ["file_not_found"]


def test_run_qc_degismedi():
    """1. katman sözleşmesi korunur: run_qc görsel kontrolleri çalıştırmaz."""
    import inspect
    kaynak = inspect.getsource(q.run_qc)
    assert "check_flicker" not in kaynak and "check_alignment" not in kaynak


# ---------------------------------------------------------------- Kalite Anayasası md. 1-2-4: öğe kontrolü
def _sahte_clip(sahnede):
    """Kare başına skor döndüren sahte skorlayıcı: 'a photo of X' için X sahnedeyse yüksek.
    sahnede: {öğe: [kare0, kare1, ...] bool listesi}"""
    def skor(kareler, metin):
        n = len(kareler)
        if metin == "a photo":
            return [0.20] * n
        if metin.startswith("a photo of "):
            oge = metin[len("a photo of "):]
            var = sahnede.get(oge, [False] * n)
            return [0.26 if v else 0.205 for v in var]
        return [0.30] * n  # genel prompt
    return skor


@ffmpeg_yok
def test_eksik_gerekli_oge_reroll(klipler):
    sk = _sahte_clip({"red umbrella": [True] * 4})
    r = q.check_alignment(klipler["duz"], "woman with red umbrella and a dog", THR, sk,
                          gerekli=["red umbrella", "dog"])
    assert not r["pass"] and r["eksik"] == ["dog"] and "missing: dog" in r["error"]
    v = q.run_vision_qc(klipler["duz"], "x", scorer=sk, gerekli=["red umbrella", "dog"])
    assert v["reroll"] and any("missing" in e for e in v["errors"])


@ffmpeg_yok
def test_yasak_oge_yakalanir(klipler):
    sk = _sahte_clip({"rain": [False, False, True, False]})  # tek karede bile yağmur varsa yakala
    r = q.check_alignment(klipler["duz"], "a quiet street", THR, sk, yasak=["rain", "people"])
    assert not r["pass"] and r["fazla"] == ["rain"] and "forbidden_present: rain" in r["error"]


@ffmpeg_yok
def test_zaman_cizelgesi_ogesi_tek_bolumde_yeterli(klipler):
    """md. 3: sıralı anlatımda öğe yalnızca bir bölümde görünür; ortalama değil en yüksek kare sayılır."""
    sk = _sahte_clip({"lightning": [False, False, False, True]})
    r = q.check_alignment(klipler["duz"], "storm, then lightning", THR, sk, gerekli=["lightning"])
    assert r["pass"], r


@ffmpeg_yok
def test_tam_uyum_gecer_ve_tek_sayi_skorlayici_uyumlu(klipler):
    sk = _sahte_clip({"dog": [True] * 4})
    assert q.check_alignment(klipler["duz"], "a dog", THR, sk, gerekli=["dog"], yasak=["rain"])["pass"]
    assert q.check_alignment(klipler["duz"], "a dog", THR, lambda k, m: 0.3)["pass"]  # eski tek-sayı arayüzü


# ---------------------------------------------------------------- ses içeriği (anayasa md. 1-2, ses tarafı)
@pytest.fixture(scope="module")
def sesli_klip(tmp_path_factory):
    yol = tmp_path_factory.mktemp("qcs") / "sesli.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=160x120:r=16:d=5",
                    "-f", "lavfi", "-i", "sine=f=440:d=5", "-shortest", "-pix_fmt", "yuv420p", str(yol)], check=True)
    return str(yol)


def _sahte_clap(seste):
    """seste: {ses: pencere bool listesi}; 'a sound' taban 0.30."""
    def skor(pencereler, metin):
        n = len(pencereler)
        if metin == "a sound":
            return [0.30] * n
        oge = metin[len("the sound of "):]
        var = (seste.get(oge, []) + [False] * n)[:n]
        return [0.42 if v else 0.31 for v in var]
    return skor


@ffmpeg_yok
def test_kapali_mekanda_kus_sesi_yakalanir(sesli_klip):
    """ab17 hatası: stüdyo sahnesinde kuş/doğa ambiyansı -> audio_forbidden, re-roll."""
    sk = _sahte_clap({"birds chirping": [False, True, False]})
    r = q.check_audio_content(sesli_klip, THR, sk, yasak=["birds chirping", "wind"])
    assert r["windows"] == 3 and not r["pass"] and r["fazla"] == ["birds chirping"]
    v = q.run_vision_qc(sesli_klip, ses_scorer=sk, ses_yasak=["birds chirping"])
    assert v["reroll"] and any("audio_forbidden" in e for e in v["errors"])


@ffmpeg_yok
def test_istenen_ses_eksikse_ve_ses_yoksa(sesli_klip, klipler):
    sk = _sahte_clap({"thunder": [False, False, False]})
    assert q.check_audio_content(sesli_klip, THR, sk, gerekli=["thunder"])["eksik"] == ["thunder"]
    r = q.check_audio_content(klipler["duz"], THR, sk, gerekli=["thunder"])  # sessiz video
    assert not r["pass"] and "audio_missing" in r["error"]
    assert q.check_audio_content(klipler["duz"], THR, sk, yasak=["birds"])["skipped"]


@ffmpeg_yok
def test_ses_listesi_yoksa_atlanir(sesli_klip):
    assert q.check_audio_content(sesli_klip, THR, _sahte_clap({}))["skipped"]
    assert q.check_audio_content(sesli_klip, THR, None, yasak=["birds"])["reason"] == "skorlayici_yok"


@ffmpeg_yok
def test_ses_istenmeyen_sessiz_video_qc_gecer(klipler):
    """#187 gerilemesi: ses istenmeyen (sessiz) video run_qc'de pass=False/ses_eksik alıyordu,
    veto ise ONAYLANDI diyordu. Ses bekleniyorsa yine reddedilir."""
    r = q.check_audio(klipler["duz"], THR, audio_bekleniyor=False)
    assert r["pass"] and r["has_audio"] is False
    r = q.check_audio(klipler["duz"], THR, audio_bekleniyor=True)
    assert not r["pass"] and "audio_stream_missing" in r["error"]
    sonuc = q.run_qc(klipler["duz"], audio_bekleniyor=False, kare_tarama=False)
    assert "ses_eksik" not in sonuc["errors"]
    sonuc = q.run_qc(klipler["duz"], audio_bekleniyor=True, kare_tarama=False)
    assert not sonuc["pass"] and "AUDIO_STREAM_ZERO" in sonuc["p0"]
