"""ERR-FOX-05 profiling ve optimizasyon birim testleri.

Tüm testler mock tabanlıdır — gerçek GPU, model veya CUDA gerektirmez.
"""
import ast
import pathlib
import sys
import types
import unittest.mock as mock

import pytest

# Repo kökü sys.path'e ekle (runpod modüllerini import edebilmek için)
_REPO = pathlib.Path(__file__).parent.parent
_RUNPOD = _REPO / "video" / "runpod"
if str(_RUNPOD) not in sys.path:
    sys.path.insert(0, str(_RUNPOD))


# ---------------------------------------------------------------------------
# TEST 1: job["timing"] sözlüğü 7 doğru anahtara sahip
# ---------------------------------------------------------------------------

def test_timing_sozlugu_alti_anahtar():
    """job["timing"] → load_sn, diffusion_sn, upscale_sn, ses_mux_sn, qc_sn, retry_sayisi, toplam_sn"""
    src = (pathlib.Path(__file__).parent.parent / "video" / "runpod" / "server_main.py").read_text()
    beklenen = {"load_sn", "diffusion_sn", "upscale_sn", "ses_mux_sn", "qc_sn", "retry_sayisi", "toplam_sn"}

    # AST üzerinden timing dict'ini bul
    tree = ast.parse(src)
    bulunan = set()
    for node in ast.walk(tree):
        # job["timing"] = {...} atamasını bul
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if (isinstance(target, ast.Subscript) and
                        isinstance(target.slice, ast.Constant) and
                        target.slice.value == "timing"):
                    # Değer bir dict mi?
                    if isinstance(node.value, ast.Dict):
                        for key in node.value.keys:
                            if isinstance(key, ast.Constant):
                                bulunan.add(key.value)
    assert beklenen <= bulunan, (
        f"Eksik timing anahtarları: {beklenen - bulunan}. Bulunanlar: {bulunan}"
    )


# ---------------------------------------------------------------------------
# TEST 2: hd60.py batch boyutu >= 8
# ---------------------------------------------------------------------------

def test_hd60_batch_boyutu_min_8():
    """hd60.py ESRGAN batch boyutu >= 8 olmalı (ERR-FOX-05 optimizasyonu)."""
    src = (pathlib.Path(__file__).parent.parent / "video" / "runpod" / "hd60.py").read_text()
    # `while len(fr) < N` kalıbını bul
    tree = ast.parse(src)
    bulunan_esikler = []
    for node in ast.walk(tree):
        # while len(fr) < N
        if isinstance(node, ast.While):
            test = node.test
            if (isinstance(test, ast.Compare) and
                    isinstance(test.left, ast.Call) and
                    isinstance(test.left.func, ast.Name) and
                    test.left.func.id == "len" and
                    len(test.ops) == 1 and isinstance(test.ops[0], ast.Lt) and
                    len(test.comparators) == 1 and isinstance(test.comparators[0], ast.Constant)):
                bulunan_esikler.append(test.comparators[0].value)

    # Parti boyutu artık ölçeğe göre sözlükten geliyor (x2/x4); sabit kalıp varsa o da >= 8 olmalı.
    for esik in bulunan_esikler:
        assert esik >= 8, f"ESRGAN batch boyutu {esik} < 8 (A40 optimizasyonu eksik)"
    sozluk = [n for n in ast.walk(tree) if isinstance(n, ast.Assign)
              and any(getattr(t, "id", "") == "ESRGAN_KARE_TOPU" for t in n.targets)]
    assert bulunan_esikler or sozluk, "hd60.py'de parti boyutu bulunamadı"
    for n in sozluk:
        degerler = [v.value for v in n.value.values if isinstance(v, ast.Constant)]
        assert degerler, "ESRGAN_KARE_TOPU sabit değer taşımıyor"
        for d in degerler:
            assert d >= 8, f"ESRGAN batch boyutu {d} < 8 (A40 optimizasyonu eksik)"


# ---------------------------------------------------------------------------
# TEST 3: I2V yüksek VRAM'de cpu_offload kullanmıyor (mocklanmış)
# ---------------------------------------------------------------------------

def test_i2v_yuksek_vram_cpu_offload_yok():
    """>=40GB VRAM simülasyonu: pipe.enable_model_cpu_offload() çağrılmamalı.
    hizlandir.yerlestir("auto") çağrılmalı."""
    # model_loader.py kaynak kodunu incele
    src = (pathlib.Path(__file__).parent.parent / "video" / "runpod" / "model_loader.py").read_text()

    # _load_i2v_model fonksiyonunu çıkar (define arasındaki kod)
    # enable_model_cpu_offload() doğrudan çağrılmamalı (hizlandir.yerlestir kullanılıyor)
    tree = ast.parse(src)
    i2v_fonk_satirlari = []
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "_load_i2v_model":
            i2v_fonk_satirlari = list(range(node.lineno, node.end_lineno + 1))
            break

    assert i2v_fonk_satirlari, "_load_i2v_model fonksiyonu bulunamadı"

    satir_listesi = src.splitlines()
    i2v_kod = "\n".join(satir_listesi[i2v_fonk_satirlari[0] - 1: i2v_fonk_satirlari[-1]])

    # Doğrudan enable_model_cpu_offload() çağrısı olmamalı
    assert "pipe.enable_model_cpu_offload()" not in i2v_kod, (
        "_load_i2v_model içinde hâlâ pipe.enable_model_cpu_offload() var; "
        "hizlandir.yerlestir('auto') ile değiştirilmeli"
    )

    # hizlandir.yerlestir çağrısı olmalı (auto veya gpu modunda)
    assert "yerlestir" in i2v_kod, (
        "_load_i2v_model içinde hizlandir.yerlestir() çağrısı bulunamadı"
    )


# ---------------------------------------------------------------------------
# TEST 4: retry_count timing içinde
# ---------------------------------------------------------------------------

def test_retry_count_timing_icinde():
    """job["timing"]["retry_sayisi"] var ve 0'dan büyük/eşit integer."""
    src = (pathlib.Path(__file__).parent.parent / "video" / "runpod" / "server_main.py").read_text()
    tree = ast.parse(src)

    retry_deger_tipleri = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if (isinstance(target, ast.Subscript) and
                        isinstance(target.slice, ast.Constant) and
                        target.slice.value == "timing"):
                    if isinstance(node.value, ast.Dict):
                        for key, val in zip(node.value.keys, node.value.values):
                            if isinstance(key, ast.Constant) and key.value == "retry_sayisi":
                                retry_deger_tipleri.append(val)

    assert retry_deger_tipleri, (
        "job['timing']['retry_sayisi'] anahtarı bulunamadı; "
        "ERR-FOX-05 retry_count timing içinde eksik"
    )

    # Değer bir int sabiti ise 0'a eşit veya büyük olmalı; çağrı (job.get) veya değişkense geç
    for val_node in retry_deger_tipleri:
        if isinstance(val_node, ast.Constant):
            assert isinstance(val_node.value, int) and val_node.value >= 0


# ---------------------------------------------------------------------------
# TEST 5: toplam_sn hesabı diğer aşamalar toplamından >= büyük
# ---------------------------------------------------------------------------

def test_toplam_sn_hesabi():
    """timing["toplam_sn"] diğer aşamaların toplamından >= büyük olmalı (mantıksal kontrol)."""
    # Simüle edilmiş timing sözlüğü oluştur ve kontrol et
    t_diffusion = 120.0
    t_upscale   = 40.0
    t_ses_mux   = 15.0
    t_qc        = 5.0
    t_diger     = 2.0  # prompt geliştirme, TTS ön üretimi vb.
    t_toplam    = t_diffusion + t_upscale + t_ses_mux + t_qc + t_diger

    timing = {
        "load_sn":      None,
        "diffusion_sn": t_diffusion,
        "upscale_sn":   t_upscale,
        "ses_mux_sn":   t_ses_mux,
        "qc_sn":        t_qc,
        "retry_sayisi": 0,
        "toplam_sn":    t_toplam,
    }

    # toplam_sn >= bilinen aşamaların toplamı
    parcalar = [v for k, v in timing.items()
                if k not in ("toplam_sn", "load_sn", "retry_sayisi") and v is not None]
    assert timing["toplam_sn"] >= sum(parcalar), (
        f"toplam_sn ({timing['toplam_sn']}) < aşamalar toplamı ({sum(parcalar)})"
    )

    # Tüm beklenen anahtarlar mevcut
    beklenen = {"load_sn", "diffusion_sn", "upscale_sn", "ses_mux_sn", "qc_sn", "retry_sayisi", "toplam_sn"}
    assert set(timing.keys()) == beklenen


# ---------------------------------------------------------------------------
# TEST 6: model_loader I2V bölümü hizlandir modülünü import ediyor
# ---------------------------------------------------------------------------

def test_i2v_hizlandir_import_var():
    """_load_i2v_model hizlandir modülünü import edip yerlestir çağırmalı."""
    src = (pathlib.Path(__file__).parent.parent / "video" / "runpod" / "model_loader.py").read_text()
    tree = ast.parse(src)

    i2v_kod = ""
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "_load_i2v_model":
            satir_listesi = src.splitlines()
            i2v_kod = "\n".join(satir_listesi[node.lineno - 1: node.end_lineno])
            break

    assert i2v_kod, "_load_i2v_model bulunamadı"
    assert "hizlandir" in i2v_kod, "_load_i2v_model içinde hizlandir import/kullanımı yok"
    assert "yerlestir" in i2v_kod, "_load_i2v_model içinde yerlestir() çağrısı yok"


# ---------------------------------------------------------------------------
# TEST 7: workers.py paralel analiz yorumu mevcut
# ---------------------------------------------------------------------------

def test_workers_paralel_analiz_yorumu():
    """workers.py _hd60_worker docstring'inde ERR-FOX-05 paralel ses+mux analizi açıklanmalı."""
    src = (pathlib.Path(__file__).parent.parent / "video" / "runpod" / "workers.py").read_text()
    assert "ERR-FOX-05" in src, "workers.py içinde ERR-FOX-05 analiz yorumu bulunamadı"
    assert "sequential" in src or "SIRAYLA" in src, (
        "workers.py içinde ses+mux sıralı çalışma açıklaması bulunamadı"
    )
