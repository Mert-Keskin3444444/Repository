#!/usr/bin/env bash
# RunPod tek komut: depodaki en güncel kodu /workspace/video'ya çeker, kurulum yoksa kurar.
# Kullanım (pod'un Web Terminal'inde, ya da kurulumdan sonra kısaca: guncelle):
#   bash <(curl -fsSL https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/main/video/runpod_setup.sh)
set -euo pipefail
BASE=https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/main/video
D=/workspace/video; mkdir -p $D/outputs /workspace/logs; cd $D
for f in generate.py prompt_gelistir.py requirements.txt Video_Uretici.ipynb; do curl -fsSLO "$BASE/$f"; done
mkdir -p promptlar && for f in kutuphane.json README.md; do curl -fsSL -o "promptlar/$f" "$BASE/promptlar/$f"; done
for f in KULLANIM.md app.py arayuz.sh hd60.py kurulum.sh lipsync.sh ortam.sh rife_interp.py ses_kurulum.sh seedvr2_kurulum.sh shorts.py tts.py SES_KLONLAMA.md SEEDVR2.md bf16_donustur.py; do
  curl -fsSLO "$BASE/runpod/$f"
done
mkdir -p bench && for f in bench.py rapor.py README.md; do curl -fsSL -o "bench/$f" "$BASE/bench/$f"; done
chmod +x *.sh
if [ ! -x /workspace/envs/video/bin/python ]; then
  echo "[i] İlk kurulum başlıyor (modeller ~90 GB, 20-40 dk)..."
  bash $D/kurulum.sh 2>&1 | tee /workspace/logs/kurulum.log
fi
# Sonradan eklenen parçalar (eski kurulumlarda eksikse tamamla): Shorts için Whisper + font
if [ -x /workspace/envs/video/bin/python ] && ! /workspace/envs/video/bin/python -c "import gguf, diffusers; from diffusers import ZImagePipeline" 2>/dev/null; then
  echo "[i] Wan2.2 / görüntüden video için diffusers>=0.36 + gguf kuruluyor..."
  VIRTUAL_ENV=/workspace/envs/video uv pip install -q "diffusers>=0.36.0" gguf || /workspace/envs/video/bin/python -m pip install -q "diffusers>=0.36.0" gguf
fi
if [ -x /workspace/envs/video/bin/python ] && ! /workspace/envs/video/bin/python -c "import faster_whisper" 2>/dev/null; then
  echo "[i] Shorts altyazısı için faster-whisper kuruluyor..."
  VIRTUAL_ENV=/workspace/envs/video uv pip install -q faster-whisper || /workspace/envs/video/bin/python -m pip install -q faster-whisper
fi
# Prompt geliştirici: Türkçe -> İngilizce çeviri modeli (~300 MB, CPU). Yoksa sözlükle çalışır.
if [ -x /workspace/envs/video/bin/hf ] && [ ! -d /workspace/hf/hub/models--Helsinki-NLP--opus-mt-tr-en ]; then
  echo "[i] Prompt geliştirici için çeviri modeli (opus-mt-tr-en, ~300 MB) indiriliyor..."
  HF_HOME=/workspace/hf /workspace/envs/video/bin/hf download Helsinki-NLP/opus-mt-tr-en \
    config.json pytorch_model.bin source.spm target.spm vocab.json tokenizer_config.json generation_config.json \
    > /workspace/logs/dl_ceviri.log 2>&1 || echo "[!] Çeviri modeli indirilemedi; geliştirici sözlükle çalışır."
fi
# torch < 2.6 ile transformers .bin yüklemeyi reddeder: çeviri modelini bir kez safetensors'a çevir
/workspace/envs/video/bin/python - <<'PY' || true
import glob, os, torch
from safetensors.torch import save_file
for b in glob.glob("/workspace/hf/hub/models--Helsinki-NLP--opus-mt-tr-en/snapshots/*/pytorch_model.bin"):
    out = os.path.join(os.path.dirname(b), "model.safetensors")
    if not os.path.exists(out):
        sd = torch.load(b, map_location="cpu", weights_only=True)
        save_file({k: v.clone().contiguous() for k, v in sd.items()}, out, metadata={"format": "pt"})
        print("[i] Çeviri modeli safetensors'a çevrildi")
PY
mkdir -p /workspace/fonts; ls /workspace/fonts/*.ttf >/dev/null 2>&1 || { (apt-get install -y -qq fonts-dejavu-core >/dev/null 2>&1 || true); cp /usr/share/fonts/truetype/dejavu/DejaVuSans*.ttf /workspace/fonts/ 2>/dev/null || true; }
if [ -x /workspace/envs/video/bin/python ] && ! /workspace/envs/voxcpm/bin/python -c "import voxcpm" 2>/dev/null; then
  echo "[i] Ses klonlama (VoxCPM2) kuruluyor (~10 GB, 5-10 dk)..."
  bash $D/ses_kurulum.sh 2>&1 | tee /workspace/logs/ses_kurulum.log || echo "[!] Ses klonlama kurulamadı; diğer araçlar etkilenmez."
fi
echo "[✓] Kod güncel. Kullanmak için: source /workspace/video/ortam.sh"
