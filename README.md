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
| `seslendir --text "..." [--ref ses.wav]` | Türkçe seslendirme / ses klonlama (Chatterbox) |
| `dudak yuz.mp4 ses.wav cikti.mp4` | Dudak senkronu (LatentSync 1.6) |
| `akicilastir --video x.mp4` | RIFE ile 16 → 32 fps |
| `hd60 --video x.mp4` | 1080p + 60 fps (Real-ESRGAN + RIFE) |
| `arayuz` | Tarayıcı arayüzü, Connect → HTTP 7860 |
| `guncelle` | Depodaki en güncel kodu pod'a çeker |

## Klasör yapısı

```
video/
  generate.py          # asıl üretim kodu (Colab + RunPod)
  Video_Uretici.ipynb  # tek tık not defteri
  runpod_setup.sh      # RunPod: kodu çek + gerekirse kur
  requirements.txt
  runpod/              # pod'da /workspace/video içine kopyalanan araçlar
    kurulum.sh ortam.sh app.py arayuz.sh tts.py lipsync.sh rife_interp.py hd60.py KULLANIM.md
```

Pod'u işiniz bitince **Stop** edin; kapalıyken yalnızca disk ücreti işler.
