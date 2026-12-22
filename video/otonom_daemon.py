"""Mert Engine — RunPod VDS Otonom Kuyruk, Render & YouTube Yayin Daemonu.

Cloudflare Worker (/kuyruk_api) uzerinden uret_kuyruk JSON'unu 1'er 1'er ceker,
render alir ve YouTube'a yukler: yt_upload_mode == "auto" ise herkese acik, degilse
GIZLI (Telegram'daki "Yayinla" butonu herkese acar). Sonucu Telegram'a bildirir
ve kuyruk bos kaldiginda podu otomatik durdurur ($0/saat).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from otonom_yayin import is_metinleri, youtube_yayinla  # noqa: E402

WORKER_BASE = os.environ.get(
    "MERT_WORKER_URL",
    "https://mert-engine-telegram.itiraf814-ed1.workers.dev",
).rstrip("/")
RUNPOD_API_KEY = os.environ.get("RUNPOD_API_KEY", "").strip()
RUNPOD_POD_ID = os.environ.get("RUNPOD_POD_ID", "").strip()
POLL_SEC = int(os.environ.get("MERT_POLL_SEC", "5"))
IDLE_STOP_SEC = int(os.environ.get("MERT_IDLE_STOP_SEC", "60"))
RENDER_TIMEOUT_SEC = int(os.environ.get("MERT_RENDER_TIMEOUT_SEC", "3600"))
# Worker'a hic ulasilamiyorsa pod sonsuza dek ucret yazmasin
ERISIM_YOK_STOP_SEC = int(os.environ.get("MERT_ERISIM_YOK_STOP_SEC", "600"))
EN_FAZLA_DENEME = 2
# Takilan render/ffmpeg podu saatlerce acik tutmasin: bir isin toplam sure siniri
IS_SINIRI_SEC = int(os.environ.get("MERT_IS_SINIRI_SEC", "10800"))
NABIZ_SEC = 600
_is_bitis = float("inf")
DURUM_DOSYASI = os.environ.get("MERT_DURUM_DOSYASI", "/workspace/queue/otonom_isler.json")


def _http_json(url: str, method: str = "GET", payload: dict | None = None, headers: dict | None = None, timeout: int = 20) -> dict:
    hdrs = {"User-Agent": "MertEngineDaemon/1.0", **(headers or {})}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _pick_python() -> str:
    venv_py = "/workspace/envs/video/bin/python"
    return venv_py if os.path.exists(venv_py) else "python3"


def fetch_queue() -> dict:
    # Oto-Fabrika aciksa Worker bu cagrida senaryo yazar; 20 sn yetmez
    return _http_json(f"{WORKER_BASE}/kuyruk_api", headers={"x-mert-key": RUNPOD_API_KEY}, timeout=60)


def bildir(payload: dict, deneme: int = 3) -> bool:
    """Worker'a bildirim gonderir; ASLA exception firlatmaz (ag hatasi isi yeniden baslatmasin)."""
    for i in range(deneme):
        try:
            _http_json(f"{WORKER_BASE}/kuyruk_api/done", method="POST", payload=payload, headers={"x-mert-key": RUNPOD_API_KEY})
            return True
        except Exception as exc:
            print(f"[daemon] bildirim {i + 1}/{deneme} basarisiz: {exc}")
            if i + 1 < deneme:
                time.sleep(3 * (i + 1))
    return False


def _durum_oku() -> dict:
    try:
        with open(DURUM_DOSYASI, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _durum_yaz(durum: dict) -> None:
    os.makedirs(os.path.dirname(DURUM_DOSYASI), exist_ok=True)
    gecici = f"{DURUM_DOSYASI}.tmp"
    with open(gecici, "w", encoding="utf-8") as f:
        json.dump(dict(list(durum.items())[-200:]), f, ensure_ascii=False)
    os.replace(gecici, DURUM_DOSYASI)


def isi_bitir(payload: dict) -> None:
    """Isi once diske 'bitti' yazar, sonra bildirir: bildirim dusse bile ayni video tekrar uretilip yuklenmez."""
    durum = _durum_oku()
    durum[payload["id"]] = {"bitti": True, "bildirim": payload}
    _durum_yaz(durum)
    if bildir(payload):
        durum[payload["id"]] = {"bitti": True}
        _durum_yaz(durum)


def siradaki_is(queue: list[dict]) -> dict | None:
    """Bitmis isleri kuyruktan dusurur, tekrar tekrar cokeni birakir, uretilecek ilk isi dondurur."""
    durum = _durum_oku()
    for job in queue:
        jid = str(job.get("id", ""))
        kayit = durum.get(jid, {})
        if kayit.get("bitti"):
            # KV gec tutarli: biten is listede gorunebilir. Ulasmamis bildirim varsa simdi gonder.
            if bildir(kayit.get("bildirim") or {"id": jid, "sessiz": True}, deneme=1):
                durum[jid] = {"bitti": True}
                _durum_yaz(durum)
            continue
        if kayit.get("deneme", 0) >= EN_FAZLA_DENEME:
            isi_bitir({"id": jid, "message": f"❌ ÜRETİM BIRAKILDI: {job.get('baslik') or job.get('konu')}\n"
                                             f"{EN_FAZLA_DENEME} denemede de tamamlanamadı: {kayit.get('hata', 'pod yarıda kapandı')}"})
            durum = _durum_oku()
            continue
        durum[jid] = {"deneme": kayit.get("deneme", 0) + 1, "hata": kayit.get("hata", "pod yarıda kapandı")}
        _durum_yaz(durum)
        return job
    return None


def terminate_self_pod() -> bool:
    """Pod konteynerini siler (esp5gmxb9r ag diskine DOKUNMAZ). Silinemezse durdurmayi dener."""
    if not RUNPOD_API_KEY or not RUNPOD_POD_ID:
        return False
    for query in (
        "mutation($id: String!) { podTerminate(input: { podId: $id }) }",
        "mutation($id: String!) { podStop(input: { podId: $id }) { id desiredStatus } }",
    ):
        try:
            yanit = _http_json(
                f"https://api.runpod.io/graphql?api_key={RUNPOD_API_KEY}",
                method="POST",
                payload={"query": query, "variables": {"id": RUNPOD_POD_ID}},
            )
            if not yanit.get("errors"):
                return True
            print(f"[daemon] pod kapatma reddedildi: {yanit['errors'][0].get('message')}")
        except Exception as exc:
            print(f"[daemon] pod kapatma hatasi: {type(exc).__name__}")
    return False


def _nabiz_dongusu() -> None:
    """Worker'a 'daemon yasiyor' der; nabiz kesilirse Worker podu kendisi durdurur."""
    while True:
        bildir({"nabiz": RUNPOD_POD_ID}, deneme=1)
        time.sleep(NABIZ_SEC)


def _run_step(cmd: list[str], timeout: int, extra_env: dict[str, str] | None = None) -> tuple[int, str]:
    kalan = _is_bitis - time.time()
    if kalan <= 0:
        return 1, f"iş süre sınırı aşıldı ({IS_SINIRI_SEC} sn)"
    timeout = min(timeout, kalan)
    try:
        env = {**os.environ, **(extra_env or {})}
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
        tail = ((proc.stdout or "") + "\n" + (proc.stderr or "")).strip()[-700:]
        return proc.returncode, tail or "ok"
    except Exception as exc:
        return 1, f"{type(exc).__name__}: {exc}"


def _latest_mp4_path(min_mtime: float = 0.0) -> str | None:
    """En yeni uretilen mp4 dosyasinin yolunu dondurur (min_mtime verilince eski dosyalari atlar)."""
    newest_path = None
    newest_mtime = min_mtime
    for d in ("outputs", "/workspace/Repository/outputs", "/workspace/outputs", "/workspace/video/outputs"):
        if not os.path.isdir(d):
            continue
        try:
            for fn in os.listdir(d):
                if fn.lower().endswith(".mp4"):
                    fp = os.path.join(d, fn)
                    mt = os.path.getmtime(fp)
                    if mt > newest_mtime:
                        newest_mtime = mt
                        newest_path = fp
        except Exception:
            pass
    return newest_path


def _latest_mp4_fps(video_path: str | None = None) -> float | None:
    """Verilen (veya en yeni) mp4 dosyasinin fps degerini ffprobe ile olcer."""
    newest_path = video_path or _latest_mp4_path()
    if not newest_path:
        return None
    try:
        out = subprocess.check_output(
            [
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=avg_frame_rate",
                "-of", "default=noprint_wrappers=1:nokey=1", newest_path,
            ],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=15,
        ).strip()
        if "/" in out:
            num, den = out.split("/", 1)
            return float(num) / float(den) if float(den) else None
        return float(out)
    except Exception:
        return None


def _fetch_runpod_balance() -> float | None:
    """RunPod GraphQL uzerinden kalan bakiyeyi ($) dondurur; hata olursa None."""
    if not RUNPOD_API_KEY:
        return None
    try:
        data = _http_json(
            f"https://api.runpod.io/graphql?api_key={RUNPOD_API_KEY}",
            method="POST",
            payload={"query": "query { myself { clientBalance } }"},
        )
        val = ((data.get("data") or {}).get("myself") or {}).get("clientBalance")
        return float(val) if val is not None else None
    except Exception:
        return None


_NVENC_CACHE: list[str] | None = None


def _ffmpeg_vcodec_args() -> list[str]:
    """GPU h264_nvenc varsa onu secer, yoksa libx264 veryfast fallback kullanir."""
    global _NVENC_CACHE
    if _NVENC_CACHE is not None:
        return list(_NVENC_CACHE)
    try:
        out = subprocess.check_output(
            ["ffmpeg", "-hide_banner", "-encoders"],
            text=True,
            stderr=subprocess.DEVNULL,
            timeout=10,
        )
        if "h264_nvenc" in out:
            _NVENC_CACHE = ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "18"]
            return list(_NVENC_CACHE)
    except Exception:
        pass
    _NVENC_CACHE = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18"]
    return list(_NVENC_CACHE)


def _run_ffmpeg_encode(in_mp4: str, vf_expr: str, out_mp4: str, timeout_sec: int) -> tuple[int, str]:
    """h264_nvenc ile dener; container'da libnvidia-encode eksikse libx264 ile retry eder."""
    vargs = _ffmpeg_vcodec_args()
    rc, out = _run_step(
        ["ffmpeg", "-y", "-i", in_mp4, "-vf", vf_expr, *vargs, "-c:a", "copy", out_mp4],
        timeout_sec,
    )
    if rc != 0 and "h264_nvenc" in vargs:
        rc, out = _run_step(
            ["ffmpeg", "-y", "-i", in_mp4, "-vf", vf_expr, "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "copy", out_mp4],
            timeout_sec,
        )
    return rc, out


def _try_rife_60fps(in_mp4: str, out_mp4: str) -> bool:
    """Pod'da rife-ncnn-vulkan kuruluysa AI frame interpolation dener; yoksa False doner."""
    import shutil as _shutil
    if not _shutil.which("rife-ncnn-vulkan"):
        return False
    rc, _ = _run_step(
        ["rife-ncnn-vulkan", "-i", in_mp4, "-o", out_mp4, "-n", "60"],
        600,
    )
    return rc == 0 and os.path.isfile(out_mp4)


def _cleanup_intermediate_chunks(chunk_files: list[str]) -> int:
    """Birlesme/yukleme sonrasi ara parca dosyalarini ve /tmp/mert_out onbellegini temizler."""
    removed = 0
    seen: set[str] = set()
    for fp in chunk_files:
        if fp and fp not in seen and os.path.isfile(fp) and "otonom_chunk_" in os.path.basename(fp):
            seen.add(fp)
            try:
                os.remove(fp)
                removed += 1
            except OSError:
                pass
    tmp_dir = "/tmp/mert_out"
    if os.path.isdir(tmp_dir):
        for fn in os.listdir(tmp_dir):
            if fn.startswith("otonom_chunk_") and fn.endswith(".mp4"):
                try:
                    os.remove(os.path.join(tmp_dir, fn))
                    removed += 1
                except OSError:
                    pass
    return removed


def process_job(job: dict, yt_mode: str) -> None:
    global _is_bitis
    _is_bitis = time.time() + IS_SINIRI_SEC
    jid = str(job.get("id", ""))
    konu = str(job.get("konu", "Bilinmeyen konu"))
    metin = is_metinleri(job)
    prompt_text = metin["prompt"]
    sure = int(job.get("sure", 15))
    sahneler = int(job.get("sahneler", 2))
    res = str(job.get("cozunurluk", "720p60"))
    tts = str(job.get("tts", "oto"))
    yayin_turu = str(job.get("yayin_turu", "")).strip().lower()
    py_bin = _pick_python()
    t0 = time.time()

    def asama(yazi: str) -> None:
        bildir({"ilerleme": {"is_id": jid, "baslik": metin["baslik"], "asama": yazi}}, deneme=1)

    asama(f"1/2 Görüntü ve ses üretiliyor ({sure} sn • {res} • Ses: {tts})")

    # Onceki denemede uretilip yuklenemeyen video: yeniden render etmeden yalniz yayinla
    hazir = str(job.get("hazir_video") or "")
    if hazir:
        var = os.path.isfile(hazir)
        _yayinla_ve_bitir(job, metin, yt_mode, hazir if var else None, yayin_turu != "video", True, t0,
                          [] if var else [f"dosya bulunamadı: {hazir}"], asama)
        return

    notes: list[str] = []
    render_ok = True
    # A40 (44 GB) OOM korumasi: Wan 2.1 native 720p uretip --hd60 ile 1080p60'a buyutulur
    gen_res = "720p"
    if yayin_turu in ("short", "video"):
        is_vertical = yayin_turu == "short"
    else:
        is_vertical = any(w in (konu + " " + res).lower() for w in ("short", "dikey", "9:16"))
    if os.path.exists("video/otonom_render.py") or os.path.exists("video/generate.py"):
        # Her zaman 5 sn (121 kare @24fps) guvenli parcalar halinde uret; N > 1 ise ffmpeg concat ile birlestir
        chunk_count = max(1, min(6, (sure + 4) // 5))
        clean_prompt = " ".join(prompt_text.split())
        neg_prompt = "distorted anatomy, warped limbs, unnatural physics, deformed objects, flickering, morphing, glitch, blurry, low quality, jittery motion, extra limbs, floating artifacts"
        gen_env = {
            "HF_HOME": "/workspace/hf",
            "MODELSCOPE_CACHE": "/workspace/cache/modelscope",
            "HF_HUB_OFFLINE": "1",
            "HF_HUB_DISABLE_XET": "1",
            "TRANSFORMERS_OFFLINE": "1",
            "PYTORCH_CUDA_ALLOC_CONF": "expandable_segments:True",
            "MERT_TEACACHE": "1",
            "MERT_WAN_MODEL": os.environ.get("MERT_WAN_MODEL", "Wan-AI/Wan2.2-TI2V-5B-Diffusers"),
        }
        chunk_files: list[str] = []
        render_ok = False
        last_out = ""

        # 1) Oncelik: Tek model yuklemeli in-process uretici (otonom_render.py)
        if os.path.exists("video/otonom_render.py"):
            or_start = time.time()
            or_cmd = [
                py_bin, "video/otonom_render.py",
                "--prompt", clean_prompt,
                "--negative", neg_prompt,
                "--resolution", gen_res,
                "--chunks", str(chunk_count),
                "--frames", "121",
                "--seed", "42",
                "--out-dir", "outputs",
            ]
            if is_vertical:
                or_cmd.append("--dikey")
            rc_or, out_or = _run_step(or_cmd, RENDER_TIMEOUT_SEC, extra_env=gen_env)
            last_out = out_or
            if rc_or != 0:
                notes.append(f"otonom_render rc={rc_or} (1x retry): {out_or[:160]}")
                time.sleep(10)
                rc_or, out_or = _run_step(or_cmd, RENDER_TIMEOUT_SEC, extra_env=gen_env)
                last_out = out_or
            if rc_or == 0:
                found_chunks: dict[str, str] = {}
                for d in ("outputs", "/workspace/Repository/outputs", "/workspace/outputs"):
                    if os.path.isdir(d):
                        for fn in sorted(os.listdir(d)):
                            fp = os.path.join(d, fn)
                            if fn.startswith("otonom_chunk_") and fn.endswith(".mp4") and os.path.getmtime(fp) >= or_start - 1:
                                # Ayni fiziksel dosya birden fazla klasor adayindan (ornegin
                                # "outputs" ve "/workspace/Repository/outputs" ayni dizin)
                                # gelebilir; gercek yol (realpath) anahtari ile tekillestir.
                                found_chunks[os.path.realpath(fp)] = fp
                if found_chunks:
                    chunk_files = sorted(found_chunks.values())
                    render_ok = True
                else:
                    notes.append("otonom_render rc=0 ama chunk bulunamadi, fallback generate.py")
            else:
                notes.append(f"otonom_render retry rc={rc_or} fallback generate.py: {out_or[:160]}")

        # 2) Fallback: Parca basi generate.py
        if not render_ok and os.path.exists("video/generate.py"):
            render_ok = True
            chunk_files = []
            for ci in range(chunk_count):
                c_start = time.time()
                cmd = [
                    py_bin, "video/generate.py",
                    "--prompt", clean_prompt,
                    "--negative", neg_prompt,
                    "--resolution", gen_res,
                    "--frames", "121",
                    "--seed", str(42 + ci),
                ]
                if is_vertical:
                    cmd.append("--dikey")
                rc, out = _run_step(cmd, RENDER_TIMEOUT_SEC, extra_env=gen_env)
                last_out = out
                if rc != 0:
                    render_ok = False
                    notes.append(f"render parca {ci+1}/{chunk_count} rc={rc}: {out[:500]}")
                    break
                c_mp4 = _latest_mp4_path(min_mtime=c_start)
                if c_mp4:
                    chunk_files.append(c_mp4)

        if render_ok and len(chunk_files) > 1:
            from pathlib import Path as _PConcat
            # Guvenlik agi: chunk_files baska bir yoldan (ornegin generate.py fallback'i)
            # yine ayni dosyayi iki kez eklemis olabilir; gercek yol bazinda tekillestir.
            chunk_files = list(dict.fromkeys(
                sorted(chunk_files, key=os.path.realpath)
            ))
            concat_txt = f"/workspace/logs/concat_{jid or int(t0)}.txt"
            os.makedirs("/workspace/logs", exist_ok=True)
            with open(concat_txt, "w", encoding="utf-8") as cf:
                for fp in chunk_files:
                    cf.write(f"file '{fp}'\n")
            merged_mp4 = str(_PConcat(chunk_files[-1]).with_name(f"merged_{jid or int(t0)}.mp4"))
            rc_c, out_c = _run_step(
                ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt, "-c", "copy", merged_mp4],
                300,
            )
            if rc_c != 0:
                # -c copy container/codec uyumsuzlugunda patlayabilir; libx264 ile
                # yeniden kodlayarak otomatik fallback dene (render_ok'u bosa dusurme).
                notes.append(f"concat -c copy rc={rc_c}, re-encode fallback deneniyor: {out_c[:200]}")
                rc_c, out_c = _run_step(
                    [
                        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt,
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-r", "24",
                        "-c:a", "aac", merged_mp4,
                    ],
                    600,
                )
            notes.append(f"render rc=0 ({len(chunk_files)}x5sn) concat rc={rc_c}")
            if rc_c != 0:
                render_ok = False
                notes.append(out_c[:300])
        elif render_ok:
            notes.append(f"render rc=0 (1x5sn): {last_out[:500]}")
    else:
        render_url = os.environ.get("MERT_RENDER_URL", "http://127.0.0.1:8080/generate").strip()
        try:
            res_data = _http_json(
                render_url,
                method="POST",
                payload={
                    "prompt": konu,
                    "duration": sure,
                    "scenes": sahneler,
                    "resolution": res,
                    "tts": tts,
                    "auto_upload": yt_mode == "auto",
                },
            )
            notes.append(f"api: {res_data.get('status') or 'ok'}")
        except Exception as exc:
            notes.append(f"api hata: {exc}")

    if render_ok and "60" in res:
        mp4_60_in = _latest_mp4_path(min_mtime=t0)
        if mp4_60_in:
            cur_fps = _latest_mp4_fps(mp4_60_in)
            if cur_fps is not None and cur_fps < 50:
                from pathlib import Path as _Path60
                _p60 = _Path60(mp4_60_in)
                mp4_60_out = str(_p60.with_name(f"{_p60.stem}_60fps.mp4"))
                if "1080" not in res and _try_rife_60fps(mp4_60_in, mp4_60_out):
                    notes.append("60fps rife OK")
                else:
                    vf_parts = ["fps=60"]
                    if "1080" in res:
                        vf_parts.append("scale=1080:1920:flags=lanczos" if is_vertical else "scale=1920:1080:flags=lanczos")
                    rc_60, _ = _run_ffmpeg_encode(mp4_60_in, ",".join(vf_parts), mp4_60_out, 300)
                    notes.append(f"60fps fix rc={rc_60}")

    if render_ok and "4k" in res.lower():
        mp4_4k_in = _latest_mp4_path(min_mtime=t0)
        if mp4_4k_in:
            from pathlib import Path as _Path
            _p4 = _Path(mp4_4k_in)
            mp4_4k_out = str(_p4.with_name(f"{_p4.stem}_4k.mp4"))
            scale_expr = "scale=2160:3840:flags=lanczos" if is_vertical else "scale=3840:2160:flags=lanczos"
            rc_4k, _ = _run_ffmpeg_encode(mp4_4k_in, scale_expr, mp4_4k_out, 600)
            notes.append(f"4k upscale rc={rc_4k}")

    tts_text = metin["seslendirme"]

    aud_ok = False
    aud_path = ""
    if render_ok:
        mp4_raw = _latest_mp4_path(min_mtime=t0)
        if mp4_raw:
            try:
                import sys as _sys
                if "video" not in _sys.path:
                    _sys.path.insert(0, "video")
                from otonom_audio import mux_mood_audio
                aud_ok, aud_path, aud_info = mux_mood_audio(mp4_raw, tts_text, motor=tts)
                notes.append(f"ses {'OK' if aud_ok else 'ATLANDI'}: {aud_info}")
            except Exception as exc:
                notes.append(f"ses ATLANDI: {type(exc).__name__}: {exc}")

    # Opsiyonel eklentiler: Whisper gomulu Turkce altyazi, filigran ve baslik optimizasyonu
    if render_ok:
        try:
            import sys as _sys_ex
            if "video" not in _sys_ex.path:
                _sys_ex.path.insert(0, "video")
            from otonom_extras import apply_watermark, burn_turkish_subtitles
            _target_mp4 = aud_path if (aud_ok and aud_path) else _latest_mp4_path(min_mtime=t0)
            if _target_mp4 and os.environ.get("MERT_BURNED_SUBS", "1") == "1":
                sub_ok, sub_out, sub_info = burn_turkish_subtitles(_target_mp4)
                notes.append(f"altyazi: {sub_info}")
                if sub_ok:
                    _target_mp4 = sub_out
                    if aud_ok:
                        aud_path = sub_out
            _wm_text = os.environ.get("MERT_WATERMARK", "SessizKazanç").strip()
            if _target_mp4 and _wm_text:
                wm_ok, wm_out, wm_info = apply_watermark(_target_mp4, _wm_text)
                notes.append(f"filigran: {wm_info}")
                if wm_ok and aud_ok:
                    aud_path = wm_out
        except Exception as exc:
            notes.append(f"eklentiler ATLANDI: {type(exc).__name__}: {exc}")

    mp4_path = (aud_path if (aud_ok and aud_path) else _latest_mp4_path(min_mtime=t0)) if render_ok else None
    if _yayinla_ve_bitir(job, metin, yt_mode, mp4_path, is_vertical, aud_ok, t0, notes, asama):
        _cleanup_intermediate_chunks(locals().get("chunk_files", []))


def _yayinla_ve_bitir(job: dict, metin: dict, yt_mode: str, mp4_path: str | None, is_vertical: bool,
                      aud_ok: bool, t0: float, notes: list[str], asama) -> bool:
    """Videoyu YouTube'a yukler ve isi kapatir. Yayina ulasmadiysa False doner; dosyalar o zaman SILINMEZ."""
    jid = str(job.get("id", ""))
    sure = int(job.get("sure", 15))
    res = str(job.get("cozunurluk", "720p60"))
    render_ok = True
    fps = _latest_mp4_fps(mp4_path) if mp4_path else None
    yayin: dict = {}
    if not mp4_path:
        render_ok = False
        engel = "video üretilemedi"
    elif "60" in res and (fps is None or fps < 50):
        engel = f"video {'fps ölçülemedi' if fps is None else f'{fps:.1f} fps'} (60 fps zorunlu)"
    elif not aud_ok:
        engel = "ses eklenemedi (sessiz video yüklenmez)"
    else:
        asama("2/2 YouTube'a yükleniyor")
        yayin = youtube_yayinla(mp4_path, metin, is_vertical, otomatik=yt_mode == "auto")
        engel = yayin["hata"]

    elapsed = round(time.time() - t0, 1)
    try:
        hourly_usd = float(os.environ.get("MERT_GPU_HOURLY_USD", "0.59"))
    except ValueError:
        hourly_usd = 0.59
    est_cost = (elapsed / 3600.0) * hourly_usd
    bal = _fetch_runpod_balance()
    bal_txt = ""
    if bal is not None:
        bal_warn = " ⚠️ DÜŞÜK BAKİYE!" if bal < 2.0 else ""
        bal_txt = f" • Kalan bakiye: ${bal:.2f}{bal_warn}"
    print(f"[daemon] #{jid} notlar: {' | '.join(notes)}")
    ayrinti = " | ".join(notes)[-900:]
    if not render_ok:
        satirlar = [f"❌ ÜRETİM BAŞARISIZ: {metin['baslik']}", ayrinti]
    elif engel:
        satirlar = [f"⚠️ VİDEO HAZIR, YOUTUBE'A YÜKLENEMEDİ: {metin['baslik']}", f"Neden: {engel}", f"Dosya: {os.path.abspath(mp4_path)}", ayrinti]
    elif yt_mode == "auto":
        satirlar = [f"✅ YAYINDA: {metin['baslik']}", yayin["url"]]
    else:
        satirlar = [f"✅ HAZIR, ONAYINI BEKLİYOR: {metin['baslik']}", "YouTube'a gizli yüklendi. İzle, beğenirsen aşağıdan yayınla."]
    satirlar += [f"⚠️ {u}" for u in yayin.get("uyarilar", [])]
    satirlar.append(f"{'📱 Short' if is_vertical else '🖥 Video'} • {sure} sn • {res} • {elapsed / 60:.0f} dk sürdü • ~${est_cost:.2f}{bal_txt}")
    payload = {"id": jid, "message": "\n".join(satirlar)}
    if yayin.get("ok") and yt_mode != "auto":
        payload["yayin"] = {"videoId": yayin["video_id"], "yorum": metin["ilk_yorum"], "baslik": metin["baslik"]}
    if yayin and not yayin["ok"]:
        payload["tekrar"] = {**job, "hazir_video": os.path.abspath(mp4_path)}
    isi_bitir(payload)
    return bool(yayin.get("ok"))


def son_aktivite() -> float:
    """Podda calisan uretim sureci varsa simdiyi, yoksa en son yazilan cikti dosyasinin zamanini dondurur."""
    try:
        out = subprocess.check_output(
            ["pgrep", "-f", "otonom_render.py|generate.py|yayinla.py|download_wan22.py|huggingface-cli|ffmpeg"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        if out:
            return time.time()
    except Exception:
        pass
    en_yeni = 0.0
    for d in ("/workspace/outputs", "/workspace/Repository/outputs", "/workspace/video/outputs", "outputs"):
        for root, _dirs, files in os.walk(d):
            for fn in files:
                try:
                    en_yeni = max(en_yeni, os.path.getmtime(os.path.join(root, fn)))
                except OSError:
                    pass
    return min(en_yeni, time.time())


def main() -> None:
    if not RUNPOD_API_KEY:
        raise SystemExit("RUNPOD_API_KEY ortam degiskeni eksik!")
    son_is = time.time()
    kapanis_denemesi = 0
    threading.Thread(target=_nabiz_dongusu, daemon=True).start()
    while True:
        sinir = IDLE_STOP_SEC
        try:
            data = fetch_queue()
            job = siradaki_is(data.get("queue") or [])
            if job:
                try:
                    process_job(job, str(data.get("yt_upload_mode", "manuel")))
                except Exception as exc:
                    print(f"[daemon] is hatasi: {type(exc).__name__}: {exc}")
                    durum = _durum_oku()
                    kayit = durum.setdefault(str(job.get("id", "")), {})
                    if not kayit.get("bitti"):
                        kayit["hata"] = f"{type(exc).__name__}: {exc}"[:300]
                        _durum_yaz(durum)
                son_is = time.time()
                continue
        except Exception as exc:
            print(f"[daemon] kuyruga ulasilamadi: {type(exc).__name__}: {exc}")
            sinir = max(IDLE_STOP_SEC, ERISIM_YOK_STOP_SEC)
        if os.environ.get("MERT_AUTO_STOP", "1").strip() == "1" and time.time() - max(son_is, son_aktivite()) >= sinir:
            if not kapanis_denemesi:
                bildir({"kapaniyor": True, "message": f"🧹 Kuyruk bitti, pod {sinir} sn boşta kaldı ve kapatılıyor ($0/saat)."}, deneme=1)
            if terminate_self_pod():
                return
            kapanis_denemesi += 1
            if kapanis_denemesi % 10 == 1:  # her dakika degil, 10 dakikada bir uyar
                bildir({"message": "🚨 Pod kendini KAPATAMADI, ücret yazmaya devam ediyor. /podlar ekranından kapat; ben de denemeyi sürdürüyorum."}, deneme=1)
            time.sleep(60)
        time.sleep(POLL_SEC)


if __name__ == "__main__":
    main()
