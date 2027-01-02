"""Ayak sesi: yalnız yürüyen insanda, sesteki vuruş görüntüdeki adımla aynı anda gelince ve zeminin kaydı varsa konur."""
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "video"), str(KOK / "video/runpod")]

import muzik_kutuphanesi as mk  # noqa: E402
import otonom_audio as oa  # noqa: E402
import otonom_ayak as ayak  # noqa: E402

SR = 48000
KAHRAMAN = "A young man, 1.82 m tall, with short dark hair. He wears a blue denim jacket, worn jeans and brown boots."
STIL = "Real live-action film frame shot on 35mm, shallow depth of field, natural film grain, restrained color."
LIMAN = "A narrow cobblestone harbor street at dusk, wooden boats, a brick warehouse and one heavy wooden door."


def prompt(eylem, yer=LIMAN, kahraman=KAHRAMAN):
    return f"{kahraman} {yer} {eylem} {STIL}"


@pytest.mark.parametrize("eylem,yer,beklenen", [
    ("He runs along the wet cobblestones.", "", "tas"),
    ("He walks over the gravel path.", "A stone house in the hills.", "cakil"),
    ("She runs through fallen leaves.", "A stone village.", "orman"),
    ("He trudges through deep snow.", "", "kar"),
    ("He runs toward the red door.", "A vast snowy mountain ridge at dawn.", "kar"),
    ("He runs down the pier.", "A narrow stone pier below a lighthouse.", "tas"),
    ("He runs down the pier.", "A foggy harbor pier with one lamp.", "ahsap"),
    ("He runs down the pier.", "A narrow wooden pier, stone houses behind.", "ahsap"),
    ("He walks along the beach.", "", "kum"),
    ("He runs down the stairs.", "Inside a tower with rusted iron stairs.", None),
    ("He runs through ankle-deep water on the stone street.", "", "su"),
    ("He runs down the alley. Puddles splash under his sneakers.", "A narrow brick alley at night.", "su"),
    ("She walks across the yard. Water splashes from her shoes at each step.", "The courtyard of an old brick school, wet paving stones.", "su"),
    ("He wades through the knee-high water, clutching the bank card.", "A flooded marble bank hall.", "su"),
    ("He wades through the waist-deep water.", "A flooded wooden house.", None),
    ("Soaked to the chest, he wades through the heaving water.", "A dark pier.", None),
    ("He runs through a muddy puddle.", "A dirt road.", None),
    ("He walks down the street. Rain splashes on his shoes.", "A stone street.", "tas"),
    ("He walks past a puddle.", "A stone street.", None),
    ("He runs across the wooden attic floor through the floodwater.", "", None),
    ("He walks barefoot on the marble floor.", "", None),
    ("He walks on.", "Endless white light.", None),
    ("He walks along the platform and swings the lantern. Snow crunches under his shoes.", "A small railway station.", "kar"),
    ("He walks along the platform. Puddles splash under his boots.", "A small railway station.", "su"),
    ("The boy runs along the platform.", "A snowy mountain railway station at blue dusk, a wooden waiting room.", "kar"),
    ("He runs down the corridor.", "Inside a stone castle on a snowy mountain.", "tas"),
    ("She runs down the hallway.", "A long abandoned mansion hallway at night, peeling wallpaper, a dusty wooden floor.", "ahsap"),
    ("She runs down the hallway.", "A hotel hallway with brass lamps and a thick carpeted floor.", None),
    ("She runs down the hallway.", "A school hallway, a polished marble floor.", "tas"),
])
def test_zemin(eylem, yer, beklenen):
    assert ayak.zemin(eylem, yer) == beklenen


def test_yalniz_yuruyen_insana_ve_kaydi_olan_zemine_ses():
    eylemler = ["He sprints along the wet cobblestones toward the camera.", "He pushes the heavy wooden door open with both hands.",
                "Suddenly he turns around and sprints toward the warehouse.", "He runs along the wooden pier.", "Rain runs down the stone wall."]
    assert ayak.zeminler([prompt(e) for e in eylemler]) == ["tas", None, "tas", None, None]
    assert ayak.zeminler([prompt(e) for e in ("He steps slowly across the stone bridge.", "He steps back from the door.")]) == ["tas", None]
    # Hayvanı yularından götüren de yürür; yol, arabadaki sürücü ve köpek yürüyen insan değildir
    assert ayak.zeminler([prompt(e) for e in ("He leads a small donkey across the stone courtyard.", "The path leads the horse toward the stone gate.", "He sits on the cart and guides the horse along the stone street.", "The dog leads the horse across the stone street.")]) == ["tas", None, None, None]
    kopek = "A brown dog with a white chest. It has a red collar."
    assert ayak.zeminler([prompt(e, kahraman=kopek) for e in ("It runs along the cobblestones.", "It sits by the door.")]) == [None, None]


def test_yokusu_cikan_da_yurur():
    """edlce93w (2 Ocak 15:00): "climbs the steep stone slope" yürüyüş sayılmıyor, adımlarına hiç bakılmıyordu. Duvara, ağaca tırmanan yürümez."""
    eylemler = ["He climbs the steep stone slope, both arms wrapped around the leash.", "He descends the narrow cobblestone street.", "He climbs the stone wall above the street.",
                "He climbs out of the car on the stone street.", "He climbs the street lamp on the stone square.", "He sits on the steep stone slope."]
    assert ayak.zeminler([prompt(e) for e in eylemler]) == ["tas", "tas", None, None, None, None]


def test_film_hic_yer_degistirmezse_zemin_ortak_yerden_okunur():
    """Yer tarifi ortak başta kahramana katılıyordu, "runs down the hallway" ahşap döşemeli köşkte taş sesi çıkarıyordu."""
    yer = "A long abandoned mansion hallway at night, a dusty wooden floor."
    assert ayak.zeminler([prompt(e, yer) for e in ("She pushes the heavy door open.", "She runs down the hallway.", "She sits down.")]) == [None] * 3      # ahşabın kaydı yok
    kar = "A snowy mountain railway station at blue dusk."
    assert ayak.zeminler([prompt(e, kar) for e in ("He runs along the platform.", "He sits down.")]) == ["kar", None]


def test_ayagi_olmayan_kahramana_adim_sesi_konmaz():
    for kim, beklenen in (("A woman-headed serpent queen with a calm face, from the shoulders down one thick snake body.", None), ("A pale ghost woman in a white dress.", None),
                          ("A woman of thirty with a snake tattoo on her neck.", "tas")):
        assert ayak.zeminler([prompt(e, kahraman=kim) for e in ("She climbs the stone stairway.", "She sits by the door.")])[0] == beklenen, kim


def adim_sesi(anlar, sure=5.0, gurultu=0.002, tohum=0):
    r = np.random.default_rng(tohum)
    x = r.standard_normal(int(sure * SR)) * gurultu
    n = int(0.08 * SR)
    for t in anlar:
        b = int(t * SR)
        x[b:b + n] += (r.standard_normal(n) * np.exp(-np.arange(n) / (0.015 * SR)) * 0.2)[:len(x) - b]
    return x.astype(np.float32)


KOSU = [0.5 + 0.32 * i for i in range(14)]


def test_vuruslar_duzenli_adimi_bulur():
    assert np.allclose(ayak.vuruslar(adim_sesi(KOSU), SR), KOSU, atol=0.02)
    eksik = [t for i, t in enumerate(KOSU) if i != 6]          # kısık kalmış adımın yeri dolar
    assert np.allclose(sorted(ayak.vuruslar(adim_sesi(eksik), SR)), KOSU, atol=0.03)
    durdu = ayak.vuruslar(adim_sesi([*KOSU[:7], 4.4]), SR)      # adam durdu, sonra kapı çarptı
    assert np.allclose(durdu, KOSU[:7], atol=0.02)


@pytest.mark.parametrize("ses", [np.zeros(5 * SR, np.float32), np.zeros(0, np.float32), adim_sesi([]), adim_sesi([1.0, 2.6]),
                                 adim_sesi([0.4, 0.62, 1.5, 1.9, 2.9, 3.1, 4.4]), adim_sesi([0.5 + 0.1 * i for i in range(40)])])
def test_duzensiz_ses_adim_sayilmaz(ses):
    assert ayak.vuruslar(ses, SR) == []


def test_uyum():
    t = (np.arange(120) - 0.5) / 24
    kosan = np.sin(2 * np.pi * (t - 0.5) / 0.32) + np.random.default_rng(1).standard_normal(120) * 0.2
    assert ayak.uyum(kosan, KOSU) > 0.95
    assert ayak.uyum(kosan, [0.5 + 0.41 * i for i in range(11)]) < 0.4        # başka tempo
    assert ayak.uyum(np.zeros(120), KOSU) == ayak.uyum(kosan[:20], KOSU) == ayak.uyum(kosan, []) == 0.0
    assert ayak.uyum(np.random.default_rng(2).standard_normal(120), KOSU) < ayak.UYUM


@pytest.fixture(scope="module")
def klip(tmp_path_factory):
    """0,32 sn'de bir inip kalkan desen: koşan adamın gövdesi."""
    k = tmp_path_factory.mktemp("ayak")
    desen = np.random.default_rng(3).integers(0, 255, (24, 14), np.uint8).repeat(16, 0).repeat(16, 1)
    kare = [np.roll(desen, int(round(5 * np.sin(2 * np.pi * (i / 24 - 0.5) / 0.32))), 0)[32:352, :] for i in range(120)]
    yol = str(k / "p.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "224x320", "-r", "24", "-i", "-", "-pix_fmt", "yuv420p", yol],
                   input=np.stack(kare).tobytes(), check=True)
    return yol


def ses_yaz(yol, x):
    with wave.open(yol, "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(SR)
        f.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


OKU = lambda yol: (mk.oku(yol), SR)       # noqa: E731


def test_goruntuyle_ayni_anda_gelen_adim_konur(klip):
    p = [prompt("He sprints along the wet cobblestones."), prompt("He pushes the heavy wooden door open.")]
    ses_yaz(klip + ".ses.wav", adim_sesi(KOSU))
    adim, ozet = ayak.adimlar(p, [klip, klip], 1.1, 5.0, OKU)
    assert np.allclose([t for t, _ in adim], np.array([t for t in KOSU if t < 4.95]) * 1.1, atol=0.03) and {z for _, z in adim} == {"tas"}
    assert ozet.startswith("1. sahne tas 14 adım") and "2. sahne" not in ozet
    ikinci, _ = ayak.adimlar(p[::-1], [klip, klip], 1.0, 5.0, OKU)
    assert min(t for t, _ in ikinci) > 5
    ses_yaz(klip + ".ses.wav", adim_sesi([0.4 + 0.45 * i for i in range(10)]))      # düzenli ama görüntüdeki adım değil
    assert ayak.adimlar(p, [klip, klip], 1.0, 5.0, OKU)[0] == []
    ses_yaz(klip + ".ses.wav", adim_sesi([]))
    assert ayak.adimlar(p, [klip, klip], 1.0, 5.0, OKU) == ([], "1. sahne yok (vuruş yok)")
    Path(klip + ".ses.wav").unlink()                                                 # Wan parçasının sesi yoktur
    assert ayak.adimlar(p, [klip, klip], 1.0, 5.0, OKU) == ([], "")


def test_yanindaki_hayvanin_ayaklari_insana_yazilmaz(klip):
    """İki kişi ve bir hayvan taş sokakta yürüyor: saniyede üç vuruş eşeğin ayaklarıdır, insan adımı çalarsa yürüyen adam koşuyor gibi duyulur."""
    ses_yaz(klip + ".ses.wav", adim_sesi(KOSU))
    p = [prompt("He walks along the wet cobblestones beside a grey donkey.")]
    assert ayak.zeminler(p) == ["tas"]
    assert ayak.adimlar(p, [klip], 1.0, 5.0, OKU) == ([], "1. sahne yok (vuruş 0.32 sn'de bir, yürüyüş değil)")
    for eylem in ("He hurries along the wet cobblestones.", "He runs along the wet cobblestones beside a grey donkey."):
        assert len(ayak.adimlar([prompt(eylem)], [klip], 1.0, 5.0, OKU)[0]) == 14, eylem


def test_kayitlar():
    kat = ayak._katalog()
    assert {k["dosya"] for k in kat} == {f.name for f in ayak.DIZIN.glob("*.opus")}
    assert {k["tur"] for k in kat} <= {*ayak._MALZEME, "su"}
    assert sum(f.stat().st_size for f in ayak.DIZIN.iterdir()) < 4e5
    h = int(ayak.HUCRE_SN * SR)
    for k in kat:
        assert k["lisans"] == "CC0-1.0" or k["yukleyen"] and "publicdomain" in k["beyan"]      # docs/ses_kutuphanesi.md
        x = mk.oku(str(ayak.DIZIN / k["dosya"]))
        x = x[:len(x) // h * h].reshape(-1, h)
        assert len(x) == k["ornek"] >= 12 and np.abs(x).max() < 0.9
        en = np.sqrt([np.convolve(c ** 2, np.ones(2400) / 2400, "valid").max() for c in x])
        assert abs(20 * np.log10(np.median(en) / ayak.HUCRE_RMS)) < 1.5 and en.max() / en.min() < 6
        assert np.abs(x[:, :48]).max() < 0.03 and np.abs(x[:, -48:]).max() < 0.03                # hücre sessiz başlar ve biter


def test_iz_adimlari_yerine_koyar_ve_sozun_altinda_kisar():
    n = 10 * SR
    soz = np.zeros(n, np.float32)
    soz[:4 * SR] = np.sin(np.arange(4 * SR) * 0.03) * 0.2
    x = ayak.iz(soz, [(1.0, "tas"), (2.0, "tas"), (7.0, "tas"), (8.0, "tas")], SR, mk.oku, 5)
    assert x.shape == (n, 1) and np.isfinite(x).all()
    guc = lambda t: float(np.sqrt((x[int((t - 0.02) * SR):int((t + 0.2) * SR)] ** 2).mean()))   # noqa: E731
    assert guc(5.5) == 0 and guc(7) > 2 * guc(1) > 0 and guc(8) > 2 * guc(2) > 0
    bas = int(np.argmax(np.abs(x[6 * SR:8 * SR - 4800, 0]) > 0.3 * np.abs(x[6 * SR:8 * SR - 4800, 0]).max())) / SR + 6
    assert abs(bas - 7.0) < 0.03


def test_lisanssiz_kayit_calinmaz(tmp_path, monkeypatch):
    kat = [{**k, "lisans": "CC-BY-4.0"} for k in ayak._katalog()]
    monkeypatch.setattr(ayak, "_katalog", lambda: kat)
    with pytest.raises(ValueError, match="lisans"):
        ayak.iz(np.zeros(SR, np.float32), [(0.2, "tas")], SR, mk.oku)


def test_miks(klip, tmp_path):
    p = [prompt("He sprints along the wet cobblestones."), prompt("He pushes the heavy wooden door open.")]
    yer = oa.Yerlesim([], 1.0, 1.0, 0.0, 10.0)
    ses_yaz(klip + ".ses.wav", adim_sesi(KOSU))
    a, b = str(tmp_path / "a.wav"), str(tmp_path / "b.wav")
    assert "ayak sesi: 1. sahne tas 14 adım" in oa.miks_yaz([], yer, "korku", [5.0], a, 1, p, [klip, klip])
    assert "ayak" not in oa.miks_yaz([], yer, "korku", [5.0], b, 1, p)
    x, y = mk.oku(a), mk.oku(b)
    k = (x[6 * SR:] @ y[6 * SR:]) / (y[6 * SR:] @ y[6 * SR:])       # ikinci sahnede adım yok: yalnız genel düzey değişmiş olabilir
    assert np.abs(x[6 * SR:] - k * y[6 * SR:]).max() < 0.02 < np.abs(x[:5 * SR] - k * y[:5 * SR]).max()
    (Path(klip + ".ses.wav")).write_bytes(b"bozuk")                 # bozuk ses videoyu düşürmez
    assert "adım sesi atlandı" in oa.miks_yaz([], yer, "korku", [5.0], b, 1, p, [klip, klip])


def test_uretim_klipleri_mikse_verir():
    kaynak = (KOK / "video/otonom_uretim.py").read_text(encoding="utf-8")
    assert "render.parca_promptlari(k.prompt, k.parca), k.parcalar, k.muzik, basa_don, k.muzik_dosya)" in kaynak
    assert json.loads((ayak.DIZIN / "katalog.json").read_text(encoding="utf-8"))
