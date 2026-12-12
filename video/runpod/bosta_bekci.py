"""Bakiye koruma: GPU uzun süre boşta kalırsa uyar, istenirse pod'u kendisi durdursun.

Boşta = üretim/istek yok: GPU kilidi serbest, bekleyen GPU isteği yok, model yüklenmiyor, kuyrukta ya da
çalışan iş yok. Eşik (BOSTA_UYARI_DK, varsayılan 10 dk) aşılınca bir kez uyarı loglanır (boşta dönem
başına bir kez). BOSTA_DURDUR=1 ise ardından pod `runpodctl stop pod $RUNPOD_POD_ID` ile durdurulur.

Durdurma varsayılan KAPALI: pod'da API dışı iş (exec ile bench/test) çalışırken sunucu bunu göremez ve
pod'u altından çekebilir. Açmak bilinçli bir karar olmalı (sunucu_baslat.sh ortamı / pod env).
Veri network volume'da olduğu için durdurma veri kaybettirmez (stop, terminate değil).
"""
import asyncio
import os
import shutil
import subprocess
import time

_ACIK = {"1", "true", "evet", "on", "yes"}


def esik_sn() -> float:
    try:
        return max(1.0, float(os.environ.get("BOSTA_UYARI_DK", "10"))) * 60.0
    except ValueError:
        return 600.0


def durdurma_acik() -> bool:
    return os.environ.get("BOSTA_DURDUR", "0").strip().lower() in _ACIK


def mesgul_mu(state) -> bool:
    """Sunucu şu an GPU işi yapıyor ya da bekletiyor mu?"""
    kilit = getattr(state, "_GPU_LOCK", None)
    sira = getattr(state, "_IS_SIRASI", None)
    if (kilit is not None and kilit.locked()) or (sira is not None and sira.locked()):
        return True
    if getattr(state, "_pending_gpu_requests", 0) > 0 or getattr(state, "_MODEL_LOADING", False):
        return True
    kayit_kilidi = getattr(state, "_jobs_lock", None)
    isler = getattr(state, "_jobs", {}) or {}
    if kayit_kilidi is not None:
        with kayit_kilidi:
            durumlar = [j.get("status") for j in isler.values()]
    else:
        durumlar = [j.get("status") for j in isler.values()]
    return any(d in ("queued", "running") for d in durumlar)


def runpod_durdur(log=print) -> bool:
    """Bu pod'u durdurur (stop; volume ve veriler kalır). runpodctl/RUNPOD_POD_ID yoksa False."""
    pod = os.environ.get("RUNPOD_POD_ID", "").strip()
    ctl = shutil.which("runpodctl")
    if not pod or not ctl:
        log(f"[bekci] pod durdurulamadı: {'RUNPOD_POD_ID yok' if not pod else 'runpodctl yok'}")
        return False
    try:
        r = subprocess.run([ctl, "stop", "pod", pod], capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        log(f"[bekci] pod durdurma hatası: {e}")
        return False
    if r.returncode != 0:
        log(f"[bekci] pod durdurma başarısız (kod {r.returncode}): {(r.stderr or r.stdout)[-200:]}")
        return False
    log(f"[bekci] pod {pod} boşta kaldığı için durduruldu")
    return True


class Bekci:
    """Boşta süresini izler. kontrol() her çağrıldığında durumu günceller (döngü ve testler için)."""

    def __init__(self, state, saat=time.monotonic, log=print, durdur=runpod_durdur):
        self.state, self.saat, self.log, self.durdur = state, saat, log, durdur
        self.son_mesgul = saat()
        self.uyarildi = False
        self.durduruldu = False

    def bosta_sn(self) -> float:
        return 0.0 if mesgul_mu(self.state) else max(0.0, self.saat() - self.son_mesgul)

    def kontrol(self) -> None:
        if mesgul_mu(self.state):
            self.son_mesgul = self.saat()
            self.uyarildi = False  # yeni boşta dönem yeniden uyarır
            return
        bosta = self.saat() - self.son_mesgul
        if bosta < esik_sn() or self.uyarildi:
            return
        self.uyarildi = True
        dk = int(bosta // 60)
        if durdurma_acik() and not self.durduruldu:
            self.log(f"[bekci] UYARI: GPU {dk} dk boşta — bakiye koruma: pod durduruluyor (BOSTA_DURDUR=1)")
            self.durduruldu = bool(self.durdur(log=self.log))
        else:
            self.log(f"[bekci] UYARI: GPU {dk} dk boşta ve pod hâlâ açık (saatlik ücret işliyor). "
                     f"İş bittiyse pod'u durdurun; otomatik durdurma için BOSTA_DURDUR=1.")

    async def dongu(self, aralik: float = 30.0) -> None:
        while True:
            await asyncio.sleep(aralik)
            try:
                # kontrol() BOSTA_DURDUR=1'de runpodctl'i (subprocess, en çok 60 sn) çağırabilir:
                # event loop'u bloklamasın diye iş parçacığında çalışır.
                await asyncio.to_thread(self.kontrol)
            except Exception as e:  # bekçi asla sunucuyu düşürmez
                self.log(f"[bekci] kontrol hatası: {e}")
