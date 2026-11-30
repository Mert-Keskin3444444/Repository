"""Değişken runtime durumu — tüm modüller buradan import eder."""

PIPE         = None
USING_LORA   = False
ACTIVE_MODEL = None

_GPU_LOCK             = None   # lifespan'de asyncio.Lock() ile atanır
_pending_gpu_requests: int = 0
_background_tasks: set = set()
