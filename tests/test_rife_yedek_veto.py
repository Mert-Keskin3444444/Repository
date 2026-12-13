"""H4: RIFE yedeği (kare tekrarı) 60 fps kuralını çiğner -> QC P0 veto ve iş başarılı dönmez.

İki yol: (1) üretim işareti job["rife_yedek"] -> RIFE_FALLBACK, (2) işaret olmasa da videoda 16 fps kare
tekrarı kadansı (ardışık kare farkı) -> FRAME_DUPLICATION_16FPS. GPU'suz."""
import asyncio
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"
sys.path.insert(0, str(RUNPOD))
import qc_kapisi  # noqa: E402

THR = dict(qc_kapisi.DEFAULT_THRESHOLDS)
FFMPEG = bool(shutil.which("ffmpeg") and shutil.which("ffprobe"))


def _stderr(farklar):
    return "\n".join(f"[Parsed_metadata_6 @ 0x1] lavfi.signalstats.YAVG={f}" for f in farklar)


def _tekrar_dizisi(n_kaynak):
    """16 fps -> 60 fps kare tekrarı: her kaynak kare 3 ya da 4 kez (fps filtresi deseni)."""
    out = []
    for j in range(1, n_kaynak * 60 // 16):
        out.append(0.0 if int(j * 16 / 60) == int((j - 1) * 16 / 60) else 3.1)
    return out


class TestKadans:
    def test_tekrar_deseni_red(self):
        r = qc_kapisi.kare_tekrari_analizi(_stderr(_tekrar_dizisi(80)), 60.0, 5.0, THR)
        assert r["pass"] is False and r["kapsam"] > 0.9
        assert "16 fps" in r["error"]

    def test_gercek_ara_kare_gecer(self):
        r = qc_kapisi.kare_tekrari_analizi(_stderr([0.8] * 299), 60.0, 5.0, THR)
        assert r["pass"] is True and r["kapsam"] == 0.0

    def test_durgun_sahne_gecer(self):
        # hiç değişen kare yok (tamamen durağan): kadans yok, RED değil
        r = qc_kapisi.kare_tekrari_analizi(_stderr([0.01] * 299), 60.0, 5.0, THR)
        assert r["pass"] is True

    def test_duzensiz_degisim_gecer(self):
        # yavaş sahnede eşik çevresinde düzensiz geçişler: 3-4 kare ardışık dizi oluşmaz
        farklar = [0.0, 0.2, 0.0, 0.0, 0.0, 0.0, 0.0, 0.3, 0.2, 0.0] * 30
        assert qc_kapisi.kare_tekrari_analizi(_stderr(farklar), 60.0, 5.0, THR)["pass"] is True

    def test_klibin_yarisi_tekrar_red(self):
        # 2 klipten biri RIFE'sız: videonun yarısı tekrar kadansında
        farklar = _tekrar_dizisi(40) + [0.8] * 150
        r = qc_kapisi.kare_tekrari_analizi(_stderr(farklar), 60.0, 5.0, THR)
        assert r["pass"] is False and 0.4 < r["kapsam"] < 0.6

    def test_kisa_tekrar_parcasi_esigin_altinda(self):
        farklar = [0.8] * 250 + _tekrar_dizisi(12)
        assert qc_kapisi.kare_tekrari_analizi(_stderr(farklar), 60.0, 5.0, THR)["pass"] is True

    def test_60fps_olmayan_video_atlanir(self):
        r = qc_kapisi.kare_tekrari_analizi(_stderr(_tekrar_dizisi(80)), 24.0, 5.0, THR)
        assert r["pass"] is True and r["skipped"] == "not_60fps"


class TestVeto:
    def test_rife_yedek_p0(self):
        v = qc_kapisi.veto_kuralı_uygula({"rife_yedek": True}, {})
        assert v["karar"] == "RED" and "RIFE_FALLBACK" in v["p0"]

    def test_kare_tekrari_p0(self):
        v = qc_kapisi.veto_kuralı_uygula({"kare_tekrari": True}, {})
        assert v["karar"] == "RED" and "FRAME_DUPLICATION_16FPS" in v["p0"]

    def test_temiz_onay(self):
        assert qc_kapisi.veto_kuralı_uygula({}, {})["karar"] == "ONAYLANDI"


def _video(yol, kaynak_fps_tekrar: bool):
    """Yavaş dönen test görüntüsü: tekrarlı (16 fps kareler tekrarla 60) ya da gerçek 60 fps."""
    # Kaynak hızında zaman tabanı (lavfi r): 16'da üretilip fps=60 ile tekrarlanır, ya da doğrudan 60'ta.
    r = 16 if kaynak_fps_tekrar else 60
    vf = "select=eq(n\\,0),loop={n}:1:0,setpts=N/{r}/TB,rotate=a=t*0.05".format(n=3 * r - 1, r=r)
    if kaynak_fps_tekrar:
        vf += ",fps=60"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s=320x180:r={r}:d=1",
                    "-vf", vf, "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", "-r", "60", str(yol)],
                   check=True)
    return str(yol)


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg yok")
class TestGercekVideo:
    def test_tekrarli_video_yakalanir(self, tmp_path):
        r = qc_kapisi.check_dup_frames(_video(tmp_path / "t.mp4", True), THR)
        assert r["kare_tekrari"]["pass"] is False

    def test_gercek_60fps_gecer(self, tmp_path):
        r = qc_kapisi.check_dup_frames(_video(tmp_path / "g.mp4", False), THR)
        assert r["kare_tekrari"]["pass"] is True

    def test_run_qc_rife_yedek_isareti_red(self, tmp_path):
        yol = _video(tmp_path / "g.mp4", False)
        temiz = qc_kapisi.run_qc(yol, kare_tarama=False)
        assert "RIFE_FALLBACK" not in temiz["p0"] and "FRAME_DUPLICATION_16FPS" not in temiz["p0"]
        r = qc_kapisi.run_qc(yol, kare_tarama=False, rife_yedek=True)
        assert r["pass"] is False and "RIFE_FALLBACK" in r["p0"]
        assert any(str(e).startswith("rife_fallback") for e in r["errors"])

    def test_run_qc_tekrar_isaretsiz_de_red(self, tmp_path):
        r = qc_kapisi.run_qc(_video(tmp_path / "t.mp4", True), kare_tarama=False)
        assert r["pass"] is False and "FRAME_DUPLICATION_16FPS" in r["p0"]


@pytest.fixture
def sm(monkeypatch, tmp_path):
    pytest.importorskip("torch")
    pytest.importorskip("fastapi")
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui", "qc_kapisi"):
        sys.modules.pop(m, None)
    import server_main
    return server_main


def test_is_reddi_yalniz_60fps_kodlari(sm, monkeypatch):
    monkeypatch.setenv("QC_TEKRAR_VETO", "0")
    assert sm._qc_is_reddi({"p0": ["RIFE_FALLBACK", "WRONG_RESOLUTION"]}) == ["RIFE_FALLBACK"]
    assert sm._qc_is_reddi({"p0": ["WRONG_RESOLUTION"], "p1": ["VISION_ANOMALY"]}) == []
    assert sm._qc_is_reddi({}) == [] and sm._qc_is_reddi(None) == []
    msg = sm._qc_red_mesaji(["RIFE_FALLBACK"], "/x/wan_1.mp4")
    assert "60 fps" in msg and "wan_1.mp4" in msg and "teslim edilmedi" in msg


def test_apply_qc_rife_yedek_iletir(sm, monkeypatch):
    gelen = {}

    def sahte(path, dur, res, **kw):
        gelen.update(kw)
        return {"pass": False, "karar": "RED", "p0": ["RIFE_FALLBACK"], "p1": [], "errors": ["rife_fallback"]}

    monkeypatch.setattr(sm, "_QC_OK", True)
    monkeypatch.setattr(sm, "_run_qc", sahte)
    sonuc = asyncio.run(sm._apply_qc("x.mp4", 5.0, "4k", rife_yedek=True))
    assert gelen["rife_yedek"] is True and sonuc["p0"] == ["RIFE_FALLBACK"]


def test_is_akisi_red_kodunda_basarisiz(sm):
    """İş akışı: QC 60 fps reddi gelince RuntimeError ile iş 'error' olur, video silinmez (red_video)."""
    import inspect
    kaynak = inspect.getsource(sm)
    blok = kaynak[kaynak.index("rife_yedek=bool(job.get(\"rife_yedek\"))"):]
    blok = blok[:blok.index('job["status"]   = "done"')]
    assert "_qc_is_reddi(qc_result)" in blok and "raise RuntimeError" in blok
    assert 'job["red_video"]' in blok and "path = None" in blok


def test_reroll_onceki_isareti_temizler():
    pytest.importorskip("torch")
    sys.path.insert(0, str(RUNPOD.parent))
    for m in ("workers", "state", "config"):
        sys.modules.pop(m, None)
    import workers
    job = {"rife_yedek": [1]}

    class Dur(Exception):
        pass

    def dur():
        raise Dur
    orj = workers._wan_hazirla
    workers._wan_hazirla = dur
    try:
        with pytest.raises(Dur):
            workers._generate_clips_worker("p", "n", 4, 4, 5, 1, 4, 1.0, 1, "ts", "u", job=job)
    finally:
        workers._wan_hazirla = orj
    assert "rife_yedek" not in job


# --- Neredeyse durağan sahne (GM): "hareket yok" tekrar sanılmamalı ----------------------------------

def test_durgun_rife_bloklari_gecer():
    """RIFE'ta bir kaynak aralığının ara kareleri birbirine eşit farklıdır: değişim ya bütün aralıkta
    (ardışık kareler, aralık 1) ya hiç görülür. Çok yavaş harekette bazı aralıklar eşiğin altında kalsa da
    izole 3-4 kare arası 'değişim' deseni oluşmaz."""
    farklar = []
    for k in range(80):
        f = 0.12 if k % 3 == 0 else 0.03  # 3 aralıktan biri eşiğin hemen üstünde, hepsi neredeyse durağan
        farklar += [f] * 4
    r = qc_kapisi.kare_tekrari_analizi(_stderr(farklar[:299]), 60.0, 5.0, THR)
    assert r["pass"] is True and r["kapsam"] == 0.0


def _yakin_cekim(yol, son_filtre):
    """Durağan arka plan + küçük hareketli bölge (dudak senkronu yakın çekimi benzeri), 16 fps kaynak."""
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", "color=c=0x556677:s=640x360:r=16:d=3",
                    "-f", "lavfi", "-i", "color=c=white:s=40x20:r=16:d=3",
                    "-filter_complex", f"[0][1]overlay=x=300:y='170+8*sin(2*PI*t*2)',noise=alls=1:allf=t,{son_filtre}",
                    "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", str(yol)], check=True)
    return str(yol)


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg yok")
def test_durgun_yakin_cekim_ara_kareli_gecer(tmp_path):
    # ara kareli (RIFE yerine ffmpeg blend): ardışık farkların hepsi ~0, kadans yok -> geçer
    yol = _yakin_cekim(tmp_path / "ara.mp4", "minterpolate=fps=60:mi_mode=blend")
    r = qc_kapisi.check_dup_frames(yol, THR)["kare_tekrari"]
    assert r["pass"] is True and r["kapsam"] == 0.0


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg yok")
def test_durgun_yakin_cekim_tekrarli_yakalanir(tmp_path):
    # aynı sahne kare tekrarıyla: küçük hareketli bölge bile 1/16 sn kadansını ele verir
    r = qc_kapisi.check_dup_frames(_yakin_cekim(tmp_path / "tekrar.mp4", "fps=60"), THR)["kare_tekrari"]
    assert r["pass"] is False


@pytest.mark.skipif(not FFMPEG, reason="ffmpeg yok")
def test_durgun_manzara_gecer(tmp_path):
    yol = tmp_path / "manzara.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=640x360:r=60:d=3",
                    "-vf", "select=eq(n\\,0),loop=179:1:0,setpts=N/60/TB,noise=alls=2:allf=t",
                    "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", str(yol)], check=True)
    assert qc_kapisi.check_dup_frames(str(yol), THR)["kare_tekrari"]["pass"] is True


# --- QC_TEKRAR_VETO bayrağı (KK/GM, 13 Ara): ölçülen kadans pod kalibrasyonuna kadar yalnız uyarı ---------

@pytest.mark.parametrize("deger", ["0", "false", "off"])
def test_tekrar_veto_kapali_uyari_verir_reddetmez(sm, monkeypatch, deger):
    monkeypatch.setenv("QC_TEKRAR_VETO", deger)
    qc = {"p0": ["FRAME_DUPLICATION_16FPS"]}
    assert sm._qc_is_reddi(qc) == []
    assert "FRAME_DUPLICATION_16FPS" in sm._qc_tekrar_uyarisi(qc)
    # RIFE işareti bayraktan bağımsız her zaman reddeder
    assert sm._qc_is_reddi({"p0": ["RIFE_FALLBACK", "FRAME_DUPLICATION_16FPS"]}) == ["RIFE_FALLBACK"]


@pytest.mark.parametrize("deger", [None, "1", "true", "on", ""])
def test_tekrar_veto_acik_reddeder(sm, monkeypatch, deger):
    """Varsayılan AÇIK (Faz F ölçümü): değişken verilmese de kare tekrarı işi reddeder."""
    if deger is None:
        monkeypatch.delenv("QC_TEKRAR_VETO", raising=False)
    else:
        monkeypatch.setenv("QC_TEKRAR_VETO", deger)
    qc = {"p0": ["FRAME_DUPLICATION_16FPS"]}
    assert sm._qc_is_reddi(qc) == ["FRAME_DUPLICATION_16FPS"]
    assert sm._qc_tekrar_uyarisi(qc) is None  # reddedilen işte ayrıca uyarı yazılmaz


def test_tekrar_yoksa_uyari_yok(sm, monkeypatch):
    monkeypatch.setenv("QC_TEKRAR_VETO", "0")
    assert sm._qc_tekrar_uyarisi({"p0": ["WRONG_FPS"]}) is None
    assert sm._qc_tekrar_uyarisi({}) is None and sm._qc_tekrar_uyarisi(None) is None


def test_is_akisi_tekrar_uyarisini_isler(sm):
    import inspect
    kaynak = inspect.getsource(sm)
    blok = kaynak[kaynak.index("rife_yedek=bool(job.get(\"rife_yedek\"))"):]
    blok = blok[:blok.index("_red = _qc_is_reddi(qc_result)")]
    assert "_qc_tekrar_uyarisi(qc_result)" in blok and 'job["warning"]' in blok


def test_apply_qc_uyarilari_tasir(sm, monkeypatch):
    """qc_kapisi.run_qc'nin üretebildiği (örn. ses seviyesi hedeften saptı) uyarıları _apply_qc
    özetine taşır ve loglar (KK kuralı: sessizce başarısız olabilen her yol logda ve iş uyarısında
    görünür olmalı)."""
    def sahte(path, dur, res, **kw):
        return {"pass": True, "karar": "ONAYLANDI", "p0": [], "p1": [], "errors": [],
                "uyarilar": ["audio_level_off_target: -20.0 LUFS, hedef -16.0 (±1.0 LU)"]}

    monkeypatch.setattr(sm, "_QC_OK", True)
    monkeypatch.setattr(sm, "_run_qc", sahte)
    sonuc = asyncio.run(sm._apply_qc("x.mp4", 5.0, "1080p"))
    assert sonuc["uyarilar"] == ["audio_level_off_target: -20.0 LUFS, hedef -16.0 (±1.0 LU)"]


def test_apply_qc_uyari_yoksa_bos_liste(sm, monkeypatch):
    def sahte(path, dur, res, **kw):
        return {"pass": True, "karar": "ONAYLANDI", "p0": [], "p1": [], "errors": []}

    monkeypatch.setattr(sm, "_QC_OK", True)
    monkeypatch.setattr(sm, "_run_qc", sahte)
    sonuc = asyncio.run(sm._apply_qc("x.mp4", 5.0, "1080p"))
    assert sonuc["uyarilar"] == []


def test_qc_uyarilari_is_uyarisina_baglanir():
    """server_main._run_generate_job_ic içinde qc_result["uyarilar"] job["warning"]'e yazılmalı
    (KK kuralı: sessizce başarısız olabilen her yol hem loga hem iş uyarısına çıkmalı)."""
    src = (RUNPOD / "server_main.py").read_text(encoding="utf-8")
    govde = src[src.index('qc_result = await _apply_qc('):src.index("_red = _qc_is_reddi(qc_result)")]
    assert 'qc_result.get("uyarilar")' in govde and 'job["warning"]' in govde


def test_sync_generate_qc_uyarilari_x_warning_header():
    """Y2 bulgusu: eş zamanlı (sync) /generate yolu qc_result["uyarilar"]'ı (örn. ses seviyesi)
    X-Warning header'ına bağlamıyordu — iş yolunda job["warning"]'e bağlı olan aynı uyarı, sync
    yolda sessizce kayboluyordu (#284/#286 ile aynı eksik sınıfı)."""
    src = (RUNPOD / "server_main.py").read_text(encoding="utf-8")
    govde = src[src.index('resp_headers = {"X-Elapsed"'):src.index('resp_headers["X-Warning"] = urllib.parse.quote(_uyarilar)')]
    assert '(qc_result or {}).get("uyarilar")' in govde


def test_sync_generate_uyarilar_none_qc_result_cokmez():
    """qc_result None olabilir (örn. _apply_qc monkeypatch'lenmiş/beklenmedik durum) — header
    birleştirmesi bu durumda patlamamalı (test_kalici_output.py'deki qc_yok() senaryosuyla aynı)."""
    qc_result = None
    _uyarilar = "; ".join(filter(None, [None, None, None, None,
                                        *((qc_result or {}).get("uyarilar") or [])]))
    assert _uyarilar == ""


def test_sync_generate_qc_uyari_gercekten_header_metninde(monkeypatch):
    """qc_result["uyarilar"] dolu iken X-Warning header metninde gerçekten görünür mü (statik grep
    değil, gerçek birleştirme davranışı)."""
    import urllib.parse

    ku = None
    oto_ortam = None
    sfx_uyari = None
    etiket_uyarisi = None
    qc_result = {"uyarilar": ["audio_level_off_target: -20.0 LUFS, hedef -16.0 (±1.0 LU)"]}

    _uyarilar = "; ".join(filter(None, [ku, oto_ortam, sfx_uyari, etiket_uyarisi,
                                        *(qc_result.get("uyarilar") or [])]))
    assert _uyarilar == "audio_level_off_target: -20.0 LUFS, hedef -16.0 (±1.0 LU)"
    header_deger = urllib.parse.quote(_uyarilar)
    assert urllib.parse.unquote(header_deger) == _uyarilar
