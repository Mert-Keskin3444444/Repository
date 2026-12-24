"""Bir işi güncel üretim koduyla uçtan uca geçirir; bildirim ve yükleme yok, ara dosyalar silinmez.
  /workspace/envs/video/bin/python uctan_uca.py <depo/video> <is.json> <çıktı klasörü> [çözünürlük]"""
import json, os, shutil, sys, time, types
from pathlib import Path

video, dosya, cik = sys.argv[1], sys.argv[2], Path(sys.argv[3])
cik.mkdir(parents=True, exist_ok=True)
os.environ.update(MERT_OUT_DIR=str(cik), MERT_DIZI_DIR=str(cik / "diziler"))
os.environ.pop("MERT_IS_ID", None)          # Telegram'a ilerleme gitmesin
sys.path.insert(0, video)
import otonom_daemon as d, otonom_uretim as u
from otonom_yayin import is_metinleri

d._is_bitis = time.time() + 3 * 3600
job = json.load(open(dosya)); job = job.get("is", job); m = is_metinleri(job)
u.shutil = types.SimpleNamespace(**vars(shutil))
u.shutil.rmtree = lambda y, **k: None if "ara_" in str(y) else shutil.rmtree(y, **k)
s = u.uret_video(str(job["id"]), m["prompt"], m["seslendirme"], int(job["sure"]), sys.argv[4] if len(sys.argv) > 4 else job["cozunurluk"],
                 str(job.get("tts", "oto")), job.get("yayin_turu") == "short", f"{job.get('konu', '')} {m['baslik']}", d._pick_python(), d._run_step,
                 lambda y: print("[asama]", y, flush=True), anlatici=str(job.get("anlatici") or ""), tarz=str(job.get("tarz") or ""),
                 altyazi=str(job.get("altyazi") or "oto"), kapak=m["kapak"], ara_cekimler=job.get("ara_cekimler"), kurgu=str(job.get("kurgu") or ""))
(cik / "sonuc.json").write_text(json.dumps(s, ensure_ascii=False, indent=1))
print("BITTI", json.dumps(s, ensure_ascii=False), flush=True)
