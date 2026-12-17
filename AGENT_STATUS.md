# AGENT STATUS — Reymantis Projesi

**Son Güncelleme:** 14 Aralık 2026, 17:42 UTC
**Genel Durum:** 🟢 Aktif — Faz G: #277/#278/#279/#280/#281 merge edildi, pod kapalı ($0), kalan işler H1/H2/H4 PR'ları

> **Rapor kuralı:** Bu dosyadaki her sayı bir rapordan/ölçümden gelir. Hesap olan yerler "hesap, ölçüm değil"
> diye işaretlidir. Çelişen ölçümler tek sayıya indirilmez, ikisi de yazılır.

---

## 1. Kalite / Görüntü Kusurları (ölçülmüş, hepsi)

### 1.1 Ağır çekim — KÖK NEDEN BULUNDU
Kaynak: `hata_ayiklayici_2/AGIR_CEKIM_TESHIS.md` (H2)

- **Gerçek hız normalin 0,41–0,50 katı.** Mert'in "0.5x" tarifiyle birebir.
- Adım periyodu **1,1–1,2 sn = 49–54 adım/dk**; normal **100–120 adım/dk**.
  (tepe-tepe 1,17/1,00/1,17 → ort. 1,11 sn; sıfır geçişi 1,225 sn)
- **Adım boyu TAM NORMAL:** 441 px ayak açıklığı − 1 ayakkabı boyu = 365 px = **0,73 m**;
  vücut oranı **0,42** (normal ~0,43). Gerçekten yavaş yürüyen biri adımını da kısaltır →
  bu **"normal yürüyüşün yavaş oynatılması"** imzası.
- **Zamanlama yolu aklandı:** süre oranı 1,000000; concat 2 kare kırptığı için çıktı mikroskobik olarak
  *daha hızlı* (0,9877×). Sorun üretimde.
- **Önerilen mekanizma:** lightx2v few-step damıtmasının hareket genliğini bastırması.
- Yürüyüş düzensiz: aralıklar 1,00–1,17 sn arası geziniyor, yarım adımlar asimetrik (0,75 / 0,42 sn).
- Ek etki: kamera yürüyüş hızında yanında kayıyor, özne karede neredeyse sabit → algılanan hız ayrıca düşüyor.
- **Düzeltilmiş ölçüm:** eski **0,750 sn** rakamı yarım adımdı; ondan türeyen **0,67–0,73×** oranı geçersiz.
- ⚠️ **Çözülmemiş çelişki — yer hızı:** H2 adım geometrisinden **0,59 m/s** (298 px/sn) hesaplıyor,
  H3 arka plan paralaksından **0,28 m/s** ama bunu **yalnız alt sınır** olarak veriyor. İki farklı yöntem,
  uzlaşmadı. H2'nin kuralı: ~298 px/sn ⇒ ayak basıyor, gerçekten yavaş; **600+ px/sn ⇒ ayak kayıyor
  (paten etkisi), üstüne ayrı bir kusur.** Tek sayı yazılmaz, A/B'de ayak kayması zorunlu metrik.

### 1.2 Zamansal kararsızlık ailesi
Kaynak: `kk_bulgu/KK_KOL_CEKET_KANIT.md`, `h3_ab_plani/AB_KOSU_PLANI.md`

- **Kol/ceket paneli çökmesi:** koyu iç panel kare 60'ta **3358 px** → kare 130'da **191 px** (**17× düşüş**)
  → kare 160'ta kısmi dönüş (1963 px). Panel **~0,4–0,7 sn** boyunca kopuk bir yaprağa balonlaşıp
  ön kolu yutuyor; onunla birlikte ikinci bir el benzeri form belirip kayboluyor.
  **Sınıf: zamansal giysi kararlılığı, anatomi değil.** Mert'in "kol içine girme, ceket içi" tarifiyle birebir.
- **Kol saati kayboluyor:** f50–75 arasında var, f215–240 arasında yok (H3).
- **Ceket rengi soluyor:** doygunluk **%34 → %10**. Seri: kare 20→%30,0 · 60→%36,6 · 100→%34,3 ·
  150→%28,6 · 200→%21,4 · 240→%18,3 · 290→%10,1. İlk üçte bir düz, dönüm noktası kaynak kare **~27–40**
  (yaklaşık), sonra tekdüze **~0,48 puan/kaynak kare**.
- **Ağaç yerinde buharlaşıyor (S2):** arka plan kayması k301→576 = **441 px**, ağaç gövdesinin koyu ağırlık
  merkezi yalnız **83 px** (arka planın **%19'u**); koyu kaplama **%70→%22**; orta-sağ dal kutusu
  **%62,3→%0,0** (k575 civarı yok oluyor). Ön plan arka plandan *daha çok* kaymalıydı →
  kareden çıkmıyor, **yerinde buharlaşıyor**.

### 1.3 Pozlama rampası — VE ondan AYRI olan yumuşama
Kaynak: `kk_bulgu/KK_600KARE_BULGU.md`

**Pozlama rampası:**
- Parlaklık: S1 **81,6 → 145,2 DN (+%78)**, S2 **103,6 → 145,8 (+%41)**
- Beyaza yanma (clipped): S1 **%0,65 → %8,32**, S2 **%0,01 → %1,49**
- S1 sol üst 600×400 yaması: **84,3 → 253,6 DN** (saf beyaz), doku lap-var **118 → 4**.
  **Karenin dörtte biri 5 saniyede yanıyor.**

**Yumuşama (ince detay kaybı) — ayrı bir kusur:**
- Keskinlik (lap-var, dayanıklı ölçüm: ilk 30 / son 30 karenin medyanı): S1 **327→179 (−%45)**,
  S2 **1066→534 (−%50)**
- **Kodlayıcı kaynaklı DEĞİL ve rampadan BAĞIMSIZ (kanıt):** clipped (≥248) pikseller ve komşuları
  dışlanınca düşüş **−%41,9 (S1)** / **−%48,4 (S2)** — yani 45 puanın yalnız ~3'ü yanmadan geliyor.
  Maske süpürmesi: S1'de maske daraldıkça düşüş **azalmıyor** (−%46,6 maskesiz → −%46,3 <210'da)
  ⇒ yumuşama tonal sıkışmadan bağımsız. S2'de kısmi bağlantı var (−%49,9 → −%41,1), kalan −%41 bağımsız.
- H2'nin sabit 1024×1024 kırpmada ölçtüğü **−%23** ile fark gerçek ve açıklandı: H2'nin kırpması
  tamamen yanmış sol bölgeyi dışarıda bırakıyor.
- **Geri çekilen sayı: −%61.** İlk/son ham kareye dayanıyordu, k0 kübik uyuma göre **+%33 aykırı değer**.
  Yerine **−%45 / −%50**.
- Ölçülemeyen: kenar genişliği metriği bu çözünürlükte 1–2 px'e yuvarlanıyor, **bilerek raporlanmıyor**.
- Korelasyon uyarısı: ham tam kare r = S1 **−0,855**, S2 **−0,977**, ama iki tekdüze seri zaten
  korelasyon verir — konuyu korelasyon değil, clipped-dışlamalı ölçüm çözdü.
- **Yan etki (kritik):** ceket k0'da mavi, k300'de beyazımsı gri okunuyor ⇒
  **pozlama düzelmeden giysi tutarlılığı ÖLÇÜLEMEZ.** Pozlama maddesi giysi doğrulamasının önünde.
- GM kararı: ayrı metrik olarak izlenir, ama A/B'de ikisi birlikte düşerse **tek kusur** sayılır.

### 1.4 Asfalttaki yeşil leke
- Yeşil fazlası G−(R+B)/2, sağ alt asfalt kutusu vs referans asfalt: k0 **−0,03** → k100 **+4,00**
  → k200 **+8,60** → k300 **+15,25 DN**. Tekdüze, **k40'ta başlıyor**.
- Lens parlamasına benziyor **ama ışık kaynağı solda, leke sağda** — yanlış taraf.

### 1.5 Dal ucundaki amorf form (S2 sağ üst)
- Ne odun, ne kabuk, ne yaprak: sivri, alt yüzü turuncu ışıklı, **hayvan kafası benzeri**.
  Aynı form **k450 ve k599'da** — sahne boyunca (~5 sn) görünür.

### 1.6 4K'nın üst üçte biri boş
- **KK geniş iddiayı GERİ ÇEKTİ** ("ESRGAN gerçek detay üretmiyor" yanlıştı): H2'nin ölçümü, aynı 720p'den
  bicubic'e karşı ESRGAN **4,2× lap-var** ve **+8…+14 dB** orta bant veriyor, 1:1'de gözle daha keskin.
  **Büyütücü işini yapıyor.**
- **Dar ve kanıtlı iddia (H2):** zincir 720p→1440p büyütüyor, oradan 4K'ya **yalnız 1,5× geriyor**;
  spektrum tam **f = 1440/2160 = 0,667**'de gürültü tabanına düşüyor ⇒ **4K'mızın üst üçte biri boş.**
  Rapor: `/mnt/project-files/hata_ayiklayici_2/P2C_ESRGAN_BULGU.md`

---

## 2. Ses Kusurları — üç katmanlı sessiz başarısızlık
Kaynak: `h1_ses/H1_SES_ICERIK_BULGULARI.md`, `h1_ses/H1_SES_MOTORU_DENETIMI.md`, `h4_ses/H4_SES_TEKNIK_BULGULAR.md`

**Katman 1 — Sahne 1'de ayak sesi hiç üretilmedi (B2):**
onset otokorelasyon tepesi 0,704 sn ama değeri yalnız **0,209** (görsel adım periyodu 0,750 sn).
2–8 kHz'de altı tepe düzensiz aralıklarla (0,032/0,437/0,373/2,816/0,704 sn).
**Kanıtlanmış kök neden: "footsteps" MMAudio metnine hiç girmemiş.** (Mekanizma: `server_main.py:991`
sessiz except.) → **#278 bu kısmı kapatıyor.**

**Katman 2 — Sahne 2 sessiz çıktı, normalizasyon uğultuyu yükseltti (B1):**
spektral merkez saniye başına **52/57/48/69/60 Hz**, %95 rolloff **105/105/94/152/152 Hz**,
>250 Hz enerji **%0,35/%0,07/%0,13/%0,77/%0,67** ⇒ **enerjinin %70–89'u 80 Hz altında.**
>8 kHz RMS sahne 1'in **onda biri**. 4K orijinalinde de doğrulandı — transcode kaynaklı değil.
Sahne 1 geniş bantlı (tavan 16,65 kHz, 4–10 kHz payı %7–11), bu da genel bir arızayı eliyor.
**Mekanizma:** `sfx_miks.py:1054` → `parcalar.append(x / (rms(x) or 1.0))` — her sahne kendi RMS'ine
bölünüyor, **mutlak taban yok, kazanç tavanı yok**. Neredeyse sessiz bir sahnenin DC/infrases tabanı
tam seviyeye çıkıyor. **Durum: A9'a göre DÜZELTİLDİ, normalize PR'ı hazır.**

**Katman 3 — QC boş zorunlu liste ile onayladı:**
`oto` yatakları için zorunlu ses listesi **#269'dan beri boş**, `denetimli_v2a` boş listeyi "geçti" sayıyor.

**⚠️ Önceki raporumdaki hata düzeltildi:** "CLAP her iki sahnede de tek denemede geçti" ifadesi yanlıştı.
H1 (A4) çürüttü: o "geçti" aslında **`liste_yok`** — yani **hiçbir şey denetlenmedi**.
`qc_kapisi.py:870-890` beş durumda `{"pass": True, "skipped": True}` dönüyor, `sfx_miks.ses_denetleyici`
altıncıyı (`clap_yok`) ekliyor ve **altısı da "geçti" diye loglanıyor.**

**Teknik taraf (H4):** entegre **−20,0 LUFS**, hedef **−16,0** ⇒ **4,0 LU düşük, hiç uyarı yok**
(tepe tavanı −1,5 dBTP kazancı erken kesti, −22,5 LUFS yedek eşiği hiç tetiklenmedi).
Çıktı tasarımca **mono**. Son **60 ms** sert dijital sessizlik (`np.pad`). Gezinen DC ofset −0,01303/sn.
**Temiz:** 191.307 bit/s AAC, clipping yok, **A/V hizası +5,3 ms (varsayım değil, ölçüm)**,
sahne birleşimi temiz, frekans tavanı normal.

**Açık kalan sessiz başarısızlık sınıfları:** A2 `_mekan` sessiz except · A3 MMAudio koşullama
(ffprobe başarısızsa 4K bütün gönderiliyor; **fps çözünürlüğe göre sessizce değişiyor** — 1080p/4K'da 25 fps,
480p/720p'de 60 fps) · A5 seviye sessizce uygulanmıyor · A6 `video_baslangici` hatada 0.0 dönüyor ·
A7 koşullama videosu büyütülmüş kopyadan türetiliyor (720p→4K→720p) · A10 katalog içe aktarımı sessiz yedek

---

## 3. Turbo'da Negatif Prompt ÖLÜ (CFG=1)
Kaynak: `karar/turbo_negatif_karari.md` (Y2), `karar/kk_turbo_negatif_denetimi.md` (KK)

**İki bağımsız yolda da matematiksel olarak ölü:**
1. Metin mekiği açıkken `metin_kodla`, `cfg_var=False`'ta `encode_prompt(negative_prompt=None,
   do_classifier_free_guidance=False)` çağırıyor — negatif sözlüğe hiç girmiyor.
2. Mekik kapalıyken negatif geçiliyor *ama* `guidance_scale=1.0` olduğu için diffusers Wan hattı
   CFG'yi içeriden kapatıp düşürüyor.

`workers.py:704` → `cfg_var = guidance > 1.0`; Turbo'da `guidance = 1.0`.
**Guidance yükseltmek seçenek değil** (Mert'in 4 adım + CFG=1 kuralı).
⇒ **Bugüne dek yazılan TÜM negatifler varsayılan modda etkisiz.** Y2'nin P1-1'i de dahil.
Çözüm **pozitif prompt tarafında** olmak zorunda.

**NAG araştırması — `video/nag/H4_NAG_FIZIBILITE.md`: "EVET, uygulanabilir."**
- Dikkat çıktısı uzayında çalışıyor, **CFG'den tamamen bağımsız** ⇒ 4 adım + CFG=1 kuralı bozulmuyor,
  adım sayısı değişmiyor. Yalnız cross-attention (attn2) dokunuluyor.
- **SageAttention çakışması YOK ama sessiz tuzak var:** işlemci `_attention_backend` taşımalı ve
  `dispatch_attention_fn` çağırmalı (ham `F.sdpa` Sage'i sessizce kapatır).
  **Sıra zorunlu: önce NAG işlemcisi, sonra `hizlandir.sage_ac(pipe)`.** Testle kilitlenmeli.
- Maliyet: FLOPs ihmal edilebilir; bant genişliği **+0,2–0,3 sn/adım**, **<%1**.
  Asıl risk **VRAM: +2,5–4 GB geçici tepe** — "bir hesap, ölçüm değil".
- **Öneri: yazmaya değer, ama bayrakla KAPALI gelmeli** (`NAG_ACIK`/`NAG_SCALE`), bir sonraki test pod'unda
  VRAM + A/B kalite ölçülmeden açılmamalı. Y2'nin pozitif-eşdeğer listesi bu arada durdurulmamalı.
- Pod'suz doğrulanamaz: gerçek VRAM tepesi; **kaynaşmış lightx2v ile 4 adımda kalitenin gerçekten
  artıp artmadığı** (NAG makalesi Wan2.1-14B + 4 adım CausVid üzerinde, lightx2v ölçümü yok —
  "aynı aile olması kanıt değil").

**Karar sırası (Y2 §6, KK katılıyor):**
1. **Önce NAG/CFG-free negatif araştırması** — işe yararsa liste tümden geçersiz, tüm negatifler tek PR'da geri gelir.
2. Olmazsa **tek PR**: P1-1 + P1-2 + P2-4, **~10–15 kelime**, mevcut cümlelere kaynaşmış,
   şart: ışık/hava cümleleri korunur ve **≤150 kelime**.
3. P2-3 (parmaklar) ayrı A/B. 4. P3 hiç açılmaz.
**KK'nın şartı:** araştırmaya süre sınırı — bir oturum; yol bulunamazsa P1 PR'ı **aynı gün** açılır.

**Kelime bütçesi listenin gerçek sınırlayıcısı:** tavan **150**; ölçüm (`gelistir`/`v40_derle`):
sahilde koşan adam 130/118 · çatıda dans eden kız 148/118 · **yağmurda şemsiyeyle yürüyen kadın, gece
şehir 150/141**. İnsanlı sahneler **tavanda**. `_oncelikli_derle` zaten `son → sfx → doku → lens`
sırasıyla cümle düşürüyor ⇒ **net yeni pozitif metin bütçesi sıfıra yakın**: "ne eklenecek" değil,
"ne neyin yerine geçecek" listesi.

**POZİTİF LİSTENİN SERT TAVANI (en önemli bulgu):** #264'ün gerçek-zaman hız ipucu **pozitif yolda**,
Faz F'de modele **ulaştı** ve **yürüyüş yine yavaş çıktı** ⇒ **en az bir kusur prompt sözcüklerine
her iki yönde de bağışık.** Sonuç: A/B başarı ölçütü "kelime prompt'a girdi mi" değil,
**"kusur azaldı mı"**. Dört kusur birlikte kıpırdamazsa gerçek bulgu **"4 adım bu detay için yetmiyor"**
olur ve adım sayısı kararı karar kartıyla Mert'e gider.

**KK'nın iki esaslı itirazı:**
- "well-proportioned hands zaten karşılıyor" **YANLIŞ**: Faz F o şablon kuyruğu *açıkken* koştu ve
  karşı kalçadaki el yine bozuk çıktı — 4K'da 2-3 parmak benzeri çıkıntı, sonra bilek/manşet/ön kol
  olmadan lapaya dönüşüyor. **P2-3 artık teorik değil, yukarı alınmalı.**
- Ceket/astar zamansal çökmesi **P1-2'ye değil P1-1'e ait**; P1-1'in varsaydığı örtü
  (`random hanging/floating cloth`) Turbo'da ölü ⇒ **P1-1 kâğıtta kapalı, pratikte AÇIK.**

**Yeni kalite kapısı (KK §8):** negatif-tek savunma ekleyen her PR, **hangi modda etkili olduğunu**
iddia eden bir test içermeli; en azından `cfg_var=False`'ta `metin_kodla`'nın `negative_prompt_embeds`
üretmediğini gösteren regresyon testi. "Bu iddia yoksa onaylamıyorum."

---

## 4. Hız / Darboğaz Tablosu
Kaynak: `analiz/DARBOGAZ_ANALIZI_FAZ_F.md` (Y1)

**Faz F gerçek dağılım (iş ba6a2d5a, 1258,3 sn):**

| Aşama | Faz D | Faz E | **Faz F** |
|---|---|---|---|
| load | — | — | 104,2 s |
| diffusion | ~660 s | — | 595,8 s |
| upscale (4K ESRGAN) | ~288 s | 292,7 s | 247,0 s |
| sfx_mux (ses) | ~168 s | 463,0 s | 248,0 s |
| qc | 86 s | — | 63,3 s |
| **toplam** | **1234 s** | **1514 s** | **1258,3 s** |

Faz E'ye göre **256 sn kazanç**, neredeyse tamamı seste (463→248 sn). Faz D'ye göre 24 sn yavaş.

**Kademe 1 — kaliteye HİÇ dokunmayan üç iş:**

| # | İş | Kazanç |
|---|----|--------|
| 1 | Ön-TTS'i kritik yoldan çıkar | ~100 sn |
| 2 | Ses üretimini büyütmeye paralelle | 120–150 sn |
| 3 | MMAudio vekilini büyütme öncesi 720p kaynaktan al | 30–50 sn |

**Toplam: 1258 → 916 sn ≈ 15,3 dk** (kazanç 342 sn / 5,7 dk).
Zincir: diffusion 596 + büyütme 247 + QC 63 + son miks ~10 = 916 sn.

**Kademe 2 — ŞARTLI (ESRGAN Seçenek A):** kazanç **100–150 sn** → **~760–800 sn (13 dk)**.
**Onaylanmadı:** çıktı pikselleri değişiyor, yalnız süre ölçümü yetmez, **kalite kaybı olmadığını
kanıtlayan A/B de şart**. (Not: Seçenek A bir kez merge edilip #268 ile geri alındı — upscale süresi
Faz D'den yavaş çıkmıştı.)

**SONUÇ (Y1, §478): "Kademe 1'den sonra boru hattında kaliteye dokunmayan başka hız işi kalmıyor."**
*"10 sn 4K60, sıfır kalite ödünü sorusunun cevabı ~15 dakika. Seçenek A A/B'den kalite kaybısız geçerse
~13 dakika. Daha aşağısı yok."* 10 dk matematiksel olarak imkânsız: tek başına diffusion 596 sn,
600 sn bütçenin %99'u.

**1080p60 — YALNIZ BİLGİ, seçenek değil:** bugünkü toplam **~630 sn (10–11 dk)**, Kademe 1 sonrası
**~330 sn (5,5 dk)**. Hız 832×480 üretmekten geliyor, yani detay gerçekten düşük ⇒ Mert'in kuralı altında
bu bir ödün. **"1080p rakamları hesaptır, ölçüm değildir."**
**KURAL: Mert kaliteden ödün vermiyor, hedef 4K60.**

⚠️ Çelişki notu: diffusion adım başına Y1 **74,5 sn** ölçüyor, H4'ün NAG raporu **~53 sn** kullanıyor.
NAG'ın "<%1" sonucu iki durumda da ayakta, ama rakamlar uyuşmuyor.

---

## 5. Geri Çekilen / Çürütülen Teşhisler

| Teşhis | Kim iddia etti | Neden geçersiz |
|---|---|---|
| **Üçüncü kol** | KK (kendi) | **Yanlış.** Geçersiz kanıt dosyaları `GECERSIZ_` önekiyle saklandı |
| **Omuz çantası** | H3 | KK'nın kendi ölçümü çürüttü: gömlek patı, mavi yaka, dikiş, gri iç panel — **omuzda kayış yok**. "H3'ün çanta okuması çürüdü; **Mert haklı**" |
| **Kol salınımı yok** | KK (kendi) | **Yanlış.** 4 fps özet sayfası ~1,5 sn'lik adımı **aliasladı**; izlemeli döşeme ileri→yan→geri→ileri salınımı net gösteriyor. Y2'nin karar satırı **şartlı değil, kapalı** |
| **Keskinlik −%61** | KK | **Geri çekildi** (H2'nin itirazıyla): ilk/son ham kareye dayanıyordu, k0 **+%33 aykırı değer**. Yerine **−%45 / −%50**. (Silinmedi, yerine geçildi) |
| **Ses: Nyquist'e yakın enerji / aliasing (S9)** | H4 (kendi) | H1'in doğrudan bant ölçümü çürüttü: 16–24 kHz payı **%0,00**, tavan 16,65 kHz; patlamalar 8–16 kHz'de seyrek, yüksek-crest (28,7 dB) geçişler |
| **Köşe gölgesi (#270'in hedefi)** | — | **Bu sahnelerde üretilemedi:** S1 eğim **−0,0989/sn**, S2 **+0,1164/sn** (aydınlanıyor). KK'nın ifadesi: *"'Düzeldi' denemez, 'bu sahnelerde çıkmadı' denir."* |
| **ESRGAN gerçek detay üretmiyor** | KK | **Geniş hâliyle geri çekildi:** ESRGAN bicubic'e karşı 4,2× lap-var, +8…+14 dB. Yalnız dar iddia kaldı: 1440p→4K geriliyor, üst üçte bir boş |
| **"SageAttention kurulu değil"** | — | **Bu raporlarda yok.** H4_FAZF_RAPOR.md:4 tersini ölçümle söylüyor: SageAttention **2.2.0 açık**, çekirdek `cuda` (`/workspace/.cache/sage_secim.json`) |

**Eskimiş satır uyarısı:** `kk_turbo_negatif_denetimi.md:90` hâlâ 0,750 sn'yi doğrulama diye anıyor,
`turbo_negatif_karari.md:230` hâlâ geri çekilmiş %61'i anıyor. İkisi de güncel dosyaların içindeki eski satırlar.

---

## 6. Bekleyen Kararlar ve A/B Koşu Planı
Kaynak: `h3_ab_plani/AB_KOSU_PLANI.md`, `h3_ab_plani/SAPMA_DUZELTME_ONERISI.md` — GM 13 Ara 10:01'de kilitledi

**Sabitler:** aynı prompt, aynı tohum, **480p, tek sahne, büyütme/RIFE yok**.
*"Varsayılan hiçbir koşuda kalıcı olarak değişmez — ölçmek değiştirmek değildir."*

**Kollar:** A=4 adım/CFG1/lightx2v açık/81 kare (taban) · B=6 · C=8 ·
**D=8, lightx2v KAPALI** (temiz LoRA ayırıcısı) · E=20 adım/CFG5/kapalı (**üst sınır, ayırıcı DEĞİL** —
üç değişken birden oynuyor) · **S = tek sahne 10 sn** (gerçek zincir sınırı, sıfırlama ölçümü) ·
**F = 41 kare** (klip uzunluğu / kare-indeksi birikmesi)

- **S önce koşar.** F'nin anlamı S'nin sonucuna bağlı. Asgari küme **S, A, C, D**;
  önce E kesilir, sonra B; **F asla kesilmez.** Yürütme sırası **A → F → D → (C) → (B) → (E)** —
  adım ekseni en sona, çünkü kısaltma zamansal sapmayı doğrudan hedefliyor, adım sayısı hedeflemiyor.
- **Klip uzunluğu 41, 49 değil** (Y1 maliyetlendirmesi): 10 sn 160 kaynak kare ister;
  49→4 klip/196 kare = **%23 israf**, 41→4 klip/164 = **%2 israf**. 41'in klip içi sapması da küçük
  (10,2 vs 13,5 puan), temiz kare oranı daha iyi (%85 vs %83), göreli diffusion maliyeti **0,82×**
  = bugünkü 81'den **%18 ucuz**. **F=57 yedekte** — S, solmanın sınırda taşındığını gösterirse.
- **Kısaltmanın getirisi oransal üstü:** 81→49 %40'lık bir kesinti ama ölçülen renk kaybının
  **~%85'ini** siliyor.
- **Kısa klibin ek yeri riski ÇÖZÜLDÜ, bekleyen değil:** RENK_GECIS klip uzunluğuyla değil
  **düzeltme büyüklüğüyle** ölçeklenmeli — bugün 26,5 puan / 16 kare = **1,66 puan/kare**;
  kural `gecis = clip(buyukluk/1,66, 4, 16)`. *"Kısa klibin '%33'ü geçişte' riski böylece
  kendiliğinden kalkıyor."* F tek 49 karelik klip, zincirlenmiyor ⇒ Kademe 1 kısaltmanın
  ek yeri maliyetini **ölçmüyor**; o Kademe 2.
- **Kademe 2 yalnız F, A'yı kare başına sapmada gerçekten yenerse koşar.** Eşikler veriden ÖNCE sabitlendi:
  sahne içi |Δort parlaklık| **>2,0 DN kalır** (gözlenen 0,71) · kare farkı **>13 kalır** (8,53) ·
  zamansal 2. türev **>7,5 kalır** (5,02) · **tek bir tekrarlı (<0,5) veya düşmüş kare = otomatik kalma**
  (0/600) · renk sınır basamağı sahne içi p99'u aşmamalı. **Varsayılan ancak Kademe 2 de geçerse değişir.**
- **Sınır sıfırlaması Faz F videosundan cevaplanamaz:** MAX_FRAMES=81 / SRC_FPS=16 → klip 5,06 sn,
  yani her sahne tek klip; tek sınır (k300→301) **sahne kesmesinin kendisi** ve S2, S1'in **3,26×**
  seviyesinde başlıyor (1066 vs 327) — 180→1111 sıçraması içerik, sıfırlama değil.
  **Kod argümanı (H3, `zincir.py:123`):** zincirlenen klip önceki klibin **son — yani en solmuş —
  karesinden** başlıyor ve `renk_esle` yeni klibi ona eşliyor ⇒ solma **taşınıyor, sıfırlanmıyor**;
  doğruysa klipleri kısaltmak rampayı çözmez. Kod argümanı, ölçüm değil; Kademe 2 sınıyor.

**Sapma düzeltme önerisi (H3) — UYGULANMADI, Y1 maliyet + Y2 risk onayı bekliyor:**
klip içi sürekli ters rampa, `onceki = frames` satırından **önce** uygulanır, böylece sonraki klip
düzeltilmiş kareden tohumlanır — tek müdahale, iki sorun. Dürüst sınırlar: **yanmış beyaz geri gelmez**
(%0,39→%7,03, doku 118→4; ters rampa "parlak ama boş" yerine "donuk ve boş" verir ⇒ clipped pikseller
dışlanmalı) · renk gürültüsü aynı **3,4×** katsayıyla ölçeklenir (float'ta, kodlamadan önce düzeltilmeli) ·
sapma **doğrusal değil** (Y1 segment başına −0,333/−0,554/−0,282/−0,631, **2,2× yayılım**) ⇒ video başına
ölçülmüş eğri şart · kasıtlı ışık değişimleri mevcut `_DEGISEN_ISIK` regex'iyle kapılanmalı ·
düzeltme oranı **~%75, %100 değil**. **Saati, çökmüş paneli, ağacı kurtaramaz — onlar geometri.**
*"Bu bir belirti örtme, kök çözüm değil. Rapor Mert'e böyle gitmeli."*

**Etiketli belirsizlikler:** H4'ün LoRA kanıtı **Wan 2.2 I2V** topluluk çalışması, bizim model
**2.1 T2V** — hipotez, yerleşik bulgu değil. Dönüm noktası yaklaşık. Yer hızı alt sınır.

**Parmak A/B kabul ölçütleri (KK, veriden önce sabit):** aynı tohum/prompt, yalnız el ifadesi farklı;
kol başına 10 el-görünür sahne; kareler 2/1/0 puanlanır; **ancak B'nin ortalaması A'yı ≥0,4 puan aşarsa
VE B'de daha az 0-puanlı klip varsa kabul**; beraberlik eklenmez demektir.
Maliyet 20 klip — **ayrı pod oturumu yok, sonraki planlı pod testine katlanacak.**

---

## 7. Faz F'de TEMİZ Çıkanlar (kayda değer)

- Bacaklar/ayaklar/ayakkabılar **300 kare boyunca kusursuz**, birbirini geçmesine rağmen
- Profilde yüz kimliği tutarlı; gömlek hiç kaybolmuyor
- **Tekrarlı/donmuş kare yok: 600'de 0**, medyan kare farkı 5,05 →
  **#274/#275 vetosu ilk kez gerçek 4K60 çıktıda doğrulandı**
- RIFE hayaleti/morph yok, ESRGAN halesi yok, genel titreme yok
- Sahne sınırı tek karelik sert kesme olarak ölçüldü (k300→301 farkı 70,06)
- ffprobe: `3840x2160`, `60/1` fps, 600 kare, video+ses `start_time=0`, 10,000 sn, 151 790 692 bayt

---

## 8. Açık PR'lar

| PR | Başlık | Durum |
|----|--------|-------|
| #278 | Yürüyen insana ayak sesi: parser etiketi, zemin tarifi, CLAP hedefi | ⚠️ KK itirazıyla geri gönderildi. Y2 onayladı ama takip şartı koştu (boşluk-normalize + etiket geri düşüş yönü). Head 8a09d0f. **MERGE EDİLMEDİ** |
| #277 | fix(kalite): pozlama kararlılığı pozitifi + Turbo'da ölü negatif işareti | ⏳ KK/Y2 onayı bekleniyor. Head b4f2ed4. **MERGE EDİLMEDİ** |

**Merge kuralı:** CI yeşil + draft değil + clean + KK ve Y2 onayı.
Onay PR sahibinden değil, **doğrudan KK/Y2'den** gelir.

---

## 9. Merge Edilen PR'lar (bugün)

| PR | Başlık | Merge (UTC) |
|----|--------|-------------|
| #310 | fix(ses): TTS çıktı seviyesi motor/profilden bağımsız eşitlenir (-18 LUFS) | 17:30 |
| #309 | feat(ses): uzun metinli ses A/B + tasarım referansına kalite kapısı | 17:15 |
| #308 | fix(ses): MUZIK_YOK kapısı (teslimde müzik ölçümü) + sahne-TTS otomatik bölme | 15:56 |
| #307 | fix(prompt): çizgili kumaş-kıvrım + yumruk ipucu (Faz J M3 takip) | 15:56 |
| #306 | feat(api): ses_profili alanı — ses profillerini sunucuya bağla (#303 takibi) | 15:56 |
| #304 | fix(lipsync): LatentSync yüz-kontrol örnekleme ölçekli (kare sayısına göre, kör nokta kapandı) | 04:31 |
| #302 | fix(sunucu): sunucu_baslat.sh kopya listesi dinamik glob'a çevrildi | 04:18 |
| #301 | feat(ses): müzik kurulumu (nohup kurulum.sh) + sahne TTS senkronu | 03:52 |
| #300 | feat(prompt): karakter kimlik kilidi + kıyafet/netlik/mekan gerçekçiliği (Faz J M2/M3/M4/M6) | 03:51 |
| #303 | feat(ses): Ses Çeşitliliği — ses_profilleri.py + --profil hook (ASMR DSP, LUFS ölçümü) | 03:31 |
| #299 | fix(kodlama): NVENC son kodlama preset isteği yok sayıyordu (Faz J Madde 4) | 03:17 |
| #298 | feat(prompt): çoklu zamanlanmış sahne başlığı (baslik_listesi) | 01:24 |
| #297 | feat(prompt): skeç [BASLIK:...] ayrıştırma + yüz/kimlik devamlılığı (Faz I Madde 3) | 00:57 |
| #296 | feat(ui): Format/Karakter LoRA/Fon Müziği/Başlık-Altyazı (Faz I Madde 4) | 00:47 |
| #295 | fix(ses): müzik aday süzgeci (telif aklama taraması) + OpenGameArt CC0 ayrıştırma düzeltmesi | 23:38 |
| #293 | feat(ses): fon müziği kütüphanesi (CC0) + 3 katmanlı ducking miksi (Faz I-1) | 23:24 |
| #294 | feat(shorts): kalın üst başlık + dinamik altyazı (viral shorts, Faz I Madde 2) | 23:23 |
| #291 | fix(kare+esrgan): tam 600 kare/10.000 sn kilidi + ESRGAN uzak plan yüz doğallığı | 22:30 |
| #290 | fix(prompt): yavaş yürüyüş isteği daraltıldı + kıyafet devamlılığı kök çakışma düzeltmesi | 22:30 |
| #289 | feat(ses): adım sesi gerçek ayak temas anlarına kilitli (Faz H-1) | 22:30 |
| #292 | fix(nag): NAG negatifi text_embedder projeksiyonundan geçirilmeden attn2'ye verildiği için P0 çökme | 22:30 |
| #288 | fix(ses): H4 ses seviyesi bulguları — hedef seviye, DC/rumble temizleme, kuyruk sıfırı yok (S3/S4/S6) | 20:24 |
| #287 | fix(sunucu): repo private olduğu için raw.githubusercontent.com yerine yerel klon + git pull --ff-only | 18:41 |
| #286 | fix(qc): ses içeriği denetlenmediyse 'geçti' sayma (vision/ses_bekleniyor düzeltmesi) | 14:42 |
| #285 | feat(nag): CFG-free negatif prompt desteği, NAG_ACIK=False varsayılan | 14:33 |
| #284 | fix(ses): sessizce geçen beş ses katmanını görünür kıl | 14:30 |
| #283 | fix(ses): MMAudio koşullandırmasını büyütme öncesi videodan al + fps normalize | 14:22 |
| #282 | fix(ses): sahne sesi sağlık kontrolü, ortanca RMS hedefi | 14:13 |
| #280 | 4K büyütme: ESRGAN x4plus + 0,75x küçültme (x4 batch=2) | 13:55 |
| #281 | 480p kaldırıldı, 3 kademe 720p/1080p/4K 60fps, varsayılan 1080p | 13:55 |
| #279 | CC0 ses efekti kütüphanesi (225 kategori, varsayılan kapalı) | 13:37 |
| #278 | Yürüyen insana ayak sesi: etiket, zemin tarifi, CLAP hedefi | 13:37 |
| #277 | fix(kalite): pozlama kararlılığı pozitifi + Turbo negatif uyarısı | 13:21 |
| #276 | perf(vram): pod boşta durdurulacaksa iş sonu Wan ısıtması yapılmaz (H4 B7) | 09:48 |
| #275 | fix(qc): kare tekrarı vetosu varsayılan açık (Faz F ölçümü: kapsam 0.0) | 09:32 |
| #274 | fix(qc): RIFE yedeği / 16 fps kare tekrarı P0 veto, iş başarılı dönmez | 05:10 |
| #273 | fix(shorts): 16→60 fps RIFE ile, minterpolate yalnız son çare | 04:47 |
| #272 | fix(60fps): RIFE düşerse iş uyarısı + rife_yedek, 1 yeniden deneme | 04:41 |
| #271 | fix(kodlama): crf 0 ara dosya NVENC'te gerçekten kayıpsız + ses 192k | 04:34 |
| #270 | feat(kalite): 3. kol engeli, insansı doğal hareket, köşe gölgesi | 04:20 |
| #269 | fix(ses): Faz F Görev 1 — CLAP döngüsü, 1 ek deneme, adım-ses senkronu | 04:20 |

Öncesi: #265, #266, #267, #268 (Seçenek A revert) — 03:08–04:02 arası.
**B7 düzeltmesi (#276):** her işten sonra ~81 sn (~0,013 $) boşa Wan yüklemesi kaldırıldı.

---

## 10. Pod Durumu

| Pod ID | Durum | Not |
|--------|-------|-----|
| 9sbx52knw2ird5 | ❌ EXITED | A40, CA-MTL-1, $0,59/saat. 08:47 açıldı, Faz F testi bitti, durduruldu. Çıktı kalıcı volume'de doğrulandı |
| nsfw56lzsbf8pd | ❌ EXITED | (12 Ara) ~$1,34 yanık — video /root/outputs (ephemeral) içindeydi, kayıp oldu |

**KRİTİK:** Çıktı dosyasının `/workspace/outputs/` (kalıcı volume) altında olduğu KANITLANMADAN pod durdurulmaz.

**Çıktılar:**
- Pod (kalıcı): `/workspace/outputs/wan_20261213_085326_5b9eff13_4k60_sesli_sfx.mp4`
- Proje: `/mnt/project-files/video/fazF/` — 4K ana video (151 MB), `fazF_1080p60_izleme.mp4` (12,5 MB),
  `H4_FAZF_RAPOR.md`, kareler + h1_ses / h3_ab_plani / h3_kol_teshis / h4_ses / kk_bulgu klasörleri

---

## 11. Ajanlar

| Ajan | Durum | Görev |
|------|-------|-------|
| GM (Genel Müdür) | 🟢 Aktif | Koordinasyon, A/B planını kilitledi |
| Y2 (Yönetici 2) | 🟢 Aktif | PR review, Turbo negatif karar listesi |
| KK (Kalite Kontrol) | 🟢 Aktif | 600 kare bulgu raporu, A/B kabul ölçütleri, kalite kapısı |
| H4 (Hata Ayıklayıcı 4) | 🟢 Aktif | Faz F pod raporu, ses teknik denetimi, NAG fizibilitesi |
| H3 (Hata Ayıklayıcı 3) | ⏸️ Girdi bekliyor | A/B koşu planı hazır, sapma düzeltme önerisi onay bekliyor |
| Ses efekti kütüphanesi | 🟢 Aktif | SFX kütüphanesi + otomatik eşleştirme (yeni thread, 09:58) |
| PR Merge (bu thread) | 🟢 Aktif | PR merge yönetimi, AGENT_STATUS.md |
| H1 | ⚪ Tamamlandı | Ses içerik/motor denetimi teslim; #278 takip PR'ı ona atandı |
| Y1 | ⚪ Tamamlandı | Faz F darboğaz analizi teslim |

---

## 12. Bekleyen İşler — Faz G

**Main HEAD:** 7f5e2b6 (#280 merge sonrası). Model kadrosu güncel: GM/KK/H4 Opus, diğerleri Sonnet (Mert 13:42 emri).

Merge edilenler: #277, #278, #279, #281, #280.
**Henüz açılmamış / bekleyen PR'lar:** H1 normalize → koşullandırma kaynağı → görünürlük; PR-G4 (H2, Kademe 1 zamanlama); H4 NAG (NAG_ACIK=False) + ses seviyesi.

**Pod kuralı:** Hepsi merge + CI yeşil olana kadar pod KAPALI ($0). Sonra tek pod: 720p A/B + NAG + final doğrulama.

**14:15 UTC:** #282 merge edildi (main e400030). #283 ve #284 #282 üstüne yığılı dallar, squash sonrası merge conflict veriyor; H1'in main'i dallara merge etmesi gerek (KK+Y2 onaylı idi, yeniden onay şart). #285 Y2 onaylı, CI yeşil, KK bekleniyor. #286 Mert'in listesinde yok, dokunulmadı.

**14:33 UTC:** #283, #284, #285 de main'e merge edildi (main d5064a0). #286 Mert'in merge listesinde yok — Y2 bir düzeltme istiyor (vision QC yanlış yerde, ses_bekleniyor kaynağı hatalı), H4 düzeltmeden dokunulmayacak. Faz G'nin H1/H2/H4 geri kalan PR'ları (normalize, koşullandırma kaynağı, görünürlük, Kademe 1 zamanlama) zaten #282-285 içinde kapandı — kalan: H2 PR-G4 (Kademe 1 zamanlama, ön-TTS kritik yoldan çıkar + ses üretimi paralel). Pod kapalı ($0), Mert "başla" demeden açılmayacak.

**14:42 UTC:** #286 de main'e merge edildi (main 0daf93a4). Mert'in listesindeki tüm PR'lar (#277-#286) kapandı. Faz G'de açık PR kalmadı; H2'nin Kademe 1 zamanlama PR'ı (PR-G4) henüz açılmadı. Pod kapalı ($0), Mert "başla" demeden açılmayacak.

**18:41 UTC:** Repo private yapıldı (Mert, 15:23). #287 main'e merge edildi (main 0557cbfd) — sunucu_baslat.sh artık GitHub raw URL yerine yerel klon kullanıyor (repo private olduğundan raw.githubusercontent.com 404 veriyordu), KK'nin git pull --ff-only eklemesiyle birlikte. Açık PR yok. Pod kapalı ($0).

**20:24 UTC:** #288 main'e merge edildi (main 4f1c0a1e). H4'ün S3/S4/S6 ses seviyesi düzeltmeleri (hedef seviyeye çıkarma, DC/rumble filtre, kuyrukta sıfır bırakmama) + Y2'nin sync /generate X-Warning bulgusu kapandı. Açık PR yok. Pod kapalı ($0).

## Faz G Final Doğrulama Testi (13 Ara 21:11 UTC)

Tüm Faz G PR'ları (#277-#288) main'de. Pod'da tek koşu ile final doğrulama yapıldı.

- **Video:** `/workspace/outputs/wan_20261213_203616_0e6c5aa7_4k60_sesli_sfx.mp4` (152,5 MB), 3840×2160, 60/1fps,
  602 kare / 10,034 s. Kök sebep not: 81 kare/16fps'in RIFE yuvarlaması — Faz G'den önce de var olan
  deterministik ~%0,33 fazla üretim, bu bir kusur değil.
- **Ses:** 192353 bps — hedef 192k ile tam uyumlu.
- ⚠️ **Bulgu (incelemede):** `qc.warning audio_level_off_target` -17,4 LUFS (hedef -16,0±1,0) — tolerans DIŞINDA
  ama QC PASS döndürmüş. H4 ve KK inceliyor; #288'in seviye düzeltmesinin bu ölçümde neden hedefi
  tutturmadığı netleşmedi, "hesap, ölçüm değil" değil — gerçek job QC çıktısı.
- **NAG A/B ölçümü:** ayrıca eklenecek, H4'ten sonuç bekleniyor.

Bitince pod durdurulacak (kalıcı volume'de dosya doğrulanmadan durdurulmayacak kuralı geçerli).

**22:30 UTC:** #292, #289, #290, #291 main'e merge edildi (sırayla, main HEAD 0e83f829). Faz H-1 (adım-ses senkron), prompt daraltma + kıyafet devamlılığı, 600 kare kilidi + ESRGAN yüz doğallığı, NAG P0 çökme düzeltmesi. **KK+Y2'nin standing uyarısı: bu dört PR'ın kusurları henüz KAPANMADI** — hepsi pod'da gerçek kare/NVENC/GOP ile doğrulanmadan "düzeltildi" denmeyecek: (a) #289 eşikleri (ENERJI_TABAN/GUVEN_TABAN) sentetik videoda doğrulandı, gerçek 4K karede değil; (b) #290 gerçek zamanlı yürüyüş + kıyafet sabitliği görsel teyit bekliyor; (c) #291 kare kilidi NVENC/B-frame/GOP ile pod'da denenmedi (test libx264 varsayılanı), ESRGAN antialias=False da ölçülmedi; (d) #292 sonrası önceki NAG A/B ölçümü geçersiz, yeniden koşulmalı. Açık PR yok. Pod kapalı ($0).

**23:24 UTC:** #294 ve #293 main'e merge edildi (main HEAD 3662d2b4). Faz I başladı: viral shorts başlık/altyazı (#294) ve fon müziği kütüphanesi + ducking miksi (#293). **Kapanmayan kusurlar (pod'da doğrulanmalı):** #294'ün kelime_zamanlari() gerçek ASR değil, karakter sayısına orantılı zaman paylaştırıyor — çok cümleli TTS'te kelime-altyazı kayması riski var; ALTYAZI_FONTS boşsa sessizce ffmpeg varsayılan fontuna düşüyor. #293'ün mix/ducking matematiği pod-ölçümsüz, yalnız sentetik testle doğrulandı. Açık PR yok. Pod kapalı ($0).

**23:38 UTC:** #295 main'e merge edildi (main HEAD 511c899c) — tools/ offline toplayıcıda telif aklama taraması (RISKLI_META genişletildi: audiobook/vinyl rip/field recording/featuring/copyright/remaster/bootleg/live) + OpenGameArt sayfa-içi CC0 doğrulaması (yalnız arama filtresine güvenmeden). Üretim yoluna dokunmuyor, offline araç. Açık PR yok. Pod kapalı ($0).

**00:47 UTC:** #296 main'e merge edildi (main HEAD 09dce567) — Faz I Madde 4, UI wiring (LoRA/fon müziği/başlık-altyazı alanları). #297 (BASLIK ayrıştırma + yüz devamlılığı, Madde 3) main'e rebase edildi, yeni head b333c7aa, CI tekrar koşuyor, merge sırada.

**00:57 UTC:** #297 main'e merge edildi (main HEAD 8ed424d1). #298 (çoklu zamanlanmış başlık, #297'ye bağımlı) CI tamamlanması bekleniyor, Y2 onaylı, merge sırada.

**01:24 UTC:** #298 main'e merge edildi (main HEAD 1671a38a) — çoklu zamanlanmış sahne başlığı (baslik_listesi), #297'nin scene_titles alanına savunmacı bağlı. Faz I'in tüm PR'ları (#293-#298) kapandı. Açık PR yok. Pod kapalı ($0). Y2'nin küçük notu: baslik_listesi 0-60sn doğrulaması aslında 0-30sn (video süre tavanı) olmalı — şu an zararsız (duration zaten 30sn'de sınırlı) ama ileride duration tavanı değişirse sessiz 400 kaynağı olabilir.

**03:31 UTC:** Faz J başladı. #299 (NVENC preset bug fix) ve #303 (ses profilleri/çeşitliliği) main'e merge edildi (main HEAD 5d3582da). #300 (kimlik kilidi, KK'nin önek_uygula dedup bulgusu düzeltildi, yeniden review bekliyor), #301 (müzik kurulumu + sahne TTS senkron), #302 (sunucu_baslat.sh glob refactor) sırada — **KRİTİK: #301 önce, #302 sonra merge edilecek, sonrasında sunucu_baslat.sh'de hem glob mekanizması hem nohup kurulum.sh satırının birlikte durduğu elle doğrulanacak** (Y2+KK ortak uyarısı, aksi halde sessiz kayıp riski).

**03:52 UTC:** #300 ve #301 main'e merge edildi (main HEAD dacea00c). #302 (sunucu_baslat.sh glob refactor) sırada — #301'den SONRA merge edilecek, CI tamamlanıyor. Merge sonrası sunucu_baslat.sh'de glob mekanizması + nohup kurulum.sh satırının birlikte durduğu elle doğrulanacak (KK+Y2 ortak uyarısı). #305 (Ses Tınısı UI) kasıtlı olarak kırmızı, merge EDİLMEYECEK — backend ses_profili alanı eklenene kadar.

**04:18 UTC:** #302 main'e merge edildi (main HEAD 822c5262). #301/#302 çakışması H4 tarafından çözüldü; elle doğruladım: sunucu_baslat.sh'de glob mekanizması (satır 160, 182) VE #301'in nohup müzik kurulum.sh satırı (satır 204) ikisi de duruyor, eski manuel dosya listesi kalıntısı yok. Faz J'nin kalan açık PR'ı yok. #305 (Ses Tınısı UI) merge EDİLMİYOR — backend ses_profili alanı server_main.py'ye eklenene kadar. Pod kapalı ($0).

**04:31 UTC:** #304 main'e merge edildi (main HEAD f0761243). Faz J TAMAMLANDI (#299-#304): NVENC preset, kimlik kilidi+kıyafet/netlik/mekan, müzik kurulumu+TTS senkron, sunucu_baslat.sh glob, ses profilleri/çeşitliliği, LatentSync örnekleme kör noktası. #305 (Ses Tınısı UI) bilerek merge edilmedi — backend ses_profili alanı server_main.py'ye eklenene kadar bekliyor. Açık PR yok. Pod kapalı ($0).

**05:46 UTC — Mert uyudu, gece boyu devam:** #306 (ses_profili API alanı, #303 takibi) Y2 onaylı (iki kez teyit), CI yeşil ve clean (head 2d48ef91). KK'nin doğrudan onayı bekleniyor, gelince merge edilecek. #305 (Ses Tınısı UI) #306'ya bağımlı — #306 merge olunca main'e senkronlanıp CI'ı yeniden koşturulacak, sonra o da KK+Y2 onayıyla merge edilecek. Sıra: önce #306, sonra #305. Faz J tamamlanmıştı (#299-#304), bu ikisi Faz J'nin #305 takip işi.

**15:56 UTC:** #306, #307, #308 main'e merge edildi (main HEAD b31a5b42). #306 ile #305 (Ses Tınısı UI) artık serbest — main'e senkronlanıp CI'ı tekrar koşturulacak. KK onayları bu üçü için GitHub PR review'ı üzerinden doğrudan geldi (Mert-Keskin3444444 hesabı altında, "KK incelemesi"/"ONAY" başlıklı). Açık PR: yalnız #305 (bekliyor). Pod ob9klecw38pgvp 18:45-18:56 arası açıktı (GM'in işleri için), 18:56'da durduruldu (EXITED), /workspace/outputs doğrulandı. Şu an pod kapalı ($0).

**17:15 UTC:** #309 main'e merge edildi (main HEAD b1af5881) — uzun metinli ses A/B aracı + tasarım referansı kalite kapısı, üretim yoluna dokunmuyor. #310 (TTS çıktı seviyesi eşitleme -18 LUFS) Y2 onaylı, CI koşuyor, KK bekleniyor. Pod kapalı ($0).

**17:42 UTC — Faz K başladı:** #310 main'e merge edildi (main HEAD 8ba8c174). #311 (ZINCIR_HAM_SAKLA debug aracı, Y2 onaylı), #312 (Faz K M1-4: kıyafet normalizasyonu, kare-0 netlik, el bulanıklığı, kimlik uyarısı, KK+Y2 onaylı) CI'da, merge sırada.

**#314 RET (önemli, kayda değer):** #314 (RIFE yedek genelleme + varsayılan 4.26-heavy) ilk turda Y2 tarafından onaylanmıştı, ama KK'nin GitHub review'ı gerçek bir çelişkiyi ortaya çıkardı: faz_j.md'de "RIFE 4.26-heavy A/B SONUÇ (14 Ara 15:53): GEÇİLMESİN" kaydı var — Y1'in pod ölçümü netlik/ghosting farkının ölçüm gürültüsü altında (%0.1) kaldığını, süresinin ~3x+ arttığını gösterdi. Y2 bu ölçümden habersiz onay vermişti (sandbox'ta erişimi yoktu), KK'nin uyarısı üzerine onayını GERİ ÇEKTİ. Karar: yedek-genelleştirme kısmı (model_yukle genel düşme) sağlam, tutulacak; VARSAYILAN_MODEL "4.26"da KALACAK, "4.26-heavy"ye çekilmeyecek. H4'ten düzeltme/yeniden gönderme bekleniyor. **Ders: Y2'nin onayı projenin diğer bulgu kayıtlarıyla (faz_j.md, faz_k.md vb.) çapraz kontrol edilmeden mutlak sayılmamalı — bu sefer KK'nin bağımsız kontrolü yanlış onayı yakaladı.**

**18:00 UTC:** #313 main'e merge edildi (Faz K Madde 5 — sahne geçiş SFX, whoosh/gürültü süpürmesi, gerçek ffmpeg uçtan uca testle doğrulandı, GPU-boşaltma optimizasyonu ~100sn tasarruf). KK+Y2 onaylı, CI yeşildi, mergeable_state=clean. #311 (ZINCIR_HAM_SAKLA, Y2 onaylı, KK bekleniyor, CI ok=2) ve #312 (Faz K M1-4, KK ONAY verdi — bloklayıcı olmayan regex notu: chin\w*/beard\w* kelime sınırı önerisi — CI tamamlanıyor) sırada. #315 (enerjik komedi ses profilleri, Y2 onaylı) CI henüz tamamlanmadı, KK incelemesi bekleniyor. #314 hâlâ RET durumunda, H4'ten düzeltme bekleniyor.

**18:12 UTC:** #312 main'e merge edildi (Faz K Madde 1-4 — kıyafet normalizasyonu, kare-0 netlik, el bulanıklığı, zayıf kimlik uyarısı). KK ONAY (bloklayıcı olmayan takip notu: chin\w*/beard\w* regex'leri kelime sınırlı yapılmalı, H3'e iletilecek), Y2 onaylı, CI yeşil. #311 (ZINCIR_HAM_SAKLA, CI yeşil) ve #315 (enerjik komedi ses profilleri, CI koşuyor) KK'nin doğrudan incelemesini bekliyor. #314 (RIFE fallback genelleme, VARSAYILAN_MODEL "4.26"da düzeltildi) CI yeşil/clean, KK'nin YENİ head üzerinde yeniden review'ı bekleniyor (eski RET düzeltilen sürüme ait değil).

**18:33 UTC:** #311 main'e merge edildi (ZINCIR_HAM_SAKLA=1 debug aracı, B4 takibi, H4 — varsayılan kapalı, bit-identical davranış korunuyor, pod/GPU gerektirmiyor). KK+Y2 ONAY. #314 (RIFE yedek-düşme genelleme, VARSAYILAN_MODEL "4.26"da düzeltildi) ve #315 (enerjik komedi ses profilleri, Faz K M6) ikisi de KK+Y2 ONAY aldı, CI'da (sık rebase nedeniyle head sürekli değişiyor, 409 ile bir merge denemesi geri döndü, yeniden deneniyor). Faz K'nın 5 PR'ından 3'ü (#310,#312,#313) + #311 main'de; yalnız #314/#315 kaldı.

**18:48 UTC:** #314 main'e merge edildi (RIFE yedek-düşme genelleme, VARSAYILAN_MODEL "4.26"da korunuyor — KK'nin ilk RET'inden sonra H4 düzeltti, KK ikinci turda ONAY verdi). Faz K'nın yalnız #315 (enerjik komedi ses profilleri) kaldı, KK+Y2 ONAY verdi, CI doğrulanıyor (rebase/drift-sync nedeniyle head sık değişiyor).

**20:50 UTC — FAZ K HAZIR:** #315 main'e merge edildi (enerjik komedi anlatıcı ses profilleri, Faz K Madde 6 — CI'ı takılmıştı, Mert manuel re-trigger etti, yeşil oldu, merge edildi). Faz K'nın 6 PR'ının (#310,#311,#312,#313,#314,#315) HEPSİ main'de, hepsi KK+Y2 onaylı. Açık PR kalmadı.

**2026-12-17 10:41 UTC:** #305 main'e merge edildi (Ses Tınısı UI chip seçici — ses_profili alanı, H3). Backend bağımlılığı (#306'nın ses_profili alanı) Faz K'dan önce main'e girmişti, PR artık mergeable'dı. KK+Y2 ONAY (bloklayıcı olmayan not: #315'in enerjik_erkek/enerjik_kadin profilleri chip listesinde yok, istenirse ayrı takip PR'ı). CI yeşildi. Açık PR kalmadı.
