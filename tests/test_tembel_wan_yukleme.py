"""Tembel Wan yükleme (WAN_TEMBEL_YUKLEME): büyütme/lipsync/SFX için VRAM'den çıkarılan Wan işin İÇİNDE
geri yüklenmez. Faz C pod testi (A40, 13 Ara, job c2b5a78d): tek işte 3 kez diskten yüklendi
(4K sonrası 118.7 s, lipsync sonrası 116.7 s, SFX sonrası 113.2 s = ~349 s boşa). Artık iş bittikten
sonra arka planda (WAN_IS_SONU_ISIT) ya da sonraki üretimin başında (_wan_hazirla) bir kez yüklenir."""
import asyncio
import importlib
import sys
from pathlib import Path

import pytest

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"
torch = pytest.importorskip("torch")
pytest.importorskip("fastapi")
pytest.importorskip("PIL")


@pytest.fixture
def sm(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD.parent.parent / "video"))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui"):
        sys.modules.pop(m, None)
    monkeypatch.delenv("WAN_TEMBEL_YUKLEME", raising=False)
    monkeypatch.delenv("WAN_IS_SONU_ISIT", raising=False)
    s = importlib.import_module("server_main")
    s.state._WAN_TEMBEL_BIRAKILDI = False
    s.state._PIPE_RELOAD_FAILED = False
    s.state._RELOAD_TASK = None
    return s


@pytest.fixture
def olaylar(sm, monkeypatch):
    w = sm.workers
    kayit = []

    def diskten():
        kayit.append("disk")
        sm.state.PIPE = object()
    monkeypatch.setattr(w, "_wan_lipsync_reload_worker", diskten)
    monkeypatch.setattr(w, "_wan_gpu_reload_worker", lambda: kayit.append("gpu"))
    monkeypatch.setattr(w, "_offload_hook_var", lambda p: False)
    return kayit


def test_is_sonu_worker_tembelde_yuklemez(sm, olaylar):
    w = sm.workers
    w._wan_is_sonu_worker()
    w._wan_lipsync_is_sonu_worker()
    assert olaylar == []
    assert sm.state._WAN_TEMBEL_BIRAKILDI is True


def test_tembel_kapaliysa_eski_davranis(sm, olaylar, monkeypatch):
    monkeypatch.setenv("WAN_TEMBEL_YUKLEME", "0")
    w = sm.workers
    w._wan_is_sonu_worker()
    w._wan_lipsync_is_sonu_worker()
    assert olaylar == ["gpu", "disk"]
    assert sm.state._WAN_TEMBEL_BIRAKILDI is False


def test_hazirla_silinmis_wani_diskten_bir_kez_yukler(sm, olaylar, monkeypatch):
    monkeypatch.setattr(sm.state, "PIPE", None)
    sm.state._WAN_TEMBEL_BIRAKILDI = True
    sm.workers._wan_hazirla()
    sm.workers._wan_hazirla()  # ikinci üretim: zaten hazır
    assert olaylar == ["disk"]
    assert sm.state._WAN_TEMBEL_BIRAKILDI is False


def test_hazirla_yukleme_basarisizsa_hata_ve_bayrak_kalir(sm, monkeypatch):
    monkeypatch.setattr(sm.state, "PIPE", None)
    monkeypatch.setattr(sm.workers, "_wan_lipsync_reload_worker", lambda: None)  # PIPE None kaldı
    sm.state._WAN_TEMBEL_BIRAKILDI = True
    with pytest.raises(RuntimeError):
        sm.workers._wan_hazirla()
    assert sm.state._WAN_TEMBEL_BIRAKILDI is True  # sonraki istek yeniden dener


def test_hazirla_cpudaki_wani_gpuya_tasir(sm, olaylar, monkeypatch):
    monkeypatch.setattr(sm.state, "PIPE", object())
    monkeypatch.setattr(sm.workers, "_wan_gpuda_mi", lambda p: False)
    sm.state._WAN_TEMBEL_BIRAKILDI = True
    sm.workers._wan_hazirla()
    assert olaylar == ["gpu"]


def test_hazirla_baslangic_yuklemesine_karismaz(sm, olaylar, monkeypatch):
    monkeypatch.setattr(sm.state, "PIPE", None)
    sm.workers._wan_hazirla()  # bayrak yok: başlangıç yüklemesi sürüyor/başarısız (503 yolu)
    assert olaylar == []


def test_faz_c_akisi_is_icinde_yukleme_yok(sm, olaylar, monkeypatch):
    """4K (RAM yetmez → PIPE silinir) → lipsync → SFX: işin içinde hiç yükleme olmamalı."""
    w = sm.workers
    monkeypatch.setattr(sm.state, "PIPE", object())

    def sil():
        olaylar.append("sil")
        sm.state.PIPE = None
    monkeypatch.setattr(w, "_wan_lipsync_offload_worker", sil)
    monkeypatch.setattr(w, "_wan_cpu_offload_worker", sil)
    for offload, sonu in ((w._wan_cpu_offload_worker, w._wan_is_sonu_worker),          # 4K
                          (w._wan_lipsync_offload_worker, w._wan_lipsync_is_sonu_worker),  # lipsync
                          (w._wan_cpu_offload_worker, w._wan_is_sonu_worker)):         # SFX
        if sm.state.PIPE is not None:  # çağıranların pipe_was_loaded koruması
            offload()
            sonu()
    assert olaylar == ["sil"]  # bir kez silindi, iş içinde yükleme yok
    w._wan_hazirla()  # iş sonu ısıtma / sonraki üretim
    assert olaylar == ["sil", "disk"]


def test_health_tembel_birakilmisken_hazir(sm, monkeypatch):
    monkeypatch.setattr(sm.state, "PIPE", None)
    monkeypatch.setattr(sm.state, "_LOAD_ERROR", "")
    sm.state._WAN_TEMBEL_BIRAKILDI = True
    sm.state._GPU_LOCK = asyncio.Lock()
    h = asyncio.run(sm.health())
    assert h["status"] == "ready" and h["wan"] == "bosaltildi"


def _on_isit(sm):
    async def calis():
        sm.state._GPU_LOCK = asyncio.Lock()
        sm._wan_on_isit()
        t = sm.state._RELOAD_TASK
        if t is not None:
            await t
        return t
    return asyncio.run(calis())


def test_is_sonu_isitma_arka_planda_yukler(sm, olaylar, monkeypatch):
    monkeypatch.setattr(sm.state, "PIPE", None)
    sm.state._WAN_TEMBEL_BIRAKILDI = True
    assert _on_isit(sm) is not None
    assert olaylar == ["disk"] and sm.state._WAN_TEMBEL_BIRAKILDI is False


def test_is_sonu_isitma_kapali_ya_da_gereksiz(sm, olaylar, monkeypatch):
    monkeypatch.setattr(sm.state, "PIPE", None)
    assert _on_isit(sm) is None  # tembel bırakılmamış
    sm.state._WAN_TEMBEL_BIRAKILDI = True
    monkeypatch.setenv("WAN_IS_SONU_ISIT", "0")
    assert _on_isit(sm) is None  # kapalı: sonraki üretim yükler
    assert olaylar == []


def test_is_sonu_isitma_hatasi_yutulur(sm, monkeypatch):
    monkeypatch.setattr(sm.state, "PIPE", None)
    monkeypatch.setattr(sm.workers, "_wan_lipsync_reload_worker", lambda: None)
    sm.state._WAN_TEMBEL_BIRAKILDI = True
    _on_isit(sm)  # RuntimeError görev dışına sızmamalı
    assert sm.state._WAN_TEMBEL_BIRAKILDI is True


def test_is_bitince_isitma_cagrilir(sm, monkeypatch):
    """_run_generate_job hata verse de (finally) iş sonu ısıtma tetiklenir."""
    cagri = []

    async def patla(jid, job, req):
        raise RuntimeError("x")
    monkeypatch.setattr(sm, "_run_generate_job_ic", patla)
    monkeypatch.setattr(sm, "_wan_on_isit", lambda: cagri.append(1))
    sm.state._IS_SIRASI = None
    with pytest.raises(RuntimeError):
        asyncio.run(sm._run_generate_job("j", {"status": "queued"}, None))
    assert cagri == [1]


def test_is_icinde_dogrudan_yeniden_yukleme_cagrisi_kalmadi():
    """server_main'de offload sonrası doğrudan *_reload_worker çağrısı olmamalı (tembel karşılıkları)."""
    src = (RUNPOD / "server_main.py").read_text(encoding="utf-8")
    assert "workers._wan_gpu_reload_worker)" not in src
    assert "workers._wan_lipsync_reload_worker)" not in src


# --- İş sonu ısıtma kararı (H4, Faz F): pod boşta duracaksa ısıtma boşa gider ----------------------

def test_isitma_varsayilan_acik_sunucu_acik_kalirken(sm, monkeypatch):
    for ad in ("WAN_IS_SONU_ISIT", "BOSTA_DURDUR", "STUDYO_BOSTA_DK"):
        monkeypatch.delenv(ad, raising=False)
    assert sm._isitma_acik() is True and sm._pod_bosta_duruyor() is False


@pytest.mark.parametrize("ad,deger", [("BOSTA_DURDUR", "1"), ("BOSTA_DURDUR", "true"),
                                      ("STUDYO_BOSTA_DK", "20"), ("STUDYO_BOSTA_DK", "0.5")])
def test_pod_bosta_duruyorsa_isitma_kapali(sm, monkeypatch, ad, deger):
    monkeypatch.delenv("WAN_IS_SONU_ISIT", raising=False)
    monkeypatch.setenv(ad, deger)
    assert sm._pod_bosta_duruyor() is True
    assert sm._isitma_acik() is False


@pytest.mark.parametrize("ad,deger", [("BOSTA_DURDUR", "0"), ("STUDYO_BOSTA_DK", "0"),
                                      ("STUDYO_BOSTA_DK", "abc")])
def test_otomatik_durdurma_kapaliysa_isitma_acik(sm, monkeypatch, ad, deger):
    monkeypatch.delenv("WAN_IS_SONU_ISIT", raising=False)
    monkeypatch.setenv(ad, deger)
    assert sm._isitma_acik() is True


def test_acik_ortam_degeri_otomatik_karari_ezer(sm, monkeypatch):
    monkeypatch.setenv("BOSTA_DURDUR", "1")
    monkeypatch.setenv("WAN_IS_SONU_ISIT", "1")
    assert sm._isitma_acik() is True   # operatör ısıtmayı açıkça istedi
    monkeypatch.delenv("BOSTA_DURDUR", raising=False)
    monkeypatch.setenv("WAN_IS_SONU_ISIT", "0")
    assert sm._isitma_acik() is False  # açıkça kapatıldı


def test_bosta_durdurma_acikken_gorev_baslatilmaz(sm, olaylar, monkeypatch):
    monkeypatch.setattr(sm.state, "PIPE", None)
    monkeypatch.delenv("WAN_IS_SONU_ISIT", raising=False)
    monkeypatch.setenv("BOSTA_DURDUR", "1")
    sm.state._WAN_TEMBEL_BIRAKILDI = True
    assert _on_isit(sm) is None
    assert olaylar == [] and sm.state._WAN_TEMBEL_BIRAKILDI is True  # sonraki üretim yükler


def test_sunucu_baslat_isitmayi_kapatir():
    """Bu pod düzeninde pod her işten sonra durduruluyor: başlatma betiği ısıtmayı kapalı veriyor
    (ezilebilir varsayılan), yoksa server_main'in otomatik kararı eski davranışa düşerdi."""
    from pathlib import Path
    sh = (Path(__file__).resolve().parent.parent / "video" / "runpod"
          / "sunucu_baslat.sh").read_text(encoding="utf-8")
    assert 'export WAN_IS_SONU_ISIT="${WAN_IS_SONU_ISIT:-0}"' in sh
