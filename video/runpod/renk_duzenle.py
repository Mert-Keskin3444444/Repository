#!/usr/bin/env python3
"""
Seedance-benzeri sinematik renk düzeltmesi (S-eğrisi kontrast, tokluk, keskinlik).

  python renk_duzenle.py --video input.mp4                 # -> input_renk.mp4
  python renk_duzenle.py --video input.mp4 --out out.mp4   # özel çıktı yolu
  python renk_duzenle.py --video input.mp4 --güç hafif     # hafif düzeltme

Neden:
  Wan2.1/2.2 ham çıktısı renk doygunluğu ve kontrast açısından Seedance'a göre
  soluk kalır. Bu betik ffmpeg filtreleriyle sinematik bir görünüm ekler:
    1. Kontrast S-eğrisi   — siyah/beyaz uçları koruyarak orta tonları güçlendirir
    2. Tokluk artırma      — canlı, doygun renkler (Seedance'ın ayırt edici özelliği)
    3. Keskinleştirme      — unsharp mask, doku ve kenar netliği
    4. Hafif sıcaklık      — altın saat tonu (isteğe bağlı)
    5. 35mm film greni     — --gren N (0 = kapalı, varsayılan). Yalnız parlaklıkta, her karede
                             değişen (zamansal) ince gren; renk kanallarına gürültü eklemez.
"""
import argparse
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kodlayici  # noqa: E402


# ---------------------------------------------------------------------------
# Güç profilleri
# ---------------------------------------------------------------------------

PROFILLER = {
    "hafif": {
        "kontrast":    1.05,
        "tokluk":      1.12,
        "keskinlik":   0.3,
        "sicaklik":    0.0,
        "egri":        "0/0 0.25/0.26 0.5/0.52 0.75/0.77 1/1",
    },
    # orta (1080p/4K varsayılanı) kalibrasyonu (7 Ara): tokluk 1.22 eğrinin kattığı doygunlukla birleşip
    # gerçek aksiyon karesinde kırmızıyı %6.8 kırpıyordu. Doygunluğu yalnız eğri katar (eq saturation>1
    # ayrıca en koyu tonları siyaha itiyordu).
    "orta": {
        "kontrast":    1.10,
        "tokluk":      1.00,
        "keskinlik":   0.6,
        "sicaklik":    0.02,
        "egri":        "0/0 0.25/0.27 0.5/0.53 0.75/0.78 1/1",
    },
    "güçlü": {
        "kontrast":    1.15,
        "tokluk":      1.35,
        "keskinlik":   0.9,
        "sicaklik":    0.04,
        "egri":        "0/0 0.25/0.28 0.5/0.55 0.75/0.80 1/1",
    },
    # Seedance'ın karakteristik teal-orange renk gradyanı (soğuk gölge + sıcak ön plan).
    # Kalibrasyon (7 Ara): S-eğrisi RGB kanallarını ayrı gerdiği için zaten doygunluk katıyor; eski
    # tokluk 1.28 + vurgularda rh=0.05 cildi ve CFG 5 sinema çıktısını kırmızı-turuncuya yakıyordu
    # (turuncu yüzeyde R 255'e kırpılıyor, koyu ten doygunluğu 0.57->0.78). Tokluk eğriyi dengeler,
    # teal-orange hafifletildi; sınırlar tests/test_renk_seedance_kalibrasyon.py.
    "seedance": {
        "kontrast":    1.12,
        "tokluk":      0.95,
        "keskinlik":   0.7,
        "sicaklik":    0.0,
        "egri":        "0/0 0.25/0.27 0.5/0.54 0.75/0.79 1/1",
        # Teal-orange: gölgelere mavi-yeşil, vurgulara hafif amber
        "teal_orange": "rs=-0.02:gs=0.005:bs=0.03:rh=0.012:gh=0.004:bh=-0.012",
    },
}

VARSAYILAN_PROFIL = "orta"


GREN_MAKS = 20
TABAN, OMUZ = (0.05, 0.048), (0.95, 0.955)  # yumuşak taban/omuz: uçlara yakın tonlar kırpılmaz


def egri_kontrast(egri: str, kontrast: float) -> str:
    """Profilin S-eğrisine kontrastı katar: ara noktalar orta griden kontrast kadar gerilir,
    0/0 ve 1/1 uçları ile taban/omuz noktaları sabit kalır (siyah/beyaz kırpılmaz)."""
    noktalar = [(0.0, 0.0), TABAN, OMUZ, (1.0, 1.0)]
    for p in egri.split():
        x, y = (float(v) for v in p.split("/"))
        if TABAN[0] < x < OMUZ[0]:
            noktalar.append((x, min(max(0.5 + (y - 0.5) * kontrast, TABAN[1]), OMUZ[1])))
    return " ".join(f"{x:g}/{y:.3f}" for x, y in sorted(noktalar))


def gren_filtresi(gren: int):
    """35mm benzeri film greni: yalnız luma (c0), zamansal (t) + düzgün dağılımlı (u) gürültü.
    gren 0 ise None. 4-8 arası ince/doğal, 10+ belirgin."""
    if not gren:
        return None
    if not 0 < gren <= GREN_MAKS:
        raise ValueError(f"gren 1-{GREN_MAKS} arası olmalı: {gren}")
    return f"noise=c0s={int(gren)}:c0f=t+u"


def renk_filtreleri(profil: dict, gren: int = 0) -> list:
    """Profilin ffmpeg filtre zinciri (sırasıyla): doygunluk, kontrast eğrisi, keskinlik, renk dengesi, gren."""
    # Kontrast eq ile DEĞİL eğriyle: eq=contrast orta griden doğrusal gerdiği için gölgeleri kırpıyordu
    # (gerçek videoda tam siyah piksel %0.24 -> "orta" %7, "güçlü" %8). Eğride uçlar sabit, kontrast
    # orta tonlara uygulanıyor; taban/omuz noktaları gölge ve parlak ayrıntıyı koruyor.
    filtreler = [
        f"eq=saturation={profil['tokluk']:.3f}",
        f"curves=master='{egri_kontrast(profil['egri'], profil['kontrast'])}'",
        # Unsharp mask: yalnız luma; kroma amount=0 (chroma_msize en az 3 olmalı)
        f"unsharp=5:5:{profil['keskinlik']:.2f}:5:5:0",
    ]

    # Teal-orange renk gradyanı (Seedance profili): gölgelere mavi-yeşil, vurgulara amber.
    # pl=1 (açıklık koru) KULLANILMAZ: mavisi 0 olan doygun kırmızıları düz griye çeviriyor (144,22,0 -> 72,72,72)
    if profil.get("teal_orange"):
        filtreler.append(f"colorbalance={profil['teal_orange']}")

    # İsteğe bağlı sıcaklık (shadows/midtones'a sarı-turuncu ekler)
    s = profil["sicaklik"]
    if abs(s) > 0.001 and not profil.get("teal_orange"):
        filtreler.append(
            f"colorbalance="
            f"rs={s:.3f}:gs={s*0.4:.3f}:bs={-s:.3f}:"
            f"rm={s*0.5:.3f}:gm={s*0.2:.3f}:bm={-s*0.5:.3f}"
        )

    # Gren en sonda: keskinleştirme greni büyütmesin, renk dengesi greni boyamasın
    g = gren_filtresi(gren)
    if g:
        filtreler.append(g)
    return filtreler


def _ffmpeg_renk(src: str, dst: str, profil: dict, crf: int, gren: int = 0) -> None:
    """FFmpeg filtreleriyle sinematik renk gradyanı uygular."""
    filtreler = renk_filtreleri(profil, gren)
    etiket = []
    if kodlayici.bt709_etiketli(src):       # zincir kareyi RGB'ye çevirip BT.601 ile geri yazar, etiket 709 kalırdı
        filtreler.append(kodlayici.bt709_suzgeci())
        etiket = kodlayici.BT709_ETIKET
    vf = ",".join(filtreler)

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", src,
        "-vf", vf,
        "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
        "-pix_fmt", "yuv420p", *etiket,
        "-c:a", "copy",
        "-movflags", "+faststart",
        dst,
    ]
    result = subprocess.run(cmd, check=True, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg renk düzeltme hatası:\n{result.stderr}")


def duzenle(src: str, dst: str = None, guc: str = VARSAYILAN_PROFIL, crf: int = 16, gren: int = 0) -> str:
    """
    Sinematik renk düzeltmesi uygular ve çıktı yolunu döndürür.

    Args:
        src:  Giriş video yolu
        dst:  Çıktı video yolu (None → kaynak yanına _renk eki)
        guc:  "hafif" | "orta" | "güçlü"
        crf:  x264 CRF değeri (16 = yüksek kalite)
    """
    if dst is None:
        base, ext = os.path.splitext(src)
        dst = base + "_renk" + (ext if ext else ".mp4")

    profil = PROFILLER.get(guc, PROFILLER[VARSAYILAN_PROFIL])
    t0 = time.time()
    _ffmpeg_renk(src, dst, profil, crf, gren)
    print(f"[✓] Renk düzeltme ({guc}{f', gren {gren}' if gren else ''}): {dst}  ({time.time()-t0:.0f} sn)")
    return dst


def main():
    p = argparse.ArgumentParser(
        description="Seedance-benzeri sinematik renk düzeltmesi"
    )
    p.add_argument("--video", required=True, help="Giriş video dosyası")
    p.add_argument("--out", default=None, help="Çıktı dosyası (varsayılan: giriş_renk.mp4)")
    p.add_argument(
        "--guc", "--güç", dest="guc",
        default=VARSAYILAN_PROFIL,
        choices=list(PROFILLER.keys()),
        help=f"Düzeltme gücü / profil (varsayılan: {VARSAYILAN_PROFIL}; özel: seedance=teal-orange)",
    )
    p.add_argument("--crf", type=int, default=16, help="x264 CRF (16=kaliteli, 23=küçük)")
    p.add_argument("--gren", type=int, default=0,
                   help=f"35mm film greni gücü (0 = kapalı, varsayılan; 4-8 ince, en fazla {GREN_MAKS})")
    a = p.parse_args()

    if not os.path.exists(a.video):
        sys.exit(f"[x] Dosya bulunamadı: {a.video}")

    duzenle(a.video, a.out, a.guc, a.crf, a.gren)


if __name__ == "__main__":
    main()
