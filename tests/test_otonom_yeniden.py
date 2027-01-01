"""Biten videoyu yeniden çizmeden düzeltme (otonom_yeniden.py): görüntü aynı kalır, ses, altyazı ya da kapak değişir, eski video durur."""
import json
import os
import shutil
import sys
import types
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "video"), str(KOK / "video/runpod"), str(KOK / "tests")]

import otonom_audio as oa  # noqa: E402
import otonom_daemon as d  # noqa: E402
import otonom_kalite  # noqa: E402
import otonom_uretim as u  # noqa: E402
import otonom_yeniden as y  # noqa: E402
from test_otonom_uretim import _calistir  # noqa: E402
from test_otonom_yayin import YENI, daemon  # noqa: E402,F401

METIN = {"kapak": "YENİ KAPAK"}


@pytest.fixture
def disk(tmp_path, monkeypatch):
    """Üretimin ve saklananların klasörü; çalışan modellerin adı `isler`de."""
    isler, gercek = [], _calistir(sureler := [3.0, 3.4])

    def calistir(cmd, sure, ortam=None):
        isler.extend(a for a in ("otonom_render.py", "otonom_tts.py") if a in cmd[1])
        return gercek(cmd, sure, ortam)
    monkeypatch.setattr(u, "_buyutme_sapmasi", lambda *a: (0, ""))
    monkeypatch.setattr(u, "CIKTI", str(tmp_path))
    monkeypatch.setattr(y, "CIKTI", str(tmp_path))
    monkeypatch.setattr(y, "SAKLI", str(tmp_path / "kurgu"))
    monkeypatch.setattr(y, "EN_AZ_BOS", 0)
    monkeypatch.setattr(u, "GPU_PYTHONLARI", ())
    monkeypatch.setattr(oa, "VOXCPM_PY", sys.executable)
    monkeypatch.setattr(u, "hedef_boyut", lambda coz, dikey: (144, 256))
    calistir.sureler = sureler
    return tmp_path, calistir, isler


def _uret(calistir):
    s = u.uret_video("42", "a ||| b", "İlk sahne. ||| Son sahne.", 10, "720p60", "oto", True, "Deniz", sys.executable, calistir, lambda _: None,
                     kapak="Son Işık", imza="Kanal", kurgu_kalsin=True)
    kalan = y.sakla("42", s["kurgu"], s["okuma"])
    d.otonom_dil.sil(s["kurgu"])
    return s, kalan


def _iz(yol, akis):
    import subprocess
    return subprocess.run(["ffmpeg", "-v", "error", "-i", str(yol), "-map", f"0:{akis}", "-f", "md5", "-"], capture_output=True, text=True, check=True).stdout


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_goruntu_yeniden_cizilmeden_ses_altyazi_ve_kapak_degisir(disk, monkeypatch):
    tmp_path, calistir, isler = disk
    s, kalan = _uret(calistir)
    assert [(k["id"], k["cins"], k["ruh"]) for k in kalan] == [("42", s["kurgu"].cins, s["kurgu"].ruh)] and not os.path.isdir(s["kurgu"].klasor)
    assert not any(os.path.exists(p) for p in s["parcalar"] if p.endswith(".mp4")), "parçalar taşındı, diskte iki kez durmaz"
    eski = {p.name: p.read_bytes() for p in tmp_path.glob("otonom_42*")}
    sakli = {p.name: p.stat().st_mtime for p in (tmp_path / "kurgu/42").iterdir()}
    isler.clear()
    yazili = json.loads((tmp_path / "kurgu/42/kurgu.json").read_text(encoding="utf-8"))     # Kurgu'ya sonradan eklenen ayar da saklanır
    assert set(u.Kurgu._fields) - {"klasor", "goruntu", "birlesik", "muzik_dosya"} <= set(yazili) and "muzik" in yazili

    # Yalnız altyazı: okuma aynı kalır, hiçbir model çalışmaz
    notlar = []
    bir = y.kur({"id": "y1", "altyazi": "yok", "yeniden": {"asil": "42"}}, METIN, None, calistir, notlar)[0]
    assert Path(bir).name == "otonom_y1_720p60.mp4" and isler == [] and "altyazı: yok" in notlar
    asil = tmp_path / "otonom_42_720p60.mp4"
    assert _iz(bir, "a") == _iz(asil, "a") and _iz(bir, "v") != _iz(asil, "v")
    assert Path(bir + ".kapak.jpg").is_file() and Path(bir + ".kapak.jpg").read_bytes() != eski["otonom_42_720p60.mp4.kapak.jpg"]

    # Müziksiz: anlatım yine baştan okunmaz
    sessiz = y.kur({"id": "y4", "altyazi": "yok", "muzik": "yok", "yeniden": {"asil": "42"}}, METIN, None, calistir, notlar)[0]
    assert isler == [] and any(n.startswith("müziksiz") for n in notlar) and _iz(sessiz, "a") != _iz(asil, "a")

    # Mert'in yüklediği müzik: dosyası yanında gelir, saklanan kayda yazılmaz; açılamazsa eskisinin aynısı yüklenmez
    monkeypatch.setattr(oa, "miks_yaz", lambda *a, _miks=oa.miks_yaz: notlar.append(("müzik dosyası", a[-1])) or _miks(*a))
    sarki = {"id": "y5", "altyazi": "yok", "yeniden": {"asil": "42", "muzik": True}}
    muzikli = y.kur(sarki, METIN, None, calistir, notlar, str(KOK / "video/muzik/gerilim_gizem/0001.opus"))[0]
    assert "müzik senin yüklediğin" in notlar and notlar[-1] != "müziksiz" and _iz(muzikli, "a") not in (_iz(asil, "a"), _iz(sessiz, "a")) and isler == []
    assert [n[1] for n in notlar if isinstance(n, tuple)] == [str(KOK / "video/muzik/gerilim_gizem/0001.opus")] and "muzik_dosya" not in yazili
    with pytest.raises(RuntimeError, match="yüklediğin müzik açılamadı"):
        y.kur(sarki, METIN, None, calistir, [], "")
    notlar[:] = [n for n in notlar if isinstance(n, str)]

    # Yeni ses: yalnız seslendirme çalışır, müzik ve görüntü eskisinin
    calistir.sureler[:] = [2.0, 4.0]
    iki = y.kur({"id": "y2", "altyazi": "yok", "anlatici_cins": "erkek", "anlatici": "korku", "yeniden": {"asil": "42", "ses": True}}, METIN, None, calistir, notlar)[0]
    assert isler == ["otonom_tts.py"] and _iz(iki, "a") != _iz(asil, "a")
    okunan = json.loads(Path(y.calisma({"id": "y2"}), "tts_voxcpm2.json").read_text(encoding="utf-8"))
    assert [x["metin"] for x in okunan["satirlar"]] == ["İlk sahne.", "Son sahne."] and okunan["kayit"] == str(oa.anlatici_kaydi(s["kurgu"].ruh, "erkek"))
    assert okunan["tohum"] != s["kurgu"].tohum                  # aynı sesle baştan okutulan söz birebir aynı çıkmaz
    a, b = u.olc(str(asil)), u.olc(iki)
    assert (a["w"], a["h"], a["fps"]) == (b["w"], b["h"], b["fps"]) and abs(a["sure"] - b["sure"]) < .2

    # Yalnız kapak: video kodlanmaz
    isler.clear()
    kapak = y.kur({"id": "y3", "yeniden": {"asil": "42", "kapak": "VID"}}, METIN, None, calistir, notlar)[0]
    assert not os.path.exists(kapak) and Path(kapak + ".kapak.jpg").is_file() and isler == []

    # Asıl video ve saklanan görüntü olduğu gibi durur
    assert {p.name: p.read_bytes() for p in tmp_path.glob("otonom_42*")} == eski
    assert {p.name: p.stat().st_mtime for p in (tmp_path / "kurgu/42").iterdir()} == sakli


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_olmayan_duzeltme_nedeniyle_biter(disk, monkeypatch):
    _, calistir, _ = disk
    _uret(calistir)
    ses = {"asil": "42", "ses": True}
    with pytest.raises(RuntimeError, match="artık saklı değil"):
        y.kur({"id": "y", "yeniden": {"asil": "yok"}}, METIN, None, calistir, [])
    klon = {"id": "y", "anlatici_kayit": {"soz": "x"}, "yeniden": ses}
    monkeypatch.setattr(oa, "seslendirme_hazirla", None)        # kayıt gelmediyse hazır anlatıcıya boşuna okutulmaz
    with pytest.raises(RuntimeError, match="kaydı alınamadı"):
        y.kur(klon, METIN, None, calistir, [])
    notlar = []
    monkeypatch.setattr(oa, "seslendirme_hazirla", lambda *a, **k: ([(0, "a", 1.0)], ["klonladığın ses kullanılamadı (söz uyuşmuyor), hikâyeyi hazır anlatıcı okudu", "seslendirme x"]))
    with pytest.raises(RuntimeError, match=r"^klonladığın ses kullanılamadı \(söz uyuşmuyor\)$"):
        y.kur(klon, METIN, ("a", "x"), calistir, notlar)
    assert notlar == []                                         # atılan okumanın notu karta yazılmaz
    monkeypatch.setattr(oa, "seslendirme_hazirla", lambda *a, **k: ([(0, "a", 8.0), (1, "b", 8.0)], []))
    with pytest.raises(RuntimeError, match="sığmadı"):
        y.kur({"id": "y", "yeniden": ses}, METIN, None, calistir, [])
    monkeypatch.setattr(oa, "seslendirme_hazirla", lambda *a, **k: ([], ["model yok"]))
    with pytest.raises(RuntimeError, match="okunamadı"):
        y.kur({"id": "y", "yeniden": ses}, METIN, None, calistir, [])


RENK = [90, 130, 170]


@pytest.fixture
def sahneli(disk, monkeypatch):
    """Üç sahnelik, kareleri de saklı video; kare ve klip modelleri sahte, son kurgu gerçek. `cizilen`: modellere giden."""
    import numpy as np
    import otonom_kandinsky as kandinsky
    import otonom_render as r
    from PIL import Image

    kok, asil_calistir, isler = disk
    cizilen = []
    asil_calistir.sureler[:] = [2.5, 3.0, 2.8]

    def resim(yol, renk):
        Image.new("RGB", (72, 128), renk).save(yol)
        return str(yol)

    def calistir(cmd, sure, ortam=None):
        if "_kurulum.sh" in cmd[1]:
            return 0, "ok"
        if "otonom_kareler.py" in cmd[1]:
            al = lambda ad: cmd[cmd.index(ad) + 1]      # noqa: E731
            eski = json.loads(Path(al("--eski")).read_text(encoding="utf-8"))
            assert all(map(os.path.isfile, y._resimleri(eski))), "eski kareler okunabilmeli"
            klasor, no = Path(al("--klasor")), int(al("--yalniz")) - 1
            klasor.mkdir(exist_ok=True)
            cizilen.append(("kare", no, al("--prompt")))
            sonuc = {**eski, "ana": resim(klasor / "ana.png", 99), "kareler": [resim(klasor / f"sahne_{i:02d}.png", (240,) * 3 if i == no else (RENK[i],) * 3) for i in range(3)],
                     "yuzler": [{"kim": "k", "tarif": "t", "yol": resim(klasor / "yuz_00.png", 77)}], "gecmeyen": ["", "sapka", ""]}
            Path(al("--sonuc")).write_text(json.dumps(sonuc), encoding="utf-8")
            return calistir.kare_rc, "kare hatası"
        return asil_calistir(cmd, sure, ortam)

    def klip(prompt, parca, kareler, tohum, etiket, out_dir, klasor, calis, notlar, yalniz=None):
        cizilen.append(("klip", yalniz, prompt))
        if not calistir.klip:
            notlar.append("Kandinsky denemesi 2 başarısız")
            return []
        notlar.append("DİKKAT: parça 1/1 kusurlu kaldı (ekran kararıyor), ikinci çizim de düzeltmedi")
        yollar = [os.path.join(out_dir, f"yeni_{i}.mp4") for i in yalniz]
        for yol in yollar:
            r.video_yaz(np.full((120, 128, 72, 3), 240, np.uint8), yol, 24)
        return yollar
    calistir.kare_rc, calistir.klip = 0, True
    monkeypatch.setattr(kandinsky, "acik", lambda: True)
    monkeypatch.setattr(kandinsky, "hazir", lambda: True)
    monkeypatch.setattr(kandinsky, "onden_oku", lambda *a: None)
    monkeypatch.setattr(kandinsky, "uret", klip)
    monkeypatch.setattr(u, "_modelleri_onden_oku", lambda *a: None)
    monkeypatch.setattr(u, "renk_esitle", lambda *a: None)          # tek renk karede ölçülecek renk yok
    s = u.uret_video("42", "a ||| b ||| c", "İlk sahne. ||| Orta sahne. ||| Son sahne.", 15, "720p60", "oto", True, "Deniz", sys.executable, asil_calistir, lambda _: None,
                     kapak="Son Işık", imza="Kanal", kurgu_kalsin=True)
    k = s["kurgu"]._replace(ara_anlari=[(1.6, 3.2), (6.6, 8.2)])
    resimler = Path(k.klasor, "kareler")
    resimler.mkdir(exist_ok=True)
    Path(k.klasor, y.KARELER).write_text(json.dumps({
        "ana": resim(resimler / "ana.png", 99), "kareler": [resim(resimler / f"sahne_{i:02d}.png", (RENK[i],) * 3) for i in range(3)], "gecmeyen": [""] * 3,
        "yuzler": [{"kim": "k", "tarif": "t", "yol": resim(resimler / "yuz_00.png", 77)}], "portreler": [], "yanlar": {}}), encoding="utf-8")
    kalan = y.sakla("42", k, s["okuma"])
    d.otonom_dil.sil(k)
    isler.clear()
    return kok, calistir, isler, cizilen, kalan


def _gri(yol):
    """Karelerin alt yarısının ortalaması: sahte sahnelerde orası siyah, yeni çizilende açık."""
    import subprocess

    import numpy as np
    ham = subprocess.run(["ffmpeg", "-v", "error", "-i", str(yol), "-vf", "scale=72:128,format=gray", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(ham, np.uint8).reshape(-1, 128, 72)


SAHNE = {"kapak": "YENİ KAPAK", "prompt": "a ||| b yağmurda ||| c"}


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_yalniz_istenen_sahne_degisir_asil_durur_yenisinden_ikinci_sahne_degisir(sahneli):
    import numpy as np

    kok, calistir, isler, cizilen, kalan = sahneli
    assert [(k["id"], k["sahne"]) for k in kalan] == [("42", True)]
    depo = kok / "kurgu/42"
    eski = {p.name: p.read_bytes() for p in depo.iterdir()}
    notlar, job = [], {"id": "y1", "yeniden": {"asil": "42", "sahne": 2}}
    yol, kurgu, okuma = y.kur(job, SAHNE, None, calistir, notlar, sarki := str(KOK / "video/muzik/gerilim_gizem/0001.opus"))
    net = u.netlestir("b yağmurda")
    assert cizilen == [("kare", 1, f"a ||| {net} ||| c"), ("klip", [1], f"a ||| {net} ||| c")] and isler == [], "öteki sahneler çizilmez, anlatım baştan okunmaz"
    # Kalite Kapısı kusuru doğru sahneye bağlar
    assert otonom_kalite.kusurlar(notlar, 3, 3) == [{"kod": "kare_sapka", "sahne": [2]}, {"kod": "karanlik", "sahne": [2]}]

    # Saklanan görüntü ve asıl video değişmez; yenisi aynı uzunlukta, yalnız orta sahnesi başka
    assert {p.name: p.read_bytes() for p in depo.iterdir()} == eski
    a, b = _gri(depo / "goruntu.mp4"), _gri(kurgu.goruntu)
    assert len(a) == len(b)
    kesme = [i for i in range(1, len(b)) if (b[i, 100:].mean() > 150) != (b[i - 1, 100:].mean() > 150)]
    adim = len(b) / 3
    assert len(kesme) == 2 and abs(kesme[0] - adim) < 2 and abs(kesme[1] - 2 * adim) < 2, kesme
    oteki = np.r_[0:kesme[0], kesme[1]:len(b)]
    assert np.abs(a[oteki].astype(int) - b[oteki]).mean() < 1.5
    # Müzik işinkidir: Mert'in yüklediği sahne değişince kitaplıktan seçilene dönmez, yüklemediyse ses birebir aynıdır
    assert u.olc(yol)["fps"] == 60 and _iz(yol, "a") != _iz(kok / "otonom_42_720p60.mp4", "a")
    assert kurgu.muzik_dosya == sarki and "müzik senin yüklediğin" in notlar

    # Yükleme bitince kendi adıyla saklanır; eski sahnenin ara planı gitmiştir, öteki durur
    assert {k["id"]: k["sahne"] for k in y.sakla("y1", kurgu, okuma)} == {"42": True, "y1": True}
    yeni = json.loads((kok / "kurgu/y1/kurgu.json").read_text(encoding="utf-8"))
    assert yeni["ara_anlari"] == [[1.6, 3.2]] and yeni["prompt"] == f"a ||| {net} ||| c"
    shutil.rmtree(y.calisma(job))                   # daemon siler; kayıt ondan bağımsızdır
    shutil.rmtree(depo)
    cizilen.clear()
    iki = {"id": "y2", "yeniden": {"asil": "y1", "sahne": 3}}
    yol, kurgu, _ = y.kur(iki, {**SAHNE, "prompt": f"a ||| {net} ||| c"}, None, calistir, notlar)
    c = _gri(kurgu.goruntu)
    assert _iz(yol, "a") == _iz(kok / "otonom_42_720p60.mp4", "a")
    assert len(c) == len(b) and (c[:, 100:].mean((1, 2)) > 150).sum() == len(c) - kesme[0] and cizilen[1][1] == [2]


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
@pytest.mark.parametrize("fps, ilk", [(24, 118), (24, 119), (24, 120), (24, 122), (20, 143)])
def test_kesme_ara_karelerin_yuvarlamasindan_bagimsiz_bulunur(tmp_path, fps, ilk):
    """60 fps'ye çıkarken yeni sahnenin ilk karesi hesaplanandan bir iki kare kayabiliyor; kayma eski sahneden tek karelik çakma bırakırdı."""
    import numpy as np
    import otonom_render as r

    zemin = np.random.default_rng(1).integers(40, 200, (2, 8, 6), np.uint8).repeat(16, 1).repeat(12, 2)       # aynı parlaklıkta iki ayrı sahne

    def yaz(ad, kareler, hiz):
        r.video_yaz(np.stack([np.roll(zemin[s], int(t * 20), 1) for s, t in kareler])[..., None].repeat(3, 3), str(tmp_path / ad), hiz)
        return str(tmp_path / ad)
    birlesik = yaz("b.mp4", [(int(i >= 48), i / fps) for i in range(96)], fps)
    toplam = round(96 * 60 / fps)
    goruntu = yaz("g.mp4", [(int(i >= ilk), i / 60) for i in range(toplam)], 60)
    assert y._kesme(goruntu, birlesik, 48, (96, toplam), fps) == ilk
    assert (y._kesme(goruntu, birlesik, 0, (96, toplam), fps), y._kesme(goruntu, birlesik, 96, (96, toplam), fps)) == (0, toplam)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_sahne_cizilemezse_nedeni_yazilir_saklanan_durur(sahneli, monkeypatch):
    import otonom_kandinsky as kandinsky

    kok, calistir, _, cizilen, _ = sahneli
    depo = kok / "kurgu/42"
    eski = {p.name: p.read_bytes() for p in depo.iterdir()}

    def dene(neden, sahne=2, metin=SAHNE):
        job = {"id": "y1", "yeniden": {"asil": "42", "sahne": sahne}}
        with pytest.raises(RuntimeError, match=neden):
            y.kur(job, metin, None, calistir, [])
        assert {p.name: p.read_bytes() for p in depo.iterdir()} == eski and [p.name for p in (kok / "kurgu").iterdir()] == ["42"]
        shutil.rmtree(y.calisma(job), ignore_errors=True)
    dene("bulunamadı", 4)
    dene("bulunamadı", metin={**SAHNE, "prompt": "a ||| b"})
    assert cizilen == []
    calistir.kare_rc = 1
    dene("karesi çizilemedi")
    calistir.kare_rc, calistir.klip = 0, False
    dene("2. sahne çizilemedi: Kandinsky denemesi 2")
    calistir.klip = True
    monkeypatch.setattr(u, "altmis_fps", lambda *a, **k: None)
    dene("60 fps yapılamadı")
    monkeypatch.setattr(kandinsky, "hazir", lambda: False)
    dene("kurulu değil")
    # Eksik kare kaydı: eski videolarda ya da bir resmi kaybolanda sahne tek başına değişmez
    (depo / "kare_ana.png").unlink()
    eski.pop("kare_ana.png")
    monkeypatch.setattr(kandinsky, "hazir", lambda: True)
    dene("saklı değil")


def _kare_ciz(klasor, monkeypatch, sahneler, **ek):
    """kareleri_uret sahte modelle; her çizimin rengi ayrıdır, saklanıp okunan resim rengiyle tanınır. Dönen: (kayıt, [(metin, örneklerin rengi)])."""
    import numpy as np
    import otonom_kareler as k
    import otonom_kimlik as kimlik
    from PIL import Image

    cizimler, renk = [], lambda g: g.getpixel((g.width // 2, g.height // 2))
    monkeypatch.setenv("MERT_YUZ_KIMLIK", "1")
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: list(p))
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [0.6 for _ in a])
    monkeypatch.setattr(k, "rengi_koru", lambda yeni, eski: yeni)

    def ciz(pipe, kod, w, h, tohum, cihaz, ref=None):
        # Yaşlı kadın tek başınaysa yeşil kanalı 200'dür: yüz ölçer onu tanır
        g = Image.new("RGB", (w, h), (len(cizimler) + ek.get("ilk", 0), 200 if "eighty" in kod and "reference image shows another" not in kod else 0, 0))
        cizimler.append((kod, [renk(x) for x in ref or []]))
        return g

    def yuzler(g):
        kadin, kahraman = np.array((0, 1), np.float32), np.array((1, 0), np.float32)
        return [{"boy": .3 - .1 * n, "kutu": (2, 2, 4, 4), "donuk": 0.0, "iz": v} for n, v in enumerate([kadin] if renk(g)[1] == 200 else [kahraman, kadin])]
    monkeypatch.setattr(k, "ciz", ciz)
    monkeypatch.setattr(kimlik, "kiyas_yukle", lambda: yuzler)
    s = k.kareleri_uret(sahneler, 16, 32, 7, 4, str(klasor), "cpu", **{a: b for a, b in ek.items() if a != "ilk"})
    return json.loads(json.dumps(s)), cizimler


def _rengi(yol):
    from PIL import Image
    g = Image.open(yol)
    return g.getpixel((g.width // 2, g.height // 2))


def test_tek_sahnenin_karesi_ayni_yuz_ve_portrelerle_cizilir(tmp_path, monkeypatch):
    from test_otonom_kimlik import SAHNELER

    eski, ilkler = _kare_ciz(tmp_path / "a", monkeypatch, SAHNELER)
    assert eski["portreler"] and len(eski["yuzler"]) == 2
    yeni_metin = [x.replace("He gives the medicine box", "It rains hard. He gives the medicine box") for x in SAHNELER]
    yeni, cizimler = _kare_ciz(tmp_path / "b", monkeypatch, yeni_metin, yalniz=1, eski=eski, ilk=100)
    asil, = (x for x in ilkler if "He gives the medicine box" in x[0])
    assert len(cizimler) == 1 and "It rains hard." in cizimler[0][0] and cizimler[0][1] == asil[1], "kahraman, ikinci kişi ve yüzleri eski örneklerden"
    assert [_rengi(x)[0] for x in yeni["kareler"]] == [_rengi(eski["kareler"][0])[0], 100, _rengi(eski["kareler"][2])[0]]
    for ad in ("yuzler", "portreler"):
        assert [(x["tarif"], _rengi(x["yol"])) for x in yeni[ad]] == [(x["tarif"], _rengi(x["yol"])) for x in eski[ad]]
    # Yeni kayıt tek başına yeter: hepsi kendi klasöründe, bir sonraki sahne ondan değişir
    assert all(x.startswith(str(tmp_path / "b")) for x in y._resimleri(yeni))
    shutil.rmtree(tmp_path / "a")
    uc, cizimler = _kare_ciz(tmp_path / "c", monkeypatch, yeni_metin, yalniz=0, eski=yeni, ilk=150)
    assert [_rengi(x)[0] for x in uc["kareler"]][:2] == [150, 100] and len(cizimler) == 1


@pytest.mark.parametrize("yalniz, bakilan", [(2, 4), (4, 2), (1, None), (0, None)])
def test_tek_sahne_ayni_yerin_videodaki_karesine_bakar(tmp_path, monkeypatch, yalniz, bakilan):
    from test_otonom_tutarlilik import YERLI

    eski, _ = _kare_ciz(tmp_path / "a", monkeypatch, YERLI)
    _, cizimler = _kare_ciz(tmp_path / "b", monkeypatch, YERLI, yalniz=yalniz, eski=eski, ilk=100)
    assert cizimler[0][1][0] == _rengi(eski["ana"] if bakilan is None else eski["kareler"][bakilan])


def test_tek_sahne_ana_mekanin_yandan_resmiyle_cizilir(tmp_path, monkeypatch):
    from test_otonom_tutarlilik import YAN_SAHNELER

    eski, ilkler = _kare_ciz(tmp_path / "a", monkeypatch, YAN_SAHNELER)
    assert set(eski["yanlar"]) == {"portre", "yer"} and eski["donuk"][1]
    yeni, cizimler = _kare_ciz(tmp_path / "b", monkeypatch, YAN_SAHNELER, yalniz=1, eski=eski, ilk=100)
    asil, = (x for x in ilkler if x[0] == cizimler[0][0])
    assert len(cizimler) == 1 and cizimler[0][1] == asil[1] and set(yeni["yanlar"]) == {"portre", "yer"}


def test_tek_sahnenin_klibi_butun_metne_bakilarak_kurulur(tmp_path, monkeypatch):
    import otonom_kandinsky as kandinsky

    metin = " ||| ".join(f"A man walks. A dim room. He does thing {i}. Film look." for i in range(3))
    monkeypatch.setattr(kandinsky, "python", lambda: "py")
    cagrilar = []

    def calistir(cmd, sure, ortam):
        cagrilar.append((sure, json.loads(Path(cmd[cmd.index("--isler") + 1]).read_text(encoding="utf-8"))))
        for x in cagrilar[-1][1]:
            Path(x["yol"]).write_bytes(b"x")
        return 0, ""
    resimler = [str(tmp_path / f"s{i}.png") for i in range(3)]
    for yol in resimler:
        Path(yol).write_bytes(b"x")
    kareler = tmp_path / "kareler.json"
    kareler.write_text(json.dumps({"kareler": resimler, "yeni_yer": [False] * 3, "ayrinti": [False] * 3, "yaklasan": [False] * 3, "donuk": [False] * 3}), encoding="utf-8")
    hepsi = kandinsky.uret(metin, 6, str(kareler), 7, "t", str(tmp_path), str(tmp_path), calistir, [])
    biri = kandinsky.uret(metin, 6, str(kareler), 7, "t", str(tmp_path), str(tmp_path), calistir, [], yalniz=[2, 3])
    assert biri == hepsi[2:4] and cagrilar[1][1] == cagrilar[0][1][2:4] and cagrilar[1][0] < cagrilar[0][0]


def _kayit(kok, ad, gun, boyut=10, yarim=False):
    k = kok / "kurgu" / ad
    k.mkdir(parents=True)
    (k / "goruntu.mp4").write_bytes(b"x" * boyut)
    ts = y.time.time() - gun * 86400
    if not yarim:
        (k / "kurgu.json").write_text(json.dumps({"ts": ts}))
    os.utime(k, (ts, ts))


def test_saklananlar_on_video_yedi_gun_ve_diskle_sinirli(disk, monkeypatch):
    kok, *_ = disk
    for i in range(12):
        _kayit(kok, f"v{i:02d}", i * .1)
    _kayit(kok, "eski", 7.1)
    _kayit(kok, "yarim", 0, yarim=True)
    assert [k["id"] for k in y.temizle()] == [f"v{i:02d}" for i in range(10)]
    assert sorted(p.name for p in (kok / "kurgu").iterdir()) == [f"v{i:02d}" for i in range(10)]
    monkeypatch.setattr(y, "EN_COK_BAYT", 100)          # kayıt başına 10 bayt görüntü ve birkaç bayt json
    assert [k["id"] for k in y.temizle()] == ["v00", "v01"]
    shutil.rmtree(kok / "kurgu")
    assert y.temizle() == []


def test_saklama_hatasi_disari_cikmaz_disk_doluysa_saklanmaz(disk, monkeypatch, capsys):
    kok, *_ = disk
    (kok / "g.mp4").write_bytes(b"x")
    kurgu = u.Kurgu("ara", str(kok / "g.mp4"), "b", "a ||| b", 2, [], ["İlk.", "Son."], [0.0, 5.0], 1.0, "720p", (144, 256), "sinematik", "erkek", 1, "parlak", "&H00FFFF&", "", None, [], None)
    okuma = {"satirlar": [(0, str(kok / "yok.wav"), 1.0)], "yer": [], "hizalar": None}
    assert y.sakla("a", kurgu, okuma) == [] and "saklanamadı" in capsys.readouterr().out
    assert y.sakla("a", None, None) == [] and y.sakla("a", object(), okuma) == []
    monkeypatch.setattr(y, "EN_AZ_BOS", 1e30)
    (kok / "yok.wav").write_bytes(b"x")
    assert y.sakla("a", kurgu, okuma) == [] and "yer az" in capsys.readouterr().out and (kok / "g.mp4").exists()


def test_disk_azalinca_en_eski_kayit_silinir_yenisine_yer_acilir(disk, monkeypatch, capsys):
    """Ağ diskinde boş yer 27 GB'tan 24'e indi (1 Ocak); 20'nin altında yeni videonun sahnesi değiştirilemezdi, eski kayıtlar bir hafta dururdu."""
    kok, *_ = disk
    for i in range(4):
        _kayit(kok, f"v{i}", i, boyut=1000)
    (kok / "biten.mp4").write_bytes(b"v" * 5000)
    monkeypatch.setattr(y.shutil, "disk_usage", lambda _: types.SimpleNamespace(free=1000 if (kok / "kurgu" / "v2").exists() else 3500))
    durum = lambda: sorted(p.name for p in (kok / "kurgu").iterdir())
    monkeypatch.setattr(y, "EN_AZ_BOS", 9000)           # hepsi silinse de yetmez
    assert y._yer_ac() == 1000 and durum() == ["v0", "v1", "v2", "v3"]
    monkeypatch.setattr(y, "EN_AZ_BOS", 3000)
    assert y._yer_ac() >= 3000 and durum() == ["v0", "v1"] and (kok / "biten.mp4").exists() and "silindi: v3" in capsys.readouterr().out
    assert y._yer_ac() == 3500 and durum() == ["v0", "v1"] and not capsys.readouterr().out


@pytest.fixture
def pod(daemon, disk, monkeypatch):  # noqa: F811
    """Üretimi sahte daemon: bota gidenler, YouTube'a yüklenenler ve paylaşım sırası."""
    giden, yayin, paylasim = [], [], []
    monkeypatch.setattr(d, "_latest_mp4_fps", lambda p=None: 60.0)
    monkeypatch.setattr(d, "_dikey_mi", lambda p: True)
    monkeypatch.setattr(d, "_fetch_runpod_balance", lambda: 7.0)
    monkeypatch.setattr(d, "fetch_queue", lambda: {"yt_upload_mode": "auto"})
    monkeypatch.setattr(d, "bildir", lambda p, deneme=3: giden.append(p) or True)
    monkeypatch.setattr(d.arsiv_gonder, "not_birak", lambda *a: None)
    monkeypatch.setattr(d.otonom_inceleme, "gonder", lambda *a: giden.append("inceleme"))
    monkeypatch.setattr(d.paylasim_gonder, "siraya_koy", lambda job, *a: paylasim.append(job["id"]))
    monkeypatch.setattr(d, "youtube_yayinla", lambda v, m, dikey, otomatik, **k: yayin.append((os.path.basename(v), otomatik)) or
                        {"ok": True, "video_id": "VID2", "url": "https://youtu.be/VID2", "hata": "", "uyarilar": []})
    return giden, yayin, paylasim, disk[0]


def _is(**yeniden):
    return {**YENI, "id": "y1", "hazir_video": y.ISARET + "a1", "yeniden": {"asil": "a1", **yeniden}}


@pytest.mark.parametrize("paylas", [True, False])
def test_duzeltilen_video_otomatik_modda_bile_gizli_yuklenir(pod, monkeypatch, paylas):
    giden, yayin, paylasim, kok = pod

    def kur(job, metin, kendi_ses, calistir, notlar, muzik_dosya):
        assert muzik_dosya == ""
        os.makedirs(y.calisma(job))
        (kok / "otonom_y1_720p60.mp4").write_bytes(b"x")
        return str(kok / "otonom_y1_720p60.mp4"), None, None
    monkeypatch.setattr(y, "kur", kur)
    d.process_job(_is(paylas=paylas), "auto")
    assert yayin == [("otonom_y1_720p60.mp4", False)] and paylasim == (["y1"] if paylas else [])
    son = giden[-1]
    assert son["yayin"]["videoId"] == "VID2" and son["message"].startswith("✅ HAZIR, ONAYINI BEKLİYOR") and "inceleme" not in giden
    assert not os.path.isdir(y.calisma({"id": "y1"}))
    # Yükleme yarıda kaldıysa ikinci açılışta yeniden kurgulanmaz, yine gizli yüklenir
    monkeypatch.setattr(y, "kur", None)
    d.process_job({**_is(paylas=paylas), "hazir_video": str(kok / "otonom_y1_720p60.mp4")}, "auto")
    assert yayin[1:] == [("otonom_y1_720p60.mp4", False)]


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_sahnesi_degisenin_oteki_dilleri_ve_kaydi_yeni_goruntudendir(sahneli, pod, monkeypatch, tmp_path):
    """İlk video hiç yayınlanmadıysa İngilizce ve İspanyolca hesaplara da ilk kez düzeltilen gider: yeni sahneyle, Mert'in müziği ve sesiyle."""
    giden, yayin, _, kok = pod
    _, calistir, isler, cizilen, _ = sahneli
    ceviri, sirada, kayitlar, muzikler = [], [], [], []

    def bota(veri, sure):
        ceviri.append(veri.get("sonuc") or veri["dil"])
        return "sonuc" not in veri and {"metin": {"baslik": "x", "aciklama": "x", "ilk_yorum": "x", "kapak": "NEW", "etiketler": [], "satirlar": [f"line {i} {veri['dil']}" for i in "abc"]}}

    def muzik_al(job):
        os.makedirs(tmp_path / "muzik")
        return str(shutil.copy(KOK / "video/muzik/gerilim_gizem/0001.opus", tmp_path / "muzik/ses")), ""
    monkeypatch.setattr(d, "_run_step", calistir)
    monkeypatch.setattr(d.otonom_dil, "_bota", bota)
    monkeypatch.setattr(d.paylasim_gonder, "siraya_koy", lambda job, metin, yol, dikey, video_id, *dil: sirada.append((job["id"], os.path.basename(yol), video_id, *dil[:1])))
    monkeypatch.setattr(d.paylasim_gonder, "arkada_gonder", lambda: None)
    monkeypatch.setattr(d.otonom_sesim, "kayit_al", lambda kayit: kayitlar.append(kayit) or (None, ""))
    monkeypatch.setattr(d.otonom_sesim, "muzik_al", muzik_al)
    monkeypatch.setattr(oa, "miks_yaz", lambda *a, _miks=oa.miks_yaz: muzikler.append(a[-1]) or _miks(*a))
    depo = {p.name: p.read_bytes() for p in (kok / "kurgu/42").iterdir()}

    def yap(kimlik, **yeniden):
        for x in (ceviri, sirada, kayitlar, muzikler, isler, giden, cizilen):
            x.clear()
        d.process_job({**YENI, "id": kimlik, "prompt": "a ||| b yağmurda ||| c", "hazir_video": y.ISARET + "42", "anlatici_kayit": {"soz": "s"}, "yeniden": {"asil": "42", **yeniden}},
                      "auto", ["en", "es"])
        assert not os.path.isdir(y.calisma({"id": kimlik})) and not os.path.isdir(tmp_path / "muzik")
        assert {p.name: p.read_bytes() for p in (kok / "kurgu/42").iterdir()} == depo
        return [[k["id"] for k in g["sakli"]] for g in giden if "sakli" in g]

    assert sorted(yap("y1", sahne=2, paylas=True)[0]) == ["42", "y1"]
    assert sirada == [("y1", "otonom_y1_720p60.mp4", "VID2"), ("y1", "en_y1_720p60.mp4", "VID2", "en"), ("y1", "es_y1_720p60.mp4", "VID2", "es")], ceviri
    assert kayitlar == [None, {"soz": "s"}] and isler == ["otonom_tts.py"] * 2 and len(cizilen) == 2, "Türkçesi baştan okunmaz, sahne bir kez çizilir"
    assert muzikler == [str(tmp_path / "muzik/ses")] * 3
    for ad in ("otonom", "en", "es"):
        g = _gri(kok / f"{ad}_y1_720p60.mp4")[:, 100:].mean((1, 2))
        bas, orta, son = (g[len(g) * x // 6] for x in (1, 3, 5))
        assert orta > 150 > max(bas, son), (ad, bas, orta, son)

    # İlki öteki hesaplarda çıktıysa ikincisi hiçbir dilde gitmez; olmayan düzeltmenin dili de yapılmaz.
    # Sahnesi değişmeyenin öteki dilleri de yenilenir, görüntüsü asılın kaydından okunur
    assert sorted(yap("y2", sahne=2, paylas=False)[0]) == ["42", "y1", "y2"] and sirada == ceviri == [] and kayitlar == [None]
    assert yap("y3", ton=True, paylas=True) == [] and "kaydı alınamadı" in giden[-1]["message"] and ceviri == []
    assert yap("y4", paylas=True) == [] and [x[1] for x in sirada] == [f"{ad}_y4_720p60.mp4" for ad in ("otonom", "en", "es")] and cizilen == []


def test_yalniz_kapakta_yeni_video_yuklenmez_kapak_yayindakine_gider(pod, monkeypatch):
    giden, yayin, paylasim, kok = pod

    def kur(job, *a):
        os.makedirs(y.calisma(job))
        Path(y.calisma(job), "kapak.mp4.kapak.jpg").write_bytes(b"jpg")
        return os.path.join(y.calisma(job), "kapak.mp4"), None, None
    monkeypatch.setattr(y, "kur", kur)
    d.process_job(_is(kapak="VID"), "auto")
    assert yayin == paylasim == [] and giden[1:] == [{"id": "y1", "sessiz": True}, {"kapak": {"videoId": "VID", "baslik": YENI["baslik"], "short": True, "jpg": "anBn"}}]
    assert not os.path.isdir(y.calisma({"id": "y1"}))


def test_yapilamayan_duzeltme_bir_kez_denenir_nedeni_yazilir(pod):
    giden, yayin, *_ = pod
    job = _is()
    assert d.siradaki_is([job]) is job
    d.process_job(job, "auto")
    assert yayin == [] and "artık saklı değil" in giden[-1]["message"] and "Eski video olduğu gibi duruyor" in giden[-1]["message"]
    assert d.siradaki_is([job]) is None


def test_uretim_bitince_duranlar_bota_yazilir_saklama_yayindan_sonradir(pod, monkeypatch):
    giden, yayin, _, kok = pod
    sira = []
    monkeypatch.setattr(u, "uret_video", lambda *a, kurgu_kalsin, **k: {"yol": str(kok / "a.mp4"), "ses_ok": True, "parcalar": [], "notlar": [], "kurgu": None, "okuma": 1})
    monkeypatch.setattr(y, "sakla", lambda is_id, kurgu, okuma: sira.append((is_id, okuma, len(yayin))) or [{"id": is_id, "ts": 5}])
    d.process_job({**YENI, "id": "a1"}, "auto")
    assert sira == [("a1", 1, 1)] and yayin == [("a.mp4", True)] and giden[-1] == {"sakli": [{"id": "a1", "ts": 5}], "sessiz": True}


def test_klon_kaydi_gelmezse_nedeni_yazilir_ses_degismiyorsa_hic_istenmez(pod, monkeypatch):
    giden, *_ = pod
    istenen = []
    monkeypatch.setattr(d.otonom_sesim, "bottan_al", lambda *a: istenen.append(a) or ("", "HTTPError: 404"))

    def kur(job, metin, kendi_ses, *a):
        raise RuntimeError("klonlanan sesin kaydı alınamadı")
    monkeypatch.setattr(y, "kur", kur)
    for i, yeniden in enumerate(({"ses": True}, {})):
        d.process_job({**_is(**yeniden), "id": f"k{i}", "anlatici_kayit": {"soz": "x"}}, "auto")
    ilk = next(g["message"] for g in giden if g.get("id") == "k0" and "BAŞARISIZ" in str(g.get("message")))
    assert "klonlanan sesin kaydı bottan alınamadı (HTTPError: 404)" in ilk and "hazır anlatıcı" not in ilk and len(istenen) == 1


@pytest.mark.parametrize("gelen,uyari", [(True, ""), (False, "UYARI: yüklediğin müzik bottan alınamadı, hazır müzik çaldı (HTTPError: 404)")])
def test_yuklenen_muzik_uretime_verilir_is_bitince_silinir(pod, monkeypatch, tmp_path, capsys, gelen, uyari):
    """Yeni videoda dosya gelmezse hazır müzik çalar ve nedeni yazılır; müzik düzeltmesinde aynı video ikinci kez yüklenmez."""
    giden, yayin, _, kok = pod
    dosya, alan = tmp_path / "muzik" / "ses", []

    def al(job):
        assert job["muzik_kayit"] == {"id": "m1", "ad": "Şarkım"}
        if gelen:
            dosya.parent.mkdir()
            dosya.write_bytes(b"x")
        return str(dosya) if gelen else "", uyari

    def uret(*a, muzik_dosya, **k):
        alan.append((muzik_dosya, dosya.exists()))
        return {"yol": str(kok / "a.mp4"), "ses_ok": True, "parcalar": [], "notlar": ["müzik"], "kurgu": None}
    monkeypatch.setattr(d.otonom_sesim, "muzik_al", al)
    monkeypatch.setattr(u, "uret_video", uret)
    monkeypatch.setattr(y, "kur", lambda *a: alan.append((a[-1], dosya.exists())) or (str(kok / "b.mp4"), None, None))
    muzik = {"muzik_kayit": {"id": "m1", "ad": "Şarkım"}}
    d.process_job({**YENI, "id": "a1", **muzik}, "auto")
    assert alan == [(str(dosya) if gelen else "", gelen)] and yayin == [("a.mp4", True)] and not dosya.parent.exists()
    notu = next(x for x in capsys.readouterr().out.splitlines() if "#a1 notlar" in x)
    assert notu.endswith(uyari or "müzik") and bool(d.otonom_inceleme.NOT.search(notu)) is not gelen    # incelemeyle Mert'e de gider
    d.process_job({**_is(muzik=True), **muzik}, "auto")
    assert len(alan) == len(yayin) == 1 + gelen and not dosya.parent.exists()
    if not gelen:
        assert "yüklediğin müzik bottan alınamadı (HTTPError: 404)" in giden[-1]["message"] and "Eski video olduğu gibi duruyor" in giden[-1]["message"]


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_biten_video_saklanan_goruntuden_oteki_dilde_yapilir(disk, daemon, monkeypatch):
    tmp_path, calistir, isler = disk
    s, _ = _uret(calistir)
    sakli = {p.name: p.stat().st_mtime for p in (tmp_path / "kurgu/42").iterdir()}
    eski = {p.name: p.read_bytes() for p in tmp_path.glob("otonom_42*")}
    isler.clear()
    giden, biten = [], []
    ceviri = {"baslik": "El Faro", "aciklama": "La luz se apagó.", "etiketler": ["mar"], "ilk_yorum": "¿Qué harías tú?", "kapak": "ÚLTIMA SEÑAL", "satirlar": ["¿Quién apagó la luz?", "Mañana será otro día."]}
    monkeypatch.setattr(d.otonom_dil, "_bota", lambda veri, sure: giden.append(veri) or {"ok": True, "metin": ceviri})
    monkeypatch.setattr(d.paylasim_gonder, "SIRA", str(tmp_path / "sira"))
    monkeypatch.setattr(d.paylasim_gonder, "arkada_gonder", lambda: None)
    monkeypatch.setattr(d, "_run_step", calistir)
    monkeypatch.setattr(d, "bildir", lambda p, deneme=3: biten.append(p) or True)
    monkeypatch.setattr(d, "youtube_yayinla", None)             # YouTube'a yeni video yüklenmez
    okutulan, hazirla = [], oa.seslendirme_hazirla
    monkeypatch.setattr(oa, "seslendirme_hazirla", lambda *a, **k: okutulan.append((a[0], a[1], a[7], a[9])) or hazirla(*a, **k))
    muzik, calan, miks = tmp_path / "bottan" / "muzik", [], oa.miks_yaz
    muzik.parent.mkdir()
    muzik.write_bytes(b"x")
    monkeypatch.setattr(d.otonom_sesim, "muzik_al", lambda job: (str(muzik), "") if job.get("muzik_kayit") else ("", ""))
    monkeypatch.setattr(oa, "miks_yaz", lambda *a: calan.append(a[-1]) or miks(*a))
    is_ = {**YENI, "id": "z1d", "hazir_video": "kurgu:42", "yayin_turu": "short", "altyazi": "yok", "anlatici_cins": "erkek", "muzik_kayit": {"id": "m1", "ad": "Şarkım"}, "yeniden": {"asil": "42", "eski": "VID", "kim": "41d", "ses": True, "diller": ["es"]}}
    d.process_job(is_, "auto", ["en"])
    assert isler == ["otonom_tts.py"] and okutulan == [(ceviri["satirlar"], s["kurgu"].ruh, "erkek", "es")], "düzeltilmiş videonun sesi seçilen sestir"
    assert calan == [str(muzik)] and not muzik.parent.exists(), "yüklenen müzik öteki dilde de çalar, iş bitince silinir"
    assert giden[0]["dil"] == "es" and giden[0]["satirlar"] == ["İlk sahne.", "Son sahne."]
    assert giden[1]["sonuc"]["is"] == "41d" and "neden" not in giden[1]["sonuc"] and len(giden) == 2, giden
    kayit = json.loads((tmp_path / "sira/42-es.json").read_text(encoding="utf-8"))
    assert os.path.isfile(kayit["video"]) and kayit["bilgi"]["youtube"] == "VID" and kayit["bilgi"]["dil"] == "es"
    assert biten[-1] == {"id": "z1d", "sessiz": True} and not os.path.isdir(y.calisma(is_))
    assert {p.name: p.stat().st_mtime for p in (tmp_path / "kurgu/42").iterdir()} == sakli
    assert {p.name: p.read_bytes() for p in tmp_path.glob("otonom_42*")} == eski
    # Görüntüsü silinmişse nedeni yazılır, iş kuyrukta kalmaz
    giden.clear()
    d.process_job({**is_, "id": "z2d", "yeniden": {"asil": "yok", "diller": ["es", "de"]}}, "auto")
    assert [(x["sonuc"]["dil"], "artık saklı değil" in x["sonuc"]["neden"]) for x in giden] == [("es", True), ("de", True)] and biten[-1]["id"] == "z2d"
