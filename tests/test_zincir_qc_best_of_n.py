"""zincir: best-of-N fallback, per-scene CLIP prompt, MAX_RETRY sabiti."""
import importlib.util
from pathlib import Path

import numpy as np
import pytest

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"


@pytest.fixture(scope="module")
def z():
    spec = importlib.util.spec_from_file_location("zincir", RUNPOD / "zincir.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.fixture(scope="module")
def qc_mod():
    spec = importlib.util.spec_from_file_location("qc_kapisi", RUNPOD / "qc_kapisi.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _kare(r=128, g=128, b=128, h=4, w=4):
    return np.tile(np.array([r, g, b], np.uint8), (h, w, 1))


def _boru(n_kare=5):
    def uret(k, bas, deneme):
        out = []
        for i in range(n_kare):
            f = bas.astype(np.int16) + i
            out.append(np.clip(f, 0, 255).astype(np.float32) / 255.0)
        return np.stack(out)
    return uret


# ---------------------------------------------------------------------------
# 1. MAX_RETRY sabiti qc_kapisi'nde tanımlı ve 2'ye eşit
# ---------------------------------------------------------------------------
def test_max_retry_sabiti(qc_mod):
    assert hasattr(qc_mod, "MAX_RETRY"), "qc_kapisi.py'de MAX_RETRY sabiti eksik"
    assert qc_mod.MAX_RETRY == 2


# ---------------------------------------------------------------------------
# 2. LOW_QUALITY_MIN_SCORE sabiti tanımlı
# ---------------------------------------------------------------------------
def test_low_quality_min_score_sabiti(qc_mod):
    assert hasattr(qc_mod, "LOW_QUALITY_MIN_SCORE"), "qc_kapisi.py'de LOW_QUALITY_MIN_SCORE sabiti eksik"
    assert 0.0 < qc_mod.LOW_QUALITY_MIN_SCORE < 1.0


# ---------------------------------------------------------------------------
# 3. Best-of-N: skor LOW_QUALITY_MIN_SCORE (0.17) üzerindeyse status=low_quality_warning
# ---------------------------------------------------------------------------
def test_best_of_n_low_quality_warning(z):
    """Tüm denemeler reroll=True; skor 0.18 → best-of-N fallback uyarısıyla devam."""
    deneme_no = []

    def qc(k, frames, **kwargs):
        deneme_no.append(len(deneme_no))
        return {
            "reroll": True,
            "errors": ["prompt_mismatch"],
            "checks": {"alignment": {"score": 0.18}},
        }

    logs = []
    z.zincir_uret(
        uret_klip=_boru(),
        n_klip=1,
        capa=lambda k: _kare(),
        qc=qc,
        max_deneme=2,
        log=logs.append,
    )
    assert any("best-of-N" in msg or "low_quality_warning" in msg or "uyarı" in msg.lower() for msg in logs), \
        f"best-of-N log mesajı bekleniyor; alınan: {logs}"
    assert len(deneme_no) == 2, "max_deneme=2 ile tam 2 deneme bekleniyor"


# ---------------------------------------------------------------------------
# 4. Best-of-N: skor LOW_QUALITY_MIN_SCORE (0.17) altındaysa da en iyi deneme (qc_failed); skor yoksa son
# ---------------------------------------------------------------------------
def test_best_of_n_esik_altinda_en_iyi_deneme_qc_failed(z):
    """Skorlar 0.12 ve 0.10 — eşik altı: yine en iyi (ilk) deneme teslim edilir, qc_failed loglanır."""
    skorlar = iter([0.12, 0.10])

    def qc(k, frames, **kwargs):
        return {"reroll": True, "errors": ["prompt_mismatch"],
                "checks": {"alignment": {"score": next(skorlar)}}}

    uretilen = []

    def boru(k, bas, deneme):
        kareler = [np.full((8, 8, 3), 10 * (deneme + 1), np.uint8) for _ in range(3)]
        uretilen.append(deneme)
        return kareler

    logs = []
    sonuc = z.zincir_uret(uret_klip=boru, n_klip=1, capa=lambda k: _kare(), qc=qc,
                          max_deneme=2, log=logs.append)
    assert uretilen == [0, 1]
    assert int(sonuc[0][0][0, 0, 0]) == 10          # ilk (skoru yüksek) denemenin kareleri
    assert any("qc_failed" in m and "0.120" in m for m in logs), logs


def test_best_of_n_skor_yoksa_son_deneme(z):
    def qc(k, frames, **kwargs):
        return {"reroll": True, "errors": ["blurry"]}

    def boru(k, bas, deneme):
        return [np.full((8, 8, 3), 10 * (deneme + 1), np.uint8) for _ in range(3)]

    logs = []
    sonuc = z.zincir_uret(uret_klip=boru, n_klip=1, capa=lambda k: _kare(), qc=qc,
                          max_deneme=2, log=logs.append)
    assert int(sonuc[0][0][0, 0, 0]) == 20          # son deneme
    assert any("en son üretimle devam (qc_failed)" in m for m in logs), logs


# ---------------------------------------------------------------------------
# 5. Per-scene CLIP prompt: qc callable'ına doğru prompt geçiliyor
# ---------------------------------------------------------------------------
def test_per_scene_prompt_gecilir(z):
    """scene_prompts verildiğinde qc, her klip için doğru prompt= kwarg almalı."""
    alinan_promptlar = []

    def qc(k, frames, **kwargs):
        alinan_promptlar.append(kwargs.get("prompt"))
        return {}

    z.zincir_uret(
        uret_klip=_boru(),
        n_klip=3,
        capa=lambda k: _kare(),
        qc=qc,
        max_deneme=1,
        scene_prompts=["sahne A", "sahne B", "sahne C"],
    )
    assert alinan_promptlar == ["sahne A", "sahne B", "sahne C"], \
        f"Beklenen: ['sahne A', 'sahne B', 'sahne C'], alınan: {alinan_promptlar}"


# ---------------------------------------------------------------------------
# 6. Per-scene prompt verilmezse qc kwargs boş çağrılır (eski davranış korunur)
# ---------------------------------------------------------------------------
def test_scene_prompts_verilmezse_kwargs_bos(z):
    alinan_kwargs = []

    def qc(k, frames, **kwargs):
        alinan_kwargs.append(kwargs)
        return {}

    z.zincir_uret(
        uret_klip=_boru(),
        n_klip=2,
        capa=lambda k: _kare(),
        qc=qc,
        max_deneme=1,
    )
    assert all(kw == {} for kw in alinan_kwargs), \
        f"scene_prompts verilmediğinde kwargs boş olmalı; alınan: {alinan_kwargs}"


# ---------------------------------------------------------------------------
# 7. Best-of-N: QC geçerse normal akış (best-of-N fallback tetiklenmez)
# ---------------------------------------------------------------------------
def test_qc_gecince_best_of_n_tetiklenmez(z):
    def qc(k, frames, **kwargs):
        return {"reroll": False, "checks": {"alignment": {"score": 0.95}}}

    logs = []
    z.zincir_uret(
        uret_klip=_boru(),
        n_klip=1,
        capa=lambda k: _kare(),
        qc=qc,
        max_deneme=2,
        log=logs.append,
    )
    assert not any("best-of-N" in msg or "low_quality_warning" in msg for msg in logs), \
        f"QC geçince fallback loglanmamalı; alınan: {logs}"
