# Proje Bilgi Defteri — Ücretsiz AI Video Altyapısı

**Son güncelleme:** 30 Kasım 2026 (PR #66–73 öğrenilenler eklendi)  
**Kapsam:** Geliştirme sürecinde karşılaşılan hatalar, çözümleri ve kalıcı öğrenilenler.

---

## 1. Yeniden Başlatma Döngüsü (Restart Loop)

**Hata:** Pod açılınca `on_start.sh` sonunda `exec sleep infinity` satırına hiç ulaşılmıyor; RunPod konteyneri tekrar tekrar yeniden başlatıyor.

**Sebep:** `on_start.sh` `set -e` ile çalışıyor. İçinde çağrılan `sunucu_baslat.sh`, sunucu 300 saniye içinde `/health` yanıtı vermezse `exit 1` dönüyor. Wan 14B modelinin yüklenmesi 5 dakikayı aşabileceğinden, `exit 1` → `set -e` → konteyner ölüyor → RunPod yeniden başlatıyor döngüsü oluşuyor.

**Çözüm (PR #51, `8fd9eff`):**
```bash
# YANLIŞ — set -e konteyneri öldürür
bash sunucu_baslat.sh

# DOĞRU — hata loglanır, konteyner canlı kalır
bash sunucu_baslat.sh || echo "[UYARI] sunucu_baslat.sh başarısız, devam ediliyor"
exec sleep infinity
```

**Kural:** `set -e` olan bir başlatıcıda, `exit 1` dönebilen her alt betik `|| echo` ile sarılmalı.

---

## 2. SeedVR2'nin ESRGAN'a Sessizce Düşmesi

**Hata:** `/upscale` endpointi SeedVR2 istendiğinde de her seferinde Real-ESRGAN kullanıyordu. Log'a bakılmadıkça fark edilmiyordu.

**Sebep:** `server.py` içindeki `hd60.py` çağrısı yanlış CLI argümanları kullanıyordu:
```bash
# YANLIŞ — argüman adı tutarsız
python hd60.py --upscale seedvr2 ...

# DOĞRU — hd60.py'nin beklediği argüman
python hd60.py --upscaler seedvr2 ...
```
SeedVR2 kurulu değilse veya argüman hatalıysa `hd60.py` uyarı basıp ESRGAN'a düşüyor; bu davranış tasarım gereği ama hata mesajı loglanmıyordu.

**Çözüm (PR #51):** Argüman adı düzeltildi; `UPSCALER=` satırı log'a eklendi, böylece hangi büyütücünün gerçekten çalıştığı görünür.

**Kural:** Bir CLI iki yerden çağrılıyorsa (hem `hd60.py` içinden hem `server.py`'den) argüman adları ve sıraları birebir aynı olmalı. Yardımcı fonksiyona al veya tek yerden çağır.

---

## 3. Yanlış Python Ortamı (venv Hatası)

**Hata:** `/tts` endpointi her istekte başarısız oluyordu. Coğu zaman `ModuleNotFoundError` veya sessiz çıkış.

**Sebep:** Chatterbox yalnızca `/workspace/envs/tts` venv'inde kurulu. `server.py` ise `sys.executable` (sunucunun kendi Python'u) ile `tts.py`'yi çalıştırıyordu.

```python
# YANLIŞ
subprocess.run([sys.executable, "tts.py", ...])

# DOĞRU
subprocess.run(["/workspace/envs/tts/bin/python", "tts.py", ...])
```

**Çözüm (PR #51):** Her venv'e özgü araç kendi venv Python'uyla çağrılıyor.

**Kural:** Ayrı venv'e (tts, latentsync, seedvr2) kurulan araçlar `sys.executable` ile çalışmaz; venv Python yolunu açıkça belirt.

---

## 4. 524 Hatası (CloudFlare / RunPod Proxy Zaman Aşımı)

**Hata:** Web arayüzünden veya doğrudan HTTP'den istek gönderilince tarayıcı/istemci 524 hatası alıyor.

**Sebep:** CloudFlare'in varsayılan proxy zaman aşımı 100 saniyedir. Wan 14B üretimi (720p, 50 adım) birkaç dakika sürebilir; proxy bu süre zarfında bağlantıyı kesiyor.

**Geçici çözümler:**
1. RunPod'un doğrudan pod URL'sini kullan (CloudFlare yok → zaman aşımı yok).
2. İstekleri async yap: `/generate` hemen bir `task_id` dönsün, istemci `/status/<id>` ile sorgulasın.
3. Wan adım sayısını azalt (`--steps 20`) veya önce 480p üret, sonra büyüt.

**Kalıcı çözüm:** Async job sistemi PR #52 (`d341f62`) ile main'e girdi: `/jobs/generate` hemen bir `job_id` döner, istemci `GET /status/{job_id}` ile sorgular. Yeni üretim isteklerinde bu endpointi kullan.

---

## 5. LatentSync Segfault

**Hata:** `latentsync` işlemi başlar, kısa süre sonra sessizce çöküyor (segfault, exit code 139). Log'da Python traceback yok.

**Doğrulanmış neden:**
- `/workspace/envs/latentsync` venv'i eksikse veya bozuksa sessiz segfault üretilir.

**Doğrulanmamış hipotezler** (repo'da kanıtı yok; araştırılacak):
- LatentSync 1.6, `ffmpeg` Python bağlantısının belirli sürümleriyle çakışıyor olabilir.
- Kaynak video çözünürlüğü 512 × 512'nin altındaysa sınır dışı bellek erişimi olabilir.

**Çözümler:**
1. Venv'i yeniden oluştur: `bash latentsync_kurulum.sh`
2. Kaynak video ≥ 512 × 512 olduğunu doğrula.
3. `ffmpeg` çıktısını LatentSync'e pipe etmek yerine önce diske yaz, sonra ver.
4. `inference_steps 20–50`, `guidance_scale 1–3` aralığında tut; bunun dışına çıkılırsa model davranışı tanımsız.

**QC notu:** LatentSync çıktısı 540 × 960'a düşüyor (eğitim çözünürlüğü 512). Çıktıyı doğrudan kullanma; 720p kaynakla başla ve çıkışı en az 720p'ye ölçekle.

---

## 6. Rebase / Force-Push Sorunları

**Hata:** `git push --force` sonrası PR'da beklenmeyen kayıp veya çakışma; CI yeşil iken main'e merge sonrası bozuk kod.

**Karşılaşılan durumlar:**
- Birden fazla dal aynı dosyayı (`server.py`, `sunucu_baslat.sh`) bağımsız olarak düzenledi; biri eski tabandan yazılmış olduğu için rebase veya merge sırasında çakışma çıktı.  
  **Not:** `RUNPOD_DIR=/workspace/video/runpod` pod'da doğrulanmış doğru yoldur; `server.py` ve `sunucu_baslat.sh` bu yolu kullanır.
- PR #45, #43'ün güvenlik yamalarını (`_pending_gpu_requests`, `safe_name`, `MAX_UPLOAD_BYTES`, `_in_thread`) farkında olmadan geri aldı; çünkü eski `server.py` üzerine yazılmıştı.

**Çözümler:**
1. Büyük `server.py` PR'larında önce `git diff origin/main pr/N` ile #43 güvenlik imzalarını say. Sıfırsa PR eski tabandan yazılmış demektir.
2. Uzun süre açık kalan dallara `git fetch && git rebase origin/main` yap, çakışmaları çöz ve tekrar push et.
3. Force-push yalnızca kendi dalına; paylaşılan `main`'e asla.
4. Yeni betik eklenince `runpod_setup.sh` indirme listesine de eklendiğini kontrol et (ör: `latentsync_kurulum.sh`, `qc_kapisi.py`). Eksikse pod'da "dosya bulunamadı" hatası sessiz geçilir.

---

## 7. 60 fps Takılma (Pipeline Ayarı)

**Hata:** `hd60.py` çıktısı 60 fps'te her 15 karede bir görünür "tık" üretiyor.

**Sebep:** RIFE ile 16 fps → 64 fps yapılıyor, sonra `fps=60` filtresi her 16 karede birini atlıyor (integer oranın tam gelmemesi). Hareket vektörleri bu atlamayı telafi etmiyor → titreme.

**Çözüm:**
```bash
# YANLIŞ — sabit fps filtresi atlamaya yol açar
ffmpeg -i rife64.mp4 -vf fps=60 out.mp4

# DOĞRU — hedef fps'e göre RIFE zaman adımı hesapla
# RIFE 4.x keyfi timestep destekler; t = k * (src_fps / dst_fps)
```
veya doğrudan 60 fps üret ve `fps=` filtresinden kaç.

---

## 8. Ara Dosyaların Kayıplı Codec ile Yazılması

**Hata:** Final video beklenenden yumuşak; iki kez sıkıştırma artefaktı.

**Sebep:** `hd60.py` ve `rife_interp.py` ara klipleri `mp4v` (eski MPEG-4) ile yazıyor, sonra bu ara klip tekrar `x264` ile kodlanıyor. Her adımda kalite ve keskinlik kayboluyor.

**Çözüm:**
```bash
# YANLIŞ — iki kez kayıplı
ffmpeg ... -c:v mp4v ara.mp4
ffmpeg -i ara.mp4 ... -c:v libx264 -crf 18 son.mp4

# DOĞRU — ara dosya kayıpsız, yalnız son çıktı sıkıştırılmış
ffmpeg ... -c:v ffv1 ara.mkv          # veya -crf 0 ile x264
ffmpeg -i ara.mkv ... -c:v libx264 -crf 18 son.mp4
```

---

## 9. Test / CI Öğrenilenler

| # | Öğrenilen |
|---|---|
| 10 | xfail listesi, düzeltme merge edilince hemen boşaltılmalı; yoksa testin hatanın geri gelişini gizler. Mutasyon testi bunu yakalar: hatayı geri ekle → FAIL bekle. |
| 11 | `set -e` olan başlatıcıda `exit 1` dönebilen alt betik `\|\| echo` ile sarılmalı. |
| 12 | Doğrulama / 503 kontrolleri dosya yazmadan ÖNCE yapılmalı (lipsync girdi sızıntısı). |
| 13 | Sunucu bir başlığı URL-encode'larsa (ör: `X-Enhanced-Prompt`) istemci tarafında `decodeURIComponent` eklenmeli. |
| 14 | CI'nın yakalayamadığı hata türleri: yanlış CLI argümanı, yanlış Python ortamı, GPU kilidi sırası, dosya sızıntısı, `set -e` akışı. |

---

## 10. Genel Mimari Kurallar

1. **GPU kilidi dışında yalnızca GPU kullanmayan işler:** `ffmpeg` concat, ses gömme, dosya kopyalama. ESRGAN, RIFE, TTS, LatentSync GPU kullanır — bunlar kilitli bölgede olmalı.
2. **`local_files_only=True` yalnızca model önbellekte kesinse kullanılır.** Yedek model (14B) boş volume'da olmayabilir.
3. **ffmpeg `-shortest`** ses gömme sırasında videoyu kısaltır. Ses video'dan kısaysa `apad` filtresini kullan.
4. **OUTPUT_DIR=/root/outputs** konteyner diskinde; uzun oturumlarda dolabilir. Periyodik temizlik veya ağ diskine taşıma gerekir.
5. **Kullanıcı girdisi işlem süresini uzatabiliyorsa** (TTS metni uzun), süre sınırını uzatılmış değere de uygula.

---

## 11. Wan 2.2 — Yanlış HuggingFace Model Kimlikleri

**Hata (PR #66):** `generate.py`'ye Wan 2.2 modelleri eklenirken tahminî HF ID'leri kullanıldı:
- `Wan2.2-T2V-14B-Diffusers` (yanlış) → gerçekte `Wan2.2-T2V-A14B-Diffusers` (MoE mimarisi)
- `Wan2.2-T2V-5B-Diffusers` (yanlış) → gerçekte `Wan2.2-TI2V-5B-Diffusers` (image-to-video)

**Sonuç:** `from_pretrained` çağrısı 404 ile başarısız oluyordu; hata sessizce düşüyordu.

**Çözüm (PR #69):** Doğru ID'ler `Wan-AI/Wan2.2-T2V-A14B-Diffusers` ve `Wan-AI/Wan2.2-TI2V-5B-Diffusers` olarak güncellendi.

**Kural:** Model kimliği ekleyen her PR'da `huggingface.co/<org>/<model>` sayfasını aç ve tam repo adını kopyala; tahmin etme.

---

## 12. LoRA — Keyfi Yol ve Pickle Güvenlik Açığı

**Hata (PR #67 ilk sürüm):** `lora_path` kullanıcıdan geliyordu ve yalnızca uzantı kontrolü vardı. `.pt` / `.bin` dosyaları pickle ile yükleniyor; bu dosyalarda rastgele Python kodu çalıştırılabilir.

**Ek risk:** `/workspace` dışına `../` ile yol aşımı mümkündü; hata durumunda adaptör modelde kalıyordu (sonraki istekleri bozuyor).

**Çözüm (PR #69):**
- `lora_path` yalnızca `/workspace/loras/` dizini altında dosyalara kısıtlandı.
- Yalnızca `.safetensors` uzantısına izin verildi (pickle yok).
- `basename` ile yol aşımı engellendi.
- Yükleme hatasında `pipe.unload_lora_weights()` çağrısı eklendi.

**Kural:** Kullanıcı kontrolündeki dosya yollarını doğrudan `load_lora_weights` gibi fonksiyonlara geçirme. İzin verilen dizini `os.path.commonpath` ile doğrula; yalnızca `.safetensors` kabul et.

---

## 13. server.py Modülerleştirme — Başlatma Betiği Güncellenmeli

**Hata (PR #68 ilk sürüm):** `server.py` tek dosyadan 7 modüle bölündü ama `sunucu_baslat.sh` / `runpod_setup.sh` yalnızca `server.py`'yi indiriyordu. Yeni modüller (`config.py`, `state.py`, `model_loader.py`, `workers.py`, `endpoints.py`, `qc_module.py`, `server_main.py`) pod'da yoktu → `ImportError`.

**Çözüm:** `sunucu_baslat.sh` tüm modül dosyalarını liste olarak indiriyor; giriş noktası `server.py` yerine `server_main.py` oldu.

**Kural:** `server.py` veya başka bir modülü parçalayan her PR'da başlatma/indirme betiklerinin listesini de güncelle. PR açıklamasında "başlatma betiği güncellendi mi?" kontrol maddesi olsun.

---

## 14. QC Hataları — Audio Clipping ve Lipsync Süre Uyuşmazlığı

**Hata 1 — audio_clipping (PR #70):** Duygulu TTS sesleri (+12 dB güçlendirme) ses dosyasını kırpıyordu. `apad` ile uzatılan ses sonraki QC kontrolünde `true_peak > -1.0 dBTP` eşiğini aşıyordu.

**Çözüm:** `apad` öncesine `loudnorm=I=-16:TP=-1.5:LRA=11` eklendi.

**Hata 2 — duration_mismatch (PR #70):** LatentSync'e 1080p → 60fps giriş verildiğinde çıktı süresi kaynakla uyuşmuyordu. LatentSync doğal hızı 25fps; 60fps giriş kare düşürmeyle işleniyor ve süre kayıpları oluşuyor.

**Çözüm:** `lipsync.sh`'e 1080p ön ölçekleme adımında `-r 25` eklendi.

**Kural:** LatentSync'e her zaman 25fps kaynak ver. Lipsync + yüksek fps kombinasyonunda süre uyuşmazlığını bekle; `apad` ile uzatılan TTS çıktıları `loudnorm` ile normalleştirilmeli.

---

## 15. Model Yükleme Hızlandırma

### 15a. Arka Plan Yükleme (PR #72)

**Sorun:** `load_model()` bloklayıcı şekilde çalışıyordu; FastAPI hiç HTTP isteği kabul edemiyordu ta ki model tamamen yüklenene kadar (~5 dk). Pod açılışında kullanıcı 5 dakika "erişilemiyor" görüyordu.

**Çözüm:** `load_model()` ayrı bir `threading.Thread` içinde başlatıldı. FastAPI sunucusu hemen ayağa kalkıyor; model yüklenene kadar `/health` `{"status":"loading"}` döner, sonra `{"status":"ready"}`.

**Kural:** Uzun süren model yüklemelerini daima arka plan thread'inde yap; sunucu `loading` durumunu `/health` ile bildirsin.

### 15b. `device_map="balanced"` ile Doğrudan VRAM Yükleme (PR #73)

**Sorun:** `WanPipeline.from_pretrained()` modeli önce CPU RAM'e yükliyor, sonra `pipe.to("cuda")` ile VRAM'e kopyalıyordu. Bu ekstra ~1–1.5 dk ekliyordu.

**Çözüm:**
```python
# YANLIŞ — CPU→GPU kopyalama adımı
pipe = WanPipeline.from_pretrained(model_id)
pipe.to("cuda")

# DOĞRU — Accelerate safetensors'ı doğrudan VRAM'e yazar
pipe = WanPipeline.from_pretrained(model_id, device_map="balanced")
```

**Not:** `device_map="balanced"` yalnızca `accelerate` kuruluysa ve model `safetensors` formatındaysa çalışır. Başka format varsa sessizce CPU yüklemeye düşebilir; `pipe.hf_device_map` kontrol et.

---

## 16. Seedance Kalitesine Yaklaşma — Araştırma Bulguları (Kasım 2026)

### 16a. Yeni Kalite LoRA'ları (PR #XX)

Wan2.2 T2V modelleri için iki yeni community LoRA presetı eklendi:

| Preset | Repo | Model | Trigger | Scale |
|---|---|---|---|---|
| `polyhedron` | `SlimTwenty/noplasticwan` | Wan2.2 (high noise) | `perfect skin perfect hands perfect eyes detailed skin skin imperfections` | 0.8 |
| `instareal` | `Instara/instareal-wan-2.2` | Wan2.2 (çift uzman hi+lo) | `Instareal` | 0.9 |

**Kullanım:**
```bash
# Wan2.2 ile cilt/el/göz gerçekçiliği
python generate.py --model wan22 --kalite-lora polyhedron \
  --prompt "perfect skin perfect hands perfect eyes, a woman walks in a park..." --yavas

# Wan2.2 ile genel gerçekçilik artırma
python generate.py --model wan22 --kalite-lora instareal \
  --prompt "Instareal, cinematic portrait of a man..." --yavas
```

**Önemli notlar:**
- `polyhedron`: Yalnızca yüksek gürültü uzmanına uygulanır (low noise dosyası henüz yok). Trigger kelimeleri prompt'a eklenmezse etki azalır.
- `instareal`: Çift uzman LoRA (hi + lo). PR'da yeni `fetch_quality_lora` çift-dosya mantığı eklendi; `load_into_transformer_2=True` ile düşük gürültü uzmanına da uygulanır.
- Her iki LoRA yalnızca `wan22` / `wan22-14b` modeliyle uyumludur; Wan2.1 (wan14b) ile uyumsuz.
- `polyhedron`'un lisansı belirsiz (CivitAI #1947995); ticari kullanımda araştır.

### 16b. Değişken CFG Zamanlaması (--degisken-cfg)

**Topluluk testi kaynağı:** Banodoco knowledge base (nathanshipley.github.io), I2V testleri.

**Yöntem:** İlk yarı adımlar yüksek CFG (prompt uyumu, hareket kompozisyonu) → ikinci yarı 1.0 (doğal hareket, aşırı renk doyumu önleme).

```bash
# 50 adım, ilk 25 adım CFG 5 → son 25 adım CFG 1
python generate.py --prompt "..." --yavas --degisken-cfg
```

**Ne zaman kullan:**
- Hareket kaotik/titreşimli görünüyorsa
- Renkler aşırı doygun veya "yakık" görünüyorsa
- Hızlı mod (4 adım) ile çalışmaz — `--yavas` gerekir

**Kural:** `--degisken-cfg` ile `--guidance` birleştirilebilir; `--guidance 6` → ilk yarı 6, ikinci yarı 1.

### 16c. Hareket Kalitesi için Prompt Mühendisliği

VEED Wan2.5 / Wan2.2 rehberleri ve Picsart Wan2.7 rehberinden derlenen en etkili teknikler:

1. **Hareket fiilleri somut olsun:** "walks slowly" ✓ | "is realistic" ✗
2. **Kamera talimatı en öne alın:** "The camera slowly pushes in. A woman..." ✓
3. **Tekil hareket kuralı:** 5 saniyede tek ana hareket. "walks, then sits, then waves" → bozulma.
4. **Hız belirtin:** "slowly", "smoothly", "in slow motion" hareket stabilitesini artırır.
5. **Fiziksel detay yaz:** "hair strands sway gently in the wind" > "dynamic hair"
6. **Guidance 4.5–5 arası:** 5-6 arası prompt'a sadık ama renkler "yakabilir"; 4-4.5 arası daha doğal hareket verir.
7. **Yüz/el için çözüm:** "medium shot" (yakın plandan kaçın), "hands at sides" veya elleri kadraj dışına alın.

### 16d. İnsansılık için Önerilen Çalışma Düzeni

Seedance'ın en güçlü yönü yüz/cilt/el gerçekçiliği. Açık kaynak yaklaşım:

1. **Temel:** `--model wan22 --yavas --steps 50 --kalite-lora polyhedron` + trigger kelimeleri prompt'ta
2. **Gelişmiş:** Aynı + `--degisken-cfg` (doğal hareket için)
3. **En yüksek:** `--maks` + `--kalite-lora instareal` + SeedVR2 upscale (mevcut pipeline)
4. **A/B test önerisi:** Aynı prompt+seed ile 3 varyant üret:
   - Sadece `--yavas` (baseline)
   - `--yavas --kalite-lora polyhedron`
   - `--yavas --kalite-lora instareal`

**Bilinen sınır:** Wan2.1 (wan14b) ile Seedance yüz kalitesi farkı kapanmıyor. Wan2.2 + Polyhedron/Instareal yaklaşımı daha umut verici ama test verisi henüz yok.

---

## 17. Seedance Yakınlaşma — 2. Tur Araştırma Bulguları (Aralık 2026)

### 17a. Yeni Wan2.2 LoRA: Vintage Cinematic Redmond

**Kaynak:** `artificialguybr/Vintage-Cinematic-Redmond-Wan22` (HuggingFace, Apache-2.0)

**Dosya:** `Vintage-Cinematic-Redmond-WAN22.safetensors` (~100 MB, tek dosya, safetensors)

**Kullanım:**
```bash
python generate.py --model wan22 --prompt "Vintage Cinematic Color, a woman walks down a rain-soaked street" \
  --kalite-lora vintage_sinematik --kalite-scale 0.85 --yavas
```

**Ne yapar:** Film lut benzeri renk gradyanları, sinematik tungsten/analogue renk doyumu, 70-90'lar film estetiği. Seedance'ın soğuk-sıcak renk karşıtlığını taklit etmek için güçlü bir başlangıç noktası.

**Triggerları:** `Vintage Cinematic Color` prompt'ta olmak zorunda. Scale 0.7–1.0 arası dene; 0.85 genellikle iyi.

---

### 17b. MoE Sınır Oranı (--sinir-orani)

**Parametresi:** `--sinir-orani 0.875` (varsayılan T2V), `--sinir-orani 0.9` (varsayılan I2V)

**Teknik altyapı:** Wan2.2 A14B MoE mimarisinde `boundary_ratio` parametresi, denoising adımlarını iki uzmana böler:
- `0..boundary_ratio` adımları → `transformer` (yüksek gürültü uzmanı): kompozisyon, genel şekil
- `boundary_ratio..1.0` adımları → `transformer_2` (düşük gürültü uzmanı): detay, doku, gerçekçilik

**Ne zaman değiştirirsin:**
- `0.95`: Daha fazla adım düşük gürültü uzmanına → artırılmış detay/gerçekçilik, daha yavaş sonuç
- `0.80`: Daha fazla adım yüksek gürültü uzmanına → güçlü kompozisyon, daha az ince detay
- `0.875` (varsayılan): Resmi T2V optimumu — genellikle iyi başlangıç noktası

**Kullanım:**
```bash
python generate.py --model wan22 --sinir-orani 0.95 --yavas --prompt "..."
```

**Kombinasyon:** `--sinir-orani 0.95 --degisken-cfg` → low-noise uzmanı hem daha fazla adım alır hem de CFG=1.0 ile çalışır → maksimum doğal hareket + detay dengesi.

---

### 17c. Araştırma Bulgusu: wangkanai FP8 LoRAs

**Kaynak:** `wangkanai/wan22-fp8-t2v-loras` — realism boost + face naturalizer

**Durum:** FP8 format. Bizim pipeline'ımız FP16/BF16 kullanıyor. FP8 LoRA direkt yüklenemez; önce BF16'ya dönüştürmek gerekir. Şu an **eklenmedi** — gerekli dönüşüm scripti olmadan eklemek hatalı sonuç verebilir.

**Gelecek adım (isteğe bağlı):** `runpod/bf16_donustur.py` tarzı bir `fp8_to_bf16_lora.py` scripti yazılırsa bu LoRA kullanılabilir.

---

### 17d. Araştırma Bulgusu: Kinestasis / Banostasis Concept LoRA

**Kaynak:** CivitAI #1926758 — trigger `"banostasis concept"`, ~292 MB safetensors, Apache 2.0

**Ne yapar:** Stationary shot ve kinetik absürd sahneler için optimize. Ani kamera hareketi ya da parazit olmadan nesne hareketi.

**Durum:** Şu an eklenmedi — ana karakterlerin tutarlı hareket kalitesine odaklanıyoruz; bu özel bir niş kullanım. İleride `--kalite-lora kinestasis` olarak eklenebilir.

---

## Referanslar

Proje paylaşım klasöründeki belgeler (repoda değil, proje hafızasında):
- QC Raporu: `video/qc/QC_RAPORU.md` (proje dosyaları)
- Ölçüm kodu: `video/qc/qc_olcum.py` (proje dosyaları)
- Sonraki GPU oturumu planı: `video/runpod/SONRAKI_OTURUM.md` (proje dosyaları)
- Hata ayıklayıcı 2 raporu: `hata_ayiklayici_2/RAPOR.md` (proje dosyaları)

Repodaki belgeler:
- SeedVR2 karar notu: `video/runpod/SEEDVR2.md`
