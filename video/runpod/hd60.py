#!/usr/bin/env python3
"""Videoyu 1080p + sabit 60 fps yapar: büyütme -> 1080p -> RIFE (tam zamanlı ara kare, kare atma yok) -> 60 fps.
  python hd60.py --video outputs/x.mp4  [--out outputs/x_1080p60.mp4] [--upscaler esrgan|seedvr2]
  4K/24: python hd60.py --video x.mp4 --hedef 4k --fps 24
Büyütücü: esrgan (varsayılan, hızlı, kare kare) ya da seedvr2 (maksimum kalite, kareleri gruplar halinde işler, en yavaş;
önce bir kez: bash /workspace/video/seedvr2_kurulum.sh)."""
import argparse, atexit, os, queue, shutil, subprocess, sys, tempfile, threading, time
import cv2, numpy as np, torch
W = "/workspace/loras/RealESRGAN_x2plus.pth"
HEDEFLER = {"1080p": (1920, 1080), "4k": (3840, 2160)}  # yatay (genişlik, yükseklik); dikeyde yer değişir
# Hedefe göre renk varsayılanı (profil, gren). 4K: orta + hafif 35mm gren (karar 7 Ara: seedance cildi ve
# CFG 5 sinema çıktısını kırmızı-turuncuya yakıyordu; seedance yalnız --renk-guc/MERT_RENK_PROFIL ile),
# renk düzeltme büyütücüden bağımsız açık. 1080p değişmedi (orta, gren yok; renk yalnız seedvr2/--renk-duzelt ile).
RENK_VARSAYILAN = {"1080p": ("orta", 0), "4k": ("orta", 4)}
# Son kodlamanın x264 preset'i (crf 16). 4K'da "slow" 4 çekirdekte ~0.5 kare/sn (48 karelik 4K: slow 91 sn,
# medium 33 sn); eskiden 4K iki kez slow kodlanıyordu (24->24 RIFE geçişi + ayrı renk geçişi). Tek geçiş
# medium, iki geçiş slow'dan hem hızlı hem referansa daha yakın (bir kayıplı kuşak az): tests/test_hd60_hiz.py.
SON_PRESET = {"1080p": "slow", "4k": "medium"}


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
p.add_argument("--hedef", choices=list(HEDEFLER), default="1080p", help="Çıktı boyutu: 1080p (1920x1080) | 4k (3840x2160)")
p.add_argument("--rife-model", default=os.environ.get("RIFE_MODEL", "4.26"), help="4.26 (varsayılan) | 4.25 | 4.26-heavy")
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
p.add_argument("--preset", default=None,
               help="Son x264 kodlama hızı (varsayılan: SON_PRESET[hedef]; ortam: HD60_PRESET)")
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
atexit.register(shutil.rmtree, tmp, True)  # kayıpsız 1080p ara dosya GB'larca yer tutar; hata olsa da sil
atexit.register(lambda: os.path.exists(out_gecici) and os.remove(out_gecici))  # hata: yarım çıktı kalmasın
# Ara dosya kayıpsız (x264 qp 0): eski mp4v ara kodlaması kaliteyi her adımda düşürüyordu
KAYIPSIZ = ["-c:v", "libx264", "-preset", "ultrafast", "-qp", "0", "-pix_fmt", "yuv420p"]
# Hedef fps kaynaktan düşükse (4K/24 için 60 fps klipler) önce kaynak çözünürlükte fps düşür:
# aksi halde atılacak her kare de büyütülüyor (60->24'te iş 2.5 kat). Kare atan ffmpeg fps filtresi
# yerine RIFE: 60/24 = 2.5 olduğu için en yakın kareyi seçmek 2-3-2-3 aralıklı takılma (judder) verir,
# RIFE her 24 fps karesini tam zamanında üretir. Kayıpsız (crf 0).
# 4K'da hedef fps kaynaktan YÜKSEKSE de (ör. 16->24) RIFE büyütmeden önce kaynak çözünürlükte yapılır:
# 4K'da RIFE akışı zaten 0.5 ölçekte (~1920x1080) hesaplıyor, kaynakta 720p tam ölçek benzer ayrıntı verir;
# kazanç kayıpsız 4K ara dosyanın ve 4K RIFE geçişinin kalkması, kareler tek son kodlamaya gider.
# 1080p/60 değişmedi: orada RIFE büyütülmüş 1080p karede (tam ölçek akış) daha ayrıntılı ara kare üretir.
kaynak = a.video
_RIFE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rife_interp.py")
if src_fps and (a.fps < src_fps - 0.5 or (a.hedef == "4k" and abs(a.fps - src_fps) >= 0.01)):
    kaynak = os.path.join(tmp, "fps.mp4")
    subprocess.run([sys.executable, _RIFE, "--video", a.video, "--out", kaynak, "--fps", str(a.fps),
                    "--model", a.rife_model, "--crf", "0", "--preset", "ultrafast"], check=True)
    print(f"[i] Kaynak {src_fps:.2f} fps -> {a.fps} fps (büyütmeden önce, RIFE)")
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


def renk_vf():
    """Son kodlamaya eklenecek renk filtresi (renk_duzenle.renk_filtreleri ile aynı zincir) ya da None."""
    if not _yapilacak_renk():
        return None
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import renk_duzenle
    profil = renk_duzenle.PROFILLER.get(a.renk_guc, renk_duzenle.PROFILLER[renk_duzenle.VARSAYILAN_PROFIL])
    return ",".join(renk_duzenle.renk_filtreleri(profil, a.gren))


# Hedef fps kaynağa eşitse (4K/24: üretim zaten 24 fps; ya da fps yukarıda RIFE ile düşürüldüyse) RIFE'ın
# yapacağı iş yok: büyütülen kareler doğrudan son kodlamaya gider (kayıpsız 4K ara dosya, onun kodlanıp
# geri çözülmesi ve 24->24 RIFE geçişi atlanır). Aksi halde (1080p/60) RIFE ara kare üretir ve son kodlamayı yapar.
DOGRUDAN = bool(src_fps) and abs(src_fps - a.fps) < 0.01


def _video_kodlayici(crf, preset):
    """kodlayici.video_kodlayici (NVENC varsa GPU); modül bulunamazsa eski libx264 argümanları."""
    try:
        from kodlayici import video_kodlayici
    except ImportError:
        return ["-c:v", "libx264", "-preset", preset, "-crf", str(crf)]
    return video_kodlayici(crf, preset)


def son_kodlama(giris_args, n_kare, vf):
    """Son mp4 kodlaması için ffmpeg komutu (rife_interp ile aynı ses kuralları: apad + -shortest + -t)."""
    cmd = ["ffmpeg", "-y", "-loglevel", "error", *giris_args, "-i", a.video,
           "-map", "0:v:0", "-map", "1:a?", *(["-vf", vf] if vf else []),
           *_video_kodlayici(16, a.preset), "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-af", "apad", "-shortest", "-movflags", "+faststart"]
    if n_kare > 0 and src_fps:
        cmd += ["-t", f"{n_kare / src_fps:.6f}"]
    return cmd + [out_gecici]


def _kare_sayisi(yol):
    c = cv2.VideoCapture(yol); n = int(c.get(cv2.CAP_PROP_FRAME_COUNT)); c.release()
    return n


def esrgan(hedef_cmd):
    """Real-ESRGAN x2 + boyutlandırma. Okuma, GPU ve ffmpeg'e yazma ayrı iş parçacıklarında örtüşür:
    eskiden GPU, ffmpeg 4K kareyi kodlayıp boruyu boşaltana kadar boşta bekliyordu."""
    from spandrel import ModelLoader
    torch.backends.cudnn.benchmark = True
    m = ModelLoader().load_from_file(W).cuda().eval().half()
    ff = subprocess.Popen(hedef_cmd, stdin=subprocess.PIPE)
    oq, yq = queue.Queue(maxsize=3), queue.Queue(maxsize=3)

    def okuyucu():
        cap = cv2.VideoCapture(kaynak)
        try:
            while True:  # ERR-FOX-05: 8'er kare (A40 48 GB güvenli; eski: 4); tüm video RAM'e alınmaz
                fr = []
                while len(fr) < 8:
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
    try:
        while (fr := oq.get()) is not None:
            # BGR -> RGB GPU'da (CPU'da [:, :, ::-1] kopyası yok)
            b = torch.from_numpy(fr).cuda(non_blocking=True).permute(0, 3, 1, 2)[:, [2, 1, 0]].half() / 255.
            y = m(b).clamp(0, 1).float()
            y = torch.nn.functional.interpolate(y, size=(th, tw), mode="bicubic", antialias=True).clamp(0, 1)
            yq.put((y * 255).round().byte().permute(0, 2, 3, 1).contiguous().cpu().numpy())
            if kirik:  # ffmpeg kapandı: kalan kareleri boşuna büyütme
                break
    finally:
        yq.put(None); ty.join()
        # BUG-5 FIX: çıkış kodu kontrol edilir; disk doluysa kırık çıktı sonraki adıma geçmesin
        rc = ff.wait()
        del m; torch.cuda.empty_cache()
    if rc != 0 or kirik:
        raise subprocess.CalledProcessError(rc or 1, "ffmpeg")


def ham_giris():
    return ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{tw}x{th}", "-r", str(src_fps), "-i", "-"]


def esrgan_calistir():
    if DOGRUDAN:
        esrgan(son_kodlama(ham_giris(), _kare_sayisi(kaynak), renk_vf()))
    else:
        esrgan(["ffmpeg", "-y", "-loglevel", "error", *ham_giris(), *KAYIPSIZ, up])


t1 = time.time()
if a.yukseltici == "seedvr2":
    try:
        seedvr2()
    except subprocess.CalledProcessError as e:  # çoğunlukla CUDA bellek hatası (OOM)
        print(f"[!] SeedVR2 başarısız (çıkış kodu {e.returncode}, büyük olasılıkla bellek). Real-ESRGAN ile devam.")
        a.yukseltici = "esrgan"; torch.cuda.empty_cache(); t1 = time.time(); esrgan_calistir()
else:
    esrgan_calistir()
_vf = renk_vf()
if DOGRUDAN and a.yukseltici == "seedvr2":  # SeedVR2 çıktısı (kayıpsız up.mkv) tek geçişte son dosyaya
    subprocess.run(son_kodlama(["-i", up], _kare_sayisi(up), _vf), check=True)
t_up = time.time() - t1
print(f"[i] Büyütme bitti ({a.yukseltici}{', tek geçiş son kodlama' if DOGRUDAN else ''}): {w}x{h} -> {tw}x{th} "
      f"(x264 {a.preset}, {os.cpu_count()} çekirdek, {time.time()-t0:.0f} sn)")
if not DOGRUDAN:
    # RIFE her 60 fps karesini tam zamanında üretir (64 üretip 60'a düşürme yok) ve son kodlamayı da yapar
    subprocess.run([sys.executable, _RIFE,
                    "--video", up, "--ses", a.video, "--out", out_gecici, "--fps", str(a.fps), "--model", a.rife_model,
                    "--crf", "16", "--preset", a.preset, *(["--vf", _vf] if _vf else [])], check=True)
if _vf:
    print(f"[✓] Renk düzeltme ({a.renk_guc}{f', gren {a.gren}' if a.gren else ''}) son kodlamada uygulandı")
os.replace(out_gecici, out)  # yalnız bütün adımlar başarılıysa son dosya adına
print(f"[✓] {a.hedef} {a.fps} fps hazır: {out}  ({time.time()-t0:.0f} sn)")
print(f"UPSCALE_SN={t_up:.1f}")
print(f"UPSCALER={a.yukseltici}")  # gerçekte kullanılan büyütücü (düşme olduysa esrgan)
