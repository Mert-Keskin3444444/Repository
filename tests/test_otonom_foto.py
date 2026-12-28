"""Fotoğraftan film: Mert'in fotoğrafı bottan geçici klasöre iner, ortak ana görsel ona bakılarak çizilir; alınamazsa video tariften sürer."""
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "video"), str(KOK / "video" / "runpod")]
import otonom_foto as f  # noqa: E402
import otonom_kareler as k  # noqa: E402
import otonom_sesim as s  # noqa: E402
import otonom_uretim as u  # noqa: E402

JPG = b"\xff\xd8\xff\xe0" + b"x" * 5000


@pytest.fixture
def bot(monkeypatch, tmp_path):
    durum = {"gelen": (200, JPG), "istekler": []}

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            durum["istekler"].append((self.path, self.headers["x-mert-key"]))
            self.send_response(durum["gelen"][0])
            self.send_header("Content-Length", str(len(durum["gelen"][1])))
            self.end_headers()
            self.wfile.write(durum["gelen"][1])

        def log_message(self, *a):
            pass

    sunucu = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=sunucu.serve_forever, daemon=True).start()
    monkeypatch.setenv("MERT_WORKER_URL", f"http://127.0.0.1:{sunucu.server_port}")
    monkeypatch.setenv("RUNPOD_API_KEY", "K")
    monkeypatch.setattr(s.tempfile, "tempdir", str(tmp_path))
    yield durum
    sunucu.shutdown()


def test_fotograf_gecici_klasore_iner_ve_silinince_iz_kalmaz(bot, tmp_path):
    yol, uyari = f.foto_al({"dosya": "AgAC-a_b", "ad": "Pamuk"})
    assert bot["istekler"] == [("/kuyruk_api/foto?dosya=AgAC-a_b", "K")] and uyari == ""
    assert Path(yol).read_bytes() == JPG and tmp_path in Path(yol).parents
    f.sil(yol)
    assert os.listdir(tmp_path) == []


@pytest.mark.parametrize("gelen,neden", [((404, b"yok"), "404"), ((200, b"<html>"), "resim değil"), ((200, b""), "resim değil")])
def test_alinamayan_fotograf_videoyu_dusurmez(bot, tmp_path, gelen, neden):
    bot["gelen"] = gelen
    yol, uyari = f.foto_al({"dosya": "AgAC1"})
    assert yol == "" and uyari.startswith("UYARI: kahramanın fotoğrafı bottan alınamadı") and neden in uyari and os.listdir(tmp_path) == []


@pytest.mark.parametrize("foto", [None, {}, {"dosya": ""}, "x"])
def test_fotografsiz_iste_bot_aranmaz(bot, foto):
    assert f.foto_al(foto) == ("", "") and not bot["istekler"]
    f.sil("")


def test_ana_gorsel_fotografa_bakar_dizide_ilk_bolumun_gorseli_onceliklidir(tmp_path):
    komutlar, foto, dizi = [], tmp_path / "foto.jpg", tmp_path / "ana.png"
    foto.write_bytes(JPG)

    def calistir(cmd, zaman, ortam):
        if cmd[0] != "bash":
            komutlar.append(cmd)
            Path(cmd[cmd.index("--sonuc") + 1]).write_text(json.dumps({"kareler": ["a"], "benzerlik": [0.8]}))
        return 0, "ok"

    def ciz(prompt, referans="", fotograf=""):
        assert u.sahne_kareleri(prompt, True, 7, str(tmp_path), calistir, [], referans, fotograf)
        return {b: komutlar[-1][komutlar[-1].index(b) + 1] for b in ("--foto", "--referans") if b in komutlar[-1]}

    assert ciz("a") == {}
    assert ciz("b", str(dizi), str(foto)) == {"--foto": str(foto)}          # dizinin ilk bölümü: saklanan görsel daha yok
    dizi.write_bytes(b"ana")
    assert ciz("c", str(dizi), str(foto)) == {"--referans": str(dizi)}
    assert ciz("d", str(dizi)) == {"--referans": str(dizi)}


@pytest.mark.parametrize("foto", [True, False])
def test_fotograftan_once_portre_cizilir_ana_gorsel_ona_bakar(tmp_path, monkeypatch, foto):
    """Fotoğraftan doğrudan sahneye çizilince ayrıntılar kayboluyordu; dizinin saklanan görselinden ise portre çizilmez."""
    Image = pytest.importorskip("PIL.Image")
    yol, metinler, cizilen = tmp_path / "foto.jpg", [], []
    Image.new("RGB", (40, 30), "white").save(yol)
    monkeypatch.setattr(k, "promptlari_kodla", lambda p, c: metinler.extend(p) or list(range(len(p))))
    monkeypatch.setattr(k, "cizici_yukle", lambda c: None)
    monkeypatch.setattr(k, "olcer_yukle", lambda c: lambda ana, a: [0.7] * len(a))
    monkeypatch.setattr(k, "ciz", lambda pipe, kod, w, h, t, c, ref=None: cizilen.append((metinler[kod], ref[0].getpixel((0, 0))[0]))
                        or Image.new("RGB", (w, h), (len(cizilen), 0, 0)))
    k.kareleri_uret([f"A white cat with black ears. A snowy pier. {o}. Film still." for o in ("It runs", "It jumps")], 64, 64, 1, 1, str(tmp_path / "k"), "cpu", str(yol), foto=foto)
    if foto:
        portre, bakti = cizilen.pop(0)
        assert bakti == 255 and "A white cat with black ears, alone" in portre and portre.endswith("Film still.") and "pier" not in portre
        assert (tmp_path / "k" / "kahraman.png").exists()
    ana, *sahneler = cizilen
    assert ana[0].startswith(k.postlu(k.DIZI_KIMLIK, False)) and "pier" in ana[0] and ana[1] == (1 if foto else 255)
    assert [r for _, r in sahneler] == [2 if foto else 1] * 2 and not any(m.startswith("New episode") for m, _ in sahneler)
