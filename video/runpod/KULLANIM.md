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

- **Yazıdan video:** açıklamayı yaz, boyutu (yatay / dikey Shorts) ve kaliteyi (16 fps, 32 fps, 1080p 60 fps) seç, **Video üret**.
  İsteğe bağlı: Türkçe seslendirme metni, kendi ses kaydın (ses klonlama), dudak senkronu.
- **Konuşan yüz:** yüz videosu + ses dosyası ya da metin → dudakları sese uyan video.
- **Geçmiş:** son 30 video; oynat, indir.

Model ilk açılışta arkada bir kez yüklenir (~3-4 dk, sayfanın üstünde durum yazar); bu sırada gönderilen istek sıraya girer.
Aynı anda tek video üretilir. GPU'suz bilgisayarda denemek için: `STUDYO_DEMO=1 python video/runpod/app.py` (sahte video, aynı akış).

## Komut satırı (Connect → Web Terminal veya Jupyter terminali)
```bash
source /workspace/video/ortam.sh

# 1) Metinden video (Wan2.1-14B, 480p, ~5 sn)
video --prompt "A red fox running through a snowy forest at sunrise, cinematic" --resolution 480p

# 2) Türkçe seslendirme (Chatterbox). --ref ile kendi sesinizi klonlayabilirsiniz
seslendir --text "Merhaba, bu bir deneme videosu." --out outputs/ses.wav

# 3) Dudak senkronu (LatentSync 1.6): konuşan yüz videosu + ses
dudak outputs/yuz.mp4 outputs/ses.wav outputs/konusan.mp4

# 4) Akıcılaştırma (RIFE): 16 fps -> 32 fps
akicilastir --video outputs/video.mp4 --multi 2

# Hızlı/hafif yedek model: CogVideoX-2B
video --model cogvideox2b --prompt "..."
```
Çıktılar: `/workspace/video/outputs/` (Jupyter sol panelinden indirilebilir). ffmpeg kurulu.

## Kurulu olanlar
| Bileşen | Yer |
|---|---|
| Wan2.1-T2V-14B, CogVideoX-2B | `/workspace/hf` |
| Video ortamı (diffusers, RIFE) | `/workspace/envs/video` |
| Chatterbox TTS (çok dilli) | `/workspace/envs/tts` |
| LatentSync 1.6 | `/workspace/apps/LatentSync`, `/workspace/envs/latentsync` |
| RIFE 4.26 | `/workspace/apps/Practical-RIFE` |

Kurulumu yeniden yapmak gerekirse: `bash /workspace/video/kurulum.sh` (eksikleri tamamlar).
