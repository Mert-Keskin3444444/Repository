# Ticari ses motoru lisans karşılaştırması

Ses efekti katmanı modülerdir: `video/runpod/sfx_miks.py` içindeki `MOTORLAR` kaydı her motorun ağırlık
lisansını tutar. `MERT_SFX_MOTOR` sırayı seçer (varsayılan `mmaudio,audioldm2`). `MERT_SFX_TICARI=1`
ticari kullanıma izin vermeyen motorları atlar. Yeni bir motor eklemek için kayda bir satır ve bir
üretim fonksiyonu eklemek yeter; sunucu ve QC tarafı değişmez.

Kontrol tarihi: 2026-12-07. Lisanslar Hugging Face model kartı (`cardData.license`) ve deponun LICENSE
dosyası okunarak doğrulandı. Lisanslar değişebilir; lansmandan önce tekrar kontrol edilmeli.

## Bugünkü durum (önemli)

İki motorun da ağırlıkları ticari kullanıma kapalı. `MERT_SFX_TICARI=1` ile şu an **hiç ses efekti
üretilmez**: sfx_miks "kullanılabilir ses motoru yok" diyerek çıkar ve video efektsiz teslim edilir.
Ticari lansmandan önce aşağıdaki seçeneklerden biri eklenmeli.

| Motor | Tür | Ağırlık lisansı | Ticari | Kaynak |
|---|---|---|---|---|
| MMAudio (şu an birincil) | videodan ses | CC-BY-NC-4.0 | Hayır | [hkchengrex/MMAudio](https://huggingface.co/hkchengrex/MMAudio) |
| AudioLDM2 (şu an yedek) | metinden ses | CC-BY-NC-SA-4.0 | Hayır | [cvssp/audioldm2](https://huggingface.co/cvssp/audioldm2) |

Kodun kendisi (MMAudio MIT gibi) ticari olabilir; belirleyici olan **ağırlık** lisansıdır.

## Adaylar

| Aday | Tür | Lisans | Ticari durum | Risk |
|---|---|---|---|---|
| **Stable Audio Open 1.0 / Small** | metinden ses | Stability AI Community License | Yıllık geliri 1 milyon $ altındaki kişi ve şirketlere ücretsiz. Stability'ye kayıt, NOTICE dosyası ve "Powered by Stability AI" ibaresi gerekli. Gelir 1 milyon $'ı geçince Enterprise lisans gerekir. | Orta: Apache/MIT değil, gelir eşiğine bağlı. Model gated (kabul gerekir). |
| HunyuanVideo-Foley | videodan ses | Tencent Hunyuan Community License | Ticari kullanım serbest (100 milyon MAU altı). | Yüksek: lisans AB, Birleşik Krallık ve Güney Kore'de geçersiz; çıktıların bu bölgelerde kullanımı da yasak. Küresel web ürünü için uygun değil. |
| ThinkSound | videodan ses | HF etiketi Apache-2.0, ama README "Commercial use is NOT permitted" diyor. İçindeki VAE Stability Community License. | Hayır (çelişkili; kısıtlayıcı ifade geçerli sayılmalı) | Kullanılmamalı. |
| TangoFlux | metinden ses | Model kartı: "non-commercial research use only" | Hayır | Mert'in örnek verdiği aday, ama ticari değil. |
| Tango 2 | metinden ses | CC-BY-NC-SA-4.0 | Hayır | |
| AudioGen (Meta) | metinden ses | CC-BY-NC-4.0 | Hayır | |
| CC0 ses kütüphanesi + CLAP ile seçim | hazır kayıt | CC0 / kendi kayıtlarımız; CLAP: Apache-2.0 | Evet | Düşük: üretim değil seçim. Çeşitlilik kütüphane boyutuyla sınırlı. |

Not: ses QC'sinde kullanılan CLAP (`laion/clap-htsat-unfused`) Apache-2.0'dır, ticari kullanıma uygundur.

## Öneri

1. **Kısa vade (lansman):** `stable_audio` motoru eklenmeli (`ticari: True`, lisans
   "Stability AI Community License (<1M$ gelir)"). Metinden ses olduğu için zamanlama, AudioLDM2 yolunun
   mevcut mantığıyla (parlama karesi, olay penceresi, ducking, -16 LUFS) yapılır. Ticari modda sıra:
   `MERT_SFX_MOTOR=stable_audio`. Lansman öncesi Stability'ye kayıt yapılmalı ve sitenin hakkında
   sayfasına "Powered by Stability AI" eklenmeli.
2. **Güvenli yedek:** CC0 lisanslı efekt kütüphanesi + CLAP ile en uygun klibi seçen `kutuphane`
   motoru. Lisans riski sıfır, ücretsiz. Stable Audio Open'ın gelir eşiği aşıldığında da çalışmaya devam eder.
3. **Videodan ses (MMAudio kalitesi) ticari tarafta:** bugün Apache-2.0/MIT ağırlıklı, ticari kullanıma
   %100 uygun bir videodan ses modeli doğrulanamadı. HunyuanVideo-Foley bölge kısıtı yüzünden önerilmez.
   Bu alan her sürümde yeniden taranmalı; uygun model çıkınca kayda yeni motor olarak eklenir.
4. **Ücretli seçenek:** gelir 1 milyon $'ı geçerse ya da daha yüksek kalite gerekirse Stability
   Enterprise lisansı ya da ticari bir SFX API'si.

MMAudio, ticari lansmana kadar ve ticari olmayan kullanımda birincil motor olarak kalır (Mert'in PR #150
onayı).

## Ticari motorların kurulumu ve yükümlülükler (PR #168)

`MERT_SFX_TICARI=1` iken varsayılan sıra `stable_audio,kutuphane` olur.

**Stable Audio Open (`stable_audio`)**
- Model gated: podda kullanılan Hugging Face hesabı
  [stabilityai/stable-audio-open-1.0](https://huggingface.co/stabilityai/stable-audio-open-1.0)
  sayfasında lisansı kabul etmiş olmalı, `HF_TOKEN` tanımlı olmalı. Yoksa motor yüklenemez, sıradaki
  motora geçilir ve işe kırmızı uyarı yazılır.
- Ticari kullanım öncesi [Stability AI'ye kayıt](https://stability.ai/community-license-agreement) zorunlu.
- Sitenin hakkında sayfasında ya da ürün dokümanında **"Powered by Stability AI"** ibaresi görünür olmalı.
- Model dağıtılırsa (dağıtmıyoruz) NOTICE dosyasında: "This Stability AI Model is licensed under the
  Stability AI Community License, Copyright © Stability AI Ltd. All Rights Reserved".
- Şirket ve bağlı şirketlerin yıllık geliri 1 milyon $'ı geçince lisans sona erer; Enterprise lisans
  alınmalı ya da `MERT_SFX_MOTOR=kutuphane` ile yalnız kütüphaneye geçilmeli.

**CC0 kütüphane (`kutuphane`)**
- Dizin: `MERT_SFX_KUTUPHANE` (varsayılan `/workspace/sfx_kutuphane`).
- `kutuphane.json`: `[{"dosya": "ruzgar.wav", "lisans": "CC0", "kaynak": "<url>", "etiket": "wind blowing"}]`.
- Yalnız `lisans` değeri `CC0`, `CC0-1.0` ya da `kendi` olan klipler kullanılır; diğerleri günlükte
  atlanır. Her klibin kaynağı `kaynak` alanında saklanmalı (denetim izi).
