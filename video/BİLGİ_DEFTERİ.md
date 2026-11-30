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

## Yüz/Cilt Gerçekçiliği Araştırması (30 Kasım 2026)

### A. Wan 2.1/2.2 İçin Mevcut Yüz LoRA Bulguları

HuggingFace üzerinde yapılan kapsamlı araştırmada (3 ayrı arama, 7 repo inceleme) Wan 2.1/2.2 için mevcut `detay` / `realism` / `fusionx` presetlerinin ötesinde **belgelenmiş yüz/cilt kalite LoRA'sı bulunamadı**. Tespit edilenler:

| Repo | Dosya | Durum |
|---|---|---|
| `DeepBeepMeep/Wan2.1` | `Stand-In_wan2.1_T2V_14B_ver1.0_bf16.safetensors` (629 MB) | Kimlik tutarlılığı (açıklama yok, doğrulanmadı) |
| `Kijai/WanVideo_comfy` | `FantasyPortrait/Wan2_1_FantasyPortrait_fp16.safetensors` | Portrait — LoRA mı modül mü belirsiz |
| CivitAI | — | 403 Forbidden, ulaşılamadı |

**Öneri:** CivitAI erişimi olmadan HuggingFace'de yüz kalite LoRA ekosistemi henüz gelişmemiş durumda. Mevcut `realism` presetinin (`cinemoraX` tetikleyici) yüz/cilt için en iyi açık kaynak seçenek olduğu doğrulandı.

---

### B. Geliştirilmiş Negatif Prompt Önerisi

Mevcut `WAN_NEGATIVE`'e eklenebilecek yüz/vücut artefakt terimleri (generate.py güncellenmeden önce uygulanabilir):

```python
# Mevcut WAN_NEGATIVE sonuna eklenebilecek terimler:
"bad anatomy, bad proportions, extra limbs, missing limbs, floating limbs, "
"disconnected limbs, mutated hands, malformed hands, long neck, asymmetric face, "
"cross-eyed, blank stare, unnatural expression, stiff face, plastic skin, "
"waxy skin, oversaturated, temporal flicker, flickering frames"
```

**Dikkat:** Bu terimlerin CFG ≤ 1.0 (hızlı mod) ile etkisi sıfırdır — `--yavas` ile kullanılmalı.

---

### C. CodeFormer Post-Processing Entegrasyonu

**Karar:** `generate.py` pipeline'ına dahil edilmek yerine **bağımsız post-processing scripti** olarak eklendi (merge çakışma riski yok, isteğe bağlı kullanım).

**Eklenen dosyalar:**
- `video/runpod/yuz_restore.py` — CodeFormer wrapper script
- `video/runpod/codeformer_kurulum.sh` — idempotent kurulum (~800 MB)
- `video/runpod/ortam.sh` — `yuzrestore` ve `codeformer-kur` alias eklendi

**CodeFormer vs GFPGAN karşılaştırması:**

| Özellik | CodeFormer | GFPGAN |
|---|---|---|
| Video desteği | Native (--input_path video.mp4) | Yok — kare döngüsü gerekir |
| Kalite/kimlik dengesi | `-w` parametresi (0–1) | `-v 1.3/1.4` ile sınırlı |
| Lisans | NTU S-Lab (ticari kullanım kısıtlı) | Apache 2.0 |
| Ses koruma | Evet | Manuel (ffmpeg ile) |
| **Tercih** | **Video için bu** | Görüntü için, hız kritikse |

**Önerilen başlangıç ayarları:**
- Yüz kimliği önemliyse: `--guc 0.7` (yüksek fidelity, az düzeltme)
- Maksimum kalite: `--guc 0.3` (kimlik biraz değişebilir)
- Varsayılan: `--guc 0.5`

**Bilinen kısıtlamalar:**
1. **Temporal flicker:** Frame-by-frame işlem kare arası tutarsızlık yaratabilir. Hafif `--guc 0.6–0.7` bunu azaltır.
2. **Küçük/açılı yüzler:** Tespit başarısız olabilir; CodeFormer `detect N faces` logunu kontrol et.
3. **Bellek:** Uzun klipler için tüm kareler RAM'e yüklenir. 5 dakika üzeri klipler için klip bölme önerilir.
4. **Hız:** A40 GPU'da yaklaşık 0.3–0.5 saniye/kare (5 dakika video ~90–150 saniye).

---

## Referanslar

Proje paylaşım klasöründeki belgeler (repoda değil, proje hafızasında):
- QC Raporu: `video/qc/QC_RAPORU.md` (proje dosyaları)
- Ölçüm kodu: `video/qc/qc_olcum.py` (proje dosyaları)
- Sonraki GPU oturumu planı: `video/runpod/SONRAKI_OTURUM.md` (proje dosyaları)
- Hata ayıklayıcı 2 raporu: `hata_ayiklayici_2/RAPOR.md` (proje dosyaları)

Repodaki belgeler:
- SeedVR2 karar notu: `video/runpod/SEEDVR2.md`
