"""SeedVR2 bağımlılıkları sunucu venv'ine kurulmalı: hd60.py sunucunun python'unda çalışıyor."""
from pathlib import Path

SH = Path(__file__).resolve().parents[1] / "video" / "runpod" / "sunucu_baslat.sh"
WORKERS = Path(__file__).resolve().parents[1] / "video" / "runpod" / "workers.py"


def test_upscale_sunucu_pythonunda_calisir():
    # Bu varsayım değişirse (ayrı env), kurulum yeri de değişmeli.
    assert "cmd = [sys.executable, config.HD60_PY" in WORKERS.read_text(encoding="utf-8")


def test_seedvr2_bagimliliklari_sunucu_venvine_kurulur():
    metin = SH.read_text(encoding="utf-8")
    assert 'import rotary_embedding_torch, omegaconf, einops' in metin
    satir = next(s for s in metin.replace("\\\n", " ").splitlines()
                 if "rotary-embedding-torch==" in s and "pip install" in s)
    assert '"$PY" -m pip install' in satir
    assert '"${TORCH_SABIT[@]}"' in satir  # torch imajınkinde sabit kalsın
