"""sfx_miks: efektler doğru seviyede ve doğru anda (şimşek parlamasına hizalı) karışır."""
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
