"""server_main: sahne akışı klip başına prompta dönüşür, tek-prompt ayrıştırma isteği doldurur;
workers: klip başına prompt listesi her klipte kendi promptuyla kodlanır;
lipsync.sh: ses video süresine uzatılır (konuşma bitince ağız oynamasın, video kısalmasın)."""
import importlib
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("torch")

ROOT = Path(__file__).resolve().parents[1]
RUNPOD = ROOT / "video" / "runpod"
SIMSEK = (Path(__file__).parent / "fixtures" / "simsek_prompt.txt").read_text(encoding="utf-8")


@pytest.fixture
def sm(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD))
    monkeypatch.syspath_prepend(str(ROOT))
    for m in ("server_main", "workers", "model_loader", "state", "jobs", "config", "ui"):
        sys.modules.pop(m, None)
    return importlib.import_module("server_main")


def test_klip_metinleri_sahne_akisi(sm):
    sahneler = [[0, 3, "BULUT"], [3, 7, "ICERI"], [7, 10, "SIMSEK"]]
    m = sm._klip_metinleri(sahneler, "STIL", 2, 81 / 16)
    assert m[0].startswith("BULUT ICERI") and "SIMSEK" not in m[0]
    assert m[1].startswith("ICERI SIMSEK") and "BULUT" not in m[1]
    assert all(x.endswith("STIL") for x in m)


def test_klip_metinleri_tek_klip_ve_uzayan_sure(sm):
    sahneler = [[0, 3, "A"], [3, 6, "B"]]
    assert sm._klip_metinleri(sahneler, "", 1, 5.0) == ["A B"]
    # TTS süreyi 3 klibe uzattıysa sahne akışı tüm videoya yayılır
    assert sm._klip_metinleri(sahneler, "", 3, 5.0) == ["A", "A B", "B"]


def _istek(sm, **kw):
    req = sm.GenerateRequest(prompt=SIMSEK, resolution="720p", duration=10, **kw)
    sm._validate_generate_request(req)
    return req


def test_istek_bolumlu_prompttan_dolar(sm):
    if not sm._PROMPT_PARSER_OK:
        pytest.skip("parser yok")
    req = _istek(sm)
    assert req.speech.startswith("Bulutun içinde")
    assert "anlatıcı" not in req.prompt and "olmasın" not in req.prompt
    assert len(req.scenes) == 3 and req.scenes[2][:2] == [7.0, 10.0]
    assert req.lipsync is False                      # ekran dışı anlatım
    assert {e["sfx"] for e in req.sfx_events} == {"thunder", "wind"}
    assert "olmasın" in req.avoid
    assert req.voice == "nötr"                       # cinsiyet belirtilmemiş


def test_istemci_alanlari_ezilmez(sm):
    if not sm._PROMPT_PARSER_OK:
        pytest.skip("parser yok")
    req = _istek(sm, lipsync=True, voice="kadın", sfx_events=[])
    assert req.lipsync is True and req.voice == "kadın" and req.sfx_events is None


def test_kadin_konusan_kadin_sesi(sm):
    if not sm._PROMPT_PARSER_OK:
        pytest.skip("parser yok")
    req = sm.GenerateRequest(prompt='Genç bir kadın kameraya bakıp "Merhaba, hoş geldiniz" diyor')
    sm._validate_generate_request(req)
    assert req.voice == "kadın" and req.lipsync is True


@pytest.mark.parametrize("bozuk", [[[5, 3, "x"]], [["a", 2, "x"]], [[0, 2]], [[0, 2, ""]]])
def test_bozuk_sahne_400(sm, bozuk):
    from fastapi import HTTPException
    req = sm.GenerateRequest(prompt="deniz", scenes=bozuk)
    with pytest.raises(HTTPException):
        sm._validate_generate_request(req)


def test_workers_klip_basina_prompt(monkeypatch, sm):
    import workers
    kodlanan = []

    class Dur(Exception):
        pass

    def sahte_kodla(pipe, prompt, negative, cfg_var):
        kodlanan.append(prompt)
        if len(kodlanan) == 3:
            raise Dur
        return {"prompt_embeds": None}

    monkeypatch.setattr(workers.hizlandir, "metin_kodla", sahte_kodla)
    monkeypatch.setattr(workers.hizlandir, "calistir", lambda *a, **k: [])
    monkeypatch.setattr(workers, "_clip_to_60fps", lambda *a, **k: True)
    monkeypatch.setattr(workers.torch.cuda, "empty_cache", lambda: None)
    monkeypatch.setattr(workers.state, "PIPE", object())
    with pytest.raises(Dur):
        workers._generate_clips_worker(["P1", "P2"], "neg", 480, 272, 81, 3, 4, 1.0, 0, "t", "u")
    assert kodlanan == ["P1", "P2", "P2"]   # liste kısaysa son prompt tekrar kullanılır


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_lipsync_sesi_video_suresine_uzatir(tmp_path):
    v, a = tmp_path / "v.mp4", tmp_path / "a.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=64x64:d=4", "-r", "16", str(v)], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "sine=f=220:d=1.5", str(a)], check=True)
    # betiğin yalnızca uzatma bloğunu, LatentSync çağrısı olmadan çalıştır
    metin = (RUNPOD / "lipsync.sh").read_text()
    bas = metin.index("TMP_A=\"\"")
    son = metin.index("cd \"$LATENTSYNC_DIR\"")
    parca = metin[bas:son].replace('INF_LOG=$(mktemp /tmp/ls_inf_XXXX.log)', 'INF_LOG=/dev/null')
    parca = parca.replace("trap ", ": ")
    betik = tmp_path / "parca.sh"
    betik.write_text(f'set -euo pipefail\nV="{v}"\nA="{a}"\nTMP_IN=""\nTMP_OUT=""\n'
                     f'O="{tmp_path / "o.mp4"}"\nORIG_H=64\nORIG_W=64\n{parca}\necho "SON_A=$A"\n')
    r = subprocess.run(["bash", str(betik)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    yeni = r.stdout.strip().splitlines()[-1].split("=", 1)[1]
    assert yeni != str(a)
    def sure(yol):
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                     str(yol)], capture_output=True, text=True).stdout)
    assert abs(sure(yeni) - sure(v)) < 0.05 and sure(a) < 2


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
@pytest.mark.parametrize("boyut,ara", [((720, 1280), None), ((1280, 720), None), ((1080, 1920), "720,1280"), ((1920, 1080), "1280,720")])
def test_lipsync_on_olcekleme_kisa_kenara_gore(tmp_path, boyut, ara):
    """Dikey 720x1280 video 404x720'ye inip geri büyütülüyordu: bütün görüntü yumuşuyordu."""
    v = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", f"color=c=gray:s={boyut[0]}x{boyut[1]}:d=0.2", str(v)], check=True)
    metin = (RUNPOD / "lipsync.sh").read_text()
    parca = metin[metin.index('if [ "$ORIG_H" -gt'):metin.index("cd \"$LATENTSYNC_DIR\"")].replace("/tmp/", f"{tmp_path}/")
    r = subprocess.run(["bash", "-c", f'set -euo pipefail\nV="{v}"\nO=o.mp4\nUSE_PRESCALE=false\nORIG_W={boyut[0]}\nORIG_H={boyut[1]}\n'
                        f'{parca}\necho "$PROC_IN"'], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    giris = r.stdout.strip().splitlines()[-1]
    if ara is None:
        assert giris == str(v)
    else:
        assert subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", giris],
                              capture_output=True, text=True).stdout.strip() == ara


def test_sfx_penceresi_klibe_eslenir(sm):
    # şimşek sahnesi (7-10) ikinci klipte (5.06-10.1) üretilir: gök gürültüsü o klibin başına bağlanır
    sahneler = [[0, 3, "A"], [3, 7, "B"], [7, 10, "SIMSEK"]]
    olaylar = [{"sfx": "wind", "mod": "ortam", "pencere": None},
               {"sfx": "thunder", "mod": "an", "pencere": [7.0, 10.0]}]
    spc = 81 / 16
    yeni = sm._sfx_pencerelerini_klibe_esle(olaylar, sahneler, 2, spc)
    assert yeni[0] == olaylar[0]
    assert yeni[1]["pencere"] == [spc, 2 * spc] and yeni[1]["kesim"] is True
    # tek klipte geçiş yok
    tek = sm._sfx_pencerelerini_klibe_esle(olaylar, sahneler, 1, 10.0)
    assert tek[1]["pencere"] == [0.0, 10.0] and tek[1]["kesim"] is False


def test_klip_promptlari_ayni_tohum(monkeypatch, sm):
    import workers
    tohumlar = []

    class Dur(Exception):
        pass

    gercek = workers.torch.Generator

    class G:
        def __init__(self, *a):
            self.g = gercek(*a)

        def manual_seed(self, s):
            tohumlar.append(s)
            if len(tohumlar) == 2:
                raise Dur
            return self

    monkeypatch.setattr(workers.torch, "Generator", G)
    monkeypatch.setattr(workers.hizlandir, "metin_kodla", lambda *a, **k: {})
    monkeypatch.setattr(workers.hizlandir, "calistir", lambda *a, **k: [])
    monkeypatch.setattr(workers, "_clip_to_60fps", lambda *a, **k: True)
    monkeypatch.setattr(workers.torch.cuda, "empty_cache", lambda: None)
    monkeypatch.setattr(workers.state, "PIPE", object())
    with pytest.raises(Dur):
        workers._generate_clips_worker(["P1", "P2"], "n", 480, 272, 81, 2, 4, 1.0, 7, "t", "u")
    assert tohumlar == [7, 7]
    tohumlar.clear()
    with pytest.raises(Dur):
        workers._generate_clips_worker("P", "n", 480, 272, 81, 2, 4, 1.0, 7, "t", "u")
    assert tohumlar == [7, 8]
