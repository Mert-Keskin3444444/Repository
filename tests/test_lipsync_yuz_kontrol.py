"""Sesli üretimde yüz yoksa Wan VRAM'den silinip ~100 s'de geri yüklenmemeli (A40, 6 Ara:
köpek videosunda LatentSync 'Videoda yüz tespit edilemedi' ile düştü, PIPE boşuna silindi).
Ön kontrol LatentSync'in kendi algılayıcısıyla örnek karelere bakar."""
import asyncio
import importlib
import subprocess
import sys
import types
from pathlib import Path

import pytest

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"


def _yuz_kontrol_modulu():
    spec = importlib.util.spec_from_file_location("yuz_kontrol", RUNPOD / "yuz_kontrol.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


@pytest.mark.parametrize("n,k,beklenen", [
    (0, 8, []),
    (1, 8, [0]),
    (5, 8, [0, 1, 2, 3, 4]),
    (301, 8, [0, 43, 86, 129, 171, 214, 257, 300]),
    (100, 1, [50]),
])
def test_ornek_indisleri_bastan_sona_esit_aralikli(n, k, beklenen):
    assert _yuz_kontrol_modulu().ornek_indisleri(n, k) == beklenen


def test_kontrol_yapilamazsa_cikis_1(tmp_path, monkeypatch):
    """decord/LatentSync yoksa (ör. CI) lipsync engellenmemeli: çıkış 1."""
    monkeypatch.setenv("LATENTSYNC_DIR", str(tmp_path))
    r = subprocess.run([sys.executable, str(RUNPOD / "yuz_kontrol.py"), str(tmp_path / "yok.mp4")],
                       capture_output=True, text=True)
    assert r.returncode == 1 and "YUZ=hata" in r.stdout


# --------------------------------------------------------------------- sunucu tarafı
torch = pytest.importorskip("torch")
pytest.importorskip("fastapi")
pytest.importorskip("PIL")


@pytest.fixture
def sm(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD.parent.parent / "video"))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui"):
        sys.modules.pop(m, None)
    server_main = importlib.import_module("server_main")
    return server_main


@pytest.mark.parametrize("kod,beklenen", [(0, True), (2, False), (1, None), (137, None)])
def test_yuz_kontrol_worker_cikis_kodlari(sm, monkeypatch, tmp_path, kod, beklenen):
    w = sm.workers
    betik = tmp_path / "yuz_kontrol.py"
    betik.write_text("")
    monkeypatch.setattr(w.config, "RUNPOD_DIR", str(tmp_path))
    monkeypatch.setattr(w, "LATENTSYNC_PY", sys.executable)
    monkeypatch.setattr(w.subprocess, "run",
                        lambda *a, **k: types.SimpleNamespace(returncode=kod, stdout="YUZ=x", stderr=""))
    assert w._yuz_kontrol_worker("v.mp4") is beklenen


def test_yuz_kontrol_betigi_yoksa_none(sm, monkeypatch, tmp_path):
    monkeypatch.setattr(sm.workers.config, "RUNPOD_DIR", str(tmp_path))
    assert sm.workers._yuz_kontrol_worker("v.mp4") is None


def _pipeline(sm, monkeypatch, tmp_path, yuz):
    w = sm.workers
    olaylar = []
    video = tmp_path / "wan.mp4"
    video.write_bytes(b"v")
    ses = tmp_path / "ses.wav"
    ses.write_bytes(b"a")
    monkeypatch.setattr(sm.state, "PIPE", object(), raising=False)
    monkeypatch.setattr(sm.state, "_PIPE_RELOAD_FAILED", False, raising=False)
    sm.state._GPU_LOCK = asyncio.Lock()
    monkeypatch.setattr(w, "_audio_duration", lambda p: 1.0)
    monkeypatch.setattr(w, "_yuz_kontrol_worker", lambda p: olaylar.append("kontrol") or yuz)
    monkeypatch.setattr(w, "_wan_lipsync_offload_worker", lambda: olaylar.append("sil"))
    monkeypatch.setattr(w, "_wan_lipsync_reload_worker", lambda: olaylar.append("yukle"))

    def lipsync(v, a, o, s):
        olaylar.append("lipsync")
        Path(o).write_bytes(b"ls")
        return types.SimpleNamespace(returncode=0, stderr="", stdout="")
    monkeypatch.setattr(w, "_lipsync_worker", lipsync)

    def gom(v, a, o):
        olaylar.append("gom")
        Path(o).write_bytes(b"g")
        return types.SimpleNamespace(returncode=0, stderr=b"")
    monkeypatch.setattr(w, "_audio_embed_worker", gom)

    async def calis():
        return await sm._run_tts_lipsync_pipeline(
            "metin", "nötr", "tr", "nötr", 0.0, str(video), "ts", "uid", pre_audio_path=str(ses))
    yol, uyari = asyncio.run(calis())
    return olaylar, yol, uyari


def test_yuz_yoksa_wan_silinmez_ses_gomulur(sm, monkeypatch, tmp_path):
    olaylar, yol, uyari = _pipeline(sm, monkeypatch, tmp_path, yuz=False)
    assert olaylar == ["kontrol", "gom"]
    assert yol.endswith("_sesli.mp4") and Path(yol).exists()
    assert "yüz yok" in uyari


@pytest.mark.parametrize("yuz", [True, None])
def test_yuz_varsa_veya_bilinmiyorsa_lipsync_eskisi_gibi(sm, monkeypatch, tmp_path, yuz):
    monkeypatch.setenv("WAN_TEMBEL_YUKLEME", "0")  # eski davranış: lipsync sonrası hemen diskten yükle
    olaylar, yol, uyari = _pipeline(sm, monkeypatch, tmp_path, yuz=yuz)
    assert olaylar == ["kontrol", "sil", "lipsync", "yukle", "gom"]
    assert uyari is None


def test_tembel_yuklemede_lipsync_sonrasi_wan_is_icinde_yuklenmez(sm, monkeypatch, tmp_path):
    """Faz C: lipsync sonrası ~117 s diskten yükleme işin içinde yapılıyordu; artık iş sonrasına kalır."""
    monkeypatch.delenv("WAN_TEMBEL_YUKLEME", raising=False)
    monkeypatch.setattr(sm.state, "_WAN_TEMBEL_BIRAKILDI", False, raising=False)
    olaylar, yol, uyari = _pipeline(sm, monkeypatch, tmp_path, yuz=True)
    assert olaylar == ["kontrol", "sil", "lipsync", "gom"]
    assert sm.state._WAN_TEMBEL_BIRAKILDI is True


class _Kare:
    def asnumpy(self):
        return self


def _yuz_kontrol_calistir(monkeypatch, tmp_path, capsys, yuzlu):
    """yuz_kontrol.main(): decord ve LatentSync algılayıcısı sahte; yuzlu: yüz bulunan örnek kare sayısı."""
    m = _yuz_kontrol_modulu()
    monkeypatch.setattr(m, "LS_DIR", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    decord = types.ModuleType("decord")
    decord.VideoReader = lambda yol: [_Kare() for _ in range(80)]
    fd = types.ModuleType("latentsync.utils.face_detector")
    sayac = {"n": 0}

    class FaceDetector:
        def __init__(self, device):
            pass

        def __call__(self, kare):
            sayac["n"] += 1
            return ("kutu" if sayac["n"] <= yuzlu else None, None)
    fd.FaceDetector = FaceDetector
    for ad, mod in (("decord", decord), ("latentsync", types.ModuleType("latentsync")),
                    ("latentsync.utils", types.ModuleType("latentsync.utils")),
                    ("latentsync.utils.face_detector", fd)):
        monkeypatch.setitem(sys.modules, ad, mod)
    monkeypatch.setattr(sys, "argv", ["yuz_kontrol.py", str(tmp_path / "v.mp4")])
    kod = m.main()
    return kod, capsys.readouterr().out.strip().splitlines()[-1]


@pytest.mark.parametrize("yuzlu,kod,satir", [(8, 0, "YUZ=var 8/8"), (4, 2, "YUZ=eksik 4/8"), (0, 2, "YUZ=yok 0/8")])
def test_lipsync_icin_her_ornek_karede_yuz_gerekir(monkeypatch, tmp_path, capsys, yuzlu, kod, satir):
    """LatentSync yüzsüz ilk karede düşer. Faz C: 'YUZ=var 4/8' ile lipsync denendi, düştü,
    Wan boşuna silinip ~117 s'de geri yüklendi. Artık tek yüzsüz örnek kare lipsync'i atlatır."""
    assert _yuz_kontrol_calistir(monkeypatch, tmp_path, capsys, yuzlu) == (kod, satir)


@pytest.mark.parametrize("n,beklenen", [(81, 8), (80, 8), (300, 20), (600, 40), (2000, 64), (5, 8)])
def test_varsayilan_ornek_sayisi_kare_sayisiyla_olceklenir(n, beklenen):
    """Mert bulgusu (14 Ara, dikey 9:16 4K): sabit 8 örnek 4K60 (600 kare) gibi uzun videolarda
    çok seyrek kalıp LatentSync'in arada çöktüğü kareyi kaçırıyordu ("YUZ=var 8/8" denip sonra
    yine de "Face not detected" ile düşmüş, Wan boşuna ~100 s'de geri yüklenmiş). Artık kare
    sayısına orantılı örnekleniyor (81/Turbo'da eskisi gibi 8, 600/4K60'ta 40, 64'te tavanlı)."""
    assert _yuz_kontrol_modulu().varsayilan_ornek_sayisi(n) == beklenen


def test_uzun_videoda_eski_sabit_8_ornek_kacirdigi_karede_artik_yakalar(monkeypatch, tmp_path, capsys):
    """600 kareli (4K60 10 sn) bir videoda yüzsüz TEK kare kare 300'de (eski sabit 8 örnekten
    (0,86,171,257,343,429,514,600'e yakın indislerden) tamamen kaçan bir konum) — yeni (40
    örnek) ölçekleme bunu yakalamalı, eski sabit-8 yakalamazdı."""
    m = _yuz_kontrol_modulu()
    monkeypatch.setattr(m, "LS_DIR", str(tmp_path))
    monkeypatch.chdir(tmp_path)
    n = 600

    class _KareIdx:
        def __init__(self, i):
            self.i = i

        def asnumpy(self):
            return self

    decord = types.ModuleType("decord")
    decord.VideoReader = lambda yol: [_KareIdx(i) for i in range(n)]
    fd = types.ModuleType("latentsync.utils.face_detector")

    class FaceDetector:
        def __init__(self, device):
            pass

        def __call__(self, kare):
            # Kare 350-420 arası yüzsüz: eski 8-örnek indisleri (0,86,171,257,342,428,513,599)
            # bu aralığı 342/428 ile çevreliyor ama HİÇBİRİ içine düşmüyor (86 karelik kör nokta).
            return (None if kare.i in range(350, 421) else "kutu", None)
    fd.FaceDetector = FaceDetector
    for ad, mod in (("decord", decord), ("latentsync", types.ModuleType("latentsync")),
                    ("latentsync.utils", types.ModuleType("latentsync.utils")),
                    ("latentsync.utils.face_detector", fd)):
        monkeypatch.setitem(sys.modules, ad, mod)

    eski_indisler = m.ornek_indisleri(n, 8)
    assert not (set(range(350, 421)) & set(eski_indisler)), "eski sabit-8 örnek zaten kaçırmıyorsa test anlamsız"
    yeni_indisler = m.ornek_indisleri(n, m.varsayilan_ornek_sayisi(n))
    assert set(range(350, 421)) & set(yeni_indisler), "yeni otomatik örnekleme de kaçırıyorsa test anlamsız"

    monkeypatch.setattr(sys, "argv", ["yuz_kontrol.py", str(tmp_path / "v.mp4")])
    kod = m.main()
    satir = capsys.readouterr().out.strip().splitlines()[-1]
    assert kod == 2 and satir.startswith("YUZ=eksik"), (
        f"yeni otomatik ölçekli örnekleme (40) 600 kareli videoda eksik yüzü yakalayamadı: {satir}"
    )


def test_sunucu_baslat_yardimci_betikleri_indirir():
    """Dinamik kopya (13 Ara, Mert kuralı): tek tek isim yazılmıyor, video/runpod/*.py glob'u
    .py betiklerini otomatik kapsar; lipsync.sh (.py değil) tek açık istisna olarak kalıyor."""
    metin = (RUNPOD / "sunucu_baslat.sh").read_text(encoding="utf-8")
    assert 'for SRC in "$LOCAL_REPO"/video/runpod/*.py' in metin
    assert 'cp "$LOCAL_REPO/video/runpod/lipsync.sh"' in metin
    for b in ("hd60.py", "renk_duzenle.py", "rife_interp.py", "tts.py", "tts_duygu.py",
              "lipsync.sh", "yuz_kontrol.py"):
        assert (RUNPOD / b).exists(), b
