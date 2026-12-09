#!/usr/bin/env python3
"""
LoRA eğitim verisi hazırlık scripti — Wan 2.1/2.2 musubi-tuner formatı

Kullanım:
  python lora_veri_hazirla.py --kaynak /path/to/videos_or_images --cikti /workspace/lora_veri --altyazi "bir tilki koşuyor"

Desteklenen girişler:
  - Video dosyaları (.mp4, .webm, .mov)
  - Görüntü klasörü (.jpg, .png, .webp)
  - Karışık (video + görüntü)

Çıktı yapısı (musubi-tuner formatı):
  /workspace/lora_veri/
    videos/           <- 2-5 sn klipler
      klip_001.mp4
      klip_001.txt    <- altyazı
    dataset.toml      <- eğitim konfigürasyonu
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

VIDEO_EXT = {".mp4", ".webm", ".mov", ".avi", ".mkv"}
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

CLIP_DURATION = 3.0   # saniye — musubi-tuner için ideal
CLIP_FPS      = 16    # Wan 2.1 varsayılan çıkarım FPS'i
CLIP_W        = 832
CLIP_H        = 480


def ffmpeg_duration(path: str) -> float:
    """Video süresi (sn). webm/mkv akışlarında 'duration' alanı olmaz;
    o durumda kapsayıcının (format) süresine düşülür."""
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-print_format", "json",
         "-show_streams", "-show_format", path],
        stderr=subprocess.DEVNULL
    )
    info = json.loads(out)
    for s in info.get("streams", []):
        if s.get("codec_type") == "video":
            try:
                return float(s["duration"])
            except (KeyError, ValueError):
                break
    try:
        return float(info.get("format", {}).get("duration", 0))
    except ValueError:
        return 0.0


def extract_clips(src: Path, out_dir: Path, caption: str, idx_start: int) -> int:
    """Video dosyasından 2-5 sn'lik örtüşmeyen klipler çıkar."""
    duration = ffmpeg_duration(str(src))
    if duration < 1.0:
        return idx_start

    n = max(1, int(duration // CLIP_DURATION))
    written = 0
    for i in range(n):
        t_start = i * CLIP_DURATION
        out_name = f"klip_{idx_start + written:04d}"
        out_vid  = out_dir / f"{out_name}.mp4"
        out_txt  = out_dir / f"{out_name}.txt"

        cmd = [
            "ffmpeg", "-y", "-ss", str(t_start),
            "-i", str(src),
            "-t", str(CLIP_DURATION),
            "-vf", f"scale={CLIP_W}:{CLIP_H}:force_original_aspect_ratio=decrease,"
                   f"pad={CLIP_W}:{CLIP_H}:(ow-iw)/2:(oh-ih)/2,fps={CLIP_FPS}",
            "-c:v", "libx264", "-crf", "18", "-an",
            str(out_vid)
        ]
        result = subprocess.run(cmd, capture_output=True)
        if result.returncode == 0 and out_vid.stat().st_size > 1000:
            out_txt.write_text(caption, encoding="utf-8")
            written += 1

    return idx_start + written


def image_to_clip(src: Path, out_dir: Path, caption: str, idx: int) -> int:
    """Tek bir görüntüden sabit CLIP_DURATION süreli klip üret."""
    out_name = f"klip_{idx:04d}"
    out_vid  = out_dir / f"{out_name}.mp4"
    out_txt  = out_dir / f"{out_name}.txt"

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-i", str(src),
        "-vf", f"scale={CLIP_W}:{CLIP_H}:force_original_aspect_ratio=decrease,"
               f"pad={CLIP_W}:{CLIP_H}:(ow-iw)/2:(oh-ih)/2,fps={CLIP_FPS}",
        "-c:v", "libx264", "-crf", "18",
        "-t", str(CLIP_DURATION), "-an",
        str(out_vid)
    ]
    result = subprocess.run(cmd, capture_output=True)
    if result.returncode == 0 and out_vid.stat().st_size > 1000:
        out_txt.write_text(caption, encoding="utf-8")
        return idx + 1
    return idx


def write_dataset_toml(out_dir: Path, videos_dir: Path, n_repeats: int) -> Path:
    toml_path = out_dir / "dataset.toml"
    toml_path.write_text(
        f"""[general]
resolution = [{CLIP_W}, {CLIP_H}]
caption_extension = ".txt"
batch_size = 1
enable_bucket = true

[[datasets]]
video_directory = "{videos_dir}"
caption_extension = ".txt"
num_repeats = {n_repeats}
target_frames = [{int(CLIP_DURATION * CLIP_FPS)}]
frame_extraction = "head"
""",
        encoding="utf-8"
    )
    return toml_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kaynak", required=True, help="Kaynak dizin (video/görüntü)")
    ap.add_argument("--cikti",  required=True, help="Çıktı dizini")
    ap.add_argument("--altyazi", default=None,
                    help="Tüm klipler için altyazı. Belirtilmezse dosya adı kullanılır.")
    ap.add_argument("--tekrar", type=int, default=20,
                    help="musubi-tuner num_repeats (varsayılan 20)")
    ap.add_argument("--min-klip", type=int, default=10,
                    help="Yetersiz klip uyarı eşiği (varsayılan 10)")
    args = ap.parse_args()

    src_dir  = Path(args.kaynak)
    out_dir  = Path(args.cikti)
    vid_dir  = out_dir / "videos"
    vid_dir.mkdir(parents=True, exist_ok=True)

    if not src_dir.exists():
        print(f"[HATA] Kaynak dizin bulunamadı: {src_dir}", file=sys.stderr)
        sys.exit(1)

    files = sorted(src_dir.iterdir())
    idx = 0

    for f in files:
        caption = args.altyazi or f.stem.replace("_", " ")
        if f.suffix.lower() in VIDEO_EXT:
            onceki = idx
            idx = extract_clips(f, vid_dir, caption, idx)
            print(f"  [video] {f.name} → {idx - onceki} klip")
            if idx == onceki:
                print(f"  [UYARI] {f.name}: klip çıkarılamadı (süre okunamadı veya ffmpeg hatası)")
        elif f.suffix.lower() in IMAGE_EXT:
            idx = image_to_clip(f, vid_dir, caption, idx)
            print(f"  [görüntü] {f.name} → klip_{idx-1:04d}")

    if idx == 0:
        print("[HATA] Hiç klip üretilemedi. Kaynak dizini kontrol et.", file=sys.stderr)
        sys.exit(1)

    toml = write_dataset_toml(out_dir, vid_dir, args.tekrar)
    print(f"\n[OK] {idx} klip hazırlandı → {vid_dir}")
    print(f"[OK] Dataset konfigürasyonu → {toml}")

    if idx < args.min_klip:
        print(f"[UYARI] Yalnızca {idx} klip var (tavsiye ≥{args.min_klip}). "
              "Daha fazla kaynak eklemek kaliteyi artırır.")


if __name__ == "__main__":
    main()
