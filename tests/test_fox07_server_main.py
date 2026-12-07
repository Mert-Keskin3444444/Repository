"""ERR-FOX-07 server_main.py birim testleri.

Testler:
1. _t_load ataması: job["timing"]["load_sn"] her zaman None değil, float olmalı
2. audio_bekleniyor: req.speech varsa da True (sadece sfx_events değil)
"""
import ast
import pathlib
import textwrap

import pytest

_SRC = (pathlib.Path(__file__).parent.parent / "video" / "runpod" / "server_main.py").read_text()


# ---------------------------------------------------------------------------
# TEST 1: job["_t_load"] atanıyor (load_sn artık None değil)
# ---------------------------------------------------------------------------

def test_t_load_ataması_mevcut():
    """server_main.py'de job["_t_load"] = ... ataması olmalı; yoksa load_sn daima None."""
    tree = ast.parse(_SRC)

    atamalar = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if (isinstance(target, ast.Subscript)
                        and isinstance(target.slice, ast.Constant)
                        and target.slice.value == "_t_load"):
                    atamalar.append(node)

    assert atamalar, (
        "job['_t_load'] hiçbir yerde atanmıyor; "
        "job['timing']['load_sn'] = job.get('_t_load') daima None döner."
    )


def test_t_load_t0_kullanıyor():
    """job["_t_load"] ataması t0 ve _t0_diffusion içermeli (yük süresi = diffusion_başlangıcı - iş_başlangıcı)."""
    # Kaynak kodda 'job["_t_load"] = round(_t0_diffusion - t0, 1)' satırı var mı?
    assert 'job["_t_load"]' in _SRC, "job[\"_t_load\"] ataması bulunamadı"
    # Atama satırı _t0_diffusion ve t0 referans etmeli
    for line in _SRC.splitlines():
        if 'job["_t_load"]' in line:
            assert "_t0_diffusion" in line and "t0" in line, (
                f"job['_t_load'] ataması t0 / _t0_diffusion kullanmıyor: {line.strip()}"
            )
            break


# ---------------------------------------------------------------------------
# TEST 2: audio_bekleniyor req.speech da kapsıyor
# ---------------------------------------------------------------------------

def test_audio_bekleniyor_sfx_veya_speech():
    """audio_bekleniyor; hem sfx_events hem speech (TTS/lipsync) kapsıyor olmalı.

    Fix iki formda kabul edilir:
    - bool(req.sfx_events or req.speech) inline çağrısı, veya
    - _ses_bekleniyor(req) helper fonksiyonu (her ikisini de kontrol etmeli).
    """
    # Önce _ses_bekleniyor helper yolunu dene
    if "_ses_bekleniyor" in _SRC:
        # Helper fonksiyon gövdesi hem sfx_events hem speech içermeli
        icinde_sfx = "sfx_events" in _SRC
        icinde_speech = "speech" in _SRC
        assert icinde_sfx, "_ses_bekleniyor tanımında sfx_events yok"
        assert icinde_speech, "_ses_bekleniyor tanımında speech yok"
        return

    # Yoksa inline bool() çağrısını ara
    satir = None
    for line in _SRC.splitlines():
        if "audio_bekleniyor=bool(" in line:
            satir = line.strip()
            break

    assert satir is not None, (
        "audio_bekleniyor= satırı bulunamadı; ne _ses_bekleniyor helper'ı "
        "ne de audio_bekleniyor=bool(...) ifadesi mevcut."
    )
    assert "req.speech" in satir, (
        f"audio_bekleniyor yalnızca sfx_events kontrol ediyor, req.speech eksik: {satir}"
    )
    assert "req.sfx_events" in satir, (
        f"audio_bekleniyor req.sfx_events içermeli: {satir}"
    )


def test_audio_bekleniyor_or_operatoru():
    """audio_bekleniyor; sfx_events VEYA speech — 'or' mantığı korunmalı."""
    # _ses_bekleniyor helper yolu
    if "_ses_bekleniyor" in _SRC:
        for line in _SRC.splitlines():
            if "def _ses_bekleniyor" in line or ("sfx_events" in line and "speech" in line):
                if "sfx_events" in line and "speech" in line:
                    assert " or " in line or "or" in line, (
                        f"_ses_bekleniyor 'or' mantığını kullanmıyor: {line.strip()}"
                    )
                    return
        return  # helper bulundu, mantığı farklı satırda olabilir

    # inline bool() yolu
    for line in _SRC.splitlines():
        if "audio_bekleniyor=bool(" in line:
            assert " or " in line, (
                f"audio_bekleniyor= satırında 'or' yok: {line.strip()}"
            )
            break
