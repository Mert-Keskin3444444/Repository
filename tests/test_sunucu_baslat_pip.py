"""sunucu_baslat.sh: --upgrade yalnızca diffusers (+ uyum kısıtları); transformers 5.x / hub 2.x'e sıçramasın."""

import re
from pathlib import Path

SH = Path(__file__).resolve().parents[1] / "video" / "runpod" / "sunucu_baslat.sh"


def _pip_komutlari():
    metin = SH.read_text(encoding="utf-8").replace("\\\n", " ")
    return [s for s in metin.splitlines() if re.search(r"-m pip install\b", s) and not s.lstrip().startswith("#")]


def test_upgrade_yalnizca_diffusers():
    for k in _pip_komutlari():
        if "--upgrade" in k or " -U " in k:
            paketler = [t for t in k.split("install", 1)[1].split() if not t.startswith("-")]
            # diffusers yükseltmesi transformers/hub kısıtlarıyla aynı çağrıda olmalı:
            # yalnız diffusers yükseltilirse hub 2.x'e çıkıp transformers 4.x'i kırar.
            assert paketler == ['"diffusers>=0.36.0"', '"transformers>=4.49.0,<5"', '"huggingface_hub<1.0"'], k


def test_transformers_5_altinda_sabit():
    hepsi = " ".join(_pip_komutlari())
    assert '"transformers>=4.49.0,<5"' in hepsi
    assert not re.search(r"(?<![\w\"])transformers(?![\w>=<\"])", hepsi)


def test_diffusers_wan_surumu():
    assert '"diffusers>=0.36.0"' in " ".join(_pip_komutlari())


def test_opentelemetry_146_alti_sabit_ve_kontrol_ediliyor():
    # otel-api 1.46 + fastapi 0.165: get_logger TypeError → her istek 500
    assert '"opentelemetry-api<1.46"' in " ".join(_pip_komutlari())
    metin = SH.read_text(encoding="utf-8")
    assert "m.version('opentelemetry-api')" in metin and "< (1, 46)" in metin
