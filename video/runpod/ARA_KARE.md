# 60 fps ara kare (RIFE) — karar notu

## Ne değişti
| Önce | Şimdi |
|---|---|
| 16 fps → RIFE 4x = 64 fps → ffmpeg `fps=60` ile her 16 karede 1 kare atılıyordu (düzensiz aralık = mikro takılma) | Her 60 fps karesi tam zamanında üretiliyor: kare j için p = j·16/60, i = ⌊p⌋, t = p − i, RIFE doğrudan t anını üretiyor. Kare atma yok, aralıklar eşit |
| Büyütülmüş kareler ve RIFE çıktısı ayrı ayrı `mp4v` (kayıplı, eski MPEG-4) ara dosyalara yazılıyordu, sonra 3. kez kodlanıyordu | Büyütme çıktısı kayıpsız (x264 qp 0), RIFE kareleri ham olarak ffmpeg'e borulanıyor, yalnızca 1 kez son kodlama |
| Tüm video RAM'e yükleniyordu, her ara kare ayrı GPU çağrısı, fp32 | Akış halinde okuma/yazma (ayrı iş parçacıkları), bir kare çiftinin tüm ara anları tek GPU çağrısında, fp16 autocast |
| Sahne kesmesinde iki farklı görüntü üst üste bindirilmiş ara kare çıkıyordu | Sahne kesmesi (`--sahne 0.2`) algılanınca ara kare uydurulmaz, en yakın gerçek kare kullanılır |

Kanıt (CPU, `tests/rife_60fps.sh`, CI'da her PR'da çalışır): 1 sn 720p 16 fps testsrc → 60 kare, ffprobe kare aralıkları tek değer 0.0167 sn.

## Model karşılaştırması
Yöntem: gerçek kliplerde kareleri seyrelt (1/2 ve 1/3), RIFE ile geri üret, atılan gerçek karelerle karşılaştır (CPU, fp32).

| Klip | Ara kare | Karışım (blend) | RIFE 4.25 | **RIFE 4.26** | RIFE 4.26-heavy |
|---|---|---|---|---|---|
| tilki (Wan, 16 fps, 832x480) | 1/2 | 29.78 dB | 32.12 | **32.16** | 32.17 |
| tilki | 1/3, 2/3 | 28.42 | 32.04 | **32.13** | 32.02 |
| dudak senkron (25 fps) | 1/2 | 42.05 | 43.71 | **43.68** | 43.74 |
| dudak senkron | 1/3, 2/3 | 39.72 | 41.92 | **41.93** | 41.91 |
| Shorts örneği (30 fps, yazılı/yavaş görüntü) | 1/2 | 36.69 | 35.43 | **35.47** | 35.53 |
| Göreli hız | | — | 1.0x | **1.0x** | ~1.7x daha yavaş |

Shorts örneğinde neredeyse durağan, yazılı görüntüde düz karışım ölçüde biraz önde (hareket olmayınca RIFE'ın avantajı kalmıyor); hareketli Wan kliplerinde RIFE +2.3 ile +3.7 dB önde.

Sonuç: üç RIFE sürümü ±0.1 dB içinde (göz ile ayırt edilmez); heavy belirgin şekilde yavaş ve kazancı yok. **Varsayılan 4.26** (zaten kurulu, ek indirme yok). 4.25 ve 4.26-heavy `--model` ile denenebilir; forumlarda bazı sahnelerde 4.26'da artefakt görüldüğü bildiriliyor, böyle bir klipte `--model 4.25` deneyin.

Seçilmeyenler:
- **GIMM-VFI** (NeurIPS 2024): hızlı harekette daha az bulanıklık, ama RIFE'tan 3-6 kat yavaş ve cupy/CUDA derlemesi gerektiriyor. 16→60 fps'te kare başına 3.75 ara kare gerektiğinden 1080p'de dakikalar ekler. Wan'ın yavaş/orta hareketli kliplerinde fark küçük.
- **FILM** (Google): büyük harekette iyi ama TensorFlow, RIFE'tan ~10 kat yavaş; modern RIFE ile kalite farkı küçük.
- ffmpeg `minterpolate`: hızlı ama belirgin artefakt.

## Kullanım
```
akicilastir --video outputs/x.mp4 --fps 60                 # tam 60 fps
akicilastir --video outputs/x.mp4 --multi 2                # 32 fps (eski)
hd60 --video outputs/x.mp4 [--rife-model 4.25]            # 1080p + 60 fps
```
