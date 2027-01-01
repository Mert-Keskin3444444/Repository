"""Olay sesi: metin, klibin sesi ve görüntü üçü birden aynı anı gösterirse konur; biri eksikse sessiz."""
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "video"), str(KOK / "video/runpod")]

import muzik_kutuphanesi as mk  # noqa: E402
import otonom_anlatilan  # noqa: E402
import otonom_audio as oa  # noqa: E402
import otonom_olay as olay  # noqa: E402

SR = 48000
KAHRAMAN = "A young man, 1.82 m tall, with short dark hair. He wears a blue denim jacket, worn jeans and brown boots."
YER = "A narrow stone corridor at dusk, a cracked wall, one tall window and one heavy wooden door."
STIL = "Real live-action film frame shot on 35mm, shallow depth of field, natural film grain, restrained color."
OKU = lambda yol: (mk.oku(yol), SR)       # noqa: E731


def prompt(eylem):
    return f"{KAHRAMAN} {YER} {eylem} {STIL}"


@pytest.mark.parametrize("eylem,beklenen", [
    ("The heavy wooden door slams shut behind him.", "kapi"),
    ("He turns and slams the old door.", "kapi"),
    ("He drops the heavy stone. It lands on the floor.", "tas"),
    ("He pushes the trembling stone, his shoulders tense.", "tas"),
    ("The wall suddenly cracks from top to bottom.", "catlak"),
    ("The window shatters into pieces.", "cam"),
    ("He smashes the tall mirror with his elbow.", "cam"),
    ("He slowly opens the wooden door.", None),                 # gıcırtının anı okunamıyor
    ("The car door slams shut.", None),
    ("The rusted iron door slams shut.", None),
    ("He almost drops the stone.", None),
    ("He drops the stone into the water.", None),
    ("Loose stones tumble down the slope.", None),              # art arda çok vuruş
    ("He drops the lantern on the stone floor.", None),
    ("He crosses the stone bridge and drops his bag.", None),
    ("He pushes the stone door open.", None),
    ("The ice wall cracks.", None),
    ("Dawn breaks behind the window.", None),
    ("He falls to his knees by the stone wall.", None),
    ("The stone falls silent.", None),
    ("He shuts his eyes near the door.", None),
    ("The mirror breaks the light into rainbows.", None),
    ("The river splits the rock.", None),
    ("The door shuts out the noise.", None),
    ("The window bursts into golden light.", None),
    ("The bottle breaks the silence.", None),
    ("He throws the stone wall a glance.", None),
    ("The wooden door slams against the wall.", "kapi"),
    ("The door slams loudly.", "kapi"),
    ("The heavy rock tumbles down the slope.", "tas"),
    ("The pillar cracks apart.", "catlak"),
    ("The basalt slab fractures further, a cascade of dust spilling outward.", "catlak"),
    ("The glass breaks under his boot.", "cam"),
    ("He splits the rock with a hammer.", "catlak"),
])
def test_metin(eylem, beklenen):
    assert olay.olay(eylem) == beklenen


def test_yer_tarifi_olay_sayilmaz():
    assert olay.olaylar([prompt("He stands still."), prompt("The door slams shut behind him."), prompt("He looks up.")]) == [None, "kapi", None]


def vurus_sesi(anlar, sure=5.0, tohum=0):
    r = np.random.default_rng(tohum)
    x, n = r.standard_normal(int(sure * SR)) * 0.002, int(0.15 * SR)
    for t, g in anlar:
        b = int(t * SR)
        x[b:b + n] += (r.standard_normal(n) * np.exp(-np.arange(n) / (0.03 * SR)) * g)[:len(x) - b]
    return x.astype(np.float32)


def test_vurus_tek_ve_baskin_olmali():
    assert abs(olay.vurus(vurus_sesi([(1.7, 0.2)]), SR) - 1.7) < 0.03
    assert abs(olay.vurus(vurus_sesi([(1.7, 0.2), (3.1, 0.03)]), SR) - 1.7) < 0.03
    assert olay.vurus(vurus_sesi([(1.7, 0.2), (3.1, 0.18)]), SR) is None        # iki vuruş: hangisi belli değil
    assert olay.vurus(vurus_sesi([(1.7, 0.005)]), SR) is None                   # gürültüden az çıkıyor
    assert olay.vurus(np.zeros(SR, np.float32), SR) is None and olay.vurus(np.zeros(10, np.float32), SR) is None


def test_soz_ve_ortam_sesi_vurus_sayilmaz():
    yollar = [*sorted((KOK / "video/anlaticilar").glob("*.wav"))[:4], *sorted((KOK / "video/ortam").glob("*.opus"))[:6], *(KOK / "video/ortam/ayak").glob("*.opus")]
    assert len(yollar) == 15
    for yol in yollar:
        assert olay.vurus(mk.oku(str(yol))[:5 * SR], SR) is None, yol.name


DURAN = 1.75


@pytest.fixture(scope="module")
def klip(tmp_path_factory):
    """5 sn'lik görüntü: desenli bir levha hızla kayar, 1,75. saniyede aniden durur."""
    desen = np.random.default_rng(3).integers(0, 255, (16, 8), np.uint8).repeat(10, 0).repeat(10, 1)
    kare = np.full((120, 320, 224), 90, np.uint8)
    for i in range(120):
        y = min(150, int(150 - 9 * max(0, DURAN * 24 - i)))
        if y > -160:
            kare[i, max(0, y):y + 160, 70:150] = desen[max(0, -y):]
    yol = str(tmp_path_factory.mktemp("olay") / "p.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "224x320", "-r", "24", "-i", "-", "-pix_fmt", "yuv420p", yol],
                   input=kare.tobytes(), check=True)
    return yol


def ses_yaz(yol, x):
    with wave.open(yol, "wb") as f:
        f.setnchannels(1), f.setsampwidth(2), f.setframerate(SR)
        f.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def test_goruntudeki_an(klip):
    assert min(abs(t - DURAN) for t in olay.anlar(klip, -1)) < 0.1
    assert all(abs(t - DURAN) > 0.15 for t in olay.anlar(klip, 1))


def test_uc_kanit_birden_aranir(klip):
    p = [prompt("He stands still."), prompt("He drops the heavy stone.")]
    ses_yaz(klip + ".ses.wav", vurus_sesi([(1.7, 0.2)]))
    bulunan, ozet = olay.plan(p, [klip, klip], 1.1, 5.0, OKU)
    assert len(bulunan) == 1 and bulunan[0][1] == "tas" and abs(bulunan[0][0] - 6.7 * 1.1) < 0.04 and ozet.startswith("2. sahne tas 1.")
    ses_yaz(klip + ".ses.wav", vurus_sesi([(3.2, 0.2)]))                        # ses başka anda
    assert olay.plan(p, [klip, klip], 1.0, 5.0, OKU)[0] == [] and "görüntü" in olay.plan(p, [klip, klip], 1.0, 5.0, OKU)[1]
    ses_yaz(klip + ".ses.wav", vurus_sesi([]))
    assert olay.plan(p, [klip, klip], 1.0, 5.0, OKU) == ([], "2. sahne tas yok (tek vuruş yok)")
    assert olay.plan(p[:1] * 2, [klip, klip], 1.0, 5.0, OKU) == ([], "")        # metinde olay yok
    Path(klip + ".ses.wav").unlink()                                            # Wan parçasının sesi yoktur
    assert olay.plan(p, [klip, klip], 1.0, 5.0, OKU) == ([], "")


SISE = "the sulfur bottle, a short thick amber glass bottle with a cork."
VAZO = "the vase, a tall blue ceramic vase with a chipped rim."


def kirik_film(esya, *eylemler):
    """Kırılan ana eşyanın metnini üretimdeki kural yazar: cümlesi değişirse ses susmasın diye burada ikisi birlikte denenir."""
    from otonom_kirik import kirik_hafizasi
    return kirik_hafizasi(" ||| ".join(f"{KAHRAMAN} {YER} Key object: {esya} {e} {STIL}" for e in eylemler))[0].split(" ||| ")


@pytest.mark.parametrize("esya,eylem,tur", [
    (SISE, "He snaps the bottle against the iron rim of the forge.", "cam"),
    (VAZO, "He smashes the vase on the stone floor.", "seramik"),
    ("the teacup, a white and blue porcelain teacup.", "He drops the teacup, and the teacup shatters.", "seramik"),
    ("the figurine, a small white marble figurine.", "He smashes the figurine on the stone floor.", None),       # mermer için kayıt yok
])
def test_kirilan_esyanin_sesi_kesmede(esya, eylem, tur):
    ad = esya.split(",")[0]
    p = kirik_film(esya, f"He lifts {ad}.", eylem, "He walks away.")
    assert "lie scattered" in p[1]
    assert olay.kirilma(p) == (tur and (1, tur))
    assert olay.kirilma([p[0], p[0], p[1], p[1], p[2]]) == (tur and (2, tur))            # sahne iki parçaysa ilkinin başında
    assert olay.kirilma(p[1:]) is None                                                   # film parçalarla açılıyor: önünde kesme yok
    assert olay.kirilma(p, ["", "nesne", ""]) is None                                    # denetçi eşyayı hâlâ sağlam görmüş
    assert olay.kirilma(p, ["nesne", "eylem", ""]) == (tur and (1, tur))


def test_kirilmayan_filmde_kesmeye_ses_konmaz():
    assert olay.kirilma(kirik_film(SISE, "He lifts the bottle.", "He sets the bottle down.", "He walks away.")) is None
    assert olay.kirilma([prompt("He waits."), prompt("Shards of glass lie scattered on the floor."), prompt("A broken bottle lies near him.")]) is None


def test_kirilma_mikste_kesmenin_ustunde(tmp_path):
    p = kirik_film(SISE, "He lifts the bottle.", "He smashes the bottle against the iron rim.", "He walks away.")
    assert olay.plan(p, [], 1.1, 5.0, OKU) == ([(5.5, "cam")], "2. sahne cam kesmede")
    klasor = tmp_path / "is"
    klasor.mkdir()
    a, b, yer = str(klasor / "a.wav"), str(klasor / "b.wav"), oa.Yerlesim([], 1.0, 1.0, 0.0, 15.0)
    assert "olay sesi: 2. sahne cam kesmede" in oa.miks_yaz([], yer, "korku", [5.0, 10.0], a, 1, p, muzik_duzeyi="yok")
    x = mk.oku(a)
    en = lambda s, e: float(np.abs(x[int(s * SR):int(e * SR)]).max())       # noqa: E731
    assert en(5.0, 5.3) > 4 * en(4.0, 4.9)
    (klasor / "kareler.json").write_text('{"gecmeyen": ["", "nesne", ""]}', encoding="utf-8")       # karede şişe hâlâ sağlam
    assert "olay" not in oa.miks_yaz([], yer, "korku", [5.0, 10.0], b, 1, p, muzik_duzeyi="yok")


def test_kayitlar():
    kat = olay._katalog()
    assert {k["dosya"] for k in kat} == {f.name for f in olay.DIZIN.glob("*.opus")} and {k["tur"] for k in kat} == {*olay._OLAY, *olay._VURULAN, "seramik", *otonom_anlatilan._KAYNAK, "yavru_kopek", "yikim", "can", "el_cani"}
    assert sum(f.stat().st_size for f in olay.DIZIN.iterdir()) < 4e5
    for k in kat:
        assert k["lisans"] == "CC0-1.0" or k["yukleyen"] and "publicdomain" in k["beyan"]      # docs/ses_kutuphanesi.md
        x = mk.oku(str(olay.DIZIN / k["dosya"]))
        en = np.sqrt(np.convolve(x ** 2, np.ones(2400) / 2400, "valid").max())
        assert abs(20 * np.log10(en / olay.KAYIT_RMS)) < 1 and np.abs(x).max() < 0.95
        assert np.abs(x[:10]).max() < 0.03 and np.abs(x[-10:]).max() < 0.03                    # sessiz başlar ve biter
        for t in k["vurus"] if isinstance(k["vurus"], list) else [k["vurus"]]:
            if k["tur"] in {*otonom_anlatilan._KAYNAK, "yavru_kopek"}:                                         # miyav ve cıvıltı yükselerek başlar
                assert np.abs(x[int(t * SR):int((t + 0.3) * SR)]).max() > 0.3 * np.abs(x).max()
                continue
            v = int(t * SR)
            assert np.abs(x[v:v + 4800]).max() > (0.4 if isinstance(k["vurus"], list) else 0.6) * np.abs(x).max()      # vuruş yazılan yerde


def test_iz_vurusu_ana_koyar_ve_sozun_altinda_kisar():
    n = 10 * SR
    soz = np.zeros(n, np.float32)
    soz[:4 * SR] = np.sin(np.arange(4 * SR) * 0.03) * 0.2
    x = olay.iz(soz, [(0.1, "catlak"), (2.0, "tas"), (7.0, "tas"), (9.9, "kapi")], SR, mk.oku)
    assert x.shape == (n, 1) and np.isfinite(x).all() and np.abs(x).max() < 0.7
    guc = lambda t: float(np.sqrt((x[int((t - 0.02) * SR):int((t + 0.3) * SR)] ** 2).mean()))   # noqa: E731
    assert guc(5) == 0 and guc(7) > 2 * guc(2) > 0
    parca = np.abs(x[int(6.5 * SR):int(7.6 * SR), 0])
    assert abs(int(np.argmax(parca > 0.5 * parca.max())) / SR + 6.5 - 7.0) < 0.03


def test_lisanssiz_kayit_calinmaz(monkeypatch):
    kat = [{**k, "lisans": "CC-BY-4.0"} for k in olay._katalog()]
    monkeypatch.setattr(olay, "_katalog", lambda: kat)
    with pytest.raises(ValueError, match="lisans"):
        olay.iz(np.zeros(SR, np.float32), [(0.2, "tas")], SR, mk.oku)


def test_miks(klip, tmp_path):
    p = [prompt("He drops the heavy stone."), prompt("He stands still.")]
    yer = oa.Yerlesim([], 1.0, 1.0, 0.0, 10.0)
    ses_yaz(klip + ".ses.wav", vurus_sesi([(1.7, 0.2)]))
    a, b = str(tmp_path / "a.wav"), str(tmp_path / "b.wav")
    assert "olay sesi: 1. sahne tas 1." in oa.miks_yaz([], yer, "korku", [5.0], a, 1, p, [klip, klip])
    assert "olay" not in oa.miks_yaz([], yer, "korku", [5.0], b, 1, p)
    x, y = mk.oku(a), mk.oku(b)
    k = (x[6 * SR:] @ y[6 * SR:]) / (y[6 * SR:] @ y[6 * SR:])       # ikinci sahnede olay yok: yalnız genel düzey değişmiş olabilir
    assert np.abs(x[6 * SR:] - k * y[6 * SR:]).max() < 0.02 < np.abs(x[SR:3 * SR] - k * y[SR:3 * SR]).max()
    Path(klip + ".ses.wav").write_bytes(b"bozuk")                   # bozuk ses videoyu düşürmez
    assert "olay sesi atlandı" in oa.miks_yaz([], yer, "korku", [5.0], b, 1, p, [klip, klip])


@pytest.mark.parametrize("eylem,beklenen", [
    ("He swings the axe upward, muscles straining, as he strikes the wooden beam.", "odun"),
    ("He chops the firewood.", "odun"),
    ("She swings the hatchet at the log.", "odun"),
    ("He strikes the glowing blade with the hammer.", "ors"),
    ("He hammers the red-hot steel on the anvil.", "ors"),
    ("The smith brings the hammer down on the anvil.", "ors"),
    ("The old man hammers a copper bowl on the anvil.", "ors"),
    ("He swings the sledgehammer into the stone wall.", None),          # taş, çivi, zil: kaydı yok
    ("He hammers the nail into the plank.", None),
    ("He strikes the bell with the hammer.", "el_cani"),
    ("He chops vegetables.", None),
    ("He pounds on a heavy wooden door.", None),                        # yumruk, balta değil
    ("He swings the axe into the frozen log.", None),
    ("He almost strikes the wooden beam with the axe.", None),
    ("He swings the axe and the beam breaks.", None),                   # sonucu yazılan vuruş bir kez olur
    ("He strikes the wooden beam with the axe. He is deep underwater, the seabed below.", None),
    ("He lifts the axe. He strikes the wooden beam with the axe.", None),       # klip ilk cümlenin işini gösterir
])
def test_vurulan_malzeme(eylem, beklenen):
    assert olay.olaylar([prompt("He stands still."), prompt(eylem), prompt("He looks up.")])[1] == beklenen


INEN = (0.9, 1.9, 2.8, 3.9)


@pytest.fixture(scope="module")
def vuran(tmp_path_factory):
    """5 sn'lik görüntü: desenli bir levha dört kez hızla iner ve aniden durur, arada yavaşça kalkar."""
    desen = np.random.default_rng(3).integers(0, 255, (16, 8), np.uint8).repeat(10, 0).repeat(10, 1)
    kare = np.full((120, 320, 224), 90, np.uint8)
    for i in range(120):
        kalan = min((v - i / 24 for v in INEN if v > i / 24), default=9)
        gecen = min((i / 24 - v for v in INEN if v <= i / 24), default=9)
        y = int(150 - (450 * kalan if kalan < 0.2 else min(90, max(0, 100 * (gecen - 0.25)))))
        kare[i, y:y + 160, 70:150] = desen
    yol = str(tmp_path_factory.mktemp("vuran") / "p.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", "224x320", "-r", "24", "-i", "-", "-pix_fmt", "yuv420p", yol],
                   input=kare.tobytes(), check=True)
    return yol


def test_ust_uste_vuruslar():
    assert np.abs(np.array(olay.vuruslar(vurus_sesi([(t, 0.2) for t in INEN]), SR)) - INEN).max() < 0.03
    assert len(olay.vuruslar(vurus_sesi([(0.9, 0.2), (1.9, 0.15), (2.8, 0.1), (3.9, 0.02)]), SR)) == 3     # sonuncusu ötekilere göre çok hafif: çıtırtı
    assert olay.vuruslar(vurus_sesi([(1.7, 0.2)]), SR) == [] == olay.vuruslar(vurus_sesi([]), SR)            # bir kez: savrulup kalan balta
    assert olay.vuruslar(np.zeros(SR, np.float32), SR) == [] == olay.vuruslar(np.zeros(10, np.float32), SR)


def test_soz_ust_uste_vurus_sayilmaz():
    for yol in sorted((KOK / "video/anlaticilar").glob("*.wav")):
        assert olay.vuruslar(mk.oku(str(yol))[:5 * SR], SR) == [], yol.name


def test_balta_goruntuyle_kilitlenirse_duyulur(vuran, klip, tmp_path):
    p = [prompt("He stands still."), prompt("He swings the axe as he strikes the wooden beam.")]
    ses_yaz(vuran + ".ses.wav", vurus_sesi([(t - 0.05, 0.2) for t in INEN]))
    bulunan, ozet = olay.plan(p, [vuran, vuran], 1.1, 5.0, OKU)
    assert ozet == "2. sahne odun 4 vuruş kilit 1.00" and {t for _, t in bulunan} == {"odun"}
    assert np.abs(np.array([a for a, _ in bulunan]) - (np.array(INEN) - 0.05 + 5) * 1.1).max() < 0.04
    a, b, yer = str(tmp_path / "a.wav"), str(tmp_path / "b.wav"), oa.Yerlesim([], 1.0, 1.0, 0.0, 10.0)
    assert "olay sesi: 2. sahne odun 4 vuruş" in oa.miks_yaz([], yer, "korku", [5.0], a, 1, p, [vuran, vuran], muzik_duzeyi="yok")
    x = mk.oku(a)
    en = lambda s, e: float(np.abs(x[int(s * SR):int(e * SR)]).max())       # noqa: E731
    assert all(en(5 + t - 0.1, 5 + t + 0.1) > 4 * en(5 + t + 0.45, 5 + t + 0.7) for t in INEN)
    ses_yaz(vuran + ".ses.wav", vurus_sesi([(t, 0.2) for t in (0.4, 1.4, 2.35, 3.4, 4.5)]))        # ses, balta kalkarken vuruyor
    assert olay.plan(p, [vuran, vuran], 1.0, 5.0, OKU)[0] == []
    ses_yaz(klip + ".ses.wav", vurus_sesi([(1.7, 0.2)]))                                            # bir kez savrulan balta: 31 Aralık, b5t229ac
    assert olay.plan(p, [klip, klip], 1.0, 5.0, OKU) == ([], "2. sahne odun yok (üst üste vuruş yok)")
    Path(klip + ".ses.wav").unlink()
    assert "olay" not in oa.miks_yaz([], yer, "korku", [5.0], b, 1, [prompt("He strikes the stone wall with the hammer.")] * 2, [vuran, vuran], muzik_duzeyi="yok")


def test_iz_art_arda_ayni_vurusu_calmaz():
    x = olay.iz(np.zeros(6 * SR, np.float32), [(1.0, "odun"), (2.0, "odun"), (3.0, "odun"), (5.9, "odun")], SR, mk.oku)[:, 0]
    a, b, c = (x[int((t - 0.03) * SR):int((t + 0.4) * SR)] for t in (1.0, 2.0, 3.0))
    assert min(np.abs(v).max() for v in (a, b, c)) > 0.02
    for u, v in ((a, b), (b, c)):
        assert np.abs(np.correlate(u, v[2400:-2400], "valid")).max() < 0.6 * np.linalg.norm(u) * np.linalg.norm(v)
    assert np.abs(x[int(1.5 * SR):int(1.9 * SR)]).max() < 1e-3          # her vuruş kendi sonunda biter, sonraki vuruş ardına takılmaz


@pytest.mark.parametrize("eylem,beklenen", [
    ("Behind them, the massive stone bridge collapses with a heavy, grinding thud, sending clouds of grey dust into the air.", "yikim"),
    ("He and the dog scramble from right to left toward the drop as the bridge collapses.", "yikim"),       # taş olduğu yer tarifinden anlaşılır
    ("Large stone blocks crash onto the ground behind them.", "yikim"),
    ("Stones crash down from the cliff behind her.", "yikim"),
    ("The lighthouse begins to crumble, stones falling into the sea below.", "yikim"),
    ("The ceiling caves in.", "yikim"),
    # Yıkılmış, ahşap, küçük, suya düşen, olmayan çöküş; yığılan insan
    ("The collapsed arch dominates the background.", None),
    ("The crumbling arch looms behind him.", None),
    ("The burning log bridge collapses into the water.", None),
    ("The wooden bridge collapses.", None),
    ("The snow wall crumbles around his weight.", None),
    ("Loose stones tumble into the river from the ledge.", None),
    ("The arch almost collapses.", None),
    ("She collapses into him, her face glowing with relief.", None),
    ("A small toy tower topples.", None),
    ("The tower rises above them.", None),
    ("The ruler of the castle falls down on the grass.", None),
    ("The old man near the stone wall collapses.", None),
    ("The wall of the castle collapses.", "yikim"),
    ("The guard at the gate shouts as the stone tower collapses.", "yikim"),
    # Omuzlanan kapı açılır, tünel mağaraya çıkar: çökme değil (cy4ya4ut)
    ("He finally feels the gate give way, his shoulders relax.", None),
    ("The stone gate finally gives way and swings inward.", None),
    ("The tunnel gives way to a vast cavern.", None),
    ("The stone wall gives way under his palm, revealing a hidden room.", None),
    ("The stone bridge gives way beneath them.", "yikim"),
    ("The ancient gate collapses behind him.", "yikim"),
    ("The gate gives way as the stone tower collapses.", "yikim"),
    # Çan
    ("He stands in the boat, swinging the brass bell with all his strength.", "el_cani"),
    ("He swings the brass bell with his right hand.", "el_cani"),
    ("He runs down the steps, the brass bell swinging in his right hand.", "el_cani"),
    ("The captain rings the old ship's bell.", "el_cani"),
    ("The boy pulls the heavy bell rope, causing the giant bell to swing.", "can"),
    ("The church bell tolls.", "can"),
    ("The bell of the church rings.", "can"),
    ("The distant bell of the village church tolls softly, while a lone gull circles above.", "uzak_can"),
    ("The church bell tolls in the distance.", "uzak_can"),
    ("The distant bell tower rises above the roofs.", None),
    ("The distant bells never ring.", None),
    ("The boy's bicycle bell rings far away.", None),
    ("The bell of the tower rings out. The great bell swings above him.", "can"),
    ("He lowers the brass bell onto his knees. The bell rocks once and settles.", None),
    ("He pulls the hemp rope with both arms wrapped around the brass bell.", None),
    ("The cat walks past a small brass bell.", None),
    ("Sunlight glints off the silver bell.", None),
    ("The small silver bell rings on the cat's collar.", None),
    ("She rings the doorbell. He rings the bicycle bell.", None),
    ("He never rings the brass bell.", None),
    ("He chops the bell pepper and swings the basket.", None),
    ("The phone rings.", None),
    ("He strikes a match near the bell.", None),
    ("She strikes a pose beside the brass bell.", None),
    ("He swings the lantern under the great bell.", None),
    ("He strikes the old brass bell with a hammer.", "el_cani"),
])
def test_coken_yapi_ve_can(eylem, beklenen):
    assert olay.olaylar([prompt(eylem), prompt("He stands still.")]) == [beklenen, None]


def test_cokme_patlamaya_can_salinima_konur(vuran, klip):
    p = [prompt("He stands still."), prompt("The massive stone arch collapses behind him."), prompt("The massive stone arch collapses behind him.")]
    Path(klip + ".ses.wav").unlink(missing_ok=True)
    assert olay.plan(p, [klip] * 3, 1.1, 5.0, OKU) == ([(5.5, "yikim")], "2. sahne çökme sahnenin başında")       # ikinci parçada yeniden çökmez
    x = np.random.default_rng(1).normal(0, 1, 5 * SR).astype(np.float32) * 0.004
    x[int(1.5 * SR):int(3.5 * SR)] *= 40
    ses_yaz(klip + ".ses.wav", x)
    (t, tur), = olay.plan(p, [klip] * 3, 1.0, 5.0, OKU)[0]
    assert tur == "yikim" and abs(t - 6.5) < 0.1
    ses_yaz(klip + ".ses.wav", vurus_sesi([(1.7, 0.2)]))                        # tek kısa vuruş çöküntü değildir
    assert olay.plan(p, [klip] * 3, 1.0, 5.0, OKU)[0] == [(5.0, "yikim")]
    Path(klip + ".ses.wav").unlink()
    c = [prompt("He swings the brass bell with his right hand.")]
    bulunan, ozet = olay.plan(c, [vuran], 1.0, 5.0, OKU)
    assert "düzenli" not in ozet and all(min(abs(t - v) for t, _ in bulunan) < 0.1 for v in INEN)
    bulunan, ozet = olay.plan(c, [klip], 1.0, 5.0, OKU)                         # görüntü bir kez duruyor: çan düzenli çalar
    assert "düzenli" in ozet and len(bulunan) == 7 and all(0 < t < 4.8 for t, _ in bulunan)


def test_uzaktaki_can_kisik_boguk_ve_goruntuden_bagimsiz(vuran):
    """bvjcs0b9 (31 Aralık 21:00): son sahnede "The distant bell of the village church tolls softly" yazıyordu, çan hiç duyulmuyordu."""
    bulunan, ozet = olay.plan([prompt("The distant bell of the village church tolls softly.")], [vuran], 1.0, 5.0, OKU)
    assert bulunan == [(0.6, "uzak_can"), (3.0, "uzak_can")] and "uzaktan" in ozet
    sessiz = np.zeros(6 * SR, np.float32)
    yakin, uzak = (olay.iz(sessiz, [(1.0, ad)], SR, mk.oku)[:, 0] for ad in ("can", "uzak_can"))
    f = np.fft.rfftfreq(len(yakin), 1 / SR)
    guc = lambda x, a, b: float((np.abs(np.fft.rfft(x)[(f >= a) & (f < b)]) ** 2).sum())       # noqa: E731
    assert 0.02 < guc(uzak, 100, 800) / guc(yakin, 100, 800) < 0.4 and guc(uzak, 4000, 12000) / guc(yakin, 4000, 12000) < 0.02
    assert np.abs(olay.iz(sessiz, [(4.5, "can")], SR, mk.oku)[-50:]).max() < 0.002          # çınlama videonun sonunda kesilmez, söner


def test_cokme_ve_can_mikste_duyulur_sozu_ortmez(klip, tmp_path):
    yer, m = oa.Yerlesim([], 1.0, 1.0, 0.0, 10.0), str(tmp_path / "m.wav")
    for eylem, bas, son in (("The massive stone arch collapses behind him.", 5.0, 7.5), ("He swings the brass bell with his right hand.", 5.2, 9.5)):
        assert "olay sesi: 2. sahne ç" in oa.miks_yaz([], yer, "korku", [5.0], m, 1, [prompt("He stands still."), prompt(eylem)], [klip, klip], muzik_duzeyi="yok")
        x = mk.oku(m)
        guc = lambda a, b: float(np.sqrt((x[int(a * SR):int(b * SR)] ** 2).mean()))       # noqa: E731
        assert guc(bas, son) > 5 * guc(1.0, 4.5)
    soz = np.zeros(6 * SR, np.float32)
    soz[:] = np.sin(np.arange(6 * SR) * 0.03) * 0.2
    y = olay.iz(soz, [(1.0, "yikim"), (1.5, "el_cani")], SR, mk.oku)
    assert 20 * np.log10(np.sqrt((y[SR:3 * SR] ** 2).mean()) / 0.1414) < -12
