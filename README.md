# Ücretsiz AI video altyapısı

Metinden video, Türkçe seslendirme, dudak senkronu ve 1080p/60 fps iyileştirme yapan açık kaynak bir sistem.
Tüm kod `video/` klasöründe. **Tek giriş noktası `video/generate.py`** (her şey onu kullanır).

## Nereden başlamalı?

| Durum | Ne yapın |
|---|---|
| Ücretsiz denemek (Google Colab, T4) | `video/Video_Uretici.ipynb` → [Colab'da aç](https://colab.research.google.com/github/Mert-Keskin3444444/Repository/blob/main/video/Video_Uretici.ipynb) |
| RunPod'da en iyi kalite (A40) | Web Terminal'e: `bash <(curl -fsSL https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/main/video/runpod_setup.sh)` |
| RunPod'u güncellemek | `source /workspace/video/ortam.sh && guncelle` |

Ayrıntılar: [`video/README.md`](video/README.md) (Colab/genel) ve [`video/runpod/KULLANIM.md`](video/runpod/KULLANIM.md) (RunPod komutları).

## RunPod komutları (`source /workspace/video/ortam.sh` sonrası)

| Komut | İş |
|---|---|
| `video --prompt "..."` | Metinden video (Wan2.1-14B, varsayılan hızlı 4 adım mod; `--yavas` = eski 50 adım) |
| `video --sablon <id>` / `--liste` | Hazır gerçekçi prompt kütüphanesinden üret (`--dikey` = 9:16) |
| `video --image foto.jpg --prompt "..."` | Görüntüden video; `--ilk-kare` ilk kareyi Z-Image ile üretir, `--model wan22` / `wan22-i2v` = Wan2.2 |
| `seslendir --text "..." [--ref ses.wav]` | Türkçe seslendirme / ses klonlama (Chatterbox, VoxCPM2, Trendyol-TTS) |
| `seslendir --ref kayit.m4a --kaydet adim` / `--ses adim` | Kendi sesini kaydet, sonra hep onunla seslendir (`sesler` = liste) |
| `dudak yuz.mp4 ses.wav cikti.mp4` | Dudak senkronu (LatentSync 1.6) |
| `akicilastir --video x.mp4` | RIFE ile 16 → 32 fps |
| `hd60 --video x.mp4` | 1080p + 60 fps (Real-ESRGAN + RIFE) |
| `hd60s --video x.mp4` | 1080p + 60 fps, maksimum kalite SeedVR2 büyütme (en yavaş) (isteğe bağlı kurulum, bkz. `video/runpod/SEEDVR2.md`) |
| `shorts a.mp4 b.mp4 --seslendir "..."` | YouTube Shorts: 9:16, birleştirme, otomatik altyazı, müzik |
| `arayuz` | Video Stüdyosu (tarayıcı), Connect → HTTP 7860, şifreli; 20 dk boşta kalınca pod kendini durdurur |
| `guncelle` | Depodaki en güncel kodu pod'a çeker |

## Klasör yapısı

```
video/
  generate.py          # asıl üretim kodu (Colab + RunPod)
  Video_Uretici.ipynb  # tek tık not defteri
  runpod_setup.sh      # RunPod: kodu çek + gerekirse kur
  requirements.txt
  runpod/              # pod'da /workspace/video içine kopyalanan araçlar
    kurulum.sh ortam.sh app.py arayuz.sh tts.py ses_kurulum.sh lipsync.sh rife_interp.py hd60.py shorts.py
    seedvr2_kurulum.sh SEEDVR2.md   # isteğe bağlı SeedVR2 büyütücü + karar notu
  promptlar/           # hazır prompt kütüphanesi + yazım rehberi
```

Her PR GitHub Actions'ta GPU'suz kontrol edilir (`.github/workflows/kontrol.yml`).

Pod'u işiniz bitince **Stop** edin; kapalıyken yalnızca disk ücreti işler.
