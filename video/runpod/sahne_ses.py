"""Çok sahneli videoda her sahnenin konuşmasını KENDİ penceresine sığdırır (Faz J Madde 5).

Sorun (Keko Shorts testi): tüm konuşma tek TTS parçası olarak 0. sn'den çalınıyordu; 1. sahnenin repliği
~1.5 sn sürüp 2. sahnenin görüntüsüne taşıyordu. Burada her sahnenin repliği ayrı üretilir, süresi ölçülür,
sahnenin penceresine sığmıyorsa en çok ATEMPO_MAX kadar hızlandırılır; hâlâ sığmıyorsa kısa bir sönümle
kesilir (taşmaktansa kesmek, görüntüyle çelişen konuşmadan iyidir; kesme uyarıyla bildirilir).
Sonra parçalar sahnelerinin başlangıç saniyesine yerleştirilip tek WAV'a birleştirilir.

Saf fonksiyonlar (numpy + ffmpeg): GPU/TTS çağrısı yok, bu yüzden CI'da sentetik sesle sınanır.
"""
import subprocess

import numpy as np

SR = 48000
ATEMPO_MAX = float(__import__("os").environ.get("MERT_SAHNE_ATEMPO_MAX", "1.25"))
BOSLUK_SN = 0.15      # pencere sonunda bırakılan nefes payı (sonraki sahneye yapışmasın)
SONUM_SN = 0.08       # kesilen konuşmanın sönüm süresi


def oku(yol, sr=SR):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-f", "f32le", "-ar", str(sr), "-ac", "1", "-"],
                       capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"ses okunamadı ({yol}): {r.stderr.decode(errors='replace')[-200:]}")
    return np.frombuffer(r.stdout, np.float32).copy()


def yaz(x, yol, sr=SR):
    r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "pipe:0",
                        "-c:a", "pcm_s16le", yol], input=np.asarray(x, np.float32).tobytes(), capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"ses yazılamadı ({yol}): {r.stderr.decode(errors='replace')[-200:]}")


def hizlandir(x, oran, sr=SR):
    """Perde korunarak oran kadar hızlandırır (atempo, 0.5-2 arası)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "pipe:0",
                        "-filter:a", f"atempo={oran:.5f}", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-"],
                       input=np.asarray(x, np.float32).tobytes(), capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(f"atempo başarısız: {r.stderr.decode(errors='replace')[-200:]}")
    return np.frombuffer(r.stdout, np.float32).copy()


def art_arda(a, b, bosluk_sn=0.25, sr=SR):
    """İki replik dizisini araya kısa sessizlik koyarak ekler (aynı klibe düşen ardışık sahneler)."""
    return np.concatenate([a, np.zeros(int(bosluk_sn * sr), np.float32), b])


def pencereye_sigdir(x, pencere_sn, sr=SR):
    """x'i pencere_sn içine sığdırır. (y, bilgi) döner; bilgi: hiz (1.0 = dokunulmadı), kesildi (bool),
    once_sn, sonra_sn. pencere_sn None/<=0 -> sınırsız (son sahne), olduğu gibi döner."""
    once = len(x) / sr
    bilgi = {"hiz": 1.0, "kesildi": False, "once_sn": once, "sonra_sn": once}
    if not pencere_sn or pencere_sn <= 0 or once <= pencere_sn:
        return x, bilgi
    y = x
    oran = once / pencere_sn
    if oran > 1.0:
        hiz = min(oran, ATEMPO_MAX)
        y = hizlandir(x, hiz, sr)
        bilgi["hiz"] = round(hiz, 3)
    n = int(round(pencere_sn * sr))
    if len(y) > n:
        asim = len(y) - n
        y = y[:n].copy()
        k = min(len(y), int(SONUM_SN * sr))
        y[-k:] *= np.linspace(1.0, 0.0, k, dtype=np.float32)
        bilgi["kesildi"] = asim > int(0.05 * sr)     # atempo yuvarlama payı (<50 ms) kesme sayılmaz
    bilgi["sonra_sn"] = len(y) / sr
    return y, bilgi


def pencereler(baslangiclar, sahne_bas):
    """baslangiclar: konuşmalı sahnelerin başlangıç sn listesi (sıralı). sahne_bas: TÜM sahnelerin (görüntü
    değişim anları dahil) sıralı başlangıç sn listesi. Her konuşma için (bas, pencere_sn|None):
    pencere = sonraki GÖRÜNTÜ sınırına kadar - BOSLUK_SN; sonraki sınır yoksa (son sahne) sınırsız."""
    sonuc = []
    for b in baslangiclar:
        sonraki = [s for s in sahne_bas if s > b + 1e-6]
        sonuc.append((b, (min(sonraki) - b - BOSLUK_SN) if sonraki else None))
    return sonuc


def birlestir(parcalar, sr=SR):
    """parcalar: [(bas_sn, x), ...] -> tek dizi (bas_sn'ye yerleştirilmiş)."""
    if not parcalar:
        return np.zeros(0, np.float32)
    n = max(int(round(b * sr)) + len(x) for b, x in parcalar)
    out = np.zeros(n, np.float32)
    for b, x in parcalar:
        i = int(round(b * sr))
        out[i:i + len(x)] += x
    return out


def sahneli_ses(parcalar, sahne_bas, sr=SR):
    """parcalar: [(bas_sn, ham_x), ...] (sahnenin kendi başlangıcı, TTS çıktısı). Sığdırıp birleştirir.
    (birlesik_dizi, bilgiler) döner; bilgiler: sahne başına pencereye sığdırma sonucu (+ bas, pencere)."""
    pen = pencereler([b for b, _ in parcalar], sahne_bas)
    islenen, bilgiler = [], []
    for (b, x), (_, w) in zip(parcalar, pen):
        y, bilgi = pencereye_sigdir(x, w, sr)
        bilgi.update({"bas": b, "pencere_sn": w})
        islenen.append((b, y))
        bilgiler.append(bilgi)
    return birlestir(islenen, sr), bilgiler


def uyari_metni(bilgiler):
    """Hızlandırılan/kesilen sahneler için kullanıcıya görünür uyarı (boşsa None)."""
    parca = []
    for i, b in enumerate(bilgiler, 1):
        if b["kesildi"]:
            parca.append(f"sahne {i} konuşması {b['once_sn']:.1f} sn, pencere {b['pencere_sn']:.1f} sn: "
                         f"{b['hiz']:.2f}x hızlandırıldı ve sonu kesildi")
        elif b["hiz"] > 1.0:
            parca.append(f"sahne {i} konuşması {b['once_sn']:.1f} sn -> {b['sonra_sn']:.1f} sn "
                         f"({b['hiz']:.2f}x hızlandırıldı, pencere {b['pencere_sn']:.1f} sn)")
    return ("TTS sahne senkronu: " + "; ".join(parca)) if parca else None
