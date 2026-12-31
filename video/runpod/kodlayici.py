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

# FAZ J Madde 4: libx264 preset adını (hd60 SON_PRESET: 1080p="slow", 4k="medium") NVENC p1-p7'ye
# çevirir. Eskiden NVENC yolu preset'i YOK SAYIP HER ZAMAN "p5" kullanıyordu — 1080p'nin "slow" (yüksek
# kalite/daha iyi hareket kestirimi) niyeti NVENC'te sessizce buharlaşıyordu (genel bulanıklık + hızlı el
# hareketinde morphing şikâyetinin bir parçası: hareket kestirimi zayıf kalınca motion-compensated tahmin
# kötüleşip karmaşık/hızlı hareketi bulanıklaştırıyor). p1 en hızlı/düşük kalite, p7 en yavaş/en iyi hareket
# kestirimi; A40'ta p5->p7 fark GERÇEK ZAMAN olarak saniyeler mertebesinde (ölçüm: pod testinde).
_NVENC_PRESET_ESLEME = {
    "ultrafast": "p1", "superfast": "p1", "veryfast": "p2", "faster": "p3",
    "fast": "p4", "medium": "p5", "slow": "p6", "slower": "p7", "veryslow": "p7",
}


def _nvenc_preset(x264_preset: str) -> str:
    """x264 preset adını NVENC p1-p7'ye çevirir; tanınmayan/zaten pN olan değer olduğu gibi geçer."""
    return _NVENC_PRESET_ESLEME.get((x264_preset or "medium").strip().lower(), x264_preset or "p5")


def _nvenc_argumanlari(crf, preset: str = "medium") -> list:
    return ["-c:v", "h264_nvenc", "-preset", _nvenc_preset(preset), "-tune", "hq", "-rc", "vbr",
            "-cq", str(crf), "-b:v", "0", "-spatial-aq", "1", "-temporal-aq", "1", "-profile:v", "high"]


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

    NVENC: -cq, x264 -crf ile aynı değer (sabit kalite, -b:v 0 ile bit hızı tavanı yok), preset
    _nvenc_preset ile p1-p7'ye çevrilir (bkz. _NVENC_PRESET_ESLEME — FAZ J Madde 4: eskiden NVENC
    her zaman "p5" kullanıp çağıranın preset niyetini yok sayıyordu), + hq ayar, uzamsal/zamansal AQ
    açık. Yoksa: libx264 -preset preset -crf crf (eski davranış).
    ffmpeg verilmezse kodlama_ffmpeg() seçimi kullanılır; komut da aynı ikiliyle kurulmalıdır.

    crf <= 0 kayıpsız ara dosya demektir (hd60 büyütme öncesi RIFE: "--crf 0"): h264_nvenc'te -cq 0
    "otomatik kalite" anlamına gelir, kayıpsız DEĞİL (sürücü varsayılan bit hızıyla kayıplı kodlar ve
    kusur sonraki ESRGAN büyütmesinde büyür). Bu yüzden NVENC olsa da libx264 -qp 0 (gerçek kayıpsız).
    """
    if float(crf) <= 0:
        return ["-c:v", "libx264", "-preset", preset, "-qp", "0"]
    if nvenc_var(kodlama_ffmpeg() if ffmpeg is None else ffmpeg):
        return _nvenc_argumanlari(crf, preset)
    return ["-c:v", "libx264", "-preset", preset, "-crf", str(crf)]


def ara_kodlayici(crf, preset: str = "slow") -> tuple[str, str]:
    """Bir kez daha kodlanacak 1080p/720p ara dosyanın (crf, preset)'i. H100'de NVENC yoktur, x264 slow işlemciyi doldurup büyütmeyi
    bekletiyordu. Dosyanın boyu önemsiz: ultrafast crf 4, slow crf 8'den kaynağa daha yakın (300 kare 1080p60, 4 çekirdek: 4,4 / 70 sn,
    PSNR 52,7 / 46,3 dB; ikisinden kodlanan son video aynı, 38,22 dB. 31 Aralık 2026). NVENC varsa istenen ayar kalır."""
    return (str(crf), preset) if nvenc_var(kodlama_ffmpeg()) else ("4", "ultrafast")


def is_parcasi(en_cok: int, az: int = 4) -> int:
    """Aynı anda koşacak iş sayısı: podun gerçek işlemci payı (daemon OMP_NUM_THREADS ile verir), en çok en_cok; bilinmiyorsa az.
    os.cpu_count() podda makinenin bütün çekirdeklerini gösterir."""
    try:
        return max(1, min(en_cok, int(os.environ["OMP_NUM_THREADS"])))
    except (KeyError, ValueError):
        return min(az, os.cpu_count() or 1)


# --- renk matrisi ---------------------------------------------------------------
# ffmpeg ham RGB kareyi varsayılan olarak BT.601 ile YUV'a çevirir ve etiket koymaz. Otonom hattın videoları BT.709
# etiketlidir: 60 fps adımı 601 yazıp son kodlama 709 deyince bütün renkler kayıyordu (kırmızı 200,40,40 -> 211,53,35;
# ten turuncuya, yeşil sarıya). Ham RGB yazan her son kodlama bu yüzden matrisi açıkça verir.
BT709_ETIKET = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]
_ETIKET_SUZGECI = "setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709"


def bt709_etiketli(yol) -> bool:
    try:
        r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_space",
                            "-of", "default=nw=1:nk=1", str(yol)], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return False
    return r.stdout.strip() == "bt709"


def renk_matrisi(kaynak):
    """cv2 ile okunan kaynağın RGB kareleri hangi matrisle geri yazılmalı; kaynak BT.709 etiketli değilse None.

    OpenCV 4.13'ten beri etikete bakar ve doğru RGB verir. Daha eskisi her videoyu 601 sanır: o kareler 601 ile
    yazılırsa kaynağın YUV değerleri, yani doğru 709 görüntüsü geri gelir."""
    if not bt709_etiketli(kaynak):
        return None
    import cv2
    surum = tuple(int(x) for x in cv2.__version__.split(".")[:2])
    return "bt709" if surum >= (4, 13) else "bt601"


def bt709_suzgeci(matris: str = "bt709", yuv: bool = False) -> str:
    """Zincirin sonuna eklenir: kareyi `matris` ile yuv420p yapar ve BT.709 etiketler (accurate_rnd: bgr24 kareler yarım
    seviye karartılmasın). yuv: kare zaten o matrisle YUV gelmiştir, yalnız etiketlenir."""
    if yuv:
        return _ETIKET_SUZGECI
    return f"scale=flags=bicubic+accurate_rnd:out_color_matrix={matris}:out_range=tv,format=yuv420p,{_ETIKET_SUZGECI}"
