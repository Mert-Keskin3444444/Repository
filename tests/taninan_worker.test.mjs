// Mert'in elle yazdığı bilinen konular (video/telegram/taninan.js): İstanbul'un fethi, Nasreddin Hoca, Titanik.
import assert from "node:assert/strict";
import { test } from "node:test";
import { GERCEK_OLAYLAR, gercekOlay, olguyaUydur, uydurma } from "../video/telegram/gercek.js";
import { CAGLAR, TANINANLAR, VARLIKLAR, cagGorunumu, cagSatiri, cagDisiSoz, cagYili, cagaUygun, cagaUygunHikaye, cagi, gizliGorunen, gizliKisi, ikinciUnlu, olayKonusu, ozgunAd, rivayetce, taninanOlay, tanikli, yakistirilanSoz, yerGorunumu } from "../video/telegram/taninan.js";

test("bilinen olayın iki ayrı siteden kaynağı, beş kısa bilgisi ve çağı var", () => {
  for (const x of TANINANLAR) {
    assert.ok(new Set(x.kaynak.map((u) => new URL(u).hostname)).size >= 2, x.ad);
    assert.equal(x.olgular.length, 5, x.ad);
    for (const o of x.olgular) assert.ok(o.split(/\s+/).length <= 12 && !/\d|["“”]/.test(o), `${x.ad}: ${o}`); // seslendirilir: sahneye sığar, sayı yazıyla durur
    assert.deepEqual(x.olgular.filter((o) => uydurma(o, { ...x, konu: "" })), []);
    // Üç sahnede birinci, üçüncü ve beşinci bilgi kalır: her biri kimi anlattığını kendi söyler.
    const ad = x.ad.split(" ").at(-1) === "kardeşler" ? "Wright" : x.ad.split(" ")[0];
    for (const i of [0, 2, 4]) assert.ok(x.olgular[i].includes(ad) || /Hoca|[Kk]ral|Taç|Armstrong/.test(x.olgular[i]), `${x.ad}: ${x.olgular[i]}`);
    assert.ok(cagi(x.cag)?.gorunum, x.ad);
    assert.deepEqual(olguyaUydur(["a", "b", "c"], { ...x, konu: "x" }), [0, 2, 4].map((i) => `${x.olgular[i]}.`));
  }
});

test("konu olayın kendisiyse olay anlatılır; yanına kendi hikâyesini yazan kendi hikâyesini alır", () => {
  for (const [konu, ad] of [
    ["Fatih Sultan Mehmet İstanbul'u fethediyor", "Sultan Mehmet"], ["İstanbul’un fethi", "Sultan Mehmet"], ["fatih gemileri karadan yürütüyor", "Sultan Mehmet"], ["İSTANBUL'UN FETHİ 1453", "Sultan Mehmet"],
    ["Seyit Onbaşı mermiyi kaldırıyor", "Seyit Onbaşı"], ["Hezarfen Ahmet Çelebi Galata Kulesi'nden uçuyor", "Hezarfen"], ["Ay'a ilk ayak basan insan", "Neil Armstrong"], ["Wright kardeşlerin ilk uçuşu", "Wright kardeşler"],
    ["Everest'e ilk tırmanış", "Hillary ile Tenzing"], ["Arşimet hamamda evreka diye bağırıyor", "Arşimet"], ["Kız Kulesi efsanesi", "Kız Kulesi"], ["Nasreddin Hoca göle maya çalıyor", "Nasreddin Hoca"], ["nasrettin hoca eşeğe ters biniyor", "Nasreddin Hoca"],
  ]) assert.equal(taninanOlay(konu)?.ad, ad, konu);
  for (const konu of [
    "Fatih Sultan Mehmet'in atı gece kampta kayboluyor", "Fatih adlı çocuk İstanbul'da kedisini arıyor", "Çanakkale'de bir asker annesine türkü söylüyor", "Everest'te kaybolan dağcıyı köpeği buluyor", "Ay'a ayak basan ilk köpek",
    "Nasreddin Hoca pazarda karpuz satıyor", "Kız Kulesi'nin bekçisi fırtınada feneri yakıyor", "Çocuk uçurtmasını Galata Kulesi'nden uçuruyor", "Bebek ilk adımını atıyor", "Yaşlı balıkçı fırtınada torununu kurtarır", "",
  ]) assert.equal(taninanOlay(konu), undefined, konu);
});

test("adı geçen çağ ve kahraman tanınır, benzer sözler tanınmaz", () => {
  for (const [konu, iz] of [
    ["Fatih Sultan Mehmet'in atı gece kampta kayboluyor", /1453/], ["Nasreddin Hoca pazarda karpuz satıyor", /large round white turban/], ["Keloğlan devin sarayına giriyor", /completely bald/], ["Titanik batıyor", /four tan funnels/],
    ["Pompei'de fırıncı kaçıyor", /lav akmaz/], ["Dinozor çocuğu kovalıyor", /yere paralel/], ["Uzaylılar piramitleri yapıyor", /ahşap kızak/], ["Kurtuluş Savaşı'nda kağnıyla cephane taşıyan kadın", /öküz/], ["Viking gemisi fırtınada", /boynuzsuz/],
    ["Deniz kızı balıkçıyı kurtarır", /bacağı ve ayağı yoktur/], ["Denizkızları şarkı söylüyor", /fish tail/], ["Korsan hazine arıyor", /1700/], ["Zombiler okula giriyor", /ağır aksak/], ["Uzaylı çocukla futbol oynuyor", /three long fingers/], ["Cadı süpürgesiyle uçuyor", /iki eliyle/],
    ["Osmanlı sarayında bir vampir", /çinili[^]*sivri iki dişli/], ["Kurtadam köye iniyor", /kurt başlı/],
    ["Padişah kılık değiştirip çarşıya iner", /kaftan/], ["Fatih gemileri karadan yürütüyor", /1453/],
  ]) assert.match(cagi(konu)?.gorunum || "", iz, konu);
  for (const konu of [
    "Fatih adlı çocuk kedisini arıyor", "Dede sabah fatiha okuyor", "Balıkçı karagöz balığı tutuyor", "Çocuk dinozor kemiği buluyor", "Piramitlerin gölgesinde bir deve yatıyor", "Ayakkabıcı ilk adımını atıyor", "Astronot ayda bir çiçek buluyor",
    "Yaşlı kadın sepet örer", "Denizci kızını kıyıda bekler", "Deniz kızıl olunca balıkçı döner", "Korsan taksiye binen kadın", "Balıkçı hayalet ağları toplar", "Çoban cadırını kurar", "Köylülerin hayalet sandığı ışığı takip eden çocuk", "Oteldeki gürültü hayalet değil bir kedidir", "",
  ]) assert.equal(cagi(konu), null, konu);
});

test("görünüş satırı ünlü adı görüntü modeline göndermez, hikâye notu yalnız gerektiğinde yazılır", () => {
  // Tırnak içindeki İngilizce tarif prompt'a kopyalanır: orada ad geçmez.
  for (const [, gorunum] of [...CAGLAR, ...VARLIKLAR]) {
    assert.ok(gorunum.length <= 320, gorunum);
    for (const [, en] of gorunum.matchAll(/"([^"]+)"/g)) assert.ok(!/nasreddin|kelo|karag|hacivat|sinan|ferhat|sultan|galata|titanic|armstrong|wright/i.test(en), en);
  }
  assert.match(cagGorunumu("Keloğlan devin sarayına giriyor"), /adını hiçbir alanda yazma/);
  assert.equal(cagGorunumu("Yaşlı kadın sepet örer") + cagSatiri("Yaşlı kadın sepet örer") + cagSatiri("Samuray köprüde bekler"), "");
  assert.match(cagSatiri("Titanik batıyor"), /bilinen sonuç değişmez/);
});

test("fıkra ve efsane gerçekten yaşandı diye anlatılmaz", () => {
  const hoca = taninanOlay("Nasreddin Hoca göle maya çalıyor"), fetih = taninanOlay("İstanbul'un fethi");
  const m = "Bu olay GERÇEKTEN YAŞANDI. Bilinenler";
  assert.equal(rivayetce(m, hoca), "Bu, bir Nasreddin Hoca fıkrası. Bilinenler");
  assert.equal(rivayetce(m, fetih), m);
  assert.equal(rivayetce("Bu hikâye gerçek bir olaydan esinlendi, görüntüler yapay zekâyla çizildi.", hoca), "Kaynak: bir Nasreddin Hoca fıkrası. Görüntüler yapay zekâyla çizildi.");
});

test("bugün geçen konu tarih olmaz: ad, semt, maket, kostüm, yemek ve müze çağını getirmez", () => {
  for (const konu of [
    "Fatih'in yeni bisikleti çalınıyor", "Küçük Fatih'in kaybolan kedisi", "İstanbul Fatih'te simit satan çocuk", "Fatih Sultan Mehmet Köprüsü'nde trafik", "Ferhat ile kardeşi dağda mahsur", "Sezar salatası", "Apollo adlı köpek", "Köpeği Apollo kayboluyor",
    "Cadılar Bayramı", "Titanik maketi yapan dede", "Truva atı müzede", "Truva'da kazı yapan arkeolog", "Padişah lokumu", "Korsan kostümlü çocuk", "Vampir yarasa mağarada", "Şövalye satranç taşı oyan usta", "Barbaros ile kardeşi balık tutuyor",
    "Osman Bey dükkânını kapatıyor", "Kuvars taşı bulan çocuk", "Selçuklu'da kaybolan köpek", "Gelibolu'da balık tutan dede", "Karagöz ailesi piknikte", "Kağıttan piramit yapan çocuk", "Zombi gibi yürüyen adam", "Lunaparktaki korsan gemisi",
  ]) assert.equal(cagi(konu), null, konu);
  for (const [konu, iz] of [
    ["Fatih İstanbul'u fethediyor", /1453/], ["Ferhat dağları deliyor", /külünk/], ["Jül Sezar Roma'ya giriyor", /tunik/], ["Apollo 11 Ay'a iniyor", /1969/], ["Pompei sokaklarında kaçan fırıncı", /lav akmaz/], ["Padişah çarşıyı geziyor", /kaftan/],
    ["Mimar Sinan köprüsünü yapıyor", /iskele/], ["Gelibolu cephesinde asker mektup yazıyor", /1915/], ["Heykeltıraş firavunun heykelini yontuyor", /keten/], ["Mumya müzede canlanıyor", /keten şerit/], ["Kız Kulesi'nde evlenme teklifi", /rocky|rock islet/],
  ]) assert.match(cagi(konu)?.gorunum || "", iz, konu);
  // Bugünün içindeki masal kahramanı görünüşünü korur, köyünü bırakır.
  const hoca = cagi("Nasreddin Hoca otobüse biniyor");
  assert.match(hoca.gorunum, /large round white turban/);
  assert.doesNotMatch(hoca.gorunum, /elektrik yok|kerpiç/);
  assert.equal(hoca.hikaye, "");
});

test("masal ve söylence varlıklarının bedeni bellidir; benzer sözler onları getirmez", () => {
  for (const [konu, iz] of [
    ["Şahmeran'ın son iyiliği", /yılan gövdesidir/], ["Zümrüdüanka köye iniyor", /kızıl ve altın tüylü/], ["küçük perinin kanadı kırılıyor", /bir karış boyundadır/], ["lambadan çıkan cin", /aşağısı lambanın ağzına inen dumandır/], ["tepegöz mağarada", /tek ve iri bir gözü/],
    ["yeti kampı basıyor", /uzun tüylü/], ["Medusa aynaya bakıyor", /ince canlı yılanlar/], ["minotor labirentte", /boğa başlı/], ["Poseidon denizcilere kızıyor", /üç dişli/], ["noel baba bacada sıkışıyor", /kırmızı palto/],
  ]) assert.match(cagi(konu)?.gorunum || "", iz, konu);
  for (const konu of ["Ankara'da kaybolan kedi", "Peri bacaları üstünde balon", "Perişan bir baba", "Perihan teyze", "Lambanın altında ders çalışan çocuk", "Cinsi bilinmeyen köpek", "Yetim çocuk", "Yeti gibi büyüyen köpek", "Noel baba kostümlü adam", "Yetinen adam"]) assert.equal(cagi(konu), null, konu);
});

test("çağı bilinen konuda o çağda olmayan eşya kareye ve söze girmez; bugünün konusuna dokunulmaz (180. deneme)", () => {
  const BENZ = "Kimsenin güvenmediği ilk otomobili kocasından habersiz alan kadın, tamircisiz ve benzincisiz yollarda uzun bir yolculuğa çıkıyor.";
  for (const [konu, yil] of [[BENZ, 1888], ["Fatih Sultan Mehmet İstanbul'u fethediyor", 1453], ["Mimar Sinan köprüsünü yapıyor", 1550], ["Titanik batıyor", 1912], ["gladyatör arenada dövüşüyor", 0], ["Nasreddin Hoca eşeğe ters biniyor", 1300], ["Osmanlı müzesinde gezen çocuk", null], ["dinozor çocuğu kovalıyor", null], ["Kedi uyuyor", null]]) assert.equal(cagYili(konu), yil, konu);
  const film = { karakter: "A woman in jeans and a white t-shirt", sahneler: [{ prompt: "She grips the steering wheel on the asphalt road, a plastic bag beside her. A flashlight lies there.", ara: "" }] };
  const p = cagaUygun(film, BENZ);
  assert.equal(p.karakter, "A woman in wool trousers and a white linen shirt");
  assert.equal(p.sahneler[0].prompt, "She grips the upright steering crank on the packed dirt road, a woven basket beside her. An oil lantern lies there.");
  assert.equal(cagaUygun(film, "Kadın arabasıyla yola çıkıyor"), film);
  const temiz = { karakter: "A woman in a long dark dress", sahneler: [{ prompt: "She turns the crank.", ara: "" }] };
  assert.equal(cagaUygun(temiz, BENZ), temiz);
  // Otomobil her sahnede aynı otomobildir, ilk sahnede bütün görünür.
  const yol = cagaUygun({ karakter: "A woman", sahneler: [{ prompt: "She grips the steering lever as the three-wheeled vehicle jolts along. A single small wheel is visible in the lower corner. Waist-up medium shot." }, { prompt: "She stands beside the machine. The machine hums. Close-up shot of the car." }] }, BENZ).sahneler.map((x) => x.prompt);
  assert.match(yol[0], /^She grips the steering lever as the open dark green three-wheeled motor carriage with thin spoked wheels.* jolts along\. Medium wide tracking shot .* its driver whole in the frame\.$/);
  assert.match(yol[1], /^She stands beside the open dark green three-wheeled motor carriage with .*\. The motor carriage hums\. Close-up shot of the car\.$/);
  assert.match(cagaUygun(film, "Titanik batıyor").sahneler[0].prompt, /steering wheel/, "1912'de direksiyon vardır");
  assert.deepEqual(cagaUygunHikaye({ a: "Eczane poşetindeki şişe, direksiyonunu tutar, plastik şişe" }, BENZ), { a: "Eczane sepetindeki şişe, dümen kolunu tutar, cam şişe" });
  assert.deepEqual(cagaUygunHikaye({ a: "Eczane poşetindeki şişe" }, "Kadın eczaneye gidiyor"), { a: "Eczane poşetindeki şişe" });
});

test("hikâyenin sözünde çağında olmayan şey yakalanır; Mert kendisi istediyse sorulmaz", () => {
  const FATIH = "Fatih Sultan Mehmet İstanbul'u fethediyor";
  assert.equal(cagDisiSoz(FATIH, ["Sultan dürbünle surlara bakar."]), "dürbünle");
  assert.equal(cagDisiSoz("gladyatör arenada dövüşüyor", ["Aşçı domates doğrar."]), "domates");
  for (const [k, m] of [[FATIH, "Dev top ateşlenir, top gülleleri surlara çarpar."], ["Fatih Sultan Mehmet telefonla konuşuyor", "Telefonu kulağına götürür."], ["firavun piramit yaptırıyor", "Mısır güneşi altında işçiler taş çeker."], ["Titanik batıyor", "Elektrik kesilir, telefon susar."], ["Kedi uyuyor", "Televizyonun önünde uyur."]]) assert.equal(cagDisiSoz(k, [m]), "", `${k}: ${m}`);
  // Gerçek olayların ve bilinen olayların kendi bilgisi çağına uyar.
  for (const g of GERCEK_OLAYLAR) assert.equal(cagDisiSoz(g.konu, [g.konu, g.donem, ...g.olgular]), "", g.ad);
  for (const x of TANINANLAR) assert.equal(cagDisiSoz(x.konu || x.ad, x.olgular), "", x.ad);
});

test("çağ dışı eşyanın tekili tekil kalır, tanımlığı düzelir, yer ve dünya alanı da çevrilir", () => {
  const FATIH = "Fatih Sultan Mehmet İstanbul'u fethediyor", BENZ = "Kimsenin güvenmediği ilk otomobili kocasından habersiz alan kadın, tamircisiz ve benzincisiz yollarda uzun bir yolculuğa çıkıyor.";
  const cevir = (prompt, konu = FATIH, ek = {}) => cagaUygun({ karakter: "A man", sahneler: [{ prompt }], ...ek }, konu);
  for (const [a, b] of [
    ["An asphalt road leads to the gate.", "A packed dirt road leads to the gate."], ["A light bulb glows.", "An oil lamp glows."], ["The light bulbs glow.", "The oil lamps glow."], ["He eats a tomato and an old apple.", "He eats an onion and an old apple."],
    ["A modern oven stands there.", "An oven stands there."], ["He grips the ship's steering wheel.", "He grips the ship's wooden tiller."], ["His zipper is open.", "His row of buttons is open."],
  ]) assert.equal(cevir(a).sahneler[0].prompt, b);
  assert.equal(cevir("A smartphone lies beside the flat-screen TV under an LED light.", "1970'lerde bir öğrenci evi").sahneler[0].prompt, "A corded telephone lies beside the boxy tube television under a light bulb.");
  assert.equal(cagDisiSoz("90'larda mahalle maçı", ["Akıllı telefonuyla gol çeker."]), "akıllı telefonuyla");
  assert.equal(cevir("He grips the steering wheel.", "Titanik batıyor").sahneler[0].prompt, "He grips the steering wheel.");
  const p = cagaUygun({ karakter: "A woman", dunya: "A dirt road. The car stands on the left.", sahneler: [{ yer: "Elsewhere, on a modern asphalt street", prompt: "She waits." }] }, BENZ);
  assert.equal(p.sahneler[0].yer, "Elsewhere, on a packed dirt street");
  assert.match(p.dunya, /^A dirt road\. The open dark green three-wheeled motor carriage .* stands on the left\.$/);
});

test("yalnız yılları yazılan konu da kendi çağında geçer", () => {
  for (const [konu, yil, iz] of [
    ["Osmanlı döneminde bir fırıncı ekmek dağıtıyor", 1700, /cumbalı/], ["Osmanlı'da bir gece bekçisi", 1700, /yağ kandili/], ["1950'lerde İstanbul'da dondurmacı", 1950, /ahşap kasalı radyo/], ["1970'lerde sinema makinisti filmi yakıyor", 1970, /tüplü televizyon/], ["1980'lerde köy okulunda ilk televizyon", 1970, /soba/],
    ["seksenli yıllarda bir minibüs şoförü", 1970, /çevirmeli/], ["90'larda mahalle maçı", 1990, /kasetçalar/], ["Cumhuriyet'in ilk yıllarında köy öğretmeni", 1930, /gaz lambası/], ["eski İstanbul'da vapur kaçıran adam", 1890, /atlı tramvay/], ["Selçuklu kervanı karda", 1250, /kervansaray/],
    ["antik Yunan'da heykeltıraş", 0, /zeytinlik/], ["Hititli çömlekçi çocuk", 0, /kil tablet/], ["Cengiz Han'ın atı", 1200, /keçe çadır/], ["kovboy kasabaya geliyor", 1880, /geniş kenarlı/], ["şövalye ejderhayla dövüşüyor", 1000, /zincir örgü/],
  ]) { assert.equal(cagYili(konu), yil, konu); assert.match(cagi(konu).gorunum, iz, konu); }
  for (const konu of ["Osmanlı mutfağı açan genç şef", "Osmanlı tarzı kahve yapan barista", "Osmanlı torunu gururlu", "Osmanlı Mahallesi muhtarı", "1970'lerden kalma radyo konuşmaya başlıyor", "Eski İstanbul fotoğrafı çeken kız", "Selçuklu Üniversitesi'nde kaybolan kedi", "Selçuklu'da kaybolan köpek", "Frig vadisinde balon", "Sümerbank mağazası",
    "Göktürk mahallesinde yangın", "1974 model araba", "30'lu yaşlarda adam", "yetmişli yaşlarında bir dede", "50'lerinde bir balıkçı", "80'lerindeki nine", "olimpos plajında kaplumbağa", "Lidya adlı kız", "90'ların müziği çalan dede", "2000'lerde internet kafe"]) assert.equal(cagi(konu), null, konu);
});

test("bugünde geçen konu eski çağa taşınmaz: benzetme, gezi, makyaj, öğrenci", () => {
  for (const konu of ["Pompei'yi gezen öğrenci", "Pompei'yi ziyaret eden aile", "piramitleri gezen aile", "Kleopatra makyajı yapan kız", "Wright kardeşler gibi uçak yapan çocuk", "Hezarfen gibi uçmak isteyen çocuk", "Titanik gibi batan gemi", "Olimpos'ta tatil", "Olimpos dağına tırmanan dağcı", "Atinalı garson", "Hitit tabletini bulan çocuk", "Osmanlı ustasının yaptığı köprüyü onaran adam", "Köy enstitüsü mezunu dede", "Osmanlı döneminde yazılan mektubu bulan kız", "Selçuklu hazinesini arayan çoban"]) assert.equal(cagYili(konu), null, konu);
  for (const [konu, yil] of [["Kleopatra makyajını yapıyor", 0], ["firavun piramidi geziyor", 0], ["Pompei yanıyor", 79], ["Evliya Çelebi İstanbul'u geziyor", 1630], ["padişah İstanbul'u geziyor", 1600], ["Mimar Sinan öğrencisine ders veriyor", 1550], ["Osmanlı döneminde medrese öğrencisi", 1700], ["1970'lerde öğrenci yurdu", 1970], ["Wright kardeşler uçuyor", 1903], ["Olimpos'ta Zeus şimşek atıyor", 0], ["Atinalı heykeltıraş mermeri yontuyor", 0], ["Hitit yazıcısı tablet yazıyor", 0], ["Osmanlı ustası köprüyü yapıyor", 1700], ["Osmanlı döneminde eski köprüyü onaran usta", 1700], ["Osmanlı mahallesinde kitap satan adam", 1700], ["Selçuklu kervansarayında hazine arayan hırsız", 1250], ["antik Yunan'da kılıcını arayan asker", 0], ["1950'lerde ev arayan aile", 1950]]) assert.equal(cagYili(konu), yil, konu);
});

test("tarihteki ünlü kişi kendi çağıyla tanınır; adını taşıyan köpek, pasta, cadde ve araba tanınmaz", () => {
  for (const [konu, yil] of [["Leonardo da Vinci uçan makine çiziyor", 1503], ["Newton'un önüne elma düşüyor", 1666], ["Edison ampulü buluyor", 1879], ["Graham Bell ilk telefon konuşması", 1876], ["Hz. Mevlana sema dönüyor", 1250], ["Macellan boğazdan geçiyor", 1520], ["4. Murat kılık değiştiriyor", 1600], ["Köpek Titanik'te kayboluyor", 1912], ["Kedi viking gemisinde", 1000]]) assert.equal(cagYili(konu), yil, konu);
  for (const konu of ["Tesla arabası çölde kalıyor", "Einstein adlı köpek", "Köpek Beethoven kayboluyor", "Mozart dinleyen çiçek", "Napolyon pastası yapan usta", "İskender kebap ustası", "Mevlana şekeri yapan usta", "Yunus Emre caddesinde simitçi", "Atatürk Barajı'nda balık tutan dede", "Timur okula geç kalıyor", "peygamber devesi ile karınca", "Midas oto yıkamada", "Eflatun renkli elbise", "Aristokrat kadın çay içiyor", "Galile Denizi'nde balıkçı", "Macellan Boğazı'nda fırtına", "Abdülhamit Bey dükkanını açıyor", "Dördüncü Murat Kupası"]) assert.equal(cagi(konu), null, konu);
  for (const [konu, ad] of [["Newton'un başına elma düşüyor", "Newton"], ["Diyojen Büyük İskender'e gölge etme diyor", "Diyojen"], ["Büyük İskender vahşi atı ehlileştiriyor", "İskender"], ["Edison ampulü buluyor", "Edison"], ["Yunus Emre dergâha odun taşıyor", "Yunus Emre"], ["Kral Midas dokunduğu her şeyi altına çeviriyor", "Kral Midas"]]) assert.equal(taninanOlay(konu)?.ad, ad, konu);
});

test("kutsal kişi hiçbir olayda, Atatürk en çok bir olayda ve uzakta görünür", () => {
  const film = (kahraman, ...olay) => ({ kurgu: { kahraman }, sahneler: olay.map((x) => ({ olay: x })) });
  for (const [konu, hikaye] of [["Hz. Musa denizi yarıyor", film("Musa", "Deniz açılır.")], ["Hz. Musa denizi yarıyor", film("çoban çocuk", "Hz. Musa asasını kaldırır.")], ["Hz Yusuf kuyuda", film("kervancı", "Yusuf ipe tutunur.")], ["Hz. Musa denizi yarıyor", film("genç çoban", "Çoban asasını denizin dibine sertçe vurur, sular açılır.")], ["Hz. Musa denizi yarıyor", film("genç çoban", "Çoban eliyle denizi ikiye böler.")], ["Nuh'un gemisi", film("güvercin", "Nuh güverteye çıkar.")], ["Atatürk Samsun'a çıkıyor", film("Atatürk", "Kalabalık bekler.")], ["Atatürk Samsun'a çıkıyor", film("çocuk", "Atatürk iskeleye iner.", "Atatürk yürür.")]]) assert.notEqual(gizliGorunen(konu, hikaye), "", konu);
  for (const [konu, hikaye] of [["Hz. Musa denizi yarıyor", film("çoban çocuk", "Çocuk açılan denize bakar.", "Çocuk Musa'nın halkıyla yürür.")], ["Nuh'un gemisi", film("güvercin", "Güvercin Nuh'un gemisinden havalanır.")], ["Hz. Musa denizi yarıyor", film("çoban çocuk", "Deniz ikiye ayrılır, sular duvar gibi yükselir.", "Çocuk asasına dayanıp yürür.", "Çocuk kuruyan yoldan koşar.")], ["Atatürk Samsun'a çıkıyor", film("balıkçı çocuk", "Çocuk iskeleye koşar.", "Çocuk uzaktaki Atatürk'e el sallar.")], ["Musa amca balık tutuyor", film("Musa amca", "Musa amca oltayı atar.")]]) assert.equal(gizliGorunen(konu, hikaye), "", konu);
  assert.deepEqual(tanikli({ ozet: "x", kisiler: [{ ad: "Hz. Musa" }, { ad: "halk" }], olaylar: ["Hz. Musa denizi yarıyor."] }, "Hz. Musa denizi yarıyor"), { ozet: "x", kisiler: [{ ad: "halk" }], olaylar: [] });
  assert.equal(tanikli(null, "Hz. Musa denizi yarıyor"), null);
});

test("telifli kahraman ve yaşayan ünlü özgün biriyle değişir, eki Türkçeye uyar", () => {
  for (const [konu, yeni] of [
    ["Örümcek Adam Galata Kulesi'ne tırmanıyor", "Maskeli tırmanıcı kahraman Galata Kulesi'ne tırmanıyor"], ["Gece Harry Potter'ın süpürgesi kırılıyor", "Gece genç sihirbazın süpürgesi kırılıyor"], ["Messi'den imza isteyen çocuk", "Usta futbolcudan imza isteyen çocuk"],
    ["Elsa buzdan köprü yapıyor", "Buzdan yapılar kuran kız buzdan köprü yapıyor"], ["Godzilla'dan kaçan kadın", "Denizden çıkan dev canavardan kaçan kadın"], ["Kral Şakir'in kayığı", "Aslan çocuğun kayığı"], ["Süpermen'e yardım eden çocuk", "Uçan kahramana yardım eden çocuk"],
  ]) assert.equal(ozgunAd(konu), yeni);
  for (const konu of ["Batman'da pamuk toplayan kadın", "Elsa'nın kedisi kayboluyor", "Yavru kediler çok şirinler", "Son joker kartını açan adam", "Denizde sünger avcısı", "Erdoğan amca balıkta", "Messi adlı köpek", "Köpeği Messi kayboluyor", "Trumpet çalan kız", "Kedi kayuyor", "Temel ile Dursun balıkta", ""]) assert.equal(ozgunAd(konu), konu);
  assert.match(cagi(ozgunAd("Örümcek Adam duvara tırmanıyor")).gorunum, /amblem, ağ deseni, pelerin yok/);
  assert.equal(ozgunAd(undefined), undefined);
});

test("Türkiye'nin bilinen yeri kendi görünüşüyle tarif edilir, benzer söz yer sayılmaz", () => {
  for (const [konu, iz] of [["Kapadokya'da balon turu", /cone-shaped rock pillars/], ["Pamukkale'de yürüyen gelin", /not snow/], ["Mavi camiye giden çocuk", /six slender/], ["Boğaz'da yunus gören kaptan", /strait/], ["Efes antik kentinde kedi", /library/], ["Van kedisi balık çalıyor", /one blue eye/]]) assert.match(yerGorunumu(konu), iz, konu);
  for (const konu of ["Boğazında lokma kalan adam", "Boğaziçi Üniversitesi öğrencisi", "Efe zeybek oynuyor", "Vana kapatan usta", "Peri çiçeği suluyor", "Ağrı kesici içen adam", ""]) assert.equal(yerGorunumu(konu), "", konu);
});

test("şehir ve dünya yerleri kendi görünüşüyle tarif edilir; oralı kişi, maç ve benzer söz yer sayılmaz (48. paket)", () => {
  for (const [konu, iz] of [["İzmir'de saat kulesi", /clock tower/], ["Trabzon yaylasında sis", /tea bushes and spruce/], ["Diyarbakır'da karpuz satan çocuk", /basalt city walls/], ["Yerebatan'da fısıltı", /stone columns rising/], ["Paris'te kaybolan çocuk", /zinc roofs/], ["Venedik'te gondolcu", /green canals/], ["Mısır'da deve", /pyramids/], ["Sahra çölünde bedevi", /sand dunes/], ["Sibirya'da yalnız yaşayan kadın", /birch and larch/], ["Kuzey kutbunda fok", /sea ice/], ["Çin Seddi'nde bekçi", /watchtowers/]]) assert.match(yerGorunumu(konu), iz, konu);
  for (const konu of ["Mısır patlatan çocuk", "Mısırlı prenses", "Bodrum kattaki sır", "Balatayı değiştiren usta", "Amazon kargosu bekleyen kadın", "Karşıma çıkan adam", "Trabzonspor maçı", "Japonya maçı", "Paris maçı", "Petrol bulan adam", "Rizeli dede", "Konyalı aşçı", "Sahra hastanesi", "Roman okuyan kız", "Kapadokyalı usta"]) assert.equal(yerGorunumu(konu), "", konu);
  // Kesme işareti olmadan da tanınır: Mert böyle yazıyor.
  for (const konu of ["izmirde yürüyen kız", "izmire giden tren", "ankarada kar yağıyor", "romada kaybolan turist", "mısırda piramit gören çocuk", "arkeolog mısırda kayboldu", "sahrada su arayan adam", "karsta tren", "edirnede güreş", "konyada semazen", "petrada gezen kız", "amazonda kaybolan pilot", "parise giden ressam", "hollandada peynir yapan usta", "Rize çayı toplayan kadınlar"]) assert.notEqual(yerGorunumu(konu), "", konu);
  // Yer adı ürünün adıysa film o ülkede geçmez.
  for (const konu of ["Trabzon hurması soyan kız", "Rize çayı demleyen nine", "Trabzon ekmeği yapan fırıncı", "Amasya elması satan çocuk", "Antalya portakalı", "Diyarbakır karpuzu taşıyan adam", "Hollanda peyniri", "Norveç somonu pişiren aşçı", "İsviçre çakısı", "İsviçre saati onaran usta", "Brezilya kahvesi", "Meksika biberi yiyen adam", "Meksika dalgası", "Meksika şapkası takan kedi", "Venedik maskesi", "İskoçya eteği giyen adam", "Sibirya kurdu", "bodrumda saklanan çocuk", "amazondan gelen kargo", "tarlada mısırda gezen çocuk", "romanda yaşayan kahraman"]) assert.equal(yerGorunumu(konu), "", konu);
});

test("masal kahramanı kendi görünüşüyle gelir; çıplak kral giyiniktir, telifli kahramanın adı değişir", () => {
  for (const [konu, iz] of [["Pinokyo yalan söylüyor", /wooden puppet/], ["Rapunzel saçını sarkıtıyor", /golden braid/], ["Bremen mızıkacıları", /gray donkey/], ["kral çıplak", /long white undershirt/], ["üç küçük domuz", /piglets/], ["fareli köyün kavalcısı", /half red/], ["don kişot değirmene saldırıyor", /lance/], ["alice harikalar diyarında", /white rabbit/]]) assert.match(cagGorunumu(konu), iz, konu);
  for (const konu of ["Kaval çalan çoban", "alis okula gidiyor", "kralın yeni arabası", "robinson caddesi", "külkedisi filmini izleyen kız"]) assert.equal(cagGorunumu(konu), "", konu);
  assert.equal(ozgunAd("Tarzan sokakta"), "Ormanda büyüyen genç adam sokakta");
  assert.equal(ozgunAd("Küçük prenses ağlıyor"), "Küçük prenses ağlıyor");
});

test("Atatürk'e ve kutsal kişiye söylemediği söz yakıştırılmaz; konuda yazılan söz kalır", () => {
  const k = "Atatürk'ü bekleyen çocuk trene koşuyor";
  assert.equal(yakistirilanSoz(k, ["Çocuk koşuyordu.", "Çünkü o çiçek, Atatürk'ün çocuklara verdiği sözün simgesiydi!"]), "Çünkü o çiçek, Atatürk'ün çocuklara verdiği sözün simgesiydi!");
  assert.notEqual(yakistirilanSoz(k, ["Atatürk ona fısıldadı."]), "");
  for (const x of ["Atatürk'ün treni gara giriyordu.", "Çocuk Atatürk'e el salladı, sözsüz kaldı.", "Papatyayı Atatürk'e uzattı."]) assert.equal(yakistirilanSoz(k, [x]), "", x);
  assert.equal(yakistirilanSoz("Atatürk çocuklara bayram sözü verdi", ["Atatürk'ün sözü tutuldu."]), "");
  assert.equal(yakistirilanSoz("Çoban sözünü tutuyor", ["Dedesinin sözü aklındaydı."]), "");
});

test("olayın adını ya da sorusunu yazan o olayı alır, kendi hikâyesini yazan kendi hikâyesini", () => {
  const olay = (k) => gercekOlay(olayKonusu(k))?.ad || taninanOlay(olayKonusu(k))?.ad;
  for (const [konu, ad] of [
    ["Haçiko", "Haçiko"], ["Hachiko'nun hikâyesi", "Haçiko"], ["sadık köpek Haçiko sahibini bekliyor", "Haçiko"], ["penisilini kim buldu?", "Fleming'in küflü tabağı"], ["cırt cırt nasıl icat edildi", "Cırt cırtın doğuşu"],
    ["stetoskopu kim buldu", "Laennec"], ["Braille alfabesini kim buldu", "Louis Braille"], ["dünyanın çevresini kim ölçtü", "Eratosthenes"], ["Vecihi Hürkuş kendi uçağını yapıyor", "Vecihi Hürkuş"], ["mikropları ilk kim gördü", "Leeuwenhoek"],
    ["telefonu kim icat etti", "Graham Bell"], ["ampulü kim buldu", "Edison"], ["uçağı kim icat etti", "Wright kardeşler"], ["yer çekimini kim buldu", "Newton"], ["Suyun kaldırma kuvvetini kim buldu", "Arşimet"], ["ay'a ilk kim gitti", "Neil Armstrong"],
    ["Everest'e ilk kim çıktı", "Hillary ile Tenzing"], ["İstanbul nasıl fethedildi", "Sultan Mehmet"],
  ]) assert.equal(olay(konu), ad, konu);
  assert.equal(taninanOlay("Titanik nasıl battı")?.ad, "Titanik");
  for (const konu of ["Haçiko adlı robot köpek", "Titanik'te kaybolan kedi", "Dünyanın çevresini dolaşan çocuk", "Vecihi dede torununu arıyor", "çocuk ilk balonunu alıyor", "Togo'da bir köy", "bombardıman uçağı", "telefonu kim çaldı", "kar tanesi", "konuşan fok", "Yaşlı balıkçı denize açılıyor", ""])
    assert.equal(olayKonusu(konu), "", konu);
});

test("iki bilinen kişinin filminde ikisi de bilinen görünüşüyledir (194. deneme: İskender kısa siyah saçlı sıradan bir askerdi)", () => {
  const K = "Diyojen Büyük İskender'e gölge etme diyor", YASLI = "A man in his late 60s, a thin elderly man with a long tangled gray beard, bare feet and a single worn brown cloth around his body", GENC = "a powerful man in his 20s, short dark hair, wearing a bronze breastplate and a crimson linen tunic";
  assert.match(cagi(K).gorunum, /Öteki kişi \(büyük iskender\) "a young man with wavy golden-brown hair, no beard/);
  assert.match(ikinciUnlu({ karakter: YASLI, ikinci: { ad: "the conqueror", tarif: GENC } }, K).ikinci.tarif, /^a young man with wavy golden-brown hair, no beard, a bronze breastplate and a short red cloak$/);
  // Kahraman İskender yazıldıysa ikinci kişi Diyojen'dir.
  assert.match(ikinciUnlu({ karakter: "A young man in his mid 20s with wavy golden-brown hair, no beard, a bronze breastplate and a short red cloak", ikinci: { ad: "the old man", tarif: "an old man, bald" } }, K).ikinci.tarif, /^a thin elderly man with a long tangled gray beard/);
  const at = { karakter: YASLI, ikinci: { ad: "the dog", tarif: "a scruffy brown dog" } };
  assert.equal(ikinciUnlu(at, K), at);
  const tek = { karakter: YASLI, ikinci: { ad: "the boy", tarif: "a boy, ten years old" } };
  assert.equal(ikinciUnlu(tek, "Diyojen küpünde uyuyor"), tek);
  for (const k of ["Fatih Sultan Mehmet gemileri karadan yürütüyor", "Newton'ın başına elma düşüyor", "Genç balıkçı kayığını onarıyor"]) assert.ok(!cagi(k)?.iki, k);
});

test("yirmi üç yeni ad kendi çağında ve kılığında durur; aynı adlı bugünkü kişi, hayvan, dizi ve otobüs durmaz", () => {
  for (const [konu, iz] of [["Lagari Hasan Çelebi roketle uçuyor", /^1633/], ["Pasteur kuduz aşısını buluyor", /^1885/], ["Yuri Gagarin uzayda", /1961/], ["Malazgirt savaşı", /^1071/], ["Mecnun çölde Leyla'yı arıyor", /çölü/], ["Kerem ile Aslı", /Anadolu/], ["İkarus güneşe uçuyor", /Girit/], ["Gılgamış ölümsüzlük otunu arıyor", /Uruk/], ["Herkül aslanla dövüşüyor", /lion skin/],
    ["Aşil'in topuğu", /Tunç Çağı/], ["Alaaddin'in sihirli lambası", /brass oil lamp/], ["Ali Baba ve kırk haramiler", /woodcutter/], ["Sinbad denizde", /Basra/], ["Romeo ve Juliet", /Verona/], ["Hamlet", /Danimarka/], ["Houdini zincirleri çözüyor", /^1910/], ["Anne Frank'ın günlüğü", /^1943/], ["Gandhi tuz yürüyüşünde", /^1930/], ["Alan Turing şifreyi çözüyor", /^1941/], ["Ada Lovelace", /^1843/], ["Drakula", /Transilvanya/], ["Battal Gazi", /8\. yüzyıl/], ["Graham Bell ilk telefonu açıyor", /^1876/]]) assert.match(cagi(konu)?.gorunum || "", iz, konu);
  for (const konu of ["Kerem ile Aslı okulda", "Kerem aslında korkuyordu", "Leyla ile Mecnun dizisini izleyen nine", "Alaaddin köyde muhtar oluyor", "Ali baba bahçede çalışıyor", "Atilla abi kavga ediyor", "Alparslan sınavı kazanıyor", "Köpek Herkül kayboluyor", "Ikarus otobüsüyle yolculuk", "Aşil tendonu kopan futbolcu", "Anne Frankfurt'a gidiyor", "Bell marka telefonu kırılan kız", "Drakula kostümü giyen çocuk"]) assert.equal(cagi(konu), null, konu);
});

test("ünlü ad amcaya, sokağa, okula, örümceğe konmuşsa çağı gelmez (984 denetimi)", () => {
  for (const k of ["Attila amca bahçesini suluyor", "Gagarin sokağında kaybolan kedi", "Battal Gazi ilkokulunda okuyan kız", "Herkül örümceği avlanıyor"]) assert.equal(cagi(k), null, k);
  for (const k of ["Attila ordusuyla Roma'ya yürüyor", "Gagarin uzaya gidiyor", "Battal Gazi kaleye tırmanıyor", "Herkül aslanla dövüşüyor", "Osmanlı mahallesinde gezen kedi"]) assert.ok(cagi(k)?.gorunum, k);
});

test("masal ve efsane adları: Karlar Kraliçesi, Köroğlu dağlarda, Thor film giysisiz, Anubis terazili; benzeyen söz ve yer adı görünüş yazdırmaz (40. paket)", () => {
  for (const [konu, iz] of [["Karlar kraliçesi", /crown of clear ice/], ["Güzel ve çirkin", /curved horns/], ["Oz büyücüsü", /faded blue cotton dress/], ["Mowgli ormanda", /black panter|siyah panter/], ["Binbir gece masalı", /embroidered robe/], ["Moby Dick", /carved wood/], ["Arzu ile Kamber", /çeşme başında/], ["Köroğlu dağlarda", /1580 dolayı Bolu dağları/], ["Thor çekicini kaldırır", /film zırhı ve kırmızı pelerin yoktur/], ["Odin", /iki karga/], ["Anubis ruhu tartar", /iki kefeli terazi/], ["Hades'in yanına inen şair", /üç başlı/], ["Loch Ness canavarı", /uzun ince boyunlu/], ["Sisifos kayayı iter", /kaya geri yuvarlanır/]]) assert.match(cagGorunumu(konu), iz, konu);
  for (const konu of ["Köroğlu Dağları'nda kamp yapan aile", "Merlin Monro", "Lokiyi seven köpek", "Thorium reaktörü", "Oda kapısını açan çocuk", "Lokma döken usta", "Karlar içinde yürüyen kız"]) assert.equal(cagGorunumu(konu), "", konu);
});

test("eski Roma ve ortaçağ köyü: gündelik kişi zırh değil tunik giyer, icadı anan konu icadın yılında geçer; bugünkü Roma ve ilk uçak yolculuğu çağ yazdırmaz (45. paket)", () => {
  for (const konu of ["Antik Roma'da bir gün", "Eski Roma'da bir fırıncı", "Roma'da bir köle çocuk", "Roma pazarı"]) assert.match(cagGorunumu(konu), /yün tunik/, konu);
  for (const konu of ["Ortaçağ'da demirci", "Ortaçağ köyünde bir gün", "Ortaçağ'da bir kadın şifacı"]) { assert.match(cagGorunumu(konu), /kaba yün tunik/, konu); assert.doesNotMatch(cagGorunumu(konu), /zincir örgü/, konu); assert.equal(cagYili(konu), 1000, konu); }
  for (const konu of ["Ortaçağ şövalyesi", "Orta çağda bir kale kuşatması"]) assert.match(cagGorunumu(konu), /zincir örgü/, konu);
  for (const [konu, iz] of [["Haçlı kuşatması", /Kudüs/], ["Ampulün icadı", /1879/], ["Uçağı icat eden kardeşler", /1903/], ["İlk uçağın icadı", /1903/]]) assert.match(cagGorunumu(konu), iz, konu);
  for (const konu of ["Roma'da tatil", "Roma'da dondurma yiyen çift", "Romanya'da bir köy", "Roman okuyan kız", "İlk uçak yolculuğum", "Kayıp uçağı bulan çoban", "Ampulü değiştiren adam"]) assert.equal(cagGorunumu(konu), "", konu);
});

test("bulunan ya da açılan firavun mezarı bugünün insanlarıyla geçer, firavunun kendi filmi eski Mısır'da kalır (49. paket)", () => {
  for (const konu of ["Firavunun mezarı açılıyor", "Firavun mezarını bulan arkeolog", "Firavunun mezarına giren hırsızlar bugün"]) assert.doesNotMatch(cagGorunumu(konu), /keten|MÖ/iu, konu);
  for (const konu of ["Firavunun tahtı", "Firavun piramidi yaptırıyor"]) assert.notEqual(cagGorunumu(konu), "", konu);
});

test("masal varlıkları her sahnede aynı bedenle yazılır, benzeyen söz onları çağırmaz (51. paket)", () => {
  for (const [konu, iz] of [["goblin altın çalar", /^.*goblin insanın beline/u], ["trol köprüde bekler", /üç metre/u], ["ork köye saldırır", /alt çenesinden/u], ["elfin kılıcı", /sivri kulak/u], ["golem uyanır", /kehribar/u], ["at adamlar savaşır", /kestane rengi bir at/u], ["griffin dağda uçar", /kartalın/u], ["üç başlı köpek kapıyı korur", /üç aynı baş/u], ["dev kertenkele kasabaya iner", /otobüs boyunda/u], ["gökten melek iner", /tüylü kanat/u], ["siren gemiyi kayaya çağırır", /kayalıkta/u], ["müzede mumya uyanır", /keten şerit/u], ["mumyalar nasıl yapılırdı", /eski Mısır/u]]) assert.match(cagGorunumu(konu), iz, konu);
  for (const konu of ["trol teknesi balık avlar", "orkun okula gider", "orkestra çalar", "elif okula gider", "at adamı düşürdü", "hidrasyon nedir", "ambulans sireni denizde duyulur", "melek teyze yere düştü", "melek gibi kız", "satırı yazan çocuk", "goblin gibi gülen adam"]) assert.equal(cagGorunumu(konu), "", konu);
});

test("atın üstündeki adam, orka, hemşire Melek ve Hidra adası masal varlığı değildir (denetimin bulduğu eşleşmeler, 52. paket)", () => {
  for (const konu of ["Beyaz at adamın omzuna başını koyar", "At adamla birlikte yaşlanır", "At adamı düşürür", "Orka yavrusunu kurtarır", "Orka balinası", "Orka sahile vurdu", "Hemşire Melek yere düşen hastayı kaldırır", "Hidra adasındaki eşek", "Trol teknesi ağını çeker", "İnternet trolü yakalandı"]) assert.equal(cagGorunumu(konu), "", konu);
  for (const [konu, iz] of [["sentor ormanda koşar", /kestane rengi bir at/u], ["yarı at yarı adam okçu", /kestane rengi bir at/u], ["orklar köye saldırır", /alt çenesinden/u], ["melek yere iner", /tüylü kanat/u], ["melek gökten indi", /tüylü kanat/u], ["hidra mağarada uyanır", /üç uzun boynu/u], ["trolü yenen çocuk", /üç metre/u]]) assert.match(cagGorunumu(konu), iz, konu);
});

test("çağı söylenmeyen ama yalnız eskide geçen konu kendi çağında geçer; bugünün sözleri geçmişe çekilmez (53. paket)", () => {
  for (const [konu, desen] of [
    ["kral kılık değiştirip halkın arasına giriyo", /masal çağı, ortaçağ/], ["hizmetçi kız prenses oluyo", /masal çağı/], ["soytarı kralı güldürüyo", /masal çağı/], ["şatoda düğün", /masal çağı/],
    ["kale kuşatması", /ortaçağ: yüksek taş surlu kale/], ["surlara tırmanan asker", /ateşli silah, kamuflaj/], ["zindandaki adam", /ortaçağ/], ["iki ordu savaşıyo", /ortaçağ/],
    ["sultanın kızı", /klasik Osmanlı/], ["kadı hırsızı yargılıyo", /klasik Osmanlı/], ["saray terzisi", /klasik Osmanlı/], ["ulak mektup taşıyo", /klasik Osmanlı/],
    ["tulumbacılar yangına koşuyo", /tulumbacılar kısa beyaz keten/], ["ilk tren istanbula geliyo", /1880'lerin İstanbul'u/], ["atatürkün çocukluğu", /1890'ların Selanik'i/], ["atatürk çocuklarla konuşuyo", /1919-1938/],
    ["mamut avı", /Taş Devri/], ["ilk ateşi yakan insan", /Taş Devri/], ["mağara resmi çizen çocuk", /Taş Devri/], ["hun çocuğu ata biniyo", /eski Türk bozkırı/],
    ["maya tapınağı", /Orta Amerika/], ["inka çocuğu", /And Dağları/], ["çin imparatorunun bülbülü", /15\. yüzyıl Çin'i/], ["çin seddinde nöbetçi", /15\. yüzyıl Çin'i/], ["kızılderili çocuk kartalla konuşuyo", /1850'lerin/], ["siperde mektup yazan asker", /1915 dolayları/],
  ]) assert.match(cagGorunumu(konu), desen, konu);
  for (const konu of [
    "küçük prens", "ay prensesi", "aslan kral", "arı kraliçesi", "kraliçe arı", "satrançta kralı koruyan çocuk", "pop kralı konserde", "kral gibi yaşayan adam", "prenses gibi giyinen kız", "prenses kostümü diken anne", "prens adalarında bisiklet", "güzellik kraliçesi", "kral dairesinde kalan adam", "terk edilmiş şato",
    "kadıköyde yağmur", "kadıncağız evinde", "vezirini kaybeden satranççı", "siper alan polis", "zindan oyunu oynayan çocuk", "surlarda fotoğraf çeken turist", "doğu ekspresi", "maya tutmuyo", "maya ve köpeği", "inkar eden adam", "aztek altını bulan kaşif", "çin lokantası", "tulumba tatlısı",
    "ilk insan marsta", "kampta ilk ateşi yakan çocuk", "buzda donmuş mamut", "mamut yavrusu bulan çocuk", "kızılderili kostümü giyen çocuk", "firavun mezarını bulan çocuk",
  ]) assert.equal(cagGorunumu(konu), "", konu);
  assert.equal(cagYili("siperde mektup yazan asker"), 1915);
  assert.equal(cagYili("kralın kızı kayboluyo"), 1000);
});

test("Türk tarihi ve uzak ülke konuları kendi çağında geçer; bugünün sözleri geçmişe çekilmez (54. paket)", () => {
  for (const [konu, desen] of [
    ["çin prensesi bozkırda", /15\. yüzyıl Çin'i/], ["japon prensesi", /eski Japonya/], ["mısır prensesi", /eski Mısır/], ["çanakkalede su taşıyan çocuk", /1915 Çanakkale/], ["inönü savaşında asker", /1921 Anadolu'su/], ["izmirin kurtuluşu", /1921 Anadolu'su/], ["bamsı beyrek", /eski Türk bozkırı/],
    ["efe dağdan iniyo", /Ege dağları/], ["ilk kadın pilot", /açık kokpitli/], ["harf devriminde okuma öğrenen nine", /kara tahta/], ["sadabadda eğlence", /1720 dolayı/], ["dadaloğlu", /kıl çadır/], ["ahi evran", /13\. yüzyıl/], ["bizanslı bekçi", /Konstantinopolis/], ["roma köylüsü", /eski Roma/],
    ["çatalhöyükte ekmek pişiren kadın", /MÖ 7000/], ["buz devrinde göç eden aile", /Taş Devri/],
  ]) assert.match(cagGorunumu(konu), desen, konu);
  for (const konu of ["çanakkalede tatil yapan aile", "efe okula gidiyo", "efe dağda kayboluyo", "sabiha gökçen havalimanında", "bizans parası bulan çocuk", "buz devri filmi izleyen çocuk", "romada dondurma yiyen kız", "çatalhöyükte kazı yapan arkeolog", "mısır tarlasında çalışan kız"]) assert.equal(cagGorunumu(konu), "", konu);
});

test("Osmanlı, kale ve köle konuları kendi çağında; bugünkü savaş, turist ve benzetme geçmişe çekilmez (54. paket)", () => {
  for (const [konu, desen] of [
    ["Osmanlı okçusu", /1700'lerin Osmanlı/], ["17. yüzyıl Osmanlı meyhanesinde hamal", /1700'lerin Osmanlı/], ["Saray yolunda koşan Osmanlı haberci çocuk", /1700'lerin Osmanlı/], ["osmanlı postacısı", /1700'lerin Osmanlı/], ["piramit işçisinin oğlu", /eski Mısır/], ["surların önünde nöbet tutan asker", /ortaçağ: yüksek taş surlu/],
    ["kalede nöbet tutan asker", /ortaçağ/], ["Kılıcını bileyen asker", /ortaçağ/], ["Kaleden kaçan esir", /ortaçağ/], ["celladın son günü", /ortaçağ/], ["Zincirleri kıran köle", /yara ve kırbaç gösterilmez/],
    ["istanbul'a gelen ilk tren", /1880'lerin/], ["çin seddi'nde nöbet tutan asker", /15\. yüzyıl Çin'i/], ["siperde mektup yazan asker", /1915/],
  ]) assert.match(cagGorunumu(konu), desen, konu);
  for (const konu of [
    "ukrayna'da siperde asker", "siperde drone bekleyen asker", "köle gibi çalışan adam", "telefonun kölesi olan genç", "kale kapısında duran turist", "surların dibinde çay satan adam", "surların üstünde gezen turist", "asker kılıç balığı yiyo",
    "osmanlı sokak lezzetleri", "osmanlıca öğrenen çocuk", "kalesini kaybeden kaleci", "penaltı bekleyen kaleci kale kapısında", "cellat çeşmesi",
  ]) assert.equal(cagGorunumu(konu), "", konu);
  for (const konu of ["ay'da yürüyen ilk insan kim", "ayda yürüyen ilk insan", "aya ilk giden insan"]) assert.equal(olayKonusu(konu), "Ay'a ilk ayak basan insan", konu);
  assert.equal(olayKonusu("ayda yürüyen adam"), "");
});

test("ortaçağ kralının kolunda saat olmaz; bir saat sonra, kum saati ve sonraki çağlar serbesttir (294. deneme)", () => {
  const K = "kral kılık değiştirip halkın arasına giriyo";
  for (const m of ["Bir asker kralın bileğindeki saati fark eder.", "Ceketin altından parlayan altın saat görünür.", "Kral kol saatini çıkarır.", "Cebinden köstekli saatini çıkarır."]) assert.match(cagDisiSoz(K, [m]), /saat/, m);
  for (const m of ["Kral bir saat bekler.", "Masadaki kum saati akar.", "Kralın bileğinde altın bilezik parlar, bir saat sonra döner.", "Kolundaki ağrı bir saatte geçer.", "Kolunu saatlerce tutar."]) assert.equal(cagDisiSoz(K, [m]), "", m);
  assert.equal(cagDisiSoz("1950'lerde terzi", ["Bileğindeki saate bakar"]), ""); assert.equal(cagDisiSoz("sultanın kızı", ["Cebinden altın saatini çıkarır"]), "");
  const q = cagaUygun({ karakter: "A young king in a patched coat", dunya: "", sahneler: [{ prompt: "A gold watch gleams. He hides the wristwatch." }] }, K);
  assert.equal(q.sahneler[0].prompt, "A gold bracelet gleams. He hides the bracelet.");
});

test("Efeler ilçesi bugünün yeridir, dağdaki efe kendi çağındadır (55. paket denetimi)", () => {
  assert.doesNotMatch(cagGorunumu("efeler ilçesinde pazar") || "", /Ege dağları/); assert.match(cagGorunumu("efeler dağdan iniyor") || "", /1900'lerin Ege dağları/);
});

test("tarih, savaş, klasik roman ve ünlü kişi kendi çağı ve tek yüzüyle tanınır (71. paket)", () => {
  for (const [konu, iz] of [["Plevne savunması", /1877/], ["kosova meydan muharebesi", /1390/], ["mohaç", /fitilli uzun tüfek/], ["pablo picasso", /stocky man in his 50s/], ["frida kahlo", /braided black hair/], ["osman hamdi bey", /red fez/], ["kaplumbağa terbiyecisi", /beş kaplumbağa/], ["ömer hayyam", /1080 İsfahan/], ["sefiller", /1823 Fransa/], ["define adası", /koltuk değnekli/], ["kaşağı", /demir at tarağı/], ["pembe incili kaftan", /yere serip üstüne oturur/], ["araba sevdası", /iki atlı araba/], ["rodos heykeli", /both feet together/], ["laika", /folded brown ears/], ["alp arslan", /1071/], ["hunlar", /keçe çadır/], ["yazının icadı", /kil tablet/], ["bizans", /Konstantinopolis/], ["hermes", /kanatlı sandalet/], ["osiris", /yeşil tenli/], ["apollo", /1969/]]) assert.match(cagi(konu)?.gorunum || "", iz, konu);
  for (const konu of ["forsa giren adam", "beyaz diş macunu", "çalıkuşu yuvası", "plevne lokantası", "waterloo köprüsü", "chopin dinleyen kız", "anastasya adlı kız", "frida adlı kedi", "artemis roketi", "hermes çanta", "neronik", "bencil devlet", "dönüşüm", "küçük kadınlar hamamı", "picasso müzesi", "karun kadar zengin adam", "penisilin iğnesi"]) assert.equal(cagi(konu), null, konu);
  for (const x of CAGLAR) assert.ok(x[1].length <= 420, x[1].slice(0, 60));
});

test("adı hz denmeden, çift olarak anılan kutsal kişi çizilmez; aynı adlı insanlar çizilir (71. paket)", () => {
  for (const konu of ["adem ile havva", "habil ile kabil", "yusuf ile züleyha", "ibrahim ile nemrut", "musa ile firavun", "meryem ana"]) { assert.match(cagi(konu)?.gorunum || "", /hiçbir karede çizilmez/, konu); assert.equal(gizliKisi(konu)?.encok, 0, konu); }
  assert.ok(gizliKisi("yusuf ile züleyha").iz.test("yusuf kuyudan çıkar"));
  for (const konu of ["ibrahim ile yusuf kardeşler", "musa ile yusuf okula gidiyor", "adem ile ayşe", "meryem ana evi"]) assert.equal(gizliKisi(konu), null, konu);
});

test("Nasreddin Hoca'nın dört fıkrası adıyla tanınır, sözcükleri başka işte geçen konu fıkra sayılmaz (71. paket)", () => {
  for (const [konu, iz] of [["kazan doğurdu", /öldüğüne inanmıyor musun/], ["ye kürküm ye", /ye kürküm ye/], ["parayı veren düdüğü çalar", /düdüğü çalar/], ["nasreddin hoca ipe un seriyor", /ipe un da serilir/]]) assert.match(taninanOlay(konu)?.olgular[4] || "", iz, konu);
  for (const konu of ["kazan kazan", "para dolu çanta ve düdük", "kürk giyen kedi", "un ve ip", "ipten düşen un çuvalı"]) assert.equal(taninanOlay(konu), undefined, konu);
});

test("yeni eserin kahramanı özgün bir kahramana döner, eski eserin adı kalır (71. paket)", () => {
  for (const [konu, iz] of [["ince memed", /başkaldıran genç köylü/], ["hababam sınıfı", /yatılı okul sınıfı/], ["martı jonathan", /en yükseğe uçmak isteyen martı/], ["simyacı", /genç çoban/], ["nelson mandela", /serbest kalan önder/]]) assert.match(ozgunAd(konu).toLocaleLowerCase("tr"), iz, konu);
  for (const konu of ["simyacının laboratuvarı", "çavdar tarlası", "yaşlı adam denize bakıyor", "aslan kralı selamlıyor", "sefiller", "çalıkuşu"]) assert.equal(ozgunAd(konu), konu);
});

test("bugünkü köprü ve adı taşıyan yer kişinin çağına götürmez, köprü kendi biçimiyle gelir (71. paket)", () => {
  for (const konu of ["yavuz sultan selim köprüsü", "mevlana kavşağı", "einstein saçlı adam"]) assert.ok(!cagi(konu), konu);
  for (const konu of ["boğaz köprüsü", "yavuz sultan selim köprüsü", "çanakkale köprüsü"]) assert.match(yerGorunumu(konu), /suspension bridge hung on thin cables/, konu);
  assert.match(yerGorunumu("istanbul boğazı"), /waterside mansions/);
  assert.ok(cagi("fatih sultan mehmet"));
});

test("yaşayan ya da yakın dönemde yaşamış ünlünün, oyunun ve dizinin yerine özgün biri yazılır; sıradan ad ve sözcük olduğu gibi kalır (72. paket)", () => {
  for (const [konu, yeni] of [["mauro icardi gol atıyor", "Usta futbolcu gol atıyor"], ["Sezen Aksu'ya çiçek veren çocuk", "Sahnede parlayan kadın şarkıcıya çiçek veren çocuk"], ["Cem Yılmaz'ın gösterisi", "Neşeli komedyenin gösterisi"], ["Filenin Sultanları'nın zaferi", "Kadın voleybolcuların zaferi"], ["Aziz Sancar'a mektup yazan kız", "Azimli bilim insanına mektup yazan kız"], ["Aziz Sancar'ın laboratuvarı", "Azimli bilim insanının laboratuvarı"], ["muhammed ali ringde", "Usta boksör ringde"], ["Tarkan'dan imza isteyen çocuk", "Sahnede parlayan erkek şarkıcıdan imza isteyen çocuk"], ["michael jackson", "Sahnede parlayan erkek şarkıcı"], ["steve jobs", "Siyah kazaklı mucit"], ["Erdoğan", "Devlet adamı"], ["nazım hikmet", "Usta şair"],
    ["minecraft'ta ev yapan çocuk", "Bloklardan kurulu dünyada ev yapan çocuk"], ["pubg oynayan çocuk", "Bilgisayar oyunu oynayan çocuk"], ["pubg", "Issız adaya inen yüz yarışmacı"], ["la casa de papel'in maskesi", "Maskeli soygun ekibinin maskesi"], ["kuruluş osman", "Osman Gazi"], ["squid game", "Çocuk oyunlarıyla yarışan borçlu insanlar"]]) assert.equal(ozgunAd(konu), yeni, konu);
  for (const konu of ["büyük bir hadise yaşandı", "öğretmen ceza verdi", "ceza", "tarkan sabah erken kalktı", "ahmet kaya köyde koyun güdüyor", "Ahmet Kaya adında bir çiftçi", "Muhammed Ali adlı çocuk", "muhammed ali okula başladı", "pelerinli çocuk", "salah dede namaz kılıyor", "erdoğan amca bakkalda", "özgür özel bir kuş", "Madonna tablosu çalınıyor", "vehbi koç müzesi", "adnan menderes havalimanı", "turgut özal köprüsü", "Hawking radyasyonu nedir", "kenan yıldız manavda", "kaptan nemo", "survivor olmak isteyen adam", "martin luther king", "Mehmet Akif Ersoy", "Atatürk"]) assert.equal(ozgunAd(konu), konu, konu);
  for (const [konu, iz] of [["köroğlu", /pale gray horse/], ["mehmet akif ersoy", /1921 kışı Ankara/], ["orhan veli", /beige raincoat/], ["sabahattin ali", /round thin-rimmed glasses/]]) assert.match(cagGorunumu(konu), iz, konu);
  for (const konu of ["mehmet akif lisesi", "köroğlu dağlarında kamp", "orhan veli parkı"]) assert.equal(cagGorunumu(konu), "", konu);
});

test("soyadı günlük bir söz olan ünlünün adı sıradan cümleyi bozmaz; tek başına, büyük harfle ya da işiyle anılınca ünlüdür (denetimin okuması, 2 Ocak)", () => {
  for (const konu of ["Halil mutlu bir çocuktu", "halil mutlu bir çocuktu", "Naci görür görmez koşar", "Zehra güneş doğarken uyandı", "Şenol güneş batarken balık tutuyor", "Beren saat kaçta gelir", "Okan buruk bir gülümsemeyle", "Ahmet ümit dolu bir mektup yazıyor", "Murat boz atına bindi", "Vehbi koç besler", "Tarık akan suya baktı", "Arda güler ve koşar", "Hakan şükür eder", "Şener şen bir adam", "Filiz akın akın gelen kuşları izliyor", "Tolga çevik bir sporcu", "Aykut kocaman bir taş buldu", "elif şafak sökerken yola çıktı", "orhan pamuk tarlasında çalışıyor", "Turgut uyar kurallara", "Mete gazoz içiyor", "mete gazoz kapağını açıyor", "Aleyna tilki gördü", "Cem karaca yavrusu buldu", "Cem yılmaz bir savaşçı", "zeki müren balığı", "Mansur yavaş yavaş yürüyor", "Mansur yavaş adımlarla tırmanıyor", "Kenan doğulu bir genç", "Yılmaz güneye gidiyor", "Yılmaz güney kutbuna yürüyor", "Eda erdem sahibi bir kız", "İsmail kartal besliyor", "ismail kartal gibi uçmak istiyor", "Ebrar karakurt görünce bağırdı", "Müge anlı şanlı bir düğün istiyor", "Devlet bahçeli okul yaptı", "Zeynep bastık gaza", "Aziz nesin sen", "Fatih terim akıyor dedi", "HALİL MUTLU BİR ÇOCUKTU", "Halil Mutlu Bir Çocuktu", "Okan buruk bir gülümsemeyle maçı izledi", "Zehra güneş batana kadar maç yaptı", "Hasan can kaya tırmanıyor", "Murat bardakçı dükkanında", "Beren saat sekizde sinemaya gidiyor", "Halil mutlu ve Ayşe ile oynuyor", "Arda güler geçer"]) assert.equal(ozgunAd(konu), konu, konu);
  for (const [konu, yeni] of [["halil mutlu", "Rekor kıran kısa boylu halterci"], ["Halil Mutlu halter kaldırıyor", "Rekor kıran kısa boylu halterci halter kaldırıyor"], ["naci görür deprem", "Yaşlı yer bilimci deprem"], ["Beren Saat bir kafede", "Zarif kadın oyuncu bir kafede"], ["beren saat dizi çekiyor", "Zarif kadın oyuncu dizi çekiyor"], ["şenol güneş maç kazanıyor", "Tecrübeli teknik direktör maç kazanıyor"], ["Murat Boz sahnede", "Sahnede parlayan erkek şarkıcı sahnede"],
    ["vehbi koçun hayatı", "Azimli tüccarın hayatı"], ["Arda güler gol atıyor", "Usta futbolcu gol atıyor"], ["Arda Güler Paris'te", "Usta futbolcu Paris'te"], ["orhan pamuk nobel alıyor", "Usta romancı nobel alıyor"], ["mete gazoz altın madalya kazanıyor", "Keskin gözlü okçu altın madalya kazanıyor"], ["Mansur Yavaş ankarada", "Devlet adamı ankarada"], ["yılmaz güney", "Karizmatik oyuncu"], ["Arda güler ve messi maç yapıyor", "İki usta futbolcu maç yapıyor"], ["cem yılmaz ile arda güler", "Neşeli komedyen ile usta futbolcu"]]) assert.equal(ozgunAd(konu), yeni, konu);
});

test("ilk otomobil ve 1900 İstanbul'u kendi dönemini alır (73. paket)", () => {
  for (const konu of ["ilk otomobil", "bertha benz", "ilk araba yolculuğu", "arabanın icadı"]) assert.match(cagGorunumu(konu), /three-wheeled open carriage/, konu);
  for (const konu of ["istanbul 1900", "1900'lerde istanbul", "osmanlı istanbulu"]) assert.match(cagGorunumu(konu), /atlı tramvay/, konu);
  for (const konu of ["ilk arabasını alan genç", "ilk arabam", "istanbul'da yağmur", "arabayla yolculuk"]) assert.equal(cagGorunumu(konu), "", konu);
});

test("yılı yazılan gelecek kendi dönemini alır; gelecekten bugüne gelen ve 'iki bin beş yüz yıllık' sözü almaz (78. paket)", () => {
  for (const konu of ["2100 yılında istanbul", "2050 yılında aşk", "2040'ta okul", "2050 yılının çiftçisi", "3000 yılında dünya"]) { assert.match(cagi(konu)?.gorunum || "", /^gelecek: bilinen yer tanınır/, konu); assert.match(cagSatiri(konu), /yazılan yıllarda geçer/); assert.equal(cagYili(konu), null, konu); }
  for (const konu of ["2100 yılından gelen mektup", "2100 yılından gelen çocuk", "2500 yıllık zeytin ağacı", "2500 yıl önce", "3000 lira kazanan çocuk", "2026 yılında bir gün", "gelecekteki kendine mektup", "MÖ 2500 yılında mısır", "mö 2300 yılında bir çoban", "M.Ö. 2500 yılında bir köy", "milattan önce 3000 yılında tekerlek", "İsa'dan önce 2500 yılında bir çiftçi"]) assert.doesNotMatch(cagi(konu)?.gorunum || "", /^gelecek/, konu);
  assert.match(cagi("moğollar")?.gorunum || "", /bozkırı/);
});

test("veba, kervan, Viyana kuşatması, icatlar ve yazılan yıl kendi çağında geçer; bugünün sözleri geçmişe çekilmez (82. paket)", () => {
  for (const [konu, yil, iz] of [
    ["kara veba", 1348, /kapalı kepenkler/], ["veba doktoru", 1650, /uzun gagalı deri maske/], ["kervansarayda bir gece", 1300, /yüklü develer/], ["deve kervanı kum fırtınasında", 1300, /yüklü develer/], ["ney üfleyen derviş", 1300, /tall brown felt hat/],
    ["sessizlik yemini eden keşiş", 1200, /monk's habit/], ["viyana kuşatması", 1600, /su dolu hendek/], ["akıncı beyi nehri geçiyor", 1450, /hafif atlılar/], ["mehter takımının en küçüğü", 1550, /beyaz keçe başlık/], ["istiklal savaşında bir çocuk", 1921, /kağnı/],
    ["tekerleği icat eden çocuk", 0, /som ahşap teker/], ["ilk tarım", 0, /Taş Devri/], ["buharlı trenin ilk yolculuğu", 1825, /yüksek bacalı/], ["matbaayı ilk kez gören katip", 1727, /kurşun harf/], ["matbaanın icadı", 1450, /Mainz/], ["cephede yılbaşı ateşkesi", 1914, /karşılıklı çamur siperler/],
    ["çanakkale'de 57. alay", 1915, /Çanakkale/], ["bizans'ta mozaik döşeyen usta", 950, /Konstantinopolis/], ["mısır'da papirüs yapan kız", 0, /eski Mısır/], ["Antik olimpiyatlarda koşan çoban", 0, /antik Yunan/], ["Roma'da gladyatör okulundan kaçan köle", 0, /eski Roma/],
    ["roma nasıl yıkıldı", 0, /eski Roma/], ["osmanlı nasıl kuruldu", 1250, /keçe çadır/], ["osmanlı bekçisi", 1700, /cumbalı/], ["berlin duvarı nasıl yapıldı", 1961, /beton blok/], ["berlin duvarı", 1989, /projektör/], ["telefonun icadı", 1876, /Boston/], ["ilk sinema gösterimi", 1895, /siyah beyaz tren/],
    ["1453", 1453, /taş surlar/], ["16. yüzyılda bir kumaşçı", 1550, /cep saati, tren/], ["1850'de londra", 1850, /gaz lambası/], ["900 yılında bir köy", 900, /düğmeli ceket/], ["1965 yılında köy düğünü", 1950, /ahşap kasalı radyo/], ["1999 yılında deprem", 1990, /tüplü/], ["mö 2500 yılında mısır", 0, /eski Mısır/], ["milattan önce 500 yılında bir çiftçi", 0, /antik çağ/],
  ]) { assert.equal(cagYili(konu), yil, konu); assert.match(cagi(konu)?.gorunum || "", iz, konu); }
  for (const konu of ["karga kervanı", "kervansaray oteli", "derviş amca", "tibetli keşiş dağda", "keşiş yengeci", "manastırı gezen turistler", "ilk bisikletini süren kız", "ilk saatini alan çocuk", "ilk parasını kazanan çocuk", "ilk fotoğrafını çeken kız", "ilk okul", "ilk köpeğim", "kore dizisi izleyen nine", "mali müşavir", "kelt sembolü", "genç osman okula gidiyor", "hürrem teyze pazarda",
    "akıncı forvet gol atıyor", "mağara duvarındaki resmi bulan çocuk", "saatini kaybeden adam", "osmanlı tokadı", "roma nasıl gezilir", "viyana'da bale yapan kız", "yemen kahvesi", "1500 metre koşusu", "saat 1400", "1200 basamak çıkan dede", "1000 tl", "500 yıllık çınar", "1974 model araba", "1890'dan kalma piyano", "antik kentte kaybolan kedi"]) assert.equal(cagi(konu), null, konu);
});

test("1700'den önceki filmde gömlek baştan geçirilir, ayakkabı bağcıksızdır; uzak ülkenin ve bugünün giysisine dokunulmaz (denetimin 15 portresi)", () => {
  const film = (konu, karakter, tarif = "a boy in a gray wool tunic and plain brown leather shoes", prompt = "He walks.") => cagaUygun({ karakter, dunya: "A street.", ikinci: { ad: "o", tarif }, sahneler: [{ prompt }] }, konu);
  const d = film("ortaçağda bir demirci", "A man in his 40s, wearing a long charcoal wool tunic with a high collar, dark brown linen trousers, and worn leather shoes");
  assert.match(d.karakter, /wearing a loose long charcoal wool tunic pulled over the head, dark brown linen trousers, and soft flat brown leather slippers$/);
  assert.equal(d.ikinci.tarif, "a boy in a loose gray wool tunic pulled over the head and soft flat brown leather slippers");
  assert.deepEqual(cagaUygun(d, "ortaçağda bir demirci"), d, "ikinci geçişte değişmez");
  const kral = film("kral kılık değiştirip halkın arasına giriyor", "A man in his 30s, wearing a charcoal wool jacket with amber patches, and worn brown leather boots", undefined, "He pulls his jacket tight.");
  assert.match(kral.karakter, /a loose charcoal wool tunic with amber patches, pulled over the head, and worn brown leather boots/); assert.equal(kral.sahneler[0].prompt, "He pulls his tunic tight.");
  assert.match(film("sessizlik yemini eden keşiş", "A monk in his 60s, wearing a brown wool robe and plain brown leather shoes").karakter, /a brown wool monk's habit with a rope belt and plain brown leather sandals$/);
  assert.match(film("Diyojen Büyük İskender'e gölge etme diyor", "A man in his 60s wearing a long white linen robe, sandals").karakter, /robe draped over one shoulder, sandals$/);
  for (const [konu, k] of [["samuray", "A man wearing a navy cotton tunic with a high collar, leather shoes"], ["yaşlı balıkçı", "A man wearing a gray wool tunic, brown leather shoes"], ["1850'de londra", "A man wearing a wool jacket, brown leather shoes"], ["ortaçağda bir demirci", "A man wearing a leather tunic, brown leather boots"]]) assert.equal(film(konu, k).karakter, k, konu);
  assert.match(cagGorunumu("kara veba"), /düğme, cep, bağcık ve kol saati yoktur/); for (const k of ["samuray", "1850'de londra", "yaşlı balıkçı"]) assert.doesNotMatch(cagGorunumu(k), /bağcık ve kol saati/, k);
});

test("çağ ile olay satırı aynı yeri anlatır: Pers kralı masal şatosunda, Kubilay çadırda, Timur savaş alanında, saba kraliçesi şatoda çıkmaz (82. paket)", () => {
  for (const [k, soz] of [["kral darius ve aslan", /^antik Pers/], ["kral dareios", /^antik Pers/], ["kubilay han", /^1280 dolayı Çin/], ["timur", /^1400 dolayı Semerkant/], ["timur ordusuyla ankara savaşı", /^1402 Anadolu/], ["ankara savaşı yıldırım", /^1402 Anadolu/], ["ilk imparator", /^MÖ 220 Çin/], ["herostratos", /^MÖ 550 Efes/], ["parşömen", /^antik Bergama/],
    ["kraliçe saba", /^kutsal kişinin kendisi hiçbir karede çizilmez/], ["saba melikesi", /^kutsal kişinin kendisi/], ["terracotta ordusu", /çömlek atölyesi/], ["kral ve soytarı", /^masal çağı/]]) assert.match(cagi(k)?.gorunum || "", soz, k);
  for (const k of ["kubilay adında bir çocuk", "timur dede satranç oynuyor", "sabah kahvesi", "parşömen kağıda harita çizen çocuk"]) assert.equal(cagi(k)?.gorunum || "", "", k);
  assert.doesNotMatch(cagi("napolyon").gorunum, /beyaz ata biner/); // Alp geçidinde katırın sırtındadır
});

test("sarıklı çağda yetişkin erkek başı açık gezmez, yeniçeri ak keçe külah giyer; çocuk, kadın ve başı örtülü olan değişmez (83. paket)", () => {
  const p = (karakter, ikinci) => ({ karakter, ikinci: { ad: "x", tarif: ikinci || "" }, dunya: "A stone fortress.", sahneler: [{ prompt: "He leans on the wall." }] });
  const k = (konu, karakter) => cagaUygun(p(karakter), konu).karakter;
  assert.match(k("kanije kalesini savunan tiryaki hasan paşa", "A man in his late 40s, sturdy build, wearing a gray wool tunic"), /^A man in his late 40s in a plain white cloth turban, sturdy build/);
  assert.match(k("17. yüzyıl Osmanlı meyhanesinde hamal", "A 65-year-old man, tall and gaunt, wearing a long tunic"), /^A 65-year-old man in a plain white cloth turban,/);
  // Avrupalı şövalyeye, keşişe sarık takılmaz (denetim, 84. paket).
  for (const [konu, tarif] of [["Rodos kuşatması", "A man in his 40s with a gray beard, wearing a steel breastplate and a red cloak"], ["Malta şövalyesi kalesini savunuyor", "A man in his 40s, a knight with a white cross on his tunic"], ["istanbul'un fethi", "A man in his 50s, a Byzantine guard in chain mail"]]) assert.doesNotMatch(k(konu, tarif), /turban/, konu);
  assert.match(k("patrona halil isyanı", "A man in his 40s, lean, wearing a brown vest"), /turban/); // 1730: 1826'ya dek sarık
  assert.match(k("mohaç savaşında bir yeniçeri", "A man in his 20s, lean, wearing a red coat"), /tall white felt cap/);
  assert.match(cagaUygun(p("A 9-year-old boy in a linen shirt", "An elderly man with a white beard and a brown robe"), "padişahın sarayında kaybolan çocuk").ikinci.tarif, /turban/);
  for (const [konu, tarif] of [["kanije kalesini savunan tiryaki hasan paşa", "A man in his 70s with a large white turban and a red kaftan"], ["padişahın resmini yapan kız", "A woman in her early 20s, slender, in a green kaftan"], ["padişahın çırağı", "A 10-year-old boy, small and lean, in a loose ochre shirt"], ["padişahın çırağı", "A man in his ten years, small and lean, in a loose ochre shirt"], ["parkta oturan adam", "A man in his 40s, lean, in a blue coat"], ["kral arthur ve kılıç", "A man in his 40s, lean, in a red cloak"]])
    assert.doesNotMatch(k(konu, tarif).replace("large white turban", ""), /turban|felt cap/, konu);
  assert.match(cagGorunumu("kanije kalesi"), /kaftan tied with a wide cloth sash/);
  assert.match(cagGorunumu("kral arthur ve kılıç"), /loose gray wool tunic/);
});

test("85. paket: kadınları örtülü gezen çağda yetişkin kadın başı açık çizilmez; çocuk, kraliçe, Avrupalı ve bugünün kadını değişmez", () => {
  const k = (konu, karakter) => cagaUygun({ karakter, dunya: "A stone street.", sahneler: [{ prompt: "She walks." }] }, konu).karakter;
  assert.match(k("1900 istanbul sokaklarında bir kadın", "A woman in her early 30s, slender, long dark hair, wearing a gray coat"), /^A woman in her early 30s in a light white headscarf, slender/);
  assert.match(k("eski istanbul'da simit satan kadın", "An elderly woman with a lined face, wearing a brown dress"), /^An elderly woman in a light white headscarf with/);
  for (const [konu, tarif] of [["1900 istanbul sokaklarında bir kız", "A 9-year-old girl with braided hair, in a blue dress"], ["1900 istanbul sokaklarında bir kadın", "A woman in her 40s, a French queen in a silk gown"], ["1900 istanbul sokaklarında bir kadın", "A woman in her 30s, an English traveler in a straw-colored coat"], ["1900 istanbul sokaklarında bir kadın", "A woman in her 40s with a thin veil over her hair"], ["parkta oturan kadın", "A woman in her 30s, slender, in a red coat"], ["kral arthur ve kılıç", "A woman in her 30s, slender, in a red cloak"], ["1950'lerde istanbul'da bir kadın", "A woman in her 30s, slender, in a red coat"]])
    assert.doesNotMatch(k(konu, tarif), /headscarf/, `${konu} ${tarif}`);
});

test("84. paket: buluş filmi kendi yılında geçer, yılı konuda yazmasa da bugünün eşyası çıkar", () => {
  for (const [konu, yil] of [["asansörün icadı", 1854], ["samuraylar kimdi", 1600], ["vikingler boynuzlu miğfer takar mıydı", 1000], ["mumyanın laneti", 1922], ["türkiye'nin ilk arabası", 1961], ["ilk türk filmi", 1914], ["mikrofonun icadı", 1878], ["istanbul nasıl fethedildi", 1453], ["Uzaya çıkan ilk insan", 1961], ["ilk cep telefonu", null], ["ilk e-posta", 1971], ["tutankamon'un mezarı", 1922], ["konservenin icadı", 1810], ["mumun icadı", 0], ["ampulün icadı", 1879], ["ateşin keşfi", 0], ["ilk aşk", null], ["asansörde kalan adam", null]]) assert.equal(cagYili(konu), yil, konu);
  const p = { karakter: "a young man with short brown hair, in a gray wool tunic and brown leather shoes", dunya: "A workshop with an electric lamp.", sahneler: [{ prompt: "He opens a zipped plastic bag under a light bulb." }] };
  const a = cagaUygun(p, "asansörün icadı");
  assert.doesNotMatch(JSON.stringify(a), /zipped|plastic|light bulb|electric/);
  assert.match(cagaUygun(p, "mumun icadı").karakter, /pulled over the head/);
  assert.equal(cagaUygun(p, "asansörde kalan adam"), p);
  // "Tutankamon'un mezarı" 1922 kazısıdır: dünya eski Mısır sarayı değildir; cevap zaten yazıldığı için görünüş bir daha söylenmez.
  assert.doesNotMatch(cagGorunumu("tutankamon'un mezarı"), /eski Mısır/);
  assert.match(cagGorunumu("mumun icadı"), /düğme, cep/);
});
