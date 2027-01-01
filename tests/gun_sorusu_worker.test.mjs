// Yanıtı kayıtta duran günlük sorular: yapay zekâya sorulmaz, cümleyi kod kurar. Bu sözlere benzeyen iş emri, hikâye ve başka soru buraya düşmez.
import assert from "node:assert/strict";
import { test } from "node:test";
import { gunCevabi, gunSorusu } from "../video/telegram/gun_sorusu.js";
import { kurUnut } from "../video/telegram/kur.js";

const SORULAR = {
  adet: ["bugün kaç video yüklendi", "bugün kaç tane video çıktı", "dün kaç video yaptık", "bu hafta kaç video yayınlandı", "bugün video çıktı mı", "bugün hiç video çıktımı", "bu ay kaç video ürettik", "son 7 günde kaç video bitti", "bugün kaç video yaptın"],
  harcama: ["bugün ne kadar harcadım", "bu ay kaç para gitti", "bugün kaç dolar harcadık", "dün ne kadar gitti", "bu hafta videolara ne kadar harcadık", "bugün vds'ye ne kadar gitti", "bu ay masrafımız ne kadar", "bugün kaç lira harcadık", "bu ay kaç tl gitti"],
  deneme: ["bugünkü deneme ne zaman", "sıradaki deneme kaçta", "bugün deneme var mı", "bugün kaç deneme kaldı", "sonraki deneme videosu saat kaçta"],
  kanal: ["kaç abonem var", "abone arttı mı", "kaç abone olduk", "bugün kaç abone geldi", "toplam kaç izlenme var", "kanalın abone sayısı kaç"],
  izlenen: ["son video kaç izlendi", "en son video ne kadar izlendi", "son yüklenen video kaç kez izlendi", "son video kaç beğeni aldı"],
  son: ["son video yüklendi mi", "son video yayınlandımı", "son video ne oldu", "en son ne üretildi"],
  bitti: ["üretim bitti mi", "video hazır mı", "video bittimi"],
  link: ["son videonun linkini at", "son videonun linki ne", "son videonun youtube linkini yollasana"],
  onay: ["onay bekleyen var mı", "kaç video onay bekliyor", "onayımı bekleyen video var mı"],
  kusur: ["son videoda ne kusur vardı", "son videoda hata var mı", "son videodaki kusurlar neler"],
  otopilot: ["otopilot açık mı", "otopilot çalışıyo mu hala", "otopilotum ne durumda", "otopilot durdu mu"],
  baglanti: ["youtube bağlantısı koptu mu", "youtube hesabı duruyo mu", "youtube bağlı mı"],
  ulasti: ["instagram'a gitti mi", "youtube'a yüklendi mi", "tiktoka yüklendi mi", "instaya düştü mü", "video yüklendi mi"],
  yaptigi: ["bugün ne yaptın", "bugün kendinde ne düzelttin", "en son hangi hatayı düzelttin", "ne öğrendin bugün", "bu hafta neleri onardın"],
  kur: ["10 dolar kaç lira", "dolar kaç tl", "dolar kaç", "bir dolar ne kadar", "euro kaç lira oldu", "500 lira kaç dolar eder", "$20 kaç lira", "yüz dolar kaç lira", "5 bin dolar ne kadar", "bakiyem kaç lira", "kaç liram var", "bakiyem tl olarak ne kadar", "bir video kaç lira", "kuyruktakiler kaç lira tutar", "10 DOLAR KAÇ LİRA", "bakiyem kaç TL"],
  acilmadi: ["pod niye açılmadı", "deneme niye olmadı", "bugünkü video niye gecikti", "vds niye hala açılmadı"],
};
const BASKA = [
  "bugün kaç video yapabiliriz", "bugün 3 video yap", "bugün video çıksın", "bugün kaç video çıksın", "son videoyu sil", "son videoyu tekrar yükle", "deneme videosu yap", "yeni deneme ne zaman yapalım", "dün sildim videoyu",
  "son videoda kadının kolu iki tane çıkmış", "son videoda hata var", "son video niye izlenmiyor", "son videoda ne anlatıyor", "rakip kanalın kaç abonesi var", "kaç abone lazım para kazanmak için", "bugün kaç para kazandım",
  "bugün kaç balık tuttu", "bugün ne kadar yürüdü balıkçı", "ilk denemede kaç kere düştü çocuk", "bir deneme uçuşu ne zaman kalkıyor", "dün gece kaç saat uyudu", "bugün çamaşır makinesi bitti mi", "bugün siteye kaç kişi girdi", "bugün kaç fotoğraf yüklendi",
  "videonun sonunda linki göster", "onayla", "onay verdim yayınla", "bitti mi", "yemek hazır mı", "maç bitti mi", "çocuk okuldan onay bekliyor mu", "en son ne dedim", "kedi videosu tiktok'a gitti mi", "çocuk okula gitti mi", "kargo yüklendi mi", "bugün ne yaptın okulda", "ne yaptın sen", "50 dolar ver bana", "dolar biriktiren çocuk", "adam 10 dolar buldu", "10 dolara kaç video çıkar", "kaç lira lazım", "5 liralık simit alan çocuk kaç yaşında", "dolar artar mı", "10 dolar kaç dolar", "sterlin kaç lira", "hikayede kadın kaç dolar buluyor", "iphone kaç dolar", "bugün ne yapsak", "çocuk bugün ne öğrendi", "son sahneyi düzelttin mi", "sesi düzelttin mi bugün", "instagram'a at", "otopilot ne işe yarıyor", "otopilotu aç", "YouTube oturumu", "youtube'u bağla", "youtube nasıl bağlanır", "kapı niye açılmadı", "çocuk niye gelmedi", "bugün niye gelmedi okula", "kuyrukta kaç video var", "video ne zaman bitecek", "bugün hava nasıl", "",
];

test("günlük soru türüyle tanınır; iş emri, hikâye cümlesi ve başka nesnenin sorusu tanınmaz", () => {
  for (const [tur, l] of Object.entries(SORULAR)) for (const s of l) assert.equal(gunSorusu(s), tur, s);
  for (const s of BASKA) assert.equal(gunSorusu(s), "", s);
});

const SIMDI = Date.parse("2027-01-06T10:00:00Z"); // Çarşamba, İstanbul'da 13:00
const SAAT = 3600000, kayit = (baslik, durum, once, usd = 0.5) => ({ baslik, durum, ts: SIMDI - once * SAAT, usd });
const GECMIS = [kayit("Bir", "onay", 1), kayit("İki", "yayinda", 3), kayit("Üç", "hata", 4, 0), kayit("Dört", "yuklenemedi", 20), kayit("Beş", "yayinda", 24 * 4)]; // dördü dün, beşi geçen hafta (cumartesi)
const ortam = (kv = {}, env = {}) => ({ env, a: { kvGet: async (_, k, yok = null) => ({ uretim_gecmis: GECMIS, ...kv })[k] ?? yok, ytAccessToken: async () => "" } });
const sor = (metin, kv, env, ek) => gunCevabi(ortam(kv, env), gunSorusu(metin), metin, ek, SIMDI).then((l) => l.join(" "));

test("video sayısı ve harcama sorulan döneme göre kayıttan sayılır", async () => {
  assert.equal(await sor("bugün kaç video çıktı"), "Bugün 2 video bitti: 1 tanesi yayında, 1 tanesi onayını bekliyor. 1 video üretilemedi.");
  assert.equal(await sor("dün kaç video yaptık"), `Dün 1 video bitti: "Dört", YouTube'a yüklenemedi.`);
  assert.match(await sor("bu hafta kaç video bitti"), /^Bu hafta 3 video bitti/);
  assert.match(await sor("son 7 günde kaç video bitti"), /^Son 7 günde 4 video bitti/);
  assert.equal(await sor("geçen hafta kaç video yaptık"), 'Geçen hafta 1 video bitti: "Beş", yayında. Üretim kaydımın başı 02.01 13:00, öncesini sayamam.'); // Çarşambadan bakınca geçen hafta pazartesi 28 Aralık ile pazar 3 Ocak arasıdır
  assert.equal(await sor("geçen ay kaç video bitti"), "Geçen ay biten video yok. Üretim kaydımın başı 02.01 13:00, öncesini sayamam.");
  assert.doesNotMatch(await sor("geçen ay ne kadar harcadık", { pod_harcama: { gunler: { "2026-12-30": 5 } } }), /5\.00/); // podun gün kaydı 32 gün tutulur, ayın yarısı bütün ay sanılmaz
  assert.equal(await sor("önceki gün kaç video bitti"), "Önceki gün biten video yok.");
  assert.equal(await sor("bugün video çıktı mı", { uretim_gecmis: [] }, {}, { uretilen: { ad: "Altı", yuzde: 40 } }), 'Bugün biten video yok. Şu an "Altı" üretiliyor, %40 bitti.');
  assert.equal(await sor("bugün ne kadar harcadım", {}, {}, { kira: 2.8 }), "Bugün 2 videonun çizimine $1.00 gitti. Disk kirası ayrıca günde $2.80.");
  assert.match(await sor("bugün ne kadar harcadım", { pod_harcama: { bas: 1, gunler: { "2027-01-05": 9, "2027-01-06": 1.6 } } }), /yaklaşık \$1\.60 gitti: 2 videonun çizimi \$1\.00, açılış ve bekleme \$0\.60/);
  assert.equal(await sor("dün ne kadar harcadık", { uretim_gecmis: [] }), "Dün videoya para harcanmadı.");
  assert.equal(await sor("son video yüklendi mi"), 'Son video "Bir": onayını bekliyor (06.01 12:00).');
  assert.equal(await sor("üretim bitti mi", {}, {}, { uretilen: { ad: "Altı", yuzde: 40 } }), 'Hayır, "Altı" üretiliyor, %40 bitti.');
  assert.match(await sor("video hazır mı"), /^Şu an üretilen video yok\. Son video "Bir"/);
  assert.equal(await sor("son videonun linkini at", { uretim_gecmis: [{ ...GECMIS[0], videoId: "abc", tur: "short" }] }), '"Bir": https://www.youtube.com/shorts/abc Daha herkese açık değil, yalnız kendi hesabınla açılır.');
  assert.match(await sor("son videonun linki ne"), /görünmüyor/);
});

test("sıradaki deneme saatten bulunur; denemeler kapalıysa öyle söylenir", async () => {
  const env = { DENEME_SAATLERI: "09:00,15:00,21:00" }, otopilot_deneme = { bas: 1, gun: "2027-01-06", acilis: 1 };
  assert.match(await sor("sıradaki deneme kaçta", { otopilot_deneme }, env), /^Sıradaki deneme bugün saat 15:00\. .*09:00, 15:00, 21:00.* 1 kez açıldı/);
  const gece = await gunCevabi(ortam({ otopilot_deneme }, env), "deneme", "sıradaki deneme kaçta", {}, SIMDI + 9 * SAAT);
  assert.match(gece[0], /bitti, sıradaki yarın saat 09:00/);
  assert.equal(await sor("bugün deneme var mı", { otopilot_deneme: { bas: 1, kapali: 2 } }, env), "Deneme videoları durdurulmuş.");
});

test("kusur sorusu son incelemeden yanıtlanır, YouTube susarsa sayı uydurulmaz", async () => {
  const inceleme = { videolar: [{ b: "Bir", n: 3, k: { esya: [2] }, o: {} }] };
  assert.match(await sor("son videoda ne kusur vardı", { inceleme }), /^Son incelediğim video "Bir", notu 100 üzerinden \d+\. Gördüklerim: 2\. sahnede ana eşya değişiyor/);
  assert.match(await sor("son videoda hata var mı", { inceleme: { videolar: [{ b: "Bir", n: 3, k: {}, o: {} }] } }), /kusur görmedim/);
  assert.match(await sor("son videoda hata var mı"), /incelediğim video yok/);
  assert.match(await sor("kaç abonem var"), /sayıyı okuyamadım/);
});

test("abone değişimi sorulan dönemin ölçümünden hesaplanır, ölçüm yoksa söylenir", async () => {
  const ag = globalThis.fetch;
  globalThis.fetch = async (url) => Response.json(/channels/.test(url) ? { items: [{ id: "k", snippet: { title: "K" }, statistics: { subscriberCount: "120", viewCount: "9000", videoCount: "9" }, contentDetails: { relatedPlaylists: { uploads: "UU" } } }] }
    : /playlistItems/.test(url) ? { items: [{ contentDetails: { videoId: "a" } }, { contentDetails: { videoId: "b" } }] } : { items: ["private", "public"].map((p, i) => ({ id: "ab"[i], status: { privacyStatus: p }, snippet: { title: `V${i}` }, statistics: { viewCount: "1500", likeCount: "30" } })) });
  try {
    const kanal_gunluk = [{ gun: "2026-12-31", abone: 100, izlenme: 5000 }, { gun: "2027-01-05", abone: 110, izlenme: 8000 }, { gun: "2027-01-06", abone: 117, izlenme: 8800 }];
    const sorulan = (metin) => gunCevabi({ ...ortam({ kanal_gunluk }), a: { ...ortam({ kanal_gunluk }).a, ytAccessToken: async () => "t" } }, gunSorusu(metin), metin, {}, SIMDI).then((l) => l.join(" "));
    assert.equal(await sorulan("kaç abonem var"), "Kanalın 120 abonesi ve toplam 9.000 izlenmesi var. Bugün +3 abone ve +200 izlenme geldi. Son 7 günde +20 abone ve +4.000 izlenme geldi.");
    assert.match(await sorulan("dün kaç abone geldi"), /var\. Dün \+7 abone ve \+800 izlenme geldi\.$/);
    assert.match(await sorulan("bu ay kaç abone geldi"), /kayıtta yok/);
    assert.equal(await sorulan("son video kaç izlendi"), 'Yayındaki son video "V1": 1.500 izlenme, 30 beğeni, 0 yorum.');
  } finally {
    globalThis.fetch = ag;
  }
});

test("otopilotun hâli ve podun neden açılmadığı kayıttan söylenir; nedeni yazmıyorsa uydurulmaz", async () => {
  const ts = SIMDI - SAAT, env = { DENEME_SAATLERI: "09:00,15:00" };
  assert.match(await sor("otopilot açık mı"), /^Hayır, otopilot kapalı\./);
  assert.match(await sor("otopilot kapalı mı"), /^Evet, otopilot kapalı\./); // söz sorulduğu yöne göre başlar
  assert.match(await sor("otopilot kapalı mı", { otopilot: { acik: true, mod: "saat", saatler: ["10:00"] } }), /^Hayır, otopilot açık/);
  assert.match(await sor("otopilot açık mı", { otopilot: { acik: true, mod: "saat", saatler: ["10:00"] } }), /^Evet, otopilot açık, saatleri 10:00\./);
  assert.match(await sor("otopilot açık mı", { otopilot_deneme: { bas: 1 } }, env), /^Senin otopilotun kapalı\. Ekibin günlük denemeleri açık, saatleri 09:00, 15:00\./);
  assert.equal(await sor("pod niye açılmadı", { pod_son: { ts, ok: false, neden: "boş H100 yok" }, pod_bekliyor: { ts } }), "Son pod isteği 06.01 12:00, açılamadı: boş H100 yok. 15 dakikada bir yeniden deniyorum, kart boşalınca kendim başlatırım.");
  assert.equal(await sor("deneme niye olmadı", { pod_son: { ts: ts - 20 * SAAT, ok: true, neden: "açıldı" }, yazim_son: { ts, sonuc: "yazılamadı" } }), "Bugünkü son senaryo (06.01 12:00) yazılamadı. Son pod isteği 05.01 16:00, pod açıldı.");
  assert.equal(await sor("pod niye açılmadı"), "Kayıtta pod açma isteği yok.");
});

test("videonun TikTok ve Instagram'a gidip gitmediği paylaşım kaydından söylenir", async () => {
  const hesap = { baglantilar: [], hesaplar: [{ id: "h1", platform: "tiktok", kanal: "k1", acik: true }, { id: "h2", platform: "instagram", kanal: "k2", acik: false }] }, ts = SIMDI - SAAT;
  const env = { CHAT_MEMORY: { get: async (k) => (k === "paylas:v2:meta" ? { baslik: "İki", ts } : null) } };
  const isler = [{ v: "v1", h: "h1", durum: "hata", hata: "video çok uzun", ts: ts - SAAT }, { v: "v2", h: "h1", durum: "yayinda", ts: ts - SAAT, bitti: ts, link: "https://ornek.com/v" }];
  assert.equal(await sor("tiktok'a gitti mi", { sosyal_hesap: hesap, sosyal_is: isler }, env), 'TikTok için son video "İki": yayında (06.01 12:00). https://ornek.com/v');
  assert.equal(await sor("tiktok'a gitti mi", { sosyal_hesap: hesap, sosyal_is: isler.slice(0, 1) }, env), "TikTok için son video: yüklenemedi, nedeni: video çok uzun.");
  assert.match(await sor("instagram'a gitti mi", { sosyal_hesap: hesap, sosyal_is: isler }, env), /^Instagram hesabına daha video gönderilmedi\. Instagram hesabında yükleme kapalı/);
  assert.match(await sor("instagram'a gitti mi", {}, env), /^Bağlı Instagram hesabı yok/);
  assert.match(await sor("youtube'a yüklendi mi", {}, env), /^Son video "Bir": onayını bekliyor/);
});

test("bugün ne düzelttiği ve ne öğrendiği hata defterinden ve alıştırma kaydından söylenir", async () => {
  const defter = [{ imza: "a", yer: "Takvim ekranı", durum: "onarildi", degisti: SIMDI - 30 * SAAT }, { imza: "b", yer: "Kuyruk ekranı", durum: "onarildi", degisti: SIMDI - SAAT }, { imza: "c", yer: "Yedek ekranı", durum: "birakildi", degisti: SIMDI - SAAT }];
  const env = { CHAT_MEMORY: { get: async (k) => (k === "hata_defteri" ? defter : null) } };
  const kv = { asistan_alistirma: { gunler: [{ gun: "2027-01-06", ogrendi: 7 }, { gun: "2027-01-05", ogrendi: 2 }] }, asistan_ders: { dersler: [{ ts: SIMDI - SAAT }, { ts: SIMDI - SAAT, kendi: true }] } };
  assert.equal(await sor("bugün kendinde ne düzelttin", kv, env), 'Bugün kodumda 1 işi bitirdim: "Kuyruk ekranı". Bugün seninle konuşurken 1 söz, kendi alıştırmamda 7 yeni soruluş öğrendim.'); // yapamadığı iş bitmiş sayılmaz
  assert.equal(await sor("en son hangi hatayı düzelttin", kv, env), 'En son 06.01 12:00 "Kuyruk ekranı" işini bitirdim.');
  assert.equal(await sor("ne öğrendin dün", kv, env), "Dün kendi alıştırmamda 2 yeni soruluş öğrendim.");
  assert.match(await sor("bugün ne yaptın", kv, env), /^Bugün 2 video bitti.*Bugün kodumda 1 işi bitirdim/);
  assert.equal(await sor("bugün ne onardın", {}, { CHAT_MEMORY: { get: async () => null } }), "Bugün kodumda bitirdiğim onarım yok.");
});

test("lira sorusu günün kuruyla yanıtlanır; kur okunamazsa sayı uydurulmaz", async () => {
  const ag = globalThis.fetch, HESAP = { bakiye: 10, acik: [], usd: 0.5, kuyruk: { adet: 2, usd: 1 } };
  let istek = 0, yanit = () => Response.json({ date: "2027-01-05", rates: { TRY: 50, EUR: 0.8 } });
  globalThis.fetch = async (url) => (assert.match(String(url), /^https:\/\/api\.frankfurter\.dev\//), istek++, yanit());
  try {
    kurUnut();
    for (const [soru, cevap] of [
      ["10 dolar kaç lira", /^10 dolar yaklaşık 500 lira eder\. 1 dolar = 50 lira, Avrupa Merkez Bankası'nın 05\.01 kuru\.$/], ["dolar kaç", /^1 dolar 50 lira \(/], ["4,4 dolar kaç lira", /^4,40 dolar yaklaşık 220 lira/], ["1.500 lira kaç dolar", /^1\.500 lira yaklaşık 30 dolar eder/],
      ["5 bin dolar ne kadar", /^5\.000 dolar yaklaşık 250\.000 lira/], ["bin lira kaç dolar", /^1\.000 lira yaklaşık 20 dolar/], ["100 euro kaç dolar", /^100 euro yaklaşık 125 dolar eder\. 1 euro = 1,25 dolar/], ["euro kaç lira", /^1 euro 62,50 lira/],
      ["bakiyem kaç lira", /^RunPod bakiyen \$10\.00 \(yaklaşık 500 lira\)\./], ["bir video kaç lira", /\$0\.50 \(yaklaşık 25 lira\)/], ["kuyruktakiler kaç lira tutar", /2 video toplam \$1\.00 \(yaklaşık 50 lira\)/],
      ["bugün kaç lira harcadık", /^Bugün 2 videonun çizimine \$1\.00 \(yaklaşık 50 lira\) gitti\. Kur 05\.01 günü 1 dolar = 50 lira\.$/], ["dün kaç lira harcadık", /^Dün 1 videonun çizimine/],
    ]) assert.match(await sor(soru, {}, {}, HESAP), cevap, soru);
    assert.equal(istek, 1); // kur altı saat saklanır
    assert.doesNotMatch(await sor("bugün ne kadar harcadık"), /lira/);
    assert.equal(await sor("bakiyem kaç lira", {}, {}, { bakiye: 0 }), "RunPod bakiyeni şu an okuyamadım."); // okunamayan bakiye sıfır sanılmaz
    for (const bozuk of [() => { throw new Error("ağ"); }, () => Response.json({ rates: { TRY: "<b>" } }), () => new Response("bakım", { status: 503 })]) {
      kurUnut(), (yanit = bozuk);
      assert.match(await sor("10 dolar kaç lira"), /^Güncel kuru şu an okuyamadım/);
      assert.match(await sor("bugün kaç lira harcadık"), /\$1\.00 gitti\. Güncel kuru şu an okuyamadım/);
    }
    // Ağ susarsa kayıttaki son kur kullanılır, günü yazılır.
    const CHAT_MEMORY = { get: async () => ({ ts: SIMDI - 30 * SAAT, gun: "2027-01-04", TRY: 49, EUR: 0.8 }), put: async () => {} };
    assert.match(await sor("10 dolar kaç lira", {}, { CHAT_MEMORY }), /490 lira eder\. .*04\.01 kuru/);
  } finally {
    globalThis.fetch = ag;
    kurUnut();
  }
});
