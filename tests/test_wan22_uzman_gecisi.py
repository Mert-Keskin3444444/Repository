"""Wan2.2 uzman geçiş adımı (video/wan_yukleyici.uzman_gecis_adimi; runpod/generate.py #139'dan taşındı).

WanPipeline her adımda t >= boundary_ratio*1000 ise transformer'ı (t1), değilse transformer_2'yi
(t2) çağırır. Takas t1'i silip t2'yi GPU'ya alıyor; eski kod bunu sabit "7. adımdan sonra" yapıyordu.
720p (flow_shift 5), --maks (50 adım) veya --sinir-orani ile geçiş adımı değişince ya silinmiş
t1 (None) çağrılıyor ya da CPU'daki t2 GPU latentleriyle çalıştırılıyordu: üretim çöküyor.
"""
import sys
from pathlib import Path

import pytest

pytest.importorskip("torch")
diffusers = pytest.importorskip("diffusers")

VIDEO = Path(__file__).resolve().parents[1] / "video"
GEN = VIDEO / "generate.py"


@pytest.fixture(scope="module")
def gen():
    sys.path.insert(0, str(VIDEO))
    import wan_yukleyici
    return wan_yukleyici


def _zaman_adimlari(shift, n):
    s = diffusers.UniPCMultistepScheduler(num_train_timesteps=1000, prediction_type="flow_prediction",
                                          use_flow_sigmas=True, flow_shift=shift)
    s.set_timesteps(n)
    return s.timesteps


def _wan_dongusu(timesteps, boundary, gecis):
    """WanPipeline döngüsünü + takas geri çağrısını taklit eder; her adımda çağrılan uzmanı döndürür."""
    t1, t2 = "gpu", "cpu"
    if gecis == 0:
        t1, t2 = None, "gpu"
    kullanilan = []
    for i, t in enumerate(timesteps):
        model = t1 if float(t) >= boundary * 1000 else t2
        kullanilan.append(model)
        if t1 is not None and i == gecis - 1:  # _step_end_callback
            t1, t2 = None, "gpu"
    return kullanilan


@pytest.mark.parametrize("shift", [3.0, 5.0])
@pytest.mark.parametrize("n", [4, 20, 30, 50])
@pytest.mark.parametrize("boundary", [0.875, 0.9, 0.95, 0.5, 0.999])
def test_her_adimda_gpudaki_uzman_cagrilir(gen, shift, n, boundary):
    ts = _zaman_adimlari(shift, n)
    gecis = gen.uzman_gecis_adimi(ts, boundary, 1000)
    assert _wan_dongusu(ts, boundary, gecis) == ["gpu"] * n


def test_sabit_7_adim_720pde_yanlis(gen):
    # 720p varsayılanı (shift 5, 20 adım, sınır 0.875): t1 9 adım çalışır, sabit 7 çöküyordu
    ts = _zaman_adimlari(5.0, 20)
    assert gen.uzman_gecis_adimi(ts, 0.875, 1000) == 9
    assert None in _wan_dongusu(ts, 0.875, 7)
    # 480p (shift 3, 20 adım): eski sabit buraya ayarlanmıştı; fonksiyon doğru adımı hesaplar
    ts_480p = _zaman_adimlari(3.0, 20)
    gecis_480p = gen.uzman_gecis_adimi(ts_480p, 0.875, 1000)
    assert _wan_dongusu(ts_480p, 0.875, gecis_480p) == ["gpu"] * 20


def test_boundary_yoksa_hep_t1(gen):
    assert gen.uzman_gecis_adimi(_zaman_adimlari(3.0, 20), None, 1000) == 20


def test_sinir_dogrulaniyor_ve_gecis_kok_cliye_bagli():
    s = GEN.read_text(encoding="utf-8")
    assert "i == 6" not in s
    assert "0.0 < args.sinir_orani < 1.0" in s
    assert "uzman_gecis_adimi(pipe.scheduler.timesteps" in s


def test_wan22_14b_eski_adi_takassiz_wan22ye_gider(gen):
    assert gen.MODEL_TAKMA_AD == {"wan22-14b": "wan22"}
    assert "wan22-14b" not in gen.MODELS  # bf16 ~56 GB yolu ve VRAM takası artık yok
