# LoRA Eğitim Kılavuzu — Wan 2.1

Mevcut altyapı LoRA *çalıştırmayı* destekliyor (PR #67/#69). Bu kılavuz **kendi LoRA'nı eğitmeyi** anlatıyor.

---

## Hızlı Başlangıç

### 1. Eğitim verisi hazırla
```bash
# Referans videolar/görüntüler için:
python lora_veri_hazirla.py \
  --kaynak /workspace/referans_gorseller \
  --cikti  /workspace/lora_veri \
  --altyazi "hedef karakter açıklaması, yüksek kalite"
```

**Minimum veri:** 15 klip (her biri 2–5 sn) → iyi sonuç için 30–50 klip önerilir.

### 2. Eğitimi başlat

| Mod | Komut | VRAM | Süre | Tahmini Maliyet |
|-----|-------|------|------|-----------------|
| **Hızlı test** (1.3B) | `bash lora_egit.sh --model 1b3 --adim 300 --isim test_v1` | 16 GB | ~20 dk | ~$0.15 (A40) |
| **Orta** (14B) | `bash lora_egit.sh --model 14b --adim 1000 --isim keko_v1` | 40 GB | ~90 dk | ~$1.50 (A100) |
| **Tam kalite** (14B) | `bash lora_egit.sh --model 14b --adim 1500 --isim keko_v2` | 40 GB | ~2 saat | ~$2.50 (A100) |

### 3. LoRA'yı test et
```bash
# /generate endpoint'ine POST:
{
  "prompt": "hedef karakter ...",
  "lora_path": "keko_v1.safetensors",
  "lora_scale": 0.8
}
```

---

## Veri Kalitesi Rehberi

### Altyazı (caption) yazma
Altyazı kalitesi eğitim kalitesini doğrudan etkiler. İyi altyazı:
- **Ne yapıyor:** `bir tilki ormanda yavaşça yürüyor`
- **Stil/görünüm:** `anime tarzı, yumuşak ışık, vibrant renkler`
- **Karakter detayı:** `turuncu kürklü tilki, büyük yeşil gözler`

Kötü altyazı: `video_001`, `clip`, `görüntü`

### Minimum veri gereksinimleri

| Hedef | Minimum Klip | Önerilen |
|-------|-------------|---------|
| Stil LoRA | 15 | 40+ |
| Karakter LoRA | 20 | 50+ |
| Nesne/konsept | 10 | 25+ |

---

## Teknik Detaylar

### musubi-tuner parametreleri

| Parametre | 1.3B Değer | 14B Değer | Açıklama |
|-----------|-----------|----------|---------|
| `network_dim` | 16 | 32 | LoRA rank — yüksek = daha fazla kapasite, fazla VRAM |
| `network_alpha` | 8 | 16 | Ölçek = alpha/dim; genellikle dim/2 |
| `learning_rate` | 2e-4 | 1e-4 | 14B için daha düşük — aşırı uyumu önler |
| `max_train_steps` | 300–500 | 1000–1500 | Az veriyle fazla adım → aşırı uyum |
| `save_every_n_steps` | 100 | 200–300 | Ara checkpoint'ler kaliteyi değerlendirmek için |

### VRAM gereksinimleri

| Model | Min VRAM | Önerilen GPU |
|-------|---------|-------------|
| Wan 2.1 1.3B | 16 GB | RTX 4080 / A4000 |
| Wan 2.1 14B | 40 GB | A40 / A100 |

`--fp8_base` ile 14B modeli ~24 GB'a düşürülebilir (kalite minimal kayıp).

### Checkpoint seçimi
Eğitim birden fazla checkpoint kaydeder. Test sırası:
1. Son checkpoint (tam adım sayısı)
2. Son–1 checkpoint (aşırı uyum varsa)

Kalite değerlendirmesi için `/generate` endpoint'ini farklı `lora_scale` değerleriyle dene: 0.6 / 0.8 / 1.0.

---

## RunPod Pod Önerileri

### 1.3B hızlı test için
- **GPU:** RTX 4090 veya A4000 (~$0.49/saat)
- **Volume:** Mevcut `/workspace` hacmini kullan

### 14B tam eğitim için
- **GPU:** A100 80GB (~$1.99/saat) veya 2× A40 48GB
- **Volume:** Mevcut `/workspace` hacmini kullan — model zaten indirilmiş olmalı

---

## Sorun Giderme

**OOM (Bellek hatası):**
- `--fp8_base` ekle (otomatik ekleniyor ≥40 GB VRAM'de)
- `--gradient_checkpointing` ekle (zaten etkin)
- `batch_size = 1` yap (zaten 1)

**Çok kötü sonuç:**
- Altyazıları iyileştir (en önemli faktör)
- Klip sayısını artır (≥30)
- Adım sayısını artır (1500–2000)
- `lora_scale` 0.6–0.7'ye düşür (aşırı uyum varsa)

**musubi-tuner bulunamadı:**
- Script otomatik indirir; internet bağlantısı gerekli
- Manuel: `git clone https://github.com/kohya-ss/musubi-tuner.git /workspace/musubi-tuner`

---

*İlgili dosyalar: `lora_veri_hazirla.py`, `lora_egit.sh`, `config.py` (LORA_DIR tanımı), `workers.py` (inference), `server_main.py` (endpoint)*
