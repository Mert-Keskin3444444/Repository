"""prompt_gelistir.py için CPU birim testleri (GPU, model indirme ve ağ gerekmez).

Çalıştırma:  python tests/test_prompt_gelistir.py
Çeviri modeli (transformers) bilerek devre dışı bırakılır: testler sözlük yolunu ve kuralları sınar.
"""
import os
import re
import sys

try:
    import pytest
except ImportError:  # kontrol.yml dosyayı pytest olmadan doğrudan çalıştırıyor
    pytest = None

if __name__ == "__main__":
    sys.modules["transformers"] = None  # betik modunda: çeviri modelini yükleme
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "video"))
import prompt_gelistir as g  # noqa: E402

KUT = g.kutuphane()


def _ceviri_modeli_kapali(monkeypatch):
    """Çeviri modelini yükleme -> sözlük yedeğine düşsün.

    Eskiden modül düzeyinde sys.modules["transformers"] = None yapılıyordu; bu, toplama
    anında TÜM test oturumunda transformers'ı kapatıyor ve diffusers/transformers
    kullanan başka testleri sessizce bozuyordu. Artık yalnızca bu dosyanın testlerinde.
    """
    monkeypatch.setitem(sys.modules, "transformers", None)
    monkeypatch.setattr(g, "_ceviri", None)


if pytest is not None:
    _ceviri_modeli_kapali = pytest.fixture(autouse=True)(_ceviri_modeli_kapali)


def test_kutuphane_yapisi():
    gel = KUT["gelistirici"]
    for ad, t in gel["turler"].items():
        for k in ("cekim", "hareket", "kamera", "lens", "doku", "negatif"):
            assert t.get(k) is not None, f"{ad}.{k} eksik"
        assert t["negatif"] in KUT["negatifler"], f"{ad}: bilinmeyen negatif seti {t['negatif']}"
    assert "genel" in gel["turler"]


def test_tur_algilama():
    assert g.kural_gelistir("yağmurda yürüyen yaşlı adam")["tur"] == "insan"
    assert g.kural_gelistir("karda koşan tilki")["tur"] == "hayvan"
    assert g.kural_gelistir("sisli dağlar")["tur"] == "manzara"
    assert g.kural_gelistir("dumanı tüten kahve fincanı")["tur"] == "urun"
    assert g.kural_gelistir("gece otoyolda giden araba")["tur"] == "arac"
    assert g.kural_gelistir("soyut renkli şekiller")["tur"] == "soyut"
    assert g.kural_gelistir("belirsiz bir sahne")["tur"] == "genel"


def test_kelime_siniri():
    # kısa anahtarlar tam kelime olmalı: "atlet" -> at (hayvan) değil; "evren" -> ev (iç mekân) değil
    assert g.kural_gelistir("koşan atlet")["tur"] == "insan"
    assert "window light" not in g.kural_gelistir("evrende parlayan yıldızlar")["prompt"]
    assert g.eslesir(" büyük atı ", "=atı") and not g.eslesir(" atış ", "=atı")
    assert g.kural_gelistir("kızıl saçlı adam")["tur"] == "insan"
    assert g.kural_gelistir("kızıl tilki")["tur"] == "hayvan"     # "kız" tam kelime
    assert g.kural_gelistir("ağaçların gölgesinde uyuyan kedi")["tur"] == "evcil"  # kedi evcile düşer; "göl" gölgeyi tutmaz


def test_formul_ve_uzunluk():
    for fikir in ["yağmurda yürüyen yaşlı adam", "karda koşan kırmızı tilki", "gün batımında sahil",
                  "masada dumanı tüten kahve", "çatıda dans eden genç kız"]:
        s = g.gelistir(fikir)
        n = g.kelime_sayisi(s["prompt"])
        # 150: insan sahnesine Faz F anatomi + doğal hareket + köşe ipucu (~18 kelime) eklendi; Wan umT5 metin
        # sınırı 512 token (150 kelime ≈ 200 token), v40 derleyicisi ayrıca 120 kelime bütçesi uygular
        assert 60 <= n <= 150, f"{fikir}: {n} kelime"
        p = s["prompt"].lower()
        assert "camera" in p and "lens" in p and "light" in p, fikir


def test_isik_ve_hava():
    p = g.gelistir("gün batımında yağmurda yürüyen kadın")["prompt"]
    assert "golden hour" in p and "Raindrops" in p
    assert "Night scene" in g.gelistir("gece sokakta yürüyen adam")["prompt"]
    assert "window light" in g.gelistir("mutfakta yemek yapan kadın")["prompt"]


def test_kamera_istegi_ezer():
    s = g.gelistir("İstanbul Boğazı üzerinde drone çekimi")
    assert s["prompt"].startswith("Aerial drone shot")
    assert s["prompt"].lower().count("drone shot") == 1  # çekim tipi tekrarlanmaz
    assert "Fixed camera" in g.gelistir("sabit kamera, dalgalar kayalara çarpıyor")["prompt"]


def test_dikey():
    s = g.gelistir("kameraya konuşan kadın", dikey=True)
    assert s["prompt"].startswith("Vertical video,")
    assert s["negatif_turu"] == "dikey"
    assert "vertical frame" in s["prompt"]


def test_yalnizca_olumlu():
    assert "no " not in (" " + g.gelistir("yağmurda yürüyen yaşlı adam")["prompt"].lower())
    t = g.olumlu_yap("A man walks, no blur, no text, without people in the background. Soft light.")
    assert "no " not in t.lower() and "without" not in t.lower()
    assert "sharp focus" in t and "Soft light." in t


def test_sozluk_cevirisi():
    assert g.sozluk_cevir("karda koşan kırmızı tilki") == "a red fox running in the snow"
    assert g.sozluk_cevir("yağmurda yürüyen yaşlı adam") == "an elderly man walking in the rain"
    assert g.sozluk_cevir("çatıda dans eden genç kız") == "a young girl dancing on the rooftop"
    assert "horse" not in g.sozluk_cevir("gece sokakta koşan köpek")  # "at night" yeniden çevrilmez
    assert "çekim" not in g.sozluk_cevir("pencere ışığında gülümseyen kadın, yakın çekim")
    # çoğu kelime bilinmiyorsa karışık cümle yerine düzgün Türkçe kalır
    assert g.sozluk_cevir("uzay istasyonunda süzülen astronot") == "uzay istasyonunda süzülen astronot"


def test_ingilizce_girdi_cevrilmez():
    s = g.gelistir("A red fox running through snow")
    assert "a red fox running through snow" in s["prompt"]
    assert "yok" in s["yontem"]


def test_llm_hatasi_kurala_duser():
    s = g.gelistir("karda koşan tilki", llm=True)  # transformers yok -> kural tabanlı sonuç
    assert s["yontem"].startswith("kural")


def test_evcil_tur():
    assert g.kural_gelistir("çimende koşan köpek")["tur"] == "evcil"
    assert g.kural_gelistir("uyuyan kedi")["tur"] == "evcil"
    assert g.kural_gelistir("golden retriever parkta")["tur"] == "evcil"
    # yabani hayvanlar hâlâ hayvan türüne düşmeli
    assert g.kural_gelistir("karda koşan tilki")["tur"] == "hayvan"
    assert g.kural_gelistir("ormandaki aslan")["tur"] == "hayvan"
    # evcil prompta düşük kamera seviyesi olmalı
    p = g.kural_gelistir("uyuyan kedi")["prompt"].lower()
    assert "eye level" in p or "low" in p


def test_yeni_isik():
    p_bulutlu = g.gelistir("bulutlu havada yürüyen adam")["prompt"]
    assert "overcast" in p_bulutlu
    p_mavi = g.gelistir("mavi saat şehir manzarası")["prompt"]
    assert "blue hour" in p_mavi or "twilight" in p_mavi
    p_spot = g.gelistir("sahne ışığında dans eden dansçı")["prompt"]
    assert "spotlight" in p_spot.lower()


def test_lens_override_makro():
    p = g.gelistir("makro çiçek fotoğrafı")["prompt"]
    assert "macro" in p.lower()
    assert "100mm" in p


def test_bos_girdi():
    try:
        g.gelistir("  ")
    except ValueError:
        return
    raise AssertionError("boş girdi hata vermeli")


def test_bilesik_hayvan_adlari_evcil_degil():
    # "köpek"/"kedi" ile başlayan yabani hayvanlar evcil türüne ve "dog"/"cat" çevirisine düşmemeli
    for p in ("köpek balığı okyanusta yüzüyor", "köpekbalığı mercanlar arasında", "kedi balığı nehirde",
              "deniz aslanı kayada"):
        assert g.kural_gelistir(p)["tur"] == "hayvan", p
    s = g.gelistir("köpek balığı okyanusta yüzüyor")["prompt"]
    assert "shark" in s and "dog" not in s
    # gerçek evcil hayvanlar etkilenmemeli
    assert g.kural_gelistir("köpek yavrusu bahçede")["tur"] == "evcil"


def test_mavi_saat_urun_degil():
    # "saat" ürün tetikleyicisi "mavi saat"/"altın saat" ışık ifadesinde ürün şablonu açmamalı
    for p in ("mavi saat şehir manzarası", "mavi saatte deniz kenarı", "altın saatte tarla"):
        assert g.kural_gelistir(p)["tur"] != "urun", p
        assert "product" not in g.gelistir(p)["prompt"].lower(), p
    assert g.kural_gelistir("kol saati yakın çekim")["tur"] == "urun"


def test_insan_hareketi_eyleme_uygun():
    # Genel insan hareket bloğu yürüyüşe özgü olmamalı: oturan/dans eden birine
    # "her adımda topuktan parmağa, her adımda kalça salınımı" yazmak Wan'ı yanlış
    # harekete iter (70d6582 regresyonu).
    for p in ("sandalyede oturan kadın kitap okuyor", "çatıda dans eden kız", "masada yazı yazan adam"):
        s = g.gelistir(p)["prompt"].lower()
        for yuruyus in ("heel-to-toe", "each stride", "each step"):
            assert yuruyus not in s, (p, yuruyus)
        # Tam boy dans çekiminde yüz küçük kalır; mimik/nefes ayrıntısı yerine sürekli hareket istenir (A/B ab07)
        if "dans" not in p:
            assert "breathing" in s, p
            assert "micro-expressions" in s, p


def test_insansi_hareket():
    # yürüyen insan → walking aktivite (heel/gait)
    p_yuru = g.gelistir("yağmurda yürüyen yaşlı adam")["prompt"].lower()
    assert "walks" in p_yuru or "gait" in p_yuru or "stepping" in p_yuru, "yürüme hareketi eksik"
    # koşan insan → running aktivite
    p_kos = g.gelistir("parkta koşan genç kadın")["prompt"].lower()
    assert "run" in p_kos or "stride" in p_kos or "athletic" in p_kos, "koşma hareketi eksik"
    # dans eden → dance aktivite
    p_dans = g.gelistir("çatıda dans eden kız")["prompt"].lower()
    assert "danc" in p_dans or "rhythm" in p_dans or "sway" in p_dans, "dans hareketi eksik"
    # hayvan aktivite ile karışmamalı: insan yürüme kalıpları hayvana uygulanmamalı
    p_hayvan = g.gelistir("karda yürüyen tilki")["prompt"].lower()
    assert "heel" not in p_hayvan and "gait" not in p_hayvan, "hayvan aktivite ile karışmamalı"


def test_aktivite_yanlis_pozitif():
    # "oturma odası" oturan aktivitesini tetiklememeli; "oturma" ≠ "oturan"
    p_oda = g.gelistir("oturma odasında kitap okuyan çocuk")["prompt"].lower()
    assert "postural micro-adjustments" not in p_oda, "oturma odası yanlış aktivite tetikledi"
    # "gerilim" kelimesi germe aktivitesini tetiklememeli; "=gerinen" ≠ "gerilim"
    p_gerilim = g.gelistir("gerilim dolu bir sahne karanlık odada")["prompt"].lower()
    assert "spine lengthening" not in p_gerilim, "gerilim yanlış aktivite tetikledi"
    # "esnek" kelimesi esniyor aktivitesini tetiklememeli; "=esniyor" ≠ "esnek"
    p_esnek = g.gelistir("esnek jimnastikçi sahne üzerinde")["prompt"].lower()
    assert "spine lengthening" not in p_esnek, "esnek yanlış aktivite tetikledi"
    # "atlar" (hayvan/çoğul) atlama aktivitesini tetiklememeli; "=atlayan" ≠ "atlar"
    p_atlar = g.gelistir("çayırda koşan atlar gün batımında")["prompt"].lower()
    assert "biomechanics" not in p_atlar, "atlar yanlış aktivite tetikledi"
    # aktivite yalnız insan türüne uygulanmalı: robot yürürken insan yürüyüş kalıpları çıkmamalı
    p_robot = g.gelistir("fabrikada yürüyen robot")["prompt"].lower()
    assert "heel-to-toe" not in p_robot and "gait" not in p_robot, "robot yanlış aktivite aldı"
    # koşullar (conditions) koşma aktivitesini tetiklememeli
    p_kosul = g.gelistir("zor koşullarda çalışan işçiler")["prompt"].lower()
    assert "forward lean" not in p_kosul, "koşullar yanlış aktivite tetikledi"


def test_genis_aci_balik_gozu_degil():
    # "geniş açılı bir açılış planı" -> 8mm fisheye distorsiyonu çıkıyordu (şimşek videosu)
    p = g.gelistir("geniş açılı bir planda ovanın üzerinde fırtına bulutu")["prompt"]
    assert "Wide establishing shot" in p and "isheye" not in p
    assert "Fisheye" in g.gelistir("balık gözü lensle sokak")["prompt"]


def test_doga_sahnesine_insan_ve_sehir_sizmaz():
    p = g.gelistir("alacakaranlıkta ovada fırtına bulutu")["prompt"]
    assert "hair" not in p and "fabric" not in p and "city lights" not in p
    assert "Stormy sky" in p and "Blue hour" in p
    # "sahnelerde" spot ışığı tetiklemez
    assert "spotlight" not in g.gelistir("tüm sahnelerde aynı orman")["prompt"]


def test_anlatici_sesi_portre_acmaz():
    assert g.gelistir("ovada fırtına bulutu, Türkçe anlatıcı sesi")["lipsync"] is False
    assert g.gelistir("dış ses eşliğinde deniz kenarı")["lipsync"] is False
    assert g.gelistir("kameraya konuşan kadın")["lipsync"] is True
    assert g.gelistir("anlatıcı kameraya bakıp anlatıyor")["lipsync"] is True
    assert g.gelistir("kameraya konuşan kadın. İnsan, hayvan veya bina olmasın")["lipsync"] is False


def test_ceviri_parcalari():
    say = lambda t: len(t.split())  # noqa: E731
    metin = "Bir iki üç. Dört beş altı. " + " ".join(["kelime"] * 70) + ". Son."
    parcalar = g._ceviri_parcalari(metin, say, sinir=10)
    assert parcalar[0] == "Bir iki üç. Dört beş altı."
    assert parcalar[-1] == "Son." and len(parcalar) == 3


def test_olumsuz_yuklem_yarim_cumle_birakmaz():
    # Pod çıktısı (şimşek testi 3): "do not change" silinince "The shape ... of the cloud ." kalıyordu.
    t = g.olumlu_yap("The shape, size, and texture of the cloud do not change during the video. The movements are fluid.")
    assert t == "The shape, size, and texture of the cloud remain unchanged during the video. The movements are fluid."
    assert g.olumlu_yap("The camera never moves.") == "The camera remains still."
    # yüklemi olumsuz ve karşılığı bilinmeyen cümle tümden düşer, yarım kalmaz
    assert g.olumlu_yap("No people are visible. Rain falls.") == "Rain falls."
    # "with no X" ve noktalı virgüllü liste temiz kalır
    assert g.olumlu_yap("A street with no cars, quiet.") == "A street, quiet."
    assert g.olumlu_yap("A road; no cars; empty.") == "A road; empty."
    for t in ("The cloud does not change. Calm sea, without waves.", "Wind, no rain."):
        s = g.olumlu_yap(t)
        assert " ." not in s and ",." not in s and "  " not in s


def test_ceviri_oncesi_abartisiz():
    # opus-mt "abartısız"ı "non-existent"/"literally" diye çeviriyor: anlamdaşıyla değiştir.
    assert g.ceviri_oncesi_duzelt("zengin ama abartısız renkler") == "zengin ama doğal renkler"
    assert g.ceviri_oncesi_duzelt("Abartısız bir ışık.") == "Doğal bir ışık."
    assert g.ceviri_oncesi_duzelt("abartısızlık") == "abartısızlık"  # başka kelimeye dokunmaz


def test_yokluk_eki_sablon_tetiklemez():
    # Şimşek testi 4: "Yağmursuz kuru bir fırtına" yağmur damlası şablonunu ekletiyordu.
    assert not g.eslesir("yağmursuz kuru bir fırtına", "yağmur")
    assert not g.eslesir("sessiz bir oda", "ses")
    assert g.eslesir("yağmurlu bir sokak", "yağmur")
    p = g.gelistir("Yağmursuz kuru bir fırtına; hava kuru ve berraktır. Alacakaranlıkta şimşek.")["prompt"]
    assert "Raindrops" not in p and "wet ground" not in p
    assert "Raindrops" in g.gelistir("yağmurlu bir sokak")["prompt"]


def test_niteleyici_olumsuzluk_cumleyi_dusurmez():
    # "without rain" bir isim öbeğini niteler: yalnız o kısım silinir, cümle kalır.
    assert g.olumlu_yap("A dry storm without rain; the air is dry and clear.") == "A dry storm; the air is dry and clear."
    # yüklemin parçası olan "no" cümleyi düşürür (yarım "There are" kalmaz)
    assert g.olumlu_yap("There are no people. Rain falls.") == "Rain falls."


def test_olumsuz_obek_baglacta_biter():
    # Şimşek testi 5: "A dry storm without rain and the air is dry and clear." -> "A dry storm ."
    assert g.olumlu_yap("A dry storm without rain and the air is dry and clear.") == "A dry storm, the air is dry and clear."
    assert g.olumlu_yap("No people and no cars, a calm street.") == "A calm street."
    t = g.olumlu_yap("A dry storm without rain. Calm sea, without waves.")
    assert " ." not in t and t == "A dry storm. Calm sea."


# --- A/B v3 (Madde 3A/3B): dans donması ve kesik baş ---------------------------------------
_DONDURAN = ("relaxed groove", "unhurried", "simple weight shifts", "gentle bounce", "stable motion")


def test_hareketli_sahne_donduran_kalip_yok():
    """A/B v3 ab07/ab17: 'relaxed groove, unhurried, smooth stable motion' kişiyi ayakta bıraktı."""
    for fikir in ("stüdyoda dans eden kadın", "sokakta dans eden iki genç",
                  "trambolinde zıplayan çocuk", "parkta koşan genç kadın"):
        s = g.gelistir(fikir)["prompt"].lower()
        for kalip in _DONDURAN:
            assert kalip not in s, (fikir, kalip)


def test_dans_eylemi_basta_ve_surekli():
    s = g.gelistir("stüdyoda dans eden kadın")["prompt"].lower()
    assert "dances energetically" in s and "keeps moving" in s


def test_insan_sahnesinde_kadraj_guvenligi():
    """A/B v3: 40 videonun 5'inde baş kadraj dışıydı. Pozitif ipucu (CFG 1.0'da tek etkili yol) + negatif."""
    for fikir in ("gün batımında sahilde yürüyen kadın", "trambolinde zıplayan çocuk",
                  "stüdyoda dans eden kadın", "kameraya konuşan sunucu", "yaşlı balıkçı teknede ip sarıyor"):
        r = g.gelistir(fikir)
        assert "full head visible with generous headroom" in r["prompt"].lower(), fikir
        assert "head out of frame" in r["negatif_ek"], fikir


def test_hayvan_kosma_insan_hareketi_almaz():
    """H3 — aktivite döngüsü hayvan koşmasında hareket_hayvan anahtarını kullanmalı,
    'The person runs at a steady pace, arms pumping' gibi insan kalıbı vermemeli."""
    r = g.gelistir("karda koşan kutup tilkisi")
    p = r["prompt"].lower()
    assert r["tur"] == "hayvan", "tür hayvan olmalı"
    assert "the person runs" not in p, f"insan koşma kalıbı hayvana girdi: {p[:200]}"
    assert "arms pumping" not in p, "insan kol kalıbı hayvana girdi"
    # hayvan koşma promptunda 'animal' veya 'paw' veya 'stride' gibi bir hayvan terimi olmalı
    assert any(w in p for w in ("animal", "paw", "stride", "gallop", "wolf", "fox", "kutup")), (
        f"hayvan hareketi göstergesi yok: {p[:200]}")


def test_insansiz_sahnede_kadraj_ipucu_yok():
    for fikir in ("sisli kayalık sahil dalgaları", "kahve fincanı makro çekim", "soyut neon partikül akışı"):
        r = g.gelistir(fikir)
        assert "headroom" not in r["prompt"].lower() and not r["negatif_ek"], fikir


def test_insan_sahnesinde_kiyafet_tutarliligi():
    """FAZ D Madde 5: kareler arası ayakkabı/kıyafet rengi değişmesin (pozitif + negatif)."""
    for fikir in ("gün batımında sahilde yürüyen kadın", "stüdyoda dans eden kadın"):
        r = g.gelistir(fikir)
        assert "consistent clothing and matching shoe colors throughout" in r["prompt"].lower(), fikir
        assert "mismatched shoes, changing clothing colors" in r["negatif_ek"], fikir
        v = g.v40_derle(fikir)
        assert "consistent clothing" in v["prompt"].lower(), fikir   # v40 çekimi orta plansa ayakkabısız


def test_netlik_ve_el_ipucu_butce_yeterliyse_eklenir():
    """Faz J Madde 4 (Mert, Keko Shorts final izleme): yumuşak/bulanık kareler ve bozuk el/parmak.
    Bütçe yeterliyse pozitif prompta eklenir; EL ipucu yalnız insanlı/yakın-plan-dışı sahnede."""
    r = g.gelistir("bir adam parkta oturuyor")
    p = r["prompt"].lower()
    assert "crisp sharp focus" in p and "zero motion blur" in p
    assert "sharp well-defined hands and fingers" in p
    # Faz K Madde 3: hareket sırasında eller bulanıklaşıyordu — motion-blur'a özel karşı-ipucu
    assert "zero hand motion blur" in p and "even during fast movement" in p
    assert "blurry hands" in r["negatif_ek"] and "morphing fingers" in r["negatif_ek"]


def test_netlik_ipucu_insansiz_sahnede_de_eklenir_el_olmadan():
    r = g.gelistir("sisli kayalık sahil dalgaları")
    p = r["prompt"].lower()
    assert "crisp sharp focus" in p
    assert "sharp well-defined hands and fingers" not in p


def test_yumruk_ipucu_yalniz_yumruk_gecince_eklenir():
    """Faz J takip (KK, Keko Shorts ccccc.mp4 kare 370+ kanıtı): kapalı yumruk boğum/parmak
    ayrımı olmadan düz 'blob' render ediliyordu, aynı karede açık el doğruydu — EL_POZITIF
    yumruk pozuna özgü değildi. Yalnız 'yumruk' geçince eklenir."""
    r = g.gelistir("bir adam sıkılı yumrukla duruyor")
    p = r["prompt"].lower()
    assert "sharp well-defined hands and fingers" in p
    assert "clenched fist with visible knuckle creases" in p

    r2 = g.gelistir("bir adam parkta oturuyor")
    assert "clenched fist" not in r2["prompt"].lower()


def test_tabela_ve_doner_ipuclari_tetiklenince_eklenir():
    """Faz J Madde 6 (Mert): tabela/yazı geçen sahnelerde okunaksız 'AI harfleri', döner eti kulesi
    soyut bir şekle dönüşüyordu. Yalnız ilgili tetikleyici geçince eklenir."""
    r = g.gelistir("dönerci tabelası")
    p = r["prompt"].lower()
    assert "clean legible shop signage" in p and "crisp readable lettering" in p
    assert "authentic stacked vertical doner meat spit" in p

    r2 = g.gelistir("bir adam parkta oturuyor")
    p2 = r2["prompt"].lower()
    assert "shop signage" not in p2 and "doner meat spit" not in p2


def test_lipsync_yakin_planda_ayakkabi_istenmez():
    """Baş-omuz kadrajında ayakkabı istemek kadrajı genişletir, LatentSync yüzü küçülür (H2 bulgusu)."""
    r = g.gelistir("kameraya konuşan sunucu")
    assert r["lipsync"]
    p = r["prompt"].lower()
    assert "consistent clothing colors throughout" in p and "shoe" not in p
    assert "changing clothing colors" in r["negatif_ek"] and "shoes" not in r["negatif_ek"]
    assert "shoe" not in g.v40_derle("kameraya konuşan sunucu")["prompt"].lower()
    assert g._kiyafet({}, True, "Medium close-up portrait")["pozitif"] == "consistent clothing colors throughout"
    assert "shoe" in g._kiyafet({}, True, "Cinematic full shot")["pozitif"]


def test_orta_planda_ayakkabi_istenmez():
    """Bel/diz üstü kadrajda ayak görünmez: ayakkabı istemek kadrajı genişletir (H2 bulgusu)."""
    for cekim in ("Cinematic medium shot", "natural handheld medium shot", "Medium wide shot — knees up"):
        assert "shoe" not in g._kiyafet({}, True, cekim)["pozitif"], cekim
    p = g.gelistir("yaşlı balıkçı teknede ip sarıyor")["prompt"].lower()
    assert p.startswith("cinematic medium shot") and "consistent clothing colors throughout" in p and "shoe" not in p
    assert "matching shoe colors" in g.gelistir("gün batımında sahilde yürüyen kadın")["prompt"].lower()


def test_insansiz_sahnede_kiyafet_eki_yok():
    for fikir in ("sisli kayalık sahil dalgaları", "kahve fincanı makro çekim", "karda koşan kutup tilkisi"):
        r = g.gelistir(fikir)
        assert "consistent clothing" not in r["prompt"].lower() and "mismatched shoes" not in r["negatif_ek"], fikir


def test_ziplama_kamera_cumlesi_olumlu_yap_ile_silinmez():
    """'never leaves the frame' olumlu_yap'ta silinip kamera cümlesi kayboluyordu."""
    s = g.gelistir("trambolinde zıplayan çocuk")["prompt"].lower()
    assert "headroom above the highest point of the jump" in s


def test_kadraj_negatifi_kutuphane_setlerinde():
    neg = g.kutuphane()["negatifler"]
    for k in ("karakter", "dikey", "lipsync"):
        assert "cropped head" in neg[k] and "head out of frame" in neg[k], k


# --- Madde 3D: uydurma yok, olumsuzluk pozitiften silinip negatife -------------------------
def test_olumsuz_oge_pozitife_girmez_negatife_gider():
    r = g.gelistir("karlı ormanda yürüyen adam, yağmur olmasın")
    p = r["prompt"].lower()
    assert not re.search(r"\brain\b", p) and "yağmur" not in p and "olmasın" not in p, p
    assert "rain" in r["negatif_ek"]


def test_insan_yasagi_sahneyi_insan_turune_sokmaz():
    """'insan veya hayvan olmasın' önceden türü insan yapıp insan hareketi/kadraj kalıbı ekliyordu."""
    r = g.gelistir("boş bir sahil, insan veya hayvan olmasın")
    assert r["tur"] != "insan" and "the person" not in r["prompt"].lower()
    assert "headroom" not in r["prompt"].lower()
    assert "people" in r["negatif_ek"] and "animals" in r["negatif_ek"]


def test_siz_eki_ve_ingilizce_olumsuzluk():
    r = g.gelistir("yağmursuz bir bulutlu gökyüzü")
    assert "rain" in r["negatif_ek"] and "yağmur" not in r["prompt"].lower()
    assert not re.search(r"\brain\b", r["prompt"].lower())
    r = g.gelistir("a quiet street at night without cars")
    assert "cars" in r["negatif_ek"] and "cars" not in r["prompt"].lower()


def test_olumsuz_liste_onceki_tumceyi_yasaklamaz():
    assert g.olumsuzlari_ayikla("karlı ormanda yürüyen adam, yağmur olmasın") == ("karlı ormanda yürüyen adam", ["yağmur"])
    assert g.olumsuzlari_ayikla("boş bir sahil, insan veya hayvan olmasın") == ("boş bir sahil", ["insan", "hayvan"])
    assert g.olumsuzlari_ayikla("İnsan, hayvan, bina veya araç olmasın. Gece çöl.") == (
        "Gece çöl.", ["İnsan", "hayvan", "bina", "araç"])
    assert g.olumsuzlari_ayikla("sessiz bir kütüphane") == ("sessiz bir kütüphane", [])


def test_ingilizce_fikirde_at_edati_hayvan_turu_degil():
    """'street at night' -> Türkçe 'at' (horse) sahneyi hayvan türüne sokuyordu."""
    assert g.gelistir("a quiet street at night")["tur"] != "hayvan"
    assert g.gelistir("çayırda koşan at")["tur"] == "hayvan"


def test_llm_uydurma_denetimi():
    """A/B v3: ab07 tişört+kot, ab08 çıplak gövde, ab06 dökme/karaf kullanıcı yazmadan eklendi."""
    assert g.uydurmalar("çatıda dans eden genç a young man dancing on a rooftop",
                        "a young man in a white oversized t-shirt and wide-leg black jeans dances") == ["t-shirt", "jeans"]
    assert g.uydurmalar("yaşlı balıkçı an elderly fisherman", "a shirtless elderly fisherman") == ["shirtless"]
    assert g.uydurmalar("kahve fincanı a coffee cup", "espresso pours from a carafe") == ["pours", "carafe"]
    assert g.uydurmalar("kırmızı elbiseli kadın a woman in a red dress", "a woman in a red dress walks") == []


def test_llm_sistem_promptu_uydurma_istemiyor():
    assert "clothing, features ONLY if the user wrote them" in g.SISTEM
    assert "NEVER invent clothing" in g.SISTEM


class _SahteLLM:
    """Betik modunda (pytest yok) da çalışsın diye LLM elle değiştirilir."""
    def __init__(self, cikti):
        self.cikti, self.eski = cikti, None

    def __enter__(self):
        self.eski, g.llm_gelistir = g.llm_gelistir, (lambda *a, **k: self.cikti)

    def __exit__(self, *a):
        g.llm_gelistir = self.eski


def test_llm_uydurma_ciktisi_reddedilir():
    uydurma = ("Cinematic full shot, a young man in a white oversized t-shirt and wide-leg black jeans dances "
               "energetically on a city rooftop at sunset, stepping and turning in big continuous moves. Fixed "
               "camera at chest height, the whole body in frame. Warm orange sky behind him, low sun from the side "
               "with a subtle rim light. Shot on 35mm lens, moderate depth of field, natural colors, lively motion.")
    with _SahteLLM(uydurma):
        r = g.gelistir("çatıda dans eden genç adam", llm=True)
    assert "jeans" not in r["prompt"] and r["yontem"].startswith("kural")


def test_llm_yasakli_oge_ciktisi_reddedilir():
    cikti = ("Cinematic wide establishing shot, an empty beach at dawn where gentle waves roll onto the sand. "
             "A few people walk along the waterline in the distance. The camera glides slowly forward at a low "
             "height. Soft pink morning light, pale blue sky, light mist over the water. Shot on 24mm lens, deep "
             "focus, subtle film grain, natural colors, calm and quiet documentary realism, smooth motion.")
    with _SahteLLM(cikti):
        r = g.gelistir("boş bir sahil, insan olmasın", llm=True)
    assert "people" not in r["prompt"].lower() and r["yontem"].startswith("kural")


# --- Araç/Sürücü Ölçek Düzeltmesi: minyatür oyuncak araba ve dev insanlar engellenecek --------
def test_arac_sahnesinde_olcek_pozitifi_var():
    """H3 — araç sahnelerinde full-size ölçek ipucu pozitif prompta girmeli."""
    r = g.gelistir("dağ zirvesinde yol alan araba")
    p = r["prompt"].lower()
    assert r["tur"] == "arac", f"tur araba olmalı: {r['tur']}"
    assert "full-size" in p or "realistic vehicle" in p or "real-world scale" in p, (
        f"araç ölçek ipucu yok: {p[:300]}")
    assert "driver" in p or "cabin" in p or "windshield" in p, (
        f"sürücü/kabin ipucu yok: {p[:300]}")


def test_arac_sahnesinde_olcek_negatifi_var():
    """H3 — araç sahnelerinde minyatür/oyuncak araba negatifte olmalı."""
    r = g.gelistir("dağ zirvesinde yol alan araba")
    neg = r["negatif_ek"].lower()
    assert "miniature" in neg or "toy car" in neg or "rc car" in neg, (
        f"minyatür araba negatifi yok: {neg}")
    assert "giant people" in neg or "car roof" in neg or "driver outside cabin" in neg, (
        f"sürücü ölçek negatifi yok: {neg}")


def test_insan_sahnesinde_arac_olcek_yok():
    """H3 — insan sahnelerinde araç ölçek ipucu girmemeli."""
    r = g.gelistir("parkta yürüyen adam")
    p = r["prompt"].lower()
    neg = r["negatif_ek"].lower()
    assert "full-size realistic vehicle" not in p, f"insan sahnesine araç ölçeği girdi: {p[:200]}"
    assert "miniature toy car" not in neg, f"insan sahnesine araç negatifi girdi: {neg}"


def test_v40_arac_sahnesinde_olcek_pozitifi_var():
    """H3 — v40_derle yolunda da araç ölçek ipucu olmalı."""
    r = g.v40_derle("köyde duran kamyon")
    p = r["prompt"].lower()
    assert r["tur"] == "arac", f"tur araç olmalı: {r['tur']}"
    assert "full-size" in p or "realistic vehicle" in p or "real-world scale" in p, (
        f"v40 araç ölçek ipucu yok: {p[:300]}")


if __name__ == "__main__":
    # Dosyanın SONUNDA olmalı: ortadaki eski blok kendinden sonra tanımlanan testleri atlıyordu.
    testler = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_")]
    for ad, fn in testler:
        fn()
        print(f"ok  {ad}")
    print(f"{len(testler)} test geçti")


# --- FAZ E PR-B: gerçek zamanlı (1x) hareket hızı ---------------------------------------------
def test_yavas_istenmedikce_agir_cekim_sozcugu_yok():
    for fikir in ("sahilde yürüyen kadın", "sisli orman manzarası", "ürün şişesi dönüyor",
                  "köpek parkta koşuyor sonra yavaşlıyor"):
        for r in (g.gelistir(fikir), g.v40_derle(fikir), g.v40_derle(fikir, dikey=True)):
            p = r["prompt"]
            assert not re.search(r"\bslow(ly)?\b|slow[- ]?motion", p, re.I), (fikir, p)
            assert p.count("Real-time 1x speed") == 1, (fikir, p)   # manzarada "brisk"sız sürüm


def test_yavas_istenince_dokunulmaz():
    r = g.gelistir("ağır çekim su damlası")
    assert "slow motion" in r["prompt"] and "real-time 1x" not in r["prompt"].lower()
    r = g.gelistir("yavaşça koşan adam")
    assert "slow-motion running gait" in r["prompt"] and "real-time 1x" not in r["prompt"].lower()


def test_agir_cekim_olmasin_istek_sayilmaz():
    p = g.gelistir("ağır çekim olmasın, sahilde koşan adam")["prompt"]
    assert "slow" not in p.lower() and "real-time 1x" in p.lower(), p


def test_yavas_yuruyen_agir_cekim_degil():
    """Faz H M2 (Mert): 'yavaş/sakin yürüyen' ASLA ağır çekim sayılmaz — gerçek zamanlı sakin yürüyüş
    ipucu alır, model bunu 0.5x slow-motion'a çevirip yerinde sektirmesin."""
    for fikir in ("yavaş yürüyen yaşlı adam", "sakin yürüyen kadın", "parkta yavaşça yürüyen çocuk"):
        assert not g.yavas_istendi(fikir), fikir
        p = g.gelistir(fikir)["prompt"]
        # "not slow motion" bilerek eklenen olumsuzlama (HIZ_IPUCU_YAVAS_YURUYUS); onun dışında hiçbir
        # "slow"/"slowly"/"slow motion" kalıntısı kalmamalı.
        kalinti = re.sub(r"\bnot\s+slow[- ]?motion\b", "", p, flags=re.I)
        assert not re.search(r"\bslow(ly)?\b|slow[- ]?motion", kalinti, re.I), (fikir, p)
        assert "not slow motion" in p.lower() and "continuous forward stride" in p.lower(), p


def test_yavas_yuruyen_gercek_zamanli_hiz_ipucu():
    assert g.hiz_ipucu(" yavaş yürüyen adam ", "insan", "walking") == g.HIZ_IPUCU_YAVAS_YURUYUS
    assert g.hiz_ipucu(" sakin yürüyen kadın ", "insan", "walking") == g.HIZ_IPUCU_YAVAS_YURUYUS
    # koşuda "yavaş" kalıbı bu kapıya girmez: koşuyu yavaşlatmak ağır çekim demektir (ayrı dal)
    assert g.hiz_ipucu(" yavaş koşan adam ", "insan", "running", yavas=True) is None


def test_yavasca_kosan_hala_agir_cekim():
    """'yavaşça koşan' bare 'yavaş yürüyen'den farklı: koşu fiziksel olarak yavaşlatılamaz, zaten
    ağır çekim isteği sayılır (_TR_YAVAS_KOS ile aynı kalıp, Faz H'den önceki davranış korunur)."""
    assert g.yavas_istendi("yavaşça koşan adam")
    p = g.gelistir("yavaşça koşan adam")["prompt"]
    assert "slow-motion running gait" in p and "real-time 1x" not in p.lower()


def test_sadece_acik_agir_cekim_kaliplari_sayilir():
    """Yalnız 'yavaş çekim/ağır çekim/slow motion/0.5x' açık istek sayılır (Mert, Faz H M2)."""
    for fikir in ("ağır çekim su damlası", "yavaş çekim patlama", "slow motion explosion", "0.5x hızında araba"):
        assert g.yavas_istendi(fikir), fikir
    for fikir in ("yavaş yürüyen adam", "yavaşlayan araba", "sakin bir sahil"):
        assert not g.yavas_istendi(fikir), fikir


def test_lipsync_hiz_ipucu_almaz():
    p = g.gelistir("kameraya konuşan kadın")["prompt"]
    assert "real-time 1x" not in p.lower() and "slow" not in p.lower()


def test_llm_agir_cekim_ifadesi_temizlenir():
    cikti = ("Cinematic full shot, a woman walks barefoot along the wet sand of an empty beach at golden hour, "
             "shown in smooth slow motion. The camera slowly tracks sideways alongside her at eye level. Gentle "
             "waves roll in behind her, warm low sun from the side with a soft rim light on her hair. Shot on "
             "35mm lens, moderate depth of field, natural colors, subtle film grain, calm documentary realism.")
    with _SahteLLM(cikti):
        r = g.gelistir("sahilde yürüyen kadın", llm=True)
    assert r["yontem"].startswith("LLM"), r["yontem"]
    p = r["prompt"]
    assert not re.search(r"\bslow(ly)?\b|slow[- ]?motion", p, re.I), p
    assert "steadily tracks" in p and "at natural real-time speed" in p and "real-time 1x speed" in p.lower()


def test_duran_aracta_hiz_ipucu_yok():
    for fikir in ("eski bir araba sokakta park etmiş duruyor", "kırmızı araba garajda park halinde duruyor"):
        for r in (g.gelistir(fikir), g.v40_derle(fikir)):
            p = r["prompt"].lower()
            assert "real-time 1x" not in p and "brisk" not in p, (fikir, p)


def test_manzarada_sakin_hiz_ipucu():
    for r in (g.gelistir("gün batımında sisli dağ manzarası"), g.v40_derle("gün batımında sisli dağ manzarası")):
        p = r["prompt"]
        assert r["tur"] == "manzara" and "Real-time 1x speed." in p and "brisk" not in p.lower(), p


def test_lipsync_v40_hiz_ipucu_almaz():
    p = g.v40_derle("kameraya konuşan kadın")["prompt"].lower()
    assert "real-time 1x" not in p


def test_lipsync_disi_konusma_sahnesi_hiz_ipucu_almaz():
    for fikir in ("yakın plan konuşan kadın", "sahilde arkadaşıyla konuşan adam"):
        for r in (g.gelistir(fikir), g.v40_derle(fikir)):
            assert "real-time 1x" not in r["prompt"].lower(), (fikir, r["prompt"])



# --- Faz F Görev 2: anatomi ipucu ------------------------------------------------------------
def test_insan_sahnesinde_anatomi_ipucu_ve_negatifi():
    for fikir in ("çatıda dans eden genç kız", "sahilde koşan adam"):
        r = g.gelistir(fikir)
        assert "Strictly two arms and two legs, anatomically correct human body" in r["prompt"], fikir
        for r in (r, g.v40_derle(fikir)):   # v40 medium shot'ta bacaksız sürüm (yakın çekim kuralı)
            assert "anatomically correct human body" in r["prompt"].lower(), fikir
            assert "three arms" in r["negatif_ek"] and "fused limbs" in r["negatif_ek"], fikir


def test_yakin_plan_ve_lipsyncte_bacaksiz_anatomi_ipucu():
    for fikir in ("kameraya konuşan kadın", "yakın plan portre gülümseyen adam"):
        p = g.gelistir(fikir)["prompt"]
        assert "anatomically correct human body" in p.lower() and "two legs" not in p.lower(), (fikir, p)


def test_insansiz_sahnede_anatomi_yok():
    for fikir in ("sisli kayalık sahil dalgaları", "karda koşan kırmızı tilki"):
        r = g.gelistir(fikir)
        assert "anatomically" not in r["prompt"].lower() and "three arms" not in r["negatif_ek"], fikir


# --- Faz F Görev 3: insansı doğal hareket + köşe gölgesi ------------------------------------------
def test_insan_sahnesinde_dogal_hareket_ipucu_ve_negatifi():
    for fikir in ("sahilde koşan adam", "çatıda dans eden genç kız", "bankta oturan kadın"):
        for r in (g.gelistir(fikir), g.v40_derle(fikir)):
            assert "lifelike posture and weight shift" in r["prompt"].lower(), (fikir, r["prompt"])
            for t in ("robotic movement", "stiff gait", "unnatural puppet motion", "jittery limbs"):
                assert t in r["negatif_ek"], (fikir, t)


def test_yuruyus_kinetigi_yalniz_yuruyuste():
    for r in (g.gelistir("parkta yürüyen yaşlı adam"), g.v40_derle("parkta yürüyen yaşlı adam")):
        assert "walking kinetics" in r["prompt"].lower() and "arm swing" in r["prompt"].lower(), r["prompt"]
    # koşu/dans "walking"e dönmesin (ERR-FOX-03); oturan özne yürümesin; lipsync kadrajı genişlemesin
    for fikir in ("sahilde koşan adam", "çatıda dans eden genç kız", "bankta oturan kadın", "kameraya konuşan kadın",
                  "yürüyüş yolunda bankta oturan adam"):
        for r in (g.gelistir(fikir), g.v40_derle(fikir)):
            assert "walking kinetics" not in r["prompt"].lower(), (fikir, r["prompt"])


def test_lipsyncte_govde_hareketi_ipucu_yok():
    r = g.gelistir("kameraya konuşan kadın")
    assert r["lipsync"] and "weight shift" not in r["prompt"].lower(), r["prompt"]
    assert "robotic movement" in r["negatif_ek"]


def test_robot_kukla_isteginde_hareket_negatifi_cikar():
    for fikir in ("robot gibi dans eden adam", "kukla gibi hareket eden kadın"):
        r = g.gelistir(fikir)
        assert "robotic movement" not in r["negatif_ek"] and "puppet" not in r["negatif_ek"], fikir
        assert "three arms" in r["negatif_ek"], fikir                # anatomi engeli yine geçerli


def test_hayvan_ve_insansiz_sahnede_insan_hareketi_yok():
    for fikir in ("çayırda yürüyen at", "karda koşan kırmızı tilki", "parkta yürüyen köpek", "sisli kayalık sahil dalgaları"):
        for r in (g.gelistir(fikir), g.v40_derle(fikir)):
            p = r["prompt"].lower()
            assert "two legs" not in p and "two arms" not in p and "walking kinetics" not in p, (fikir, p)
            assert "weight shift" not in p and "robotic movement" not in r["negatif_ek"], fikir


def test_kose_pozitifi_tum_sahnelerde():
    for fikir in ("sisli kayalık sahil dalgaları", "karda koşan kırmızı tilki", "sahilde koşan adam",
                  "kameraya konuşan kadın", "masada dumanı tüten kahve"):
        for r in (g.gelistir(fikir), g.v40_derle(fikir)):
            assert "clean frame corners" in r["prompt"].lower(), (fikir, r["prompt"])


def test_lipsync_doku_cumlesi_yarim_kalmaz():
    p = g.gelistir("kameraya konuşan kadın")["prompt"]
    assert not re.search(r"\b(?:but|and|or)\.", p), p


def test_butce_isik_ve_havayi_korur():
    """Y2 #270: bütçe aşılınca sondan değil önce lens/doku/sfx/son atılır; gece + yağmur ışığı kalır."""
    fikir = "yağmurda şemsiyeyle yürüyen kadın, gece şehir"
    for r in (g.gelistir(fikir), g.v40_derle(fikir)):
        p = r["prompt"]
        assert "raindrops fall" in p.lower() and "night scene lit" in p.lower(), p
        assert "two arms" in p.lower() and "walking kinetics" in p.lower(), p
        assert g.kelime_sayisi(p) <= 150, g.kelime_sayisi(p)


def test_oncelikli_derle_atma_sirasi():
    parca = [(None, "Alpha beta gamma"), ("lens", "Lens " * 5), ("son", "Son " * 5), (None, "Light delta")]
    kur = lambda ms: " ".join(ms)
    p = g._oncelikli_derle(parca, kur, 10)
    assert "Son" not in p and "Lens" in p and p.endswith("Light delta"), p
    p = g._oncelikli_derle(parca, kur, 5)
    assert "Son" not in p and "Lens" not in p and "Light delta" in p, p


def test_korku_stilinde_kose_pozitifi_yok():
    for fikir in ("karanlık koridorda korku dolu yürüyen kadın", "gerilim dolu gece sokakta koşan adam"):
        for r in (g.gelistir(fikir), g.v40_derle(fikir)):
            assert "clean frame corners" not in r["prompt"].lower(), (fikir, r["prompt"])
            assert "three arms" in r["negatif_ek"], fikir


# --- Faz F: gardırop halüsinasyonu + pozlama kayması ---------------------------------------------
def test_pozlama_kararliligi_tum_sahnelerde():
    """Faz F P1: tek çekim içinde parlaklık 83.9 -> 142.5 çıktı. Turbo'da negatif ölü, pozitif şart."""
    for fikir in ("Parkta yürüyen bir adam", "Gün batımında sakin bir göl", "karda koşan kırmızı tilki",
                  "kameraya konuşan kadın"):
        for r in (g.gelistir(fikir), g.v40_derle(fikir)):
            assert "steady exposure" in r["prompt"].lower(), (fikir, r["prompt"])


def test_isigin_degistigi_sahnede_pozlama_kararliligi_yok():
    for fikir in ("şimşek çakan fırtınalı gökyüzü", "havai fişek gösterisi", "yanıp sönen neon tabela"):
        for r in (g.gelistir(fikir), g.v40_derle(fikir)):
            assert "steady exposure" not in r["prompt"].lower(), (fikir, r["prompt"])


def test_faz_f_eklerinden_sonra_kelime_tavani_asilmiyor():
    for fikir in ("Parkta yürüyen bir adam", "kameraya konuşan kadın", "çatıda dans eden genç kız",
                  "yağmurda şemsiyeyle yürüyen kadın, gece şehir", "karanlık koridorda korku dolu yürüyen kadın"):
        for r in (g.gelistir(fikir), g.v40_derle(fikir)):
            assert g.kelime_sayisi(r["prompt"]) <= 150, (fikir, g.kelime_sayisi(r["prompt"]))


def test_faz_f_ekleri_isik_cumlesini_dusurmuyor():
    """Y2 #270 regresyonu Faz F'te tekrarladı: _oncelikli_derle 120'ye inemeyince _butce_denetle sondan
    kırpıyor ve ışık cümlesi gidiyordu. Yeni ekler kısa tutuldu; ışık/hava her iki yolda da kalmalı."""
    fikir = "yağmurda şemsiyeyle yürüyen kadın, gece şehir"
    for r in (g.gelistir(fikir), g.v40_derle(fikir)):
        p = r["prompt"].lower()
        assert "night scene lit" in p, p          # ışık cümlesi
        assert "raindrops fall" in p, p           # hava cümlesi
        assert g.kelime_sayisi(r["prompt"]) <= 150


def test_isik_netlik_ipucu_yalniz_haze_mist_iceren_isikta_eklenir():
    """Faz K Madde 2 (Mert, Keko v2 viralite incelemesi sonrası): kütüphanedeki sabah/şafak ışık
    tarifi 'gentle warm haze' içeriyor, bu kare 0'dan itibaren tül/sis bulanıklığına dönüşüyordu.
    Yalnız haze/mist geçen ışık tarifinde kare-0 netlik karşı-ipucu eklenir."""
    assert g._isik_netlik_ipucu("Soft early morning light from the side with a gentle warm haze")
    assert g._isik_netlik_ipucu("Bright natural daylight with soft shadows and clear sky") is None
    assert g._isik_netlik_ipucu("") is None
    assert g._isik_netlik_ipucu(None) is None

    r = g.gelistir("sabah")
    p = r["prompt"].lower()
    assert "crystal clear unobstructed camera lens from the very first frame" in p
    assert "zero foreground haze" in p

    r2 = g.gelistir("öğle vakti")
    assert "crystal clear unobstructed camera lens" not in r2["prompt"].lower()


def test_yokluk_eki_kahramani_silmez():
    # "Hırsız çatıdan atlıyor" -> "çatıdan atlıyor": -sız ile biten kişi ve nitelik sözcükleri siliniyordu
    for fikir in ("Hırsız çatıdan atlıyor", "Fransız kafesinde oturan kadın", "Kimsesiz çocuk koşuyor", "Hareketsiz duran kartal"):
        assert g.olumsuzlari_ayikla(fikir) == (fikir, [])
    assert g.olumsuzlari_ayikla("Yağmursuz gökyüzü") == ("gökyüzü", ["Yağmur"])


def test_yok_olmak_ve_yok_etmek_olumsuzluk_degil():
    for fikir in ("Dünyayı yok eden dev meteor", "Hızla yok olan buzullar", "Savaşta yok edilen şehir"):
        assert g.olumsuzlari_ayikla(fikir) == (fikir, [])
    assert g.olumsuzlari_ayikla("sahilde koşan at, bulut yok") == ("sahilde koşan at", ["bulut"])
