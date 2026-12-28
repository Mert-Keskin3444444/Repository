"""Biten videodan inceleme kareleri (otonom_inceleme.py): doğru sahnelerin kareleri gider, hata üretime sızmaz."""
import base64
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video"))

import otonom_inceleme as i  # noqa: E402

METIN = {"baslik": "B", "prompt": "a ||| b ||| c", "seslendirme": "bir ||| iki ||| üç"}
NOTLAR = ["denetçinin geçiremediği: 2. sahne kisi", "UYARI: x", "1080x1920 60 fps", "parça 1/3 üretim sırasında yeniden çizildi (x), düzeldi"]


def test_uzun_videoda_ilk_ve_son_sahne_dahil_alti_sahne():
    assert i.secilen_sahneler(3) == [0, 1, 2] and i.secilen_sahneler(6) == list(range(6))
    s = i.secilen_sahneler(12)
    assert len(set(s)) == 6 and (s[0], s[-1]) == (0, 11)


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
@pytest.mark.parametrize("dikey", [True, False])
def test_her_satir_bir_sahnenin_basi_ortasi_sonu(tmp_path, dikey):
    Image = pytest.importorskip("PIL.Image")
    video, boy = str(tmp_path / "v.mp4"), "180x320" if dikey else "320x180"
    renkler = ["red", "lime", "blue"]
    subprocess.run(["ffmpeg", "-y", "-v", "error", *[x for r in renkler for x in ("-f", "lavfi", "-i", f"color={r}:s={boy}:d=2:r=24")],
                    "-filter_complex", "[0][1][2]concat=n=3[v]", "-map", "[v]", "-pix_fmt", "yuv420p", video], check=True)
    v = i.hazirla({"id": 7, "dersler": ["yazi.0"]}, METIN, video, dikey, "VID", NOTLAR)
    assert (v["is"], v["videoId"], v["toplam"], v["dersler"]) == ("7", "VID", 3, ["yazi.0"])
    assert v["sahneler"] == [{"no": 1, "soz": "bir"}, {"no": 2, "soz": "iki"}, {"no": 3, "soz": "üç"}] and len(v["notlar"]) == 3
    w, h = i.HUCRE[dikey]
    ilk, iki = (Image.open(io.BytesIO(base64.b64decode(r))).convert("RGB") for r in v["resimler"])
    assert ilk.size == (3 * w, 2 * h) and iki.size == (3 * w, h)
    for resim, satir, kanal in ((ilk, 0, 0), (ilk, 1, 1), (iki, 0, 2)):
        for sutun in range(3):
            p = resim.getpixel((sutun * w + w // 2, satir * h + h // 2))
            assert p[kanal] == max(p) > 200 and sorted(p)[1] < 60


def test_istek_bir_kez_gider_hata_sizmaz_tekrar_yuklenen_ve_film_incelenmez(monkeypatch, capsys):
    giden = []
    monkeypatch.setenv("RUNPOD_API_KEY", "K")
    monkeypatch.setattr(i, "hazirla", lambda job, *_: {"is": job["id"]})
    monkeypatch.setattr(i.urllib.request, "urlopen", lambda istek, timeout: giden.append((istek, timeout)) or io.BytesIO(b"{}"))
    i.gonder({"id": "a"}, METIN, "v.mp4", True, "", []).join()
    assert json.loads(giden[0][0].data) == {"inceleme": {"is": "a"}} and giden[0][0].full_url.endswith("/kuyruk_api/done") and giden[0][1] >= 60
    assert i.gonder({"id": "a", "hazir_video": "x"}, METIN, "v.mp4", True, "", []) is None
    assert i.gonder({"id": "a", "bolumler": ["x"]}, METIN, "v.mp4", True, "", []) is None

    def kopuk(*a, **k):
        giden.append(None)
        raise OSError("ağ yok")
    monkeypatch.setattr(i.urllib.request, "urlopen", kopuk)
    i.gonder({"id": "b"}, METIN, "v.mp4", True, "", []).join()
    assert len(giden) == 2 and "ağ yok" in capsys.readouterr().out
