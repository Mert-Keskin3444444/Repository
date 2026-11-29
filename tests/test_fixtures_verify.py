"""
Her denetim gerçekten çalışıyor mu? Bilerek bozuk fixture dosyaları üzerinde kanıtla.
Bu dosya, her kontrol modülünün kendi iddiasını tuttuğunu doğrular.
"""
import re
import pytest
from conftest import FIXTURES
from helpers import (
    check_python_syntax,
    check_shell_syntax,
    extract_branch_refs,
    extract_pip_packages,
    find_bad_resolutions,
    find_temp_leaks,
    is_temp_branch,
)


def test_bad_syntax_fixture():
    """bad_syntax.py SyntaxError üretmeli — Python sözdizimi denetimi yakalamalı."""
    err = check_python_syntax(FIXTURES / "bad_syntax.py")
    assert err is not None, "bad_syntax.py sözdizimi hatası içermiyordu — fixture bozuk"


def test_bad_shell_fixture():
    """bad_shell.sh bash -n hatası üretmeli — shell denetimi yakalamalı."""
    err = check_shell_syntax(FIXTURES / "bad_shell.sh")
    assert err is not None, "bad_shell.sh bash hatasını tetiklemedi — fixture bozuk"


def test_bad_resolution_fixture():
    """bad_resolution.py 16'ya bölünemeyen boyut içermeli — çözünürlük denetimi yakalamalı."""
    bugs = find_bad_resolutions(FIXTURES / "bad_resolution.py")
    assert bugs, "bad_resolution.py 16x hatasını tetiklemedi — fixture bozuk"
    for b in bugs:
        assert b.width % 16 != 0 or b.height % 16 != 0, (
            f"Fixture {b.width}x{b.height} aslında 16'ya bölünüyor — fixture bozuk"
        )


def test_bad_temp_branch_fixture():
    """bad_temp_branch.sh geçici dal adı içermeli — Kural 16 denetimi yakalamalı."""
    refs = extract_branch_refs(FIXTURES / "bad_temp_branch.sh")
    temp = [r for r in refs if is_temp_branch(r.name)]
    assert temp, "bad_temp_branch.sh geçici dal adı içermiyordu — fixture bozuk"


def test_bad_temp_leak_fixture():
    """bad_temp_leak.py korumasız mkdtemp() içermeli — sızıntı denetimi yakalamalı."""
    leaks = find_temp_leaks(FIXTURES / "bad_temp_leak.py")
    assert leaks, "bad_temp_leak.py sızıntıyı tetiklemedi — fixture bozuk"


def test_bad_missing_pkg_fixture():
    """bad_missing_pkg.sh pillow kurmuyorsa paket denetimi bunu fark etmeli."""
    pkgs = extract_pip_packages(FIXTURES / "bad_missing_pkg.sh")
    assert "pillow" not in pkgs, (
        "bad_missing_pkg.sh pillow içeriyor — fixture bozuk"
    )


def test_bad_runpod_dir_fixture():
    """bad_runpod_dir.py RUNPOD_DIR sabitini yanlış değerle içermeli."""
    source = (FIXTURES / "bad_runpod_dir.py").read_text(encoding="utf-8")
    m = re.search(r'RUNPOD_DIR\s*=\s*["\'](.+?)["\']', source)
    assert m, "bad_runpod_dir.py RUNPOD_DIR sabiti içermiyor — fixture bozuk"
    assert m.group(1) != "/workspace/video", (
        "bad_runpod_dir.py doğru yolu gösteriyor — fixture bozuk"
    )
