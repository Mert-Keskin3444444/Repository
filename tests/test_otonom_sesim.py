"""Klonlanan ses: kayıt bottan geçici klasöre iner; alınamazsa video hazır anlatıcıyla sürer."""
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video"))
import otonom_audio as oa  # noqa: E402
import otonom_sesim as s  # noqa: E402


@pytest.fixture
def bot(monkeypatch, tmp_path):
    """gelen: (durum, gövde); boy: söylenen uzunluk; istekler: (yol, anahtar)."""
    durum = {"gelen": (404, b""), "boy": None, "istekler": [], "giden": [], "yanit": []}

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            durum["istekler"].append((self.path, self.headers["x-mert-key"]))
            self.send_response(durum["gelen"][0])
            self.send_header("Content-Length", str(durum["boy"] or len(durum["gelen"][1])))
            self.end_headers()
            self.wfile.write(durum["gelen"][1])

        def do_POST(self):
            veri = self.rfile.read(int(self.headers["Content-Length"]))
            durum["giden"].append((self.path, self.headers["Content-Type"], veri))
            self.send_response(durum["yanit"].pop(0) if durum["yanit"] else 204)
            self.end_headers()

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


def test_yuklenen_muzik_ayni_yoldan_gelir(bot, tmp_path):
    """Seçilmemişse ya da video müziksizse bota gidilmez; gelmezse nedeni video notuna yazılacak biçimde döner."""
    for job in ({}, {"muzik_kayit": None}, {"muzik_kayit": {"ad": "x"}}, {"muzik_kayit": {"id": "m1"}, "muzik": "yok"}):
        assert s.muzik_al(job) == ("", "") and not bot["istekler"]
    bot["gelen"] = (200, b"ID3" * 9000)
    yol, uyari = s.muzik_al({"muzik_kayit": {"id": "m 1", "ad": "Şarkım"}, "muzik": "kisik"})
    assert bot["istekler"] == [("/kuyruk_api/muzik?id=m%201", "K")] and uyari == "" and Path(yol).read_bytes() == b"ID3" * 9000
    s.klasoru_sil(yol)
    bot["gelen"] = (404, b"")
    yol, uyari = s.muzik_al({"muzik_kayit": {"id": "m1"}})
    assert yol == "" and uyari.startswith("UYARI: yüklediğin müzik bottan alınamadı, hazır müzik çaldı (") and "404" in uyari
    assert os.listdir(tmp_path) == []


ISTEK = {"ses": "m3k", "soz": "Merhaba, bu ses benim ve videolarda kullanılmasına izin veriyorum.", "an": 5}


@pytest.fixture
def pod(bot, monkeypatch, tmp_path):
    """Botta duran kayıt gerçek bir ses; ses modelinin yerine her satıra bir ton yazan adım. isler: modele giden işler."""
    kayit = tmp_path / "k.ogg"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=200:d=5", "-ar", "48000", str(kayit)], check=True)
    bot.update(gelen=(200, kayit.read_bytes()), isler=[], rc=0)
    kayit.unlink()
    monkeypatch.setattr(s, "_denenen", set())
    monkeypatch.setattr(s.time, "sleep", lambda sn: None)
    for ad in ("VOXCPM_PY", "CHATTERBOX_PY"):
        monkeypatch.setattr(oa, ad, sys.executable)

    def adim(cmd, sure, ortam=None):
        is_ = json.loads(Path(cmd[cmd.index("--is") + 1]).read_text(encoding="utf-8"))
        bot["isler"].append(is_)
        if bot["rc"]:
            return bot["rc"], "model yüklenemedi"
        for x in is_["satirlar"]:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=300:d=2", "-ar", "48000", x["out"]], check=True)
        Path(cmd[cmd.index("--sonuc") + 1]).write_text(json.dumps({"sureler": [2.0] * len(is_["satirlar"]), "uyarilar": []}))
        return 0, "ok"

    bot["adim"] = adim
    return bot


def test_klon_ornegi_o_sesle_okunur_ve_bota_gider(pod, tmp_path):
    assert s.bekleyen_ornekler([ISTEK]) == [ISTEK] and s.bekleyen_ornekler(None) == []
    pod["yanit"] = [502]                                                # Telegram ilk seferinde almadı
    s.ornek_yap(ISTEK, pod["adim"])
    [is_] = pod["isler"]
    assert is_["kayit_sozu"] == ISTEK["soz"] and [x["metin"] for x in is_["satirlar"]] == s.ORNEK
    assert [(yol, tur) for yol, tur, _ in pod["giden"]] == [("/kuyruk_api/sesim?ses=m3k", "audio/ogg")] * 2
    (tmp_path / "gelen.ogg").write_bytes(pod["giden"][-1][2])
    bilgi = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,channels:format=duration", "-of", "json", str(tmp_path / "gelen.ogg")])
    bilgi = json.loads(bilgi)
    assert bilgi["streams"] == [{"codec_name": "opus", "channels": 1}]     # Telegram yalnız opus'u sesli mesaj sayar
    assert float(bilgi["format"]["duration"]) == pytest.approx(4 * (2 + s.ARA_SN), abs=0.2)
    assert s.bekleyen_ornekler([ISTEK]) == [] and s.bekleyen_ornekler([{**ISTEK, "an": 6}])      # yeniden istenirse yeniden okunur
    assert os.listdir(tmp_path) == ["gelen.ogg"]


@pytest.mark.parametrize("bozuk,neden", [({"rc": 1}, "model yüklenemedi"), ({"gelen": (404, b"")}, "404"), ({"gelen": (200, b"ses degil")}, "uyuşmuyor")])
def test_ornek_okunamazsa_neden_gider_hazir_anlatici_klon_diye_dinletilmez(pod, tmp_path, bozuk, neden):
    pod.update(bozuk)
    s.ornek_yap(ISTEK, pod["adim"])
    [(yol, tur, veri)] = pod["giden"]
    assert tur == "application/json" and neden in json.loads(veri)["hata"], veri
    assert os.listdir(tmp_path) == []


def test_bota_ulasilamazsa_uc_kez_denenir_ve_birakilir(pod):
    pod["yanit"] = [502] * 9
    s.ornek_yap(ISTEK, pod["adim"])
    assert len(pod["giden"]) == 3 and s.bekleyen_ornekler([ISTEK]) == []
