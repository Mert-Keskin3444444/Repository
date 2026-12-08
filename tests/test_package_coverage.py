"""
Paket kapsama: sunucu_baslat.sh pip listesi, canlı sunucunun (server_main + modülleri) import'larını kapsamalı.
Dolaydan gelen bağimlılıklar (fastapi -> pydantic gibi) expand_with_transitive ile dahil.
"""
import pytest
from conftest import RUNPOD_DIR
from helpers import (
    extract_imports,
    extract_pip_packages,
    expand_with_transitive,
    third_party_packages,
)

# sunucu_baslat.sh'nin /root'a indirip server_main ile çalıştırdığı modüller
SUNUCU_MODULLERI = ["server_main.py", "config.py", "state.py", "model_loader.py", "workers.py",
                    "zincir.py", "jobs.py", "ui.py"]


def test_sunucu_baslat_covers_server_imports():
    """sunucu_baslat.sh canlı sunucunun her üçüncü taraf paketini kurmalı."""
    sunucu_sh = RUNPOD_DIR / "sunucu_baslat.sh"

    imports = set()
    for mod in SUNUCU_MODULLERI:
        imports |= set(extract_imports(RUNPOD_DIR / mod))
    # Depo içi modüller pip'ten gelmez: mert_engine tarball/git+ ile, diğerleri betik indirmesiyle
    yerel = {"mert_engine"} | {f.stem for f in RUNPOD_DIR.glob("*.py")} | {f.stem for f in RUNPOD_DIR.parent.glob("*.py")}
    needed    = third_party_packages(imports - yerel)
    installed = extract_pip_packages(sunucu_sh)

    # Dolaydan gelen bağimlılıkları dahil et (fastapi -> pydantic, starlette ...)
    inst_full = expand_with_transitive(installed)

    # Normalize: opencv-python-headless <-> opencv_python_headless
    inst_norm = {p.replace("_", "-") for p in inst_full}

    missing = sorted(
        p for p in needed
        if p.replace("_", "-") not in inst_norm
    )
    if missing:
        pytest.fail(
            f"sunucu_baslat.sh eksik paketler: {missing}\n"
            f"  Kurulu (normalize, dolaydan dahil): {sorted(inst_norm)}\n"
            f"  Öneri: pip install satırına ekle: {' '.join(missing)}"
        )
