# Ücretsiz AI Video Üretimi (Wan2.1 + CogVideoX-2B)

Metinden video üreten, tek tıkla çalışan altyapı. GPU'yu kendisi algılar ve sığan en iyi modeli seçer.

| Nerede | GPU | Seçilen model | Maliyet | 5 sn video süresi (yaklaşık) |
|---|---|---|---|---|
| Google Colab | T4 16 GB | CogVideoX-2B (float16) | Ücretsiz | 15–25 dk |
| RunPod | A40 48 GB | **Wan2.1-T2V-14B** | ~0,40–0,60 $/saat | 480p: ~10–15 dk, 720p: ~30+ dk |
| RunPod | RTX 4090 24 GB | Wan2.1-T2V-14B (CPU offload) | ~0,35–0,70 $/saat | daha yavaş, 480p önerilir |

> Fiyatlar ve süreler tahmindir; RunPod fiyatları değişir. Video ne kadar uzun/yüksek çözünürlükse o kadar yavaş.

## 1) Ücretsiz: Google Colab (T4)

1. [![Colab'da aç](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/Mert-Keskin3444444/Repository/blob/main/video/Video_Uretici.ipynb)
2. **Çalışma zamanı → Çalışma zamanı türünü değiştir → T4 GPU**.
3. "2) Ayarlar" hücresine videonuzu İngilizce yazın.
4. **Çalışma zamanı → Tümünü çalıştır**. Video sayfada oynar ve bilgisayarınıza iner.

Not: CogVideoX-5B T4'te bellek hatası verdiği için Colab'da 2B sürüm kullanılır. Kaliteyi denemek isterseniz
`MODEL` menüsünden `wan1.3b` seçebilirsiniz (deneysel; T4 bfloat16 desteklemediği için float16 ile çalışır).

## 2) En iyi kalite: RunPod + Wan2.1-14B

1. runpod.io → **Deploy** → GPU: **A40** (veya RTX 4090 / A6000), şablon: **RunPod PyTorch**.
2. **Container/Volume Disk: en az 150 GB** (Wan2.1-14B dosyaları ~80 GB).
3. Pod açılınca **Connect → Jupyter Lab**. Sol panelden `Video_Uretici.ipynb` dosyasını yükleyin
   (bu klasördeki dosya), açın ve **Run → Run All Cells**. Aynı not defteri Colab'daki gibi çalışır.
   - Alternatif: **Connect → Web Terminal** ve şunu yapıştırın:
     ```bash
     bash <(curl -fsSL https://raw.githubusercontent.com/Mert-Keskin3444444/Repository/main/video/runpod_setup.sh)
     ```
4. İşiniz bitince pod'u **Stop/Terminate** edin, yoksa saatlik ücret işlemeye devam eder.

> Pod zaten kuruluysa tüm komutlar (seslendirme, dudak senkronu, 1080p/60 fps, web arayüzü) için
> [`runpod/KULLANIM.md`](runpod/KULLANIM.md) dosyasına bakın. Kodu güncellemek: `guncelle`.

## Dosyalar

- `generate.py` — asıl üretim kodu (komut satırı: `python generate.py --prompt "..."`).
- `Video_Uretici.ipynb` — tek tık not defteri (Colab ve RunPod Jupyter).
- `runpod_setup.sh` — RunPod: en güncel kodu `/workspace/video`'ya çeker, kurulum yoksa `runpod/kurulum.sh` ile kurar.
- `promptlar/` — 22 hazır gerçekçi prompt + negatif setleri ve prompt yazma rehberi ([`promptlar/README.md`](promptlar/README.md)).
- `runpod/` — pod araçları (seslendirme, kendi sesinizle klonlama, dudak senkronu, RIFE, 1080p/60, YouTube Shorts çıktısı, web arayüzü).
- `runpod/shorts.py` — Shorts/Reels/TikTok: 9:16 kırpma, çoklu klip birleştirme, Whisper ile otomatik altyazı, müzik.
- `runpod/SES_KLONLAMA.md` — kendi sesinizle Türkçe seslendirme: kullanım ve model araştırması.
- `requirements.txt` — gerekli Python paketleri.

## Ayarlar

| Ayar | Ne işe yarar |
|---|---|
| `--model auto/wan14b/wan1.3b/cogvideox2b` | Model seçimi (auto = GPU'ya göre) |
| `--resolution 480p/720p` | Wan için çözünürlük (720p için 40 GB+ önerilir) |
| `--frames` | Kare sayısı. Wan: 81 = ~5 sn (16 fps). CogVideoX: en fazla 49 = ~6 sn (8 fps) |
| `--steps` | Adım sayısı. Varsayılan 50; RunPod'da hızlı LoRA varsa 4 |
| `--yavas` | Hızlı 4 adım modunu kapatır |
| `--akici` | Bitince RIFE ile 32 fps'e akıcılaştırır (yalnızca RunPod) |
| `--hd60` | Bitince 1080p + 60 fps yapar (Real-ESRGAN + RIFE, yalnızca RunPod) |
| `--seed` | Aynı seed + aynı prompt = aynı video |
| `--sablon <id>` / `--liste` | Hazır prompt kütüphanesinden üret / şablonları listele |
| `--dikey` | 9:16 dikey video (Shorts/Reels), yalnızca Wan |
| `--negatif-turu` | Hazır negatif set: temel, temel_zh, gercekci, karakter, dikey |
| `--ek "..."` | Promptun sonuna metin ekler |

İpucu: Promptu İngilizce, detaylı yazın (özne, hareket, ortam, ışık, kamera hareketi). Ayrıntılı kurallar: [`promptlar/README.md`](promptlar/README.md).
