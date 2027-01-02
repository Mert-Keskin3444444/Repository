// Mert'in sözünden ne istediği yapay zekâsız bulunur: kısaltma, harfi eksik yazı, sırası karışık cümle. Belli olmayan söz iş sayılmaz, sorulur.
import assert from "node:assert/strict";
import { test } from "node:test";
import { yaziyiAc } from "../video/telegram/soz_defteri.js";
import { kusurOku } from "../video/telegram/kusur_soyle.js";
import { duzgunYaz, anlatilanVideo, kavramAdlari, kavramlar, niyetBul, niyetOku, niyetler, yalnizAnlatir, yalnizSorar, yanitOlur, yarimi } from "../video/telegram/niyet.js";

test("bambaşka söylenen istek botun bildiği düz söze çevrilir", () => {
  const SOZLER = {
    "son video ne durumda": ["sn vido nldu", "son atılan video nasıl olmuş"], "niye yüklenmedi": ["yklenmedi hla", "yüklemedin mi hala", "yükleme başarısız mı oldu"], "pod açık mı": ["pd açkmı", "makine boşa mı çalışıyo"],
    "bugün kaç video yüklendi": ["bu gün kaç vidyo attık", "saat 9 daki çıktımı"], "sırada ne var": ["akşam 9 daki video ne olcak konusu"], "yarın hangi video çıkacak": ["yarınki video konusu belli mi"], "dünkü video kaç izlendi": ["dün attığımız video kaç kişi izlemiş"],
    "müziği kıs": ["müzik sesi çok baskın"], "altyazı büyük olsun": ["altyazılar küçük görünüyo", "yazı okunmuyo"], "anlatıcı hep erkek olsun": ["ses tonunu kalın yap"], "anlatıcının sesini değiştir": ["başka ses dene"], "videolar çok kısa": ["biraz daha uzun olsun videolar"],
    "videolar kaç fps": ["60 fps mi bu videolar"], "günde 1 video yap": ["günde 3 tane çok 1 e düşür"], "her gün saat 9 da yayınla": ["her sabah 9 da at"], "her gün saat 18 da yayınla": ["her akşam 6 da yükle"], "akşam 8 de yayınla": ["akşam 8 e al"],
    "kuyruğu boşalt": ["hepsini iptal et"], "son videoyu sil": ["bu videoyu beğenmedim sil"], "son videoyu yayınla": ["bunu youtubeye at"], "beğenmedim": ["sonu saçma bitmiş", "hareketler robot gibi"], "kişinin yüzü değişiyor": ["kadının yüzü değişiyo sahneler arasında"],
    "dün kaç video yüklendi": ["dün gece üretim oldu mu"], "pod saatte kaç para": ["şu an kart kaç para yakıyo"], "takvimi göster": ["akşamkini biraz erkene çek", "yarınkini ileri al"], "podu kim açtı": ["kim açtı bu podu"],
    "yorumları göster": ["altta ne yazıyolar", "trolleri sil"], "kaç kişi beğenmedi": ["dislike var mı"], "beni rahatsız etme": ["sessize al kendini"], "film yap": ["bi film çek"], yenilikler: ["güncelleme geldi mi", "kaçıncı sürümdesin"],
    "ağız sesle uyuşmuyor": ["ağız sesle uyuşmuyo", "adam konuşurken ağzı kapalı", "adamın dudağı oynamıyo"], "video başına ne kadar harcıyoruz": ["bi videonun maliyeti ne"], "karne": ["abone artıyo mu", "ortalama ne kadar izliyolar"], "etiketleri değiştir": ["açıklamaya etiket ekle", "açıklama boş kalmış", "açıklamaya link koy"], "süper olmuş": ["çok iyi iş çıkardın"], "boşver": ["sonra yaparız", "unut gitsin"],
  };
  for (const x of ["ben onaylamadan yayınlama", "bana sormadan yükleme"]) assert.equal(niyetBul(x).kesin, "yayınlamadan önce bana sor", x);
  for (const x of ["adam birden başka adama dönüşüyo", "videodaki adam değişiyor"]) assert.equal(niyetBul(x).kesin, "kişinin yüzü değişiyor", x);
  for (const [soz, l] of Object.entries(SOZLER)) for (const x of l) assert.equal(niyetBul(x).kesin, soz, x);
});

test("argo ve yarım ağızla söylenen söz de düz söze çevrilir", () => {
  const SOZLER = {
    "video bitti mi": ["çıktı mı yenisi"], "sırada ne var": ["bugünkü nolcak", "kaç video birikti", "hangisi önce çıkcak"], "bugün kaç izlendi": ["kaç kere izlendi bugün", "bugün bizi kaç kişi izledi"], "video ne zaman biter": ["ne zamana biter"], "otopilot açık mı": ["otomatik devam ediyo mu"],
    "son videonun başlığını değiştir": ["başlığı kısalt", "ismini beğenmedim"], "yeni başlık öner": ["adı ne olsun bunun"], "kapağı değiştir": ["kapağı ben seçcem", "kapak yazısız olsun"], "yorumları göster": ["biri küfür etmiş silsene", "millet ne yazmış", "biri soru sormuş"], "kaç abonemiz var": ["bizi kaç kişi takip ediyo"],
    "yüzü bozuk çıkmış": ["yüzü kaymış adamın", "gözleri garip"], "eli bozuk çıkmış": ["elini düzeltin", "parmak fazla", "eli altı parmaklı", "kolu kopmuş"], "kişinin yüzü değişiyor": ["aynı kişi değil bu"], "ağız sesle uyuşmuyor": ["ses gecikiyo"], "okunuşu düzelt": ["harfleri yutuyo"], "anlatıcının sesini değiştir": ["adamın sesi kadın gibi", "ses tonu çok düz"], "son videoda ses çok kısık": ["fısıldıyo sanki"],
    "beğenmedim": ["bu tarz sevmedim", "çok bulanık", "renkler solmuş", "video yarıda kesilmiş", "tekrar tekrar aynı sahne", "sonu yok gibi", "başı sıkıcı"], "müzik ayarı": ["müziği sevmedim", "müzik çok hüzünlü"], "videolar çok kısa": ["on saniye yetiyo bence"], "kanalı göster": ["yüklenenler hangileri", "geçen haftakini sil", "dün attığımı sil", "kanalımı göster"], "/sosyal videolar": ["bana yolla bakayım"], "dizi": ["son bölümü göster"],
    "ne yapabiliyorsun": ["ne iş yapıyon"], "video nerede kaldı": ["video hala yok ortada"], "son video ne durumda": ["atmadın mı daha"], "karne": ["en iyi işimiz hangisi", "hangisi çöp oldu"], "son video kaç izlendi": ["patladı mı video", "tutmadı galiba"], "video başına ne kadar harcıyoruz": ["kaça mal oldu bu"], "podu kim açtı": ["niye açtın podu"],
    "haftada 3 video yap": ["haftada üç yeter"], "günde 6 video yap": ["günde altı tane atalım"], "son videonun linkini ver": ["linkini atsana"], "onayları göster": ["onay bekliyo mu video", "onayla gitsin"], "ne oldu": ["olay ne şu an", "bişey var mı", "çizim ne alemde"], "sonraki video ne zaman": ["bu akşam çıkar mı", "saat kaçtaydı yayın"], "altyazıyı kapat": ["yazıları sil ekrandan"], "en çok izlenen hangisi": ["rekorumuz kaç"], "bu parayla kaç video çıkar": ["kaç video parası kaldı"],
    "bakiyem ne kadar": ["para yatırdım"], "takvimi göster": ["geceye koyma"], "çeviri": ["ingilizceye çevir"], "/otopilot": ["otopilot", "pazarları atma"], "kuyruğu göster": ["sırayı karıştır", "öndekini değiştir"],
  };
  for (const [soz, l] of Object.entries(SOZLER)) for (const x of l) assert.equal(niyetBul(x).kesin, soz, x);
  for (const [x, ...l] of [["donuyo video", "video nerede kaldı", "beğenmedim"], ["devamı gelsin", "dizi"], ["olmamış bu baştan", "aynısını yap"], ["bugün fazladan bi tane at", "yeni video yap"], ["elle yapalım bundan sonra", "otopilotu kapat", "yayınlamadan önce bana sor"], ["hesabı bağla", "youtube bağla", "tiktok bağla", "instagram bağla"]]) assert.deepEqual(((n) => (n.sor && !n.kesin ? n.adaylar.map((a) => a.soz) : []))(niyetBul(x)), l, x);
  for (const x of ["su donuyor", "ilkini sil", "takip eden gölge", "kelime atlayan kurbağa", "başı ağrıyan adam", "ismi olmayan köy", "harfleri yutan canavar", "birisi soru sordu öğretmene", "haftada üç gün çalışan fırıncı", "yüzü bozuk olan adam", "altı parmaklı adam", "kolu kopan adam", "elle yapılan ekmek", "dolar kaç", "pazar yerinde satma beni"]) assert.equal(niyetBul(x).kesin, "", x);
});

test("yalnız soran kısa söz emirden ve hikâyeden ayrılır", () => {
  for (const x of ["daha kaliteli ama ucuz nasıl olur", "altyazı niye kapalı", "müzik neden bu kadar yüksek", "nasıl bi video yapsak"]) assert.ok(yalnizSorar(x), x);
  for (const x of ["son video nasıl olmuş beğenmedim değiştir", "ormanda kaybolan çocuk neden ağlıyor", "saat kaçta çıksın", "kaç video atalım günde", "videoyu sil"]) assert.ok(!yalnizSorar(x), x);
});

test("yazıyla yazılan sayı okunur, sayısı olmayan söze boş saatli düğme çıkmaz", () => {
  for (const [x, soz] of [["her gün sekizde yayınla", "her gün saat 8 da yayınla"], ["akşam yedide at", "akşam 7 de yayınla"], ["günde üç video at", "günde 3 video yap"]]) assert.equal(niyetBul(x).kesin, soz, x);
  for (const x of ["akşam yayınla", "saatinde yayınla", "yarım saat sonra yayınla", "her gün yayınla"]) for (const a of niyetBul(x).adaylar) assert.ok(!/ {2}|0:00/.test(`${a.ad}|${a.soz}`), `${x}: ${a.ad}`);
});

test("yarım yazılan söz tamamlanır; tahminle bulunan ayar, yayın ve silme yapılmaz, sorulur", () => {
  const SOZLER = { "pod açık mı": ["pod hala"], "bakiyem ne kadar": ["bakiy ne", "kaç para kal"], "sırada ne var": ["sırada", "kuyruk", "akşamki", "kaç tane video bekliyo"], "son video kaç izlendi": ["kaç izl", "izlenme"], "ağız sesle uyuşmuyor": ["ses geç"], "altyazı büyük olsun": ["yazı küçü", "yazıları biraz aşağı al"],
    "anlatıcının sesini değiştir": ["ses değiş"], "takvimi göster": ["takvm"], "kapağı değiştir": ["kapağı beğenm", "kapk değişsin"], "videoların kalitesi düşük": ["daha net", "4k yap"], "bana konu öner": ["fikir"], "son video ne durumda": ["yüklendi"],
    "son video kaç beğeni aldı": ["beğeni kaç"], "otopilot açık mı": ["otopil açık mı", "günde kaç video", "günde kaç video atıyosun"], "bu hafta nasıl geçti": ["bu hafta nasıldı"], "dün nasıl geçti": ["dün nasıl gitti"], "dünkü video kaç izlendi": ["dünki nasıl gitti"], "her gün saat 12 da yayınla": ["her gün öğlen paylaş"], "beğenmedim": ["kamera çok sallanıyo", "köpek iki tane çıkmış", "arka planda saçma yazılar var", "videonun girişi çok yavaş", "kız yamuk yürüyo"], "kendini tamir et": ["kendine bi çeki düzen ver"], "kuyruğu boşalt": ["kuyruğu sil at"], "kodunda hata var mı": ["botun nesi var", "yavaşladın sanki", "kaç hata var"], "sonraki video ne zaman": ["akşamki ne zaman"], "son videonun başlığını değiştir": ["videonun ismini daha çarpıcı yap"] };
  for (const [soz, l] of Object.entries(SOZLER)) for (const x of l) assert.equal(niyetBul(x).kesin, soz, x);
  for (const [x, soz] of [["cebimde ne kaldı", "bakiyem ne kadar"], ["sıradakini atla", "kuyruğu göster"], ["kuyrukta ne var ne yok", "sırada ne var"]]) assert.equal(niyetBul(x).kesin, soz, x);
  assert.deepEqual(niyetBul("son işi iptal et").adaylar.map((a) => a.soz), ["son videoyu sil"], "yalnız eylemi tutan anlam yakın sayılmaz");
  for (const [x, soz] of [["devamını çek", "dizi"], ["bi tane daha ekle", "yeni video yap"], ["son videoya benzer yap", "yeni video yap"], ["müz kıs", "müziği kıs"], ["alty kapat", "altyazıyı kapat"], ["müziksiz", "müziği kapat"], ["otop aç", "otopilotu aç"], ["son videyu sil", "son videoyu sil"], ["videyu yayınl", "son videoyu yayınla"]]) {
    const n = niyetBul(x);
    assert.ok(n.sor && !n.kesin && n.adaylar[0].soz === soz, x);
  }
});

test("kendisi Türkçe söz olan ya da uzun cümlede geçen benzer söz yarım sayılmaz", () => {
  for (const x of ["fikra", "kasap", "kartal", "gerilim", "takim", "sinirli", "sal", "siradan", "ara", "aman", "cevre", "ter"]) assert.equal(yarimi(x), "", x);
  for (const x of ["bi fıkra anlat", "gpu nedir", "korku filmi yap", "film gibi olsun", "onun hakkında video yap", "yaktım seni", "pod tam olarak nedir", "kedi sever misin", "sıra sende", "para lazım", "video izliyorum", "toplam kaç izlenme var", "sıradakini sil", "kuyruktan birini sil"]) assert.equal(niyetBul(x).kesin, "", x);
  assert.equal(kavramlar("dün akşam kasaptan et alırken müz diye bağıran adam").tahmin, 0);
});

test("iki işe gelen söz yapılmaz, anlamları sorulur", () => {
  const adlar = (x) => ((n) => (assert.ok(n.sor && !n.kesin, x), n.adaylar.map((a) => a.soz)))(niyetBul(x));
  assert.deepEqual(adlar("at gitsin"), ["son videoyu yayınla", "son videoyu sil"]);
  assert.deepEqual(adlar("önce ben göreyim sonra yayınla").slice(0, 1), ["yayınlamadan önce bana sor"]);
  assert.deepEqual(adlar("bu hikayenin devamı gelsin").slice(0, 1), ["dizi"]);
  assert.deepEqual(adlar("yarım kalan işi bitir"), ["üretimi başlat", "niye yüklenmedi"]);
  assert.deepEqual(adlar("bi daha yap"), ["aynısını yap", "yeni video yap"]);
  assert.deepEqual(adlar("sil"), ["son videoyu sil", "kuyruğu boşalt"]);
  // Pod açan düğme hiçbir sözden doğrudan çıkmaz, açma düğmesinin durduğu ekran önerilir.
  assert.ok(adlar("makineyi çalıştır").includes("podları göster"));
  for (const n of niyetler()) assert.ok(!/pod.*(?:aç|başlat)$/.test(n.soz), n.soz);
});

test("botun işi olmayan, yarısı anlaşılmayan ya da hikâye anlatan söz niyet sayılmaz", () => {
  for (const x of ["podu açan adamın videosu", "müziği çok seven bir kızın hikâyesi", "kuyrukta bekleyen adam sıkılıp gider", "köpeğimin gözü bozuk", "elma bozuk çıktı", "izlanda", "fıkra anlat", "abim yarın geliyo", "dolar kaç", "video nasıl yapılıyor", "nasıl daha çok izleniriz", "ne yükleyeyim",
    "bugün hava çok güzel", "kardeşim hasta oldu", "bana bir video ekle yağmurda dans eden çocuk"]) assert.equal(niyetBul(x).kesin, "", x);
});

test("önceki söze bağlı söz tek başına okunmaz; tek video için istenen ayar bütün videolara yapılmaz", () => {
  for (const x of ["bunu sil", "oldu mu", "değiştir", "tamam"]) assert.ok(!niyetBul(x, false).kesin && !niyetBul(x, false).sor, x);
  assert.equal(niyetBul("müzik sesi çok baskın", false).kesin, "müziği kıs");
  assert.equal(niyetBul("altyazı olmasın").kesin, "altyazıyı kapat");
  assert.equal(niyetBul("bunda altyazı olmasın").kesin, "");
});

test("yapay zekâ yokken video isteği hikâyesinden tanınır", () => {
  for (const x of ["deniz altında kaybolan bi balık hikayesi yap", "uzayda yalnız kalan astronot yapsana", "yaşlı adam ile köpeğinin dostluğu olsun", "komik bi kedi videosu çek", "bi tane de korkunç bişey yap"]) assert.ok(anlatilanVideo(x), x);
  for (const x of ["bana şaka yap", "altyazı büyük olsun", "yeni video yap", "kapağı değiştir", "bugün hava çok güzel"]) assert.ok(!anlatilanVideo(x), x);
});

test("tablodaki her kavram tanımlıdır, düz söz başka bir niyete çevrilmez", () => {
  const ad = kavramAdlari();
  for (const n of niyetler()) {
    for (const k of [...n.gerek.flat(), ...n.olur]) assert.ok(ad.has(k.split(".")[0]), `${n.ad}: ${k}`);
    const { kesin } = niyetBul(n.soz);
    assert.ok(!kesin || kesin === n.soz || niyetler().some((m) => m.ad === n.ad && m.soz === kesin), `${n.soz} → ${kesin}`);
  }
});

test("kendi fikrini söyleyecek olana fikir önerilmez", () => {
  for (const soz of ["bi fikrim var", "önerim var sana"]) assert.notEqual(niyetBul(soz).kesin, "bana konu öner", soz);
  for (const [soz, duz] of [["bi öneri ver ne çekelim", "bana konu öner"], ["cüzdanda ne var ne yok", "bakiyem ne kadar"], ["başka birisi okusun", "anlatıcının sesini değiştir"], ["neler değişti sende", "yenilikler"], ["kapaktaki yazı olmamış", "kapağı değiştir"]]) assert.equal(niyetBul(soz).kesin, duz, soz);
});

test("modelin seçtiği satır okunur, söze uymayan türü geri çevrilir", () => {
  for (const [cevap, soz] of [["podu (makineyi, sunucuyu, vds'yi) kapat", "podu kapat"], ["Bakiyem ne kadar.", "bakiyem ne kadar"], ["müzik kıs", "müziği kıs"], ["0", ""], ["", ""], [null, ""], ["bilmiyorum", ""], ["video", ""]]) assert.equal(niyetOku(cevap), soz, String(cevap));
  for (const [metin, soz, olur] of [["podu niye hep kapatıyosun", "podu kapat", false], ["yanlış videoyu sildim", "son videoyu sil", false], ["iptal etmişsin", "iptal", false], ["şu videoyu sil", "son videoyu sil", true], ["başlığa emoji koyma", "son videonun başlığını değiştir", false], ["bana bildirim atma", "bildirimleri kapat", true], ["yarına bi şey hazırla", "yarın hangi video çıkacak", false], ["robot gibi okumasın", "anlatıcının sesini değiştir", true], ["sabahki niye patladı", "niye yüklenmedi", true], ["kanal nasıl gidiyo", "karne", true], ["instagramı nasıl bağlıcam", "instagram bağla", true], ["yarına video hazırla", "yarın hangi video çıkacak", false], ["yarınki video hazır mı", "yarın hangi video çıkacak", true], ["videoyu baştan yap", "aynısını yap", true]]) assert.equal(yanitOlur(metin, soz), olur, metin);
  for (const { soz } of niyetler()) assert.ok(niyetOku(soz) === soz || !niyetOku(soz), `${soz} → ${niyetOku(soz)}`);
});

test("iki günde bir, ara verme, kaybolan eşya ve iş soran argo anlaşılır; yerini söylemeyen kaybolma hikâyedir", () => {
  for (const [soz, duz] of [["iki günde bir at yeter", "2 günde bir video yap"], ["üç günde bir olsun", "3 günde bir video yap"], ["video gecikti", "video nerede kaldı"], ["hala dönüyo mu o", "video bitti mi"], ["bi gelişme var mı", "ne oldu"], ["şunu sıradan çıkar", "kuyruğu göster"],
    ["ben bakmadan gitmesin", "yayınlamadan önce bana sor"], ["güzel bi şey bul bana", "bana konu öner"], ["dört dörtlük olmuş", "süper olmuş"], ["kız birden yaşlandı", "kişinin yüzü değişiyor"], ["arkadaki ev yok oldu", "beğenmedim"], ["daha tok bi ses", "anlatıcının sesini değiştir"],
    ["bağıra bağıra anlatıyo", "anlatıcının sesini değiştir"], ["yazıyı renkli yap", "altyazı büyük olsun"], ["küçük resim koymamışsın", "kapağı değiştir"], ["kapağa kedi koy", "kapağı değiştir"], ["masraf ne durumda", "bu ay ne harcadık"], ["ne zaman zengin olcaz", "ne zaman para kazanırım"],
    ["video düştü mü kanala", "son video ne durumda"], ["başa dön", "menüyü aç"], ["ağzı oynuyo ses yok", "ağız sesle uyuşmuyor"]]) assert.equal(niyetBul(soz).kesin, duz, soz);
  const sorulan = (x) => ((n) => (assert.ok(n.sor && !n.kesin, x), n.adaylar.map((a) => a.soz)))(niyetBul(x));
  for (const [soz, ...duz] of [["biraz ara verelim", "otopilotu kapat"], ["tatile çıkıyom durdur her şeyi", "otopilotu kapat"], ["bu kadar sık atma", "beni rahatsız etme", "/otopilot"], ["sen seç konuyu", "bana konu öner", "yeni video yap"], ["akşam dokuzda olsun hep", "her gün saat 21 da yayınla"],
    ["adamın eli nerde", "eli bozuk çıkmış"], ["tık gelmiyo", "karne", "yeni başlık öner"]]) assert.deepEqual(sorulan(soz).slice(0, duz.length), duz, soz);
  for (const soz of ["kuş uçuyor", "çocuk ormanda kayboluyor", "komşumuz kayboldu", "iki kişi günde bir ekmek yer", "kapak nasıl olsun"]) assert.equal(niyetBul(soz).kesin, "", soz);
});

test("para, süre, altyazı ve müzik yakınmaları günlük dille de anlaşılır", () => {
  for (const [soz, duz] of [["dünkü kaça patladı", "video başına ne kadar harcıyoruz"], ["bi video kaç kuruş", "video başına ne kadar harcıyoruz"], ["yüz dolar yatırdım", "bakiyem ne kadar"], ["en çok hangisi izlenmiş", "en çok izlenen hangisi"], ["kaç gb yer kaldı", "disk ne kadar dolu"],
    ["yarınki hazır mı şimdiden", "yarın hangi video çıkacak"], ["saati bi saat geri al", "takvimi göster"], ["sonunda ekran kararıyo", "beğenmedim"], ["yazılar ekrandan taşıyo", "altyazı büyük olsun"], ["altyazı sesten geride", "altyazı yanlış yazıyo"], ["yazım yanlışı var altyazıda", "altyazı yanlış yazıyo"],
    ["müziği komple çıkar", "müziği kapat"], ["daha hareketli bi müzik koy", "müzik ayarı"], ["başlığa ünlem koy", "son videonun başlığını değiştir"], ["son 3 videoyu sil", "kanalı göster"], ["çok yavaş anlatıyo", "son videoda ses çok kısık"], ["duygusuz okuyo", "anlatıcının sesini değiştir"],
    ["ingilizce de yayınlasak", "çeviri"], ["gene aynı hatayı yapmışsın", "berbatsın"], ["youtube beni attı mı", "youtube bağla"], ["whatsappa atabilir misin", "/sosyal videolar"]]) assert.equal(niyetBul(soz).kesin, duz, soz);
  for (const soz of ["kaç kişi geldi", "başlığa mavi kapı yaz", "altyazı değil", "iki adam birbirine benziyor mu acaba anlat"]) assert.equal(niyetBul(soz).kesin, "", soz);
  assert.equal(niyetBul("bugün paydos").adaylar[0].soz, "bugün yayınlama");
});

test("sesin kalınlığı yakınma ise erkek ses istenmez; kalan, kopan ve ters dönen de anlaşılır", () => {
  for (const [soz, duz] of [["konuşan adam çok kalın", "anlatıcının sesini değiştir"], ["kalın ses olsun", "anlatıcı hep erkek olsun"], ["kanala düşmemiş hala", "niye yüklenmedi"], ["podu boşuna açık bırakma", "pod açık mı"], ["hazır olunca yaz bana", "bitince haber ver"], ["video bitince haber ver", "bitince haber ver"],
    ["kolu ters dönmüş", "eli bozuk çıkmış"], ["aynı adam iki kere çıkmış", "beğenmedim"], ["görüntü donup kalıyo", "beğenmedim"], ["yüklenmiş mi yeni video", "son video ne durumda"], ["sonuncusu nasıl olmuş sence", "son videoda kusur var mı"], ["altyazı gözükmüyo", "altyazı büyük olsun"],
    ["kapak resmi alakasız", "kapağı değiştir"], ["hangi tarzlar var", "tarzları göster"], ["tarz seç", "tarzları göster"], ["sessiz ol biraz", "beni rahatsız etme"]]) assert.equal(niyetBul(soz).kesin, duz, soz);
  assert.equal(niyetBul("bakiyem yeter mi sence").kesin, ""); // fikir soruluyor, yanıtı sohbet verir
  assert.deepEqual(niyetBul("dünkü gibi bi tane daha").adaylar.map((a) => a.soz), ["aynısını yap", "yeni video yap"]);
});

test("yarım, gidip gelen ve içine giren şey kusurdur; kaçıncı gün yetişeceği ve cepten çıkan para anlaşılır", () => {
  for (const [soz, duz] of [["müzik sesi anlatanı eziyo", "müziği kıs"], ["altyazı kelimeyi yarım kesmiş", "altyazı yanlış yazıyo"], ["yazı boyu kocaman olmuş küçült", "altyazı büyük olsun"], ["başlığı ben yazıcam", "son videonun başlığını değiştir"], ["açıklamayı boş bırakmışsın", "etiketleri değiştir"],
    ["bu konuyu sevmedim başka bul", "bana konu öner"], ["kalite düşük geldi bana", "videoların kalitesi düşük"], ["cebimden ne çıktı bu hafta", "bu hafta ne harcadık"], ["yarın sabaha yetişir mi", "video ne zaman biter"], ["yeni bölüm ne zaman", "dizi"],
    ["kızın saçı bi sahnede başka", "kişinin yüzü değişiyor"], ["köpeğin bacağı beş tane", "eli bozuk çıkmış"], ["eli masanın içine girmiş", "eli bozuk çıkmış"], ["video hazırsa yolla bakayım", "son videonun linkini ver"], ["onu beğenmedim ama yayınla", "son videoyu yayınla"], ["eski tarza dön", "tarzları göster"], ["sıradakini öne al", "sırada ne var"]]) assert.equal(niyetBul(soz).kesin, duz, soz);
  for (const [soz, ilk] of [["ses arada gidip geliyo", "ses kesiliyor"], ["bugünlük yeter kapat", "bugün yayınlama"], ["yarın tatil yapalım", "yarın yayınlama"], ["kuyruğa bi tane daha ekle", "yeni video yap"]]) { const n = niyetBul(soz); assert.ok(n.sor && !n.kesin, soz); assert.equal(n.adaylar[0].soz, ilk, soz); }
  assert.equal(niyetBul("kaç saniye oluyo bunlar").adaylar[0].soz, "videolar kaç saniye"); // "bunlar" az önceki söze bakar, kesin sayılmaz
  for (const soz of ["çocuk elini suyun içine soktu", "kedi masanın arkasına geçti"]) assert.equal(niyetBul(soz).adaylar.length, 0, soz);
});

test("yanlış basılan, yapışık yazılan ve yarım kalan söz düzeltilir; olumsuz söz tersine dönmez, gerçek söze dokunulmaz", () => {
  for (const [soz, duz] of [["müziği kpaat", "müziği kapat"], ["viedo ne oldu", "video ne oldu"], ["bakiyye ne", "bakiye ne"], ["videoyusil", "videoyu sil"], ["altyazıkapat", "altyazı kapat"], ["videolar 30 saniye oslun", "videolar 30 saniye olsun"]]) assert.deepEqual(duzgunYaz(soz), { yazi: duz, zayif: false }, soz);
  assert.deepEqual(duzgunYaz("otopilotu kapst"), { yazi: "otopilotu kapat", zayif: true }); // yandaki tuşa basılmış: harf tahmindir, iş sorulur
  for (const soz of ["müziği kapat", "kartal", "karga ile kartal", "Osman dedesiyle balığa çıkıyor", "çocuk ormanda kayboluyor", "onay almadan yayınlama", "kaliteli bi video yap"]) assert.equal(duzgunYaz(soz), null, soz);
  assert.equal(duzgunYaz("bitedi mi hala").yazi, "bitmedi mi hala"); // "bitti mi" değil
  for (const [soz, acik] of [["yayılama", "yayınlama"], ["başllatma", "başlatma"], ["göndrmiyo", "göndermiyo"], ["yynlm", "yayınlama"], ["yynl", "yayınla"], ["altyazz", "altyazı"]]) assert.equal(yaziyiAc(soz), acik, soz);
  assert.equal(niyetBul("müziği kpaat").kesin, "müziği kapat");
  assert.ok(niyetBul("altyazıyı kapst").sor || !niyetBul("altyazıyı kapst").kesin); // tahmin edilen harfle ayar değişmez
});

test("olanı anlatan söz iş istemez; dönüşen kişi donuk görüntü, yakınılan şey ayar sanılmaz", () => {
  for (const x of ["kedi köpeğe dönmüş", "kapak yanlış olmuş", "son video biraz yavaştı", "sahne karanlık görünüyo"]) assert.ok(yalnizAnlatir(x), x);
  for (const x of ["müziği kıs", "videolar kısa olsun artık", "altyazı istemiyorum", "çocuk neden ağlıyor", "ortadakini öne al hadi", "şimdi", "sil şimdi"]) assert.ok(!yalnizAnlatir(x), x);
  assert.deepEqual(kusurOku("son videoda kedi köpeğe dönmüş").kodlar, ["gorunum"]);
  assert.deepEqual(kusurOku("videoda bardak çiçeğe dönüşüyo").kodlar, ["esya"]);
  assert.deepEqual(kusurOku("videoda adam donmuş").kodlar, ["donuk"]);
  const bul = (x) => niyetBul(x).kesin;
  assert.equal(bul("bir dakikalık yapsak"), "süre sınırı");
  assert.equal(bul("on saniye çok kısa"), "videolar çok kısa");
  assert.equal(bul("bizim kanal ne alemde"), "karne");
  assert.equal(bul("en kötüsü hangisi peki"), "en az izlenen hangisi");
  assert.equal(bul("akşama kadar kaç tane çıkar"), "bugün kaç video daha çıkacak");
  assert.equal(bul("gece yarısına kur"), "gece yarısı yayınla");
  assert.equal(bul("pod boşa mı yanıyo"), "pod açık mı");
  const sorulur = (x, ad) => { const n = niyetBul(x); assert.ok(!n.kesin && n.sor && n.adaylar[0]?.ad.includes(ad), `${x}: ${JSON.stringify(n)}`); };
  sorulur("adam duvarın içinden geçti", "kusuru seç");
  sorulur("kedi köpeğe dönmüş", "dönüşüyor");
  sorulur("dikey değil yatay yap", "yatay");
});
