// Kahramanı eşya ya da gök cismi olan konular (video/telegram/canli_esya.js). 349. yerel deneme: "uykusu kaçan ay" filmi bir saat tamircisini anlattı, ay hiç görünmedi.
import test from "node:test";
import assert from "node:assert/strict";
import { CANLI_ESYA_IZI, canliEsya, canliGorunum, canliKadraj, canliKural, canliSatir, canliTarif, gorunmeyenEsya } from "../video/telegram/canli_esya.js";
import { konununIsi } from "../video/telegram/yontem.js";

test("eşyanın başına insan huyu gelince kahraman odur; olağan söz, insan ve insan adı öyle sayılmaz", () => {
  for (const [konu, ad] of [["uykusu kaçan ay", "ay"], ["Yağmak istemeyen bulut", "bulut"], ["denizden korkan tekne", "tekne"], ["denize aşık olan dağ", "dağ"], ["güneşi kıskanan ay", "ay"], ["eşini arayan ayakkabı", "ayakkabı"], ["küçük tohumun büyük hayali", "tohum"],
    ["ay ile yıldızın dostluğu", "ay"], ["inatçı kalem", "kalem"], ["terk edilmiş ev ağlıyor", "ev"], ["küçük sandalın büyük yolculuğu", "tekne"], ["yalnız ay", "ay"], ["aşık olan robot", "robot"], ["fırından kaçan ekmek", "ekmek"], ["küçük yıldızın dileği", "yıldız"], ["ayın rüyası", "ay"], ["karanlığa küsen deniz feneri", "deniz feneri"], ["köprünün rüyası", "köprü"],
    ["parlamayan yıldız", "yıldız"], ["uçamayan uçurtma", "uçurtma"], ["ipinden kaçan balon", "balon"], ["sahibini terk eden gölge", "gölge"], ["öksüren volkan", "volkan"], ["küçük uçağın ilk uçuşu", "uçak"], ["susan zil", "çan"], ["sesini kaybeden çan", "çan"]]) assert.equal(canliEsya(konu)?.ad, ad, konu);
  for (const konu of ["mutlu ev", "asi nehir", "öfkeli deniz", "öfkeli dalgalar", "deniz aşık oldu", "deniz ağlıyor", "yıldızın hayali", "genç yıldız", "yalnız ağaç", "yalnız ev", "yolunu kaybeden gemi", "kaçan tren", "kaçan balon", "ağlayan heykel", "konuşan telefon", "uyuyan volkan", "öfkeli volkan", "uyuyan dev", "çalışmayan saat", "yanmayan lamba", "uçamayan kuş", "sesini kaybeden şarkıcı", "gölgesini kaybeden adam", "yolcusunu arayan taksi",
    "ağlayan çocuk ve ay", "ay ışığında dans eden çift", "denizi özleyen kaptan", "trenden korkan kız", "karanlıktan korkan çocuk", "korkak tavşan", "inatçı eşek", "mutlu prens", "kaybolan saat", "duran saat", "ay neden parlıyor", "güneş tutulması", "ekmek arayan çocuk", "oyuncak isteyen çocuk", "uçmak isteyen penguen", "küçük evin sırrı", "kalem kılıçtan keskindir", "", null]) assert.equal(canliEsya(konu), null, String(konu));
});

test("eşya kahramanın satırı kendi görünüşünü anlatır; yüzü zaten yazılan satır kalır", () => {
  const satir = (k) => canliSatir(k, konununIsi(k), konununIsi);
  for (const [konu, iz] of [["uykusu kaçan ay", /gözleri yarı kapalı/], ["yağmak istemeyen bulut", /^Bulut kabarık/], ["denizden korkan tekne", /^Teknenin yüzü burnundadır/], ["uçmaktan korkan uçak", /^Uçağın yüzü burnundadır/], ["çalınmak isteyen piyano", /çalan insan görünmez/], ["ağlayan bulut", /^Yüzü kendi gövdesindendir/],
    ["konuşan ağaç", /^Yüzü kendi kabuğundan/], ["aşık olan robot", /^Robotun yüzü metaldir/], ["laboratuvardan kaçan robot", /^Robot metal ve eklemlidir/], ["terk edilmiş ev ağlıyor", /^Yapının yüzü kendi duvarındandır/]]) assert.match(satir(konu), iz, konu);
  assert.match(satir("güneşe küsen ay"), /^Ay gökte.*Güneş tepenin ardından/); // öteki de canlıdır
  assert.doesNotMatch(satir("denizi görmek isteyen tren"), /Deniz kıyıdan/); // deniz yalnız yerdir
  for (const konu of ["denizi özleyen kaptan", "kırık ayna", "gemi batıyor"]) assert.equal(satir(konu), konununIsi(konu), konu);
  for (const x of JSON.parse(CANLI_ESYA_IZI().split("\n")[0])) { assert.ok(x[3].length <= 345, `${x[0]} ${x[3].length}`); assert.ok(!/["“”]/.test(x[3]), x[0]); }
});

test("yazara ve görüntü yazarına kahramanın eşyanın kendisi olduğu söylenir; olaylarda görünmeyen eşya yakalanır", () => {
  assert.match(canliKural("uykusu kaçan ay"), /kahramanı konudaki ay KENDİSİDİR.*elle yapılan iş yazılmaz/);
  assert.match(canliKural("güneşe küsen ay"), /Konudaki öteki \(güneş\) da canlıdır/);
  assert.match(canliTarif("yağmak istemeyen bulut"), /the cloud.*insan yüzü, saç, deri ve giysi yazılmaz/);
  assert.match(canliGorunum("korkak fener"), /pixar/);
  for (const f of [canliKural, canliTarif, canliGorunum]) assert.equal(f("denizi özleyen kaptan"), "");
  const olaylar = (...x) => x.map((olay) => ({ olay }));
  assert.equal(gorunmeyenEsya("uykusu kaçan ay", olaylar("Genç saat tamircisi masada paslı saatin parçalarını ayırır.", "Tamirci feneri sarsar, içindeki yayı fark eder.", "Tamirci yayı fenere takar, fener parlar.")), "ay");
  assert.equal(gorunmeyenEsya("uykusu kaçan ay", olaylar("Ay çatıların üstünde bir yana yatar.", "Ay buluta yaslanır, ışığı kısılır.", "Çocuk pencerede gülümser.")), "");
  assert.equal(gorunmeyenEsya("denizi özleyen kaptan", olaylar("Kaptan iskelede yürür.")), "");
});

test("beli olmayan kahraman bel planına alınmaz: ay bütün olarak, yanındaki çocukla görünür (353. deneme)", () => {
  const ay = "A large pale moon with a textured surface forming a weary face, heavy eyelids", bel = "It lowers the cloud over the little boy. Waist-up medium shot, both faces in the frame, 35mm film.";
  assert.match(canliKadraj(bel, "uykusu kaçan ay", ay, ["little boy"]), /Medium wide shot, the whole moon and the little boy in the frame, 35mm film\.$/);
  // Yan karakterin adını yapay zekâ yazar: içindeki yıldız, açık ayraç kalıbı bozmaz (denetim, #1165).
  assert.match(canliKadraj("The **cat** sits by the moon. Waist-up medium shot, 35mm film.", "uykusu kaçan ay", ay, ["**cat**"]), /the whole moon and the cat in the frame/);
  for (const ad of ["dog (Rex", "robot [x", "*", "a+", undefined]) assert.match(canliKadraj("It sighs. Waist-up medium shot, 35mm film.", "uykusu kaçan ay", ay, [ad]), /the whole moon in the frame/, String(ad));
  assert.match(canliKadraj("It sighs. Waist-up medium shot, 35mm film.", "uykusu kaçan ay", ay), /Medium shot, the whole moon in the frame, 35mm film\.$/);
  const ucurtma = "A diamond-shaped kite made of taut, vibrant yellow paper with two large painted eyes"; // 355. deneme
  assert.equal(canliKadraj("It leans into the wind. Waist-up medium shot showing the kite and the little boy's hands holding the string.", "uçamayan uçurtma", ucurtma, ["little boy"]), "It leans into the wind. Medium wide shot showing the kite and the little boy's hands holding the string.");
  // Kahraman yine de insan yazıldıysa, konu insanın konusuysa ya da eşyanın beli ve kolu varsa çekim yerinde kalır.
  for (const [metin, konu, karakter] of [[bel, "uykusu kaçan ay", "An old man looking at the moon"], [bel, "yaşlı balıkçı", "An old fisherman"], [bel, "uyuyamayan robot", "A small robot with two arms"], ["A waist-up medium shot captures the moon.", "uykusu kaçan ay", ay]]) assert.equal(canliKadraj(metin, konu, karakter, ["little boy"]), metin, konu);
});

test("eşya kahraman tam cümleyle yazılınca da tanınır; kitabın hikâyesi, gemilerin gezisi ve ateş böceği öyle sayılmaz (77. paket)", () => {
  for (const [konu, ad] of [["minik bulut yağmur yağdırmayı öğreniyor", "bulut"], ["yalnız fener gemileri selamlıyor", "lamba"], ["kardan adam yazı görmek istiyor", "kardan adam"], ["yağmur damlası denize ulaşmak istiyor", "damla"], ["unutulan çorap eşini arıyor", "ayakkabı"], ["saat zamanı durdurmaya karar veriyor", "saat"], ["küçük çay kaşığı denizi merak ediyor", "tencere"],
    ["yüzemeyen kağıt gemi", "kâğıt gemi"], ["yalnız kaktüs sarılacak birini arıyor", "kaktüs"], ["sokak lambası geceleri hikaye anlatıyor", "lamba"], ["kitap okunmayı bekliyor", "kitap"], ["korkuluk kargalarla arkadaş oluyor", "korkuluk"], ["taş yuvarlanıp dünyayı geziyor", "taş"], ["piyano sesini kaybediyor", "çalgı"], ["robot çiçek sulamayı öğreniyor", "robot"]]) assert.equal(canliEsya(konu)?.ad, ad, konu);
  for (const konu of ["kitap eski bir hikaye anlatıyor", "masal anlatan radyo", "gemi dünyayı dolaşıyor", "uçak dünyayı geziyor", "ateş böceği ışığını kaybediyor", "çocuk ağaca selam veriyor", "kız düğmesini arıyor", "küçük vapur fırtınaya yakalanıyor", "eski tramvay son seferine çıkıyor", "tren kaçıyor", "küçük yıldız gökten düşüyor"]) assert.equal(canliEsya(konu), null, konu);
  // "Kalem" sözünün içindeki "kale" ikinci kahraman sanılmaz.
  assert.equal(canliEsya("kurşun kalem silgiyle arkadaş oluyor").oteki, null);
  assert.equal(canliEsya("güneşe küsen ay").oteki?.ad, "güneş");
  // Kolu olan kahraman işini kendi koluyla yapar.
  assert.match(canliKural("robot çiçek sulamayı öğreniyor"), /kendi kolu ve eliyle yapar/);
  assert.match(canliKural("minik bulut yağmur yağdırmayı öğreniyor"), /elle yapılan iş yazılmaz/);
});

test("öznesi söylenmeyen istekte eşya kahraman olmaz: gitar çalmayı öğrenen, araba almak isteyen kişidir (denetim, 2 Ocak)", () => {
  for (const konu of ["gitar çalmayı öğreniyor", "araba almak istiyor", "kitap okumak istiyor", "ev almaya karar verdi", "bisiklet istiyor", "robot istiyor", "telefon almak istiyor", "küçük araba istiyor", "top oynamak istiyor", "simit satmaya karar verdi", "gemi yapmak istiyor", "araba yarışı kazanmak istiyor"]) assert.equal(canliEsya(konu), null, konu);
  for (const [konu, ad] of [["robot dans etmeyi öğreniyor", "robot"], ["robot resim yapmayı öğreniyor", "robot"], ["kalem yazmayı öğreniyor", "kalem"], ["uçurtma uçmayı öğreniyor", "uçurtma"], ["kitap okunmak istiyor", "kitap"], ["saat durmak istiyor", "saat"], ["mum sönmekten korkuyor", "mum"], ["robot arkadaş istiyor", "robot"]]) assert.equal(canliEsya(konu)?.ad, ad, konu);
});
