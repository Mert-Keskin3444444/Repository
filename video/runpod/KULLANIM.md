# RunPod video sistemi: nasıl kullanılır

Her şey kalıcı ağ diskinde (`/workspace`, 150 GB, CA-MTL-1). Pod durdurulsa da modeller ve kurulum silinmez.

## Açma / kapama
- **Açmak:** runpod.io → Pods → `video-uretici` → **Start**. (GPU doluysa başlamaz; biraz sonra tekrar deneyin.)
- **Kapatmak:** işiniz bitince **Stop**. Pod kapalıyken sadece disk ücreti işler.
- Claude'a "pod'u aç / kapat" demeniz de yeterli.

## En kolayı: tarayıcı arayüzü (Video Stüdyosu)
```bash
source /workspace/video/ortam.sh && arayuz     # ya da: bash /workspace/video/arayuz.sh
```
Sonra RunPod → pod → **Connect → HTTP Service [Port 7860]**. Giriş: kullanıcı adı `mert`, şifre komutun çıktısında
(ilk açılışta rastgele üretilir, `/workspace/video/.arayuz_sifre` dosyasında durur).

- **Yazıdan video:** açıklamayı yaz (Türkçe kısa fikir yazıp **✨ Fikrimi geliştir**'e basarsan ayrıntılı İngilizce prompta çevrilir), boyutu (yatay / dikey Shorts) ve kaliteyi (16 fps, 32 fps, 1080p 60 fps) seç, **Video üret**.
  İsteğe bağlı: Türkçe seslendirme metni, kendi ses kaydın (ses klonlama), dudak senkronu.
- **Konuşan yüz:** yüz videosu + ses dosyası ya da metin → dudakları sese uyan video.
- **Geçmiş:** son 30 video; oynat, indir.

Model ilk açılışta arkada bir kez yüklenir (sayfanın üstünde durum yazar); bu sırada gönderilen istek sıraya girer.
Güvenlik ve tasarruf: arayüz şifresiz açılmaz (`STUDYO_SIFRE` yoksa durur); son işten 20 dk sonra pod kendini **Stop** eder (`STUDYO_BOSTA_DK=0` ile kapatılır, disk silinmez).
Hızlı 4 adım modunda "İstenmeyenler" kutusu etkisizdir (guidance 1.0).
Aynı anda tek video üretilir. GPU'suz bilgisayarda denemek için: `STUDYO_DEMO=1 python video/runpod/app.py` (sahte video, aynı akış).

## Komut satırı (Connect → Web Terminal veya Jupyter terminali)
```bash
source /workspace/video/ortam.sh

# 1) Metinden video (Wan2.1-14B, 720p, ~5 sn)
video --prompt "A red fox running through a snowy forest at sunrise, cinematic" --resolution 720p
#    Türkçe kısa fikirden otomatik ayrıntılı prompt (CPU'da, VRAM kullanmaz)
video --gelistir --prompt "karda koşan kırmızı tilki"

# 2) Türkçe seslendirme. Hazır ses:
seslendir --text "Merhaba, bu bir deneme videosu." --out outputs/ses.wav
#    Kendi sesinizle (bir kez 20-30 sn kayıt verin, sonra adıyla kullanın; ayrıntı: SES_KLONLAMA.md)
seslendir --ref kaydim.m4a --kaydet mert
seslendir --ses mert --text "Merhaba, bu benim sesim." --out outputs/ses.wav

# 3) Dudak senkronu (LatentSync 1.6): konuşan yüz videosu + ses
dudak outputs/yuz.mp4 outputs/ses.wav outputs/konusan.mp4

# 4) Akıcılaştırma (RIFE): 16 fps -> 32 fps, ya da --fps 60 ile tam 60 fps (kare atma/takılma yok)
akicilastir --video outputs/video.mp4 --multi 2
akicilastir --video outputs/video.mp4 --fps 60          # --model 4.25 | 4.26-heavy (varsayılan 4.26)

# 5) YouTube Shorts (9:16, 1080x1920, otomatik Türkçe altyazı, en fazla 60 sn)
shorts outputs/a.mp4 outputs/b.mp4 --baslik "Bunu biliyor muydun?"
#    seslendirme + müzik + 1080p60 tek seferde:
shorts outputs/a.mp4 --seslendir "Bugün size ilginç bir bilgi anlatacağım." --muzik muzik.mp3 --hd

# 1080p + 60 fps: hd60 (Real-ESRGAN, hızlı) ya da hd60s (SeedVR2, maksimum kalite, en yavaş; önce bir kez: bash seedvr2_kurulum.sh, bkz. SEEDVR2.md)
hd60s --video outputs/video.mp4

# Hızlı/hafif yedek model: CogVideoX-2B
video --model cogvideox2b --prompt "..."
```
### Shorts ayarları
| Ayar | Ne işe yarar |
|---|---|
| `--mod blur/kirp/pad` | Yatay videoyu dikeye çevirme: bulanık arka plan (varsayılan), ortadan kırpma, siyah bant |
| `--gecis 0.3` | Klipler arası yumuşak geçiş (sn). `0` = düz kesme |
| `--ses dosya.wav` / `--seslendir "metin"` | Hazır seslendirme ya da Chatterbox ile anında seslendirme (`--ref` ile ses klonu) |
| `--muzik dosya.mp3 --muzik-seviye 0.18` | Arka plan müziği; konuşma olunca otomatik kısılır. Telifsiz müzik kullanın |
| `--orijinal-sesi-kapat` | Kliplerin kendi sesini at |
| `--altyazi-yok`, `--srt dosya.srt` | Altyazısız ya da kendi altyazınla |
| `--kelime 3`, `--renk sari`, `--kucuk-harf` | Altyazı görünümü (o an söylenen kelime renkli yanar) |
| `--baslik "..." --baslik-sure 3` | Üstte ilk saniyelerde görünen kanca yazısı |
| `--hd` | Önce `hd60` ile büyütür ve 60 fps yapar (yavaş, GPU) |
| `--dil tr`, `--whisper auto` | Konuşma dili ve Whisper modeli (GPU'da large-v3-turbo, CPU'da small) |

Shorts videonun yanına aynı adla `.srt` de yazar (YouTube'a ayrıca altyazı olarak yüklenebilir). Ses YouTube'un
hedefi olan -14 LUFS'a ayarlanır. Pod dışında da çalışır: `pip install faster-whisper` + ffmpeg yeterli.

Çıktılar: `/workspace/video/outputs/` (Jupyter sol panelinden indirilebilir). ffmpeg kurulu.

## Kurulu olanlar
| Bileşen | Yer |
|---|---|
| Wan2.1-T2V-14B, CogVideoX-2B | `/workspace/hf` |
| Video ortamı (diffusers, RIFE) | `/workspace/envs/video` |
| Chatterbox TTS (çok dilli) | `/workspace/envs/tts` |
| Ses klonlama: VoxCPM2 + Trendyol-TTS | `/workspace/envs/voxcpm`, kayıtlı sesler `/workspace/video/sesler` |
| LatentSync 1.6 | `/workspace/apps/LatentSync`, `/workspace/envs/latentsync` |
| RIFE 4.26 | `/workspace/apps/Practical-RIFE` |

Kurulumu yeniden yapmak gerekirse: `bash /workspace/video/kurulum.sh` (eksikleri tamamlar; yerel bf16 Wan varsa yeniden indirmez). Ağır isteğe bağlı parçalar yalnızca açık komutla kurulur: ses klonlama `bash ses_kurulum.sh` (~10 GB, ya da `KURULUM_SES=1`), SeedVR2 `bash seedvr2_kurulum.sh` (~7.4 GB), CogVideoX-2B `KURULUM_COG=1` (~10 GB, yalnızca Colab yedeği). `guncelle` yalnızca kodu çeker.

Daha hızlı model yükleme (isteğe bağlı, bir kez): `python bf16_donustur.py` ardından `python bf16_donustur.py --tasi`. Wan2.1-14B 76 GB → 39 GB bf16 kopyaya (`/workspace/models/Wan2.1-T2V-14B-bf16`) çevrilir; `generate.py` ve arayüz bu kopyayı varsa kendiliğinden kullanır.

## Hız ayarları (aynı A40, donanım yükseltmeden)
| Komut | Ne yapar |
|---|---|
| `video --turbo --prompt "..."` | Model GPU'da kalır (CPU offload yok), SageAttention, bf16 VAE |
| `video --turbo --derle ...` | + torch.compile (ilk video uzun sürer, sonrakiler hızlı; önbellek diskte kalır) |
| `video --turbo --vae hizli ...` | Önizleme: VAE çözme saniyenin altında, kalite biraz düşer |
| `video --turbo --toplu liste.txt` | Her satır bir video, model **bir kez** yüklenir |
| `bash /workspace/video/hiz_kurulum.sh` | SageAttention 2'yi bir kez derler (Ampere için asıl hızlı sürüm) |

Arayüzde açmak için: `STUDYO_HIZ=turbo arayuz` (varsayılan: eski davranış, ölçümler gelene kadar).
Kazançlar şimdilik tahmindir; kesin sayılar kıyaslama (benchmark) sonuçlarından gelecek.
