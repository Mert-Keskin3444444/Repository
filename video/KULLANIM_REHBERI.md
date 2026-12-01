# Video Üretici — Kullanım Rehberi

Ücretsiz, kendi sunucunuzda çalışan AI video sistemi. RunPod üzerinde isteğe bağlı açılan bir A40 GPU kullanır; kapalıyken sadece disk ücreti (≈ 0,07 $/saat) işler.

---

## 1. Pod'u Açma ve Kapama

**Açmak:**
1. [runpod.io](https://runpod.io) → Pods → `video-uretici` → **Start**.
2. Pod "Running" durumuna geçene kadar bekleyin (genellikle 1–2 dakika).
3. GPU doluysa başlamaz; birkaç dakika sonra tekrar deneyin.

**Kapatmak (önemli):**
- İşiniz bitince mutlaka **Stop** edin. Açık pod saatte ≈ 0,59 $ işler.
- Claude'a "pod'u durdur" demeniz de yeterli.

---

## 2. Studio Arayüzünü Açma (Önerilen Yol)

Arayüz, tarayıcınızda çalışan bir Gradio panelidir (port 7860).

1. Pod açık durumdayken RunPod → **Connect → Web Terminal** tıklayın.
2. Terminalde şunu yazın:
   ```bash
   bash /workspace/video/arayuz.sh
   ```
3. Çıktı "Arayüz açılıyor (~3 dk)" diyecek. Model ilk açılışta yükleniyor.
4. RunPod → **Connect → HTTP Service [Port 7860]** tıklayın. Tarayıcıda Studio açılır.

> **Not:** Arayüz arka planda çalışır. Terminal penceresi kapatılsa bile devam eder.
> Günlük: `tail -f /workspace/logs/arayuz.log`

---

## 3. İlk Videonuzu Üretmek

Studio açıkken:

| Alan | Ne yazacaksınız |
|---|---|
| **Video açıklaması** | İngilizce prompt (aşağıda örnekler var) |
| **Çözünürlük** | 480p (hızlı, ~3–5 dk) veya 720p (daha kaliteli, ~15–20 dk) |
| **Süre** | 2–5 saniye |
| **Akıcılaştır** | İşaretli bırakın → 32 fps'e yükseltir |
| **Türkçe seslendirme** | Boş bırakırsanız ses eklenmez |
| **Seed** | -1 = rastgele; aynı seed + aynı prompt = aynı video |

**Video üret** butonuna tıklayın. Sonuç sağdaki video kutusunda oynar ve indirilebilir.

### İyi Prompt Nasıl Yazılır?

Şablonu doldurun: `[özne] + [hareket] + [ortam] + [ışık] + [kamera]`

```
A red fox running through a snowy forest at sunrise, golden light, slow motion camera pull-back
An elderly craftsman carving wood in a sunlit workshop, close-up, shallow depth of field
A futuristic city at night with neon reflections on wet streets, aerial drone shot
```

---

## 4. Terminal Komutları (Gelişmiş)

Studio yerine doğrudan terminal kullanmak isterseniz:

```bash
# 1) Ortamı yükle (her terminalde bir kez yapın)
source /workspace/video/ortam.sh

# 2) Temel video üretimi
video --prompt "A red fox running through a snowy forest at sunrise, cinematic"

# 3) 720p, 5 saniye
video --prompt "..." --resolution 720p

# 4) 1080p + 60 fps (Real-ESRGAN büyütme + RIFE)
video --prompt "..." --hd60

# 5) Maksimum kalite 1080p 60fps (SeedVR2 — daha yavaş, önce kurulum gerekir)
hd60 --upscaler seedvr2 --video outputs/video.mp4

# 6) Türkçe seslendirme
seslendir --text "Merhaba, bu bir deneme videosu." --out outputs/ses.wav

# 7) Ses klonlama (kendi sesiniz: 5–10 sn temiz WAV kaydı)
seslendir --text "Söylenecek metin" --ref benim_sesim.wav --out outputs/ses.wav

# 8) Dudak senkronu
dudak outputs/yuz.mp4 outputs/ses.wav outputs/konusan.mp4

# 9) Yalnızca akıcılaştırma (16 fps → 32 fps)
akicilastir --video outputs/video.mp4 --multi 2
```

Çıktılar: `/workspace/video/outputs/` (Jupyter sol panelinden indirilebilir).

---

## 5. API Uçları (curl / HTTP)

Sunucu port **7860**'ta çalışır. RunPod → **Connect → HTTP Service [Port 7860]** adresiyle erişilir.

### Video Üretimi — Asenkron (Önerilen)

RunPod'un 524 proxy timeout sınırını aşmak için yeni asenkron sistem kullanılır:

```bash
# Adım 1: İş başlat — anında job_id döner (<1 sn)
curl -s -X POST http://POD_ADRES:7860/jobs/generate \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"A red fox running in snow, cinematic", "resolution":"480p", "duration":5}'
# → {"job_id": "a3f7b2c1d4e5f6a7b8c9d0e1f2a3b4c5"}

# Adım 2: Durum sorgula (3–5 saniyede bir)
curl -s http://POD_ADRES:7860/status/a3f7b2c1d4e5f6a7b8c9d0e1f2a3b4c5
# → {"status":"running", "stage":"klip 1/1 uretiliyor", "progress":45, "elapsed":32.1, ...}

# Adım 3: Tamamlandığında video indir
# "status":"done" olunca — result alanındaki dosya adıyla:
curl -s http://POD_ADRES:7860/video/DOSYA_ADI --output video.mp4
```

**`/status/{job_id}` yanıt alanları:**

| Alan | Açıklama |
|---|---|
| `status` | `queued` / `running` / `done` / `error` |
| `stage` | İnsan okunabilir aşama adı (örn. "klip 1/1 uretiliyor") |
| `progress` | 0–100 ilerleme yüzdesi |
| `result` | Tamamlandığında dosya adı (GET /video/{result} ile indirilir) |
| `elapsed` | Geçen süre (saniye) |
| `enhanced_prompt` | Otomatik zenginleştirilen prompt (URL-encoded) |
| `lipsync_warning` | Lipsync başarısız olup ses gömme fallback'e geçilirse mesaj |
| `qc` | Kalite kontrol sonucu: `{"pass": true/false, "errors": [...], "elapsed_secs": N}` |
| `error` | Hata durumunda mesaj |

### Video Üretimi — Senkron (Geriye Dönük Uyumluluk)

> **Not:** Kısa işler (<60 sn) için kullanılabilir. Uzun üretimlerde RunPod 524 timeout verebilir; bunun yerine `/jobs/generate` tercih edin.

```bash
curl -s -X POST http://POD_ADRES:7860/generate \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"A fox in snow", "resolution":"480p"}' \
  --output video.mp4
```

Senkron yanıt header'ları:
- `X-Elapsed` — üretim süresi (saniye)
- `X-Enhanced-Prompt` — zenginleştirilen prompt (URL-encoded)
- `X-QC` — kalite kontrol sonucu: `pass` veya `fail`
- `X-QC-Warning` — QC hataları (yalnızca fail durumunda, `;` ile ayrılmış)
- `X-Lipsync-Warning` — lipsync başarısız olup ses gömme fallback'e geçilirse mesaj

### Diğer Uçlar

> **Önemli:** `/tts`, `/lipsync`, `/upscale`, `/shorts` uçları doğrudan dosya değil, `{path, elapsed}` içeren **JSON** döndürür. İndirmek için ikinci bir istek gerekir (aşağıdaki örneklere bakın).

| Uç | Yöntem | Açıklama |
|---|---|---|
| `/tts` | POST JSON | Türkçe/İngilizce TTS (Chatterbox). `{text, lang, exaggeration, cfg}` → JSON `{path}` |
| `/lipsync` | POST form-data | Dudak senkronu (LatentSync). `video` + `audio` dosya yükleme → JSON `{path}` |
| `/upscale` | POST form-data | Video büyütme (SeedVR2 veya ESRGAN). `video` dosya yükleme → JSON `{path, upscaler}` |
| `/shorts` | POST JSON | YouTube Shorts üretimi (9:16, 60fps). `{prompt, duration}` → JSON `{path}` |
| `/estimate` | GET | Tahmini üretim süresi. `?duration=5&resolution=480p` |
| `/loras` | GET | Kullanılabilir LoRA dosyalarını listeler (`{loras:[{name, path, size_mb}], dir}`) |
| `/health` | GET | Sunucu durumu, model, kuyruk bilgisi |
| `/video/{dosya}` | GET | Üretilmiş video dosyasını indir |
| `/audio/{dosya}` | GET | Üretilmiş ses dosyasını indir |

#### TTS örneği (iki adım):
```bash
# Adım 1: Ses üret, path al
RESP=$(curl -s -X POST http://POD_ADRES:7860/tts \
  -H 'Content-Type: application/json' \
  -d '{"text":"Bu bir deneme metnidir.", "lang":"tr"}')
# → {"path":"/root/outputs/tts_20261130_..._a1b2.wav", "elapsed":3.4}

# Adım 2: Dosya adını path'ten çek, GET /audio ile indir
DOSYA=$(echo $RESP | python3 -c "import sys,json; print(json.load(sys.stdin)['path'].split('/')[-1])")
curl -s http://POD_ADRES:7860/audio/$DOSYA -o cikti.wav
```

#### Lipsync örneği (iki adım):
```bash
# Adım 1: Dudak senkronu işlemi, path al
RESP=$(curl -s -X POST http://POD_ADRES:7860/lipsync \
  -F "video=@yuz.mp4" \
  -F "audio=@ses.wav")
# → {"path":"/root/outputs/lipsync_..._a1b2.mp4", "elapsed":18.2}

# Adım 2: Dosya adını çek, GET /video ile indir
DOSYA=$(echo $RESP | python3 -c "import sys,json; print(json.load(sys.stdin)['path'].split('/')[-1])")
curl -s http://POD_ADRES:7860/video/$DOSYA -o sonuc.mp4
```

#### Upscale örneği (iki adım):
```bash
# Adım 1: Upscale işlemi, path al
RESP=$(curl -s -X POST http://POD_ADRES:7860/upscale \
  -F "video=@video_480p.mp4")
# → {"path":"/root/outputs/upscaled_..._a1b2.mp4", "upscaler":"esrgan", "elapsed":65.0}

# Adım 2: Dosya adını çek, GET /video ile indir
DOSYA=$(echo $RESP | python3 -c "import sys,json; print(json.load(sys.stdin)['path'].split('/')[-1])")
curl -s http://POD_ADRES:7860/video/$DOSYA -o video_1080p60.mp4
```

### LoRA Parametreleri

`/jobs/generate` ve `/generate` uçlarına isteğe bağlı LoRA desteği eklenmiştir:

| Alan | Tür | Varsayılan | Açıklama |
|---|---|---|---|
| `lora_path` | string | — | LoRA dosya adı (sadece dosya adı, dizin yolu değil; `.safetensors` uzantılı) |
| `lora_scale` | float | `1.0` | LoRA ağırlığı (0.0 = devre dışı, 2.0 = maksimum etki) |

Kullanılabilir LoRA'lar: `GET /loras` → `{"loras": [{"name": "detay_v1.safetensors", "path": "/workspace/loras/detay_v1.safetensors", "size_mb": 307.2}], "dir": "/workspace/loras"}`

```bash
# Mevcut LoRA'ları listele
curl http://POD_ADRES:7860/loras

# LoRA ile video üret
curl -s -X POST http://POD_ADRES:7860/jobs/generate \
  -H 'Content-Type: application/json' \
  -d '{
    "prompt": "A cinematic portrait, ultra-detailed skin",
    "resolution": "720p",
    "lora_path": "detay_v1.safetensors",
    "lora_scale": 0.8
  }'
```

> **Not:** `lora_path` değeri yalnızca `/workspace/loras/` dizinindeki dosya adı olabilir. Dizin yolu veya `..` içeren değerler reddedilir.

---

## 6. Ses Klonlama (Chatterbox)

Sistemde iki ses modu vardır:

**Varsayılan ses (Chatterbox yerleşik):**
```bash
seslendir --text "Söylenecek metin Türkçe olabilir." --out outputs/ses.wav
```

**Kendi sesinizi klonlama:**
1. 5–10 saniyelik temiz bir ses kaydı yapın (WAV veya MP3, gürültüsüz).
2. Dosyayı pod'a yükleyin (Jupyter → Upload veya `scp`).
3. `--ref` ile kullanın:
   ```bash
   seslendir --text "Merhaba, bu benim sesimle oluşturuldu." \
             --ref /workspace/video/sesim.wav \
             --out outputs/klonlanmis.wav
   ```

Dili otomatik algılar; `--lang tr` ile Türkçe zorunlu kılabilirsiniz.

---

## 7. Dudak Senkronu (LatentSync)

Konuşan bir karakter videosunu ses dosyasıyla senkronize eder.

> **Her zaman açık:** `speech` alanı dolu olduğunda lipsync otomatik uygulanır — ayrıca bir komut vermek gerekmez. Lipsync başarısız olursa sistem ses gömme (audio embed) fallback'e geçer; bu durumda `/status` yanıtında `lipsync_warning` alanı veya senkron `/generate` cevabında `X-Lipsync-Warning` header'ı dolu gelir.

```bash
# Temel kullanım
dudak inputs/yuz_videosu.mp4 outputs/ses.wav outputs/sonuc.mp4

# Tam akış örneği: önce ses üret, sonra dudakları senkronize et
seslendir --text "Bu video yapay zeka ile üretildi." --out outputs/ses.wav
dudak outputs/karakter.mp4 outputs/ses.wav outputs/final.mp4
```

**Gereksinimler:**
- Yüz videosu: yüz net görünmeli, ciddi sapma/occlusion olmamalı.
- Ses: WAV formatı önerilir; kirli kayıtlarda sonuç bozulur.

---

## 8. 1080p + 60 fps (HD Yükseltme)

### Hızlı yol — Real-ESRGAN (varsayılan)

```bash
# Video üretiminden hemen sonra
video --prompt "..." --hd60

# Daha önce üretilmiş bir video için
hd60 --video outputs/video.mp4
```

Çıktı: `outputs/video_1080p60.mp4`

### Maksimum kalite — SeedVR2 (opsiyonel)

SeedVR2 daha iyi doku ve daha az titreşim sağlar; Real-ESRGAN'dan belirgin şekilde yavaştır (~3–7 dk / 5 sn klip).

**Bir kez kurulum (≈ 7.4 GB indirir, pod thread'i yapar):**
```bash
bash /workspace/video/seedvr2_kurulum.sh
```

**Kullanım:**
```bash
hd60 --upscaler seedvr2 --video outputs/video.mp4
# veya kısa yol:
hd60s --video outputs/video.mp4
```

> Kurulu değilse otomatik olarak Real-ESRGAN'a düşer, hata vermez.

---

## 9. YouTube Shorts

Shorts için dikey (9:16) çıktı üretmek istiyorsanız çözünürlüğü uygun seçin ve ffmpeg ile kırpın:

```bash
# Video üret (480p dikey: 480x832)
video --prompt "Vertical video of a waterfall, tall framing" \
      --resolution 480p

# Mevcut yatay videoyu dikey olarak kırp
ffmpeg -i outputs/video.mp4 \
       -vf "crop=ih*9/16:ih:(iw-ih*9/16)/2:0" \
       outputs/short.mp4
```

Studio'daki "Akıcılaştır" seçeneğiyle 32 fps'e yükseltip seslendirme ekleyebilirsiniz.

---

## 10. Hız ve Kalite Modları

| Mod | Komut / Ayar | Süre (5 sn) | Kalite |
|---|---|---|---|
| En hızlı | `resolution=small` (480x272) | ~1–2 dk | Temel |
| Hızlı (varsayılan) | `video --prompt "..."` | 480p ≈ 3–5 dk | İyi |
| Kaliteli | `video --prompt "..." --resolution 720p --yavas` | 15–30+ dk | Yüksek |
| HD 60fps | `--hd60` eklenerek | +1–2 dk | Çok yüksek |
| HD 60fps Max | `hd60s` | +3–7 dk | En yüksek |

> Hızlı mod, lightx2v LoRA ile 4 adımda üretir. Kalite farkı çoğu kullanımda fark edilmez.

---

## 11. Sorun Giderme

### "Pod başlamıyor"
- GPU doluysa 5–10 dakika bekleyip tekrar deneyin.
- Farklı bir data center seçin (RunPod → pod ayarları → "Edit").

### "CUDA out of memory" hatası
- 480p ile deneyin.
- Terminal ile çalışıyorsanız `--yavas` yerine hızlı modu kullanın (4 adım daha az bellek almaz, ama offload açıktır).
- Başka bir süreç GPU tutuyorsa: `fuser -k /dev/nvidia*`

### "Arayüz açılmıyor (port 7860)"
```bash
tail -50 /workspace/logs/arayuz.log   # hata mesajını görün
bash /workspace/video/arayuz.sh       # yeniden başlatın
```

### "Ses senkronsuz"
- Ses dosyasının WAV ve 16 kHz olduğundan emin olun:
  ```bash
  ffmpeg -i ses.wav -ar 16000 ses_16k.wav
  dudak video.mp4 ses_16k.wav cikti.mp4
  ```

### "Kurulum eksik / komutlar çalışmıyor"
```bash
bash /workspace/video/kurulum.sh
```

### "/jobs/generate isteği takılıp kaldı"
- `/status/{job_id}` ile ilerlemeyi kontrol edin.
- `status=error` ise `error` alanındaki mesajı inceleyin.
- Kuyruk doluysa (8 eşzamanlı iş) birkaç saniye bekleyin.

### "Pod çok pahalıya mal oldu"
- Kullandıkça öde: her çalışma oturumundan sonra **Stop** edin.
- Claude'a "pod kapalı mı?" diye sorabilirsiniz.

---

## Hızlı Başvuru Kartı

```
Pod aç    → runpod.io › video-uretici › Start
Arayüz    → bash /workspace/video/arayuz.sh  →  Port 7860
Ortam     → source /workspace/video/ortam.sh
Video     → video --prompt "..." [--resolution 720p] [--hd60]
Ses       → seslendir --text "..." [--ref ses.wav]
Dudak     → dudak video.mp4 ses.wav cikti.mp4
1080p 60  → hd60 --video outputs/x.mp4
Shorts    → ffmpeg -i x.mp4 -vf "crop=ih*9/16:ih:(iw-ih*9/16)/2:0" short.mp4
Çıktılar  → /workspace/video/outputs/
Pod kapat → runpod.io › video-uretici › Stop

API (async):  POST /jobs/generate → job_id  |  GET /status/{job_id} → ilerleme/sonuç
API (sync):   POST /generate → doğrudan video dosyası (kısa işler için)
TTS:          POST /tts → JSON{path}  |  GET /audio/{dosya} → WAV indir
Lipsync:      POST /lipsync → JSON{path}  |  GET /video/{dosya} → MP4 indir
Upscale:      POST /upscale → JSON{path}  |  GET /video/{dosya} → MP4 indir
Sağlık:       GET /health
```
