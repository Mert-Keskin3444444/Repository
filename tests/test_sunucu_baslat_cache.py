"""sunucu_baslat.sh: torch/triton önbellekleri network volume'a yönlendirilmeli.

Her yeni pod açılışında sıfırdan derleme (25-30 dk) önlemek için TORCHINDUCTOR_CACHE_DIR,
TRITON_CACHE_DIR ve CUDA_CACHE_PATH /workspace/.cache altına ayarlanmalı; boyut sınırı aşılınca
dizin temizlenmeli.
"""
import re
import subprocess
from pathlib import Path

SH = Path(__file__).resolve().parents[1] / "video" / "runpod" / "sunucu_baslat.sh"


def _metin():
    return SH.read_text(encoding="utf-8")


def _cache_hazirla_betigi(metin, workspace, overrides=None):
    """_cache_hazirla bloğunu tmp_path'e uyarlanmış betik olarak döndür."""
    m = re.search(r"^_cache_hazirla\(\).*?^unset -f _cache_hazirla$", metin, re.S | re.M)
    assert m, "_cache_hazirla bloğu sunucu_baslat.sh içinde bulunamadı"
    blok = m.group(0).replace("/workspace/.cache", str(workspace / ".cache"))
    if overrides:
        for old, new in overrides.items():
            blok = blok.replace(old, new)
    return "#!/bin/bash\n" + blok + "\n"


def test_cache_env_degiskenleri_set_edilmis():
    """TORCHINDUCTOR_CACHE_DIR, TRITON_CACHE_DIR, CUDA_CACHE_PATH ve cache flag'leri dışa aktarılmalı."""
    metin = _metin()
    assert "TORCHINDUCTOR_CACHE_DIR=/workspace/.cache/torchinductor" in metin
    assert "TRITON_CACHE_DIR=/workspace/.cache/triton" in metin
    assert "CUDA_CACHE_PATH=/workspace/.cache/nv_compute" in metin
    assert "TORCHINDUCTOR_FX_GRAPH_CACHE=1" in metin
    assert "TORCHINDUCTOR_AUTOGRAD_CACHE=1" in metin


def test_cache_dizinleri_olusturulur(tmp_path):
    """Yoksa cache dizinleri mkdir -p ile oluşturulmalı."""
    workspace = tmp_path / "workspace"
    metin = _metin()
    betik_metin = _cache_hazirla_betigi(metin, workspace)
    betik = tmp_path / "cache_test.sh"
    betik.write_text(betik_metin)
    r = subprocess.run(["/bin/bash", str(betik)], capture_output=True, text=True, timeout=15)
    assert r.returncode == 0, r.stderr
    assert (workspace / ".cache" / "torchinductor").is_dir()
    assert (workspace / ".cache" / "triton").is_dir()
    assert (workspace / ".cache" / "nv_compute").is_dir()


def test_boyut_siniri_asilinca_cache_temizlenir(tmp_path):
    """Dizin boyutu GB sınırını aşınca _cache_hazirla onu silmeli."""
    workspace = tmp_path / "workspace"
    cache_dir = workspace / ".cache" / "torchinductor"
    cache_dir.mkdir(parents=True)
    metin = _metin()
    inductor_path = str(workspace / ".cache" / "torchinductor")
    # limit_gb=0 → her zaman temizler (0 >= 0); gerçek 3GB veri yazmak gerekmez
    betik_metin = _cache_hazirla_betigi(metin, workspace, {
        f"_cache_hazirla {inductor_path} 3": f"_cache_hazirla {inductor_path} 0"
    })
    betik = tmp_path / "cache_temizle.sh"
    betik.write_text(betik_metin)
    r = subprocess.run(["/bin/bash", str(betik)], capture_output=True, text=True, timeout=15)
    assert r.returncode == 0, r.stderr
    assert (workspace / ".cache" / "torchinductor").is_dir()
    assert "siliniyor" in r.stdout


def test_sinir_altindaysa_cache_silinmez(tmp_path):
    """Dizin boyutu sınırın altındaysa _cache_hazirla onu silmemeli; mevcut dosyalar korunmalı."""
    workspace = tmp_path / "workspace"
    cache_dir = workspace / ".cache" / "torchinductor"
    cache_dir.mkdir(parents=True)
    # 1KB sahte dosya bırak; 3GB sınırının çok altında
    (cache_dir / "kernel.so").write_bytes(b"x" * 1024)
    metin = _metin()
    betik_metin = _cache_hazirla_betigi(metin, workspace)
    betik = tmp_path / "cache_koru.sh"
    betik.write_text(betik_metin)
    r = subprocess.run(["/bin/bash", str(betik)], capture_output=True, text=True, timeout=15)
    assert r.returncode == 0, r.stderr
    assert "siliniyor" not in r.stdout
    assert (cache_dir / "kernel.so").exists()
