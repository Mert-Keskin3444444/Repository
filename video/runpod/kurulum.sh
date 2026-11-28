#!/usr/bin/env bash
# Tüm video sistemini /workspace (kalıcı ağ diski) üzerine kurar. Tekrar çalıştırmak güvenlidir.
set -uo pipefail
export HF_HOME=/workspace/hf HF_HUB_ENABLE_HF_TRANSFER=1 UV_CACHE_DIR=/root/.cache/uv UV_LINK_MODE=copy UV_PYTHON_INSTALL_DIR=/workspace/uv-python
W=/workspace; L=$W/logs; mkdir -p $W/envs $W/apps $W/video/outputs $L
step(){ echo; echo "=== $1 ($(date +%T))"; }

step "1) Video ortamı (Wan2.1 / CogVideoX / RIFE)"
[ -x $W/envs/video/bin/python ] || uv venv --system-site-packages -p /usr/bin/python3 $W/envs/video
VIRTUAL_ENV=$W/envs/video uv pip install torchvision torchaudio "diffusers>=0.36.0" "transformers>=4.49.0,<5" "accelerate>=1.1.0" \
  sentencepiece ftfy imageio imageio-ffmpeg "huggingface_hub[cli,hf_xet]" hf_transfer opencv-python-headless tqdm peft "gradio>=6,<7" spandrel gguf faster-whisper
HF=$W/envs/video/bin/hf
mkdir -p $W/loras && $HF download lightx2v/Wan2.1-Distill-Loras wan2.1_t2v_14b_lora_rank64_lightx2v_4step.safetensors --local-dir $W/loras > $L/dl_lora.log 2>&1
[ -f $W/loras/RealESRGAN_x2plus.pth ] || curl -fsSL -o $W/loras/RealESRGAN_x2plus.pth \
  https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.1/RealESRGAN_x2plus.pth  # hd60.py (1080p büyütme)

# Shorts altyazı fontu: kalıcı diske kopyala (apt kurulumu pod yeniden başlayınca silinir)
mkdir -p $W/fonts; ls $W/fonts/*.ttf >/dev/null 2>&1 || { (apt-get install -y -qq fonts-dejavu-core >/dev/null 2>&1 || true); cp /usr/share/fonts/truetype/dejavu/DejaVuSans*.ttf $W/fonts/ 2>/dev/null || true; }

step "2) Model indirme: Wan2.1-T2V-14B (~80 GB)"
# bf16_donustur.py ile yerel kopya yapıldıysa (HF önbelleği silinmiş olur) 76 GB'ı yeniden İNDİRME
if [ -f $W/models/Wan2.1-T2V-14B-bf16/transformer/config.json ]; then
  echo "[i] Yerel bf16 Wan2.1-14B var, indirme atlandı"
else
  $HF download Wan-AI/Wan2.1-T2V-14B-Diffusers > $L/dl_wan.log 2>&1 &
fi
# CogVideoX-2B (~10 GB) yalnızca Colab yedeği; pod'da disk için varsayılan olarak indirilmez
[ "${KURULUM_COG:-0}" = 1 ] && $HF download THUDM/CogVideoX-2b > $L/dl_cog.log 2>&1 &
# Prompt geliştirici (prompt_gelistir.py): Türkçe -> İngilizce çeviri, ~300 MB, CPU'da çalışır
$HF download Helsinki-NLP/opus-mt-tr-en config.json pytorch_model.bin source.spm target.spm vocab.json \
  tokenizer_config.json generation_config.json > $L/dl_ceviri.log 2>&1 &

step "3) RIFE (kare ara doldurma)"
[ -d $W/apps/Practical-RIFE ] || git clone -q https://github.com/hzwer/Practical-RIFE $W/apps/Practical-RIFE
$HF download lopi999/rife_v4.26 flownet.pkl IFNet_HDv3.py RIFE_HDv3.py refine.py --local-dir $W/apps/Practical-RIFE/train_log > $L/dl_rife.log 2>&1
# İsteğe bağlı alternatifler (rife_interp.py --model 4.25 | 4.26-heavy), ~23 MB'lık ziplere
for v in 4.25 4.26.heavy; do d=$W/apps/rife_models/${v/.heavy/-heavy}
  [ -f $d/flownet.pkl ] || { $HF download Bash2X/RIFE-Models RIFE_v$v.zip --local-dir $W/apps/rife_models/zip >> $L/dl_rife.log 2>&1 &&
    python3 -c "import zipfile,sys,os; z=zipfile.ZipFile(sys.argv[1]); os.makedirs(sys.argv[2],exist_ok=True)
for n in z.namelist():
    b=os.path.basename(n)
    if n.startswith('train_log/') and b in ('flownet.pkl','IFNet_HDv3.py','RIFE_HDv3.py','refine.py'): open(os.path.join(sys.argv[2],b),'wb').write(z.read(n))" \
      $W/apps/rife_models/zip/RIFE_v$v.zip $d; }
done

step "4) LatentSync 1.6 (dudak senkronu)"
[ -d $W/apps/LatentSync ] || git clone -q https://github.com/bytedance/LatentSync $W/apps/LatentSync
[ -x $W/envs/latentsync/bin/python ] || uv venv -p 3.10 $W/envs/latentsync
VIRTUAL_ENV=$W/envs/latentsync uv pip install --index-strategy unsafe-best-match -r $W/apps/LatentSync/requirements.txt
$HF download ByteDance/LatentSync-1.6 whisper/tiny.pt latentsync_unet.pt --local-dir $W/apps/LatentSync/checkpoints > $L/dl_ls.log 2>&1
$HF download stabilityai/sd-vae-ft-mse config.json diffusion_pytorch_model.safetensors >> $L/dl_ls.log 2>&1

step "5) Chatterbox TTS (çok dilli, Türkçe dahil)"
[ -x $W/envs/tts/bin/python ] || uv venv -p 3.11 $W/envs/tts
VIRTUAL_ENV=$W/envs/tts uv pip install chatterbox-tts "setuptools<81"
$W/envs/tts/bin/python -c "from chatterbox.mtl_tts import ChatterboxMultilingualTTS as M; M.from_pretrained(device='cpu'); print('chatterbox ok')"

step "5b) Ses klonlama: VoxCPM2 + Trendyol-TTS (kendi sesinizle Türkçe)"
# ~10 GB: yalnızca açıkça istenince (KURULUM_SES=1 ya da sonradan: bash $W/video/ses_kurulum.sh)
if [ "${KURULUM_SES:-0}" = 1 ]; then
  bash $W/video/ses_kurulum.sh > $L/ses_kurulum.log 2>&1 || echo "[!] Ses klonlama kurulamadı, ayrıntı: $L/ses_kurulum.log"
else
  echo "[i] Atlandı. Kurmak için: bash $W/video/ses_kurulum.sh (~10 GB)"
fi

step "6) İndirmelerin bitmesi bekleniyor"
wait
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
du -sh $HF_HOME $W/envs/* $W/apps/* 2>/dev/null
echo "KURULUM_BITTI"
