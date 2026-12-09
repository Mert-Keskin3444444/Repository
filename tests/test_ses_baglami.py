"""Ses bağlamı: istenmeyen ses eklenmez (Kalite Anayasası md. 1); kapalı mekâna dış ortam sesi sızmaz (ab17)."""
import importlib.util
import shutil
from pathlib import Path

import pytest

from mert_engine.prompt.parser import _sfx_bul, mekan_bul, parse

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"


@pytest.mark.parametrize("metin", [
    "Shot during magic hour, warm light.",
    "Dramatic lighting with deep shadows.",
    "Dramatik ışık, sert gölgeler.",
    "The subject sits in negative space on the left.",
    "He gives an ok sign to the cam.",
    "Sad expression on her face.",
    "Tension in his shoulders.",
])
def test_sinema_terimi_ses_sanilmaz(metin):
    assert _sfx_bul(metin) == []


@pytest.mark.parametrize("metin,beklenen", [
    ("Okçu ok attı, cam kırıldı.", {"arrow_whoosh", "glass_break"}),
    ("Hüzünlü bir müzik çalıyor.", {"music_sad"}),
    ("Dramatic music swells.", {"music_dramatic"}),
    ("Kahramanlar uzayda süzülüyor.", {"space_ambience"}),
])
def test_gercek_ses_istegi_korunur(metin, beklenen):
    assert set(_sfx_bul(metin)) == beklenen


@pytest.mark.parametrize("metin,mekan", [
    ("stüdyoda dans eden kadın", "ic"),
    ("Vertical video, the woman dancing in the studio. Fixed camera at chest height, shallow depth of field.", "ic"),
    ("odasında kitap okuyan çocuk", "ic"),
    ("odaklı bir çekim, sahilde yürüyen adam", "dis"),
    ("dağınık bir masa, ofiste", "ic"),
    ("gölgeli bir köşede oturan kadın, salonda", "ic"),
    ("karlı dağda koşan tilki", "dis"),
    ("a man in a park at sunset", "dis"),
    ("yakın çekim bir yüz", None),
])
def test_mekan_bul(metin, mekan):
    assert mekan_bul(metin) == mekan


def test_olaylar_mekani_tasir():
    p = parse("Stüdyoda piyano çalan adam, yağmur sesi pencereden duyuluyor.")
    assert p.sfx_events and all(e.get("mekan") == "ic" for e in p.sfx_events)


@pytest.fixture(scope="module")
def sm():
    spec = importlib.util.spec_from_file_location("sfx_miks", RUNPOD / "sfx_miks.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_ic_mekanda_dis_ortam_negatife_girer(sm):
    ic = [{"sfx": "footsteps", "mod": "ortam", "mekan": "ic"}]
    neg = sm.mmaudio_negatifi(ic)
    for w in ("birds", "wind", "grass rustling", "outdoor ambience"):
        assert w in neg
    tarif = sm.mmaudio_tarifi(ic)
    assert "natural ambience" not in tarif and "indoor" in tarif


def test_ic_mekanda_acikca_istenen_ses_yasaklanmaz(sm):
    neg = sm.mmaudio_negatifi([{"sfx": "rain", "mod": "ortam", "mekan": "ic"}])
    assert "rain" not in neg.split(", ") and "birds" in neg


def test_dis_mekanda_ek_yasak_yok(sm):
    dis = [{"sfx": "wind", "mod": "ortam", "mekan": "dis"}]
    assert sm.mmaudio_negatifi(dis) == sm.MMAUDIO_NEGATIF
    assert "natural ambience" not in sm.mmaudio_tarifi(dis)


def test_sahne_kilidi_kar_ve_deniz(sm):
    kar = sm.mmaudio_negatifi([{"sfx": "snow_wind", "mod": "ortam"}])
    for w in ("fire crackling", "metallic clanking", "jingling bells"):
        assert w in kar
    deniz = sm.mmaudio_negatifi([{"sfx": "ocean_waves", "mod": "ortam"}])
    for w in ("forest birds", "insects", "crickets"):
        assert w in deniz
    # deniz + orman birlikte istenmişse birbirini yasaklamaz
    ikisi = sm.mmaudio_negatifi([{"sfx": "ocean_waves", "mod": "ortam"}, {"sfx": "forest_ambience", "mod": "ortam"}])
    assert "ocean waves" not in ikisi.split(", ")


def test_prompt_ses_yasagi_negatife_girer(sm):
    neg = sm.mmaudio_negatifi([{"sfx": "wind", "mod": "ortam", "yasak": ["music", "dog barking"]}])
    assert "dog barking" in neg


def test_mmaudio_dusunce_kirmizi_uyari(sm, tmp_path, capsys):
    import subprocess as sp
    if not shutil.which("ffmpeg"):
        pytest.skip("ffmpeg yok")
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    sp.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=64x64:d=2:r=16",
            "-f", "lavfi", "-i", "sine=f=300:d=2", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
            "-c:a", "aac", str(v)], check=True)

    class Sahte:
        def uret(self, metin, saniye, tohum, bant=None):
            import numpy as np
            return np.random.default_rng(0).normal(0, 0.1, int(48000 * min(saniye, 10))).astype("float32")
    sm.karistir(str(v), [{"sfx": "wind", "mod": "ortam"}], str(out), Sahte(), mmaudio=lambda *a: None)
    cikti = capsys.readouterr().out
    assert "UYARI" in cikti and "SFX_UYARI=MMAudio çalışmadı" in cikti


def test_sunucu_mekan_ve_yasak_alanlarini_korur(monkeypatch):
    pytest.importorskip("fastapi")
    pytest.importorskip("torch")
    import importlib
    import sys
    root = Path(__file__).resolve().parents[1]
    monkeypatch.syspath_prepend(str(RUNPOD))
    monkeypatch.syspath_prepend(str(root))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui"):
        sys.modules.pop(m, None)
    srv = importlib.import_module("server_main")
    req = srv.GenerateRequest(prompt="x", resolution="480p", duration=10, sfx_events=[{"sfx": "wind", "mekan": "ic", "yasak": ["birds", 3]},
                                                      {"sfx": "rain", "mekan": "uydurma"}])
    srv._sahne_ve_sfx_dogrula(req)
    assert req.sfx_events[0]["mekan"] == "ic" and req.sfx_events[0]["yasak"] == ["birds"]
    assert req.sfx_events[1]["mekan"] is None and req.sfx_events[1]["yasak"] == []


@pytest.mark.parametrize("metin,istenen,yasak", [
    # olumsuzluk yan cümleyle sınırlı: istenen ses düşmez, yasaklanmaz
    ("karlı ormanda yürüyen tilki, rüzgar uğulduyor, kuş sesi olmasın", {"wind"}, {"birds chirping"}),
    ("rüzgar esiyor, kuş sesi olmasın", {"wind"}, {"birds chirping"}),
    ("fox walking in a snowy forest, wind howling, no birds", {"wind"}, {"birds chirping"}),
    ("yağmur yağıyor ama gök gürültüsü olmasın", {"rain"}, {"thunder"}),
    ("Rain falling, not too loud", {"rain"}, set()),
    # liste öğeleri olumsuzluğu yüklemden alır (TR sonda, EN başta)
    ("kuş, rüzgar ve yağmur sesi olmasın", set(), {"birds chirping", "wind", "rain"}),
    ("no birds, wind or rain", set(), {"birds chirping", "wind", "rain"}),
])
def test_olumsuzluk_kapsami_yan_cumle(metin, istenen, yasak):
    pp = parse(metin)
    bulunan = {e["sfx"] for e in pp.sfx_events}
    assert istenen <= bulunan, bulunan
    assert not (bulunan & {y.replace(" ", "_") for y in yasak}), bulunan
    assert yasak <= set(pp.ses_yasak), pp.ses_yasak
    assert not ({i.replace("_", " ") for i in istenen} & set(pp.ses_yasak)), pp.ses_yasak


@pytest.mark.parametrize("metin,var,yok", [
    ("fox walking in a snowy forest, wind howling", "wind", "wolf_howl"),
    ("howling wind over the hills", "wind", "wolf_howl"),
    ("a wolf howls at the moon", "wolf_howl", None),
])
def test_ruzgar_ulumasi_kurt_degil(metin, var, yok):
    bulunan = {e["sfx"] for e in parse(metin).sfx_events}
    assert var in bulunan and (yok is None or yok not in bulunan), bulunan
