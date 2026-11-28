#!/usr/bin/env bash
# Dudak senkronu (LatentSync 1.6). Kullanım: dudak video.mp4 ses.wav cikti.mp4
set -euo pipefail
V=$(realpath "$1"); A=$(realpath "$2"); O=$(realpath -m "${3:-outputs/lipsync.mp4}")
export HF_HOME=/workspace/hf
cd /workspace/apps/LatentSync
/workspace/envs/latentsync/bin/python -m scripts.inference --unet_config_path configs/unet/stage2_512.yaml \
  --inference_ckpt_path checkpoints/latentsync_unet.pt --inference_steps 20 --guidance_scale 1.5 --enable_deepcache \
  --video_path "$V" --audio_path "$A" --video_out_path "$O"
echo "[✓] Dudak senkronlu video: $O"
