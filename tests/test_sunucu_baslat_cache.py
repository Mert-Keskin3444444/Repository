"""sunucu_baslat.sh: torch/triton önbellekleri network volume'a yönlendirilmeli.

Her yeni pod açılışında sıfırdan derleme (25-30 dk) önlemek için TORCHINDUCTOR_CACHE_DIR,
TRITON_CACHE_DIR ve CUDA_CACHE_PATH /workspace/.cache altına ayarlanmalı; boyut sınırı aşılınca
dizin temizlenmeli.
"""
import os
import re
import subprocess
from pathlib import Path

SH = Path(__file__).resolve().parents[1] / "video" / "runpod" / "sunucu_baslat.sh"


def _metin():
    return SH.read_text(encoding="utf-8")


def test_cache_env_degiskenleri_set_edilmis():
    """TORCHINDUCTOR_CACHE_DIR, TRITON_CACHE_DIR, CUDA_CACHE_PATH ve FX_GRAPH_CACHE dışa aktarılmalı."""
    metin = _metin()
    assert "TORCHINDUCTOR_CACHE_DIR=/workspace/.cache/torchinductor" in metin
    assert "TRITON_CACHE_DIR=/workspace/.cache/triton" in metin
    assert "CUDA_CACHE_PATH=/workspace/.cache/nv_compute" in metin
    assert "TORCHINDUCTOR_FX_GRAPH_CACHE=1" in metin


def test_cache_dizinleri_olusturulur(tmp_path):
    """Yoksa cache dizinleri mkdir -p ile oluşturulmalı."""
    workspace = tmp_path / "workspace"
    metin = _metin()
    # _cache_hazirla bloğunu çıkar + çağrıları + unset
    m = re.search(r"^_cache_hazirla\(\).*?^unset -f _cache_hazirla$", metin, re.S | re.M)
    assert m, "_cache_hazirla bloğu sunucu_baslat.sh içinde bulunamadı"
    betik_metin = m.group(0).replace("/workspace/.cache", str(workspace / ".cache"))
    betik = tmp_path / "cache_test.sh"
    betik.write_text("#!/bin/bash\n" + betik_metin + "\n")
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
    # Sınırı aşacak sahte veri: 2GB sınırı için 2GB+1 simüle etmek pahalı;
    # bunun yerine du çıktısını sahte bir wrapper ile kandır (limit_gb=0 kullanıyoruz).
    metin = _metin()
    m = re.search(r"^_cache_hazirla\(\).*?^unset -f _cache_hazirla$", metin, re.S | re.M)
    assert m
    # limit_gb=0 → her zaman temizler (0 >= 0)
    blok = m.group(0).replace("/workspace/.cache", str(workspace / ".cache"))
    betik_metin = blok + "\n"
    # limit'i 0 yapıp dizini dolu gibi göster
    betik_metin = betik_metin.replace(
        "_cache_hazirla /workspace/.cache/torchinductor 2".replace("/workspace/.cache", str(workspace / ".cache")),
        f"_cache_hazirla {workspace / '.cache' / 'torchinductor'} 0"
    )
    betik = tmp_path / "cache_temizle.sh"
    betik.write_text("#!/bin/bash\n" + betik_metin)
    r = subprocess.run(["/bin/bash", str(betik)], capture_output=True, text=True, timeout=15)
    assert r.returncode == 0, r.stderr
    # Dizin silinip yeniden oluşturulmuş olmalı (içi boş)
    assert (workspace / ".cache" / "torchinductor").is_dir()
    assert "siliniyor" in r.stdout
