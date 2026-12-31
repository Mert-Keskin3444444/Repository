#!/usr/bin/env python3
"""Videoyu 1080p + sabit 60 fps yapar: büyütme -> 1080p -> RIFE (tam zamanlı ara kare, kare atma yok) -> 60 fps.
  python hd60.py --video outputs/x.mp4  [--out outputs/x_1080p60.mp4] [--upscaler esrgan|seedvr2]
  4K/24: python hd60.py --video x.mp4 --hedef 4k --fps 24
Büyütücü: esrgan (varsayılan, hızlı, kare kare) ya da seedvr2 (maksimum kalite, kareleri gruplar halinde işler, en yavaş;
önce bir kez: bash /workspace/video/seedvr2_kurulum.sh)."""
import argparse, atexit, collections, copy, os, queue, shutil, subprocess, sys, tempfile, threading, time
from concurrent.futures import ThreadPoolExecutor
import cv2, numpy as np, torch
W = "/workspace/loras/RealESRGAN_x2plus.pth"
W_X4 = "/workspace/loras/RealESRGAN_x4plus.pth"
# H2 P2-C ölçümü (13 Ara): 4K'da gerçek ayrıntı 1440p'de bitiyordu. x2plus 720p'yi 2560x1440 yapıyor,
# sonra bicubic 1.5x gererek 3840x2160'a çıkıyorduk; ışıma tayfı tam f=0.667'de (1440/2160) düzleşiyor,
# yani 4K'nın üst üçte biri interpolasyon. Çözüm: x4plus ile 5120x2880'e çık, sonra 0.75x KÜÇÜLT —
# küçültme ayrıntıyı 4K Nyquist'ine kadar korur. Süre ve VRAM pod'da ölçülecek (H2 tahmini +%20-40;
# gövde hâlâ 720p girdide çalışıyor, yalnız büyütme kuyruğu büyüyor). Eski yol: MERT_ESRGAN_OLCEK=x2.
# Bir GPU partisindeki kare sayısı (ERR-FOX-05: A40'ta 8). x4'te çıkış karesi 4 kat büyük (5120x2880);
# x2/batch8/4K = 33.3 GB VRAM ölçüldü (11 Ara SeedVR2 A/B); x4 henüz ÖLÇÜLMEDİ — varsayılan
# tutucu 2 (OOM riski düşük), pod ölçümünden sonra yükseltilecek. MERT_ESRGAN_TOP ile zorlanır.
ESRGAN_KARE_TOPU = {"x2": 8, "x4": 2}
HEDEFLER = {"720p": (1280, 720), "1080p": (1920, 1080), "4k": (3840, 2160)}  # yatay (genişlik, yükseklik); dikeyde yer değişir
# Hedefe göre renk varsayılanı (profil, gren). 4K: orta + hafif 35mm gren (karar 7 Ara: seedance cildi ve
# CFG 5 sinema çıktısını kırmızı-turuncuya yakıyordu; seedance yalnız --renk-guc/MERT_RENK_PROFIL ile),
# renk düzeltme büyütücüden bağımsız açık. 1080p değişmedi (orta, gren yok; renk yalnız seedvr2/--renk-duzelt ile).
RENK_VARSAYILAN = {"720p": ("orta", 0), "1080p": ("orta", 0), "4k": ("orta", 4)}
# Son kodlamanın x264 preset'i (crf 16). 4K'da "slow" 4 çekirdekte ~0.5 kare/sn (48 karelik 4K: slow 91 sn,
# medium 33 sn); eskiden 4K iki kez slow kodlanıyordu (24->24 RIFE geçişi + ayrı renk geçişi). Tek geçiş
# medium, iki geçiş slow'dan hem hızlı hem referansa daha yakın (bir kayıplı kuşak az): tests/test_hd60_hiz.py.
SON_PRESET = {"720p": "slow", "1080p": "slow", "4k": "medium"}


def renk_ayari(hedef, renk_guc=None, gren=None, env=None):
    """Öncelik: komut satırı > ortam (MERT_RENK_PROFIL / MERT_FILM_GREN) > hedef varsayılanı."""
    env = os.environ if env is None else env
    v_guc, v_gren = RENK_VARSAYILAN[hedef]
    guc = renk_guc or env.get("MERT_RENK_PROFIL") or v_guc
    if gren is None:
        e = (env.get("MERT_FILM_GREN") or "").strip()
        gren = int(e) if e else v_gren
    return guc, gren


p = argparse.ArgumentParser(); p.add_argument("--video", required=True); p.add_argument("--out", default=None)
p.add_argument("--fps", type=int, default=60)
p.add_argument("--hedef", choices=list(HEDEFLER), default="1080p", help="Çıktı boyutu: 720p (1280x720) | 1080p (1920x1080) | 4k (3840x2160)")
p.add_argument("--rife-model", default=os.environ.get("RIFE_MODEL", "4.26"), help="4.26 (varsayılan) | 4.25 | 4.26-heavy (pod A/B: fayda yok, ~3x+ yavaş — elle seçilir, varsayılan değil)")
p.add_argument("--kesmeler", default="", help="Bilinen sahne başlangıçları (kaynak kare no, virgülle); RIFE'a aktarılır")
p.add_argument("--atlanan", default="", help="Modelin kare atladığı adımlar (kaynak kare no, virgülle); RIFE'a aktarılır")
p.add_argument("--upscaler", "--yukseltici", dest="yukseltici", choices=["esrgan", "seedvr2"],
               default=os.environ.get("HD60_UPSCALER", "esrgan"), help="esrgan = hızlı (varsayılan), seedvr2 = maksimum kalite")
p.add_argument("--seedvr2-batch", type=int, default=33, help="SeedVR2 birlikte işlenen kare (4n+1). Büyük = daha tutarlı, daha çok VRAM")
p.add_argument("--renk-duzelt", dest="renk_duzelt", action="store_true",
               help="Son videoya Seedance benzeri sinematik renk düzeltmesi uygula (varsayılan: seedvr2'de açık)")
p.add_argument("--no-renk", dest="no_renk", action="store_true",
               help="Renk düzeltmeyi kapat (--renk-duzelt ile çelişirse bu kazanır)")
# Varsayılanlar: renk_ayari() (komut satırı > MERT_RENK_PROFIL / MERT_FILM_GREN > RENK_VARSAYILAN[hedef]).
p.add_argument("--gren", type=int, default=None,
               help="35mm film greni (0 = kapalı; varsayılan 1080p: 0, 4k: 4; renk düzeltme açıkken uygulanır)")
p.add_argument("--renk-guc", dest="renk_guc", default=None,
               choices=["hafif", "orta", "güçlü", "seedance"],
               help="Renk düzeltme profili (varsayılan 1080p ve 4k: orta; seedance=teal-orange gradyan, isteğe bağlı)")
p.add_argument("--crf", type=int, default=16, help="Son kodlamanın kalitesi (küçük = iyi); çıktı bir kez daha kodlanacaksa düşük verilir")
p.add_argument("--preset", default=None,
               help="Son x264 kodlama hızı (varsayılan: SON_PRESET[hedef]; ortam: HD60_PRESET)")
# FAZ I Madde 2 (viral shorts üst başlık + dinamik altyazı): son NVENC kodlama geçişine eklenir,
# ayrı bir kodlama turu AÇILMAZ (60/1 fps korunur). shorts.py'nin ASS altyazı mekanizması tekrar kullanılır.
p.add_argument("--baslik", default=None, help="Üstte görünen sahne başlığı/kanca (ör. 'SABAH 08:00')")
p.add_argument("--baslik-sure", type=float, default=3.0, help="Başlık kaç sn ekranda kalsın")
# FAZ I Madde 4: çoklu zamanlanmış sahne başlığı (ör. "SABAH 08:00" -> "ÖĞLE 12:00"), her biri
# kendi anında kendi süresince. JSON liste: [[baslangic_sn, "metin", sure_sn], ...]. Verilirse
# --baslik/--baslik-sure YOK SAYILIR (ikisi birden basılmasın diye).
p.add_argument("--baslik-listesi", default=None,
               help='Çoklu zamanlanmış başlık, JSON: [[baslangic_sn,"metin",sure_sn],...]')
p.add_argument("--altyazi-metin", default=None, help="Otomatik altyazı için TTS metni")
p.add_argument("--altyazi-ses", default=None, help="--altyazi-metin ile eşleşen ses dosyası (süre ölçümü için)")
p.add_argument("--altyazi-kelime", type=int, default=3, help="Ekranda aynı anda kaç kelime")
p.add_argument("--altyazi-renk", choices=["sari", "yesil", "kirmizi", "beyaz"], default="sari",
               help="Söylenen kelimenin rengi")
p.add_argument("--yuz-net", dest="yuz_net", action="store_true",
               help="Uzaktaki küçük insan yüzlerini büyütürken netleştir (yuz_netlik.py; yalnız gerçekçi görüntüde, ESRGAN ile)")
p.add_argument("--no-yuz-net", dest="yuz_net", action="store_false", help="--yuz-net'i geri alır: 720x1280 çizilen yüz zaten nettir, onarım gözün rengini değiştirdi (klip_buyut)")
p.add_argument("--hizli-yama", dest="hizli_yama", default="", help="hizli_ciz.py'nin en hızlı yerleri yeniden çizdiği klasör; --hareket-net ile konur")
p.add_argument("--doku", default="", help="doku_tazele.py'nin çizdiği karelerin klasörü: gerçek ten, kumaş, taş dokusu büyütülmüş kareye işlenir (kare hızı değişmeyen hedeflerde)")
p.add_argument("--klip", default="", help="klip_buyut.py'nin hedef boyda çizdiği kayıpsız kopya: ESRGAN, netleştirme, yüz ve doku adımları atlanır, yalnız kare hızı yükselir")
p.add_argument("--hareket-net", dest="hareket_net", action="store_true",
               help="Hızlı hareket eden yerin bulanıklığını büyütmeden önce gider (hareket_netlik.py; yalnız gerçekçi görüntüde)")
p.add_argument("--altyazi-font", default=os.environ.get("ALTYAZI_FONT", "Montserrat ExtraBold"),
               help="Başlık/altyazı fontu (kurulu değilse ffmpeg en yakınına düşer)")
a = p.parse_args()
a.renk_guc, a.gren = renk_ayari(a.hedef, a.renk_guc, a.gren)
SV_R, SV_M = "/workspace/apps/SeedVR2", "/workspace/models/SEEDVR2"
out = a.out or os.path.splitext(a.video)[0] + f"_{a.hedef}{a.fps}.mp4"
if not os.path.isfile(a.video):
    sys.exit(f"[x] Video yok: {a.video}")
if os.path.abspath(out) == os.path.abspath(a.video):
    sys.exit("[x] --out girişle aynı dosya olamaz (ses girişten okunurken üzerine yazılırdı)")
# Çıktı önce yanındaki geçici dosyaya yazılır, bütün adımlar bitince yerine konur: yarıda kalan
# (GPU bellek hatası, disk dolu) bir kodlama son dosya adında geçerli görünen kırpık bir mp4 bırakmasın.
out_gecici = os.path.splitext(out)[0] + ".yarim.mp4"
t0 = time.time(); torch.set_grad_enabled(False)
cap = cv2.VideoCapture(a.video); src_fps = cap.get(cv2.CAP_PROP_FPS)
w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)); cap.release()
if w <= 0 or h <= 0 or not src_fps or src_fps <= 0:  # eskiden ffmpeg "-r 0.0" ile anlaşılmaz biçimde düşüyordu
    sys.exit(f"[x] Video okunamadı (bozuk ya da video akışı yok): {a.video}")
_uzun, _kisa = HEDEFLER[a.hedef]
tw, th = (_uzun, _kisa) if w >= h else (_kisa, _uzun)
tmp = tempfile.mkdtemp(); up = os.path.join(tmp, "up.mkv")

# FAZ I Madde 2/4: başlık/altyazı ASS'i burada (GPU'dan önce) hazırlanır; tw/th biliniyor olmalı.
_ALTYAZI_FONTS = os.environ.get("ALTYAZI_FONTS", os.environ.get("SHORTS_FONTS", "/workspace/fonts"))
_altyazi_ass = None
_baslik_listesi = None
if a.baslik_listesi:
    import json as _json
    _baslik_listesi = [(float(b), str(m), float(s)) for b, m, s in _json.loads(a.baslik_listesi)]
if _baslik_listesi or a.baslik or (a.altyazi_metin and a.altyazi_ses):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import shorts as _shorts
    _sure = _shorts.probe(a.altyazi_ses)[0] if (a.altyazi_metin and a.altyazi_ses) else 0.0
    _kelimeler = _shorts.kelime_zamanlari(a.altyazi_metin, _sure) if _sure > 0 else []
    _altyazi_ass = os.path.join(tmp, "altyazi.ass")
    _shorts.build_ass(_kelimeler, _altyazi_ass, a.altyazi_kelime, True,
                       None if _baslik_listesi else a.baslik, a.baslik_sure,
                       a.altyazi_font, a.altyazi_renk, width=tw, height=th, titles=_baslik_listesi)
    print(f"[i] Başlık/altyazı ASS hazır: {len(_kelimeler)} kelime, "
          f"başlık={(_baslik_listesi or a.baslik)!r} ({tw}x{th})")


def ustyazi_vf():
    """Başlık/altyazı ffmpeg -vf parçası (ass filtresi), yoksa None. Renk zincirinden bağımsız: renk
    GPU'da uygulanmış olsa bile (DOGRUDAN+RenkGPU) bu her zaman ffmpeg -vf olarak son kodlamaya girer."""
    if not _altyazi_ass:
        return None
    return f"ass={_altyazi_ass}" + (f":fontsdir={_ALTYAZI_FONTS}" if os.path.isdir(_ALTYAZI_FONTS) else "")


def son_vf(renk_gpuda=False):
    """Son kodlamaya giden tam -vf: renk (GPU'da uygulanmadıysa) + başlık/altyazı, tek zincirde."""
    parcalar = [] if renk_gpuda else ([renk_vf()] if renk_vf() else [])
    u = ustyazi_vf()
    if u:
        parcalar.append(u)
    return ",".join(parcalar) if parcalar else None
atexit.register(shutil.rmtree, tmp, True)  # kayıpsız 1080p ara dosya GB'larca yer tutar; hata olsa da sil
atexit.register(lambda: os.path.exists(out_gecici) and os.remove(out_gecici))  # hata: yarım çıktı kalmasın
# Ara dosya kayıpsız (x264 qp 0): eski mp4v ara kodlaması kaliteyi her adımda düşürüyordu
KAYIPSIZ = ["-c:v", "libx264", "-preset", "ultrafast", "-qp", "0", "-pix_fmt", "yuv420p"]
atlanan_ek = []         # düşen eklerin nedeni; üretim yalnız çıktının sonunu gördüğü için sonda bir kez daha yazılır


def ek_atla(ne: str, e: Exception):
    print(f"[!] {ne} ({type(e).__name__}: {e})", flush=True)
    atlanan_ek.append(f"{ne}: {type(e).__name__} {str(e).splitlines()[0][:90] if str(e) else ''}".strip())


def hareket_net():
    """(bulanıklığı giderilmiş kayıpsız kopya, kare sayısı, süreye sığmayan sahne). Hızlı hareket yoksa (asıl video, 0, 0);
    ağırlık inmezse ya da kart yetmezse (asıl video, -1, 0)."""
    yol = os.path.join(tmp, "net.mkv")
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import hareket_netlik
        n, atlanan = hareket_netlik.netlestir(a.video, yol, [int(k) for k in a.kesmeler.split(",") if k.strip()],
                                               **({"yama": a.hizli_yama} if a.hizli_yama else {}))
    except Exception as e:
        ek_atla("Hareket netleştirme atlandı", e)
        n, atlanan = -1, 0
    torch.cuda.empty_cache()
    return yol if n > 0 else a.video, n, atlanan


if a.klip:              # görüntü hedef boyda ve denetlenmiş; tek kareye bakan ekler onu yeniden kareden kareye değiştirirdi
    a.doku, a.yuz_net, a.hareket_net = "", False, False
t_net = time.time()
netten, net_kare, net_atlanan = hareket_net() if a.hareket_net else (a.klip or a.video, 0, 0)
t_net = time.time() - t_net

# Hedef fps kaynaktan düşükse (4K/24 için 60 fps klipler) önce kaynak çözünürlükte fps düşür:
# aksi halde atılacak her kare de büyütülüyor (60->24'te iş 2.5 kat). Kare atan ffmpeg fps filtresi
# yerine RIFE: 60/24 = 2.5 olduğu için en yakın kareyi seçmek 2-3-2-3 aralıklı takılma (judder) verir,
# RIFE her 24 fps karesini tam zamanında üretir. Kayıpsız (crf 0).
# 4K'da hedef fps kaynaktan YÜKSEKSE de (ör. 16->24) RIFE büyütmeden önce kaynak çözünürlükte yapılır:
# 4K'da RIFE akışı zaten 0.5 ölçekte (~1920x1080) hesaplıyor, kaynakta 720p tam ölçek benzer ayrıntı verir;
# kazanç kayıpsız 4K ara dosyanın ve 4K RIFE geçişinin kalkması, kareler tek son kodlamaya gider.
# 1080p/60 değişmedi: orada RIFE büyütülmüş 1080p karede (tam ölçek akış) daha ayrıntılı ara kare üretir.
# --doku varsa 4K'da da ara kareler büyütmeden sonra üretilir: çizimler kaynağın kare numaralarına bağlıdır. Atlanınca insanlar yalnız 4K'da boyalı
# ten ve kayan yüzle kalıyordu; büyütülen kare de 900 yerine 360 olur.
kaynak, video_fps, fps_degisti = netten, src_fps, False
_RIFE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rife_interp.py")
if src_fps and (a.fps < src_fps - 0.5 or (a.hedef == "4k" and not a.doku and abs(a.fps - src_fps) >= 0.01)):
    kaynak, fps_degisti = os.path.join(tmp, "fps.mp4"), True
    sys.path.insert(0, os.path.dirname(_RIFE))
    import kodlayici
    # Netleştirilmiş kopya etiketsiz RGB'dir: matris verilmezse RIFE kareleri 601 ile, bir basamak koyu ve yeşile kayık yazıyordu
    _m = kodlayici.renk_matrisi(a.video)
    subprocess.run([sys.executable, _RIFE, "--video", netten, "--out", kaynak, "--fps", str(a.fps),
                    "--model", a.rife_model, "--kesmeler", a.kesmeler, "--atlanan", a.atlanan, "--crf", "0", "--preset", "ultrafast", *(["--matris", _m] if _m else [])], check=True)
    print(f"[i] Kaynak {src_fps:.2f} fps -> {a.fps} fps (büyütmeden önce, RIFE)")
    src_fps = float(a.fps)
# Kaynak hedef fps'e çok yakınsa (birleştirilmiş 60 fps klipler cv2'de 59.998 okunur) tam hedefe sabitlenir:
# aksi halde ham boru "-r 59.998046938576216" ile kodlanıp çıktı 983068/16385 fps oluyordu (Faz D pod testi,
# 13 Ara, sistem ffmpeg 4.4). Kural: 60 fps kesin, kesirli 59.998 değil.
if src_fps and abs(src_fps - a.fps) < 0.01:
    src_fps = float(a.fps)
if a.yukseltici == "seedvr2" and not os.path.exists(os.path.join(SV_R, "inference_cli.py")):
    print("[!] SeedVR2 kurulu değil (bash /workspace/video/seedvr2_kurulum.sh). Real-ESRGAN ile devam."); a.yukseltici = "esrgan"


def seedvr2():
    """SeedVR2: kareleri gruplar halinde birlikte büyütür (tek adım video difüzyon)."""
    dit = open(os.path.join(SV_M, "VARSAYILAN")).read().strip() if os.path.exists(os.path.join(SV_M, "VARSAYILAN")) \
        else "seedvr2_ema_3b_fp16.safetensors"
    b = max(1, (a.seedvr2_batch - 1) // 4 * 4 + 1)  # 4n+1 kuralı
    sv = os.path.join(tmp, "sv.mp4")
    subprocess.run([sys.executable, os.path.join(SV_R, "inference_cli.py"), kaynak, "--output", sv,
                    "--model_dir", SV_M, "--dit_model", dit, "--resolution", str(min(tw, th)), "--max_resolution", str(max(tw, th)),
                    "--batch_size", str(b), "--temporal_overlap", "3", "--color_correction", "lab",
                    "--vae_decode_tiled", "--video_backend", "ffmpeg"], check=True, cwd=SV_R)
    # Tam hedef boyuta getir (ESRGAN yoluyla aynı çıktı boyutu)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", sv, "-vf", f"scale={tw}:{th}:flags=lanczos,fps={src_fps}",
                    *KAYIPSIZ, up], check=True)


a.preset = a.preset or os.environ.get("HD60_PRESET") or SON_PRESET[a.hedef]
# Renk düzeltme: SeedVR2 kullanıldıysa ya da hedef 4K ise varsayılan olarak açık; --no-renk ile kapatılır.
# Ayrı bir renk_duzenle.py geçişi YOK: filtre zinciri son kodlamaya eklenir (4K'da bir slow kodlama +
# bir kayıplı kuşak daha demekti). Karar büyütme bittiğinde verilir (SeedVR2 -> ESRGAN düşmesi dikkate alınır).
_yapilacak_renk = lambda: (not a.no_renk) and (a.renk_duzelt or a.yukseltici == "seedvr2" or a.hedef == "4k")


def _renk_filtreleri():
    """renk_duzenle.renk_filtreleri zinciri (liste) ya da renk kapalıysa None."""
    if not _yapilacak_renk():
        return None
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import renk_duzenle
    profil = renk_duzenle.PROFILLER.get(a.renk_guc, renk_duzenle.PROFILLER[renk_duzenle.VARSAYILAN_PROFIL])
    return renk_duzenle.renk_filtreleri(profil, a.gren)


def renk_vf():
    """Son kodlamaya eklenecek renk filtresi (renk_duzenle.renk_filtreleri ile aynı zincir) ya da None."""
    f = _renk_filtreleri()
    return ",".join(f) if f else None


# Faz C Görev 3 (4K hız): DOGRUDAN 4K yolunda renk zinciri ffmpeg -vf yerine GPU'da (renk_gpu.RenkGPU),
# kareler de rgb24 yerine GPU'da yuv420p'ye çevrilip boruya yazılır. Ölçüm (4 çekirdek, 60 adet 4K kare):
# -vf zinciri ~8.5 sn CPU (colorbalance 3.8, unsharp 2.0, araya giren rgb<->yuv dönüşümleri), rgb24->yuv420p
# ~0.7 sn; 600 karede ~90 sn CPU ve 15 GB boru. GPU karşılığı ffmpeg'e ffmpeg'in kendi 8/16 bit farkından
# daha yakın (tests/test_renk_gpu.py). RenkGPU kurulamazsa (bilinmeyen filtre vb.) eski -vf yoluna düşülür.
# Kapatmak için HD60_RENK_GPU=0.
def renk_gpu_kur():
    f = _renk_filtreleri()
    if not f or os.environ.get("HD60_RENK_GPU", "1").strip().lower() in ("0", "false", "off", "hayir", "hayır"):
        return None
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from renk_gpu import RenkGPU
        return RenkGPU(f, cihaz="cpu")
    except Exception as e:  # ffmpeg ölçümü/ayrıştırma hatası: davranış eskisi gibi (-vf)
        print(f"[!] Renk GPU kurulamadı ({type(e).__name__}: {e}); ffmpeg -vf zinciri kullanılacak")
        return None


# Hedef fps kaynağa eşitse (4K/24: üretim zaten 24 fps; ya da fps yukarıda RIFE ile düşürüldüyse) RIFE'ın
# yapacağı iş yok: büyütülen kareler doğrudan son kodlamaya gider (kayıpsız 4K ara dosya, onun kodlanıp
# geri çözülmesi ve 24->24 RIFE geçişi atlanır). Aksi halde (1080p/60) RIFE ara kare üretir ve son kodlamayı yapar.
DOGRUDAN = bool(src_fps) and abs(src_fps - a.fps) < 0.01


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kodlayici  # noqa: E402
# Teslim edilen video hep BT.709 yazılır ve öyle etiketlenir (HD videoyu oynatıcılar ve YouTube böyle okur)
MATRIS = kodlayici.renk_matrisi(a.video) or "bt709"


def _video_kodlayici(crf, preset):
    """kodlayici.video_kodlayici (NVENC varsa GPU)."""
    k = kodlayici.video_kodlayici(crf, preset)
    # NVENC gerçekten kullanıldı mı ve hangi ffmpeg ile: pod günlüğünden okunur
    print(f"KODLAYICI={k[k.index('-c:v') + 1]} ffmpeg={kodlayici.kodlama_ffmpeg()}")
    return k


def son_kodlama(giris_args, n_kare, vf, yuv=False):
    """Son mp4 kodlaması için ffmpeg komutu (rife_interp ile aynı ses kuralları: apad + -shortest + -t).
    yuv: kareler borudan MATRIS ile çevrilmiş yuv420p gelir."""
    renk = kodlayici.bt709_suzgeci(MATRIS, yuv)
    vf = ",".join([renk, vf] if yuv and vf else filter(None, [vf, renk]))
    cmd = [kodlayici.kodlama_ffmpeg(), "-y", "-loglevel", "error", *giris_args, "-i", a.video,
           "-map", "0:v:0", "-map", "1:a?", "-vf", vf,
           *_video_kodlayici(a.crf, a.preset), "-pix_fmt", "yuv420p", *kodlayici.BT709_ETIKET,
           "-c:a", "aac", "-b:a", "192k", "-af", "apad", "-shortest", "-movflags", "+faststart"]
    if n_kare > 0 and src_fps:
        cmd += ["-t", f"{n_kare / src_fps:.6f}"]
    return cmd + [out_gecici]


def _kare_sayisi(yol):
    c = cv2.VideoCapture(yol); n = int(c.get(cv2.CAP_PROP_FRAME_COUNT)); c.release()
    return n


ESRGAN_YEDEK_UYARISI = ("ESRGAN x4plus ağırlığı ({yol}) yok: 4K büyütme x2plus ile yapılıyor, "
                        "üst üçte bir interpolasyon kalacak (H2 P2-C). İndirmek için: "
                        "curl -fsSL -o {yol} https://github.com/xinntao/Real-ESRGAN/releases/"
                        "download/v0.1.0/RealESRGAN_x4plus.pth")


def esrgan_agirligi(hedef, env=None, varsa=os.path.isfile):
    """(ağırlık yolu, ölçek adı, uyarı|None): 4K'da x4plus + 0.75x küçültme, 720p ve 1080p'de x2plus.
    MERT_ESRGAN_OLCEK=x2|x4|auto ile zorlanır. x4 istendi ama ağırlık yoksa SESSİZCE düşmez:
    iş uyarısı üretip x2plus ile devam eder (çıktı yine üretilir, ama üst üçte bir interpolasyondur)."""
    istek = ((env or os.environ).get("MERT_ESRGAN_OLCEK") or "auto").strip().lower()
    if istek not in ("x2", "x4", "auto"):
        print(f"[!] MERT_ESRGAN_OLCEK={istek!r} tanınmadı (x2|x4|auto); auto varsayıldı")
        istek = "auto"
    if istek == "x2":
        return W, "x2", None
    if istek == "auto" and hedef != "4k":
        return W, "x2", None
    if varsa(W_X4):
        return W_X4, "x4", None
    uyari = ESRGAN_YEDEK_UYARISI.format(yol=W_X4)
    print(f"[!] {uyari}")
    print(f"ESRGAN_YEDEK={uyari}")
    return W, "x2", uyari


def yuz_net_kur():
    """Küçük yüzleri büyütmeden önce onarır; ağırlık inmezse ya da kart yetmezse video yüz onarımı olmadan sürer."""
    try:
        from yuz_netlik import YuzNet, kesme_tasi
        kes = [int(k) for k in a.kesmeler.split(",") if k.strip()]
        return YuzNet(kaynak, w, h, kesme_tasi(kes, video_fps, src_fps) if fps_degisti else kes)
    except Exception as e:
        ek_atla("Yüz netleştirme atlandı", e)
        torch.cuda.empty_cache()
        return None


doku_kare = yuz_kare = -1
doku_atilan = 0
doku_yuz = 0, 0


def doku_kur(m):
    """doku_tazele.py'nin çizdiği doku; çizim yoksa ya da bozuksa video onsuz sürer."""
    try:
        import doku_tazele
        d = doku_tazele.Doku(a.doku, lambda t: buyut(m, t.half()), doku_tazele.yeni_yuz_bulan())
        print(f"[i] Doku tazeleme: {len(d.uclar)} kare" + (f", tutmayan {d.atilan} çizim kullanılmadı" if d.atilan else ""), flush=True)
        return d
    except Exception as e:
        ek_atla("Doku tazeleme atlandı", e)
        return None


def ag_yukle(agirlik):
    """Büyütme ağı: spandrel, o açılmazsa aynı çıktıyı veren kendi ağımız (esrgan_ag)."""
    try:
        from spandrel import ModelLoader
        return ModelLoader().load_from_file(agirlik)
    except Exception as e:
        print(f"[!] spandrel kullanılamadı ({type(e).__name__}: {e}); yerleşik ESRGAN ağı kullanılıyor", flush=True)
        import esrgan_ag
        return esrgan_ag.yukle(agirlik)


def buyut(m, b):
    """Kare partisini büyütüp hedef boyuta getirir. GPU belleği yetmezse partiyi ikiye böler: çıktı aynı, iş düşmez. m None: kareler zaten o boyda."""
    if m is None:
        return b.float()
    try:
        y = m(b).clamp(0, 1).float()
        # antialias=False: x2plus çıktısı zaten ~0.75x (1080p hedef) ila 1.5x (4K hedef) arasında yeniden
        # boyutlandırılıyor; antialias'ın alçak geçiren filtresi GAN'ın kendi yumuşatmasının üstüne
        # binip uzak plandaki küçük yüzlerde doku kaybı ("plastik" görünüm) yaratıyordu. Oranlar ılımlı
        # (aliasing riski düşük) olduğundan antialias kapatmak keskinliği geri verir (H2, FAZ H Madde 4b).
        return torch.nn.functional.interpolate(y, size=(th, tw), mode="bicubic", antialias=False).clamp(0, 1)
    except torch.cuda.OutOfMemoryError:
        if len(b) < 2:
            raise
    y = None
    torch.cuda.empty_cache()
    print(f"[!] ESRGAN: {len(b)} karelik parti belleğe sığmadı, ikiye bölünüyor", flush=True)
    return torch.cat([buyut(m, x) for x in b.chunk(2)])


def esrgan(hedef_cmd, renk=None, yuv=False, hedef=None, bgr=False):
    """Real-ESRGAN x2 + boyutlandırma. Okuma, GPU ve ffmpeg'e yazma ayrı iş parçacıklarında örtüşür:
    eskiden GPU, ffmpeg 4K kareyi kodlayıp boruyu boşaltana kadar boşta bekliyordu.
    renk: RenkGPU (renk zinciri GPU'da); yuv: boruya yuv420p, bgr: bgr24 yaz (hedef_cmd buna göre kurulmuş olmalı).
    Sonda aşama süreleri yazılır: okuma bekleme / GPU / ffmpeg (kodlama) bekleme -> darboğaz görünür."""
    torch.backends.cudnn.benchmark = True
    agirlik, olcek, _uyari = ("", "x2", "") if a.klip else esrgan_agirligi(hedef if hedef is not None else "4k")
    top = int(os.environ.get("MERT_ESRGAN_TOP") or ESRGAN_KARE_TOPU[olcek])
    print("[i] Kareler klip_buyut'tan hazır boyda geliyor" if a.klip else f"[i] ESRGAN {olcek} ({os.path.basename(agirlik)}), parti {top} kare")
    yuz, yuz_hata = yuz_net_kur() if a.yuz_net else None, []
    m = None if a.klip else ag_yukle(agirlik).cuda().eval().half()
    if m is not None:       # kanal en içte: aynı ağ, A40'ta saniyede 6,4 yerine 8,8 kare; fark yuvarlama kadar (ortalama 0,03 renk basamağı)
        getattr(m, "model", m).to(memory_format=torch.channels_last)
    doku, doku_hata = doku_kur(m) if a.doku and not fps_degisti else None, []
    # Birden çok GPU varsa kare partileri sırayla kartlara dağıtılır; çıktı sırası ve içerik değişmez
    aglar = [m] + [copy.deepcopy(m).cuda(i) for i in range(1, torch.cuda.device_count())]
    ff = subprocess.Popen(hedef_cmd, stdin=subprocess.PIPE)
    oq, yq = queue.Queue(maxsize=3), queue.Queue(maxsize=3)

    def okuyucu():
        cap = cv2.VideoCapture(kaynak)
        try:
            while True:  # ERR-FOX-05: parti parti (A40 48 GB güvenli); tüm video RAM'e alınmaz
                fr = []
                while len(fr) < top:
                    ok, f = cap.read()
                    if not ok: break
                    fr.append(f)
                if not fr: break
                oq.put(np.stack(fr))
        finally:
            cap.release(); oq.put(None)

    kirik = []

    def yazici():
        while (x := yq.get()) is not None:
            if kirik:
                continue  # ffmpeg erken kapandı: kuyruğu boşalt, ana döngü takılmasın
            try:
                ff.stdin.write(x.data)
            except (BrokenPipeError, OSError):
                kirik.append(True)
        try:
            ff.stdin.close()
        except (BrokenPipeError, OSError):
            pass

    to = threading.Thread(target=okuyucu, daemon=True); to.start()
    ty = threading.Thread(target=yazici, daemon=True); ty.start()
    renkler = [renk] + [copy.deepcopy(renk) for _ in aglar[1:]]
    for i, g in enumerate(torch.cuda.default_generators[1:], 1):
        g.manual_seed(i)            # kartların başlangıç tohumu aynıdır: film greni kareler arasında tekrarlanmasın

    @torch.no_grad()        # grad ayarı iş parçacığına özeldir, dosya başındaki kapatma burada geçmez
    def isle(k, fr, ilk):
        ag, renk = aglar[k], renkler[k]
        # BGR -> RGB GPU'da (CPU'da [:, :, ::-1] kopyası yok)
        b = torch.from_numpy(fr).cuda(k, non_blocking=True)
        b = b.permute(0, 3, 1, 2)[:, [2, 1, 0]].half() / 255.
        y = buyut(ag, b)
        if yuz is not None and not yuz_hata:
            try:
                y = yuz.yerine_koy(y, ilk)
            except Exception as e:      # yüz eki bütün büyütmeyi düşürmesin: kalan kareler yüzsüz sürer
                yuz_hata.append(e)
                ek_atla(f"Yüz netleştirme {ilk}. karede bırakıldı", e)
        if doku is not None and not doku_hata:
            try:
                y = doku.yerine_koy(y, ilk)
            except Exception as e:
                doku_hata.append(e)
                ek_atla(f"Doku tazeleme {ilk}. karede bırakıldı", e)
        if renk is not None:
            if torch.device(renk.cihaz) != y.device:
                renk.to(y.device)
            y = renk(y)
        if yuv:
            from renk_gpu import yuv420p
            return yuv420p(y, MATRIS).cpu().numpy()
        if bgr:
            y = y[:, [2, 1, 0]]
        return (y * 255).round().byte().permute(0, 2, 3, 1).contiguous().cpu().numpy()

    sure = {"okuma_bekleme": 0.0, "gpu": 0.0, "kodlama_bekleme": 0.0}
    n_kare = sira = biten = 0
    t_bas = t_haber = time.time()
    toplam, ara = _kare_sayisi(kaynak), float(os.environ.get("MERT_ILERLEME_SN", 45))
    # Her karta bir işçi: aynı kartın işleri sırayla yürür, biri işlerken diğer kartlar beklemez
    isciler = [ThreadPoolExecutor(1) for _ in aglar]
    bekleyen = collections.deque()
    try:
        while True:
            while len(bekleyen) < len(aglar):
                t = time.time(); fr = oq.get(); sure["okuma_bekleme"] += time.time() - t
                if fr is None:
                    oq.put(None)        # sıradaki okumalar da bitişi görsün
                    break
                k = sira % len(aglar); sira += 1
                bekleyen.append(isciler[k].submit(isle, k, fr, n_kare))
                n_kare += len(fr)
            if not bekleyen:
                break
            t = time.time(); cikti = bekleyen.popleft().result()
            sure["gpu"] += time.time() - t  # .cpu() eşzamanlar: GPU işi bu sürenin içinde biter
            t = time.time(); yq.put(cikti); sure["kodlama_bekleme"] += time.time() - t
            biten += len(cikti)
            if toplam > biten and time.time() - t_haber >= ara:       # daemon bu satırı Telegram'daki ilerleme mesajına yazar
                t_haber = time.time()
                dk = (t_haber - t_bas) / biten * (toplam - biten) / 60
                print(f"ILERLEME=1/2 60 fps: %{100 * biten // toplam} bitti" + (f", ~{dk:.0f} dk kaldı" if dk >= 1 else ""), flush=True)
            if kirik:  # ffmpeg kapandı: kalan kareleri boşuna büyütme
                break
    finally:
        for x in isciler:
            x.shutdown(cancel_futures=True)
        yq.put(None)
        t = time.time(); ty.join()
        # BUG-5 FIX: çıkış kodu kontrol edilir; disk doluysa kırık çıktı sonraki adıma geçmesin
        rc = ff.wait(); sure["kodlama_bekleme"] += time.time() - t
        aglar.clear(); del m; torch.cuda.empty_cache()
        top = time.time() - t_bas
        print(f"[zaman] esrgan {n_kare} kare {top:.1f} sn ({n_kare / max(top, 1e-6):.1f} kare/sn, {len(isciler)} GPU): "
              + ", ".join(f"{k} {v:.1f} sn" for k, v in sure.items())
              + f" | renk {'GPU' if renk is not None else 'ffmpeg -vf' if DOGRUDAN and renk_vf() else 'yok'}"
              + f" | boru {'yuv420p' if yuv else 'rgb24'}")
        global doku_kare, doku_atilan, doku_yuz, yuz_kare
        doku_atilan = doku.atilan if doku is not None else 0
        doku_yuz = (sum(map(len, doku.baslar.values())), doku.bas_atilan) if doku is not None and not doku_hata else (0, 0)
        yuz_kare = yuz.kare if yuz is not None and not yuz_hata else -1
        doku_kare = len(doku.uclar) if doku is not None and not doku_hata else -1
        print("HD60_ZAMAN=" + ",".join(f"{k}:{v:.1f}" for k, v in sure.items()))
    if rc != 0 or kirik:
        raise subprocess.CalledProcessError(rc or 1, "ffmpeg")


def ham_giris(pix_fmt="rgb24"):
    return ["-f", "rawvideo", "-pix_fmt", pix_fmt, "-s", f"{tw}x{th}", "-r", str(src_fps), "-i", "-"]


def rife_komutu(video, *ek):
    """RIFE her 60 fps karesini tam zamanında üretir (64 üretip 60'a düşürme yok) ve son kodlamayı da yapar."""
    vf = son_vf()
    return [sys.executable, _RIFE, "--video", video, "--ses", a.video, "--out", out_gecici, "--fps", str(a.fps), "--model", a.rife_model,
            "--atlanan", "" if fps_degisti else a.atlanan,
            "--kesmeler", "" if fps_degisti else a.kesmeler,      # yukarıda fps değiştiyse kare no'lar tutmaz
            "--crf", str(a.crf), "--preset", a.preset, "--matris", MATRIS, *(["--vf", vf] if vf else []), *ek]


def esrgan_calistir():
    if DOGRUDAN:
        renk = renk_gpu_kur()
        yuv = renk is not None and tw % 2 == 0 and th % 2 == 0  # yuv420p çift boyut ister (hedefler hep çift)
        if renk is not None:
            print(f"[i] Renk zinciri GPU'da ({a.renk_guc}{f', gren {a.gren}' if a.gren else ''}); boru "
                  f"{'yuv420p' if yuv else 'rgb24'}")
        esrgan(son_kodlama(ham_giris("yuv420p" if yuv else "rgb24"), _kare_sayisi(kaynak),
                           son_vf(renk_gpuda=renk is not None), yuv), renk=renk, yuv=yuv, hedef=a.hedef)
    else:       # büyütülen kareler beklemeden RIFE'a akar: iki adım örtüşür, kayıpsız ara dosya yazılıp okunmaz
        esrgan(rife_komutu(kaynak, "--ham", f"{tw}x{th}"), hedef=a.hedef, bgr=True)


t1 = time.time()
if a.yukseltici == "seedvr2":
    try:
        seedvr2()
    except subprocess.CalledProcessError as e:  # çoğunlukla CUDA bellek hatası (OOM)
        print(f"[!] SeedVR2 başarısız (çıkış kodu {e.returncode}, büyük olasılıkla bellek). Real-ESRGAN ile devam.")
        a.yukseltici = "esrgan"; torch.cuda.empty_cache(); t1 = time.time(); esrgan_calistir()
else:
    esrgan_calistir()
# seedvr2 ve RIFE geçişleri RenkGPU kullanmaz (yalnız DOGRUDAN+ESRGAN'daki GPU renk zinciri ffmpeg -vf'i
# atlar); bu nedenle burada renk_gpuda=False — renk + başlık/altyazı her ikisi de ffmpeg -vf ile girer.
_vf = son_vf(renk_gpuda=False)
if DOGRUDAN and a.yukseltici == "seedvr2":  # SeedVR2 çıktısı (kayıpsız up.mkv) tek geçişte son dosyaya
    subprocess.run(son_kodlama(["-i", up], _kare_sayisi(up), _vf), check=True)
t_up = time.time() - t1
print(f"[i] Büyütme bitti ({a.yukseltici}{', tek geçiş son kodlama' if DOGRUDAN else ''}): {w}x{h} -> {tw}x{th} "
      f"(x264 {a.preset}, {os.cpu_count()} çekirdek, {time.time()-t0:.0f} sn)")
if not DOGRUDAN and a.yukseltici == "seedvr2":     # ESRGAN'da RIFE büyütmeyle birlikte çalıştı
    subprocess.run(rife_komutu(up), check=True)
if _vf:
    print(f"[✓] Renk/başlık/altyazı son kodlamada uygulandı ({a.renk_guc}{f', gren {a.gren}' if a.gren else ''})")
os.replace(out_gecici, out)  # yalnız bütün adımlar başarılıysa son dosya adına
print(f"[✓] {a.hedef} {a.fps} fps hazır: {out}  ({time.time()-t0:.0f} sn)")
# Üretim yalnız çıktının sonunu görür (son 700 harf): notlara giden her satır burada yazılır
if a.yuz_net:
    print(f"YUZ_NET={yuz_kare}")        # netleştirilen yüz karesi; -1 = çalışmadı
if a.hareket_net:
    print(f"HAREKET_NET={net_kare},{net_atlanan}")
if a.doku:
    print(f"DOKU={doku_kare},{doku_atilan}")      # dokusu tazelenen kare (-1 = çalışmadı), tutmadığı için kullanılmayan çizim
    if any(doku_yuz):
        print("KIMLIK={},{}".format(*doku_yuz))   # portresine döndürülen yüz, tutmadığı için videodaki gibi kalan
if atlanan_ek:
    print("ATLANAN=" + " / ".join(atlanan_ek)[:240])
print(f"ADIM_SN=hareket netleştirme {t_net:.0f} sn, büyütme ve {a.fps} fps {t_up:.0f} sn, kart belleği en çok {torch.cuda.max_memory_allocated() / 2**30:.0f} GB")
print(f"UPSCALE_SN={t_up:.1f}")
print(f"UPSCALER={a.yukseltici}")  # gerçekte kullanılan büyütücü (düşme olduysa esrgan)
