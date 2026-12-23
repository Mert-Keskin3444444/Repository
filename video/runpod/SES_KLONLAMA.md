# Kendi sesinizle Türkçe seslendirme (ses klonlama)

Tek komut aynı kalır: `seslendir`. `--ses ADI` verirseniz metni **sizin sesinizle** okur.
Her şey ücretsiz ve pod üzerinde çalışır; ses dışarı (ElevenLabs vb.) gönderilmez.

## 1) Bir kez: sesinizi kaydedin
Telefonla kaydetmeniz yeterli (m4a, mp3, wav, ogg olur).

- **Süre:** 20-30 saniye en iyisi. 10 saniye de çalışır ama benzerlik biraz düşer. 30 saniyeden uzunsa betik en temiz 20 saniyeyi kendisi seçer.
- **Ortam:** sessiz oda, mikrofona 15-20 cm, fan/TV/müzik kapalı. Arka plan gürültüsü en büyük kalite düşmanıdır.
- **Ne okuyun:** videolarınızdaki gibi doğal bir tonla, düz Türkçe bir paragraf. Seslendirmede istediğiniz tonla konuşun (enerjik, sakin...), model o tonu da kopyalar.

Kaydı Jupyter'in sol panelinden `/workspace/video/` klasörüne sürükleyin, sonra:

```bash
source /workspace/video/ortam.sh
seslendir --ref kaydim.m4a --kaydet mert
```
Betik kaydı temizler (sessizlikleri kırpar, ses seviyesini ayarlar) ve sorun görürse uyarır
(çok kısa, gürültülü, patlamalı). Ses `/workspace/video/sesler/mert.wav` olarak saklanır. `sesler` komutu kayıtlı sesleri listeler.

## 2) Kullanım
```bash
seslendir --ses mert --text "Merhaba, bugün size yeni projemi anlatacağım." --out outputs/anlatim.wav

# Uzun senaryo (otomatik parçalara bölünür, ses kaymaz)
seslendir --ses mert --metin-dosyasi senaryo.txt --out outputs/senaryo.wav

# Konuşma tarzı (VoxCPM2): parantez içi talimat
seslendir --ses mert --stil "biraz hızlı, neşeli" --text "Hadi başlayalım!"

# Üç motoru aynı cümleyle karşılaştırın, dinleyip size en çok benzeyeni seçin
seslendir --ses mert --text "Bu bir karşılaştırma cümlesidir." --karsilastir --out outputs/test.wav
#  -> outputs/test_voxcpm2.wav, outputs/test_trendyol.wav, outputs/test_chatterbox.wav
```
Web arayüzünde (`arayuz`) de "Ses" listesinden kayıtlı sesinizi seçebilirsiniz.

**Videoya konuşan siz:** sesi dudak senkronuna verin:
`dudak outputs/yuz.mp4 outputs/anlatim.wav outputs/konusan.mp4`

### İnce ayarlar
| Seçenek | Ne işe yarar |
|---|---|
| `--motor voxcpm2` | Varsayılan (ses verilince). Size en çok benzeyen sonuç. |
| `--motor trendyol` | VoxCPM2'nin Türkçe ince ayarı. Telaffuzu en temiz; benzerliği kendi sesinizle deneyin. |
| `--motor chatterbox` | Eski motor, yedek. |
| `--cfg 1.5` | Daha doğal/duygulu. Varsayılan 2.0. 2.5 ve üstü önerilmez. |
| `--ref-metin "..."` | Kayıtta söylediğiniz cümlenin birebir yazısı. "Tam klon" yapar, benzerlik artar. Sadece **5-12 sn**'lik kayıtlarda kullanın; uzun kayıtta kelime atlatabilir. |
| `--temizle` | Gürültülü kayıtta referansı yapay zekayla temizler. |
| `--derle` | Uzun işlerde hızlandırır (ilk açılış birkaç dakika sürer). |
| `--ham-metin` | Rakamları yazıya çevirmeyi kapatır. |

**Rakamlar:** `2026'da 3 video, %20 indirim, 3,5 kat, 14:30` otomatik olarak
"iki bin yirmi altıda üç video, yüzde yirmi indirim, üç virgül beş kat, on dört otuz" diye okunur.
Kısaltmaları (TL, AB, vb.) okunduğu gibi yazmak en garantisidir: "TL" yerine "lira".

## 2b) Ses profilleri: ince/kalın, akıcı, huzurlu, ASMR

Mevcut erkek/kadın referansını bozmadan farklı sesler (`ses_profilleri.py`). Profil verilmezse ses birebir eskisi gibidir.

```bash
python ses_profilleri.py liste                                   # profiller
seslendir --profil ince_erkek  --text "Merhaba."                 # referans +2.5 yarım ton (önbellekli)
seslendir --profil asmr_kadin  --text "Derin bir nefes alın."    # sakin stil + yumuşak son işlem
seslendir --profil kalin_erkek --profil-yontem tasarim --text "…" # VoxCPM2 tarifinden kilitli referans
python ses_profilleri.py ornekler --python /workspace/envs/voxcpm/bin/python \
    --out /workspace/outputs/ses_profilleri_ab/                   # varsayılan + tüm profiller, RAPOR.md
```

Akıcılık: profiller parçaları `--dogal` ile birleştirir (parça baş/son sessizliği kırpılır, 15 ms yumuşak geçiş, cümle sonunda `ara`, virgülde 0,6×`ara`). Profilsiz yolda da `--dogal` ile denenebilir; varsayılan, pod A/B'si kanıtlayana kadar değişmez.

Profiller: `kalin_erkek, ince_erkek, kalin_kadin, ince_kadin, akici_kadin, akici_erkek, huzurlu_kadin, huzurlu_erkek, asmr_kadin, asmr_erkek`.

## 3) API üzerinden ses klonlama

Sunucu çalışırken (port 7860) HTTP ile de kullanabilirsiniz:

```bash
# Kayıtlı sesleri listele
curl http://localhost:7860/tts/voices

# Ses profili yükle (telefon kaydı da olur)
curl -X POST http://localhost:7860/tts/voices/mert \
  -F "file=@kaydim.m4a"

# Sesinizle seslendirme
curl -X POST http://localhost:7860/tts \
  -H "Content-Type: application/json" \
  -d '{"text": "Merhaba, bu bir deneme.", "voice": "mert", "motor": "voxcpm2"}' \
  -o ses.wav
```

Desteklenen `motor` değerleri: `oto` (varsayılan), `voxcpm2`, `trendyol`, `chatterbox`.
`stil` parametresiyle konuşma tonu değiştirilebilir: `"sakin belgesel anlatıcısı"`, `"neşeli ve enerjik"` vb.

---

## 4) Profesyonel klon: LoRA ince ayarı (ElevenLabs'e en yakın sonuç)

Anında klon iyi çalışır (~0.88 benzerlik). 5-10 dakikalık ses verisinden LoRA ince ayarı benzerliği
belirgin artırır. Eğitimi VoxCPM deposunun kendi betiği yapar; bu adımlar henüz gerçek GPU'da denenmedi.

```bash
# Adım 1: kayıtları hazırlayın. Her kaydın yanında aynı adlı .txt dosyasında söylenen metin olmalı
#         (kayit1.wav + kayit1.txt). Çıktı: /workspace/lora_veri/mert/train.jsonl
python ses_lora.py --hazirla --ses-klasoru /yol/kayitlarim/ --isim mert

# Adım 2: eğitim. conf/voxcpm_v2/voxcpm_finetune_lora.yaml içinde pretrained_path (VoxCPM2 klasörü),
#         train_manifest (yukarıdaki train.jsonl) ve save_path yazılır
git clone https://github.com/OpenBMB/VoxCPM && cd VoxCPM
/workspace/envs/voxcpm/bin/python scripts/train_voxcpm_finetune.py --config_path conf/voxcpm_v2/voxcpm_finetune_lora.yaml

# Adım 3: save_path içindeki checkpoint klasörüyle seslendirin
python ses_lora.py --seslendir --lora /yol/save_path/latest \
  --text "Merhaba, bugün size yeni projemi anlatacağım." --out outputs/anlatim.wav
```

**İdeal kayıt süresi:** 5-10 dakika toplam. 30 saniye de çalışır ama benzerlik daha düşük.
**Kayıt kalitesi:** sessiz oda, 15-20 cm mesafe, arka plan gürültüsü kapalı.

---

## Kurulum
`guncelle` komutu eksikse kendisi kurar. Elle kurmak için: `bash /workspace/video/ses_kurulum.sh`
(~10 GB indirme, 5-10 dk; `/workspace/envs/voxcpm` ortamı, modeller `/workspace/hf` içinde). A40'ta ~8 GB GPU belleği kullanır,
yani Wan2.1 çalışmıyorken rahat sığar.

---

## Araştırma: hangi model, neden? (Kasım 2026)

Ölçüt: **ücretsiz, açık ağırlıklı, Türkçe destekli, 10-30 sn'lik kayıttan anında klon**, A40'ta çalışsın.

| Model | Boyut | Lisans | Türkçe klon sonucu | Karar |
|---|---|---|---|---|
| **VoxCPM2** (`openbmb/VoxCPM2`) | 2B | Apache-2.0 (ticari serbest) | Türkçe objektif testte konuşmacı benzerliği **0,881** (açık modeller içinde 1.), doğallıkta da önde; Chatterbox 0,873 ve hiçbir ölçütte birinci değil [1] | **Varsayılan** |
| **Trendyol-TTS** (`Trendyol/Trendyol-TTS`) | 2.4B | MIT | VoxCPM2 + 20 saat Türkçe ince ayar. Türkçe okuma hatası (WER) **%1,16**, ölçülen 15 sistem içinde en iyilerden; Chatterbox %1,91, XTTS-v2 %3,67 [2] | Seçenek (`--motor trendyol`) |
| Chatterbox Multilingual | 0.5B | MIT | WER %1,84-1,91 [2][3]; kısa cümlelerde benzerlik belirgin düşüyor (0,825) ve uzun metinde ses kayıyor [1] | Yedek (zaten kurulu) |
| OmniVoice (`k2-fsa/OmniVoice`) | 0.6B | belirtilmemiş | Bazı kalite ölçütlerinde iyi ama ham haliyle benzerlik en düşük (0,843) ve en kararsız [1] | Eklenmedi |
| Anka TTS (`krmkayabasi/Anka-TTS`) | 336M | **CC-BY-NC** (ticari yasak) | WER %1,5-1,7 [3] | Lisans nedeniyle eklenmedi |
| XTTS-v2 | 470M | Coqui CPML (ticari yasak) | WER %3,3-3,7 [2][3] | Eklenmedi |
| F5-TTS (Türkçe ince ayarlı) | 336M | topluluk | Temel model Türkçe bilmiyor (WER %78) [3]; ince ayar sürümleri doğrulanmamış | Eklenmedi |
| Alania-2 | 488M | ağırlıklar **yayımlanmadı** [2] | — | Kullanılamaz |

Kaynaklardan çıkan pratik dersler (betiğe uygulandı):
- **Referans uzunluğu:** benzerlik 5 sn'de 0,56'dan 20-30 sn'de 0,64-0,67'ye çıkıyor; 60 sn üstünde model bozuluyor. Uzun kayıttan "en temiz 20 sn"yi seçmek, ilk 20 sn'yi almaktan iyi [2]. → Betik 30 sn'den uzun kaydın en temiz 20 sn'sini seçiyor.
- **Sadece referans modu:** kayıt + yazısını verip "devam ettirme" modu 20 sn+ kayıtta kelimelerin yarısını atlatabiliyor; sadece-referans modu atlamayı %21,9'dan %1,7'ye indiriyor [2]. → Varsayılan sadece-referans; `--ref-metin` yalnız kısa kayıt için.
- **Uzun metin:** her parça orijinal referansla üretilmeli; parçaları zincirlemek sesi kaydırıyor [2]. → Betik böyle yapıyor.
- **Gürültü:** konuşmadan sadece 12 dB düşük arka plan gürültüsü kelimelerin %29-49'unu atlatıyor [2]. → Betik gürültüyü ölçüp uyarıyor.
- **Rakamlar:** Türkçe metin normalleştirme olmadan rakamlı cümlelerin neredeyse hiçbiri doğru okunmuyor [2]. → Betik rakamları yazıya çeviriyor.

### Sonraki adım (isteğe bağlı): "profesyonel klon"
Anında klon iyi, ama **5-10 dakikalık** kayıtla VoxCPM2 üzerine LoRA ince ayarı (A100'de ~2 dk eğitim) benzerliği
belirgin artırıyor [2]. VoxCPM bunu resmi olarak destekliyor (`scripts/train_voxcpm_finetune.py`, `conf/voxcpm_v2/voxcpm_finetune_lora.yaml`).
Anında klon sonucu yeterli gelmezse bir sonraki geliştirme bu olmalı.

### Kaynaklar
1. Özköse ve ark., *A Comprehensive Objective Evaluation of Modern Text-to-Speech for Turkish* (arXiv:2610.06057, 2026), kod: https://github.com/EmreOzkose/tr-tts-eval
2. Saygılı ve ark., *Alania-2: Turkish text-to-speech with instant and fine-tuned voice cloning* (arXiv:2611.13845, Kasım 2026); Freya-TR-Eval sonuçları
3. Anka TTS Türkçe kıyaslama raporu: https://huggingface.co/krmkayabasi/Anka-TTS/blob/main/benchmark/REPORT.md
4. VoxCPM2 model kartı: https://huggingface.co/openbmb/VoxCPM2 · Trendyol-TTS: https://huggingface.co/Trendyol/Trendyol-TTS
5. Türkçe konuşma modelleri listesi: https://github.com/ali0zdas/Awesome-Turkish-Speech-Models

> Not: Bu araç yalnızca **kendi sesiniz** ya da açık izni olan kişilerin sesiyle kullanılmalıdır. Başkasını taklit etmek ve dolandırıcılık yasa dışıdır.
