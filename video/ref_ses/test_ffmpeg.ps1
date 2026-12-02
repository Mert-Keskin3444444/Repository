Set-Location "C:\Users\10\Desktop\ses"

Write-Host "=== TEST 1: 60fps sessiz video olustur ==="
ffmpeg -y -f lavfi -i "color=c=blue:size=1920x1080:rate=60" -t 5 -vcodec libx264 -preset ultrafast -pix_fmt yuv420p test_video_60fps.mp4 2>&1
if ($LASTEXITCODE -eq 0) { Write-Host "OK: Video olusturuldu" } else { Write-Host "HATA: Video olusturulamadi" }

Write-Host ""
Write-Host "=== TEST 2: Ses dosyasi olustur (440Hz sinusoidal, 5sn) ==="
ffmpeg -y -f lavfi -i "sine=frequency=440:duration=5" -ac 1 -ar 22050 -acodec pcm_s16le test_audio.wav 2>&1
if ($LASTEXITCODE -eq 0) { Write-Host "OK: Ses olusturuldu" } else { Write-Host "HATA: Ses olusturulamadi" }

Write-Host ""
Write-Host "=== TEST 3: Video + Ses birlestir, sureler ayarla ==="
ffmpeg -y -i test_video_60fps.mp4 -i test_audio.wav `
  -filter_complex "[1:a]apad=whole_dur=5[a]" `
  -map 0:v -map "[a]" `
  -c:v copy -c:a aac -b:a 128k `
  test_output.mp4 2>&1
if ($LASTEXITCODE -eq 0) { Write-Host "OK: Birlestirme basarili" } else { Write-Host "HATA: Birlestirme basarisiz" }

Write-Host ""
Write-Host "=== TEST 4: ffprobe ile 60fps dogrulama ==="
ffprobe -v quiet -select_streams v:0 -show_entries stream=r_frame_rate,nb_read_frames,codec_name -of csv=p=0 test_output.mp4

Write-Host ""
Write-Host "=== TEST 5: ffprobe ile audio stream dogrulama ==="
ffprobe -v quiet -select_streams a:0 -show_entries stream=codec_name,sample_rate,channels,bit_rate -of csv=p=0 test_output.mp4

Write-Host ""
Write-Host "=== TEST 6: Sur uyumu - video vs audio sure ==="
$vdur = ffprobe -v quiet -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 -select_streams v test_video_60fps.mp4
$adur = ffprobe -v quiet -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 -select_streams a test_audio.wav
$outdur = ffprobe -v quiet -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 test_output.mp4
Write-Host "Video suresi: $vdur sn"
Write-Host "Ses suresi: $adur sn"
Write-Host "Cikti suresi: $outdur sn"

Write-Host ""
Write-Host "=== TEST 7: Farki ses & video (audio kisa oldugunda davranis) ==="
ffmpeg -y -f lavfi -i "color=c=red:size=1280x720:rate=60" -t 10 -vcodec libx264 -preset ultrafast -pix_fmt yuv420p test_video_long.mp4 2>&1
ffmpeg -y -f lavfi -i "sine=frequency=440:duration=3" -ac 1 -ar 22050 -acodec pcm_s16le test_audio_short.wav 2>&1

ffmpeg -y -i test_video_long.mp4 -i test_audio_short.wav `
  -filter_complex "[1:a]apad=whole_dur=10[a]" `
  -map 0:v -map "[a]" `
  -c:v copy -c:a aac -b:a 128k `
  test_output_padded.mp4 2>&1
if ($LASTEXITCODE -eq 0) { Write-Host "OK: Kisa ses + uzun video birlestirme basarili (apad ile)" } else { Write-Host "HATA: Birlestirme basarisiz" }

$outdur2 = ffprobe -v quiet -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 test_output_padded.mp4
Write-Host "Uzun video ile kisa ses cikti suresi: $outdur2 sn (beklenen: ~10)"

Write-Host ""
Write-Host "=== TESTLER TAMAMLANDI ==="
