"""Ses profilleri (ince/kalın, akıcı, huzurlu, ASMR): varsayılan VoxCPM2 yolu BİREBİR aynı kalır,
profil yalnız referans + stil + cfg/adım/ara düğmelerini değiştirir; ASMR son işlemi seviyeyi korur.

GPU/VoxCPM gerekmez: voxcpm ve soundfile sahte modülle değiştirilir (CI'da yalnız numpy var)."""
import importlib
import json
import os
import subprocess
import sys
import types
from pathlib import Path

import numpy as np
import pytest

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"
SR = 48000


@pytest.fixture
def sp(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD))
    sys.modules.pop("ses_profilleri", None)
    return importlib.import_module("ses_profilleri")


# --------------------------------------------------------------------------- sahte soundfile / voxcpm
class SahteSF(types.ModuleType):
    """Dosyaya gerçekten yazar (isfile/mtime çalışsın), diziyi bellekte tutar."""

    def __init__(self):
        super().__init__("soundfile")
        self.depo = {}

    def write(self, yol, y, sr):
        # Veri dosyanın içine yazılır: os.replace ile taşınan (atomik yazım) dosya da okunabilsin
        y = np.asarray(y, dtype=np.float32)
        with open(yol, "wb") as f:
            np.save(f, np.concatenate([[float(sr)], y]).astype(np.float64))
        self.depo[os.path.abspath(yol)] = (y, sr)

    def read(self, yol, dtype="float32", always_2d=False):
        with open(yol, "rb") as f:
            v = np.load(f)
        return v[1:].astype(np.float32), int(v[0])


def _konusma_benzeri(sure=3.0, f0=120.0, sr=SR, tohum=0):
    """Harmonik + tiz gürültü (sibilan) + hece zarfı: gerçek konuşmaya yakın spektrum."""
    rng = np.random.default_rng(tohum)
    t = np.arange(int(sure * sr)) / sr
    x = sum(np.sin(2 * np.pi * f0 * k * t) / k for k in range(1, 15))
    sib = rng.standard_normal(len(t))
    sib = np.convolve(sib, [1, -1], mode="same")       # tize kayık gürültü
    zarf = 0.5 * (1 + np.sin(2 * np.pi * 4 * t))       # 4 Hz hece ritmi
    y = 0.25 * x * zarf + 0.05 * sib * (zarf > 1.2) + 0.05 * sib * (np.sin(2 * np.pi * 1.3 * t) > 0.8)
    return (y / np.max(np.abs(y)) * 0.8).astype(np.float32)


# --------------------------------------------------------------------------- profil tanımları
def test_istenen_tum_ses_turleri_tanimli(sp):
    ad = set(sp.PROFILLER)
    # Mert: ince ses, kalın ses, akıcı kadın, ince erkek, sakin/huzurlu ASMR
    assert {"ince_erkek", "kalin_erkek", "ince_kadin", "kalin_kadin", "akici_kadin",
            "asmr_kadin", "asmr_erkek", "huzurlu_kadin", "huzurlu_erkek"} <= ad
    for p in sp.PROFILLER.values():
        assert p.taban in ("erkek", "kadin") and p.yontem in sp.YONTEMLER
        assert abs(p.perde) <= sp.PERDE_SINIR, "faz-vokoder izi klona taşınmasın"
        assert p.cfg is None or 1.5 <= p.cfg <= 2.5, "tts.py yardımı: 2.5+ önerilmez"
        assert p.stil and p.tasarim
    assert sp.PROFILLER["ince_erkek"].perde > 0 > sp.PROFILLER["kalin_erkek"].perde
    assert sp.PROFILLER["ince_kadin"].perde > 0 > sp.PROFILLER["kalin_kadin"].perde
    assert sp.PROFILLER["asmr_kadin"].dsp == "asmr" and sp.PROFILLER["asmr_kadin"].stil_kilit


def test_enerjik_komedi_profilleri(sp):
    """Faz K M6: komedi/Shorts için canlı-tempolu profil: normal profillerden daha ifadeli (cfg) ve daha sıkı tempo (ara)."""
    for ad, taban in (("enerjik_erkek", "erkek"), ("enerjik_kadin", "kadin")):
        p = sp.PROFILLER[ad]
        assert p.taban == taban and p.dsp is None and not p.stil_kilit   # duygu stili eklenebilir, ASMR DSP yok
        assert "energetic" in p.stil and "comedic" in p.stil
        assert p.cfg == 2.2 and p.ara == 0.15
        assert p.cfg > sp.PROFILLER["akici_" + taban].cfg and p.ara < sp.PROFILLER["akici_" + taban].ara
        assert sp.profil_al(ad) is p and sp.profil_al(ad.upper()) is p


def test_profil_adi_normallesir_ve_bilinmeyen_sessiz_dusmez(sp):
    assert sp.profil_al(None) is None and sp.profil_al("") is None and sp.profil_al("yok") is None
    assert sp.profil_al("Akıcı Kadın").ad == "akici_kadin"
    assert sp.profil_al("ince-erkek").ad == "ince_erkek"
    with pytest.raises(ValueError, match="bilinmeyen ses profili"):
        sp.profil_al("robot")


def test_stil_birlestirme(sp):
    akici = sp.PROFILLER["akici_kadin"]
    assert sp.stil_birlestir(akici, None) == akici.stil
    assert sp.stil_birlestir(akici, "warm voice") == akici.stil + ", warm voice"
    asmr = sp.PROFILLER["asmr_kadin"]
    assert sp.stil_birlestir(asmr, "tense, angry and forceful voice") == asmr.stil   # kilitli


# --------------------------------------------------------------------------- referans
def test_perde_sifirsa_taban_dosya_aynen(sp, tmp_path):
    (tmp_path / "kadin.wav").write_bytes(b"x")
    assert sp.ref_referansi(sp.PROFILLER["akici_kadin"], str(tmp_path)) == str(tmp_path / "kadin.wav")


def test_perde_kaydirma_onbellekli_ve_atomik(sp, tmp_path, monkeypatch):
    sf = SahteSF()
    monkeypatch.setitem(sys.modules, "soundfile", sf)
    taban = tmp_path / "erkek.wav"
    sf.write(str(taban), _konusma_benzeri(sr=16000), 16000)
    cagri = []

    def kaydir(y, sr, n):
        cagri.append(n)
        return y * 0.5

    p = sp.PROFILLER["kalin_erkek"]
    yol = sp.ref_referansi(p, str(tmp_path), kaydirici=kaydir)
    assert yol == str(tmp_path / "profiller" / "kalin_erkek.wav") and cagri == [p.perde]
    assert not list((tmp_path / "profiller").glob("*.tmp*"))
    assert sp.ref_referansi(p, str(tmp_path), kaydirici=kaydir) == yol and len(cagri) == 1   # önbellek
    os.utime(taban, (os.path.getmtime(yol) + 10,) * 2)                                     # taban yenilendi
    sp.ref_referansi(p, str(tmp_path), kaydirici=kaydir)
    assert len(cagri) == 2


def test_taban_yoksa_acik_hata(sp, tmp_path):
    with pytest.raises(FileNotFoundError, match="taban referansı yok"):
        sp.ref_referansi(sp.PROFILLER["ince_erkek"], str(tmp_path))


def test_gercek_perde_kaydirma_f0_yonu(sp):
    pytest.importorskip("librosa")
    y = _konusma_benzeri(sure=2.0, f0=120.0, sr=16000)
    ince = sp.perde_kaydir(y, 16000, 2.5)
    kalin = sp.perde_kaydir(y, 16000, -2.5)
    f_ince, f0, f_kalin = (sp._f0_medyan(v.astype(np.float64), 16000) for v in (ince, y, kalin))
    assert f_kalin < f0 < f_ince
    assert abs(f_ince / f0 - 2 ** (2.5 / 12)) < 0.05
    rms = lambda v: np.sqrt(np.mean(v.astype(np.float64) ** 2))  # noqa: E731
    assert abs(20 * np.log10(rms(ince) / rms(y))) < 0.5          # seviye korunur
    with pytest.raises(ValueError):
        sp.perde_kaydir(y, 16000, 6)


class SahteModel:
    def __init__(self, sure=6.0):
        self.cagri = []
        self.sure = sure

    def generate(self, text, cfg_value=2.0, inference_timesteps=10, retry_badcase=True,
                 reference_wav_path=None, prompt_wav_path=None, prompt_text=None, denoise=False):
        self.cagri.append(dict(text=text, ref=reference_wav_path, prompt_text=prompt_text,
                               cfg=cfg_value, adim=inference_timesteps))
        return _konusma_benzeri(sure=self.sure)


def test_tasarim_referansi_bir_kez_kilitlenir_seed_desteksizse_atilir(sp, tmp_path, monkeypatch):
    sf = SahteSF()
    monkeypatch.setitem(sys.modules, "soundfile", sf)
    m = SahteModel()
    p = sp.PROFILLER["ince_erkek"]
    yol = sp.tasarim_referansi_uret(m, p, str(tmp_path), SR)
    assert m.cagri[0]["text"].startswith(f"({p.tasarim})") and m.cagri[0]["ref"] is None
    assert sp.tasarim_metni(yol) == sp.TASARIM_METNI
    sp.tasarim_referansi_uret(m, p, str(tmp_path), SR)
    assert len(m.cagri) == 1                                    # ikinci çağrı diskteki kilidi kullanır


def test_gecersiz_tasarim_kilitlenmez(sp, tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "soundfile", SahteSF())
    with pytest.raises(sp.TasarimReddedildi, match="süre 1.0 sn"):
        sp.tasarim_referansi_uret(SahteModel(sure=1.0), sp.PROFILLER["ince_erkek"], str(tmp_path), SR)
    assert not os.path.exists(sp.tasarim_yolu(sp.PROFILLER["ince_erkek"], str(tmp_path)))


# --------------------------------------------------------------------------- ölçüm + ASMR
def test_lufs_bs1770_referans_degeri(sp):
    t = np.arange(SR * 3) / SR
    sinus = np.sin(2 * np.pi * 997 * t)                         # BS.1770: 0 dBFS 997 Hz sinüs = -3.01 LUFS
    assert abs(sp.yukseklik_lufs(sinus, SR) + 3.01) < 0.1
    assert abs(sp.yukseklik_lufs(0.1 * sinus, SR) + 23.01) < 0.1


def test_asmr_seviye_korur_sibilani_yumusatir_kirpmaz(sp):
    x = _konusma_benzeri(sure=4.0)
    y = sp.asmr_isle(x, SR)
    o, s = sp.olc(x, SR), sp.olc(y, SR)
    assert y.dtype == np.float32 and len(y) == len(x) and np.all(np.isfinite(y))
    assert abs(s["lufs"] - o["lufs"]) < 0.5                     # aşağı akış miksi aynı seviyeyi görür
    assert s["tepe_dbfs"] <= -0.4 and s["kirpilma_orani"] == 0
    assert s["tiz_orani_5k"] < o["tiz_orani_5k"]                # sert 'sss' yumuşadı
    assert abs(s["f0_medyan_hz"] - o["f0_medyan_hz"]) < 3       # perde/tını değişmedi


def test_asmr_sessiz_ve_kisa_girdide_patlamaz(sp):
    assert not np.any(sp.asmr_isle(np.zeros(SR, dtype=np.float32), SR))
    assert len(sp.asmr_isle(np.ones(100, dtype=np.float32) * 0.1, SR)) == 100


def test_son_islem_profilsiz_ve_dspsiz_dokunmaz(sp):
    x = _konusma_benzeri(sure=1.0)
    assert sp.son_islem(None, x, SR) is x
    assert sp.son_islem(sp.PROFILLER["kalin_erkek"], x, SR) is x


# --------------------------------------------------------------------------- tts.py entegrasyonu
@pytest.fixture
def tts(monkeypatch, tmp_path):
    """tts.py'yi sahte voxcpm + soundfile ile yükler; generate çağrılarını kaydeder."""
    monkeypatch.syspath_prepend(str(RUNPOD))
    sesler = tmp_path / "sesler"
    sesler.mkdir()
    monkeypatch.setenv("SES_KLASORU", str(sesler))
    sf = SahteSF()
    monkeypatch.setitem(sys.modules, "soundfile", sf)
    model = SahteModel(sure=4.0)
    model.tts_model = types.SimpleNamespace(sample_rate=SR)
    vox = types.ModuleType("voxcpm")
    vox.VoxCPM = types.SimpleNamespace(from_pretrained=lambda **k: model)
    monkeypatch.setitem(sys.modules, "voxcpm", vox)
    for m in ("tts", "ses_profilleri"):
        sys.modules.pop(m, None)
    t = importlib.import_module("tts")
    for ad in ("erkek", "kadin"):
        sf.write(str(sesler / f"{ad}.wav"), _konusma_benzeri(sr=16000), 16000)
    t.sesler, t.model, t.sf = sesler, model, sf

    def calistir(*arg):
        monkeypatch.setattr(sys, "argv", ["tts.py", "--motor", "voxcpm2", "--text", "Merhaba dünya.",
                                          "--out", str(tmp_path / "o.wav"), *arg])
        model.cagri.clear()
        t.main()
        return model.cagri, sf.depo[os.path.abspath(tmp_path / "o.wav")]
    t.calistir = calistir
    return t


def test_profilsiz_yol_birebir_ayni(tts):
    """REGRESYON KİLİDİ: profil verilmeyince generate argümanları bugünküyle aynı (ref, cfg 2.0, adım 10)."""
    cagri, (wav, sr) = tts.calistir("--ses", "erkek", "--stil", "calm voice")
    assert cagri == [dict(text="(calm voice)Merhaba dünya.", ref=str(tts.sesler / "erkek.wav"),
                          prompt_text=None, cfg=2.0, adim=10)]
    assert sr == SR and np.max(np.abs(wav)) <= 0.95 + 1e-6


def test_profil_referans_stil_ve_ayarlari_uygular(tts):
    cagri, _ = tts.calistir("--profil", "akici_kadin", "--stil", "warm voice")
    p = tts.sp.PROFILLER["akici_kadin"]
    assert cagri[0]["ref"] == str(tts.sesler / "kadin.wav")
    assert cagri[0]["text"] == f"({p.stil}, warm voice)Merhaba dünya." and cagri[0]["cfg"] == 1.8


def test_kullanici_cfg_profil_cfgsini_ezer(tts):
    cagri, _ = tts.calistir("--profil", "asmr_erkek", "--cfg", "2.2", "--adim", "14")
    assert cagri[0]["cfg"] == 2.2 and cagri[0]["adim"] == 14


def test_profil_voice_referansinin_yerine_gecer(tts, capsys):
    cagri, _ = tts.calistir("--profil", "akici_erkek", "--ses", "kadin")
    assert cagri[0]["ref"] == str(tts.sesler / "erkek.wav")
    assert "yok sayılıyor" in capsys.readouterr().err


def test_tasarim_yontemi_ilk_calismada_kilitler_sonra_tam_klon(tts):
    cagri, _ = tts.calistir("--profil", "ince_erkek", "--profil-yontem", "tasarim")
    p = tts.sp.PROFILLER["ince_erkek"]
    kilit = str(tts.sesler / "profiller" / "ince_erkek_tasarim.wav")
    assert cagri[0]["text"].startswith(f"({p.tasarim})") and cagri[0]["ref"] is None   # tasarım üretimi
    assert cagri[1]["ref"] == kilit and cagri[1]["prompt_text"] == tts.sp.TASARIM_METNI
    cagri, _ = tts.calistir("--profil", "ince_erkek", "--profil-yontem", "tasarim")
    assert len(cagri) == 1 and cagri[0]["ref"] == kilit                                 # ikinci kez üretmez


def test_asmr_profili_son_islemi_uygular_digerleri_uygulamaz(tts, monkeypatch):
    cagrilan = []
    gercek = tts.sp.son_islem
    monkeypatch.setattr(tts.sp, "son_islem", lambda p, w, sr: cagrilan.append(p.ad) or gercek(p, w, sr))
    tts.calistir("--profil", "asmr_kadin")
    tts.calistir("--profil", "akici_erkek", "--profil-yontem", "tasarim")
    tts.calistir("--ses", "kadin")
    assert cagrilan == ["asmr_kadin"]


def test_bilinmeyen_profil_ve_ref_cakismasi_argparse_hatasi(tts):
    with pytest.raises(SystemExit):
        tts.calistir("--profil", "robot")
    with pytest.raises(SystemExit):
        tts.calistir("--profil", "asmr_kadin", "--ref", "kayit.m4a")


def test_ses_profilleri_yoksa_varsayilan_tts_calisir(monkeypatch, tmp_path):
    """Eski kopya düzeni (kardeş modül kopyalanmamış): tts.py import'ta çökmemeli."""
    kopya = tmp_path / "kopya"
    kopya.mkdir()
    (kopya / "tts.py").write_text((RUNPOD / "tts.py").read_text(encoding="utf-8"), encoding="utf-8")
    r = subprocess.run([sys.executable, "-I", str(kopya / "tts.py"), "--help"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "ses_profilleri.py yok" in r.stdout


# --------------------------------------------------------------------------- workers._tts_worker
@pytest.fixture
def w(monkeypatch, tmp_path):
    pytest.importorskip("torch")
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("workers", "config", "state", "model_loader"):
        sys.modules.pop(m, None)
    workers = importlib.import_module("workers")
    vox = tmp_path / "voxpy"
    vox.write_text("")
    monkeypatch.setattr(workers.config, "VOXCPM_PYTHON", str(vox))
    return workers


def test_worker_profilsiz_komut_degismedi_profilde_ses_yerine_profil(w, monkeypatch, tmp_path):
    cagrilar = []
    out = tmp_path / "o.wav"
    ref = tmp_path / "erkek.wav"
    ref.write_bytes(b"x")

    def run(cmd, **k):
        cagrilar.append(cmd)
        out.write_bytes(b"RIFF")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr(w.subprocess, "run", run)
    w._tts_worker_ham("merhaba", str(out), "tr", 0.5, 0.5, "tts.py", None, str(ref), stil="calm voice")
    assert cagrilar[0][3:] == ["merhaba", "--out", str(out), "--lang", "tr", "--motor", "voxcpm2",
                               "--ses", str(ref), "--stil", "calm voice"]
    w._tts_worker_ham("merhaba", str(out), "tr", 0.5, 0.5, "tts.py", None, str(ref), stil="calm voice",
                  profil="asmr_kadin")
    c = cagrilar[1]
    assert c[c.index("--profil") + 1] == "asmr_kadin" and "--ses" not in c


# --------------------------------------------------------------------------- doğal birleştirme (akıcılık)
def _parca(sure, bas_sessiz, son_sessiz, tohum=0):
    return np.concatenate([np.zeros(int(bas_sessiz * SR), np.float32), _konusma_benzeri(sure, tohum=tohum),
                           np.zeros(int(son_sessiz * SR), np.float32)])


def test_parca_kirp_sessizligi_atar_pay_birakir(sp):
    p = _parca(1.0, 0.4, 0.7)
    k = sp.parca_kirp(p, SR)
    assert abs(len(k) / SR - (1.0 + 2 * sp.KENAR_PAY_SN)) < 0.03
    assert len(sp.parca_kirp(np.zeros(SR, np.float32), SR)) == SR       # tamamen sessiz: dokunma


def test_dogal_birlestir_duzensiz_boslugu_esitler_noktalamaya_gore_durur(sp):
    """Model parçaları farklı sessizlikle döndürünce ham birleştirmede cümle araları 0,35-1,25 sn
    arasında oynuyordu (yapay duraksama); doğal birleştirmede cümle sonu = ara, virgül = 0,6×ara."""
    parcalar = [_parca(1.0, 0.05, 0.9, 1), _parca(1.0, 0.3, 0.1, 2), _parca(1.0, 0.0, 0.5, 3), _parca(1.0, 0.2, 0.0, 4)]
    metinler = ["Birinci cümle.", "ikinci kısım,", "üçüncü cümle!", "son"]
    ham = np.concatenate(sum([[p, np.zeros(int(0.25 * SR), np.float32)] for p in parcalar], [])[:-1])
    dogal = sp.dogal_birlestir(parcalar, metinler, SR, 0.4)
    o_ham, o_dog = sp.duraksama_olc(ham, SR), sp.duraksama_olc(dogal, SR)
    assert o_dog["durak_std_sn"] < o_ham["durak_std_sn"] / 2
    assert o_dog["durak_maks_sn"] < 0.55 < o_ham["durak_maks_sn"]
    beklenen = 4 * (1.0 + 2 * sp.KENAR_PAY_SN) + 0.4 + 0.24 + 0.4
    assert abs(len(dogal) / SR - beklenen) < 0.1     # zarf kenarındaki zayıf kısım da kırpılabilir


def test_dogal_birlestir_kenarlarda_tik_yok(sp):
    p = (np.ones(SR // 2, np.float32) * 0.5)                             # sert başlayıp biten parça
    y = sp.dogal_birlestir([p, p], ["a.", "b."], SR, 0.3)
    assert abs(y[0]) < 1e-3 and np.max(np.abs(np.diff(y))) < 0.01


def test_duraksama_hece_hizi(sp):
    x = np.concatenate([_konusma_benzeri(2.0), np.zeros(SR // 2, np.float32), _konusma_benzeri(2.0)])
    o = sp.duraksama_olc(x, SR, "merhaba nasılsın")                      # 6 ünlü
    assert o["durak_sayisi"] >= 1 and 0.4 <= o["durak_maks_sn"] <= 0.6
    assert o["hece_sn"] == round(6 / o["konusma_sn"], 2)


def test_profil_dogal_birlestirmeyi_acar_varsayilan_acmaz(tts, monkeypatch):
    cagri = []
    gercek = tts.sp.dogal_birlestir
    monkeypatch.setattr(tts.sp, "dogal_birlestir", lambda *a: cagri.append(a[3]) or gercek(*a))
    tts.calistir("--ses", "erkek")
    assert cagri == []                                                    # varsayılan yol: ham birleştirme
    tts.calistir("--profil", "akici_kadin")
    assert cagri == [tts.sp.PROFILLER["akici_kadin"].ara]
    tts.calistir("--ses", "erkek", "--dogal")
    assert cagri[-1] == 0.25


def test_tasarim_seed_kabul_etmeyen_voxcpm_surumunde_tekrar_dener(sp, tmp_path, monkeypatch):
    """Pod A/B (14 Ara): generate(**kwargs) seed'i iç _generate()'e geçirip TypeError veriyordu;
    iki tasarım kolu da düştü. Artık seed'siz tekrar denenir, tohum torch/numpy'a verilir."""
    monkeypatch.setitem(sys.modules, "soundfile", SahteSF())
    cagri = []

    class KwargsModel:
        def generate(self, **kw):
            cagri.append(dict(kw))
            if "seed" in kw:
                raise TypeError("VoxCPM._generate() got an unexpected keyword argument 'seed'")
            return _konusma_benzeri(sure=6.0)

    yol = sp.tasarim_referansi_uret(KwargsModel(), sp.PROFILLER["kalin_erkek"], str(tmp_path), SR)
    assert os.path.isfile(yol) and len(cagri) == 2 and "seed" in cagri[0] and "seed" not in cagri[1]


def test_tasarim_baska_typeerror_yutulmaz(sp, tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "soundfile", SahteSF())

    class Bozuk:
        def generate(self, **kw):
            raise TypeError("başka hata")

    with pytest.raises(TypeError, match="başka hata"):
        sp.tasarim_referansi_uret(Bozuk(), sp.PROFILLER["ince_erkek"], str(tmp_path), SR)


# --------------------------------------------------------------------------- A/B betiği (pod'da koşan)
def test_uzun_ab_metni_cok_parcali(sp, monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD))
    import tts
    parcalar = tts.parcala(tts.metni_hazirla(sp.UZUN_AB_METNI))
    assert len(parcalar) >= 3                                  # doğal birleştirme ancak böyle ölçülür
    assert len(tts.parcala(tts.metni_hazirla(sp.AB_METNI))) == 1


def test_ab_kollari_sira_ve_suzgec(sp):
    adlar = [a for a, _ in sp.ab_kollari()]
    assert adlar[:4] == ["00_varsayilan_erkek", "00_varsayilan_kadin", "01_varsayilan_erkek_dogal",
                         "01_varsayilan_kadin_dogal"]
    assert len(adlar) == 4 + 2 * len(sp.PROFILLER) and adlar[:14] == sorted(adlar[:14])   # ilk 10 profil: eski sıra
    assert [a for a, _ in sp.ab_kollari(("ref",), ["asmr"])] == ["18_asmr_kadin", "19_asmr_erkek"]   # eski adlar korunur
    assert [a for a, _ in sp.ab_kollari(("ref",), ["enerjik"])] == ["30_enerjik_erkek", "31_enerjik_kadin"]
    assert len(set(adlar)) == len(adlar)                                                            # çakışma yok


def test_rapor_md_hata_satiri_tek_hucre(sp):
    md = sp.rapor_md({"a": {"lufs": -18.0}, "b": {"hata": "TypeError('x')"}}, "m")
    assert "| b | HATA: TypeError('x') |" in md and md.count("TypeError") == 1


def test_ornekler_tek_surecte_model_bir_kez_yuklenir_ve_devam_eder(tts, tmp_path, monkeypatch):
    sp = tts.sp
    yuklenme = []
    vox = sys.modules["voxcpm"]
    vox.VoxCPM = types.SimpleNamespace(from_pretrained=lambda **k: yuklenme.append(k) or tts.model)
    monkeypatch.setattr(sp, "_mp3", lambda wav: None)
    out = tmp_path / "ab"
    argv = ["ornekler", "--out", str(out), "--uzun", "--yontemler", "ref", "--sadece", "varsayilan", "asmr_kadin"]
    sp.main(argv)
    rapor = __import__("json").loads((out / "rapor.json").read_text(encoding="utf-8"))
    assert list(rapor) == ["00_varsayilan_erkek", "00_varsayilan_kadin", "01_varsayilan_erkek_dogal",
                           "01_varsayilan_kadin_dogal", "18_asmr_kadin"]
    assert all("hata" not in m and m["parca"] >= 3 for m in rapor.values()), rapor
    assert len(yuklenme) == 1                                  # 5 kol, tek model yüklemesi
    tts.model.cagri.clear()
    sp.main(argv + ["--devam"])
    assert tts.model.cagri == []                               # başarılı kollar tekrar koşmadı
    assert "| 18_asmr_kadin |" in (out / "RAPOR.md").read_text(encoding="utf-8")


# --------------------------------------------------------------------------- tasarım kalite kapısı
def test_tasarim_denetle_f0_kacisi_uzun_durak_ve_sure(sp):
    erkek = sp.PROFILLER["ince_erkek"]
    assert sp.tasarim_denetle(_konusma_benzeri(6.0, f0=120), SR, erkek) is None
    assert "F0" in sp.tasarim_denetle(_konusma_benzeri(6.0, f0=201), SR, erkek)   # 14 Ara: ince erkek 201 Hz
    assert sp.tasarim_denetle(_konusma_benzeri(6.0, f0=201), SR, sp.PROFILLER["ince_kadin"]) is None
    duraklı = np.concatenate([_konusma_benzeri(3.0), np.zeros(SR, np.float32), _konusma_benzeri(3.0)])
    assert "durak" in sp.tasarim_denetle(duraklı, SR, erkek)                       # 14 Ara: 0,92 sn duraklar
    assert "süre" in sp.tasarim_denetle(_konusma_benzeri(20.0), SR, erkek)
    assert "sessiz" in sp.tasarim_denetle(np.zeros(SR * 6, np.float32), SR, erkek)


class TohumluModel:
    """Tohuma göre farklı ses: ilk tohum(lar) kadın aralığında (kapıdan geçmez)."""

    def __init__(self, kotu_sayisi):
        self.kotu, self.cagri = kotu_sayisi, []

    def generate(self, text, seed=None, **k):
        self.cagri.append(seed)
        f0 = 210.0 if len(self.cagri) <= self.kotu else 120.0
        return _konusma_benzeri(6.0, f0=f0)


def test_tasarim_kotu_tohumu_atlar_iyisini_kilitler(sp, tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "soundfile", SahteSF())
    m = TohumluModel(kotu_sayisi=1)
    yol = sp.tasarim_referansi_uret(m, sp.PROFILLER["ince_erkek"], str(tmp_path), SR)
    assert m.cagri == [sp.TASARIM_TOHUM, sp.TASARIM_TOHUM + 1] and os.path.isfile(yol)


def test_tasarim_hic_gecmezse_kilitlemez_reddeder(sp, tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, "soundfile", SahteSF())
    m = TohumluModel(kotu_sayisi=99)
    with pytest.raises(sp.TasarimReddedildi, match="3 tohumda"):
        sp.tasarim_referansi_uret(m, sp.PROFILLER["kalin_erkek"], str(tmp_path), SR)
    assert len(m.cagri) == sp.TASARIM_DENEME
    assert not os.path.exists(sp.tasarim_yolu(sp.PROFILLER["kalin_erkek"], str(tmp_path)))


def test_kapi_oncesi_kilitlenmis_kotu_referans_yenilenir(sp, tmp_path, monkeypatch):
    sf = SahteSF()
    monkeypatch.setitem(sys.modules, "soundfile", sf)
    p = sp.PROFILLER["ince_erkek"]
    yol = sp.tasarim_yolu(p, str(tmp_path))
    os.makedirs(os.path.dirname(yol))
    sf.write(yol, _konusma_benzeri(6.0, f0=201), SR)                    # 14 Ara pod'unda kilitlenen dosya
    assert not sp.tasarim_onbellek_gecerli(yol, p)
    m = TohumluModel(kotu_sayisi=0)
    sp.tasarim_referansi_uret(m, p, str(tmp_path), SR)
    assert len(m.cagri) == 1 and sp.tasarim_onbellek_gecerli(yol, p)


def test_tts_tasarim_reddedilince_ref_yontemine_duser(tts, capsys):
    gercek = tts.model.generate

    def hep_kadin(text, **k):                                           # tasarım çağrısı kadın aralığında
        if "reference_wav_path" not in k:
            tts.model.cagri.append(dict(text=text, ref=None, prompt_text=None, cfg=None, adim=None))
            return _konusma_benzeri(6.0, f0=220)
        return gercek(text, **k)
    tts.model.generate = hep_kadin
    try:
        cagri, _ = tts.calistir("--profil", "akici_erkek", "--profil-yontem", "tasarim")
    finally:
        tts.model.generate = gercek
    assert cagri[-1]["ref"] == str(tts.sesler / "erkek.wav") and cagri[-1]["prompt_text"] is None
    assert "ref' yöntemine düşülüyor" in capsys.readouterr().err


# --------------------------------------------------------------------------- --toplu (otonom hat)
def test_toplu_model_bir_kez_yuklenir_her_replik_kendi_dosyasina(tts, tmp_path, monkeypatch):
    yuklenme = []
    sys.modules["voxcpm"].VoxCPM = types.SimpleNamespace(
        from_pretrained=lambda **k: yuklenme.append(k) or tts.model)
    tts._MODELLER.clear()
    isler = [{"text": "Bir varmış, bir yokmuş.", "out": "ses/1.wav"},
             {"text": "Pamuk 2. kez denedi.", "out": str(tmp_path / "ses" / "2.wav")},
             {"text": "Devamı bir sonraki bölümde!", "out": "ses/3.wav"}]
    js = tmp_path / "replikler.json"
    js.write_text(json.dumps(isler, ensure_ascii=False), encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["tts.py", "--motor", "voxcpm2", "--profil", "huzurlu_kadin",
                                      "--toplu", str(js)])
    tts.model.cagri.clear()
    tts.main()
    assert len(yuklenme) == 1                                   # 3 replik, tek model yüklemesi
    for i in (1, 2, 3):
        assert os.path.abspath(tmp_path / "ses" / f"{i}.wav") in tts.sf.depo
    metinler = " ".join(c["text"] for c in tts.model.cagri)
    assert "ikinci kez" in metinler                             # Türkçe metin hazırlama toplu modda da çalışır
    assert len(tts.model.cagri) >= 3


def test_toplu_gecersiz_json_anlasilir_hata(tts, tmp_path, monkeypatch, capsys):
    js = tmp_path / "bozuk.json"
    js.write_text('[{"text": "eksik out"}]', encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["tts.py", "--motor", "voxcpm2", "--toplu", str(js)])
    with pytest.raises(SystemExit):
        tts.main()
    assert "'text' ve 'out' gerekli" in capsys.readouterr().err
