#!/usr/bin/env bash
# RunPod tek komut: depodaki en güncel kodu /workspace/video'ya çeker, kurulum yoksa kurar.
# Kullanım (pod'un Web Terminal'inde, ya da kurulumdan sonra kısaca: guncelle):
#   bash <(curl -fsSL https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/main/video/runpod_setup.sh)
set -euo pipefail
BASE=https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/main/video
D=/workspace/video; mkdir -p $D/outputs /workspace/logs; cd $D
for f in generate.py requirements.txt Video_Uretici.ipynb; do curl -fsSLO "$BASE/$f"; done
for f in KULLANIM.md app.py arayuz.sh hd60.py kurulum.sh lipsync.sh ortam.sh rife_interp.py ses_kurulum.sh tts.py SES_KLONLAMA.md; do
  curl -fsSLO "$BASE/runpod/$f"
done
chmod +x *.sh
if [ ! -x /workspace/envs/video/bin/python ]; then
  echo "[i] İlk kurulum başlıyor (modeller ~90 GB, 20-40 dk)..."
  bash $D/kurulum.sh 2>&1 | tee /workspace/logs/kurulum.log
fi
if [ -x /workspace/envs/video/bin/python ] && ! /workspace/envs/voxcpm/bin/python -c "import voxcpm" 2>/dev/null; then
  echo "[i] Ses klonlama (VoxCPM2) kuruluyor (~10 GB, 5-10 dk)..."
  bash $D/ses_kurulum.sh 2>&1 | tee /workspace/logs/ses_kurulum.log || echo "[!] Ses klonlama kurulamadı; diğer araçlar etkilenmez."
fi
echo "[✓] Kod güncel. Kullanmak için: source /workspace/video/ortam.sh"
