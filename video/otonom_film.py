"""Mert Engine — uzun video: ağ diskindeki bitmiş bölümleri yeniden üretmeden tek filmde birleştirir.

Bölümlerin görüntü akışı aynıysa kareler olduğu gibi kopyalanır (kalite kaybı yok, saniyeler sürer); farklı çözünürlük
ya da yön varsa tek geçişte yeniden kodlanır. Ses her bölümde görüntüsünün tam boyuna getirilir ki uzadıkça kaymasın.
"acilis" işaretli bölümün yalnız açılış cümlesi alınır: kanal tanıtım filmi (video/telegram/vitrin.js) böyle kurulur.
"""
from __future__ import annotations

import glob
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

KOK = Path(__file__).resolve().parent
sys.path[:0] = [str(KOK), str(KOK / "runpod")]

from otonom_basta import suresi  # noqa: E402

CIKTI = os.environ.get("MERT_OUT_DIR", "/workspace/outputs")
FPS = 60
EN_COK_SN = 890          # doğrulanmamış YouTube hesabının sınırı 15 dakika
SHORT_SN = 180           # daha uzun dikey video YouTube'da Short sayılmaz
ACILIS_SN = (3.0, 9.0)   # açılış cümlesi en az ve en çok bu kadar sürer
ACILIS_YEDEK_SN = 5.0    # bir sahne; ne altyazısı ne sahne geçişi bulunan videoda buradan kesilir
YAKIN_GECIS_SN = 0.9
KESIK_SES_SN = 0.15      # bölümler arasında ses patlamasın
ZAMAN = r"(\d+):(\d+):(\d+),(\d+)"


def olc(yol: str) -> dict | None:
    """Süre (kareden), boyut ve akış kimliği. Görüntüsü, sesi eksik ya da 60 fps olmayan dosyada None."""
    try:
        akislar = json.loads(subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries",
             "stream=codec_type,codec_name,profile,level,width,height,pix_fmt,avg_frame_rate,time_base,nb_frames,extradata_hash",
             "-show_data_hash", "sha256", "-of", "json", yol], text=True, stderr=subprocess.DEVNULL, timeout=60))["streams"]
        g = next(a for a in akislar if a["codec_type"] == "video")
        next(a for a in akislar if a["codec_type"] == "audio")
        pay, payda = map(int, g["avg_frame_rate"].split("/"))
        kare = int(g["nb_frames"])
        if abs(pay / payda - FPS) > 0.05 or kare < 1:
            return None
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, StopIteration, ZeroDivisionError):
        return None
    kimlik = tuple(g.get(k) for k in ("codec_name", "profile", "level", "width", "height", "pix_fmt", "time_base", "extradata_hash"))
    return {"kare": kare, "sure": kare / FPS, "w": g["width"], "h": g["height"], "kimlik": kimlik}


def _girdi(yol: str, bas: float = 0) -> list[str]:
    """bas: hikâyenin başladığı an. Sonu başta gösteren açılışın parçası (otonom_basta) filme girmez: bölümler art arda sonlarını söylerdi."""
    return [*(["-ss", f"{bas - .004:.3f}"] if bas else []), "-i", yol]


def kesmeler(yol: str, bas: float = 0) -> list[float]:
    """Videonun başında görüntünün başka sahneye geçtiği anlar; bakılamazsa boş."""
    try:
        r = subprocess.run(["ffmpeg", "-v", "info", "-t", str(ACILIS_SN[1] + 1), *_girdi(yol, bas), "-an", "-vf",
                            f"scale=180:-2,setpts=N/{FPS}/TB,select='gt(scene,0.25)',showinfo", "-f", "null", "-"], capture_output=True, text=True, timeout=120)
    except (OSError, subprocess.SubprocessError):
        return []
    return [float(x) for x in re.findall(r"pts_time:([\d.]+)", r.stderr)]


def acilis_sonu(yol: str, bas: float = 0) -> float:
    """Videonun ilk cümlesinin bittiği an. Her cümle kendi sahnesinde söylenir: yakında sahne geçişi varsa tam oradan kesilir, yoksa sonraki
    sahneden birkaç kare görünürdü. Altyazısı olmayan eski videoda ilk sahnenin sonu alınır."""
    en_az, en_cok = ACILIS_SN
    gecis = [t for t in kesmeler(yol, bas) if en_az <= t <= en_cok]
    cumle = None
    try:
        for p in filter(None, Path(yol + ".srt").read_text(encoding="utf-8").strip().split("\n\n")):
            satir = p.split("\n", 2)
            m = re.search(r"--> (\d+):(\d+):(\d+),(\d+)", satir[1]) if len(satir) == 3 else None
            if m and re.search(r"[.!?…][\"”’']?$", satir[2].strip()):
                son = int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]) + int(m[4]) / 1000 - bas
                if son >= en_az:
                    cumle = son if son <= en_cok else None
                    break
    except OSError:
        pass
    if cumle is None:
        return gecis[0] if gecis else ACILIS_YEDEK_SN
    return min((t for t in gecis if abs(t - cumle) <= YAKIN_GECIS_SN), key=lambda t: abs(t - cumle), default=cumle)


def bolumleri_bul(bolumler: list[dict], notlar: list[str]) -> list[dict]:
    """Bölüm dosyalarını ağ diskinde bulur. Bulunamayan ya da bozuk bölüm filmden düşer, nota yazılır."""
    bulunan, toplam = [], 0.0
    for b in bolumler:
        baslik = " ".join(str(b.get("baslik") or "").replace("<", "").replace(">", "").split())
        is_id = re.sub(r"\W", "", str(b.get("id") or ""))
        adaylar = [str(b["dosya"])] if b.get("dosya") else []
        if is_id:
            adaylar += sorted((y for y in glob.glob(os.path.join(CIKTI, f"otonom_{is_id}_*60.mp4"))
                               if re.search(r"_(720p|1080p|4k)60\.mp4$", y)), key=os.path.getmtime, reverse=True)
        yol, o = next(((y, o) for y in adaylar if os.path.isfile(y) and (o := olc(y))), (None, None))
        bas = suresi(yol) if yol else 0
        if bas and (kare := o["kare"] - round(bas * FPS)) > 0:
            o = {**o, "kare": kare, "sure": kare / FPS, "bas": bas}
        if yol and b.get("acilis") and (kare := round(acilis_sonu(yol, o.get("bas", 0)) * FPS)) < o["kare"]:
            o = {**o, "kare": kare, "sure": kare / FPS, "kesik": True}
        if not yol:
            notlar.append(f"bölüm atlandı, dosyası yok ya da bozuk: {baslik or is_id}")
        elif toplam + o["sure"] > EN_COK_SN:
            notlar.append(f"bölüm atlandı, film 15 dakikayı aşıyordu: {baslik}")
        else:
            toplam += o["sure"]
            bulunan.append({"yol": yol, "baslik": baslik, **o})
    return bulunan


def bolum_listesi(kaynaklar: list[dict]) -> str:
    """YouTube bölüm işaretleri. Kuralı: 0:00'dan başlar, en az 3 bölüm, her biri en az 10 sn; tutmuyorsa boş."""
    if len(kaynaklar) < 3 or any(k["sure"] < 10 for k in kaynaklar):
        return ""
    satirlar, bas = [], 0.0
    for k in kaynaklar:
        satirlar.append(f"{int(bas) // 60}:{int(bas) % 60:02d} {k['baslik'][:80]}")
        bas += k["sure"]
    return "Bölümler\n" + "\n".join(satirlar)


def film_altyazisi(kaynaklar: list[dict]) -> str:
    """Bölümlerin .srt dosyaları filmdeki yerlerine kaydırılmış tek altyazı. Birinin dosyası eksikse boş: yarım altyazı, YouTube'un
    kendi yazdığının yerine geçip o bölümü yazısız bırakırdı. Yalnız açılışı alınan videonun altyazısı da filme uymaz."""
    if any(k.get("kesik") for k in kaynaklar):
        return ""

    def an(m) -> int:           # bölümün kendi hikâyesindeki yeri (ms)
        return (int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3])) * 1000 + int(m[4]) - round(k.get("bas", 0) * 1000)

    def kaydir(m) -> str:
        ms = round(bas * 1000) + an(m)
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    parcalar, bas = [], 0.0
    for k in kaynaklar:
        try:
            metin = Path(k["yol"] + ".srt").read_text(encoding="utf-8")
        except OSError:
            return ""
        for p in filter(None, metin.strip().split("\n\n")):
            _, zaman, soz = p.split("\n", 2)
            if an(re.match(ZAMAN, zaman)) < 0:          # başa konan parçanın sözü filmde yok
                continue
            zaman = re.sub(ZAMAN, kaydir, zaman)
            parcalar.append(f"{len(parcalar) + 1}\n{zaman}\n{soz}\n\n")
        bas += k["sure"]
    return "".join(parcalar)


def _ses_zinciri(kaynaklar: list[dict], ilk: int) -> str:
    """Her bölümün sesi görüntüsü kadar: eksikse sessizlik eklenir, fazlaysa kesilir. Bölümün sonu kısacık söner:
    başa dönen Short'un müziği sonuna kadar açıktır, ardından başka bir müzik gelince ses patlardı."""
    parca = []
    for i, k in enumerate(kaynaklar):
        son = f",afade=t=out:st={k['sure'] - KESIK_SES_SN:.3f}:d={KESIK_SES_SN}"
        parca.append(f"[{i + ilk}:a:0]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,apad,"
                     f"atrim=end_sample={k['kare'] * 48000 // FPS},asetpts=N/SR/TB{son}[a{i}]")
    return ";".join(parca)


_SES = ["-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart"]


def _kopyala(kaynaklar, out, calistir) -> tuple[int, str]:
    with tempfile.NamedTemporaryFile("w", suffix=".txt", encoding="utf-8", delete=False) as f:
        for k in kaynaklar:
            kacis = k["yol"].replace("'", "'\\''")
            f.write(f"file '{kacis}'\nduration {k['sure']:.9f}\n")      # sesi uzun dosya sonraki bölümü geciktirmesin
    try:
        n = len(kaynaklar)
        zincir = _ses_zinciri(kaynaklar, 1) + ";" + "".join(f"[a{i}]" for i in range(n)) + f"concat=n={n}:v=0:a=1[a]"
        return calistir(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", f.name,
                         *[a for k in kaynaklar for a in ("-i", k["yol"])], "-filter_complex", zincir,
                         "-map", "0:v:0", "-map", "[a]", "-c:v", "copy", *_SES, out], 1800, None)
    finally:
        os.unlink(f.name)


def hedef_boyut(kaynaklar: list[dict], dikey: bool) -> tuple[int, int]:
    """Filmin yönündeki bölümlerin en çok kullanılan boyutu; o yönde bölüm yoksa ilk bölümünki yan çevrilir."""
    uygun = Counter()
    for k in kaynaklar:
        if (k["h"] > k["w"]) == dikey:
            uygun[(k["w"], k["h"])] += k["kare"]
    return uygun.most_common(1)[0][0] if uygun else (kaynaklar[0]["h"], kaynaklar[0]["w"])


def _kodla(kaynaklar, w, h, out, calistir) -> tuple[int, str]:
    import kodlayici

    zincir = []
    for i, k in enumerate(kaynaklar):
        son = f"setsar=1,fps={FPS},trim=end_frame={k['kare']},setpts=N/{FPS}/TB,format=yuv420p[v{i}]"
        if (k["w"], k["h"]) == (w, h):
            zincir.append(f"[{i}:v:0]{son}")
        elif (k["h"] > k["w"]) == (h > w):
            zincir.append(f"[{i}:v:0]scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,{son}")
        else:       # öteki yöndeki bölüm: siyah şerit yerine kendi bulanık görüntüsü
            zincir.append(f"[{i}:v:0]split[k{i}][z{i}];[z{i}]scale={w // 8 * 2}:{h // 8 * 2}:force_original_aspect_ratio=increase,"
                          f"crop={w // 8 * 2}:{h // 8 * 2},gblur=sigma=8,eq=brightness=-0.12,scale={w}:{h}[y{i}];"
                          f"[k{i}]scale={w}:{h}:force_original_aspect_ratio=decrease:flags=lanczos[o{i}];[y{i}][o{i}]overlay=(W-w)/2:(H-h)/2,{son}")
    n = len(kaynaklar)
    graf = ";".join([*zincir, _ses_zinciri(kaynaklar, 0)]) + ";" + "".join(f"[v{i}][a{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=1[v][a]"
    girdi = [a for k in kaynaklar for a in _girdi(k["yol"], k.get("bas", 0))]
    renk = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
    ff = kodlayici.kodlama_ffmpeg()
    rc, cikti = 1, ""
    for ikili, kod in ((ff, kodlayici.video_kodlayici(17, "slow", ff)), ("ffmpeg", ["-c:v", "libx264", "-preset", "medium", "-crf", "17"])):
        rc, cikti = calistir([ikili, "-y", "-v", "error", *girdi, "-filter_complex", graf, "-map", "[v]", "-map", "[a]", *kod, *renk, *_SES, out], 7200, None)
        if rc == 0:
            break
    return rc, cikti


def film_yap(is_id: str, kaynaklar: list[dict], dikey: bool, calistir, notlar: list[str]) -> str | None:
    """Filmin yolu; olmazsa None. Bölüm dosyalarına dokunmaz."""
    if len(kaynaklar) < 2:
        notlar.append(f"film için en az 2 bölüm gerekiyor, diskte {len(kaynaklar)} bulundu")
        return None
    w, h = hedef_boyut(kaynaklar, dikey)
    kare = sum(k["kare"] for k in kaynaklar)
    kisa_id = re.sub(r"\W", "", is_id).removeprefix("film_")
    # "otonom_" ile başlamaz: arşiv geçidine gitmesin, bölümlerin kendisi zaten arşivde
    out = os.path.abspath(os.path.join(CIKTI, f"film_{kisa_id}_{min(w, h)}p60.mp4"))
    gecici = out + ".yarim.mp4"
    yollar = [("yeniden kodlandı", lambda: _kodla(kaynaklar, w, h, gecici, calistir))]
    if not any(k.get("kesik") or k.get("bas") for k in kaynaklar) and len({k["kimlik"] for k in kaynaklar}) == 1 and (kaynaklar[0]["w"], kaynaklar[0]["h"]) == (w, h):
        yollar.insert(0, ("görüntü kayıpsız kopyalandı", lambda: _kopyala(kaynaklar, gecici, calistir)))
    for ad, yap in yollar:
        rc, cikti = yap()
        o = olc(gecici) if rc == 0 else None
        if o and abs(o["kare"] - kare) <= 1 and (o["w"], o["h"]) == (w, h):
            os.replace(gecici, out)
            Path(out + ".srt").unlink(missing_ok=True)
            if srt := film_altyazisi(kaynaklar):            # yayında ayrı altyazı olarak yüklenir (otonom_yayin.altyazi_ekle)
                Path(out + ".srt").write_text(srt, encoding="utf-8")
            notlar.append(f"{len(kaynaklar)} bölüm, {ad}, {w}x{h}, {o['sure']:.0f} sn")
            return out
        notlar.append(f"birleştirme olmadı ({ad}): {cikti[-200:] if rc else 'kare sayısı tutmadı'}")
    Path(gecici).unlink(missing_ok=True)
    return None
