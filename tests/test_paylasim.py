"""Biten videonun paylaşım kopyası (paylasim_gonder.py): biçim, sıra, yeniden deneme."""
import base64
import hashlib
import json
import os
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "video"))

import paylasim_gonder as p  # noqa: E402

METIN = {"baslik": "Başlık", "aciklama": "Açıklama", "etiketler": ["deniz"], "ilk_yorum": "Yorum", "gercekci": True, "prompt": "uzun"}


def _video(yol, boyut="540x960", ek=()):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", f"testsrc2=s={boyut}:r=30:d=1", "-f", "lavfi", "-i", "sine=d=1",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k", *ek, str(yol)], check=True)
    return str(yol)


@pytest.fixture
def ag(tmp_path, monkeypatch):
    monkeypatch.setattr(p, "SIRA", str(tmp_path / "sira"))
    monkeypatch.setattr(p, "PARCA", 40_000)
    giden = []
    monkeypatch.setattr(p, "_istek", lambda yol, metod, veri: giden.append((yol, metod, veri)))
    return giden


def _akislar(yol):
    return json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,bit_rate", "-of", "json", yol]))["streams"]


def test_video_parcalar_halinde_bilgisiyle_gider(tmp_path, ag):
    video = _video(tmp_path / "otonom_is1_1080p60.mp4")
    (tmp_path / "otonom_is1_1080p60.mp4.kapak.jpg").write_bytes(b"JPG")
    (tmp_path / "otonom_is1_1080p60.mp4.kapak.jpg.an").write_text("0.500")
    p.siraya_koy({"id": "is1"}, METIN, video, True, "abcdefghijk")
    assert p.bekleyenleri_gonder() == 1
    (ilk, *parcalar, son) = ag
    assert ilk[:2] == ("is1", "POST") and son[:2] == ("is1", "POST")
    bilgi = json.loads(son[2])
    dosya = b"".join(v for _, _, v in parcalar)
    assert [y for y, _, _ in parcalar] == [f"is1/{i}" for i in range(len(parcalar))]
    assert json.loads(ilk[2]) == {"boyut": len(dosya), "parca": len(parcalar)}
    assert bilgi["tamam"] and bilgi["sha256"] == hashlib.sha256(dosya).hexdigest() and bilgi["parca_boyu"] == 40_000
    assert (bilgi["en"], bilgi["boy"], bilgi["dikey"], bilgi["youtube"]) == (540, 960, True, "abcdefghijk")
    assert base64.b64decode(bilgi["kapak"]) == b"JPG" and bilgi["kapak_an"] == 0.5
    assert "prompt" not in bilgi and not {"bekle", "kapak_anlar"} & set(bilgi) and bilgi["etiketler"] == ["deniz"]
    (tmp_path / "gelen.mp4").write_bytes(dosya)
    assert [a["codec_name"] for a in _akislar(str(tmp_path / "gelen.mp4"))] == ["h264", "aac"]
    assert dosya.index(b"moov") < dosya.index(b"mdat"), "platform dosyayı inerken okuyabilsin"
    assert not os.listdir(p.SIRA) and os.path.isfile(video)


def test_gunu_bekleyen_video_ve_kapak_anlari_bota_soylenir(tmp_path, ag):
    video = _video(tmp_path / "v.mp4")
    (tmp_path / "v.mp4.kapak.jpg").write_bytes(b"JPG")
    for ad, an in (("kapak", "1.500"), ("kapak2", "7.250"), ("kapak3", "0.000")):
        (tmp_path / f"v.mp4.{ad}.jpg.an").write_text(an)
    for i, (job, youtube, bekler) in enumerate((({"yayin_ani": 1}, "VID", True), ({"yeniden": {"sahne": 2}}, "VID", True), ({"yeniden": {"diller": ["en"]}}, "VID", False),
                                                ({"yayin_ani": 1}, "", False), ({}, "VID", False))):        # YouTube'un almadığı video YouTube'u beklemez
        ag.clear()
        p.siraya_koy({"id": f"is{i}", **job}, METIN, video, True, youtube)
        assert p.bekleyenleri_gonder() == 1
        bilgi = json.loads(ag[-1][2])
        assert bilgi.get("bekle", False) is bekler, job
        assert (bilgi["kapak_an"], bilgi["kapak_anlar"]) == (1.5, [1.5, 7.25, 0.0])


def test_uygun_goruntu_yeniden_kodlanmaz_4k_kuculur(tmp_path):
    olcu = {"kodek": "h264", "en": 1080, "boy": 1920, "sure": 24}
    assert "copy" in p.kopya_komutu("a", "b", olcu, 17_000_000)
    assert "libx264" in p.kopya_komutu("a", "b", {**olcu, "en": 2160, "boy": 3840}, 60_000_000)
    assert "libx264" in p.kopya_komutu("a", "b", {**olcu, "kodek": "hevc"}, 17_000_000)
    assert "libx264" in p.kopya_komutu("a", "b", {**olcu, "sure": 5}, 60_000_000), "saniyede 25 Mbit'ten fazlasını Instagram almaz"
    kaynak = _video(tmp_path / "4k.mp4", "2160x3840")
    cikti = str(tmp_path / "k.mp4")
    subprocess.run(p.kopya_komutu(kaynak, cikti, p._olc(kaynak), os.path.getsize(kaynak)), check=True)
    assert (p._olc(cikti)["en"], p._olc(cikti)["boy"]) == (1080, 1920)


def test_gonderilemeyen_kopya_sonra_denenir_bes_kezde_birakilir(tmp_path, ag, monkeypatch, capsys):
    video = _video(tmp_path / "v.mp4")
    monkeypatch.setenv("RUNPOD_API_KEY", "gizli-anahtar")
    monkeypatch.setattr(p, "_istek", lambda *a: (_ for _ in ()).throw(OSError("ağ yok")))
    p.siraya_koy({"id": "is1"}, METIN, video, True)
    for _ in range(p.EN_COK_DENEME):
        assert p.bekleyenleri_gonder() == 0 and os.listdir(p.SIRA) == ["is1.json"]
    p.bekleyenleri_gonder()
    assert os.listdir(p.SIRA) == [] and os.path.isfile(video)
    assert "gizli-anahtar" not in capsys.readouterr().out


def test_yuklemesi_tekrarlanan_is_ilk_kimligiyle_gider(tmp_path, ag):
    p.siraya_koy({"id": "is1y", "asil_id": "is1"}, METIN, str(tmp_path / "v.mp4"), True)
    assert os.listdir(p.SIRA) == ["is1.json"]
    assert p.bekleyenleri_gonder() == 0 and os.listdir(p.SIRA) == [], "dosyası silinmiş kayıt sırada kalmaz"


def test_siraya_konamayan_kopya_uretimi_dusurmez(monkeypatch):
    monkeypatch.setattr(p, "SIRA", "/proc/olmaz")
    p.siraya_koy({"id": "is1"}, METIN, "/yok.mp4", True)
    p.siraya_koy({}, {}, "/yok.mp4", True)


def test_yukleme_surerken_siraya_giren_surum_de_gider_ingilizcesi_kucultulur(tmp_path, ag, monkeypatch):
    video, giden, gonder, tavan = _video(tmp_path / "v.mp4"), [], p.gonder, []

    def yolla(kayit):
        giden.append(kayit["bilgi"]["is"])
        if len(giden) == 1:
            p.siraya_koy({"id": "is1"}, METIN, video, True, "VID", "en")
            assert p.bekleyenleri_gonder() == 0             # ikinci iş parçacığı beklemeden döner
        gonder(kayit)
    monkeypatch.setattr(p, "gonder", yolla)
    komut = p.kopya_komutu
    monkeypatch.setattr(p, "kopya_komutu", lambda *a: tavan.append(a[4]) or komut(*a))
    p.siraya_koy({"id": "is1"}, METIN, video, True, "VID")
    assert p.bekleyenleri_gonder() == 2 and giden == ["is1", "is1-en"] and tavan == [p.EN_BUYUK, p.EN_BUYUK_SURUM]
    ilk = [json.loads(v) for y, m, v in ag if m == "POST" and b"tamam" not in v]
    assert [x.get("asil") for x in ilk] == [None, "is1"]
    assert "libx264" in p.kopya_komutu("a", "b", {"kodek": "h264", "en": 1080, "boy": 1920, "sure": 30}, p.EN_BUYUK_SURUM + 1, p.EN_BUYUK_SURUM)
