import os

MODEL_14B_ID  = "Wan-AI/Wan2.1-T2V-14B-Diffusers"
MODEL_1B3_ID  = "Wan-AI/Wan2.1-T2V-1.3B-Diffusers"
MODEL_22B_ID  = "Wan-AI/Wan2.2-T2V-A14B-Diffusers"   # Wan 2.2 MoE (en yüksek kalite)
MODEL_I2V_ID  = "Wan-AI/Wan2.1-I2V-14B-480P-Diffusers"  # USE_I2V=1 ile karakter tutarlılığı
LORA_DIR     = "/workspace/loras"
LORA_14B     = "/workspace/loras/wan2.1_t2v_14b_lora_rank64_lightx2v_4step.safetensors"
LORA_1B3     = "/workspace/loras/wan2.1_t2v_1.3b_lora_rank64_lightx2v_4step.safetensors"
OUTPUT_DIR   = "/root/outputs"
HF_HOME      = "/workspace/hf"
# HF_HOME, huggingface_hub İLK import edildiğinde sabitlenir (constants.HF_HUB_CACHE).
# load_model() içinde ayarlamak geç kalıyordu: server_main daha önce transformers'ı
# (prompt_gelistir vb.) yüklüyor. Sunucu sunucu_baslat.sh dışında, pod ortamındaki
# HF_HOME=/workspace/.cache/huggingface ile başlatılınca 14B önbellekte bulunamıyor
# ve site kapanıyordu (02:16 olayı). config, server_main'de proje modüllerinden önce
# import edildiği için burada ayarlamak her başlatma yolunda doğru önbelleği garanti eder.
os.environ["HF_HOME"] = HF_HOME
os.environ.pop("HF_HUB_CACHE", None)
SCRIPT_DIR   = os.path.dirname(os.path.abspath(__file__))
TTS_PYTHON   = "/workspace/envs/tts/bin/python"
VOXCPM_PYTHON = "/workspace/envs/voxcpm/bin/python"
# Konuşma motoru: VoxCPM2 48 kHz, temiz (gürültü tabanı -83 dB); Chatterbox 24 kHz, -66 dB ve
# 99% enerji 5.8 kHz'in altında ("bozuk hoparlör" şikâyeti). VoxCPM kurulu değilse Chatterbox.
TTS_MOTOR = os.environ.get("MERT_TTS_MOTOR", "voxcpm2")

# BUG-11 FIX: pod'da betikler /workspace/video/runpod/ altinda; /upscale ve /tts burada
RUNPOD_DIR        = "/workspace/video/runpod"
HD60_PY           = os.path.join(RUNPOD_DIR, "hd60.py")
SEEDVR2_CLI       = "/workspace/apps/SeedVR2/inference_cli.py"
SEEDVR2_MODEL_DIR = "/workspace/models/SEEDVR2"
SES_KLASORU       = "/workspace/video/sesler"

# Erkek/kadin referans ses yollari (kurulum.sh tarafindan olusturulan dizine yerlestirilir)
# "nötr" (cinsiyet belirtilmemiş) da sabit bir anlatıcıya bağlanır: referanssız TTS her seferinde
# farklı/rastgele bir ses veriyordu.
VOICE_REFS = {
    "erkek": os.path.join(SES_KLASORU, "erkek.wav"),
    "kadın": os.path.join(SES_KLASORU, "kadin.wav"),
    "kadin": os.path.join(SES_KLASORU, "kadin.wav"),
    "nötr":  os.path.join(SES_KLASORU, "erkek.wav"),
    "notr":  os.path.join(SES_KLASORU, "erkek.wav"),
}

# Duygu -> VoxCPM2 konuşma tarzı tarifi (Chatterbox'ın exaggeration/cfg karşılığı)
EMOTION_STIL: dict = {
    "nötr":    "calm, clear and natural speaking voice",
    "notr":    "calm, clear and natural speaking voice",
    "duygulu": "warm, emotional and expressive voice",
    "sinirli": "tense, angry and forceful voice",
    "sakin":   "very calm, soft and soothing voice",
    "rahat":   "relaxed, easygoing and friendly voice",
    "relax":   "relaxed, easygoing and friendly voice",
}

# Duygu -> Chatterbox exaggeration / cfg_weight eslesmesi
EMOTION_PARAMS: dict = {
    "nötr":    {"exaggeration": 0.5, "cfg": 0.5},
    "notr":    {"exaggeration": 0.5, "cfg": 0.5},
    "duygulu": {"exaggeration": 0.8, "cfg": 0.3},
    "sinirli": {"exaggeration": 1.0, "cfg": 0.3},
    "sakin":   {"exaggeration": 0.3, "cfg": 0.7},
    "rahat":   {"exaggeration": 0.2, "cfg": 0.8},
    "relax":   {"exaggeration": 0.2, "cfg": 0.8},
}

RIFE_SCRIPT = os.path.join(RUNPOD_DIR, "rife_interp.py")
# In-process RIFE repo (PR #39: startup'ta bir kez yuklenir)
RIFE_REPO   = "/workspace/apps/Practical-RIFE"
SRC_FPS     = 16
MAX_FRAMES  = 81

WAN_NEGATIVE = (
    "Bright tones, overexposed, static, blurred details, subtitles, style, works, "
    "paintings, images, static, overall gray, worst quality, low quality, JPEG "
    "compression residue, ugly, incomplete, extra fingers, poorly drawn hands, "
    "poorly drawn faces, deformed, disfigured, misshapen limbs, fused fingers, "
    "still picture, messy background, three legs, many people in the background, "
    "walking backwards, "
    # El/kol/eklem bozulmaları (Mert denetimi). Not: yalnız CFG > 1'de etkili; hızlı modda
    # (LightX2V, CFG 1.0) negatif prompt kullanılmaz, orada anatomi QC + re-roll devrede.
    "twisted wrists, backwards elbows, unnaturally bent arms, extra joints, melting hands, "
    "morphing limbs, stiff straight legs, extra arms, missing hands"
)

MAX_UPLOAD_BYTES   = 500 * 1024 * 1024
_VALID_RESOLUTIONS = {"small", "480p", "720p", "1080p", "4k"}
_QUEUE_MAX         = 8
