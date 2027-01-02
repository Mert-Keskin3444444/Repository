// Mert'in ayar ve emir sözleri yapay zekâya sorulmadan doğru işe çevrilmeli; sahne cümlesi ve tek videonun isteği çevrilmemeli.
import assert from "node:assert/strict";
import { test } from "node:test";
import { ayarSozu, gunluVideo } from "../video/telegram/ayar_sozu.js";
import { ONAY_BEKLER } from "../video/telegram/is_sozu.js";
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

test("yeni videonun yanında söylenen gün ve saat yayın anıdır, hikâyedeki saat değildir", () => {
  const SIMDI = Date.parse("2027-01-02T18:30:00+03:00"), an = (x) => ((g) => (g ? new Date(g.an + 108e5).toISOString().slice(5, 16).replace("T", " ") : ""))(gunluVideo(x, SIMDI));
  for (const [x, ne] of [["yarına bi video hazırla", "01-03 19:00"], ["bi video hazırla yarına", "01-03 19:00"], ["pazartesiye bi şey hazırla", "01-04 19:00"], ["bu akşam 9a video yap", "01-02 21:00"], ["yarın akşam 8e korku videosu yap", "01-03 20:00"],
    ["yarın 20:00 de bir video yayınla", "01-03 20:00"], ["yarın 18 de kedi videosu çıksın", "01-03 18:00"], ["cuma 18:30 a köpek videosu hazırla", "01-08 18:30"]]) assert.equal(an(x), ne, x);
  for (const x of ["yarın video yap", "bugün bi video yap", "her akşam video yap", "yarına kadar ormanda kaybolan çocuk videosu yap", "yarına video yapma", "gece yarısı ormanda 3 kedi videosu yap", "saat 9da evden kaçan kedi videosu yap",
    "sabah 7 de uyanan adam videosu yap", "30 saniyelik video yap", "yarına video hazırladın mı", "yarına videoyu hazırla"]) assert.equal(an(x), "", x);
  assert.equal(gunluVideo("yarın akşam 8e korku videosu yap", SIMDI).soz, "korku videosu yap");
  for (const x of ["yarına bi video hazırla", "yarına bi şey hazırla", "20:00 ye video yap"]) assert.deepEqual(ayarSozu({ kuyruk: [], gecmis: [], ayar: {} }, x, [], [], SIMDI), { isler: [{ is: "video_ekle" }] }, x);
});

test("haftalık adet ve hariç gün otopilotun günlerine bölünür", () => {
  for (const [x, deger] of [["iki günde bir video yap", "pazartesi, çarşamba, cuma günde 1 video"], ["gün aşırı video at", "pazartesi, çarşamba, cuma günde 1 video"], ["üç günde bir yayınla", "pazartesi, perşembe günde 1 video"], ["haftada 5 video yap", "hafta içi günde 1 video"], ["haftada 3 video olsun", "pazartesi, çarşamba, cuma günde 1 video"], ["haftada iki tane video yap", "hafta sonu günde 1 video"], ["haftada 14 video at", "her gün günde 2 video"],
    ["pazar hariç her gün 2 video yap", "pazartesi, salı, çarşamba, perşembe, cuma, cumartesi günde 2 video"], ["hafta sonu hariç her gün üret", "pazartesi, salı, çarşamba, perşembe, cuma"],
    ["haftada bir gün dinlen", "pazartesi, salı, çarşamba, perşembe, cuma, cumartesi"], ["haftada 2 gün video yapma", "hafta içi"], ["haftada üç gün çalış", "pazartesi, çarşamba, cuma"]]) assert.equal(soyle(x), `otopilot ${deger}`, x);
  // Günlere bölünemeyen adet, soru, video konusu ve yarım söz
  for (const x of ["iki günde bir ekmek alan adamın videosunu yap", "haftada 11 video yap", "haftada kaç video yapıyon", "haftada 5 kere spor yapan adamın videosunu yap", "pazar hariç", "haftada 5 video", "haftada 5 video yapan adamı anlat", "haftada yedi gün dinlen", "haftada bir gün dinlenen adam", "haftada kaç gün dinleniyosun"]) assert.equal(soyle(x), "", x);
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
    "altyazı açık mı", "otopilot açık mı", "otopilotu kapattın mı", "müziği değiştir", "gece ormanda yürüyen adam sessiz olsun", "otopilotu 3 e al", "birinci videonun altyazısını kapat", "son videoyu yayınlama", "iki kişi konuşsun", "onaysız iş yapan müdür", "üretimi durdur", "otopilotu kapatınca ne olur", "adamın parası bitince söylesin", "para bulan kedi yaz", "çocuk ışığı kapatır", "podu aç", "pod açılsın", "tiktok videosu yap", "tiktoka yüklendi mi", "4k ne demek"])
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
      if (!v || ["yayinla", "gizle", "kuyruk_sil", "kuyruk_tasi", "zamanla"].includes(v.is)) continue; // hangi video olduğu ve saati kayıttan bulunanlar
      assert.deepEqual([v.is, v.id || "", String(v.deger ?? "")], [k[0].is, k[0].id || "", String(k[0].deger ?? "")], x);
      n++;
    }
  }
  assert.ok(n > 240, String(n));
  assert.equal(soyle("müziği kapat", [], {}, [{ soz: "müziği kapat", dogru: "x" }]), "");
  assert.equal(soyle("müziği kapat", [], {}, [{ soz: "müziği kapat", kendi: true }]), "ayar muzik yok");
});

test("tek başına 'önce bana sor' kendiliğinden yayını durdurmaz: ekranı açar, az önce bir şey konuşulduysa ona aittir", () => {
  const soru = [{ role: "model", parts: [{ text: "Yatay mı olsun, dikey mi?" }], ts: SIMDI - 60000 }];
  for (const s of ["önce bana sor", "onay iste", "onayımı al", "önce bana göster"]) { assert.equal(soyle(s), "/yayin_mod", s); assert.equal(soyle(s, soru), "", s); }
});

test("dizinin yeni bölümü ve ayarları sıfırlama", () => {
  const dizi = { diziler: [{ id: "z1", ad: "Ada", bolumler: [] }] };
  for (const s of ["ikinci bölümü yap", "yeni bölüm çek", "dizinin devamını yap", "3 bölümü yapsana", "bi bölüm daha yap", "diziye devam et", "bir bölüm daha ekle"]) { assert.equal(soyle(s, [], dizi), "dizi_bolum", s); assert.equal(soyle(s), "", s); } // dizi yoksa ne istediğini yapay zekâ sorar
  const iki = { diziler: [{ id: "z1", ad: "Kaptan Ada", bolumler: [] }, { id: "z2", ad: "Demir Usta", bolumler: [] }] };
  assert.equal(ayarSozu({ ...d, ...iki }, "sonraki bölümü yap", [{ role: "model", ts: SIMDI - 60000, parts: [{ text: '📺 "Kaptan Ada" dizisinin yeni bölümü' }] }], [], SIMDI)?.isler[0].id, "z1", "az önce konuşulan dizi");
  for (const s of ["ayarları sıfırla", "bütün ayarları varsayılana döndür"]) assert.equal(soyle(s), "/video_ayar", s);
});

test("onay, yardım ve 'beğenmedim' sözleri: bekleyen video, açılacak ekran ve kusur seçimi", () => {
  const not = (text) => [{ role: "model", ts: SIMDI - 60000, parts: [{ text }] }], bekleyen = (...l) => ({ gecmis: l.map((videoId, i) => ({ id: `o${i}`, videoId, durum: "onay", baslik: `Film${i}` })) });
  for (const s of ["onayla", "tamam onayla", "onaylıyorum", "yayınla hadi", "herkese aç"]) {
    assert.equal(soyle(s), "Onay bekleyen video yok.", s);
    assert.equal(soyle(s, [], bekleyen("AAAAAAAAAAA")), "yayinla AAAAAAAAAAA", s); // yayın yine düğme bekler
    assert.equal(soyle(s, [], bekleyen("AAAAAAAAAAA", "BBBBBBBBBBB")), "/onaylar", s); // hangisi olduğu tahmin edilmez
    for (const soru of ["Kuyruğu boşaltayım mı?", `Son videoyu gizlerim. ${ONAY_BEKLER}`]) assert.equal(soyle(s, not(soru), bekleyen("AAAAAAAAAAA")), "", `${s} | ${soru}`);
  }
  assert.equal(soyle("onayla", not('"Film1" videosu hazır'), bekleyen("AAAAAAAAAAA", "BBBBBBBBBBB")), "yayinla BBBBBBBBBBB");
  const EKRAN = { "/yardim": ["yardım et", "neler yapabilirsin", "ne yapabiliyosun"], "/rehber": ["ne yapcam", "nerden başlayayım"], "/start": ["ana menü", "geri dön", "menüye dön"], "/videolar": ["kanalı göster", "kanalımı aç"] };
  for (const [e, l] of Object.entries(EKRAN)) for (const s of l) assert.equal(soyle(s), e, s);
  for (const s of ["beğenmedim", "bu olmamış", "çok kötü", "video berbat", "hiç güzel değil"]) {
    assert.deepEqual(ayarSozu(d, s, [], [], SIMDI), { yanit: "Neresi olmamış? Aşağıdan seç ya da nesi kötü yaz, düzeltirim.", ekran: "/kusur son" }, s);
    assert.equal(soyle(s, not("Senaryo hazır, başlatayım mı?")), "", s); // az önceki senaryoyu anlatıyor
    assert.equal(soyle(s, [], { gecmis: [] }), "", s);
  }
  for (const s of ["onayla dedi adam", "kadın onayladı", "yardım eden çocuk", "itfaiyeci yardım et diye bağırır", "asker geri dön dedi", "kötü adam", "çok kötü bir fırtına", "müziği beğenmedim", "hava çok kötü", "ne yapabilirim", "gemi kanalı açar", "kanalın adı ne", "yayınla butonu nerede"]) assert.equal(soyle(s), "", s);
});

test("görülen kusur 'hata var' demeden de anlaşılır: türü ve sahnesiyle deftere gider, hikâye cümlesi ve konu kusur sanılmaz", () => {
  const not = (text) => [{ role: "model", ts: SIMDI - 60000, parts: [{ text }] }], KUSUR = {
    "/kusur son el": ["kolu bozuk çıkmış", "el bozuk", "kolu üç tane çıkmış", "parmakları tuhaf", "altı parmağı var", "köpek iki başlı çıkmış", "eli ceketin içine giriyo"],
    "/kusur son yuz": ["yüzü kaymış", "yüz bozulmuş sahnede", "gözleri kayık"], "/kusur son gorunum": ["yüzü değişiyo", "kıyafeti değişmiş", "kadın başka biri oluyo"],
    "/kusur son donuk": ["adam kıpırdamıyo"], "/kusur son karanlik": ["görüntü çok karanlık"], "/kusur son soz_uyusmuyor": ["sahneler uymuyo"],
    "/kusur son ses": ["sesi kötü", "ses kopuk kopuk", "altyazı yanlış yazmış", "anlatıcı robot gibi"], "/cizmeden v1 muzik": ["müzik sesi bastırıyo", "sahnedeki müzik çok yüksek"],
    "/kusur son el 2": ["2. sahnede kolu iki tane"], "/kusur son -": ["ışık patlamış", "adamın kafası yamuk"], // türü belli değilse düğmeyle sorulur
  };
  for (const [e, l] of Object.entries(KUSUR)) for (const s of l) {
    assert.equal(soyle(s), e, s);
    assert.equal(soyle(s, not("Neresi olmamış? Aşağıdan seç ya da nesi kötü yaz, düzeltirim.")), e, s);
    assert.equal(soyle(s, not("Yeni video senaryosu hazır.")), "", s);
    assert.equal(soyle(s, [], { gecmis: [] }), "", s);
  }
  assert.equal(soyle("kolu bozuk çıkmış", not('"Kedi" videosu yüklendi.')), "/kusur v2 el"); // az önce konuşulan video
  for (const s of ["düğme çalışmıyo", "kuyrukta süre yanlış yazıyo", "takvim açılmıyo", "saat yanlış yazıyo", "panel bozuk"]) assert.equal(soyle(s), `/kusur ekran ${s}`);
  for (const s of ["adamın kolu yok", "bir gözü yok", "kedinin kuyruğu yok", "iki kolu olan robot", "yüzü değişen adam", "kötü adam", "bozuk saat", "bozuk ekran", "çok karanlık", "kolu bozuk mu", "neden eli bozuk", "elleri bozuk olan oyuncak bebek", "elma bozuk", "iki basamak var", "gece karanlık", "çocuk kaymış", "sesi kötü olan şarkıcı", "sahne değişiyor", "yazı bozuk çıkıyo", "takvimde video yok", "kadın saati bozuk bulur", "kolunu düzelt", "sesi değiştir"]) assert.equal(soyle(s), "", s);
  const basla = Date.now();
  for (const s of ["at el kol bas ".repeat(6) + "zz", "bu son video ".repeat(6) + "zz", "çok ".repeat(20) + "zz"]) assert.equal(soyle(s), "", s);
  assert.ok(Date.now() - basla < 200, "uzun söz aramayı kilitlemez");
});

test("videonun başlığı, açıklaması, senaryosu, gizlenmesi ve paylaşımı sözden bulunur; neyi gösterdiği belli olmayan söz buraya düşmez", () => {
  const V = { kuyruk: [], u: null, gecmis: [{ id: "g1", videoId: "AAAAAAAAAAA", durum: "yayinda", baslik: "Ada", ts: SIMDI - 1e6 }, { id: "g2", videoId: "BBBBBBBBBBB", durum: "yayinda", baslik: "Köprü", ts: SIMDI - 9e6 }] };
  const not = (text) => [{ role: "model", parts: [{ text }], ts: SIMDI - 1000, yanit: SIMDI - 1000 }], koprude = not('Son videon "Köprü" yayında.'), ne = (s, g = []) => ((r) => (r ? r.ekran || (r.sil ? `sil ${r.sil.id}` : r.isler.map((y) => `${y.is} ${y.id}`).join()) : null))(ayarSozu(V, s, g, [], SIMDI));
  for (const [s, k] of [["başlığı değiştir", "/basliklar yaz AAAAAAAAAAA"], ["son videonun başlığı kötü", "/basliklar yaz AAAAAAAAAAA"], ["etiketleri göster", "/yt AAAAAAAAAAA"], ["açıklamayı düzelt", "/yt AAAAAAAAAAA"], ["videonun senaryosu ne", "/kayit g1"], ["videoyu düzenle", "/cizmeden g1"], ["videoyu gizle", "gizle AAAAAAAAAAA"],
    ["videoyu tiktok a da at", "/sosyal videolar"], ["son videoyu instagrama yükle", "/sosyal videolar"], ["son 3 videoyu göster", "/gecmis"], ["dünkü videoyu aç", "/gecmis"], ["yeni kanal ekle", "/sosyal bagla youtube"], ["kanalı değiştir", "/youtube_bagla"], ["niye bildirim gelmiyo", "/bildirimler"]]) assert.equal(ne(s), k, s);
  for (const [s, k] of [["başlığını değiştir", "/basliklar yaz BBBBBBBBBBB"], ["bunu gizle", "gizle BBBBBBBBBBB"], ["onu sil", "sil g2"], ["bunun senaryosu ne", "/kayit g2"]]) assert.equal(ne(s, koprude), k, s);
  for (const s of ["bunu gizle", "onu sil", "videoyu sil", "senaryosu ne", "başlığı Karlı Yol yap", "çocuk kapıyı gizle", "adam videoyu sildi", "gizlenen kedi", "haberi düzelt"]) assert.equal(ne(s), null, s);
  for (const g of ['Kuyruğa eklendi: "Köprü"', '"Köprü" için senaryo hazır, ne değişsin?']) for (const s of ["başlığını değiştir", "bunu sil", "videoyu gizle"]) assert.equal(ne(s, not(g)), null, `${g} ${s}`);
});

test("ayar şikâyeti o ayarın ekranını açar, yayın vakti bekleyen videonun düğmesini getirir", () => {
  for (const [s, k] of [["videolar çok kısa", "/video_ayar sure"], ["videolar çok uzun oluyo", "/video_ayar sure"], ["kalite düşük", "/video_ayar res"], ["kaliteyi yükselt", "/video_ayar res"], ["altyazı küçük", "/altyazi"], ["altyazılar okunmuyo", "/altyazi"], ["müzik değişsin", "/video_ayar muzik"], ["başka müzik olsun", "/video_ayar muzik"]]) assert.equal(soyle(s), k, s);
  for (const s of ["kısa video yap", "uzun bir yol videosu", "müzik kutusu değişsin", "kalite kontrol robotu", "altyazı okuyan kedi", "videoda yol çok uzun"]) assert.ok(!/^\/(?:video_ayar|altyazi)/.test(soyle(s)), s);
  const konusuldu = [{ role: "model", ts: SIMDI - 1000, yanit: SIMDI - 1000, parts: [{ text: 'Son videon "Kedi" hazır.' }] }];
  for (const s of ["altyazı küçük", "kalite düşük", "müzik değişsin"]) assert.ok(!/^\/(?:video_ayar|altyazi)/.test(soyle(s, konusuldu)), `${s}: az önce konuşulan videoyu anlatıyor olabilir`);
  // SIMDI çarşamba 13:00. Saat söylenmezse 19:00; düğmesi asistan.js zamanla'da
  const V = { gecmis: [{ id: "v1", videoId: "AAAAAAAAAAA", durum: "yayinda", baslik: "Ada" }, { id: "v2", videoId: "BBBBBBBBBBB", durum: "onay", baslik: "Kedi" }] };
  for (const [s, k] of [["akşama at", "2027-01-06 20:00"], ["saat 8 de at", "2027-01-06 20:00"], ["videoyu yarın 18:30 da yayınla", "2027-01-07 18:30"], ["yarına bırak", "2027-01-07 19:00"], ["cuma günü yayınla", "2027-01-08 19:00"], ["gece 11 de at", "2027-01-06 23:00"], ["haftaya pazartesi çıksın", "2027-01-11 19:00"], ["iki saat sonra yayınla", "2027-01-06 15:00"], ["saat 1 de çıksın", "2027-01-07 13:00"], ["07.00 da çıksın", "2027-01-07 07:00"], ["akşam 9 gibi at", "2027-01-06 21:00"], ["pazartesiye ertele", "2027-01-11 19:00"], ["3 gün sonra at", "2027-01-09 19:00"], ["sekizde at", "2027-01-06 20:00"], ["ayın 9 unda yayınla", "2027-01-09 19:00"], ["hafta sonuna koy", "2027-01-09 19:00"]]) assert.equal(soyle(s, [], V), `zamanla BBBBBBBBBBB ${k}`, s);
  for (const s of ["at", "onda çıksın", "30.12 09:00 yükle", "5 ocakta at", "hemen yayınla", "her akşam at", "akşam 8 ve 9 da at", "yarın okula bırak çocuğu", "akşama kadar bekle", "gece atlayan at", "haftaya değil bugün değil at"]) assert.ok(!/^zamanla/.test(soyle(s, [], V)), s);
  assert.equal(soyle("akşama at", [], { gecmis: [V.gecmis[0]] }), "", "bekleyen video yok");
});

test("otopilotun günleri ve kapak yazısı sözden bulunur, tek günlük istek ve konu cümlesi buraya düşmez", () => {
  const GUNLER = {
    "pazartesi, salı, çarşamba, perşembe, cuma, cumartesi": ["pazar günü üretme", "pazar günleri üretme", "otopilot pazar çalışmasın"], "pazartesi, salı, çarşamba, perşembe, cuma": ["hafta sonu video yapma", "sadece hafta içi üret", "pazar ve cumartesi üretme", "otopilot hafta içi çalışsın"],
    "cumartesi, pazar": ["hafta içi üretme"], "pazar": ["sadece pazar günleri üret"], "her gün": ["her gün üret", "otopilot her gün çalışsın"],
  };
  const HARIC = { "pazar günü üretme": "7", "pazar günleri üretme": "7", "otopilot pazar çalışmasın": "7", "hafta sonu video yapma": "67", "pazar ve cumartesi üretme": "67", "hafta içi üretme": "12345" }; // yalnız bu günler düşer, ötekiler nasılsa öyle kalır
  for (const [g, l] of Object.entries(GUNLER)) for (const s of l) {
    const [{ haric = "", ...is }] = ayarSozu(d, s, [], [], SIMDI).isler;
    assert.deepEqual(is, { is: "otopilot", deger: g, acikken: true }, s);
    assert.equal(haric, HARIC[s] || "", s);
  }
  for (const s of ["yarın video üretme", "bugün üretme artık", "pazar günü video yap", "pazar günü kediler videosu yap", "hafta sonu ne var", "adam pazar günü çalışmasın", "pazar pazarı videosu yap"]) assert.equal(soyle(s), "", s);
  for (const s of ["kapağı değiştir", "kapak yazısını değiştir", "son videonun kapağını değiştirsene"]) assert.equal(soyle(s), "/cizmeden v1 kapak", s);
  assert.equal(soyle("kapağı değiştir", [{ role: "model", ts: SIMDI - 60000, parts: [{ text: '"Kedi" videosu yüklendi.' }] }]), "/cizmeden v2 kapak");
  assert.equal(soyle("kapağı değiştir", [], { gecmis: [] }), "Kapağı değişecek biten video yok.");
  assert.equal(soyle("kapak kötü"), "/cizmeden v1 kapak");
  for (const s of ["sandığın kapağı kötü kokuyor", "kapağı açar", "kapıyı değiştir"]) assert.equal(soyle(s), "", s);
});

test("defterdeki ekran sözü açma sözüyle, ekiyle ve soru işaretiyle de tanınır; videoya bakan söz konuşulan video varken modele kalır", () => {
  const bot = (text) => [{ role: "model", ts: SIMDI - 60000, parts: [{ text }] }], EKRAN = { takvim: ["takvim", "takvime bak", "Takvimi aç bakayım", "takvim göster?"], podlar: ["podları göster", "podlara bakalım"], trend: ["ne tutuyo bu ara", "hangi konu patlar?"], onaylar: ["neyi onaylıcam"], sistem: ["bot nasıl"], ozel_gunler: ["bayram ne zaman"], yorumlar: ["kim ne demiş", "yorumları aç"] };
  for (const [deger, l] of Object.entries(EKRAN)) for (const x of l) assert.equal(soyle(x), `ekran ${deger}`, x);
  for (const x of ["karnı", "kar", "takvimi sil", "podları sil", "takvim yaprağı düşsün", "yorumla", "fikir ver", "bana bak", "youtube bağlı", "site kuran adam", "ayarları kapat"]) assert.ok(!soyle(x).startsWith("ekran ") && !soyle(x).startsWith("bagla"), x);
  assert.equal(soyle("takvim", bot('Son videon "Ada" yayında.')), "ekran takvim");
  assert.equal(soyle("kim ne demiş", bot('"Kedi" videosu hazır')), "", "o videonun yorumunu soruyor olabilir");
  assert.equal(soyle("takvim", bot("Hangi ekranı açayım?")), "", "botun sorusunun yanıtı");
  assert.deepEqual(["yeni dizi başlat", "logomu koy videolara", "instagram bağla"].map((x) => soyle(x)), ["/dizi", "/imza", "bagla instagram"]);
});

test("konusu söylenmeyen tek video, günlük adet, özellik isteği ve yavaşlık şikâyeti", () => {
  for (const x of ["bi video yap", "bana güzel bi video hazırla", "hadi video yapalım", "konusu sende yap bi tane", "video yap kafana göre"]) assert.equal(soyle(x), "video_ekle", x);
  for (const x of ["video yapma", "kedi videosu yap", "videoyu çek", "bi video yap?", "video yapan kedi", "yeni video yapalım mı", "müzikli video yap"]) assert.notEqual(soyle(x), "video_ekle", x);
  assert.equal(soyle("bi video yap", [{ role: "model", ts: SIMDI - 60000, parts: [{ text: "Yeni video yazılıyor" }] }]), "");
  for (const [x, n] of [["her gün 3 video at", 3], ["günde 1 video yeter", 1], ["günde iki video üret", 2]]) assert.equal(soyle(x), `otopilot günde ${n} video`, x);
  for (const x of ["günde kaç video atalım", "her gün 3 saat uyuyan adam", "haftada 5 video izleyen çocuk", "günde 3 video izleyen çocuk"]) assert.equal(soyle(x), "", x);
  for (const x of ["bana bi özellik ekle", "sana yeni özellik lazım", "sana bir şey öğretcem"]) assert.match(soyle(x), /^Ne yapmamı istediğini/, x);
  for (const x of ["çok yavaşsın", "niye geç cevap veriyosun", "cevap vermiyosun"]) assert.match(soyle(x), /^Hazır bildiğim sözlere/, x);
  for (const x of ["yavaş yavaş yürüsün", "adam geç cevap versin", "robota özellik ekleyen çocuk"]) assert.equal(soyle(x), "", x);
});

test("kısaltılmış ve harfi eksik emir açılmış hâliyle tanınır; Mert açılmış hâlini kendi öğrettiyse onun dediği geçerli", () => {
  for (const [yazi, dogru] of [["altyzı kapat artk", "altyazı kapat artık"], ["otplot kapat", "otopilot kapat"], ["tkvm gstr", "takvim göster"], ["kyrktaki ikinciyi sil", "kuyruktaki ikinciyi sil"]]) {
    assert.ok(ayarSozu(d, dogru, [], [], SIMDI), dogru);
    assert.deepEqual(ayarSozu(d, yazi, [], [], SIMDI), ayarSozu(d, dogru, [], [], SIMDI), yazi);
  }
  for (const soz of ["instagram'a at", "instagrama da yükle", "ttye koy"]) assert.equal(soyle(soz), "/sosyal videolar", soz);
  for (const soz of ["youtube'a at", "ytye yükle"]) assert.deepEqual(ayarSozu(d, soz, [], [], SIMDI), ayarSozu(d, "onayla", [], [], SIMDI), soz);
  assert.equal(ayarSozu(d, "tkvm gstr", [], [{ soz: "takvim göster", anlam: "maç takvimi" }], SIMDI), null);
});

test("kuyruktaki sıra sözden okunur; sayı, iki ayrı sıra, sahne ve başka liste kuyruk sanılmaz", () => {
  const ek = { kuyruk: ["a1", "a2", "a3"].map((id) => ({ id, baslik: id })) }, bot = (text) => [{ role: "model", ts: SIMDI - 60000, parts: [{ text }] }], l = [["ikinciyi sil", "kuyruk_sil a2"], ["sonuncuyu kaldır", "kuyruk_sil a3"], ["en alttakini sil", "kuyruk_sil a3"], ["en üsttekini sil", "kuyruk_sil a1"], ["kuyruktaki ilk videoyu sil", "kuyruk_sil a1"], ["3. yü sil", "kuyruk_sil a3"], ["sonuncu ilk çıksın", "kuyruk_tasi a3 bas"], ["2 yi başa al", "kuyruk_tasi a2 bas"], ["beşinciyi sil", "Kuyrukta 3 video var."]];
  for (const [x, is] of l) assert.equal(soyle(x, [], ek), is, x);
  for (const x of ["kuyruktaki 3 işi sil", "ikinciyi ya da üçüncüyü öne al", "ikinci sahneyi sil", "ilk videoyu sil", "ikinci bölümü sil", "birinci olan koşucu"]) assert.equal(soyle(x, [], ek), "", x);
  assert.equal(soyle("ikinciyi sil", bot("(ekran açıldı: /kuyruk)"), ek), "kuyruk_sil a2");
  for (const not of ["(ekran açıldı: /gecmis)", "1. Kedi\n2. Köpek"]) assert.equal(soyle("ikinciyi sil", bot(not), ek), "", not);
  assert.equal(soyle("ikinciyi sil", [], { kuyruk: [] }), "Kuyruk boş.");
});
