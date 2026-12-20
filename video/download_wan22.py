"""Mert Engine — Wan 2.2 Diffusers agirliklarini /workspace/hf altina guvenli indirir.

Bos disk alanini her modelden once kontrol eder; yetersiz yer varsa sonraki
modele gecmez, mevcut Wan 2.1 dosyalarina DOKUNMAZ.
"""
from __future__ import annotations

import os
import shutil

MODELS = [
    ("Wan-AI/Wan2.2-TI2V-5B-Diffusers", 25.0),
    ("Wan-AI/Wan2.2-T2V-A14B-Diffusers", 65.0),
    ("Wan-AI/Wan2.2-I2V-A14B-Diffusers", 65.0),
]


def _free_gb(path: str) -> float:
    return shutil.disk_usage(path).free / (1024 ** 3)


def main() -> int:
    from huggingface_hub import snapshot_download

    hf_home = os.environ.get("HF_HOME", "/workspace/hf")
    cache_dir = os.path.join(hf_home, "hub")
    os.makedirs(cache_dir, exist_ok=True)

    for repo_id, need_gb in MODELS:
        free = _free_gb(hf_home)
        print(f"[wan22] Kontrol: {repo_id} (gerekli~{need_gb:.0f}GB, bos={free:.1f}GB)", flush=True)
        if free < need_gb:
            print(f"[wan22] ATLANDI (yetersiz bos alan): {repo_id}", flush=True)
            continue
        print(f"[wan22] Indiriliyor: {repo_id} -> {cache_dir}", flush=True)
        snapshot_download(repo_id=repo_id, cache_dir=cache_dir)
        print(f"[wan22] Bitti: {repo_id} (kalan bos={_free_gb(hf_home):.1f}GB)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
