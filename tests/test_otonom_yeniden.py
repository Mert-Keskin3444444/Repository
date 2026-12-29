"""Biten videoyu yeniden çizmeden düzeltme (otonom_yeniden.py): görüntü aynı kalır, ses, altyazı ya da kapak değişir, eski video durur."""
import json
import os
import shutil
import sys
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "video"), str(KOK / "video/runpod"), str(KOK / "tests")]

import otonom_audio as oa  # noqa: E402
import otonom_daemon as d  # noqa: E402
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
    bir = y.kur({"id": "y1", "altyazi": "yok", "yeniden": {"asil": "42"}}, METIN, None, calistir, notlar)
    assert Path(bir).name == "otonom_y1_720p60.mp4" and isler == [] and "altyazı: yok" in notlar
    asil = tmp_path / "otonom_42_720p60.mp4"
    assert _iz(bir, "a") == _iz(asil, "a") and _iz(bir, "v") != _iz(asil, "v")
    assert Path(bir + ".kapak.jpg").is_file() and Path(bir + ".kapak.jpg").read_bytes() != eski["otonom_42_720p60.mp4.kapak.jpg"]

    # Müziksiz: anlatım yine baştan okunmaz
    sessiz = y.kur({"id": "y4", "altyazi": "yok", "muzik": "yok", "yeniden": {"asil": "42"}}, METIN, None, calistir, notlar)
    assert isler == [] and any(n.startswith("müziksiz") for n in notlar) and _iz(sessiz, "a") != _iz(asil, "a")

    # Mert'in yüklediği müzik: dosyası yanında gelir, saklanan kayda yazılmaz; açılamazsa eskisinin aynısı yüklenmez
    monkeypatch.setattr(oa, "miks_yaz", lambda *a, _miks=oa.miks_yaz: notlar.append(("müzik dosyası", a[-1])) or _miks(*a))
    sarki = {"id": "y5", "altyazi": "yok", "yeniden": {"asil": "42", "muzik": True}}
    muzikli = y.kur(sarki, METIN, None, calistir, notlar, str(KOK / "video/muzik/gerilim_gizem/0001.opus"))
    assert "müzik senin yüklediğin" in notlar and notlar[-1] != "müziksiz" and _iz(muzikli, "a") not in (_iz(asil, "a"), _iz(sessiz, "a")) and isler == []
    assert [n[1] for n in notlar if isinstance(n, tuple)] == [str(KOK / "video/muzik/gerilim_gizem/0001.opus")] and "muzik_dosya" not in yazili
    with pytest.raises(RuntimeError, match="yüklediğin müzik açılamadı"):
        y.kur(sarki, METIN, None, calistir, [], "")
    notlar[:] = [n for n in notlar if isinstance(n, str)]

    # Yeni ses: yalnız seslendirme çalışır, müzik ve görüntü eskisinin
    calistir.sureler[:] = [2.0, 4.0]
    iki = y.kur({"id": "y2", "altyazi": "yok", "anlatici_cins": "erkek", "anlatici": "korku", "yeniden": {"asil": "42", "ses": True}}, METIN, None, calistir, notlar)
    assert isler == ["otonom_tts.py"] and _iz(iki, "a") != _iz(asil, "a")
    okunan = json.loads(Path(y.calisma({"id": "y2"}), "tts_voxcpm2.json").read_text(encoding="utf-8"))
    assert [x["metin"] for x in okunan["satirlar"]] == ["İlk sahne.", "Son sahne."] and okunan["kayit"] == str(oa.anlatici_kaydi(s["kurgu"].ruh, "erkek"))
    assert okunan["tohum"] != s["kurgu"].tohum                  # aynı sesle baştan okutulan söz birebir aynı çıkmaz
    a, b = u.olc(str(asil)), u.olc(iki)
    assert (a["w"], a["h"], a["fps"]) == (b["w"], b["h"], b["fps"]) and abs(a["sure"] - b["sure"]) < .2

    # Yalnız kapak: video kodlanmaz
    isler.clear()
    kapak = y.kur({"id": "y3", "yeniden": {"asil": "42", "kapak": "VID"}}, METIN, None, calistir, notlar)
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
        return str(kok / "otonom_y1_720p60.mp4")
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


def test_yalniz_kapakta_yeni_video_yuklenmez_kapak_yayindakine_gider(pod, monkeypatch):
    giden, yayin, paylasim, kok = pod

    def kur(job, *a):
        os.makedirs(y.calisma(job))
        Path(y.calisma(job), "kapak.mp4.kapak.jpg").write_bytes(b"jpg")
        return os.path.join(y.calisma(job), "kapak.mp4")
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
    monkeypatch.setattr(y, "kur", lambda *a: alan.append((a[-1], dosya.exists())) or str(kok / "b.mp4"))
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
    is_ = {**YENI, "id": "z1d", "hazir_video": "kurgu:42", "yayin_turu": "short", "altyazi": "yok", "anlatici_cins": "erkek", "muzik_kayit": {"id": "m1", "ad": "Şarkım"}, "yeniden": {"asil": "42", "eski": "VID", "ses": True, "diller": ["es"]}}
    d.process_job(is_, "auto", ["en"])
    assert isler == ["otonom_tts.py"] and okutulan == [(ceviri["satirlar"], s["kurgu"].ruh, "erkek", "es")], "düzeltilmiş videonun sesi seçilen sestir"
    assert calan == [str(muzik)] and not muzik.parent.exists(), "yüklenen müzik öteki dilde de çalar, iş bitince silinir"
    assert giden[0]["dil"] == "es" and giden[0]["satirlar"] == ["İlk sahne.", "Son sahne."]
    assert giden[1]["sonuc"]["is"] == "42" and "neden" not in giden[1]["sonuc"] and len(giden) == 2, giden
    kayit = json.loads((tmp_path / "sira/42-es.json").read_text(encoding="utf-8"))
    assert os.path.isfile(kayit["video"]) and kayit["bilgi"]["youtube"] == "VID" and kayit["bilgi"]["dil"] == "es"
    assert biten[-1] == {"id": "z1d", "sessiz": True} and not os.path.isdir(y.calisma(is_))
    assert {p.name: p.stat().st_mtime for p in (tmp_path / "kurgu/42").iterdir()} == sakli
    assert {p.name: p.read_bytes() for p in tmp_path.glob("otonom_42*")} == eski
    # Görüntüsü silinmişse nedeni yazılır, iş kuyrukta kalmaz
    giden.clear()
    d.process_job({**is_, "id": "z2d", "yeniden": {"asil": "yok", "diller": ["es", "de"]}}, "auto")
    assert [(x["sonuc"]["dil"], "artık saklı değil" in x["sonuc"]["neden"]) for x in giden] == [("es", True), ("de", True)] and biten[-1]["id"] == "z2d"
