#!/usr/bin/env python3
"""LatentSync'ten önce hızlı yüz kontrolü (sesli üretim, /generate speech=...).

LatentSync her karede yüz arar ve bulamadığı ilk karede "Face not detected" ile düşer.
Sunucu bunu ancak Wan'ı VRAM'den silip (~3 s) LatentSync'i çalıştırdıktan ve Wan'ı diskten
geri yükledikten (~100 s) sonra öğreniyordu. Bu betik LatentSync'in KENDİ yüz algılayıcısını
(aynı insightface modeli, aynı boyut/oran/güven süzgeçleri) birkaç örnek karede çalıştırır.

Çıkış kodu: 0 = her örnek karede yüz var (lipsync denenir)
            2 = en az bir örnek karede yüz yok (LatentSync o karede kesin düşerdi: lipsync atlanır)
            1 = kontrol yapılamadı (lipsync eskisi gibi denenir)
LatentSync yüzü olmayan İLK karede düştüğü için tek bir yüzsüz örnek kare yeterli kanıttır. Eskiden
"en az bir karede yüz var" yetiyordu: Faz C (13 Ara) iki sahneli videoda (yürüyen adam + gün batımı)
YUZ=var 4/8 ile lipsync denendi, LatentSync düştü, Wan boşuna silinip ~117 s'de geri yüklendi.
Kullanım: /workspace/envs/latentsync/bin/python yuz_kontrol.py video.mp4 [--ornek 8]
"""
import argparse
import os
import sys

LS_DIR = os.environ.get("LATENTSYNC_DIR", "/workspace/apps/LatentSync")


def ornek_indisleri(n: int, k: int) -> list:
    """n karelik videodan baştan sona eşit aralıklı en fazla k kare indisi."""
    if n <= 0:
        return []
    k = max(1, min(k, n))
    if k == 1:
        return [n // 2]
    return sorted({round(i * (n - 1) / (k - 1)) for i in range(k)})


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("video")
    p.add_argument("--ornek", type=int, default=8)
    a = p.parse_args()
    try:
        video = os.path.abspath(a.video)
        os.chdir(LS_DIR)  # FaceDetector modeli göreli yoldan (checkpoints/auxiliary) yükler
        sys.path.insert(0, LS_DIR)
        from decord import VideoReader  # LatentSync de kareleri decord ile (RGB) okur
        from latentsync.utils.face_detector import FaceDetector

        vr = VideoReader(video)
        idx = ornek_indisleri(len(vr), a.ornek)
        if not idx:
            print("YUZ=hata kare yok")
            return 1
        det = FaceDetector(device="cuda")
        bulunan = sum(1 for i in idx if det(vr[i].asnumpy())[0] is not None)
    except Exception as e:  # kontrol yapılamazsa lipsync'i engelleme
        print(f"YUZ=hata {type(e).__name__}: {e}")
        return 1
    tam = bulunan == len(idx)
    print(f"YUZ={'var' if tam else ('eksik' if bulunan else 'yok')} {bulunan}/{len(idx)}")
    return 0 if tam else 2


if __name__ == "__main__":
    sys.exit(main())
