# Günlük otomatik yayın hattı — kurulum

Hat: bitmiş bölüm mp4 → başlık/açıklama/etiket → kuyruk → (onay) → YouTube / TikTok / Instagram.
Kanal başına ayar: `video/yayin/kanallar/<kanal>.json` (şu an `son_fener`, `keko`).

## Video silinmez kuralı
Hat hiçbir videoyu silmez, taşımaz, üstüne yazmaz (yükleme sonrası temizlik adımı yok; testle korunuyor:
`tests/test_yayin_silme_yok.py`). Instagram için dosya yalnızca kopyalanır; aynı adlı farklı video varsa hata verir.
`yukle_komutu` kullanırsan kopyalayan komut seç (`rclone copy`), taşıyan/silen (`move`, `sync`) seçme.
Instagram için videolar Runpod pod'undan servis edilecekse: pod'u hat kapatmaz, zamanlayıcı da yok. Tüm yüklemeler bitince
pod'u Mert'in onayıyla yalnızca **durdurulur** (disk ve /workspace silinmez, `delete-pod` kullanılmaz).

## Pod kapanınca silinme (kalıcılık)
Pod yeniden başlayınca kök disk (`/root`, `/tmp`) silinir, `/workspace` kalır. Bu yüzden `/workspace` varsa hat kuyruğu
`/workspace/yayin/kuyruk.json`, jetonları `/workspace/.mert_yayin/` altına yazar (kök diske hiçbir şey yazmaz; `dogrula` dışarıda kalan yolu uyarır).
Bölüm klasörü de `/workspace` altında olmalı (`bolum_klasoru`). Ayrıca `tara`/`ekle` her videoyu ikinci kopya olarak
`/mnt/project-files/yayin/<kanal>/` içine koyar (`yedek_dizin`, boş = kapalı). Kopyalar eski dosyanın üstüne yazmaz.

## Hesapsız hazırlık (bitti, test edildi)
```
python3 video/yayinla.py kanallar
python3 video/yayinla.py dogrula --kanal son_fener
python3 video/yayinla.py tara --kanal son_fener      # bitmiş bölümleri kuyruğa alır
python3 video/yayinla.py calistir --dry-run          # hiçbir istek gitmez, ne olacağını gösterir
python3 -m pytest tests/test_yayin.py
```
Varsayılan `"onay": true`: video kuyruğa girer, sen `onayla <id>` demeden hiçbir yere gitmez.
Tam otomatik için kanal dosyasında `"onay": false`.

## Günlük akış
1. Bölüm üretilir (`otonom_bolum.py`). 2. `tara` kuyruğa ekler, saat = kanalın `saat` ayarı.
3. `liste` ile bak, `onayla <id>` de. 4. cron (`zamanla --kanal X` satırı verir) 15 dk'da bir `calistir` çalıştırır.
Cron satırını kendin kurarsın; Runpod pod'una zamanlayıcı/otomatik kapanma eklenmedi.

## Hesap bağlama (EN SON ADIM — şifre vermezsin)
Jetonlar depoya girmez: `~/.mert_yayin/<kanal>/` (dosya izni 600).

**YouTube** (kanal başına bir kez)
1. console.cloud.google.com → yeni proje → "YouTube Data API v3" etkinleştir.
2. OAuth onay ekranı → Harici, kendini "test kullanıcısı" ekle. Kimlik bilgileri → OAuth istemcisi → "Masaüstü uygulaması".
3. `YOUTUBE_CLIENT_ID` ve `YOUTUBE_CLIENT_SECRET` ortam değişkenlerine yaz.
4. `python3 video/yayinla.py kimlik giris youtube --kanal son_fener` → verdiği adresi tarayıcıda aç, doğru kanalı seç, izin ver.

**TikTok**
1. developers.tiktok.com → uygulama oluştur → "Content Posting API" ekle, kapsamlar: `video.upload`, `video.publish`.
2. Redirect URI olarak uygulama panelinde kayıtlı adresi ekle; `TIKTOK_CLIENT_KEY` / `TIKTOK_CLIENT_SECRET` ayarla.
3. `... kimlik giris tiktok --kanal son_fener --elle --yonlendirme <kayıtlı adres>` → izin ver → açılan adresin tamamını yapıştır.

**Instagram** (Business/Creator hesap gerekir)
1. developers.facebook.com → uygulama → "Instagram API with Instagram Login" → hesabı ekle → "Generate token".
2. `... kimlik instagram --kanal son_fener` → jeton (gizli girilir) + Instagram kullanıcı ID.
3. Kanal dosyasında `"acik": true`, `video_url_taban` ve (`kopya_dizin` ya da `yukle_komutu`) doldur.

## Platform kısıtları (dürüst özet)
- **YouTube:** doğrulanmamış (denetimsiz) API projesinde `videos.insert` günde ~100 çağrıyla sınırlı; günde 1-3 video için yeter.
  Denetimsiz projelerde yüklenen videolar kilitli (private) kalabilir: kamuya açık yayın için Google'ın API denetimi gerekir.
  Hat videoyu `private + publishAt` ile yükler; denetim yoksa Studio'dan elle "Herkese açık" yapman gerekebilir.
- **TikTok:** denetimsiz uygulamada doğrudan paylaşım yalnızca `SELF_ONLY` (sadece sen). Bu yüzden varsayılan `taslak`:
  video TikTok uygulamasının gelen kutusuna düşer, "Yayınla"ya sen basarsın. Tam otomatik herkese açık paylaşım TikTok uygulama denetimi ister (günler-haftalar sürebilir, garanti yok).
- **Instagram:** video dosyası yüklenmez, Instagram onu **herkese açık bir URL'den** çeker (Instagram Login yönteminde resumable upload yok).
  Videoyu bir yere (örn. Cloudflare R2 / S3 / kendi sunucun) koymak gerekir. Hesap Business/Creator olmalı. API'nin günlük paylaşım sınırı var (günde 1-3 video için sorun değil).
  Uygulamada senin hesabın geliştirici/test rolündeyse Meta'nın uygulama incelemesi olmadan çalışır (güncel kuralı Meta panelinden doğrula).
- Başlık/açıklama/etiketi hat üretir; tema `youtube.json`'dan gelir, yoksa dosya adından. Platform sınırları kodda uygulanır (YT başlık 100, Instagram 30 hashtag).
- Henüz gerçek hesapla denenmedi; yalnızca birim testi + `--dry-run`.
