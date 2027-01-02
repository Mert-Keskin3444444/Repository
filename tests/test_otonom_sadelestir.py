"""Denetçinin geçiremediği kare, botun sade tarifiyle video bitmeden kapanır (video/otonom_sadelestir.py)."""
import json
import os
import sys
import time
from pathlib import Path

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "video"))
import otonom_denetci  # noqa: E402
import otonom_kareler as k  # noqa: E402
import otonom_sadelestir as s  # noqa: E402

ADAM = "An old blacksmith with a white beard, wearing a gray wool shirt, dark brown trousers and black leather boots."
YER = "Interior of a stone forge with an iron anvil on the left."
NESNE = "Key object: the glass bottle, a short amber bottle."
SON = "Real film look, natural light."
OLAYLAR = ["He lifts the bottle from the bench and walks toward the fire, his shoulders straining. Smoke rises behind him.",
           "He rises, turns and thrusts his torso toward the anvil. Dust hangs in the air.", "He pours the liquid into a pot."]
KAMERA = "A waist-up medium shot follows him."
FILM = [f"{ADAM} {YER} {NESNE} {o} {KAMERA} {SON}" for o in OLAYLAR]
SADE = "He leans over the iron anvil with both palms flat on it."


def test_yalniz_olay_cumlesi_degisir():
    assert s.olay_cumleleri(FILM)[1] == ["He rises, turns and thrusts his torso toward the anvil.", "Dust hangs in the air."]
    assert s.yerine_koy(FILM, 1, SADE) == f"{ADAM} {YER} {NESNE} {SADE} {KAMERA} {SON}"
    assert s.olay_cumleleri(FILM[:1]) == [[]]                   # tek sahnede olay yerin tarifinden ayrılmaz


def test_baska_yerdeki_ve_ikinci_kisili_sahnede_onlarin_cumlesi_kalir():
    kiz = "Second character: the granddaughter, a girl of nine in a blue dress."
    baska = f"{ADAM} Elsewhere, a snowy village street at noon. {kiz} He runs, slips and waves to the granddaughter. {KAMERA} {SON}"
    film = [FILM[0], FILM[1], baska]
    assert s.olay_cumleleri(film) == [s.olay_cumleleri(FILM)[0], s.olay_cumleleri(FILM)[1], ["He runs, slips and waves to the granddaughter."]]
    yeni = s.yerine_koy(film, 2, "He walks beside the granddaughter.")
    assert yeni == baska.replace("He runs, slips and waves to the granddaughter.", "He walks beside the granddaughter.")
    # Ana mekânda tek sahne kalınca yerin cümlesi olaydan ayrılamaz: dokunulmaz
    assert s.olay_cumleleri([FILM[0], baska, baska.replace("runs", "jumps")])[0] == []


@pytest.mark.parametrize("olay", ["", "He leans over the anvil", "He leans. ||| He runs.", "Second character: a tall boy. He leans over the anvil.",
                                  "Key object: a hammer. He leans over the anvil.", "He takes off his gray wool shirt and leans over the anvil."])
def test_hikayeyi_bozan_tarif_alinmaz(olay):
    assert s.yerine_koy(FILM, 1, olay) == ""


def _is(tmp_path, monkeypatch, gecmeyen=("", "eylem", "nesne"), kiyas=None, yanit=None, rc=0, sure=None, **ek):
    """kapat'ı sahte bot ve sahte çizimle koşar: (sonuç, kare kaydı, kaydın eski yazısı, bota gidenler, çizim komutları, notlar)."""
    resim = tmp_path / "kareler"
    resim.mkdir()
    for i in range(3):
        (resim / f"sahne_{i:02d}.png").write_bytes(b"eski%d" % i)
    kayit = {"kareler": [str(resim / f"sahne_{i:02d}.png") for i in range(3)], "gecmeyen": list(gecmeyen), "sonlar": [None] * 3, "iz": "1",
             **{ad: [f"{ad}{i}" for i in range(3)] for ad in ("benzerlik", "uyum", "yaklasan", "donuk", "metinler")}, "kisiler": [["kahraman"]] * 3,
             "sorular": [[["eylem", f"soru {i}", True], ["nesne", f"eşya {i}", True]] for i in range(3)], **ek.pop("kayit", {})}
    yol = tmp_path / "kareler.json"
    yol.write_text(json.dumps(kayit))
    monkeypatch.setenv("RUNPOD_API_KEY", "x")
    monkeypatch.setenv("MERT_IS_BITIS", str(time.time() + (sure or 9999)))
    giden, komutlar, notlar = [], [], []

    def bota(veri):
        giden.append(veri)
        return SADE if yanit is None else yanit(veri)

    def calistir(cmd, zaman, ortam):
        komutlar.append(cmd)
        klasor = Path(cmd[cmd.index("--klasor") + 1])
        yeni = {ad: [f"yeni {ad}{i}" for i in range(3)] for ad in ("benzerlik", "uyum", "yaklasan", "donuk", "metinler", "sorular")}
        yeni |= {"gecmeyen": [""] * 3, "kisiler": [["kahraman"]] * 3, "kareler": [str(klasor / f"sahne_{i:02d}.png") for i in range(3)], "kiyas": kiyas or {"1": "yeni", "2": "ayni"}}
        for i, x in enumerate(yeni["kareler"]):
            Path(x).write_bytes(b"yeni%d" % i)
        Path(cmd[cmd.index("--sonuc") + 1]).write_text(json.dumps(yeni | ek.get("cizim", {})))
        return rc, "çıktı"
    monkeypatch.setattr(s, "_bota", bota)
    eski = yol.read_text()
    sonuc = s.kapat(str(yol), " ||| ".join(ek.get("film", FILM)), ["py", "otonom_kareler.py"], 7, calistir, notlar, {}, ["Bir.", "İki.", "Üç."], **ek.get("arg", {}))
    assert not (tmp_path / "kareler_sade").exists()
    return sonuc, json.loads(yol.read_text()), eski, giden, komutlar, notlar


def test_gecmeyen_sahne_sade_tarifle_kapanir(tmp_path, monkeypatch):
    sonuc, kayit, eski, giden, (komut,), notlar = _is(tmp_path, monkeypatch, yanit=lambda v: SADE if v["kusur"] == "eylem" else "He holds the bottle over the pot.")
    assert sonuc == kayit and kayit["iz"] == "1"                # yarım kalan iş aynı kareleri bulur, bota yeniden sormaz
    ilk = next(v for v in giden if v["kusur"] == "eylem")
    assert ilk == {"kusur": "eylem", "soru": "soru 1", "olay": " ".join(s.olay_cumleleri(FILM)[1]), "soz": "İki.", "kahraman": f"{ADAM} {YER}", "kisiler": [],
                   "nesne": "the glass bottle, a short amber bottle.", "yer": ""}
    assert komut[komut.index("--yalniz") + 1] == "2,3" and "--kiyas" in komut
    assert komut[komut.index("--prompt") + 1].split(" ||| ")[:2] == [FILM[0], s.yerine_koy(FILM, 1, SADE)]
    # 2. sahne yeniden çizildi, 3. sahnenin karesi doğruymuş: yalnız tarifi değişti
    assert [Path(x).read_bytes() for x in kayit["kareler"]] == [b"eski0", b"yeni1", b"eski2"]
    assert Path(json.loads(eski)["kareler"][1]).read_bytes() == b"eski1"
    assert kayit["gecmeyen"] == ["", "", ""] and kayit["metinler"] == ["metinler0", "yeni metinler1", "yeni metinler2"]
    assert notlar[:2] == ["bot kapattı: 2. sahne eylem", "kare doğruymuş, bot tarifi sadeleştirdi: 3. sahne nesne"]
    film = s.sade_metin(" ||| ".join([*FILM, "Ara plan."]), kayit).split(" ||| ")
    assert SADE in film[1] and "over the pot" in film[2] and (film[0], film[3]) == (FILM[0], "Ara plan.")


@pytest.mark.parametrize("olay, cizilen", [("He stands beside the boy, one hand on the boy's shoulder.", 1), ("He stands beside the boy, his teal scarf around his neck.", 0)])
def test_otekinin_ustunde_sanilan_giysi_kapanir_ama_anilinca_alinmaz(tmp_path, monkeypatch, olay, cizilen):
    """Giysi olayda geçerse denetçi sorusunu düşürür: kusur kapanmadan kapanmış sayılırdı."""
    sorular = [[["eylem", "soru", True], ["sizma", "Can you see the teal scarf on the boy?", False]]] * 3
    *_, giden, komutlar, notlar = _is(tmp_path, monkeypatch, gecmeyen=("", "sizma", ""), kiyas={"1": "yeni"}, yanit=lambda v: olay, kayit={"sorular": sorular})
    assert [(v["kusur"], v["soru"]) for v in giden] == [("sizma", "Can you see the teal scarf on the boy?")]
    assert len(komutlar) == cizilen and (not cizilen or notlar[0] == "bot kapattı: 2. sahne sizma")


@pytest.mark.parametrize("durum", ["yeni", "ayni"])
@pytest.mark.parametrize("kalan, kapanir", [([["ikiz", "Can you see more than one dog in this image?", False]], True), ([["eylem", "soru", True]], False)])
def test_iki_kez_cizilen_hayvan_kapanir_ama_sorusu_dusunce_alinmaz(tmp_path, monkeypatch, durum, kalan, kapanir):
    """Omuzda taşınan köpek dört denemede de iki kez çizildi, "ikiz" listede olmadığı için sahne hiç sadeleşmedi (edlce93w, 2 Ocak)."""
    sorular = [[["eylem", "soru", True], ["ikiz", "Can you see more than one dog in this image?", False]]] * 3
    sonuc, kayit, eski, giden, _, notlar = _is(tmp_path, monkeypatch, gecmeyen=("", "ikiz", ""), kiyas={"1": durum}, yanit=lambda v: "He stands with the dog lying across his shoulders.",
                                               kayit={"sorular": sorular}, cizim={"sorular": [kalan] * 3})
    assert [(v["kusur"], v["soru"]) for v in giden] == [("ikiz", "Can you see more than one dog in this image?")]
    if kapanir:
        assert notlar[0] == {"yeni": "bot kapattı", "ayni": "kare doğruymuş, bot tarifi sadeleştirdi"}[durum] + ": 2. sahne ikiz" and not kayit["gecmeyen"][1]
    else:
        assert sonuc is None and kayit == json.loads(eski) and notlar[0] == "sade tarifle de geçmedi, eski kare kaldı: 2. sahne (sorulmuyor)"


def test_kotu_cikan_kare_alinmaz(tmp_path, monkeypatch):
    sonuc, kayit, eski, *_, notlar = _is(tmp_path, monkeypatch, kiyas={"1": "yuz", "2": "nesne"}, yanit=lambda v: "He holds the bottle.")
    assert sonuc is None and kayit == json.loads(eski) and s.sade_metin("a ||| b", kayit) == "a ||| b"
    assert notlar[0] == "sade tarifle de geçmedi, eski kare kaldı: 2. sahne (yuz), 3. sahne (nesne)"


@pytest.mark.parametrize("ek, sorulan, cizilen", [
    ({"yanit": lambda v: ""}, 2, 0), ({"yanit": lambda v: 1 / 0}, 2, 0), ({"yanit": lambda v: "He takes off his gray wool shirt."}, 2, 0),
    ({"rc": 1}, 2, 1), ({"cizim": {"kiyas": None}}, 2, 1), ({"cizim": {"kisiler": [["kahraman", "ikinci_01"]] * 3}}, 2, 1),
    ({"sure": 1000}, 0, 0), ({"gecmeyen": ("", "", "yuz")}, 0, 0), ({"kayit": {"denetim_dustu": True}}, 0, 0), ({"kayit": {"sorular": None}}, 0, 0),
    ({"arg": {"ana": 1}}, 0, 0), ({"arg": {"atla": {1, 2}}}, 0, 0)])
def test_bot_susarsa_sure_yetmezse_cizim_duserse_eskisi_kalir(tmp_path, monkeypatch, ek, sorulan, cizilen):
    sonuc, kayit, eski, giden, komutlar, _ = _is(tmp_path, monkeypatch, **ek)
    assert sonuc is None and kayit == json.loads(eski) and (len(giden), len(komutlar)) == (sorulan, cizilen)


def test_bot_en_cok_yirmi_saniye_ve_bir_kez_beklenir(monkeypatch):
    istek = []

    def ac(r, timeout):
        istek.append((r.full_url, timeout, json.loads(r.data)))
        raise TimeoutError
    monkeypatch.setenv("RUNPOD_API_KEY", "x")
    monkeypatch.setattr(s.urllib.request, "urlopen", ac)
    kayit = {"gecmeyen": ["", "eylem", "nesne"], "sorular": [[], [["eylem", "Soru?", True]], []]}
    assert s._sor(FILM, [1, 2], kayit, []) == {}
    assert len(istek) == 2 and all(url.endswith("/kuyruk_api/sahne") and sn == 20 for url, sn, _ in istek)


def test_en_cok_iki_sahne_denenir(tmp_path, monkeypatch):
    *_, giden, _, _ = _is(tmp_path, monkeypatch, gecmeyen=("el", "eylem", "nesne"))
    assert sorted(v["kusur"] for v in giden) == ["el", "eylem"]


# ───────── Çizim: eski kareyle kıyas ─────────
def _ciz(monkeypatch, denet, sahneler, klasor, tohum=7, **ek):
    from PIL import Image

    cizilen = []
    monkeypatch.setattr(k, "rengi_koru", lambda yeni, eski: yeni)
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: list(p))
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [0.7] * len(a))

    def ciz(pipe, kod, w, h, no, cihaz, ref=None):          # karenin kırmızısı tohumudur: diske yazılıp okununca da tanınır
        cizilen.append(no)
        return Image.new("RGB", (8, 8), (no % 256, 0, 0))
    monkeypatch.setattr(k, "ciz", ciz)
    kayit = k.kareleri_uret(sahneler, 8, 8, tohum, 2, str(klasor), "cpu", denetci=denet and (lambda c: lambda g, q: denet(g.getpixel((0, 0))[0], q)), **ek)
    return json.loads(json.dumps(kayit)), cizilen


def _kiyas(tmp_path, monkeypatch, sonra, ilk=None):
    """İlk çizimde 2. sahnenin eylemi geçmez; sonra sade tarifle denenir. sonra: ikinci koşunun puanı (kare, tür, soru) -> puan."""
    from PIL import Image

    eski, _ = _ciz(monkeypatch, ilk or (lambda g, q: [0.1 if t == "eylem" and g in (107, 108) else 0.9 for t, *_ in q]), FILM, tmp_path / "a")
    assert eski["gecmeyen"] == ["", "eylem", ""]
    film = [FILM[0], s.yerine_koy(FILM, 1, SADE), FILM[2]]
    yeni, cizilen = _ciz(monkeypatch, sonra, film, tmp_path / "b", 24, yalniz={1}, eski=eski, kiyas=True)
    return eski, yeni, cizilen, Image.open(yeni["kareler"][1]).getpixel((0, 0))[0]


def test_eski_kare_sade_tarife_uyuyorsa_cizilmez(tmp_path, monkeypatch):
    eski, yeni, cizilen, kare = _kiyas(tmp_path, monkeypatch, lambda g, q: [0.9] * len(q))
    assert yeni["kiyas"] == {"1": "ayni"} and not cizilen and kare in (107, 108)
    assert yeni["gecmeyen"] == ["", "", ""] and yeni["benzerlik"] == eski["benzerlik"]


def test_yeni_kare_butun_sorulari_gecerse_alinir(tmp_path, monkeypatch):
    _, yeni, cizilen, kare = _kiyas(tmp_path, monkeypatch, lambda g, q: [0.1 if t == "eylem" and g < 120 else 0.9 for t, *_ in q])
    assert yeni["kiyas"] == {"1": "yeni"} and cizilen == [124] and kare == 124 and yeni["gecmeyen"] == ["", "", ""]


def test_yuzu_ya_da_eli_gerileyen_kare_alinmaz(tmp_path, monkeypatch):
    # Yeni kare sade tarifin bütün sorularını geçiyor, eski tarifin nesne sorusunda ise eskisinden çok geride
    asil = {}

    def sonra(g, q):
        eski_soru = any("thrusts" in str(x[1]) for x in q)
        asil[g, eski_soru] = True
        return [0.1 if t == "eylem" and g < 120 else 0.6 if t == "kisi" and g >= 120 and eski_soru else 0.95 for t, *_ in q]
    eski, yeni, _, kare = _kiyas(tmp_path, monkeypatch, sonra)
    assert asil.keys() >= {(124, True), (124, False)}           # yeni kareye iki tarifin soruları da soruldu
    assert yeni["kiyas"] == {"1": "kisi"} and kare in (107, 108) and yeni["gecmeyen"] == eski["gecmeyen"]


def test_gecmeyen_soruyu_tariften_dusurmek_kapatmak_sayilmaz(tmp_path, monkeypatch):
    asil = otonom_denetci.sahne_sorulari
    monkeypatch.setattr(otonom_denetci, "sahne_sorulari", lambda b, o, *a: [x for x in asil(b, o, *a) if x[0] != "eylem" or SADE not in o])
    eski, yeni, cizilen, _ = _kiyas(tmp_path, monkeypatch, lambda g, q: [0.9] * len(q))
    assert yeni["kiyas"] == {"1": "sorulmuyor"} and not cizilen and yeni["gecmeyen"] == eski["gecmeyen"]


def test_denetci_duserse_eski_kare_kalir(tmp_path, monkeypatch):
    def sonra(g, q):
        raise RuntimeError("CUDA out of memory")
    eski, yeni, _, kare = _kiyas(tmp_path, monkeypatch, sonra)
    assert yeni["kiyas"]["1"] not in ("yeni", "ayni") and kare in (107, 108) and yeni["gecmeyen"] == eski["gecmeyen"]


def test_gerileme_yalniz_belirgin_dususte_sayilir():
    soru = [("eylem", "a", True), ("el", "b", True), ("nesne", "c", True)]
    assert otonom_denetci.gerileyen([0.9, 0.9, 0.9], [0.1, 0.8, 0.95], soru) == ""          # iş bilerek değişti, el azıcık oynadı
    assert otonom_denetci.gerileyen([0.1, 0.9, 0.9], [0.9, 0.6, 0.9], soru) == "el"
    assert otonom_denetci.gerileyen([0.1, 0.9, 0.5], [0.9, 0.9, 0.45], soru) == "nesne"     # eşiğin altında, eskisinden de geride
    assert otonom_denetci.gerileyen([0.1, 0.3, 0.9], [0.9, 0.4, 0.9], soru) == ""           # eli hâlâ zayıf ama eskisinden iyi


@pytest.mark.parametrize("duzelir", [True, False])
def test_programin_kendisiyle_bastan_sona(tmp_path, monkeypatch, duzelir):
    """otonom_kareler'in gerçek komut satırı iki kez koşar: ilk çizim, sonra sade tarifle kıyas. Yalnız modeller sahtedir."""
    import types

    import otonom_uretim as u
    from PIL import Image

    _ciz(monkeypatch, None, FILM, tmp_path / "bos")             # sahte modelleri kurar
    ilk = []

    def denet(g, q):
        sade = any("leans" in str(x[1]) for x in q)
        return [0.1 if t == "eylem" and ("thrusts" in str(x) or sade and not (duzelir and g.getpixel((0, 0))[0] >= 120)) else 0.9 for t, x, _ in q]
    monkeypatch.setattr(otonom_denetci, "denetci_yukle", lambda c: denet)
    monkeypatch.setitem(sys.modules, "torch", types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda: False)))

    def calistir(cmd, zaman, ortam):
        if "otonom_kareler.py" in cmd[1]:
            ilk.append(cmd)
            monkeypatch.setattr(sys, "argv", cmd[1:])
            return k.main(), "ok"
        return 0, "ok"
    monkeypatch.setattr(s, "_bota", lambda v: SADE)
    monkeypatch.setenv("RUNPOD_API_KEY", "x")
    monkeypatch.delenv("MERT_IS_BITIS", raising=False)
    notlar = []
    yol = u.sahne_kareleri(" ||| ".join(FILM), True, 7, str(tmp_path), calistir, notlar, sozler=["Bir.", "İki.", "Üç."], ana=3)
    kayit = json.loads(Path(yol).read_text())
    assert len(ilk) == 2 and kayit["iz"] and all(os.path.isfile(x) for x in kayit["kareler"])
    renk = Image.open(kayit["kareler"][1]).getpixel((0, 0))[0]
    if duzelir:
        assert "bot kapattı: 2. sahne eylem" in notlar and not any("geçiremediği" in n for n in notlar)
        assert renk == 124 and SADE in s.sade_metin(" ||| ".join(FILM), kayit)
    else:
        assert "sade tarifle de geçmedi, eski kare kaldı: 2. sahne (eylem)" in notlar and "denetçinin geçiremediği: 2. sahne eylem" in notlar
        assert renk < 120 and "sade" not in kayit
    assert u.sahne_kareleri(" ||| ".join(FILM), True, 7, str(tmp_path), calistir, notlar, sozler=[], ana=3) == yol and len(ilk) == 2     # yarım kalan iş yeniden denemez
