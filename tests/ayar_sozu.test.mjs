// Mert'in ayar ve emir sözleri yapay zekâya sorulmadan doğru işe çevrilmeli; sahne cümlesi ve tek videonun isteği çevrilmemeli.
import assert from "node:assert/strict";
import { test } from "node:test";
import { ayarSozu } from "../video/telegram/ayar_sozu.js";
import { DEFTER } from "../video/telegram/soz_defteri.js";

const SIMDI = Date.parse("2027-01-06T10:00:00Z");
const d = { kuyruk: [{ id: "a1", baslik: "Bir" }, { id: "a2", baslik: "İki" }], gecmis: [{ id: "v1", videoId: "AAAAAAAAAAA", durum: "yayinda", baslik: "Ada" }, { id: "v2", videoId: "BBBBBBBBBBB", durum: "gizli", baslik: "Kedi" }], u: null, h: { uretim: [] } };
const soyle = (x, gecmis = [], ek = {}, dersler = []) => ((r) => (r ? r.ekran || r.yanit || r.isler.map((v) => [v.is, v.id, v.deger].filter((y) => y !== undefined).join(" ")).join("+") : ""))(ayarSozu({ ...d, ...ek }, x, gecmis, dersler, SIMDI));

test("yeni videoların ayarı sözden kurulur", () => {
  const SOZLER = {
    "ayar altyazi yok": ["altyazıyı kapat", "altyazı istemiyorum artık", "videolar altyazısız olsun", "bundan sonra altyazı koyma"], "ayar altyazi oto": ["altyazıyı aç", "altyazı olsun videolarda"], "ayar altyazi neon": ["altyazı neon olsun artık"],
    "ayar muzik yok": ["müzik olmasın artık", "müziği kapat", "bundan sonra müziksiz", "videolarda müzik istemiyorum"], "ayar muzik kisik": ["müziğin sesini kıs artık", "videolarda müzik biraz kısık olsun"], "ayar muzik oto": ["müziği aç"],
    "ayar cins kadin": ["videolarda kadın sesi olsun", "anlatıcı artık kadın olsun"], "ayar cins erkek": ["sesi erkek yap bundan sonra"],
    "ayar sure 20": ["videolar 20 saniye olsun", "bundan sonra 20 saniyelik yap", "süreyi 20 yap"], "ayar kalite 1080p60": ["kaliteyi 1080 yap", "videolar 1080p olsun"], "ayar kalite 4K60": ["hepsi 4k olsun"],
    "ayar bicim video": ["videolar yatay olsun"], "ayar bicim short": ["bundan sonra dikey çek"], "ayar konusma acik": ["bundan sonra kişiler konuşsun"], "ayar konusma kapali": ["videolarda karakterler konuşmasın"],
    "/altyazi": ["altyazı rengini değiştir", "altyazıyı büyüt artık"],
  };
  for (const [is, l] of Object.entries(SOZLER)) for (const x of l) assert.equal(soyle(x), is, x);
});

test("otopilot, yayın modu, sessiz saat, kuyruk ve son video sözden bulunur", () => {
  const SOZLER = {
    "otopilot_kapat": ["otopilotu kapat", "otopilotu durdur artık", "oto pilot dursun"], "otopilot ": ["otopilotu aç", "otopilot çalışsın"], "otopilot saat 21:00": ["otopilotu akşam 9 a al", "otopilotu 21 e kur"],
    "otopilot saat 10:00": ["otopilot sabah 10 da çalışsın"], "otopilot saat 23:30": ["otopilotu gece 11 buçuk a kur"], "otopilot saat 00:00": ["otopilotu gece 12 ye al"], "otopilot saat 12:00": ["otopilotu öğlen 12 ye al"], "otopilot günde 2 video": ["otopilot günde 2 video yapsın"],
    "ayar yayin_modu auto": ["onaysız yayınla", "onay istemiyorum artık", "bana sormadan yükle", "videoları herkese açık yükle"], "ayar yayin_modu manuel": ["sormadan yayınlama", "önce bana sor sonra yayınla", "onayımı almadan videoları yükleme", "bundan sonra önce bana sor", "yayınlamadan önce bana sor", "videoları gizli yükle"],
    "ayar sessiz_saatler 23:00-08:00": ["gece mesaj atma", "gece bildirim gelmesin"], "/sessiz": ["beni rahatsız etme"], "/bildirimler": ["bildirimleri kapat"],
    "ayar bakiye_uyarisi 5": ["bakiye uyarısını 5 dolar yap", "param 5 doların altına inince haber ver", "bakiye 5 dolara düşünce uyar"], "/uyari": ["bakiye 7 doların altına düşünce haber ver"], "/kapanma": ["pod 10 dakika sonra kapansın"], "/sosyal": ["tiktoka yükleme", "instagrama yükleme artık", "tiktoku kapat"],
    "kuyruk_temizle": ["kuyruğu boşalt", "kuyruktakilerin hepsini sil"], "kuyruk_sil a1": ["sıradakini sil", "ilk sıradakini iptal et"], "yayinla BBBBBBBBBBB": ["son videoyu yayınla", "son videoyu herkese aç"], "gizle AAAAAAAAAAA": ["son videoyu gizle"], "uretimi_baslat": ["başlat", "hadi başla kanka"],
  };
  for (const [is, l] of Object.entries(SOZLER)) for (const x of l) assert.equal(soyle(x), is, x);
  const uretiyor = { u: { id: "a1" }, h: { uretim: [{ id: "p1" }] } };
  assert.equal(soyle("üretimi durdur", [], uretiyor), "pod_kapat p1");
  assert.equal(soyle("sıradakini sil", [], uretiyor), "kuyruk_sil a2"); // üretilen video kuyruktan silinmez
  assert.equal(soyle("sıradakini sil", [], { kuyruk: [] }), "Kuyrukta silinecek video yok.");
  assert.equal(soyle("son videoyu yayınla", [], { gecmis: [] }), "YouTube'a yüklenmiş bir videon yok.");
});

test("tek videonun isteği, sahne cümlesi, soru ve belirsiz söz her zamanki yoldan gider", () => {
  for (const x of ["müzik olmasın", "sesi kadın yap", "anlatıcı kadın olsun", "altyazıyı kaldır", "altyazısız olsun", "kadın çocuğa baksın", "kedi müzik açsın", "adam otopilotu kapatıp uçağı indirsin", "20 saniyelik kedi videosu yap", "videolar 7 saniye olsun", "videolar 60 saniye olsun",
    "altyazı açık mı", "otopilot açık mı", "otopilotu kapattın mı", "müziği değiştir", "gece ormanda yürüyen adam sessiz olsun", "otopilotu 3 e al", "birinci videonun altyazısını kapat", "son videoyu yayınlama", "kuyruğu göster", "iki kişi konuşsun", "onaysız iş yapan müdür", "üretimi durdur", "otopilotu kapatınca ne olur", "adamın parası bitince söylesin", "para bulan kedi yaz", "çocuk ışığı kapatır", "podu aç", "pod açılsın", "tiktok videosu yap", "instagram'a at", "instagrama da yükle", "tiktoka yüklendi mi", "4k ne demek"])
    assert.equal(soyle(x), "", x);
  assert.equal(soyle("müziği kapat?"), "");
});

test("az önce konuşulan video varken yalnız açıkça bütün videolar için söylenen söz ayara gider", () => {
  const bot = (text) => [{ role: "model", ts: SIMDI - 60000, parts: [{ text }] }];
  for (const l of [bot('"Kedi" videosu hazır'), bot("Müzik olsun mu?"), bot("Yeni video yazılıyor")]) {
    assert.equal(soyle("müziği kapat", l), "");
    assert.equal(soyle("başlat", l), "");
    assert.equal(soyle("müzik olmasın artık", l), "ayar muzik yok");
  }
  assert.equal(soyle("müziği kapat", bot("Günaydın.")), "ayar muzik yok");
});

test("söz defterindeki işler aynen defterdeki gibi yapılır, Mert'in öğrettiği anlam öne geçer", () => {
  let n = 0;
  for (const [sozler, k] of DEFTER) {
    if (!Array.isArray(k) || k.length !== 1) continue;
    for (const x of sozler.split(" | ")) {
      const r = ayarSozu({ ...d, u: { id: "u" }, h: { uretim: [{ id: "p1" }] } }, x, [], [], SIMDI), v = r?.isler?.[0];
      if (!v || ["yayinla", "gizle", "kuyruk_sil"].includes(v.is)) continue;
      assert.deepEqual([v.is, v.id || "", String(v.deger ?? "")], [k[0].is, k[0].id || "", String(k[0].deger ?? "")], x);
      n++;
    }
  }
  assert.ok(n > 80, String(n));
  assert.equal(soyle("müziği kapat", [], {}, [{ soz: "müziği kapat", dogru: "x" }]), "");
  assert.equal(soyle("müziği kapat", [], {}, [{ soz: "müziği kapat", kendi: true }]), "ayar muzik yok");
});

test("tek başına 'önce bana sor' kendiliğinden yayını durdurmaz: ekranı açar, az önce bir şey konuşulduysa ona aittir", () => {
  const soru = [{ role: "model", parts: [{ text: "Yatay mı olsun, dikey mi?" }], yanit: SIMDI - 60000 }];
  for (const s of ["önce bana sor", "onay iste", "onayımı al", "önce bana göster"]) { assert.equal(soyle(s), "/yayin_mod", s); assert.equal(soyle(s, soru), "", s); }
});
