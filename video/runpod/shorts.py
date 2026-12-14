#!/usr/bin/env python3
"""YouTube Shorts / Reels / TikTok çıktısı: 9:16 (1080x1920), otomatik altyazı, çoklu klip birleştirme.
Tamamen ücretsiz: ffmpeg + faster-whisper (GPU varsa GPU, yoksa CPU).

Pod'da (source /workspace/video/ortam.sh sonrası) kısa adı: shorts
Örnekler:
  shorts outputs/a.mp4 outputs/b.mp4 --seslendir "Bugün size üç ilginç bilgi anlatacağım." --baslik "3 ilginç bilgi"
  python shorts.py klip1.mp4 klip2.mp4 klip3.mp4 --out short.mp4
  python shorts.py video.mp4 --ses outputs/ses.wav --muzik muzik.mp3 --baslik "Bunu biliyor muydun?"
  python shorts.py video.mp4 --mod kirp --altyazi-yok
  python shorts.py video.mp4 --srt kendi_altyazim.srt

Adımlar: her klip 1080x1920'ye getirilir -> birleştirilir (geçişli) -> seslendirme/müzik eklenir
(müzik konuşma sırasında kısılır) -> ses -14 LUFS'a ayarlanır -> Whisper ile kelime kelime altyazı
-> altyazı ve başlık videoya yakılır -> en fazla 60 sn.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile

W, H = 1080, 1920
HERE = os.path.dirname(os.path.abspath(__file__))
TTS_PY = os.environ.get("TTS_PY", "/workspace/envs/tts/bin/python")   # Chatterbox ortamı
FONTS = os.environ.get("SHORTS_FONTS", "/workspace/fonts")            # kurulum.sh fontları buraya koyar


def run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        sys.exit(f"[x] Komut başarısız: {' '.join(cmd[:6])} ...\n{r.stderr[-2000:]}")
    return r.stdout


def probe(path):
    d = json.loads(run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path]))
    has_audio = any(s["codec_type"] == "audio" for s in d["streams"])
    return float(d["format"]["duration"]), has_audio


def ff(*args):
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args])


ENC = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p"]
AENC = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]


def to_vertical(src, dst, mode, fps):
    """Tek klibi 1080x1920 yapar. blur: bulanık arka plan + ortada tam görüntü, kirp: ortadan kırp,
    pad: siyah bant."""
    dur, has_audio = probe(src)
    if mode == "kirp":
        vf = f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps={fps}[v]"
    elif mode == "pad":
        vf = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=decrease,"
              f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black,setsar=1,fps={fps}[v]")
    else:  # blur
        vf = (f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
              f"gblur=sigma=40,eq=brightness=-0.08[bg];[b]scale={W}:{H}:force_original_aspect_ratio=decrease[fg];"
              f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps={fps}[v]")
    inputs = ["-i", src]
    if has_audio:
        amap = ["-map", "0:a:0"]
    else:  # sessiz klibe boş ses ekle ki birleştirme/geçiş çalışsın
        inputs += ["-f", "lavfi", "-t", f"{dur:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
        amap = ["-map", "1:a:0"]
    ff(*inputs, "-filter_complex", vf, "-map", "[v]", *amap, *ENC, *AENC, "-shortest", dst)
    return probe(dst)[0]


def join(clips, durs, dst, fade):
    if len(clips) == 1:
        shutil.copy(clips[0], dst); return
    if fade <= 0:
        lst = dst + ".txt"
        with open(lst, "w") as f:
            f.writelines(f"file '{os.path.abspath(c)}'\n" for c in clips)
        ff("-f", "concat", "-safe", "0", "-i", lst, *ENC, *AENC, dst); return
    inputs, fc, off = [], [], 0.0
    for c in clips:
        inputs += ["-i", c]
    v, a = "[0:v]", "[0:a]"
    for i in range(1, len(clips)):
        f = min(fade, durs[i - 1] / 2, durs[i] / 2)
        off += durs[i - 1] - f
        fc.append(f"{v}[{i}:v]xfade=transition=fade:duration={f:.3f}:offset={off:.3f}[v{i}]")
        fc.append(f"{a}[{i}:a]acrossfade=d={f:.3f}[a{i}]")
        v, a = f"[v{i}]", f"[a{i}]"
    ff(*inputs, "-filter_complex", ";".join(fc), "-map", v, "-map", a, *ENC, *AENC, dst)


def mix_audio(video, dst, voice, music, music_vol, keep_orig):
    """Seslendirme + arka plan müziği. Müzik, konuşma olduğunda otomatik kısılır (ducking).
    Sonuç -14 LUFS (YouTube'un hedefi)."""
    dur, _ = probe(video)
    inputs, fc, n = ["-i", video], [], 1
    speech = "[0:a]" if keep_orig else None
    if voice:
        inputs += ["-i", voice]
        if speech:
            fc.append(f"[0:a][{n}:a]amix=inputs=2:duration=first:normalize=0[sp]"); speech = "[sp]"
        else:
            speech = f"[{n}:a]"
        n += 1
    if music:
        inputs += ["-stream_loop", "-1", "-i", music]
        fc.append(f"[{n}:a]volume={music_vol},atrim=0:{dur:.3f}[m]")
        if speech:
            fc.append(f"{speech}asplit[s1][s2]")
            fc.append("[m][s2]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[md]")
            fc.append("[s1][md]amix=inputs=2:duration=longest:normalize=0[mx]")
        else:
            fc.append("[m]anull[mx]")
        last = "[mx]"
    else:
        if speech is not None:
            last = speech
        elif voice or keep_orig:
            last = "[0:a]"
        else:
            # keep_orig=False, ses yok, müzik yok: sessizlik üret
            inputs += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
            last = f"[{n}:a]"
            n += 1  # noqa: F841
    fc.append(f"{last}apad,atrim=0:{dur:.3f},loudnorm=I=-14:TP=-1.5:LRA=11[aout]")
    ff(*inputs, "-filter_complex", ";".join(fc), "-map", "0:v", "-map", "[aout]", "-c:v", "copy", *AENC, dst)


def transcribe(audio_src, lang, model_name):
    import wave, numpy as np
    from faster_whisper import WhisperModel
    with wave.open(audio_src) as w:  # PyAV sürüm sorunlarından kaçınmak için sesi kendimiz okuyoruz
        audio = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768.0
    try:
        import torch
        cuda = torch.cuda.is_available()
    except Exception:
        cuda = False
    tries = [("cuda", "float16")] if cuda else []
    tries.append(("cpu", "int8"))
    for dev, ct in tries:
        name = model_name if model_name != "auto" else ("large-v3-turbo" if dev == "cuda" else "small")
        try:
            m = WhisperModel(name, device=dev, compute_type=ct)
            segs, info = m.transcribe(audio, language=lang, word_timestamps=True, vad_filter=True)
            words = [(w.start, w.end, w.word.strip()) for s in segs for w in (s.words or []) if w.word.strip()]
            print(f"[i] Whisper ({name}, {dev}): {len(words)} kelime, dil={info.language}")
            return words
        except Exception as e:  # GPU kütüphanesi eksikse CPU'ya düş
            print(f"[!] Whisper {dev} başarısız ({e}); bir sonrakini deniyorum")
    sys.exit("[x] Whisper çalışmadı")


def read_srt(path):
    """Kendi .srt dosyanı kullanmak için: her satırı kelimelere bölüp süreyi eşit paylaştırır."""
    t = lambda s: sum(float(x) * k for x, k in zip(s.replace(",", ".").split(":"), (3600, 60, 1)))
    words = []
    for block in re.split(r"\n\s*\n", open(path, encoding="utf-8-sig").read().strip()):
        lines = block.strip().splitlines()
        tl = next((l for l in lines if "-->" in l), None)
        if not tl:
            continue
        a, b = [t(x.strip()) for x in tl.split("-->")]
        ws = " ".join(lines[lines.index(tl) + 1:]).split()
        for i, w in enumerate(ws):
            words.append((a + (b - a) * i / len(ws), a + (b - a) * (i + 1) / len(ws), w))
    return words


def ass_time(s):
    s = max(0, s); return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"


def esc(t):
    return t.replace("\\", "\\\\").replace("{", "(").replace("}", ")")


def tr_upper(t):
    return t.replace("i", "İ").replace("ı", "I").upper()


def kelime_zamanlari(metin, sure):
    """Gerçek transkripsiyon (Whisper) olmadan yaklaşık kelime zamanlaması: her kelimenin süresi
    karakter sayısıyla orantılı pay alır (FAZ I Madde 2 — ana API'de TTS'in kendi kelime zaman damgası
    yok, bu yüzden metin+toplam ses süresinden türetilir). (start, end, kelime) üçlüleri döner."""
    kelimeler = metin.split()
    if not kelimeler or sure <= 0:
        return []
    agirliklar = [max(1, len(w)) for w in kelimeler]
    toplam = sum(agirliklar)
    zaman, t = [], 0.0
    for w, ag in zip(kelimeler, agirliklar):
        d = sure * ag / toplam
        zaman.append((t, t + d, w))
        t += d
    return zaman


def build_ass(words, path, per_line, upper, title, title_secs, font, color, width=None, height=None,
              titles=None):
    """Shorts tarzı altyazı: büyük, kalın, kalın kontur; o an söylenen kelime renkli.
    Ekranın alt-ortasında (Shorts arayüzünün üstünde) durur. width/height verilmezse modül
    varsayılanı (dikey 1080x1920) kullanılır — FAZ I Madde 2: hd60.py kendi hedef çözünürlüğünü verir.

    titles (FAZ I Madde 4 — çoklu zamanlanmış sahne başlığı): isteğe bağlı (başlangıç_sn, metin,
    süre_sn) üçlüleri listesi; verilirse her biri kendi anında/süresince gösterilir ve tekil
    title/title_secs YOK SAYILIR (ikisi birden basılmasın diye). Verilmezse eski tek-başlık
    davranışı (t=0'dan title_secs sn) aynen korunur — geriye dönük uyumlu."""
    width, height = width or W, height or H
    # Stil değerleri (font/outline/margin) dikey 1080p (1080x1920) için ayarlı; diğer çözünürlüklerde
    # (4K, yatay) ekrandaki ORANSAL boyutu (ör. üst başlık %12 güvenli marj) korumak için height/1920
    # ile ölçeklenir (FAZ I Madde 2: 4K'da 2x boyutta ama aynı görece büyüklükte metin).
    olcek = height / H
    oc = lambda px: max(1, round(px * olcek))
    hi = {"sari": "&H0000E5FF", "yesil": "&H0066FF66", "kirmizi": "&H004040FF", "beyaz": "&H00FFFFFF"}[color]
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Alt,{font},{oc(88)},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{oc(7)},{oc(3)},2,{oc(80)},{oc(80)},{oc(560)},1
Style: Baslik,{font},{oc(84)},&H00FFFFFF,&H00FFFFFF,&H00000000,&HB0000000,-1,0,0,0,100,100,0,0,3,{oc(18)},0,8,{oc(70)},{oc(70)},{oc(260)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    if titles:
        for bas_sn, metin, sure_sn in titles:
            if not metin:
                continue
            ev.append(f"Dialogue: 1,{ass_time(bas_sn)},{ass_time(bas_sn + sure_sn)},Baslik,,0,0,0,,"
                       f"{{\\fad(150,300)}}{esc(metin)}")
    elif title:
        ev.append(f"Dialogue: 1,{ass_time(0)},{ass_time(title_secs)},Baslik,,0,0,0,,{{\\fad(150,300)}}{esc(title)}")
    # kelimeleri gruplara böl; cümle sonu (.?!) veya uzun sessizlik grubu erken bitirir
    groups, cur = [], []
    for i, w in enumerate(words):
        cur.append(w)
        gap = words[i + 1][0] - w[1] if i + 1 < len(words) else 99
        if len(cur) >= per_line or w[2][-1:] in ".?!" or gap > 0.6:
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    for gi, g in enumerate(groups):
        end_g = g[-1][1]
        nxt = groups[gi + 1][0][0] if gi + 1 < len(groups) else end_g + 0.5
        texts = [tr_upper(w[2]) if upper else w[2] for w in g]
        for wi, (s, e, _) in enumerate(g):
            e2 = g[wi + 1][0] if wi + 1 < len(g) else min(nxt, end_g + 0.5)
            parts = [(f"{{\\c{hi}}}{esc(t)}{{\\c&H00FFFFFF&}}" if j == wi else esc(t)) for j, t in enumerate(texts)]
            pop = "{\\fscx108\\fscy108\\t(0,90,\\fscx100\\fscy100)}" if wi == 0 else ""
            ev.append(f"Dialogue: 0,{ass_time(s)},{ass_time(max(e2, s + 0.05))},Alt,,0,0,0,,{pop}{' '.join(parts)}")
    with open(path, "w", encoding="utf-8") as f:
        f.write(head + "\n".join(ev) + "\n")


def write_srt(words, path, per_line):
    out, i = [], 0
    fmt = lambda s: f"{int(s // 3600):02d}:{int(s % 3600 // 60):02d}:{int(s % 60):02d},{int(s * 1000) % 1000:03d}"
    for k in range(0, len(words), per_line):
        g = words[k:k + per_line]; i += 1
        out.append(f"{i}\n{fmt(g[0][0])} --> {fmt(g[-1][1])}\n{' '.join(w[2] for w in g)}\n")
    open(path, "w", encoding="utf-8").write("\n".join(out))


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("klipler", nargs="+", help="Bir veya daha fazla video (sırayla birleştirilir)")
    p.add_argument("--out", default=None, help="Çıktı (varsayılan: <ilk_klip>_short.mp4)")
    p.add_argument("--mod", choices=["blur", "kirp", "pad"], default="blur",
                   help="Yatay videoyu 9:16 yapma şekli (varsayılan blur: bulanık arka plan)")
    p.add_argument("--gecis", type=float, default=0.3, help="Klipler arası geçiş (sn), 0 = kesme")
    p.add_argument("--ses", default=None, help="Seslendirme dosyası (örn. Chatterbox çıktısı)")
    p.add_argument("--seslendir", default=None, metavar="METİN",
                   help="Bu metni Chatterbox ile seslendirip --ses olarak kullan (pod'da tts.py)")
    p.add_argument("--ref", default=None, help="--seslendir için klonlanacak ses örneği")
    p.add_argument("--hd", action="store_true", help="Klipleri önce hd60.py ile büyüt + 60 fps yap (GPU)")
    p.add_argument("--orijinal-sesi-kapat", action="store_true", help="Kliplerin kendi sesini at")
    p.add_argument("--muzik", default=None, help="Arka plan müziği (telifsiz olmalı)")
    p.add_argument("--muzik-seviye", type=float, default=0.18, help="Müzik sesi (0-1, varsayılan 0.18)")
    p.add_argument("--altyazi-yok", action="store_true", help="Altyazı ekleme")
    p.add_argument("--srt", default=None, help="Whisper yerine bu .srt dosyasını kullan")
    p.add_argument("--dil", default="tr", help="Konuşma dili (tr, en, ...) Whisper için")
    p.add_argument("--whisper", default="auto",
                   help="Whisper modeli: auto (GPU: large-v3-turbo, CPU: small) / tiny / base / small / medium / large-v3")
    p.add_argument("--kelime", type=int, default=3, help="Ekranda aynı anda kaç kelime (varsayılan 3)")
    p.add_argument("--kucuk-harf", action="store_true", help="Altyazıyı BÜYÜK HARF yapma")
    p.add_argument("--renk", choices=["sari", "yesil", "kirmizi", "beyaz"], default="sari",
                   help="Söylenen kelimenin rengi")
    p.add_argument("--font", default="DejaVu Sans", help="Altyazı fontu (sistemde kurulu olmalı)")
    p.add_argument("--baslik", default=None, help="Üstte görünen kanca/başlık yazısı")
    p.add_argument("--baslik-sure", type=float, default=3.0, help="Başlık kaç sn kalsın")
    p.add_argument("--sure", type=float, default=60.0, help="En fazla süre (Shorts için 60 sn)")
    p.add_argument("--fps", type=int, default=30)
    a = p.parse_args()

    for c in a.klipler + [x for x in (a.ses, a.muzik, a.srt) if x]:
        if not os.path.exists(c):
            sys.exit(f"[x] Dosya yok: {c}")
    out = a.out or os.path.splitext(a.klipler[0])[0] + "_short.mp4"
    tmp = tempfile.mkdtemp(prefix="shorts_")
    try:
        if a.seslendir:
            a.ses = os.path.join(tmp, "ses.wav")
            cmd = [TTS_PY, os.path.join(HERE, "tts.py"), "--text", a.seslendir, "--out", a.ses, "--lang", a.dil]
            print("[i] Seslendiriliyor (Chatterbox)...")
            run(cmd + (["--ref", a.ref] if a.ref else []))
        if a.hd:
            a.fps = 60
            for i, c in enumerate(a.klipler):
                hd = os.path.join(tmp, f"hd{i}.mp4")
                print(f"[i] {i + 1}/{len(a.klipler)} HD 60 fps yapılıyor: {os.path.basename(c)}")
                run([sys.executable, os.path.join(HERE, "hd60.py"), "--video", c, "--out", hd])
                a.klipler[i] = hd
        clips, durs = [], []
        for i, c in enumerate(a.klipler):
            d = os.path.join(tmp, f"c{i}.mp4")
            durs.append(to_vertical(c, d, a.mod, a.fps)); clips.append(d)
            print(f"[i] {i + 1}/{len(a.klipler)} 9:16 yapıldı: {os.path.basename(c)} ({durs[-1]:.1f} sn)")
        joined = os.path.join(tmp, "joined.mp4")
        join(clips, list(durs), joined, a.gecis)

        mixed = os.path.join(tmp, "mixed.mp4")
        mix_audio(joined, mixed, a.ses, a.muzik, a.muzik_seviye, not a.orijinal_sesi_kapat)
        dur, _ = probe(mixed)
        if dur > a.sure:
            print(f"[!] Video {dur:.1f} sn, {a.sure:.0f} sn'ye kısaltılıyor")

        words = []
        if a.srt:
            words = read_srt(a.srt)
        elif not a.altyazi_yok:
            wav = os.path.join(tmp, "a.wav")
            src = a.ses if (a.ses and a.orijinal_sesi_kapat) else mixed
            ff("-i", src, "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", wav)
            words = transcribe(wav, a.dil, a.whisper)

        vf = []
        if words or a.baslik:
            ass = os.path.join(tmp, "sub.ass")
            build_ass(words, ass, a.kelime, not a.kucuk_harf, a.baslik, a.baslik_sure, a.font, a.renk)
            vf.append(f"ass={ass}" + (f":fontsdir={FONTS}" if os.path.isdir(FONTS) else ""))
            if words:
                write_srt(words, os.path.splitext(out)[0] + ".srt", a.kelime)
        os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
        ff("-i", mixed, *(["-vf", ",".join(vf)] if vf else []), "-t", f"{a.sure:.3f}",
           *ENC, "-c:a", "copy", "-movflags", "+faststart", out)
        d, _ = probe(out)
        print(f"[✓] Short hazır: {out}  ({W}x{H}, {d:.1f} sn" + (f", {len(words)} kelime altyazı)" if words else ")"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
