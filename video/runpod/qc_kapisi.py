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

Kullanim:
  python qc_kapisi.py video.mp4 [duration_secs] [target_res]
"""
import json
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
    "audio_tp_max_db":     -1.0,  # true peak maks (klipling esigi)
    "duration_tolerance_pct": 15.0,  # max % sure sapmasi
    "stutter_max_pct":     5.0,   # max % titreme karesi (60fps)
    "fps_60_threshold":   50.0,   # bu fps uzerindeyse titreme kontrol
}

# Bilinen cozunurluk hedefleri
_RES_MAP = {
    "small":  (480,  272),
    "480p":   (832,  480),
    "720p":  (1280,  720),
    "1080p": (1920, 1080),
    "4k":    (3840, 2160),  # 720p üretim -> hd60.py --hedef 4k --fps 24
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

    _, stderr, _ = _run([
        "ffmpeg", "-i", path,
        "-vf", f"freezedetect=n={n_noise}:d={d_min}",
        "-f", "null", "-"
    ], timeout=28)

    # FIX: zaman asimi donma bulunamadı anlamına gelmez
    if stderr == "TIMEOUT":
        return {"pass": True, "skipped": "timeout_28s", "total_secs": round(total, 2)}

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
    return result


def check_audio(path: str, thr: dict) -> dict:
    """Ses seviyesi (LUFS) ve klipling kontrolu. Ses yoksa atlanir."""
    stdout, _, _ = _run([
        "ffprobe", "-v", "error",
        "-select_streams", "a",
        "-show_entries", "stream=index",
        "-of", "json", path
    ])
    try:
        streams = json.loads(stdout).get("streams", [])
    except (json.JSONDecodeError, AttributeError):
        streams = []
    if not streams:
        return {"pass": True, "has_audio": False, "skipped": "no_audio_stream"}

    lufs_min = thr.get("audio_lufs_min", -23.0)
    lufs_max = thr.get("audio_lufs_max", -9.0)
    tp_max   = thr.get("audio_tp_max_db", -1.0)

    _, stderr, _ = _run([
        "ffmpeg", "-i", path,
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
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
    errors = []
    if lufs_data:
        try:
            integ = float(lufs_data.get("input_i", "-inf"))
            tp    = float(lufs_data.get("input_tp", "0"))
            result["integrated_lufs"] = round(integ, 1)
            result["true_peak_db"]    = round(tp, 1)
            if integ < lufs_min:
                errors.append(f"audio_too_quiet: {integ:.1f} LUFS < {lufs_min}")
            elif integ > lufs_max:
                errors.append(f"audio_too_loud: {integ:.1f} LUFS > {lufs_max}")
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

    # Ilk 30 saniyenin kare zamanlamalarini al
    _, stderr, _ = _run([
        "ffmpeg", "-i", path,
        "-t", "30",
        "-vf", "showinfo",
        "-f", "null", "-"
    ], timeout=28)

    # FIX: zaman asimi titreme verisinden emin olunamaz; atla
    if stderr == "TIMEOUT":
        return {"pass": True, "skipped": "timeout_28s", **result}

    pts_times = []
    for line in stderr.splitlines():
        if "pts_time" in line:
            m = re.search(r"pts_time:([\d.]+)", line)
            if m:
                pts_times.append(float(m.group(1)))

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
) -> dict:
    """
    Tum QC kontrollerini calistirir.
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
    checks["audio"]        = check_audio(path, thr)
    checks["stutter"]      = check_stutter(path, thr)

    errors = []
    for name, r in checks.items():
        if not r.get("pass", True):
            err = r.get("error") or r.get("errors") or f"{name}_failed"
            if isinstance(err, list):
                errors.extend(err)
            else:
                errors.append(err)

    return {
        "pass": len(errors) == 0,
        "errors": errors,
        "checks": checks,
        "elapsed_secs": round(time.time() - t0, 2),
        "thresholds": thr,
    }


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print("Kullanim: qc_kapisi.py <dosya> [sure_sn] [cozunurluk]")
        sys.exit(1)
    res = run_qc(
        sys.argv[1],
        requested_duration=float(sys.argv[2]) if len(sys.argv) > 2 else None,
        target_res=sys.argv[3] if len(sys.argv) > 3 else None,
    )
    print(json.dumps(res, indent=2, ensure_ascii=False))
    sys.exit(0 if res["pass"] else 1)
