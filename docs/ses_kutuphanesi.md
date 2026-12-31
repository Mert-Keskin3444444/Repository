# Hazır ses efekti kütüphanesi ve otomatik eşleştirme

Üretim motorları (MMAudio / AudioLDM2 / Stable Audio) bazen işe yarar ses üretmiyor.
13 Aralık Faz F testinde sahne 1'de ayak sesi hiç istenmedi, sahne 2'nin üretimi
neredeyse sessiz çıktı ve karıştırıcı o sessizliği kendi RMS'ine bölerek tam seviyeye
yükseltti. Bu kütüphane o boşluğun **tabanıdır**: lisansı belgelenmiş hazır
kayıtlardan sahneye uygun olanı seçer. Üretim yolunu kaldırmaz.

## Lisans kuralı

Yalnızca **kaynağın kendi üst verisinde açıkça CC0 / kamu malı** yazan dosyalar
alınır. Lisansı belirsiz, eksik ya da başka bir CC türü olan dosya indirilmez.
Lisans üç kez denetlenir: kaynak sorgusunda süzgeç, indirmeden önce
`topla._lisans_kodu`, çalışma anında `Katalog.yukle`.

| Kaynak | Lisans | Durum |
|---|---|---|
| Internet Archive (yalnız CC0 / kamu malı beyanlı öğeler) | CC0-1.0 / PDM-1.0 | Birincil: gerçek dünya alan kayıtları burada (radio aporee gibi, kayıtçı adı belli). |
| nyuuzyou/OpenGameArt-CC0 (Sound_Effect paketleri) | CC0-1.0 | Birincil: ~1.700 dosya, oyun/darbe/UI/ayak sesi. |
| Hugging Face CC0 ses dataset'leri | CC0-1.0 | Dar: oyun/UI/vurmalı ağırlıklı. Lisans `cardData.license`'tan doğrulanır. |
| Wikimedia Commons (yalnız CC0 / kamu malı) | CC0-1.0 | Verimi düşük (sorgu başına 1-2 klip). |
| OpenGameArt sitesi (CC0 süzgeci) | CC0-1.0 | oga_dump'a göre yavaş, yedek. |
| Kendi kayıtlarımız | `kendi` | Serbest. |
| **Freesound** | CC0 (sesler) | **KULLANILMIYOR** — Mert üyelik/API anahtarı vermiyor (2026-12-13). Kod yolu kaldırıldı. |
| **USC Optical Sound Effects (Gold / Red Tape, archive.org)** | CC0 yazıyor | **ALINMAZ.** Eski Hollywood stüdyo sesleri; CC0 etiketini koyan kişi hak sahibi değil, kayıtlar Freesound'da da yayınlanmış (2026-12-24). |
| **BBC Sound Effects (RemArc)** | — | **ALINMAZ.** Ticari kullanıma kapalı. |
| Pixabay, Mixkit, ZapSplat | kendi lisansları | Alınmaz: CC0 değil, yeniden dağıtım kısıtlı / atıf yükümlülüğü. |
| Sonniss GDC bundle | Sonniss royalty-free | 2. kademe, varsayılan KAPALI (`MERT_SFX_KUTUPHANE_KADEME2=1`). |

### CC0 ile PDM farkı (önemli) — GM'nin 3 şartlı kararı

**CC0 bir hak feragatidir** (hak sahibinin kendi beyanı). **Public Domain Mark (PDM)**
ise çoğunlukla **üçüncü kişinin** "bu zaten kamuya ait" beyanıdır; Internet Archive'da
bunu genelde yükleyen koyar, yükleyen hak sahibi olmayabilir.

KK (10:39) PDM'yi varsayılan dışla dedi: ticari üründe yanlış etiketli tek klip geri
alınamaz bir talep riski taşır. GM (13:14) bunu ölçümle (PDM kapalıyken Archive.org
10 sorguda 368→156 dosyaya düşüyor) üç şartla **varsayılan AÇIK**'a çevirdi:

1. PDM klipleri kataloğa `yukleyen` + `beyan` (ham lisans metni) alanlarıyla girer —
   bu ikisi okunamayan öğe PDM olarak da kataloğa **girmez** (`archive_ara`).
2. PDM klipleri ayrıca `pdm_manifest.json`'a yazılır. Repodaki ortam sesleri ayrı klasördedir; oradaki PDM
   kayıtları `video/ortam/araba.opus`, `video/ortam/ari.opus`, `video/ortam/ates.opus`, `video/ortam/gar.opus`, `video/ortam/kent.opus`, `video/ortam/kiyi.opus`, `video/ortam/saat.opus`, `video/ortam/su.opus`, `video/ortam/sualti.opus` ve `video/ortam/zil.opus`. Kaldırmak için dosyayı ve
   `video/ortam/katalog.json` satırını silmek yeter, sahne o ses olmadan sürer.
   Ayak sesleri de PDM'dir: `video/ortam/ayak/` içindeki beş kayıt ve kendi `katalog.json`'ı; satırı silinen zemin sessiz kalır.
   Olay seslerinden (`video/ortam/olay/`) kapının çarpması, balta ve örs vuruşu, kedi, köpek, yavru kuş ve çan da PDM'dir; taş, çatlak, cam, seramik ve metal CC0'dır. Satırı silinen olay sessiz kalır.
   Kedi, köpek, yavru kuş, çan ve metal yalnız anlatıcı o sesten söz edince, sözün ardında çalar (`video/otonom_anlatilan.py`).
   Çöken taş yapı (`yikim`) ile çalınan çan (`can` kulede, `el_cani` elde ve teknede) metinden tanınır. Çöküntünün dibindeki uğultu PDM bir bina yıkımı, taşları CC0'dır; el çanı aynı kilise çanının 2,2 kat hızlısıdır.
3. `python tools/ses_kutuphanesi/topla.py --cikti <dizin> --pdm-temizle` tek komutla
   PDM kliplerini katalogdan ve diskten çıkarır — KK'nin önerdiği davranışa dönüş.

`MERT_SFX_PDM=0` ile toplama anında PDM hiç kabul edilmez (KK'nin eski varsayılanı).
CC0 hiçbir koşulda etkilenmez, her zaman kabul edilir. İkisi kataloğa **ayrı
kodlarla** (`CC0-1.0`, `PDM-1.0`) yazılır.

Freesound'un **sesleri** CC0'dır, ama Freesound **API'sinin** şartları API'nin ticari
kullanımını kısıtlar. Bu yüzden toplama **tek seferlik ve çevrimdışıdır**: üründe
canlı Freesound API çağrısı yoktur, çalışma anında yalnız yerel dosyalar okunur.
Hız sınırına (60 istek/dk, 2000 istek/gün) `topla.HizFreni` uyar.

Her klip için kataloğa **kaynak URL + kaynak id + lisans** yazılır. Bu üçlüsü
eksik olan klibi çalışma anı yükleyicisi reddeder (denetim izi zorunlu).

## Kurulum

```bash
# 1) Topla (tek seferlik, çevrimdışı; kesintide kaldığı yerden devam eder)
for K in archive hf commons opengameart; do
  python tools/ses_kutuphanesi/topla.py --cikti /workspace/sfx_kutuphane \
      --kaynak "$K" --toplam 5100
done

# 2) Ölç + gömme indeksi üret (GPU'da hızlı)
python tools/ses_kutuphanesi/indeksle.py --dizin /workspace/sfx_kutuphane

# 3) Eşiği ÖLÇÜMLE belirle, sonucu ses_kutuphanesi.VARSAYILAN_ESIK'e işle
python tools/ses_kutuphanesi/kalibre.py --dizin /workspace/sfx_kutuphane \
    --rapor /mnt/project-files/ses_kutuphanesi/ESIK_KALIBRASYON.md
```

Depolama: 48 kHz 16-bit FLAC, ~5.100 klip ≈ 3,2 GB. Gömme indeksi ~10 MB.

## Taksonomi

`tools/ses_kutuphanesi/taksonomi.py`: 225 kategori, hedef adetlerle. Kategori adları
`mert_engine.prompt.parser.SFX_KEYWORDS` kanonik adlarıyla aynıdır (var olduğu
yerde), böylece parser'ın verdiği ad doğrudan kategoriye düşer. Parser'ın henüz
üretemediği kategorilere (nefes, havuz, oda tonu, yüzey bazlı ayak sesleri…)
serbest-kelime CLAP eşleşmesiyle ulaşılır; parser taksonomisini genişletmek ayrı
iştir.

Tipler: `ortam` (döngülenen yatak), `nokta` (tek olay), `dongu` (tekrar eden
hareket; olay penceresi boyunca döngülenir).

## Eşleştirme

1. Parser kanonik kategoriyi verdiyse **kategori otoritedir**: arama o kategoriyle
   sınırlanır ve CLAP yalnız içinden en uygununu **sıralar, veto etmez**. Aksi hâlde
   "sahnede yürüyen adam var ama CLAP bizim İngilizce tarifimizi beğenmedi" diye
   ayak sesi hiç konmazdı — Faz F'deki boşluğun aynısı. Kategori içi uyum
   `MERT_SFX_KUTUPHANE_KATEGORI_TABAN` altındaysa `KUT_ZAYIF_KATEGORI` uyarısı yazılır.
2. Kategori yoksa tarif metni CLAP ile gömülür, katalog matrisiyle tek çarpımda
   kosinüs alınır. **Eşiğin altı vetodur**: alakasız klip videoya girmez.
3. Seçim `argmax` değil **tohumlu top-k**: en iyiden 0,05'ten fazla kopmayanlar
   havuza girer, tohumla biri seçilir. Aynı tarif her videoda aynı sesi vermez,
   aynı tohum aynı sonucu verir.
4. Seviye klibin **ölçülmüş** LUFS'undan hedefe getirilir; yükseltme 12 dB ile
   sınırlıdır ve LUFS'u olmayan/ölçülemeyen klip kullanılmaz (tahmin yok).
5. `ortam`/`dongu` eşit güçlü çapraz geçişle sahne süresine döngülenir (kosinüs
   rampası; doğrusal rampa korelasyonsuz seste dikişte −3 dB çukur bırakır).

## Sessiz hata yok

Her başarısızlık yolu **ayrı kodla** bildirilir, çünkü üçünün çözümü farklıdır:

| Kod | Anlamı | Çözüm |
|---|---|---|
| `KUT_KATALOG_YOK` | katalog.json yok/okunamadı | topla.py + indeksle.py koş |
| `KUT_KATALOG_BOS` | katalog var, tüm kayıtlar elendi | eleme sebeplerine bak (lisans/dosya/sessiz) |
| `KUT_GOMME_YOK` | gomme.npy yok ya da katalogla uyumsuz | indeksle.py yeniden koş |
| `KUT_CLAP_YOK` | CLAP modeli yüklenemedi | HF erişimi / disk |
| `KUT_ESIK_ALTI` | en iyi eşleşme eşiğin altında | kategoriye klip ekle |
| `KUT_ADAY_YOK` | kategori/tip süzgecinden klip çıkmadı | kategori boşluğu, topla.py |
| `KUT_ZAYIF_KATEGORI` | kategori otorite ama içi tarife zayıf uyuyor | kategori kalitesi düşük |
| `KUT_KLIP_OKUNAMADI` | dosya ffmpeg ile çözülemedi | dosya bozuk |
| `KUT_LUFS_OLCULEMEDI` | LUFS ne katalogda var ne ölçülebildi | indeksle.py |

`Kutuphane.yukle_yumusak()` kütüphane olmadan da çalışmaya izin verir, ama sebebi
her zaman kodlu bir uyarı olarak döndürür. Uyarılar `kut.uyarilar` listesindedir ve
işin (job) uyarılarına yazılmalıdır.

## Henüz yapılmadı

* Eşik sayısı (`VARSAYILAN_ESIK = 0.15`) **kalibre edilmedi**; `kalibre.py` gerçek
  katalog üzerinde koşunca gelecek sayıyla değişecek.
* `sfx_miks.MOTORLAR` kaydına bağlanması ayrı küçük PR (sfx_miks.py dosya kilidi).
* Kütüphane öncelikli mi yedek mi olacağı ölçümle kararlaştırılacak: aynı sahneler
  üzerinde üç kol (yalnız MMAudio / yalnız kütüphane / MMAudio + eksikte kütüphane
  tabanı), ölçüt ses QC'sinin CLAP skorları.
