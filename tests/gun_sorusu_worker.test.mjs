// Yanıtı kayıtta duran günlük sorular: yapay zekâya sorulmaz, cümleyi kod kurar. Bu sözlere benzeyen iş emri, hikâye ve başka soru buraya düşmez.
import assert from "node:assert/strict";
import { test } from "node:test";
import { basligiYenilenecek, ciplakSoru, ekranSorusu, gunCevabi, gunSorusu, tamSoru } from "../video/telegram/gun_sorusu.js";
import { kurUnut } from "../video/telegram/kur.js";

const SORULAR = {
  adet: ["bugün kaç video yüklendi", "bugün kaç tane video çıktı", "dün kaç video yaptık", "bu hafta kaç video yayınlandı", "bugün video çıktı mı", "bugün hiç video çıktımı", "bu ay kaç video ürettik", "son 7 günde kaç video bitti", "bugün kaç video yaptın"],
  harcama: ["bugün ne kadar harcadım", "bu ay kaç para gitti", "bugün kaç dolar harcadık", "dün ne kadar gitti", "bu hafta videolara ne kadar harcadık", "bugün vds'ye ne kadar gitti", "bu ay masrafımız ne kadar", "bugün kaç lira harcadık", "bu ay kaç tl gitti", "vds kaç para yaktı", "pod ne kadar harcadı", "bu ay giderimiz ne kadar"],
  gidecek: ["bu ay kaç dolar gider", "günde ne kadar yakıyoruz", "ayda kaç para gider böyle giderse", "haftada ne kadar harcıyoruz", "yarın kaç para gider"],
  deneme: ["bugünkü deneme ne zaman", "sıradaki deneme kaçta", "bugün deneme var mı", "bugün kaç deneme kaldı", "sonraki deneme videosu saat kaçta"],
  kanal: ["kaç abonem var", "abone arttı mı", "kaç abone olduk", "bugün kaç abone geldi", "toplam kaç izlenme var", "kanalın abone sayısı kaç"],
  izlenen: ["son video kaç izlendi", "en son video ne kadar izlendi", "son yüklenen video kaç kez izlendi", "son video kaç beğeni aldı"],
  son: ["son video yüklendi mi", "son video yayınlandımı", "son video ne oldu", "en son ne üretildi"],
  bitti: ["video bitti mi la", "üretim bitti mi", "video hazır mı", "video bittimi"],
  link: ["son videonun linkini at", "bana videoyu at", "son videoyu göster", "son videoyu izleyeyim", "son videonun linki ne", "son videonun youtube linkini yollasana"],
  onay: ["onay bekleyen var mı", "kaç video onay bekliyor", "onayımı bekleyen video var mı"],
  kusur: ["son videoda ne kusur vardı", "son videoda hata var mı", "son videodaki kusurlar neler"],
  ayarHali: ["müzik açık mı", "altyazı nasıl şu an", "altyazı var mı", "süre kaç", "videolar kaç saniye", "kalite ne", "anlatıcı nasıl", "müzik kapalı mı şimdi"],
  otopilot: ["otopilot açık mı", "otopilot çalışıyo mu hala", "otopilotum ne durumda", "otopilot durdu mu"],
  baglanti: ["youtube bağlantısı koptu mu", "youtube hesabı duruyo mu", "youtube bağlı mı", "youtube izni ne zaman bitiyo"],
  ulasti: ["instagram'a gitti mi", "youtube'a yüklendi mi", "tiktoka yüklendi mi", "instaya düştü mü", "video yüklendi mi", "instagrama da atıyo musun", "tiktoka gidiyor mu", "tiktok a yükledin mi", "instagrama attın mı"],
  yaptigi: ["bugün ne yaptın", "bugün kendinde ne düzelttin", "en son hangi hatayı düzelttin", "ne öğrendin bugün", "bu hafta neleri onardın", "bugün neler oldu", "dünkü özet"],
  kur: ["10 dolar kaç lira", "dolar kaç tl", "dolar kaç", "bir dolar ne kadar", "euro kaç lira oldu", "500 lira kaç dolar eder", "$20 kaç lira", "yüz dolar kaç lira", "5 bin dolar ne kadar", "bakiyem kaç lira", "kaç liram var", "bakiyem tl olarak ne kadar", "bir video kaç lira", "kuyruktakiler kaç lira tutar", "10 DOLAR KAÇ LİRA", "bakiyem kaç TL"],
  suan: ["kaçıncı sahnedeyiz", "şu anki video hangi sahnede", "ne aşamada", "boş musun", "şu an ne yapıyosun", "meşgul müsün", "bitmesine kaç dakika kaldı", "videonun bitmesine ne kadar var"],
  hataOldu: ["dün hata var mıydı", "bugün hata çıktı mı", "bu hafta kaç hata oldu", "bugün sorun oldu mu"],
  kacGun: ["kaç günlük param kaldı", "ne kadar param var", "para yüklemem lazım mı", "param kaç gün yeter", "bakiye ne zaman biter", "bu para kaç gün gider"],
  kanalAdi: ["kanalın adı ne", "kanal linkini at", "kanalımın linki ne"],
  yorumlar: ["yorum var mı yeni", "kim yorum yazmış", "en son yorum ne", "yeni yorum geldi mi"],
  yapilanlar: ["en son hangi konuyu yaptık", "hangi konuları yaptık", "bugün hangi videoları yaptık"],
  taslak: ["taslak var mı", "yarım kalan iş var mı", "yarıda kalan video var mı"],
  aboneHedefi: ["1000 abone ne zaman olur", "bin aboneye ne zaman ulaşırız", "1000 aboneye kaç kaldı", "500 aboneye ne kadar kaldı", "10 bin abone kaç günde olur"],
  fikirler: ["kaç fikir var defterde", "kaç fikrim var"],
  yedek: ["son yedek ne zaman", "en son ne zaman yedek aldın"],
  denemeler: ["dünkü denemeler nasıldı", "bugünkü denemeler ne oldu", "15 denemesi başladı mı", "deneme videosu çıktı mı"],
  herSey: ["herşey yolunda mı", "her şey tamam mı", "bi sıkıntı var mı", "sorun yok demi", "botta sorun var mı", "sistem çalışıyo mu"],
  kendiHali: ["takıldığın bi şey var mı", "kodunda hata var mı", "sende bi hata var mı", "kendini düzelttin mi", "son düzelttiğin şey neydi"],
  anahtarSuresi: ["anahtarların süresi doluyo mu", "anahtar ne zaman bitiyor"],
  yeniBaslik: ["dün attığın videonun başlığı kötüydü değiştirsene", "son videonun başlığını değiştir", "son videonun başlığını beğenmedim", "son videoya daha iyi başlık bul"],
  hafta: ["bu hafta nasıl gitti", "geçen hafta mı iyiydi bu hafta mı", "bu hafta geçen haftadan iyi mi", "haftayı özetle"],
  paraNeden: ["bakiye niye düştü", "para nereye gitti", "param niye bu kadar azaldı"],
  kurulu: ["otopilot ne zaman üretecek", "pod ne zaman açılacak", "bugün üretim var mı"],
  podSon: ["en son pod ne zaman açıldı"],
  onarimSayisi: ["kaç hata düzelttin", "bugün kaç hata düzelttin", "kendini geliştirdin mi bugün"],
  acilmadi: ["pod niye açılmadı", "deneme niye olmadı", "bugünkü video niye gecikti", "vds niye hala açılmadı"],
};
const BASKA = [
  "hafta sonu ne yapalım", "geçen hafta çok kötüydü ya", "kaçıncı sahnede kedi var", "bu hafta hava nasıl", "en iyi yorumu video yap",
  "adamın parası niye bitti", "pod ne zaman kapanır", "1000 abone var mı", "kaç hata var", "adam takıldığı ağdan kurtulsun", "çocuk kaç hatayı düzeltti sınavda", "bugün maç var mı",
  "videoya kaç para gitti", "pod saatte kaç para yakıyor", "vds kaç para", "günde 3 video kaç para tutar", "çocuğa günde ne kadar harçlık gider", "gemi günde ne kadar yol gider", "kapak hazır mı",
  "boş oda çok korkutucu olsun", "boş mu kuyruk", "adam şu an ne yapıyor", "maçın bitmesine kaç dakika kaldı", "video kaç dakika olsun", "bugün hata yapan çocuk", "hata var", "bugün ne oldu okulda", "yarım kalan köprüde koşan adam", "hangi konuyu yapalım", "1000 abone özel videosu yap", "son videonun başlığını Kayıp Kedi yap", "kuyruktaki ikincinin başlığını değiştir", "başlığı değiştir", "yedek al", "yedek oyuncu ne zaman girecek", "kaç fikir lazım", "param kaç gün sonra gelecek", "3 gün yetecek para bulan adam", "kanal adı öner", "kanalın adını değiştir", "kanalın adı ne olsun", "yorum yaz", "yorumlara ne yazalım", "videonun yorumu kötü",
  "bugün 3 video yap", "bugün video çıksın", "bugün kaç video çıksın", "son videoyu sil", "son videoyu tekrar yükle", "deneme videosu yap", "yeni deneme ne zaman yapalım", "dün sildim videoyu",
  "son videoda kadının kolu iki tane çıkmış", "son videoda hata var", "son video niye izlenmiyor", "son videoda ne anlatıyor", "rakip kanalın kaç abonesi var", "kaç abone lazım para kazanmak için", "bugün kaç para kazandım",
  "bugün kaç balık tuttu", "bugün ne kadar yürüdü balıkçı", "ilk denemede kaç kere düştü çocuk", "bir deneme uçuşu ne zaman kalkıyor", "dün gece kaç saat uyudu", "bugün çamaşır makinesi bitti mi", "bugün siteye kaç kişi girdi", "bugün kaç fotoğraf yüklendi",
  "videonun sonunda linki göster", "onayla", "onay verdim yayınla", "bitti mi", "yemek hazır mı", "maç bitti mi", "çocuk okuldan onay bekliyor mu", "en son ne dedim", "kedi videosu tiktok'a gitti mi", "çocuk okula gitti mi", "kargo yüklendi mi", "bugün ne yaptın okulda", "ne yaptın sen", "50 dolar ver bana", "dolar biriktiren çocuk", "adam 10 dolar buldu", "kaç lira lazım", "5 liralık simit alan çocuk kaç yaşında", "dolar artar mı", "10 dolar kaç dolar", "sterlin kaç lira", "hikayede kadın kaç dolar buluyor", "iphone kaç dolar", "bugün ne yapsak", "çocuk bugün ne öğrendi", "son sahneyi düzelttin mi", "sesi düzelttin mi bugün", "instagram'a at", "otopilot ne işe yarıyor", "otopilotu aç", "YouTube oturumu", "youtube'u bağla", "youtube nasıl bağlanır", "kapı niye açılmadı", "çocuk niye gelmedi", "bugün niye gelmedi okula", "kuyrukta kaç video var", "video ne zaman bitecek", "bugün hava nasıl", "",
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

test("şu anki iş, dönemin hataları, paranın kaç gün yeteceği ve kanalın adresi kayıttan söylenir", async () => {
  const env = { DENEME_SAATLERI: "09:00,15:00,21:00" }, otopilot_deneme = { bas: 1 }, is = { uretilen: { ad: "Altı", yuzde: 60 }, dk: 20, acik: [3], sirada: ["Yedi"] };
  assert.equal(await sor("boş musun", { otopilot_deneme }, env, { acik: [], sirada: ["Yedi"] }), "Evet, şu an süren üretim yok, pod kapalı. Kuyrukta 1 video bekliyor. Sıradaki deneme bugün saat 15:00.");
  assert.equal(await sor("kaçıncı sahnedeyiz", {}, {}, { ...is, uretilen: { ...is.uretilen, asama: "1/2 Görüntü: parça 3/8 bitti, ~12 dk kaldı" } }), '"Altı" üretiliyor, %60 bitti, yaklaşık 8 dakika kaldı. Son adımı: Görüntü, parça 3/8 bitti. Kuyrukta 1 video bekliyor.');
  assert.equal(await sor("meşgul müsün", {}, {}, is), 'Evet, "Altı" üretiliyor, %60 bitti, yaklaşık 8 dakika kaldı. Kuyrukta 1 video bekliyor.');
  assert.match(await sor("bitmesine kaç dakika kaldı", {}, {}, { acik: [] }), /^Şu an üretilen video yok\./);
  const k = (durum, once, ek) => ({ imza: String(once), ad: "TypeError", durum, ilk: SIMDI - once * SAAT, son: SIMDI - once * SAAT, ...ek });
  const env2 = { CHAT_MEMORY: { get: async () => [k("onarildi", 2), k("yeni", 3), k("yeni", 4, { istek: "düğme ekle" }), k("yeni", 90)] } };
  assert.equal(await sor("bugün hata çıktı mı", {}, env2), 'Bugün 1 video üretilemedi: "Üç". Kendi kodumda 2 hata çıktı, 1 tanesi düzeldi. Listesi: /onarim');
  assert.equal(await sor("dün hata var mıydı"), `Dün üretimde hata çıkmadı. 1 video hazır ama YouTube'a yüklenemedi: "Dört". Kendi kodumda yeni hata çıkmadı.`);
  const pod_harcama = { gunler: { "2027-01-02": 2, "2027-01-04": 2, "2027-01-06": 50 } }; // bugün bitmediği için sayılmaz, kaydın başından öncesi de
  assert.equal(await sor("param kaç gün yeter", { pod_harcama }, {}, { bakiye: 10, kira: 1, acik: [] }), "Bakiye $10.00. Son 4 günde pod günde ortalama $1.00 tuttu, disk kirası günde $1.00. Böyle giderse yaklaşık 5 gün yeter.");
  assert.match(await sor("param kaç gün yeter", {}, {}, { bakiye: 0 }), /RunPod şu an yanıt vermiyor/);
  assert.match(await sor("kanal linkini at"), /YouTube şu an yanıt vermiyor/);
});

test("bu hızla gidecek para son yedi günün ortalamasından; dönem söylenmeyen pod harcaması bugün ve bu ay diye söylenir", async () => {
  const pod_harcama = { gunler: { "2026-12-31": 7, "2027-01-04": 7, "2027-01-06": 2 } }, hesap = { bakiye: 10, kira: 3, acik: [] };
  const hiz = "Son 6 günde pod günde ortalama $2.33 tuttu, disk kirası günde $3.00.";
  assert.equal(await sor("bu ay kaç dolar gider", { pod_harcama }, {}, hesap), `Bu ay şimdiye kadar pod için $9.00 gitti. Böyle giderse ay sonuna kadar yaklaşık $133.33 daha gider (25 gün). ${hiz}`);
  assert.equal(await sor("bu hafta ne kadar gider", { pod_harcama }, {}, hesap), `Bu hafta şimdiye kadar pod için $9.00 gitti. Böyle giderse hafta sonuna kadar yaklaşık $21.33 daha gider (4 gün). ${hiz}`);
  assert.equal(await sor("günde ne kadar yakıyoruz", { pod_harcama }, {}, hesap), `Böyle giderse günde yaklaşık $5.33 gider. ${hiz}`);
  assert.match(await sor("ayda kaç para gider", { pod_harcama }, {}, hesap), /^Böyle giderse ayda yaklaşık \$160\.00 gider\./);
  assert.equal(await sor("yarın kaç para gider"), "Son günlerde pod gideri kayıtta yok, ne kadar gideceğini hesaplayamam.");
  assert.match(await sor("bu ay kaç dolar gider"), /^Bu ay \d videonun çizimine \$\d\.\d\d gitti\. .*hesaplayamam\.$/);
  assert.match(await sor("vds kaç para yaktı", { pod_harcama }, {}, hesap), /^Bugün pod için yaklaşık \$2\.00 gitti: .* Bu ay pod için yaklaşık \$9\.00 gitti: .*Disk kirası ayrıca günde \$3\.00\.$/);
});

test("paranın neden azaldığı, kurulu üretim saati, son pod, biten onarımlar ve hedefe kalan abone kayıttan söylenir", async () => {
  const pod_harcama = { gunler: { "2027-01-06": 2 } }, hesap = { bakiye: 10, kira: 3, acik: [] };
  assert.match(await sor("bakiye niye düştü", { pod_harcama }, {}, hesap), /^Bugün pod için yaklaşık \$2\.00 gitti: .*Pod açıkken saatte \$\d\.\d\d yazar, disk kirası pod kapalıyken de işler\.$/);
  assert.equal(await sor("pod ne zaman açılacak"), "Kurulu üretim saati yok, pod sen üretimi başlatınca açılır. Saat kurmak için: /otopilot");
  assert.match(await sor("pod ne zaman açılacak", { otopilot_deneme: { bas: 1 } }, { DENEME_SAATLERI: "09:00,15:00,21:00" }), /^Sıradaki deneme bugün saat 15:00\./);
  assert.equal(await sor("en son pod ne zaman açıldı", { pod_son: { ts: SIMDI - SAAT, ok: true, neden: "açıldı" } }, {}, hesap), "Pod şu an kapalı. Son açma isteği 06.01 12:00: açıldı.");
  const k = (durum, once) => ({ imza: String(once), ad: "TypeError", durum, ilk: SIMDI - once * SAAT, son: SIMDI - once * SAAT, degisti: SIMDI - once * SAAT }), env = { CHAT_MEMORY: { get: async () => [k("onarildi", 2), k("onarildi", 50), k("eklendi", 3)] } };
  assert.equal(await sor("kaç hata düzelttin", {}, env), "Bugüne kadar 2 hatayı düzelttim, 1 ek ya da fikir yazdım. Listesi: /onarim");
  assert.equal(await sor("bugün kaç hata düzelttin", {}, env), "Bugün 1 hatayı düzelttim, 1 ek ya da fikir yazdım. Listesi: /onarim");
  assert.equal(await sor("1000 aboneye kaç kaldı", { kanal_gunluk: [{ gun: "2026-12-27", abone: 100 }, { gun: "2027-01-06", abone: 200 }] }), "1.000 aboneye 800 abone kaldı, kanalda 200 abone var. Bu hızla yaklaşık 80 gün sürer.");
});

test("öznesiz kısa soru ancak video üretilirken o videonun sorusudur", () => {
  for (const s of ["bitti mi la", "ne kadar kaldı", "hazır mı", "çalışıyo mu şu an", "daha bitmedi mi", "yüzde kaçta", "ne zaman biter"]) assert.equal(ciplakSoru(s), "suan", s);
  for (const s of ["kapak hazır mı", "ne kadar", "maç bitti mi", "bitti", "çocuk ne zaman biter", "oldu mu", "3 dakika kaldı"]) assert.equal(ciplakSoru(s), "", s);
});

test("yapılan konular, yarım kalanlar ve abone hedefi kayıttan; hız ölçülemiyorsa tarih verilmez", async () => {
  assert.equal(await sor("en son hangi konuyu yaptık"), 'Son biten video "Bir" (06.01).');
  assert.equal(await sor("hangi konuları yaptık"), 'Biten videolar: "Bir" (06.01), "İki" (06.01), "Dört" (05.01), "Beş" (02.01).');
  assert.equal(await sor("taslak var mı", {}, {}, { taslak: ["Martı"], sirada: [] }), `Yazılan ya da yazılmayı bekleyen 1 senaryo var: "Martı". 1 video bitti ama YouTube'a yüklenemedi: "Dört".`);
  const kanal_gunluk = [{ gun: "2026-12-27", abone: 100 }, { gun: "2027-01-06", abone: 150 }];
  assert.equal(await sor("1000 abone ne zaman olur", { kanal_gunluk }), "Kanalda 150 abone var, son 10 günde 50 abone geldi. Bu hızla 1.000 aboneye yaklaşık 170 gün var. Tutan bir video bunu çok kısaltır.");
  assert.match(await sor("100 abone ne zaman olur", { kanal_gunluk }), /100 geçildi/);
  assert.match(await sor("bin abone ne zaman olur", { kanal_gunluk: kanal_gunluk.map((g) => ({ ...g, abone: 9 })) }), /artmadı. Bu hızla tarih veremem/);
  assert.match(await sor("1000 abone ne zaman olur", { kanal_gunluk: kanal_gunluk.slice(1) }), /en az üç günlük ölçüm/);
  assert.equal(await sor("son yedek ne zaman", { yedek: { ts: SIMDI, oto: false } }), "Son yedek 06.01 13:00 alındı. Otomatik yedek kapalı. Şimdi almak için: /yedek al");
  assert.match(await sor("kaç fikrim var", { fikirler: [{ metin: "a" }] }), /^Fikir defterinde 1 fikir var\./);
});

test("yanıtı ekranda duran soru o ekranı açar; sahne ve iş cümlesi açmaz", () => {
  const SORULAR = {
    "/depolama": ["disk ne kadar dolu", "diskte yer kaldı mı"], "/sesim": ["sesim kayıtlı mı", "benim sesim duruyo mu"], "/muzigim": ["müzik listem ne", "müziklerim neler"],
    "/dizi": ["dizide kaçıncı bölümdeyiz", "dizi kaç bölüm oldu"], "/rapor": ["kısa rapor ver", "bana rapor at"], "/trend": ["trend ne", "bugün trendler neler"],
    "/kazanc": ["hedefimiz kaç abone", "hedefe ne kadar kaldı", "para çekebiliyo muyuz", "4000 saat doldu mu", "izlenme saati kaç", "reklam geliri var mı", "youtubedan para geliyo mu"], "/onarim ders": ["yeni neler öğrendin", "neler öğrendin", "öğrendiklerini göster", "bi şey öğrendin mi"], "/rapor": ["bugünün raporu", "rapor gelmedi bugün"], "/yenilikler": ["senin sürümün ne", "en son ne zaman güncellendin", "yeni ne eklendi", "botta güncelleme var mı", "son güncellemede ne değişti"], "/hatirlatici": ["hatırlatıcılarım ne", "hatırlatmalarımı göster", "neyi hatırlatacaktın"],
    "/yorumlar": ["yorumlara cevap verdin mi", "yorumlara cevap yaz", "yorumlara cevap verir misin"],
  };
  for (const [komut, sozler] of Object.entries(SORULAR)) for (const x of sozler) assert.equal(ekranSorusu(x), komut, x);
  for (const x of ["disk atan sporcu rekor kırsın", "reklam için kaç para istesek", "saat 3 te oldu mu", "sesim kısıldı", "müzik sesi çok yüksek", "dizi film gibi video yap", "hedefe ok atan kız", "dizinin yeni bölümünü yap", "yorumlara göre video yap", "okçu hedefi vurdu mu", "yeni video yap", "son sürüm araba kaçtı", "polis rapor yazıyor", "trend konudan video yap"])
    assert.equal(ekranSorusu(x), "", x);
});

test("her şey yolunda mı: sorun yoksa tek cümle, varsa yalnız takılan iş söylenir", async () => {
  const sor = async (metin, gecmis, deneme) => (await gunCevabi({ env: deneme || {}, a: { kvGet: async (_, k, yok = null) => ({ uretim_gecmis: gecmis, ...(deneme && { otopilot_deneme: { bas: 1, gun: "2027-01-06", acilis: 1 } }) })[k] ?? yok } }, gunSorusu(metin), metin, { acik: [], sirada: [] }, SIMDI)).join(" ");
  assert.match(await sor("herşey yolunda mı", [kayit("Kedi", "yayinda", 2)]), /^Evet, her şey yolunda\. Şu an süren üretim yok, pod kapalı\./);
  assert.match(await sor("bi sıkıntı var mı", []), /^Yok, her şey yolunda\./);
  const ters = await sor("bi sıkıntı var mı", [kayit("Kedi", "yuklenemedi", 2)]);
  assert.match(ters, /^Evet, bugün takılan iş var\. 1 video hazır ama YouTube'a yüklenemedi: "Kedi"\./);
  assert.doesNotMatch(ters, /çıkmadı/);
  const env = { DENEME_SAATLERI: "09:00,15:00,21:00" };
  assert.match(await sor("21 denemesi başladı mı", [], env), /^Saat 21:00 denemesine daha var, şu an 13:00\. Bugün deneme için pod 1 kez açıldı\.$/);
  assert.match(await sor("dünkü denemeler nasıldı", [kayit("Kedi", "yayinda", 20), kayit("Ayı", "hata", 21)], env), /^Dün 2 video sonuçlandı: "Kedi" yayında \(17:00\), "Ayı" üretilemedi \(16:00\)\. Kusurları için: \/inceleme$/);
});

test("kendi kodunun hâli defterden söylenir", async () => {
  const defter = [{ imza: "a", ad: "TypeError", yer: "kuyruk ekranı", durum: "onarildi", ilk: SIMDI - 9 * SAAT, son: SIMDI - 9 * SAAT, degisti: SIMDI - 3 * SAAT }, { imza: "b", ad: "TypeError", yer: "ses ekranı", durum: "birakildi", ilk: SIMDI, son: SIMDI }, { imza: "c", ad: "TypeError", yer: "panel", durum: "yeni", ilk: SIMDI, son: SIMDI }];
  const sor = async (l) => (await gunCevabi({ env: { CHAT_MEMORY: { get: async (k) => (k === "hata_defteri" ? l : null) } }, a: { kvGet: async () => null } }, "kendiHali", "kodunda hata var mı", {}, SIMDI)).join(" ");
  assert.equal(await sor(defter), 'Kodumda 1 iş bekliyor: "panel". En son 06.01 10:00 "kuyruk ekranı" işini bitirdim. Yapamadığım 1 iş duruyor, nedenleri: /onarim neden');
  assert.equal(await sor([]), "Kodumda sırada bekleyen hata yok. Defterimde bitmiş onarım yok.");
});

test("anahtar süresi kayıttan söylenir, bilinmeyen tarih uydurulmaz", async () => {
  const sor = async (kv) => (await gunCevabi({ env: {}, a: { kvGet: async (_, k) => kv[k] ?? null } }, "anahtarSuresi", "anahtarların süresi doluyo mu", {}, SIMDI)).join(" ");
  assert.match(await sor({ onarim_tetik: { biter: SIMDI + 20 * 24 * SAAT } }), /GitHub anahtarının bitmesine 20 gün var .*Cloudflare anahtarı için bir uyarı yok/);
  assert.match(await sor({ onarim_tetik: { hata: "HTTP 401" }, cf_anahtar_haber: 1 }), /geçersiz.*Cloudflare anahtarı bitmek üzere/);
  assert.match(await sor({}), /bitiş tarihi kayıtta yok/);
});

test("başlığı yenilenecek video söylenen günden seçilir; yüklenmemiş video seçilmez", () => {
  const l = [{ durum: "yuklenemedi", ts: SIMDI - SAAT }, { durum: "onay", videoId: "b", ts: SIMDI - 2 * SAAT }, { durum: "yayinda", videoId: "d", ts: SIMDI - 20 * SAAT }];
  assert.equal(basligiYenilenecek(l, "son videonun başlığını değiştir", SIMDI).videoId, "b");
  assert.equal(basligiYenilenecek(l, "dün attığın videonun başlığı kötüydü değiştirsene", SIMDI).videoId, "d");
  assert.equal(basligiYenilenecek(l.slice(0, 1), "son videonun başlığını değiştir", SIMDI), undefined);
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
    assert.equal(await sorulan("bu hafta nasıl gitti"), "Son 7 günde 4 video bitti, +20 abone ve +4.000 izlenme geldi. Ondan önceki 7 günde üretim kaydı yok. Ölçümü eksik olan hafta için abone ve izlenme yazmadım. Üretim kaydımın başı 02.01 13:00, öncesini sayamam.");
    kanal_gunluk.unshift({ gun: "2026-12-24", abone: 90, izlenme: 4000 });
    assert.match(await sorulan("bu hafta nasıl gitti"), /Ondan önceki 7 günde \+10 abone ve \+1\.000 izlenme geldi\. İzlenme yükseldi\./);
    kanal_gunluk.shift();
    assert.equal(await sorulan("abone kaybettik mi"), "Hayır, son 7 günde 20 abone arttı. Kanalın 120 abonesi var.");
    assert.match(await sorulan("dün abone kaybettik mi"), /^Hayır, dün 7 abone arttı\./);
    kanal_gunluk[0].abone = 125;
    assert.match(await sorulan("abone kaybettik mi"), /^Evet, son 7 günde 5 abone eksildi\./);
    kanal_gunluk.shift();
    assert.match(await sorulan("abone kaybettik mi"), /kayıtta yok, eksilen var mı söyleyemem/);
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

test("yarım soru tam hâline çevrilir; az önce bir şey konuşulduysa, başka bir şey soruluyorsa ya da hikâyeyse olduğu gibi kalır", () => {
  const YARIM = {
    "son video yüklendi mi": ["yüklendi mi", "yükledin mi kanka", "video yayınlandı mı", "attın mı"], "son video kaç izlendi": ["kaç izlendi", "kaç kişi izledi ya"], "bugün kaç izlenme geldi": ["bugün kaç izlendi"],
    "ne durumdayız": ["noldu ya", "ne oldu", "video gelmedi", "hani video", "niye haber vermedin"], "son video ne durumda": ["niye yüklemedin", "videoyu neden atmadın"],
    "bir video ne kadar sürüyor": ["video kaçta hazır olur", "ne zaman biter", "ne kadar sürcek"], "en çok izlenen video hangisi": ["hangi video tuttu"], "en az izlenen video hangisi": ["hangisi tutmadı"], "toplam kaç beğeni aldık": ["kaç like aldık"],
  }, HER_YERDE = { "yeni yorum var mı": ["son videoya yorum geldi mi", "yorum gelmiş mi"], "para yüklemem lazım mı": ["hesabı doldurcam ne kadar lazım", "kaç dolar yükleyeyim"], "dün ne oldu": ["dünkü rapor", "dün nasıl geçti"], "bugün ne oldu": ["bugün nasıl geçti"], "bugün ne çıkacak": ["bugün ne üretcen", "akşama ne var", "3 te video çıkcak mı"],
    "yarın ne çıkacak": ["yarın ne yapcaz"], "instagrama gitti mi": ["instagram çalışıyo mu"], "youtube bağlantısı koptu mu": ["kanal bağlantısı düştü mü"], "gizli videolar hangileri": ["gizli videoları aç"], "bakiye ne zaman biter": ["bakiye bitiyo mu", "para yeter mi"], "pod en son ne zaman açıldı": ["niye kapandı", "pod neden kapandı"], "her şey yolunda mı": ["bot bozuldu galiba", "bozuldun mu", "çalışmıyosun"], "sıradaki video ne": ["kuyrukta neler var", "kaç video sırada", "sırada bekleyen var mı"] };
  for (const [tam, l] of Object.entries(YARIM)) for (const s of l) assert.deepEqual([tamSoru(s), tamSoru(s, true)], [tam, s], s);
  for (const [tam, l] of Object.entries(HER_YERDE)) for (const s of l) assert.deepEqual([tamSoru(s), tamSoru(s, true)], [tam, tam], s);
  for (const tam of [...Object.keys(YARIM), ...Object.keys(HER_YERDE)]) assert.ok(gunSorusu(tam), tam);
  for (const s of ["bozuk", "çöktü", "para kaldı mı", "gemi yüklendi mi", "adam ne oldu dedi", "kedi bozuldu", "robot bozuldu", "araba çalışmıyor", "ses yok", "kapandı", "kapı niye kapandı", "ışık neden kapandı", "kaç kişi geldi", "dünkü video kaç izlendi", "instagrama yüklendi mi", "niye bozuk yaptın", "film ne zaman biter", "akşama yemek var mı", "3 te toplantı var mı", "dünkü maç nasıl geçti", "hangi takım tuttu", "kaç kişi beğendi", "köyün bağlantısı koptu mu", "yorum yaz", "rapor yaz"]) assert.equal(tamSoru(s), s, s);
});

test("bir videonun parası ve süresi, paranın kaç videoya yettiği ve videoların sık kusuru kayıttan söylenir", async () => {
  const hesap = { bakiye: 10, dk: 12, usd: 0.86, kuyruk: { adet: 3, dk: 35, usd: 2.58 }, kira: 3.3 };
  for (const s of ["bi video kaç para", "video kaç dakikada çıkıyo", "bir video bize kaça mal oluyo", "video başına ne kadar harcıyoruz", "1 video ne kadar tutuyo"]) assert.equal(gunSorusu(s), "birVideo", s);
  for (const s of ["kaç video yapabiliriz", "10 dolar yüklesem kaç video çıkar", "bu parayla kaç video yaparız", "20 dolara kaç video çıkar", "bugün kaç video yapabiliriz"]) assert.equal(gunSorusu(s), "kacVideo", s);
  for (const s of ["videolarda en çok hangi hata oluyo", "videolarda ne kusur var", "videoda genelde ne sorun çıkıyo"]) assert.equal(gunSorusu(s), "kusurlar", s);
  for (const s of ["bir video kaç saniye olsun", "bir kamera kaç para", "iki kişilik yemek kaç para", "1 saatte kaç video çıkar", "videoda iki kişi olsun", "videoda ne hata var", "günde kaç video yüklemeliyim"]) assert.ok(!["birVideo", "kacVideo", "kusurlar"].includes(gunSorusu(s)), s);
  assert.equal(await sor("bi video kaç para", {}, {}, hesap), "Bir video ortalama 12 dakika sürüyor, $0.86 tutuyor. Kuyruktaki 3 iş yaklaşık 35 dakika sürer, $2.58 tutar. Disk kirası günde $3.30, ayrıca işler.");
  assert.match(await sor("bir video ne kadar sürüyor", {}, {}, { ...hesap, uretilen: { ad: "Ada", yuzde: 50 } }), /Ada.* üretiliyor, %50 bitti, yaklaşık 6 dakika kaldı\. Bir video ortalama 12 dakika/);
  assert.match(await sor("bi video kaç para", {}, {}, { bakiye: 10 }), /Ortalama söyleyecek kadar bitmiş video kaydı yok/);
  assert.match(await sor("20 dolara kaç video çıkar", {}, {}, hesap), /^\$20\.00 ile en çok 23 video çıkar.*Video başına: 12 dakika, \$0\.86\.$/);
  assert.match(await sor("bu parayla kaç video yaparız", {}, {}, { bakiye: 10 }), /^Hesap yapacak kadar/);
});

test("durum soruları yarım yazılsa da kayıttan yanıtlanır: pod, cepteki para, kuyruk, ilerleme ve videonun notu", async () => {
  const HER_YERDE = { "pod açık mı": ["açık pod kaldı mı", "boşa çalışan bir şey var mı", "makine açık di mi"], "pod kapalı mı": ["pod kapalı di mi", "vds kapandı di mi"], "ne kadar param var": ["cepte ne kaldı", "kasada ne var", "ne kadar kaldı param"], "bu parayla kaç video çıkar": ["elimdeki para neye yeter", "kaç tane daha çekerim"],
    "sıradaki video ne": ["kaç iş bekliyo", "bekleyen iş var mı"], "ne durumdayız": ["gelişme var mı", "işler nasıl gidiyo"], "bu ay ne kadar harcadık": ["kaç para gitti", "masrafımız ne kadar"], "bu hafta ne kadar harcadık": ["bu hafta çok para yaktık mı"], "bir video kaç para": ["video başı kaça geliyo"], "son videoda kusur var mı": ["son video nasıl olmuş", "son video kaç puan aldı"] };
  const BAGLAMSIZ = { "bitmesine ne kadar kaldı": ["yüzde kaçta", "daha çok var mı", "üretim nasıl gidiyo"], "video bitti mi": ["bitti mi", "hazır mı video"], "son videoda kusur var mı": ["nasıl olmuş", "güzel mi sence", "kaç puan aldı"] };
  for (const [tam, l] of Object.entries(HER_YERDE)) for (const s of l) assert.deepEqual([tamSoru(s), tamSoru(s, true)], [tam, tam], s);
  for (const [tam, l] of Object.entries(BAGLAMSIZ)) for (const s of l) assert.deepEqual([tamSoru(s), tamSoru(s, true)], [tam, s], s);
  for (const tam of [...Object.keys(HER_YERDE), ...Object.keys(BAGLAMSIZ)]) assert.ok(gunSorusu(tam), tam);
  for (const s of ["açık kapı kaldı mı", "kapı kapalı di mi", "dolapta ne var", "senaryo nasıl olmuş", "yemek güzel mi", "dünkü video nasıl olmuş", "adam kaç para verdi", "iyi misin", "makine dairesi açık mı"]) assert.equal(tamSoru(s), s, s);
  assert.match(await sor("pod açık mı", {}, {}, { acik: [] }), /^Hayır, pod kapalı/);
  assert.match(await sor("pod kapalı mı", {}, {}, { acik: [] }), /^Evet, pod kapalı/);
});

test("günün vaktiyle sorulan video kayıttan bulunur; vakti gelmediyse, çıkmadıysa ve gece yarısından sonra doğru günü söyler", async () => {
  const kayitlar = [{ id: "a", baslik: "Kar Küresi", durum: "yayinda", ts: Date.parse("2027-01-06T07:40:00Z") }, { id: "b", baslik: "Eski Köprü", durum: "hata", ts: Date.parse("2027-01-05T18:50:00Z") }, { id: "c", baslik: "Fener", durum: "onay", ts: Date.parse("2027-01-05T12:45:00Z") }];
  const soru = async (m, simdi = SIMDI, ek = {}) => { assert.equal(gunSorusu(m), "vakitli", m); return (await gunCevabi(ortam({ uretim_gecmis: kayitlar }), "vakitli", m, ek, simdi)).join(" "); };
  for (const m of ["sabahki video çıktı mı", "sabah videosu noldu", "9 daki video hazır mı"]) assert.match(await soru(m), /^Bugün .*"Kar Küresi" yayında \(10:40\)/, m);
  assert.match(await soru("akşamki video hazır mı"), /^Daha vakti gelmedi, şu an 13:00\./);
  assert.match(await soru("dünkü akşam videosu ne oldu"), /^Dün akşam "Eski Köprü" üretilemedi \(21:50\)\.$/);
  assert.match(await soru("dün 3 teki video noldu"), /^Dün saat 15.00'dan sonra "Fener"/);
  assert.match(await soru("akşamki video noldu", Date.parse("2027-01-05T22:30:00Z")), /^Dün akşam "Eski Köprü"/, "01:30'da sorulan akşam, biten günün akşamıdır");
  assert.match(await soru("öğlenki video bitti mi", Date.parse("2027-01-06T13:00:00Z"), { uretilen: { ad: "Saat", yuzde: 40 } }), /^Bugün öğlen biten video yok\. Şu an "Saat" üretiliyor, %40 bitti\./);
  for (const s of ["akşam videosu yap", "akşam 9 da video at", "2 video çıktı mı", "gece bekçisi videosu nasıl olsun", "sabah uyanan adamın videosu hazır mı", "akşamki maç ne oldu", "3 teki odada ne var"]) assert.notEqual(gunSorusu(s), "vakitli", s);
  const TAM = { "bugün kaç video attın": ["kaç tane attın bugün"], "ne durumdayız": ["neyi bekliyosun", "takıldı mı", "uyuyo musun", "niye durdu", "bitmedi mi hala"], "bugün ne hata oldu": ["son hatan neydi", "neden hata verdi"], "son videonun linki": ["son videoyu at buraya", "youtube linki", "indirmek istiyorum"], "en çok izlenen video hangisi": ["hangi video patladı"] };
  for (const [tam, l] of Object.entries(TAM)) { assert.ok(gunSorusu(tam), tam); for (const s of l) assert.equal(tamSoru(s), tam, s); }
  for (const s of ["uyuyo mu çocuk", "asansör durdu", "neden hata yapıyoruz", "linki değiştir"]) assert.equal(tamSoru(s), s, s);
});

test("yeni videoların şimdiki ayarı panelden okunur, soru hangi yönden sorulduysa oradan yanıtlanır", async () => {
  const ayar = { muzik: "yok", altyazi: "neon", sure: "20", res: "4K60", anlatici: "oto", cins: "kadin" }, o = { env: {}, a: { kvGet: async () => null, sihirbazAyar: async () => ayar } }, soru = async (m) => (await gunCevabi(o, gunSorusu(m), m, {}, SIMDI)).join(" ");
  assert.match(await soru("müzik açık mı"), /^Hayır, yeni videolarda müzik: Müziksiz\./);
  assert.match(await soru("müzik kapalı mı"), /^Evet, yeni videolarda müzik: Müziksiz\./);
  assert.match(await soru("altyazı nasıl şu an"), /^Yeni videolarda altyazı: Neon \(.+\)\.[^]*\/altyazi/);
  assert.match(await soru("süre kaç"), /süre: 20 sn/);
  assert.match(await soru("kalite ne"), /kalite: 4K/);
  assert.match(await soru("anlatıcı nasıl"), /anlatıcı: [^]*sesi kadın/);
  for (const s of ["müzik nasıl olmuş", "videonun müziği nasıl", "son videoda altyazı var mı", "müzik kutusu nasıl açılır", "süre ne zaman doluyor"]) assert.notEqual(gunSorusu(tamSoru(s)), "ayarHali", s);
});
