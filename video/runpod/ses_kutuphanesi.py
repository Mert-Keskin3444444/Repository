"""Hazır ses efekti kütüphanesi: katalog okuma, sahneye göre otomatik eşleştirme,
seviye getirme ve döngüleme.

Neden: üretim motorları (MMAudio / AudioLDM2 / Stable Audio) bazen işe yarar ses
üretmiyor. 13 Aralık Faz F testinde sahne 2'nin üretimi neredeyse sessiz çıktı ve
karıştırıcı o sessizliği kendi RMS'ine bölerek tam seviyeye yükseltti. Bu modül o
boşluğun **tabanı**: lisansı belgelenmiş hazır kayıtlardan tarife en uygun olanı
seçer. Üretim yolunu kaldırmaz, onun altına güvenli zemin koyar.

Tasarım kararları (sfx_miks.py içindeki ilk `kutuphane` motorunun kusurlarına karşı):
  * Gömmeler **önceden** hesaplanır (`gomme.npy`). Çalışma anında yalnız bir metin
    gömmesi + tek matris çarpımı olur; kütüphane büyüdükçe seçim yavaşlamaz.
  * Seçim `argmax` değil, **tohumlu top-k**: aynı tarif her videoda aynı klibi
    vermez, ama aynı tohum aynı sonucu verir (yeniden üretilebilirlik).
  * **Eşik var.** Benzerlik eşiğin altındaysa klip DÖNDÜRÜLMEZ; `None` döner ve
    sebep `uyarilar` listesine yazılır. Sessizce "idare etme" yok.
  * Seviye, klibin **ölçülmüş** LUFS'una göre getirilir (katalogda yazılı). Sessiz
    bir klibin uğultusunu tam seviyeye çıkarmak bu yolda mümkün değil: kazanç
    sınırlı ve sessiz klipler indeksleme sırasında zaten kataloğa girmez.
  * Lisans beyaz listesi dışındaki hiçbir klip yüklenmez (denetim izi: her kayıtta
    `kaynak` ve `kaynak_id` zorunlu).

Kullanım (kütüphane dizini: MERT_SFX_KUTUPHANE, varsayılan /workspace/sfx_kutuphane):

    from ses_kutuphanesi import Kutuphane
    kut = Kutuphane.yukle()                      # katalog yoksa RuntimeError
    x = kut.uret("footsteps on wet asphalt", saniye=5.0, tohum=42,
                 kategori="footsteps", tip="nokta")
    print(kut.uyarilar)                          # işe yazılacak uyarılar
"""

from __future__ import annotations

import json
import math
import os
import random
import subprocess

import numpy as np

SR = 48000

# sfx_miks.KUTUPHANE_LISANSLAR ile aynı anlam; burada yazım farkları da kabul edilir.
LISANS_BEYAZ = {"cc0", "cc0-1.0", "cc0 1.0", "cc01.0", "public domain", "kendi",
                # PDM-1.0: Public Domain Mark. CC0 bir hak feragati, PDM ise "bilinen
                # telif yok" beyanıdır — ayrı kodla tutulur ki denetlenebilsin ve
                # gerekirse tek sorguyla ayıklanabilsin (MERT_SFX_PDM=0 toplamaz).
                "pdm-1.0"}
# 2. kademe: ürüne gömülü ticari kullanıma izinli ama CC0 olmayan kaynaklar
# (ör. Sonniss GDC bundle: gömülü dağıtım serbest, kliplerin tek tek yeniden
# dağıtımı yasak). Varsayılan KAPALI; MERT_SFX_KUTUPHANE_KADEME2=1 ile açılır.
LISANS_KADEME2 = {"sonniss", "sonniss-gdc"}

VARSAYILAN_DIZIN = os.environ.get("MERT_SFX_KUTUPHANE", "/workspace/sfx_kutuphane")
KATALOG_ADI = "katalog.json"
GOMME_ADI = "gomme.npy"

# Benzerlik eşiği. laion/clap-htsat-unfused kosinüsünde iyi eşleşme tipik olarak
# 0.25-0.45, alakasız eşleşme 0.00-0.15 bandında. KALİBRE EDİLMEDİ: gerçek katalog
# üretildikten sonra ölçülüp güncellenecek (bkz. docs/ses_kutuphanesi.md).
VARSAYILAN_ESIK = float(os.environ.get("MERT_SFX_KUTUPHANE_ESIK", "0.15"))
# Parser kanonik kategoriyi verdiyse kategori OTORİTEDİR: CLAP yalnız o kategorinin
# içinden en uygununu SIRALAR, veto etmez. Yoksa "sahnede yürüyen adam var ama CLAP
# bizim İngilizce tarifimizi beğenmedi" diye ayak sesi hiç konmaz — Faz F'deki
# boşluğun aynısı. Bu değer veto değil, UYARI tabanı: altında kalınca kodlu uyarı
# yazılır (kategori içi klipler tarifle uyuşmuyor → kütüphane zayıf).
KATEGORI_UYARI_TABANI = float(os.environ.get("MERT_SFX_KUTUPHANE_KATEGORI_TABAN", "0.05"))
TOP_K = int(os.environ.get("MERT_SFX_KUTUPHANE_TOPK", "5"))

# "dongu": tekrar eden hareket (yürüme, koşma, daktilo) — nokta gibi olay
# penceresine yerleşir ama pencere boyunca döngülenir.
HEDEF_LUFS = {"ortam": -26.0, "nokta": -18.0, "dongu": -20.0}
EN_FAZLA_KAZANC_DB = 12.0   # sessiz klibi zorla yükseltmemek için tavan
EN_AZ_LUFS = -45.0          # bundan sessiz klip kataloğa girmez / kullanılmaz
# Kazanç tavanından sonra hedefe bu kadardan fazla uzak kalan klip kullanılmaz:
# "kullanıldı" görünüp duyulmayan klip, sessizce idare etmenin başka bir hâli.
EN_FAZLA_EKSIK_DB = 6.0

# Uyarı kodları. Her başarısızlık yolu AYRI kodla bildirilir: üçünün çözümü farklı
# (katalog üretilmemiş / CLAP indirilememiş / tarif kütüphanede karşılıksız).
# Hiçbir yol sessizce "eşleşme yok"a düşmez (KK'nin sessiz hata kapısı).
KOD_KATALOG_YOK = "KUT_KATALOG_YOK"        # katalog.json yok ya da okunamadı
KOD_KATALOG_BOS = "KUT_KATALOG_BOS"        # katalog var ama kullanılabilir klip yok
KOD_GOMME_YOK = "KUT_GOMME_YOK"            # gomme.npy yok/uyumsuz → etiket yedeği
KOD_CLAP_YOK = "KUT_CLAP_YOK"              # CLAP modeli yüklenemedi → etiket yedeği
KOD_ESIK_ALTI = "KUT_ESIK_ALTI"            # en iyi eşleşme eşiğin altında
KOD_ADAY_YOK = "KUT_ADAY_YOK"              # kategori/tip süzgecinden klip çıkmadı
KOD_ZAYIF_KATEGORI = "KUT_ZAYIF_KATEGORI"  # kategori otorite ama içindeki klipler tarife zayıf uyuyor
KOD_OKUNAMADI = "KUT_KLIP_OKUNAMADI"       # seçilen dosya ffmpeg ile çözülemedi
KOD_LUFS_YOK = "KUT_LUFS_OLCULEMEDI"       # LUFS ne katalogda var ne ölçülebildi
KOD_ELENDI = "KUT_KATALOG_ELENDI"          # katalogdaki bazı kayıtlar elendi
KOD_KAZANC_TAVANI = "KUT_KAZANC_TAVANI"    # klip hedef seviyeye çıkarılamadı (tavan bağlandı)


class KutuphaneHatasi(RuntimeError):
    """Kütüphane yüklenemedi. `kod` hangi yolun başarısız olduğunu söyler, çünkü
    her yolun çözümü farklı (katalog üretilmemiş / tamamı elenmiş / okunamadı)."""

    def __init__(self, kod, mesaj):
        super().__init__(f"{kod}: {mesaj}")
        self.kod = kod
        self.mesaj = mesaj


# ───────────────────────────── yardımcılar ──────────────────────────────────

def _oku(yol, saniye=None, sr=SR):
    """ffmpeg ile mono float32'ye çözer. Hata/boş dosyada None."""
    cmd = ["ffmpeg", "-v", "error", "-i", yol]
    if saniye:
        cmd += ["-t", f"{float(saniye):.3f}"]
    r = subprocess.run(cmd + ["-f", "f32le", "-ac", "1", "-ar", str(sr), "pipe:1"],
                       capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return None
    return np.frombuffer(r.stdout, np.float32).copy()


def kazanc(db):
    return float(10.0 ** (db / 20.0))


def olc_lufs(yol):
    """ffmpeg ebur128 ile entegre LUFS ölçer. Ölçülemezse None (tahmin etmez)."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-nostats", "-i", yol,
                        "-af", "ebur128=framelog=verbose", "-f", "null", "-"],      # "quiet" podun ffmpeg 4.4'ünde yok, ölçüm 0.0 çıkıyordu
                       capture_output=True, text=True, errors="replace")
    if r.returncode != 0:
        return None
    deger = None
    for satir in r.stderr.splitlines():
        s = satir.strip()
        if s.startswith("I:") and "LUFS" in s:
            try:
                deger = float(s.split("I:")[1].split("LUFS")[0].strip())
            except ValueError:
                deger = None
    if deger is None or not math.isfinite(deger):
        return None
    return deger


def seviyele(x, lufs, hedef_lufs, en_fazla_db=EN_FAZLA_KAZANC_DB):
    """Klibi ölçülmüş LUFS'undan hedefe getirir. Yükseltme `en_fazla_db` ile
    sınırlı; kısma sınırsız. Ölçüm yoksa (None) dokunmaz.

    (ses, eksik_db) döndürür. `eksik_db` > 0 ise kazanç tavanı bağlanmış ve klip
    hedeften o kadar sessiz kalmıştır — çağıran bunu SESSİZCE geçemez."""
    x = np.asarray(x, dtype=np.float32)
    if lufs is None or not np.isfinite(lufs) or not len(x):
        return x, 0.0
    fark = float(hedef_lufs) - float(lufs)
    eksik = max(0.0, fark - float(en_fazla_db))
    return (x * kazanc(min(fark, float(en_fazla_db)))).astype(np.float32), eksik


def dongule(x, hedef_uzunluk, capraz=0.25, sr=SR):
    """Klibi hedef uzunluğa eşit güçlü (equal-power) çapraz geçişle döngüler.

    Dikiş yerinde tık/seviye çukuru olmaması için kosinüs/sinüs rampası kullanılır
    (doğrusal rampa korelasyonsuz seste −3 dB çukur bırakır). Klip çapraz geçiş
    için fazla kısaysa düz tekrar edilir."""
    x = np.asarray(x, dtype=np.float32)
    hedef = int(hedef_uzunluk)
    if hedef <= 0:
        return np.zeros(0, np.float32)
    if not len(x):
        return np.zeros(hedef, np.float32)
    if len(x) >= hedef:
        return x[:hedef].copy()

    n_capraz = int(min(capraz * sr, len(x) // 3))
    if n_capraz < 8:  # çapraz geçişe yer yok: düz tekrar
        tekrar = int(math.ceil(hedef / len(x)))
        return np.tile(x, tekrar)[:hedef].copy()

    t = np.linspace(0.0, np.pi / 2.0, n_capraz, dtype=np.float32)
    sol, sag = np.cos(t), np.sin(t)          # sol² + sag² = 1 → sabit güç
    govde = x[:-n_capraz]
    kuyruk = x[-n_capraz:]
    bas = x[:n_capraz]
    dikis = kuyruk * sol + bas * sag

    parcalar = [x[:n_capraz]]                 # ilk giriş olduğu gibi
    uzunluk = n_capraz
    while uzunluk < hedef:
        parcalar.append(govde[n_capraz:])
        parcalar.append(dikis)
        uzunluk += max(len(govde) - n_capraz, 0) + len(dikis)
        if len(govde) <= n_capraz:            # patolojik kısa klip: sonsuz döngü koruması
            parcalar.append(np.tile(x, int(math.ceil((hedef - uzunluk) / len(x)) + 1)))
            break
    return np.concatenate(parcalar)[:hedef].astype(np.float32)


def _kokler(metin):
    """Türkçe/İngilizce kaba kök kümesi: eşleşme yedeği için (CLAP yokken)."""
    kelimeler = {w.strip(".,;:!?()[]\"'").lower() for w in str(metin).replace(",", " ").split()}
    return {w[:5] for w in kelimeler if len(w) > 2}


# ───────────────────────────── katalog ──────────────────────────────────────

class Katalog:
    """katalog.json + gomme.npy okur, lisans süzer, gömme matrisini kayıtlara hizalar.

    Kayıt alanları (zorunlu olanlar yıldızlı):
      dosya*, lisans*, kaynak*, kaynak_id*, kategori, etiketler[], tip ("ortam"|"nokta"),
      sure, sr, kanal, lufs, doruk_dbtp, donguluk, gomme (gomme.npy satır indeksi)
    """

    def __init__(self, kayitlar, gomme=None, dizin="", uyarilar=None):
        self.kayitlar = list(kayitlar)
        self.gomme = gomme
        self.dizin = dizin
        self.uyarilar = list(uyarilar or [])
        self._kategori_dizini = {}
        for i, k in enumerate(self.kayitlar):
            kat = (k.get("kategori") or "").strip().lower()
            if kat:
                self._kategori_dizini.setdefault(kat, []).append(i)

    def __len__(self):
        return len(self.kayitlar)

    @property
    def kategoriler(self):
        return sorted(self._kategori_dizini)

    @classmethod
    def yukle(cls, dizin=None, kademe2=None):
        """Kataloğu yükler. Katalog yoksa/bozuksa ya da hiç kullanılabilir klip
        kalmazsa KutuphaneHatasi fırlatır (koda göre ayırt edilebilir)."""
        dizin = dizin or VARSAYILAN_DIZIN
        yol = os.path.join(dizin, KATALOG_ADI)
        if not os.path.exists(yol):
            raise KutuphaneHatasi(KOD_KATALOG_YOK,
                                  f"ses kütüphanesi kataloğu yok ({yol}); "
                                  "tools/ses_kutuphanesi/topla.py + indeksle.py ile üretin")
        try:
            with open(yol, encoding="utf-8") as f:
                ham = json.load(f)
        except Exception as exc:
            raise KutuphaneHatasi(KOD_KATALOG_YOK,
                                  f"katalog okunamadı ({yol}): {str(exc)[:160]}") from exc
        if isinstance(ham, dict):           # {"klipler": [...], "surum": 1}
            ham = ham.get("klipler", [])
        if kademe2 is None:
            kademe2 = os.environ.get("MERT_SFX_KUTUPHANE_KADEME2", "0") == "1"
        izinli = set(LISANS_BEYAZ) | (set(LISANS_KADEME2) if kademe2 else set())

        uyarilar = []
        kayitlar, atlanan = [], []
        for k in ham:
            lisans = str(k.get("lisans", "")).strip().lower()
            if lisans not in izinli:
                atlanan.append((k.get("dosya"), f"lisans '{k.get('lisans')}' izinli değil"))
                continue
            if not k.get("kaynak") or not k.get("kaynak_id"):
                atlanan.append((k.get("dosya"), "kaynak/lisans kaydı eksik (denetim izi yok)"))
                continue
            tam = os.path.join(dizin, str(k.get("dosya", "")))
            if not os.path.isfile(tam):
                atlanan.append((k.get("dosya"), "dosya yok"))
                continue
            lufs = k.get("lufs")
            # Eksik LUFS tahmin EDİLMEZ: ya o an ölçülür ya klip kullanılmaz.
            if lufs is None:
                lufs = olc_lufs(tam)
                if lufs is None:
                    atlanan.append((k.get("dosya"),
                                    f"{KOD_LUFS_YOK}: LUFS katalogda yok ve ölçülemedi"))
                    continue
                uyarilar.append(f"{KOD_LUFS_YOK}: {k.get('dosya')} LUFS'u katalogda yoktu, "
                                f"yükleme sırasında ölçüldü ({lufs:.1f}); indeksle.py yeniden koşmalı")
            lufs = float(lufs)
            if lufs < EN_AZ_LUFS:
                atlanan.append((k.get("dosya"), f"sessiz ({lufs:.1f} LUFS)"))
                continue
            kayit = dict(k)
            kayit["lufs"] = lufs
            kayit["yol"] = tam
            kayit["etiket_metni"] = " ".join(
                [str(k.get("kategori") or "")] + [str(e) for e in (k.get("etiketler") or [])]).lower()
            kayitlar.append(kayit)
        for dosya, sebep in atlanan:
            print(f"[sfx-kut] atlandı: {dosya} ({sebep})")
        if not kayitlar:
            raise KutuphaneHatasi(
                KOD_KATALOG_BOS,
                f"kütüphanede kullanılabilir klip yok ({dizin}); katalogdaki {len(ham)} kaydın "
                f"tamamı elendi (ilk sebepler: {'; '.join(s for _, s in atlanan[:3]) or 'katalog boş'})")
        if atlanan:
            uyarilar.append(f"{KOD_ELENDI}: {len(atlanan)}/{len(ham)} klip elendi "
                            f"(ilk sebep: {atlanan[0][1]})")

        gomme = None
        gyol = os.path.join(dizin, GOMME_ADI)
        if os.path.exists(gyol):
            try:
                ham_g = np.load(gyol)
                satirlar = [k.get("gomme") for k in kayitlar]
                if all(isinstance(s, int) and 0 <= s < len(ham_g) for s in satirlar):
                    g = np.asarray(ham_g[satirlar], dtype=np.float32)
                    norm = np.linalg.norm(g, axis=1, keepdims=True)
                    gomme = g / np.maximum(norm, 1e-9)
                else:
                    uyarilar.append(f"{KOD_GOMME_YOK}: {GOMME_ADI} satır indeksleri katalogla "
                                    "uyuşmuyor; etiket eşleşmesine düşüldü (indeksle.py yeniden koşmalı)")
            except Exception as exc:                 # bozuk/eksik indeks sessiz geçmesin
                uyarilar.append(f"{KOD_GOMME_YOK}: {GOMME_ADI} okunamadı ({str(exc)[:120]}); "
                                "etiket eşleşmesine düşüldü")
        else:
            uyarilar.append(f"{KOD_GOMME_YOK}: {GOMME_ADI} yok; etiket eşleşmesiyle seçiliyor "
                            "(indeksle.py ile gömme üretin)")
        for u in uyarilar:
            print(f"[sfx-kut] {u}")
        return cls(kayitlar, gomme, dizin, uyarilar)

    # ── süzgeçler ──
    def adaylar(self, kategori=None, tip=None, ortam_suresi=False):
        """Kategori / tip / süre süzgecinden geçen kayıt indeksleri."""
        if kategori:
            idx = list(self._kategori_dizini.get(str(kategori).strip().lower(), []))
            if not idx:
                return []
        else:
            idx = list(range(len(self.kayitlar)))
        if tip:
            idx = [i for i in idx if (self.kayitlar[i].get("tip") or "nokta") == tip]
        if ortam_suresi:
            # Nokta efekt kısa olabilir; ortam katmanı döngüleneceği için süre şartı
            # yalnız "çok kısa ortam"ı eler (çapraz geçiş için en az 1 sn gerekir).
            idx = [i for i in idx
                   if (self.kayitlar[i].get("tip") or "nokta") != "ortam"
                   or float(self.kayitlar[i].get("sure") or 0) >= 1.0]  # ortam yatağı çok kısa olmasın
        return idx


# ─────────────────────────── eşleştirici ────────────────────────────────────

class Kutuphane:
    """Katalog + CLAP metin gömmesi ile sahneye uygun klibi seçer ve hazırlar."""

    def __init__(self, katalog, metin_gomme=None, esik=None, kategori_taban=None, top_k=None):
        self.katalog = katalog
        self._metin_gomme = metin_gomme       # f(metin) -> (512,) ; None → etiket yedeği
        self.esik = VARSAYILAN_ESIK if esik is None else float(esik)
        self.kategori_taban = (KATEGORI_UYARI_TABANI if kategori_taban is None
                               else float(kategori_taban))
        self.top_k = TOP_K if top_k is None else int(top_k)
        self.uyarilar = []                    # işe (job) yazılacak uyarılar
        self.secimler = []                    # denetim izi: ne seçildi, hangi skorla

    @classmethod
    def yukle(cls, dizin=None, metin_gomme=None, **kw):
        katalog = Katalog.yukle(dizin)
        kut = cls(katalog, None, **kw)
        kut.uyarilar.extend(katalog.uyarilar)
        if metin_gomme is None and katalog.gomme is not None:
            try:
                metin_gomme = clap_metin_gommeleyici()
                metin_gomme("sınama")          # modeli ŞİMDİ yükle: hata ilk olayda değil burada görünsün
            except Exception as exc:
                metin_gomme = None
                kut._uyar(f"{KOD_CLAP_YOK}: CLAP metin modeli yüklenemedi "
                          f"({str(exc)[:140]}); etiket eşleşmesine düşüldü")
        kut._metin_gomme = metin_gomme
        return kut

    @classmethod
    def yukle_yumusak(cls, dizin=None, **kw):
        """(kutuphane | None, uyarilar) döndürür. Çağıran taraf kütüphane olmadan da
        çalışabilir, ama SEBEBİ her zaman kodlu bir uyarı olarak alır: sessizce
        "kütüphane yok" diye geçiştirmek mümkün değil."""
        try:
            kut = cls.yukle(dizin, **kw)
            return kut, list(kut.uyarilar)
        except KutuphaneHatasi as exc:
            print(f"[sfx-kut] {exc}")
            return None, [str(exc)]

    def _uyar(self, mesaj):
        print(f"[sfx-kut] {mesaj}")
        self.uyarilar.append(mesaj)

    # ── seçim ──
    def sec(self, metin, kategori=None, tip=None, tohum=0):
        """(kayit, skor, yontem) döndürür. Eşleşme eşiğin altındaysa (None, skor, sebep)."""
        kategori_var = bool(kategori) and bool(
            self.katalog._kategori_dizini.get(str(kategori).strip().lower()))
        idx = self.katalog.adaylar(kategori=kategori, tip=tip, ortam_suresi=True)
        if not idx and kategori:
            idx = self.katalog.adaylar(tip=tip, ortam_suresi=True)
            kategori_var = False
            if idx:
                self._uyar(f"{KOD_ADAY_YOK}: '{kategori}' kategorisinde klip yok, "
                           "tüm kütüphaneden aranıyor (kategori boşluğu: topla.py ile doldurun)")
        if not idx:
            return None, 0.0, f"{KOD_ADAY_YOK}: aday yok (kategori={kategori}, tip={tip})"

        # Kategori otoriteyse eşik veto etmez (yalnız sıralar); yoksa eşik vetodur.
        esik = 0.0 if kategori_var else self.esik

        skorlar, yontem = None, None
        if self._metin_gomme is not None and self.katalog.gomme is not None:
            try:
                m = np.asarray(self._metin_gomme(metin), dtype=np.float32).reshape(-1)
                m = m / max(float(np.linalg.norm(m)), 1e-9)
                skorlar, yontem = np.asarray(self.katalog.gomme[idx] @ m, dtype=np.float32), "CLAP"
            except Exception as exc:
                self._uyar(f"{KOD_CLAP_YOK}: metin gömmesi başarısız ({str(exc)[:120]}); "
                           "etiket eşleşmesine geçildi")
        if skorlar is None:
            skorlar, yontem = self._etiket_skorlari(metin, idx), "etiket"
            esik = 0.0            # etiket skoru kosinüs değil, kelime sayısı

        sira = [int(j) for j in np.argsort(skorlar)[::-1][:max(1, self.top_k)]]
        en_iyi = float(skorlar[sira[0]])
        if yontem == "CLAP" and kategori_var and en_iyi < self.kategori_taban:
            self._uyar(f"{KOD_ZAYIF_KATEGORI}: '{kategori}' kategorisinin en iyi klibi "
                       f"{en_iyi:.3f} ile tarife zayıf uyuyor ({metin[:50]!r}); klip yine de "
                       "kullanıldı (kategori otorite), ama kütüphane bu kategoride zayıf")
        if yontem == "CLAP" and not kategori_var and en_iyi < esik:
            return None, en_iyi, (f"{KOD_ESIK_ALTI}: en iyi eşleşme {en_iyi:.3f} < eşik {esik:.3f} "
                                  f"(tarif: {metin[:60]!r})")
        if yontem == "etiket" and en_iyi <= 0:
            return None, en_iyi, f"{KOD_ESIK_ALTI}: etiket eşleşmesi yok (tarif: {metin[:60]!r})"

        # Tohumlu top-k: aynı tarif her videoda aynı klibi vermez (CLAP'te en iyiden
        # 0.05'ten fazla kopmayanlar havuza girer), aynı tohum aynı sonucu verir.
        if yontem == "CLAP":
            havuz = [j for j in sira if float(skorlar[j]) >= max(en_iyi - 0.05, esik)]
        else:
            havuz = [j for j in sira if float(skorlar[j]) >= en_iyi]
        havuz = havuz or [sira[0]]
        secim = havuz[random.Random(int(tohum)).randrange(len(havuz))]
        return self.katalog.kayitlar[idx[secim]], float(skorlar[secim]), yontem

    def _etiket_skorlari(self, metin, idx):
        kokler = _kokler(metin)
        return np.array([len(kokler & _kokler(self.katalog.kayitlar[i]["etiket_metni"]))
                         for i in idx], dtype=np.float32)

    # ── üretim (sfx_miks motor arayüzü ile uyumlu) ──
    def uret(self, metin, saniye, tohum=0, bant=None, kategori=None, tip=None, hedef_lufs=None):
        """Tarife uygun klibi seçer, seviyeler, gerekirse döngüler. Eşleşme yoksa None."""
        tip = tip or ("ortam" if float(saniye or 0) >= 4.0 else "nokta")
        if tip not in HEDEF_LUFS:
            self._uyar(f"bilinmeyen tip {tip!r}, 'nokta' varsayıldı")
            tip = "nokta"
        kayit, skor, yontem = self.sec(metin, kategori=kategori, tip=tip, tohum=tohum)
        if kayit is None:
            self._uyar(yontem)        # yontem burada kodlu sebep metni
            return None

        # Nokta efektte tüm dosyayı çözmeye gerek yok: yalnız gereken kadarı okunur.
        x = _oku(kayit["yol"], None if tip in ("ortam", "dongu") else float(saniye) + 0.1)
        if x is None or not len(x):
            self._uyar(f"{KOD_OKUNAMADI}: {kayit.get('dosya')} ffmpeg ile çözülemedi")
            return None

        lufs = kayit.get("lufs")
        if lufs is None:              # yükleyici eleyeceği için buraya düşmemeli
            self._uyar(f"{KOD_LUFS_YOK}: {kayit.get('dosya')} seviyelenemedi, klip kullanılmadı")
            return None
        hedef = hedef_lufs if hedef_lufs is not None else HEDEF_LUFS.get(tip, -20.0)
        x, eksik_db = seviyele(x, lufs, hedef)
        if eksik_db > EN_FAZLA_EKSIK_DB:
            self._uyar(f"{KOD_KAZANC_TAVANI}: {kayit.get('dosya')} {lufs:.1f} LUFS, hedef "
                       f"{hedef:.1f}; 12 dB tavandan sonra {eksik_db:.1f} dB eksik kalıyor "
                       f"(duyulmayacak) → klip KULLANILMADI")
            return None
        if eksik_db > 0.0:
            self._uyar(f"{KOD_KAZANC_TAVANI}: {kayit.get('dosya')} hedeften {eksik_db:.1f} dB "
                       "sessiz kaldı (kazanç tavanı bağlandı)")
        n = int(round(float(saniye) * SR))
        x = dongule(x, n) if tip in ("ortam", "dongu") else x[:n].copy()
        self.secimler.append({"tarif": metin, "dosya": kayit.get("dosya"), "skor": round(skor, 4),
                              "yontem": yontem, "lisans": kayit.get("lisans"),
                              "kaynak": kayit.get("kaynak"), "tip": tip})
        print(f"[sfx-kut] {yontem} {skor:.3f}: {kayit.get('dosya')} <- {metin[:60]!r}")
        return x.astype(np.float32)


# ───────────────────────── CLAP metin gömmesi ───────────────────────────────

def clap_metin_gommeleyici(model_id="laion/clap-htsat-unfused", device=None):
    """f(metin) -> normalize edilmiş metin gömmesi. Yalnız çağrılınca yüklenir.
    qc_kapisi.clap_skorlayici ile aynı model ve aynı sabit revizyon kullanılır."""
    def _yukle():
        import torch
        from transformers import ClapModel, ClapProcessor
        rev = {}
        try:
            import qc_kapisi
            r = getattr(qc_kapisi, "_CLAP_SAFETENSORS", {}).get(model_id)
            if r:
                rev = {"revision": r, "use_safetensors": True}
        except Exception:
            pass
        dev = device or ("cuda" if torch.cuda.is_available() else "cpu")
        model = ClapModel.from_pretrained(model_id, **rev).to(dev).eval()
        islemci = ClapProcessor.from_pretrained(
            model_id, **({"revision": rev["revision"]} if rev else {}))
        return torch, model, islemci, dev

    durum = {}

    def gommele(metin):
        if not durum:
            durum["v"] = _yukle()
        torch, model, islemci, dev = durum["v"]
        girdi = islemci(text=[str(metin)], return_tensors="pt", padding=True).to(dev)
        with torch.no_grad():
            m = model.get_text_features(input_ids=girdi["input_ids"],
                                        attention_mask=girdi["attention_mask"])
        m = m / m.norm(dim=-1, keepdim=True)
        return m.squeeze(0).float().cpu().numpy()

    return gommele
