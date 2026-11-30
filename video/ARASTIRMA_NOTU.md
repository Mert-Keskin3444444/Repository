# Araştırma Notu — Karakter tutarlılığı, Wan 2.2 vs SeedVR2, model karşılaştırması

**Tarih:** 30 Kasım 2026 · Bu notun yarım kalan hatırlatıcısını kapsamı: (1) karakter tutarlılığı ve uzun video, (2) Wan 2.2 vs SeedVR2, (3) Seedance vs rakipler.

Kaynaklar: web araştırması (Kasım 2026) + repo dokümanları (`SEEDVR2.md`). Fiyat ve Elo rakamları değişkendir; karar öncesi doğrula.

---

## 1. Karakter tutarlılığı ve uzun video üretimi

### Sorun
T2V / I2V modelleri her klibi bağımsız ürettiği için uzun bir anlatımda yüz, kıyafet ve ışık kareden kareye kayar.

### 2026 itibarıyla öne çıkan yaklaşımlar

| Yöntem | Ne yapar | Güçlü yön | Zayıf yön |
|---|---|---|---|
| **Referans-koşullu üretim** | Her klibe aynı karakter görseli(eri) verilerek model bu görüntüye koşullandırılır. | Hızlı, ekstra eğitim gerektirmez | Referans karşılıklı sahne karmaşıklığına göre kayar |
| **Karakter LoRA / DreamBooth** | Belirli bir yüz/kıyafet için ince-ayar yapılmış ağırlık kümesi | Yüksek benzerlik, çok klibi kapsıyor | GPU süresi + per-karakter bakım |
| **IC-LoRA (identity-consistent)** | Kimlik özelliklerini LCM/consistency modele entegre eden hafif adaptör | Neredeyse sıfır ek çıkarım maliyeti | Model başına ayrı adaptor |
| **Tek geçişte çok-shot** | Kling 3.0 / Seedance 2.0'ın kendi sahneleme modları; model birden fazla kesimi tek seferinde üretiyor | Kesimler arası drift en az | Kapalı API, uzunluk sınırlı |
| **Referans + ses köprüsü + örtüşen hareket** | Birden fazla klibi referans görsel, TTS sesi ve kısmen örtüşen hareket eşiğiyle birleştiren pipeline | Ucuz, açık kaynak araçlarla yapılabilir | Manuel kurgu ve koordinasyon |

### Araştırma bulgusu (arXiv 2412.07750)
Birden fazla kameradan aynı sahneyi üreten bir model, kaynak klipten ham sorgu özellikleri enjekte edildiğinde kimliği aktarıyor fakat hareketi kırıyor. "Motion by Queries" makalesi genişletilmiş dikkat + sorgu-özellik akışı kombinasyonuyla zamansal tutarlılığı koruyor.

### Bu proje için öneriler
1. **Kısa vadede:** Her sahnede mevcut `--seed` (varsayılan 42, `generate.py:473`) + `--image` (I2V ilk kare, `generate.py:480`) parametrelerini sabit bir karakter karesiyle kullan. Yeni parametre eklemeye gerek yok.
2. **Orta vadede:** Karakter için tek bir LoRA eğit (Wan 2.1 / Wan 2.7 LoRA fine-tuning); pod'ta ~0.5-1 $ maliyetle yapılabilir.
3. **Uzun vadede:** Kling / Seedance'ın native multi-shot API'si değerlendirilirse drift sıfıra iner; fakat kapalı API maliyeti artar.

---

## 2. Wan 2.2 vs SeedVR2 — upscale / restore karşılaştırması

> Not: Projede zaten `SEEDVR2.md` ayrıntılı bir karar notu içeriyor; bu bölüm Wan 2.2'nin rolünü netleştiriyor.

### Temel fark

| | **SeedVR2** | **Wan 2.2 Detailer** |
|---|---|---|
| **Rol** | Video restorasyon / upscale (480p → 1080p) | Video-to-video yeniden-yorumlama ("detailing") |
| **Upscale mi?** | Evet — x2/x4 fiziksel çözünürlük büyütmesi yapar | Hayır — geleneksel anlamda upscale değil, içeriği yeniden üretir |
| **Kaynak koruması** | Yüksek — yapıyı korumak üzere tasarlanmış | Orta — model yaratıcı değişiklikler ekleyebilir |
| **VRAM (10 sn, 720p → 1080p)** | ~20–30 GB (3B fp16, A40) | ~10–12 GB |
| **Hız (10 sn klip, RTX 5090)** | ~312 sn | Belirtilmedi |
| **Pipeline önerisi** | Önce SeedVR2 ile upscale, ardından Wan 2.2 Detailer ile detay iyileştirme | |

### Bu proje için etki
- `hd60.py` → SeedVR2 upscale zaten planlandı ve `SEEDVR2.md`'de belgelendi (3B fp16, A40 uyumlu).
- Wan 2.2 Detailer eklemek SeedVR2 üstüne bir katman olur. Pratikte ek GPU süresi ve daha fazla VRAM/maliyet demek. Şu an **öncelikli değil**; SeedVR2 A/B testi bitmeden eklemenin anlamı yok.
- Wan 2.2'nin generation (video üretim) modeli hakkında: Wan 2.7 veya Wan 2.2'ye geçiş değerlendirilebilir ama A/B kanıtı olmadan erken.

---

## 3. Seedance vs diğer modeller — genel karşılaştırma (Kasım 2026)

> Aşağıdaki tablo vendor blogları ve Artificial Analysis arena verilerinden derlenmiştir; bağımsız benchmark değildir.

| Model | Güçlü yön | Zayıf yön | Maliyet tahmini | Açık ağırlık? |
|---|---|---|---|---|
| **Seedance 2.0** | Karakter tutarlılığı, fizik, çok-shot sahneleme | Kapalı API, özelleştirme kısıtlı | — | Hayır |
| **Kling 3.0** | Görsel kalite (4K/60fps), uzun video (180 sn), stil zenginliği | Yüksek maliyet (~0.075 $/sn) | Yüksek | Hayır |
| **Sora 2** | Fizik simülasyonu | Kapalı, fiyat belirsiz | Yüksek | Hayır |
| **Veo 3.1** | Ses-entegre üretim, Google ekosistemi | Google'a kilitli | — | Hayır |
| **Wan 2.1 / 2.7** | Açık ağırlıklar, Türkçe/çok dilli prompt, düşük maliyet | Şimdiki benchmark'ta üst sıralarda değil | Düşük (~0.01-0.03 $/sn) | **Evet** |

### Artificial Analysis arena (Haziran 2026 snapshot — karar için kullanma, güncel arena'yı kontrol et)
- Seedance 2.0 720p: ~1,220 Elo (vendor blog kaynaklı, bağımsız doğrulama yok)
- Wan 2.7: I2V ~4. sıra, T2V ~9. sıra (aynı kaynak)
- Üst sıra tartışmalı; Elo rakamlarına değil A/B bench sonuçlarına dayan.

### Bu proje için etki
- **Mevcut seçim (Wan 2.1 turbo) tutarlı.** Zamansal tutarlılık ve prompt uyumu gözlemsel olarak iyi; asıl sorunlar model değil pipeline.
- **Seedance 2.0 veya Kling 3.0 switch'i:** Karakter tutarlılığı kritik olursa ve bütçe izin verirse Kling API üzerinden deneme yapılabilir. Ancak açık ağırlık + mevcut pod altyapısı bırakılacak.
- **Wan 2.7 upgrade:** Wan 2.1 → Wan 2.7 geçişi aynı altyapıda düşük riskle yapılabilir. Elo sıralamalarına değil, aynı kliple yapılacak bench karşılaştırmasına dayan.
- **Sonuç:** Şu anki öncelik açık pipeline sorunlarını tamamlamak; model değiştirme ikinci adım.

---

## Önerilen aksiyon sıralaması

1. **SeedVR2 A/B:** `SEEDVR2.md` planındaki bench oturumu. Budgeted: ≤ 1 $.
2. **Wan 2.7 geçiş değerlendirmesi:** Aynı prompt/seed ile Wan 2.1 vs Wan 2.7 bench. Kod değişikliği minimal.
3. **Karakter LoRA:** Tekrarlayan karakter gereksinimi doğrulanırsa kapsama al; mevcut `--seed` + `--image` ile önce dene.
4. **Wan 2.2 Detailer + SeedVR2 pipeline:** SeedVR2 kalitesi yeterliyse bunu atla; değilse sonraki adım.

---

*Kaynaklar:*
- [Character consistency guide (scenema.ai)](https://scenema.ai/articles/how-to-keep-character-consistency-in-ai-video)
- [Motion by Queries — arXiv 2412.07750](https://arxiv.org/pdf/2412.07750)
- [SeedVR2 vs FlashVSR (seedvr2.net)](https://seedvr2.net/blog/tutorials/seedvr2-flashvsr-upscaling-comparison-2026)
- [ComfyUI upscaling handbook](https://blog.comfy.org/p/upscaling-in-comfyui)
- [Seedance 2.0 vs Kling 3.0 vs Sora 2 vs Veo 3.1 (wavespeed.ai)](https://wavespeed.ai/blog/posts/seedance-2-0-vs-kling-3-0-sora-2-veo-3-1-video-generation-comparison-2026/)
- [AI video models 2026 (aimlapi.com)](https://aimlapi.com/blog/best-ai-video-generators-2026-veo-3-1-kling-sora-2-seedance-more-compared)
- Repo: `video/runpod/SEEDVR2.md`, `video/generate.py`
