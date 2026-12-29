"""Model ortamlarının podun kendi diskine alınması: aynı dosyalar, bozulunca ağdaki ortam."""
import os
import sys
import threading
import time
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video"))
import otonom_uretim as u  # noqa: E402
import otonom_yerel as y  # noqa: E402


@pytest.fixture
def ortam(tmp_path, monkeypatch):
    monkeypatch.setattr(y, "KOK", str(tmp_path / "yerel"))
    monkeypatch.setattr(y, "_durum", {})
    monkeypatch.setattr(y, "BOS_KALSIN", 0)
    monkeypatch.setattr(y, "agda_mi", lambda _: True)
    o = tmp_path / "envs/gorsel"
    paket = o / "lib/python3.11/site-packages/torch"
    (o / "bin").mkdir(parents=True)
    paket.mkdir(parents=True)
    (o / "pyvenv.cfg").write_text("home = /usr/bin")
    (o / "bin/python").symlink_to(sys.executable)
    (o / "lib64").symlink_to("lib")
    (paket / "__init__.py").write_text("x = 1")
    os.utime(paket / "__init__.py", (1e9, 1e9))
    return o


def _komutlar(rc=0):
    cagri = []

    def calistir(cmd, zaman, ek=None):
        cagri.append(cmd[0])
        return (rc if cmd[0].startswith(y.KOK) else 0), "çıktı"
    return cagri, y.sar(calistir)


def test_kopya_aslinin_aynisi_ve_programlar_onu_kullanir(ortam):
    y.basla([str(ortam), str(ortam), "/yok/ortam"]).join()
    py = Path(y.python(str(ortam / "bin/python")))
    kopya = py.parents[1]
    assert kopya != ortam and py.resolve() == Path(sys.executable).resolve()
    dosya = "lib/python3.11/site-packages/torch/__init__.py"
    assert (kopya / dosya).read_text() == "x = 1" and (kopya / dosya).stat().st_mtime == 1e9      # .pyc geçerliliği saate bağlı
    assert os.readlink(kopya / "lib64") == "lib"
    cagri, calistir = _komutlar()
    assert calistir([str(ortam / "bin/python"), "a.py"], 5) == (0, "çıktı") and calistir(["bash", "k.sh"], 5, {})[0] == 0
    assert cagri == [str(py), "bash"]


def test_suren_kopya_beklenir_sirasi_gelmeyen_beklenmez(ortam, tmp_path, monkeypatch):
    ikinci, dur = tmp_path / "envs/video", threading.Event()
    (ikinci / "bin").mkdir(parents=True)
    (ikinci / "bin/python").touch()
    (ikinci / "pyvenv.cfg").touch()
    asil = y.kopyala
    monkeypatch.setattr(y, "kopyala", lambda o: (dur.wait(5), asil(o)))
    is_ = y.basla([str(ortam), str(ikinci)])
    t0 = time.time()
    assert y.python(str(ikinci / "bin/python")) == str(ikinci / "bin/python") and time.time() - t0 < 1
    threading.Timer(0.3, dur.set).start()
    assert y.python(str(ortam / "bin/python")) != str(ortam / "bin/python") and dur.is_set()
    is_.join()


def test_kopya_olmazsa_agdaki_ortam_kullanilir(ortam, monkeypatch, capsys):
    monkeypatch.setattr(y, "BOS_KALSIN", 1 << 60)
    y.basla([str(ortam)]).join()
    assert y.python(str(ortam / "bin/python")) == str(ortam / "bin/python") and "yer yok" in capsys.readouterr().out
    assert os.listdir(y.KOK) == []                      # yarım kopya diskte yer tutmaz


def test_ortam_sonradan_degisirse_eski_kopya_kullanilmaz(ortam):
    y.basla([str(ortam)]).join()
    os.utime(ortam / "lib/python3.11/site-packages", (2e9, 2e9))        # içine paket kuruldu
    assert y.python(str(ortam / "bin/python")) == str(ortam / "bin/python")


def test_ayni_poddaki_yeni_surec_saglam_kopyayi_yeniden_yazmaz(ortam, monkeypatch):
    y.basla([str(ortam)]).join()
    monkeypatch.setattr(y, "_durum", {})
    monkeypatch.setattr(y.shutil, "copy2", lambda *_, **__: pytest.fail("yeniden kopyalandı"))
    y.basla([str(ortam)]).join()
    assert y.python(str(ortam / "bin/python")).startswith(y.KOK)


def test_yerel_kopya_acilista_duserse_agdakiyle_yeniden_denenir(ortam, monkeypatch):
    asil = str(ortam / "bin/python")
    y.basla([str(ortam)]).join()
    cagri, calistir = _komutlar(rc=1)
    assert calistir([asil, "a.py"], 5) == (0, "çıktı") and calistir([asil, "a.py"], 5)[0] == 0
    assert cagri[0].startswith(y.KOK) and cagri[1:] == [asil, asil]
    monkeypatch.setattr(y, "_durum", {})                # uzun çalışıp düşen adımın kusuru ortam değildir: burada yinelenmez
    monkeypatch.setattr(y, "ACILIS_SN", 0)
    y.basla([str(ortam)]).join()
    cagri, calistir = _komutlar(rc=1)
    assert calistir([asil, "a.py"], 5)[0] == 1 and len(cagri) == 1


def _oku(monkeypatch, tmp_path, bitti, kare_aninda=None):
    okunan = []

    def on_oku(model, _):
        okunan.append(model.split("/")[-1])
        if model == kare_aninda:
            (tmp_path / "ana.png").touch()
    monkeypatch.setattr(u.render, "on_oku", on_oku)
    u._modelleri_onden_oku(str(tmp_path), bitti, lambda: okunan.append("görüntü modeli"))
    return okunan


def test_modeller_gerekecekleri_sirayla_okunur(monkeypatch, tmp_path):
    (tmp_path / "eski.png").touch()
    os.utime(tmp_path / "eski.png", (1e9, 1e9))         # önceki denemenin karesi "model yüklendi" demek değildir
    assert _oku(monkeypatch, tmp_path, threading.Event(), u.otonom_denetci.POZ_MODEL) == [
        "FLUX.2-klein-4B", "Z-Image-Turbo-GGUF", "dinov2-base", "VoxCPM2", "Qwen3.5-4B", "grounding-dino-base", "vitpose-plus-base", "görüntü modeli"]
    bitti = threading.Event()
    threading.Timer(1.5, bitti.set).start()             # kareler hiç çizilemezse sonuna kadar beklemez
    os.utime(tmp_path / "ana.png", (1e9, 1e9))
    assert _oku(monkeypatch, tmp_path, bitti)[-1] == "görüntü modeli" and bitti.is_set()


def test_hazir_kareler_icin_kare_modeli_okunmaz(monkeypatch, tmp_path):
    bitti = threading.Event()
    bitti.set()
    assert _oku(monkeypatch, tmp_path, bitti) == ["görüntü modeli"]
