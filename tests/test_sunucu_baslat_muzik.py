"""Keko testi (14 Ara): /workspace/muzik yoktu ve yeni pod'a bazı ses modülleri hiç kopyalanmıyordu.
sunucu_baslat.sh: müzik kütüphanesi kurulumu + sunucunun/sfx_miks'in import ettiği tüm yerel modüller kopyalanır."""

import os
import re
import subprocess
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
SH = (KOK / "video" / "runpod" / "sunucu_baslat.sh").read_text(encoding="utf-8").replace("\\\n", " ")
RUNPOD = KOK / "video" / "runpod"


GLOB = 'for SRC in "$LOCAL_REPO"/video/runpod/*.py'     # #302: dinamik glob tüm modülleri kapsar


def _kopyalanir(ad):
    """Modül ya adıyla listede ya da dinamik glob kopyasıyla kapsanıyor (iki mekanizma da geçerli)."""
    return ad in SH or GLOB in SH


def _yerel_importlar(dosya):
    metin = (RUNPOD / dosya).read_text(encoding="utf-8")
    adlar = set(re.findall(r"^\s*(?:import|from)\s+(\w+)", metin, re.M))
    return {a for a in adlar if (RUNPOD / f"{a}.py").exists() and a != Path(dosya).stem}


def test_sfx_miks_in_yerel_modulleri_pod_a_kopyalanir():
    eksik = [m for m in _yerel_importlar("sfx_miks.py") if not _kopyalanir(f"{m}.py")]
    assert not eksik, f"sunucu_baslat.sh kopyalamıyor: {eksik}"


def test_server_main_in_muzik_modulu_kopyalanir():
    assert all(_kopyalanir(a) for a in ("muzik_kutuphanesi.py", "sahne_ses.py", "adim_senkron.py",
                                         "ses_kutuphanesi.py"))


def test_muzik_kurulumu_arka_planda_ve_idempotent():
    assert "tools/muzik_kutuphanesi/kurulum.sh" in SH
    kurulum = (KOK / "tools" / "muzik_kutuphanesi" / "kurulum.sh").read_text(encoding="utf-8")
    assert '.kurulum_tamam" ] && [ -s "$DIZIN/katalog.json" ]' in kurulum   # yalnız TAM tur bitince atlar
    assert 'date -u +%FT%TZ > "$DIZIN/.kurulum_tamam"' in kurulum             # yarım indirme devam eder
    assert "--onay" in kurulum and "onayli_idler.json" in kurulum


def test_onayli_idler_gecerli_ve_tekrarsiz():
    import json
    idler = json.loads((KOK / "tools" / "muzik_kutuphanesi" / "onayli_idler.json").read_text(encoding="utf-8"))
    assert len(idler) >= 30 and len(set(idler)) == len(idler)
    assert all(i.split(":", 1)[0] in ("archive", "opengameart", "commons") for i in idler)


def test_server_main_in_yerel_modulleri_pod_a_kopyalanir():
    # (ui, workers... da dâhil): server_main'in import ettiği her yerel modül $DEST'e kopyalanmalı
    eksik = [m for m in _yerel_importlar("server_main.py") if not _kopyalanir(f"{m}.py")]
    assert not eksik, f"sunucu_baslat.sh kopyalamıyor: {eksik}"


def test_yarim_kalan_kurulum_tamam_sayilmaz(tmp_path):
    """Kaynaklardan biri hata verince de işaret yazılıyordu: eksik kütüphane bir daha tamamlanmıyordu."""
    (tmp_path / "katalog.json").write_text('[{"id": "a"}]', encoding="utf-8")
    sahte = tmp_path / "py"
    betik = str(KOK / "tools" / "muzik_kutuphanesi" / "kurulum.sh")
    for govde, kod, isaret in (('case "$*" in *opengameart*) exit 1;; esac', 1, False), ("exit 0", 0, True)):
        sahte.write_text(f"#!/bin/sh\n{govde}\n", encoding="utf-8")
        sahte.chmod(0o755)
        r = subprocess.run(["bash", betik, str(sahte)], env={**os.environ, "MERT_MUZIK_DIZIN": str(tmp_path)},
                           capture_output=True, text=True)
        assert r.returncode == kod, r.stderr
        assert (tmp_path / ".kurulum_tamam").exists() is isaret
