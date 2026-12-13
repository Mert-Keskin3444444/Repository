"""H2 P2-C bulgusu (13 Ara): 4K'da gerçek ayrıntı 1440p'de bitiyordu — x2plus 720p'yi 2560x1440
yapıyor, sonra bicubic 1.5x gerilerek 3840x2160'a çıkılıyordu (ışıma tayfı tam f=0.667'de düzleşiyor).
Çözüm: x4plus ile 5120x2880, sonra 0.75x küçültme. Küçültme ayrıntıyı 4K Nyquist'ine kadar korur."""
import importlib.util
import os
import sys

import numpy as np
import pytest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HD60 = os.path.join(KOK, "video", "runpod", "hd60.py")


@pytest.fixture(scope="module")
def hd60(tmp_path_factory):
    """hd60.py bir betik: modül düzeyinde argparse + girdi kontrolü çalışır, bu yüzden gerçek bir
    video ve --sadece-bilgi benzeri bir yol yerine ağırlık seçimi fonksiyonunu kaynaktan alıyoruz."""
    pytest.importorskip("cv2")
    kaynak = open(HD60).read()
    bas = kaynak.index("W = \"/workspace/loras/RealESRGAN_x2plus.pth\"")
    son = kaynak.index("def esrgan(", kaynak.index("def esrgan_agirligi("))
    kare_topu_sonu = kaynak.index("\n", kaynak.index("ESRGAN_KARE_TOPU"))
    uyari_bas = kaynak.index("ESRGAN_YEDEK_UYARISI")
    uyari_son = kaynak.index("\n\n", uyari_bas)
    govde = kaynak[bas:kare_topu_sonu] + "\n" + kaynak[uyari_bas:uyari_son] + "\n\n" + \
        kaynak[kaynak.index("def esrgan_agirligi("):son]
    mod = type(sys)("hd60_agirlik")
    mod.__dict__["os"] = os
    exec(compile(govde, HD60, "exec"), mod.__dict__)
    return mod


def _agirlik(hd60, hedef, env, x4_var=True):
    return hd60.esrgan_agirligi(hedef, env=env, varsa=lambda yol: x4_var and yol == hd60.W_X4)


def test_4k_varsayilan_x4plus(hd60):
    yol, olcek, uyari = _agirlik(hd60, "4k", {})
    assert olcek == "x4" and yol == hd60.W_X4 and uyari is None


def test_1080p_x2plus_kalir(hd60):
    """1080p'de 720p -> 2560x1440 -> 1920x1080 zaten küçültme; x4'e gerek yok."""
    yol, olcek, uyari = _agirlik(hd60, "1080p", {})
    assert olcek == "x2" and yol == hd60.W and uyari is None


def test_eski_yol_bayrakla_geri_gelir(hd60):
    assert _agirlik(hd60, "4k", {"MERT_ESRGAN_OLCEK": "x2"})[1] == "x2"
    assert _agirlik(hd60, "1080p", {"MERT_ESRGAN_OLCEK": "x4"})[1] == "x4"


def test_agirlik_yoksa_is_uyarisi_doner(hd60, capsys):
    """x4plus yoksa x2'ye düşer ve iş uyarısı döner (sessiz değil)."""
    yol, olcek, uyari = _agirlik(hd60, "4k", {}, x4_var=False)
    assert (yol, olcek) == (hd60.W, "x2")
    assert uyari is not None and "x4plus" in uyari
    cikti = capsys.readouterr().out
    assert "ESRGAN_YEDEK=" in cikti


def test_bilinmeyen_bayrak_uyarir_ve_auto_olur(hd60, capsys):
    yol, olcek, _uyari = _agirlik(hd60, "4k", {"MERT_ESRGAN_OLCEK": "x3"})
    assert olcek == "x4"
    assert "MERT_ESRGAN_OLCEK" in capsys.readouterr().out


def test_parti_boyutu_a40_guvenli(hd60):
    """x2: 8 (ölçülmüş, 33.3 GB), x4: 2 (tutucu, ölçülmemiş — pod ölçümünden sonra yükseltilebilir)."""
    assert hd60.ESRGAN_KARE_TOPU["x2"] >= 8
    assert 1 <= hd60.ESRGAN_KARE_TOPU["x4"] <= 4


def test_1440tan_germek_ust_bandi_bosaltir():
    """Yöntem kanıtı: büyütücünün ÜRETTİĞİ ayrıntı kendi çıkış ölçeğinde durur.
    x4plus 2880p'de ayrıntı üretip 0.75x küçültülürse 4K Nyquist'ine kadar taşınır; x2plus'ın 1440p
    çıktısını 1.5x germek f=0.667 üstünü hiç dolduramaz (H2'nin ölçtüğü düzleşme tam orada)."""
    torch = pytest.importorskip("torch")
    rng = np.random.default_rng(0)
    # Büyütücünün 2880p'de ürettiği ayrıntılı kare (yüksek frekansı olan gerçek bir sinyal)
    ayrintili = torch.from_numpy(rng.random((1, 1, 720, 960), dtype=np.float32))

    def ust_band_payi(x):
        S = torch.fft.rfft2(x[0, 0].double()).abs()
        h, w = S.shape
        return float(S[int(h * 0.667):, int(w * 0.667):].sum() / S.sum())

    hedef = (540, 720)                       # 0.75x: 4K'nın modeli
    kucultulmus = torch.nn.functional.interpolate(ayrintili, size=hedef, mode="bicubic",
                                                  align_corners=False, antialias=True)
    # x2plus yolu: aynı bilgi 1440p'de duruyor (0.5x), sonra 1.5x geriliyor
    bitmis = torch.nn.functional.interpolate(ayrintili, scale_factor=0.5, mode="bicubic",
                                             align_corners=False, antialias=True)
    gerilmis = torch.nn.functional.interpolate(bitmis, size=hedef, mode="bicubic", align_corners=False)
    assert ust_band_payi(kucultulmus) > 2 * ust_band_payi(gerilmis)


def test_kurulum_ve_baslatma_x4plus_indiriyor():
    kurulum = open(os.path.join(KOK, "video", "runpod", "kurulum.sh")).read()
    baslat = open(os.path.join(KOK, "video", "runpod", "sunucu_baslat.sh")).read()
    for metin in (kurulum, baslat):
        assert "RealESRGAN_x4plus.pth" in metin
        assert "RealESRGAN_x4plus.pth.tmp" in metin, "yarım indirme kalıcı dosya olmamalı (tmp+mv)"
