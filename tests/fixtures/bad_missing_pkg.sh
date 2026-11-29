#!/usr/bin/env bash
# KASITLI BOZUK — test_package_coverage.py tarafından yakalanir
# Hata: server.py 'from PIL import Image' kullaniyor ama pillow kurulmamis
pip install -q fastapi "uvicorn[standard]" diffusers transformers accelerate peft
# EKSIK: pillow  → server.py calisinca "ModuleNotFoundError: No module named 'PIL'" alinir
# Duzeltme: pillow'u listeye ekle
python /root/server.py
