"""Mert Engine — altyazı kelimelerini sesin kendisine hizalar: her kelime ekranda söylendiği anda yanar.

Metin zaten bilindiği için ses yazıya çevrilmez; Türkçe harf modeli (Apache 2.0) sesin her 20 ms'sinde hangi harfin duyulduğunu
söyler, bilinen harfler o sese sırayla oturtulur (CTC zorlamalı hizalama). Yayındaki dört videoda (215 kelime) harf uzunluğuna
göre dağıtma en kötü 0,21 sn şaşıyordu. Görsel modelin ortamında (transformers) çalışır:

  python otonom_hizala.py --is is.json --sonuc sonuc.json      # is: {"satirlar": [{"wav", "metin"}]}
sonuc: her satır için [[başlangıç, bitiş], ...] (kelime başına, satırın kendi sesinde sn) ya da güvenilmezse null.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess

import numpy as np

MODEL, SURUM = "mpoyraz/wav2vec2-xls-r-300m-cv8-turkish", "bdd0bb878d8bf59509611631e334eb073ba57773"
SR = 16000
ONCE = .06              # model harfi, ses başladıktan en çok bu kadar sonra tanır; yazı sesten geç kalmasın
GUVEN = .5              # satırın ortalama harf olasılığı bunun altındaysa metin ile ses tutmuyordur
BIRLER = "sıfır bir iki üç dört beş altı yedi sekiz dokuz".split()
ONLAR = ["", *"on yirmi otuz kırk elli altmış yetmiş seksen doksan".split()]
YABANCI = str.maketrans({"w": "v", "q": "k", "x": "ks", "â": "a", "î": "i", "û": "u", "é": "e"})
SEMBOL = {"%": "yüzde", "₺": "lira", "$": "dolar", "€": "avro", "&": "ve", "+": "artı"}


def sayi_oku(n: int) -> str:
    if n < 10:
        return BIRLER[n]
    out = []
    for deger, ad in ((10 ** 9, "milyar"), (10 ** 6, "milyon"), (1000, "bin"), (100, "yüz")):
        if n >= deger:
            kat, n = divmod(n, deger)
            out += ([] if kat == 1 and deger <= 1000 else [sayi_oku(kat)]) + [ad]
    return " ".join([*out, ONLAR[n // 10], BIRLER[n % 10] if n % 10 else ""]).strip()


def okunus(kelime: str) -> str:
    """Kelimenin söylenen harfleri: "28.000" -> "yirmisekizbin", "TL’ye" -> "teleye"."""
    k = re.sub(r"(?<=\d)\.(?=\d{3}(?!\d))", "", kelime)
    k = re.sub(r"\bTL\b", "tele", k)
    k = re.sub(r"\d{1,12}", lambda m: sayi_oku(int(m[0])), k)
    k = "".join(SEMBOL.get(c, c) for c in k).replace("I", "ı").replace("İ", "i").lower().translate(YABANCI)
    return re.sub(r"[^a-zçğıöşü]", "", k)


def oturt(olasilik: np.ndarray, harfler: list[int], bos: int) -> tuple[np.ndarray, np.ndarray] | None:
    """Log olasılıklardan (kare x harf) en olası yol: her harfin ilk ve son karesi. Ses harflere yetmiyorsa None."""
    yol = [bos]
    for h in harfler:
        yol += [h, bos]
    yol = np.array(yol)
    t, s = len(olasilik), len(yol)
    if not harfler or t < len(harfler) + sum(a == b for a, b in zip(harfler, harfler[1:])):
        return None
    skor = np.full(s, -np.inf)
    skor[:2] = olasilik[0, yol[:2]]
    geri = np.zeros((t, s), np.int8)
    atla = np.zeros(s, bool)
    atla[3::2] = yol[3::2] != yol[1:-2:2]       # aynı iki harfin arasındaki boşluk atlanamaz
    for i in range(1, t):
        aday = np.stack([skor, np.r_[-np.inf, skor[:-1]], np.where(atla, np.r_[-np.inf, -np.inf, skor[:-2]], -np.inf)])
        geri[i] = aday.argmax(0)
        skor = aday.max(0) + olasilik[i, yol]
    j = s - 1 if skor[-1] >= skor[-2] else s - 2
    if not np.isfinite(skor[j]):
        return None
    durum = np.empty(t, int)
    for i in range(t - 1, -1, -1):
        durum[i] = j
        j -= int(geri[i, j])
    ilk = np.array([np.flatnonzero(durum == 2 * n + 1)[[0, -1]] for n in range(len(harfler))])
    return ilk[:, 0], ilk[:, 1]


def kelime_anlari(olasilik: np.ndarray, metin: str, sozluk: dict[str, int], bos: int, adim: float) -> list[list[float]] | None:
    """Metnin her kelimesinin [başlangıç, bitiş] anı (sn). Okunmayan simge kendinden önceki kelimenin bitişine yazılır."""
    kelimeler, harfler, kimin = metin.split(), [], []
    ara = sozluk.get("|")
    for i, k in enumerate(kelimeler):
        yeni = [sozluk[c] for c in okunus(k) if c in sozluk]
        if yeni and harfler and ara is not None:
            harfler.append(ara)
            kimin.append(-1)
        harfler += yeni
        kimin += [i] * len(yeni)
    yer = oturt(olasilik, harfler, bos)
    if yer is None:
        return None
    guven = np.mean([np.exp(olasilik[a:b + 1, h].max()) for a, b, h, k in zip(*yer, harfler, kimin) if k >= 0])
    if guven < GUVEN:
        return None
    out, son = [], 0.0
    for i in range(len(kelimeler)):
        ait = [n for n, k in enumerate(kimin) if k == i]
        bas = max(son, float(yer[0][ait[0]] * adim) - ONCE) if ait else son
        son = max(bas, float((yer[1][ait[-1]] + 1) * adim)) if ait else son
        out.append([round(bas, 3), round(son, 3)])
        son = bas if not ait else max(bas, son - ONCE)      # sonraki kelime de aynı pay kadar öne alınır
    return out


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--is", dest="is_", required=True)
    a.add_argument("--sonuc", required=True)
    a = a.parse_args()
    import torch
    from huggingface_hub import hf_hub_download, snapshot_download
    from transformers import Wav2Vec2ForCTC

    dosyalar = ["config.json", "vocab.json", "pytorch_model.bin"]
    try:
        yol = snapshot_download(MODEL, revision=SURUM, allow_patterns=dosyalar, local_files_only=True)
        if not all(os.path.isfile(os.path.join(yol, d)) for d in dosyalar):
            raise FileNotFoundError(MODEL)
    except FileNotFoundError:           # LocalEntryNotFoundError da budur; ilk işte ~1,3 GB iner, ağ diskinde kalır
        yol = os.path.dirname([hf_hub_download(MODEL, d, revision=SURUM) for d in dosyalar][-1])
    with open(os.path.join(yol, "vocab.json"), encoding="utf-8") as f:
        sozluk = json.load(f)
    model = Wav2Vec2ForCTC.from_pretrained(yol).eval()
    with open(a.is_, encoding="utf-8") as f:
        satirlar = json.load(f)["satirlar"]
    out = []
    for s in satirlar:
        ham = subprocess.run(["ffmpeg", "-v", "error", "-i", s["wav"], "-f", "f32le", "-ar", str(SR), "-ac", "1", "-"], capture_output=True, check=True).stdout
        x = np.frombuffer(ham, np.float32)
        x = (x - x.mean()) / (x.std() + 1e-7)
        with torch.inference_mode():
            p = model(torch.from_numpy(x)[None]).logits[0].log_softmax(-1).numpy()
        out.append(kelime_anlari(p, s["metin"], sozluk, model.config.pad_token_id, len(x) / SR / len(p)))
    with open(a.sonuc, "w", encoding="utf-8") as f:
        json.dump(out, f)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
