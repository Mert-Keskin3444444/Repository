#!/usr/bin/env python3
"""Videoyu 1080p + sabit 60 fps yapar: büyütme -> 1080p -> RIFE (tam zamanlı ara kare, kare atma yok) -> 60 fps.
  python hd60.py --video outputs/x.mp4  [--out outputs/x_1080p60.mp4] [--upscaler esrgan|seedvr2]
  4K/24: python hd60.py --video x.mp4 --hedef 4k --fps 24
Büyütücü: esrgan (varsayılan, hızlı, kare kare) ya da seedvr2 (maksimum kalite, kareleri gruplar halinde işler, en yavaş;
önce bir kez: bash /workspace/video/seedvr2_kurulum.sh)."""
import argparse, atexit, os, shutil, subprocess, sys, tempfile, time
import cv2, numpy as np, torch
W = "/workspace/loras/RealESRGAN_x2plus.pth"
HEDEFLER = {"1080p": (1920, 1080), "4k": (3840, 2160)}  # yatay (genişlik, yükseklik); dikeyde yer değişir
# Hedefe göre renk varsayılanı (profil, gren). 4K: orta + hafif 35mm gren (karar 7 Ara: seedance cildi ve
# CFG 5 sinema çıktısını kırmızı-turuncuya yakıyordu; seedance yalnız --renk-guc/MERT_RENK_PROFIL ile),
# renk düzeltme büyütücüden bağımsız açık. 1080p değişmedi (orta, gren yok; renk yalnız seedvr2/--renk-duzelt ile).
RENK_VARSAYILAN = {"1080p": ("orta", 0), "4k": ("orta", 4)}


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
a = p.parse_args()
a.renk_guc, a.gren = renk_ayari(a.hedef, a.renk_guc, a.gren)
SV_R, SV_M = "/workspace/apps/SeedVR2", "/workspace/models/SEEDVR2"
out = a.out or os.path.splitext(a.video)[0] + f"_{a.hedef}{a.fps}.mp4"
t0 = time.time(); torch.set_grad_enabled(False)
cap = cv2.VideoCapture(a.video); src_fps = cap.get(cv2.CAP_PROP_FPS)
w, h = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)); cap.release()
_uzun, _kisa = HEDEFLER[a.hedef]
tw, th = (_uzun, _kisa) if w >= h else (_kisa, _uzun)
tmp = tempfile.mkdtemp(); up = os.path.join(tmp, "up.mkv")
atexit.register(shutil.rmtree, tmp, True)  # kayıpsız 1080p ara dosya GB'larca yer tutar; hata olsa da sil
# Ara dosya kayıpsız (x264 qp 0): eski mp4v ara kodlaması kaliteyi her adımda düşürüyordu
KAYIPSIZ = ["-c:v", "libx264", "-preset", "ultrafast", "-qp", "0", "-pix_fmt", "yuv420p"]
# Hedef fps kaynaktan düşükse (4K/24 için 60 fps klipler) önce kaynak çözünürlükte fps düşür:
# aksi halde atılacak her kare de büyütülüyor (60->24'te iş 2.5 kat). Kare atan ffmpeg fps filtresi
# yerine RIFE: 60/24 = 2.5 olduğu için en yakın kareyi seçmek 2-3-2-3 aralıklı takılma (judder) verir,
# RIFE her 24 fps karesini tam zamanında üretir. Kayıpsız (crf 0); son adımdaki RIFE 24->24 kopyalar.
kaynak = a.video
_RIFE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "rife_interp.py")
if src_fps and a.fps < src_fps - 0.5:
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


def esrgan():
    from spandrel import ModelLoader
    m = ModelLoader().load_from_file(W).cuda().eval().half()
    cap = cv2.VideoCapture(kaynak)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{tw}x{th}",
                           "-r", str(src_fps), "-i", "-", *KAYIPSIZ, up], stdin=subprocess.PIPE)
    while True:  # ERR-FOX-05: 8'er kare oku (A40 48 GB güvenli; eski: 4), büyüt, ffmpeg'e ham yaz (tüm video RAM'e alınmaz)
        fr = []
        while len(fr) < 8:
            ok, f = cap.read()
            if not ok: break
            fr.append(f)
        if not fr: break
        b = torch.from_numpy(np.stack([x[:, :, ::-1] for x in fr]).copy()).cuda().permute(0, 3, 1, 2).half() / 255.
        y = m(b).clamp(0, 1).float()
        y = torch.nn.functional.interpolate(y, size=(th, tw), mode="bicubic", antialias=True).clamp(0, 1)
        ff.stdin.write((y * 255).round().byte().permute(0, 2, 3, 1).contiguous().cpu().numpy().tobytes())
    ff.stdin.close()
    # BUG-5 FIX: çıkış kodu kontrol edilmiyordu; disk doluysa kırık up.mkv RIFE'a geçiyordu
    rc = ff.wait()
    cap.release(); del m; torch.cuda.empty_cache()
    if rc != 0:
        raise subprocess.CalledProcessError(rc, "ffmpeg")


# PRE-RIFE OPTİMİZASYONU: ESRGAN + 4K ise RIFE'ı önce 480p'de çalıştır, sonra ESRGAN upscale.
# Eski sıra: ESRGAN(480p→4K) → RIFE(4K) → ~200-400s (4K kare başına yavaş).
# Yeni sıra: RIFE(480p) → ESRGAN(480p→4K) → ffmpeg mux → ~15-45s.
_pre_rife = (a.yukseltici == "esrgan") and (a.hedef == "4k")
if _pre_rife:
    prerife = os.path.join(tmp, "prerife.mp4")
    subprocess.run([sys.executable, _RIFE, "--video", kaynak, "--out", prerife,
                    "--fps", str(a.fps), "--model", a.rife_model, "--crf", "0", "--preset", "ultrafast"],
                   check=True)
    print(f"[i] Ön-RIFE (480p, {a.fps} fps) bitti: {time.time()-t0:.0f} sn")
    kaynak = prerife  # esrgan() bu interpolasyonlu kaynağı işler

t1 = time.time()
if a.yukseltici == "seedvr2":
    try:
        seedvr2()
    except subprocess.CalledProcessError as e:  # çoğunlukla CUDA bellek hatası (OOM)
        print(f"[!] SeedVR2 başarısız (çıkış kodu {e.returncode}, büyük olasılıkla bellek). Real-ESRGAN ile devam.")
        a.yukseltici = "esrgan"; torch.cuda.empty_cache(); t1 = time.time(); esrgan()
else:
    esrgan()
t_up = time.time() - t1
print(f"[i] Büyütme bitti ({a.yukseltici}): {w}x{h} -> {tw}x{th} ({time.time()-t0:.0f} sn)")
if _pre_rife:
    # Ön-RIFE zaten doğru fps'te; sadece ses ekle + son kodla (4K RIFE'ı atla → ~200s tasarruf)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error",
                    "-i", up, "-i", a.video,
                    "-map", "0:v", "-map", "1:a?",
                    "-c:v", "libx264", "-crf", "16", "-preset", "slow",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
else:
    # RIFE her 60 fps karesini tam zamanında üretir (64 üretip 60'a düşürme yok) ve son kodlamayı da yapar
    subprocess.run([sys.executable, _RIFE,
                    "--video", up, "--ses", a.video, "--out", out, "--fps", str(a.fps), "--model", a.rife_model,
                    "--crf", "16", "--preset", "slow"], check=True)
print(f"[✓] {a.hedef} {a.fps} fps hazır: {out}  ({time.time()-t0:.0f} sn)")
print(f"UPSCALE_SN={t_up:.1f}")
print(f"UPSCALER={a.yukseltici}")  # gerçekte kullanılan büyütücü (düşme olduysa esrgan)

# Renk düzeltme: SeedVR2 kullanıldıysa ya da hedef 4K ise varsayılan olarak açık; --no-renk ile kapatılır
_yapilacak_renk = (not a.no_renk) and (a.renk_duzelt or a.yukseltici == "seedvr2" or a.hedef == "4k")
if _yapilacak_renk:
    _renk_script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "renk_duzenle.py")
    if os.path.exists(_renk_script):
        _renk_out = os.path.splitext(out)[0] + "_renk.mp4"
        _r = subprocess.run(
            [sys.executable, _renk_script, "--video", out, "--out", _renk_out,
             "--guc", a.renk_guc, "--gren", str(a.gren)],
            check=False,
        )
        if _r.returncode == 0 and os.path.exists(_renk_out):
            # Renk düzeltmeli versiyonu orijinalin yerine geçir (aynı isim)
            os.replace(_renk_out, out)
            print(f"[✓] Renk düzeltme ({a.renk_guc}) uygulandı: {out}  ({time.time()-t0:.0f} sn)")
        else:
            print("[!] Renk düzeltme başarısız; orijinal korunuyor.")
