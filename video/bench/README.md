# Hız ve kalite ölçümü (benchmark)

Takımın her hız/kalite değişikliği tahminle değil ölçümle karşılaştırılsın diye. Model bir kez yüklenir,
sabit 3 prompt (doğa, insan yüzü, hızlı hareket), seed 42, 832x480, 81 kare, 4 adım üretilir:
`doga` iki kez (soğuk = ilk üretim, sıcak = gerçek hız), sonra `yuz` ve `hareket`.

Ölçülenler (her üretim için): metin kodlama, denoise (adım adım, medyan adım), VAE çözme, kaydetme süresi,
`torch.cuda.max_memory_allocated` / `max_memory_reserved`, nvidia-smi tepe bellek, model yükleme süresi,
çıktı yolu. Yazılanlar: `sonuclar/<etiket>_<zaman>/sonuc.json` + `sonuc.csv` + mp4'ler ve `sonuclar/ozet.csv`.

## Pod'da: oturum planı (toplam ≤ 45 dk)
```bash
guncelle && source /workspace/video/ortam.sh
bench --etiket temel      --prompt-sayisi 1 --sure-siniri-dk 12   # bugünkü varsayılan: model offload + sdpa
bench --etiket offloadsiz --offload none --prompt-sayisi 1 --sure-siniri-dk 10   # hepsi GPU'da (asıl hipotez)
# (c) a ve b'den sıcak üretimi hızlı olan offload ayarıyla:
bench --etiket sage --offload <kazanan> --attn sage --prompt-sayisi 1 --sure-siniri-dk 10
# hizlandir.py (PR #15) yerleşimi + bf16 VAE (hizlandir.py pod'da olmalı, yoksa yüklemeden çıkar):
bench --etiket gpu_bf16 --offload gpu --vae bf16 --prompt-sayisi 1 --sure-siniri-dk 10
# yalnızca kazanan ayar için 3 promptun tamamı:
bench --etiket kazanan_tam <kazanan bayraklar> --sure-siniri-dk 12
bench-rapor                                         # -> /workspace/video/bench/sonuclar/rapor.html
```
`--prompt-sayisi 1` = yalnızca `doga` soğuk + sıcak. Bellek yetmezse (OOM) hata sonuc.json'a yazılır, sıradaki komut
çalışır. `--attn sage`, `--derle`, `--offload group` ön koşulları model yüklenmeden önce kontrol edilir; eksikse
hemen çıkar. Süre sınırı her komut için ayrıdır; sıradaki üretim sınırı aşacaksa atlanır ve JSON'da "atlandı" yazar.
Bitince pod'u durdurun. Oturum maliyeti = pod saatlik ücreti × geçen süre (her JSON'da `toplam_oturum_sn`).

| Bayrak | Seçenekler |
|---|---|
| `--offload` | `model` (varsayılan, generate.py'nin A40 davranışı), `none` (hepsi GPU'da), `group` (katman katman, CUDA akışıyla), `gpu` (hizlandir.py: dönüştürücü + VAE GPU'da, metin kodlayıcı yalnızca kodlarken) |
| `--vae` | `tam` (fp32, bugünkü), `bf16`, `hizli` (LightTAE; kalite PSNR'ına bakın) |
| `--karo` | `acik` (bugünkü), `kapali` (VAE karolama) |
| `--attn` | `sdpa` (varsayılan), `sage` (SageAttention; kurulu değilse hata verir, sessizce düşmez) |
| `--derle` | torch.compile; soğuk üretim derleme yüzünden yavaş çıkar, sıcak üretime bakın |
| `--eklenti dosya.py` | Dosyadaki `uygula(pipe, args)` pipeline kurulduktan sonra çağrılır: yeni bir hızlandırmayı bench'e dokunmadan denemek için |
| `--model` | `wan14b` (varsayılan), `wan1.3b`, `wan22` |
| `--prompt-kaynagi ham\|gelistir` | Prompt geliştirici önce/sonra: aynı 3 sahnenin kısa Türkçe fikri olduğu gibi (`ham`) ya da `prompt_gelistir.py`'den geçmiş (`gelistir`). Kalite karşılaştırması içindir; hız ölçümü `sabit` (varsayılan) ile yapılır |
| `--prompt-sayisi 1` | Kısa deneme (yalnızca doga soğuk + sıcak) |
| `--dry-run` | GPU'suz sahte pipeline; akış testi (CI'da her PR'da çalışır) |

## Rapor
`rapor.py` tüm ölçümleri tek sayfada karşılaştırır: süre/VRAM tablosu, temel ölçüme göre hız katı ve aynı
prompt için yan yana videolar. Kalite ölçütleri: keskinlik (Laplace varyansı), kare arası değişim (titreme),
temel ölçümle PSNR (aynı çıktıyı vermesi beklenen hızlandırmalarda kalite kaybını gösterir), soğuk/sıcak tekrar
PSNR'ı. `--clip` ile CLIP metin uyumu da eklenir. Temel varsayılan en eski ölçümdür, `--temel ETIKET` ile değişir.

Prompt seti `bench.py` içinde sabittir (`SURUM = 1`); değişirse eski ölçümlerle karşılaştırılamaz.
