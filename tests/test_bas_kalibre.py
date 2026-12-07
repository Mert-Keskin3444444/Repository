"""bas_kalibre.py: baş-kesik eşik kalibrasyonu. Pozlar sahte (mediapipe gerekmez)."""
import itertools
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video" / "runpod"))
import bas_kalibre as bk
import qc_kapisi as q


def kisi(burun_y=0.2, omuz_y=0.35, kalca_y=0.6, gor=0.9):
    n = [(0.5, 0.5, 0.0)] * 33
    n[0] = (0.5, burun_y, gor)
    n[11], n[12] = (0.45, omuz_y, gor), (0.55, omuz_y, gor)
    n[23], n[24] = (0.46, kalca_y, gor), (0.54, kalca_y, gor)
    return [list(p) for p in n]


TAM = kisi()                                   # baş tepesi 0.125: içeride
KESIK = kisi(burun_y=0.02, omuz_y=0.3)         # tepe -0.12: belirgin kesik
SINIRDA = kisi(burun_y=0.05, omuz_y=0.19)      # tepe -0.02: sadece tolerans 0.02 altında kesik


def onbellek():
    return {
        "ab02_A": {"kareler": [[KESIK]] * 4 + [[TAM]] * 2},
        "ab11_B": {"kareler": [[KESIK]] * 6},
        "ab01_A": {"kareler": [[TAM]] * 6},
        "ab05_B": {"kareler": [[KESIK]] + [[TAM]] * 5},   # tek karede kesik: gürültü
        "ab07_A": {"kareler": [[]] * 6},                  # insan yok
        "ab09_A": {"hata": "kare_cikarilamadi"},
    }


def test_varsayilan_esikler_izgarada():
    for k, degerler in bk.IZGARA.items():
        assert q.DEFAULT_THRESHOLDS[k] in degerler, k


def test_tahmin_kesik_tam_ve_kararsiz():
    thr = dict(q.DEFAULT_THRESHOLDS)
    assert bk.tahmin([[KESIK]] * 6, thr) is True
    assert bk.tahmin([[TAM]] * 6, thr) is False
    assert bk.tahmin([[]] * 6, thr) is None


def test_tolerans_sinirdaki_basi_ayirir():
    kareler = [[SINIRDA]] * 6
    assert bk.tahmin(kareler, dict(q.DEFAULT_THRESHOLDS, bas_ust_tolerans=0.0)) is True
    assert bk.tahmin(kareler, dict(q.DEFAULT_THRESHOLDS, bas_ust_tolerans=0.05)) is False


def test_degerlendir_karisiklik_sayilari():
    s = bk.degerlendir(onbellek(), {"ab02_A", "ab11_B"}, dict(q.DEFAULT_THRESHOLDS))
    assert (s["tp"], s["fp"], s["fn"], s["tn"]) == (2, 0, 0, 2)
    assert s["kararsiz"] == 2 and s["f1"] == 1.0 and s["yanlis"] == []


def test_etiketli_video_kararsizsa_kacirma_sayilir():
    s = bk.degerlendir(onbellek(), {"ab02_A", "ab07_A"}, dict(q.DEFAULT_THRESHOLDS))
    assert s["fn"] == 1 and "ab07_A (karar yok)" in s["yanlis"]


def test_dusuk_oran_gurultuyu_yanlis_pozitif_yapar():
    s = bk.degerlendir(onbellek(), {"ab02_A", "ab11_B"}, dict(q.DEFAULT_THRESHOLDS, bas_kesik_oran=0.15))
    assert s["fp"] == 1 and "ab05_B (FP)" in s["yanlis"]


def test_tara_en_iyi_once_f1_sonra_fp():
    sonuclar = bk.tara(onbellek(), {"ab02_A", "ab11_B"})
    assert len(sonuclar) == len(list(itertools.product(*bk.IZGARA.values())))
    en_iyi = sonuclar[0]
    assert en_iyi["f1"] == 1.0 and en_iyi["fp"] == 0
    # eşitlikte varsayılana en yakın set seçilir: burada varsayılanın kendisi
    assert en_iyi["esikler"] == {k: q.DEFAULT_THRESHOLDS[k] for k in bk.ANAHTARLAR}
    assert all((a["f1"], -a["fp"]) >= (b["f1"], -b["fp"]) for a, b in itertools.pairwise(sonuclar))


def test_pozlari_cikar_sahte_poz_ile(monkeypatch):
    monkeypatch.setattr(q, "_ornek_kareler", lambda yol, adet, d: [f"{d}/k{i}.png" for i in range(adet)])
    cagri = []

    def poz(kareler):
        cagri.append(len(kareler))
        return [[KESIK] for _ in kareler]

    sonuc = bk.pozlari_cikar(["/x/ab02_A.mp4", "/x/ab01_A.mp4"], 12, poz=poz)
    assert cagri == [12, 12]
    assert set(sonuc) == {"ab02_A", "ab01_A"} and len(sonuc["ab02_A"]["kareler"]) == 12


def test_pozlari_cikar_kare_yoksa_hata_kaydi(monkeypatch):
    monkeypatch.setattr(q, "_ornek_kareler", lambda yol, adet, d: [])
    sonuc = bk.pozlari_cikar(["/x/ab03_B.mp4"], 6, poz=lambda k: [])
    assert sonuc == {"ab03_B": {"hata": "kare_cikarilamadi"}}


def test_cli_tara_json_gidis_donus(tmp_path, capsys):
    yol = tmp_path / "pozlar.json"
    yol.write_text(json.dumps(onbellek()), encoding="utf-8")
    cikti = tmp_path / "sonuc.json"
    assert bk.main(["tara", str(yol), "--kesik", "ab02_A,ab11_B,ab16_A", "--json", str(cikti)]) == 0
    yazi = capsys.readouterr().out
    assert "ab16_A" in yazi and "önbellekte olmayan" in yazi
    sonuc = json.loads(cikti.read_text(encoding="utf-8"))
    assert sonuc["en_iyi"]["tp"] == 2 and sonuc["varsayilan"]["fp"] == 0


def test_cli_cikar_bos_dizin_hata(tmp_path):
    import pytest
    with pytest.raises(SystemExit):
        bk.main(["cikar", str(tmp_path)])
