"""kodlayici.py: son kodlamada NVENC varsa GPU, yoksa libx264 (eski davranış). GPU'suz."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"
sys.path.insert(0, str(RUNPOD))
import kodlayici  # noqa: E402


@pytest.fixture(autouse=True)
def _temiz(monkeypatch):
    monkeypatch.delenv("STUDYO_NVENC", raising=False)
    monkeypatch.setenv("STUDYO_FFMPEG_ADAY", "")  # makinedeki /usr/bin/ffmpeg testleri etkilemesin
    kodlayici._nvenc_onbellek.cache_clear()
    kodlayici._uyar_bir_kez.cache_clear()
    yield
    kodlayici._nvenc_onbellek.cache_clear()


def test_nvenc_yoksa_libx264_eski_argumanlar(monkeypatch):
    monkeypatch.setattr(kodlayici, "_nvenc_dene", lambda ff: False)
    assert kodlayici.video_kodlayici(16, "medium") == ["-c:v", "libx264", "-preset", "medium", "-crf", "16"]


def test_nvenc_varsa_sabit_kalite_gpu(monkeypatch):
    monkeypatch.setattr(kodlayici, "_nvenc_dene", lambda ff: True)
    args = kodlayici.video_kodlayici(18, "slow")
    assert args[:2] == ["-c:v", "h264_nvenc"]
    assert args[args.index("-cq") + 1] == "18"
    assert args[args.index("-b:v") + 1] == "0"  # bit hızı tavanı yok: gerçek sabit kalite
    # FAZ J Madde 4: "slow" artık p5'e sabitlenmiyor, p6'ya çevriliyor (bkz. _NVENC_PRESET_ESLEME) —
    # eskiden NVENC "slow" isteğini yok sayıp her zaman p5 kullanıyordu.
    assert args[args.index("-preset") + 1] == "p6"
    assert "libx264" not in args and "-crf" not in args


def test_nvenc_preset_eslemesi_x264_isimlerini_cevirir():
    """_NVENC_PRESET_ESLEME: x264 preset adı -> NVENC p1-p7, hız arttıkça kalite artar (monoton)."""
    sira = ["ultrafast", "superfast", "veryfast", "faster", "fast", "medium", "slow", "slower", "veryslow"]
    cevrilmis = [int(kodlayici._nvenc_preset(ad)[1]) for ad in sira]
    assert cevrilmis == sorted(cevrilmis)  # yavaş x264 preset'i hiçbir zaman daha düşük NVENC kalitesine düşmez
    assert kodlayici._nvenc_preset("medium") == "p5"
    assert kodlayici._nvenc_preset("slow") == "p6"
    assert kodlayici._nvenc_preset("veryslow") == "p7"


def test_nvenc_preset_tanimsiz_deger_oldugu_gibi_gecer():
    assert kodlayici._nvenc_preset("p3") == "p3"  # zaten NVENC adıysa dokunulmaz
    assert kodlayici._nvenc_preset(None) == "p5"  # varsayılan "medium"


def test_ortamla_kapatilir_deneme_yapilmaz(monkeypatch):
    cagri = []
    monkeypatch.setattr(kodlayici, "_nvenc_dene", lambda ff: cagri.append(ff) or True)
    monkeypatch.setenv("STUDYO_NVENC", "0")
    assert kodlayici.video_kodlayici(16)[1] == "libx264"
    assert cagri == []


def test_deneme_surec_basina_bir_kez(monkeypatch):
    cagri = []
    monkeypatch.setattr(kodlayici, "_nvenc_dene", lambda ff: cagri.append(ff) or False)
    for _ in range(5):
        kodlayici.video_kodlayici(16)
    assert cagri == ["ffmpeg"]


def test_ffmpeg_yoksa_dusmez():
    assert kodlayici._nvenc_dene("/olmayan/ffmpeg") is False


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_secilen_argumanlar_gercekten_kodlar(tmp_path):
    """Bu makinede hangisi seçilirse (GPU'suz CI: libx264) gerçek bir kodlama başarılı olmalı."""
    out = tmp_path / "o.mp4"
    r = subprocess.run([kodlayici.kodlama_ffmpeg(), "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        "testsrc=size=320x240:rate=60:d=0.5", *kodlayici.video_kodlayici(16, "ultrafast"),
                        "-pix_fmt", "yuv420p", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert out.stat().st_size > 0


def test_son_kodlamalar_kodlayiciyi_kullanir():
    """hd60 ve rife_interp'in son kodlaması sabit libx264 değil, kodlayıcı seçimi; betik pod'a indirilir."""
    hd = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    ri = (RUNPOD / "rife_interp.py").read_text(encoding="utf-8")
    assert '*_video_kodlayici(a.crf, a.preset), "-pix_fmt"' in hd and '"--crf", type=int, default=16' in hd
    assert "*_video_kodlayici(a.crf, a.preset)," in ri
    assert '"-c:v", "libx264", "-preset", a.preset' not in hd + ri
    # Dinamik kopya (13 Ara, Mert kuralı): tek tek isim yazılmıyor, video/runpod/*.py glob'u
    # kodlayici.py'yi otomatik kapsar — dosyanın o dizinde olduğunu doğrulamak yeterli.
    sh = (RUNPOD / "sunucu_baslat.sh").read_text(encoding="utf-8")
    assert 'for SRC in "$LOCAL_REPO"/video/runpod/*.py' in sh
    assert (RUNPOD / "kodlayici.py").is_file()


def _calistirilabilir(yol):
    yol.write_text("#!/bin/sh\nexit 0\n")
    yol.chmod(0o755)
    return str(yol)


def test_path_ffmpeg_nvenc_yapamazsa_aday_ffmpeg_secilir(monkeypatch, tmp_path):
    """Pod: /usr/local/bin/ffmpeg (statik ffmpeg 9) sürücü 595'te NVENC açamaz, /usr/bin/ffmpeg açar."""
    aday = _calistirilabilir(tmp_path / "ffmpeg_sistem")
    monkeypatch.setenv("STUDYO_FFMPEG_ADAY", f"/olmayan/ffmpeg:{aday}")
    cagri = []
    monkeypatch.setattr(kodlayici, "_nvenc_dene", lambda ff: cagri.append(ff) or ff == aday)
    assert kodlayici.kodlama_ffmpeg() == aday
    assert kodlayici.video_kodlayici(16, "medium")[:2] == ["-c:v", "h264_nvenc"]
    assert cagri == ["ffmpeg", aday]  # her ikili süreç başına bir kez denenir


def test_hic_aday_nvenc_yapamazsa_path_ffmpeg_ve_libx264(monkeypatch, tmp_path, capsys):
    aday = _calistirilabilir(tmp_path / "ffmpeg_sistem")
    monkeypatch.setenv("STUDYO_FFMPEG_ADAY", aday)
    monkeypatch.setattr(kodlayici, "_nvenc_dene", lambda ff: False)
    assert kodlayici.kodlama_ffmpeg() == "ffmpeg"
    assert kodlayici.video_kodlayici(16, "medium") == ["-c:v", "libx264", "-preset", "medium", "-crf", "16"]
    out = capsys.readouterr().out
    assert out.count("NVENC yok") == 1  # açık uyarı, süreç başına bir kez


def test_calistirilamayan_aday_denenmez(monkeypatch, tmp_path):
    aday = tmp_path / "ffmpeg_sistem"
    aday.write_text("x")  # çalıştırma izni yok
    monkeypatch.setenv("STUDYO_FFMPEG_ADAY", str(aday))
    cagri = []
    monkeypatch.setattr(kodlayici, "_nvenc_dene", lambda ff: cagri.append(ff) or False)
    assert kodlayici.kodlama_ffmpeg() == "ffmpeg"
    assert cagri == ["ffmpeg"]


def test_path_ile_ayni_ikili_tekrar_denenmez(monkeypatch, tmp_path):
    aday = _calistirilabilir(tmp_path / "ffmpeg")
    monkeypatch.setenv("PATH", str(tmp_path))
    monkeypatch.setenv("STUDYO_FFMPEG_ADAY", aday)
    cagri = []
    monkeypatch.setattr(kodlayici, "_nvenc_dene", lambda ff: cagri.append(ff) or False)
    assert kodlayici.kodlama_ffmpeg() == "ffmpeg"
    assert cagri == ["ffmpeg"]


def test_nvenc_kapaliyken_aday_aranmaz(monkeypatch, tmp_path):
    aday = _calistirilabilir(tmp_path / "ffmpeg_sistem")
    monkeypatch.setenv("STUDYO_FFMPEG_ADAY", aday)
    monkeypatch.setenv("STUDYO_NVENC", "0")
    cagri = []
    monkeypatch.setattr(kodlayici, "_nvenc_dene", lambda ff: cagri.append(ff) or True)
    assert kodlayici.kodlama_ffmpeg() == "ffmpeg"
    assert cagri == []


def test_deneme_gercek_argumanlarla_yapilir(monkeypatch):
    """Eski ffmpeg bir NVENC seçeneğini tanımazsa denemede düşmeli, son kodlamada değil."""
    goru = {}

    def sahte_run(cmd, **kw):
        goru["cmd"] = cmd
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(kodlayici.subprocess, "run", sahte_run)
    assert kodlayici._nvenc_dene("ffmpeg") is True
    cmd = goru["cmd"]
    i = cmd.index("-c:v")
    assert cmd[i:i + len(kodlayici._nvenc_argumanlari(20))] == kodlayici._nvenc_argumanlari(20)


def test_son_kodlamalar_secilen_ffmpeg_ikilisini_kullanir():
    hd = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    ri = (RUNPOD / "rife_interp.py").read_text(encoding="utf-8")
    assert "cmd = [kodlayici.kodlama_ffmpeg(), \"-y\"" in hd
    assert "_ff_args = [_kodlama_ffmpeg(), \"-y\"" in ri


def test_ara_dosya_nvenc_yoksa_hizli_ve_daha_az_kayipli(monkeypatch):
    monkeypatch.setattr(kodlayici, "nvenc_var", lambda *_: False)
    assert kodlayici.ara_kodlayici("8") == ("4", "ultrafast")
    monkeypatch.setattr(kodlayici, "nvenc_var", lambda *_: True)
    assert kodlayici.ara_kodlayici("8") == ("8", "slow")


def test_is_parcasi_podun_payina_uyar(monkeypatch):
    for pay, beklenen in (("8", 8), ("26", 24), ("0", 1), ("bozuk", min(4, os.cpu_count()))):
        monkeypatch.setenv("OMP_NUM_THREADS", pay)
        assert kodlayici.is_parcasi(24) == beklenen
    monkeypatch.delenv("OMP_NUM_THREADS")
    assert kodlayici.is_parcasi(24, 1) == 1


@pytest.mark.parametrize("crf", [0, "0", 0.0])
def test_crf0_nvenc_olsa_da_gercek_kayipsiz(monkeypatch, crf):
    """hd60 büyütme öncesi RIFE ara dosyası "--crf 0" ister: h264_nvenc'te -cq 0 'otomatik' (kayıplı)
    olduğundan NVENC varken de libx264 -qp 0 dönmeli (H4 bulgu 1)."""
    cagri = []
    monkeypatch.setattr(kodlayici, "_nvenc_dene", lambda ff: cagri.append(ff) or True)
    args = kodlayici.video_kodlayici(crf, "ultrafast")
    assert args == ["-c:v", "libx264", "-preset", "ultrafast", "-qp", "0"]
    assert "h264_nvenc" not in args and "-cq" not in args
    # crf > 0'da NVENC seçimi değişmedi
    assert kodlayici.video_kodlayici(16, "medium")[1] == "h264_nvenc"


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")
def test_crf0_argumanlari_bit_bit_kayipsiz(tmp_path, monkeypatch):
    """crf 0 argümanlarıyla kodlanan yuv420p kareler çözülünce kaynağın yuv420p hâliyle bit bit aynı."""
    monkeypatch.setattr(kodlayici, "_nvenc_dene", lambda ff: True)
    out = tmp_path / "k.mkv"
    kaynak = ["-f", "lavfi", "-i", "testsrc2=s=128x72:r=16:d=0.5"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *kaynak,
                    *kodlayici.video_kodlayici(0, "ultrafast"), "-pix_fmt", "yuv420p", str(out)], check=True)
    hash_ = lambda args: subprocess.run(["ffmpeg", "-loglevel", "error", *args, "-pix_fmt", "yuv420p",
                                         "-f", "framemd5", "-"], capture_output=True, text=True, check=True).stdout
    sat = lambda t: [s.split(",")[-1].strip() for s in t.splitlines() if s and not s.startswith("#")]
    assert sat(hash_(["-i", str(out)])) == sat(hash_(kaynak))
