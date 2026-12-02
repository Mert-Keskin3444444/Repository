# Mert Engine'e Yeni Bileşen Ekleme

Motora yeni bir şey eklemek için tek satır yeterli:

```python
from mert_engine.core.registry import register

@register("generate", "seedance")   # kategori, isim
class SeedanceGenerator:
    def run(self, prompt: str, cfg):
        # ... üretim kodu ...
        return video_path, "seedance", cfg.seed
```

Motor bir sonraki çalışmada bunu otomatik bulur.

## Kategoriler

| Kategori | Açıklama | Beklenen çıktı |
|----------|----------|---------------|
| `generate` | Video üretici | `(video_path, model_name, seed)` |
| `enhance` | Upscale / interpolasyon | `video_path` |
| `audio` | TTS / seslendirme | `wav_path` |
| `audio_sync` | Dudak senkronu | `video_path` |
| `color` | Renk profili | `video_path` |
| `qc` | Kalite kontrolü | `(passed: bool, metrics: dict)` |
| `prompt` | Prompt zenginleştirme | `enriched_str` |

## Eklenecek Bileşenler (Yol Haritası)

- [ ] `generate/seedvr2.py` — SeedVR2 video üretici
- [ ] `generate/seedance.py` — Seedance (yakınlaşma)
- [ ] `enhance/seedvr2_upscale.py` — SeedVR2 video SR
- [ ] `audio/chatterbox_v2.py` — Chatterbox v2
- [ ] `prompt/character.py` — Karakter tutarlılığı prompt şablonları
- [ ] `prompt/turkish_library.py` — Türkçe kapsamlı prompt kütüphanesi
- [ ] `color/lut.py` — .cube LUT dosyalarından profil
- [ ] `qc/vmaf.py` — VMAF referanssız kalite skoru

Her bileşen `@register()` ile işaretlendiği an Mert motoruna bağlanır.
