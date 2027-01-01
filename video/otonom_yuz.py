"""Wan'ın hareket sırasında erittiği yüzleri aynı modelle yakından yeniden çizer.

24 Aralık 2026: 7 videoda ölçüldü. Yüz 704 piksellik karede ~115 pikselden küçükse göz ve ağız klip ilerledikçe eriyor;
hızlı harekette 210 piksellik yüzde de ağız dağılabiliyor: 16 kat sıkıştıran VAE'de yüze az belirteç düşüyor. Yüz izlenir,
640 piksele büyütülür, sahnenin temiz ilk karesine bağlı kalarak yarı yoldan yeniden çizilir ve yumuşak kenarla yerine konur.
Kalan kare değişmez. Ek model yoktur; bulucu YuNet (MIT, 230 KB). Hata olursa klip çizildiği gibi kalır.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
import urllib.request

import numpy as np

import otonom_hareket

BULUCU_URL = "https://huggingface.co/opencv/face_detection_yunet/resolve/main/face_detection_yunet_2023mar.onnx"
BULUCU_SHA = "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"
BULUCU = os.environ.get("MERT_YUZ_BULUCU", "/workspace/loras/yunet_2023mar.onnx")
# Kutu, gürültü, adım ve CFG A40'ta 3 sahnede 6 ayarla denendi: 480 kutu yüzün rengini ve kimliğini bozuyor, 0,85 gürültü saçı
# değiştiriyor, 0,5 ağzı düzeltmeye yetmiyor. Seçilen ayar klip başına 129 sn, 21,8 GB.
KUTU = 640                  # büyütülen kare; 32'nin katı
ADIM, CFG = 50, 3.0
PAY = 2.4                   # kutu kenarı / yüz boyu: saç, çene ve boyun da görünsün
EN_KUCUK, EN_BUYUK = 24, int(KUTU / PAY)    # yüz boyu (piksel). Altında kimlik yok, üstünde kutu yüzü küçültür
ESIK = 0.8                  # çizme, kaya gibi yanlış bulgular 0,5-0,7 alıyor
SIGMA = 0.75                # yeniden çizimin başladığı gürültü: 1 = sıfırdan, 0 = dokunma
METIN = ("Close-up of a face, moving naturally. {tarif} Both eyes are clear and sharp, with visible irises, pupils and small "
         "catchlights, looking the same way; the nose, mouth and jaw are natural and symmetrical. Realistic skin texture, "
         "live-action film footage.")


def acik() -> bool:
    return os.environ.get("MERT_YUZ_ONAR", "0") == "1"


def yuz_metni(sahneler: list[str]) -> str:
    """Yakın yüz için metin: kahramanın tarifinden kim olduğu ve göz/saç cümlesi. Sahneler ortak kahraman taşımıyorsa genel metin."""
    c = otonom_hareket._cumleler(otonom_hareket.yerlere_ayir(list(dict.fromkeys(sahneler)))[0]) if sahneler else []
    secilen = c[:1] + [x for x in c[1:] if otonom_hareket._YUZ.search(x)][:1]
    return METIN.format(tarif=" ".join(otonom_hareket._kisalt(x, 45) for x in secilen)).replace("  ", " ")


def bulucu_yolu() -> str:
    """Yüz bulucuyu bir kez indirir; özet tutmazsa kullanmaz."""
    def tamam() -> bool:
        if not os.path.isfile(BULUCU):
            return False
        with open(BULUCU, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest() == BULUCU_SHA

    if not tamam():
        os.makedirs(os.path.dirname(BULUCU), exist_ok=True)
        with urllib.request.urlopen(BULUCU_URL, timeout=60) as c, open(BULUCU + ".yarim", "wb") as f:
            f.write(c.read())
        os.replace(BULUCU + ".yarim", BULUCU)
        if not tamam():
            raise RuntimeError("yüz bulucu dosyası bozuk")
    return BULUCU


def yuz_alti(yollar: list[str]) -> list[float | None]:
    """Resim başına, en büyük yüzün çenesinden karenin altına kadar kaç yüz boyu yer kaldığı; yüz bulunmazsa None."""
    import cv2

    sonuc = []
    for yol in yollar:
        k = cv2.imread(yol)
        h, w = k.shape[:2]                  # okunamayan resim hata verir: yanlış ölçüyle metin değişmesin
        b = cv2.FaceDetectorYN.create(bulucu_yolu(), "", (w, h), ESIK, 0.3, 20).detect(k)[1]
        y = None if b is None else max(b, key=lambda x: x[3])
        sonuc.append(None if y is None else round(float((h - y[1] - y[3]) / y[3]), 2))
    return sonuc


def yuzleri_bul(kareler) -> list[list[tuple[float, float, float]]]:
    """Kare başına [(merkez x, merkez y, boy)]; kareler uint8 RGB."""
    import cv2

    h, w = kareler[0].shape[:2]
    bulucu = cv2.FaceDetectorYN.create(bulucu_yolu(), "", (w, h), ESIK, 0.3, 20)
    sonuc = []
    for k in kareler:
        b = bulucu.detect(k[..., ::-1].copy())[1]
        sonuc.append([] if b is None else [(float(x[0] + x[2] / 2), float(x[1] + x[3] / 2), float(max(x[2], x[3]))) for x in b])
    return sonuc


def yuz_izi(bulgular) -> dict[int, tuple[float, float, float]]:
    """İlk karedeki en büyük yüzü izler: {kare: (x, y, boy)}. İlk karede yüz yoksa boş: bağlanacak temiz yüz yoktur."""
    if not bulgular or not bulgular[0]:
        return {}
    son = max(bulgular[0], key=lambda y: y[2])
    iz, son_kare = {0: son}, 0
    for i, yuzler in enumerate(bulgular[1:], 1):
        uzaklik = min(3.0, 0.6 + 0.15 * (i - son_kare)) * son[2]
        aday = [y for y in yuzler if np.hypot(y[0] - son[0], y[1] - son[1]) < uzaklik and 0.6 < y[2] / son[2] < 1.7]
        if aday:
            son, son_kare = min(aday, key=lambda y: np.hypot(y[0] - son[0], y[1] - son[1])), i
            iz[i] = son
    return iz


def _yumusat(x: np.ndarray, s: float) -> np.ndarray:
    n = int(3 * s)
    k = np.exp(-0.5 * (np.arange(-n, n + 1) / s) ** 2)
    return np.stack([np.convolve(np.pad(c, n, "edge"), k / k.sum(), "valid") for c in x.T], 1)


def yol_ve_guc(iz: dict, n: int) -> tuple[np.ndarray, np.ndarray]:
    """(kare başına x, y, boy; kare başına 0-1 karışım). Yüz kaybolduğunda (dönme, örtülme) onarım yumuşakça bırakılır."""
    i = np.array(sorted(iz))
    v = np.array([iz[j] for j in i], float)
    yol = _yumusat(np.stack([np.interp(np.arange(n), i, v[:, c]) for c in range(3)], 1), 4)
    var = np.array([np.abs(i - k).min() <= 2 for k in range(n)], float)
    return yol, _yumusat(var[:, None], 2)[:, 0] * (var > 0)


def _matris(p, kutu: int) -> np.ndarray:
    o = kutu / (PAY * p[2])
    return np.float32([[o, 0, kutu / 2 - o * p[0]], [0, o, kutu / 2 - o * p[1]]])


def kirp(kareler, yol, kutu: int = KUTU) -> np.ndarray:
    import cv2

    return np.stack([cv2.warpAffine(k, _matris(p, kutu), (kutu, kutu), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
                     for k, p in zip(kareler, yol)])


def _maske(kutu: int) -> np.ndarray:
    """Yüzü örten, kenarı sıfıra inen elips."""
    y, x = np.mgrid[:kutu, :kutu] / kutu - 0.5
    r = np.hypot(x / 0.36, (y + 0.01) / 0.42)
    return np.clip((1 - r) / 0.4, 0, 1).astype(np.float32) ** 2 * (3 - 2 * np.clip((1 - r) / 0.4, 0, 1).astype(np.float32))


def renk_tut(yeni: np.ndarray, eski: np.ndarray) -> np.ndarray:
    """Yeni yüze eski yüzün ışığını ve rengini verir: yalnız çok bulanık fark eklenir, ayrıntı yeni kalır."""
    import cv2

    def bulanik(x):
        kucuk = cv2.resize(x, (24, 24), interpolation=cv2.INTER_AREA)
        return cv2.resize(cv2.GaussianBlur(kucuk, (0, 0), 3), x.shape[1::-1], interpolation=cv2.INTER_CUBIC)
    return np.clip(yeni + bulanik(eski) - bulanik(yeni), 0, 255)


def yerine_koy(kareler, onarilan, kirpik, yol, guc) -> None:
    """Onarılan yüzleri kareler dizisine (uint8) yerinde yazar."""
    import cv2

    maske = _maske(onarilan.shape[1])
    for i, k in enumerate(kareler):
        if guc[i] <= 0:
            continue
        yeni = renk_tut(onarilan[i].astype(np.float32), kirpik[i].astype(np.float32))
        yari = PAY * yol[i][2] / 2 + 2
        h, w = k.shape[:2]
        x0, y0 = max(0, int(yol[i][0] - yari)), max(0, int(yol[i][1] - yari))
        x1, y1 = min(w, int(yol[i][0] + yari) + 1), min(h, int(yol[i][1] + yari) + 1)
        if x1 <= x0 or y1 <= y0:
            continue
        m = _matris(yol[i], onarilan.shape[1])
        m[:, 2] += m[:, :2] @ np.float32([x0, y0])      # yalnız yüzün çevresi hesaplanır
        # küçültürken kırışma olmasın diye önce hafif bulanıklık
        s = 0.35 * m[0, 0]
        yeni = cv2.GaussianBlur(yeni, (0, 0), s) if s > 0.5 else yeni
        bayrak = cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP
        yama = cv2.warpAffine(yeni, m, (x1 - x0, y1 - y0), flags=bayrak, borderMode=cv2.BORDER_REPLICATE)
        a = cv2.warpAffine(maske, m, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)[..., None] * guc[i]
        k[y0:y1, x0:x1] = (k[y0:y1, x0:x1] * (1 - a) + np.clip(yama, 0, 255) * a).round().astype(np.uint8)


def yeniden_ciz(pipe, kirpik: np.ndarray, kod, tohum: int, cihaz, adim: int = ADIM, cfg: float = CFG,
                sigma: float = SIGMA) -> np.ndarray:
    """Kırpılmış klibi sigma kadar gürültüleyip aynı Wan ile temizler; ilk latent kare koşul olarak sabittir."""
    import copy

    import torch

    vae = pipe.vae
    ort = torch.tensor(vae.config.latents_mean, device=cihaz).view(1, -1, 1, 1, 1)
    sapma = torch.tensor(vae.config.latents_std, device=cihaz).view(1, -1, 1, 1, 1)
    poz, neg = kod
    tip = pipe.transformer.dtype
    with torch.inference_mode():
        v = torch.from_numpy(kirpik).to(cihaz).permute(3, 0, 1, 2)[None].to(vae.dtype) / 127.5 - 1

        def kodla(x):
            return (vae.encode(x).latent_dist.mode().float() - ort) / sapma
        temiz, ilk = kodla(v), kodla(v[:, :, :1])
        sch = copy.deepcopy(pipe.scheduler)
        sch.set_timesteps(adim, device=cihaz)
        bas = int((sch.sigmas[:-1] - sigma).abs().argmin())
        sch.set_begin_index(bas)
        s = float(sch.sigmas[bas])
        gurultu = torch.randn(temiz.shape, generator=torch.Generator("cpu").manual_seed(tohum)).to(cihaz)
        x = (1 - s) * temiz + s * gurultu
        maske = torch.ones(1, 1, *temiz.shape[2:], device=cihaz)
        maske[:, :, 0] = 0
        for t in sch.timesteps[bas:]:
            girdi = ((1 - maske) * ilk + maske * x).to(tip)
            zaman = (maske[0, 0][:, ::2, ::2] * t).flatten()[None]
            p = pipe.transformer(hidden_states=girdi, timestep=zaman, encoder_hidden_states=poz, return_dict=False)[0].float()
            if cfg > 1 and neg is not None:
                n = pipe.transformer(hidden_states=girdi, timestep=zaman, encoder_hidden_states=neg, return_dict=False)[0].float()
                p = n + cfg * (p - n)
            x = sch.step(p, t, x, return_dict=False)[0]
        x = (1 - maske) * ilk + maske * x
        y = vae.decode((x * sapma + ort).to(vae.dtype), return_dict=False)[0][0].float().clamp(-1, 1)
        return ((y + 1) * 127.5).round().byte().permute(1, 2, 3, 0).cpu().numpy()


def onar(pipe, kareler, kod, tohum: int, cihaz) -> tuple[np.ndarray, str]:
    """(kareler, not). Uygun boyda yüz varsa onarılmış uint8 kareler, yoksa ya da hata olursa girdi aynen döner."""
    t0 = time.time()
    try:
        k8 = (np.clip(kareler, 0, 1) * 255).round().astype(np.uint8)
        iz = yuz_izi(yuzleri_bul(k8))
        if len(iz) < len(k8) // 4:
            return kareler, "yüz yok ya da ilk karede görünmüyor"
        boy = float(np.median([y[2] for y in iz.values()]))
        if not EN_KUCUK <= boy <= EN_BUYUK:
            return kareler, f"yüz {boy:.0f} piksel, onarım gerekmiyor"
        yol, guc = yol_ve_guc(iz, len(k8))
        guc[0] = 0                  # ilk kare zaten temiz
        kirpik = kirp(k8, yol)
        yerine_koy(k8, yeniden_ciz(pipe, kirpik, kod, tohum, cihaz), kirpik, yol, guc)
        return k8, f"yüz {boy:.0f} piksel, onarıldı ({time.time() - t0:.0f} sn)"
    except Exception as exc:        # onarım hiçbir koşulda hazır klibi düşürmesin
        return kareler, f"UYARI: bozuk yüzlerin onarımı atlandı: {type(exc).__name__}: {exc}"[:200]


if __name__ == "__main__":          # otonom_kandinsky.bacagi_gorunen: üretimin python'unda cv2 yok
    print(json.dumps(yuz_alti(sys.argv[1:])))
