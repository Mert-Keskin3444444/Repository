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

## Dosyalar

- `generate.py` — asıl üretim kodu (komut satırı: `python generate.py --prompt "..."`).
- `Video_Uretici.ipynb` — tek tık not defteri (Colab ve RunPod Jupyter).
- `runpod_setup.sh` — RunPod terminali için tek komut kurulum.
- `requirements.txt` — gerekli Python paketleri.

## Ayarlar

| Ayar | Ne işe yarar |
|---|---|
| `--model auto/wan14b/wan1.3b/cogvideox2b` | Model seçimi (auto = GPU'ya göre) |
| `--resolution 480p/720p` | Wan için çözünürlük (720p için 40 GB+ önerilir) |
| `--frames` | Kare sayısı. Wan: 81 = ~5 sn (16 fps). CogVideoX: en fazla 49 = ~6 sn (8 fps) |
| `--steps` | Adım sayısı. Az = hızlı ama düşük kalite (varsayılan 50) |
| `--seed` | Aynı seed + aynı prompt = aynı video |

İpucu: Promptu İngilizce, detaylı yazın (özne, hareket, ortam, ışık, kamera hareketi).
