"""Ara plan: yakın plan sahnenin ortasına kesilir; videonun süresi, sözün yeri ve öteki kareler değişmez."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "tests"), str(KOK / "video"), str(KOK / "video/runpod")]

import otonom_kapak  # noqa: E402
import otonom_kurgu as kurgu  # noqa: E402
import otonom_render as r  # noqa: E402
import otonom_uretim as u  # noqa: E402
from test_otonom_uretim import _calistir  # noqa: E402

FFMPEG = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")


def _ara(*nolar):
    return [{"sahne": n, "prompt": f"ara {n}"} for n in nolar]


@pytest.mark.parametrize("nolar,sahne,secim", [
    ([2], 3, [1]), ([2, 5], 6, [1, 4]), ([5, 2], 6, [1, 4]), ([2, 4, 6], 6, [1, 3]),
    ([1], 3, []),                   # açılış bölünmez
    ([2, 3], 6, [1]),               # art arda iki sahneye konmaz
    ([3], 4, [2]), ([2], 2, []), ([4], 3, []), ([], 3, []),
])
def test_ara_plan_siniri_ve_yeri(nolar, sahne, secim):
    assert [no for no, _ in kurgu.ara_sec(_ara(*nolar), sahne)] == secim


def test_bozuk_kayit_ve_sade_kurgu():
    bozuk = [None, {"sahne": 2}, {"sahne": "x", "prompt": "a"}, {"sahne": 3, "prompt": " "}, {"sahne": "2", "prompt": "a |||  b"}]
    assert kurgu.ara_sec(bozuk, 3, "sinema") == [(1, "a b")]
    assert kurgu.ara_sec(_ara(2), 3, "sade") == kurgu.ara_sec(None, 3) == kurgu.ara_sec("x", 3) == []


def test_duzeni_bozan_ara_plan_atilir():
    """Kahramansız ya da stilsiz tek bir ara plan, bütün sahnelerin Wan metnini değiştiriyordu."""
    from otonom_hareket import hareket_metni
    bas = "A man with a short gray beard. He wears a yellow raincoat. The story takes place on a stone pier at dusk."
    stil = "Real live-action film still, natural grain."
    ana = [f"{bas} {e} {stil}" for e in ("He hauls the rope. A wide shot tracks him.", "He slips on the wet stone. A medium shot follows him.",
                                         "He grabs the ring. The camera pushes in.")]
    ayrinti = "The rope slides through the iron ring. Macro insert shot of the rope, gentle push-in."
    iyi = (1, f"{bas} {ayrinti} {stil}")
    oncesi = hareket_metni(ana)
    assert kurgu.bozmayan(ana, [iyi]) == [iyi]
    assert {x: m for x, m in hareket_metni([*ana, iyi[1]]).items() if x in ana} == oncesi
    for bozuk in (f"{ayrinti} {stil}", f"{bas} {ayrinti}", ayrinti, f"{bas.replace('gray', 'black')} {ayrinti} {stil}"):
        assert kurgu.bozmayan(ana, [(1, bozuk), (4, iyi[1])]) == [(4, iyi[1])]


def test_kesim_kisa_klipte_yapilmaz():
    assert kurgu.kesim(120, 120, 24) == (41, 84, 12)
    assert kurgu.kesim(84, 120, 24) is None and kurgu.kesim(120, 54, 24) is None


def _klip(yol, taban, kare=120):
    """Her karenin parlaklığı kendi numarasını söyler."""
    k = np.zeros((kare, 128, 72, 3), np.uint8) + (taban + np.arange(kare) // 2)[:, None, None, None].astype(np.uint8)
    r.video_yaz(k, str(yol), 24)
    return str(yol)


def _gri(yol):
    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(ham, np.uint8).reshape(-1, 72 * 128)


@FFMPEG
@pytest.mark.parametrize("uzatma", [1.0, 1.03])
def test_ara_plan_yalniz_kendi_karelerini_degistirir(tmp_path, uzatma):
    ana = [_klip(tmp_path / f"p{i}.mp4", 20 + 5 * i) for i in range(3)]
    ara = _klip(tmp_path / "ara.mp4", 170)
    out = str(tmp_path / "o.mp4")
    assert u.birlestir(ana, uzatma, out, [(1, ara)]) == [120, 161, 204, 240]
    beklenen = np.concatenate([_gri(p) for p in ana])
    beklenen[161:204] = _gri(ara)[12:55]
    assert np.array_equal(_gri(out), beklenen)
    assert u.olc(out)["fps"] == pytest.approx(24 / uzatma, abs=.01)
    assert u.birlestir(ana, uzatma, out, [(1, _klip(tmp_path / "kisa.mp4", 170, 40))]) == [120, 240]      # kısa klip: sahne bütün kalır


@FFMPEG
def test_ara_plan_klibin_en_hareketli_yerinden_kesilir(tmp_path):
    def klip(ad, hareketli, parlama=None):
        k = np.full((120, 128, 72, 3), 60, np.uint8)
        for i in range(120):
            y = 4 * sum(j in hareketli for j in range(i + 1)) % 96
            k[i, y:y + 32, 16:48] = 200
        if parlama:
            k[parlama] = 255
        r.video_yaz(k, str(tmp_path / ad), 24)
        return str(tmp_path / ad)
    assert kurgu.en_canli(klip("bas.mp4", range(20)), 24) == 0                  # dalga hemen patlıyor
    assert 50 <= kurgu.en_canli(klip("son.mp4", range(70, 120)), 24) <= 77      # geç başlayan hareket
    assert kurgu.en_canli(klip("hep.mp4", range(120)), 24) is None              # her yeri canlı: 0,5. saniye
    assert kurgu.en_canli(klip("parlama.mp4", range(120), 100), 24) is None     # tek karelik parlama hareket değil
    assert kurgu.en_canli(klip("donuk.mp4", ()), 24) is None
    assert kurgu.en_canli(str(tmp_path / "yok.mp4"), 24) is None
    ana, ara = _klip(tmp_path / "ana.mp4", 20), klip("ara.mp4", range(20))
    u.birlestir([ana, ana], 1.0, str(tmp_path / "o.mp4"), [(1, ara)])
    assert np.array_equal(_gri(str(tmp_path / "o.mp4"))[161:204], _gri(ara)[:43])


@FFMPEG
def test_ara_planin_rengi_sahnelerin_ortak_rengini_kaydirmaz(tmp_path):
    ana = [_klip(tmp_path / f"p{i}.mp4", 60 + 8 * i, 24) for i in range(3)]
    ara = _klip(tmp_path / "ara.mp4", 190, 24)
    lut = lambda: [Path(p + ".cube").read_text() for p in ana]
    u.renk_esitle(ana, "a ||| b ||| c", None, [])
    once = lut()
    notlar = []
    u.renk_esitle([*ana, ara], "a ||| b ||| c ||| d", None, notlar, 3)
    assert lut() == once and Path(ara + ".cube").exists() and "renk farkı" in notlar[0]


@FFMPEG
def test_kapak_ara_plandan_secilmez(tmp_path, monkeypatch):
    kareler = np.zeros((80, 20, 12, 3), np.uint8) + 90
    kareler[20:30, ::2] = 255                       # en keskin kareler ara planda
    monkeypatch.setattr(otonom_kapak, "_kareler", lambda *_: kareler)
    secilen = []
    monkeypatch.setattr(otonom_kapak, "yazi_yeri", lambda k, *_: secilen.append(int(k.max())) or (0., 0., 1., 1.))
    monkeypatch.setattr(otonom_kapak, "kapak_ass", lambda *_: "")
    monkeypatch.setattr(otonom_kapak.subprocess, "check_output", lambda *a, **k: "72x128")
    monkeypatch.setattr(otonom_kapak.subprocess, "run", lambda c, **k: Path(c[-1]).write_bytes(b"x"))
    f = otonom_kapak.ORNEK_FPS
    for disla in ((), [(20 / f, 30 / f)]):
        otonom_kapak.uret("v", "Bak", str(tmp_path / "k.jpg"), disla=disla)
    assert secilen == [255, 90]


def _uret(tmp_path, monkeypatch, gorsel_var=True, **ek):
    monkeypatch.setattr(u, "CIKTI", str(tmp_path))
    monkeypatch.setattr(u, "DIZILER", str(tmp_path / "dizi"))
    monkeypatch.setattr(u, "GPU_PYTHONLARI", ())
    monkeypatch.setattr(u, "gpu_sayisi", lambda: 1)
    monkeypatch.setattr(u.oa, "VOXCPM_PY", sys.executable)
    monkeypatch.setattr(u, "hedef_boyut", lambda coz, dikey: (144, 256))
    cizilen, asil = [], _calistir([3, 3, 3])

    def kareler(prompt, dikey, tohum, klasor, *_):
        if not gorsel_var:
            return None
        yol = Path(klasor, "kareler.json")
        yollar = []
        for i, _s in enumerate(prompt.split("|||")):
            yollar.append(str(Path(klasor, f"k{i}.png")))
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=gray:s=72x128", "-frames:v", "1", yollar[-1]], check=True)
        yol.write_text(json.dumps({"kareler": yollar}))
        return str(yol)

    def calistir(cmd, zaman, ortam):
        if "otonom_render.py" in cmd[1]:
            cizilen.append(cmd[cmd.index("--prompt") + 1])
        return asil(cmd, zaman, ortam)

    monkeypatch.setattr(u, "sahne_kareleri", kareler)
    s = u.uret_video("7", "a ||| b ||| c", "Bir. ||| İki. ||| Üç.", 15, "720p60", "oto", True, "Deniz", sys.executable, calistir,
                     lambda _: None, kapak="Bak!", **ek)
    return s, cizilen


@FFMPEG
def test_uctan_uca_ara_plan_sureyi_degistirmez(tmp_path, monkeypatch):
    s, cizilen = _uret(tmp_path, monkeypatch, ara_cekimler=_ara(2), kurgu="sinema")
    assert cizilen == ["a ||| b ||| c ||| ara 2"] and "ara plan: 2. sahne" in s["notlar"]
    assert s["yol"] and u.olc(s["yol"])["sure"] == pytest.approx(15, abs=.2)
    assert sum(p.endswith(".mp4") for p in s["parcalar"]) == 4         # ara planın dosyası da sonunda silinir


@FFMPEG
@pytest.mark.parametrize("gorsel_var,ek", [(True, {}), (True, {"ara_cekimler": _ara(2), "kurgu": "sade"}), (False, {"ara_cekimler": _ara(2)})])
def test_ara_plansiz_uretim_eskisi_gibi(tmp_path, monkeypatch, gorsel_var, ek):
    s, cizilen = _uret(tmp_path, monkeypatch, gorsel_var, **ek)
    assert s["yol"] and cizilen == ["a ||| b ||| c"] and not any(n.startswith("ara plan") for n in s["notlar"])
