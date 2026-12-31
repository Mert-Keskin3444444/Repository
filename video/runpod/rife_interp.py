#!/usr/bin/env python3
"""RIFE ile ara kare üretir (akıcı / sabit fps video). Ses varsa korunur.

  akicilastir --video outputs/x.mp4 --fps 60          # 16 fps -> tam 60 fps (kare atma yok)
  akicilastir --video outputs/x.mp4 --multi 2         # 16 fps -> 32 fps (eski kullanım)
  akicilastir --video outputs/x.mp4 --fps 60 --model 4.25

Nasıl çalışır:
  * Her çıkış karesi j'nin zamanı j/hedef_fps'tir. Kaynakta denk geldiği nokta p = j*kaynak/hedef;
    i = floor(p) ile i+1 arasında, t = p - i anında RIFE doğrudan o anı üretir. Böylece önce 64 fps
    üretip 60'a düşürmek (düzensiz kare atma = mikro takılma) olmaz; kareler eşit aralıklıdır.
  * Sahne kesmesinde (iki kare çok farklıysa) ara kare uydurulmaz, en yakın gerçek kare kullanılır.
  * Kareler akış halinde işlenir (RAM'e tüm video yüklenmez), çıkış ffmpeg'e ham olarak borulanır
    (ara mp4v sıkıştırma kaybı yok). GPU'da fp16 + kare çiftindeki tüm ara anlar tek seferde.
"""
import argparse, atexit, importlib.util, math, os, queue, subprocess, sys, threading, time
from fractions import Fraction
import cv2, numpy as np, torch
from torch.nn import functional as F
import atlanan_kare

RIFE_REPO = os.environ.get("RIFE_REPO", "/workspace/apps/Practical-RIFE")
MODEL_ROOT = os.environ.get("RIFE_MODELS", "/workspace/apps/rife_models")
# 4.26 kurulumun ilk sürümünden beri Practical-RIFE/train_log altında; diğerleri rife_models/<ad>/
MODELS = {"4.26": os.path.join(RIFE_REPO, "train_log"),
          "4.25": os.path.join(MODEL_ROOT, "4.25"),
          "4.26-heavy": os.path.join(MODEL_ROOT, "4.26-heavy")}
# 4.26-heavy'ye varsayılan olarak geçiş denendi ama pod A/B'si (Y1, 14 Ara) reddetti: netlik/ghosting
# farkı ölçüm gürültüsü altında (~%0.1), süre heavy'de ~3x+ yavaş — maliyet/fayda negatif (faz_j.md).
# VARSAYILAN "4.26" kalıyor; --rife-model 4.26-heavy / 4.25 ile elle seçilebilir, artık kurulu
# değilse sys.exit yerine aşağıdaki genel yedek düşmesiyle güvenle "4.26"ya döner.
VARSAYILAN_MODEL = "4.26"
RIFE_MODEL_YEDEK_UYARISI = ("RIFE modeli {ad} ({yol}) yok: interpolasyon 4.26 ile yapılıyor, "
                      "hızlı/ince hareketlerde (el vb.) biraz daha fazla ghosting kalabilir (FAZ K-3). "
                      "Kurmak için rife_models/{ad}/ altına ilgili ağırlıkları kopyalayın.")
# Not: bu, iş akışındaki job["rife_yedek"] (RIFE subprocess ÇÖKTÜĞÜNDE kare tekrarına düşme, QC P0 veto)
# ile KARIŞTIRILMAMALI — burası yalnız istenen MODEL DOSYASI kurulu değilse başka (yine gerçek
# interpolasyon yapan) bir RIFE modeline düşmeyi anlatır; video kalitesi/60fps'i bozmaz, veto gerekmez.


def _kodlama_ffmpeg():
    """Son kodlamanın ffmpeg ikilisi (kodlayici.kodlama_ffmpeg: NVENC yapabilen); modül yoksa PATH'teki."""
    try:
        from kodlayici import kodlama_ffmpeg
    except ImportError:
        return "ffmpeg"
    return kodlama_ffmpeg()


def _video_kodlayici(crf, preset):
    """kodlayici.video_kodlayici (NVENC varsa GPU); modül bulunamazsa eski libx264 argümanları."""
    try:
        from kodlayici import video_kodlayici
    except ImportError:
        return ["-c:v", "libx264", "-preset", preset, "-crf", str(crf)]
    return video_kodlayici(crf, preset)


def _renk_cikisi(kaynak, matris=None):
    """(son süzgeç | None, etiket argümanları). Çıktı kaynağın renk uzayında kalır: BT.709 etiketli kaynak 709 yazılır ve
    etiketlenir, etiketsiz kaynak eskisi gibi. matris: kareler başka videodan geldiyse (hd60) onun matrisi."""
    try:
        import kodlayici
    except ImportError:
        return None, []
    matris = matris or kodlayici.renk_matrisi(kaynak)
    return (kodlayici.bt709_suzgeci(matris), kodlayici.BT709_ETIKET) if matris else (None, [])


def model_yukle(ad_veya_yol, dev):
    """(net, model_dizini, yedek_uyarisi|None) döner. İstenen model kurulu değilse, her zaman
    kurulumla birlikte gelen "4.26"ya güvenli şekilde düşer (sys.exit yerine) — ESRGAN x4plus/x2plus
    yedek deseniyle aynı (hd60.esrgan_agirligi): yalnız kurulu olmayan pod'larda görülür, varsayılan
    (4.26-heavy kurulu) akışı asla bozmaz."""
    ad = ad_veya_yol
    d = MODELS.get(ad, ad)
    uyari = None
    if not os.path.exists(os.path.join(d, "flownet.pkl")) and d != MODELS["4.26"]:
        uyari = RIFE_MODEL_YEDEK_UYARISI.format(ad=ad, yol=d)
        print(f"[!] {uyari}")
        print(f"RIFE_MODEL_YEDEK={uyari}")
        ad, d = "4.26", MODELS["4.26"]
    if not os.path.exists(os.path.join(d, "flownet.pkl")):
        sys.exit(f"[x] RIFE modeli yok: {d}")
    sys.path.insert(0, RIFE_REPO)  # model/warplayer.py
    spec = importlib.util.spec_from_file_location("ifnet_" + str(abs(hash(d))), os.path.join(d, "IFNet_HDv3.py"))
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    net = mod.IFNet()
    sd = torch.load(os.path.join(d, "flownet.pkl"), map_location="cpu")
    sd = {k.replace("module.", ""): v for k, v in sd.items()}
    # Kontrol noktaları yalnızca eğitimde kullanılan "teacher.*" ve "caltime.*" ağırlıklarını da içerir; onlar atılır,
    # geri kalanı strict=True ile yüklenir: yanlış/eksik ağırlık sessizce yarım yüklenmesin.
    sd = {k: v for k, v in sd.items() if not k.startswith(("teacher.", "caltime."))}
    try:
        net.load_state_dict(sd, strict=True)
    except RuntimeError as e:
        sys.exit(f"[x] {d}/flownet.pkl bu IFNet_HDv3.py ile uyumsuz:\n{str(e)[:600]}")
    return net.eval().to(dev), d, uyari


def sahne_farki(a, b):
    """Küçültülmüş gri karelerde ortalama mutlak fark (0-1)."""
    ka = cv2.resize(cv2.cvtColor(a, cv2.COLOR_BGR2GRAY), (64, 36), interpolation=cv2.INTER_AREA)
    kb = cv2.resize(cv2.cvtColor(b, cv2.COLOR_BGR2GRAY), (64, 36), interpolation=cv2.INTER_AREA)
    return float(np.abs(ka.astype(np.float32) - kb.astype(np.float32)).mean() / 255.)


# --- yavaş hareket düzeltmesi -------------------------------------------------
# RIFE 4.26, kareden kareye ~1-4 piksellik yavaş harekette (kamera kayması) istenen anı tutturamıyor, en yakın gerçek
# kareye yapışıyor: 0.2/0.4/0.6/0.8 yerine 0.05/0.16/0.86/0.96 (ölçüm 23 Ara). Göz bunu 24 fps takılması olarak görür.
# Bu bölgelerde hareket piksel altı hassasiyetle ölçülür (Lucas-Kanade, RIFE akışından başlayarak) ve kare o hareketin
# tam t anına taşınır; hızlı ya da ölçümün tutmadığı bölgede RIFE'ın kendi sonucu kalır.
YAVAS_PX = 6.0          # bu hızın üstü tamamen RIFE; yarısının altı tamamen ölçülen hareket


def _tasi(x, akis):
    h, w = x.shape[-2:]
    gy, gx = torch.meshgrid(torch.arange(h, device=x.device, dtype=torch.float32),
                            torch.arange(w, device=x.device, dtype=torch.float32), indexing="ij")
    izgara = torch.stack(((gx + akis[:, 0]) * 2 / (w - 1) - 1, (gy + akis[:, 1]) * 2 / (h - 1) - 1), -1)
    return F.grid_sample(x, izgara, mode="bilinear", padding_mode="border", align_corners=True)


def _kutu(x, r=10):
    # Kare ortalama, dikey ve yatay iki geçişte aynı sonucu verir: piksel başına 441 yerine 42 okuma
    x = F.avg_pool2d(x, (2 * r + 1, 1), 1, (r, 0), count_include_pad=False)
    return F.avg_pool2d(x, (1, 2 * r + 1), 1, (0, r), count_include_pad=False)


def _hareket_olc(I0, I1, H, tur=4):
    """I0 -> I1 hareketi (piksel, orta an ızgarasında); H başlangıç tahmini."""
    g0, g1 = I0.mean(1, keepdim=True), I1.mean(1, keepdim=True)
    for _ in range(tur):
        a, b = _tasi(g0, -H / 2), _tasi(g1, H / 2)
        orta, fark = F.avg_pool2d((a + b) / 2, 3, 1, 1), F.avg_pool2d(b - a, 3, 1, 1)
        dx = F.pad((orta[..., 2:] - orta[..., :-2]) / 2, (1, 1))
        dy = F.pad((orta[..., 2:, :] - orta[..., :-2, :]) / 2, (0, 0, 1, 1))
        xx, yy, xy, xf, yf = (_kutu(q) for q in (dx * dx, dy * dy, dx * dy, dx * fark, dy * fark))
        xx, yy = xx + 1e-6, yy + 1e-6
        det = xx * yy - xy * xy
        H = H - torch.cat(((yy * xf - xy * yf) / det, (xx * yf - xy * xf) / det), 1).clamp(-1, 1)
    return H


def esit_aralikli(I0, I1, ts, rife, akis):
    """rife: ts (n,1,1,1) anlarındaki RIFE kareleri; akis: RIFE'ın t=0.5 akışı (1,4,H,W). Düzeltilmiş (n,3,H,W)."""
    I0, I1, rife, akis = I0.float(), I1.float(), rife.float(), akis.float()
    ilk = akis[:, 2:4] - akis[:, :2]
    H = _hareket_olc(I0, I1, ilk)
    hata = _kutu((_tasi(I1, H / 2) - _tasi(I0, -H / 2)).abs().mean(1, keepdim=True))
    rife_hata = _kutu((_tasi(I1, akis[:, 2:4]) - _tasi(I0, akis[:, :2])).abs().mean(1, keepdim=True))
    pay = ((YAVAS_PX - H.norm(dim=1, keepdim=True)) / (YAVAS_PX / 2)).clamp(0, 1)
    pay = pay * ((1.15 * rife_hata + 0.004 - hata) / 0.004).clamp(0, 1)          # iki kare RIFE'daki kadar örtüşmeli
    pay = _kutu(pay * ((H - ilk).norm(dim=1, keepdim=True) < 2), 6)
    kareler = []
    for t, r in zip(ts, rife):          # tek tek: 1080p'de bellek taşmasın
        kareler.append(r[None] * (1 - pay) + pay * (_tasi(I0, -t * H) * (1 - t) + _tasi(I1, (1 - t) * H) * t))
    return torch.cat(kareler)


def kare_okuyucu(yol, q, boru=None, boyut=None):
    """Kareleri kuyruğa koyar: dosyadan ya da `boru`dan (ham bgr24, boyut = (h, w))."""
    if boru is None:
        cap = cv2.VideoCapture(yol)
        while True:
            ok, f = cap.read()
            if not ok: break
            q.put(f)
    else:
        while boru.readinto(f := np.empty((*boyut, 3), np.uint8)) == f.size:
            q.put(f)
    q.put(None); q.put(None)  # iki kez: kaynak boşsa hem f0 hem f1 okuması dönsün (takılma olmasın)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--video", required=True); p.add_argument("--out", default=None)
    p.add_argument("--fps", type=float, default=0, help="Hedef sabit fps (ör. 60). Verilirse --multi yok sayılır")
    p.add_argument("--multi", type=int, default=2, help="Kaynak fps'i katlar (--fps verilmezse)")
    p.add_argument("--model", default=VARSAYILAN_MODEL, help="4.26 (varsayılan) | 4.25 | 4.26-heavy | klasör yolu")
    p.add_argument("--scale", type=float, default=0, help="Akış çözünürlüğü: 0=otomatik (4K'da 0.5), 0.5, 1.0")
    p.add_argument("--sahne", type=float, default=0.2, help="Sahne kesmesi eşiği (0 kapatır)")
    p.add_argument("--kesmeler", default="", help="Bilinen sahne başlangıçları (kaynak kare no, virgülle): benzer sahneler "
                                                  "arasındaki kesmeyi --sahne eşiği kaçırıp iki sahneyi karıştırıyordu")
    p.add_argument("--atlanan", default="", help="Modelin kare atladığı adımlar (kaynak kare no, virgülle; atlanan_kare.py): iki kat uzun gösterilir")
    p.add_argument("--fp32", action="store_true", help="GPU'da fp16 yerine fp32 (daha yavaş, neredeyse aynı)")
    p.add_argument("--crf", type=int, default=18); p.add_argument("--preset", default="medium")
    p.add_argument("--ses", default=None, help="Sesin alınacağı dosya (varsayılan: --video)")
    p.add_argument("--vf", default=None,
                   help="Son kodlamada uygulanacak ffmpeg video filtresi (hd60 renk düzeltmesi: ayrı bir "
                        "yeniden kodlama geçişi ve onun kalite kaybı olmasın)")
    p.add_argument("--matris", choices=["bt709", "bt601"], default=None,
                   help="Kareleri bu matrisle yaz ve BT.709 etiketle (varsayılan: --video'nun etiketine göre; hd60 kullanır)")
    p.add_argument("--ham", default=None, metavar="GxY",
                   help="Kareler standart girdiden bu boyutta ham bgr24 gelir (hd60 büyütürken yollar); fps, kare sayısı ve ses --video'dan")
    p.add_argument("--cpu", action="store_true", help="Test için CPU'da çalıştır")
    a = p.parse_args()

    kesmeler = {int(k) for k in a.kesmeler.split(",") if k}
    boru = None
    if a.ham:       # başlatılan ffmpeg'ler standart girdiyi devralıp kareleri yutmasın
        boru = os.fdopen(os.dup(0), "rb")
        os.dup2(os.open(os.devnull, os.O_RDONLY), 0)

    dev = torch.device("cpu" if a.cpu or not torch.cuda.is_available() else "cuda")
    torch.set_grad_enabled(False)
    if dev.type == "cuda": torch.backends.cudnn.benchmark = True
    half = dev.type == "cuda" and not a.fp32

    cap = cv2.VideoCapture(a.video)
    src = Fraction(cap.get(cv2.CAP_PROP_FPS)).limit_denominator(1001)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    if w <= 0 or h <= 0 or src <= 0:
        sys.exit(f"[x] Video okunamadı (yok ya da bozuk): {a.video}")
    if a.ham:
        w, h = map(int, a.ham.split("x"))
    dst = Fraction(a.fps).limit_denominator(1001) if a.fps > 0 else src * a.multi
    if a.out is None:
        a.out = os.path.splitext(a.video)[0] + (f"_{float(dst):g}fps.mp4" if a.fps > 0 else f"_{a.multi}x.mp4")
    scale = a.scale or (0.5 if w * h > 2560 * 1440 else 1.0)
    m, mdir, _ = model_yukle(a.model, dev)
    al = max(64, int(64 / scale)); ph, pw = math.ceil(h / al) * al, math.ceil(w / al) * al
    print(f"[i] {w}x{h} {float(src):g} fps -> {float(dst):g} fps | RIFE {a.model} "
          f"scale={scale} {'fp16' if half else 'fp32'} {dev.type}")

    # Ses videodan uzun olduğunda AAC kodlayıcı gecikmesi -shortest'ı atlatabilir; açıkça süre sınırla.
    renk_vf, etiket = _renk_cikisi(a.video, a.matris)
    vf = ",".join(filter(None, [a.vf, renk_vf]))
    _ff_args = [_kodlama_ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}",
                "-r", f"{dst.numerator}/{dst.denominator}", "-i", "-", "-i", a.ses or a.video,
                "-map", "0:v", "-map", "1:a?", *(["-vf", vf] if vf else []), *_video_kodlayici(a.crf, a.preset),
                "-pix_fmt", "yuv420p", *etiket, "-c:a", "aac", "-b:a", "192k", "-af", "apad", "-shortest", "-movflags", "+faststart"]
    if n > 0:
        _ff_args += ["-t", f"{n / float(src):.6f}"]
    # Önce geçici dosyaya: ffmpeg/RIFE yarıda kalırsa a.out adında kırpık ama geçerli görünen mp4 kalmasın
    gecici = os.path.splitext(a.out)[0] + ".rife_yarim.mp4"
    _ff_args.append(gecici)
    atexit.register(lambda: os.path.exists(gecici) and os.remove(gecici))  # istisnada da temizle
    ff = subprocess.Popen(_ff_args, stdin=subprocess.PIPE)
    wq = queue.Queue(maxsize=64)

    # Ses kısaysa apad ile sessizlikle videonun sonuna kadar uzar; -shortest böylece videoyu değil sesi keser.
    def yazici():
        kirik = False  # ffmpeg erken çıkarsa (BrokenPipe) kuyruğu boşaltmaya devam et, ana döngü takılmasın
        while (x := wq.get()) is not None:
            if kirik:
                continue
            try:
                if isinstance(x, torch.Tensor):  # (B,H,W,3) GPU -> CPU burada; GPU beklemeden sıradaki çifte geçer
                    ff.stdin.write(x.cpu().numpy().data)
                else:
                    ff.stdin.write(x.tobytes())
            except (BrokenPipeError, OSError):
                kirik = True
                print("[!] ffmpeg erken kapandı; kalan kareler atlanıyor", flush=True)
        try:
            ff.stdin.close()
        except (BrokenPipeError, OSError):
            pass
    wt = threading.Thread(target=yazici, daemon=True); wt.start()
    rq = queue.Queue(maxsize=16)
    threading.Thread(target=kare_okuyucu, args=(a.video, rq, boru, (h, w)), daemon=True).start()

    def tens(f):
        x = torch.from_numpy(f).to(dev).permute(2, 0, 1).unsqueeze(0)
        return F.pad(x.float() / 255., (0, pw - w, 0, ph - h))

    t0 = time.time(); oran = src / dst  # çıkış karesi başına kaynak kare ilerlemesi
    atlanan = [int(k) for k in a.atlanan.split(",") if k]
    anlar = atlanan_kare.anlar(n, atlanan, kesmeler) if atlanan and n > 0 else []
    an = lambda k: anlar[k] if k < len(anlar) else k        # kaynak karesinin videodaki anı     # noqa: E731
    j = 0; i = 0; uretilen = 0; kesme = 0
    f0 = rq.get(); f1 = rq.get(); I0 = None
    toplam = math.ceil(n * dst / src) if n > 0 else None
    sl = [16 / scale, 8 / scale, 4 / scale, 2 / scale, 1 / scale]
    while f0 is not None:
        # i ile i+1 arasına düşen çıkış kareleri: an(i) <= j*oran < an(i+1)  (t artan sırada)
        ts = []
        while j * oran < an(i + 1) and (toplam is None or j < toplam):
            ts.append(float((j * oran - an(i)) / (an(i + 1) - an(i)))); j += 1
        if f1 is None:  # son kare: süreyi kaynakla eşitlemek için tekrar
            for _ in ts: wq.put(f0)
            break
        ara = [t for t in ts if t > 1e-6]
        if len(ara) < len(ts): wq.put(f0)  # tam kaynak karesine denk gelen an
        I1 = None
        if ara:
            if i + 1 in kesmeler or a.sahne > 0 and sahne_farki(f0, f1) > a.sahne:
                kesme += 1
                for t in ara: wq.put(f0 if t < 0.5 else f1)
            else:
                if I0 is None: I0 = tens(f0)
                I1 = tens(f1)
                x = torch.cat((I0, I1), 1).expand(len(ara) + 1, -1, -1, -1)
                tt = torch.tensor([*ara, 0.5], device=dev).view(-1, 1, 1, 1)     # sonuncusu hareket ölçümü için
                with torch.autocast("cuda", dtype=torch.float16, enabled=half):  # grid_sample fp32 kalır
                    akis, _, cikan = m(x, tt, sl)
                out = esit_aralikli(I0, I1, tt[:-1], cikan[-1][:-1], akis[-1][-1:])
                # Renkler kartta yan yana dizilir: işlemcide dizmek çift başına 127 ms sürüyordu (kartta 6 ms)
                wq.put((out[:, :, :h, :w].clamp(0, 1) * 255.).round().byte().permute(0, 2, 3, 1).contiguous())
                uretilen += len(ara)
        I0 = I1  # hesaplanmadıysa bir sonraki çiftte gerekirse hesaplanır
        f0, f1 = f1, rq.get(); i += 1
    wq.put(None); wt.join(); rc = ff.wait()
    if rc != 0:
        if os.path.exists(gecici): os.remove(gecici)
        sys.exit(f"[x] ffmpeg hata kodu {rc}")
    os.replace(gecici, a.out)
    print(f"[✓] {j} kare ({uretilen} ara kare, {kesme} sahne kesmesi) {float(dst):g} fps: {a.out}  ({time.time()-t0:.1f} sn)")


if __name__ == "__main__":
    main()
