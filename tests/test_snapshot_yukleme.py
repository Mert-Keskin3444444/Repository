"""model_loader._load_transformer_snap: snapshot hizli yolu gercekten yuklemeli,
agirliklari snapshot'taki dtype ile (bf16 + fp32 tutulan moduller) yerlestirmeli.

Gecmis hatalar (pod loglari):
- device_map="auto" -> AttributeError("'str' object has no attribute 'values'"),
  her acilis ~160 s normal yuklemeye dusuyordu.
- dict device_map ile accelerate agirliklari bos modelin fp32 dtype'ina cast etti:
  28.6 GB bf16 snapshot ~57 GB oldu, A40'ta CUDA OOM.
torch/accelerate/diffusers/safetensors yoksa atlanir (GPU'suz CI)."""
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("accelerate")
diffusers = pytest.importorskip("diffusers")
pytest.importorskip("safetensors")

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"


class _Kucuk(torch.nn.Module):
    """Bos (meta) olusturulunca fp32; snapshot'ta ana katman bf16, norm fp32."""

    def __init__(self):
        super().__init__()
        self.a = torch.nn.Linear(8, 8)
        self.b = torch.nn.Linear(8, 4)
        self.norm = torch.nn.LayerNorm(4)


class _SahteTransformer:
    @staticmethod
    def load_config(*a, **k):
        return {}

    @staticmethod
    def from_config(cfg):
        return _Kucuk()


@pytest.fixture
def ml(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("model_loader", "state", "config"):
        sys.modules.pop(m, None)
    import model_loader
    ev = getattr(model_loader, "_prewarm_done", None)
    if ev is not None:
        ev.wait(30)
    # __dict__ uzerinden: getattr diffusers'in lazy import'unu tetikler (agir ve
    # baska testlerin sys.modules stub'lariyla catisir); dogrudan sahteyi koy.
    monkeypatch.setitem(diffusers.__dict__, "WanTransformer3DModel", _SahteTransformer)
    return model_loader


def _snapshot_yaz(tmp_path, monkeypatch, ml):
    from safetensors.torch import save_file

    kaynak = _Kucuk()
    kaynak.a.to(torch.bfloat16)
    kaynak.b.to(torch.bfloat16)  # norm fp32 kalir (Wan'in _keep_in_fp32_modules gibi)
    sf = tmp_path / "snap.safetensors"
    save_file({k: v.contiguous() for k, v in kaynak.state_dict().items()}, str(sf))
    monkeypatch.setattr(ml, "_snap_sf", lambda mid: str(sf))
    return kaynak


def test_snapshot_yuklenir_dtype_korunur(ml, tmp_path, monkeypatch):
    kaynak = _snapshot_yaz(tmp_path, monkeypatch, ml)
    t = ml._load_transformer_snap("x/y", torch.bfloat16, {})
    assert t is not None, "snapshot yuklemesi None dondu (normal yuklemeye dustu)"
    for k, v in kaynak.state_dict().items():
        y = t.state_dict()[k]
        assert y.dtype == v.dtype, f"{k}: {y.dtype} != {v.dtype} (fp32 cast = 2x VRAM)"
        assert torch.equal(y.cpu(), v.cpu()), k
    assert not any(p.device.type == "meta" for p in t.parameters())


def test_snapshot_eksik_anahtar_reddedilir(ml, tmp_path, monkeypatch):
    from safetensors.torch import save_file

    kaynak = _Kucuk()
    sd = {k: v.contiguous() for k, v in kaynak.state_dict().items() if not k.startswith("b.")}
    sf = tmp_path / "eksik.safetensors"
    save_file(sd, str(sf))
    monkeypatch.setattr(ml, "_snap_sf", lambda mid: str(sf))
    assert ml._load_transformer_snap("x/y", torch.bfloat16, {}) is None
