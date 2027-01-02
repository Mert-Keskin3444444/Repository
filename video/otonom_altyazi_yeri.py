"""Altyazı nereye yazılsın? Dikey videoda yazı hep aynı yükseklikteydi; kahraman eşyayı ya da yavru hayvanı tam orada tutuyor.

2 Ocak 2027, 09:00 denemesi (e0r6w7s4): yazı önce örülen sepetin, sonra kurtarılan kuşun üstüne bindi. Yayındaki son 8 videonun 6'sında da keçinin
yüzü, köpeğin başı, bezin içindeki yavru kedi yazının altındaydı. Artık videodan saniyede bir kare alınır, yüz, el, hayvan başı ve ana eşya bulunur
(Grounding DINO, denetçinin el saydığı model) ve her çekim için bunları en az örten yükseklik seçilir. Çekim içinde yazı yerinden oynamaz; eski yer iş
görüyorsa orada kalır. Ölçüm işlemcide, 60 fps adımıyla aynı anda koşar. Ölçülemezse yazı eski yerindedir.
"""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

KOK = Path(__file__).resolve().parent
GORSEL_ENV = os.environ.get("MERT_GORSEL_ENV", "/workspace/envs/gorsel")
VARSAYILAN = .27                # yazının altı ile karenin altı arasındaki pay; otonom_altyazi.yaz ile aynı
# En altta video başlığı ve kanal adı, en üstte arama düğmesi var (YouTube Shorts): yazı o paylara girmez
ADAYLAR = (VARSAYILAN, *(round(.33 + .03 * i, 2) for i in range(15)))
TEPE = .14
AGIRLIK = {"yuz": 3.0, "hayvan_basi": 3.0, "esya": 2.0, "hayvan": 1.5, "el": .8}
ORTME = 1.6                     # kutunun bu kadarda biri (yaklaşık üçte ikisi) örtülünce bütünü örtülmüş sayılır
AYRIL, UZAK = .10, .25          # eski yerinden ayrılmanın ve uzağa gitmenin bedeli
GECIS, ZIPLA = .20, .25         # çekimden çekime yer değiştirmenin bedeli
GUVEN, KENAR, EN_COK_KARE = .25, 540, 40
SURE_SINIRI, BEKLE = 300, 30    # ölçümün kendisi; 60 fps bittiğinde hâlâ sürüyorsa son kurgunun onu beklediği süre


def cekimler(kesmeler, sure: float) -> list[tuple[float, float]]:
    """Görüntünün değiştiği anların arasında kalan parçalar."""
    sinir = [0.0, *sorted(x for x in set(kesmeler) if .2 < x < sure - .2), sure]
    return [(a, b) for a, b in zip(sinir, sinir[1:]) if b - a > .05]


def anlar(kesmeler, sure: float) -> list[float]:
    """Bakılacak kareler: her çekimde yaklaşık saniyede bir, en az iki."""
    parca = cekimler(kesmeler, sure)
    sik = max(1.0, sum(b - a for a, b in parca) / EN_COK_KARE)
    return [round(a + (b - a) * (i + .5) / n, 2) for a, b in parca for n in [max(2, round((b - a) / sik))] for i in range(n)]


def esya_adlari(sahneler: list[str]) -> list[str]:
    """Filmin ana eşyaları: "the soaked cloth, a damp, ..." -> "soaked cloth"."""
    import otonom_kareler
    adlar = (re.sub(r"^(?:the|an?|his|her|their)\s+", "", t.split(",")[0].strip(), flags=re.I).lower() for t in otonom_kareler.nesne_ayir(sahneler)[1])
    return list(dict.fromkeys(a for a in adlar if re.fullmatch(r"[a-z][a-z' -]{1,40}", a)))[:3]


def soru(esyalar: list[str]) -> str:
    return " ".join(f"{x}." for x in ("a face", "a hand", "an animal head", "an animal", *esyalar))


def _tur(etiket: str, esyalar: list[str]) -> str:
    """Modelin bulduğu şeyin adı, eksik de dönebilir: "a an animal", "hand", "cloth"."""
    sozler = set(etiket.lower().split())
    if "head" in sozler:
        return "hayvan_basi"
    if "face" in sozler:
        return "yuz"
    if any(sozler & set(e.split()) for e in esyalar):
        return "esya"
    return "el" if "hand" in sozler else "hayvan" if "animal" in sozler else ""


def onemliler(bulunan, en: int, boy: int, esyalar: list[str]) -> list[list[float]]:
    """[(güven, [x0, y0, x1, y1], etiket)] -> [ağırlık, x0, y0, x1, y1], karenin payı olarak."""
    alan = lambda k: (k[2] - k[0]) * (k[3] - k[1])
    ortak = lambda a, b: max(0.0, min(a[2], b[2]) - max(a[0], b[0])) * max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    icinde = lambda a, b: ortak(a, b) > .7 * alan(a)
    kutular = []
    for guven, (x0, y0, x1, y1), etiket in sorted(bulunan, key=lambda x: -x[0]):
        tur, k = _tur(etiket, esyalar), (x0 / en, y0 / boy, x1 / en, y1 / boy)
        if guven < GUVEN or not tur or (tur in ("yuz", "el") and k[3] - k[1] > .5):      # "a face" kimi zaman bütün insanı da sarar
            continue
        if not any(t == tur and ortak(b, k) > .5 * (alan(b) + alan(k) - ortak(b, k)) for t, b in kutular):       # aynı şey iki kez bulunmuş
            kutular.append((tur, k))
    out = []
    for i, (tur, k) in enumerate(kutular):
        oteki = [(t, b) for j, (t, b) in enumerate(kutular) if j != i]
        if tur in ("yuz", "hayvan_basi", "el") and any(t == tur and alan(b) < .5 * alan(k) and icinde(b, k) for t, b in oteki):     # aynı şeyin geniş kutusu
            continue
        if tur == "hayvan" and any(t == "hayvan_basi" and icinde(b, k) for t, b in oteki):       # başı belli hayvanın gövdesi örtülebilir
            continue
        out.append([AGIRLIK[tur], *(round(x, 4) for x in k)])
    return out


def _bedel(yazi: tuple[float, float], alt: float, kutular) -> float:
    """Yazı bu yükseklikteyse örttükleri. yazi: (eni, boyu), karenin payı; yatayda ortadadır."""
    en, boy = yazi
    x0, x1, y1 = (1 - en) / 2, (1 + en) / 2, 1 - alt
    y0, toplam = y1 - boy, 0.0
    for agirlik, a, b, c, d in kutular:
        ort = max(0.0, min(x1, c) - max(x0, a)) * max(0.0, min(y1, d) - max(y0, b))
        toplam += agirlik * min(1.0, ORTME * ort / max(1e-6, (c - a) * (d - b)))
    return toplam


def sec(yazilar, kutular, kesmeler, sure: float) -> list[float]:
    """Her yazının alt payı. yazilar: [(başı, sonu, eni, boyu)]; kutular: [(an, [[ağırlık, x0, y0, x1, y1], ...])]. Çekim başına tek yer seçilir,
    yer çekimden çekime ancak görüntüyü gerçekten açıyorsa değişir."""
    parca = cekimler(kesmeler, sure)
    if not kutular or not parca:
        return [VARSAYILAN] * len(yazilar)
    nerede = [max(range(len(parca)), key=lambda i: min(t1, parca[i][1]) - max(t0, parca[i][0])) for t0, t1, *_ in yazilar]
    adaylar = [a for a in ADAYLAR if 1 - a - max((y[3] for y in yazilar), default=0) >= TEPE or a == VARSAYILAN]
    tablo = []
    for no, (a, b) in enumerate(parca):
        toplam, agirlik = [0.0] * len(adaylar), 0.0
        for (t0, t1, en, boy), n in zip(yazilar, nerede):
            kareler = [k for t, k in kutular if a <= t < b and t0 - .3 <= t <= t1 + .3] or [k for _, k in sorted((abs(t - (t0 + t1) / 2), k) for t, k in kutular if a <= t < b)[:1]]
            if n != no or not kareler:
                continue
            agirlik += t1 - t0
            for i, aday in enumerate(adaylar):
                toplam[i] += (t1 - t0) * sum(_bedel((en, boy), aday, k) for k in kareler) / len(kareler)
        tablo.append([x / max(agirlik, 1e-6) + (AYRIL if y != VARSAYILAN else 0) + UZAK * abs(y - VARSAYILAN) for x, y in zip(toplam, adaylar)] if agirlik else None)
    # Çekimler boyunca en ucuz yol
    yol = [[(0.0, -1)] * len(adaylar)]
    for satir in tablo:
        once = yol[-1]
        gec = lambda i, j: once[j][0] + (GECIS + ZIPLA * abs(adaylar[i] - adaylar[j]) if i != j and len(yol) > 1 else 0)
        sira = [min(range(len(adaylar)), key=lambda j: gec(i, j)) for i in range(len(adaylar))]
        yol.append([(gec(i, j) + (satir[i] if satir else 0), j) for i, j in enumerate(sira)])
    i, secilen = min(range(len(adaylar)), key=lambda j: yol[-1][j][0]), []
    for adim in reversed(yol[1:]):
        secilen.insert(0, adaylar[i])
        i = adim[i][1]
    return [secilen[n] for n in nerede]


def etiketle(kutular, abone: float | None, yorum: tuple[float, float] | None) -> list:
    """Üstteki kendi etiketlerimiz (otonom_altyazi.abone_olaylari, yorum_olaylari) de doludur: yukarı kayan yazı onlara binmesin. abone: belirdiği an."""
    def ek(t: float) -> list:
        return [*([[9.0, .2, .12, .8, .22]] if abone is not None and t >= abone - .5 else []),
                *([[9.0, .1, .1, .9, .34]] if yorum and yorum[0] - .5 <= t <= yorum[1] + .5 else [])]
    return [(t, [*k, *ek(t)]) for t, k in kutular]


def kaydir(kutular, an: float, sn: float) -> list:
    """Sonu başta gösteren açılış (otonom_basta): hikâye sn saniye sonra başlar, açılışta an'dan başlayan parça görünür."""
    return [(t - an, k) for t, k in kutular if an <= t < an + sn] + [(t + sn, k) for t, k in kutular]


def _olc(video: str, esyalar: list[str], kareler: list[float], klasor: str, calistir) -> list:
    py, is_, sonuc = os.path.join(GORSEL_ENV, "bin/python"), Path(klasor, "yazi_yeri.json"), Path(klasor, "yazi_yeri_sonuc.json")
    if not kareler or not os.path.exists(py):
        return []
    try:
        is_.write_text(json.dumps({"video": video, "esyalar": esyalar, "anlar": kareler}), encoding="utf-8")
        rc, cikti = calistir([py, str(Path(__file__).resolve()), "--is", str(is_), "--sonuc", str(sonuc)], SURE_SINIRI,
                             {"HF_HOME": "/workspace/hf", "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1", "CUDA_VISIBLE_DEVICES": ""})
        if rc == 0:
            return [(t, k) for t, k in json.loads(sonuc.read_text(encoding="utf-8"))]
    except Exception as exc:            # yazının yeri süstür, videoyu düşürmez
        cikti = f"{type(exc).__name__}: {exc}"
    print(f"[altyazi_yeri] ölçülemedi, yazı eski yerinde: {cikti[-200:]}", flush=True)
    return []


_isler: dict = {}


def onden_olc(video: str, sahneler: list[str], kesmeler, sure: float, klasor: str, calistir) -> None:
    """Son kurgu beklemesin diye ölçümü arkada başlatır; sonucu kutular() alır."""
    try:
        _isler.clear()                  # aynı süreçte önceki videonunki durmasın
        _isler[video] = ThreadPoolExecutor(1).submit(_olc, video, esya_adlari(sahneler), anlar(kesmeler, sure), klasor, calistir)
    except Exception as exc:
        print(f"[altyazi_yeri] başlatılamadı: {type(exc).__name__}: {str(exc)[:160]}", flush=True)


def kutular(video: str, sahneler: list[str], kesmeler, sure: float, klasor: str, calistir) -> list:
    """[(an, önemli yerler)]; önden ölçülmediyse (sonradan değiştirilen video) şimdi ölçer. Ölçülemezse boş."""
    sinir = BEKLE
    if video not in _isler:
        onden_olc(video, sahneler, kesmeler, sure, klasor, calistir)
        sinir = SURE_SINIRI
    try:
        return _isler[video].result(sinir)
    except Exception as exc:
        print(f"[altyazi_yeri] alınamadı, yazı eski yerinde: {type(exc).__name__}: {str(exc)[:160]}", flush=True)
        return []


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--is", dest="is_", required=True)
    a.add_argument("--sonuc", required=True)
    a = a.parse_args()
    import torch
    from PIL import Image
    from transformers import AutoModelForZeroShotObjectDetection, AutoProcessor

    sys.path.insert(0, str(KOK))
    from otonom_denetci import EL_MODEL, EL_SURUM

    is_ = json.loads(Path(a.is_).read_text(encoding="utf-8"))
    isle = AutoProcessor.from_pretrained(EL_MODEL, revision=EL_SURUM)
    model = AutoModelForZeroShotObjectDetection.from_pretrained(EL_MODEL, revision=EL_SURUM).eval()
    metin, out = soru(is_["esyalar"]), []
    for t in is_["anlar"]:
        ham = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", is_["video"], "-frames:v", "1", "-vf", f"scale={KENAR}:-2",
                              "-f", "image2pipe", "-c:v", "png", "-"], capture_output=True, check=True).stdout
        if not ham:
            continue
        g = Image.open(io.BytesIO(ham)).convert("RGB")
        girdi = isle(images=g, text=metin, return_tensors="pt")
        with torch.inference_mode():
            r = isle.post_process_grounded_object_detection(model(**girdi), girdi.input_ids, threshold=.2, text_threshold=.2, target_sizes=[g.size[::-1]])[0]
        out.append([t, onemliler(list(zip(r["scores"].tolist(), r["boxes"].tolist(), r["text_labels"])), *g.size, is_["esyalar"])])
    Path(a.sonuc).write_text(json.dumps(out), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
