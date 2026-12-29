"""El yargıcı (otonom_el): bozuk el ele verilsin, yargıç açılamazsa iş sürsün. Ağların kendisi testte inmez."""
import hashlib
import io
import sys

import numpy as np
import pytest
from conftest import VIDEO_ROOT
from PIL import Image

sys.path.insert(0, str(VIDEO_ROOT))

import otonom_el as e  # noqa: E402


def _avuc_ciktisi(*avuclar):
    """Avuç ağının çıktısı: [(orta x, orta y, kenar, puan)] 0-1 arası; noktalar avuç dibinden (sağda) orta parmağın köküne (solda) uzanır."""
    kutu, puan = np.zeros((1, 2016, 18), np.float32), np.full((1, 2016, 1), -9, np.float32)
    for x, y, kenar, p in avuclar:
        n = int(np.argmin(np.hypot(*(e._capalar() - (x, y)).T)))
        kayma = np.array([x, y]) - e._capalar()[n]
        kutu[0, n, :4] = [*(kayma * 192), kenar * 192, kenar * 192]
        nokta = np.tile(kayma, (7, 1))
        nokta[0] += (kenar / 2, 0)
        nokta[2] -= (kenar / 2, 0)
        kutu[0, n, 4:] = (nokta * 192).ravel()
        puan[0, n] = np.log(p / (1 - p))
    return [kutu, puan]


@pytest.fixture
def aglar(monkeypatch):
    """Sahte ağlar: avuçlar listedekiler, eklem ağına giden kırpıklar kaydedilir ve güveni ortadaki rengin kırmızısıdır."""
    kayit = {"avuc": [], "eklem": [], "ters": False}

    def calistir(ag, girdi):
        if ag == "avuc":
            cikti = _avuc_ciktisi(*kayit["avuc"])
            return cikti[::-1] if kayit["ters"] else cikti
        kayit["eklem"].append(girdi)
        return [np.zeros((1, 63)), np.array([[girdi[112, 112, 0]]]), None, None]
    monkeypatch.setattr(e, "_aglar", lambda: ("avuc", "eklem"))
    monkeypatch.setattr(e, "_calistir", calistir)
    return kayit


def _kare(*kirmizi):
    kare = Image.new("RGB", (400, 800), (10, 10, 10))
    for kutu, k in kirmizi:
        kare.paste((k, 200, 0), kutu)
    return kare


@pytest.mark.parametrize("ters", [False, True])
def test_kutudaki_elin_puani_okunur_yandaki_elinki_karismaz(aglar, ters):
    aglar.update(avuc=[(0.5, 0.5, 0.2, 0.9), (0.85, 0.5, 0.2, 0.95), (0.52, 0.5, 0.2, 0.8)], ters=ters)         # üçüncüsü aynı elin ikinci kutusu
    kare = _kare(((150, 350, 200, 400), 51), ((200, 350, 260, 400), 255))
    assert e.puan(kare, (150, 350, 200, 400)) == pytest.approx(0.2, abs=0.02)
    assert len(aglar["eklem"]) == 1


def test_avuc_bulunmayan_el_sifir_alir(aglar):
    assert e.puan(_kare(), (150, 350, 200, 400)) == 0
    aglar["avuc"] = [(0.5, 0.5, 0.2, 0.05)]
    assert e.puan(_kare(), (150, 350, 200, 400)) == 0 and not aglar["eklem"]


def test_el_parmaklari_yukari_bakacak_bicimde_donduruluyor(aglar):
    """Sola uzanan elin parmakları kırpıkta yukarı gelir: soldaki kırmızı şerit üstte görünmeli."""
    resim = np.zeros((512, 512, 3), np.uint8)
    resim[236:276, 130:200] = (250, 0, 0)
    e.eklem_guveni(resim, np.array([[306, 256], [256, 256], [206, 256], [256, 236], [256, 276], [256, 256], [256, 256]], float))
    kirpik = aglar["eklem"][0][..., 0]
    assert kirpik.shape == (224, 224) and kirpik[:100].sum() > 100 * kirpik[124:].sum() + 100 and kirpik.max() == pytest.approx(250 / 255, abs=0.02)


def test_karenin_kenarindaki_el_de_olculur(aglar):
    aglar["avuc"] = [(0.12, 0.12, 0.2, 0.9)]
    assert e.puan(_kare(((0, 0, 60, 60), 255)), (0, 0, 40, 40)) > 0.9


def test_inen_dosyanin_ozeti_tutmazsa_yargic_kullanilmaz(tmp_path, monkeypatch, capsys):
    inen = []
    monkeypatch.setattr(e, "KLASOR", str(tmp_path / "loras"))
    monkeypatch.setattr(e.urllib.request, "urlopen", lambda url, timeout: inen.append(url) or io.BytesIO(b"ag"))
    assert open(e.yolu("ag", hashlib.sha256(b"ag").hexdigest()), "rb").read() == b"ag"
    e.yolu("ag", hashlib.sha256(b"ag").hexdigest())
    assert len(inen) == 1                       # ikinci kez inmez
    with pytest.raises(RuntimeError):
        e.yolu("baska", "0" * 64)
    e.hazir.cache_clear()
    e._aglar.cache_clear()
    assert e.hazir() is False and e.hazir() is False and capsys.readouterr().out.count("el yargıcı açılamadı") == 1
    assert all(f"/{ad}/resolve/{surum}/{ad}_" in inen[-1] for ad, _, surum in [e.AVUC]) and "/main/" not in inen[-1]        # sürüm sabit: depo değişse de aynı dosya iner
    assert len(inen) == 3                       # açılamayan yargıç aynı işte bir daha denenmez
    e.hazir.cache_clear()
