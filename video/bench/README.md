# Hız ve kalite ölçümü (benchmark)

Takımın her hız/kalite değişikliği tahminle değil ölçümle karşılaştırılsın diye. Model bir kez yüklenir,
sabit 3 prompt (doğa, insan yüzü, hızlı hareket), seed 42, 832x480, 81 kare, 4 adım üretilir:
`doga` iki kez (soğuk = ilk üretim, sıcak = gerçek hız), sonra `yuz` ve `hareket`.

Ölçülenler (her üretim için): metin kodlama, denoise (adım adım, medyan adım), VAE çözme, kaydetme süresi,
`torch.cuda.max_memory_allocated` / `max_memory_reserved`, nvidia-smi tepe bellek, model yükleme süresi,
çıktı yolu. Yazılanlar: `sonuclar/<etiket>_<zaman>/sonuc.json` + `sonuc.csv` + mp4'ler ve `sonuclar/ozet.csv`.

## Pod'da (bir GPU oturumu ≤ 30 dk)
```bash
guncelle && source /workspace/video/ortam.sh
bench --etiket temel --sure-siniri-dk 12            # bugünkü varsayılan: model offload + sdpa
bench --etiket sage  --attn sage --sure-siniri-dk 12
bench-rapor                                         # -> /workspace/video/bench/sonuclar/rapor.html
```
Süre sınırı her komut için ayrıdır; sıradaki üretim sınırı aşacaksa atlanır ve JSON'da "atlandı" yazar.
Bitince pod'u durdurun. Oturum maliyeti = pod saatlik ücreti × geçen süre (her JSON'da `toplam_oturum_sn`).

| Bayrak | Seçenekler |
|---|---|
| `--offload` | `model` (varsayılan, generate.py'nin A40 davranışı), `none` (hepsi GPU'da), `group` (katman katman, CUDA akışıyla) |
| `--attn` | `sdpa` (varsayılan), `sage` (SageAttention; kurulu değilse hata verir, sessizce düşmez) |
| `--derle` | torch.compile; soğuk üretim derleme yüzünden yavaş çıkar, sıcak üretime bakın |
| `--eklenti dosya.py` | Dosyadaki `uygula(pipe, args)` pipeline kurulduktan sonra çağrılır: yeni bir hızlandırmayı bench'e dokunmadan denemek için |
| `--model` | `wan14b` (varsayılan), `wan1.3b`, `wan22` |
| `--prompt-sayisi 1` | Kısa deneme (yalnızca doga soğuk + sıcak) |
| `--dry-run` | GPU'suz sahte pipeline; akış testi (CI'da her PR'da çalışır) |

## Rapor
`rapor.py` tüm ölçümleri tek sayfada karşılaştırır: süre/VRAM tablosu, temel ölçüme göre hız katı ve aynı
prompt için yan yana videolar. Kalite ölçütleri: keskinlik (Laplace varyansı), kare arası değişim (titreme),
temel ölçümle PSNR (aynı çıktıyı vermesi beklenen hızlandırmalarda kalite kaybını gösterir), soğuk/sıcak tekrar
PSNR'ı. `--clip` ile CLIP metin uyumu da eklenir. Temel varsayılan en eski ölçümdür, `--temel ETIKET` ile değişir.

Prompt seti `bench.py` içinde sabittir (`SURUM = 1`); değişirse eski ölçümlerle karşılaştırılamaz.
