"""Son video kodlaması için kodlayıcı seçimi: GPU (h264_nvenc) varsa o, yoksa libx264.

4K/60 son kodlaması CPU'da (libx264, 4 çekirdek) dakikalar sürüyor; A40'ın NVENC birimi bunu CPU'dan
alır. NVENC'in varlığı ffmpeg derlemesine VE sürücüye bağlı olduğundan yalnızca "-encoders" listesine
bakmak yetmez: küçük bir deneme kodlaması yapılır, başarısızsa libx264'e düşülür (davranış eskisiyle aynı).
Sonuç süreç başına bir kez hesaplanır. Kapatmak için: STUDYO_NVENC=0.
"""
import functools
import os
import subprocess

_KAPALI = {"0", "false", "hayir", "hayır", "kapali", "kapalı", "off", "no"}


def _nvenc_dene(ffmpeg: str) -> bool:
    try:
        r = subprocess.run(
            [ffmpeg, "-hide_banner", "-loglevel", "error", "-f", "lavfi",
             "-i", "color=c=black:s=256x256:r=30:d=0.2", "-c:v", "h264_nvenc", "-f", "null", "-"],
            capture_output=True, timeout=30)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


@functools.lru_cache(maxsize=None)
def _nvenc_onbellek(ffmpeg: str) -> bool:
    return _nvenc_dene(ffmpeg)


def nvenc_var(ffmpeg: str = "ffmpeg") -> bool:
    """h264_nvenc gerçekten kodlayabiliyor mu (ortamla kapatılmadıysa)."""
    if os.environ.get("STUDYO_NVENC", "1").strip().lower() in _KAPALI:
        return False
    return _nvenc_onbellek(ffmpeg)


def video_kodlayici(crf, preset: str = "medium", ffmpeg: str = "ffmpeg") -> list:
    """Sabit kalite video kodlama argümanları (-pix_fmt hariç).

    NVENC: -cq, x264 -crf ile aynı değer (sabit kalite, -b:v 0 ile bit hızı tavanı yok), p5 + hq ayar,
    uzamsal/zamansal AQ açık. Yoksa: libx264 -preset preset -crf crf (eski davranış).
    """
    if nvenc_var(ffmpeg):
        return ["-c:v", "h264_nvenc", "-preset", "p5", "-tune", "hq", "-rc", "vbr", "-cq", str(crf),
                "-b:v", "0", "-spatial-aq", "1", "-temporal-aq", "1", "-profile:v", "high"]
    return ["-c:v", "libx264", "-preset", preset, "-crf", str(crf)]
