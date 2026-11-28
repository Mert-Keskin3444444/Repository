#!/usr/bin/env bash
# RunPod tek komut kurulum + örnek video.
# Kullanım (pod'un Web Terminal'inde):
#   bash <(curl -fsSL https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/main/video/runpod_setup.sh)
set -euo pipefail
cd /workspace
export HF_HOME=/workspace/hf_cache   # modeller kalıcı diske insin, pod yeniden başlayınca tekrar inmesin
mkdir -p video && cd video
BASE=https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/main/video
curl -fsSLO "$BASE/generate.py"
curl -fsSLO "$BASE/requirements.txt"
curl -fsSLO "$BASE/Video_Uretici.ipynb"
pip install -q -U -r requirements.txt
nvidia-smi --query-gpu=name,memory.total --format=csv
python generate.py --prompt "${PROMPT:-A red fox running through a snowy forest at sunrise, cinematic lighting}" --model "${MODEL:-auto}" --resolution "${RESOLUTION:-480p}"
echo "Videolar: /workspace/video/outputs/"
