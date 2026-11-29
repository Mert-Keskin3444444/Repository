"""
Paket kapsama: sunucu_baslat.sh pip listesi, server.py import'larını kapsamalı.
Bu oturumda bulunan somut hata: pillow (PIL) eksik.
"""
import pytest
from conftest import RUNPOD_DIR
from helpers import extract_imports, extract_pip_packages, third_party_packages


def test_sunucu_baslat_covers_server_imports():
    """sunucu_baslat.sh her server.py üçüncü taraf paketi kurmalı."""
    server_py = RUNPOD_DIR / "server.py"
    sunucu_sh = RUNPOD_DIR / "sunucu_baslat.sh"

    imports   = extract_imports(server_py)
    needed    = third_party_packages(imports)
    installed = extract_pip_packages(sunucu_sh)

    # Normalize: opencv-python-headless <-> opencv_python_headless
    inst_norm = {p.replace("_", "-") for p in installed}

    missing = sorted(
        p for p in needed
        if p.replace("_", "-") not in inst_norm
    )
    if missing:
        pytest.fail(
            f"sunucu_baslat.sh eksik paketler: {missing}\n"
            f"  Kurulu (normalize): {sorted(inst_norm)}\n"
            f"  Öneri: pip install satırına ekle: {' '.join(missing)}"
        )
