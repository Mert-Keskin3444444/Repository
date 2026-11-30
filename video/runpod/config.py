"""Sabit değerler ve yollar."""
import os
import sys

MODEL_14B_ID = "Wan-AI/Wan2.1-T2V-14B-Diffusers"
MODEL_1B3_ID = "Wan-AI/Wan2.1-T2V-1.3B-Diffusers"
LORA_14B     = "/workspace/loras/wan2.1_t2v_14b_lora_rank64_lightx2v_4step.safetensors"
LORA_1B3     = "/workspace/loras/wan2.1_t2v_1.3b_lora_rank64_lightx2v_4step.safetensors"
OUTPUT_DIR   = "/root/outputs"
HF_HOME      = "/workspace/hf"
SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))
TTS_PYTHON   = "/workspace/envs/tts/bin/python"

# BUG-11 FIX: pod'da betikler /workspace/video/runpod/ altinda
RUNPOD_DIR        = "/workspace/video/runpod"
HD60_PY           = os.path.join(RUNPOD_DIR, "hd60.py")
SEEDVR2_CLI       = "/workspace/apps/SeedVR2/inference_cli.py"
SEEDVR2_MODEL_DIR = "/workspace/models/SEEDVR2"

RIFE_SCRIPT = os.path.join(RUNPOD_DIR, "rife_interp.py")
SRC_FPS     = 16
MAX_FRAMES  = 81

WAN_NEGATIVE = (
    "Bright tones, overexposed, static, blurred details, subtitles, style, works, "
    "paintings, images, static, overall gray, worst quality, low quality, JPEG "
    "compression residue, ugly, incomplete, extra fingers, poorly drawn hands, "
    "poorly drawn faces, deformed, disfigured, misshapen limbs, fused fingers, "
    "still picture, messy background, three legs, many people in the background, "
    "walking backwards"
)

MAX_UPLOAD_BYTES   = 500 * 1024 * 1024
_VALID_RESOLUTIONS = {"small", "480p", "720p", "1080p"}
_QUEUE_MAX         = 8
