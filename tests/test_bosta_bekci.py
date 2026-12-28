"""Bakiye koruma bekçisi: GPU boşta kalınca uyarı, isteğe bağlı pod durdurma. GPU'suz, gerçek pod durdurmaz."""
import asyncio
import sys
import threading
import types
from pathlib import Path

import pytest

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"
sys.path.insert(0, str(RUNPOD))
import bosta_bekci as bb  # noqa: E402


def _state(**kw):
    s = types.SimpleNamespace(_GPU_LOCK=asyncio.Lock(), _IS_SIRASI=None, _pending_gpu_requests=0,
                              _MODEL_LOADING=False, _jobs={}, _jobs_lock=threading.Lock())
    for k, v in kw.items():
        setattr(s, k, v)
    return s


class _Saat:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


@pytest.fixture(autouse=True)
def _env(monkeypatch):
    monkeypatch.delenv("BOSTA_UYARI_DK", raising=False)
    monkeypatch.delenv("BOSTA_DURDUR", raising=False)


def _bekci(state, saat):
    loglar, durdurmalar = [], []
    b = bb.Bekci(state, saat=saat, log=loglar.append,
                 durdur=lambda log: durdurmalar.append(1) or True)
    return b, loglar, durdurmalar


@pytest.mark.parametrize("kw", [
    {"_pending_gpu_requests": 1}, {"_MODEL_LOADING": True},
    {"_jobs": {"a": {"status": "running"}}}, {"_jobs": {"a": {"status": "queued"}}},
])
def test_mesgul_durumlari(kw):
    assert bb.mesgul_mu(_state(**kw))


def test_bitmis_isler_mesgul_sayilmaz():
    assert not bb.mesgul_mu(_state(_jobs={"a": {"status": "done"}, "b": {"status": "error"}}))


def test_kilit_tutuluyken_mesgul():
    s = _state()

    async def _k():
        async with s._GPU_LOCK:
            return bb.mesgul_mu(s)
    assert asyncio.run(_k())


def test_10_dk_bosta_bir_kez_uyarir_durdurmaz():
    saat = _Saat()
    s = _state()
    b, loglar, durdurmalar = _bekci(s, saat)
    saat.t += 9 * 60
    b.kontrol()
    assert loglar == []
    saat.t += 61
    b.kontrol(); b.kontrol()
    assert len(loglar) == 1 and "10 dk boşta" in loglar[0] and "BOSTA_DURDUR=1" in loglar[0]
    assert durdurmalar == []  # varsayılan: yalnız uyarı


def test_is_gelince_sayac_sifirlanir_ve_yeniden_uyarir():
    saat = _Saat()
    s = _state()
    b, loglar, _ = _bekci(s, saat)
    saat.t += 700; b.kontrol()
    s._pending_gpu_requests = 1; saat.t += 5; b.kontrol()
    assert b.bosta_sn() == 0.0
    s._pending_gpu_requests = 0; saat.t += 300; b.kontrol()
    assert len(loglar) == 1           # yeni boşta dönem henüz 5 dk
    saat.t += 301; b.kontrol()
    assert len(loglar) == 2


def test_durdurma_acikken_bir_kez_durdurur(monkeypatch):
    monkeypatch.setenv("BOSTA_DURDUR", "1")
    monkeypatch.setenv("BOSTA_UYARI_DK", "2")
    saat = _Saat()
    b, loglar, durdurmalar = _bekci(_state(), saat)
    saat.t += 121; b.kontrol(); saat.t += 600; b.kontrol()
    assert durdurmalar == [1] and "durduruluyor" in loglar[0]


def test_runpodctl_yoksa_durdurma_false(monkeypatch):
    monkeypatch.setenv("RUNPOD_POD_ID", "abc")
    monkeypatch.setattr(bb.shutil, "which", lambda ad: None)
    loglar = []
    assert bb.runpod_durdur(log=loglar.append) is False and "runpodctl yok" in loglar[0]


def test_runpod_durdur_dogru_komut(monkeypatch):
    monkeypatch.setenv("RUNPOD_POD_ID", "abc123")
    monkeypatch.setattr(bb.shutil, "which", lambda ad: "/usr/bin/runpodctl")
    cagri = []

    def kos(cmd, **k):
        cagri.append(cmd)
        return types.SimpleNamespace(returncode=0, stdout="", stderr="")
    monkeypatch.setattr(bb.subprocess, "run", kos)
    assert bb.runpod_durdur(log=lambda m: None) is True
    assert cagri == [["/usr/bin/runpodctl", "stop", "pod", "abc123"]]  # stop: terminate DEĞİL


def test_bozuk_esik_varsayilan(monkeypatch):
    monkeypatch.setenv("BOSTA_UYARI_DK", "abc")
    assert bb.esik_sn() == 600.0


def test_kontrol_hatasi_donguyu_dusurmez(monkeypatch):
    b, loglar, _ = _bekci(_state(), _Saat())
    monkeypatch.setattr(b, "kontrol", lambda: (_ for _ in ()).throw(RuntimeError("x")))

    async def _k():
        t = asyncio.create_task(b.dongu(aralik=0.01))
        for _ in range(500):                   # sabit 0,05 sn yavaş denetim makinesinde yetmedi: ikinci tur görülene dek
            if len(loglar) > 1:
                break
            await asyncio.sleep(0.01)
        t.cancel()
    asyncio.run(_k())
    assert sum("kontrol hatası" in m for m in loglar) > 1       # ilk hatadan sonra döngü sürdü


def test_durdurma_event_loopu_bloklamaz(monkeypatch):
    """runpodctl (subprocess, 60 sn'ye kadar) çalışırken diğer istekler beklemesin (KK P1)."""
    import time
    monkeypatch.setenv("BOSTA_DURDUR", "1")
    monkeypatch.setenv("BOSTA_UYARI_DK", "1")
    saat = _Saat()
    durdurmalar = []
    b = bb.Bekci(_state(), saat=saat, log=lambda m: None,
                 durdur=lambda log: time.sleep(0.5) or durdurmalar.append(1) or True)
    saat.t += 61
    tikler = []

    async def _k():
        t = asyncio.create_task(b.dongu(aralik=0.01))
        for _ in range(20):                    # durdurma sürerken loop dönmeye devam etmeli
            await asyncio.sleep(0.01)
            tikler.append(time.monotonic())
        for _ in range(500):                   # yavaş denetim makinesinde sabit 0,6 sn yetmeyebilir
            if b.durduruldu:
                break
            await asyncio.sleep(0.01)
        t.cancel()
    asyncio.run(_k())
    assert durdurmalar == [1] and b.durduruldu
    ara = max(y - x for x, y in zip(tikler, tikler[1:]))
    assert ara < 0.45, ara   # bloklasaydı bir ara >= 0,5 sn olurdu


def test_sunucu_baglantisi():
    sm = (RUNPOD / "server_main.py").read_text(encoding="utf-8")
    assert "_BEKCI = bosta_bekci.Bekci(state)" in sm and '"bosta_sn":' in sm
    # Dinamik kopya (13 Ara, Mert kuralı): tek tek isim yazılmıyor, video/runpod/*.py glob'u
    # bosta_bekci.py'yi otomatik kapsar — dosyanın o dizinde olduğunu doğrulamak yeterli.
    sh = (RUNPOD / "sunucu_baslat.sh").read_text(encoding="utf-8")
    assert 'for SRC in "$LOCAL_REPO"/video/runpod/*.py' in sh
    assert (RUNPOD / "bosta_bekci.py").is_file()
