"""1080p büyütme sonrası _wan_gpu_reload_worker hizlandir yerleşimini bozmamalı.

- yerlestir("gpu") düzeninde (_metin_mekik=True) metin kodlayıcı CPU'da kalmalı; aksi halde
  önbellekteki prompt'larla gelen sonraki isteklerde ~11 GB fazladan VRAM dolu kalıyordu.
- calistir OOM sonrası enable_model_cpu_offload'a geçtiyse .to('cuda') çağrılmamalı.
"""
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("PIL")

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"


class _Parca(torch.nn.Module):
    def __init__(self):
        super().__init__()
        self.cihaz = "cpu"

    def to(self, cihaz, *a, **k):  # GPU'suz CI: yalnızca hedefi kaydet
        self.cihaz = str(cihaz)
        return self


class _Pipe:
    def __init__(self, mekik):
        self.transformer, self.vae, self.text_encoder = _Parca(), _Parca(), _Parca()
        self._metin_mekik = mekik
        self.to_cagrilari = []

    @property
    def components(self):
        return {"transformer": self.transformer, "vae": self.vae, "text_encoder": self.text_encoder}

    def to(self, cihaz):
        self.to_cagrilari.append(cihaz)
        for m in self.components.values():
            m.to(cihaz)
        return self


@pytest.fixture
def workers(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD.parent.parent / "video"))
    monkeypatch.syspath_prepend(str(RUNPOD))
    import workers as w
    monkeypatch.setattr(w.torch.cuda, "empty_cache", lambda: None)
    monkeypatch.setattr(w.state, "PIPE_IS_I2V", False, raising=False)
    return w


def test_mekik_duzeninde_metin_kodlayici_cpuda_kalir(workers, monkeypatch):
    pipe = _Pipe(mekik=True)
    monkeypatch.setattr(workers.state, "PIPE", pipe, raising=False)
    workers._wan_gpu_reload_worker()
    assert pipe.transformer.cihaz == "cuda" and pipe.vae.cihaz == "cuda"
    assert pipe.text_encoder.cihaz == "cpu"
    assert pipe.to_cagrilari == []  # metin kodlayıcı geçici olarak bile GPU'ya gitmemeli


def test_mekik_kapaliyken_metin_kodlayici_gpuda(workers, monkeypatch):
    pipe = _Pipe(mekik=False)  # >=64 GB kart: hepsi GPU'da
    monkeypatch.setattr(workers.state, "PIPE", pipe, raising=False)
    workers._wan_gpu_reload_worker()
    assert pipe.text_encoder.cihaz == "cuda"


def test_offload_hooklari_varken_to_cuda_cagrilmaz(workers, monkeypatch):
    pipe = _Pipe(mekik=False)
    pipe.transformer._hf_hook = object()  # enable_model_cpu_offload sonrası
    monkeypatch.setattr(workers.state, "PIPE", pipe, raising=False)
    workers._wan_gpu_reload_worker()
    assert pipe.to_cagrilari == []
