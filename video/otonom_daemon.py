"""Mert Engine — RunPod VDS Otonom Kuyruk, Render & YouTube Yayin Daemonu.

Cloudflare Worker (/kuyruk_api) uzerinden uret_kuyruk JSON'unu 1'er 1'er ceker,
gercek video/generate.py ile render alir, yt_upload_mode == "auto" ise
video/yayinla.py calistir ile YouTube'a yukler, sonucu Telegram'a bildirir
ve kuyruk bos kaldiginda podu otomatik durdurur ($0/saat).
"""
from __future__ import annotations

import json
import os
import subprocess
import time
import urllib.error
import urllib.request

WORKER_BASE = os.environ.get(
    "MERT_WORKER_URL",
    "https://mert-engine-telegram.itiraf814-ed1.workers.dev",
).rstrip("/")
RUNPOD_API_KEY = os.environ.get("RUNPOD_API_KEY", "").strip()
RUNPOD_POD_ID = os.environ.get("RUNPOD_POD_ID", "").strip()
POLL_SEC = int(os.environ.get("MERT_POLL_SEC", "5"))
IDLE_STOP_SEC = int(os.environ.get("MERT_IDLE_STOP_SEC", "100"))
RENDER_TIMEOUT_SEC = int(os.environ.get("MERT_RENDER_TIMEOUT_SEC", "3600"))


def _http_json(url: str, method: str = "GET", payload: dict | None = None, headers: dict | None = None) -> dict:
    hdrs = {"User-Agent": "MertEngineDaemon/1.0", **(headers or {})}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _pick_python() -> str:
    venv_py = "/workspace/envs/video/bin/python"
    return venv_py if os.path.exists(venv_py) else "python3"


def fetch_queue() -> dict:
    return _http_json(f"{WORKER_BASE}/kuyruk_api", headers={"x-mert-key": RUNPOD_API_KEY})


def notify_done(job_id: str, message: str) -> None:
    _http_json(
        f"{WORKER_BASE}/kuyruk_api/done",
        method="POST",
        payload={"id": job_id, "message": message},
        headers={"x-mert-key": RUNPOD_API_KEY},
    )


def terminate_self_pod() -> None:
    """Pod konteynerini siler (esp5gmxb9r 600 GB ag diskine DOKUNMAZ)."""
    if not RUNPOD_API_KEY or not RUNPOD_POD_ID:
        return
    query = 'mutation($id: String!) { podTerminate(input: { podId: $id }) }'
    _http_json(
        f"https://api.runpod.io/graphql?api_key={RUNPOD_API_KEY}",
        method="POST",
        payload={"query": query, "variables": {"id": RUNPOD_POD_ID}},
    )


def _run_step(cmd: list[str], timeout: int, extra_env: dict[str, str] | None = None) -> tuple[int, str]:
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


def upload_mp4_to_youtube(video_path: str, title: str, description: str) -> tuple[bool, str]:
    """YOUTUBE_REFRESH_TOKEN ile access_token alip mp4'u dogrudan YouTube'a yukler (stdlib)."""
    cid = os.environ.get("YOUTUBE_CLIENT_ID", "").strip()
    csec = os.environ.get("YOUTUBE_CLIENT_SECRET", "").strip()
    rtok = os.environ.get("YOUTUBE_REFRESH_TOKEN", "").strip()
    if not (cid and csec and rtok):
        return False, "YouTube OAuth env eksik"
    if not os.path.isfile(video_path):
        return False, f"Dosya yok: {video_path}"
    try:
        import urllib.parse
        tok_data = urllib.parse.urlencode({
            "client_id": cid,
            "client_secret": csec,
            "refresh_token": rtok,
            "grant_type": "refresh_token",
        }).encode("utf-8")
        req = urllib.request.Request("https://oauth2.googleapis.com/token", data=tok_data, method="POST")
        with urllib.request.urlopen(req, timeout=20) as resp:
            access_token = json.loads(resp.read().decode("utf-8"))["access_token"]

        privacy = os.environ.get("MERT_YT_PRIVACY", "public").strip() or "public"
        tags = ["ai", "yapayzeka", "turkce", "SessizKazanc"]
        if "#shorts" in (description or "").lower():
            tags.insert(0, "shorts")
        meta = json.dumps({
            "snippet": {
                "title": title[:95] or "Mert Engine AI Video",
                "description": description[:4500],
                "tags": tags,
                "categoryId": "24",
                "defaultLanguage": "tr",
                "defaultAudioLanguage": "tr",
            },
            "status": {
                "privacyStatus": privacy,
                "selfDeclaredMadeForKids": False,
            },
        }).encode("utf-8")
        with open(video_path, "rb") as f:
            video_bytes = f.read()

        boundary = "===MertEngineUploadBoundary==="
        body = (
            f"--{boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n".encode("utf-8")
            + meta
            + f"\r\n--{boundary}\r\nContent-Type: video/mp4\r\n\r\n".encode("utf-8")
            + video_bytes
            + f"\r\n--{boundary}--\r\n".encode("utf-8")
        )
        ureq = urllib.request.Request(
            "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=multipart&part=snippet,status",
            data=body,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": f"multipart/related; boundary={boundary}",
            },
            method="POST",
        )
        with urllib.request.urlopen(ureq, timeout=600) as uresp:
            res = json.loads(uresp.read().decode("utf-8"))
        vid = res.get("id", "")
        if vid:
            _extract_and_upload_thumbnail(video_path, vid, access_token, title=title)
            import random as _rnd
            _comment_templates = [
                f"Bu video hosunuza gittiyse begenmeyi ve abone olmayi unutmayin! Bir sonraki videoda ne gormek istersiniz? Yorumlarda yazin! 👇🔥",
                f"Yapay zeka ile sinirlar zorlanmaya devam ediyor! Sizce sonraki video hangi konuda olsun? Fikirlerinizi bekliyorum! 💡👇",
                f"Bu sahneyi nasil buldunuz? Begendiyseniz arkadalarinizla paylasin, bir sonraki videoda gormek istediginiz konuyu yorumlara yazin! 🎬👇",
                f"Her yeni video daha da iyiye gidiyor! Siz de bu yolculugun parcasi olun — abone olun ve bildirim zilini acin! 🔔✨",
            ]
            _post_youtube_first_comment(
                vid,
                access_token,
                _rnd.choice(_comment_templates),
            )
        return (bool(vid), f"https://youtu.be/{vid}" if vid else str(res)[:200])
    except Exception as exc:
        return False, f"{type(exc).__name__}: {exc}"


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


def _post_youtube_first_comment(video_id: str, access_token: str, text: str) -> None:
    """YouTube videosuna etkilesim cekici ilk yorumu atar (scope yoksa sessizce gecer)."""
    try:
        payload = json.dumps({
            "snippet": {
                "videoId": video_id,
                "topLevelComment": {
                    "snippet": {"textOriginal": text[:500]}
                },
            }
        }).encode("utf-8")
        req = urllib.request.Request(
            "https://www.googleapis.com/youtube/v3/commentThreads?part=snippet",
            data=payload,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=20):
            pass
    except Exception:
        pass


def _extract_and_upload_thumbnail(video_path: str, video_id: str, access_token: str, title: str = "") -> None:
    """Videonun ortasindan JPEG kapak karesi cikarip (varsa baslik yazili) YouTube'a yukler."""
    thumb_path = f"{video_path}.thumb.jpg"
    try:
        clean_t = " ".join((title or "").split())[:42].replace("\\", " ").replace("'", "").replace(":", " ").replace("%", "")
        vf_args: list[str] = []
        if clean_t:
            vf_args = [
                "-vf",
                f"drawtext=text='{clean_t}':fontcolor=white:fontsize=54:box=1:boxcolor=black@0.65:boxborderw=16:x=(w-text_w)/2:y=h-text_h-80",
            ]
        rc = subprocess.run(
            ["ffmpeg", "-y", "-ss", "1.5", "-i", video_path, *vf_args, "-frames:v", "1", "-q:v", "2", thumb_path],
            capture_output=True,
            timeout=30,
        ).returncode
        if rc != 0 or not os.path.isfile(thumb_path):
            subprocess.run(
                ["ffmpeg", "-y", "-ss", "1.5", "-i", video_path, "-frames:v", "1", "-q:v", "2", thumb_path],
                capture_output=True,
                timeout=30,
            )
        if not os.path.isfile(thumb_path):
            return
        with open(thumb_path, "rb") as f:
            jpg = f.read()
        req = urllib.request.Request(
            f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={video_id}",
            data=jpg,
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "image/jpeg",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=30) as _:
            pass
    except Exception:
        pass
    finally:
        try:
            if os.path.isfile(thumb_path):
                os.remove(thumb_path)
        except OSError:
            pass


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
    jid = str(job.get("id", ""))
    konu = str(job.get("konu", "Bilinmeyen konu"))
    prompt_text = str(job.get("prompt") or konu).strip()
    sure = int(job.get("sure", 15))
    sahneler = int(job.get("sahneler", 2))
    res = str(job.get("cozunurluk", "720p60"))
    tts = str(job.get("tts", "oto"))
    yayin_turu = str(job.get("yayin_turu", "")).strip().lower()
    py_bin = _pick_python()
    t0 = time.time()

    t0 = time.time()
    notify_done(
        "",
        f"🎬 VDS ÜRETİM BAŞLADI (#{jid})\n"
        f"• Konu: {konu}\n"
        f"• Ayarlar: {sure}sn • {sahneler} sahne • {res} • TTS: {tts}\n"
        f"• Yayın modu: {yt_mode}",
    )

    notes: list[str] = []
    render_ok = True
    # A40 (44 GB) OOM korumasi: Wan 2.1 native 720p uretip --hd60 ile 1080p60'a buyutulur
    gen_res = "720p"
    import re as _re_p
    m_en = _re_p.search(r"(?:İngilizce|Ingilizce|English)[^:\n]*:\s*([^\n]+)", prompt_text, _re_p.IGNORECASE)
    if m_en and len(m_en.group(1).strip()) > 30:
        prompt_text = m_en.group(1).strip()

    if yayin_turu in ("short", "video"):
        is_vertical = yayin_turu == "short"
    else:
        is_vertical = any(w in (konu + " " + res).lower() for w in ("short", "dikey", "9:16"))
    if os.path.exists("video/otonom_render.py") or os.path.exists("video/generate.py"):
        # Her zaman 5 sn (121 kare @24fps) guvenli parcalar halinde uret; N > 1 ise ffmpeg concat ile birlestir
        chunk_count = max(1, min(6, (sure + 4) // 5))
        clean_prompt = " ".join(prompt_text.split())[:2500]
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

    import re as _re
    raw_full_pkg = str(job.get("prompt") or "")
    clean_title = _re.sub(r"^\[[^\]]*\]\s*", "", konu).strip() or konu
    # Groq uretim paketinden baslik cikar (format: "1) BASLIK: ..." veya "BAŞLIK: ...")
    m_title = _re.search(
        r"(?:1\)\s*)?(?:BA[SŞ]LIK|TITLE)[^:\n]*:\s*(.+)",
        raw_full_pkg, _re.IGNORECASE,
    )
    if m_title:
        extracted = m_title.group(1).strip().strip('"').strip("'").strip('"').strip('"')
        extracted = _re.sub(r"\s*#\S+", "", extracted).strip()
        if 8 < len(extracted) < 90:
            clean_title = extracted
    elif len(clean_title) > 80:
        clean_title = clean_title[:77] + "..."
    m_tr_vo = _re.search(r"Vurucu\s+T[uü]rk[cç]e\s+Seslendirme[^:\n]*:\s*[\"“]?([^\"\n”]+)[\"”]?", raw_full_pkg, _re.IGNORECASE)
    if m_tr_vo and len(m_tr_vo.group(1).strip()) > 10:
        tts_text = m_tr_vo.group(1).strip()
    else:
        tts_text = _re.sub(r"[,;:\-\s]+\S{1,3}$", "", clean_title).strip() or clean_title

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
    _extras_pick_title = None
    if render_ok:
        try:
            import sys as _sys_ex
            if "video" not in _sys_ex.path:
                _sys_ex.path.insert(0, "video")
            from otonom_extras import apply_watermark, burn_turkish_subtitles, pick_best_title
            _extras_pick_title = pick_best_title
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

    if yt_mode == "auto":
        mp4_path = aud_path if (aud_ok and aud_path) else _latest_mp4_path(min_mtime=t0)
        fps = _latest_mp4_fps(mp4_path)
        if "60" in res and (fps is None or fps < 50):
            fps_txt = "ölçülemedi" if fps is None else f"{fps:.1f} fps"
            notes.append(f"youtube ENGELLENDİ: video {fps_txt} (60 fps zorunlu)")
        elif not aud_ok:
            notes.append("youtube ENGELLENDİ: ses/müzik eklenemedi (sessiz video yüklenmez)")
        elif render_ok and mp4_path:
            final_title = _extras_pick_title(clean_title) if _extras_pick_title else clean_title
            if is_vertical:
                tags_line = "#shorts #ai #yapayzeka #turkce #sessizkazanc #yapayzekavideosu"
            else:
                tags_line = "#ai #yapayzeka #turkce #sessizkazanc #yapayzekavideosu"
            # Groq paketinden aciklama cikar (format: "2) AÇIKLAMA: ..." veya "5 Hashtag" ile birlikte)
            m_desc = _re.search(
                r"(?:2\)\s*)?(?:A[CÇ]IKLAMA|DESCRIPTION)[^:\n]*:\s*(.+?)(?:\n\s*(?:3\)|TOPLAM|SAHNE)|$)",
                raw_full_pkg, _re.IGNORECASE | _re.DOTALL,
            )
            pkg_desc = ""
            pkg_hashtags = ""
            if m_desc:
                raw_desc = m_desc.group(1).strip().strip('"').strip("'")
                found_tags = _re.findall(r"#\S+", raw_desc)
                if found_tags:
                    pkg_hashtags = " ".join(found_tags)
                pkg_desc = _re.sub(r"\s*#\S+", "", raw_desc).strip()
            topic_summary = pkg_desc if (pkg_desc and len(pkg_desc) > 15) else final_title
            all_tags = f"{pkg_hashtags} {tags_line}".strip() if pkg_hashtags else tags_line
            video_type_label = "Short" if is_vertical else "Video"
            tr_desc = (
                f"{topic_summary}\n\n"
                f"---\n"
                f"Bu {video_type_label.lower()}, SessizKazanc AI Video Motoru ile tamamen yapay zeka kullanilarak uretilmistir.\n\n"
                f"Kalite: {res} | Sure: {sure} sn | Tur: YouTube {video_type_label}\n\n"
                f"Abone ol ve yapay zekanin sinirlarini zorladigimiz yeni videolari kacirma!\n\n"
                f"{all_tags}"
            )
            yt_ok, yt_info = upload_mp4_to_youtube(mp4_path, final_title, tr_desc)
            notes.append(f"youtube {'OK' if yt_ok else 'HATA'}: {yt_info}")
        elif os.path.exists("video/yayinla.py"):
            rc_yt, out_yt = _run_step([py_bin, "video/yayinla.py", "calistir"], 600)
            notes.append(f"youtube rc={rc_yt}: {out_yt[:160]}")

    # Ara parca temizligi (/tmp/mert_out ve otonom_chunk_*.mp4)
    try:
        cleaned = _cleanup_intermediate_chunks(locals().get("chunk_files", []))
        if cleaned:
            notes.append(f"temizlik: {cleaned} ara dosya silindi")
    except Exception:
        pass

    elapsed = round(time.time() - t0, 1)
    try:
        hourly_usd = float(os.environ.get("MERT_GPU_HOURLY_USD", "0.44"))
    except ValueError:
        hourly_usd = 0.44
    est_cost = (elapsed / 3600.0) * hourly_usd
    bal = _fetch_runpod_balance()
    bal_txt = ""
    if bal is not None:
        bal_warn = " ⚠️ DÜŞÜK BAKİYE!" if bal < 2.0 else ""
        bal_txt = f" • Kalan bakiye: ${bal:.2f}{bal_warn}"
    has_yt_err = any(("ENGELLENDİ" in n or "youtube HATA" in n) for n in notes)
    title = (
        "❌ VDS ÜRETİM HATASI" if not render_ok
        else ("⚠️ VDS ÜRETİLDİ (YOUTUBE BEKLEMEDE)" if has_yt_err else "✅ VDS ÜRETİM TAMAMLANDI")
    )
    notify_done(
        jid,
        f"{title} (#{jid})\n"
        f"• Konu: {konu}\n"
        f"• Ayar: {sure}sn • {res} • TTS: {tts}\n"
        f"• Sonuç: {' | '.join(notes)}\n"
        f"• Süre: {elapsed} sn • Tahmini maliyet: ~${est_cost:.3f}{bal_txt} • Yayın modu: {yt_mode}",
    )


def has_live_activity(window_sec: int = 180) -> bool:
    """Pod icinde aktif render/yukleme sureci veya yeni yazilan dosya var mi canli kontrol eder."""
    now = time.time()
    # 1) Calisan video/ffmpeg/youtube surecleri
    try:
        out = subprocess.check_output(
            ["pgrep", "-f", "otonom_render.py|generate.py|yayinla.py|download_wan22.py|huggingface-cli|ffmpeg"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        if out:
            return True
    except Exception:
        pass
    # 2) Son window_sec icinde degisen cikti dosyalari
    for d in ("/workspace/outputs", "/workspace/Repository/outputs", "/workspace/video/outputs", "outputs"):
        if not os.path.isdir(d):
            continue
        try:
            for root, _dirs, files in os.walk(d):
                for fn in files:
                    fp = os.path.join(root, fn)
                    if (now - os.path.getmtime(fp)) < window_sec:
                        return True
        except Exception:
            pass
    return False


def main() -> None:
    if not RUNPOD_API_KEY:
        raise SystemExit("RUNPOD_API_KEY ortam degiskeni eksik!")
    idle_since: float | None = None
    while True:
        try:
            data = fetch_queue()
            queue = data.get("queue") or []
            yt_mode = str(data.get("yt_upload_mode", "auto"))
            if queue or has_live_activity(IDLE_STOP_SEC):
                idle_since = None
                if queue:
                    process_job(queue[0], yt_mode)
            else:
                if idle_since is None:
                    idle_since = time.time()
                elif os.environ.get("MERT_AUTO_STOP", "1").strip() == "1" and (time.time() - idle_since) >= IDLE_STOP_SEC:
                    notify_done("", f"🧹 {IDLE_STOP_SEC} sn boyunca kuyruk boş ve podda aktif üretim/dosya/yükleme yok. Pod otomatik kapatılıp siliniyor (esp5gmxb9r diski güvende).")
                    terminate_self_pod()
                    return
        except urllib.error.HTTPError as exc:
            print(f"[daemon] HTTP {exc.code}: {exc.reason}")
        except Exception as exc:
            print(f"[daemon] hata: {exc}")
        time.sleep(POLL_SEC)


if __name__ == "__main__":
    main()
