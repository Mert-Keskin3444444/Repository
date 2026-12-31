"""Video arşivi: pod gönderir, oturum indirir; hata üretimi etkilemez, hiçbir kopya kaybolmaz."""
import gzip
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import urllib.error
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KOK / "video"))
import arsiv_al  # noqa: E402
import arsiv_gonder as g  # noqa: E402


class Depo:
    """Worker'ın /arsiv sözleşmesinin bellekteki karşılığı."""

    def __init__(self):
        self.v, self.hata = {}, None

    def __call__(self, istek, timeout=0):
        if self.hata:
            raise self.hata
        yol, metod = istek.full_url.split("/arsiv", 1)[1].strip("/"), istek.get_method()
        if metod in ("POST", "PUT"):
            self.v[yol] = istek.data
        elif metod == "DELETE":
            self.v = {k: d for k, d in self.v.items() if k.split("/")[0] != yol}
        elif not yol:
            return io.BytesIO(json.dumps({"videolar": [{"id": k, "tamam": json.loads(d).get("tamam", False)}
                                                       for k, d in self.v.items() if "/" not in k]}).encode())
        return io.BytesIO(self.v.get(yol, b""))


@pytest.fixture
def depo(tmp_path, monkeypatch):
    d = Depo()
    monkeypatch.setattr("urllib.request.urlopen", d)
    monkeypatch.setattr(g, "CIKTI", str(tmp_path / "outputs"))
    monkeypatch.setattr(g, "DURUM", str(tmp_path / "queue/arsiv.json"))
    monkeypatch.setattr(g, "PARCA", 1000)
    monkeypatch.setattr(g, "_vazgecilen", set())
    monkeypatch.setenv("RUNPOD_API_KEY", "K")
    os.makedirs(tmp_path / "outputs")
    return d


def _video(ad, boy=2500):
    yol = os.path.join(g.CIKTI, ad)
    Path(yol).write_bytes(os.urandom(boy))
    return yol


def test_uctan_uca_ayni_bayt_ve_ikinci_kez_gonderilmez(depo, tmp_path):
    yol = _video("otonom_yxxz4868_720p60.mp4")
    g.not_birak(yol, {"baslik": "Kuklacı", "notlar": ["ses tamam"]})
    _video("otonom_chunk_yxxz4868_ab_00.mp4")
    assert g.bekleyenleri_gonder() == 1
    assert g.bekleyenleri_gonder() == 0 and os.path.isfile(yol)
    [kimlik] = [k for k in depo.v if "/" not in k]
    kalici = tmp_path / "kalici"
    kalici.mkdir()
    hedef = arsiv_al.indir(kimlik, "Bearer x", str(kalici))
    assert Path(hedef).read_bytes() == Path(yol).read_bytes()
    assert json.loads(Path(hedef[:-4] + ".json").read_text())["notlar"]["baslik"] == "Kuklacı"
    assert depo.v == {}


def test_klip_sesleri_videoyla_birlikte_gelir(depo, tmp_path):
    import subprocess
    yol, parcalar = _video("otonom_s_720p60.mp4"), [_video(f"otonom_chunk_s_{i}.mp4") for i in range(3)]
    for i in (0, 2):                            # 1. parça Wan'dan: sesi yok
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=d=1:r=48000", parcalar[i] + ".ses.wav"], check=True)
    g.sesleri_sakla(yol, parcalar + [p + ek for p in parcalar for ek in (".son.png", ".ses.wav")])
    for p in parcalar:                          # üretimden sonra ara dosyalar silinir
        os.remove(p)
    assert g.bekleyenleri_gonder() == 1
    [kimlik] = [k for k in depo.v if "/" not in k]
    hedef = arsiv_al.indir(kimlik, "Bearer x", str(tmp_path))
    sesler = sorted(Path(hedef[:-4] + "_sesler").iterdir())
    assert [s.name for s in sesler] == ["00.opus", "02.opus"] and "klip_sesleri" not in json.loads(Path(hedef[:-4] + ".json").read_text())
    sure = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(sesler[0])], capture_output=True, text=True).stdout
    assert abs(float(sure) - 1) < 0.05


def test_kareler_videoyla_birlikte_gelir(depo, tmp_path, monkeypatch):
    import subprocess
    yol, klasor = _video("otonom_k_720p60.mp4"), tmp_path / "is[k]"
    kareler = klasor / "kareler"        # otonom_kareler.py buraya çizer
    assert '"--klasor", os.path.join(klasor, "kareler")' in Path(g.__file__).with_name("otonom_uretim.py").read_text(encoding="utf-8")
    kareler.mkdir(parents=True)
    for ad in ("ana", "ikinci_00", "sahne_00", "sahne_01", "yan_yer"):
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=1080x1920", "-frames:v", "1", str(kareler / f"{ad}.png")], check=True)
    (kareler / "yuz_kahraman.png").write_bytes(b"bozuk")
    g.kareleri_sakla(yol, str(klasor))
    boy = {ad: len(x) for ad, x in json.loads(Path(yol + ".kareler.json").read_text()).items()}
    assert set(boy) == {"ana", "ikinci_00", "sahne_00", "sahne_01", "yan_yer"}
    assert g.bekleyenleri_gonder() == 1
    [kimlik] = [k for k in depo.v if "/" not in k]
    hedef = arsiv_al.indir(kimlik, "Bearer x", str(tmp_path))
    kareler = sorted(Path(hedef[:-4] + "_kareler").iterdir())
    assert [k.name for k in kareler] == ["ana.jpg", "ikinci_00.jpg", "sahne_00.jpg", "sahne_01.jpg", "yan_yer.jpg"]
    assert kareler[0].read_bytes()[:2] == b"\xff\xd8" and "kareler" not in json.loads(Path(hedef[:-4] + ".json").read_text())
    # Sınır dolunca portre dışarıda kalır, ana görsel ve sahneler gider
    monkeypatch.setattr(g, "KARE_SINIRI", sum(boy[ad] for ad in ("ana", "sahne_00", "sahne_01")) * 3 // 4 + 10)
    g.kareleri_sakla(yol, str(klasor))
    assert set(json.loads(Path(yol + ".kareler.json").read_text())) == {"ana", "sahne_00", "sahne_01"}
    g.kareleri_sakla(str(tmp_path / "yok.mp4"), str(tmp_path / "olmayan"))
    assert not os.path.exists(tmp_path / "yok.mp4.kareler.json")


def test_kareli_bilgi_geri_cevrilirse_video_karesiz_gider(depo, monkeypatch):
    yol = _video("otonom_b_720p60.mp4")
    Path(yol + ".kareler.json").write_text(json.dumps({"ana": "QUJD"}))

    def agir(istek, timeout=0):
        if istek.get_method() == "POST" and b'"kareler"' in istek.data:
            raise g.urllib.error.HTTPError(istek.full_url, 503, "CPU", {}, None)
        return depo(istek, timeout)
    monkeypatch.setattr("urllib.request.urlopen", agir)
    assert g.bekleyenleri_gonder() == 1
    [kimlik] = [k for k in depo.v if "/" not in k]
    assert json.loads(depo.v[kimlik])["tamam"] is True


def test_sesi_olmayan_uretim_arsive_eskisi_gibi_gider(depo):
    yol = _video("otonom_w_720p60.mp4")
    Path(yol + ".x.ses.wav").write_bytes(b"bozuk")
    g.sesleri_sakla(yol, [])
    g.sesleri_sakla(yol, [yol + ".x"])
    (p := Path(g.CIKTI) / "otonom_chunk_w_0.mp4").touch()
    Path(str(p) + ".ses.wav").write_bytes(b"bozuk")
    g.sesleri_sakla(yol, [str(p)])              # bozuk ses arşivi düşürmez
    assert not os.path.exists(yol + ".sesler.json") and g.bekleyenleri_gonder() == 1


def test_ayni_adla_yeniden_uretilen_video_da_arsive_gider(depo):
    import otonom_uretim
    yol = _video("otonom_a_720p60.mp4")
    assert g.bekleyenleri_gonder() == 1
    otonom_uretim.eski_videoyu_ayir(yol)
    assert g.bekleyenler() == []                # önceki video zaten arşivde: yeni adıyla ikinci kez gitmez
    _video("otonom_a_720p60.mp4")
    assert g.bekleyenler() == [yol] and g.bekleyenleri_gonder() == 1
    # Gönderilemeden adı değişen video kaybolmaz
    b = _video("otonom_b_720p60.mp4")
    otonom_uretim.eski_videoyu_ayir(b)
    assert g.bekleyenleri_gonder() == 1 and g.bekleyenler() == []


GUNLUK = """[daemon] basladi: pod p1
[daemon] is basladi: #eski1 Önceki iş
[adim] bitti
[daemon] is basladi: #is42 Fırtınadaki Fener
[denetci] 2. sahne: eylem tutmadı
RuntimeError: gizli-anahtar-123 Authorization: Bearer abc.def
"""


@pytest.fixture
def gunluk(tmp_path, monkeypatch):
    monkeypatch.setattr(g, "GUNLUK", str(tmp_path / "otonom_daemon.log"))
    monkeypatch.setenv("RUNPOD_API_KEY", "gizli-anahtar-123")
    (tmp_path / "otonom_daemon.log").write_text(GUNLUK, encoding="utf-8")
    return tmp_path


def test_videosu_cikmayan_isin_gunlugu_de_oturuma_gelir(depo, gunluk):
    """Pod kapanınca günlük kayboluyordu: başarısız üretimin nedenini bulmak için yeni pod gerekiyordu."""
    yol = g.gunluk_birak("is42")
    assert g.bekleyenler() == [yol] and g.bekleyenleri_gonder() == 1 and g.bekleyenler() == []
    klasor = gunluk / "kalici"
    klasor.mkdir()
    kimlik = next(k for k in depo.v if "/" not in k)
    hedef = arsiv_al.indir(kimlik, "Bearer x", str(klasor))
    metin = gzip.open(hedef, "rt", encoding="utf-8").read()
    assert hedef.endswith(".txt.gz") and [p.name for p in klasor.iterdir()] == [os.path.basename(hedef)] and depo.v == {}
    assert metin.startswith("[daemon] is basladi: #is42 ") and "eylem tutmadı" in metin and "Önceki iş" not in metin
    assert "gizli-anahtar" not in metin and "abc.def" not in metin
    assert g.gunluk_birak("yok1") is None


def test_yarida_kapanan_podun_gunlugu_sonraki_acilista_bir_kez_gider(depo, gunluk):
    (gunluk / "otonom_daemon.log").rename(gunluk / "otonom_daemon.onceki.log")
    g.yarim_gunlugu_birak()
    assert len(g.bekleyenler()) == 1 and "#is42" in gzip.open(g.bekleyenler()[0], "rt", encoding="utf-8").read()
    g.bekleyenleri_gonder()
    g.yarim_gunlugu_birak()                                         # program yeniden başladı
    assert g.bekleyenler() == []


def test_uzun_gunlugun_basi_ve_sonu_kalir(depo, gunluk, monkeypatch):
    monkeypatch.setattr(g, "GUNLUK_SINIRI", 1000)
    with open(g.GUNLUK, "a", encoding="utf-8") as f:
        f.write("x" * 5000 + "SON")
    metin = gzip.open(g.gunluk_birak("is42"), "rt", encoding="utf-8").read()
    assert metin.startswith("[daemon] is basladi: #is42") and metin.endswith("SON") and "[...]" in metin and len(metin) < 1100


def test_bozuk_inen_dosya_gecici_depodan_silinmez(depo, tmp_path):
    _video("otonom_a_720p60.mp4")
    g.bekleyenleri_gonder()
    [kimlik] = [k for k in depo.v if "/" not in k]
    depo.v[f"{kimlik}/1"] = b"bozuk"
    with pytest.raises(RuntimeError):
        arsiv_al.indir(kimlik, "Bearer x", str(tmp_path))
    assert kimlik in depo.v


@pytest.mark.parametrize("hata", [OSError("ağ yok"), urllib.error.HTTPError("u", 507, "yer yok", {}, None)])
def test_arsiv_hatasi_sessizce_gecer_ve_sonraki_acilista_yeniden_dener(depo, monkeypatch, hata):
    a, b = _video("otonom_a_720p60.mp4"), _video("otonom_b_1080p60.mp4")
    depo.hata = hata
    assert g.bekleyenleri_gonder() == 0
    assert g.bekleyenler() == []            # aynı açılışta durmadan denemez: pod boşta kapanabilir
    assert os.path.isfile(a) and os.path.isfile(b)
    depo.hata = None
    monkeypatch.setattr(g, "_vazgecilen", set())
    assert g.bekleyenleri_gonder() == 2


def test_sure_butcesi_dolunca_durur(depo, monkeypatch):
    _video("otonom_a_720p60.mp4")
    monkeypatch.setattr(g, "BUTCE_SN", -1)
    assert g.bekleyenleri_gonder() == 0 and depo.v == {}


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_cok_buyuk_video_1080p_kopya_olarak_gider(depo, monkeypatch):
    yol = os.path.join(g.CIKTI, "otonom_b_4k60.mp4")
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc=s=2160x3840:r=60:d=0.2", "-f", "lavfi", "-i",
                    "sine=d=0.2", "-c:v", "libx264", "-preset", "ultrafast", yol], check=True)
    monkeypatch.setattr(g, "EN_BUYUK", 10)
    monkeypatch.setattr(g, "PARCA", 10 ** 7)
    assert g.bekleyenleri_gonder() == 1
    boy = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height,avg_frame_rate",
                          "-of", "csv=p=0", "/tmp/arsiv_1080p60.mp4"], capture_output=True, text=True).stdout.strip()
    assert boy == "1080,1920,60/1" and os.path.isfile(yol)


def test_izin_uzak_dala_yalniz_ozeti_koyar(tmp_path, monkeypatch):
    def git(*a, cwd):
        return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout
    git("init", "-q", "--bare", "uzak", cwd=tmp_path)
    git("clone", "-q", "uzak", "yerel", cwd=tmp_path)
    y = tmp_path / "yerel"
    (y / "a.txt").write_text("a")
    git("checkout", "-q", "-b", "claude/deneme-1", cwd=y)
    git("add", ".", cwd=y)
    git("commit", "-qm", "ilk", cwd=y)
    git("push", "-q", "origin", "HEAD", cwd=y)
    for ad in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{ad}_NAME", "t")
        monkeypatch.setenv(f"GIT_{ad}_EMAIL", "t@t")
    monkeypatch.chdir(y)
    arsiv_al.izin_al()
    izin = arsiv_al.izin_al()
    dal, r = izin.removeprefix("Bearer ").split(":")
    dosyalar = git("ls-tree", "-r", "--name-only", dal, cwd=tmp_path / "uzak").split()
    assert dosyalar == [f".arsiv/{hashlib.sha256(r.encode()).hexdigest()}.txt", "a.txt"]
    assert r not in git("log", "-p", dal, cwd=tmp_path / "uzak")
    assert git("status", "--porcelain", cwd=y) == ""
