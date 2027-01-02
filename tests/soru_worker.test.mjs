// Bilgi sorusu konular: "gökyüzü neden mavi" filmi cevabı uydurmaz, ders kitabındaki sebebi anlatır (video/telegram/soru.js).
import assert from "node:assert/strict";
import { readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { pathToFileURL } from "node:url";
import { anilmayanBulus, bilgiSorulari, cevapsizSon, olayIstegi, basligiUydur, soruBasligi, SORU_FINALI, soruBasamak, soruBilgisi, soylenmeyenAd, soruFilmi, soruGorunumu, soruHakemi, soruSatiri, soruSatirlari, yalnizSoru } from "../video/telegram/soru.js";

const KAYNAK = new URL("../video/telegram/cloudflare_worker.js", import.meta.url);
const kopya = join(tmpdir(), `soru_worker_${process.pid}.mjs`);
writeFileSync(kopya, readFileSync(KAYNAK, "utf8").replace(/from "\.\//g, `from "${new URL("./", KAYNAK).href}`) + "\nexport { hikayeIstegi, TARZLAR };\n");
const { hikayeIstegi, TARZLAR } = await import(pathToFileURL(kopya).href).finally(() => rmSync(kopya, { force: true }));

test("bilinen soru doğru cevabını bulur", () => {
  for (const [konu, soz] of [
    ["gökyüzü neden mavi", /mavi ışık/], ["Gökyüzü neden mavidir?", /mavi ışık/], ["gökyüzünün neden mavi olduğunu anlat", /mavi ışık/],
    ["deprem nasıl olur", /Yer kabuğunun/], ["deprem neden oluyor", /Yer kabuğunun/], ["dinozorlar nasıl yok oldu", /göktaşı/], ["piramitler nasıl yapıldı", /ücretli işçiler/],
    ["kediler neden mırlar", /gırtlak/], ["kara delik nedir", /ışık bile çıkamaz/], ["gemiler nasıl yüzüyor", /yana iter/], ["neden rüya görüyoruz", /araştırılıyor/],
    ["tırtıl nasıl kelebek olur", /kozasında/], ["elma neden kararır", /oksijene/], ["köpekler neden havlar", /haber verir/], ["dondurma yiyince neden başımız ağrır", /damarlar/],
    ["boğalar kırmızı renge kızar mı", /göremez/], ["devekuşu kafasını kuma gömer mi", /gömmez/], ["yarasalar kör mü", /kör değildir/], ["Çin Seddi uzaydan görünür mü", /seçilmez/], ["uzayda ses duyulur mu", /duyulmaz/],
    ["deniz neden mavi", /kırmızı ışığı yutar/], ["kutup ışıkları nasıl oluşur", /mıknatıslığı/], ["uykusuz kalırsak ne olur", /kaçak uykular/], ["kediler neden kutuları sever", /pusuda/],
  ]) assert.match(soruBilgisi(konu)?.cevap || "", soz, konu);
});

test("sıralama konusunda birinci doğrudur", () => {
  for (const [konu, soz] of [
    ["dünyanın en hızlı hayvanı", /gökdoğan/], ["en hızlı 5 hayvan", /gökdoğan/], ["dünyanın en büyük hayvanı hangisi", /mavi balina/], ["en uzun yaşayan hayvan", /Grönland/],
    ["en uzun boylu hayvan", /zürafa/], ["en sıcak gezegen", /Venüs/], ["en yüksek dağ", /Everest/], ["en yaşlı ağaç", /çamdır/], ["dünyanın en derin yeri", /Mariana/],
  ]) assert.match(soruBilgisi(konu)?.cevap || "", soz, konu);
});

test("bilinmeyen genel soru uydurulmaz, bilinmeyen diye söylenir", () => {
  for (const konu of ["dikiş makinesi nasıl çalışır", "çan neden çınlar", "kumaş neden solar"]) assert.equal(soruBilgisi(konu)?.cevap, "", konu);
  assert.match(soruSatiri(soruBilgisi("dikiş makinesi nasıl çalışır")), /ders kitaplarında yazan sebeptir; kesin bilinmiyorsa öyle söylenir/);
});

test("işin nasıl yapıldığı sorulunca film işi yapar", () => {
  for (const konu of ["menemen nasıl yapılır", "çay nasıl demlenir", "kılıç nasıl yapılır"]) {
    const s = soruBilgisi(konu);
    assert.ok(s?.yapilis && !s.cevap, konu);
    assert.match(soruSatiri(s), /işi baştan sona gerçek sırasıyla/);
    assert.match(soruBasamak(5, s), /son öğe biten iş/);
  }
  assert.ok(!soruBilgisi("saat nasıl çalışır").yapilis);
});

test("hikâye olan soru soru sayılmaz", () => {
  for (const konu of [
    "kedi neden ağlıyor", "gemi neden battı", "gemi neden batıyor", "uçak neden düştü", "köpek neden sahibini terk etti", "kız nasıl kurtuldu", "yaşlı adam neden her gece kapıyı açık bırakır",
    "adam neden durakta bekler", "dedem neden her sabah denize bakar", "aşk nedir", "çocuk neden ağlıyor", "kurt neden köyü koruyor", "en iyi arkadaşım", "en hızlı atı alan çocuk", "en büyük pişmanlığım",
    "en yaşlı balıkçının son avı", "en hızlı koşucu bacağını kaybediyor", "köyün en yaşlı ağacı kesiliyor", "dünyanın en yalnız balinası", "dünyanın en küçük itfaiyecisi", "en yaşlı adam", "nasıl oldu bilmiyorum ama köpek konuştu",
    "Ay'a giden çocuk", "bir köpek nasıl kahraman oldu", "kayıp gemi nasıl bulundu", "Yağmurda dans eden kız", "", null,
    "kedi neden siyah kutunun içinde", "köpek sahibini bulabilir mi", "kız annesini kurtarabilir mi", "kız neden üzgün", "sır nedir", "kaybolan kedi eve döner mi", "dağcı fırtınada kalırsa ne olur", "Titanik nasıl battı", "en hızlı araba yarışı",
    "bomba nasıl yapılır", "silah nasıl yapılır", "uyuşturucu nedir", "zehir nasıl hazırlanır", "nasıl zengin olunur", "insanlar neden savaşır", "neden ben",
  ]) assert.equal(soruBilgisi(konu), null, String(konu));
});

test("cevaplar kısa, tırnaksız ve görünür", () => {
  const konular = ["gökyüzü neden mavi", "kar neden beyaz", "ay neden şekil değiştirir", "piramitler nasıl yapıldı", "en hızlı hayvan", "arılar nasıl bal yapar"];
  for (const k of konular) {
    const s = soruBilgisi(k);
    assert.ok(s.cevap.length <= 240 && s.goster.length <= 260 && !/"/.test(s.cevap + s.goster), k);
    assert.ok(soruGorunumu(s).includes(s.goster) && soruHakemi(s).includes(s.cevap), k);
  }
  assert.equal(soruGorunumu(null) + soruHakemi(null) + soruSatiri(null) + soruGorunumu({ cevap: "", goster: "" }), "");
  for (const n of [3, 4, 5, 6]) assert.match(soruBasamak(n), new RegExp(`${n}\\) cevap: sebep ile sonuç`));
});

test("Mert sonu ya da olayları yazdıysa onun hikâyesi geçer", () => {
  assert.equal(soruFilmi("gökyüzü neden mavi", { son: "Ressam boyamış", olaylar: [] }), null);
  assert.equal(soruFilmi("gökyüzü neden mavi", { son: "", olaylar: ["Çocuk sorar", "Dedesi anlatır"] }), null);
  assert.ok(soruFilmi("gökyüzü neden mavi", { son: "", olaylar: ["Gökyüzü neden mavidir"] }));
});

test("yalnız soruyu yazdıysa iş emri çıkarılmaz, isteği varsa kalır", () => {
  assert.ok(yalnizSoru("gökyüzü neden mavi") && yalnizSoru("Dünyanın en hızlı hayvanı"));
  for (const x of ["gökyüzü neden mavi, çizgi film olsun", "gökyüzü neden mavi ama çocuk sorsun", "kedi neden ağlıyor", ""]) assert.ok(!yalnizSoru(x), x);
  assert.match(soruBilgisi("Gökyüzünün neden mavi olduğunu anlatan bir video hazırlanması isteniyor.")?.cevap || "", /mavi ışık/);
});

test("hikâye isteğinde üç uydurma aday yerine doğru cevap durur", () => {
  const ayar = { sahne: 6, sure: 30, yayin: "short" };
  const x = hikayeIstegi("gökyüzü neden mavi", TARZLAR.sinematik, ayar), y = hikayeIstegi("Yağmurda dans eden kız", TARZLAR.sinematik, ayar), z = hikayeIstegi("kar neden beyaz", TARZLAR.doga, ayar);
  assert.ok(x.includes(SORU_FINALI) && !x.includes("final_adaylari") && /mavi ışık/.test(x));
  assert.ok(y.includes("final_adaylari") && !y.includes("bilgi sorusudur"));
  assert.ok(/insan yoktur/.test(z) && !/avuçtaki/.test(z));
  assert.ok(Math.max(x.length, z.length) < 14205, `${x.length} ${z.length}`);
});

test("başlık filmin cevapladığı soruyu sorar", () => {
  assert.equal(soruBasligi("gökyüzü neden mavi"), "Gökyüzü neden mavi?");
  assert.equal(soruBasligi("dünyanın en hızlı hayvanı"), "Dünyanın en hızlı hayvanı hangisi?");
  assert.equal(soruBasligi("en tehlikeli hayvanlar"), "En tehlikeli hayvanlar hangileri?");
  assert.equal(soruBasligi("Yağmurda dans eden kız") + soruBasligi("gökyüzünün neden mavi olduğunu anlatan video"), "");
  // Soru sözü taşımayan konu tam soruya döner (379. deneme): "İlk cep telefonu?" yarım başlıktı.
  for (const [konu, baslik] of [["ilk cep telefonu", "İlk cep telefonu nasıldı?"], ["çay poşetinin icadı", "Çay poşetinin icadı nasıl oldu?"], ["çikolatanın tarihi", "Çikolatanın tarihi nasıl başladı?"], ["uzaya çıkan ilk insan", "Uzaya çıkan ilk insan kimdi?"], ["Ay'a ilk adım", "Ay'a ilk adım nasıl atıldı?"],
    ["güneş sönseydi", "Güneş sönseydi ne olurdu?"], ["dünya dönmeyi bıraksa", "Dünya dönmeyi bıraksa ne olurdu?"], ["deniz bir gün kurursa", "Deniz bir gün kurursa ne olur?"], ["telefonu kim buldu", "Telefonu kim buldu?"], ["kara delik nedir", "Kara delik nedir?"], ["roma nasıl yıkıldı", "Roma nasıl yıkıldı?"]]) assert.equal(soruBasligi(konu), baslik);
  const sozler = ["Küçük çocuk, devasa kayığı yağlı kalaslarla neden sürüklüyor?", "Bu ağır yükü tek başına çekmesi imkansız!", "Bu çaba, babasından kalan son mirası korumak içindi."];
  assert.equal(basligiUydur("Küçük çırak dev kayığı yağlı kalaslarla nasıl çekti?", sozler), "Küçük çırak dev kayığı yağlı kalaslarla neden çekti?");
  assert.equal(basligiUydur("Dev kayık nasıl çekildi?", ["Çırak kalasları neden yağladı?", "Yağlı kalaslar sayesinde kayık kaydı.", "Hepsi babası içindi."]), "Dev kayık nasıl çekildi?");
  assert.equal(basligiUydur("Küçük çırağın büyük yükü", sozler), "Küçük çırağın büyük yükü");
});

test("yeni bilgi soruları ve rekorlar doğru cevabı bulur (45. paket)", () => {
  for (const [konu, iz] of [["baykuş gece nasıl görür", /göz/], ["kaktüs neden dikenli", /diken/], ["devenin hörgücünde ne var", /yağ/], ["devenin kaç hörgücü var", /iki hörgücü/], ["kaktüs çölde nasıl yaşar", /^Kaktüs/], ["soğan neden ağlatır", /gaz/], ["neden esneriz", /./], ["yarasa karanlıkta nasıl uçar", /ses/], ["kurbağalar neden zehirli", /zehrini/], ["buzdolabı nasıl soğutur", /./], ["Ay'daki ayak izleri neden silinmez", /rüzgâr|hava/]])
    assert.match(soruBilgisi(konu)?.cevap || "", iz, konu);
  for (const konu of ["dünyanın en küçük ülkesi", "dünyanın en büyük ülkesi", "dünyanın en büyük adası", "dünyanın en büyük çiçeği", "dünyanın en uzun yılanı"]) assert.ok((soruBilgisi(konu)?.cevap || "").length > 20, konu);
});

test("zehir ve kutunun içindeki eşya bilgi sorusu sayılmaz (45. paket)", () => {
  for (const konu of ["zehirli iksir nasıl yapılır", "zehir nasıl yapılır", "kutuda ne var", "Köy neden lanetli"]) assert.ok(!soruBilgisi(konu)?.cevap, konu);
});

test("buluşu ya da ilk anı soran konu doğru günde geçer, adı bilinmeyene ad uydurulmaz; kaybolan eşya buluş sayılmaz (50. paket)", () => {
  for (const [konu, soz] of [["telefonu kim buldu", /Bell 1876/], ["ilk telefon nasıl icat edildi", /Bell 1876/], ["Ampulü kim icat etti?", /Edison 1879/], ["yazı nasıl bulundu", /Sümerlerde/], ["ilk para nerede basıldı", /Lidyalılar/], ["ateşi kim buldu", /bilinmiyor/], ["tekerlek nasıl bulundu", /Kimin bulduğu bilinmiyor/],
    ["matbaanın icadı", /Gutenberg/], ["amerikayı kim keşfetti", /Vikingler/], ["roma nasıl yıkıldı", /476/], ["osmanlı nasıl kuruldu", /Söğüt/], ["osmanlının yıkılışı", /1922/], ["ilk uçak", /1903/]]) { const s = soruBilgisi(konu); assert.match(s?.cevap || "", soz, konu); assert.ok(s.bulus, konu); }
  for (const konu of ["kaybolan parayı kim buldu", "telefonumu kim buldu", "adam telefonu nasıl buldu", "bu fotoğrafı kim çekti", "yerde parayı kim buldu", "bombayı kim buldu", "silahı kim icat etti", "ilk kar", "ilk insan", "ilk kahve", "kutuyu kim buldu"]) assert.ok(!soruBilgisi(konu), konu);
  for (const konu of ["telefon nasıl çalışır", "kağıt nasıl yapılır", "sabun nasıl temizler", "uçak nasıl uçar"]) assert.ok(!soruBilgisi(konu).bulus, konu);
  for (const konu of ["roma nasıl kuruldu", "romayı kim kurdu", "romayı kim yaktı", "amerika nasıl kuruldu", "amerika nasıl yıkıldı", "internet nasıl çöktü", "bilgisayar nasıl çöktü", "araba nasıl uçtu", "tren nasıl yakıldı", "ormandaki ateşi kim yaktı", "ormanda ateşi kim yaktı", "köydeki matbaayı kim kurdu", "evdeki camı kim yaptı"]) assert.ok(!soruBilgisi(konu)?.bulus, konu);
  for (const [konu, soz] of [["romanın çöküşü", /476/], ["romayı kim yıktı", /476/], ["osmanlı nasıl çöktü", /1922/], ["amerika nasıl keşfedildi", /1000 yılı dolayında/], ["internet ne zaman kuruldu", /1969/], ["ilk film ne zaman çekildi", /sinemanın doğum günü/], ["ilk uçak ne zaman uçtu", /1903/], ["ilk ateş nasıl yakıldı", /bilinmiyor/], ["dünyadaki ilk telefonu kim buldu", /Bell/]]) assert.match(soruBilgisi(konu)?.cevap || "", soz, konu);
  const s = soruBilgisi("telefonu kim buldu");
  assert.match(soruSatiri(s), /film o günde geçer, kahraman onu yapan ya da gözüyle gören kişidir; .*bugünün eşyası görünmez.*Bell 1876/);
  for (const n of [1, 2, 3, 4, 5]) assert.match(soruBasamak(n, s), new RegExp(`tam ${n} öğelik dizi; .*son öğe: işin ilk kez olduğu an`));
});

test("olsaydı ne olurdu sorusu doğru cevaplanır (50. paket)", () => {
  for (const [konu, soz] of [["dünya dursa ne olurdu", /altı ay gündüz/], ["ay olmasa ne olurdu", /gelgit/], ["güneş sönerse ne olur", /sekiz dakika/], ["okyanusun dibinde ne var", /ışık yoktur/], ["bebek anne karnında nasıl büyür", /göbek bağıyla/], ["parmak izi neden farklı", /ikizlerinde/], ["arılar yok olursa ne olur", /azalır/], ["buzullar erirse ne olur", /altmış metreden/], ["yerçekimi olmasa ne olurdu", /uzaya dağılır/]]) assert.match(soruBilgisi(konu)?.cevap || "", soz, konu);
  for (const konu of ["annem neden ağlar", "kız neden farklı", "adamın parası olmasa ne olurdu", "ay neden yarım"]) assert.ok(!/gelgit|ikizlerinde/.test(soruBilgisi(konu)?.cevap || ""), konu);
});

test("elli yeni bilgi sorusu doğru cevabı bulur (51. paket)", () => {
  for (const [konu, soz] of [["neden yaşlanırız", /onarım yavaşlar/], ["neden sağ elimizi kullanırız", /kesin bilinmiyor/], ["beyin nasıl çalışır", /sinir hücresi/], ["göz nasıl görür", /ters bir görüntü/], ["kulak nasıl duyar", /kulak zarı/], ["karnımız neden guruldar", /hava/], ["neden üşürüz", /ısı üretir/],
    ["gece gündüz nasıl oluşur", /topaç gibi/], ["dalgalar nasıl oluşur", /Rüzgâr/], ["ağaçlar nasıl su içer", /buharlaşan su/], ["çiçekler neden kokar", /böcekler için/], ["su neden ıslak", /tutunup/], ["altın neden değerli", /paslanmaz/], ["astronotlar neden uçuyor", /birlikte durmadan düştüğü/], ["su neden kaynar", /buhara döner/],
    ["ateşimiz neden çıkar", /mikroplar/], ["başımız neden ağrır", /beyin dokusu acı duymaz/], ["yara neden kabuk bağlar", /pıhtılaşır/], ["sinekler tavanda nasıl yürür", /yastıkçıklar/], ["köpekbalığı uyur mu", /dinlenir/], ["atlar neden ayakta uyur", /dizini kilitler/], ["tavuk mu yumurtadan çıkar yumurta mı tavuktan", /çok önce vardı/], ["tavuk mu önce yumurta mı", /çok önce vardı/],
    ["yunuslar nasıl konuşur", /ıslığı/], ["salyangoz evini nasıl taşır", /kabuğuyla doğar/], ["ipek nasıl yapılır", /tırtılı/], ["kelebekler kaç gün yaşar", /birkaç hafta/], ["kelebeğin ömrü ne kadar", /birkaç hafta/], ["arı sokunca neden ölür", /çentiklidir/], ["kutup ayısı neden beyaz", /saydamdır/], ["pandalar neden siyah beyaz", /gölgede/], ["kangurular neden zıplar", /yay gibidir/],
    ["denizatı erkeği neden doğurur", /baba taşır/], ["deniz suyu neden içilmez", /Böbrek/], ["kuyruklu yıldız nedir", /buz dağıdır/], ["evren ne kadar büyük", /doksan üç milyar/], ["asansör nasıl çalışır", /ağırlık/], ["saat nasıl çalışır", /yay/], ["köprüler nasıl ayakta durur", /kemerde/], ["tren neden raydan çıkmaz", /konidir/], ["bisiklet neden devrilmez", /ön tekeri/], ["robotlar nasıl çalışır", /algılayıcısıyla/],
    ["havai fişekler neden renkli", /stronsiyum/], ["bal neden bozulmaz", /az su/], ["tuz nasıl elde edilir", /havuzlara/], ["ekmek neden bayatlar", /nişasta/], ["muz neden kararır", /gazla/], ["domates meyve mi sebze mi", /meyvedir/], ["gölge nasıl oluşur", /düz gider/], ["yankı nedir", /çarpıp geri/], ["kara deliğe düşersek ne olur", /ip gibi uzar/], ["göktaşı dünyaya çarparsa ne olur", /on kilometrelik/],
    ["elektrik nasıl üretilir", /mıknatısla üretilir/], ["elektrik nasıl oluşur", /taneciklerin/], ["gök neden gürler", /gümbürder/], ["neden horlarız", /küçük dili/], ["uzayda neden ses yok", /havaya ihtiyaç/], ["altın neden paslanmaz", /^Altın/], ["demir neden paslanır", /pasa dönüşür/], ["bebek nasıl yapılır", /göbek bağıyla/], ["dondurma yiyince neden başımız ağrır", /damarlar/]])
    assert.match(soruBilgisi(konu)?.cevap || "", soz, konu);
});

// "Balık nasıl yapılır" bal, "karga neden beyaz" kar, "dolunay nasıl oluşur" dolu cevabı alıyordu: kısa kökün başladığı her söz o ad sayılıyordu.
test("sözün başı benziyor diye başka şeyin cevabı verilmez (51. paket)", () => {
  for (const konu of ["balık nasıl yapılır", "balon nasıl yapılır", "balta nasıl yapılır", "arıza nasıl oluşur", "karga neden beyaz", "karnabahar neden beyaz", "sistem nasıl çalışır", "dolunay nasıl oluşur", "çığlık neden atarız", "pilotlar uçağı nasıl uçurur", "kanarya neden kırmızı", "elmas neden kararmaz", "incir nasıl oluşur", "buzdolabı neden yüzer",
    "gözlük neden mavi", "saçaklar neden beyaz", "kazak neden ıslanmaz", "boğaz neden kırmızı", "sütun neden taşar", "uzaylılar neden sessiz", "mantar çorbası nasıl yapılır", "mantarlı pizza nasıl yapılır", "telefon kılıfı nasıl yapılır", "deprem çantası nasıl hazırlanır", "bahçe hortumu nasıl çalışır", "ekmek kızartma makinesi nasıl çalışır", "lastik neden esner", "pamuk gömlek nasıl yapılır", "oyuncak bebek nasıl yapılır", "paslanmaz çelik nasıl yapılır", "altın nasıl parlatılır"]) assert.ok(!soruBilgisi(konu)?.cevap, konu);
  for (const [konu, soz] of [["arılar nasıl bal yapar", /kovana/], ["bal nasıl yapılır", /kovana/], ["kar neden beyaz", /kristal/], ["sis nasıl oluşur", /bulut/], ["dolu nasıl yağar", /Fırtına/], ["çığ neden düşer", /katman/], ["piller nasıl çalışır", /tanecik/], ["cam nasıl yapılır", /kum/], ["pamuk şeker nasıl yapılır", /incecik tel/], ["çikolata nasıl yapılır", /[Kk]akao/], ["kağıt nasıl yapılır", /odun/], ["buzdolabı nasıl çalışır", /ısı/], ["mantar nasıl büyür", /bitki değildir/], ["telefon nasıl çalışır", /radyo dalgasına/]]) assert.match(soruBilgisi(konu)?.cevap || "", soz, konu);
});

test("ünlü yapının neden, ne zaman ve kim tarafından yapıldığı sorulunca film o çağda geçer; yapının içindeki olay hikâyedir (51. paket)", () => {
  for (const [konu, soz] of [["istanbul ne zaman fethedildi", /29 Mayıs 1453/], ["çin seddi neden yapıldı", /akıncıları/], ["çin seddini kim yaptı", /Ming/], ["piramitleri kim yaptı", /ücretli işçiler/], ["piramitler nasıl yapıldı", /ücretli işçiler/], ["piramitleri uzaylılar mı yaptı", /ücretli işçiler/], ["mumyalar nasıl yapılırdı", /kırk gün/], ["mısırlılar neden mumya yapardı", /ruhun/], ["mumya nasıl yapılır", /keten/],
    ["eyfel kulesi neden yapıldı", /sergisi/], ["galata kulesini kim yaptı", /Cenevizliler/], ["ayasofya ne zaman yapıldı", /537/], ["ayasofyayı kim yaptırdı", /Justinianus/], ["taç mahal neden yapıldı", /mezarı/], ["pisa kulesi neden eğik", /yumuşak toprağa/], ["stonehenge nasıl yapıldı", /kesin bilinmiyor/], ["pompei nasıl yok oldu", /Vezüv/], ["çernobil nasıl patladı", /1986/], ["ilk insan nasıl ortaya çıktı", /Afrika'da/]]) {
    const s = soruBilgisi(konu);
    assert.match(s?.cevap || "", soz, konu);
    assert.ok(s.bulus, konu);
  }
  for (const konu of ["piramitte altını kim buldu", "ayasofyada neden ağladı", "eyfel kulesi neden yıkıldı", "mumyayı kim uyandırdı", "mumya neden uyandı", "pompeide kim kurtuldu", "istanbulda parayı kim buldu", "insan yüzlü kedi nasıl ortaya çıktı", "köprü neden yıkıldı", "altın saati kim çaldı", "robot neden ağlıyor", "gölge neden konuşuyor", "saat neden durdu", "tren neden durdu", "kasabada neden kimse yok", "uzay gemisinde neden ses yok", "evde neden ses yok", "havai fişek nasıl yapılır", "üç harfliler nedir", "aslan mı kaplan mı"]) assert.ok(!soruBilgisi(konu), konu);
});

test("bütün cevaplar ve görünüşler sınırı aşmaz, tırnak taşımaz (51. paket)", () => {
  for (const [, cevap, goster] of soruSatirlari()) assert.ok(cevap.length <= 240 && goster.length <= 260 && !/"/.test(cevap + goster), `${cevap.length} ${goster.length} ${cevap}`);
});

// 286. deneme: "telefonu kim buldu" filmi bulanın adını hiç söylemeden bitiyordu.
test("kim diye soran konuda cevaptaki ad duyulur (51. paket)", () => {
  const s = soruBilgisi("matbaayı kim buldu"), t = soruBilgisi("tekerleği kim buldu");
  assert.match(soruSatiri(s), /son söz onun adını söyler/);
  assert.equal(soylenmeyenAd(s, ["Bir harf neden kıymetliydi?", "Tek bir tezgâh dünyayı değiştirdi."]), "Gutenberg");
  assert.equal(soylenmeyenAd(s, ["Bir harf neden kıymetliydi?", "Aslında metal harfi kitaba çeviren Gutenberg'di."]), "");
  assert.equal(soylenmeyenAd(t, ["Bu taş nasıl yürüdü?", "Aslında asıl buluş mildi."]), "bilinmiyor");
  assert.equal(soylenmeyenAd(t, ["Bu taş nasıl yürüdü?", "Onu ilk kimin yaptığı bugün bile bilinmiyor."]), "");
  for (const konu of ["matbaa nasıl icat edildi", "gökyüzü neden mavi"]) assert.ok(!/adını söyler/.test(soruSatiri(soruBilgisi(konu))) && soylenmeyenAd(soruBilgisi(konu), ["Başka söz."]) === "", konu);
});

test("gündelik sorular Mert'in yazışıyla da doğru cevabı bulur (52. paket)", () => {
  for (const [konu, soz] of [["mıknatıs nasıl çekiyo", /aynı yöne/], ["radyo nasıl çalışıyo", /anten/], ["kedi neden mırlıyo", /gırtlak/], ["penguen neden üşümüyo", /Kalın yağı/], ["penguenler neden üşümez", /Kalın yağı/], ["kutup ayısı neden üşümez", /on santime varan yağ/], ["ağaçlar neden yaprak döküyo", /donan topraktan/], ["ay neden bazen yarım", /yarısı aydınlıktır/], ["paraşüt nasıl çalışır", /düşüş yavaşlar/], ["fil neden hortumlu", /üst dudağın/], ["fil neden unutmaz", /yaşlı dişi/],
    ["kemik kırılınca nasıl iyileşir", /yeni kemik/], ["aşı nasıl çalışır", /savunma hücreleri/], ["araba motoru nasıl çalışır", /piston/], ["fren nasıl çalışır", /balata/], ["güneş paneli nasıl çalışır", /silisyum/], ["kutuplar neden soğuk", /eğik gelir/], ["çiçekler neden renkli", /arıyı/], ["çiçekler neden kokar", /böcekler için/], ["peynir nasıl yapılır", /maya/], ["su neden ıslatır", /tutunup/],
    ["neden acıkırız", /hormon/], ["neden nefes alırız", /oksijen/], ["boyumuz neden uzar", /kıkırdak/], ["neden unuturuz", /bağlantıları/], ["neden utanınca kızarırız", /damarlar genişler/], ["neden heyecanlanınca kalbimiz hızlı atar", /adrenalin/], ["neden kalbimiz atar", /kendi elektriğini/], ["neden korkunca kaçarız", /bacak kaslarına/], ["neden su içmeliyiz", /tuz oranı/], ["ayağımız neden uyuşur", /sinir/], ["kulağımız neden çınlar", /çınlama/], ["uçakta kulak neden tıkanır", /basıncı/],
    ["şeker neden tatlı", /alıcısına/], ["bulut neden beyaz", /eşit dağıtır/], ["güneş neden batar", /Dünya döndükçe/], ["ay neden bizi takip eder", /uzaktadır/], ["yaz neden sıcak", /ekseni eğiktir/], ["sıcak su neden daha çabuk donar", /Mpemba/], ["sinek neden ellerini ovuşturur", /ayağıyla/], ["köpekbalığı neden sürekli yüzer", /kesesi/], ["ahtapot neden mürekkep atar", /kara bir bulut/], ["deniz anası neden yakar", /iğne/], ["tavuk neden uçamaz", /kanadı küçük/], ["tavuk neden yumurtlar", /civciv çıkmaz/],
    ["elma neden yere düşer", /merkezine/], ["top neden zıplar", /hava sıkışır/], ["uçurtma nasıl uçar", /yukarı iter/], ["köpek neden ulur", /kurt atalarından/], ["kedi neden balık sever", /et yiyicidir/]]) assert.match(soruBilgisi(konu)?.cevap || "", soz, konu);
  for (const [konu, soz] of [["takvim nasıl bulundu", /Mısırlılar/], ["futbolu kim buldu", /1863/], ["basketbolu kim buldu", /Naismith/], ["voleybolu kim icat etti", /Morgan/], ["pizzayı kim buldu", /Napoli/], ["çay nasıl bulundu", /Çin'de/], ["satranç nereden çıktı", /Hindistan/]]) { const s = soruBilgisi(konu); assert.match(s?.cevap || "", soz, konu); assert.ok(s.bulus, konu); }
  // Bir kez olan olay ve kişinin gizemi hikâyedir; bilinmeyen alet sorusu yine bilgi filmidir.
  for (const konu of ["evin önündeki motor nasıl çalıştı", "kedi neden ağlıyor", "kız neden hep geç geliyor", "köpeğim neden ağacı kazıyor", "futbolcu kimi buldu", "kedim balığı neden çaldı", "paraşütçü neden korkuyor", "saat neden durdu", "para nasıl kazanılır"]) assert.equal(soruBilgisi(konu), null, konu);
  assert.deepEqual(soruBilgisi("matkap nasıl çalışıyo"), { cevap: "", goster: "", yapilis: false });
});

test("öndeki ad yalnız tamlayansa onun cevabı verilmez: soru sondaki şeyi sorar (denetimin bulduğu eşleşmeler, 52. paket)", () => {
  for (const konu of ["şeker hastalığı nasıl olur", "beyin göçü nedir", "beyin fırtınası nedir", "beyin ölümü nedir", "su kaynağı nasıl bulunur", "yağmur ormanı nasıl oluşur", "petrol fiyatı nasıl oluşur", "internet bağımlılığı nedir", "sis lambası nedir", "hacivat karagöz gölge oyunu nasıl oluşur", "köpek balık yer mi"]) assert.ok(!soruBilgisi(konu)?.cevap, konu);
  for (const [konu, soz] of [["elma şekeri nasıl yapılır", /çubuğa takılan elma/], ["pamuk şekeri nasıl yapılır", /incecik tel/], ["şeker nasıl yapılır", /kamışının/], ["tuz gölü nasıl oluştu", /denize çıkışı yoktur/], ["tuz nasıl elde edilir", /sığ havuz/], ["kar neden yağar", /kristaller birbirine/], ["kar tanesi nasıl oluşur", /altıgen/], ["köpek balığı insan yer mi", /insan avlamaz/], ["köpekbalığı uyur mu", /dinlenir/], ["su neden kaynar", /kabarcıklar/], ["beyin nasıl çalışır", /sinir/], ["güneş ışığı neden sıcak", /hidrojen/], ["deniz suyu neden tuzlu", /kayaların tuzunu/], ["göz rengi neden farklı", /kahverengi boyanın/], ["yağmur neden yağar", /buhar/]])
    assert.match(soruBilgisi(konu)?.cevap || "", soz, konu);
});

test("evet hayır, sayı ve merak soruları uydurma hikâye değil doğru cevap alır (53. paket)", () => {
  for (const [konu, soz] of [["balıklar uyur mu", /göz kapağı yoktur/], ["kediler rüya görür mü", /patisi seğirir/], ["köpekler renk görür mü", /mavi ile sarıyı/], ["köpek bizi anlar mı", /ses tonunu/], ["balıkların hafızası kaç saniye", /aylarca/], ["bitkiler konuşur mu", /koku salar/], ["bitkiler acı çeker mi", /siniri ve beyni yoktur/], ["beynimizin yüzde kaçını kullanıyoruz", /yanlıştır/], ["uzayda ateş yanar mı", /mavi bir top/], ["uzayda ağlasak ne olur", /su topu/], ["mars'ta yaşanır mı", /basınçlı/], ["kara delik dünyayı yutar mı", /dokunmaz/],
    ["mamutlar neden yok oldu", /küçük bir adada/], ["timsah dilini çıkarır mı", /zar/], ["çita ne kadar hızlı", /yüz kilometreyi/], ["okyanusun en derin yeri", /Mariana/], ["everest ne kadar yüksek", /kırk dokuz/], ["dünyanın en eski ağacı", /Methuselah/], ["elmas kırılır mı", /ikiye ayrılır/], ["ölü deniz neden batırmaz", /tuzludur/], ["bermuda şeytan üçgeni nedir", /kaybolmaz/], ["posta güvercini yolu nasıl bulur", /mıknatıslığından/], ["serap nedir", /ışığı büker/], ["dünya düz mü", /yuvarlaktır/], ["uzaylılar var mı", /bilinmiyor/], ["aya gerçekten gidildi mi", /on iki kişi/],
    ["aya kaç günde gidilir", /üç gün/], ["marsa gitmek kaç ay sürer", /yedi ay/], ["insan vücudunda kaç kemik var", /206/], ["ışık ne kadar hızlı", /üç yüz bin/], ["filler yüzer mi", /hortumunu/], ["örümcek böcek mi", /sekiz bacağı/], ["cam sıvı mı", /değildir/], ["muz ağacı ağaç mı", /dev bir ottur/], ["korkunca neden titreriz", /adrenalin/], ["neden titreriz", /ısı üretir/]]) assert.match(soruBilgisi(konu)?.cevap || "", soz, konu);
  // Geçmişi soran film o çağda geçer.
  for (const [konu, soz] of [["vikingler boynuzlu miğfer takar mıydı", /takmazdı/], ["ninjalar gerçek miydi", /kılığında/], ["samuraylar kimdi", /savaşçıydı/], ["korsanlar neden göz bandı takardı", /kanıt yoktur/], ["şövalyeler zırhla nasıl yürürdü", /yirmi beş kilo/], ["romalılar nasıl yıkanırdı", /zeytinyağı/], ["eskiden saat yokken nasıl uyanırlardı", /uzun sopayla/], ["napolyon kısa mıydı", /kısa değildi/], ["mona lisa neden ünlü", /çalındı/]]) { const s = soruBilgisi(konu); assert.match(s?.cevap || "", soz, konu); assert.ok(s.bulus, konu); assert.match(soruSatiri(s), /film o günde geçer/); }
  // Kişinin, kaybolanın ve bir kez olan olayın sorusu hikâyedir; uçurtmanın yapılışı nasıl uçtuğunu anlatmaz.
  for (const konu of ["köyün bekçisi neden uyumaz", "kaybolan köpek adını anlar mı", "uzaylı köye gelir mi", "ninja kaleye nasıl girer", "samurayın kılıcı nerede", "korsan gözünü neden kapattı", "şövalye zırhını neden çıkarır", "uçurtma nasıl yapılır", "boğaz neden kırmızı", "filler neden yüzdü"]) assert.ok(!soruBilgisi(konu)?.cevap, konu);
});

test("beden, gökyüzü, hayvan ve efsane soruları doğru cevabını alır; bir kez olan olay soru sayılmaz (54. paket)", () => {
  for (const [k, c] of [
    ["saç neden dökülür", /günde elli ile yüz tel/], ["sakal neden çıkar", /hormon/], ["neden iki kulağımız var", /hangi yönden/], ["neden iki gözümüz var", /uzaklığı anlar/], ["dil neden ıslak", /tükürük/], ["burnumuz neden akar", /sıvı salar/], ["göz neden seğirir", /incecik kas/], ["neden kaşınırız", /sinirler/],
    ["duman neden yükselir", /çevresinden hafif/], ["ayın karanlık yüzü neden görünmez", /hep aynı yüzünü/], ["gökkuşağı neden yedi renk", /Newton/], ["baykuş neden gece uyanık", /az ışıkta/], ["tuzlu su neden içilmez", /dört kat tuzlu/], ["denizin dibi neden karanlık", /Su ışığı yutar/],
    ["kuşlar telde neden çarpılmaz", /aynı tele basar/], ["dinozorlar ne renkti", /kızıl beyaz/], ["loch ness canavarı var mı", /bulunmadı/], ["ufolar gerçek mi", /kanıt yok/], ["atlantis nerede", /Platon/], ["mozart kaç yaşında beste yaptı", /beş yaşında/],
  ]) assert.match(soruBilgisi(k)?.cevap || "", c, k);
  for (const k of ["baykuş gece köye neden geldi", "çocuğun gözü neden seğirdi", "iki göz iki çeşme", "sakallı adam neden ağlıyor", "atlantisi arayan dalgıç neden ağlıyor"]) assert.ok(!soruBilgisi(k)?.cevap, k);
  assert.equal(soruBilgisi("tesla ne icat etti")?.bulus, true);
  assert.match(soruBilgisi("yaprak neden dökülür").cevap, /^Kışın kök/);
});

test("kaç ayda, nedir ve içinde ne var soruları da cevabını alır; Ay'da ilk yürüyen ağırlık sorusu değildir (54. paket)", () => {
  for (const [konu, desen] of [["mars'a kaç ayda gidilir", /yedi ay/], ["marsa gitmek kaç ay sürer", /yedi ay/], ["aya kaç günde gidilir", /üç gün/], ["ninja nedir", /tiyatrodan/], ["büyük piramidin içinde ne var", /duvarları süssüzdür/], ["ayda nasıl yürünür", /altıda bire/]]) assert.match(soruBilgisi(konu)?.cevap || "", desen, konu);
  assert.doesNotMatch(soruBilgisi("ay'da yürüyen ilk insan kim")?.cevap || "", /altıda/);
});

test("Türkiye, tarih ve beden soruları cevabını alır; kaybolan şeyi soran konu hikâye kalır (55. paket)", () => {
  for (const [konu, desen] of [
    ["uyurken neden konuşuruz", /anlamsızdır/], ["damarlar neden mavi görünür", /damarda da kırmızıdır/], ["ses kaydında sesimiz neden farklı", /kafatası kemiğinden/], ["neden sivilce çıkar", /gözeneği tıkar/], ["zehirli mantar nasıl anlaşılır", /Yalnız uzman/],
    ["şimşek neden zikzak", /yön değiştirir/], ["güneş ne zaman sönecek", /beş milyar yıl/], ["arılar neden ölür sokunca", /çengellidir/], ["telefon neden ısınır", /ısıya döner/], ["tuz nerden gelir", /buharlaşan/], ["sfenksin burnu nerde", /Napolyon/],
    ["yara neden kaşınır", /onarım hücreleri/], ["gözyaşı neden tuzlu", /kandan süzülür/], ["hezarfen uçtu mu", /yalnız Evliya/], ["nasreddin hoca gerçekten yaşadı mı", /Akşehir/], ["truva atı gerçek mi", /kanıt yok/], ["mısırlılar kediye neden tapardı", /Bastet/],
    ["gladyatörler ölümüne mi dövüşürdü", /hakemi vardı/], ["vikingler amerikayı keşfetti mi", /Newfoundland/], ["kolomb amerikayı ilk mi buldu", /milyonlarca insan/], ["orta çağda insanlar yıkanmaz mıydı", /hamamları/], ["osmanlıda kahve neden yasaktı", /1633/],
    ["korsanların hazinesi var mıydı", /paylaşıp/], ["moai heykelleri nasıl taşındı", /yürütülebildiğini/], ["göbeklitepe ne zaman yapıldı", /on bir bin beş yüz/], ["efes neden terk edildi", /limanını doldurdu/], ["kapadokya peri bacaları nasıl oluştu", /sert şapka/],
    ["pamukkale neden beyaz", /kireç/], ["van gölü canavarı gerçek mi", /kanıt bulunmadı/], ["van kedisinin gözleri neden farklı", /kehribar/], ["kangal köpeği kurtla savaşır mı", /göze almadan/], ["ağrı dağında gemi var mı", /doğrulanmadı/], ["istanbul boğazı nasıl oluştu", /ırmak vadisiydi/],
    ["kız kulesi neden yapıldı", /denetlemek/], ["ayasofya kaç yaşında", /537/], ["topkapı sarayında kaç kişi yaşardı", /dört bine/], ["nazar boncuğu neden mavi", /geri çevirsin/], ["en büyük dinozor", /titanozor/], ["area 51 de ne var", /gizli uçak/],
  ]) { const c = soruBilgisi(konu)?.cevap || ""; assert.match(c, desen, konu); assert.ok(c.length <= 240, konu); }
  for (const konu of ["köpeğim nerde", "annem nerde", "adamın burnu nerde", "telefon neden çalıyo", "uykusunda konuşan kız kime kızıyo", "sarayda kaç kişi var", "dağda ne var", "zehirli mantar yiyen adam", "kız kulesinde yaşayan kız kim"]) assert.equal(soruBilgisi(konu)?.cevap || "", "", konu);
});

test("alışveriş, yol ve ücret sorusu oluşum cevabı almaz; aynı sözün bilgi sorusu cevabını korur (55. paket denetimi)", () => {
  for (const k of ["altın fiyatı nereden bakılır", "altın nereden alınır", "altınım nerede", "tuz nerede satılır", "tuz nereden alınır", "topkapı sarayı giriş ne kadar", "kapadokya nasıl gidilir", "pamukkaleye nasıl gidilir", "nazar boncuğu nereden alınır", "ayasofya kaçta açılır", "ayasofya ne zaman kapanıyor", "kız kulesi giriş ücreti"]) assert.ok(!soruBilgisi(k)?.cevap, `${k} => ${soruBilgisi(k)?.cevap}`);
  for (const [k, iz] of [["altın nereden gelir", /ölü yıldızlar/], ["altın nasıl oluşur", /ölü yıldızlar/], ["tuz nereden gelir", /sığ havuzda/], ["tuz nasıl elde edilir", /sığ havuzlara/], ["ayasofya ne zaman cami oldu", /1453'te/], ["ayasofya neden müze oldu", /1934'teki/], ["ayasofya kaç yaşında", /537'de/], ["topkapı sarayını kim yaptırdı", /Fatih Sultan Mehmet/], ["topkapı sarayında kaç kişi yaşardı", /dört bine yakın/],
    ["kapadokya nasıl oluştu", /Yanardağ külü/], ["pamukkale neden beyaz", /kireç/], ["nazar boncuğu neden mavi", /mavi gözün/], ["telefonum sıcak ne yapayım", /Kılıfı çıkarıp/], ["mozart kaç yaşında öldü", /otuz beş yaşındayken/], ["mozart kaç yaşında beste yaptı", /beş yaşında besteledi/], ["mars'a kaç ayda gidilir", /yedi ay/]]) assert.match(soruBilgisi(k)?.cevap || "", iz, k);
});

test("hayal varlığı, eski çağın sofrası ve hayvanın suyu kendi cevabını alır (56. paket)", () => {
  for (const [k, iz] of [["balıklar su içer mi", /^Deniz balığı su içer/], ["koala su içer mi", /okaliptüs/], ["kediler neden az su içer", /avından/], ["deve kaç litre su içer", /yüz litreden/], ["samuraylar ne yer", /soya ezmesi/], ["vikingler ne yer", /arpa ekmeği/], ["kovboylar neden şapka takar", /Geniş kenar/], ["şövalyeler zırhla nasıl tuvalete giderdi", /yardımcısı/],
    ["mumyalar neden sarılır", /Keten şerit/], ["ejderhalar gerçek mi", /Komodo/], ["unicorn var mı", /balinanın dişiydi/], ["deniz kızı var mı", /deniz ineğini/], ["yeti gerçek mi", /ayılardan/], ["bulut kaç kilo", /beş yüz ton/], ["kar taneleri neden farklı", /nem ve soğuktan/], ["kar tanesi neden altıgen", /altı köşeli/],
    ["güneş olmasa ne olur", /sekiz dakika/], ["neden güleriz", /bağ kurar/], ["insan neden güler", /bağ kurar/], ["parmaklar neden çıtlar", /gaz kabarcığı/], ["zebra siyah mı beyaz mı", /derisi siyahtır/], ["yetişkinler neden süt içmez", /Süt şekerini/]]) assert.match(soruBilgisi(k)?.cevap || "", iz, k);
  for (const k of ["kıyıda deniz kızı bulan balıkçı", "köyde yeti var mı diye soran çocuk", "kızı neden evden gitti"]) assert.ok(!soruBilgisi(k)?.cevap, k);
  assert.match(soruBilgisi("neden susarız")?.cevap || "", /^Bedenin yarısından/);
});

test("uzay, uyku, korku ve beden sorusu cevapsız kalmaz (56. paket)", () => {
  for (const [k, iz] of [["mars'a nasıl gidilir", /^Roket önce/], ["aya nasıl gidilir", /üç gün/], ["uzaya nasıl çıkılır", /yirmi sekiz bin/], ["uzayda tuvalete nasıl gidilir", /hava emerek/], ["uzayda ne yenir", /lavaş/], ["astronotlar nasıl uyur", /uyku tulumunda/], ["karadelik nedir", /^Çok büyük bir yıldız/], ["karadeliğe düşersek ne olur", /yakın ucu uzak ucundan/],
    ["buzullar neden eriyor", /ısıyı tutar/], ["yerin altında ne var", /katı demir/], ["neden öksürürüz", /süpürgesidir/], ["kaç kemiğimiz var", /206/], ["çocuklar neden karanlıktan korkar", /hayal gücü/], ["neden aşık oluruz", /ödül maddeleri/], ["deja vu nedir", /tanıdık saydığı/], ["uyurgezerlik nedir", /bilinci uyur/], ["uyku felci nedir", /kaslar kilitlenir/], ["kabus neden görülür", /rüya evresinde/]]) assert.match(soruBilgisi(k)?.cevap || "", iz, k);
  for (const k of ["düşen telefon nerede", "köpeğin kemiği kaç", "yatağın altında ne var", "neden aşık olduğu kadını bıraktı", "mars'a bilet kaç para"]) assert.ok(!soruBilgisi(k)?.cevap, `${k} => ${soruBilgisi(k)?.cevap}`);
});

test("metro hattı Dünya'nın çekirdeği, ejderha meyvesi ejderha, yüzen deve su içen deve cevabını almaz (denetim notu, #1079)", () => {
  for (const k of ["yerin altında kaç metro hattı var", "yerin altında şehir var mı", "ejderha meyvesi gerçek mi", "deve suyun içinde yüzer mi"]) assert.ok(!soruBilgisi(k)?.cevap, k);
  for (const [k, iz] of [["yerin altında ne var", /kabuk elma kabuğu/], ["ejderha gerçek mi", /Komodo/], ["deve ne kadar su içer", /yüz litreden/]]) assert.match(soruBilgisi(k)?.cevap || "", iz, k);
});

test("tarih, beden, hayvan ve uzay soruları cevabını bulur; benzer sözlü başka konu bulmaz (57. paket)", () => {
  for (const [k, iz] of [
    ["karıncalar ne kadar güçlü", /onlarca katını/], ["zürafa nasıl uyur", /boynunu geriye/], ["aslan mı kaplan mı güçlü", /kesin kazanan yoktur/], ["mamutlar geri gelecek mi", /henüz geri gelmedi/], ["güneş ne renk", /beyazdır/], ["wifi zararlı mı", /kanıtlanmadı/],
    ["virüs nedir", /kopyalatır/], ["kahve neden acı", /kavrulur/], ["biber neden yakar", /Süt/], ["deprem önceden bilinir mi", /bir yöntem yoktur/], ["insan kaç yıl yaşar", /yetmiş üç/], ["kalp durunca ne olur", /112/],
    ["fatih istanbul'u kaç yaşında fethetti", /yirmi bir yaşında/], ["osmanlı kaç yıl sürdü", /1299/], ["çanakkale kaç gün sürdü", /sekiz buçuk ay/], ["ilk türk uçağı", /Vecihi/], ["ilk türk astronot", /Gezeravcı/], ["vikingler nereye kadar gitti", /Kanada/], ["newton elma gerçek mi", /sonradan uyduruldu/],
    ["ay'a neden tekrar gidilmiyor", /2026/], ["kara delik ne yapar", /süpürge/], ["big bang nedir", /13,8 milyar/], ["ilk bilgisayar ne kadar büyüktü", /ENIAC/],
  ]) assert.match(soruBilgisi(k)?.cevap || "", iz, k);
  for (const k of ["virüs bulaşan bilgisayar nasıl temizlenir", "kalbi duran adam", "aslan ile kaplan dost oluyo", "ikiz kardeşini bulan kız", "ilk filmini çeken genç", "ilk bilgisayarım", "bitcoin nasıl alınır", "para nasıl basılır", "bermudada kaybolan uçak", "acı haber nedir"]) assert.ok(!soruBilgisi(k)?.cevap, k);
  assert.doesNotMatch(soruBilgisi("ilaç neden acı")?.cevap || "", /Biber/);
});

test("58. paket: altmış birincilik ve yirmi altı merak sorusu cevabını bulur; hikâye olan birincilik soru sayılmaz", () => {
  for (const [konu, soz] of [["en kalabalık şehir", /Cakarta/], ["en kalabalık ülke", /Hindistan/], ["en derin göl", /Baykal/], ["en uzun insan", /Wadlow/], ["dünyanın en zengin insanı kim", /Mansa Musa/], ["en kısa savaş", /1896/], ["en eski şehir", /Eriha/], ["en küçük gezegen", /Merkür/], ["en küçük hayvan", /yarasa/],
    ["en yüksek köprü", /625/], ["en zor dil", /Tek bir birinci yoktur/], ["dünyanın çekirdeğinde ne var", /demir top/], ["dünya dönmeyi durdurursa ne olur", /rüzgâr/], ["insanlar yok olursa ne olur", /ağaçlar/], ["yılanlar duyar mı", /çenesini yere/], ["plüton neden gezegen değil", /2006/], ["mona lisanın kaşı neden yok", /fırça izleri/],
    ["tuvalet kağıdından önce ne kullanılırdı", /sünger/], ["cam neyden yapılır", /kumdan/], ["şubat neden 28 gün", /Roma/]]) assert.match(soruBilgisi(konu)?.cevap || "", soz, konu);
  // geçmişte kalan birincinin filmi o günde geçer
  for (const konu of ["en zengin insan", "en kısa savaş", "en uzun insan"]) assert.equal(soruBilgisi(konu).bulus, true, konu);
  assert.equal(soruBilgisi("en parlak yıldız").bulus, undefined);
  for (const konu of ["en hızlı araba yarışı", "en güçlü insanın hikayesi", "en zengin adamın oğlu", "dünyanın en yalnız balinası", "dünyanın en yalnız ağacı", "en uzun yolculuk", "en büyük aşk", "en yakın arkadaş", "en derin sır", "sınıfın en uzun çocuğu", "en pahalı tabloyu çalan hırsız", "insanlar yok oldu", "plüton gezegeninde yaşayan çocuk", "sivrisinek beni ısırdı", "savaş", "bölge müdürü 51 yaşında"])
    assert.equal(soruBilgisi(konu)?.cevap || "", "", konu);
  for (const [, cevap, goster] of soruSatirlari()) { assert.ok(cevap.length <= 240, cevap); assert.ok(goster.length <= 260, goster); assert.doesNotMatch(cevap + goster, /"/); }
});

test("otuz yeni merak sorusu doğru cevabı bulur, hikâye soruları cevap almaz (59. paket)", () => {
  for (const [k, c] of [["karıncalar nasıl iletişim kurar", "koku"], ["ay'da neden ayak izi kalıyor", "rüzgâr"], ["mars'ta su var mı", "buz"], ["deve hörgücünde ne saklar", "yağ"], ["kutup ayısının derisi ne renk", "siyah"], ["elektrikli yılan balığı nasıl çarpar", "pil"], ["kartal ne kadar uzağı görür", "üç kilometre"], ["arılar bal yapmayı nasıl öğreniyor", "doğuştan"], ["insanlar neden solak olur", "genler"], ["denizatının erkeği mi doğurur", "erkek doğurur"], ["kurbağa neden vraklar", "eş çağırmak"], ["muz neden eğri", "ışığa"], ["kahve nasıl uyandırır", "kafein"], ["mum neden yanar", "buharı"], ["saat neden sağa döner", "gölgesi"], ["bir saat neden 60 dakika", "Babilliler"], ["dil nasıl ortaya çıktı", "bilinmiyor"], ["para neden icat edildi", "Lidyalılar"], ["trafik ışığı neden kırmızı", "dağılan"], ["okul neden icat edildi", "Sümer"], ["hipnoz gerçek mi", "dikkat"], ["zaman nedir", "değişimle"], ["ay dünyadan uzaklaşıyor mu", "dört santimetre"], ["jüpiter'e inilir mi", "gaz"], ["denizin altında nehir var mı", "Karadeniz"], ["sahra çölü eskiden yeşil miydi", "göllü"], ["antarktika'da kim yaşar", "bilim insanı"], ["ölünce tırnak uzar mı", "uzamaz"], ["mürekkep balığı neden mürekkep atar", "mürekkep balığı"]]) {
    const s = soruBilgisi(k);
    assert.ok(s?.cevap.includes(c), k);
    assert.ok(s.cevap.length <= 240 && s.goster.length <= 260, k);
  }
  for (const k of ["ne zaman yağmur yağar", "solak kedi ne yaptı", "trafikte kırmızı araba neden durdu", "hörgüçlü deve neden küstü", "okul neden kapandı", "para neden yandı", "60 dakikada ne yapılır", "mum neden söndü", "kurbağa neden zıpladı", "antarktika'da hangi hayvanlar yaşar"]) assert.ok(!soruBilgisi(k)?.cevap, k);
});

test("kırk beş yeni merak ve 'nasıl' sorusu kendi cevabını bulur; yemek ve iş sorusu işi yapan film kalır, hikâye cevap almaz (61. paket)", () => {
  for (const [k, c] of [["balık nasıl yüzer", "S gibi"], ["deniz neden dalgalanır", "rüzgâr"], ["ateş nasıl yakılır", "kuru yakıt"], ["kuşlar neden v şeklinde uçar", "Öndeki kuş"], ["köpekler neden kuyruğunu kovalar", "oyuncak"], ["ay neden takip ediyor", "uzaktadır"], ["şimşek kaç derece", "otuz bin"], ["herkes aynı anda zıplarsa ne olur", "atomun"],
    ["ölümsüz hayvan var mı", "denizanası"], ["mars'ta hayat var mı", "canlı bulunmadı"], ["mars'ta yaşanır mı", "basınçlı"], ["baykuş kafasını nasıl çeviriyor", "iki yüz yetmiş"], ["hamamböceği başsız yaşar mı", "günlerce"], ["ay neden bazen görünmez", "aramıza"], ["balık nasıl tutulur", "Misina"], ["köpek neden kuyruk sallar", "duygusunu"],
    ["pilot nasıl olunur", "simülatör"], ["astronot nasıl olunur", "havuzda"], ["doktor nasıl olunur", "Altı yıl"], ["polis nasıl olunur", "parkuru"], ["iyi baba nasıl olunur", "telefonsuz"], ["iyi anne nasıl olunur", "telefonsuz"], ["oyuncu nasıl olunur", "nefes"], ["youtuber nasıl olunur", "tek konu"], ["futbolcu nasıl olunur", "altyapı"], ["dedektif nasıl olunur", "ayrıntı"], ["mutlu nasıl olunur", "yakın ilişkiler"],
    ["uçak nasıl iner", "arka tekerler"], ["kamera nasıl çeker", "Mercek"], ["fotosentez nedir", "Yaprak"], ["dna nedir", "ip merdiven"], ["grip nasıl bulaşır", "damla"], ["özgüven nasıl kazanılır", "kanıt"], ["dost nasıl anlaşılır", "zor günde"], ["yalan nasıl anlaşılır", "sondan başa"], ["topluluk önünde nasıl konuşulur", "nefes"], ["erken nasıl kalkılır", "Alarm"], ["kötü alışkanlık nasıl bırakılır", "iki ay"],
    ["telefon bağımlılığı nasıl biter", "griye"], ["ders nasıl çalışılır", "Kitap kapatılır"], ["hafıza nasıl güçlenir", "tanıdık bir yola"], ["korku nasıl yenilir", "Küçük adımlarla"], ["ingilizce nasıl öğrenilir", "on beş dakika"], ["para nasıl biriktirilir", "göz önünden"], ["kas nasıl yapılır", "dinlenirken"], ["saç nasıl uzar", "bir santim"], ["sivilce nasıl geçer", "Sıkılmaz"]]) {
    const s = soruBilgisi(k);
    assert.ok(s?.cevap.includes(c), k);
    assert.ok(s.cevap.length <= 240 && s.goster.length <= 260, k);
  }
  for (const k of ["yumurta nasıl haşlanır", "pilav nasıl yapılır", "yaprak sarma nasıl sarılır", "kravat nasıl bağlanır", "balık nasıl pişirilir"]) assert.ok(soruBilgisi(k)?.yapilis && !soruBilgisi(k).cevap, k);
  for (const k of ["insanlar neden zıplar", "iyi insan nasıl olunur"]) assert.equal(soruBilgisi(k)?.cevap || "", "", k);
  for (const k of ["mutlu aile nasıl dağıldı", "baba olmak isteyen adam", "kız nasıl kral olunur", "yalan söyleyen çocuk", "telefon bağımlısı çocuk", "korkusunu yenen kız", "bir ay boyunca kaybolan adam", "ayın arkasında saklanan gemi", "nasıl zengin olunur", "babam nasıl öldü"]) assert.equal(soruBilgisi(k), null, k);
});

test("inanış, hayvan, beden ve 'ne olurdu' soruları kendi cevabını bulur; aynı sözle kurulan hikâye cevap almaz (62. paket)", () => {
  for (const [k, c] of [["ikinci dünya savaşı nasıl başladı", "1939"], ["hayaletler gerçek mi", "kanıt yok"], ["vampirler gerçek mi", "yarasa"], ["zombi olabilir mi", "mantar"], ["paralel evren var mı", "Bilinmiyor"], ["rüyalar gerçek olur mu", "aklımızda"], ["tarot nedir", "oyun"], ["burçlar gerçek mi", "aynı yorum"], ["nazar var mı", "inanıştır"], ["altıncı his var mı", "işaretlerdir"], ["telepati mümkün mü", "deneylerde"], ["neden öpüşürüz", "Dudak"], ["insanlar neden öpüşür", "Dudak"], ["neden utanırız", "alarmdır"],
    ["karanlıkta kitap okumak gözü bozar mı", "yorulur"], ["havuç göze iyi gelir mi", "A vitamini"], ["soğuk hava hasta eder mi", "mikrop"], ["sakız yutarsak ne olur", "birkaç gün"], ["muz kabuğunda kayılır mı", "jöle"], ["saç kesince gür çıkar mı", "kök"], ["bukalemun neden yavaş", "avcı"], ["penguenler nasıl ısınır", "sırayla"], ["salyangoz kaç yıl uyur", "üç yıla"], ["tembel hayvan neden yavaş", "gücünü saklar"], ["koala neden uyur", "okaliptüs"], ["panda neden bambu yer", "ayıdır"], ["ornitorenk nedir", "yumurtlayan"],
    ["suda nefes alınır mı", "solungacı"], ["balıklar boğulur mu", "yüzeye çıkıp"], ["ayda ses duyulur mu", "Duyulmaz"], ["uzayda ses var mı", "duyulmaz"], ["uzayda yıldız neden parlar", "göz kırpmaz"], ["jüpiterde durulur mu", "yüzeyi yoktur"], ["güneşe gidilir mi", "Parker"], ["sinekler yok olsa ne olur", "Kakao"], ["internet kesilirse ne olur", "nakit"], ["elektrik kesilirse ne olur", "asansör"], ["bütün ağaçlar kesilse ne olur", "yağmur"], ["okyanuslar kurusa ne olur", "çöle"], ["insan uçabilse ne olurdu", "kanat"],
    ["görünmez olsak ne olurdu", "kör olurdu"], ["dünya ters dönse ne olur", "batıdan"], ["oksijen iki katına çıksa ne olur", "yusufçuk"], ["göktaşı düşerse ne olur", "Boyuna bağlı"], ["yellowstone patlarsa ne olur", "yakın görünmüyor"], ["en güçlü kas hangisi", "kalptir"], ["süt dişi neden düşer", "yirmi"], ["bebekler neden çok uyur", "on altı"],
    ["kurbağa neden zıplar", "yay gibi"], ["balina neden şarkı söyler", "erkekler"], ["köpekler neden başını yana eğer", "tanıdık"], ["köpek kaç yaşına kadar yaşar", "on üç yıl"], ["sülük ne işe yarar", "pıhtılaşmayı"], ["kokarca neden koku salar", "uyarır"], ["flamingo neden tek ayak üstünde durur", "kilitler"], ["dünyanın en pahalı yemeği", "havyardır"], ["türkiye'nin en yüksek dağı", "Ağrı"],
    ["ameliyatta neden uyuturlar", "ilaç"], ["narkoz nedir", "ilaç"], ["kan grubu neden farklı", "şekerler"], ["neden nezle oluruz", "elden buruna"], ["uçak neden iz bırakır", "buluttur"], ["asansör halatı koparsa ne olur", "düşmez"], ["metro nasıl kazılır", "çelik dişler"], ["gökdelen rüzgarda sallanır mı", "esnemese"], ["dokunmatik ekran nasıl çalışır", "elektrik ağı"], ["wifi nasıl çalışır", "radyo"], ["gps nasıl çalışır", "dört uydunun"], ["robot süpürge nasıl yol bulur", "haritasını"], ["drone nasıl uçar", "pervanenin"]]) {
    const s = soruBilgisi(k);
    assert.ok(s?.cevap.includes(c), k);
    assert.ok(s.cevap.length <= 240 && s.goster.length <= 260, k);
  }
  // eski cevaplar yerinde kalır
  for (const [k, c] of [["yıldızlar neden parlar", "kıpırdayan havadan"], ["göktaşı nedir", "kum tanesi"], ["elektrik nasıl üretilir", "mıknatıs"], ["internet nasıl çalışır", "kablolardan"], ["penguen nasıl uçar", "yüzgece"]]) assert.ok(soruBilgisi(k)?.cevap.includes(c), k);
  for (const k of ["hayalet kız", "evde hayalet var", "nazar boncuğu kırılıyo", "paralel evrende kaybolan kız", "rüyası gerçek olan çocuk", "zombi istilası", "ikinci dünya savaşında asker", "vampir aşık oluyo", "neden utandı bu çocuk", "tarot falı bakan kadın", "karanlıkta telefon bakan çocuk", "muz kabuğuna basan adam", "koala ağaçtan düşüyor", "havuç çalan tavşan", "görünmez adam", "denizde nefes alan çocuk", "elektrik kesildi", "göktaşı düşen köy", "bebek neden uyumuyor", "kaybolan çocuk neden döndü", "kayıp kedi nerede", "zıplayan kurbağa", "en pahalı yemeği yiyen fakir", "köpek başını dizine koydu", "türkiye'nin en yüksek dağına çıkan kız", "asansör düşüyor", "uçak neden düştü", "tünel kazan mahkum", "robot süpürge evden kaçıyor", "ameliyattan neden korkuyor"]) assert.equal(soruBilgisi(k), null, k);
});

test("beden, hayvan, alet ve inanış soruları kendi cevabını bulur; yapılacak iş soruluyorsa aletin çalışması anlatılmaz (63. paket)", () => {
  for (const [k, c] of [["neden hapşırınca gözümüz kapanır", "dirseğinin"], ["ağlayınca burun neden akar", "gözyaşıdır"], ["ter neden kokar", "bakterilerin"], ["ayak neden kokar", "peynir"], ["saçımızı kesince neden acımaz", "sinir yoktur"], ["dilimiz neden tat alır", "tomurcuklar"], ["nane neden serinletir", "mentol"], ["buz neden yapışır", "dondurur"], ["dondurma yiyince beyin neden donar", "damağa"], ["araba neden mide bulandırır", "İç kulak"], ["yükseklik korkusu neden olur", "denge"], ["fobi nedir", "durdurulamayan"], ["adrenalin nedir", "böbreklerin"], ["gözler neden farklı renkte", "boyanın"], ["bebek anne karnında ne yapar", "yutkunur"], ["en küçük kemik hangisi", "üzengidir"], ["en büyük organımız ne", "deridir"], ["mutluluk hormonu nedir", "dopamin"], ["kafein ne yapar", "ertelenir"], ["şeker zararlı mı", "Az şeker"], ["jüpiterin lekesi ne", "fırtınadır"], ["dağlar nasıl oluşur", "Himalayalar"], ["samanyolu nedir", "galaksidir"], ["mağara nasıl oluşur", "asitli"], ["kasırga nasıl oluşur", "okyanusun"],
    ["köpekler neden insanı yalar", "selam"], ["kediler neden yüksekten düşünce ölmez", "omurgasını"], ["kedi neden ayağımıza sürtünür", "koku"], ["kediler neden patisiyle hamur yoğurur", "süt"], ["kedinin bıyığı ne işe yarar", "aralığın"], ["tavuk mu yumurta mı önce çıktı", "Yumurta önce"], ["civciv yumurtadan nasıl çıkar", "gagasının"], ["kuşlar nasıl yön bulur", "manyetik"], ["filin hortumu ne işe yarar", "eldir"], ["aslan neden kral", "otlakta"], ["yılan nasıl zehirler", "bezlerde"], ["yılan neden deri değiştirir", "esnemez"], ["yengeç neden yan yürür", "eklemleri"], ["ağaçlar nasıl beslenir", "havadan"], ["dinozorlar ne yerdi", "bitki"], ["nemrut heykelleri neden yapıldı", "Antiokhos"], ["saati kim icat etti", "Huygens"], ["matbaa nedir", "Gutenberg"], ["çamaşır makinesi nasıl çalışır", "Tambur"], ["klima nasıl çalışır", "üretmez"], ["termos nasıl sıcak tutar", "boşluktan"], ["nükleer santral nasıl çalışır", "buharıdır"], ["araba nasıl çalışır", "Silindirde"], ["elektrikli araba nasıl çalışır", "pil"],
    ["ayna nasıl görüntü verir", "metal"], ["gözlük nasıl çalışır", "büker"], ["mikroskop nasıl çalışır", "mercek"], ["teleskop nasıl çalışır", "ışığı"], ["röntgen nasıl çalışır", "kemikte"], ["ilaç ağrıyı nasıl bulur", "yerini bilmez"], ["ben neden olur", "hücrelerin"], ["çil neden olur", "benek"], ["grip ile nezle farkı", "birden vurur"], ["bağışıklık nedir", "hatırlar"], ["atom nedir", "bezelye"], ["yerçekimi nedir", "çekiç"], ["ışık hızını geçersek ne olur", "sonsuzu"], ["büyü var mı", "el çabukluğudur"], ["13 neden uğursuz", "söylencedir"], ["kara kedi uğursuz mu", "genlerinden"], ["merdiven altından geçmek neden uğursuz", "üçgen"], ["ayna kırılırsa ne olur", "Bir şey olmaz"], ["dünya dönmese ne olur", "donardı"], ["internet olmasa ne olur", "nakit"]]) {
    const s = soruBilgisi(k); assert.ok(s?.cevap.includes(c), `${k}: ${s?.cevap}`); assert.ok(s.cevap.length <= 240 && s.goster.length <= 260, k);
  }
  for (const k of ["klima nasıl temizlenir", "termos nasıl temizlenir", "mikroskop nasıl kullanılır", "çamaşır makinesi nasıl tamir edilir", "elektrikli araba nasıl şarj edilir", "teleskop nasıl yapılır"]) assert.equal(soruBilgisi(k)?.cevap || "", "", k);
  for (const k of ["cüzdanım nereye düştü", "kız neden düşünce ağladı", "ben neden yalnızım", "ben neden böyleyim", "saç kesen berber neden ağlıyor", "dondurmacı neden başını tutuyor", "çilli kız neden üzgün", "kral neden ağlar", "anne bebeğini neden terk eder", "yılan zehri nasıl yapılır", "yılan neden çobanı ısırdı", "titanik neden battı", "köpek neden çocuğu yalıyor"]) assert.equal(soruBilgisi(k), null, k);
});

test("ulaşım, gök, yiyecek ve alet soruları kendi cevabını bulur; özel soru genel cevabı almaz (64. paket)", () => {
  for (const [k, c] of [["uçak neden beyaz", "güneşi geri"], ["uçağa yıldırım çarparsa ne olur", "dışından"], ["uçaklar neden pasifikten geçmez", "kavis"], ["pilotlar neden aynı yemeği yemez", "bozuk"], ["trende neden emniyet kemeri yok", "ağırdır"], ["tren rayları neden taşlı", "kilitlenir"], ["metro neden sıcak", "tünelden"], ["gemiler neden kırmızı boyanır", "midye"], ["gemi nasıl durur", "freni yoktur"],
    ["otobüs camında neden çekiç var", "köşeye"], ["araba lastiği neden siyah", "is karası"], ["elektrikli araba neden sessiz", "patlama"], ["araba camı neden buğulanır", "damlalara"], ["benzin neden kokar", "buharlaşır"], ["yağmurdan sonra solucanlar neden çıkar", "derisinden"], ["kar neden sessiz", "boşluklara"], ["gökyüzü gece neden siyah", "başlangıcı"], ["ay neden gündüz görünür", "on iki saat"],
    ["güneşe bakınca neden hapşırırız", "parlak ışığa"], ["neden hapşırırız", "toz"], ["dünya yuvarlaksa neden düşmüyoruz", "merkezidir"], ["deniz neden köpürür", "yosun"], ["kum nasıl oluşur", "parçalanmış"], ["lav neden kırmızı", "kızmış demir"], ["taşlar büyür mü", "canlı değildir"], ["ağaç kaç yıl yaşar", "Türüne"], ["karpuz neden sulu", "sudur"], ["süt neden beyaz", "yağ ve protein"], ["peynir neden delikli", "gaz"],
    ["yumurta neden oval", "çember"], ["mum neden söner", "buharlaşan"], ["silgi nasıl siler", "grafit"], ["yapıştırıcı neden tüpe yapışmaz", "havayla"], ["fermuar nasıl çalışır", "kama"], ["barkod nasıl okunur", "sayıya"], ["klavye harfleri neden karışık", "daktilosudur"], ["hoparlör nasıl ses çıkarır", "mıknatıs"], ["buzdolabının ışığı kapanıyor mu", "söner"]]) {
    const s = soruBilgisi(k); assert.ok(s?.cevap.includes(c), `${k}: ${s?.cevap}`); assert.ok(s.cevap.length <= 240 && s.goster.length <= 260, k);
  }
  for (const k of ["gemi kaptanı neden ağlıyor", "pilot neden yemeğini paylaştı", "solucan besleyen çocuk neden üzgün", "mumu söndüren kız neden ağlıyor", "fermuarı bozulan gelin", "taş kalpli adam", "elektrikli araba nasıl şarj edilir"]) assert.ok(!/güneşi geri|freni yoktur|derisinden|buharlaşan|kama|canlı değildir|patlama/.test(soruBilgisi(k)?.cevap || ""), k);
});

test("bluetooth, kumbara, köstebek gibi gündelik meraklar kendi cevabını bulur; komşu konular eskisi gibidir (65. paket)", () => {
  const C = (k) => soruBilgisi(k)?.cevap || "";
  for (const [k, c] of [["kediler neden gece koşar", "alacakaranlık"], ["uçak camında neden delik var", "basıncı"], ["uçak camları neden yuvarlak", "köşe"], ["göz rengi neye göre değişir", "melanin"], ["göz rengi neden farklı", "boyanın"], ["neden uykuda düşüyormuş gibi oluruz", "gevşer"], ["rüyada neden düşeriz", "gevşer"],
    ["karadeniz neden kara", "kuzeyi"], ["karadeniz neden dalgalı", "rüzgârın"], ["köstebek kör mü", "bütünüyle kör değil"], ["köstebek neden toprak kazar", "tuzağı"], ["denizaltında nasıl nefes alınır", "oksijeni"], ["tren nasıl gider", "çelik"], ["gemi nasıl gider", "pervane"], ["motor neden devrilmez", "ön teker"], ["bisiklet neden devrilmez", "bisiklet"],
    ["balon helyum neden sesi inceltir", "Solumak tehlikelidir"], ["elektrik süpürgesi nasıl çalışır", "pervane"], ["yoğurt nasıl olur", "bakteriler"], ["solucan ikiye bölünürse ne olur", "İki solucan olmaz"], ["buzda neden kayarız", "taneci"], ["çay neden ince belli bardakta", "İnce bel"], ["yılan nasıl sürünür", "pul"]]) assert.ok(C(k).includes(c), `${k}: ${C(k)}`);
  // Kaybolan şey, bir kişinin gizemi ve yol sorusu bu cevapları almaz.
  for (const k of ["çocuk neden düştü", "o kapı neden kapalı", "doktor neden beyaz önlük giymedi", "ankaraya tren nasıl gider", "izmirden ankaraya nasıl gidilir", "bu adam neden kayboldu", "yılan kaç metre gider"]) assert.equal(C(k), "", k);
});

test("spor, okul, trafik, alet ve uzay soruları cevabını bulur; polis arabası kişi, emniyet kemeri kilit, yolun çizgisi kayıp eşya sayılmaz (65. paket)", () => {
  for (const [k, soz] of [["mezar taşları neden beyaz", "mermer"], ["baş ağrısı neden olur", "zarlar"], ["başımız neden ağrır", "ağrı"], ["migren neden tutar", "parlak ışık"], ["yolda neden sarı çizgi var", "park yasağını"], ["ışık neden kırılır", "kaşığın"], ["tükenmez kalem nasıl yazar", "bilye"], ["kurşun kalem nasıl yazar", "grafit"], ["tuvalet sifonu nasıl çalışır", "şamandıra"], ["atm parayı nasıl sayar", "merdane"], ["metal dedektörü nasıl çalışır", "mıknatıs"], ["alkolmetre nasıl çalışır", "Ciğerden"],
    ["tansiyon aleti nasıl çalışır", "kuşak"], ["röntgen nasıl çekilir", "beyaz"], ["dürbün nasıl yaklaştırır", "mercek"], ["telsiz nasıl çalışır", "radyo"], ["internet nerede duruyor", "bilgisayarlardadır"], ["uydu neden düşmez", "hep düşer"], ["roket uzayda nasıl ilerler", "balonun"], ["uzayda yemek nasıl yenir", "lavaş"], ["futbol topu neden siyah beyaz", "1970"], ["ofsayt nedir", "sondan ikinci"], ["kırmızı kart nereden çıktı", "Aston"], ["maraton neden 42 kilometre", "1908"], ["tenis topu neden sarı", "1972"], ["golf topu neden çukurlu", "hava katı"],
    ["dalgıç neden yavaş çıkar", "vurgun"], ["dalgıçlar neden geriye doğru atlar", "tüp"], ["satrançta vezir neden güçlü", "kraliçe"], ["domino taşları neden devrilir", "enerji"], ["tahta neden yeşil", "emaye"], ["artık yıl nedir", "altı saate"], ["polis arabası neden mavi ışık yakar", "Mavi"], ["ambulans yazısı neden ters", "aynasında"], ["taksiler neden sarı", "Amerika"], ["plaka 34 neden istanbul", "alfabe"], ["emniyet kemeri nasıl kilitlenir", "makara"], ["hava yastığı nasıl açılır", "algılayıcı"], ["turbo nedir", "pervane"], ["neden kışın lastik değişir", "yedi derecenin"],
    ["benzin mazot farkı", "buji"], ["vinç neden devrilmez", "beton"], ["elektrik neden çarpar", "şalter"], ["sigorta neden atar", "devreyi"], ["priz neden iki delikli", "devre"]]) assert.match(soruBilgisi(k)?.cevap || "", new RegExp(soz), k);
  // Kişi, kilit, içki ve yoldaki olay yine hikâyedir.
  for (const k of ["polis neden ağlıyor", "kapının kilidi nasıl açılır", "alkol nasıl içilir", "yolda neden kimse yok", "dalgıç neden çıkmadı", "taksi neden durdu", "vinç neden yıkıldı", "lastik neden patladı", "lamba neden titredi", "elektrik neden kesildi"]) assert.ok(!soruBilgisi(k)?.cevap, `${k}: ${soruBilgisi(k)?.cevap}`);
});

test("yirmi altı hayvan sorusu daha doğru cevabını bulur; tek hayvanın başına gelen olay hikâyedir (65. paket)", () => {
  for (const [k, soz] of [["kaplan neden çizgili", "geyik|Geyik"], ["denizanası beyni var mı", "sinir ağıyla"], ["kedi sütü sever mi", "süt şekerini"], ["kedi neden mırıldanır", "gırtlak"], ["köpek neden kemik gömer", "kurt"], ["inek neden 4 mideli", "dört odalıdır"], ["eşek neden anırır", "haberleş"], ["keçi neden kağıt yer", "dudağıyla"], ["leylek neden tek ayak üstünde durur", "ısı kaçar"], ["cırcır böceği neden öter", "erkektir"], ["salyangoz neden yavaş", "dalgalar"], ["martı neden simit yer", "kolay av"],
    ["güvercin neden kafasını sallar", "sabitler"], ["karga ceviz nasıl kırar", "yüksekten"], ["serçe neden zıplar", "iki ayağıyla"], ["saksağan parlak şey çalar mı", "denemelerde"], ["goril neden göğsüne vurur", "kilometreye"], ["maymun muz sever mi", "yabani muz"], ["tilki neden kurnaz", "Masallar"], ["tavşan havuç sever mi", "ot ve yaprak"], ["sincap fındığını nasıl bulur", "orman diker"], ["kunduz neden baraj yapar", "gölet"], ["gergedan boynuzu neden var", "tırnağımızdaki"], ["hamster neden çarkta koşar", "kilometrelerce"],
    ["akvaryum balığı neden ölür", "fanusta"], ["denizyıldızı kolu çıkar mı", "yenisi"], ["kirpi balığı neden şişer", "su doldurup"]]) assert.match(soruBilgisi(k)?.cevap || "", new RegExp(soz), k);
  for (const k of ["kedim sütü neden döktü", "eşek neden gitmedi", "karga yüzüğü nereye sakladı", "tilki neden ağlıyor", "goril kafesten nasıl kaçtı"]) assert.ok(!soruBilgisi(k)?.cevap, `${k}: ${soruBilgisi(k)?.cevap}`);
});

test("yiyecek soruları doğru cevabını bulur, nasıl pişirildiği yine yapılır (65. paket)", () => {
  for (const [k, soz] of [["pilav neden lapa olur", "nişasta"], ["yoğurt neden ekşi", "bakteriler"], ["turşu neden ekşi", "Tuzlu suda"], ["tuz neden eriyince kaybolur", "dağılır"], ["şeker neden yapışkan", "koyu bir sıvıya"], ["çikolata neden erir", "kakao yağı"], ["patates neden yeşillenir", "zararlı"], ["su neden buharlaşır", "tanecikleri"], ["su neden tuzlu değil", "yağmur tuzsuz"], ["yağ neden suda yüzer", "hafiftir"], ["zeytinyağı neden donar", "berraklaşır"], ["kola neden siyah", "karamel"], ["sakız yutulursa ne olur", "Yedi yıl"],
    ["sakız neden tatsızlaşır", "çözülmez"], ["sucuk neden kırmızı", "biber"], ["peynir neden küflenir", "küf tozu"], ["pizza neden yuvarlak", "Hamur topu"], ["simit neden susamlı", "pekmez"], ["pamuk şeker neden pembe", "gıda boyasından"], ["karpuz neden kırmızı", "likopen"], ["havuç neden turuncu", "Hollanda"], ["portakal neden turuncu", "serin gecelerde"], ["nar neden taneli", "kuş tatlı"], ["çilek neden dışında çekirdekli", "asıl meyveleridir"], ["ananas dilimizi neden yakar", "proteini"], ["kivi neden tüylü", "Çin'dir"],
    ["ceviz neden beyne benzer", "kıvrıl"], ["fındık nerede yetişir", "Giresun"], ["çay nerede yetişir", "Rize"], ["kakao nereden gelir", "Batı Afrika"], ["vanilya nereden gelir", "orkide"], ["tarçın nereden gelir", "iç kabuğudur"], ["safran neden pahalı", "çiğdem"], ["şeker nereden gelir", "pancar"], ["su nereden gelir", "buhar bulut"], ["yemek neden soğur", "buhar"], ["konserve neden bozulmaz", "ısıtılır"], ["baharat neden pahalıydı", "keşiflerin"]]) assert.match(soruBilgisi(k)?.cevap || "", new RegExp(soz), k);
  for (const k of ["lokum nasıl yapılır", "tereyağı nasıl yapılır", "pilav nasıl yapılır"]) { const s = soruBilgisi(k); assert.ok(s?.yapilis && !s.cevap, k); }
  for (const k of ["çorba neden döküldü", "pizza neden gelmedi", "annem yemeği neden yemedi", "çayı kim içti"]) assert.ok(!soruBilgisi(k)?.cevap, `${k}: ${soruBilgisi(k)?.cevap}`);
});

test("beden ve koku soruları cevabını bulur: kaş ne işe yarar, burun neden kanar, çimen neden kokar (65. paket)", () => {
  const C = (k) => soruBilgisi(k)?.cevap || "";
  for (const [k, c] of [["burun neden kanar", "öne eğilir"], ["kaş ne işe yarar", "teri"], ["kirpik ne işe yarar", "perde"], ["göbek deliği ne işe yarar", "göbek bağından"], ["apandisit ne işe yarar", "Apandis"], ["kulak kiri ne işe yarar", "daha derine iter"], ["serçe parmak ne işe yarar", "üçte biri"],
    ["çimen kesilince neden kokar", "uçucu"], ["deniz neden kokar", "yosunlar"], ["yağmur sonrası toprak neden kokar", "Kuru toprakta"], ["kitap neden kokar", "vanilyayı"], ["sarımsak neden kokar", "kükürtlü"], ["ağrı kesici nasıl çalışır", "kana karışıp"], ["kırık nasıl iyileşir", "pıhtı"], ["morluk neden renk değiştirir", "sarı olur"],
    ["neden gaz çıkarırız", "bakterilerin"], ["kadınların neden sakalı yok", "hormonu"], ["yalan söyleyince burun uzar mı", "Pinokyo"], ["bebekler neden emekler", "dengesi"], ["ten rengi neden farklı", "melanin"]]) assert.ok(C(k).includes(c), `${k}: ${C(k)}`);
  for (const k of ["kırık kalp nasıl iyileşir", "doğal gaz nasıl çıkarılır", "tencere rengi neden karardı", "kız neden burnunu sildi", "kaşık ne işe yarar", "yalan söyleyen çocuk"]) assert.equal(C(k), "", k);
  assert.match(C("deniz neden tuzlu"), /tuzunu/); assert.match(C("biber neden acı"), /sinirlerini/); assert.match(C("saç neden dökülür"), /yüz tel/);
});

test("icatlar, düğün ve bayram gelenekleri, kubbe ve değirmen kendi cevabını bulur; tek olay hikâyedir (66. paket)", () => {
  const C = (k) => soruBilgisi(k)?.cevap || "";
  for (const [k, c] of [["pusulayı kim buldu", "mıknatıs taşından"], ["barutu kim buldu", "iksiri"], ["barut nasıl bulundu", "iksiri"], ["aynayı kim buldu", "obsidyenden"], ["radyoyu kim buldu", "Hertz"], ["buzdolabını kim icat etti", "Perkins"],
    ["çamaşır makinesini kim icat etti", "kesin değildir"], ["dikiş makinesini kim icat etti", "Thimonnier"], ["tuvaleti kim icat etti", "Harington"], ["tuvalet kağıdını kim icat etti", "Gayetty"], ["diş fırçasını kim icat etti", "Çin'dendi"], ["mikrobu kim buldu", "Leeuwenhoek"],
    ["elektriği kim buldu", "icat edilmedi"], ["pili kim buldu", "Volta"], ["yapıştırıcıyı kim buldu", "katranıyla"], ["kibriti kim icat etti", "Walker"], ["çakmağı kim icat etti", "Döbereiner"], ["kalemi kim buldu", "Conté"], ["silgiyi kim buldu", "Nairne"],
    ["fermuarı kim icat etti", "Sundback"], ["düğmeyi kim icat etti", "İndus"], ["kot pantolonu kim icat etti", "Strauss"], ["topuklu ayakkabı neden icat edildi", "üzengiden"], ["topuklu ayakkabı neden acıtır", "ön ayaktadır"], ["kravat neden takılır", "Hırvat"], ["damat neden siyah giyer", "koyu takım"],
    ["pasta neden kesilir", "paylaşacaklarını"], ["neden selam veririz", "boş el"], ["neden esneyince ağzımızı kapatırız", "görgüdür"], ["dört yapraklı yonca neden şanslı", "binlercesinin"], ["at nalı neden asılır", "Demirin"], ["kurşun neden dökülür", "nazarı"], ["neden davul çalınır", "uzağa gider"],
    ["neden ramazan davulcusu var", "sahura"], ["sahurda neden davul çalınır", "sahura"], ["bayramda neden el öpülür", "saygı"], ["neden kahve falı bakılır", "telve"], ["neden mezara su dökülür", "serinlik"], ["neden mezara çiçek konur", "unutmadım"], ["neden bayrak yarıya iner", "Yas"], ["bayrağımız neden kırmızı", "1936"],
    ["saat kulesi neden yapılır", "bütün kente"], ["deniz feneri neden yapılır", "kayalıkları"], ["kaleler neden tepeye yapılır", "erken görülür"], ["surlar neden kalın", "güllesine"], ["yel değirmeni nasıl çalışır", "bezli"], ["su değirmeni nasıl çalışır", "çarkın"], ["hamam neden kubbeli", "başa damlamaz"],
    ["camilerin kubbesi neden var", "direksiz"], ["kubbe neden çökmez", "sıkıştırır"], ["özgürlük heykeli neden yeşil", "bakır"], ["istanbul neden fethedildi", "Boğaz'ı"], ["istanbul ne zaman fethedildi", "1453"], ["fermuar neden takılır", "astarın"], ["kot neden mavi", "Çivit"], ["düğmeler neden yuvarlak", "ilikten"],
    ["çakmak nasıl çalışır", "kıvılcım"], ["yapıştırıcı nasıl yapıştırır", "çukurlarına"], ["burçlara neden inanırız", "herkese uyacak"], ["duşta neden şarkı söyleriz", "Fayans"], ["tuvalet neden tıkanır", "mendil"]]) assert.ok(C(k).includes(c), `${k}: ${C(k)}`);
  for (const k of ["kravat neden kayboldu", "damat neden gelmedi", "gelin pastayı neden kesmedi", "davul neden patladı", "saat kulesi neden durdu", "deniz feneri neden söndü", "yel değirmeni neden durdu", "ramazan davulcusu neden gelmedi", "surlar neden yıkıldı", "bayrak direkten neden indi", "çakmak neden yanmıyor",
    "banyodan neden ses geliyor", "çiçekçi mezara neden gitti", "çocuk neden şarkı söylüyor", "aynayı kim kırdı", "kalemi kim aldı", "barut nasıl yapılır", "araba nasıl çalınır"]) assert.equal(C(k), "", k);
});

test("para, teknoloji, eski çağ ve uzak ülke soruları kendi cevabını bulur; kaçan gladyatör, duran araba hikâyedir (66. paket)", () => {
  const C = (k) => soruBilgisi(k)?.cevap || "";
  for (const [k, c] of [["enflasyon nedir", "daha az şey"], ["faiz nedir", "kirasıdır"], ["borsa nedir", "pazardır"], ["neden çok para basılmaz", "1923"], ["banka nasıl para kazanır", "Arada kalan"], ["kredi kartı nasıl çalışır", "bankanındır"], ["temassız ödeme nasıl çalışır", "bakır halka"], ["qr kod nasıl çalışır", "köşedeki"],
    ["parmak izi okuyucu nasıl çalışır", "çatallandığı"], ["yüz tanıma nasıl çalışır", "nokta"], ["şarj neden çabuk biter", "ekran"], ["3d yazıcı nasıl çalışır", "kat kat"], ["hibrit araba nedir", "iki motor"], ["tren rayları neden aralıklı", "uzar"], ["gökdelen nasıl yapılır", "iskelet"], ["asansör düşerse ne olur", "çeneler"],
    ["kutuplarda neden gece bitmez", "eğik"], ["ağaçlar olmasaydı ne olurdu", "denizler"], ["ilk insanlar nasıl yaşardı", "gruplar"], ["mağara adamları ne yerdi", "kök"], ["firavunlar nasıl gömülürdü", "tabutlara"], ["gladyatörler kimdi", "esiriydi"], ["şövalyeler nasıl giyinirdi", "çelik"], ["osmanlıda padişah nasıl seçilirdi", "1617"],
    ["yeniçeri kimdir", "ordusuydu"], ["roma neden yıkıldı", "476"], ["birinci dünya savaşı neden çıktı", "Saraybosna"], ["bayrağımızdaki ay yıldız ne anlama gelir", "antik"], ["istiklal marşı nasıl yazıldı", "724"], ["türkler nereden geldi", "Orta Asya"], ["türkçe neden zor", "eklerin"], ["neden farklı diller var", "yedi bin"],
    ["neden saat farkı var", "döner"], ["ingilizler neden soldan gider", "kılıca"], ["japonlar neden eğilir", "özürdür"], ["çinliler neden çubukla yer", "küçük doğranıp"], ["hintliler neden ineğe dokunmaz", "kutsal"], ["italyanlar neden elle konuşur", "işareti"], ["eskimolar nasıl yaşar", "Inuit"], ["çöldeki bedeviler nasıl yaşar", "göçerler"],
    ["afrikada neden sıcak", "dik iner"], ["köpek dilini neden çıkarır", "terleyemez"], ["kedilerin dili neden pürüzlü", "dikenlerle"], ["dilimiz neden yanar", "haşlar"], ["cumhuriyet nedir", "seçimiyle"], ["neden farklı ülkeler var", "anlaşmalar"]]) assert.ok(C(k).includes(c), `${k}: ${C(k)}`);
  for (const k of ["gladyatör nasıl kaçtı", "yeniçeri neden kaçtı", "asansör neden düştü", "bankayı kim soydu", "banka nasıl soyulur", "padişah neden ağladı", "elektrikli araba neden durdu", "ineğimiz neden hasta", "trafik neden durdu", "sınırdaki asker neden ağlıyor", "çöldeki adam kim", "çocuk neden farklı"]) assert.equal(C(k), "", k);
});

test("gündelik ses ve koku, giysi, beden, ev ve hayvan soruları kendi cevabını bulur; yıkılan baraj, ötmeyen horoz hikâyedir (67. paket)", () => {
  const C = (k) => soruBilgisi(k)?.cevap || "";
  for (const [k, c] of [["insanlar neden evlenir", "iki aileyi"], ["insanlar neden dans eder", "ritme"], ["insanlar neden yalan söyler", "cezadan"], ["insanlar neden kıskanır", "altı aylık"], ["neden pazartesi sevilmez", "saati kayar"], ["neden bir yıl 365 gün", "altı saatte"], ["yılbaşı neden kutlanır", "Janus"], ["yılbaşı ağacı nereden gelir", "Almanya"], ["noel baba gerçek mi", "Demre"],
    ["neden kırmızı ışıkta dururuz", "en uzun dalgalı"], ["neden okul zili çalar", "düdüğü"], ["neden hakimler cübbe giyer", "Düğmesi yoktur"], ["neden gelinler beyaz giyer", "1840"], ["neden siyah yas rengi", "toga"], ["neden dur işareti kırmızı", "Sekiz köşeli"], ["neden kuru temizleme denir", "su kullanılmaz"], ["neden para yeşil", "1861"], ["neden elmas pahalı", "tek bir şirket"], ["uçak bileti neden pahalı", "her saat"],
    ["neden çöp kokar", "bakterilerdir"], ["neden ateş yukarı çıkar", "hafifler"], ["neden kül gri", "kireç"], ["neden odun çıtırdar", "reçine"], ["neden buz çatlar", "gerilim"], ["neden kartopu yapışır", "yeniden donup"], ["neden buzdolabı ses çıkarır", "motordur"], ["neden kapı gıcırdar", "menteşede"], ["neden dizim ses çıkarır", "kabarcık"], ["neden mide yanar", "asit"], ["neden diş ağrır", "canlı bir öz"],
    ["neden kramp girer", "sinir"], ["neden morarırız", "damarlar kopar"], ["neden kanama durur", "pullar"], ["neden saç kıvırcık", "torba"], ["neden sabah zor uyanırız", "sersemlik"], ["neden bebekliğimizi hatırlamayız", "İlk üç yılın"], ["neden yaşlılar az uyur", "öne kayar"], ["meyveler neden çürür", "küf"], ["fareler neden peynir sever", "tahılı"], ["kedi neden hediye getirir", "ailesinden"],
    ["kuşlar neden cama çarpar", "yansıyan göğü"], ["karga neden parlak şey sever", "Söylenti"], ["yılan balığı nerede doğar", "Sargasso"], ["su ayısı nedir", "sekiz ayaklı"], ["virüs canlı mı", "sınırında"], ["mr nasıl çalışır", "mıknatıs"], ["topaç neden devrilmez", "ekseninin"], ["tren nasıl döner", "koniktir"], ["baraj nasıl çalışır", "çarkı"], ["çöpler nereye gider", "depolama"], ["su evimize nasıl gelir", "depo"]]) assert.ok(C(k).includes(c), `${k}: ${C(k)}`);
  for (const k of ["baraj neden yıkıldı", "horoz neden ötmedi", "kapı camı neden kırıldı", "buz neden çatladı", "japon turist neden eğildi", "okul zili neden çalmadı", "sabah neden uyanmadı", "gelin neden ağladı", "çocuk neden yalan söyledi", "tren neden raydan çıktı", "kuş cama neden çarptı", "su neden kesildi", "uçak bileti ne kadar", "baba gerçek mi"]) assert.equal(C(k), "", k);
});

test("eskiden nasıl yapıldığı, eşyanın ve hayvanın küçük sırları kendi cevabını bulur; el işi ve kişi hikâyesi cevapsız kalır (67. paket)", () => {
  const C = (k) => soruBilgisi(k)?.cevap || "";
  for (const [k, c] of [["eskiden buz nasıl saklanırdı", "saman"], ["eskiden mektup nasıl giderdi", "tatar"], ["eskiden insanlar nasıl haberleşirdi", "tatar"], ["osmanlıda saat nasıl ölçülürdü", "muvakkithanede"], ["eskiden kışın nasıl ısınılırdı", "mangalla"], ["osmanlıda yangın nasıl söndürülürdü", "Tulumbacılar"], ["eskiden evlere su nasıl gelirdi", "Saka"], ["buzdolabı yokken yemek nasıl saklanırdı", "turşu"], ["eskiden para nasıl saklanırdı", "küpe"], ["osmanlıda okul nasıldı", "amin alayı"], ["eskiden insanlar nasıl uyurdu", "yüklükte"],
    ["denizciler yönü nasıl bulurdu", "kutup yıldızına"], ["piramit taşları nasıl taşındı", "kızaklarla"], ["ilk film nasıl çekildi", "Lumière"], ["neden gemiye kadın adı verilir", "tanrıçaların"], ["neden kalem altıgen", "yuvarlanıp"], ["rögar kapağı neden yuvarlak", "köşesinden"], ["neden kot pantolonda küçük cep var", "köstekli saat"], ["neden pilotlar sakal bırakmaz", "maskesi"], ["neden kar beyazdır", "saydamdır"], ["neden kar sessizdir", "yankı"], ["neden karda ayak izi kalır", "kenetlenir"],
    ["neden ay parlar", "yansıtır"], ["neden dağların tepesi karlı", "altı buçuk"], ["neden tahta çürür", "mantarlar"], ["neden köpük olur", "zarlarının"], ["neden radyo çeker", "anteni"], ["gitar nasıl ses çıkarır", "kapağa"], ["piyano nasıl ses çıkarır", "çekiç"], ["davul nasıl ses çıkarır", "deriyi"], ["neden eşek inatçıdır", "tehlikeyi tartar"], ["neden sinek ellerini ovuşturur", "tadı ayağıyla"], ["radyo neden cızırdar", "anteni"], ["kangurunun cebi neden var", "keseye"], ["neden tavşan kulakları uzun", "radar"], ["neden kaplumbağa yavaş", "Kabuğu"], ["neden gülerken ağlarız", "gözyaşı bezine"],
    ["ışık yılı nedir", "uzaklıktır"], ["meteor nedir", "akkor"], ["ada nasıl oluşur", "yanardağın"]]) assert.ok(C(k).includes(c), `${k}: ${C(k).slice(0, 60)}`);
  for (const k of ["eskiden sabun nasıl yapılırdı", "eskiden ekmek nasıl yapılırdı", "bodruma nasıl gidilir", "korku filmi nasıl çekilir", "gemideki kadın neden ağlıyor", "eski evim nasıl yandı", "eskiden bu kasabada yaşayan adam", "kadın kaptan gemiyi nasıl kurtardı"]) assert.equal(C(k), "", k);
});

test("ilk insanların avı, sessiz film, gıcırdayan diş, fil mezarlığı, kalbin yeri, Ay'daki bayrak kendi cevabını bulur; tek olay hikâyedir (68. paket)", () => {
  for (const [soru, soz] of [["ilk insanlar nasıl avlanırdı", /mızrak/], ["ilk insanlar nasıl konuşurdu", /ses iz bırakmaz/], ["eskiden film nasıl izlenirdi", /1895/], ["sessiz film neden sessiz", /1927/], ["neden uyurken ağzımız açık kalır", /çene kasları gevşer/], ["neden diş gıcırdar", /kasılır/], ["şeker neden karamelleşir", /yüz altmış/], ["fırında kek neden kabarır", /kabartma tozu/],
    ["köpek neden toprağı kazar", /kokusunu aldığı/], ["filler neden mezarlığa gider", /belli bir mezarlığı yoktur/], ["sivrisinek neden vızıldar", /kanattan gelir/], ["kalbimiz neden solda", /ortadadır/], ["ay'da rüzgar var mı", /^Yoktur/], ["ay'da bayrak neden dalgalanır", /çubuk/], ["göl neden kurur", /Giren su/], ["elektrik yokken insanlar gece ne yapardı", /Gün ışığına/],
    ["kediler geceleri ne yapar", /alacakaranlık/], ["salyangoz evinden çıkarsa ne olur", /kabuğuyla doğar/], ["çocuklar neden süt dişi döker", /çenesi küçüktür/], ["neden arı ölür sokunca", /iğnesi/]]) {
    const b = soruBilgisi(soru); assert.match(b?.cevap ?? "", soz, soru); assert.ok(b.cevap.length <= 240 && b.goster.length <= 260, soru);
  }
  for (const soru of ["köpeğim neden ağacı kazıyor", "köpek neden kazandı", "göl neden kurudu", "eski sinemada gece", "fil neden mezarı bekledi", "karamel nasıl yapılır", "kek neden kabarmadı"]) assert.ok(!soruBilgisi(soru)?.cevap, soru);
});

test("metal, uzun gün, beyaz şelale, tuz, pire, çikolata ve devrik sorular cevabını bulur; tek olay ve yapım sorusu dışarıda kalır (68. paket)", () => {
  for (const [konu, bas] of [["Metal neden soğuk", "Aynı odadaki"], ["Ahşap neden sıcak gelir", "Aynı odadaki"], ["Neden yazın günler uzun", "Dünya ekseni"], ["Günler neden uzar", "Dünya ekseni"], ["Şelale neden beyaz görünür", "Su düşerken"], ["Kar neden gıcırdar", "Çizme karın"], ["Denizatı neden dik yüzer", "Denizatının kuyruk"], ["Pire ne kadar zıplar", "Pire iki"], ["Tuz neden bozulmaz", "Tuz bir bitki"], ["Çay neden dibe çöker", "Kuru çay"], ["Çay neden demlenir", "Sıcak su yaprağın"], ["Çikolata köpeğe neden zararlı", "Kakaodaki"], ["İstiridye ne yer", "Ağzını aralayıp"], ["İlk kuş neydi", "Kesin bir ilk"], ["Kaşık neden ters gösterir", "Kaşığın içi"], ["Neden gözlerimiz yaşarır soğan doğrarken", "Kesilen soğandan"], ["Dinozorlar nasıl öldü", "Altmış altı"]]) assert.ok((soruBilgisi(konu)?.cevap || "").startsWith(bas), `${konu}: ${soruBilgisi(konu)?.cevap}`);
  for (const konu of ["Soğuk demir neden kırılır", "Köpeğine çikolata veren çocuk", "Günler kısaldıkça üzülen kadın", "Soğan doğrarken ağlayan adam", "Çay nasıl demlenir", "Balıklar neden öldü"]) assert.ok(!soruBilgisi(konu)?.cevap, `${konu}: ${soruBilgisi(konu)?.cevap}`);
});

test("ağrıyı soran, yalnız o ağrıyı bilen satırdan cevap alır; göğüs, inme ve kol uyuşması 112'yi söyler, \"ayda bir\" takvim ayıdır (68. paketin incelemesi)", () => {
  for (const soru of ["kalp ağrısı solda ise ne yapılır", "kalbimin solunda batma var neden", "göğüs ağrısı neden olur", "kalp neden sıkışır", "kalp krizi nasıl anlaşılır", "inme belirtileri nedir", "sol kol neden uyuşur", "insan neden bayılır"]) {
    const b = soruBilgisi(soru); assert.match(b?.cevap ?? "", /112 aranır/, soru); assert.ok(b.cevap.length <= 240 && b.goster.length <= 260, soru);
  }
  for (const [soru, soz] of [["kalp neden solda", /ortadadır/], ["ayak neden uyuşur", /uzun süre oturulan/], ["dondurma neden başımızı ağrıtır", /damağa/], ["neden ağaçkakan başı ağrımaz", /kafatasının/], ["baş ağrısı neden olur", /zarlar/], ["ayrılınca kalp neden ağrır", /Ayrılınca/], ["ayda hava var mı", /^Yoktur/], ["ayda bir ses duyulur mu", /^Duyulmaz/]]) assert.match(soruBilgisi(soru)?.cevap ?? "", soz, soru);
  for (const soru of ["mide ağrısı neden olur", "kan kusmak neden olur", "ayda bir hava değişimi olur mu", "ayda kaç gün hava açık olur", "ayda iki kez yürüyüş yapmak yeter mi"]) assert.ok(!soruBilgisi(soru)?.cevap, `${soru}: ${soruBilgisi(soru)?.cevap}`);
});

test("organ, diş, tırnak, bayram ve ilkler soruları cevabını bulur; köpeğin dişi, yapay zekâ ve ayrılan sevgililer karışmaz (69. paket)", () => {
  for (const [soru, soz] of [["saç ayda kaç santim uzar", /bir santim/], ["tırnak ayda ne kadar uzar", /üç milimetre/], ["neden rüyaları unuturuz", /yarı kapalı/], ["karaciğer ne işe yarar", /yeniden büyüyebilen/], ["böbrek ne işe yarar", /süzgeçtir/], ["dalak ne işe yarar", /kan hücrelerini/], ["göller neden tuzsuz", /Çıkışı olmayan/], ["yol neden siyah", /zift/], ["gökkuşağı neden yay şeklinde", /aynı açıyla/],
    ["kaç dişimiz var", /otuz iki/], ["insanda kaç litre kan var", /beş litre/], ["zeka nedir", /^Zekâ; öğrenme/], ["yapay zeka nedir", /^Yapay zekâ/], ["stonehenge nedir", /taş halkadır/], ["çin seddi kaç km", /yirmi bir bin/], ["mehter nedir", /çalgı takımıdır/], ["orta çağ nedir", /476/], ["kurtuluş savaşı ne zaman", /19 Mayıs 1919/], ["olimpiyatlar nasıl başladı", /MÖ 776/], ["nevruz nedir", /21 Mart/], ["sevgililer günü nedir", /14 Şubat/]]) {
    const b = soruBilgisi(soru); assert.match(b?.cevap ?? "", soz, soru); assert.ok(b.cevap.length <= 240 && b.goster.length <= 260, soru);
  }
  for (const soru of ["köpeklerin kaç dişi var", "sevgililer neden ayrılır", "babamın evrimi"]) assert.ok(!soruBilgisi(soru)?.cevap, soru);
});

test("inme nasıl sorulursa sorulsun tanınır; soğuktan uyuşma ve düşmeyen ateş kendi cevabını alır (69. paket)", () => {
  for (const soru of ["inme nedir", "inme nasıl anlaşılır", "inme belirtileri", "inme belirtileri nelerdir", "felç belirtileri", "kalp krizi belirtileri nelerdir", "ateş neden düşmez", "yüksek ateş neden olur", "parmaklar neden uyuşur"]) { const b = soruBilgisi(soru); assert.match(b?.cevap ?? "", /112 aranır/, soru); assert.ok(b.cevap.length <= 240 && b.goster.length <= 260, soru); }
  for (const soru of ["soğuktan parmaklar neden uyuşur", "soğukta eller neden uyuşur", "kışın ayaklar neden uyuşur"]) assert.match(soruBilgisi(soru)?.cevap ?? "", /^Vücut önce kalbi/, soru);
  assert.match(soruBilgisi("ateş neden yanar").cevap, /^Alev/);
  for (const soru of ["uçaktan inme nasıl olur", "ateşi düşmeyen çocuk", "aşk belirtileri", "bir kadında inme belirtileri başladı"]) assert.ok(!soruBilgisi(soru)?.cevap, soru);
});

test("göz kırpma, ses, yıldız, iklim ve hayvan soruları cevabını bulur; \"bu kadar\" ve öznesiz \"neden dans ederiz\" de sorudur, tek olay dışarıda kalır (70. paket)", () => {
  for (const [soru, soz] of [["neden gözümüzü kırparız", /yaş yayar/], ["gözler neden kırpılır", /yaş yayar/], ["ergenlikte ses neden değişir", /gırtlak büyür/], ["ay neden hep aynı yüzünü gösterir", /kilitlemiştir/], ["yıldızlar nasıl ölür", /kırmızı deve/], ["güneş ölünce ne olur", /beş milyar/],
    ["jüpiter neden bu kadar büyük", /iki buçuk katı/], ["bluetooth nedir", /radyo dalgasıyla/], ["soğukta telefon neden kapanır", /Isınınca/], ["uykuda neden düşer gibi oluruz", /^Uykuya dalarken/], ["balina neden bu kadar büyük", /ağırlığını taşır/], ["küresel ısınma nedir", /karbondioksit/], ["dünya neden ısınıyor", /karbondioksit/],
    ["deve neden susamaz", /az harcar/], ["devenin hörgücünde ne var", /yağ vardır/], ["timsah neden ağzını açar", /serinler/], ["köprü neden sallanır", /esnek/], ["yılbaşında neden hindi yenir", /Amerika'nın kuşudur/], ["neden bayramda şeker verilir", /pahalıydı/], ["ay neden kırmızı olur", /kızıl ışık/], ["çiğ nasıl oluşur", /buhar/],
    ["kum neden yanmaz", /oksijenle/], ["benzin neden yanar", /buhardır/], ["gaz lambası neden tüter", /Fitil/], ["neden dans ederiz", /ritme/], ["insanlar neden dans eder", /ritme/], ["neden yalan söyleriz", /cezadan/], ["neden spor yapılır", /Kas zorlanınca/], ["arılar neden dans eder", /sekiz çizer/]]) {
    const b = soruBilgisi(soru); assert.match(b?.cevap ?? "", soz, soru); assert.ok(b.cevap.length <= 240 && b.goster.length <= 260, soru);
  }
  assert.match(soruBilgisi("yıldızlar neden göz kırpar").cevap, /titrer/);
  for (const soru of ["yıldız oyuncu neden öldü", "bu kapı neden açılmıyor", "dünya neden değişti", "kedim neden bu kadar uyuyor", "çocuk yatakta neden düştü", "köprü neden sallandı"]) assert.ok(!soruBilgisi(soru)?.cevap, `${soru}: ${soruBilgisi(soru)?.cevap}`);
});

test("beden, araç, ev ve tarih üstüne yirmi beş merak sorusu cevabını bulur; uzay gemisi, anne karnı ve tek olay karışmaz (70. paket)", () => {
  for (const [soru, soz] of [["neden buruşuruz", /esnek lifler/], ["neden çocuklar hızlı büyür", /büyüme hormonu/], ["neden ergenler geç uyur", /Vücut saati|vücut saati/], ["neden tuzlu su susatır", /böbrek/], ["neden aşı oluruz", /savunma hücreleri/], ["neden grip kışın olur", /virüs/], ["neden kuyruk sokumumuz var", /kaynaşmış kemik/],
    ["neden kelebekler renkli", /minik pul/], ["neden sinekler ışığa gider", /sırtını/], ["neden buzullar mavi", /sıkıştıkça/], ["neden günler kısalır", /21 Haziran/], ["neden saatler geri alınır", /2016/], ["neden uzayda ses yok", /hava/], ["neden abs var", /kilitlenirse/], ["neden emniyet kemeri takılır", /arkada da takılır/],
    ["neden trafik ışıkları üç renk", /demir yolundan/], ["neden klavye q", /daktilo/], ["neden cd parlar", /sarmal bir iz/], ["neden internet yavaşlar", /aynı hattı/], ["neden ampul patlar", /ince teli/], ["neden fön makinesi sıcak üfler", /elektrik çarpar/], ["neden tava yapışmaz", /teflon/], ["neden tahta yüzer", /hava boşlukları/],
    ["neden taş batar", /sudan ağırdır/], ["neden piramitler üçgen", /Geniş taban/], ["neden samuraylar kılıç taşır", /rütbesiydi/], ["neden krallar taç takar", /uzaktan seçtiren/], ["neden paranın kenarı tırtıklı", /talaş/]]) {
    const b = soruBilgisi(soru); assert.match(b?.cevap ?? "", soz, soru); assert.ok(b.cevap.length <= 240 && b.goster.length <= 260, soru);
  }
  assert.match(soruBilgisi("bebek anne karnında nasıl büyür").cevap, /^Bebek tek bir hücreden/);
  for (const soru of ["uzay gemisinde neden ses yok", "kral neden tacını attı", "çocuk neden taş attı", "internet neden kesildi"]) assert.ok(!soruBilgisi(soru)?.cevap, `${soru}: ${soruBilgisi(soru)?.cevap}`);
});

test("yapay zekâ, yiyeceklerin kökeni ve beden üstüne yirmi dört merak sorusu cevabını bulur; yakınma ve tek olay karışmaz (71. paket)", () => {
  for (const [soru, soz] of [["yapay zeka insanlığı ele geçirir mi", /kendi isteği yoktur/], ["robotlar duygulanır mı", /öğrenilmiş bir karşılıktır/], ["ay neden düşmez", /hiç yetişemez/], ["güneş kaç derece", /on beş milyon/], ["ışık hızına ulaşmak mümkün mü", /sonsuz enerji/], ["manyetik alan nedir", /görünmez etki/], ["neden saçımız uzar", /küçük bir kökten/], ["sivrisinek neden bazı insanları ısırır", /karbondioksiti/],
    ["yirmilik diş neden çıkar", /diş hekimine/], ["renk körlüğü nedir", /on iki kişide bir/], ["patates nereden geldi", /And Dağları/], ["çikolata nasıl bulundu", /Aztekler/], ["dondurmayı kim icat etti", /tek bir mucidi yoktur/], ["döneri kim buldu", /Mucidi kesin değildir/], ["lokum nasıl ortaya çıktı", /Hacı Bekir/], ["türk kahvesi neden ünlü", /telvesiyle/], ["simit neden yuvarlak", /ortasında hamur kalmadığından/], ["yılan avını nasıl yutar", /alt çenesi/], ["hamam böceği neden ölmez", /susuzluktan ölür/], ["telefon nasıl şarj olur", /lityum/]]) assert.match(soruBilgisi(soru)?.cevap || "", soz, soru);
  for (const konu of ["telefonum şarj olmuyor", "telefon neden şarj olmuyor", "robotlar dünyayı ele geçiriyor", "robot aşık oldu", "robot ağlıyor", "yılan çocuğu yuttu", "saçım neden uzamıyor", "ay neden düşmüş"]) assert.ok(!soruBilgisi(konu)?.cevap, konu);
});

test("\"yapabilir miyiz\" diye soran merak cevabını bulur; aynı işi yapan kahraman ve kişinin sorusu hikâye kalır (72. paket)", () => {
  for (const [soru, soz] of [["uzayda yaşayabilir miyiz", /istasyonunda/], ["mars'a gidebilir miyiz", /yalnız robotlar/], ["bir gün uçabilir miyiz", /kanat giysisiyle/], ["yıldızlara gidebilir miyiz", /binlerce yılda/], ["ölümsüz olabilir miyiz", /denizanası/], ["dünya ne zaman yok olur", /denizler buharlaşacak/], ["rüyalarımızı kontrol edebilir miyiz", /bilinçli rüya/], ["hayvanlarla konuşabilir miyiz", /oyuncağın adını/], ["evrende yalnız mıyız", /^Bilmiyoruz/], ["görünmez olabilir miyiz", /gözden silen giysi yok/], ["ışınlanma mümkün mü", /bilgi gider/], ["okyanusun dibine inebilir miyiz", /1960'ta/], ["güneşe gidebilir miyiz", /ısı kalkanının/], ["ayda ev yapabilir miyiz", /ay toprağıyla/], ["yağmur yağdırabilir miyiz", /bulut tohumlama/], ["düşünceleri okuyabilir miyiz", /kısmen yazıya/], ["zamanda yolculuk yapabilir miyiz", /İleriye mümkündür/], ["ışık hızına ulaşabilir miyiz", /sonsuz enerji/], ["marsta yaşayabilir miyiz", /çok incedir/]]) { assert.match(soruBilgisi(soru)?.cevap || "", soz, soru); assert.ok(soruBilgisi(soru).cevap.length <= 260, soru); }
  for (const konu of ["uzayda yaşayan kedi", "marsa giden çocuk", "hayvanlarla konuşan kız", "görünmez olan çocuk", "ölümsüz kral", "dünyanın sonu", "yağmur yağdıran dede", "evli miyiz", "barışabilir miyiz", "arkadaş kalabilir miyiz", "düşüncelerim neden durmuyor", "elma neden düştü"]) assert.ok(!soruBilgisi(konu)?.cevap, konu);
  assert.doesNotMatch(soruBilgisi("okyanusun dibinde ne var").cevap, /1960/);
});

test("ne olur yazmayan doğa koşulu da sorudur; hayvanlar konuşabilseydi ve kişinin koşulu hikâye kalır (72. paket)", () => {
  for (const [konu, iz] of [["arılar yok olursa", /böceğin/], ["buzullar erirse", /altmış metreden/], ["dünya dönmezse", /savrul/], ["bir gün internet kapanırsa", /yüzlerce kablo/], ["yerçekimi bir dakika dursa", /altmış metre/], ["denizler tatlı olsaydı", /akıntılar zayıflar/], ["zaman dursaydı ne olurdu", /ışık da durur/], ["hayvanlar konuşabilseydi ne olurdu", /arı dansıyla/], ["herkes aynı dili konuşsaydı ne olurdu", /şarkılar, şakalar/], ["insanlar hiç uyumasaydı ne olurdu", /yirmi beş yıla/], ["dünya ters dönseydi ne olurdu", /batıdan doğar/], ["en sadık hayvan", /Haçiko/], ["insan günde kaç kez nefes alır", /yirmi bin/]]) assert.match(soruBilgisi(konu)?.cevap || "", iz, konu);
  for (const konu of ["hayvanlar konuşabilseydi", "zaman dursaydı", "insanlar uçabilseydi", "yaşlı adam ayağa kalkarsa", "köpeğim ölürse", "annem gelirse", "deniz kızı karaya çıkarsa", "ay düşerse", "herkes giderse"]) assert.equal(soruBilgisi(konu), null, konu);
});

test("hangi hayvan, ilk olan ve gerçekte kimdi diye soran merak cevabını bulur; aynı sözle yazılan hikâye hikâye kalır (73. paket)", () => {
  for (const [konu, iz] of [["neden gece araba farları sarı", /kızgın bir tel/], ["arılar ölürse ne olur", /taşıdığı toza/], ["dünya dönmeyi bırakırsa ne olur", /doğuya savrul/], ["dinozorlar tüylü müydü", /torunlarıdır/], ["osmanlıda çocuklar ne oynardı", /çelik çomak/], ["tuz neden önemliydi", /tuzla saklanırdı/], ["yağmur kokusu nereden gelir", /geosmin/], ["hangi hayvan hiç uyumaz", /yarısını uyutup/], ["hangi hayvan hiç su içmez", /kanguru sıçanı/], ["hangi kuş uçamaz", /yetmiş kilometre/], ["en büyük yumurta hangi hayvanın", /yirmi dört tavuk/], ["robin hood gerçek mi", /kanıtlanamadı/], ["dracula gerçekte kimdi", /Vlad/], ["tokalaşmak nereden gelir", /Asur/], ["ilk uçak ne kadar uçtu", /on iki saniye/], ["ilk telefon konuşması neydi", /sizi görmek istiyorum/], ["ilk film neydi", /1888/], ["ilk filmi kim çekti", /1888/], ["ilk otobüs ne zaman", /1662/]]) assert.match(soruBilgisi(konu).cevap, iz, konu);
  for (const konu of ["hiç su içmeyen çocuk", "hiç uyumayan adam", "yağmur kokusunu seven kız", "uçamayan kuşun hikayesi", "robin hood", "dracula", "ilk uçağını kaçıran adam", "osmanlıda oyun oynayan çocuklar", "arabanın farları neden yanmıyor", "en büyük yumurtayı bulan çocuk", "eskiden çocuklar nasıl büyürdü", "en iyi film hangisi"]) assert.ok(!soruBilgisi(konu)?.cevap, konu);
});

test("ilk çizgi film sinemanın ilk filmi değildir, mantar neden ağaç değil, sivrisinek kimi ısırır (73. paket)", () => {
  for (const [k, r] of [["ilk çizgi film neydi", /Émile Cohl/], ["ilk çizgi film ne zaman yapıldı", /Émile Cohl/], ["ilk film ne zaman çekildi", /Lumière|Le Prince/], ["neden mantar bitki değil", /yeşil madde/], ["mantar neden ağaç değil", /yeşil madde/], ["mantar bitki mi", /bitki değildir/],
    ["sivrisinek kimi daha çok ısırır", /soluk veren/], ["sivrisinek kimleri ısırır", /soluk veren/], ["güneş doğmazsa ne olur", /sekiz dakika/]]) assert.match(soruBilgisi(k)?.cevap || "", r, k);
  for (const k of ["kediyi yıkayan kız", "kedi kimi sever", "güneş bir gün doğmadı"]) assert.equal(soruBilgisi(k), null, k);
});

test("uzay sorusunda kahraman boşluğa konmaz, uzayı gökevinin kubbesinde görür (343. deneme)", () => {
  for (const k of ["yıldızlara gidebilir miyiz", "kara delik nedir", "satürnün halkaları neden var"]) {
    const s = soruBilgisi(k);
    assert.match(soruSatiri(s, false, false), /her olayda vardır; uzaydaki şeyi karanlık bir gökevinin kubbesinde görür/, k);
    assert.match(soruGorunumu(s), /gökevinin kubbesinde izler, uzay boşluğuna konmaz/, k);
    assert.doesNotMatch(soruSatiri(s, true, false), /gökevi/, k);
  }
  for (const k of ["gökyüzü neden mavi", "uzayda ağlanır mı", "uzaylı var mı", "ay neden şekil değiştirir"]) assert.doesNotMatch(soruSatiri(soruBilgisi(k), false, false) + soruGorunumu(soruBilgisi(k)), /gökevi/, k);
});

test("kahve ve çay nereden geldi, susuz, telefonsuz, ölümsüz ve uykusuz dünya cevabını alır (73. paket)", () => {
  for (const [k, iz] of [["kahve nereden geldi", /Etiyopya/], ["kahve ilk nerede içildi", /Yemen/], ["çay nereden geldi", /Çin/], ["çay ilk nerede içildi", /Çin/], ["çay nerede yetişir", /Rize/], ["su olmasa ne olur", /yaşam olmazdı/],
    ["telefon olmasaydı ne olurdu", /telgraf/], ["insanlar ölümsüz olsaydı ne olurdu", /milyar/], ["kimse uyumasa ne olur", /Kimse uyumasa/]]) assert.match(soruBilgisi(k)?.cevap || "", iz, k);
  for (const k of ["su olmasa da yaşayan kaktüs", "ölümsüz olan adam", "çay içen dede", "kahve falında çıkan yol", "telefonu olmayan çocuk", "köyde kimse uyumuyor"]) assert.ok(!soruBilgisi(k)?.cevap, k);
  for (const k of ["çay nasıl yapılır", "kahve nasıl yapılır"]) assert.equal(soruBilgisi(k).cevap, "", k);
});

test("genel \"düşer mi\" sorusu cevap alır, düşen ya da kaybolan eşya hikâyesi almaz; timsah gözyaşı insanınki sanılmaz (75. paket)", () => {
  for (const [konu, cevap] of [["asansör düşer mi", /halat/], ["uçak düşer mi", /süzül/], ["yıldırım iki kere düşer mi aynı yere", /defalarca/], ["timsah gözyaşı nedir", /yerken ağlar/], ["neden gökyüzü kırmızı olur akşamları", /uzun yol/], ["köpek ağlar mı", /inler/], ["kuşlar uyur mu uçarken", /yarısı uyur/],
    ["metro neden yer altında", /1863/], ["ördekler neden sıra halinde yürür", /ilk gördüğü/], ["makarna neden şişer", /nişasta/], ["ayna nasıl yapılır", /gümüş/]]) assert.match(soruBilgisi(konu)?.cevap || "", cevap, konu);
  for (const konu of ["telefonu düştü", "cebinden düşen para", "çocuk düşer mi", "dolar düşer mi", "uçak düşüyor", "köpek neden ağlıyor", "ayna neden kırıldı", "mars'ın gökyüzü neden kırmızı"]) assert.ok(!soruBilgisi(konu)?.cevap, konu);
});

test("dünyanın çekirdeği küresel ısınma cevabı almaz, ayın öteki yüzü kayıp eşya sanılmaz; on bir yeni merak (77. paket)", () => {
  for (const [konu, cevap] of [["dünya'nın çekirdeği neden sıcak", /çarpışan kayalardan/], ["dünya neden ısınıyor", /karbondioksit/], ["ay'ın öteki yüzü neden görünmez", /aynı yüzünü/], ["eyfel kulesi yazın neden uzar", /genleşir/], ["pisa kulesi neden yıkılmaz", /tabanının/], ["samuray kılıcı neden eğri", /kille/], ["kargalar insan yüzünü hatırlar mı", /maske/],
    ["istanbul'un altında ne var", /sarnıcı/], ["en derin çukurda ne var", /Mariana/], ["fırtınanın gözünde ne olur", /rüzgâr neredeyse durur/], ["venüs bitkisi sineği nasıl yakalar", /iki kez değerse/], ["klavye neden karışık dizilmiş", /daktilo/], ["kurşun kalemde kurşun var mı", /grafit/], ["internet kabloları denizin altında mı", /bahçe hortumu/]]) assert.match(soruBilgisi(konu)?.cevap || "", cevap, konu);
  for (const konu of ["fırtınanın gözündeki gemi", "istanbul'un altında kaybolan çocuk", "karga ile insan", "eyfel kulesinde evlenme teklifi", "samuray kılıcını gömüyor", "pisa kulesini iten turist", "masadaki elma neden çürük", "öteki çocuk neden ağlıyor"]) assert.ok(!soruBilgisi(konu)?.cevap, konu);
});

test("yirmi yeni merak cevabı; aynı sözlerle kurulan hikâye konusu soru sayılmaz (78. paket)", () => {
  for (const [konu, cevap] of [["yunuslar neden gemileri takip eder", /dalganın içinde/], ["penguenlerin ayakları neden üşümez", /soğuk kanın hemen yanından/], ["trenin kornası geçince neden değişir", /sıkıştırır/], ["denizin dibinde ışık var mı", /kendi ışığını/], ["develer kaç gün susuz yaşar", /su değil yağ/], ["kelebeklerin ömrü kaç gün", /doğru değildir/], ["hortumun içinde ne var", /basıncı düşüktür/],
    ["dağlar büyür mü", /Himalayalar/], ["vebada doktorlar neden gaga takardı", /kokulu otlar/], ["gök gürültüsü neden sonra duyulur", /üç saniyede/], ["gök neden gürler", /elektrik biriktirir/], ["kolezyumda su savaşı yapıldı mı", /su doldurulup/], ["kolezyum ne için yapıldı", /elli bin/], ["telefon ekranı neden kırılır", /esnemez/], ["karanlıkta telefona bakmak zararlı mı", /göz doktoruna/],
    ["arabalar neden dört tekerlekli", /virajda/], ["sivrisinekler olmasa ne olurdu", /sıtma/], ["makarna ilk nerede yapıldı", /dört bin yıllık/], ["ilk dövme ne zaman yapıldı", /Ötzi/], ["ilk fotoğrafı kim çekti", /Niépce/], ["en yalnız ada neresi", /Tristan da Cunha/], ["dünyanın en soğuk köyü", /Oymyakon/]]) assert.match(soruBilgisi(konu)?.cevap || "", cevap, konu);
  for (const konu of ["ekranı kırık telefon", "gece telefona bakan çocuk", "ilk dövmesini yaptıran kız", "ıssız ada", "yunus ile gemi", "hortumun içinde kalan çocuk", "veba doktoru", "denizin dibinde ışık arayan dalgıç", "deve ile yavrusu", "dağ büyüten dev"]) assert.ok(!soruBilgisi(konu)?.cevap, konu);
});

test("on dört yeni doğa cevabı: tavuk, keçi, fil, termit, mantar, kök, bambu, lav, fok (80. paket)", () => {
  for (const [konu, cevap] of [["tavuk neden gıdaklar", /yerini bildirdiği/], ["keçiler neden ağaca çıkar", /argan/], ["filler neden çamura girer", /kalkan olur/], ["fil ne kadar yaşar", /altı takım/], ["kelebek kanadına dokununca ölür mü", /^Ölmez/], ["termit yuvası nasıl serin kalır", /bacalarda döndürür/], ["ağaçlar geceleri ne yapar", /şekeri dallarına/], ["kaktüsün dikenleri ne işe yarar", /değişmiş yapraktır/], ["mantar bitki midir", /hayvana bitkiden/],
    ["kökler suyu nasıl bulur", /nemi sezer/], ["bambu ne kadar hızlı uzar", /doksan santime/], ["lav kaç derece", /bin iki yüz/], ["deprem nasıl ölçülür", /otuz iki kat/], ["foklar karada nasıl nefes alır", /burun deliklerini/], ["zehirli mantar nasıl anlaşılır", /Güvenilir bir ev yöntemi yoktur/]]) assert.match(soruBilgisi(konu)?.cevap || "", cevap, konu);
  for (const konu of ["ağaca çıkan keçi", "gece ağaçların arasında yürüyen kız", "kelebeğin kanadına dokunan çocuk", "fil çamurda oynuyor", "mantar toplayan nine", "lavın üstünde köprü", "bambu ormanında panda", "tavuk neden kaçtı", "ağacın kökünde su bulan adam"]) assert.ok(!soruBilgisi(konu)?.cevap, konu);
});

test("on üç yeni merak cevabı: dağda kaynayan su, zürafanın dili, Kız Kulesi, ilk tren ve yayın (79. paket)", () => {
  for (const [konu, cevap] of [["denizanası nasıl yaşar", /derisinden alır/], ["denizanasının beyni var mı", /sinir ağıyla/], ["zürafanın dili neden mor", /güneş yanığından/], ["koyunlar neden sürüyle gezer", /çok göz/], ["palyaço balığı cinsiyet değiştirir mi", /en büyük erkek/], ["anemon palyaço balığını neden sokmaz", /kaygan katman/], ["arılar nasıl konuşur", /dans ederek/], ["sakız neden erimez", /kauçuğa/],
    ["dağda su neden daha çabuk kaynar", /baskısı azalır/], ["su neden kaynar", /yüz derecede/], ["trafik ışığını kim icat etti", /William Potts/], ["türkiye'ye ilk tren ne zaman geldi", /Aydın'a 1866/], ["türkiye'de ilk televizyon yayını ne zaman", /31 Ocak 1968/], ["boğaz köprüsü ne zaman açıldı", /30 Ekim 1973/], ["kız kulesinin hikayesi nedir", /üzüm sepetinin/], ["efes nasıl yok oldu", /limanını doldurdu/]]) assert.match(soruBilgisi(konu)?.cevap || "", cevap, konu);
  for (const konu of ["kız kulesinde evlenen çift", "boğaz köprüsünde koşan kadın", "ilk filmini çeken kız", "koyun sürüsünü kaybeden çoban", "arılarla konuşan kız", "trafik ışığında bekleyen çocuk", "dağda çay kaynatan çoban", "hangi filmi izleyeyim", "izmir'de tren ne zaman kalkıyor", "köye ilk tren geliyor", "efes'te kaybolan turist"]) assert.ok(!soruBilgisi(konu)?.cevap, konu);
});

test("yirmi yeni merak cevabı: müziğin ürpertisi kuş tüyü, doğum günü pastası düğün cevabı almaz (79. paket)", () => {
  for (const [konu, cevap] of [["yıldızlar gündüz neden görünmez", /gündüz de yerindedir/], ["elektrik yılanı kendini neden çarpmaz", /tam bilinmiyor/], ["karıncalar yağmurda ne yapar", /sal olur/], ["yelkenli rüzgara karşı nasıl gider", /zikzakla/], ["marsta gün batımı ne renk", /mavidir/], ["en yakın yıldız ne kadar uzakta", /sekiz dakikada/], ["yağmur damlası neden yuvarlak", /somuna benzer/],
    ["sarkıt ne kadar sürede oluşur", /yüz yılda/], ["şimşek mi önce gök gürültüsü mü", /aynı anda doğar/], ["müzik neden tüyleri diken diken eder", /ödül bölümünü/], ["zebranın çizgileri ne işe yarar", /at sineği/], ["zaman neden hızlı geçer", /yeni anılarla/], ["istanbul surları nasıl aşıldı", /29 Mayıs/], ["ayasofyanın kubbesi nasıl duruyor", /dört dev kemere/], ["galata kulesinden kim uçtu", /efsane olabilir/],
    ["neden 7 gün var", /Babil/], ["neden 12 ay var", /dolunay/], ["doğum gününde neden pasta kesilir", /Almanya/], ["düğün pastası neden kesilir", /gelinle damat/], ["kırmızı neden durmak demek", /en az dağılan/], ["ilk cep telefonunu kim buldu", /Martin Cooper/], ["şimşek neden çakar", /elektrik biriktirir/], ["yıldız kayması neden gündüz olmaz", /yıldız değildir/]]) assert.match(soruBilgisi(konu)?.cevap || "", cevap, konu);
  for (const konu of ["gündüz yıldızları sayan çocuk", "en yakın yıldıza yolculuk eden astronot", "doğum gününde pastası yere düşen çocuk", "yedi gün yedi gece", "çocuk neden üç gün ağladı", "doğum günümde neden kimse gelmedi", "neden bir ay hasta yattım", "bebek 12 ay sonra yürür mü", "rüzgara karşı nasıl gidilir"]) assert.ok(!soruBilgisi(konu)?.cevap, konu);
});

test("bilgi isteyen konuya yalnız cevabı ve görüntüsü bilinen sorular verilir; hikâye ve bilinmeyen konu dokunulmadan kalır (80. paket)", () => {
  const hepsi = bilgiSorulari("bunu biliyor muydunuz");
  assert.ok(hepsi.length > 150 && new Set(hepsi).size === hepsi.length);
  for (const k of hepsi) { const s = soruBilgisi(k); assert.ok(s?.cevap && s.goster && yalnizSoru(k), k); }
  for (const [k, ilk] of [["hayvanlar hakkında ilginç bir bilgi", /./], ["bilinmeyen bir uzay gerçeği", /ay|güneş|yıldız|uzay|astronot|mars|satürn|dünya|uydu|gökyüzü|roket|kutup/i], ["insan vücudu hakkında şaşırtıcı bilgiler", /./], ["Köpekler hakkında ilginç bilgiler", /^Köpek(?:ler)? /], ["osmanlı tarihi hakkında ilginç bilgiler", /^Osmanlı/], ["istanbul hakkında bilinmeyenler", /^İstanbul/], ["ay hakkında ilginç bilgiler", /^Ay(?:da)? /], ["kimsenin bilmediği bir bilgi", /./]])
    { const l = bilgiSorulari(k); assert.ok(l.length && l.every((x) => ilk.test(x)), `${k}: ${l.slice(0, 5)}`); }
  for (const k of ["bilinmeyen gezegen", "bilinmeyen kadın", "acı gerçekler", "bilgi yarışması", "bilge adam", "japonya hakkında ilginç bilgiler", "gerçek dost", "ilginç hayvanlar", "bir bilgi", "biliyor musun anne seni özledim", "kediler neden mırlar"]) assert.deepEqual(bilgiSorulari(k), [], k);
  for (const k of ["gerçek bir kahramanlık hikayesi", "tarihten ibretlik bir olay", "yaşanmış bir olay anlat", "gerçek hayattan alınmış bir hikâye", "tarihi bir olay"]) assert.ok(olayIstegi(k), k);
  for (const k of ["gerçek aşk hikayesi", "tarihi bir hikaye", "kahramanlık hikayesi", "gerçek", "olay yeri", "yaşanmış korku hikayesi", "gerçek dostluk hikayesi"]) assert.ok(!olayIstegi(k), k);
});

test("'neden ... ama ...' diye yazılan soru tanınır, sorulan ilk yarıdır; istek sözü ve kişinin hâli soru sayılmaz; 'anlatılır' diye özetlenen soru olay sayılmaz (370. deneme)", () => {
  for (const [konu, cevap] of [["penguen neden uçamaz ama denizde uçar gibi yüzer", /yüzgece dönüşmüştür/], ["deve kuşu neden uçamaz ama çok hızlı koşar", /yüz kilodan ağır/], ["Deniz suyu neden tuzlu ama nehir tatlı?", /tuz denizde kalır/], ["balina neden nefes alır ama balık almaz", /ciğeriyle solur/]]) { assert.match(soruBilgisi(konu)?.cevap || "", cevap, konu); assert.ok(yalnizSoru(konu), konu); }
  for (const konu of ["annem neden üzgün ama gülümsüyor", "adam neden ağlar ama susar", "fakir ama gururlu balıkçı"]) assert.ok(!soruBilgisi(konu)?.cevap, konu);
  assert.ok(!yalnizSoru("gökyüzü neden mavi ama çizgi film olsun"));
  const PENGUEN = "penguen neden uçamaz";
  assert.ok(soruFilmi(PENGUEN, { olaylar: ["Penguenin neden uçamadığı anlatılır.", "Penguenin denizde uçuyormuş gibi yüzdüğü gösterilir."] }));
  assert.equal(soruFilmi(PENGUEN, { olaylar: ["Penguen buzdan atlar.", "Penguen balık yakalar."] }), null);
});

test("balina ve yunusun uykusu, deniz kaplumbağasının soluğu, kelebeğin tozu ve ayçiçeğinin yönü doğru cevaplanır; adaş konu almaz (83. paket)", () => {
  for (const [konu, cevap] of [["yunuslar uyur mu", /yalnız yarısını uyutur/], ["balinalar nasıl uyur", /suda dik durup/], ["kaplumbağalar su altında nasıl nefes alır", /ciğeriyle solur/], ["kelebeğin kanadındaki toz nedir", /minik pullardır/], ["ayçiçeği neden güneşe döner", /olgunlaşınca hep doğuya/],
    ["kaplumbağa neden yavaş", /ağır zırhı/], ["kelebek neden renkli", /ışığı kırıp/]]) assert.match(soruBilgisi(konu)?.cevap || "", cevap, konu);
  for (const konu of ["yunus emre nasıl uyudu", "yunus uyuyan kardeşini uyandırıyor"]) assert.ok(!/yarısını uyutur/.test(soruBilgisi(konu)?.cevap || ""), konu);
});

test("84. paket: buluş ve ilk olan şey kendi gerçek tarihini anlatır, hikâye konusu hikâye kalır", () => {
  for (const [konu, soz] of [
    ["ilk cep telefonu", /1973/], ["cep telefonunu kim icat etti", /1973/], ["aya ilk ayak basan adam", /Armstrong/], ["uzaya ilk kim gitti", /Gagarin/], ["uzaya giden ilk insan", /Gagarin/], ["uzaydaki ilk köpek", /Laika/], ["ilk video oyunu", /Higinbotham/],
    ["ilk e-posta", /Tomlinson/], ["ilk araba yolculuğu", /Bertha/], ["müziğin doğuşu", /flüt/], ["haritanın tarihi", /Babil/], ["asansörün icadı", /Otis/], ["ekmeğin tarihi", /Ürdün/], ["ipeğin keşfi", /koza/], ["iğnenin icadı", /kemik/], ["firavunun laneti", /sivrisinek/],
    ["tutankamon'un mezarı", /Carter/], ["mağaradaki ilk resim", /Endonezya/], ["ilk film", /1888/], ["sinemanın doğuşu", /Lumière/], ["rubik küpünün icadı", /1974/], ["ehliyetin icadı", /Karl Benz/], ["ilk üniversite", /Fas/], ["alfabenin icadı", /öküz başı/], ["ilk çiftçi", /Karacadağ/], ["köpeğin evcilleştirilmesi", /kurt/], ["ilk selfie", /1839/], ["ilk sms", /Mutlu Noeller/], ["everest'in zirvesine ilk çıkan insan", /Tenzing/], ["itfaiyenin tarihi", /tulumba/], ["everest'e ilk kim çıktı", /Tenzing/], ["everest'e ilk tırmanan adam", /Tenzing/],
    ["ilk trafik cezası", /bisiklet/], ["ilk çizgi film", /Cohl/], ["ilk türk kadın doktor", /Safiye Ali/], ["simidin tarihi", /1593/], ["ilk kahvehane", /Tahtakale/],
    // Cevabı soru biçiminde yazılı olan konu o soruya çevrilir.
    ["çikolatanın tarihi", /Maya/], ["dondurmanın icadı", /Dondurma/], ["futbolun tarihi", /Topa ayakla/], ["aşının bulunması", /Jenner/], ["barutun icadı", /800/], ["saatin icadı", /Huygens/], ["kahve tarihi", /Yemen/], ["satranç tarihi", /Hindistan/], ["topuklu ayakkabının tarihi", /İranlı askerler/],
  ]) {
    const s = soruBilgisi(konu);
    assert.match(s?.cevap || "", soz, konu);
    assert.ok(s.bulus && s.goster, konu);
  }
  // İki adlı şeyde cevap önündeki ada değil şeyin kendisine bakar: "çay poşeti" çayı, "yazı makinesi" yazıyı anlatıyordu.
  for (const [konu, soz] of [
    ["çay poşetinin icadı", /Sullivan/], ["tekerlekli sandalyenin icadı", /Farffler/], ["braille alfabesinin icadı", /altı nokta/], ["yazı makinesini kim icat etti", /Turri/], ["kağıt paranın icadı", /Marco Polo/], ["kahve makinesinin icadı", /Melitta/], ["patates cipsini kim buldu", /Crum/],
    ["çamaşır makinesinin icadı", /çamaşır/], ["diş fırçasının icadı", /domuz/], ["sıfır rakamını kim buldu", /Brahmagupta/], ["kot pantolonu kim icat etti", /Strauss/], ["telefonu ilk kim icat etti", /Bell/],
  ]) assert.match(soruBilgisi(konu)?.cevap || "", soz, konu);
  for (const konu of ["tren istasyonunun tarihi", "çay bahçesinin tarihi", "uçak biletinin tarihi", "türk alfabesini kim buldu", "ilk aşk", "ilk kar", "ilk kahve", "ilk dondurma", "ilk robotum", "ilk bisikletim", "ilk öğretmenim", "ilk uçak yolculuğum", "ilk kitap fuarı",
    "annemin tarihi", "köyün tarihi", "hazinenin keşfi", "bir köpeğin keşfi", "doğum tarihi", "aşk tarihi", "mumyanın uyanışı", "güneşin doğuşu", "çocuğun doğuşu", "ilk okul günü", "ilk cep telefonunu alan çocuk", "robotun ilk gözyaşı", "aya bakan kız", "atın gözyaşı", "köpeğin tarihi eser bulması", "itfaiyeci kedi", "müzede bir gece", "ilk ders", "kaykay yapan dede", "everest'e tırmanan adam", "everest'e çıkan dede", "bankada bekleyen adam"]) assert.equal(soruBilgisi(konu), null, konu);
  assert.equal(soruBilgisi("ampulü ilk kim buldu").kim, true);
});

test("85. paket: ilk yerli otomobil, ilk Türk filmi, zımba ve mikrofon kendi tarihini anlatır", () => {
  for (const [konu, soz] of [["ilk türk otomobili", /Eskişehir/], ["devrim arabası", /benzini/], ["ilk türk filmi", /Uzkınay/], ["zımbanın icadı", /McGill/], ["mikrofonu kim buldu", /Hughes/], ["ilk mektup pulu", /1840/], ["elektrik hiç bulunmasaydı", /^Elektrik birden gitse/]]) assert.match(soruBilgisi(konu)?.cevap || "", soz, konu);
  for (const konu of ["devrim", "ilk arabam", "mikrofondan korkan çocuk", "zımbayla oynayan kedi", "ilk filmi çeken kız"]) assert.equal(soruBilgisi(konu), null, konu);
});

test("85. paket: buluş filminin sözleri bulunan şeyi adıyla anar (378. deneme, çay poşeti)", () => {
  const ad = (konu, ...soz) => anilmayanBulus(konu, soruFilmi(konu), soz);
  for (const [konu, soz] of [["çay poşetinin icadı", "Küçük ipek kese doğrudan sıcak suya atıldı."], ["ilk cep telefonu", "Adam sokakta rakibini aradı."], ["ateşin bulunuşu", "Kıvılcım kuru otu tutuşturdu."]]) assert.ok(ad(konu, soz), konu);
  for (const [konu, soz] of [["çay poşetinin icadı", "Çay poşeti bu yanlışlıktan doğdu."], ["ilk cep telefonu", "İlk cep telefonu bir kilodan ağırdı."], ["ekmeğin tarihi", "Ekmek tarımdan önce vardı."], ["çayın keşfi", "Çay yaprağı suya düştü."], ["telefonu kim buldu", "Ses tele geçti."], ["gökyüzü neden mavi", "Işık saçılır."], ["ilk aşk", "Kız bekledi."]]) assert.equal(ad(konu, soz), "", konu);
  assert.match(soruSatiri(soruBilgisi("çay poşetinin icadı")), /herkesin bildiği adıyla anar/);
});

test("85. paket: cevabı bilinen filmin son sözü cevaptan bir şey söyler (379. deneme, ilk cep telefonu)", () => {
  const son = (konu, soz) => cevapsizSon(soruBilgisi(konu), ["Bir söz.", "Bir soru?", soz]);
  assert.ok(son("ilk cep telefonu", "O devasa cihazla aslında sadece bir ses iletmişti."));
  for (const [konu, soz] of [["ilk cep telefonu", "Aradığı kişi rakip şirketteki meslektaşıydı."], ["saat nasıl çalışır", "Zamanı hareket ettiren güç, gerilen yayın serbest kalmasıdır."], ["balina neden bu kadar büyük", "Su, bu devasa bedeni taşıyan tek güçtür."], ["penguen neden uçamaz ama denizde uçar gibi yüzer", "Aslında kanatları okyanusun derinliklerinde uçuyor."], ["Yağmurda dans eden kız", "Kız eve döndü."]]) assert.equal(son(konu, soz), "", konu);
});
