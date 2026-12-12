"""H1 tam denetimi (12 Ara): video/runpod/app.py + zincir.py bulguları. Ayrı dosya: tests/ diğer ekibin alanı,
mevcut test dosyalarına dokunulmadı."""
import importlib.util
import shutil
import sys
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"


def test_zincir_max_deneme_sifir_en_az_bir_kez_uretir():
    """max_deneme=0 klibi hiç üretmeyip UnboundLocalError veriyordu; en az bir deneme yapılır."""
    sys.path.insert(0, str(RUNPOD))
    import zincir
    bas = np.zeros((4, 4, 3), np.uint8)
    out = zincir.zincir_uret(lambda k, b, d: [b, b], 2, capa=lambda k: bas, max_deneme=0, log=lambda m: None)
    assert len(out) == 2 and len(out[0]) == 2 and len(out[1]) == 1


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    pytest.importorskip("gradio")
    if shutil.which("ffmpeg") is None:
        pytest.skip("ffmpeg yok")
    mp = pytest.MonkeyPatch()
    mp.setenv("STUDYO_DEMO", "1")
    mp.setenv("STUDYO_OUT", str(tmp_path_factory.mktemp("studyo_out")))
    mp.syspath_prepend(str(RUNPOD.parent))
    mp.syspath_prepend(str(RUNPOD))
    spec = importlib.util.spec_from_file_location("_t_studyo_app_h1", RUNPOD / "app.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    yield mod
    mp.undo()


def test_gpu_isleri_ayni_kuyrukta(app):
    """Video üretimi ve konuşan yüz ayrı Gradio kuyruklarındaydı: ikisi aynı anda GPU'da çalışıp OOM."""
    ids = {d.name: d.concurrency_id for d in app.ui.fns.values()}
    assert ids["uret"] == ids["konusan_yuz"] == "gpu"
    assert ids["gelistir_ui"] == "gelistir"   # CPU işi video kuyruğunu beklemez


def test_kare_yazma_hatasi_anlamli(app, tmp_path):
    """ffmpeg erken kapanınca ham BrokenPipeError yerine çıkış kodlu hata."""
    with pytest.raises(RuntimeError, match="ffmpeg kare yazma"):
        app.kareleri_yaz([np.zeros((64, 64, 3), np.uint8)] * 400, str(tmp_path / "yok" / "x.mp4"))


def test_adim_hatasi_programi_adlandirir(app):
    """ffmpeg hatası 'Adım başarısız: -y' yazıyordu."""
    with pytest.raises(Exception, match=r"Adım başarısız: ffmpeg"):
        app.ffmpeg("-i", "/yok_boyle_dosya.mp4", "/tmp/x.mp4")


def _etiket(yol):
    import subprocess
    return subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags=title,comment",
                           "-of", "csv=p=0", str(yol)], capture_output=True, text=True).stdout.strip()


def test_meta_gom_basarisizsa_video_kalir(app, tmp_path, monkeypatch):
    """#212: metadata remux başarısızsa RuntimeError fırlatıp üretilmiş videoyu siliyordu."""
    yol = tmp_path / "v.mp4"
    app.kareleri_yaz([np.zeros((64, 64, 3), np.uint8)] * 8, str(yol))
    boyut = yol.stat().st_size
    gercek_run = app.subprocess.run

    def bozuk_run(cmd, *a, **k):
        if "-map_metadata" in cmd:
            return gercek_run(["ffmpeg", "-loglevel", "error", "-i", "/yok_boyle.mp4"], *a, **k)
        return gercek_run(cmd, *a, **k)

    monkeypatch.setattr(app.subprocess, "run", bozuk_run)
    assert app.meta_gom(str(yol), {"title": "x"}) is False
    app.kareleri_yaz([np.zeros((64, 64, 3), np.uint8)] * 8, str(yol), meta={"title": "x"})
    assert yol.exists() and yol.stat().st_size > 0
    assert not list(tmp_path.glob("*.meta.mp4"))
    assert boyut > 0


def test_etiket_son_dosyada_kalite_fark_etmez(app):
    """hd60/RIFE kareleri stdin'den kodlayınca etiket düşüyordu; son dosyaya yeniden gömülür."""
    for kalite in (app.KALITE[0], app.KALITE[1], app.KALITE[2]):
        final, _, _, _ = app.uret("a red fox in snow", "", "720p yatay (1280x720)", 2, kalite, "",
                                  None, app.HAZIR_SES, 0.5, "oto", "", 7, 4, progress=lambda *a, **k: None)
        e = _etiket(final)
        assert "a red fox in snow" in e and "seed=7" in e, (kalite, e)


def test_zincir_qc_hatasi_uretimi_durdurmaz():
    """QC geri çağrısı istisna fırlatırsa (ya da None dönerse) tüm uzun video kaybolmamalı."""
    sys.path.insert(0, str(RUNPOD))
    import zincir
    bas = np.zeros((4, 4, 3), np.uint8)

    def bozuk_qc(k, kareler):
        raise RuntimeError("CLIP yüklenemedi")

    out = zincir.zincir_uret(lambda k, b, d: [b, b], 2, capa=lambda k: bas, qc=bozuk_qc, log=lambda m: None)
    assert len(out) == 2
    out = zincir.zincir_uret(lambda k, b, d: [b, b], 2, capa=lambda k: bas, qc=lambda k, f: None, log=lambda m: None)
    assert len(out) == 2
