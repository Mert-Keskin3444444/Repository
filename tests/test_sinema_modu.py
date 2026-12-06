"""Sinema kalite modu (isteğe bağlı): turbo LoRA iptal, 25 adım, CFG 5, 480p üretim + 4K/24 büyütme.

Turbo (LightX2V) LoRA ağırlıklara fuse edildiği için kapatılamaz; sinema isteğinde aynı LoRA -1 ağırlıklı
adaptör olarak eklenir (W_fuse - BA = W) ve istek sonunda mutlaka kaldırılır (kalırsa sonraki hızlı
istekler turbo'suz, 4 adımda bulanık üretir).
"""
import sys
from pathlib import Path

import pytest

pytest.importorskip("torch")
pytest.importorskip("PIL")

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"


@pytest.fixture
def sm(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui", "qc_kapisi"):
        sys.modules.pop(m, None)
    import server_main
    monkeypatch.setattr(server_main, "_PROMPT_PARSER_OK", False)
    return server_main


def test_varsayilanlar(sm, monkeypatch):
    monkeypatch.setattr(sm.state, "USING_LORA", True)
    r = sm.GenerateRequest(prompt="iki dansçı stüdyoda dans ediyor", sinema=True)
    sm._validate_generate_request(r)
    assert (r.steps, r.guidance, r.resolution) == (25, 5.0, "4k")


def test_istemci_degerleri_korunur(sm, monkeypatch):
    monkeypatch.setattr(sm.state, "USING_LORA", True)
    r = sm.GenerateRequest(prompt="x", sinema=True, steps=30, guidance=4.0, resolution="1080p")
    sm._validate_generate_request(r)
    assert (r.steps, r.guidance, r.resolution) == (30, 4.0, "1080p")


def test_varsayilan_kapali_hizli_mod_degismez(sm, monkeypatch):
    monkeypatch.setattr(sm.state, "USING_LORA", True)
    r = sm.GenerateRequest(prompt="x")
    sm._validate_generate_request(r)
    assert not r.sinema and r.steps == 4 and r.guidance == 1.0


def test_kaynak_480p_uretim_iki_yolda():
    s = (RUNPOD / "server_main.py").read_text(encoding="utf-8")
    assert s.count("if req.sinema:  # sinema: 480p üretim") == 2
    assert "turbo_kapali=bool(getattr(req, \"sinema\", False))" in s


class _Pipe:
    def __init__(self, set_hata=False):
        self.olay = []
        self.set_hata = set_hata

    def load_lora_weights(self, d, weight_name=None, adapter_name=None):
        self.olay.append(("load", adapter_name))

    def set_adapters(self, adlar, adapter_weights=None):
        if self.set_hata:
            raise RuntimeError("peft yok")
        self.olay.append(("set", tuple(adlar), tuple(adapter_weights)))

    def delete_adapters(self, adlar):
        self.olay.append(("delete", tuple(adlar)))


def _calistir(sm, monkeypatch, tmp_path, pipe, turbo_kapali=True, lora_path=None):
    lora = tmp_path / "lightx2v.safetensors"
    lora.write_bytes(b"x")
    monkeypatch.setattr(sm.state, "PIPE", pipe, raising=False)
    monkeypatch.setattr(sm.state, "USING_LORA", True)
    monkeypatch.setattr(sm.state, "FUSED_LORA_PATH", str(lora), raising=False)
    monkeypatch.setattr(sm.state, "PIPE_IS_I2V", False, raising=False)
    # n_clips=0: üretim döngüsü çalışmaz, yalnız LoRA kurulum/temizlik yolu sınanır
    return sm.workers._generate_clips_worker("p", "n", 832, 480, 81, 0, 25, 5.0, 1, "ts", "u", None,
                                             lora_path, 1.0, None, turbo_kapali=turbo_kapali)


def test_turbo_iptal_eklenir_ve_kaldirilir(sm, monkeypatch, tmp_path):
    p = _Pipe()
    _calistir(sm, monkeypatch, tmp_path, p)
    assert ("load", "turbo_iptal") in p.olay
    assert ("set", ("turbo_iptal",), (-1.0,)) in p.olay
    assert p.olay[-1] == ("delete", ("turbo_iptal",))


def test_ozel_lora_ile_birlikte(sm, monkeypatch, tmp_path):
    p = _Pipe()
    ozel = tmp_path / "stil.safetensors"
    ozel.write_bytes(b"x")
    _calistir(sm, monkeypatch, tmp_path, p, lora_path=str(ozel))
    assert ("set", ("req_custom", "turbo_iptal"), (1.0, -1.0)) in p.olay
    silinen = [o[1] for o in p.olay if o[0] == "delete"]
    assert ("turbo_iptal",) in silinen and ("req_custom",) in silinen


def test_hizli_modda_dokunulmaz(sm, monkeypatch, tmp_path):
    p = _Pipe()
    _calistir(sm, monkeypatch, tmp_path, p, turbo_kapali=False)
    assert p.olay == []


def test_iptal_basarisizsa_adaptor_temizlenir(sm, monkeypatch, tmp_path):
    p = _Pipe(set_hata=True)
    _calistir(sm, monkeypatch, tmp_path, p)
    assert ("delete", ("turbo_iptal",)) in p.olay


def test_model_loader_fuse_yolunu_kaydeder():
    s = (RUNPOD / "model_loader.py").read_text(encoding="utf-8")
    assert s.count("state.FUSED_LORA_PATH = lora_path") == 2
