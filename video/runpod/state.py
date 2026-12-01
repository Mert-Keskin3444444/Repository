import asyncio
import threading

PIPE         = None
USING_LORA   = False
ACTIVE_MODEL = None
_GPU_LOCK: asyncio.Lock = None
_PIPE_RELOAD_FAILED     = False  # Son lipsync reload basarisiz; /health status: reload_failed

# In-process RIFE (PR #39: startup'ta bir kez yuklenir, her klip icin yeniden yuklenmez)
RIFE_NET  = None
RIFE_HALF = False

# Basit kuyruk derinliği sayacı (asyncio tek iş parçacıklı; await'siz blok GIL ile atomik)
_pending_gpu_requests: int = 0
_background_tasks: set     = set()

# Async is takibi
_jobs: dict       = {}
_jobs_lock        = threading.Lock()
