# Proje Bilgi Defteri — Ücretsiz AI Video Altyapısı

**Son güncelleme:** 30 Kasım 2026  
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

## Referanslar

Proje paylaşım klasöründeki belgeler (repoda değil, proje hafızasında):
- QC Raporu: `video/qc/QC_RAPORU.md` (proje dosyaları)
- Ölçüm kodu: `video/qc/qc_olcum.py` (proje dosyaları)
- Sonraki GPU oturumu planı: `video/runpod/SONRAKI_OTURUM.md` (proje dosyaları)
- Hata ayıklayıcı 2 raporu: `hata_ayiklayici_2/RAPOR.md` (proje dosyaları)

Repodaki belgeler:
- SeedVR2 karar notu: `video/runpod/SEEDVR2.md`
