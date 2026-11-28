#!/usr/bin/env bash
# Tek toplu GPU oturumu (A40): güncelle → bench → bf16 + PSNR → SeedVR2 A/B → hd60 60 fps doğrulaması → topla → pod'u durdur.
# Kullanım (pod'da, arka planda):  nohup bash /workspace/video/oturum.sh > /workspace/logs/oturum.log 2>&1 &
# Her adımın kendi süre sınırı var; hata ya da zaman aşımında sonraki adıma geçilir. Toplam bütçe OTURUM_DK (varsayılan 60).
# Adımlar SIRAYLA çalışır, aynı anda iki GPU/RAM işi yoktur.
# fp32 Wan kopyası yalnızca bf16 çıktısı aynı seed ile PSNR >= 45 dB verirse silinir (mert + genel müdür onaylı kural).
set -uo pipefail
BASLA=$(date +%s); OTURUM_DK=${OTURUM_DK:-60}
TS=$(date -u +%Y%m%d_%H%M); SON=/workspace/video/bench/sonuclar; TOPLA=$SON/oturum_$TS
LOG=/workspace/logs; mkdir -p $LOG $TOPLA
PY=/workspace/envs/video/bin/python
BENCH="$PY /workspace/video/bench/bench.py"
OZET=$TOPLA/ozet.txt

kalan_dk() { echo $(( OTURUM_DK - ($(date +%s) - BASLA) / 60 )); }
not() { echo "[$(date -u +%H:%M:%S)] $*" | tee -a $OZET; }
# adim AD SINIR_DK GEREKEN_DK komut...   (kalan süre GEREKEN_DK'dan azsa adım atlanır)
adim() {
  local ad=$1 sinir=$2 gerek=$3; shift 3
  if [ "$(kalan_dk)" -lt "$gerek" ]; then not "ATLANDI $ad (kalan $(kalan_dk) dk < $gerek dk)"; return 99; fi
  local t0=$(date +%s)
  timeout --signal=INT --kill-after=60 "${sinir}m" "$@" > $LOG/oturum_$ad.log 2>&1; local rc=$?
  not "$ad: çıkış=$rc süre=$(( $(date +%s) - t0 )) sn"; return $rc
}

not "BAŞLADI oturum_$TS (bütçe $OTURUM_DK dk)"

# 1) Kod güncelle (main)
adim guncelle 3 3 bash -c 'bash <(curl -fsSL https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/main/video/runpod_setup.sh)'
source /workspace/video/ortam.sh >/dev/null 2>&1 || true
# Maliyet bekçisi: 75 dk üst sınır, 1 dk tamamen boşta (GPU+CPU+ağ+disk+bağlantı; açılışta 5 dk tolerans) ise durdurur.
pgrep -f bekci.sh >/dev/null || nohup bash /workspace/video/bekci.sh 75 1 > /workspace/bekci.log 2>&1 &
cp "$0" $TOPLA/ 2>/dev/null || true

# 2) SageAttention 2 (bench'in ilk ayarı için; derlenemezse o ölçüm hatayı sonuc.json'a yazar)
adim sage_kurulum 12 50 bash /workspace/video/hiz_kurulum.sh

# 2b) Volume okuma hızı (pod lideri, ≤3 dk): tek akış + 8 paralel akış, Wan transformer shard'ları üzerinde.
# Not: okunan veri sayfa önbelleğine girer; ardından önbellek boşaltılmaya çalışılır (konteynerde izin olmayabilir).
cat > /tmp/okuma.sh <<'O'
W=$(ls -d /workspace/hf/hub/models--Wan-AI--Wan2.1-T2V-14B-Diffusers/snapshots/*/transformer 2>/dev/null | head -1)
[ -z "$W" ] && W=/workspace/models/Wan2.1-T2V-14B-bf16/transformer
cd "$W" || exit 1
ls -lS *.safetensors | awk '{printf "%s %.1f GB\n", $9, $5/1e9}'
sync; echo 3 > /proc/sys/vm/drop_caches 2>/dev/null && echo "drop_caches: tamam" || echo "drop_caches: izin yok"
B=$(ls -S *.safetensors | head -1)
t0=$(date +%s.%N); timeout 60 dd if="$B" of=/dev/null bs=16M count=256 status=none; t1=$(date +%s.%N)
python3 -c "print(f'tek akış: 4 GB / {$t1-$t0:.1f} sn = {4096/($t1-$t0):.0f} MB/s')"
t0=$(date +%s.%N)
ls *.safetensors | grep -v "^$B$" | head -8 | xargs -P8 -I{} timeout 90 dd if={} of=/dev/null bs=16M count=128 status=none
t1=$(date +%s.%N); N=$(ls *.safetensors | grep -v "^$B$" | head -8 | wc -l)
python3 -c "print(f'paralel x$N: {$N*2} GB / {$t1-$t0:.1f} sn = {$N*2048/($t1-$t0):.0f} MB/s')"
sync; echo 3 > /proc/sys/vm/drop_caches 2>/dev/null || true
O
adim okuma_hizi 4 3 bash /tmp/okuma.sh && cat $LOG/oturum_okuma_hizi.log >> $OZET

# 3) Bench, 720p, bench/README.md sırası
adim bench_gpu_sage_bf16 16 16 $BENCH --etiket gpu_sage_bf16 --offload gpu --attn sage --vae bf16 --tek --prompt-sayisi 1 --sure-siniri-dk 15
adim bench_gpu           13 13 $BENCH --etiket gpu --offload gpu --tek --prompt-sayisi 1 --sure-siniri-dk 12
adim bench_temel          9  9 $BENCH --etiket temel --tek --prompt-sayisi 1 --sure-siniri-dk 8
adim bench_rapor 3 1 $PY /workspace/video/bench/rapor.py --temel temel

# 4) bf16: dönüştür (transformer konteyner diskine) → aynı seed ile temel ayarla üret → PSNR >= 45 ise taşı, değilse dokunma
TR_DST=/workspace/models/Wan2.1-T2V-14B-bf16
if [ -f $TR_DST/transformer/config.json ]; then
  not "bf16 zaten tamam, atlandı"
elif adim bf16_donustur 15 30 $PY /workspace/video/bf16_donustur.py && [ -f /root/stage_tr/config.json ]; then
  T=/root/bf16_test; rm -rf $T; mkdir -p $T
  for d in scheduler tokenizer vae text_encoder model_index.json; do ln -s $TR_DST/$d $T/$d; done
  ln -s /root/stage_tr $T/transformer
  # Aynı ayar (offload gpu), aynı seed: fp32 "gpu" ölçümüne karşı doğrudan ffmpeg PSNR (rapor.json'un temel seçiminden bağımsız)
  adim bench_bf16 13 13 env WAN14B_YEREL=$T $BENCH --etiket bf16_gpu --offload gpu --tek --prompt-sayisi 1 --sure-siniri-dk 12
  A=$(ls -t $SON/gpu_[0-9]*/*.mp4 2>/dev/null | head -1); B=$(ls -t $SON/bf16_gpu_[0-9]*/*.mp4 2>/dev/null | head -1)
  PSNR=yok
  if [ -n "$A" ] && [ -n "$B" ]; then
    PSNR=$(ffmpeg -v info -i "$A" -i "$B" -lavfi psnr -f null - 2>&1 | grep -o 'average:[^ ]*' | tail -1 | cut -d: -f2)
    [ -z "$PSNR" ] && PSNR=yok
  fi
  not "bf16 PSNR (gpu fp32 ↔ bf16_gpu, $A ↔ $B) = $PSNR dB"
  if $PY -c "import sys; v='$PSNR'; sys.exit(0 if v!='yok' and (v=='inf' or float(v)>=45) else 1)"; then
    touch /workspace/BEKCI_BEKLE   # silme+kopya yarıda kesilirse model kaybolur: bekçi bu adımda durdurmaz
    adim bf16_tasi 10 4 $PY /workspace/video/bf16_donustur.py --tasi && not "fp32 silindi, bf16 yerinde"
    rm -f /workspace/BEKCI_BEKLE
  else
    not "PSNR < 45 ya da ölçülemedi: fp32 SİLİNMEDİ, stage kaybolacak"
  fi
else
  not "bf16 dönüşümü tamamlanmadı, fp32'ye dokunulmadı"
fi

# 5) SeedVR2 A/B + hd60 60 fps doğrulaması (720p bench klibi). esrgan koşusu aynı zamanda hd60 GPU doğrulamasıdır.
KLIP=$(ls -t $SON/gpu_[0-9]*/*.mp4 2>/dev/null | head -1)
if [ -z "$KLIP" ]; then
  not "720p klip yok, SeedVR2/hd60 atlandı"
else
  not "A/B klibi: $KLIP"
  adim seedvr2_kurulum 10 15 bash /workspace/video/seedvr2_kurulum.sh
  for U in esrgan seedvr2; do
    nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -lms 500 > $TOPLA/vram_$U.csv & SMI=$!
    adim hd60_$U 12 6 $PY /workspace/video/hd60.py --upscaler $U --video "$KLIP" --out $TOPLA/hd60_$U.mp4
    kill $SMI 2>/dev/null
    if [ -f $TOPLA/hd60_$U.mp4 ]; then
      not "$U: $(grep -h '^UPSCALER=' $LOG/oturum_hd60_$U.log) büyütme $(grep -h '^UPSCALE_SN=' $LOG/oturum_hd60_$U.log | cut -d= -f2) sn," \
          "tepe VRAM $(sort -n $TOPLA/vram_$U.csv | tail -1) MiB," \
          "çıktı $(ffprobe -v error -select_streams v:0 -count_frames -show_entries stream=width,height,r_frame_rate,nb_read_frames -of csv=p=0 $TOPLA/hd60_$U.mp4)"
    fi
  done
  [ -f $TOPLA/hd60_esrgan.mp4 ] && [ -f $TOPLA/hd60_seedvr2.mp4 ] && \
    ffmpeg -v error -y -i $TOPLA/hd60_esrgan.mp4 -i $TOPLA/hd60_seedvr2.mp4 \
      -filter_complex "[0:v][1:v]hstack,select=eq(n\,90)" -frames:v 1 $TOPLA/ab_kare.jpg
fi

# 5b) 60 fps GPU doğrulaması (PR #21 testi: kare aralığı 1/60, 1920x1080, süre ±0.1 sn → son satır GPU60_OK)
curl -fsSL -o /workspace/video/rife_60fps_gpu.sh \
  https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/main/tests/rife_60fps_gpu.sh \
  && adim rife60_gpu 8 4 env PY=$PY VIDEO_DIR=/workspace/video T=$TOPLA/rife60 bash /workspace/video/rife_60fps_gpu.sh ${KLIP:-} \
  && not "60fps: $(tail -1 $LOG/oturum_rife60_gpu.log)" || not "60fps GPU testi başarısız/atlandı: $(tail -1 $LOG/oturum_rife60_gpu.log 2>/dev/null)"

# 6) Son rapor (bf16 dahil), topla ve durdur
adim bench_rapor_son 3 0 $PY /workspace/video/bench/rapor.py --temel temel
cp $LOG/oturum_*.log $TOPLA/ 2>/dev/null; cp /workspace/bekci.log $TOPLA/ 2>/dev/null
{ echo "--- disk"; du -sh /workspace/* /workspace/*/* 2>/dev/null | sort -h | tail -30; df -h /workspace; } >> $OZET
not "BİTTİ toplam $(( ($(date +%s) - BASLA) / 60 )) dk → $TOPLA"
touch $TOPLA/BITTI
[ "${DURDURMA:-0}" = 1 ] || runpodctl stop pod "${RUNPOD_POD_ID:-}" || not "runpodctl ile durdurulamadı, dışarıdan durdurun"
