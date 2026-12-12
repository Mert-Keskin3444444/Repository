"""Madde 4: kadraj (kesik baş) + anatomi (uzuv/eklem) QC. Poz çıkarıcı enjekte edilir (MediaPipe
gerekmez); kareler sahte. A/B v3: 40 videonun 5'inde baş kadraj dışıydı (ab02, ab11, ab12, ab16)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "video" / "runpod"))
import qc_kapisi as q  # noqa: E402

THR = dict(q.DEFAULT_THRESHOLDS)


def kisi(burun_y=0.2, omuz_y=0.35, kalca_y=0.6, gor=0.9, kol=0.15, sag_kol=None, x=0.5):
    """33 noktalı sahte poz: dik duran kişi. kol: ön kol uzunluğu (y ekseninde)."""
    n = [(x, 0.5, 0.0)] * 33
    n = list(n)
    n[0] = (x, burun_y, gor)
    n[11], n[12] = (x - 0.05, omuz_y, gor), (x + 0.05, omuz_y, gor)
    n[13], n[14] = (x - 0.06, omuz_y + 0.12, gor), (x + 0.06, omuz_y + 0.12, gor)
    n[15] = (x - 0.06, omuz_y + 0.12 + kol, gor)
    n[16] = (x + 0.06, omuz_y + 0.12 + (sag_kol if sag_kol is not None else kol), gor)
    n[23], n[24] = (x - 0.04, kalca_y, gor), (x + 0.04, kalca_y, gor)
    n[25], n[26] = (x - 0.04, kalca_y + 0.15, gor), (x + 0.04, kalca_y + 0.15, gor)
    n[27], n[28] = (x - 0.04, kalca_y + 0.3, gor), (x + 0.04, kalca_y + 0.3, gor)
    return n


@pytest.fixture
def sahte_kareler(monkeypatch):
    monkeypatch.setattr(q, "_ornek_kareler", lambda path, adet, d: [f"k{i}.png" for i in range(adet)])


def poz_dizisi(*kareler):
    return lambda yollar: [list(kareler[i % len(kareler)]) for i in range(len(yollar))]


# --- kesik baş ---------------------------------------------------------------------------
def test_tam_boy_kisi_kesik_degil():
    assert q.bas_kesik_mi(kisi(), THR) is False


def test_bas_kadraj_ustunde_kesik():
    """ab02/ab16: burun kadrajın üstünde (y<0), omuzlar içeride."""
    assert q.bas_kesik_mi(kisi(burun_y=-0.05, omuz_y=0.08), THR) is True


def test_bas_tepesi_tahmini_tasarsa_kesik():
    """Burun içeride ama hemen üstte; omuza mesafeye göre baş tepesi kadraj dışında."""
    assert q.bas_kesik_mi(kisi(burun_y=0.05, omuz_y=0.4), THR) is True


def test_yakin_plan_yuz_icerideyse_kesik_degil():
    """ab01 B: konuşan yakın plan, omuzlar kadraj altında (y>1) ama yüz içeride."""
    yakin = kisi(burun_y=0.45, omuz_y=1.2, kalca_y=1.8)
    yakin[11] = (0.3, 0.95, 0.9)  # bir omuz kadrajın alt kenarında görünür
    assert q.bas_kesik_mi(yakin, THR) is False


def test_govde_gorunmezse_kisi_yok():
    assert q.bas_kesik_mi(kisi(gor=0.1), THR) is None


def test_check_head_crop_oran_esigi(sahte_kareler):
    kesik, iyi = kisi(burun_y=-0.05, omuz_y=0.08), kisi()
    r = q.check_head_crop("v.mp4", THR, poz_dizisi([kesik], [kesik], [iyi]))
    assert not r["pass"] and r["error"].startswith("head_cropped") and r["cropped_frames"] == 4
    r = q.check_head_crop("v.mp4", THR, poz_dizisi([iyi], [iyi], [iyi], [iyi], [iyi], [kesik]))
    assert r["pass"] and r["cropped_frames"] == 1  # tek kare (1/6) gürültü sayılır


def test_iki_kisiden_biri_kesikse_kare_kesik(sahte_kareler):
    """ab18 gibi iki kişilik sahnede bir kişinin başı kesikse kare kesik sayılır."""
    r = q.check_head_crop("v.mp4", THR, poz_dizisi([kisi(x=0.3), kisi(burun_y=-0.05, omuz_y=0.08, x=0.7)]))
    assert not r["pass"]


def test_insansiz_sahne_atlanir(sahte_kareler):
    r = q.check_head_crop("v.mp4", THR, poz_dizisi([]))
    assert r["pass"] and r["skipped"] and r["reason"] == "insan_yok"
    assert q.check_anatomy("v.mp4", THR, poz_dizisi([]))["reason"] == "insan_yok"


def test_poz_yoksa_ya_da_hata_verirse_atlanir(sahte_kareler):
    assert q.check_head_crop("v.mp4", THR)["reason"] == "poz_yok"

    def patla(yollar):
        raise RuntimeError("model yok")
    r = q.check_anatomy("v.mp4", THR, patla)
    assert r["pass"] and r["skipped"] and "poz_hatasi" in r["reason"]


# --- anatomi -------------------------------------------------------------------------------
def test_normal_hareket_anomali_degil(sahte_kareler):
    """Kol hafifçe kısalıp uzuyor (2B izdüşüm): anomali sayılmaz."""
    r = q.check_anatomy("v.mp4", THR, poz_dizisi([kisi(kol=0.15)], [kisi(kol=0.12)], [kisi(kol=0.16)]))
    assert r["pass"], r


def test_sol_sag_asimetri(sahte_kareler):
    """Bir ön kol diğerinin ~4 katı: uzamış/erimiş uzuv."""
    r = q.check_anatomy("v.mp4", THR, poz_dizisi([kisi(kol=0.15, sag_kol=0.6)]))
    assert not r["pass"] and "asimetri" in r["error"] and r["asymmetry"][0]["uzuv"] == "on_kol"


def test_uzuv_sicramasi(sahte_kareler):
    """Tek kişide ön kol kareler arasında gövdeye göre 4 kat uzayıp kısalıyor (morph)."""
    r = q.check_anatomy("v.mp4", THR, poz_dizisi([kisi(kol=0.1, sag_kol=0.1)], [kisi(kol=0.45, sag_kol=0.45)]))
    assert not r["pass"] and "sicrama" in r["error"]


def test_tek_kare_anomali_gurultu(sahte_kareler):
    kotu, iyi = kisi(kol=0.15, sag_kol=0.6), kisi()
    r = q.check_anatomy("v.mp4", THR, poz_dizisi(*([[iyi]] * 5 + [[kotu]])))
    assert r["pass"] and len(r["asymmetry"]) == 1


# --- run_vision_qc + re-roll ---------------------------------------------------------------
def test_run_vision_qc_kesik_bas_reroll(monkeypatch, sahte_kareler):
    for ad in ("check_integrity", "check_flicker", "check_sharpness"):
        monkeypatch.setattr(q, ad, lambda *a, **k: {"pass": True})
    cagri = {"n": 0}

    def poz(yollar):
        cagri["n"] += 1
        return [[kisi(burun_y=-0.05, omuz_y=0.08)] for _ in yollar]

    r = q.run_vision_qc("v.mp4", poz=poz)
    assert not r["pass"] and r["reroll"] and any(e.startswith("head_cropped") for e in r["errors"])
    assert cagri["n"] == 1  # kadraj ve anatomi aynı poz sonucunu paylaşır
    assert q.reroll_karari(r, 1, max_deneme=4) and q.reroll_karari(r, 3, max_deneme=4)
    assert not q.reroll_karari(r, 4, max_deneme=4)  # ilk üretim + en çok 3 re-roll


def test_run_vision_qc_poz_yoksa_kontroller_atlanir(monkeypatch):
    for ad in ("check_integrity", "check_flicker", "check_sharpness"):
        monkeypatch.setattr(q, ad, lambda *a, **k: {"pass": True})
    r = q.run_vision_qc("v.mp4")
    assert r["pass"] and r["checks"]["head_crop"]["skipped"] and r["checks"]["anatomy"]["skipped"]


def test_poz_skorlayici_mediapipe_tasks_api():
    """MediaPipe Tasks API (PoseLandmarker, IMAGE modu, iki kişi); eski mp.solutions değil."""
    s = (Path(q.__file__)).read_text(encoding="utf-8")
    govde = s[s.index("def poz_skorlayici("):s.index("def run_vision_qc(")]
    assert "PoseLandmarker.create_from_options" in govde and "num_poses=kisi_sayisi" in govde
    assert "mp.solutions" not in govde


def test_buyutmeden_once_calisir():
    """QC + re-roll SeedVR2/ESRGAN büyütmesinden ÖNCE: büyütme yalnız _uret_birlestir_vision'dan sonra."""
    s = (Path(q.__file__).parent / "server_main.py").read_text(encoding="utf-8")
    for bas in ("async def _run_generate_job", "async def generate(req"):
        govde = s[s.index(bas):]
        assert govde.index("_uret_birlestir_vision(") < govde.index("workers._hd60_worker")


def test_workers_poz_baglantisi_ve_deneme_siniri():
    """Tüm akış workers'a bağlı: _vision_qc_worker poz çıkarıcıyı geçirir; varsayılan 1 + 1 re-roll (MAX_RETRY=2)."""
    s = (Path(q.__file__).parent / "workers.py").read_text(encoding="utf-8")
    assert "scorer=_vision_skorlayici(), poz=_vision_poz())" in s
    assert "VISION_MAX_DENEME = 2" in s
    govde = s[s.index("def _vision_poz("):s.index("def _vision_qc_metni(")]
    assert 'MERT_VISION_POZ' in govde and "_VISION_POZ = False" in govde  # kapatılabilir, hata önbelleklenir
