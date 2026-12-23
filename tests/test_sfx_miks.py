"""sfx_miks: efektler doğru seviyede ve doğru anda (şimşek parlamasına hizalı) karışır."""
import os
import importlib.util
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

RUNPOD = Path(__file__).resolve().parents[1] / "video" / "runpod"
pytestmark = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg yok")


@pytest.fixture(scope="module")
def sm():
    spec = importlib.util.spec_from_file_location("sfx_miks", RUNPOD / "sfx_miks.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _flasli_video(yol, flas_sn, sure=4.0, fps=16):
    """Karanlık video; flas_sn'de 3 kare parlak (şimşek)."""
    secim = f"between(t,{flas_sn},{flas_sn + 3 / fps})"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x101020:s=128x72:d={sure}:r={fps}",
                    "-f", "lavfi", "-i", f"sine=f=200:d={sure}", "-vf", f"drawbox=c=white:t=fill:enable='{secim}'",
                    "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(yol)], check=True)


class SahteUretici:
    def __init__(self):
        self.cagri = []

    def uret(self, metin, saniye, tohum, bant=None):
        self.cagri.append(metin)
        n = int(48000 * min(saniye, 10.24))
        x = np.zeros(n, np.float32)
        if "single" in metin:                       # tek seferlik: 0.3 sn sessizlik + vuruş
            x[int(0.3 * 48000):int(0.6 * 48000)] = 0.8
        else:
            x[:] = np.random.default_rng(tohum).normal(0, 0.1, n)
        return x


def test_parlama_ani_bulunur(sm, tmp_path):
    v = tmp_path / "v.mp4"
    _flasli_video(v, 2.5)
    an = sm.parlama_ani(str(v), 1.0, 4.0, 4.0)
    assert an is not None and abs(an - 2.5) < 0.15


def test_parlama_yoksa_none(sm, tmp_path):
    v = tmp_path / "v.mp4"
    _flasli_video(v, 10.0)                          # pencere dışında
    assert sm.parlama_ani(str(v), 0.0, 4.0, 4.0) is None


def test_gok_gurultusu_parlamaya_hizalanir_ve_konusmayi_bastirmaz(sm, tmp_path):
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    _flasli_video(v, 2.5)
    u = SahteUretici()
    sm.karistir(str(v), [{"sfx": "wind", "mod": "ortam", "hafif": True},
                         {"sfx": "thunder", "mod": "an", "hafif": False, "pencere": [1.0, 4.0]}], str(out), u)
    assert any("soft distant" in c for c in u.cagri) and any("single loud thunder" in c for c in u.cagri)
    ses = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-ac", "1", "-ar", "48000",
                                        "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
    zarf = np.abs(ses)
    # vuruş parlamadan ~0.15 sn sonra (2.65 sn) başlamalı
    ilk = np.argmax(zarf > 0.5) / 48000
    assert 2.55 < ilk < 2.85, ilk
    # görüntü yeniden kodlanmaz
    s = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=codec_name",
                        "-of", "csv=p=0", str(out)], capture_output=True, text=True).stdout.strip()
    assert s == "h264"


def test_ses_akisi_olmayan_video(sm, tmp_path):
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=c=gray:s=64x64:d=2:r=16", str(v)], check=True)
    sm.karistir(str(v), [{"sfx": "rain", "mod": "ortam"}], str(out), SahteUretici())
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=sample_rate",
                        "-of", "csv=p=0", str(out)], capture_output=True, text=True).stdout.strip()
    assert r == "48000"


def test_dongu_uzatir(sm):
    x = np.ones(48000, np.float32)
    assert len(sm.dongu(x, 48000 * 3)) == 48000 * 3


def test_dil_modeli_yamasi_onbelleksiz(sm):
    torch = pytest.importorskip("torch")

    class LM(torch.nn.Module):
        def __init__(self):
            super().__init__()
            self.config = type("C", (), {"max_new_tokens": 3})()

        def forward(self, inputs_embeds, attention_mask=None, output_hidden_states=True, return_dict=True):
            return type("O", (), {"hidden_states": [inputs_embeds * 2]})()

    pipe = type("P", (), {"language_model": LM()})()
    e = torch.ones(1, 2, 4)
    out = sm._dil_modeli_uret(pipe, inputs_embeds=e, max_new_tokens=None, attention_mask=torch.ones(1, 2))
    assert out.shape == (1, 3, 4) and float(out[0, -1, 0]) == 8.0


def test_kesimde_parlama_yoksa_klip_basi(sm, tmp_path):
    # pencere başı klip geçişi (parlak kareye kesme) şimşek sayılmaz; parlama yoksa klip başı kullanılır
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x101020:s=128x72:d=4:r=16",
                    "-vf", "drawbox=c=0x808080:t=fill:enable='gte(t,2)'", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    str(v)], check=True)
    assert sm.parlama_ani(str(v), 2.0, 4.0, 4.0, kesim=True) is None
    u = SahteUretici()
    sm.karistir(str(v), [{"sfx": "thunder", "mod": "an", "pencere": [2.0, 4.0], "kesim": True}], str(out), u)
    ses = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-ac", "1", "-ar", "48000",
                                        "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
    ilk = np.argmax(np.abs(ses) > 0.5) / 48000
    assert 2.05 < ilk < 2.3, ilk


def test_yavas_beliren_simsek_bulunur(sm, tmp_path):
    # Wan şimşeği bir anda çakmadan, ince parlak bir iz olarak belirtiyor: ortalama parlaklık neredeyse
    # değişmez; alt yarıdaki beyaz piksel artışından yakalanmalı (şimşek testi 2: iz 7.0 sn'de belirdi).
    v = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x202030:s=320x180:d=5:r=16",
                    "-vf", "drawbox=x=150:y=90:w=3:h=80:c=white:t=fill:enable='gte(t,3)'",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "12", str(v)], check=True)
    an = sm.parlama_ani(str(v), 1.0, 5.0, 5.0, kesim=True)
    assert an is not None and abs(an - 3.0) < 0.2, an


def test_gri_ince_simsek_ufuk_isiginda_bulunur(sm, tmp_path):
    # Şimşek testi 5: kanal neredeyse beyaza ulaşmadan (gri) ~1 sn'de beliriyor, alt yarıda geniş
    # parlak ufuk var; yöntem 1-2 None dönüyor, gök gürültüsü pencere başına düşüyordu.
    v = tmp_path / "v.mp4"
    kanal = "drawbox=x=150:y=95:w=3:h=50:c={}:t=fill:enable='between(t,{},{})'"
    vf = ",".join(["drawbox=x=0:y=150:w=320:h=20:c=0xe0e0e0:t=fill",
                   kanal.format("0x505060", 2.5, 2.83), kanal.format("0x9090a0", 2.83, 3.17),
                   kanal.format("0xb8b8c8", 3.17, 5)])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x303040:s=320x180:d=5:r=16",
                    "-vf", vf, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "12", str(v)], check=True)
    an = sm.parlama_ani(str(v), 1.0, 5.0, 5.0, kesim=True)
    assert an is not None and 2.6 < an < 3.1, an
    # kanal yoksa (yalnızca ufuk ışığı) bir şey bulunmaz
    v2 = tmp_path / "v2.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x303040:s=320x180:d=5:r=16",
                    "-vf", "drawbox=x=0:y=150:w=320:h=20:c=0xe0e0e0:t=fill", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", str(v2)], check=True)
    assert sm.parlama_ani(str(v2), 1.0, 5.0, 5.0, kesim=True) is None


def test_gurleme_sonrasi_catirti_ana_hizalanir(sm, tmp_path):
    # Şimşek testi 6: AudioLDM2 sesinde ~1,4 sn hafif gürlemeden sonra asıl çatırtı geliyordu;
    # eşik geçişine hizalanınca çatırtı şimşekten 1,4 sn sonra duyuldu. Asıl vuruş 'an'a düşmeli.
    class GurlemeliUretici(SahteUretici):
        def uret(self, metin, saniye, tohum, bant=None):
            if "single" not in metin:
                return super().uret(metin, saniye, tohum, bant)
            x = np.zeros(int(48000 * saniye), np.float32)
            x[:int(1.4 * 48000)] = 0.15                      # hafif ön gürleme
            x[int(1.4 * 48000):int(1.7 * 48000)] = 0.9       # asıl çatırtı
            return x
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=0x101020:s=128x72:d=4:r=16",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(v)], check=True)
    sm.karistir(str(v), [{"sfx": "thunder", "mod": "an", "pencere": [2.0, 4.0], "kesim": True}], str(out),
                GurlemeliUretici())
    ses = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(out), "-ac", "1", "-ar", "48000",
                                        "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
    ilk = np.argmax(np.abs(ses) > 0.5) / 48000
    assert 2.05 < ilk < 2.3, ilk


def test_ortam_sesi_ust_bant_suzulur(sm):
    # beyaz gürültü (16 kHz) rüzgar bandına süzülünce 4 kHz üstü enerji kalmaz (cızırtı yok)
    x = np.random.default_rng(0).normal(0, 0.1, 16000 * 2).astype(np.float32)
    y = sm.yeniden_ornekle(x, 16000, sm._BANT["wind"])
    assert len(y) == 48000 * 2
    S = np.abs(np.fft.rfft(y)) ** 2
    f = np.fft.rfftfreq(len(y), 1 / 48000)
    assert S[f > 5000].sum() / S.sum() < 0.01


# ---------------------------------------------------------------- ducking + MMAudio (V2 Sprint 1, Görev B)
def _konusma(sure=6.0, bas=1.0, son=3.0):
    """bas-son arası 'konuşma' (0.3 genlik sinüs), diğer yerler sessiz."""
    t = np.arange(int(sure * 48000)) / 48000
    x = (0.3 * np.sin(2 * np.pi * 220 * t)).astype(np.float32)
    x[(t < bas) | (t >= son)] = 0
    return x


def test_ducking_konusmada_18db_kisar_sessizlikte_doner(sm):
    assert sm.DUCK_DB == -18.0                          # FAZ C (12 Ara): -10 -> -18 dB
    ses = _konusma()
    g = sm.ducking_kazanci(ses, len(ses))
    db = lambda a, b: 20 * np.log10(np.mean(g[int(a * 48000):int(b * 48000)]))
    assert abs(db(1.5, 2.5) - (-18.0)) < 0.3          # konuşma ortası: tam -18 dB
    assert db(0.0, 0.6) > -0.2                         # konuşmadan önce kısılmaz
    assert db(4.5, 6.0) > -0.2                         # bittikten sonra eski seviyeye döner
    # iniş hızlı (atak), dönüş yumuşak (bırakma): konuşma bitince ilk 0.1 sn hâlâ kısık
    assert db(3.0 + 0.15, 3.25) < -6.0
    assert np.all(np.diff(g[int(3.2 * 48000):int(4.5 * 48000)]) >= -1e-6)   # dönüşte pompalama yok


def test_ducking_kelime_araliginda_pompalamaz(sm):
    ses = _konusma(sure=5.0, bas=1.0, son=4.0)
    ses[int(2.0 * 48000):int(2.12 * 48000)] = 0      # 120 ms kelime arası
    g = sm.ducking_kazanci(ses, len(ses))
    assert 20 * np.log10(g[int(2.06 * 48000)]) < -9.0


def test_konusma_yoksa_kazanc_bir(sm):
    g = sm.ducking_kazanci(np.zeros(48000, np.float32), 48000)
    assert np.all(g == 1.0)


def _konusmali_video(yol, sure=6.0):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=gray:s=64x64:d={sure}:r=16",
                    "-f", "f32le", "-ar", "48000", "-ac", "1", "-i", "pipe:0", "-shortest",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "64k", str(yol)],
                   input=_konusma(sure).tobytes(), check=True)


def _cikti_sesi(yol):
    return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", str(yol), "-ac", "1", "-ar", "48000",
                                         "-f", "f32le", "-"], capture_output=True).stdout, np.float32)


def test_mmaudio_yatagi_kullanilir_ve_konusma_altinda_kisilir(sm, tmp_path):
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    _konusmali_video(v)
    gurultu = np.random.default_rng(1).normal(0, 0.05, 48000 * 6).astype(np.float32)
    cagri = []

    def sahte_v2a(video, olaylar, sure):
        # vekil geçici dizinde: fps çağrı anında ölçülmeli (karistir dönünce dosya silinir)
        cagri.append((sm.video_fps(video), [o["sfx"] for o in olaylar], round(sure, 1)))
        return gurultu[:int(round(sure * 48000))]

    sm.karistir(str(v), [{"sfx": "wind", "mod": "ortam"}, {"sfx": "thunder", "mod": "an", "pencere": [2, 6]}],
                str(out), mmaudio=sahte_v2a)
    # koşullandırma videosu 25 fps'e normalize edilmiş vekildir (kaynak 16 fps)
    assert [(c[1], c[2]) for c in cagri] == [(["wind", "thunder"], 6.0)]
    assert cagri[0][0] == pytest.approx(25, abs=0.05)
    ses = _cikti_sesi(out)
    sl = lambda a, b: slice(int(a * 48000), int(b * 48000))
    k = _konusma()[sl(1.5, 2.5)]
    c = float(np.dot(ses[sl(1.5, 2.5)], k) / np.dot(k, k))     # karışım tavanı ölçeği (gürültü ilintisiz)
    alt = ses[sl(1.5, 2.5)] - c * k                            # konuşma altındaki yatak
    bos = ses[sl(4.5, 5.5)]                                    # konuşmasız yatak
    db = 20 * np.log10(np.sqrt(np.mean(alt ** 2)) / np.sqrt(np.mean(bos ** 2)))
    assert -19.5 < db < -16.5, db                    # DUCK_DB -18


def test_tts_bitince_kalan_sure_sessiz_kalmaz_ve_sonda_soner(sm, tmp_path):
    """FAZ C Görev 2: 10 sn video, konuşma 1.0-3.68 sn (TTS 3.68 sn'de bitti). Yatak tüm süreye döşenir:
    konuşma bitince eski seviyesine döner (4-9.4 sn sessiz değil), son 0.5 sn'de söner."""
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    sure = 10.0
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=gray:s=64x64:d={sure}:r=16",
                    "-f", "f32le", "-ar", "48000", "-ac", "1", "-i", "pipe:0", "-shortest",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "64k", str(v)],
                   input=_konusma(sure, 1.0, 3.68).tobytes(), check=True)
    gurultu = np.random.default_rng(2).normal(0, 0.05, int(48000 * sure)).astype(np.float32)
    sm.karistir(str(v), [{"sfx": "forest ambience", "mod": "ortam"}], str(out),
                mmaudio=lambda video, olaylar, s: gurultu[:int(round(s * 48000))])
    ses = _cikti_sesi(out)
    r = lambda a, b: float(np.sqrt(np.mean(ses[int(a * 48000):int(b * 48000)] ** 2)))
    konusma = r(1.5, 3.5)
    for a in np.arange(4.5, 9.4, 0.5):                 # TTS sonrası her yarım saniye duyulur ortam var
        assert r(a, a + 0.5) > konusma * 10 ** (-20 / 20), (a, r(a, a + 0.5), konusma)
    assert r(0.06, 0.9) > konusma * 10 ** (-20 / 20)   # baştan itibaren (50 ms giriş) sessiz değil
    orta, son = r(8.0, 9.0), r(9.93, 10.0)
    assert son < orta * 0.25, (son, orta)              # son 0.5 sn'de sönmüş


def _rampa_kazanci(sm, giris, cikis, i, pencere=960):
    """[i, i+pencere) aralığında çıkış/giriş RMS oranı: rampanın o andaki kazancı."""
    a = np.sqrt((cikis[i:i + pencere].astype(np.float64) ** 2).mean())
    b = np.sqrt((giris[i:i + pencere].astype(np.float64) ** 2).mean())
    return float(a / b) if b else 0.0


def test_yatak_rampalari(sm):
    # Sabit 1.0 değil sinüs: yatak artık DC/gürültü süzgecinden geçiyor (H4 S6), DC tamamen alınır.
    t = np.arange(48000 * 4) / 48000
    g = np.sin(2 * np.pi * 300 * t).astype(np.float32)
    x = sm.yatak_rampalari(g)
    assert x[0] == 0 and x[-1] == 0
    assert _rampa_kazanci(sm, g, x, int(0.06 * 48000)) == pytest.approx(1.0, abs=0.02)   # 50 ms giriş bitti
    assert _rampa_kazanci(sm, g, x, int(3.75 * 48000)) == pytest.approx(0.5, abs=0.03)   # 0.5 sn doğrusal solma
    assert _rampa_kazanci(sm, g, x, int(3.4 * 48000)) == pytest.approx(1.0, abs=0.02)
    k = sm.yatak_rampalari(g[:48000])                 # 1 sn: rampa çeyreği aşmaz
    assert _rampa_kazanci(sm, g[:48000], k, int(0.5 * 48000)) == pytest.approx(1.0, abs=0.02)


def test_yatak_dc_tasimaz(sm):
    """Faz F S6: yatak 3. saniyeden sonra -0.013'e varan DC taşıyordu, tepe payını yiyordu."""
    t = np.arange(48000 * 4) / 48000
    g = (np.sin(2 * np.pi * 300 * t) * 0.3 - 0.2).astype(np.float32)
    x = sm.yatak_rampalari(g)
    assert abs(float(x[48000:96000].mean())) < 1e-3


def test_mmaudio_yoksa_audioldm2ye_duser(sm, tmp_path):
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    _flasli_video(v, 2.5)
    u = SahteUretici()
    sm.karistir(str(v), [{"sfx": "thunder", "mod": "an", "pencere": [1.0, 4.0]}], str(out), u,
                mmaudio=lambda *a: None)
    assert any("single loud thunder" in c for c in u.cagri)


def test_mmaudio_uret_alt_surec_hatasinda_none(sm):
    def calistir(*a, **k):
        return subprocess.CompletedProcess(a[0], 1, "", "CUDA OOM")
    assert sm.mmaudio_uret("v.mp4", [{"sfx": "wind", "mod": "ortam"}], 5.0, calistir=calistir) is None


def test_mmaudio_uret_ciktiyi_okur(sm):
    def calistir(argv, **k):
        out = argv[argv.index("--out") + 1]
        assert "--negative" in argv and "speech" in argv[argv.index("--negative") + 1]
        assert "thunder clap" in argv[argv.index("--prompt") + 1]
        np.full(48000 * 5, 0.1, np.float32).tofile(out)
        return subprocess.CompletedProcess(argv, 0, "", "")
    x = sm.mmaudio_uret("v.mp4", [{"sfx": "thunder", "mod": "an"}], 5.0, calistir=calistir)
    assert x is not None and len(x) == 48000 * 5


def test_motor_sirasi_varsayilan_ve_liste(sm, monkeypatch):
    monkeypatch.delenv("MERT_SFX_MOTOR", raising=False)
    monkeypatch.delenv("MERT_SFX_TICARI", raising=False)
    assert sm.motor_sirasi() == ["mmaudio", "audioldm2"]
    monkeypatch.setenv("MERT_SFX_MOTOR", " AudioLDM2 , bilinmeyen, audioldm2")
    assert sm.motor_sirasi() == ["audioldm2"]
    monkeypatch.setenv("MERT_SFX_MOTOR", "yok")
    assert sm.motor_sirasi() == []


def test_motor_kaydinda_lisans_var(sm):
    for ad, k in sm.MOTORLAR.items():
        assert k["lisans"] and isinstance(k["ticari"], bool), ad
    # bugünkü iki motorun ağırlıkları ticari değil (CC-BY-NC)
    assert not sm.MOTORLAR["mmaudio"]["ticari"] and not sm.MOTORLAR["audioldm2"]["ticari"]


def test_ticari_modda_ticari_olmayan_motor_atlanir(sm, monkeypatch, tmp_path):
    monkeypatch.setenv("MERT_SFX_MOTOR", "mmaudio,audioldm2")
    monkeypatch.setenv("MERT_SFX_TICARI", "1")
    assert sm.motor_sirasi() == []
    assert not sm.mmaudio_hazir()
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    _flasli_video(v, 2.5)
    with pytest.raises(SystemExit, match="kullanılabilir ses motoru yok"):
        sm.karistir(str(v), [{"sfx": "wind", "mod": "ortam"}], str(out))
    assert not out.exists()


def test_yalniz_audioldm2_secilince_mmaudio_kullanilmaz(sm, monkeypatch):
    monkeypatch.setenv("MERT_SFX_MOTOR", "audioldm2")
    monkeypatch.delenv("MERT_SFX_TICARI", raising=False)
    monkeypatch.setattr(sm, "MMAUDIO_PY", __file__)       # kurulu gibi görünse bile
    assert not sm.mmaudio_hazir()


def _lufs(yol):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(yol), "-map", "0:a", "-af",
                        "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True)
    import json
    js = json.loads(r.stderr[r.stderr.rindex("{"):r.stderr.rindex("}") + 1])
    return float(js["input_i"]), float(js["input_tp"])


def test_kisik_karisim_yayin_seviyesine_cikar(sm, tmp_path):
    """QC 'audio_too_quiet: -28.8 LUFS < -23' bulgusu: kısık konuşma -16 LUFS'a, tepe <= -1 dBTP."""
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=black:s=128x72:d=4:r=16",
                    "-f", "lavfi", "-i", "sine=f=300:d=4", "-af", "volume=-36dB", "-shortest",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(v)], check=True)
    assert _lufs(v)[0] < -30
    sm.karistir(str(v), [{"sfx": "wind", "mod": "ortam", "hafif": True}], str(out), SahteUretici(), mmaudio=False)
    lufs, tp = _lufs(out)
    assert -17.5 < lufs < -14.5 and tp <= -1.0


def test_yayin_seviyesi_tepe_sinirinda_limitli_loudnorma_duser(sm):
    """H4 S3: tepe tavanı doğrusal kazancı kesiyorsa hedefin 1 LU altına düşülmez, limitlenir.
    Faz F'te bu yüzden çıktı -20.0 LUFS geldi (hedef -16.0) ve hiçbir şey uyarmadı."""
    x = np.full(48000, 0.1, np.float32)
    y, af = sm.yayin_seviyesi(x, olc=lambda _: (-20.0, -3.0))     # +1.5 dB izin: -18.5 LUFS, hedefin 2.5 LU altı
    assert af and "loudnorm" in af[1] and abs(20 * np.log10(y[0] / x[0]) - 1.5) < 1e-3
    y, af = sm.yayin_seviyesi(x, olc=lambda _: (-30.0, -3.0))
    assert af and "loudnorm" in af[1]                 # doğrusal kazanç hedefe hiç yetmiyor
    y, af = sm.yayin_seviyesi(x, olc=lambda _: (-20.0, -8.0))     # +4 dB izin: tam hedef, limitleme yok
    assert af == []
    y, af = sm.yayin_seviyesi(x, olc=lambda _: None)  # sessiz: dokunma
    assert af == [] and y is x


@pytest.fixture(scope="module")
def v2a():
    spec = importlib.util.spec_from_file_location("mmaudio_v2a", RUNPOD / "mmaudio_v2a.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_mmaudio_parcalara_bolme(v2a):
    assert v2a.parcalara_bol(5.06) == [(0.0, 5.06)]
    assert v2a.parcalara_bol(8.4) == [(0.0, 8.4)]
    p = v2a.parcalara_bol(20.0)
    assert p[0] == (0.0, 8.0) and p[-1][0] + p[-1][1] == pytest.approx(20.0)
    assert all(u <= 8.0 for _, u in p)
    assert all(p[i + 1][0] < p[i][0] + p[i][1] for i in range(len(p) - 1))   # örtüşür


def test_mmaudio_birlestirme_sabit_seviye(v2a):
    p = v2a.parcalara_bol(15.0)
    y = v2a.birlestir([(b, np.full(int(u * 48000), 0.2, np.float32)) for b, u in p], 15.0)
    assert len(y) == 15 * 48000 and np.allclose(y, 0.2, atol=1e-4)    # geçişte çukur/tümsek yok


# ---------------------------------------------------------------- FAZ D Madde 1 + 4
def test_mmaudio_negatifi_konusma_halusinasyonunu_engeller(sm):
    neg = sm.mmaudio_negatifi([{"sfx": "forest_ambience", "mod": "ortam"}])
    for w in ("speech", "talking", "voice", "human voice", "narration", "singing", "vocals", "dialogue",
              "whispering", "gibberish", "chatter", "radio", "crowd talking"):
        assert w in neg, w


def test_tts_metni_ses_tarifine_girmez(sm):
    o = [{"sfx": 'parkta yürüyen kadın "merhaba bugün hava çok güzel" diyor', "mod": "ortam"}]
    t = sm.mmaudio_tarifi(o)
    assert "merhaba" not in t and "güzel" not in t and "parkta yürüyen kadın" in t
    assert "merhaba" not in sm.tarif(o[0]["sfx"], "ortam", False)
    assert sm.saf_ortam_metni('"yalnız konuşma"') == ""
    assert sm.tarif('"yalnız konuşma"', "ortam", False).startswith("ambient background")


def test_konusma_bitince_ortam_en_cok_12db_altinda(sm):
    assert sm.TABAN_DB[False] <= -12.0 and sm.TABAN_DB[True] <= -12.0
    ses = _konusma()                                   # 0.3 genlik sinüs, 1-3 sn
    hedef = sm.arka_plan_hedefi(ses, True, False)
    konusma_rms = 0.3 / np.sqrt(2)
    assert 20 * np.log10(hedef / konusma_rms) == pytest.approx(-12.0, abs=0.3)


def _video(yol, w, h, sure=1.0, fps=60):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=s={w}x{h}:r={fps}:d={sure}",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", str(yol)], check=True)


def _boyut(yol):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height,r_frame_rate,codec_name", "-of", "csv=p=0", str(yol)],
                       capture_output=True, text=True)
    return r.stdout.strip()


def test_mmaudio_4k_yerine_720p_vekil_alir_final_goruntu_kopyalanir(sm, tmp_path):
    """Madde 4: MMAudio'ya 720p/25 vekil gider; ses asıl (4K60) videoya -c:v copy ile eklenir."""
    v, out = tmp_path / "v4k.mp4", tmp_path / "o.mp4"
    _video(v, 3840, 2160)
    gelen = []

    def sahte_v2a(video, olaylar, sure, **k):
        gelen.append(_boyut(video))
        return np.random.default_rng(3).normal(0, 0.05, int(round(sure * 48000))).astype(np.float32)

    sm.karistir(str(v), [{"sfx": "wind", "mod": "ortam"}], str(out), mmaudio=sahte_v2a)
    assert gelen and gelen[0].startswith("h264,1280,720,25/1"), gelen
    assert _boyut(out) == _boyut(v)                     # 4K60 görüntü aynen (yeniden kodlanmadı)
    v_paket = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "packet=size", "-of", "csv=p=0", str(v)], capture_output=True, text=True).stdout
    o_paket = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "packet=size", "-of", "csv=p=0", str(out)], capture_output=True, text=True).stdout
    assert v_paket == o_paket                           # bit bit aynı video paketleri


def test_720p_25fps_kaynak_aynen_verilir(sm, tmp_path):
    """Hedefteki kaynak (<=720p ve 25 fps) kopyalanmaz; kare hızı farklıysa normalize edilir, çünkü
    koşullandırma kare hızı çözünürlüğe göre değişmemeli (480p/60 işlerinde 60 fps gidiyordu)."""
    v = tmp_path / "v.mp4"
    _video(v, 1280, 720, fps=25)
    assert sm.mmaudio_kaynagi(str(v), str(tmp_path)) == str(v)
    v60 = tmp_path / "v60.mp4"
    _video(v60, 1280, 720, fps=60)
    vekil = sm.mmaudio_kaynagi(str(v60), str(tmp_path))
    assert vekil != str(v60) and sm.video_fps(vekil) == pytest.approx(25, abs=0.05)


# ---------------------------------------------------------------- Faz E PR-A: sahne bazlı SFX
def _sahne(sfx, a, b, j):
    return {"sfx": sfx, "mod": "ortam", "hafif": False, "pencere": [a, b], "kesim": False, "mekan": None,
            "yasak": [], "sahne": j}


def test_sahne_sinirlari_sureye_olceklenir(sm):
    s = [_sahne("forest", 0, 5, 0), _sahne("ocean waves", 5, 10, 1)]
    assert sm.sahne_sinirlari(s, 10.0) == [0.0, 5.0, 10.0]
    assert sm.sahne_sinirlari(s, 12.0) == pytest.approx([0.0, 6.0, 12.0])      # TTS uzattı
    assert sm.sahne_olaylari([s[0]]) == []                                      # tek sahne: sahne modu yok


def test_sahne_birlestirme_sabit_guc_ve_sizma_yok(sm):
    n, sinir = 10 * 48000, [0.0, 5.0, 10.0]
    rng = np.random.default_rng(3)
    p = []
    for i in range(2):
        a, b = sm.sahne_araligi(sinir, i, 10.0)
        p.append(rng.normal(0, 1, int(round((b - a) * 48000))).astype(np.float32))
    assert sm.sahne_araligi(sinir, 0, 10.0) == (0.0, pytest.approx(5.15))
    y = sm.sahne_birlestir(p, sinir, n)
    # 1. sahnenin sesi geçiş bittikten (5.15 sn) sonra hiç yok; 2. sahnenin sesi 4.85 sn'den önce yok
    a1, _ = sm.sahne_araligi(sinir, 1, 10.0)
    ia = int(round(a1 * 48000))
    assert np.allclose(y[:ia], p[0][:ia]) and np.allclose(y[int(5.15 * 48000) + 1:], p[1][int(0.3 * 48000) + 1:])
    g = lambda x: float(np.sqrt(np.mean(x ** 2)))
    gecis = y[int(4.9 * 48000):int(5.1 * 48000)]
    assert 0.85 < g(gecis) < 1.15                                              # eşit güç: çukur/tümsek yok


def test_sahne_basina_ayri_mmaudio_cagrisi(sm, tmp_path):
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=64x64:d=4:r=16", str(v)],
                   check=True)
    cagri = []

    def sahte_v2a(video, olaylar, sure):
        cagri.append(([o["sfx"] for o in olaylar], round(sure, 2), os.path.basename(video)))
        return np.random.default_rng(len(cagri)).normal(0, 0.05, int(round(sure * 48000))).astype(np.float32)

    sm.karistir(str(v), [_sahne("footsteps on leaves", 0, 2, 0), _sahne("ocean waves", 2, 4, 1),
                         {"sfx": "thunder", "mod": "an", "pencere": [2.5, 4.0]}], str(out), mmaudio=sahte_v2a)
    assert cagri == [(["footsteps on leaves"], 2.15, "sahne_0.mp4"),
                     (["ocean waves", "thunder"], 2.15, "sahne_1.mp4")]
    assert out.exists() and os.path.getsize(out) > 0


def test_sahne_modu_metin_motorunda_da_ayri(sm, tmp_path):
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=64x64:d=4:r=16", str(v)],
                   check=True)
    u = SahteUretici()
    sm.karistir(str(v), [_sahne("footsteps on leaves", 0, 2, 0), _sahne("ocean waves", 2, 4, 1)], str(out), u,
                mmaudio=False)
    assert out.exists() and os.path.getsize(out) > 0


def test_yalniz_adim_sesi_olan_sahne_karisimi_dusurmez(sm, tmp_path, monkeypatch):
    """Adım sesi ayrı izdeyken o sahnenin yatağı üretilmiyordu: birleştirme KeyError veriyordu."""
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=64x64:d=4:r=16", str(v)], check=True)

    def adim(video, olaylar, sure, uretici=None):
        olaylar[0]["adim_ayri"] = True
        return np.zeros(int(sure * sm.SR), np.float32)
    monkeypatch.setattr(sm, "adim_hazirla", adim)
    sm.karistir(str(v), [_sahne("footsteps", 0, 2, 0), _sahne("ocean waves", 2, 4, 1)], str(out), SahteUretici(), mmaudio=False)
    assert os.path.getsize(out) > 0


# ---------------------------------------------------------------- Faz E: sessiz görsel sahne
def test_oto_ortam_gorsel_tarifi_clap_gereklisine_girmez(sm):
    """'the sound of sunset over the sea' hiçbir yatakla eşleşmez: 3 deneme boşa gidiyordu (168 -> 463 sn)."""
    oto = {"sfx": "sunset over the sea", "mod": "ortam", "oto": True, "mekan": "dis"}
    gerekli, _ = sm.ses_qc_listeleri([oto, {"sfx": "thunder", "mod": "an"}])
    assert gerekli == ["thunder"]
    gerekli, yasak = sm.ses_qc_listeleri([{**oto, "sfx": "ocean_waves", "oto": False}])
    assert gerekli == ["ocean waves"]


def test_sessiz_gorsel_tarife_duyulabilir_ortam_ipucu(sm):
    t = sm.mmaudio_tarifi([{"sfx": "sunset over the sea, golden light", "mod": "ortam", "oto": True, "mekan": "dis"}])
    assert sm.SESSIZ_GORSEL_IPUCU in t
    for o in ({"sfx": "waves crashing on the beach", "mod": "ortam", "oto": True, "mekan": "dis"},   # sesli
              {"sfx": "candle on a table", "mod": "ortam", "oto": True, "mekan": "ic"},              # iç mekân
              {"sfx": "golden sunset", "mod": "ortam", "mekan": "dis"}):                             # istemci
        assert sm.SESSIZ_GORSEL_IPUCU not in sm.mmaudio_tarifi([o]), o


def test_sessiz_gorsel_sahnede_tek_mmaudio_denemesi(sm):
    """CLAP gerekli listesi boş + yasak yok: denetim atlanır, ek deneme yapılmaz."""
    cagri = []

    def sahte_v2a(video, olaylar, sure, tohum=42):
        cagri.append(tohum)
        return np.full(int(sure * 48000), 0.1, np.float32)

    def denetle(x, olaylar):
        gerekli, yasak = sm.ses_qc_listeleri(olaylar)
        return {"pass": not gerekli, "eksik": gerekli} if gerekli or yasak else {"pass": True, "skipped": True}

    sm.denetimli_v2a(sahte_v2a, "v.mp4", [{"sfx": "sunset", "mod": "ortam", "oto": True}], 2.0, denetle)
    assert cagri == [42]


# ---------------------------------------------------------------- Faz F Görev 1: retry + senkron
def test_clap_ek_deneme_varsayilani_bir(sm):
    """İstemci efekti (thunder) CLAP'ı hiç geçemezse en çok 2 MMAudio koşusu (eskiden 3)."""
    assert sm.MAX_SFX_RETRY == 1 and sm.SES_QC_DENEME == 1
    cagri = []

    def sahte_v2a(video, olaylar, sure, tohum=42):
        cagri.append(tohum)
        return np.full(int(sure * 48000), 0.1, np.float32)

    sm.denetimli_v2a(sahte_v2a, "v.mp4", [{"sfx": "thunder", "mod": "an"}], 1.0,
                     lambda x, o: {"pass": False, "eksik": ["thunder"], "error": "audio_missing"})
    assert cagri == [42, 42 + sm.SES_QC_SEED_ADIMI]


def test_sessiz_ipucu_zaman_ve_su_varsaymaz(sm):
    ipucu = sm.SESSIZ_GORSEL_IPUCU.lower()
    assert not any(w in ipucu for w in ("evening", "morning", "night", "water", "no music", "no voice"))


@pytest.mark.parametrize("metin,sesli", [
    ("a cathedral in the valley", False), ("red carpet in a hall", False), ("vast steppe at noon", False),
    ("icelandic glacier view", False), ("a card on the table", False),
    ("cars passing on a wet street", True), ("dog barking at the gate", True), ("leaves rustling", True),
    ("a woman running on the beach", True), ("soft breeze over the hill", True), ("ice cracking", True),
    ("rüzgarda sallanan ağaçlar", True), ("batan güneş", False), ("su birikintisi", True),
])
def test_sesli_tarif_kelime_siniri(sm, metin, sesli):
    assert sm.sesli_tarif_mi(metin) is sesli


def _pts_ofsetli_video(yol, sure=4.0, ofset=0.5, s="1280x720"):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc=s={s}:r=16:d={sure}",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-output_ts_offset", str(ofset), str(yol)], check=True)


def _akis(yol):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=start_time,duration", "-of", "csv=p=0", str(yol)], capture_output=True, text=True)
    bas, sure = r.stdout.strip().split(",")[:2]
    return float(bas), float(sure)


def test_sahne_parcasi_sifirdan_baslar_ve_sure_esit(sm, tmp_path):
    v = tmp_path / "v.mp4"
    _pts_ofsetli_video(v)
    assert sm.video_baslangici(str(v)) == pytest.approx(0.5, abs=0.01)
    yol = sm.sahne_parcasi(str(v), 1.85, 4.0, str(tmp_path / "p.mp4"))
    bas, sure = _akis(yol)
    assert bas == pytest.approx(0.0, abs=1e-3) and sure == pytest.approx(2.15, abs=1 / 16 + 1e-3)


def test_mmaudio_vekili_sifirdan_baslar(sm, tmp_path):
    v = tmp_path / "v.mp4"
    _pts_ofsetli_video(v, s="1920x1080")
    vekil = sm.mmaudio_kaynagi(str(v), str(tmp_path))
    assert vekil != str(v)
    bas, sure = _akis(vekil)
    assert bas == pytest.approx(0.0, abs=1e-3) and sure == pytest.approx(4.0, abs=0.05)


def test_mux_ses_filtresi_sifira_hizalar(sm):
    assert sm.ses_filtresi([]) == ["-af", "aresample=async=1:first_pts=0"]
    af = ["-af", "loudnorm=I=-16.0:TP=-1.5:LRA=11,aresample=48000"]
    assert sm.ses_filtresi(af) == ["-af", af[1] + ",aresample=async=1:first_pts=0"]


def test_karisim_sesi_sifirdan_baslar(sm, tmp_path):
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    _pts_ofsetli_video(v, s="128x72")
    sm.karistir(str(v), [{"sfx": "wind", "mod": "ortam"}], str(out), SahteUretici(), mmaudio=False)
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=start_time",
                        "-of", "csv=p=0", str(out)], capture_output=True, text=True)
    assert float(r.stdout.strip()) == pytest.approx(0.0, abs=0.03)


# --- Faz F: adım sesi tarifi + CLAP listesi etiketten (#271) -----------------------------------
def test_etiket_tarifi_zemin_ipucu_ekler(sm):
    assert sm.etiket_tarifi("footsteps", "parkta yürüyen adam, asfalt yol") == \
        "footsteps on pavement, shoe steps, clear step transients"
    assert sm.etiket_tarifi("footsteps", "karda yürüyen adam").startswith("footsteps in snow,")
    assert sm.etiket_tarifi("footsteps_running", "sahilde koşan adam").startswith("running footsteps on sand,")
    # zemin bilinmiyorsa yalın adım tarifi
    assert sm.etiket_tarifi("footsteps") == "footsteps, shoe steps, clear step transients"
    # adım dışı etiketler katalog betimlemesini kullanır
    assert "wave" in sm.etiket_tarifi("ocean_waves", "sahilde dalgalar").lower()


def test_etiket_clap_adi_kisa_ses_adi(sm):
    assert sm.etiket_clap_adi("footsteps") == "footsteps"
    assert sm.etiket_clap_adi("footsteps_running") == "footsteps running"   # katalogdaki kısa ses adı
    assert sm.etiket_clap_adi("ocean_waves") == "ocean waves"


def test_oto_yatak_tarifine_adim_sesi_girer(sm):
    """Kök neden: otomatik yatağın MMAudio metni yalnız görsel cümleydi ('parkta yürüyen bir adam'),
    içinde 'footsteps' geçmiyordu; MMAudio adım sesi üretmiyordu (r=0.037)."""
    olaylar = [{"sfx": "parkta yürüyen bir adam", "mod": "ortam", "oto": True, "etiket": ["footsteps"]}]
    t = sm.mmaudio_tarifi(olaylar)
    assert "footsteps on pavement" in t and "parkta yürüyen bir adam" in t
    assert "gentle breeze" not in t          # etiket varken nötr ipucu eklenmez


def test_oto_yatak_clap_listesi_yalniz_etiketten(sm):
    """Görsel cümle CLAP'ta hiçbir sesle eşleşmez: gerekli liste yalnız türetilen etiketlerden kurulur,
    etiket yoksa boş kalır (kapı her denemeyi 'eksik' sayıp süreyi 3 katına çıkarıyordu)."""
    gerekli, _ = sm.ses_qc_listeleri([{"sfx": "parkta yürüyen bir adam", "mod": "ortam", "oto": True,
                                       "etiket": ["footsteps"]}])
    assert gerekli == ["footsteps"]
    gerekli, _ = sm.ses_qc_listeleri([{"sfx": "batan güneş, kızıl gökyüzü", "mod": "ortam", "oto": True,
                                       "etiket": []}])
    assert gerekli == []
    # istemcinin/ayrıştırıcının verdiği gerçek etiket adları eskisi gibi aranır
    gerekli, _ = sm.ses_qc_listeleri([{"sfx": "thunder", "mod": "an"}])
    assert gerekli == ["thunder"]


def test_zemin_parke_kaldirima_dusmez(sm):
    """KK P2 (#278): TR 'park\\w*' deseni 'parke'yi yutuyordu."""
    assert sm._zemin("parke zeminde yürüyen bir adam") == "on a wooden floor"
    assert sm._zemin("parkta yürüyen adam") == "on pavement"
    assert sm._zemin("parkların içinde") == "on pavement"
    assert sm._zemin("mermer koridorda") == "on a tile floor"
    assert sm._zemin("ormanda yaprakların üstünde") == "on dry leaves"

# --- Faz F: sessiz üretimi yükseltme (normalize) koruması -------------------------------------
def _ugultu(n, seed=5):
    """Faz F sahne 2'nin taklidi: enerjisinin tamamına yakını 80 Hz altında, çok kısık."""
    t = np.arange(n) / 48000.0
    g = np.random.default_rng(seed).normal(0, 1, n)
    # 30 Hz civarına indirgenmiş gürültü + çok alçak taban
    y = np.convolve(g, np.ones(2400) / 2400, mode="same") * 0.004
    return (y + 0.0005 * np.sin(2 * np.pi * 30 * t)).astype(np.float32)


def test_ses_sagligi_ugultuyu_ayirt_eder(sm):
    saglikli = np.random.default_rng(1).normal(0, 0.05, 48000 * 2).astype(np.float32)
    ok, r, pay = sm.ses_sagligi(saglikli)
    assert ok and pay > 0.5, (r, pay)
    ok, r, pay = sm.ses_sagligi(_ugultu(48000 * 2))
    assert not ok and pay < 0.05, (r, pay)             # 250 Hz üstü enerji yok
    ok, r, pay = sm.ses_sagligi(np.zeros(48000, np.float32))
    assert not ok and r < sm.SES_TABAN_RMS


def test_olcekle_sessizligi_yukseltmez(sm):
    sessiz = np.full(48000, 1e-6, np.float32)
    assert sm.rms(sm.olcekle(sessiz, 0.1)) == pytest.approx(1e-6 * sm.NORMALIZE_TAVANI, rel=0.01)
    saglikli = np.random.default_rng(3).normal(0, 0.05, 48000).astype(np.float32)
    assert sm.rms(sm.olcekle(saglikli, 0.02)) == pytest.approx(0.02, rel=0.02)   # hedefe çekilir
    assert float(np.abs(sm.olcekle(np.zeros(4800, np.float32), 0.1)).max()) == 0.0


def test_olcekle_tavana_takilinca_uyarir(sm, capsys):
    """Y2 (#282): kazanç tavanı sessizce bağlamasın."""
    sm.olcekle(np.full(48000, 1e-3, np.float32), 0.1)
    out = capsys.readouterr().out
    assert "kazanç tavana takıldı" in out and "SFX_UYARI=" in out
    sm.olcekle(np.full(48000, 0.05, np.float32), 0.1)       # tavan altı: uyarı yok
    assert "kazanç tavana takıldı" not in capsys.readouterr().out


def test_sahne_esitleme_ortanca_rmse_gore(sm, tmp_path, monkeypatch):
    """Y2 (#282): sahneler sabit 1.0'a değil ortanca RMS'e eşitlenir; düşük genlikli sahne tavana takılmaz."""
    rng = np.random.default_rng(5)
    genlik = [0.004, 0.006]
    sirayla = iter(rng.normal(0, g, 48000 * 2).astype(np.float32) for g in genlik)
    monkeypatch.setattr(sm, "sahne_parcasi", lambda *a, **k: "x.mp4")
    monkeypatch.setattr(sm, "denetimli_v2a", lambda *a, **k: next(sirayla))
    monkeypatch.setattr(sm, "mmaudio_tarifi", lambda o: "t")
    yakalanan = {}
    monkeypatch.setattr(sm, "sahne_birlestir", lambda parcalar, sinir, n: yakalanan.setdefault("p", parcalar))
    sahne = [{"sfx": "a", "pencere": [0, 2]}, {"sfx": "b", "pencere": [2, 4]}]
    sm.sahne_v2a(object(), "k.mp4", sahne, sahne, 4.0, False, str(tmp_path))
    r = [sm.rms(p) for p in yakalanan["p"]]
    assert r[0] == pytest.approx(r[1], rel=0.02)            # eşitlendi
    assert r[0] == pytest.approx(0.005, rel=0.1)            # hedef ortanca, 1.0 değil


def test_sessiz_sahne_yukseltilmez_yedege_duser(sm, tmp_path, capsys):
    """HATA: sahne_v2a her sahneyi kendi RMS'ine bölüyordu; sessiz çıkan sahnenin DC/infrases tabanı
    tam seviyeye yükseliyordu (Faz F sahne 2: enerjinin %99,4'ü 150 Hz altında, duyulmaz uğultu)."""
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=64x64:d=4:r=16", str(v)],
                   check=True)
    u = SahteUretici()

    def sahte_v2a(video, olaylar, sure, tohum=42):
        n = int(round(sure * 48000))
        if "ocean" in olaylar[0]["sfx"]:
            return _ugultu(n)                                   # 2. sahne üretilemedi
        return np.random.default_rng(1).normal(0, 0.05, n).astype(np.float32)

    sm.karistir(str(v), [_sahne("footsteps on leaves", 0, 2, 0), _sahne("ocean waves", 2, 4, 1)], str(out),
                u, mmaudio=sahte_v2a)
    kayit = capsys.readouterr().out
    assert "SFX_UYARI=" in kayit and "üretilemedi" in kayit     # sessizce yutulmaz, işin uyarısına geçer
    assert u.cagri, "yedek metin motoruna düşülmedi"            # katalog motoru devreye girdi
    assert out.exists() and os.path.getsize(out) > 0


def test_saglikli_sahneler_yedege_dusmez(sm, tmp_path, capsys):
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=64x64:d=4:r=16", str(v)],
                   check=True)
    u = SahteUretici()
    sm.karistir(str(v), [_sahne("footsteps on leaves", 0, 2, 0), _sahne("ocean waves", 2, 4, 1)], str(out), u,
                mmaudio=lambda video, olaylar, sure, tohum=42:
                    np.random.default_rng(2).normal(0, 0.05, int(round(sure * 48000))).astype(np.float32))
    kayit = capsys.readouterr().out
    assert "SFX_UYARI=" not in kayit and u.cagri == []          # MMAudio yatağı olduğu gibi kullanıldı
    assert out.exists() and os.path.getsize(out) > 0


def test_tek_sahneli_sessiz_yatak_da_yakalanir(sm, tmp_path, capsys):
    v, out = tmp_path / "v.mp4", tmp_path / "o.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=64x64:d=3:r=16", str(v)],
                   check=True)
    u = SahteUretici()
    sm.karistir(str(v), [{"sfx": "ocean_waves", "mod": "ortam"}], str(out), u,
                mmaudio=lambda video, olaylar, sure, tohum=42: _ugultu(int(round(sure * 48000))))
    kayit = capsys.readouterr().out
    assert "SFX_UYARI=" in kayit and "MMAudio yatağı" in kayit and u.cagri


# --- Faz F: sessizce geçen katmanları görünür kıl ---------------------------------------------
def test_atlanan_clap_denetimi_gecti_diye_yazilmaz(sm, capsys):
    """Faz F raporundaki 'CLAP her iki sahnede de tek denemede geçti' satırı gerçekte liste_yok'tu:
    kapı hiçbir sesi aramamıştı. Atlananlar artık ATLANDI diye yazılıyor."""
    import numpy as np
    x = np.random.default_rng(1).normal(0, 0.05, 48000).astype(np.float32)
    sm.denetimli_v2a(lambda *a, **k: x, "v.mp4", [{"sfx": "wind", "mod": "ortam"}], 1.0,
                     lambda y, o: {"pass": True, "skipped": True, "reason": "liste_yok"})
    kayit = capsys.readouterr().out
    assert "ATLANDI (liste_yok)" in kayit and "geçti" not in kayit
    assert "SFX_UYARI=" not in kayit                 # boş liste kasıtlı olabilir: uyarı değil

    sm.denetimli_v2a(lambda *a, **k: x, "v.mp4", [{"sfx": "wind", "mod": "ortam"}], 1.0,
                     lambda y, o: {"pass": True, "skipped": True, "reason": "skorlayici_hatasi: cuda"})
    kayit = capsys.readouterr().out
    assert "ATLANDI (skorlayici_hatasi: cuda)" in kayit
    assert "SFX_UYARI=" in kayit                     # arıza: iş uyarısına geçer


def test_seviye_olculemezse_uyarir(sm, capsys):
    import numpy as np
    x = np.random.default_rng(2).normal(0, 0.05, 4800).astype(np.float32)
    mix, af = sm.yayin_seviyesi(x, olc=lambda _: None)
    assert af == [] and np.array_equal(mix, x)
    kayit = capsys.readouterr().out
    assert "SFX_UYARI=" in kayit and "yayın seviyesi ölçülemedi" in kayit


def test_video_baslangici_okunamazsa_uyarir(sm, tmp_path, capsys):
    bozuk = tmp_path / "bozuk.mp4"
    bozuk.write_bytes(b"degil")
    assert sm.video_baslangici(str(bozuk)) == 0.0
    kayit = capsys.readouterr().out
    assert "SFX_UYARI=" in kayit and "başlangıç zamanı okunamadı" in kayit


def test_katalog_yuklenemezse_tek_sefer_uyarir(sm, monkeypatch, capsys):
    import builtins
    gercek = builtins.__import__

    def sahte(ad, *a, **k):
        if ad == "mert_engine.audio.sfx":
            raise ImportError("katalog yok")
        return gercek(ad, *a, **k)

    monkeypatch.setattr(builtins, "__import__", sahte)
    monkeypatch.setattr(sm, "_KATALOG_UYARILDI", [])
    assert sm.sfx_katalogu() == {}
    assert sm.sfx_katalogu() == {}
    kayit = capsys.readouterr().out
    assert kayit.count("SFX_UYARI=") == 1 and "ses kataloğu yüklenemedi" in kayit
    assert sm.etiket_clap_adi("ocean_waves") == "ocean waves"      # etiket adına düşer, patlamaz
