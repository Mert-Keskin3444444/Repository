"""FAZ K Madde 3 (RIFE kısmı): model_yukle genel yedek düşmesi.

Daha önce model_yukle yalnız VARSAYILAN_MODEL'in ("4.26") kendi adı istenip de dosyası eksikse
(pratikte hiçbir zaman gerçek bir düşme olmayan, neredeyse no-op bir dal) yedeğe düşüyordu; "4.25"
ya da "4.26-heavy" gibi BAŞKA bir model istenip kurulu değilse sys.exit ile süreç çöküyordu. Artık
ANY eksik model (kurulumla her zaman gelen "4.26" hariç) ESRGAN x4plus/x2plus deseniyle aynı şekilde
"[!]"+"RIFE_MODEL_YEDEK=" uyarısıyla "4.26"ya güvenle düşer.

Not: varsayılan modeli "4.26-heavy"ye yükseltmek de denendi, ama pod A/B'si (Y1, 14 Ara, faz_j.md)
netlik/ghosting farkının ölçüm gürültüsü altında (~%0.1) ve ~3x+ daha yavaş olduğunu gösterdi —
kanıtsız varsayılan değişikliği geri alındı, VARSAYILAN_MODEL "4.26" kalıyor; "4.26-heavy" yalnız
--rife-model ile ELLE seçilebilir, artık kurulu değilse de sys.exit yerine güvenle düşer. GPU'suz:
gerçek IFNet/flownet yerine parametresiz sahte bir ağ ve boş state_dict kullanılır."""
import importlib
import sys
from pathlib import Path

import pytest

torch = pytest.importorskip("torch")

RUNPOD = Path(__file__).resolve().parent.parent / "video" / "runpod"


@pytest.fixture
def ri(monkeypatch):
    monkeypatch.syspath_prepend(str(RUNPOD))
    sys.modules.pop("rife_interp", None)
    import rife_interp
    importlib.reload(rife_interp)
    return rife_interp


def _sahte_model_klasoru(kok, ad):
    d = kok / ad
    d.mkdir(parents=True)
    (d / "IFNet_HDv3.py").write_text(
        "import torch.nn as nn\n"
        "class IFNet(nn.Module):\n"
        "    def __init__(self):\n"
        "        super().__init__()\n"
    )
    torch.save({}, d / "flownet.pkl")  # parametresiz ağ -> boş state_dict strict=True ile uyumlu
    return d


def test_varsayilan_model_hala_4_26(ri):
    """Pod A/B'si (faz_j.md) 4.26-heavy'ye geçişi reddetti: varsayılan değişmedi."""
    assert ri.VARSAYILAN_MODEL == "4.26"


def test_eksik_4_26_heavy_guvenle_4_26ya_duser(ri, monkeypatch, tmp_path, capsys):
    """İstenen model (4.26-heavy) kurulu değilse artık sys.exit DEĞİL, 4.26'ya düşer + uyarı basılır."""
    kok_426 = tmp_path / "repo426"
    _sahte_model_klasoru(kok_426, "train_log")
    monkeypatch.setitem(ri.MODELS, "4.26", str(kok_426 / "train_log"))
    monkeypatch.setitem(ri.MODELS, "4.26-heavy", str(tmp_path / "yok" / "4.26-heavy"))  # kurulu değil

    net, d, uyari = ri.model_yukle("4.26-heavy", torch.device("cpu"))

    assert d == str(kok_426 / "train_log")
    assert uyari is not None and "4.26-heavy" in uyari
    cikti = capsys.readouterr().out
    assert "RIFE_MODEL_YEDEK=" in cikti and "[!]" in cikti


def test_eksik_4_25_de_duser_sadece_varsayilan_ad_degil(ri, monkeypatch, tmp_path):
    """Eski davranış yalnız VARSAYILAN_MODEL'in kendi adını kapsıyordu; artık 4.25 gibi BAŞKA
    bir model istenip kurulu olmasa da aynı güvenli yedek çalışır (asıl düzeltilen kusur)."""
    kok_426 = tmp_path / "repo426"
    _sahte_model_klasoru(kok_426, "train_log")
    monkeypatch.setitem(ri.MODELS, "4.26", str(kok_426 / "train_log"))
    monkeypatch.setitem(ri.MODELS, "4.25", str(tmp_path / "yok" / "4.25"))

    net, d, uyari = ri.model_yukle("4.25", torch.device("cpu"))
    assert d == str(kok_426 / "train_log") and uyari is not None


def test_kurulu_model_dogrudan_yuklenir_uyarisiz(ri, monkeypatch, tmp_path):
    kok = tmp_path / "heavy"
    agir = _sahte_model_klasoru(kok, "4.26-heavy")
    monkeypatch.setitem(ri.MODELS, "4.26-heavy", str(agir))

    net, d, uyari = ri.model_yukle("4.26-heavy", torch.device("cpu"))
    assert d == str(agir) and uyari is None


def test_hicbir_model_yoksa_hala_sys_exit(ri, monkeypatch, tmp_path):
    """Yedek (4.26) de kurulu değilse eski güvenlik ağı korunur: sessizce devam etmek yerine çıkış."""
    monkeypatch.setitem(ri.MODELS, "4.26", str(tmp_path / "yok" / "train_log"))
    monkeypatch.setitem(ri.MODELS, "4.26-heavy", str(tmp_path / "yok" / "4.26-heavy"))
    with pytest.raises(SystemExit):
        ri.model_yukle("4.26-heavy", torch.device("cpu"))


def test_hd60_worker_rife_model_yedek_uyarisini_tasir(monkeypatch, tmp_path):
    """workers._hd60_worker, hd60.py (ve onun çağırdığı rife_interp.py) stdout'undaki
    RIFE_MODEL_YEDEK= satırını ESRGAN_YEDEK= ile aynı iş-uyarısı kanalına taşımalı."""
    pytest.importorskip("torch")
    pytest.importorskip("PIL")
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    sys.modules.pop("workers", None)
    import workers

    class SahteSonuc:
        stdout = (
            b"UPSCALER=esrgan\n"
            b"ESRGAN_YEDEK=x4plus yok, x2plus kullanildi\n"
            b"RIFE_MODEL_YEDEK=4.26-heavy yok, 4.26 kullanildi\n"
        )
    monkeypatch.setattr(workers.subprocess, "run", lambda cmd, **kw: SahteSonuc())
    giris = tmp_path / "v.mp4"
    giris.write_bytes(b"x")
    _, upscaler, uyari = workers._hd60_worker(str(giris), "4k")
    assert upscaler == "esrgan"
    assert "x4plus yok" in uyari and "4.26-heavy yok" in uyari and "; " in uyari


def test_hd60_worker_tek_rife_uyarisi_de_dogru_tasinir(monkeypatch, tmp_path):
    pytest.importorskip("torch")
    pytest.importorskip("PIL")
    monkeypatch.syspath_prepend(str(RUNPOD.parent))
    monkeypatch.syspath_prepend(str(RUNPOD))
    sys.modules.pop("workers", None)
    import workers

    class SahteSonuc:
        stdout = b"UPSCALER=esrgan\nRIFE_MODEL_YEDEK=4.25 yok, 4.26 kullanildi\n"
    monkeypatch.setattr(workers.subprocess, "run", lambda cmd, **kw: SahteSonuc())
    giris = tmp_path / "v.mp4"
    giris.write_bytes(b"x")
    _, _, uyari = workers._hd60_worker(str(giris), "1080p")
    assert uyari == "4.25 yok, 4.26 kullanildi"


def test_hd60_rife_model_varsayilani_senkron():
    """hd60.py'nin --rife-model argparse varsayılanı rife_interp.VARSAYILAN_MODEL ile aynı olmalı,
    ikisi ileride tekrar ayrışmasın diye kaynaktan okunur (statik, GPU'suz)."""
    kaynak = (RUNPOD / "hd60.py").read_text(encoding="utf-8")
    assert '"--rife-model", default=os.environ.get("RIFE_MODEL", "4.26")' in kaynak
