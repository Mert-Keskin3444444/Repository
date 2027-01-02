"""Mert Engine — denetçinin geçiremediği kareyi video bitmeden kapatır (pod tarafı).

Aynı tarif dört tohumla çizilip geçmeyince o hâliyle videoya giriyordu. Şimdi bot o sahnenin yalnız olay cümlesini tek görünen işe indirir
(video/telegram/kendi_kapat.js), sahne o tarifle bir daha denenir: eski kare sade tarife uyuyorsa kalır, uymuyorsa baştan çizilir. Yeni kare ancak
bütün soruları geçer ve yüzde, elde, kişi sayısında, ana nesnede eskisinden geri kalmazsa alınır (otonom_kareler --kiyas).

Bot susarsa, tarif hikâyeyi bozarsa, kart ya da süre yetmezse eski kareler ve eski tarif aynen kalır. Kahramanın, yerin, eşyanın ve kameranın
cümlesine hiç dokunulmaz. Sade tarif kare kaydında durur ("sade"): klip, ses ve son kurgu da onu okur.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import otonom_kareler as k  # noqa: E402
import otonom_render as render  # noqa: E402

# Tarifi sadeleşince kapanabilen kusurlar. Yüz, ten, renk ve benzerlik tarifin işinden değil çizimden gelir. "sizma" sarılan iki kişide çıkar:
# torununu kucağına alan ustanın atkısı çocuğun üstünde sanıldı, dört denemeden biri de ayrıca eylemden kaldı (bipddbg3, 3. sahne)
# "ikiz": omuzdaki köpek iki ayrı cümlede anlatılınca dört denemede de iki köpek çizildi, listede olmadığı için hiç sadeleşmedi (edlce93w, 2. sahne)
KAPANIR = ("eylem", "nesne", "cift", "ikiz", "kisi", "el", "kol", "ayak", "bacak", "uzuv", "sizma")
EN_COK = 2                  # bir videoda en çok bu kadar sahne
BEKLE_SN = 20               # bot bir kez, en çok bu kadar beklenir
CIZIM_SN = 600              # iki sahnenin çizimine ayrılan süre; program yaklaşınca kendisi durur
PARCA_SN, SON_SN = 300, 1200    # kareden sonra parça başına klibe, sonra sese, kurguya ve yüklemeye bırakılan süre
DENEME = 3
# Eski olayda yokken gelirse kahramanın giysisi sonraki sahnelerden kopar
_GIYSI_ISI = re.compile(r"\b(?:(?:tak|pull|slip|shrug|strip|peel)\w*\s+(?:(?:his|her|their)\s+(?:[\w-]+\s+){1,4})?off|put\w*\s+(?:(?:his|her|their)\s+(?:[\w-]+\s+){1,4}?)?on(?!to)|remov\w+|undress\w*|unbutton\w*)\b", re.I)


def olay_cumleleri(sahneler: list[str]) -> list[list[str]]:
    """Her sahnenin, metinde geçtiği gibi olay cümleleri. Kahramanın, yerin, ikinci kişinin, eşyanın, kameranın ve görünümün cümlesi sayılmaz;
    olayı yerin tarifinden ayrılamayan sahnede boştur."""
    ham = sahneler
    for kalip in (k.UCUNCU, k.IKINCI, k.NESNE):
        ham = [kalip.sub("", s).strip() for s in ham]
    if len(ham) < 2:
        return [[] for _ in ham]
    _, ozel, _ = k.ortak_ayir(ham)
    ana = [i for i, o in enumerate(ozel) if not k.BASKA_YER.match(o)]
    if len(ana) < len(ozel):            # yerin tarifi yalnız ana mekândaki sahnelerde: onların ortak başıdır
        ek, kisa, _ = k.ortak_ayir([ozel[i] for i in ana]) if len(ana) > 1 else ("", [""] * len(ana), "")
        for i, o in zip(ana, kisa):
            ozel[i] = o if ek else ""
    return [k.olaylar(o) for o in ozel]


def _ayni_kalan(sahneler: list[str]) -> tuple:
    """Sade tarifin değiştiremeyeceği her şey: kahraman, yer, görünüm, ikinci ve üçüncü kişi, ana nesne."""
    kahraman, bas, _, son, yerler = k.yerlere_ayir(sahneler)
    return kahraman, bas, son, yerler, k.ikinci_ayir(sahneler)[1], k.ucuncu_ayir(sahneler)[1], k.nesne_ayir(sahneler)[1]


def yerine_koy(sahneler: list[str], no: int, olay: str) -> str:
    """no. sahnenin (0'dan) olay cümlelerinin yerine olay konmuş hâli; gerisi harfi harfine aynıdır. Hikâyenin başka yerini değiştiriyorsa ""."""
    from otonom_acik import acik_hafizasi
    from otonom_ayni import giysi_hafizasi
    from otonom_islak import islak_hafizasi
    from otonom_kirik import kirik_hafizasi
    from otonom_netlik import cizilir, netlestir

    eski, olay = olay_cumleleri(sahneler)[no], " ".join(str(olay or "").split())
    if not eski or not re.fullmatch(r"[^|:]+[.!]", olay) or any(sahneler[no].count(c) != 1 for c in eski) or _GIYSI_ISI.search(olay) and not _GIYSI_ISI.search(" ".join(eski)):
        return ""
    yeni = sahneler[no].replace(eski[0], olay)
    for c in eski[1:]:
        yeni = yeni.replace(c, "")

    def kurallar(film: list[str]) -> list[str]:
        """uret_video'nun bütün filmden geçirdiği kurallar."""
        return render.sahnelere_ayir(acik_hafizasi(kirik_hafizasi(islak_hafizasi(giysi_hafizasi(netlestir(cizilir(" ||| ".join(film))))))[0])[0])

    # Yeni olay öteki sahnelerin hafızasını (çıkan giysi, ıslanan kişi, kırılan ya da açılan eşya) değiştirmemeli: onların kareleri çizildi
    once, sonra = kurallar(sahneler), kurallar([*sahneler[:no], " ".join(yeni.split()), *sahneler[no + 1:]])
    if len(sonra) != len(sahneler) or [*once[:no], *once[no + 1:]] != [*sonra[:no], *sonra[no + 1:]]:
        return ""
    return sonra[no] if _ayni_kalan([*sahneler[:no], sonra[no], *sahneler[no + 1:]]) == _ayni_kalan(sahneler) else ""


def _bota(veri: dict) -> str:
    kok = os.environ.get("MERT_WORKER_URL", "https://mert-engine-telegram.itiraf814-ed1.workers.dev").rstrip("/")
    istek = urllib.request.Request(f"{kok}/kuyruk_api/sahne", data=json.dumps(veri, ensure_ascii=False).encode(), method="POST", headers={
        "x-mert-key": os.environ["RUNPOD_API_KEY"].strip(), "User-Agent": "MertEngineSahne/1.0", "Content-Type": "application/json"})
    with urllib.request.urlopen(istek, timeout=BEKLE_SN) as r:
        return str(json.loads(r.read()).get("olay") or "")


def _sor(sahneler: list[str], secilen: list[int], kayit: dict, sozler) -> dict[int, str]:
    """{sahne: sade tarifli sahne metni}; botun yazamadığı ya da hikâyeyi bozan sahne yoktur."""
    kahraman, bas, _, _, yerler = k.yerlere_ayir(sahneler)
    kisiler, ucuncu, nesneler, olaylar = k.ikinci_ayir(sahneler)[1], k.ucuncu_ayir(sahneler)[1], k.nesne_ayir(sahneler)[1], olay_cumleleri(sahneler)

    def iste(i: int) -> str:
        kusur = kayit["gecmeyen"][i]
        soru = next((str(x[1]) for x in kayit["sorular"][i] if x[0] == kusur), "")
        try:
            olay = _bota({"kusur": kusur, "soru": soru, "olay": " ".join(olaylar[i]),
                          "soz": sozler[i] if len(sozler) == len(sahneler) else "", "kahraman": kahraman, "kisiler": [x for x in (kisiler[i], ucuncu[i]) if x], "nesne": nesneler[i],
                          "yer": yerler[i] or bas.removeprefix(kahraman).strip()})
        except Exception as exc:        # ağ, anahtar, bozuk yanıt: sahne eski hâliyle kalır
            print(f"[sadelestir] {i + 1}. sahne: bot yazamadı: {type(exc).__name__}: {str(exc)[:120]}", flush=True)
            return ""
        # Ötekine geçen giysi olayda anılırsa denetçi onu bir daha sormaz, kusur kapanmış sanılırdı
        gecen = re.match(r"Can you see the (.+?) (?:on the|in this) ", soru) if kusur == "sizma" else None
        yeni = olay and not (gecen and re.search(rf"\b{re.escape(gecen[1].split()[-1])}", olay, re.I)) and yerine_koy(sahneler, i, olay)
        print(f"[sadelestir] {i + 1}. sahne ({kusur}): {'sade tarif geldi' if yeni else 'gelen tarif hikâyeyi değiştiriyor' if olay else 'bot yazamadı'}", flush=True)
        return yeni or ""

    secilen = [i for i in secilen if olaylar[i]]
    with ThreadPoolExecutor(EN_COK) as havuz:
        return {i: x for i, x in zip(secilen, havuz.map(iste, secilen)) if x}


def _yaz(yol: str, veri: dict) -> None:
    Path(yol + ".yarim").write_text(json.dumps(veri, ensure_ascii=False), encoding="utf-8")
    os.replace(yol + ".yarim", yol)


def kapat(kareler: str, prompt: str, komut: list[str], tohum: int, calistir, notlar: list[str], ortam: dict, sozler=(), ana: int | None = None, atla=()) -> dict | None:
    """Geçmeyen sahneleri sade tarifle bir kez daha dener; kare kaydının (kareler) yeni hâli, bir şey değişmediyse None. Hata dışarı çıkmaz.
    komut: otonom_kareler'in tarif, tohum ve klasör dışındaki komutu. ana: ana planların sayısı, sonrakiler ara plandır. atla: dokunulmayacak sahneler."""
    ikinci = os.path.join(os.path.dirname(kareler), "kareler_sade")
    try:
        kayit = json.loads(Path(kareler).read_text(encoding="utf-8"))
        sahneler, t0 = render.sahnelere_ayir(prompt), time.time()
        asil = sahneler[:ana]
        secilen = [i for i, x in enumerate((kayit.get("gecmeyen") or [])[:len(asil)]) if x in KAPANIR and i not in atla][:EN_COK]
        if not secilen or not kayit.get("sorular") or kayit.get("denetim_dustu") or not os.environ.get("RUNPOD_API_KEY", "").strip() or os.environ.get("MERT_SADELESTIR") == "0":
            return None
        if float(os.environ.get("MERT_IS_BITIS", "inf")) - time.time() < BEKLE_SN + CIZIM_SN + PARCA_SN * len(sahneler) + SON_SN:
            print("[sadelestir] işin süresi yetmiyor, geçmeyen kareler olduğu gibi kaldı", flush=True)
            return None
        sade = _sor(asil, secilen, kayit, sozler)
        if not sade:
            return None
        os.makedirs(ikinci, exist_ok=True)
        sonuc = os.path.join(ikinci, "sonuc.json")
        render.ilerleme_bildir(f"1/2 Görüntü: {', '.join(str(i + 1) for i in sade)}. sahnenin karesi sade tarifle yeniden deneniyor")
        rc, cikti = calistir([*komut, "--prompt", " ||| ".join(sade.get(i, s) for i, s in enumerate(sahneler)), "--tohum", str(tohum + 17), "--klasor", ikinci,
                              "--yalniz", ",".join(str(i + 1) for i in sade), "--kiyas", "--eski", kareler, "--deneme", str(DENEME), "--sonuc", sonuc, "--sure", str(CIZIM_SN)],
                             CIZIM_SN, ortam)
        if rc or not os.path.isfile(sonuc):
            print(f"[sadelestir] çizilemedi, eski kareler kaldı: {cikti[-200:]}", flush=True)
            return None
        yeni = json.loads(Path(sonuc).read_text(encoding="utf-8"))
        durum = {i: x for i in sade if (x := yeni["kiyas"].get(str(i))) and yeni["kisiler"][i] == kayit["kisiler"][i]}
        # Sade tarifte tek hayvan mı diye artık sorulmuyorsa ikizin kapandığı bilinmez: soruyu düşürmek kareyi düzeltmez
        durum |= {i: "sorulmuyor" for i in durum if kayit["gecmeyen"][i] == "ikiz" and not any(x[0] == "ikiz" for x in yeni["sorular"][i])}
        alinan = [i for i, x in durum.items() if x in ("yeni", "ayni")]
        for i in alinan:
            for ad in ("benzerlik", "uyum", "yaklasan", "donuk", "gecmeyen", "metinler", "sorular"):
                kayit[ad][i] = yeni[ad][i]
            if durum[i] == "yeni":
                yol = Path(kayit["kareler"][i])
                kayit["kareler"][i] = str(yol.with_name(f"{yol.stem}_sade{yol.suffix}"))
                shutil.copyfile(yeni["kareler"][i], kayit["kareler"][i])
                kayit["sonlar"][i] = None
        eski_kusur = json.loads(Path(kareler).read_text(encoding="utf-8"))["gecmeyen"]
        # Bot okur (video/telegram/inceleme.js): biçimi ondan habersiz değişmez
        for ad, sozu in (("yeni", "bot kapattı"), ("ayni", "kare doğruymuş, bot tarifi sadeleştirdi")):
            if liste := [f"{i + 1}. sahne {eski_kusur[i]}" for i in alinan if durum[i] == ad]:
                notlar.append(f"{sozu}: {', '.join(liste)}")
        if kalan := [f"{i + 1}. sahne ({durum.get(i, 'kişisi değişti')})" for i in sade if i not in alinan]:
            notlar.append(f"sade tarifle de geçmedi, eski kare kaldı: {', '.join(kalan)}")
        notlar.append(f"sadeleştirme {time.time() - t0:.0f} sn")
        if not alinan:
            return None
        kayit["sade"] = {str(i): sade[i] for i in alinan}
        _yaz(kareler, kayit)
        return kayit
    except Exception as exc:            # yarım kalan deneme işi durdurmaz: kare kaydı en son, tek seferde yazılır
        print(f"[sadelestir] atlandı: {type(exc).__name__}: {str(exc)[:200]}", flush=True)
        return None
    finally:
        shutil.rmtree(ikinci, ignore_errors=True)


def sade_metin(prompt: str, kayit: dict) -> str:
    """Kareleri sade tarifle alınmış sahnelerin o tarifi; ötekiler aynen."""
    sade = kayit.get("sade") or {}
    return " ||| ".join(sade.get(str(i), s) for i, s in enumerate(render.sahnelere_ayir(prompt))) if sade else prompt
