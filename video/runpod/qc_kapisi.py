#!/usr/bin/env python3
"""
Video kalite kapisi.
Uretilen videolari teslimattan once otomatik kontrol eder.
Tamamen ffmpeg/ffprobe tabanli; numpy, GPU gerektirmez.

Kabul kriterleri (her biri esik degeriyle yapilandirilabilir):
  - integrity  : dosya bos degil, ffprobe okuyabiliyor
  - duration   : istenen sure ile uyum
  - resolution : gercek boyut hedefin >=min_pct'si
  - dup_frames : freezedetect ile donma orani <max_pct
  - audio      : -23..-9 LUFS, true_peak <=-1 dBTP (ses yoksa atlat)
  - stutter    : 60fps iceriklerde duzensiz kare araligi <max_pct

Gorsel QC (2. katman, run_vision_qc; SeedVR2/upscale ONCESI yeniden uretim karari):
  - flicker    : kareler arasi parlaklik salinimi (signalstats YAVG ikinci farki)
  - sharpness  : ffmpeg blurdetect ortalamasi (filtre yoksa atlanir)
  - alignment  : istege bagli prompt-kare uyumu (disaridan verilen skorlayici, orn. CLIP)

Kullanim:
  python qc_kapisi.py video.mp4 [duration_secs] [target_res]
"""
import json
import math
import os
import re
import subprocess
import time
from typing import Optional

DEFAULT_THRESHOLDS = {
    "dup_frame_max_pct":    5.0,   # max % donuk/tekrar kare
    "freeze_noise":      0.0005,  # freezedetect n: gri fark esigi (neredeyse ozdes kareler)
    "freeze_min_secs":    0.15,   # freezedetect d: en az donuk sure (sn) — 9 kare @ 60fps
    "eff_res_min_pct":     80.0,  # hedef boyutun min %'si
    "audio_lufs_min":     -23.0,  # min entegre LUFS
    "audio_lufs_max":      -9.0,  # max entegre LUFS
    "audio_lufs_hedef":   -16.0,  # hedef entegre LUFS (sfx_miks.HEDEF_LUFS ile aynı)
    "audio_lufs_tolerans":  1.0,  # hedeften bu kadar LU sapma uyarı verir (Faz F: -20.0 geldi, kapı sustu)
    "audio_tp_max_db":     -1.0,  # true peak maks (klipling esigi)
    "duration_tolerance_pct": 15.0,  # max % sure sapmasi
    "stutter_max_pct":     5.0,   # max % titreme karesi (60fps)
    # Hareket hizi (check_motion_rate): zaman basina ortalama kare farki (0-255).
    # Sentetik olcum: normal akis 2.56, 5 kat yavaslatilmis 0.58, cok hafif kaydirma 0.27, donuk 0.00.
    "hareket_min":        0.35,   # bunun altinda klip normal hizda akmiyor sayilir
    "hareket_suphe":      1.20,   # bu araliktaki klip "gozle dogrula" uyarisi alir
    "fps_60_threshold":   50.0,   # bu fps uzerindeyse titreme kontrol
    # Kare tekrarı kadansı (H4): RIFE düşüp 16 fps kareler tekrarla 60'a çevrilince ardışık karelerin
    # çoğu birebir aynıdır (fark ~0) ve "değişen" kareler 3-4 kare arayla (1/16 sn) gelir. Bu aralıkların
    # en az "tekrar_dizi_min" ardışık olduğu diziler videonun "tekrar_kapsam_max" oranını geçerse etkin
    # fps 16 sayılır (P0). Gerçek ara kareli videoda hareket varken her kare değişir (aralık 1); durağan
    # sahnede ya hiç değişen kare yoktur ya da düzensizdir. Fark: 320 px gri, ardışık kare ortalama mutlak
    # fark (0-255); sentetik ölçüm: tekrar 0.00, gürültülü durağan sahne 0.28, yavaş kaydırma 0.4-2.
    "tekrar_fark_max":    0.10,     # bu farkın altındaki ardışık kare çifti "aynı kare"
    "tekrar_aralik_min":     3,     # kare (60 fps'te 16 fps tekrarı: 3 ya da 4)
    "tekrar_aralik_max":     4,
    "tekrar_dizi_min":       4,     # ardışık tekrar aralığı (>= 0.25 sn)
    "tekrar_kapsam_max":  0.25,     # videonun bu oranı tekrar kadansındaysa RED
    # --- Gorsel QC (2. katman). Esikler sentetik kliplerle secildi; pod'da A/B
    # setiyle kalibre edilecek (bkz. run_vision_qc).
    "flicker_jump":        5.0,   # YAVG ikinci farki (0-255) bu degeri asarsa titreme karesi
    "flicker_max_pct":     5.0,   # max % titreme karesi
    "blur_max":           15.0,   # blurdetect ortalamasi bu degerden buyukse bulanik
    # 0.20 -> 0.15 (FAZ C, 12 Ara): sinema kalitesindeki gercek klipler 0.190-0.194 alip gereksiz yere
    # re-roll ediliyordu. CLIP ViT-B/32 kare-prompt kosinusu iyi eslesmede bile ~0.18-0.30 araligindadir.
    "align_min":          0.15,   # skorlayici varsa min prompt-kare uyumu
    # Cokmus video (siyah/beyaz ekran): parlaklik dizisinden (titreme olcumuyle ayni cozme) hesaplanir.
    "siyah_yavg_max":     20.0,   # sinirli aralik (Y 16-235): siyah kare YAVG ~16
    "beyaz_yavg_min":    230.0,   # beyaz kare YAVG ~235
    "cokus_kare_pct":     50.0,   # karelerin bu %'si siyah/beyazsa video cokmus sayilir
    "align_frames":          4,   # uyum icin ornekleme kare sayisi
    "elem_margin":        0.02,   # gerekli oge: "a photo of X" skoru "a photo" tabanindan en az bu kadar yuksek
    "yasak_margin":       0.03,   # yasak oge: tabandan bu kadar yuksekse sahnede var sayilir
    # Ses icerigi (CLAP). Pod'da gercek kliplerle kalibre edilecek.
    "ses_pencere_sn":      2.0,   # ses penceresi (sn); kisa olaylar icin pencere basina en yuksek skor
    "ses_elem_margin":    0.05,
    "ses_yasak_margin":   0.05,
    # Kadraj + anatomi (MediaPipe Pose). Sentetik değerler: pod'da gerçek kliplerle kalibre edilecek.
    "poz_frames":            6,     # örneklenen kare
    "poz_gorunurluk":      0.5,     # landmark görünürlük eşiği
    "bas_ust_tolerans":   0.02,     # tahmini baş tepesi bu kadar kadraj üstüne taşabilir (saç payı)
    "bas_kesik_oran":     0.34,     # insan görünen karelerin bu oranında baş kesikse -> head_cropped
    "uzuv_asimetri_max":   2.6,     # sol/sağ aynı uzuv uzunluk oranı (2B kısalmaya pay bırakır)
    "uzuv_sicrama_max":    1.9,     # ardışık karede uzuv/gövde oranı bu kat değişirse (uzayan/eriyen uzuv)
    "anatomi_min_kare":      2,     # anomali en az bu kadar karede görülmeli (tek kare gürültü sayılır)
}

# Tam-video çözme gerektiren kontrollerin zaman aşımı (sn). 30 sn 4K60 (1800 kare) yalnız çözme ~16 sn
# (4 çekirdek); 28 sn sınırı 4K60'ta kıl payıydı.
QC_COZME_SURESI = 120

# Yeniden üretim sınırı ve düşük-kalite eşiği (best-of-N fallback için)
MAX_RETRY: int = 2       # reroll_karari / zincir_uret varsayılan maksimum yeniden üretim sayısı (ilk üretim + 1 re-roll)
# Tüm denemeler başarısız olsa bile bu CLIP skoru >= ise uyarıyla teslim edilir. align_min'in 0.03 altında
# tutulur (0.20/0.17 -> 0.15/0.12): eşik üstü skorlu ama başka nedenle (bulanık vb.) kalan video qc_failed olmasın.
LOW_QUALITY_MIN_SCORE: float = 0.12
# Turbo mod (FAZ C, 12 Ara): en çok TURBO_MAX_RETRY re-roll, ve YALNIZ kritik hatada (kırık dosya, siyah/beyaz
# ekran = çökmüş video). CLIP uyumu/bulanıklık/titreme/kadraj turbo'da re-roll ettirmez: video uyarıyla teslim
# edilir. Sinema modu değişmedi (MAX_RETRY, her QC hatası re-roll ettirir).
TURBO_MAX_RETRY: int = 1
# Sonucu rapora yazilan ama tek basina QC'yi DUSURMEYEN kontroller. motion_rate sakin
# planlarda da dusuk cikabilir; otomatik yeniden uretimi tetiklemesi bosa GPU harcar,
# karar sürücüye/insana birakilir (uyarilar listesinde gorunur).
RAPOR_ONLY_KONTROLLER = ("motion_rate",)
KRITIK_HATA_ONEKLERI = ("file_not_found", "zero_bytes", "ffprobe_failed", "ffprobe_parse_error",
                        "integrity_failed", "black_screen", "white_screen")
# Parlaklık ortalaması (YAVG) küçük karede aynı kalır (area ölçekleme ortalamayı korur): 1080p60 örnekte
# tam/480p YAVG farkı <= 0.08, titreme ikinci farkı <= 0.005 (eşik 5.0). 4K60'ta 91.6 sn -> ~çözme süresi.
TITREME_OLCEK = "scale=480:-2:flags=area"
# blurdetect kare başına ölçer, sonuç ortalamadır: saniyede 5 kare örneklemek eşiği değiştirmez.
# 4K60 30 sn'de tüm karelerde 120 sn'yi aşıp zaman aşımıyla "atlanıyordu".
BULANIKLIK_ORNEK_FPS = 5

# Bilinen cozunurluk hedefleri
_RES_MAP = {
    "480p":   (832,  480),
    "720p":  (1280,  720),
    "1080p": (1920, 1080),
    "4k":    (3840, 2160),  # 720p üretim -> hd60.py --hedef 4k --fps 60
    "shorts": (480,  848),  # server.py /shorts: width=480, height=848 (BUG-13 FIX)
}


def _run(cmd, timeout=25):
    """Subprocess calistir, (stdout, stderr, returncode) dondur."""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.stdout, r.stderr, r.returncode
    except subprocess.TimeoutExpired:
        return "", "TIMEOUT", -1
    except Exception as exc:
        return "", str(exc), -2


def check_integrity(path: str) -> dict:
    """Dosya var mi, bos mu, ffprobe okuyabiliyor mu."""
    if not os.path.exists(path):
        return {"pass": False, "error": "file_not_found"}
    size = os.path.getsize(path)
    if size == 0:
        return {"pass": False, "error": "zero_bytes", "size": 0}
    stdout, stderr, rc = _run([
        "ffprobe", "-v", "error",
        "-show_streams", "-show_format",
        "-of", "json", path
    ])
    if rc != 0:
        return {"pass": False, "error": "ffprobe_failed", "details": stderr[:200]}
    try:
        info = json.loads(stdout)
    except json.JSONDecodeError:
        return {"pass": False, "error": "ffprobe_parse_error"}
    return {"pass": True, "size_bytes": size, "streams": len(info.get("streams", []))}


def check_duration(path: str, requested_secs: Optional[float], thr: dict) -> dict:
    """Video suresini istenen sure ile karsilastirir."""
    stdout, _, rc = _run([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "json", path
    ])
    if rc != 0:
        return {"pass": False, "error": "ffprobe_failed"}
    try:
        actual = float(json.loads(stdout)["format"]["duration"])
    except (KeyError, ValueError, json.JSONDecodeError):
        return {"pass": False, "error": "duration_parse_error"}
    result = {"actual_secs": round(actual, 2)}
    if requested_secs and requested_secs > 0:
        tol = thr.get("duration_tolerance_pct", 15.0)
        dev = abs(actual - requested_secs) / max(requested_secs, 0.001) * 100
        result["requested_secs"] = requested_secs
        result["deviation_pct"] = round(dev, 1)
        result["pass"] = dev <= tol
        if not result["pass"]:
            result["error"] = f"duration_mismatch: {actual:.1f}s vs {requested_secs:.1f}s"
    else:
        result["pass"] = True
    return result


def check_resolution(path: str, target_res: Optional[str], thr: dict) -> dict:
    """Gercek boyutu hedef cozunurlukle karsilastirir."""
    stdout, _, rc = _run([
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=width,height",
        "-of", "json", path
    ])
    if rc != 0:
        return {"pass": False, "error": "ffprobe_failed"}
    try:
        s = json.loads(stdout)["streams"][0]
        w, h = s["width"], s["height"]
    except (KeyError, IndexError, json.JSONDecodeError):
        return {"pass": False, "error": "resolution_parse_error"}
    result = {"actual_width": w, "actual_height": h}
    if target_res and target_res in _RES_MAP:
        tw, th = _RES_MAP[target_res]
        if h > w and tw > th:  # dikey (9:16) çıktı: hedefin kenarları yer değiştirir (1080p -> 1080x1920)
            tw, th = th, tw
        min_pct = thr.get("eff_res_min_pct", 80.0)
        pct = min(w / tw, h / th) * 100
        result["target"] = target_res
        result["target_wh"] = [tw, th]
        result["resolution_pct"] = round(pct, 1)
        result["pass"] = pct >= min_pct
        if not result["pass"]:
            result["error"] = f"resolution_too_low: {w}x{h} vs {tw}x{th}"
    else:
        result["pass"] = True
    return result


def check_dup_frames(path: str, thr: dict) -> dict:
    """
    freezedetect ile donuk/tekrar kare oranini olcer.
    Parametreler thresholds ile yapılandırılabilir:
      freeze_noise (n): gri fark esigi — sadece neredeyse ozdes kareler donmus sayilir;
                        yavash pan/sis sahnelerinde yanlis pozitif vermez (varsayilan 0.0005).
      freeze_min_secs (d): en az donuk sure (sn) — 9 kare @ 60fps (varsayilan 0.15).
    """
    max_pct  = thr.get("dup_frame_max_pct", 5.0)
    n_noise  = thr.get("freeze_noise", 0.0005)
    d_min    = thr.get("freeze_min_secs", 0.15)
    stdout, _, rc = _run([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "json", path
    ])
    if rc != 0:
        return {"pass": False, "error": "ffprobe_failed"}
    try:
        total = float(json.loads(stdout)["format"]["duration"])
    except (KeyError, ValueError, json.JSONDecodeError):
        return {"pass": False, "error": "duration_parse_error"}

    # Aynı çözmede kare tekrarı kadansı da ölçülür (ayrı geçiş = 4K'da ikinci tam çözme): küçültülmüş
    # gri karede ardışık kare farkının ortalaması (tblend + signalstats YAVG) her kare için yazılır.
    _, stderr, _ = _run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", path, "-an",
        "-vf", (f"freezedetect=n={n_noise}:d={d_min},scale=320:-2,format=gray,"
               "tblend=all_mode=difference,signalstats,metadata=print:key=lavfi.signalstats.YAVG"),
        "-f", "null", "-"
    ], timeout=QC_COZME_SURESI)

    # FIX: zaman asimi donma bulunamadı anlamına gelmez
    if stderr == "TIMEOUT":
        return {"pass": True, "skipped": f"timeout_{QC_COZME_SURESI}s", "total_secs": round(total, 2)}

    freeze_starts: list = []
    freeze_secs = 0.0
    for line in stderr.splitlines():
        ms = re.search(r"freeze_start: ([\d.]+)", line)
        if ms:
            freeze_starts.append(float(ms.group(1)))
        md = re.search(r"freeze_duration: ([\d.]+)", line)
        if md:
            freeze_secs += float(md.group(1))
    # Donma dosya sonuna uzanirsa freeze_duration hic basilmaz;
    # start sayisi > duration sayisi ise son donma kapanmamis demektir
    n_durations = sum(1 for ln in stderr.splitlines() if re.search(r"freeze_duration:", ln))
    if len(freeze_starts) > n_durations and freeze_starts:
        last_start = freeze_starts[n_durations]
        freeze_secs += max(0.0, total - last_start)

    pct = freeze_secs / max(total, 0.001) * 100
    result = {
        "freeze_secs": round(freeze_secs, 2),
        "total_secs":  round(total, 2),
        "dup_frame_pct": round(pct, 2),
        "threshold_pct": max_pct,
        "pass": pct <= max_pct,
    }
    if not result["pass"]:
        result["error"] = f"too_many_dup_frames: {pct:.1f}% > {max_pct}%"
    result["kare_tekrari"] = kare_tekrari_analizi(stderr, video_fps(path), total, thr)
    return result


def kare_tekrari_analizi(stderr: str, fps: Optional[float], total: float, thr: dict) -> dict:
    """Ardışık kare farklarından (tblend+signalstats YAVG satırları) 16 fps kare tekrarı kadansını bulur.

    Kare tekrarlı 60 fps (RIFE yedeği) videoda değişen kareler 3-4 kare arayla gelir, aradakiler birebir
    aynıdır. pass=False -> videonun tekrar_kapsam_max'tan fazlası etkin ~16 fps (60 fps kuralı çiğnenmiş)."""
    if not fps or fps < thr.get("fps_60_threshold", 50.0) or total <= 0:
        return {"pass": True, "skipped": "not_60fps"}
    farklar = [float(x) for x in re.findall(r"lavfi\.signalstats\.YAVG=([\d.]+)", stderr)]
    if len(farklar) < 2:
        return {"pass": True, "skipped": "fark_yok", "olculen_cift": len(farklar)}
    eps = thr.get("tekrar_fark_max", 0.10)
    degisen = [i for i, f in enumerate(farklar) if f >= eps]
    a_min, a_max = thr.get("tekrar_aralik_min", 3), thr.get("tekrar_aralik_max", 4)
    dizi_min = thr.get("tekrar_dizi_min", 4)
    kapsam_kare, dizi = 0, []
    for ara in [b - a for a, b in zip(degisen, degisen[1:])] + [0]:  # sonda 0: son diziyi kapat
        if a_min <= ara <= a_max:
            dizi.append(ara)
            continue
        if len(dizi) >= dizi_min:
            kapsam_kare += sum(dizi)
        dizi = []
    kapsam = kapsam_kare / len(farklar)
    ayni = sum(1 for f in farklar if f < eps)
    sonuc = {"pass": kapsam <= thr.get("tekrar_kapsam_max", 0.25), "olculen_cift": len(farklar),
             "ayni_kare_pct": round(100 * ayni / len(farklar), 1), "kapsam": round(kapsam, 3)}
    if not sonuc["pass"]:
        sonuc["error"] = (f"frame_duplication_16fps: videonun %{kapsam * 100:.0f}'i kare tekrarı "
                          f"(etkin ~16 fps, gerçek 60 fps değil)")
    return sonuc


def check_audio(path: str, thr: dict, audio_bekleniyor: bool = False) -> dict:
    """Ses seviyesi (LUFS) ve klipling kontrolu.
    audio_bekleniyor=True ise ses akışı yokluğu HARD FAIL — ERR-FOX-04 fix."""
    stdout, _, _ = _run([
        "ffprobe", "-v", "error",
        "-show_entries", "stream=index,codec_type,duration",
        "-of", "json", path
    ])
    try:
        tum = json.loads(stdout).get("streams", [])
    except (json.JSONDecodeError, AttributeError):
        tum = []
    streams = [x for x in tum if x.get("codec_type") == "audio"]
    if not streams:
        if audio_bekleniyor:
            return {"pass": False, "has_audio": False,
                    "error": "audio_stream_missing: ses eklenmesi beklendi ama video'da ses akışı yok (0 audio streams)"}
        # Ses istenmediyse (Mert 6 Ara: "sessiz" isteği, ses anahtarı olmayan sahne) sessiz video meşrudur.
        # #187 bunu da FAIL yapıyordu: veto ONAYLANDI derken run_qc pass=False ve X-QC: fail dönüyordu.
        # Ses bekleniyorsa yukarıdaki audio_stream_missing + P0 AUDIO_STREAM_ZERO zaten reddeder.
        return {"pass": True, "has_audio": False, "skipped": "no_audio_stream"}

    lufs_min = thr.get("audio_lufs_min", -23.0)
    lufs_max = thr.get("audio_lufs_max", -9.0)
    tp_max   = thr.get("audio_tp_max_db", -1.0)

    # silencedetect aynı geçişte: Veto P0 AUDIO_90PCT_SILENT (< -55 dB) için sessizlik yüzdesi
    # -vn: yalnız ses çözülür. Eskiden görüntü de çözülüyordu (30 sn 1080p60'ta ~7 sn boşa; 28 sn
    # zaman aşımına yaklaşınca ölçüm "skipped" ile sessizce geçiyordu).
    _, stderr, _ = _run([
        "ffmpeg", "-i", path, "-vn",
        "-af", "silencedetect=noise=-55dB:d=0.1,loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
        "-f", "null", "-"
    ], timeout=28)

    # FIX: zaman asimi ses verisinden emin olunamaz; atla
    if stderr == "TIMEOUT":
        return {"pass": True, "has_audio": True, "skipped": "timeout_28s"}

    # loudnorm JSON blogu stderr'de
    jm = re.search(r'\{[^{}]*"input_i"[^{}]*\}', stderr, re.DOTALL)
    lufs_data = {}
    if jm:
        try:
            lufs_data = json.loads(jm.group())
        except json.JSONDecodeError:
            pass

    result = {"has_audio": True}
    result.update(_ses_sure_olcumleri(tum, streams, stderr))
    errors = []
    if lufs_data:
        try:
            integ = float(lufs_data.get("input_i", "-inf"))
            tp    = float(lufs_data.get("input_tp", "0"))
            # Tamamen sessiz iz "-inf" verir; JSON'da sonsuz yoktur, /status bu değerle 500 dönüyordu.
            result["integrated_lufs"] = round(integ, 1) if math.isfinite(integ) else None
            result["true_peak_db"]    = round(tp, 1) if math.isfinite(tp) else None
            if integ < lufs_min:
                errors.append(f"audio_too_quiet: {integ:.1f} LUFS < {lufs_min}")
            elif integ > lufs_max:
                errors.append(f"audio_too_loud: {integ:.1f} LUFS > {lufs_max}")
            # Faz F (H4): çıktı -20.0 LUFS geldi, hedef -16.0. -23..-9 penceresi hedefe göre çok geniş
            # olduğu için kapı "geçti" dedi ve 4 LU eksik seviye sessizce yayına gitti. Hedeften sapma
            # işi reddetmez (dinamik kararı miks tarafında) ama rapora ve iş uyarısına düşer.
            hedef = thr.get("audio_lufs_hedef")
            tolerans = float(thr.get("audio_lufs_tolerans", 1.0))
            if hedef is not None and abs(integ - float(hedef)) > tolerans:
                result["seviye_uyarisi"] = (f"audio_level_off_target: {integ:.1f} LUFS, hedef {float(hedef):.1f} "
                                            f"(±{tolerans:.1f} LU)")
            if tp > tp_max:
                errors.append(f"audio_clipping: true_peak {tp:.1f} dBTP > {tp_max}")
        except (TypeError, ValueError):
            result["lufs_parse_warning"] = "could_not_parse_lufs"
    else:
        result["lufs_parse_warning"] = "loudnorm_output_not_found"

    result["pass"] = len(errors) == 0
    if errors:
        result["errors"] = errors
    return result


def _sure(stream: dict) -> Optional[float]:
    try:
        d = float(stream.get("duration"))
        return d if d > 0 else None
    except (TypeError, ValueError):
        return None


def _ses_sure_olcumleri(tum: list, ses: list, stderr: str) -> dict:
    """Veto anahtarları (run_qc -> veto_kuralı_uygula): sessizlik yüzdesi ve sesin görüntüyü aşması (sn).
    Ölçülemeyen değer eklenmez (veto 0 varsayar)."""
    out: dict = {}
    ses_sure = max((d for d in map(_sure, ses) if d), default=None)
    video_sure = max((d for d in (_sure(x) for x in tum if x.get("codec_type") == "video") if d), default=None)
    if ses_sure and video_sure:
        out["ses_goruntuyu_asıyor_sn"] = round(max(0.0, ses_sure - video_sure), 3)
    if ses_sure:
        sessiz = 0.0
        acik = None
        for m in re.finditer(r"silence_(start|end): *(-?[\d.]+)", stderr):
            t = float(m.group(2))
            if m.group(1) == "start":
                acik = max(0.0, t)
            elif acik is not None:
                sessiz += max(0.0, t - acik)
                acik = None
        if acik is not None:  # dosya sonuna kadar süren sessizlik (bitiş satırı yazılmayabilir)
            sessiz += max(0.0, ses_sure - acik)
        out["sessizlik_yuzdesi"] = round(min(100.0, 100.0 * sessiz / ses_sure), 1)
    return out


def _akis_sureleri(path: str) -> dict:
    """İlk video ve ilk ses akışının süresi (sn); akış süresi yoksa kap süresi kullanılmaz (None)."""
    stdout, _, rc = _run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration",
                          "-of", "json", path])
    sureler: dict = {}
    if rc != 0:
        return sureler
    try:
        for st in json.loads(stdout).get("streams", []):
            tur = st.get("codec_type")
            if tur in ("audio", "video") and tur not in sureler:
                try:
                    sureler[tur] = float(st.get("duration"))
                except (TypeError, ValueError):
                    pass
    except (json.JSONDecodeError, AttributeError):
        pass
    return sureler


def video_fps(path: str) -> Optional[float]:
    """İlk video akışının kare hızı (avg_frame_rate, yoksa r_frame_rate)."""
    stdout, _, rc = _run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=avg_frame_rate,r_frame_rate", "-of", "json", path])
    if rc != 0:
        return None
    try:
        st = json.loads(stdout)["streams"][0]
    except (json.JSONDecodeError, KeyError, IndexError):
        return None
    for anahtar in ("avg_frame_rate", "r_frame_rate"):
        try:
            num, den = map(float, str(st.get(anahtar, "0/0")).split("/"))
            if num > 0 and den > 0:
                return num / den
        except ValueError:
            continue
    return None


def check_stutter(path: str, thr: dict) -> dict:
    """
    60fps iceriklerde titreme (duzensiz kare araligi) kontrolu.
    Sadece fps >= fps_60_threshold ise calisir.
    """
    max_pct    = thr.get("stutter_max_pct", 5.0)
    fps_thresh = thr.get("fps_60_threshold", 50.0)

    stdout, _, rc = _run([
        "ffprobe", "-v", "error",
        "-select_streams", "v:0",
        "-show_entries", "stream=r_frame_rate",
        "-of", "json", path
    ])
    if rc != 0:
        return {"pass": True, "skipped": "ffprobe_failed"}
    try:
        fps_str = json.loads(stdout)["streams"][0]["r_frame_rate"]
        num, den = map(int, fps_str.split("/"))
        fps = num / max(den, 1)
    except (KeyError, IndexError, ValueError, json.JSONDecodeError, ZeroDivisionError):
        return {"pass": True, "skipped": "fps_parse_error"}

    if fps < fps_thresh:
        return {"pass": True, "skipped": f"not_60fps ({fps:.0f}fps)", "fps": round(fps, 1)}

    result = {"fps": round(fps, 1)}

    # İlk 30 saniyenin kare zamanları: paket sunum zamanlarından (çözme yok). Eskiden showinfo ile tüm
    # kareler çözülüyordu: 30 sn 4K60'ta 23.7 sn, 28 sn zaman aşımına kıl payı. B-kareler kod sırasında
    # gelir, sıralanır.
    stdout, stderr, rc = _run([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-read_intervals", "%+30",
        "-show_entries", "packet=pts_time", "-of", "csv=p=0", path
    ], timeout=QC_COZME_SURESI)

    if stderr == "TIMEOUT":
        return {"pass": True, "skipped": f"timeout_{QC_COZME_SURESI}s", **result}

    pts_times = []
    for satir in stdout.splitlines():
        try:
            pts_times.append(float(satir.strip().strip(",")))
        except ValueError:
            continue
    pts_times.sort()

    if len(pts_times) < 2:
        return {"pass": True, "skipped": "insufficient_frames", **result}

    expected = 1.0 / fps
    intervals = [pts_times[i + 1] - pts_times[i] for i in range(len(pts_times) - 1)]
    stutter_n = sum(1 for iv in intervals if abs(iv - expected) > expected * 0.5)
    stutter_pct = stutter_n / max(len(intervals), 1) * 100

    result["stutter_frames"] = stutter_n
    result["sampled_frames"] = len(intervals)
    result["stutter_pct"]   = round(stutter_pct, 2)
    result["threshold_pct"] = max_pct
    result["pass"] = stutter_pct <= max_pct
    if not result["pass"]:
        result["error"] = f"stutter_detected: {stutter_pct:.1f}% > {max_pct}%"
    return result


def run_qc(
    path: str,
    requested_duration: Optional[float] = None,
    target_res: Optional[str] = None,
    thresholds: Optional[dict] = None,
    audio_bekleniyor: bool = False,
    target_fps: Optional[float] = None,
    kare_tarama: bool = True,
    rife_yedek: bool = False,
) -> dict:
    """
    Tum QC kontrollerini calistirir.
    target_fps: beklenen kare hızı (workers.uretim_fps); verilirse sapma P0 WRONG_FPS.
    kare_tarama: 0.5 sn kare taraması (run_vision_qc_v2) veto sayımına girer.
    audio_bekleniyor=True: ses akışı yokluğu hard-fail (ERR-FOX-04).
    rife_yedek=True: üretimde RIFE düştü, kareler tekrarla 60 fps'e çevrildi (workers) -> P0 veto.
    Donus: {pass, errors, checks, elapsed_secs, thresholds}
    """
    t0  = time.time()
    thr = {**DEFAULT_THRESHOLDS, **(thresholds or {})}
    checks: dict = {}

    # 1. Butunluk (basarisiz olursa diger kontroller anlamli degil)
    checks["integrity"] = check_integrity(path)
    if not checks["integrity"]["pass"]:
        return {
            "pass": False,
            "errors": [checks["integrity"].get("error", "integrity_failed")],
            "checks": checks,
            "elapsed_secs": round(time.time() - t0, 2),
        }

    checks["duration"]     = check_duration(path, requested_duration, thr)
    checks["resolution"]   = check_resolution(path, target_res, thr)
    checks["dup_frames"]   = check_dup_frames(path, thr)
    checks["kare_tekrari"] = checks["dup_frames"].pop("kare_tekrari", None) or {"pass": True,
                                                                              "skipped": "olculemedi"}
    if rife_yedek:
        checks["rife_yedek"] = {"pass": False, "error": "rife_fallback: RIFE ara kare üretemedi, kareler "
                                                        "tekrarla 60 fps'e çevrildi (gerçek 60 fps değil)"}
    checks["audio"]        = check_audio(path, thr, audio_bekleniyor=audio_bekleniyor)
    checks["stutter"]      = check_stutter(path, thr)
    checks["motion_rate"]  = check_motion_rate(path, thr)
    fps = video_fps(path)
    checks["fps"] = {"pass": True, "fps": round(fps, 3) if fps else None, "target_fps": target_fps}
    if target_fps and (fps is None or abs(fps - float(target_fps)) > 0.5):
        checks["fps"]["pass"] = False
        checks["fps"]["error"] = f"wrong_fps: {None if fps is None else round(fps, 2)} != {target_fps}"
    if kare_tarama:
        v2 = run_vision_qc_v2(path)
        checks["frame_scan"] = {
            "pass": v2["anomali_kareler"] <= 2 and v2["toplam_kare"] > 0,
            "toplam_kare": v2["toplam_kare"], "anomali_kareler": v2["anomali_kareler"],
            "anomaliler": [k for k in v2["kare_loglari"] if k.get("anomali")][:10],
            "elapsed_secs": v2["elapsed_secs"],
        }
        if not checks["frame_scan"]["pass"]:
            checks["frame_scan"]["error"] = (f"frame_anomalies: {v2['anomali_kareler']}/{v2['toplam_kare']}"
                                             if v2["toplam_kare"] else "frame_scan_empty: kare listesi alınamadı")

    errors = []
    for name, r in checks.items():
        if name in RAPOR_ONLY_KONTROLLER:
            continue   # sonucu raporlanir, QC'yi dusurmez (bkz. RAPOR_ONLY_KONTROLLER)
        if not r.get("pass", True):
            err = r.get("error") or r.get("errors") or f"{name}_failed"
            if isinstance(err, list):
                errors.extend(err)
            else:
                errors.append(err)

    # --- Protokol V3.1 Veto Kuralı ---
    audio_res = checks["audio"]
    # has_audio=False → stream_sayisi 0; has_audio=True → en az 1 akış var
    stream_sayisi = audio_res.get("audio_stream_count", 0 if not audio_res.get("has_audio", True) else 1)
    audio_qc_dict = {
        "audio_stream_count": stream_sayisi,
        "audio_bekleniyor": audio_bekleniyor,
        "sessizlik_yuzdesi": audio_res.get("sessizlik_yuzdesi", 0),
        "ses_goruntuyu_asıyor_sn": audio_res.get("ses_goruntuyu_asıyor_sn", 0),
    }
    res_res = checks["resolution"]
    qc_son_dict = {
        "yanlis_cozunurluk": not res_res.get("pass", True) and bool(target_res),
        "yanlis_fps": not checks["fps"]["pass"],
        "anomali_sayisi": (checks["frame_scan"]["anomali_kareler"] if checks["frame_scan"]["toplam_kare"]
                           else 99) if "frame_scan" in checks else 0,
        "rife_yedek": rife_yedek,
        "kare_tekrari": not checks["kare_tekrari"].get("pass", True),
    }
    veto_sonucu = veto_kuralı_uygula(qc_son_dict, audio_qc_dict, vision_score=0.0)

    gecti = len(errors) == 0 and veto_sonucu["karar"] == "ONAYLANDI"
    # Reddetmeyen ama raporlanması gereken sapmalar (Faz F: hedeften 4 LU düşük seviye sessizce geçmişti).
    uyarilar = [u for u in (checks.get("audio", {}).get("seviye_uyarisi"),
                            checks.get("motion_rate", {}).get("error"),
                            checks.get("motion_rate", {}).get("warning")) if u]
    return {
        "pass": gecti,
        "uyarilar": uyarilar,
        "karar": veto_sonucu["karar"],
        "veto": veto_sonucu["veto"],
        "p0": veto_sonucu["p0"],
        "p1": veto_sonucu["p1"],
        "errors": errors,
        "checks": checks,
        "elapsed_secs": round(time.time() - t0, 2),
        "thresholds": thr,
    }


# ---------------------------------------------------------------------------
# Gorsel QC — 2. katman
# ---------------------------------------------------------------------------

def _yavg_dizisi(path: str) -> list:
    """Her karenin ortalama parlakligi (Y, 0-255)."""
    stdout, stderr, rc = _run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", path,
        "-vf", f"{TITREME_OLCEK},signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-",
        "-an", "-f", "null", "-",
    ], timeout=QC_COZME_SURESI)
    if stderr == "TIMEOUT":
        return None
    if rc != 0:
        return []
    return [float(m) for m in re.findall(r"lavfi\.signalstats\.YAVG=([0-9.]+)", stdout)]


def check_flicker(path: str, thr: dict) -> dict:
    """Kareden kareye parlaklik salinimi.

    Ikinci fark |Y[i] - (Y[i-1] + Y[i+1]) / 2| kullanilir: yavas kararma/aydinlanma
    ve kameranin isiga donmesi ~0 verir, ileri-geri yanip sonme buyuk deger verir.
    """
    y = _yavg_dizisi(path)
    if y is None:
        return {"pass": True, "skipped": True, "reason": f"timeout_{QC_COZME_SURESI}s"}
    if len(y) < 3:
        return {"pass": True, "skipped": True, "reason": "yetersiz_kare"}
    farklar = [abs(y[i] - (y[i - 1] + y[i + 1]) / 2) for i in range(1, len(y) - 1)]
    siyah_pct = 100.0 * sum(1 for v in y if v <= thr.get("siyah_yavg_max", 20.0)) / len(y)
    beyaz_pct = 100.0 * sum(1 for v in y if v >= thr.get("beyaz_yavg_min", 230.0)) / len(y)
    titreyen = sum(1 for f in farklar if f > thr["flicker_jump"])
    pct = 100.0 * titreyen / len(farklar)
    sonuc = {
        "frames": len(y),
        "flicker_pct": round(pct, 2),
        "max_jump": round(max(farklar), 2),
        "black_pct": round(siyah_pct, 2),
        "white_pct": round(beyaz_pct, 2),
        "threshold_pct": thr["flicker_max_pct"],
        "pass": pct <= thr["flicker_max_pct"],
    }
    if not sonuc["pass"]:
        sonuc["error"] = f"flicker_detected: {pct:.1f}% > {thr['flicker_max_pct']}%"
    return sonuc


def check_collapse(flicker: dict, thr: dict) -> dict:
    """Çökmüş video: karelerin çoğu siyah ya da beyaz. Ayrı çözme yapmaz, check_flicker'ın parlaklık
    dizisinden (black_pct/white_pct) okur; ölçüm yoksa (zaman aşımı/az kare) atlanır."""
    siyah, beyaz = flicker.get("black_pct"), flicker.get("white_pct")
    if siyah is None or beyaz is None:
        return {"pass": True, "skipped": True, "reason": "parlaklik_olcumu_yok"}
    esik = thr.get("cokus_kare_pct", 50.0)
    sonuc = {"black_pct": siyah, "white_pct": beyaz, "threshold_pct": esik,
             "pass": siyah < esik and beyaz < esik}
    if siyah >= esik:
        sonuc["error"] = f"black_screen: {siyah:.0f}% kare siyah"
    elif beyaz >= esik:
        sonuc["error"] = f"white_screen: {beyaz:.0f}% kare beyaz"
    return sonuc


def check_sharpness(path: str, thr: dict) -> dict:
    """ffmpeg blurdetect ortalamasi; yuksek = bulanik. Filtre yoksa (ffmpeg<5.1) atlanir."""
    _, stderr, rc = _run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", path,
        "-vf", f"fps={BULANIKLIK_ORNEK_FPS},blurdetect", "-an", "-f", "null", "-",
    ], timeout=QC_COZME_SURESI)
    if stderr == "TIMEOUT":  # eskiden "blurdetect_yok" yazıyordu: atlanmanın gerçek sebebi gizleniyordu
        return {"pass": True, "skipped": True, "reason": f"timeout_{QC_COZME_SURESI}s"}
    m = re.search(r"blur mean:\s*([0-9.]+)", stderr)
    if rc != 0 or not m:
        return {"pass": True, "skipped": True, "reason": "blurdetect_yok"}
    blur = float(m.group(1))
    sonuc = {"blur_mean": round(blur, 2), "threshold": thr["blur_max"], "pass": blur <= thr["blur_max"]}
    if not sonuc["pass"]:
        sonuc["error"] = f"blurry: {blur:.1f} > {thr['blur_max']}"
    return sonuc


HAREKET_ORNEK_FPS = 12          # hareket ölçümü için saniyede örneklenen kare


def check_motion_rate(path: str, thr: dict) -> dict:
    """İstenmeyen yavaş çekim: içerik normal hızda mı akıyor?

    Neden ayrı bir kontrol: check_dup_frames ve kare_tekrari donmuş ya da tekrar
    eden kareyi yakalar, ama model gerçek ara kareler üretip sahneyi ağır çekim
    oynattığında kareler birbirinden farklıdır — o kontroller temiz geçer.
    Burada ölçülen, ZAMAN başına hareket: klip HAREKET_ORNEK_FPS'e yeniden
    örneklenir, ardışık kare farkının ortalama parlaklığı alınır. Kap fps'inden
    bağımsızdır, bu yüzden 60 fps'e yükseltilmiş videoda da anlamlıdır (ham kare
    farkına bakmak orada yanıltır: interpolasyon ardışık kareleri benzetir).

    Sentetik ölçüm (540x960, 5 sn, aynı kaynak):
        normal akış            2.56
        5 kat yavaşlatılmış    0.58
        çok hafif kaydırma     0.27
        tamamen donuk          0.00

    Sakin bir plan da düşük değer verir, bu yüzden eşik bilerek düşük tutuldu ve
    bu kontrol veto listesinde DEĞİL: raporlar, karar insana/sürücüye bırakılır.
    """
    stdout, stderr, rc = _run([
        "ffmpeg", "-hide_banner", "-nostats", "-i", path,
        "-vf", (f"fps={HAREKET_ORNEK_FPS},{TITREME_OLCEK},tblend=all_mode=difference,"
                "signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-"),
        "-an", "-f", "null", "-",
    ], timeout=QC_COZME_SURESI)
    if stderr == "TIMEOUT":
        return {"pass": True, "skipped": True, "reason": f"timeout_{QC_COZME_SURESI}s"}
    if rc != 0:
        return {"pass": True, "skipped": True, "reason": "olculemedi"}
    # ilk kare tblend'de kendisiyle harmanlanır (fark 0), ölçüme katılmaz
    degerler = [float(m) for m in re.findall(r"lavfi\.signalstats\.YAVG=([0-9.]+)", stdout)][1:]
    if len(degerler) < 2:
        return {"pass": True, "skipped": True, "reason": "yetersiz_kare"}
    hareket = sum(degerler) / len(degerler)
    alt, ust = thr["hareket_min"], thr["hareket_suphe"]
    sonuc = {
        "motion_per_sample": round(hareket, 3),
        "samples": len(degerler),
        "sample_fps": HAREKET_ORNEK_FPS,
        "threshold": alt,
        "suspect_below": ust,
        "pass": hareket >= alt,
    }
    if hareket < alt:
        sonuc["error"] = (f"slow_motion: zaman başına hareket {hareket:.2f} < {alt} "
                          f"(klip normal hızda akmıyor)")
    elif hareket < ust:
        sonuc["warning"] = (f"slow_motion_suspect: {hareket:.2f} < {ust}; sakin planda normal "
                            f"olabilir, gözle doğrula")
    return sonuc


def _video_suresi(path: str) -> float:
    """Kap süresi; okunamazsa video akışının süresi; o da yoksa 0 (çağıran QC'yi düşürür)."""
    stdout, _, rc = _run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path])
    try:
        sure = float(stdout.strip()) if rc == 0 else 0.0
    except ValueError:
        sure = 0.0
    if sure > 0:
        return sure
    return float(_akis_sureleri(path).get("video") or 0.0)


def _ornek_kareler(path: str, adet: int, hedef_dizin: str) -> list:
    """Videodan esit aralikli `adet` kareyi PNG olarak cikarir, yollarini dondurur."""
    sure = _video_suresi(path)
    if sure <= 0:
        print(f"[qc] süre okunamadı, kare çıkarılamıyor: {path}")
        return []
    yollar = []
    for i in range(adet):
        t = sure * (i + 0.5) / adet
        yol = os.path.join(hedef_dizin, f"kare_{i}.png")
        _, _, rc = _run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", path,
                         "-frames:v", "1", yol])
        if rc == 0 and os.path.isfile(yol):
            yollar.append(yol)
    return yollar


def _skor_listesi(deger) -> list:
    """Skorlayici tek sayi ya da kare basina liste dondurebilir; her zaman liste yapar."""
    if isinstance(deger, (list, tuple)):
        return [float(x) for x in deger]
    return [float(deger)]


def check_alignment(path: str, prompt: Optional[str], thr: dict, scorer=None,
                    gerekli: Optional[list] = None, yasak: Optional[list] = None) -> dict:
    """Prompt uyumu — Kalite Anayasasi md. 4 ("prompta %100 uyuyor mu?").

    scorer(kare_yollari, metin) -> 0..1 skor ya da kare basina skor listesi.
    - Genel uyum: tum promptun karelerle ortalama benzerligi >= align_min.
    - gerekli: prompttaki kritik ogeler (Ingilizce kisa ifadeler, orn. "red umbrella").
      Her oge en az bir karede taban metne ("a photo") gore >= elem_margin yuksek
      skor almali; yoksa "missing" (md. 1: sifir atlama).
    - yasak: kullanicinin istemedigi ogeler (md. 2, orn. "yagmursuz" -> "rain").
      Herhangi bir karede tabana gore >= yasak_margin yuksekse "forbidden_present".
      Not: hizli modda (lightx2v, CFG 1.0) negatif prompt etkisizdir; yasak ogeleri
      yakalamanin tek yolu bu kontroldur.
    Kare basina en yuksek skor kullanilir: zaman cizelgeli promptta oge yalnizca
    bir bolumde gorunebilir (md. 3).

    Skorlayici verilmezse atlanir: canli sunucuda VRAM Wan'a ayrildigi icin model
    otomatik yuklenmez; cagiran taraf clip_skorlayici() gibi bir skorlayici gecirir.
    """
    gerekli = [g for g in (gerekli or []) if g and g.strip()]
    yasak = [y for y in (yasak or []) if y and y.strip()]
    if scorer is None or not (prompt or gerekli or yasak):
        return {"pass": True, "skipped": True, "reason": "skorlayici_yok" if scorer is None else "prompt_yok"}
    import tempfile
    with tempfile.TemporaryDirectory(prefix="qc_kare_") as d:
        kareler = _ornek_kareler(path, int(thr["align_frames"]), d)
        if not kareler:   # denetlenecek şey var ama kare yok: sessizce geçirme (Kara Liste #2)
            return {"pass": False, "reason": "kare_cikarilamadi",
                    "error": "vision_frames_unreadable: uyum denetimi için kare çıkarılamadı"}
        try:
            genel = _skor_listesi(scorer(kareler, prompt)) if prompt else None
            if gerekli or yasak:
                taban = _skor_listesi(scorer(kareler, "a photo"))
                fark = lambda metin: max(  # noqa: E731
                    a - b for a, b in zip(_skor_listesi(scorer(kareler, f"a photo of {metin}")), taban))
                gerekli_fark = {g: round(fark(g), 4) for g in gerekli}
                yasak_fark = {y: round(fark(y), 4) for y in yasak}
            else:
                gerekli_fark, yasak_fark = {}, {}
        except Exception as exc:  # Mert kararı: skorlayıcı hatası sessizce geçmez -> RED / reroll
            return {"pass": False, "reason": "skorlayici_hatasi",
                    "error": f"vision_scorer_error: {type(exc).__name__}: {exc}"[:200]}

    sonuc = {"frames": len(kareler), "threshold": thr["align_min"]}
    hatalar = []
    if genel is not None:
        skor = sum(genel) / len(genel)
        sonuc["score"] = round(skor, 4)
        if skor < thr["align_min"]:
            hatalar.append(f"prompt_mismatch: {skor:.3f} < {thr['align_min']}")
    if gerekli_fark:
        sonuc["gerekli"] = gerekli_fark
        eksik = [g for g, f in gerekli_fark.items() if f < thr["elem_margin"]]
        if eksik:
            sonuc["eksik"] = eksik
            hatalar.append("missing: " + ", ".join(eksik))
    if yasak_fark:
        sonuc["yasak"] = yasak_fark
        fazla = [y for y, f in yasak_fark.items() if f >= thr["yasak_margin"]]
        if fazla:
            sonuc["fazla"] = fazla
            hatalar.append("forbidden_present: " + ", ".join(fazla))
    sonuc["pass"] = not hatalar
    if hatalar:
        sonuc["error"] = "; ".join(hatalar)
    return sonuc


# model_id -> safetensors içeren sabit revizyon (refs/pr/66, SFconvertbot dönüşümü; ağırlıklar main ile aynı)
_CLIP_SAFETENSORS = {"openai/clip-vit-base-patch32": "c237dc49a33fc61debc9276459120b7eac67e7ef"}
# refs/pr/3 (SFconvertbot safetensors dönüşümü, ağırlıklar main ile aynı)
_CLAP_SAFETENSORS = {"laion/clap-htsat-unfused": "79b58ed25fc00386262a2bea4b19fd21dc4310a0"}


def clip_skorlayici(model_id: str = "openai/clip-vit-base-patch32", device: str = "cpu"):
    """transformers CLIP ile skorlayici uretir (yalnizca cagrilinca yuklenir).

    Skor: her karenin metinle kosinus benzerligi (kare basina liste).
    """
    import torch
    from PIL import Image
    from transformers import CLIPModel, CLIPProcessor

    # Pod torch 2.4: transformers>=4.50 .bin ağırlığı reddediyor (CVE-2025-32434) -> safetensors şart.
    # openai deposunun main'inde yalnız pytorch_model.bin var; aynı ağırlıkların safetensors kopyası sabit commit'te.
    rev = _CLIP_SAFETENSORS.get(model_id)
    kw = {"revision": rev, "use_safetensors": True} if rev else {}
    model = CLIPModel.from_pretrained(model_id, **kw).to(device).eval()
    islemci = CLIPProcessor.from_pretrained(model_id, **({"revision": rev} if rev else {}))

    def skorla(kare_yollari, prompt):
        resimler = [Image.open(y).convert("RGB") for y in kare_yollari]
        girdi = islemci(text=[prompt], images=resimler, return_tensors="pt",
                        padding=True, truncation=True).to(device)
        with torch.no_grad():
            r = model.get_image_features(pixel_values=girdi["pixel_values"])
            m = model.get_text_features(input_ids=girdi["input_ids"],
                                        attention_mask=girdi["attention_mask"])
        r = r / r.norm(dim=-1, keepdim=True)
        m = m / m.norm(dim=-1, keepdim=True)
        return [float(x) for x in (r @ m.T).squeeze(-1)]

    return skorla


def _ses_var_mi(path: str) -> bool:
    stdout, _, rc = _run(["ffprobe", "-v", "error", "-select_streams", "a",
                          "-show_entries", "stream=index", "-of", "csv=p=0", path])
    return rc == 0 and bool(stdout.strip())


def _ses_pencereleri(path: str, hedef_dizin: str, pencere_sn: float, sr: int = 48000) -> list:
    """Sesi mono WAV pencerelerine boler (CLAP 48 kHz bekler); yollari dondurur."""
    desen = os.path.join(hedef_dizin, "ses_%03d.wav")
    _, _, rc = _run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vn", "-ac", "1", "-ar", str(sr),
                     "-f", "segment", "-segment_time", f"{pencere_sn:g}", desen], timeout=120)
    if rc != 0:
        return []
    return sorted(os.path.join(hedef_dizin, f) for f in os.listdir(hedef_dizin) if f.startswith("ses_"))


SES_DENETIM_KODU = "AUDIO_CONTENT_UNCHECKED"


def _ses_atlandi(neden: str) -> dict:
    """Ses içeriği HİÇ ölçülmedi. pass=True kalır (üretimi durdurmaz) ama denetlendi=False ile 'geçti'den ayrılır."""
    return {"pass": True, "skipped": True, "denetlendi": False, "reason": neden}


def ses_denetimi_uyarisi(sonuc, ses_bekleniyor: bool = True):
    """check_audio_content sonucu hiç denetim yapmadan geçtiyse iş uyarısı metni, yoksa None.
    Sessiz 'geçti' yasağı: liste_yok / ses_yok / skorlayici_yok / ses_cikarilamadi / skorlayici_hatasi
    (ve sfx_miks.ses_denetleyici'nin clap_yok'u) ses içeriğinin denetlenmediği anlamına gelir."""
    if not sonuc or sonuc.get("denetlendi", not sonuc.get("skipped")):
        return None
    neden = str(sonuc.get("reason") or "bilinmiyor")
    if neden in ("ses_yok", "liste_yok") and not ses_bekleniyor:
        return None
    return f"QC: ses içeriği DENETLENMEDİ ({SES_DENETIM_KODU}: {neden}); 'geçti' sayılmaz"


def check_audio_content(path: str, thr: dict, scorer=None,
                        gerekli: Optional[list] = None, yasak: Optional[list] = None) -> dict:
    """Ses icerigi uyumu — Kalite Anayasasi md. 1-2'nin ses tarafi.

    scorer(wav_yollari, metin) -> pencere basina 0..1 skor listesi (ya da tek sayi).
    - gerekli: istenen sesler (orn. "thunder"); en az bir pencerede "the sound of X"
      skoru "a sound" tabanindan >= ses_elem_margin yuksek olmali, yoksa "audio_missing".
    - yasak: istenmeyen sesler (orn. kapali mekan -> "birds chirping", "wind");
      herhangi bir pencerede tabandan >= ses_yasak_margin yuksekse "audio_forbidden".
    Ses akisi yoksa: gerekli ses varsa hata, yoksa atlanir. Skorlayici yoksa atlanir.
    """
    gerekli = [g for g in (gerekli or []) if g and g.strip()]
    yasak = [y for y in (yasak or []) if y and y.strip()]
    if not (gerekli or yasak):
        return _ses_atlandi("liste_yok")
    if not _ses_var_mi(path):
        if gerekli:
            return {"pass": False, "denetlendi": True, "eksik": gerekli,
                    "error": "audio_missing: " + ", ".join(gerekli)}
        return _ses_atlandi("ses_yok")
    if scorer is None:
        return _ses_atlandi("skorlayici_yok")
    import tempfile
    with tempfile.TemporaryDirectory(prefix="qc_ses_") as d:
        pencereler = _ses_pencereleri(path, d, float(thr["ses_pencere_sn"]))
        if not pencereler:
            return _ses_atlandi("ses_cikarilamadi")
        try:
            taban = _skor_listesi(scorer(pencereler, "a sound"))
            fark = lambda m: max(  # noqa: E731
                a - b for a, b in zip(_skor_listesi(scorer(pencereler, f"the sound of {m}")), taban))
            gerekli_fark = {g: round(fark(g), 4) for g in gerekli}
            yasak_fark = {y: round(fark(y), 4) for y in yasak}
        except Exception as exc:  # skorlayici hatasi kapiyi dusurmemeli
            return _ses_atlandi(f"skorlayici_hatasi: {exc}"[:200])
    sonuc = {"windows": len(pencereler), "gerekli": gerekli_fark, "yasak": yasak_fark, "denetlendi": True}
    hatalar = []
    eksik = [g for g, f in gerekli_fark.items() if f < thr["ses_elem_margin"]]
    fazla = [y for y, f in yasak_fark.items() if f >= thr["ses_yasak_margin"]]
    if eksik:
        sonuc["eksik"] = eksik
        hatalar.append("audio_missing: " + ", ".join(eksik))
    if fazla:
        sonuc["fazla"] = fazla
        hatalar.append("audio_forbidden: " + ", ".join(fazla))
    sonuc["pass"] = not hatalar
    if hatalar:
        sonuc["error"] = "; ".join(hatalar)
    return sonuc


def clap_skorlayici(model_id: str = "laion/clap-htsat-unfused", device: str = "cpu"):
    """transformers CLAP (Apache-2.0) ile ses-metin skorlayici; yalnizca cagrilinca yuklenir.

    Skor: her ses penceresinin metinle kosinus benzerligi (pencere basina liste).
    """
    import numpy as np
    import torch
    import wave
    from transformers import ClapModel, ClapProcessor

    # CLIP ile aynı: laion main'de yalnız pytorch_model.bin var; safetensors kopyası sabit commit'te.
    rev = _CLAP_SAFETENSORS.get(model_id)
    kw = {"revision": rev, "use_safetensors": True} if rev else {}
    model = ClapModel.from_pretrained(model_id, **kw).to(device).eval()
    islemci = ClapProcessor.from_pretrained(model_id, **({"revision": rev} if rev else {}))

    def _oku(yol):
        with wave.open(yol, "rb") as w:
            ham = w.readframes(w.getnframes())
        return np.frombuffer(ham, dtype=np.int16).astype(np.float32) / 32768.0

    def skorla(wav_yollari, metin):
        sesler = [_oku(y) for y in wav_yollari]
        girdi = islemci(text=[metin], audios=sesler, sampling_rate=48000, return_tensors="pt",
                        padding=True).to(device)
        with torch.no_grad():
            a = model.get_audio_features(input_features=girdi["input_features"],
                                         is_longer=girdi.get("is_longer"))
            m = model.get_text_features(input_ids=girdi["input_ids"],
                                        attention_mask=girdi["attention_mask"])
        a = a / a.norm(dim=-1, keepdim=True)
        m = m / m.norm(dim=-1, keepdim=True)
        return [float(x) for x in (a @ m.T).squeeze(-1)]

    return skorla


# ---------------------------------------------------------------- kadraj + anatomi (poz)
# MediaPipe Pose 33 nokta: 0 burun, 2/5 gözler, 7/8 kulaklar, 11/12 omuz, 13/14 dirsek, 15/16 bilek,
# 23/24 kalça, 25/26 diz, 27/28 ayak bileği. poz(kare_yollari) -> kare başına kişi listesi, kişi =
# 33 adet (x, y, görünürlük); x/y kare boyutuna göre 0..1 (kadraj dışı noktalar <0 ya da >1 olabilir).
_BURUN, _OMUZ, _KALCA = 0, (11, 12), (23, 24)
_UZUVLAR = {"sol_ust_kol": (11, 13), "sol_on_kol": (13, 15), "sag_ust_kol": (12, 14), "sag_on_kol": (14, 16),
            "sol_uyluk": (23, 25), "sol_baldir": (25, 27), "sag_uyluk": (24, 26), "sag_baldir": (26, 28)}
_SOL_SAG = [("sol_ust_kol", "sag_ust_kol"), ("sol_on_kol", "sag_on_kol"),
            ("sol_uyluk", "sag_uyluk"), ("sol_baldir", "sag_baldir")]


def _gorunur(kisi, i, esik):
    return len(kisi) > i and kisi[i][2] >= esik


def _uzaklik(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def _poz_kareleri(path, thr, poz):
    """(kareler, hata_sebebi). Kare çıkarılamaz ya da poz hata verirse sebep döner (kapı düşmez)."""
    import tempfile
    with tempfile.TemporaryDirectory(prefix="qc_poz_") as d:
        kareler = _ornek_kareler(path, int(thr["poz_frames"]), d)
        if not kareler:
            return None, "kare_cikarilamadi"
        try:
            return [list(k or []) for k in poz(kareler)], None
        except Exception as exc:
            return None, f"poz_hatasi: {exc}"[:200]


def bas_kesik_mi(kisi, thr) -> Optional[bool]:
    """Kişinin başı kadrajın üstünden taşıyor mu? Kişi yoksa None.
    Baş tepesi burundan yukarı, burun-omuz mesafesinin yarısı kadar tahmin edilir; tam boy çekimde
    bu kadraj içinde kalmalı. Yakın planda (omuzlar kadraj altında) yüz içerideyse kesik sayılmaz."""
    esik = thr["poz_gorunurluk"]
    govde = [i for i in (*_OMUZ, *_KALCA) if _gorunur(kisi, i, esik) and 0 <= kisi[i][1] <= 1]
    if not govde or len(kisi) <= _BURUN:
        return None
    burun = kisi[_BURUN]
    omuz_y = [kisi[i][1] for i in _OMUZ if len(kisi) > i]
    omuz_orta = sum(omuz_y) / len(omuz_y) if omuz_y else burun[1]
    tepe = burun[1] - 0.5 * max(0.0, omuz_orta - burun[1])
    return tepe < -thr["bas_ust_tolerans"]


def _poz_yok_sonucu(sebep) -> dict:
    """Poz modeli yoksa/hata verirse atlanır (model sorunu videoyu düşürmez); ama videodan kare
    çıkarılamıyorsa video bozuktur: geçirilmez."""
    if sebep == "kare_cikarilamadi":
        return {"pass": False, "reason": sebep, "error": "vision_frames_unreadable: poz için kare çıkarılamadı"}
    return {"pass": True, "skipped": True, "reason": sebep}


def check_head_crop(path: str, thr: dict, poz=None, poz_sonucu=None) -> dict:
    """Kadraj güvenliği: insan görünen karelerin `bas_kesik_oran` kadarında baş kesikse -> head_cropped.
    A/B v3'te 40 videonun 5'inde baş kadraj dışıydı (ab02, ab11, ab12, ab16)."""
    kareler, sebep = poz_sonucu or (_poz_kareleri(path, thr, poz) if poz is not None else (None, "poz_yok"))
    if kareler is None:
        return _poz_yok_sonucu(sebep)
    insanli = kesik = 0
    for kisiler in kareler:
        durum = [bas_kesik_mi(k, thr) for k in kisiler]
        durum = [x for x in durum if x is not None]
        if durum:
            insanli += 1
            kesik += any(durum)
    if not insanli:
        return {"pass": True, "skipped": True, "reason": "insan_yok", "frames": len(kareler)}
    oran = kesik / insanli
    sonuc = {"frames": len(kareler), "human_frames": insanli, "cropped_frames": kesik,
             "cropped_pct": round(100 * oran, 1), "pass": oran < thr["bas_kesik_oran"]}
    if not sonuc["pass"]:
        sonuc["error"] = f"head_cropped: {kesik}/{insanli} kare"
    return sonuc


def _uzuv_oranlari(kisi, esik):
    """Uzuv uzunluğu / gövde (omuz ortası-kalça ortası) uzunluğu. Gövde görünmezse boş."""
    if not all(_gorunur(kisi, i, esik) for i in (*_OMUZ, *_KALCA)):
        return {}
    om = ((kisi[11][0] + kisi[12][0]) / 2, (kisi[11][1] + kisi[12][1]) / 2)
    ka = ((kisi[23][0] + kisi[24][0]) / 2, (kisi[23][1] + kisi[24][1]) / 2)
    govde = _uzaklik(om, ka)
    if govde < 0.02:
        return {}
    return {ad: _uzaklik(kisi[a], kisi[b]) / govde for ad, (a, b) in _UZUVLAR.items()
            if _gorunur(kisi, a, esik) and _gorunur(kisi, b, esik)}


def check_anatomy(path: str, thr: dict, poz=None, poz_sonucu=None) -> dict:
    """Uzuv/eklem anomalisi (2B poz ile): (1) sol-sağ aynı uzuv aşırı farklı uzunlukta, (2) tek kişilik
    karelerde bir uzuv ardışık kareler arasında gövdeye göre aşırı uzayıp kısalıyor (eriyen/uzayan kol).
    2B izdüşümde kısalma doğal olduğundan eşikler geniş tutulur ve anomali en az `anatomi_min_kare`
    karede görülmelidir. Parmak sayısı bu kontrolün kapsamında değildir."""
    kareler, sebep = poz_sonucu or (_poz_kareleri(path, thr, poz) if poz is not None else (None, "poz_yok"))
    if kareler is None:
        return _poz_yok_sonucu(sebep)
    esik = thr["poz_gorunurluk"]
    asimetri, sicrama, olculen = [], [], 0
    onceki = None
    for no, kisiler in enumerate(kareler):
        oranlar = [_uzuv_oranlari(k, esik) for k in kisiler]
        olculen += any(oranlar)
        for o in oranlar:
            for sol, sag in _SOL_SAG:
                if sol in o and sag in o and min(o[sol], o[sag]) > 0:
                    r = max(o[sol], o[sag]) / min(o[sol], o[sag])
                    if r > thr["uzuv_asimetri_max"]:
                        asimetri.append({"kare": no, "uzuv": sol.split("_", 1)[1], "oran": round(r, 2)})
        tek = oranlar[0] if len(oranlar) == 1 and oranlar[0] else None
        if tek and onceki:
            for ad in tek.keys() & onceki.keys():
                if min(tek[ad], onceki[ad]) > 0:
                    r = max(tek[ad], onceki[ad]) / min(tek[ad], onceki[ad])
                    if r > thr["uzuv_sicrama_max"]:
                        sicrama.append({"kare": no, "uzuv": ad, "oran": round(r, 2)})
        onceki = tek
    if not olculen:
        return {"pass": True, "skipped": True, "reason": "insan_yok", "frames": len(kareler)}
    min_kare = int(thr["anatomi_min_kare"])
    kotu = {"asimetri": len({a["kare"] for a in asimetri}) >= min_kare,
            "sicrama": len({a["kare"] for a in sicrama}) >= min_kare}
    sonuc = {"frames": len(kareler), "measured_frames": olculen, "asymmetry": asimetri[:8],
             "limb_jumps": sicrama[:8], "pass": not any(kotu.values())}
    if not sonuc["pass"]:
        sonuc["error"] = "anatomy_anomaly: " + ", ".join(k for k, v in kotu.items() if v)
    return sonuc


# MediaPipe PoseLandmarker (Tasks API). CPU'da çalışır (VRAM Wan'a ayrılı); iki kişiye kadar.
POZ_MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
                 "pose_landmarker_full/float16/latest/pose_landmarker_full.task")
POZ_MODEL_YOLU = os.environ.get("MERT_POZ_MODEL", "/workspace/loras/pose_landmarker_full.task")


def poz_skorlayici(model_yolu: str = POZ_MODEL_YOLU, kisi_sayisi: int = 2):
    """poz(kare_yollari) -> kare başına kişi listesi. mediapipe yoksa ImportError (çağıran atlar)."""
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions
    from mediapipe.tasks.python import vision as mpv

    if not os.path.isfile(model_yolu):
        import urllib.request
        os.makedirs(os.path.dirname(model_yolu) or ".", exist_ok=True)
        gecici = model_yolu + ".indiriliyor"
        urllib.request.urlretrieve(POZ_MODEL_URL, gecici)
        os.replace(gecici, model_yolu)
    secenek = mpv.PoseLandmarkerOptions(base_options=BaseOptions(model_asset_path=model_yolu),
                                        running_mode=mpv.RunningMode.IMAGE, num_poses=kisi_sayisi)
    algilayici = mpv.PoseLandmarker.create_from_options(secenek)

    def poz(kare_yollari):
        sonuc = []
        for yol in kare_yollari:
            r = algilayici.detect(mp.Image.create_from_file(yol))
            sonuc.append([[(n.x, n.y, float(getattr(n, "visibility", 1.0) or 0.0)) for n in kisi]
                          for kisi in (r.pose_landmarks or [])])
        return sonuc

    return poz


def run_vision_qc(
    path: str,
    prompt: Optional[str] = None,
    thresholds: Optional[dict] = None,
    scorer=None,
    gerekli: Optional[list] = None,
    yasak: Optional[list] = None,
    ses_scorer=None,
    ses_gerekli: Optional[list] = None,
    ses_yasak: Optional[list] = None,
    poz=None,
    ses_bekleniyor: Optional[bool] = None,
) -> dict:
    """Gorsel QC (2. katman). SeedVR2/upscale gibi pahali adimlardan ONCE cagrilir.

    poz: poz_skorlayici() gibi bir poz cikarici; verilirse kadraj (kesik bas) ve anatomi kontrolu yapilir.

    gerekli/yasak: Kalite Anayasasi md. 1-2 icin kritik ve istenmeyen ogeler (check_alignment).

    Donus: {pass, reroll, errors, checks, elapsed_secs}. `reroll` True ise cagiran
    taraf farkli seed ile yeniden uretmeli (deneme sayisini cagiran sinirlar).
    """
    t0 = time.time()
    thr = {**DEFAULT_THRESHOLDS, **(thresholds or {})}
    integ = check_integrity(path)
    if not integ["pass"]:
        return {"pass": False, "reroll": True, "errors": [integ.get("error", "integrity_failed")],
                "checks": {"integrity": integ}, "elapsed_secs": round(time.time() - t0, 2)}
    poz_sonucu = _poz_kareleri(path, thr, poz) if poz is not None else (None, "poz_yok")  # iki kontrol paylaşır
    titreme = check_flicker(path, thr)
    checks = {
        "collapse":  check_collapse(titreme, thr),
        "flicker":   titreme,
        "sharpness": check_sharpness(path, thr),
        "alignment": check_alignment(path, prompt, thr, scorer, gerekli=gerekli, yasak=yasak),
        "audio_content": check_audio_content(path, thr, ses_scorer, gerekli=ses_gerekli, yasak=ses_yasak),
        "head_crop": check_head_crop(path, thr, poz_sonucu=poz_sonucu),
        "anatomy":   check_anatomy(path, thr, poz_sonucu=poz_sonucu),
    }
    errors = [r["error"] for r in checks.values() if not r.get("pass", True) and r.get("error")]
    ses = checks["audio_content"]
    uyarilar = [u for u in [ses_denetimi_uyarisi(
        ses, ses_bekleniyor=bool(ses_gerekli) if ses_bekleniyor is None else bool(ses_bekleniyor))] if u]
    return {"pass": not errors, "reroll": bool(errors), "errors": errors, "checks": checks,
            "ses_icerigi_denetlendi": bool(ses.get("denetlendi")), "uyarilar": uyarilar,
            "elapsed_secs": round(time.time() - t0, 2)}


# ---------------------------------------------------------------------------
# Protokol V3.1 — 0.5s Aralıklı Kare Vision QC + Veto Kuralı (ERR-FOX-04)
# ---------------------------------------------------------------------------

def _kare_listesi_al(video_path: str, aralik_sn: float = 0.5) -> list:
    """Video'dan 0.5s aralıklı kare timestamp listesi çıkar."""
    stdout, _, rc = _run([
        "ffprobe", "-v", "quiet", "-print_format", "json",
        "-show_streams", "-show_format", video_path
    ])
    if rc != 0:
        return []
    try:
        info = json.loads(stdout)
    except json.JSONDecodeError:
        return []
    video_stream = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
    if not video_stream:
        return []
    try:
        sure = float(video_stream.get("duration", 0))
    except (TypeError, ValueError):
        sure = 0.0
    if sure <= 0:
        try:
            sure = float(info.get("format", {}).get("duration", 0))
        except (TypeError, ValueError):
            sure = 0.0
    if sure <= 0:
        return []
    adim = int(sure / aralik_sn) + 1
    # tam sondaki zaman damgasında kare yoktur (5.0 sn videoda 5.0): okunamayan kare anomali sayılır
    return [round(i * aralik_sn, 2) for i in range(adim) if i * aralik_sn < sure - 0.02]


def _kare_qc_kontrol(video_path: str, timestamp_sn: float) -> dict:
    """Belirli bir timestamp'teki kareyi çıkar ve temel metrikleri hesapla.

    ffmpeg signalstats ile parlaklık/renk clipping anomalilerini yakalar.
    CPU'da çalışır, GPU gerektirmez.
    """
    import tempfile
    with tempfile.TemporaryDirectory(prefix="qc_kts_") as d:
        kare_yol = os.path.join(d, "kare.png")
        _, _, rc = _run([
            "ffmpeg", "-v", "error", "-y",
            "-ss", f"{timestamp_sn:.3f}", "-i", video_path,
            "-frames:v", "1", kare_yol
        ])
        if rc != 0 or not os.path.isfile(kare_yol):   # bozuk/eksik kare: geçirilmez
            return {"anomali": True, "sebep": "kare_cikarilamadi", "ts": timestamp_sn}

        # signalstats ile parlaklık metrikleri
        stdout, _, _ = _run([
            "ffprobe", "-v", "quiet", "-f", "lavfi",
            f"movie={kare_yol},signalstats",
            "-show_entries",
            "frame_tags=lavfi.signalstats.YMIN,lavfi.signalstats.YMAX,lavfi.signalstats.YAVG",
            "-of", "json"
        ])
        anomali = False
        metrikler: dict = {"ts": timestamp_sn}
        try:
            data = json.loads(stdout)
            tags = data.get("frames", [{}])[0].get("tags", {})
            ymin = float(tags.get("lavfi.signalstats.YMIN", 128))
            ymax = float(tags.get("lavfi.signalstats.YMAX", 128))
            yavg = float(tags.get("lavfi.signalstats.YAVG", 128))
            metrikler.update({"ymin": round(ymin, 1), "ymax": round(ymax, 1),
                              "yavg": round(yavg, 1)})
            # Tamamen siyah / beyaz kare. Video sınırlı aralıktadır (Y 16-235): siyah kare Y=16
            # verir; eski "ymax < 5" eşiği gerçek videoda hiç tetiklenmiyordu.
            if ymax < 24:
                anomali = True
                metrikler["sebep"] = "black_frame"
            elif ymin > 228:
                anomali = True
                metrikler["sebep"] = "white_frame"
        except (json.JSONDecodeError, IndexError, KeyError, ValueError, TypeError) as exc:
            anomali = True                                # ölçülemeyen kare geçirilmez
            metrikler["sebep"] = f"olcum_okunamadi: {type(exc).__name__}"

        return {"anomali": anomali, **metrikler}


def run_vision_qc_v2(video_path: str, suresi_sn: float = 0.0,
                     video_beklentiler: Optional[dict] = None,
                     thresholds: Optional[dict] = None) -> dict:
    """Protokol V3.1 uyumlu 0.5s aralıklı Vision QC.

    video_beklentiler: {'ikincil_fizik': bool, 'hareket_tipi': str, 'format': str}
    CPU'da çalışır; GPU gerektirmez. ML tarama için run_vision_qc() kullanın.

    Dönüş: {toplam_kare, anomali_kareler, kare_loglari, gecti}
    """
    t0 = time.time()
    timestamplar = _kare_listesi_al(video_path, aralik_sn=0.5)
    kare_loglari = []
    anomali_sayisi = 0

    for ts in timestamplar:
        kare_sonuc = _kare_qc_kontrol(video_path, ts)
        kare_loglari.append(kare_sonuc)
        if kare_sonuc.get("anomali"):
            anomali_sayisi += 1

    return {
        "toplam_kare": len(timestamplar),
        "anomali_kareler": anomali_sayisi,
        "kare_loglari": kare_loglari,
        "gecti": anomali_sayisi == 0,
        "elapsed_secs": round(time.time() - t0, 2),
    }


def veto_kuralı_uygula(qc_sonuclari: dict, audio_qc: dict,
                        vision_score: float = 0.0) -> dict:
    """Protokol V3.1 Veto Kuralı (Bölüm 3 Aşama 4).

    P0 veya P1 hata varsa görsel 9.5/10 olsa bile → OTOMATİK RED.

    qc_sonuclari anahtarları: yanlis_cozunurluk, yanlis_fps, anomali_sayisi, rife_yedek, kare_tekrari
    audio_qc anahtarları: audio_stream_count, audio_bekleniyor,
                          sessizlik_yuzdesi, ses_goruntuyu_asıyor_sn
    """
    p0_hatalar: list = []
    p1_hatalar: list = []

    # --- P0: Audio hard-fail ---
    stream_sayisi = audio_qc.get("audio_stream_count", 1)
    ses_bekleniyor = audio_qc.get("audio_bekleniyor", False)
    if stream_sayisi == 0 and ses_bekleniyor:
        p0_hatalar.append("AUDIO_STREAM_ZERO")
    if ses_bekleniyor and audio_qc.get("sessizlik_yuzdesi", 0) > 90:
        p0_hatalar.append("AUDIO_90PCT_SILENT")   # ses istenmeyen videonun sessiz izi meşrudur

    # --- P0: Video teknik ---
    if qc_sonuclari.get("yanlis_cozunurluk"):
        p0_hatalar.append("WRONG_RESOLUTION")
    if qc_sonuclari.get("yanlis_fps"):
        p0_hatalar.append("WRONG_FPS")
    # 60 fps kuralı (Mert): kare tekrarı gerçek 60 fps sayılmaz
    if qc_sonuclari.get("rife_yedek"):
        p0_hatalar.append("RIFE_FALLBACK")
    if qc_sonuclari.get("kare_tekrari"):
        p0_hatalar.append("FRAME_DUPLICATION_16FPS")

    # --- P1 ---
    if audio_qc.get("ses_goruntuyu_asıyor_sn", 0) > 0.35:
        p1_hatalar.append("AUDIO_VIDEO_DESYNC")
    if qc_sonuclari.get("anomali_sayisi", 0) > 2:
        p1_hatalar.append("VISION_ANOMALY")

    if p0_hatalar or p1_hatalar:
        return {
            "karar": "RED",
            "veto": True,
            "p0": p0_hatalar,
            "p1": p1_hatalar,
            "vizyon_skoru": vision_score,
            "aciklama": f"Veto uygulandı: P0={p0_hatalar}, P1={p1_hatalar}",
        }

    return {
        "karar": "ONAYLANDI",
        "veto": False,
        "p0": [],
        "p1": [],
        "vizyon_skoru": vision_score,
    }


def kritik_hata_var(vision: dict) -> bool:
    """Kırık dosya ya da çökmüş (siyah/beyaz) video mu? Turbo modda yalnız bunlar re-roll ettirir."""
    return any(str(e).startswith(KRITIK_HATA_ONEKLERI) for e in (vision.get("errors") or []))


def reroll_karari(vision: dict, deneme: int, max_deneme: int = MAX_RETRY, turbo: bool = False) -> bool:
    """Bu sonucla yeniden uretilsin mi? deneme: su ana kadar yapilan uretim sayisi (1'den).

    turbo=True: yalniz kritik hatada (kritik_hata_var) ve en cok TURBO_MAX_RETRY re-roll."""
    if turbo:
        return bool(vision.get("reroll")) and kritik_hata_var(vision) and deneme < 1 + TURBO_MAX_RETRY
    return bool(vision.get("reroll")) and deneme < max_deneme


if __name__ == "__main__":
    import sys
    if len(sys.argv) >= 3 and sys.argv[1] == "--vision":
        res = run_vision_qc(sys.argv[2], prompt=sys.argv[3] if len(sys.argv) > 3 else None)
        print(json.dumps(res, indent=2, ensure_ascii=False))
        sys.exit(0 if res["pass"] else 1)
    if len(sys.argv) < 2:
        print("Kullanim: qc_kapisi.py <dosya> [sure_sn] [cozunurluk]\n"
              "          qc_kapisi.py --vision <dosya> [prompt]")
        sys.exit(1)
    res = run_qc(
        sys.argv[1],
        requested_duration=float(sys.argv[2]) if len(sys.argv) > 2 else None,
        target_res=sys.argv[3] if len(sys.argv) > 3 else None,
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))
    sys.exit(0 if res["pass"] else 1)
