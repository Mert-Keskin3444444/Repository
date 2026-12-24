"""Model programlarının Python ortamlarını (torch, diffusers...) ağ diskinden podun kendi diskine alır.

Bir ortam 20-50 bin küçük dosyadır ve ağ diski her dosyada bekletir. A40 podunda ölçülen açılış süreleri (24 Aralık 2026):
kare modeli 40 sn yerine 5, Wan 30 yerine 6. Kopyalama 32 okuyucuyla 16-30 saniye sürer ve ortam başına bir kez yapılır.
Dosyalar birebir kopyalanır, üretilen görüntü değişmez. Kopya hazır değilse, diske sığmazsa ya da çalışmazsa ağdaki ortam kullanılır.
"""
from __future__ import annotations

import glob
import os
import shutil
import threading
import time
from concurrent.futures import ThreadPoolExecutor

KOK = os.environ.get("MERT_YEREL_DIR", "/root/yerel")
OKUYUCU = 32
BOS_KALSIN = 8 << 30        # podun kendi diskinde kopyadan sonra kalacak yer
BEKLE_SN = 60               # sürmekte olan kopyayı bekleme sınırı
ACILIS_SN = 90              # bozuk ortam daha açılışta düşer; geç gelen hata ortamdan değildir

_kilit = threading.Lock()
_durum: dict[str, dict] = {}        # ağdaki ortam -> {"bitti": Event, "iz": str}; iz boşsa kopya kullanılamaz


def ortam_izi(ortam: str) -> str:
    """Ortam yeniden kurulunca ya da içine paket eklenince değişir."""
    yerler = [os.path.join(ortam, "pyvenv.cfg"), *sorted(glob.glob(os.path.join(ortam, "lib/python*/site-packages")))]
    return " ".join(str(os.stat(y).st_mtime_ns) for y in yerler)


def agda_mi(ortam: str) -> bool:
    """Ortam podun kendi diskinden başka bir diskte mi?"""
    return os.stat(ortam).st_dev != os.stat("/").st_dev


def _hedef(ortam: str) -> str:
    return os.path.join(KOK, ortam.strip("/").replace("/", "_"))


def _tara(klasor: str) -> tuple[str, list[str], list[tuple[str, int]]]:
    alt, dosya = [], []
    with os.scandir(klasor) as icerik:
        for e in icerik:
            if e.is_dir(follow_symlinks=False):
                alt.append(e.path)
            else:
                dosya.append((e.path, e.stat(follow_symlinks=False).st_size))
    return klasor, alt, dosya


def kopyala(ortam: str) -> None:
    """Ortamı _hedef'e kopyalar; yarım kalan kopya son adını almaz. Okunamayan tek dosya bile bütün kopyayı düşürür."""
    hedef, yarim, iz = _hedef(ortam), _hedef(ortam) + ".yarim", ortam_izi(ortam)
    isaret = hedef + ".iz"
    try:
        with open(isaret, encoding="utf-8") as f:
            if f.read() == iz and os.path.isdir(hedef):     # aynı podda önceki işten kalan sağlam kopya
                return
    except OSError:
        pass
    for eski in (hedef, yarim):
        shutil.rmtree(eski, ignore_errors=True)
    dosyalar: list[tuple[str, int]] = []
    try:
        with ThreadPoolExecutor(OKUYUCU) as havuz:
            sira = [havuz.submit(_tara, ortam)]
            while sira:
                klasor, alt, yeni = sira.pop().result()
                os.makedirs(yarim + klasor[len(ortam):], exist_ok=True)
                dosyalar += yeni
                sira += [havuz.submit(_tara, k) for k in alt]
            boyut = sum(b for _, b in dosyalar)
            if shutil.disk_usage(yarim).free < boyut + BOS_KALSIN:
                raise OSError(f"podun diskinde {boyut / 2**30:.1f} GB için yer yok")
            # copy2 dosya saatini korur: derlenmiş .pyc dosyaları geçerli kalır
            list(havuz.map(lambda d: shutil.copy2(d[0], yarim + d[0][len(ortam):], follow_symlinks=False), dosyalar, chunksize=16))
        os.replace(yarim, hedef)
        with open(isaret, "w", encoding="utf-8") as f:
            f.write(iz)
    except OSError:
        shutil.rmtree(yarim, ignore_errors=True)
        raise


def basla(ortamlar: list[str]) -> threading.Thread:
    """Ortamları verilen sırayla arka planda kopyalar; önce gereken önce yazılır."""
    with _kilit:
        yeni = [o for o in dict.fromkeys(ortamlar)
                if o not in _durum and os.path.isfile(os.path.join(o, "bin/python")) and agda_mi(o)]
        for o in yeni:
            _durum[o] = {"bitti": threading.Event(), "basladi": False, "iz": ""}

    def calis() -> None:
        for o in yeni:
            d, t0 = _durum[o], time.time()
            d["basladi"] = True
            try:
                iz = ortam_izi(o)
                kopyala(o)
                d["iz"] = iz
                print(f"[otonom_yerel] {o} podun diskine alındı: {time.time() - t0:.0f} sn", flush=True)
            except Exception as exc:        # kopya bir hız kazancıdır, işi düşürmez
                print(f"[otonom_yerel] {o} kopyalanamadı, ağ diskinden açılacak: {type(exc).__name__}: {exc}", flush=True)
            finally:
                d["bitti"].set()

    is_ = threading.Thread(target=calis, daemon=True)
    is_.start()
    return is_


def python(yol: str) -> str:
    """Ağdaki yorumlayıcının yerel kopyası; yoksa ya da ortam kopyadan sonra değiştiyse yolun kendisi. Kopyası sürüyorsa bekler:
    kalan süre ağdan açılıştan kısadır. Sırası gelmemiş kopya beklenmez."""
    ortam = os.path.dirname(os.path.dirname(yol))
    d = _durum.get(ortam)
    if not d or not d["basladi"]:
        return yol
    d["bitti"].wait(BEKLE_SN)
    yerel = os.path.join(_hedef(ortam), "bin", os.path.basename(yol))
    try:
        return yerel if d["iz"] and d["iz"] == ortam_izi(ortam) and os.path.exists(yerel) else yol
    except OSError:
        return yol


def sar(calistir):
    """calistir'i, komutun yorumlayıcısını yerel kopyayla değiştirecek biçimde sarar. Yerel kopyayla daha açılışta düşen adım
    ağdaki ortamla yeniden denenir ve o kopya bir daha kullanılmaz."""
    def yerelden(cmd, zaman_asimi, ek_ortam=None):
        py = python(cmd[0])
        t0 = time.time()
        rc, cikti = calistir([py, *cmd[1:]], zaman_asimi, ek_ortam)
        if rc and py != cmd[0] and time.time() - t0 < ACILIS_SN:
            print(f"[otonom_yerel] {py} ile açılmadı, ağdaki ortamla yeniden deneniyor", flush=True)
            _durum[os.path.dirname(os.path.dirname(cmd[0]))]["iz"] = ""
            rc, cikti = calistir(cmd, zaman_asimi, ek_ortam)
        return rc, cikti
    return yerelden
