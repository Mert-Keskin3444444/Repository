"""Son video kodlaması için kodlayıcı seçimi: GPU (h264_nvenc) varsa o, yoksa libx264.

4K/60 son kodlaması CPU'da (libx264, 4 çekirdek) dakikalar sürüyor; A40'ın NVENC birimi bunu CPU'dan
alır. NVENC'in varlığı ffmpeg derlemesine VE sürücüye bağlı olduğundan yalnızca "-encoders" listesine
bakmak yetmez: küçük bir deneme kodlaması yapılır, başarısızsa libx264'e düşülür (davranış eskisiyle aynı).
Sonuç süreç başına bir kez hesaplanır. Kapatmak için: STUDYO_NVENC=0.

PATH'teki ffmpeg NVENC yapamıyorsa (pod'da /usr/local/bin/ffmpeg -> imageio statik ffmpeg 9 bağı NVENC API
13.1 / sürücü >= 610 ister; A40 pod sürücüsü 595'te açılmaz ve 4K60 son kodlaması CPU'ya düşer), NVENC
yapabilen başka bir ffmpeg aranır: STUDYO_FFMPEG_ADAY (':' ile ayrık yollar), varsayılan /usr/bin/ffmpeg
(sunucu_baslat.sh'nin apt ile kurduğu sistem ffmpeg'i). Yalnızca son kodlama bu ikili ile yapılır.
"""
import functools
import os
import shutil
import subprocess

_KAPALI = {"0", "false", "hayir", "hayır", "kapali", "kapalı", "off", "no"}


_VARSAYILAN_ADAYLAR = "/usr/bin/ffmpeg"


def _nvenc_argumanlari(crf) -> list:
    return ["-c:v", "h264_nvenc", "-preset", "p5", "-tune", "hq", "-rc", "vbr", "-cq", str(crf),
            "-b:v", "0", "-spatial-aq", "1", "-temporal-aq", "1", "-profile:v", "high"]


def _nvenc_dene(ffmpeg: str) -> bool:
    # Gerçekte kullanılacak argümanların tamamıyla denenir: eski bir ffmpeg bir seçeneği tanımazsa
    # son kodlamada değil burada düşer (libx264'e dönülür).
    try:
        r = subprocess.run(
            [ffmpeg, "-hide_banner", "-loglevel", "error", "-f", "lavfi",
             "-i", "color=c=black:s=256x256:r=30:d=0.2", *_nvenc_argumanlari(20),
             "-pix_fmt", "yuv420p", "-f", "null", "-"],
            capture_output=True, timeout=30)
        return r.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


@functools.lru_cache(maxsize=None)
def _nvenc_onbellek(ffmpeg: str) -> bool:
    return _nvenc_dene(ffmpeg)


def _kapali() -> bool:
    return os.environ.get("STUDYO_NVENC", "1").strip().lower() in _KAPALI


def nvenc_var(ffmpeg: str = "ffmpeg") -> bool:
    """h264_nvenc gerçekten kodlayabiliyor mu (ortamla kapatılmadıysa)."""
    if _kapali():
        return False
    return _nvenc_onbellek(ffmpeg)


def _gercek_yol(ffmpeg: str):
    yol = shutil.which(ffmpeg)
    return os.path.realpath(yol) if yol else None


def kodlama_ffmpeg() -> str:
    """Son kodlamayı yapacak ffmpeg ikilisi.

    PATH'teki ffmpeg NVENC yapabiliyorsa (ya da NVENC kapalıysa) "ffmpeg"; değilse NVENC yapabilen ilk aday
    (STUDYO_FFMPEG_ADAY, varsayılan /usr/bin/ffmpeg); hiçbiri yapamıyorsa "ffmpeg" (libx264, eski davranış).
    """
    if _kapali() or _nvenc_onbellek("ffmpeg"):
        return "ffmpeg"
    yol_path = _gercek_yol("ffmpeg")
    for aday in os.environ.get("STUDYO_FFMPEG_ADAY", _VARSAYILAN_ADAYLAR).split(":"):
        aday = aday.strip()
        if not aday or not (os.path.isfile(aday) and os.access(aday, os.X_OK)):
            continue
        if yol_path and os.path.realpath(aday) == yol_path:
            continue  # PATH'teki ile aynı ikili: zaten denendi
        if _nvenc_onbellek(aday):
            return aday
    _uyar_bir_kez("[!] NVENC yok (PATH'teki ffmpeg ve adaylar h264_nvenc kodlayamadı), son kodlama libx264 "
                  "(CPU) ile yapılıyor; 4K60'ta dakikalar sürer.")
    return "ffmpeg"


@functools.lru_cache(maxsize=None)
def _uyar_bir_kez(mesaj: str) -> None:
    print(mesaj, flush=True)


def video_kodlayici(crf, preset: str = "medium", ffmpeg=None) -> list:
    """Sabit kalite video kodlama argümanları (-pix_fmt hariç).

    NVENC: -cq, x264 -crf ile aynı değer (sabit kalite, -b:v 0 ile bit hızı tavanı yok), p5 + hq ayar,
    uzamsal/zamansal AQ açık. Yoksa: libx264 -preset preset -crf crf (eski davranış).
    ffmpeg verilmezse kodlama_ffmpeg() seçimi kullanılır; komut da aynı ikiliyle kurulmalıdır.

    crf <= 0 kayıpsız ara dosya demektir (hd60 büyütme öncesi RIFE: "--crf 0"): h264_nvenc'te -cq 0
    "otomatik kalite" anlamına gelir, kayıpsız DEĞİL (sürücü varsayılan bit hızıyla kayıplı kodlar ve
    kusur sonraki ESRGAN büyütmesinde büyür). Bu yüzden NVENC olsa da libx264 -qp 0 (gerçek kayıpsız).
    """
    if float(crf) <= 0:
        return ["-c:v", "libx264", "-preset", preset, "-qp", "0"]
    if nvenc_var(kodlama_ffmpeg() if ffmpeg is None else ffmpeg):
        return _nvenc_argumanlari(crf)
    return ["-c:v", "libx264", "-preset", preset, "-crf", str(crf)]
