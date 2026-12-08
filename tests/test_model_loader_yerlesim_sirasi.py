"""model_loader.load_model / _load_i2v_model: hizlandir yerleşimi state.PIPE yayımlanmadan önce bitmeli.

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


def _load_i2v_govde():
    agac = ast.parse(ML.read_text(encoding="utf-8"))
    return next(n for n in agac.body if isinstance(n, ast.FunctionDef) and n.name == "_load_i2v_model")


def test_yerlesim_pipe_yayimlanmadan_once():
    f = _load_model_govdesi()
    pipe_atama = [n.lineno for n in ast.walk(f) if isinstance(n, ast.Assign)
                  and any(isinstance(t, ast.Attribute) and t.attr == "PIPE" for t in n.targets)]
    cagri = {n.func.attr: n.lineno for n in ast.walk(f) if isinstance(n, ast.Call)
             and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
             and n.func.value.id == "hizlandir"}
    assert pipe_atama and {"yerlestir", "sage_ac", "derle"} <= set(cagri)
    assert max(cagri.values()) < min(pipe_atama)


def test_i2v_lora_state_degiskenleri_baslatilir():
    """_load_i2v_model USING_LORA/FUSED_LORA_PATH/FUSED_LORA_NORM'u state.PIPE'den önce atamalı."""
    f = _load_i2v_govde()
    atamalar = {}
    for n in ast.walk(f):
        if isinstance(n, ast.Assign):
            for t in n.targets:
                if isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name) and t.value.id == "state":
                    atamalar[t.attr] = n.lineno
    assert "USING_LORA" in atamalar, "state.USING_LORA atanmıyor"
    assert "FUSED_LORA_PATH" in atamalar, "state.FUSED_LORA_PATH atanmıyor"
    assert "FUSED_LORA_NORM" in atamalar, "state.FUSED_LORA_NORM atanmıyor"
    assert atamalar["USING_LORA"] < atamalar["PIPE"], "USING_LORA PIPE'dan önce atanmalı"


def test_i2v_lora_fuse_cagrisi_mevcut():
    """_load_i2v_model'de load_lora_weights + fuse_lora + unload_lora_weights çağrıları olmalı."""
    f = _load_i2v_govde()
    cagrilar = {n.func.attr for n in ast.walk(f) if isinstance(n, ast.Call)
                and isinstance(n.func, ast.Attribute)}
    assert "load_lora_weights" in cagrilar, "load_lora_weights çağrısı yok"
    assert "fuse_lora" in cagrilar, "fuse_lora çağrısı yok"
    assert "unload_lora_weights" in cagrilar, "unload_lora_weights çağrısı yok"


def test_i2v_lora_fuse_yerlesimden_once():
    """I2V LoRA fuse (load_lora_weights), sage_ac'dan önce gerçekleşmeli."""
    f = _load_i2v_govde()
    cagri_satirlari: dict[str, list[int]] = {}
    for n in ast.walk(f):
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            cagri_satirlari.setdefault(n.func.attr, []).append(n.lineno)
    assert "load_lora_weights" in cagri_satirlari
    assert "sage_ac" in cagri_satirlari
    assert min(cagri_satirlari["load_lora_weights"]) < min(cagri_satirlari["sage_ac"])
