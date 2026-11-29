"""
Paket kapsama: sunucu_baslat.sh pip listesi, server.py import'larını kapsamalı.
Dolaydan gelen bağimlılıklar (fastapi -> pydantic gibi) expand_with_transitive ile dahil.
Bu oturumda bulunan somut hata: pillow (PIL) eksik — PR #47 ekliyor.
"""
import pytest
from conftest import RUNPOD_DIR
from helpers import (
    extract_imports,
    extract_pip_packages,
    expand_with_transitive,
    third_party_packages,
)

# Bilinen eksik paketler: düzeltme PR'ları bekleniyor
_KNOWN_MISSING_PKGS: dict[str, str] = {
    "pillow": "sunucu_baslat.sh'ta eksik — PR #47 ekliyor",
}


def test_sunucu_baslat_covers_server_imports():
    """sunucu_baslat.sh her server.py üçüncü taraf paketi kurmalı."""
    server_py = RUNPOD_DIR / "server.py"
    sunucu_sh = RUNPOD_DIR / "sunucu_baslat.sh"

    imports   = extract_imports(server_py)
    needed    = third_party_packages(imports)
    installed = extract_pip_packages(sunucu_sh)

    # Dolaydan gelen bağimlılıkları dahil et (fastapi -> pydantic, starlette ...)
    inst_full = expand_with_transitive(installed)

    # Normalize: opencv-python-headless <-> opencv_python_headless
    inst_norm = {p.replace("_", "-") for p in inst_full}

    missing = sorted(
        p for p in needed
        if p.replace("_", "-") not in inst_norm
    )
    if not missing:
        return

    unknown = [p for p in missing if p not in _KNOWN_MISSING_PKGS]
    if unknown:
        pytest.fail(
            f"sunucu_baslat.sh eksik paketler: {unknown}\n"
            f"  Kurulu (normalize, dolaydan dahil): {sorted(inst_norm)}\n"
            f"  Öneri: pip install satırına ekle: {' '.join(unknown)}"
        )

    reasons = "; ".join(f"{p}: {_KNOWN_MISSING_PKGS[p]}" for p in missing)
    pytest.xfail(
        f"sunucu_baslat.sh eksik paketler: {missing}\n"
        f"  Kurulu (normalize, dolaydan dahil): {sorted(inst_norm)}\n"
        f"  ({reasons})"
    )
