"""Klonlanan ses: kayıt bottan geçici klasöre iner; alınamazsa video hazır anlatıcıyla sürer."""
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video"))
import otonom_sesim as s  # noqa: E402


@pytest.fixture
def bot(monkeypatch, tmp_path):
    """gelen: (durum, gövde); boy: söylenen uzunluk; istekler: (yol, anahtar)."""
    durum = {"gelen": (404, b""), "boy": None, "istekler": []}

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            durum["istekler"].append((self.path, self.headers["x-mert-key"]))
            self.send_response(durum["gelen"][0])
            self.send_header("Content-Length", str(durum["boy"] or len(durum["gelen"][1])))
            self.end_headers()
            self.wfile.write(durum["gelen"][1])

        def log_message(self, *a):
            pass

    sunucu = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=sunucu.serve_forever, daemon=True).start()
    monkeypatch.setenv("MERT_WORKER_URL", f"http://127.0.0.1:{sunucu.server_port}/")
    monkeypatch.setenv("RUNPOD_API_KEY", "K")
    monkeypatch.setattr(s.tempfile, "tempdir", str(tmp_path))
    yield durum
    sunucu.shutdown()


def test_kayit_gecici_klasore_iner_ve_silinince_iz_kalmaz(bot, tmp_path):
    bot["gelen"] = (200, b"OggS" * 5000)
    (ses, soz), uyari = s.kayit_al({"soz": " Merhaba. "})
    assert bot["istekler"] == [("/kuyruk_api/sesim", "K")] and (soz, uyari) == ("Merhaba.", "")
    assert Path(ses).read_bytes() == b"OggS" * 5000 and tmp_path in Path(ses).parents
    s.sil((ses, soz))
    assert os.listdir(tmp_path) == []
    s.sil(s.kayit_al({"soz": "Merhaba.", "ses": "m3k&9"})[0])                # hangi ses olduğu bota söylenir
    assert bot["istekler"][-1][0] == "/kuyruk_api/sesim?ses=m3k%269"


def test_kayit_alinamazsa_neden_yazilir_ve_iz_kalmaz(bot, tmp_path, monkeypatch):
    kayit, uyari = s.kayit_al({"soz": "Merhaba."})
    assert kayit is None and uyari.startswith("UYARI: klonlanan sesin kaydı bottan alınamadı") and "404" in uyari
    bot.update(gelen=(200, b"OggS" * 500), boy=9000)                    # bağlantı yarıda koptu
    kayit, uyari = s.kayit_al({"soz": "Merhaba."})
    assert kayit is None and "IncompleteRead" in uyari
    monkeypatch.delenv("RUNPOD_API_KEY")
    assert s.kayit_al({"soz": "Merhaba."})[0] is None and os.listdir(tmp_path) == []


@pytest.mark.parametrize("kayit", [None, {}, {"soz": ""}, "x"])
def test_secilmediyse_bot_aranmaz(bot, kayit):
    assert s.kayit_al(kayit) == (None, "") and not bot["istekler"]
    s.sil(None)
