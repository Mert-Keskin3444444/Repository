#!/usr/bin/env bash
# duygu_kurulum.sh — Orpheus-TTS Türkçe kurulumu (tts_duygu.py için)
# NOT: Fish-Speech 1.5 Türkçe desteklemiyor (CC-BY-NC-SA lisanslı da).
# VoxCPM2 zaten ses_kurulum.sh ile kurulu; bu betik yalnızca Orpheus'u ekler.
# A40 48 GB GPU üzerinde test edilmiştir.
# Çalıştırma: bash /workspace/video/duygu_kurulum.sh
# Tekrar çalıştırmak güvenlidir; mevcut ortamı atlar.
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
# Orpheus-TTS Türkçe  (Apache-2.0, ücretsiz)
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
        torchaudio \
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
# Özet
# ---------------------------------------------------------------------------
echo ""
echo "============================================="
echo "  ORPHEUS TÜRKÇE KURULUM TAMAMLANDI"
echo "============================================="
echo ""
echo "VoxCPM2 kurulu değilse önce: bash /workspace/video/ses_kurulum.sh"
echo ""
echo "Test et (13 duygu, her motoru dener):"
echo "  python /workspace/video/tts_duygu.py --test --out /workspace/duygu_test/"
echo ""
echo "Karşılaştır (aynı cümle, mevcut motorlar):"
echo "  python /workspace/video/tts_duygu.py --text 'Bunu sana söylemek zorundayım!' \\"
echo "    --duygu sinirli --karsilastir --out /workspace/duygu_karsilastir/"
echo ""
echo "Desteklenen duygular:"
echo "  sinirli neşeli üzgün sakin korkmuş alaycı fısıltı bağıran"
echo "  gülen ağlamaklı heyecanlı yorgun normal"
