#!/usr/bin/env bash
# Wan2.1 API sunucusunu baslatir.
# Pod her yeniden basladiginda bu script yeterli — pip kurar, kodu ceker, sunucuyu acar.
#
# Repo ozel (private) oldugu icin kimliksiz raw.githubusercontent.com/codeload.github.com erisimi
# calismiyor (404): moduller artik pod'daki yerel git klonundan ($LOCAL_REPO) kopyalanir.
# Kullanim (once bir kez, pod'da kimlik dogrulamali git ile):
#   git clone https://github.com/Mert-Keskin3444444/Repository /workspace/Repository
#   bash /workspace/Repository/video/runpod/sunucu_baslat.sh
#
# OTO-BASLAT (bir kez ayarla, her pod acilisinda calisssin):
#   RunPod pod ayarlarinda "Container Start Command" alani:
#   bash /workspace/video/runpod/sunucu_baslat.sh && sleep infinity

set -e

LOG=/tmp/server.log
PID_FILE=/tmp/server.pid
PORT=7860
DEST=/root
# Repo private: kimliksiz raw.githubusercontent.com/codeload.github.com 404 doner (13 Ara, Mert).
# Moduller pod'daki kimlik dogrulamali yerel git klonundan kopyalanir.
LOCAL_REPO="${LOCAL_REPO:-/workspace/Repository}"

# Zaten calisiyor mu?
if [ -f "$PID_FILE" ] && kill -0 "$(cat $PID_FILE)" 2>/dev/null; then
    echo "[sunucu] Zaten calisiyor (PID=$(cat $PID_FILE))"
    exit 0
fi

# ffmpeg/ffprobe: klip birlestirme, RIFE, QC, TTS ve yuz restore hepsi kullanir.
# runpod/pytorch:2.4.0 imajinda yok; eksikse her istek "[Errno 2] ... 'ffprobe'" ile dusuyordu
# (A40 pod, 6 Ara). Sistem paketi container diskinde oldugu icin her acilista kontrol edilir.
if ! command -v ffmpeg >/dev/null 2>&1 || ! command -v ffprobe >/dev/null 2>&1; then
    echo "[sunucu] ffmpeg/ffprobe yok, kuruluyor..."
    if command -v apt-get >/dev/null 2>&1; then
        export DEBIAN_FRONTEND=noninteractive
        apt-get update -qq >/dev/null 2>&1 || true
        apt-get install -y -qq --no-install-recommends ffmpeg >/dev/null 2>&1 || true
    fi
    if ! command -v ffprobe >/dev/null 2>&1; then
        echo "[sunucu] HATA: ffprobe kurulamadi; video uretimi calismayacak (apt-get install ffmpeg)" >&2
    fi
fi

# Gerekli paketleri kur.
# /workspace/pyenv network volume'de kalici bir venv; --system-site-packages ile
# pod imajinin CUDA'ya uygun torch'unu GORUR ve yeniden kurmaz.
# (Eski "pip --target /workspace/pylib" yontemi torch + CUDA 13 tekerleklerini de
#  hedefe kurup PYTHONPATH'in basina koyuyordu; imajin torch'unu gölgeliyordu.)
VENV="/workspace/pyenv"
PY="$VENV/bin/python"
# Taban python sabit yol DEGIL: imaja gore /usr/local/bin/python3 (eski) ya da yalnizca
# /usr/bin/python3.11 (runpod/pytorch:2.4.0) olabilir. Sabit yol yeni imajda venv'i kuramayip
# olmayan bir python'a dusuyor, sunucu hic acilmiyordu (A40 pod, 6 Ara).
BASE_PY="$(command -v python3.11 || command -v python3 || true)"
if [ -z "$BASE_PY" ]; then
    echo "[sunucu] HATA: python3 bulunamadi" >&2
    exit 1
fi
# Imajin torch'u (CUDA'ya uygun olan). pip kurulumlarinda bu surume sabitlenir; yoksa
# accelerate>=1.x 'torch>=2.6' isteyip venv'e torch 2.15+cu132 kuruyor, imajin torch'unu
# ve torchvision/torchaudio uyumunu bozuyordu.
TORCH_SURUM="$("$BASE_PY" -c "import torch; print(torch.__version__)" 2>/dev/null || true)"
# Venv'de imajinkinden farkli bir torch varsa (onceki surumlerin yan etkisi: torch 2.15 +
# ona uyumlu torchvision/torchaudio/triton/nvidia-*-cu13 venv'e kuruluyordu) venv tamamen
# yeniden kurulur. Yalnizca torch'u kaldirmak venv'deki torchvision/triton'u imajin torch'unun
# onunde birakir: import torchvision ve torch.compile kirilir.
VENV_TORCH="$("$PY" -c "import torch; print(torch.__version__)" 2>/dev/null || true)"
if [ ! -x "$PY" ] || [ -z "$VENV_TORCH" ] || { [ -n "$TORCH_SURUM" ] && [ "$VENV_TORCH" != "$TORCH_SURUM" ]; }; then
    echo "[sunucu] venv olusturuluyor: $VENV (taban: $BASE_PY, venv torch: ${VENV_TORCH:-yok}, imaj torch: ${TORCH_SURUM:-yok})"
    rm -rf "$VENV"
    if ! "$BASE_PY" -m venv --system-site-packages "$VENV"; then
        echo "[sunucu] UYARI: venv olusturulamadi, sistem python'u kullanilacak"
        PY="$BASE_PY"
    fi
fi
TORCH_SABIT=()
[ -n "$TORCH_SURUM" ] && TORCH_SABIT=("torch==$TORCH_SURUM")
# >>> diffusers_kisiti
# diffusers>=0.37 attention_dispatch.py'de "from __future__ import annotations" kullaniyor;
# torch<2.5'in custom_op sema cikarimi string tipleri tanimiyor ve import su hatayla cokuyor:
# "infer_schema(func): Parameter q has unsupported type torch.Tensor" (A40, imaj torch 2.4.1,
# diffusers 0.39 → model hic yuklenmedi, 6 Ara). 0.36.0 bu kalibi icermiyor ve ZImagePipeline'li ilk surum.
DIFFUSERS_UST=()
TORCH_MM="${TORCH_SURUM%%+*}"
TORCH_MA="${TORCH_MM%%.*}"; TORCH_MI="${TORCH_MM#*.}"; TORCH_MI="${TORCH_MI%%.*}"
if [ -n "$TORCH_SURUM" ] && [ "$TORCH_MA" -eq "$TORCH_MA" ] 2>/dev/null && [ "$TORCH_MI" -eq "$TORCH_MI" ] 2>/dev/null \
   && { [ "$TORCH_MA" -lt 2 ] || { [ "$TORCH_MA" -eq 2 ] && [ "$TORCH_MI" -lt 5 ]; }; }; then
    DIFFUSERS_UST=("diffusers<0.37")
fi
# <<< diffusers_kisiti
# diffusers yalnizca import edilebilir olmasi yetmez: <0.33 surumunde WanPipeline yok ve
# kontrol gecip kurulum atlanirsa model yuklemesi ImportError verir. Wan siniflarini dogrudan dene.
# sentencepiece + sacremoses: prompt_gelistir'in Türkçe->İngilizce modeli (opus-mt, MarianTokenizer)
# bunlar olmadan ImportError verip kaba sözlük çevirisine düşüyordu (site pod'u logu).
# opentelemetry-api 1.46 get_logger'ı keyword-only yaptı; fastapi 0.165 onu pozisyonel çağırıyor →
# HER istek TypeError ile 500 döner. Kurulu sürüm >=1.46 ise kontrol düşer ve aşağıda <1.46 kurulur.
if "$PY" -c "import fastapi, uvicorn, transformers, accelerate, peft, PIL, imageio, numpy, sentencepiece, sacremoses; from diffusers import WanPipeline, AutoencoderKLWan; import importlib.metadata as m; assert tuple(int(x) for x in m.version('opentelemetry-api').split('.')[:2]) < (1, 46)" 2>/dev/null; then
    echo "[sunucu] Paketler zaten kurulu — atlanıyor (~40s tasarruf)"
else
    echo "[sunucu] Paketler kuruluyor (ilk kez veya eksik)..."
    # transformers kurulum.sh ile aynı sınırda: 5.x Wan/UMT5 yığınıyla doğrulanmadı.
    "$PY" -m pip install -q \
        fastapi "opentelemetry-api<1.46" "uvicorn[standard]" "transformers>=4.49.0,<5" accelerate peft sentencepiece sacremoses \
        opencv-python-headless spandrel ftfy \
        python-multipart Pillow imageio imageio-ffmpeg numpy "${TORCH_SABIT[@]}"
    # --upgrade diffusers için: --system-site-packages venv'inde sistemdeki eski
    # diffusers'ı (AutoencoderKLWan'sız) gölgeler. Kısıtlar AYNI çağrıda verilmeli:
    # yalnız diffusers yükseltilirse resolver en yeni diffusers'ı seçip huggingface_hub'ı
    # 2.x'e çeker ve kurulu transformers 4.x'i kırar (hub<1.0 ister).
    "$PY" -m pip install -q --upgrade "diffusers>=0.36.0" "${DIFFUSERS_UST[@]}" "transformers>=4.49.0,<5" "huggingface_hub<1.0" "${TORCH_SABIT[@]}"
fi
# SeedVR2 (/upscale "seedvr2"): hd60.py sunucunun python'unda calisir. Kucuk bagimliliklari
# seedvr2_kurulum.sh yalnizca envs/video'ya kuruyordu; sunucu venv'inde rotary_embedding_torch
# olmadigi icin SeedVR2 her istekte cokup sessizce ESRGAN'a dusuyordu (A40, 6 Ara).
if [ -f /workspace/apps/SeedVR2/inference_cli.py ] && ! "$PY" -c "import rotary_embedding_torch, omegaconf, einops" 2>/dev/null; then
    echo "[sunucu] SeedVR2 bagimliliklari kuruluyor..."
    "$PY" -m pip install -q omegaconf==2.3.0 einops==0.8.2 rotary-embedding-torch==0.9.2 "${TORCH_SABIT[@]}" \
        || echo "[sunucu] UYARI: SeedVR2 bagimliliklari kurulamadi; /upscale ESRGAN'a duser" >&2
fi
# mert_engine prompt parser (ses/sfx otomatik ayrıştırma) — YEDEK: aşağıdaki tarball adımı
# her açılışta güncel kopyayı $DEST/mert_engine'e koyar; server_main.py $DEST'ten çalıştığı için
# o kopya site-packages'taki (bir kez kurulup hiç güncellenmeyen) pip kopyasından önce gelir.
if ! "$PY" -c "from mert_engine.prompt.parser import parse" 2>/dev/null; then
    echo "[sunucu] mert_engine kuruluyor..."
    "$PY" -m pip install -q "git+https://github.com/Mert-Keskin3444444/Repository.git" || true
fi
# Torch'un imajdaki surum oldugunu dogrula (gölgelenme olmamali)
"$PY" -c "import torch; print('[sunucu] torch', torch.__version__, 'cuda', torch.cuda.is_available())" || true

# Tum modulleri yerel git klonundan kopyala (modüler split: app.py giriş noktası).
if [ ! -d "$LOCAL_REPO/.git" ]; then
    echo "[sunucu] HATA: $LOCAL_REPO yok ya da git klonu degil (repo private, raw.githubusercontent.com" >&2
    echo "  erisimi kaldirildi). Once: git clone https://github.com/Mert-Keskin3444444/Repository $LOCAL_REPO" >&2
    exit 1
fi
# KK bulgusu (13 Ara, #287): klon yalnizca BIR KEZ yapilip hic guncellenmezse "kodu ceker" vaadi
# tutulmaz, pod sessizce eski koda doner (sessiz bayatlama — Kapi 2 ihlali). --ff-only: beklenmedik
# merge/rebase yapmaz; offline/auth suresi dolmussa hata vermez AMA goze carpan bir UYARI basar ve
# mevcut klonla devam eder (set -e altinda script'i durdurmaz).
if ! git -C "$LOCAL_REPO" pull --ff-only 2>&1; then
    echo "[sunucu] UYARI: $LOCAL_REPO guncellenemedi (offline/auth?); mevcut (bayat olabilir) klon kullanilacak" >&2
fi
echo "[sunucu] Moduller kopyalaniyor ($LOCAL_REPO)..."
# Mert'in kalici kurali (13 Ara 2026, 01:45): tek tek dosya adi yazmayi BIRAK — her yeni modul
# dosyasi bu script'e dokunulmadan calismali ("dosya unutma" cokmesi tekrar olmasin). Onceki
# enumerasyon en az DORT dosyayi unutmustu: muzik_kutuphanesi.py/adim_senkron.py (Y1 bulgusu, #298
# sonrasi), shorts.py (hd60.py "import shorts" yapiyor), ses_kutuphanesi.py (sfx_miks.py
# "import ses_kutuphanesi" yapiyor) ve karakter_kutuphanesi.py (server_main.py "import
# karakter_kutuphanesi" yapiyor, #300 sonrasi #301'in enumerasyonuna da eklenmemisti — main'de
# CI'yi kirmisti, bu PR'in glob mekanizmasi bunu kalici olarak cozer). Artik LOCAL_REPO'daki
# video/runpod/*.py icindeki HER dosya, tek tek adlandirilmadan, hem $DEST'e (server_main.py vb.
# duz/bare import icin, orada calisir) hem /workspace/video/runpod'a (sfx_miks.py/hd60.py gibi alt
# surec olarak calisan betiklerin ayni dizindeki kardes moduller icin, sys.path[0]=betigin kendi
# dizini) kopyalanir. Paylasilan volume'de yarim dosya gorulmesin diye /workspace/video/runpod
# hedefi gecici dosya + atomik mv ile yazilir; $DEST zaten pod-yerel (tek surec), atomik mv gerekmez.
mkdir -p /workspace/video/promptlar /workspace/video/runpod "${OUTPUT_DIR:-/workspace/outputs}"
SAYAC=0
for SRC in "$LOCAL_REPO"/video/runpod/*.py; do
    AD="$(basename "$SRC")"
    cp "$SRC" "$DEST/$AD"
    cp "$SRC" "/workspace/video/runpod/$AD.tmp.$$" && mv -f "/workspace/video/runpod/$AD.tmp.$$" "/workspace/video/runpod/$AD"
    SAYAC=$((SAYAC + 1))
done
echo "  -> video/runpod/*.py: $SAYAC dosya (\$DEST + /workspace/video/runpod)"
# lipsync.sh tek .sh istisnasi: server_main.py config.RUNPOD_DIR icinde bu dosyayi ariyor
# (diger .sh'ler kurulum/bekci betikleri, pod acilisinda LOCAL_REPO'dan elle calistirilir,
# calisma-zamaninda kopyalanmasi gerekmez — glob'a dahil edilmedi).
if cp "$LOCAL_REPO/video/runpod/lipsync.sh" "/workspace/video/runpod/lipsync.sh.tmp.$$" 2>/dev/null; then
    mv -f "/workspace/video/runpod/lipsync.sh.tmp.$$" "/workspace/video/runpod/lipsync.sh"
    echo "  -> video/runpod/lipsync.sh"
else
    rm -f "/workspace/video/runpod/lipsync.sh.tmp.$$"
    echo "[sunucu] UYARI: lipsync.sh yerel kopyada yok, mevcut kopya kullanilacak"
fi

# video/*.py (ust seviye, runpod/ haric): server_main.py vb. bunlari /workspace/video'dan import
# ediyor (hizlandir.py, wan_yukleyici.py, prompt_gelistir.py...). Ayni dinamik mantik: tek tek
# isim yazilmaz, LOCAL_REPO'ya her eklenen ust seviye video/*.py dosyasi otomatik gelir.
SAYAC=0
for SRC in "$LOCAL_REPO"/video/*.py; do
    AD="$(basename "$SRC")"
    cp "$SRC" "/workspace/video/$AD.tmp.$$" && mv -f "/workspace/video/$AD.tmp.$$" "/workspace/video/$AD"
    SAYAC=$((SAYAC + 1))
done
echo "  -> video/*.py (ust seviye): $SAYAC dosya (/workspace/video)"

# Prompt kütüphanesi (veri dosyası, .py degil, glob'a girmez): önceden hiç güncellenmiyordu — canlı
# site 28.11 tarihli eski kopyayı kullanıyordu (sonraki tüm sözlük/tür düzeltmeleri prod'a
# ulaşmıyordu). Geçici dosyaya indir + atomik mv.
KUTUPHANE_HEDEF="/workspace/video/promptlar/kutuphane.json"
if cp "$LOCAL_REPO/video/promptlar/kutuphane.json" "$KUTUPHANE_HEDEF.tmp.$$" 2>/dev/null; then
    mv -f "$KUTUPHANE_HEDEF.tmp.$$" "$KUTUPHANE_HEDEF"
    echo "  -> video/promptlar/kutuphane.json"
else
    rm -f "$KUTUPHANE_HEDEF.tmp.$$"
    echo "[sunucu] UYARI: kutuphane.json yerel kopyada yok, mevcut kopya kullanilacak"
fi

# Fon müziği kütüphanesi (CC0): kalıcı volume'de yoksa arka planda onaylı id listesinden kurar
# (Keko testi, 14 Ara: /workspace/muzik hiç yoktu -> MUZ_KATALOG_YOK, final videoda müzik yoktu).
if [ -f "$LOCAL_REPO/tools/muzik_kutuphanesi/kurulum.sh" ]; then
    nohup bash "$LOCAL_REPO/tools/muzik_kutuphanesi/kurulum.sh" "$PY" > "${MUZIK_LOG:-/tmp/muzik_kurulum.log}" 2>&1 &
    echo "  -> muzik kütüphanesi kontrolü (log: ${MUZIK_LOG:-/tmp/muzik_kurulum.log})"
else
    echo "[sunucu] UYARI: muzik kurulum betiği yerel kopyada yok; fon müziği kütüphanesi kurulmayacak" >&2
fi

# mert_engine paketi: server_main tek-prompt ayrıştırıcısını (mert_engine.prompt.parser)
# buradan import ediyor; paket hiç indirilmediği için tek-prompt modu prod'da kapalıydı.
if [ -f "$LOCAL_REPO/mert_engine/__init__.py" ]; then
    rm -rf "$DEST/mert_engine"
    cp -r "$LOCAL_REPO/mert_engine" "$DEST/mert_engine"
    echo "  -> mert_engine/"
else
    echo "[sunucu] UYARI: mert_engine yerel kopyada yok (tek-prompt ayristirma devre disi kalir)"
fi

# QC kapisi modulu (workspace/video altında prompt_gelistir ile birlikte)
# set -e altında çıplak curl, GitHub'a anlık erişilemezse TÜM başlatmayı durduruyordu
# (sunucu QC'siz de çalışabilir). Geçici dosya + atomik mv; hata olursa mevcut kopya kalır.
QC_KAYNAK="$LOCAL_REPO/video/runpod/qc_kapisi.py"
QC_HEDEF="/workspace/video/qc_kapisi.py"
echo "[sunucu] qc_kapisi.py kopyalaniyor..."
mkdir -p "$(dirname "$QC_HEDEF")"
if cp "$QC_KAYNAK" "$QC_HEDEF.tmp.$$" 2>/dev/null; then
    mv -f "$QC_HEDEF.tmp.$$" "$QC_HEDEF"
else
    rm -f "$QC_HEDEF.tmp.$$"
    echo "[sunucu] UYARI: qc_kapisi.py yerel kopyada yok; mevcut kopya kullanılıyor (yoksa QC devre dışı)"
fi

# 4K buyutme agirligi: x4plus ile 5120x2880'e cikip 0.75x kuculturuz (x2plus 1440p'de bitip bicubic
# geriliyordu: 4K'nin ust ucte biri interpolasyondu, H2 P2-C olcumu). kurulum.sh bunu indiriyor ama eski
# volume'lerde yok; burada bir kez indirilir (varsa dokunulmaz). Indirilemezse hd60 x2plus ile devam eder.
if [ ! -f /workspace/loras/RealESRGAN_x4plus.pth ]; then
    mkdir -p /workspace/loras
    echo "[sunucu] RealESRGAN_x4plus.pth indiriliyor (4K buyutme)..."
    curl -fsSL -o /workspace/loras/RealESRGAN_x4plus.pth.tmp.$$ \
      https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth \
      && mv /workspace/loras/RealESRGAN_x4plus.pth.tmp.$$ /workspace/loras/RealESRGAN_x4plus.pth \
      || { rm -f /workspace/loras/RealESRGAN_x4plus.pth.tmp.$$
           echo "[sunucu] UYARI: RealESRGAN_x4plus.pth indirilemedi; 4K buyutme x2plus ile yapilacak" >&2; }
fi

echo "[sunucu] Baslatiliyor -> log: $LOG"
export HF_HOME=/workspace/hf
export PYTHONPATH="/root:/workspace/video:$PYTHONPATH"
# GPU bellek parçalanmasını önler; OOM riskini düşürür
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
# SageAttention2 varsayılan olarak açık (hiz_kurulum.sh önceden çalıştırılmışsa etkin olur;
# kurulu değilse hizlandir.sage_ac() sessizce atlar). Pod'da kapatmak için: STUDYO_HIZ=eski
export STUDYO_HIZ="${STUDYO_HIZ:-turbo}"
# İş sonu Wan ısıtması KAPALI (H4, Faz F 13 Ara): bu pod düzeninde pod her işten sonra durduruluyor,
# ısıtma Wan'ı network volume'dan ~81 sn geri okuyup hemen kapanmaya bırakıyordu (~0,013 $ boşa).
# Wan'ı bir sonraki üretim yükler. Pod'u uzun süre açık tutup ardı ardına iş alacaksanız: WAN_IS_SONU_ISIT=1.
export WAN_IS_SONU_ISIT="${WAN_IS_SONU_ISIT:-0}"

# torch.compile / inductor / Triton önbelleklerini network volume'a yönlendir.
# Varsayılan /tmp pod'a özgüdür; yeni pod açılınca sıfırdan derleme (25-30 dk) oluyordu.
# /workspace kalıcı olduğu için önbellek pod'lar arası paylaşılır.
export TORCHINDUCTOR_CACHE_DIR=/workspace/.cache/torchinductor
export TRITON_CACHE_DIR=/workspace/.cache/triton
export CUDA_CACHE_PATH=/workspace/.cache/nv_compute
export TORCHINDUCTOR_FX_GRAPH_CACHE=1
export TORCHINDUCTOR_AUTOGRAD_CACHE=1

# Klasörler yoksa oluştur; büyüyen cache 600GB volume'u doldurmasın.
# Dizin belirtilen GB sınırını aşmışsa temizlenir (sunucu_baslat pod açılışında çalışır, henüz
# hiçbir derleme çalışmadığından rm -rf güvenlidir; bir sonraki kullanımda yeniden derlenir).
# Wan 14B Triton kernelleri ölçülmedi; sınırlar geniş tutuldu (toplam ~7GB, 600GB volume'un %1'i).
_cache_hazirla() {
    local dir=$1 limit_gb=$2
    if [ -d "$dir" ]; then
        local kb; kb=$(du -s "$dir" 2>/dev/null | cut -f1 || echo 0)
        if [ "$(( kb / 1048576 ))" -ge "$limit_gb" ]; then
            echo "[sunucu] Cache $dir boyutu $((kb/1024))MB >= ${limit_gb}GB — eski cache siliniyor"
            rm -rf "$dir"
        fi
    fi
    mkdir -p "$dir"
}
_cache_hazirla /workspace/.cache/torchinductor 3
_cache_hazirla /workspace/.cache/triton 3
_cache_hazirla /workspace/.cache/nv_compute 1
unset -f _cache_hazirla
echo "[sunucu] Torch/Triton cache dizinleri: $TORCHINDUCTOR_CACHE_DIR, $TRITON_CACHE_DIR, $CUDA_CACHE_PATH"

# BUG-8 FIX: Paralel pod acilistaki /workspace/hf yarisini onle.
# Modeller cachede varsa Python atlayacak (salt okunur, guvenli).
# Yoksa: flock ile tek pod indiriyor, digerleri bekliyor (maks 10 dk).
mkdir -p "$HF_HOME"
(
  flock -x -w 600 9
  python3 -c "
import os, sys
os.environ['HF_HOME'] = '/workspace/hf'
# BUG-FIX: HuggingFace önbellek yapısı hub/ alt dizini altında
m1b3 = '/workspace/hf/hub/models--Wan-AI--Wan2.1-T2V-1.3B-Diffusers'
m14b = '/workspace/hf/hub/models--Wan-AI--Wan2.1-T2V-14B-Diffusers'
# Wan 2.1 silinmiş, Wan 2.2-5B duruyorsa sunucu 5B ile çalışır (config.SUNUCU_5B): 1.3B indirme.
import glob
m5b = '/workspace/hf/hub/models--Wan-AI--Wan2.2-TI2V-5B-Diffusers'
if glob.glob(m5b + '/snapshots/*/model_index.json'):
    print('[sunucu] Wan 2.2-5B hazir, on indirme atlaniyor.')
    sys.exit(0)
if os.path.isdir(m1b3) or os.path.isdir(m14b):
    print('[sunucu] Model cache tamam, on indirme atlanıyor.')
    sys.exit(0)
try:
    from huggingface_hub import snapshot_download
    print('[sunucu] 1.3B modeli ilk kez indiriliyor (lock altinda)...')
    snapshot_download('Wan-AI/Wan2.1-T2V-1.3B-Diffusers')
    print('[sunucu] Indirme tamamlandi.')
except Exception as e:
    print(f'[sunucu] On indirme basarisiz (sunucu yine baslar): {e}', file=sys.stderr)
" 2>&1
) 9>"$HF_HOME/.download.lock"

# -u: stdout dosyaya yonlendirilince Python blok tamponlar; "Pipeline hazir"dan sonraki satirlar
# (hizlandir yerlesimi, RIFE durumu, hatalar) dakikalarca/cokene kadar loga dusmuyordu (A40, 6 Ara).
# RunPod adresi internete acik: stüdyo ile ayni kullanici (mert) ve ayni sifre dosyasi. Kapatmak icin MERT_WEB_SIFRE="" ver.
if [ -z "${MERT_WEB_SIFRE+x}" ]; then
  SIFRE_DOSYASI=/workspace/video/.arayuz_sifre
  [ -s "$SIFRE_DOSYASI" ] || (umask 077; mkdir -p /workspace/video; python3 -c "import secrets; print(secrets.token_hex(8))" > "$SIFRE_DOSYASI")
  MERT_WEB_SIFRE="$(cat "$SIFRE_DOSYASI")"
fi
export MERT_WEB_SIFRE
echo "[sunucu] Giris: kullanici mert, sifre /workspace/video/.arayuz_sifre dosyasinda (ya da MERT_WEB_SIFRE)"
nohup "$PY" -u "$DEST/server_main.py" > "$LOG" 2>&1 &

echo $! > "$PID_FILE"
echo "[sunucu] PID=$!  port=$PORT"
echo "[sunucu] Sunucu arka planda basliyor, model paralel yukleniyor -> log: $LOG"

# Adim 1: Sunucunun HTTP'ye acilmasini bekle (maks 60s).
# Model arka planda yuklendiginden /health hemen "loading" doner — bu yeterli.
echo "[sunucu] HTTP erisilebilirlik bekleniyor (maks 60s)..."
SERVER_UP=0
for i in $(seq 1 12); do
    sleep 5
    STATUS=$(curl -sf "http://localhost:$PORT/health" 2>/dev/null || true)
    if echo "$STATUS" | grep -q '"status"'; then
        SSTATE=$(echo "$STATUS" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('status','?'))" 2>/dev/null || echo "?")
        echo "[sunucu] HTTP ACIK  durum=$SSTATE  (${i}x5s)"
        SERVER_UP=1
        break
    fi
done
if [ "$SERVER_UP" -eq 0 ]; then
    echo "[sunucu] HATA: 60 saniyede HTTP yanit yok. Son log:"
    tail -20 "$LOG"
    exit 1
fi

# Adim 2: Model hazir olunca log'a dusurmek icin arka plan izleyici baslatilir.
# sunucu_baslat.sh burada DÖNER (on_start.sh sleep infinity'ye gecebilir).
# Pod zaten kullanılabilir; model yüklenince aşağıdaki mesaj log'a düşer.
(
  echo "[sunucu] Model yükleme izleniyor (arka planda, maks 10dk)..."
  for i in $(seq 1 120); do
    sleep 5
    ST=$(curl -sf "http://localhost:$PORT/health" 2>/dev/null || true)
    MDL=$(echo "$ST" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('status','?'))" 2>/dev/null || echo "?")
    if [ "$MDL" = "ready" ]; then
        MODEL=$(echo "$ST" | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('model','?'))" 2>/dev/null || echo "?")
        echo "[sunucu] *** MODEL HAZIR ***  model=$MODEL  (${i}x5s = $((i*5))s)"
        break
    fi
  done
) >> "$LOG" 2>&1 &

echo ""
echo "[sunucu] *** OTO-BASLAT AYARI ***"
echo "         RunPod pod ayarlarinda Container Start Command:"
echo "         bash /workspace/video/runpod/sunucu_baslat.sh && sleep infinity"
