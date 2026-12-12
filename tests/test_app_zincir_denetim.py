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
