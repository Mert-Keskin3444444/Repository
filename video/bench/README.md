# Hız ve kalite ölçümü (benchmark)

Takımın her hız/kalite değişikliği tahminle değil ölçümle karşılaştırılsın diye. Model bir kez yüklenir,
sabit 3 prompt (doğa, insan yüzü, hızlı hareket), seed 42, 1280x720 (720p), 81 kare, 4 adım üretilir:
`doga` iki kez (soğuk = ilk üretim, sıcak = gerçek hız), sonra `yuz` ve `hareket`.

Ölçülenler (her üretim için): metin kodlama, denoise (adım adım, medyan adım), VAE çözme, kaydetme süresi,
`torch.cuda.max_memory_allocated` / `max_memory_reserved`, nvidia-smi tepe bellek, model yükleme süresi,
çıktı yolu. Yazılanlar: `sonuclar/<etiket>_<zaman>/sonuc.json` + `sonuc.csv` + mp4'ler ve `sonuclar/ozet.csv`.

## Pod'da: oturum planı (toplam ≤ 45 dk, hızlıdan yavaşa)
```bash
guncelle && source /workspace/video/ortam.sh
bench --etiket gpu_sage_bf16 --offload gpu --attn sage --vae bf16 --tek --prompt-sayisi 1 --sure-siniri-dk 15   # en hızlı aday
bench --etiket gpu           --offload gpu --tek --prompt-sayisi 1 --sure-siniri-dk 12                          # yalnızca yerleşim
bench --etiket temel         --tek --prompt-sayisi 1 --sure-siniri-dk 12      # bugünkü varsayılan (model offload); süre sınırı keser
bench-rapor --temel temel                                   # -> /workspace/video/bench/sonuclar/rapor.html
```
`--tek --prompt-sayisi 1` = yalnızca doga, bir kez (soğuk). `--offload gpu` ve `--vae hizli` için `hizlandir.py`, `--attn sage`
için sageattention gerekir; ön koşullar model yüklenmeden önce kontrol edilir, eksikse hemen çıkar. Bellek
yetmezse (OOM) hata sonuc.json'a yazılır, sıradaki komut çalışır. Süre sınırı her komut için ayrıdır (yükleme dahil); sınır
bir üretimin ortasında dolarsa üretim adım arasında kesilir, JSON'a "kesildi: k/N adım", o ana kadarki adım süreleri
ve `tahmini_toplam_sn` (metin kodlama + medyan adım × adım sayısı, VAE hariç) yazılır; sıradaki üretimler atlanır. Raporda temel en eski ölçüm sayılır, bu plan temeli
en sona koyduğu için `--temel temel` verin. Bitince pod'u durdurun. Oturum maliyeti = pod saatlik ücreti × geçen
süre (her JSON'da `toplam_oturum_sn`).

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
| `--tek` | Sıcak tekrar yok, her prompt bir kez |
| `--prompt-sayisi 1` | Kısa deneme (yalnızca doga soğuk + sıcak) |
| `--dry-run` | GPU'suz sahte pipeline; akış testi (CI'da her PR'da çalışır) |

## Rapor
`rapor.py` tüm ölçümleri tek sayfada karşılaştırır: süre/VRAM tablosu, temel ölçüme göre hız katı ve aynı
prompt için yan yana videolar. Kalite ölçütleri: keskinlik (Laplace varyansı), kare arası değişim (titreme),
temel ölçümle PSNR (aynı çıktıyı vermesi beklenen hızlandırmalarda kalite kaybını gösterir), soğuk/sıcak tekrar
PSNR'ı. `--clip` ile CLIP metin uyumu da eklenir. Temel varsayılan en eski ölçümdür, `--temel ETIKET` ile değişir.

Prompt seti `bench.py` içinde sabittir (`SURUM = 2`, 720p; 480p ölçümleri `SURUM = 1` ile işaretli ve karşılaştırılamaz); değişirse eski ölçümlerle karşılaştırılamaz.
