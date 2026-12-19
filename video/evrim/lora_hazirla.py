"""Karakter LoRA (ör. pit_v1) eğitimi için videolardan temiz PNG kare veri seti hazırlar."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys


def kareleri_cikar(video_yolu: str, cikti_dir: str, aralik_sn: float = 1.0, etiket: str = "pit_robot") -> int:
    """Videodan belirtilen aralıkla PNG kareler ve eşleşen .txt caption dosyaları üretir."""
    if not os.path.exists(video_yolu):
        raise FileNotFoundError(f"Video bulunamadı: {video_yolu}")
    os.makedirs(cikti_dir, exist_ok=True)
    desen = os.path.join(cikti_dir, f"{etiket}_%04d.png")
    fps_ifade = f"1/{aralik_sn:g}"
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", video_yolu, "-vf", f"fps={fps_ifade}", desen]
    subprocess.run(cmd, check=True)

    uretildi = 0
    for ad in sorted(os.listdir(cikti_dir)):
        if ad.endswith(".png") and ad.startswith(etiket):
            txt = os.path.join(cikti_dir, os.path.splitext(ad)[0] + ".txt")
            if not os.path.exists(txt):
                with open(txt, "w", encoding="utf-8") as f:
                    f.write(
                        f"{etiket}, cute round orange robot, smooth dome head, wide friendly glowing cyan eyes, "
                        "matching orange arms and legs, stylized 3D animated film\n"
                    )
            uretildi += 1
    return uretildi


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Karakter LoRA veri seti hazırlayıcı")
    ap.add_argument("--video", required=True, help="Kaynak .mp4 dosyası")
    ap.add_argument("--out", required=True, help="Çıktı klasörü")
    ap.add_argument("--aralik", type=float, default=1.5, help="Kaç saniyede bir kare alınsın")
    ap.add_argument("--etiket", default="pit_robot", help="LoRA tetikleme kelimesi")
    a = ap.parse_args(argv)
    n = kareleri_cikar(a.video, a.out, aralik_sn=a.aralik, etiket=a.etiket)
    print(f"[✓] {n} kare ve etiket dosyası hazır: {os.path.abspath(a.out)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
