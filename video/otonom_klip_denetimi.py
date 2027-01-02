#!/usr/bin/env python3
"""Yeni çizilen klibi daha üretim sürerken denetler: kusurluysa bir kez başka tohumla yeniden çizilir, ikisinden iyisi videoya girer.

Bakılanlar: klibin ortasında başka görüntüye atlama, hiç kıpırdamayan görüntü, renklerin patlaması, ekranın kararması ve sırtı dönük
kahramanın kameraya dönüp uydurma bir yüz göstermesi, başın kadrajdan çıkıp geri gelmemesi; gören modelle
(otonom_klip_goz) eşyanın başka şeye dönüşmesi ve kişinin işini bırakıp kameraya bakması, kadraja ayaklık, ışık gibi çekim aleti girmesi,
metnin bütün kalacak dediği şeyin kadrajdan çıkması. Sınırlar 28 Aralık'ta 25 ham klipte ve arşivdeki 9 videonun 51 sahnesinde ölçüldü:
hiçbiri takılmıyor, videolardaki 42 sahne geçişinin hepsi atlama diye bulunuyor. El, parmak ve yüz bozukluğu burada aranmaz: onu kareleri
çizerken otonom_denetci görür.

ciz() Kandinsky'nin python'unda çalışır, orada yüz bulucu yoktur: yüz denetimi üretimin python'uyla bu dosyayı çalıştırarak yapılır.
"""
from __future__ import annotations

import inspect
import os
import re
import subprocess
import sys
import tempfile
import time

import numpy as np

FPS = 24
BAKIS_FARK = .5             # iki çizimde de kişi kameraya bakıyorsa ikincisi en az bu kadar az bakıyorsa seçilir (otonom_klip_goz.son_bakis, 0-5)
EN_COK = 2                  # bir videoda en az bu kadar yeniden çizim hakkı vardır; çok parçalı videoda parça sayısı kadardır (H100'de biri ~2 dk)
TOHUM_KAY = 1000
# Komşu iki karenin farkı (0-255), yapı benzerliği ve çevredeki en büyük farka oranı. Gerçek atlamada fark 24-86, benzerlik en çok .71, oran
# 3'ün üstünde. Kamerayla birlikte takla atan robotta fark 20'ye çıkıyor, benzerlik .65'e iniyor ama çevresi de öyle: oran 1,1.
# Şimşekte görüntü hemen geri geldiği için ardışık iki fark da büyüktür, oran yine düşük kalır.
ATLAMA, BENZER, CEVRE = 20, .75, 2.5
KIPIRTI = 6                 # yarım saniyede en çok değişen onda birlik alanın farkı; en durgun sağlam sahnede 24
KARANLIK = 5                # ortalama ışık; en karanlık gece sahnesinde 22
ADLAR = {"atlama": "ortasında başka görüntüye atlıyor", "karanlik": "ekran kararıyor", "renk": "renkler patlıyor",
         "kadraj": "kahramanın başı kadrajdan çıkıyor", "yuz": "sırtı dönük kahraman kameraya dönüyor",
         "esya": "elindeki eşya başka bir şeye dönüşüyor", "alet": "kadraja film çekim aleti giriyor",
         "yiten": "bütün görünmesi gereken şey kadrajdan çıkıyor", "donuk": "görüntü hiç kıpırdamıyor", "bakis": "kişi işini bırakıp kameraya bakıyor"}      # ağırdan hafife


def gri(c: np.ndarray, n: int = 4) -> np.ndarray:
    """(T, H, W, 3) uint8 klibin n'de birine küçültülmüş ışığı."""
    t, h, w = c.shape[0], c.shape[1] // n, c.shape[2] // n
    return np.stack([k[:h * n, :w * n].mean(-1, dtype=np.float32).reshape(h, n, w, n).mean((1, 3)) for k in c]) if t else np.zeros((0, h, w), np.float32)


def _benzerlik(a: np.ndarray, b: np.ndarray) -> float:
    a, b = a - a.mean(), b - b.mean()
    return float((a * b).sum() / max(1e-6, np.sqrt((a * a).sum() * (b * b).sum())))


def atlama_yeri(g: np.ndarray) -> int | None:
    """Görüntünün bir karede bambaşka bir görüntüye geçtiği yer; yoksa None."""
    fark = np.abs(np.diff(g, axis=0)).mean((1, 2))
    for i in np.flatnonzero(fark >= ATLAMA):
        cevre = np.concatenate([fark[max(0, i - 3):i], fark[i + 1:i + 4]])
        if fark[i] >= CEVRE * cevre.max(initial=0) and _benzerlik(g[i], g[i + 1]) < BENZER:
            return int(i) + 1
    return None


def kipirti(g: np.ndarray) -> float:
    """Yarım saniye arayla karelerin en çok değişen onda birlik alanının farkı, klip boyunca ortanca."""
    ara, b = FPS // 2, 6
    fark = np.abs(g[ara:] - g[:-ara])[::4]
    h, w = fark.shape[1] // b, fark.shape[2] // b
    alan = np.sort(fark[:, :h * b, :w * b].reshape(len(fark), h, b, w, b).mean((2, 4)).reshape(len(fark), -1), axis=1)
    return float(np.median(alan[:, int(.9 * alan.shape[1]):].mean(1)))


def denetle(c: np.ndarray) -> list[str]:
    """Klibin (T, H, W, 3) uint8 kusurları, ADLAR'daki adlarla."""
    from PIL import Image

    import otonom_kareler as k

    g, kusur = gri(c), []
    isik = g.mean((1, 2))
    if atlama_yeri(g) is not None:
        kusur.append("atlama")
    if isik[0] > 3 * KARANLIK and np.median(isik[-FPS // 2:]) < KARANLIK:
        kusur.append("karanlik")
    ilk = Image.fromarray(c[0])
    if max(k.renk_orani(Image.fromarray(x), ilk) for x in c[FPS // 2::FPS // 2]) > k.RENK_KABUL:
        kusur.append("renk")
    if kipirti(g) < KIPIRTI:
        kusur.append("donuk")
    return kusur


def yuz_dondu(yol: str, sure: float) -> bool:
    """Sırttan başlayan parçada kahraman kameraya döndü mü? Ölçü, biten videodaki uyarınınkiyle aynıdır (otonom_kandinsky.uydurulan_yuzler)."""
    import otonom_kandinsky
    import otonom_kapak

    return bool(otonom_kandinsky.uydurulan_yuzler(otonom_kapak.yuzleri_olc(yol), sure, [True]))


# 31 Aralık 2026, b5t229ac'ın 2. klibi: "Close-up shot ... static camera locked on a tripod" yazdığı hâlde kadraj 1,2 saniyede yüzden bacaklara indi
# ve üç saniye orada kaldı. 2 Ocak 2027'de Cosmos3'ün aynı sahnedeki dört klibinde kişi işini bitirip son 0,5-1,5 saniyede kadrajdan çıktı; kaldığı
# klipte yüz hiç kaybolmuyor. Arşivdeki 86 beş saniyelik dilimin 27'sinde yüz iri (en az .12) başlıyor, yarım saniye ve üstü yüzsüz biten yalnız iki
# tane: b5t229ac (3,75) ve arkasını dönen adam (clbi6f7x, 1,5).
IRI_BAS, BASSIZ_SN = .12, .5
# Metin bunu zaten istiyorsa kusur değildir: arkasını dönen, uzaklaşan, kadrajdan çıkan kişi, elleri ya da eşyayı gösteren yakın plan, eğilen kamera
_BAS_GIDER = re.compile(
    r"\bturn(?:s|ing)? (?:away|a?round|back|(?:his|her|their) (?:back|head|face)|to(?:ward)? )|\b(?:walk|run|sprint|swim|ride|drive|march|head|stride|rush|race|sail|fly)\w* (?:away|off|out)\b|"
    r"\bout of (?:the )?(?:frame|shot|view|sight)\b|\b(?:he|she|they) (?:leaves?|exits?)\b|\b(?:disappear|vanish|div|plung|submerg)(?:e|es|s|ing)?\b|\b(?:back|face) (?:to|from) the (?:camera|lens)\b|"
    r"\bfrom behind\b|\bover[- ](?:the[- ])?(?:his |her |their )?shoulder\b|\b(?:close-?up|macro|insert)(?: shot)? (?:of|on) (?!(?:his|her|their|the(?: \w+['’]s)?) (?:\w+ )?face)|"
    r"\b(?:tilt|pan|crane|lower|drop|descend|orbit|circl)(?:s|es|ing)?\b(?=[^.]*\b(?:camera|shot|frame)\b)|\b(?:camera|shot|frame)\b[^.]*\b(?:tilt|pan|crane|lower|drop|descend|orbit|circl)(?:s|es|ing)?\b|"
    r"\b(?:he|she|they|and) (?:falls?|collapses?|lies?|lays?|ducks?)\b (?:down|on|to|behind|under|flat|back)|\bcovers? (?:his|her|their) face\b", re.I)


def basi_kalmali(metin: str) -> bool:
    """Klip metni insan kahramanı anlatıyor ve başının kadrajdan çıkmasını istemiyor mu?"""
    from otonom_denetci import _insan
    from otonom_kareler import _cumleler

    sahne, _, tarif = metin.partition("The place never changes")
    tarif = re.split(r"\b(?:Second character|Key object):", tarif)[0]     # tarz cümlelerinden sonra kahraman, sonra yer
    return not _BAS_GIDER.search(sahne) and any(_insan(c) for c in _cumleler(tarif))


def bas_cikti(yuzler: list) -> bool:
    """İlk saniyede iri görünen yüz sonradan kayboluyor ve klip biterken en az BASSIZ_SN'dir görünmüyor mu? yuzler: otonom_kapak.yuzleri_olc ölçümü."""
    from otonom_kapak import ORNEK_FPS as hiz

    iri = sum(any(y[2] >= IRI_BAS for y in k) for k in yuzler[:hiz])
    son = next((n for n, k in enumerate(reversed(yuzler)) if k), len(yuzler))
    return iri >= hiz - 1 and son >= BASSIZ_SN * hiz


def _yuz_sor(c: np.ndarray, soru: str = "sirt") -> bool:
    """yuz_dondu'yu (soru "bas" ise bas_cikti'yi) üretimin python'unda çalıştırır; yanıt gelmezse klip sağlam sayılır."""
    import otonom_render as render

    py = os.environ.get("MERT_ANA_PYTHON", "")
    if not py:
        return False
    with tempfile.TemporaryDirectory() as klasor:
        yol = os.path.join(klasor, "klip.mp4")
        render.video_yaz(c, yol, FPS)
        r = subprocess.run([py, os.path.abspath(__file__), yol, str(len(c) / FPS), soru], capture_output=True, text=True, timeout=90,
                           env={a: d for a, d in os.environ.items() if a != "PYTHONPATH"})
    if r.returncode:
        raise RuntimeError((r.stderr.strip().splitlines() or [f"yüz ölçümü {r.returncode} koduyla düştü"])[-1][:200])      # izin son satırı: hatanın kendisi
    return r.stdout.strip().endswith("DÖNDÜ")


def _kusurlar(c: np.ndarray, sirttan: bool, hatalar: list[str], bas: bool = False, metin: str = "", son: bool = False) -> list[str]:
    """Denetimin kendi hatası klibi bozuk saymaz ve üretimi durdurmaz; hatalar'a eklenir."""
    def gozle() -> list[str]:
        import otonom_klip_goz
        return otonom_klip_goz.bak(c, metin)

    kusur = []
    for bak in (lambda: denetle(c), lambda: ["yuz"] if sirttan and _yuz_sor(c) else ["kadraj"] if bas and not sirttan and _yuz_sor(c, "bas") else [],
                *([gozle] if metin else []), *([lambda: ["bakis"] if "bakis" not in kusur and _kisa_bakis(c, son) else [], lambda: ["alet"] if _alet_girdi(c, metin) else [],
                  lambda: ["yiten"] if _yitti(c, metin) else []] if metin else [])):
        try:
            kusur += bak()
        except Exception as exc:
            hatalar.append(f"{type(exc).__name__}: {exc}")
            print(f"[klip_denetimi] bakılamadı: {hatalar[-1]}", flush=True)
    return kusur


def _bakis() -> float:
    """Az önce bakılan klipte kameraya bakışın toplamı."""
    import otonom_klip_goz
    return otonom_klip_goz.son_bakis()


# 2 Ocak 2027, edlce93w'nin ilk klibi: yokuş çıkan adamın yanına 1,7. saniyede kamera ayaklığı girdi, ilk karede ve metinde yoktu. Soru orada 0,02'den
# 0,84'e çıktı; bu filmin öteki sahnelerinde ve yedi filmin 63 karesinde en çok 0,03. İlk karede duran alet kareyi çizerken denetçinin işidir.
ALET_ANLARI, ALET = (.03, .5, .75, .96), .6
_KAMERA_SOZU = re.compile(r"\b(?:static|locked[- ]off|fixed)?\s*(?:camera|shot)?\s*locked (?:off )?on a tripod\b", re.I)


def _alet_girdi(c: np.ndarray, metin: str) -> bool:
    """İlk karede olmayan ayaklık, ışık ya da mikrofon klibin sonuna doğru görünüyor mu? Filmi, kamerayı anlatan metinde sorulmaz."""
    import otonom_klip_goz as goz
    from otonom_denetci import cekim_sorusu
    soru = cekim_sorusu(_KAMERA_SOZU.sub(" ", metin))
    if not soru or goz._GOZ.kapali or not os.environ.get("MERT_ANA_PYTHON") or os.environ.get("MERT_KLIP_GOZ") == "0":
        return False
    p = goz._GOZ.sor(np.stack([c[int(a * (len(c) - 1))] for a in ALET_ANLARI]), [soru[0][1]])[0]
    print("[klip_denetimi] çekim aleti " + " ".join(f"{x:.2f}" for x in p), flush=True)
    return p[0] < ALET and sum(x >= ALET for x in p[1:]) >= 2


# 2 Ocak 2027, ek0jwjvo'nun son klibi: metin "the repaired kite whole in the sky" diyor, kamera adama 3,4 kat yaklaştı, uçurtma 4,6. saniyede kadrajdan çıktı
# ve film uçurtmasız bitti (soru 0,99 -> 0,03). Yüzün büyümesi ayırt etmiyor: sağlam kliplerde de 3,3 katı buluyor. Metnin bütün kalacak dediği şey sorulur.
YITEN_ANLARI, GORUNUR, GORUNMEZ = (.03, .15, .95, .98), .75, .45
_BUTUN = re.compile(r"\b(?:the|his|her|its|their|an?)\s+((?:[\w'’-]+\s+){0,3}?[\w'’-]+)\s+(?:both\s+|all\s+)?whole in the (?:frame|sky|air|shot|picture)\b", re.I)
_KISI_ADI = re.compile(r"(?:man|woman|boy|girl|face|hands?|body|figure|person|people|mother|father|son|daughter|brother|sister|child|children|bodies|faces)$", re.I)


def _yitti(c: np.ndarray, metin: str) -> bool:
    """Metnin kadrajda bütün kalacağını söylediği eşya ya da hayvan klibin başında görünüp sonunda görünmüyor mu? Kişiye başı kadrajdan çıkınca bakılır."""
    import otonom_klip_goz as goz
    m = _BUTUN.search(metin.partition("The place never changes")[0])
    ad = m[1].split()[-1].lower() if m else ""
    if not ad or _KISI_ADI.search(ad) or goz._GOZ.kapali or not os.environ.get("MERT_ANA_PYTHON") or os.environ.get("MERT_KLIP_GOZ") == "0":
        return False
    soru = f"Can you see {ad if ad.endswith('s') and not ad.endswith('ss') else ('an ' if ad[0] in 'aeiou' else 'a ') + ad} in this image?"
    p = goz._GOZ.sor(np.stack([c[int(a * (len(c) - 1))] for a in YITEN_ANLARI]), [soru])[0]
    print(f"[klip_denetimi] bütün kalan {ad} " + " ".join(f"{x:.2f}" for x in p), flush=True)
    return max(p[:2]) >= GORUNUR and max(p[2:]) <= GORUNMEZ


# Kısa ama kesintisiz bakış: 1 Ocak'ta (clbi6f7x) adam yalnız son 0,8 saniye kameraya baktı, 2 Ocak'ta (e0r6w7s4) bitmesine bir saniye kala başını çevirip
# gülümsedi. Klip gözünün altı anında toplam 0,95 ve 0,87'de kaldı (kusur 1,5). Toplam bu kadarsa klip 0,2 saniyede bir yeniden sorulur, art arda
# bakılan kare sayılır. Filmin son klibinde ~0,6 saniye, ötekilerde ~1 saniye kusurdur
KISA_BAKIS, SIK_KARE, BAKTI, ARDARDA = .6, 25, .5, {True: 3, False: 5}


def _kisa_bakis(c: np.ndarray, son: bool) -> bool:
    """Kişi kısa süre de olsa kesintisiz kameraya mı bakıyor? Klip gözü bu klibe az önce bakmış olmalı."""
    import otonom_klip_goz as goz
    if goz._GOZ.kapali or _bakis() < KISA_BAKIS:
        return False
    p = goz._GOZ.sor(np.stack([c[int(a)] for a in np.linspace(0, len(c) - 1, SIK_KARE)]), [goz.BAKIYOR])[0]
    print("[klip_denetimi] sık bakış " + " ".join(f"{x:.2f}" for x in p), flush=True)
    en = ard = 0
    for x in p:
        ard = ard + 1 if x >= BAKTI else 0
        en = max(en, ard)
    return en >= ARDARDA[son]


_YERI_BELLI = re.compile(r"\b(?:face stays|faces stay|keep their faces|face,) turned\b", re.I)

_BAKTIGI = re.compile(r"\b(?:eyes|gaze)\s+(?:(?:stays?|remains?|is|are)\s+)?(?:fixed|locked|set|trained|focused|riveted)\s+(?:up)?on\s+([^.,;:]{2,50}?)(?=\s+(?:as|while|and|in|at|with)\b|[.,;:])", re.I)


def _bakis_yeri(metin: str) -> str:
    """Kameraya bakılan klibin ikinci çiziminde kişinin nereye bakacağı yazılır: metin bir yer söylüyorsa oraya ("eyes fixed on stone"),
    söylemiyorsa sahnede başka biri ya da hayvan varsa ona, yoksa çevresine.
    1 Ocak'ta (cy4ya4ut) gülümseyen adamın metninde bakacağı yer yoktu, tohum değişince de dört saniye kameraya baktı. Klip gözünün ölçtüğü son üç videoda bakışın
    yeri yazılı klipler kameraya ya hiç ya da yalnız son anda baktı. Metinde yeri yazılıysa metin değişmez."""
    is_ = metin.partition("The place never changes")[0]
    kisi = re.search(r"\b(he|his|him|she|her|they|their)\b", is_, re.I)
    if not kisi or _YERI_BELLI.search(is_):
        return metin
    onun = {"h": "His", "s": "Her", "t": "Their"}[kisi[0][0].lower()] if kisi[0].lower() != "her" else "Her"
    adlar = re.findall(r"\b(?:Second|Third) character:\s*((?:the|his|her|their|an?)\s+[\w' -]{2,40}?)\s*[,.;]", metin, re.I)
    yaninda = next((a for a in adlar if re.search(rf"\b{re.escape(a.split()[-1])}\b", is_, re.I)), "")
    from otonom_hareket import baktigi
    yer_, kimin = baktigi(is_) or ((m[1], onun) if (m := _BAKTIGI.search(is_)) else ("", ""))
    if yer_ and kimin.lower() in ("", onun.lower()):
        yaninda = yer_
    cumle = f"{onun} face and eyes stay turned toward {yaninda or 'the scene around ' + {'His': 'him', 'Her': 'her', 'Their': 'them'}[onun]} from start to end. "
    yer = len(is_) if len(is_) < len(metin) else metin.find("<AUDCAP>") if "<AUDCAP>" in metin else len(metin)
    return f"{metin[:yer].rstrip()} {cumle}{metin[yer:]}".strip()


_YER_DEGISIR = re.compile(r"\b(?:walk|runn?|sprint|jogg?|swimm?|ride|drive|march|stride|rush|race|sail|fl(?:y|ies)|climb|crawl|leap|jump|chase|follow|cross|approach|step|dance|skate|ski|row|paddl|oar)(?:s|es|e|ing)?\b", re.I)


def _yerinde_kalir(metin: str) -> str:
    """İşi biten kişi kadrajdan çıkmasın diye olayın sonuna yerinde kalışı yazılır. 2 Ocak'ta Cosmos3'te aynı metin başka tohumla çizilince kişi yine
    çıktı, bu cümleyle kaldı. Yer değiştiren ya da çıkması istenen kişiye ve hızlı tempolu klibe yazılmaz."""
    is_ = metin.partition("The place never changes")[0]
    yer, kisi = is_.find("Natural motion at real-time speed"), re.search(r"\b(he|his|him|she|her|they|their)\b", is_, re.I)
    if yer < 0 or not kisi or "right where" in is_ or _YER_DEGISIR.search(is_[:yer]) or _BAS_GIDER.search(is_):
        return metin
    cumle = {"h": "he stays right where he is and keeps", "s": "she stays right where she is and keeps",
             "t": "they stay right where they are and keep"}["s" if kisi[0].lower() == "her" else kisi[0][0].lower()]
    return f"{metin[:yer]}Then {cumle} watching it. {metin[yer:]}"


_YAKLASMA = re.compile(r"\b(?:(?:gentle|slow|subtle|slight|steady)\s+)?(?:push|dolly|zoom)(?:es|ing|s)?[- ]in\b(?=[^.]*\bwhole in the (?:frame|sky|air|shot|picture)\b)", re.I)


def bakisli_metin(metin: str) -> str:
    """Kusurlu klibin ikinci çiziminin metni: kişinin bakacağı yer ve işi bitince yerinde kalışı yazılır, bir şeyin bütün
    kalması istenmişse yaklaşan kamera uzaklığını korur. Çizen iki motor da bu metni baştan işler,
    ikinci çizimin her metin düzeltmesi bu yüzden buradan geçer."""
    return _yerinde_kalir(_bakis_yeri(_YAKLASMA.sub("the camera keeps the same distance from start to end", metin)))


def _agirlik(kusur: list[str]) -> int:
    sira = list(ADLAR)[::-1]
    return sum(2 ** sira.index(k) for k in kusur)


class Denetim:
    """Bir videonun bütün parçaları için: yeniden çizim hakkını ve notları tutar."""

    def __init__(self, bildir=lambda yazi: None, parca: int = 0):
        self.hak = max(EN_COK, parca)
        self.kalan, self.notlar, self.bildir = self.hak, [], bildir
        self.klip, self.eksik, self.sure, self.hatalar = 0, 0, 0.0, []

    def _bak(self, c: np.ndarray, sirttan: bool, bas: bool, metin: str, son: bool) -> list[str]:
        t0 = time.time()
        kusur = _kusurlar(c, sirttan, self.hatalar, bas, metin, son)
        self.sure += time.time() - t0
        return kusur

    def ozet(self) -> str:
        """Videonun notlarına her zaman düşen satır: denetimin çalıştığı pod günlüğüne bakmadan görülür. Hiç bakılmadıysa boş.
        31 Aralık'ta (bipddbg3) yüz ölçümü de klip gözü de hiç çalışmadı, not yine "3 klibe bakıldı" diye başlıyordu: ölçülemeyen klip bakılmış sayılmaz."""
        if not self.klip:
            return ""
        is_ = f"{self.hak - self.kalan} yeniden çizim, {self.sure:.0f} sn"
        if not self.hatalar:
            return f"klip denetimi: {self.klip} klibe bakıldı, {is_}"
        return f"DİKKAT: klip denetimi eksik kaldı: {self.klip} klibin {self.eksik} tanesinde bakış çalışmadı, {is_} ({'; '.join(h[:120] for h in dict.fromkeys(self.hatalar))})"[:400]

    def en_iyi(self, ciz, tohum: int, ad: str, sirttan: bool = False, metin: str = "", son: bool | None = None):
        """ciz(tohum) -> (kareler, ses); metin adlı bir girdisi de varsa kameraya bakılan ya da kişinin, eşyanın kadrajdan çıktığı klibin ikinci çizimine düzeltilmiş metin verilir. metin: klibin kendi metni. son: filmin bittiği klip mi;
        verilmezse addan ("parça 3/3") anlaşılır. Kusurlu klip bir kez yeniden çizilir; ikinci çizim daha iyi değilse ya da düşerse ilki kalır."""
        ilk = ciz(tohum)
        if os.environ.get("MERT_KLIP_DENETIMI", "1") == "0":        # aynı tohumla kıyas koşularında kapatılır
            return ilk
        self.klip += 1
        once = len(self.hatalar)
        try:
            return self._sec(ilk, ciz, tohum, ad, sirttan, metin, bool(re.search(r"\b(\d+)/\1$", ad)) if son is None else son)
        finally:
            self.eksik += len(self.hatalar) > once

    def _sec(self, ilk, ciz, tohum: int, ad: str, sirttan: bool, metin: str, son: bool):
        try:
            bas = bool(metin) and basi_kalmali(metin)
        except Exception as exc:
            bas = False
            self.hatalar.append(f"{type(exc).__name__}: {exc}")
        kusur = self._bak(ilk[0], sirttan, bas, metin, son)
        if not kusur:
            return ilk
        neden = ", ".join(ADLAR[k] for k in kusur)
        print(f"[klip_denetimi] {ad}: {neden}", flush=True)
        if self.kalan <= 0:
            self.notlar.append(f"DİKKAT: {ad} kusurlu kaldı ({neden}), yeniden çizim hakkı bitmişti")
            return ilk
        self.kalan -= 1
        ilk_bakis = _bakis() if "bakis" in kusur else 0.0           # ikinci bakış bunun üstüne yazar
        self.bildir(f"{ad} yeniden çiziliyor, {neden}")
        try:
            yeni_metin = bakisli_metin(metin) if {"bakis", "kadraj", "yiten"} & set(kusur) and "metin" in inspect.signature(ciz).parameters else metin
            if yeni_metin != metin:
                print(f"[klip_denetimi] {ad}: ikinci çizimin metni düzeltildi (bakacağı yer, yerinde kalış, kamera uzaklığı)", flush=True)
            yeni = ciz(tohum + TOHUM_KAY, metin=yeni_metin) if yeni_metin != metin else ciz(tohum + TOHUM_KAY)
            yeni_kusur = self._bak(yeni[0], sirttan, bas, metin, son)
            # Aynı kusurlar kaldı ama kişi kameraya belirgin daha az bakıyor: bvjcs0b9'un son klibinde ilk çizim 3,09, ikinci 1,64
            azaldi = "bakis" in kusur and _agirlik(yeni_kusur) == _agirlik(kusur) and _bakis() < ilk_bakis - BAKIS_FARK
        except Exception as exc:
            self.notlar.append(f"DİKKAT: {ad} kusurlu kaldı ({neden}), ikinci çizim düştü: {type(exc).__name__}: {exc}"[:200])
            return ilk
        if _agirlik(yeni_kusur) >= _agirlik(kusur) and not azaldi:
            self.notlar.append(f"DİKKAT: {ad} kusurlu kaldı ({neden}), ikinci çizim de düzeltmedi")
            return ilk
        self.notlar.append(f"{ad} üretim sırasında yeniden çizildi ({neden})" + (", kameraya bakış azaldı, bitmedi" if azaldi else "") +
                           (f", kalan kusur: {', '.join(ADLAR[k] for k in yeni_kusur)}" if yeni_kusur else ", düzeldi"))
        return yeni


if __name__ == "__main__":
    if sys.argv[3:4] == ["bas"]:
        import otonom_kapak
        print("DÖNDÜ" if bas_cikti(otonom_kapak.yuzleri_olc(sys.argv[1])) else "DÖNMEDİ")
    else:
        print("DÖNDÜ" if yuz_dondu(sys.argv[1], float(sys.argv[2])) else "DÖNMEDİ")
