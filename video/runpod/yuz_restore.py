#!/usr/bin/env python3
"""
Yüz restorasyon (CodeFormer) — video post-processing.

Video karelerindeki yapay zeka video artefaktlarını (bozuk yüz, donmuş ifade,
piksel dağılımı) CodeFormer ile düzeltir. Orijinal arka planı korur; yalnızca
tespit edilen yüzlere müdahale eder.

Kullanım:
  python yuz_restore.py --video input.mp4 --cikti output.mp4
  python yuz_restore.py --video input.mp4           # çıktı: input_yuz.mp4
  python yuz_restore.py --video input.mp4 --guc 0.5  # 0=max kalite, 1=max kimlik koruma
  python yuz_restore.py --video input.mp4 --guc 0.7 --bg   # arka plan da ESRGAN ile iyileştir

Gereksinim:
  bash /workspace/video/codeformer_kurulum.sh
  Kurulum ~800 MB, GPU isteğe bağlı (CPU'da çalışır ama yavaş).

Not: generate.py --yuz-restore ile pipeline'a dahil edilebilir.
"""

import argparse
import os
import subprocess
import sys
import tempfile


CODEFORMER_DIR = "/workspace/apps/CodeFormer"


def ffprobe_fps(video_path: str) -> str:
    """Videonun fps'ini string olarak döndürür; başarısız olursa '24'."""
    try:
        out = subprocess.check_output(
            [
                "ffprobe", "-v", "error",
                "-select_streams", "v:0",
                "-show_entries", "stream=r_frame_rate",
                "-of", "csv=p=0",
                video_path,
            ],
            text=True,
        ).strip()
        num, den = out.split("/")
        fps = round(int(num) / int(den), 3)
        return str(fps)
    except Exception:
        return "24"


def ffprobe_boyut(video_path: str):
    """(genişlik, yükseklik) döndürür; başarısız olursa None."""
    try:
        out = subprocess.check_output(
            [
                "ffprobe", "-v", "error",
                "-select_streams", "v:0",
                "-show_entries", "stream=width,height",
                "-of", "csv=p=0",
                video_path,
            ],
            text=True,
        ).strip()
        w, h = (int(x) for x in out.split(",")[:2])
        return w, h
    except Exception:
        return None


def olcek_filtresi(boyut) -> str:
    """CodeFormer kareleri kaynaktan farklı boyutta yazar (kısa kenar <512 ise
    büyütür); çıktıyı kaynak çözünürlüğe geri getirir. Boyut bilinmiyorsa en
    azından libx264/yuv420p için çift sayıya yuvarlar."""
    if boyut:
        w, h = boyut
        return f"scale={w - w % 2}:{h - h % 2}:flags=lanczos"
    return "scale=trunc(iw/2)*2:trunc(ih/2)*2:flags=lanczos"


def restore(video_path: str, output_path: str, fidelity_weight: float, bg: bool) -> None:
    if not os.path.exists(CODEFORMER_DIR):
        sys.exit(
            f"[!] CodeFormer bulunamadı: {CODEFORMER_DIR}\n"
            "    Kurmak için: bash /workspace/video/codeformer_kurulum.sh"
        )

    cf_py = os.path.join(CODEFORMER_DIR, "inference_codeformer.py")
    if not os.path.exists(cf_py):
        sys.exit(f"[!] inference_codeformer.py bulunamadı: {cf_py}")

    fps = ffprobe_fps(video_path)
    print(f"[i] Kaynak fps: {fps}")
    print(f"[i] Fidelity weight: {fidelity_weight}  (0=yüksek kalite, 1=kimlik koruma)")

    with tempfile.TemporaryDirectory(prefix="yuz_restore_") as tmp:
        frames_in = os.path.join(tmp, "frames_in")
        frames_out = os.path.join(tmp, "frames_out")
        os.makedirs(frames_in)

        # 1) Karelere ayır
        print("[+] Kareler çıkarılıyor...")
        # -vsync FFmpeg 7/8'de kaldirildi ("Unrecognized option 'vsync'").
        # Yerine -fps_mode koymuyoruz: o da FFmpeg 5 oncesinde yok ve bu
        # betik her surumde calismali. Kaynak Wan ciktisi sabit 16 fps (CFR)
        # oldugu icin bayraksiz cikarim da kare duplikasyonu/dusmesi yapmaz.
        subprocess.run(
            ["ffmpeg", "-i", video_path, f"{frames_in}/%06d.png"],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        n_frames = len(os.listdir(frames_in))
        print(f"[i] {n_frames} kare bulundu")

        # 2) CodeFormer ile yüz restorasyonu
        print("[+] CodeFormer çalışıyor...")
        cf_cmd = [
            sys.executable,
            cf_py,
            "-w", str(fidelity_weight),
            "--input_path", frames_in,
            "--output_path", frames_out,
            "--save_video_fps", fps,
            # CodeFormer varsayılanı -s 2: çıktı 2x büyür (832x480 → 1774x1024).
            # Restorasyon kaynak çözünürlükte kalmalı.
            "-s", "1",
        ]
        if bg:
            cf_cmd += ["--bg_upsampler", "realesrgan", "--face_upsample"]
        subprocess.run(cf_cmd, check=True, cwd=CODEFORMER_DIR)

        # CodeFormer çıktıları frames_out/final_results/ veya frames_out/ altına yazar
        for subdir in ["final_results", ""]:
            candidate = os.path.join(frames_out, subdir) if subdir else frames_out
            pngs = sorted(
                f for f in os.listdir(candidate) if f.lower().endswith(".png")
            ) if os.path.isdir(candidate) else []
            if pngs:
                result_dir = candidate
                break
        else:
            sys.exit("[!] CodeFormer çıktı kareleri bulunamadı.")

        print(f"[i] {len(pngs)} işlenmiş kare bulundu")

        # 3) Kareleri yeniden video'ya birleştir
        print("[+] Video oluşturuluyor...")
        ffmpeg_cmd = [
            "ffmpeg", "-y",
            "-framerate", fps,
            "-i", f"{result_dir}/%06d.png",
            "-i", video_path,
            "-map", "0:v",
            "-map", "1:a?",
            "-vf", olcek_filtresi(ffprobe_boyut(video_path)),
            "-c:v", "libx264",
            "-crf", "16",
            "-pix_fmt", "yuv420p",
            "-c:a", "copy",
            output_path,
        ]
        subprocess.run(ffmpeg_cmd, check=True, stdout=subprocess.DEVNULL)

    print(f"[✓] Tamamlandı: {output_path}")


def main():
    p = argparse.ArgumentParser(
        description="Wan video çıktısı için CodeFormer yüz restorasyon"
    )
    p.add_argument("--video", required=True, help="Giriş video dosyası")
    p.add_argument(
        "--cikti",
        default=None,
        help="Çıktı video yolu (varsayılan: giriş_yuz.mp4)",
    )
    p.add_argument(
        "--guc", "-w",
        type=float,
        default=0.5,
        dest="fidelity_weight",
        help="Fidelity weight: 0=yüksek kalite (kimlik değişebilir), "
             "1=kimlik koruma (daha az düzeltme). Varsayılan: 0.5",
    )
    p.add_argument(
        "--bg",
        action="store_true",
        help="Arka planı da Real-ESRGAN ile iyileştir (daha yavaş, +VRAM)",
    )
    args = p.parse_args()

    if args.cikti is None:
        base, ext = os.path.splitext(args.video)
        args.cikti = f"{base}_yuz{ext or '.mp4'}"

    restore(args.video, args.cikti, args.fidelity_weight, args.bg)


if __name__ == "__main__":
    main()
