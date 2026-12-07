# REYMANTIS V3.1 — Otonom Öz-Denetim Protokolü

**Statü:** Kalıcı Bağlayıcı  
**Yürürlük:** 2026-12-07  
**Kapsam:** Her video üretimi ve QC işlemi

## Temel İlkeler

### 1. Claim ≠ Proof
Makine kanıtı olmadan hiçbir iddianın geçerliği yoktur:
- ffprobe JSON
- ffmpeg LUFS raporu  
- CLAP skoru
- MediaPipe anatomi skoru
- 0.5s aralıklı kare muayenesi
- pytest (Exit Code 0)

### 2. Tekil Yama Yasağı
Bulunan hata ASLA tek prompt için yamalanamaz. Hata Sınıfı seviyesinde çözülür.

### 3. Veto Kuralı
Herhangi bir P0 veya P1 hatası varsa görsel 9.5/10 olsa bile → OTOMATİK RED.

### 4. Sıfır Harici Ücretli AI
Üretim sistemi ASLA Claude/OpenAI/Gemini veya başka ücretli LLM API'ye bağlı olmayacak.

## 8 Aşamalı Öz-Denetim Döngüsü

### Aşama 1: İstem Atomizasyonu (8 KONTRA)
- KONTRA-01: Format (çözünürlük/FPS/süre)
- KONTRA-02: Özne & Kimlik
- KONTRA-03: Anatomi bütünlüğü
- KONTRA-04: Ana aksiyon
- KONTRA-05: İkincil fizik
- KONTRA-06: Işık & Renk
- KONTRA-07: Pozitif sesler
- KONTRA-08: Negatif kısıtlar (negatif kısıt pozitif sesi SİLEMEZ)

### Aşama 2: Hard-Fail Kapısı
Otomatik RED koşulları:
- audio_stream_count == 0 ve ses bekleniyorsa
- Sessizlik %90+ (< -55 dB)
- Yanlış çözünürlük/FPS
- Ses-görüntü uyumsuzluğu > 0.35s

### Aşama 3: 0.5s Kare Vision QC
- Video boyunca her 0.5s'de kare çıkarılır (5sn = 10-11 kare)
- Her karede: (1) Yüz/ağız/göz anomalisi, (2) Uzuv/pati bütünlüğü, (3) İkincil fizik, (4) Aksiyon, (5) Renk/ışık clipping, (6) Kadraj, (7) Zamansal süreklilik

### Aşama 4: Veto Skorlaması
P0 veya P1 hata → görsel skor ne olursa olsun RED.

### Aşama 5: 7 Katmanlı Kök Neden
Hata → (1) Parser, (2) Sinematik Yönetmen, (3) Diffusion, (4) Zincir, (5) Upscale, (6) Ses/Mux, (7) QC

### Aşama 6: FMEA (5+ Gelecek Senaryosu)
Her hata için 5+ türev senaryo tahmin edilip test bağlanır.

### Aşama 7: Rol Görev Dağıtımı
- Genel Müdür: P0→P3 önceliklendirme, rapor konsolidasyonu
- Yönetici 1: Aksiyon/fizik prompt mühendisliği
- Yönetici 2: Vision/Audio QC, 0.5s tarama, dürüst rapor
- H1/H2/H3: Parser, ses/mux, hd60.py, hız

### Aşama 8: Re-Test Gate
Merge sonrası başarısız prompt + 2 stres testi ile GPU'da yeniden üretim → Eski vs. Yeni kanıt tablosu.

## Zorunlu Video Öz-Denetim Raporu Şablonu

```
VİDEO ÖZ-DENETİM RAPORU — [VIDEO_ID] | [TARİH] [git_sha]
Ham Prompt: "..."
Zenginleştirilmiş Prompt: "..."

1. Teknik Röntgen:
   Video: codec=[...] | WxH=[...] | fps=[...] | bitrate=[...] | süre=[...]
   Ses: audio_streams=[N] | LUFS=[...] | sessizlik%=[...] | Hard-Fail=[GEÇTİ/RED]
   CLAP: Poz=[...] / Neg=[...]

2. Süre Dökümü (Profiling):
   Load=[Xs] | Diffusion=[Xs] | 4K Upscale=[Xs] | Ses+Mux=[Xs] | QC=[Xs] | Retry=[N(+Xs)]
   TOPLAM=[Xs] (Hedef: 180-240s)

3. Prompt-vs-Gerçeklik Matrisi:
   Format / Özne & Anatomi / Ana Aksiyon / İkincil Fizik / Işık & Renk / Pozitif Ses / Negatif Kısıt
   → GEÇTİ | KISMİ | KALDI + P0..P3

4. 0.5s Kare Vision QC:
   00:00.0, 00:00.5, 00:01.0, ... (tüm süre)

5. Kök Neden & FMEA:
   [HATA_KODU] → Katman [1-7] → [dosya.py:satır] + Hata Ailesi + 5+ Gelecek Senaryo + testler

6. Yetkililer & Veto Kararı:
   Yönetici 1 / Yönetici 2 / H1-H2-H3 / Merge Yetkilisi → KARAR: [ONAYLANDI / RED]
```

## Proaktif Kara Liste (10 Madde)
1. İstisnalı Olumsuzluk Tuzağı
2. Sessiz Hata Yutma (Silent Mux)
3. İkincil Fizik Buharlaşması
4. Aksiyon Fiili Yumuşaması
5. Kısa Süreli Geçiş Artefaktı (0.5s-1.5s)
6. Ses-Görüntü Süre Kayması
7. Dikey 9:16 Kadraj Kaybı
8. Sahne Zinciri Kırılması
9. Negatif Prompt Zehirlenmesi
10. VRAM OOM / Süre Şişmesi

## Temel Güvenceler
- Gerçek dikey 4K (2160x3840, 9:16), 24fps, 45.5 Mbps
- Altın saat arka ışık, sıfır kırmızı/turuncu patlama
- Film grain dengesi, kürk/bıyık/burundaki kar detayı
- Hata kapatılırken görsel kalite ≥ önceki değer
