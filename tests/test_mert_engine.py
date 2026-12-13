"""mert_engine ince kütüphanesi (prompt.parser + audio.sfx) birim testleri, GPU gerektirmez."""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def test_import():
    from mert_engine import VERSION
    assert VERSION == "1.1.0"


def test_registry_register_and_get():
    from mert_engine.core.registry import register, get

    @register("test_cat", "foo", default=True)
    def foo_fn():
        return "foo"

    result = get("test_cat", "foo")
    assert result() == "foo"


def test_registry_autodiscover():
    from mert_engine.core.registry import autodiscover, list_all
    autodiscover()
    cats = list_all()
    # İnce kütüphane: kayıtlı tek bileşen audio.sfx (üretim/renk/büyütme video/runpod'da)
    assert "sfx" in cats["audio"]


def test_version_constants():
    from mert_engine.version import VERSION, ENGINE_NAME, BRAND
    assert ENGINE_NAME == "Mert"
    assert "Mert" in BRAND


def test_prompt_parser_sfx():
    from mert_engine.prompt.parser import parse
    result = parse("köpek havlıyor ve fırtına çıkıyor, dramatik sahne")
    assert "dog_bark" in result.sfx_triggers
    assert "storm" in result.sfx_triggers
    assert result.visual_prompt  # something left as visual


def test_prompt_parser_speech():
    from mert_engine.prompt.parser import parse
    result = parse('adam "Merhaba dünya" diyor ve uçak geçiyor')
    assert "Merhaba dünya" in result.speech_text
    assert "airplane" in result.sfx_triggers


def test_sfx_catalog_coverage():
    from mert_engine.audio.sfx import SFX_CATALOG
    from mert_engine.prompt.parser import SFX_KEYWORDS
    # Every canonical name from keywords must exist in catalog
    for canon in SFX_KEYWORDS.values():
        assert canon in SFX_CATALOG, f"'{canon}' missing from SFX_CATALOG"


def test_prompt_parser_english():
    from mert_engine.prompt.parser import parse
    result = parse("wolf howling in the forest, rain falling, thunder")
    assert "wolf_howl" in result.sfx_triggers
    assert "forest_ambience" in result.sfx_triggers
    assert "thunder" in result.sfx_triggers


def test_parser_sahte_konusma_yok():
    """Fiilden sonra gelen metin konuşma sayılmamalı; kelime içi 'der'/'söyler' eşleşmemeli."""
    from mert_engine.prompt.parser import parse
    for p in ("adam eve gider ve kapıyı açar", "ender bir manzara", "kadın derin bir nefes alır"):
        r = parse(p)
        assert r.speech_text == "", (p, r.speech_text)
        assert r.visual_prompt == p, (p, r.visual_prompt)


def test_parser_tirnak_ve_iki_nokta_konusma():
    from mert_engine.prompt.parser import parse
    r = parse('"Merhaba" diyor kız')
    assert r.speech_text == "Merhaba" and r.visual_prompt == "kız"
    r = parse("kız “Seni seviyorum” diye fısıldıyor")
    assert r.speech_text == "Seni seviyorum" and r.visual_prompt == "kız"
    r = parse("anlatıcı der: Bu şehir hiç uyumaz. Gece çöker.")
    assert r.speech_text == "Bu şehir hiç uyumaz"
    assert parse("The man says: welcome to the show").speech_text == "welcome to the show"


def test_parser_sfx_kelime_ici_eslesmez():
    """'film'->fil, 'yatakta'->at, 'smooth'->moo, 'window'->wind, 'karanlık'->kar gibi alt dize eşleşmeleri yok."""
    from mert_engine.prompt.parser import parse
    for p in ("yatakta uzanan sarı saçlı kadın, film sahnesi", "karanlık sokakta duran adam",
              "A smooth cinematic shot of a window, been there", "ağaçların arasında duran çocuk",
              "kahve fincanı masada, camii önünde", "Katil kaçıyor, kurtarma ekibi geliyor"):
        assert parse(p).sfx_triggers == [], (p, parse(p).sfx_triggers)
    # gerçek anahtarlar çekim/çoğul ekleriyle hâlâ yakalanır
    s = parse("kediler bahçede, at koşuyor, kuşlar ötüyor, yağmurlu bir sabah").sfx_triggers
    assert {"cat_meow", "horse_neigh", "birds_chirping", "rain"} <= set(s), s


def test_registry_acik_default_sonradan_kaydedilse_de_kazanir():
    from mert_engine.core import registry
    cat = "_test_default_kat"
    registry.register(cat, "ilk")(object())
    registry.register(cat, "asil", default=True)(object())
    registry.register(cat, "son")(object())
    assert registry._DEFAULTS[cat] == "asil"


def _ffmpeg_var():
    import shutil
    return shutil.which("ffmpeg") and shutil.which("ffprobe")


def test_sfx_sessiz_videoya_karisir(tmp_path):
    import subprocess
    import pytest
    if not _ffmpeg_var():
        pytest.skip("ffmpeg yok")
    from mert_engine.audio.sfx import mix_sfx_into_video, _has_audio, _duration
    v = str(tmp_path / "sessiz.mp4")
    w = str(tmp_path / "sfx.wav")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    "testsrc=size=160x120:rate=16", "-t", "3", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", v], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    "sine=f=440:d=2", "-ar", "48000", w], check=True)
    assert not _has_audio(v)
    out = mix_sfx_into_video(v, [w])
    assert out != v and _has_audio(out)
    assert abs(_duration(out) - 3.0) < 0.3


def test_parser_ingilizce_at_edati_at_kisnemesi_degil():
    """6 Ara A/B v3: zenginleştirilmiş İngilizce promptlardaki 'at eye level', 'at chest height'
    her videoya horse_neigh + doğa ambiyansı ekliyordu (stüdyo sahnesinde bile)."""
    import json
    from pathlib import Path
    from mert_engine.prompt.parser import parse
    liste = Path(__file__).resolve().parents[1] / "video" / "promptlar" / "ab_test_listesi.json"
    for t in json.load(open(liste, encoding="utf-8"))["testler"]:
        for p in (t["eski"], t["yeni"]):
            assert "horse_neigh" not in parse(p).sfx_triggers, (t["id"], parse(p).sfx_triggers)
    assert parse("A horse gallops across the field at dawn").sfx_triggers == ["horse_neigh"]
    # Türkçe 'at' hâlâ at
    assert "horse_neigh" in parse("çayırda beyaz bir at koşuyor").sfx_triggers


def test_parser_dil_duyarli_tum_turkce_anahtarlar():
    """Mert (6 Ara): ses ayrıştırıcı her zaman dil-duyarlı. İngilizce metinde hiçbir Türkçe anahtar
    (ok -> arrow, kar -> snow, deniz ...) aranmaz; Türkçe harfli her anahtar Türkçe kümesinde."""
    from mert_engine.prompt import parser as P
    assert all(k in P._TURKCE_ANAHTARLAR for k in P.SFX_KEYWORDS if P._TR_HARF.search(k))
    assert P.parse("The robot says it is ok and walks into the room").sfx_triggers == ["robot_beep"]
    assert "arrow_whoosh" in P.parse("okçu ok atıyor, gerilim dolu sahne").sfx_triggers


def test_ses_kurallari_mert_karari():
    """Mert (6 Ara): görüntüye ait doğal ses AÇIK; sahneyle alakasız ses (kapalı mekânda doğa) ve
    kullanıcının kapattığı ses ('sessiz/rüzgârsız/müziksiz') üretilmez."""
    from mert_engine.prompt.parser import parse
    # doğal ortam sesi açık
    assert parse("karda koşan tilki").sfx_triggers == ["snow_wind"]
    assert "ocean_waves" in parse("fırtınalı denizde dev dalgalar").sfx_triggers
    # kapalı mekân: açık hava sesleri yasak listesinde (MMAudio negatifi + ses QC); Mert (7 Ara):
    # yalnız görüntüdeki hareketin sesi (dans adımı / trambolin zıplaması), ortam sesi yok
    r = parse("stüdyoda dans eden kadın")
    assert r.sfx_triggers == ["dance_steps"] and {"birds chirping", "wind", "outdoor ambience"} <= set(r.ses_yasak)
    r = parse("The woman dancing in the studio, fixed camera at chest height")
    assert r.sfx_triggers == ["dance_steps"] and "birds chirping" in r.ses_yasak
    # kapalı mekânda açıkça istenen ses yasaklanmaz
    r = parse("odada kuş kafesi, kuşlar ötüyor")
    assert r.sfx_triggers == ["birds_chirping"] and "birds chirping" not in r.ses_yasak
    # yokluk sözcükleri: hem efekt listesinden hem ailesinden düşer, yasak listesine girer
    r = parse("karda koşan tilki, rüzgârsız bir sabah")
    assert r.sfx_triggers == [] and r.ses_yasak == ["wind"]
    r = parse("yağmursuz sokakta yürüyen adam, köpek havlıyor")
    # yürüyen insan ayak sesi de üretir (#271): "yağmursuz" yalnız rain'i düşürür
    assert r.sfx_triggers == ["dog_bark", "footsteps"] and r.ses_yasak == ["rain"]
    assert parse("neşeli bir parkta çocuklar, müziksiz").ses_yasak == ["music"]
    # sessiz: hiç efekt yok
    r = parse("sessiz bir ormanda yürüyen adam, kuşlar ötüyor")
    assert r.sessiz and r.sfx_triggers == [] and r.sfx_events == []


def test_kacinilacaklar_acik_ses_istegini_ezmez():
    from pathlib import Path
    from mert_engine.prompt.parser import parse
    s = parse((Path(__file__).parent / "fixtures" / "simsek_prompt.txt").read_text(encoding="utf-8"))
    assert sorted(s.sfx_triggers) == ["thunder", "wind"] and "thunder" not in s.ses_yasak
    assert "rain" in s.ses_yasak  # "yağmur perdesi olmasın"


def test_sfx_olaylari_yasak_listesini_tasir():
    """sfx_miks (#161) olay başına 'yasak' alanını MMAudio negatifine ekler: İngilizce ses adları."""
    from mert_engine.prompt.parser import parse
    pp = parse("Karlı ormanda yürüyen adam. Ses: ayak sesleri, müziksiz.")
    assert pp.sfx_events, pp
    for o in pp.sfx_events:
        assert "music" in o["yasak"]
        assert len(o["yasak"]) <= 12 and all(len(y) <= 40 for y in o["yasak"])
    temiz = parse("Karlı ormanda yürüyen adam. Ses: ayak sesleri.")
    assert all("yasak" not in o for o in temiz.sfx_events)


def test_hareket_sesi_dans_trambolin():
    """Mert (7 Ara, 'Sadece hareket sesi ekle'): dans/trambolin videoları 0 ses akışıyla çıkıyordu
    (sfx=[], ses_bekleniyor=False). Hareket sesi gelir, kapalı mekânda doğa sesi yine yasak."""
    from mert_engine.prompt.parser import parse
    for p in ("stüdyoda dans eden kadın", "dansçı sahnede", "a woman dancing in a studio"):
        r = parse(p)
        assert r.sfx_triggers == ["dance_steps"] and r.ses_bekleniyor, p
        assert not set(r.sfx_triggers) & {"wind", "birds_chirping", "forest_ambience"}, p
    for p in ("trambolinde zıplayan çocuk", "a kid bouncing on a trampoline"):
        r = parse(p)
        assert r.sfx_triggers == ["trampoline_bounce"] and r.ses_bekleniyor, p
    # sessizlik istenirse hareket sesi de yok
    r = parse("sessiz stüdyoda dans eden kadın")
    assert r.sessiz and r.sfx_triggers == [] and not r.ses_bekleniyor
    # 'dans' İngilizce metinde aranmaz, 'distance' gibi kelimeler eşleşmez
    assert "dance_steps" not in parse("a lighthouse in the distance at dusk").sfx_triggers
    # müzik türü 'dance' hareket sesi açmaz
    assert parse("upbeat dance music in a cafe").sfx_triggers == ["music_upbeat"]
    assert "dance_steps" not in parse("kafede dans müziği çalıyor").sfx_triggers


def test_turkce_olumsuz_fiil_ses_istemez():
    """H2 (#192 denetimi): '-mıyor/-maz/-madı' olumsuz fiil _OLUMSUZ'a takılmıyor, ses ekleniyordu."""
    from mert_engine.prompt.parser import parse
    for p in ("Kadın dans etmiyor.", "Kimse dans etmiyor, oda boş.",
              "Kız trambolinde zıplamıyor, kenarda oturuyor.", "Köpek havlamıyor, sadece yatıyor.",
              "Yağmur yağmıyor."):
        assert parse(p).sfx_triggers == [], p
    # olumsuzluk yalnız kendi yan cümlesini kapsar
    assert parse("Köpek havlamıyor, kedi miyavlıyor.").sfx_triggers == ["cat_meow"]
    # durmanın olumsuzu sesi sürdürür
    assert parse("yağmur durmadan yağıyor").sfx_triggers == ["rain"]
    assert "rain" in parse("bir kadın sahnede dans ediyor, yağmur dinmedi").sfx_triggers
    assert parse("köpek susmuyor").sfx_triggers == ["dog_bark"]
    # 'beyaz', 'yazın' olumsuz fiil sanılmaz
    assert parse("beyaz kumsalda dalgalar").sfx_triggers == ["ocean_waves"]
    # H2 ikinci tur: -maz/-mez ad/sıfat (Yılmaz, bitmez) olumsuz fiil değildir
    assert parse("Yılmaz sahnede dans ediyor.").sfx_triggers == ["dance_steps"]
    assert parse("bitmez tükenmez yağmur").sfx_triggers == ["rain"]
    # olumsuzluk başka yükleme aitse sıfat-fiildeki ses korunur
    assert parse("Dans eden kadın hiç gülmüyor.").sfx_triggers == ["dance_steps"]
    assert parse("Trambolinde zıplayan çocuk gülmüyor").sfx_triggers == ["trampoline_bounce"]
    # sönmek/kesilmek/bitmek olumsuzu sesi sürdürür
    assert parse("Ateş sönmüyor, çıtırdıyor.").sfx_triggers == ["fire_crackling"]
    assert parse("alkış kesilmiyor").sfx_triggers == ["applause"]
    assert parse("yağmur bitmiyor").sfx_triggers == ["rain"]
    assert parse("Kuşlar ötüyor, rüzgâr esmiyor").sfx_triggers == ["birds_chirping"]
    # H2 üçüncü tur: olumsuz sıfat-fiil (-meyen/-mayan, -mediği/-madığı)
    for p in ("Dans etmeyen kadın oturuyor.", "trambolinde zıplamayan çocuk",
              "havlamayan köpek bahçede", "kadının dans etmediği bir oda"):
        assert parse(p).sfx_triggers == [], p
    assert parse("Dans etmeyen kadının yanında köpek havlıyor").sfx_triggers == ["dog_bark"]
    assert parse("konuşmadan dans eden kadın").sfx_triggers == ["dance_steps"]


def test_bale_breakdance_hareket_sesi():
    from mert_engine.prompt.parser import parse
    for p in ("Balerin piruet yapıyor", "A ballerina performs a pirouette", "Breakdance yapan genç",
              "ballet class in a studio"):
        assert parse(p).sfx_triggers == ["dance_steps"], p


def test_aglama_fiil_cekimi():
    """H2: 'Bebek ağlıyor.' sessiz kalıyordu; yalnız 'ağlama' adı eşleşiyordu."""
    from mert_engine.prompt.parser import parse
    for p in ("Bebek ağlıyor.", "ağlayan çocuk", "kadın hıçkırarak ağladı", "ağlama sesi"):
        assert parse(p).sfx_triggers == ["crying"], p
    assert parse("Bebek ağlamıyor, uyuyor.").sfx_triggers == []


def test_aglamakli_benzetme_adimlarla():
    """H2: 'ağlamaklı' sıfat, 'ağlıyor gibi' benzetme ses istemez; 'adımlarla' adım sesidir."""
    from mert_engine.prompt.parser import parse
    assert "crying" not in parse("Ağlamaklı bir müzik çalıyor.").sfx_triggers
    assert parse("Gökyüzü ağlıyor gibi yağmur yağıyor.").sfx_triggers == ["rain"]
    assert parse("Ağır adımlarla yürüyor.").sfx_triggers == ["footsteps"]
    assert parse("Adım sesleri").sfx_triggers == ["footsteps"]
    assert parse("Bebek ağlıyor.").sfx_triggers == ["crying"]
    # ad benzetmesi: "kurt gibi" ses kaynağı değil, yüklemdeki ses kalır
    assert parse("Köpek kurt gibi uluyor.").sfx_triggers == ["dog_bark"]
    assert parse("Bebek gibi ağlıyor").sfx_triggers == ["crying"]
    assert parse("a dog barks like a wolf").sfx_triggers == ["dog_bark"]
    assert parse("köpek gibi havlayan adam").sfx_triggers == ["dog_bark"]


def test_ses_katalogu_tarama_eksikleri():
    """GM tam tarama (7 Ara): yaygın Türkçe/İngilizce ses cümleleri boş dönüyor ya da fazla ses ekliyordu."""
    from mert_engine.prompt.parser import parse
    beklenen = {
        "Gök gürlüyor.": ["thunder"], "Dere şırıl şırıl akıyor.": ["river_stream"],
        "Şömine yanıyor.": ["fire_crackling"], "Saat tik tak ediyor.": ["clock_tick"],
        "Bomba patlıyor.": ["explosion"], "Kapı zili çalıyor.": ["doorbell"],
        "Araba kornası çalıyor.": ["car_horn"], "Çocuklar oynuyor.": ["children_playing"],
        "Kadın gülüyor.": ["laughter"], "a woman laughing": ["laughter"],
        "glass shattering": ["glass_break"], "a clock ticking": ["clock_tick"],
        "Ambulans sireni.": ["ambulance_siren"],
        # yanlış pozitif olmamalı
        "Kadın gülümsüyor.": [], "gülen yüzlü kadın portresi": [], "derece derece ısınıyor": [],
        "Kadın gülmüyor.": [],
    }
    for p, b in beklenen.items():
        assert parse(p).sfx_triggers == b, (p, parse(p).sfx_triggers)
    assert "car_horn" in parse("a car honking").sfx_triggers


# --- Faz F: yürüyen insan -> ayak sesi (#271) -------------------------------------------------
def test_parser_yuruyus_ayak_sesi_uretir():
    """Kök neden: 'yürü-' gövdesi tetikleyici haritasında yoktu, MMAudio prompt'una 'footsteps'
    hiç girmiyordu (sunset testinde ayak sesi yok, korelasyon r=0.037)."""
    from mert_engine.prompt.parser import parse
    for p in ("parkta yürüyen bir adam", "kadın sokakta yürüyor", "yürüyerek eve dönen çocuk",
              "a man walking in the park", "the woman strolls along the street"):
        assert "footsteps" in parse(p).sfx_triggers, (p, parse(p).sfx_triggers)
    for p in ("sahilde koşan adam", "a man runs down the street"):
        assert "footsteps_running" in parse(p).sfx_triggers, (p, parse(p).sfx_triggers)
    # açıkça istenen ses de aynı etikete düşer
    assert "footsteps" in parse("ormanda ayak sesi").sfx_triggers


def test_parser_ayak_sesi_yalniz_insan_sahnesinde():
    """Hayvan/araç yürüyüşü ayakkabı sesi almaz; 'ayakta durmak' ya da 'ayakkabı' tetiklemez."""
    from mert_engine.prompt.parser import parse
    for p in ("karda koşan kırmızı tilki", "köpek parkta koşuyor", "tilki yürüyor",
              "ayakta duran adam", "ayakkabı reklamı", "walkway view", "sidewalk cafe"):
        s = parse(p).sfx_triggers
        assert "footsteps" not in s and "footsteps_running" not in s, (p, s)


def test_ses_etiketleri_kanonik_etiket_verir():
    """server_main görsel tarifi ses etiketine çevirir: CLAP listesi bu etiketlerden kurulur."""
    from mert_engine.prompt.parser import ses_etiketleri
    assert ses_etiketleri("parkta yürüyen bir adam") == ["footsteps"]
    assert "ocean_waves" in ses_etiketleri("sahilde kırılan dalgalar")
    assert ses_etiketleri("batan güneş, kızıl gökyüzü") == []   # görsel cümle -> etiket yok


def test_insan_kapisi_sifat_govdeleriyle_delinmez():
    """KK (#278): 'kız\\w*' sıfatları yutuyordu — kızıl/kızgın; 'yaşlı' ağacı da niteliyordu."""
    from mert_engine.prompt.parser import parse
    for p in ("kızıl tilki karda koşuyor", "yaşlı ağacın altında koşan köpek", "kızgın bir boğa koşuyor"):
        s = parse(p).sfx_triggers
        assert "footsteps" not in s and "footsteps_running" not in s, (p, s)
    # gerçek insan sözcükleri çekim ekleriyle hâlâ geçer
    for p in ("kızın parkta yürüyor", "kızlar sahilde koşuyor", "yaşlı adam yürüyor", "kadının yürüyüşü"):
        assert any(t.startswith("footsteps") for t in parse(p).sfx_triggers), (p, parse(p).sfx_triggers)
