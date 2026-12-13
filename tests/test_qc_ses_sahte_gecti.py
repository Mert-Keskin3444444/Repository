"""check_audio_content beş durumda hiç denetim yapmadan pass dönüyordu (Faz F: üç katman sessizce 'geçti').
pass=True korunur (üretim durmaz) ama denetlendi=False ve iş uyarısı ile 'geçti'den ayrılır."""
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "video", "runpod"))
import qc_kapisi as q  # noqa: E402

THR = dict(q.DEFAULT_THRESHOLDS)


def test_liste_yok_denetlenmedi_sayilir():
    r = q.check_audio_content("x.mp4", THR, None)
    assert r["pass"] is True and r["denetlendi"] is False and r["reason"] == "liste_yok"
    assert q.SES_DENETIM_KODU in q.ses_denetimi_uyarisi(r)


@pytest.mark.parametrize("neden", ["skorlayici_yok", "ses_cikarilamadi", "skorlayici_hatasi: boom", "clap_yok"])
def test_atlanan_her_durum_uyari_uretir(neden):
    r = {"pass": True, "skipped": True, "reason": neden}   # eski biçim (denetlendi alanı yok) de atlanmış sayılır
    assert q.ses_denetimi_uyarisi(r) is not None
    assert q.ses_denetimi_uyarisi(q._ses_atlandi(neden)) is not None


def test_ses_yok_ses_istenmediyse_uyarmaz():
    r = q._ses_atlandi("ses_yok")
    assert q.ses_denetimi_uyarisi(r, ses_bekleniyor=False) is None
    assert q.ses_denetimi_uyarisi(r, ses_bekleniyor=True) is not None


def test_gercek_denetim_uyari_vermez():
    assert q.ses_denetimi_uyarisi({"pass": True, "denetlendi": True, "windows": 3}) is None
    assert q.ses_denetimi_uyarisi({"pass": False, "denetlendi": True, "error": "audio_missing: x"}) is None
    assert q.ses_denetimi_uyarisi(None) is None


def test_skorlayici_calisinca_denetlendi_isaretlenir(monkeypatch):
    monkeypatch.setattr(q, "_ses_var_mi", lambda p: True)
    monkeypatch.setattr(q, "_ses_pencereleri", lambda p, d, s: ["a.wav", "b.wav"])
    r = q.check_audio_content("x.mp4", THR, lambda w, m: [0.5] * len(w), gerekli=["thunder"])
    assert r.get("denetlendi") is True and "skipped" not in r


def test_skorlayici_hatasi_denetlenmedi(monkeypatch):
    monkeypatch.setattr(q, "_ses_var_mi", lambda p: True)
    monkeypatch.setattr(q, "_ses_pencereleri", lambda p, d, s: ["a.wav"])

    def patlar(w, m):
        raise RuntimeError("cuda oom")
    r = q.check_audio_content("x.mp4", THR, patlar, gerekli=["thunder"])
    assert r["pass"] is True and r["denetlendi"] is False and "cuda oom" in r["reason"]
    assert q.ses_denetimi_uyarisi(r) is not None


def test_liste_yok_ses_istenmediyse_uyarmaz():
    assert q.ses_denetimi_uyarisi(q._ses_atlandi("liste_yok"), ses_bekleniyor=False) is None
    assert q.ses_denetimi_uyarisi(q._ses_atlandi("liste_yok"), ses_bekleniyor=True) is not None


def test_sunucu_vision_uyarisini_ise_yazar_ve_sessiz_asamada_uyari_istemez():
    kok = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "video", "runpod")
    srv = open(os.path.join(kok, "server_main.py"), encoding="utf-8").read()
    wrk = open(os.path.join(kok, "workers.py"), encoding="utf-8").read()
    assert 'vision.get("uyarilar")' in srv and "False)  # ses bu aşamada yok" in srv
    assert "ses_bekleniyor=ses_bekleniyor" in wrk


def test_uyari_vision_ozetinde_gorunur():
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "video"))
    import workers
    uyari = q.ses_denetimi_uyarisi(q._ses_atlandi("skorlayici_yok"))
    ozet = workers.vision_ozet({"pass": True, "uyarilar": [uyari], "ses_icerigi_denetlendi": False}, 1)
    assert ozet["uyarilar"] == [uyari] and ozet["ses_icerigi_denetlendi"] is False
