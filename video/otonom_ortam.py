"""Sahnenin yerine uyan ortam sesi (fırtına, dalga, dere, orman...), sözün ve müziğin altında.

Kayıtlar repodadır (video/ortam, hepsi CC0, kaynakları katalog.json'da). Seçim sahnenin KENDİ yerine bakar: başka yerde
geçen sahnede ("Inside ..." / "Elsewhere, ...") ana mekânın tarifi zaten yoktur. İçeride hava sesi boğuk ve kısıktır.
Emin olunmayan sahneye ses konmaz. Kahramanın tarifi ve görsel stil cümlesi eşleşmeye girmez."""
from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np

DIZIN = Path(__file__).resolve().parent / "ortam"
SOZ_DB, ARA_DB = -25.0, -17.0       # ortamın, sözün etkin seviyesine göre düzeyi: söz sürerken / boşlukta
IKINCI_DB, IC_DB = -5.0, -6.0       # aynı sahnedeki ikinci ses / içeriden duyulan hava
IC_KESIM_HZ = 500.0
GECIS_SN = 0.6                      # sahneler arası yumuşak geçiş (kesmenin iki yanına yayılır)

# Yağmayan yağmur, esmeyen fırtına: eşya adları, benzetmeler, bitmiş ya da olmayan hava, renk adları
_SAHTE = re.compile(
    r"\b(?:no|without|not|never|after(?: the| a)?|before(?: the| a)?)\s+(?:\w+\s+)?(?:thunder|rain|snow)?(?:storms?|rain|traffic|fire|flames|waves|birds?)\b"
    r"|\b(?:storm|rain|fire|thunder)[ -](?:lanterns?|lamps?|doors?|drains?|shutters?|barrels?|boots|coats?|gutters?|soaked|slicked|slick|washed|streaked|trucks?"
    r"|engines?|escapes?|extinguishers?|hydrants?|stations?)\b"
    r"|\b(?:solar|dust|sand|snow|magnetic|meteor|ice|fire)[ -]storms?\b|\brains? of \w+|\btraffic (?:lights?|cones?|signs?)\b|\bjungle gyms?\b|\blive[ -]?streams?\b"
    r"|\bstorms? of (?!rain|thunder|lightning)\w+|\blightning[ -](?:bugs?|fast|speed|quick)\b"
    r"|\b(?:sea|ocean|forest|river)[ -](?:of|green|blue|foam green|salt|glass|shells?)\b(?: \w+)?|\b(?:streams?|rivers?) of (?!water)\w+"
    r"|\b(?:beach balls?|river ?beds?|bird(?:house|cage|bath| house| cage| bath)s?|cave paintings?)\b"
    r"|\b(?:paintings?|pictures?|photos?|photographs?|posters?|models?|maps?|murals?|statues?|toys?) of [^.,;]+"
    r"|\b(?:like|as if) [^.,;]+", re.I)
_KELIME = {
    "sualti": r"underwater|undersea|sea ?floor|ocean floor|seabed|coral reefs?|beneath the (?:waves|surface of the (?:sea|ocean))",
    "firtina": r"thunder(?:storms?|claps?|clouds?|ing|s)?|lightning|storm(?:s|y)?|rainstorms?|hurricane|typhoon|tempest",
    "yagmur": r"rain(?:s|y|ing|fall|drops?)?|downpour|drizzl\w+",
    "dalga": r"sea|seas|ocean|seaside|seashore|shoreline|surf|beach|harbou?r|coast|coastal|tidal waves?|(?:crashing|massive|giant|huge|towering) waves?",
    "dere": r"rivers?|(?:a|the|mountain|forest|rushing|babbling|shallow|narrow|small|clear) (?:\w+ )?stream|creek|brook|waterfalls?|rapids",
    "magara": r"caves?|caverns?|dungeons?|catacombs?|sewers?",
    "trafik": r"traffic|highway|freeway|taxis?|downtown|busy (?:\w+ )?(?:street|avenue|road)s?",
    "ates": r"campfires?|bonfires?|fireplaces?|hearth|(?:crackling|roaring) (?:fire|flames)",
    "kus": r"(?:rain)?forests?|woods|woodlands?|jungle|meadows?|birdsong|(?:singing|chirping) birds?",
    "gece": r"crickets",
}
_KELIME = {ad: re.compile(rf"\b(?:{k})\b", re.I) for ad, k in _KELIME.items()}
_GECE = re.compile(r"\b(?:night|midnight|moonlit|moonlight|nighttime)\b", re.I)
_ACIK = re.compile(r"\b(?:clear|cloudless|sunny|bright blue) (?:\w+ )?sk(?:y|ies)\b|\bbright sun(?:ny|light|shine)?\b|\bsunny\b", re.I)
_KIS = re.compile(r"\b(?:snow\w*|winter\w*|frozen|icy|blizzard)\b", re.I)
_IC = re.compile(r"\b(?:\w*rooms?|indoors?|interior|attic|basement|cellar|kitchen|library|laboratory|cabin|cockpit|workshop|museum|temple|hall|hallway"
                 r"|corridor|office|bakery|factory|hospital|apartment|spaceship|spacecraft|submarine|warehouse|theat(?:er|re)|church|prison|cell)\b", re.I)
_KAHRAMAN = re.compile(r"\b(?:he|she|they|his|her|him|their)\b|^its?\b", re.I)
_HAVA, _MEKAN = ("firtina", "yagmur"), ("dalga", "dere", "magara", "trafik", "ates", "kus", "gece")
_ICERIDE_NET = {"ates", "magara", "sualti"}         # sesin kendisi içeride


def sahne_sesleri(yer: str, eylem: str = "") -> list[tuple[str, bool, float]]:
    """[(kayıt, boğuk mu, ek dB)], en çok iki ses. yer: sahnenin geçtiği yerin tarifi, eylem: o sahnede olan."""
    metin = _SAHTE.sub(" ", f"{yer} . {eylem}")
    var = {ad for ad, k in _KELIME.items() if k.search(metin)}
    if _ACIK.search(yer):                           # açık havada "thunder" bir benzetme ya da ayak sesidir
        var -= set(_HAVA)
    if "sualti" in var:
        return [("sualti", False, 0.0)]
    if "kus" in var and _GECE.search(metin):        # gece ormanında kuş değil böcek öter
        var = var - {"kus"} | {"gece"}
    if _KIS.search(metin) or var & set(_HAVA):      # karda ve yağmurda ikisi de susar
        var -= {"kus", "gece"}
    icerde = bool(re.match(r"\s*Inside\b", yer) or (not re.match(r"\s*Elsewhere\b", yer) and _IC.search(yer.split(",")[0])))
    sec = [next((a for a in _HAVA if a in var), None), next((a for a in _MEKAN if a in var), None)]
    if icerde:                                      # önce odanın kendi sesi
        sec.sort(key=lambda a: a not in _ICERIDE_NET)
    return [(a, icerde and a not in _ICERIDE_NET, IKINCI_DB * i + (IC_DB if icerde and a not in _ICERIDE_NET else 0.0))
            for i, a in enumerate(x for x in sec if x)]


def plan(parca_promptlari: list[str]) -> list[list[tuple[str, bool, float]]]:
    """Parça başına ortam sesleri. Prompt düzeni: "kahraman. dünya ya da yer. sahne. stil." """
    from otonom_kareler import yerlere_ayir

    sahneler = list(dict.fromkeys(parca_promptlari))
    kahraman, bas, ozel, _, yerler = yerlere_ayir(sahneler)
    if not kahraman:                                # tek sahnede kahraman, yer ve stil birbirinden ayrılamaz
        return [[] for _ in parca_promptlari]
    dunya = bas[len(kahraman):].strip()
    if not dunya:                                   # hiç yer değişmediyse dünya tarifi ortak başta, kahramanın ardındadır
        c = re.split(r"(?<=[.!?])\s+", bas)[1:]
        while c and _KAHRAMAN.search(c[0]):
            c.pop(0)
        dunya = " ".join(c)
    bul = {s: sahne_sesleri(y or dunya, o) for s, y, o in zip(sahneler, yerler, ozel)}
    # Hava filmin ortak havasıdır: bir sahnede gök gürlüyorsa öteki yağmurlu sahneler de aynı fırtınadadır
    if any(x[0] == "firtina" for v in bul.values() for x in v):
        bul = {s: [("firtina", *x[1:]) if x[0] == "yagmur" else x for x in v] for s, v in bul.items()}
    return [bul[p] for p in parca_promptlari]


def _bogukla(x: np.ndarray, sr: int) -> np.ndarray:
    f = np.fft.rfftfreq(len(x), 1 / sr)
    return np.fft.irfft(np.fft.rfft(x) / np.sqrt(1 + (f / IC_KESIM_HZ) ** 4), len(x)).astype(np.float32)


def iz(ses: np.ndarray, sahneler: list[list[tuple[str, bool, float]]], baslar: list[float], sr: int, oku, tohum: int = 0) -> np.ndarray:
    """Ortam katmanı, `ses` uzunluğunda. Aynı ses süren sahnelerde kayıt kesilmeden akar; yalnız düzeyi değişir."""
    import sfx_miks as sm

    n = len(ses)
    katalog = {k["tur"]: k for k in json.loads((DIZIN / "katalog.json").read_text(encoding="utf-8"))}
    aktif, adim = sm.konusma_zarfi(ses)
    ref = sm.rms(ses[:len(aktif) * adim].reshape(len(aktif), adim)[aktif]) if aktif.any() else 0.1
    t = np.arange(0, n + sr // 100, sr // 100)      # düzey eğrisi 10 ms'lik adımlarla kurulur
    cikti = np.zeros(n, np.float32)
    kenarlar = [*baslar, n / sr + 1]
    for ad, boguk in dict.fromkeys((a, b) for s in sahneler for a, b, _ in s):
        if katalog[ad]["lisans"] != "CC0-1.0":
            raise ValueError(f"{ad}: lisans {katalog[ad]['lisans']}")
        duzey = np.zeros(len(t))
        for s, x, y in zip(sahneler, kenarlar, kenarlar[1:]):
            db = next((d for a, b, d in s if (a, b) == (ad, boguk)), None)
            if db is not None:
                duzey[(t >= x * sr) & (t < y * sr)] = 10 ** (db / 20)
        k = int(GECIS_SN * 100)
        duzey = np.convolve(np.pad(duzey, k, mode="edge"), np.hanning(k + 2)[1:-1] / np.hanning(k + 2).sum(), "same")[k:-k]
        ham = oku(str(DIZIN / katalog[ad]["dosya"]))
        kay = tohum % 7 * sr                        # her video kaydın başka yerinden başlar
        ham = sm.dongu(ham, n + kay)[kay:]
        if boguk:
            seviye = sm.rms(ham)
            ham = _bogukla(ham, sr)
            ham = ham * np.float32(min(4.0, seviye / (sm.rms(ham) + 1e-9)))
        ham = ham * np.float32(ref * 10 ** (ARA_DB / 20) / (sm.rms(ham) + 1e-9))
        cikti += ham * np.interp(np.arange(n), t, duzey).astype(np.float32)
    cikti *= sm.ducking_kazanci(ses, n, azalt_db=SOZ_DB - ARA_DB, atak=0.08, tutma=0.25, birakma=0.6)
    g = min(n, int(0.4 * sr))
    f = min(n, int(1.0 * sr))
    cikti[:g] *= np.linspace(0, 1, g, dtype=np.float32)
    cikti[n - f:] *= np.linspace(1, 0, f, dtype=np.float32)
    return cikti
