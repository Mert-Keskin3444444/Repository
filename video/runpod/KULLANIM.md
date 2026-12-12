# RunPod: Video API Kullanımı

Sistem FastAPI tabanlı (`server.py`), port 7860'ta çalışır. Pod açılınca model otomatik yüklenir, elle başlatmaya gerek yoktur.

## Pod Açma / Kapama
- **Açmak:** runpod.io → Pods → `video-uretici` → **Start**
- **Kapamak:** **Stop** (kapalıyken sadece disk ücreti, açıkken ~0,59 $/saat)

## Hazırlık Kontrolü
```bash
curl http://<POD_IP>:7860/health
# {"status":"ready","model":"Wan-AI/Wan2.1-T2V-...","lora":true,"gpu":"..."}
# status:"loading" ise model henüz yükleniyor, ~1-2 dk bekle
```

## Web Arayüzü
RunPod → pod → Connect → **HTTP Service [Port 7860]**

Karanlık temalı arayüzde prompt yaz, süre ve çözünürlük seç, Üret'e bas.

---

## API Endpoint'leri

### Video üret — `POST /generate`
```bash
curl -X POST http://<POD_IP>:7860/generate \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "A snowy forest, cinematic",
    "resolution": "480p",
    "duration": 10,
    "enhance": true,
    "seed": 42
  }' \
  -o video.mp4
```

**resolution seçenekleri:**
| Değer | Boyut | Açıklama |
|---|---|---|
| `small` | 480×272 | En hızlı |
| `480p` | 832×480 | Hızlı |
| `720p` | 1280×720 | Yavaş |
| `1080p` | 832×480 → 1920×1080 | Real-ESRGAN + RIFE 60fps upscale |

**duration:** 5–30 sn. >5 sn birden fazla klip üretilip birleştirilir (her klip ~5 sn).

### Süre tahmini — `GET /estimate`
```bash
curl "http://<POD_IP>:7860/estimate?duration=10&resolution=480p"
# {"n_clips":2,"est_seconds":66,"est_minutes":1.1,"model":"..."}
```

### TTS — `POST /tts`
```bash
curl -X POST http://<POD_IP>:7860/tts \
  -H "Content-Type: application/json" \
  -d '{"text":"Merhaba dünya","lang":"tr","exaggeration":0.5}' \
  -o ses_bilgi.json
# Yanıt: {"path":"/root/outputs/tts_....wav","elapsed":4.2}

# Ses dosyasını indir:
curl http://<POD_IP>:7860/audio/DOSYAADI.wav -o ses.wav
```

### YouTube Shorts — `POST /shorts`
```bash
curl -X POST http://<POD_IP>:7860/shorts \
  -H "Content-Type: application/json" \
  -d '{"prompt":"A waterfall, vertical cinematic","duration":10}' \
  -o short.mp4
```
Çıktı: 540×960 dikey, 60fps. `duration` maksimum 60 sn.

### Upscale (SeedVR2/ESRGAN) — `POST /upscale`
```bash
curl -X POST http://<POD_IP>:7860/upscale \
  -F "video=@video.mp4" \
  -o upscale_bilgi.json
# {"path":"/root/outputs/upscaled_....mp4","upscaler":"seedvr2","elapsed":45.3}

curl http://<POD_IP>:7860/video/upscaled_DOSYAADI.mp4 -o video_1080p.mp4
```
SeedVR2 kuruluysa kullanır, yoksa Real-ESRGAN'a düşer.

### Dudak senkronu — `POST /lipsync`
```bash
curl -X POST http://<POD_IP>:7860/lipsync \
  -F "video=@yuz.mp4" \
  -F "audio=@ses.wav" \
  -o sonuc.mp4
```

---

### Reklam şablonu — `POST /jobs/reklam`
4 sahne (Hook → ürün yakın çekim → kullanım → logo/slogan boş alanı), Sinema modu (20 adım), 20 sn = 4 klip,
her sahne kendi klibinde. Ürün fotoğrafı verilirse (I2V sunucu) her klip o kareden başlar (ürün kilidi).
```bash
curl -X POST $POD/jobs/reklam -H 'Content-Type: application/json' \
  -d '{"urun":"mat siyah çelik termos","kullanim":"dağ yürüyüşünde","marka":"Acme","slogan":"Hep sıcak"}'
# {"job_id":"...","sablon":"reklam","sahneler":[...4 metin...],"slogan":"Hep sıcak"}  -> GET /status/{job_id}
```
Alanlar: `GET /sablonlar`. Slogan videoya çizilmez (Wan yazı çizemez), yanıtta döner. Hızlı önizleme: `"mod":"turbo"`.

## Süre Tahminleri (RTX 4090)
| Süre | 1.3B model | 14B model |
|---|---|---|
| 5 sn, 1 klip | ~30 sn | ~3 dk |
| 10 sn, 2 klip | ~1 dk | ~6 dk |
| 30 sn, 6 klip | ~3 dk | ~18 dk |

Not: RIFE her klip için +5–10 sn, 1080p upscale ek süre ekler. `1.3B` modeli cache'deyse otomatik kullanılır (hızlı mod), yoksa `14B`'ye düşer.
