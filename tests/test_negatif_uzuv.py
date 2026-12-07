"""WAN_NEGATIVE: el/kol/eklem bozulma terimleri; sunucu (config) ve generate.py kopyaları aynı."""
import ast
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
UZUV = ["twisted wrists", "backwards elbows", "unnaturally bent arms", "extra joints",
        "melting hands", "morphing limbs", "stiff straight legs"]


def _negatif(yol):
    for d in ast.parse(yol.read_text(encoding="utf-8")).body:
        if isinstance(d, ast.Assign) and getattr(d.targets[0], "id", "") == "WAN_NEGATIVE":
            return ast.literal_eval(d.value)
    raise AssertionError(yol)


def test_uzuv_terimleri_ve_kopyalar_ayni():
    sunucu = _negatif(KOK / "video" / "runpod" / "config.py")
    cli = _negatif(KOK / "video" / "generate.py")
    assert sunucu == cli
    for t in UZUV:
        assert t in sunucu, t
    assert "poorly drawn hands" in sunucu  # eski terimler korunur
    assert not sunucu.rstrip().endswith(",")
