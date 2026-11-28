# RunPod video sistemi: nasıl kullanılır

Her şey kalıcı ağ diskinde (`/workspace`, 150 GB, CA-MTL-1). Pod durdurulsa da modeller ve kurulum silinmez.

## Açma / kapama
- **Açmak:** runpod.io → Pods → `video-uretici` → **Start**. (GPU doluysa başlamaz; biraz sonra tekrar deneyin.)
- **Kapatmak:** işiniz bitince **Stop**. Pod kapalıyken sadece disk ücreti işler.
- Claude'a "pod'u aç / kapat" demeniz de yeterli.

## Kullanım (Connect → Web Terminal veya Jupyter terminali)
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

# 5) YouTube Shorts (9:16, 1080x1920, otomatik Türkçe altyazı, en fazla 60 sn)
shorts outputs/a.mp4 outputs/b.mp4 --baslik "Bunu biliyor muydun?"
#    seslendirme + müzik + 1080p60 tek seferde:
shorts outputs/a.mp4 --seslendir "Bugün size ilginç bir bilgi anlatacağım." --muzik muzik.mp3 --hd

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
| LatentSync 1.6 | `/workspace/apps/LatentSync`, `/workspace/envs/latentsync` |
| RIFE 4.26 | `/workspace/apps/Practical-RIFE` |

Kurulumu yeniden yapmak gerekirse: `bash /workspace/video/kurulum.sh` (eksikleri tamamlar).
