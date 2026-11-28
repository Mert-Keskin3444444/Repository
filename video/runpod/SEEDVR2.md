# SeedVR2 ile 1080p büyütme: karar notu

**Durum:** kod hazır, varsayılan değişmedi. `hd60` hâlâ Real-ESRGAN kullanır. SeedVR2 yalnızca
`bash seedvr2_kurulum.sh` bir kez çalıştırılınca ve `hd60s` (ya da `hd60 --yukseltici seedvr2`) seçilince devreye girer.
Kurulu değilse `hd60s` uyarı verip Real-ESRGAN ile devam eder. Hiçbir şey kendiliğinden indirilmez.

## Ne kazandırır (Real-ESRGAN x2'ye göre)
| | Real-ESRGAN x2 (şimdiki) | SeedVR2 3B |
|---|---|---|
| Çalışma şekli | Her kare tek başına (görüntü modeli) | Kareler 33'lük gruplar halinde birlikte (video difüzyon, tek adım) |
| Titreşim / kıpırdayan doku | Var: yaprak, saç, su gibi ince dokular kareden kareye farklı üretilir | Grup içinde zamansal tutarlı, gruplar arası 3 kare örtüşmeyle harmanlanır |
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

## A40'ta 480p → 1080p, 5 sn klip (81 kare) için süre ve VRAM
A40 için yayınlanmış ölçüm bulamadım; aşağıdakiler **tahmindir**, A/B denemesinde ölçülecek.
| | Real-ESRGAN x2 | SeedVR2 3B fp16, batch 33 |
|---|---|---|
| Süre (yalnızca büyütme) | ~15-30 sn (tahmin) | ~2-5 dk (tahmin) |
| VRAM | ~3-5 GB (tahmin) | ~20-30 GB, VAE çözme döşemeli (tahmin); 48 GB'a sığmalı |
| `hd60` toplam (RIFE + kodlama dahil) | ~1-2 dk (tahmin) | ~3-7 dk (tahmin) |

Projenin kendi kaynağı (SeedVR2 README): 16 GB+ VRAM önerilir, 24 GB+ kartlarda fp16 bellek ayarsız çalışır.
Yani "hem daha kaliteli hem daha hızlı" bu adımda mümkün değil: SeedVR2 kaliteyi alır, süreyi artırır. Hız için
`--seedvr2-batch 21` VRAM'i ve ilk grubu küçültür; tutarlılığı biraz azaltır.

## Sürüm sabitleme
- Kod: `git clone --depth 1 --branch v2.5.23 https://github.com/numz/ComfyUI-SeedVR2_VideoUpscaler`
  (bağımsız `inference_cli.py`, ComfyUI gerekmez). Etiket `seedvr2_kurulum.sh` içinde sabit.
- Not: depo sahibi ComfyUI'nin v0.28'den beri SeedVR2'yi yerleşik desteklediğini ve bu deponun artık bakım
  almadığını yazıyor. Bizim için sorun değil, çünkü sabit bir etiket kullanıyoruz ve ComfyUI kurmuyoruz.
- Model: `hf download numz/SeedVR2_comfyUI seedvr2_ema_3b_fp16.safetensors ema_vae_fp16.safetensors`
  → `/workspace/models/SEEDVR2`. CLI ayrıca SHA256 ile doğrular.
- Ayrı ortam açılmaz: mevcut `/workspace/envs/video` (torch + diffusers>=0.36 zaten var) kullanılır, ek ~6 GB'lık
  ikinci torch kurulumundan kaçınılır.

## Disk planı (ağ diski dolu)
Gereken: ~7.5 GB (fp16) ya da ~4 GB (fp8). Silinebilecekler, en güvenliden başlayarak:
1. **CogVideoX-2B (~10 GB, `/workspace/hf/hub/models--THUDM--CogVideoX-2b`)**: yalnızca 20 GB altı VRAM'li kartlar
   (Colab T4) için yedek model; A40'ta (48 GB) hiç seçilmiyor. Tek başına SeedVR2'yi sığdırmaya yeter.
   Silinirse `video --model cogvideox2b` pod'da tekrar indirmeyle çalışır.
2. `/workspace/logs` ve `/workspace/video/outputs` içindeki eski deneme videoları.
3. uv/pip önbelleği (`/root/.cache` kalıcı diskte değil; `/workspace/cache` içinde biriken varsa).
Silme işlemi mert onaylamadan yapılmaz.

## A/B denemesi (onaydan sonra, tek seferlik)
```bash
source /workspace/video/ortam.sh
rm -rf /workspace/hf/hub/models--THUDM--CogVideoX-2b      # onaylanırsa
bash /workspace/video/seedvr2_kurulum.sh
hd60  --video outputs/x.mp4 --out outputs/x_esrgan.mp4
hd60s --video outputs/x.mp4 --out outputs/x_seedvr2.mp4
```
Ölçülecek: iki satırdaki "Büyütme bitti (... sn)" süresi, `nvidia-smi` en yüksek VRAM, ve ince dokulu bir sahnede
gözle titreşim karşılaştırması. SeedVR2 kazanırsa varsayılan `HD60_YUKSELTICI=seedvr2` ile değiştirilebilir.
