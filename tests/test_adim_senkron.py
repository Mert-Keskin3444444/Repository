"""Gerçek adım-ses senkronu: görüntüden ayak temasları ve bu anlara kilitli ses (Faz H madde 1)."""
import importlib.util
import pathlib
import subprocess
import sys

import numpy as np
import pytest

RUNPOD = pathlib.Path(__file__).resolve().parent.parent / "video" / "runpod"
sys.path.insert(0, str(RUNPOD))
import adim_senkron as AS  # noqa: E402

FPS = 60
# (ayak, kalkış sn, basma sn): önce sol, sonra sağ ayak sallanır; öbür ayak yerde durur
SALLANMALAR = [(0, 0.30, 0.62), (1, 0.80, 1.12), (0, 1.30, 1.62), (1, 1.80, 2.12), (0, 2.30, 2.62), (1, 2.80, 3.12)]


@pytest.fixture(scope="module")
def sm():
    spec = importlib.util.spec_from_file_location("sfx_miks", RUNPOD / "sfx_miks.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _kare(t, kayma=0, gurultu=0.0, rng=None):
    """320x180 kare: sabit gövde + iki ayak. Sallanan ayak: hızlanır (ilk %20), sabit hızla gider, ANİ durur."""
    im = np.full((180, 320, 3), 90, np.uint8)
    im[20:100, 125:195] = 200
    xs = [50.0, 80.0]
    for ay, k, b in SALLANMALAR:
        if t >= b:
            xs[ay] += 35
        elif t >= k:
            u = (t - k) / (b - k)
            p = (u ** 2 / 0.4 if u < 0.2 else 0.1 + (u - 0.2)) / 0.9
            xs[ay] += 35 * p
    for x in xs:
        x = int(round(x + kayma))
        if 0 <= x < 260:
            im[150:170, x + 50:x + 80] = 255
    if gurultu:
        im = np.clip(im + rng.normal(0, gurultu, im.shape), 0, 255).astype(np.uint8)
    return im


def _video(yol, sure=4.0, kamera_kayar=False, yuru=True, gurultu=0.0):
    rng = np.random.default_rng(3)
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "320x180",
                          "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", str(yol)],
                         stdin=subprocess.PIPE)
    for f in range(int(sure * FPS)):
        t = f / FPS
        kare = _kare(t if yuru else -1.0, kayma=(t * 60 if kamera_kayar else 0), gurultu=gurultu, rng=rng)
        p.stdin.write(kare.tobytes())
    p.stdin.close()
    assert p.wait() == 0


def test_temas_anlari_bir_kare_icinde_bulunur(tmp_path):
    v = tmp_path / "yuru.mp4"
    _video(v)
    temaslar, guven, fps = AS.adim_temaslari(str(v))
    assert fps == FPS and guven > 0.8
    assert len(temaslar) == len(SALLANMALAR)
    for t, (_, k, b) in zip(temaslar, SALLANMALAR):
        assert abs(t["basma"] - b) < 1.2 / FPS, (t, b)      # <= ~20 ms
        assert abs(t["kalkis"] - k) < 1.2 / FPS, (t, k)


def test_gurultulu_videoda_da_temas_bulunur(tmp_path):
    v = tmp_path / "gurultulu.mp4"
    _video(v, gurultu=6.0)
    temaslar, _, _ = AS.adim_temaslari(str(v))
    assert len(temaslar) == len(SALLANMALAR)
    for t, (_, k, b) in zip(temaslar, SALLANMALAR):
        assert abs(t["basma"] - b) < 2.5 / FPS


def test_yuruyus_yoksa_temas_uydurulmaz(tmp_path):
    v = tmp_path / "duran.mp4"
    _video(v, yuru=False)
    temaslar, guven, _ = AS.adim_temaslari(str(v))
    assert temaslar == []


def test_yalniz_gurultu_temas_uydurmaz(tmp_path):
    """Duran sahne + güçlü gürültü: sallanma yok, temas da olamaz."""
    v = tmp_path / "gurultu.mp4"
    _video(v, yuru=False, gurultu=8.0)
    assert AS.adim_temaslari(str(v))[0] == []


def _darbe(sr=AS.SR, n=0.5):
    """Bilinen vuruşlu sentetik adım: 0.1 sn sessizlik, 1 ms içinde tepe, sönüm."""
    x = np.zeros(int(sr * n), np.float32)
    v = int(0.1 * sr)
    x[v:] = np.exp(-np.arange(len(x) - v) / (0.03 * sr)).astype(np.float32) * \
        np.random.default_rng(1).choice([-1, 1], len(x) - v).astype(np.float32)
    return x


def test_tek_adim_vurusu_dogru_yerde_ve_iz_temas_anina_kilitli():
    ornek, vurus = AS.tek_adim(_darbe())
    # vuruş örnek içinde işaretlendiği yerde güçlü
    assert np.abs(ornek[vurus:vurus + 200]).max() > 0.5 * np.abs(ornek).max()
    temaslar = [{"kalkis": 0.30, "basma": 0.62}, {"kalkis": 0.80, "basma": 1.12}]
    iz, yazilan = AS.adim_izi(AS.SR * 2, temaslar, [(ornek, vurus)])
    assert len(yazilan) == 2
    for t in temaslar:
        c = int(round(t["basma"] * AS.SR))
        pencere = np.abs(iz[c - 100:c + 400])
        tepe_ani = c - 100 + int(np.argmax(pencere))
        assert abs(tepe_ani - c) < AS.SR * 0.003            # basma tepesi temas anından <= 3 ms uzakta


def test_havadayken_iz_sessiz():
    ornek, vurus = AS.tek_adim(_darbe())
    temaslar = [{"kalkis": 0.30, "basma": 0.62}, {"kalkis": 1.30, "basma": 1.62}]
    iz, _ = AS.adim_izi(AS.SR * 3, temaslar, [(ornek, vurus)])
    # 0.62+0.45 sn sonrası ile 1.30'dan önce: ayak yerde duruyor, ses yok
    bos = iz[int(0.62 * AS.SR + 0.45 * AS.SR):int(1.28 * AS.SR)]
    assert float(np.abs(bos).max()) == 0.0
    assert float(np.abs(iz[:int(0.28 * AS.SR)]).max()) == 0.0   # ilk kalkıştan önce de sessiz


def test_pencere_disi_temas_yazilmaz():
    ornek, vurus = AS.tek_adim(_darbe())
    temaslar = [{"kalkis": 0.3, "basma": 0.6}, {"kalkis": 2.3, "basma": 2.6}, {"kalkis": 2.9, "basma": 3.2}]
    iz, yazilan = AS.adim_izi(AS.SR * 4, temaslar, [(ornek, vurus)], pencereler=[(2.0, 4.0)])
    assert [t["basma"] for t in yazilan] == [2.6, 3.2]
    assert float(np.abs(iz[:int(2.0 * AS.SR)]).max()) == 0.0


class _AdimUretici:
    kategori_alir = True

    def __init__(self):
        self.cagri = []

    def uret(self, metin, saniye, tohum, bant=None, kategori=None, tip=None):
        self.cagri.append((metin, kategori, tip))
        if kategori == "footsteps":
            return _darbe(n=1.0)
        return np.random.default_rng(tohum).normal(0, 0.02, int(48000 * min(saniye, 10.24))).astype(np.float32)


def test_karistir_adimi_temasa_kilitler_ve_yataktan_cikarir(sm, tmp_path, capsys):
    v, out = tmp_path / "yuru.mp4", tmp_path / "o.mp4"
    _video(v)
    gorulen = {}

    def sahte_v2a(video, olaylar, sure, tohum=42):
        gorulen["tarif"] = sm.mmaudio_tarifi(olaylar)
        gorulen["negatif"] = sm.mmaudio_negatifi(olaylar)
        gorulen["gerekli"] = sm.ses_qc_listeleri(olaylar)[0]
        return np.random.default_rng(1).normal(0, 0.02, int(round(sure * 48000))).astype(np.float32)

    olay = {"sfx": "wind_light", "mod": "ortam", "hafif": True, "oto": True,
            "etiket": ["footsteps", "wind_light"], "pencere": None}
    sm.karistir(str(v), [olay], str(out), _AdimUretici(), mmaudio=sahte_v2a)
    kayit = capsys.readouterr().out
    assert "ADIM_SENKRON: 6 temas" in kayit
    assert "footstep" not in gorulen["tarif"] and "shoe steps" not in gorulen["tarif"]
    assert "footsteps" in gorulen["negatif"]
    assert not any("footstep" in g for g in gorulen["gerekli"])
    # çıktı sesi: basma anlarında vuruş, havadayken yalnız hafif yatak
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-f", "f32le", "-ar", "48000", "-ac", "1", "-"],
                       capture_output=True, check=True)
    ses = np.frombuffer(r.stdout, np.float32)
    zarf = np.convolve(np.abs(ses), np.ones(48) / 48, mode="same")
    for _, _, b in SALLANMALAR:
        c = int(b * 48000)
        yakin = zarf[c - 2400:c + 2400]
        ani = c - 2400 + int(np.argmax(yakin))
        assert abs(ani - c) < 48000 * 0.02, (b, (ani - c) / 48)    # çıktıda da <= 20 ms (AAC gecikmesi dahil)
        assert yakin.max() > 2 * np.median(zarf)       # adım yataktan belirgin: +14 dB tepe tavanı


def test_temas_bulunamazsa_gorunur_uyari_ve_mmaudio_adimi_kalir(sm, tmp_path, capsys):
    v, out = tmp_path / "duran.mp4", tmp_path / "o.mp4"
    _video(v, yuru=False)
    gorulen = {}

    def sahte_v2a(video, olaylar, sure, tohum=42):
        gorulen["tarif"] = sm.mmaudio_tarifi(olaylar)
        return np.random.default_rng(1).normal(0, 0.02, int(round(sure * 48000))).astype(np.float32)

    olay = {"sfx": "wind_light", "mod": "ortam", "hafif": True, "oto": True,
            "etiket": ["footsteps"], "pencere": None}
    sm.karistir(str(v), [olay], str(out), _AdimUretici(), mmaudio=sahte_v2a)
    kayit = capsys.readouterr().out
    assert "SFX_UYARI=" in kayit and "adım temasları görüntüden çıkarılamadı" in kayit
    assert "footsteps" in gorulen["tarif"]             # eski davranış: MMAudio adımı üretir
    assert not olay.get("adim_ayri")


def _konusmali_video(yol):
    """Yürüyüş videosu + ilk 2 sn'de 'konuşma' (güçlü 220 Hz ton), sonrası sessiz."""
    sade = yol.parent / "sade.mp4"
    _video(sade)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(sade), "-f", "lavfi", "-i",
                    "sine=f=220:d=2,volume=1.0,apad=whole_dur=4", "-c:v", "copy", "-c:a", "aac", "-shortest",
                    str(yol)], check=True)


def test_konusma_varken_adim_kisilir_konusmasiz_aralikta_tam(sm, tmp_path, monkeypatch, capsys):
    """KK/Y2 (#289): adım darbesi 'kısılmaz' kovada konuşmanın üstüne biniyordu. Konuşma altındaki adımlar
    ADIM_DUCK_DB kadar kısılır, konuşmasız aralıktakiler tam seviyede kalır; ölçülen oran raporlanır."""
    v = tmp_path / "konusmali.mp4"
    _konusmali_video(v)
    olay = {"sfx": "wind_light", "mod": "ortam", "hafif": True, "oto": True,
            "etiket": ["footsteps"], "pencere": None}
    sessiz = lambda video, olaylar, sure, tohum=42: np.random.default_rng(2).normal(
        0, 0.02, int(round(sure * 48000))).astype(np.float32)

    def tepeler(out):
        r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-f", "f32le", "-ar", "48000", "-ac", "1",
                            "-af", "highpass=f=1500", "-"], capture_output=True, check=True)
        ses = np.frombuffer(r.stdout, np.float32)       # 1.5 kHz üstü: 220 Hz konuşma tonu süzülür, adım kalır
        zarf = np.convolve(np.abs(ses), np.ones(96) / 96, mode="same")
        return [float(zarf[int(b * 48000) - 1200:int(b * 48000) + 2400].max()) for _, _, b in SALLANMALAR]

    out = tmp_path / "o.mp4"
    monkeypatch.setattr(sm, "SEVIYE_TOLERANS", 1.3)     # örnek tam 1.0 sınırında: AAC'nin sürüm farkı (0,1 LU) sonucu çeviriyordu
    sm.karistir(str(v), [dict(olay)], str(out), _AdimUretici(), mmaudio=sessiz)
    kayit = capsys.readouterr().out
    assert "limitli loudnorm" not in kayit, kayit     # adım tepesi seviye ayarını dinamik loudnorm'a itmemeli
    t = tepeler(out)
    konusmali, serbest = np.mean(t[:3]), np.mean(t[4:])      # basmalar 0.62/1.12/1.62 konuşmada; 2.62/3.12 serbest (bırakma bitti)
    oran_db = 20 * np.log10(konusmali / serbest)
    print(f"[olcum] konuşma altı / serbest adım tepesi: {oran_db:.1f} dB (hedef {sm.ADIM_DUCK_DB:g} dB)")
    assert sm.ADIM_DUCK_DB - 3 < oran_db < sm.ADIM_DUCK_DB + 3
    # kısma kapatılırsa (eski davranış) oran ~0 dB: test gerçekten kısmayı ölçüyor
    monkeypatch.setattr(sm, "ADIM_DUCK_DB", 0.0)
    out2 = tmp_path / "o2.mp4"
    sm.karistir(str(v), [dict(olay)], str(out2), _AdimUretici(), mmaudio=sessiz)
    t2 = tepeler(out2)
    assert abs(20 * np.log10(np.mean(t2[:3]) / np.mean(t2[4:]))) < 3
