"""ses_kutuphanesi: katalog süzgeci, eşleştirme eşiği, seviye ve döngüleme.

GPU gerekmez, CLAP indirilmez: metin gömmesi sahte bir fonksiyonla verilir.
Ses dosyaları ffmpeg ile üretilir (sine/anoisesrc), gerçek LUFS ölçülür.
"""
import importlib.util
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"
pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")


@pytest.fixture(scope="module")
def sk():
    spec = importlib.util.spec_from_file_location("ses_kutuphanesi", RUNPOD / "ses_kutuphanesi.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _wav(yol, filtre, sure=2.0, sr=48000):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"{filtre}:d={sure}",
                    "-ar", str(sr), "-ac", "1", str(yol)], check=True)
    return yol


def _kayit(dosya, kategori, etiketler, tip="nokta", lisans="CC0-1.0", **ek):
    k = {"dosya": dosya, "lisans": lisans, "kaynak": f"https://ornek.test/{dosya}",
         "kaynak_id": f"test:{dosya}", "kategori": kategori, "etiketler": etiketler,
         "tip": tip, "sure": 2.0, "sr": 48000, "kanal": 1}
    k.update(ek)
    return k


@pytest.fixture
def kutuphane_dizini(tmp_path, sk):
    """3 klipli gerçek kütüphane: LUFS ffmpeg ile ölçülür, tahmin edilmez."""
    klipler = [("ayak.wav", "sine=f=220", "footsteps", ["footsteps", "walking", "gravel"], "nokta"),
               ("ruzgar.wav", "anoisesrc=c=pink:a=0.3", "wind", ["wind", "breeze"], "ortam"),
               ("kus.wav", "sine=f=2200", "birds_chirping", ["birds", "chirping"], "nokta")]
    kayitlar = []
    for dosya, filtre, kat, etiket, tip in klipler:
        _wav(tmp_path / dosya, filtre, sure=6.0 if tip == "ortam" else 2.0)
        lufs = sk.olc_lufs(str(tmp_path / dosya))
        assert lufs is not None, f"{dosya} LUFS ölçülemedi"
        kayitlar.append(_kayit(dosya, kat, etiket, tip, lufs=round(lufs, 2),
                               sure=6.0 if tip == "ortam" else 2.0))
    (tmp_path / "katalog.json").write_text(json.dumps(kayitlar, ensure_ascii=False), encoding="utf-8")
    return tmp_path, kayitlar


# ─────────────────────────── lisans / denetim izi ───────────────────────────

def test_lisans_disi_ve_kaynaksiz_klip_yuklenmez(tmp_path, sk):
    _wav(tmp_path / "a.wav", "sine=f=440")
    _wav(tmp_path / "b.wav", "sine=f=440")
    _wav(tmp_path / "c.wav", "sine=f=440")
    lufs = sk.olc_lufs(str(tmp_path / "a.wav"))
    kayitlar = [
        _kayit("a.wav", "x", ["x"], lufs=lufs),                               # geçer
        _kayit("b.wav", "x", ["x"], lisans="CC-BY-NC-4.0", lufs=lufs),        # lisans dışı
        dict(_kayit("c.wav", "x", ["x"], lufs=lufs), kaynak="", kaynak_id=""),  # denetim izi yok
    ]
    (tmp_path / "katalog.json").write_text(json.dumps(kayitlar), encoding="utf-8")
    kat = sk.Katalog.yukle(str(tmp_path))
    assert [k["dosya"] for k in kat.kayitlar] == ["a.wav"]


def test_kademe2_lisansi_varsayilan_kapali(tmp_path, sk):
    _wav(tmp_path / "s.wav", "sine=f=440")
    lufs = sk.olc_lufs(str(tmp_path / "s.wav"))
    (tmp_path / "katalog.json").write_text(
        json.dumps([_kayit("s.wav", "x", ["x"], lisans="sonniss", lufs=lufs)]), encoding="utf-8")
    with pytest.raises(sk.KutuphaneHatasi) as hata:
        sk.Katalog.yukle(str(tmp_path), kademe2=False)
    assert hata.value.kod == sk.KOD_KATALOG_BOS
    assert len(sk.Katalog.yukle(str(tmp_path), kademe2=True)) == 1


# ─────────────── sessiz hata kapısı: her yol AYRI kodla uyarır ──────────────

def test_katalog_yoksa_kodlu_hata(tmp_path, sk):
    with pytest.raises(sk.KutuphaneHatasi) as hata:
        sk.Katalog.yukle(str(tmp_path / "olmayan"))
    assert hata.value.kod == sk.KOD_KATALOG_YOK
    kut, uyarilar = sk.Kutuphane.yukle_yumusak(str(tmp_path / "olmayan"))
    assert kut is None and any(sk.KOD_KATALOG_YOK in u for u in uyarilar)


def test_bos_kutuphane_ve_katalog_yok_farkli_kodlar(tmp_path, sk):
    """KK'nin kapısı: 'katalog üretilmemiş' ile 'tamamı elendi' aynı uyarıya düşmez."""
    (tmp_path / "katalog.json").write_text("[]", encoding="utf-8")
    with pytest.raises(sk.KutuphaneHatasi) as hata:
        sk.Katalog.yukle(str(tmp_path))
    assert hata.value.kod == sk.KOD_KATALOG_BOS != sk.KOD_KATALOG_YOK


def test_gomme_yoksa_uyarir_ve_etikete_duser(kutuphane_dizini, sk):
    dizin, _ = kutuphane_dizini
    kat = sk.Katalog.yukle(str(dizin))
    assert kat.gomme is None
    assert any(sk.KOD_GOMME_YOK in u for u in kat.uyarilar)


def test_clap_yuklenemezse_ayri_kodla_uyarir(kutuphane_dizini, sk, monkeypatch):
    dizin, kayitlar = kutuphane_dizini
    np.save(dizin / "gomme.npy", np.eye(3, 512, dtype=np.float32))
    for i, k in enumerate(kayitlar):
        k["gomme"] = i
    (dizin / "katalog.json").write_text(json.dumps(kayitlar, ensure_ascii=False), encoding="utf-8")

    def patlat(*a, **kw):
        raise RuntimeError("model indirilemedi")
    monkeypatch.setattr(sk, "clap_metin_gommeleyici", patlat)
    kut = sk.Kutuphane.yukle(str(dizin))
    assert any(sk.KOD_CLAP_YOK in u for u in kut.uyarilar)
    assert kut._metin_gomme is None          # etiket yedeğine düştü, ama sessizce değil


def test_esik_altinda_klip_dondurmez_ve_uyari_yazar(kutuphane_dizini, sk):
    """Sessiz hata kapısı: eşiğin altında kalan istek None döner VE uyarı listesinde
    kodlu satır görünür (yalnız günlüğe yazmak yetmez)."""
    dizin, kayitlar = kutuphane_dizini
    gomme = np.zeros((3, 512), np.float32)
    gomme[:, 0] = 1.0                         # hepsi aynı yöne bakıyor
    np.save(dizin / "gomme.npy", gomme)
    for i, k in enumerate(kayitlar):
        k["gomme"] = i
    (dizin / "katalog.json").write_text(json.dumps(kayitlar, ensure_ascii=False), encoding="utf-8")

    dik = np.zeros(512, np.float32)
    dik[1] = 1.0                              # kosinüs = 0 → eşiğin altında
    kut = sk.Kutuphane.yukle(str(dizin), metin_gomme=lambda m: dik, esik=0.15)
    assert kut.uret("hiç karşılığı olmayan tarif", saniye=1.0, tohum=1) is None
    assert any(sk.KOD_ESIK_ALTI in u for u in kut.uyarilar), kut.uyarilar


def test_kategori_bosken_uyarir(kutuphane_dizini, sk):
    dizin, _ = kutuphane_dizini
    kut = sk.Kutuphane.yukle(str(dizin))
    kut.sec("footsteps", kategori="helicopter", tip="nokta", tohum=0)
    assert any(sk.KOD_ADAY_YOK in u for u in kut.uyarilar)


# ───────────────────────── eksik LUFS tahmin edilmez ────────────────────────

def test_eksik_lufs_yuklemede_olculur(kutuphane_dizini, sk):
    """KK'nin kapısı: LUFS alanı eksik klip varsayılan bir değere DÜŞMEZ; o an ölçülür."""
    dizin, kayitlar = kutuphane_dizini
    for k in kayitlar:
        k.pop("lufs", None)
    (dizin / "katalog.json").write_text(json.dumps(kayitlar, ensure_ascii=False), encoding="utf-8")
    kat = sk.Katalog.yukle(str(dizin))
    assert all(isinstance(k["lufs"], float) for k in kat.kayitlar)
    assert any(sk.KOD_LUFS_YOK in u for u in kat.uyarilar)


def test_olculemeyen_lufs_klibi_elenir(tmp_path, sk):
    _wav(tmp_path / "iyi.wav", "sine=f=440")
    (tmp_path / "bozuk.wav").write_bytes(b"bu bir ses dosyasi degil")
    kayitlar = [_kayit("iyi.wav", "x", ["x"]), _kayit("bozuk.wav", "y", ["y"])]
    (tmp_path / "katalog.json").write_text(json.dumps(kayitlar), encoding="utf-8")
    kat = sk.Katalog.yukle(str(tmp_path))
    assert [k["dosya"] for k in kat.kayitlar] == ["iyi.wav"]


def test_sessiz_klip_kullanilmaz(tmp_path, sk):
    """Faz F hatasının karşılığı: sessiz klip kataloğa girmez, uğultusu yükseltilmez."""
    _wav(tmp_path / "sessiz.wav", "anullsrc=r=48000:cl=mono")
    _wav(tmp_path / "dolu.wav", "sine=f=440")
    kayitlar = [_kayit("sessiz.wav", "x", ["x"], lufs=-70.0),
                _kayit("dolu.wav", "y", ["y"], lufs=-20.0)]
    (tmp_path / "katalog.json").write_text(json.dumps(kayitlar), encoding="utf-8")
    assert [k["dosya"] for k in sk.Katalog.yukle(str(tmp_path)).kayitlar] == ["dolu.wav"]


# ───────────────────────────── seviye getirme ───────────────────────────────

def test_seviyele_hedefe_getirir_ve_kazanci_sinirlar(sk):
    x = np.full(4800, 0.1, np.float32)
    assert sk.seviyele(x, -26.0, -20.0)[0] == pytest.approx(0.1 * sk.kazanc(6.0), rel=1e-5)
    # 40 dB yükseltme istense bile tavan 12 dB: sessiz uğultu tam seviyeye çıkmaz
    assert sk.seviyele(x, -60.0, -20.0)[0] == pytest.approx(0.1 * sk.kazanc(12.0), rel=1e-5)
    # kısma sınırsız
    assert sk.seviyele(x, -6.0, -26.0)[0] == pytest.approx(0.1 * sk.kazanc(-20.0), rel=1e-5)
    # ölçüm yoksa dokunmaz
    assert sk.seviyele(x, None, -20.0)[0] == pytest.approx(0.1)


def test_olc_lufs_gercek_dosyada(tmp_path, sk):
    _wav(tmp_path / "t.wav", "sine=f=1000", sure=3.0)
    lufs = sk.olc_lufs(str(tmp_path / "t.wav"))
    assert lufs is not None and -40.0 < lufs < 0.0
    assert sk.olc_lufs(str(tmp_path / "yok.wav")) is None


# ───────────────────────────── döngüleme ────────────────────────────────────

def test_dongule_uzunluk_ve_surekli_guc(sk):
    x = (np.sin(2 * np.pi * 220 * np.arange(48000) / 48000)).astype(np.float32) * 0.3
    y = sk.dongule(x, 48000 * 5)
    assert len(y) == 48000 * 5
    # Dikiş yerinde seviye çukuru olmamalı: 0.25 sn'lik pencerelerin RMS'i dalgalanmasın
    pencere = 12000
    rms = [float(np.sqrt(np.mean(y[i:i + pencere] ** 2))) for i in range(0, len(y) - pencere, pencere)]
    assert min(rms) > 0.6 * max(rms), rms


def test_dongule_kenar_durumlari(sk):
    x = np.ones(1000, np.float32)
    assert len(sk.dongule(x, 500)) == 500              # klip hedeften uzun → kırpılır
    assert len(sk.dongule(x, 5000)) == 5000            # çapraz geçişe yer yok → düz tekrar
    assert len(sk.dongule(np.zeros(0, np.float32), 100)) == 100
    assert len(sk.dongule(x, 0)) == 0


# ───────────────────────── eşleştirme ve tekrarsızlık ───────────────────────

def _clap_kutuphanesi(dizin, kayitlar, yonler):
    gomme = np.zeros((len(kayitlar), 512), np.float32)
    for i, j in enumerate(yonler):
        gomme[i, j] = 1.0
        kayitlar[i]["gomme"] = i
    np.save(dizin / "gomme.npy", gomme)
    (dizin / "katalog.json").write_text(json.dumps(kayitlar, ensure_ascii=False), encoding="utf-8")


def test_clap_dogru_kategoriyi_secer(kutuphane_dizini, sk):
    dizin, kayitlar = kutuphane_dizini
    _clap_kutuphanesi(dizin, kayitlar, [0, 1, 2])
    hedef = np.zeros(512, np.float32)
    hedef[1] = 1.0                                  # rüzgâr yönü
    kut = sk.Kutuphane.yukle(str(dizin), metin_gomme=lambda m: hedef)
    kayit, skor, yontem = kut.sec("wind through trees", tip="ortam", tohum=0)
    assert kayit["dosya"] == "ruzgar.wav" and yontem == "CLAP" and skor == pytest.approx(1.0)


def test_parser_kategorisi_aramayi_daraltir(kutuphane_dizini, sk):
    """Kanonik kategori geldiğinde CLAP yönü yanlış olsa bile klip o kategoriden gelir."""
    dizin, kayitlar = kutuphane_dizini
    _clap_kutuphanesi(dizin, kayitlar, [0, 1, 2])
    yanlis = np.zeros(512, np.float32)
    yanlis[1] = 1.0                                 # rüzgârı işaret ediyor
    kut = sk.Kutuphane.yukle(str(dizin), metin_gomme=lambda m: yanlis)
    kayit, _, _ = kut.sec("footsteps", kategori="footsteps", tip="nokta", tohum=0)
    assert kayit["dosya"] == "ayak.wav"


def test_tohum_farkli_klip_ayni_tohum_ayni_klip(tmp_path, sk):
    """argmax yerine tohumlu top-k: aynı tarif her videoda aynı sesi vermez."""
    kayitlar = []
    for i in range(4):
        _wav(tmp_path / f"a{i}.wav", f"sine=f={300 + 40 * i}")
        lufs = sk.olc_lufs(str(tmp_path / f"a{i}.wav"))
        kayitlar.append(_kayit(f"a{i}.wav", "footsteps", ["footsteps", "walking"], lufs=lufs))
    gomme = np.zeros((4, 512), np.float32)
    gomme[:, 0] = [1.0, 0.99, 0.98, 0.97]           # dördü de yakın → hepsi havuzda
    for i, k in enumerate(kayitlar):
        k["gomme"] = i
    np.save(tmp_path / "gomme.npy", gomme)
    (tmp_path / "katalog.json").write_text(json.dumps(kayitlar), encoding="utf-8")

    hedef = np.zeros(512, np.float32)
    hedef[0] = 1.0
    kut = sk.Kutuphane.yukle(str(tmp_path), metin_gomme=lambda m: hedef)
    secimler = {kut.sec("footsteps", tip="nokta", tohum=t)[0]["dosya"] for t in range(12)}
    assert len(secimler) > 1, "tohum değişince klip değişmiyor (argmax davranışı)"
    assert kut.sec("footsteps", tip="nokta", tohum=7)[0]["dosya"] == \
        kut.sec("footsteps", tip="nokta", tohum=7)[0]["dosya"]


def test_etiket_yedegi_gomme_olmadan_calisir(kutuphane_dizini, sk):
    dizin, _ = kutuphane_dizini
    kut = sk.Kutuphane.yukle(str(dizin))
    kayit, _, yontem = kut.sec("birds chirping in the forest", tip="nokta", tohum=0)
    assert yontem == "etiket" and kayit["dosya"] == "kus.wav"


# ───────────────────────────── uçtan uca üretim ─────────────────────────────

def test_uret_ortam_sahne_suresine_dongulenir(kutuphane_dizini, sk):
    dizin, kayitlar = kutuphane_dizini
    _clap_kutuphanesi(dizin, kayitlar, [0, 1, 2])
    hedef = np.zeros(512, np.float32)
    hedef[1] = 1.0
    kut = sk.Kutuphane.yukle(str(dizin), metin_gomme=lambda m: hedef)
    x = kut.uret("wind ambience", saniye=10.0, tohum=3, kategori="wind", tip="ortam")
    assert x is not None and len(x) == 10 * sk.SR
    assert float(np.max(np.abs(x))) > 0.0
    assert kut.secimler[-1]["lisans"] == "CC0-1.0"
    assert kut.secimler[-1]["kaynak"].startswith("https://")


def test_uret_nokta_efekt_dongulenmez(kutuphane_dizini, sk):
    dizin, kayitlar = kutuphane_dizini
    _clap_kutuphanesi(dizin, kayitlar, [0, 1, 2])
    hedef = np.zeros(512, np.float32)
    hedef[0] = 1.0
    kut = sk.Kutuphane.yukle(str(dizin), metin_gomme=lambda m: hedef)
    x = kut.uret("footsteps", saniye=10.0, tohum=0, kategori="footsteps", tip="nokta")
    assert x is not None and len(x) == int(2.0 * sk.SR)   # 2 sn'lik klip uzatılmadı


def test_kategori_otorite_veto_etmez_ama_zayifliktan_uyarir(kutuphane_dizini, sk):
    """Parser kanonik kategoriyi verdiyse CLAP veto EDEMEZ (yoksa Faz F'deki gibi ayak
    sesi hiç konmaz), ama kategori içi uyum zayıfsa bu sessizce geçmez."""
    dizin, kayitlar = kutuphane_dizini
    _clap_kutuphanesi(dizin, kayitlar, [0, 1, 2])
    yanlis = np.zeros(512, np.float32)
    yanlis[1] = 1.0                                   # ayak sesiyle kosinüs = 0
    kut = sk.Kutuphane.yukle(str(dizin), metin_gomme=lambda m: yanlis)
    kayit, skor, _ = kut.sec("footsteps", kategori="footsteps", tip="nokta", tohum=0)
    assert kayit["dosya"] == "ayak.wav" and skor == pytest.approx(0.0)
    assert any(sk.KOD_ZAYIF_KATEGORI in u for u in kut.uyarilar), kut.uyarilar


def test_kategorisiz_arama_veto_eder(kutuphane_dizini, sk):
    """Kategori yoksa eşik VETODUR: alakasız klip videoya girmez."""
    dizin, kayitlar = kutuphane_dizini
    _clap_kutuphanesi(dizin, kayitlar, [0, 1, 2])
    dik = np.zeros(512, np.float32)
    dik[7] = 1.0
    kut = sk.Kutuphane.yukle(str(dizin), metin_gomme=lambda m: dik, esik=0.15)
    kayit, _, sebep = kut.sec("tarifi karşılıksız bir ses", tip="nokta", tohum=0)
    assert kayit is None and sk.KOD_ESIK_ALTI in sebep


# ─────────────────── toplayıcı: lisans kapısı ve taksonomi ──────────────────

@pytest.fixture(scope="module")
def araclar():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "ses_kutuphanesi"))
    import taksonomi
    import topla
    return topla, taksonomi


def test_lisans_kapisi_yalniz_cc0_gecirir(araclar):
    topla, _ = araclar
    for iyi in ("Creative Commons 0", "cc0", "CC0-1.0",
                "http://creativecommons.org/publicdomain/zero/1.0/", "Public domain"):
        assert topla._lisans_kodu(iyi) == "CC0-1.0", iyi
    for kotu in ("Attribution", "Attribution NonCommercial", "CC BY 4.0", "CC BY-SA 3.0",
                 "Sampling+", "RemArc", "", None, "unknown", "GPL"):
        assert topla._lisans_kodu(kotu) is None, kotu


def test_taksonomi_tutarli(araclar):
    _, taksonomi = araclar
    adlar = [a for a, _, _, _ in taksonomi.TAKSONOMI]
    assert len(adlar) == len(set(adlar)), "kategori adı tekrarı"
    assert all(tip in ("ortam", "nokta", "dongu") for _, _, tip, _ in taksonomi.TAKSONOMI)
    assert all(terimler for _, terimler, _, _ in taksonomi.TAKSONOMI)
    # Mert'in açıkça istediği kategoriler eksik kalmasın
    for gerekli in ("footsteps", "footsteps_running", "breathing", "wind", "swimming_pool",
                    "river_stream", "city_traffic", "crowd_chatter", "forest_ambience", "rain"):
        assert gerekli in adlar, gerekli
    olcekli = taksonomi.olcekle(5100)
    assert sum(h for _, _, _, h in olcekli) >= 5000
    assert min(h for _, _, _, h in olcekli) >= 8      # kategori başına taban


def test_taksonomi_parser_kanonik_adlariyla_ortusuyor(araclar):
    """Parser'ın verdiği kanonik ad doğrudan kategoriye düşmeli."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from mert_engine.prompt.parser import SFX_KEYWORDS
    _, taksonomi = araclar
    adlar = {a for a, _, _, _ in taksonomi.TAKSONOMI}
    kanonik = set(SFX_KEYWORDS.values())
    ortak = kanonik & adlar
    assert len(ortak) >= 55, f"yalnız {len(ortak)} kanonik ad karşılanıyor"


def test_kazanc_tavani_sessizce_baglanmaz(kutuphane_dizini, sk):
    """KK'nin bulgusu: tavana çarpıp hedefe 15 dB uzak kalan klip 'kullanıldı'
    görünüyordu. Artık uyarı yazılıyor ve 6 dB'den fazla eksikse klip kullanılmıyor."""
    _, eksik = sk.seviyele(np.full(4800, 0.1, np.float32), -20.0, -18.0)
    assert eksik == pytest.approx(0.0)
    _, eksik = sk.seviyele(np.full(4800, 0.1, np.float32), -33.0, -18.0)
    assert eksik == pytest.approx(3.0)          # 15 dB gerekiyordu, 12 verildi
    _, eksik = sk.seviyele(np.full(4800, 0.1, np.float32), -44.9, -18.0)
    assert eksik == pytest.approx(14.9)

    dizin, kayitlar = kutuphane_dizini
    for k in kayitlar:
        k["lufs"] = -44.0                        # elenmeyecek kadar yüksek, hedeften çok uzak
    _clap_kutuphanesi(dizin, kayitlar, [0, 1, 2])
    hedef = np.zeros(512, np.float32)
    hedef[0] = 1.0
    kut = sk.Kutuphane.yukle(str(dizin), metin_gomme=lambda m: hedef)
    assert kut.uret("footsteps", saniye=2.0, tohum=0, kategori="footsteps", tip="nokta") is None
    assert any(sk.KOD_KAZANC_TAVANI in u for u in kut.uyarilar), kut.uyarilar


def test_eleme_uyari_kodu_grep_edilebilir(tmp_path, sk):
    """KK'nin bulgusu: kod 'KUT_KATALOGELENDI' olarak üretiliyordu (alt çizgi eksik)."""
    assert sk.KOD_ELENDI == "KUT_KATALOG_ELENDI"
    _wav(tmp_path / "a.wav", "sine=f=440")
    _wav(tmp_path / "b.wav", "sine=f=440")
    lufs = sk.olc_lufs(str(tmp_path / "a.wav"))
    (tmp_path / "katalog.json").write_text(json.dumps([
        _kayit("a.wav", "x", ["x"], lufs=lufs),
        _kayit("b.wav", "x", ["x"], lisans="CC-BY-4.0", lufs=lufs)]), encoding="utf-8")
    kat = sk.Katalog.yukle(str(tmp_path))
    assert any(u.startswith(sk.KOD_ELENDI) for u in kat.uyarilar), kat.uyarilar


def test_pdm_varsayilan_acik_ama_mert_sfx_pdm_ile_kapanabilir(araclar, monkeypatch):
    """PDM bir hak feragati değil ÜÇÜNCÜ KİŞİNİN beyanı. KK (10:39) varsayılan
    dışlanmasını istedi; GM (13:14) bunu üç şartla (yukleyen+beyan zorunlu, ayrı
    manifest, tek komutla temizlenebilir) VARSAYILAN AÇIK'a çevirdi, çünkü dışlamak
    gerçek dünya kapsamasını 368->156 dosyaya düşürüyor (ölçüldü). MERT_SFX_PDM=0
    ile KK'nin eski davranışına dönülebilir. CC0 bundan hiç etkilenmez."""
    topla, _ = araclar
    monkeypatch.delenv("MERT_SFX_PDM", raising=False)
    assert topla._lisans_kodu("https://creativecommons.org/publicdomain/mark/1.0/") == "PDM-1.0"
    assert topla._lisans_kodu("Creative Commons 0") == "CC0-1.0"   # CC0 her zaman kabul
    monkeypatch.setenv("MERT_SFX_PDM", "0")
    assert topla._lisans_kodu("https://creativecommons.org/publicdomain/mark/1.0/") is None


def test_pdm_lisansi_ayri_kodla_kabul(tmp_path, sk):
    """PDM, açıldığında bile CC0 ile aynı koda KARIŞMAZ: katalogda ayrı değer."""
    _wav(tmp_path / "p.wav", "sine=f=440")
    lufs = sk.olc_lufs(str(tmp_path / "p.wav"))
    (tmp_path / "katalog.json").write_text(
        json.dumps([_kayit("p.wav", "x", ["x"], lisans="PDM-1.0", lufs=lufs)]), encoding="utf-8")
    kayit = sk.Katalog.yukle(str(tmp_path)).kayitlar[0]
    assert kayit["lisans"] == "PDM-1.0" != "CC0-1.0"


def test_motor_kaydi_yeni_modulu_kullanir(kutuphane_dizini, sk, monkeypatch):
    """KK'nin 1. engelleyicisi: modülü hiçbir şey çağırmıyordu. Artık sfx_miks'in
    `kutuphane` motoru yeni kataloğu kullanıyor ve uyarıları işe taşıyor."""
    dizin, kayitlar = kutuphane_dizini
    _clap_kutuphanesi(dizin, kayitlar, [0, 1, 2])
    import importlib.util
    import sys
    sys.path.insert(0, str(RUNPOD))
    spec = importlib.util.spec_from_file_location("sfx_miks_t", RUNPOD / "sfx_miks.py")
    sm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sm)
    monkeypatch.setattr(sm, "KUTUPHANE", str(dizin))
    hedef = np.zeros(512, np.float32)
    hedef[1] = 1.0
    monkeypatch.setattr(sk, "clap_metin_gommeleyici", lambda *a, **kw: (lambda m: hedef))

    motor = sm._kutuphane_motoru()
    assert isinstance(motor, sm.KatalogUretici), "eski kutuphane.json yoluna düştü"
    assert motor.kategori_alir is True
    x = motor.uret("wind ambience", 5.0, 7, None, kategori="wind", tip="ortam")
    assert x is not None and len(x) == int(5.0 * sk.SR)

    # MotorZinciri kategoriyi geçirebiliyor mu
    zincir = sm.MotorZinciri(["kutuphane"], {"kutuphane": lambda: motor})
    y = zincir.uret("wind ambience", 3.0, 1, None, kategori="wind", tip="ortam")
    assert y is not None and len(y) == int(3.0 * sk.SR)


def _sfx_miks_modulu(monkeypatch, dizin):
    import importlib.util
    import sys
    sys.path.insert(0, str(RUNPOD))
    spec = importlib.util.spec_from_file_location("sfx_miks_t2", RUNPOD / "sfx_miks.py")
    sm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sm)
    monkeypatch.setattr(sm, "KUTUPHANE", str(dizin))
    return sm


def test_katalog_yokken_eski_yola_sessizce_duser(tmp_path, monkeypatch, capsys):
    """KK'nin şartı, birinci yarı: katalog HİÇ ÜRETİLMEMİŞSE (KUT_KATALOG_YOK) bu
    normaldir, yalnız günlüğe yazılır — iş uyarısına TAŞINMAZ."""
    sm = _sfx_miks_modulu(monkeypatch, tmp_path / "hic_olusturulmamis")
    monkeypatch.setattr(sm, "KutuphaneUretici", lambda *a, **kw: object())
    sm._kutuphane_motoru()
    cikti = capsys.readouterr().out
    assert "SFX_UYARI=" not in cikti, cikti


def test_katalog_bozukken_iş_uyarisina_tasinir(kutuphane_dizini, monkeypatch, capsys):
    """KK'nin şartı, ikinci yarı: katalog ÜRETİLMİŞ ama BOZUKSA (burada: kayıtların
    hepsi silinmiş → tamamı elenir, KUT_KATALOG_BOS) eski yola SESSİZCE düşülmez;
    `uyar()` ile SFX_UYARI= satırına, oradan iş uyarısına taşınır."""
    dizin, _ = kutuphane_dizini
    for dosya in dizin.glob("*.wav"):
        dosya.unlink()                      # katalog var, kayıtlı dosyalar yok → KOD_KATALOG_BOS
    sm = _sfx_miks_modulu(monkeypatch, dizin)
    monkeypatch.setattr(sm, "KutuphaneUretici", lambda *a, **kw: object())
    sm._kutuphane_motoru()
    cikti = capsys.readouterr().out
    assert "SFX_UYARI=" in cikti, cikti
    assert "kullanılamadı" in cikti


# ──────────────── GM kararı: PDM koşullu dahil + manifest temizliği ─────────

def test_pdm_koşullu_kabul_yukleyen_beyan_eksikse_atlanir(araclar, monkeypatch):
    """GM'nin şart (b)'si: PDM beyan eden ama yükleyen/beyan metni okunamayan
    öğe PDM olarak da kataloğa girmez. archive_ara bunu kendi içinde eler."""
    topla, _ = araclar
    monkeypatch.setenv("MERT_SFX_PDM", "1")

    cagrilar = {"n": 0}

    def sahte_istek(url, *a, **kw):
        cagrilar["n"] += 1
        if "advancedsearch" in url:
            return {"response": {"docs": [{"identifier": "eksikbeyan"},
                                          {"identifier": "tambeyan"}]}}
        if url.endswith("/eksikbeyan"):
            return {"metadata": {"licenseurl": "https://creativecommons.org/publicdomain/mark/1.0/",
                                 "uploader": ""}}                      # yükleyen boş
        if url.endswith("/tambeyan"):
            return {"metadata": {"licenseurl": "https://creativecommons.org/publicdomain/mark/1.0/",
                                 "uploader": "radio@aporee.org"},
                    "files": [{"name": "field.wav"}]}
        return {}

    monkeypatch.setattr(topla, "_istek", sahte_istek)
    fren = topla.HizFreni()
    sonuc = topla.archive_ara("test", 5, fren)
    assert [a["id"] for a in sonuc] == ["archive:tambeyan:field.wav"]
    assert sonuc[0]["yukleyen"] == "radio@aporee.org" and sonuc[0]["beyan"]


def test_pdm_manifest_tek_komutla_temizlenir(tmp_path, sk):
    """GM'nin şart (c)'si: PDM klipleri ayrı manifestte, tek komutla katalogdan
    ve diskten çıkarılabilir."""
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools" / "ses_kutuphanesi"))
    import topla

    _wav(tmp_path / "cc0.wav", "sine=f=440")
    _wav(tmp_path / "pdm.wav", "sine=f=440")
    lufs = sk.olc_lufs(str(tmp_path / "cc0.wav"))
    katalog = [_kayit("cc0.wav", "x", ["x"], lufs=lufs),
               dict(_kayit("pdm.wav", "x", ["x"], lisans="PDM-1.0", lufs=lufs),
                    yukleyen="radio@aporee.org", beyan="Public Domain Mark")]
    (tmp_path / "katalog.json").write_text(json.dumps(katalog), encoding="utf-8")
    (tmp_path / "pdm_manifest.json").write_text(json.dumps(["pdm.wav"]), encoding="utf-8")

    silinen = topla.temizle_pdm_manifesti(str(tmp_path))
    assert silinen == 1
    assert not (tmp_path / "pdm.wav").exists()
    assert not (tmp_path / "pdm_manifest.json").exists()
    kalan = json.loads((tmp_path / "katalog.json").read_text(encoding="utf-8"))
    assert [k["dosya"] for k in kalan] == ["cc0.wav"]


def test_temizle_pdm_manifest_yokken_noop(tmp_path, araclar):
    topla, _ = araclar
    assert topla.temizle_pdm_manifesti(str(tmp_path)) == 0


def test_oncelikli_kategorilerde_taban_20(araclar):
    """GM: Mert'in en çok önemsediği gerçek dünya kategorilerinde taban 20, diğer
    kategorilerde 8."""
    _, taksonomi = araclar
    olcekli = {ad: hedef for ad, _, _, hedef in taksonomi.olcekle(1)}   # toplam çok küçük: taban hâkim
    for ad in taksonomi.ONCELIKLI_KATEGORILER:
        assert olcekli[ad] >= 20, (ad, olcekli[ad])
    sira_disi = [a for a, _, _, _ in taksonomi.TAKSONOMI if a not in taksonomi.ONCELIKLI_KATEGORILER][0]
    assert olcekli[sira_disi] == 8
