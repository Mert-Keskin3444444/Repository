# KALICI OPERASYON ANAYASASI • PROTOKOL V4.0 — EVRENSELYÖNETMENBEYNİ

**REYMANTIS V4.0 — Evrensel Yönetmen Beyni: Dil-Bağımsız Prompt İşleme, Hız Optimizasyonu ve Otonom Öz-Denetim**

| Alan         | Değer |
|---|---|
| **Statü**    | Kalıcı Bağlayıcı — V3.1'in yerini alır |
| **Yürürlük** | 2026-12-07 |
| **Kapsam**   | Her video üretimi, QC işlemi ve kod değişikliği |
| **Süre Hedefi** | 4K/24fps/5sn → **180–240s** (diffusion ≤150s + upscale <60s) |
| **GPU**      | NVIDIA A40 (48 GB VRAM) |
| **Dış AI API** | Sıfır |

---

## V4.0'ın V3.1'e Eklediği Üç Temel Güncelleme

### GÜNCELLEME-01 — Evrensel Dil Tespiti (ASCII Türkçe Sorunu Kalıcı Çözüldü)

**Sorun (ERR-ASCII-01, P0 Kritik):** `_ingilizce_mi()` fonksiyonu yalnızca `ç/ğ/ı/ö/ş/ü` harflerini kontrol ediyordu. ASCII yazımlı Türkçe (`kosarken`, `yuzuyor`, `dans ediyor`) İngilizce sayılıyordu → `_TURKCE_ANAHTARLAR` SFX sözlüğü atlanıyordu → `sfx=[]` → sessiz video.

**V4.0 Kuralı:** `mert_engine/prompt/parser.py` içinde `_ascii_turkce_mi_parser()` kalıcı olarak mevcuttur. `_ingilizce_mi()` artık hem özel harfleri hem ASCII Türkçe morfolojisini (zarf ekleri `-arken/-irken`, sıklık eki `-iyor`, işlev sözcükleri `ve/ile/bir/icin/sonra`) kontrol eder. ASCII yazımlı Türkçe hiçbir zaman İngilizce sayılamaz.

**Regresyon testi:** `tests/test_ascii_turkce.py` — 34 test, CI'da her PR'da çalışır.

### GÜNCELLEME-02 — 4K Hız Optimizasyonu (Pre-RIFE Mimarisi)

**Sorun (ERR-FOX-05 kapsamı):** `hd60.py` RIFE interpolasyonunu ESRGAN'dan *sonra* 4K çözünürlükte çalıştırıyordu. Kare başına RIFE maliyeti 4K'da ~3-5s × 40 ek kare = 120-200s bottleneck.

**V4.0 Kuralı:** ESRGAN + 4K yolunda pipeline şu sıraya döndü:

```
Eski: ESRGAN(480p→4K) → RIFE(4K, yavaş) → ~200–400s
Yeni: RIFE(480p, hızlı) → ESRGAN(480p→4K) → ffmpeg mux → <60s
```

SeedVR2 ve 1080p yolları değişmedi. `_pre_rife` bayrağı otomatik olarak `a.yukseltici=="esrgan" and a.hedef=="4k"` koşulunda etkinleşir.

### GÜNCELLEME-03 — Zorunlu Hız Profiling Logu

**V4.0 Kuralı:** Her job tamamlandığında `server_main.py` şu satırı loglar:

```
[job:xxxxxxxx] TIMING load=Xs | diff=Xs | upscale=Xs | sfx_mux=Xs | qc=Xs | retry=N | toplam=Xs
```

Bu log olmadan herhangi bir "hız hedefine ulaşıldı" iddiası GEÇERSİZDİR (V3.1 İddia ≠ Kanıt ilkesi).

### GÜNCELLEME-04 — SageAttention2 Varsayılan

`sunucu_baslat.sh` artık `STUDYO_HIZ=turbo` olarak başlar. SageAttention2 kuruluysa (`hiz_kurulum.sh`) otomatik etkin; kurulu değilse `sage_ac()` sessizce atlanır. Pod başlatıcı herhangi bir konfigürasyon değişikliği gerektirmez.

---

## BÖLÜM 1 — DEĞİŞMEZ ANAYASAL İLKELER (V3.1'DEN AYNEN TAŞINDI)

1. **İDDİA ≠ KANIT:** `ffprobe JSON`, `ffmpeg LUFS raporu`, `CLAP skoru`, `MediaPipe anatomi skoru`, `0.5s kare muayenesi`, `6-aşamalı timing log`, `pytest Exit Code 0` — bunların dışında hiçbir sözel beyan geçerli değildir.

2. **KENDİNİ ÖVME YASAĞI:** Görsel 10/10 olsa bile prompt'taki tek bir temel istek (ses, ikincil fizik, hareket hızı, negatif kısıt, ASCII Türkçe anahtar kelime) eksikse video BAŞARISIZDIR.

3. **TEKİL YAMA YASAĞI:** Her hata Hata Sınıfı seviyesinde çözülür. Tek prompt yaması yasaktır.

4. **SABİT MİMARİ KIRMIZI ÇİZGİLER:**
   - Üretimde sıfır harici ücretli AI API
   - GPU: NVIDIA A40 (48 GB VRAM)
   - Ekip rolleri korunur (Koordinatör, GM, Y1, Y2, H1-H2-H3, Merge Yetkilisi)
   - T2V: `Wan2.1-T2V-14B-Diffusers` modeli

---

## BÖLÜM 2 — EVRENSELYÖNETMENBEYNİ: DİL-BAĞIMSIZ PROMPT İŞLEME

### 2.1 Dil Tespiti Hiyerarşisi

| Öncelik | Koşul | Karar |
|---|---|---|
| 1 | `ç/ğ/ı/ö/ş/ü` içeriyor | Türkçe |
| 2 | ASCII Türkçe morfolojisi (`_ascii_turkce_mi_parser`) | Türkçe |
| 3 | ≥2 İngilizce işlev sözcüğü (`the/a/is/are/of/in/on…`) | İngilizce |
| 4 | Hiçbiri uymadı | Türkçe (güvenli varsayılan) |

### 2.2 SFX Sözlüğü Önceliği

Türkçe olarak tespit edilen prompt için `_TURKCE_ANAHTARLAR` sözlüğü *her zaman* kontrol edilir. Bu sözlükteki anahtar kelimeler ASCII yazımıyla (`dans`, `trambolin`, `kosu`, `atlis`) da eşleşmelidir — gerekirse sözlüğe ASCII eşdeğerleri eklenmelidir.

### 2.3 Negasyon Kilitlenmesi (V3.1'den aynen taşındı)

`olmasın / yok / dışında / hariç` kalıpları:
- Pozitif prompt'tan TEMİZLENİR
- Güçlü şekilde NEGATİF prompt'a işlenir
- **Negatif kısıt pozitif sesi ASLA silemez** (ERR-FOX-01 köküne dayanan kural)

---

## BÖLÜM 3 — 8 AŞAMALI OTONOM ÖZ-DENETİM (V3.1'DEN TAŞINDI, V4.0 EKLERİYLE)

### Aşama 1 — İstem Atomizasyonu (8 KONTRA)

| # | Kod | Kapsam |
|---|---|---|
| 1 | KONTRA-01 | Format: çözünürlük (`2160×3840` / `3840×2160`), oran, FPS, süre |
| 2 | KONTRA-02 | Özne & Kimlik: tür, renk, doku, kimlik tutarlılığı |
| 3 | KONTRA-03 | Anatomi: uzuv sayısı, yüz/ağız/göz/el/pati bütünlüğü |
| 4 | KONTRA-04 | Ana Aksiyon: temel fiil, tempo, kamera hareketi |
| 5 | KONTRA-05 | İkincil Fizik: kar tozu, su sıçraması, kıvılcım, duman |
| 6 | KONTRA-06 | Işık & Renk: günün saati, ışık yönü, hava durumu, clipping |
| 7 | KONTRA-07 | Pozitif Sesler: istenen ses katmanları, zamanlama, −16 LUFS hedefi |
| 8 | KONTRA-08 | Negatif Kısıtlar: yasaklı sesler/görseller; negatif kısıt pozitif sesi SİLEMEZ |
| **V4.0+** | **KONTRA-09** | **Dil & ASCII: ASCII Türkçe → SFX sözlüğü atlanmadı; kodlama doğrulama** |

### Aşama 2 — Makine Kanıtlı Hard-Fail Kapısı

Otomatik RED koşulları:
- `audio_stream_count == 0` ve ses bekleniyorsa → **P0 RED**
- Dosyanın %90+'ı sessiz (< −55 dB) → **P0 RED**
- Yanlış çözünürlük/FPS → **P0 RED**
- Yasaklı ses duyuluyor veya ses-görüntü sapması > 0.35s → **P1 RED**
- **[V4.0]** `sfx=[]` iken ASCII Türkçe SFX anahtar kelimesi prompt'ta var → **P1 RED** (SFX kaçırma tespit edildi)

### Aşama 3 — Kare Kare Vision QC (0.5s)

Video boyunca her 0.5s'de kare çıkarılır (5 sn = 10–11 kare). Her karede:
1. Yüz/ağız/göz anomalisi
2. Uzuv/pati/el bütünlüğü
3. İkincil fizik parçacıkları
4. Ana aksiyon mekaniği
5. Renk/ışık clipping & flicker
6. Kadraj/headroom
7. Zamansal süreklilik (`zincir.py`)

### Aşama 4 — Veto Kuralı

Herhangi bir P0 veya P1 hatası → görsel 9.5/10 olsa bile → **OTOMATİK RED**.

### Aşama 5 — 7 Katmanlı Kök Neden Hesabı

| # | Katman | Kapsam |
|---|---|---|
| 1 | Doğal Dil & Negasyon Parser | `mert_engine/prompt/parser.py` |
| 2 | Sinematik Yönetmen (Y1) | `video/prompt_gelistir.py` |
| 3 | Video Diffusion | `video/runpod/app.py`, `video/wan_yukleyici.py` |
| 4 | Sahne Zincirleme | `video/runpod/zincir.py` |
| 5 | 4K Upscale & Renk | `video/runpod/hd60.py` |
| 6 | Ses & ffmpeg Mux | `video/runpod/sfx_miks.py`, `video/runpod/workers.py` |
| 7 | Otonom QC Kapısı | `video/runpod/qc_kapisi.py` |

### Aşama 6 — FMEA (Önleyici Hata Tahmini)

Her hata için:
1. Hata Ailesi tanımlanır
2. Minimum 5 türev senaryo tahmin edilir
3. Kod seviyesinde kalıcı guardrail yazılır
4. Tahmin edilen 5+ senaryo pytest'e bağlanır

### Aşama 7 — Rol Görev Dağıtımı

| Rol | Sorumluluk |
|---|---|
| **Genel Müdür** | P0→P3 önceliklendirme, rapor konsolidasyonu, re-test yönetimi |
| **Yönetici 1** | Aksiyon fiili koruma, ikincil fizik güçlendirme, kamera/ışık sürekliliği |
| **Yönetici 2** | 0.5s kare tarama, ffprobe+LUFS+CLAP hard-fail kapıları, dürüst rapor |
| **H1** | Parser, dil tespiti, ASCII Türkçe guardrail, regresyon testleri |
| **H2** | Ses mux, SFX sözlüğü, `sfx_miks.py`, `workers.py` |
| **H3** | `hd60.py` hız/kalite, pre-RIFE, timing profiling, SageAttention2 |
| **Merge Yetkilisi** | (1) pytest + yeni regresyon PASS, (2) `test_zero_external_ai.py` PASS, (3) sessiz hata yutan blok sıfır, (4) 4K/24fps/renk kazanımları bozulmamış — 4 kanıt olmadan MERGE YASAK |

### Aşama 8 — Re-Test Gate

Merge sonrası başarısız prompt + min. 2 stres testi ile GPU'da yeniden üretim → Eski vs. Yeni kanıt tablosuyla P0/P1 = 0 kanıtlanmadan ticket kapatılmaz.

---

## BÖLÜM 4 — A40 PERFORMANS PROTOKOLÜ (V4.0 HEDEFLERİ)

| Aşama | V3.1 Hedef | V4.0 Hedef | Nasıl |
|---|---|---|---|
| Diffusion | ≤ 200s | **≤ 150s** | SageAttention2 (`STUDYO_HIZ=turbo`), bf16 tutarlılığı |
| 4K Upscale | < 100s | **< 60s** | Pre-RIFE(480p) → ESRGAN(480p→4K) → ffmpeg mux |
| Ses+Mux | < 30s | **< 30s** | Değişmedi |
| QC | < 20s | **< 20s** | Değişmedi |
| **Toplam** | **180–240s** | **180–240s** | Daha fazla oda diffusion iyileştirmesine |

### Zorunlu Timing Log (6 Kalem)

Her job sonunda şu formatta log **zorunludur**:

```
[job:xxxxxxxx] TIMING load=Xs | diff=Xs | upscale=Xs | sfx_mux=Xs | qc=Xs | retry=N | toplam=Xs
```

Bu log yoksa süre iddiası GEÇERSİZDİR.

### Şeffaf Retry Kuralı

Vision QC reddedip yeniden üretim yapıldıysa: `retry=1 (+290s)` şeklinde açıkça raporlanır. Gizli retry yasaktır.

---

## BÖLÜM 5 — PROAKTİF KARA LİSTE (V3.1'DEN TAŞINDI, V4.0 EKLERIYLE)

| # | Hata Sınıfı | Risk |
|---|---|---|
| 1 | İstisnalı Olumsuzluk Tuzağı | "X dışında" → pozitif ses/görseli silmesi |
| 2 | Sessiz Hata Yutma (Silent Mux) | Ses modeli/ffmpeg hata verince sessiz .mp4 |
| 3 | İkincil Fizik Buharlaşması | Kar tozu, su sıçraması, kıvılcım kaybolması |
| 4 | Aksiyon Fiili Yumuşaması | "koşuyor" → yavaş yürüme veya statik poz |
| 5 | Kısa Süreli Geçiş Artefaktı | 0.5s–1.5s ağız/göz/el morflama |
| 6 | Ses-Görüntü Süre Kayması | Ses video bitiminden önce kesilmesi |
| 7 | Dikey 9:16 Kadraj Kaybı | Yatay kompozisyonun dikeyde özneyi kesmesi |
| 8 | Sahne Zinciri Kırılması | `zincir.py`'de renk/ışık/doku süreksizliği |
| 9 | Negatif Prompt Zehirlenmesi | Agresif negatif prompt film grain'i plastikleştirmesi |
| 10 | VRAM OOM / Süre Şişmesi | Gereksiz offload ile 600s'ye şişme |
| **11** | **ASCII Türkçe SFX Kaçırma** | ASCII yazımlı hareket sözlükleri (`dans`, `kosu`) SFX atlıyor |
| **12** | **Pre-RIFE Atlama** | 4K+ESRGAN yolunda eski RIFE(4K) path'e düşme |

---

## BÖLÜM 6 — STANDART DENETİM RAPORU ŞABLONU (V4.0)

```
VİDEO ÖZ-DENETİM RAPORU — [VİDEO_ID] | [TARİH] [git_sha]
Ham Prompt: "..."
Zenginleştirilmiş Prompt (Görsel + Ses + Negatif): "..."
Dil Tespiti: [Türkçe-özel-harf / ASCII-Türkçe / İngilizce] | ASCII SFX kontrol: [GEÇTİ/ATILDI]

1. Teknik Röntgen:
   Video: codec=... | WxH=... | fps=... | bitrate=... | süre=...
   Ses: audio_streams=N | LUFS=... | sessizlik%=... | Hard-Fail=[GEÇTİ/RED]
   CLAP: Poz=... / Neg=...

2. Süre Dökümü (V4.0 Profiling):
   Load=Xs | Diff=Xs | Upscale=Xs | Ses+Mux=Xs | QC=Xs | Retry=N (+Xs) → TOPLAM=Xs
   Hedef: Diff≤150s | Upscale<60s | TOPLAM=180-240s

3. Prompt-vs-Gerçeklik Matrisi:
   Format / Özne & Anatomi / Ana Aksiyon / İkincil Fizik / Işık & Renk / Pozitif Ses / Negatif Kısıt / ASCII SFX
   → GEÇTİ | KISMİ | KALDI + P0..P3

4. Kare Kare Vision QC (0.5s): 00:00.0 / 00:00.5 / 00:01.0 ... (tüm süre)

5. Kök Neden & FMEA: [HATA_KODU] → Katman [1-7] → [dosya.py:satır] + 5+ senaryo + [test.py]

6. Veto Kararı: Y1 / Y2 / H1-H2-H3 / Merge Yetkilisi → [ONAYLANDI / RED]
```

---

## BÖLÜM 7 — ADIM 6 KANIT TESTİ GEREKSİNİMLERİ

Adım 2–5 tamamlandıktan sonra tek seferlik A40 testi:

1. **Orijinal tilki promptu** (Türkçe özel harfli, dikey 4K): `2160×3840`, gerçek kızıl tilki, kar tozu, rüzgar+kar −16 LUFS, 180–240s
2. **ASCII Türkçe test** (`kutup tilkisi karda kosarken`): kutup tilkisi görünmeli (ayı değil), SFX aktif
3. **Stres testi** (dans/trambolin/ses): `sfx != []` kanıtlanmış, −16 LUFS

Her test için Bölüm 6 şablonuyla tam rapor. Timing log satırı zorunlu. Pod test biter bitmez kapatılır.

---

*REYMANTIS V4.0 Evrensel Yönetmen Beyni | Hazırlayan: GM2 (Claude Sonnet 4.6) | 2026-12-07*  
*Temel: V3.1 Protokolü + Adım 3 (ASCII Türkçe) + Adım 4 (Pre-RIFE hız) + Timing Log + SageAttention2 varsayılan*
