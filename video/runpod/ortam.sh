# Her açılışta: source /workspace/video/ortam.sh
export HF_HOME=/workspace/hf HF_HUB_ENABLE_HF_TRANSFER=1 MODELSCOPE_CACHE=/workspace/cache/modelscope
mkdir -p /workspace/cache/pkuseg && [ -L ~/.pkuseg ] || { rm -rf ~/.pkuseg; ln -s /workspace/cache/pkuseg ~/.pkuseg; }
alias video='/workspace/envs/video/bin/python /workspace/video/generate.py'
alias seslendir='/workspace/envs/tts/bin/python /workspace/video/tts.py'
alias sesler='ls /workspace/video/sesler 2>/dev/null | sed "s/\.wav$//"'
alias akicilastir='/workspace/envs/video/bin/python /workspace/video/rife_interp.py'
alias dudak='bash /workspace/video/lipsync.sh'
alias hd60='/workspace/envs/video/bin/python /workspace/video/hd60.py'
alias hd60s="/workspace/envs/video/bin/python /workspace/video/hd60.py --upscaler seedvr2"
alias shorts='/workspace/envs/video/bin/python /workspace/video/shorts.py'
alias bench='/workspace/envs/video/bin/python /workspace/video/bench/bench.py'
alias bench-rapor='/workspace/envs/video/bin/python /workspace/video/bench/rapor.py'
alias arayuz='bash /workspace/video/arayuz.sh'
alias guncelle='bash <(curl -fsSL https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/main/video/runpod_setup.sh)'
alias yuzrestore='/workspace/envs/video/bin/python /workspace/video/yuz_restore.py'
alias codeformer-kur='bash /workspace/video/codeformer_kurulum.sh'
cd /workspace/video
echo "Hazır: video | seslendir (--ses ADI ile kendi sesiniz) | sesler | dudak | akicilastir | hd60 (hd60s = SeedVR2) | shorts | yuzrestore | arayuz | bench | guncelle   (çıktılar: /workspace/video/outputs)"
