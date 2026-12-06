"""video/wan_yukleyici.py: CLI ve sunucunun ortak Wan yükleyicisi.
Sahte diffusers/transformers ile ağ ve GPU olmadan boru hattı kurulumunu doğrular."""
import inspect
import sys
import types
from pathlib import Path
from types import SimpleNamespace

import pytest

try:
    import torch
    _SAHTE_TORCH = False
except ImportError:  # CI'da CPU torch var; yerelde yoksa yükleyicinin kullandığı adlarla sahte modül
    torch = types.ModuleType("torch")
    torch.float32, torch.bfloat16, torch.float16 = "float32", "bfloat16", "float16"
    _SAHTE_TORCH = True
VIDEO = Path(__file__).resolve().parents[1] / "video"
sys.path.insert(0, str(VIDEO))


class _Kayit:
    def __init__(self, ad, kayit):
        self.ad, self.kayit = ad, kayit

    def from_pretrained(self, repo, **kw):
        self.kayit.append((self.ad, repo, kw.get("subfolder")))
        return f"{self.ad}:{kw.get('subfolder')}"

    def from_single_file(self, path, **kw):
        self.kayit.append((self.ad, path, kw.get("subfolder"), "gguf" if "quantization_config" in kw else "bf16"))
        return f"tr:{kw.get('subfolder')}:{Path(path).name}"


class _Pipe:
    def __init__(self, tur, **kw):
        self.tur, self.kw, self.lora = tur, kw, []

    def load_lora_weights(self, d, weight_name, adapter_name, **kw):
        self.lora.append((weight_name, adapter_name, kw.get("load_into_transformer_2", False)))

    def set_adapters(self, ads, adapter_weights):
        self.adapters = (ads, adapter_weights)


@pytest.fixture
def wy(monkeypatch):
    kayit = []
    dif = types.ModuleType("diffusers")
    for ad in ("AutoencoderKLWan", "UniPCMultistepScheduler", "WanTransformer3DModel"):
        setattr(dif, ad, _Kayit(ad, kayit))
    dif.GGUFQuantizationConfig = lambda **kw: ("gguf", kw)
    dif.WanPipeline = lambda **kw: _Pipe("t2v", **kw)
    dif.WanImageToVideoPipeline = lambda **kw: _Pipe("i2v", **kw)
    tr = types.ModuleType("transformers")
    for ad in ("AutoTokenizer", "CLIPImageProcessor", "CLIPVisionModel", "UMT5EncoderModel"):
        setattr(tr, ad, _Kayit(ad, kayit))
    monkeypatch.setitem(sys.modules, "diffusers", dif)
    monkeypatch.setitem(sys.modules, "transformers", tr)
    if _SAHTE_TORCH:
        monkeypatch.setitem(sys.modules, "torch", torch)
    sys.modules.pop("wan_yukleyici", None)
    import wan_yukleyici as m
    monkeypatch.setattr(m, "fetch", lambda repo, fn: f"/indir/{fn}")
    m._kayit = kayit
    yield m
    for ad in ("wan_yukleyici", "generate", "hizlandir"):  # sahte modüllerle yüklenen kopyalar sızmasın
        sys.modules.pop(ad, None)


def test_imzada_args_yok(wy):
    for fn in (wy.build_wan_pipe, wy.load_transformer, wy.apply_fast_lora):
        assert "args" not in inspect.signature(fn).parameters, fn.__name__


def test_wan22_i2v_iki_uzman_ve_sinir(wy):
    p = wy.build_wan_pipe("wan22-i2v", torch.bfloat16)
    assert p.tur == "i2v" and p.kw["boundary_ratio"] == 0.9
    assert "HighNoise" in p.kw["transformer"] and p.kw["transformer"].startswith("tr:transformer:")
    assert "LowNoise" in p.kw["transformer_2"] and p.kw["transformer_2"].startswith("tr:transformer_2:")
    assert all(k[-1] == "gguf" for k in wy._kayit if k[0] == "WanTransformer3DModel")
    assert wy.build_wan_pipe("wan22-i2v", torch.bfloat16, sinir_orani=0.95).kw["boundary_ratio"] == 0.95


def test_wan22_t2v(wy):
    p = wy.build_wan_pipe("wan22", torch.bfloat16)
    assert p.tur == "t2v" and p.kw["boundary_ratio"] == 0.875


def test_wan21_i2v_cozunurluk_secimi(wy):
    assert "480p" in wy.build_wan_pipe("wan14b-i2v", torch.bfloat16).kw["transformer"]
    assert "720p" in wy.build_wan_pipe("wan14b-i2v", torch.bfloat16, i2v_720p=True).kw["transformer"]


def test_fast_lora_wan22_her_uzmana_ayri(wy):
    p = wy.build_wan_pipe("wan22-i2v", torch.bfloat16)
    assert wy.apply_fast_lora(p, "wan22-i2v") is True
    (hi, a1, t2a), (lo, a2, t2b) = p.lora
    assert "high_noise" in hi and not t2a and "low_noise" in lo and t2b
    assert p.adapters == (["lightx2v", "lightx2v_2"], [1.0, 1.0])


def test_generate_geri_uyumlu(wy, monkeypatch):
    pytest.importorskip("numpy")
    sys.modules.pop("generate", None)
    try:
        import generate as g
    except ImportError as e:  # hizlandir'ın isteğe bağlı bağımlılıkları yoksa
        pytest.skip(f"generate içe aktarılamadı: {e}")
    assert g.MODELS is wy.MODELS and g.apply_fast_lora is wy.apply_fast_lora
    p = g.build_wan_pipe("wan22-i2v", SimpleNamespace(sinir_orani=0.0, i2v_720p=False), torch.bfloat16)
    assert p.kw["boundary_ratio"] == 0.9
    p = g.build_wan_pipe("wan14b-i2v", SimpleNamespace(i2v_720p=True), torch.bfloat16)
    assert "720p" in p.kw["transformer"]
