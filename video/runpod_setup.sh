#!/usr/bin/env bash
# RunPod tek komut: depodaki en güncel kodu /workspace/video'ya çeker, kurulum yoksa kurar.
# Kullanım (pod'un Web Terminal'inde, ya da kurulumdan sonra kısaca: guncelle):
#   bash <(curl -fsSL https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/main/video/runpod_setup.sh)
set -euo pipefail
BASE=https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/main/video
D=/workspace/video; mkdir -p $D/outputs /workspace/logs; cd $D
for f in generate.py wan_yukleyici.py hizlandir.py prompt_gelistir.py requirements.txt Video_Uretici.ipynb; do curl -fsSLO "$BASE/$f"; done
mkdir -p promptlar && for f in kutuphane.json README.md; do curl -fsSL -o "promptlar/$f" "$BASE/promptlar/$f"; done
for f in KULLANIM.md app.py arayuz.sh hd60.py kurulum.sh lipsync.sh latentsync_kurulum.sh ortam.sh rife_interp.py hiz_kurulum.sh ses_kurulum.sh seedvr2_kurulum.sh mmaudio_kurulum.sh shorts.py tts.py SES_KLONLAMA.md SEEDVR2.md bf16_donustur.py oturum.sh bekci.sh; do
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
mkdir -p /workspace/fonts; ls /workspace/fonts/*.ttf >/dev/null 2>&1 || { (apt-get install -y -qq fonts-dejavu-core >/dev/null 2>&1 || true); cp /usr/share/fonts/truetype/dejavu/DejaVuSans*.ttf /workspace/fonts/ 2>/dev/null || true; }
# Ağır isteğe bağlı kurulumlar OTOMATİK çalışmaz (disk); yalnızca eksikse uyarı basılır.
[ -x /workspace/envs/voxcpm/bin/python ] || echo "[i] Ses klonlama (VoxCPM2) kurulu değil. Kurmak için: bash $D/ses_kurulum.sh (~10 GB)"
[ -x /workspace/envs/mmaudio/bin/python ] || echo "[i] MMAudio (videodan ses) kurulu değil; efektler AudioLDM2 ile üretilir. Kurmak için: bash $D/mmaudio_kurulum.sh (~10 GB, CC-BY-NC ağırlıklar)"
[ -f /workspace/apps/SeedVR2/inference_cli.py ] || echo "[i] SeedVR2 kurulu değil (isteğe bağlı). Kurmak için: bash $D/seedvr2_kurulum.sh (~7.4 GB)"
echo "[✓] Kod güncel. Kullanmak için: source /workspace/video/ortam.sh"
