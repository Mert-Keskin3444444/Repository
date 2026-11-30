# SeedVR2 ile 1080p büyütme: karar notu

**Durum:** kurulum tamamlandı, A/B ölçümlendi. `hd60` hâlâ Real-ESRGAN kullanır (varsayılan). `hd60s` (ya da `hd60 --upscaler seedvr2`) SeedVR2'yi devreye sokar.

## Onaylanan kapsam
- Varsayılan hızlı yol Real-ESRGAN olarak kalır. SeedVR2 isteğe bağlı **maksimum kalite** modudur:
  `hd60 --upscaler seedvr2` (kısayol `hd60s`) ya da Video Stüdyosu'nda "1080p · 60 fps · maksimum kalite (SeedVR2)".
- SeedVR2 kurulu değilse ya da çalışırken hata/bellek taşması (OOM) olursa uyarı basılır ve Real-ESRGAN ile devam edilir.
- İndirme ve GPU testi pod thread'inde yapıldı. GPU bütçesi: SeedVR2 için en fazla ~1 $.

## İndirme hacmi (önceden)
| Parça | İndirme |
|---|---|
| `seedvr2_ema_3b_fp16.safetensors` | 6.78 GB |
| `ema_vae_fp16.safetensors` | 0.50 GB |
| Kod (v2.5.23, `--depth 1`) + 6 küçük pip paketi | < 0.1 GB |
| **Toplam** | **≈ 7.4 GB** (CogVideoX-2B silinince ~10 GB boşalır) |

## Neden 3B, neden 7B değil (A40, 48 GB)
- 7B fp16 ağırlıkları tek başına 16.5 GB; 1080p'de 33 karelik grup + VAE ile 48 GB sınırına yaklaşır, büyük olasılıkla
  BlockSwap (ağırlıkları CPU'ya taşıma) gerekir, bu da süreyi kabaca 2-3 katına çıkarır (tahmin).
- 7B fp8 diski yarıya indirir ama A40 (Ampere) fp8'i donanımda hesaplayamaz, hız kazandırmaz.
- 3B fp16 (6.8 GB) A40'ta bellek ayarı gerektirmeden sığar (proje README'si: 24 GB+ kartta fp16 ayarsız çalışır),
  7B'ye göre yaklaşık 2 kat hızlıdır (parametre oranından tahmin). 1 $ bütçesi A40'ta (0.59 $/saat) ≈ 1 saat 40 dk eder
  kurulum + A/B rahat sığar.
- Karar: **3B fp16**. A/B sonucunda bellek ve süre bol çıkarsa 7B ikinci adımda ayrıca denenebilir.

## Ne kazandırır (Real-ESRGAN x2'ye göre)
| | Real-ESRGAN x2 (şimdiki) | SeedVR2 3B |
|---|---|---|
| Çalışma şekli | Her kare tek başına (görüntü modeli) | Kareler 33'lük gruplar halinde birlikte (video difüzyon, tek adım) |
| Titreşim / kıpırdayan doku | Her kare ayrı işlendiği için ince dokular kareden kareye değişebilir | Kareleri grup halinde işler; daha az titreşim beklenir (ölçülmedi, A/B'de test edilecek) |
| Detay | Keskinleştirir, yeni detay pek eklemez, "yağlı boya" görünümü olabilir | Gerçek doku üretir (cilt, kumaş, yazı), Wan'ın 480p bulanıklığını daha iyi toparlar |
| Risk | Düşük | Az da olsa uydurma detay, renk kayması (`--color_correction lab` ile düzeltilir) |
| Hız | Çok hızlı | Belirgin şekilde yavaş (aşağıda) |

## Boyut (Hugging Face'ten ölçüldü)
| Dosya | Boyut |
|---|---|
| `seedvr2_ema_3b_fp16.safetensors` (önerilen) | 6.78 GB |
| `seedvr2_ema_3b_fp8_e4m3fn.safetensors` | 3.39 GB |
| `seedvr2_ema_7b_fp16.safetensors` | 16.48 GB |
| `seedvr2_ema_7b_fp8_e4m3fn.safetensors` | 8.24 GB |
| `ema_vae_fp16.safetensors` (hepsi için gerekli) | 0.50 GB |
| Kod + küçük paketler (omegaconf, einops, rotary_embedding_torch) | < 0.1 GB |

Kaynak: `huggingface.co/api/models/numz/SeedVR2_comfyUI/tree/main`. **3B fp16 toplam ≈ 7.3 GB, 3B fp8 ≈ 3.9 GB.**
A40 Ampere kartıdır, fp8 hesaplamayı donanımda yapamaz: fp8 dosyası yalnızca diskten tasarruf eder, hız kazandırmaz
(çalışırken fp16'ya açılır). Bu yüzden disk yetiyorsa 3B fp16. 7B bu hız hedefiyle uyumsuz, önerilmez.

## A40'ta 720p → 1080p, 5 sn klip (81 kare) için süre ve VRAM — ÖLÇÜLDÜ

Test: `wan14b_20261129_030956_seed42.mp4`, 81 kare, 1280×720, 16 fps → 1920×1080, 60 fps
Pod: A40 46 GB, `video-uretici-2`, sunucu yüklü değil

| | Real-ESRGAN x2 | SeedVR2 3B fp16, batch 33 |
|---|---|---|
| **Büyütme süresi** | **78.3 sn** | **318.7 sn (~5.3 dk)** |
| **Max VRAM** | **28.2 GB** | **45.5 GB** |
| `hd60` toplam (RIFE + kodlama dahil) | ~110 sn | ~357 sn |
| OOM / hata | — | — (başarıyla tamamlandı) |
| Gerçekte kullanılan büyütücü | esrgan | seedvr2 |

**Yorum:** SeedVR2 ~4× daha yavaş ve neredeyse tam VRAM kullanıyor (45.5/46 GB). Sunucu (Wan modeli ~39 GB) aynı anda
yüklüyken SeedVR2 çalıştırılamaz; `hd60s` yalnızca sunucu durdurulmuş veya ayrı bir pod'da kullanılabilir.
Real-ESRGAN ise 28.2 GB kullanıyor — sunucuyla birlikte (39+28 > 46) yine çalışamaz; hd60 de tek başına pod gerektirir.

## Disk planı (ağ diski dolu)
Gereken: ~7.5 GB (fp16) ya da ~4 GB (fp8). Silinebilecekler, en güvenliden başlayarak:
1. **CogVideoX-2B (~10 GB, `/workspace/hf/hub/models--THUDM--CogVideoX-2b`)**: yalnızca 20 GB altı VRAM'li kartlar
   (Colab T4) için yedek model; A40'ta (48 GB) hiç seçilmiyor. Tek başına SeedVR2'yi sığdırmaya yeter.
   Silinirse `video --model cogvideox2b` pod'da tekrar indirmeyle çalışır.
2. `/workspace/logs` ve `/workspace/video/outputs` içindeki eski deneme videoları.
3. uv/pip önbelleği (`/root/.cache` kalıcı diskte değil; `/workspace/cache` içinde biriken varsa).
Durum (28.11): CogVideoX-2B silindi, diskte 26 GB boş; SeedVR2 için ek silme gerekmiyor.
Durum (30.11): SeedVR2 kuruldu, `/workspace/models/SEEDVR2/` altında 7.3 GB kullanıyor.

## A/B denemesi — TAMAMLANDI (30.11.2026)
```bash
source /workspace/video/ortam.sh
# CogVideoX-2B pod thread'inde silindi (26 GB boş), ek silme gerekmiyor
bash /workspace/video/seedvr2_kurulum.sh
for U in esrgan seedvr2; do
  nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits -lms 500 > /workspace/logs/vram_$U.csv & P=$!
  hd60 --upscaler $U --video outputs/x.mp4 --out outputs/x_$U.mp4 | tee /workspace/logs/ab_$U.log; kill $P
done
```
Çıktı dosyaları: `/workspace/video/outputs/ab2_esrgan.mp4`, `ab2_seedvr2.mp4`, `ab_kare.jpg` (yan yana kare)

## Sürüm sabitleme
- Kod: `git clone --depth 1 --branch v2.5.23 https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler`
  (bağımsız `inference_cli.py`, ComfyUI gerekmez). Etiket `seedvr2_kurulum.sh` içinde sabit.
- Not: depo sahibi ComfyUI'nin v0.28'den beri SeedVR2'yi yerleşik desteklediğini ve bu deponun artık bakım
  almadığını yazıyor. Bizim için sorun değil, çünkü sabit bir etiket kullanıyoruz ve ComfyUI kurmuyoruz.
- Model: `hf download numz/SeedVR2_comfyUI seedvr2_ema_3b_fp16.safetensors ema_vae_fp16.safetensors`
  → `/workspace/models/SEEDVR2`. CLI ayrıca SHA256 ile doğrular.
- Ayrı ortam açılmaz: mevcut `/workspace/envs/video` kullanılır, ek ~6 GB'lık ikinci torch kurulumundan kaçınılır.
  Wan üretimi bu ortamı paylaştığı için kurulum hiçbir mevcut paketi değiştirmez:
  - Önce SeedVR2'nin alt sınırlarını (diffusers ≥ 0.33.1, peft ≥ 0.17.0, torch ≥ 2.4) **kontrol eder**, eksikse yükseltmez, durur.
  - Yalnızca ortamda olmayan paketleri tam sürümle kurar: `omegaconf==2.3.0`, `einops==0.8.2`,
    `rotary-embedding-torch==0.9.2`, `psutil==7.2.2`.
  - Önce `uv pip install --dry-run` çalışır; çıktıda mevcut bir paketin kaldırılması/değişmesi (`-` satırı) varsa durur.
