"""Ticari ses motoru (V2.0 lansman engeli): MERT_SFX_TICARI=1 iken efekt üretilebilmeli.

Önceden MMAudio ve AudioLDM2 (ikisi de CC-BY-NC) atlanınca motor listesi boş kalıyor, ticari modda
hiç efekt üretilmiyordu. Artık sıra stable_audio (Stability AI Community License) -> kutuphane
(CC0 + CLAP). Çıkarım sahte; ffmpeg yolları gerçek.
"""
import importlib.util
import json
import shutil
import subprocess
import sys
import types
from pathlib import Path

import numpy as np
import pytest

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"
SR = 48000
ffmpeg_gerek = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")


@pytest.fixture
def sm(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD))
    monkeypatch.delenv("MERT_SFX_MOTOR", raising=False)
    monkeypatch.delenv("MERT_SFX_TICARI", raising=False)
    spec = importlib.util.spec_from_file_location("sfx_miks_ticari", RUNPOD / "sfx_miks.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_ticari_modda_varsayilan_sira_bos_degil(sm, monkeypatch):
    assert sm.motor_sirasi() == ["mmaudio", "audioldm2"]          # ticari olmayan varsayılan aynı
    monkeypatch.setenv("MERT_SFX_TICARI", "1")
    assert sm.motor_sirasi() == ["stable_audio", "kutuphane"]
    assert all(sm.MOTORLAR[m]["ticari"] for m in sm.motor_sirasi())
    # açık liste verilirse ticari olmayanlar yine düşer
    monkeypatch.setenv("MERT_SFX_MOTOR", "mmaudio,kutuphane,audioldm2")
    assert sm.motor_sirasi() == ["kutuphane"]


def test_ticari_motorlar_kayitta_ve_metin_motoru(sm):
    for ad in ("stable_audio", "kutuphane"):
        assert sm.MOTORLAR[ad]["ticari"] is True and sm.MOTORLAR[ad]["lisans"]
        assert ad in sm.METIN_MOTORLARI
    assert "mmaudio" not in sm.METIN_MOTORLARI


class _Sahte:
    def __init__(self, deger=0.1, hata=None, bos=False):
        self.deger, self.hata, self.bos, self.cagri = deger, hata, bos, []

    def uret(self, metin, saniye, tohum, bant=None):
        self.cagri.append(metin)
        if self.hata:
            raise self.hata
        return None if self.bos else np.full(int(saniye * SR), self.deger, np.float32)


def test_zincir_yuklenemeyen_motordan_sonrakine_gecer(sm, capsys):
    def patla():
        raise OSError("gated repo: 401")
    ikinci = _Sahte()
    z = sm.MotorZinciri(["stable_audio", "kutuphane"], {"stable_audio": patla, "kutuphane": lambda: ikinci})
    x = z.uret("wind", 1.0, 1)
    assert len(x) == SR and z.kullanilan == ["kutuphane"]
    assert "SFX_UYARI=ses motoru stable_audio yüklenemedi (gated repo: 401)" in capsys.readouterr().out
    z.uret("rain", 1.0, 2)                                     # yüklenemeyen bir daha denenmez
    assert ikinci.cagri == ["wind", "rain"]


def test_zincir_sonuc_vermeyen_ya_da_hata_veren_motoru_atlar(sm, capsys):
    a, b, c = _Sahte(bos=True), _Sahte(hata=RuntimeError("cuda oom")), _Sahte(deger=0.2)
    z = sm.MotorZinciri(["a", "b", "c"], {"a": lambda: a, "b": lambda: b, "c": lambda: c})
    assert float(z.uret("thunder", 0.5, 1)[0]) == pytest.approx(0.2)
    assert z.kullanilan == ["c"] and "b üretemedi (cuda oom)" in capsys.readouterr().out


def test_zincir_hicbiri_uretemezse_net_cikis(sm):
    z = sm.MotorZinciri(["a"], {"a": lambda: _Sahte(bos=True)})
    with pytest.raises(SystemExit, match="hiçbir ses motoru efekt üretemedi"):
        z.uret("wind", 1.0, 1)


@ffmpeg_gerek
def test_stable_audio_uretici_stereo_44k_mono_48k(sm, monkeypatch):
    torch = pytest.importorskip("torch")
    cagri = {}

    class SahtePipe:
        vae = types.SimpleNamespace(sampling_rate=44100)

        @classmethod
        def from_pretrained(cls, model, torch_dtype=None):
            cagri["model"] = model
            return cls()

        def to(self, cihaz):
            return self

        def set_progress_bar_config(self, **kw):
            pass

        def __call__(self, metin, **kw):
            cagri.update(kw, metin=metin)
            n = int(kw["audio_end_in_s"] * 44100)
            t = torch.arange(n) / 44100
            sol = torch.sin(2 * torch.pi * 440 * t) * 0.5
            return types.SimpleNamespace(audios=torch.stack([sol, sol])[None])

    monkeypatch.setitem(sys.modules, "diffusers", types.SimpleNamespace(StableAudioPipeline=SahtePipe))
    u = sm.StableAudioUretici()
    x = u.uret("wind blowing", 3.0, 7)
    assert cagri["model"] == "stabilityai/stable-audio-open-1.0"
    assert cagri["audio_end_in_s"] == 3.0 and cagri["num_inference_steps"] == sm.SA_ADIM
    assert "speech" in cagri["negative_prompt"]
    assert x.dtype == np.float32 and abs(len(x) - 3 * SR) < 100      # 44.1k stereo -> 48k mono
    spek = np.abs(np.fft.rfft(x[:SR]))
    assert abs(np.argmax(spek) - 440) <= 2                             # ton yeniden örneklemede korunur
    assert u.uret("x", 120.0, 1) is not None and cagri["audio_end_in_s"] == 47.0   # model sınırı


def _wav(yol, x):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "pipe:0",
                    str(yol)], input=np.ascontiguousarray(x, np.float32).tobytes(), check=True)


def _kutuphane(d):
    t = np.arange(2 * SR) / SR
    _wav(d / "ruzgar.wav", (0.3 * np.random.default_rng(0).normal(size=len(t))).astype(np.float32))
    _wav(d / "zil.wav", (0.3 * np.sin(2 * np.pi * 1200 * t)).astype(np.float32))
    _wav(d / "nc.wav", np.zeros(len(t), np.float32))
    (d / "kutuphane.json").write_text(json.dumps([
        {"dosya": "ruzgar.wav", "lisans": "CC0", "kaynak": "kendi", "etiket": "wind blowing gust"},
        {"dosya": "zil.wav", "lisans": "kendi", "etiket": "bell ring"},
        {"dosya": "nc.wav", "lisans": "CC-BY-NC-4.0", "etiket": "wind thunder rain"},
        {"dosya": "yok.wav", "lisans": "CC0", "etiket": "rain"},
    ]), encoding="utf-8")


@ffmpeg_gerek
def test_kutuphane_yalniz_cc0_ve_etiketle_secer(sm, tmp_path, capsys):
    _kutuphane(tmp_path)
    u = sm.KutuphaneUretici(str(tmp_path), skorla=False)
    assert [Path(k["yol"]).name for k in u.klipler] == ["ruzgar.wav", "zil.wav"]   # NC ve eksik dosya yok
    assert "nc.wav lisansı (CC-BY-NC-4.0) ticari değil" in capsys.readouterr().out
    x = u.uret("wind blowing steadily over an open field", 6.0, 1)
    assert len(x) == 2 * SR and np.std(x) > 0.1                        # gürültü klibi
    assert u.uret("glass shattering once", 1.0, 1) is None             # eşleşme yoksa sıradakine bırakır


@ffmpeg_gerek
def test_kutuphane_clap_skoruyla_secer(sm, tmp_path):
    _kutuphane(tmp_path)
    gorulen = []

    def skorla(yollar, metin):
        gorulen.append((len(yollar), metin))
        return [0.1, 0.9]                                            # CLAP: zil daha uygun
    u = sm.KutuphaneUretici(str(tmp_path), skorla=skorla)
    x = u.uret("a doorbell", 1.0, 1)
    spek = np.abs(np.fft.rfft(x[:SR]))
    assert abs(np.argmax(spek) - 1200) <= 2 and gorulen == [(2, "a doorbell")]


def test_kutuphane_yoksa_yuklenemez(sm, tmp_path):
    with pytest.raises(RuntimeError, match="kütüphane yok"):
        sm.KutuphaneUretici(str(tmp_path), skorla=False)


@ffmpeg_gerek
def test_ticari_modda_karistir_efekt_uretir(sm, monkeypatch, tmp_path, capsys):
    """Lansman engeli: TICARI=1, sıra varsayılan; stable_audio sahte çalışıyor -> video efektli çıkar."""
    monkeypatch.setenv("MERT_SFX_TICARI", "1")
    sahte = _Sahte(deger=0.05)
    monkeypatch.setitem(sm._URETICI_SINIFLARI, "stable_audio", lambda: sahte)
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=64x64:d=3:r=16",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(v)], check=True)
    sm.karistir(str(v), [{"sfx": "wind", "mod": "ortam"}], str(out))
    assert out.exists() and sahte.cagri
    log = capsys.readouterr().out
    assert "tamam" in log and "stable_audio" in log
