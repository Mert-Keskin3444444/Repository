"""Kandinsky kolu: varsayılan model, düşerse Wan sürer, parçalar Wan parçalarıyla aynı süre ve biçimde çıkar."""
import json
import shutil
import sys
import threading
import time
import types
import wave
from pathlib import Path

import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1] / "video"
sys.path[:0] = [str(KOK), str(KOK / "runpod")]
import otonom_kandinsky as k  # noqa: E402
import otonom_uretim as u  # noqa: E402

PROMPT = "A man in a red coat. He runs along the pier. Film look. ||| A man in a red coat. He opens the door. Film look."


@pytest.fixture
def kurulu(tmp_path, monkeypatch):
    ev, dizin = tmp_path / "ev", tmp_path / "app"
    agirlik = ev / "weights/models--kandinskylab--Kandinsky-6.0-Pro-distill-5s-INT8-ConvRot"
    for f in (dizin / ".hazir", dizin / ".venv/bin/python", agirlik / "snapshots/a/transformer/x.safetensors", agirlik / "blobs/b"):
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("x")
    monkeypatch.setattr(k, "EV", str(ev))
    monkeypatch.setattr(k, "DIZIN", str(dizin))
    return agirlik


def _kareler(tmp_path, n=2):
    yollar = []
    for i in range(n):
        yollar.append(str(tmp_path / f"kare{i}.png"))
        Path(yollar[-1]).write_bytes(bytes([i]))
    (tmp_path / "kareler.json").write_text(json.dumps({"kareler": yollar}))
    return yollar


def _hat(tmp_path, monkeypatch, model="kandinsky", rc=0, kare=True, parca=2, prompt=PROMPT):
    monkeypatch.setenv("MERT_VIDEO_MODEL", model)
    monkeypatch.setattr(u, "gpu_sayisi", lambda: 1)
    monkeypatch.setattr(u, "CIKTI", str(tmp_path))
    monkeypatch.setattr(u.time, "sleep", lambda _: None)
    monkeypatch.setattr(u, "renk_esitle", lambda *_: None)
    _kareler(tmp_path)
    monkeypatch.setattr(u, "sahne_kareleri", lambda *_: str(tmp_path / "kareler.json") if kare else None)
    cagri, notlar = [], []

    def calistir(cmd, zaman, ortam):
        cagri.append("kandinsky" if "--isler" in cmd else "wan")
        if "--isler" in cmd:
            assert ortam["HF_HUB_OFFLINE"] == "1"       # üretimde ağırlık inmez
            if rc == 0:
                for i in json.loads(Path(cmd[cmd.index("--isler") + 1]).read_text()):
                    Path(i["yol"]).write_bytes(b"v")
            return rc, "[otonom_kandinsky] ÖZET: üretim=5s"
        Path(cmd[cmd.index("--liste") + 1]).write_text(json.dumps(["wan"] * parca))
        return 0, "ÖZET: tamam"
    return u.goruntu_uret(prompt, parca, True, "is1", 7, "py", str(tmp_path), calistir, notlar), cagri, " ".join(notlar)


def test_wan_secilirse_wan(tmp_path, monkeypatch, kurulu):
    out, cagri, notlar = _hat(tmp_path, monkeypatch, "wan")
    assert out == ["wan"] * 2 and cagri == ["wan"] and "Kandinsky" not in notlar


@pytest.mark.parametrize("model", ["", "kandinsky"])
def test_varsayilan_kandinsky(tmp_path, monkeypatch, kurulu, model):
    out, cagri, notlar = _hat(tmp_path, monkeypatch, model)
    assert cagri == ["kandinsky"] and len(set(out)) == 2 and "Kandinsky (üretim=5s)" in notlar and "UYARI" not in notlar
    assert "görüntü adımı: kareler 0 sn, klipler 0 sn, renk 0 sn" in notlar          # programların kendi ölçtüğünün dışında kalan süre buradan bulunur


def test_klibe_kare_ortaminin_pythonu_bakar(monkeypatch, tmp_path):
    """Podun çıplak python3'ünde ne cv2 ne transformers vardı: 31 Aralık'a kadar hiçbir klibe bakılamadı, denetim her klibi sağlam saydı."""
    import otonom_yerel
    py = tmp_path / "bin" / "python"
    bakan = lambda: k._program("l", "s")[1]["MERT_ANA_PYTHON"]
    monkeypatch.setenv("MERT_GORSEL_ENV", str(tmp_path))
    assert bakan() == sys.executable                        # ortam kurulmamış
    py.parent.mkdir()
    py.touch()
    assert bakan() == str(py)
    monkeypatch.setattr(otonom_yerel, "python", lambda yol: "/root/yerel" + yol)        # ağ diskinden değil, podun diskindeki kopyadan açılır
    assert bakan() == f"/root/yerel{py}"


def _cosmoslu(tmp_path, monkeypatch, dusen=0, biten=0, parca=2, prompt=PROMPT, erken=False, hazir=True, **ek):
    """uret(), Cosmos hazırken. dusen: ilk kaç Cosmos koşusu düşer; biten: düşen koşunun bitirdiği parça."""
    monkeypatch.setitem(sys.modules, "cosmos", types.SimpleNamespace(hazir=lambda: hazir, SURUM="s1", ORTAM={"HF_HOME": "/x"}, __file__="/w/cosmos.py",
                                                                       kamera_basta=lambda m: "ÇEKİM. " + m))
    [monkeypatch.delenv(ad, raising=False) for ad in ("MERT_KANDINSKY_AYAR", "MERT_KANDINSKY_ALAN")]       # kalite_kiyas ortama yazıp bırakıyor
    monkeypatch.setattr(k.time, "sleep", lambda _: None)
    cagri, notlar = [], []

    def calistir(cmd, zaman, ortam):
        motor = "cosmos" if cmd[1] == "/w/cosmos.py" else "kandinsky"
        if "--basla" in cmd:
            while not Path(cmd[cmd.index("--basla") + 1]).exists():
                threading.Event().wait(.01)
        isler = json.loads(Path(cmd[cmd.index("--isler") + 1]).read_text())
        cagri.append((motor, "--basla" in cmd, [bool(i["son"]) for i in isler]))
        assert ortam["HF_HUB_OFFLINE"] == "1" and "MERT_ANA_PYTHON" in ortam
        assert all(i["metin"].startswith("ÇEKİM. ") == (motor == "cosmos") for i in isler)       # kamera cümlesi yalnız Cosmos'a giden metinde başa alınır
        duser = motor == "cosmos" and len(cagri) <= dusen
        for i in isler[:biten if duser else None]:
            Path(i["yol"]).write_text(motor)
        return (1, "CUDA out of memory") if duser else (0, f"[{motor}] ÖZET: üretim=5s\n[klip_denetimi] NOT: klip denetimi: 2 klibe bakıldı")
    yollar = _kareler(tmp_path)
    (tmp_path / "kareler.json").write_text(json.dumps({"kareler": yollar, "sonlar": [None, yollar[0]]}))
    out = k.uret(prompt, parca, str(tmp_path / "kareler.json"), 7, "is1", str(tmp_path), str(tmp_path), calistir, notlar,
                 erken=k.Erken(str(tmp_path), parca, calistir) if erken else None, **ek)
    return [Path(y).read_text() for y in out], cagri, " | ".join(notlar)


@pytest.mark.parametrize("erken", [False, True])
def test_klipleri_once_cosmos_cizer(tmp_path, monkeypatch, kurulu, erken):
    """Cosmos son kareyi okumaz: verilmez, yoksa kamera boşuna kilitlenirdi."""
    out, cagri, notlar = _cosmoslu(tmp_path, monkeypatch, erken=erken)
    assert out == ["cosmos"] * 2 and cagri == [("cosmos", erken, [False, False])]
    assert notlar == "görüntü 2x5 sn Cosmos3 (üretim=5s) | klip denetimi: 2 klibe bakıldı"


@pytest.mark.parametrize("erken", [False, True])
def test_cosmos_duserse_kandinsky_cizer(tmp_path, monkeypatch, kurulu, erken):
    out, cagri, notlar = _cosmoslu(tmp_path, monkeypatch, dusen=2, erken=erken)
    assert out == ["kandinsky"] * 2 and cagri == [("cosmos", erken, [False, False]), ("kandinsky", False, [False, True])]       # hiç parça çizemeyen motor bir daha denenmez
    assert "UYARI: Cosmos3 çizemedi, görüntü Kandinsky ile çizildi" in notlar and "2x5 sn Kandinsky" in notlar


def test_yarida_dusen_cosmos_kalani_cizer_iki_motor_karismaz(tmp_path, monkeypatch, kurulu):
    out, cagri, notlar = _cosmoslu(tmp_path, monkeypatch, dusen=1, biten=1)
    assert out == ["cosmos"] * 2 and [m for m, *_ in cagri] == ["cosmos"] * 2 and "UYARI" not in notlar
    [y.unlink() for y in tmp_path.glob("*.mp4")]
    out, cagri, _ = _cosmoslu(tmp_path, monkeypatch, dusen=2, biten=1)
    assert out == ["kandinsky"] * 2 and [m for m, *_ in cagri] == ["cosmos", "cosmos", "kandinsky"]


def test_konusan_varsa_ya_da_kandinsky_ayari_verildiyse_cosmos_cizmez(tmp_path, monkeypatch, kurulu):
    import otonom_konusma
    monkeypatch.setattr(otonom_konusma, "uret", lambda *_: None)
    ses = {"kisi": {"kim": "kahraman", "ses": "erkek_genc1", "ad": ""}, "soz": "Gel.", "satir": 0, "sira": 0, "ses": "a.wav"}
    assert _cosmoslu(tmp_path, monkeypatch, konusma=[ses, None])[0] == ["kandinsky"] * 2
    assert _cosmoslu(tmp_path, monkeypatch, konusma=[None, None], yalniz=[1])[0] == ["cosmos"]
    monkeypatch.setenv("MERT_KANDINSKY_AYAR", "x")
    assert k.cosmos() is None
    monkeypatch.delenv("MERT_KANDINSKY_AYAR")
    sys.modules["cosmos"].hazir = lambda: 1 / 0
    assert k.cosmos() is None                               # açılamayan motor videoyu düşürmez


@pytest.mark.parametrize("mib, cizen", [("46068\n", "kandinsky"), ("24564\n", "wan"), ("", "kandinsky")])
def test_kucuk_kartta_wan(tmp_path, monkeypatch, kurulu, mib, cizen):
    monkeypatch.setattr(k.subprocess, "run", lambda *a, **b: types.SimpleNamespace(stdout=mib))
    assert _hat(tmp_path, monkeypatch, "")[1] == [cizen]


def test_dusunce_iki_kez_dener_sonra_wan(tmp_path, monkeypatch, kurulu):
    out, cagri, notlar = _hat(tmp_path, monkeypatch, rc=1)
    assert out == ["wan"] * 2 and cagri == ["kandinsky", "kandinsky", "wan"] and "UYARI: Kandinsky çizemedi" in notlar


def test_karesiz_iste_wan(tmp_path, monkeypatch, kurulu):
    out, cagri, notlar = _hat(tmp_path, monkeypatch, kare=False)
    assert out and cagri == ["wan"] and "sahne karesi olmadan" in notlar


@pytest.mark.parametrize("model, cizen", [("", "kandinsky"), ("wan", "wan")])
def test_tek_sahnelik_isi_de_kandinsky_cizer(tmp_path, monkeypatch, kurulu, model, cizen):
    """5 sn'lik videoda sahne karesi çizilmediği için iş her seferinde uyarıyla Wan'a düşüyordu."""
    out, cagri, notlar = _hat(tmp_path, monkeypatch, model, parca=1, prompt=PROMPT.split(" ||| ")[0])
    assert len(out) == 1 and cagri == [cizen] and "UYARI" not in notlar


def test_kurulu_degilse_ya_da_inis_yarimsa_wan(tmp_path, monkeypatch, kurulu):
    assert k.hazir()
    (kurulu / "blobs/c.incomplete").write_text("x")
    assert not k.hazir()
    out, cagri, notlar = _hat(tmp_path, monkeypatch)
    assert out and cagri == ["wan"] and "kurulu değil" in notlar


def test_ses_surerken_metinler_kodlanir_cizim_sesi_bekler(tmp_path, monkeypatch, kurulu):
    """Çizim ağı (tepe 44 GB) sesle aynı karta sığmaz; metin modeli sığar, onun yüklenmesi sesin bitmesini beklemez."""
    monkeypatch.setattr(u.subprocess, "check_output", lambda *_, **__: "46068\n")
    monkeypatch.setenv("MERT_VIDEO_MODEL", "kandinsky")
    assert u._paralel_ses_olur()
    import otonom_kandinsky_hiz
    sira, bitti = [], tmp_path / "ses_bitti"
    monkeypatch.setattr(u.render, "dosyalari_oku", lambda _: None)
    monkeypatch.setattr(otonom_kandinsky_hiz, "metinleri_kodla", lambda *_: (sira.append("metinler"), k.threading.Timer(
        .3, lambda: (sira.append("ses bitti"), bitti.touch())).start()))
    monkeypatch.setattr(u.render, "karti_bekle", lambda: sira.append("kart boş"))

    def cizim(**_):
        sira.append("çizim")
        raise InterruptedError
    with pytest.raises(InterruptedError):
        k.ciz([{"yol": str(tmp_path / "p.mp4"), "metin": "m", "kare": "k", "tohum": 1}], lambda: (sira.append("model"), cizim)[1],
              lambda: k.sesi_bekle(str(bitti)))
    assert sira == ["model", "metinler", "ses bitti", "kart boş", "çizim"]


def test_kandinsky_ses_surerken_baslar_dusunce_ses_bitince_yeniden_denenir(tmp_path, monkeypatch, kurulu):
    """Bitti dosyası ses bitmeden ve önceki denemeden kalmış olamaz. Sesle yan yana sığmayan iş Wan'a düşmez, boş kartta yeniden çizilir."""
    sira, ses_surer = [], k.threading.Event()
    monkeypatch.setenv("MERT_VIDEO_MODEL", "kandinsky")
    monkeypatch.setattr(u, "CIKTI", str(tmp_path))
    monkeypatch.setattr(u, "_paralel_ses_olur", lambda: True)
    monkeypatch.setattr(u, "renk_esitle", lambda *_: None)
    _kareler(tmp_path)
    klasor = tmp_path / "ara_is1"
    klasor.mkdir()
    (klasor / "ses_bitti").touch()
    monkeypatch.setattr(u, "sahne_kareleri", lambda *_: str(tmp_path / "kareler.json"))
    monkeypatch.setattr(u.oa, "seslendirme_hazirla", lambda *_, **__: (ses_surer.wait(20), sira.append("ses"), ([], ["ses yok"]))[2])
    uyu = time.sleep
    monkeypatch.setattr(k.time, "sleep", lambda sn: uyu(min(sn, .01)))

    def calistir(cmd, *_):
        if "--isler" not in cmd:
            return 1, ""
        sira.append(("kandinsky", Path(cmd[cmd.index("--ses-bitti") + 1]).exists()))
        ses_surer.set()
        if len(sira) > 2:
            raise InterruptedError
        return 1, "CUDA out of memory"
    with pytest.raises(InterruptedError):
        u.uret_video("is1", PROMPT, "Bir. ||| İki.", 10, "720p60", "oto", True, "k", "py", calistir, lambda _: None)
    assert sira == [("kandinsky", False), "ses", ("kandinsky", True)]


def test_agirliklar_gerektikleri_anda_onden_okunur(kurulu, tmp_path, monkeypatch):
    """Metin modeli yüklenirken yalnız onun dosyaları, işi bitince çizim ağı okunur: ikisi birden belleğe sığmaz."""
    (kurulu / "snapshots/a/text_encoder").mkdir()
    (kurulu / "snapshots/a/text_encoder/m.safetensors").write_text("m")
    import otonom_kandinsky_hiz
    sira = []
    monkeypatch.setattr(u.render, "dosyalari_oku", lambda d: sira.append([Path(y).name for y in d]))
    monkeypatch.setattr(k.threading, "Thread", lambda target, args, daemon: types.SimpleNamespace(start=lambda: target(*args)))
    monkeypatch.setattr(otonom_kandinsky_hiz, "metinleri_kodla", lambda *_: sira.append("metinler kodlandı"))

    def dur(**_):
        raise InterruptedError
    with pytest.raises(InterruptedError):
        k.ciz([{"yol": str(tmp_path / "p.mp4"), "metin": "m", "kare": "k", "tohum": 1}], lambda: (sira.append("model"), dur)[1])
    assert sira == [["m.safetensors"], "model", "metinler kodlandı", ["x.safetensors"]]


def test_isler_uzun_sahneyi_surdurur_ve_ozet_girdiye_baglidir(tmp_path):
    yollar = _kareler(tmp_path)

    def yap(tohum=7):
        return k.isler_yap(PROMPT, 4, str(tmp_path / "kareler.json"), tohum, "is1", str(tmp_path))
    isler = yap()
    assert [i["kare"] for i in isler] == [yollar[0], None, yollar[1], None] and [i["tohum"] for i in isler] == [7, 8, 9, 10]
    assert isler == yap() and isler[0]["yol"] != yap(8)[0]["yol"]
    Path(yollar[1]).write_bytes(b"yeni kare")
    assert isler[0]["yol"] != yap()[0]["yol"]


@pytest.mark.parametrize("ayrinti, biten", [(None, 3), ([False, False], 3), ([False, True], 1), ([True, True], 3)], ids=["eski kayıt", "ara plansız", "ara planlı", "hep ayrıntı"])
def test_filmi_bitiren_parca_ara_plandan_onceki_sahnedir(tmp_path, ayrinti, biten):
    """Klip denetimi filmin son anındaki bakışı ayrıca sorar. Ara plan işlerin sonuna yazılır ama filmin ortasında gösterilir."""
    yollar = _kareler(tmp_path)
    (tmp_path / "kareler.json").write_text(json.dumps({"kareler": yollar, **({"ayrinti": ayrinti} if ayrinti else {})}))
    isler = k.isler_yap(PROMPT, 4, str(tmp_path / "kareler.json"), 7, "is1", str(tmp_path))
    assert [i["bitis"] for i in isler] == [n == biten for n in range(4)]


def test_son_kare_sahnenin_son_parcasina_gider(tmp_path):
    """Uzun sahnede yalnız son parça son karede biter; son karesiz işin dosya adı (yarım işin devamı) değişmez."""
    yollar = _kareler(tmp_path)
    liste = tmp_path / "kareler.json"

    def yap(**ek):
        liste.write_text(json.dumps({"kareler": yollar, **ek}))
        return k.isler_yap(PROMPT, 4, str(liste), 7, "is1", str(tmp_path))
    eski = yap()
    assert yap(sonlar=[None, None]) == eski and not any(i["son"] for i in eski)
    son = str(tmp_path / "son.png")
    Path(son).write_bytes(b"s")
    isler = yap(sonlar=[son, None])
    assert [i["son"] for i in isler] == [None, son, None, None] and isler[0]["yol"] != eski[0]["yol"]


def test_dunya_tarifi_son_karesiz_parcada_tam_yazilir(tmp_path):
    """Tek cümle gidince kamera dönen klipte görünmeyen yeri model uydurdu; son kareli parçada kısa metin yeter."""
    bas = ("A young fox with orange fur. It wears a green scarf. A wide wheat field with one dirt path. A windmill stands on the left. "
           "Clear summer night, a big pale moon.")
    prompt = " ||| ".join(f"{bas} {e} Wide shot, 35mm lens. 3D animated look." for e in ("The fox runs along the path.", "The fox sits on the path."))
    yollar = _kareler(tmp_path)
    (tmp_path / "kareler.json").write_text(json.dumps({"kareler": yollar, "sonlar": [None, yollar[0]]}))
    ilk, ikinci = (i["metin"] for i in k.isler_yap(prompt, 2, str(tmp_path / "kareler.json"), 7, "is1", str(tmp_path)))
    for c in ("wheat field", "A windmill.", "pale moon"):                    # kamera yürüyor: eşyanın adı kalır, yönü düşer
        assert ilk.count(c) == 1
    assert "wheat field" in ikinci and "windmill" not in ikinci
    assert "building" not in ilk + ikinci


def test_son_kareli_parcada_kamera_kilitlenir():
    """İlk ve son kare aynı yerden çekilir; metin kamerayı gezdirince arkadaki bina kadrajda kaydı."""
    def kilit(cekim):
        return k.kamerayi_kilitle(f"He hugs the puppy. The puppy follows his hand. {cekim} Real live-action film footage shot on 35mm.")

    assert kilit("Waist-up medium shot, 50mm lens, eye-level, steady push-in following him up, focus on both faces.") == (
        "He hugs the puppy. The puppy follows his hand. Waist-up medium shot, 50mm lens, eye-level, focus on both faces, "
        "static camera locked on a tripod. Real live-action film footage shot on 35mm.")
    assert "Medium-wide shot, 40mm lens, static camera locked" in kilit("Medium-wide handheld shot, 40mm lens, drifting forward with his pull.")
    # Hareket sözü çekim sözünün içinde de, ayrı cümlede de olabilir; netlikteki "rising" hareket değildir
    assert "puppy follows his hand. Medium close-up, 50mm lens, static" in kilit("Slow push-in medium close-up, 50mm lens.")
    assert "hand. Waist-up shot, focus on the rising steam, static" in kilit("Waist-up shot, slow arc around him, focus on the rising steam.")
    assert "hand. Close-up of his face, 85mm lens, static" in kilit("Close-up of his face slowly pushing in, 85mm lens. The camera creeps closer.")
    assert kilit("Static medium shot, locked-off camera, 50mm lens.").lower().count("static") == 1
    for eylem in ("He raises the old camera to his eye.", "A shot rings out and he ducks.", "A security camera blinks red above him.",
                  "The bartender slides the shot glass over."):
        assert eylem in kilit(f"{eylem} Medium shot, 50mm lens.")
    assert k.kamerayi_kilitle("He hugs the puppy.") == "He hugs the puppy. Static camera locked on a tripod."


def test_kilitli_sahnede_tarzin_kamera_hareketi_dusmus_olur():
    """Duygusal tarzın "gentle handheld movement" sözü kilitli sahnede "static camera locked on a tripod" ile yan yana gidiyordu (31 Aralık, alz5c0g9'un metniyle)."""
    tarz = "Real live-action drama film footage, 50mm lens, {}soft warm light, natural film grain."
    olay = "He stands still, looking down at the shards. A waist-up medium tracking shot at eye level moves alongside him."
    kilitli = k.kamerayi_kilitle(f"{olay} {tarz.format('gentle handheld movement, ')}")
    assert kilitli.endswith(tarz.format("")) and "static camera locked on a tripod" in kilitli
    for kalir in ("smooth continuous motion, ", "glossy tactile materials, "):
        assert k.kamerayi_kilitle(f"{olay} {tarz.format(kalir)}").endswith(tarz.format(kalir))
    oyun = "Animated olive green monochrome handheld game pixel art film, large square pixels."
    assert k.kamerayi_kilitle(f"{olay} {oyun}").endswith(oyun)


def test_duran_yakin_sahnede_kamera_kilitlenir(tmp_path):
    """Kamera gezince arkadaki bina 45 piksel kaydı, kilitliyken hiç oynamadı. Yürüyen ya da geniş planda duran kişide kamera serbesttir."""
    bas = ("A man in his forties with a gray beard and brown eyes. He wears a yellow raincoat. A stone pier over a gray sea. "
           "One old brick warehouse stands on the right. Stormy afternoon, heavy rain.")
    yakin = "Waist-up medium shot, 50mm lens, eye-level, slow push-in, focus on his face."
    sahneler = [f"{bas} {e} Real live-action film frame shot on 35mm." for e in (
        f"He sits on a crate and hugs the brown puppy. {yakin}", f"He walks along the pier with the brown puppy. {yakin}",
        "He sits on a crate and hugs the brown puppy. Extreme wide shot, 24mm lens, slow push-in.", f"He runs toward the camera. {yakin}")]
    yollar = _kareler(tmp_path, 4)
    (tmp_path / "kareler.json").write_text(json.dumps({"kareler": yollar}))
    metin = [i["metin"] for i in k.isler_yap(" ||| ".join(sahneler), 4, str(tmp_path / "kareler.json"), 7, "is1", str(tmp_path))]
    assert [k.KILIT in m for m in metin] == [True, False, False, False]
    assert "push-in" not in metin[0] and "push-in" in metin[1] and "brick warehouse stands on the right" in metin[0]
    # Kamera cümlesi her sahnede aynıysa ortak sona gider; ölçek orada da aranır
    ayni = [f"{bas} {e} {yakin} Real live-action film frame shot on 35mm." for e in ("He sits on a crate.", "He hugs the brown puppy.")]
    assert k.duran_yakin(ayni) == set(ayni)


ADAM = ("A man in his late thirties, muscular build, weather-worn face, deep green eyes, salt-and-pepper hair cropped short, rugged beard, dark leather "
        "jacket, crimson scarf. A stone bridge on the left, the rock face of a cliff on the right.")
OMUZ = "An over-the-shoulder shot follows the action from close behind, focus on what lies ahead."


def test_sirttan_cekilen_sahnede_yuz_anlatilmaz_kahraman_donmez(tmp_path):
    """Sırttan başlayan üç klibin üçünde de model, metindeki gözü sakalı göstermek için kahramanı kameraya döndürdü (25 Aralık)."""
    olay = [f"The stone settles. {OMUZ}", "He pushes the stone. Close-up shot, 85mm lens.", f"He turns around and stares. {OMUZ}",
            f"He turns the iron key. {OMUZ}", "He runs. The camera follows right behind him."]
    prompt = " ||| ".join(f"{ADAM} {e} Film look." for e in olay)
    _kareler(tmp_path, 5)

    def metinler(**ek):
        return [i["metin"] for i in k.isler_yap(prompt, 5, str(tmp_path / "kareler.json"), 7, "is1", str(tmp_path), **ek)]
    m = metinler()
    assert [k.SIRTTAN in x for x in m] == [True, False, False, True, True]
    assert [("green eyes" in x, "beard" in x, "worn face" in x) for x in m] == [(not s,) * 3 for s in (1, 0, 0, 1, 1)]
    for x in m:
        assert "salt-and-pepper hair" in x and "leather jacket, crimson scarf" in x and "rock face of a cliff" in x and x.count(k.MEKAN) == 1
    ses = {"kisi": {"kim": "kahraman", "ses": "erkek_genc1", "ad": ""}, "soz": "Gel.", "satir": 0, "sira": 0, "ses": "a.wav"}
    assert k.SIRTTAN not in metinler(konusma=[ses])[0] and "green eyes" in metinler(konusma=[ses])[0]        # konuşanın yüzü görünür


def test_kameraya_donen_kahraman_bulunur():
    yuz, uzak, yan = [[.5, .4, .35, .9, 1.0]], [[.5, .4, .07, .9, 1.0]], [[.5, .4, .3, .9, .2]]
    doner, donmez = [[]] * 6 + [yuz] * 14, [[]] * 20
    yuzler = doner + [yuz] * 20 + donmez + [[]] * 6 + [uzak] * 14 + [[]] * 6 + [yan] * 14 + [[]] * 16 + [yuz] * 4 + doner
    assert k.uydurulan_yuzler(yuzler, 5, [True] * 6 + [False]) == [1]       # yüzle başlayan, uzak, yandan ve bir an görünen sayılmaz
    assert k.uydurulan_yuzler([yuz] + yuzler[1:], 5, [True]) == [1]         # kesmedeki ilk örnek önceki parçadandır
    assert k.uydurulan_yuzler([], 5, [True]) == []


def test_ikinci_deneme_son_karesiz_ve_derlemesizdir(tmp_path, monkeypatch, kurulu):
    monkeypatch.setattr(k.time, "sleep", lambda _: None)
    yollar, sonlar, derle = _kareler(tmp_path), [], []
    (tmp_path / "kareler.json").write_text(json.dumps({"kareler": yollar, "sonlar": [None, yollar[0]]}))

    def calistir(cmd, _, ortam):
        derle.append(ortam["KANDINSKY_DERLE"])
        sonlar.append([bool(i["son"]) for i in json.loads(Path(cmd[cmd.index("--isler") + 1]).read_text())])
        return 1, "düştü"
    assert k.uret(PROMPT, 2, str(tmp_path / "kareler.json"), 7, "is1", str(tmp_path), str(tmp_path), calistir, []) == []
    assert sonlar == [[False, True], [False, False]] and derle == ["1", "0"]


def test_mekan_cumlesi_her_sahnede_bir_kez_ve_kamera_gezdirilmez(tmp_path):
    """Hızlı, sakin ve sabit kameralı sahne: hepsinde mekân cümlesi bir kez geçer, Wan'ın kamera sözü kalmaz, eylem değişmez."""
    import otonom_hareket as h
    eylem = ["He runs along the pier.", "He looks at the sea.", "He runs along the pier. Static camera, wide shot."]
    prompt = " ||| ".join(f"A man in a red coat. {e} Film look." for e in eylem)
    wan = h.hareket_metni(prompt.split(" ||| "))
    assert sum(h.KAMERA_TEMPO in m for m in wan.values()) == 1
    _kareler(tmp_path, 3)
    isler = k.isler_yap(prompt, 3, str(tmp_path / "kareler.json"), 7, "is1", str(tmp_path))
    for i, m, yuz in zip(isler, wan.values(), ("", " His face stays turned toward the sea from start to end.", "")):
        assert i["metin"].count(k.MEKAN) == 1 and h.KAMERA_TEMPO not in i["metin"]
        assert i["metin"].replace(k.NET + yuz + k.MEKAN, "") == m.replace(h.KAMERA_TEMPO, "") + k.SESSIZ        # yer tarifi yok: tam metin de aynıdır


@pytest.mark.parametrize("eylem, oynar", [
    ("The stone shudders slightly under his weight, dust drifting from the cracks.", "stone shudders slightly"),
    ("He finally feels the gate give way, his shoulders relax.", "gate swings open"), ("The heavy door groans and shifts in its frame.", "door shifts"),
    ("She pushes the heavy front door open with her shoulder.", "door opens"), ("He runs as shutters swing open one after another.", "shutters swing open"),
    ("The bridge begins to crumble.", "bridge begins to crumble"), ("The beam gives way.", "beam gives way"),
    ("He heaves the stone slab upward.", "slab moves"), ("She opens the wooden door.", "door moves"), ("He pulls the rear door of the taxi open.", "door moves"), ("He opens the curtains.", "curtains move"),
    ("He watches as the tiny candle flame dies.", "light changes"), ("Orange light spreads over the fields.", "light changes"),
    *[(x, "") for x in ("The door does not open.", "It looks as if the wall falls.", "He walks toward the open door.", "The gate now stands ajar.", "He opens the box.", "He turns the door handle.",
                        "He leans against the wall.", "The camera pulls back as the door opens.", "The storm wall rolls over the plain.", "He pushes his grandson forward.", "Lantern light flickers on the water.", "Waves roll over the stones.")]])
def test_oynayan_kapi_yer_sabit_sozunden_ayri_tutulur(tmp_path, eylem, oynar):
    """Klip metni "arkadaki her şey olduğu yerde kalır" deyince omuzla itilen kapı hiç kıpırdamadı (1 Ocak, cy4ya4ut)."""
    assert k.oynayan(eylem) == oynar
    m = _metinler(tmp_path, [f"{eylem} Medium shot, eye-level."])[0]
    assert m.count("The place never changes") == 1 and (k.OYNAYAN.format(oynar) in m if oynar else k.MEKAN in m)


def test_ilk_karede_acik_cizilen_kapinin_yeniden_acilmasi_istenmez(tmp_path):
    """"The gate now stands ajar" yazan sahnenin ilk karesinde kapı zaten açıktı (1 Ocak, cy4ya4ut, 10. saniye)."""
    m = _metinler(tmp_path, ["He finally feels the gate give way. The gate now stands ajar, revealing a dark interior. Medium shot.", "He finally feels the gate give way. Medium shot."])
    assert k.AYRI.format("gate") in m[0] and k.OYNAYAN.format("gate swings open") in m[1]


class _Tensor:
    """torch gerektirmeyen (3, T, H, W) sahte çıktı."""
    def __init__(self, d): self.d = d
    def permute(self, *e): return _Tensor(self.d.transpose(e))
    def cpu(self): return self
    def numpy(self): return self.d


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_parca_wan_ile_ayni_surede_yarim_is_kaldigi_yerden(tmp_path, capsys, monkeypatch):
    pytest.importorskip("PIL")
    monkeypatch.setenv("MERT_KLIP_DENETIMI", "0")               # düz renk kareler: denetim donuk sayıp yeniden çizdirirdi
    from PIL import Image

    cagri, kare_sayisi, ses = [], [121], [np.ones((1, round(121 / 24 * 44100)), np.int16)]     # dizi gelirse de çalışır

    def pipe(**kw):
        cagri.append(kw)
        c = np.zeros((3, kare_sayisi[0], 864, 480), np.uint8)
        c[0, -1] = 200
        return types.SimpleNamespace(frames=[_Tensor(c)], audio=ses[0])
    boru = type("P", (), {"audio_fps": 44100, "__call__": lambda _, **kw: pipe(**kw)})()
    isler = [{"metin": f"m{i}", "kare": "a.png" if i != 1 else None, "tohum": i, "yol": str(tmp_path / f"p{i}.mp4")} for i in range(3)]
    k.ciz(isler, lambda: boru)
    o = u.olc(isler[0]["yol"])
    assert (o["kare"], round(o["fps"]), o["w"], o["h"]) == (120, 24, 468, 832)      # tam 9:16 ve tam 5 sn
    son = isler[0]["yol"] + ".son.png"
    assert Image.open(son).size == (480, 864) and Image.open(son).getpixel((0, 0))[0] == 200
    assert [c["image"] for c in cagri] == ["a.png", son, "a.png"] and {c["visual_cond_scheme"] for c in cagri} == {"tail_cond_first_frame"}
    with wave.open(isler[0]["yol"] + ".ses.wav") as f:
        assert f.getnframes() / f.getframerate() == 5.0

    Path(isler[2]["yol"]).unlink()
    k.ciz(isler, lambda: boru)
    assert len(cagri) == 4 and cagri[-1]["seed"] == 2
    assert k.ciz(isler, None) == "bütün parçalar hazırdı"                           # hepsi bitmişse model yüklenmez
    Path(isler[2]["yol"]).unlink()
    ses[0] = np.array(["bozuk", None], object)                                      # ses hatası çizilmiş parçayı düşürmez
    k.ciz(isler, lambda: boru)
    assert "sesi yazılamadı" in capsys.readouterr().out and u.olc(isler[2]["yol"])["kare"] == 120
    Path(isler[2]["yol"]).unlink()
    kare_sayisi[0] = 97
    with pytest.raises(RuntimeError, match="97 kare"):
        k.ciz(isler, lambda: boru)
    assert not Path(isler[2]["yol"]).exists()


def test_iki_kareli_parcada_resim_yolu_verilmez(tmp_path, monkeypatch):
    """RESIM_YOLU yalnız ilk kareyle çizer: onunla birlikte verilen son kare modele ulaşmazdı."""
    pytest.importorskip("PIL")
    import otonom_kandinsky_hiz
    monkeypatch.setenv("MERT_KLIP_DENETIMI", "0")
    monkeypatch.setattr(otonom_kandinsky_hiz, "metinleri_kodla", lambda *_: True)
    monkeypatch.setattr(u.render, "video_yaz", lambda *_: None)
    cagri = []

    def pipe(**kw):
        cagri.append(kw)
        return types.SimpleNamespace(frames=[_Tensor(np.zeros((3, 121, 16, 16), np.uint8))], audio=None)
    k.ciz([{"metin": "m", "kare": "a.png", "son": son, "tohum": 1, "yol": str(tmp_path / f"{i}.mp4")} for i, son in enumerate(["b.png", None])],
          lambda: pipe)
    assert cagri == [{"text": "m", "seed": 1, "image": [["a.png", "b.png"]]},
                     {"text": "m", "seed": 1, "image": "a.png", "visual_cond_scheme": k.RESIM_YOLU}]


def test_ikinci_cizimin_metni_onceden_kodlanir_ve_modele_gider(tmp_path, monkeypatch):
    """Metinde bakacağı yer yokken tohumu değiştirmek yetmedi, iki çizim de kameraya baktı (1 Ocak, cy4ya4ut)."""
    pytest.importorskip("PIL")
    import otonom_kandinsky_hiz
    import otonom_klip_denetimi
    kodlanan, cagri = [], []
    monkeypatch.setattr(otonom_kandinsky_hiz, "metinleri_kodla", lambda _, metinler: kodlanan.extend(metinler))
    monkeypatch.setattr(otonom_klip_denetimi, "bakisli_metin", lambda m: m + " toward the dog", raising=False)
    monkeypatch.setattr(otonom_klip_denetimi.Denetim, "en_iyi", lambda self, ciz, tohum, *_, **__: (ciz(tohum), ciz(tohum + 1000, metin="m toward the dog"))[1])
    monkeypatch.setattr(u.render, "video_yaz", lambda *_: None)

    def pipe(**kw):
        cagri.append((kw["text"], kw["seed"]))
        return types.SimpleNamespace(frames=[_Tensor(np.zeros((3, 121, 16, 16), np.uint8))], audio=None)
    k.ciz([{"metin": "m", "kare": "a.png", "tohum": 1, "yol": str(tmp_path / "a.mp4")}], lambda: pipe)
    assert cagri == [("m", 1), ("m toward the dog", 1001)] and set(kodlanan) == {t for t, _ in cagri}


def test_yana_donen_sahnenin_klip_metninde_karede_olmayan_ay_ve_duzen_yazilmaz(tmp_path):
    """Kamera yana dönünce ilk karede ay da "solda kule" de yoktur; metinde kalırsa klip onları sonradan kadraja sokar."""
    bas = ("A boy of twelve with short black hair, in a white shirt. A narrow cobbled street of tall timber houses at night, a bright full moon hangs above. "
           "The tall wooden watchtower stands on the left, a small stone fountain stands on the right.")
    prompt = " ||| ".join(f"{bas} {e} Film look." for e in ("He runs down the street.", "He leaps over a cart.", "He knocks on a door."))
    kareler = {"kareler": _kareler(tmp_path, 3)}

    def metinler(**ek):
        (tmp_path / "kareler.json").write_text(json.dumps(kareler | ek))
        return [i["metin"] for i in k.isler_yap(prompt, 3, str(tmp_path / "kareler.json"), 7, "is1", str(tmp_path))]

    eski, yeni = metinler(), metinler(donuk=[False, True, False])
    assert (yeni[0], yeni[2]) == (eski[0], eski[2]) and "The tall wooden watchtower, a small stone fountain." in eski[1] and "full moon" in eski[1]
    assert not any(x in yeni[1] for x in ("watchtower", "fountain", "moon")) and "A narrow cobbled street of tall timber houses at night." in yeni[1]


@pytest.mark.parametrize("mib, bellek, kapali, bol", [("81559\n", 125, False, True), ("81559\n", 50, False, False), ("46068\n", 125, False, False),
                                                      ("81559\n24564\n", 125, False, False), ("", 125, False, False), ("81559\n", 125, True, False)])
def test_bol_yer_buyuk_kart_ve_bol_bellek_ister(monkeypatch, mib, bellek, kapali, bol):
    monkeypatch.setattr(k.subprocess, "run", lambda *_, **__: types.SimpleNamespace(stdout=mib))
    monkeypatch.setattr(k, "pod_bellegi", lambda: bellek * 10 ** 9 if bellek < 100 else bellek << 30)
    monkeypatch.setenv("MERT_BOL_YER", "0" if kapali else "1")
    assert k.bol_yer() is bol


def test_pod_bellegi_makinenin_degil_podun_siniridir(tmp_path):
    sistem = tmp_path / "meminfo"
    sistem.write_text("MemTotal:       527998760 kB\nMemFree: 1 kB\n")
    toplam = 527998760 << 10
    assert k.pod_bellegi(str(tmp_path), str(sistem)) == toplam          # sınır dosyası yok
    (tmp_path / "memory.max").write_text("max\n")
    assert k.pod_bellegi(str(tmp_path), str(sistem)) == toplam
    (tmp_path / "memory").mkdir()
    (tmp_path / "memory/memory.limit_in_bytes").write_text(f"{50 << 30}\n")
    assert k.pod_bellegi(str(tmp_path), str(sistem)) == 50 << 30


def _erken_hat(tmp_path, monkeypatch, kareler=True, erken="çizer", konusma=()):
    """Bol kartta goruntu_uret: (sonuç, komutların sırası, notlar). Sahte program gerçeği gibi --basla dosyasını bekler."""
    monkeypatch.setenv("MERT_VIDEO_MODEL", "kandinsky")
    monkeypatch.setattr(k, "bol_yer", lambda: True)
    monkeypatch.setattr(u, "gpu_sayisi", lambda: 1)
    monkeypatch.setattr(u, "CIKTI", str(tmp_path))
    monkeypatch.setattr(u, "renk_esitle", lambda *_: None)
    monkeypatch.setattr(u, "_modelleri_onden_oku", lambda _kareler, _bitti, sonraki: sonraki())
    monkeypatch.setattr(u.otonom_konusma, "uret", lambda *a: None)
    uyu, sira, acildi, kapandi = time.sleep, [], k.threading.Event(), k.threading.Event()
    monkeypatch.setattr(k.time, "sleep", lambda sn: uyu(min(sn, .01)))
    _kareler(tmp_path)

    def kareleri_ciz(*_):
        if not any(konusma):
            assert acildi.wait(5)
        if erken == "yüklerken düşer":
            assert kapandi.wait(5)
            uyu(.05)
        sira.append("kareler")
        if kareler is None:
            raise InterruptedError
        return str(tmp_path / "kareler.json") if kareler else None
    monkeypatch.setattr(u, "sahne_kareleri", kareleri_ciz)

    def calistir(cmd, zaman, ortam):
        if "--isler" not in cmd:
            sira.append("wan")
            Path(cmd[cmd.index("--liste") + 1]).write_text('["wan", "wan"]')
            return 0, "ÖZET: tamam"
        liste = Path(cmd[cmd.index("--isler") + 1])
        try:
            if "--basla" in cmd:
                sira.append("erken açıldı")
                assert ortam["KANDINSKY_DERLE"] == "1" and not liste.exists()
                acildi.set()
                if erken == "yüklerken düşer":
                    return 1, "bellek yetmedi"
                basla = Path(cmd[cmd.index("--basla") + 1])
                son = time.time() + 10
                while not basla.exists():
                    assert time.time() < son
                    uyu(.01)
                if not liste.exists():
                    sira.append("işsiz kapandı")
                    return 0, "ÖZET: iş yok"
            sira.append("erken çizdi" if "--basla" in cmd else f"çizdi {ortam['KANDINSKY_DERLE']}")
            if "--basla" in cmd and erken == "çizerken düşer":
                return 1, "CUDA out of memory"
            for i in json.loads(liste.read_text()):
                Path(i["yol"]).write_bytes(b"v")
            return 0, "ÖZET: üretim=5s"
        finally:
            kapandi.set()
    notlar = []
    sonuc = u.goruntu_uret(PROMPT, 2, True, "is1", 7, "py", str(tmp_path), calistir, notlar, konusma=konusma)
    kapandi.wait(5)
    return sonuc, sira, " ".join(notlar)


def test_bol_kartta_program_kareler_cizilirken_acilir(tmp_path, monkeypatch, kurulu):
    (tmp_path / "kandinsky.basla").touch()                              # yarım kalan işten: yeni programı işsiz başlatmaz
    (tmp_path / "kandinsky.json").write_text("[]")
    sonuc, sira, notlar = _erken_hat(tmp_path, monkeypatch)
    assert len(sonuc) == 2 and sira == ["erken açıldı", "kareler", "erken çizdi"] and "başarısız" not in notlar


@pytest.mark.parametrize("erken, sonra", [("yüklerken düşer", ["kareler", "çizdi 1"]), ("çizerken düşer", ["kareler", "erken çizdi", "çizdi 0"])])
def test_erken_acilan_program_duserse_video_kandinskyde_kalir(tmp_path, monkeypatch, kurulu, erken, sonra):
    """Yüklenirken düşen program denemeden sayılmaz; çizerken düşen ilk denemedir, ikincisi derlemesizdir."""
    sonuc, sira, notlar = _erken_hat(tmp_path, monkeypatch, erken=erken)
    assert len(sonuc) == 2 and sira == ["erken açıldı", *sonra] and ("deneme" in notlar) is (erken == "çizerken düşer")


@pytest.mark.parametrize("kareler", [False, None])
def test_kareler_cizilemezse_erken_acilan_program_kapanir(tmp_path, monkeypatch, kurulu, kareler):
    if kareler is None:
        with pytest.raises(InterruptedError):
            _erken_hat(tmp_path, monkeypatch, kareler=None)
        return
    sonuc, sira, _ = _erken_hat(tmp_path, monkeypatch, kareler=False)
    assert sonuc == ["wan", "wan"] and sorted(sira) == sorted(["erken açıldı", "kareler", "işsiz kapandı", "wan"])


def test_erken_cizim_model_yuklenince_isini_bekler(tmp_path, monkeypatch, kurulu):
    sira, uyu = [], time.sleep
    monkeypatch.setattr(k, "onden_oku", lambda cizim_agi: sira.append(cizim_agi))
    monkeypatch.setattr(k, "ciz", lambda isler, yukle, karti_bekle: sira.append((isler, yukle())) or "çizildi")
    liste, basla = tmp_path / "l.json", tmp_path / "basla"

    def bekle(sn):
        sira.append("bekledi")
        liste.write_text('[{"yol": "a"}]')
        basla.touch()
        uyu(0)
    monkeypatch.setattr(k.time, "sleep", bekle)
    assert k.erken_ciz(str(liste), str(basla), yukle=lambda: "model") == "çizildi"
    assert sira == [None, "bekledi", ([{"yol": "a"}], "model")]
    liste.unlink()
    assert k.erken_ciz(str(liste), str(basla), yukle=lambda: "model") == "iş yok"
    basla.unlink()
    assert k.erken_ciz(str(liste), str(basla), yukle=lambda: "model", en_cok=-1) == "iş gelmedi"


def test_bol_kartta_butun_agirliklar_bir_kez_okunur(kurulu, tmp_path, monkeypatch):
    (kurulu / "snapshots/a/text_encoder").mkdir()
    (kurulu / "snapshots/a/text_encoder/m.safetensors").write_text("m")
    sira = []
    monkeypatch.setattr(u.render, "dosyalari_oku", lambda d: sira.append([Path(y).name for y in d]))
    monkeypatch.setattr(k.threading, "Thread", lambda target, args, daemon: types.SimpleNamespace(start=lambda: target(*args)))
    k.onden_oku(cizim_agi=None)
    assert sira == [["m.safetensors", "x.safetensors"]]                 # önce gereken önce


KENAN = ("A man in his mid-forties, lean and weathered, short graying hair, wearing a faded charcoal work shirt, dark denim trousers, and brown leather work boots. "
         "Interior of a cramped attic room, plaster walls cracked, floor slick with flood water.")


def _metinler(tmp_path, olaylar, bas=KENAN, **ek):
    _kareler(tmp_path, len(olaylar))
    return [i["metin"] for i in k.isler_yap(" ||| ".join(f"{bas} {e} Film look." for e in olaylar), len(olaylar), str(tmp_path / "kareler.json"), 7, "is1", str(tmp_path), **ek)]


def test_yakin_planda_kadrajda_ne_kaldigi_yazilir(tmp_path):
    """b5t229ac'ın 2. klibi: kamera kilitliydi ama metin botları anlatıyordu, görüntü yüzden bacaklara indi."""
    m = _metinler(tmp_path, ["He looks up at the beam. A close-up shot, shallow depth of field.", "He holds the rope. Waist-up medium shot.",
                             "He turns away from the window. Close-up shot.", "He walks to the window. Wide shot.",
                             "He looks up. Close-up shot. The camera slowly pulls back to reveal the flooded room."])
    kalan = [k.KADRAJDA.format("the face, turned toward the beam, and the shoulders"), k.KADRAJDA.format("the face, turned down toward the work, and the chest")]
    assert kalan[0] in m[0] and kalan[1] in m[1] and not any("framing never changes" in x for x in m[2:4])
    assert ["boots" in x for x in m[:4]] == [False, False, False, True] and all(x.count(k.MEKAN) == 1 for x in m)


def test_ilk_karede_bacagi_gorunenin_pantolonu_ve_botu_yazilir(tmp_path, monkeypatch):
    """dazzpn08'in 3. klibi (1 Ocak): kamera "waist-up" diyordu, kare çocuğu ayağına kadar gösteriyordu. Metinden düşen botun yerine çıplak ayak çıktı."""
    sorulan = []
    monkeypatch.setattr(k, "bacagi_gorunen", lambda kareler: sorulan.append(kareler) or {x for x in kareler if x.endswith("kare2.png")})
    m = _metinler(tmp_path, ["He walks to the window. Wide shot.", "He holds the rope. Waist-up medium shot.", "He ties the rope. Waist-up medium shot."])
    assert sorulan == [[str(tmp_path / "kare1.png"), str(tmp_path / "kare2.png")]]              # geniş sahne zaten tam yazılır, sorulmaz
    assert ["denim trousers, and brown leather work boots" in x for x in m] == [True, False, True]
    assert ["framing never changes" in x for x in m] == [False, True, True]                     # yüz yine kadrajda kalır


SEPET = ("He lifts the half-finished basket, tightening the final knot. His determined eyes fixed on the thin white cloth dangling nearby. Close-up of his hands and the basket as he secures it.")


@pytest.mark.parametrize("altlar, yuz", [(lambda x: dict.fromkeys(x), False), (lambda x: dict.fromkeys(x, 2.1), True), (lambda x: {}, True)])
def test_el_yakin_planinda_kamera_kilitlenir(tmp_path, monkeypatch, altlar, yuz):
    """e0r6w7s4'ün 2. klibi (2 Ocak): kamera aşağı kaydı, sepet kadrajdan çıktı, altından ikinci bir sepet belirdi. Karede olmayan yüzün yönü de yazılmaz."""
    monkeypatch.setattr(k, "yuz_altlari", altlar)
    m = _metinler(tmp_path, [SEPET, "He walks to the window. Wide shot."])[0]
    assert k.KILIT in m and "handheld" not in m and k.KADRAJDA.format("his hands and the basket") in m
    assert ("His face stays turned toward the thin white cloth" in m) == yuz == ("His determined eyes" in m)


@pytest.mark.parametrize("olay, kalan", [
    ("He lifts the basket, his breath shallow. His determined eyes fixed on the cloth. The cloth snaps.", "He lifts the basket, his breath shallow. The cloth snaps."),
    ("He turns the key as his eyes widen. Close-up of his hands.", "He turns the key. Close-up of his hands."),
    ("The bulb flickers twice, casting a flash that illuminates the man's shocked face. He drops the card.", "The bulb flickers twice. He drops the card."),
    ("He smiles, then ties the knot and pulls it tight, her lips pressed together.", "He ties the knot and pulls it tight."),
    ("The girl's hand, small and cold, lies on his cheek. He closes his eyes.", "The girl's hand, small and cold, lies on his cheek."),
    ("Her fingers press the clay, her lips moving as she counts. He ties the knot, then wipes his forehead.", "Her fingers press the clay. He ties the knot."),
    ("He wipes the watch's face with a cloth.", "He wipes the watch's face with a cloth."),
    ("His eyes narrow. Close-up of his hands.", "His eyes narrow. Close-up of his hands.")])       # geriye olay kalmıyorsa dokunulmaz
def test_karede_olmayan_yuzun_isi_el_planinda_yazilmaz(olay, kalan):
    """Cosmos metni harfiyen çizer: "his eyes fixed on the cloth" yazan el planına başka bir adamın yüzünü getirdi (2 Ocak, e0r6w7s4)."""
    assert k.yuzsuz_olay(f"{olay}{k.MEKAN} A man with dark eyes.") == f"{kalan}{k.MEKAN} A man with dark eyes."


def test_cosmosta_kopegin_kulagi_dikilmez(tmp_path):
    """edlce93w'nin 2. klibi: "the dog's ears perk up" yazınca sarkık kulaklı Labrador bir saniye dik kulaklı başka bir köpeğe döndü (2 Ocak)."""
    motor = types.SimpleNamespace(SURUM="s1", kamera_basta=lambda m: m)
    m, = _metinler(tmp_path, ["The leash trembles, the dog’s ears perk up. Medium wide shot."], motor=motor)
    assert "the dog’s head lifts" in m and "perk" not in m


@pytest.mark.parametrize("olay, kim", [
    ("He smiles, then secures the basket to a sturdy branch with both hands. Close-up shot.", "he"),
    ("She opens the chest with both hands. Waist-up medium shot.", "she"),
    ("He drags the boat onto the sand with both hands. Waist-up medium shot.", ""),
    ("He ties the rope with both hands and turns away. Waist-up medium shot.", ""),
    ("He walks along the fence and ties the rope with both hands. Waist-up medium shot.", ""),
    ("He looks up at the beam. Waist-up medium shot.", ""), ("The rope snaps. Waist-up medium shot.", "")])
def test_isi_biten_kisi_cosmosta_isini_izler(tmp_path, olay, kim):
    """e0r6w7s4'ün 3. klibi: sepeti bağlayan adam dördüncü saniyede yürüyüp gitti, son saniye boş kaldı (2 Ocak). Kandinsky'nin metnine yazılmaz."""
    sahneler = [olay, "He walks to the window. Wide shot."]
    motor = types.SimpleNamespace(SURUM="s1", kamera_basta=lambda m: m)
    yeni, eski = _metinler(tmp_path, sahneler, motor=motor), _metinler(tmp_path, sahneler)
    soz = f" Then {kim} stays right where {kim} is and keeps watching it. Natural motion"
    assert (soz in yeni[0]) == bool(kim) and yeni[0].replace(soz, " Natural motion") == eski[0] and yeni[1] == eski[1]


@pytest.mark.parametrize("olay, surer, kim", [
    ("He climbs the steep stone slope, eyes fixed on the doorway ahead. Three-quarter front tracking shot, following his ascent.", "He keeps climbing", "he"),
    ("The fox trots through deep snow. Full-body tracking shot, 35mm lens.", "The fox keeps trotting", "the fox"),
    ("They walk along the beach. Dust falls behind them. Wide shot, tracking beside them.", "They keep walking", "they"),
    ("He rides his black bicycle down the wet street. Full-body shot, tracking beside him.", "", "he"),
    # Yol alana yaklaşan kamera da onu izler
    ("He lifts the repaired kite, running toward the open sky, the wind catching the patch and pulling it upward. Medium wide low-angle shot, gentle push-in, the kite whole in the sky above him.", "He keeps running", "he"),
    # Yolu biten, yerinde duran ya da izlenmeyen kişi
    ("He walks along the wall and opens the gate. Full-body tracking shot.", None, ""), ("She runs to him. Full-body tracking shot.", None, ""),
    ("He runs his fingers over the map. Waist-up tracking shot.", None, ""), ("She climbs onto the roof. Full-body tracking shot.", None, ""),
    ("The water runs over the stones. Full-body tracking shot.", None, ""), ("He walks along the pier. Wide shot, static camera.", None, "")])
def test_yol_alan_kisi_cosmosta_sonuna_kadar_yurur(tmp_path, olay, surer, kim):
    """edlce93w'nin ilk klibi: yokuşu çıkan adam iki adımda durdu, çünkü metin "arkadaki her şey olduğu yerde kalır" ve "hareket bir iki saniyede biter"
    diyordu. ek0jwjvo'nun son klibi: kamera koşana yaklaşınca uçurtma kadrajdan çıktı (2 Ocak). Kandinsky'nin metni değişmez."""
    motor = types.SimpleNamespace(SURUM="s1", kamera_basta=lambda m: m)
    (yeni,), (eski,) = _metinler(tmp_path, [olay], motor=motor), _metinler(tmp_path, [olay])
    if surer is None:
        assert yeni == eski and "The place never changes" in yeni
        return
    soz = f" {surer} without a pause until the very end, one steady step after another. Natural motion" if surer else " Natural motion"
    move = "move" if kim == "they" else "moves"
    assert soz in yeni and ("keep" in yeni) == bool(surer) and "second or two" not in yeni and "stays exactly where it is" not in yeni
    assert f" The place never changes from start to end, and its background passes by steadily as {kim} {move} forward through it." in yeni and "push-in" not in yeni and "keeps climbing" not in eski and "stays exactly where it is" in eski
    if "push-in" in olay:
        assert "low-angle shot, tracking shot, the kite whole in the sky above him." in yeni


def test_kameranin_yaklasmasi_varan_kisinin_metninde_de_izlemeye_doner(tmp_path):
    motor = types.SimpleNamespace(SURUM="s1", kamera_basta=lambda m: m)
    m, = _metinler(tmp_path, ["She walks along the wall and opens the gate. Medium wide shot, slow push-in."], motor=motor)
    assert "Medium wide shot, tracking shot." in m and "keeps walking" not in m and "passes by steadily" not in m


@pytest.mark.parametrize("sahne, kalan", [
    ("His inky finger slides across the newspaper. Extreme close-up of his finger on the newspaper, 100mm macro lens, static shot.", "his finger stays in view"),
    ("Her hands press and fold the soft dough. Extreme close-up of her hands and the dough, 85mm macro lens, static shot.", "her hands and the dough stay in view"),
    ("His finger and thumb lower a tiny gear into the watch. Close-up of his fingers and the pocket watch with a cracked glass.", "his fingers and the pocket watch stay in view"),
    ("He folds the card. The camera does a close-up of his hand gripping the wallet, then pulls back to a wide shot as he walks toward the exit.", ""),
    ("The card glows. Macro insert shot of the bank card.", "")])
def test_el_yakin_planinda_kadrajda_kalan(sahne, kalan):
    bas = "A man in his thirties with short black hair, wearing a plain brick red wool shirt. A small garden beside a stone path."
    son = "Intimate cinematic drama look, 50mm lens, gentle handheld movement, soft warm light."
    sahneler = [f"{bas} {x} {son}" for x in (sahne, "He walks to the window. Wide shot.")]
    sonuc = k.el_kalan(sahneler)
    assert list(sonuc) == sahneler[:1] * bool(kalan) and all(f"never changes: {kalan} from start" in x for x in sonuc.values())
    assert set(sonuc) <= k.duran_yakin(sahneler)


@pytest.mark.parametrize("kamera", ["handheld camera", "close handheld energy", "lively handheld camera", "handheld"])
def test_look_diye_biten_tarzda_da_elde_kamera_dusuyor(kamera):
    """"film" geçmeyen tarzda ("Warm period drama look, 40mm lens, handheld camera") tripodla birlikte elde kamera yazıyordu: 81 kilitli sahnenin 27'si (2 Ocak)."""
    olay = "He folds the letter. Close-up of his hands and the pocket watch of dull gold, slow push-in."
    m = k.kamerayi_kilitle(f"{olay} Warm period drama look, 40mm lens, {kamera}, natural light.")
    assert m == "He folds the letter. Close-up of his hands and the pocket watch of dull gold, static camera locked on a tripod. Warm period drama look, 40mm lens, natural light."
    assert "a handheld camera" in k.kamerayi_kilitle("He takes the lens, a handheld camera, and a strap. Wide shot.")


def test_bacak_olcusu_yuzun_altinda_kalan_yere_bakar(monkeypatch, capfd):
    import otonom_yuz
    cagri = []

    def calistir(cmd, **_):
        cagri.append(cmd)
        return types.SimpleNamespace(returncode=0, stdout="uyarı satırı\n[6.3, 3.3, null]\n", stderr="")
    monkeypatch.setattr(k.subprocess, "run", calistir)
    assert k.bacagi_gorunen(["a", "b", "c"]) == {"a"} and cagri == [[k.goren_python(), otonom_yuz.__file__, "a", "b", "c"]]
    assert k.yuz_altlari(["a", "b", "c"]) == {"a": 6.3, "b": 3.3, "c": None} and len(cagri) == 2
    assert k.bacagi_gorunen([]) == set() and len(cagri) == 2
    monkeypatch.setattr(k.subprocess, "run", lambda *_, **__: types.SimpleNamespace(returncode=1, stdout="", stderr="iz\nModuleNotFoundError: cv2"))
    assert k.bacagi_gorunen(["a"]) == set() and "ModuleNotFoundError: cv2" in capfd.readouterr().out         # ölçü düşerse video sürer


@pytest.mark.parametrize("kamera", ["Waist-up medium shot", "Close-up shot"])
def test_iki_elle_is_yapanin_elleri_klip_boyunca_kadrajda(tmp_path, kamera):
    """Bot kamerasız sahneye bu cümleyi yazar; klip metni yalnız yüzü ve göğsü sayınca el klibin içinde kadrajdan çıkabilirdi."""
    m = _metinler(tmp_path, [f"He writes a letter at the table with a black pen. {kamera}, eye-level, the whole face and both hands in the frame.", f"He writes a letter at the table. {kamera}, eye-level."])
    assert [x.count("both working hands stay") for x in m] == [1, 0]


def test_kadraj_cumlesi_yuzun_dondugu_yeri_soyler():
    """"His eyes stay on ..." yazan 9 sahnenin 5'inde kişi yine kameraya baktı (31 Aralık)."""
    kadraj = k.KADRAJDA.format("the face and the shoulders")
    assert "the face, turned toward the beam, and the shoulders stay" in k.bakisli(kadraj, "He strikes the beam. His eyes stay on the beam.")
    assert "the face, turned toward the flame, and the shoulders stay" in k.bakisli(kadraj, "He leans in, his gaze fixed on the flame.")
    assert "the face, turned down toward the work, and both working hands stay" in k.bakisli(k.KADRAJDA.format("the face and both working hands"), "He sews. His eyes stay on what his hands are doing.")
    assert "the face, turned toward the work, and the shoulders stay" in k.bakisli(kadraj, "He tightens a bolt with a wrench. His eyes stay on what his hands are doing.")
    assert k.bakisli(kadraj, "She wipes the glass and looks at her own tired eyes in it.") == kadraj
    assert k.bakisli(kadraj, "He strikes the beam.") == kadraj and k.bakisli(kadraj, "His eyes stay on the camera.") == kadraj


@pytest.mark.parametrize("eylem, yuz", [
    ("He pushes the plank across the pit. His brow furrows, eyes fixed on the narrow gap ahead. A tracking shot follows him.", " His face stays turned toward the narrow gap from start to end."),
    ("She steadies the plank. Her eyes track the animal’s progress, muscles tensing.", " Her face stays turned toward the animal from start to end."),
    ("She heaves the sack onto the table, eyes on the flour.", " Her face stays turned toward the flour from start to end."),
    ("The man lifts the boy into his arms. His eyes stay on the boy. His smile widens.", " His face stays turned toward the boy from start to end."),
    ("The boy looks at the needle.", " The boy's face stays turned toward the needle from start to end."),
    ("He runs down the street.", ""), ("His eyes stay on the camera.", "")])
def test_kadraj_cumlesi_olmayan_sahnede_yuzun_yonu_ayri_cumledir(eylem, yuz):
    """Kamerası yürüyen sahnede yüzün yönü hiç yazılmıyordu: kalası uzatan adam üç saniye kameraya baktı (31 Aralık, bipddbg3)."""
    assert k.bakisli("", eylem) == yuz


def test_yerinde_durani_izleyen_kamera_kilitlenir(tmp_path):
    """"Tracking shot" yürüyen birini ister: kalası yerine iten adam ayağını çukurun üstüne attı (31 Aralık, bipddbg3). Gerçekten yürüyende kamera izlemeyi sürdürür."""
    iten, yuruyen = (f"{x} A three-quarter front tracking shot follows him." for x in ("He steadies the rough plank as he pushes it into place.", "He walks along the wall and pushes the plank into place."))
    m = _metinler(tmp_path, [iten, yuruyen])
    assert "locked on a tripod" in m[0] and "tracking" not in m[0]
    assert "locked on a tripod" not in m[1] and "tracking shot follows" in m[1]


def test_yerinde_calisana_yaklasan_kamera_kilitlenir(tmp_path):
    """Bot yerinde çalışana "gentle push-in, the whole face and both hands in the frame" yazar; model 1,2 saniyede boydan bele indi, başın üstü kesildi
    (1 Ocak, clbi6f7x). Yürüyende ve kadraj sözü olmayan yaklaşmada kamera yazıldığı gibi kalır."""
    kadraj = "Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame."
    egilen, diz, yuruyen = (f"{x} {kadraj}" for x in ("He lunges forward, both hands pressing the soaked cloth into the crack.", "He kneels beside the crate and ties the rope around it.",
                                                       "He walks along the dock toward the boat."))
    genis = "He stands by the crate and holds the rope. Wide full-body shot, slow push-in."
    m = _metinler(tmp_path, [egilen, diz, yuruyen, genis])
    assert all("Medium wide shot, eye-level, static camera locked on a tripod." in x and "push-in" not in x for x in m[:2])
    assert "The framing never changes: the face, turned toward the work, and both hands stay in view from start to end." in m[0]
    assert "The framing never changes" not in m[1]                    # diz çökenin başı aşağı iner
    assert kadraj in m[2] and "push-in" in m[3] and "locked on a tripod" not in m[2] + m[3]


def test_iki_kisi_ve_insan_olmayan_kahramanin_kadraji():
    ikili = f"{KENAN} Second character: Mira, a five-year-old girl in a red sweater. He hugs the girl. Close-up shot. Film look."
    tek = f"{KENAN} He runs. Wide shot. Film look."
    assert k.yakin_kalan([ikili, tek]) == {ikili: k.KADRAJDA.format("both faces")}
    tilki = [f"A ginger fox with a white chest and black legs. A snowy forest. {e} Film look." for e in ("It looks up. Close-up shot.", "It runs. Wide shot.")]
    assert k.yakin_kalan(tilki) == {tilki[0]: ""}


def test_yerinde_durup_aletle_vuranda_kamera_kilitlenir(tmp_path):
    vuran = "He swings the axe upward as he strikes the wooden beam. A tracking shot keeps pace with the action."
    m = _metinler(tmp_path, [vuran, "He runs across the attic and swings the axe at the door. A tracking shot keeps pace with the action.", "He runs. A tracking shot follows."])
    assert [k.KILIT in x.lower() for x in m] == [True, False, False] and "tracking" not in m[0] and "Blow after blow lands on the wooden beam" in m[0]


def test_yandaki_kisinin_yuzu_klip_metninde(tmp_path):
    olay = "Second character: Ali, a boy of nine wearing a cap. He mends the old net. Ali holds the lantern. Medium shot."
    m, tek = _metinler(tmp_path, [olay, "He mends the old net. Medium shot."])
    assert "The man's eyes stay on what his hands are doing." in m and "turned down toward the work" in m
    assert m.count("Ali's face stays turned toward the man's hands from start to end.") == 1 and m.count(k.MEKAN) == 1
    assert "Ali" not in tek
    ses = {"kisi": {"kim": "kahraman", "ses": "erkek_genc1", "ad": ""}, "soz": "Gel.", "satir": 0, "sira": 0, "ses": "a.wav"}
    assert "Ali's face stays" not in _metinler(tmp_path, [olay, "He sits."], konusma=[ses])[0]


def test_konusanin_yuzu_baska_yere_donmez(tmp_path):
    """Konuşanın nereye baktığını konuşma metni yazar; olaydaki bakış onunla çelişmesin."""
    ses = {"kisi": {"kim": "kahraman", "ses": "erkek_genc1", "ad": ""}, "soz": "Gel.", "satir": 0, "sira": 0, "ses": "a.wav"}
    olay = ["He whispers her name, eyes on the letter.", "He folds the shirt, eyes on the letter."]
    assert ["turned toward the letter" in x for x in _metinler(tmp_path, olay, konusma=[ses, None])] == [False, True]


def test_konusmayanin_klibinde_ses_yalniz_ortamdir(tmp_path):
    """Model görüntüyle birlikte ses de üretiyor; metin sesi anlatmayınca kişi konuşuyormuş gibi dudağını oynattı (b5t229ac, 2-5. saniye)."""
    olay = ["He opens the yellow crystal box.", "He whispers her name.", "He laughs.", "He sits beside the neighbour."]
    assert [k.SESSIZ in x for x in _metinler(tmp_path, olay)] == [True, False, False, True]
    ses = {"kisi": {"kim": "kahraman", "ses": "erkek_genc1", "ad": ""}, "soz": "Gel.", "satir": 0, "sira": 0, "ses": "a.wav"}
    konusan = _metinler(tmp_path, olay, konusma=[ses])[0]
    assert k.SESSIZ not in konusan and konusan.count("<AUDCAP>") == 1


@pytest.mark.parametrize("eylem, kumas", [
    ("He leans forward, both arms pressing the soaked cloth deep into the crack.", "soaked cloth"),
    ("He pulls the oars, the damp feather-covered soaked cloth shifting and revealing a kitten.", "damp feather-covered soaked cloth"),
    ("She presses a silver emergency blanket against the cracked glass.", "silver emergency blanket"),
    ("He trembles under the weight of the heavy fabric.", ""),
    ("She tears the white cloth and presses the cloth on the wound.", ""),
    ("He lays the cloth beside a second cloth.", ""),
    ("He lifts the heavy burlap sack.", ""), ("Both arms are wrapped around the rag doll.", ""), ("His red scarf flutters in the wind.", "")])
def test_elde_tutulan_kumas_tek_parca_kalir(tmp_path, eylem, kumas):
    """Çatlağa bastırılan tek bez klibin içinde ikiye, sonra üçe ayrıldı (1 Ocak, clbi6f7x)."""
    assert k.kati(eylem) == (k.TEK_PARCA.format(kumas) if kumas else "")
    m = _metinler(tmp_path, [eylem, "He walks along the wall."])
    assert ("stays one single piece" in m[0]) == bool(kumas) and "single piece" not in m[1]


@pytest.mark.parametrize("eylem, esya", [
    ("Water drips across the wet boards. Macro insert shot of the oil-slicked planks, eye-level, gentle push-in.", "the oil-slicked planks"),
    ("The brass bell swings hard and its clapper strikes the dented lip. Macro insert shot of the brass bell with a dent on its lip, eye-level.", "the brass bell"),
    ("Dust pours down. Macro insert shot of the round grey stone on ochre rock, eye-level.", "the round grey stone"),
    ("The plank cracks under the load. Macro insert shot of the oak plank, eye-level.", ""),
    ("Rain strikes the puddle. Macro insert shot of the puddle on grey paving stones, eye-level.", ""),
    ("Rain beats on the cloth. Macro insert shot of the red umbrella cloth, eye-level.", ""),
    ("He grips the oak plank. Close-up shot of the plank.", "")])
def test_ara_planda_sert_esya_bicimini_korur(tmp_path, eylem, esya):
    """Islak tahtanın yakın planında tahta su gibi aktı, üstünde yapraklar belirdi (31 Aralık, bvjcs0b9, 7,6. saniye)."""
    assert k.kati(eylem) == (k.KATI.format(esya) if esya else "")
    m = _metinler(tmp_path, [eylem, "He walks along the wall."])
    assert (k.KATI.format(esya or "the ") in m[0]) == bool(esya) and "The solid shape" not in m[1]
