"""Adım 4b: çok adımlı modda isteğe bağlı First Block Cache + I2V yolunda SageAttention/torch.compile.
GPU gerekmez: dönüştürücüler sahte, model_loader kaynak kodu AST ile okunur."""
import ast
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "video"))
import hizlandir


class SahteDonusturucu:
    def __init__(self, hata=False):
        self.config = None
        self.kapatildi = False
        self.hata = hata

    def enable_cache(self, config):
        if self.hata:
            raise RuntimeError("desteklenmiyor")
        self.config = config

    def disable_cache(self):
        self.kapatildi = True


class SahtePipe:
    def __init__(self, ikinci=False, hata=False):
        self.transformer = SahteDonusturucu(hata=hata)
        self.transformer_2 = SahteDonusturucu() if ikinci else None


@pytest.mark.parametrize("deger,beklenen", [
    (None, None), ("", None), ("0", None), ("off", None), ("kapalı", None),
    ("abc", None), ("-0.1", None), ("0.05", 0.05), ("0.1", 0.1),
])
def test_onbellek_esigi_ortamdan(monkeypatch, deger, beklenen):
    if deger is None:
        monkeypatch.delenv("HIZ_ONBELLEK", raising=False)
    else:
        monkeypatch.setenv("HIZ_ONBELLEK", deger)
    assert hizlandir.onbellek_esigi() == beklenen


def test_varsayilan_kapali(monkeypatch):
    monkeypatch.delenv("HIZ_ONBELLEK", raising=False)
    pipe = SahtePipe()
    assert hizlandir.adim_onbellegi_ac(pipe, 25) == []
    assert pipe.transformer.config is None


def test_turbo_adimlarina_dokunmaz(monkeypatch):
    monkeypatch.setenv("HIZ_ONBELLEK", "0.05")
    pipe = SahtePipe()
    assert hizlandir.adim_onbellegi_ac(pipe, 4) == []
    assert hizlandir.adim_onbellegi_ac(pipe, hizlandir.ONBELLEK_MIN_ADIM - 1) == []
    assert pipe.transformer.config is None


def test_sinema_adiminda_acilir_ve_kapanir(monkeypatch):
    monkeypatch.setenv("HIZ_ONBELLEK", "0.05")
    pipe = SahtePipe(ikinci=True)  # Wan2.2 MoE: iki dönüştürücü
    acik = hizlandir.adim_onbellegi_ac(pipe, 25)
    assert acik == [pipe.transformer, pipe.transformer_2]
    assert pipe.transformer.config.threshold == pytest.approx(0.05)
    hizlandir.adim_onbellegi_kapat(acik)
    assert pipe.transformer.kapatildi and pipe.transformer_2.kapatildi


def test_acik_esik_ortami_ezer(monkeypatch):
    monkeypatch.delenv("HIZ_ONBELLEK", raising=False)
    pipe = SahtePipe()
    assert hizlandir.adim_onbellegi_ac(pipe, 50, esik=0.08) == [pipe.transformer]
    assert pipe.transformer.config.threshold == pytest.approx(0.08)


def test_acilamazsa_uretim_dusmez(monkeypatch):
    monkeypatch.setenv("HIZ_ONBELLEK", "0.05")
    assert hizlandir.adim_onbellegi_ac(SahtePipe(hata=True), 25) == []


def test_kapatma_hatasi_yutulur():
    class Bozuk(SahteDonusturucu):
        def disable_cache(self):
            raise RuntimeError("x")
    hizlandir.adim_onbellegi_kapat([Bozuk()])  # istisna fırlatmamalı


def _fonksiyon_kaynagi(yol, ad):
    kaynak = yol.read_text(encoding="utf-8")
    for node in ast.walk(ast.parse(kaynak)):
        if isinstance(node, ast.FunctionDef) and node.name == ad:
            return ast.get_source_segment(kaynak, node)
    raise AssertionError(f"{ad} bulunamadı")


def test_i2v_yolunda_sage_ve_derleme():
    kod = _fonksiyon_kaynagi(KOK / "video" / "runpod" / "model_loader.py", "_load_i2v_model")
    assert "sage_ac(pipe)" in kod and "derle(pipe)" in kod
    # derleme yalnızca GPU yerleşiminde ve state.PIPE atanmadan önce
    assert '== "gpu"' in kod
    assert kod.index("derle(pipe)") < kod.index("state.PIPE ")


def test_worker_onbellegi_finally_ile_kapatir():
    kod = _fonksiyon_kaynagi(KOK / "video" / "runpod" / "workers.py", "_generate_clips_worker")
    ac = kod.index("adim_onbellegi_ac(state.PIPE, steps)")
    kapat = kod.index("adim_onbellegi_kapat(_onbellek)")
    assert ac < kod.index("finally:") < kapat
