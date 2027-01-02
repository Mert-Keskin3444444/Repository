"""Otonom daemon + YouTube yayını: başlık/açıklama/yorum, yeniden üretim koruması, pod kapanışı."""
import base64
import http.client
import io
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
from pathlib import Path
from types import SimpleNamespace

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "video"))

import otonom_daemon as d  # noqa: E402
import otonom_yayin as y  # noqa: E402

YENI = {
    "id": "a1", "konu": "Işık saçan kapı", "baslik": "Ormandaki Kapı Neden Işık Saçıyor?",
    "aciklama": "Küçük robot bir kapı bulur. Sizce ardında ne var?", "etiketler": ["orman", "robot"],
    "ilk_yorum": "Kapıyı siz olsanız açar mıydınız?", "sahne_promptlari": ["scene one " * 5, "scene two " * 5, "scene three " * 5],
    "seslendirmeler": ["Bir.", "İki.", "Üç."], "sure": 15, "yayin_turu": "short", "cozunurluk": "720p60",
}
ESKI = {
    "id": "e1", "sure": 15, "konu": "[Anime • 15sn • 720p60 • oto • short] Bulutların üstündeki terk edilmiş şehir",
    "prompt": "**1) BAŞLIK**\n**Bulutların Üstünde Kim Yaşıyordu? #Shorts**\n\n**2) AÇIKLAMA + 5 Hashtag**\n"
              "Terk edilmiş şehrin sırrı bu gece çözülüyor.\nHazır mısınız?\n#gizem #anime\n\n3) TOPLAM SÜRE: 15 sn\n"
              "- **Vurucu Türkçe Seslendirme:** \"Şehir yüz yıldır sessizdi.\"\n- **İngilizce Wan 2.2 Prompt:** A slow aerial shot over an abandoned city above the clouds\n"
              "- **Vurucu Türkçe Seslendirme:** \"Ta ki bu geceye kadar.\"\n- **İngilizce Wan 2.2 Prompt:** Close up of a lantern lighting up in a dark window at night\n",
}


def test_worker_testleri():
    if not shutil.which("node"):
        pytest.skip("node yok")
    if os.environ.get("PARCA"):
        pytest.skip("CI'da kendi iki makinesinde koşar: ci.yml, Bot testleri")
    r = subprocess.run(["node", "--test", *map(str, sorted((KOK / "tests").glob("*.test.mjs")))], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout[-4000:] + r.stderr[-1000:]


def test_ci_botun_butun_testlerini_kosar():
    """test_worker_testleri CI'da atlanır, yerine ci.yml'in "bot" işi koşar: her dosya iki kümeden birinde olmalı, biri düşerse PR yeşil görünmemeli."""
    ci = (KOK / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    agir = re.search(r'AGIR: "(.+)"', ci)[1]
    adlar = [f"tests/{x.name}" for x in (KOK / "tests").glob("*.test.mjs")]
    kume = [[x for x in adlar if bool(re.search(agir, x)) == secim] for secim in (False, True)]
    assert all(kume) and sorted(kume[0] + kume[1]) == sorted(adlar)
    assert "matrix.sira == 1 && '-vE' || '-E'" in ci and "sira: [1, 2]\n" in ci
    assert "needs: [parca, bot]" in ci and '"${{ needs.parca.result }} ${{ needs.bot.result }}" = "success success"' in ci


def test_yayin_butun_bot_testlerini_bekler():
    """Canlıya yayın da aynı iki kümeyi koşar; kümelerden biri kırmızıysa, atlandıysa ya da bir dosya dışarıda kaldıysa bot yayınlanmaz."""
    ci, yayin = [(KOK / ".github" / "workflows" / ad).read_text(encoding="utf-8") for ad in ("ci.yml", "deploy-worker.yml")]
    kume = r'          AGIR: ".+"\n          SECIM: .+\n'
    assert re.search(kume, yayin)[0] == re.search(kume, ci)[0]
    kos = r'          mapfile -t dosyalar .+\n(?: {10}.+\n)+'
    assert re.search(kos, yayin)[0] == re.search(kos, ci)[0]
    test, deploy = yayin.split("\n  deploy:\n")
    assert "sira: [1, 2]\n" in test and deploy.startswith("    needs: test\n") and "yayinla.mjs" in deploy and "yayinla.mjs" not in test.split("\njobs:\n")[1]
    assert not re.search(r"^    if:|always\(\)|continue-on-error", test + deploy.split("Dış nöbetçiyi")[0], re.M)


def test_yeni_is_metinleri_aynen_tasinir():
    m = y.is_metinleri(YENI)
    assert m["baslik"] == YENI["baslik"] and m["ilk_yorum"] == YENI["ilk_yorum"]
    assert m["prompt"].count("|||") == 2 and m["seslendirme"] == "Bir. ||| İki. ||| Üç."


def test_eski_markdown_paket_yarim_kalmaz():
    m = y.is_metinleri(ESKI)
    assert m["baslik"] == "Bulutların Üstünde Kim Yaşıyordu?"
    assert m["aciklama"] == "Terk edilmiş şehrin sırrı bu gece çözülüyor.\nHazır mısınız?"
    assert m["etiketler"] == ["gizem", "anime"]
    p = m["prompt"].split(" ||| ")
    assert len(p) == 3 and p[0] == p[1] and "lantern" in p[2]
    assert "Ta ki bu geceye kadar." in m["seslendirme"]


def test_uzun_konu_kelime_ortasindan_kesilmez():
    konu = "Karanlık ormanda " * 12
    b = y.is_metinleri({"id": "x", "konu": konu})["baslik"]
    assert len(b) <= 95 and b.split()[-1] in ("Karanlık", "ormanda")


@pytest.mark.parametrize("dikey", [True, False])
def test_snippet_shorts_etiketi_yalniz_dikeyde(dikey):
    s = y.youtube_snippet(y.is_metinleri(YENI), dikey)
    assert ("#shorts" in s["description"]) is dikey and ("shorts" in s["tags"]) is dikey
    assert s["description"].startswith(YENI["aciklama"])


class _Yanit(io.BytesIO):
    def __init__(self, govde=b"{}", headers=None):
        super().__init__(govde)
        self.headers = headers or {}


def test_kopan_yukleme_kaldigi_yerden_surer(tmp_path, monkeypatch):
    v = tmp_path / "v.mp4"
    v.write_bytes(b"0123456789")
    monkeypatch.setattr(y, "YUKLEME_PARCA", 4)
    araliklar, oturum = [], []

    def istek(url, token, data=None, method="GET", tur="", ek=None, timeout=0):
        if method == "POST":
            oturum.append(url)
            return _Yanit(headers={"Location": "https://oturum"})
        araliklar.append(ek["Content-Range"])
        n = len(araliklar)
        if n == 2:
            raise urllib.error.URLError("koptu")
        if ek["Content-Range"].startswith("bytes 8-"):
            return _Yanit(b'{"id": "VID"}')
        son = {1: "bytes=0-3", 3: "bytes=0-5", 4: "bytes=0-7"}.get(n, "bytes=0-7")
        raise urllib.error.HTTPError(url, 308, "", {"Range": son}, None)

    monkeypatch.setattr(y, "_istek", istek)
    assert y._parcali_yukle(str(v), "t", {}, bekle=lambda s: None) == "VID"
    assert len(oturum) == 1 and "bytes */10" in araliklar and "bytes 6-9/10" in araliklar


def test_baytlari_varan_ama_kaydedilmeyen_video_yeniden_sorulur(tmp_path, monkeypatch):
    """Bütün baytlar varmışken gelen 308'den sonra boş parça ("bytes 10-9/10") yollanırsa YouTube reddeder; yüklenmiş video düşmüş sayılırdı."""
    v = tmp_path / "v.mp4"
    v.write_bytes(b"0123456789")
    araliklar = []

    def istek(url, token, data=None, method="GET", tur="", ek=None, timeout=0):
        if method == "POST":
            return _Yanit(headers={"Location": "https://oturum"})
        araliklar.append(ek["Content-Range"])
        if len(araliklar) == hazir:
            return _Yanit(b'{"id": "VID"}')
        raise urllib.error.HTTPError(url, 308 if ek["Content-Range"] in ("bytes 0-9/10", "bytes */10") else 400, "", {"Range": "bytes=0-9"}, None)

    monkeypatch.setattr(y, "_istek", istek)
    hazir = 4
    assert y._parcali_yukle(str(v), "t", {}, bekle=lambda s: None) == "VID" and araliklar == ["bytes 0-9/10"] + ["bytes */10"] * 3
    hazir, beklemeler = 0, []                   # hiç kaydedilmezse sonsuza kadar sorulmaz
    with pytest.raises(urllib.error.HTTPError):
        y._parcali_yukle(str(v), "t", {}, bekle=beklemeler.append)
    assert beklemeler == [2, 4, 8, 16, 32]


@pytest.mark.parametrize("otomatik,gizlilik,yorum", [(True, "public", 1), (False, "private", 0)])
def test_manuel_modda_gizli_yuklenir(monkeypatch, otomatik, gizlilik, yorum):
    meta, yorumlar = [], []
    monkeypatch.delenv("MERT_YT_PRIVACY", raising=False)
    monkeypatch.setattr(y, "access_token_al", lambda: "t")
    monkeypatch.setattr(y, "_parcali_yukle", lambda p, t, m: meta.append(m) or "VID")
    monkeypatch.setattr(y, "kapak_uret", lambda *a: False)
    monkeypatch.setattr(y, "ilk_yorum_at", lambda *a: yorumlar.append(a) or "")
    s = y.youtube_yayinla("v.mp4", y.is_metinleri(YENI), True, otomatik)
    assert s["ok"] and meta[0]["status"]["privacyStatus"] == gizlilik and len(yorumlar) == yorum


@pytest.mark.parametrize("dikey", [True, False])
def test_short_kapagi_icin_erken_uyari_verilmez(monkeypatch, tmp_path, dikey):
    """Short kapağını bot video işlenince takar; ilk denemenin reddi kusur değildir. Yatay videoda ikinci deneme yoktur."""
    v = tmp_path / "v.mp4"
    (tmp_path / "v.mp4.kapak.jpg").write_bytes(b"jpg")

    def reddet(*a, **k):
        raise urllib.error.HTTPError("u", 400, "x", {}, io.BytesIO(b"{}"))

    monkeypatch.setattr(y, "access_token_al", lambda: "t")
    monkeypatch.setattr(y, "_parcali_yukle", lambda *a: "VID")
    monkeypatch.setattr(y, "_istek", reddet)
    s = y.youtube_yayinla(str(v), y.is_metinleri(YENI), dikey, False)
    assert s["ok"] and any("kapak" in u for u in s["uyarilar"]) is not dikey


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_kapak_secenekleri_bota_birlikte_gider(tmp_path, monkeypatch):
    giden, yol = [], str(tmp_path / "v.mp4")
    monkeypatch.setattr(d, "bildir", lambda p, **_: giden.append(p["kapak"]))
    d.kapagi_gonder(yol, "VID", "Kapı", True)
    assert giden == []                                          # kapak yoksa bota da bir şey gitmez
    for ek in ("kapak", "kapak2", "kapaklar"):
        (tmp_path / f"v.mp4.{ek}.jpg").write_bytes(ek.encode())
    d.kapagi_gonder(yol, "VID", "Kapı", True)
    coz = lambda x: base64.b64decode(x).decode()
    assert (coz(giden[0]["jpg"]), coz(giden[0]["pano"]), [coz(x) for x in giden[0]["oteki"]]) == ("kapak", "kapaklar", ["kapak2"])


def test_kapak_dikey_karede_uretilir(tmp_path):
    v, k = str(tmp_path / "v.mp4"), str(tmp_path / "k.jpg")
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc=s=720x1280:d=2:r=10", v], capture_output=True, check=True)
    assert y.kapak_uret(v, "Ormandaki Kapı: %100 Gerçek mi, 'Rüya' mı?", k) and y._boyut(k) == (720, 1280)
    assert all(len(s) <= 20 for s in y._satirlar("Ormandaki Kapı Neden Işık Saçıyor Acaba", 20))


@pytest.fixture
def daemon(tmp_path, monkeypatch):
    monkeypatch.setattr(d, "DURUM_DOSYASI", str(tmp_path / "q" / "isler.json"))
    monkeypatch.setattr(d.time, "sleep", lambda s: None)
    monkeypatch.setattr(d, "RUNPOD_API_KEY", "K")
    monkeypatch.setattr(d, "RUNPOD_POD_ID", "P")
    monkeypatch.setattr(d, "_nabiz_dongusu", lambda: None)
    monkeypatch.setattr(d, "_is_bitis", float("inf"))
    monkeypatch.setattr(d, "fetch_queue", lambda: {})
    monkeypatch.setattr(d.paylasim_gonder, "SIRA", str(tmp_path / "q" / "paylasim"))
    monkeypatch.setattr(d.paylasim_gonder, "arkada_gonder", lambda: None)
    monkeypatch.setattr(d.otonom_inceleme, "gonder", lambda *a: None)
    return monkeypatch


def test_bildirim_dusse_bile_is_ikinci_kez_uretilmez(daemon):
    gonderilen = []
    daemon.setattr(d, "bildir", lambda p, deneme=3: False)
    d.isi_bitir({"id": "a1", "message": "tamam"})
    daemon.setattr(d, "bildir", lambda p, deneme=3: gonderilen.append(p) or True)
    assert d.siradaki_is([{"id": "a1"}, {"id": "b2"}])["id"] == "b2"
    assert gonderilen == [{"id": "a1", "message": "tamam"}]


def test_surekli_coken_is_iki_denemede_birakilir(daemon):
    giden = []
    daemon.setattr(d, "bildir", lambda p, deneme=3: giden.append(p) or True)
    assert d.siradaki_is([{"id": "a1", "konu": "k"}]) and d.siradaki_is([{"id": "a1", "konu": "k"}])
    assert d.siradaki_is([{"id": "a1", "konu": "k"}]) is None
    assert "BIRAKILDI" in giden[-1]["message"]


def _saat(monkeypatch):
    t = [1000.0]
    monkeypatch.setattr(d.time, "time", lambda: t[0])
    monkeypatch.setattr(d.time, "sleep", lambda s: t.__setitem__(0, t[0] + s))
    return t


@pytest.mark.parametrize("ulasilir,sinir", [(True, 60), (False, 600)])
def test_bostaki_pod_zamaninda_kapanir(daemon, ulasilir, sinir):
    t = _saat(daemon)
    daemon.setattr(d, "son_aktivite", lambda: 0.0)
    daemon.setattr(d, "bildir", lambda p, deneme=3: True)

    def kuyruk():
        if not ulasilir:
            raise urllib.error.URLError("yok")
        return {"queue": []}

    daemon.setattr(d, "fetch_queue", kuyruk)
    daemon.setattr(d, "terminate_self_pod", lambda: True)
    d.main()
    assert sinir <= t[0] - 1000 <= sinir + 5


def test_pod_silinemezse_daemon_vazgecmez(daemon):
    _saat(daemon)
    sonuc = iter([False, False, True])
    giden = []
    daemon.setattr(d, "son_aktivite", lambda: 0.0)
    daemon.setattr(d, "fetch_queue", lambda: {"queue": []})
    daemon.setattr(d, "bildir", lambda p, deneme=3: giden.append(p["message"]) or True)
    daemon.setattr(d, "terminate_self_pod", lambda: next(sonuc))
    d.main()
    assert sum("KAPATAMADI" in m for m in giden) == 1  # iki deneme, tek uyari


def test_son_yazilan_dosyadan_itibaren_60_sn_sayilir(daemon):
    """Tazelik penceresi ust uste binip sureyi 120 sn'ye cikariyordu."""
    t = _saat(daemon)
    daemon.setattr(d, "son_aktivite", lambda: 1030.0)
    daemon.setattr(d, "fetch_queue", lambda: {"queue": []})
    daemon.setattr(d, "bildir", lambda p, deneme=3: True)
    daemon.setattr(d, "terminate_self_pod", lambda: True)
    d.main()
    assert 1090 <= t[0] <= 1095


def test_is_surerken_ve_kuyruk_doluyken_pod_kapanmaz(daemon):
    t = _saat(daemon)
    olay = []
    kuyruklar = iter([[{"id": "a"}], [{"id": "b"}]])
    daemon.setattr(d, "son_aktivite", lambda: 0.0)
    daemon.setattr(d, "fetch_queue", lambda: {"queue": next(kuyruklar, [])})
    daemon.setattr(d, "bildir", lambda p, deneme=3: True)

    def is_yap(job, mod, dil):
        olay.append(job["id"])
        t[0] += 3600
        d.isi_bitir({"id": job["id"], "message": ""})

    daemon.setattr(d, "process_job", is_yap)
    daemon.setattr(d, "terminate_self_pod", lambda: olay.append("kapat") or True)
    d.main()
    assert olay == ["a", "b", "kapat"]


def test_klon_ornegi_siradaki_videodan_once_bir_kez_okunur_ve_pod_onun_icin_acik_kalmaz(daemon):
    t = _saat(daemon)
    olay, istek = [], {"ses": "m3k", "soz": "s", "an": 1}
    daemon.setattr(d.otonom_sesim, "_denenen", set())
    daemon.setattr(d, "son_aktivite", lambda: 0.0)
    daemon.setattr(d, "fetch_queue", lambda: {"queue": [{"id": "a"}], "ses_ornek": [istek]})        # bota ulaşmayan örnek istenmeye devam eder
    daemon.setattr(d, "bildir", lambda p, deneme=3: True)

    def oku(i, calistir):
        olay.append(i["ses"])
        d.otonom_sesim._denenen.add((i["ses"], i["an"]))
        t[0] += 300

    daemon.setattr(d.otonom_sesim, "ornek_yap", oku)
    daemon.setattr(d, "process_job", lambda job, mod, dil: olay.append(job["id"]) or d.isi_bitir({"id": job["id"], "message": ""}))
    daemon.setattr(d, "terminate_self_pod", lambda: olay.append("kapat") or True)
    d.main()
    assert olay == ["m3k", "a", "kapat"]


def test_takilan_adim_is_sinirinda_kesilir(daemon):
    daemon.setattr(d, "_is_bitis", d.time.time() + 0.5)
    rc, not_ = d._run_step(["sleep", "30"], 3600)
    assert rc == 1 and "TimeoutExpired" in not_
    assert "süre sınırı" in d._run_step(["true"], 10)[1]


def test_ilerlemeyen_yukleme_sonsuza_dek_donmez(tmp_path, monkeypatch):
    video = tmp_path / "v.mp4"
    video.write_bytes(b"x" * 10)
    istekler, beklemeler = [], []

    class Oturum(io.BytesIO):
        headers = {"Location": "https://yukle"}

    def istek(url, token, data=None, method="GET", *a):
        if method == "POST":
            return Oturum(b"{}")
        istekler.append(url)
        assert len(istekler) < 50, "sonsuz döngü"
        raise urllib.error.HTTPError(url, 308, "Resume", {}, None)

    monkeypatch.setattr(y, "_istek", istek)
    with pytest.raises(urllib.error.HTTPError):
        y._parcali_yukle(str(video), "t", {}, bekle=beklemeler.append)
    assert beklemeler == [2, 4, 8, 16, 32]


@pytest.mark.parametrize("kopuk", [http.client.IncompleteRead(b"{"), b'{"id": "V'])
def test_yarida_kesilen_yanit_ikinci_kopya_yukletmez(monkeypatch, tmp_path, kopuk):
    v = tmp_path / "v.mp4"
    v.write_bytes(b"0123456789")
    araliklar = []

    class Yanit(io.BytesIO):
        headers = {"Location": "oturum"}

        def read(self, *a):
            if isinstance(kopuk, Exception) and len(araliklar) == 1:
                raise kopuk
            return super().read(*a)

    def istek(url, token, data=None, method="GET", tur="", ek=None, timeout=30):
        if method == "POST":
            return Yanit(b"")
        araliklar.append(ek["Content-Range"])
        return Yanit(kopuk if len(araliklar) == 1 and isinstance(kopuk, bytes) else b'{"id": "VID"}')

    monkeypatch.setattr(y, "_istek", istek)
    assert y._parcali_yukle(str(v), "t", {}, bekle=lambda s: None) == "VID"
    assert araliklar == ["bytes 0-9/10", "bytes */10"]


@pytest.mark.parametrize("stil,gercekci", [("Real live-action film frame shot on 35mm.", True), ("Hand-painted anime film look, crisp line art.", False),
                                          ("Stylized 3D animated feature look.", False)])
def test_gercekci_video_youtube_yapay_zeka_beyaniyla_yuklenir(monkeypatch, stil, gercekci):
    meta = []
    monkeypatch.setattr(y, "access_token_al", lambda: "t")
    monkeypatch.setattr(y, "_parcali_yukle", lambda p, t, m: meta.append(m) or "VID")
    monkeypatch.setattr(y, "kapak_uret", lambda *a: False)
    metin = y.is_metinleri({**YENI, "sahne_promptlari": [f"A child paints a cartoon owl on the wall. {stil}"]})
    y.youtube_yayinla("v.mp4", metin, True, False)
    assert meta[0]["status"]["containsSyntheticMedia"] is gercekci
    assert ("Bu video yapay zekâ ile üretildi." in meta[0]["snippet"]["description"]) is gercekci and "yapay zekâ ile üretildi." in meta[0]["snippet"]["description"]


@pytest.mark.parametrize("hata", [None, 403])
def test_turkce_altyazi_ayri_parca_olarak_yuklenir(monkeypatch, tmp_path, hata):
    v, giden = tmp_path / "v.mp4", []
    (tmp_path / "v.mp4.srt").write_text("1\n00:00:00,100 --> 00:00:01,000\nIşık söndü.\n\n", encoding="utf-8")

    def istek(url, token, data=None, method="GET", tur="", ek=None, timeout=30):
        giden.append((url, data, tur))
        if hata:
            raise urllib.error.HTTPError(url, hata, "x", {}, io.BytesIO(b'{"error": {"message": "kota"}}'))
        return _Yanit()

    monkeypatch.setattr(y, "access_token_al", lambda: "t")
    monkeypatch.setattr(y, "_parcali_yukle", lambda *a: "VID")
    monkeypatch.setattr(y, "kapak_uret", lambda *a: False)
    monkeypatch.setattr(y, "ilk_yorum_at", lambda *a: "")
    monkeypatch.setattr(y, "_istek", istek)
    s = y.youtube_yayinla(str(v), y.is_metinleri(YENI), True, False)
    (url, govde, tur), = giden
    assert "/upload/youtube/v3/captions?uploadType=multipart" in url
    # Gövde gerçek bir MIME okuyucusuyla da iki parçadır
    from email import message_from_bytes
    p = message_from_bytes(f"Content-Type: {tur}\r\n\r\n".encode() + govde).get_payload()
    assert json.loads(p[0].get_payload(decode=True))["snippet"] == {"videoId": "VID", "language": "tr", "name": "", "isDraft": False}
    assert p[1].get_payload(decode=True).decode().rstrip().endswith("Işık söndü.")
    assert s["ok"] and any("altyazı" in u for u in s["uyarilar"]) is bool(hata)


@pytest.mark.parametrize("yanitlar, sonuc, istek_sayisi", [
    ([TimeoutError("zaman aşımı"), None], "", 2), ([503, 500, None], "", 3),
    ([TimeoutError("yanıt yolda kayboldu"), 409], "", 2),       # ilk istek aslında gitmiş: aynı altyazı ikinci kez eklenmez, uyarı da yazılmaz
    ([503] * 3, "HTTP 503: kota", 3), ([403], "HTTP 403: kota", 1)])
def test_altyazi_gecici_hatada_yinelenir(monkeypatch, yanitlar, sonuc, istek_sayisi):
    giden = []

    def istek(url, token, data=None, method="GET", tur="", ek=None, timeout=30):
        giden.append(data)
        if isinstance(y_ := yanitlar[len(giden) - 1], int):
            raise urllib.error.HTTPError(url, y_, "x", {}, io.BytesIO(b'{"error": {"message": "kota"}}'))
        if y_:
            raise y_
        return _Yanit()

    monkeypatch.setattr(y, "_istek", istek)
    assert y.altyazi_ekle("VID", "t", b"1", bekle=lambda s: None) == sonuc
    assert len(giden) == istek_sayisi and len(set(giden)) == 1


def test_etiketler_youtube_toplam_sinirinda():
    metin = {"baslik": "B", "aciklama": "a", "etiketler": [f"{i}" + "x" * 90 for i in range(8)] + ["kisa"]}
    t = y.youtube_snippet(metin, True)["tags"]
    assert sum(len(e) + 1 for e in t) <= 500 and {"shorts", "kisa"} <= set(t)


def test_uzun_turkce_aciklama_youtube_bayt_sinirinda():
    metin = {"baslik": "B", "aciklama": "ğüşöçı" * 800, "etiketler": []}
    aciklama = y.youtube_snippet(metin, True)["description"]
    assert len(aciklama.encode()) <= 5000 and "Bu video yapay zekâ ile üretildi.\n\n#shorts" in aciklama


@pytest.mark.parametrize("govde, beklenen", [
    (b'{"error": "invalid_grant", "error_description": "Token has been expired or revoked."}', "YOUTUBE_REFRESH_TOKEN yenilenmeli"),
    (b'{"error": "invalid_client", "error_description": "The OAuth client was not found."}', "HTTP 400: The OAuth client was not found."),
    (b'{"error": {"message": "uploadLimitExceeded"}}', "HTTP 400: uploadLimitExceeded"),
    (b"<html>", "HTTP 400"),
])
def test_yukleme_hatasinin_nedeni_mesaja_yazilir(monkeypatch, govde, beklenen):
    """Oturum sunucusu hatayı düz metin yollar: süresi dolan oturum Telegram'a yalnız "HTTP 400" diye düşüyordu."""
    for ad in ("CLIENT_ID", "CLIENT_SECRET", "REFRESH_TOKEN"):
        monkeypatch.setenv(f"YOUTUBE_{ad}", "x")

    def ac(istek, timeout=0):
        raise urllib.error.HTTPError(istek.full_url, 400, "x", {}, io.BytesIO(govde))

    monkeypatch.setattr(y.urllib.request, "urlopen", ac)
    sonuc = y.youtube_yayinla("yok.mp4", y.is_metinleri(YENI), True, True)
    assert not sonuc["ok"] and sonuc["hata"].endswith(beklenen)


def test_yuklenemeyen_video_silinmez_ve_yeniden_render_edilmez(daemon, tmp_path):
    v = tmp_path / "otonom_chunk_1_00.mp4"
    v.write_bytes(b"x")
    giden, sonuc = [], {"ok": False, "video_id": "", "url": "", "hata": "HTTP 401", "uyarilar": []}
    daemon.setattr(d, "bildir", lambda p, deneme=3: giden.append(p) or True)
    daemon.setattr(d, "_latest_mp4_fps", lambda p=None: 60.0)
    daemon.setattr(d, "_fetch_runpod_balance", lambda: None)
    daemon.setattr(d, "_run_step", lambda *a, **k: pytest.fail("yeniden render edildi"))
    daemon.setattr(d, "youtube_yayinla", lambda *a, **k: dict(sonuc))
    d.process_job({**YENI, "hazir_video": str(v)}, "auto")
    tekrar = giden[-1]["tekrar"]
    assert v.exists() and tekrar["hazir_video"] == str(v) and "HTTP 401" in giden[-1]["message"]
    sonuc.update(ok=True, video_id="VID", url="https://youtu.be/VID", hata="")
    d.process_job({**tekrar, "id": "a1y"}, "auto")
    assert "YAYINDA" in giden[-1]["message"] and "tekrar" not in giden[-1]


class _Runpod:
    """RunPod'un iki adresi; olmayan yol HTTPError verir. istekler: (yol, gövde)."""
    def __init__(self, v2=None, graphql=None):
        self.v2, self.graphql, self.istekler = v2, graphql, []

    def __call__(self, url, method="GET", payload=None, headers=None, timeout=20):
        eski = "graphql" in url
        self.istekler.append(("graphql" if eski else url.removeprefix("https://api.runpod.io/v2/"), payload))
        assert eski or headers == {"Authorization": f"Bearer {d.RUNPOD_API_KEY}"} and d.RUNPOD_API_KEY not in url
        yanit = self.graphql if eski else self.v2
        if yanit is None:
            raise urllib.error.HTTPError(url, 410, "Gone", {}, None)
        return yanit


def test_graphql_hatasi_basari_sayilmaz(daemon):
    daemon.setattr(d, "_http_json", _Runpod(graphql={"errors": [{"message": "x"}]}))
    assert d.terminate_self_pod() is False and d._fetch_runpod_balance() is None


def test_pod_yeni_adresten_kapanir_eskisi_yedektir(daemon, capsys):
    """RunPod GraphQL'i 2027 başında kapatıyor: kapanınca pod açık kalıp para yazmasın."""
    r = _Runpod(v2={})
    daemon.setattr(d, "_http_json", r)
    assert d.terminate_self_pod() and r.istekler == [(f"pods/{d.RUNPOD_POD_ID}/action", {"action": "terminate"})]
    r = _Runpod(graphql={"data": {"podTerminate": None}})
    daemon.setattr(d, "_http_json", r)
    assert d.terminate_self_pod() and [i[0] for i in r.istekler] == [f"pods/{d.RUNPOD_POD_ID}/action", "graphql"]
    gunluk = capsys.readouterr().out
    assert "(terminate, v2): HTTPError 410" in gunluk and d.RUNPOD_API_KEY not in gunluk


def test_bakiye_iki_adresten_okunur(daemon):
    daemon.setattr(d, "_http_json", _Runpod(v2={"balanceAmount": 7.5, "billingMode": "PREPAID"}))
    assert d._fetch_runpod_balance() == 7.5
    daemon.setattr(d, "_http_json", _Runpod(graphql={"data": {"myself": {"clientBalance": 3}}}))
    assert d._fetch_runpod_balance() == 3.0
    daemon.setattr(d, "_http_json", _Runpod(graphql={"data": {"myself": None}}))
    assert d._fetch_runpod_balance() is None


def test_silinen_podun_bos_yaniti_hata_sayilmaz(daemon):
    yanit = io.BytesIO(b"")
    daemon.setattr(d.urllib.request, "urlopen", lambda *a, **k: yanit)
    assert d._http_json("https://api.runpod.io/v2/x") == {}


@pytest.mark.parametrize("mod", ["auto", "manuel"])
def test_process_job_uctan_uca(daemon, tmp_path, mod):
    """Render/ses sahte; seçim, metinler ve bildirim gerçek akıştan geçer."""
    import otonom_uretim
    isler, giden, yayin = [], [], []

    def uret(is_id, prompt, seslendirme, sure, res, tts, dikey, konu, py, calistir, asama, anlatici, tarz, altyazi, kapak, dizi,
             ara_cekimler, kurgu, konusanlar, imza, anlatici_cins, anlatici_kayit, foto, kurgu_kalsin, muzik, muzik_dosya, abone, yorum, basta):
        assert (abone, yorum, basta) == ((True, "robot gelsin", "Neden durdu?") if is_id == "short" else (False, "", ""))
        assert anlatici_kayit is None and foto == muzik_dosya == "" and kurgu_kalsin
        assert imza == ("" if is_id == "short" else None)   # imzasız seçimi, seçilmemişten ayrı kalır
        assert konusanlar is None                           # konuşmasız iş eskisi gibi anlatıcıyla üretilir
        assert calistir is d._run_step                      # iş süre sınırı üretim adımlarında da geçerli
        assert (anlatici, anlatici_cins, tarz, muzik) == (("huzun", "erkek", "duygu", "yok") if is_id == "short" else ("", "", "", ""))      # alanlar eksikse iş düşmez
        assert (altyazi, kapak, dizi) == (("neon", "Kaç!", {"id": "d1", "bolum": 2}) if is_id == "short" else ("oto", YENI["baslik"], None))
        assert (ara_cekimler, kurgu) == (([{"sahne": 2, "prompt": "x"}], "sade") if is_id == "short" else (None, ""))
        (tmp_path / f"{is_id}.mp4.kapak.jpg").write_bytes(b"jpg")
        parca = tmp_path / f"otonom_chunk_{is_id}_00.mp4"
        parca.write_bytes(b"x")
        isler.append((prompt.count("|||"), seslendirme.count("|||"), dikey, parca))
        return {"yol": str(tmp_path / f"{is_id}.mp4"), "ses_ok": True, "parcalar": [str(parca)], "notlar": ["ok"]}

    daemon.setattr(otonom_uretim, "uret_video", uret)
    daemon.setattr(d, "_latest_mp4_fps", lambda p=None: 60.0)
    daemon.setattr(d, "_fetch_runpod_balance", lambda: 7.0)
    daemon.setattr(d, "bildir", lambda p, deneme=3: giden.append(p) or True)
    daemon.setattr(d, "youtube_yayinla", lambda v, m, dikey, otomatik, **k: yayin.append((m, dikey, otomatik)) or
                   {"ok": True, "video_id": "VID", "url": "https://youtu.be/VID", "hata": "", "uyarilar": []})
    arsiv = {}
    daemon.setattr(d.arsiv_gonder, "not_birak", lambda yol, bilgi: arsiv.update({bilgi["is"]: bilgi}))
    for tur in ("short", "video"):
        d.process_job({**YENI, "id": tur, "yayin_turu": tur, **({"kusurlar": ["kısa başlık"], "ai_izi": "gpt-oss-120b 6.1sn tamam", "anlatici": "huzun", "anlatici_cins": "erkek", "muzik": "yok", "tarz": "duygu", "altyazi": "neon", "kapak": "Kaç!", "imza": "", "abone": True, "sonu_basta": "Neden durdu?", "yorum": "robot gelsin",
                                                                          "dizi": {"id": "d1", "bolum": 2}, "kurgu": "sade",
                                                                          "ara_cekimler": [{"sahne": 2, "prompt": "x"}]} if tur == "short" else {})}, mod)
    assert [i[:3] for i in isler] == [(2, 2, True), (2, 2, False)]
    assert (arsiv["short"]["kusurlar"], arsiv["short"]["ai_izi"], arsiv["short"]["kapak"]) == (["kısa başlık"], "gpt-oss-120b 6.1sn tamam", "Kaç!")
    assert (arsiv["short"]["ara_cekimler"], arsiv["short"]["kurgu"]) == ([{"sahne": 2, "prompt": "x"}], "sade")
    assert not {"kusurlar", "ara_cekimler", "kurgu"} & arsiv["video"].keys()
    assert not any(i[3].exists() for i in isler)            # yayınlanınca ara parçalar silinir
    assert [(x[1], x[2]) for x in yayin] == [(True, mod == "auto"), (False, mod == "auto")]
    son, kapak = giden[-2:]                                 # kapak en son gider: gönderilemezse iş yine bitmiş sayılır
    assert kapak == {"kapak": {"videoId": "VID", "baslik": YENI["baslik"], "short": False, "jpg": "anBn"}}
    assert YENI["baslik"] in son["message"] and ("yayin" in son) is (mod == "manuel")
    assert json.loads(Path(d.DURUM_DOSYASI).read_text())["video"]["bitti"]


@pytest.mark.parametrize("yayin,yapilir", [({"ok": True, "video_id": "VID", "url": "u", "hata": "", "uyarilar": []}, True), ({"ok": False, "hata": "kota", "uyarilar": []}, False)])
def test_ingilizce_surum_turkcesi_yayinlaninca_yapilir_ara_klasor_hep_silinir(daemon, tmp_path, yayin, yapilir):
    import otonom_uretim
    olay, kurgu, parca = [], SimpleNamespace(klasor=str(tmp_path / "ara_a")), tmp_path / "otonom_chunk_a_00.mp4"
    parca.write_bytes(b"x")
    daemon.setattr(otonom_uretim, "uret_video", lambda *a, kurgu_kalsin, **k: {"yol": str(tmp_path / "a.mp4"), "ses_ok": True, "parcalar": [str(parca)], "notlar": [], "kurgu": kurgu if kurgu_kalsin else None})
    daemon.setattr(d, "_latest_mp4_fps", lambda p=None: 60.0)
    daemon.setattr(d, "_fetch_runpod_balance", lambda: 7.0)
    daemon.setattr(d, "bildir", lambda p, deneme=3: True)
    daemon.setattr(d.arsiv_gonder, "not_birak", lambda *a: None)
    daemon.setattr(d, "youtube_yayinla", lambda *a, **k: olay.append("youtube") or yayin)
    daemon.setattr(d.paylasim_gonder, "arkada_gonder", lambda: olay.append("kopya"))
    daemon.setattr(d.otonom_dil, "sil", lambda k: olay.append(("sil", k)))

    def surum(diller, job, metin, k, dikey, video_id, kendi_ses, calistir, bitis):
        assert parca.exists() and json.loads(Path(d.DURUM_DOSYASI).read_text())["a"]["bitti"], "Türkçesi kapanmadan başlamaz"
        assert k is kurgu and calistir is d._run_step and diller == ["en", "de"] and d.time.time() + d.otonom_dil.SINIR_SEC < bitis == d._is_bitis <= d.time.time() + d.otonom_dil.sinir(2)
        olay.append(("surum", video_id, metin["baslik"]))
    daemon.setattr(d.otonom_dil, "surumleri_yap", surum)
    d.process_job({**YENI, "id": "a"}, "auto", ["de", "en"])
    assert olay == ["youtube", "kopya", *([("surum", "VID", YENI["baslik"])] if yapilir else []), ("sil", kurgu)]
    assert parca.exists() != yapilir
    olay.clear()
    d.process_job({**YENI, "id": "b"}, "auto")
    assert olay[-1] == ("sil", kurgu) and not any(x[0] == "surum" for x in olay)


def test_saglam_video_oteki_hesaplar_icin_siraya_konur(daemon, tmp_path):
    v, giden, yollama = tmp_path / "otonom_a1_720p60.mp4", [], []
    v.write_bytes(b"x")
    is_, sonuc = {**YENI, "id": "a1"}, {"ok": False, "hata": "kota doldu", "uyarilar": []}
    daemon.setattr(d, "bildir", lambda p, deneme=3: giden.append(p) or True)
    daemon.setattr(d, "_latest_mp4_fps", lambda p=None: 60.0)
    daemon.setattr(d, "_fetch_runpod_balance", lambda: None)
    daemon.setattr(d.arsiv_gonder, "not_birak", lambda *a: None)
    daemon.setattr(d, "youtube_yayinla", lambda *a, **k: sonuc)
    daemon.setattr(d.paylasim_gonder, "arkada_gonder", lambda: yollama.append(len(giden)))
    sira = Path(d.paylasim_gonder.SIRA)

    def bitir(yol, ses=True, **ek):
        d._yayinla_ve_bitir({**is_, **ek}, y.is_metinleri(is_), "auto", yol, True, ses, 0.0, [], lambda s: None)

    bitir(None)
    bitir(str(v), ses=False)                                            # sessiz video hiçbir yere gitmez
    assert not sira.exists() and not yollama
    bitir(str(v))                                                       # YouTube almadı: öteki hesaplar beklemesin
    kayit = json.loads((sira / "a1.json").read_text())
    assert kayit["video"] == str(v) and kayit["bilgi"]["youtube"] == "" and kayit["bilgi"]["baslik"] == YENI["baslik"]
    assert yollama == [len(giden)], "önce iş biter, sonra kopya gider"
    sonuc = {"ok": True, "video_id": "VID", "url": "u", "hata": "", "uyarilar": []}
    bitir(str(v), id="a1y", asil_id="a1")                               # yalnız yüklemesi tekrarlanan video yine aynı videodur
    assert [x.name for x in sira.iterdir()] == ["a1.json"] and json.loads((sira / "a1.json").read_text())["bilgi"]["youtube"] == "VID"


def test_disk_dolunca_yuklenen_video_ikinci_kez_yuklenmez(daemon, tmp_path):
    engel = tmp_path / "dosya"
    engel.write_text("")
    daemon.setattr(d, "DURUM_DOSYASI", str(engel / "isler.json"))       # klasör açılamaz: OSError
    daemon.setattr(d, "_yazilamayan", {})
    daemon.setattr(d, "bildir", lambda p, deneme=3: False)
    d.isi_bitir({"id": "a1", "message": "tamam"})
    assert d.siradaki_is([{"id": "a1"}]) is None
    daemon.setattr(d, "DURUM_DOSYASI", str(tmp_path / "isler.json"))    # disk açılınca kayıt dosyaya iner
    d._durum_yaz(d._durum_oku())
    assert json.loads((tmp_path / "isler.json").read_text())["a1"]["bitti"] and not d._yazilamayan


def test_yuklemede_kapanan_pod_videoyu_yeniden_uretmez(daemon, tmp_path):
    v, giden, yuklenen = tmp_path / "otonom_a1_720p60.mp4", [], []
    v.write_bytes(b"x")
    is_ = {**YENI, "id": "a1"}
    daemon.setattr(d, "bildir", lambda p, deneme=3: giden.append(p) or True)
    daemon.setattr(d, "_latest_mp4_fps", lambda p=None: 60.0)
    daemon.setattr(d, "_fetch_runpod_balance", lambda: None)

    def kapan(*a, **k):
        yuklenen.append(a[0])
        raise KeyboardInterrupt                                         # pod yükleme ortasında gitti

    daemon.setattr(d, "youtube_yayinla", kapan)
    assert d.siradaki_is([is_])
    with pytest.raises(KeyboardInterrupt):
        d._yayinla_ve_bitir(is_, y.is_metinleri(is_), "auto", str(v), True, True, 0.0, [], lambda s: None)
    daemon.setitem(sys.modules, "otonom_uretim", None)                  # yeniden üretmeye kalkarsa ImportError
    assert d.siradaki_is([is_])
    with pytest.raises(KeyboardInterrupt):
        d.process_job(is_, "auto")
    assert yuklenen == [str(v), str(v)]
    assert d.siradaki_is([is_]) is None and giden[-1]["tekrar"]["hazir_video"] == str(v)


def test_diske_birakilan_hazir_video_kuyruktan_sonra_bir_kez_yuklenir(daemon, tmp_path):
    v, giden, yuklenen, kutu = tmp_path / "deneme_1080p60.mp4", [], [], tmp_path / "q" / "yayin"
    v.write_bytes(b"x")
    kutu.mkdir(parents=True)
    (kutu / "deneme.json").write_text(json.dumps({**YENI, "id": "deneme", "baslik": "Deneme", "hazir_video": str(v)}), encoding="utf-8")
    (kutu / "bozuk.json").write_text("{", encoding="utf-8")
    (kutu / "liste.json").write_text("[1]", encoding="utf-8")
    (kutu / "dosyasiz.json").write_text(json.dumps({**YENI, "id": "yok", "hazir_video": str(tmp_path / "yok.mp4")}), encoding="utf-8")
    kuyruk = [{**YENI, "id": "a1", "hazir_video": str(v)}]
    for ad, deger in {"_latest_mp4_fps": lambda p=None: 60.0, "_fetch_runpod_balance": lambda: None, "son_aktivite": lambda: 0.0,
                      "eski_ara_dosyalari_sil": lambda: 0, "terminate_self_pod": lambda: True, "IDLE_STOP_SEC": -1,
                      "fetch_queue": lambda: {"yt_upload_mode": "auto", "queue": kuyruk},
                      "bildir": lambda p, deneme=3: giden.append(p) or True,
                      "youtube_yayinla": lambda yol, metin, *a, **k: yuklenen.append((metin["baslik"], metin["gercekci"])) or
                      {"ok": True, "video_id": "VID", "url": "https://youtu.be/VID", "hata": "", "uyarilar": []}}.items():
        daemon.setattr(d, ad, deger)
    daemon.setattr(d.arsiv_gonder, "bekleyenleri_gonder", lambda: None)
    daemon.setattr(d.arsiv_gonder, "not_birak", lambda *a: None)
    d.main()
    assert yuklenen == [(YENI["baslik"], True), ("Deneme", True)] and any("Deneme" in p.get("message", "") for p in giden)
    assert (kutu / "deneme.bitti").exists() and not (kutu / "deneme.json").exists() and (kutu / "dosyasiz.json").exists()
    kuyruk.clear()
    Path(d.DURUM_DOSYASI).unlink()                                      # durum kaydı zamanla silinir: video yine de ikinci kez gitmez
    d.main()
    assert len(yuklenen) == 2


@pytest.mark.parametrize("mod,ilk", [("auto", "✅ YAYINDA: "), ("manuel", "✅ HAZIR, ONAYINI BEKLİYOR: ")])
def test_yuklemenin_hemen_ardindan_kapanan_pod_ikinci_kopyayi_yuklemez(daemon, tmp_path, monkeypatch, mod, ilk):
    v, giden, yuklenen = tmp_path / "otonom_a1_720p60.mp4", [], []
    v.write_bytes(b"x")
    is_ = {**YENI, "id": "a1"}
    daemon.setattr(d, "bildir", lambda p, deneme=3: giden.append(p) or True)
    daemon.setattr(d, "_latest_mp4_fps", lambda p=None: 60.0)
    daemon.setattr(d, "_yayin_modu", lambda bastaki: bastaki)
    monkeypatch.setattr(y, "access_token_al", lambda: "t")
    monkeypatch.setattr(y, "_parcali_yukle", lambda *a: yuklenen.append(a[0]) or "VID")

    def kapan(*a, **k):
        raise KeyboardInterrupt                                         # yükleme bitti, kapak çizilirken pod gitti

    monkeypatch.setattr(y, "kapak_uret", kapan)
    assert d.siradaki_is([is_]) and d.siradaki_is([is_])                # ikinci ve son deneme
    with pytest.raises(KeyboardInterrupt):
        d._yayinla_ve_bitir(is_, y.is_metinleri(is_), mod, str(v), True, True, 0.0, [], lambda s: None)
    v.with_name(v.name + ".kapak.jpg").write_bytes(b"jpg")
    assert d.siradaki_is([is_]) is None and yuklenen == [str(v)]
    sonuc = next(p for p in giden if p.get("id") == "a1")
    assert sonuc["message"].startswith(ilk + YENI["baslik"]) and "📱 Short" in sonuc["message"] and "tekrar" not in sonuc
    assert (sonuc.get("yayin") or {}).get("videoId") == (None if mod == "auto" else "VID")
    assert giden[-1]["kapak"]["videoId"] == "VID"
    n = len(giden)
    assert d.siradaki_is([is_]) is None and not any("message" in p for p in giden[n:])      # ikinci kez haber verilmez


def test_senaryosu_degisen_is_eski_videoyla_yayinlanmaz(daemon, tmp_path):
    """Pod yüklemede kapandı, iş aynı kimlikle yeniden yazıldı: eski video yeni başlıkla yüklenmemeli."""
    v = tmp_path / "otonom_a1_720p60.mp4"
    v.write_bytes(b"x")
    is_ = {**YENI, "id": "a1", "kapak": "Kaç!"}
    daemon.setattr(d, "bildir", lambda p, deneme=3: True)

    def kayit(job):
        assert d.siradaki_is([job]) == job
        return d._durum_oku()["a1"]

    kayit(is_)
    durum = d._durum_oku()
    durum["a1"]["hazir"] = str(v)
    d._durum_yaz(durum)
    yalniz_metin = {**is_, "baslik": "Daha İyi Başlık", "aciklama": "Yeni", "tarih": "2026-12-24 09:00"}
    assert (k := kayit(yalniz_metin))["hazir"] == str(v) and k["deneme"] == 2       # video aynı, yalnız yazısı düzeldi
    for degisen in ({"sahne_promptlari": ["başka hikâye"]}, {"cozunurluk": "1080p60"}, {"ileride_gelecek_alan": 1}):
        k = kayit({**yalniz_metin, **degisen})
        assert "hazir" not in k and k["deneme"] == 1
    son = {**yalniz_metin, **degisen}
    assert kayit(son)["deneme"] == 2 and d.siradaki_is([son]) is None              # artık değişmiyorsa yine iki denemede bırakılır


@pytest.mark.parametrize("basta,sonra,herkese_acik", [("auto", "manuel", False), ("manuel", "auto", True), ("auto", None, True), ("manuel", None, False)])
def test_yayin_modu_yukleme_aninda_okunur(daemon, tmp_path, basta, sonra, herkese_acik):
    """Üretim bir saate yakın sürer; Mert bu arada modu manuele aldıysa video ona sorulmadan yayınlanmaz."""
    v, giden, yayin = tmp_path / "v.mp4", [], []
    v.write_bytes(b"x")

    def kuyruk():
        if not sonra:
            raise urllib.error.URLError("bot yanıt vermiyor")
        return {"queue": [], "yt_upload_mode": sonra}

    daemon.setattr(d, "fetch_queue", kuyruk)
    daemon.setattr(d, "bildir", lambda p, deneme=3: giden.append(p) or True)
    daemon.setattr(d, "_latest_mp4_fps", lambda p=None: 60.0)
    daemon.setattr(d, "_fetch_runpod_balance", lambda: None)
    daemon.setattr(d, "youtube_yayinla", lambda v, m, dikey, otomatik, **k: yayin.append(otomatik) or
                   {"ok": True, "video_id": "VID", "url": "https://youtu.be/VID", "hata": "", "uyarilar": []})
    d.process_job({**YENI, "id": "a1", "hazir_video": str(v)}, basta)
    assert yayin == [herkese_acik] and ("YAYINDA" in giden[-1]["message"]) is herkese_acik
    assert ("yayin" in giden[-1]) is not herkese_acik                       # gizliyse Telegram'da yayın düğmesi çıkar


def test_saati_soylenen_video_otomatik_modda_da_gizli_yuklenir(daemon, tmp_path):
    """Mert "yarın 18'de çıksın" dediyse video hemen herkese açılmaz; saatinde bot açar."""
    v, yayin = tmp_path / "v.mp4", []
    v.write_bytes(b"x")
    daemon.setattr(d, "fetch_queue", lambda: {"queue": [], "yt_upload_mode": "auto"})
    daemon.setattr(d, "bildir", lambda p, deneme=3: True)
    daemon.setattr(d, "_latest_mp4_fps", lambda p=None: 60.0)
    daemon.setattr(d, "_fetch_runpod_balance", lambda: None)
    daemon.setattr(d, "youtube_yayinla", lambda v, m, dikey, otomatik, **k: yayin.append(otomatik) or
                   {"ok": True, "video_id": "VID", "url": "https://youtu.be/VID", "hata": "", "uyarilar": []})
    d.process_job({**YENI, "id": "a1", "hazir_video": str(v), "yayin_ani": 1798560000000}, "auto")
    assert yayin == [False]


def test_arsiv_surerken_gelen_is_kapanan_podda_kalmaz(daemon):
    t, olay = _saat(daemon), []
    kuyruk = []
    daemon.setattr(d, "son_aktivite", lambda: 0.0)
    daemon.setattr(d, "bildir", lambda p, deneme=3: True)
    daemon.setattr(d, "fetch_queue", lambda: {"queue": list(kuyruk)})

    def arsiv():
        if not olay and t[0] > 1050:
            t[0] += 200
            olay.append("arsiv")
            kuyruk.append({"id": "yeni"})

    def is_yap(job, mod, dil):
        olay.append(job["id"])
        d.isi_bitir({"id": job["id"], "message": ""})                   # KV gecikir: iş listede kalmaya devam eder

    daemon.setattr(d.arsiv_gonder, "bekleyenleri_gonder", arsiv)
    daemon.setattr(d, "process_job", is_yap)
    daemon.setattr(d, "terminate_self_pod", lambda: olay.append("kapat") or True)
    d.main()
    assert olay == ["arsiv", "yeni", "kapat"]


def test_her_isin_gunlugu_kapanmadan_ayrilir(daemon):
    """İş hatayla düşse de günlüğü arşive ayrılır; arşiv ondan sonra gönderir, pod en son kapanır."""
    _saat(daemon)
    olay, kuyruk = [], [{"id": "a1"}]
    daemon.setattr(d, "son_aktivite", lambda: 0.0)
    daemon.setattr(d, "bildir", lambda p, deneme=3: True)
    daemon.setattr(d, "fetch_queue", lambda: {"queue": list(kuyruk)})
    daemon.setattr(d, "process_job", lambda job, mod, dil: kuyruk.clear() or 1 / 0)
    daemon.setattr(d.arsiv_gonder, "yarim_gunlugu_birak", lambda: olay.append("önceki açılış"))
    daemon.setattr(d.arsiv_gonder, "gunluk_birak", olay.append)
    daemon.setattr(d.arsiv_gonder, "bekleyenleri_gonder", lambda: "gönder" in olay or olay.append("gönder"))
    daemon.setattr(d, "terminate_self_pod", lambda: olay.append("kapat") or True)
    d.main()
    assert olay == ["önceki açılış", "a1", "gönder", "kapat"]


def _kiyasli_kosu(daemon, tmp_path, betik, deneme=True, gelen=()):
    """Deneme işi biter, ardından cosmos.py yerine verilen betik koşar. gelen: betik koşarken kuyruğa düşen işler."""
    olay, kuyruk, hazir = [], [{"id": "a1", **({"deneme": True} if deneme else {})}], tmp_path / "basladi"
    (tmp_path / "cosmos.py").write_text(f"import os, pathlib, sys, time\npathlib.Path({str(hazir)!r}).write_text(sys.argv[1])\n{betik}\n")
    daemon.setattr(d, "KIYAS", str(tmp_path / "cosmos.py"))
    daemon.setattr(d, "POLL_SEC", 0.05)
    daemon.setenv("MERT_IS_ID", "a1")
    daemon.setattr(d, "son_aktivite", lambda: 0.0)
    daemon.setattr(d, "IDLE_STOP_SEC", -1)
    daemon.setattr(d, "bildir", lambda p, deneme=3: olay.append(p.get("nabiz") or p.get("ilerleme") or "haber") if "kapaniyor" not in p and "id" not in p else True)

    def oku():
        if gelen and hazir.exists():
            kuyruk.extend(gelen)
            gelen.clear()
        return {"queue": list(kuyruk)}

    def is_yap(job, mod, dil):
        olay.append((job["id"], d.os.environ["MERT_DENEME"]))
        d.isi_bitir({"id": job["id"], "message": ""})

    daemon.setattr(d, "fetch_queue", oku)
    daemon.setattr(d, "process_job", is_yap)
    daemon.setattr(d.arsiv_gonder, "yarim_gunlugu_birak", lambda: None)
    daemon.setattr(d.arsiv_gonder, "gunluk_birak", lambda jid: olay.append(f"günlük {jid}"))
    daemon.setattr(d.arsiv_gonder, "bekleyenleri_gonder", lambda: olay.append("arşiv"))
    daemon.setattr(d, "terminate_self_pod", lambda: olay.append("kapat") or True)
    d.main()
    return olay, hazir


@pytest.mark.parametrize("betik,sinir,haber", [("print('ILERLEME=çiziyor')", 40, []), ("raise SystemExit(3)", 40, []), ("time.sleep(60)", 0.5, ["mesgul_P", "haber"])])
def test_denemeden_sonra_kiyas_bir_kez_kosar_ve_pod_yine_kapanir(daemon, tmp_path, betik, sinir, haber):
    """Kıyas bitse de çökse de takılsa da pod kapanır; deneme videosu ondan önce arşive gider, "ilerleme" botu yeniden üretim sandırmaz."""
    daemon.setattr(d, "KIYAS_SEC", sinir)
    daemon.setattr(d, "KIYAS_HABER_SEC", 0.1 if haber else 60)
    olay, hazir = _kiyasli_kosu(daemon, tmp_path, betik)
    assert olay == [("a1", "1"), "günlük a1", "arşiv", *haber, "günlük a1", "arşiv", "kapat"]
    assert hazir.read_text() == "a1"


def test_kiyas_mertin_isini_bekletmez(daemon, tmp_path):
    t0 = d.time.time()
    olay, _ = _kiyasli_kosu(daemon, tmp_path, "time.sleep(60)", gelen=[{"id": "mert"}])
    assert d.time.time() - t0 < 20
    assert olay[3:] == ["günlük a1", ("mert", ""), "günlük mert", "arşiv", "kapat"]


def test_kiyas_yalniz_denemede_kosar(daemon, tmp_path):
    olay, hazir = _kiyasli_kosu(daemon, tmp_path, "", deneme=False)
    assert olay == [("a1", ""), "günlük a1", "arşiv", "kapat"] and not hazir.exists()


def test_bot_kiyas_bitmeden_podu_kapatmaz():
    js = Path(d.__file__).with_name("telegram") / "kapanma.js"
    assert int(re.search(r"MESGUL_MS = (\d+) \* 60000", js.read_text(encoding="utf-8"))[1]) * 60 > d.KIYAS_SEC


@pytest.mark.parametrize("kod,deneme", [(503, 3), (400, 1)])
def test_yalniz_gecici_hata_yeniden_denenir(kod, deneme):
    n = []

    def is_():
        n.append(1)
        raise urllib.error.HTTPError("u", kod, "x", {}, None)

    with pytest.raises(urllib.error.HTTPError):
        y._yeniden_dene(is_, bekle=lambda s: None)
    assert len(n) == deneme


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_4k_kapak_youtube_sinirini_asmaz(tmp_path):
    v, k = str(tmp_path / "v.mp4"), str(tmp_path / "k.jpg")
    subprocess.run(["ffmpeg", "-y", "-f", "lavfi", "-i", "testsrc2=s=2160x3840:d=2:r=5,noise=alls=12", "-preset", "ultrafast", v],
                   capture_output=True, check=True)
    assert y.kapak_uret(v, "Deneme Başlığı", k) and y._boyut(k) == (720, 1280) and Path(k).stat().st_size < 2_000_000


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
@pytest.mark.parametrize("secim, boyut, yayinlanir", [("short", "90x160", True), ("video", "160x90", True), ("short", "160x90", False), ("video", "90x160", False)])
def test_yanlis_bicimde_cikan_video_yuklenmez(daemon, tmp_path, secim, boyut, yayinlanir):
    mp4 = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=s={boyut}:r=60:d=0.2", str(mp4)], check=True)
    yuklenen, giden = [], []
    daemon.setattr(d, "_fetch_runpod_balance", lambda: 7.0)
    daemon.setattr(d, "bildir", lambda p, deneme=3: giden.append(p) or True)
    daemon.setattr(d, "youtube_yayinla", lambda v, m, dikey, otomatik, **k: yuklenen.append(dikey) or
                   {"ok": True, "video_id": "VID", "url": "u", "hata": "", "uyarilar": []})
    d._yayinla_ve_bitir({**YENI, "id": "a", "yayin_turu": secim}, y.is_metinleri(YENI), "auto", str(mp4), secim == "short", True, 0.0, [], lambda _: None)
    assert yuklenen == ([secim == "short"] if yayinlanir else [])
    assert ("biçim yanlış" in giden[0]["message"]) is not yayinlanir


@pytest.mark.parametrize("dikey, adres", [(True, "https://www.youtube.com/shorts/VID"), (False, "https://youtu.be/VID")])
def test_paylasilan_adres_bicime_uyar(monkeypatch, tmp_path, dikey, adres):
    monkeypatch.setattr(y, "access_token_al", lambda: "t")
    monkeypatch.setattr(y, "_parcali_yukle", lambda *a: "VID")
    monkeypatch.setattr(y, "kapak_uret", lambda *a: False)
    assert y.youtube_yayinla(str(tmp_path / "v.mp4"), y.is_metinleri(YENI), dikey, False)["url"] == adres


def test_pod_acikken_yenilenen_youtube_oturumu_ve_okunus_defteri_kuyrukla_gelir(monkeypatch):
    monkeypatch.setenv("YOUTUBE_REFRESH_TOKEN", "eski")
    monkeypatch.setenv("MERT_OKUNUS", "")
    yanitlar = iter([{"ok": True, "queue": []}, {"ok": True, "queue": [], "yt_jeton": "yeni", "okunus": [["York", "Yörk"]]}])
    monkeypatch.setattr(d, "_http_json", lambda *a, **k: next(yanitlar))
    d.fetch_queue()
    assert os.environ["YOUTUBE_REFRESH_TOKEN"] == "eski"
    d.fetch_queue()
    assert os.environ["YOUTUBE_REFRESH_TOKEN"] == "yeni"
    assert json.loads(os.environ["MERT_OKUNUS"]) == [["York", "Yörk"]]          # sesi okuyan ve altyazıyı hizalayan adımlar bunu bilir


@pytest.mark.parametrize("foto,ucretli", [(None, False), ({"dosya": "d", "tanitim": {"bilgi": "Mira"}}, False), ({"dosya": "d", "tanitim": {"bilgi": "Mira", "reklam": True}}, True)])
def test_karsiligi_alinan_tanitim_youtubea_bildirilir(monkeypatch, foto, ucretli):
    meta = []
    monkeypatch.setattr(y, "access_token_al", lambda: "t")
    monkeypatch.setattr(y, "_parcali_yukle", lambda p, t, m: meta.append(m) or "VID")
    monkeypatch.setattr(y, "kapak_uret", lambda *a: False)
    monkeypatch.setattr(y, "ilk_yorum_at", lambda *a: "")
    y.youtube_yayinla("v.mp4", y.is_metinleri({**YENI, "foto": foto}), True, False)
    assert meta[0].get("paidProductPlacementDetails") == ({"hasPaidProductPlacement": True} if ucretli else None)


def test_yuklemenin_part_listesi_gonderilen_alanlardir(monkeypatch, tmp_path):
    v, adresler = tmp_path / "v.mp4", []
    v.write_bytes(b"x")

    class Yanit(io.BytesIO):
        headers = {"Location": "https://yukle"}

    monkeypatch.setattr(y, "_istek", lambda url, *a, **k: adresler.append(url) or Yanit(b'{"id": "VID"}'))
    assert y._parcali_yukle(str(v), "t", {"snippet": {}, "status": {}, "paidProductPlacementDetails": {}}) == "VID"
    assert adresler[0].endswith("&part=snippet,status,paidProductPlacementDetails")
