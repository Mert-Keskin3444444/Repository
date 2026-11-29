#!/usr/bin/env bash
# duygu_kurulum.sh — Fish-Speech 1.5 + Orpheus Türkçe TTS kurulumu
# A40 48 GB GPU üzerinde test edilmiştir.
# Çalıştırma: bash /workspace/video/duygu_kurulum.sh
# Tekrar çalıştırmak güvenlidir; mevcut ortamları atlar.
set -euo pipefail

export HF_HOME=/workspace/hf
export HF_HUB_ENABLE_HF_TRANSFER=1
export UV_CACHE_DIR=/root/.cache/uv
export UV_LINK_MODE=copy
export UV_PYTHON_INSTALL_DIR=/workspace/uv-python
W=/workspace
mkdir -p $W/envs $W/logs

command -v uv >/dev/null || pip install -q uv

# ---------------------------------------------------------------------------
# 1. Fish-Speech 1.5  (Apache-2.0, ücretsiz)
# ---------------------------------------------------------------------------
FISH_ENV=$W/envs/fish
echo ""
echo "=== Fish-Speech 1.5 kurulumu ($FISH_ENV)"

if [ -x $FISH_ENV/bin/python ] && $FISH_ENV/bin/python -c "import fish_speech" 2>/dev/null; then
    echo "    [i] fish_speech zaten kurulu, atlaniyor."
else
    uv venv -p 3.11 $FISH_ENV
    # fish-speech en kararlı sürümü; torch önceden kurulu ise uyumlu sürüm alınır
    VIRTUAL_ENV=$FISH_ENV uv pip install \
        "fish-speech>=1.5.0" \
        "huggingface_hub[cli,hf_xet]" \
        hf_transfer \
        soundfile \
        2>&1 | tee $W/logs/fish_kurulum.log

    echo "--- Model indiriliyor (fishaudio/fish-speech-1.5) ---"
    $FISH_ENV/bin/hf download fishaudio/fish-speech-1.5 \
        2>&1 | tee $W/logs/fish_model_dl.log

    # Hızlı doğrulama
    $FISH_ENV/bin/python -c "
import torch, fish_speech
print('fish_speech ok  cuda:', torch.cuda.is_available())
" && echo "[✓] Fish-Speech kuruldu." || echo "[!] Fish-Speech doğrulama başarısız."
fi

# ---------------------------------------------------------------------------
# 2. Orpheus-TTS Türkçe  (Apache-2.0, ücretsiz)
# ---------------------------------------------------------------------------
ORPHEUS_ENV=$W/envs/orpheus
echo ""
echo "=== Orpheus-TTS Türkçe kurulumu ($ORPHEUS_ENV)"

if [ -x $ORPHEUS_ENV/bin/python ] && $ORPHEUS_ENV/bin/python -c "import transformers, snac" 2>/dev/null; then
    echo "    [i] Orpheus zaten kurulu, atlaniyor."
else
    uv venv -p 3.11 $ORPHEUS_ENV
    VIRTUAL_ENV=$ORPHEUS_ENV uv pip install \
        "transformers>=4.40.0" \
        "huggingface_hub[cli,hf_xet]" \
        hf_transfer \
        "snac>=1.2.0" \
        soundfile \
        "torch>=2.2.0" \
        "accelerate>=0.26.0" \
        2>&1 | tee $W/logs/orpheus_kurulum.log

    echo "--- Model indiriliyor (AbDhumal/orpheus-3b-turkish-tts-v2) ---"
    $ORPHEUS_ENV/bin/hf download AbDhumal/orpheus-3b-turkish-tts-v2 \
        2>&1 | tee $W/logs/orpheus_model_dl.log

    echo "--- SNAC ses kodeği indiriliyor ---"
    $ORPHEUS_ENV/bin/hf download hubertsiuzdak/snac_24khz \
        2>&1 | tee $W/logs/snac_model_dl.log

    $ORPHEUS_ENV/bin/python -c "
import torch, transformers, snac
print('transformers:', transformers.__version__)
print('snac ok  cuda:', torch.cuda.is_available())
" && echo "[✓] Orpheus kuruldu." || echo "[!] Orpheus doğrulama başarısız."
fi

# ---------------------------------------------------------------------------
# 3. Özet
# ---------------------------------------------------------------------------
echo ""
echo "============================================="
echo "  DUYGU SİSTEMİ KURULUM TAMAMLANDI"
echo "============================================="
echo ""
echo "Test et:"
echo "  python /workspace/video/tts_duygu.py --test --out /workspace/duygu_test/"
echo ""
echo "Kullanım:"
echo "  python /workspace/video/tts_duygu.py --text 'Bunu sana söylemek zorundayım!' --duygu sinirli --out cikti.wav"
echo "  python /workspace/video/tts_duygu.py --duygu gülen --text 'Bu kadar güzel bir şey!' --out cikti.wav"
echo ""
echo "Desteklenen duygular:"
echo "  sinirli neşeli üzgün sakin korkmuş alaycı fısıltı bağıran"
echo "  gülen ağlamaklı heyecanlı yorgun normal"
