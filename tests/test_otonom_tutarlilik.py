"""Sahneler arası görüntü tutarlılığı: ortak görsel, ilk kare seçimi, renk eşitleme, GPU'lara bölme ve yedek yollar."""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "video"), str(KOK / "video/runpod"), str(KOK / "tests")]

import otonom_kareler as k  # noqa: E402
import otonom_render as r  # noqa: E402
import otonom_renk as renk  # noqa: E402
import otonom_uretim as u  # noqa: E402
from test_otonom_uretim import _minik_pipe  # noqa: E402

FFMPEG = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
KAHRAMAN, DUNYA, STIL = "A tall man in a grey coat", "A ruined city, one brass compass, sunset", "Epic film look, 35mm grain"
OZEL = ["He opens his hand. Wind blows", "He climbs the stairs", "He looks at the sky. Birds pass"]
SAHNELER = [". ".join([KAHRAMAN, DUNYA, o, STIL]) + "." for o in OZEL]


# --- ortak tarif --------------------------------------------------------------
def test_worker_promptundan_ortak_tarif_ayrilir():
    bas, ozel, son = k.ortak_ayir(SAHNELER)
    assert bas == f"{KAHRAMAN}. {DUNYA}." and son == f"{STIL}."
    assert ozel == [o + "." for o in OZEL]
    assert all(x in k.ana_prompt(bas, ozel, son) for x in (KAHRAMAN, DUNYA, STIL)) and OZEL[0] not in k.ana_prompt(bas, ozel, son)
    for o in ozel:
        p = k.sahne_promptu(bas, o, son)
        assert p.startswith(k.KIMLIK) and all(x in p for x in (o, KAHRAMAN, DUNYA, STIL))


def test_ortak_tarif_yoksa_ya_da_sahneler_ayniysa_ozel_kisim_bos_kalmaz():
    assert k.ortak_ayir(["A cat.", "A dog."]) == ("", ["A cat.", "A dog."], "")
    assert k.ana_prompt(*k.ortak_ayir(["A cat.", "A dog."])) == "A cat."
    assert all(k.ortak_ayir(["A. B. C.", "A. B. C."])[1])
    assert k.ortak_ayir(["tek"]) == ("", ["tek"], "")


ODA, MERDIVEN = "Inside the small lantern room, tall windows", "Inside the stone stairwell"
YERLI = [". ".join(x) + "." for x in ((KAHRAMAN, DUNYA, OZEL[0], STIL), (KAHRAMAN, MERDIVEN, OZEL[1], STIL), (KAHRAMAN, ODA, OZEL[2], STIL),
                                      (KAHRAMAN, DUNYA, "He runs", STIL), (KAHRAMAN, ODA, "He turns the lens", STIL))]


def test_baska_yerdeki_sahne_ana_mekani_tasimaz():
    kahraman, bas, ozel, son, yerler = k.yerlere_ayir(YERLI)
    assert (kahraman, bas, son) == (f"{KAHRAMAN}.", f"{KAHRAMAN}. {DUNYA}.", f"{STIL}.")
    assert yerler == ["", f"{MERDIVEN}.", f"{ODA}.", "", f"{ODA}."]
    assert ozel[0] == f"{OZEL[0]}." and ozel[3] == "He runs." and ozel[4] == f"{ODA}. He turns the lens."
    # Yer değişmiyorsa ayrım eskisiyle aynı
    b, o, s = k.ortak_ayir(SAHNELER)
    assert k.yerlere_ayir(SAHNELER) == (b, b, o, s, [""] * 3)
    # Ana mekânda iki sahne yoksa ayrım yapılmaz
    for x in (YERLI[:2], YERLI[1:3]):
        b, o, s = k.ortak_ayir(x)
        assert k.yerlere_ayir(x) == (b, b, o, s, [""] * 2)


@pytest.mark.parametrize("adet", [2, 3])
def test_eski_duzende_inside_ile_baslayan_eylem_yeni_yer_sayilmaz(adet):
    eylem = ["He runs. Dust rises", "Inside the workshop, he leaps over the bench. Tools fall", "He stops. Wind blows"][:adet]
    sahneler = [". ".join([KAHRAMAN, DUNYA, e, STIL]) + "." for e in eylem]
    _, bas, ozel, _, yerler = k.yerlere_ayir(sahneler)
    assert bas == f"{KAHRAMAN}. {DUNYA}." and ozel == [e + "." for e in eylem] and not any(yerler)


def test_yeni_yer_bir_kez_cizilir_sonraki_sahne_ona_bakar(tmp_path, monkeypatch):
    Image = pytest.importorskip("PIL.Image")
    puan, cizilen = iter([0.70, 0.15, 0.99, 0.15, 0.70, 0.70]), []
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: p)
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [next(puan)])
    monkeypatch.setattr(k, "ciz", lambda pipe, kod, w, h, t, c, ref=None: cizilen.append((t, kod, ref and ref[0].getpixel((0, 0))[0]))
                        or Image.new("RGB", (w, h), (t % 256, 0, 0)))
    s = k.kareleri_uret(YERLI, 32, 32, 1, 4, str(tmp_path), "cpu")
    # Düşük puanlı yeni yer kabul (0,15), kopya (0,99) yeniden çizilir; son sahne ana görsele değil odanın karesine (202) bakar
    assert [(t, ref) for t, _, ref in cizilen] == [(1, None), (1, 1), (101, 1), (201, 1), (202, 1), (301, 1), (401, 202)]
    assert s["yeni_yer"] == [False, True, True, False, False]
    for _, kod, _ in cizilen[2:5]:
        assert kod.startswith(k.YER_KIMLIK) and DUNYA not in kod and KAHRAMAN in kod
    assert cizilen[-1][1].startswith(k.KIMLIK) and DUNYA not in cizilen[-1][1]


def test_tutmayan_kare_yeniden_cizilir(tmp_path, monkeypatch):
    Image = pytest.importorskip("PIL.Image")
    puan = iter([0.30, 0.99, 0.70, 0.20, 0.99, 0.30, 0.10])
    cizilen = []
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: p)
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [next(puan)])
    monkeypatch.setattr(k, "ciz", lambda pipe, kod, w, h, t, c, ref=None: cizilen.append((t, bool(ref))) or Image.new("RGB", (w, h), (t % 256, 0, 0)))
    s = k.kareleri_uret(SAHNELER[:2], 32, 32, 1, 4, str(tmp_path), "cpu")
    assert s["benzerlik"] == [0.70, 0.30]                       # 3. denemede kabul; ikinci sahnede en iyi, kopya değil
    assert [t for t, _ in cizilen] == [1, 1, 2, 3, 101, 102, 103, 104]
    assert [ref for _, ref in cizilen] == [False] + [True] * 7  # her sahne ana görsele bakar
    assert Image.open(s["kareler"][0]).getpixel((0, 0))[0] == 3 and Image.open(s["kareler"][1]).getpixel((0, 0))[0] == 103


@pytest.mark.parametrize("puanlar,cizim", [([0.40], 1), ([0.99, 0.40], 2)])
def test_dizinin_yeni_bolumu_ilk_bolumun_kahramanina_bakar(tmp_path, monkeypatch, puanlar, cizim):
    Image = pytest.importorskip("PIL.Image")
    Image.new("RGB", (32, 32), (9, 9, 9)).save(tmp_path / "ref.png")
    puan, cizilen, promptlar = iter([*puanlar, 0.70, 0.70]), [], []
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: promptlar.extend(p) or p)
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [next(puan)])
    monkeypatch.setattr(k, "ciz", lambda pipe, kod, w, h, t, c, ref=None: cizilen.append(ref[0].getpixel((0, 0))) or Image.new("RGB", (w, h), (50, 0, 0)))
    k.kareleri_uret(SAHNELER[:2], 32, 32, 1, 4, str(tmp_path / "c"), "cpu", str(tmp_path / "ref.png"))
    assert cizilen == [(9, 9, 9)] * cizim + [(50, 0, 0)] * 2       # ana görsel diziye, sahneler yeni ana görsele bakar
    assert promptlar[0].startswith(k.DIZI_KIMLIK) and KAHRAMAN in promptlar[0] and not promptlar[1].startswith(k.DIZI_KIMLIK)


def test_dizi_gorseli_yalniz_ilk_bolumden_saklanir(tmp_path, monkeypatch):
    monkeypatch.setattr(u, "DIZILER", str(tmp_path / "d"))
    ana = tmp_path / "ana.png"
    ana.write_bytes("çizimi yarım kalan, videoda kullanılmayan görsel".encode())
    u.dizi_gorselini_sakla({"id": "dz1", "bolum": 1}, str(tmp_path), [])
    assert not (tmp_path / "d").exists()
    (tmp_path / "kareler.json").write_text(json.dumps({"ana": str(ana)}))
    for icerik in (b"ilk", b"ikinci"):
        ana.write_bytes(icerik)
        u.dizi_gorselini_sakla({"id": "dz1", "bolum": 1}, str(tmp_path), [])
    assert Path(u.dizi_gorseli({"id": "dz1"})).read_bytes() == b"ilk"
    assert u.dizi_gorseli(None) == "" and u.dizi_gorseli({"id": "../../x"}).startswith(str(tmp_path / "d"))
    u.dizi_gorselini_sakla(None, str(tmp_path), [])
    assert [x.name for x in (tmp_path / "d").iterdir()] == ["dz1"]


# --- render -------------------------------------------------------------------
def test_ilk_kare_onceligi(tmp_path):
    y = [str(tmp_path / f"{i}") for i in range(3)]
    for a in y:
        Path(a + ".son.png").touch()
    p = ["a", "a", "b"]
    assert [r.ilk_kare(i, p, y, ["k0", "k0", "k1"], False)[0] for i in range(3)] == ["k0", y[0] + ".son.png", "k1"]
    assert [r.ilk_kare(i, p, y, None, True)[0] for i in range(3)] == [None, y[0] + ".son.png", y[1] + ".son.png"]
    assert [r.ilk_kare(i, p, y, None, False)[0] for i in range(3)] == [None, y[0] + ".son.png", None]


def _kareler(yol):
    return subprocess.run(["ffmpeg", "-v", "error", "-i", yol, "-f", "rawvideo", "-"], capture_output=True, check=True).stdout


@FFMPEG
def test_sahneler_kendi_karesinden_baslar_ve_gpu_bolmesi_ciktiyi_degistirmez(tmp_path):
    Image = pytest.importorskip("PIL.Image")
    profil, p = r.Profil(24, 9, 32, 2, 5.0, None), ["a cat", "a cat", "a dog", "a fox"]
    ilkler = []
    for i, renk_ in enumerate([(200, 30, 30), (200, 30, 30), (30, 200, 30), (30, 30, 200)]):
        Image.new("RGB", (128, 64), renk_).save(tmp_path / f"k{i}.png")
        ilkler.append(str(tmp_path / f"k{i}.png"))
    ciktilar = {}
    for ad, paylar in (("tek", [(0, 1)]), ("iki", [(0, 2), (1, 2)])):
        yollar = [str(tmp_path / f"{ad}{i}.mp4") for i in range(4)]
        for pay in paylar:
            r.uret(_minik_pipe(False), profil, p, "bad", 128, 64, 1, yollar, 2, 5.0, None, "cpu", 0, ilkler, False, pay)
            if pay == (0, 2):       # çekimler: a a | b | c -> 0. GPU a,a,c
                assert [os.path.isfile(y) for y in yollar] == [True, True, False, True]
        ciktilar[ad] = [_kareler(y) for y in yollar]
    assert ciktilar["tek"] == ciktilar["iki"]


@FFMPEG
def test_arka_plan_yazim_hatasi_yutulmaz(tmp_path, monkeypatch):
    def bozuk(*_):
        raise OSError("disk dolu")
    monkeypatch.setattr(r, "video_yaz", bozuk)
    with pytest.raises(OSError, match="disk dolu"):
        r.uret(_minik_pipe(False), r.Profil(24, 9, 32, 2, 5.0, None), ["a"], "", 128, 64, 1, [str(tmp_path / "a.mp4")], 2, 5.0, None, "cpu", 0)


def test_on_okuma_yalniz_okur(tmp_path):
    d = tmp_path / "hub/models--x--y/snapshots/s/transformer"
    d.mkdir(parents=True)
    (d / "a.safetensors").write_bytes(b"1" * 100)
    (d / "a.json").write_text("{}")
    assert r.on_oku("x/y", str(tmp_path)) == 1 and (d / "a.safetensors").read_bytes() == b"1" * 100
    assert r.on_oku("yok/yok", str(tmp_path)) == 0


# --- renk ----------------------------------------------------------------------
def test_lab_gidis_donus_ve_etkisiz_donusum():
    x = np.random.default_rng(0).random((500, 3))
    assert np.abs(renk.rgb(renk.lab(x)) - x).max() < 1e-3
    s = np.array([[50., 0, 0], [20, 5, 5]])
    assert np.abs(renk.uygula(x, renk.donusum(s, s)) - x).max() < 1e-3


def test_duzeltme_sinirli_ve_uclar_yerinde():
    d = renk.donusum(np.array([[20., -40, -40], [5, 5, 5]]), np.array([[90., 60, 60], [40, 40, 40]]))
    assert tuple(d[2]) == (renk.SINIR_L, renk.SINIR_AB, renk.SINIR_AB) and d[1].max() <= 1 + renk.SINIR_YAYILIM
    assert np.abs(renk.uygula(np.array([[0., 0, 0], [1, 1, 1]]), d) - [[0, 0, 0], [1, 1, 1]]).max() < 2e-3


def _klip(yol, rgb_):
    y, x = np.mgrid[:72, :128]
    doku = ((x // 8 + y // 8) % 2 * 40 - 20)[..., None]
    r.video_yaz(np.repeat(np.clip(np.array(rgb_) + doku, 0, 255).astype(np.uint8)[None], 24, 0), str(yol), 24)
    return str(yol)


@FFMPEG
def test_renk_farki_gercek_videoda_azalir_ve_sahne_icinde_sabittir(tmp_path):
    parcalar = [_klip(tmp_path / f"p{i}.mp4", c) for i, c in enumerate([(120, 110, 100), (118, 112, 102), (110, 125, 90)])]
    once = renk.fark([renk.olc(p) for p in parcalar])
    notlar = []
    u.renk_esitle(parcalar, "a ||| b ||| c", None, notlar)
    out = str(tmp_path / "b.mp4")
    u.birlestir(parcalar, 1.0, out)
    bolum = []
    for i in range(3):
        b = str(tmp_path / f"s{i}.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(i + .01), "-i", out, "-t", "0.95", "-c:v", "libx264", "-qp", "0", b], check=True)
        bolum.append(renk.olc(b))
    assert once > 8 and renk.fark(bolum) < 0.6 * once, (once, renk.fark(bolum), notlar)
    k3 = np.frombuffer(_kareler(str(tmp_path / "s2.mp4")), np.uint8).reshape(-1, 72 * 128 * 3 // 2).mean(1)
    assert np.ptp(k3) < 0.5                                     # LUT sabit: titreme yok


@FFMPEG
def test_lutsuz_birlestirme_kayipsiz_ve_bozuk_olcum_isi_dusurmez(tmp_path):
    p = [_klip(tmp_path / "a.mp4", (90, 90, 90)), _klip(tmp_path / "b.mp4", (90, 90, 90))]
    u.birlestir(p, 1.0, str(tmp_path / "o.mp4"))
    assert _kareler(str(tmp_path / "o.mp4")) == _kareler(p[0]) + _kareler(p[1])
    (tmp_path / "bozuk.mp4").write_bytes(b"x")
    notlar = []
    u.renk_esitle([p[0], str(tmp_path / "bozuk.mp4")], "a ||| b", None, notlar)
    assert "atlandı" in notlar[0] and not list(tmp_path.glob("*.cube"))


# --- hat -----------------------------------------------------------------------
def _hat(tmp_path, monkeypatch, prompt, parca, kurulum_rc=0, gpu=1, dusen=()):
    monkeypatch.setattr(u, "gpu_sayisi", lambda: gpu)
    monkeypatch.setattr(u, "CIKTI", str(tmp_path))
    monkeypatch.setattr(u.time, "sleep", lambda _: None)
    monkeypatch.setattr(u, "renk_esitle", lambda *_: None)
    cagrilar, dusen = [], list(dusen)

    def calistir(cmd, zaman, ortam):
        cagrilar.append((cmd, ortam))
        if cmd[0] == "bash":
            return kurulum_rc, "kurulum"
        if "otonom_kareler.py" in cmd[1]:
            Path(cmd[cmd.index("--sonuc") + 1]).write_text(json.dumps({"kareler": ["x"], "benzerlik": [0.8]}))
            return 0, "ok"
        if dusen:
            return dusen.pop(), "düştü"
        Path(cmd[cmd.index("--liste") + 1]).write_text(json.dumps(["p"] * parca))
        return 0, "ÖZET: tamam"
    notlar = []
    out = u.goruntu_uret(prompt, parca, True, "1", 7, "py", str(tmp_path), calistir, notlar)
    return out, [c for c in cagrilar if "otonom_render.py" in " ".join(c[0])], cagrilar, notlar


def test_hat_kareleri_cizer_ve_rendera_verir(tmp_path, monkeypatch):
    out, render, hepsi, notlar = _hat(tmp_path, monkeypatch, " ||| ".join(SAHNELER), 3)
    assert out and "--kareler" in render[0][0] and "--zincir" not in render[0][0] and "tek ana görselden" in notlar[0]
    # yarım kalan iş: kareler yeniden çizilmez
    _, _, hepsi2, _ = _hat(tmp_path, monkeypatch, " ||| ".join(SAHNELER), 3)
    assert not any("otonom_kareler.py" in " ".join(c[0]) for c in hepsi2)


def test_senaryosu_degisen_is_eski_hikayenin_karelerini_kullanmaz(tmp_path):
    """Pod yarıda kapandı, iş aynı kimlikle yeniden yazıldı: ara klasörde eski senaryonun kareleri durur."""
    cizilen, notlar, ref, rc = [], [], tmp_path / "ref.png", [0]

    def calistir(cmd, zaman, ortam):
        if cmd[0] != "bash":
            cizilen.append(cmd[cmd.index("--prompt") + 1])
            if not rc[0]:
                Path(cmd[cmd.index("--sonuc") + 1]).write_text(json.dumps({"kareler": [cizilen[-1]], "benzerlik": [0.8]}))
            return rc[0], "ok"
        return 0, "ok"

    def kareler(prompt, dikey=True, referans=""):
        yol = u.sahne_kareleri(prompt, dikey, 7, str(tmp_path), calistir, notlar, referans)
        return yol and json.loads(Path(yol).read_text())["kareler"]

    assert kareler("eski") == kareler("eski") == ["eski"] and len(cizilen) == 1
    assert kareler("yeni") == ["yeni"] and len(cizilen) == 2
    assert kareler("yeni", dikey=False) and len(cizilen) == 3               # biçim değişti: dikey kare yatay videoya konmaz
    ref.write_bytes(b"kahraman")
    assert kareler("yeni", False, str(ref)) and kareler("yeni", False, str(ref)) and len(cizilen) == 4
    rc[0] = 1                                                                # yeni çizim yarıda kaldı, resimlerin bir kısmı değişti
    assert kareler("üçüncü") is None and "UYARI" in notlar[-1]
    rc[0] = 0
    assert kareler("yeni", False, str(ref)) == ["yeni"] and len(cizilen) == 6


def test_gorsel_model_yoksa_zincire_duser_ve_uyarir(tmp_path, monkeypatch):
    out, render, _, notlar = _hat(tmp_path, monkeypatch, "a ||| b", 2, kurulum_rc=1, gpu=4)
    assert out and len(render) == 1 and "--zincir" in render[0][0] and "--kareler" not in render[0][0]
    assert notlar[0].startswith("UYARI")


def test_tek_sahnede_ek_adim_yok(tmp_path, monkeypatch):
    _, render, hepsi, _ = _hat(tmp_path, monkeypatch, "a", 3)
    assert len(hepsi) == 1 and "--zincir" not in render[0][0]


def test_cok_gpu_is_boler_ve_dusen_pay_yeniden_denenir(tmp_path, monkeypatch):
    out, render, _, _ = _hat(tmp_path, monkeypatch, "a ||| b ||| c", 3, gpu=2, dusen=[1])
    assert out == ["p"] * 3 and len(render) == 4
    assert {(c[c.index("--pay") + 1], o["CUDA_VISIBLE_DEVICES"]) for c, o in render} == {("0/2", "0"), ("1/2", "1")}


def test_kurulum_surumleri_sabit():
    m = (KOK / "video/runpod/gorsel_kurulum.sh").read_text(encoding="utf-8")
    assert all(x in m for x in ("torch==2.6.0", "diffusers==0.43.0", "transformers==5.27.1", "k.MODEL_SURUM", "k.OLCER_SURUM"))


def test_vae_butun_cozer_bellek_yetmezse_karoya_duser(monkeypatch):
    torch = pytest.importorskip("torch")
    monkeypatch.setattr(r, "karti_bekle", lambda: None)
    vae = _minik_pipe(False).vae
    z = torch.randn(1, 16, 2, 4, 4)
    with torch.inference_mode():
        beklenen = vae.decode(z).sample
        r.karosuz_coz(vae)
        assert torch.equal(vae.decode(z).sample, beklenen) and not vae.use_tiling
        vae = _minik_pipe(False).vae
        asil, cagri = vae.decode, []

        def dar(z, *a, **k):
            cagri.append(vae.use_tiling)
            if not vae.use_tiling:
                raise torch.cuda.OutOfMemoryError("dolu")
            return asil(z, *a, **k)
        vae.decode = dar
        r.karosuz_coz(vae)
        assert vae.decode(z).sample.shape == beklenen.shape and cagri == [False, False, True]     # önce bütün yeniden denenir
        vae.decode(z)
        assert cagri == [False, False, True, True]                     # sonraki parçalarda boşuna yeniden denenmez


def test_uzun_promptun_sonu_modele_ulasir(capsys):
    pipe = _minik_pipe(False)
    kisa, uzun = "a" * 300 + "x" * 100, "a" * 300 + "y" * 100      # sahte tokenizer: 1 harf = 1 token
    k_ = r.promptlari_kodla(pipe, [kisa, uzun], "kötü", 5.0, "cpu")
    assert k_[kisa][0].shape[1] == k_[kisa][1].shape[1] == r.METIN_SINIRI == 512
    assert not np.allclose(k_[kisa][0][0, 300:400], k_[uzun][0][0, 300:400])
    assert "UYARI" not in capsys.readouterr().out
    r.promptlari_kodla(pipe, ["a" * 600], "", 1.0, "cpu")
    assert "sonu kesilmiş" in capsys.readouterr().out


def test_hazir_kaliplar_uzuv_adi_anmaz():
    """Kalıpta geçen el/kol, olumsuz yazılsa bile hayvan kahramana insan eli çizdiriyordu."""
    import re
    for metin in (k.KIMLIK, k.YER_KIMLIK, k.ANATOMI, k.ana_prompt("An owl.", ["It flies."], "Film still."), f"{k.DIZI_KIMLIK} {k.ANATOMI}"):
        assert not re.search(r"\b(hands?|arms?|fingers?|human)\b", metin, re.I)
        assert k.ANATOMI in metin


@pytest.mark.parametrize("metin,beklenen", [
    ("He runs. A waist-up medium tracking shot follows", 2), ("A medium profile shot drifts", 2), ("Medium shot, 50mm lens", 2),
    ("An over-the-shoulder shot follows the action", 0), ("A close-up of the face, 85mm", 3), ("Tight shot on the eyes", 3),
    ("A close-up shot slowly pushes in", 3), ("Extreme closeup", 3), ("A close-up of the work being done", 1),
    ("A wide full-body shot", None), ("Medium wide shot", None), ("He closes the door", None),
    ("A close-up of the brass lamp", 1), ("Close-up on his hands as he works", 1), ("Close-up of her lamp near the window", 1),
    ("Close-up of his weathered face", 3), ("Close-up of the old man, rain falling", 3), ("Close-up on her, 85mm", 3),
    ("Medium close-up of the lamp", 2), ("The camera starts wide and ends in a close-up of his face", None),
    ("A wide full-body shot pushes in to a close-up of the face", None), ("An establishing shot, then a medium shot", None),
    ("A close-up of the face pulls back to a wide shot", 3), ("He takes a medium rope, wide shot at 24mm", None),
    ("A long tracking shot in close-up", 3), ("A long shot, then a close-up", None), ("A wide-angle close-up of the face", 3)])
def test_yakin_olcek_kadraj_cumlesiyle_baslar(metin, beklenen):
    p = k.sahne_promptu(f"{KAHRAMAN}.", metin, STIL)
    assert p.startswith(k.KADRAJLAR[beklenen][1] + " " + k.KIMLIK if beklenen is not None else k.KIMLIK)
    assert metin.replace("An over-the-shoulder", "a rear three-quarter") in p


def test_uzun_promptta_stil_degil_kahraman_ayrintisi_duser():
    ayrinti = [f"He has detail number {i} described at length." for i in range(40)]
    p = k.sahne_promptu(" ".join([f"{KAHRAMAN}.", *ayrinti, f"{DUNYA}."]), "He runs.", f"{STIL}.")
    assert len(p) <= k.PROMPT_HARF and p.endswith(f"{DUNYA}. {STIL}.") and f"{KAHRAMAN}." in p and ayrinti[0] not in p


@pytest.mark.parametrize("kahraman,metin,beklenen", [
    ("A retired captain with a grey beard.", "Close-up of the captain's weathered face", 3),
    ("A small brass robot, one blue eye.", "A close-up of the robot's glowing eye", 3),
    ("A ragged white owl with one cracked silver wing.", "Close-up of the owl", 3),
    ("A ragged white owl with one cracked silver wing.", "Close-up of the owl's cracked wing", 1),
    ("A ragged white owl with one cracked silver wing.", "Close-up of its curved beak", 3),
    ("A thin red fox in a snowy coat.", "A close-up of the fox as it leaps", 3),
    ("A thin red fox in a snowy coat.", "A close-up of the lamp beside the fox", 1),
    ("An old lighthouse keeper with a lantern.", "Close-up on the old keeper", 3),
    ("An old lighthouse keeper with a lantern.", "Close-up on the lighthouse lens", 1),
    ("A robot named Kiko with round eyes.", "Close-up of Kiko, rain falling", 3)])
def test_kahramanin_kendisi_esya_sayilmaz(kahraman, metin, beklenen):
    assert k.sahne_promptu(kahraman, metin, STIL).startswith(k.KADRAJLAR[beklenen][1])


IKI = "Second character: the shepherd boy, a ten-year-old with short black hair, a brown wool tunic and rope sandals. "


def test_ikinci_kisi_ana_gorsele_ve_ortak_kisma_sizmaz():
    sahneler = [f"A golden eagle. A misty pass. {IKI}{e} {STIL}" for e in ("It dives.", "It climbs.", "It lands.")]
    temiz, kisiler = k.ikinci_ayir(sahneler)
    assert set(kisiler) == {IKI.removeprefix("Second character: ").strip()}
    kahraman, bas, ozel, son, yerler = k.yerlere_ayir(sahneler)
    assert (bas, ozel, son) == ("A golden eagle. A misty pass.", ["It dives.", "It climbs.", "It lands."], STIL)
    assert "boy" not in k.ana_prompt(bas, ozel, son)
    assert k.ikinci_ayir(["It dives. It lands."]) == (["It dives. It lands."], [""])


def test_ikinci_kisi_baska_yer_ayrimini_bozmaz():
    sahneler = [f"A golden eagle. A misty pass. {IKI}It dives. {STIL}", f"A golden eagle. A misty pass. It climbs. {STIL}",
                f"A golden eagle. Inside a stone hut at dusk. {IKI}It lands. {STIL}"]
    kahraman, bas, ozel, son, yerler = k.yerlere_ayir(sahneler)
    assert yerler == ["", "", "Inside a stone hut at dusk."]
    assert not any("boy" in o for o in ozel) and [bool(x) for x in k.ikinci_ayir(sahneler)[1]] == [True, False, True]


def test_ikinci_kisi_gectigi_sahneye_kendi_portresiyle_girer(tmp_path, monkeypatch):
    from PIL import Image

    promptlar, cizimler = [], []
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: promptlar.extend(p) or list(range(len(p))))
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [0.7] * len(a))

    def ciz(pipe, kod, w, h, tohum, cihaz, referanslar=None):
        gorsel = Image.new("RGB", (8, 8))
        cizimler.append((kod, referanslar, gorsel))
        return gorsel

    monkeypatch.setattr(k, "ciz", ciz)
    sahneler = [f"A golden eagle. A misty pass. {IKI}It dives. {STIL}", f"A golden eagle. A misty pass. It climbs. {STIL}",
                f"A golden eagle. A misty pass. {IKI}It lands. {STIL}"]
    sonuc = k.kareleri_uret(sahneler, 8, 8, 42, 4, str(tmp_path), "cpu")
    assert len(sonuc["kareler"]) == 3 and len(promptlar) == 5
    (ana_no, _, ana), (portre_no, portre_ref, portre), *kareler = cizimler
    assert (ana_no, portre_no, portre_ref) == (0, 4, None) and promptlar[4].startswith("Full-body portrait of the shepherd boy")
    assert [[id(x) for x in r] for _, r, _ in kareler] == [[id(ana), id(portre)], [id(ana)], [id(ana), id(portre)]]
    assert ["second reference image" in p for p in promptlar] == [False, True, False, True, False]


@pytest.mark.parametrize("kahraman,beklenen", [
    ("An ancient golden eagle, muscular body, chest covered in bronze armor.", "A real living eagle"),
    ("A thin gray wolf with a red scarf.", "standing on all fours"),
    ("An old lighthouse keeper with a pet owl.", ""), ("A captain of the wolf guard.", ""),
    ("A small robot dog, dented steel body.", ""), ("An anthropomorphic fox, wearing a trench coat.", "")])
def test_hayvan_kahraman_kendi_bedeniyle_istenir(kahraman, beklenen):
    cumle = k.gercek_beden(kahraman)
    assert beklenen in cumle and bool(cumle) == bool(beklenen)
    assert not re.search(r"\b(hands?|arms?|legs?|feet|fingers?)\b", cumle)
    if cumle:
        assert k.ana_prompt(f"{kahraman} A pass.", ["It runs."], STIL).startswith(cumle)
        assert cumle in k.sahne_promptu(f"{kahraman} A pass.", "It runs.", STIL)


def test_ana_gorselin_kopyasi_kabul_edilmez():
    assert not k.kabul(0.94) and not k.kabul(0.935) and k.kabul(0.92)
    assert k.en_iyi([0.97, 0.94, 0.95]) == 1
    assert k.en_iyi([0.94, 0.30, 0.33]) == 2


def test_celisen_kamera_cumleleri_ilk_kareden_duser():
    kartal = "An ancient golden eagle, sharp amber eyes."
    sahne = ("The eagle launches from a crag. Dust blows. Close-up of the eagle's eye, amber and focused. A veil of mist swirls. "
             "Over-the-shoulder tracking shot follows the eagle.")
    assert k.tek_olcek(sahne, kartal) == "The eagle launches from a crag. Dust blows. A veil of mist swirls."
    metin = k.sahne_promptu(kartal, sahne, STIL)
    assert not any(cumle and cumle in metin for _, cumle in k.KADRAJLAR)
    for ayni in ("It dives. Close-up of the boy's face, eyes wide. Close-up of the face captures the tension.",
                 "It dives. Medium waist-up shot captures the motion.", "It dives. It lands."):
        assert k.tek_olcek(ayni, kartal) == ayni
    acilis = "Wide shot of the pass, the eagle dives. It lands. Close-up of the eagle's eye."
    assert k.tek_olcek(acilis, kartal) == "Wide shot of the pass, the eagle dives. It lands."


def test_ikinci_kisili_uzun_sahnede_stil_sigar():
    kahraman = "An ancient golden eagle, " + "sharp amber eyes, dark feathers, " * 9 + "a scarred wing."
    dunya = "A misty mountain pass at twilight, " + "gray granite cliffs, cold fog, " * 11 + "deep indigo sky."
    sahne = "The eagle dives. " + "Pebbles scatter over the edge of the cliff. " * 13 + "Close-up of the boy's face."
    p = k.sahne_promptu(f"{kahraman} {dunya}", sahne, STIL, k.KIMLIK, IKI.removeprefix("Second character: ").strip())
    assert len(p) <= k.PROMPT_HARF and p.endswith(STIL) and "shepherd boy" in p and dunya in p and "An ancient golden eagle." in p


@pytest.mark.parametrize("stil", ["Pixar-style 3D animated film look.", "Anime film look, painted skies.", "Miniature world, tilt-shift."])
def test_cizgi_film_tarzinda_gercek_hayvan_istenmez(stil):
    tilki = "A small red fox with a blue jacket."
    assert "photographed in nature" not in k.ana_prompt(tilki, ["It runs."], stil) + k.sahne_promptu(tilki, "It runs.", stil)
    assert "photographed in nature" in k.ana_prompt(tilki, ["It runs."], STIL)


def test_yavru_hayvan_ve_giysisiz_hayvan():
    assert k.gercek_beden("A playful Bengal tiger cub, bright eyes.").startswith("A real living tiger cub")
    assert not k.gercek_beden("A clever boy scout cub.")
    assert "wears" not in k.gercek_beden("A lean gray wolf, torn ear.")
    assert "wears" in k.gercek_beden("A lean gray wolf with a red scarf.")


SELIN = ("Selin is a young android with white ceramic skin. Her face features soft blue eyes. Her hair is short and black. "
         "She wears a dark grey jumpsuit. Her hands are mechanical. " + "Her joints hum with quiet energy as she moves around. " * 24 +
         "The ground is cracked and wet. The only light is blue moonlight.")


def test_uzun_tarifte_goz_sac_ve_giysi_cumlesi_dusmez():
    p = k.sahne_promptu(SELIN, "She presses the button. " + "Light ripples over the city roofs. " * 12, STIL)
    assert len(p) <= k.PROMPT_HARF and p.endswith(STIL)
    assert "blue eyes" in p and "short and black" in p and "grey jumpsuit" in p and "blue moonlight" in p
    assert p.count("Her joints hum") < 24


def test_yuze_yaklasan_kamera_yakin_kadraj_ister():
    for c in ("The camera pushes in slowly on her face.", "Slow push in towards the eyes.", "The camera moves closer to his face."):
        assert k.kadraj(f"Selin reaches out. {c}") == k.KADRAJLAR[2][1], c
    for c in ("The camera pushes in on the tower.", "She moves into the dark hall. Her face is calm.", "The camera pulls back."):
        assert not k.kadraj(c), c


def test_yakin_kadrajda_zemin_cumlesi_yazilmaz():
    assert "The ground is" not in k.sahne_promptu(SELIN, "She waits. Waist-up medium shot.", STIL)
    assert "The ground is" in k.sahne_promptu(SELIN.replace("Her joints hum with quiet energy as she moves around. ", ""), "She waits.", STIL)


def test_omuz_ustu_cekim_tek_kiside_ikinci_kahraman_cizdirmez():
    sahne = "Selin dives. The camera tracks her in a dynamic over-the-shoulder shot."
    tek = k.sahne_promptu("Selin is an android.", sahne, STIL)
    assert "shoulder" not in tek and tek.startswith("The only character in the frame") and "rear three-quarter shot" in tek
    cift = k.sahne_promptu("Selin is an android.", sahne, STIL, ikinci="the old hunter, a man of seventy.")
    assert cift.startswith("Over-the-shoulder shot") and "only character" not in cift


def test_hayvanin_kendi_tuyu_giysi_sayilmaz():
    assert "wears" not in k.gercek_beden("A lean wolf with a thick winter coat and a white ring around one eye.")
    assert "wears" in k.gercek_beden("A lean wolf in a torn coat.")
