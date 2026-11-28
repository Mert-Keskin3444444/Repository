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

## 5. Ses Klonlama (Chatterbox)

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

## 6. Dudak Senkronu (LatentSync)

Konuşan bir karakter videosunu ses dosyasıyla senkronize eder.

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

## 7. 1080p + 60 fps (HD Yükseltme)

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

## 8. YouTube Shorts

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

## 9. Hız ve Kalite Modları

| Mod | Komut / Ayar | Süre (5 sn) | Kalite |
|---|---|---|---|
| Hızlı (varsayılan) | `video --prompt "..."` | 480p ≈ 3–5 dk | İyi |
| Kaliteli | `video --prompt "..." --resolution 720p --yavas` | 15–30+ dk | Yüksek |
| HD 60fps | `--hd60` eklenerek | +1–2 dk | Çok yüksek |
| HD 60fps Max | `hd60s` | +3–7 dk | En yüksek |

> Hızlı mod, lightx2v LoRA ile 4 adımda üretir. Kalite farkı çoğu kullanımda fark edilmez.

---

## 10. Sorun Giderme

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
```
