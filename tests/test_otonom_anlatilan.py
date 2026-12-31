"""Anlatıcının söz ettiği ses: kaynağı sözde ve filmde belliyse cümlenin ardından duyulur, değilse sessiz."""
import json
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "video"), str(KOK / "video/runpod")]

import muzik_kutuphanesi as mk  # noqa: E402
import otonom_anlatilan as an  # noqa: E402
import otonom_audio as oa  # noqa: E402

SR = 48000
FILM = "A grey cat, a large dog and a sparrow near an old church bell tower, an iron gate, a metal bowl."


@pytest.mark.parametrize("satirlar,film,beklenen", [
    # Yazılmış dört film: sır bir sesti ve videoda duyulmuyordu
    (["Terk edilmiş hastanede, bekçi her gece aynı sesi takip ediyordu!", "Peki, bu korkunç metalik sesler neden hiç kesilmiyordu?",
      "Karanlıkta yankılanan o ses, sadece aç bir kedinin çığlığıydı!"], "a small ginger tabby cat drags the empty metal bowl", ["metal", "metal", "kedi"]),
    (["Arıcı kovanı neden bir bebek gibi kucağında taşıyor?", "Kovanın içindeki o ses, her an her şeyi bozabilir!",
      "Kovanın içinde arılar değil, mahzun bir kuş yavrusu varmış."], "a tiny grey bird chick nestled among the bees", [None, "yavru_kus", None]),
    (["Herkes evi terk ederken, Kenan baltasıyla çatıyı delmeye başladı!", "Evin içinde bir canlının çığlığı yankılanırken, Kenan durmadı mı?",
      "O delikten yükselen tek şey, mahsur kalan küçük bir köpekti!"], "he pulls the small puppy toward him", [None, "yavru_kopek", None]),
    (["Halat kopmuştu ama o, brandanın altından gelen ince sesi çoktan duymuştu.", "Aslında kurtardığı sandal değil, içinde unutulmuş bir yavru köpekti."],
     "hugging the brown puppy", ["yavru_kopek", None]),
    (["Kilisenin çanı üç kez çaldı.", "Köpeğin havlaması bütün köyü uyandırdı."], FILM, ["can", "kopek"]),
    (["O sessizliği bozan bir kedinin miyavlamasıydı."], FILM, ["kedi"]),
    (["Uzaktan bir köpek sesi geldi."], FILM, ["kopek"]),
    (["Aynı sesi her gece duyuyordu.", "Peki kimdi?", "Meğer kapıda üşüyen bir kedi varmış."], FILM, ["kedi", None, None]),
    (["Bu ses de neydi?", "Köpek havladı ve kaçtı."], FILM, [None, "kopek"]),         # köpek sesi duyup havladı: sır köpek değil
])
def test_soz_edilen_ses_duyulur(satirlar, film, beklenen):
    assert an.turler(satirlar, film) == beklenen


@pytest.mark.parametrize("satirlar", [
    ["Kedi gibi sessizce yürüdü.", "Bir ses duydu.", "Kapıyı açtı."],
    ["Köpek hiç havlamadı.", "Herkes durdu."],
    ["Köpek bir ses duydu ve koştu.", "Arkasında eski bir ev vardı."],
    ["Kedi garip sesin geldiği yere koştu."],
    ["Garip bir ses duydu.", "Köpeği onu kurtardı."],
    ["Köpeğiyle yürüyordu, garip bir ses duydu.", "Bu, yaralı bir köpekti."],
    ["Rüzgârın sesi çok güçlüydü.", "Orada bir kedi vardı."],
    ["Çocuğun çığlığı duyuldu.", "Orada bir kedi vardı."],
    ["Çantasını aldı ve sesi takip etti.", "Köy uyandı."],
    ["Köpek balığının sesi duyuldu."],
    ["Usta çanı onarmaya çalışıyordu."],
    ["Hırsız kilisenin çanını gece çaldı."],
    ["Demir kapı büyük bir gürültüyle kapandı."],
    ["Kediler cıvıl cıvıl sokakta oynuyordu."],
    ["Kedi miyavladı ama kimse duymadı."],
    ["Yüksek sesle güldü, kedi kaçtı."],
    ["Kedinin sesi kesildi."],
    ["Aynı sesi her gece duyuyordu.", "Kedinin adı Pamuk'tu.", "Sonunda kapıyı açtı."],
    ["Adam bir ses duydu.", "Tavan arasında kediler değil, gizli bir oda vardı."],
    ["Şahin, o sesin peşinden koştu.", "Karşısında ne bir kedi vardı ne de köpek."],
])
def test_emin_olunmayan_ses_calinmaz(satirlar):
    assert not any(an.turler(satirlar, FILM))


def test_filmde_olmayan_kaynak_calinmaz():
    assert an.turler(["Bir kedinin çığlığı duyuldu."], "An old man walks through a dark forest.") == [None]
    assert an.turler(["Kilisenin çanı çaldı."], "The boy runs, the small brass bell swinging in his hand.") == [None]      # el çanı kule çanı değildir


def seslendirme(klasor, satirlar, sureler, **ek):
    out = []
    for i, d in enumerate(sureler):
        yol = str(klasor / f"tts_voxcpm2_{i:02d}.wav")
        with wave.open(yol, "wb") as f:
            f.setparams((1, 2, SR, 0, "NONE", ""))
            f.writeframes((np.sin(np.arange(int(d * SR)) * 0.03) * 6000).astype("<i2").tobytes())
        out.append((i, yol, d))
    (klasor / "tts_voxcpm2.json").write_text(json.dumps({"satirlar": [{"metin": s, "out": y} for s, (_, y, _) in zip(satirlar, out)], **ek}), encoding="utf-8")
    (klasor / "tts_voxcpm2_sonuc.json").write_text(json.dumps({"sureler": sureler}), encoding="utf-8")
    return out


SOZLER = ["Bekçi her gece aynı sesi duyuyordu!", "O ses, sadece aç bir kedinin çığlığıydı!"]
SAHNELER = [FILM, FILM + " He stops."]


def test_mikste_sozun_ardinda(tmp_path):
    satirlar = seslendirme(tmp_path, SOZLER, [3.0, 3.0])
    yer = oa.Yerlesim([0.6, 4.92], 1.0, 1.0, 0.0, 10.0)
    a, b = str(tmp_path / "a.wav"), str(tmp_path / "b.wav")
    film = ["The old guard walks. A grey cat sits in the dark corridor.", "The old guard kneels."]
    assert "anlatılan ses: 1. sözün ardında kedi; 2. sözün ardında kedi" in oa.miks_yaz(satirlar, yer, "korku", [5.0], a, 1, film, muzik_duzeyi="yok")
    assert "anlatılan" not in oa.miks_yaz(satirlar, yer, "korku", [5.0], b, 1, ["The old guard walks.", "The old guard kneels."], muzik_duzeyi="yok")
    x, y = mk.oku(a), mk.oku(b)
    guc = lambda z, bas, son: float(np.sqrt((z[int(bas * SR):int(son * SR)] ** 2).mean()))      # noqa: E731
    assert guc(x, 3.66, 4.2) > 0.02 and guc(x, 7.98, 8.5) > 0.02                               # sözlerin hemen ardında
    assert guc(y, 3.7, 4.2) < 1e-3 and guc(y, 8.0, 8.5) < 1e-3
    # Sözün kendisine dokunulmaz (yalnız genel düzey değişebilir)
    p, q = x[SR:3 * SR], y[SR:3 * SR]
    assert np.abs(p - (p @ q) / (q @ q) * q).max() < 0.01


def test_bosluk_yoksa_sozun_ustune_binmez(tmp_path):
    satirlar = seslendirme(tmp_path, SOZLER, [4.1, 3.0])
    olaylar, not_ = an.plan(satirlar, [0.6, 4.95], 1.0, 10.0, SAHNELER)
    assert [round(t, 2) for t, _ in olaylar] == [8.01] and "1. sözün ardında kedi yok (boşluk 0.25 sn)" in not_
    assert len(an.plan(satirlar, [0.6, 4.95], 1.12, 10.0, SAHNELER)[0]) == 2                      # hızlandırılan okuma daha erken biter


def test_basa_konan_sozun_ardinda_calmaz(tmp_path):
    satirlar = seslendirme(tmp_path, [*SOZLER, "Bir kedinin çığlığı neden kesilmiyordu?"], [3.0, 3.0, 2.0])
    assert an.plan(satirlar[2:], [6.0], 1.0, 10.0, SAHNELER) == ([], "")


def test_baska_dil_ve_bozuk_kayit(tmp_path):
    satirlar = seslendirme(tmp_path, SOZLER, [3.0, 3.0], dil="en")
    assert an.plan(satirlar, [0.6, 4.9], 1.0, 10.0, SAHNELER) == ([], "")
    yer = oa.Yerlesim([0.6, 4.92], 1.0, 1.0, 0.0, 10.0)
    (tmp_path / "tts_voxcpm2.json").write_text("bozuk", encoding="utf-8")
    assert "anlatılan ses atlandı" in oa.miks_yaz(satirlar, yer, "korku", [5.0], str(tmp_path / "a.wav"), 1, [FILM] * 2)
    assert subprocess.run(["ffprobe", "-v", "error", str(tmp_path / "a.wav")]).returncode == 0
