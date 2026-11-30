# Wan 2.1 Topluluk LoRA Kataloğu

Görsel kaliteyi ücretsiz artıran, `--kalite-lora` ile kullanılan topluluk LoRA'ları.

## Hızlı Kullanım

```bash
# Doku / detay artırıcı (en güvenli, düşük risk)
python generate.py --prompt "cinematic portrait of a woman in forest" --kalite-lora detay

# Gerçekçilik artırıcı (tetikleyici kelime zorunlu)
python generate.py --prompt "cinemoraX portrait, realistic skin" --kalite-lora realism

# FusionX kalite + hız (CFG kapalı, az adım)
python generate.py --prompt "..." --kalite-lora fusionx --steps 8 --guidance 1.0

# Özel ağırlık
python generate.py --prompt "..." --kalite-lora detay --kalite-scale 0.5
```

> Tüm LoRA'lar yalnızca `wan14b` (Wan 2.1 T2V 14B) modeliyle uyumludur.
> İlk çalıştırmada `~300 MB` indirme yapar; `/workspace/loras/` altına kaydedilir.

---

## Preset Detayları

### `detay` — DetailEnhancerV1

| Özellik | Değer |
|---|---|
| Kaynak | `DeepBeepMeep/Wan2.1` / `loras_accelerators/DetailEnhancerV1.safetensors` |
| Boyut | 307 MB |
| Lisans | WanGP projesi — kişisel/iş kullanımı ücretsiz |
| Tetikleyici | Yok |
| Önerilen scale | 0.4–0.7 (varsayılan: 0.6) |

**Ne yapar:** Doku netliğini, yüzey detaylarını ve ince ayrıntıları (kıyafet dokusu, saç telleri, cilt pörsüklüğü) belirgin şekilde artırır. WanGP projesinin dahili detail LoRA'sıdır; en çok test edilmiş preset budur.

**İpucu:** `--kalite-scale 0.4` ile başlayın; artefakt görürseniz düşürün.

---

### `realism` — Wan14B RealismBoost

| Özellik | Değer |
|---|---|
| Kaynak | `vrgamedevgirl84/Wan14BT2VFusioniX` / `OtherLoRa's/Wan14B_RealismBoost.safetensors` |
| Boyut | 307 MB |
| Lisans | Apache-2.0 *(CausVid bileşeni CC-BY-NC-SA 4.0 — ticari kullanımda dikkat)* |
| Tetikleyici | **`cinemoraX`** (promptunuza eklenmezse etki azalır) |
| Önerilen scale | 0.6–1.0 (varsayılan: 0.8) |

**Ne yapar:** Fotoğraf gerçekçiliğini artırır; özellikle cilt tonu, aydınlatma geçişleri ve yüz orantılarında gözle görülür fark yaratır.

**İpucu:** Promptun başına `cinemoraX` ekleyin. `--kalite-scale 0.6` güvenli başlangıç noktasıdır.

---

### `fusionx` — Wan2.1 FusionX LoRA (T2V)

| Özellik | Değer |
|---|---|
| Kaynak | `vrgamedevgirl84/Wan14BT2VFusioniX` / `FusionX_LoRa/Wan2.1_T2V_14B_FusionX_LoRA.safetensors` |
| Boyut | 317 MB |
| Lisans | Apache-2.0 *(CausVid bileşeni CC-BY-NC-SA 4.0 — ticari kullanımda dikkat)* |
| Tetikleyici | Yok |
| Önerilen scale | 1.0–2.0 (varsayılan: 1.0) |

**Ne yapar:** CausVid + AccVid + MoviiGen1.1 + MPS Reward LoRA bileşiminden üretilmiş; hem kaliteyi hem de üretim hızını artırır. Özellikle renk doygunluğu, hareket akıcılığı ve sahne bütünlüğünde etkili.

**Önerilen ayarlar:**
```
--steps 8 --guidance 1.0 --kalite-lora fusionx --kalite-scale 1.0
```

---

## Lisans Özeti

| Preset | Kişisel Kullanım | Ticari Kullanım |
|---|---|---|
| `detay` | ✅ Serbest | ✅ Serbest (WanGP lisansı) |
| `realism` | ✅ Serbest | ⚠️ CausVid bileşeni NC — dikkatli ol |
| `fusionx` | ✅ Serbest | ⚠️ CausVid bileşeni NC — dikkatli ol |

---

## Araştırma Notları (2026-11-30) — Güncellendi

### PR #80 sonrası araştırma (yüz/cilt gerçekçiliği odaklı)

HuggingFace üzerinde Wan 2.1/2.2 uyumlu yüz/cilt spesifik LoRA araştırması yapıldı (7 repo, 3 arama sorgusu):

**Bulunan ama doğrulanamayan adaylar:**

| Model | Repo | Boyut | Durum |
|---|---|---|---|
| `Stand-In_wan2.1_T2V_14B_ver1.0_bf16.safetensors` | `DeepBeepMeep/Wan2.1` | 629 MB | Açıklama yok; kimlik tutarlılığı amaçlı olabilir |
| `FantasyPortrait/Wan2_1_FantasyPortrait_fp16.safetensors` | `Kijai/WanVideo_comfy` | Bilinmiyor | LoRA mı modül mü belirsiz |
| `Phantom_Wan_14B_FusionX_LoRA.safetensors` | `vrgamedevgirl84/Wan14BT2VFusioniX` | 317 MB | Hareket odaklı; face-specific değil |

CivitAI'ya erişim sağlanamadı (403). Topluluk LoRA'larının büyük bölümü orada bulunuyor; manuel araştırma gerekiyor.

**Sonuç:** `detay`, `realism`, `fusionx` presetleri HuggingFace'deki en belgelenmiş ve test edilmiş Wan kalite LoRA'ları olmaya devam ediyor. Yüz spesifik açık kaynak LoRA ekosistemi Wan için henüz gelişmemiş; alternatif yaklaşım CodeFormer post-processing (`yuzrestore` komutu).

---

### Orijinal araştırma notları

Araştırılan kaynaklar:
- HuggingFace: `DeepBeepMeep/Wan2.1`, `vrgamedevgirl84/Wan14BT2VFusioniX`, `lightx2v/Wan2.1-Distill-Loras`, `Kijai/WanVideo_comfy`
- Civitai Wan ekosistemi (erişilemiyor)
- WanGP projesinin LORAS.md kılavuzu (404, URL değişmiş)

Neden CausVid tabanlı LoRA'lar kalite artırıcı olarak dahil edildi:  
CausVid birincil olarak hız distillation LoRA'sı olsa da FusionX ve RealismBoost, ek reward-tuning ve style bileşenleriyle birleştirilerek kalite artırımı sağlıyor. Hız artışı da bonus.

Neden Wan 2.2 LoRA'ları yok:  
Wan 2.2 MoE mimarisinde kalite artırıcı topluluk LoRA'ları henüz olgunlaşmamış durumda; hız LoRA'ları mevcut ama kalite odaklılar yok.
