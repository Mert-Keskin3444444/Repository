"""video/evrim birim testleri (GPU gerekmez)."""

import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
if str(KOK) not in sys.path:
    sys.path.insert(0, str(KOK))

from video.evrim import analiz_et, ders_cikar, hafizaya_yaz, rapor_metni  # noqa: E402


def test_evrim_qc_prompt_ve_tts_sorunlarini_yakalar(tmp_path):
    (tmp_path / "qc.jsonl").write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "id": "s1_01",
                        "ok": False,
                        "attempt": 1,
                        "metrics": {"motion_per_time": 1.1},
                        "issues": ["YAVAS CEKIM: hareket 1.1"],
                    }
                ),
                json.dumps(
                    {
                        "id": "s1_02",
                        "ok": True,
                        "attempt": 0,
                        "metrics": {"motion_per_time": 1.5},
                        "issues": [],
                    }
                ),
            ]
        ),
        encoding="utf-8",
    )
    (tmp_path / "prompts.json").write_text(
        json.dumps([{"id": "s1_01", "prompt": "a robot with no antenna walking"}]),
        encoding="utf-8",
    )
    (tmp_path / "captions.json").write_text(
        json.dumps({"captions": [{"t0": 1, "t1": 3, "text": "Adı Pıt."}]}),
        encoding="utf-8",
    )

    sonuc = analiz_et(str(tmp_path))
    kodlar = {b.kod for b in sonuc.bulgular}
    assert sonuc.klip_sayisi == 2
    assert sonuc.basarisiz_klip == 1
    assert sonuc.yeniden_uretim == 1
    assert "ORT_HAREKET_DUSUK" in kodlar
    assert "OLUMSUZ_IFADE_RISK" in kodlar
    assert "ISIK_KILIDI_EKSIK" in kodlar
    assert "KISA_TTS_REPLIK" in kodlar
    assert sonuc.skor < 100

    hafiza = tmp_path / "evrim_hafiza.jsonl"
    hafizaya_yaz(sonuc, str(hafiza))
    hafizaya_yaz(sonuc, str(hafiza))
    ders = ders_cikar(str(hafiza))
    assert ders["bolum_sayisi"] == 2
    assert ders["sik_hatalar"][0]["tekrar"] == 2

    metin = rapor_metni(sonuc, ders)
    assert "Evrim Analiz Raporu" in metin
    assert "Birikimli Evrim Hafızası" in metin


def test_evrim_temiz_bolum_100_puan(tmp_path):
    (tmp_path / "qc.jsonl").write_text(
        json.dumps(
            {
                "id": "s1_01",
                "ok": True,
                "attempt": 0,
                "metrics": {"motion_per_time": 4.2},
                "issues": [],
            }
        ),
        encoding="utf-8",
    )
    (tmp_path / "prompts.json").write_text(
        json.dumps(
            [
                {
                    "id": "s1_01",
                    "prompt": "NIGHT SCENE. Wide shot of a cute orange robot walking forward.",
                }
            ]
        ),
        encoding="utf-8",
    )
    (tmp_path / "captions.json").write_text(
        json.dumps(
            {
                "captions": [
                    {"t0": 1, "t1": 5, "text": "Bulut denizinde küçük bir fener bekçisi yaşardı."}
                ]
            }
        ),
        encoding="utf-8",
    )

    sonuc = analiz_et(str(tmp_path))
    assert sonuc.bulgular == []
    assert sonuc.skor == 100
