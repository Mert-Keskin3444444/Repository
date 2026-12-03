"""720p latent modu: _wan_latent_coz, WanPipeline'ın kendi çözmesiyle aynı kareleri vermeli.

976c01a elle decode ederken latents_mean/std ters normalizasyonunu atlıyor ve bf16
latentleri fp32 VAE'ye veriyordu (decode hatası → tüm klip baştan üretiliyordu).
"""
import os
import sys

import pytest

torch = pytest.importorskip("torch")
diffusers = pytest.importorskip("diffusers")
transformers = pytest.importorskip("transformers")

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "video", "runpod"))


def _kucuk_pipe():
    from diffusers import AutoencoderKLWan, FlowMatchEulerDiscreteScheduler, WanPipeline, WanTransformer3DModel
    from transformers import AutoTokenizer, T5Config, T5EncoderModel

    torch.manual_seed(0)
    vae = AutoencoderKLWan(base_dim=3, z_dim=16, dim_mult=[1, 1, 1, 1], num_res_blocks=1,
                           temperal_downsample=[False, True, True])
    torch.manual_seed(0)
    tr = WanTransformer3DModel(patch_size=(1, 2, 2), num_attention_heads=2, attention_head_dim=12,
                               in_channels=16, out_channels=16, text_dim=32, freq_dim=256, ffn_dim=32,
                               num_layers=2, cross_attn_norm=True, qk_norm="rms_norm_across_heads",
                               rope_max_seq_len=32)
    te = T5EncoderModel(T5Config(vocab_size=32128, d_model=32, d_kv=8, d_ff=37, num_layers=2,
                                 num_heads=4, relative_attention_num_buckets=8))
    try:
        tok = AutoTokenizer.from_pretrained("hf-internal-testing/tiny-random-t5")
    except Exception:
        pytest.skip("küçük tokenizer indirilemedi")
    return WanPipeline(transformer=tr, vae=vae, text_encoder=te, tokenizer=tok,
                       scheduler=FlowMatchEulerDiscreteScheduler(shift=7.0))


def test_latent_coz_pipeline_ile_ayni():
    import numpy as np
    from workers import _wan_latent_coz

    pipe = _kucuk_pipe()
    ortak = dict(prompt="kedi", negative_prompt="", height=16, width=16, num_frames=5,
                 num_inference_steps=2, guidance_scale=1.0, max_sequence_length=16)
    beklenen = pipe(generator=torch.Generator("cpu").manual_seed(1), **ortak).frames[0]
    lat = pipe(generator=torch.Generator("cpu").manual_seed(1), output_type="latent", **ortak).frames
    sonuc = _wan_latent_coz(pipe, lat.to(torch.bfloat16))  # sunucuda latentler bf16 gelir
    assert sonuc.shape == beklenen.shape
    assert np.abs(sonuc - beklenen).max() < 2e-2
