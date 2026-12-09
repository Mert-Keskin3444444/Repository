"""server_main._kadraj_negatif: torch/fastapi olmadan (AST ile) doğrulanır."""
import ast
from pathlib import Path
from types import SimpleNamespace

KAYNAK = Path(__file__).resolve().parents[1] / "video" / "runpod" / "server_main.py"


def _fonksiyon():
    agac = ast.parse(KAYNAK.read_text(encoding="utf-8"))
    dugum = next(n for n in agac.body if isinstance(n, ast.FunctionDef) and n.name == "_kadraj_negatif")
    ns = {}
    exec(compile(ast.Module(body=[dugum], type_ignores=[]), str(KAYNAK), "exec"), ns)
    return ns["_kadraj_negatif"]


EK = "cropped head, cut off head, decapitated framing, head out of frame"


def test_insan_sahnesinde_negatife_eklenir():
    f = _fonksiyon()
    assert f(SimpleNamespace(negative=None), "static, blurry", {"negatif_ek": EK}) == f"static, blurry, {EK}"


def test_kullanici_negatifi_ve_insansiz_sahne_dokunulmaz():
    f = _fonksiyon()
    assert f(SimpleNamespace(negative="benim"), "benim", {"negatif_ek": EK}) == "benim"
    assert f(SimpleNamespace(negative=None), "static", {"negatif_ek": ""}) == "static"
    assert f(SimpleNamespace(negative=None), f"static, {EK}", {"negatif_ek": EK}) == f"static, {EK}"


def test_iki_tekil_prompt_yolunda_da_cagriliyor():
    kaynak = KAYNAK.read_text(encoding="utf-8")
    assert kaynak.count("= _kadraj_negatif(req, negative, sonuc)") == 2
