"""Pod düzeni: sunucu modülleri /root'ta, hizlandir.py /workspace/video'da.

server_main.py sys.path'e /workspace/video'yu `import workers`tan sonra ekliyordu;
workers.py'nin `import hizlandir`ı yeni pod'da ModuleNotFoundError verip sunucuyu düşürüyordu.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parent.parent
RUNPOD = KOK / "video" / "runpod"

pytest.importorskip("torch")
pytest.importorskip("PIL")


def test_workers_pod_duzeninde_hizlandiri_bulur(tmp_path):
    root = tmp_path / "root"
    video = tmp_path / "video"
    root.mkdir()
    video.mkdir()
    for f in RUNPOD.glob("*.py"):
        shutil.copy(f, root / f.name)
    shutil.copy(KOK / "video" / "hizlandir.py", video / "hizlandir.py")
    env = dict(os.environ, MERT_VIDEO_DIR=str(video), PYTHONPATH="")
    kod = "import sys; sys.path.insert(0, '.'); import workers, hizlandir; print(hizlandir.__file__)"
    r = subprocess.run([sys.executable, "-c", kod], cwd=root, env=env,
                       capture_output=True, text=True, timeout=300)
    assert r.returncode == 0, r.stderr[-2000:]
    assert str(video) in r.stdout


def test_hizlandir_yolu_importtan_once_ayarlaniyor():
    s = (RUNPOD / "workers.py").read_text(encoding="utf-8")
    assert s.index("MERT_VIDEO_DIR") < s.index("import hizlandir")
