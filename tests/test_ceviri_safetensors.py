"""prompt_gelistir.cevir: varsayılan opus-mt modeli safetensors revizyonundan yüklenmeli.

Ana dalda yalnızca pytorch_model.bin var; transformers >= 4.50 torch < 2.6'da .bin'i reddediyor
(CVE-2025-32434). A40 pod'unda (torch 2.4.1) her istekte ValueError ile kaba sözlük çevirisine
düşüyordu. torch 2.4.1 + transformers 4.57.1 ile yeniden üretildi; safetensors revizyonu .bin ile
birebir aynı ağırlıklar (259/259 tensör, fark 0.0).
"""
import sys
import types
from pathlib import Path

import pytest

VIDEO = Path(__file__).resolve().parents[1] / "video"


@pytest.fixture
def g(monkeypatch):
    monkeypatch.syspath_prepend(str(VIDEO))
    monkeypatch.delenv("GELISTIR_CEVIRI", raising=False)
    sys.modules.pop("prompt_gelistir", None)
    import prompt_gelistir
    monkeypatch.setattr(prompt_gelistir, "_ceviri", None)
    return prompt_gelistir


def _sahte_transformers(monkeypatch, kayit):
    class _Tok:
        @classmethod
        def from_pretrained(cls, ad, **kw):
            kayit.append(("tok", ad, kw))
            raise RuntimeError("yalnızca argüman kaydı")

    class _Model:
        @classmethod
        def from_pretrained(cls, ad, **kw):
            kayit.append(("model", ad, kw))
            raise RuntimeError("yalnızca argüman kaydı")

    m = types.ModuleType("transformers")
    m.MarianTokenizer, m.MarianMTModel = _Tok, _Model
    monkeypatch.setitem(sys.modules, "transformers", m)


def test_varsayilan_model_safetensors_revizyonundan(g, monkeypatch):
    kayit = []
    _sahte_transformers(monkeypatch, kayit)
    _Tok = sys.modules["transformers"].MarianTokenizer
    monkeypatch.setattr(_Tok, "from_pretrained", classmethod(lambda cls, ad, **kw: kayit.append(("tok", ad, kw))))
    g.cevir("yağmurda yürüyen yaşlı adam")
    model = [k for k in kayit if k[0] == "model"]
    assert model, kayit
    _, ad, kw = model[0]
    assert ad == "Helsinki-NLP/opus-mt-tr-en"
    assert kw.get("use_safetensors") is True
    assert kw.get("revision") == "a01ed04b0bd6624fb4f699e3a8d8880a7004e00f"


def test_ozel_model_degismez(g, monkeypatch):
    kayit = []
    _sahte_transformers(monkeypatch, kayit)
    monkeypatch.setattr(g, "CEVIRI_MODELI", "biri/ozel-model")
    g.cevir("yağmurda yürüyen yaşlı adam")
    assert kayit[0] == ("tok", "biri/ozel-model", {})
