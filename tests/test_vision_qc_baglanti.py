"""Görsel QC (2. katman) üretim akışına bağlı: Wan üretimi sonrası, büyütmeden (ESRGAN/SeedVR2) önce.

- QC re-roll derse farklı seed ile yeniden üretilir; MERT_VISION_MAX_DENEME (varsayılan 4: ilk üretim + 3 re-roll) aşılmaz.
- QC hatası/istisnası üretimi asla durdurmaz.
- Büyütme yalnız QC'den çıkan klibe uygulanır (kaynakta sıra).
"""
import asyncio
import re
import sys
from pathlib import Path

import pytest

pytest.importorskip("torch")
pytest.importorskip("PIL")

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"


@pytest.fixture
def sm(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui", "qc_kapisi"):
        sys.modules.pop(m, None)
    import server_main
    return server_main


class _Req:
    lora_path = None
    lora_scale = 1.0
    reference_image_b64 = None
    resolution = "4k"


def _kur(sm, monkeypatch, tmp_path, sonuclar):
    """Üretim/birleştirme sahte; vision QC sırayla `sonuclar` döner."""
    cagri = {"seed": [], "uid": [], "qc_prompt": []}

    def uret(prompt, neg, w, h, f, n, steps, g, seed, ts, uid, job, *a, **k):
        cagri["seed"].append(seed); cagri["uid"].append(uid); cagri.setdefault("fps", []).append(k.get("dst_fps"))
        return [f"klip_{uid}"], []

    def birlestir(klipler, ara, path, dur, ts, uid, res):
        Path(path).write_bytes(b"x")
        return path

    it = iter(sonuclar)

    def qc(path, prompt):
        cagri["qc_prompt"].append(prompt)
        return next(it)

    monkeypatch.setattr(sm.workers, "_generate_clips_worker", uret)
    monkeypatch.setattr(sm.workers, "_concat_and_postprocess_worker", birlestir)
    monkeypatch.setattr(sm.workers, "_vision_qc_worker", qc)
    return cagri


def _calistir(sm, tmp_path, job):
    async def _k():
        sm.state._GPU_LOCK = asyncio.Lock()  # lifespan'da kurulur; testte elle
        return await sm._uret_birlestir_vision(
            "a red car", "neg", 1280, 720, 81, 1, 4, 1.0, 42, "ts", "u1", job, _Req(),
            str(tmp_path / "v.mp4"), 5.0, "test")
    return asyncio.run(_k())


KALDI = {"pass": False, "reroll": True, "errors": ["blurry"]}
GECTI = {"pass": True, "reroll": False, "errors": []}


def test_gecerse_tek_uretim(sm, monkeypatch, tmp_path):
    c = _kur(sm, monkeypatch, tmp_path, [GECTI])
    job = {}
    path, v = _calistir(sm, tmp_path, job)
    assert c["seed"] == [42] and v["pass"]
    assert job["vision_qc"]["deneme"] == 1 and job["vision_qc"]["pass"]
    assert c["qc_prompt"] == ["a red car"]


def test_reroll_farkli_seed_ile_yeniden_uretir(sm, monkeypatch, tmp_path):
    monkeypatch.delenv("MERT_VISION_MAX_DENEME", raising=False)
    c = _kur(sm, monkeypatch, tmp_path, [KALDI, GECTI])
    job = {}
    path, v = _calistir(sm, tmp_path, job)
    assert c["seed"] == [42, 42 + sm.workers.REROLL_SEED_ADIMI]
    assert c["uid"][0] != c["uid"][1]  # ara dosyalar çakışmasın
    assert v["pass"] and job["vision_qc"]["deneme"] == 2
    assert Path(path).exists()


def test_deneme_siniri_asilmaz_ve_teslim_edilir(sm, monkeypatch, tmp_path):
    monkeypatch.delenv("MERT_VISION_MAX_DENEME", raising=False)
    c = _kur(sm, monkeypatch, tmp_path, [KALDI] * 6)
    job = {}
    path, v = _calistir(sm, tmp_path, job)
    assert len(c["seed"]) == 4  # varsayılan: ilk üretim + en çok 3 re-roll (Madde 4)
    assert not v["pass"] and job["vision_qc"]["errors"] == ["blurry"]
    assert Path(path).exists()


def test_max_deneme_ortamdan(sm, monkeypatch, tmp_path):
    monkeypatch.setenv("MERT_VISION_MAX_DENEME", "1")
    c = _kur(sm, monkeypatch, tmp_path, [KALDI])
    _calistir(sm, tmp_path, {})
    assert len(c["seed"]) == 1


def test_qc_istisnasi_uretimi_durdurmaz(sm, monkeypatch):
    import qc_kapisi
    monkeypatch.setattr(qc_kapisi, "run_vision_qc", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("bozuk")))
    monkeypatch.setenv("MERT_VISION_CLIP", "0")
    monkeypatch.setattr(sm.workers, "_VISION_SKORLAYICI", None)
    v = sm.workers._vision_qc_worker("yok.mp4", "p")   # istisna fırlatmaz (üretim durmaz) ...
    # ... ama Mert kararı (V3.1): QC hatası sessizce geçmez -> RED + reroll hakkı varsa yeniden üret
    assert not v["pass"] and v["reroll"] and v["errors"][0].startswith("vision_qc_error: RuntimeError")
    son = sm.workers.vision_max_deneme()
    assert sm.workers.vision_reroll(v, 1) and not sm.workers.vision_reroll(v, son)   # deneme sınırı aşılmaz


def test_kapatilabilir(sm, monkeypatch):
    monkeypatch.setenv("MERT_VISION_QC", "0")
    v = sm.workers._vision_qc_worker("yok.mp4", "p")
    assert v["skipped"] and not v["reroll"]


def test_klip_prompt_listesinde_ilk_klip(sm, monkeypatch):
    import qc_kapisi
    gelen = {}
    monkeypatch.setattr(qc_kapisi, "run_vision_qc", lambda path, prompt=None, scorer=None, **k: gelen.update(p=prompt) or GECTI)
    monkeypatch.setenv("MERT_VISION_CLIP", "0")
    monkeypatch.setattr(sm.workers, "_VISION_SKORLAYICI", None)
    sm.workers._vision_qc_worker("v.mp4", ["", "ilk klip", "ikinci"])
    assert gelen["p"] == "ilk klip"


def test_clip_yuklenemezse_bir_daha_denenmez(sm, monkeypatch):
    import qc_kapisi
    n = {"k": 0}

    def patla(**k):
        n["k"] += 1
        raise OSError("ağ yok")

    monkeypatch.setattr(qc_kapisi, "clip_skorlayici", patla)
    monkeypatch.delenv("MERT_VISION_CLIP", raising=False)
    monkeypatch.setattr(sm.workers, "_VISION_SKORLAYICI", None)
    assert sm.workers._vision_skorlayici() is None
    assert sm.workers._vision_skorlayici() is None
    assert n["k"] == 1


def test_kaynakta_qc_buyutmeden_once_iki_yolda_da():
    s = (RUNPOD / "server_main.py").read_text(encoding="utf-8")
    govde = s[s.index("async def _run_generate_job"):]
    for bas in ("async def _run_generate_job", "async def generate("):
        blok = s[s.index(bas):]
        blok = blok[:blok.index("Lipsync + ses")]
        assert blok.index("_uret_birlestir_vision(") < blok.index("_hd60_worker"), bas
        assert "_generate_clips_worker" not in blok  # üretim yalnız QC'li yardımcıdan
    assert len(re.findall(r"_generate_clips_worker,", s)) == 1
    assert govde


def test_clip_safetensors_revizyonu_sabit():
    """Pod torch 2.4: transformers .bin'i reddeder; CLIP sabit safetensors revizyonundan yüklenmeli."""
    s = (RUNPOD / "qc_kapisi.py").read_text(encoding="utf-8")
    assert '"openai/clip-vit-base-patch32": "c237dc49a33fc61debc9276459120b7eac67e7ef"' in s
    govde = s[s.index("def clip_skorlayici("):s.index("def run_vision_qc(")]
    assert "use_safetensors" in govde and "revision" in govde


def test_4kda_dogrudan_60fps_uretilir(sm, monkeypatch, tmp_path):
    """4K de tek geçişte doğrudan 16->60 (çift ara kare yok; #221: tüm çözünürlükler 60 fps)."""
    c = _kur(sm, monkeypatch, tmp_path, [GECTI])
    _calistir(sm, tmp_path, {})
    assert c["fps"] == [60]
    assert all(sm.workers.uretim_fps(r) == 60 for r in ("720p", "1080p", "4k"))


def test_qc_gpu_kilidi_icinde_calisir(sm, monkeypatch, tmp_path):
    """CLIP ilk yüklemesi eşzamanlı LoRA/model yüklemesiyle çakışmasın (pod: meta tensor hatası)."""
    _kur(sm, monkeypatch, tmp_path, [GECTI])
    kilitli = []

    def qc(path, prompt):
        kilitli.append(sm.state._GPU_LOCK.locked())
        return GECTI

    monkeypatch.setattr(sm.workers, "_vision_qc_worker", qc)
    _calistir(sm, tmp_path, {})
    assert kilitli == [True]


def test_clip_meta_tensor_hatasinda_sinirli_yeniden_dener(sm, monkeypatch):
    import qc_kapisi
    n = {"k": 0}

    def patla(**k):
        n["k"] += 1
        raise NotImplementedError("Cannot copy out of meta tensor; no data!")

    monkeypatch.setattr(qc_kapisi, "clip_skorlayici", patla)
    monkeypatch.delenv("MERT_VISION_CLIP", raising=False)
    monkeypatch.setattr(sm.workers, "_VISION_SKORLAYICI", None)
    monkeypatch.setattr(sm.workers, "_VISION_CLIP_DENEME", 0)
    for _ in range(6):
        assert sm.workers._vision_skorlayici() is None
    assert n["k"] == 3  # 2 geçici yeniden deneme, 3.'de kalıcı olarak kapanır
    assert sm.workers._VISION_SKORLAYICI is False


def test_clip_meta_sonrasi_basarili_yukleme(sm, monkeypatch):
    import qc_kapisi
    sira = iter([NotImplementedError("Cannot copy out of meta tensor"), "SKOR"])

    def yukle(**k):
        x = next(sira)
        if isinstance(x, Exception):
            raise x
        return x

    monkeypatch.setattr(qc_kapisi, "clip_skorlayici", yukle)
    monkeypatch.delenv("MERT_VISION_CLIP", raising=False)
    monkeypatch.setattr(sm.workers, "_VISION_SKORLAYICI", None)
    monkeypatch.setattr(sm.workers, "_VISION_CLIP_DENEME", 0)
    assert sm.workers._vision_skorlayici() is None
    assert sm.workers._vision_skorlayici() == "SKOR"


def test_isler_fifo_bastan_sona_calisir(sm, monkeypatch):
    """Eşzamanlı işlerde ilk işin büyütme aşaması sonraki işlerin üretiminin arkasına düşmesin."""
    olay = []

    async def ic(jid, job, req):
        olay.append((jid, "basla", job["status"]))
        for asama in ("uret", "qc", "buyut"):
            async with sm.state._GPU_LOCK:
                await asyncio.sleep(0)
                olay.append((jid, asama))
        olay.append((jid, "bitti"))

    monkeypatch.setattr(sm, "_run_generate_job_ic", ic)

    async def _k():
        sm.state._GPU_LOCK = asyncio.Lock()
        sm.state._IS_SIRASI = None
        await asyncio.gather(*(sm._run_generate_job(j, {"status": "queued"}, None) for j in ("a", "b", "c")))

    asyncio.run(_k())
    sira = [o[0] for o in olay]
    assert sira == ["a"] * 5 + ["b"] * 5 + ["c"] * 5
    assert olay[0][2] == "running"


def test_poz_yuklenemezse_bir_daha_denenmez_ve_worker_gecirir(sm, monkeypatch):
    import qc_kapisi
    n = {"k": 0}

    def patla(**k):
        n["k"] += 1
        raise ImportError("mediapipe yok")

    monkeypatch.setattr(qc_kapisi, "poz_skorlayici", patla)
    monkeypatch.delenv("MERT_VISION_POZ", raising=False)
    monkeypatch.setattr(sm.workers, "_VISION_POZ", None)
    assert sm.workers._vision_poz() is None and sm.workers._vision_poz() is None
    assert n["k"] == 1

    sahte_poz = object()
    gelen = {}
    monkeypatch.setattr(sm.workers, "_VISION_POZ", sahte_poz)
    monkeypatch.setenv("MERT_VISION_CLIP", "0")
    monkeypatch.setattr(sm.workers, "_VISION_SKORLAYICI", None)
    monkeypatch.setattr(qc_kapisi, "run_vision_qc", lambda path, prompt=None, scorer=None, poz=None, **k:
                        gelen.update(poz=poz) or GECTI)
    sm.workers._vision_qc_worker("v.mp4", "p")
    assert gelen["poz"] is sahte_poz
