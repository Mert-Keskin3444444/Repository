#!/usr/bin/env bash
# LoRA eğitim pipeline'ı — Wan 2.1/2.2 musubi-tuner
# Kullanım: bash lora_egit.sh [--model 1b3|14b] [--adim 1000] [--veri /workspace/lora_veri] [--isim keko_v1]
# Varsayılan: 14B model, 1000 adım, /workspace/lora_veri, cikti_lora
#
# Hızlı test: bash lora_egit.sh --model 1b3 --adim 300 --isim test_v1
# Tam eğitim: bash lora_egit.sh --model 14b --adim 1500 --isim keko_lora_v1
set -euo pipefail

# --- Parametreler ---
MODEL="14b"
ADIM=1000
VERI="/workspace/lora_veri"
ISIM="cikti_lora"

while [[ $# -gt 0 ]]; do
  case "$1" in
    --model) MODEL="$2"; shift 2 ;;
    --adim)  ADIM="$2";  shift 2 ;;
    --veri)  VERI="$2";  shift 2 ;;
    --isim)  ISIM="$2";  shift 2 ;;
    *) echo "Bilinmeyen parametre: $1"; exit 1 ;;
  esac
done

# --- Model yolları ---
case "$MODEL" in
  1b3|1B3)
    MODEL_DIR="/workspace/hf/hub/models--Wan-AI--Wan2.1-T2V-1.3B-Diffusers/snapshots"
    MODEL_DIR=$(ls -td "${MODEL_DIR}/"* 2>/dev/null | head -1 || true)
    LR="2e-4"
    RANK=16
    ALPHA=8
    VRAM_MIN=16
    ;;
  14b|14B)
    MODEL_DIR="/workspace/hf/hub/models--Wan-AI--Wan2.1-T2V-14B-Diffusers/snapshots"
    MODEL_DIR=$(ls -td "${MODEL_DIR}/"* 2>/dev/null | head -1 || true)
    LR="1e-4"
    RANK=32
    ALPHA=16
    VRAM_MIN=40
    ;;
  *)
    echo "[HATA] Geçersiz model: $MODEL (1b3 veya 14b olmalı)"; exit 1
    ;;
esac

LORA_DIR="/workspace/loras"
MUSUBI_DIR="/workspace/musubi-tuner"
LOG_FILE="/workspace/lora_egitim_${ISIM}.log"
WAN_VAE="/workspace/wan_vae/Wan2.1_VAE.pth"
WAN_T5="/workspace/wan_t5/models_t5_umt5-xxl-enc-bf16.pth"

echo "========================================================"
echo " LoRA Eğitimi — Wan 2.1 (${MODEL})"
echo "  Model    : ${MODEL_DIR:-BULUNAMADI}"
echo "  Veri     : ${VERI}"
echo "  Adım     : ${ADIM}"
echo "  Çıktı    : ${LORA_DIR}/${ISIM}.safetensors"
echo "  LR       : ${LR}  Rank: ${RANK}  Alpha: ${ALPHA}"
echo "========================================================"

# --- Ön kontroller ---
if [[ -z "${MODEL_DIR:-}" || ! -d "${MODEL_DIR}" ]]; then
  echo "[HATA] Model dizini bulunamadı. Önce modeli indirin:"
  echo "  python -c \"from diffusers import WanPipeline; WanPipeline.from_pretrained('Wan-AI/Wan2.1-T2V-${MODEL^^}-Diffusers')\""
  exit 1
fi

if [[ ! -f "${VERI}/dataset.toml" ]]; then
  echo "[HATA] ${VERI}/dataset.toml bulunamadı."
  echo "  Önce veri hazırlayın: python lora_veri_hazirla.py --kaynak /kaynak/dizin --cikti ${VERI} --altyazi 'açıklama'"
  exit 1
fi

VRAM_GB=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits 2>/dev/null | head -1 | awk '{print int($1/1024)}')
if (( VRAM_GB < VRAM_MIN )); then
  echo "[HATA] ${VRAM_GB} GB VRAM yeterli değil. ${MODEL} için minimum ${VRAM_MIN} GB gerekli."
  exit 1
fi
echo "[OK] VRAM: ${VRAM_GB} GB"

# --- musubi-tuner kurulumu ---
if [[ ! -d "${MUSUBI_DIR}" ]]; then
  echo "[KURULUM] musubi-tuner indiriliyor..."
  git clone --depth 1 https://github.com/kohya-ss/musubi-tuner.git "${MUSUBI_DIR}"
  cd "${MUSUBI_DIR}"
  pip install --quiet -e ".[wan]"
  cd -
  echo "[OK] musubi-tuner kuruldu."
else
  echo "[OK] musubi-tuner mevcut: ${MUSUBI_DIR}"
  cd "${MUSUBI_DIR}" && git pull --quiet && cd -
fi

# musubi_tuner paketi kurulu değilse yükle
python -c "import musubi_tuner" 2>/dev/null || (echo "[KURULUM] musubi_tuner paketi yükleniyor..." && cd "${MUSUBI_DIR}" && pip install --quiet -e . && cd -)

# Diffusers format uyumluluk yaması (model.py)
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f "${SCRIPT_DIR}/patch_musubi.py" ]]; then
  python "${SCRIPT_DIR}/patch_musubi.py" "${MUSUBI_DIR}"
else
  echo "[UYARI] patch_musubi.py bulunamadı: ${SCRIPT_DIR}/patch_musubi.py"
fi

# bitsandbytes (adamw8bit için)
python -c "import bitsandbytes" 2>/dev/null || pip install --quiet bitsandbytes

mkdir -p "${LORA_DIR}"

# --- Orijinal Wan VAE indir (musubi-tuner için gerekli, Diffusers formatıyla uyumsuz) ---
if [[ ! -f "${WAN_VAE}" ]]; then
  echo "[VAE] Orijinal Wan 2.1 VAE indiriliyor (~400 MB)..."
  mkdir -p "$(dirname "${WAN_VAE}")"
  python3 -c "
from huggingface_hub import hf_hub_download
path = hf_hub_download(repo_id='Wan-AI/Wan2.1-T2V-14B', filename='Wan2.1_VAE.pth', local_dir='$(dirname "${WAN_VAE}")')
print('[OK] VAE indirildi:', path)
"
else
  echo "[OK] Wan VAE mevcut: ${WAN_VAE}"
fi

# --- Orijinal Wan T5 indir (musubi-tuner için gerekli, Diffusers sharded formatıyla uyumsuz) ---
if [[ ! -f "${WAN_T5}" ]]; then
  echo "[T5] Orijinal Wan 2.1 T5 metin kodlayıcı indiriliyor (~9 GB)..."
  mkdir -p "$(dirname "${WAN_T5}")"
  python3 -c "
from huggingface_hub import hf_hub_download
path = hf_hub_download(repo_id='Wan-AI/Wan2.1-T2V-14B', filename='models_t5_umt5-xxl-enc-bf16.pth', local_dir='$(dirname "${WAN_T5}")')
print('[OK] T5 indirildi:', path)
"
else
  echo "[OK] Wan T5 mevcut: ${WAN_T5}"
fi


# --- Checkpoint kaydetme sıklığı ---
SAVE_STEPS=$(( ADIM / 5 ))
(( SAVE_STEPS < 100 )) && SAVE_STEPS=100

# --- fp8 optimizasyonu (40 GB+ VRAM'de aktif) ---
FP8_FLAG=""
(( VRAM_GB >= 40 )) && FP8_FLAG="--fp8_base"

# --- Önbellek aşaması ---
echo ""
echo "[1/3] Latent önbelleği hazırlanıyor..."
python "${MUSUBI_DIR}/wan_cache_latents.py" \
  --vae "${WAN_VAE}" \
  --dataset_config "${VERI}/dataset.toml" \
  --skip_existing \
  2>&1 | tee -a "${LOG_FILE}"

echo ""
echo "[2/3] Metin gömme önbelleği hazırlanıyor..."
python "${MUSUBI_DIR}/wan_cache_text_encoder_outputs.py" \
  --t5 "${WAN_T5}" \
  --dataset_config "${VERI}/dataset.toml" \
  --skip_existing \
  2>&1 | tee -a "${LOG_FILE}"

# --- Eğitim ---
echo ""
echo "[3/3] Eğitim başlıyor (${ADIM} adım, bu ~$(( ADIM * 3 / 60 )) dk sürebilir)..."
START_TIME=$(date +%s)

python "${MUSUBI_DIR}/wan_train_network.py" \
  --dit "${MODEL_DIR}/transformer" \
  --vae "${WAN_VAE}" \
  --t5 "${WAN_T5}" \
  --dataset_config "${VERI}/dataset.toml" \
  --output_dir "${LORA_DIR}" \
  --output_name "${ISIM}" \
  --network_module networks.lora \
  --network_dim "${RANK}" \
  --network_alpha "${ALPHA}" \
  --optimizer_type adamw8bit \
  --learning_rate "${LR}" \
  --max_train_steps "${ADIM}" \
  --save_every_n_steps "${SAVE_STEPS}" \
  --mixed_precision bf16 \
  --gradient_checkpointing \
  --sdpa \
  ${FP8_FLAG} \
  2>&1 | tee -a "${LOG_FILE}"

END_TIME=$(date +%s)
SURE=$(( (END_TIME - START_TIME) / 60 ))

echo ""
echo "========================================================"
echo " Eğitim tamamlandı!"
echo "  Süre       : ${SURE} dakika"
echo "  LoRA dosyası: ${LORA_DIR}/${ISIM}.safetensors"
echo "  Log        : ${LOG_FILE}"
echo ""
echo "  Test komutu:"
echo "    POST /generate  {\"prompt\":\"...\", \"lora_path\":\"${ISIM}.safetensors\", \"lora_scale\":0.8}"
echo "========================================================"
