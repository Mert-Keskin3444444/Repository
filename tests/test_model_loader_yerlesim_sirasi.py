"""model_loader.load_model: hizlandir yerleşimi state.PIPE yayımlanmadan önce bitmeli.

/health, state.PIPE None değilse "ready" döner ve istekler kabul edilir. Eski kod PIPE'ı
yerlestir/sage_ac/derle'den önce atıyordu: A40 pod'unda sunucu "ready" iken metin kodlayıcı
hâlâ GPU'daydı (38.9 GB VRAM) ve bu arada gelen istek yerleşimle yarışırdı.
"""
import ast
from pathlib import Path

ML = Path(__file__).resolve().parents[1] / "video" / "runpod" / "model_loader.py"


def _load_model_govdesi():
    agac = ast.parse(ML.read_text(encoding="utf-8"))
    return next(n for n in agac.body if isinstance(n, ast.FunctionDef) and n.name == "load_model")


def test_yerlesim_pipe_yayimlanmadan_once():
    f = _load_model_govdesi()
    pipe_atama = [n.lineno for n in ast.walk(f) if isinstance(n, ast.Assign)
                  and any(isinstance(t, ast.Attribute) and t.attr == "PIPE" for t in n.targets)]
    cagri = {n.func.attr: n.lineno for n in ast.walk(f) if isinstance(n, ast.Call)
             and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
             and n.func.value.id == "hizlandir"}
    assert pipe_atama and {"yerlestir", "sage_ac", "derle"} <= set(cagri)
    assert max(cagri.values()) < min(pipe_atama)
