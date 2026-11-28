# Her açılışta: source /workspace/video/ortam.sh
export HF_HOME=/workspace/hf HF_HUB_ENABLE_HF_TRANSFER=1
mkdir -p /workspace/cache/pkuseg && [ -L ~/.pkuseg ] || { rm -rf ~/.pkuseg; ln -s /workspace/cache/pkuseg ~/.pkuseg; }
alias video='/workspace/envs/video/bin/python /workspace/video/generate.py'
alias seslendir='/workspace/envs/tts/bin/python /workspace/video/tts.py'
alias akicilastir='/workspace/envs/video/bin/python /workspace/video/rife_interp.py'
alias dudak='bash /workspace/video/lipsync.sh'
alias hd60='/workspace/envs/video/bin/python /workspace/video/hd60.py'
alias shorts='/workspace/envs/video/bin/python /workspace/video/shorts.py'
alias arayuz='bash /workspace/video/arayuz.sh'
alias guncelle='bash <(curl -fsSL https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/main/video/runpod_setup.sh)'
cd /workspace/video
echo "Hazır: video | seslendir | dudak | akicilastir | hd60 | shorts | arayuz | guncelle   (çıktılar: /workspace/video/outputs)"
