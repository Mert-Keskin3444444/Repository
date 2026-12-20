"""Mert Engine — Wan 2.2 Diffusers agirliklarini /workspace/hf altina guvenli indirir.

Bos disk alanini her modelden once kontrol eder; yetersiz yer varsa sonraki
modele gecmez, mevcut Wan 2.1 dosyalarina DOKUNMAZ.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys

MODELS = [
    ("Wan-AI/Wan2.2-TI2V-5B-Diffusers", 25.0),
    ("Wan-AI/Wan2.2-T2V-A14B-Diffusers", 65.0),
    ("Wan-AI/Wan2.2-I2V-A14B-Diffusers", 65.0),
]


def _free_gb(path: str) -> float:
    return shutil.disk_usage(path).free / (1024 ** 3)


def main() -> int:
    hf_home = os.environ.get("HF_HOME", "/workspace/hf")
    os.makedirs(hf_home, exist_ok=True)
    env = {**os.environ, "HF_HOME": hf_home}

    for repo_id, need_gb in MODELS:
        free = _free_gb(hf_home)
        print(f"[wan22] Kontrol: {repo_id} (gerekli~{need_gb:.0f}GB, bos={free:.1f}GB)", flush=True)
        if free < need_gb:
            print(f"[wan22] ATLANDI (yetersiz bos alan): {repo_id}", flush=True)
            continue
        print(f"[wan22] Indiriliyor: {repo_id} -> {hf_home}", flush=True)
        rc = subprocess.run(
            ["huggingface-cli", "download", repo_id, "--resume-download"],
            env=env,
        ).returncode
        print(f"[wan22] Bitti: {repo_id} rc={rc} (kalan bos={_free_gb(hf_home):.1f}GB)", flush=True)
        if rc != 0:
            return rc
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
