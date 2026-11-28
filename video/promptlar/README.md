# Gerçekçi Prompt Kütüphanesi (Wan2.1 / Wan2.2)

Bu klasörde iki şey var:

- `kutuphane.json`: 22 hazır prompt (sinematik, gerçekçi/belgesel, karakter, Shorts 9:16) ve 5 negatif prompt seti.
- Bu rehber: Wan'dan gerçekçi sonuç almak için prompt yazma kuralları ve ayarlar.

## Hızlı kullanım

```bash
python generate.py --liste                                   # tüm şablonları göster
python generate.py --sablon sinematik_yagmurlu_sokak         # hazır promptla üret
python generate.py --sablon shorts_urun_doner --seed 7       # Shorts (otomatik 9:16)
python generate.py --sablon karakter_yasli_balikci --resolution 720p
python generate.py --sablon gercekci_pazar --ek "light snow is falling"   # şablona ekleme
python generate.py --prompt "..." --negatif-turu karakter --dikey          # kendi promptun + hazır negatif
```

Komut satırında açıkça verdiğiniz her ayar (`--prompt`, `--negative`, `--resolution`)
şablondakini ezer. Şablonlar guidance/adım ayarına dokunmaz, hızlı mod (4 adım) aynen çalışır. `--dikey` sadece Wan modellerinde çalışır (CogVideoX yatay kalır).

## 0. Otomatik geliştirici: Türkçe kısa fikir yaz, gerisini bırak

```bash
python prompt_gelistir.py "yağmurda yürüyen yaşlı adam"            # sadece promptu göster
python prompt_gelistir.py "çatıda dans eden genç kız" --dikey       # Shorts
python generate.py --gelistir --prompt "karda koşan kırmızı tilki"  # geliştir + üret
```
Video Stüdyosu'nda: kutuya Türkçe fikri yaz, **✨ Fikrimi geliştir**'e bas, istersen düzelt, **Video üret**.

Nasıl çalışır (hepsi ücretsiz ve yerel, GPU kullanmaz, video modelinin VRAM'ine dokunmaz):

1. **Çeviri:** `Helsinki-NLP/opus-mt-tr-en` (~300 MB, CPU, ilk çağrıda ~10 sn, sonra <1 sn). İndirilmemişse `kutuphane.json` içindeki küçük sözlükle kaba çeviri yapılır.
2. **Kurallar:** `kutuphane.json` → `gelistirici`. Öznenin türü (insan / hayvan / araç / ürün / manzara), ışık (gece, gün batımı, sabah, iç mekân…), hava (yağmur, kar, sis…) ve kamera isteği (drone, POV, yakın çekim, sabit kamera…) Türkçe kelimelerden algılanır. Aşağıdaki formüle göre 80-120 kelimelik paragraf kurulur; negatif seti de türe göre seçilir (insan → `karakter`, dikey → `dikey`).
3. **Yalnızca olumlu ifadeler:** hızlı 4 adım modunda (guidance 1.0) negatif prompt hiç çalışmaz. Bu yüzden çıktıda "no blur" yerine "sharp focus" gibi karşılıklar kullanılır, kalan "no / without" kalıpları silinir.
4. **İsteğe bağlı `--llm`:** `Qwen/Qwen2.5-1.5B-Instruct` (~3 GB, Apache 2.0, CPU'da ~30 sn) kütüphanedeki şablonları örnek alarak paragrafı yeniden yazar. Daha "yaratıcı" ama küçük model ayrıntı uydurabiliyor (ör. yaşlı adamı orta yaşlı yapabiliyor); bu yüzden varsayılan kural tabanlıdır. Çıktı İngilizce değilse ya da uzunluğu tutmazsa kural tabanlı sonuca dönülür. Arayüzde açmak için: `STUDYO_GELISTIR_LLM=1`.

Kendi kelimelerini eklemek için `kutuphane.json` → `gelistirici` bölümünü düzenle. Anahtar bir kelimenin başında geçerse eşleşir (`dağ` → "dağlar"); başında `=` olan anahtar tam kelime olmalıdır (`=at`, "atlet" ile eşleşmez).

## 1. Prompt formülü

Wan, uzun ve somut İngilizce paragrafları kısa etiket listelerinden çok daha iyi anlar.
Wan'ın kendi "prompt extend" aracı da kısa fikirleri 80–120 kelimelik paragraflara çevirir. Sıra şöyle olsun:

```
[Çekim tipi + açı] + [Özne: kim/ne, görünüş detayları] + [Tek net hareket, zaman sırasıyla]
+ [Kamera hareketi] + [Ortam/arka plan] + [Işık: yön, saat, renk] + [Lens/kamera dili] + [Doku/stil/atmosfer]
```

Örnek (şablondan):

> **Medium shot**, **an elderly fisherman with a weathered face, white stubble and a knitted navy beanie**
> sits on a wooden boat, **slowly coiling a wet rope while looking at the sea**. **The camera slowly orbits
> a little to the right around him.** Early morning **soft light**, calm water reflections… **Realistic deep
> wrinkles**, documentary portrait style, muted natural colors.

## 2. Gerçekçilik için 10 kural

1. **Tek klip = tek ana hareket.** 5 saniyede (81 kare) bir kişi bir şey yapar. "Yürür, sonra oturur, sonra telefonu açar" gibi 3 eylem bozulmaya yol açar. En fazla "önce X, sonra Y".
2. **Fiziksel detay yazın, sıfat yığmayın.** "realistic skin texture with pores", "strands of hair move in the breeze", "steam rising" gibi detaylar; "ultra realistic, 8k, masterpiece" tekrarından çok daha etkilidir.
3. **Işığın yönünü ve saatini söyleyin.** "soft window light from the left", "golden hour backlight", "overcast daylight". Belirsiz ışık = yapay, düz görüntü.
4. **Gerçek kamera dili kullanın.** "35mm / 50mm / 85mm lens", "shallow depth of field", "handheld", "tripod / fixed camera", "film grain". Model bunları gerçek çekimlerle eşleştirir.
5. **Kamerayı tek ve açık bir cümleyle yönetin.** "The camera slowly pushes in / dollies backward / tracks sideways / orbits to the right / rises to reveal…". Sabit istiyorsanız "fixed camera" yazın. Kamera ve özne hareketini ayrı cümlelerde tutun.
6. **Açılma (reveal) çekimlerinde sıra önemli:** önce açılış karesi, sonra kamera hareketi, en son ortaya çıkan şey. Arka planı harekete geçmeden önce anlatırsanız efekt çalışmayabilir.
7. **Az özne.** 1–2 kişi en iyisi. Kalabalıklar arka planda "blurred" kalsın. Yüz ve eller yakın planda risklidir; hareketi basit tutun.
8. **Yazı, logo, ekran istemeyin.** Wan metni bozar; yazıyı montajda ekleyin.
9. **Çelişkili sözcük kullanmayın.** "dark moody bright cheerful" gibi karışımlar rastgelelik getirir.
10. **Dikey (Shorts) için promptun başına "Vertical video," yazın** ve öznenin kadrajda ortada, boydan ya da belden çekilmiş olmasını tarif edin.

## 3. Negatif prompt setleri

`kutuphane.json` → `negatifler`:

| Set | Ne zaman | İçerik |
|---|---|---|
| `temel` | Her şey | Wan'ın resmi negatif promptunun İngilizce çevirisi |
| `temel_zh` | Deneme | Resmi negatifin Çince aslı. Wan'ın metin kodlayıcısı (umT5) çok dillidir ve resmi örnekler Çince negatifle eğitildi; bazı kullanıcılar bunu daha etkili buluyor. A/B test edin. |
| `gercekci` | Manzara, ürün, nesne | `temel` + çizgi film/CGI/plastik cilt/titreme/morph/yazı engelleri |
| `karakter` | İnsan yüzü olan her şey | `gercekci` + yüz bozulması, kimlik kayması, fazla uzuv, bebek yüzü |
| `dikey` | Shorts/Reels | `gercekci` + siyah bant, bölünmüş ekran, kesik özne |

Önemli: **guidance (CFG) 1.0 iken negatif prompt hiç çalışmaz.** 4 adımlı hızlı LoRA modu
(RunPod sürümündeki varsayılan hızlı mod) CFG 1 kullanır, bu yüzden orada negatif prompt etkisizdir.
Negatif promptun işe yaraması için normal moda (`--yavas`, 40–50 adım, CFG 5) geçin.

## 4. Önerilen ayarlar

### Wan2.1-T2V-14B (şu anki model)

| Ayar | Öneri | Not |
|---|---|---|
| Çözünürlük | 480p deneme, 720p son çekim | 480p: 832×480, 720p: 1280×720. Dikey: 480×832 / 720×1280 |
| Kare | 81 (≈5 sn @16 fps) | Daha uzunu kaliteyi düşürür. Uzun video = birkaç klip birleştir |
| Adım | 50 (40 da iyi) | 30'un altı detay kaybettirir |
| Guidance | 5.0 | 5–6: prompta daha sadık. 4–4.5: daha doğal hareket, daha az "yanık" renk |
| flow_shift | 480p: 3.0, 720p: 5.0 | Kod bunu otomatik ayarlar |
| Seed | 3–4 farklı seed deneyin | En iyisini seçip aynı seed ile 720p'de tekrar üretin |
| Akıcılık | RIFE ile 32 fps (`--akici`, RunPod sürümü) | 16 fps hafif takılır, ara kare ekleme Seedance hissine yaklaştırır |

**Çalışma düzeni:** 480p + 4 seed ile hızlı tarama → en iyi seed'i 720p'de üret → RIFE ile 32 fps → gerekirse upscale.

### Wan2.2'ye geçilirse

- **A14B (T2V/I2V):** iki uzman model (yüksek gürültü + düşük gürültü). Aynı prompt yapısı çalışır;
  sinematik etiketlere (ışık türü, renk derecelendirmesi, çekim ölçeği, lens) Wan2.1'den daha iyi tepki verir.
  Bu yüzden şablonlardaki "golden hour backlight", "anamorphic lens", "teal and orange grading" gibi ifadeler daha belirgin etki eder.
- **TI2V-5B:** 1280×704, 24 fps, tek kartta (24 GB) çalışır; hız için iyi seçenek.
- Negatif setleri aynen kullanılabilir.

## 5. Hızlı sorun giderme

| Sorun | Çözüm |
|---|---|
| Görüntü plastik / CGI gibi | `gercekci` veya `karakter` negatifi, promptta "documentary", "film grain", "natural skin texture with pores" |
| Yüz kayıyor / değişiyor | Hareketi azaltın, yüzü yakın plandan orta plana alın, guidance 5.5–6 |
| Eller bozuk | Ellerin yaptığı işi basitleştirin, eli kadraj dışına alın veya farklı seed deneyin |
| Hareket yok, fotoğraf gibi | Somut hareket fiili ekleyin ("walks", "turns her head", "waves crash"), kamera hareketi ekleyin |
| Hareket kaotik / titreşimli | Tek eylem, "slowly", "smooth" ekleyin, guidance'ı 4.5'e indirin |
| Renkler aşırı doygun | Guidance'ı düşürün, "natural colors, muted tones" ekleyin |
| Kamera istediğimi yapmıyor | Kamera cümlesini öne alın ve tek hareket yazın; "fixed camera" ile sabitleyin |

## 6. Yeni şablon ekleme

`kutuphane.json` içindeki `promptlar` listesine şu yapıda bir öğe ekleyin:

```json
{
  "id": "benim_sablonum",
  "kategori": "sinematik",
  "baslik": "Kısa Türkçe açıklama",
  "prompt": "İngilizce, 60-120 kelimelik paragraf...",
  "negatif": "gercekci",
  "dikey": false,
  "cozunurluk": "480p",
  "not": ""
}
```

## Kaynaklar

- [Wan2.1 resmi deposu (varsayılan negatif, ayarlar)](https://github.com/Wan-Video/Wan2.1)
- [Alibaba Cloud: Video generation prompt guide](https://www.alibabacloud.com/help/en/model-studio/text-to-video-prompt)
- [Instasd: Wan 2.1 kamera hareketleri](https://instasd.com/post/mastering-prompt-writing-for-wan-2-1-in-comfyui-a-comprehensive-guide)
- [Civitai: Video Gen Prompting rehberi](https://education.civitai.com/civitais-guide-to-video-gen-prompting/)
- [Hugging Face: How To Prompt Wan Models](https://www.huggingface.co/blog/MonsterMMORPG/how-to-prompt-wan-models-full-tutorial-and-guide)
- [Scenario: Wan 2.2 Essentials](https://help.scenario.com/articles/9790083883-wan-2-2-the-essentials)
