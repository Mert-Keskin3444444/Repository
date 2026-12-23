"""Faz F ses ölçümü (H4): çıktı -20.0 LUFS geldi, hedef -16.0.
S3 seviye hedefi + QC uyarısı, S4 kuyruk sıfırları, S6 DC/rumble."""
import importlib.util
import json
import os
import subprocess
import sys

import numpy as np
import pytest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _yukle(ad, yol):
    spec = importlib.util.spec_from_file_location(ad, yol)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[ad] = mod
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def sm():
    return _yukle("sfx_miks_h4", os.path.join(KOK, "video", "runpod", "sfx_miks.py"))


@pytest.fixture(scope="module")
def qc():
    return _yukle("qc_kapisi_h4", os.path.join(KOK, "video", "runpod", "qc_kapisi.py"))


# ----------------------------------------------------------------- S3: seviye hedefi
def test_faz_f_durumu_artik_limitli_loudnorma_duser(sm):
    """Faz F: -20.0 LUFS ölçüldü, tepe -1.5'te kesildi. Doğrusal kazanç hedefin 4 LU altında kalıyor."""
    x = (0.1 * np.sin(2 * np.pi * 300 * np.arange(48000) / 48000)).astype(np.float32)
    y, af = sm.yayin_seviyesi(x, olc=lambda _: (-20.0, -1.5))
    assert af and "loudnorm" in af[1] and f"I={sm.HEDEF_LUFS}" in af[1] and f"TP={sm.TAVAN_DBTP}" in af[1]


def test_dogrusal_kazanc_hedefe_yetiyorsa_loudnorm_yok(sm):
    x = (0.1 * np.sin(2 * np.pi * 300 * np.arange(48000) / 48000)).astype(np.float32)
    y, af = sm.yayin_seviyesi(x, olc=lambda _: (-20.0, -6.0))   # +4 dB gerek, tepe +4.5 dB izinli
    assert af == []
    oran = np.sqrt((y.astype(np.float64) ** 2).mean()) / np.sqrt((x.astype(np.float64) ** 2).mean())
    assert abs(20 * np.log10(oran) - 4.0) < 0.1


def test_tolerans_sinirinda_kabul(sm):
    """Hedefin tam SEVIYE_TOLERANS kadar altı hâlâ kabul (sınır dışına taşmaz)."""
    x = (0.1 * np.sin(2 * np.pi * 300 * np.arange(48000) / 48000)).astype(np.float32)
    tp = sm.TAVAN_DBTP - (sm.HEDEF_LUFS - sm.SEVIYE_TOLERANS - (-20.0))
    _, af = sm.yayin_seviyesi(x, olc=lambda _: (-20.0, tp))
    assert af == []


def test_sessiz_karisima_dokunulmaz(sm):
    x = np.zeros(4096, np.float32)
    y, af = sm.yayin_seviyesi(x, olc=lambda _: None)
    assert af == [] and y is x


# ----------------------------------------------------------------- S6: DC / rumble
def test_dc_temizlenir(sm):
    x = np.full(48000, 0.2, np.float32)
    y = sm.dc_rumble_temizle(x)
    assert abs(float(y.mean())) < 1e-4 and np.abs(y).max() < 0.01


def test_1khz_sinus_korunur(sm):
    t = np.arange(48000) / 48000
    x = (0.5 * np.sin(2 * np.pi * 1000 * t)).astype(np.float32)
    y = sm.dc_rumble_temizle(x)
    assert abs(float(np.sqrt((y ** 2).mean()) / np.sqrt((x ** 2).mean())) - 1.0) < 0.01


@pytest.mark.parametrize("frekans,ust_sinir", [(5, 0.25), (10, 0.45), (25, 0.75)])
def test_rumble_bastirilir(sm, frekans, ust_sinir):
    """Birinci derece yüksek geçiren: 25 Hz'de -3 dB (0.707), altında giderek daha fazla."""
    t = np.arange(48000) / 48000
    x = (0.5 * np.sin(2 * np.pi * frekans * t)).astype(np.float32)
    y = sm.dc_rumble_temizle(x)
    assert np.sqrt((y ** 2).mean()) < ust_sinir * np.sqrt((x ** 2).mean())


def test_yatak_dc_suzgecinden_gecer(sm):
    """Faz F S6: DC yatakla birlikte 3. saniyeden sonra geliyordu (-0.013'e kadar)."""
    t = np.arange(48000 * 3) / 48000
    x = (0.3 * np.sin(2 * np.pi * 300 * t) - 0.2).astype(np.float32)
    y = sm.yatak_rampalari(x)
    orta = y[48000:96000]                       # giriş/çıkış rampalarının dışı
    assert abs(float(orta.mean())) < 1e-3
    assert np.sqrt((orta ** 2).mean()) > 0.15   # 300 Hz içerik duruyor


def test_konusma_ve_efekt_suzgece_girmez(sm):
    """Süzgeç yalnız yatakta: karışım ölçümü ve kazancı ham sinyal üzerinden (ducking ölçümü bozulmasın)."""
    t = np.arange(48000) / 48000
    x = (0.5 * np.sin(2 * np.pi * 300 * t)).astype(np.float32)
    y, af = sm.yayin_seviyesi(x, olc=lambda _: (-16.0, -6.0))
    assert af == [] and np.allclose(y, x, atol=1e-6)


def test_cok_kisa_dizi_patlamaz(sm):
    y = sm.dc_rumble_temizle(np.full(10, 0.5, np.float32))
    assert len(y) == 10 and abs(float(y.mean())) < 0.01
    assert len(sm.dc_rumble_temizle(np.zeros(0, np.float32))) == 0
    assert len(sm.dc_rumble_temizle(np.zeros(1, np.float32))) == 1


# ----------------------------------------------------------------- S4: kuyruk sıfırları
def test_kisa_sahne_parcasi_sifirla_doldurulmaz(sm):
    """Faz F S4: son 60 ms birebir dijital sessizlikti (içerik 9.9400 s'de bir örnekte sıfıra düşüyordu)."""
    n = 48000
    kisa = (0.2 * np.sin(2 * np.pi * 200 * np.arange(n - 2880) / 48000)).astype(np.float32)
    out = sm.sahne_birlestir([kisa], [0.0, n / 48000], n)
    assert len(out) == n
    son = out[-2880:]
    assert np.sqrt((son.astype(np.float64) ** 2).mean()) > 0.05, "kuyruk hâlâ sıfır dolgu"
    sifir = np.abs(out) < 1e-9                      # sinüsün sıfır geçişleri tek örnektir
    en_uzun, sayac = 0, 0
    for b in sifir:
        sayac = sayac + 1 if b else 0
        en_uzun = max(en_uzun, sayac)
    assert en_uzun < 480, f"birebir sıfır bloğu kaldı ({en_uzun} örnek)"


def test_asiri_kisa_parca_yine_de_calisir(sm):
    n = 48000
    cok_kisa = np.full(100, 0.1, np.float32)
    out = sm.sahne_birlestir([cok_kisa], [0.0, n / 48000], n)
    assert len(out) == n and np.isfinite(out).all()


def test_tam_uzunlukta_parca_degismez(sm):
    n = 4800
    x = (0.3 * np.sin(2 * np.pi * 100 * np.arange(n) / 48000)).astype(np.float32)
    out = sm.sahne_birlestir([x], [0.0, n / 48000], n)
    assert np.allclose(out, x, atol=1e-6)


# ----------------------------------------------------------------- S3: QC kapısı uyarısı
def test_qc_esikleri_hedefi_tasiyor(qc, sm):
    assert qc.DEFAULT_THRESHOLDS["audio_lufs_hedef"] == sm.HEDEF_LUFS
    assert qc.DEFAULT_THRESHOLDS["audio_lufs_tolerans"] > 0


def _ses_videosu(yol, db):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=128x72:d=2:r=30",
                    "-f", "lavfi", "-i", "sine=f=300:d=2", "-af", f"volume={db}dB", "-shortest",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(yol)], check=True)


def test_hedeften_sapma_uyari_verir_ama_reddetmez(qc, tmp_path):
    """Faz F: -20.0 LUFS, -23..-9 penceresinden geçti ve hiçbir şey uyarmadı."""
    v = tmp_path / "kisik.mp4"
    _ses_videosu(v, 2)      # ölçüldü: -19.9 LUFS, -23..-9 penceresinin içinde
    r = qc.check_audio(str(v), qc.DEFAULT_THRESHOLDS)
    if r.get("skipped"):
        pytest.skip("ölçüm atlandı")
    assert r["pass"] is True, "sapma işi reddetmemeli"
    assert abs(r["integrated_lufs"] - (-16.0)) > 1.0
    assert "audio_level_off_target" in r.get("seviye_uyarisi", "")


def test_hedefteki_ses_uyari_vermez(qc, tmp_path):
    v = tmp_path / "hedef.mp4"
    _ses_videosu(v, 6)      # ölçüldü: -15.9 LUFS
    r = qc.check_audio(str(v), qc.DEFAULT_THRESHOLDS)
    if r.get("skipped"):
        pytest.skip("ölçüm atlandı")
    if abs(r.get("integrated_lufs", -99) - (-16.0)) <= 1.0:
        assert "seviye_uyarisi" not in r


def test_tamamen_sessiz_iz_json_yanitini_bozmaz(qc, tmp_path):
    """loudnorm sessiz izde -inf verir; sonuç /status yanıtında JSON'a yazılabilmeli."""
    v = tmp_path / "sessiz.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc=s=160x120:r=60:d=2",
                    "-f", "lavfi", "-i", "anullsrc", "-shortest", "-c:a", "aac", str(v)], check=True)
    r = qc.check_audio(str(v), qc.DEFAULT_THRESHOLDS)
    if r.get("skipped"):
        pytest.skip("ölçüm atlandı")
    assert r["pass"] is False and "audio_too_quiet" in r["errors"][0] and r["integrated_lufs"] is None
    json.dumps(r, allow_nan=False)
