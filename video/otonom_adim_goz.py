"""Yürüyen ya da koşan insanın ayağının yere bastığı anları yalnız görüntüden bulur. Kandinsky'nin klibinde bu anlar modelin kendi sesinden
okunuyordu (otonom_ayak.vuruslar); Cosmos3 ses üretmez, Kandinsky'nin sesi de her klipte belirgin değildir.

Kişinin eklemleri karelerde izlenir (ViTPose, denetçinin podda zaten duran modeli; otonom_denetci.POZ_MODEL). İki kanıt birlikte aranır:
beden düzenli aralıkla inip kalkmalı ve ayaklar bu düzenle sıra değiştirmeli. Yürürken ayak, beden en alçaktayken basar; koşarken havadaki
en yüksek andan hemen sonra. Ölçüm (31 Aralık 2026): koşan adamda modelin sesindeki 12 vuruşun 12'si, sabit kameralı beş gerçek yürüyüşte
ayağın durduğu 26 an bulundu; fark ortalama 0,03, en çok 0,12 sn (ayakların en açık olduğu kareyi de katmak farkı büyüttü). Duran, boks
yapan, halat çeken ve suda duran kişide adım çıkmadı.

  python otonom_adim_goz.py --is is.json --sonuc sonuc.npz      # is: {"klipler": [...]}; sonuc: klip başına [kare, 17 eklem, (x, y, güven)]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import numpy as np

FPS = 24
UZUN = 864                          # kareler bu uzun kenara küçültülür: eklem modeli kişiyi zaten 192x256'ya indirir
OMUZ, KALCA, YUZ, BILEK = [5, 6], [11, 12], [0, 1, 2, 3, 4], [15, 16]       # COCO sırası
ARALIK_SN = (0.2, 0.75)             # otonom_ayak.ARALIK_SN: daha seyrek inip kalkma ağır çekimdir ya da dalgada sallanan kişidir
KOSU_SN = {True: 0.42, False: 0.36}  # metin koşuyor diyorsa / demiyorsa: vuruş bundan sıksa koşu sayılır
KAY = {True: 1.0, False: -0.6}      # koşarken bedenin en yüksek, yürürken en alçak karesinden basışa kadar geçen kare
BOY = 0.015                         # inip kalkmanın gövde boyuna (omuz-kalça) oranla en az boyu
AYAK_BOY, AYAK_PAY = 0.04, 0.6      # ayakların sıra değiştirdiği adımların en az açıklığı ve payı
EN_AZ, EN_AZ_AYAKSIZ = 4, 6         # ayaklar kadrajdaysa / değilse en az vuruş
UYUM, SAPMA = 0.6, 0.15             # ayaklar kadrajda değilse: omuz, kalça ve başın birlikte inip kalkması; aralıkların en çok sapması


def duz(x: np.ndarray, n: int) -> np.ndarray:
    """Uçlarda da çalışan n karelik hareketli ortalama."""
    b = n // 2
    return np.convolve(np.pad(x, (b, n - 1 - b), mode="reflect", reflect_type="odd"), np.ones(n) / n, "valid")


def _bolumler(m, en_az: int) -> list[tuple[int, int]]:
    """True'nun en az en_az boyunca sürdüğü [baş, son) aralıkları, en uzunu önde."""
    d = np.flatnonzero(np.diff(np.r_[0, np.asarray(m, int), 0]))
    return sorted(((int(a), int(b)) for a, b in zip(d[::2], d[1::2]) if b - a >= en_az), key=lambda s: s[0] - s[1])


def _govde(e: np.ndarray) -> np.ndarray:
    """Kare başına omuzdan kalçaya uzunluk, zamanda yumuşak: uzaktaki ve yakındaki kişi aynı ölçüyle ölçülsün."""
    g = np.hypot(*(e[:, OMUZ, :2].mean(1) - e[:, KALCA, :2].mean(1)).T)
    return np.maximum(duz(np.array([np.median(g[max(0, i - 6):i + 7]) for i in range(len(g))]), 9), 1.0)


def _inis(y: np.ndarray, govde: np.ndarray) -> np.ndarray:
    """Düşey konumun inip kalkması (aşağı artı): kameranın ve yolun yavaş kayması çıkarılmış."""
    return duz((y - duz(y, 21)) / govde, 3)


def _tepeler(x: np.ndarray) -> list[float]:
    """x'in belirgin tepeleri, kareden ince."""
    out = []
    for k in range(1, len(x) - 1):
        yan = x[max(0, k - 3):k + 4]
        if x[k] == yan.max() and x[k] > yan[0] and min(x[k] - x[max(0, k - 12):k + 1].min(), x[k] - x[k:k + 13].min()) >= BOY:
            egri = x[k - 1] - 2 * x[k] + x[k + 1]
            out.append(k + (float(np.clip((x[k - 1] - x[k + 1]) / 2 / egri, -0.5, 0.5)) if egri else 0.0))
    return out


def _sira(f: np.ndarray, govde: np.ndarray, an: np.ndarray, ara: float, gorunur: np.ndarray) -> tuple[int, float]:
    """(ayakları görünen vuruş sayısı, ayakların sıra değiştirdiği adımların payı). Yandan ve önden bakınca ayaklar basarken en açıktır;
    arkadan bakınca kalkan ayak iki basışın ortasında en yukarıdadır: ikisi de denenir."""
    say = sum(gorunur[max(0, int(round(t)) - 1):int(round(t)) + 2].all() for t in an)
    if say < 3:
        return say, 0.0
    i, d = np.arange(len(f)), (f[:, BILEK[0], :2] - f[:, BILEK[1], :2]) / govde[:, None]
    d = np.stack([np.interp(i, i[gorunur], d[gorunur, c]) for c in (0, 1)], 1)
    d = np.stack([duz(d[:, c], 3) - duz(d[:, c], int(round(2 * ara)) | 1) for c in (0, 1)], 1)
    p, pay = d @ np.linalg.svd(d[gorunur], full_matrices=False)[2][0], 0.0
    for kay in (0.0, 0.5):
        yer = [k for k in (int(round(t + kay * ara)) for t in an) if k < len(p) and gorunur[max(0, k - 1):k + 2].all()]
        cift = [(p[max(0, a - 1):a + 2].mean(), p[max(0, b - 1):b + 2].mean()) for a, b in zip(yer, yer[1:]) if b - a < 1.5 * ara]
        if len(cift) >= 2:
            pay = max(pay, float(np.mean([a * b < 0 and min(abs(a), abs(b)) > AYAK_BOY for a, b in cift])))
    return say, pay


def anlar(e: np.ndarray, boyut: tuple[int, int], kosu: bool = False) -> tuple[list[float], str]:
    """e: [kare, 17, (x, y, güven)], boyut: karenin (en, boy)'u -> (basma anları [sn], not). Emin olunmazsa boş liste ve nedeni."""
    en, boy = boyut
    x = e[:, OMUZ + KALCA, 0]
    kisi = (np.median(e[:, OMUZ + KALCA, 2], 1) > 0.5) & (x.min(1) > 0.01 * en) & (x.max(1) < 0.99 * en)
    neden = "kişi izlenemedi"
    for bas, son in _bolumler(kisi, 30):
        f, neden = e[bas:son], "düzenli inip kalkma yok" if neden == "kişi izlenemedi" else neden
        govde = _govde(f)
        w = [f[..., 2][:, j].mean(1) for j in (OMUZ, KALCA, YUZ)]
        parca = [(f[:, j, 1] * f[:, j, 2]).sum(1) / f[:, j, 2].sum(1) for j in (OMUZ, KALCA, YUZ)]
        beden = _inis(sum(a * b for a, b in zip(w, parca)) / sum(w), govde)
        gorunur = ((f[:, BILEK, 2] > 0.35) & (f[:, BILEK, 1] < 0.985 * boy)).all(1)
        for kosuyor in (True, False):
            t = np.array(_tepeler(-beden if kosuyor else beden))
            if len(t) < EN_AZ:
                continue
            ara = np.diff(t)
            orta = float(np.median(ara))
            if kosuyor != (orta / FPS < KOSU_SN[kosu]):
                continue
            if not ARALIK_SN[0] <= orta / FPS <= ARALIK_SN[1]:
                neden = f"beden {orta / FPS:.2f} sn'de bir inip kalkıyor"
                continue
            a, b = next(iter(_bolumler(np.abs(ara - orta) <= 0.35 * orta, 1)), (0, 0))
            t = t[a:b + 1]
            say, pay = _sira(f, govde, t, orta, gorunur)
            if say >= 3:
                olur, kanit = len(t) >= EN_AZ and pay >= AYAK_PAY, f"ayak sırası {pay:.2f}"
            else:
                s = slice(int(t[0]), int(t[-1]) + 1)
                ses = [_inis(y, govde)[s] for y in parca]
                birlik = float(min(np.corrcoef(ses[0], ses[1])[0, 1], np.corrcoef(ses[0], ses[2])[0, 1])) if len(t) > 2 else 0.0
                olur = len(t) >= EN_AZ_AYAKSIZ and birlik >= UYUM and np.std(np.diff(t)) <= SAPMA * np.mean(np.diff(t))
                kanit = f"ayak kadrajda değil, beden uyumu {birlik:.2f}"
            not_ = f"{'koşu' if kosuyor else 'yürüyüş'} {len(t)} vuruş, {kanit}"
            if olur:
                return [float((bas + k + KAY[kosuyor]) / FPS) for k in t if bas + k + KAY[kosuyor] >= 0], not_
            neden = not_
    return [], neden


_OLCULEN: dict[tuple, tuple] = {}
_SIRA = threading.Lock()            # arkada ölçülürken miks aynı klibi isterse bekler, ikinci kez ölçmez


def eklemler(klipler: list[str]) -> dict[str, tuple[np.ndarray, tuple[int, int]]]:
    """klip -> (eklemler, (en, boy)). Görsel ortamın python'unda ölçülür, o ortam yoksa boş döner; aynı klip bir kez ölçülür (öteki
    dildeki kurgu da kullanır)."""
    from otonom_uretim import GORSEL_ENV, HF_ORTAM

    py, kim = os.path.join(GORSEL_ENV, "bin/python"), {k: (k, os.stat(k).st_mtime_ns, os.stat(k).st_size) for k in klipler}
    with _SIRA:
        yeni = [k for k in kim if kim[k] not in _OLCULEN]
        if yeni and not os.path.exists(py):
            return {}
        if yeni:
            with tempfile.TemporaryDirectory() as d:
                Path(d, "is.json").write_text(json.dumps({"klipler": yeni}), encoding="utf-8")
                r = subprocess.run([py, os.path.abspath(__file__), "--is", f"{d}/is.json", "--sonuc", f"{d}/sonuc.npz"], capture_output=True, text=True, timeout=600,
                                   env={**os.environ, **HF_ORTAM, "HF_HUB_OFFLINE": "0", "TRANSFORMERS_OFFLINE": "0"})
                if r.returncode:
                    raise RuntimeError((r.stderr.strip().splitlines() or ["eklemler ölçülemedi"])[-1][:120])
                with np.load(f"{d}/sonuc.npz") as z:
                    for i, k in enumerate(yeni):
                        _OLCULEN[kim[k]] = (z[f"e{i}"], tuple(int(v) for v in z[f"b{i}"]))
        return {k: _OLCULEN[kim[k]] for k in kim}


def _kareler(klip: str) -> np.ndarray:
    boyut = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", klip],
                           capture_output=True, text=True, check=True).stdout.split()[0]
    en, boy = map(int, boyut.split("x")[:2])
    o = min(1.0, UZUN / max(en, boy))
    en, boy = (max(2, round(v * o / 2) * 2) for v in (en, boy))
    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", klip, "-vf", f"fps={FPS},scale={en}:{boy}:flags=area", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(ham, np.uint8).reshape(-1, boy, en, 3)


def _kutular(e: np.ndarray) -> np.ndarray | None:
    """Eklemleri saran, zamanda yumuşak 3:4 kutular (x, y, en, boy); kişi hiç bulunamadıysa None."""
    k = np.full((len(e), 4), np.nan)
    for i, f in enumerate(e):
        g = f[f[:, 2] > 0.35]
        if len(g) >= 4:
            k[i] = *g[:, :2].min(0), *g[:, :2].max(0)
    iyi, i = ~np.isnan(k[:, 0]), np.arange(len(e))
    if iyi.sum() < 3:
        return None
    for c in range(4):
        p = np.pad(np.interp(i, i[iyi], k[iyi, c]), 6, mode="edge")
        k[:, c] = np.convolve(np.pad([np.median(p[j:j + 13]) for j in i], 4, mode="edge"), np.ones(9) / 9, "valid")
    boy = 1.35 * np.maximum(k[:, 3] - k[:, 1], (k[:, 2] - k[:, 0]) / 0.75)
    return np.stack([(k[:, 0] + k[:, 2]) / 2 - 0.375 * boy, (k[:, 1] + k[:, 3]) / 2 - boy / 2, 0.75 * boy, boy], 1)


def _olcer(cihaz: str):
    """(kareler, kutular) -> [kare, 17, (x, y, güven)]. Eklem, ısı haritasının tepesi çevresindeki ağırlık merkezidir: ızgaradan ince."""
    import torch
    from transformers import VitPoseForPoseEstimation

    from otonom_denetci import POZ_MODEL, POZ_SURUM
    model = VitPoseForPoseEstimation.from_pretrained(POZ_MODEL, revision=POZ_SURUM).to(cihaz).eval()
    orta, yayilim = (torch.tensor(x, device=cihaz).view(1, 3, 1, 1) for x in ([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]))
    gy, gx = torch.meshgrid((torch.arange(256, device=cihaz) + 0.5) / 256, (torch.arange(192, device=cihaz) + 0.5) / 192, indexing="ij")

    @torch.inference_mode()
    def olc(kare: np.ndarray, kutu: np.ndarray) -> np.ndarray:
        out, (boy, en) = [], kare.shape[1:3]
        for i in range(0, len(kare), 16):
            t = torch.from_numpy(kare[i:i + 16].copy()).to(cihaz).permute(0, 3, 1, 2).float() / 255
            k = torch.tensor(kutu[i:i + 16], dtype=torch.float32, device=cihaz)[:, :, None, None]
            yer = torch.stack([(k[:, 0] + gx * k[:, 2]) / en * 2 - 1, (k[:, 1] + gy * k[:, 3]) / boy * 2 - 1], -1)
            girdi = (torch.nn.functional.grid_sample(t, yer, align_corners=False) - orta) / yayilim
            isi = model(pixel_values=girdi, dataset_index=torch.zeros(len(t), dtype=torch.long, device=cihaz)).heatmaps.float()
            satir, sutun = isi.shape[-2:]
            guven, tepe = isi.flatten(2).max(-1)
            y, x = torch.meshgrid(torch.arange(satir, device=cihaz), torch.arange(sutun, device=cihaz), indexing="ij")
            m = isi.clamp(min=0) * ((y - (tepe // sutun)[..., None, None]) ** 2 + (x - (tepe % sutun)[..., None, None]) ** 2 <= 6.5)
            m = m / (m.sum((-1, -2), keepdim=True) + 1e-9)
            e = torch.stack([((m * x).sum((-1, -2)) + 0.5) / sutun, ((m * y).sum((-1, -2)) + 0.5) / satir, guven], -1)
            e[..., :2] = k[:, :2, 0, 0][:, None] + e[..., :2] * k[:, 2:, 0, 0][:, None]
            out.append(e.cpu().numpy())
        return np.concatenate(out)

    return olc


def izle(klip: str, olc) -> tuple[np.ndarray, tuple[int, int]]:
    """Kişiyi önce bütün karede, sonra eklemlerinin çevresine daralan kutuda ölçer: ayrı bir insan bulucu yüklenmez."""
    kare = _kareler(klip)
    boy, en = kare.shape[1:3]
    b = max(boy, en / 0.75)
    kutu = np.tile([[en / 2 - 0.375 * b, boy / 2 - b / 2, 0.75 * b, b]], (len(kare), 1))
    for tur in range(3):
        e = olc(kare, kutu)
        kutu = _kutular(e) if tur < 2 else kutu
        if kutu is None:
            break
    return e.astype(np.float32), (en, boy)


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--is", dest="is_", required=True)
    a.add_argument("--sonuc", required=True)
    a = a.parse_args()
    import torch

    kart = torch.cuda.is_available() and torch.cuda.mem_get_info()[0] > 3e9     # kart 60 fps karelerini üretiyorsa ve doluysa işlemci yeter
    olc, out = _olcer("cuda" if kart else "cpu"), {}
    for i, klip in enumerate(json.loads(Path(a.is_).read_text(encoding="utf-8"))["klipler"]):
        out[f"e{i}"], out[f"b{i}"] = izle(klip, olc)
    np.savez(a.sonuc, **out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
