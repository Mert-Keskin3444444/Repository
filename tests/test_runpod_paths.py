"""
RUNPOD_DIR yol bütünlüğü: server.py sabitlerinin işaret ettiği dosyalar repo'da var mı?
runpod_setup.sh bunları /workspace/video'ya düzleştirir; repo'daki eşleşmeleri burada denetlenir.
"""
import re
import pytest
from conftest import VIDEO_ROOT, RUNPOD_DIR

# server.py RUNPOD_DIR'den türetilen dosyalar
_EXPECTED = [
    ("hd60.py",           RUNPOD_DIR / "hd60.py"),
    ("rife_interp.py",    RUNPOD_DIR / "rife_interp.py"),
    ("tts.py",            RUNPOD_DIR / "tts.py"),
    ("lipsync.sh",        RUNPOD_DIR / "lipsync.sh"),
    ("prompt_gelistir.py", VIDEO_ROOT / "prompt_gelistir.py"),
]


@pytest.mark.parametrize("name,path", _EXPECTED)
def test_runpod_file_exists(name, path):
    """RUNPOD_DIR'den türetilen her dosya repo'da bulunmalı."""
    assert path.exists(), f"{name}: {path} repo'da yok"


def test_server_py_runpod_dir_value():
    """server.py RUNPOD_DIR sabiti '/workspace/video/runpod' olmalı (PR #47 sonrası değer)."""
    server_py = RUNPOD_DIR / "server.py"
    source = server_py.read_text(encoding="utf-8")
    m = re.search(r'RUNPOD_DIR\s*=\s*["\'](.+?)["\']', source)
    assert m, "server.py içinde RUNPOD_DIR sabiti bulunamadı"
    actual = m.group(1)
    if actual == "/workspace/video":
        pytest.xfail(
            f"RUNPOD_DIR hâlâ eski değer '{actual}' — PR #47 bekleniyor"
        )
    assert actual == "/workspace/video/runpod", (
        f"RUNPOD_DIR yanlış: '{actual}' (beklenen: '/workspace/video/runpod')"
    )
