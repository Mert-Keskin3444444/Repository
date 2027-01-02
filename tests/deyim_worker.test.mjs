import { soyutSatiri, soyutlar } from "../video/telegram/deyim.js";
import { soruFilmi } from "../video/telegram/soru.js";
import assert from "node:assert/strict";
import test from "node:test";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { readFileSync, rmSync, writeFileSync } from "node:fs";
import { deyimGoruntu, deyimler, deyimSatiri, deyimsiz, kansizTer } from "../video/telegram/deyim.js";
import { yontemBilgisi } from "../video/telegram/yontem.js";

const KAYNAK = new URL("../video/telegram/cloudflare_worker.js", import.meta.url);
const kopya = join(tmpdir(), `deyim_worker_${process.pid}.mjs`); // botun kafesinde tests/ klasörüne yazılamaz
writeFileSync(kopya, readFileSync(KAYNAK, "utf8").replace(/from "\.\//g, `from "${new URL("./", KAYNAK).href}`) + "\nexport { goruntuIstegi, hikayeIstegi, hayvanSatiri, TARZLAR };\n");
const { goruntuIstegi, hikayeIstegi, hayvanSatiri, TARZLAR } = await import(pathToFileURL(kopya).href).finally(() => rmSync(kopya, { force: true }));

test("deyim anlamıyla anlatılır, hayvanı ve eşyası konu sayılmaz", () => {
  const anlam = (x) => deyimler(x).map((y) => y.anlam).join(" / ");
  for (const [konu, a] of [["Timsah gözyaşları döken politikacı", /yalandan ağlamak/], ["Babasını dört gözle bekleyen kız", /sabırsızlıkla/], ["Yılan hikâyesine dönen dava", /bitmeyen/], ["Köyü burnunda tüten gurbetçi", /özlenmek/], ["Saçını süpürge eden anne", /çalışmak/],
    ["Günah keçisi ilan edilen çırak", /suçlanan/], ["Damlaya damlaya göl olur", /birikim/], ["Terzi kendi söküğünü dikemez", /kendine/], ["Kabak yine onun başına patladı", /suç/], ["Atı alan Üsküdar'ı geçti", /fırsat/], ["Ailenin kara koyunu eve dönüyor", /ayrı düşen/], ["Akrep burcu falcı", /burcu/], ["İki gözü iki çeşme gelin", /ağlayan/]]) assert.match(anlam(konu), a, konu);
  // Gerçek anlamıyla söylenen söz deyim değildir.
  for (const x of ["Gözünden yaş düşen kız", "Ateş püsküren ejderha", "Damdan düşen çocuk", "Kutup buzları eriyor", "Kulağı küpeli korsan", "Sahile vuran balık", "Kanadı kırılan kuş", "Çekirdekten yetişen avokado ağacı", "Göz boyası süren kız", "Kimsede diş bile kalmadı", "Beyaz yakalı gömlek giyen garson", "Yer yarıldı, araba çukura düştü", "Timsahlar gölde yüzüyor", "Yılan yumurtadan çıkıyor", "Eli uzunca bir adam", "Kurt sürüsü köye iniyor"]) assert.deepEqual(deyimler(x), [], x);
  // Denetimin karşı örnekleri (960): aynı söz, gerçek iş.
  for (const x of ["Yavru ejderha ateş püskürmeyi öğrenir", "Ateş püsküren küçük ejderha", "Ejderha köye ateş püskürür", "Ateş püsküren robot", "Ateş püskürten cambaz", "Sirkte ateş püsküren adam", "At gözlüğü takan fayton atı", "Atlara neden at gözlüğü takılır?", "Bülbül gibi öten oyuncak kuş", "Tilki gibi giyinen çocuk", "Kaplumbağa gibi kabuğu olan robot", "Beyaz yakalı siyah önlüklü öğrenci", "Mavi yakalı köpek", "Balıkçı sazan gibi atlayan balığı yakalar",
    "Kuzu gibi meleyen çocuk", "Tüyleri diken diken olan kedi", "Aslan payını sırtlana kaptırıyor", "Burnu havada koklayan köpek", "Yerin dibine giren madenci", "Kolu kanadı kırılan martı"]) assert.deepEqual(deyimler(x), [], x);
  for (const x of ["Ateş püsküren müdür", "At gözlüğü takan patron", "Tilki gibi kurnaz tüccar", "Mavi yakalı işçi grevde", "Beyaz yakalı bir çalışan köye dönüyor", "Kaplumbağa gibi yavaş garson", "Yerin dibine giren damat", "Bülbül gibi konuşan hırsız"]) assert.equal(deyimler(x).length, 1, x);
  assert.equal(deyimsiz("Timsah gözyaşları döken politikacı").trim(), "döken politikacı");
  assert.equal(deyimsiz("Yaşlı balıkçı ağını çeker"), "Yaşlı balıkçı ağını çeker");
  for (const x of ["Timsah gözyaşları döken politikacı", "Akrep burcu falcı", "Ailenin kara koyunu eve dönüyor", "Bir taşla iki kuş vuran esnaf", "Kurt gibi acıkan çocuk"]) assert.equal(hayvanSatiri(x), "", x);
  assert.match(hayvanSatiri("Timsahtan kaçan balıkçı"), /crocodile/);
  assert.match(yontemBilgisi("Yılan hikâyesine dönen dava"), /yüksek kürsüde hâkim/);
  assert.ok(yontemBilgisi("Yılan çölde ilerliyor"));
});

test("iki yazar da deyimin anlamını alır; deyimsiz konuda istek uzamaz", () => {
  const konu = "Timsah gözyaşları döken politikacı", hikaye = { kurgu: { kahraman: "Politikacı" }, sahneler: Array(3).fill({ olay: "Politikacı mendille gözünü siler.", seslendirme: "Gözünde tek damla yaş yoktu!" }) };
  assert.match(hikayeIstegi(konu, TARZLAR.duygu, { sahne: 3 }, [], ""), /"Timsah gözyaşları" kalıp sözdür, anlamı: üzülmediği hâlde yalandan ağlamak/);
  assert.match(goruntuIstegi(konu, hikaye, TARZLAR.duygu, { sahne: 3 }), /"Timsah gözyaşları" kalıp sözdür \(üzülmediği hâlde yalandan ağlamak\): sözün kendi hayvanı/);
  // Bilgi sorusunda sözün kendisi sorulur, görüntü yazarına da deyim satırı gitmez.
  assert.doesNotMatch(goruntuIstegi("Atlara neden at gözlüğü takılır?", hikaye, TARZLAR.duygu, { sahne: 3 }), /sözün kendi hayvanı/);
  // Deyimin anlamı soruluyorsa cevap deyimin anlamıdır ("Gözyaşı gözü yıkar" değil).
  assert.equal(soruFilmi("Timsah gözyaşları nedir", null), null); assert.ok(soruFilmi("Gözyaşı neden tuzlu", null));
  assert.equal(deyimSatiri("Yaşlı balıkçı ağını çeker") + deyimGoruntu("Yaşlı balıkçı ağını çeker"), "");
  assert.ok(deyimSatiri("Dut yemiş bülbül gibi susan, iki gözü iki çeşme, burnu havada gelin").length < 620);
  assert.equal(kansizTer({ sahneler: [{ olay: "Adam düğümleri kan ter içinde çözer.", seslendirme: "Kan ter içinde kaldı!" }, { olay: "Kan ter içinde koşar." }] }).sahneler.map((x) => x.olay + (x.seslendirme || "")).join("|"), "Adam düğümleri ter içinde çözer.Kan ter içinde kaldı!|Ter içinde koşar.");
});

test("konu yalnız bir duygunun adıysa gözle görülen bir işe çevrilir", () => {
  const ilk = (d) => d[0];
  for (const [k, iz] of [["aşk", /yapılan işten/], ["Yalnızlık", /boş duran ikinci/], ["bir ihanet hikâyesi", /güvenilen kişinin/], ["gerçek dostluk", /geri döner/], ["anne sevgisi", /bir emekle/], ["Umut üzerine kısa film", /bir kez daha/], ["ölüm", /ölen gösterilmez/], ["zaman", /aynı açıdan/]]) assert.match(soyutSatiri(k, ilk), iz, k);
  assert.match(soyutSatiri("ihanet ve intikam", ilk), /güvenilen kişinin.*elindekini bırakır/);
  for (const k of ["aşk mektubu bulan postacı", "ölüm vadisi", "zaman makinesi", "sır tutan papağan", "barış isimli çocuk", "korku filmi izleyen çocuk", "adalet sarayı", "sabır taşı", "hırsız", "özgürlük heykeli", "bir adam", "güvercin", "güvenlik görevlisi", "", undefined]) { assert.deepEqual(soyutlar(k), [], k); assert.equal(soyutSatiri(k), "", k); }
  // Her işin üç örneği vardır, tırnak ve ünlü kapanış yoktur.
  assert.match(hikayeIstegi("yalnızlık", TARZLAR.duygu, { sahne: 3 }), /Konu yalnız bir duygunun ya da kavramın adıdır/);
  assert.doesNotMatch(hikayeIstegi("Yaşlı balıkçı ağını çeker", TARZLAR.duygu, { sahne: 3 }), /duygunun ya da kavramın adıdır/);
});

test("kavramla yazılan konu da gözle görülen bir işe çevrilir; sahibi yazılan duyguda o kişi kalır", () => {
  const ilk = (d) => d[0];
  for (const [k, iz] of [["Gurbet", /evden bir şey gelir/], ["alın teri", /işin büyümesinden/], ["öfke", /kimseye vurulmaz/], ["Komşuluk", /boş dönmez/], ["hayatın anlamı", /sözle sorulmaz/], ["ilham veren bir başarı hikayesi", /üçüncüde/], ["savaş ve barış", /silah ve yara yoktur/], ["Zenginlik ve fakirlik", /eksiği azı olan.*onurlu/], ["Çocuklar için paylaşmanın önemi", /karşılık beklemeden/], ["zamanın değeri", /aynı açıdan/], ["sevginin gücü", /bir emekle/], ["büyüklere saygı", /yer açmaktan/], ["akran zorbalığı", /vurarak gösterilmez/], ["hüzünlü bir aşk hikayesi", /yapılan işten/], ["baba özlemi", /gidenin eşyasına/]]) assert.match(soyutSatiri(k, ilk), iz, k);
  for (const k of ["Yaşlı adamın yalnızlığı", "askerin özlemi", "Bir babanın fedakarlığı", "balıkçının umudu", "Yaşlı bir annenin sabrı"]) assert.match(soyutSatiri(k, ilk), /^Konu bir kişinin duygusudur: o kişi her sahnede kahramandır/, k);
  for (const k of ["emekli", "huzurevi", "Şükrü", "Yasin", "emanetçi", "meraklı kedi", "hayat kurtaran itfaiyeci", "aile fotoğrafı", "okul servisi", "evlilik teklifi", "savaş", "savaş pilotu", "denizin öfkesi", "dağın sessizliği", "fırtınanın gücü", "kadının kedisi", "temizlik işçisi", "trafik polisi", "iyi", "komik"]) assert.deepEqual(soyutlar(k), [], k);
});

test("kişinin huyu ya da hâli olan konu somut işe çevrilir: bencil kral, annesini özleyen kız, bir baba ve kızı; eşya, yer ve başka iş anlatan konu çevrilmez (45. paket)", () => {
  const ilk = (d) => d[0];
  for (const [k, iz] of [["Bencil kral", /kendine ayırır/], ["Annesini özleyen kız", /gidenin eşyasına/], ["Yalnız yaşayan yaşlı adam", /boş duran ikinci/], ["Umudunu kaybetmeyen çiftçi", /bir kez daha yapmaktır/], ["Cesur küçük kız", /önce el titrer/],
    ["Pes etmeyen genç", /üçüncüde/], ["Hayalleri olan kız", /sıradan eşyayla/], ["Köydeki cimri adam", /daha büyüğünü öder/], ["Mucize bekleyen aile", /emeğin sonunda/]]) assert.match(soyutSatiri(k, ilk), new RegExp(`^Konu bir kişinin huyu ya da hâlidir.*${iz.source}`), k);
  assert.match(soyutSatiri("Bir baba ve kızı", ilk), /^Konu iki yakının bağıdır: ikisi de filmdedir/);
  assert.match(soyutSatiri("Zor bir karar", ilk), /iki eşyanın arasında/); assert.match(soyutSatiri("Platonik aşk", ilk), /yapılan işten/);
  for (const k of ["Terk edilmiş ev", "Yalnız ağaç", "Yalnız kurt", "Cesur kız ejderhayla savaşır", "Meraklı çocuk ve kutu", "inatçı keçi", "Bir baba ve kızı balık tutuyor", "Seçim sandığı", "Karar veren hâkim"]) assert.deepEqual(soyutlar(k), [], k);
});

test("tek sözcüklük kavram ve tek bir şeyin adı olan konu da somut işe çevrilir: sadakat, zafer, deniz, anne, kedi; aynı sözcüğün başka anlamı çevrilmez (57. paket)", () => {
  const ilk = (d) => d[0];
  for (const [k, iz] of [["Sadakat", /yerinde kalandan/], ["şüphe", /uzaktan yanlış görülmesinden/], ["Zafer", /silah yoktur/], ["yenilgi", /bitişten sonra/], ["esaret", /yara gösterilmez/], ["Açlık", /sofrasını açar/], ["hastalık", /ölüm gösterilmez/], ["şans", /beklenmedik bir iyiliğe/], ["son şans", /beklenmedik bir iyiliğe/], ["Hatıralar", /yeni birinin eline/], ["sonsuzluk", /bir elden ötekine/], ["suç ve ceza", /kendi ayağıyla gelir/], ["rekabet", /ikisi de filmdedir/], ["aklın gücü", /küçük bir eşyayla/], ["çocuğun korkusu", /yanlış anlaşılır/], ["adamın şansı", /beklenmedik bir iyiliğe/], ["su israfı", /durdurulmasından/], ["kayıp acısı", /ölen gösterilmez/], ["geçmiş olsun", /yatak başındaki/]])
    assert.match(soyutSatiri(k, ilk), new RegExp(`^Konu (?:yalnız bir duygunun|bir kişinin duygusudur).*${iz.source}`), k);
  for (const [k, iz] of [["deniz", /kıyıda kalan/], ["Anne", /çocuğu görmezken/], ["komik kedi", /ısrarla gösterir/], ["ilk kar", /ayak izi kalır/], ["suyun önemi", /olmadığı yere/], ["Uçak", /Kaza gösterilmez/], ["yaz", /gölge ve su/], ["bir at", /inadıyla/], ["karanlık", /küçük tek ışık/], ["ışık", /unutulanı/], ["para", /yazı ve yüz gösterilmez/], ["yarış", /geride kalanın/]]) {
    const s = soyutSatiri(k, ilk);
    assert.match(s, new RegExp(`^Konu tek bir şeyin ya da kişinin adıdır.*${iz.source}`), k); assert.doesNotMatch(s, /sözlerde geçmez/, k);
  }
  for (const k of ["bana bir hikaye yaz", "video at", "dev balık", "büyük köpek", "deniz ve özgürlük", "annesi", "denizci", "karlı yol", "suçlu", "güçlü adam", "yaşlı adamın evi", "kapıcı", "atlet", "gülen adam", "paralı asker", "savaş", "fırtınanın gücü", "kral"]) assert.deepEqual(soyutlar(k), [], k);
  // Hayvan belgeselinde insan yoktur; rahatlatan videoda olay örgüsü yoktur.
  assert.match(hikayeIstegi("kedi", TARZLAR.duygu, { sahne: 3 }), /Konu tek bir şeyin/);
  for (const t of ["doga", "asmr"]) assert.doesNotMatch(hikayeIstegi("kedi", TARZLAR[t], { sahne: 3 }), /Konu tek bir şeyin/, t);
});

test("yalnız iki ad söyleyen konuda ikisi de olayın içindedir: adam ve köpeği, kedi ve fare, ateş ve su, iki kardeş; işi yazılan konuya karışılmaz (57. paket)", () => {
  const ilk = (d) => d[0];
  for (const [k, iz] of [["Adam ve köpeği", /gerçek boyundadır/], ["kız ve kurt", /sarılınmaz/], ["yaşlı balıkçı ile martı", /gerçek boyundadır/], ["kedi ve fare", /Boyları arasındaki oran/], ["iki kedi", /Boyları arasındaki oran/], ["çocuk ve ağaç", /Doğa konuşmaz/], ["yaşlı adam ve deniz", /Doğa konuşmaz/], ["Ateş ve su", /tek bir insan vardır/], ["iki kardeş", /birlikte yaparlar/], ["yeni evli çift", /birlikte yaparlar/], ["anne kız", /birlikte yaparlar/], ["komşular", /birlikte yaparlar/]]) {
    const s = soyutSatiri(k, ilk);
    assert.match(s, new RegExp(`^Konu yalnız adları söylüyor.*${iz.source}`), k); assert.ok(s.length < 620, `${k}: ${s.length}`);
  }
  for (const k of ["Adam köpeğini arıyor", "kız ve atı yarışı kazanıyor", "iki kardeş küsüyor", "deniz ve özgürlük", "çocuk ve kutu", "iki ekmek", "anne sütü", "mahalle bakkalı", "ateş ve su arasında kalan kız", "iki adam dövüşüyor"]) assert.deepEqual(soyutlar(k), [], k);
  assert.match(soyutSatiri("Bir baba ve kızı", ilk), /^Konu iki yakının bağıdır/);
});

test("gündelik konuda geçen deyim anlamıyla okunur, sözün eşyası ve hareketi kareye girmez (59. paket)", () => {
  for (const [konu, anlam] of [
    ["kelle koltukta gezen asker", "ölümü göze"], ["mum gibi eriyen hasta", "zayıflamak"], ["kafayı yiyen profesör", "tuhaf davranmak"], ["dilini yutan adam", "konuşamamak"], ["çam deviren misafir", "sözle birini kırmak"],
    ["arkasından kuyu kazan iş arkadaşı", "gizlice kötülük"], ["bulutların üstünde gezen aşık", "mutluluktan"], ["dağları deviren anne", "üstesinden gelmek"], ["başından kaynar sular dökülen kadın", "sarsılmak"], ["kalbini kıran sevgili", "çok üzmek"],
    ["ocağına düşen adam", "yardım istemek"], ["ağzını bıçak açmayan baba", "hiç konuşmamak"], ["hapı yutan adam", "kötü duruma"],
  ]) assert.ok(deyimler(konu)[0]?.anlam.includes(anlam), konu);
  // Söz gerçek anlamıyla söylenmiş.
  for (const konu of ["baltayla çam deviren oduncu", "nehirde akıntıya kürek çeken kanocu", "ilacını alırken yanlış hapı yutan hasta", "bulutların üstünde yürüyen kız", "rüyasında bulutların üstünde gezen çocuk", "yüzüne gözüne çikolata bulaştıran çocuk", "okçunun elindeki ok yaydan çıkıyor", "oyuncağının kalbi kırılan çocuk"]) assert.deepEqual(deyimler(konu), [], konu);
});

test("kahramanı eşya olan kısa konuda yazardan kişi istenmez, eşyanın kendisi istenir (349. deneme)", () => {
  const y = hikayeIstegi("uykusu kaçan ay", TARZLAR.sinematik, { sahne: 3 }, [], "");
  assert.match(y, /kahramanı konudaki ay KENDİSİDİR/);
  assert.match(y, /gözleri yarı kapalı/); // deyim sayılan "uykusu kaçan" ayın kendi satırını gizlemez
  assert.doesNotMatch(y, /kahramanın yaşı ve mesleği/);
  assert.match(hikayeIstegi("uykusu kaçan ay", null, { sahne: 3 }, [], ""), /"pixar" seçilir/);
  // Kahramanı hayvan olan kısa konuda yaş ve meslek değil, tür ve huy istenir.
  for (const x of ["aslan ceylanı kovalıyor", "yavru fil annesini arıyor", "sadık köpek", "balık akvaryumdan kaçıyor", "İki köpek kemik için dövüşüyor"]) assert.match(hikayeIstegi(x, TARZLAR.sinematik, { sahne: 3 }, [], ""), /kahramanın türü, rengi, boyu ve huyu/, x);
  for (const x of ["gladyatör aslanla dost oluyor", "balık tutan dede", "Kartal Mahallesi'nde deprem"]) assert.match(hikayeIstegi(x, TARZLAR.sinematik, { sahne: 3 }, [], ""), /kahramanın yaşı ve mesleği/, x);
  assert.match(hikayeIstegi("uykusu kaçan çocuk", TARZLAR.sinematik, { sahne: 3 }, [], ""), /kahramanın yaşı ve mesleği/);
});
