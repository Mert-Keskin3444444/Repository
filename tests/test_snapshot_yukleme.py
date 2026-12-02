"""model_loader._load_transformer_snap: snapshot hizli yolu gercekten yuklemeli.
device_map="auto" string'i accelerate'te AttributeError verip her acilista
~160 s normal yuklemeye dusuruyordu. torch/accelerate/diffusers yoksa atlanir."""
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
accelerate = pytest.importorskip("accelerate")
diffusers = pytest.importorskip("diffusers")
pytest.importorskip("safetensors")

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"


class _Kucuk(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.a = torch.nn.Linear(4, 4)
        self.b = torch.nn.Linear(4, 2)


class _SahteTransformer:
    @staticmethod
    def load_config(*a, **k):
        return {}

    @staticmethod
    def from_config(cfg):
        return _Kucuk()


def test_snapshot_device_map_dict_ve_agirliklar_yuklenir(monkeypatch, tmp_path):
    from safetensors.torch import save_file

    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("model_loader", "state", "config"):
        sys.modules.pop(m, None)
    # Lazy import'u ana thread'de once bitir: model_loader'in prewarm thread'i ile
    # ayni anda diffusers.WanTransformer3DModel cozulurse import kilidi yarisi olur.
    diffusers.WanTransformer3DModel  # noqa: B018
    import model_loader
    model_loader._prewarm_done.wait(30) if hasattr(model_loader, "_prewarm_done") else None

    kaynak = _Kucuk()
    sf = tmp_path / "snap.safetensors"
    save_file({k: v.contiguous() for k, v in kaynak.state_dict().items()}, str(sf))
    monkeypatch.setattr(model_loader, "_snap_sf", lambda mid: str(sf))
    monkeypatch.setattr(diffusers, "WanTransformer3DModel", _SahteTransformer)

    gercek = accelerate.load_checkpoint_in_model
    gorulen = {}

    def casus(model, ckpt, device_map=None, **kw):
        gorulen["device_map"] = device_map
        # GPU'suz CI: ayni dict yapisini cpu ile calistir
        cpu_map = {k: "cpu" for k in device_map} if isinstance(device_map, dict) else device_map
        return gercek(model, ckpt, device_map=cpu_map, **kw)

    monkeypatch.setattr(accelerate, "load_checkpoint_in_model", casus)

    t = model_loader._load_transformer_snap("x/y", torch.float32, {})
    assert isinstance(gorulen["device_map"], dict), gorulen
    assert t is not None, "snapshot yuklemesi None dondu (normal yuklemeye dustu)"
    assert torch.equal(t.a.weight, kaynak.a.weight)
    assert torch.equal(t.b.bias, kaynak.b.bias)
