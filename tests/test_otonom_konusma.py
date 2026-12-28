"""Konuşmalı sahne: kişi kendi sesiyle, kendi yüzü ekrandayken konuşur; konuşmasız işte hiçbir şey değişmez."""
import json
import os
import sys
import types
import wave
from pathlib import Path

import numpy as np
import pytest

KOK = Path(__file__).resolve().parents[1] / "video"
sys.path[:0] = [str(KOK), str(KOK / "runpod")]
import otonom_audio as oa  # noqa: E402
import otonom_kandinsky as k  # noqa: E402
import otonom_konusma as ko  # noqa: E402
import otonom_tts as t  # noqa: E402
import otonom_uretim as u  # noqa: E402

KAHRAMAN = {"kim": "kahraman", "ses": "kadin_genc1", "ad": ""}
KUCUK_AG = dict(in_text_dim=8, in_text_dim2=8, in_audio_dim=8, out_visual_dim=80, time_dim=16, model_dim=64, ff_dim=64, num_text_blocks=1,
                num_audio_blocks=1, num_visual_blocks=2, audio_inject_layers=(0,))
IKINCI = {"kim": "ikinci", "ses": "erkek_yasli1", "ad": "the old man"}


def _wav(yol, x, hiz=oa.SR):
    with wave.open(str(yol), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(hiz)
        f.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
    return str(yol)


@pytest.fixture
def sesler(tmp_path, monkeypatch):
    (tmp_path / "kisi").mkdir()
    for ad in ("kadin_genc1", "erkek_yasli1"):
        _wav(tmp_path / "kisi" / f"{ad}.wav", np.zeros(100))
    monkeypatch.setattr(ko, "KAYITLAR", tmp_path / "kisi")
    monkeypatch.setattr(ko, "SESLER", {"kadin_genc1": "Neredesin?", "erkek_yasli1": "Dur kızım.", "kayitsiz": "Yok."})


def test_kayitlarin_hepsi_yerinde_ve_yazili():
    for ad, soz in ko.SESLER.items():
        with wave.open(str(ko.KAYITLAR / f"{ad}.wav")) as f:
            assert 4 <= f.getnframes() / f.getframerate() <= 14 and f.getnchannels() == 1, ad
        assert len(soz) > 40 and soz[-1] in ".?!…", ad


@pytest.mark.parametrize("dosya", sorted([*ko.KAYITLAR.glob("*.wav"), *oa.ANLATICILAR.glob("*.wav")]), ids=lambda y: y.stem)
def test_kaydin_duraklari_sessiz_ve_sozun_hemen_ardinda_biter(dosya):
    """Model kaydı sürdürür: sonunda uzun sessizlik olan kayıtta ilk hece yutuluyor, duraklarında hışırtı olanda satırlar ayrılamıyordu."""
    x = oa._wav_oku(str(dosya))
    pen = oa.SR // 100
    guc = np.sqrt(np.mean(x[:len(x) // pen * pen].reshape(-1, pen).astype(np.float64) ** 2, axis=1) + 1e-14)
    db = 20 * np.log10(guc / np.percentile(guc, 99))
    sesli = np.flatnonzero(db > -30)
    assert len(db) - 1 - sesli[-1] <= 25 and db[-2:].max() < -45
    for a, b in zip(sesli[:-1], sesli[1:]):
        if b - a >= 20:                                     # 0,2 sn'den uzun durak
            assert np.median(db[a + 3:b - 3]) < -45, f"{a / 100} sn"


def test_taninmayan_kisi_anlaticiya_kalir(sesler):
    kisiler = ko.kisiler([KAHRAMAN, None, {**IKINCI, "ses": "kayitsiz"}, {**IKINCI, "kim": "ucuncu"}, "bozuk", {**IKINCI, "ad": " the  old man "}], 6)
    assert [bool(x) for x in kisiler] == [True, False, False, False, False, True] and kisiler[5]["ad"] == "the old man"
    assert ko.kisiler([KAHRAMAN], 2) == [None, None] and ko.kisiler(None, 1) == [None]       # sahne sayısı tutmuyorsa kimin konuştuğu bilinmez
    assert ko.kayit(None) is None and ko.kayit(kisiler[0]) == (str(ko.KAYITLAR / "kadin_genc1.wav"), "Neredesin?")


def test_klip_basina_konusan():
    assert [bool(x) for x in u.konusan_parcalar([KAHRAMAN, None, IKINCI], ["a", "b", "c"], 3, "/k")] == [True, False, True]
    uzun = u.konusan_parcalar([KAHRAMAN, IKINCI], ["a", "b"], 4, "/k")
    assert [(x["satir"], x["sira"]) for x in uzun] == [(0, 0), (0, 1), (1, 0), (1, 1)]                                 # uzun sahne iki klip sürer
    assert u.konusan_parcalar([KAHRAMAN, IKINCI], ["a", "b"], 1, "/k") == [None]                                       # tek klipte iki kişi
    assert u.konusan_parcalar([KAHRAMAN], [""], 1, "/k") == [None]


@pytest.mark.parametrize("sureler, video_sn", [([3, 3], 10), ([4.6, 3.5], 10), ([4.9, 4.8], 10), ([5.6, 5.2], 10), ([2, 6, 2], 15), ([4.5] * 6, 30)])
def test_kisi_yalniz_kendi_yuzu_ekrandayken_konusur(sureler, video_sn):
    n = len(sureler)
    sahne = [i * video_sn / n for i in range(n)]
    y = oa.yerlesim_hesapla(sahne, sureler, video_sn, [True] * n)
    d = [x / y.tempo for x in sureler]
    assert all(b >= s * y.uzatma + oa.KONUSAN_PAY - 1e-6 for b, s in zip(y.baslar, sahne))              # kesmeden önce başlamaz
    assert all(b + x <= b2 + 1e-6 for b, x, b2 in zip(y.baslar, d, y.baslar[1:]))                         # sözler üst üste binmez
    assert y.baslar[-1] + d[-1] + oa.SON_PAY <= y.sure + 1e-6
    if max(sureler) <= 5 / oa.MAKS_TEMPO:
        assert all(b + x <= s * y.uzatma + 1e-6 for b, x, s in zip(y.baslar, d, sahne[1:]))               # sonraki kişinin yüzüne taşmaz


def test_anlaticili_yerlesim_degismedi():
    r = np.random.default_rng(3)
    for _ in range(300):
        n = int(r.integers(1, 7))
        sahne, sureler = [5.0 * i for i in range(n)], list(r.uniform(1, 6.5, n))
        assert oa.yerlesim_hesapla(sahne, sureler, 5.0 * n) == oa.yerlesim_hesapla(sahne, sureler, 5.0 * n, [False] * n)


@pytest.mark.parametrize("sira", [0, 1])
@pytest.mark.parametrize("tempo, uzatma", [(1.0, 1.0), (1.12, 1.0), (1.12, 1.06)])
def test_dudagi_suren_ses_bitmis_videoyla_ayni_anda(tmp_path, tempo, uzatma, sira):
    """Vuruşu duyan kare, kurgudan sonra (uzatma kat yavaş) miksteki vuruşla aynı ana düşer; önceki kişinin sözü klibe karışmaz."""
    an = 1.5 + 5 * sira
    x = np.zeros(int(9 * oa.SR))
    x[int(an * oa.SR):int((an + .02) * oa.SR)] = 0.9
    onceki = _wav(tmp_path / "0.wav", np.full(int(4 * oa.SR), 0.5))
    satirlar = [(0, onceki, 4.0), (1, _wav(tmp_path / "1.wav", x), 9.0)]
    yer = oa.Yerlesim([0.6, 5.4], tempo, uzatma, 0.0, 15 * uzatma)
    ses = ko.klip_sesi(satirlar, yer, 1, 5.0, sira)
    vurus = np.flatnonzero(np.abs(ses) > 0.4)
    kare = vurus[0] / ko.SES_HIZI * ko.MODEL_FPS + sira * ko.KARE               # satırın çiziminde kaçıncı kare
    assert abs((5.0 + kare / ko.FPS) * uzatma - (5.4 + an / tempo)) < 0.03 and len(vurus) < 0.05 * ko.SES_HIZI
    assert len(ses) == ko.KARE / ko.MODEL_FPS * ko.SES_HIZI and abs(np.abs(ses).max() - 0.8) < 1e-3


def _parca(tmp_path, no, sira=0, kare="k.png", ses=True):
    if ses:
        ko.klip_sesi_yaz(np.zeros(ko.KARE * ko.SES_HIZI // ko.MODEL_FPS, np.float32), str(tmp_path / f"s{no}.wav"))
    return {"metin": "m", "kare": kare, "son": None, "tohum": no, "yol": str(tmp_path / f"p{no}.mp4"), "ses": str(tmp_path / f"s{no}.wav"),
            "sira": sira, "anlatim": "She speaks."}


def test_s2v_yalniz_cizebilecegini_cizer(tmp_path):
    suskun = {"metin": "m", "kare": "k.png", "son": None, "tohum": 0, "yol": str(tmp_path / "x.mp4")}
    a, b, c = _parca(tmp_path, 1), _parca(tmp_path, 2, 0), _parca(tmp_path, 3, 1, None)
    assert ko.gruplar([suskun, a, b, c]) == [[a], [b, c]]                           # uzun sahnenin iki parçası tek çizim
    Path(a["yol"]).touch()
    Path(b["yol"]).touch()
    assert ko.gruplar([a, b, c]) == [[b, c]]                                         # yarım kalan sahne baştan, biten sahne hiç
    assert ko.gruplar([_parca(tmp_path, 4, ses=False)]) == []                        # sözü okunmadı
    assert ko.gruplar([_parca(tmp_path, 5, kare=None)]) == [] == ko.gruplar([_parca(tmp_path, 6), _parca(tmp_path, 7, 1)])     # sahne söz ortasında değişti


@pytest.mark.parametrize("kurulum, dusen, beklenen, uyari", [
    ((0, "hazır"), (), ["buyuk"], 0),
    ((0, "hazır"), ("buyuk",), ["buyuk", "kucuk"], 1),
    ((0, "hazır"), ("buyuk", "kucuk"), ["buyuk", "kucuk"], 3),
    ((0, "büyük model yok (12 GB boş, 60 GB gerekli)"), (), ["kucuk"], 0),
    ((1, "diskte yer yok"), (), [], 2)])
def test_model_duserse_kucugu_o_da_duserse_kandinsky_cizer(tmp_path, kurulum, dusen, beklenen, uyari):
    isler, denenen, notlar = [_parca(tmp_path, 1), {"yol": str(tmp_path / "suskun.mp4")}], [], []

    def calistir(cmd, *_):
        if cmd[0] == "bash":
            return kurulum
        boy = cmd[cmd.index("--boy") + 1]
        denenen.append(boy)
        if boy in dusen:
            return 1, "CUDA out of memory"
        Path(isler[0]["yol"]).touch()
        return 0, "x\n[otonom_konusma] ÖZET: büyük model, 1 sahne"
    ko.uret(isler, "liste.json", "bitti", calistir, notlar)
    assert denenen == beklenen and sum("UYARI" in n for n in notlar) == uyari
    assert any("dudağı söze tam uymuyor" in n for n in notlar) != os.path.isfile(isler[0]["yol"])


def test_konusmasiz_parcalar_ayni_kalir(tmp_path, sesler):
    from PIL import Image
    kareler = []
    for i in range(3):
        Image.new("RGB", (72, 128), (i * 40, 0, 0)).save(tmp_path / f"k{i}.png")
        kareler.append(str(tmp_path / f"k{i}.png"))
    (tmp_path / "kareler.json").write_text(json.dumps({"kareler": kareler}), encoding="utf-8")
    stil = "Cinematic film still, soft light."
    prompt = " ||| ".join(f"A woman in a red coat. An old harbor at dusk. She {x}. Close-up. {stil}" for x in ("waits", "turns around", "smiles"))
    yap = lambda konusma=(): k.isler_yap(prompt, 3, str(tmp_path / "kareler.json"), 5, "is", str(tmp_path), konusma)  # noqa: E731
    sade = yap()
    assert sade == yap([None] * 3) and not any("ses" in i for i in sade)
    konusma = u.konusan_parcalar(ko.kisiler([KAHRAMAN, None, IKINCI], 3), ["Kimsin?", "a", "Benim."], 3, str(tmp_path))
    isler = yap(konusma)
    assert [i.get("sira") for i in isler] == [0, None, 0] and isler[1]["metin"] == sade[1]["metin"]
    assert "<S>Kimsin?<E>" in isler[0]["metin"] and "Kimsin" not in isler[0]["anlatim"]                  # söz S2V'nin metnine girmez
    assert "The woman speaks" in isler[0]["anlatim"] and "The old man speaks" in isler[2]["anlatim"] and "She turns around" not in isler[0]["anlatim"]
    baska = yap(u.konusan_parcalar(ko.kisiler([{**KAHRAMAN, "ses": "erkek_yasli1"}, None, IKINCI], 3), ["Kimsin?", "a", "Benim."], 3, str(tmp_path)))
    assert baska[0]["yol"] != isler[0]["yol"]                                       # sesi değişen kişi eski dudakla kalmaz


def test_sigmayan_bloklar_bellekte_bekler():
    torch = pytest.importorskip("torch")
    ag = torch.nn.ModuleDict({"visual_transformer_blocks": torch.nn.ModuleList([torch.nn.Linear(1, 1)] * 60), "out_layer": torch.nn.Linear(1, 1)})
    gb = 2 ** 30
    harita = ko.cihaz_haritasi(ag, 43 * gb, 37 * gb)
    bekleyen = [ad for ad, yer in harita.items() if yer == "cpu"]
    assert bekleyen == [f"visual_transformer_blocks.{i}" for i in range(51, 60)] and harita["out_layer"] == "cuda"
    assert set(ko.cihaz_haritasi(ag, 5 * gb, 37 * gb).values()) == {"cuda"}


def test_s2v_cizimi_uctan_uca_kucuk_agla(tmp_path, monkeypatch):
    """Modelin gerçek kodu küçücük ağlarla: iki parçalı sahne tek çizimden kesilir, dosyalar Kandinsky 6'nınkiyle aynı biçimdedir ve
    yarıda kalan iş çizilmiş gizliyi yeniden çizmez."""
    pytest.importorskip("diffusers", minversion="0.43.0")
    import torch
    from diffusers import AutoencoderKLHunyuanVideo, KandinskyS2VTransformer3DModel, PiflowScheduler
    from PIL import Image

    vae = AutoencoderKLHunyuanVideo(block_out_channels=(8, 8, 8, 8), layers_per_block=1, norm_num_groups=2, latent_channels=16)
    agin = KandinskyS2VTransformer3DModel(**KUCUK_AG)
    monkeypatch.setattr(ko, "_al", lambda sinif, alt, *_, **__: vae if alt == "vae" else PiflowScheduler(shift=10.0, n_grid=5, num_policy_substeps=8))
    monkeypatch.setattr(ko, "KISA", 128)
    monkeypatch.setattr(ko, "UZUN", 192)
    Image.new("RGB", (128, 192), (120, 90, 60)).save(tmp_path / "k.png")
    kare, cizilen = str(tmp_path / "k.png"), []
    isler = [_parca(tmp_path, 1, 0, kare), _parca(tmp_path, 2, 1, None), _parca(tmp_path, 3, 0, kare)]

    def girdi(gruplar):
        cizilen.append(len(gruplar))
        c = agin.config
        return [{"prompt_embeds": torch.zeros(7, c.in_text_dim), "pooled_prompt_embeds": torch.zeros(1, c.in_text_dim2),
                 "audio_embeds": torch.zeros(ko.KARE * len(g), c.in_audio_dim), "num_chunks": len(g), "num_inference_steps": 2,
                 "generator": torch.Generator().manual_seed(1), "reference_latents": torch.zeros(1, 24, 16, 16)} for g in gruplar]
    monkeypatch.setattr(ko, "PARCA_EN_COK", 0)
    with pytest.raises(RuntimeError, match="küçük modele bırakıldı"):               # yavaş büyük model ilk sahneden sonra bırakır
        ko.ciz(isler, True, girdi, lambda _: agin, "cpu")
    ozet = ko.ciz(isler, False, girdi, lambda _: agin, "cpu")
    assert "2 sahne" in ozet and cizilen == [2, 1]                                  # biten sahne yeniden çizilmez
    for i in isler:
        r = json.loads(__import__("subprocess").run(["ffprobe", "-v", "error", "-count_frames", "-show_entries", "stream=nb_read_frames,r_frame_rate,width",
                                                     "-of", "json", i["yol"]], capture_output=True, check=True).stdout)["streams"][0]
        assert (int(r["nb_read_frames"]), r["r_frame_rate"]) == (ko.PARCA_KARE, "24/1") and Image.open(i["yol"] + ".son.png").size == (128, 192)
    assert not list(tmp_path.glob("*.gizli.pt*")) and ko.ciz(isler, False, girdi, lambda _: agin, "cpu") == "konuşan parçalar hazırdı"


def test_her_kisi_kendi_kaydiyla_tek_nefeste_okunur(tmp_path, monkeypatch):
    pytest.importorskip("soundfile")
    cagri = []

    class Model:
        tts_model = types.SimpleNamespace(sample_rate=16000)

    monkeypatch.setitem(sys.modules, "voxcpm", types.SimpleNamespace(VoxCPM=types.SimpleNamespace(from_pretrained=lambda **_: Model())))
    monkeypatch.setattr(t, "anlat", lambda uret, metinler, sr, *_: (uret(metinler[0]), cagri.append(metinler), ([np.full(sr, 0.1)] * len(metinler), []))[-1])
    monkeypatch.setattr(t, "_uret_vox", lambda model, m, onceki, *_: cagri.append(onceki))
    satirlar = [{"metin": m, "out": str(tmp_path / f"{i}.wav")} for i, m in enumerate(["Bir.", "İki.", "Üç.", "Dört."])]
    for i, kisi in ((1, "kadin"), (3, "kadin"), (2, "erkek")):
        satirlar[i] |= {"kayit": f"{kisi}.wav", "kayit_sozu": kisi}
    s = t.uret({"motor": "voxcpm2", "tohum": 1, "kayit": "anlatici.wav", "kayit_sozu": "anlatıcı", "satirlar": satirlar})
    assert cagri == [("anlatici.wav", "anlatıcı"), ["Bir."], ("kadin.wav", "kadin"), ["İki.", "Dört."], ("erkek.wav", "erkek"), ["Üç."]]
    assert len(s["sureler"]) == 4 and all((tmp_path / f"{i}.wav").exists() for i in range(4))


def test_kisili_okuma_yeniden_kullanilir(tmp_path, monkeypatch):
    """Dudaklar bir okumaya göre çizildi: iş yarıda kalıp yeniden başlarsa aynı söz başka zamanlamayla okunmasın."""
    monkeypatch.setattr(oa, "VOXCPM_PY", sys.executable)
    sayac = []

    def calistir(cmd, *_):
        is_ = json.loads(Path(cmd[cmd.index("--is") + 1]).read_text(encoding="utf-8"))
        sayac.append(is_)
        for s in is_["satirlar"]:
            Path(s["out"]).write_bytes(b"x")
        Path(cmd[cmd.index("--sonuc") + 1]).write_text(json.dumps({"sureler": [2.0] * len(is_["satirlar"]), "uyarilar": []}))
        return 0, ""

    def oku(metin, kayitlar):
        return oa.seslendirme_hazirla(["Anlatıcı.", metin], "korku", "voxcpm2", str(tmp_path), calistir, 1, kayitlar)
    kayit = [None, ("a.wav", "söz")]
    ilk = oku("Kimsin?", kayit)
    assert [("kayit" in s, s.get("kayit_sozu")) for s in sayac[0]["satirlar"]] == [(False, None), (True, "söz")]
    assert oku("Kimsin?", kayit) == ilk and len(sayac) == 1 and "1 satırı ekrandaki kişiler söylüyor" in ilk[1][0]
    oku("Sen kimsin?", kayit)
    assert len(sayac) == 2                              # söz değiştiyse yeniden okunur
    oku("Sen kimsin?", ())
    oku("Sen kimsin?", ())
    assert len(sayac) == 4 and "kayit" not in sayac[3]["satirlar"][1]            # anlatıcılı iş eskisi gibi her seferinde okunur


@pytest.mark.skipif(not __import__("shutil").which("ffmpeg"), reason="ffmpeg yok")
def test_uctan_uca_konusan_sahne_sesi_okunduktan_sonra_cizilir(tmp_path, monkeypatch, sesler):
    """Kahramanın sahnesini S2V, ikincinin çizilemeyen sahnesini Kandinsky 6 çizer; dudağı süren ses çizimden önce yazılır ve ara plan
    konuşan yüzün üstüne girmez."""
    import subprocess
    from PIL import Image
    monkeypatch.setenv("MERT_VIDEO_MODEL", "kandinsky")
    for ad, deger in (("CIKTI", str(tmp_path)), ("GPU_PYTHONLARI", ()), ("hedef_boyut", lambda *_: (144, 256)), ("_paralel_ses_olur", lambda: True),
                      ("renk_esitle", lambda *_: None)):
        monkeypatch.setattr(u, ad, deger)
    monkeypatch.setattr(oa, "VOXCPM_PY", sys.executable)
    monkeypatch.setattr(k, "hazir", lambda: True)
    Image.new("RGB", (72, 128), (90, 60, 40)).save(tmp_path / "k.png")
    (tmp_path / "kareler.json").write_text(json.dumps({"kareler": [str(tmp_path / "k.png")] * 4}))
    monkeypatch.setattr(u, "sahne_kareleri", lambda *_: str(tmp_path / "kareler.json"))
    cizen = {}

    def calistir(cmd, zaman, ortam=None):
        ad = os.path.basename(cmd[1]) if len(cmd) > 1 else ""
        if ad == "otonom_tts.py":
            is_ = json.loads(Path(cmd[cmd.index("--is") + 1]).read_text())
            assert [os.path.basename(s.get("kayit", "")) for s in is_["satirlar"]] == ["kadin_genc1.wav", "", "erkek_yasli1.wav"]
            for s in is_["satirlar"]:
                subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "sine=f=180:d=3", s["out"]], check=True)
            Path(cmd[cmd.index("--sonuc") + 1]).write_text(json.dumps({"sureler": [3, 3, 3], "uyarilar": []}))
            return 0, "ok"
        if ad == "konusma_kurulum.sh":
            return 0, "hazır"
        if ad in ("otonom_konusma.py", "otonom_kandinsky.py"):
            bitti = cmd[cmd.index("--ses-bitti") + 1]
            for _ in range(2000):
                os.path.exists(bitti) or k.time.sleep(.01)
            for no, i in enumerate(json.loads(Path(cmd[cmd.index("--isler") + 1]).read_text())):
                if os.path.isfile(i["yol"]) or (ad == "otonom_konusma.py" and no):
                    continue
                if i.get("ses"):
                    assert os.path.exists(bitti) and np.abs(ko._oku(i["ses"])).max() > .7
                kareler = np.zeros((120, 128, 72, 3), np.uint8) + np.arange(120, dtype=np.uint8)[:, None, None, None]
                u.render.video_yaz(kareler, i["yol"], 24)
                cizen[no] = ad
            return 0, "ÖZET: tamam"
        if ad.endswith("_kurulum.sh"):
            return 1, "yok"
        p = subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, **(ortam or {})})
        return p.returncode, (p.stdout + p.stderr)[-700:]
    monkeypatch.setattr(k.time, "sleep", lambda sn, uyu=k.time.sleep: uyu(min(sn, .01)))
    sahne = [f"A woman in a red coat. An old harbor at dusk. She {x}. Close-up. Cinematic film still." for x in ("waits", "turns around", "smiles")]
    s = u.uret_video("7", " ||| ".join(sahne), "Kimsin sen? ||| Adam sustu. ||| Dur kızım.", 15, "720p60", "voxcpm2", True, "Liman", sys.executable, calistir,
                     lambda _: None, konusanlar=[KAHRAMAN, None, IKINCI])
    assert s["yol"] and s["ses_ok"], s["notlar"]
    assert cizen == {0: "otonom_konusma.py", 1: "otonom_kandinsky.py", 2: "otonom_kandinsky.py"}
    assert any("1 konuşan parçayı Kandinsky 6 çizdi" in n for n in s["notlar"]), s["notlar"]
    assert not any("sesi hazırlanamadı" in n or "tanınmadı" in n for n in s["notlar"])
