"""Mert Engine — RunPod VDS Otonom Kuyruk, Render & YouTube Yayin Daemonu.

Cloudflare Worker (/kuyruk_api) uzerinden uret_kuyruk JSON'unu 1'er 1'er ceker,
render alir ve YouTube'a yukler: yt_upload_mode == "auto" ise herkese acik, degilse
GIZLI (Telegram'daki "Yayinla" butonu herkese acar). Sonucu Telegram'a bildirir
ve kuyruk bos kaldiginda podu otomatik durdurur ($0/saat).
"""
from __future__ import annotations

import base64
import collections
import glob
import hashlib
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arsiv_gonder  # noqa: E402
import otonom_dil  # noqa: E402
import otonom_foto  # noqa: E402
import otonom_inceleme  # noqa: E402
import otonom_kalite  # noqa: E402
import otonom_sesim  # noqa: E402
import otonom_yeniden  # noqa: E402
import paylasim_gonder  # noqa: E402
from otonom_yayin import is_metinleri, youtube_yayinla  # noqa: E402

WORKER_BASE = os.environ.get(
    "MERT_WORKER_URL",
    "https://mert-engine-telegram.itiraf814-ed1.workers.dev",
).rstrip("/")
RUNPOD_API_KEY = os.environ.get("RUNPOD_API_KEY", "").strip()
RUNPOD_POD_ID = os.environ.get("RUNPOD_POD_ID", "").strip()
POLL_SEC = int(os.environ.get("MERT_POLL_SEC", "5"))
IDLE_STOP_SEC = int(os.environ.get("MERT_IDLE_STOP_SEC", "60"))
# Worker'a hic ulasilamiyorsa pod sonsuza dek ucret yazmasin
ERISIM_YOK_STOP_SEC = int(os.environ.get("MERT_ERISIM_YOK_STOP_SEC", "600"))
EN_FAZLA_DENEME = 2
# Takilan render/ffmpeg podu saatlerce acik tutmasin: bir isin toplam sure siniri
IS_SINIRI_SEC = int(os.environ.get("MERT_IS_SINIRI_SEC", "10800"))
SES_ORNEGI_SEC = 1500
KIYAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runpod", "cosmos.py")
KIYAS_SEC = 40 * 60     # telegram/kapanma.js MESGUL_MS bundan uzundur: bot podu ek çizimin ortasında kapatmaz
KIYAS_HABER_SEC = 60    # daha önce koştuysa hemen çıkar: o zaman ne bota ne Mert'e haber gider
NABIZ_SEC = 600
_is_bitis = float("inf")
_yazilamayan: dict = {}      # disk dolu/salt okunurken yazılamayan iş durumları
DURUM_DOSYASI = os.environ.get("MERT_DURUM_DOSYASI", "/workspace/queue/otonom_isler.json")


def _http_json(url: str, method: str = "GET", payload: dict | None = None, headers: dict | None = None, timeout: int = 20) -> dict:
    hdrs = {"User-Agent": "MertEngineDaemon/1.0", **(headers or {})}
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
        hdrs["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        govde = resp.read().decode("utf-8")
    return json.loads(govde) if govde.strip() else {}       # silinen pod için RunPod boş 204 döner


def _pick_python() -> str:
    venv_py = "/workspace/envs/video/bin/python"
    return venv_py if os.path.exists(venv_py) else "python3"


def fetch_queue() -> dict:
    # Oto-Fabrika aciksa Worker bu cagrida senaryo yazar; 20 sn yetmez
    veri = _http_json(f"{WORKER_BASE}/kuyruk_api", headers={"x-mert-key": RUNPOD_API_KEY}, timeout=60)
    if veri.get("yt_jeton"):        # Mert YouTube'u pod açıkken yeniden bağladı: yükleme yeni oturumla yapılır
        os.environ["YOUTUBE_REFRESH_TOKEN"] = str(veri["yt_jeton"])
    os.environ["MERT_KALITE_KAPISI"] = "1" if veri.get("kalite_kapisi") is True else "0"
    os.environ["MERT_OKUNUS"] = json.dumps(veri.get("okunus") or [])        # okuyan ve altyazıyı hizalayan adımlar bunu bilir (runpod/tts.py)
    return veri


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
            durum = json.load(f)
    except (OSError, ValueError):
        durum = {}
    return {**durum, **_yazilamayan}


def _durum_yaz(durum: dict) -> None:
    """Diske yazılamazsa durum bellekte tutulur: exception, YouTube'a yüklenmiş işi baştan ürettirip ikinci kez yükletirdi."""
    gecici = f"{DURUM_DOSYASI}.tmp"
    try:
        os.makedirs(os.path.dirname(DURUM_DOSYASI), exist_ok=True)
        with open(gecici, "w", encoding="utf-8") as f:
            json.dump(dict(list(durum.items())[-200:]), f, ensure_ascii=False)
        os.replace(gecici, DURUM_DOSYASI)
        _yazilamayan.clear()
    except OSError as exc:
        _yazilamayan.update(durum)
        print(f"[daemon] iş durumu diske yazılamadı, bellekte tutuluyor: {exc}", flush=True)


def _bekleyen_is_var() -> bool:
    """Kapanmadan hemen önce kuyruğa son bakış. Bitmiş ama listeden henüz düşmemiş işler sayılmaz."""
    try:
        durum, veri = _durum_oku(), fetch_queue()
        return bool(otonom_sesim.bekleyen_ornekler(veri.get("ses_ornek"))) or any(
            not durum.get(str(j.get("id", "")), {}).get("bitti") for j in veri.get("queue") or [])
    except Exception:
        return False


def isi_bitir(payload: dict) -> None:
    """Isi once diske 'bitti' yazar, sonra bildirir: bildirim dusse bile ayni video tekrar uretilip yuklenmez."""
    durum = _durum_oku()
    durum[payload["id"]] = {"bitti": True, "bildirim": payload}
    _durum_yaz(durum)
    if bildir(payload):
        durum[payload["id"]] = {"bitti": True}
        _durum_yaz(durum)


# Videonun kendisini değiştirmeyen alanlar: yalnız başlığı düzeltilen işin hazır videosu yeniden üretilmez
_VIDEOYU_DEGISTIRMEZ = {"baslik", "aciklama", "etiketler", "ilk_yorum", "istek", "kusurlar", "ai_izi", "tarih", "anlatici_elle"}


def _uretim_izi(job: dict) -> str:
    """İşin videoyu belirleyen alanlarının özeti. Listede olmayan yeni bir alan da sayılır: eski videoyu yeni senaryonun
    başlığıyla yayınlamaktansa yeniden üretmek yeğdir."""
    alanlar = {k: v for k, v in job.items() if k not in _VIDEOYU_DEGISTIRMEZ}
    alanlar["kapak"] = job.get("kapak") or job.get("baslik")        # kapak yazısı yoksa kapağa başlık yazılır
    return hashlib.sha1(json.dumps(alanlar, sort_keys=True).encode()).hexdigest()[:12]


def _yayin_satirlari(baslik: str, url: str, otomatik: bool) -> list[str]:
    if otomatik:
        return [f"✅ YAYINDA: {baslik}", url]
    return [f"✅ HAZIR, ONAYINI BEKLİYOR: {baslik}", "YouTube'a gizli yüklendi. İzle, beğenirsen aşağıdan yayınla."]


def _kod_surumu() -> str:
    """Bu videoyu yapan kodun kısa kimliği: birleşen bir düzeltmenin videoya yetişip yetişmediği buradan okunur."""
    try:
        return subprocess.check_output(["git", "-C", os.path.dirname(os.path.abspath(__file__)), "log", "-1", "--format=%h %cI"], text=True, stderr=subprocess.DEVNULL, timeout=10).strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def _kusur_alani(kusurlar: list[dict]) -> dict:
    """Bitiş bildirimine eklenen kusurlar. kapi: video, Kalite Kapısı açık olduğu için Mert'i bekliyor."""
    return {"kusur": kusurlar, **({"kapi": True} if otonom_kalite.kapi_acik() else {})} if kusurlar else {}


def _yarim_yayini_bitir(job: dict, kayit: dict) -> None:
    """Video YouTube'a ulaşmış ama pod iş kapanmadan durmuş. Yeniden yüklemek kanala aynı videonun ikinci kopyasını koyardı."""
    metin, yayin = is_metinleri(job), kayit["yayin"]
    satirlar = _yayin_satirlari(metin["baslik"], yayin["url"], yayin["otomatik"])
    satirlar.append("⚠️ Pod yüklemenin hemen ardından kapanmış" + (": ilk yorum atılmamış olabilir." if yayin["otomatik"] else "."))
    satirlar.append("📱 Short" if yayin["dikey"] else "🖥 Video")       # bot izleme adresinin türünü buradan okur
    hazir = str(kayit.get("hazir") or "")
    kusurlar = otonom_kalite.oku(hazir)
    isi_bitir({"id": str(job["id"]), "message": "\n".join(satirlar), **_kusur_alani(kusurlar),
               **({} if yayin["otomatik"] else {"yayin": {"videoId": yayin["video_id"], "yorum": metin["ilk_yorum"], "baslik": metin["baslik"]}})})
    kapagi_gonder(hazir, yayin["video_id"], metin["baslik"], yayin["dikey"])
    if not yayin["otomatik"] and otonom_kalite.tutulur(hazir):
        otonom_inceleme.kusuru_gonder(metin, hazir, yayin["dikey"], yayin["video_id"], kusurlar)
    if hazir and _paylasilir(job):
        paylasim_gonder.siraya_koy(job, metin, kayit["hazir"], yayin["dikey"], yayin["video_id"])
        paylasim_gonder.arkada_gonder()


def siradaki_is(queue: list[dict]) -> dict | None:
    """Bitmis isleri kuyruktan dusurur, tekrar tekrar cokeni birakir, uretilecek ilk isi dondurur."""
    durum = _durum_oku()
    for job in queue:
        jid = str(job.get("id", ""))
        kayit = durum.get(jid, {})
        iz = _uretim_izi(job)
        if not kayit.get("bitti") and kayit.get("iz", iz) != iz:
            kayit = {}      # pod kapalıyken senaryo ya da ayar değişmiş: hazır video ve denemeler eski hâline ait
        if kayit.get("bitti"):
            # KV gec tutarli: biten is listede gorunebilir. Ulasmamis bildirim varsa simdi gonder.
            if bildir(kayit.get("bildirim") or {"id": jid, "sessiz": True}, deneme=1):
                durum[jid] = {"bitti": True}
                _durum_yaz(durum)
            continue
        if kayit.get("yayin"):
            _yarim_yayini_bitir(job, kayit)
            durum = _durum_oku()
            continue
        if kayit.get("deneme", 0) >= EN_FAZLA_DENEME:
            hazir = str(kayit.get("hazir") or "")       # video üretilmiş, yalnız yükleme yarım: emek boşa gitmesin
            isi_bitir({"id": jid, "message": f"❌ ÜRETİM BIRAKILDI: {job.get('baslik') or job.get('konu')}\n"
                                             f"{EN_FAZLA_DENEME} denemede de tamamlanamadı: {kayit.get('hata', 'pod yarıda kapandı')}",
                       **({"tekrar": {**job, "hazir_video": hazir}} if os.path.isfile(hazir) else {})})
            durum = _durum_oku()
            continue
        durum[jid] = {**kayit, "iz": iz, "deneme": kayit.get("deneme", 0) + 1, "hata": kayit.get("hata", "pod yarıda kapandı")}
        _durum_yaz(durum)
        return job
    return None


def diskteki_isler() -> list[dict]:
    """Bot kuyruğuna girmeden yalnız yüklenecek hazır videolar: <kuyruk klasörü>/yayin/*.json, işin kendisi + "hazir_video".
    Mert'in kuyruğundan sonra gelirler. Yüklenen işin dosyası .bitti adını alır; adı değişmeseydi ve durum kaydı silinseydi video yine yüklenirdi."""
    durum, isler = _durum_oku(), []
    for yol in sorted(glob.glob(os.path.join(os.path.dirname(DURUM_DOSYASI), "yayin", "*.json"))):
        try:
            with open(yol, encoding="utf-8") as f:
                job = json.load(f)
            kayit = durum.get(str(job["id"]), {})
            if kayit.get("bitti") and not kayit.get("bildirim"):
                os.replace(yol, yol.removesuffix(".json") + ".bitti")
            elif os.path.isfile(job["hazir_video"]):
                isler.append(job)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
            print(f"[daemon] {yol} okunamadı: {type(exc).__name__}: {exc}", flush=True)
    return isler


def _runpod_v2(yol: str, method: str = "GET", payload: dict | None = None) -> dict:
    return _http_json(f"https://api.runpod.io/v2/{yol}", method=method, payload=payload, headers={"Authorization": f"Bearer {RUNPOD_API_KEY}"})


def _runpod_graphql(sorgu: str, **degiskenler) -> dict:
    """RunPod'un eski yolu: 2027 başında kapanacak (docs.runpod.io/sdks/graphql/configurations). v2 yanıt vermezse yedektir."""
    yanit = _http_json(f"https://api.runpod.io/graphql?api_key={RUNPOD_API_KEY}", method="POST", payload={"query": sorgu, "variables": degiskenler})
    if yanit.get("errors"):         # GraphQL hatası HTTP 200 ile gelir
        raise RuntimeError(str(yanit["errors"][0].get("message")))
    return yanit.get("data") or {}


def terminate_self_pod() -> bool:
    """Pod konteynerini siler (esp5gmxb9r ag diskine DOKUNMAZ). Silinemezse durdurmayi dener."""
    if not RUNPOD_API_KEY or not RUNPOD_POD_ID:
        return False
    for eylem, sorgu in (("terminate", "mutation($id: String!) { podTerminate(input: { podId: $id }) }"),
                         ("stop", "mutation($id: String!) { podStop(input: { podId: $id }) { id desiredStatus } }")):
        for ad, iste in (("v2", lambda e=eylem: _runpod_v2(f"pods/{RUNPOD_POD_ID}/action", "POST", {"action": e})),
                         ("graphql", lambda q=sorgu: _runpod_graphql(q, id=RUNPOD_POD_ID))):
            try:
                iste()
                return True
            except Exception as exc:        # adresinde anahtar olan istek hatasının metni günlüğe yazılmaz
                neden = f": {exc}" if type(exc) is RuntimeError else f" {getattr(exc, 'code', '')}"
                print(f"[daemon] pod kapatılamadı ({eylem}, {ad}): {type(exc).__name__}{neden}")
    return False


def _nabiz_dongusu() -> None:
    """Worker'a 'daemon yasiyor' der; nabiz kesilirse Worker podu kendisi durdurur."""
    while True:
        bildir({"nabiz": RUNPOD_POD_ID}, deneme=1)
        time.sleep(NABIZ_SEC)


def islemci_payi(kok: str = "/sys/fs/cgroup") -> int | None:
    """Podun kullanabileceği çekirdek sayısı (yukarı yuvarlanır); sınır yoksa ya da okunamazsa None."""
    def oku(ad: str) -> str:
        with open(os.path.join(kok, ad), encoding="utf-8") as f:
            return f.read()

    for dosyalar in (("cpu.max",), ("cpu/cpu.cfs_quota_us", "cpu/cpu.cfs_period_us")):      # cgroup v2, v1
        try:
            pay, sure = map(int, " ".join(map(oku, dosyalar)).split())
            return -(-pay // sure) if pay > 0 else None
        except (OSError, ValueError):       # v2'de sınır yoksa "max" yazar
            continue
    return None


def _run_step(cmd: list[str], timeout: int, extra_env: dict[str, str] | None = None) -> tuple[int, str]:
    kalan = _is_bitis - time.time()
    if kalan <= 0:
        return 1, f"iş süre sınırı aşıldı ({IS_SINIRI_SEC} sn)"
    timeout = min(timeout, kalan)
    ad = " ".join(os.path.basename(p) for p in cmd[:2])
    t0 = time.time()
    try:
        # Pod 96 çekirdek gösterir ama payı 7,65: torch 96 iş parçacığı açıp kendini kısıtlatıyordu (altyazı hizalama 66 yerine 43 sn)
        pay = islemci_payi()
        env = {**({"OMP_NUM_THREADS": str(pay)} if pay else {}), **os.environ, "PYTHONUNBUFFERED": "1", **(extra_env or {})}
        # Ayri oturum: sure dolunca adimin baslattigi ffmpeg gibi alt surecler de olur. Yalniz ana surec
        # oldurulurse borusunu acik tutan torun daemon'i kilitliyor, pod da kapanmiyordu.
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                text=True, errors="replace", env=env, start_new_session=True)
    except OSError as exc:
        return 1, f"{type(exc).__name__}: {exc}"
    print(f"[adim] {ad} basladi", flush=True)
    son: collections.deque[str] = collections.deque(maxlen=40)
    okuyucu = threading.Thread(target=_ciktiyi_aktar, args=(proc.stdout, son), daemon=True)
    okuyucu.start()
    try:
        rc = proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        rc = 1
        son.append(f"TimeoutExpired: süre sınırı aşıldı ({timeout:.0f} sn), adım durduruldu\n")
    finally:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        proc.wait()
        okuyucu.join(timeout=10)
    print(f"[adim] {ad} bitti: rc={rc}, {time.time() - t0:.0f} sn", flush=True)
    return rc, "".join(son).strip()[-700:] or "ok"


def _ciktiyi_aktar(boru, son: collections.deque) -> None:
    """Adimin ciktisini aninda loga yazar, son satirlarini saklar. Ilerleme cubuklari ("45%|###") atlanir.
    "ILERLEME=yazi" satiri Telegram'daki ilerleme mesajina gider, son satirlara girmez: hata metnini oradan itmesin."""
    for satir in boru:
        if satir.startswith("ILERLEME="):
            if jid := os.environ.get("MERT_IS_ID"):
                bildir({"ilerleme": {"is_id": jid, "baslik": os.environ.get("MERT_IS_BASLIK", ""), "asama": satir[9:].strip()}}, deneme=1)
            continue
        if satir.strip() and "%|" not in satir:
            son.append(satir)
            print(satir, end="", flush=True)


def eski_ara_dosyalari_sil(klasor: str = "/workspace/outputs", gun: float = 7) -> int:
    """Yarida kalmis islerin kayipsiz ara dosyalarini siler; bitmis videolara (otonom_<is>_720p60.mp4) dokunmaz."""
    silinen = 0
    try:
        girdiler = list(os.scandir(klasor))
    except OSError:
        return 0
    for g in girdiler:
        try:
            if time.time() - g.stat(follow_symlinks=False).st_mtime < gun * 86400:
                continue
            if (g.name.startswith("otonom_chunk_") or g.name.endswith("_gunluk.txt.gz")) and g.is_file(follow_symlinks=False):
                os.remove(g.path)
            # Parca listesi yoksa is ilk parcadan once durmustur; adi bizim is kimligimizse (8 harf) o da artiktir
            elif g.is_dir(follow_symlinks=False) and g.name.startswith("ara_") and (
                    os.path.isfile(os.path.join(g.path, "parcalar.json")) or re.fullmatch(r"ara_[0-9a-z]{8}", g.name)):
                shutil.rmtree(g.path)
            else:
                continue
            silinen += 1
        except OSError:
            pass
    return silinen


def _latest_mp4_fps(newest_path: str) -> float | None:
    """Verilen mp4 dosyasinin fps degerini ffprobe ile olcer."""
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


def _dikey_mi(mp4_path: str) -> bool | None:
    """Dosyanin gercek yonu; olculemezse None."""
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", mp4_path],
            text=True, stderr=subprocess.DEVNULL, timeout=15)
        en, boy = (int(x) for x in out.strip().split("x")[:2])
        return boy > en
    except Exception:
        return None


def _fetch_runpod_balance() -> float | None:
    """Kalan bakiye ($); hata olursa None."""
    if not RUNPOD_API_KEY:
        return None
    for oku in (lambda: _runpod_v2("billing/balance")["balanceAmount"],
                lambda: _runpod_graphql("query { myself { clientBalance } }")["myself"]["clientBalance"]):
        try:
            return float(oku())
        except Exception:
            continue
    return None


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


def process_job(job: dict, yt_mode: str, diller: list[str] | tuple = ()) -> None:
    """diller: yayından sonra videonun bu dillerdeki sürümü de yapılır (otonom_dil.py)."""
    global _is_bitis
    _is_bitis = time.time() + IS_SINIRI_SEC
    jid = str(job.get("id", ""))
    konu = str(job.get("konu", "Bilinmeyen konu"))
    metin = is_metinleri(job)
    sure = int(job.get("sure", 15))
    res = str(job.get("cozunurluk", "720p60"))
    tts = str(job.get("tts", "oto"))
    yayin_turu = str(job.get("yayin_turu", "")).strip().lower()
    py_bin = _pick_python()
    t0 = time.time()

    def asama(yazi: str) -> None:
        bildir({"ilerleme": {"is_id": jid, "baslik": metin["baslik"], "asama": yazi}}, deneme=1)

    kaynaklar, film_notlari, short_mu = [], [], yayin_turu != "video"
    if job.get("bolumler"):
        import otonom_film

        kaynaklar = otonom_film.bolumleri_bul(job["bolumler"], film_notlari)
        toplam = sum(k["sure"] for k in kaynaklar)
        short_mu = short_mu and 0 < toplam <= otonom_film.SHORT_SN
        sure = round(toplam) or sure
        job = {**job, "sure": sure}
        metin["aciklama"] = "\n\n".join(x for x in (metin["aciklama"], otonom_film.bolum_listesi(kaynaklar)) if x)
        asama(f"1/2 {len(kaynaklar)} bölüm tek filmde birleştiriliyor")
    elif not job.get("yeniden"):
        asama(f"1/2 Görüntü ve ses üretiliyor ({sure} sn • {res} • Ses: {tts})")

    # Onceki denemede uretilip yuklenemeyen video: yeniden render etmeden yalniz yayinla
    hazir = str(job.get("hazir_video") or "")
    hazir = "" if hazir.startswith(otonom_yeniden.ISARET) else hazir
    yarim = str(_durum_oku().get(jid, {}).get("hazir") or "")       # pod yükleme sırasında kapanmışsa
    if not hazir and os.path.isfile(yarim):
        hazir = yarim
    if hazir:
        var = os.path.isfile(hazir)
        _yayinla_ve_bitir(job, metin, yt_mode, hazir if var else None, short_mu, True, t0,
                          [] if var else [f"dosya bulunamadı: {hazir}"], asama)
        return

    if (job.get("yeniden") or {}).get("diller"):
        _sonradan_dil(job, metin, short_mu, asama)
        return
    if job.get("yeniden"):
        _cizmeden_duzelt(job, metin, short_mu, t0, asama, diller)
        return

    if job.get("bolumler"):
        yol = otonom_film.film_yap(jid, kaynaklar, yayin_turu != "video", _run_step, film_notlari)
        _yayinla_ve_bitir(job, metin, yt_mode, yol, short_mu, True, t0, film_notlari, asama)
        return

    if yayin_turu in ("short", "video"):
        is_vertical = yayin_turu == "short"
    else:
        is_vertical = any(w in (konu + " " + res).lower() for w in ("short", "dikey", "9:16"))

    os.environ["MERT_IS_ID"], os.environ["MERT_IS_BASLIK"] = jid, metin["baslik"]   # render ilerlemeyi kendisi bildirir
    os.environ["MERT_IS_BITIS"] = str(_is_bitis)        # yeniden büyütme işin süre sınırını aşmasın
    from otonom_uretim import uret_video

    secim = job.get("secim") or {}          # etkileşimli dizi de dizidir: bölümleri aynı kahraman görselinden çizilir
    dizi = {"id": f"secim_{secim['seri']}", "bolum": secim.get("bolum")} if secim.get("seri") else None
    kendi_ses, ses_uyarisi = otonom_sesim.kayit_al(job.get("anlatici_kayit"))
    foto, foto_uyarisi = otonom_foto.foto_al(job.get("foto"))
    muzik_dosya, muzik_uyarisi = otonom_sesim.muzik_al(job)
    kurgu = None
    try:
        sonuc = uret_video(jid, metin["prompt"], metin["seslendirme"], sure, res, tts, is_vertical,
                           f"{konu} {metin['baslik']}", py_bin, _run_step, asama,
                           anlatici=str(job.get("anlatici") or ""), tarz=str(job.get("tarz") or ""),
                           altyazi=str(job.get("altyazi") or "oto"), kapak=metin["kapak"], dizi=job.get("dizi") or dizi,
                           ara_cekimler=job.get("ara_cekimler"), kurgu=str(job.get("kurgu") or ""), konusanlar=job.get("konusanlar"), imza=job.get("imza"),
                           anlatici_cins=str(job.get("anlatici_cins") or ""), anlatici_kayit=kendi_ses, foto=foto, muzik=str(job.get("muzik") or ""), muzik_dosya=muzik_dosya,
                           kurgu_kalsin=True, abone=job.get("abone") is True, yorum=str(job.get("yorum") or ""),
                           basta=(job.get("sonu_basta") or "") if not secim else "")
        kurgu = sonuc.get("kurgu")
        sonuc["notlar"] += [x for x in (ses_uyarisi, foto_uyarisi, muzik_uyarisi) if x]
        if video_id := _yayinla_ve_bitir(job, metin, yt_mode, sonuc["yol"], is_vertical, sonuc["ses_ok"], t0, sonuc["notlar"], asama):
            arsiv_gonder.sesleri_sakla(sonuc["yol"], sonuc["parcalar"])
            otonom_inceleme.kahramani_gonder(job, sonuc.get("kahraman"))
            if kurgu:
                arsiv_gonder.kareleri_sakla(sonuc["yol"], kurgu.klasor)
                _oteki_diller(otonom_dil.istenen(diller, job), job, metin, kurgu, is_vertical, video_id, kendi_ses)
            if sakli := otonom_yeniden.sakla(jid, kurgu, sonuc.get("okuma")):
                bildir({"sakli": sakli, "sessiz": True}, deneme=2)          # bot yalnız bunlarda "Çizmeden Düzelt" düğmesini gösterir
            _cleanup_intermediate_chunks(sonuc["parcalar"])
    finally:
        otonom_sesim.sil(kendi_ses)
        otonom_foto.sil(foto)
        otonom_sesim.klasoru_sil(muzik_dosya)
        otonom_dil.sil(kurgu)


def _oteki_diller(surumler: list[str], job: dict, metin: dict, kurgu, dikey: bool, video_id: str, kendi_ses) -> None:
    global _is_bitis
    if surumler:
        _is_bitis = min(_is_bitis, time.time() + otonom_dil.sinir(len(surumler)))
        otonom_dil.surumleri_yap(surumler, job, metin, kurgu, dikey, video_id, kendi_ses, _run_step, _is_bitis)


def _cizmeden_duzelt(job: dict, metin: dict, dikey: bool, t0: float, asama, diller: list[str] | tuple = ()) -> None:
    """Biten videonun sesi, altyazısı ya da kapağı değişir, görüntüsü yeniden çizilmez; istenirse yalnız bir sahnesi çizilir (otonom_yeniden.py)."""
    istek, notlar, yol, kurgu = job["yeniden"], [], None, None
    if istek.get("sahne"):
        os.environ.update(MERT_IS_ID=str(job["id"]), MERT_IS_BASLIK=metin["baslik"], MERT_IS_BITIS=str(_is_bitis))
        asama(f"1/2 Görüntü: yalnız {istek['sahne']}. sahne yeniden çiziliyor")
    else:
        asama("1/2 Son kurgu yapılıyor, görüntü yeniden çizilmiyor")
    yayindaki = str(istek.get("kapak") or "")
    kendi_ses, uyari = otonom_sesim.kayit_al(job.get("anlatici_kayit") if istek.get("ses") or istek.get("ton") else None)
    muzik_dosya, muzik_uyarisi = ("", "") if yayindaki else otonom_sesim.muzik_al(job)
    try:
        try:
            if istek.get("muzik") and muzik_uyarisi:
                raise RuntimeError(muzik_uyarisi.removeprefix("UYARI: ").replace(", hazır müzik çaldı", ""))
            yol, kurgu, okuma = otonom_yeniden.kur(job, metin, kendi_ses, _run_step, notlar, muzik_dosya)
            notlar += [x for x in (muzik_uyarisi,) if x]
        except Exception as exc:        # ikinci deneme aynı yere varır, pod boşuna çalışmasın: iş nedeniyle kapanır
            neden = str(exc) if type(exc) is RuntimeError else f"{type(exc).__name__}: {exc}"[:200]
            if uyari:
                neden = uyari.removeprefix("UYARI: ").replace(", hazır anlatıcı okudu", "")
            notlar = [neden, *notlar[-1:], "Eski video olduğu gibi duruyor."]
        print(f"[yeniden] #{job['id']}: {' | '.join(notlar) or 'yalnız kapak'}", flush=True)
        if yol and yayindaki:           # yeni video yok: YouTube'daki videoya kapağını bot takar
            isi_bitir({"id": str(job["id"]), "sessiz": True})
            kapagi_gonder(yol, yayindaki, metin["baslik"], True)
        else:
            yuklenen = _yayinla_ve_bitir(job, metin, "manuel", yol, dikey, True, t0, notlar, asama)
            if yuklenen and _paylasilir(job) and (surumler := otonom_dil.istenen(diller, job)):     # öteki dildeki hesaplara da ilk kez bu gider
                if not kendi_ses:       # sözü değişmeyenin kaydı baştan istenmedi
                    kendi_ses, _ = otonom_sesim.kayit_al(job.get("anlatici_kayit"))
                _oteki_diller(surumler, job, metin, kurgu, dikey, yuklenen, kendi_ses)
            if yuklenen and istek.get("sahne") and (sakli := otonom_yeniden.sakla(str(job["id"]), kurgu, okuma)):
                bildir({"sakli": sakli, "sessiz": True}, deneme=2)
    finally:
        otonom_sesim.sil(kendi_ses)
        otonom_sesim.klasoru_sil(muzik_dosya)
        shutil.rmtree(otonom_yeniden.calisma(job), ignore_errors=True)


def _sonradan_dil(job: dict, metin: dict, dikey: bool, asama) -> None:
    """Biten video, görüntüsü yeniden çizilmeden öteki dillerde de yapılır (otonom_dil.py). Sonucu bota her dil için ayrı yazılır."""
    global _is_bitis
    diller = otonom_dil.istenen(job["yeniden"]["diller"], job)
    asama(f"1/2 {' ve '.join(otonom_dil.DILLER[d] for d in diller)} sürüm yapılıyor, görüntü yeniden çizilmiyor")
    _is_bitis = min(_is_bitis, time.time() + otonom_dil.sinir(len(diller)))
    kendi_ses, ses_uyarisi = otonom_sesim.kayit_al(job.get("anlatici_kayit"))
    muzik_dosya, muzik_uyarisi = otonom_sesim.muzik_al(job)
    if uyarilar := " | ".join(filter(None, (ses_uyarisi, muzik_uyarisi))):
        print(f"[dil] #{job['id']}: {uyarilar}", flush=True)
    try:
        otonom_dil.sonradan_yap(diller, job, metin, dikey, kendi_ses, _run_step, _is_bitis, muzik_dosya)
    finally:
        otonom_sesim.sil(kendi_ses)
        otonom_sesim.klasoru_sil(muzik_dosya)
        shutil.rmtree(otonom_yeniden.calisma(job), ignore_errors=True)
        isi_bitir({"id": str(job["id"]), "sessiz": True})


def _paylasilir(job: dict) -> bool:
    """Çizmeden düzeltilen videonun ilk hâli öteki hesaplarda zaten çıktıysa ikincisi gitmez (kararı bot yazar)."""
    return (job.get("yeniden") or {}).get("paylas", True)


def ses_ornegi(istek: dict) -> None:
    global _is_bitis
    _is_bitis = time.time() + SES_ORNEGI_SEC
    otonom_sesim.ornek_yap(istek, _run_step)


def kapagi_gonder(mp4_path: str, video_id: str, baslik: str, dikey: bool) -> None:
    """Kapağı bota yollar: Mert Telegram'da görür. YouTube, Short'un kapağını video işlenmeden önce kabul etmeyebilir; bunu
    pod açık bekleyerek değil, bot sonradan yapar."""
    def oku(ek: str) -> str:
        try:
            with open(f"{mp4_path}.{ek}.jpg", "rb") as f:
                return base64.b64encode(f.read()).decode()
        except OSError:
            return ""

    jpg, pano, oteki = oku("kapak"), oku("kapaklar"), [x for x in (oku("kapak2"), oku("kapak3")) if x]
    if jpg:     # pano: numaralı kapaklar tek resimde; Mert birini seçerse bot onu takar
        bildir({"kapak": {"videoId": video_id, "baslik": baslik, "short": dikey, "jpg": jpg, **({"pano": pano, "oteki": oteki} if pano and oteki else {})}}, deneme=2)


def _yayin_modu(bastaki: str) -> str:
    """Üretim bir saate yakın sürer: Mert bu arada yayın modunu değiştirdiyse son seçimi geçerlidir. Okunamazsa işin başındaki."""
    try:
        return str(fetch_queue().get("yt_upload_mode") or bastaki)
    except Exception as exc:
        print(f"[daemon] yayın modu yeniden okunamadı, işin başındaki geçerli ({bastaki}): {type(exc).__name__}", flush=True)
        return bastaki


def _yayinla_ve_bitir(job: dict, metin: dict, yt_mode: str, mp4_path: str | None, is_vertical: bool,
                      aud_ok: bool, t0: float, notes: list[str], asama) -> str:
    """Videoyu YouTube'a yukler ve isi kapatir; videonun kimligini doner. Yayina ulasmadiysa bos doner, dosyalar o zaman SILINMEZ."""
    jid = str(job.get("id", ""))
    sure = int(job.get("sure", 15))
    res = str(job.get("cozunurluk", "720p60"))
    render_ok = True
    fps = _latest_mp4_fps(mp4_path) if mp4_path else None
    yayin: dict = {}
    kusurlar: list[dict] = []
    if not mp4_path:
        render_ok = False
        engel = "video üretilemedi"
    elif "60" in res and (fps is None or fps < 50):
        engel = f"video {'fps ölçülemedi' if fps is None else f'{fps:.1f} fps'} (60 fps zorunlu)"
    elif (yon := _dikey_mi(mp4_path)) is not None and job.get("yayin_turu") in ("short", "video") and yon != (job["yayin_turu"] == "short"):
        engel = f"biçim yanlış: {'yatay video' if yon is False else 'dikey Short'} çıktı, {'dikey Short' if yon is False else 'yatay video'} seçilmişti"
    elif not aud_ok:
        engel = "ses eklenemedi (sessiz video yüklenmez)"
    else:
        asama("2/2 YouTube'a yükleniyor")
        durum = _durum_oku()
        durum[jid] = {**durum.get(jid, {}), "hazir": os.path.abspath(mp4_path)}
        _durum_yaz(durum)
        # yayin_ani: Mert bu videoya saat verdi. Gizli yüklenir, saatinde bot açar. yeniden: düzeltilmiş ikinci videoyu herkese yalnız Mert açar.
        yt_mode = "manuel" if job.get("yayin_ani") or job.get("yeniden") else _yayin_modu(yt_mode)
        kusurlar = otonom_kalite.bul(job, metin, mp4_path, notes)
        if yt_mode == "auto" and kusurlar and otonom_kalite.kapi_acik():
            yt_mode = "manuel"          # Kalite Kapısı: kusurlu video gizli yüklenir, herkese yalnız Mert açar

        def yuklendi(video_id: str, url: str) -> None:
            durum = _durum_oku()
            durum[jid] = {**durum.get(jid, {}), "yayin": {"video_id": video_id, "url": url, "otomatik": yt_mode == "auto", "dikey": is_vertical}}
            _durum_yaz(durum)

        yayin = youtube_yayinla(mp4_path, metin, is_vertical, otomatik=yt_mode == "auto", yuklendi=yuklendi)
        engel = yayin["hata"]

    elapsed = round(time.time() - t0, 1)
    try:
        hourly_usd = float(os.environ.get("MERT_GPU_HOURLY_USD", "4.39"))
    except ValueError:
        hourly_usd = 4.39
    est_cost = (elapsed / 3600.0) * hourly_usd
    bal = _fetch_runpod_balance()
    bal_txt = ""
    if bal is not None:
        bal_warn = " ⚠️ DÜŞÜK BAKİYE!" if bal < 2.0 else ""
        bal_txt = f" • Kalan bakiye: ${bal:.2f}{bal_warn}"
    print(f"[daemon] #{jid} notlar: {' | '.join(notes)}")
    ayrinti = " | ".join(notes)[-900:]
    if mp4_path:
        arsiv_gonder.not_birak(mp4_path, {"is": jid, "surum": _kod_surumu(), "baslik": metin["baslik"], "prompt": metin["prompt"],
                                          "seslendirme": metin["seslendirme"], "notlar": notes, "engel": engel,
                                          "youtube": yayin.get("url"),
                                          # Senaryo incelemesi: hangi kural tutmadı, düzeltme turları yetişti mi; ara planda ne istendi
                                          **{k: job[k] for k in ("konu", "tarz", "kapak", "kusurlar", "ai_izi", "ara_cekimler", "kurgu") if job.get(k)}})
    if not render_ok:
        satirlar = [f"❌ ÜRETİM BAŞARISIZ: {metin['baslik']}", ayrinti]
    elif engel:
        satirlar = [f"⚠️ VİDEO HAZIR, YOUTUBE'A YÜKLENEMEDİ: {metin['baslik']}", f"Neden: {engel}", f"Dosya: {os.path.abspath(mp4_path)}", ayrinti]
    else:
        satirlar = _yayin_satirlari(metin["baslik"], yayin["url"], yt_mode == "auto")
    # Eksik bölümle yayınlanan filmde "YAYINDA" mesajı bunu söylemiyordu
    satirlar += [f"⚠️ {u}" for u in [*yayin.get("uyarilar", []), *(n for n in notes if yayin.get("ok") and n.startswith("bölüm atlandı"))]]
    if os.environ.get("MERT_KOD_ESKI"):         # start_otonom.sh: GitHub'a ulaşılamadı
        satirlar.append("⚠️ Kod güncellenemedi, video podda duran eski sürümle yapıldı")
    satirlar.append(f"{'📱 Short' if is_vertical else '🖥 Video'} • {sure} sn • {res} • {elapsed / 60:.0f} dk sürdü • ~${est_cost:.2f}{bal_txt}")
    payload = {"id": jid, "message": "\n".join(satirlar), **_kusur_alani(kusurlar)}
    if yayin.get("ok") and yt_mode != "auto":
        payload["yayin"] = {"videoId": yayin["video_id"], "yorum": metin["ilk_yorum"], "baslik": metin["baslik"]}
    if yayin and not yayin["ok"]:
        payload["tekrar"] = {**job, "hazir_video": os.path.abspath(mp4_path)}
    isi_bitir(payload)
    if yayin.get("ok"):
        kapagi_gonder(mp4_path, yayin["video_id"], metin["baslik"], is_vertical)
        if payload.get("kapi"):
            otonom_inceleme.kusuru_gonder(metin, mp4_path, is_vertical, yayin["video_id"], kusurlar)
    if mp4_path and not job.get("yeniden"):     # aynı görüntünün kusuru iki kez sayılmasın
        otonom_inceleme.gonder(job, metin, mp4_path, is_vertical, str(yayin.get("video_id") or ""), notes)
    if yayin and _paylasilir(job):      # YouTube almasa da video sağlam: öteki hesaplara gider
        paylasim_gonder.siraya_koy(job, metin, mp4_path, is_vertical, str(yayin.get("video_id") or ""))
        paylasim_gonder.arkada_gonder()
    return str(yayin["video_id"]) if yayin.get("ok") else ""


def _motor_kiyasi(jid: str) -> None:
    """Denemenin videosu yayına ve arşive gittikten sonra yeni video motorunun işi koşar (runpod/cosmos.py: ağırlıkları bir kez iner,
    yarım kalan sonraki denemede sürer). Kuyruğa iş düştüğü an ve süre dolunca kesilir: Mert'in videosu onu beklemez, pod da onun yüzünden açık kalmaz."""
    if not os.path.isfile(KIYAS):
        return
    os.environ.pop("MERT_IS_ID", None)      # biten işin adıyla ilerleme gitmesin: bot onu yeniden "üretiliyor" sayardı
    t0, neden, soylendi = time.time(), "süre doldu", False
    try:
        proc = subprocess.Popen([sys.executable, KIYAS, jid], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                text=True, errors="replace", env={**os.environ, "PYTHONUNBUFFERED": "1"}, start_new_session=True)
    except OSError as exc:
        print(f"[kiyas] başlamadı: {type(exc).__name__}", flush=True)
        return
    okuyucu = threading.Thread(target=_ciktiyi_aktar, args=(proc.stdout, collections.deque(maxlen=1)), daemon=True)
    okuyucu.start()
    try:
        while time.time() - t0 < KIYAS_SEC:
            try:
                neden = f"bitti, rc={proc.wait(timeout=POLL_SEC)}"
                break
            except subprocess.TimeoutExpired:
                if _bekleyen_is_var():
                    neden = "kuyruğa iş geldi"
                    break
                if not soylendi and time.time() - t0 >= KIYAS_HABER_SEC:
                    soylendi = True
                    bildir({"nabiz": f"mesgul_{RUNPOD_POD_ID}"}, deneme=2)
                    bildir({"message": f"🔬 Deneme videosu bitti. Pod yeni video motorunu bir kez indiriyor, en çok {KIYAS_SEC // 60} dakika sürer, sonra kapanır. "
                                       "Üret'e basarsan bunu bırakıp senin videona geçer."}, deneme=1)
    finally:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):
            pass
        proc.wait()
        okuyucu.join(timeout=10)
    print(f"[kiyas] #{jid}: {neden}, {time.time() - t0:.0f} sn", flush=True)
    arsiv_gonder.gunluk_birak(jid)      # günlük kıyasın satırlarıyla bir daha gider


def son_aktivite() -> float:
    """Podda calisan uretim sureci varsa simdiyi, yoksa en son yazilan cikti dosyasinin zamanini dondurur."""
    try:
        out = subprocess.check_output(
            ["pgrep", "-f", "otonom_render.py|otonom_kandinsky.py|otonom_tts.py|rife_interp.py|hd60.py|generate.py|yayinla.py|download_wan22.py|huggingface-cli|ffmpeg"],
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
        if out:
            return time.time()
    except Exception:
        pass
    en_yeni, simdi = 0.0, time.time()
    for d in ("/workspace/outputs", "/workspace/Repository/outputs", "/workspace/video/outputs", "outputs"):
        for root, _dirs, files in os.walk(d):
            for fn in files:
                try:
                    zaman = os.path.getmtime(os.path.join(root, fn))
                    if zaman <= simdi + 60:  # saati ileri kalmis dosya podu sonsuza dek acik tutmasin
                        en_yeni = max(en_yeni, zaman)
                except OSError:
                    pass
    return min(en_yeni, time.time())


def main() -> None:
    if not RUNPOD_API_KEY:
        raise SystemExit("RUNPOD_API_KEY ortam degiskeni eksik!")
    son_is = time.time()
    kapanis_denemesi = 0
    kiyas = ""      # son iş denemeyse onun kimliği
    print(f"[daemon] basladi: pod {RUNPOD_POD_ID or '?'}, bosta {IDLE_STOP_SEC} sn sonra kapanir", flush=True)
    silinen = eski_ara_dosyalari_sil()
    if silinen:
        print(f"[daemon] 7 gunden eski {silinen} ara dosya silindi", flush=True)
    otonom_yeniden.temizle()
    arsiv_gonder.yarim_gunlugu_birak()
    threading.Thread(target=_nabiz_dongusu, daemon=True).start()
    bosta = IDLE_STOP_SEC
    paylasim_gonder.arkada_gonder()         # önceki açılışta yarım kalan kopyalar
    while True:
        sinir = bosta
        try:
            data = fetch_queue()
            sinir = bosta = int(data.get("bosta_sn") or IDLE_STOP_SEC)      # Mert'in bottan yazdığı süre
            for istek in otonom_sesim.bekleyen_ornekler(data.get("ses_ornek")):       # Mert botta "Klonu Dene"ye bastı
                ses_ornegi(istek)
                son_is = time.time()
            job = siradaki_is([*(data.get("queue") or []), *diskteki_isler()])
            if job:
                print(f"[daemon] is basladi: #{job.get('id')} {job.get('baslik') or job.get('konu')}", flush=True)
                os.environ["MERT_DENEME"] = "1" if job.get("deneme") else ""
                try:
                    process_job(job, str(data.get("yt_upload_mode", "manuel")), data.get("diller") or [data.get("dil")])
                except Exception as exc:
                    print(f"[daemon] is hatasi: {type(exc).__name__}: {exc}")
                    durum = _durum_oku()
                    kayit = durum.setdefault(str(job.get("id", "")), {})
                    if not kayit.get("bitti"):
                        kayit["hata"] = f"{type(exc).__name__}: {exc}"[:300]
                        _durum_yaz(durum)
                arsiv_gonder.gunluk_birak(str(job.get("id", "")))
                kiyas = str(job.get("id", "")) if job.get("deneme") else ""
                son_is = time.time()
                continue
            arsiv_gonder.bekleyenleri_gonder()      # kuyruk boş: üretim ve yayın bitti, boşta sayacı bundan etkilenmez
            if kiyas:
                jid, kiyas = kiyas, ""
                _motor_kiyasi(jid)
                continue        # önce kuyruğa bakılır, çıkan dosyalar sonra arşive gider
        except Exception as exc:
            print(f"[daemon] kuyruga ulasilamadi: {type(exc).__name__}: {exc}")
            sinir = max(bosta, ERISIM_YOK_STOP_SEC)
        if os.environ.get("MERT_AUTO_STOP", "1").strip() == "1" and time.time() - max(son_is, son_aktivite()) >= sinir:
            # Arşiv gönderimi dakikalar sürebilir; o arada gelen iş kapanan podda kalmasın
            if sinir == bosta and _bekleyen_is_var():
                time.sleep(POLL_SEC)
                continue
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
