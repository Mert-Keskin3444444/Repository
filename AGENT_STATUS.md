# Ücretsiz AI Video Altyapısı — Canlı Ajan Durumu

- **Son Güncelleme (TR):** 12 Aralık 2026, 21:54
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

- **Pod:** `bkimc7u0cpyfka` — `EXITED`
- **Son Test Videosu / Faz:** Bilgi güncellenmedi — koordinatörden talep edilebilir

## En Son Koordinatör Özeti

12 Aralık 2026 yoğun geliştirme fazı: bugün toplam 12+ PR merge edildi. #228 (QC best-of-N + per-scene CLIP fix) az önce merge edildi. Tek bloker #217 (server_main tuple unpack) CI kırmızı + DRAFT. Pod EXITED, iş yükü geldiğinde yeniden başlatılabilir.
