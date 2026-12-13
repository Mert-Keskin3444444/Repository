"""/upscale ve 1080p: RAM yetmezken Wan CPU'ya taşınmamalı (A40 pod'unda 50 GB cgroup sınırı
aşılıp sunucu OOM-kill oluyordu). PIPE boşaltılmalı ve büyütmeden sonra diskten yüklenmeli."""
import ast
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")
pytest.importorskip("PIL")

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"
GB = 2**30


class _Pipe:
    def __init__(self):
        self.to_cagrilari = []
        self.components = {"transformer": torch.nn.Linear(4, 4)}

    def to(self, cihaz):
        self.to_cagrilari.append(cihaz)
        return self


@pytest.fixture
def workers(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD.parent.parent / "video"))
    monkeypatch.syspath_prepend(str(RUNPOD))
    import workers as w
    monkeypatch.setattr(w.torch.cuda, "empty_cache", lambda: None)
    monkeypatch.setattr(w.state, "PIPE_IS_I2V", False, raising=False)
    monkeypatch.setattr(w.state, "_SNAP_THREAD", None, raising=False)
    return w


def _dosyalar(monkeypatch, workers, icerik):
    monkeypatch.setattr(workers, "_dosya_oku", lambda yol: icerik.get(yol))


def test_cgroup_v2_siniri_ve_atil_onbellek(workers, monkeypatch):
    _dosyalar(monkeypatch, workers, {
        "/sys/fs/cgroup/memory.max": "53687091200\n",            # 50 GB
        "/sys/fs/cgroup/memory.current": str(20 * GB) + "\n",
        "/sys/fs/cgroup/memory.stat": f"anon 1\ninactive_file {5 * GB}\nactive_file 3\n",
        "/proc/meminfo": "MemTotal: 1 kB\nMemAvailable: 400000000 kB\n",
    })
    assert workers._kullanilabilir_ram() == 50 * GB - (20 * GB - 5 * GB)


def test_cgroup_sinirsizsa_meminfo_kullanilir(workers, monkeypatch):
    _dosyalar(monkeypatch, workers, {
        "/sys/fs/cgroup/memory.max": "max\n",
        "/sys/fs/cgroup/memory.current": "123\n",
        "/proc/meminfo": "MemAvailable: 1048576 kB\n",
    })
    assert workers._kullanilabilir_ram() == GB


def test_cgroup_v1(workers, monkeypatch):
    _dosyalar(monkeypatch, workers, {
        "/sys/fs/cgroup/memory/memory.limit_in_bytes": str(40 * GB),
        "/sys/fs/cgroup/memory/memory.usage_in_bytes": str(10 * GB),
        "/sys/fs/cgroup/memory/memory.stat": f"total_inactive_file {2 * GB}\n",
    })
    assert workers._kullanilabilir_ram() == 32 * GB


def test_olculemezse_none(workers, monkeypatch):
    _dosyalar(monkeypatch, workers, {})
    assert workers._kullanilabilir_ram() is None


def test_ram_yetmezse_pipe_bosaltilir_ve_diskten_yuklenir(workers, monkeypatch):
    pipe = _Pipe()
    monkeypatch.setattr(workers.state, "PIPE", pipe, raising=False)
    monkeypatch.setattr(workers, "_pipe_gpu_bayt", lambda p: 28 * GB)
    monkeypatch.setattr(workers, "_kullanilabilir_ram", lambda: 35 * GB)  # 35-28 < 20 pay
    yuklemeler = []

    def _yukle():
        yuklemeler.append(1)
        workers.state.PIPE = _Pipe()
    monkeypatch.setattr(workers.model_loader, "load_model_tracked", _yukle)

    workers._wan_cpu_offload_worker()
    assert pipe.to_cagrilari == [], "RAM yetmezken CPU'ya taşınmamalı"
    assert workers.state.PIPE is None

    workers._wan_gpu_reload_worker()
    assert yuklemeler == [1]
    assert workers.state.PIPE is not None
    assert workers.state._PIPE_RELOAD_FAILED is False


def test_ram_yeterliyse_cpuya_tasinir(workers, monkeypatch):
    pipe = _Pipe()
    monkeypatch.setattr(workers.state, "PIPE", pipe, raising=False)
    monkeypatch.setattr(workers, "_pipe_gpu_bayt", lambda p: 28 * GB)
    monkeypatch.setattr(workers, "_kullanilabilir_ram", lambda: 300 * GB)
    workers._wan_cpu_offload_worker()
    assert pipe.to_cagrilari == ["cpu"]
    assert workers.state.PIPE is pipe


def test_ram_olculemezse_eski_davranis(workers, monkeypatch):
    pipe = _Pipe()
    monkeypatch.setattr(workers.state, "PIPE", pipe, raising=False)
    monkeypatch.setattr(workers, "_kullanilabilir_ram", lambda: None)
    workers._wan_cpu_offload_worker()
    assert pipe.to_cagrilari == ["cpu"]


def test_pipe_gpu_bayt_yalniz_cuda_tensorlerini_sayar(workers):
    p = _Pipe()  # CPU tensörleri
    assert workers._pipe_gpu_bayt(p) == 0


def test_server_main_geri_yuklemeyi_bayraga_baglar():
    """Offload PIPE'ı None yapabildiği için iş sonu (tembel) karşılığı 'state.PIPE is not None' ile
    korunursa model hiç geri yüklenmez; her iş sonu (tembel) karşılığı bayrakla korunmalı."""
    kaynak = (RUNPOD / "server_main.py").read_text(encoding="utf-8")
    # 4 yer: 1080p/4K büyütme (iki akış), SFX (#202) ve /upscale
    assert kaynak.count("workers._wan_cpu_offload_worker)") == 4
    bulunan = 0
    for dugum in ast.walk(ast.parse(kaynak)):
        if not isinstance(dugum, ast.Try):
            continue
        for ifade in dugum.finalbody:
            metin = ast.unparse(ifade)
            if isinstance(ifade, ast.If) and "_wan_is_sonu_worker" in metin:
                assert ast.unparse(ifade.test) in ("pipe_was_loaded", "pipe_yukluydu"), metin
                bulunan += 1
    assert bulunan == 4


def test_pipe_silinirken_dynamo_onbellegi_temizlenir(workers, monkeypatch):
    """torch 2.4'te dynamo önbelleği derlenmiş modüllere güçlü referans tutuyor: reset olmadan
    PIPE silinse de VRAM boşalmıyor, yeniden yükleme CUDA OOM veriyordu (pod, 1080p testi)."""
    import sys
    import types
    cagri = []
    sahte = types.SimpleNamespace(reset=lambda: cagri.append("reset"))
    monkeypatch.setitem(sys.modules, "torch._dynamo", sahte)
    monkeypatch.setattr(workers.state, "PIPE", _Pipe(), raising=False)
    workers._wan_lipsync_offload_worker()
    assert workers.state.PIPE is None
    assert cagri == ["reset"]


def test_i2v_hook_varsa_cpu_offload_atlanir(workers, monkeypatch):
    """I2V: enable_model_cpu_offload hook'ları aktifken _wan_cpu_offload_worker .to('cpu') çağırmamalı."""
    pipe = _Pipe()
    # _hf_hook ekleyerek hook'ların aktif olduğunu simüle et
    pipe.components["transformer"]._hf_hook = object()
    monkeypatch.setattr(workers.state, "PIPE", pipe, raising=False)
    monkeypatch.setattr(workers, "_kullanilabilir_ram", lambda: 300 * GB)
    workers._wan_cpu_offload_worker()
    assert pipe.to_cagrilari == [], "Hook'lar aktifken CPU'ya taşınmamalı"


def test_i2v_hook_yoksa_cpu_offload_calisiyor(workers, monkeypatch):
    """I2V ama hook'lar aktif değilse (A40, yerlestir='gpu') CPU offload çalışmalı."""
    pipe = _Pipe()
    # _hf_hook YOK — A40'ta yerlestir="gpu" senaryosu
    monkeypatch.setattr(workers.state, "PIPE", pipe, raising=False)
    monkeypatch.setattr(workers, "_pipe_gpu_bayt", lambda p: 28 * GB)
    monkeypatch.setattr(workers, "_kullanilabilir_ram", lambda: 300 * GB)
    workers._wan_cpu_offload_worker()
    assert pipe.to_cagrilari == ["cpu"], "Hook'lar yokken CPU'ya taşınmalı"


def test_i2v_hook_varsa_gpu_reload_atlanir(workers, monkeypatch):
    """I2V: enable_model_cpu_offload hook'ları aktifken _wan_gpu_reload_worker .to('cuda') çağırmamalı."""
    pipe = _Pipe()
    pipe.components["transformer"]._hf_hook = object()
    monkeypatch.setattr(workers.state, "PIPE", pipe, raising=False)
    # GPU reload çağrısı .to() yapmaz; sadece geçmesini doğrula (istisna yok)
    workers._wan_gpu_reload_worker()
    assert pipe.to_cagrilari == [], "Hook'lar aktifken GPU'ya .to() çağrılmamalı"


def test_derlenmis_modul_silinince_serbest_kalir(workers, monkeypatch):
    """Gerçek torch.compile ile: PIPE silindikten sonra derlenmiş bloğun ağırlığı yaşamamalı."""
    import gc
    import weakref

    class _Blok(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.l = torch.nn.Linear(8, 8)

        def forward(self, x):
            return torch.relu(self.l(x))

    blok = _Blok()
    blok.compile(backend="eager")
    blok(torch.randn(2, 8))
    pipe = _Pipe()
    pipe.components["transformer"] = blok
    agirlik = weakref.ref(blok.l.weight)
    del blok
    monkeypatch.setattr(workers.state, "PIPE", pipe, raising=False)
    del pipe
    workers._wan_lipsync_offload_worker()
    gc.collect()
    assert agirlik() is None
