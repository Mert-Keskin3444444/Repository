# Ücretsiz AI Video Altyapısı — Canlı Ajan Durumu

- **Son Güncelleme (TR):** 12 Aralık 2026, 22:05
- **Genel Durum:** Aktif

## Ajan Sayıları (Canlı)

- **Çalışıyor:** 5 (GM, Yönetici 1, Yönetici 2, Hata Ayıklayıcı, PR Merge Yöneticisi)
- **Sizi Bekleyenler:** 1 (#217 CI kırmızı + DRAFT — yazar düzeltmeli)
- **Boşta:** 2 (Denetle PR'ları, Kural Uyum Denetçisi)

## Şu An Çalışan Ajanlar

- `PR Merge Yöneticisi` — Tüm açık PR'lar merge edildi; #217 (DRAFT+dirty) hâlâ bekliyor
- `Hata Ayıklayıcı (H1/H2/Y2)` — Yeni PR'lar hazırlanabilir
- `Genel Müdür` — Koordinasyon ve görev dağıtımı
- `Yönetici 1` — Hız ve darboğaz takibi
- `Yönetici 2` — Karar kalitesi ve risk denetimi

## Onay / İzin Bekleyenler (Sizi Bekleyenler)

- `PR #217` — CI kırmızı (Lint + kontrol başarısız), DRAFT+dirty; yazar (Y1) çakışmayı çözüp CI'ı düzeltmeli

## Son Tamamlanan İşler & PR'lar (Son 5)

- `#228` (MERGED) — feat: QC best-of-N fallback, MAX_RETRY sabiti, per-scene CLIP fix
- `#223` (MERGED) — perf(qc): 4K60'ta kontroller zaman aşımına düşüp sessizce atlanmasın
- `#222` (MERGED) — fix(workers): yedek yollarda zincir geçişinde 3 karelik donma
- `#221` (MERGED) — feat: tüm çözünürlüklerde 60fps, 480×272 kaldırıldı
- `#219` (MERGED) — fix(zincir,server): pipeline metadata + server_main denetimi

## RunPod & Test Çıktı Durumu

- **Pod:** `nsfw56lzsbf8pd` (reymantis-a40, A40, $0.59/hr) — `RUNNING` → **DURDURULSUN** (iş bitti)
- **Son Test Videosu:** `wan_20261212_171245_48189394_4k60_sesli.mp4`
  - Çözünürlük: 3840×2160 (4K), FPS: 60, Süre: 10.034s, Boyut: 87.7 MB
  - Codec: H.264 video + AAC ses
  - Vision QC: 4 deneme (0.185 → 0.199 → 0.191 → 0.171) — eşik geçilemedi, VISION_MAX_DENEME=4 → pipeline otomatik devam etti
  - Lipsync: yüz tespit edilemedi, AAC gömme fallback uygulandı
  - İndirme: `https://nsfw56lzsbf8pd-7860.proxy.runpod.net/video/wan_20261212_171245_48189394_4k60_sesli.mp4`

## En Son Koordinatör Özeti

12 Aralık 2026 yoğun geliştirme fazı: 4K 60fps zincirli test videosu tamamlandı (Y1 tarafından). ffprobe doğrulandı: 3840×2160, 60fps, AAC ses, 87.7MB. Vision QC 4 denemede geçemedi ama pipeline devam etti. Pod nsfw56lzsbf8pd hemen durdurulmalı (GM → Koordinatör). PR görevleri hazır: MAX_RETRY=2 sabit, Best-of-N fallback, per-scene CLIP, startup inductor temizliği.
