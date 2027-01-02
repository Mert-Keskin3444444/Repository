"""Ayak sesi: görüntünün modeli (Kandinsky) parçayla birlikte ses de üretir. O ses mono ve boğuktur, videoya girmez; ama koşan ya da
yürüyen insanda ayağın yere bastığı anları görüntüyle bir iki kare içinde doğru gösterir (24 ve 25 Aralık 2026 ölçümü). Burada yalnız o
anlar okunur ve yerlerine zemine uyan gerçek adım kayıtları konur (video/ortam/ayak, kaynakları katalog.json'da).

Üç şart birden aranır: metinde yürüyen ya da koşan bir insan, seste düzenli vuruşlar ve vuruşların görüntüdeki bedenin inip kalkmasıyla
aynı anda gelmesi. Biri yoksa ya da zeminin kaydı yoksa ses konmaz: yanlış ses, sessizlikten kötüdür."""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

import numpy as np

DIZIN = Path(__file__).resolve().parent / "ortam" / "ayak"
HUCRE_SN, VURUS_SN, HUCRE_RMS = 0.5, 0.04, 0.04     # kayıt dosyası: her adım yarım saniyelik hücrede, vuruşu 0,04. sn'de, ortanca adımın en güçlü 50 ms'si bu düzeyde
SOZ_DB, ARA_DB = -18.0, -9.0                        # adımın, sözün etkin seviyesine göre düzeyi: söz sürerken / boşlukta
EN_AZ_VURUS, ARALIK_SN = 5, (0.2, 0.75)             # koşu 0,25-0,4 sn, yürüyüş 0,45-0,7 sn
YURUYUS_SN = 0.38                                   # yürüyen insanın adımları bundan sık gelmez: daha sıkı vuruş, yanındaki atın, eşeğin ya da köpeğindir
# Vuruşların görüntüdeki sallantıya kilidi (1: hepsi aynı evrede). Koşan adamın kendi sesi 0,92; aynı ses başka üç klipte 0,04, 0,10 ve
# 0,62; 8 anlatıcının 240 parçasından 2640 denemede birkaç rastlantı
UYUM = 0.8
_YURU = (r"(?:walks?|wades?|strides?|marche?s?|paces?|strolls?|trudges?|hurries|hurry|wanders?|sprints?|jogs?|runs?)\b(?!\s+(?:the|an?|his|her|their)\s+(?:hand|finger|eye)s?\b)"
         r"|steps?\s+(?:\w+ly\s+)?(?:across|along|through|down|up|towards?)\b"
         r"|(?:leads?|leading)\s+(?:the|an?|his|her|their)\s+(?:[\w-]+\s+){0,3}(?:donkey|mule|goat|horse|mare|stallion|pony|foal|camel|cow|ox|calf|sheep|lamb|dog|boy|girl|child)\b[^.;]*?\b(?:across|along|through|down|up|towards?|over|out of|past|into)\b"      # yularından tutup götüren de yürür
         r"|(?:climbs?|ascends?|descends?)\s+(?:up\s+|down\s+)?(?:the|an?|this|that)\s+(?:(?!(?:of|to|in|on|at|by|and|or|with|from|above|over|onto|into|out|beside|near|behind|along|across|beneath|under|toward|towards|between|against)\b)[\w-]+,?\s+){0,4}(?:slopes?|hills?|hillside|streets?|lanes?|alley(?:way)?s?|roads?|paths?|trails?|ramps?)\b(?!\s+(?:walls?|lamps?|signs?|lights?|fences?|trees?)\b)"
         r"|(?:climbs?|ascends?|descends?)\b[^.,]*\b(?:stairs|steps|staircase|stairway)\b|(?:is|are|keeps?|starts?)\s+(?:\w+ly\s+)?(?:walking|striding|marching|trudging|pacing)\b")
# Ayak sesi duyulmayan ya da başka duyulan yerler
_YOK = re.compile(r"\b(?:ice|icy|frozen|mud\w*|swamp\w*|marsh\w*|bog|metal|steel|iron|grat(?:e|ing)s?|carpet\w*|rugs?|glass|(?:ankle|shin|knee|thigh|hip|waist|chest)[- ]deep|flood ?waters?|(?:rising|rushing|surging) water"
                  r"|shallows|surf|puddles?|flooded|underwater|seabed|barefoot|bare feet|spacewalk\w*|moon|lunar|mars|zero gravity)\b", re.I)
_MALZEME = {"kar": r"snow\w*",
            "cakil": r"gravel|pebbles?|shingle|rubble|debris|scree",
            "orman": r"(?:fallen |dry |dead )?leaves|undergrowth|twigs|grass\w*|dirt|soil|earthen",
            "ahsap": r"wood(?:en)?(?! (?:door|table|chair|box|crate|bench|sign)s?\b)|timber|planks?|floorboards?|boardwalks?",
            "kum": r"sand|sandy",
            "tas": r"stone|granite|limestone|slate|slabs?|cobble\w*|concrete|asphalt|pavement|sidewalks?|brick|marble|tile[sd]?|flagstones?"}
_MEKAN = {"ahsap": r"piers?|docks?|jett(?:y|ies)|decks?|cabin|attic|barn",
          "kum": r"beach(?:es)?|dunes?|deserts?",
          "orman": r"meadows?|fields?|forests?|woods|jungle|trails?|gardens?|parks?|hills?(?:ide)?",
          "tas": r"streets?|roads?|alleys?|quays?|corridors?|hallways?|halls?|stations?|platforms?|plaza|squares?|rooftops?|tunnels?|stairs|staircase|stairway|steps|castle|temple|museum"
                 r"|lobby|factory|hospital|warehouse|bridges?|courtyards?|lighthouse|cathedral|church|garage|market\w*"}

# Ayağın altında olan söylenmişse zemin odur: "walks along the platform. Snow crunches under his shoes"
_ALTINDA = re.compile(r"[^.;]*\b(?:under|beneath|around|against|on) (?:his|her|their) (?:[\w-]+ )?(?:feet|shoes|boots|sneakers|soles|heels|footsteps|steps)\b", re.I)
_KARLI = re.compile(r"\b(?:snowy|snow-?covered|snowbound|snow-?capped|(?:deep|fresh|thick) snow|(?:covered|buried|blanketed) (?:in|with|by) (?:[\w-]+ )?snow)\b", re.I)
_ICERI = re.compile(r"\b(?:inside|interior|indoors?|\w*room|hall|hallway|corridor|cabin|house|station hall|tunnel|stairwell|stairs|staircase|castle|church|museum|hospital|factory|warehouse)\b", re.I)
_DOSEME = re.compile(r"\b([\w-]+)(?: [\w-]+)? (?:floors?|flooring|floorboards?)\b", re.I)
# Ayak suya giriyor: bileğe ya da dize kadar su, su birikintisi, her adımda sıçrayan su. Daha derinde adım duyulmaz; çamurun ve buzun kaydı yok
_ADIM = r"(?:steps?|footsteps?|footfalls?|strides?|feet|foot|shoes|boots|sneakers|soles|heels)"
_SULU = re.compile(rf"\b(?:ankle|shin|calf|knee)[- ](?:deep|high) (?:in |into |through )?(?:the |a )?(?:[\w-]+ ){{0,3}}water\b|\bwater (?:\w+ )?(?:ankle|shin|calf|knee)[- ](?:deep|high)\b"
                   rf"|\bwad(?:es?|ing) (?:\w+ly )?(?:through|across|into) (?:the |a )?(?:[\w-]+ ){{0,3}}(?:water|stream|river|brook|creek|shallows)\b"
                   rf"|\b(?:through|across|into|in) (?:the |a |every )?(?:[\w-]+ ){{0,2}}puddles?\b|\bpuddles? splash\w*"
                   rf"|\bsplash\w*\b[^.;]*\b(?:each|every|his|her|their|the) (?:[\w-]+ )?{_ADIM}\b|\b{_ADIM} (?:\w+ly )?splash\w*", re.I)
_SUSUZ = re.compile(r"\b(?:thigh|hip|waist|chest|shoulder|neck)[- ](?:deep|high)\b|\bto (?:the|his|her|their) (?:thighs?|hips?|waist|chest|shoulders?|neck)\b|\b(?:mud\w*|ice|icy|frozen|snow\w*)\b|\b(?:rain\w*|drops?|droplets?|waves?|paint|blood|oil|ink|milk|butter) (?:[\w-]+ )?splash\w*", re.I)
# Yürüse de ayağı yere basmayan kahraman
_AYAKSIZ = re.compile(r"\b(?:serpent|snake|mermaid|merman|centaur|ghost|spectre|specter|hologram|fish tail|tail fin|hoo(?:f|ves|fed))\b(?! (?:tattoo|skin|print|pendant|ring|brooch|bracelet|necklace))", re.I)


def _bul(sozluk: dict[str, str], metin: str) -> tuple[str, str] | None:
    """Metinde en önce geçen (zemin, söz)."""
    bulunan = [(m.start(), ad, m[0]) for ad, k in sozluk.items() if (m := re.search(rf"\b(?:{k})\b", metin, re.I))]
    return min(bulunan)[1:] if bulunan else None


def zemin(eylem: str, yer: str) -> str | None:
    """Ayağın bastığı zemin: önce eylemin ilk cümlesi, sonra tamamı, sonra yerin tarifi. Malzeme sözü mekân adından önce gelir;
    eylemde yalnız adı geçen mekânın malzemesi yer tarifinden okunur ("runs down the pier" + "a narrow stone pier")."""
    if _SULU.search(eylem) and not _SUSUZ.search(f"{eylem} {yer}"):
        return "su"
    if re.search(r"\bwad(?:es?|ing)\b", eylem, re.I):       # derin suda ayak yere vurmaz
        return None
    if m := _ALTINDA.search(eylem):
        if _YOK.search(m[0]):
            return None
        if b := _bul(_MALZEME, m[0]):
            return b[0]
    for metin in (re.split(r"(?<=[.!?])\s", eylem)[0], eylem, yer):
        if _YOK.search(metin):
            return None
        if b := _bul(_MALZEME, metin):
            return b[0]
        if b := _bul(_MEKAN, metin):
            tarif = re.search(rf"[^,.;]*\b{re.escape(b[1])}\b", yer, re.I)
            if tarif and _YOK.search(tarif[0]):
                return None
            if tarif and (m := _bul(_MALZEME, tarif[0])):
                return m[0]
            if _KARLI.search(yer) and not _ICERI.search(b[1]) and not _ICERI.search(re.split(r"[,.]", yer)[0]):
                return "kar"
            if _ICERI.search(b[1]) and (dos := _DOSEME.search(yer)):      # koridorun döşemesi yer tarifinde ayrı yazar: "hallway at night, a dusty wooden floor"
                return None if _YOK.search(dos[0]) else (_bul(_MALZEME, dos[0]) or b)[0]
            return b[0]
    return None


def zeminler(parca_promptlari: list[str]) -> list[str | None]:
    """Parça başına zemin; parçada yürüyen ya da koşan insan yoksa ya da zeminin kaydı yoksa None."""
    return [z for z, _ in _yuruyenler(parca_promptlari)]


def _yuruyenler(parca_promptlari: list[str]) -> list[tuple[str | None, bool]]:
    """Parça başına (zemin, koşuyor mu)."""
    import otonom_hareket
    import otonom_render as render
    from otonom_ortam import dunya_tarifi

    sahneler = list(dict.fromkeys(parca_promptlari))
    kahraman, bas, ozel, _, yerler = otonom_hareket.sahneleri_ayir(sahneler)
    if not kahraman or _AYAKSIZ.search(re.split(r"(?<=[.!?])\s+", kahraman)[0]):
        return [(None, False)] * len(parca_promptlari)
    kayitli = {k["tur"] for k in _katalog()}
    metin, dunya = otonom_hareket.hareket_metni(sahneler), dunya_tarifi(kahraman, bas)
    kosu = {s: render.insan_yapiyor(metin[s], rf"{render._KOSU}|hurr(?:y|ies)\b") for s in sahneler}
    bul = {s: zemin(o[len(y):].strip(), y or dunya) if kosu[s] or render.insan_yapiyor(metin[s], _YURU) else None for s, o, y in zip(sahneler, ozel, yerler)}
    return [(bul[p] if bul[p] in kayitli else None, kosu[p]) for p in parca_promptlari]


def _katalog() -> list[dict]:
    return json.loads((DIZIN / "katalog.json").read_text(encoding="utf-8"))


def vuruslar(x: np.ndarray, sr: int) -> list[float]:
    """Sesteki düzenli vuruşların anları. Düzenli değilse boş: kapı, yağmur ve konuşma adım sayılmaz."""
    h = sr // 100
    e = np.abs(x[:len(x) // h * h]).reshape(-1, h).max(1) if len(x) >= h else np.zeros(0)
    if not e.any():
        return []
    taban, an = float(np.median(e)), []
    for k in range(1, len(e) - 1):
        if e[k] > 3 * taban and e[k] == e[max(0, k - 12):k + 13].max():
            bas = max(0, k - 4)
            an.append((bas + int(np.argmax(e[bas:k + 1] >= 0.5 * e[k]))) / 100)
    if len(an) < EN_AZ_VURUS:
        return []
    ara = np.diff(an)
    orta = float(np.median(ara))
    if not ARALIK_SN[0] <= orta <= ARALIK_SN[1]:
        return []
    tek, cift = np.abs(ara - orta) <= 0.3 * orta, np.abs(ara - 2 * orta) <= 0.3 * orta
    bolum, bolumler = [0], []                       # düzenin sürdüğü bölümler: adam durunca vuruşlar da biter
    for i, iyi in enumerate(tek | cift, 1):
        if not iyi:
            bolumler.append(bolum)
            bolum = []
        bolum.append(i)
    out = []
    for b in [*bolumler, bolum]:
        if len(b) >= EN_AZ_VURUS:
            for i in b:
                out.append(an[i])
                if i != b[-1] and cift[i]:          # arada kısık kalmış bir adım: atlanırsa topallıyor gibi duyulur
                    out.append(float(an[i] + ara[i] / 2))
    return out


def sallanti(klip: str, fps: int = 24) -> np.ndarray:
    """Görüntünün orta bölgesinin kareden kareye düşey hızı: adım atan bedenin (ya da onu izleyen kameranın) inip kalkması."""
    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", klip, "-vf", f"fps={fps},scale=144:144:flags=area,gblur=sigma=2", "-pix_fmt", "gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    k = np.frombuffer(ham, np.uint8).reshape(-1, 144, 144)[:, 24:-24, 28:-28].astype(np.float32)
    gy, gx = np.gradient((k[1:] + k[:-1]) / 2, axis=(1, 2))
    t = np.diff(k, axis=0)
    xx, xy, yy, xt, yt = ((a * b).sum((1, 2)) for a, b in ((gx, gx), (gx, gy), (gy, gy), (gx, t), (gy, t)))
    return np.r_[0.0, (xy * xt - xx * yt) / (xx * yy - xy ** 2 + 1e-3)]


def uyum(v: np.ndarray, an: list[float], fps: int = 24) -> float:
    """Vuruşlar sallantının hep aynı evresinde mi geliyor? 0: ilgisiz, 1: hepsi aynı evrede. Yavaş sallanan kare az sayılır."""
    if len(v) < 2 * fps or not np.any(v):
        return 0.0
    n = 16 * len(v)
    f = np.fft.fftfreq(n, 1 / fps)
    guc = np.abs(np.fft.fft((v - v.mean()) * np.hanning(len(v)), n)) * ((f >= 1.2) & (f <= 4.5))
    f0 = f[int(np.argmax(guc))]
    V = np.fft.fft(v - v.mean(), n) * ((f >= 0.6 * f0) & (f <= 1.7 * f0))
    z = 2 * np.fft.ifft(V)[:len(v)]
    t = (np.arange(len(v)) - 0.5) / fps             # hız iki karenin ortasına aittir
    a = np.array([x for x in an if x < t[-1]])
    if not len(a):
        return 0.0
    g = np.interp(a, t, z.real) + 1j * np.interp(a, t, z.imag)
    w = np.minimum(np.abs(g), np.median(np.abs(z)))
    return float(abs((w * np.exp(1j * np.angle(g))).sum()) / (w.sum() + 1e-9))


def adimlar(parca_promptlari: list[str], klipler: list[str], uzatma: float, parca_sn: float, oku) -> tuple[list[tuple[float, str]], str]:
    """([(videodaki an, zemin)], not). klipler: parça başına görüntü. Kandinsky klibinde an önce modelin sesinden (<klip>.ses.wav) okunur;
    ses yoksa (Cosmos3) ya da emin olunmazsa yalnız görüntüden (otonom_adim_goz) bulunur. oku(yol) -> (örnekler, hız). Not, konan ve elenen
    sahneleri ölçüsüyle yazar."""
    bulunan, notlar, bakilacak = {}, {}, []
    for i, ((z, kosu), klip) in enumerate(zip(_yuruyenler(parca_promptlari), klipler)):
        if not z:
            continue
        an, neden = [], "klibin sesi yok"
        if Path(klip + ".ses.wav").is_file():
            an = [t for t in vuruslar(*oku(klip + ".ses.wav")) if t < parca_sn - 0.05]
            neden = "vuruş yok"
        if an and not kosu and (ara := float(np.median(np.diff(an)))) < YURUYUS_SN:
            an, neden = [], f"vuruş {ara:.2f} sn'de bir, yürüyüş değil"
        elif an and (u := uyum(sallanti(klip), an)) < UYUM:
            an, neden = [], f"uyum {u:.2f}"
        elif an:
            notlar[i] = f"{z} {len(an)} adım uyum {u:.2f}"
        if an:
            bulunan[i] = an, z
        else:
            bakilacak.append((i, z, kosu, klip))
            notlar[i] = f"yok ({neden})"
    if bakilacak:
        import otonom_adim_goz as goz
        try:
            eklem, hata = goz.eklemler([k for *_, k in bakilacak]), ""
        except Exception as exc:                    # kart doluysa ya da klip açılmazsa öteki sahnelerin adımı kalsın
            eklem, hata = {}, f"{type(exc).__name__}: {str(exc)[:80]}"
        for i, z, kosu, klip in bakilacak:
            an, gordu = goz.anlar(*eklem[klip], kosu) if klip in eklem else ([], hata)
            if an := [t for t in an if t < parca_sn - 0.05]:
                bulunan[i], notlar[i] = (an, z), f"{z} {len(an)} adım görüntüden ({gordu})"
            elif gordu:
                notlar[i] = f"{notlar[i][:-1]}, görüntü: {gordu})"
            elif not Path(klip + ".ses.wav").is_file():
                del notlar[i]                       # ne ses var ne görsel ortam: ölçülmedi
    return ([((i * parca_sn + t) * uzatma, z) for i, (an, z) in sorted(bulunan.items()) for t in an],
            "; ".join(f"{i + 1}. sahne {n}" for i, n in sorted(notlar.items())))


def onden_olc(parca_promptlari: list[str], klipler: list[str], parca_sn: float) -> None:
    """Miks beklemesin diye yürüyen insanı arkada, kart 60 fps karelerini üretirken ölçer; sonuç bellekte kalır (otonom_adim_goz.eklemler)."""
    import muzik_kutuphanesi as mk
    try:
        adimlar(parca_promptlari, klipler, 1.0, parca_sn, lambda yol: (mk.oku(yol), mk.SR))
    except Exception as exc:                        # miks aynı ölçümü yeniden dener ve nedenini nota yazar
        print(f"[ayak] önden ölçülemedi: {type(exc).__name__}: {str(exc)[:160]}", flush=True)


def iz(ses: np.ndarray, adim: list[tuple[float, str]], sr: int, oku, tohum: int = 0) -> np.ndarray:
    """Mono adım katmanı [n, 1]. Adımlar kayıttaki sırayla ve düzeyle çalar: karıştırılınca ya da eşitlenince sağ sol ayak düzeni bozuluyor,
    dinleme modeli (AST) "ayak sesi" demiyordu. oku(yol) -> [n]"""
    import sfx_miks as sm
    from otonom_ortam import LISANSLAR

    n, rng = len(ses), np.random.default_rng(tohum)
    katalog = {k["tur"]: k for k in _katalog()}
    aktif, cerceve = sm.konusma_zarfi(ses)
    ref = sm.rms(ses[:len(aktif) * cerceve].reshape(len(aktif), cerceve)[aktif]) if aktif.any() else 0.1
    h, v = int(HUCRE_SN * sr), int(VURUS_SN * sr)
    hucreler, sira, kuru = {}, {}, np.zeros(n + h, np.float32)
    for t, z in sorted(adim):
        if z not in hucreler:
            if katalog[z]["lisans"] not in LISANSLAR:
                raise ValueError(f"{z}: lisans {katalog[z]['lisans']}")
            x = oku(str(DIZIN / katalog[z]["dosya"]))
            hucreler[z] = x[:len(x) // h * h].reshape(-1, h)
            sira[z] = int(rng.integers(len(hucreler[z])))
        sira[z] = (sira[z] + 1) % len(hucreler[z])
        hiz = rng.uniform(0.97, 1.03)
        x = np.interp(np.arange(h) * hiz, np.arange(h), hucreler[z][sira[z]], right=0.0).astype(np.float32)
        bas = int(t * sr - v / hiz)
        x = x[max(0, -bas):]
        bas = max(0, bas)
        kuru[bas:bas + len(x)] += x[:len(kuru) - bas]
    cikti = kuru[:n] * np.float32(ref * 10 ** (ARA_DB / 20) / HUCRE_RMS)
    return (cikti * sm.ducking_kazanci(ses, n, azalt_db=SOZ_DB - ARA_DB, atak=0.05, tutma=0.2, birakma=0.4))[:, None]
