"""Üretilen bölümün QC kayıtlarını, promptlarını ve final MP4 dosyasını otomatik denetler."""

from __future__ import annotations

import json
import os
import re
import subprocess
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any

# Hızlı modda (LightX2V 4 adım) negatif ifadeler ters etki yapabiliyor.
_OLUMSUZ_PROMPT_KALIBI = re.compile(
    r"\b(no\s+antenna|no\s+hat|no\s+chest\s+light|never\s+angry|no\s+squashing)\b",
    re.IGNORECASE,
)


@dataclass
class Bulgu:
    seviye: str  # "KRITIK" | "UYARI" | "BILGI"
    kategori: str  # "video" | "ses" | "hareket" | "prompt" | "tts"
    kod: str
    mesaj: str
    oneri: str


@dataclass
class BolumAnalizi:
    zaman: str
    klasor: str
    video_yolu: str
    klip_sayisi: int = 0
    basarisiz_klip: int = 0
    yeniden_uretim: int = 0
    ort_hareket: float = 0.0
    bulgular: list[Bulgu] = field(default_factory=list)
    meta: dict[str, Any] = field(default_factory=dict)

    @property
    def skor(self) -> int:
        puan = 100
        for b in self.bulgular:
            if b.seviye == "KRITIK":
                puan -= 20
            elif b.seviye == "UYARI":
                puan -= 7
        return max(0, puan)

    def to_dict(self) -> dict[str, Any]:
        veri = asdict(self)
        veri["skor"] = self.skor
        return veri


def _ffprobe_oku(video_yolu: str) -> dict[str, Any] | None:
    if not video_yolu or not os.path.exists(video_yolu):
        return None
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels",
        "-show_entries",
        "format=duration,size",
        "-of",
        "json",
        video_yolu,
    ]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, check=True, timeout=15)
        return json.loads(r.stdout)
    except Exception:
        return None


def _video_ve_ses_denetle(video_yolu: str, bulgular: list[Bulgu], meta: dict[str, Any]) -> None:
    veri = _ffprobe_oku(video_yolu)
    if veri is None:
        if video_yolu:
            bulgular.append(
                Bulgu(
                    seviye="UYARI",
                    kategori="video",
                    kod="VIDEO_OKUNAMADI",
                    mesaj=f"Final video ffprobe ile okunamadı: {video_yolu}",
                    oneri="Dosyanın tam yazıldığını ve ffprobe'un PATH'te olduğunu kontrol edin.",
                )
            )
        return

    streams = veri.get("streams", [])
    v_st = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_st = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fmt = veri.get("format", {})

    if v_st:
        w = int(v_st.get("width", 0))
        h = int(v_st.get("height", 0))
        fps_raw = str(v_st.get("r_frame_rate", "0/1"))
        num, den = (fps_raw.split("/") + ["1"])[:2]
        fps = float(num) / float(den) if float(den) else 0.0
        meta["video"] = {"width": w, "height": h, "fps": round(fps, 2)}

        if (w, h) != (1080, 1920):
            bulgular.append(
                Bulgu(
                    seviye="UYARI",
                    kategori="video",
                    kod="COZUNURLUK_SHORTS_DISI",
                    mesaj=f"Çözünürlük {w}x{h}; Shorts standardı 1080x1920.",
                    oneri="Aşama C (hd60.py / RealESRGAN) 1080x1920 hedefiyle çalıştırılmalı.",
                )
            )
        if fps and fps < 59.0:
            bulgular.append(
                Bulgu(
                    seviye="UYARI",
                    kategori="video",
                    kod="FPS_DUSUK",
                    mesaj=f"Kare hızı {fps:.2f} fps; hedef 60 fps.",
                    oneri="RIFE 4.26 interpolasyonunun çalıştığını ve assemble.py --fps 60 verildiğini doğrulayın.",
                )
            )

    if a_st is None:
        bulgular.append(
            Bulgu(
                seviye="UYARI",
                kategori="ses",
                kod="SES_YOK",
                mesaj="Videoda ses akışı bulunamadı.",
                oneri="anlatim.py miks çıktısını assemble.py --audio ile bağlayın.",
            )
        )
    else:
        sr = int(a_st.get("sample_rate", 0))
        meta["ses"] = {"sample_rate": sr, "channels": a_st.get("channels", 0)}
        if sr and sr != 48000:
            bulgular.append(
                Bulgu(
                    seviye="UYARI",
                    kategori="ses",
                    kod="ORNEKLEME_HIZI_FARKLI",
                    mesaj=f"Ses örnekleme hızı {sr} Hz; sosyal medya standardı 48000 Hz.",
                    oneri="assemble.py final ffmpeg komutuna -ar 48000 ekleyin.",
                )
            )

    if fmt.get("duration"):
        meta["sure_sn"] = round(float(fmt["duration"]), 2)


def _qc_denetle(klasor: str, sonuc: BolumAnalizi) -> None:
    qc_yolu = os.path.join(klasor, "qc.jsonl")
    if not os.path.exists(qc_yolu):
        return
    hareketler: list[float] = []
    gorulen_id: set[str] = set()
    sorun_sayac: dict[str, int] = {}

    with open(qc_yolu, encoding="utf-8") as f:
        for satir in f:
            satir = satir.strip()
            if not satir:
                continue
            try:
                kayit = json.loads(satir)
            except json.JSONDecodeError:
                continue
            cid = str(kayit.get("id", ""))
            if cid:
                gorulen_id.add(cid)
            if int(kayit.get("attempt", 0)) > 0:
                sonuc.yeniden_uretim += 1
            if not kayit.get("ok", True):
                sonuc.basarisiz_klip += 1
            met = kayit.get("metrics") or {}
            if "motion_per_time" in met:
                hareketler.append(float(met["motion_per_time"]))
            for issue in kayit.get("issues", []):
                anahtar = issue.split(":", 1)[0].strip()
                sorun_sayac[anahtar] = sorun_sayac.get(anahtar, 0) + 1

    sonuc.klip_sayisi = len(gorulen_id)
    if hareketler:
        sonuc.ort_hareket = round(sum(hareketler) / len(hareketler), 2)
        if sonuc.ort_hareket < 2.0:
            sonuc.bulgular.append(
                Bulgu(
                    seviye="KRITIK",
                    kategori="hareket",
                    kod="ORT_HAREKET_DUSUK",
                    mesaj=f"Ortalama hareket skoru {sonuc.ort_hareket}; yavaş çekim riski yüksek.",
                    oneri="I2V üretimini doğal 480p'de yapın ve kamera hareketini promptun başına alın.",
                )
            )

    for tur, adet in sorted(sorun_sayac.items(), key=lambda kv: -kv[1]):
        seviye = "KRITIK" if adet >= 2 else "UYARI"
        sonuc.bulgular.append(
            Bulgu(
                seviye=seviye,
                kategori="hareket",
                kod=f"QC_{re.sub(r'[^A-Z0-9]+', '_', tur.upper()).strip('_')}",
                mesaj=f"QC sorunu '{tur}' bu bölümde {adet} kez tekrarlandı.",
                oneri="Aynı sorun tekrar ediyorsa ilgili prompt şablonunu ve seed aralığını güncelleyin.",
            )
        )


def _prompt_denetle(klasor: str, bulgular: list[Bulgu]) -> None:
    prompts_yolu = os.path.join(klasor, "prompts.json")
    if not os.path.exists(prompts_yolu):
        return
    try:
        klipler = json.load(open(prompts_yolu, encoding="utf-8"))
    except Exception:
        return
    if not isinstance(klipler, list):
        return

    olumsuz_sayisi = 0
    isik_eksik = 0
    for klip in klipler:
        p = str(klip.get("prompt", ""))
        if _OLUMSUZ_PROMPT_KALIBI.search(p):
            olumsuz_sayisi += 1
        if not any(k in p.upper() for k in ("NIGHT SCENE", "DAY SCENE", "LIGHTING", "GOLDEN HOUR")):
            isik_eksik += 1

    if olumsuz_sayisi:
        bulgular.append(
            Bulgu(
                seviye="UYARI",
                kategori="prompt",
                kod="OLUMSUZ_IFADE_RISK",
                mesaj=f"{olumsuz_sayisi} klipte hızlı modda ters tepebilecek olumsuz ifade bulundu.",
                oneri="'no antenna' / 'never angry' yerine pozitif tarif kullanın (ör. 'smooth dome top, wide happy eyes').",
            )
        )
    if isik_eksik:
        bulgular.append(
            Bulgu(
                seviye="UYARI",
                kategori="prompt",
                kod="ISIK_KILIDI_EKSIK",
                mesaj=f"{isik_eksik} klipte açık ışık/zaman kilidi bulunamadı.",
                oneri="Her klibin en başına ortak ışık kilidini (ör. NIGHT SCENE / DAY SCENE) sabitleyin.",
            )
        )


def _altyazi_tts_denetle(klasor: str, bulgular: list[Bulgu]) -> None:
    cap_yolu = os.path.join(klasor, "captions.json")
    if not os.path.exists(cap_yolu):
        return
    try:
        veri = json.load(open(cap_yolu, encoding="utf-8"))
    except Exception:
        return
    replikler = veri.get("captions", []) if isinstance(veri, dict) else []
    kisa = [
        r.get("text", "")
        for r in replikler
        if len(str(r.get("text", "")).split()) < 3
    ]
    if kisa:
        bulgular.append(
            Bulgu(
                seviye="UYARI",
                kategori="tts",
                kod="KISA_TTS_REPLIK",
                mesaj=f"{len(kisa)} replik 3 kelimeden kısa (TTS kuyruk yankısı/tekrarı riski): {kisa[0]!r}",
                oneri="Replikleri en az 3-4 kelimelik doğal cümlelere tamamlayın veya otomatik kuyruk kırpmayı açık tutun.",
            )
        )


def analiz_et(klasor: str, video_yolu: str = "") -> BolumAnalizi:
    """Bölüm klasörünü ve (varsa) final MP4 dosyasını uçtan uca analiz eder."""
    tam_klasor = os.path.abspath(klasor)
    tam_video = os.path.abspath(video_yolu) if video_yolu else ""
    if not tam_video and os.path.isdir(tam_klasor):
        mp4ler = [
            os.path.join(tam_klasor, f)
            for f in os.listdir(tam_klasor)
            if f.endswith(".mp4")
        ]
        if mp4ler:
            mp4ler.sort(key=lambda p: os.path.getmtime(p), reverse=True)
            tam_video = mp4ler[0]

    sonuc = BolumAnalizi(
        zaman=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        klasor=tam_klasor,
        video_yolu=tam_video,
    )
    _video_ve_ses_denetle(tam_video, sonuc.bulgular, sonuc.meta)
    _qc_denetle(tam_klasor, sonuc)
    _prompt_denetle(tam_klasor, sonuc.bulgular)
    _altyazi_tts_denetle(tam_klasor, sonuc.bulgular)
    return sonuc
