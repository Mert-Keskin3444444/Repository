"""Çizim hız eki: çıktı eski yolla bit bit aynı olmalı, olmuyorsa ek kendini kapatmalı."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video"))
import otonom_dit_hiz as h  # noqa: E402

torch = pytest.importorskip("torch")
diffusers = pytest.importorskip("diffusers")


@pytest.fixture
def model():
    torch.manual_seed(0)
    m = diffusers.WanTransformer3DModel(num_attention_heads=4, attention_head_dim=48, in_channels=48, out_channels=48,
                                        text_dim=32, ffn_dim=256, num_layers=2).eval()
    for ad, p in m.named_parameters():      # gerçek yükleme gibi: bf16, zaman ve norm katmanları fp32
        if not any(k in ad for k in m._keep_in_fp32_modules):
            p.data = p.data.bfloat16()
    return m


def _girdi(ilk_kare):
    zaman = torch.full((1, 5 * 64), 611.0)
    zaman[:, :64 * ilk_kare] = 0
    return torch.randn(1, 48, 5, 16, 16).bfloat16(), zaman, torch.randn(1, 512, 32).bfloat16()


@pytest.mark.parametrize("ilk_kare", [0, 1])
@torch.inference_mode()
def test_bit_bit_ayni_ve_kisa_yol_gercekten_kullanilir(model, monkeypatch, ilk_kare):
    x, z, t = _girdi(ilk_kare)
    eski = model(x, z, t, return_dict=False)[0]
    satirlar = []
    asil = h._ozetle
    monkeypatch.setattr(h, "_ozetle", lambda *a: satirlar.append(asil(*a)) or satirlar[-1])
    assert h.hizlandir(model)
    assert torch.equal(eski, model(x, z, t, return_dict=False)[0])
    assert satirlar[-1][0].shape[1] == 1 + ilk_kare


@torch.inference_mode()
def test_tekrarsiz_zamanda_eski_yol(model):
    x, _, t = _girdi(0)
    z = torch.rand(1, 5 * 64) * 900
    eski = model(x, z, t, return_dict=False)[0]
    assert h.hizlandir(model) and torch.equal(eski, model(x, z, t, return_dict=False)[0])


def test_fark_cikarsa_kapanir(model, monkeypatch, capsys):
    monkeypatch.setattr(h, "_ozetle", lambda proj, zaman: (proj[:, :1] * 1.5, [proj.shape[1]]))
    assert h.hizlandir(model) is False
    assert "forward" not in model.blocks[0].__dict__ and "eski yol" in capsys.readouterr().out
    assert h.hizlandir(None) is False


def _baska_kartin(*_a, **_k):
    raise RuntimeError("CUDA error: no kernel image is available for execution on the device")


@pytest.mark.parametrize("cekirdek, beklenen", [
    (lambda query, key, value: query, "sageattention"),
    (_baska_kartin, "sdpa"),
    (lambda query, key, value: query * float("nan"), "sdpa"),
])
def test_dikkat_cekirdegi_kartta_calismiyorsa_duz_yolla_cizilir(model, monkeypatch, cekirdek, beklenen):
    from diffusers.models import attention_dispatch as d

    import otonom_render

    sage = d.AttentionBackendName.SAGE
    monkeypatch.setitem(sys.modules, "sageattention", type(sys)("sageattention"))
    monkeypatch.setitem(sys.modules, "flash_attn", None)
    monkeypatch.setattr(d, "_check_attention_backend_requirements", lambda _ad: None)
    monkeypatch.setitem(d._AttentionBackendRegistry._backends, sage, cekirdek)
    monkeypatch.setitem(d._AttentionBackendRegistry._supported_arg_names, sage, {"query", "key", "value"})
    assert otonom_render.hizli_dikkat(type("Hat", (), {"transformer": model}), "cpu") == beklenen
    secilen = {getattr(m.processor, "_attention_backend", None) for m in model.modules() if hasattr(m, "processor")}
    assert secilen == {sage if beklenen == "sageattention" else None}
    if beklenen == "sdpa":
        gizli, zaman, metin = _girdi(1)
        assert torch.isfinite(model(gizli, zaman, metin, return_dict=False)[0]).all()
