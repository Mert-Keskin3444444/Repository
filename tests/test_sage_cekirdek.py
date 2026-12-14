"""Faz C Görev 4: SageAttention çekirdeği ölçümle seçilir (hizlandir.sage_cekirdegi / sage_ac).

Kanıt: sabitlenen SageAttention v2.2.0 (eb615cf6) core.py'de sageattn'ın sm86 dalı
sageattn_qk_int8_pv_fp16_triton'u çağırır; diffusers "sage" arka ucu sageattn'ı çağırdığı için A40'ta
hiz_kurulum.sh'nin derlediği CUDA çekirdeği hiç kullanılmıyordu. Ölçüm (runpod/sage_bench.py) yokken
davranış değişmez ("sage"). GPU gerekmez: sageattention ve diffusers sahte.
"""
import json
import sys
import types
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "video"))
import hizlandir  # noqa: E402


@pytest.fixture
def ortam(monkeypatch, tmp_path):
    monkeypatch.delenv("HIZ_SAGE_CEKIRDEK", raising=False)
    monkeypatch.setattr(hizlandir, "SAGE_SECIM", str(tmp_path / "sage_secim.json"))
    monkeypatch.setattr(hizlandir, "_gpu_adi", lambda: "NVIDIA A40")
    # sahte sageattention (sürüm 2.2.0) ve diffusers.models.attention_dispatch
    monkeypatch.setitem(sys.modules, "sageattention", types.ModuleType("sageattention"))
    import importlib.metadata as md
    asil_surum = md.version
    monkeypatch.setattr(md, "version", lambda ad: "2.2.0" if ad == "sageattention" else asil_surum(ad))
    ad = types.ModuleType("diffusers.models.attention_dispatch")
    cagri = {}

    def cuda_cekirdek(**kw):
        cagri.update(kw)
    ad.sageattn_qk_int8_pv_fp16_cuda = cuda_cekirdek
    dm = types.ModuleType("diffusers.models")
    dm.attention_dispatch = ad
    monkeypatch.setitem(sys.modules, "diffusers.models", dm)
    monkeypatch.setitem(sys.modules, "diffusers.models.attention_dispatch", ad)
    return tmp_path, ad, cagri


class Donusturucu:
    def __init__(self, reddet=()):
        self.arka = None
        self.reddet = reddet

    def set_attention_backend(self, ad):
        if ad in self.reddet:
            raise RuntimeError("yok")
        self.arka = ad


class Pipe:
    def __init__(self, reddet=()):
        self.transformer = Donusturucu(reddet)


def _olcum(tmp, secim, gpu="NVIDIA A40"):
    Path(hizlandir.SAGE_SECIM).write_text(json.dumps({"gpu": gpu, "secim": secim}))


def test_olcum_yoksa_eski_davranis(ortam):
    p = Pipe()
    assert hizlandir.sage_cekirdegi()[0] == "sage"
    assert hizlandir.sage_ac(p) and p.transformer.arka == "sage" and p._sage_cekirdek == "sage"


def test_olcum_ayni_gpu_icin_kullanilir(ortam):
    tmp, ad, cagri = ortam
    _olcum(tmp, "cuda_fp16fp32")
    p = Pipe()
    assert hizlandir.sage_ac(p)
    assert p.transformer.arka == "_sage_qk_int8_pv_fp16_cuda" and p._sage_cekirdek == "cuda_fp16fp32"
    ad.sageattn_qk_int8_pv_fp16_cuda(q=1, k=2, v=3)  # diffusers'ın çağırdığı biçim
    assert cagri["pv_accum_dtype"] == "fp16+fp32"


def test_ikinci_ayar_sarmali_ust_uste_bindirmez(ortam):
    tmp, ad, cagri = ortam
    hizlandir._pv_birikim_ayarla("fp16+fp32")
    hizlandir._pv_birikim_ayarla("fp32")
    ad.sageattn_qk_int8_pv_fp16_cuda(q=1)
    assert cagri["pv_accum_dtype"] == "fp32"


def test_baska_gpu_olcumu_yok_sayilir(ortam):
    _olcum(ortam[0], "cuda", gpu="NVIDIA L40S")
    assert hizlandir.sage_cekirdegi()[0] == "sage"


def test_bozuk_olcum_dosyasi(ortam):
    Path(hizlandir.SAGE_SECIM).write_text("{bozuk")
    assert hizlandir.sage_cekirdegi()[0] == "sage"
    _olcum(ortam[0], "bilinmeyen")
    assert hizlandir.sage_cekirdegi()[0] == "sage"


def test_ortam_degiskeni_ezer(ortam, monkeypatch):
    _olcum(ortam[0], "cuda")
    monkeypatch.setenv("HIZ_SAGE_CEKIRDEK", "triton")
    assert hizlandir.sage_cekirdegi() == ("triton", "HIZ_SAGE_CEKIRDEK")


def test_cekirdek_acilamazsa_sage_e_doner(ortam):
    _olcum(ortam[0], "cuda")
    p = Pipe(reddet=("_sage_qk_int8_pv_fp16_cuda",))
    assert hizlandir.sage_ac(p)
    assert p.transformer.arka == "sage" and p._sage_cekirdek == "sage"


def test_cuda_cekirdeginde_derleme_tam_grafik_istemez(monkeypatch):
    """sageattention._fused nicemleme işlemleri pybind (torch.library kaydı yok): tam grafik izlenemez."""
    istenen = []

    class T:
        def compile_repeated_blocks(self, fullgraph):
            istenen.append(fullgraph)

    p = types.SimpleNamespace(transformer=T(), _sage_cekirdek="cuda")
    monkeypatch.setattr(hizlandir, "_torch_surum", lambda: (2, 6))
    monkeypatch.setattr(hizlandir, "derleme_onbellegi", lambda: None)
    hizlandir.derle(p)
    p._sage_cekirdek = "triton"
    hizlandir.derle(p)
    assert istenen == [False, True]


def test_sage_bench_secim_ve_yol():
    kod = (KOK / "video" / "runpod" / "sage_bench.py").read_text(encoding="utf-8")
    assert "75600" in kod or "21 * 45 * 80" in kod  # Wan 720p 81 kare belirteç sayısı
    assert "hizlandir.SAGE_SECIM" in kod and "ESIK_KOS" in kod
    # Dinamik kopya (13 Ara, Mert kuralı): tek tek isim yazılmıyor, video/runpod/*.py glob'u
    # sage_bench.py'yi otomatik kapsar.
    sh = (KOK / "video" / "runpod" / "sunucu_baslat.sh").read_text(encoding="utf-8")
    assert 'for SRC in "$LOCAL_REPO"/video/runpod/*.py' in sh
    assert (KOK / "video" / "runpod" / "sage_bench.py").is_file()
