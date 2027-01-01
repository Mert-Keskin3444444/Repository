"""klip_buyut.py: klibi bütün hâlinde büyüten model. Kart ve ağırlık olmadan: pencereler, boylar, renk ve hd60'taki yeri."""
import hashlib
import json
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import pytest

np = pytest.importorskip("numpy")
pytest.importorskip("cv2")
torch = pytest.importorskip("torch")
sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "video" / "runpod"), str(Path(__file__).resolve().parent)]
import klip_buyut as kb  # noqa: E402
from test_hd60_hiz import _calistir, _kaynak, _probe, pytestmark  # noqa: E402, F401


@pytest.mark.parametrize("n", [1, 5, 25, 60, 121, 122, 130, 200, 240, 360, 725])
def test_pencereler_butun_kareleri_kapsar(n):
    p = kb.pencereler(n)
    assert p[0][0] == 0 and p[-1][1] == n and all(b - a <= 121 for a, b in p)
    assert all(kb.ORTAK <= onceki[1] - sonraki[0] for onceki, sonraki in zip(p, p[1:]))
    for a, b in p:
        s = kb.tamamla(b - a)
        assert len(s) in kb.BOYLAR and len(s) % 4 == 1 and list(s[:b - a]) == list(range(b - a)) and s.max() < b - a
        assert b - a < 2 or all(abs(int(x) - int(y)) == 1 for x, y in zip(s, s[1:]))           # eklenen kareler donuk değil


@pytest.mark.parametrize("tw, th", [(1080, 1920), (1920, 1080), (720, 1280), (1280, 720)])
def test_boy_modelin_izgarasina_oturur(tw, th):
    ic_w, ic_h, w, h, sol, ust = kb.olcu(tw, th)
    assert w % 16 == h % 16 == 0 and min(w, h) >= kb.KARO and (ic_w * 2, ic_h * 2) == (tw, th)
    assert 0 <= sol <= 8 and 0 <= ust <= 8 and (sol + ic_w) <= w and (ust + ic_h) <= h


class _Boru:
    """Model yerine: iki kat düz büyütme, renk bozularak. Aldığı her klibin boyunu yazar."""
    device = torch.device("cpu")

    def __init__(self, kayma=0.0):
        self.boylar, self.kayma = [], kayma

    def __call__(self, video, resolution_scale, num_inference_steps, lq_noise_scale, generator, output_type):
        assert (resolution_scale, num_inference_steps, output_type) == (2, 2, "pt") and generator.initial_seed() == kb.TOHUM
        self.boylar.append(tuple(video.shape))
        y = torch.nn.functional.interpolate(video[0], scale_factor=2, mode="bilinear", align_corners=False)
        return type("Cikti", (), {"frames": [(y + self.kayma).clamp(0, 1)]})


def _klip(n, h=208, w=168):
    """Karesine göre ağır ağır parlayan, sağa doğru kızaran görüntü (BGR)."""
    y = np.zeros((n, h, w, 3), np.float32)
    y[..., 0] = np.linspace(40, 90, h)[:, None]
    y[..., 1] = 60 + np.arange(n)[:, None, None] * 100 / max(n, 1)
    y[..., 2] = np.linspace(50, 200, w)
    return y.round().astype(np.uint8)


def test_kare_yeri_rengi_ve_sirasi_ayni_kalir():
    klip, boru = _klip(130), _Boru(kayma=.08)
    cikan = np.concatenate(list(kb.buyut(boru, klip, 520, 640)))
    assert cikan.shape == (130, 640, 520, 3)
    assert boru.boylar == [(1, 121, 3, 320, 272), (1, 121, 3, 320, 272)]
    import cv2
    for i in (0, 60, 129):          # model bütün kareyi açmış olsa da renk kaynaktaki gibidir; iki pencerenin birleştiği yer de
        beklenen = cv2.resize(klip[i], (520, 640), interpolation=cv2.INTER_LINEAR)
        assert np.abs(cikan[i].astype(int) - beklenen).mean() < 1.5, i


def test_goz_rengi_degismez_ayrinti_kalir():
    """Model gözü başka renkte çizerse renk kaynağa döner, çizdiği ince ayrıntı durur."""
    y, x = torch.meshgrid(torch.arange(256), torch.arange(256), indexing="ij")
    goz = ((y - 128) ** 2 + (x - 128) ** 2 < 14 ** 2).float()
    ten, kahve, yesil = (torch.tensor(r).view(3, 1, 1) for r in ((.7, .5, .4), (.25, .13, .07), (.13, .17, .15)))
    cizgi = .04 * ((x % 4 < 2).float() - .5)
    cizim = (ten * (1 - goz) + yesil * goz + cizgi)[None]
    kaynak = torch.nn.functional.interpolate((ten * (1 - goz) + kahve * goz)[None], scale_factor=.5, mode="area")
    c = kb.rengi_koru(cizim, kaynak)[0]
    ic = c[:, 122:134, 122:134]
    assert (ic.mean((1, 2)) - kahve.view(3)).abs().max() < .05 and ic[0].mean() > ic[1].mean() > ic[2].mean()
    assert abs(float((c[:, 40, 2::4] - c[:, 40, ::4]).mean()) + .04) < .005


class _Tuylu(_Boru):
    """Eğitim payıyla çizince her yere tüy çeker, az payla temiz çizer."""

    def __call__(self, video, lq_noise_scale, **sec):
        cikti = super().__call__(video=video, lq_noise_scale=lq_noise_scale, **sec)
        if lq_noise_scale == kb.GURULTU:
            cikti.frames[0][..., ::2] += .06
        return cikti


def _tuy(kare, y, x):
    k = kare[y - 20:y + 20, x - 20:x + 20].astype(int).mean(2)
    return abs(k[:, ::2].mean() - k[:, 1::2].mean())


GRI = np.full((25, 480, 272, 3), 90, np.uint8)
EL, YUZ = [170., 370., 170., 330., 50.], [20., 40., 100., 140.]


def test_el_ayri_cizilir_gerisi_ayni_kalir():
    boru, paylar = _Tuylu(), []
    cikan = np.concatenate(list(kb.buyut(boru, GRI, 544, 960, [([EL], [YUZ])] * 25, paylar)))
    assert cikan.shape == (25, 960, 544, 3) and len(boru.boylar) == 2 and len(paylar) == 1 and paylar[0] < .6
    en, boy = boru.boylar[1][-1], boru.boylar[1][-2]
    assert en % 16 == boy % 16 == 0 and min(en, boy) >= kb.KARO
    for kare in cikan:
        assert _tuy(kare, 740, 340) < 1 and _tuy(kare, 660, 340) < 1                    # el ve bilek temiz
        assert _tuy(kare, 180, 120) > 10 and _tuy(kare, 740, 60) > 10                   # yüz ve duvar eskisi gibi
    for yerler in (None, [([], [YUZ])] * 25):                                           # yeri bilinmiyorsa ya da el yoksa ikinci çizim yok
        list(kb.buyut(boru := _Tuylu(), GRI, 544, 960, yerler))
        assert len(boru.boylar) == 1


def test_yuze_degen_el_yuzu_degistirmez():
    yuz = [120., 320., 220., 420.]
    cikan = np.concatenate(list(kb.buyut(_Tuylu(), GRI, 544, 960, [([[170., 460., 170., 420., 60.]], [yuz])] * 25)))
    assert _tuy(cikan[12], 740, 340) > 10 and _tuy(cikan[12], 900, 340) < 1


def _yer(tmp_path, eller, yuzler=None):
    yol = tmp_path / "yer.json"
    yol.write_text(json.dumps({"boy": [272, 480], "el": eller, "yuz": yuzler or {k: [] for k in eller}}))
    return str(yol)


def _dolu(yerler):
    return [k for k, (eller, _) in enumerate(yerler) if eller]


def test_bulucu_eli_kacirinca_arasi_dolar(tmp_path):
    def el(x):
        return [[x, 300., x, 260., 40.]]
    eller = {k: el(100. + k) if k in (0, 4, 8, 24, 28) else [] for k in range(0, 60, 4)}
    y = kb.yerleri_oku(_yer(tmp_path, eller), 60, 544, 960)
    assert _dolu(y) == list(range(32)) and [round(e[0]) for e in y[16][0]] == [116] and y[60 - 1] == ([], [])
    y = kb.yerleri_oku(_yer(tmp_path, eller), 60, 544, 960, [12])                   # araya kesme girerse iki el ayrı sayılır, kısa kalan elenir
    assert _dolu(y) == []


def test_savrulan_ve_bir_an_gorunen_el_ayri_cizilmez(tmp_path):
    kosan = {k: [[60. + 80 * (k // 4 % 2), 300., 60., 260., 40.]] for k in range(0, 60, 4)}
    assert not _dolu(kb.yerleri_oku(_yer(tmp_path, kosan), 60, 544, 960))
    bir_an = {k: [[60., 300., 60., 260., 40.]] if k == 20 else [] for k in range(0, 60, 4)}
    assert not _dolu(kb.yerleri_oku(_yer(tmp_path, bir_an), 60, 544, 960))
    duran = {k: [[60., 300., 60., 260., 40.], [70., 305., 60., 260., 42.]] for k in range(0, 60, 4)}      # aynı el iki parçada bulundu
    assert all(len(y[0]) == 1 for y in kb.yerleri_oku(_yer(tmp_path, duran), 60, 544, 960)[::4])


def test_elin_yeri_yazilir_ve_cizimde_kullanilir(tmp_path, monkeypatch):
    """Küçük, güvensiz ve gerçek bir yüzün içinde bulunan el sayılmaz."""
    import doku_tazele
    import otonom_el
    monkeypatch.setattr(kb, "oku", lambda _v: (GRI, "24/1"))
    monkeypatch.setattr(doku_tazele, "_yuz_bulucu", lambda: lambda resim, esik: [np.array([20, 40, 80, 100] + [0] * 10 + [.9])])
    nokta = np.array([[0., -30.]] + [[0., 0.]] * 6)

    def avuclar(parca):
        h = parca.shape[0]
        return [(.8, np.array([x - g, y - g, x + g, y + g]), nokta) for x, y, g in ((60, 90, 25), (170, h - 60, 25), (170, h - 60, 5))] if h == 272 else []
    monkeypatch.setattr(otonom_el, "avuclar", avuclar)
    monkeypatch.setattr(otonom_el, "eklem_guveni", lambda *_: .9)
    yol = str(tmp_path / "y.json")
    n = kb.yerleri_yaz("x.mp4", yol)
    yer = json.loads(Path(yol).read_text())
    assert n and yer["boy"] == [272, 480] and list(yer["el"]) == [str(k) for k in range(0, 25, 4)]
    assert all(e[4] == 50 and not (20 < e[0] < 100 and 40 < e[1] < 140) for eller in yer["el"].values() for e in eller)
    kb.ciz("x.mp4", str(tmp_path / "z.mkv"), 544, 960, pipe=(boru := _Tuylu()), yerler=yol)
    assert len(boru.boylar) == 2
    kb.ciz("x.mp4", str(tmp_path / "z.mkv"), 544, 960, pipe=(boru := _Tuylu()), yerler=str(tmp_path / "yok.json"))
    assert len(boru.boylar) == 1
    monkeypatch.setattr(otonom_el, "eklem_guveni", lambda *_: .2)
    assert kb.yerleri_yaz("x.mp4", yol) == 0


def test_el_bulunamazsa_netlestirme_yine_calisir(tmp_path, monkeypatch, capsys):
    import doku_tazele
    import hareket_netlik
    kosan = []
    monkeypatch.setattr(hareket_netlik, "netlestir", lambda *a, **k: kosan.append((*a, k)))
    monkeypatch.setattr(doku_tazele, "_yuz_bulucu", lambda: (_ for _ in ()).throw(RuntimeError("bulucu inmedi")))
    monkeypatch.setattr(sys, "argv", ["klip_buyut.py", "net", "--video", "x.mp4", "--out", "y.mkv", "--yerler", str(tmp_path / "y.json"), "--kesmeler", "3", "--yama", "hizli"])
    assert kb.main() == 0 and kosan == [("x.mp4", "y.mkv", [3], {"yama": "hizli"})] and "bulucu inmedi" in capsys.readouterr().out
    assert not (tmp_path / "y.json").exists()


def test_video_sahne_sahne_cizilir(tmp_path):
    giris, cikis = tmp_path / "x.mp4", tmp_path / "y.mkv"
    _kaynak(giris, w=208, h=256, n=40, ses=False)
    boru = _Boru()
    assert kb.ciz(str(giris), str(cikis), 520, 640, [12, 12, 0, 99], pipe=boru) == 40
    assert [b[1] for b in boru.boylar] == [25, 49]          # 12 ve 28 kare, kesmenin iki yanı birbirine karışmaz
    v = _probe(cikis)["streams"][0]
    assert (v["width"], v["height"], v["r_frame_rate"], int(v["nb_read_frames"])) == (520, 640, "24/1", 40)


def test_hizli_yerin_cizimi_buyutulmus_karede_korunur(tmp_path):
    """Model hızlı yeri net girse de yumuşatıyordu: o yer kare çizen modelin çizdiği gibi kalır, gerisi klibi büyüten modelden gelir."""
    class Duz(_Boru):
        def __call__(self, video, **k):
            c = super().__call__(video, **k)
            c.frames[0][:] = c.frames[0].mean((2, 3), keepdim=True)          # bütün ayrıntıyı siler
            return c
    giris, cikis, yer = tmp_path / "x.mp4", tmp_path / "y.mkv", tmp_path / "hizli"
    _kaynak(giris, w=208, h=256, n=12, ses=False)
    yer.mkdir()
    ayrinti = lambda yol, k, x: np.diff(kb.oku(str(yol))[0][k, 100:540, x:x + 200].astype(float), axis=0).std()       # noqa: E731
    kb.ciz(str(giris), str(cikis), 520, 640, [6], pipe=Duz(), hizli=str(yer))            # maske yok: çizim olduğu gibi
    duz = [ayrinti(cikis, k, x) for k in (2, 8) for x in (20, 300)]
    maske = np.zeros((12, 128, 104), np.uint8)
    maske[7:10, :, :50] = 200
    np.save(yer / "maske.npy", maske)
    kb.ciz(str(giris), str(cikis), 520, 640, [6], pipe=Duz(), hizli=str(yer))
    yeni = [ayrinti(cikis, k, x) for k in (2, 8) for x in (20, 300)]
    assert yeni[:2] == duz[:2] and yeni[3] == duz[3] and yeni[2] > 2 * duz[2]            # ikinci sahnenin sol yarısı kaynaktan
    np.save(yer / "maske.npy", maske[:-1])
    with pytest.raises(RuntimeError, match="maskesi 11 kare"):
        kb.ciz(str(giris), str(cikis), 520, 640, [6], pipe=Duz(), hizli=str(yer))


def test_cizim_cv2_istemez(tmp_path, monkeypatch):
    """Kandinsky'nin ortamında cv2 yok; okunan pikseller cv2'ninkiyle aynı."""
    import cv2
    giris = tmp_path / "x.mp4"
    _kaynak(giris, w=208, h=256, n=5, ses=False)
    ilk = cv2.VideoCapture(str(giris)).read()[1]
    monkeypatch.setitem(sys.modules, "cv2", None)
    kareler, fps = kb.oku(str(giris))
    assert np.array_equal(kareler[0], ilk) and len(kareler) == 5 and fps == "24/1"
    assert kb.ciz(str(giris), str(tmp_path / "y.mkv"), 520, 640, pipe=_Boru()) == 5
    kod = f"import sys; sys.modules['cv2'] = None; sys.path.insert(0, {str(Path(kb.__file__).parent)!r}); import klip_buyut"
    assert subprocess.run([sys.executable, "-c", kod]).returncode == 0


def test_model_bozuk_deger_verirse_durur():
    boru = _Boru(kayma=float("nan"))
    with pytest.raises(RuntimeError, match="sayı olmayan"):
        list(kb.buyut(boru, _klip(5), 520, 640))


def test_kart_doluyken_acilmaz(monkeypatch):
    monkeypatch.setattr(torch.cuda, "is_available", lambda: True)
    monkeypatch.setattr(torch.cuda, "mem_get_info", lambda: (30 * 2**30, 80 * 2**30))
    with pytest.raises(RuntimeError, match="30 GB boş, 40 GB gerekli"):
        kb._bellegi_bekle(0)
    monkeypatch.setattr(torch.cuda, "mem_get_info", lambda: (41 * 2**30, 80 * 2**30))
    kb._bellegi_bekle(0)


def test_hd60_klibin_buyutulmus_halini_kullanir(tmp_path):
    """Doku, yüz ve netleştirme ekleri tek kareye bakar: klip bütün hâlinde büyütülünce üstüne çizilmez."""
    giris, klip, cikis = tmp_path / "x.mp4", tmp_path / "klip.mkv", tmp_path / "x60.mp4"
    _kaynak(giris)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", giris, "-an", "-vf", "scale=1920:1080,negate", "-c:v", "libx264rgb", "-qp", "0", "-pix_fmt", "bgr24", klip], check=True)
    log = _calistir(tmp_path, "--video", str(giris), "--out", str(cikis), "--hedef", "1080p", "--fps", "24", "--kesmeler", "6", "--klip", str(klip), "--yuz-net",
                    "--hareket-net", "--doku", str(tmp_path / "yok"))
    p = _probe(cikis)
    v = next(s for s in p["streams"] if s["codec_type"] == "video")
    assert (v["width"], v["height"], int(v["nb_read_frames"])) == (1920, 1080, 12) and any(s["codec_type"] == "audio" for s in p["streams"])
    assert not any(x in log for x in ("DOKU=", "YUZ_NET", "HAREKET_NET", "[i] ESRGAN", "ATLANAN"))
    import cv2
    a, b = (cv2.resize(cv2.VideoCapture(str(x)).read()[1], (64, 36), interpolation=cv2.INTER_AREA).astype(int) for x in (giris, cikis))
    assert np.abs(255 - a - b).mean() < 12          # verilen klibin renkleri ters: ESRGAN değil onun kareleri yazıldı


def _yaz(giris, cikti, vf="null", n=99):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", giris, "-an", "-vf", f"scale=520:640,{vf}", "-frames:v", str(n), "-c:v", "libx264rgb", "-qp", "0", "-pix_fmt", "bgr24", cikti], check=True)


def _sec(tmp_path, monkeypatch, ciz, net=0, hizli=None):
    """sec()'i sahte programlarla koşar: (seçenek, notlar, komutlar). hizli: en hızlı yerleri çizen iki adımın (plan, çizim) verdiği; yoksa o ortam kurulu değil."""
    monkeypatch.setenv("MERT_GORSEL_ENV", str(tmp_path / "gorsel"))
    if hizli:
        (tmp_path / "gorsel/bin").mkdir(parents=True)
        (tmp_path / "gorsel/bin/python").touch()
    monkeypatch.setattr(kb, "hazir", lambda hedef="1080p": hedef != "4k")
    monkeypatch.setenv("KANDINSKY_DIZIN", str(tmp_path))
    kaynak, notlar, komutlar = tmp_path / "x.mp4", [], []
    _kaynak(kaynak, w=208, h=256, n=12, ses=False)

    def calistir(cmd, sure, ortam):
        a = dict(zip(cmd[3::2], cmd[4::2]))
        if os.path.basename(cmd[1]) != "klip_buyut.py":
            komutlar.append((cmd[0], os.path.basename(cmd[1]), a))
            assert cmd[2] == "planla" or ortam == kb.CIZEN_ORTAM and ortam["HF_HUB_OFFLINE"] == "1"
            os.makedirs(a.get("--klasor") or a["--hizli"], exist_ok=True)
            return hizli[cmd[2] == "ciz"]
        komutlar.append((cmd[0], cmd[2], a["--video"], sure, a.get("--yama")))
        if a.get("--yama") and not net:
            (tmp_path / "hizli/sonuc.json").write_text('{"kare": 12, "atilan": 1}')
        if cmd[2] == "net":
            if not net:
                _yaz(a["--video"], a["--out"])
            return net, "ağırlık inmedi"
        assert ortam["HF_HUB_OFFLINE"] == "1" and a["--boy"] == "520x640" and a["--kesmeler"] == "6"
        return ciz(a["--video"], a["--out"])
    return kb.sec(str(kaynak), str(tmp_path), "1080p", (520, 640), [6], calistir, notlar, "gpu-python"), notlar, komutlar


def _iyi(giris, cikti):
    _yaz(giris, cikti)
    return 0, "uyarı\nKLIP_BUYUT=2 klip, 12 kare, açılış 35 sn, çizim 106 sn, kart belleği en çok 33 GB"


@pytest.mark.parametrize("cizim, secenek, note", [
    (None, ["--no-yuz-net"], ""), ([(0, "HIZLI_KARE=0")], ["--no-yuz-net"], ""), ([(0, "HIZLI_KARE=9"), (0, "HIZLI_CIZIM=3,0")], ["--no-yuz-net", "--hizli-yama", "hizli"], ""),
    ([(0, "HIZLI_KARE=9"), (1, "bellek")], ["--no-yuz-net"], "DİKKAT: en hızlı yerler yeniden çizilemedi: bellek"), ([OSError("disk")], ["--no-yuz-net"], "OSError: disk")])
def test_cosmos_klibi_vsr_ile_ve_doku_cizimiyle_degistirilmez(tmp_path, monkeypatch, cizim, secenek, note):
    """VSR 2.0 ile yüz onarımı 720x1280 çizilmiş yüzü değiştirdi, ESRGAN değiştirmedi. Büyütme modeli kurulu olmasa da eski doku yoluna düşmez."""
    monkeypatch.setenv("MERT_GORSEL_ENV", str(tmp_path / "gorsel"))
    if cizim:
        (tmp_path / "gorsel/bin").mkdir(parents=True)
        (tmp_path / "gorsel/bin/python").touch()
    kaynak, notlar, sira = tmp_path / "x.mp4", [], []
    _kaynak(kaynak, w=720, h=1280, n=4, ses=False)

    def calistir(cmd, sure, ortam):
        assert os.path.basename(cmd[1]) in ("hizli_ciz.py", "doku_tazele.py") and "--klasor" in cmd or "--hizli" in cmd
        sira.append(cmd[2])
        son = cizim[cmd[2] == "ciz"]
        if isinstance(son, OSError):
            raise son
        return son
    s = kb.sec(str(kaynak), str(tmp_path), "1080p", (1080, 1920), [2], calistir, notlar, "gpu-python" if cizim else "")
    assert [x if x.startswith("--") else os.path.basename(x) for x in s] == secenek
    assert note in " ".join(notlar) and bool(notlar) == bool(note) and len(sira) <= 2


@pytest.mark.parametrize("net", [0, 1])
def test_sec_klibi_verir_ve_notunu_yazar(tmp_path, monkeypatch, net):
    secenek, notlar, komutlar = _sec(tmp_path, monkeypatch, _iyi, net)
    assert secenek == ["--klip", str(tmp_path / "klip.mkv")] and os.path.exists(secenek[1]) and not (tmp_path / "klip_net.mkv").exists()
    assert notlar[-1].startswith("klip büyütme: 2 klip, 12 kare, açılış 35 sn, çizim 106 sn, kart belleği en çok 33 GB, toplam ") and "DİKKAT" not in notlar[-1]
    assert [k[:2] for k in komutlar] == [("gpu-python", "net"), (kb.kandinsky.python(), "ciz")] and komutlar[1][3] == 300 + 30 * 12 / 24
    assert os.path.basename(komutlar[1][2]) == ("x.mp4" if net else "klip_net.mkv")         # netleştirme düşerse klibin kendisi büyütülür


def test_en_hizli_yerler_klipten_once_yeniden_cizilir(tmp_path, monkeypatch):
    """Dönen baş, sallanan el klibin bütününe bakan modelden önce netleşir: o model bulanık yüzü bulanık bırakıyor."""
    import otonom_kareler
    assert kb.KARE_MODEL == otonom_kareler.MODEL
    okunan, bitti = [], threading.Event()
    monkeypatch.setattr("otonom_render.on_oku", lambda m, ev: okunan.append(m) or (len(okunan) == 2 and bitti.set()))
    yer, haber = str(tmp_path / "hizli"), []
    monkeypatch.setattr("otonom_render.ilerleme_bildir", haber.append)
    secenek, notlar, k = _sec(tmp_path, monkeypatch, _iyi, hizli=[(0, "HIZLI_KARE=9"), (0, "HIZLI_CIZIM=3,2")])
    assert secenek and bitti.wait(5) and okunan == [kb.KARE_MODEL, kb.MODEL]
    assert [x[:2] for x in k] == [("gpu-python", "hizli_ciz.py"), (str(tmp_path / "gorsel/bin/python"), "doku_tazele.py"), ("gpu-python", "net"), (kb.kandinsky.python(), "ciz")]
    assert (k[0][2]["--klasor"], k[0][2]["--kesmeler"], k[1][2], k[2][4], k[3][4]) == (yer, "6", {"--hizli": yer}, yer, yer)
    assert notlar[0] == "en hızlı yerler: süreye sığmayan 2 bölüm çizilmedi" and notlar[1].startswith("en hızlı yerler yeniden çizildi: 12 kare (tutmayan 1 çizim atıldı), ")
    assert notlar[2].startswith("klip büyütme: ") and len(notlar) == 3
    assert haber == ["1/2 60 fps: hızlı hareketler yeniden çiziliyor", "1/2 60 fps: klipler bütün hâlinde büyütülüyor"]


@pytest.mark.parametrize("hizli, kapali, adim, uyari", [
    ([(0, "HIZLI_KARE=0")], "1", 1, None), ([(0, "HIZLI_KARE=9")], "0", 0, None), ([(1, "cv2 yok")], "1", 1, "cv2 yok"),
    ([(0, "HIZLI_KARE=9"), (1, "bellek yetmedi")], "1", 2, "bellek yetmedi"), ([(0, "HIZLI_KARE=9"), (0, "[!] HIZLI_CIZIM çizilemedi (OSError: x)")], "1", 2, "OSError: x"),
], ids=["hızlı yer yok", "kapalı", "plan düştü", "çizim düştü", "çizim satırı yok"])
def test_hizli_yer_cizilemezse_klip_yine_buyutulur(tmp_path, monkeypatch, hizli, kapali, adim, uyari):
    monkeypatch.setenv("MERT_HIZLI_CIZ", kapali)
    secenek, notlar, k = _sec(tmp_path, monkeypatch, _iyi, hizli=hizli)
    assert secenek and [x[1] for x in k] == ["hizli_ciz.py", "doku_tazele.py"][:adim] + ["net", "ciz"] and k[-2][4] is None
    assert len(notlar) == 1 + bool(uyari) and (not uyari or notlar[0].startswith("DİKKAT: en hızlı yerler yeniden çizilemedi: ") and uyari in notlar[0])


def test_klip_birakilirsa_hizli_yerin_notu_iki_kez_yazilmaz(tmp_path, monkeypatch):
    secenek, notlar, _ = _sec(tmp_path, monkeypatch, lambda g, c: (1, "bellek"), hizli=[(0, "HIZLI_KARE=9"), (0, "HIZLI_CIZIM=3,0")])
    assert secenek == [] and len(notlar) == 1 and "eski yoldan" in notlar[0]        # eski yol o yerleri kendisi çizer ve kendisi yazar


@pytest.mark.parametrize("plan, erken_rc, olanlar", [
    ((0, "HIZLI_KARE=9"), 0, ["açıldı", "plan", ["hizli"]]), ((0, "HIZLI_KARE=9"), 1, ["açıldı", "plan", ["hizli"], "yeniden"]),
    ((0, "HIZLI_KARE=0"), 0, ["açıldı", "plan", []]), ((1, "cv2 yok"), 0, ["açıldı", "plan", []])], ids=["çizer", "düşer", "hızlı yer yok", "plan düştü"])
def test_h100de_cizen_model_plan_cikarken_yuklenir(tmp_path, monkeypatch, plan, erken_rc, olanlar):
    """Plan 14 sn sürerken klein beklenip sonra 36 sn'de yükleniyordu (31 Aralık, bvjcs0b9). Çizen program hiçbir durumda beklemede kalmaz."""
    (tmp_path / "gorsel/bin").mkdir(parents=True)
    (tmp_path / "gorsel/bin/python").touch()
    monkeypatch.setenv("MERT_GORSEL_ENV", str(tmp_path / "gorsel"))
    monkeypatch.setattr("otonom_render.ilerleme_bildir", lambda _: None)
    (tmp_path / "hizli_plani.json").write_text('["hizli"]')     # yarım kalan işin dosyası
    olan, notlar, acildi, bitti = [], [], threading.Event(), threading.Event()

    def calistir(cmd, sure, ortam):
        if cmd[2] == "planla":
            assert acildi.wait(5)
            olan.append("plan")
            return plan
        if "--plan-dosyasi" not in cmd:
            olan.append("yeniden")
            return 0, "HIZLI_CIZIM=3,0"
        assert ortam == kb.CIZEN_ORTAM and not os.path.exists(cmd[-1])
        olan.append("açıldı")
        acildi.set()
        while not os.path.exists(cmd[-1]):
            time.sleep(.01)
        olan.append(json.loads(Path(cmd[-1]).read_text()))
        bitti.set()
        return erken_rc, "bellek yetmedi" if erken_rc else "HIZLI_CIZIM=3,0"
    yer = kb._hizli_ciz("x.mp4", str(tmp_path), "6", calistir, notlar, "gpu-python", True)
    assert bitti.wait(5) and olan == olanlar and bool(yer) == ("=9" in plan[1])
    assert notlar == (["DİKKAT: en hızlı yerler yeniden çizilemedi: cv2 yok"] if plan[0] else [])


def test_tutmayan_cizim_ilk_karelerin_yaninda_arsive_gider(tmp_path, monkeypatch):
    """Bir çizimin neden tutmadığı yalnız resminde görünür; kart kapanınca resim de giderdi."""
    import arsiv_gonder
    import cv2
    (tmp_path / "gorsel/bin").mkdir(parents=True)
    (tmp_path / "gorsel/bin/python").touch()
    monkeypatch.setenv("MERT_GORSEL_ENV", str(tmp_path / "gorsel"))
    monkeypatch.setattr("otonom_render.ilerleme_bildir", lambda _: None)

    def calistir(cmd, sure, ortam):
        if cmd[2] == "planla":
            return 0, "HIZLI_KARE=9"
        os.makedirs(cmd[-1])
        cv2.imwrite(os.path.join(cmd[-1], "hizli_014_000.png"), np.full((2304, 768, 3), 90, np.uint8))
        return 0, "HIZLI_CIZIM=3,0"
    assert kb._hizli_ciz("x.mp4", str(tmp_path), "6", calistir, [], "gpu-python")
    arsiv_gonder.kareleri_sakla(str(tmp_path / "v.mp4"), str(tmp_path))
    assert list(json.loads((tmp_path / "v.mp4.kareler.json").read_text())) == ["hizli_014_000"]


def test_hizli_notu_nedeni_yazar(tmp_path):
    assert "konulamadı: sonucu okunamadı" in kb._hizli_notu(str(tmp_path))
    (tmp_path / "sonuc.json").write_text('{"kare": 0, "atilan": 0, "hata": "error: x"}')
    assert kb._hizli_notu(str(tmp_path)) == "DİKKAT: en hızlı yerlerin çizimi videoya konulamadı: error: x"


def _erken_sec(tmp_path, monkeypatch, ciz=_iyi, duser=False, net=0):
    """H100'de sec(): büyüten program başta açılır. duser: iş gelmeden düşer. Döner: (seçenek, notlar, olanlar sırasıyla)."""
    monkeypatch.setenv("MERT_GORSEL_ENV", str(tmp_path / "yok"))
    monkeypatch.setenv("KANDINSKY_DIZIN", str(tmp_path))
    monkeypatch.setattr(kb, "hazir", lambda hedef="1080p": True)
    monkeypatch.setattr(kb.kandinsky, "bol_yer", lambda: True)
    monkeypatch.setattr("otonom_render.on_oku", lambda *a: 0)
    kaynak, notlar, olan, acildi = tmp_path / "x.mp4", [], [], threading.Event()
    _kaynak(kaynak, w=208, h=256, n=12, ses=False)

    def calistir(cmd, sure, ortam):
        a = dict(zip(cmd[3::2], cmd[4::2]))
        if "--basla" in a:
            assert ortam == kb.CIZIM_ORTAMI and "--video" not in a and a["--boy"] == "520x640" and a["--kesmeler"] == "6"
            olan.append("açıldı")
            if duser:
                return 1, "bellek yetmedi"
            acildi.set()
            while not os.path.exists(a["--basla"]):
                time.sleep(.01)
            is_ = json.loads(Path(a["--basla"]).read_text())
            olan.append(("iş", os.path.basename(is_.get("video", "yok")), is_.get("yama"), is_.get("sure")))
            return ciz(is_["video"], a["--out"]) if is_ else (0, "")
        olan.append(cmd[2])
        if cmd[2] == "ciz":
            return ciz(a["--video"], a["--out"])
        assert duser or acildi.wait(5)                          # netleştirme sürerken model açılıyor
        if net == "bozuk":
            raise OSError("disk doldu")
        if not net:
            _yaz(a["--video"], a["--out"])
        return net, "ağırlık inmedi"
    return kb.sec(str(kaynak), str(tmp_path), "1080p", (520, 640), [6], calistir, notlar, "gpu-python"), notlar, olan


@pytest.mark.parametrize("net", [0, 1])
def test_model_onundeki_adimlar_surerken_acilir(tmp_path, monkeypatch, net):
    secenek, notlar, olan = _erken_sec(tmp_path, monkeypatch, net=net)
    assert secenek == ["--klip", str(tmp_path / "klip.mkv")] and notlar[-1].startswith("klip büyütme: 2 klip")
    assert sorted(olan[:2]) == ["açıldı", "net"] and olan[2:] == [("iş", "x.mp4" if net else "klip_net.mkv", "", 315.0)]


def test_erken_acilan_duserse_model_eskisi_gibi_acilir(tmp_path, monkeypatch):
    secenek, notlar, olan = _erken_sec(tmp_path, monkeypatch, duser=True)
    assert secenek and sorted(olan[:2]) == ["açıldı", "net"] and olan[2:] == ["ciz"] and "DİKKAT" not in notlar[-1]


def test_onundeki_adim_patlarsa_acilan_program_kapanir(tmp_path, monkeypatch):
    """Program serbest kalmazsa kartı tutar, pod boşa açık kalır."""
    secenek, notlar, olan = _erken_sec(tmp_path, monkeypatch, net="bozuk")
    assert secenek == [] and olan[-1] == ("iş", "yok", None, None) and "disk doldu" in notlar[0] and "eski yoldan" in notlar[0]


@pytest.mark.parametrize("kod, yazi, neden", [(1, "CUDA out of memory", "CUDA out of memory"), (-signal.SIGALRM, "derleniyor", "süre sınırı aşıldı (315 sn)")])
def test_erken_program_cizerken_duserse_eski_yol_surer(tmp_path, monkeypatch, kod, yazi, neden):
    secenek, notlar, olan = _erken_sec(tmp_path, monkeypatch, ciz=lambda g, c: (kod, yazi))
    assert secenek == [] and "ciz" not in olan and len(notlar) == 1 and neden in notlar[0]        # aynı çizim bir daha denenmez


def test_erken_program_isini_bekler(tmp_path, monkeypatch):
    giris, cikis, basla = tmp_path / "x.mp4", tmp_path / "y.mkv", tmp_path / "is.json"
    _kaynak(giris, w=208, h=256, n=12, ses=False)
    boru, sureler = _Boru(), []
    monkeypatch.setattr(signal, "alarm", sureler.append)

    def ac():                                                   # iş, model açıldıktan sonra gelir
        threading.Timer(.3, lambda: (basla.with_suffix(".x").write_text(json.dumps({"video": str(giris), "yama": "", "sure": 9.5})), os.replace(basla.with_suffix(".x"), basla))).start()
        return boru
    assert kb.erken_ciz(str(basla), str(cikis), 520, 640, [6], ac=ac) == 12 and sureler == [10, 0]
    assert len(boru.boylar) == 2 and kb._bilgi(str(cikis)) == (520, 640, "24/1", 12)
    cikis.unlink()
    basla.write_text("{}")
    assert kb.erken_ciz(str(basla), str(cikis), 520, 640, ac=lambda: boru) == 0 and not cikis.exists()
    basla.unlink()
    assert kb.erken_ciz(str(basla), str(cikis), 520, 640, ac=lambda: boru, en_cok=-1) == 0
    ust = iter([7, 1])                                          # üreten program öldü
    monkeypatch.setattr(os, "getppid", lambda: next(ust))
    assert kb.erken_ciz(str(basla), str(cikis), 520, 640, ac=lambda: boru) == 0 and sureler == [10, 0]


@pytest.mark.parametrize("ciz, neden", [
    (lambda g, c: (1, "torch.OutOfMemoryError: CUDA out of memory"), "CUDA out of memory"),
    (lambda g, c: (0, "bitti ama özet yok"), "özet yok"),
    (lambda g, c: (_yaz(g, c, n=11), (0, "KLIP_BUYUT=2 klip"))[1], "11), beklenen"),
    (lambda g, c: (_yaz(g, c, "scale=400:640"), (0, "KLIP_BUYUT=2 klip"))[1], "(400, 640"),
    (lambda g, c: (_yaz(g, c, "drawbox=c=black:t=fill:enable='eq(n,7)'"), (0, "KLIP_BUYUT=2 klip"))[1], "saptı, görüntü başka"),
    (lambda g, c: (_yaz(g, c, "hue=h=90"), (0, "KLIP_BUYUT=2 klip"))[1], "renk başka"),
    (lambda g, c: (0, "KLIP_BUYUT=2 klip"), "ffprobe"),
], ids=["bellek", "özetsiz", "eksik kare", "yanlış boy", "siyah kare", "renk", "dosya yok"])
def test_sec_tutmayani_birakir_eski_yol_surer(tmp_path, monkeypatch, ciz, neden):
    secenek, notlar, _ = _sec(tmp_path, monkeypatch, ciz)
    assert secenek == [] and not (tmp_path / "klip.mkv").exists() and not (tmp_path / "klip_net.mkv").exists()
    assert len(notlar) == 1 and notlar[0].startswith("DİKKAT: klip büyütme bırakıldı, kareler eski yoldan çizildi (") and neden in notlar[0], notlar


@pytest.mark.parametrize("secilen, gercekci", [(["--klip", "k.mkv"], True), ([], True), ([], False)])
def test_uretim_klibi_yoksa_eski_yolu_secer(tmp_path, monkeypatch, secilen, gercekci):
    import otonom_uretim as uretim
    kaynak, cagrilan, komutlar = tmp_path / "x.mp4", [], []
    _kaynak(kaynak, w=208, h=256, n=12, ses=False)
    monkeypatch.setattr(uretim, "_buyutme_hazirla", lambda *a: None)
    monkeypatch.setattr(uretim.klip_buyut, "sec", lambda *a: cagrilan.append(("sec", a[2], a[3])) or secilen)
    monkeypatch.setattr(uretim, "yeniden_ciz", lambda *a: cagrilan.append(("yeniden_ciz",)) or ["--doku", "d"])
    uretim.altmis_fps(str(kaynak), "1080p", str(tmp_path), lambda cmd, *a: komutlar.append(cmd) or (1, "denenmedi"), [], [], gercekci)
    assert cagrilan == ([("sec", "1080p", (1080, 1920))] + ([] if secilen else [("yeniden_ciz",)]) if gercekci else [])
    assert ("--klip" in komutlar[0], "--doku" in komutlar[0]) == (bool(secilen), gercekci and not secilen)


def test_agirlik_inmeden_hazir_sayilmaz(tmp_path, monkeypatch):
    monkeypatch.setitem(kb.ORTAM, "HF_HOME", str(tmp_path))
    monkeypatch.setattr(kb.kandinsky, "python", lambda: sys.executable)
    monkeypatch.setattr(kb.kandinsky, "kart_yeter", lambda: True)
    assert not kb.hazir()
    inen = []
    import types
    kok, veri = tmp_path / "hub" / "blobs", b"agirlik"
    kok.mkdir(parents=True)
    (tmp_path / "surum").mkdir()

    def indiren(m, **k):
        inen.append((m, k["revision"]))
        (kok / hashlib.sha256(b"agirlik").hexdigest()).write_bytes(veri)
        (tmp_path / "surum" / "a.safetensors").unlink(missing_ok=True)
        (tmp_path / "surum" / "a.safetensors").symlink_to(kok / hashlib.sha256(b"agirlik").hexdigest())
        return str(tmp_path / "surum")
    monkeypatch.setitem(sys.modules, "huggingface_hub", types.SimpleNamespace(snapshot_download=indiren))
    monkeypatch.setattr(kb.shutil, "disk_usage", lambda yol: types.SimpleNamespace(free=5e9))
    assert "yer yok" in kb.indir() and not inen and not kb.hazir()
    monkeypatch.setattr(kb.shutil, "disk_usage", lambda yol: types.SimpleNamespace(free=50e9))
    veri = b"yarim"
    assert "a.safetensors bozuk" in kb.indir() and not kb.hazir() and not list(kok.iterdir())
    veri = b"agirlik"
    inen.clear()
    assert kb.indir() == "" and inen == [(kb.MODEL, kb.SURUM)] and kb.hazir() and not kb.hazir("4k")
    assert kb.indir() == "" and len(inen) == 1 and kb.indirmeyi_baslat() is None
    monkeypatch.setenv("MERT_KLIP_BUYUT", "0")
    assert not kb.hazir() and kb.indir() == "kapalı"


def test_indirme_arkada_kendi_ortaminda_baslar(tmp_path, monkeypatch):
    monkeypatch.setitem(kb.ORTAM, "HF_HOME", str(tmp_path / "hf"))
    python = tmp_path / "python"
    python.write_text(f'#!/bin/sh\necho "$2 $HF_HUB_OFFLINE $HF_HOME" > "{tmp_path / "iz"}"\n', encoding="utf-8")
    python.chmod(0o755)
    monkeypatch.setattr(kb.kandinsky, "python", lambda: str(python))
    assert kb.indirmeyi_baslat().wait(20) == 0
    assert (tmp_path / "iz").read_text(encoding="utf-8").split() == ["indir", "0", str(tmp_path / "hf")]
    assert os.path.exists(kb.__file__) and subprocess.run([sys.executable, kb.__file__, "--help"], capture_output=True).returncode == 0
