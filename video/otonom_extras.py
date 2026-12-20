"""Mert Engine — Opsiyonel buyume, altyazi, filigran ve YouTube eklentileri.

Tamami guvenli fallback'lidir: eksik kutuphane, font veya OAuth scope varsa
ana video uretim ve yukleme hattini ASLA durdurmaz.
"""
from __future__ import annotations

import json
import os
import subprocess
import urllib.request
from pathlib import Path


def _format_srt_ts(sec: float) -> str:
    ms = int(round((sec - int(sec)) * 1000))
    total = int(sec)
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def burn_turkish_subtitles(video_path: str) -> tuple[bool, str, str]:
    """faster_whisper veya whisper kuruluysa Turkce SRT uretip videoya yakar."""
    if not os.path.isfile(video_path):
        return False, video_path, "video yok"
    p = Path(video_path)
    srt_path = str(p.with_suffix(".srt"))
    out_mp4 = str(p.with_name(f"{p.stem}_sub.mp4"))

    segments_data: list[tuple[float, float, str]] = []
    try:
        from faster_whisper import WhisperModel  # type: ignore

        model = WhisperModel("small", device="cpu", compute_type="int8")
        segs, _ = model.transcribe(video_path, language="tr")
        for seg in segs:
            txt = (seg.text or "").strip()
            if txt:
                segments_data.append((float(seg.start), float(seg.end), txt))
    except Exception:
        try:
            import whisper  # type: ignore

            model = whisper.load_model("small")
            res = model.transcribe(video_path, language="tr")
            for seg in res.get("segments", []):
                txt = (seg.get("text") or "").strip()
                if txt:
                    segments_data.append((float(seg["start"]), float(seg["end"]), txt))
        except Exception:
            return False, video_path, "whisper kurulu degil"

    if not segments_data:
        return False, video_path, "altyazi bos"

    with open(srt_path, "w", encoding="utf-8") as f:
        for i, (st, en, txt) in enumerate(segments_data, 1):
            f.write(f"{i}\n{_format_srt_ts(st)} --> {_format_srt_ts(en)}\n{txt}\n\n")

    srt_esc = srt_path.replace("\\", "/").replace(":", "\\:")
    vf = f"subtitles='{srt_esc}':force_style='FontSize=20,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2,Alignment=2,MarginV=60'"
    proc = subprocess.run(
        ["ffmpeg", "-y", "-i", video_path, "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "copy", out_mp4],
        capture_output=True,
        text=True,
        timeout=300,
    )
    if proc.returncode == 0 and os.path.isfile(out_mp4):
        return True, out_mp4, f"sub OK ({len(segments_data)} satir)"
    return False, video_path, "sub ffmpeg hata"


def apply_watermark(video_path: str, text: str = "SessizKazanc") -> tuple[bool, str, str]:
    """Videoya hafif saydam marka filigrani ekler; basarisiz olursa orijinali dondurur."""
    if not os.path.isfile(video_path):
        return False, video_path, "video yok"
    p = Path(video_path)
    out_mp4 = str(p.with_name(f"{p.stem}_wm.mp4"))
    safe = " ".join((text or "").split())[:24].replace("\\", "").replace("'", "").replace(":", "")
    if not safe:
        return False, video_path, "filigran bos"
    vf = f"drawtext=text='{safe}':fontcolor=white@0.45:fontsize=26:x=w-tw-28:y=h-th-28"
    proc = subprocess.run(
        ["ffmpeg", "-y", "-i", video_path, "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "copy", out_mp4],
        capture_output=True,
        text=True,
        timeout=300,
    )
    if proc.returncode == 0 and os.path.isfile(out_mp4):
        return True, out_mp4, f"wm OK ({safe})"
    return False, video_path, "wm atlandi"


def pick_best_title(raw_title: str) -> str:
    """Basligi sade, kisa ve yuksek tiklanabilir (A/B kural bazli) hale getirir."""
    clean = " ".join((raw_title or "").split()).strip()
    if len(clean) > 78:
        clean = clean[:75].rstrip() + "..."
    return clean or "Mert Engine AI Video"


def add_to_playlist(video_id: str, access_token: str, playlist_id: str = "") -> bool:
    """MERT_YT_PLAYLIST_ID verilmişse videoyu otomatik oynatma listesine ekler."""
    pid = (playlist_id or os.environ.get("MERT_YT_PLAYLIST_ID", "")).strip()
    if not (pid and video_id and access_token):
        return False
    try:
        payload = json.dumps({
            "snippet": {
                "playlistId": pid,
                "resourceId": {"kind": "youtube#video", "videoId": video_id},
            }
        }).encode("utf-8")
        req = urllib.request.Request(
            "https://www.googleapis.com/youtube/v3/playlistItems?part=snippet",
            data=payload,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20):
            return True
    except Exception:
        return False


def fetch_video_stats(video_id: str, access_token: str) -> dict | None:
    """YouTube Data API v3'ten izlenme/begeni/yorum sayilarini dondurur."""
    if not (video_id and access_token):
        return None
    try:
        req = urllib.request.Request(
            f"https://www.googleapis.com/youtube/v3/videos?part=statistics&id={video_id}",
            headers={"Authorization": f"Bearer {access_token}"},
        )
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        items = data.get("items") or []
        if not items:
            return None
        return items[0].get("statistics") or {}
    except Exception:
        return None
