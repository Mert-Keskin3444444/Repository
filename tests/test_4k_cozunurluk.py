"""4K/24 çözünürlük desteği uçtan uca tutarlı olmalı.

Yalnızca doğrulama listesine "4k" eklemek hata üretirdi: server_main bilinmeyen çözünürlüğü
480x272 üretip QC'de 3840x2160'a karşı düşürürdü. 4k: 720p üretim -> hd60.py --hedef 4k --fps 24.
"""
import ast
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

import pytest

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"


def _modul(ad):
    spec = importlib.util.spec_from_file_location(f"_t4k_{ad}", RUNPOD / f"{ad}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_config_ve_qc_4k_biliyor():
    assert "4k" in _modul("config")._VALID_RESOLUTIONS
    assert _modul("qc_kapisi")._RES_MAP["4k"] == (3840, 2160)


def test_server_4k_720p_uretir_ve_buyutur():
    s = (RUNPOD / "server_main.py").read_text(encoding="utf-8")
    # iki üretim yolu da boyutu ortak tablodan alır; 4k 720p boyutuna eşlenir (480x272'ye düşmez)
    assert s.count('config.uretim_boyutu("480p" if req.sinema else req.resolution, _dikey_istek(req))') == 2
    import importlib.util
    spec = importlib.util.spec_from_file_location("_cfg4k", RUNPOD / "config.py")
    cfg = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cfg)
    assert cfg.uretim_boyutu("4k") == (1280, 720)
    # büyütme 1080p'ye sabit değil: hedef tablosu ve çözünürlük worker'a geçiyor
    assert 'req.resolution == "1080p"' not in s
    assert s.count("in workers.BUYUTME_HEDEFI") == 2
    assert s.count("workers._hd60_worker, path, req.resolution)") == 2
    # _hd60_worker tuple (path, upscaler_name) döndürür — her iki çağıran da unpack etmeli
    assert s.count("path = await workers._in_thread(workers._hd60_worker") == 0, \
        "Tuple unpack eksik: 'path, ...' olmalı, 'path =' değil"


def test_hd60_worker_hedef_ve_fps_gecirir(monkeypatch, tmp_path):
    pytest.importorskip("torch")
    pytest.importorskip("PIL")
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    import workers
    cagri = []
    monkeypatch.setattr(workers.subprocess, "run", lambda cmd, **kw: cagri.append(cmd))
    giris = tmp_path / "v.mp4"
    giris.write_bytes(b"x")
    path_4k, _ = workers._hd60_worker(str(giris), "4k")
    assert path_4k.endswith("_4k24.mp4")
    assert cagri[-1][-4:] == ["--hedef", "4k", "--fps", "24"]
    giris.write_bytes(b"x")
    path_1080p, _ = workers._hd60_worker(str(giris))
    assert path_1080p.endswith("_1080p60.mp4")  # varsayılan davranış aynı
    assert cagri[-1][-4:] == ["--hedef", "1080p", "--fps", "60"]


def test_hd60_hedef_boyutlari():
    agac = ast.parse((RUNPOD / "hd60.py").read_text(encoding="utf-8"))
    hedef = next(n for n in agac.body if isinstance(n, ast.Assign)
                 and any(getattr(t, "id", "") == "HEDEFLER" for t in n.targets))
    assert ast.literal_eval(hedef.value) == {"1080p": (1920, 1080), "4k": (3840, 2160)}


def test_hd60_argumanlari_ayristirir():
    # betik içe aktarılınca çalışır (cv2/GPU ister): yalnızca argparse kısmını çalıştır
    s = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    bas = s.index("p = argparse.ArgumentParser()")
    son = s.index("a = p.parse_args()")
    kod = "import argparse, os\n" + re.search(r"^HEDEFLER = .*$", s, re.MULTILINE).group(0) + "\n" + s[bas:son] + \
        "a = p.parse_args(['--video', 'x.mp4', '--hedef', '4k', '--fps', '24']); print(a.hedef, a.fps)"
    r = subprocess.run([sys.executable, "-c", kod], capture_output=True, text=True, check=False)
    assert r.stdout.strip() == "4k 24", r.stderr


def test_arayuzde_4k_secenegi():
    s = (RUNPOD / "ui.py").read_text(encoding="utf-8")
    assert '<input type="radio" name="res" value="4k">' in s
