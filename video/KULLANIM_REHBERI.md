# Video Üretici — Kullanım Rehberi

Ücretsiz, kendi sunucunuzda çalışan AI video sistemi. RunPod üzerinde GPU kullanır; kapalıyken sadece disk ücreti (~0,014 $/saat) işler.

---

## 1. Pod'u Açma ve Kapama

**Açmak:** runpod.io → Pods → `video-uretici` → **Start**. Pod "Running" olunca model otomatik yüklenmeye başlar.

**Hazırlık kontrolü:**
```bash
curl http://<POD_IP>:7860/health
# {"status":"ready","model":"Wan-AI/Wan2.1-T2V-...","lora":true,"gpu":"..."}
```
`status: "ready"` gelene kadar bekleyin (~1–2 dk, model yükleniyor).

**Kapatmak (önemli):** İşiniz bitince mutlaka **Stop** edin. Açık pod saatte ~0,59 $ işler.

---

## 2. Web Arayüzü

RunPod → pod → **Connect → HTTP Service [Port 7860]** linkini açın.

Karanlık temalı arayüzde:
- **Prompt** kutusuna fikrinizi yazın (Türkçe veya İngilizce)
- **✨ Promptu otomatik geliştir** seçeneğini açık bırakın
- Süre kaydırıcısını 5–30 sn arasında ayarlayın
- Çözünürlük seçin: 480×272 / 480p / 720p / 1080p 60fps
- **Üret** butonuna tıklayın; video hazır olunca sayfada oynar ve indirilebilir

---

## 3. API ile Video Üretimi

### Temel istek
```bash
curl -X POST http://<POD_IP>:7860/generate \
  -H "Content-Type: application/json" \
  -d '{"prompt":"A red fox running in snow, cinematic","resolution":"480p","duration":5}' \
  -o video.mp4
```

### Parametreler
| Parametre | Değerler | Açıklama |
|---|---|---|
| `prompt` | metin | Video açıklaması |
| `resolution` | `small` / `480p` / `720p` / `1080p` | `small`=480×272, `1080p`=ESRGAN+RIFE ile upscale |
| `duration` | 5–30 | Saniye; >5 sn birden fazla klip üretilip birleştirilir |
| `enhance` | `true` / `false` | Prompt'u otomatik zenginleştir (varsayılan: true) |
| `seed` | tam sayı | Tekrarlanabilirlik için |

### 1080p 60fps örneği
```bash
curl -X POST http://<POD_IP>:7860/generate \
  -H "Content-Type: application/json" \
  -d '{"prompt":"Futuristic city at night, neon lights","resolution":"1080p","duration":5}' \
  -o video_1080p.mp4
```

### Süre tahmini sorgusu
```bash
curl "http://<POD_IP>:7860/estimate?duration=10&resolution=480p"
```

### Süre tablosu (RTX 4090)
| Süre | 1.3B model (hızlı) | 14B model |
|---|---|---|
| 5 sn (1 klip) | ~30 sn | ~3 dk |
| 10 sn (2 klip) | ~1 dk | ~6 dk |
| 30 sn (6 klip) | ~3 dk | ~18 dk |

Not: RIFE interpolasyon her klip için +5–10 sn, 1080p upscale ek süre ekler.

---

## 4. Ses Üretimi (TTS)

```bash
curl -X POST http://<POD_IP>:7860/tts \
  -H "Content-Type: application/json" \
  -d '{"text":"Merhaba, bu bir test.","lang":"tr"}' \
  -o ses_bilgi.json
# Yanıt: {"path":"/root/outputs/tts_....wav","elapsed":4.2}
```

Üretilen ses dosyasını indirmek için:
```bash
curl http://<POD_IP>:7860/audio/tts_DOSYAADI.wav -o ses.wav
```

---

## 5. Dudak Senkronu

Konuşan bir karakter videosu ile ses dosyasını birleştirir:

```bash
curl -X POST http://<POD_IP>:7860/lipsync \
  -F "video=@yuz.mp4" \
  -F "audio=@ses.wav" \
  -o konusan.mp4
```

**Gereksinimler:** yüz nette görünmeli, WAV formatı önerilir.

---

## 6. YouTube Shorts

9:16 dikey format, 60fps — `/shorts` endpoint'i kullanır:

```bash
curl -X POST http://<POD_IP>:7860/shorts \
  -H "Content-Type: application/json" \
  -d '{"prompt":"A waterfall in a tropical forest, vertical, cinematic","duration":10,"seed":42}' \
  -o short.mp4
```

| Parametre | Değer | Açıklama |
|---|---|---|
| `duration` | 1–60 | Saniye |
| `steps` | tam sayı | Varsayılan: 50 |
| `guidance` | ondalik | Varsayılan: 5.0 |

Çıktı: 540×960, 60fps.

---

## 7. Upscale (1080p Büyütme)

Mevcut bir videoyu dosya olarak gönderip büyütür; SeedVR2 kuruluysa onu kullanır, yoksa Real-ESRGAN'a düşer:

```bash
curl -X POST http://<POD_IP>:7860/upscale \
  -F "video=@video.mp4" \
  -o upscaled_bilgi.json
# Yanıt: {"path":"/root/outputs/upscaled_....mp4","upscaler":"seedvr2","elapsed":45.3}

# Sonucu indirmek için:
curl http://<POD_IP>:7860/video/upscaled_DOSYAADI.mp4 -o video_1080p.mp4
```

---

## 8. İyi Prompt Nasıl Yazılır?

Şablonu doldurun: `[özne] + [hareket] + [ortam] + [ışık] + [kamera]`

```
A red fox running through a snowy forest at sunrise, golden light, slow motion camera pull-back
An elderly craftsman carving wood in a sunlit workshop, close-up, shallow depth of field
A futuristic city at night with neon reflections on wet streets, aerial drone shot
```

---

## 9. Sorun Giderme

**"Pod başlamıyor"** — GPU doluysa 5–10 dk bekleyip tekrar deneyin.

**"status: loading sürüyor"** — Model yükleniyor, /health'i tekrar sorgulayın.

**"CUDA out of memory"** — Daha küçük resolution (`small` veya `480p`) deneyin.

**Video üretilmiyor** — TTS veya lipsync endpointlerini test ederek sunucunun ayakta olduğunu doğrulayın.

---

## 10. Hızlı Referans

```
Pod aç         → runpod.io › video-uretici › Start
Hazır mı?      → GET  /health          (status:"ready" bekle)
Web arayüzü    → Port 7860 HTTP Service
Video üret     → POST /generate        (resolution, duration, enhance)
Süre tahmini   → GET  /estimate
Ses üret       → POST /tts
Dudak senkron  → POST /lipsync
Shorts         → POST /shorts         (9:16, 60fps, max 60 sn)
Upscale        → POST /upscale        (SeedVR2 veya ESRGAN)
Pod kapat      → Stop (unutma!)
```
