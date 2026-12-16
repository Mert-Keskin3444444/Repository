"""
qc_kapisi.check_motion_rate — istenmeyen yavaş çekim tespiti.

Birim testler mock'ludur (ffmpeg gerekmez). Entegrasyon testleri ffmpeg ile
sentetik klip üretir; ffmpeg yoksa atlanır.
"""
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RUNPOD_DIR = Path(__file__).parent.parent / "video" / "runpod"
sys.path.insert(0, str(RUNPOD_DIR))

import qc_kapisi

FFMPEG = shutil.which("ffmpeg")
THR = qc_kapisi.DEFAULT_THRESHOLDS


def _yavg_ciktisi(degerler):
    """ffmpeg metadata=print çıktısını taklit eder (ilk kare tblend artığıdır)."""
    return "\n".join(f"lavfi.signalstats.YAVG={v}" for v in [0.0] + list(degerler))


# ---------------------------------------------------------------------------
# Eşikler
# ---------------------------------------------------------------------------

class TestEsikler:
    def test_esikler_var(self):
        assert "hareket_min" in THR and "hareket_suphe" in THR

    def test_suphe_esigi_alt_esikten_buyuk(self):
        assert THR["hareket_suphe"] > THR["hareket_min"] > 0

    def test_veto_listesinde_degil(self):
        """Sakin planlarda da düşük çıkabilir: tek başına QC'yi düşürmemeli."""
        assert "motion_rate" in qc_kapisi.RAPOR_ONLY_KONTROLLER


# ---------------------------------------------------------------------------
# Karar mantığı (mock)
# ---------------------------------------------------------------------------

class TestKarar:
    def _calistir(self, degerler, monkeypatch):
        monkeypatch.setattr(qc_kapisi, "_run",
                            lambda *a, **k: (_yavg_ciktisi(degerler), "", 0))
        return qc_kapisi.check_motion_rate("x.mp4", THR)

    def test_normal_akis_gecer(self, monkeypatch):
        r = self._calistir([2.5, 2.6, 2.4, 2.7], monkeypatch)
        assert r["pass"] and "error" not in r and "warning" not in r

    def test_yavas_cekim_hata_verir(self, monkeypatch):
        r = self._calistir([0.1, 0.12, 0.09, 0.11], monkeypatch)
        assert not r["pass"] and r["error"].startswith("slow_motion:")

    def test_ara_deger_uyari_verir_ama_gecer(self, monkeypatch):
        r = self._calistir([0.8, 0.9, 0.7, 0.85], monkeypatch)
        assert r["pass"] and r["warning"].startswith("slow_motion_suspect:")

    def test_ilk_kare_olcume_katilmaz(self, monkeypatch):
        """tblend ilk kareyi kendisiyle harmanlar (fark 0); ortalamayı düşürmemeli."""
        r = self._calistir([3.0, 3.0], monkeypatch)
        assert r["samples"] == 2
        assert r["motion_per_sample"] == pytest.approx(3.0)

    def test_yetersiz_kare_atlanir(self, monkeypatch):
        r = self._calistir([2.0], monkeypatch)
        assert r["pass"] and r["skipped"]

    def test_timeout_atlanir(self, monkeypatch):
        monkeypatch.setattr(qc_kapisi, "_run", lambda *a, **k: ("", "TIMEOUT", 1))
        r = qc_kapisi.check_motion_rate("x.mp4", THR)
        assert r["pass"] and r["skipped"]

    def test_ffmpeg_hatasi_atlanir(self, monkeypatch):
        monkeypatch.setattr(qc_kapisi, "_run", lambda *a, **k: ("", "bozuk", 1))
        r = qc_kapisi.check_motion_rate("x.mp4", THR)
        assert r["pass"] and r["skipped"]


# ---------------------------------------------------------------------------
# Entegrasyon: gerçek kliplerle
# ---------------------------------------------------------------------------

def _uret(cmd):
    subprocess.run(cmd, check=True, capture_output=True)


@pytest.fixture(scope="module")
def klipler(tmp_path_factory):
    d = tmp_path_factory.mktemp("hareket")
    normal, yavas, donuk = d / "normal.mp4", d / "yavas.mp4", d / "donuk.mp4"
    ortak = ["-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast"]
    _uret(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
           "-i", "testsrc2=size=540x960:rate=16:duration=5", *ortak, str(normal)])
    _uret(["ffmpeg", "-v", "error", "-y", "-i", str(normal),
           "-vf", "setpts=5*PTS", "-t", "5", *ortak, str(yavas)])
    _uret(["ffmpeg", "-v", "error", "-y", "-f", "lavfi",
           "-i", "color=c=0x224466:size=540x960:rate=16:duration=5", *ortak, str(donuk)])
    return {"normal": normal, "yavas": yavas, "donuk": donuk}


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg yok")
class TestGercekKlipler:
    def test_normal_klip_gecer(self, klipler):
        r = qc_kapisi.check_motion_rate(str(klipler["normal"]), THR)
        assert r.get("pass") and not r.get("skipped"), r
        assert r["motion_per_sample"] > THR["hareket_suphe"], r

    def test_yavaslatilmis_klip_isaretlenir(self, klipler):
        """5 kat yavaşlatılmış klip işaretlenmeli.

        Hard-fail beklenmiyor: eşik bilerek düşük (0.35), çünkü sakin bir plan da
        düşük ölçülür ve her düşük değere yeniden üretim boşa GPU harcar. Yüksek
        hareketli bir kaynak 5 kat yavaşlatılınca bile şüphe bandında kalabilir;
        asıl beklenti, normal akış sayılmaması."""
        r = qc_kapisi.check_motion_rate(str(klipler["yavas"]), THR)
        assert r.get("error") or r.get("warning"), r
        assert r["motion_per_sample"] < THR["hareket_suphe"], r

    def test_donuk_klip_yakalanir(self, klipler):
        r = qc_kapisi.check_motion_rate(str(klipler["donuk"]), THR)
        assert not r["pass"], r
        assert r["motion_per_sample"] < 0.05, r

    def test_ayni_kaynak_yavaslatilinca_dusuk_olculur(self, klipler):
        """Ölçüm içerikten değil hızdan etkilenmeli: aynı kaynak, iki hız."""
        hizli = qc_kapisi.check_motion_rate(str(klipler["normal"]), THR)["motion_per_sample"]
        agir = qc_kapisi.check_motion_rate(str(klipler["yavas"]), THR)["motion_per_sample"]
        assert hizli > agir * 2, (hizli, agir)
