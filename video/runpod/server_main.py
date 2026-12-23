#!/usr/bin/env python3
"""
Wan2.1 T2V warm API server — modüler giriş noktası.
Tüm iş mantığı ayrı modüllere bölünmüştür:
  config.py       — sabitler
  state.py        — değişken global'lar
  model_loader.py — model/RIFE yükleme
  workers.py      — senkron ağır iş fonksiyonları + _in_thread
  jobs.py         — iş kuyruğu takibi
  ui.py           — web arayüzü HTML
"""
import asyncio
import base64
import gc
import hmac
import json
import math
import os
import shutil
import re
import subprocess
import sys
import time
import urllib.parse
import uuid
from contextlib import asynccontextmanager
from typing import Optional

import torch
import uvicorn
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import BaseModel, ConfigDict, PrivateAttr

# Yerel modüller
import bosta_bekci
import config
import jobs as jobs_module
import karakter_kutuphanesi
import model_loader
import muzik_kutuphanesi
import sahne_ses
import ses_profilleri
import state
import workers
from ui import _HTML

# ---------------------------------------------------------------------------
# Prompt geliştirici + QC entegrasyonu
# ---------------------------------------------------------------------------

_VIDEO_DIR = "/workspace/video"
if _VIDEO_DIR not in sys.path:
    sys.path.insert(0, _VIDEO_DIR)

try:
    from prompt_gelistir import gelistir as _gelistir
    from prompt_gelistir import cevir as _cevir
    _GELISTIR_OK = True
except Exception as _e:
    print(f"[server] prompt_gelistir yuklenemedi: {_e}  (entegrasyon devre disi)")
    _GELISTIR_OK = False

try:
    from konu_genislet import genislet as _genislet_konu
except Exception as _ke:
    print(f"[server] konu_genislet yuklenemedi: {_ke}  (konu → metin genisleme devre disi)")
    def _genislet_konu(konu, **_):  # noqa: E302
        return konu

try:
    from mert_engine.prompt.parser import parse as _parse_prompt
    _PROMPT_PARSER_OK = True
    print("[server] mert_engine prompt parser hazir (tek-prompt modu)")
except Exception as _ppe:
    print(f"[server] mert_engine.prompt.parser yuklenemedi: {_ppe}  (tek-prompt ayristirma devre disi)")
    _PROMPT_PARSER_OK = False

try:
    import reklam as _reklam
    _REKLAM_OK = True
except Exception as _rke:
    print(f"[server] reklam sablonu yuklenemedi: {_rke}  (/jobs/reklam devre disi)")
    _reklam = None
    _REKLAM_OK = False

try:
    from qc_kapisi import run_qc as _run_qc
    _QC_OK = True
    print("[server] QC kapisi hazir")
except Exception as _qc_e:
    print(f"[server] qc_kapisi yuklenemedi: {_qc_e}  (QC devre disi)")
    _QC_OK = False


# ---------------------------------------------------------------------------
# Uygulama başlatma
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    state._GPU_LOCK = asyncio.Lock()
    # Kalıcı çıktı klasörü (network volume) açılışta hazır olsun; /video ve /audio buradan servis eder.
    # Oluşturulamazsa (volume bağlı değil / izin yok) sunucu yine açılır: her üretim yolu yazmadan önce
    # makedirs'i kendisi çağırıyor, hata orada anlamlı mesajla döner.
    try:
        os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    except OSError as e:
        print(f"[sunucu] UYARI: çıktı klasörü oluşturulamadı ({config.OUTPUT_DIR}): {e}")
    _disk = _disk_durumu()
    if _disk and _disk["uyari"]:
        print(f"[sunucu] UYARI: çıktı diski %{_disk['dolu_yuzde']} dolu ({_disk['bos_gb']} GB boş, "
              f"eşik %{_disk['esik_yuzde']}). Çıktılar otomatik silinmez; yer açmak elle yapılmalı.")
    # Model arka planda yuklenir; sunucu hemen HTTP isteklerine acilir.
    # /health "loading" doner, model hazir olunca "ready" gecer.
    loop = asyncio.get_event_loop()
    state._MODEL_LOADING = True  # executor baslamadan istekler "loading" gorsun
    _model_fut = loop.run_in_executor(None, model_loader.load_model_tracked)
    state._background_tasks.add(_model_fut)
    # Hata load_model_tracked icinde kaydedilir; future'in istisnasini tuket
    _model_fut.add_done_callback(lambda f: (state._background_tasks.discard(f), f.exception()))
    _cleanup_task = asyncio.create_task(jobs_module.cleanup_jobs_loop())
    state._background_tasks.add(_cleanup_task)
    _cleanup_task.add_done_callback(state._background_tasks.discard)
    # Bakiye koruma: GPU uzun süre boşta kalırsa uyar (BOSTA_DURDUR=1 ise pod'u durdur)
    global _BEKCI
    _BEKCI = bosta_bekci.Bekci(state)
    _bekci_task = asyncio.create_task(_BEKCI.dongu())
    state._background_tasks.add(_bekci_task)
    _bekci_task.add_done_callback(state._background_tasks.discard)
    yield
    gc.collect()
    torch.cuda.empty_cache()


def _pipe_unavailable_503():
    """PIPE yoksa nedenine gore 503 firlatir; reload hatasindan sonra arka planda
    yeniden yuklemeyi tetikler (aksi halde sunucu kalici olarak 503'te kalir)."""
    if state._MODEL_LOADING:
        raise HTTPException(503, "Model yukleniyor, kisa sure sonra tekrar deneyin")
    if state._PIPE_RELOAD_FAILED or state._LOAD_ERROR:
        _trigger_background_reload()
        raise HTTPException(503, "Model yeniden yukleniyor (onceki yukleme basarisiz), kisa sure sonra tekrar deneyin")
    raise HTTPException(503, "Pipeline henuz hazir degil")


def _trigger_background_reload():
    t = state._RELOAD_TASK
    if t is not None and not t.done():
        return

    async def _reload():
        async with state._GPU_LOCK:
            if state.PIPE is None and not state._MODEL_LOADING:
                try:
                    await workers._in_thread(model_loader.load_model_tracked)
                except Exception:
                    state._PIPE_RELOAD_FAILED = True

    state._RELOAD_TASK = asyncio.create_task(_reload())
    state._background_tasks.add(state._RELOAD_TASK)
    state._RELOAD_TASK.add_done_callback(state._background_tasks.discard)


_BEKCI = None  # bosta_bekci.Bekci; lifespan'da kurulur

app = FastAPI(title="Wan2.1 Video API", lifespan=lifespan)


class SifreKapisi:
    """MERT_WEB_SIFRE doluysa dışarıdan gelen her istek "mert" + şifre ister (tarayıcı kendisi sorar).

    RunPod adresi internete açıktır; şifresiz sunucuda adresi bilen herkes GPU'da video üretebiliyor, çıktıları
    indirebiliyordu. /health açık kalır. Pod'un içinden (vekil başlığı olmadan) gelen istek muaftır."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        sifre = os.environ.get("MERT_WEB_SIFRE", "").strip()
        if scope["type"] not in ("http", "websocket") or not sifre or scope["path"] == "/health":
            return await self.app(scope, receive, send)
        basliklar = {k.decode("latin-1").lower(): v.decode("latin-1") for k, v in scope["headers"]}
        yerel = ((scope.get("client") or ("",))[0] in ("127.0.0.1", "::1")
                 and not {"x-forwarded-for", "cf-connecting-ip", "cf-ray", "forwarded"} & basliklar.keys())
        beklenen = "Basic " + base64.b64encode(f"mert:{sifre}".encode()).decode()
        if yerel or hmac.compare_digest(basliklar.get("authorization", "").encode(), beklenen.encode()):
            return await self.app(scope, receive, send)
        if scope["type"] == "websocket":
            return await send({"type": "websocket.close", "code": 1008})
        await JSONResponse({"detail": "Giriş gerekli"}, 401, {"WWW-Authenticate": 'Basic realm="Mert Engine"'})(scope, receive, send)


app.add_middleware(SifreKapisi)


@app.exception_handler(RequestValidationError)
async def _dogrulama_hatasi(request, exc: RequestValidationError):
    """FastAPI'nin varsayılan 422 gövdesi aynen korunur; bilinmeyen alan varsa Türkçe ipucu eklenir."""
    hatalar = jsonable_encoder(exc.errors())
    govde = {"detail": hatalar}
    bilinmeyen = [str(h["loc"][-1]) for h in hatalar if h.get("type") == "extra_forbidden" and h.get("loc")]
    if bilinmeyen:
        govde["ipucu"] = (f"Bilinmeyen alan(lar): {', '.join(bilinmeyen)}. Süre için 'duration' (saniye); konuşma "
                          f"için 'speech' (okunacak metin) ya da 'topic'; ses seçimi için 'voice', 'motor', "
                          f"'tts_stil' kullanın.")
    return JSONResponse(status_code=422, content=govde)


# ---------------------------------------------------------------------------
# Ortak TTS + Lipsync pipeline yardimcisi
# ---------------------------------------------------------------------------

_CUMLE_BOL = re.compile(r"(?<=[.!?…])\s+")
_TIRNAK_ICI = re.compile(r'["“„«]([^"”“»]{2,})["”“»]')


def _sahne_konusmasini_otomatik_bol(req):
    """scene_speech VERİLMEDİYSE speech'i sahnelere atar: [(sahne_indeksi, metin), ...] ya da None.
    1) Sahne metinleri kendi tırnaklı repliklerini taşıyorsa ve birleşimleri speech'e eşitse onlar.
    2) Aksi halde speech cümlelere bölünür; her cümle, orta noktasının speech içindeki oransal konumuna
    denk gelen SÜRELİ sahneye (başlangıç-bitiş oranı) atanır. Böylece caller doğru alanı vermese de her
    sahnenin konuşması kendi penceresine sığdırılır (taşma: Keko v2, sahne 1 sesi sahne 2'ye biniyordu)."""
    sahneler = req.scenes
    norm = " ".join((req.speech or "").split())
    if not norm or not sahneler or len(sahneler) < 2:
        return None
    tirnakli = [(j, " ".join(m.group(1).split())) for j, sc in enumerate(sahneler) for m in _TIRNAK_ICI.finditer(str(sc[2]))]
    if len({j for j, _ in tirnakli}) >= 2 and " ".join(m for _, m in tirnakli) == norm:
        return tirnakli
    cumleler = [c for c in _CUMLE_BOL.split(norm) if c.strip()]
    if len(cumleler) < 2:
        return None
    sureler = [max(float(sc[1]) - float(sc[0]), 1e-6) for sc in sahneler]
    toplam_sure = sum(sureler)
    sinirlar, kumul = [], 0.0
    for d in sureler:
        kumul += d
        sinirlar.append(kumul / toplam_sure)
    toplam_kar = sum(len(c) for c in cumleler)
    atama, onceki = [], 0
    for c in cumleler:
        orta = (onceki + len(c) / 2) / toplam_kar
        onceki += len(c)
        j = next((k for k, b in enumerate(sinirlar) if orta <= b + 1e-9), len(sahneler) - 1)
        if atama and atama[-1][0] == j:
            atama[-1] = (j, atama[-1][1] + " " + c)
        else:
            atama.append((j, c))
    if len({j for j, _ in atama}) < 2:
        return None
    return atama


def _sahneli_konusma(req):
    """Sahne başına konuşma planı [(sahne_indeksi, metin), ...] ya da None (tek parça TTS).
    scene_speech verilmişse (prompt ayrıştırma ya da istemci) scenes ile TAM eşleşmeli ve birleşimi req.speech'e
    eşit olmalı: istemci speech'i sonradan değiştirdiyse sahne metinleri eskimiştir. scene_speech yoksa
    speech otomatik bölünür (_sahne_konusmasini_otomatik_bol); plan sonuçta req._sahne_konusma_otomatik'e yazılır."""
    req._sahne_konusma_otomatik = False
    ss, sahneler = req.scene_speech, req.scenes
    if not (req.speech or "").strip() or not sahneler or len(sahneler) < 2:
        return None
    if not ss or len(ss) < 2:
        plan = _sahne_konusmasini_otomatik_bol(req)
        req._sahne_konusma_otomatik = plan is not None
        return plan
    plan = []
    for bas, metin in ss:
        j = next((k for k, sc in enumerate(sahneler) if abs(sc[0] - float(bas)) < 1e-6), None)
        if j is None:
            return None
        plan.append((j, str(metin).strip()))
    if " ".join(m for _, m in plan) != req.speech.strip():
        return None
    return plan


def _sahne_baslangic_sn(sahneler, n_clips, spc):
    """Her sahnenin GERÇEKTEN üretildiği ilk klibin başlangıç saniyesi (başlık/SFX ile aynı kural)."""
    klipler = _klip_sahneleri(sahneler, n_clips, spc)
    sonuc = []
    for j, (bas, son, _) in enumerate(sahneler):
        i = next((k for k, idx in enumerate(klipler) if j in idx), None)
        if i is not None:
            sonuc.append(i * spc)
        else:
            toplam = max(sn for _, sn, _ in sahneler)
            sonuc.append(bas * (n_clips * spc) / toplam if toplam > 0 else bas)
    return sonuc


async def _tts_pre_uret(req, audio_path, emo, emo_key, tts_script, tts_py, ref_path):
    """Video öncesi TTS. Sahneli planda her replik ayrı üretilir, kendi sahne penceresine sığdırılır
    (Faz J Madde 5: 1. sahne konuşması 2. sahnenin görüntüsüne taşıyordu); aksi halde tek parça.
    CompletedProcess benzeri (returncode/stderr) döner; sığdırma uyarısı req._tts_uyarisi'ne yazılır."""
    stil = req.tts_stil if req.tts_stil else config.EMOTION_STIL.get(emo_key)
    pkw = _profil_kw(req)
    plan = _sahneli_konusma(req)
    async with state._GPU_LOCK:
        if not plan:
            return await workers._in_thread(
                workers._tts_worker, req.speech, audio_path, req.lang, emo["exaggeration"], emo["cfg"],
                tts_script, tts_py, ref_path, stil=stil, motor=req.motor, **pkw)
        ham = []
        gecici = []
        try:
            for k, (j, metin) in enumerate(plan):
                tmp = f"{audio_path}.sahne{k}.wav"
                gecici.append(tmp)
                r = await workers._in_thread(
                    workers._tts_worker, metin, tmp, req.lang, emo["exaggeration"], emo["cfg"],
                    tts_script, tts_py, ref_path, stil=stil, motor=req.motor, **pkw)
                if r.returncode != 0:
                    return r
                ham.append((j, await workers._in_thread(sahne_ses.oku, tmp)))
        finally:
            for tmp in gecici:
                try:
                    os.remove(tmp)
                except OSError:
                    pass
    spc = config.MAX_FRAMES / config.SRC_FPS
    n = max(1, math.ceil(req.duration / spc))
    n_enfazla = math.ceil(30.0 / spc)
    for _ in range(8):
        bas = _sahne_baslangic_sn(req.scenes, n, spc)
        parcalar = {}
        for j, x in ham:        # aynı klibe düşen ardışık sahnelerin repliği art arda eklenir
            if bas[j] in parcalar:
                parcalar[bas[j]] = [sahne_ses.art_arda(parcalar[bas[j]][0], x)]
            else:
                parcalar[bas[j]] = [x]
        sirali = sorted((b, v[0]) for b, v in parcalar.items())
        y, bilgiler = sahne_ses.sahneli_ses(sirali, sorted(set(bas)))
        n2 = min(math.ceil((len(y) / sahne_ses.SR) / spc), n_enfazla)
        if n2 <= n:
            break
        n = n2
    await workers._in_thread(sahne_ses.yaz, y, audio_path)
    req._tts_uyarisi = "; ".join(filter(None, [
        "TTS sahne senkronu: scene_speech verilmediği için konuşma sahne sürelerine göre otomatik bölündü"
        if req._sahne_konusma_otomatik else None,
        sahne_ses.uyari_metni(bilgiler)])) or None
    print(f"[pipeline] TTS sahne senkronu: {len(sirali)} replik, sahne başları "
          f"{[round(b, 2) for b, _ in sirali]}, toplam {len(y) / sahne_ses.SR:.2f} sn"
          + (f" | {req._tts_uyarisi}" if req._tts_uyarisi else ""))
    import types
    return types.SimpleNamespace(returncode=0, stderr="")


async def _run_tts_lipsync_pipeline(
    req_speech: str, req_voice: str, req_lang: str, req_emotion: str,
    req_duration: float, path: str, ts: str, uid: str,
    job=None,
    pre_audio_path: str = None,
    lipsync: bool = True,
    motor: str = "oto",
    tts_stil: Optional[str] = None,
    ses_profili: Optional[str] = None,
):
    """
    TTS uretir (veya onceden uretilmis dosyayi kullanir), lipsync uygular, ses gomme fallback yapar.
    (path) uzerinde calisir; yeni dosya yolunu ve lipsync_warning'i doner.
    """
    tts_script = os.path.join(config.RUNPOD_DIR, "tts.py")
    tts_py     = config.TTS_PYTHON if os.path.exists(config.TTS_PYTHON) else sys.executable
    emo_key    = req_emotion.lower().strip()
    emo        = config.EMOTION_PARAMS.get(emo_key, config.EMOTION_PARAMS["nötr"])

    if pre_audio_path and os.path.exists(pre_audio_path):
        audio_path = pre_audio_path
        print(f"[pipeline] Onceden uretilen TTS kullaniliyor: {audio_path}")
    else:
        audio_path = os.path.join(config.OUTPUT_DIR, f"tts_gen_{ts}_{uid}.wav")

        voice_key = req_voice.lower().strip()
        ref_path  = config.VOICE_REFS.get(voice_key)
        if ref_path and os.path.exists(ref_path):
            print(f"[pipeline] TTS referans ses: {ref_path}")
        else:
            ref_path = None
            print(f"[pipeline] TTS referans ses bulunamadi ({voice_key}), varsayilan kullaniliyor")

        print(f"[pipeline] TTS: '{req_speech[:60]}'  voice={req_voice}  emotion={req_emotion}  "
              f"exag={emo['exaggeration']}  cfg={emo['cfg']}")
        if job:
            job["stage"] = "ses uretiliyor (TTS)"
            job["progress"] = 72

        async with state._GPU_LOCK:
            tts_result = await workers._in_thread(
                workers._tts_worker,
                req_speech, audio_path, req_lang,
                emo["exaggeration"], emo["cfg"],
                tts_script, tts_py, ref_path,
                stil=tts_stil if tts_stil else config.EMOTION_STIL.get(emo_key),
                motor=motor,
                **({"profil": ses_profili} if ses_profili else {}),
            )
        if tts_result.returncode != 0:
            try:
                os.remove(audio_path)
            except FileNotFoundError:
                pass
            raise RuntimeError(f"TTS hatasi: {tts_result.stderr[-300:]}")

    audio_secs = workers._audio_duration(audio_path)
    print(f"[pipeline] Ses suresi: {audio_secs:.2f} sn")

    lipsync_warning = None
    out_sesli = path.replace(".mp4", "_sesli.mp4")
    orig_path = path
    lipsync_script = os.path.join(config.RUNPOD_DIR, "lipsync.sh")
    if lipsync:
        print("[pipeline] LatentSync uygulanıyor ...")
    if job:
        job["stage"] = "dudak senkronu uygulanıyor" if lipsync else "ses videoya ekleniyor"
        job["progress"] = 78

    # VRAM FIX: LatentSync ~28 GiB gerektirir; .to("cpu") yeterli degil — PIPE tamamen silinmeli.
    async with state._GPU_LOCK:
        # Onceki reload hatasi varsa yeniden yukle (baslangic yuklemesi surerken
        # ikinci bir load_model baslatma: iki model VRAM'e sigmaz)
        if state.PIPE is None and state._PIPE_RELOAD_FAILED and not state._MODEL_LOADING:
            await workers._in_thread(model_loader.load_model_tracked)
            state._PIPE_RELOAD_FAILED = False
        # Yüz yoksa LatentSync kesin düşer: Wan'ı boşa silip ~100 s'de geri yüklememek için
        # önce LatentSync'in kendi algılayıcısıyla örnek karelere bak (kontrol yapılamazsa dene).
        yuz = (await workers._in_thread(workers._yuz_kontrol_worker, path)) if lipsync else False
        if not lipsync:
            r = None
            print("[pipeline] Ekran dışı anlatım: dudak senkronu uygulanmıyor, ses gömülecek")
        elif yuz is False:
            r = None
            print("[pipeline] Videonun bazı/tüm karelerinde yüz yok: lipsync atlandı, Wan VRAM'de kaldı")
        else:
            pipe_was_loaded = state.PIPE is not None
            if pipe_was_loaded:
                await workers._in_thread(workers._wan_lipsync_offload_worker)
            try:
                r = await workers._in_thread(workers._lipsync_worker, path, audio_path, out_sesli, lipsync_script)
            finally:
                if pipe_was_loaded:
                    await workers._in_thread(workers._wan_lipsync_is_sonu_worker)

    if r is not None and r.returncode == 0:
        out_sesli_aac = out_sesli.replace("_sesli.mp4", "_sesli_aac.mp4")
        r_aac = await workers._in_thread(workers._audio_embed_worker, out_sesli, audio_path, out_sesli_aac)
        if r_aac.returncode == 0:
            try:
                os.remove(out_sesli)
            except FileNotFoundError:
                pass
            out_sesli = out_sesli_aac
        else:
            print(f"[pipeline] Lipsync sonrası ses gömme hatası: {r_aac.stderr.decode(errors='replace')[-100:]}")
        path = out_sesli
        try:
            os.remove(orig_path)
        except FileNotFoundError:
            pass
    else:
        if r is None and not lipsync:
            lipsync_warning = None
        elif r is None:
            lipsync_warning = "Videonun bazı/tüm karelerinde yüz yok; dudak senkronu atlandı, ses gömüldü"
        else:
            warn_raw = r.stderr[-200:].strip() if r.stderr else ""
            lipsync_warning = warn_raw or "Lipsync basarisiz, ses gomme kullanildi"
        if lipsync_warning:
            print(f"[pipeline] Lipsync hatasi — AAC gömme fallback: {lipsync_warning}")
        r2 = await workers._in_thread(workers._audio_embed_worker, path, audio_path, out_sesli)
        if r2.returncode == 0:
            path = out_sesli
            try:
                os.remove(orig_path)
            except FileNotFoundError:
                pass
        else:
            _delete_file_bg(out_sesli)
            stderr2 = r2.stderr.decode(errors="replace")[-200:]
            print(f"[pipeline] Ses gomme hatasi: {stderr2}")

    try:
        os.remove(audio_path)
    except FileNotFoundError:
        pass

    return path, lipsync_warning


def _muzik_turu(req):
    """İstenen fon müziğinin somut türü ya da None. "oto" prompt/konu/konuşma metninden türetilir; ipucu
    yoksa duygudan, o da yoksa nötr sakin_ambiyans. İstek alanından saf türetme: modül durumu yok."""
    metin = " ".join(filter(None, [req.prompt, req.topic, req.speech]))
    return muzik_kutuphanesi.tur_coz(req.muzik_turu, metin, req.emotion)


def _ses_bekleniyor(req) -> bool:
    """Videoda ses akışı olmalı mı? SFX, konuşma (TTS/lipsync) ya da fon müziği istenmişse evet: ses adımı sessizce
    düşerse QC P0 AUDIO_STREAM_ZERO ile reddeder (eskiden yalnız sfx_events bakılıyordu; konuşma ve
    senkron /generate yolu kapsam dışıydı)."""
    muzik = (getattr(req, "muzik_turu", None) or "").strip()
    return bool(getattr(req, "sfx_events", None) or (getattr(req, "speech", None) or "").strip()
                or muzik not in ("", "yok"))


# 60 fps kuralı (Mert): RIFE_FALLBACK varsa iş BAŞARILI dönmez (diğer QC hataları uyarıyla teslim edilir).
# FRAME_DUPLICATION_16FPS (videodan ölçülen kadans) de işi reddeder: Faz F pod testinde (13 Ara) iki gerçek
# 4K60 çıktıda da kapsam 0.0 / ayni_kare_pct 0.0 ölçüldü, yani yanlış pozitif riski ölçülerek elendi.
# QC_TEKRAR_VETO=0 ile yalnız P0 raporu + iş uyarısına düşürülebilir.
QC_IS_REDDI = ("RIFE_FALLBACK",)
QC_TEKRAR_KODU = "FRAME_DUPLICATION_16FPS"


def _qc_tekrar_veto() -> bool:
    return os.environ.get("QC_TEKRAR_VETO", "1").strip().lower() not in ("0", "false", "hayir", "hayır", "off")


def _qc_is_reddi(qc_result) -> list:
    """İşi başarısız saydıran QC P0 kodları (yoksa boş liste)."""
    reddeden = QC_IS_REDDI + ((QC_TEKRAR_KODU,) if _qc_tekrar_veto() else ())
    return [k for k in ((qc_result or {}).get("p0") or []) if k in reddeden]


def _qc_tekrar_uyarisi(qc_result):
    """Kare tekrarı ölçüldü ama iş reddedilmiyorsa (QC_TEKRAR_VETO=0) iş uyarısı metni, yoksa None."""
    if QC_TEKRAR_KODU in ((qc_result or {}).get("p0") or []) and not _qc_tekrar_veto():
        return ("QC: videoda 16 fps kare tekrarı deseni ölçüldü (FRAME_DUPLICATION_16FPS); gerçek 60 fps "
                "olmayabilir")
    return None


def _qc_red_mesaji(kodlar, path) -> str:
    return (f"QC RED ({', '.join(kodlar)}): RIFE ara kare üretemedi ya da video kare tekrarı içeriyor; "
            f"60 fps kuralı sağlanmadı, video teslim edilmedi. İncelemek için saklandı: {os.path.basename(path)}")


async def _apply_qc(path: str, duration_secs: float, resolution: str,
                    audio_bekleniyor: bool = False, rife_yedek: bool = False) -> dict:
    if not _QC_OK:
        return {}
    try:
        req_dur = duration_secs if duration_secs > 0 else None
        qc = await workers._in_thread(_run_qc, path, req_dur, resolution,
                                      audio_bekleniyor=audio_bekleniyor,
                                      target_fps=workers.uretim_fps(resolution),
                                      rife_yedek=rife_yedek)
        summary = {
            "pass":         qc["pass"],
            "karar":        qc.get("karar"),
            "p0":           qc.get("p0", []),
            "p1":           qc.get("p1", []),
            "errors":       qc.get("errors", []),
            "uyarilar":     qc.get("uyarilar", []),
            "elapsed_secs": qc.get("elapsed_secs"),
        }
        if not qc["pass"]:
            print("[qc] UYARI: kalite basarisiz — video yine de teslim ediliyor")
        for _u in summary["uyarilar"]:
            print(f"[qc] UYARI: {_u}")
        return summary
    except Exception as _qce:
        print(f"[qc] beklenmedik hata, atlaniyor: {_qce}")
        return {}


def _zincir_istek(req) -> bool:
    """Kare zincirleme açık mı? None (varsayılan): I2V sunucuda açık. T2V'de başlangıç karesi yok."""
    z = getattr(req, "zincir", None)
    return bool(state.PIPE_IS_I2V) if z is None else bool(z) and bool(state.PIPE_IS_I2V)


# Üretim modları (istemci steps/guidance verirse onunki geçer):
#   turbo  : fuse edilmiş LightX2V LoRA + TURBO_ADIM adım, CFG 1 (+ SageAttention). Varsayılan.
#   sinema : turbo LoRA iptal, SINEMA_ADIM adım, CFG 5, First Block Cache (hizlandir.SINEMA_ONBELLEK_ESIGI).
TURBO_ADIM = 4  # Mert kararı: 4 adım + CFG 1 sabit, artırılmaz
SINEMA_ADIM, SINEMA_CFG = 20, 5.0
SINEMA_ADIM_5B = 40  # 5B normal modda zaten 30 adım; 20 adım sinemayı normalden kötü yapardı
URETIM_MODLARI = ("turbo", "sinema")

async def _uret_birlestir_vision(
    final_prompt, negative, width, height, clip_frames, n_clips, steps, guidance, seed,
    ts, uid, job, req, path, actual_dur, etiket,
):
    """Wan üretimi + birleştirme, ardından görsel QC (2. katman). QC re-roll derse (bozuk/bulanık/prompta
    uymayan) farklı seed ile yeniden üretir; büyütme (ESRGAN/SeedVR2) bu fonksiyondan SONRA, yalnız geçen
    ya da deneme hakkı biten klibe yapılır. Dönüş: (path, vision_sonucu).

    best-of-N: her deneme ayrı dosyaya yazılır ve saklanır. Hiçbiri geçmezse en yüksek CLIP uyum skorlu
    deneme teslim edilir: skor >= qc_kapisi.LOW_QUALITY_MIN_SCORE ise "low_quality_warning", altındaysa
    "qc_failed" (skor yoksa son deneme, "qc_failed"); her durumda iş uyarısı yazılır. Eskiden
    re-roll önceki denemeyi siliyor, daha iyi olsa bile hep SON deneme teslim ediliyordu."""
    import qc_kapisi
    deneme = 1
    denemeler = []  # (cikis, vision, skor): teslim edilmeyenler sonunda silinir
    kok, uzanti = os.path.splitext(path)

    def _sec(secilen):
        for d_yol, _v, _s in denemeler:
            if d_yol != secilen:
                try:
                    os.remove(d_yol)
                except FileNotFoundError:
                    pass

    while True:
        d_seed = seed + workers.REROLL_SEED_ADIMI * (deneme - 1)
        d_uid = uid if deneme == 1 else f"{uid}r{deneme}"
        d_path = path if deneme == 1 else f"{kok}_r{deneme}{uzanti}"
        async with state._GPU_LOCK:
            clip_60_paths, intermediates = await workers._in_thread(
                workers._generate_clips_worker,
                final_prompt, negative, width, height, clip_frames, n_clips,
                steps, guidance, d_seed, ts, d_uid, job,
                req.lora_path, req.lora_scale,
                req.reference_image_b64,
                dst_fps=workers.uretim_fps(req.resolution),
                turbo_kapali=bool(getattr(req, "sinema", False)),
                zincir=_zincir_istek(req),
            )
        if job is not None:
            job["stage"]    = "klip birlestiriliyor"
            job["progress"] = 72
        cikis = await workers._in_thread(
            workers._concat_and_postprocess_worker,
            clip_60_paths, intermediates, d_path, actual_dur, ts, d_uid, req.resolution,
        )
        if job is not None:
            job["stage"] = "gorsel kalite kontrolu"
        # GPU kilidi içinde: CLIP ilk yüklemesi başka bir iş parçacığındaki LoRA/model yüklemesiyle
        # (accelerate init_empty_weights global yaması) çakışınca parametreler meta'da kalıyordu
        # (pod 6 Ara: "Cannot copy out of meta tensor"). QC 5-8 sn; seri çalışması güvenli.
        async with state._GPU_LOCK:
            vision = await workers._in_thread(workers._vision_qc_worker, cikis, final_prompt,
                                              False)  # ses bu aşamada yok; ses içeriği sfx aşamasında denetlenir
        if job is not None:
            job["vision_qc"] = workers.vision_ozet(vision, deneme)
            for _u in (vision.get("uyarilar") or []):
                if _u not in (job.get("warning") or ""):
                    job["warning"] = "; ".join(filter(None, [job.get("warning"), _u]))
        skor = ((vision.get("checks") or {}).get("alignment") or {}).get("score")
        denemeler.append((cikis, vision, skor))
        if not workers.vision_reroll(vision, deneme, turbo=not bool(getattr(req, "sinema", False))):
            if not vision.get("pass", True):
                # Net teslim kuralı (hiçbir deneme geçmedi; iş asla düşürülmez, her durum işaretlenir):
                #  - en iyi skor >= LOW_QUALITY_MIN_SCORE: en iyi deneme, status=low_quality_warning
                #  - en iyi skor <  eşik:                  yine en iyi deneme, status=qc_failed
                #  - hiç skor yok (CLIP kapalı/yüklenemedi): son deneme, status=qc_failed
                puanli = [d for d in denemeler if d[2] is not None]
                en_iyi = max(puanli, key=lambda d: d[2]) if puanli else denemeler[-1]
                cikis = en_iyi[0]
                best_deneme = denemeler.index(en_iyi) + 1
                if en_iyi[2] is not None and en_iyi[2] >= qc_kapisi.LOW_QUALITY_MIN_SCORE:
                    durum = "low_quality_warning"
                    uyari = f"görsel QC geçilemedi; en iyi deneme (CLIP {en_iyi[2]:.2f}) teslim edildi"
                elif en_iyi[2] is not None:
                    durum = "qc_failed"
                    uyari = (f"görsel QC geçilemedi; en iyi deneme bile eşik altında (CLIP {en_iyi[2]:.2f} < "
                             f"{qc_kapisi.LOW_QUALITY_MIN_SCORE}), kalite düşük olabilir")
                else:
                    durum = "qc_failed"
                    uyari = "görsel QC geçilemedi (uyum skoru yok); son deneme teslim edildi"
                vision = {**en_iyi[1], "status": durum, "best_deneme": best_deneme,
                          "best_score": round(en_iyi[2], 4) if en_iyi[2] is not None else None}
                print(f"[{etiket}] gorsel QC {deneme} denemede gecmedi — {durum}: deneme {best_deneme} "
                      f"teslim ediliyor (skor {vision['best_score']})")
                if job is not None:
                    job["vision_qc"] = {**workers.vision_ozet(vision, deneme), "status": durum,
                                        "best_score": vision["best_score"], "best_deneme": best_deneme}
                    job["warning"] = "; ".join(filter(None, [job.get("warning"), uyari]))
            _sec(cikis)
            return cikis, vision
        print(f"[{etiket}] gorsel QC re-roll ({vision.get('errors')}): deneme {deneme + 1}, "
              f"seed {seed + workers.REROLL_SEED_ADIMI * deneme}")
        deneme += 1
        if job is not None:
            job["stage"]    = f"yeniden uretiliyor (deneme {deneme})"
            job["progress"] = 10


# ---------------------------------------------------------------------------
# Async is arka plan gorevi -- RunPod 524 proxy timeout cozumu
# ---------------------------------------------------------------------------

async def _run_generate_job(jid: str, job: dict, req: "GenerateRequest"):
    """İşler sırayla (FIFO) baştan sona çalışır.

    Eşzamanlı işler GPU kilidini aşama aşama paylaşınca (üretim → QC → 4K büyütme) asyncio.Lock
    FIFO olduğundan neredeyse bitmiş bir işin büyütme aşaması sonradan gelen tüm işlerin üretim
    adımlarının arkasına düşüyordu (pod 6 Ara: sinema dans %76'da 25+ dk bekledi, sonraki 3 iş
    bitti). İş sırası kilidi bunu önler; GPU kilidi diğer uç noktalarla dışlamayı sürdürür.
    """
    if state._IS_SIRASI is None:
        state._IS_SIRASI = asyncio.Lock()
    try:
        async with state._IS_SIRASI:
            job["status"] = "running"
            await _run_generate_job_ic(jid, job, req)
    finally:
        job["bitis"] = time.time()   # kayıt temizliği (jobs.cleanup) süreyi buradan sayar
        # İş bitti (done/error): büyütme/lipsync/SFX için boşaltılan Wan işin İÇİNDE geri yüklenmedi
        # (tembel yükleme). Sunucu boştayken arka planda hazırlanır ki sonraki iş yükleme beklemesin.
        _wan_on_isit()


def _isitma_acik() -> bool:
    """İş sonu Wan ısıtması yapılsın mı?

    Isıtma yalnızca pod bir sonraki işi beklerken AÇIK kalacaksa kazanç sağlar: Wan'ı diskten geri okumak
    A40 + network volume'da ~81 sn (Faz F ölçümü, 13 Ara) ve bu süre GPU faturasına yazılır. Pod boşta
    kendini durduracak şekilde kurulmuşsa (BOSTA_DURDUR=1 ya da app.py'nin STUDYO_BOSTA_DK sayacı) ya da
    operatör her işten sonra pod'u durduruyorsa, ısıtma tamamen boşa gider: model yüklenir ve hemen
    ardından pod kapanır. Bu yüzden boşta otomatik durdurma açıkken varsayılan KAPALI.
    WAN_IS_SONU_ISIT açıkça verilirse (1/0) her zaman o kazanır."""
    deger = os.environ.get("WAN_IS_SONU_ISIT", "").strip().lower()
    if deger:
        return deger not in ("0", "false", "hayir", "hayır", "off")
    return not _pod_bosta_duruyor()


def _pod_bosta_duruyor() -> bool:
    """Pod boşta kalınca kendini durduracak mı (bosta_bekci BOSTA_DURDUR / app.py STUDYO_BOSTA_DK)?

    Burada STUDYO_BOSTA_DK varsayılanı bilerek 0 ("durdurma yok"), app.py:413'teki 20 dk DEĞİL (Y2 notu):
    app.py bu pod'da çalışmıyor olabilir, 20 varsaymak o zaman ısıtmayı gereksiz kapatırdı. Yani değişkeni
    kimse vermemişken app.py ayrı bir süreç olarak çalışıyorsa pod 20 dk sonra kapanacağı hâlde burası
    "durdurma yok" görür. Bu belirsizliğe güvenilmez: pod'un ısıtma kararı açık değere dayanır
    (sunucu_baslat.sh WAN_IS_SONU_ISIT=0 verir); bu otomatik karar yalnızca yedek bir sinyaldir."""
    if bosta_bekci.durdurma_acik():
        return True
    try:
        return float(os.environ.get("STUDYO_BOSTA_DK", "0")) > 0
    except ValueError:
        return False


def _wan_on_isit():
    """Tembel bırakılan Wan'ı iş bittikten sonra arka planda GPU kilidiyle geri getirir.
    Isıtma kapalıysa (bkz. _isitma_acik) yalnız sonraki üretim yükler (_wan_hazirla). Tek kopya çalışır."""
    if not state._WAN_TEMBEL_BIRAKILDI:
        return
    if not _isitma_acik():
        print("[vram] iş sonu Wan ısıtması atlandı (pod boşta durduruluyor ya da WAN_IS_SONU_ISIT=0); "
              "Wan bir sonraki üretimde yüklenecek")
        return
    t = state._RELOAD_TASK
    if t is not None and not t.done():
        return

    async def _isit():
        async with state._GPU_LOCK:
            if not state._WAN_TEMBEL_BIRAKILDI:
                return  # arada başka bir üretim zaten yükledi
            try:
                await workers._in_thread(workers._wan_hazirla)
            except Exception as exc:  # sonraki üretim yeniden dener; /health reload_failed gösterir
                print(f"[vram] iş sonu Wan ısıtma başarısız: {exc}")

    state._RELOAD_TASK = asyncio.create_task(_isit())
    state._background_tasks.add(state._RELOAD_TASK)
    state._RELOAD_TASK.add_done_callback(state._background_tasks.discard)


async def _run_generate_job_ic(jid: str, job: dict, req: "GenerateRequest"):
    """
    /jobs/generate tarafindan arka planda baslatilir.
    state._pending_gpu_requests endpoint tarafindan artirildi; finally'de azaltilir.
    """
    t0 = time.time()
    audio_path_pre = None
    path = None
    _sfx_kaynak = None
    try:
        prompt_stripped = req.prompt.strip()
        _ku = _konusma_uyarisi(prompt_stripped, req.speech)
        if _ku:
            job["warning"] = _ku
            print(f"[job:{jid[:8]}] UYARI: {_ku}")
        if req._oto_ortam:
            job["warning"] = "; ".join(filter(None, [job.get("warning"), OTO_ORTAM_UYARISI]))
        if req._etiket_uyarisi:
            job["warning"] = "; ".join(filter(None, [job.get("warning"), req._etiket_uyarisi]))

        # sinema: kendi sabit üretim boyutu (config.SINEMA_URETIM_BOYUTU; çok adım + CFG 5, 1280x720'de
        # çok yavaş) + büyütme; 4k: 720p üretilip hd60 ile 3840x2160/24'e büyütülür. Dikeyde kenarlar yer
        # değiştirir (480x848, 720x1280). "sinema" anahtarı kullanıcı şemasının (_VALID_RESOLUTIONS) dışında.
        width, height = config.uretim_boyutu("sinema" if req.sinema else req.resolution, _dikey_istek(req))

        negative = _kacin_negatif(req, req.negative or config.varsayilan_negatif(prompt_stripped))

        final_prompt    = prompt_stripped
        job["stage"]    = "prompt hazirlaniyor"
        job["progress"] = 2
        if req.enhance and _GELISTIR_OK and not req.scenes:  # sahne akışında klip başına geliştirilir
            try:
                dikey = height > width
                sonuc = _gelistir(prompt_stripped, dikey=dikey, llm=False)
                final_prompt = sonuc["prompt"]
                negative = _kadraj_negatif(req, negative, sonuc)
                job["enhanced_prompt"] = urllib.parse.quote(final_prompt[:500])
                print(f"[job:{jid[:8]}] prompt gelistirildi: {final_prompt[:80]}")
            except Exception as _ge:
                print(f"[job:{jid[:8]}] prompt gelistirme basarisiz: {_ge}")
        job["progress"] = 5

        # --- TTS: GPU kilidi ile video uretiminden once tamamlanir (sure tahmini) ---
        audio_secs = 0.0
        actual_dur = req.duration

        if req.speech:
            tts_script = os.path.join(config.RUNPOD_DIR, "tts.py")
            tts_py     = config.TTS_PYTHON if os.path.exists(config.TTS_PYTHON) else sys.executable
            emo_key    = req.emotion.lower().strip()
            emo        = config.EMOTION_PARAMS.get(emo_key, config.EMOTION_PARAMS["nötr"])
            ts         = time.strftime('%Y%m%d_%H%M%S')
            uid        = uuid.uuid4().hex[:8]
            audio_path_pre = os.path.join(config.OUTPUT_DIR, f"tts_pre_{ts}_{uid}.wav")

            voice_key = req.voice.lower().strip()
            ref_path  = config.VOICE_REFS.get(voice_key)
            if not (ref_path and os.path.exists(ref_path)):
                ref_path = None

            job["stage"]    = "ses uretiliyor (TTS)"
            job["progress"] = 6

            tts_pre = await _tts_pre_uret(req, audio_path_pre, emo, emo_key, tts_script, tts_py, ref_path)
            if req._tts_uyarisi:
                job["warning"] = "; ".join(filter(None, [job.get("warning"), req._tts_uyarisi]))
            if tts_pre.returncode != 0:
                try:
                    os.remove(audio_path_pre)
                except FileNotFoundError:
                    pass
                raise RuntimeError(f"TTS hatasi: {tts_pre.stderr[-300:]}")

            audio_secs = workers._audio_duration(audio_path_pre)
            if audio_secs > 0:
                spc = config.MAX_FRAMES / config.SRC_FPS
                actual_dur = min(max(req.duration, math.ceil(audio_secs / spc) * spc), 30.0)

        secs_per_clip = config.MAX_FRAMES / config.SRC_FPS
        if actual_dur > 0:
            n_clips     = math.ceil(actual_dur / secs_per_clip)
            clip_frames = config.MAX_FRAMES
        else:
            n_clips     = 1
            clip_frames = ((req.frames - 1) // 4) * 4 + 1

        os.makedirs(config.OUTPUT_DIR, exist_ok=True)
        uid  = uuid.uuid4().hex[:8]
        ts   = time.strftime('%Y%m%d_%H%M%S')
        path = os.path.join(config.OUTPUT_DIR, f"wan_{ts}_{uid}.mp4")

        final_prompt = _klip_promptlari(req, final_prompt, n_clips, secs_per_clip, height > width, f"job:{jid[:8]}")
        if isinstance(final_prompt, list):
            job["enhanced_prompt"] = urllib.parse.quote(" | ".join(final_prompt)[:1500])
        print(f"[job:{jid[:8]}] {width}x{height} steps={req.steps} frames={clip_frames} n_clips={n_clips}")
        if req.guidance <= 1.0:
            # Faz F: negatif prompt CFG 1'de hiç uygulanmıyor (bkz. config.WAN_NEGATIVE üstündeki not).
            # Log'da görünsün ki kimse "negatife terim ekledim" diye ölü düzeltme yazmasın.
            print(f"[job:{jid[:8]}] NOT: guidance={req.guidance} -> negatif prompt UYGULANMIYOR "
                  f"(yalnız Sinema/CFG>1'de etkili); kalite kuralları olumlu promptta olmalı")

        job["stage"]    = "video uretiliyor"
        job["progress"] = 10
        job["_retry_count"] = 0
        _t0_diffusion = time.time()
        # load_sn: işin başından üretime kadar hazırlık (prompt + TTS ön sesi); model yüklemesi sunucu
        # açılışındadır, işe dahil değil. Eskiden _t_load hiç yazılmıyordu (timing.load_sn hep None).
        job["_t_load"] = round(_t0_diffusion - t0, 1)
        path, _vision = await _uret_birlestir_vision(
            final_prompt, negative, width, height, clip_frames, n_clips,
            req.steps, req.guidance, req.seed, ts, uid, job, req, path, actual_dur, f"job:{jid[:8]}",
        )
        job["_t_diffusion"] = round(time.time() - _t0_diffusion, 1)
        # re-roll sayısı: _uret_birlestir_vision job["vision_qc"]["deneme"]'ye son denemeyi yazar
        # (eskiden hiç yazılmayan job["_deneme"] okunuyordu: retry_sayisi hep 0'dı)
        job["_retry_count"] = max(0, int((job.get("vision_qc") or {}).get("deneme") or 1) - 1)
        _sfx_kaynak = _sfx_kaynagi_sakla(path, req) if req.sfx_events else None
        if req.resolution in workers.BUYUTME_HEDEFI:
            job["stage"]    = f"{req.resolution} buyutuluyor"
            job["progress"] = 76
            _t0_upscale = time.time()
            async with state._GPU_LOCK:
                # offload RAM yetmezse PIPE'ı boşaltabilir (None olur); geri yükleme bayrağa bakar
                pipe_was_loaded = state.PIPE is not None
                if pipe_was_loaded:
                    await workers._in_thread(workers._wan_cpu_offload_worker)
                try:
                    path, _upscaler_name, _esrgan_uyari = await workers._in_thread(
                        workers._hd60_worker, path, req.resolution, req.baslik, req.baslik_sure,
                        req.speech if req.altyazi else None, audio_path_pre if req.altyazi else None,
                        req.baslik_listesi)
                finally:
                    if pipe_was_loaded:
                        await workers._in_thread(workers._wan_is_sonu_worker)
            job["_t_upscale"]    = round(time.time() - _t0_upscale, 1)
            job["_upscaler_name"] = _upscaler_name
            if _esrgan_uyari:
                job["warning"] = "; ".join(filter(None, [job.get("warning"), _esrgan_uyari]))
        else:
            job["_t_upscale"]    = None
            job["_upscaler_name"] = None
            if req.baslik or req.altyazi or req.baslik_listesi:
                job["warning"] = "; ".join(filter(None, [job.get("warning"),
                    "baslik/altyazi yalnizca 1080p/4K'da uygulanir (720p'de atlandi)"]))

        # --- Lipsync + ses gömme ---
        lipsync_warning = None
        _t0_ses_mux = time.time()
        if req.speech:
            path, lipsync_warning = await _run_tts_lipsync_pipeline(
                req.speech, req.voice, req.lang, req.emotion,
                actual_dur, path, ts, uid, job,
                pre_audio_path=audio_path_pre,
                lipsync=req.lipsync is not False,
                motor=req.motor,
                tts_stil=req.tts_stil,
                ses_profili=req.ses_profili,
            )
            if lipsync_warning:
                # Türkçe karakterleri koru; sadece satırsonlarını boşluğa çevir
                job["lipsync_warning"] = " ".join(lipsync_warning.split())[:300]

        # --- Ses efektleri (prompttaki SES tarifi; zamanlı) ---
        _muzik = _muzik_turu(req)
        _gecis = _gecis_anlari(req)
        if req.sfx_events or _muzik or _gecis:
            job["stage"]    = "ses efektleri ekleniyor"
            job["progress"] = 90
            path, _sfx_uyari = await _sfx_uygula(path, req.sfx_events or [], _sfx_kaynak, _muzik, _gecis)
            if _sfx_uyari:
                job["warning"] = "; ".join(filter(None, [job.get("warning"), _sfx_uyari]))
        _sfx_kaynagini_birak(_sfx_kaynak)
        job["_t_ses_mux"] = round(time.time() - _t0_ses_mux, 1)

        # --- Kare/süre kilidi (FAZ H Madde 4a): zincir+RIFE+hd60+lipsync kümülatif yuvarlamasının
        # teslimden önce son kez kapatıldığı tek nokta (bkz. workers._sure_kilitle_worker docstring) ---
        path = await workers._in_thread(
            workers._sure_kilitle_worker, path, actual_dur, workers.uretim_fps(req.resolution))

        # --- QC kapısı ---
        t_qc = time.time()
        qc_result = await _apply_qc(path, actual_dur, req.resolution,
                                    audio_bekleniyor=_ses_bekleniyor(req),
                                    rife_yedek=bool(job.get("rife_yedek")))
        t_qc_sure = round(time.time() - t_qc, 1)
        if qc_result:
            job["qc"] = qc_result
        _tekrar_uyari = _qc_tekrar_uyarisi(qc_result)
        if _tekrar_uyari:
            job["warning"] = "; ".join(filter(None, [job.get("warning"), _tekrar_uyari]))
        for _qc_u in (qc_result.get("uyarilar") or []):
            if _qc_u not in (job.get("warning") or ""):
                job["warning"] = "; ".join(filter(None, [job.get("warning"), _qc_u]))
        _red = _qc_is_reddi(qc_result)
        if _red:
            job["red_video"] = os.path.basename(path)
            _mesaj = _qc_red_mesaji(_red, path)
            path = None  # video silinmez (inceleme için), ama teslim de edilmez
            raise RuntimeError(_mesaj)

        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            raise RuntimeError("Video uretimi basarisiz: cikti dosyasi bos veya yok")

        elapsed = round(time.time() - t0, 1)
        print(f"[job:{jid[:8]}] tamamlandi: {path}  ({elapsed}s)")

        job["status"]   = "done"
        job["stage"]    = "tamamlandi"
        job["progress"] = 100
        job["elapsed"]  = elapsed
        job["result"]   = os.path.basename(path)
        # ERR-FOX-05: 6-kalem süre dökümü (profiling)
        job["timing"] = {
            "load_sn":        job.get("_t_load"),
            "diffusion_sn":   job.get("_t_diffusion"),
            "upscale_sn":     job.get("_t_upscale"),
            "upscaler":       job.get("_upscaler_name"),
            "ses_mux_sn":     job.get("_t_ses_mux"),
            "qc_sn":          t_qc_sure,
            "retry_sayisi":   job.get("_retry_count", 0),
            "toplam_sn":      elapsed,
        }
        print(
            f"[job:{jid[:8]}] TIMING"
            f" load={job.get('_t_load')} | diff={job.get('_t_diffusion')}"
            f" | upscale={job.get('_t_upscale')} | sfx_mux={job.get('_t_ses_mux')}"
            f" | qc={t_qc_sure} | retry={job.get('_retry_count', 0)} | toplam={elapsed}"
        )

    except Exception as e:
        job["status"]  = "error"
        job["error"]   = str(e)
        job["elapsed"] = round(time.time() - t0, 1)
        print(f"[job:{jid[:8]}] hata: {e}")
        # Büyütme/ses/QC adımı patlarsa o ana kadarki video (wan_*.mp4, *_4k24.mp4 ...) kimseye teslim
        # edilmiyor: silinmezse çıktı klasöründe birikir.
        if path:
            _delete_file_bg(path)
    finally:
        state._pending_gpu_requests -= 1
        _sfx_kaynagini_birak(_sfx_kaynak)     # hata yolunda sabit bağlantı çıktı klasöründe kalmasın
        if audio_path_pre:
            try:
                os.remove(audio_path_pre)
            except FileNotFoundError:
                pass


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/", response_class=HTMLResponse)
async def index():
    if config.SUNUCU_5B:  # mod açıklamaları gerçekte çalışan ayarı göstersin
        return HTMLResponse(_HTML.replace("4 adım, hızlı (LightX2V + SageAttention)", "30 adım, Wan 2.2 5B")
                            .replace("20 adım, en yüksek kalite", f"{SINEMA_ADIM_5B} adım, en yüksek kalite"))
    return HTMLResponse(_HTML)


@app.get("/estimate")
async def estimate(duration: float = 5.0, resolution: str = "1080p"):
    secs_per_clip = config.MAX_FRAMES / config.SRC_FPS
    n_clips = math.ceil(max(duration, 0.1) / secs_per_clip)
    is_1b3  = state.ACTIVE_MODEL and "1.3B" in state.ACTIVE_MODEL

    clip_gen_s  = 25 if is_1b3 else 150
    clip_rife_s = 4 if state.RIFE_NET is not None else 8
    total_s     = n_clips * (clip_gen_s + clip_rife_s)

    return {
        "duration_s":  duration,
        "n_clips":     n_clips,
        "model":       state.ACTIVE_MODEL or "unknown",
        "rife_mode":   "in-process" if state.RIFE_NET is not None else "subprocess",
        "est_seconds": total_s,
        "est_minutes": round(total_s / 60, 1),
        "note":        "RTX 4090 icin tahmin; farkli GPU'da degisir",
    }


class GenerateRequest(BaseModel):
    # Bilinmeyen alan 422 ile reddedilir: eskiden sessizce yok sayılıyordu (pod testi 12 Ara:
    # num_frames=81 / ses_turu="tts_erkek" gönderildi; ikisi de alan değil -> varsayılan süreyle ~1 sn,
    # sessiz video üretildi, hata dönmedi). Süre: duration (sn); konuşma: speech / topic; ses: voice, motor.
    model_config = ConfigDict(extra="forbid")
    prompt:     str
    negative:   Optional[str]  = None
    resolution: str            = "1080p"   # arayüzde 480p yok; varsayılan 1080p (Mert, 13 Ara)
    frames:     int            = 17
    # Varsayılan 5 sn (eskiden 0: alan unutulunca tek 17 karelik klip, ~1 sn video). 0 = frames modu.
    duration:   float          = 5.0
    steps:      int            = TURBO_ADIM
    guidance:   float          = 1.0
    seed:       int            = 42
    enhance:    bool           = True
    mod:        Optional[str]  = None    # "turbo" (varsayılan) | "sinema"; None: sinema alanından
    topic:   Optional[str] = None    # kısa konu → genişletilir; tam metinse aynen okunur
    speech:  Optional[str] = None    # hazır seslendirme metni (aynen okunur)
    voice:   str           = "nötr"
    motor:   str           = "oto"   # oto|voxcpm2|trendyol|chatterbox
    tts_stil: Optional[str] = None   # konuşma tarzı (voxcpm2)
    ses_profili: Optional[str] = None  # ses_profilleri.PROFILLER (ince/kalın, akıcı, huzurlu, ASMR); None: bugünkü ses
    lang:    str           = "tr"
    emotion: str           = "nötr"
    lora_path:  Optional[str] = None
    lora_scale: float         = 1.0
    reference_image_b64: Optional[str] = None  # USE_I2V=1 ile karakter tutarlılığı için karakter görseli (base64 PNG/JPEG)
    # Bölümlü prompttan (SAHNE AKIŞI / GÖRSEL STİL / KAMERA / SES / KAÇINILACAKLAR) doldurulur,
    # istemci doğrudan da verebilir.
    scenes:        Optional[list] = None   # [[başlangıç_sn, bitiş_sn, "görsel metin"], ...]
    shared_visual: Optional[str]  = None   # her sahneye eklenen ortak stil/kamera metni
    avoid:         Optional[str]  = None   # kaçınılacaklar (CFG > 1 iken negatif prompta eklenir)
    sfx_events:    Optional[list] = None   # [{"sfx","mod":"ortam"|"an","hafif","pencere"}]
    # Çok sahneli videoda her sahnenin KENDİ konuşması: [[sahne_başlangıç_sn, "metin"], ...] (scenes'teki
    # başlangıçla eşleşir). Verilirse her replik kendi sahne penceresine sığdırılır (bkz. sahne_ses.py).
    scene_speech:  Optional[list] = None
    # Fon müziği: "yok" (varsayılan) | "oto" (prompttan türetilir) | komik_neseli | sinematik_epik |
    # gerilim_gizem | sakin_ambiyans. Yalnız CC0 kütüphaneden (/workspace/muzik); konuşurken kısılır.
    muzik_turu:    Optional[str]  = None
    lipsync:       Optional[bool] = None   # None: otomatik; False: ekran dışı anlatım (dudak senkronu yok)
    # FAZ I Madde 2 (viral shorts üst başlık + dinamik altyazı). Yalnız 1080p/4K'da uygulanır (hd60.py
    # son NVENC kodlamasında, GPU hızında, 60/1 fps korunarak); 720p'de hd60 çalışmaz, parametre yok sayılır
    # ve uyarı yazılır. Bindirme asla ayrı bir kodlama geçişi AÇMAZ — mevcut tek NVENC geçişine eklenir.
    baslik:        Optional[str]  = None   # üstte görünen sahne başlığı/kanca (örn. "SABAH 08:00")
    baslik_sure:   float          = 3.0    # başlık kaç saniye ekranda kalsın (0.5-15)
    altyazi:       bool           = False  # speech metninden otomatik zamanlanmış kalın altyazı
    # FAZ I Madde 4: çoklu zamanlanmış sahne başlığı (ör. "SABAH 08:00" -> "ÖĞLE 12:00"), her biri
    # kendi anında/süresince gösterilir. [[başlangıç_sn, "metin", süre_sn], ...]. Verilirse
    # baslik/baslik_sure YOK SAYILIR (ikisi birden basılmasın diye). scenes varsa ve istemci
    # kendi baslik_listesi'ni vermediyse, sahne başına [BASLIK: ...] etiketinden (#297'nin
    # scene_titles alanı, henüz mevcutsa) otomatik türetilir.
    baslik_listesi: Optional[list] = None
    # Sinema kalite modu (Mert kararı, isteğe bağlı): turbo LoRA kapalı, 20 adım, CFG 5, First Block
    # Cache, 480p üretim + büyütme. İnsan/hareket sahnelerinde el/kol bozulmasını azaltır, çok daha yavaş.
    # Eski istemciler için korunur; mod="sinema" ile aynı.
    sinema:        bool           = False
    dikey:         Optional[bool] = None   # 9:16; None: prompttan ("dikey video", "9:16", "shorts"...)
    # Kare zincirleme (zincir.py): her klip öncekinin son karesinden başlar, klip bazlı QC + re-roll.
    # Yalnız I2V sunucuda (USE_I2V=1). None: I2V sunucuda çok klipli üretimde açık; False: kapalı.
    zincir:        Optional[bool] = None
    # Sunucu iç durumu (istemci gönderemez): konuşma metni de efekt de yokken otomatik ortam sesi eklendi mi
    _oto_ortam:    bool           = PrivateAttr(default=False)
    # İstemcinin gerçekten gönderdiği alanlar: doğrulamada req.x = ... atamaları model_fields_set'e
    # eklendiği için (ayrıştırıcının sfx_events'i vb.) doğrulama başında dondurulur.
    _istemci_alanlari: frozenset  = PrivateAttr(default=frozenset())
    # Ses etiketi türetilemediğinde uyarı: istek başına, modül seviyesi global DEĞİL. Eşzamanlı istekler
    # aynı event loop'ta çalışır; global olsaydı A kuyrukta kilit beklerken B'nin validate() çağrısı A'nın
    # henüz okunmamış uyarısını ezebilirdi (H4, #278 ikinci incelemesi — doğrulandı, kanıtlı).
    _etiket_uyarisi: Optional[str] = PrivateAttr(default=None)
    _gecis_sn: Optional[list] = PrivateAttr(default=None)   # sahne kesim anları (geçiş SFX'i)
    _tts_uyarisi: Optional[str] = PrivateAttr(default=None)
    _sahne_konusma_otomatik: bool = PrivateAttr(default=False)   # speech sahnelere otomatik bölündü   # sahne senkronu: hızlandırma/kesme bildirimi


def _validate_generate_request(req: GenerateRequest):
    """Ortak girdi dogrulamasi; hata varsa HTTPException firlatir."""
    req._istemci_alanlari = frozenset(req.model_fields_set)
    # Yalnız frames verilip duration verilmediyse eski kare modu korunur (duration=0 -> tek klip, frames kare)
    if "frames" in req.model_fields_set and "duration" not in req.model_fields_set:
        req.duration = 0.0
    prompt_stripped = req.prompt.strip()
    if not prompt_stripped:
        raise HTTPException(400, "prompt bos olamaz")
    if req.resolution not in config._VALID_RESOLUTIONS:
        raise HTTPException(400, f"Gecersiz cozunurluk '{req.resolution}'. Gecerli: {sorted(config._VALID_RESOLUTIONS)}")
    if req.duration < 0 or req.duration > 30:
        raise HTTPException(400, "duration 0-30 saniye arasinda olmali")
    if req.frames < 1 or req.frames > config.MAX_FRAMES:
        raise HTTPException(400, f"frames 1-{config.MAX_FRAMES} arasinda olmali")
    if req.steps < 1 or req.steps > 100:
        raise HTTPException(400, "steps 1-100 arasinda olmali")
    if req.mod is not None and req.mod not in URETIM_MODLARI:
        raise HTTPException(400, f"mod şunlardan biri olmali: {', '.join(URETIM_MODLARI)}")
    if req.mod == "turbo" and req.sinema:
        raise HTTPException(400, "mod='turbo' ile sinema=true birlikte verilemez")
    if req.guidance < 0 or req.guidance > 30:
        raise HTTPException(400, "guidance 0-30 arasinda olmali")
    if not muzik_kutuphanesi.gecerli_deger(req.muzik_turu):
        raise HTTPException(400, f"muzik_turu şunlardan biri olmali: {', '.join(muzik_kutuphanesi.DEGERLER)}")
    if req.topic and len(req.topic.strip()) > 400:
        raise HTTPException(400, "topic en fazla 400 karakter olabilir")
    # Konuşmalı işte geçersiz motor/dil tts.py argparse'ında düşüp GPU sırası beklendikten SONRA 500 veriyordu
    if req.motor not in _TTS_MOTORLARI:
        raise HTTPException(400, f"motor şunlardan biri olmali: {', '.join(_TTS_MOTORLARI)}")
    _ses_profili_dogrula(req)
    if not _DIL_KODU.match(req.lang or ""):
        raise HTTPException(400, "lang gecersiz (ornek: tr, en, pt-BR)")
    # topic verilmişse (ve speech yoksa) konuşma metnine çevir (#74; modüler sunucuya taşındı)
    if req.topic and req.topic.strip() and not req.speech:
        req.speech = _genislet_konu(req.topic.strip())
    # Tek-prompt modu: prompt'tan konuşma, görsel, sahne akışı, ses cinsiyeti ve efektleri ayrıştır
    if not req.topic and _PROMPT_PARSER_OK:
        try:
            parsed = _parse_prompt(prompt_stripped)
            verilen = req.model_fields_set
            speech_verildi = bool(req.speech)
            if parsed.speech_text and not speech_verildi:
                req.speech = parsed.speech_text
            if ((parsed.speech_text and not speech_verildi) or parsed.sections) and parsed.visual_prompt and len(parsed.visual_prompt) >= 3:
                # Görsel prompt: konuşma, SES ve KAÇINILACAKLAR bölümleri çıkarılmış hali
                req.prompt = parsed.visual_prompt
                prompt_stripped = parsed.visual_prompt
            if parsed.scenes and "scenes" not in verilen:
                req.scenes = [list(sc) for sc in parsed.scenes]
                req.shared_visual = req.shared_visual or parsed.shared_visual
                if getattr(parsed, "scene_speech", None) and "scene_speech" not in verilen and not speech_verildi:
                    req.scene_speech = [[b, m] for b, m in parsed.scene_speech]
                # FAZ I Madde 4: sahne başına [BASLIK: ...] etiketi (#297'nin scene_titles alanı).
                # Yalnız BİRDEN FAZLA sahnede başlık varsa çoklu zamanlanmış listeyi kur — tek
                # başlık autofill'i aşağıdaki #297 mantığına bırakılır (çakışma olmasın).
                _scene_titles = getattr(parsed, "scene_titles", None)
                if (_scene_titles and "baslik_listesi" not in verilen and req.baslik_listesi is None
                        and sum(1 for b in _scene_titles if b) > 1):
                    req.baslik_listesi = [[sc[0], bl[:80], req.baslik_sure]
                                           for sc, bl in zip(parsed.scenes, _scene_titles) if bl]
            # Faz I Madde 3: prompt içi "[BASLIK: ...]" etiketi. Yalnızca TEK sahnede başlık varsa
            # (çoklu durum yukarıda baslik_listesi'ne gider) kullanıcı kendi `baslik` alanını
            # vermediyse ilk/tek etiket otomatik doldurulur.
            if (getattr(parsed, "scene_titles", None) and "baslik" not in verilen
                    and req.baslik is None and req.baslik_listesi is None):
                ilk_baslik = next((b for b in parsed.scene_titles if b), None)
                if ilk_baslik:
                    req.baslik = ilk_baslik[:80]
            if parsed.avoid_text and "avoid" not in verilen:
                req.avoid = parsed.avoid_text
            if parsed.sfx_events and "sfx_events" not in verilen:
                req.sfx_events = parsed.sfx_events
            if req.speech and "voice" not in verilen and parsed.voice_gender:
                req.voice = parsed.voice_gender
            if parsed.speech_text and not speech_verildi and "lipsync" not in verilen:
                req.lipsync = parsed.on_camera_speaker
            print(f"[server] tek-prompt: speech='{(req.speech or '')[:60]}'  voice={req.voice}  "
                  f"lipsync={req.lipsync}  sahne={len(req.scenes or [])}  "
                  f"sfx={[(e['sfx'], e['mod']) for e in (req.sfx_events or [])]}")
        except Exception as _pp:
            print(f"[server] prompt ayristirma hatasi, orijinal kullaniliyor: {_pp}")
    _sahne_ve_sfx_dogrula(req)
    _oto_ortam_sesi(req)
    if req.speech and len(req.speech.strip()) > 400:
        raise HTTPException(400, "speech en fazla 400 karakter olabilir")
    # FAZ I Madde 2: başlık/altyazı doğrulaması (yalnız 1080p/4K'da uygulanır, 720p'de hd60 hiç
    # çalışmadığından orada parametre sessizce yok sayılır ve job uyarısına yazılır)
    if req.baslik is not None and len(req.baslik.strip()) > 80:
        raise HTTPException(400, "baslik en fazla 80 karakter olabilir")
    if req.baslik_sure < 0.5 or req.baslik_sure > 15:
        raise HTTPException(400, "baslik_sure 0.5-15 saniye arasinda olmali")
    if req.altyazi and not (req.speech and req.speech.strip()):
        raise HTTPException(400, "altyazi=true icin speech (veya topic'ten turetilen metin) gerekli")
    # FAZ I Madde 4: çoklu zamanlanmış başlık doğrulaması (verilince baslik/baslik_sure yok sayılır)
    if req.baslik_listesi is not None:
        if not isinstance(req.baslik_listesi, list) or len(req.baslik_listesi) > 20:
            raise HTTPException(400, "baslik_listesi en fazla 20 öğeli bir liste olmali")
        temiz = []
        try:
            for og in req.baslik_listesi:
                bas, metin, sure = float(og[0]), str(og[1]).strip(), float(og[2])
                if bas < 0 or bas > 60 or not metin or len(metin) > 80 or not (0.5 <= sure <= 15):
                    raise ValueError
                temiz.append([bas, metin[:80], sure])
        except (TypeError, IndexError, ValueError):
            raise HTTPException(400, "baslik_listesi öğeleri [başlangıç_sn(0-60), metin(1-80 karakter), "
                                     "süre_sn(0.5-15)] olmali")
        req.baslik_listesi = temiz
    if req.lora_path is not None:
        lp = req.lora_path.strip()
        if not lp:
            raise HTTPException(400, "lora_path bos olamaz; LoRA istemiyorsanız alanı göndermeyiniz")
        basename = os.path.basename(lp)
        if basename != lp:
            raise HTTPException(400, "lora_path yalnızca dosya adı olmalı (dizin yolu kabul edilmez)")
        if not basename.endswith(".safetensors"):
            raise HTTPException(400, "lora_path yalnızca .safetensors uzantılı olmalı")
        full_path = os.path.realpath(os.path.join(config.LORA_DIR, basename))
        if not full_path.startswith(os.path.realpath(config.LORA_DIR) + os.sep):
            raise HTTPException(400, "Geçersiz lora_path")
        if not os.path.isfile(full_path):
            raise HTTPException(400, "Belirtilen LoRA dosyası bulunamadı")
        req.lora_path = full_path
        if req.lora_scale < 0.0 or req.lora_scale > 2.0:
            raise HTTPException(400, "lora_scale 0.0-2.0 arasında olmalı")
    if req.reference_image_b64 is not None and not state.PIPE_IS_I2V:
        raise HTTPException(400, "reference_image_b64 yalnızca USE_I2V=1 ile başlatılmış sunucuda geçerli")
    if getattr(req, "zincir", None) and not state.PIPE_IS_I2V:
        raise HTTPException(400, "zincir (kare zincirleme) yalnızca USE_I2V=1 ile başlatılmış sunucuda geçerli: "
                                 "her klip bir önceki klibin son karesinden başlar, bu da görüntüden video ister")
    if state.PIPE_IS_I2V:
        _validate_reference_image(req.reference_image_b64)
    # Mod normalizasyonu: aşağı akış (turbo_kapali, 480p üretim) req.sinema'ya bakar.
    req.mod = req.mod or ("sinema" if req.sinema else "turbo")
    req.sinema = req.mod == "sinema"
    verilen = req.model_fields_set
    # Damitma (LightX2V) LoRA'si yoksa turbo adim / CFG 1.0 eksik ornekleme -> bulanik cikti.
    # Yalnizca istemci adim/CFG belirtmediyse tam kalite varsayilanina gec (/shorts ile ayni).
    if not state.USING_LORA:
        if "steps" not in verilen:
            req.steps = config.LORASIZ_ADIM
        if "guidance" not in verilen:
            req.guidance = 5.0
    if req.sinema:
        if "steps" not in verilen:
            req.steps = SINEMA_ADIM_5B if config.SUNUCU_5B else SINEMA_ADIM
        if "guidance" not in verilen:
            req.guidance = SINEMA_CFG
        if "resolution" not in verilen:
            req.resolution = "4k"


def _sahne_ve_sfx_dogrula(req: "GenerateRequest"):
    if req.scenes is not None:
        temiz = []
        try:
            for sc in req.scenes:
                bas, son, metin = float(sc[0]), float(sc[1]), str(sc[2]).strip()
                if not (0 <= bas < son <= 60) or not metin:
                    raise ValueError
                temiz.append([bas, son, metin[:600]])
        except (TypeError, ValueError, IndexError):
            raise HTTPException(400, "scenes [[başlangıç_sn, bitiş_sn, metin], ...] biçiminde olmalı (0-60 sn)") from None
        if len(temiz) > 12:
            raise HTTPException(400, "scenes en fazla 12 sahne olabilir")
        req.scenes = sorted(temiz) or None
    if req.scene_speech is not None:
        try:
            ss = [[float(b), str(m).strip()] for b, m in req.scene_speech]
            if not ss or len(ss) > 12 or any(not m or len(m) > 400 for _, m in ss):
                raise ValueError
        except (TypeError, ValueError):
            raise HTTPException(400, "scene_speech [[sahne_başlangıç_sn, \"metin\"], ...] biçiminde olmalı "
                                     "(en fazla 12, metin 1-400 karakter)") from None
        req.scene_speech = ss
    if req.sfx_events is not None:
        temiz = []
        for e in req.sfx_events[:12]:
            if not isinstance(e, dict) or not isinstance(e.get("sfx"), str) or not e["sfx"].strip():
                raise HTTPException(400, 'sfx_events öğeleri {"sfx": "...", "mod": "ortam"|"an"} olmalı')
            pencere = e.get("pencere")
            try:
                pencere = [float(pencere[0]), float(pencere[1])] if pencere else None
            except (TypeError, ValueError, IndexError):
                pencere = None
            etiket = [str(t)[:40] for t in (e.get("etiket") or [])[:8] if isinstance(t, str) and t.strip()]
            temiz.append({"sfx": e["sfx"].strip()[:80], "mod": "an" if e.get("mod") == "an" else "ortam",
                          "hafif": bool(e.get("hafif")), "pencere": pencere, "kesim": bool(e.get("kesim")),
                          "mekan": e.get("mekan") if e.get("mekan") in ("ic", "dis") else None,
                          "yasak": [str(w)[:40] for w in (e.get("yasak") or [])[:12]
                                    if isinstance(w, str) and w.strip()],
                          **({"etiket": etiket} if etiket else {}),
                          **({"oto": True} if e.get("oto") else {})})
        req.sfx_events = temiz or None


OTO_ORTAM_UYARISI = ("konuşma metni yok (speech/topic ya da prompt içinde tırnaklı konuşma verilmedi): "
                     "TTS atlandı, videoya yalnız otomatik ortam sesi eklendi")


def _etiket_uyar(metin, req=None):
    """Ses etiketi türetilemedi: sessizce yutulmaz. CLAP gerekli listesi bu etiketlerden kurulduğu için
    boş dönmek kapıyı her şeyi onaylar hâle getirir (Faz F'de ayak sesi tam böyle kayboldu).

    req verilirse (normal yol) uyarı İSTEK ÜZERİNDE tutulur, modül global'inde değil: global olsaydı
    eşzamanlı istekler arasında bir isteğin uyarısını başka isteğinki ezebilirdi."""
    print(f"[server] \u26a0 UYARI: {metin}")
    print(f"SFX_UYARI={metin}")
    if req is not None:
        req._etiket_uyarisi = metin


def _ses_etiketleri(metin, req=None):
    """Görsel tariften türetilen kanonik ses etiketleri (footsteps, ocean_waves ...).

    Ayrıştırıcı import edilemez ya da patlarsa boş liste döner AMA sessiz kalmaz: bu, CLAP gerekli
    listesini boşaltıp denetimi etkisiz bırakan hata sınıfının ta kendisidir (KK, #278 incelemesi).
    """
    try:
        from mert_engine.prompt.parser import ses_etiketleri
        return ses_etiketleri(metin)
    except Exception as exc:
        _etiket_uyar(f"ses etiketleri türetilemedi ({type(exc).__name__}: {str(exc)[:160]}); "
                     f"CLAP gerekli listesi boş kalacak, ses denetimi bu sahnede etkisiz", req)
        return []


def _mekan(metin, req=None):
    """Ortam yatağı için mekân izi ('ic'/'dis'/None): kapalı mekânda dış ortam sesi (kuş, rüzgâr) yasaklanır.

    Ayrıştırıcı patlarsa None döner AMA sessiz kalmaz: mekân izi kaybolunca iç mekân sahnesinde yasak ses
    listesi boşalır ve sahne dışarı sesi alabilir (sessizce yutulan hata sınıfı, bkz. _ses_etiketleri)."""
    try:
        from mert_engine.prompt.parser import mekan_bul
        return mekan_bul(metin)
    except Exception as exc:
        _etiket_uyar(f"mekân izi belirlenemedi ({type(exc).__name__}: {str(exc)[:120]}); iç mekân sahnesinde "
                     f"dış ortam sesi engellenemeyebilir", req)
        return None


_TIRNAKLI = re.compile(r'"[^"]*"|“[^”]*”|«[^»]*»|„[^“”]*[“”]')


def _ortam_tarifi(prompt, speech=None) -> str:
    """Ortam yatağı tarifi: görsel prompt, konuşma metni ÇIKARILMIŞ (FAZ D Madde 1). TTS metni ses modeline
    girerse (MMAudio/AudioLDM2) onu seslendirmeye çalışıp anlamsız konuşma üretir."""
    metin = _TIRNAKLI.sub(" ", prompt or "")
    konusma = " ".join((speech or "").split())
    if len(konusma) >= 4:
        metin = re.sub(re.escape(konusma), " ", " ".join(metin.split()), flags=re.IGNORECASE)
    return " ".join(metin.split()).strip(" ,.;:-")[:80]


def _oto_ortam_sesi(req) -> bool:
    """Videonun tamamına prompttan otomatik ortam yatağı ekle: hiçbir an sessiz kalmasın (FAZ C, 12 Ara).

    - Ne konuşma ne efekt varsa: yalnız ortam sesi + açık uyarı (req._oto_ortam).
    - Konuşma varsa da eklenir: TTS bittikten sonra (ör. 3.7 sn konuşma, 10 sn video) kalan kısım sessiz
      kalıyordu. Yatak tüm süreye döşenir; sfx_miks konuşma sırasında DUCK_DB (-18 dB) kısar, konuşma bitince
      eski seviyesine döner, son 0.5 sn'de söner.
    - Ayrıştırıcının bulduğu efektlerde ortam ("ortam" modlu) olay yoksa (yalnız tek seferlik "an") yatak eklenir.
    sfx_events'i açıkça gönderen istemciye dokunulmaz ([] = bilinçli sessiz). OTO_ORTAM_SESI=0 kapatır.
    Ortam sesi mevcut SFX yoluyla (MMAudio, yoksa AudioLDM2) görsel prompttan üretilir.
    """
    if os.environ.get("OTO_ORTAM_SESI", "1").strip().lower() in ("0", "false", "hayir", "hayır", "off"):
        return False
    if "sfx_events" in (req._istemci_alanlari or req.model_fields_set):
        return False
    olaylar = list(req.sfx_events or [])
    sahne = _sahne_ortamlari(req.scenes, req.speech, req)
    if sahne:
        # Ayrıştırıcı tek sahneden ortam sesi bulduysa (2. sahnede "dalgalar") eskiden sahne modu hiç
        # açılmıyor, tüm videoya o tek yatak gidiyordu: park sahnesi de dalga sesi alıyordu. Kaynağı
        # YALNIZ bir sahne tarifi olan penceresiz ortam olayı o sahnenin yatağında zaten karşılanır,
        # düşer. Sahne tarifleri dışında da istenen ses (ör. "SES: arka planda kısık rüzgâr") tüm
        # süreye serilmeye devam eder; "an" olayları hiç elenmez.
        sahne_etiketleri = {e for o in sahne for e in (o.get("etiket") or [])}
        # Sahne metni promptta birebir geçmeyebilir (çift boşluk, _ayracli_gorsel/_olumlu_cumleler tırnaklı
        # konuşmayı ayıklar). Boşluklar önce normalize edilir; yine de eşleşmezse "sahne dışı" metin
        # güvenilmez demektir ve varsayım TERSİNE çevrilir: sahne yatakları kurulur, genel yatak düşer.
        # Aksi hâlde tırnaklı konuşma içeren (TTS'li) her sahnede eski hata geri gelirdi (Y2, #278).
        disi = " ".join((req.prompt or "").split())
        for s in req.scenes or []:
            metin_s = " ".join(str(s[2]).split()) if len(s) > 2 and s[2] else ""
            if not metin_s:
                continue
            if metin_s in disi:
                disi = disi.replace(metin_s, " ")
            else:
                disi = ""
                break
        disinda = set(_ses_etiketleri(disi, req))
        atilan = [o for o in olaylar
                  if o.get("mod", "ortam") == "ortam" and not o.get("pencere")
                  and o["sfx"] in sahne_etiketleri and o["sfx"] not in disinda]
        kalan = [o for o in olaylar if o not in atilan]
        if any(o.get("mod", "ortam") == "ortam" and not o.get("pencere") for o in kalan):
            sahne = []          # tüm süreye açıkça istenen yatak var: sahne yatakları eklenmez
        else:
            olaylar = kalan
            if atilan:
                print(f"[server] sahne bazlı ortam: genel yatak(lar) sahne tarifine katıldı "
                      f"({', '.join(o['sfx'] for o in atilan)})")
    if not sahne and (any(o.get("mod", "ortam") == "ortam" for o in olaylar) or len(olaylar) >= 12):
        return False
    metin = _ortam_tarifi(req.prompt, req.speech)
    if not metin and not sahne:
        return False
    req.sfx_events = olaylar + (sahne or [{"sfx": metin, "mod": "ortam", "hafif": False, "pencere": None,
                                            "kesim": False, "mekan": _mekan(metin, req), "yasak": [], "oto": True,
                                            "etiket": _ses_etiketleri(req.prompt, req)}])
    if sahne:
        metin = " | ".join(o["sfx"] for o in sahne)
    konusma = bool((req.speech or "").strip())
    if not konusma and not olaylar:
        req._oto_ortam = True
        print(f"[server] UYARI: {OTO_ORTAM_UYARISI} (ortam: '{metin[:60]}')")
    else:
        print(f"[server] tam süre ortam yatağı eklendi ({'konuşma altında kısılır' if konusma else 'efektlerin altında'}): "
              f"'{metin[:60]}'")
    return True


def _sahne_ortamlari(scenes, speech, req=None):
    """Çok sahneli videoda sahne başına ortam olayı (Faz E PR-A): tek yatak tüm videoya tek tarifle
    üretilince 1. sahnenin sesi (ayak sesi) 2. sahneye sızıyordu. "sahne" = sahne indisi; pencere sahne
    saniyeleri (klip eşlemesi _sfx_pencerelerini_klibe_esle'de). Tek sahne ya da tarifsiz sahne: [] (tek yatak)."""
    if not scenes or len(scenes) < 2:
        return []
    sonuc = []
    for j, (bas, son, metin) in enumerate(scenes):
        t = _ortam_tarifi(metin, speech)
        if not t:
            return []
        sonuc.append({"sfx": t, "mod": "ortam", "hafif": False, "pencere": [float(bas), float(son)],
                      "kesim": False, "mekan": _mekan(t, req), "yasak": [], "sahne": j, "oto": True,
                      "etiket": _ses_etiketleri(metin, req)})
    return sonuc


def _sahne_ortamlarini_klibe_esle(sfx_events, klipler, secs_per_clip):
    """Sahne ortamlarını videonun gerçek içeriğine hizalar: aynı sahne kümesini gösteren ardışık klipler bir
    ses bölümü olur (bölüm sınırı = klip sınırı, görüntünün değiştiği an). Klip birden çok sahne gösteriyorsa
    tarifleri birleşir. Tek bölüm kalırsa (ör. tek klip) tam süreli tek yatağa döner."""
    sahne = {e["sahne"]: e for e in sfx_events if e.get("mod") == "ortam" and e.get("sahne") is not None}
    if len(sahne) < 2:
        return sfx_events
    diger = [e for e in sfx_events if not (e.get("mod") == "ortam" and e.get("sahne") is not None)]
    bolumler = []
    for i, idx in enumerate(klipler):
        anahtar = tuple(j for j in idx if j in sahne)
        if not anahtar:
            continue
        if bolumler and bolumler[-1][0] == anahtar and bolumler[-1][2] == i - 1:
            bolumler[-1][2] = i
        else:
            bolumler.append([anahtar, i, i])
    yeni = []
    for anahtar, a, b in bolumler:
        tarifler = list(dict.fromkeys(sahne[j]["sfx"] for j in anahtar))
        yeni.append({**sahne[anahtar[0]], "sfx": ", ".join(tarifler)[:160],
                     "etiket": list(dict.fromkeys(e for j in anahtar for e in sahne[j].get("etiket") or [])),
                     "mekan": "ic" if any(sahne[j].get("mekan") == "ic" for j in anahtar) else sahne[anahtar[0]].get("mekan"),
                     "pencere": [a * secs_per_clip, (b + 1) * secs_per_clip], "sahne": len(yeni)})
    if len(yeni) < 2:
        tarifler = list(dict.fromkeys(e["sfx"] for e in sahne.values()))
        tek = {**sahne[min(sahne)], "sfx": ", ".join(tarifler)[:160], "pencere": None,
               "etiket": list(dict.fromkeys(e for o in sahne.values() for e in o.get("etiket") or []))}
        tek.pop("sahne", None)
        return diger + [tek]
    return diger + yeni


def _klip_sahneleri(sahneler, n_clips, secs_per_clip):
    """Her klip penceresine düşen sahnelerin indisleri.

    Sahne zaman çizelgesi videonun gerçek uzunluğuna ölçeklenir (TTS süreyi uzatmış olabilir).
    Pencerenin en az %25'ini kaplayan sahneler sırayla alınır; hiçbiri yoksa en çok örtüşen.
    """
    toplam = max(son for _, son, _ in sahneler)
    olcek = (n_clips * secs_per_clip) / toplam if toplam > 0 else 1.0
    sonuc = []
    for i in range(n_clips):
        a, b = i * secs_per_clip, (i + 1) * secs_per_clip
        ortusen = [min(b, son * olcek) - max(a, bas * olcek) for bas, son, _ in sahneler]
        secilen = [j for j, o in enumerate(ortusen) if o >= 0.25 * (b - a)]
        sonuc.append(secilen or [max(range(len(ortusen)), key=ortusen.__getitem__)])
    return sonuc


def _klip_metinleri(sahneler, ortak, n_clips, secs_per_clip):
    """Her klibin metni: kendisine düşen sahneler (+ ortak stil/kamera)."""
    return [" ".join([sahneler[j][2] for j in idx] + ([ortak] if ortak else []))
            for idx in _klip_sahneleri(sahneler, n_clips, secs_per_clip)]


def _sfx_pencerelerini_klibe_esle(sfx_events, sahneler, n_clips, secs_per_clip):
    """"An" olaylarının sahne penceresini, o sahnenin GERÇEKTEN üretildiği klip aralığına çevirir.

    Wan bir klipte anlatılan olayı (ör. şimşek) çoğunlukla klibin başından itibaren gösterir;
    sahne saniyesi (7-10) ile klip sınırı (5-10) farklıdır. Şimşek videosunda gök gürültüsü 8.6 sn'ye
    düşüyordu, şimşek ise 5.0 sn'den itibaren ekrandaydı.
    """
    if not sfx_events or not sahneler:
        return sfx_events
    klipler = _klip_sahneleri(sahneler, n_clips, secs_per_clip)
    sfx_events = _sahne_ortamlarini_klibe_esle(sfx_events, klipler, secs_per_clip)
    sonuc = []
    for e in sfx_events:
        e = dict(e)
        p = e.get("pencere")
        if e.get("mod") == "an" and p:
            j = next((k for k, (b, s, _) in enumerate(sahneler) if abs(b - p[0]) < 1e-6 and abs(s - p[1]) < 1e-6), None)
            icinde = [i for i, idx in enumerate(klipler) if j in idx] if j is not None else []
            if icinde:
                e["pencere"] = [icinde[0] * secs_per_clip, (icinde[-1] + 1) * secs_per_clip]
                e["kesim"] = icinde[0] > 0   # pencere başı bir klip geçişi: parlaklık sıçraması şimşek değildir
        sonuc.append(e)
    return sonuc


def _baslik_listesini_klibe_esle(baslik_listesi, sahneler, n_clips, secs_per_clip):
    """FAZ I Madde 4: çoklu başlığın sahne başlangıç saniyesini, o sahnenin GERÇEKTEN üretildiği
    klip sınırına çevirir (bkz. _sfx_pencerelerini_klibe_esle — aynı sahne/klip saniye uyuşmazlığı
    başlıkta da var). Yalnız req.scenes'ten türetilen (tam saniye eşleşen) öğeler kayar; istemcinin
    kendi verdiği, sahne saniyesiyle eşleşmeyen bir başlangıç saniyesi olduğu gibi bırakılır."""
    if not baslik_listesi or not sahneler:
        return baslik_listesi
    klipler = _klip_sahneleri(sahneler, n_clips, secs_per_clip)
    sonuc = []
    for bas_sn, metin, sure_sn in baslik_listesi:
        j = next((k for k, (b, _, _) in enumerate(sahneler) if abs(b - bas_sn) < 1e-6), None)
        icinde = [i for i, idx in enumerate(klipler) if j in idx] if j is not None else []
        yeni_bas = icinde[0] * secs_per_clip if icinde else bas_sn
        sonuc.append([yeni_bas, metin, sure_sn])
    return sonuc


def _kimlik_kilidi_uygula(metin_veya_liste, req):
    """Faz J Madde 2: karakter LoRA seçiliyse tetikleyici kelime + sabit fiziksel kimlik tarifi
    HER sahnenin İngilizce promptunun EN BAŞINA kilitlenir — aksi halde model her sahnede
    "benzer ama farklı" bir yüze kayıyor (bkz. karakter_kutuphanesi.kimlik_onek)."""
    onek = karakter_kutuphanesi.kimlik_onek(getattr(req, "lora_path", None))
    if not onek:
        return metin_veya_liste
    if isinstance(metin_veya_liste, list):
        return [karakter_kutuphanesi.onek_uygula(m, onek) for m in metin_veya_liste]
    return karakter_kutuphanesi.onek_uygula(metin_veya_liste, onek)


def _klip_promptlari(req, final_prompt, n_clips, secs_per_clip, dikey, etiket):
    """Sahne akışı varsa klip başına (geliştirilmiş) prompt listesi, yoksa final_prompt.

    Eskiden tüm kliplere aynı prompt gidiyordu: "0-3 sn bulut, 3-7 sn bulutun içi, 7-10 sn şimşek"
    gibi bir akış hiç uygulanmıyordu.
    """
    if not req.scenes:
        return _kimlik_kilidi_uygula(final_prompt, req)
    req.sfx_events = _sfx_pencerelerini_klibe_esle(req.sfx_events, req.scenes, n_clips, secs_per_clip)
    req.baslik_listesi = _baslik_listesini_klibe_esle(req.baslik_listesi, req.scenes, n_clips, secs_per_clip)
    req._gecis_sn = _gecis_hesapla(req.scenes, n_clips, secs_per_clip)
    metinler = _klip_metinleri(req.scenes, (req.shared_visual or "").strip(), n_clips, secs_per_clip)
    if not (req.enhance and _GELISTIR_OK):
        return _kimlik_kilidi_uygula(metinler, req)
    sonuc = []
    for i, m in enumerate(metinler):
        try:
            g = _gelistir(m, dikey=dikey, llm=False)
            sonuc.append(g["prompt"])
            print(f"[{etiket}] klip {i + 1}/{n_clips} prompt: {g['prompt'][:100]}")
        except Exception as _ge:
            print(f"[{etiket}] klip {i + 1} prompt gelistirme basarisiz, ham metin: {_ge}")
            sonuc.append(m)
    return _kimlik_kilidi_uygula(sonuc, req)


def _dikey_istek(req) -> bool:
    """Açık 'dikey' alanı öncelikli; yoksa prompt/konu açıkça dikey format istiyor mu."""
    if req.dikey is not None:
        return bool(req.dikey)
    return config.dikey_mi(f"{req.prompt or ''} {req.topic or ''}")


def _kadraj_negatif(req, negative, sonuc):
    """İnsan sahnesinde kadraj negatifini (kesik baş) ekler; kullanıcının kendi negatifine dokunmaz.
    Yalnız CFG > 1'de etkili; hızlı modda prompttaki pozitif kadraj ipucu iş görür."""
    ek = (sonuc or {}).get("negatif_ek", "")
    if not ek or req.negative or ek in negative:
        return negative
    return f"{negative}, {ek}"


def _kacin_negatif(req, negative):
    """KAÇINILACAKLAR'ı negatif prompta ekler (yalnızca CFG > 1'de etkili; LoRA/CFG 1'de yok sayılır)."""
    if not (req.avoid and req.guidance > 1.0 and _GELISTIR_OK) or req.negative:
        return negative
    try:
        metin = re.sub(r"(?<!\w)(?:olmasın|olmamalı|yok|yoktur|kullanılmasın)(?!\w)", "", req.avoid)
        ceviri, _ = _cevir(metin.strip())
        return f"{negative}, {ceviri.strip(' .')}" if ceviri.strip() else negative
    except Exception as _ce:
        print(f"[server] kacinilacaklar cevrilemedi: {_ce}")
        return negative


def _ses_tarifleri_ingilizce(olaylar):
    """Türkçe ses tarifini İngilizceye çevirir: MMAudio/AudioLDM2/CLAP metin kodlayıcıları İngilizce
    (Faz C testinde "Şehir merkezinde yürüyen bir adam..." tarifi CLAP'ta 0.0998 aldı). Kanonik anahtarlar
    (forest_ambience) ve zaten İngilizce tarifler dokunulmaz; çeviri yapılamazsa tarif aynen kalır."""
    try:
        from prompt_gelistir import ingilizce_mi
    except Exception:
        return olaylar
    sonuc = []
    for o in olaylar or []:
        metin = o.get("sfx") or ""
        if metin and not ingilizce_mi(metin.replace("_", " ")):
            try:
                ceviri = _ortam_tarifi(_cevir(metin)[0])
                if ceviri:
                    print(f"[sfx] ses tarifi çevrildi: '{metin[:50]}' -> '{ceviri[:50]}'")
                    o = {**o, "sfx": ceviri}
            except Exception as exc:  # çeviri sesi düşürmez
                print(f"[sfx] ses tarifi çevrilemedi ({exc}); Türkçe kullanılıyor")
        sonuc.append(o)
    return sonuc


def _sfx_kaynagi_sakla(path, req=None):
    """Büyütme öncesi videoyu MMAudio koşullandırması için canlı tut.

    workers._hd60_worker (workers.py:893) büyütme biter bitmez girdiyi siliyor; SFX ise büyütmeden
    SONRA çalışıyordu, dolayısıyla model 720p -> 4K -> 720p turundan geçmiş görüntü görüyordu.
    Sabit bağlantı (hardlink) ek disk tüketmez ve özgün ad silinse de dosyayı yaşatır.
    Başarısızlık sessiz kalmaz: uyarı yazılır ve kaynak kullanılmaz (4K'ya sessizce düşme yok).
    """
    if not path or not os.path.isfile(path):
        return None
    hedef = path.replace(".mp4", "_sfxkaynak.mp4")
    try:
        if os.path.exists(hedef):
            os.remove(hedef)
        os.link(path, hedef)
        return hedef
    except OSError as exc:
        try:
            shutil.copy2(path, hedef)
            print(f"[server] ses koşullandırma kaynağı bağlanamadı ({exc}); kopyalandı: {hedef}")
            return hedef
        except OSError as exc2:
            _etiket_uyar(f"ses koşullandırma kaynağı saklanamadı ({exc2}); MMAudio büyütülmüş videoyla "
                         f"koşullandırılacak", req)
            return None


def _sfx_kaynagini_birak(kaynak):
    if not kaynak:
        return
    try:
        os.remove(kaynak)
    except OSError:
        pass


def muzik_zorunlu() -> bool:
    """İstenen fon müziği teslimde ölçülemezse iş reddedilir (varsayılan). MERT_MUZIK_ZORUNLU=0: yalnız uyarı."""
    return os.environ.get("MERT_MUZIK_ZORUNLU", "1") != "0"


def muzik_yok_mesaji(muzik_turu, sonuc, stdout, hata=None):
    nedenler = [s[len("SFX_UYARI="):] for s in (stdout or "").splitlines() if s.startswith("SFX_UYARI=")]
    ayrinti = sonuc or hata or "doğrulama satırı yok (sfx_miks eski sürüm olabilir)"
    return (f"MUZIK_YOK: fon müziği istendi ({muzik_turu}) ama teslim edilen videoda ölçülemedi: {ayrinti}"
            + (f" | {'; '.join(nedenler)}" if nedenler else "")
            + ". Video teslim edilmedi (MERT_MUZIK_ZORUNLU=0 ile yalnız uyarı olur).")


def gecis_sfx_acik():
    """Sahne geçiş SFX'i (Faz K M5) varsayılan AÇIK; MERT_GECIS_SFX=0 kapatır."""
    return os.environ.get("MERT_GECIS_SFX", "1").strip().lower() not in ("0", "false", "hayir", "hayır", "off")


def _gecis_hesapla(sahneler, n_clips, spc):
    """Sahne kesim anları (sn): ilk sahne hariç her sahnenin GERÇEKTEN başladığı klip sınırı, tekilleştirilmiş.
    Tek sahneli iş ya da kapalı bayrak: None."""
    if not gecis_sfx_acik() or not sahneler or len(sahneler) < 2:
        return None
    anlar = sorted({round(b, 3) for b in _sahne_baslangic_sn(sahneler, n_clips, spc)[1:] if b > 0.2})
    return anlar or None


def _gecis_anlari(req):
    return getattr(req, "_gecis_sn", None) if gecis_sfx_acik() else None


async def _sfx_uygula(path, olaylar, kaynak=None, muzik_turu=None, gecis_sn=None):
    """Prompttaki SES tarifine göre efektleri (ve istenmişse fon müziğini) üretip videoya karıştırır.
    (yeni yol, uyarı) döner."""
    if _GELISTIR_OK:
        olaylar = await workers._in_thread(_ses_tarifleri_ingilizce, olaylar)
    out = path.replace(".mp4", "_sfx.mp4")
    async with state._GPU_LOCK:
        # Wan14B GPU'dan boşalt (~39GB VRAM serbest kalır) → SFX modeli (MMAudio/AudioLDM2) yükleyebilsin
        # Efekt olayı yoksa (yalnız müzik / geçiş SFX'i) ses modeli yüklenmez: Wan'ı boşaltıp geri yüklemek (~100 sn) gereksiz
        pipe_yukluydu = state.PIPE is not None and bool(olaylar)
        if pipe_yukluydu:
            await workers._in_thread(workers._wan_cpu_offload_worker)
        try:
            r = await workers._in_thread(workers._sfx_worker, path, olaylar, out, kaynak, muzik_turu, gecis_sn)
        finally:
            if pipe_yukluydu:
                await workers._in_thread(workers._wan_is_sonu_worker)
    if r is not None and r.returncode == 0 and os.path.isfile(out) and os.path.getsize(out) > 0:
        # Fon müziği istendiyse TESLİM EDİLEN dosyada ölçülmüş olmalı (Keko v2: müzik yoktu, QC "pass" dedi).
        # sfx_miks çıktıyı müzik referansıyla korele eder ve MUZIK_DOGRULA=OK|YOK satırı basar.
        if muzik_turu:
            sonuc = next((s[len("MUZIK_DOGRULA="):] for s in reversed((r.stdout or "").splitlines())
                          if s.startswith("MUZIK_DOGRULA=")), None)
            if (sonuc is None or not sonuc.startswith("OK")) and muzik_zorunlu():
                _delete_file_bg(out)
                raise RuntimeError(muzik_yok_mesaji(muzik_turu, sonuc, r.stdout))
        try:
            os.remove(path)
        except FileNotFoundError:
            pass
        # sfx_miks yedek motora düştüyse (MMAudio yok/hata) iş uyarısında görünsün
        uyari = "; ".join(s[len("SFX_UYARI="):] for s in (r.stdout or "").splitlines()
                          if s.startswith("SFX_UYARI=")) or None
        return out, uyari
    _delete_file_bg(out)  # yarım kalan efektli çıktı
    if muzik_turu and muzik_zorunlu():
        hata = "efekt betiği yok" if r is None else (r.stderr or "").strip()[-200:]
        raise RuntimeError(muzik_yok_mesaji(muzik_turu, None, None, hata))
    hata = "efekt betiği yok" if r is None else (r.stderr or "").strip()[-200:]
    print(f"[sfx] efektler eklenemedi, video efektsiz teslim ediliyor: {hata}")
    return path, "Ses efektleri eklenemedi; video efektsiz teslim edildi"


_KONUSMA_NIYETI = re.compile(
    r"\b(konuşmalı|konuşan|konuşuyor|konuşsun|anlatan|anlatıyor|anlatsın|seslendirmeli|"
    r"seslendirme|dış ses|sesli anlatım|narration|voice ?over|talking|speaking)\b",
    re.IGNORECASE,
)


def _konusma_uyarisi(prompt: str, speech: Optional[str]):
    """Prompt konuşma istiyor ama okunacak metin çıkmadıysa kullanıcıya açıklama döner."""
    if speech or not _KONUSMA_NIYETI.search(prompt or ""):
        return None
    if not _PROMPT_PARSER_OK:
        return "Konuşma istendi ama tek-prompt ayrıştırıcı yüklü değil; video konuşmasız üretildi"
    return ('Konuşma istendi ama okunacak metin yok; video konuşmasız üretildi. '
            'Söylenecek cümleyi tırnak içinde yazın, örn: "Merhaba!" diyen adam')


_B64_MAX = 14 * 1024 * 1024  # ~10 MB ham görsel


def _validate_reference_image(b64: Optional[str]):
    if not b64:
        raise HTTPException(400, "I2V modu aktif; reference_image_b64 (base64 PNG/JPEG) zorunludur")
    if len(b64) > _B64_MAX:
        raise HTTPException(400, "reference_image_b64 çok büyük (max 10 MB ham görsel)")
    import base64 as _b64
    import binascii
    import io as _io
    from PIL import Image as _PILImage
    try:
        raw = _b64.b64decode(b64, validate=True)
    except (binascii.Error, ValueError):
        raise HTTPException(400, "reference_image_b64 geçerli base64 değil") from None
    try:
        with _PILImage.open(_io.BytesIO(raw)) as img:
            img.verify()
            w, h = img.size
    except Exception:
        raise HTTPException(400, "reference_image_b64 geçerli bir görsel değil (PNG/JPEG bekleniyor)") from None
    if w > 4096 or h > 4096:
        raise HTTPException(400, f"Görsel çok büyük ({w}×{h}); max 4096×4096 piksel")


@app.post("/jobs/generate")
async def jobs_generate(req: GenerateRequest):
    """
    Aninda job_id doner (<1s); uretim arka planda devam eder.
    RunPod proxy 524 timeout sorununu cozer.
    GET /status/{job_id} ile ilerleme takip edilebilir.
    """
    _validate_generate_request(req)

    if state.PIPE is None and not state._WAN_TEMBEL_BIRAKILDI:
        _pipe_unavailable_503()

    if state._pending_gpu_requests >= config._QUEUE_MAX:
        raise HTTPException(503, "Kuyruk dolu, kisa sure sonra tekrar deneyin")
    state._pending_gpu_requests += 1

    jid, job = jobs_module.new_job()
    task = asyncio.create_task(_run_generate_job(jid, job, req))
    state._background_tasks.add(task)
    task.add_done_callback(state._background_tasks.discard)

    return JSONResponse({"job_id": jid})


class ReklamRequest(BaseModel):
    """Reklam şablonu (reklam.py): Hook -> ürün yakın çekim -> kullanım -> logo/slogan."""
    model_config = ConfigDict(extra="forbid")

    urun:     str                     # ürün tarifi (TR ya da EN), ör. "mat siyah çelik termos"
    kullanim: Optional[str]  = None   # kullanım bağlamı, ör. "dağ yürüyüşünde"
    slogan:   Optional[str]  = None   # videoya çizilmez (Wan yazı çizemez), yanıtta taşınır
    marka:    Optional[str]  = None
    # USE_I2V=1: ürün fotoğrafı. Verilirse her klip bu kareden başlar (zincir kapalı: ürün kilidi).
    reference_image_b64: Optional[str] = None
    resolution: Optional[str] = None  # None: sinema varsayılanı (4k)
    dikey:    Optional[bool] = None
    mod:      Optional[str]  = None   # None: sinema (20 adım); "turbo" hızlı önizleme
    zincir:   Optional[bool] = None   # None: ürün fotoğrafı varsa kapalı
    speech:   Optional[str]  = None
    voice:    str            = "nötr"
    motor:    str            = "oto"
    lang:     str            = "tr"
    seed:     int            = 42


@app.get("/sablonlar")
async def sablonlar():
    """Hazır video şablonları ve alanları."""
    if not _REKLAM_OK:
        return {}
    return _reklam.SABLONLAR


async def _ingilizceye(metin):
    """Ürün/kullanım metni Türkçeyse sahne kalıbına girmeden İngilizceye çevrilir (kalıplar İngilizce)."""
    if not metin or not _GELISTIR_OK:
        return metin
    try:
        return (await asyncio.to_thread(_cevir, metin))[0] or metin
    except Exception as e:
        print(f"[reklam] ceviri basarisiz, ham metin: {e}")
        return metin


@app.post("/jobs/reklam")
async def jobs_reklam(req: ReklamRequest):
    """4 sahnelik reklam videosu işi başlatır; /jobs/generate ile aynı iş akışı ve /status."""
    if not _REKLAM_OK:
        raise HTTPException(503, "Reklam şablonu modülü yüklenemedi")
    try:
        slogan = _reklam.slogan_temizle(req.slogan)
        for alan in ("urun", "kullanim", "marka"):  # çeviriden önce ham girdi sınırları
            _reklam._temiz(getattr(req, alan), alan, zorunlu=alan == "urun")
        govde = _reklam.reklam_istegi(await _ingilizceye(req.urun), await _ingilizceye(req.kullanim),
                                      req.marka, urun_gorseli=bool(req.reference_image_b64))
    except _reklam.SablonHatasi as e:
        raise HTTPException(400, str(e)) from None
    govde.update(req.model_dump(exclude={"urun", "kullanim", "slogan", "marka"}, exclude_none=True))
    yanit = await jobs_generate(GenerateRequest(**govde))
    veri = json.loads(yanit.body)
    veri.update(sablon="reklam", sahneler=[s[2] for s in govde["scenes"]], slogan=slogan or None)
    return JSONResponse(veri)


@app.get("/status/{job_id}")
async def job_status(job_id: str):
    """Is durumu, ilerleme yüzdesi ve (tamamlandiysa) sonuc dosya adini doner."""
    job = jobs_module.get_job(job_id)
    if job is None:
        raise HTTPException(404, "Is bulunamadi veya suresi doldu")

    in_progress = job["status"] not in ("done", "error")
    elapsed = round(time.time() - job["created_at"], 1) if in_progress else job["elapsed"]

    return {
        "status":           job["status"],
        "stage":            job["stage"],
        "progress":         job["progress"],
        "result":           job["result"],
        "error":            job["error"],
        "elapsed":          elapsed,
        "enhanced_prompt":  job["enhanced_prompt"],
        "lipsync_warning":  job.get("lipsync_warning"),
        "qc":               job.get("qc"),
        "warning":          job.get("warning"),
        "vision_qc":        job.get("vision_qc"),
    }


@app.post("/generate")
async def generate(req: GenerateRequest):
    """Senkron uretim endpoint'i (geriye donuk uyumluluk). Uzun isler icin /jobs/generate kullanin."""
    _validate_generate_request(req)
    prompt_stripped = req.prompt.strip()

    if state.PIPE is None and not state._WAN_TEMBEL_BIRAKILDI:
        _pipe_unavailable_503()

    if state._pending_gpu_requests >= config._QUEUE_MAX:
        raise HTTPException(503, "Kuyruk dolu, kısa süre sonra tekrar deneyin")
    state._pending_gpu_requests += 1

    audio_path_pre = None
    path = None
    _sfx_kaynak = None
    teslim = False
    try:
        # sinema: kendi sabit üretim boyutu (config.SINEMA_URETIM_BOYUTU; çok adım + CFG 5, 1280x720'de
        # çok yavaş) + büyütme; 4k: 720p üretilip hd60 ile 3840x2160/24'e büyütülür. Dikeyde kenarlar yer
        # değiştirir (480x848, 720x1280). "sinema" anahtarı kullanıcı şemasının (_VALID_RESOLUTIONS) dışında.
        width, height = config.uretim_boyutu("sinema" if req.sinema else req.resolution, _dikey_istek(req))

        negative = _kacin_negatif(req, req.negative or config.varsayilan_negatif(prompt_stripped))
        steps    = req.steps
        guidance = req.guidance

        final_prompt    = prompt_stripped
        enhanced_prompt = None
        if req.enhance and _GELISTIR_OK and not req.scenes:  # sahne akışında klip başına geliştirilir
            try:
                dikey = height > width
                sonuc = _gelistir(prompt_stripped, dikey=dikey, llm=False)
                final_prompt    = sonuc["prompt"]
                negative        = _kadraj_negatif(req, negative, sonuc)
                enhanced_prompt = final_prompt
                print(f"[generate] prompt gelistirildi ({sonuc['yontem']}): {final_prompt[:80]}")
            except Exception as _ge:
                print(f"[generate] prompt gelistirme basarisiz, orijinal kullaniliyor: {_ge}")

        os.makedirs(config.OUTPUT_DIR, exist_ok=True)
        uid = uuid.uuid4().hex[:8]
        ts  = time.strftime('%Y%m%d_%H%M%S')
        t0  = time.time()

        # --- TTS: GPU kilidi ile video uretiminden once tamamlanir (sure tahmini) ---
        actual_dur = req.duration

        if req.speech:
            tts_script = os.path.join(config.RUNPOD_DIR, "tts.py")
            tts_py     = config.TTS_PYTHON if os.path.exists(config.TTS_PYTHON) else sys.executable
            emo_key    = req.emotion.lower().strip()
            emo        = config.EMOTION_PARAMS.get(emo_key, config.EMOTION_PARAMS["nötr"])
            audio_path_pre = os.path.join(config.OUTPUT_DIR, f"tts_pre_{ts}_{uid}.wav")

            voice_key = req.voice.lower().strip()
            ref_path  = config.VOICE_REFS.get(voice_key)
            if not (ref_path and os.path.exists(ref_path)):
                ref_path = None

            tts_pre = await _tts_pre_uret(req, audio_path_pre, emo, emo_key, tts_script, tts_py, ref_path)
            if tts_pre.returncode != 0:
                try:
                    os.remove(audio_path_pre)
                except FileNotFoundError:
                    pass
                raise HTTPException(500, f"TTS hatasi: {tts_pre.stderr[-300:]}")

            audio_secs = workers._audio_duration(audio_path_pre)
            print(f"[generate] Ses suresi: {audio_secs:.2f} sn")
            if audio_secs > 0:
                spc = config.MAX_FRAMES / config.SRC_FPS
                actual_dur = min(max(req.duration, math.ceil(audio_secs / spc) * spc), 30.0)

        secs_per_clip = config.MAX_FRAMES / config.SRC_FPS
        if actual_dur > 0:
            n_clips     = math.ceil(actual_dur / secs_per_clip)
            clip_frames = config.MAX_FRAMES
        else:
            n_clips     = 1
            clip_frames = ((req.frames - 1) // 4) * 4 + 1

        path = os.path.join(config.OUTPUT_DIR, f"wan_{ts}_{uid}.mp4")

        final_prompt = _klip_promptlari(req, final_prompt, n_clips, secs_per_clip, height > width, "generate")
        if isinstance(final_prompt, list):
            enhanced_prompt = " | ".join(final_prompt)

        rife_mode = "in-process" if state.RIFE_NET is not None else "subprocess"
        print(f"[generate] {width}x{height}  steps={steps}  frames={clip_frames}  "
              f"n_clips={n_clips}  duration={actual_dur}s  resolution={req.resolution}  rife={rife_mode}")
        print(f"[generate] prompt: {str(final_prompt)[:80]}")

        try:
            path, _ = await _uret_birlestir_vision(
                final_prompt, negative, width, height, clip_frames, n_clips,
                steps, guidance, req.seed, ts, uid, None, req, path, actual_dur, "generate",
            )
            _sfx_kaynak = _sfx_kaynagi_sakla(path, req) if req.sfx_events else None
            _baslik_uyari = None
            if req.resolution in workers.BUYUTME_HEDEFI:
                async with state._GPU_LOCK:
                    # offload RAM yetmezse PIPE'ı boşaltabilir (None olur); geri yükleme bayrağa bakar
                    pipe_was_loaded = state.PIPE is not None
                    if pipe_was_loaded:
                        await workers._in_thread(workers._wan_cpu_offload_worker)
                    try:
                        path, _, _ = await workers._in_thread(
                            workers._hd60_worker, path, req.resolution, req.baslik, req.baslik_sure,
                            req.speech if req.altyazi else None, audio_path_pre if req.altyazi else None,
                            req.baslik_listesi)
                    finally:
                        if pipe_was_loaded:
                            await workers._in_thread(workers._wan_is_sonu_worker)
            elif req.baslik or req.altyazi or req.baslik_listesi:
                _baslik_uyari = "baslik/altyazi yalnizca 1080p/4K'da uygulanir (720p'de atlandi)"
        except RuntimeError as e:
            raise HTTPException(500, str(e))

        # --- Lipsync + ses gömme ---
        lipsync_warning = None
        if req.speech:
            try:
                path, lipsync_warning = await _run_tts_lipsync_pipeline(
                    req.speech, req.voice, req.lang, req.emotion,
                    actual_dur, path, ts, uid,
                    pre_audio_path=audio_path_pre,
                    lipsync=req.lipsync is not False,
                    motor=req.motor,
                    tts_stil=req.tts_stil,
                    ses_profili=req.ses_profili,
                )
            except RuntimeError as e:
                raise HTTPException(500, str(e))

        sfx_uyari = None
        _muzik = _muzik_turu(req)
        _gecis = _gecis_anlari(req)
        if req.sfx_events or _muzik or _gecis:
            path, sfx_uyari = await _sfx_uygula(path, req.sfx_events or [], _sfx_kaynak, _muzik, _gecis)
        _sfx_kaynagini_birak(_sfx_kaynak)

        # --- Kare/süre kilidi (FAZ H Madde 4a): bkz. workers._sure_kilitle_worker docstring ---
        path = await workers._in_thread(
            workers._sure_kilitle_worker, path, actual_dur, workers.uretim_fps(req.resolution))

        # --- QC kapısı ---
        qc_result = await _apply_qc(path, actual_dur, req.resolution,
                                    audio_bekleniyor=_ses_bekleniyor(req))
        _red = _qc_is_reddi(qc_result)
        if _red:
            _mesaj = _qc_red_mesaji(_red, path)
            path = None  # mesaj "saklandı" diyor: aşağıdaki finally silmesin (iş yolu ile aynı)
            raise HTTPException(500, _mesaj)

        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            raise HTTPException(500, "Video üretimi başarısız: çıktı dosyası boş veya yok")

        elapsed = time.time() - t0
        print(f"[generate] Bitti: {path}  ({elapsed:.0f} s)")

        resp_headers = {"X-Elapsed": str(round(elapsed, 1))}
        _ku = _konusma_uyarisi(prompt_stripped, req.speech)
        # H4/Y2: qc_result["uyarilar"] (örn. ses seviyesi) iş yolunda job["warning"]'e bağlıydı
        # (satır ~766) ama sync /generate yolunda hiç header'a çıkmıyordu — sessiz kayboluyordu.
        _uyarilar = "; ".join(filter(None, [_ku, OTO_ORTAM_UYARISI if req._oto_ortam else None, sfx_uyari,
                                            req._etiket_uyarisi, req._tts_uyarisi, _baslik_uyari,
                                            *((qc_result or {}).get("uyarilar") or [])]))
        if _uyarilar:
            resp_headers["X-Warning"] = urllib.parse.quote(_uyarilar)
        if enhanced_prompt:
            # BUG-4 FIX: HTTP/1.1 header'ları Latin-1 gerektirir; Türkçe karakter (ğ,ş,ı…) 500'e yol açar
            resp_headers["X-Enhanced-Prompt"] = urllib.parse.quote(enhanced_prompt[:500])
        if lipsync_warning:
            # K1 FIX: stderr satır sonları h11'i crash eder; split/join tüm whitespace'i temizler
            resp_headers["X-Lipsync-Warning"] = " ".join(lipsync_warning.split()).encode("ascii", errors="replace").decode()[:200]
        if qc_result:
            resp_headers["X-QC"] = "pass" if qc_result.get("pass") else "fail"
            if not qc_result.get("pass") and qc_result.get("errors"):
                # Latin-1 dışı karakter (ı, ç ...) başlıkta 500'e yol açar (BUG-4 ile aynı sınıf)
                resp_headers["X-QC-Warning"] = urllib.parse.quote("; ".join(qc_result["errors"])[:200])
            if qc_result.get("karar"):
                resp_headers["X-QC-Karar"] = qc_result["karar"]
                veto = qc_result.get("p0", []) + qc_result.get("p1", [])
                if veto:
                    resp_headers["X-QC-Veto"] = ",".join(veto)

        # Teslim edilen video SİLİNMEZ: çıktılar kalıcı config.OUTPUT_DIR'da saklanır (env ile değişebilir).
        yanit = FileResponse(
            path,
            media_type="video/mp4",
            filename=os.path.basename(path),
            headers=resp_headers,
        )
        teslim = True
        return yanit

    except RuntimeError as e:
        raise HTTPException(500, str(e))
    finally:
        if path and not teslim:
            _delete_file_bg(path)
        _sfx_kaynagini_birak(_sfx_kaynak)     # hata yolunda sabit bağlantı çıktı klasöründe kalmasın
        state._pending_gpu_requests -= 1
        if audio_path_pre:
            try:
                os.remove(audio_path_pre)
            except FileNotFoundError:
                pass


class ShortsRequest(BaseModel):
    # Bilinmeyen alan 422 ile reddedilir: eskiden sessizce yok sayılıyordu (pod testi 12 Ara:
    # num_frames=81 / ses_turu="tts_erkek" gönderildi; ikisi de alan değil -> varsayılan süreyle ~1 sn,
    # sessiz video üretildi, hata dönmedi). Süre: duration (sn); konuşma: speech / topic; ses: voice, motor.
    model_config = ConfigDict(extra="forbid")
    prompt:    str
    negative:  Optional[str] = None
    duration:  float         = 5.0
    steps:     int           = 0
    guidance:  float         = 0.0
    seed:      int           = 42
    # Üretim modu: /shorts yalnız "turbo" destekler. Eskiden alan yoktu; istemcinin gönderdiği
    # mod="sinema" sessizce yok sayılıp turbo üretiliyordu. Artık açıkça reddedilir.
    mod:       Optional[str] = None


class ShortsResponse(BaseModel):
    path:     str
    elapsed:  float
    duration: float
    fps:      int
    warning:  Optional[str] = None  # RIFE düşüp yedek ara kareye geçildiyse


@app.post("/shorts", response_model=ShortsResponse)
async def generate_shorts(req: ShortsRequest):
    """
    YouTube Shorts formatinda video uretir.
    - 9:16 dikey (480x848)
    - 60 fps cikti (ffmpeg minterpolate)
    - Maksimum 60 saniye
    """
    prompt_stripped = req.prompt.strip()
    if not prompt_stripped:
        raise HTTPException(400, "prompt bos olamaz")
    if req.steps < 0 or req.steps > 200:
        raise HTTPException(400, "steps 0-200 arasinda olmali (0 = otomatik)")
    if req.guidance < 0 or req.guidance > 30:
        raise HTTPException(400, "guidance 0-30 arasinda olmali (0 = otomatik)")
    if req.mod is not None and req.mod not in URETIM_MODLARI:
        raise HTTPException(400, f"mod şunlardan biri olmali: {', '.join(URETIM_MODLARI)}")
    if req.mod == "sinema":
        raise HTTPException(400, "/shorts yalnız turbo modunu destekler; sinema kalitesinde dikey video için "
                                 "/jobs/generate ile mod='sinema' ve dikey=true kullanın")
    if state.PIPE_IS_I2V:
        raise HTTPException(400, "Shorts I2V modunda desteklenmez (referans görsel gerekir); /jobs/generate kullanın")

    if state.PIPE is None and not state._WAN_TEMBEL_BIRAKILDI:
        _pipe_unavailable_503()

    if state._pending_gpu_requests >= config._QUEUE_MAX:
        raise HTTPException(503, "Kuyruk dolu, kisa sure sonra tekrar deneyin")
    state._pending_gpu_requests += 1

    try:
        duration = min(max(req.duration, 1.0), 60.0)
        # BUG-13 FIX: 540 % 16 ≠ 0 → Wan2.1 ValueError; 480x848 test edilmiş, OOM yok
        width, height = config.uretim_boyutu("720p", True) if config.SUNUCU_5B else (480, 848)

        n_frames = max(int(duration * config.SRC_FPS), 17)
        n_frames = ((n_frames - 1) // 4) * 4 + 1
        # BUG-1 FIX: Wan2.1 max 81 kare destekler
        n_frames = min(n_frames, config.MAX_FRAMES)

        steps    = req.steps    or (TURBO_ADIM if state.USING_LORA else config.LORASIZ_ADIM)
        guidance = req.guidance or (1.0 if state.USING_LORA else 5.0)
        negative = req.negative or config.varsayilan_negatif(prompt_stripped)

        t0 = time.time()
        print(f"[shorts] {width}x{height} 60fps  steps={steps}  frames={n_frames}")
        print(f"[shorts] prompt: {prompt_stripped[:80]}")

        os.makedirs(config.OUTPUT_DIR, exist_ok=True)
        uid  = uuid.uuid4().hex[:8]
        path = os.path.join(config.OUTPUT_DIR, f"shorts_{time.strftime('%Y%m%d_%H%M%S')}_{uid}.mp4")

        # 16 -> 60 fps RIFE GPU kullanır: kodlama da GPU kilidinin içinde (H4 bulgu 5)
        async with state._GPU_LOCK:
            frames = await workers._in_thread(
                workers._shorts_inference_worker,
                prompt_stripped, negative, width, height, n_frames, steps, guidance, req.seed,
            )
            try:
                uyari = await workers._in_thread(workers._shorts_encode_worker, frames, path)
            except RuntimeError as e:
                raise HTTPException(500, str(e))

        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            raise HTTPException(500, "Shorts uretimi basarisiz: cikti dosyasi bos veya yok")

        elapsed = time.time() - t0
        actual_duration = (len(frames) - 1) / config.SRC_FPS
        print(f"[shorts] Bitti: {path}  ({elapsed:.0f} s)")
        return ShortsResponse(path=path, elapsed=elapsed, duration=actual_duration, fps=60,
                              warning=uyari if isinstance(uyari, str) else None)

    finally:
        state._pending_gpu_requests -= 1


async def _yukleme_oku(dosya: UploadFile, sinir: int, mesaj: str, kod: int = 413) -> bytes:
    """Yüklemeyi parça parça okur; sınır aşılır aşılmaz keser. `await file.read()` tamamını belleğe
    alıp SONRA ölçüyordu: 500 MB sınırlı uç noktaya 5 GB gönderilince 5 GB RAM tüketiliyordu."""
    parcalar, toplam = [], 0
    while True:
        parca = await dosya.read(1 << 20)
        if not parca:
            break
        toplam += len(parca)
        if toplam > sinir:
            raise HTTPException(kod, mesaj)
        parcalar.append(parca)
    return b"".join(parcalar)


def _delete_file_bg(path: str):
    try:
        os.remove(path)
    except OSError:
        pass


@app.get("/video/{filename}")
async def get_video(filename: str):
    safe_name = os.path.basename(filename)
    if not safe_name or safe_name != filename:
        raise HTTPException(400, "Gecersiz dosya adi")
    path = os.path.join(config.OUTPUT_DIR, safe_name)
    if not os.path.isfile(path):
        raise HTTPException(404, "Dosya bulunamadi")
    # İndirme sonrası silinmez: video kalıcı OUTPUT_DIR'da kalır, tekrar indirilebilir.
    return FileResponse(path, media_type="video/mp4")


class UpscaleResponse(BaseModel):
    path:     str
    upscaler: str
    elapsed:  float


@app.post("/upscale", response_model=UpscaleResponse)
async def upscale(video: UploadFile = File(...)):
    content = await _yukleme_oku(
        video, config.MAX_UPLOAD_BYTES,
        f"Dosya boyutu {config.MAX_UPLOAD_BYTES // 1024 // 1024} MB sinirini asiyor")

    uid    = uuid.uuid4().hex[:8]
    import tempfile as _tempfile
    tmpdir = _tempfile.mkdtemp()
    input_path  = os.path.join(tmpdir, f"input_{uid}.mp4")
    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    output_path = os.path.join(config.OUTPUT_DIR, f"upscaled_{time.strftime('%Y%m%d_%H%M%S')}_{uid}.mp4")

    try:
        with open(input_path, "wb") as f:
            f.write(content)

        t0 = time.time()
        seedvr2_ready = os.path.exists(config.SEEDVR2_CLI) and os.path.isdir(config.SEEDVR2_MODEL_DIR)

        try:
            async with state._GPU_LOCK:
                # offload RAM yetmezse PIPE'ı boşaltabilir (None olur); geri yükleme bayrağa bakar
                pipe_was_loaded = state.PIPE is not None
                if pipe_was_loaded:
                    await workers._in_thread(workers._wan_cpu_offload_worker)
                try:
                    upscaler = await workers._in_thread(workers._upscale_worker, input_path, output_path, seedvr2_ready)
                finally:
                    if pipe_was_loaded:
                        await workers._in_thread(workers._wan_is_sonu_worker)
        except RuntimeError as e:
            raise HTTPException(500, str(e))

        elapsed = time.time() - t0
        print(f"[upscale] Bitti ({upscaler}): {output_path}  ({elapsed:.0f} s)")
        return UpscaleResponse(path=output_path, upscaler=upscaler, elapsed=elapsed)

    finally:
        import shutil as _shutil
        _shutil.rmtree(tmpdir, ignore_errors=True)


@app.get("/audio/{filename}")
async def get_audio(filename: str):
    safe_name = os.path.basename(filename)
    if not safe_name or safe_name != filename:
        raise HTTPException(400, "Gecersiz dosya adi")
    path = os.path.join(config.OUTPUT_DIR, safe_name)
    if not os.path.isfile(path):
        raise HTTPException(404, "Dosya bulunamadi")
    return FileResponse(path, media_type="audio/wav")


class TTSRequest(BaseModel):
    text:         str
    lang:         str            = "tr"
    voice:        Optional[str]  = None   # kayıtlı ses profili adı (örn. "mert"); yoksa hazır ses
    motor:        str            = "oto"  # oto|voxcpm2|trendyol|chatterbox
    stil:         Optional[str]  = None   # konuşma tarzı (voxcpm2): "sakin belgesel" vs.
    ses_profili:  Optional[str]  = None   # ses_profilleri.PROFILLER adı; verilince voice yerine profil sesi
    exaggeration: float          = 0.5    # Chatterbox duygu yoğunluğu
    cfg:          float          = 0.5    # Chatterbox/VoxCPM kılavuz ağırlığı


class TTSResponse(BaseModel):
    path:    str
    elapsed: float
    voice:   Optional[str] = None
    motor:   Optional[str] = None


# /tts girdi doğrulaması: bilinmeyen motor sessizce Chatterbox'a düşüyordu (kullanıcı farkı görmüyordu).
_TTS_MOTORLARI = ("oto", "voxcpm2", "trendyol", "chatterbox")


def _ses_profili_dogrula(req) -> None:
    """ses_profili'ni kanonik ada çevirir ("Akıcı Kadın" -> akici_kadin, "yok" -> None). Bilinmeyen ad,
    GPU sırası beklendikten SONRA tts.py argparse'ında 500 olmasın diye burada 400 verir."""
    try:
        p = ses_profilleri.profil_al(req.ses_profili)
    except ValueError as e:
        raise HTTPException(400, str(e))
    req.ses_profili = p.ad if p else None


def _profil_kw(req) -> dict:
    """_tts_worker'a yalnız profil seçildiyse profil= geçer: profilsiz çağrı imzası birebir eskisi."""
    ad = getattr(req, "ses_profili", None)
    return {"profil": ad} if ad else {}
_DIL_KODU = re.compile(r"^[a-zA-Z]{2,3}(-[a-zA-Z0-9]{2,8})?$")
_SES_ADI = re.compile(r"^[a-zA-Z0-9_-]{1,32}$")  # upload_voice ile aynı kural


def _resolve_voice_ref(voice: Optional[str]) -> Optional[str]:
    """Ses adından mutlak .wav yolunu döndürür; bulunamazsa None.

    Yalnız kayıtlı ad kabul edilir. Eskiden mutlak yol (voice="/etc/...") ve "../" içeren ad da kabul
    ediliyordu: sunucudaki herhangi bir dosya TTS referansı olarak okunabiliyordu."""
    if not voice:
        return None
    # config.VOICE_REFS sabitlerini kontrol et
    ref = config.VOICE_REFS.get(voice.lower().strip())
    if ref and os.path.exists(ref):
        return ref
    if not _SES_ADI.match(voice):
        return None
    # Sesler klasöründe ara: mert -> sesler/mert.wav
    klasor = os.path.realpath(config.SES_KLASORU)
    candidate = os.path.realpath(os.path.join(klasor, voice + ".wav"))
    if os.path.dirname(candidate) == klasor and os.path.isfile(candidate):
        return candidate
    return None


@app.post("/tts", response_model=TTSResponse)
async def tts(req: TTSRequest):
    text_stripped = req.text.strip()
    if not text_stripped:
        raise HTTPException(400, "text bos olamaz")
    if len(text_stripped) > 5000:
        raise HTTPException(400, "text en fazla 5000 karakter olabilir")
    if req.exaggeration < 0 or req.exaggeration > 2:
        raise HTTPException(400, "exaggeration 0-2 arasinda olmali")
    if req.cfg < 0 or req.cfg > 2:
        raise HTTPException(400, "cfg 0-2 arasinda olmali")
    if req.motor not in _TTS_MOTORLARI:
        raise HTTPException(400, f"motor şunlardan biri olmali: {', '.join(_TTS_MOTORLARI)}")
    if not _DIL_KODU.match(req.lang or ""):
        raise HTTPException(400, "lang gecersiz (ornek: tr, en, pt-BR)")
    _ses_profili_dogrula(req)

    ref_path = _resolve_voice_ref(req.voice)
    if req.voice and not ref_path:
        raise HTTPException(404, f"'{req.voice}' adli ses profili bulunamadi. /tts/voices ile mevcut profilleri listeleyin.")

    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    uid        = uuid.uuid4().hex[:8]
    out_path   = os.path.join(config.OUTPUT_DIR, f"tts_{time.strftime('%Y%m%d_%H%M%S')}_{uid}.wav")
    tts_script = os.path.join(config.RUNPOD_DIR, "tts.py")
    tts_py     = config.TTS_PYTHON if os.path.exists(config.TTS_PYTHON) else sys.executable
    t0 = time.time()
    print(f"[tts] metin: {text_stripped[:60]}  lang={req.lang}  voice={req.voice or '(varsayilan)'}  motor={req.motor}")

    # GPU kilidi: VoxCPM2 ~8 GB VRAM kullanır; Chatterbox da GPU ister
    async with state._GPU_LOCK:
        result = await workers._in_thread(
            workers._tts_worker, text_stripped, out_path, req.lang,
            req.exaggeration, req.cfg, tts_script, tts_py, ref_path, req.stil,
            req.motor, **_profil_kw(req),
        )

    if result.returncode != 0:
        _delete_file_bg(out_path)
        print(f"[tts] hata: {result.stderr[-500:]}")
        raise HTTPException(500, f"TTS hatasi: {result.stderr[-300:]}")

    elapsed = time.time() - t0
    print(f"[tts] Bitti: {out_path}  ({elapsed:.0f} s)  voice={req.voice or '(varsayilan)'}")
    return TTSResponse(path=out_path, elapsed=elapsed, voice=req.voice, motor=req.motor)


@app.get("/tts/voices")
async def list_voices():
    """Kayıtlı ses profillerini listeler. Yeni profil eklemek için POST /tts/voices/{name}."""
    voices = {}
    # config.VOICE_REFS içindeki sabit profiller
    for name, path in config.VOICE_REFS.items():
        if os.path.exists(path):
            voices[name] = {"path": path, "type": "sabit", "size_kb": round(os.path.getsize(path) / 1024)}
    # sesler/ klasöründeki dinamik profiller
    if os.path.isdir(config.SES_KLASORU):
        for fname in sorted(os.listdir(config.SES_KLASORU)):
            if fname.endswith(".wav"):
                name = fname[:-4]
                if name not in voices:
                    fpath = os.path.join(config.SES_KLASORU, fname)
                    voices[name] = {"path": fpath, "type": "kullanici", "size_kb": round(os.path.getsize(fpath) / 1024)}
    return {"voices": voices, "dir": config.SES_KLASORU,
            "kullanim": "POST /tts ile {\"text\": \"...\", \"voice\": \"<ad>\"} gönderin"}


@app.post("/tts/voices/{name}")
async def upload_voice(name: str, file: UploadFile = File(...)):
    """Ses profili yükler ve kaydeder. Dosya: wav/mp3/m4a/ogg, 5-30 sn, sessiz ortam.

    Yükleme sonrası /tts endpoint'inde voice="{name}" ile kullanılabilir.
    tts.py --ref ile yapılan referans hazırlama ve kalite uyarıları CLI'da aynı şekilde çalışır.
    """
    import re as _re
    if not _re.match(r"^[a-zA-Z0-9_-]{1,32}$", name):
        raise HTTPException(400, "Ses adı: 1-32 harf/rakam/_/- içerebilir")
    allowed = {".wav", ".mp3", ".m4a", ".ogg", ".flac"}
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in allowed:
        raise HTTPException(400, f"Desteklenen formatlar: {', '.join(allowed)}")

    content = await _yukleme_oku(file, 50 * 1024 * 1024, "Dosya 50 MB'ı geçemez", kod=400)

    os.makedirs(config.SES_KLASORU, exist_ok=True)
    # Geçici dosyaya yaz, sonra tts.py --ref ile işle (gürültü kırpma, normalleştirme)
    tmp_in  = os.path.join(config.SES_KLASORU, f"_upload_{uuid.uuid4().hex[:8]}{ext}")
    out_wav = os.path.join(config.SES_KLASORU, f"{name}.wav")
    try:
        with open(tmp_in, "wb") as f:
            f.write(content)
        tts_script = os.path.join(config.RUNPOD_DIR, "tts.py")
        tts_py     = config.VOXCPM_PYTHON if os.path.exists(config.VOXCPM_PYTHON) else (
                     config.TTS_PYTHON   if os.path.exists(config.TTS_PYTHON)   else sys.executable)
        # --ref --kaydet: referansı hazırlar (kırpar, normalize eder), adıyla kaydeder
        r = await workers._in_thread(
            subprocess.run,
            [tts_py, tts_script, "--ref", tmp_in, "--kaydet", name, "--out", "/dev/null"],
            capture_output=True, text=True,
        )
        if r.returncode != 0 or not os.path.exists(out_wav):
            # Yedek: ham dosyayı ffmpeg ile wav'a çevir
            r2 = await workers._in_thread(
                subprocess.run,
                ["ffmpeg", "-y", "-loglevel", "error", "-i", tmp_in, "-ac", "1", "-ar", "16000", out_wav],
                capture_output=True,
            )
            if r2.returncode != 0 or not os.path.exists(out_wav):
                raise HTTPException(500, f"Ses dosyası işlenemedi: {r.stderr[-300:]}")
    finally:
        if os.path.exists(tmp_in):
            os.remove(tmp_in)

    size_kb = round(os.path.getsize(out_wav) / 1024)
    print(f"[tts/voices] '{name}' profili kaydedildi: {out_wav} ({size_kb} KB)")
    return {"name": name, "path": out_wav, "size_kb": size_kb,
            "kullanim": f'POST /tts ile {{"text": "...", "voice": "{name}"}} gönderin'}


class LipsyncResponse(BaseModel):
    path:    str
    elapsed: float


@app.post("/lipsync", response_model=LipsyncResponse)
async def lipsync(
    video: UploadFile = File(...),
    audio: UploadFile = File(...),
):
    video_content = await _yukleme_oku(
        video, config.MAX_UPLOAD_BYTES,
        f"Video boyutu {config.MAX_UPLOAD_BYTES // 1024 // 1024} MB sinirini asiyor")
    audio_content = await _yukleme_oku(
        audio, config.MAX_UPLOAD_BYTES,
        f"Ses dosyasi boyutu {config.MAX_UPLOAD_BYTES // 1024 // 1024} MB sinirini asiyor")

    if state._MODEL_LOADING:
        raise HTTPException(503, "Model yukleniyor; LatentSync ayni anda calisirsa VRAM yetmez, kisa sure sonra tekrar deneyin")

    # Kurulum kontrolleri yüklenen dosyalar diske YAZILMADAN önce
    lipsync_script = os.path.join(config.RUNPOD_DIR, "lipsync.sh")
    # BUG-12 FIX: script yoksa 500 yerine anlamlı 503 döndür
    if not os.path.exists(lipsync_script):
        raise HTTPException(503, "lipsync.sh bulunamiyor — LatentSync kurulmadi")
    # BUG-14 FIX: checkpoint eksikse 503
    _LS_CKPT_DIR = "/workspace/apps/LatentSync/checkpoints"
    _ckpt1 = os.path.join(_LS_CKPT_DIR, "latentsync_unet.pt")
    _ckpt2 = os.path.join(_LS_CKPT_DIR, "whisper", "tiny.pt")
    if not os.path.exists(_ckpt1) or not os.path.exists(_ckpt2):
        raise HTTPException(503, "LatentSync checkpoint eksik — bash /workspace/video/latentsync_kurulum.sh calistir")

    os.makedirs(config.OUTPUT_DIR, exist_ok=True)
    uid = uuid.uuid4().hex[:8]
    ts  = time.strftime('%Y%m%d_%H%M%S')

    video_path = os.path.join(config.OUTPUT_DIR, f"ls_in_v_{ts}_{uid}.mp4")
    audio_path = os.path.join(config.OUTPUT_DIR, f"ls_in_a_{ts}_{uid}.wav")
    out_path   = os.path.join(config.OUTPUT_DIR, f"lipsync_{ts}_{uid}.mp4")

    t0 = time.time()
    print(f"[lipsync] video={video_path}  audio={audio_path}")
    basarili = False
    try:
        with open(video_path, "wb") as f:
            f.write(video_content)
        with open(audio_path, "wb") as f:
            f.write(audio_content)
        del video_content, audio_content  # 2x500 MB'a kadar; GPU işi boyunca bellekte tutulmasın

        # VRAM FIX: LatentSync ~28 GiB gerektirir; .to("cpu") yeterli degil — PIPE tamamen silinmeli.
        async with state._GPU_LOCK:
            # Onceki reload hatasi varsa yeniden yukle (baslangic yuklemesi surerken
            # ikinci bir load_model baslatma: iki model VRAM'e sigmaz)
            if state.PIPE is None and state._PIPE_RELOAD_FAILED and not state._MODEL_LOADING:
                await workers._in_thread(model_loader.load_model_tracked)
                state._PIPE_RELOAD_FAILED = False
            pipe_was_loaded = state.PIPE is not None
            if pipe_was_loaded:
                await workers._in_thread(workers._wan_lipsync_offload_worker)
            try:
                result = await workers._in_thread(workers._lipsync_worker, video_path, audio_path, out_path, lipsync_script)
            finally:
                if pipe_was_loaded:
                    await workers._in_thread(workers._wan_lipsync_is_sonu_worker)

        if result.returncode != 0:
            err = result.stderr[-500:] or result.stdout[-500:]
            print(f"[lipsync] hata: {err}")
            raise HTTPException(500, f"Lipsync hatasi: {(result.stderr or result.stdout)[-300:]}")
        basarili = True
    finally:
        # Girdi dosyaları her durumda (yükleme yeniden denemesi/istisna dahil) silinir; eskiden istisnada
        # çıktı klasöründe kalıyordu. Başarısız işin yarım çıktısı da silinir.
        _delete_file_bg(video_path)
        _delete_file_bg(audio_path)
        if not basarili:
            _delete_file_bg(out_path)

    elapsed = time.time() - t0
    print(f"[lipsync] Bitti: {out_path}  ({elapsed:.0f} s)")
    return LipsyncResponse(path=out_path, elapsed=elapsed)


@app.get("/loras")
async def list_loras():
    """Kullanılabilir LoRA dosyalarını listeler (/workspace/loras/)."""
    if not os.path.isdir(config.LORA_DIR):
        return {"loras": [], "dir": config.LORA_DIR, "note": "klasör bulunamadı"}
    files = []
    for fname in sorted(os.listdir(config.LORA_DIR)):
        if fname.endswith((".safetensors", ".pt", ".bin")):
            fpath = os.path.join(config.LORA_DIR, fname)
            files.append({
                "name": fname,
                "path": fpath,
                "size_mb": round(os.path.getsize(fpath) / 1024 / 1024, 1),
            })
    return {"loras": files, "dir": config.LORA_DIR}


def _disk_esigi() -> float:
    try:
        return float(os.environ.get("DISK_UYARI_YUZDE", "85"))
    except ValueError:
        return 85.0


def _disk_durumu(yol: Optional[str] = None) -> Optional[dict]:
    """Çıktı diskinin doluluğu (bilgi amaçlı, hiçbir dosya silinmez). Ölçülemezse None.

    Teslim edilen videolar artık silinmediği için volume dolabilir; eşik (DISK_UYARI_YUZDE, varsayılan 85)
    aşılınca açılışta loga ve /health'e uyarı düşer. Yol yoksa en yakın var olan üst dizin ölçülür.
    """
    yol = yol or config.OUTPUT_DIR
    olcu = yol
    while olcu and not os.path.isdir(olcu):
        ust = os.path.dirname(olcu)
        if ust == olcu:
            break
        olcu = ust
    try:
        import shutil as _shutil
        u = _shutil.disk_usage(olcu or "/")
    except OSError:
        return None
    esik = _disk_esigi()
    yuzde = round(100.0 * u.used / u.total, 1) if u.total else 0.0
    return {"yol": yol, "toplam_gb": round(u.total / 1e9, 1), "bos_gb": round(u.free / 1e9, 1),
            "dolu_yuzde": yuzde, "esik_yuzde": esik, "uyari": yuzde >= esik}


def _wan_yeri() -> str:
    """/health için Wan'ın yeri: gpu | cpu | bosaltildi (tembel yükleme) | yok."""
    if state.PIPE is None:
        return "bosaltildi" if state._WAN_TEMBEL_BIRAKILDI else "yok"
    try:
        return "gpu" if workers._wan_gpuda_mi(state.PIPE) else "cpu"
    except Exception:
        return "bilinmiyor"


@app.get("/health")
async def health():
    if state._PIPE_RELOAD_FAILED:
        status = "reload_failed"
    elif state.PIPE is None and state._LOAD_ERROR and not state._MODEL_LOADING:
        status = "load_failed"
    elif state.PIPE is not None or state._WAN_TEMBEL_BIRAKILDI:
        status = "ready"  # tembel bırakılmış Wan sonraki üretimde yüklenir
    else:
        status = "loading"
    return {
        "status":    status,
        "model":     state.ACTIVE_MODEL,
        "lora":      state.USING_LORA,
        "wan":       _wan_yeri(),
        "rife_mode": "in-process" if state.RIFE_NET is not None else "subprocess",
        "gpu":       torch.cuda.get_device_name(0) if torch.cuda.is_available() else "none",
        "busy":        state._GPU_LOCK.locked() if state._GPU_LOCK else False,
        "queue":       state._pending_gpu_requests,
        "queue_max":   config._QUEUE_MAX,
        "jobs":        jobs_module.jobs_count(),
        "qc_enabled":  _QC_OK,
        "load_error":  state._LOAD_ERROR or None,
        "disk":        _disk_durumu(),
        "bosta_sn":    round(_BEKCI.bosta_sn(), 1) if _BEKCI else None,
    }


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=7860, log_level="info")
