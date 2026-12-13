import asyncio
import threading

PIPE         = None
PIPE_IS_I2V  = False   # USE_I2V=1 ile başlatılınca True; reference_image_b64 ile karakter tutarlılığı
USING_LORA   = False
FUSED_LORA_PATH = None  # ağırlıklara fuse edilmiş turbo LoRA (sinema modu iptal eder)
FUSED_LORA_NORM = False  # dikkat norm farkları da fuse edilmiş mi (wan_snaps: evet)
ACTIVE_MODEL = None
_GPU_LOCK: asyncio.Lock = None
_IS_SIRASI: asyncio.Lock = None  # /jobs/generate işleri FIFO, baştan sona
_PIPE_RELOAD_FAILED     = False  # Son lipsync reload basarisiz; /health status: reload_failed
_WAN_TEMBEL_BIRAKILDI   = False  # Wan iş sonunda GPU'ya geri yüklenmedi (WAN_TEMBEL_YUKLEME); sonraki üretim yükler
_MODEL_LOADING          = False  # load_model() su an calisiyor (baslangic veya reload)
_LOAD_ERROR: str        = ""     # Son yukleme hatasi; /health status: load_failed
_RELOAD_TASK            = None   # Arka plan reload gorevi (tek kopya)
_SNAP_THREAD            = None   # Arka plan snapshot kayit thread'i (PIPE'a referans tutar)

# In-process RIFE (PR #39: startup'ta bir kez yuklenir, her klip icin yeniden yuklenmez)
RIFE_NET  = None
RIFE_HALF = False

# Basit kuyruk derinliği sayacı (asyncio tek iş parçacıklı; await'siz blok GIL ile atomik)
_pending_gpu_requests: int = 0
_background_tasks: set     = set()

# Async is takibi
_jobs: dict       = {}
_jobs_lock        = threading.Lock()
