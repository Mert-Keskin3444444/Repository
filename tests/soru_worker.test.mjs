// Bilgi sorusu konular: "gökyüzü neden mavi" filmi cevabı uydurmaz, ders kitabındaki sebebi anlatır (video/telegram/soru.js).
import assert from "node:assert/strict";
import { readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { pathToFileURL } from "node:url";
import { basligiUydur, soruBasligi, SORU_FINALI, soruBasamak, soruBilgisi, soruFilmi, soruGorunumu, soruHakemi, soruSatiri, yalnizSoru } from "../video/telegram/soru.js";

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
  for (const konu of ["saat nasıl çalışır", "karga nasıl ceviz kırar", "su neden buharlaşır"]) assert.equal(soruBilgisi(konu)?.cevap, "", konu);
  assert.match(soruSatiri(soruBilgisi("saat nasıl çalışır")), /ders kitaplarında yazan sebeptir; kesin bilinmiyorsa öyle söylenir/);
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
