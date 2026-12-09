"""torch 2.4 (A40 imajı) + diffusers >= 0.35 uyumluluğu.

1) diffusers _native_attention SDPA'ya 'enable_gqa'yı koşulsuz geçiriyor; torch < 2.5 bunu tanımıyor:
   her üretim "scaled_dot_product_attention() got an unexpected keyword argument 'enable_gqa'" (Mert, 6 Ara).
2) torch < 2.5 dynamo'su compile_repeated_blocks(fullgraph=True) ile diffusers dispatch'inde
   "Unsupported call_method SetVariable() issuperset" veriyor.
İkisi de torch 2.4.1+cpu + diffusers 0.36.0 ile küçük bir WanTransformer3DModel üzerinde yeniden
üretildi ve düzeltmeyle çıktı birebir aynı çıktı (bkz. PR).
"""
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
VIDEO = Path(__file__).resolve().parents[1] / "video"


@pytest.fixture
def hiz(monkeypatch):
    monkeypatch.syspath_prepend(str(VIDEO))
    sys.modules.pop("hizlandir", None)
    import hizlandir
    return hizlandir


def _eski_sdpa(cagrilar):
    def sdpa(q, k, v, attn_mask=None, dropout_p=0.0, is_causal=False, scale=None):  # torch 2.4 imzası
        cagrilar.append((q, k, v))
        return "cikti"
    return sdpa


def test_torch24te_enable_gqa_false_dusurulur(hiz, monkeypatch):
    import torch.nn.functional as F
    cagrilar = []
    monkeypatch.setattr(F, "scaled_dot_product_attention", _eski_sdpa(cagrilar))
    monkeypatch.setattr(hiz.torch, "__version__", "2.4.1+cu124")
    with pytest.raises(TypeError):
        F.scaled_dot_product_attention(1, 2, 3, enable_gqa=False)  # düzeltmesiz hata
    assert hiz.sdpa_uyumlu() is True
    assert F.scaled_dot_product_attention(1, 2, 3, attn_mask=None, enable_gqa=False) == "cikti"
    assert cagrilar == [(1, 2, 3)]
    with pytest.raises(RuntimeError):
        F.scaled_dot_product_attention(1, 2, 3, enable_gqa=True)
    assert hiz.sdpa_uyumlu() is False  # ikinci kez sarmalanmaz


def test_torch25_ve_ustunde_dokunulmaz(hiz, monkeypatch):
    import torch.nn.functional as F
    asil = _eski_sdpa([])
    monkeypatch.setattr(F, "scaled_dot_product_attention", asil)
    monkeypatch.setattr(hiz.torch, "__version__", "2.6.0+cu124")
    assert hiz.sdpa_uyumlu() is False
    assert F.scaled_dot_product_attention is asil


class _Blok:
    def __init__(self):
        self.fullgraph = None

    def compile_repeated_blocks(self, fullgraph):
        self.fullgraph = fullgraph


class _Pipe:
    def __init__(self):
        self.transformer, self.transformer_2 = _Blok(), None


@pytest.mark.parametrize("surum,beklenen", [("2.4.1+cu124", False), ("2.5.1", True), ("2.15.0+cpu", True)])
def test_derle_fullgraph_torch_surumune_gore(hiz, monkeypatch, tmp_path, surum, beklenen):
    monkeypatch.setattr(hiz, "CACHE_DIR", str(tmp_path))
    monkeypatch.setattr(hiz.torch, "__version__", surum)
    p = _Pipe()
    assert hiz.derle(p) is True
    assert p.transformer.fullgraph is beklenen


def test_generate_uyumluluk_katmanini_alir():
    # runpod/generate.py'deki kopya kaldırıldı (adım 4b): tek CLI generate.py, katmanı hizlandir'ı
    # içe aktararak alır (hizlandir modül yüklenirken sdpa_uyumlu() çağırır).
    s = (VIDEO / "generate.py").read_text(encoding="utf-8")
    assert "\nimport hizlandir\n" in s
    assert not (VIDEO / "runpod" / "generate.py").exists()
    h = (VIDEO / "hizlandir.py").read_text(encoding="utf-8")
    assert "_enable_gqa_uyumlu" in h and "\nsdpa_uyumlu()\n" in h
