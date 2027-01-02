// Görüntü modeline giden metin tek okumada anlaşılır mı? Örnekler 31 Aralık 09:00 denemesinin (b5t229ac, "Kenan sel sularında") kendi metnidir.
import assert from "node:assert/strict";
import { test } from "node:test";
import { soyutlar } from "../video/telegram/deyim.js";
import { KONULU, ikiDuzen, perdeliAyak, kucaktakiBebek, isiSatiri, isiYapan, ozneyiDuzelt, camiCalan, basarirMi, denemeSorusu, tasinaninTasmasi, tasmasizTasinan, yaraliHayvan, yuzBoyasi, tekYerde, olaydakiEsya, bitenEsya, soruyuYineleyen, nedeniSorulan, elindekiBaska, eldeBeliren, konudanKopuk, erkenSoz, tekIs, eleVer, yapilanHal, yarimYaz, gecGorunen, hayvanTarifi, uzaydaInsan, alinanEsya, tasinIcindeki, geridekiEsya, gorunmeyenUcurum, kaymadanYuru, ekrandakiKisi, kendininYasi, giysiCelismez, isBasligi, gorunmeyenKacan, beldekiBastan, cebindenBastan, takisiBastan, gorunmeyenHayvan, gizliYerSebepsiz, izinAmaci, gizliElKarede, tarifteEl, belirenCanli, ipinUcu, verenDoner, tezgahMasa, ipleCeker, tarifteYer, bosKapDolu, tarifsizEsya, esyayaCan, halDegisen as hali, yanlisiGizli, oturanKarede, uzatanVerir, hayaletGulus, hatirlananYabanci, varisYeri, disaridaKalan, kardesBenzer, bakanBuyuk, KAMERA_OZNE, tekTezgah, gozundekiBuyutec, sokakPencerede, kizaranYuz, ahizeTutan, varisYok, cebeKoyan, icerdekiPosta, yaslananKahraman, yabanciSon, izleyicisiz, otekininCekimi, sirGecmeyen, varlikKarede, yanOdada, yaratikGovdesi, ortadaYazan, gomulenKap, ayrilikYasi, bedeniEsya, olayinEsyasi, mekandakiEsya, ucluKonu, ucuBirlikte, ortadaBeliren, acilanKapi, yaslandigi, sonBakis, yoktanGelen, turkceGiysi, parlayanGoz, sonukIsik, gorunmeyenYakis, oyuncakCikan, elindekiniArayan, getirilmeyen, minikCanli, yerdekiElde, kucagindakineGiden, tasitaBinen, dokuElde, sertOrtu, otekiYok, zamirdenAda, kucukSaat, gozlukTarifte, mutfaktaGecen, kullanirkenElde, bilinenSon, sargiliHayvan, yumakHalkasi, bagiGorunur, sizintidaCanli, sondaCanli, kolAgziIzi, tuysuzEsya, suCekilmez, saklananDegisir, yaklasanYagis, anlikTarif, omuzdakiCanli, cocukluktanHayvan, yoldasaKarsi, yiyecektenKagit, hamurElde, ustuneBasilan, saplananHayvan, kacakArac, gelenKadrajda, gorunmeyenAmac, hayvaniTarifle as atiTarifle, ayagindakiniDiken, cocukBoyu, yoldasBastan, butunCalgi, donenKamera, akanEsya, tekereIten, firinaGiren, bekleyenCocuk, sudaSuren, kurekIkiElle, kolKumasi, duraninHayvani, sutunIple, gorunenIp, kalabalikEli, agIgnesi, dizindeKalir, tekEsya, binilenEsya, sonundaSaglam, pesindekiSuru, yolUzanir, ayriCanli, bagliEsya, buzdaKalan, gozleGorulen, halattaAsili, devralanTutar, kolayDegil, dizdekiEsya, calgiCenede, eldekiDurmaz as eldekiKalkar, halDegisen as halDonen, dikDuran, sandalyeMasasi, dalanKus, iciSonraAcilir, sargiliUcus, yerindeYon, suyunBoyu, gogeBakan, sahipsizEl, yanindakiKisi, elleTutulan, suCanlisi, hayvanKahraman, iceriGiren, OLAY_YERI_YAZILI, engelineAykiri, deriToynak, kimlerKadrajda, olaniSoran, sureliGecmis, durmayanSoru, giysiYokSoz, olayinYeri, ondaliksiz, turu, isiyleAnilan, kalabalikGelir, kapaliGoz, oburuGorunur, tekRenkGiysi, saatinIcinde, olaydakiHayvan, kasGorunmez, nazikDokunan, nazikDokunanHikaye, konuyaBakan, agirIten, cumleliYaz, disaridaOcak, duyulanSes, esyaRengi, tekIsliKol, duserekBiten, trenRayda, rayinYaninda, rayYaniKare, basrolYerinde, konanBalon, acikKokpit, ipucuKalir, pervaneCeviren, gorunmeyenUcus, inmisUcak, kapininOnu, kasabayaVaran, kacanaDogru, acilanYol, adsizEsya, adsizHayvan, adsizYavru, aletiElinde, ANLASILIR, anlasilirSatiri, asiliEl, ayagindaki, ayakkabili, ayaklaEzen, benzetmesiz, birlikteTutan, bosAlet, bosCikan, boslukAdi, boynundaki, catlaktakiCanli, cekenHayvan, cocukKadraji, cocukYaninda, cozulenKosum, cuvalBezi, davulDerisi, dizindekiIs, dogruKat, dolanEsya, dostaVuran, dovusKaresi, duranEsya, dururkenVerir, dusuncesiz, duzelenEsya, duzTas, eldekiBoyu, eldekiDurmaz, eldeKullanilan, esyaCikanKisi, fidanDestegi, gizliGoz, golgeKisi, golgeliYan, gomuluTandir, gorunmeyenVarlik, gorunmeyenYakin, gorunmeyenYoldas, gorusAcik, halDegisen, havalanan, havasizdaAcar, hayvaniTarifle, icineSigan, ikiKezYanda, ikiYerde, ipKalinligi, kalabalikYapar, kalanSuru, kalasKoprusu, kaldirilanYuk, kalpSozu, kapananDelik, karayaCeken, kayanGemi, kayanTekne, kayipEsya, kayissiz, kendiKumasi, kendindenKalan, kendiTasmasi, kendiYani, kirilanDunya, kirisikBelirmez, kokusuz, kosanaYetisen, kovalananKarede, kovalayanAraba, tersBinen, kucaktaki, kucaktanUzanan, kumesiz, kurtarilmayan, notsuz, numaraliKisi, olcusuz, olmayanUcurum, olumsuzsuz, ondekiTakip, orulenDal, pisenHamur, renkliEsya, renkNotsuz, renksiz, sadeEsya, sapindanTutan, sessiz, SIG_IS, sigCukur, sigDere, solanIleTaze, soyutHedef, sozuBitir, sudanKurtarilan, surenAtes, suruSuren, suSeviyesi, tasitKadraji, tavanYukarida, tehlikeyeAtan, tekBasina, tekKapi, tekKezOlcek, tekTasma, tekYon, tekYonluIsik, tepkiyiYaz, tersHediye, tersineKurtaran, tokmakla, ucluKadraj, ucOzne, ucurtmaIpi, ulasilanEl, ustUcuElde, ustundenAlinan, varilmayanYer, vurulanKarede, yanlariUyan, yarimKalanIs, yerdekineSarilan, yeriDegisen, yerindeGeren, yerindekiAski, yerindenKalkan, turkceEsya } from "../video/telegram/anlasilir.js";
import { cizgiTohumu, cocugunIsi, DOGA_ANLARI, hamleCekirdegi, HAMLELER, karisikKonu, konuSade, kurbanlik, sacmaKonu, tohumKonu, yakininYasi, YALIN_KONU } from "../video/telegram/konu.js";

const islemciMs = () => process.cpuUsage().user / 1000; // duvar saati değil işlemci süresi: dolu makinede boşuna kalmasın

const ADAM = "A man in his mid-forties, lean and weathered, dark brown eyes, short graying hair, wearing a faded charcoal work shirt, dark denim trousers and scuffed brown leather work boots";
const KIZ = { ad: "the girl", tarif: "a 5-year-old girl with short brown hair, wearing a red sweater and muddy shoes, clutching a worn stuffed rabbit" };
const film = (prompt, ek = {}) => ({ karakter: ADAM, dunya: "Interior of a cramped room, plaster walls cracked", ikinci: null, nesne: null, sahneler: [].concat(prompt).map((x) => (typeof x === "string" ? { prompt: x, yer: "" } : x)), ...ek });
const m = (p, i = 0) => p.sahneler[i].prompt;

test("düşünülen kişi çizilmez: 'He thinks of Mira ... trapped above' ve görünmeyen yorumlar düşer, görünen iş kalır", () => {
  assert.equal(m(dusuncesiz(film("He swings the axe. He thinks of Mira, his daughter, trapped above. A tracking shot follows."))), "He swings the axe. A tracking shot follows.");
  assert.equal(m(dusuncesiz(film("The water laps at his boots, cold and relentless, urging him to act quickly. He runs."))), "The water laps at his boots. He runs.");
  assert.equal(m(dusuncesiz(film("The floodwater rises faster, but his attention sharpens on the sound."))), "The floodwater rises faster.");
  assert.equal(m(dusuncesiz(film("He feels the weight of the axe shift, and the girl's eyes shine with relief, urging him forward despite the roaring water."))), "The girl's eyes shine with relief.");
  for (const x of ["He thinks of his mother.", "He runs toward the door, but his boots slip on the ice.", "The knight knocks on the wooden gate.", "She dreams in the narrow bed, her chest rising slowly. Close-up shot."]) assert.equal(m(dusuncesiz(film(x))), x);
});

test("su basan yerde derinlik bütün filmde birdir: dünya söyler, bot ve ıslak zemin kalmaz; kıyıda ve gölde dokunulmaz", () => {
  const p = suSeviyesi(film(["He swings the axe, water splashing over his boots. He stands waist-deep in floodwater.", "He pulls the plank aside. The water laps at his boots.", "He climbs onto the roof, water dripping from his sleeves."], { dunya: "Interior of a cramped room, plaster walls cracked, floor slick with rising flood water that glistens under a soft warm light; the water lies on the left, the rafters stand on the right" }));
  assert.match(p.dunya, /the whole room flooded waist-deep with murky brown water from wall to wall/);
  assert.doesNotMatch(p.dunya, /slick|water lies/);
  assert.equal(m(p), "He swings the axe, water splashing around his waist. He stands waist-deep in floodwater.");
  assert.equal(m(p, 1), "He pulls the plank aside. The water laps around his waist.");
  assert.doesNotMatch(m(p, 2), /around his waist/);
  // Derinliği söylenmeyen sahne filmin derinliğini alır; kadın kahramanda zamir uyar.
  const k = suSeviyesi(film(["She wades knee-deep through the flood water.", "She lifts the box."], { karakter: "A woman in her thirties, wearing a red coat" }));
  assert.match(m(k, 1), /^She lifts the box\. The water stays around her knees\.$/);
  // Yükselen suda sahnenin kendi sözü geçerlidir, dünya derinlik söylemez.
  const y = suSeviyesi(film(["He wades knee-deep through the flood.", "He stands chest-deep in the flood water."], { dunya: "Interior of a kitchen, floor covered with flood water" }));
  assert.match(y.dunya, /flooded with murky/);
  assert.doesNotMatch(y.dunya, /-deep/);
  for (const x of [film("He stands waist-deep in the calm lake, the water around his boots.", { dunya: "A calm mountain lake at dawn" }), film("The flood of light covers the floor.")]) assert.deepEqual(suSeviyesi(x), x);
});

test("mahsur kişi üst kattaysa kahraman tavan arasında değil altındaki odadadır", () => {
  const D = "Interior of a cramped attic room, wooden beams darkened by age";
  assert.equal(dogruKat(film("He looks up toward the attic opening.", { dunya: D })).dunya, "Interior of a cramped upstairs room with a low wooden ceiling, wooden beams darkened by age");
  assert.equal(dogruKat(film("He opens the old trunk in the attic.", { dunya: D })).dunya, D);
  assert.match(dogruKat(film("He kneels at the cellar hatch.", { dunya: "Interior of a dark cellar, stone walls" })).dunya, /^Interior of a dark ground-floor room/);
  assert.equal(dogruKat(film("He kneels at the cellar hatch.", { dunya: "A snowy farmyard, a stone barn" })).dunya, "A snowy farmyard, a stone barn");
});

test("ana eşya sadedir: sapındaki oyma insan ve kahramanın renginde boya düşer; fotoğraf ve madalyon resmini korur", () => {
  const balta = { ad: "the axe", tarif: "a heavy steel-head axe with a worn wooden handle, the handle painted a green with a small child’s silhouette carved near the grip" };
  const YESIL = `${ADAM}, a green wool scarf around his neck`;
  assert.equal(sadeEsya(film("x", { karakter: YESIL, nesne: balta })).nesne.tarif, "a heavy steel-head axe with a worn wooden handle");
  assert.equal(sadeEsya(film("x", { nesne: balta })).nesne.tarif, "a heavy steel-head axe with a worn wooden handle, the handle painted green");
  for (const n of [{ ad: "the old photo", tarif: "a torn photo with a young woman's face painted on it, palm-sized" }, { ad: "the box", tarif: "a small wooden box with a painted blue lid" }]) assert.equal(sadeEsya(film("x", { nesne: n })).nesne.tarif, n.tarif);
});

test("yazara verilen ölçü tarife girmez, göğüsten geçen renkli kayış atkı olur; çanta askısı kalır, askı baltaya geçmez", () => {
  assert.equal(olcusuz({ karakter: `${ADAM}, about 1.78 m tall; his only distinct hue is the green strap.` }).karakter, `${ADAM}.`);
  assert.equal(olcusuz({ karakter: ADAM }).karakter, ADAM);
  const K = `${ADAM}, with a bright green leather strap across his chest`;
  assert.match(kayissiz(film("He runs.", { karakter: K })).karakter, /with a bright green wool scarf around his neck$/);
  assert.equal(kayissiz(film("He runs with the canvas bag.", { karakter: K })).karakter, K);
  const p = film("He runs. The green strap on his axe glints as light catches it. He stops.", { karakter: K, nesne: { ad: "the axe", tarif: "a heavy axe" } });
  assert.equal(m(yerindekiAski(p)), "He runs. He stops.");
});

test("derin suda küçük çocuk yetişkinin kucağındadır; sığ suda, kuruda, iki çocukta dokunulmaz", () => {
  const S = "He pulls the beam aside, his wet hand gripping the axe handle. The girl's small hand clutches his wrist. The girl's eyes shine with relief. Waist-up medium shot.";
  const p = kucaktaki(film(S, { ikinci: KIZ, dunya: "Interior of a room, the whole room flooded waist-deep with murky brown water" }));
  assert.match(m(p), /^He carries the girl high on one arm above the water, wading forward step by step\. The girl's arms are wrapped around his neck, her legs clear of the water\. The girl's eyes shine/);
  assert.doesNotMatch(`${m(p)} ${p.ikinci.tarif}`, /axe|rabbit/);
  for (const ek of [{ ikinci: KIZ }, { ikinci: KIZ, dunya: "Interior of a room flooded knee-deep with water" }, { ikinci: KIZ, karakter: "A 9-year-old boy in a red coat", dunya: "a room flooded waist-deep with water" }]) assert.deepEqual(kucaktaki(film(S, ek)), film(S, ek));
  const T = film("He lifts the girl onto his shoulders, water around his waist. Waist-up medium shot.", { ikinci: KIZ, dunya: "a room flooded waist-deep with water" });
  assert.deepEqual(kucaktaki(T), T);
});

test("uzanan ele bakılmaz, tutulur; çocuk yetişkini yukarı çekmez, önce kahramanın işi yazılır", () => {
  assert.equal(m(ulasilanEl(film("He spots a small hand reaching through the broken beam gap. The water rises. A close-up shot pushes in."))), "He reaches out and grips the small hand reaching through the broken beam gap, his arm fully stretched. The water rises. Waist-up medium shot, 50mm lens, eye-level, gentle push-in, his face and both hands in the frame.");
  const C = "The girl's small hand clutches his wrist, pulling him upward toward the opening. He pulls the shattered beam aside. Waist-up medium shot.";
  assert.equal(m(ulasilanEl(film(C, { ikinci: KIZ }))), "He pulls the shattered beam aside. The girl's small hand clutches his wrist. Waist-up medium shot.");
  assert.equal(m(ulasilanEl(film(C, { ikinci: { ad: "the rescuer", tarif: "a strong woman in her thirties, wearing an orange jacket" } }))), C);
  assert.equal(m(ulasilanEl(film("He spots a red boat drifting past the pier. Wide shot."))), "He spots a red boat drifting past the pier. Wide shot.");
});

test("vuruşta kamera yandadır ve vurulan şey karededir; koşan kahramanın ve yakın planın kamerası kalır", () => {
  assert.match(m(vurulanKarede(film("He swings the axe upward as he strikes the wooden beam. A tracking shot from a three-quarter front angle keeps pace with the action."))), /Medium wide shot from the side, 35mm lens, eye-level, gentle push-in, the wooden beam right in front of him and fully in the frame\.$/);
  for (const x of ["He runs across the bridge, the axe in his hand. A tracking shot keeps pace.", "He swings the hammer down on the iron lock. Close-up shot of his hands.", "She raises the axe and shouts. A tracking shot follows her."]) assert.equal(m(vurulanKarede(film(x))), x);
});

test("bağlaçla yarım kalan söz tamamlanır; üç nokta ve cümle içindeki bağlaç kalır", () => {
  assert.equal(sozuBitir("Su yükselirken Kenan baltayı savuruyor, zaman daralıyor ve"), "Su yükselirken Kenan baltayı savuruyor, zaman daralıyor!");
  assert.equal(sozuBitir("Kapı açıldı, ama."), "Kapı açıldı!");
  assert.equal(sozuBitir("Son ip de koptu"), "Son ip de koptu.");
  for (const x of ["Kapıyı açtı ve içeri girdi.", "Bekçi feneri yaktı ama...", "Köprü dayanacak mı?", "\"Geri dön!\""]) assert.equal(sozuBitir(x), x);
});

test("görüntü isteği su basan yerde tek derinlik, mahsur kişide görünmezlik ister; ilgisiz konuda satır yoktur", () => {
  assert.match(anlasilirSatiri("Usta selin bastığı evde çatıyı baltayla delip çıkar", []), /derinliği bütün filmde tek sözle/);
  assert.match(anlasilirSatiri("İtfaiyeci enkazda mahsur kalan çocuğu kurtarır", []), /karede yoktur/);
  for (const x of ["Kedi aşçı pizza yapıyor", "Selin okula koşuyor", "Selvi ağacının altında oturan ressam"]) assert.equal(anlasilirSatiri(x, []), "", x);
});

test("yapay zekânın konusu tek iştir: birkaç işi tek cümleye sıkıştıran aday elenir, yöntemlerin kendisi geçer", () => {
  for (const x of ["45 yaşındaki çatı tamircisi Kenan, sel suyunu aşan evde boğulmak üzereyken içeriden baltayla ahşap kirişi kırıp havalandırma yapan delik açar.", "Yaşlı demirci, ocağındaki alevi söndürmemek için kükürt şişesiyle mendili tek hamlede sarmalayıp şişeyi kırarak son damla yanan kükürdü tencerenin altına itti."]) assert.ok(karisikKonu(x), x);
  for (const x of [...HAMLELER, "Çatı ustası Kenan, selin bastığı evde çatıyı içeriden baltayla delip çıkar.", "Kedi aşçı pizza yapıyor", "Yaşlı bir terzi, kitap dolabının arkasındaki kapıyı makasıyla açıyor."]) assert.ok(!karisikKonu(x), x);
  assert.match(YALIN_KONU, /TEK işi/);
  assert.match(hamleCekirdegi(4, false), /cümlesini olduğu gibi koru/);
});

test("sel suyla ölçülür: ışığın bastığı tarla, bel boyu buğday ve su pompası sel değildir; sokakta oda ve duvar yazılmaz", () => {
  // Denetimin #869 okumasındaki ters örnekler.
  for (const p of [
    film(["He walks through waist-high wheat as sunlight floods the field.", "He kneels by the river water."], { dunya: "A golden wheat field under a wide sky" }),
    film(["The knee-high console blinks beside the water pump.", "He reads the flood gauge."], { dunya: "Interior of a small control room, grey steel panels" }),
    film(["He wades through knee-deep snow.", "The house is flooded with warm light."], { dunya: "A snowy village street at dusk" }),
    film(["He stands on the bridge, the floodlights on.", "He drinks water."], { dunya: "A steel bridge at night" }),
  ]) assert.deepEqual(suSeviyesi(p), p, p.sahneler[0].prompt);
  const s = suSeviyesi(film(["He wades knee-deep through the floodwater.", "He lifts the crate."], { dunya: "A narrow old street, the ground covered with murky water, brick houses on both sides" }));
  assert.match(s.dunya, /the whole street flooded knee-deep with murky brown water, brick houses/);
  assert.doesNotMatch(s.dunya, /room|wall to wall/);
  assert.match(m(s, 1), /The water stays around his knees\./);
  // Kıyıda ve damda duran kurudur, sonraki sahne de kendi suyunu söylemedikçe kuru kalır.
  const v = film(["He wades waist-deep into the river, arms raised.", "He stands on the bank and looks at the water.", "He hugs his dog.", "The floodwater rises around his waist."], { dunya: "A flooded river valley under a grey sky" });
  assert.deepEqual(suSeviyesi(v), v);
  assert.equal(m(suSeviyesi(film(["He stands waist-deep in floodwater.", "He strikes the roof beam with the axe."])), 1), "He strikes the roof beam with the axe. The water stays around his waist and hides his legs.");
  const b = film(["The boy walks through the waist-high wheat beside him."], { ikinci: { ad: "the boy", tarif: "a 6-year-old boy in a blue shirt" } });
  assert.deepEqual(kucaktaki(b), b);
});

test("'He misses the ledge' olaydır, 'He misses his father' düşüncedir; düşünürken tuttuğu eşya sahnede kalır", () => {
  const yaz = (x) => m(dusuncesiz(film(x)));
  for (const x of ["He misses the ledge. He falls onto the lower roof.", "She prays before the altar, hands clasped."]) assert.equal(yaz(x), x);
  assert.equal(yaz("He misses his father. He climbs the ladder."), "He climbs the ladder.");
  assert.equal(yaz("He thinks of Mira, gripping the axe with both hands. The beam creaks."), "He keeps gripping the axe with both hands. The beam creaks.");
  assert.equal(yaz("He thinks of Mira, hoping the roof holds. He runs."), "He runs.");
});

test("virgülle biten söz virgülsüz biter; kilitli kapıyı açmak ve pencere ardında kalmak mahsur kalmak değildir", () => {
  assert.equal(sozuBitir("Ama o gün,"), "Ama o gün.");
  assert.equal(sozuBitir("Su yükseliyor ve,"), "Su yükseliyor!");
  assert.equal(sozuBitir("Peki kapı açılacak mı?"), "Peki kapı açılacak mı?");
  for (const x of ["Çilingir kilitli kapıyı açıyor", "Pencerenin arkasında kalan kedi miyavlar", "Dalgıç gemi enkazına iner", "Köylü kuyudaki suyu çeker", "Kadın kapağı sıkışan kavanozu açar", "Şemsiyesiz kız yağmurun altında kalır"]) assert.equal(anlasilirSatiri(x, []), "", x);
  for (const x of ["İtfaiyeci enkazın altında kalan kızı çıkarır", "Kapıcı asansörde kilitli kalan çocuğu çıkarır", "Dede sarığını kuyudaki torununa sarkıtır", "Kuyuya düşen küçük köpeği kurtarır", "Madenci göçükten arkadaşını çıkarır", "Çoban yarıkta sıkışan kuzuyu çeker", "Kapının arkasında kalan köpeği kurtarır"]) assert.match(anlasilirSatiri(x, []), /Mahsur kalan/, x);
});

test("aranan kolye dünyada yerde yatmaz, kayıp şehir kalır; siyah beyaz filmde renk yerine ton yazılır", () => {
  const d = (dunya) => kayipEsya({ dunya }).dunya;
  assert.equal(d("Dark urban alleyway, tall stone buildings, the lost necklace lies on the left, the stone wall stands on the right. Nighttime, heavy rain falling."), "Dark urban alleyway, tall stone buildings, the stone wall stands on the right. Nighttime, heavy rain falling.");
  for (const x of ["A green valley. The lost city stands on the right, the river lies on the left, under a wide blue sky.", "A small room with one window, the brass key lies on the left, the oak door stands on the right."]) assert.equal(d(x), x);
  const NOIR = { gorsel: "Real live-action 1940s film noir frame in black and white" };
  const f = film("He lifts the bright red scarf under the green lamp.", { karakter: "A man in his 40s, pale blue eyes, brown hair, dark navy coat; one single emerald green silk tie at his neck" });
  const y = renksiz(f, NOIR);
  assert.equal(y.karakter, "A man in his 40s, pale eyes, dark hair, dark coat; one single pale silk tie at his neck");
  assert.equal(m(y), "He lifts the pale scarf under the pale lamp.");
  assert.deepEqual(renksiz(f, { gorsel: "Real live-action drama film frame" }), f);
  const z = renksiz(film("He peels an orange beside an amber glass bottle, an orange scarf on his arm, and holds the golden key.", { nesne: { ad: "the golden key", tarif: "a golden key with a round head" } }), NOIR);
  assert.equal(m(z), "He peels an orange beside a pale glass bottle, a pale scarf on his arm, and holds the pale key.");
  assert.deepEqual(z.nesne, { ad: "the pale key", tarif: "a pale key with a round head" });
});

test("sel sularında kurtarılan suya indirilmez; tekneye, sala indirmek ve selsiz film kalır", () => {
  const t = (konu, ...olaylar) => tersineKurtaran(konu, olaylar);
  const kopek = "Kenan, yukarıdaki boşlukta titreyen küçük köpek yavrusunu yakalayıp aşağı çeker.";
  assert.equal(t("Çatı ustası Kenan, selin bastığı evde çatıyı içeriden baltayla delip çıkar", "Kenan baltayı vurur.", kopek), kopek);
  for (const x of [["Selin damdaki kediyi indirir", "Selin kediyi aşağı indirir."], ["Sel basan köyde baba kızını kurtarır", "Baba kızını aşağı, tekneye indirir."], ["Sel basan köyde baba kızını kurtarır", "Baba kızını sudan yukarı çeker."], ["Sel basan evde Ali kapıyı açar", "Ali perdeyi aşağı çeker."]]) assert.equal(t(...x), "", x[1]);
});

test("ses çizilmez: duvarda yankılanan 'crack' düşer, gerçek çatlak kalır; boy ölçüsü rakamla yazılmaz", () => {
  // Denetimin iki cümlesi: sesi çıkaran cümle yarım kalmaz, baştaki "and" düşer.
  assert.equal(m(sessiz(film("He lets out a cry ringing with joy. He runs."))), "He lets out a cry ringing with joy. He runs.");
  // Yalnız sesi anlatan cümle düşer (140. deneme); ilk cümle, kısa sahne ve ışık veren lamba durur.
  assert.equal(m(sessiz(film("He strikes the drum with his palm. He smiles. The drum emits a deep, powerful vibration that fills the room. The boy stands beside him."))), "He strikes the drum with his palm. He smiles. The boy stands beside him.");
  for (const x of ["The bell emits a deep tone. He smiles. He nods. He waits.", "He strikes the drum. The drum emits a deep boom.", "He smiles. He nods. He waits. The lamp emits a soft warm glow."]) assert.equal(m(sessiz(film(x))), x);
  assert.equal(m(sessiz(film("A sharp crack reverberates through the stone walls, and he jumps back."))), "He jumps back.");
  assert.equal(m(sessiz(film("She gives a scream echoing through the hall. She hears a low hum filling the room."))), "She gives a scream echoing through the hall. She hears a low hum filling the room.");
  assert.equal(m(sessiz(film("As he pulls the rope, a loud creak echoes through the tower. Dust falls."))), "He pulls the rope. Dust falls.");
  // 25-30 Aralık canlı paketlerinin kendi cümleleri.
  const yaz = (x) => m(sessiz(film(x)));
  assert.equal(yaz("His jaw tightens, eyes narrow, and a sharp crack reverberates through the stone walls. He runs."), "His jaw tightens, eyes narrow. He runs.");
  assert.equal(yaz("The dragon hovers, quartz crystals trembling, a soft hum filling the air."), "The dragon hovers, quartz crystals trembling.");
  assert.equal(yaz("Mist drifts, while distant thunder rolls faintly. He climbs."), "Mist drifts. He climbs.");
  for (const x of ["A deep crack runs across the wall. He runs.", "The thunder rolls over the hills as he runs.", "The barrel rolls down the hill.", "The crowd fills the hall."]) assert.equal(yaz(x), x);
  const boy = (karakter) => olcusuz({ karakter }).karakter;
  assert.equal(boy("A weathered old blacksmith in his late seventies, standing about five foot eight, lean and slightly stooped, brown eyes, white beard"), "A weathered old blacksmith in his late seventies, lean and slightly stooped, brown eyes, white beard");
  assert.equal(boy("A man in his late thirties, 6’1” tall, muscular build, weather-worn face, deep green eyes, short hair"), "A man in his late thirties, muscular build, weather-worn face, deep green eyes, short hair");
  assert.equal(boy("A man in his mid-30s, 180 cm, lean build, short dark hair, brown eyes, light stubble, grey shirt"), "A man in his mid-30s, lean build, short dark hair, brown eyes, light stubble, grey shirt");
  for (const x of ["A compact robot about 30 cm tall, slender metallic frame with rounded joints and bright teal eyes that glow softly", "A 6 foot long green snake with yellow eyes, smooth scales, a narrow head, and a rattle on its thick tail"]) assert.equal(boy(x), x);
});

test("odada bel boyu su seldir, tavan sağda durmaz, balta vuruş sahnesinde elden kaybolmaz", () => {
  // 93. deneme: "Çatı ustası Kenan, selin bastığı evde çatıyı içeriden baltayla delip çıkar".
  const EV = "Interior of a rustic wooden house, ceiling made of dark cedar planks. The rising muddy water lies on the left, the wooden ceiling stands on the right. Dim natural light";
  const BALTA = { ad: "the heavy steel axe", tarif: "a large, arm-long tool with a dark steel blade" };
  const vur = "Waist-deep in the water, he swings the heavy steel axe upward toward the dark cedar ceiling. Splinters fly. The ceiling stands on the right, the rising water on the left. A three-quarter front tracking shot.";
  const p = [suSeviyesi, aletiElinde, tavanYukarida, vurulanKarede].reduce((x, k) => k(x), film([{ prompt: vur, yer: "Inside the rustic wooden house" }, "Waist-deep in the water, he strikes the broken ceiling to widen the gap. Shards fall."], { dunya: EV, nesne: BALTA }));
  assert.equal(p.dunya, "Interior of a rustic wooden house, the whole house flooded waist-deep with murky brown water from wall to wall, ceiling made of dark cedar planks. Dim natural light");
  assert.equal(m(p), "Waist-deep in the water, he swings the heavy steel axe upward toward the dark cedar ceiling. Splinters fly. Medium wide shot from the side, 35mm lens, eye-level, gentle push-in, the dark cedar ceiling just above him and in the frame.");
  assert.equal(m(p, 1), "Waist-deep in the water, he strikes the broken ceiling to widen the gap, the heavy steel axe in both hands. Shards fall.");
  // Havuzda yüzen, hamamda oturan, ayrı yerde suya giren kahramanın filmini su basmaz.
  for (const q of [film("Waist-deep in the water, he pushes the float.", { dunya: "Interior of an indoor swimming pool, blue tiles" }), film([{ prompt: "Waist-deep in the river, he lifts the net.", yer: "Elsewhere, out in the cold river below the pier" }, "He mends the net."], { dunya: "Interior of a wooden boathouse, nets on the walls" })]) assert.deepEqual(suSeviyesi(q), q);
  // Yumruğuyla, omzuyla vuran ya da baltayı hiç almamış kahramana balta verilmez.
  for (const q of ["He strikes the door with his shoulder. Dust falls.", "He strikes the wooden door. Dust falls."]) assert.equal(m(aletiElinde(film(q, { nesne: BALTA }))), q);
  assert.equal(m(aletiElinde(film(["He lifts the heavy steel axe.", "He hits the drum with his palms."], { nesne: BALTA })), 1), "He hits the drum with his palms.");
  const t = (dunya) => tavanYukarida(film("He runs.", { dunya })).dunya;
  for (const x of ["A stone courtyard, the well lies on the left, the tower stands on the right. The sky is grey.", "Interior of a hall with a painted ceiling, the door stands on the right."]) assert.equal(t(x), x);
});

test("kurtarılacak kişi son sahnede kuyunun dibinde, enkazın altında bırakılmaz", () => {
  const AMAC = "Yaşlı köylü sarığını çözüp kuyudaki torununa sarkıtır Kuyudaki torununu yukarı çekmek";
  const kalan = "Kuyunun dibinde, sarığın yumuşak kumaşına sıkıca sarılmış titreyen küçük bir çocuk huzurla gözlerini kapatıyor.";
  assert.equal(kurtarilmayan(AMAC, ["Köylü sarığını çözer.", kalan]), kalan);
  assert.ok(kurtarilmayan("İtfaiyeci enkazdan köpeği çıkarır", ["Köpek enkazın altında battaniyeye sarılmış halde uyur."]));
  for (const son of ["Çocuk, sarığa tutunup kuyunun dibinden gün ışığına çıkar.", "Dede, kuyunun içinde asılı kalan torununu iki eliyle yukarı çeker.", "Dede ile torunu kuyunun başında birbirine sarılır.", "Köylü, sarığı kuyunun içine sallar."]) assert.equal(kurtarilmayan(AMAC, [kalan, son]), "", son);
  assert.equal(kurtarilmayan("Kız buzun altındaki yavru foku kurtarır", ["Kız, buzun altında kalan yavru foku nefes deliğine doğru iter."]), "");
  // Kurtarma olmayan filmde suyun altındaki, mağaranın içindeki kişi yerindedir.
  for (const [amac, son] of [["Dalgıç kadın batık gemide inci arar", "Kadın suyun altında istiridyeyi açar ve inciyi görür."], ["İki arkadaş mağarada mahsur kalan altını arar", "Adam mağaranın içinde sandığın üstünde oturur."], ["Arkeolog mührü kurtarır", "Mühür enkazın altında parlar."]]) assert.equal(kurtarilmayan(amac, [son]), "", son);
  assert.equal(kurtarilmayan(undefined, undefined), "");
});

test("ayakta duran adamın kolu yerdeki köpeğe yetişmez: çocuğa ve köpeğe diz çöküp sarılır, yetişkinin yanında köpek bacağına yaslanır", () => {
  // 98. deneme: "Arkeolog, dedesi ve köpeği", son sahne bel üstü çekimdi, köpek göğüs boyunda çizilirdi.
  const f = (x, karakter = "A man in his late 30s, muscular build") => m(yerdekineSarilan(film(x, { karakter })));
  assert.equal(f("The gate swings wide. He pulls the grandfather and the dog close on the sand, one arm around each of them. The empty backpack lies nearby. Waist-up medium shot, tracking shot."), "The gate swings wide. He pulls the grandfather into a hug on the sand, and the dog leans against his leg. The empty backpack lies nearby. Medium wide shot, tracking shot.");
  assert.equal(f("The first warrior pulls the second warrior and the wolf close, one arm around each of them.", "A woman in her 30s"), "The first warrior pulls the second warrior into a hug, and the wolf leans against her leg.");
  assert.equal(f("The old fisherman pulls the grandson and the lead dog close on the boat, one arm around each of them."), "The old fisherman kneels on the boat, pulling the grandson and the lead dog close, one arm around each of them.");
  assert.equal(f("He pulls the lead dog close on the stone floor, one arm around the shivering animal. Waist-up medium shot."), "He kneels on the stone floor, pulling the lead dog close, one arm around the shivering animal. Waist-up medium shot.");
  // Kahramanın kendisi çocuksa ikinci çocuğa ayakta sarılır.
  assert.equal(f("He pulls the dog and the second boy close, one arm around each of them.", "A boy, ten years old"), "He pulls the second boy into a hug, and the dog leans against his leg.");
  for (const x of ["He kneels and pulls the boy and the dog close, one arm around each of them.", "The robot pulls the boy and the girl close on the sandy bank, one arm around each of them.", "She pulls the lamb into her chest.", "She holds the cat close, her gaze drifting to a photograph.", "He holds the lantern and the dog leash close, one arm around each of them."]) assert.equal(f(x), x);
});

test("söz, filmde gördüğümüz canlıyı hiç görünmeyen başka yere koymaz", () => {
  const BUZ = "Adam, ince buzdaki köpeğe merdivenin üstünde sürünerek ulaşır", film3 = (soz) => [{ olay: "Genç adam, buzun üzerine yatırılmış merdivende sürünür.", seslendirme: "Merdiven buzun üstündeydi!" }, { olay: "Gözleri buzun üzerindeki titreyen köpeğe kilitlenir.", seslendirme: "Buz çatlıyordu." }, { olay: "Adam köpeğe sarılır.", seslendirme: soz }];
  const SOZ = "Kendi evinin çatısındaki köpeğini kurtarmak için merdiveni kullanmıştı!"; // 94. deneme
  assert.deepEqual(yeriDegisen(BUZ, film3(SOZ)), { soz: SOZ, yer: "çatı" });
  for (const x of ["Buzdaki köpek, yıllar önce kaybolan köpeğiydi!", "Aslında evdeki kızına söz vermişti!", "Rüyasındaki köpek buydu!", "Fotoğraftaki köpek tam karşısındaydı!", "Köpek ona yıllar önce çatıdan bakmıştı!"]) assert.equal(yeriDegisen(BUZ, film3(x)), null, x);
  // Yeri hiç söylenmemiş canlı ve konuda geçen yer kusur değildir.
  assert.equal(yeriDegisen("Kadın kaybolan köpeğini arar", [{ olay: "Kadın koşar.", seslendirme: "Kuyudaki köpek onundu!" }]), null);
  assert.equal(yeriDegisen("Usta, çatıdaki kediye uzanır", [{ olay: "Usta merdivene tırmanır.", seslendirme: "Çatıdaki kedi onun değildi!" }]), null);
  assert.equal(yeriDegisen(undefined, undefined), null);
});

test("türü söylenmeyen yavru kusurdur, türü ya da annesi anılan yavru değildir", () => {
  const f = (...o) => o.map((olay) => ({ olay, seslendirme: "Zaman daralıyordu!" })), OLAY = "Eşek samanı yukarıdaki küçük bir yavruya götürür.";
  assert.equal(adsizYavru("Çoban, torunu ve eşeği samanla merdivenden yukarı çıkarır", f("Çoban samanı uzatır.", OLAY)), OLAY);
  for (const o of [["Anne tilki koşar.", "Bir yavruyu ensesinden ağzına alır."], ["Tilki iki yavrusunun önünde koşar.", "Bir yavruyu ağzına alır."], ["Yavru kedi bacada kalır.", "Kız üşüyen yavruya uzanır."],
    ["Çoban kuzuyu arar.", "Titreyen yavruyu kucağına alır."], ["Kovanda bir kuş yavrusu görünür.", "Arıcı minik yavruyu avucuna alır."], ["Bir yavru köpek havlar."], ["Köpek bir yavru gibi titrer."], ["Çocuk bir yavruağzı atkı takar."]]) assert.equal(adsizYavru("Bir film", f(...o)), "", o.join(" "));
  assert.equal(adsizYavru("Aslan yavrusu sürüsünü kaybediyor", f("Aslan bir yavruya yaklaşır.")), "");
  assert.equal(adsizYavru(undefined, undefined), "");
});

test("kuyu, köprü ve uçurum filminde 'abyss, void' yerin kendi adıyla yazılır; uzayda, su altında ve düz yerde söz kalır", () => {
  const f = (dunya, prompt, ek = {}) => { const y = boslukAdi({ karakter: "A man in his 70s", dunya, sahneler: [{ prompt, ...ek }] }); return [y.dunya, y.sahneler[0].prompt, y.sahneler[0].yer].filter(Boolean).join(" | "); };
  assert.equal(f("The stone well stands on the right", "The rope slides into the abyss, his eyes searching the dark void."), "The stone well stands on the right | The rope slides into the well shaft, his eyes searching the dark well shaft.");
  assert.equal(f("The deep abyss lies on the left, the stone bridge stands on the right", "She leaps across a massive void.", { yer: "Elsewhere, at the edge of the deep stone abyss" }), "The deep gorge lies on the left, the stone bridge stands on the right | She leaps across a massive gorge. | Elsewhere, at the edge of the deep stone gorge");
  assert.match(f("A cliff above the stormy sea", "He looks into the abyss."), /into the drop\./);
  for (const [d, m] of [["A space station above a blue planet", "She floats into the void."], ["Coral reef, underwater cliffs", "The diver sinks into the abyss."], ["A quiet kitchen", "He stares into the void."], ["A cliff with a sleeping dragon", "The abyss glows."], ["The stone bridge", "He walks as well."],
    // denetim, #888
    ["The stone bridge over a gorge", "He feels a void in his chest."], ["The stone bridge over a gorge", "He stares into the void of his phone."], ["A mountain cabin", "He stares into the void."]]) assert.equal(f(d, m), `${d} | ${m}`);
});

test("aşağı sarkıtılan kumaşın üst ucu kahramanın elindedir: elinden düşmez, tutunan çocuğu boşta bırakmaz", () => {
  const OLAY = "Adam sarığın ucunu tutup aşağı sarkıtır.";
  const p = (...m) => ({ karakter: "An elderly man in his 70s", ikinci: { ad: "the grandson", tarif: "a 6-year-old boy" }, nesne: { ad: "the white turban", tarif: "a long cotton cloth" }, dunya: "The stone well stands on the right", sahneler: m.map((prompt) => ({ olay: OLAY, prompt })) });
  const TUTUNAN = "The man stands at the edge, reaching down. The grandson grabs the descending white turban, pulling himself upward.";
  const son = ustUcuElde(p("The long white turban cloth slips from his fingers, descending into the well.", "The white turban falls rapidly into the well. His grip tightens on the remaining end of the white turban.", TUTUNAN)).sahneler.map((x) => x.prompt);
  assert.deepEqual(son, ["The long white turban cloth slides through his fingers, descending into the well.", "The white turban slides down into the well. His grip tightens on the remaining end of the white turban.",
    "The man stands at the edge, gripping the top end of the white turban with both hands. The grandson grabs the descending white turban, pulling himself upward."]);
  assert.equal(ustUcuElde(p("The grandson clings to the white turban. Dust falls around him. Medium shot.")).sahneler[0].prompt, "The grandson clings to the white turban. At the edge above, he pulls with both hands on the top end of the white turban. Dust falls around him. Medium shot.");
  const ayni = (x) => assert.deepEqual(ustUcuElde(x), x, x.sahneler[0].prompt);
  ayni(p("He pulls the white turban with both hands. The grandson grabs the white turban below."));
  ayni(p("The white turban is tied to the tree. The grandson grabs the white turban."));
  ayni(p("The white turban falls into the well. He stares after it."));
  ayni({ ...p("The grandson grabs the white turban and laughs."), dunya: "A sunny courtyard" });
  ayni({ ...p("The grandson holds the lantern."), nesne: { ad: "the lantern" } });
  // Yan kişi aşağıda değilse üst uç da yoktur (denetim, #888).
  for (const [dunya, ad, kim, m] of [["A snowy ledge in front of a house", "the red scarf", "the girl", "The girl wraps the red scarf around her neck."], ["A bedroom with a hole in the wall", "the sheet", "the girl", "The girl holds the sheet over her head."],
    ["A hole in the fence", "the belt", "the boy", "The boy holds the belt."], ["A drop of rain, green yard", "the rope", "the boy", "The boy holds the rope and laughs."], ["A cliff above the valley", "the rope", "the boy", "The boy grips the rope beside him, safe on the grass."],
    ["The stone well stands on the right", "the red scarf", "the girl", "The girl wraps the red scarf around her neck."]]) ayni({ ...p(m), dunya, nesne: { ad }, ikinci: { ad: kim, tarif: "a child" } });
  const ipli = (m) => ustUcuElde({ ...p("He lowers the rope over the cliff.", m), dunya: "A steep cliff", nesne: { ad: "the rope" } }).sahneler[1].prompt;
  for (const m of ["The grandson catches the rope.", "The grandson wraps the rope around his waist at the bottom of the gorge.", "The grandson hangs on the rope."]) assert.match(ipli(m), /he pulls with both hands on the top end of the rope/, m);
  const kacan = p("The white turban falls into the well.", "He holds the white turban again."); kacan.sahneler[0].olay = "Sarık elinden kayıp kuyuya düşer."; ayni(kacan);
  assert.deepEqual(ustUcuElde({}), {});
});

test("su henüz basmadıysa set kuran kahraman kuru kıyıda durur; su basan evde derinlik yazılır", () => {
  for (const x of ["Çiftçi, taşan dereyi durdurmak için un çuvallarını üst üste yığar", "Köylüler selin önüne kum torbalarından duvar yığar"]) assert.match(anlasilirSatiri(x, ["Çiftçi, sel sularının yükseldiği derenin kenarında çuvalları sürükler."]), /^Su henüz basmadı: kahraman kıyıda/, x);
  for (const x of ["Usta selin bastığı evde çatıyı baltayla delip çıkar", "Adam beline kadar suyun içinde çuvalları üst üste yığar, selden evini korur"]) assert.match(anlasilirSatiri(x, []), /derinliği bütün filmde tek sözle/, x);
  for (const x of ["Köylü çuvalları arabaya yükler", "Çocuk dereye taş atar", "Fırıncı un çuvalını açar"]) assert.equal(anlasilirSatiri(x, []), "", x);
  // Denetim, #888: set işi tek başına, su sözü tek başına yetmez.
  for (const x of ["Fırıncı un çuvallarını rafa dizer", "Muhafız selamı durdurur", "Bahçıvan suyu durdurmak için vanayı kapatır", "Tesisatçı patlayan borudan fışkıran suyu durdurur", "Köylü kuraklıkta suyu önüne katar", "Çocuk çayı durdurmadan içer",
    "Çoban kuzusunu dereden kurtarıp önüne koyar", "Dedektif sel felaketini önlemek için barajın kapağını açar", "Kaptan, suyun gemiye girmesini durdurmak için deliği tıkar"]) assert.doesNotMatch(anlasilirSatiri(x, []), /henüz basmadı/, x);
  for (const x of ["İtfaiyeci selin önüne kum torbaları dizer", "Dede kabaran derenin önüne taşlardan set çeker"]) assert.match(anlasilirSatiri(x, []), /^Su henüz basmadı/, x);
});

test("açıkta mahsur kalan baştan görünür, enkazda ve kuyuda kalan kurtarılınca görünür", () => {
  for (const x of ["Balıkçı kayalıkta mahsur kalan torununu kurtarır", "Çoban karda mahsur kalan koyunlara yol açar", "Oduncu ağacın altında sıkışan adamı kurtarır", "İtfaiyeci çatıda mahsur kalan kediye merdiven uzatır",
    "Avcı kapana sıkışan kurdu kurtarır", "Yaşlı avcı kapana kısılmış yaralı kurdu kurtarır", "Kurt kapana sıkışır, avcı onu kurtarır"]) assert.match(anlasilirSatiri(x, []), /^Mahsur kalan baştan görünür/, x);
  for (const x of ["İtfaiyeci enkazda mahsur kalan çocuğu kurtarır", "Dağda çığ altında kalan dağcıyı köpeği bulur, karı kazar", "Kapının arkasında kalan köpeği kurtarır", "Avcı mağarada kapana kısılmış kurdu kurtarır", "Dağcı kar mağarasında mahsur kalan arkadaşına ulaşır"]) assert.doesNotMatch(anlasilirSatiri(x, []), /baştan görünür/, x);
  assert.doesNotMatch(anlasilirSatiri("Göçebe, taşkın nehri geçerken atının kuyruğuna tutunur", []), /kapı, pencere/);
  assert.match(anlasilirSatiri("Göçebe, taşkın nehri geçerken atının kuyruğuna tutunur", []), /tek sözle yazılır/);
  assert.match(anlasilirSatiri("Sel basan köyde nehirden kaçan aile evin çatısına çıkar", []), /kapı, pencere/);
  // Mahsur kalan kahramanın kendisiyse karede hep vardır.
  for (const x of ["Asansörde mahsur kalan iki yabancı", "Mağarada mahsur kalan çocuklar şarkı söylüyor", "Göçük altında kalan madenci ışığı bekliyor", "Tünelde sıkışan iki arkadaş çıkış arar", "Depoda kilitli kalan yaşlı kadın ekmek yapıyor"]) assert.match(anlasilirSatiri(x, []), /^Mahsur kalan filmin kahramanıdır/, x);
  for (const x of ["Enkaz altında kalan çocuk için gelen köpek", "Asansörde mahsur kalan kız kardeşini kurtaran genç", "Mahsur kalan kediyi indiren itfaiyeci", "Karda mahsur kalan köpeği kurtaran çoban"]) assert.doesNotMatch(anlasilirSatiri(x, []), /filmin kahramanıdır/, x);
  assert.equal(anlasilirSatiri("Zeytin ağacı altında kalan mektup", []), "");
  for (const x of ["Kaptan ıssız adada mahsur kalır, sal yapar", "Çocuk asansörde kilitli kalır", "Astronot uzay gemisinde mahsur kalınca radyoyu onarır", "Dağcı kar mağarasında mahsur kalır"]) assert.doesNotMatch(anlasilirSatiri(x, []), /Mahsur kalan/, x);
});

test("Mars'ta, uzay boşluğunda başlığını açan olay hikâyenin kusurudur", () => {
  const M = "Astronot Mars'ta köpek buluyor";
  for (const x of ["Elif, kendi kaskını zorlukla açıp oksijen hortumunu köpeğin ağzına yerleştirirken titremektedir.", "Astronot başlığını yavaşça çıkarıp gülümser.", "Elif oksijen maskesini köpeğe uzatır."]) assert.equal(havasizdaAcar(M, ["Elif koşar.", x]), x, x);
  for (const x of ["Elif kaskını çıkarmadan köpeğe sarılır.", "Elif geminin içinde kaskını çıkarır.", "Elif kaskının ışığını açar.", "Elif kaskını takar ve dışarı koşar.", "Astronot oksijen tüpünü sırtına takar.", "Elif yedek oksijen tüpünü arkadaşına uzatır."]) assert.equal(havasizdaAcar(M, [x]), "", x);
  for (const [k, x] of [["İtfaiyeci kediyi kurtarır", "İtfaiyeci kaskını çıkarır."], ["Astronot Mars'ta kaskını çıkarıp nefes alır", "Astronot kaskını çıkarır."], ["Çocuk Ay'a bakar", "Çocuk maskesini çıkarır."]]) assert.equal(havasizdaAcar(k, [x]), "", k);
});

test("ufkun ve zeminin sağı solu olmaz; kırık zemin yerini söyler", () => {
  const f = (dunya) => tavanYukarida({ dunya, sahneler: [{ prompt: "The cub walks." }] }).dunya;
  assert.equal(f("The savanna. The horizon lies on the left, the acacia grove stands on the right. A clear sky."), "The savanna, the acacia grove stands on the right. A clear sky.");
  assert.equal(f("The hoop stands on the right, the court floor lies on the left."), "The hoop stands on the right.");
  for (const x of ["The cracked marble floor lies on the left, the stone arch stands on the right.", "The floor lamp stands on the left, the sofa sits on the right."]) assert.equal(f(x), x);
});

test("dost olunacak canlıya vurulmaz, bedeninden parça sökülmez; batan dikeni çıkarmak ve ağrıyan dişi çekmek yardımdır", () => {
  const KONU = "Küçük kız ile ejderha arkadaş oluyor";
  for (const x of ["Küçük kız, mağaranın içinde dev ejderhanın parlayan mavi puluna sert bir taşla vurarak onu yerinden çıkarmaya çalışır.", "Kız ejderhanın kuyruğundan bir pul koparır.", "Çocuk köpeğe sopayla vurur.", "Kız ejderhanın pulunu söker."]) assert.equal(dostaVuran(KONU, ["Kız mağaraya girer.", x]), x);
  for (const x of ["Kız ejderhanın kanadına batan dikeni söker.", "Kız ejderhanın kanadına saplanan oku söker.", "Kız ejderhanın ağrıyan dişini çeker.", "Çocuk köpeğin patisindeki dikeni çıkarır.", "Güneş ejderhanın pullarına vurur.", "Ejderhanın kanadı kapıya vurur.", "Kız ejderhanın ayağına dolanan zinciri taşla vurarak kırar.", "Kız ejderhanın boynundaki zinciri baltayla keser.", "Çoban koyunun tüylerini kırpar.", "Kız köpeğin tırnaklarını keser.", "Kız ejderhanın pullarını kazıyıp temizler.", "Kız ejderhaya sopayla ateşi gösterir.", "Çocuk, atın ayağına takılan çiviyi çekiçle vurarak çıkarır."]) assert.equal(dostaVuran(KONU, [x]), "", x);
  assert.equal(dostaVuran("Şövalye ejderhayla savaşır", ["Şövalye ejderhaya kılıçla vurur."]), "");
});

test("içinde durulan yer kendi sağında durmaz: atölyenin içinde ikinci atölye, güvertenin yanında ikinci gemi çizilmez", () => {
  const yaz = (dunya) => kendiYani({ dunya, sahneler: [] }).dunya;
  assert.equal(yaz("Interior of a rustic seaside workshop with wooden walls. The stormy ocean lies on the left, the workshop stands on the right. Dim light"), "Interior of a rustic seaside workshop with wooden walls. The stormy ocean lies on the left. Dim light");
  assert.equal(yaz("Interior of a large wooden barn filled with thick black smoke, the burning barn stands on the right, the open field lies on the left"), "Interior of a large wooden barn filled with thick black smoke, the open field lies on the left");
  assert.equal(yaz("The deck of a massive wooden galley, dark oak planks, the ocean lies on the left, the ship stands on the right; a stormy grey sky above"), "The deck of a massive wooden galley, dark oak planks, the ocean lies on the left; a stormy grey sky above");
  for (const d of ["The deck of a wooden galley, the enemy ship stands on the right", "The deck of a steel trawler, the small lifeboat hangs on the left, the wheelhouse stands on the right", "Interior of a small workshop, the wooden workbench stands on the right", "A quiet village square, the village inn stands on the right", "A wooden workshop beside the sea, the workshop stands on the right", "Interior of a hospital corridor, the opposite corridor lies on the left", "Interior of a modest stone forge, the glowing forge stands on the right"]) assert.equal(yaz(d), d);
});

test("yönetmen notu (Micro detail:, marking the end of the scene, highlighting his resolve) resme gitmez, görünen ayrıntı kalır", () => {
  const n = (x) => m(notsuz(film(x)));
  assert.equal(n("Micro detail: a single drop of water rolls down the eagle's wing. The camera holds."), "A single drop of water rolls down the eagle's wing. The camera holds.");
  assert.equal(n("She sits on the bench, marking the end of the scene."), "She sits on the bench.");
  assert.equal(n("Light catches the edge of his scar, highlighting his resolve."), "Light catches the edge of his scar.");
  assert.equal(n("The camera pushes in tightly on the card, emphasizing the transformation."), "The camera pushes in tightly on the card.");
  for (const x of ["The sky glows faintly with a silver rim, highlighting the eagle's feathers.", "He signals the end of the race with a red flag.", "She walks to the board, marking the end of the line with chalk.", "He pulls the lever, closing the scene door behind him.", "The sign reads: closed."]) assert.equal(n(x), x);
});

test("anladığı şey ve dikiş dikerken boynuna bakması yazılmaz, gördüğü şey kalır", () => {
  const n = (x) => m(dusuncesiz(film(x)));
  assert.equal(n("The old man's shoulders drop as he realizes the identity of the stranger. Rain falls."), "The old man's shoulders drop. Rain falls.");
  assert.equal(n("He kneels, pulling a needle through his boot, eyes fixed on the silver locket around his neck."), "He kneels, pulling a needle through his boot.");
  for (const x of ["He stops as he notices the silver necklace in the feathers.", "The cub relaxes as it recognizes her.", "She stands still, eyes fixed on the silver locket around his neck.", "As he recalls the horse, it turns."]) assert.equal(n(x), x);
});

test("yürüyen gölge sonradan görünen kişinin karaltısıdır, duvara düşen gölge gölge kalır", () => {
  const s = (x, ikinci = { ad: "the son", tarif: "a man in his late 30s, short dark hair, wearing a navy jacket" }) => golgeKisi({ ...film([x, "The son reaches out and hands him the shoebox."]), ikinci }).sahneler[0].prompt;
  assert.equal(s("He flinches as a large shadow rushes toward him from the right."), "He flinches as the dark silhouette of a man rushes toward him from the right.");
  assert.equal(s("A tall dark shadow steps out of the alley."), "The dark silhouette of a tall man steps out of the alley.");
  for (const x of ["The shadow of the wall reaches the well.", "A long shadow falls across the floor.", "A dark shadow moves across the wall.", "The shadow disappears into the light."]) assert.equal(s(x), x);
  assert.equal(s("A large shadow rushes toward him.", { ad: "the dog", tarif: "a big black dog with a red collar" }), "A large shadow rushes toward him.");
  assert.equal(s("A large shadow rushes toward him.", null), "A large shadow rushes toward him.");
});

test("elindeki eşya bir de karenin ortasında durmaz, köpek kendi boynundaki tasmayı koklamaz", () => {
  const kutu = (x, ad = "the wooden box") => m(eldekiDurmaz(film(x, { nesne: { ad, tarif: "a palm-sized mahogany box" } })));
  assert.equal(kutu("He grips the wooden box on the rocks. The dark mahogany wooden box sits prominently in the center of the frame. Rain falls."), "He grips the wooden box on the rocks. Rain falls.");
  for (const x of ["He kneels before the wooden box. The wooden box sits in the center of the frame.", "He holds the wooden box. The wooden box is cracked.", "He holds the rope. The wooden box sits in the center of the frame.", "He holds the wooden box. The wooden table stands in the center of the room."]) assert.equal(kutu(x), x);
  const kopek = (x, tarif = "a golden retriever dog, wearing an old brown leather collar") => m(kendiTasmasi(film(x, { ikinci: { ad: "the dog", tarif } })));
  assert.equal(kopek("The dog trots beside him, sniffing the old brown leather collar with curiosity."), "The dog trots beside him, sniffing the ground with curiosity.");
  for (const x of ["He picks up the lost collar, sniffing the collar.", "The dog sniffs the wooden box."]) assert.equal(kopek(x), x);
  assert.equal(kopek("The dog sniffs the old leather collar on the table.", "a golden retriever dog, thick fur"), "The dog sniffs the old leather collar on the table.");
});

test("ayağındaki ayakkabı tarifteki ayakkabıdır, tek insanın kaldırdığı taş dev değildir", () => {
  const a = (x, karakter = "A man in his late 60s, wearing a long brown tunic and worn tan leather sandals") => m(ayagindaki({ ...film(x), karakter }));
  assert.equal(a("He runs toward the arch, heavy boots thudding against the marble."), "He runs toward the arch, sandals thudding against the marble.");
  assert.equal(a("She sprints up the steps, her shoes striking the stone.", "A girl, 9, barefoot, wearing a blue dress"), "She sprints up the steps, her bare feet striking the stone.");
  for (const x of ["He runs, sandals thudding against the marble.", "The soldier runs past, heavy boots thudding on the marble.", "He looks at the row of boots standing by the door.", "He and the soldier run, boots striking the stone.", "He takes off the boots, boots slipping on the mud."]) assert.equal(a(x), x);
  assert.equal(a("He runs, boots thudding on the road.", "A man in a grey coat"), "He runs, boots thudding on the road.");
  const k = (x, karakter = "A man in his late 60s, coarse grey beard") => m(kaldirilanYuk({ ...film(x), karakter }));
  assert.equal(k("He heaves a massive, heavy stone slab upward, jaw clenched."), "He heaves a heavy stone slab upward, jaw clenched.");
  assert.equal(k("She lifts the huge wooden beam."), "She lifts the heavy wooden beam.");
  for (const x of ["He lifts the massive stone with a lever.", "He pushes the massive stone.", "He raises the giant flag.", "He lifts the stone."]) assert.equal(k(x), x);
  assert.equal(k("He lifts the massive boulder.", "A giant stone golem, a man made of rock"), "He lifts the massive boulder.");
});

test("tilkinin üstüne örtülen palto kahramanın üstünden çıkmıştır, kendi üstündeki ve içine aldığı durur", () => {
  const K = "A man in his late 60s, silver hair, wearing a heavy charcoal wool coat over a grey shirt, a mustard yellow scarf, dark trousers and boots";
  const a = (x, karakter = K, ek = {}) => m(ustundenAlinan({ ...film([].concat(x), ek), karakter }));
  for (const [x, y] of [
    ["He covers the fox with his charcoal wool coat, his face soft.", "He drapes his charcoal wool coat over the fox, his face soft."],
    ["He kneels, wrapping the wet puppy in the coat, eyes low.", "He kneels, wrapping his coat around the wet puppy, eyes low."],
    ["He covers the horse's eyes with his coat.", "He drapes his coat over the horse's eyes."],
    ["He ties the scarf around the dog's leg.", "He wraps his scarf around the dog's leg."],
    ["He drapes the coat over the fox.", "He drapes his coat over the fox."],
    ["He pulls his mustard yellow scarf from his neck to cover the fox's head.", "He takes off his mustard yellow scarf to cover the fox's head."],
    ["He covers his daughter with his coat.", "He drapes his coat over his daughter."],
  ]) assert.equal(a(x), y);
  assert.equal(a("She wraps the kitten in her cardigan.", "A woman in her late 70s, wearing a grey wool cardigan and slippers"), "She wraps her cardigan around the kitten.");
  for (const x of ["He covers his face with his scarf.", "He wraps the scarf around his neck.", "He pulls his coat around his shoulders.", "He tucks the puppy inside his coat.", "He hangs the coat on the hook.", "He covers the table with a white cloth from his coat pocket.",
    "He wraps his arms around the boy, his coat flapping.", "He wraps the rope around the post with his scarf.", "He throws his coat over the flames to smother them.", "He wraps his fingers in his scarf.", "He covers the wagon with a canvas sheet.", "He puts his coat on the boy."]) assert.equal(a(x), x);
  // Paltosunun içinden bakan yavru: palto hâlâ üstünde. Oğlanın da paltosu varsa hangisi olduğu bilinmez.
  assert.equal(a(["He wraps the puppy in his coat.", "The puppy peeks out from under his coat."]), "He wraps the puppy in his coat.");
  assert.equal(a(["The woman pulls the old cardigan tightly around the cat, tucking the small shape against her chest.", "She holds the cat, her gaze on a faded photograph tucked inside the old cardigan."], "A woman in her late 70s. She wears a green dress and a thick grey wool cardigan"), "The woman wraps her old cardigan around the cat, tucking the small shape against her chest.");
  assert.equal(a("He covers the boy with his coat.", K, { ikinci: { ad: "the boy", tarif: "a boy in a blue coat" } }), "He covers the boy with his coat.");
  assert.equal(a("He covers the fox with his coat.", "A man in a grey shirt and boots"), "He covers the fox with his coat.");
  assert.equal(a("It covers the nest with its cape.", "A red fox wearing a small green cape"), "It covers the nest with its cape.");
});

test("görüntü modelinin okumadığı olumsuz hava sözü düşer, yer sözü ve hikâyenin olumsuzu kalır; üç özne virgülle sayılır", () => {
  const d = (dunya) => olumsuzsuz(film("He walks.", { dunya })).dunya;
  for (const [x, y] of [
    ["The air is clear with no dust or wind visible.", "The air is clear."], ["Midday with a pale blue sky, clear air with no dust, warm sunlight.", "Midday with a pale blue sky, clear air, warm sunlight."],
    ["Clear pale blue sky, no clouds, dry dusty air.", "Clear pale blue sky, dry dusty air."], ["A desert. There is no wind. Sand lies flat.", "A desert. Sand lies flat."],
  ]) assert.equal(d(x), y);
  for (const x of ["A field with no trees, only grass.", "No smoke rises from the chimney.", "He finds no rain in the barrel.", "An empty street with no cars.", "There is no way out."]) assert.equal(d(x), x);
  assert.equal(m(ucOzne(film("He and the first boy and the second boy pull the sack."))), "He, the first boy and the second boy pull the sack.");
  for (const x of ["He and the first boy pull the sack.", "He and the dog and the cat run."]) assert.equal(m(ucOzne(film(x))), x);
});

test("sokakta geçen hikâyeye uçurum girmez; dağ, çatı, köprü konusunda ve benzetmede söz kalır", () => {
  const SOKAK = "Yaşlı seyyah, torunu ve atıyla eski kentin taş sokağında at kaymasın diye nallarına çuval bezi bağlar";
  const u = (konu, soz, olay = "At kayar.") => olmayanUcurum(konu, [{ olay: "Seyyah çömelir.", seslendirme: "Bez neye yarar?" }, { olay, seslendirme: soz }]);
  assert.equal(u(SOKAK, "Bir hata, küçük çocuğu uçuruma sürükleyebilirdi!"), "Bir hata, küçük çocuğu uçuruma sürükleyebilirdi!");
  assert.equal(u(SOKAK, "At kaydı!", "At uçurumun kenarına kayar."), "At uçurumun kenarına kayar.");
  for (const [konu, soz] of [["Dağ köyünün sokağında çoban koyunu arar", "Uçurum tam önündeydi!"], ["Dağcı uçurumda ipe tutunur", "Uçurum dipsizdi!"], ["Cambaz çatıdan sokağa ip gerer", "Altı uçurumdu!"], [SOKAK, "At kaydı ve yük devrildi!"], ["Aşçı mutfakta kazanı devirir", "Kazan uçurum gibi derindi!"]]) assert.equal(u(konu, soz), "", soz);
});

test("atın ayağına bağlanan çuval bezi çuval diye çizilmez, dolu çuval çuval kalır", () => {
  const p = cuvalBezi(film("He pulls the old burlap sacks tight around the horse's leg.", { nesne: { ad: "the old burlap sacks", tarif: "coarse, tan-colored fabric strips, frayed at the edges" } }));
  assert.equal(p.nesne.ad, "the old burlap strips");
  assert.equal(m(p), "He pulls the old burlap strips tight around the horse's leg.");
  for (const nesne of [{ ad: "the burlap sack", tarif: "a heavy sack filled with grain, tied with a cloth strip" }, { ad: "the grain sack", tarif: "a heavy cloth sack" }, null]) assert.equal(m(cuvalBezi(film("He lifts the burlap sack.", { nesne }))), "He lifts the burlap sack.");
});

test("çözülüp sütuna bağlanan yular eşeğin tarifinde kalmaz, çözülmeyen kalır", () => {
  const ESEK = { ad: "the donkey", tarif: "a sturdy grey donkey, coarse thick fur, long ears, with a dark brown leather halter" };
  const t = (x, ikinci = ESEK) => cozulenKosum(film(x, { ikinci })).ikinci.tarif;
  assert.equal(t(["She leans down to untie the dark brown leather halter from the donkey's neck.", "She ties the halter around the pillar."]), "a sturdy grey donkey, coarse thick fur, long ears");
  for (const x of ["She holds the halter and leads the donkey.", "She takes the halter in her hand.", "She unties the rope from the post."]) assert.equal(t(x), ESEK.tarif, x);
  const COCUK = { ad: "the boy", tarif: "a 7-year-old boy with a red ribbon" };
  assert.equal(t("He takes the ribbon off the box.", COCUK), COCUK.tarif);
});

test("küçük çocuk yetişkinin yanında ayaktaysa çekim dize iner; kucaktaki, çömelinen ve on yaşından büyük çocukta kalır", () => {
  const OGLAN = { ad: "the little boy", tarif: "a 6-year-old boy, messy sandy hair, wearing a cream shirt" };
  const c = (x, ikinci = OGLAN, ek = {}) => m(cocukKadraji(film(x, { ikinci, ...ek })));
  assert.equal(c("She ties the rope. The little boy stands beside her. Waist-up medium shot, tracking shot."), "She ties the rope. The little boy stands beside her. Medium wide shot, tracking shot.");
  for (const x of ["She kneels. The little boy stands beside her. Waist-up medium shot.", "She lifts the little boy. The little boy stands beside her. Waist-up medium shot.", "She looks at the little boy. Waist-up medium shot.", "The little boy stands on the bench. Waist-up medium shot.", "The little boy stands beside her. Close-up of the face."]) assert.equal(c(x), x);
  const y = "The little boy stands beside her. Waist-up medium shot.";
  assert.equal(c(y, { ad: "the little boy", tarif: "a 14-year-old boy in a grey coat" }), y);
  assert.equal(c(y, OGLAN, { karakter: "A 7-year-old girl, a small woman's hat on her head" }), y);
});

test("yanan meşaleye iki kolla sarılınmaz, sapından tutulur; büyük yüke ve bebeğe sarılan kol kalır", () => {
  const t = (x) => m(sapindanTutan(film(x)));
  assert.equal(t("He lunges forward and grips the silver metal handle of the baby stroller with both of his arms wrapped tightly around it."), "He lunges forward and grips the silver metal handle of the baby stroller with both hands.");
  for (const x of ["He holds the golden vase with both arms wrapped around it.", "He grips the handle, both of his arms wrapped around the dog."]) assert.equal(t(x), x);
  assert.equal(t("He walks toward the exit, both of his arms wrapped around the torch. The cloth burns."), "He walks toward the exit, both his hands gripping the torch. The cloth burns.");
  assert.equal(t("She leads the horse, both of her arms wrapped around the leather reins."), "She leads the horse, both her hands gripping the leather reins.");
  assert.equal(t("He holds the torch on the ground, the dog walks beside him."), "He holds the torch just above the ground, the dog walks beside him.");
  for (const x of ["He runs, both of his arms wrapped around the bundled baby.", "Both of his arms wrapped around the beehive, he runs.", "He clings on, both arms wrapped around the wooden pole.", "She wraps both of her arms around the lamp.", "He leans in, both of his arms wrapped around the lamp post.", "Both of his arms wrapped around the sack of candle wax, he walks.", "The lantern stands on the ground.", "He holds the lantern low."]) assert.equal(t(x), x);
});

test("kamera cümlesinde aynı ölçek iki kez yazılmaz, farklı ölçek ve başka cümle kalır", () => {
  const t = tekKezOlcek;
  assert.equal(t("He walks. Medium wide shot, the apprentice holds the torch, tracking shot, medium wide shot."), "He walks. Medium wide shot, the apprentice holds the torch, tracking shot.");
  for (const x of ["He walks. Medium wide shot, tracking shot, shallow depth of field.", "He walks. Wide shot, then a medium wide shot.", "He walks. Medium shot of the man, medium shot of the dog.", "He walks. Medium shot of the man, wide shot of the valley.", "He walks. Medium shot, focusing on his strained face."]) assert.equal(t(x), x);
  assert.equal(t("He turns the wheel. Waist-up medium shot, tracking shot, medium wide shot, sharp focus."), "He turns the wheel. Medium wide shot, tracking shot, sharp focus.");
  assert.equal(t("He walks. Handheld shot, sharp focus on his grit."), "He walks. Handheld shot, sharp focus.");
  assert.equal(t("He walks. Handheld shot, focusing on the physical effort."), "He walks. Handheld shot.");
});

test("sokaktaki çukur uçurum diye yazılmaz; figür olarak boşluğa bakan, köprülü ve dağ yolu kalır", () => {
  const f = (dunya, prompt) => { const y = boslukAdi(film(prompt, { dunya })); return `${y.dunya} | ${m(y)}`; };
  assert.equal(f("The ancient stone street of a ruined city. The deep dark abyss lies on the left", "He heaves a beam toward the abyss."), "The ancient stone street of a ruined city. The deep dark pit lies on the left | He heaves a beam toward the pit.");
  for (const [d, x] of [["A narrow street, a shop on the left", "He stares into the void."], ["A quiet office", "He stares into the abyss."]]) assert.equal(f(d, x), `${d} | ${x}`);
  assert.match(f("A mountain road. The dark abyss lies on the left", "He runs beside the abyss."), /gorge/);
});

test("kamera cümlesi \"grup\" demez, kimin göründüğü sahnede yazılıdır; bir çift eldiven ve yüz odağı kalır", () => {
  const t = (x) => m(kumesiz(film(x)));
  assert.equal(t("The goat trots. A medium wide shot, tracking shot, focusing on the group."), "The goat trots. A medium wide shot, tracking shot.");
  assert.equal(t("She lowers the jar. Medium wide shot, tracking shot, focusing on the trio and the well."), "She lowers the jar. Medium wide shot, tracking shot.");
  assert.equal(tekKezOlcek("She smiles. Medium wide shot, tracking shot, focus on the reunion."), "She smiles. Medium wide shot, tracking shot.");
  assert.equal(t("They run. Low-angle handheld shot, following the sudden movement, focus on the rushing figures."), "They run. Low-angle handheld shot, following the sudden movement.");
  assert.equal(t("They hug. Medium shot, handheld shot, focus on the group's emotional reunion."), "They hug. Medium shot, handheld shot.");
  assert.equal(t("She carves. Medium shot, focus on the wooden figures."), "She carves. Medium shot, focus on the wooden figures.");
  assert.equal(t("They run. Front tracking shot, sharp focus on the trio, eye-level."), "They run. Front tracking shot, eye-level.");
  assert.equal(t("He points. A waist-up medium shot, tracking shot, keeping the trio in the frame."), "He points. A waist-up medium shot, tracking shot.");
  for (const x of ["He sews. Close-up shot, focusing on the pair of gloves.", "He walks. Medium shot, focusing on his face.", "The group walks along the road. Wide shot."]) assert.equal(t(x), x);
});

test("yardım edenler görünürken söz \"tek başına\" demez; soru, olumsuz söz ve yalnız sahne kalır", () => {
  const t = (olay, seslendirme) => tekBasina([{ olay: "Çark durur.", seslendirme: "Su kesildi!" }, { olay, seslendirme }]);
  const YARDIM = "Değirmenci yürürken, iki komşusu hızla değirmene koşarak çarkın kenarlarından destek verirler.", SOZ = "Köyün ekmeği tehlikedeydi, o bu yükü tek başına sırtlanmıştı!";
  assert.equal(t(YARDIM, SOZ), SOZ);
  assert.equal(t("Komşuları yardımına koşar.", SOZ), SOZ);
  for (const [olay, soz] of [["Değirmenci çarkın içinde yürür.", SOZ], [YARDIM, "Bu çarkı tek başına nasıl döndürecekti?"], [YARDIM, "Artık tek başına değildi!"], [YARDIM, "Tek başına başaramazdı, komşuları koştu!"], [YARDIM, "Saatlerce tek başına yürüdü, ta ki komşuları gelene dek!"], ["Komşuları uzaktan onu izler.", SOZ], ["Meşaleli köylülerin önünde kollarını açar.", "Bütün köyün önüne tek başına geçti."]]) assert.equal(t(olay, soz), "", soz);
  assert.equal(tekBasina(undefined), "");
});

test("dolan çuvalın adı ve tarifi boş demez, dolana kadarki sahneler der; hiç dolmayan çanta kalır", () => {
  const SAHNE = ["He walks inside the wheel. The empty flour sacks lie in the corner.", "He pushes the timber. The flour sacks lie in the shadows.", "He turns the wheel. The empty flour sacks now bulge with heavy grain."];
  const y = dolanEsya(film(SAHNE, { nesne: { ad: "the empty flour sacks", tarif: "large coarse beige linen sacks, limp and hollow, tied with string" } }));
  assert.deepEqual(y.nesne, { ad: "the flour sacks", tarif: "large coarse beige linen sacks, tied with string" });
  assert.deepEqual(y.sahneler.map((x) => x.prompt), [SAHNE[0], "He pushes the timber. The empty flour sacks lie in the shadows.", "He turns the wheel. The flour sacks now bulge with heavy grain."]);
  for (const p of [film(SAHNE.slice(0, 2), { nesne: { ad: "the empty flour sacks", tarif: "limp sacks" } }), film(["He runs.", "The bowl is full of milk."], { nesne: { ad: "the bowl", tarif: "a small bowl" } }), film(["He runs.", "The backpack lies open, his eyes brimming with tears."], { nesne: { ad: "the empty backpack", tarif: "a tan backpack, empty and slumped" } }), film("He runs.", { nesne: "the empty cup" })]) assert.equal(dolanEsya(p), p);
});

test("işi yazılan komşu aynı cümlede ikinci kez yanda durmaz; bir kez anılan ve başka cümledeki kalır", () => {
  const EK = { ikinci: { ad: "the neighbor", tarif: "A sturdy man" }, ucuncu: { ad: "the second neighbor", tarif: "A slender man" } }, t = (x, ek = EK) => m(ikiKezYanda(film(x, ek)));
  assert.equal(t("He turns the wheel, the second neighbor helping him pull the lever, the neighbor beside him, the second neighbor near them. Dust settles."), "He turns the wheel, the second neighbor helping him pull the lever, the neighbor beside him. Dust settles.");
  for (const x of ["He turns the wheel, the neighbor beside him, the second neighbor near them.", "He waves at the neighbor. He turns, the neighbor beside him.", "He takes the neighbor's hat, the neighbor beside him."]) assert.equal(t(x), x);
  assert.equal(t("He runs, the dog near him.", {}), "He runs, the dog near him.");
});

test("üç kişi, dev taş ya da at bel üstü çekime sığmaz; diz çöken, sarılan ve iki kişilik sahne kalır", () => {
  const EK = { ikinci: { ad: "the first neighbor", tarif: "a man in his thirties" }, ucuncu: { ad: "the second neighbor", tarif: "a man in his forties" }, nesne: { ad: "the stone block", tarif: "a massive grey granite block" } };
  const t = (x, ek = {}) => m(ucluKadraj(film(x, { ...EK, ...ek })));
  const X = "He and the first neighbor press the stone block, the second neighbor pushes from the right. Waist-up medium shot, tracking shot.";
  assert.equal(t(X), X.replace("Waist-up medium", "Medium wide"));
  assert.equal(t(`${X} A pile of loose dirt sits at the edge of the frame.`), `${X.replace("Waist-up medium", "Medium wide")} A pile of loose dirt sits at the edge of the frame.`);
  const AT = "He leads the horse, the boy walks beside them. Waist-up medium shot.";
  assert.equal(t(AT, { ikinci: { ad: "the boy", tarif: "a boy" }, ucuncu: { ad: "the horse", tarif: "a brown horse" }, nesne: null }), AT.replace("Waist-up medium", "Medium wide"));
  const KAYIK = "He points at the water, the first neighbor pulls the old wooden boat, the second neighbor holds a rope. Waist-up medium shot.";
  assert.equal(t(KAYIK, { nesne: null }), KAYIK.replace("Waist-up medium", "Medium wide"));
  // Eşya küçükken de yan yana duran üç insan dikey karede kesilir (116. deneme).
  assert.equal(t(X, { nesne: { ad: "the box", tarif: "a small wooden box" } }), X.replace("Waist-up medium", "Medium wide"));
  for (const [x, ek] of [[X, { ucuncu: { ad: "the second neighbor", tarif: "a small brown dog" }, nesne: { ad: "the box", tarif: "a small wooden box" } }], [X, { ucuncu: null }], ["He pushes the stone block with the first neighbor. Waist-up medium shot.", {}], ["He kneels by the stone block, the first neighbor and the second neighbor beside him. Waist-up medium shot.", {}], ["He hugs the first neighbor by the stone block, the second neighbor near them. Waist-up medium shot.", {}], [X.replace("Waist-up medium shot", "Close-up of the face"), {}]]) assert.equal(t(x, ek), x);
});

test("taş blok takla atmaz, kütüklerin üstünde düz ilerler; eski çağda şantiye yazılmaz", () => {
  const t = (x, dunya = "A quiet yard") => { const y = duzTas(film(x, { dunya })); return `${y.dunya} | ${m(y)}`; };
  assert.equal(t("The stone block rolls slowly over the wooden logs, grinding against the wood."), "A quiet yard | The stone block moves slowly forward, its flat base on the turning wooden logs, grinding against the wood.");
  for (const x of ["The barrel rolls over the logs.", "The cart rolls down the street.", "The boulder rolls down the hill.", "The logs roll under the stone block."]) assert.equal(t(x), `A quiet yard | ${x}`);
  assert.equal(t("He runs.", "Exterior of a dusty construction site, ancient stone structures"), "Exterior of a dusty stonemason's yard, ancient stone structures | He runs.");
  for (const d of ["A modern construction site beside a road", "A construction site beside an ancient wall, a yellow crane"]) assert.equal(t("He runs.", d), `${d} | He runs.`);
});

test("yol gösterilen kayık boş çıkmaz; konusu boş araba olan, boş sandık bulan ve kayığı boşaltan film kalır", () => {
  const K = "75 yaşındaki taş ustası sisli kıyıda büyük bir ateş yakıp dönen kayığa yol gösterir";
  assert.equal(bosCikan(K, ["Aslında kayık boştu, sadece bir işaret taşıyordu", "Kayık yaklaştı!"]), "Aslında kayık boştu, sadece bir işaret taşıyordu");
  assert.equal(bosCikan(K, ["", "Meğer o boş kayık, fenerin ışığında kıyıya ulaştı."]), "Meğer o boş kayık, fenerin ışığında kıyıya ulaştı.");
  for (const [konu, soz] of [["Hamal yokuşta kayan boş arabayı durdurur", "Araba boştu!"], ["Dalgıç batık sandığı kurtarır", "Aslında sandık boştu!"], ["Balıkçı batan tekneden balıkları döker", "Tekne boşaldı!"], [K, "Kayıkta kürek çeken oğluydu!"], [K, "Kayığı boşalttı, ateşin yanına çekti!"]]) assert.equal(bosCikan(konu, [soz]), "", soz);
  const t = performance.now();
  bosCikan(`${K} ${"kayık ".repeat(5000)}`, ["kayık aslında ".repeat(5000), "boş ".repeat(9000)]);
  assert.ok(performance.now() - t < 500);
});

test("bebek arabasından yalnız oyuncak çıkmaz; kabın boş olduğu son sözden önce söylenmez (206. deneme)", () => {
  const K = "Bebek arabası yokuştan kayıyor";
  assert.equal(bosCikan(K, ["Çünkü bebek arabasının içinde sadece bir oyuncak ayı vardı."]), "Çünkü bebek arabasının içinde sadece bir oyuncak ayı vardı.");
  for (const [konu, soz] of [[K, "Aslında bebeğin elinde tek bir oyuncak vardı"], [K, "Aslında arabada kendi kardeşi uyuyordu"], ["Boş bebek arabası yokuştan kayıyor", "İçinde sadece bir oyuncak vardı"], ["Oyuncak dolu bebek arabası kaçıyor", "İçinde yalnız oyuncak vardı"]]) assert.equal(bosCikan(konu, [soz]), "", soz);
  const p = { kurgu: { final: "Çünkü bebek arabasının içinde sadece bir oyuncak ayı vardı.", yanilgi: "İzleyici içinde bebek var sanır" }, baslik: "Boş bebek arabasının peşindeki koşucu", acilis_adaylari: ["Boş bir arabayı durdurmak için koştu!"], sahneler: [{ olay: "Koşucu boş bebek arabasını boş sokakta kovalar.", seslendirme: "O, boş bir bebek arabasının peşine düştü!" }, { olay: "Örtüyü açar.", seslendirme: "Boş araba onu kandırmıştı!" }] };
  const y = iciSonraAcilir(p, K);
  assert.deepEqual([y.baslik, y.acilis_adaylari[0], y.sahneler[0].olay, y.sahneler[0].seslendirme, y.sahneler[1].seslendirme], ["Bebek arabasının peşindeki koşucu", "Bir arabayı durdurmak için koştu!", "Koşucu bebek arabasını boş sokakta kovalar.", "O, bir bebek arabasının peşine düştü!", "Boş araba onu kandırmıştı!"]);
  for (const [q, konu] of [[p, "Boş bebek arabası yokuştan kayıyor"], [{ ...p, kurgu: { ...p.kurgu, yanilgi: "Araba boş sanılır" } }, K], [{ ...p, kurgu: { final: "Aslında koşucu onun babasıydı" } }, K]]) assert.equal(iciSonraAcilir(q, konu), q);
  const kutucu = { ...p, kurgu: { final: "Aslında kutunun içinde mektup vardı" }, sahneler: [{ olay: "Boş arabasını iter.", seslendirme: "Boş kutucu dükkânı kapandı!" }, p.sahneler[1]] };
  assert.deepEqual(iciSonraAcilir(kutucu, "Kutu").sahneler[0], kutucu.sahneler[0]);
});

test("konunun yaktığı büyük ateş son sahnede yok olmaz; sönen ateş, başka yer, yüz çekimi ve ateşsiz konu kalır", () => {
  const K = "Taş ustası kıyıda büyük bir ateş yakıp dönen kayığa yol gösterir", ADAM = { karakter: "A 75-year-old man, tall and lean" };
  const t = (x, konu = K, ek = ADAM) => surenAtes(film(x, ek), konu).sahneler.at(-1).prompt;
  const ILK = "He piles logs and the fire catches. Medium wide shot.";
  assert.equal(t([ILK, "He points at the boat. The neighbor holds a rope. Medium wide shot, tracking shot."]), "He points at the boat. The same fire still burns on the ground near him. The neighbor holds a rope. Medium wide shot, tracking shot.");
  for (const [x, konu] of [[[ILK, "He points at the boat, firelight on his face, flames behind him. Wide shot."], K], [[ILK, "The fire dies down. He sits. Wide shot.", "He sleeps. Wide shot."], K], [[ILK, "He smiles. Close-up of the face."], K], [[ILK, "He runs through the dark forest. Wide shot."], K], [[ILK, "He wades into the water. Wide shot."], K], [[ILK, "He points at the boat. Wide shot."], "Taş ustası dönen kayığa el sallar"], [["He runs. Wide shot.", "He points at the boat. Wide shot."], K]]) assert.equal(t(x, konu), x.at(-1), x.at(-1));
  const baska = surenAtes({ ...film([ILK, "He eats. Wide shot."], ADAM), sahneler: [{ prompt: ILK }, { prompt: "He eats. Wide shot.", yer: "Inside a small hut" }] }, K);
  assert.equal(baska.sahneler[1].prompt, "He eats. Wide shot.");
});

test("konunun söylediği yere varılmayan hikâye geri döner; varılan, eş anlamlısı geçen ve yeri olmayan konu kalır", () => {
  const v = (konu, olay) => varilmayanYer(konu, [{ olay: "Kadın küpü yana eğer.", seslendirme: "Küp çatlarsa su biter!" }, { olay, seslendirme: "Su yerini buldu." }]);
  const KUP = "Çömlekçi kadın dev su küpünü kenarı üstünde döndürerek kapıya götürür", KAYIK = "Balıkçı ağır kayığı yağlı kalasların üstünde halatla karaya çeker", SURU = "Çoban kız sürüyü değneğiyle taş ağıla sokar";
  assert.equal(v(KUP, "Komşular küpü köyün ortasındaki kuyuya bırakır."), "kapıya götürür");
  assert.equal(v(KUP, "Kadın küpü eşiğin yanına diker."), "");
  assert.equal(v(KAYIK, "Kayık karanlık suda batar."), "karaya çeker");
  assert.equal(v(KAYIK, "Kayık kıyıda durur."), "");
  assert.equal(v(SURU, "Sürü ovada otlar."), "ağıla sokar");
  for (const konu of ["Balıkçı ağı onarır", "Kadın kapıyı omzuyla iterek açar", "Hamal devrilen ağacı halatla yana çeker"]) assert.equal(v(konu, "Rüzgâr eser."), "", konu);
  assert.equal(varilmayanYer(KUP, undefined), "kapıya götürür");
  // Denemek, istemek, yolda olmak varmak değildir: hikâye başka yerde bitebilir.
  for (const x of ["Balıkçı batan kayığını kıyıya çekmeye çalışır", "Çoban kuzuyu ağıla götürmek için iter", "Balıkçı sandalı karaya çekemez", "Kuş yavrusunu yuvasına taşırken fırtına çıkar", "Kadın küpü kapıya götürmek ister", "Usta kuleye çıkaramadığı ağır çanı kum yığarak yükseltir"]) assert.equal(varilmayanYer(x, [{ olay: "Halat kopar.", seslendirme: "Fırtına durmadı." }]), "", x);
  assert.equal(varilmayanYer("Balıkçı kayığı kıyıya çeker", [{ olay: "Halat kopar.", seslendirme: "Fırtına durmadı." }]), "kıyıya çeker");
});

test("konuda sayılan kardeş, torun, hayvan ya da komşu en az bir olayda görünür", () => {
  const g = (konu, ...olaylar) => gorunmeyenYoldas(konu, olaylar.map((olay) => ({ olay, seslendirme: "Kardeşinin saklandığı kapı gün yüzüne çıktı." })));
  const K = "Genç hamal, küçük kardeşi ve eşeğiyle eski kentin taş sokağında yolu kapatan devrilmiş ağacı eşeğe bağladığı halatla yana çeker";
  // Kardeş yalnız sözde anılıyor: ekranda hiç yok.
  assert.equal(g(K, "Genç hamal halatı tutar.", "Eşek ağır adımlarla ağacı sürükler."), "küçük kardeşi");
  assert.equal(g(K, "Genç hamal ve kardeşi halatı çeker."), "eşeğiyle");
  assert.equal(g("Çoban kız sürüyü ağıla sokar; son anda iki komşusu yardımına koşar", "Kız değneğini uzatır, koyunlar ağıla girer."), "iki komşusu");
  // Başka sözle anılan da görünüyordur.
  for (const x of [["Hamal halatı çeker.", "Kardeşi eşeğin yularını tutar."], ["Çocuk eşeği yürütür."], ["Üçü birlikte ağacı iter."]]) assert.equal(g(K, ...x), "", x.join(" "));
  assert.equal(g("Usta yolu açar; sonunda iki komşusu gelir, işi birlikte bitirirler", "Usta küreği kara sokar, yol açılır."), "iki komşusu");
  assert.equal(g("Çoban kız sürüyü ağıla sokar; son anda iki komşusu yardımına koşar", "İki köylü ağılın kapısını tutar, koyunlar girer."), "");
  // Yanındaki canlı değilse, konu kimseyi saymıyorsa ya da olay İngilizceyse sorulmaz.
  for (const k of ["Genç kadın, sabrı ve kararlılığıyla kapıyı açar", "Usta, çekici ve örsüyle demiri döver", "Ayşe, atkısı ve eldiveniyle karda yürür", "Köpek buzlu göle düşer", undefined]) assert.equal(g(k, "Buz çatırdar, su taşar."), "", k);
  assert.equal(g(K, "He pulls the rope."), "");
  assert.equal(gorunmeyenYoldas(K, undefined), "");
  const b = islemciMs();
  g("genç hamal, " + "kardeşi ".repeat(20000) + "ve eşeğiyle", "ş ".repeat(50000));
  assert.ok(islemciMs() - b < 500);
});

test("eşeğin çektiği ağaca halat bağlıdır, yük durduğu yana doğru çekilmez", () => {
  const KONU = "Genç hamal, küçük kardeşi ve eşeğiyle yolu kapatan devrilmiş ağacı eşeğe bağladığı halatla yana çeker";
  const t = (prompt, konu = KONU, dunya = "An ancient stone street. The fallen tree lies on the left, the small wooden hut stands on the right") => cekenHayvan({ dunya, sahneler: [{ prompt }] }, konu).sahneler[0].prompt;
  assert.equal(t("He hauls the thick hemp rope hand over hand toward the left. His eyes are fixed on the fallen tree. The rope pulls taut between his calloused hands and the donkey's chest harness. Medium wide shot."),
    "He hauls the thick hemp rope hand over hand toward the right. His eyes are fixed on the fallen tree. The rope runs tight from the donkey's chest harness back to the fallen tree behind it. Medium wide shot.");
  assert.equal(t("He pulls the thick hemp rope with all his might. The donkey walks heavily forward, dragging the heavy log. Medium wide shot."),
    "He pulls the thick hemp rope with all his might. The rope runs tight from the donkey's chest harness back to the heavy log behind it. The donkey walks heavily forward, dragging the heavy log. Medium wide shot.");
  // Halat zaten yüke bağlıysa, gevşemişse, sahnede yük ya da hayvan yoksa, konu başka işse dokunulmaz.
  for (const x of ["He pulls the donkey forward. The rope stretches from its harness to the fallen tree. Medium wide shot.", "He rushes to the hut and pulls the door. The rope lies slack beside the donkey and the fallen tree. Medium wide shot.", "He pulls the rope beside the donkey. Medium wide shot.", "He pulls the rope tied to nothing near the fallen tree. Medium wide shot."]) assert.equal(t(x), x);
  const x = "He pulls the rope toward the left. The donkey stands beside the fallen tree. Medium wide shot.";
  for (const k of ["Çoban eşeğiyle ormanda yürür", "Köylü eşeği ağaca bağlar", "Çocuk eşeğe bağladığı halatı çözer", ""]) assert.equal(t(x, k), x, k);
  assert.match(t("He drags the log toward the right. The donkey pulls the rope. Medium wide shot."), /toward the right/);
});

test("bütün bedeniyle görünen kişinin ayrı bir eli karanlıkta asılı durmaz", () => {
  const t = (prompt) => asiliEl({ sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(t("The little brother stands by the open door, a small trembling hand visible in the shadow. Medium wide shot."), "The little brother stands by the open door. Medium wide shot.");
  for (const x of ["He grips the rope, a small scar visible on his hand. Medium shot.", "She waves, one hand on the rail. Medium shot.", "A small hand reaches from behind the tree. Medium shot.", "He kneels, his hand visible on the stone. Medium shot."]) assert.equal(t(x), x);
});

test("koşanın yanındaki hayvan yürüyerek yetişmez", () => {
  const t = (prompt) => kosanaYetisen({ sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(t("He rushes toward the small wooden hut on the right. The donkey walks calmly beside him. Medium wide shot."), "He rushes toward the small wooden hut on the right. The donkey trots beside him. Medium wide shot.");
  assert.equal(t("She runs along the shore. The old dog walks behind her. Medium wide shot."), "She runs along the shore. The old dog runs behind her. Medium wide shot.");
  for (const x of ["He walks up the street. The donkey walks calmly beside him. Medium wide shot.", "He runs his hand along the wall. The donkey walks calmly beside him. Medium wide shot.", "He rushes to the door. The donkey walks away from the well. Medium wide shot.", "Water runs down the street. The donkey walks beside him. Medium wide shot."]) assert.equal(t(x), x);
});

test("uzun ve tekrarlı metin set kalıbını kilitlemez", () => {
  const b = islemciMs();
  for (const x of ["değil ", "nehir ", "taş "]) anlasilirSatiri(x.repeat(3000), []);
  assert.ok(islemciMs() - b < 1000, `${islemciMs() - b} ms`);
});

test("olayda kullanılan değnek yanında yatmaz, elindedir", () => {
  const t = (prompt, olay = "Çoban kız değneğini yana uzatarak koyunları yönlendirir.", ad = "the shepherd's staff") => eldeKullanilan({ nesne: { ad, tarif: "a wooden staff" }, sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  assert.equal(t("She walks. The shepherd's staff with a worn brown leather wrap lies near her hand. Medium shot."), "She walks. The shepherd's staff with a worn brown leather wrap is held firmly in her hand. Medium shot.");
  // Olay kullanıldığını söylemiyorsa, yatan şey o eşya değilse ya da eşya yerdeyse kalır.
  const x = "She sleeps. The shepherd's staff lies near her hand. Medium shot.";
  assert.equal(t(x, "Kız taşın dibinde uyur."), x);
  assert.equal(t(x, undefined, "the clay cup"), x);
  for (const y of ["She walks. The shepherd's staff lies on the dusty ground. Medium shot.", "She walks. The dog lies beside her hand. Medium shot."]) assert.equal(t(y), y);
  assert.equal(eldeKullanilan({ nesne: "the staff", sahneler: [{ prompt: x }] }).sahneler[0].prompt, x);
});

test("sürü sahneden sahneye kaybolmaz, sonunda ağılın içindedir; itilmez, sürülür", () => {
  const K = "12 yaşındaki çoban kız fırtınadan önce sürüyü değneğiyle taş ağıla sokar";
  const t = (konu, ...l) => kalanSuru({ sahneler: l.map((x) => (typeof x === "string" ? { prompt: x } : x)) }, konu).sahneler.map((x) => x.prompt);
  const bir = "She herds the sheep toward the gate. Medium shot.";
  assert.deepEqual(t(K, bir, "The neighbor woman runs toward the girl. Medium wide shot.", "The neighbor man shields the girl. Medium wide shot."),
    [bir, "The neighbor woman runs toward the girl. The sheep move together in the background. Medium wide shot.", "The neighbor man shields the girl. The sheep now stand close together inside the pen behind them. Medium wide shot."]);
  // Sürü zaten oradaysa, yer değiştiyse, yüz çekimiyse, ilk sahnede sürü yoksa dokunulmaz.
  const l = ["The flock enters. Medium shot.", { prompt: "She enters the house. Medium shot.", yer: "Inside the house" }, "Her eyes widen. Close-up shot."];
  assert.deepEqual(t(K, bir, ...l), [bir, l[0], l[1].prompt, l[2]]);
  assert.deepEqual(t(K, "She walks. Medium shot.", "She runs. Medium shot."), ["She walks. Medium shot.", "She runs. Medium shot."]);
  for (const k of ["Çoban kaybolan koyunlarını arar", "Çoban sürüyü kurttan kaçırır", "Köpek göle düşer", undefined]) assert.deepEqual(t(k, bir, "She runs. Medium shot."), [bir, "She runs. Medium shot."], k);
  const s = (prompt) => suruSuren({ sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(s("Soaked with sweat, she pushes the sheep from right to left. Medium shot."), "Soaked with sweat, she herds the sheep from right to left. Medium shot.");
  assert.equal(s("He pushes the sheep pen gate open. Medium shot."), "He pushes the sheep pen gate open. Medium shot.");
});

test("yan yana duran üç insan bel üstü çekime sığmaz", () => {
  const p = (prompt, ikinci = "a middle-aged woman, grey hair in a bun", ucuncu = "a tall man, short grey hair", karakter = "A 12-year-old girl, slight build") => ucluKadraj({ karakter, ikinci: { ad: "the neighbor woman", tarif: ikinci }, ucuncu: { ad: "the neighbor man", tarif: ucuncu }, sahneler: [{ prompt }] }).sahneler[0].prompt;
  const x = "The neighbor woman holds the girl by the hand. The neighbor man stands beside her. Waist-up medium shot, handheld shot.";
  assert.equal(p(x), x.replace("Waist-up medium", "Medium wide"));
  // Sarılan, oturan üçlü birbirine yakındır; iki kişilik sahne ve robot kahraman kalır.
  for (const y of ["The neighbor woman hugs the girl. The neighbor man stands beside her. Waist-up medium shot.", "The neighbor woman sits beside the girl. The neighbor man sits near them. Waist-up medium shot.", "The neighbor woman holds the girl by the hand. Waist-up medium shot."]) assert.equal(p(y), y);
  assert.equal(p(x, undefined, undefined, "A brass robot with round eyes"), x);
});

test("ateşin başındaki komşu yalın ayak değildir; suda, kumda, çamurda ve konu öyle diyorsa kalır", () => {
  const t = (tarif, konu = "Çömlekçi kadın sönen ocağı körükle canlandırır", dunya = "Interior of a rustic pottery workshop", olay = "İki komşu içeri girer.") => ayakkabili({ dunya, ikinci: { ad: "the first neighbor", tarif }, ucuncu: null, sahneler: [{ olay, prompt: "She leans." }] }, konu).ikinci.tarif;
  assert.equal(t("a middle-aged woman, wearing a sage green linen blouse and tan canvas trousers, no shoes."), "a middle-aged woman, wearing a sage green linen blouse and tan canvas trousers, plain leather shoes.");
  assert.equal(t("a small boy, wearing a grey cotton tunic and bare feet"), "a small boy, wearing a grey cotton tunic and plain leather shoes");
  const X = "a younger man, wearing a navy blue cotton shirt and grey linen trousers, barefoot";
  assert.equal(t(X, "Çocuk üzümü ayağıyla ezer"), X);
  assert.equal(t(X, undefined, "A wide sandy beach at dawn"), X);
  assert.equal(t(X, undefined, undefined, "Komşu yalın ayak çamura girer."), X);
  for (const y of ["a brown dog, bare feet", "a man, wearing a linen shirt and leather boots"]) assert.equal(t(y), y);
  assert.equal(ayakkabili({ sahneler: [{ prompt: "x" }] }, undefined).ikinci, undefined);
});

test("yardıma gelen komşular işi bırakıp kahramanı kurtarmaz", () => {
  const K = "10 yaşındaki çırak kervan geçsin diye dereye yassı taşları tek tek dizer; son anda iki komşusu yardımına koşar", SON = "Komşuları kervanı değil, küçük çırağı kurtarmak için yardıma koştu.";
  assert.equal(yarimKalanIs(K, ["Aslında taşlar kızının yoluydu", SON]), SON);
  assert.equal(yarimKalanIs("Usta yolu açar; sonunda iki komşusu gelir, işi birlikte bitirirler", [SON]), SON);
  // Konu kurtarmayı anlatıyorsa, gelen yoksa, koruyan kahramanın kendisiyse ya da iş bitiyorsa sorulmaz.
  assert.equal(yarimKalanIs("Çocuk boğulmak üzereyken iki komşusu yardımına koşar", [SON]), "");
  assert.equal(yarimKalanIs("Çırak dereye taş dizer", [SON]), "");
  for (const x of ["Köpek kemiği değil, çocuğu korumak için havlıyordu.", "Komşuları kervan için son taşı koydu.", "Çırak taşları kendi için değil, kervan için dizmişti.", undefined]) assert.equal(yarimKalanIs(K, [x]), "", x);
  const b = islemciMs();
  for (const x of ["komşu ", "iki ", "komşu değil, ", "değil a "]) yarimKalanIs(x.repeat(4000), [x.repeat(4000)]), yarimKalanIs(K, [x.repeat(4000)]);
  assert.ok(islemciMs() - b < 1000, `${islemciMs() - b} ms`);
});

test("üstüne basamak taşı dizilen dere sığdır; başka suya, kıyıda dizilen taşa dokunulmaz", () => {
  const K = "10 yaşındaki çırak kervan geçsin diye dereye yassı taşları tek tek dizer";
  const t = (konu, x, dunya = "The river lies on the left, the muddy bank stands on the right.") => { const p = sigDere({ dunya, sahneler: [{ prompt: x }] }, konu); return `${p.dunya} | ${p.sahneler[0].prompt}`; };
  assert.equal(t(K, "Waist-deep in the water, the apprentice places the flat stones. The water stays around his waist and hides his legs. Medium shot."),
    "The shallow stream lies on the left, the muddy bank stands on the right. | Shin-deep in the water, the apprentice places the flat stones. The shallow water runs around his shins. Medium shot.");
  assert.match(t(K, "Tiny bubbles rise in the water around his submerged waist. The indigo sash is tied around his waist."), /around his shins\. The indigo sash is tied around his waist\./);
  assert.match(t(K, "The cold water stays around the boy's waist as they drag him."), /The shallow water runs around the boy's shins as they drag him\./);
  const derin = "Waist-deep in the water, he pulls the rope. The water stays around his waist and hides his legs.";
  for (const konu of ["Balıkçı derin nehirde takılan ağı çeker", "Çocuk nehre taş atar", "Çocuk nehir kıyısında yassı taşları üst üste dizer", "Çırak derenin kenarına taşları dizip kule yapar", "Çaycı çay tepsisini taş tezgâha dizer", "", undefined]) assert.ok(t(konu, derin).endsWith(derin), String(konu));
  assert.match(anlasilirSatiri(K, []), /^Dere sığdır/);
  assert.doesNotMatch(anlasilirSatiri("Çocuk nehir kıyısında yassı taşları üst üste dizer", []), /Dere sığdır/);
  const b = islemciMs();
  for (const x of ["dere ", "dereye taş ", "the water stays ", "a "]) sigDere({ dunya: x.repeat(3000), sahneler: [{ prompt: x.repeat(3000) }] }, `${K} ${x.repeat(3000)}`);
  assert.ok(islemciMs() - b < 1000, `${islemciMs() - b} ms`);
});

test("kürekle yol açanın arkası açılmış yoldur, atılan kar yanındadır", () => {
  const t = (x) => acilanYol({ sahneler: [{ prompt: x }] }).sahneler[0].prompt;
  assert.equal(t("He drags the shovel through the thick snow. Snow piles up behind him, marking the narrow cleared trail. Medium shot."),
    "He drags the shovel through the thick snow. The narrow cleared path runs behind him between two banks of shoveled snow. Medium shot.");
  for (const x of ["He walks into the wind. Snow piles up behind him.", "He lifts the shovel. Snow piles up behind the door.", "He digs with the shovel. Sand piles up behind him."]) assert.equal(t(x), x);
  assert.deepEqual(acilanYol({}), {});
});

test("kerpiç çamuru sığ çukurda çiğnenir; öteki çukurlara dokunulmaz", () => {
  const K = "12 yaşındaki çoban kız kerpiç çamurunu büyük bir çukurda çıplak ayağıyla çiğner";
  const D = "A large earthen pit, the ground is thick with mud and straw. A pale grey sky is visible through the opening, overcast.";
  const t = (konu, x) => { const p = sigCukur({ dunya: D, sahneler: [{ yer: "Inside the large earthen pit", prompt: x }] }, konu); return [p.dunya, p.sahneler[0].yer, p.sahneler[0].prompt]; };
  assert.deepEqual(t(K, "She walks through the thick sludge from right to left toward the mud pit. She stomps into the deep sludge, with the dark walls behind her."),
    ["A wide shallow earthen pit, the ground is thick with mud and straw. A pale grey sky is above the low rim, overcast.", "Inside the wide shallow earthen pit", "She walks through the thick sludge from right to left. She stomps into the ankle-deep sludge."]);
  const x = "She walks toward the mud pit, with the dark walls behind her. The deep mud holds the wheel.";
  for (const konu of ["Tilki çamurlu derin çukurdan çıkmaya çalışır", "Çoban derin çukurun üstüne kalas uzatır", "Kadın çamuru elleriyle yoğurup testi yapar", "Çocuk hamuru çiğner", undefined]) assert.deepEqual(t(konu, x), [D, "Inside the large earthen pit", x], String(konu));
});

test("çocuğun olduğu filmde şarap çizilmez; yetişkinin filmi, şarap rengi ve konusu şarap olan film olduğu gibi kalır", () => {
  const t = (x, { karakter = "A 10-year-old boy, small and lean", ikinci, konu = "10 yaşındaki çırak üzümü ayağıyla ezer" } = {}) => cocukYaninda({ dunya: "A stone yard.", karakter, ikinci, nesne: { ad: "the wine barrels", tarif: "large oak barrels" }, sahneler: [{ prompt: x }] }, konu);
  const X = "The purple juice flows into the empty wooden wine barrels beside the terracotta wine jars. The red wine shines under a wine-red sky.";
  const p = t(X);
  assert.equal(p.sahneler[0].prompt, "The purple juice flows into the empty wooden barrels beside the clay jars. The grape juice shines under a wine-red sky.");
  assert.equal(p.nesne.ad, "the wooden barrels");
  assert.match(t(X, { karakter: "A 70-year-old man, tall", ikinci: { ad: "the girl", tarif: "an eight-year-old girl, red dress" } }).sahneler[0].prompt, /clay jars/);
  assert.equal(t(X, { karakter: "A 70-year-old man, tall" }).sahneler[0].prompt, X);
  assert.equal(t(X, { konu: "Çocuk dedesinin şarap mahzeninde kaybolur" }).sahneler[0].prompt, X);
});

test("üzüm teknede yalın ayak, bilek boyu ezilir; üzüm suyu sel sayılmaz", () => {
  const K = "10 yaşındaki çırak pekmez için üzümü büyük taş teknede ayağıyla ezer; sonunda iki komşusu gelir, işi birlikte bitirirler";
  const paketi = (x) => ({ karakter: "A 10-year-old boy, small build; a coarse linen tunic, deep ochre trousers, worn leather sandals; a mustard scarf", dunya: "Interior of a rustic stone cellar. The stone basin lies on the left.", sahneler: x.map((y) => ({ yer: "", prompt: y })) });
  const X = ["Waist-deep in the juice, he steps rhythmically from right to left toward the stone basin. The purple liquid stays around his waist and hides his legs. Medium shot.", "He stomps the grapes on the stone basin. The neighbor walks toward the stone basin. Medium shot."];
  const p = ayaklaEzen(suSeviyesi(paketi(X)), K);
  assert.equal(p.karakter, "A 10-year-old boy, small build; a coarse linen tunic, deep ochre trousers rolled up to the knees, bare feet; a mustard scarf");
  assert.equal(p.dunya, "Interior of a rustic stone cellar. The stone basin lies on the left.");
  assert.deepEqual(p.sahneler.map((x) => x.prompt), ["Ankle-deep in the juice, he steps rhythmically in place inside the stone basin. The purple liquid reaches his ankles. Medium shot.", "He stomps the grapes in the stone basin. The neighbor walks toward the stone basin. Medium shot."]);
  // Suya giren kahramanın derinliği eskisi gibi tanınır; elle yapılan iş ve başka konu değişmez.
  assert.match(suSeviyesi(paketi(["Waist-deep in the cold murky water, he pulls the door. Medium shot."])).dunya, /flooded waist-deep/);
  for (const x of ["Waist-deep in the golden grain, he pulls the sack. Medium shot.", "Knee-deep in the wool, he sorts the fleece. Medium shot."]) assert.doesNotMatch(suSeviyesi(paketi([x])).dunya, /flooded/, x);
  for (const konu of ["Kadın üzümü sepete toplar", "Çocuk hamuru elleriyle yoğurur", "Adam ayağıyla kapıyı iter", undefined]) assert.deepEqual(ayaklaEzen(paketi(X), konu), paketi(X), String(konu));
  assert.ok(SIG_IS.test(K.toLocaleLowerCase("tr")) && SIG_IS.test("çırak dereye yassı taşları dizer") && !SIG_IS.test("kenan sel basan evde çatıyı deler"));
  const b = islemciMs();
  for (const x of ["üzüm ayağıyla ", "a ", "the liquid "]) ayaklaEzen(paketi([x.repeat(4000)]), `${K} ${x.repeat(3000)}`);
  assert.ok(islemciMs() - b < 1000, `${islemciMs() - b} ms`);
});

test("dünyada solda duran kuyu sahnede karenin ortasına taşınmaz; uzaktaki ve başka yerde anılmayan eşya kalır", () => {
  const D = "Interior of a stone mill. The well lies on the left, the stone wall stands on the right.";
  const t = (x, yer = "", dunya = D) => ikiYerde({ dunya, sahneler: [{ yer, prompt: x }] }).sahneler[0].prompt;
  assert.equal(t("He pulls the rope, eyes on the dark well shaft. The dark well opening remains in the center of the frame. Medium shot."), "He pulls the rope, eyes on the dark well shaft. Medium shot.");
  for (const [x, yer, d] of [["He pulls the rope. The dark well opening sits in the corner. Medium shot."], ["He leans over the well. The stone wall stands in the background. Medium shot."], ["He leans over the well. The well sits in the center of the yard. Medium shot.", "Elsewhere, in the village square"],
    ["He leans over the well. The bucket sits in the corner. The bucket is full."], ["He leans over the well. The well sits in the center. Medium shot.", "", "A stone yard with a well."]]) assert.equal(t(x, yer, d), x);
  assert.deepEqual(ikiYerde({}), {});
  const b = islemciMs();
  for (const x of ["the well ", "the a ", "The well sits "]) ikiYerde({ dunya: `${D} ${x.repeat(3000)}`, sahneler: [{ prompt: x.repeat(3000) }] });
  assert.ok(islemciMs() - b < 1000, `${islemciMs() - b} ms`);
});

test("çukurun üstüne konan kalas: dünyada ikinci kalas yok, çukurun tek adı var, koyarken ve geçerken ikisi de karede", () => {
  const K = "35 yaşındaki taş ustası Kemal, torunu ve keçisiyle eski kentin taş zemininde derin çukurun üstüne kalas uzatıp keçiyi karşıya geçirir.";
  const D = "The ancient stone-paved courtyard of the old town stretches beneath a pale blue sky. The wooden plank lies across the gap, its rough brown surface gleaming in the light. The crumbling stone walls stand on the right.";
  const X = ["He steadies the rough brown plank across the dark ravine, both hands gripping its ends as he pushes it into place. His eyes stay on the narrow gap ahead. The plank creaks under his weight. Three-quarter front tracking shot follows his focused expression.",
    "He steadies the rough brown plank as the goat steps onto it. Close-up captures his focused gaze and the goat's determined steps.", "He pats the goat on solid ground. Medium wide shot."];
  const p = kalasKoprusu(film(X, { dunya: D }), K);
  assert.equal(p.dunya, "The ancient stone-paved courtyard of the old town stretches beneath a pale blue sky. A deep open pit with broken edges, about two paces wide, cuts across the ground. The crumbling stone walls stand on the right.");
  const C = "Medium wide shot from the side, eye-level, the plank and the open pit below it fully in the frame.";
  assert.equal(m(p), `Standing at the edge of the pit, he steadies the rough brown plank across the dark pit, both hands gripping its near end as he pushes it into place. His eyes stay on the pit ahead. The plank creaks as it settles. ${C}`);
  assert.equal(m(p, 1), `Kneeling at the edge of the pit, he steadies the rough brown plank as the goat steps onto it. ${C}`);
  assert.equal(m(p, 2), X[2]);
  // Üstünde yürüyen adamın ağırlığı kalasındır; çukuru zaten yazan dünya ikinci kez yazmaz; hendek hendek kalır.
  const q = kalasKoprusu(film(["He walks across the beam. The beam bends under his weight. Close-up shot."], { dunya: "A field. A muddy trench lies on the left." }), "Çoban hendeğin üstüne tahta koyup karşıya geçer");
  assert.equal(m(q), "He walks across the beam. The beam bends under his weight. Medium wide shot from the side, eye-level, the beam and the open ditch below it fully in the frame.");
  assert.equal(q.dunya, "A field. A muddy ditch lies on the left.");
  for (const konu of ["Adam çukuru kürekle kazar", "Marangoz kalası rendeler", "Usta duvara kalas uzatır", undefined]) assert.deepEqual(kalasKoprusu(film(X, { dunya: D }), konu), film(X, { dunya: D }), String(konu));
  assert.equal(m(kalasKoprusu(film(["He buttons his trench coat, a gap in his teeth, a hole in his sleeve. Medium shot."]), K)), "He buttons his trench coat, a gap in his teeth, a hole in his sleeve. Medium shot.");
  const b = islemciMs();
  for (const x of ["çukur kalas ", "a ", "he pushes the plank ", "the goat steps ", "The plank "]) kalasKoprusu(film([x.repeat(3000)], { dunya: `${D} ${x.repeat(3000)}` }), `${K} ${x.repeat(2000)}`);
  assert.ok(islemciMs() - b < 1500, `${islemciMs() - b} ms`);
});

test("kucağa alınan çocuk yerdeki hayvana tutunmaz, hayvanın çanı elde değil boynundadır", () => {
  const X = "He lifts the grandson into his arms, the boy’s small hands clutching the goat’s fur as they step off the plank together. The goat’s bell jingles softly. Waist-up shot frames him, the boy, and the goat.";
  assert.equal(m(kucaktanUzanan(film(X))), "He lifts the grandson into his arms, the grandson's arms around his neck as they step off the plank together. The goat stands on the ground beside his legs. The goat’s bell jingles softly. Medium wide shot frames him, the boy, and the goat.");
  for (const x of ["He lifts the boy into his arms, the boy's hands holding the red balloon. Medium shot.", "He lifts the boy onto the saddle, his hands gripping the horse's mane. Medium shot.", "The boy kneels, his hands stroking the goat's fur. Medium shot."]) assert.equal(m(kucaktanUzanan(film(x))), x);
  const esya = (prompt, ek = {}) => boynundaki(film(prompt, { ikinci: { ad: "the goat", tarif: "a white goat" }, nesne: { ad: "the silver bell", tarif: "a small silver bell, about the size of a walnut" }, ...ek })).nesne.tarif;
  assert.equal(esya("The goat’s hooves find balance, the tiny silver bell jingling. Light hits the bell’s shine on its neck."), "a small silver bell, about the size of a walnut, hanging from a cord around the goat's neck");
  for (const x of ["He holds the silver bell, the goat's bell rings.", "The goat's bell lies on the ground.", "The church bell rings above the goat.", "He finds the goat's bell in the grass."]) assert.equal(esya(x), "a small silver bell, about the size of a walnut", x);
  assert.equal(esya("The dog's collar shines.", { ikinci: { ad: "the dog", tarif: "a brown dog" }, nesne: { ad: "the red collar", tarif: "a worn red collar" } }), "a worn red collar, fastened around the dog's neck");
  assert.deepEqual([kucaktanUzanan({}), boynundaki({}), renkNotsuz({})], [{}, {}, {}]);
  const b = islemciMs();
  for (const x of ["he lifts the boy ", "the goat's ", "hold the ", "a "]) { kucaktanUzanan(film(x.repeat(4000))); esya(x.repeat(4000)); }
  assert.ok(islemciMs() - b < 1500, `${islemciMs() - b} ms`);
});

test("tarifteki renk notu çizilmez, giysinin rengi kalır", () => {
  const t = (x) => renkNotsuz(film("He runs.", { karakter: x })).karakter;
  assert.equal(t("A man in his thirties; a single teal scarf wraps around his neck, the only color not found in nature"), "A man in his thirties; a single teal scarf wraps around his neck");
  assert.equal(t("A woman, wearing a coral vest, a color not present in the world, and boots"), "A woman, wearing a coral vest, and boots");
  for (const x of ["A man wearing a coat, a bright teal scarf, the only warm thing he owns", "A woman, a red cap found in the attic"]) assert.equal(t(x), x);
});

test("karaya çekilen kayık suya doğru çekilmez, kalaslar önüne dizilir; yardıma gelen halatı kahramanın elinden almaz", () => {
  const K = "70 yaşındaki değirmenci ağır kayığı yağlı kalasların üstünde halatla karaya çeker; sonunda iki komşusu gelir, işi birlikte bitirirler";
  const X = ["He hauls the thick rope hand over hand, heels digging into the wet sand from right to left toward the shoreline. The waves roll to the shore.", "The first neighbor runs in. He grabs the rope from the man's hands.", "The second neighbor is pulling the other end of the rope near them."];
  const p = birlikteTutan(karayaCeken(film(X, { dunya: "A mill courtyard, the ground covered in wet sand and scattered wooden planks." }), K), K);
  assert.deepEqual(p.sahneler.map((x) => x.prompt), ["He hauls the thick rope hand over hand, heels digging into the wet sand away from the water, up toward the dry ground. The waves roll to the shore.", "The first neighbor runs in. He grabs the rope right behind the man.", "The second neighbor is pulling the same rope near them."]);
  assert.equal(p.dunya, "A mill courtyard, the ground covered in wet sand and a row of greased wooden planks laid crosswise in front of the boat.");
  for (const konu of ["Balıkçı kayığı suya iter", "Hırsız halatı adamın elinden alır", undefined]) assert.deepEqual(birlikteTutan(karayaCeken(film(X), konu), konu), film(X), String(konu));
  const b = islemciMs();
  for (const x of ["he pulls the rope ", "toward the ", "scattered wooden "]) birlikteTutan(karayaCeken(film(x.repeat(4000), { dunya: x.repeat(4000) }), `${K} ${"kayık ".repeat(2000)}`), K);
  assert.ok(islemciMs() - b < 1000, `${islemciMs() - b} ms`);
});

test("yaş yakınlığa uyar: otuz beş yaşında dede olmaz, başkasının torunu ve belirli bir kız yaşı değiştirmez", () => {
  assert.equal(yakininYasi("35 yaşındaki taş ustası Kemal, torunu ve keçisiyle kalas uzatır"), "65 yaşındaki taş ustası Kemal, torunu ve keçisiyle kalas uzatır");
  assert.equal(yakininYasi("40 yaşındaki usta ve torunu taşı iter"), "65 yaşındaki usta ve torunu taşı iter");
  assert.equal(yakininYasi("Genç taşçı, torunu ve keçisiyle yürür"), "Yaşlı taşçı, torunu ve keçisiyle yürür");
  assert.equal(yakininYasi("15 yaşındaki hamal, küçük oğlu ve atıyla yürür"), "35 yaşındaki hamal, küçük oğlu ve atıyla yürür");
  for (const x of ["70 yaşındaki seyyah, torunu ve eşeğiyle yürür", "10 yaşındaki torunu ve köpeğiyle yaşlı çoban yolu açar", "Genç hamal, küçük kardeşi ve eşeğiyle yürür", "20 yaşındaki çırak, ustasının torununu kurtarır", "20 yaşındaki balıkçı, kızı kurtarır", "12 yaşındaki çoban kız, dedesi ve koyunlarıyla yürür",
    "16 yaşındaki çoban, ağanın kızı ve atıyla yürür", "Yaşlı çoban, 9 yaşındaki torunu ve keçisiyle yürür", ""]) assert.equal(yakininYasi(x), x);
});

test("iğne kendi boyunda iridir; konu dev iğne istiyorsa ve büyük olan başka bir şeyse kalır", () => {
  const X = "He pushes a massive iron needle through the sole. The massive door stands behind him.";
  assert.equal(m(eldekiBoyu(film(X), "Genç kunduracı ayakkabıyı iri iğneyle diker")), "He pushes a thick finger-long iron needle through the sole. The massive door stands behind him.");
  assert.equal(eldekiBoyu(film(X, { nesne: { ad: "the giant needle", tarif: "a huge steel needle" } }), "Usta diker").nesne.tarif, "a thick finger-long steel needle");
  for (const konu of ["Dev iğneyle bulutu diken terzi", "Minik terzi iğneyi mızrak gibi tutar", "Devasa iğne sokağa düşer"]) assert.equal(m(eldekiBoyu(film(X), konu)), X, konu);
  assert.deepEqual(eldekiBoyu({}), {});
});

test("aynı yerde ışık hep aynı yandan gelir; başka yerin ışığı, yürüyüş yönü ve yanı yazılmayan ışık kalır", () => {
  const X = ["He pushes the plank. Sunlight slants from the right, casting a soft shadow.", "The goat steps onto it. Soft light from the left highlights the bell.", "He smiles. Warm sunlight falls from the far left, long shadows stretching to the right."];
  assert.deepEqual(tekYonluIsik(film(X)).sahneler.map((x) => x.prompt), [X[0], "The goat steps onto it. Soft light from the right highlights the bell.", "He smiles. Warm sunlight falls from the far right, long shadows stretching to the left."]);
  const baska = film(X); baska.sahneler[1].yer = "Inside the old mill";
  assert.equal(tekYonluIsik(baska).sahneler[1].prompt, X[1]);
  for (const x of [["Sunlight falls from the left.", "He walks through the light as the cart comes from the right."], ["Light from the lantern on the left warms his face.", "He runs from right to left toward the light."], ["Moonlight from the left.", "The light flickers, and a man steps out from the right."]]) assert.deepEqual(tekYonluIsik(film(x)).sahneler.map((y) => y.prompt), x, x[1]);
  assert.deepEqual(tekYonluIsik({}), {});
  const b = islemciMs();
  for (const x of ["light from the ", "sunlight rays glow ", "shadows to the "]) tekYonluIsik(film([x.repeat(4000), `Light from the left ${x.repeat(4000)}`]));
  assert.ok(islemciMs() - b < 1000, `${islemciMs() - b} ms`);
});

test("ana eşyanın değişen hâli tarifinde kalmaz: kuruyan deri, yamanan uçurtma; değişmeyen ve değişmesi istenen kalır", () => {
  const f = (ad, tarif, ...x) => { const y = halDegisen(film(x, { nesne: { ad, tarif } })); return [y.nesne.ad, y.nesne.tarif, ...y.sahneler.map((s) => s.prompt)]; };
  assert.deepEqual(f("the leather strip", "a thin, dark brown wet leather strip with a glistening, reflective surface, arm-long and flexible", "He wraps the leather strip around the leg.", "He pulls the strip tight.", "The dry, dark brown leather strip holds the leg firm."),
    ["the leather strip", "a thin, dark brown leather strip, arm-long and flexible", "He wraps the wet leather strip around the leg.", "He pulls the wet strip tight.", "The dry, dark brown leather strip holds the leg firm."]);
  assert.deepEqual(f("the torn kite", "a red paper kite with a long jagged tear across the middle, wooden frame", "He lifts the torn kite.", "He sews the cloth onto the kite.", "The mended kite climbs into the sky."),
    ["the kite", "a red paper kite, wooden frame", "He lifts the torn kite.", "He sews the cloth onto the torn kite.", "The mended kite climbs into the sky."]);
  assert.deepEqual(f("the cracked bowl", "an old cracked clay bowl", "She holds the bowl.", "The bowl is now whole, a golden line across it."), ["the bowl", "an old clay bowl", "She holds the cracked bowl.", "The bowl is now whole, a golden line across it."]);
  assert.deepEqual(f("the broken bowl", "a large ceramic bowl with jagged edges, cream-colored clay with faded blue patterns, palm-sized fragments", "She touches the broken bowl.", "The repaired bowl sits whole on the table."),
    ["the bowl", "a large ceramic bowl, cream-colored clay with faded blue patterns", "She touches the broken bowl.", "The repaired bowl sits whole on the table."]);
  for (const x of [["the wet rope", "a thick wet rope", "He pulls the rope.", "The rope rests on the dry ground."], ["the cracked bowl", "a cracked clay bowl", "She lifts it.", "She turns the whole cracked bowl in her hands."], ["the torn sail", "a torn white sail", "He grips the sail.", "The sail is not repaired yet."],
    ["the torn sail", "a torn white sail", "The mended sail hangs still.", "He grips the sail."], ["the lantern", "a brass lantern", "He lifts the lantern.", "The dry lantern burns."]]) assert.deepEqual(f(...x), x, x.at(-1));
  assert.deepEqual(halDegisen({}), {});
  const b = islemciMs();
  for (const x of ["dry strip ", "the strip is now ", "with a long jagged "]) f("the wet strip", `a wet strip ${x.repeat(3000)}`, x.repeat(3000), x.repeat(3000), "The dry strip holds.");
  assert.ok(islemciMs() - b < 1500, `${islemciMs() - b} ms`);
});

test("tandır filmi: içi olmayan alet boş olmaz, pişen hamur ekmektir, yere gömülü tandır ayakta durmaz", () => {
  const B = bosAlet(film("The empty bread knife glints on the table. An empty iron key hangs on the wall.", { dunya: "A cottage. The empty bread knife lies on the wooden table", nesne: { ad: "the empty bread knife", tarif: "an empty knife with a dark handle" } }));
  assert.deepEqual([m(B), B.dunya, B.nesne.ad, B.nesne.tarif], ["The bread knife glints on the table. An iron key hangs on the wall.", "A cottage. The bread knife lies on the wooden table", "the bread knife", "a knife with a dark handle"]);
  for (const x of ["The empty bowl sits on the table.", "He opens the empty needle case.", "An empty stone courtyard.", "The empty knife sheath hangs on his belt.", "The street is empty."]) assert.equal(m(bosAlet(film(x))), x);
  assert.equal(m(pisenHamur(film("He hands the piece of cooked dough to the boy. Steam rises from the golden dough beside the raw dough."))), "He hands the piece of flatbread to the boy. Steam rises from the golden bread beside the raw dough.");
  assert.equal(m(pisenHamur(film("He kneads the dough on the table."))), "He kneads the dough on the table.");
  const K = "Yorgun bir öğretmen son unuyla yoğurduğu hamuru kızgın tandırın duvarına yapıştırır", D = "A stone cottage. The tandoor stands on the right, the hearth lies on the left.";
  assert.equal(gomuluTandir(film("He kneels.", { dunya: D }), K).dunya, "A stone cottage. The round clay tandoor, sunk into the floor with its glowing mouth facing up, lies on the right, the hearth lies on the left.");
  for (const [d, konu] of [[D, "Usta tandırı sokağa taşır"], ["A cottage. The tandoor, sunk into the floor, stands on the right.", K], ["A cottage with a stone oven on the right.", K], [D, undefined]]) assert.equal(gomuluTandir(film("He kneels.", { dunya: d }), konu).dunya, d);
  for (const f of [bosAlet, pisenHamur, gomuluTandir]) assert.deepEqual(f({ sahneler: [] }), { sahneler: [] });
  const b = islemciMs();
  for (const x of ["empty iron ", "an empty ", "cooked dough ", "the old hot tandoor "]) { bosAlet(film(x.repeat(4000))); pisenHamur(film(x.repeat(4000))); gomuluTandir(film("He.", { dunya: x.repeat(4000) }), `tandır ${"hamuru ".repeat(4000)}`); }
  assert.ok(islemciMs() - b < 1000, `${islemciMs() - b} ms`);
});

test("kırışık klipte belirmez, zaten yüzdedir; duvarda beliren çizgi ve gözde beliren yaş kalır", () => {
  assert.equal(m(kirisikBelirmez(film("Fine lines of age appear around her eyes. Deep wrinkles slowly form on his weathered forehead."))), "Fine lines of age show around her eyes. Deep wrinkles show on his weathered forehead.");
  for (const x of ["Glowing lines appear on the wall.", "Tears appear in her eyes.", "Fine lines appear across the clay bowl.", "Lines form around the bakery."]) assert.equal(m(kirisikBelirmez(film(x))), x);
});

test("düzelen eşyanın eğikliği dünyada değil sahnededir; fidanı tutan sopa dibinde dik durur (132. deneme)", () => {
  const D = "A windswept garden with damp dark soil. The sapling stands in the center, leaning precariously. The wooden stake lies on the left, a stone wall stands on the right.";
  const uc = (a, b, c, dunya = D) => ({ dunya, sahneler: [a, b, c].map((prompt) => ({ prompt, yer: "" })) });
  const x = duzelenEsya(uc("She kneels on the soil. The sapling bends sharply under a gust.", "She leans in closer. Her hands tremble.", "She ties the yarn. The sapling stands upright and steady."));
  assert.match(x.dunya, /The sapling stands in the center\. The wooden stake/);
  assert.equal(x.sahneler[0].prompt, "She kneels on the soil. The sapling bends sharply under a gust.");
  assert.equal(x.sahneler[1].prompt, "She leans in closer. The sapling is leaning precariously. Her hands tremble.");
  assert.doesNotMatch(x.sahneler[2].prompt, /leaning/);
  // Düzelmeyen, düzelmeyeceği söylenen ya da başka şeyi düzelen sahnede dünya olduğu gibi kalır.
  for (const c of ["She sits down beside the sapling.", "She stands upright beside the sapling.", "The sapling is not steady yet.", "The sapling is still leaning, held steady by her hand."]) { const p = uc("She kneels.", "She leans in.", c); assert.equal(duzelenEsya(p), p, c); }
  const K = "Kadın bahçıvan rüzgârda eğilen fidanı kalın bir sopaya yün iplikle bağlar";
  assert.equal(fidanDestegi(uc("a", "b", "c"), K).dunya, "A windswept garden with damp dark soil. The waist-high sapling stands in the center, leaning precariously. A thick wooden stake stands upright in the soil right beside the sapling, a stone wall stands on the right.");
  assert.match(fidanDestegi(uc("a", "b", "c", "A garden. An old wooden shed stands on the right, a thin chest-high sapling stands on the left."), K).dunya, /a thin chest-high sapling stands/);
  for (const [d, konu] of [[D, "Bahçıvan fidanı söküp yeni yerine diker"], [D, undefined], ["A garden with a tall oak. The wooden stake lies on the left.", K]]) assert.equal(fidanDestegi(uc("a", "b", "c", d), konu).dunya, d);
});

test("yüzün gölgeli yanını güneş aydınlatmaz; gök, pencere ve elindeki fener aydınlatır", () => {
  const cevir = (prompt) => golgeliYan({ dunya: "A yard.", sahneler: [{ prompt, yer: "" }] }).sahneler[0].prompt;
  assert.equal(cevir("He kneels. The shaded side of his face is still softly lit by the setting sun."), "He kneels. The shaded side of his face is still softly lit.");
  assert.equal(cevir("Sunlight hits the shaded side of his face softly."), "Sunlight hits the side of his face softly.");
  for (const x of ["The shaded side of his face is softly lit by the grey sky.", "The shaded side of his face is softly lit by his flashlight.", "The shaded side of her face remains softly lit by the window.", "Soft light hits the side of her face.", "The shaded side of the street is cold, the fire burns."]) assert.equal(cevir(x), x);
});

test("dünyaya yazılan koku düşer", () => {
  assert.equal(kokusuz({ dunya: "A wooden workshop, heavy timber beams, smelling of cedar. The door stands on the left.", sahneler: [{ prompt: "He kneels.", yer: "" }] }).dunya, "A wooden workshop, heavy timber beams. The door stands on the left.");
  const p = { dunya: "A garden full of roses.", sahneler: [{ prompt: "She smells the rose, eyes closed.", yer: "" }] };
  assert.deepEqual(kokusuz(p), p);
});

test("göğe çıkan uçurtma dünyada yerde yatmaz, ipi elden kopmaz, koşarken ip verilmez (130. deneme)", () => {
  const nesne = { ad: "the kite", tarif: "a large diamond-shaped paper kite" }, D = "Exterior of a grassy meadow under a pale grey sky. The torn kite lies on the left, the distant rolling hills stand on the right. A soft breeze blows.";
  const uc = (son, ek = {}) => film(["He kneels facing the kite, scissors in hand.", "He presses the patch over the rip of the kite.", son], { dunya: D, nesne, ...ek });
  const UCAR = "His smile widens. The kite, now patched with bright silk, catches the wind and surges upward.";
  const x = havalanan(uc(UCAR));
  assert.equal(x.dunya, "Exterior of a grassy meadow under a pale grey sky. The distant rolling hills stand on the right. A soft breeze blows.");
  assert.equal(m(x), "He kneels facing the torn kite, scissors in hand.");
  assert.equal(m(x, 2), UCAR);
  assert.equal(havalanan(uc(UCAR, { dunya: "A meadow. The low wall stands on the right, the torn kite lies on the left." })).dunya, "A meadow. The low wall stands on the right.");
  // Hiç havalanmayan, ilk sahnede zaten uçan ya da adı başka olan eşyada dünya olduğu gibi kalır.
  for (const p of [uc("He folds the kite."), uc("The kite lies in the grass, the clouds rise above it."), film([UCAR, "He runs."], { dunya: D, nesne }), uc("A bird soars above the meadow."), uc(UCAR, { nesne: null })]) assert.equal(havalanan(p), p);
  const K = "Genç bir baba yırtılan uçurtmayı kendi gömleğinden kestiği kumaşla yamar", ip = (t, konu = K) => m(ucurtmaIpi(film(t, { nesne }), konu));
  assert.equal(ip("He looks up. The kite soars above the meadow. He smiles."), "He looks up. The kite soars above the meadow. The taut string runs from his hands up to the kite. He smiles.");
  assert.match(ip("He reaches out and hands the string to the little son. The kite climbs into the sky."), /The taut string runs from the little son's hands up to the kite\.$/);
  for (const t of ["The kite lies in the grass.", "The kite soars above, its string taut in his hands.", "The kite soars away, its snapped string trailing."]) assert.equal(ip(t), t);
  assert.equal(ip("The kite soars.", "Bir martı fırtınada uçar"), "The kite soars.");
  assert.equal(m(dururkenVerir(film("He runs from right to left toward the kite, handing the string to the little son. The wind blows. Three-quarter front tracking shot showing the whole face, eye-level."))), "He reaches out and hands the string to the little son, the two of them standing close together. The wind blows. Medium wide shot, eye-level, gentle push-in, both of them in the frame.");
  for (const t of ["He runs toward the kite, gripping the string.", "He reaches the entrance, handing the bundle to the nurse.", "He runs down the hill, giving everything he has."]) assert.equal(m(dururkenVerir(film(t))), t);
});

test("dikilen eşya dizin üstündedir; kendi giysisinden kesilen kumaşın yeri görünür, nakış iki yerde durmaz", () => {
  const nesne = { ad: "the kite", tarif: "a paper kite" }, diz = (t, n = nesne) => m(dizindekiIs(film(t, { nesne: n })));
  assert.equal(diz("He pulls a needle through the thick paper. The kite remains motionless on the ground."), "He pulls a needle through the thick paper. The kite lies across his knees.");
  assert.equal(diz("He runs to the hill. The kite remains motionless on the ground."), "He runs to the hill. The kite remains motionless on the ground.");
  assert.match(diz("He pulls a needle through the cloth. The tent lies flat on the ground.", { ad: "the tent" }), /on the ground/);
  const K = "Genç bir baba yırtılan uçurtmayı kendi gömleğinden kestiği kumaşla yamar", SADE = "A man in his late 20s, wearing a long-sleeved linen shirt, teal trousers";
  const kes = (konu = K, karakter = `${SADE}; the shirt features a single amber silk embroidery on the right cuff.`) => kendiKumasi(film(["He kneels, gripping the scissors. The scissors snip through the precious fabric, releasing a small scrap.", "He presses the amber silk patch over the rip."], { karakter, nesne }), konu);
  assert.equal(kes().karakter, `${SADE}.`);
  assert.equal(m(kes()), "He kneels, gripping the scissors. The right cuff of his shirt carries a single amber silk embroidery. The scissors snip through the right cuff of his own shirt, releasing a small scrap.");
  assert.doesNotMatch(m(kes(), 1), /cuff/);
  assert.match(m(kes(K, SADE)), /snip through the sleeve of his own shirt/);
  // Başka yerden kesilen kumaşta ve giysisi yazılmayan kahramanda hiçbir şey değişmez.
  for (const p of [kes("Terzi eski perdeden kestiği kumaşla uçurtmayı yamar"), kes(K, "A man in his late 20s, bare arms")]) assert.match(m(p), /snip through the precious fabric/);
  assert.ok(tersHediye("O nakışlı kumaş, aslında oğluna aldığı doğum günü hediyesiydi.", K));
  for (const [t, konu] of [["O gömlek, oğlunun ona aldığı ilk hediyeydi.", K], ["O kutu, oğluna aldığı doğum günü hediyesiydi.", "Baba karda kaybolan kutuyu arar"], ["Uçurtma, oğluna verdiği sözün hediyesiydi.", K]]) assert.ok(!tersHediye(t, konu), t);
});

test("kapatılan çatlakta canlı durmaz, suda yaşayan hayvan sızan sudan korunmaz (134. deneme)", () => {
  const K = "Kadın balıkçı eski kayığın çatlağına kalın ip sıkıştırıp suyu keser";
  for (const x of ["Aslında ip, kayığın dibinde can çekişen minik bir yengeç içindi", "O kalın ip, çatlakta mahsur kalan minik bir kedi içindi.", "Çatlağın içindeki yavru kuş güvenle kıpırdar."]) assert.equal(catlaktakiCanli(K, ["Aslında kayık torununundu", x]), x);
  for (const x of ["Aslında kayık, adadaki torununa ilaç götürecekti", "Kadın balıkçı torununa balık götürecekti.", "Balık ağını toplayan oğlu kıyıda onu bekliyordu.", "Kayık, kıyıda bekleyen yavru köpeği eve taşıyacaktı."]) assert.equal(catlaktakiCanli(K, [x]), "", x);
  assert.equal(catlaktakiCanli("Balıkçı çatlağa sıkışan yengeci kurtarmak için deliği kapatır", ["Yengeç için uğraşıyordu"]), "");
  assert.equal(catlaktakiCanli("Çocuk kıyıya vuran balığı denize taşır", ["Balık kurtuldu"]), "");
});

test("son sözde anılan yaşayan yakın hiçbir olayda görünmüyorsa kusurdur (138, 139. denemeler)", () => {
  const film = (olaylar, soz) => olaylar.map((olay, i) => ({ olay, seslendirme: i === olaylar.length - 1 ? soz : "Bir söz." })), K = "Genç kunduracı tabanı kopan çocuk ayakkabısını iri iğneyle diker";
  const OLAY = ["Kunduracı ayakkabının tabanını diker.", "Kunduracı ipliği dişiyle koparır.", "Kunduracı ayakkabıyı masaya bırakır."];
  assert.equal(gorunmeyenYakin(K, film(OLAY, "O ayakkabı bir yetimin tek dayanağıydı.")), "O ayakkabı bir yetimin tek dayanağıydı.");
  assert.equal(gorunmeyenYakin(K, film(OLAY, "O deri, torununun oyun evini koruyacaktı!")), "O deri, torununun oyun evini koruyacaktı!");
  // Görünen kişi, ölen ya da uzaktaki yakın, kahramanın kendisi ve kimseyi anmayan söz kusur değildir.
  for (const [o, s] of [[[...OLAY.slice(0, 2), "Yetim çocuk ayakkabıyı giyip kapıdan koşar."], "O ayakkabı yetimin ilk ayakkabısıydı."], [[...OLAY.slice(0, 2), "Küçük bir kız ayakkabıyı giyer."], "O ayakkabı bir yetimin tek dayanağıydı."], [OLAY, "O ayakkabı, yitirdiği oğlundan kalan tek eşyaydı."], [OLAY, "Kızıl ip, yıllarca kopmadan dayandı!"], [["Çocuk ipi çeker.", "Çocuk düğüm atar."], "Çocuk o düğümü denizcilerden öğrenmişti."]]) assert.equal(gorunmeyenYakin(K, film(o, s)), "", s);
});

test("suya inen kayık dünyada kumda ters yatmaz; ip tokmakla çakılır; deniz sahneden sahneye yer değiştirmez (134. deneme)", () => {
  const D = "A desolate sandy coastline under a pale grey sky. The ocean lies on the left, the overturned old wooden boat stands on the right. The sand is damp.";
  const uc = (a, b, c, dunya = D) => film([a, b, c], { dunya }), IT = "She pushes the boat into the gentle waves.", YUZ = "She leans in. The boat floats on the left, the ocean on the right.";
  const x = yerindenKalkan(uc("She hammers the rope into the crack of the overturned boat.", IT, YUZ));
  assert.equal(x.dunya, "A desolate sandy coastline under a pale grey sky. The ocean lies on the left. The sand is damp.");
  assert.deepEqual([0, 1, 2].map((i) => m(x, i)), ["She hammers the rope into the crack of the overturned old wooden boat.", "She pushes the old wooden boat into the gentle waves.", "She leans in. The old wooden boat floats on the left, the ocean on the right."]);
  assert.equal(m(yerindenKalkan(uc("She wipes her brow. Her hands shake.", IT, YUZ))), "She wipes her brow. The overturned old wooden boat stands on the right. Her hands shake.");
  // Suya hiç inmeyen, baştan yüzen ya da karaya çekilen kayıkta dünya kalır.
  for (const p of [uc("She hammers.", "She sits by the boat.", "She sleeps."), uc(IT, IT, YUZ), uc("She hammers.", "She hauls the boat onto the dry sand.", "She rests."), uc("She hammers.", IT, YUZ, "A quiet harbor. The stone pier stands on the right.")]) assert.equal(yerindenKalkan(p), p);
  const cak = (t) => m(tokmakla(film(t)));
  assert.equal(cak("She hammers the thick rope into the deep crack of the boat, shoulders tensing."), "She hammers the thick rope with a wooden mallet into the deep crack of the boat, shoulders tensing.");
  for (const t of ["She hammers the peg into the wall, the mallet heavy in her hand.", "He pounds the dough on the table.", "He pounds the dough into the wooden trough.", "He pounds the grain into the mortar.", "He pounds the stake into the soil with a stone.", "Her heart hammers in her chest."]) assert.equal(cak(t), t);
  assert.equal(cak("He hammers the long iron nail into the beam."), "He hammers the long iron nail with a hammer into the beam.");
  const ip = (ad, tarif) => ipKalinligi(film("a", { nesne: { ad, tarif } })).nesne.tarif;
  assert.equal(ip("the thick hemp rope", "a tan hemp rope, palm-sized thickness"), "a tan hemp rope, about as thick as a thumb");
  assert.equal(ip("the stone", "a stone, palm-sized thickness"), "a stone, palm-sized thickness");
  const yan = (t, ek = {}) => m(yanlariUyan(film(t, { dunya: D, ...ek })));
  assert.equal(yan(YUZ), "She leans in. The boat floats on the right, the ocean on the left.");
  for (const t of ["The boat floats on the right, the ocean on the left.", "The gulls stand on the left, the nets lie on the right.", "She runs from left to right, the ocean on the right."]) assert.equal(yan(t), t);
  assert.equal(m(yanlariUyan(film([{ prompt: YUZ, yer: "Inside the harbor" }], { dunya: D }))), YUZ);
  assert.equal(kokusuz(film("a", { nesne: { ad: "the rope", tarif: "a tan rope, smelling of salt and old wood" } })).nesne.tarif, "a tan rope");
});

test("baba kahramanın düğümü 'babadan kalan' diye anlatılmaz (135. deneme)", () => {
  const K = "Genç bir baba kopan salıncağı sağlam bir denizci düğümüyle dala bağlar";
  assert.ok(kendindenKalan("Bu sağlam düğüm, babadan kalan en değerli denizci mirasıdır.", K));
  for (const [s, k] of [["Bu düğümü kendi babasından öğrenmişti.", K], ["Bu halat, babasından kalan tek eşyaydı.", K], ["Bu çekiç babadan kalan tek mirastı.", "Köyün marangozu kapıyı onarır"], ["Düğüm, dededen kalan bir sırdı.", K]]) assert.ok(!kendindenKalan(s, k), s);
});

test("onarılıp oturulan salıncak dünyada kırık yatmaz, dala bağlanan halat bileğinde ikinci kez durmaz (135. deneme)", () => {
  const D = "A lush garden. The broken wooden swing seat lies on the grass to the left, the massive oak tree stands on the right. Calm air.";
  const uc = (son, dunya = D) => film(["He reaches out, extending the rope toward the oak branch.", "He tightens the knot around the bark.", son], { dunya });
  const x = yerindenKalkan(uc("He smiles, watching the little boy sit securely on the swing."));
  assert.equal(x.dunya, "A lush garden. The massive oak tree stands on the right. Calm air.");
  assert.match(m(x), /branch\. The broken wooden swing seat lies on the grass to the left\.$/);
  assert.doesNotMatch(m(x, 2), /broken/);
  for (const son of ["He sits beside the broken swing.", "The boy swings a stick.", "He sits on the bench near the swing."]) { const p = uc(son); assert.equal(yerindenKalkan(p), p, son); }
  assert.equal(ipKalinligi(film("a", { nesne: { ad: "the sailor's rope", tarif: "a thick hemp rope, coarse texture, arm-long segments" } })).nesne.tarif, "a thick hemp rope, coarse texture, several paces long");
});

test("adsız eşya ana eşyanın adıyla söylenir: \"the small object\", \"creating a small structure\" (25, 50 ve 137. denemeler)", () => {
  const SEPET = { ad: "the willow basket", tarif: "a hand-woven basket made of thin, flexible light-brown willow twigs" }, ad = (t, nesne = SEPET) => m(adsizEsya(film(t, { nesne })));
  assert.equal(ad("She lifts the willow basket. Her eyes stay on the small round object."), "She lifts the willow basket. Her eyes stay on the willow basket.");
  assert.equal(ad("He grips his old watch. The ticking object shakes.", { ad: "his old watch", tarif: "a brass watch" }), "He grips his old watch. His old watch shakes.");
  assert.equal(ad("She weaves the thin willow twigs together with steady hands. The twigs bend under her pressure, creating a small structure."), "She weaves the thin willow twigs together with steady hands. The twigs bend under her pressure, shaping the willow basket.");
  // Eşya sahnede yoksa başka bir şeydir; aynı cümlede adı geçiyorsa yanındaki ikinci eşyadır; yapı bina da olabilir.
  for (const t of ["He stares at the small object in the snow.", "She sets the basket beside the heavy object.", "She lifts the willow basket. The greenhouse structure looms behind her.", "She carves the soft stone, creating a small shape.", "She walks past the willow twigs, forming a small shape in the mud."]) assert.equal(ad(t), t);
  assert.equal(m(orulenDal(film("She weaves the willow twigs together. The twigs snap and bend under her pressure."))), "She weaves the willow twigs together. The twigs bend under her pressure.");
  assert.equal(m(orulenDal(film("He runs through the forest. The twigs snap and bend under his boots."))), "He runs through the forest. The twigs snap and bend under his boots.");
  // 141. deneme: ağı ören kadının gözü "büyüyen" boşluktaydı. Yarılan yerde büyüyen yarık kalır.
  assert.equal(m(kapananDelik(film("She weaves the shuttle through the loops, her eyes fixed on the widening gap."))), "She weaves the shuttle through the loops, her eyes fixed on the gap.");
  assert.equal(m(kapananDelik(film("He grips the ledge above the widening gap in the ice."))), "He grips the ledge above the widening gap in the ice.");
  const p = film("He stares at the small object.", { nesne: null });
  assert.equal(adsizEsya(p), p);
});

test("sahnedeki yan hayvan adıyla anılır: \"the trapped creature\" tilkidir; adı geçmeyen, iki hayvanlı ya da karşıdaki yaratık olabilecek söz kalır (73, 273. denemeler)", () => {
  assert.equal(adsizHayvan("He kneels beside the trapped animal. The fox struggles.", ["the fox"]), "He kneels beside the trapped fox. The fox struggles.");
  assert.equal(adsizHayvan("The dragon roars. She nears the creature.", ["the dragon"]), "The dragon roars. She nears the dragon.");
  for (const [t, adlar] of [["He nears the animal.", ["the fox"]], ["The dog barks. It growls at the creature.", ["the dog"]], ["He pulls the fox close, his arms around the shivering animal.", ["the fox"]], ["The fox and the lamb stare at the animal.", ["the fox", "the lamb"]], ["The dog sniffs the animal-skin rug.", ["the dog"]], ["The boy pets the animal.", ["the boy"]]]) assert.equal(adsizHayvan(t, adlar), t);
});

test("soyut hedefe bakılmaz: \"eyes fixed on the distant goal\" ileriye bakar, ok atanın hedefi kalır (3 ve 29. denemeler)", () => {
  const s = (t) => m(soyutHedef(film(t)));
  assert.equal(s("He climbs, eyes fixed on the distant goal."), "He climbs, eyes fixed straight ahead.");
  assert.equal(s("He runs, eyes locked firmly on the target ahead."), "He runs, eyes locked firmly straight ahead.");
  for (const t of ["He draws the bow, eyes locked on the target.", "He runs, eyes fixed on the distant gate.", "Her eyes stay on the goal keeper's gloves.", "He kicks the ball, eyes fixed on the goal."]) assert.equal(s(t), t);
});

test("benzetilen şey çizilmesin diye düşer: \"a mask of determination\", \"snapping like a whip\"; biçim anlatan benzetme kalır (3, 16 ve 44. denemeler)", () => {
  const s = (t) => m(benzetmesiz(film(t)));
  assert.equal(s("His face is a mask of pure determination, eyes wide."), "His face is tight with pure determination, eyes wide.");
  assert.equal(s("The silk ripples violently, snapping like a whip in the air."), "The silk ripples violently, snapping in the air.");
  assert.equal(s("The small teapot holds the lid over the snail like an umbrella."), "The small teapot holds the lid over the snail.");
  for (const t of ["She lifts a pendant shaped like a star.", "The cloud looks like a bird.", "He wears a mask of carved wood.", "She holds a lamp formed like a shell.", "The dogs like the blanket.", "It feels like the storm is near."]) assert.equal(s(t), t);
});

test("kalbe, ruha yüklenen soyut söz kusurdur; gerçek kalp sesi ve elle tutulan umut sözü geçer (108 ve 140. denemeler)", () => {
  const K = "Yorgun bir öğretmen delinen davula yeni deriyi iki eliyle gererek bağlar";
  for (const s of ["Bu ritim, sessiz kalan bir kalbin tek çaresiydi!", "Kızın tek dostu tehlikeye girince kalbinin sesi duyuluyor mu?", "Sandalın batması, hayallerinin de sulara gömülmesi demekti!", "Kayık kaybolmak üzereyken ışık bir umut oldu!"]) assert.ok(kalpSozu(s, K), s);
  for (const [s, k] of [["Kalbinin sesi stetoskopta kesilmişti.", "Genç doktor köyde ilk hastasına bakar"], ["Kalbi hızla çarpıyordu.", K], ["Bu davul, konuşamayan çocuğun sesini duyurmak içindi.", K], ["Umudunu yitirmedi, deriyi bir kez daha gerdi.", K]]) assert.ok(!kalpSozu(s, k), s);
});

test("davulun derisi insan derisi sanılmaz, yeni derisi gerilen davul dünyada ve tarifte yırtık kalmaz (140. deneme)", () => {
  const DAVUL = { ad: "the drum", tarif: "a large hand-crafted wooden drum, arm-long, with a torn and tattered skin surface." }, D = "Interior of a workshop; the broken drum lies on the wooden workbench; the workbench stands on the right";
  const uc = (...x) => davulDerisi(film(x, { dunya: D, nesne: DAVUL }));
  const x = uc("He pulls the new skin downward with both hands, visible skin pores on his face.", "He binds the edges of the skin with twine.", "He strikes the drum's skin with his palm.");
  assert.equal(x.dunya, D.replace("broken ", ""));
  assert.equal(x.nesne.tarif, "a large hand-crafted wooden drum, arm-long, topped with a pale leather drumhead");
  assert.deepEqual([0, 1, 2].map((i) => m(x, i)), ["He pulls the new leather drumhead downward with both hands, visible skin pores on his face.", "He binds the edges of the leather drumhead with twine.", "He strikes the drum's leather drumhead with his palm."]);
  // Yeni deri ikinci sahnede geliyorsa ilk sahnede davul hâlâ yırtıktır; deri hiç yenilenmiyorsa yırtık kalır.
  const y = uc("He leans over the drum.", "He pulls the fresh goat skin over the rim.", "He smiles.");
  assert.match(m(y), /over the drum\. The drum's old leather drumhead is torn open\./);
  assert.doesNotMatch(y.nesne.tarif, /torn|drumhead/);
  assert.equal(uc("He leans over the drum.", "He sighs.").nesne.tarif, DAVUL.tarif);
  const p = film("Rain hits the skin of the tent.");
  assert.equal(davulDerisi(p), p);
});

test("olduğu yerde deri geren kişi bir yana yürümez; köşede sahipsiz el, ortada ikinci tezgâh durmaz (34 ve 140. denemeler)", () => {
  const g = (t) => m(yerindeGeren(film(t)));
  assert.equal(g("He pulls the new leather drumhead downward with both hands, from left to right toward the workbench. He sweats."), "He pulls the new leather drumhead downward with both hands. He sweats.");
  for (const t of ["He pulls the cart from left to right toward the gate.", "She pulls the cloth from left to right toward the door."]) assert.equal(g(t), t);
  const el = (t) => m(asiliEl(film(t)));
  assert.equal(el("He binds the rope. The boy stands beside him. The little boy's small, trembling fingers are visible in the corner."), "He binds the rope. The boy stands beside him.");
  for (const t of ["He binds the rope. The girl's small hand is visible in the shadows.", "The boy smiles. The boy's hand is visible on the rope."]) assert.equal(el(t), t);
  const D = "A workshop. The workbench stands on the right, the oak door stands on the left.", orta = (t) => m(ikiYerde(film(t, { dunya: D })));
  assert.equal(orta("He binds the rope. The workbench is central, the boy is beside him."), "He binds the rope. The boy stands beside him.");
  assert.equal(orta("He leans in. The workbench sits in the foreground, he is in the center, and the dark wall is behind him."), "He leans in. He is in the center, and the dark wall is behind him.");
  for (const t of ["He leans in. The bridge edge sits in the foreground, he is in the center.", "He leans in. The workbench is in the center, the dark workshop behind him."]) assert.equal(orta(t), t);
});

test("finalin olayında el çırpan çocuk karede de el çırpar (140. deneme); tepki zaten yazılıysa ya da başkasınınsa sahne kalır", () => {
  const COCUK = { ad: "the little boy", tarif: "a 6-year-old child, messy brown hair" }, S = "He strikes the drum with his palm. The little boy stands beside him.";
  const t = (olay, prompt = S, ikinci = COCUK) => m(tepkiyiYaz(film([{ prompt, olay, yer: "" }], { ikinci })));
  assert.equal(t("Öğretmen davula vurur ve çocuk ilk kez neşeyle el çırpar."), "He strikes the drum with his palm. The little boy stands beside him, clapping his hands with joy.");
  assert.equal(t("Torunu ona el sallar.", "He starts the boat. The girl stands near the pier.", { ad: "the girl", tarif: "a 9-year-old girl" }), "He starts the boat. The girl stands near the pier, waving her hand.");
  for (const [o, x = S, y] of [["Çocuk davula bakar."], ["Öğretmen el çırpar, çocuk bakar."], ["Çocuk el çırpar.", `${S} The boy claps.`], ["Çocuk el çırpar.", "He strikes the drum. The little boy smiles."], ["Köpek zıplar.", "He runs. The dog stands beside him.", { ad: "the dog", tarif: "a brown dog" }]]) assert.equal(t(o, x, y), x);
});

test("denizde yaşayan hayvan dalgadan kurtarılıp karaya alınmaz (141. deneme); denize bırakılan, karada yaşayan ve konunun kendi hayvanı kalır", () => {
  const K = "Kadın balıkçı yırtılan balık ağını tahta mekikle düğüm düğüm örer", O = "Ağın düğümleri tamamlanınca, kadın ağın içindeki küçük deniz kaplumbağasını nazikçe tutarak dalgaların arasından güvenle kıyıya çeker.";
  assert.equal(sudanKurtarilan(K, [O]), O);
  for (const [k, x] of [["Balıkçı, deniz kaplumbağasını ağdan kurtarır", O], [K, "Kadın kaplumbağayı ağdan çözüp denize geri bırakır."], [K, "Kadın yavru köpeği dalgaların arasından kıyıya çeker."], [K, "Kadın balık ağını kıyıya çeker."], [K, "Kadın dalgaların arasından ağını kıyıya çeker."], [K, "Kaplumbağa ağır ağır kıyıya çıkar."], [K, undefined]]) assert.equal(sudanKurtarilan(k, [x]), "", x);
});

test("elle yazılan konular: gizli göz sahibini söylemez, kırılacak cam baştan kırık değildir, konunun varlığı görünür", () => {
  const film = (...x) => ({ dunya: "A dusty street. The broken window lies on the left, the old house stands on the right.", sahneler: x.map((prompt) => ({ prompt })) });
  // 82. deneme: son sahnede çıkan kedi ilk sahnede tarifiyle çiziliyordu.
  const goz = gizliGoz(film("He walks into the dark. A small pair of glowing amber cat eyes peeks from a corner.", "The cat drags the bowl, its glowing cat eyes on him."));
  assert.equal(goz.sahneler[0].prompt, "He walks into the dark. A small pair of glowing amber eyes peeks from a corner.");
  assert.match(goz.sahneler[1].prompt, /cat eyes/);
  assert.match(gizliGoz(film("The cat sits up. Its glowing cat eyes follow him.", "He runs.")).sahneler[0].prompt, /cat eyes/);
  assert.equal(gorusAcik(film("Thick smoke billows behind him, obscuring the view.")).sahneler[0].prompt, "Thick smoke billows behind him.");
  assert.equal(gorusAcik(film("The fog hides the bridge, blocking the road.")).sahneler[0].prompt, "The fog hides the bridge, blocking the road.");
  // 84. deneme: topun kıracağı cam dünyada zaten kırıktı.
  assert.match(kirilanDunya(film("The bat hits the ball. Shards of glass explode outward.", "He stares at the broken glass.")).dunya, /The window is on the left/);
  assert.match(kirilanDunya(film("The bat hits the ball. Shards of glass explode outward.", "He runs away.")).dunya, /The broken window lies/); // sonra söylenmiyorsa cam yeniden sağlam çizilirdi
  assert.match(kirilanDunya(film("He sweeps the floor.", "He picks up a shard.")).dunya, /The broken window lies/);
  // 91. deneme: Poseidon üç olayda da görünmedi, yalnız dalgaları vardı.
  const o = (...x) => x.map((olay) => ({ olay }));
  assert.equal(gorunmeyenVarlik("Deniz tanrısı Poseidon denizcilere kızıyor", o("Denizci vazoyu kucaklar.", "Poseidon'un dev dalgaları vazonun etrafında sakinleşir.")), "poseidon");
  for (const olay of ["Poseidon sudan yükselir, asasını kaldırır.", "Sakallı tanrı denizden çıkar, denizci çığlık atar.", "Poseidon'un eli gemiyi tutar, denizci bakakalır."]) assert.equal(gorunmeyenVarlik("Deniz tanrısı Poseidon denizcilere kızıyor", o(olay)), "", olay);
  for (const konu of ["Arkeolog dinozor kemiği buluyor", "Peri bacalarının üstünde balon uçuyor", "Çocuk robotun parçasını buluyor", "Polis perişan hâlde koşuyor", "Hastanede hayalet dolaşıyor"]) assert.equal(gorunmeyenVarlik(konu, o("Kadın kapıyı açar, ışığa bakar.")), "", konu);
});

test("açılan kapı ile kentin girişi iki ayrı kapı çizilmez", () => {
  // 114. deneme: kapı solda, "arched stone entrance" sağda yazılmıştı; kapıyı iten adamın yönü de öteki yana dönüyordu.
  const d = (dunya) => tekKapi({ dunya }).dunya;
  assert.equal(d("A street. The heavy stone gate stands on the left, the massive arched stone entrance is on the right. The sky is pale."), "A street. The heavy stone gate stands on the left. The sky is pale.");
  assert.equal(d("A yard. The arched doorway stands on the right, the wooden door lies on the left; warm light."), "A yard. The wooden door lies on the left; warm light.");
  for (const x of ["A hill. The iron gate stands on the left, the cave entrance is on the right.", "A city. The gate stands on the left, the doorway is on the left.", "A city. The arched entrance is on the right, the fountain stands on the left."]) assert.equal(d(x), x);
});

test("konudaki insan robot ya da heykel çıkmaz, sözde kişi numarayla anılmaz", () => {
  assert.equal(esyaCikanKisi("İki adam dövüşüyor", ["Çünkü ikinci adam aslında bir eğitim robotuydu"]), "Çünkü ikinci adam aslında bir eğitim robotuydu");
  for (const x of ["Karşısındaki adam aslında sadece bir eğitim robotuydu.", "Meğer kapıdaki kadın eski bir heykelmiş!", "Aslında çocuk bir korkuluktu", "O asker meğer tahta bir kuklaymış."]) assert.equal(esyaCikanKisi("Genç adam sokakta bir askerle karşılaşır", [x]), x, x);
  for (const [konu, x] of [
    ["Kukla ustası adam son oyununu oynatır", "Çocuk aslında bir kuklaydı."], ["Kız robota çiçek verir", "Karşısındaki kız değil bir robottu."], ["Adam çırağını arar", "Adam yıllardır o robotu onarıyordu."], ["Adam müzede çalışır", "Adamın sakladığı şey küçük bir heykeldi."],
    ["Kadın kapıyı açar", "Kadın kapının ardında bir heykel gördü."], ["Usta atölyede çalışır", "Usta, oğluna tahta bir kukla yapmıştı."], ["Dalgıç batığa iner", "O gölge bir heykeldi."],
  ]) assert.equal(esyaCikanKisi(konu, [x]), "", x);
  for (const x of ["Birinci adam sanki karşısındaki canlı değilmiş gibi dövüşüyordu!", "İkinci dövüşçü yere bakıyordu."]) assert.ok(numaraliKisi(x), x);
  for (const x of ["Kadın ikinci çocuğunu bekliyordu.", "Yaşlı adam yarışta birinci oldu.", "İkinci kapıyı açan adam dondu."]) assert.ok(!numaraliKisi(x), x);
  esyaCikanKisi("adam ".repeat(3000), ["adam ".repeat(3000), "adam aslında ".repeat(200) + "robot"]);
});

test("on sekizinci paket: denetimin ters örnekleri eski kuralları yanlış yerde çalıştırmaz", () => {
  const f = (prompt, ek = {}) => ({ karakter: "A man in his 40s", dunya: "A meadow. The boat lies on the right.", sahneler: [prompt].flat().map((x) => ({ prompt: x })), ...ek }), ilk = (p) => p.sahneler[0].prompt;
  // Kopan, elden kaçan uçurtmanın ipi gergin değildir.
  for (const x of ["He runs. The kite flies away over the trees.", "She opens her hand. The kite slips free and rises."]) assert.equal(ilk(ucurtmaIpi(f(x), "Çocuk uçurtma uçurur")), x);
  assert.match(ilk(ucurtmaIpi(f("She lifts her arm. The red kite soars above the field."), "Çocuk uçurtma uçurur")), /taut string runs from her hands/);
  // Dalgada yükselen tekne uçmaz, dünyada kalır.
  const tekne = f(["He grips the oar.", "The boat rises on the wave."], { nesne: { ad: "wooden boat", tarif: "a small boat" } });
  assert.equal(havalanan(tekne).dunya, tekne.dunya);
  // Çamurdan çekilen koyun sürülmez; göl evine çekilen kayık "dry ground house" olmaz.
  for (const x of ["She pulls the sheep out of the mud.", "He pulls the lost sheep free from the thorns."]) assert.equal(ilk(suruSuren(f(x))), x);
  assert.match(ilk(suruSuren(f("She pushes the sheep from right to left."))), /She herds the sheep/);
  const K = "Yaşlı adam kayığı karaya çeker";
  assert.equal(ilk(karayaCeken(f("He pulls the boat toward the lake house."), K)), "He pulls the boat toward the lake house.");
  assert.match(ilk(karayaCeken(f("He drags the boat toward the water's edge with both hands."), K)), /up toward the dry ground with both hands\./);
  // Balığı kıyıya çeken balıkçı işini yapar; benzetilen melek filmde aranmaz, köye inen melek aranır.
  assert.equal(sudanKurtarilan("Balıkçı fırtınada denize açılır", ["Balıkçı büyük balığı dalgaların arasından kıyıya çeker."]), "");
  assert.equal(gorunmeyenVarlik("Melek gibi bir hemşire yaşlı adama bakıyor", [{ olay: "Hemşire yaşlı adamın elini tutar, gülümser." }]), "");
  assert.equal(gorunmeyenVarlik("Melek köye iniyor", [{ olay: "Köylüler göğe bakar, ışığı görür." }]), "melek");
});

test("dövüşte vuran da kaçan da görünür, yön bir kez yazılır, renkli eşya ölçü sözüyle düşmez", () => {
  const f = (sahneler, ek = {}) => ({ karakter: "A man in his late 50s, wearing a grey linen shirt", ikinci: { ad: "the young boxer", tarif: "a man in his 20s" }, dunya: "A gym.", sahneler, ...ek }), K = "iki adam dövüşüyor";
  const X = "The trainer ducks sharply to the left. His eyes stay on the young boxer. Medium wide shot, eye-level, gentle push-in.", O = "Genç boksör sert bir yumruk savururken antrenör yana kaçar.";
  const ilk = (p) => p.sahneler[0].prompt;
  assert.equal(ilk(dovusKaresi(f([{ olay: O, prompt: X }]), K)), "The trainer ducks sharply to the left. The young boxer throws one straight punch that passes an arm's length wide and hits only air. His eyes stay on the young boxer. Medium wide shot from the side, eye-level, both of them whole in the frame, facing each other.");
  assert.match(ilk(dovusKaresi(f([{ olay: "Antrenör yumruk savurur, genç boksör eğilir.", prompt: "The young boxer ducks under it. The trainer's eyes are fierce." }]), K)), /under it\. He throws one straight punch/);
  // Duran yumruk, ikinci kişisi görünmeyen sahne, dövüş olmayan konu olduğu gibi kalır.
  for (const [olay, x, konu] of [["Genç boksör yumruğunu havada durdurur.", X, K], [O, "The trainer ducks. Medium wide shot, eye-level.", K], [O, X, "Antrenör eski kemeri onarır"], ["Antrenör kemere bakar.", X, K]]) assert.equal(ilk(dovusKaresi(f([{ olay, prompt: x }]), konu)), x);
  assert.equal(ilk(dovusKaresi(f([{ olay: O, prompt: X }], { ikinci: null }), K)), X);
  assert.equal(ilk(tekYon(f([{ prompt: "He ducks to the left from right to left toward the ring." }]))), "He ducks to the left toward the ring.");
  assert.equal(ilk(tekYon(f([{ prompt: "He runs from right to left toward the ring." }]))), "He runs from right to left toward the ring.");
  const k = (karakter) => ANLASILIR.reduce((p, kural) => kural(p), f([{ prompt: "He waits." }], { karakter })).karakter;
  const G = "A man in his late 50s, wearing a grey linen shirt and brown boots";
  assert.equal(k(`${G}; his single distinctive color is a deep ochre scarf wrapped loosely around his neck.`).replace(/\.$/, ""), `${G}, a deep ochre scarf wrapped loosely around his neck`);
  assert.equal(k(`${G}, a green strap on his wrist; his only distinct hue is the green strap.`).replace(/\.$/, ""), `${G}, a green strap on his wrist`);
  assert.equal(k(`${G}; his only accent color is a deep ochre.`).replace(/\.$/, ""), G);
});

test("renkli denen eşya tek renktir, yavru köpek avuç kadar kutudan çıkmaz, ipucu olan tasma tektir", () => {
  const f = (prompt, nesne, ek = {}) => ({ karakter: "A woman in her 30s, wearing a teal silk blouse; an amber scarf around her neck", dunya: "A living room; the dog collar lies on the coffee table.", nesne, sahneler: [{ prompt }], ...ek });
  const kutu = { ad: "the colorful box", tarif: "a palm-sized rectangular wooden box with a brass latch." };
  const r = renkliEsya(f("She lifts the colorful box from the floor. A colorful bird watches.", kutu));
  assert.deepEqual([r.nesne.ad, r.nesne.tarif, r.sahneler[0].prompt], ["the red box", "a palm-sized rectangular wooden box with a brass latch, solid red all over", "She lifts the red box from the floor. A colorful bird watches."]);
  assert.equal(renkliEsya(f("He runs.", { ad: "the colorful kite", tarif: "a large silk kite with vibrant patterns" }, { karakter: "A boy in a red coat" })).nesne.tarif, "a large silk kite, solid green all over");
  // Rengi yazılı olan, desenli olan ve "renkli" denmeyen eşya olduğu gibi kalır.
  for (const n of [{ ad: "the colorful rug", tarif: "a wool rug with red and gold patterns" }, { ad: "the colorful cloth", tarif: "a patchwork blanket" }, { ad: "the wooden box", tarif: "a small box" }, null]) assert.deepEqual(renkliEsya(f("She waits.", n)).nesne, n);
  const boy = (prompt, nesne = kutu) => icineSigan(f(prompt, nesne)).nesne.tarif;
  assert.match(boy("The little dog pokes its head out from under the wooden lid."), /^a knee-high rectangular/);
  assert.match(boy("She crouches, both arms wrapped tightly around the red box."), /^a knee-high/);
  for (const x of ["She holds the box in one hand.", "A butterfly climbs out of the box.", "The dog sits beside the box."]) assert.match(boy(x), /^a palm-sized/, x);
  assert.match(boy("Both arms wrapped around the locket.", { ad: "the silver locket", tarif: "a palm-sized silver locket" }), /^a palm-sized/);
  const kopek = { ad: "the little dog", tarif: "a small golden retriever puppy, soft cream fur, dark wet nose, wearing a tiny blue collar" };
  assert.equal(tekTasma(f("She waits.", null, { ikinci: kopek })).ikinci.tarif, "a small golden retriever puppy, soft cream fur, dark wet nose");
  assert.equal(tekTasma(f("She waits.", null, { ikinci: kopek, dunya: "A living room." })).ikinci.tarif, kopek.tarif);
});

test("kovalanan da kovalayan da karededir: aslan boş ovada tek başına koşmaz (162. deneme)", () => {
  const ASLAN = "A large adult male lion with a thick, muscular build", KAMERA = " Three-quarter front tracking shot showing the whole head, moving back in front of him at running speed, eye-level.";
  const f = (sahneler, ek = {}) => ({ karakter: ASLAN, dunya: "The savanna", ikinci: null, nesne: null, sahneler, ...ek });
  const q = kovalananKarede(f([
    { olay: "Aslan otların arasında ceylana doğru ilerler.", prompt: `The lion crawls forward from right to left through the tall grass. His eyes are fixed on the distant movement.${KAMERA}` },
    { olay: "Ceylan hızla koşmaya başlar.", prompt: `The lion charges from right to left. His eyes are focused on the fleeing prey.${KAMERA}` },
    { olay: "Aslan sürünün içine dalar.", prompt: `The lion bursts from right to left into the herd. Dozens of gazelles dash past him.${KAMERA}` },
  ]), "aslan ceylanı kovalıyor");
  assert.equal(q.ikinci.ad, "the gazelle");
  assert.match(q.ikinci.tarif, /^a slender tan gazelle/);
  assert.match(m(q, 0), /tall grass\. The gazelle stands grazing a short distance ahead of him, its whole body in the frame\. His eyes are fixed on the gazelle\. Medium wide tracking shot from the side, moving beside him at crawling speed, eye-level, both of them whole in the frame\.$/);
  assert.match(m(q, 1), /The gazelle sprints a few steps ahead of him in the same direction, its whole body in the frame\. His eyes are focused on the fleeing gazelle\. Medium wide tracking shot from the side, moving beside them at running speed/);
  assert.match(m(q, 2), /Dozens of gazelles dash past him\. Three-quarter front/);
  // Kovalayan arkadadır; hangisi kahramansa öteki yazılır.
  const cocuk = (konu, ek) => m(kovalananKarede({ ...film({ olay: "Çocuk dinozordan kaçar.", prompt: "The boy runs from left to right through the ferns. The beast roars." }, ek), karakter: "A 10-year-old boy, lean build" }, konu));
  for (const konu of ["dinozor çocuğu kovalıyor", "çocuk dinozordan kaçıyor", "çocuğu kovalayan dinozor"]) assert.match(cocuk(konu), /ferns\. The dinosaur charges a few steps behind him in the same direction, its whole body in the frame\. The dinosaur roars\./, konu);
  assert.equal(kovalananKarede({ ...film("The cat runs across the yard."), karakter: "A slim cat" }, "kedi köpekten kaçıyor").ikinci.ad, "the dog");
  assert.equal(kovalananKarede({ ...film("The cat runs across the yard."), karakter: "A slim cat" }, "kedi fare kovalıyor").ikinci.ad, "the mouse");
  // Yazar öteki hayvanı zaten işiyle yazdıysa, konuda kovalamaca yoksa ya da ikinci başka biriyse dokunulmaz.
  const yazili = f([{ olay: "Ceylan kaçar.", prompt: `The lion charges from right to left. The gazelle leaps ahead of him.${KAMERA}` }], { ikinci: { ad: "the gazelle", tarif: "a small gazelle" } });
  assert.deepEqual(kovalananKarede(yazili, "aslan ceylanı kovalıyor"), yazili);
  for (const konu of ["aslan yavrusunu kovalayan sırtlanlar", "aslan yaprağı kovalıyor", "polis hırsızı kovalıyor", "aslan uyuyor", "oyuncak dinozor çocuğu kovalıyor", "kapıdan kaçan kedi"]) {
    const p = f([{ olay: "", prompt: `The lion charges.${KAMERA}` }]);
    assert.equal(kovalananKarede(p, konu), p, konu);
  }
  const ucuncu = f([{ olay: "", prompt: "The lion charges." }], { ikinci: { ad: "the hunter", tarif: "a man in a green coat" } });
  assert.equal(kovalananKarede(ucuncu, "aslan ceylanı kovalıyor"), ucuncu);
  // Hayvanın gittiği son sahnede kahraman yalnızdır.
  assert.equal(m(kovalananKarede(f([{ olay: "Aslan yorulup gölgeye uzanır.", prompt: "The lion lies down in the shade." }]), "aslan ceylanı kovalıyor")), "The lion lies down in the shade.");
});

test("takip edilen öndedir; hızla kaçan arabada korunan bebek olmaz (163. deneme)", () => {
  assert.equal(ondekiTakip("Polis arabaları birkaç boy arkadaki kırmızı arabayı takip ederken sürücü direksiyonu tutar."), "Polis arabaları birkaç boy öndeki kırmızı arabayı takip ederken sürücü direksiyonu tutar.");
  for (const x of ["Çocuk arkadaki kapıyı iter.", "Arkadaki polis kırmızı arabayı takip eder.", "Adam arkadaki köpeğe bakar."]) assert.equal(ondekiTakip(x), x);
  const K = "kırmızı araba yağmurda kayıyor, polis kovalıyor";
  assert.match(tehlikeyeAtan(K, ["Çünkü arka koltukta uyuyan bebeği korumaya çalışıyordu"]), /bebeği/);
  assert.equal(tehlikeyeAtan(K, ["Çünkü bebeği hastaneye yetiştiriyordu"]), "");
  assert.equal(tehlikeyeAtan(K, ["Sürücü köprü kapanmadan karşıya geçti"]), "");
  assert.equal(tehlikeyeAtan("Baba arabada bebeğini uyutuyor", ["Bebek uyudu"]), "");
  assert.equal(tehlikeyeAtan("Çocuklar sokakta araba yarışı yapıyor", ["Çocuk kazandı"]), "");
});

test("dışarıdan görülen araba bütün çekilir, sürücü camın ardındadır; polisin kovaladığı arabanın arkasında polis arabası vardır (163. deneme)", () => {
  const K = "kırmızı araba yağmurda kayıyor, polis kovalıyor", YUZ = " Three-quarter front medium shot, eye-level, the whole face and both hands in the frame.";
  const araba = `The red car slides sideways across the wet asphalt from right to left. White water sprays from the tires. The driver's face is tight with focus. Visible pores are on his forehead.${YUZ}`;
  const film = (prompt, ek = {}) => ({ karakter: "A man in his late 30s, short dark hair", sahneler: [{ olay: "", prompt }], ...ek }), m = (p) => p.sahneler[0].prompt;
  assert.equal(m(tasitKadraji(film(araba))), "The red car slides sideways across the wet asphalt from right to left, its driver seated inside behind the windshield. White water sprays from the tires. Medium wide tracking shot from the side, moving beside it at the same speed, eye-level, the whole red car in the frame.");
  assert.match(m(tasitKadraji(film(araba.replace(/red car/gi, "three-wheeled car")))), /its driver sitting upright on the open seat\./, "1888 arabasının ön camı yoktur");
  // Sahnede kişi de iş yapıyorsa, kadraj yüzü istemiyorsa ya da taşıt duruyorsa dokunulmaz.
  for (const x of [`The red car slides across the asphalt. He jumps away from it.${YUZ}`, "The red car slides across the asphalt. Wide shot, eye-level.", `The red car stands still on the wet road.${YUZ}`, `He steers the red car.${YUZ}`, `The boy turns the car key.${YUZ}`]) assert.equal(m(tasitKadraji(film(x))), x, x);
  const kov = m(kovalayanAraba(tasitKadraji(film(araba)), K));
  assert.match(kov, /behind the windshield\. A white and blue police car with flashing red and blue roof lights follows several car lengths behind it in the same direction, in full view\./);
  assert.match(kov, /both cars whole in the frame\.$/);
  const ic = "He grips the steering wheel with both hands. The police sirens flash blue and red through the rain. He breathes heavily.";
  assert.equal(m(kovalayanAraba(film(ic), K)), "He grips the steering wheel with both hands. A police car with flashing red and blue roof lights is visible through the rear window behind him. He breathes heavily.");
  // Polis arabası zaten yazılıysa, polis kahramansa, arabada kovalamaca yoksa ya da oyuncaksa dokunulmaz.
  for (const [x, konu, ek] of [
    ["The red car speeds away. A police car follows it.", K], ["The red car speeds away.", "kırmızı araba yağmurda kayıyor"], ["The red car speeds away.", "polis hırsızı kovalıyor"], ["The red car speeds away.", "çocuk oyuncak polis arabasını kovalıyor"],
    ["The red car speeds away.", K, { karakter: "A police officer in a navy uniform" }], ["The red car stands still on the road.", K], ["The boy runs across the street.", K], ["The red car speeds away.", "hırsız polis arabasını kaçırıyor"],
  ]) assert.equal(m(kovalayanAraba(film(x, ek), konu)), x, `${konu}: ${x}`);
});

test("konunun yarısı olan robot, ejderha, uzaylı tarifsiz kalmaz, yalnız parmağıyla değil bütün bedeniyle görünür (87 ve 164. denemeler)", () => {
  const K = " Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame.", YAN = " Medium wide shot from the side, eye-level, gentle push-in, both of them whole in the frame.";
  const film = (olay, prompt, ek = {}) => ({ karakter: "A 10-year-old girl, slim build", ikinci: null, sahneler: [{ olay, prompt: prompt + K }], ...ek }), m = (p) => p.sahneler[0].prompt;
  const r = varlikKarede(film("Kız robotun paslı eline dokunur.", "She reaches out. Black oil drips from the robot's eyes. Rust flakes cling to its fingers."), "kız çocuğu ağlayan robota çiçek veriyor");
  assert.deepEqual(r.ikinci, { ad: "the robot", tarif: "a human-sized rusty grey steel robot with a rounded body, a round head, two glowing amber eyes and jointed metal limbs" });
  assert.equal(m(r), `She reaches out. The robot sits on the ground in front of her, its whole body in the frame. Black oil drips from the robot's eyes. Rust flakes cling to its fingers.${YAN}`);
  // Kendi işiyle yazılan varlığa cümle eklenmez; rengi filmin kendi sözünden gelir; arkasındaysa arkasında yazılır.
  const e = varlikKarede(film("Ejderha kızın elindeki kristale eğilir.", "She holds up the crystal. The dragon bows its head. Its obsidian-colored scales shine."), "Küçük kız ile ejderha arkadaş oluyor");
  assert.match(e.ikinci.tarif, /^a bus-sized dragon with obsidian black scales/);
  assert.equal(m(e), `She holds up the crystal. The dragon bows its head. Its obsidian-colored scales shine.${YAN}`);
  assert.match(m(varlikKarede(film("Kız köylülerin önünde ejderhayı korur.", "She spreads her arms wide. The dragon's large head rests behind her."), "kız yaralı ejderhayı koruyor")), /The dragon lies on the ground behind her,/);
  assert.match(varlikKarede(film("Dev robot köprüyü tutar.", "The girl watches. The robot holds the bridge."), "dev robot şehri koruyor").ikinci.tarif, /^a building-sized dented/);
  assert.match(varlikKarede(film("Dede robotu kurar.", "He tightens the bolt. The small robot blinks."), "dede torununa robot yapıyor").ikinci.tarif, /^a knee-high dented/);
  assert.match(varlikKarede(film("Yavru ejderha elini koklar.", "She holds out her hand. The dragon sniffs it."), "yavru ejderha kızla oynuyor").ikinci.tarif, /^a dog-sized young dragon/);
  // Kahramanın kendisi, süpürge, heykel, benzetme; gökte uçan, gölgesi görünen varlık ve üçüncü bir canlı girmez.
  for (const [konu, olay, x, ek] of [
    ["robot süpürge evi temizliyor", "Robot süpürge kapıya çarpar.", "She steps aside. The robot vacuum bumps the door."], ["robot köpek sahibini bekliyor", "Robot köpek bekler.", "She kneels. The robot dog sits by the door."], ["mutfak robotu bozulan kadın", "Kadın robotu tamir eder.", "She opens the robot's lid."],
    ["ejderha gibi güçlü kız", "Kız kütüğü kaldırır.", "She lifts the log like a dragon."], ["kız ejderha heykeli yapıyor", "Kız ejderhanın kuyruğunu oyar.", "She carves the dragon's tail."], ["çocuk oyuncak robotunu arıyor", "Çocuk robotu bulur.", "He lifts the robot."],
    ["küçük robot kızı kurtarıyor", "Küçük robot kızı iter.", "It pushes the girl. The robot's arm bends.", { karakter: "A small robot with a round body" }], ["robot kızla dost oluyor", "Dede kapıyı açar.", "She waves at the robot.", { ikinci: { ad: "the old man", tarif: "a thin man in a brown coat" } }],
  ]) { const p = film(olay, x, ek); assert.equal(varlikKarede(p, konu), p, konu); }
  for (const olay of ["Ejderha gökyüzünde uçarak kızı arar.", "Kız ejderhanın gölgesini görür."]) assert.equal(m(varlikKarede(film(olay, "She looks up. The dragon's wings beat above her."), "ejderha kızı arıyor")), `She looks up. The dragon's wings beat above her.${K}`, olay);
});

test("solmuş çiçek ile taze çiçek tek eşya sayılmaz: solmuş tarif taze çiçekli sahneye eklenmez (164. deneme)", () => {
  const p = { dunya: "A derelict hangar, rusted beams, the dried flower lies on the floor near a scrap pile. The door stands on the right.", nesne: { ad: "the flower", tarif: "a small withered brown flower, palm-sized" }, sahneler: [{ prompt: "The withered brown flower lies inside the metal fingers." }, { prompt: "A fresh, glowing red flower touches the rusted hand." }] };
  const q = solanIleTaze(p);
  assert.equal(q.nesne, null);
  assert.equal(q.dunya, "A derelict hangar, rusted beams. The door stands on the right.");
  assert.deepEqual(q.sahneler, p.sahneler);
  for (const x of [{ ...p, sahneler: [{ prompt: "The withered flower lies in her palm." }] }, { ...p, nesne: { ad: "the red flower", tarif: "a fresh red flower" } }, { ...p, nesne: { ad: "the letter", tarif: "a dried, yellowed letter" } }, { ...p, nesne: null }]) assert.equal(solanIleTaze(x), x);
});

test("gemi yuvarlanmaz, kızağın üstünde kayar (165. deneme)", () => {
  const p = { ipucu: "Tepeden aşağı yuvarlanan ağır ahşap gemi gövdeleri", acilis: ["Denizden geçemeyen gemiler tepelerin üzerinden yuvarlanıyor!"], ilk_yorum: "O dev gemilerin tepeden aşağı yuvarlanırken çıkardığı sesi duydunuz mu?", sahneler: [{ olay: "Gemiler yuvarlanır." }] };
  assert.deepEqual(kayanGemi(p), { ipucu: "Tepeden aşağı kayan ağır ahşap gemi gövdeleri", acilis: ["Denizden geçemeyen gemiler tepelerin üzerinden kayıyor!"], ilk_yorum: "O dev gemilerin tepeden aşağı kayarken çıkardığı sesi duydunuz mu?", sahneler: [{ olay: "Gemiler kayar." }] });
  for (const olay of ["Tepeden yuvarlanan kaya köyü ezecekti.", "Yuvarlanan fıçılar gemiye çarpar.", "Gemiden fıçılar yuvarlanır.", "Sandalyeden yuvarlanan çocuk güldü.", "Geminin güvertesinde top yuvarlanır."]) { const x = { sahneler: [{ olay }] }; assert.equal(kayanGemi(x), x, olay); }
  assert.equal(kayanGemi(null), null);
});

test("ikinci kişisi hayvan olan filmde hayvanın tarifi hazır gelir, boyu ve rengi filmin kendi sözündendir (46, 66, 94, 137. denemeler)", () => {
  const film = (olaylar, promptlar, ek = {}) => ({ karakter: "A man in his late 60s, grey beard", ikinci: null, sahneler: olaylar.map((olay, i) => ({ olay, prompt: promptlar[i] })), ...ek });
  const tarif = (konu, olaylar, promptlar, ek) => hayvaniTarifle(film(olaylar, promptlar, ek), konu).ikinci;
  assert.deepEqual(tarif("Balıkçı yaralı martıyı kurtarıyor", ["Balıkçı martıyı sarar.", "Martı uçar."], ["He wraps the net around the injured bird.", "He watches the bird soar upward."]), { ad: "the bird", tarif: "a full-grown gull with white feathers, pale grey wings with black tips and a yellow beak" });
  assert.deepEqual(tarif("Köylü dev yılanın pullarını aralar", ["Köylü yılana eğilir.", "Yılan gevşer."], ["He leans over the scales of the snake.", "The snake loosens its coils."]).tarif, "a huge snake with olive green scales, darker bands along its back and a flat head");
  assert.equal(tarif("adam buzdaki köpeğe ulaşır", ["Köpek titrer.", "Adam köpeği çeker."], ["He crawls toward the dog.", "He hauls the small dog. The dog's thick white fur brushes his jacket."]).tarif, "a small white dog with floppy ears");
  assert.match(tarif("Kız atıyla yarışa girer", ["Kız atına biner.", "At engeli atlar."], ["She climbs onto the horse.", "The horse leaps, its glossy black coat shining."], { karakter: "A girl in her teens" }).tarif, /^a strong horse with a black coat/);
  // Kahraman hayvansa, sürüyse, oyuncaksa, ikinci kişi varsa, hayvan tek sahnede geçiyorsa ya da kendi tarifi cümledeyse dokunulmaz.
  for (const [konu, o, x, ek] of [
    ["köpek eve dönüyor", ["Köpek koşar.", "Köpek bekler."], ["The dog runs.", "The dog waits."], { karakter: "A brown dog with floppy ears" }], ["çoban koyunları güdüyor", ["Koyunlar yürür.", "Koyunlar durur."], ["The flock follows the sheep.", "The sheep stops."], {}],
    ["robot köpek sahibini bekliyor", ["Köpek bekler.", "Köpek koşar."], ["The robot dog waits.", "The dog runs."], {}], ["çocuk oyuncak atını arıyor", ["Çocuk arar.", "Çocuk bulur."], ["He lifts the horse.", "He hugs the horse."], {}], ["adam atına biner", ["At durur.", "Adam iner."], ["The horse stops.", "He steps down."], {}],
    ["kız köpeğini arıyor", ["Köpek havlar.", "Köpek koşar."], ["The dog, a scruffy terrier with wet brown fur, barks.", "The dog runs."], {}], ["adam köpeğini arıyor", ["Köpek havlar.", "Köpek koşar."], ["The dog barks.", "The dog runs."], { ikinci: { ad: "the boy", tarif: "a boy" } }],
  ]) { const p = film(o, x, ek); assert.equal(hayvaniTarifle(p, konu), p, konu); }
});

test("kalabalığın işini kahraman tek başına yapmaz; gemi karada kütük üstünde kayar, suda belirivermez (165. deneme)", () => {
  const f = (olay, prompt, nesne = { ad: "the heavy wooden ship hulls", tarif: "massive dark oak structures" }, karakter = "A man in a crimson wool kaftan") => ({ karakter, nesne, sahneler: [{ olay, prompt }] }), m = (p) => p.sahneler[0].prompt;
  assert.equal(
    m(kalabalikYapar(f("Askerler, ağır gemileri yağlı kızaklar üzerinde tepeden aşağıya iter.", "He heaves against the weight, shoulders tensing. The heavy wooden ship hulls slide down the hill. His shoulders shake. Medium wide shot, eye-level, the whole face and both hands in the frame."))),
    "Dozens of soldiers, dressed for the same era as him, push the heavy wooden ship hulls together, leaning in with straining shoulders. He stands beside them, one arm stretched out, pointing the way. The heavy wooden ship hulls slide down the hill. Medium wide shot, eye-level, gentle push-in, him and the soldiers whole in the frame.",
  );
  assert.match(m(kalabalikYapar(f("Yüzlerce köylü taşı yukarı çeker.", "She pulls the stone up the slope.", null, "A woman in her 40s"))), /^Dozens of villagers, dressed for the same era as her, haul the stone together, leaning back on thick ropes\. She works in the front row among them\./);
  for (const [olay, x] of [["Askerler gemiyi iter.", "He pushes the ship with the soldiers."], ["Asker gemiyi iter.", "He pushes the ship hulls."], ["Padişah askerlerle birlikte gemiyi iter.", "He pushes the ship hulls."], ["Köylüler korkuyla bakar.", "He pushes the ship hulls."], ["Askerler kapıyı iter.", "He walks past the ship hulls."]]) assert.equal(m(kalabalikYapar(f(olay, x))), x, olay);
  assert.equal(m(kayanTekne(f("", "The heavy wooden ship hulls roll down the steep hill, crushing dry grass."))), "The heavy wooden ship hulls slide on greased wooden logs down the steep hill, crushing dry grass.");
  assert.equal(m(kayanTekne(f("", "The ship rolls over the logs down the slope."))), "The ship slides over the logs down the slope.");
  assert.equal(m(kayanTekne(f("", "The ship hulls now appear suddenly in the calm waters behind him."))), "The ship hulls float in the calm waters behind him.");
  for (const x of ["The boat rolls on the waves.", "The barrel rolls down the hill.", "The ship appears on the horizon."]) assert.equal(m(kayanTekne(f("", x))), x, x);
  assert.equal(duranEsya(f("", "x", { ad: "the boat", tarif: "a large wooden boat, sliding over oily logs, dark oak" })).nesne.tarif, "a large wooden boat, dark oak");
  for (const tarif of ["a small kite, red paper", "a sliding wooden door, dark oak"]) { const p = f("", "x", { ad: "x", tarif }); assert.equal(duranEsya(p), p); }
});

test("hayvanın rengi filmin kendi sözüdür, sürü tek tarif almaz; kovalayan polisin arkasına polis arabası gelmez, dalgadaki gemi kütükte kaymaz (940. PR denetimi)", () => {
  const film = (olay, ...pr) => ({ karakter: "A woman in her 30s, wearing a red wool coat", sahneler: pr.map((prompt) => ({ olay, prompt })) }), t = (konu, olay, ...pr) => hayvaniTarifle(film(olay, ...pr), konu).ikinci?.tarif;
  assert.equal(t("kadın atı okşuyor", "Kadın atı okşar.", "She strokes the white horse with a grey mane.", "The horse lowers its head."), "a strong horse with a white coat and a grey mane");
  assert.equal(t("kadın köpeği besliyor", "Kadın köpeği besler.", "She feeds the black dog.", "She wraps her red wool coat around the dog."), "a medium-sized black dog with floppy ears");
  assert.equal(t("siyah köpek kapıda bekliyor", "Köpek bekler.", "The dog waits at the door.", "The dog wags its tail."), "a medium-sized black dog with floppy ears", "renk Türkçe konudan da gelir");
  assert.equal(t("kadın atı okşuyor", "Kadın atı okşar.", "She strokes the horse.", "The horse lowers its head."), "a strong horse with a chestnut brown coat, a black mane and a white stripe down its face");
  assert.match(t("kara saplanan köpek", "Kadın köpeği çeker.", "She pulls the dog out.", "The dog shakes."), /brown dog/, "kara saplanan: kar, renk değil");
  assert.match(t("kara köpek kapıda bekliyor", "Köpek bekler.", "She sees the dog.", "The dog waits."), /black dog/);
  assert.equal(t("kadın köpeği yıkıyor", "Kadın köpeği yıkar.", "She washes the black dog.", "The white dog shakes."), undefined, "hangi renk olduğu belli değil");
  assert.equal(t("koyunlarını sayan çoban", "Çoban koyunları sayar.", "He counts the sheep.", "He opens the gate for the sheep."), undefined);
  assert.equal(t("adam atları besliyor", "Adam atları besler.", "He feeds the horse.", "The horse eats."), undefined);
  assert.equal(t("kadın şehre kuşbakışı bakıyor", "Kadın bakar.", "She looks at the bird.", "The bird flies."), undefined);
  assert.ok(t("çoban koyunu kurtarıyor", "Çoban koyunu çeker.", "He lifts the sheep.", "The sheep bleats."));
  const tek = (prompt) => ({ karakter: "A man in his 40s", sahneler: [{ olay: "", prompt }] }), araba = tek("The red car slides across the asphalt from right to left. Water sprays.");
  for (const k of ["polis dedektifi arabayla hırsızı takip ediyor", "polis arabayla hırsızı kovalıyor"]) assert.doesNotMatch(kovalayanAraba(araba, k).sahneler[0].prompt, /police/, k);
  assert.match(kovalayanAraba(araba, "hırsız arabayla polisten kaçıyor").sahneler[0].prompt, /police car/);
  const dalga = "The ship rolls in the waves near the green land.";
  assert.equal(kayanTekne(tek(dalga)).sahneler[0].prompt, dalga);
  assert.match(kayanTekne(tek("The heavy ship hulls roll down the steep hill. The sea is far below.")).sahneler[0].prompt, /^The heavy ship hulls slide on greased wooden logs down the steep hill\./);
  for (const x of ["Gemi kaptanı yere yuvarlanıyor", "Kayıkçı merdivenden yuvarlandı", "Gemici yuvarlanır"]) assert.equal(kayanGemi({ a: x }).a, x);
});

test("eşeğe ters binen kahraman her sahnede ters biner, hayvan bütün görünür; aynı eşek hem kişi hem eşya olmaz (166. deneme)", () => {
  const KONU = "Nasreddin Hoca eşeğe ters biniyor", KAMERA = " Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame.";
  const film = { karakter: "A man in his 60s with a long white beard, a large round white turban", ikinci: null, nesne: { ad: "the small gray donkey", tarif: "a small gray donkey with coarse fur, short ears, and a thin dark tail" }, sahneler: [
    { olay: "Nasreddin Hoca tozlu yolda insanların bakışlarını toplar.", prompt: `He rides the small gray donkey backward from right to left toward the dirt road. His face is turned toward the donkey's tail. Dust rises from the donkey's hooves.${KAMERA}` },
    { olay: "Hoca istifini bozmadan ilerler.", prompt: `He sits atop the small gray donkey, facing the rear with a calm expression. Sunlight hits his weathered face.${KAMERA}` },
    { olay: "Hoca arkadan gelenlere gülümser.", prompt: `He smiles warmly at the travelers coming from behind, sitting sideways on the small gray donkey.${KAMERA}` }] };
  const p = tersBinen(film, KONU), m = p.sahneler.map((x) => x.prompt);
  for (const x of m) {
    assert.match(x, /^He rides the walking donkey seated backward, his back toward its head and his face toward its tail, as it walks from right to left\./);
    assert.equal((x.match(/backward|sideways|facing the rear/g) || []).length, 1, x);
  }
  assert.match(m[0], /Two villagers in brown robes stand at the roadside and stare at him\. Medium wide tracking shot from the side.*the donkey and its rider whole in the frame\.$/);
  assert.doesNotMatch(m[1], /villagers/, "olayda bakan yoksa eklenmez");
  assert.match(m[2], /He smiles warmly at the travelers coming from behind\. Close-up shot from behind the donkey/);
  const h = hayvaniTarifle(p, KONU);
  assert.equal(h.ikinci.ad, "the donkey");
  assert.match(h.ikinci.tarif, /^a small donkey with a gr[ea]y coat, long ears/);
  assert.equal(h.nesne, null, "aynı eşek iki kez tarif edilmez");
  // Düz binen, ters duran başka eşya ve hayvanı hiç görünmeyen film olduğu gibi kalır.
  for (const k of ["Nasreddin Hoca eşeğe biniyor", "Çocuk ters duran kovaya oturuyor", "Atlet ters binen metroda uyuyor"]) assert.equal(tersBinen(film, k), film, k);
  assert.equal(hayvaniTarifle({ ...p, nesne: { ad: "the donkey saddle", tarif: "a worn leather saddle" } }, KONU).nesne.ad, "the donkey saddle");
});

test("kovalanan, kovalayana doğru koşmaz ve peşinden gitmez; durup yüz yüze gelince dinozor arkada değil önündedir (167. deneme)", () => {
  const K = "dinozor çocuğu kovalıyor";
  for (const [konu, soz] of [[K, "Peki, bu küçük çocuk neden dev canavara doğru koşuyor?"], [K, "Dev bir canavarın peşinden koşan bu çocuğun amacı neydi?"], ["çita ceylanı kovalıyor", "Ceylan çitaya doğru koşuyor"], ["polis hırsızı kovalıyor", "Hırsız polise doğru koşuyor"], ["ayı adamı kovalıyor", "Adam ayıya doğru kaçıyor"]]) assert.equal(kacanaDogru(konu, ["Hava kararıyor", soz]), soz);
  for (const [konu, soz] of [[K, "Çocuk canavardan kaçıyor"], [K, "Çocuk mağaraya doğru koşuyor"], [K, "Dinozor çocuğun peşinden koşuyor"], ["çocuk köpeği kovalıyor", "Çocuk köpeğe doğru koşuyor"], ["köpek kediyi kovalıyor", "Köpek kedinin peşinden koşuyor"], ["avcı devi kovalıyor", "Avcı deve doğru koşuyor"], ["çocuk oyuncak dinozoru arıyor", "Çocuk dinozora doğru koşuyor"]]) assert.equal(kacanaDogru(konu, [soz]), "", soz);
  const KAMERA = " Medium shot, eye-level, the whole face and both hands in the frame.", film = { karakter: "A 10-year-old boy with messy brown hair", ikinci: null, sahneler: [{ olay: "Çocuk dinozordan kaçar.", prompt: `He runs from right to left.${KAMERA}` }, { olay: "Çocuk oyuncağı dinozorun önüne bırakır.", prompt: `He stops on the path, placing the toy right before the massive, scaly snout of the dinosaur.${KAMERA}` }, { olay: "Çocuk dinozordan kaçarken durur.", prompt: `He stops at the river, breathing hard.${KAMERA}` }] };
  const m = kovalananKarede(film, K).sahneler.map((x) => x.prompt);
  assert.match(m[0], /The dinosaur charges a few steps behind him/);
  assert.match(m[1], /The dinosaur stands right in front of him, face to face, its whole body in the frame\./);
  assert.match(m[2], /The dinosaur stands a few steps behind him/);
});

test("koşan hayvan olmayan kovalayan da karededir: zombi, ejderha, köpek balığı, kaz, arı kendi gittiği gibi gider", () => {
  const film = { karakter: "A man in his 30s, short dark hair", sahneler: [{ olay: "Kaçar.", prompt: "He runs from right to left, looking back. Medium shot, eye-level." }, { olay: "Kaçar.", prompt: "He runs past the trees. Medium shot, eye-level." }] };
  for (const [konu, cumle, tarif] of [
    ["zombi adamı kovalıyor", "The zombie staggers forward with both arms stretched out a few steps behind him", /pale grey-skinned zombie/], ["ejderha şövalyeyi kovalıyor", "The dragon flies low a few steps behind him", /dark green scales/],
    ["köpek balığı yüzücüyü kovalıyor", "The shark swims just under the surface, its dorsal fin cutting the water, a few steps behind him", /grey shark/], ["kaz çocuğu kovalıyor", "The goose runs with its neck stretched low and its wings spread a few steps behind him", /white goose/],
    ["arılar çocuğu kovalıyor", "The swarm of bees flies in one tight cloud a few steps behind him", /yellow and black bees/], ["dev örümcek kadını kovalıyor", "The giant spider scuttles on its eight legs a few steps behind him", /eight long legs/],
    ["yılan adamı kovalıyor", "The snake slithers fast a few steps behind him", /olive green scales/], ["çocuk kelebeği kovalıyor", "The butterfly flutters at head height a few steps ahead of him", /blue butterfly/], ["ayı kadını kovalıyor", "The bear charges a few steps behind him", /brown bear/],
  ]) {
    const p = kovalananKarede(film, konu);
    assert.ok(p.sahneler[0].prompt.includes(`${cumle} in the same direction, its whole body in the frame.`), `${konu}: ${p.sahneler[0].prompt}`);
    assert.match(p.ikinci.tarif, tarif);
  }
  for (const konu of ["kaza adamı kovalıyor", "arıza çıkaran adam", "oyuncak robot çocuğu kovalıyor", "robot süpürge kediyi temizliyor"]) assert.equal(kovalananKarede(film, konu), film, konu);
});

test("olayı binanın önünde geçen sahne binanın içine, varılan kasaba ıssız yola çizilmez (180. deneme)", () => {
  const film = (yer, olay, prompt) => ({ karakter: "A woman", dunya: "The desolate countryside. The path lies on the left, the distant town stands on the right.", sahneler: [{ olay: "yolda ilerler", yer: "", prompt: "She drives." }, { olay, yer, prompt }, { olay: "Bertha, annesinin şehrindeki kalabalığın önünde gururla durur.", yer: "", prompt: "She stands proudly beside the car as the crowd gathers." }] });
  const YAKIT = "She pours the liquid into the fuel tank. Dust motes dance in the soft air of the shop. A wooden shelf is visible. Close-up shot.";
  const p = kasabayaVaran(kapininOnu(film("Inside a small wooden pharmacy, dim and dusty", "Bir eczanenin önünde durup sıvıyı yakıt deposuna boşaltır.", YAKIT)));
  assert.equal(p.sahneler[1].yer, "Elsewhere, on the street in front of the small wooden pharmacy");
  assert.equal(p.sahneler[1].prompt, "She pours the liquid into the fuel tank. Close-up shot.");
  assert.match(p.sahneler[2].yer, /^Elsewhere, on the main street of the town/);
  const onu = (...x) => kapininOnu(film(...x)).sahneler[1].yer;
  assert.equal(onu("Inside the cozy living room", "Evinin önünde arabasını yıkar.", "She washes the car."), "Elsewhere, on the street in front of the house");
  for (const x of [
    ["Inside the small bakery", "Fırının önündeki tezgâhta hamur açar.", "She rolls dough on the counter."],
    ["Inside the small bakery", "Fırının önünde hamur açar.", "She rolls dough on the counter."],
    ["Inside the house", "Evin önünde durur, sonra içeri girer.", "She opens the door."],
    ["Inside the toy shop", "Dükkânın önünde oyuncak arabayı iter.", "She pushes the toy car."],
    ["Inside the house", "Devin önünde titrer.", "She trembles."],
    ["In the garden of the house", "Evin önünde çiçek sular.", "She waters the flowers."],
    ["In the front yard of the house", "Evin önünde durur.", "She stands."],
  ]) assert.equal(onu(...x), x[0], x[1]);
  const son = (olay, prompt = "She stands.") => { const f = film("", "yürür", "She walks."); f.sahneler[2] = { olay, yer: "", prompt }; return kasabayaVaran(f).sahneler[2].yer; };
  assert.match(son("Kasabaya ulaşır ve kalabalık onu alkışlar."), /main street of the town/);
  for (const o of ["Uzaktaki kasabaya doğru yürür.", "Köylüler onu alkışlar.", "Kasabaya bakar ve kalabalığı izler.", "Kasabaya varan yolunda ilerler."]) assert.equal(son(o), "", o);
  assert.equal(son("Kasabaya ulaşır.", "She enters the town square."), "", "yeri sahnenin kendisi söylüyorsa varilanYer yazar");
});

test("uçuşu anlatan film uçuşu gösterir, pilot aynı anda hem havada hem yerde olmaz (181. deneme)", () => {
  const olay = (...x) => x.map((o) => ({ olay: o })), YERDE = olay("Vecihi pervaneyi eliyle çevirir.", "Pilot açık kokpitte otururken saçları savrulur.", "Uçak yere inmiştir, Vecihi görevlilerin karşısında durur.");
  assert.equal(gorunmeyenUcus("Genç pilot uçağına binip havalandı", YERDE), "uçak");
  assert.equal(gorunmeyenUcus("Uçağını uçuran pilot fırtınaya giriyor", YERDE), "uçak");
  assert.equal(gorunmeyenUcus("Koyun dev bir balonun sepetinde yerden kesiliyor", olay("Koyun sepette başını çevirir.")), "balon");
  for (const o of ["Uçak bulutların arasında süzülür.", "Uçak yerden kesilir.", "Pilot, uçağıyla gökyüzünde döner."]) assert.equal(gorunmeyenUcus("Genç pilot uçağına binip havalandı", [...YERDE, ...olay(o)]), "", o);
  for (const k of ["Kâğıt uçak yapan çocuk onu uçurur", "Uçağı kaçıran adam havaalanında ağlıyor", "Oyuncak uçak uçuruyor", "Müzede uçak inceleyen pilot motoru çalıştırıyor", "Kuş uçuyor", "Çocuk uçakta uyuyor"]) assert.equal(gorunmeyenUcus(k, YERDE), "", k);
  const in_ = (o, kahraman = "Genç pilot Vecihi") => inmisUcak({ kurgu: { kahraman }, sahneler: olay(o) }).sahneler[0].olay;
  assert.equal(in_("Uçak yere tekerlekleri üzerinde inerken, Vecihi uçağın yanından yaklaşan görevlilerin karşısında durur."), "Uçak yere inmiştir, Vecihi uçağın yanından yaklaşan görevlilerin karşısında durur.");
  for (const o of ["Uçak yere inerken, annesi pistin kenarında bekler.", "Uçak yere inerken, Vecihi kokpitte dimdik durur.", "Uçak piste inerken, Vecihi kumandayı çeker."]) assert.equal(in_(o), o);
});

test("pervane elle bir kez çekilir, eski uçağın kokpiti açıktır, ipucu olan eşya kareden düşmez (181. deneme)", () => {
  const film = (prompt, yer = "", dunya = "An open airfield. The biplane stands on the right.") => ({ karakter: "A man in his 30s", dunya, nesne: { ad: "the empty documents", tarif: "a stack of paper" }, sahneler: [{ yer, prompt }] });
  const pervane = (m, dunya) => pervaneCeviren(film(m, "", dunya)).sahneler[0].prompt;
  assert.equal(pervane("He reaches down and turns the wooden propeller by hand, moving from right to left toward the biplane. The wooden blades slice through the air. Medium shot."), "He grips one blade of the wooden propeller at the nose of the plane with both hands and pulls it down once, his body leaning back away from it. Medium shot.");
  for (const [m, dunya] of [["He sits in the cockpit as the propeller spins."], ["He turns the ship propeller by hand.", "A dry dock."]]) assert.equal(pervane(m, dunya), m);
  const k = acikKokpit(film("He grips the control yoke tightly.", "Inside the cockpit of a small biplane, wooden controls behind the windshield"));
  assert.equal(k.sahneler[0].yer, "Elsewhere, in the open cockpit of the biplane with cream cloth-covered wings, a low windscreen and brass gauges in front of him");
  assert.equal(k.sahneler[0].prompt, "He grips the control stick tightly.");
  assert.match(k.dunya, /The biplane with cream cloth-covered wings stands on the right/);
  assert.match(acikKokpit(film("He sits.", "Inside the cockpit", "A field. The red biplane stands on the right.")).sahneler[0].yer, /open cockpit of the biplane, a low windscreen/);
  const jet = film("He grips the control yoke.", "Inside the cockpit of an airliner", "A runway at night.");
  assert.equal(acikKokpit(jet), jet);
  const e = (m) => ipucuKalir(film(m)).sahneler[0].prompt;
  assert.equal(e("The biplane sits in the center, the grass and the empty documents lie on the left."), "The empty documents lie on the left.");
  for (const m of ["The biplane sits in the center, the grass lies on the left.", "The empty documents lie on the left."]) assert.equal(e(m), m);
});

test("canlı havadaki balonun sepetinden süzülmez, balon yere konar (182. deneme)", () => {
  const o = (olay) => konanBalon({ sahneler: [{ olay }] }).sahneler[0].olay;
  assert.equal(o("Balonun içinden ayrılan koyun, sepetten süzülerek yumuşak toprağa doğru güvenle iner."), "Balon yere konmuştur, koyun sepetten çıkıp yumuşak toprağa basar.");
  for (const x of ["Ördek sepetten süzülerek göle iner.", "Paraşütçü balondan atlayarak çayıra iner.", "Balon süzülerek toprağa iner.", "Koyun sepette başını uzatır."]) assert.equal(o(x), x);
});

test("ana eşyanın adı hâl sözüyle başlasa da kuruyunca değişir", () => {
  const p = halDegisen({ nesne: { ad: "wet leather strip", tarif: "a thin wet leather strip" }, sahneler: [{ prompt: "He holds the leather strip." }, { prompt: "The leather strip is dry now." }] });
  assert.equal(p.nesne.ad, "leather strip");
  assert.equal(p.nesne.tarif, "a thin leather strip");
});

test("olay bir şeyi tahtadan, kardan ya da taştan yapıyorsa o madde karede de geçer (183. deneme)", async () => {
  const { yapilanMadde } = await import("../video/telegram/anlasilir.js"), bak = (olay, prompt) => yapilanMadde([{ olay, prompt }])?.ad;
  for (const [olay, prompt, ad] of [["Laennec tahtadan bir parça kullanarak dinleme aletini oluşturur.", "He presses the paper roll against her chest.", "tahtadan"], ["Çocuk kardan adam yapar.", "He builds a round man.", "kardan"], ["Usta taştan köprüyü yapar.", "He lifts a block.", "taştan"]]) assert.equal(bak(olay, prompt), ad, olay);
  for (const [olay, prompt] of [["Çocuk kardan adam yapar.", "He pats the snow."], ["Kadın camdan bakarken yemek yapar.", "She cooks."], ["Kardan kurtulan kedi yapraklara basar.", "The cat walks."], ["Deve tahtadan yapılmış köprüden geçer.", "The camel walks."], ["Odundan duman çıkar.", "Smoke rises."]]) assert.equal(bak(olay, prompt), undefined, olay);
});

test("bindiği araçta duran onu dışarıdan izlemez, araç onunla birlikte gider (184. deneme)", async () => {
  const { bindigiyleGiden } = await import("../video/telegram/anlasilir.js"), yaz = (olay) => bindigiyleGiden({ sahneler: [{ olay }] }).sahneler[0].olay;
  assert.equal(yaz("Koyun, ördek ve horozla birlikte dev balonun sepetinde dururken, sıcak havayla şişen balonun yükselişini izler."), "Koyun, ördek ve horozla birlikte dev balonun sepetinde durur, balon onunla birlikte yerden kesilip yükselir.");
  assert.equal(yaz("Çocuk geminin güvertesinde oturup geminin gidişini izler."), "Çocuk geminin güvertesinde oturur, gemi onunla birlikte ilerler.");
  for (const olay of ["Çocuk iskelede durup geminin gidişini izler.", "Kadın geminin güvertesinde dururken balonun yükselişini izler.", "Adam balonun yanında durup balonun yükselişini izler.", "Koyun sepette başını uzatır."]) assert.equal(yaz(olay), olay);
});

test("balonla ya da uçakla yükselen canlı aracının içindedir, bulutların arasında tek başına uçmaz (184. deneme)", async () => {
  const { sepettekiUcan } = await import("../video/telegram/anlasilir.js");
  const yaz = (olay, prompt) => sepettekiUcan({ nesne: { ad: "the hot air balloon" }, sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  assert.equal(yaz("Koyun sepetin kenarına tutunurken yükselir.", "The sheep rises rapidly through the soft clouds, its wool blowing. Soft light."), "The sheep stands inside the wicker basket of the hot air balloon as it rises through the soft clouds, its wool blowing. Soft light.");
  assert.equal(yaz("Pilot kokpitte yükselir.", "He soars above the clouds."), "He sits inside the cockpit of the plane as it rises above the clouds.");
  for (const [olay, prompt] of [["Kartal bulutların arasında süzülür.", "The eagle soars through the clouds."], ["Koyun sepette durur.", "The balloon rises through the clouds."], ["Koyun sepette durur.", "The sheep rises in the basket through the clouds."], ["Ejderha sepeti taşır.", "The dragon flies over the clouds."], ["Çocuk sepete elma koyar.", "He walks across the field under the sky."]]) assert.equal(yaz(olay, prompt), prompt);
});

test("Kimsenin geçmediği sahnede tek kahramanın yeri söylenir", () => {
  const yaz = (olay, prompt, ek = {}) => basrolYerinde({ karakter: "A man in his early 20s with wavy brown hair.", dunya: "x", nesne: { ad: "red apple", tarif: "a red apple" }, ...ek, sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  assert.equal(yaz("Elma Newton'un önündeki toprağa çarpar.", "The red apple hits the dirt with a heavy thud. Dust swirls."), "The red apple hits the dirt with a heavy thud. He stands one step behind the red apple, body leaning back in surprise, looking down at the red apple. Dust swirls.");
  assert.equal(yaz("Bir taş boşluğa düşerken terzi iğneyi saplar.", "A heavy grey stone falls rapidly into the misty gorge."), "A heavy grey stone falls rapidly into the misty gorge. He stands right there, turned toward what is happening.");
  for (const [olay, prompt, ek] of [["Elma düşer.", "The apple hits the ground as he watches."], ["Evde kimse yoktur.", "The chair stands by the window."], ["Elma düşer.", "The apple hits the ground.", { karakter: "A small orange cat." }], ["Elma düşer.", "The apple hits the ground.", { ikinci: "a boy" }], ["Mektup masaya düşer.", "The letter lands on the table."]]) assert.equal(yaz(olay, prompt, ek), prompt);
});

test("Trene koşan rayın arasında değil yanında koşar; treni durduran ve terk edilmiş ray kendi yerinde kalır", () => {
  const h = (olay, konu = "Çocuk trene koşuyor", ek = {}) => rayinYaninda({ sahneler: [{ olay, seslendirme: "" }], ...ek }, konu);
  assert.equal(h("Köylü çocuk, rayların arasındaki çamurlu zeminde papatyayı koruyarak koşar.").sahneler[0].olay, "Köylü çocuk, rayların yanındaki çamurlu zeminde papatyayı koruyarak koşar.");
  assert.equal(h("Çocuk rayların üzerindeki engelleri aşarak ileri atılır.").sahneler[0].olay, "Çocuk rayların yanındaki engelleri aşarak ileri atılır.");
  assert.equal(h("Çocuk bekler.", undefined, { baslik: "Papatya için raylarda koşuyor" }).baslik, "Papatya için rayların yanında koşuyor");
  for (const [olay, konu] of [["Tren rayların üzerinde ilerler.", "Çocuk trene koşuyor"], ["Çocuk rayların üstünde koşar.", "Çocuk kırık rayı görüp treni durduruyor"], ["Çocuk rayların arasında koşar.", "Terk edilmiş istasyonda oyun"]]) { const p = { sahneler: [{ olay, seslendirme: "" }] }; assert.equal(rayinYaninda(p, konu), p, olay); }
  const k = (prompt, konu = "") => rayYaniKare({ karakter: "A boy.", dunya: "A small train station with a steam train.", nesne: { ad: "daisy", tarif: "a daisy" }, sahneler: [{ prompt }] }, konu).sahneler[0].prompt;
  assert.equal(k("He runs quickly between the muddy railway tracks. The train rolls along the tracks."), "He runs quickly beside the muddy railway tracks. The train rolls along the tracks.");
  assert.equal(k("The steam train rushes along the tracks."), "The steam train rushes along the tracks.");
  assert.equal(k("He runs along the tracks.", "Çocuk treni durduruyor"), "He runs along the tracks.");
});

test("Tren rayın karşısında değil üstünde durur", () => {
  const dunya = (d) => trenRayda({ karakter: "A boy.", dunya: d, nesne: { ad: "daisy", tarif: "a daisy" }, sahneler: [{ prompt: "He runs." }] }).dunya;
  assert.equal(dunya("The railway tracks lie on the left, the steam locomotive stands on the right. Wet mud."), "The steam locomotive stands on the railway tracks on the left. Wet mud.");
  assert.equal(dunya("The old train waits on the right, the rusty tracks run on the left."), "The old train stands on the rusty tracks on the right.");
  for (const d of ["The tracks lie on the left, the station structure stands on the right.", "The train stands on the tracks on the left."]) assert.equal(dunya(d), d);
});

test("film kahraman havada düşerken bitmez", () => {
  const son = (o) => [{ olay: "Leonardo tepede durur." }, { olay: o }];
  const kotu = "Makine yere doğru hızla düşerken Leonardo, kuşu korumak için kendi gövdesini makinenin üzerine kapatır.";
  assert.equal(duserekBiten("Leonardo da Vinci uçan makinesini deniyor", son(kotu)), kotu);
  assert.ok(duserekBiten("Genç pilot ilk uçuşunu yapıyor", son("Uçak dönerek düşer, pilot kumandaya asılır.")));
  for (const [k, o] of [
    ["Düşen uçağın pilotu", "Uçak yere doğru düşer."], ["Leonardo uçan makinesini deniyor", "Makine çayıra konar, Leonardo ayağa kalkar."], ["Kız ağlıyor", "Mendil yere düşer, annesi alır."],
    ["Pilot fırtınada", "Uçak sarsılıp düşerken pilot paraşütle atlar."], ["Çocuk kâğıt uçak yapıyor", "Uçak yere düşer, çocuk güler."], ["Balon yolculuğu", "Balon sepeti çayıra iner, düşen şapkasını alır."],
  ]) assert.equal(duserekBiten(k, son(o)), "", o);
  assert.equal(duserekBiten("Leonardo", [{ olay: kotu }]), "");
});

// 31 Aralık 21:00 videosu (bvjcs0b9): kayığı iten çocuk kayığın içinde çizildi, bez yoktan kırmızı oldu, kilise ve ocak belirdi.
const kare = (prompt, ek = {}) => ({ karakter: "A young apprentice boy, about ten, wearing a linen shirt", dunya: "Exterior of a quiet riverbank, damp planks form a ramp for the heavy boat. The shore lies on the left", sahneler: [{ prompt }], ...ek });
const KAMERA = "Three-quarter front tracking shot showing the whole face, handheld, following his stride.";

test("noktalı virgülle zincirlenen sahne cümlelere ayrılır, kişinin tarifinden renk vurgusu düşer", () => {
  const p = cumleliYaz({ karakter: "A boy, wearing a linen shirt with an orange collar; a single bright orange wool collar stands out against the muted earth tones", dunya: "Exterior of a riverbank; the water glistens; the shore lies on the left", sahneler: [{ prompt: "He shoves the boat forward; his face tightens, eyes fixed ahead; three-quarter front shot, handheld; The wind blows." }, null] });
  assert.equal(p.sahneler[0].prompt, "He shoves the boat forward. His face tightens, eyes fixed ahead. Three-quarter front shot, handheld. The wind blows.");
  assert.equal(p.dunya, "Exterior of a riverbank. The water glistens. The shore lies on the left");
  assert.equal(p.karakter, "A boy, wearing a linen shirt with an orange collar");
  assert.equal(cumleliYaz({ karakter: "A man in a coat; a soft flat cap sits on his head", sahneler: [] }).karakter, "A man in a coat; a soft flat cap sits on his head");
  assert.equal(cumleliYaz({ karakter: "A man in a coat; a single red scarf stands out against the grey", sahneler: [] }).karakter, "A man in a coat, a red scarf");
  assert.equal(cumleliYaz({ sahneler: [{ yer: "Elsewhere, in a barn; hay on the floor", prompt: "He runs." }] }).sahneler[0].yer, "Elsewhere, in a barn, hay on the floor");
  assert.equal(cumleliYaz(null), null);
});

test("ağır şeyi iten ya da çeken onun dışında, yandan ve bütün görünür", () => {
  const yaz = (m) => agirIten(kare(m)).sahneler[0].prompt;
  const it = yaz(`He shoves the massive boat forward, hands gripping the hull. His face tightens. ${KAMERA}`);
  assert.match(it, /He is outside the boat, on the ground behind it, his whole body leaning into it\./);
  assert.match(it, /Medium wide tracking shot from the side, eye-level, his whole body and the whole boat in the frame\./);
  assert.ok(!/whole face/.test(it));
  assert.match(yaz(`She pulls the heavy wooden boat ashore. ${KAMERA}`), /She is outside the boat, on the ground in front of it, her whole body leaning back\./);
  assert.match(yaz(`She pushes the heavy wooden cart uphill. ${KAMERA}`), /behind it, her whole body leaning into it\./);
  assert.ok(!/outside/.test(yaz(`He pushes the boulder from behind it, back bending. ${KAMERA}`)));
  for (const m of [
    `He pulls the granddaughter over the side of the boat. ${KAMERA}`, `He pushes the boat door open. ${KAMERA}`, `He pushes the boat off with an oar, seated inside. ${KAMERA}`, `He pulls the little toy car along the floor. ${KAMERA}`,
    `He pushes the stone with an iron lever. ${KAMERA}`, `He pulls the boat's rope tight. ${KAMERA}`, `He walks along the shore. ${KAMERA}`, `He heaves a heavy stone slab upward, jaw clenched. ${KAMERA}`, `He pulls the heavy anchor chain to the left. ${KAMERA}`, `He pulls the loaded sled along the ridge. ${KAMERA}`, `He pulls the dog into the boat. ${KAMERA}`, `He pulls the stone from his shoe. ${KAMERA}`,
  ]) assert.equal(yaz(m), m, m);
});

test("eşya tarifindeki rengiyle kalır, yalnız duyulan çan ve dışarıdaki ocak çizilmez, kol iki işe sarılmaz", () => {
  const bez = { ad: "the torn cloth", tarif: "a ragged strip of faded brown linen" };
  const renk = (m, nesne = bez) => esyaRengi(kare(m, { nesne })).sahneler[0].prompt;
  assert.equal(renk("He pulls the boat, the torn cloth dangling from the interior, bright crimson against the muted wood, the boat rests."), "He pulls the boat, the torn cloth dangling from the interior, the boat rests.");
  assert.equal(renk("He lifts the bright red torn cloth."), "He lifts the torn cloth.");
  for (const m of ["He lifts the brown torn cloth.", "He sees a red boat beside the torn cloth.", "He wears a red scarf."]) assert.equal(renk(m), m, m);
  assert.equal(renk("He lifts the red cloth.", { ad: "the cloth", tarif: "a hand-size strip" }), "He lifts the red cloth.");
  assert.match(renk("She brings a fresh, glowing red flower. The red flower opens.", { ad: "the flower", tarif: "a withered brown flower" }), /glowing red flower\. The red flower/);
  const ses = (m, ek) => duyulanSes(kare(m, ek)).sahneler[0].prompt, uc = "He pulls the boat. His shoulders slump. The sand compresses.";
  assert.equal(ses(`${uc} The distant bell of the village church tolls softly, while a lone gull circles above.`), uc);
  assert.ok(ses(`${uc} The bronze bell rings above him.`, { nesne: { ad: "the bronze bell", tarif: "a small bell" } }).includes("bell rings"));
  assert.ok(ses(`He pulls the bell rope. His arms strain. The dust falls. The old bell rings loudly.`).includes("bell rings"));
  assert.ok(ses(`${uc} The cold wind whistles through the reeds.`).includes("wind whistles"));
  const ocak = (dunya, m, konu = "") => disaridaOcak(kare(m, { dunya }), konu);
  const x = ocak("Exterior of a riverbank. A faint mist rises, and the soft firelight from a nearby hearth flickers on the wet wood. The shore lies on the left", "He pushes the boat. A soft glow from the hearth catches his cheek. The riverbank remains dim, the hearth light glints on the wood.");
  assert.equal(x.dunya, "Exterior of a riverbank. A faint mist rises. The shore lies on the left");
  assert.equal(x.sahneler[0].prompt, "He pushes the boat. The riverbank remains dim.");
  const ic = kare("He sits. The hearth light glows.", { dunya: "Interior of a cottage, a stone hearth glows on the left" });
  assert.deepEqual(disaridaOcak(ic, ""), ic);
  const k = ocak("Exterior of a yard, a clay hearth glows on the left", "He bakes bread.", "Kadın bahçede ocağın başında ekmek pişiriyor");
  assert.match(k.dunya, /hearth/);
  assert.equal(tekIsliKol(kare("He slides his fingers along the oily planks, both arms wrapped around the boat's side as he works.")).sahneler[0].prompt, "He slides his fingers along the oily planks.");
  assert.match(tekIsliKol(kare("He holds the dog, both arms wrapped around it.")).sahneler[0].prompt, /both arms wrapped/);
});

test("konunun kendisi son karede görünür, avuç kadar eşyanın olayı yakından çekilir (196. deneme, gökyüzü neden mavi)", () => {
  const YUZ = "Close-up of the face, eye-level, gentle push-in, shallow depth of field.";
  const bak = (m, konu) => konuyaBakan(kare(m), konu).sahneler[0].prompt;
  const gok = `He turns his head toward the window, looking up at the vast blue sky. His shoulders relax. ${YUZ}`;
  assert.match(bak(gok, "gökyüzü neden mavi"), /Medium shot from inside the room, slightly behind him, eye-level, his turned face on one side and the sky filling the open window\./);
  assert.match(bak(`He stands on the hill, gazing at the bright full moon. ${YUZ}`, "ay neden şekil değiştirir"), /the moon clearly visible in the upper part of the frame/);
  for (const [m, konu] of [[gok, "Yaşlı balıkçı torununu arıyor"], [`He looks at the sky. Medium wide shot, eye-level.`, "gökyüzü neden mavi"], [`He looks at his hands. ${YUZ}`, "gökyüzü neden mavi"], [`He looks up at the sky. ${YUZ}`, "gök gürültüsü nasıl oluşur"], [`He watches the moon. ${YUZ}`, "Ayşe annesini bekliyor"]]) assert.equal(bak(m, konu), m, konu);
  const bardak = { ad: "the glass of water", tarif: "a clear glass with a few drops of milk, palm-sized" };
  const yer = (m, nesne) => basrolYerinde(kare(m, { nesne })).sahneler[0].prompt;
  const x = yer("The flashlight beam strikes the glass of water. One side glows blue. The shaded side of his face remains softly lit. Medium wide shot, eye-level, the whole face and both hands in the frame.", bardak);
  assert.match(x, /He bends down close to the glass of water, watching it\./);
  assert.match(x, /Close shot, eye-level, gentle push-in, the whole glass of water in front and his whole face just behind it, both in the frame\.$/);
  assert.ok(!/Medium wide/.test(x));
  const dev = yer("The old gate creaks open. Dust falls. Medium wide shot, eye-level.", { ad: "the old gate", tarif: "a tall iron gate" });
  assert.match(dev, /stands right there[^]*Medium wide shot/);
  for (const m of ["The volcano erupts and lava flows down the slope. Medium wide shot, eye-level.", "The valley glows at dawn. Wide shot, eye-level.", "The avalanche rolls down the mountain. Snow fills the air. Medium wide shot.", "Smoke pours from the chimney. Aerial shot."]) assert.equal(yer(m), m, m);
  assert.equal(bak(`He looks at the sea. ${YUZ}`, "denizde kaybolan balıkçı"), `He looks at the sea. ${YUZ}`);
  const var_ = "He lifts the glass of water. The light catches his face. Medium wide shot, eye-level.";
  assert.equal(yer(var_, bardak), var_);
});

test("seven ya da yoklayan el boğaza bastırmaz, boyna hafifçe konur (197. deneme, kediler neden mırlar)", () => {
  const o = (olay) => nazikDokunanHikaye({ sahneler: [{ olay }] }).sahneler[0].olay;
  assert.equal(o("Kadın parmaklarını kedinin boğazına bastırır ve parmak uçlarının titrediğini görünce duraksar."), "Kadın parmaklarını kedinin boynuna hafifçe koyar ve parmak uçlarının titrediğini görünce duraksar.");
  assert.equal(o("Doktor elini atın boynuna sıkıca bastırarak nabzını sayar."), "Doktor elini atın boynuna hafifçe koyarak nabzını sayar.");
  for (const x of ["Usta mührü zarfın üstüne bastırır.", "Kadın elini yaraya bastırır.", "Kovboy atkısını boğazına sarar.", "Adam elini kalbine bastırır.", "Ekmek boğazına takılan adam öksürür."]) assert.equal(o(x), x);
  const e = (m) => nazikDokunan(kare(m)).sahneler[0].prompt;
  assert.equal(e("She presses her fingers firmly against the grey cat's throat. The cat purrs."), "She gently lays her fingertips on the grey cat's neck. The cat purrs.");
  assert.equal(e("He leans in, pressing his palm to its warm neck."), "He leans in, gently laying his palm on its neck.");
  for (const x of ["He presses his hand against the cold window.", "He wraps the scarf around the boy's neck.", "She hangs the medal around the dog's neck.", "He presses his fingers against his own throat."]) assert.equal(e(x), x);
});

test("soruda çoğul yazılan tür sürü sayılmaz, tek hayvan tarifini alır; deri altında kas oynamaz (197. deneme)", () => {
  const p = (konu, olay) => hayvaniTarifle({ karakter: "A woman in her late 20s, wearing a blue blouse", dunya: "A cozy living room.", sahneler: [{ olay, prompt: "She strokes the grey cat on the sofa." }, { olay, prompt: "The cat half-opens its eyes." }] }, konu);
  assert.match(p("kediler neden mırlar", "Kadın kediyi okşar.").ikinci?.tarif || "", /grey/);
  assert.ok(!p("Sokaktaki kedileri besleyen kadın", "Kadın kediyi okşar.").ikinci);
  assert.ok(!p("kediler neden mırlar", "Kadın kedileri okşar.").ikinci);
  const goz = (x) => hayvaniTarifle({ karakter: "A woman in her late 20s, hazel eyes", dunya: "A cozy living room.", sahneler: [{ olay: "Kadın kediyi okşar.", prompt: "She strokes the grey cat on the sofa." }, { olay: "Kedi bakar.", prompt: x }] }, "kediler neden mırlar").ikinci?.tarif;
  assert.match(goz("The cat's eyes half-open, revealing deep amber pupils."), /and amber eyes$/);
  assert.match(goz("The cat stretches. Her green eyes soften, her blue eyes on the cat."), /and green eyes$/);
  const k = (m) => kasGorunmez(kare(m)).sahneler[0].prompt;
  assert.equal(k("She rests her hand on the cat. The grey cat's throat muscles ripple visibly under the skin. Light falls on the sofa."), "She rests her hand on the cat. Light falls on the sofa.");
  for (const x of ["He pulls the rope, his neck muscles bulging. Dust rises.", "The horse's shoulder muscles tense as it pulls. Dust rises."]) assert.equal(k(x), x);
});

test("her biçimde yazılan sahne düz cümlelere iner: madde, satır başı, tire, dik çizgi, etiket, uca eklenen çekim", () => {
  const y = (prompt) => cumleliYaz({ sahneler: [{ prompt }] }).sahneler[0].prompt;
  const DUZ = "He shoves the boat forward. His face tightens. Medium wide shot, eye-level.";
  for (const x of [
    "- He shoves the boat forward.\n- His face tightens.\n- Medium wide shot, eye-level.",
    "1. He shoves the boat forward.\n2. His face tightens.\n3. Medium wide shot, eye-level.",
    "He shoves the boat forward\nHis face tightens\nMedium wide shot, eye-level.",
    "He shoves the boat forward — His face tightens — Medium wide shot, eye-level.",
    "He shoves the boat forward | His face tightens | Medium wide shot, eye-level.",
    "**Action:** He shoves the boat forward. **Expression:** his face tightens. **Camera angle:** medium wide shot, eye-level.",
    "He shoves the boat forward. His face tightens, medium wide shot, eye-level.",
    "He shoves the boat forward. His face tightens, captured in a medium wide shot, eye-level.",
  ]) assert.equal(y(x), DUZ, x);
  assert.equal(y("The dog — a scruffy terrier — runs to the gate. Background: a red barn."), "The dog, a scruffy terrier, runs to the gate. In the background, a red barn.");
  for (const x of [DUZ, "The 19-year-old lifts the half-open box. Close-up of the face, eye-level.", "Waist-up medium shot, tracking shot, moving alongside her.", "He runs, the camera following. Rain falls.", "The clock reads 9:30. She waits.", "He runs past the barn, the shed, the well."]) assert.equal(y(x), x);
  const uzun = y("He shoves the massive boat forward over the logs with both of his trembling hands, his face tightens as the hull creaks loudly above him, the boat lurches a hand's width toward the grey water, the logs roll slowly under the keel, she pulls the rope from the front with her whole body leaning back");
  assert.match(uzun, /logs with both of his trembling hands\. His face tightens as the hull creaks loudly above him\. The boat lurches/);
  assert.equal(cumleliYaz({ karakter: "- A man in his 40s\n- short black hair\n- wearing a grey coat" }).karakter, "A man in his 40s, short black hair, wearing a grey coat");
});

test("trenin gelişi olaydır, sonraki cümlenin baktığı zil kalır (949 denetimi)", () => {
  const ses = (m) => duyulanSes(kare(m)).sahneler[0].prompt;
  for (const x of ["He grips his bag. The train rolls into the station and stops. Steam covers the platform. He steps forward.", "He opens the door. The bell above the door rings. He looks up at it. Dust falls.", "He opens the door. The bell above the door rings. It swings on its hook. Dust falls."]) assert.equal(ses(x), x);
  assert.equal(ses("He grips his bag. A distant train whistles in the night. Steam covers the platform. He steps forward."), "He grips his bag. Steam covers the platform. He steps forward.");
});

test("olayda geçen hayvan kareye yeriyle girer; sesi, izi, kabı, heykeli ya da özel ad hayvan sayılmaz (10, 13, 165, 198. denemeler)", () => {
  const KADIN = "A woman in her 40s, wearing a navy apron", ADAM = "A man in his 20s, wearing an olive jacket", CEKIM = "Three-quarter front tracking shot showing the whole face, eye-level.";
  const y = (olay, prompt, ek = {}, karakter = ADAM) => olaydakiHayvan({ karakter, sahneler: [{ olay, prompt: `${prompt} Rain falls. ${CEKIM}` }], ...ek }).sahneler[0].prompt;
  assert.match(y("Fırıncı kadın dükkândan çıkıp köpeğin peşinden koşar.", "She runs down the alley.", { ucuncu: { ad: "the dog", tarif: "a scruffy terrier" } }, KADIN), /^She runs down the alley\. The dog runs a few steps ahead of her, its whole body in the frame\. Rain falls\. Medium wide tracking shot from the side, eye-level, her and the dog whole in the frame\.$/);
  assert.match(y("Küçük kız çatıdaki yavru kediye doğru koşar.", "She runs toward the houses.", {}, "A girl, seven years old"), /A slim grey tabby cat with white paws and green eyes, is in plain sight up on the roof/);
  assert.match(y("Genç padişah atının üzerinde şehrin kapısından içeri girer.", "He enters the gate."), /He rides a strong horse [^.]*, the whole horse and the rider in the frame\./);
  assert.match(y("Gözlemci savanadaki çitaya bakarken gökyüzünde bir karaltı belirir.", "He lowers the binoculars."), /^He lowers the binoculars\. Far away on the open plain, a lean yellow cheetah [^.]* walks in profile, small in the distance, wide empty ground between him and the cheetah\. Rain falls\. Wide shot from the side, eye-level, gentle push-in, him large on the left, the small distant cheetah on the right\.$/);
  assert.match(y("Çoban uzaktaki kurda bakar.", "He grips his staff."), /Far away, a [^.]*wolf[^.]* walks in profile, small in the distance/);
  // 969 denetimi: suda yaşayan yüzer, uyuyan yatar, leylek durur; daldaki maymun, baykuş ve damdaki kedi uzak kuralına girmez.
  assert.match(y("Kız uzaktaki balinayı izler.", "She stands on the shore.", {}, "A girl, ten years old"), /Far away, a [^.]*whale[^.]* swims at the surface, its curved back above the water, small in the distance, wide open water between her and the whale\./);
  // Kaplumbağa çoğu zaman karadadır: yalnız su anılıyorsa yüzer.
  assert.match(y("Adam uzaktaki kaplumbağaya bakar.", "He kneels on the dry grass."), /walks in profile, small in the distance, wide empty ground/);
  assert.match(y("Adam sahilde uzaktaki kaplumbağaya bakar.", "He kneels."), /swims at the surface[^.]*wide open water/);
  assert.match(y("Avcı uzaktaki uyuyan aslana bakar.", "He crouches."), /lion[^.]* lies asleep in profile, small in the distance/);
  assert.match(y("Avcı savanadaki uyuyan aslana bakar.", "He crouches."), /Far away on the open plain, [^.]*lion[^.]* lies asleep in profile/);
  for (const o of ["Çoban uzaktaki köyde köpeğine sarılır.", "Adam uzaktaki ağacın dalındaki maymunu izler.", "Adam uzaktaki baykuşa bakar.", "Kız uzaktaki çatıda duran kediye bakar.", "Adam uzaktaki uçan leyleği izler."]) assert.doesNotMatch(y(o, "He looks."), /Far away|walks in profile/, o);
  const dalar = (m, karakter = ADAM) => dalanKus({ karakter, sahneler: [{ olay: "", prompt: m }] }).sahneler[0].prompt;
  assert.equal(dalar("He looks up. The peregrine falcon dives straight toward the camera, wings tucked tightly."), "He looks up. The peregrine falcon dives straight toward the camera, wings tucked tightly, high on the left in front of him.");
  for (const m of ["The peregrine falcon dives straight toward the camera.", "He runs straight toward the camera.", "He looks up. The horse gallops toward the camera.", "He looks up. The owl flies toward the camera, on the right."]) assert.equal(dalar(m), m);
  assert.match(y("İki arkeolog sütunu iterken köpekleri yanlarında bekler.", "He and the second archaeologist push the column."), /stays close beside them/);
  const DUZ = (olay, m = "He walks on.", ek = {}) => assert.equal(y(olay, m, ek), `${m} Rain falls. ${CEKIM}`, olay);
  for (const o of ["Adam köpeğin mama kabını görür.", "Adam deve kuşu yumurtasını taşır.", "Kasap kuzu etini keser.", "Çocuk tavuk çorbasını içer.", "Usta ata yadigârı saati kurar.", "Pilot kuş bakışı köye bakar.", "Çiftçi fare tuzağını kurar.", "Adam karga tulumba taşınır.", "Demirci at nalını döver.", "Çocuk köpek heykelinin yanında durur.", "Balıkçı kedi gibi sessizce yürür.", "Yunus sahile koşar.", "Kaptan Aslan dümeni çevirir.", "Adam atkısını çözüp atar.", "Terzi ipliği keser, iğneyi atılan kumaşa saplar.", "Elif fileden geçen topa bakar.", "Çoban oyuncak köpeği cebine koyar.", "Kadın kuş sesine uyanır.", "Çocuk at arabasına biner.", "Adam kendini ayırmaya çalışır."]) DUZ(o);
  assert.match(y("Genç adam ata doğru koşar.", "He runs."), /horse/);
  assert.match(y("Çoban deve kervanını bekler.", "He waits."), /camel/);
  DUZ("Adam köpeği okşar.", "He strokes the dog.");
  DUZ("Adam köpeği okşar.", "He strokes the wet animal.");
});

test("dişli, içinde durduğu saatle yazılır (199. deneme, saat nasıl çalışır)", () => {
  const y = (m, konu, ek = {}) => saatinIcinde(kare(m, ek), konu).sahneler[0].prompt;
  assert.equal(y("He peers at the frozen gears. Dust settles.", "saat nasıl çalışır"), "He peers at the frozen gears of the open table clock. Dust settles.");
  assert.equal(y("He turns the golden gears.", "saat ustası ve çırağı", { nesne: { ad: "the pocket watch" } }), "He turns the golden gears of the open pocket watch.");
  assert.equal(y("He climbs toward the mechanism.", "durmuş saat kulesini onaran usta", { nesne: { ad: "the pocket watch" } }), "He climbs toward the mechanism of the tower clock.");
  for (const [m, k] of [["He peers at the gears of the old clock.", "saat nasıl çalışır"], ["He turns the gears of the mill.", "değirmenci"], ["He oils the frozen gears.", "saat üçte buluşan çiftçiler"], ["He looks at the wall.", "saatçi"], ["He oils the rusty gears.", "bisiklet nasıl çalışır"]]) assert.equal(y(m, k), m);
});

test("kapalı göz bir yere bakmaz, gözün o anki hâli tarife yazılmaz (194. deneme, Diyojen)", () => {
  const Y = "A thin man in his 60s, a single worn brown cloth around his body with a deep saffron wool texture; weathered skin, eyes closed in peace";
  const p = kapaliGoz({ karakter: Y, sahneler: [{ prompt: "He lies on the stone with his eyes tightly shut. His face remains serene, eyes fixed on the unseen warmth above. His eyes open slowly. His face softens, eyes fixed on the sky." }] }, "Diyojen güneşleniyor");
  assert.equal(p.karakter, "A thin man in his 60s, a single worn brown cloth around his body with a deep saffron wool texture; weathered skin");
  assert.equal(p.sahneler[0].prompt, "He lies on the stone with his eyes tightly shut. His face remains serene. His eyes open slowly. His face softens, eyes fixed on the sky.");
  assert.equal(tekRenkGiysi(p).karakter, "A thin man in his 60s, a single worn brown cloth around his body; weathered skin");
  assert.equal(tekRenkGiysi({ karakter: "A man, brown coat with a thick wool texture" }).karakter, "A man, brown coat with a thick wool texture");
  assert.match(kapaliGoz({ karakter: Y, sahneler: [{ prompt: "He walks." }] }, "Kör müzisyen piyano çalıyor").karakter, /eyes closed in peace$/);
  const iki = { karakter: "A man, short hair", ikinci: { ad: "the nurse", tarif: "a woman, blue eyes" }, sahneler: [{ prompt: "He sleeps with his eyes closed. The nurse leans over him, eyes fixed on the clock." }] };
  assert.equal(kapaliGoz(iki, "hemşire").sahneler[0].prompt, iki.sahneler[0].prompt);
});

test("askerleriyle gelen komutanın askerleri karededir, geri çekilen kişi yüz çekiminin dışında kalmaz (194. deneme)", () => {
  const FATIH = { ad: "the conqueror", tarif: "a young man, bronze breastplate" }, F = (olay, prompt, ek = {}) => ({ karakter: "A thin man in his 60s, gray beard", ikinci: FATIH, sahneler: [{ olay, prompt }], ...ek });
  const g = (olay, prompt, ek) => kalabalikGelir(F(olay, prompt, ek)).sahneler[0].prompt;
  assert.equal(g("Büyük İskender, kalabalık asker ordusuyla yaklaşır.", "The conqueror walks toward him. Dust rises. Waist-up medium shot, eye-level."),
    "The conqueror walks toward him. Behind the conqueror, several rows of soldiers, dressed for the same era, follow close together. Dust rises. Medium wide shot, eye-level, gentle push-in, him in the foreground, the conqueror and the soldiers behind, all whole in the frame.");
  assert.match(g("Komutan askerleriyle tepede durur.", "He stands on the hill. Waist-up medium shot, eye-level.", { ikinci: null }), /Behind him, several rows of soldiers, dressed for the same era, stand close together\. Medium wide shot, eye-level, gentle push-in, him in front and the soldiers behind/);
  for (const o of ["Çocuk oyuncak askerleriyle oynar.", "Komutan askerleriyle görünmez.", "Adam işçilere bakar.", "Usta ustalığıyla övünür."]) assert.equal(g(o, "He sits on the floor. Dust rises.", { ikinci: null }), "He sits on the floor. Dust rises.", o);
  assert.equal(g("Komutan askerleriyle yaklaşır.", "He walks with his soldiers. Dust rises."), "He walks with his soldiers. Dust rises.");
  const y = (m) => oburuGorunur(F("", m)).sahneler[0].prompt;
  assert.equal(y("He lifts his head as the conqueror takes a single step back. Close-up shot, eye-level."), "He lifts his head as the conqueror takes a single step back. Medium wide shot, eye-level, gentle push-in, him and the conqueror both whole in the frame.");
  for (const m of ["He takes a step back from the conqueror. Close-up shot, eye-level.", "The conqueror looks at him. Close-up shot, eye-level."]) assert.equal(y(m), m);
  const a = (m, ek) => isiyleAnilan(F("", m, ek)).sahneler[0].prompt;
  assert.equal(a("The conqueror walks toward the philosopher, his sandals clicking."), "The conqueror walks toward him, his sandals clicking.");
  assert.equal(a("The conqueror walks toward the philosopher.", { ucuncu: { ad: "the philosopher", tarif: "an old man" } }), "The conqueror walks toward the philosopher.");
  assert.equal(a("He walks toward the philosopher."), "He walks toward the philosopher.");
});

test("yerinden kıpırdamayan adama 'neden durmadı' diye sorulmaz (194. deneme)", () => {
  const h = (olay) => durmayanSoru({ sahneler: [{ olay: "x", seslendirme: "Diyojen neden durmadı?" }, { olay, seslendirme: "y" }] }).sahneler[0].seslendirme;
  assert.equal(h("Diyojen, yerinden hiç kıpırdamadan başını kaldırır."), "Diyojen neden yerinden bile kalkmadı?");
  assert.equal(h("Diyojen koşar."), "Diyojen neden durmadı?");
  const tren = { sahneler: [{ olay: "Tren geçer.", seslendirme: "Tren neden durmadı?" }, { olay: "Adam yerinden kıpırdamadan yatar.", seslendirme: "y" }] };
  assert.equal(durmayanSoru(tren), tren);
});

test("ondalık sayı cümleyi bölmez: 1.78 m tam sayı olur, diyafram ve kadraj oranı düşer, tarih ve binlik bozulmaz", () => {
  for (const [a, b] of [
    ["a heavy iron gate, about 1.78 m tall, stands shut.", "a heavy iron gate, about 178 cm tall, stands shut."], ["a 1.5-meter plank", "a 150-cm plank"], ["a 1.9-metre-tall man", "a 190-cm-tall man"], ["Close-up shot, 85mm lens at f/1.8, soft light.", "Close-up shot, 85mm lens, soft light."],
    ["wide frame, 2.39:1 aspect ratio, dusk", "wide frame, dusk"], ["about 1.200 people", "about 1200 people"], ["a 2.5 ton stone", "a 3 ton stone"], ["a 0.3 inch needle", "a 1 inch needle"],
    ["He turns 35 in 1953. The clock shows 12.", "He turns 35 in 1953. The clock shows 12."], ["35mm film grain, 24 frames.", "35mm film grain, 24 frames."], ["He arrives at 09.30.", "He arrives at 09:30."], ["The clock shows 9.05.", "The clock shows 9:05."], ["The T4 bus stops at 2.50 meters.", "The T4 bus stops at 250 cm."],
  ]) assert.equal(ondaliksiz(a), b);
  const p = cumleliYaz(film("He pushes the gate, 1.78 m tall. The hinge breaks.", { dunya: "A yard with a wall 2.4 m high", ikinci: { ad: "the guard", tarif: "a man 1.9 m tall" } }));
  assert.equal(m(p), "He pushes the gate, 178 cm tall. The hinge breaks.");
  assert.equal(p.dunya, "A yard with a wall 240 cm high");
  assert.equal(p.ikinci.tarif, "a man 190 cm tall");
});

test("tarifin türü ilk virgülden sonra da okunur; giysisi olmayan hayvana 'no clothing' yazılmaz (185. deneme)", () => {
  assert.match(turu("A small, curly, dirty brown dog with short legs"), /dog/);
  assert.equal(turu("A tall, thin woman in her 60s, wearing a man's coat"), "A tall, thin woman");
  assert.doesNotMatch(turu("A tall man with a small dog"), /dog/);
  assert.doesNotMatch(turu("A farmer wearing a wool hat, a donkey beside him"), /donkey/);
  // Kıvırcık köpeğin filmine ikinci bir köpek eklenmez.
  const kopek = { karakter: "A small, curly, dirty brown dog with short legs", dunya: "A post office", ikinci: null, nesne: null, sahneler: [{ olay: "Köpek posta çuvallarının üstünde uyur.", prompt: "It sleeps on the mail sacks. Medium shot.", yer: "" }] };
  assert.deepEqual(olaydakiHayvan(kopek, "Postanede yaşayan köpek"), kopek);
  const k = (t) => giysiYokSoz({ karakter: t }).karakter;
  assert.equal(k("A brown dog; it wears no clothing, only a thin collar with metal tags."), "A brown dog; it wears a thin collar with metal tags.");
  assert.equal(k("A grey seal, smooth skin, wearing no clothes."), "A grey seal, smooth skin.");
  assert.equal(k("A man with no hat, wearing a brown coat."), "A man with no hat, wearing a brown coat.");
});

test("olay büyük bir akvaryumun içindeyse yer balıkçının evi değildir; yazarın kendi yeri ve benzetme kalır (186. deneme)", () => {
  const EV = "Inside the small round cottage, wooden walls", F = (olaylar, yer = EV, dunya = "Interior of a rustic coastal cottage") => ({ karakter: "A plump grey seal", dunya, sahneler: olaylar.map((olay) => ({ olay, prompt: "It swims slowly.", yer })) });
  const y = (...a) => olayinYeri(F(...a)).sahneler.map((x) => x.yer);
  const fok = y(["Balıkçı küvetteki yavruya balık uzatır.", "Hoover, büyük bir akvaryumun içinde süzülür.", "Hoover, akvaryumun camına burnunu dayar."]);
  assert.equal(fok[0], EV);
  for (const x of fok.slice(1)) { assert.match(x, /^Elsewhere, inside a large public aquarium, /); assert.ok(OLAY_YERI_YAZILI.test(x)); }
  assert.match(y(["Dede hastanede yatar."], "")[0], /^Elsewhere, inside a quiet hospital room/);
  assert.match(y(["Çocuk mağaranın içinde ateş yakar."], "", "A snowy mountain village")[0], /rocky cave/);
  for (const [o, yer, d] of [["Kız küçük akvaryumdaki balığı besler."], ["Dede hastaneden döner."], ["Dede hastanenin önünde durur."], ["Kız müzedeki tabloyu düşünür."], ["Çocuk oyuncak ahırda oynar."], ["Öğretmen sınıfta durur.", "", "Interior of a village school"], ["Köpek postanede uyur.", "", "Interior of an 1890s post office"], ["Kadın kütüphanesini toplar."]]) {
    const f = F([o], yer, d);
    assert.equal(olayinYeri(f), f, o);
  }
  const kendi = F(["Dede hastanede yatar.", "Dede eve döner."]);
  kendi.sahneler[0].yer = "Inside a white tent"; // yazar bu sahneye ayrı bir yer düşünmüş
  assert.equal(olayinYeri(kendi), kendi);
});

test("bacakları olmayan yürümez, görmeyen bakmaz, duymayan duymaz; başkasının işi ve iyileşme konusu kalır (188. deneme)", () => {
  const JACK = "İki bacağını kaybeden demiryolu işaretçisi babuna makas kollarını öğretiyor", e = (konu, olay, ad = "") => engelineAykiri(konu, [olay], ad);
  assert.match(e(JACK, "James Wide, iki bacağı olmayan tekerlekli bir arabayı zorlukla ileriye doğru iter.", "İşaretçi James Wide ve babun Jack").dogrusu, /oturur/);
  assert.equal(e(JACK, "Babun Jack, James Wide'ın yanında raylı arabayı iterek ilerler.", "İşaretçi James Wide ve babun Jack"), null);
  for (const [k, o, ad] of [["Kör müzisyen piyano çalıyor", "Kör müzisyen, salondaki kalabalığa bakar."], ["Sağır çocuk davul çalıyor", "Çocuk davulun sesini duyunca güler.", "Çocuk"], ["Tekerlekli sandalyedeki kız basketbol oynuyor", "Kız potaya doğru koşar.", "Genç kız Elif"], ["Tek kollu balıkçı ağ çekiyor", "Balıkçı iki eliyle ağa asılır.", "Balıkçı"]]) assert.ok(e(k, o, ad), o);
  for (const [k, o, ad] of [["Kör müzisyen piyano çalıyor", "Müzisyenin kızı ona bakar."], ["Kör bir adam denizi ilk kez görüyor", "Adam denize bakar.", "Kör adam"], ["Kör bıçak bileyen usta", "Usta bıçağa bakar.", "Usta"], ["Sağır çocuk davul çalıyor", "Sağır çocuk elini davula koyup titreşimi hisseder.", "Çocuk"], ["Tekerlekli sandalye yapan usta", "Usta atölyede yürür.", "Usta"], ["Protez bacaklı koşucu", "Koşucu pistte koşar.", "Koşucu"], ["Felçli adam ve köpeği", "Köpek koşar.", "Felçli adam ve köpek"], ["Kör kuyuya düşen çocuk", "Çocuk yukarı bakar.", "Çocuk"]]) assert.equal(e(k, o, ad), null, o);
  // Görmeyen adamdır, köpeği görür; "kör eder" ve "sağır olmadan" kişi anlatmaz (958 denetimi).
  for (const [k, o, ad] of [["Kör adamın köpeği yolu bulur", "Köpek yolu görür.", "Rehber köpek Karabaş"], ["Kör adamın köpeği yolu bulur", "Köpek yolu görür."], ["Kör kadının kızı resim yapıyor", "Kız annesine bakar.", "Küçük kız"], ["Sağır çocuğun annesi", "Anne sesi duyar.", "Anne"], ["Güneş gözlerini kör eder", "Adam göğe bakar.", "Adam"], ["Besteci sağır olmadan önce", "Besteci sesi duyar.", "Besteci"], ["Sağır edici patlama", "İşçi patlamayı duyar.", "İşçi"]]) assert.equal(e(k, o, ad), null, `${k}: ${o}`);
  for (const [k, o, ad] of [["Kör adamın köpeği yolu bulur", "Adam yola bakar.", "Kör adam"], ["Kör kadın resim yapıyor", "Kadın resme bakar."]]) assert.ok(e(k, o, ad), o);
});

test("geniş çekim karede kim varsa onu adıyla ister: babunun sahnesinde yüz ve iki el istenmez (188. deneme)", () => {
  const K = " Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame.", son = (t, yan, onu = "him") => kimlerKadrajda(t + K, onu, yan).match(/push-in, (.*)\.$/)[1], AYNI = "the whole face and both hands in the frame";
  const BABUN = { ad: "baboon", insan: false }, TORUN = { ad: "grandson", insan: true }, KOPEK = { ad: "dog", insan: false };
  assert.equal(son("The baboon pushes the low wooden trolley, its fur rippling.", [BABUN]), "the baboon whole in the frame");
  assert.equal(son("He pulls a sack over the chest. The dog shivers beside him.", [KOPEK]), "him and the dog both whole in the frame");
  assert.equal(son("She hands the bread to the grandson.", [TORUN], "her"), "her and the grandson both whole in the frame");
  assert.equal(son("The grandson stands beside him, looking down.", [TORUN]), "him and the grandson both whole in the frame");
  assert.equal(son("He pulls the grandson and the dog into the boat.", [TORUN, KOPEK]), "all of them whole in the frame");
  assert.equal(son("The dog climbs the steps. The grandson watches from a step above.", [TORUN, KOPEK]), "the dog and the grandson both whole in the frame");
  assert.equal(son("The seal presses its nose against the glass. The grandson stands nearby.", [TORUN], ""), "it and the grandson both whole in the frame");
  // İşi yapan öteki kişiyse en azından o bütün görünür: "yüz ve iki el" kimin olduğu belli değildi (215. deneme).
  assert.equal(son("The grandson huddles on the granite. He looks toward the boat.", [TORUN]), "the grandson whole in the frame");
  // Beden suyun içinde ya da öteki kareye sığmayacak kadar büyükse söz değişmez.
  for (const [t, y] of [["He stands waist-deep in the water beside the dog.", [KOPEK]], ["He faces the dragon.", [{ ad: "dragon", insan: false }]], ["He faces the snake.", [{ ad: "snake", insan: false, dev: true }]], ["He looks at the distant dog.", [KOPEK]], ["He walks.", []]]) assert.equal(son(t, y), AYNI, t);
  // Kahraman "the elderly man" diye anılınca ve kamera kimseyi söylemeyince de aynı kural geçerlidir.
  assert.equal(son("The elderly man lunges forward. The dog slips on the stones.", [KOPEK]), "him and the dog both whole in the frame");
  assert.equal(kimlerKadrajda("He runs toward the dog. Medium wide tracking shot from the side, moving beside him at running speed, eye-level.", "him", [KOPEK]), "He runs toward the dog. Medium wide tracking shot from the side, moving beside him at running speed, eye-level, him and the dog both whole in the frame.");
  for (const x of ["He climbs the stairs. The shadow of the dog falls on the wall. Medium wide shot, eye-level.", "He waits for the dog. Medium wide shot, eye-level, the dog large in the foreground and him behind it."]) assert.equal(kimlerKadrajda(x, "him", [KOPEK]), x);
  assert.equal(m(deriToynak(film("The cloth bunches against the dark brown leather of the horse's hoof. The leather of the saddle creaks."))), "The cloth bunches against the horse's hoof. The leather of the saddle creaks.");
  const yakin = "He hugs the dog. Close-up shot, eye-level, the whole face and both hands in the frame.";
  assert.equal(kimlerKadrajda(yakin, "him", [KOPEK]), yakin);
});

test("karede olan iş soru yapılmaz, süren iş bitmiş gibi anlatılmaz (187. deneme)", () => {
  const o = (seslendirme, olay) => olaniSoran({ sahneler: [{ olay, seslendirme }] }).sahneler[0].seslendirme;
  assert.equal(o("Buharlı gemi görünce yanına yüzüp gövdesine sürtünür müydü?", "Yunus metal gövdeye yumuşakça sürtünür ve ilerler."), "Buharlı gemi görünce yanına yüzüp gövdesine sürtünürdü!");
  assert.equal(o("Babun kolu çekiyor muydu?", "Babun kolu çeker."), "Babun kolu çekiyordu!");
  assert.equal(o("Kapı sonunda açıldı mı?", "Kapı ağır ağır açılır."), "Kapı sonunda açıldı!");
  assert.equal(o("Köpek onu tanımış mıydı?", "Köpek onu tanıyıp koşar."), "Köpek onu tanımıştı!");
  // Cevabı karede olmayan, olumsuz ya da soru sözü taşıyan cümle soru kalır.
  for (const [s, ol] of [["Kaptan gemiyi terk etti mi?", "Kaptan gemiyi terk etmez."], ["Onu kurtarabilecek miydi?", "Adam onu kurtarmaya çalışır."], ["Kedi düşecek mi?", "Kedi düşmek üzere sallanır."], ["Peki çocuk kurtuldu mu?", "Çocuk kurtulur."], ["Yunus neden gemiye sürtünüyordu?", "Yunus gemiye sürtünür."], ["Adam bunu biliyor muydu?", "Adam bakar."]]) assert.equal(o(s, ol), s);
  // Olay işin olmadığını söylüyorsa soru söze dönmez, tersini söylerdi (960 denetimi).
  for (const [s, ol] of [["Köpek sahibini bulur mu?", "Köpek sahibini bulamaz ve kapıda bekler."], ["Köpek sahibini bulur mu?", "Köpek sahibini bulamadan uyur."], ["Kapı açılır mı?", "Kapı bir türlü açılmaz."], ["Kadın gemiye yetişir mi?", "Kadın gemiye yetişemez."]]) assert.equal(o(s, ol), s, s);
  const g = (t) => sureliGecmis({ sahneler: [{ seslendirme: t }] }).sahneler[0].seslendirme;
  assert.equal(g("Hükümet onu yirmi yıldan uzun süredir özel kuralla korudu."), "Hükümet onu yirmi yıldan uzun süre özel kuralla korudu.");
  assert.equal(g("Yaşlı adam yıllardır kapıyı bekledi!"), "Yaşlı adam yıllarca kapıyı bekledi!");
  for (const t of ["Üç yıldır eve dönmedi.", "Yıllardır beklediği gemi geldi!", "Anne kedi üç gündür pencerede bekliyordu.", "Kırk yıldır bekleyen saat çaldı!", "Yıllardır kayıptı.", "On yıldır kapalı kapı açıldı!", "Kırk yıldır susan çan çaldı!", "Yıllardır küs kardeşler barıştı!"]) assert.equal(g(t), t);
});

test("hayvan adına benzeyen söz hayvan çizdirmez (187. deneme)", () => {
  const y = (olay) => olaydakiHayvan({ karakter: ADAM, sahneler: [{ olay, prompt: "He stands still, eyes on it. The light is soft." }] }).sahneler[0].prompt;
  for (const x of ["Gemi sakin koyun ağzında durur.", "Balıkçı, koyun içinde ağ atar.", "Adam ıssız koyun kumsalında yürür.", "Tekne koyuna demir atar.", "Yunus koyun sığ sularında yüzer.", "Dağcı çadırı kurdu.", "Avcı tuzağı kurdu ve bekledi.", "Adam ağaç kurdu yemiş tahtayı söker.",
    "Kız teleskopla ayı gösterir.", "Çocuk pencereden ayı izler.", "Adam bir ayı aşkın süre bekler.", "Çocuk horoz şekeri yer.", "Yolcu keçi yolunda yürür.", "Kadın kuzu kulağı toplar.", "Kız tavuk suyunu içer.", "Usta tavşan kanı çay doldurur.", "Adam kaplan desenli kumaşı keser.", "Pilot kuş uçuşu yolu çizer."]) assert.ok(!/whole body in the frame/.test(y(x)), x);
  for (const [x, ad] of [["Çoban koyunu kucağına alır.", "sheep"], ["Çoban sakin koyunu okşar.", "sheep"], ["Çoban koyuna doğru koşar.", "sheep"], ["Koyun kıyıda durur.", "sheep"], ["Kız kurdu görür.", "wolf"], ["Avcı kurdu izler.", "wolf"], ["Adam yaralı kurdu kurtarır.", "wolf"], ["Adam bir ayı görür.", "bear"], ["Köylü ayıyı görür.", "bear"], ["Çocuk kediyi izler.", "cat"], ["Horoz ibiğini sallar.", "rooster"], ["Kadın atı yemler.", "horse"]]) assert.match(y(x), new RegExp(`${ad}.*whole body in the frame`), x);
  const ordek = { karakter: "A woolly sheep with cream wool", sahneler: [{ olay: "Koyun ördekle birlikte sepette durur.", prompt: "The sheep stands in the basket. Its wool ripples." }] };
  assert.match(olaydakiHayvan(ordek).sahneler[0].prompt, /duck.* stays close beside it, its whole body/);
});

test("yunusun beli yoktur; filmin hayvanı insanla geçen sahnede de görünür; içeri giren dışarı çıkmaz (187 ve 189. deneme)", () => {
  const YUNUS = "A large pale grey dolphin with a blunt, rounded head", MEMUR = { ad: "the government official", tarif: "a middle-aged man in a dark navy waistcoat" };
  const su = (prompt, karakter = YUNUS) => suCanlisi({ karakter, sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(su("Waist-deep in the water, it swims upward from the depths. The water stays around its waist and hides its legs. Bubbles trail behind."), "The dolphin swims upward from the depths. Bubbles trail behind.");
  assert.equal(su("Waist-deep in the water, it turns its head."), "In the water, the dolphin turns its head.");
  const adam = "Waist-deep in the water, he pushes the boat. The water stays around his waist and hides his legs.";
  assert.equal(su(adam, ADAM), adam);
  assert.equal(su("Waist-deep in the water, the fisherman strokes the dolphin."), "Waist-deep in the water, the fisherman strokes the dolphin.");
  const h = (olay, prompt, karakter = YUNUS, ikinci = MEMUR) => hayvanKahraman({ karakter, ikinci, sahneler: [{ olay, prompt: `${prompt} ${"Medium wide shot, eye-level, gentle push-in, the whole head and body in the frame."}` }] }).sahneler[0].prompt;
  const OKUR = "The government official stands on the rocks, gripping the decree. His shoulders tense.";
  assert.equal(h("Yunus kayalıkların arasından ilerlerken görevliler belgeleri inceler.", OKUR), "The government official stands on the rocks, gripping the decree. The dolphin swims past in the water right behind him, its head and back clear above the surface. His shoulders tense. Medium wide shot, eye-level, gentle push-in, him and the dolphin both clearly in the frame.");
  assert.match(h("Köpek uyurken memur kapıyı açar.", OKUR, "A small brown dog with floppy ears"), /The dog lies asleep right beside him, its whole body in the frame\./);
  assert.match(h("Memur köpeği kucağına alır.", OKUR, "A small brown dog with floppy ears"), /The dog lies calmly in his arms, its whole body in the frame\./);
  assert.match(h("Memur ata biner ve uzaklaşır.", OKUR, "A strong horse with a chestnut brown coat"), /The horse carries him on its back, its whole body in the frame\./);
  assert.match(h("Memur köpeği pencereden izler.", OKUR, "A small brown dog with floppy ears"), /The dog is in plain sight just outside the window/);
  const e = (olay, prompt = "He smiles warmly. The light is soft.") => olaydakiHayvan({ karakter: ADAM, sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  assert.match(e("Adam kediyi kucağına alır."), /cat .*, lies calmly in his arms, its whole body in the frame\./);
  assert.match(e("Adam kediyi pencereden izler."), /cat .*, is in plain sight just outside the window/);
  assert.match(e("Adam atın üstüne biner."), /horse/);
  // Aranan hayvan, hayvanı olayda anılmayan ya da zaten yazılmış sahne ve insan kahraman değişmez.
  for (const [olay, prompt, k] of [["Görevliler kayıp yunusu arar.", OKUR, YUNUS], ["Görevliler belgeleri inceler.", OKUR, YUNUS], ["Yunus yüzerken memur bakar.", "The government official watches the dolphin.", YUNUS], ["Memur bakarken yunus yüzer.", OKUR, ADAM], ["Yunus sıçrar.", "It leaps out of the water. Its back shines.", YUNUS]]) assert.ok(h(olay, prompt, k).startsWith(prompt), olay);
  // Babun adamın yanında yürüyorsa adam da karededir (188. deneme); kapının yanındaki köpek kimseyi getirmez, zaten yazılmış kişi ikinci kez yazılmaz.
  const b = (olay, prompt, karakter = ADAM) => yanindakiKisi({ karakter, ikinci: { ad: "the baboon", tarif: "a large grey-brown baboon" }, sahneler: [{ olay, prompt: `${prompt} Medium wide shot, eye-level.` }] }).sahneler[0].prompt;
  assert.equal(b("Babun Jack, James Wide'ın yanında arabayı iter.", "The baboon pushes the trolley. Its eyes are alert."), "The baboon pushes the trolley. The man moves along right beside the baboon, his whole body in the frame. Its eyes are alert. Medium wide shot, eye-level, gentle push-in, him and the baboon both whole in the frame.");
  assert.match(b("Babun adamın yanında oturur.", "The baboon sits on the bench."), /The man is right beside the baboon, his whole body in the frame\./);
  for (const [o, m, k] of [["Babun adamın yanından kaçar.", "The baboon runs down the track.", ADAM], ["Babun kapının yanında durur.", "The baboon stands by the door.", ADAM], ["Babun adamın yanında durur.", "The baboon stands beside him.", ADAM], ["Babun adamın yanında durur.", "The baboon stands by the door.", "A large baboon"]]) assert.equal(b(o, m, k), `${m} Medium wide shot, eye-level.`);
  const g = (olay, prompt) => iceriGiren({ sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  assert.equal(g("Kedi eşikte durup içeriye doğru adımlarını atar.", "It moves from the dark interior toward the sunlit garden."), "It moves from the sunlit garden toward the dark interior.");
  assert.equal(g("Çocuk dışarı fırlar.", "He runs from the snowy street into the kitchen."), "He runs from the kitchen into the snowy street.");
  for (const o of ["Kedi pencereden bakar.", "Kedi içeri girer, sonra dışarı çıkar.", "Kedi içeri girmeden durur.", "Işık içeri süzülür, kedi yürür.", "Kedi içeri girmek için bekler."]) assert.equal(g(o, "It moves from the dark interior toward the sunlit garden."), "It moves from the dark interior toward the sunlit garden.");
});

test("elle tutulmayan şey ana eşya olmaz (194. deneme)", () => {
  const n = (ad) => elleTutulan({ nesne: { ad, tarif: "a dark shape" } }).nesne;
  for (const x of ["the long shadow", "the strange light", "the smell of bread", "the voice from the well", "the echo", "the reflection in the mirror"]) assert.equal(n(x), null, x);
  for (const x of ["the shadow puppet", "the traffic light", "the flashlight", "the voice recorder", "the wind chime", "the light bulb", "the music box", "the mirror", "the lantern light"]) assert.ok(n(x), x);
  assert.deepEqual(elleTutulan({ nesne: null }), { nesne: null });
});

test("tutulan elin sahibi yazılır: karanlıktan bedensiz el çıkmaz", () => {
  const p = (prompt, ikinci = { ad: "the son", tarif: "A young man in his 20s, messy dark hair" }) => sahipsizEl({ karakter: "A man in his late 50s, tall and lean", ikinci, sahneler: [{ olay: "Adam uzanan eli tutar.", prompt }] }).sahneler[0].prompt;
  assert.equal(p("He grabs the reaching hand with all his strength. The son grips his forearm tightly."), "He grabs the son's reaching hand with all his strength. The son grips his forearm tightly.");
  assert.equal(p("His gaze shifts to the outstretched hand below. The light is dim."), "His gaze shifts to the son's outstretched hand below. The son's face and shoulders are in plain sight behind that hand. The light is dim.");
  // Kendi eli, tırabzan, hayvanlı film ve tek kişilik film değişmez.
  for (const x of ["He reaches out with an outstretched hand.", "He grips the hand rail.", "His trembling hand holds the key.", "He places a hand on the wheel."]) assert.equal(p(x), x, x);
  assert.equal(p("He grabs the reaching hand.", { ad: "the dog", tarif: "A small brown dog" }), "He grabs the reaching hand.");
  assert.equal(p("He grabs the reaching hand.", null), "He grabs the reaching hand.");
});

test("göğe bakanın baktığı şey karede görünür", () => {
  const g = (olay, prompt, konu = "", karakter = "A man in his late 20s, athletic build") => gogeBakan({ karakter, sahneler: [{ olay, prompt }] }, konu).sahneler[0].prompt;
  const K = "Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame.";
  assert.equal(g("Çoban gökyüzünde asılı duran ışığa bakar.", `He stands on the hill, eyes fixed on the pale light in the sky. The soft light from the sky hits his face. ${K}`, "Kuyruklu yıldızı ilk gören çoban"),
    "He stands on the hill, eyes fixed on the comet, a soft round glow with one long faint tail, in the sky. The soft light from the sky hits his face. Medium wide low-angle shot from the side, the camera keeps the same distance from start to end, him in the lower corner with his face turned up, the comet with its long tail whole in the sky above him.");
  assert.match(g("Kız gökyüzüne bakıp balonu izler.", `The girl looks up. The red balloon drifts in the sky. ${K}`, "", "A girl around 8 years old, slim"), /her in the lower corner with her face turned up, the red balloon whole in the sky above her\.$/);
  // Gökte bakılan şey yazılı değilse, olay göğe bakmıyorsa ya da kamera zaten alttansa değişmez.
  for (const [o, m] of [["Çocuk gökyüzüne doğru bakar.", `He looks up at the blue sky. ${K}`], ["Adam kapıya bakar.", `The bright star shines in the sky. ${K}`], ["Adam gökyüzüne bakar.", "The bright star shines in the sky. Low-angle shot of him."], ["Adam gökyüzüne bakar.", `He walks on. The soft light from the sky hits his face. ${K}`]]) assert.equal(g(o, m), m, o);
});

test("suyun boyu olayın dediği yerdedir", () => {
  const g = (olay, prompt) => suyunBoyu({ karakter: "An elderly man in his 70s", sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  const D = "Waist-deep in the water, he hauls the box upward. The water stays around his waist and hides his legs. The rising water splashes against his chest and shoulders. He holds the box against his chest.";
  assert.equal(g("Su seviyesi hızla yükselip ayaklarına vururken, adam kutuyu çıkarır.", D), "Ankle-deep in the water, he hauls the box upward. The water reaches only his ankles, both legs are visible above it. The rising water splashes against his shins. He holds the box against his chest.");
  assert.match(g("Adam dizlerine kadar suyun içinde yürür.", D), /^Knee-deep in the water, .*reaches only his knees, .*splashes against his knees\./);
  for (const o of ["Adam beline kadar suyun içinde yürür.", "Su ayaklarına vurur, sonra göğsüne kadar yükselir.", "Köpek adamın ayaklarına kadar gelir.", "Adam suda ilerler.", ""]) assert.equal(g(o, D), D, o);
  assert.equal(g("Su ayaklarına vurur.", "He stands on the shore."), "He stands on the shore.");
});

test("elinde tuttuğu eşya ayrıca masada durmaz: dünyadaki yeri de düşer", () => {
  const f = (dunya, ...m) => eldekiDurmaz({ karakter: "A man in his early 40s", dunya, nesne: { ad: "the empty pea box", tarif: "a small cardboard box" }, sahneler: m.map((prompt) => ({ prompt })) });
  const D = "Interior of a dim radio studio, a heavy oak desk in the center. The empty pea box lies on the desk. The microphone stands on the left.", K = "Medium wide shot, eye-level.";
  const a = f(D, `He shakes the empty pea box in front of the microphone. The empty pea box sits on the oak desk. ${K}`, `He sets the empty pea box down on the desk. The empty pea box remains on the oak desk. ${K}`);
  assert.equal(a.dunya, "Interior of a dim radio studio, a heavy oak desk in the center. The microphone stands on the left.");
  assert.equal(a.sahneler[0].prompt, `He shakes the empty pea box in front of the microphone. ${K}`);
  assert.match(a.sahneler[1].prompt, /remains on the oak desk/);
  // Eline almadan önceki sahnede yeri yazılı kalır.
  const b = f("A dim studio with bare walls. The empty pea box lies on the left, the oak desk stands on the right.", `He looks at the empty pea box. ${K}`, `He holds the empty pea box. ${K}`);
  assert.equal(b.dunya, "A dim studio with bare walls. The oak desk stands on the right.");
  assert.equal(b.sahneler[0].prompt, `He looks at the empty pea box. The empty pea box lies on the left. ${K}`);
  // Eline hiç almıyorsa, kapağını tutuyorsa ya da eşya göğsündeyse değişmez.
  for (const m of ["He looks at the empty pea box.", "He lifts the empty pea box lid.", "He walks past the desk."]) assert.equal(f(D, `${m} ${K}`).dunya, D, m);
  const c = `He holds the empty pea box. The empty pea box rests against his chest. ${K}`;
  assert.equal(f(D, c).sahneler[0].prompt, c);
});

test("yerinde yapılan işin yürüyüş yönü olmaz", () => {
  const y = (olay, prompt) => yerindeYon({ karakter: "A man in his early 40s", sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  for (const olay of ["Adam kayığını iskeleye yanaştırır.", "Adam rampadan aşağı inmeye başlar.", "Adam çamurda dizlerinin üstünde sürünür.", "Adam yokuştan yuvarlanan fıçıyı tutar."]) assert.equal(y(olay, "He grips the rope, moving from left to right toward the well."), "He grips the rope, moving from left to right toward the well.", olay);
  assert.equal(y("Sanatçı ayakta durarak kutuyu sallıyor.", "He shakes the box in front of the microphone, moving from left to right toward the booth. The lamp glows."), "He shakes the box in front of the microphone. The lamp glows.");
  assert.equal(y("Kız pula sert bir taşla vurarak onu yerinden çıkarmaya çalışır.", "She strikes the scale with a stone, moving from right to left toward the dragon's side."), "She strikes the scale with a stone.");
  assert.equal(y("Kardeşi sepeti izler.", "The little brother watches the basket from right to left toward the rising balloon."), "The little brother watches the basket.");
  assert.equal(y("Adam eğilir.", "He leans forward toward the glass from right to left, holding a flashlight."), "He leans forward toward the glass, holding a flashlight.");
  assert.equal(y("Çocuk çömelir.", "He kneels from right to left toward the kite, his fingers trembling."), "He kneels beside the kite, his fingers trembling.");
  for (const [o, m] of [["Adam kapıya doğru yürürken kutuyu sallar.", "He shakes the box, moving from left to right toward the door."], ["Selim kenara çekilir.", "Selim steers the taxi, moving from right to left toward the curb."], ["Adam koşar.", "He runs from right to left toward the gate."], ["", "He shakes the box, moving from left to right toward the door."], ["Adam bıçağı iter.", "He kneels on the earth, pushing the knife into the gap from right to left."], ["Robot sandığa yaslanır.", "It leans against the frozen crate from right to left toward the ledge."]]) assert.equal(y(o, m), m, m);
  // Ağaca tırmanan yana gitmez (272. deneme); iskeleden uçurumun kenarına giden, tepeyi aşan yönünü korur.
  assert.equal(y("Gezgin ağaca tırmanır.", "He climbs the rough bark of the massive tree, hands gripping the ridges from right to left toward the high branches. Wide shot."), "He climbs the rough bark of the massive tree, hands gripping the ridges toward the high branches. Wide shot.");
  assert.equal(y("Çocuk halata tırmanır.", "He climbs the thick rope, moving from left to right. Wide shot."), "He climbs the thick rope. Wide shot.");
  for (const c of ["He climbs the wooden scaffolding of the winged machine from left to right toward the cliff edge.", "He climbs the grassy hill from right to left toward the old tree."]) assert.equal(y("Adam tırmanır.", c), c);
});

test("göğe bakan ve uzanan el kurallarının istisnaları", () => {
  const K = "Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame.";
  const g = (olay, prompt, konu = "") => gogeBakan({ karakter: "A woman in her 30s", sahneler: [{ olay, prompt }] }, konu).sahneler[0].prompt;
  // Havanın ışığı bakılan şey değildir; olay ışığı söylüyorsa ya da göze çarpıyorsa odur.
  for (const m of [`She looks up. A soft light fills the sky. ${K}`, `She looks up. The light stays the same under the grey sky. ${K}`, `She looks up. The pale light glows in the sky. ${K}`]) assert.equal(g("Kadın gökyüzüne bakar.", m), m);
  assert.match(g("Kadın gökyüzündeki ışığa bakar.", `She looks up. The pale light glows in the sky. ${K}`), /the pale light whole in the sky above her/);
  assert.match(g("Kadın gökyüzüne bakar.", `She looks up. A strange light hovers in the sky. ${K}`), /the strange light whole in the sky above her/);
  // Uçağı süren, içeriden bakan ve sepette duran değişmez.
  for (const [o, m] of [["Pilot gökyüzünde uçağı sürer, göstergeye bakar.", `She checks the dial. The plane crosses the sky. ${K}`], ["Kadın gökyüzüne bakar.", `Inside the cockpit, she looks at the sky. The plane tilts in the sky. ${K}`], ["Kadın gökyüzüne bakar.", `She steers the balloon. The balloon drifts in the sky. ${K}`]]) assert.equal(g(o, m), m, m);
  assert.match(g("Kadın gökyüzündeki kuyruklu yıldızı gösterir.", `She points up. The bright star shines in the sky. ${K}`, "kuyruklu yıldız"), /She points up\. The comet, a soft round glow/);
  const e = (prompt) => sahipsizEl({ karakter: "A woman in her 30s", ikinci: { ad: "the man", tarif: "A man in his 40s, tall" }, sahneler: [{ olay: "", prompt }] }).sahneler[0].prompt;
  for (const m of ["She holds a small hand mirror.", "She reaches for the small hand lamp.", "She walks toward the strong hand-carved door."]) assert.equal(e(m), m, m);
  assert.match(e("She grabs the outstretched hand and pulls."), /^She grabs the man's outstretched hand and pulls\. The man's face/);
});

test("uçan kuşun kanadında sargı kalmaz", () => {
  const u = (prompt, karakter = "A girl around 10 years old") => sargiliUcus({ karakter, ikinci: { ad: "the gull", tarif: "a full-grown gull with white feathers" }, sahneler: [{ olay: "", prompt }] }).sahneler[0].prompt;
  assert.equal(u("The gull rises upward, soaring toward the blue sea with the white bandage still visible on its wing. The light is bright."), "The gull rises upward, soaring toward the blue sea. The light is bright.");
  assert.equal(u("The gull spreads its wings wide. The white bandage is bright against its feathers. She smiles."), "The gull spreads its wings wide. She smiles.");
  for (const m of ["She wraps the white bandage around the gull's wing.", "She unwraps the bandage and the gull flies up.", "The bandage falls to the stones as the gull soars.", "The gull tries to spread its wings, the bandage tight on its wing."]) assert.equal(u(m), m, m);
  // 969 denetimi: uçan, sargılı kuşun kendisi değilse cümle bozulmaz.
  for (const m of ["She wraps the bandage around its wing. A flock of gulls fly above.", "The gull sits in the box with the bandage on its wing. She takes off her hat.", "The nurse with a bandage on her arm watches the gull fly.", "A flock of gulls flies above. The gull sits still, the bandage on its wing.", "The gull flies up. The bandage on her hand is white."]) assert.equal(u(m), m, m);
  assert.equal(u("The gull soars above the pier with a clean white bandage wrapped around its wing."), "The gull soars above the pier.");
  assert.equal(u("It lifts off from her palms, its bandaged wing steady. Its white bandage flutters."), "It lifts off from her palms, its healed wing steady.");
  const adam = "He flies the plane with a bandage on his hand.";
  assert.equal(sargiliUcus({ karakter: "A man in his 40s", sahneler: [{ olay: "", prompt: adam }] }).sahneler[0].prompt, adam);
});

test("sandalye yatmaz, durur; sandalyenin önüne konan ekmek yere değil küçük masaya konur (220. deneme)", () => {
  const d = (dunya) => dikDuran(film("She waits.", { dunya })).dunya;
  assert.equal(d("Interior of a rustic bakery. The empty chair lies on the left, the large oven stands on the right."), "Interior of a rustic bakery. The empty chair stands on the left, the large oven stands on the right.");
  assert.equal(d("A quiet square. The old wooden benches lie on the right."), "A quiet square. The old wooden benches stand on the right.");
  for (const x of ["A storm. The fallen tree lies on the left.", "The overturned table lies on the right.", "The stone street lies on the right.", "The dog lies on the left, near the chair.", "The book lies on the table.", "The broken chair lies in the corner."]) assert.equal(d(x), x, x);
  const K = "An elderly woman in her 70s, wearing a navy apron";
  const s = sandalyeMasasi({ karakter: K, dunya: "Interior of a bakery with wooden tables", sahneler: [{ olay: "Kadın hamur yoğurur.", prompt: "She kneads the dough." }, { olay: "Kadın ekmeği boş sandalyenin önüne bırakır.", prompt: "She carries one warm loaf toward the empty chair. Her gaze is heavy." }, { olay: "Kadın sandalyenin örtüsünü düzeltir.", prompt: "She smooths the lace on the empty chair. Her eyes are fixed on the bread, the loaf still warm." }] }).sahneler.map((x) => x.prompt);
  assert.equal(s[0], "She kneads the dough.");
  assert.equal(s[1], "She carries one warm loaf toward the empty chair. A small wooden table stands right in front of the empty chair, and the loaf is set down on it. Her gaze is heavy.");
  assert.equal(s[2], "She smooths the lace on the empty chair. The loaf rests on the small wooden table right in front of the empty chair. Her eyes are fixed on the bread, the loaf still warm.");
  for (const [olay, prompt] of [["Kadın ekmeği sandalyenin önündeki masaya koyar.", "She sets the loaf on the table in front of the empty chair."], ["Kedi sandalyenin önünde uyur.", "The cat sleeps in front of the chair."], ["Kadın sandalyeye oturur.", "She sits on the chair with a cup."]]) assert.equal(sandalyeMasasi({ karakter: K, dunya: "A room", sahneler: [{ olay, prompt }] }).sahneler[0].prompt, prompt, olay);
});

test("onarılan keman sonraki sahnede sağlamdır, çenenin altındadır, tezgâhta ikincisi yatmaz (221. deneme)", () => {
  const K = "A man in his late 60s, sturdy build", nesne = { ad: "the broken violin", tarif: "a dark mahogany wooden violin with a deep, jagged crack running across its curved body" };
  const p = { karakter: K, nesne, dunya: "Interior of a dim, dusty wooden attic, floorboards of dark oak. The broken violin lies on the wooden workbench on the left, the heavy oak desk stands on the right.", sahneler: [
    { olay: "Adam kemanın çatlak gövdesine tutkal sürüp parçaları birleştirir.", prompt: "He applies thin glue to the broken violin using a small brush." }, { olay: "Adam yayı tellere sürterek ilk sesi çıkarır.", prompt: "He pulls the bow across the strings near the bridge." }, { olay: "Adam kemanı omzuna yaslayıp ninniyi çalar.", prompt: "He plays a gentle lullaby, the broken violin tucked under his chin." }] };
  const q = eldekiKalkar(halDonen(calgiCenede(p)));
  assert.equal(q.nesne.ad, "the violin"); assert.doesNotMatch(q.nesne.tarif, /crack|broken/); assert.doesNotMatch(q.dunya, /violin/);
  assert.match(q.sahneler[0].prompt, /glue to the broken violin/); assert.equal(q.sahneler[1].prompt, "He pulls the bow across the strings of the violin tucked under his chin near the bridge."); assert.equal(q.sahneler[2].prompt, "He plays a gentle lullaby, the violin tucked under his chin.");
  // Yeniden kırılan, onarımı görünmeyen ya da başka çalgı olan film değişmez.
  const kirik = { ...p, sahneler: [p.sahneler[0], { olay: "Kemanın sapı kopar.", prompt: "The broken violin snaps." }] }; assert.equal(halDonen(kirik).nesne.ad, "the broken violin");
  assert.equal(halDonen({ ...p, sahneler: [{ olay: "Adam iki kardeşi birleştirir.", prompt: "He looks at the broken violin." }, p.sahneler[2]] }).nesne.ad, "the broken violin");
  for (const m of ["He draws the bow across the strings of the violin.", "He ties a bow on the box.", "The archer pulls the bow string."]) assert.equal(calgiCenede({ ...p, sahneler: [{ olay: "", prompt: m }] }).sahneler[0].prompt, m, m);
  assert.equal(calgiCenede({ ...p, nesne: { ad: "the old cello", tarif: "a cello" } }).sahneler[1].prompt, p.sahneler[1].prompt);
});

test("dizinde onarılan ağ dizlerinin üstündedir, tezgâhta ikincisi yatmaz (222. deneme)", () => {
  const p = { karakter: "A man in his late 30s, sturdy build", nesne: { ad: "the father's button", tarif: "a small round brass button" }, dunya: "Interior of a rustic wooden fishing shack, floor covered in dry sand. The torn net lies on the wooden workbench, the sea shows through the windows on the left.",
    sahneler: [{ olay: "Balıkçı dizlerine serilen yırtık ağı bir eliyle gerip düğüm atar.", prompt: "He pulls the torn net taut with one hand while threading a wooden shuttle through the loops with the other. The workbench sits in the center." }, { olay: "Balıkçı avucundaki düğmeye bakar.", prompt: "He holds the father's button in his open palm." }] };
  const q = eldekiKalkar(dizdekiEsya(p));
  assert.match(q.sahneler[0].prompt, /^He sits on a low stool, the torn net spread across his knees\. He pulls the torn net taut/); assert.doesNotMatch(q.dunya, /net/); assert.match(q.dunya, /sea shows through the windows/); assert.equal(q.sahneler[1].prompt, p.sahneler[1].prompt);
  // Ayakta duran, dizine kadar suda olan ya da dizi zaten yazılı kişi değişmez.
  for (const [olay, prompt] of [["Balıkçı dizine kadar suda ağı çeker.", "He pulls the torn net from the water."], ["Balıkçı ağı dizlerine serer.", "He spreads the net across his knees."], ["Dizlerine serilen ağı gerer.", "He stands and pulls the net taut."], ["Dizleri titreyen adam ağı tutar.", "He holds the net."]])
    assert.equal(dizdekiEsya({ ...p, sahneler: [{ olay, prompt }] }).sahneler[0].prompt, prompt, olay);
  assert.equal(dizdekiEsya({ ...p, sahneler: [{ olay: "Nine dizindeki kitabı açar.", prompt: "She opens the old book slowly." }] }).sahneler[0].prompt, "She sits on a low stool, the old book resting on her knees. She opens the old book slowly.");
  // Tezgâhta kalan, eline alınmayan eşya yerinde durur.
  assert.match(eldekiKalkar({ ...p, sahneler: [{ olay: "", prompt: "He looks at the torn net." }] }).dunya, /net lies on the wooden workbench/);
});

test("torununa bırakılan dümeni son sahnede torun tutar, zorla çevrilen dümen oyuncak gibi dönmez (210. deneme)", () => {
  const konu = "Kaptan geminin dümenini torununa bırakıyor", T = "Second character: the grandson, a young boy aged 7.";
  const p = { karakter: "An elderly man in his 70s", ikinci: { ad: "the grandson", tarif: "a young boy aged 7" }, nesne: { ad: "the wooden helm", tarif: "a massive circular dark oak wheel" }, dunya: "Interior of a rustic wooden ship cabin. The massive wooden helm stands on the right.",
    sahneler: [{ olay: "Kaptan dümeni çevirir.", prompt: "He turns the wooden helm with immense effort. The wooden helm sits center, the dark timber walls behind him." }, { olay: "Kaptan çocuğun yanına gelir.", prompt: "He walks toward the grandson." }, { olay: "Kaptan ellerini dümenden çeker.", prompt: "He pulls his hands away from the wooden helm and strokes the grandson's hair. His expression softens." }] };
  const q = devralanTutar(p, konu);
  assert.equal(q.sahneler[2].prompt, "He pulls his hands away from the wooden helm and strokes the grandson's hair. The grandson now grips the helm with both hands. His expression softens."); assert.equal(q.sahneler[1].prompt, p.sahneler[1].prompt);
  assert.match(devralanTutar({ ...p, nesne: { ad: "the silver pocket watch", tarif: "" }, sahneler: [p.sahneler[1], { olay: "", prompt: "He offers the silver pocket watch to the grandson." }] }, "Dede saatini torununa veriyor").sahneler[1].prompt, /The grandson now holds the watch in both hands\./);
  // Zaten tutuyorsa, devir yoksa, elde tutulmayan şey bırakılıyorsa ya da alan kişi yoksa dokunulmaz.
  for (const [x, k] of [[{ ...p, sahneler: [p.sahneler[1], { olay: "", prompt: "The grandson grips the wooden helm while he watches." }] }, konu], [p, "Kaptan dümenini onarıyor"], [{ ...p, nesne: { ad: "the old ship", tarif: "" } }, konu], [{ ...p, ikinci: null }, konu]]) assert.deepEqual(devralanTutar(x, k).sahneler, x.sahneler);
  assert.equal(ikiYerde(p).sahneler[0].prompt, "He turns the wooden helm with immense effort.");
  const h = { sahneler: [{ olay: "Kaptan dümeni büyük bir güçle ağır ağır döndürür.", seslendirme: "Kaptan devasa dümeni sanki bir çocuk oyuncağıymış gibi çeviriyordu!" }, { olay: "Çocuk gülümser.", seslendirme: "Dümen oyuncak gibi dönüyordu." }] };
  assert.deepEqual(kolayDegil(h).sahneler.map((x) => x.seslendirme), ["Kaptan devasa dümeni var gücüyle çeviriyordu!", "Dümen oyuncak gibi dönüyordu."]);
});

test("kahramanın tarifine yazılan ikinci canlı kendi alanına geçer, filmde iki ayrı köpek olmaz (211. deneme)", () => {
  const p = { karakter: "A man in his late 60s, lean, wearing a long charcoal wool coat; a single mustard yellow scarf wrapped around his neck. A scruffy street dog with coarse tan fur, four sturdy legs, and a bushy tail.", ikinci: null,
    sahneler: [{ prompt: "He swings the flashlight, searching for a moving shadow." }, { prompt: "The light hits the collar on the dog's neck." }] };
  const q = ayriCanli(p);
  assert.equal(q.karakter, "A man in his late 60s, lean, wearing a long charcoal wool coat; a single mustard yellow scarf wrapped around his neck.");
  assert.deepEqual(q.ikinci, { ad: "the dog", tarif: "A scruffy street dog with coarse tan fur, four sturdy legs, and a bushy tail" });
  const r = ayriCanli({ ...p, karakter: "An old woman with silver hair, wearing a brown shawl. A small ginger cat with green eyes and white paws. It wears a thin red collar.", sahneler: [{ prompt: "She strokes the cat." }] });
  assert.deepEqual([r.karakter, r.ikinci.tarif], ["An old woman with silver hair, wearing a brown shawl.", "A small ginger cat with green eyes and white paws. It wears a thin red collar."]);
  // Giysi, eşya, heykel, aynı kişinin ikinci cümlesi ve hiçbir sahnede geçmeyen canlı taşınmaz; yan kişi zaten yazılıysa dokunulmaz.
  for (const x of [{ ...p, karakter: "A man in his 40s, wearing a wool coat. A wooden dog with a painted red nose hangs from his belt." }, { ...p, karakter: "A man in his 40s, wearing a wool coat. A man with calm grey eyes and a long scar." }, { ...p, karakter: "A man in his 40s, wearing a wool coat. A dog-eared notebook in a leather cover is tucked in his pocket." },
    { ...p, sahneler: [{ prompt: "He walks alone." }] }, { ...p, ikinci: { ad: "the boy", tarif: "a boy aged 8" } }, { ...p, karakter: "A scruffy street dog with coarse tan fur. It wears a red collar." }]) assert.deepEqual(ayriCanli(x), x);
});

test("halatla geçen kişi üst üste gerili iki yatay halattadır, iki eli üst halattadır, köyün olduğu yana gider; göğsüne bağlı çanta her sahnede üstündedir (223. deneme, çizim)", () => {
  const p = { karakter: "A man in his late 30s", nesne: { ad: "the medicine", tarif: "a small dark brown leather pouch, worn at the edges, strapped tightly to his chest." }, dunya: "A deep river canyon. The water lies on the left, the distant village stands on the right. A single thick broken bridge rope stretches across the gorge.",
    sahneler: [{ olay: "Postacı tek bir halata bacaklarını dolayarak ve elleriyle kavrayarak boşlukta ilerler.", prompt: "He hauls the broken bridge rope hand over hand, legs wrapped tightly around the thick fibers, moving from right to left toward the canyon edge. His face is strained." },
      { olay: "Halat ağırlıkla ortada çökerken postacı çantasını bastırır.", prompt: "He clutches the medicine against his chest. Microscopic salt spray clings to the pouch." }, { olay: "Eller onu güvenli yere çeker, postacı ilacı uzatır.", prompt: "The hands pull him onto the solid ground. He hands over the medicine." }] };
  const q = halattaAsili(p);
  assert.equal(q.sahneler[0].prompt, "He stops halfway across the canyon, both feet on the lower rope, both hands gripping the upper rope. Two thick hemp ropes are stretched level across the canyon, one above the other. The medicine hangs from a strap around his neck. His face is strained. Medium wide shot from the side, eye-level, both level ropes and his body whole in the frame.");
  assert.match(q.sahneler[1].prompt, /^He stops in the middle of the crossing, both feet on the lower rope, both hands gripping the upper rope\. Two thick hemp ropes [^.]+\. The medicine hangs from a strap around his neck\. Micro/); assert.equal(q.sahneler[2].prompt, p.sahneler[2].prompt); assert.doesNotMatch(q.dunya, /rope/); assert.match(q.dunya, /distant village stands on the right/);
  const b = bagliEsya(q);
  assert.match(b.sahneler[0].prompt, /hangs from a strap around his neck\. His face/); assert.equal(b.sahneler[2].prompt, p.sahneler[2].prompt); assert.equal(b.nesne.tarif, "a small dark brown leather pouch, worn at the edges.");
  assert.match(gozleGorulen(b).sahneler[1].prompt, /Fine water spray clings/);
  assert.equal(gozleGorulen({ dunya: "A frozen lake at dawn.", sahneler: [{ prompt: "The dog clings to the edge of the black hole." }] }).sahneler[0].prompt, "The dog clings to the edge of the hole of dark water.");
  assert.match(gozleGorulen({ dunya: "Deep space near a distant galaxy.", sahneler: [{ prompt: "The ship drifts toward the black hole." }] }).sahneler[0].prompt, /black hole/);
  assert.match(gozleGorulen({ dunya: "An old stone well in a village.", sahneler: [{ prompt: "The boy leans over the dark hole." }] }).sahneler[0].prompt, /deep dark opening/);
  assert.match(gozleGorulen({ dunya: "A wooden boat on the open sea.", sahneler: [{ prompt: "Microscopic salt spray clings to his beard." }] }).sahneler[0].prompt, /^Tiny salt spray/);
  // İpi çeken, tırmanan, kuyudan çıkaran kişi değişmez; kopuk ucu sarkan ip kopuktur.
  for (const [olay, prompt] of [["Balıkçı halatı var gücüyle çeker.", "He pulls the thick rope hand over hand."], ["Dağcı ipe asılarak yukarı tırmanır.", "He climbs the rope."], ["Adam kuyuya sarkan ipi çeker.", "He pulls the rope from the well."]]) { const x = { dunya: "A harbor. The broken rope hangs from the pole.", sahneler: [{ olay, prompt }] }; assert.deepEqual(halattaAsili(x), x); }
  const verilmeyen = { nesne: { ad: "the horn", tarif: "a curved bone horn, slung across his back" }, sahneler: [{ prompt: "He walks on. The wind rises." }] };
  assert.equal(bagliEsya(verilmeyen).sahneler[0].prompt, "He walks on. The horn is slung across his back. The wind rises."); assert.equal(bagliEsya(verilmeyen).nesne.tarif, verilmeyen.nesne.tarif);
});

// 224. deneme: göl buzunda kalan köpek. Kurtaran kuru ve yatar, köpek delikte görünür; buz balıkçısının yanındaki köpek delikte değildir.
test("buzdaki kurtarmada canlı deliktedir, kurtaran merdivende yatar, ikisi yandan görünür", () => {
  const kisi = "A man in his late 40s, rugged build, wearing a navy blue wool coat.", dunya = "The frozen lake surface with jagged white cracks spreading from a central hole of dark water.";
  const kur = (...x) => buzdaKalan({ karakter: kisi, dunya, sahneler: x.map((prompt) => ({ prompt })) }).sahneler.map((y) => y.prompt);
  const [a, b, c] = kur("Soaked and trembling, he crawls face-down along the ladder toward the hole of dark water. Eyes fixed on the distant dog. The hole of dark water sits in the center of the frame. Medium shot, eye-level.",
    "He reaches the end of the ladder and grips the dog's leather collar, pulling it toward the ice edge. The dog's fur ripples. Close-up of the face, eye-level.", "He pulls the wet dog onto the snowy shore. Medium shot, eye-level.");
  assert.match(a, /^He crawls face-down along the ladder[^.]*\. Just ahead of him the dog is in the hole of dark water, only its wet head and both front paws above the edge of the ice/);
  assert.doesNotMatch(a, /distant|center of the frame|Soaked/); assert.match(a, /from the side, low above the ice, gentle push-in, him and the dog both clearly in the frame\.$/);
  assert.match(b, /^Lying face-down on the ladder, he grips the dog's leather collar[^.]*\. The dog is halfway out of the hole/); assert.doesNotMatch(b, /ripples|Close-up/);
  assert.equal(c, "He pulls the wet dog onto the snowy shore. Medium shot, eye-level.");
  const g = ["He crawls to the hole in the ice with a rope. Medium shot.", "He grips the fawn's front legs and hauls it out of the hole in the ice. Medium shot."]; assert.match(kur(...g)[1], /both front legs on the ice/);
  for (const d of [["He pulls a fish out of the hole in the ice while the dog watches. Medium shot.", "He sits by the hole in the ice, the dog beside him. Medium shot."], ["He drills a round hole in the ice. Medium shot."]]) assert.deepEqual(kur(...d), d);
});

test("peşinden gelen sürü kahramanın arkasında ve kadrajdadır; kovalama, kahramanın onların peşinden gitmesi ve karede geçmeyen sürü değişmez", () => {
  const f = (olay, prompt, karakter = "An elderly man in his 70s, lean") => pesindekiSuru({ karakter, dunya: "Desert dunes.", sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  const deve = "He holds the lantern high. His shoulders relax as he sees the line of camels appearing from the haze. The camels walk in a single file, their ropes connected. Close-up shot, eye-level, the whole face in the frame.";
  const y = f("Fenerin ışığı vurunca, develer tek sıra halinde fenerin peşinden güvenle yürümeye başlar.", deve);
  assert.match(y, /as the line of camels appears from the haze\. The camels walk in a single file behind him, their ropes/);
  assert.match(y, /Medium wide shot from the front.*him in the foreground with his whole face, the camels in a line behind, all whole in the frame\.$/);
  assert.match(f("Koyunlar kızın ardından gelir.", "She plays the flute on the slope. Sheep graze. Close-up shot, eye-level.", "A girl of 10"), /Behind her, the sheep follow in a line\. Medium wide shot from the front/);
  for (const [olay, prompt] of [["Köpekler adamın peşinden koşar, onu yakalamaya çalışır.", "He runs. The dogs run fast. Close-up shot, eye-level."], ["Adam develerin peşinden yürür.", "He walks. The camels walk ahead of him. Close-up shot, eye-level."], ["Adam, develer geçince onların ardından yürür.", "He walks. The camels walk ahead of him. Close-up shot, eye-level."], ["Develer fenerin peşinden yürür.", "He lifts the lantern. Close-up shot, eye-level."], ["Develer uyur.", deve]]) assert.equal(f(olay, prompt), prompt, olay);
});

test("yol, vadi, kıyı yanda ayakta durmaz: yol uzanır, düzlük serilir; ev ve kapı durur", () => {
  const t = (dunya) => yolUzanir({ dunya, sahneler: [{ prompt: "He walks. Medium shot, eye-level." }] }).dunya;
  assert.equal(t("The horizon lies on the left, the caravan route stands on the right."), "The horizon lies on the left, the caravan route runs along the right.");
  assert.equal(t("The cabin stands on the left, the vast snowy valley stands on the right."), "The cabin stands on the left, the vast snowy valley lies on the right.");
  for (const x of ["The street lamp stands on the left.", "The beach hut stands on the right, the river boat stands on the left.", "The lake house stands on the right."]) assert.equal(t(x), x);
});

test("üstüne binilen eşya avuç içi kadar olmaz; onarılan eşya sonda tezgâhta kırık yatmaz, eksik parçası tamamdır (212. deneme)", () => {
  const nesne = { ad: "the wooden horse", tarif: "a palm-sized, hand-carved wooden horse with chipped edges and a missing hind leg; made of light pine wood." };
  const dunya = "Interior of a small workshop. The broken wooden horse lies on the workbench. The oak door stands on the right.";
  const sahneler = [{ prompt: "He carves a large piece of pine. Medium shot, eye-level." }, { prompt: "The little brother rides the wooden horse with new, sturdy legs, laughing. Medium shot, eye-level." }];
  const y = binilenEsya(sonundaSaglam({ nesne, dunya, sahneler }));
  assert.equal(y.dunya, "Interior of a small workshop. The oak door stands on the right.");
  assert.equal(y.nesne.tarif, "a child-sized, hand-carved wooden horse with chipped edges; made of light pine wood, large enough to sit on");
  assert.equal(y.sahneler[0].prompt, "He carves a large piece of pine. The broken wooden horse lies on the workbench, its hind leg missing. Medium shot, eye-level.");
  assert.equal(y.sahneler[1].prompt, sahneler[1].prompt);
  // Elde tutulan oyuncak avuç içi kadardır; onarılmayan eşya kırık kalır; kayık çocuk boyu olmaz.
  for (const p of [{ nesne, dunya, sahneler: [{ prompt: "He holds the wooden horse. Medium shot." }, { prompt: "She rides the grey mare past the wooden horse. Medium shot." }] }, { nesne: { ad: "the wooden boat", tarif: "a small wooden boat" }, dunya: "A lake.", sahneler: [{ prompt: "He climbs onto the wooden boat. Medium shot." }] }]) assert.deepEqual(binilenEsya(sonundaSaglam(p)), p);
});

test("kalabalığın uzanan eli yazılmaz: kapanışta veren ile alan kalır (223. çizim)", () => {
  const p = { karakter: "A man in his late 30s", nesne: { ad: "the medicine", tarif: "a small leather pouch" }, ikinci: { ad: "the sick child", tarif: "a pale 6-year-old boy" }, sahneler: [{ prompt: "He walks." }, { prompt: "The hands of the villagers reach out from the right, grasping his wrist. He hands over the medicine as he sees the sick child. The boy's face brightens. The stone ledge is felt under his hands." }] };
  assert.equal(kalabalikEli(p).sahneler[1].prompt, "He kneels on one knee right in front of the sick child and holds the medicine out with both hands. The sick child reaches for the medicine with both hands. The boy's face brightens.");
  assert.match(kalabalikEli({ ...p, ikinci: { ad: "the old woman", tarif: "a woman in her 70s" }, sahneler: [{ prompt: "The villagers' hands reach out. She gives the medicine to the old woman." }] }).sahneler[0].prompt, /^She stands right in front of the old woman/);
  // Yanında kimse yoksa, üçüncü kişi varsa ya da kahraman kalabalığın elini tutuyorsa dokunulmaz.
  for (const x of [{ ...p, ikinci: undefined }, { ...p, ucuncu: { ad: "the girl", tarif: "a girl" } }, { ...p, sahneler: [{ prompt: "He grips the hands of the villagers beside the sick child." }] }]) assert.deepEqual(kalabalikEli(x), x);
});

test("ağ iğnesiz, iki elle düğümlenir, ağ sonraki sahnede de dizdedir; eşyanın adı tek fener olmaz (222 ve 225. çizim)", () => {
  const p = { dunya: "A fishing shack.", sahneler: [{ prompt: "He sits on a low stool, the torn net spread across his knees. He threads a wooden shuttle through the loops. The shuttle glides." }, { olay: "Düğme ağdan düşer.", prompt: "He stops knotting as the button falls from the mesh." }, { olay: "Ayağa kalkar.", prompt: "He holds the net and smiles." }] };
  const q = dizindeKalir(agIgnesi(p));
  assert.match(q.sahneler[0].prompt, /knees\. He knots the loose twine of the torn net with both hands\.$/);
  assert.equal(q.sahneler[1].prompt, "He sits on the low stool with the torn net across his knees. He stops knotting as the button falls from the mesh."); assert.equal(q.sahneler[2].prompt, p.sahneler[2].prompt);
  const t = { dunya: "A weaving room.", sahneler: [{ prompt: "She throws the wooden shuttle across the loom, a net curtain behind her." }] };
  assert.equal(agIgnesi(t), t);
  assert.equal(agIgnesi({ ...p, nesne: { ad: "the wooden shuttle", tarif: "a dark oak shuttle" } }).nesne.ad, "the fishing net");
  const f = tekEsya({ nesne: { ad: "single lantern", tarif: "a heavy brass single lantern with an amber flame" }, dunya: "A desert.", sahneler: [{ prompt: "He lifts the single lantern." }] });
  assert.deepEqual([f.nesne.ad, f.nesne.tarif, f.sahneler[0].prompt], ["brass lantern", "a heavy brass lantern with an amber flame", "He lifts the brass lantern."]);
  const e = { nesne: { ad: "the lantern", tarif: "a single brass lantern" }, sahneler: [{ prompt: "He lifts the lantern." }] };
  assert.equal(tekEsya(e), e);
});

test("ana eşya görünmez yazılmaz: ince ip soluktur ama ışığı yakalar (214. deneme)", () => {
  const p = { nesne: { ad: "the thin monofilament line", tarif: "a thin translucent monofilament line, nearly invisible, coiled around a wrist" }, sahneler: [{ prompt: "He unties the line. The translucent line snaps." }] };
  const q = gorunenIp(p);
  assert.equal(q.nesne.tarif, "a thin pale monofilament line, catching the light, coiled around a wrist"); assert.equal(q.sahneler[0].prompt, "He unties the line. The pale line snaps.");
  for (const x of [{ nesne: { ad: "the glass marble", tarif: "a transparent marble" }, sahneler: [{ prompt: "He rolls it." }] }, { nesne: { ad: "the red thread", tarif: "a bright red thread" }, sahneler: [{ prompt: "She ties the red thread." }] }, { sahneler: [{ prompt: "He walks." }] }]) assert.equal(gorunenIp(x), x);
});

test("asansörde mahsur kalan iki kişi baştan birlikte görünür; dışarıdan gelen sonradan gelir (215. deneme)", async () => {
  const { kapaliKutu } = await import("../video/telegram/anlasilir.js");
  const film = (degisen = {}) => ({ karakter: "A woman in her late 20s, slender build, wearing a green blouse", ikinci: { ad: "the old man", tarif: "an elderly man in his 70s, thin white hair" }, dunya: "Interior of a cramped elevator, steel walls. The doors stand on the right.", sahneler: [
    { olay: "Kadın titreyen elleriyle paketi tutarak yere çöker.", prompt: "She sinks to the floor. Medium wide shot, eye-level, gentle push-in." },
    { olay: "Kadın yanındaki yaşlı adamın omzuna yaslanır.", prompt: "She leans against the old man's shoulder. Waist-up medium shot, eye-level." },
    { olay: "Kapı açılır, adam kadının elini tutar.", prompt: "The old man holds her hand. Medium shot." }], ...degisen });
  const konu = "Asansörde mahsur kalan iki yabancı", f = film(), y = kapaliKutu(f, konu);
  assert.match(y.sahneler[0].prompt, /^She sinks to the floor\. The old man stands against the back wall one step behind her, looking at her, quiet and still\. Medium wide shot/);
  assert.equal(y.sahneler[1].prompt, f.sahneler[1].prompt); assert.equal(y.sahneler[2].prompt, f.sahneler[2].prompt);
  for (const [p, k] of [[film({ dunya: "A quiet village square, stone fountain." }), konu], [film(), "Asansörde mahsur kalan kadın"], [film({ dunya: "Interior of a narrow elevator shaft." }), konu], [film({ ikinci: { ad: "the cat", tarif: "a small grey cat" } }), konu],
    [film({ sahneler: film().sahneler.map((x, i) => (i === 1 ? { ...x, olay: "Kapak açılır, yaşlı adam yukarıdan iner." } : x)) }), konu]]) assert.equal(kapaliKutu(p, k), p);
});

test("iki eli dolu kişi üçüncü elle başka şey kaldırmaz (216. deneme)", async () => {
  const { doluEl } = await import("../video/telegram/anlasilir.js"), yaz = (olay) => doluEl({ sahneler: [{ olay }] }).sahneler[0].olay;
  assert.equal(yaz("Haydutlar kılıçlarını çekmek üzereyken, samuray iki eliyle tuttuğu kılıçları kınından çıkarmadan aynayı havaya kaldırır."), "Haydutlar kılıçlarını çekmek üzereyken, samuray kılıçları kınından çıkarmadan aynayı havaya kaldırır.");
  for (const o of ["Adam iki eliyle tuttuğu aynayı havaya kaldırır.", "Kız iki eliyle tuttuğu mumu söndürmeden yürür.", "Paslı vanayı iki eliyle çevirmeye çalışır, vana dönmez."]) assert.equal(yaz(o), o);
  const bos = { sahneler: [{ olay: "Kedi uyur." }] }; assert.equal(doluEl(bos), bos); assert.equal(doluEl(undefined), undefined);
});

test("belindeki kılıç tarife girer, ötekinin zırhı malzeme değiştirmez, tepki veren grup karededir (216. deneme)", async () => {
  const { belindeki, giysiUyar, oburuGorunur, kimlerKadrajda } = await import("../video/telegram/anlasilir.js");
  const film = { karakter: "An elderly man in his 70s, wearing a navy kimono and straw sandals.", ikinci: { ad: "the bandits", tarif: "a group of muscular men in dark leather lacquered armor, wearing dark grey tunics" }, nesne: { ad: "the silver mirror", tarif: "a polished mirror" }, sahneler: [
    { olay: "Samuray yürür.", prompt: "He walks toward the path, holding the silver mirror. Medium wide shot, eye-level." },
    { olay: "Samuray aynayı kaldırır.", prompt: "He raises the silver mirror, keeping the swords sheathed at his waist. The bandits' heavy iron armor glints as they approach. Medium wide shot, eye-level." },
    { olay: "Haydutlar geri çekilir.", prompt: "He holds the mirror up. The bandits recoil, shielding their eyes. Waist-up medium shot, eye-level." }] };
  assert.equal(belindeki(film).karakter, "An elderly man in his 70s, wearing a navy kimono and straw sandals, with two sheathed swords at his waist.");
  const kilicli = { ...film, karakter: "A man with a long sword at his belt." }; assert.equal(belindeki(kilicli), kilicli);
  const kilicsiz = { ...film, sahneler: film.sahneler.slice(0, 1) }; assert.equal(belindeki(kilicsiz), kilicsiz);
  assert.match(giysiUyar(film).sahneler[1].prompt, /The bandits' armor glints/);
  const ayni = { ...film, sahneler: [{ olay: "", prompt: "The bandits' dark leather armor creaks. The bandits' grey tunics flap." }] }; assert.equal(giysiUyar(ayni).sahneler[0].prompt, ayni.sahneler[0].prompt);
  assert.match(oburuGorunur(film).sahneler[2].prompt, /Medium wide shot, eye-level, gentle push-in, all of them whole in the frame\.$/);
  const k = "Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame.";
  assert.match(kimlerKadrajda(`The old man reaches out and grasps the woman's trembling hand. Her expression shifts. ${k}`, "her", [{ ad: "the old man", insan: true }]), /her and the old man both whole in the frame\.$/);
  assert.match(kimlerKadrajda(`The neighbor boy runs toward the cake. He looks up. ${k}`, "her", [{ ad: "the neighbor boy", insan: true }]), /, the neighbor boy whole in the frame\.$/);
  assert.match(kimlerKadrajda(`The grandson wraps the turban. The boy's face rests against it. ${k}`, "him", [{ ad: "the grandson", insan: true }]), /, the grandson whole in the frame\.$/);
});

test("çarkın içinde yürüyen yerinde sayar: kamera yandan ve durur, çark bütün görünür (112. deneme)", async () => {
  const { carktaYuruyen } = await import("../video/telegram/anlasilir.js");
  const f = (prompt, dunya = "Interior of a stone mill. The dry waterwheel stands on the left, the door is on the right.") => ({ dunya, sahneler: [{ olay: "", prompt }] });
  const y = carktaYuruyen(f("He walks heavily inside the giant wooden wheel, his boots thudding. Light hits his shoulder. Three-quarter front tracking shot showing the whole face, moving back in front of him at walking speed, eye-level."));
  assert.equal(y.sahneler[0].prompt, "He walks heavily inside the giant wooden wheel, his boots thudding. Light hits his shoulder. Medium wide shot from the side, eye-level, the camera stays still, the giant wooden wheel and his body whole in the frame.");
  assert.match(y.dunya, /The dry waterwheel fills the middle of the room, the door is on the right/);
  for (const x of ["She walks past the old wheel. Medium shot, eye-level.", "He sits inside the Ferris wheel. Medium shot.", "He keeps both hands on the steering wheel. Medium shot."]) { const p = f(x); assert.equal(carktaYuruyen(p), p); }
});

test("lambadan çıkan ruh her karede aynı bedenle görünür, dumanda kaybolmaz; kaldırılan kişinin ayağı yerden kesilir (217. deneme)", async () => {
  const { lambaRuhu, yerindeYon } = await import("../video/telegram/anlasilir.js");
  const K = "Close-up shot, eye-level, gentle push-in, the whole face and both hands in the frame.";
  const p = { dunya: "A cave.", sahneler: [
    { olay: "Arkeolog lambaya taşla vurur.", prompt: `He strikes the magic lamp with a stone. ${K}` },
    { olay: "Arkeolog dumanın içinden çıkan devasa insan yüzüne doğru geri çekilir.", prompt: `He recoils from the pedestal. Thick blue smoke erupts from the lamp's spout. ${K}` },
    { olay: "Dumanın içinden çıkan devasa ruh arkeoloğu sarıp yükseltir.", prompt: `He stands enveloped by a colossal blue spirit, shoulders trembling. ${K}` }] };
  const y = lambaRuhu(p), [a, b, c] = y.sahneler.map((x) => x.prompt);
  assert.equal(a, p.sahneler[0].prompt); assert.equal(y.ikinci.ad, "the smoke spirit"); assert.match(y.ikinci.tarif, /smoky blue skin.*blue smoke trailing from the lamp/);
  assert.match(b, /^He recoils from the pedestal\. The smoke spirit rises from the lamp and looms over him.*him and the smoke spirit both whole in the frame\.$/);
  assert.match(c, /^He is lifted high, enveloped by the smoke spirit.*His boots are off the ground, held up by the smoke spirit's two large smoke hands\./);
  // Ruh olmayan duman ve iki kişisi dolu film değişmez.
  for (const olay of ["Dumanın içinden çıkan itfaiyeci çocuğu taşır.", "Dumanın içinden çıkan dev gemi yaklaşır.", "Lambanın yanında ruh gibi solgun bir kadın oturur.", "Şişeden çıkan mektubu okur."]) { const q = { dunya: "", sahneler: [{ olay, prompt: `He stands. ${K}` }] }; assert.equal(lambaRuhu(q), q, olay); }
  const iki = { ...p, ikinci: { ad: "the boy" }, ucuncu: { ad: "the dog" } }; assert.equal(lambaRuhu(iki), iki);
  const v = (prompt, olay = "Lambayı çıkarıp taşla vurur.") => yerindeYon({ sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  assert.equal(v("He strikes the lamp with a stone, moving from right to left toward the pedestal. Dust rises."), "He strikes the lamp with a stone. Dust rises.");
});

test("karede ikisi varken kadraj yalnız birini saymaz; varılacak yerde bekleyen varsa kamera koşanın yüzüne değil yanına geçer (119, 113. denemeler)", async () => {
  const { kimlerKadrajda } = await import("../video/telegram/anlasilir.js");
  const IKI = [{ ad: "master", insan: true }, { ad: "dog", insan: false }], ON = "Three-quarter front tracking shot showing the whole face, moving back in front of him at running speed, eye-level.";
  assert.match(kimlerKadrajda("The master watches from the edge. The dog is in plain sight in front of him. Medium wide shot from the side, eye-level, gentle push-in, him and the dog whole in the frame.", "him", IKI), /push-in, all of them whole in the frame\.$/);
  assert.match(kimlerKadrajda("He pats the dog. Medium wide shot from the side, eye-level, gentle push-in, him and the dog whole in the frame.", "him", IKI), /him and the dog whole in the frame\.$/);
  const K = [{ ad: "little brother", insan: true }];
  assert.match(kimlerKadrajda(`He rushes toward the hut. The little brother stands by the open door. ${ON}`, "him", K), /Medium wide tracking shot from the side, moving beside him at running speed, eye-level, both of them whole in the frame\.$/);
  for (const x of [`He runs along the street. The little brother runs beside him. ${ON}`, `He runs toward the market. ${ON}`]) assert.equal(kimlerKadrajda(x, "him", K), x);
});

test("iki komşu koşuyorsa ikisi de karededir; ayakla yapılan işte kadraj ayağı da alır; iki yan kişi yalnızsa ikisi adıyla sayılır (109, 121, 114. denemeler)", async () => {
  const { ikisiBirden, ayakGorunur, kimlerKadrajda } = await import("../video/telegram/anlasilir.js");
  const f = (olay, prompt, u = "the second neighbor") => ({ ikinci: { ad: "the first neighbor" }, ucuncu: { ad: u }, sahneler: [{ olay, prompt }] }), K = "Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame.";
  assert.equal(ikisiBirden(f("İki komşu hızla yanına koşar.", `The first neighbor runs toward him. He grabs the rope. ${K}`)).sahneler[0].prompt, `The first neighbor runs toward him. He grabs the rope. The second neighbor runs in right behind the first neighbor. ${K}`);
  for (const p of [f("Komşusu hızla yanına koşar.", `The first neighbor runs toward him. ${K}`), f("İki komşu gelir.", `The first neighbor and the second neighbor arrive. ${K}`), f("İki komşu gelir.", `The first neighbor arrives. ${K}`, "the dog"), f("İki komşu gelir.", `He waits alone. ${K}`)]) assert.equal(ikisiBirden(p).sahneler[0].prompt, p.sahneler[0].prompt);
  assert.match(ayakGorunur(`She stomps rhythmically into the sludge. ${K}`), /push-in, the whole body from head to feet in the frame\.$/);
  for (const x of [`She kneads the dough. ${K}`, `He steps toward the door. ${K}`]) assert.equal(ayakGorunur(x), x);
  const Y = [{ ad: "grandson", insan: true }, { ad: "dog", insan: false }];
  assert.match(kimlerKadrajda(`The grandson waits by the gate. The dog stands still. The boy's sweater catches the light. ${K}`, "him", Y), /the grandson and the dog both whole in the frame\.$/);
});

test("yüksekte duran kabinden kimse inmez; yürüyemeyen kişinin bacakları vardır, sandalyesi tekerleklidir, sözü aşağılamaz (218. deneme)", async () => {
  const { kabindenInen, sandalyeSozu, butunBeden } = await import("../video/telegram/anlasilir.js");
  const IN = "Adam, kabinin demir korkuluğuna tutunarak kadını kucağına alır ve aşağıdaki ışıklara doğru eğilir.";
  assert.equal(kabindenInen("dönme dolapta kalan çift", ["Adam kadına sarılır.", IN]), IN);
  for (const o of ["Görevli kolu çevirir, kabin yavaşça aşağı iner.", "Adam kadını kucağına alır, kapı açılır ve aşağı iner.", "Çocuk aşağıdaki kalabalığa el sallar.", "Kabin yere inince adam kadını kucağına alıp indirir."]) assert.equal(kabindenInen("dönme dolapta kalan çift", [o]), "", o);
  assert.equal(kabindenInen("yangında kalan kadın", ["İtfaiyeci kadını kucağına alıp aşağı indirir."]), "");
  for (const [t, y] of [["Çünkü adam kadının tekerlekli sandalyeye mahkum olduğunu biliyordu.", "Çünkü adam kadının yürüyemediğini biliyordu."], ["Tekerlekli sandalyeye bağımlı olan kız dans etti.", "Tekerlekli sandalye kullanan kız dans etti."], ["O, tekerlekli sandalyeye mahkumdu.", "O, yürüyemiyordu."], ["Kaza sonrası tekerlekli sandalyeye mahkum kaldı.", "Kaza sonrası yürüyemez oldu."], ["Tekerlekli sandalyeye balonlar bağlı.", "Tekerlekli sandalyeye balonlar bağlı."]])
    assert.equal(sandalyeSozu({ sahneler: [{ olay: "", seslendirme: t }] }).sahneler[0].seslendirme, y);
  const p = { nesne: { ad: "the folded chair", tarif: "a black aluminum folding chair" }, sahneler: [{ olay: "Yerdeki tekerlekli sandalye görünür.", prompt: "He lowers the woman. The empty space where her legs should be rests near the folded chair. The light is warm." }] };
  const y = butunBeden(p, "dönme dolapta kalan çift"); assert.equal(y.sahneler[0].prompt, "He lowers the woman. The light is warm."); assert.equal(y.nesne.ad, "the folded wheelchair"); assert.match(y.nesne.tarif, /two large spoked wheels/);
  const g = { sahneler: [{ olay: "Bacağını kaybeden asker durur.", prompt: "He stands. His empty trouser leg is pinned up." }] }; assert.equal(butunBeden(g, "tek bacaklı asker").sahneler[0].prompt, g.sahneler[0].prompt);
  const k = { sahneler: [{ olay: "Kadın katlanan sandalyeyi açar.", prompt: "She opens the folding chair." }] }; assert.equal(butunBeden(k, "piknik"), k);
});

test("sandalye, kabin, çark, bel, lamba, sal ve iki komşu kuralları benzer sözde uyanmaz (984 denetimi)", async () => {
  const A = await import("../video/telegram/anlasilir.js"), K = "Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame.", ADAM = "A man in his 40s, wearing a grey coat";
  const soz = (t) => A.sandalyeSozu({ sahneler: [{ olay: t }] }).sahneler[0].olay;
  for (const [t, y] of [["Tekerlekli sandalyeye bağlı adam pencereden bakar.", "Tekerlekli sandalye kullanan adam pencereden bakar."], ["Kadın tekerlekli sandalyeye mahkum kaldığını öğrenir.", "Kadın yürüyemediğini öğrenir."], ["Kız tekerlekli sandalyeye mahkum.", "Kız yürüyemiyor."], ["Artık tekerlekli sandalyeye mahkum kalacağını sanıyordu.", "Artık yürüyemeyeceğini sanıyordu."], ["Tekerlekli sandalyeye bağlı balonlar havalanır.", "Tekerlekli sandalyeye bağlı balonlar havalanır."], ["Tekerlekli sandalyeye bağlı bir balon uçar.", "Tekerlekli sandalyeye bağlı bir balon uçar."]]) assert.equal(soz(t), y);
  for (const o of ["Kabin yeniden çalışır ve aşağı iner.", "Dolap tekrar hareket eder, çift aşağı iner.", "Kar taneleri aşağı süzülür."]) assert.equal(A.kabindenInen("dönme dolapta kalan çift", [o]), "", o);
  for (const o of ["Adam kadını kucağına alıp aşağı indirir.", "Adam kabinden aşağı iner."]) assert.equal(A.kabindenInen("dönme dolapta kalan çift", [o]), o);
  const film = (prompt, olay = "", ek = {}) => ({ karakter: ADAM, dunya: "A room.", sahneler: [{ olay, prompt: `${prompt} ${K}` }], ...ek }), ayni = (f, p) => assert.deepEqual(A[f](p), p, `${f}: ${p.sahneler[0].prompt}`);
  for (const m of ["She runs her hands up the clay spinning on the wheel.", "He puts both hands on the wooden wheel.", "He packs the grease in a wheel.", "He walks in the shadow of the wheel."]) ayni("carktaYuruyen", film(m));
  assert.match(A.carktaYuruyen(film("He walks heavily inside the giant wooden wheel.")).sahneler[0].prompt, /camera stays still/);
  for (const m of ["The bandit keeps one hand on the dagger at his belt.", "He lays the sword on the grass at his side.", "He stares at the guard with a sword at his belt."]) ayni("belindeki", film(m));
  assert.match(A.belindeki(film("He rests one hand on the sword at his hip.")).karakter, /one sheathed sword at his hip/);
  for (const o of ["Kandilin ışığı yükselirken dedenin ruhu huzur bulur.", "Lambadan çıkan ışık dev bir el gölgesi yapar.", "Şişeden çıkan mektubu okur, ruhu hafifler.", "Cin Ali lambadan kitabını okur."]) ayni("lambaRuhu", film("He looks up.", o));
  for (const o of ["Genç adam, dumanın içinden çıkan devasa insan yüzüne doğru geri çekilir.", "Lambadan dev bir cin çıkar."]) assert.match(A.lambaRuhu(film("He looks up.", o)).sahneler[0].prompt, /smoke spirit/);
  const iki = { ikinci: { ad: "the first neighbor", tarif: "an old man" }, ucuncu: { ad: "the second neighbor", tarif: "a young man" } };
  ayni("ikisiBirden", film("The first neighbor knocks on the door.", "İki komşudan biri kapıyı çalar.", iki));
  assert.match(A.ikisiBirden(film("The first neighbor watches from the door.", "İki komşu kapıdan izler.", iki)).sahneler[0].prompt, /The second neighbor stands right beside the first neighbor\./);
  const sal = { karakter: ADAM, dunya: "Inside a small orange life raft on the open sea.", ikinci: { ad: "the old man", tarif: "an old man with a grey beard" }, sahneler: [1, 2, 3].map((n) => ({ olay: "İki adam bekler.", prompt: `He waits${n > 1 ? " and the old man looks at the sea" : ""}. ${K}` })) };
  assert.match(A.kapaliKutu(sal, "salda kalan iki adam").sahneler[0].prompt, /The old man sits close beside him in the boat/);
  const s = A.butunBeden({ sahneler: [{ olay: "Kadın tekerlekli sandalyede oturur.", prompt: "She sits in the black chair." }] }, ""); assert.equal(s.sahneler[0].prompt, "She sits in the black wheelchair.");
});

test("olayda elde tutulan, boyunda duran, fark edilen eşya karede de vardır; eli dolu, başkasının elindeki ve kaybolan eşya yazılmaz (70, 90, 173. denemeler)", async () => {
  const { olayinEsyasi } = await import("../video/telegram/anlasilir.js"), K = "Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame.";
  const y = (olay, prompt, ek = {}) => olayinEsyasi({ karakter: "A man in his 40s", sahneler: [{ olay, prompt: `${prompt} ${K}` }], ...ek }).sahneler[0].prompt.replace(` ${K}`, "");
  for (const [o, m, iz] of [["Dede, elindeki eski fenerle karanlık ahırda yürür.", "He walks slowly.", "He holds an old lantern in one hand."], ["İki avcı, ellerindeki boş tüfeklerle tilkiyi takip eder.", "He and the second hunter run.", "Each of them holds a hunting rifle low in one hand."], ["Yaşlı adam bastonuyla yokuşu çıkar.", "He walks up the street.", "He leans on a wooden cane with one hand."],
    ["Kız yerde parlayan bir anahtar fark eder.", "She stops.", "A key is in plain sight right in front of her."], ["Kadın boynundaki gümüş madalyonu öper.", "She closes her eyes.", "A silver necklace hangs around her neck."], ["Bekçi el feneriyle yürür.", "He walks past the cases.", "He holds up a flashlight in one hand."], ["Postacı omzundaki çantayla köprüden geçer.", "He walks on.", "A bag hangs from his shoulder."],
    ["Çocuk elindeki oyuncak treni gösterir.", "He looks up.", "He holds a toy train in one hand."]]) assert.equal(y(o, m), `${m} ${iz}`, o);
  for (const [o, m] of [["Torun, dedesinin elindeki feneri yakar.", "He smiles."], ["Balıkçı elindeki feneri kaybeder.", "He looks around."], ["Adam elindeki fenerle kuyuya iner.", "He climbs down the rope."], ["Dede elindeki fenerle yürür.", "He carries the lamp."], ["Adam elindeki kutuyu iter.", "He pushes with both hands."], ["Adam haritaya bakıp yolu bulur.", "He looks ahead."], ["Adam kitaplarla dolu odayı görür.", "He enters."], ["Kadın şemsiye gibi açılan yaprağa bakar.", "She looks up."]]) assert.equal(y(o, m), m, o);
  assert.match(y("Balıkçı ağın arasından eski bir fotoğraf fark eder.", "He stops.", { nesne: { ad: "the old photograph", tarif: "a small yellowed photograph" } }), /The old photograph is in plain sight right in front of him\./);
});

test("dokunulan hayvan kadrajda sayılır, dalan kuş gökte, kafesteki ve sepetteki hayvan kabının içindedir (67, 182, 197, 198. denemeler)", async () => {
  const { dokunulanHayvan, yakindaHayvan, olaydakiHayvan } = await import("../video/telegram/anlasilir.js");
  for (const [m, ad] of [["He pulls the dog up to the ledge.", "dog"], ["The small puppy clings to his jacket.", "puppy"], ["She lays her fingertips on the cat's neck. The cat's head shifts.", "cat"], ["He bends down to lift a small white rabbit.", "rabbit"]]) assert.equal(dokunulanHayvan(m)[0]?.ad, ad, m);
  for (const m of ["The wooden horse lies on the workbench.", "He places the cat bed on the floor.", "He watches the distant dog.", "The toy rabbit is in his hands."]) assert.deepEqual(dokunulanHayvan(m), [], m);
  assert.deepEqual(dokunulanHayvan("He hugs the dog.", [{ ad: "golden dog", insan: false }]), []);
  assert.match(yakindaHayvan("She strokes the cat. Close-up shot, eye-level, the whole face and both hands in the frame."), /the whole face, both hands and the cat in the frame\.$/);
  const y = (olay, prompt) => olaydakiHayvan({ karakter: "A man in his 30s", sahneler: [{ olay, prompt: `${prompt} Close-up of the face, eye-level.` }] }).sahneler[0].prompt;
  assert.match(y("Gökdoğan bulutların arasından aşağıya doğru süzülür.", "He watches. The wind from the falcon's passage stirs his scarf."), /peregrine falcon[^.]*dives steeply with its wings folded back, high on the left in front of him[^]*him and the falcon whole/);
  assert.match(y("Kartal kanatlarını açıp yükselir.", "He looks up."), /eagle[^.]*glides with its wings spread wide/);
  assert.match(y("Kafesteki kanarya öter.", "He sits by the window."), /canary[^.]*inside the cage[^]*him and the cage both whole in the frame/);
  assert.match(y("Sepetin içinde koyun, ördek ve horoz hareket eder.", "He watches the basket."), /The sheep, the duck and the rooster stand in plain sight inside the basket\./);
  for (const o of ["Kartal ilçesinde yaşayan adam koşar.", "Şahin kapıyı açar.", "Kalabalığın içinde köpek havlaması duyulur."]) assert.equal(y(o, "He looks up."), "He looks up. Close-up of the face, eye-level.", o);
});

test("alet kendi işini yapar: çekiçle zımparalanmaz, makasla dikilmez; omuzdaki kayık itilmez (226. deneme)", async () => {
  const { aletinIsi } = await import("../video/telegram/anlasilir.js"), y = (olay, ipucu = "") => aletinIsi({ kurgu: { ipucu }, sahneler: [{ olay }] }).sahneler[0].olay;
  for (const [o, ip, son] of [["Kadın, ustanın eski çekiciyle kayığın kenarlarını zımparalayarak düzeltir.", "ustanın çekici", "Kadın, ustanın eski çekiciyle kayığın kenarlarını düzeltir."], ["Usta çekiçle tahtayı zımparalar.", "", "Usta zımpara kâğıdıyla tahtayı zımparalar."], ["Usta çekiçle tahtayı zımparalar.", "eski çekiç", "Usta çekiçle tahtayı onarır."], ["Terzi makasla kumaşı diker.", "", "Terzi iğneyle kumaşı diker."], ["Kadın ağır kayığı omuzlayarak göl kıyısına doğru zorlukla iter.", "", "Kadın ağır kayığı göl kıyısına doğru zorlukla iter."]]) assert.equal(y(o, ip), son);
  for (const o of ["Bahçıvan kürekle fidan diker.", "Terzi makasla kumaşı kesip iğneyle diker.", "Oduncu baltayla ağacı keser.", "Adam çuvalı omuzlayıp kapıyı iter.", "Adam sandığı sırtlayarak dağa çıkar.", "Adam kürekle karı açıp yolu keser.", "Kadın iğneyle deriyi deler, iple diker."]) assert.equal(y(o), o);
});

test("suya girmeyen ıslak başlamaz, itilen kayığa sarılınmaz, olaydaki çekiç karede keski olmaz (226. deneme)", async () => {
  const { yersizIslak, iterkenAvuc, aletAdi } = await import("../video/telegram/anlasilir.js");
  const w = (olay, prompt, dunya = "A narrow workshop.") => yersizIslak({ dunya, sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  assert.equal(w("Kadın kayığı göl kıyısına doğru iter.", "Soaked and breathing heavily, she pushes the boat."), "Breathing heavily, she pushes the boat.");
  assert.equal(w("Terzi kumaş diker.", "Soaked, he sews."), "He sews.");
  for (const o of ["Kadın yağmurda koşar.", "Adam kuyudan çıkar.", "Adam gölden çıkar.", "Çocuk havuza düşer.", "Kova başından aşağı boşalır.", "Sucu suyu taşır."]) assert.equal(w(o, "Soaked, he walks."), "Soaked, he walks.", o);
  assert.equal(w("Kadın koşar.", "Soaked, she runs.", "A street in heavy rain."), "Soaked, she runs.");
  assert.equal(w("Kadın koşar.", "She runs. Soaked wood lies near."), "She runs. Soaked wood lies near.");
  const it = (prompt) => iterkenAvuc({ sahneler: [{ olay: "", prompt }] }).sahneler[0].prompt;
  assert.equal(it("She pushes the heavy wooden boat toward the water. Both of her arms are wrapped around the wooden hull, muscles tensing."), "She pushes the heavy wooden boat toward the water. Both of her palms are pressed flat against the back of the boat, muscles tensing.");
  assert.equal(it("She carries the vase. Both of her arms are wrapped around the vase."), "She carries the vase. Both of her arms are wrapped around the vase.");
  const a = (ipucu, olay, ad, tarif, prompt) => { const r = aletAdi({ kurgu: { ipucu }, nesne: { ad, tarif }, sahneler: [{ olay, prompt }] }); return [r.nesne.ad, r.nesne.tarif, r.sahneler[0].prompt].join("|"); };
  assert.equal(a("ustanın eski talaşlı çekici", "Kadın çekici kayığın içine bırakır.", "the old wood chisel", "a dark iron wood chisel", "She places the old wood chisel inside the boat."), "the old hammer|a dark iron hammer|She places the old hammer inside the boat.");
  for (const [o, ad, c] of [["Çekici kadın gülümser.", "the old knife", "She holds the old knife."], ["Heykeltıraş çekiçle mermeri yontar.", "the chisel", "He strikes the chisel."], ["Ressam fırçayla çizer.", "the palette knife", "He lifts the palette knife."], ["Adam küreği suya daldırır.", "the wooden oar", "He dips the wooden oar."], ["Usta çekiçle çiviyi çakar.", "the saw", "He swings the hammer beside the saw."], ["Usta çekiçle vurup testereyle keser.", "the knife", "He lifts the knife."]]) assert.equal(a("", o, ad, "", c), `${ad}||${c}`, o);
});

test("yalnız bakılan yavru ve kardeş karede yerini alır (23, 32, 63. denemeler)", async () => {
  const { yalnizBakilan } = await import("../video/telegram/anlasilir.js"), kardes = [{ ad: "little brother", insan: true }], yavru = [{ ad: "cub", insan: false }];
  assert.match(yalnizBakilan("Waist-deep in the water, she grabs the door. Her jaw is set tight, eyes fixed on the little brother. Waves rise.", kardes), /on the little brother\. The little brother is in the water just ahead of her, in plain sight\. Waves/);
  assert.match(yalnizBakilan("The mother bear runs across the ice. She strains, jaw set, eyes fixed on the cub. Three-quarter front tracking shot showing the whole head, moving back in front of her at running speed, eye-level.", yavru), /The cub is just ahead of her, in plain sight\. Medium wide tracking shot from the side, moving beside her at running speed, eye-level, her and the cub both whole in the frame\./);
  for (const m of ["She runs. Her eyes are fixed on the distant little brother.", "She sits. Her eyes are fixed on the little brother in the photograph.", "She kneels beside the little brother, eyes fixed on the little brother.", "The little brother stands still. She looks at the little brother.", "She looks at the little brother's shoes.", "She stands. Her eyes are fixed on the little brother far below."]) assert.equal(yalnizBakilan(m, kardes), m);
});

test("yataktaki, sepet yanındaki, dere yatağındaki öteki kişi kadrajın dışında kalmaz (14, 69, 75, 117, 183. denemeler)", async () => {
  const { kimlerKadrajda } = await import("../video/telegram/anlasilir.js"), K = " Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame.", son = (m, onu, y) => kimlerKadrajda(m + K, onu, y).split("gentle push-in, ")[1];
  assert.equal(son("He pulls the torn blanket up to the boy's chin. The boy smiles.", "him", [{ ad: "boy", insan: true }]), "him and the boy both in the frame, their faces and hands visible.");
  assert.equal(son("She pulls the blanket closer, the cat emerging from beneath it. The cat crawls toward her.", "her", [{ ad: "cat", insan: false }]), "her and the cat both in the frame, faces visible.");
  assert.equal(son("She steers the horse toward the creek bed. The wounded cowboy clings to her waist.", "her", [{ ad: "wounded cowboy", insan: true }]), "her and the wounded cowboy both whole in the frame.");
  assert.equal(son("The first neighbor and the second neighbor rush toward the kiln. She relaxes her shoulders. A woven basket lies on the left.", "her", [{ ad: "first neighbor", insan: true }, { ad: "second neighbor", insan: true }]), "all of them whole in the frame.");
  assert.equal(son("The two workers struggle alongside him, pulling the chain.", "him", [{ ad: "two workers", insan: true }]), "all of them whole in the frame.");
  assert.equal(son("He heaves a heavy slab upward. The little girl is visible beneath the shadow of the rock.", "him", [{ ad: "little girl", insan: true }]), "him and the little girl both whole in the frame.");
  for (const [m, y] of [["He stands in the wicker basket, the boy beside him.", { ad: "boy", insan: true }], ["He grips the steering wheel. The girl sits beside him.", { ad: "girl", insan: true }], ["He waves. The crowd cheers.", { ad: "crowd", insan: true }], ["He walks. The dog is a dot in the distance.", { ad: "dog", insan: false }]]) assert.equal(son(m, "him", [y]), "the whole face and both hands in the frame.", m);
});

test("alet, kolye ve hayvan yanlış okunmaz: iki ayrı iş, eylem ve deyim, boyundan çıkan kolye, giden köpek (988. paketin denetimi)", async () => {
  const { aletinIsi, aletAdi, olayinEsyasi, dokunulanHayvan } = await import("../video/telegram/anlasilir.js");
  const is = (olay) => aletinIsi({ sahneler: [{ olay, prompt: "He works." }] }).sahneler[0].olay;
  for (const o of ["Usta testereyle tahtayı keser, çekiçle çivi çakar.", "Terzi makasla ipi keser, iğneyle diker.", "Usta çekiçle vurur, çocuk boyar.", "Usta çekiçle vurur ve çocuk sandığı boyar.", "Adam testereyle kesilen tahtayı çakar.", "Usta çekiçle duvarı kırıp yeni tuğlayı keser."]) assert.equal(is(o), o);
  assert.equal(is("Adam testereyle çivi çakıyor."), "Adam çekiçle çivi çakıyor.");
  const ad = (nesne, olay) => aletAdi({ nesne: { ad: nesne, tarif: `an old ${nesne}` }, sahneler: [{ olay, prompt: `He holds the ${nesne}.` }] }).nesne.ad;
  for (const [n, o] of [["knife", "Adam kazmaya başlar."], ["hammer", "Rüzgâr bıçak gibi keser."], ["hammer", "Çocuk balta girmemiş ormanda yürür."], ["scissors", "Kadın saçını fırçalar."], ["scissors", "Çocuk dişini fırçalar."], ["hammer", "Buzlar bıçaklar gibi parlar."], ["hammer", "Makas değiştiren tren geçer."], ["paper plane", "Çocuk testereyi kaldırır."], ["anchor", "Denizci bıçağı çeker."], ["brush", "Kadın makasla saçını keser, sonra fırçalar."]]) assert.equal(ad(n, o), n, o);
  for (const [n, o, y] of [["old wood chisel", "Ustanın çekicini alır.", "old hammer"], ["saw", "Oduncu baltasıyla ağacı keser.", "axe"], ["hammer", "Köylü kazmasını kaldırır.", "pickaxe"]]) assert.equal(ad(n, o), y, o);
  const boyun = (olay) => olayinEsyasi({ nesne: null, sahneler: [{ olay, prompt: "She smiles warmly." }] }).sahneler[0].prompt;
  assert.equal(boyun("Kadın boynundaki kolyeyi çıkarıp kıza verir."), "She smiles warmly."); assert.equal(boyun("Kızın boynundaki madalyayı koparır."), "She smiles warmly.");
  assert.match(boyun("Kadın boynundaki kolyeye dokunur."), /necklace hangs around her neck/);
  for (const m of ["He holds a hot dog in his hand.", "He holds the cup with the bird on it.", "The dog is gone.", "The cat leaves the room."]) assert.deepEqual(dokunulanHayvan(m), [], m);
  for (const m of ["The dog sits beside him.", "He strokes the old brown dog."]) assert.equal(dokunulanHayvan(m)[0].ad, "dog");
});

test("onarılan oyuncak ve davul sonra sağlamdır, kırığı dünyada yatmaz; iş sürerken kırık kalır (227, 140, 41. denemeler)", async () => {
  const { halDegisen } = await import("../video/telegram/anlasilir.js");
  const p = { karakter: "An elderly man", nesne: { ad: "the broken wooden horse", tarif: "a child-sized wooden horse with two curved rockers, a rope mane, and painted eyes, currently in pieces" }, dunya: "Interior of a rustic wooden workshop, heavy timber beams. The broken wooden horse lies on the left, the workbench stands on the right. Dim light.", sahneler: [
    { olay: "Dede, kırık tahta atın bacaklarını geçme ile birleştirip parçaları sıkıca sabitler.", prompt: "He leans over the workbench, hands pressing a wooden leg into a slot. The wood creaks." }, { olay: "Dede tahta atın gövdesini fırçayla boyar.", prompt: "He brushes paint onto the smooth belly of the broken wooden horse." }, { olay: "Torun atın üzerine oturur.", prompt: "He smiles, the grandson sitting on the broken wooden horse." }] };
  const q = halDegisen(p);
  assert.equal(q.nesne.ad, "the wooden horse"); assert.equal(q.nesne.tarif, "a child-sized wooden horse with two curved rockers, a rope mane, and painted eyes");
  assert.equal(q.dunya, "Interior of a rustic wooden workshop, heavy timber beams. The workbench stands on the right. Dim light.");
  assert.equal(q.sahneler[0].prompt, "He leans over the workbench, hands pressing a wooden leg into a slot. The broken wooden horse lies on the workbench right in front of him. The wood creaks.");
  assert.equal(q.sahneler[1].prompt, "He brushes paint onto the smooth belly of the wooden horse."); assert.match(q.sahneler[2].prompt, /sitting on the wooden horse/);
  // Onarılmayan, yeniden kırılan eşya kırık kalır.
  for (const olay of ["Dede kırık tahta ata bakar.", "Dede iki kardeşi birleştirir."]) assert.equal(halDegisen({ ...p, sahneler: [{ ...p.sahneler[0], olay }, ...p.sahneler.slice(1)] }).nesne.ad, "the broken wooden horse", olay);
  assert.equal(halDegisen({ ...p, sahneler: [...p.sahneler.slice(0, 2), { olay: "Atın bacağı yeniden kırılır.", prompt: "The broken wooden horse falls." }] }).nesne.ad, "the broken wooden horse");
  const y = { karakter: "A tailor", nesne: { ad: "the torn sail cloth", tarif: "a large piece of heavy cream canvas" }, dunya: "A dim seaside workshop.", sahneler: [{ olay: "Terzi yırtık yelkeni diker.", prompt: "He sews the torn sail cloth." }, { olay: "İplik kopar, terzi düğüm atmaya çalışır.", prompt: "He knots the thread over the torn sail cloth." }, { olay: "Terzi kumaşı rüzgâra tutar.", prompt: "He holds the torn sail cloth up." }] };
  assert.match(halDegisen(y).sahneler[1].prompt, /torn sail cloth/); assert.equal(halDegisen(y).sahneler[2].prompt, "He holds the sail cloth up.");
});

test("gece başlayıp sabah biten film gün doğmadan önceki mavi ışıktadır; yıldızlı ve bütünü gece film kalır (227, 34. denemeler)", async () => {
  const { gecedenSabaha } = await import("../video/telegram/anlasilir.js");
  const film = (dunya, ...olay) => ({ dunya, sahneler: olay.map((x) => ({ olay: x, prompt: "He works." })) }), G = "A workshop. Nighttime, pitch black outside the windows, dim warm amber light.";
  assert.equal(gecedenSabaha(film(G, "Dede atı onarır.", "Sabahın ilk ışıklarıyla torun ata biner.")).dunya, "A workshop. Just before sunrise, deep blue light outside the windows, dim warm amber light.");
  assert.equal(gecedenSabaha(film("A garage at night, pitch black sky visible through a window, cool blue moonlight.", "Baba çalışır.", "Sabah güneşi doğarken kız biner.")).dunya, "A garage just before sunrise, deep blue sky visible through a window, cool blue light.");
  for (const f of [film(G, "Dede atı onarır.", "Torun ata biner."), film(G, "Sabah güneşi doğarken uyanır.", "Sabah olunca çıkar."), film(G, "Çocuk yıldızlara bakar.", "Sabah olunca uyur."), film("A workshop. Afternoon light.", "Dede çalışır.", "Sabah olunca çıkar."), film("A hill under a starry night sky.", "Çoban bekler.", "Sabah olunca iner.")]) assert.equal(gecedenSabaha(f), f);
});

test("yüz bezle örtülmez, devenin ipi ve tulumu devededir, yatak kedi boyundadır, tek gelen kedinin tarifi vardır (225 ve 213. çizim)", async () => {
  const { ortuluYuz, hayvaninEsyasi, hayvanYatagi, hayvaniTarifle } = await import("../video/telegram/anlasilir.js");
  const tek = (f, karakter, prompt) => f({ karakter, dunya: "A desert.", sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(tek(ortuluYuz, "An old man, an indigo wool scarf around his neck", "He walks. His face is partially covered by a dusty cloth, eyes squinting."), "He walks. His scarf is pulled up to his chin, eyes squinting.");
  assert.equal(tek(ortuluYuz, "An old man in a linen tunic", "He walks. A dusty cloth covers his mouth and nose."), "He walks. A cloth is pulled up to his chin.");
  for (const [k, m] of [["A ninja in black", "His face is covered by a black cloth."], ["A man", "His face is covered in mud."], ["A man", "His face is a mask of determination."], ["A man", "He pulls the cloth over the table."]]) assert.equal(tek(ortuluYuz, k, m), m);
  assert.equal(tek(hayvaninEsyasi, "A man", "The light shows only patches of sand and the frayed ends of camel ropes. A heavy leather water bag hangs near the light's reach."), "The light shows only patches of sand and a camel standing in a rope halter. A heavy leather water bag hangs from the camel's saddle.");
  for (const m of ["A leather bag hangs in the dim light of the shop.", "He holds the end of the rope.", "The bag hangs from his shoulder."]) assert.equal(tek(hayvaninEsyasi, "A man", m), m);
  assert.equal(hayvanYatagi({ nesne: { ad: "the small cat bed", tarif: "a palm-sized, soft cream-colored fleece cushion" } }).nesne.tarif, "a soft cream-colored fleece cushion, wide enough for a sleeping cat");
  const masa = { nesne: { ad: "the small box", tarif: "a palm-sized wooden box" } }; assert.equal(hayvanYatagi(masa), masa);
  const f = (olay, prompt) => hayvaniTarifle({ karakter: "An elderly man", sahneler: [{ olay: "Terzi kumaş diker.", prompt: "He sews a small piece of fabric." }, { olay, prompt }] }, "Yalnızlık").ikinci;
  assert.equal(f("Terzi yatağı yere koyunca minik bir kedi içine kıvrılıyor.", "He places the bed on the floor, and the cat curls into the soft fleece.")?.ad, "the cat");
  assert.equal(f("Terzi pencereden uzaktaki kediye bakar.", "He looks at the window. The cat sits in the distance."), undefined);
});

test("örgü oturarak örülür, kucaktaki bebek kucaktadır, Türkçe ad İngilizceye çevrilir; fidana iplik saran oturmaz (228, 132. denemeler)", async () => {
  const { orerkenOturur, turkceAdli } = await import("../video/telegram/anlasilir.js");
  const D = "Interior of a cottage. The fireplace stands on the right, the wooden rocking chair stands on the left.", tek = (olay, prompt, dunya = D) => orerkenOturur({ karakter: "An elderly woman", dunya, sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  assert.equal(tek("Nine iplikleri şişlerle örer.", "She weaves the yarn through silver knitting needles. The wooden rocking chair stands in the background. Medium wide tracking shot from the side, moving beside her at walking speed."), "She weaves the yarn through silver knitting needles. She sits in the wooden rocking chair, the yarn in her lap. Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame.");
  assert.equal(tek("Nine battaniyeyi kucağındaki torununa örter.", "She drapes the blanket over the sleeping baby on the rocking chair."), "She drapes the blanket over the sleeping baby in her lap. She sits in the wooden rocking chair.");
  for (const [o, m] of [["Kadın yün ipliği fidana sarar.", "She wraps the wool yarn around the sapling."], ["Nine örgü örer.", "She sits by the fire, her knitting needles clicking."], ["Usta duvar örer.", "He lays the bricks."], ["Kadın bebeği kucağına alır.", "She holds the baby in her arms."]]) assert.equal(tek(o, m), m, o);
  const q = turkceAdli({ ucuncu: { ad: "torun", tarif: "A newborn infant, tiny hands" }, sahneler: [{ prompt: "She covers the sleeping torun." }] });
  assert.equal(q.ucuncu.ad, "the baby"); assert.equal(q.sahneler[0].prompt, "She covers the sleeping baby.");
  for (const ad of ["the neighbor", "Anne", "the grandson"]) { const p = { ikinci: { ad, tarif: "a woman in her 40s" }, sahneler: [{ prompt: "She waves." }] }; assert.equal(turkceAdli(p).ikinci.ad, ad); }
});

test("gözü bezle bağlanan at, bez çözülene ya da final gelene kadar gözü bağlı görünür (61. deneme)", async () => {
  const { gozuBagli } = await import("../video/telegram/anlasilir.js");
  const film = (...s) => ({ karakter: "A man in his 70s, a farmer", ikinci: { ad: "the horse", tarif: "a large chestnut horse" }, sahneler: s.map(([olay, prompt]) => ({ olay, prompt })) }), B = "A folded cloth is tied over the horse's eyes.";
  const say = (p) => gozuBagli(p).sahneler.map((x) => x.prompt.includes(B));
  const a = film(["Çiftçi bez parçasıyla atın gözlerini kapatarak dumandan geçer.", "He runs through the smoke, pulling the horse. His jaw is clenched."], ["Çiftçi atı sürükler.", "He hauls the horse through the smoke."], ["At dışarıda durur.", "He stands beside the horse on the grass."]);
  assert.equal(gozuBagli(a).sahneler[0].prompt, `He runs through the smoke, pulling the horse. ${B} His jaw is clenched.`);
  assert.deepEqual(say(a), [true, true, false]);
  assert.deepEqual(say(film(["Çiftçi ceketiyle atın gözlerini bağlar.", "He ties his jacket around the horse's head."], ["Çiftçi bezi çözer.", "He unties the cloth from the horse."], ["At koşar.", "The horse runs."])), [true, false, false]);
  for (const olay of ["Adam atın gözlerinin içine bakar.", "Adam ölen atın gözlerini kapatır.", "Adam atın gözlerini silerek yarasını sarar.", "Adam atın yelesini örer.", "Çocuk gözlerini kapatır, at bekler."]) assert.deepEqual(say(film([olay, "He stands beside the horse."], ["At durur.", "The horse stands."])), [false, false], olay);
  assert.deepEqual(say(film(["Çiftçi bezle atın gözlerini örter.", "He pulls the horse. The horse is blindfolded with a cloth."])), [false]);
});

test("sökülen saat önce bütündür, tornavida iğne olmaz, sarkacı olmayan saatin akrebi döner (229. deneme)", async () => {
  const { sokulenBirlesir, saatinIcinde } = await import("../video/telegram/anlasilir.js");
  const film = (olay, prompt, dunya = "A workshop. The wall clock lies on the workbench in pieces. The tools stand on the left.", nesne = { ad: "the wall clock", tarif: "a circular wooden wall clock with brass gears" }) => ({ karakter: "A man", dunya, nesne, sahneler: [{ olay, prompt }, { olay: "Saat çalışır.", prompt: "He smiles. The pendulum begins to swing steadily back and forth." }] });
  const a = sokulenBirlesir(film("Saatçi duvar saatini küçük tornavidasıyla söküp parçaları ayırıyor.", "He carefully pries apart the broken parts of the wall clock from left to right toward the workbench. The small needle slips."), "Duvar saatini söken saatçi");
  assert.equal(a.dunya, "A workshop. The wall clock lies on the workbench. The tools stand on the left.");
  assert.equal(a.sahneler[0].prompt, "He carefully takes the wall clock apart with a small screwdriver. The small screwdriver slips.");
  assert.equal(a.sahneler[1].prompt, "He smiles. The hands of the wall clock begin to turn.");
  const sarkacli = sokulenBirlesir(film("Saatçi saati söker.", "He takes the back off.", undefined, { ad: "the grandfather clock", tarif: "a tall clock with a brass pendulum" }));
  assert.match(sarkacli.sahneler[1].prompt, /The pendulum begins to swing/);
  for (const o of ["Çocuk yapbozu birleştirir.", "Fırtına çadırı sökülmüş halde bırakır.", "Kaptan saate bakar."]) { const f = film(o, "He leans over the wall clock."); assert.deepEqual(sokulenBirlesir(f), f, o); }
  assert.equal(sokulenBirlesir(film("Usta tornavidayla söküp ibreyi takar.", "He sets the needle on the dial.")).sahneler[0].prompt, "He sets the needle on the dial.");
  const g = saatinIcinde({ dunya: "A workshop. The wall clock lies on the workbench.", sahneler: [{ olay: "Saatçi yayları birleştirir.", prompt: "He assembles the tiny gears and springs using tweezers." }] }, "saatçi");
  assert.equal(g.sahneler[0].prompt, "He assembles the tiny gears and springs of the open wall clock using tweezers.");
});

test("dönen merceğin dünyadaki hâli duruyor ve kırık yazılmaz; merceği çeviren cümle kamera cümlesi sanılmaz (230. deneme)", async () => {
  const { durmusDegil } = await import("../video/telegram/anlasilir.js");
  const p = (dunya) => durmusDegil({ nesne: { ad: "the lighthouse lens" }, dunya }).dunya;
  assert.equal(p("A lantern room. The lighthouse lens lies on the central pedestal, stationary and broken. Rain falls."), "A lantern room. The lighthouse lens lies on the central pedestal. Rain falls.");
  assert.equal(p("The lighthouse lens stands in the center, motionless."), "The lighthouse lens stands in the center.");
  for (const d of ["A lantern room. The pier stands on the left, motionless.", "The lighthouse lens lies on the pedestal, broken.", "The lens rests on a stationary pedestal."]) assert.equal(p(d), d);
});

test("35. paketin yanlış okudukları: kaçan anne oturmaz, gece pazarı pazar kalır, özel ad çevrilmez, dumandaki ıslak bez ağızdadır, tutulan ip iptir (denetim, #991)", async () => {
  const A = await import("../video/telegram/anlasilir.js");
  const tek = (f, olay, prompt) => f({ karakter: "An elderly woman", dunya: "Interior of a cottage. The wooden rocking chair stands on the left.", sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  for (const [o, m] of [["Kadın kucağında bebekle yanan evden kaçar.", "She runs out of the burning house holding the baby."], ["Kadın kucağında bebekle yürür.", "She walks along the road with the baby."], ["Ebe kucağındaki bebeği annesine verir.", "She hands the baby to the mother."], ["Ebe bebeği annesinin kucağına koyar.", "She places the newborn onto the mother's chest."], ["Adam örgü kazağıyla iskelede bekler.", "He waits on the pier in a thick yarn sweater."], ["Adam üşür.", "He wears a knit hat."]]) assert.equal(tek(A.orerkenOturur, o, m), m);
  const gece = (dunya) => A.gecedenSabaha({ dunya, sahneler: [{ olay: "Adam çalışır.", prompt: "x" }, { olay: "Sabah olunca çıkar.", prompt: "y" }] }).dunya;
  assert.equal(gece("A night market with food stalls. At night, cold air."), "A night market with food stalls. Just before sunrise, cold air.");
  assert.equal(gece("A room with a night lamp on the table, late at night."), "A room with a night lamp on the table, just before sunrise.");
  assert.equal(gece("The night is cold. A hut."), "The night is cold. A hut.");
  const ad = (x) => A.turkceAdli({ ikinci: { ad: x, tarif: "a woman" }, sahneler: [{ prompt: `She sees ${x}.` }] }).ikinci.ad;
  for (const x of ["the Baba Yaga", "the Ali Baba", "Dede Korkut"]) assert.equal(ad(x), x);
  assert.equal(ad("komsu kadin"), "the neighbor woman"); assert.equal(ad("kız kardeşi"), "the sister");
  for (const [o, m] of [["Adam dumanda koşar.", "He runs through the smoke with a wet cloth tied over his mouth."], ["Adam ağzını bezle kapatır.", "He walks. A cloth covers his mouth."]]) assert.equal(tek(A.ortuluYuz, o, m), m);
  assert.equal(tek(A.ortuluYuz, "Adam yürür.", "He walks through the desert with a cloth tied over his mouth."), "He walks through the desert with a cloth pulled up to his chin.");
  for (const m of ["He grips the frayed end of the camel rope.", "He ties pieces of horse harness together."]) assert.equal(tek(A.hayvaninEsyasi, "x", m), m);
  const q = A.halDegisen({ nesne: { ad: "the wooden chair", tarif: "an old wooden chair with a broken leg, dark varnish" }, sahneler: [{ olay: "Usta kırık sandalyeye bakar.", prompt: "He looks at the wooden chair." }, { olay: "Usta sandalyenin kırık ayağını yapıştırıp onarır.", prompt: "He glues the leg of the wooden chair." }, { olay: "Nine sandalyeye oturur.", prompt: "The old woman sits on the wooden chair." }] });
  assert.equal(q.nesne.tarif, "an old wooden chair, dark varnish");
  assert.equal(tek(A.yerindeYon, "Kadın çöker.", "She sinks to the floor from right to left."), "She sinks to the floor.");
});

test("sırttaki yük indirilene kadar sırttadır, asma köprüde eller korkuluktadır, aynı köprü aynı yerdedir (231. deneme)", async () => {
  const { sirttaTasinan, ayniKopru } = await import("../video/telegram/anlasilir.js");
  const f = (ad, sahneler, konu = "") => sirttaTasinan({ karakter: "A woman", nesne: { ad, tarif: "x" }, sahneler: sahneler.map(([olay, prompt]) => ({ olay, prompt })) }, konu).sahneler.map((x) => x.prompt);
  assert.deepEqual(f("the heavy sack", [["Genç kız sallanan ip köprünün üzerinde sırtındaki devasa erzak çantasını dengede tutarak ilerler.", "She walks across the swaying rope bridge, both arms wrapped tightly around the heavy sack."], ["Kız son hamlesini yapar.", "She lunges forward, gripping the fraying rope."], ["Kız çantasını açar ve mama çıkarır.", "She collapses onto the snow while clutching the heavy sack to her chest."]]),
    ["She walks across the swaying rope bridge, the heavy sack strapped to her back. Both her hands grip the rope railings.", "She lunges forward, gripping the fraying rope. The heavy sack is strapped to her back.", "She collapses onto the snow, the heavy sack on the ground in front of her."]);
  assert.deepEqual(f("the firewood bundle", [["Nine sırtındaki odunlarla yokuşu çıkar.", "She climbs the steep hill, clutching the firewood bundle to her chest."]]), ["She climbs the steep hill, the firewood bundle tied to her back."]);
  for (const [ad, olay, m] of [["the heavy sack", "Köylü eşeğin sırtındaki çuvalı düzeltir.", "He adjusts the heavy sack on the donkey."], ["the bag", "Arkeolog sırtındaki çantayı yere bırakıp kapıyı iter.", "He pushes the door."], ["the lantern", "Kadın sırtındaki çantayla yürür.", "She walks with a lantern."], ["the small box", "Çocuk kardeşini sırtında taşır.", "He walks with his brother on his back."], ["the refrigerator", "Hamal sırtında buzdolabıyla tırmanır.", "He climbs the hill, the refrigerator on his back."]]) assert.deepEqual(f(ad, [[olay, m]]), [m]);
  const k = ayniKopru({ dunya: "A snowy valley with a village.", sahneler: [{ prompt: "She walks across the swaying rope bridge." }, { yer: "the rope bridge suspended over the canyon", prompt: "She lunges forward. The dark canyon abyss looms behind her." }, { prompt: "She reaches the solid ground." }] }).sahneler;
  assert.equal(k[0].yer, "the rope bridge suspended over the canyon"); assert.equal(k[1].prompt, "She lunges forward. The dark canyon abyss drops away far below her."); assert.equal(k[2].yer, undefined);
});

test("baştan elde olan eşyanın ikizi dünyada yatmaz; yerden alınan, ağır ya da masada duran eşyanın yeri kalır (348. deneme)", async () => {
  const { bastanElde } = await import("../video/telegram/anlasilir.js");
  const YER = "Exterior of a busy roadside gas station, wet asphalt ground with oil stains, the old toy truck lies near the concrete pump on the left, the fuel station building stands on the right.";
  const f = (sahneler, ek = {}) => bastanElde(film(sahneler, { dunya: YER, nesne: { ad: "the old toy truck", tarif: "a small palm-sized wooden toy truck" }, ...ek })).dunya;
  const yok = "Exterior of a busy roadside gas station, wet asphalt ground with oil stains, the fuel station building stands on the right.";
  for (const x of ["The daughter stands a few feet away, her grip tightening on the old toy truck.", "He stares at the old toy truck held in the daughter's hands.", "She clutches the old toy truck against her shirt.", "He takes the old toy truck from the daughter's hands."])
    assert.equal(f(["He walks through the crowd.", x]), yok, x);
  for (const x of ["He picks up the old toy truck and holds the truck close.", "He bends down and grips the old toy truck.", "The old toy truck lies at his feet.", "He looks at the pump."]) assert.equal(f(["He walks through the crowd.", x]), YER, x);
  assert.equal(f(["He strains to hold the massive barrel from tilting."], { dunya: YER.replace("the old toy truck", "the massive barrel"), nesne: { ad: "the massive barrel", tarif: "a man-high oak barrel" } }), YER.replace("the old toy truck", "the massive barrel"));
});

test("kahramanın yanından geçen kişi kareye girer, sırtı dönüktür (348. deneme)", async () => {
  const { yanindanGecen } = await import("../video/telegram/anlasilir.js");
  const KIZI = { ad: "the daughter", tarif: "a woman in her 30s, long chestnut hair" }, KAM = " Three-quarter front tracking shot showing the whole face.";
  const f = (olay, prompt, ikinci = KIZI) => m(yanindanGecen(film([{ olay, prompt }], { ikinci })));
  assert.equal(f("Şoför hızla yürürken yanından geçen kadını fark etmeden geçer.", "He walks briskly through the crowd. His boots strike the asphalt." + KAM),
    "He walks briskly through the crowd. The daughter walks past close behind him the other way, face turned aside. His boots strike the asphalt. Medium wide tracking shot, eye-level, moving beside him, him and the daughter both whole in the frame.");
  for (const [olay, prompt, kim] of [["Şoför yanından geçen kadını fark etmez.", "He walks. The daughter passes by." + KAM], ["Şoför yanından geçen adama bakar.", "He walks." + KAM], ["Kaptan yanından geçen tekneye bakar.", "He pulls the rope." + KAM], ["Şoför yanından geçen kadını görmez.", "He walks." + KAM, { ad: "the dog", tarif: "a brown dog" }], ["Çiftçi enkazın yanından geçer.", "He drives." + KAM]])
    assert.equal(f(olay, prompt, kim || KIZI), prompt, olay);
});

test("yardım edenin ya da peşinden koşanın sahnesinde kahraman da görünür (22 ve 12. denemeler)", async () => {
  const { unutulanKahraman } = await import("../video/telegram/anlasilir.js");
  const f = (karakter, ad, esya, olay, prompt) => unutulanKahraman({ karakter, ikinci: { ad, tarif: "a boy" }, nesne: { ad: esya }, sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  const KAM = " Medium wide shot, eye-level, gentle push-in, the whole figure in the frame.";
  assert.equal(f("A woman in her 30s", "the neighbor boy", "the silver platter", "Komşu çocuk koşup tepsinin öbür ucunu tutar.", "The neighbor boy uses both hands to steady the silver platter from the opposite side." + KAM),
    "The neighbor boy uses both hands to steady the silver platter from the opposite side. She holds the near side of the platter, face to face with the neighbor boy. Medium wide shot, eye-level, gentle push-in, her and the neighbor boy both whole in the frame.");
  assert.equal(f("An elderly man", "the girl", "the red bicycle", "Dede arkasından koşar.", "The girl pedals the red bicycle down the lane." + KAM),
    "The girl pedals the red bicycle down the lane. He runs after the girl a few steps behind, his whole body in the frame. Medium wide tracking shot from the side, moving beside them at running speed, eye-level, both of them whole in the frame.");
  // Kahraman zaten anılıyorsa, ikinci kişi tek başınaysa ya da sahne kahramanınsa dokunulmaz.
  for (const [k, ad, e, o, m] of [["A woman", "the neighbor boy", "the silver platter", "Çocuk tepsiyi tutar.", "The neighbor boy steadies the silver platter from the opposite side as she smiles."], ["A woman", "the neighbor boy", "the silver platter", "Çocuk bekler.", "The neighbor boy waits at the gate."], ["An elderly man", "the girl", "the red bicycle", "Dede arkasından koşar.", "He runs down the lane after the red bicycle."], ["A dog", "the boy", "the ball", "Köpek peşinden koşar.", "The boy throws the ball."]]) assert.equal(f(k, ad, e, o, m), m);
  // Kız babasının hediyesini bulurken baba görünmüyordu (346. deneme): olay onu anıyorsa son sahnede o da bakar. Ölen, giden, uykuda olan ya da hiç anılmayan kahraman eklenmez.
  const son = (olay, seslendirme, karakter = "A man in his late 40s") => unutulanKahraman({ karakter, ikinci: { ad: "the daughter", tarif: "a young woman" }, nesne: { ad: "the gold ring" }, sahneler: [{ prompt: "He sews." }, { prompt: "He waits." }, { olay, seslendirme, prompt: "The daughter unfolds the silk. The gold ring falls from the seam." + KAM }] }).sahneler[2].prompt;
  assert.match(son("Kız, terzinin bitirdiği kumaşı açtığında yüzük yere düşüyor.", "Yüzük, babasının sessiz hediyesiydi."), /falls from the seam\. He takes a slow step closer behind the daughter.* him and the daughter both whole in the frame\.$/);
  for (const [olay, soz] of [["Kız, terzinin bitirdiği kumaşı açar.", "Yüzük, ölen babasının hediyesiydi."], ["Kız kumaşı açar.", "İçinde bir yüzük vardı."], ["Kız, yıllar sonra terzinin kumaşını açar.", "Yüzük hep oradaydı."]]) assert.doesNotMatch(son(olay, soz), /takes a slow step/, olay);
});

test("odanın içinde sis olmaz, ışık kapıyı titretmez, palto ışık saçmaz; tünelin, hayaletin sisi kalır (26, 33, 82. denemeler)", async () => {
  const { odadaSisOlmaz } = await import("../video/telegram/anlasilir.js");
  const f = (dunya, prompt, konu = "Hemşire gece koridorda ses duyuyor", yer = "") => { const r = odadaSisOlmaz({ dunya, sahneler: [{ olay: "Hemşire yürür.", prompt, yer }] }, konu); return [r.dunya, r.sahneler[0].prompt]; };
  assert.deepEqual(f("Interior of a dark hospital corridor with green tiles, drifting mist in the air. Night.", "She walks along the corridor. The flashlight beam cuts through the drifting mist. Thin mist swirls around her feet."),
    ["Interior of a dark hospital corridor with green tiles. Night.", "She walks along the corridor. The flashlight beam cuts through the dark."]);
  for (const [d, m, k] of [["Interior of an old railway tunnel, drifting mist in the air.", "He walks through the mist."], ["Interior of a hospital corridor, drifting mist in the air.", "She walks through the mist.", "Hemşire hayaletle karşılaşıyor"], ["A misty hospital garden, thin mist over the grass.", "She walks through the mist."], ["Interior of a hospital corridor at night.", "She walks along the corridor."]]) assert.deepEqual(f(d, m, k), [d, m]);
  // Dışarıda geçen sahnenin sisi kalır.
  assert.equal(f("Interior of a hospital room, thin mist in the air.", "She walks through the mist.", undefined, "Elsewhere, in the foggy garden")[1], "She walks through the mist.");
  assert.equal(f("Interior of a hospital corridor at night.", "He carries the baby to the door. The heavy doors vibrate from the light's impact. A warm glow emanates from the coat's folds. He breathes hard. Medium wide shot, eye-level.")[1], "He carries the baby to the door. He breathes hard. Medium wide shot, eye-level.");
  const sihirli = "He carries the baby to the door. A warm glow emanates from the coat's folds. He breathes hard. Medium wide shot, eye-level.";
  assert.equal(f("Interior of a hospital corridor at night.", sihirli, "Işık saçan bebek")[1], sihirli);
});

test("köprüden taş düşerken kahraman köprüdedir, havanın ortasında değil; atlayan ve uçan havada kalır (44. deneme)", async () => {
  const { havadaYer } = await import("../video/telegram/anlasilir.js");
  const f = (yer, prompt) => havadaYer({ sahneler: [{ yer: "", prompt: "x" }, { yer, prompt }] }).sahneler[1].yer;
  assert.equal(f("Elsewhere, in open air between the stone blocks", "He stands right there. A heavy grey stone falls rapidly into the misty gorge. The stone tumbles through the air."), "");
  for (const [y, m] of [["Elsewhere, in open air between the bridge gap", "He leaps across the gap with both arms wide."], ["Elsewhere, in open air between the two cliffs", "She hangs from the rope with both hands."], ["Elsewhere, in open air above the palace garden", "The sheep stands inside the basket as it rises."], ["Elsewhere, in open air beside the steaming tracks", "The dog runs beside the rails."], ["Elsewhere, on the far bank", "He stands still."]]) assert.equal(f(y, m), y);
});

test("koca kilimi diken oturur, Türkçe çalgı adı İngilizcesiyle yazılır, çalgı çalanın kucağındadır, tek tezgâh vardır (51, 75, 234. denemeler)", async () => {
  const A = await import("../video/telegram/anlasilir.js");
  const tek = (f, prompt, ek = {}) => f({ karakter: "A woman", dunya: "Interior of a cottage.", sahneler: [{ olay: "x", prompt }], ...ek }).sahneler[0].prompt;
  assert.equal(tek(A.serilenKumas, "She pulls a silver needle through the thick weave of the ancient rug, leaning forward."), "She pulls a silver needle through the thick weave of the ancient rug, leaning forward. She sits on a low stool, the ancient rug spread over her knees.");
  assert.match(tek(A.serilenKumas, "He mends the torn quilt.", { dunya: "A village yard." }), /He sits on the ground, the torn quilt spread over his knees\./);
  for (const m of ["She sews the torn sail on the deck.", "He mends the blanket. He sits on the bed.", "She stitches the wedding dress.", "He mends the fishing net.", "She mends the curtain. The curtain hangs at the window.", "He folds the blanket."]) assert.equal(tek(A.serilenKumas, m), m);
  const saz = A.turkceEsya({ nesne: { ad: "the cracked baglama", tarif: "a wooden string instrument" }, dunya: "A workshop. The saz lies on the table.", sahneler: [{ prompt: "She tunes the baglama. He says he sazes." }] });
  assert.equal(saz.nesne.ad, "the cracked long-necked lute"); assert.match(saz.nesne.tarif, /pear-shaped body and a long thin fretted neck$/); assert.equal(saz.dunya, "A workshop. The long-necked lute lies on the table."); assert.equal(saz.sahneler[0].prompt, "She tunes the long-necked lute. He says he sazes.");
  assert.equal(tek(A.calgiKucakta, "She strikes the newly strung wires of the long-necked lute with a plectrum. She smiles."), "She strikes the newly strung wires of the long-necked lute with a plectrum. She sits on a low stool, the lute resting across her lap, one hand on its neck and the other at its strings. She smiles.");
  for (const m of ["He plays the guitar while walking along the road.", "She plays the violin.", "He plays the guitar, the strap over his shoulder.", "She strums the guitar, sitting on the bed.", "He plays a song on the piano."]) assert.equal(tek(A.calgiKucakta, m), m);
  assert.equal(tek(A.calgiKucakta, "He strums the guitar.", { dunya: "A concert stage." }), "He strums the guitar.");
  assert.equal(A.ikiTezgah({ dunya: "A workshop. The cracked lute lies on the workbench on the left, a heavy wooden workbench stands on the right. Dim light." }).dunya, "A workshop. The heavy wooden workbench stands on the right, the cracked lute resting on it. Dim light.");
  for (const d of ["A room. The lamp sits on the table on the left, a tall shelf stands on the right.", "The table stands on the left, the desk stands on the right."]) assert.equal(A.ikiTezgah({ dunya: d }).dunya, d);
  assert.equal(tek(A.resimYatar, "She touches a photograph of an old man lying beside the lute."), "She touches a photograph of an old man, the picture itself lying beside the lute.");
  const p = A.halDegisen({ nesne: { ad: "the cracked lute", tarif: "a wooden lute with a deep wide crack on its body" }, sahneler: [{ olay: "Kadın bağlamanın çatlağına tutkal sürer.", prompt: "She applies glue to the crack of the cracked lute." }, { olay: "Kadın tutkalın kurumasını bekler.", prompt: "She waits beside the cracked lute." }, { olay: "Kadın tellere vurur.", prompt: "She strikes the strings of the cracked lute." }] });
  assert.equal(p.nesne.ad, "the lute"); assert.equal(p.nesne.tarif, "a wooden lute"); assert.equal(p.sahneler[2].prompt, "She strikes the strings of the lute."); assert.equal(p.sahneler[1].prompt, "She waits beside the cracked lute.");
});

test("pişmiş çömlek kırığı avuçla değil taşla ezilir, sonraki sahnede tozdur (235. deneme)", async () => {
  const { ezilenKirik } = await import("../video/telegram/anlasilir.js");
  const film = (ad, ...prompt) => ezilenKirik({ nesne: { ad, tarif: "sharp pieces" }, dunya: "A studio. The broken pottery pieces lie on the oak workbench. The kiln stands on the right.", sahneler: prompt.map((x) => ({ prompt: x })) });
  const p = film("the broken pottery pieces", "He crushes the broken pottery pieces with his bare hands on the workbench. Shards snap under his palms.", "He kneads the mixture of broken pottery pieces and new clay.");
  assert.equal(p.dunya, "A studio. The kiln stands on the right.");
  assert.deepEqual(p.sahneler.map((x) => x.prompt), ["He crushes the broken pottery pieces with a heavy round stone gripped in both hands on the workbench. Shards snap under the stone.", "He kneads the mixture of ground pottery dust and new clay."]);
  // Ezilmeyen kırık, ezilen ot ve iki elle tutulan parça olduğu gibi kalır.
  for (const [ad, m] of [["the broken pottery pieces", "He holds the broken pottery pieces with his bare hands."], ["the dried herbs", "She crushes the dried herbs with her hands."], ["the walnut pieces", "She crushes the walnut pieces with her palms."]]) { const q = film(ad, m); assert.equal(q.sahneler[0].prompt, m); assert.match(q.dunya, /pottery pieces lie/); }
});

test("duran kişinin yanında hayvan koşmaz, yol alanınki koşar", () => {
  const f = (m) => duraninHayvani({ sahneler: [{ prompt: m }] }).sahneler[0].prompt;
  assert.equal(f("He turns the key with sudden force. The dog trots beside him, sniffing the ground."), "He turns the key with sudden force. The dog stands close beside him, sniffing the ground.");
  assert.equal(f("He stands on the grass. The neighbor man and the horse trotting beside them stand together in the open field."), "He stands on the grass. The neighbor man and the horse stand together in the open field.");
  for (const m of [
    "He and the girl run toward the gate from left to right, the dog trotting closely beside them.",
    "He walks down the narrow road. The donkey trots beside him.",
    "She leads the cow across the meadow, the calf trotting beside them.",
    "He rides the bicycle along the canal. The dog trots beside him.",
    "The boy on the bicycle rolls downhill. The dog trots beside him.",
    "The caravan moves slowly. A camel trots beside her.",
  ]) assert.equal(f(m), m);
});

test("taş sütun kucakta kalkmaz, halat ve makarayla dikilir", () => {
  const f = (m, ek = {}) => sutunIple({ karakter: "A man in his eighties, lean and weathered, wearing a linen tunic", sahneler: [{ prompt: m }], ...ek }).sahneler[0].prompt;
  assert.equal(f("He heaves the marble column upward from left to right toward the altar, muscles tensing under his linen tunic. His jaw is set."), "He hauls down on a thick rope that runs over a pulley on a tall wooden tripod, muscles tensing under his linen tunic, and the marble column tied to the other end rises slowly upright. His jaw is set.");
  assert.equal(f("He slams the marble column down into the center of the crack, sealing the gap with a heavy thud."), "He lets a thick rope slide slowly through both hands, and the marble column hanging from the pulley comes down into the center of the crack, sealing the gap with a heavy thud.");
  for (const m of [
    "He hauls on the rope and raises the marble column upright with a pulley.",
    "He leans his shoulder against the marble column, catching his breath.",
    "She lifts the candle upward beside the marble column.",
  ]) assert.equal(f(m), m);
  const dev = "He heaves the marble column upward, roaring.";
  assert.equal(f(dev, { karakter: "A giant with a red beard, wearing a fur vest" }), dev);
  assert.equal(f(dev, { nesne: { ad: "the marble column", tarif: "a small, palm-sized marble chess piece" } }), dev);
});

test("Türkçe eşya adının önündeki ek ve cümle başı düzgün yazılır", () => {
  const f = (m) => turkceEsya({ sahneler: [{ prompt: m }] }).sahneler[0].prompt;
  assert.equal(f("He holds an ibrik. Ney in hand, he waits."), "He holds a slender copper ewer with a long curved spout. Long reed flute in hand, he waits.");
  assert.equal(f("She lifts an old cezve."), "She lifts an old small long-handled copper coffee pot.");
});

test("kolun ve yakanın kumaşı üstteki giysininkidir (232. deneme)", () => {
  const f = (m, karakter = "A man in his 40s, wearing a long navy blue canvas jacket with a stiff collar, dark grey cotton trousers, and worn brown leather boots") => kolKumasi({ karakter, sahneler: [{ prompt: m }] }).sahneler[0].prompt;
  assert.equal(f("The worn brown leather of his sleeves is visible as he holds them."), "The navy blue canvas of his sleeves is visible as he holds them.");
  for (const m of ["The navy blue canvas of his sleeves ripples.", "The worn brown leather of his boots creaks."]) assert.equal(f(m), m);
  const deri = "The leather of his collar shines.";
  assert.equal(f(deri, "A pilot, wearing a brown leather jacket and wool trousers"), deri);
  assert.equal(f(deri, "A man in simple clothes"), deri);
});

test("yırtık ayakkabısını diken onu ayağından çıkarır, oturur, kucağında diker (79. deneme)", () => {
  const f = (m, karakter = "A man in his late 70s, wearing worn brown leather boots") => ayagindakiniDiken({ karakter, sahneler: [{ prompt: m }] }).sahneler[0].prompt;
  assert.equal(f("He kneels on the wet cobblestones, pulling a thick needle through the leather of his boot. Rain falls."), "He sits on the wet cobblestones, pulling a thick needle through the leather of his boot. The torn boot is off his foot and lies across his lap, his bare foot tucked under his other leg. Rain falls.");
  for (const m of ["He sits at the workbench, pulling a needle through the leather of his boot.", "He kneels on the sand, his boots sinking, sewing the torn sail.", "She kneels beside the boy, tying his shoe."]) assert.equal(f(m), m);
});

test("kürek iki elle birlikte çekilir, adı söylenen eşya aynı cümlede ikinci eşya olmaz (233. deneme)", () => {
  const f = (m, nesne = { ad: "the red cap", tarif: "a small bright red wool cap" }) => kurekIkiElle({ nesne, sahneler: [{ prompt: m }] }).sahneler[0].prompt;
  assert.equal(f("Soaked, she rows the heavy wooden oars hand over hand, her shoulders heaving."), "Soaked, she rows the heavy wooden oars with both hands together, her shoulders heaving.");
  assert.equal(f("Clutching the red cap, she pulls the small object from the surging water."), "Clutching the red cap, she pulls it from the surging water.");
  assert.equal(f("He hauls the amber sailor's rope hand over hand, shoulders heaving, tightening the knot around the oak bark."), "He pulls the loose end of the amber sailor's rope hard with both hands, tightening the knot around the oak bark.");
  for (const m of ["He hauls the rope hand over hand.", "She lifts the small object from the sand.", "He rows the boat toward the cliffs."]) assert.equal(f(m), m);
});

test("sürü çoğul yazılır, sahibiyle anılan tek köpek tek kalır (116, 45. denemeler)", async () => {
  const { olaydakiHayvan } = await import("../video/telegram/anlasilir.js");
  const f = (olay, ikinci = null) => olaydakiHayvan({ karakter: "A 12-year-old girl, slight build, wearing a long ochre linen tunic", ikinci, dunya: "A low stone corral on a hill.", sahneler: [{ olay, prompt: "She leans hard against the wind, arm stretched out. Dust swirls around her legs." }] }).sahneler[0].prompt;
  assert.match(f("Kız değneğiyle koyunları sürerken rüzgâr sertleşir.", { ad: "the sheep", tarif: "a flock of cream wool sheep" }), /The sheep stay close beside her, all of them in the frame\./);
  assert.match(f("Kız değneğiyle koyunları sürerken rüzgâr sertleşir."), /Several sheep [a-z ]+ her, all of them in the frame\./);
  assert.match(f("Kız ve köpekleri rüzgâra karşı yürür.", { ad: "the dog", tarif: "a medium-sized golden retriever" }), /The dog [a-z ]+ her, its whole body in the frame\./);
});

test("suda traktör süren beline kadar suda değildir, su tekerleğin yarısındadır (236. deneme)", () => {
  const f = (m, dunya = "The flooded village. The water is chest-deep, carrying heavy debris.") => { const x = sudaSuren({ karakter: "A 45-year-old man", dunya, sahneler: [{ prompt: m }] }); return [x.sahneler[0].prompt, x.dunya]; };
  assert.deepEqual(f("Waist-deep in the water, he steers the tractor through the surging current. The water stays around his waist and hides his legs. He grips the wheel."), ["He steers the tractor through the surging current. The water reaches halfway up the tractor's wheels and leaves him dry on the high seat. He grips the wheel.", "The flooded village. The water reaches halfway up the tractor's wheels, carrying heavy debris."]);
  assert.match(f("Chest-deep in the brown water, she rides the grey horse toward the bank.")[0], /^She rides the grey horse toward the bank\. The water reaches the horse's belly/);
  for (const m of ["Waist-deep in the water, he pushes the tractor toward the bank.", "He steers the tractor along the dry road."]) assert.equal(f(m)[0], m);
});

test("atıyla ekmek taşıyan fırıncı: at tarifini alır ve bütün görünür, cümle yarım kalmaz, kardan kopuk el çıkmaz (237. deneme)", () => {
  const f = (m, ikinci = null) => gorunmeyenAmac({ karakter: "A man in his 40s", ikinci, sahneler: [{ prompt: m }] }).sahneler[0].prompt;
  assert.equal(f("He pulls a thick, worn dark brown blanket from the horse's back over the bread to trap the heat. His shoulders relax, eyes softening as he sees a small child's hand reaching out from a snow drift."), "He pulls a thick, worn dark brown blanket from the horse's back over the bread. His shoulders relax, eyes softening.");
  for (const m of ["She pulls the thick blanket closer to the warmth, the cat emerging.", "He holds his hands to the warmth of the fire.", "He blows on the coals to keep the heat of the forge steady."]) assert.equal(f(m), m);
  assert.match(f("He gasps as he sees the boy's hand reaching out from the rubble.", { ad: "the boy", tarif: "a boy of eight" }), /the boy's hand/);
  const at = atiTarifle({ karakter: "A man in his 40s", ikinci: null, sahneler: [{ olay: "Fırıncı atını ilerletir.", prompt: "He trudges on. The horse's heavy hooves sink deep." }, { olay: "Fırıncı atıyla yürür.", prompt: "He walks. The horse's thick brown fur is matted with frost." }] }, "Atıyla ekmek taşıyan fırıncı").ikinci;
  assert.equal(at.ad, "the horse"); assert.match(at.tarif, /brown coat and a long flowing mane/); assert.ok(at.tarif.split(/\s+/).length > 8, at.tarif);
  const yan = [{ ad: "the horse", insan: false }], k = (m) => kimlerKadrajda(m, "him", yan).split(/(?<=\.)\s+/).at(-1);
  assert.equal(k("He trudges through the snow. The horse's heavy hooves sink deep into the powder. Three-quarter front tracking shot showing the whole face, 35mm lens, eye-level, moving with him at walking speed."), "Medium wide tracking shot from the side, moving beside him at walking speed, eye-level, him and the horse both whole in the frame.");
  assert.equal(k("He pulls a blanket from the horse's back over the bread. Waist-up medium shot, 35mm lens, eye-level, slow push-in."), "Medium wide shot, eye-level, gentle push-in, him and the horse both whole in the frame.");
  assert.match(k("He rides on, one hand on the horse's neck. Waist-up medium shot, 35mm lens, eye-level."), /^Waist-up/);
});

test("son unuyla hamur yoğuran kadın: karede hamur vardır, şöminenin yerinde tandır durur (238. deneme)", () => {
  const K = "Yaşlı bir kadın köy evinde son unuyla yoğurduğu hamuru sıcak tandıra yapıştırır", D = "Interior of a cottage. The wooden table stands on the left, the stone hearth stands on the right.";
  const p = gomuluTandir({ dunya: D, sahneler: [{ prompt: "She presses the dough onto the hot tandoor inner wall. The flour jar sits on the left, the stone hearth stands on the right. Warm light glows from the hearth." }] }, K);
  assert.equal(p.dunya, "Interior of a cottage. The wooden table stands on the left, the round clay tandoor, sunk into the floor with its glowing mouth facing up, lies on the right.");
  assert.equal(p.sahneler[0].prompt, "She presses the dough onto the hot tandoor inner wall. The flour jar sits on the left. Warm light glows from the tandoor.");
  const ayni = { dunya: D, sahneler: [{ prompt: "She stirs the pot over the hearth." }] };
  assert.deepEqual(gomuluTandir(ayni, K), ayni);
  const un = "She gathers the last white grains of flour from the bottom of the flour jar with her trembling hands. Her eyes stay on the dough.";
  const h = (olay, prompt = un, dunya = D) => hamurElde({ dunya, sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  assert.equal(h("Yaşlı kadın son parçaları toplayıp hamur yoğurur."), "She kneads a small round of dough on the table with both palms, the empty flour jar open beside it. Her eyes stay on the dough.");
  assert.equal(h("Kadın hamur yoğuruyor.", "He scoops flour. He waits.", "A kitchen."), "He kneads a small round of dough on the floured board with both palms. He waits.");
  for (const [o, q] of [["Kadın kavanozun dibindeki unu toplar.", un], ["Kadın yoğurt yapar.", un], ["Kadın hamur yoğurur.", "She kneads the flour and water."], ["Kadın hamur yoğurur.", "She wipes her brow."], [undefined, un]]) assert.equal(h(o, q), q);
  assert.deepEqual(hamurElde({ sahneler: [] }), { sahneler: [] });
  const b = islemciMs();
  for (const x of ["the stone hearth stands on the right, ", "She gathers flour from the jar ", "golden light "]) { gomuluTandir({ dunya: `${D} ${x.repeat(3000)}`, sahneler: [{ prompt: `tandoor ${x.repeat(3000)}` }] }, K); h("hamur yoğurur", x.repeat(3000)); }
  assert.ok(islemciMs() - b < 3000);
});

test("dikilen çitse çizme ayakta kalır, atı yedekleyen eyerde değildir, yakanın kumaşında artikel kalmaz (1002 denetimi)", () => {
  const a = (m) => ayagindakiniDiken({ karakter: "A man in his late 70s, wearing worn brown leather boots", sahneler: [{ prompt: m }] }).sahneler[0].prompt;
  for (const x of ["He stands in the field, mending the fence, mud on his boots.", "He stands by the net, sewing the torn mesh, his rubber boots in the water.", "He crouches and patches the tire, his boots muddy.", "She kneels on a patch of grass, her shoes wet with dew.", "He sits sewing his coat beside her boots.", "He kneels, pulling the thread through the net over his boots."]) assert.equal(a(x), x);
  for (const x of ["He kneels on the stones, pulling a thick needle through the leather of his boot.", "She sits by the wall, stitching the torn sole of her shoe.", "He crouches, sewing the sole back onto his old boot.", "He sits on the step, mending his torn leather boots."]) assert.match(a(x), /is off (?:his|her) foot and lies across/, x);
  const su = (m) => sudaSuren({ dunya: "A river.", sahneler: [{ prompt: m }] }).sahneler[0].prompt;
  for (const x of ["Knee-deep in the river, she guides the horse across.", "Waist-deep in the water, he drives the ox forward.", "Knee-deep in the water, he guides the cart toward the bank."]) assert.equal(su(x), x);
  assert.equal(su("Knee-deep in the river, she rides the horse across."), "She rides the horse across. The water reaches the horse's belly and leaves her dry in the saddle.");
  assert.match(su("Waist-deep in the water, he guides the tractor through the current."), /^He guides the tractor .* halfway up the tractor's wheels/);
  const k = (karakter, m) => kolKumasi({ karakter, sahneler: [{ prompt: m }] }).sahneler[0].prompt;
  assert.equal(k("A man in his 40s, wearing a leather jacket over a grey wool sweater", "The cotton of his collar is wet."), "The leather of his collar is wet.");
  const h = (olay) => hamurElde({ dunya: "A kitchen table.", sahneler: [{ olay, prompt: "She takes the bag of flour from the shelf." }] }).sahneler[0].prompt;
  for (const x of ["Kadın un alır, hamur yoğuracak.", "Kadın hamur yoğurmak için un alır.", "Kadın hamuru yoğurmadan bekler."]) assert.equal(h(x), "She takes the bag of flour from the shelf.");
  assert.match(h("Kadın hamuru yoğurmaya başlar."), /^She kneads/);
  const b = islemciMs();
  for (const x of ["sewing the torn the torn ", "mending his old ", "needle through the sole of the sole of "]) a(`He kneels ${x.repeat(4000)}`);
  assert.ok(islemciMs() - b < 3000);
});

test("çocuk ayakkabısı kırık çocuk diye okunmaz, biten iş finalde sağlamdır (239. deneme)", () => {
  const p = cocukBoyu({ dunya: "The broken child shoe lies on a low workbench.", nesne: { ad: "the broken child shoe", tarif: "a small brown leather shoe" }, sahneler: [{ prompt: "He sews the child leather boots. The child stands by the shoe rack." }] });
  assert.equal(p.nesne.ad, "the broken child-sized shoe"); assert.match(p.dunya, /broken child-sized shoe lies/);
  assert.equal(p.sahneler[0].prompt, "He sews the child-sized leather boots. The child stands by the shoe rack.");
  for (const x of ["The child's shoe is wet.", "A child shows his shoe.", "The child hats seller waves."]) { if (!/hats/.test(x)) assert.equal(cocukBoyu({ sahneler: [{ prompt: x }] }).sahneler[0].prompt, x); }
  const film = (son) => halDegisen({ nesne: { ad: "the broken child-sized shoe", tarif: "a small worn brown leather shoe" }, sahneler: [{ olay: "Dede iri iğneyi kalın deriden geçirir.", prompt: "He pushes a needle through the broken child-sized shoe." }, { olay: "Dede mumlu ipi çekip düğümü sıkar.", prompt: "He pulls the waxed thread on the broken child-sized shoe." }, { olay: son, prompt: "He polishes the broken child-sized shoe with a cloth." }] });
  assert.equal(film("Dede biten ayakkabıyı eliyle silip parlatır.").sahneler[2].prompt, "He polishes the child-sized shoe with a cloth.");
  assert.equal(film("Dede diktiği ayakkabıyı çocuğa uzatır.").nesne.ad, "the child-sized shoe");
  assert.match(film("Biten mumun ışığında dede ayakkabıyı siler.").sahneler[2].prompt, /broken child-sized shoe/);
  assert.match(film("Dede biten ayakkabının kopan bağına bakar.").sahneler[2].prompt, /broken child-sized shoe/);
});

test("konunun yanında saydığı yoldaş ilk sahnede de görünür, sürpriz olan canlı baştan gösterilmez (242. deneme)", () => {
  const film = (konu, ilk, ek = {}) => yoldasBastan({ dunya: "A steep cobblestone street.", ikinci: { ad: "the dog", tarif: "a medium-sized golden retriever" }, ucuncu: { ad: "the grandson", tarif: "a 7-year-old boy" }, kurgu: { final: "Çünkü köpeğinin tekerleklerin altında kalmasından korkuyordu.", ipucu: "Yokuşun başında havlayan köpek", ...ek }, sahneler: [{ prompt: `${ilk} Soft light. Medium wide shot, eye-level.` }, { prompt: "He wedges a stone under the wheel." }, { prompt: "The dog nuzzles his leg, the grandson stands beside him.", seslendirme: "Çünkü köpeğinden korkuyordu!" }] }, konu).sahneler[0].prompt;
  const K = "Yaşlı bir oduncu, torunu ve köpeğiyle yokuştan kayan arabayı durdurur";
  assert.equal(film(K, "He runs down the slope toward the cart."), "He runs down the slope toward the cart. Soft light. The dog runs right behind him. Medium wide shot, eye-level.");
  assert.match(film(K, "He kneels by the wheel.", { final: "Çünkü torununu koruyordu.", ipucu: "" }), /The (?:dog sits|grandson crouches) beside him\./);
  assert.match(film("Kız köpeği ile ormanda yürür", "She walks along the path."), /The dog walks beside her\./);
  for (const [konu, ilk, ek] of [["Yaşlı oduncu yokuştan kayan arabayı durdurur", "He runs down the slope."], [K, "He runs down the slope with the dog."], [K, "He rows the small boat."], ["Kayıp köpeğiyle kavuşan dede", "He walks down the road."], [K, "He runs down the slope.", { final: "Aslında arabanın içinden yavru köpek çıktı." }], ["Torunuyla telefonda konuşan dede", "He sits by the window."]])
    assert.equal(film(konu, ilk, ek), `${ilk} Soft light. Medium wide shot, eye-level.`, konu);
});

test("onarılan sapıysa da karede çalgının bütünü durur, burgusunu çeviren çalgıyı tutar (240. deneme)", () => {
  const film = (ad, tarif, ...m) => butunCalgi({ dunya: `The ${ad} lies on the bench.`, nesne: { ad: `the ${ad}`, tarif }, sahneler: m.map((prompt) => ({ prompt })) });
  const p = film("broken long-necked lute neck", "a long dark wood long-necked lute neck with a deep visible crack", "He brushes warm glue on the broken long-necked lute neck.", "He turns the tuning pegs as the first note rings out from the repaired instrument.");
  assert.equal(p.nesne.ad, "the broken long-necked lute");
  assert.equal(p.nesne.tarif, "a wooden string instrument with a small deep pear-shaped body, its long dark wood neck with a deep visible crack");
  assert.equal(p.dunya, "The broken neck of the long-necked lute lies on the bench.");
  assert.deepEqual(p.sahneler.map((x) => x.prompt), ["He brushes warm glue on the broken neck of the long-necked lute.", "He holds the long-necked lute against his chest and turns its tuning pegs as the first note rings out from the repaired long-necked lute."]);
  assert.equal(film("guitar neck", "a thin maple guitar neck", "She slowly tightens the pegs.").sahneler[0].prompt, "She holds the guitar against her chest and slowly tightens its pegs.");
  for (const [ad, tarif] of [["old guitar", "a worn wooden guitar with a long neck"], ["giraffe neck", "a long spotted neck"], ["broken axe handle", "a long wooden axe handle"], ["lute strings", "thin coiled steel strings"]]) assert.equal(film(ad, tarif, `He turns the tuning pegs near the ${ad}.`).sahneler[0].prompt, `He turns the tuning pegs near the ${ad}.`, ad);
});

test("fırına çiğ ekmek girer, pişmiş ekmek çıkar; finalde bekleyen çocuklar karededir (241. deneme)", () => {
  const firin = (prompt, ara = "") => { const x = firinaGiren({ sahneler: [{ prompt, ara }] }).sahneler[0]; return ara ? [x.prompt, x.ara] : x.prompt; };
  assert.deepEqual(firin("She slides the golden-brown, cracked crusty loaves into the glowing stone oven using a long wooden peel. The heavy wooden peel scrapes against the stone floor.", "Macro insert shot of the golden-brown crusty bread, eye-level."), ["She slides the pale, unbaked loaves into the glowing stone oven using a long wooden peel. The heavy wooden peel scrapes over the hot stone inside the oven.", "Macro insert shot of the pale, unbaked bread, eye-level."]);
  assert.equal(firin("He places a crusty round bread in the hot oven."), "He places a pale, unbaked round bread in the hot oven.");
  for (const x of ["She pulls the golden-brown loaves out of the glowing stone oven.", "She slides the raw loaves into the stone oven.", "She puts the warm bread into the basket.", "She slides the golden loaves back into the oven.", "He places the hot bread on the table beside the oven.", "The warm oven glows on the golden bread."]) assert.equal(firin(x), x);
  const son = (olay, prompt, ek = {}) => bekleyenCocuk({ karakter: "An elderly woman in her 70s, slender build.", sahneler: [{ prompt: "She kneads dough." }, { olay, prompt }], ...ek }).sahneler[1].prompt;
  const O = "Ekmekleri bez örtüye saran kadın, kapının önünde bekleyen çocuklara gülümser.", P = "She wraps the hot loaves and smiles toward the door. Soft light. Waist-up medium shot, 50mm lens.";
  assert.equal(son(O, P), "She wraps the hot loaves and smiles toward the door. Two small children in plain wool coats stand in the open doorway, looking up at her. Soft light. Medium wide shot, eye-level, gentle push-in, her and the children both whole in the frame.");
  assert.match(son("Kadın ekmeği sokakta bekleyen küçük çocuğa uzatır.", P), /A small child in a plain wool coat stands two steps away, looking up at her\./);
  for (const [olay, p, ek] of [[O, "She smiles at the children. Waist-up medium shot."], [O, P, { karakter: "A 9-year-old boy with short hair." }], [O, P, { ikinci: { ad: "the girl", tarif: "a little girl in a red coat" } }], ["Kadın ekmeği örtüye sarar.", P], ["Kadın fotoğraftaki bekleyen çocuklara bakar.", P], ["Kadın çocukluğunu bekleyen eve döner.", P]]) assert.equal(son(olay, p, ek), p, olay);
});

test("242. deneme: kişinin çevresinde dönen kamera karede olmayan sırtı ve yanağı uydurtur; kamera usulca yaklaşır, yol alanın yanında gider (38. paket)", () => {
  const dene = (prompt, konu = "Adam köprüyü onarır") => donenKamera({ sahneler: [{ prompt }] }, konu).sahneler[0].prompt;
  assert.equal(dene("He stands panting on the stones. A medium wide shot, the grandson stands beside him, tracking shot slowly circling the group."), "He stands panting on the stones. A medium wide shot, the grandson stands beside him, gentle push-in.");
  assert.equal(dene("She mends it. High-angle wide full-body shot, orbiting the woman as the windmill turns, shallow depth of field."), "She mends it. High-angle wide full-body shot, gentle push-in, shallow depth of field.");
  assert.equal(dene("He works. A slow orbiting shot around the smith, 35mm lens."), "He works. Medium wide shot, gentle push-in, 35mm lens.");
  assert.match(dene("He runs down the slope. A medium wide tracking shot circling him, eye-level."), /tracking shot moving beside/);
  assert.equal(dene("He ties it. Medium shot, slow push-in, orbiting him slowly."), "He ties it. Medium shot, slow push-in.");
  // Dönen kuş, dönen köpek ve konusunda kamerayı kendi söyleyen film olduğu gibi kalır.
  for (const z of ["He looks up. Wide shot, birds circling overhead, gentle push-in.", "He looks. The camera follows the eagle circling above the valley.", "A gull circles the lighthouse, wide shot.", "The dog circles around him. Medium wide shot, eye-level."]) assert.equal(dene(z), z);
  assert.equal(dene("He works. The camera circles slowly around him.", "Kamera adamın çevresinde döner"), "He works. The camera circles slowly around him.");
});

test("243. deneme: kayan araba durduktan sonra kaymaz, tekere kaya fırlatılmaz, adıyla anılan kahramanın yoldaşı da baştan görünür (39. paket)", () => {
  const A = "the sliding cargo cart", p = akanEsya({ dunya: "A steep stone street.", nesne: { ad: A, tarif: "a heavy wooden cart" }, sahneler: [{ prompt: "He watches the sliding cargo cart." }, { prompt: "He grabs a stone, eyes on the sliding cargo cart." }, { prompt: "The sliding cargo cart shakes and settles against the stone. He runs toward the stopped sliding cargo cart." }] });
  assert.equal(p.nesne.ad, "the cargo cart");
  assert.match(p.sahneler[0].prompt, /the sliding cargo cart/);
  assert.equal(p.sahneler[2].prompt, "The cargo cart shakes and settles against the stone. He runs toward the stopped cargo cart.");
  for (const ad of ["the flying carpet", "the sliding door", "the rolling pin", "the spinning top", "the cargo cart"]) { const q = { nesne: { ad }, sahneler: [{ prompt: "He looks." }, { prompt: `${ad} stops.` }] }; assert.equal(akanEsya(q).nesne.ad, ad); }
  const it = (m) => tekereIten({ sahneler: [{ prompt: m }] }).sahneler[0].prompt;
  assert.equal(it("He hurls the heavy stone forcefully toward the approaching wheel. Dust rises."), "He shoves the heavy stone in front of the wheel from the side with both hands. Dust rises.");
  for (const z of ["He throws the small stone into the river.", "He throws the rope toward the wheel.", "He wedges the stone under the wheel."]) assert.equal(it(z), z);
  const Y = (prompt, ek = {}) => yoldasBastan({ karakter: "A man in his late 40s.", ikinci: { ad: "the son", tarif: "a 7-year-old boy" }, ucuncu: { ad: "the dog", tarif: "a golden retriever" }, nesne: { ad: A }, kurgu: { final: "Çünkü yüklerin içindeki oğlunun en sevdiği oyuncağı koruması gerekiyordu" }, sahneler: [{ prompt }, { prompt: "He runs, the son beside him, the dog near them." }], ...ek }, "Yorgun bir kervancı, oğlu ve köpeğiyle kayan yük arabasını taşla durdurur.").sahneler[0].prompt;
  assert.equal(Y("The tired merchant watches the sliding cargo cart. Medium wide shot, eye-level."), "The tired merchant watches the sliding cargo cart. The son stands a step behind him. Medium wide shot, eye-level.");
  assert.equal(Y("The sliding cargo cart stands on the road. Medium wide shot, eye-level."), "The sliding cargo cart stands on the road. Medium wide shot, eye-level.");
  for (const x of ["The old bridge stands over the river.", "The iron gate stands open.", "The stone house stands at the top.", "The brown donkey pulls the cargo cart.", "The black horse runs ahead.", "The lighthouse stands on the cliff."]) assert.equal(Y(`${x} Medium wide shot, eye-level.`), `${x} Medium wide shot, eye-level.`);
  for (const x of ["The old man stands by the cart.", "The weary shepherd holds the lantern.", "The young woodcutter walks uphill."]) assert.match(Y(`${x} Medium wide shot, eye-level.`), /The son (?:stands|walks)/, x);
});

test("244. deneme: çamura saplanan eşek kurtulana dek batmış görünür, üstüne basılan tahta avuç kadar değildir (40. paket)", () => {
  const T = (ad, tarif, prompt) => ustuneBasilan({ nesne: { ad, tarif }, sahneler: [{ prompt: "He kneels." }, { prompt }] }).nesne.tarif;
  assert.equal(T("the wooden pieces", "flat rectangular wooden pieces, light tan pine texture, worn edges, palm-sized", "The donkey steps onto the wooden pieces, lifting its hooves."), "flat rectangular wooden pieces, light tan pine texture, worn edges, each as long as a man's arm and wide enough to stand on");
  for (const [ad, tarif, prompt] of [["the wooden pieces", "small wooden pieces, palm-sized", "He glues the wooden pieces together."], ["the wooden horse", "a palm-sized wooden horse", "He steps toward the wooden horse."], ["the chess pieces", "palm-sized chess pieces", "He sets the chess pieces on the board."], ["the wooden planks", "long flat planks", "The donkey steps onto the wooden planks."]]) assert.equal(T(ad, tarif, prompt), tarif);
  const S = (konu, ...prompts) => saplananHayvan({ ikinci: { ad: "the donkey", tarif: "a small donkey" }, sahneler: prompts.map((prompt) => ({ prompt })) }, konu).sahneler.map((x) => x.prompt);
  const K = "Genç bir dağ rehberi, çamura batmış bir orman yolunda çamura saplanan eşeğin önüne tahta parçaları döşeyip onu çıkarıyor.";
  const y = S(K, "He kneels, placing the pieces in front of the donkey. His eyes are fixed on the donkey's front hooves.", "He pulls the donkey's rope.", "The donkey steps onto the pieces.");
  assert.equal(y[0], "He kneels, placing the pieces in front of the donkey. The donkey stands sunk to its belly in the thick mud, its legs out of sight. His eyes are fixed on the donkey's head.");
  assert.match(y[1], /^He pulls the donkey's rope\. The donkey stands sunk to its belly/);
  assert.equal(y[2], "The donkey steps onto the pieces.");
  assert.deepEqual(S(K, "He pulls the rope. The donkey, sunk in the mud, lifts its head.", "The donkey climbs out of the mud.", "He hugs the donkey."), ["He pulls the rope. The donkey, sunk in the mud, lifts its head.", "The donkey climbs out of the mud.", "He hugs the donkey."]); // zaten yazılmış, sonra kurtulmuş
  assert.deepEqual(S("Eşeğiyle çamurlu yolda yürüyen adam", "He leads the donkey.", "He rests."), ["He leads the donkey.", "He rests."]);
  assert.match(S("Kara saplanan atını kurtaran postacı", "He digs beside the donkey.", "He rests.")[0], /in the thick snow/);
});

test("245. deneme: kaçak vagon çalınmış değil başıboştur, finalde çıkan yavru kadrajda sayılır (40. paket)", () => {
  const V = (konu, prompt) => kacakArac({ dunya: "A track.", nesne: { ad: "the stolen wagon", tarif: "a stolen coal wagon" }, sahneler: [{ prompt }] }, konu);
  const y = V("Kadın, kaçak vagonu el freniyle uçurumun başında durdurur.", "She runs toward the speeding stolen wagon. Stolen coal wagon wheels grind.");
  assert.equal(y.sahneler[0].prompt, "She runs toward the speeding runaway wagon. Runaway coal wagon wheels grind.");
  assert.equal(y.nesne.ad, "the runaway wagon");
  for (const konu of ["Çalınan arabasını arayan adam", "Hırsızın kaçtığı kaçak arabayı durduran polis", "Arabasını yıkayan adam"]) assert.equal(V(konu, "He finds the stolen car.").sahneler[0].prompt, "He finds the stolen car.", konu);
  assert.equal(V("Kaçan atı yakalayan çocuk", "He holds the stolen ring. The stolen horse rears.").sahneler[0].prompt, "He holds the stolen ring. The runaway horse rears.");
  const S = "She leans against the wagon. A small, trembling puppy pokes its head through the gap. Waist-up medium shot, eye-level, gentle push-in, the whole face and both hands in the frame.";
  assert.match(gelenKadrajda(S, "the puppy", "her"), /gentle push-in, her whole face and the puppy both in the frame\.$/);
  for (const [m, ad] of [[S.replace("A small, trembling puppy pokes its head through the gap.", "She remembers the puppy."), "the puppy"], [S.replace("the whole face and both hands in the frame", "her and the puppy both whole in the frame"), "the puppy"], [S.replace(/puppy/g, "horse"), "the horse"]]) assert.equal(gelenKadrajda(m, ad, "her"), m);
});

test("247. deneme: torunuyla yapılan iş torunla kavgaya dönmez, reçelin içinden kâğıt çıkmaz (40. paket)", () => {
  const konu = "Yaşlı adam, ölen eşinin son reçelini torunuyla açar", savas = "Eşinin son reçelini açmak için torunuyla savaşıyordu!";
  assert.equal(yoldasaKarsi(konu, ["Peki neden bu kadar sıkıydı?", savas]), savas);
  for (const [k, x] of [[konu, "Adam, torununun elinden kavanozu sertçe çekerek açmaya çalışır."], ["Kadın kızıyla ekmek yapar", "Kızının elinden hamuru kapar."], ["Adam oğluyla tekne yapar", "Oğluyla savaşıyordu."]]) assert.equal(yoldasaKarsi(k, [x]), x);
  for (const [k, x] of [[konu, "Torununun elinden tutup mutfağa yürür."], ["Dede torunuyla uçurtma yapar", "Torununun elinden ipi alıp düğümler."], ["Adam oğluyla tekne yapar", "Oğluyla fırtınaya karşı savaşır."], ["Adam oğluyla tekne yapar", "Oğluyla birlikte mücadele eder."], ["Adam kardeşiyle kavga eder", "Kardeşiyle dövüşür."], ["Kız köpeğiyle oynar", "Köpeğinin ağzından topu kapar."], ["Kadın eşiyle dans eder", "Eşyayla boğuşan hamal geçer."]]) assert.equal(yoldasaKarsi(k, [x]), "", x);
  const dusen = "Kapak aniden açılırken içinden küçük bir kağıt parçası yere düşer.";
  assert.equal(yiyecektenKagit(konu, ["Torun kavanozu tutar.", dusen]), dusen);
  assert.ok(yiyecektenKagit("Nine reçel yapar", ["Reçel kavanozunun dibinde eski bir not durur."]));
  for (const [k, x] of [["Nine reçel yapar", "Kutunun içinden reçelin tarifini yazan kâğıt çıkar."], ["Nine reçel yapar", "Kapağın altındaki bezin içinden katlanmış not çıkar."], ["Nine reçel yapar", "Çekmecenin içinden bir mektup alır, kavanozu kapatır."], ["Reçelin içinden mektup çıkan adam", "Kavanozun içinden mektup çıkar."], ["Denize atılan kavanoz", "Kavanozun içinden mektup çıkar."]]) assert.equal(yiyecektenKagit(k, [x]), "", x);
});

test("246. deneme: sırta alınan canlı yere inene kadar her sahnede oradadır (40. paket)", () => {
  const KAM = " A medium wide shot, 50mm lens.", kur = (karakter, ad, olaylar, cumle, konu = "") => omuzdakiCanli({ karakter, ikinci: { ad, tarif: "small" }, sahneler: olaylar.map((olay, i) => ({ olay, prompt: cumle[i] + KAM })) }, konu).sahneler.map((x) => x.prompt);
  const ADAM = "An elderly man in his 70s, blue coat.";
  const [a, b, c] = kur(ADAM, "the dog", ["Balıkçı sırtındaki köpeği dik yokuşta taşır", "Torunu elinden tutarak eşlik eder", "Köpeği torununun kucağına bırakır"],
    ["The elderly man leans forward, both of his arms wrapped around the dog to support its weight while climbing.", "The elderly man climbs, while the boy walks by his side, holding his hand for support.", "The elderly man lowers the dog into the boy's arms."]);
  assert.match(a, /both his hands holding the dog's legs in front of his chest while climbing\. The dog lies across the elderly man's shoulders/);
  assert.match(b, /one hand resting on his elbow\. The dog lies across the elderly man's shoulders, behind the neck/);
  assert.equal(c, "The elderly man lowers the dog into the boy's arms." + KAM);
  assert.match(kur(ADAM, "the son", ["Adam oğlunu sırtında taşır", "Yamacı tırmanır", "Oğlunu yatağa bırakır"], ["He carries the son on his back.", "He climbs the steep slope.", "He lays the son on the bed."])[1], /The son rides on his back, both arms around the neck\. A medium wide shot/);
  for (const [k, ad, o, x] of [["A large brown dog, thick fur.", "the boy", ["Köpek çocuğu sırtında taşır", "Koşar"], ["The dog runs.", "It runs."]], [ADAM, "the grandson", ["Torunu sırtında çantayla yürür", "Koşar"], ["He walks.", "He runs."]],
    [ADAM, "the dog", ["Adam atının sırtında köpeğiyle gider", "Koşar"], ["He rides.", "He runs."]], [ADAM, "the child", ["Çocuğu atın sırtına bindirir", "Yürür"], ["He lifts the child.", "He walks."]], [ADAM, "the dog", ["Köpeğin sırtını okşar", "Yürür"], ["He strokes the dog.", "He walks."]]])
    assert.deepEqual(kur(k, ad, o, x), x.map((y) => y + KAM), o[0]);
});

test("248. deneme: köpek dedenin çocukluğundan kalmaz, elini uzatan dede köpeği indirmez, omuzdaki köpek tarifte ve yüz çekiminde kalmaz (40. paket)", () => {
  const konu = "Genç dağcı, dedesi ve köpeğiyle eski kentin taş sokağında incinen köpeği sırtında dik yokuşa çıkarır.", KAM = " Close-up of the face, handheld shot.";
  for (const [k, x] of [[konu, "Çünkü köpek dedesinin çocukluktan kalan tek hatırasıydı!"], ["Yaşlı kadın kedisini arar", "Kedisi kırk yıldır yanındaydı."]]) assert.equal(cocukluktanHayvan(k, ["Yokuş dikti.", x]), x);
  for (const [k, x] of [["Yaşlı adam", "Köpeğin tasması çocukluğundan kalmaydı."], ["Yaşlı adam", "Çocukluğundan kalan oyuncak köpeği buldu."], ["Genç kız", "Kedisi çocukluğundan beri yanındaydı."], ["Yaşlı adam", "Kaplumbağa çocukluğundan beri yanındaydı."], ["Yaşlı çoban", "Elli yıllık çoban koyunları kurtardı."], ["Yaşlı çoban", "Kırk yıldır koyunları otlatıyordu."], ["Yaşlı adam", "Çocukluk arkadaşı köpeği kurtardı."]]) assert.equal(cocukluktanHayvan(k, [x]), "", x);
  const p = omuzdakiCanli({ karakter: "A man in his late 20s, navy jacket.", ikinci: { ad: "the grandfather", tarif: "an elderly man" }, ucuncu: { ad: "the dog", tarif: "a small golden retriever with matted fur, lying resting on shoulders." }, sahneler: [
    { olay: "Dağcı incinen köpeği iki omzunun üstüne yerleştirip yokuşa eğilir.", prompt: "The young climber leans forward, both of his arms wrapped around the dog on his shoulders, climbing." + KAM },
    { olay: "Dağcı yokuşu tırmanırken dedesi yukarıdan ona elini uzatır.", prompt: "The young climber struggles upward while the grandfather reaches down from above." + KAM },
    { olay: "Dağcı yokuşun sonunda dedesine kavuşur.", prompt: "He pulls the grandfather and the dog close, one arm around each of them." + KAM }] }, konu), m = p.sahneler.map((x) => x.prompt);
  assert.equal(p.ucuncu.tarif, "a small golden retriever with matted fur.");
  assert.match(m[0], /both his hands holding the dog's legs in front of his chest, climbing\. The dog lies across the young climber's shoulders, behind the neck/);
  assert.match(m[1], /The dog lies across the young climber's shoulders[^]*Medium wide shot, handheld shot\.$/);
  assert.equal(m[2], "He pulls the grandfather and the dog close, one arm around each of them." + KAM);
});

test("249. deneme: gözümüzün önünde saklanan eşya finalde başka şeye dönüşmez (40. paket)", () => {
  const konu = "Yaşlı muhafız mühürlü sandığı ağır bir çuvalın altına gizler", sakli = ["Muhafız mühürlü sandığı iter ve ağır bir çuvalı üzerine çeker.", "Muhafız çuvalı düzeltir."].map((olay) => ({ olay }));
  const final = "Aslında çuvalın altına sakladığı şey mühür değil, köpeğin yatağıydı";
  assert.equal(saklananDegisir(konu, { final }, [...sakli, { olay: "Çuvalı kaldırır." }]), final);
  assert.equal(saklananDegisir(konu, {}, [...sakli, { olay: "Çuvalı kaldırır ve altından mühür yerine köpeğin yatağı çıkar." }]), "Çuvalı kaldırır ve altından mühür yerine köpeğin yatağı çıkar.");
  for (const [k, f, o] of [
    [konu, "Aslında sandığı yağmurdan değil, hırsızdan saklıyordu", sakli], // neden sakladığını söyler
    ["Çocuk sandığın içinde altın yerine mektup bulur", "Aslında içinden altın değil, mektup çıktı", sakli],
    ["Balıkçı ağını çeker", "Aslında içindeki balık değil, küçük bir kediydi", [{ olay: "Balıkçı ağı çeker." }, { olay: "Ağ ağırlaşır." }]],
    ["Kız kutuyu açar", "Aslında içindeki kolye değil, eski bir düğmeydi", [{ olay: "Kız kutuyu toprağa gömer." }, { olay: "Kutuyu çıkarır." }]],
    ["Arıcı kovanı örter", "Aslında arıcı kovanı değil, ormanı koruyordu", [{ olay: "Arıcı kovanı örter." }]],
  ]) assert.equal(saklananDegisir(k, { final: f }, [...o, { olay: "Gülümser." }]), "", f);
  assert.equal(saklananDegisir("", null, null), "");
});

test("249. deneme: yağmur başlayınca dünyada yaklaşan tozlu fırtına yazmaz, tarif o anki titremeyi taşımaz (40. paket)", () => {
  const YER = "Narrow stone streets of an old city. The fountain stands on the right. Afternoon with a heavy, muted grey sky, approaching storm with wind-blown dust. The chest lies on the left.", KAM = " A medium wide shot, 50mm lens.";
  const film = (dunya, ...x) => ({ dunya, sahneler: x.map(([olay, prompt]) => ({ olay, prompt: prompt + KAM })) });
  const p = film(YER, ["Sandığı iter", "He pushes the chest."], ["Şiddetli yağmur altında çuvalı örter", "He pulls the sack over the chest."], ["Yağmur dindiğinde çuvalı kaldırır", "He lifts the sack. The dog looks up."]), q = yaklasanYagis(p);
  assert.equal(q.dunya, "Narrow stone streets of an old city. The fountain stands on the right. Afternoon with a heavy, muted grey sky. The chest lies on the left.");
  assert.equal(q.sahneler[2].prompt, "He lifts the sack. The rain has passed, the air is still. The dog looks up." + KAM);
  assert.equal(q.sahneler[0].prompt, p.sahneler[0].prompt);
  // Yağmuru yalnız sahnenin metni de söyleyebilir; iki kez çağrılınca sonuç aynıdır.
  assert.doesNotMatch(yaklasanYagis(film(YER, ["İter", "He pushes."], ["Örter", "Raindrops strike the stone floor."])).dunya, /storm/);
  assert.doesNotMatch(yaklasanYagis(film(YER, ["İter", "He pushes."], ["Örter", "Raindrops strike the stone floor."])).dunya, /storm/);
  for (const r of [film(YER, ["Sandığı iter", "He pushes the chest."], ["Kapıyı kapatır", "He closes the gate."]), film(YER.replace("approaching storm with wind-blown dust", "dark storm clouds"), ["Yağmur başlar", "Heavy rain falls."]),
    film("A man waits under the approaching storm.", ["Yağmur başlar", "Heavy rain falls."])]) assert.equal(yaklasanYagis(r).dunya, r.dunya);
  const t = (tarif) => anlikTarif({ karakter: "A man in his 60s, blue coat.", ikinci: { ad: "the dog", tarif }, sahneler: [] }).ikinci.tarif;
  assert.equal(t("a medium-sized golden retriever, thick fur, wet nose, and soulful brown eyes, trembling slightly."), "a medium-sized golden retriever, thick fur, wet nose, and soulful brown eyes.");
  assert.equal(t("a large dog, thick wet fur, panting heavily, wearing a red collar."), "a large dog, thick wet fur, wearing a red collar.");
  for (const x of ["a small trembling kitten with grey fur and green eyes", "a small green sprout in a pot, with tiny trembling leaves", "a shivering dog.", "a boy in a shaking carriage with brown hair"]) assert.equal(t(x), x);
});

test("249. deneme: kahramanla aynı öznede sayılan hayvanı ilk sahnede yanındadır (40. paket)", () => {
  const KAM = " A medium wide shot, 50mm lens.", kur = (konu, m, ad = "the dog", kurgu = {}) => yoldasBastan({ karakter: "A man in his late 60s, charcoal tunic.", ikinci: { ad, tarif: "a golden dog" }, kurgu, sahneler: m.map((prompt) => ({ prompt: prompt + KAM })) }, konu).sahneler.map((x) => x.prompt);
  const M = ["He pushes the chest toward the alley.", "He covers the chest. The dog shivers beside him.", "He lifts the sack. The dog looks up at him."];
  assert.equal(kur("Eski kentte yaşlı bir muhafız ve sadık köpeği, yağmurdan kaçmak için sandığı gizler", M)[0], "He pushes the chest toward the alley. The dog stands a step behind him." + KAM);
  for (const k of ["Yaşlı muhafız ve torunu sandığı gizler", "Yaşlı adam ve uyuyan köpeği yağmurda kalır", "Yaşlı adam, kaybolan köpeği ve kedisi için yola çıkar", "Muhafız sandığı gizler, komşusu ve köpeği onu izler"]) assert.equal(kur(k, M)[0], M[0] + KAM, k);
});

test("su alan çatlaktan, pervaneden kedi çıkmaz; konuda olmayan hayvan sonda belirmez (canlı clbi6f7x)", () => {
  const konu = "Kırk yaşındaki balıkçı, kayıkta su almayı önlemek için ahşap çatlağına ıslak bez batırır.", iki = [{ olay: "Balıkçı ıslak bezi kayığın çatlağına bastırır." }, { olay: "Bezin üzerine ağır bir tahta koyar." }];
  const son = "Kürek çekerken çatlaktan küçük bir yavru kedi başını çıkarır.", soz = "Islak bez, yavru kediyi suyun içinde gizlice koruyor.";
  assert.equal(sizintidaCanli(konu, {}, [...iki, { olay: son }]), son);
  assert.equal(sizintidaCanli(konu, {}, [...iki, { olay: "Gülümser.", seslendirme: soz }]), soz);
  assert.ok(sizintidaCanli("Balıkçı pervaneye dolanan ağı keser", {}, [{ olay: "Teknenin pervanesindeki ağı keser." }, { olay: "Islak bir kedi yavrusu pervanenin içinden kollarına atlar." }]));
  for (const [k, o] of [["Arkeolog sütunu iter", "Duvardaki çatlaktan yavru kuş başını uzatır."], ["Çocuk pervaneye sıkışan kediyi kurtarır", "Kedi pervaneden çıkar."], ["Balıkçı ağ çeker", "Yavru fok suyun içinde yüzer."], ["Tamirci arabayı açar", "Motorun içinden küçük bir kedi çıkar."]])
    assert.equal(sizintidaCanli(k, {}, [{ olay: "Kayığın çatlağına bakar." }, { olay: o }]), "", o);
  assert.equal(sondaCanli(konu, { ipucu: "Bezdeki kahverengi tüyler" }, [...iki, { olay: son }]), son);
  for (const [k, ip, once, s] of [["Balıkçı ve köpeği", "", "Ağı çeker.", "Köpek kuyruğunu sallar."], ["Bekçi ses duyar", "Karanlıkta parlayan kedi gözü", "Feneri tutar.", "Küçük bir kedi yaklaşır."], ["Terzi dikiş diker", "", "Sepetten miyavlayan kediye bakar.", "Kedi kucağına atlar."],
    ["Çocuk odasını toplar", "", "Yatağın altına bakar.", "Oyuncak kedisini bulur."], ["Kız odasını toplar", "", "Dolabı açar.", "Kedi biblosunu rafa koyar."], ["Balıkçı fırtınada", "", "Ağı çeker.", "Kıyıya ulaşır."], ["Çoban yolda", "", "Yürür.", "Kuzuyu kucağına alır."]])
    assert.equal(sondaCanli(k, { ipucu: ip }, [{ olay: once }, { olay: s }]), "", s);
  assert.equal(sondaCanli("", null, null) + sizintidaCanli("", null, null), "");
});

test("kol ağzındaki ince iz yakaya ya da göğse geçer, beze kedi kılı yazılmaz, kayıktaki su denize dönmez (canlı clbi6f7x)", () => {
  const k = (karakter, konu = "") => kolAgziIzi({ karakter }, konu).karakter;
  assert.equal(k("A man, wearing a faded navy work shirt with a single amber stripe on the left cuff, rugged denim overalls."), "A man, wearing a faded navy work shirt with a wide amber collar, rugged denim overalls.".replace("a wide amber", "a wide amber"));
  assert.equal(k("A man wearing a navy shirt; his shirt features a single cobalt blue stripe on the sleeve."), "A man wearing a navy shirt; his shirt features one wide cobalt blue stripe across the chest.");
  for (const [x, konu] of [["A nurse with a red band around her left sleeve.", "Pazubantlı hemşire"], ["A girl with a violet ribbon tied around her left wrist.", ""], ["A man in a shirt with a red stripe across the chest.", ""], ["A man with a scar on his left forearm.", ""]]) if (!/Pazu/.test(konu)) assert.equal(k(x, konu), x);
  const f = (ad, tarif, prompt, konu = "Balıkçı çatlağı kapatır") => tuysuzEsya({ nesne: { ad, tarif }, sahneler: [{ olay: "Bastırır", prompt }] }, konu), BEZ = "a damp, feather-covered cloth, pale gray with a few brown hairs, slightly frayed at the edges";
  const q = f("the soaked cloth", BEZ, "He presses the cloth. The board rests, the cloth bulging and tiny feathers puffing from its surface. The dog with brown hairs barks.");
  assert.equal(q.nesne.tarif, "a damp cloth, pale gray, slightly frayed at the edges");
  assert.equal(q.sahneler[0].prompt, "He presses the cloth. The board rests, the cloth bulging. The dog with brown hairs barks.");
  for (const [ad, t, konu] of [["the pillow", "a white pillow with a few feathers", ""], ["the soaked cloth", BEZ, "Tüylü bez"], ["the cloth", "a pale gray cloth with frayed edges", ""]]) assert.equal(f(ad, t, "He waits.", konu).nesne.tarif, t);
  const su = (dunya, prompt) => suCekilmez({ dunya, sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(su("A small wooden boat.", "The hull steadies and the rising water recedes back into the sea. He smiles."), "The hull steadies and the water inside the boat lies still. He smiles.");
  assert.equal(su("A sandy beach at low tide.", "The water recedes back into the sea."), "The water recedes back into the sea.");
});

test("yumak bileğe bağlanmaz, bağlayan iplik son karede adıyla kalır, sırığın tek adı vardır, fidan yatmaz (251. deneme)", () => {
  const B = "A man in a green jacket; a ball of bright orange wool yarn is tied around his left wrist.";
  const film = (...m) => ({ karakter: B, dunya: "An open garden. The young sapling lies on the left, a sturdy wooden stick stands on the right.", nesne: { ad: "the wool yarn", tarif: "a thick ball of bright orange wool yarn" }, sahneler: m.map((prompt) => ({ prompt, olay: "", yer: "" })) });
  assert.equal(yumakHalkasi(film("He kneels.")).karakter, "A man in a green jacket; a loop of bright orange wool yarn is tied around his left wrist.");
  for (const k of ["A woman with a ball of wool yarn in her basket.", "A boy; a red silk ribbon is tied around his wrist.", "A man holding a ball of string."]) assert.equal(yumakHalkasi({ ...film("He kneels."), karakter: k }).karakter, k);
  const f = film("He wraps the wool yarn around the sapling and the wooden stick.", "He pulls the wool yarn tight.", "He watches the sapling, now secured to the wooden stick. He smiles.");
  assert.equal(bagiGorunur(f).sahneler[2].prompt, "He watches the sapling, now secured to the wooden stick with the wool yarn. He smiles.");
  // İlk sahnede, ipliği zaten anan sahnede, bağlayıcı olmayan eşyada söz eklenmez.
  for (const g of [film("The sapling is tied to the stick.", "He waits."), film("He holds the wool yarn.", "The sapling is tied to the stick, the yarn taut."), { ...film("He holds the wrench.", "The dog is tied to the post."), nesne: { ad: "the wrench" } }]) assert.deepEqual(bagiGorunur(g).sahneler, g.sahneler);
  const q = fidanDestegi(f, "Genç bir bahçıvan, fırtınada eğilen fidanı yün iplikle sopaya bağlar.");
  assert.match(q.dunya, /The waist-high young sapling stands on the left, a thick wooden stake stands upright in the soil right beside the sapling\./);
  assert.equal(q.sahneler[0].prompt, "He wraps the wool yarn around the sapling and the wooden stake.");
  assert.equal(dikDuran(film("He waits.")).dunya.includes("sapling stands on the left"), true);
});

// 252. yerel deneme: "the bandaged paw" ayrı eşya sanılıyordu, köpek ilk iki sahnede sargısızdı; kardeşle başlayan sahnede "his shoulders" kardeşin omzuydu, son sahnede köpek yere inmişti.
test("sargılı pati hayvanın üstündedir, taşınan hayvan taşıyanın omzunda kalır", () => {
  const KAM = " Medium wide shot, 35mm.", yap = (nesne, ucPrompt) => ({ karakter: "A man in his late 30s, sturdy build, wearing a long charcoal wool coat.", ikinci: { ad: "the little brother", tarif: "a young man in his early 20s, messy blonde hair." }, ucuncu: { ad: "the dog", tarif: "a medium-sized golden retriever with thick honey-colored fur." }, nesne, sahneler: [
    { olay: "Yorgun gezgin sırtındaki köpeği taşırken dik yokuşu tırmanır.", prompt: "The weary traveler climbs the steep incline toward the top." + KAM },
    { olay: "Gezginin kardeşi gezginin yanına gelir.", prompt: "The little brother approaches the traveler from the bottom of the hill. His expression shifts to deep concern." + KAM },
    { olay: "Kardeşi, gezginin omzunun üstünde hareketsiz yatan köpeğin sargılı patisini fark eder.", prompt: ucPrompt + KAM }] });
  const pati = { ad: "the bandaged paw", tarif: "a small white cotton bandage wrapped around a golden furry paw." }, son = "The weary traveler pauses on the stone street, the little brother beside him, the dog resting near them.";
  const s = sargiliHayvan(yap(pati, son));
  assert.equal(s.nesne, undefined);
  assert.equal(s.ucuncu.tarif, "a medium-sized golden retriever with thick honey-colored fur, a clean white bandage around its front left paw");
  for (const p of [yap({ ad: "the white bandage", tarif: "a strip of cotton." }, son), yap(pati, "The weary traveler wraps the white cotton around the dog's paw."), yap(undefined, son), { ...yap(pati, son), ucuncu: { ad: "the boy", tarif: "a small boy" } }]) assert.equal(sargiliHayvan(p), p);
  const r = omuzdakiCanli(s).sahneler.map((x) => x.prompt);
  assert.match(r[0], /The dog lies across (?:his|the weary traveler's) shoulders/);
  assert.match(r[1], /^The little brother approaches [^.]*\. His expression shifts to deep concern\. The dog lies across the weary traveler's shoulders, behind the neck/);
  assert.match(r[2], /the dog lying across the weary traveler's shoulders, its legs hanging down over the chest\./);
  const yerde = yap(undefined, son); yerde.sahneler[2].olay = "Kardeşi köpeğin patisine bakar."; // olay omuzda demiyorsa yazarın koyduğu yer kalır
  assert.match(omuzdakiCanli(yerde).sahneler[2].prompt, /the dog resting near them/);
});

test("son söz konunun nedenini geri söylüyorsa yeni bir şey öğretmez", () => {
  const konu = "Yorgun bir gezgin, kardeşi ve köpeğiyle eski kentin taş sokağında ayağı incinen köpeği sırtında taşıyarak dik yokuşu çıkar.";
  assert.ok(bilinenSon(konu, "Çünkü köpeğin ayağı incinmişti."));
  for (const x of ["Çünkü köpek onu karda bulmuştu.", "Köpeğin ayağı incinmişti.", "Çünkü köpek.", "", undefined, "Çünkü evde altı yavrusu bekliyordu."]) assert.ok(!bilinenSon(konu, x), x);
  assert.ok(!bilinenSon("Küçük çocuk son ekmeğini saklar", "Çünkü kardeşi okuldan aç dönecekti."));
});

test("mutfakta geçen sahne metro peronunda çizilmez, kesen bıçak eldedir (42. paket, 254. deneme)", () => {
  const Y = "Inside the modern subway station", D = "Interior of a modern, sterile subway station with brushed steel pillars. The platform stands on the right.";
  const yap = (dunya, son, nesne = { ad: "the old kitchen knife", tarif: "an aged metal kitchen knife inside a worn, dark brown leather sheath." }) => ({ dunya, nesne, sahneler: [
    { yer: Y, prompt: "He walks through the subway station, both of his arms wrapped tightly around the old kitchen knife." },
    { yer: Y, prompt: "He stands by the cold steel door of a modern kitchen entrance. The sterile station background is out of focus. He sighs." }, { yer: Y, prompt: son }] });
  const SON = "He places the old kitchen knife on a bright, polished steel countertop and cuts a fresh green vegetable.";
  const q = mutfaktaGecen(yap(D, SON)).sahneler;
  assert.equal(q[0].yer, Y);
  for (const x of q.slice(1)) assert.match(x.yer, /^Elsewhere, inside a working kitchen, a long steel countertop/);
  assert.equal(q[1].prompt, "He stands by the cold steel door of a modern kitchen entrance. He sighs.");
  for (const f of [yap("Interior of a busy train station restaurant.", SON), yap("Interior of a rustic kitchen, wooden counters.", SON), yap(D.replace("subway station", "greenhouse"), SON)]) assert.equal(mutfaktaGecen(f), f);
  const k = kullanirkenElde(yap(D, SON));
  assert.equal(k.sahneler[2].prompt, "He cuts a fresh green vegetable on a bright, polished steel countertop with the bare blade of the old kitchen knife, its empty leather sheath lying beside the board.");
  assert.match(k.sahneler[0].prompt, /around the old kitchen knife in its leather sheath\.$/);
  assert.equal(k.nesne.tarif, "an aged metal kitchen knife with a worn, dark brown leather sheath.");
  const durur = yap(D, "He places the old kitchen knife on the countertop and smiles.");
  assert.deepEqual(kullanirkenElde(durur), durur);
  const firca = kullanirkenElde(yap(D, "She sets the brush on the canvas and paints a red poppy.", { ad: "the brush", tarif: "a thin brush." }));
  assert.equal(firca.sahneler[2].prompt, "She paints a red poppy on the canvas with the brush.");
  const masa = yap(D, "He lifts the vase.", { ad: "the blue vase", tarif: "a blue vase in a case." });
  assert.equal(kullanirkenElde(masa), masa);
});

test("yalnız zamirle geçen ikinci kişi adıyla anılır, adı geçen ve cinsi karışan kişiye dokunulmaz (43. paket)", () => {
  const K = "A woman in her 30s, slim build", OGUL = { ad: "the son", tarif: "a man in his 20s, tall, red jacket" };
  const yaz = (cumleler, ek = {}) => zamirdenAda({ karakter: K, ikinci: OGUL, ...ek, sahneler: cumleler.map((prompt) => ({ prompt })) }).sahneler.map((x) => x.prompt);
  assert.deepEqual(yaz(["She opens the door. He hands it to her.", "She smiles as he lifts the box.", "She hugs him, eyes closed. His coat is wet.", "She waits alone.", "She reads his letter."]),
    ["She opens the door. The son hands it to her.", "She smiles as the son lifts the box.", "She hugs the son, eyes closed. His coat is wet.", "She waits alone.", "She reads the son's letter."]);
  assert.deepEqual(yaz(["He gives the cup to her and smiles.", "He takes her hand."], { karakter: "A man in his 40s", ikinci: { ad: "the nurse", tarif: "a woman in her 30s, blue scrubs" } }), ["He gives the cup to the nurse and smiles.", "He takes the nurse's hand."]);
  for (const ek of [{ karakter: "A man in his 40s" }, { ucuncu: { ad: "the baker", tarif: "a man in his 60s" } }, { ikinci: { ad: "the dog", tarif: "a brown dog" } }, { karakter: "A small robot" }]) assert.deepEqual(yaz(["He waves. She smiles."], ek), ["He waves. She smiles."]);
  assert.deepEqual(yaz(["She sees the son. He waves.", "He runs."]), ["She sees the son. He waves.", "He runs."]);
  // Denetimin denemesi: zamir sahnedeki öteki kadının, erkeğin, geminin ya da hayvanındır.
  const KIZI = { karakter: "A man in his 50s, gray beard", ikinci: { ad: "the daughter", tarif: "a young woman in her 20s, red scarf" } };
  for (const c of [["The girl hands him a cup. She smiles."], ["His wife pours tea. She sits down."], ["The ship leaves the harbor. She sails at dawn."], ["The cat stretches. She yawns."], ["A nurse turns. She waves to him."], ["His mother pours tea.", "She sits down."]]) assert.deepEqual(yaz(c, KIZI), c);
  assert.deepEqual(yaz(["He opens the door. She runs in.", "The ship leaves the harbor. She sails at dawn.", "She waves from the gate."], KIZI), ["He opens the door. The daughter runs in.", "The ship leaves the harbor. She sails at dawn.", "The daughter waves from the gate."]);
  for (const c of [["An old fisherman waits. He nods."], ["Two boys run past her. He laughs."]]) assert.deepEqual(yaz(c), c);
  assert.deepEqual(yaz(["The nurse lifts the tray. He takes a cup."], { karakter: "A woman in her 30s, a nurse in blue scrubs" }), ["The nurse lifts the tray. The son takes a cup."]);
});

test("cep saatinde sarkaç değil denge çarkı döner, saat canlanmaz çalışır; duvar saatine ve sarkaçlı büyük saate dokunulmaz (43. paket)", () => {
  const yaz = (prompt, ad = "the broken pocket watch", dunya = "A dim clockmaker's workshop.") => kucukSaat({ karakter: "A man in his 70s", nesne: { ad, tarif: "a small brass pocket watch" }, dunya, sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(yaz("The pocket watch begins to pulse with life, its internal pendulum visible."), "The pocket watch begins to tick, its tiny balance wheel visible.");
  assert.equal(yaz("The old watch hums with life."), "The old watch starts to tick.");
  assert.equal(yaz("The pendulum swings beside the watch.", "the pocket watch", "A tall grandfather clock stands on the left."), "The pendulum swings beside the watch.");
  const duvar = { karakter: "A man in his 70s", nesne: { ad: "the wall clock", tarif: "a wooden clock" }, sahneler: [{ prompt: "The clock begins to pulse with life, its pendulum swinging." }] };
  assert.equal(kucukSaat(duvar), duvar);
});

test("tek sahnede takılan gözlük kişinin tarifine yazılır; çıkarılan, aranan ya da kimin olduğu belirsiz gözlüğe dokunulmaz (43. paket)", () => {
  const film = (sahneler, ek = {}) => ({ karakter: "A man in his 70s, thin build, sparse white hair", ...ek, sahneler: sahneler.map((prompt) => ({ prompt })) });
  const r = gozlukTarifte(film(["He leans toward the bench.", "He looks through his thick spectacles toward the glass.", "He peers over his reading glasses."]));
  assert.match(r.karakter, /sparse white hair; thin round metal-rimmed glasses$/);
  assert.deepEqual(r.sahneler.map((x) => x.prompt), ["He leans toward the bench.", "He looks toward the glass.", "He peers over his glasses."]);
  for (const f of [film(["He looks over his glasses.", "He takes off his glasses."]), film(["He searches for his lost glasses, looking over his old glasses."]), film(["He looks over his glasses."], { ikinci: { ad: "the son", tarif: "a man in his 30s" } }), film(["She looks over her glasses."]), film(["He fills two glasses with tea."]), film(["He looks over his glasses."], { karakter: "A man in his 70s, round glasses" })]) assert.equal(gozlukTarifte(f), f);
});

test("iki kişinin arasında geçen kavramda öteki kişi olaylarda yoksa hikâye döner; son sözdeki komşu görünmüyorsa da döner (256. deneme, 43. paket)", () => {
  const film = (...olaylar) => olaylar.map((olay, i) => ({ olay, seslendirme: i === olaylar.length - 1 ? "Ekmekler soğumadan komşusuna ulaşmalıydı." : "Kapıya koştu!" }));
  const tek = film("Genç fırıncı sepeti yere bırakıp levhayı kavrar.", "Fırıncı paslı kilide levhayı vurur.", "Fırıncı ekmekleri masaya koyar."), ikili = film("Genç fırıncı sepeti yere bırakır.", "Fırıncı kilide vurur.", "Yaşlı komşusu ekmeği iki eliyle alır.");
  const iki = soyutlar("Komşuluk ve paylaşmak");
  assert.ok(iki.length); assert.equal(otekiYok(iki, tek), true); assert.equal(otekiYok(iki, ikili), false);
  assert.equal(otekiYok(soyutlar("Yalnızlık"), tek), false); assert.equal(otekiYok(soyutlar("Evlilik"), film("Adam çayı doldurur.", "Kadın bardağı alır.")), false); assert.equal(otekiYok([], tek), false);
  assert.equal(gorunmeyenYakin("Komşuluk ve paylaşmak", tek), "Ekmekler soğumadan komşusuna ulaşmalıydı."); assert.equal(gorunmeyenYakin("Komşuluk ve paylaşmak", ikili), "");
  assert.equal(gorunmeyenYakin("", [{ olay: "Kadın teli takar.", seslendirme: "Tel koptu!" }, { olay: "Kadın bağlamayı çalar.", seslendirme: "Dedesiyle kurduğu bağı yeniden duydu." }]), "");
});

test("odun, taş ve demir kimsenin üstüne örtü olmaz; dal, yaprak, palto ve ayrı iki iş kalır (44. paket)", () => {
  const S = (olay) => sertOrtu({}, [{ olay }]);
  for (const t of ["En büyük odunları, kardeşinin üzerine battaniye niyetine sermişti.", "Oduncu büyük çam odunlarını kardeşinin üzerine bir battaniye gibi örterek oturur.", "Taşları yavru köpeğin üzerine örter", "Battaniye niyetine tahtaları üstüne çeker"]) assert.equal(S(t), t);
  assert.ok(sertOrtu({ final: "Aslında en büyük odunu, kardeşinin üzerine battaniye niyetine sermişti" }, []));
  for (const t of ["Kuru yaprakları kardeşinin üzerine battaniye gibi örter", "Battaniyenin üstüne taş koyar", "Demirci paltosunu kardeşinin üzerine örter", "Kadın kilimi taş basamakların üzerine serer", "Odunları sobaya atar, kardeşinin üzerine battaniye örter", "Camı açar, kızının üzerine yorganı serer", "Kayanın dibinde montunu çocuğun üzerine örter", "Kar tarlayı battaniye gibi örter", "Camları örtü gibi kaplayan buz erir", "Sis kayaları battaniye gibi örter", "Yosun taşları yorgan gibi sarar"]) assert.equal(S(t), "", t);
});

test("ahşabın ve taşın dokusu elde değil elin altındadır; ten, kumaş ve ele yapışan talaş kalır (44. paket)", () => {
  const D = (prompt) => dokuElde({ karakter: "A man", sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(D("He holds the log. Fine wood grain texture is visible on his trembling fingers."), "He holds the log. Fine wood grain texture is visible under his trembling fingers.");
  assert.equal(D("He saws. Visible wood grain and fine sawdust particles cling to his skin."), "He saws. Fine sawdust particles cling to his skin.");
  for (const t of ["Rough wood grain is visible on the table.", "Fine textures of the skin on his strained hands are visible.", "Visible pores are sharp on his hands.", "Fine sawdust clings to his hands."]) assert.equal(D(t), t);
});

test("otobüse binen kişi durağın içinde değil açık kapının ağzındadır; duran, geçen ve binilmek üzere olan taşıt yer değiştirmez (44. paket)", () => {
  const D = "Interior of a glass-walled bus stop with a narrow wooden bench, the wet road lies on the left. Evening, heavy rain";
  const yer = (prompt, dunya = D, ek = {}) => tasitaBinen({ karakter: "A woman", dunya, sahneler: [{ prompt: "She waits." }, { prompt, ...ek }] }).sahneler[1].yer || "";
  assert.match(yer("Stepping onto the bus's metal stairs, she leaves the empty bag on the seat."), /^Elsewhere, inside the open front door of a bus, .*lit seats$/);
  assert.match(yer("She boards the train.", "A railway platform at dawn"), /^Elsewhere, inside the open front door of a train/);
  for (const t of ["The bus stops. She waves.", "She walks to the bus stop.", "She is about to board the bus.", "She looks at the bus driver.", "She steps back as the bus passes.", "She rushes toward the bus.", "She climbs onto the train roof.", "She jumps onto the bus roof.", "She hurries into the coach's office.", "She does not board the bus.", "She sees him board the train.", "She watches the old man board the bus."]) assert.equal(yer(t), "", t);
  assert.match(yer("She steps into the train compartment and sits by the window."), /^Elsewhere, inside the passenger cabin of a train/);
  assert.match(yer("She climbs onto the bus and takes a window seat."), /^Elsewhere, inside the passenger cabin of a bus/);
  assert.equal(yer("She boards the bus.", "A small bedroom"), "");
  assert.equal(yer("She boards the bus.", D, { yer: "Inside the bus" }), "Inside the bus");
});

test("kucakladığı kutuya doğru gidilmez; başka eşyaya ve başka canlıya dokunulmaz (45. paket)", () => {
  const G = (prompt, ad = "the rusted metal box") => kucagindakineGiden({ karakter: "A man", nesne: { ad, tarif: "iron" }, sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(G("He crawls through the narrow entrance toward the rusted metal box, both of his arms wrapped around its heavy edges."), "He crawls through the narrow entrance, both of his arms wrapped around the rusted metal box's heavy edges.");
  for (const t of ["She runs toward the barn, her arms wrapped around its neck.", "He walks toward the rusted metal box.", "He drags the rusted metal box toward the dark shelter, his hands gripping its handle."]) assert.equal(G(t), t);
});

test("konunun öznesi olan kukla, kardan adam, mumya, vampir de filmde görünür (45. paket)", () => {
  const o = (olay) => [{ olay }];
  for (const [konu, ad] of [["Şehirde son robot", "robot"], ["Kardan adam erimek istemez", "kardan adam"], ["Kukla ipini koparır", "kukla"], ["Mumya uyanır", "mumya"], ["Vampir diş doktoruna gider", "vampir"], ["Cüceler madende", "cüce"]]) assert.equal(gorunmeyenVarlik(konu, o("Yaşlı tamirci kutuyu karanlık sığınağa sürükler.")), ad, konu);
  for (const [konu, olay] of [["Kukla ipini koparır", "Kuklanın eli ipi çözer, perde düşer."], ["Kukla ipini koparır", "Tahta kukla sahnede doğrulur, ışığa bakar."], ["Cüceler madende", "Üç cüce vagonu iter, taşlar parlar."], ["Vampir dişçiye kızar", "Vampir koltuğa oturur, ağzını açar."]]) assert.equal(gorunmeyenVarlik(konu, o(olay)), "", konu);
  for (const konu of ["Vampir dişi kolyesi", "Mumya lahdi bulunur", "Robot süpürge bozulur", "Kuklacı dede"]) assert.equal(gorunmeyenVarlik(konu, o("Çocuk sandığı açar, ışığa bakar.")), "", konu);
});

test("kucakta taşınan hayvan yere inene kadar her sahnede kollardadır; yere bırakılan, kendi yürüyen, bacağı sarılan hayvan geri alınmaz (260. deneme, 45. paket)", async () => {
  const { kucaktakiCanli } = await import("../video/telegram/anlasilir.js");
  const KAM = " A medium wide shot, 50mm lens.", kur = (ad, olaylar, cumle, karakter = "A man in his late 30s, navy tunic.") => kucaktakiCanli({ karakter, ikinci: { ad, tarif: "small" }, sahneler: olaylar.map((olay, i) => ({ olay, prompt: cumle[i] + KAM })) }).sahneler.map((x) => x.prompt);
  const a = kur("the dog", ["Gezgin yaralı köpeği kucağında taşırken taş sokakta ilerler.", "Kardeşi yanında yürürken gezgin köpeğin bakışlarına bakıp duraksar.", "Gezgin matı açar ve bezi köpeğin bacağına dolar."], ["He walks, both arms wrapped around the dog.", "The little brother walks beside him.", "He kneels and wraps the dog's leg."]);
  assert.match(a[1], /The dog lies in the man's arms, held against the chest\. A medium wide/); assert.doesNotMatch(a[0] + a[2], /lies in/);
  const b = kur("the kitten", ["Kız kediyi kucağına alıp koşar.", "Merdivenden iner.", "Kapıyı çalar."], ["She runs with the kitten in her arms.", "She hurries down the stairs.", "She knocks on the door."], "A girl, red coat.");
  assert.match(b[1], /The kitten lies in her arms/); assert.match(b[2], /The kitten lies in her arms/);
  for (const olay of ["Adam köpeği yere bırakır.", "Köpek önden koşar.", "Adam köpeğin bacağını sarar."]) assert.doesNotMatch(kur("the dog", ["Adam köpeği kucağında taşır.", olay, "Birlikte yürürler."], ["He carries the dog in his arms.", "He stops.", "They walk."]).join(" "), /The dog lies in/, olay);
  // Hayvanın başka yerde durduğu yazılıysa ya da iş iki el isterse kollara yazılmaz, sonraki sahneye de taşınmaz: karede iki köpek çıkardı.
  for (const [olay, en] of [["Köpek sobanın yanındaki minderde uyur.", "The dog sleeps on a cushion by the stove."], ["Veteriner köpeği masada muayene eder.", "The vet examines the dog on the steel table."], ["Adam köpeği sepete yerleştirir.", "He settles the dog into the basket."], ["Adam iki eliyle merdivene tırmanır.", "He climbs up."], ["Adam ilerler.", "He rows the boat across the lake."], ["Adam duraksar.", "The dog walks beside him."]])
    assert.doesNotMatch(kur("the dog", ["Adam köpeği kucağında taşır.", olay, "Yola çıkar."], ["He carries the dog in his arms.", en, "He sets off down the road."]).join(" "), /The dog lies in/, olay);
  for (const olay of ["Köpek kucağında uyur.", "Adam köpeği okşar.", "Köpek adamın kucağına atlar."]) assert.doesNotMatch(kur("the dog", [olay, "Adam pencereye bakar.", "Güneş doğar."], ["He sits.", "He looks out.", "He smiles."]).join(" "), /The dog lies in/, olay);
});

test("filmde sırttan inip açılan mat kahramanın tarifinde kalmaz, inene kadar sahnede sırtında yazılır; hiç inmeyen çanta tarifinde durur (260. deneme, 45. paket)", async () => {
  const { sirttaTasinan } = await import("../video/telegram/anlasilir.js");
  const KARAKTER = "A man in his late 30s, navy blue tunic, and worn brown leather boots; a thick rolled sage green mat is strapped high on his back.", kur = (karakter, ad, olaylar, cumle) => sirttaTasinan({ karakter, nesne: { ad, tarif: "x" }, sahneler: olaylar.map((olay, i) => ({ olay, prompt: cumle[i] + " A wide shot, 50mm lens." })) });
  const p = kur(KARAKTER, "the sage green mat", ["Gezgin sırtındaki rulo matla ilerler.", "Kardeşi yanında yürür.", "Gezgin sırtındaki matı açar."], ["He walks along the street.", "The little brother walks beside him.", "He unrolls the sage green mat."]);
  assert.equal(p.karakter, "A man in his late 30s, navy blue tunic, and worn brown leather boots."); assert.match(p.sahneler[0].prompt, /The sage green mat is tied to his back\./); assert.match(p.sahneler[1].prompt, /The sage green mat is tied to the man's back\. A wide shot/); assert.doesNotMatch(p.sahneler[2].prompt, /back/);
  for (const [olay, var_] of [["Kadın sırtındaki çantayla yürür.", true], ["Kadının sırtındaki çanta sallanır.", false], ["Atın sırtındaki çanta sallanır.", false]]) assert.equal(/ back\./.test(kur("A woman, gray coat.", "the leather bag", [olay, "Durur."], ["She walks.", "She stops."]).sahneler[0].prompt), var_, olay);
  const q = kur("A man, gray coat; a brown leather bag is strapped to his back.", "the leather bag", ["Adam sırtındaki çantayla yürür.", "Köprüden geçer.", "Köye varır."], ["He walks.", "He crosses the bridge.", "He reaches the village."]);
  assert.match(q.karakter, /strapped to his back/);
  assert.doesNotMatch(kur("A man, gray coat.", "the tin cup", ["Adam sırtındaki matarayla yürür.", "Durur.", "Kupayı açar."], ["He walks.", "He stops.", "He opens it."]).sahneler[0].prompt, /back/);
});

test("deniz mağarasını sel basmaz, beline kadar suda emeklenmez, kafes avuca sığmaz (261. deneme)", async () => {
  const A = await import("../video/telegram/anlasilir.js");
  const su = (dunya, prompt = "Waist-deep in the water, he pulls the box.") => A.suSeviyesi(film([prompt, "He lifts the box."], { dunya })).dunya;
  const MAGARA = "Interior of a dark, cavernous sea cave with wet, jagged granite walls. The churning ocean lies on the left.";
  assert.equal(su(MAGARA), MAGARA);
  // Sıfatları virgülle ayrılan yerde söz yerin adından sonra girer.
  assert.equal(su("Interior of a dark, narrow stone cellar with wet walls."), "Interior of a dark, narrow stone cellar, the whole cellar flooded waist-deep with murky brown water from wall to wall, with wet walls.");
  assert.match(su("Interior of a cellar, wet walls."), /^Interior of a cellar, the whole cellar flooded waist-deep .* from wall to wall, wet walls\.$/);
  const yurur = (x) => m(A.derindeYurur(film(x)));
  assert.equal(yurur("Waist-deep in the water, he crawls from right to left toward the cave."), "Waist-deep in the water, he wades from right to left toward the cave.");
  assert.equal(yurur("Chest-deep in the river, the soldier slowly crawls forward."), "Chest-deep in the river, the soldier slowly wades forward.");
  for (const x of ["Waist-deep in the snow, he runs toward the door.", "Waist-deep in golden wheat, he runs.", "Waist-deep in the water, he crawls out onto the bank.", "Waist-deep in the water, he climbs the rope.", "He crawls through the narrow tunnel.",
    // Akan suyun kendisidir, yürümez (denetim, #1042).
    "The waist-deep water rushes past her.", "The river runs neck-deep between the rocks.", "Waist-deep in the water, the strong current rushes past him."]) assert.equal(yurur(x), x);
  const kafes = (ad, tarif, x = "He holds it with his arms wrapped tightly around the empty bird cage.") => A.icineSigan(film(x, { nesne: { ad, tarif } })).nesne.tarif;
  assert.equal(kafes("the empty bird cage", "a small, rusted iron bird cage, palm-sized."), "a small, rusted iron bird cage, about as tall as a forearm.");
  assert.equal(kafes("the iron cage", "a heavy iron cage, palm-sized.", "He lifts the iron cage."), "a heavy iron cage, knee-high.");
  assert.equal(kafes("the brass key", "a small brass key, palm-sized.", "He lifts the brass key."), "a small brass key, palm-sized.");
  // Kuş kafesi kuş değildir, kadraj kuşu beklemez.
  const KUYRUK = "Waist-up medium shot, eye-level, the whole face and both hands in the frame.";
  for (const x of ["He crawls, his arms wrapped tightly around the empty bird cage.", "He holds the dog leash.", "She lifts the sheep wool."]) assert.equal(A.yakindaHayvan(`${x} ${KUYRUK}`), `${x} ${KUYRUK}`);
  assert.match(A.yakindaHayvan(`She sits, her arms wrapped tightly around the small dog. ${KUYRUK}`), /both hands and the dog in the frame/);
});

test("metnin ortasındaki kamera cümlesi gösterdiği şeye döner (261. deneme)", async () => {
  const A = await import("../video/telegram/anlasilir.js");
  const f = (x) => m(A.ortadaKamera(film(x)));
  assert.equal(f("He sits. A waist-up medium shot captures his trembling hands. Waist-up medium shot, 35mm film."), "He sits. His trembling hands are clearly visible. Waist-up medium shot, 35mm film.");
  assert.equal(f("She runs. A close-up of the face shows intense determination. Close-up of the face, 35mm film."), "She runs. Her face shows intense determination. Close-up of the face, 35mm film.");
  assert.equal(f("He digs. A close-up of the face shows his brow furrowed in extreme concentration. Close-up, 50mm."), "He digs. His brow is furrowed in extreme concentration. Close-up, 50mm.");
  assert.equal(f("He sits. A waist-up medium shot captures the quiet moment of discovery. Waist-up medium shot, 35mm."), "He sits. Waist-up medium shot, 35mm.");
  // Bulma yalnız bu cümlede yazıyorsa kendi cümlesi olarak kalır (denetim, #1042).
  assert.equal(f("He digs. A medium shot captures the moment he finds the ring. Medium shot, 35mm."), "He digs. He finds the ring. Medium shot, 35mm.");
  assert.equal(f("He digs. A medium shot captures the exact moment when the lid opens. Medium shot, 35mm."), "He digs. The lid opens. Medium shot, 35mm.");
  // Tek kamera cümlesi, boyu başka yerde yazmayan çekim ve kimleri gösterdiğini söyleyen çekim kalır.
  for (const x of ["He sits. A close-up of the face shows his narrowed eyes.", "He sits. A close-up of the face shows his narrowed eyes. The camera performs a slow push-in on his face.", "He sits. A wide shot shows the king and the dragon together. Wide shot, 35mm."]) assert.equal(f(x), x);
});

test("yamanan uçurtma tarifinde yırtık kalmaz, kumaş yazarın dediği yerden kesilir, gömleğin rengi yazılır (262. deneme)", async () => {
  const A = await import("../video/telegram/anlasilir.js");
  const p = film([{ olay: "Genç kız bahçede diz çöküp gömleğinin eteğinden bir parça kumaş keser.", prompt: "She kneels on the grass as she cuts a piece of fabric from the hem of her cobalt blue shirt. The scissors snip through the thick linen." },
    { olay: "Kız iğneyle kumaşı uçurtmanın büyük yırtığına diker.", prompt: "She sews the blue patch onto the jagged tear of the kite." }, { olay: "Kız yamalı uçurtmanın ipini çekip onu gökyüzüne yükseltir.", prompt: "She pulls the string of the kite. Medium wide shot." }],
  { karakter: "A woman in her early 20s, hazel eyes. She wears a short-sleeved linen shirt, blue trousers. Her shirt has a missing triangular piece at the bottom hem, revealing a patch of skin.", dunya: "A lush green garden with overgrown grass. The torn kite lies on the grass. A wooden fence stands on the right.",
    nesne: { ad: "the kite", tarif: "a large kite made of thin white paper, now featuring a jagged tear on one wing." } });
  const h = A.halDegisen(p);
  assert.equal(h.nesne.tarif, "a large kite made of thin white paper.");
  assert.match(h.sahneler[0].prompt, /The torn kite is right in front of her\./);
  assert.match(h.sahneler[1].prompt, /the torn kite/);
  assert.doesNotMatch(h.sahneler[2].prompt, /torn|tear/);
  assert.doesNotMatch(h.dunya, /kite/);
  // Onarılmayan uçurtmanın yırtığı kalır.
  assert.match(A.halDegisen({ ...p, sahneler: [p.sahneler[0], { olay: "Kız uçurtmanın yırtığına bakar.", prompt: "She looks at the kite." }, p.sahneler[2]] }).nesne.tarif, /jagged tear/);
  const k = A.kendiKumasi(p, "Genç kız yırtılan uçurtmayı kendi gömleğinden kestiği kumaşla yamalar");
  assert.match(k.sahneler[0].prompt, /snip through the hem of her own shirt/);
  assert.doesNotMatch(`${k.karakter} ${k.sahneler[0].prompt}`, /missing/);
  assert.equal(k.sahneler[2].prompt, "She pulls the string of the kite. A piece is missing from the hem of her shirt. Medium wide shot.");
  const renk = (karakter, ...x) => A.giysininRengi({ karakter, sahneler: x.map((prompt) => ({ prompt })) }).karakter;
  assert.equal(renk("A man, wearing an old linen shirt.", "He wipes his emerald green shirt."), "A man, wearing an old emerald green linen shirt.");
  assert.equal(renk("A man, wearing a linen shirt and blue trousers."), "A man, wearing a cream linen shirt and blue trousers.");
  assert.equal(renk("A man wearing a long wool coat over a white shirt."), "A man wearing a long charcoal grey wool coat over a white shirt.");
  for (const x of ["A boy wearing a striped cotton shirt.", "A man wearing a shirt with red stripes, jeans.", "A man, wearing a denim jacket.", "A king wearing an ornate dress."]) assert.equal(renk(x), x);
  // Renk yalnız kahramanın giydiğinden alınır: çocuğun gömleği, dikilen gömlek, askıdaki palto onun değildir (denetim, #1042).
  const K = "A woman in her 30s, wearing a linen shirt.";
  for (const x of ["The boy pulls his red shirt.", "She helps the boy with his red shirt."]) assert.equal(renk(K, x), "A woman in her 30s, wearing a cream linen shirt.");
  assert.equal(renk("An old man, wearing a linen shirt.", "He sews the blue shirt on the table."), "An old man, wearing a cream linen shirt.");
  assert.equal(renk("A man, wearing a wool coat.", "He takes the red coat off the hanger."), "A man, wearing a charcoal grey wool coat.");
  assert.equal(renk("A man, wearing a linen shirt.", "The man wipes his green shirt."), "A man, wearing a green linen shirt.");
  // Kimin olduğu belli değilse renk yazılmaz.
  assert.equal(renk("A man, wearing a linen shirt.", "The boy tugs his red shirt."), "A man, wearing a linen shirt.");
});

test("korunan şeyin yanına bir şey bırakmak onu korumaz (261. deneme)", async () => {
  const A = await import("../video/telegram/anlasilir.js");
  const f = (final, olay, seslendirme = "Her şey sessizdi.") => A.korunanYerinde({ final }, [{ olay: "Balıkçı mağaraya girer." }, { olay, seslendirme }]);
  assert.ok(f("Kuş yuvasını korumak için dalgalara göğüs geriyordu", "Balıkçı boş kafesi küçük kuş yuvasının yanına usulca bırakır."));
  for (const [final, olay] of [["Fidanı korumak için koşmuştu", "Kadın fidanın üstüne cam kavanozu kapatır."], ["Kediyi kurtarmak için gelmişti", "Kız kediyi kucağına alıp annesinin yanına bırakır."], ["Yuvayı korumak için gelmişti", "Balıkçı yuvanın önüne taştan bir duvar örer."], ["Aslında eski dostunu arıyordu", "Adam çiçeği mezarın yanına bırakır."],
    // Kurtulan canlının yanında durulur (denetim, #1042).
    ["Köpeği kurtarmak için koştu", "Adam köpeğin yanına çöker, köpek elini yalar."], ["Yavrusunu korumak için koştu", "Kurt yavrusunun yanına uzanır."],
    // Ağaç örtülüp taşınmaz (denetim, #1043).
    ["Kuruyan ağacı kurtarmak için yürümüştü", "Adam ağacın dibine çöker, matarasındaki son suyu döker."], ["Fidanı kurtarmak için geldi", "Kız fidanın yanına oturup suyu boşaltır."]]) assert.equal(f(final, olay), "", olay);
  // Önceki sahnede kaldırılan yuva artık güvendedir.
  assert.equal(A.korunanYerinde({ final: "Yuvayı korumak için geldi" }, [{ olay: "Balıkçı yuvayı ağacın dalına kaldırır." }, { olay: "Balıkçı yuvanın yanına oturur.", seslendirme: "" }]), "");
});

test("eve dönen baba kapıyı eşikten çalar; otel koridoru, kilitli oda ve kendi açtığı kapı değişmez (268. deneme)", async () => {
  const A = await import("../video/telegram/anlasilir.js");
  const kur = (o = {}) => ({ karakter: "A man in his late 30s, short brown hair, wearing an olive jacket.", ikinci: { ad: "the little girl", tarif: "a 5-year-old girl in a pink sweater." }, ucuncu: null,
    dunya: o.dunya || "Interior of a humble wooden hallway, polished oak floorboards. The wooden door stands on the right.", nesne: null,
    sahneler: [{ yer: o.yer || "", prompt: o.calar || "He knocks rhythmically on the heavy wooden door from right to left, his knuckles striking the wood. Medium shot." },
      { yer: "Inside the small wooden hallway, polished oak floorboards", prompt: o.acar || "The little girl pulls the heavy door open from right to left. Medium shot." },
      { yer: "Inside the small wooden hallway, polished oak floorboards", prompt: "He pulls the little girl into a tight embrace. Medium shot." }] });
  const h = A.kapiyiCalan(kur());
  assert.deepEqual(h.sahneler.map((x) => x.yer), ["Elsewhere, on the front doorstep outside the house", "", ""]);
  assert.match(h.sahneler[0].prompt, /^He knocks rhythmically on the heavy wooden door, his knuckles/);
  for (const o of [{ dunya: "Interior of a long hotel hallway, red carpet." }, { dunya: "A narrow village street, stone houses." }, { calar: "He knocks on the heavy wooden door, trapped in the dark room. Medium shot." },
    { calar: "He knocks on the wooden table. Medium shot." }, { acar: "He pushes the door open and looks at the little girl. Medium shot." }, { acar: "The little girl sits at the table. Medium shot." }, { yer: "Elsewhere, on the porch of the house" }]) {
    const p = kur(o); assert.equal(A.kapiyiCalan(p), p, JSON.stringify(o));
  }
});

test("kucaklanan çocuk aynı karede bir de yanda durmaz (268. deneme)", async () => {
  const A = await import("../video/telegram/anlasilir.js");
  const yaz = (prompt) => A.sarilanYanda({ karakter: "A man in an olive jacket.", ikinci: { ad: "the little girl", tarif: "a 5-year-old girl." }, ucuncu: null, dunya: "A hallway.", nesne: null, sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(yaz("He pulls the little girl into a tight embrace. The little girl stands beside him, clutching the edge of his jacket. Medium shot."), "He pulls the little girl into a tight embrace. The little girl is clutching the edge of his jacket. Medium shot.");
  assert.equal(yaz("He hugs the little girl. The little girl is standing next to him. Medium shot."), "He hugs the little girl. Medium shot.");
  for (const m of ["The little girl stands beside him, holding the photograph. He smiles. Medium shot.", "The little girl stands beside him. He hugs the little girl. Medium shot.", "He hugs the old dog. The little girl stands beside him. Medium shot."]) assert.equal(yaz(m), m);
});

test("bakılan fotoğraf kabın içinde, cepten çekilen cüzdan parmakların arasında görünür (275. deneme)", async () => {
  const { olayinEsyasi } = await import("../video/telegram/anlasilir.js"), K = "Waist-up medium shot, eye-level, slow push-in.";
  const y = (olay, prompt) => olayinEsyasi({ karakter: "A man in his 30s", sahneler: [{ olay, prompt: `${prompt} ${K}` }] }).sahneler[0].prompt;
  assert.match(y("Yankesici cüzdanı yerine bırakır ve içindeki siyah beyaz çocukluk fotoğrafına bakar.", "He places the wallet back onto the seat."), /A black-and-white childhood photograph of a small boy is in plain sight inside the open wallet\./);
  assert.match(y("Kadın sandığı açar ve içindeki eski mektuba bakar.", "She lifts the lid of the wooden chest."), /An old letter is in plain sight inside the open chest\./);
  assert.match(y("Yankesici eliyle öndeki adamın cebinden cüzdanı çeker.", "He reaches toward the passenger's pocket."), /A wallet slides out of the pocket between his fingers\./);
  assert.match(y("Kadın çatlağa tutkal sürerken yanındaki eski fotoğrafa bakar.", "She brushes glue into the crack."), /An old photograph lies in plain sight right beside her\./);
  for (const [olay, prompt] of [
    ["Adam cebinden mektubu çeker.", "He pulls the letter from his pocket."], // zaten karede
    ["Adam kaybolan fotoğrafa bakar.", "He stares at the empty shelf."], // orada yok
    ["Adam içindeki sıkıntıyla camdan bakar.", "He looks out of the window beside a box."], // eşya yok
    ["Adam cebinden çıkardığı parayı sayar.", "He counts the coins from his pocket."],
  ]) assert.equal(y(olay, prompt), `${prompt} ${K}`, olay);
});

test("kıpırdayan canlı sonda oyuncak çıkmaz; baştan oyuncak olan, yerinden kıpırdamayan ve kediye uzatılan oyuncak kalır (277. deneme, 49. paket)", () => {
  const film = (ilk, son) => [{ olay: ilk, seslendirme: "" }, { olay: son[0], seslendirme: son[1] || "" }];
  assert.equal(oyuncakCikan("Örümcekten korkan adam", {}, film("Adam, örümceğin bardağın içinde hareket etmesiyle nefesini tutar.", ["Adam bardağı kaldırır.", "Meğer korktuğu şey sadece plastik bir oyuncakmış!"])), "Meğer korktuğu şey sadece plastik bir oyuncakmış!");
  assert.equal(oyuncakCikan("Korku", { final: "Yılan aslında kauçuk bir yılandı, oyuncak çıktı." }, film("Yılan otların arasında sürünür.", ["Kız yılanı eline alır."])), "Yılan aslında kauçuk bir yılandı, oyuncak çıktı.");
  for (const [konu, ilk, son] of [
    ["Örümcekten korkan adam", "Örümcek duvarda hiç kıpırdamadan durur, adam bardağı uzatır.", "Meğer plastik bir oyuncakmış!"],
    ["Oyuncak örümcek", "Örümcek masada yürür.", "Meğer oyuncakmış!"],
    ["Kedinin oyunu", "Kedi koltuğun altına koşar.", "Kadın kediye oyuncak fare uzatır."],
    ["Köpek", "Köpek bahçede koşar.", "Köpek en sevdiği topu buldu."]]) assert.equal(oyuncakCikan(konu, {}, film(ilk, [son])), "", ilk);
});

test("ilk sahneden beri eldeki eşya aranmaz, getirildiği hiç görünmeyen eşya getirilmiş sayılmaz; düşürülüp aranan ve gerçekten getirilen kalır (282. deneme, 49. paket)", () => {
  const S = (...x) => x.map(([olay, seslendirme = ""]) => ({ olay, seslendirme }));
  assert.equal(elindekiniArayan(S(["Adam, elindeki mavi topu göğsüne bastırarak koşuyor."], ["Adam topu yere bırakıyor.", "Peki, bu ıslak topu neden bu kadar büyük bir hırsla arıyordu?"])), "Peki, bu ıslak topu neden bu kadar büyük bir hırsla arıyordu?");
  for (const s of [S(["Adam elindeki haritayı açar."], ["Adam kazar.", "Define haritayı gösteren yeri arıyordu."]), S(["Adam elindeki anahtarı düşürür."], ["Adam yere çöker.", "Anahtarı karda arıyordu."]), S(["Adam elindeki feneri tutar."], ["Adam yürür.", "Köpeğini arıyordu."])]) assert.equal(elindekiniArayan(s), "", s[1].seslendirme);
  const top = ["Adam elindeki mavi topu tutar."], soz = "Köpek, adamın düşürdüğü o eski mavi topu getirmişti!";
  assert.equal(getirilmeyen({}, S(top, ["Köpek topu koklar.", soz])), soz);
  assert.equal(getirilmeyen({}, S(top, ["Köpek ağzında topla gelir.", "Köpek topu getirmişti!"])), "");
});

test("örümcek ve karınca gerçek boyuyla bir kez yazılır, mekân alanındaki ikizi silinir; dev örümcek ve kahraman karınca değişmez (277. deneme, 49. paket)", () => {
  const f = (konu, promptlar, x = {}) => minikCanli({ karakter: "A man in his 40s", dunya: "Interior of a kitchen, white tiled walls, a window on the left, the spider lies on the right wall. Daytime.", ...x, sahneler: promptlar.map((prompt) => ({ prompt })) }, konu);
  const p = f("Örümcekten korkan iri yarı adam", ["He lowers the glass toward the spider on the wall. The spider waits.", "A spider web hangs in the corner."]);
  assert.equal(p.sahneler[0].prompt, "He lowers the glass toward the coin-sized brown spider on the wall. The spider waits.");
  assert.equal(p.sahneler[1].prompt, "A spider web hangs in the corner.");
  assert.equal(p.dunya, "Interior of a kitchen, white tiled walls, a window on the left. Daytime.");
  assert.match(f("Karınca", ["The black ant carries a crumb."], { dunya: "A garden." }).sahneler[0].prompt, /tiny black ant/);
  for (const [konu, prompt, x] of [["Dev örümcek şehirde", "The spider climbs the tower."], ["Oyuncak örümcek", "The spider stands on the table."], ["Karınca", "The ant carries a crumb.", { karakter: "A tiny ant with big eyes", dunya: "A garden." }], ["Örümcek", "The huge spider runs."], ["Arıcı", "The beekeeper opens the bee hive.", { dunya: "A meadow." }]]) assert.equal(f(konu, [prompt], x).sahneler[0].prompt, prompt, konu);
});

test("avuca sığan eşyaya iki kol dolanmaz, yerdeki eşya elin yanında tutulmaz, titreyen parmak cümlesi yarım kalmaz (277 ve 282. deneme, 49. paket)", () => {
  const k = (prompt, olay = "") => ({ karakter: "a man", sahneler: [{ prompt, olay }] }), s = (p) => p.sahneler[0].prompt;
  assert.equal(s(sapindanTutan(k("Both of his arms wrapped tightly around the blue tennis ball against his chest, he runs."))), "both his hands closed tightly around the blue tennis ball against his chest, he runs.");
  for (const m of ["Both of his arms wrapped tightly around the large cardboard box, he walks.", "Her arms wrapped around the child, she waits.", "His arms wrapped around the jewelry box, he runs.", "His arms wrapped around the ring box, he runs."]) assert.equal(s(sapindanTutan(k(m))), m);
  const koku = "The dog presses its nose against the blue tennis ball held near the man's hand.";
  assert.equal(s(yerdekiElde(k(koku, "Adam yerdeki topa bakarken, köpek topu kokluyor."))), "The dog presses its nose against the blue tennis ball lying on the ground beside the man's hand.");
  for (const olay of ["Köpek adamın elindeki topu kokluyor.", "Adam yerdeki topu eline alır, köpek koklar."]) assert.equal(s(yerdekiElde(k(koku, olay))), koku, olay);
  assert.equal(anlikTarif({ karakter: "A burly man in his 40s with a thick beard, wearing a grey t-shirt; his thick fingers are trembling slightly.", sahneler: [] }).karakter, "A burly man in his 40s with a thick beard, wearing a grey t-shirt.");
});

test("karanlıkta parlayan göz karede çizilir, rengi filmin kendi sözünden gelir; sevinçten parlayan insan gözü ve gözü zaten yazan kare değişmez (280. deneme, 49. paket)", () => {
  const k = (olay, prompt, x = {}) => parlayanGoz({ karakter: "a man", ...x, sahneler: [{ olay, prompt }] }).sahneler[0].prompt, son = " Medium shot, eye-level.";
  const bak = "He watches the darkness." + son;
  assert.match(k("Karanlığın içinden parlayan gözler sürüye doğru yaklaşır.", bak), /^He watches the darkness\. Deep in the darkness beyond, two small pale yellow eyes glint [^.]*\. Medium shot, eye-level\.$/);
  assert.match(k("Gece ormanda onlarca parlayan göz belirir.", bak), /several pairs of small pale yellow eyes/);
  assert.match(k("Mağaranın karanlığında kırmızı parlayan gözler açılır.", bak), /two small red eyes/);
  assert.match(k("Karanlıktaki parlayan gözlere bakar.", bak, { ucuncu: { ad: "the wolf", tarif: "a large wolf with amber eyes on four legs" } }), /two small amber eyes/);
  assert.match(k("Karanlığın içindeki parlayan gözlere bakar.", "He stares. Close-up of the face, eye-level."), /Medium shot from the side showing the face in profile and the dark corner ahead in the same frame, eye-level\.$/);
  for (const [olay, prompt] of [["Gece çocuğun parlayan gözleri annesine bakar.", bak], ["Karanlıkta çocuk parlayan gözlerle güler.", bak], ["Adam parlayan gözlerle pastaya bakar.", bak], ["Gözlerini gökyüzündeki parlayan aya diker.", bak], ["Karanlıkta parlayan gözler yaklaşır.", "A pair of glowing amber eyes peeks from a corner." + son]]) assert.equal(k(olay, prompt), prompt, olay);
});

test("sönük meşale yanana kadar sönük yazılır, el doluyken kuşakta durur; baştan yanan meşale değişmez (280. deneme, 49. paket)", () => {
  const film = (ipucu, ...x) => sonukIsik({ karakter: "A man in his 40s", kurgu: { ipucu }, sahneler: x.map(([prompt, olay = "", seslendirme = ""]) => ({ prompt, olay, seslendirme })) }).sahneler.map((y) => y.prompt);
  const s = film("Çobanın elindeki sönük meşale", ["He grips the wooden torch with both hands. Medium shot."], ["He pulls his long staff closer. Wide shot."], ["He swings the blazing torch toward the wolf. Medium shot."]);
  assert.deepEqual(s, ["He grips the unlit wooden torch with both hands. Medium shot.", "He pulls his long staff closer. The unlit torch is tucked under his belt. Wide shot.", "He swings the blazing torch toward the wolf. Medium shot."]);
  assert.equal(film("", ["She sets a lantern on the table.", "Kadın feneri yakmaz."])[0], "She sets an unlit lantern on the table.");
  for (const x of [["Yanan meşale", ["He grips the torch."], ["He runs."]], ["Sönük meşale", ["He swings the burning torch."], ["He grips the torch."]], ["Sönük fener", ["The unlit lantern hangs on the wall."]], ["Sönük umut", ["He holds the lantern."]]]) assert.deepEqual(film(...x), x.slice(1).map((y) => y[0]), x[0]);
});

test("sönük ışığı yaktığını yalnız söyleyen hikâye döner, yakışı olayda gösteren kalır (280. deneme, 49. paket)", () => {
  const S = (...x) => x.map(([olay, seslendirme = ""]) => ({ olay, seslendirme })), soz = "Çoban meşaleyi kurdu uzaklaştırmak için son anda yaktı!", ipucu = { ipucu: "Çobanın elindeki sönük meşale" };
  assert.equal(gorunmeyenYakis(ipucu, S(["Çoban bekler."], ["Çoban meşaleyi sallar, kurt kaçar.", soz])), soz);
  assert.equal(gorunmeyenYakis(ipucu, S(["Çoban çakmak taşını çakar, meşale tutuşur."], ["Çoban meşaleyi sallar.", soz])), "");
  assert.equal(gorunmeyenYakis({ ipucu: "Çobanın değneği" }, S(["Çoban bekler."], ["Kurt kaçar.", "Kurt çobanın canını yaktı!"])), "");
  assert.equal(gorunmeyenYakis(ipucu, S(["Çoban bekler."], ["Kurt yaklaşır.", "Meşale hiç yanmadı, kurt yine de kaçtı!"])), "");
});

test("kepenek, şalvar, kuşak gibi giysi adları görüntü yapay zekâsının bildiği sözle yazılır (280. deneme, 49. paket)", () => {
  const q = turkceGiysi({ karakter: "A man, wearing a thick charcoal felt kepenek with a high collar, dark wool şalvar and a red kuşak.", ikinci: { ad: "the boy", tarif: "a boy in a blue yelek." }, sahneler: [{ prompt: "The thick felt of his kepenek rustles. Kepeneks hang on the wall." }] });
  assert.equal(q.karakter, "A man, wearing a thick charcoal felt shepherd's cloak, wide-shouldered, stiff and sleeveless down to the shins, with a high collar, dark wool baggy trousers gathered at the ankles and a red wide cloth sash around the waist.");
  assert.equal(q.ikinci.tarif, "a boy in a blue buttoned vest."); assert.equal(q.sahneler[0].prompt, "The thick felt of his cloak rustles. Cloaks hang on the wall.");
  const ayni = { karakter: "A man in a wool coat.", sahneler: [{ prompt: "He waits." }] }; assert.equal(turkceGiysi(ayni), ayni);
});

const KEMAL = "65 yaşındaki tarihçi Kemal, torunu ve köpeğiyle eski kentin taş sokağında yıllardır açılmayan ağır kent kapısını omzuyla iterek açar";
test("konu iki yoldaşı birlikte söylüyorsa ilk ve son sahnede üçü birliktedir; aranan, bekleyen ya da konuda olmayan yoldaşa dokunulmaz (1 Ocak 15:00 videosu, 49. paket)", () => {
  for (const x of [KEMAL, "Kadın oğlu ve kızıyla denize gider", "Yaşlı seyyah, torunu ve atıyla yola çıkar", "Genç hamal, küçük kardeşi ve köpeğiyle arabayı durdurur", "Adam karısı ve iki çocuğuyla taşınır", "Genç çırak, yaşlı ustası ve eşeğiyle yolu açar"]) assert.ok(ucluKonu(x), x);
  for (const x of ["Dede torunuyla balık tutar", "Adam kaybolan torunu ve köpeğini arar", "Kızı ve köpeği evde bekleyen adam", "Kadın ekmek ve peyniriyle yola çıkar", "Kedi ve köpek kavga eder", ""]) assert.ok(!ucluKonu(x), x);
  const p = (...x) => ({ karakter: "A man in his late sixties", ikinci: { ad: "the grandson", tarif: "a boy of ten" }, ucuncu: { ad: "the dog", tarif: "a brown dog" }, sahneler: x.map((prompt) => ({ prompt })) });
  const a = p("He thrusts his shoulder against the gate, his grandson and the dog beside him. Wide shot.", "He pushes. The dog barks. Wide shot.", "He opens the gate. The dog springs forward. Medium wide shot.");
  assert.deepEqual(ucuBirlikte(a, KEMAL).sahneler.map((x) => x.prompt), [a.sahneler[0].prompt, a.sahneler[1].prompt, "He opens the gate. The dog springs forward. The grandson stands close beside him, looking the same way. Medium wide shot."]);
  assert.match(ucuBirlikte(p("He runs down the slope. The dog runs behind him.", "The grandson waits.", "He hugs the grandson and the dog."), KEMAL).sahneler[0].prompt, /The grandson runs along beside him\.$/);
  for (const [q, konu] of [[a, "Dede torunuyla kapıyı açar"], [p("He rows the boat. The dog sits.", "The grandson waves.", "He hugs the grandson and the dog."), KEMAL], [p("He waits. The dog sits.", "He runs.", "He sits. The dog sleeps."), KEMAL]]) assert.deepEqual(ucuBirlikte(q, konu), q);
});

test("yalnız bir ara karede beliren, hiçbir sözde geçmeyen eşya yazılmaz; iş onunla yapılıyorsa, konuda ya da olayda geçiyorsa kalır (1 Ocak 15:00 videosu, 49. paket)", () => {
  const p = (iki, ek = {}, olay = "Kemal kapıya yüklenir") => ({ karakter: "A man", nesne: { ad: "the history book", tarif: "a thick book with a maroon cover" }, sahneler: [{ prompt: "He pushes the gate. Wide shot.", olay }, { prompt: iki, olay }, { prompt: "He opens the gate. Wide shot.", olay }], ...ek });
  const q = ortadaBeliren(p("He shifts his grip, the maroon history book sliding down his shoulder as he leans harder against the gate, the teal collar catching light. The dog barks. Medium wide shot, push-in, the book's red cover visible, the gate in the frame."), KEMAL);
  assert.equal(q.sahneler[1].prompt, "He shifts his grip as he leans harder against the gate, the teal collar catching light. The dog barks. Medium wide shot, push-in, the gate in the frame."); assert.equal(q.nesne, null);
  const yan = "He shifts his grip, the history book sliding down his shoulder. The dog barks. Wide shot.";
  for (const [x, konu] of [[p("He shifts his grip, dropping the history book. The dog barks. Wide shot."), KEMAL], [p("He opens the history book. The dog barks. Wide shot."), KEMAL], [p(yan), "Kemal eski kitabıyla kapıyı açar"], [p(yan, {}, "Kemal omzundaki kitabı tutar"), KEMAL], [p(yan, { nesne: { ad: "the gizmo", tarif: "a gizmo" } }), KEMAL], [p(yan, { karakter: "A man with a history book under his arm" }), KEMAL]]) assert.equal(ortadaBeliren(x, konu), x, x.sahneler[1].prompt);
});

test("aralanan kapının önünde duran kişi içeride çizilmez, neye yaslandığı yazılır (1 Ocak 15:00 videosu, 49. paket)", () => {
  const S = (prompt, yer = "Inside the dim interior of the ancient gate") => acilanKapi({ karakter: "A man", dunya: "A narrow cobblestone street, the gate at its end", sahneler: [{ prompt, yer }] }).sahneler[0];
  assert.deepEqual(S("He feels it give way. The gate now stands ajar, revealing a dark interior lit by a sliver of light."), { prompt: "He feels it give way. The gate now stands ajar, revealing a dark space beyond it lit by a sliver of light.", yer: "" });
  for (const x of ["The gate now stands ajar, revealing a dark interior. He steps inside.", "He enters as the door opens, showing a dark hall.", "He lights a lamp."]) assert.equal(S(x).yer, "Inside the dim interior of the ancient gate", x);
  const Y = (...x) => yaslandigi({ karakter: "A man", sahneler: x.map((prompt) => ({ prompt })) }).sahneler.map((y) => y.prompt);
  assert.equal(Y("He thrusts his shoulder against the massive stone gate.", "He shifts his grip as he leans harder, the collar catching light.")[1], "He shifts his grip as he leans harder against the gate, the collar catching light.");
  for (const x of [["He sits.", "He leans harder."], ["He leans against the wall.", "He presses against the door. He pushes harder."], ["He leans against the gate.", "He pushes hard against the gate."], ["He leans against the gate.", "He pushes the cart."]]) assert.deepEqual(Y(...x), x);
});

test("son karede yalnız duygu yazılıysa kahramana bir bakış ve iş verilir; işi ya da baktığı yer olan sahne değişmez (1 Ocak 15:00 videosu, 49. paket)", () => {
  const S = (son, ek = {}) => sonBakis({ karakter: "A man", sahneler: [{ prompt: "He pushes." }, { prompt: son }], ...ek }).sahneler[1].prompt;
  assert.equal(S("He finally feels the gate give way, his shoulders relax, a relieved smile spreads across his face. Medium wide shot."), "He finally feels the gate give way, his shoulders relax, a relieved smile spreads across his face. He keeps one palm flat on the edge of the gate and leans in to look through the opening. Medium wide shot.");
  assert.equal(S("She stands by the fence. The boy laughs. Wide shot.", { ikinci: { ad: "the boy", tarif: "a boy" } }), "She stands by the fence. The boy laughs. She keeps her eyes on the boy, her head turned that way. Wide shot.");
  const cocuk = { ikinci: { ad: "the boy", tarif: "a boy" } };
  assert.equal(S("He stands panting. The dog nuzzles his leg. Wide shot, the boy beside him.", { ...cocuk, ucuncu: { ad: "the dog", tarif: "a dog" } }), "He stands panting. The dog nuzzles his leg. He keeps his eyes on the dog, his head turned that way. Wide shot, the boy beside him.");
  assert.equal(S("She relaxes her shoulders, a look of relief on her face. The boy laughs.", cocuk), "She relaxes her shoulders, a look of relief on her face. The boy laughs. She keeps her eyes on the boy, her head turned that way.");
  for (const x of ["He smiles at the boy. Wide shot.", "He stands still, eyes fixed on the boy. Wide shot.", "He smiles. He hands the cup to the boy.", "He smiles, hands resting on the boy's shoulders.", "He stands. The boy waits in the background.", "He sleeps. The boy smiles.", "He closes his eyes and smiles. The boy laughs.", "The boy laughs."]) assert.equal(S(x, cocuk), x, x);
  assert.equal(sonBakis({ karakter: "A man", sahneler: [{ prompt: "He smiles. The boy laughs." }, { prompt: "He runs." }], ...cocuk }).sahneler[0].prompt, "He smiles. The boy laughs.");
});

test("son söz filmde hiç duyulmayan sesi ya da hiç anılmayan kayıp kişiyi anlatamaz (1 Ocak 15:00 videosu, 49. paket)", () => {
  const S = (soz, olaylar = ["Kemal kapıya omuz verir", "Kemal kapıya yüklenir", "Kapı aralanır"], konu = KEMAL) => yoktanGelen(konu, {}, olaylar.map((olay, i) => ({ olay, seslendirme: i === olaylar.length - 1 ? soz : "Kemal kapıya yükleniyor!" })));
  for (const x of ["Kapının ardındaki ses, aslında kaybolan dostunu şimdi çağırıyordu.", "Ses yıllardır onu bekliyordu!", "Kemal yıllardır kayıp kardeşini arıyordu!"]) assert.equal(S(x), x);
  assert.equal(S("Duyduğu ses kendi torununundu!", ["Kemal kapının ardından bir çığlık duyar", "Kapı aralanır"]), "");
  assert.equal(S("Kayıp köpeği kapının ardındaydı!", ["Kemal köpeğinin izini sürer", "Kapı aralanır"], "Adam köpeğini arıyor"), "");
  for (const x of ["Kapı sessizce açıldı!", "Kapının ardında eski bir bahçe vardı!", "Kemal anahtarı hiç kaybetmemişti!", ""]) assert.equal(S(x), "", x);
  for (const x of ["Kayıp oğlu geri dönmüştü!", "Bu, kayıp eşinin kuşuydu!"]) assert.equal(S(x, ["Asker kapıyı çalar", "Kadın askere sarılır"], "Savaştan dönen asker"), "", x);
  assert.equal(S("Kasetteki ses annesinindi!", ["Kız kutudan bir kaset çıkarır", "Kız kaseti dinler"]), "");
  assert.equal(S("Ses çok eskiydi!", ["", ""]), "", "olayı yazılmamış hikâyeye karışılmaz");
});

test("kahramanın yerinden aldığı eşyanın ikizi mekân yazısında durmaz; kıpırdamayan eşya kalır (281. deneme, 50. paket)", () => {
  const D = (dunya, ...x) => mekandakiEsya({ karakter: "A man", dunya, sahneler: x.map((prompt) => ({ prompt })) }).dunya, SALON = "Interior of a vast library with tall wooden shelves and long oak tables.";
  assert.equal(D(`${SALON} The old book lies on the wooden table. The shelves stand on the right.`, "He pulls the heavy old book from the dark shelf."), `${SALON} The shelves stand on the right.`);
  assert.equal(D("A wide harbour with a stone quay and ropes. The sealed chest lies on the left, the white boathouse stands on the right.", "He sits.", "He pushes the sealed chest."), "A wide harbour with a stone quay and ropes. The white boathouse stands on the right.");
  assert.equal(D("A wide harbour with a stone quay. The white boathouse stands on the right, and the lantern hangs on the left.", "He lifts the lantern."), "A wide harbour with a stone quay. The white boathouse stands on the right.");
  assert.equal(D(`${SALON} The rusty box sits on the left, resting on a damp stone step, covered in dust.`, "He lifts the rusty box."), SALON, "ardındaki ortaç da gider");
  const masa = `${SALON} The old book lies on the wooden table.`;
  for (const x of ["He looks at the old book.", "He takes the page of the book.", "He pulls the book cover straight.", "She opens the door beside the book.", "He drags the sack toward the old book.", "He carries the lamp past the old book."]) assert.equal(D(masa, x), masa, x);
  assert.equal(D("A dark room. The old book lies on the table.", "He takes the old book."), "A dark room. The old book lies on the table.", "çok kısa kalacak mekân yazısına dokunulmaz");
});

test("ayrılık kaç yıl sürdüyse evlat ondan büyüktür; kısa ayrılık, küçük çocuk ve meslek yılı yaşa dokunmaz (50. paket)", () => {
  const Y = (konu, k, t, olay = "") => { const q = ayrilikYasi({ karakter: k, ikinci: { ad: "the daughter", tarif: t }, sahneler: [{ olay: "", prompt: "He waits." }, { olay, prompt: "He walks." }] }, konu); return [q.karakter, q.ikinci.tarif]; };
  const HAPIS = "Haksız yere hapis yatan adam otuz yıl sonra serbest kalır, kapıda bekleyen kızı onu tanımaz", BABA = "A man in his late 50s, tall", KIZ = "A woman in her late 20s, long ash-blonde hair, pale skin";
  assert.deepEqual(Y(HAPIS, BABA, KIZ), [BABA, "A woman in her mid 30s, long ash-blonde hair, pale skin"]);
  assert.deepEqual(Y(HAPIS, BABA, KIZ, "Adam yolun karşısında duran saçları ağarmış kadına doğru ağır adımlarla ilerler."), ["A man in his mid 60s, tall", "A woman in her mid 40s, long ash-blonde hair streaked with grey, pale skin"]);
  assert.deepEqual(Y(HAPIS, BABA, KIZ, "Saçları ağarmış adam kızına doğru yürür."), [BABA, "A woman in her mid 30s, long ash-blonde hair, pale skin"], "ağaran saç babanındır");
  assert.deepEqual(Y("Yirmi yıl sonra köyüne dönen baba oğlunu değirmende bulur", "A man in his 40s", "A man in his twenties, dark hair"), ["A man in his mid 40s", "A man in his mid 20s, dark hair"]);
  for (const x of ["Beş yıl sonra dönen baba kızıyla kavuşur", "On yıl sonra dönen baba küçük kızını kucaklar", "Otuz yıllık değirmenci oğluyla karşılaşır", "Otuz yıl sonra dönen adam eski sevgilisini bulur", "Son yıl kaybolan kızını arayan baba", "Kırk yıldır aynı dükkânda çalışan adam kızına keman yapar"]) assert.deepEqual(Y(x, BABA, KIZ), [BABA, KIZ], x);
  assert.deepEqual(Y(HAPIS, BABA, "A woman in her 40s, dark hair"), ["A man in his late 50s, tall", "A woman in her 40s, dark hair"]);
});

test("uzakta bekleyen ikinci kişi yüz çekiminin dışında kalmaz (50. paket)", () => {
  const O = (m, ad = "the daughter") => oburuGorunur({ karakter: "A man in his late 50s", ikinci: { ad, tarif: "a woman" }, sahneler: [{ prompt: "He waits." }, { prompt: m }] }).sahneler[1].prompt;
  for (const d of ["stands motionless in the distance, watching him", "waits across the wet road", "is standing at the far end of the platform"]) assert.match(O(`He walks toward the road. The daughter ${d}. Close-up of the face, 50mm lens.`), /Medium wide shot, eye-level, gentle push-in, him and the daughter both whole in the frame\.$/, d);
  for (const m of ["He walks on. The daughter stands beside him. Close-up of the face, 50mm lens.", "He looks at the road in the distance. Close-up of the face, 50mm lens.", "The daughter stands in the distance. Macro insert shot of the old photograph, close-up."]) assert.equal(O(m), m, m);
});

test("belde tutulan ve cepten sarkan ipucu ilk karede görünür (50. paket)", () => {
  const E = (olay, prompt, nesne) => olayinEsyasi({ karakter: "A woman in her 20s", nesne, sahneler: [{ olay, prompt }, { olay: "", prompt: "She waits." }] }).sahneler[0].prompt;
  const KOSAR = "She runs toward the wagon. A three-quarter front tracking shot.";
  assert.equal(E("Genç kadın vagona yaklaşır ve belindeki köpek tasmasını sıkıca tutar.", KOSAR), "She runs toward the wagon. She keeps one hand on a leather collar hanging at her waist. A three-quarter front tracking shot.");
  assert.match(E("Kadın kapıya koşarken cebinden eski bir köpek oyuncağı sarkıyor.", KOSAR, { ad: "the old bone toy", tarif: "a small toy" }), /The old bone toy hangs halfway out of her pocket\./);
  for (const [o, m] of [["Kadın belindeki köpek tasmasını sıkıca tutar.", "She pushes the wagon with both hands. Medium shot."], ["Kadın belindeki tasmayı yere atar.", KOSAR], ["Kadın duvardan sarkan oyuncağı görmez.", KOSAR], ["Kadın cebinden oyuncağı düşürür.", KOSAR]]) assert.doesNotMatch(E(o, m), /hanging at her waist|halfway out/, o);
});

test("hayvanın kendi gövdesi ayrı eşya sayılmaz, ahtapotun kolu kusur değildir (50. paket)", () => {
  const B = (karakter, ad, prompt) => { const q = bedeniEsya({ karakter, nesne: { ad, tarif: "a small patch of pink fleshy matter" }, sahneler: [{ prompt: "It waits." }, { prompt }] }); return [q.nesne, q.sahneler[1].prompt]; };
  assert.deepEqual(B("A young octopus with eight flexible arms", "the soft tissue", "The soft tissue emerges from the crack first."), [null, "Its soft body emerges from the crack first."]);
  assert.deepEqual(B("A red fox", "the bushy tail", "It wraps the bushy tail around the stone."), [null, "It wraps its tail around the stone."]);
  for (const [k, ad] of [["A young lion cub", "the paw prints"], ["A man in his 40s", "the wooden hand"], ["A red fox", "the eagle feather"], ["A tin robot", "the metal arm"]]) assert.ok(B(k, ad, "It waits.")[0], ad);
});

test("dünya aynı eşyaya iki yer vermez; gömülen kap çukura iner, boğazına kadar gömülü testi öyle yazılır (51. paket)", () => {
  const D = (dunya) => ortadaYazan({ dunya, sahneler: [{ prompt: "He waits." }] }).dunya;
  assert.equal(D("A parched field. A small, fragile green sapling stands alone in the center. The sapling stands on the left. The air is hazy."), "A parched field. A small, fragile green sapling stands alone in the center. The air is hazy.");
  assert.equal(D("A round stone well sits in the middle of the yard. The stone well stands on the left, the old oak on the right."), "A round stone well sits in the middle of the yard. The old oak on the right.");
  for (const x of ["A small sapling stands alone in the center. The stone well stands on the left.", "The sapling stands on the left. The air is hazy.", "A boat rests in the middle distance. The boat lies on the left.", "A table stands in the center. The chair stands on the left, the table on the right."]) assert.equal(D(x), x);
  const G = (olay, prompt, konu = "") => gomulenKap({ sahneler: [{ olay, prompt }] }, konu).sahneler[0].prompt;
  assert.equal(G("Yaşlı samuray testiyi fidanın dibine yavaşça bastırarak gömer.", "He kneels, pressing the heavy clay pot into the dirt beside the sapling."), "He kneels, lowering the heavy clay pot into a freshly dug hole in the dirt beside the sapling.");
  assert.equal(G("Kadın kutuyu bahçeye gömer.", "She pushes her small tin box down into the soft soil."), "She lowers her small tin box into a freshly dug hole in the soft soil.");
  assert.equal(G("Testi boğazına kadar toprağa gömülürken su sızar.", "He watches the water. A droplet falls from the heavy clay pot. Medium shot."), "He watches the water. The heavy clay pot is buried up to its neck in the earth, only its rim above the ground. A droplet falls from the heavy clay pot. Medium shot.");
  for (const [o, m] of [["Çocuk kovayı kuma bastırır.", "He presses the small box into the sand."], ["Testi boğazına kadar toprağa gömülür.", "The clay pot is buried to the rim. He waits."], ["Adam boğazına kadar borca gömülür.", "He looks at the clay jar."], ["Kadın yüzünü yastığa gömer.", "She presses her face into the pillow."], ["Köylü tohumu gömer.", "He presses the seed into the soil."]]) assert.equal(G(o, m), m, o);
});

test("masal varlığı kahramanken insan tarifiyle başlamaz, öteki varlığın da tarifi yazılır (51. paket)", () => {
  const KONU = "Hızlı bir goblin dev çarkı çevirerek dev kertenkeleyi durdurur", G = (karakter, konu = KONU) => yaratikGovdesi({ karakter, sahneler: [{ prompt: "It waits." }] }, konu).karakter;
  assert.equal(G("A man in his late 30s, a fast goblin, muscular build, olive skin, wearing a short teal linen tunic; a yellow scarf."), "A waist-high goblin with wrinkled moss green skin, long pointed ears, a hooked nose and large yellow eyes, wearing a short teal linen tunic; a yellow scarf.");
  assert.match(G("A young woman, a goblin, fair skin, wearing a red cloak."), /^A waist-high goblin woman with .*, wearing a red cloak\.$/);
  assert.match(G("A man, a mighty orc, tan skin.", "ork köye saldırır"), /^A broad-shouldered orc with dark green skin/);
  for (const [k, konu] of [["A small green goblin with long pointed ears and large yellow eyes, wearing a vest.", KONU], ["A man in his 40s, a miner, wearing a leather apron.", KONU], ["A boy in a goblin mask", "goblin maskesi takan çocuk"], ["A man in his 30s, an orc hunter", "orkestra şefi sahneye çıkar"], ["A man in his 30s, an orc hunter", "Orka yavrusunu kurtarır"], ["A man in his 50s, a centaur keeper", "Beyaz at adamın omzuna başını koyar"]]) assert.equal(G(k, konu), k, konu);
  const V = varlikKarede({ karakter: "A waist-high goblin with green skin", ikinci: null, sahneler: [{ olay: "Dev kertenkele ormanda koşar.", prompt: "The lizard crashes through the ferns. Wide shot." }, { olay: "Goblin çarkı çevirir.", prompt: "The goblin turns the wheel. Medium shot." }] }, KONU);
  assert.equal(V.ikinci.ad, "the giant lizard"); assert.match(V.ikinci.tarif, /four bent clawed legs/);
});

test("yalnız öteki varlığın koştuğu sahnede kamera orada olmayan kahramanın yüzünü istemez (51. paket)", () => {
  const p = (prompt, ikinci = { ad: "the giant lizard", tarif: "a bus-sized lizard with green scales" }) => otekininCekimi({ karakter: "A waist-high goblin with green skin", ikinci, sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(p("The lizard crashes through the ferns. The shaded side of the goblin's face is softly lit. A three-quarter front tracking shot showing the whole face, moving back in front of him at running speed."), "The lizard crashes through the ferns. Wide tracking shot from the side, moving beside the giant lizard at running speed, its whole body in the frame.");
  assert.match(p("The lizard lifts its flat head. Close-up of his whole face."), /the giant lizard whole in the frame\.$/);
  for (const m of ["The lizard crashes through the ferns. The goblin runs after it. Medium shot, the whole face in the frame.", "The lizard crashes through the ferns. Wide shot from above.", "He watches the lizard. Close-up of the whole face."]) assert.equal(p(m), m);
  const INSAN = "The assistant runs to the door. Medium shot, the whole face in the frame, moving beside him."; assert.equal(p(INSAN, { ad: "the young assistant", tarif: "a man in his early 20s" }), INSAN);
});

test("yan hayvan kahramanla aynı türdense onu yalnız tam adı gösterir: fırtınadaki su samurunun karesine uyuyan yavru konmaz (358. deneme)", () => {
  const yavru = { ad: "the baby otter", tarif: "a tiny light brown otter pup" }, T = "An otter with thick dark brown fur";
  const p = (prompt) => otekininCekimi({ karakter: T, ikinci: yavru, sahneler: [{ prompt }] }).sahneler[0].prompt;
  const TEK = "The otter hauls the heavy sail cloth toward the crack. Three-quarter front tracking shot showing the whole face, eye-level."; assert.equal(p(TEK), TEK);
  assert.match(p("The baby otter squeaks in the nook. Close-up of his whole face."), /the baby otter whole in the frame\.$/);
  const k = (x) => kimlerKadrajda(x, "", [{ ad: "baby otter", insan: false }], T);
  assert.match(k("The otter slides past the baby otter. Medium wide shot, eye-level."), /it and the baby otter both whole in the frame\.$/);
  assert.match(k("The baby otter squeaks. Medium wide shot, eye-level."), /, the baby otter whole in the frame\.$/);
  assert.equal(k("The otter climbs the rope. Medium wide shot, eye-level."), "The otter climbs the rope. Medium wide shot, eye-level.");
  for (const ad of ["the baby (otter", "the baby [otter", "the baby *otter"]) assert.doesNotThrow(() => kimlerKadrajda("The otter slides past the baby otter. Medium wide shot, eye-level.", "", [{ ad, insan: false }], T), ad);
});

test("izleyiciden söz eden olay kahramanın işinde biter, gösterideki seyirci kalır (51. paket)", () => {
  assert.equal(izleyicisiz("Adam huniye fısıldamaya devam ederken, izleyici onun boş bir odada yalnız olduğunu fark eder."), "Adam huniye fısıldamaya devam eder.");
  assert.equal(izleyicisiz("Kız kapıyı açar ve izleyici içerideki kediyi görür."), "Kız kapıyı açar.");
  for (const x of ["Sihirbaz sahnede şapkasını gösterirken izleyiciler tavşanı görür.", "Çocuk koşarken düşer.", "Adam televizyon izler ve uyur."]) assert.equal(izleyicisiz(x), x);
});

test("yan odadaki kişi kahramanın odasında çizilmez, yalnız denen sahnede görünmez (51. paket)", () => {
  const p = yanOdada({ karakter: "A man in his 40s", ikinci: { ad: "the young assistant", tarif: "a man in his 20s" }, dunya: "Interior of a workshop. The mahogany workbench stands on the left, the oak door stands on the right.", nesne: { ad: "the metal funnel" }, sahneler: [
    { olay: "Adam huniye fısıldar, odada yalnız başınadır.", prompt: "He whispers into the metal funnel. The young assistant hears a faint crackle. Dust dances in the light. Medium shot." },
    { olay: "Yan odadaki genç adam sesi duyunca kapıya koşar.", prompt: "The young assistant runs toward the oak door. The metal funnel remains on the workbench in the background. His face shows astonishment. Medium shot." },
  ] });
  assert.equal(p.sahneler[0].prompt, "He whispers into the metal funnel. Dust dances in the light. Medium shot.");
  assert.match(p.sahneler[1].yer, /^Elsewhere, inside the small plain room next door/);
  assert.equal(p.sahneler[1].prompt, "The young assistant runs toward the oak door. His face shows astonishment. Medium wide shot, eye-level, gentle push-in, the young assistant whole in the frame.");
  const ayni = { karakter: "A man", ikinci: { ad: "the assistant", tarif: "a man" }, sahneler: [{ olay: "Çırak ustasının yanında durur.", prompt: "The assistant stands beside him. Medium shot." }] };
  assert.equal(yanOdada(ayni), ayni);
});

test("kimseye söylenmeyen sır filmde geçer (51. paket)", () => {
  const S = (konu, olay, seslendirme = "Fırtına kopuyordu!") => sirGecmeyen(konu, [{ olay, seslendirme }]);
  assert.equal(S("uçan kız bunu kimseye söylemez", "Kız fırtınada fenere uçar."), "kimseye söylemez");
  for (const [k, o] of [["uçan kız bunu kimseye söylemez", "Kız köylüler gelince bulutun arkasına saklanır."], ["ailenin sırrı", "Kadın sandığı açar."], ["sırt çantası kaybolan çocuk", "Çocuk çantayı arar."], ["kimse yokken dans eden adam", "Adam dans eder."]]) assert.equal(S(k, o), "", k);
  assert.equal(S("bunu kimseye anlatmayan çocuk", "Çocuk eve döner.", "Bunu hiç kimse bilmeyecekti!"), "");
});

test("son sahnede kim olduğu söylenmeyen yabancı çıkmaz (51. paket)", () => {
  const S = (konu, once, son, soz, kahraman = "") => yabanciSon(konu, { kahraman }, [{ olay: once, seslendirme: "Bekliyordu!" }, { olay: son, seslendirme: soz }]);
  assert.match(S("mektubunu hiç göndermeyen aşık", "Tamirci zarfı cebine koyar.", "Bir yabancı, çekmecedeki kurdeleyi çözer.", "Mektupları, sevdiği kadının huzuru bozulmasın diye saklıyordu.", "genç saat tamircisi"), /^bir yabancı/);
  for (const [k, a, b, z] of [["yabancıyla tanışan kız", "Kız bekler.", "Bir yabancı elini uzatır.", "Trende tanıştılar."], ["bekleyen dede", "Dede bekler.", "Genç bir adam kapıdan girer.", "Gelen, yıllar önce kurtardığı oğluydu."], ["kapı", "Bir kadın bekler.", "Bir kadın kapıyı açar.", "Kapı açıldı."], ["kapı", "Dede bekler.", "Bir el feneri yanar.", "Işık geldi."], ["kapı", "Dede bekler.", "Dede kapıyı açar.", "Kapı açıldı."]]) assert.equal(S(k, a, b, z), "", b);
});

test("posta kutusu dükkânın içinde durmaz, cebe konan zarf görünür (51. paket)", () => {
  const P = { karakter: "A man in his 20s", dunya: "Interior of a dusty clock repair shop, dark oak walls. The mailbox stands on the left, the heavy workbench stands on the right. Soft light.", sahneler: [
    { olay: "Tamirci zarfı uzatacakken durur ve mektubu cebine geri koyar.", prompt: "He walks toward the mailbox, the envelope held against his chest. The workbench sits in the dark background. Three-quarter front tracking shot showing the whole face." },
    { olay: "Tamirci zarfları inceler.", prompt: "He stares at the envelopes. Medium shot." }] }, q = icerdekiPosta(P);
  assert.equal(q.dunya, "Interior of a dusty clock repair shop, dark oak walls. The heavy workbench stands on the right. Soft light.");
  assert.equal(q.sahneler[0].yer, "Elsewhere, on the street in front of the shop, a red iron mailbox beside the kerb");
  assert.doesNotMatch(q.sahneler[0].prompt, /workbench/); assert.equal(q.sahneler[1].yer, undefined);
  for (const dunya of ["A quiet street. The mailbox stands on the left.", "Interior of a glass-walled bus stop with a bench.", "Interior of a shop. The counter stands on the left."]) { const p = { ...P, dunya }; assert.equal(icerdekiPosta(p), p, dunya); }
  assert.equal(cebeKoyan(P).sahneler[0].prompt, "He walks toward the mailbox, the envelope held against his chest. He stops and slides the envelope back into his pocket. The workbench sits in the dark background. Waist-up medium shot, eye-level, gentle push-in, the whole face and both hands in the frame.");
  assert.equal(cebeKoyan(P).sahneler[1].prompt, P.sahneler[1].prompt);
  const VAR = { karakter: "A man", sahneler: [{ olay: "Adam anahtarı cebine koyar.", prompt: "He slips the key into his coat pocket. Medium shot." }] }; assert.equal(cebeKoyan(VAR).sahneler[0].prompt, VAR.sahneler[0].prompt);
});

test("genç kahraman filmin ortasında yaşlanmaz, konu yılları anlatıyorsa dokunulmaz (51. paket)", () => {
  const Y = (konu, kahraman, ...o) => yaslananKahraman(konu, { kahraman }, o.map((olay) => ({ olay })));
  assert.equal(Y("mektubunu hiç göndermeyen aşık", "genç bir saat tamircisi", "Genç tamirci zarfı cebine koyar.", "Yaşlı adam zarf destesini inceler."), "yaşlı adam zarf destesini inceler.");
  for (const x of [["yaşlanan adam", "genç bir balıkçı", "Genç balıkçı ağ atar.", "Yaşlı adam ağ çeker."], ["çırak ve usta", "genç çırak ve yaşlı usta", "Çırak ateş yakar.", "Yaşlı usta bakar."], ["hemşire", "genç hemşire", "Hemşire koşar.", "Kemanına sarılan yaşlı adamı kaldırır."], ["komşu", "genç kadın", "Yaşlı adam kapıyı çalar.", "Yaşlı adam içeri girer."], ["kırk yıl sonra", "genç aşık", "Genç aşık bekler.", "Yaşlı adam bekler."]]) assert.equal(Y(...x), "", x[0]);
});

test("olayı kamera yapmaz: kamera sözü düşer, öznesi kamera olan olay geri döner (52. paket)", () => {
  assert.equal(izleyicisiz("Marangoz parçayı yerine oturtunca, kamera geri çekilir ve teknenin bir oyuncak olduğu görülür."), "Marangoz parçayı yerine oturtunca, teknenin bir oyuncak olduğu görülür.");
  assert.equal(izleyicisiz("Komutan tacı alırken, kameranın odağı yerdeki boş sandığa kayar."), "Komutan tacı alırken, bakışı yerdeki boş sandığa kayar.");
  for (const x of ["Kamera dışarıdaki otlarla kaplanmış forumu göstererek bitişi izler.", "Kamera yavaşça yükselir ve köy görünür."]) assert.ok(KAMERA_OZNE.test(x), x);
  for (const x of ["Politikacı kameraya doğru gülümser.", "Kamera tamircisi merceği gösterir.", "Kadın kamerayı açar.", "Kamera çantası suya kayar."]) { assert.ok(!KAMERA_OZNE.test(x), x); assert.equal(izleyicisiz(x), x); }
});

test("evine dönmek isteyen kahramanın varışı son olayda görünür (290. deneme)", () => {
  const V = (konu, ...olaylar) => varisYok(konu, olaylar.map((olay) => ({ olay, seslendirme: "" })));
  const goblin = "ormanda kaybolan küçük goblin evine dönmeye çalışıyo";
  assert.match(V(goblin, "Goblin dalların arasında durur.", "Goblin hızla koşarken pelerininin parıltısı ormanın derinliklerindeki küçük bir ışığa ulaşır."), /evine dönmeye/);
  assert.match(V("köyüne dönmek isteyen asker", "Asker yürür.", "Asker tepede durup güneşe bakar."), /köyüne/);
  for (const [konu, son] of [
    [goblin, "Goblin mantar evinin kapısında annesine sarılır."],
    ["köyüne dönmek isteyen asker", "Asker çeşmenin başında kızını kucağına alır."],
    ["kaybolan kedi eve dönmeye çalışıyor", "Kedi paspasın üstüne kıvrılır."],
    ["gezegenine dönmeye çalışan uzaylı", "Uzaylı gemisine biner, gemi yıldızlara yükselir."],
    ["annesine kavuşmaya çalışan yavru fil", "Yavru fil annesinin bacağına yaslanır."],
    ["evine dönemeyen asker", "Asker siperde mektup yazar."],
    ["evine dönmek istiyor ama yolları kar kapatmış", "Adam otelin lobisinde uyur."],
    ["denize ulaşmaya çalışan kaplumbağa", "Kaplumbağa kumda yürür."],
  ]) assert.equal(V(konu, "Yola çıkar.", son), "", konu);
});

test("çevirmeli telefonda kulağa ahize gider, gövde masada kalır; cep telefonuna dokunulmaz (291. deneme)", () => {
  const P = (tarif, prompt, ad = "the old telephone") => ahizeTutan({ nesne: { ad, tarif }, sahneler: [{ olay: "", prompt }] });
  const q = P("a palm-sized vintage black rotary telephone with a coiled cord", "She lifts the old telephone toward her ear, her breath catching. The heavy black plastic presses against her cheek.");
  assert.equal(q.nesne.tarif, "a vintage black rotary telephone with a coiled cord");
  assert.equal(q.sahneler[0].prompt, "She lifts the handset of the old telephone toward her ear, its coiled cord hanging down to the base on the table, her breath catching. The handset presses against her cheek.");
  assert.match(P("an old corded phone", "He picks up the black phone and listens.").sahneler[0].prompt, /picks up the handset of the black phone and listens/);
  for (const [tarif, prompt, ad] of [
    ["a palm-sized black smartphone with a cracked screen", "She lifts the phone to her ear."], ["a small brass key with a coiled cord", "She lifts the key toward her face.", "the key"],
    ["a black rotary telephone", "He picks up the phone handset."], ["a black rotary telephone", "The old telephone stands on the shelf beside her."],
  ]) { const p = { nesne: { ad: ad || "the phone", tarif }, sahneler: [{ olay: "", prompt }] }; assert.deepEqual(ahizeTutan(p), p, prompt); }
});

test("utanınca kızaran kişinin boyun damarı değil yanağı görünür (292. deneme)", () => {
  const P = (konu, ...prompt) => kizaranYuz({ karakter: "A woman in her early 20s, slender build", sahneler: prompt.map((x) => ({ olay: "", prompt: x })) }, konu).sahneler.map((x) => x.prompt);
  const utanc = "neden utanınca kızarırız";
  assert.deepEqual(P(utanc, "She lowers her head, a small shy smile spreading. Her neck muscles tense as the veins become subtly prominent under the skin. Waist-up medium shot.", "She covers her burning cheeks with both hands. Medium wide shot."), [
    "She lowers her head, a small shy smile spreading. A warm rosy flush spreads across her cheeks and the tips of her ears. Waist-up medium shot.",
    "She covers her burning cheeks with both hands. The tips of her ears and her forehead turn a warm rosy pink. Medium wide shot."]);
  const hazir = "She looks down. Her cheeks turn bright red. Close-up of the face."; assert.deepEqual(P(utanc, hazir), [hazir]);
  for (const konu of ["güneşte yüzü kızaran çocuk", "domates neden kızarır", "kızaran ekmek", "gün batımında kızaran gökyüzü"]) { const m = "She stands still. The veins on her hand show."; assert.deepEqual(P(konu, m), [m], konu); }
});

test("sokak pencereden görünüyorsa sahnede odanın öbür yanında durmaz (291. deneme)", () => {
  const S = (dunya, prompt) => sokakPencerede(prompt, dunya);
  const oda = "Interior of a living room. The window is on the right, the street shows through the window.";
  assert.equal(S(oda, "She leans in. The window frame is on the right, the street is on the left. Medium shot."), "She leans in. The window frame is on the right. Medium shot.");
  assert.equal(S(oda, "She leans in. The street is on the left. Medium shot."), "She leans in. Medium shot.");
  for (const [d, m] of [[oda, "She sees the man on the street. The table is on the left."], ["A narrow street. The bakery is on the right.", "He runs. The street is on the left."], ["Interior of a workshop. The sea shows through the windows on the left.", "He saws. The sea is on the left."]]) assert.equal(S(d, m), m);
});

test("atölyede aynı tezgâh iki yanda çizilmez; gözdeki büyüteç karede görünür (293. deneme)", () => {
  const D = (dunya) => tekTezgah({ dunya, sahneler: [{ olay: "", prompt: "He saws." }] }).dunya;
  assert.equal(D("Interior of a workshop. The workbench lies on the left, the heavy wooden workbench stands on the right. Dim light."), "Interior of a workshop. The heavy wooden workbench stands on the right. Dim light.");
  assert.equal(D("The black stone stove stands on the left, and the stove sits on the right."), "The black stone stove stands on the left.");
  for (const d of ["The iron stove stands on the left, the stone stove stands on the right.", "The workbench stands on the left, the tall shelf stands on the right.", "The bed stands on the left, the small bed stands on the right.", "The old forge lies on the left, the forge stands on the right."]) assert.equal(D(d), d);
  const B = (olay, prompt) => gozundekiBuyutec({ dunya: "", sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  assert.equal(B("Çırak gözündeki büyüteçle dişliyi yerinden oynatır.", "The boy leans forward. The tweezers nudge a gear."), "The boy leans forward. A small black eye loupe is held in front of his right eye. The tweezers nudge a gear.");
  assert.match(B("Usta gözüne siyah büyüteç takar.", "She bends over the ring. The lamp glows."), /in front of her right eye/);
  for (const [o, m] of [["Çırak büyüteçle dişliye bakar.", "The boy leans forward."], ["Çırak gözündeki büyüteçle bakar.", "The boy leans in, a loupe over his eye."], ["Gözündeki yaşı siler.", "He wipes his eye."]]) assert.equal(B(o, m), m);
});

test("giysinin yırtığından ya da altından parlayan ipucu o karede yazılır (294. deneme)", () => {
  const B = (olay, prompt) => olayinEsyasi({ karakter: "", dunya: "", sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  assert.equal(B("Kalabalık bir adamı iterken, ceketin yırtık kısmından parlayan altın saat güneş ışığını yansıtır.", "He bumps into a passerby. Soft light."), "He bumps into a passerby. A watch glints through the tear in his jacket. Soft light.");
  assert.equal(B("Paltosunun altından görünen gümüş anahtarı fark eder.", "She walks on. Soft light."), "She walks on. A silver key glints from under her coat. Soft light.");
  for (const [o, m] of [["Yastığın altından görünen mektuba bakar.", "He stops. Light."], ["Ceketin altından çıkan kedi miyavlar.", "He stops."], ["Ceketin yırtığından parlayan yüzüğü görür.", "He stops. The ring glints."]]) assert.equal(B(o, m), m);
});

test("deri seleli bisiklet deri bisiklet olmaz; kardeş kahramana benzer; bakan büyük kardeş karede durur (295. deneme)", () => {
  const T = "a small vintage metal bicycle with a bright red frame and a black leather seat.", P = { karakter: "A man in his late teens, short messy black hair, dark brown eyes", ikinci: { ad: "the little brother", tarif: "a 7-year-old boy, messy blonde hair, bright blue eyes, wearing a yellow t-shirt" }, dunya: "A park. The single bicycle lies on the grass.", nesne: { ad: "the single bicycle", tarif: T },
    sahneler: [{ olay: "Küçük çocuk gidona dokunurken, büyük kardeş ona bakıyor.", prompt: "The little brother reaches out to touch the handlebar. His blonde hair stirs. Close-up of his face." }, { olay: "Büyük kardeş seleyi tutar.", prompt: "The big brother runs alongside the little brother. Medium shot." }] };
  const e = tekEsya(P); assert.equal(e.nesne.ad, "the bicycle"); assert.equal(e.nesne.tarif, T);
  assert.equal(tekEsya({ ...P, nesne: { ad: "the single cup", tarif: "a small cup made of hammered copper" } }).nesne.ad, "the copper cup");
  const k = kardesBenzer(P, "iki kardeş"); assert.equal(k.ikinci.tarif, "a 7-year-old boy, messy black hair, dark brown eyes, wearing a yellow t-shirt"); assert.match(k.sahneler[0].prompt, /His black hair stirs/);
  assert.match(kardesBenzer({ ...P, karakter: "A man in his thirties, short dark hair, green eyes" }, "iki kardeş").ikinci.tarif, /messy dark hair, bright blue eyes/);
  for (const q of [{ ...P, karakter: "An old man with gray hair, dark brown eyes", ikinci: { ad: "the son", tarif: "a man with brown hair, brown eyes" } }, { ...P, ikinci: { ad: "the friend", tarif: P.ikinci.tarif } }, { ...P, ikinci: { ad: "the sister", tarif: "a girl, dark brown hair, hazel eyes" } }]) assert.equal(kardesBenzer(q, "iki kardeş"), q);
  for (const konu of ["üvey kardeşini arayan çocuk", "evlatlık olduğunu öğrenen genç", "sarışın kardeşi"]) assert.equal(kardesBenzer(P, konu), P, konu);
  const b = bakanBuyuk(P).sahneler; assert.match(b[0].prompt, /^The little brother reaches out to touch the handlebar\. The big brother steps up right behind him, watching him\./); assert.match(b[0].prompt, /both of them whole in the frame\.$/); assert.equal(b[1].prompt, P.sahneler[1].prompt);
  const s = { ...P, sahneler: [{ ...P.sahneler[0], olay: "Küçük çocuk gidona dokunur." }, P.sahneler[1]] }; assert.equal(bakanBuyuk(s).sahneler[0].prompt, s.sahneler[0].prompt);
});

test("büyük yalnız bakan özneyse ve çocuğun yanındaysa kareye girer; beklenen, telefondaki ya da uzaktaki büyük girmez (denetim notu, #1079)", () => {
  const F = (olay, ek = "") => ({ ikinci: { ad: "the boy", tarif: "a 7-year-old boy, short black hair" }, karakter: "A woman in her thirties", sahneler: [{ olay, prompt: `The boy presses his forehead to the window.${ek} Close-up of his face.` }, { olay: "Babası içeri girer.", prompt: "The father walks in. Medium shot." }] });
  for (const olay of ["Oğlan gemi yapar, babası ona bakar.", "Oğlan gemi yaparken babası arkasında gülümser.", "Baba, oğlunu izler." .replace(",", ""), "Çocuk suya taş atar, baba sessizce oğlunu seyreder.", "Küçük çocuk gidona dokunurken, babası bisikleti kurdeleli haliyle yerde bırakıp ona bakıyor."])
    assert.match(bakanBuyuk(F(olay)).sahneler[0].prompt, /The father steps up right behind him, watching him\. Medium wide shot, .*both of them whole/, olay);
  for (const olay of ["Oğlan pencerede babasını bekler.", "Oğlan telefonda babayı izler, gülümser.", "Oğlan babasına bakar.", "Oğlan babasının saatine bakar.", "Babası kapıda bekler.", "Babası kapıdan ona bakar.", "Babası uzaktan ona bakar.", "Babası telefona bakar.", "Fotoğraftaki babası ona bakar.", "Oğlan babası gibi ona bakar.", "Oğlan babasını arar, kedi ona bakar.", "Babası ona bakmıyor.", "Babası uyurken kedi ona bakar.", "Babası gidince köpek ona bakar.", "Babası gelir ve kedi ona bakar.", "Babası bahçede odun keserken kedi ona bakar."])
    assert.equal(bakanBuyuk(F(olay)).sahneler[0].prompt, F(olay).sahneler[0].prompt, olay);
  assert.match(bakanBuyuk(F("Kadın çorbayı karıştırır, oğlan izler, babası ona bakar.", " The woman stirs the soup.")).sahneler[0].prompt, /all three of them whole in the frame\.$/);
  const IKI = { ...F("Oğlan gemi yapar, babası ona bakar."), sahneler: [...F("Oğlan gemi yapar, babası ona bakar.").sahneler, { olay: "Annesi gelir.", prompt: "The mother opens the door." }] };
  assert.match(bakanBuyuk(IKI).sahneler[0].prompt, /The father steps up/);
});

test("kapının önünde bekleyen dışarıda kalır, annesine koşan çocuk ona benzer, eldeki oyuncak geri alınmaz (297. deneme)", () => {
  const P = (olay, ek = {}) => ({ karakter: "A woman in her late 30s, warm hazel eyes, dark brown hair", ikinci: { ad: "the little boy", tarif: "a 6-year-old boy, messy blonde hair, bright blue eyes, wearing a jacket" }, dunya: "Exterior of a local police station, gray concrete steps.",
    sahneler: [{ olay: "Anne basamakta bekler.", yer: "", prompt: "She stands on the steps. Medium shot." }, { olay, yer: "Inside the heavy oak entrance hall", prompt: "The heavy oak door swings open, and she lifts her head. The dim light from the hallway catches her coat. Medium shot." }], ...ek });
  const d = disaridaKalan(P("Karakolun ağır kapısı açılıp yabancı bir memur çıkınca, anne başını kaldırır.")).sahneler[1]; assert.equal(d.yer, ""); assert.match(d.prompt, /light from the doorway/);
  for (const [olay, ek] of [["Karakolun kapısı açılıp memur çıkınca anne içeri girer."], ["Anne koridorda bekler, kapıdan bir memur çıkar."], ["Anne kapıyı çalar."], ["Kapıdan bir memur çıkar.", { dunya: "A small dim kitchen." }]]) { const q = P(olay, ek); assert.equal(disaridaKalan(q).sahneler[1].yer, q.sahneler[1].yer, olay); }
  assert.match(kardesBenzer(P("Küçük çocuk annesine doğru koşar."), "karakolun önünde bekleyen anne").ikinci.tarif, /messy dark brown hair, warm hazel eyes/);
  for (const olay of ["Küçük çocuk babasına doğru koşar.", "Küçük çocuk kadına doğru koşar.", "Kadın annesinin mektubunu okur."]) assert.match(kardesBenzer(P(olay), "karakol").ikinci.tarif, /blonde hair, bright blue/, olay);
  const E = (soz, ilk = "Anne, elindeki küçük kırmızı oyuncak arabayı göğsüne bastırarak bekler.") => [{ olay: ilk, seslendirme: "Anne bekliyordu!" }, { olay: "Çocuk ona koşar.", seslendirme: soz }];
  for (const soz of ["Oğlunun kaybettiği oyuncağı geri almak için oradaydı.", "Çünkü oyuncak arabayı bulmak istiyordu."]) assert.equal(elindekiniArayan(E(soz)), soz);
  for (const soz of ["Oyuncağı oğluna geri vermek için oradaydı.", "Oğlunu geri almak için oradaydı.", "Oyuncağı geri almak için çok savaşmıştı."]) assert.equal(elindekiniArayan(E(soz)), "", soz);
  assert.equal(elindekiniArayan(E("Oyuncağı geri almak için oradaydı.", "Anne boş avcuna bakar.")), "");
});

test("eve dönen köpeğin varacağı kapı yolun başındaki karede durmaz (298. deneme)", () => {
  const P = (olay, ilk, dunya = "The asphalt road lies on the left, the white picket garden gate stands on the right. A quiet street.") => ({ karakter: "The dog", dunya, sahneler: [{ olay, prompt: ilk }, { olay: "Köpek bahçe kapısının önünde durur.", prompt: "The dog stands before the white picket gate. Medium shot." }] });
  const yol = P("Aksayan köpek asfalt yolun kenarında ilerler.", "The dog limps along the dusty road. Medium shot.");
  for (const k of ["kaybolan köpek kendi başına eve dönüyo", "sahibine kavuşan köpek", "evini arayan kedi"]) assert.equal(varisYeri(yol, k).dunya, "The asphalt road lies on the left, the open roadside stretches away on the right. A quiet street.", k);
  for (const [p, k] of [[yol, "yaralı köpek"], [yol, "evde kalan köpek"], [P("Köpek kapının önünde bekler.", "The dog waits. Medium shot."), "evine dönen köpek"], [P("Köpek yolda yürür.", "The dog walks toward the garden gate. Medium shot."), "evine dönen köpek"], [P("Köpek yolda yürür.", "The dog walks. Medium shot.", "The road lies on the left, the river lies on the right."), "evine dönen köpek"]]) assert.equal(varisYeri(p, k), p, k);
});

test("unutan kişiye hatırlatılan hayat son sözde ona yabancı çıkmaz (299. deneme)", () => {
  const s = (...x) => x.map((y) => ({ olay: "Müzisyen albümü açar.", seslendirme: y }));
  const ilk = ["Müzisyen her gün aynı albümü açıyordu!", "Peki, annesi neden kendi evladını tanıyamıyordu?"], yabanci = "Aslında o sayfalar, annesinin hiç görmediği bir hayatı anlatıyordu.";
  assert.equal(hatirlananYabanci("annem beni tanımadı", { amac: "Annesinin eski albümünü ona göstermek" }, s(...ilk, yabanci)), yabanci);
  assert.equal(hatirlananYabanci("annem beni tanımadı", { final: "Aslında fotoğraflar annesinin hiç bilmediği bir geçmişi saklıyordu" }, s(...ilk, "Annesi sonunda gülümsedi.")), "Aslında fotoğraflar annesinin hiç bilmediği bir geçmişi saklıyordu");
  assert.equal(hatirlananYabanci("annem beni tanımadı", { final: "Annesi onu sesinden tanıdı" }, s(...ilk, "Annesi onu yüzünden değil sesinden tanıyordu!")), "");
  // Hafızasını kaybeden kahramanın kendisi bilmediği bir geçmiş bulabilir; konu tanımamak değilse söz serbesttir.
  assert.equal(hatirlananYabanci("Hafızasını kaybeden adam", { final: "Hiç bilmediği bir geçmişi vardı" }, s("Adam evini arıyordu!", "Kapı kapalıydı.", "Fotoğraftaki çocuk kendisiydi!")), "");
  assert.equal(hatirlananYabanci("Yaşlı balıkçı torununu denize götürür", {}, s("Sandal neden boştu?", "Torun kürek çekiyordu.", "Torunu hiç görmediği bir dünyaya bakıyordu!")), "");
});

test("oturan ikinci kişi karede oturur ve kalkana kadar yerinde kalır; veren kişi eşyayı uzatır; gülüş hayalet olmaz (299. deneme)", () => {
  const anne = { ad: "the mother", tarif: "an elderly woman, frail build, thin white hair, wearing a cream cardigan" }, oda = "Inside the dimly lit living room";
  const f = (olaylar, promptlar, yerler = []) => ({ karakter: ADAM, dunya: "Interior of a living room", ikinci: anne, nesne: { ad: "the photo album", tarif: "a thick old book" }, sahneler: promptlar.map((prompt, i) => ({ olay: olaylar[i], prompt, yer: yerler[i] ?? oda })) });
  const olaylar = ["Genç müzisyen, pencere kenarında oturan annesine eski bir albüm uzatır.", "Anne albüme boş gözlerle bakar, müzisyen albümün kenarını okşar.", "Anne bir fotoğrafa dokunup gülümser."];
  const promptlar = ["He walks from the window toward the mother, holding the photo album with both arms wrapped around it. Close-up of the face.", "The mother stares at the photo album while the musician leans closer. Close-up of the face.", "He turns the pages and the mother touches a photograph. Waist-up medium shot."];
  const p = oturanKarede(f(olaylar, promptlar)).sahneler.map((x) => x.prompt);
  assert.match(p[0], /^He walks toward the mother, [^.]+\. The mother sits on a chair by the window\./);
  for (const i of [1, 2]) assert.match(p[i], /The mother stays seated on the chair by the window\./);
  // Ayağa kalkınca, yer değişince ve oturduğu zaten yazılıysa eklenmez; oturan kahramansa dokunulmaz.
  assert.doesNotMatch(oturanKarede(f([olaylar[0], "Anne ayağa kalkıp oğluna yürür.", olaylar[2]], promptlar)).sahneler.slice(1).map((x) => x.prompt).join(" "), /seated/);
  assert.doesNotMatch(oturanKarede(f(olaylar, promptlar, [oda, "In the garden", "In the garden"])).sahneler.slice(1).map((x) => x.prompt).join(" "), /seated/);
  const yazili = f(olaylar.slice(0, 1), ["The mother sits in an armchair. He hands her the album."]), kendi = f(["Pencere kenarında oturan müzisyen annesini izler."], ["He sits by the window. The mother sleeps."]);
  for (const x of [yazili, kendi]) assert.deepEqual(oturanKarede(x), x);
  assert.match(uzatanVerir(f(olaylar, promptlar)).sahneler[0].prompt, /holding out the photo album to her with both hands/);
  for (const [olay, prompt] of [["Müzisyen albümü göğsüne basar.", promptlar[0]], ["Müzisyen elini annesine uzatır.", promptlar[0]]]) assert.equal(uzatanVerir(f([olay], [prompt])).sahneler[0].prompt, prompt, olay);
  const g = (x) => hayaletGulus(f(["x"], [x])).sahneler[0].prompt;
  assert.equal(g("Her face softens into a brief, ghostly smile."), "Her face softens into a faint smile."); assert.equal(g("A ghostly figure stands by the door."), "A ghostly figure stands by the door.");
});

test("300. deneme: eksik parça yerine oturunca kutu kırık yazılmaz", () => {
  const p = (olay, prompt) => ({ nesne: { ad: "the broken wooden box", tarif: "a palm-sized dark walnut box with jagged, missing splintered edges and visible wood grain" }, dunya: "Interior of a dim woodworking atelier. The workbench stands on the right.",
    sahneler: [{ olay: "Marangoz kutu parçalarını bir araya getirmeye çalışır.", prompt: "He reaches toward the broken wooden box." }, { olay: "Adam eksik kalan parçayı yontar.", prompt: "He carves a small piece of wood." }, { olay, prompt }] });
  const y = hali(p("Yontulan parça kutunun boşluğuna tam oturur ve adam kutuyu göğsüne bastırır.", "He presses the broken wooden box against his chest. The newly carved piece fits perfectly into the gap."));
  assert.equal(y.nesne.ad, "the wooden box");
  assert.equal(y.nesne.tarif, "a palm-sized dark walnut box with visible wood grain");
  assert.match(y.sahneler[0].prompt, /the broken wooden box/);
  assert.match(y.sahneler[2].prompt, /presses the wooden box/);
  // parça oturmuyorsa ya da boşluktan söz edilmiyorsa kutu kırık kalır
  for (const [o, e] of [["Adam kutuyu göğsüne bastırır.", "He presses the broken wooden box against his chest."], ["Parça kutunun boşluğuna oturmaz.", "The piece does not go in and he puts the broken wooden box down."]])
    assert.equal(hali(p(o, e)).nesne.ad, "the broken wooden box", o);
});

test("300. deneme: pişmanlık filminde kahramanın yanlışı söylenir", () => {
  const s = (...x) => x.map(([olay, seslendirme]) => ({ olay, seslendirme }));
  const gizli = s(["Marangoz kırılmış kutu parçalarını bir araya getirir.", "Marangoz kutuyu birleştirmek için her şeyi feda ediyordu!"], ["Adam eksik parçayı yontar.", "Peki, bu kırık parçalar neden bu kadar değerliydi?"], ["Parça kutuya oturur.", "Kırık parçaları birleştirerek babasının hatırasını geri getirdi."]);
  for (const konu of ["pişmanlık", "pişman olan adam", "vicdan azabı"]) assert.equal(yanlisiGizli(konu, gizli), true, konu);
  for (const soz of ["Yıllar önce öfkeyle kırdığı kutuydu bu.", "Kovduğu dostundan özür diledi.", "Babasına söylediği yalanı unutmamıştı.", "Keşke o gün gitmeseydi."]) assert.equal(yanlisiGizli("pişmanlık", [...gizli.slice(0, 2), { olay: "Adam bekler.", seslendirme: soz }]), false, soz);
  for (const konu of ["marangoz", "babasının kutusunu onaran adam", "pişmaniye yapan usta"]) assert.equal(yanlisiGizli(konu, gizli), false, konu);
});

test("301. deneme: birden çok sahnede geçen tarifsiz eşya her sahnede aynı sözle yazılır", () => {
  const p = (...x) => ({ karakter: "A man in his 30s wearing a charcoal shirt.", nesne: { ad: "the baby monitor", tarif: "a small cream-colored plastic baby monitor" }, dunya: "Interior of a workshop. The sand hourglass stands on the right.", sahneler: x.map((prompt) => ({ olay: "Tamirci kum saatine bakar.", prompt })) });
  const y = tarifsizEsya(p("He presses his fingers against the sand of the sand hourglass.", "He holds the cracked glass of the sand hourglass. The sand hourglass leaks."), "geri sayım");
  assert.match(y.dunya, /The hand-sized dark wood-framed sand hourglass stands/);
  assert.equal(y.sahneler[1].prompt, "He holds the cracked glass of the hand-sized dark wood-framed sand hourglass. The sand hourglass leaks.");
  assert.match(tarifsizEsya(p("Light falls from a single lantern.", "He lifts the lantern and the lantern light moves.")).sahneler[0].prompt, /a single dented dark green metal lantern/);
  // tarif edilmiş, rengi konuda söylenmiş, tek sahnede geçen ve asıl eşya olan şeye dokunulmaz
  for (const [q, konu] of [[p("He holds the brass hourglass.", "He turns the hourglass."), ""], [{ ...p("He lifts the suitcase.", "He opens the suitcase."), dunya: "A street." }, "kırmızı bavul"], [{ ...p("He lifts the suitcase.", "He waits."), dunya: "A street." }, ""], [{ ...p("He holds the lantern.", "He lifts the lantern."), dunya: "A street.", nesne: { ad: "the lantern", tarif: "an old lantern" } }, ""]])
    assert.deepEqual(tarifsizEsya(q, konu), q);
});

test("301. deneme: son söz eşyaya yapamayacağı bir iş yüklemez", () => {
  const s = (soz) => [{ olay: "a", seslendirme: "b" }, { olay: "c", seslendirme: soz }];
  const kotu = "Bu kum saati bir bebeğin kalp atışını ölçüyordu.";
  assert.equal(esyayaCan("geri sayım", {}, s(kotu)), kotu);
  assert.equal(esyayaCan("geri sayım", { final: "Aslında ayna herkesin ömrünü sayıyordu" }, s("Ayna kırıldı.")), "Aslında ayna herkesin ömrünü sayıyordu");
  for (const soz of ["Kum saati ilacın süresini tutuyordu.", "Saat babasının son nefesinde durmuştu.", "Hemşire kalp atışını sayıyordu, saat elindeydi.", "Radyo hayatını değiştirdi.", "Kutuda annesinin mektubu vardı."]) assert.equal(esyayaCan("geri sayım", {}, s(soz)), "", soz);
  assert.equal(esyayaCan("büyülü saat", {}, s(kotu)), "");
});

test("302. deneme: ses sözü karede görünen harekete döner, kuyruktaki ses düşer", () => {
  const y = (c) => sessiz({ sahneler: [{ prompt: `He kneels by the chest. ${c} His eyes stay on the lock. Medium shot, 35mm lens.` }] }).sahneler[0].prompt.replace("He kneels by the chest. ", "").replace(" His eyes stay on the lock. Medium shot, 35mm lens.", "");
  for (const [once, sonra] of [["The needle pierces the cloth with a rhythmic, soft thud.", "The needle pierces the cloth."], ["The bellows drop, creating a hollow thud.", "The bellows drop, creating a hollow thud."], ["It taps the glass rhythmically with its snout, creating a hollow thud.", "It taps the glass rhythmically with its snout."],
    ["The leather creaks softly under his touch.", "The leather bends softly under his touch."], ["The ladder creaks under her small frame.", "The ladder strains under her small frame."], ["The metal door creaks and resists her pull.", "The metal door resists her pull."], ["The door creaks on its metal hinges.", "The door moves on its metal hinges."],
    ["The tall grass rustles slightly against his jacket.", "The tall grass sways slightly against his jacket."], ["He runs, his boots thudding against the gravel.", "He runs, his boots pounding against the gravel."], ["The cat climbs, its claws clicking softly on the oak.", "The cat climbs, its claws tapping softly on the oak."],
    ["The heavy iron switch clicks firmly into place.", "The heavy iron switch locks firmly into place."], ["The thread creaks under the tension, straining against the leather.", "The thread strains under the tension, pulling against the leather."],
    // insanın inlemesi, kırığın izi ve ses olmayan söz durur
    ["He groans under the weight.", "He groans under the weight."], ["The axe lands with a deep crack in the trunk.", "The axe lands with a deep crack in the trunk."], ["The lid opens with a slow pull.", "The lid opens with a slow pull."]]) assert.equal(y(once), sonra, once);
  assert.doesNotMatch(sessiz({ sahneler: [{ prompt: "The giraffe walks through the grass. Each step creates a soft thud in the quiet grass. Its neck sways. Its ears twitch. Wide shot." }] }).sahneler[0].prompt, /thud|Each step/);
});

test("1 Ocak 21:00 videosu (dazzpn08): botun yazdığı konuda fiil nesnesine uymuyorsa aday sayılmaz", () => {
  for (const x of [
    "10 yaşındaki kuyu kazıcısı, kuyunun dibindeki merdiveni ipiyle sular.", "Genç bir balıkçı, sahilde kırık kapıyı kovayla suluyor.", "Yaşlı bir adam, bahçede eski saatini besler.", "Küçük çoban, köprüyü elleriyle emzirir.",
    "Genç bir bahçıvan, kuruyan fidanı çekiciyle sular.", "Yaşlı bir aşçı, mutfakta çekici tencerede haşlar.", "Bir adam, kampta buzu kibritle yakar.", "Genç veteriner, ahırda yaralı atı tamir eder.", "Çocuk, ıslak ipiyle susuz kalmış köpeği serinletiyor!",
  ]) { assert.ok(sacmaKonu(x), x); assert.equal(konuSade(x), "", x); }
  for (const x of [
    "Yaşlı bahçıvan, serada kuruyan çiçekleri kovayla sular.", "Çoban, dere kenarında atını sular.", "Yaşlı bir kadın, kulübede sobayı odunla besler.", "Küçük kız, kuyudan çektiği kovayla fidanı sular.", "İtfaiyeci, yanan kapıyı baltayla kırar.",
    "Genç terzi, kopan düğmeyi iğneyle diker.", "Denizci, yırtılan yelkeni iğneyle diker.", "Yaşlı bir kadın, feneri yakar.", "Genç veteriner, yaralı atı iyileştirir.", "Çiftçi, tarlayı sular altında bırakan kapıyı kapatır.", "Köprüyü sular bastığında kurye karşıya geçer.",
    "Kadın, merdiveni çıkıp saksıdaki çiçeği sular.", "Adam kovayı doldurup bahçeyi sular.", "Bekçi, feneriyle yolu bulup bahçeyi sular.", "Genç kız, bıçağıyla kestiği hortumla bahçeyi sular.", "Denizci, baltayla buzu kırıp atını sular.", "Yaşlı kadın ipi çekip kovadaki suyla atını sular.",
  ]) assert.equal(konuSade(x), x, x);
  // Çizilen dünyada rüzgâr dikilir, gerçek görünen filmde dikilmez.
  const RUZGAR = "Yaşlı terzi, atölyesinde rüzgârı iğneyle diker.";
  assert.equal(konuSade(RUZGAR), "");
  assert.equal(konuSade(RUZGAR, true), RUZGAR);
  // Elle yazılan gerçek yöntemlerin ve tohumların hiçbiri elenmez.
  for (const x of [...HAMLELER, ...DOGA_ANLARI, ...Array.from({ length: 300 }, tohumKonu)]) assert.ok(!sacmaKonu(x), x);
  for (let i = 0; i < 100; i++) { const x = cizgiTohumu(); assert.ok(!sacmaKonu(x, true), x); }
});

test("1 Ocak 21:00 videosu: botun konusunda tehlikeli işi çocuk yapmaz, zanaatta çocuk çıraktır", () => {
  assert.equal(konuSade("10 yaşındaki kuyu kazıcısı, kuyunun dibindeki taşı iple çeker."), "35 yaşındaki kuyu kazıcısı, kuyunun dibindeki taşı iple çeker.");
  assert.equal(cocugunIsi("15 yaşındaki genç madenci Ali, lambasını yakar."), "22 yaşındaki genç madenci Ali, lambasını yakar.");
  assert.equal(cocugunIsi("9 yaşındaki değirmenci, taşan dereyi un çuvallarıyla durdurur."), "9 yaşındaki değirmenci çırağı, taşan dereyi un çuvallarıyla durdurur.");
  for (const x of ["On iki yaşındaki demirci çırağı, ocağı körükle canlandırır.", "8 yaşındaki çoban, koyununu bulur.", "12 yaşında bir balıkçı ağını onarır", "10 yaşındaki itfaiyecinin kızı, kediyi kurtarır.", "45 yaşındaki madenci tüneli açar.", "Emekli bir itfaiyeci, 10 yaşındaki torununu kurtarır."]) assert.equal(cocugunIsi(x), x);
});

test("1 Ocak 21:00 videosu: çekilen ip ve inen kova mekânda ikinci kez durmaz, tarifinde yerde yatmaz", () => {
  const NESNE = { ad: "the rope", tarif: "a thick natural hemp rope, frayed at the ends, dark brown, coiled loosely on the stone floor" };
  const DUNYA = "Interior of a stone well chamber, damp earthen floor, rough stone walls painted in muted earth tones. The wooden bucket hangs from a rope at the mouth, the rope lies coiled on the left, the stone steps lead up on the right.";
  const CEKER = "He lifts the wooden bucket with both arms, pulling the hemp rope upward as muddy water sloshes inside.";
  const p = { karakter: "A boy of ten", dunya: DUNYA, nesne: NESNE, sahneler: [{ prompt: CEKER }] };
  assert.equal(tarifteYer(p).nesne.tarif, "a thick natural hemp rope, frayed at the ends, dark brown");
  assert.doesNotMatch(mekandakiEsya(p).dunya, /bucket|rope/);
  assert.match(mekandakiEsya(p).dunya, /stone steps lead up on the right/);
  const bakar = { ...p, sahneler: [{ prompt: "He looks at the rope beside the wall." }] };
  assert.equal(tarifteYer(bakar), bakar, "ele alınmayan eşya durduğu yerde kalır");
  assert.equal(mekandakiEsya(bakar), bakar);
  assert.match(mekandakiEsya({ ...p, sahneler: [{ prompt: "The hemp rope slides smoothly through his fingers." }] }).dunya, /bucket hangs from a rope/);
  // 314. deneme: iki köpeğin çektiği kemik dünya alanında da yerde duruyordu, son sahnede yuvadayken çayırda bir kemik daha kalıyordu.
  const CAYIR = { karakter: "A black dog and a white dog", dunya: "An outdoor grassy meadow with patches of wild clover and dry earth. The bone lies on the center of the green grass. The thicket of brambles stands on the right.", sahneler: [{ prompt: "The black dog and the white dog pull the bone from opposite sides." }] };
  assert.doesNotMatch(mekandakiEsya(CAYIR).dunya, /bone/);
  const yatan = { ...CAYIR, sahneler: [{ prompt: "The black dog sniffs the bone." }] };
  assert.equal(mekandakiEsya(yatan), yatan);
});

test("1 Ocak 21:00 videosu: su döktüğü karede kap boş yazılmaz; dökülüp boşalan kap boş kalır", () => {
  const K = (prompt) => bosKapDolu({ karakter: "A boy", sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(K("He guides the empty bucket toward the trembling puppy. He gently tips the bucket, letting a cool stream flow over the animal."), "He guides the full bucket toward the trembling puppy. He gently tips the bucket, letting a cool stream flow over the animal.");
  for (const x of ["He tips the bucket and a stream of water falls. The empty bucket swings.", "He lifts the empty bucket, dips it in the river and pours the water on the fire.", "He holds the empty cup while rain pours over the roof.", "The bucket is now empty, and he lowers it into the well."]) assert.equal(K(x), x);
});

test("1 Ocak 21:00 videosu: iki kol hem kovayı hem ipi tutmaz, ip çekilir kova ucunda yükselir", () => {
  const C = (prompt) => ipleCeker({ karakter: "A boy", sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(C("He lifts the wooden bucket with both arms, pulling the hemp rope upward as muddy water sloshes inside."), "He pulls the hemp rope upward hand over hand, the wooden bucket rising at its end as muddy water sloshes inside.");
  for (const x of ["He lifts the wooden bucket with both hands and pours it out.", "He holds the lantern with one hand, pulling the rope with the other.", "He pulls the rope with both hands, the bucket rising."]) assert.equal(C(x), x);
});

test("1 Ocak 21:00 videosu: son olayda beliren hayvan ya da çocuk önceden bir iz bırakır", () => {
  const S = (...x) => x.map((olay) => ({ olay, seslendirme: "" }));
  const KUYU = ["Çocuk ipi yukarı çeker ve çamurlu su basamaklara sıçrar.", "Çocuk boş kovayı ipiyle kuyunun karanlık dibine sarkıtır.", "Çocuk eğilip kovadaki suyu dipteki titreyen yavru köpeğin üstüne döker."];
  assert.equal(belirenCanli("Küçük kuyucu kovayı kuyuya indirir", { ipucu: "ıslak ip" }, S(...KUYU)), "yavru");
  assert.equal(belirenCanli("Kenan çatıyı baltayla deler", { ipucu: "ağır çelik balta" }, S("Kenan tavana sert bir darbe indirir.", "Kenan ahşap tavanı parçalar.", "Kenan boşluktaki küçük köpeği yakalayıp aşağı çeker.")), "köpeği");
  assert.equal(belirenCanli("Küçük kuyucu kovayı kuyuya indirir", { ipucu: "kuyudan gelen inilti" }, S(...KUYU)), "", "ipucu iniltiyse sürprizdir");
  assert.equal(belirenCanli("Yaşlı kadın ekmek yoğurur", { ipucu: "un" }, S("Kadın hamuru yoğurur.", "Kapının ardından bir kıpırtı gelir.", "Kapıda bir kedi belirir.")), "");
  assert.equal(belirenCanli("Çoban kaybolan kuzusunu arar", { ipucu: "çan" }, S("Çoban yamaca tırmanır.", "Çoban kayayı iter.", "Çoban kuzuyu kucaklar.")), "", "konunun söylediği canlı");
  assert.equal(belirenCanli("Usta köprüyü onarır", { ipucu: "halat" }, S("Usta halatı gerer.", "Usta kalası çakar.", "Usta köprüden kurtulan kızağı iter.")), "");
});

test("305. deneme: ip ucundaki sandala doğru çekilmez, sandal çekene yaklaşır", () => {
  const C = (prompt) => ipinUcu({ karakter: "A man", sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(C("He hauls the massive thick hemp rope hand over hand from right to left toward the small boat, shoulders heaving."), "He hauls the massive thick hemp rope hand over hand, drawing the small boat closer, shoulders heaving.");
  for (const x of ["He hauls the hemp rope hand over hand from right to left toward the stone pillar.", "He pulls the sled toward the boat.", "He hauls the heavy chain toward the right.", "He throws the rope toward the small boat."]) assert.equal(C(x), x);
});

test("306. deneme: kutuyu veren sırtını dönmez, kutuyu alan açık tutar", () => {
  const C = (prompt, olay) => verenDoner({ karakter: "A man", sahneler: [{ prompt, olay }] }).sahneler[0].prompt, olay = "Genç marangoz kutuyu ağabeyine uzatır, ağabeyi kutuyu açınca içindeki eski oyuncak at ortaya çıkar.";
  const m = "He extends the music box toward the brother, then turns his back with arms crossed tightly. His shoulders drop. The music box is now open, revealing a small, worn wooden toy horse inside.";
  assert.equal(C(m, olay), "He extends the music box toward the brother. His shoulders drop. The brother holds the music box open in both hands, revealing a small, worn wooden toy horse inside.");
  assert.equal(C(m, "Marangoz kutuyu uzatıp arkasını döner."), m);
  for (const x of ["He turns his back to the brother.", "He hands the letter to the brother. The brother reads it."]) assert.equal(C(x, olay), x);
});

test("139, 240, 300. deneme: tek tezgâhlı atölyede sahnedeki masa tezgâhın kendisidir", () => {
  const C = (prompt, dunya = "Interior of a dim cobbler workshop. The workbench stands on the right, the heavy wooden door stands on the left.") => tezgahMasa({ karakter: "A man", dunya, sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(C("He smooths the leather, then rests the shoe on the table. Visible wood grain on the table surface."), "He smooths the leather, then rests the shoe on the workbench. Visible wood grain on the workbench surface.");
  assert.equal(C("The old carving knife rests on the sawdust-covered edge of the table."), "The old carving knife rests on the sawdust-covered edge of the workbench.");
  for (const x of ["A small table stands in the corner.", "He eats at the kitchen table.", "The table lamp glows."]) assert.equal(C(x), x);
  const y = "He puts the cup on the table.";
  assert.equal(C(y, "A kitchen. The table stands on the left, the workbench stands on the right."), y);
  assert.equal(C(y, "A garden. The tree stands on the left."), y);
});

test("307. deneme: sarılınan çanta karede yazılır, tarif el işini taşımaz; battaniyeye sarınan ve sargılı el değişmez", () => {
  const film = (olay, prompt, ek = {}) => ({ karakter: "A 10-year-old boy with messy chestnut hair, pale skin, and deep brown eyes. He wears a thick navy blue wool sweater. His small hands are gripped tightly around his belongings.", dunya: "Interior of a dim moving bus with worn blue velvet seats.", sahneler: [{ olay, prompt }], ...ek });
  const uyur = "He jolts slightly with every bus vibration, his head leaning heavily against the cold window pane. His eyes are tightly shut. Medium wide shot, eye-level.";
  assert.match(olayinEsyasi(film("Otobüs her sarsıldığında başı cama çarpan çocuk, çantasına sıkıca sarılmış halde derin bir uykudadır.", uyur)).sahneler[0].prompt, /pane\. He hugs a canvas bag against his chest with both arms\. His eyes/);
  assert.match(olayinEsyasi(film("Çocuk kırmızı çantasına sarılıp uyuyor.", uyur)).sahneler[0].prompt, /He hugs a red bag against his chest/);
  for (const olay of ["Çocuk battaniyesine sarılmış halde uyuyor.", "Çocuk çantasını yanına koyup uyuyor.", "Çocuk çantasına sarılı oyuncak ayısına bakar."]) assert.doesNotMatch(olayinEsyasi(film(olay, uyur)).sahneler[0].prompt, /hugs/, olay);
  assert.equal(tarifteEl(film("", uyur)).karakter, "A 10-year-old boy with messy chestnut hair, pale skin, and deep brown eyes. He wears a thick navy blue wool sweater.");
  for (const t of ["A 60-year-old man with grey hair and a worn brown coat. His right hand is wrapped in a white linen bandage around the palm.", "A 70-year-old woman with silver hair in a blue wool dress. Her fingers are curled with age.", "A 40-year-old sailor with a red beard and a grey coat. His hands are rough and scarred."])
    assert.equal(tarifteEl(film("", uyur, { karakter: t })).karakter, t);
});

test("308. deneme: kahramanın boynundaki madalya ilk kareden boynundadır; sonradan takılan ya da fark edilen değildir", () => {
  const film = (ikinci, ek = {}) => ({ karakter: "A ten-year-old girl with braided chestnut hair.", dunya: "Interior of a vast ice rink.", nesne: { ad: "the silver medal", tarif: "a polished silver medal on a thin silk ribbon" },
    sahneler: [{ olay: "Kız derin bir çatlağa doğru hızla süzülür.", prompt: "She glides toward the deep crack. Her eyes are fixed on the dark fissure. Medium wide shot, eye-level." }, { olay: ikinci, prompt: "She slips near the edge, the silver medal against her sweater. Medium wide shot, eye-level." }], ...ek });
  const ilk = (p) => takisiBastan(p).sahneler[0].prompt;
  assert.match(ilk(film("Kız ayağı kayınca boynundaki gümüş madalyayı eliyle sıkıca tutar.")), /^She glides toward the deep crack\. The silver medal hangs around her neck\. Her eyes/);
  for (const olay of ["Kız boynundaki gümüş madalyayı fark eder.", "Babası madalyayı boynuna takar, kız boynundaki madalyayı okşar.", "Kız yerdeki gümüş madalyayı eliyle tutar.", "Kız boynundaki madalyayla kayar."]) assert.equal(ilk(film(olay)), film(olay).sahneler[0].prompt, olay);
  assert.equal(ilk(film("Kız boynundaki gümüş madalyayı eliyle sıkıca tutar.", { nesne: { ad: "the old sled", tarif: "a wooden sled" } })), film("").sahneler[0].prompt);
});

test("309 ve 258. deneme: son sözün andığı hayvan hiçbir olayda görünmüyorsa hikâye reddedilir; benzetme ve konunun hayvanı geçer", () => {
  const S = (...x) => x.map(([olay, seslendirme]) => ({ olay, seslendirme }));
  assert.equal(gorunmeyenHayvan("kurban kaçtı", { kahraman: "genç kadın" }, S(["Kadın ormanda koşar.", "a"], ["Kadın bıçağını savurur.", "Aslanı yakalamak için kasten kaçıyordu."])), "aslanı");
  assert.equal(gorunmeyenHayvan("Yağmurda otobüs bekleyen kız", {}, S(["Kız durakta bekler.", "a"], ["Otobüs kapısını açar.", "Otobüsün içindeki küçük köpeğini görmek için sabırsızlanıyordu."])), "köpeğini");
  assert.equal(gorunmeyenHayvan("Kız", {}, S(["Kız uyanır.", "a"], ["Kız kapıyı açar.", "Ayıyı uzak tutmak içindi."])), "ayıyı");
  for (const [konu, kahraman, olay, soz] of [["Çoban", "çoban", "Köpek kızın kucağına atlar.", "Köpeğini bulmuştu."], ["Aslanı kurtaran çocuk", "çocuk", "Çocuk ağı keser.", "Aslan ona dokunmadı."], ["Asker", "asker", "Asker kapıyı açar.", "Aslan gibi savaştı."], ["Kız", "kız", "Kız elini uzatır.", "O bir yılan değil, bir halattı."],
    ["Dede", "dede", "Dede bağlamayı çalar.", "Dedesiyle kurduğu bağı özlemişti."], ["Kurtçuk", "kız", "Kurdun yavrusu kızın eline yaklaşır.", "Kurtlar ona güvenmişti."],
    ["Bal", "arıcı", "Ayı ağaca tırmanır.", "Ayıyı aç bırakan uzun kıştı."], ["Usta", "usta", "Usta kubbeyi siler.", "Kaplandı altınla."], ["Kız", "kız", "Kız göğe bakar.", "Ayı ilk kez görüyordu."], ["Kız", "kız", "Kız pencereyi açar.", "Onu boğan yalnızlıktı."]]) assert.equal(gorunmeyenHayvan(konu, { kahraman }, S(["Kapı açılır.", "a"], [olay, soz])), "", soz);
});

test("309. deneme: kaçan, alınan, beslenen kurban bayramın hayvanıdır ve adı açık yazılır; suç, korku, ormanda kaçan kurban insandır", () => {
  for (const [x, y] of [["Kurban kaçtı", "Kurbanlık boğa kaçtı"], ["babam kurbanı yakalıyor", "babam kurbanlık boğayı yakalıyor"], ["kurbanlar kaçtı", "kurbanlık boğalar kaçtı"], ["kurbanımız denize atladı", "kurbanlık boğamız denize atladı"]]) assert.equal(kurbanlik(x), y);
  for (const x of ["katilden kaçan kurban", "ormanda kaçan kurban", "kurbanlık koç kaçtı", "kurban bayramı", "kendini kurban eden asker", "kurban olarak seçilen kız", "depremin kurbanları", "moda kurbanı"]) assert.equal(kurbanlik(x), x);
  assert.equal(kurbanlik("kurban kaçtı", "korku"), "kurban kaçtı");
});

test("310. deneme: dolaptan çıkan elin sahibi yalnız uyanmışsa orada durması açıklanmamıştır; saklanan, giren, korkan kişi geçer", () => {
  const S = (ilk, son) => [{ olay: ilk, seslendirme: "a" }, { olay: "Işık yanar.", seslendirme: son }];
  const DOLAP = "Kadın gözlerini dolap kapısının aralığından çıkan parmak uçlarına diker.";
  assert.match(gizliYerSebepsiz("dolaptan çıkan el", S(DOLAP, "Küçük kardeşi gece su içmek için uyanmıştı.")), /uyanmıştı/);
  for (const [konu, ilk, son] of [["dolaptan çıkan el", DOLAP, "Kardeşi saklambaçta dolapta uyuyakalmıştı."], ["dolaptan çıkan el", DOLAP, "Kardeşi uyanınca karanlıktan korkup sığınmıştı."], ["dolaptan çıkan el", DOLAP, "O el, kendi aynadaki eliydi."],
    ["gece mutfakta ses", "Kadın koridorda durur.", "Kardeşi su içmek için uyanmıştı."], ["dönme dolapta kalan çift", "Adam kadının elini tutar.", "Kadın üşümüştü."]]) assert.equal(gizliYerSebepsiz(konu, S(ilk, son)), "", son);
});

test("310. deneme: dolap aralığından çıkan parmaklar karede yazılır; eli zaten yazan, kahramanın eli olan ve eşya çıkan sahneye dokunulmaz", () => {
  const P = (olay, prompt) => gizliElKarede({ karakter: "A woman in her late 20s", sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  const KARE = "She pulls the duvet up to her chin, eyes fixed on the dark gap of the wardrobe. Her breathing is shallow. Medium wide shot, eye-level.";
  assert.match(P("Genç kadın gözlerini karanlık dolap kapısının aralığından çıkan dört parmak ucuna dikmiş beklemektedir.", KARE), /wardrobe\. Four human fingertips curl around the edge of the wardrobe door, [^.]+\. Her breathing/);
  assert.match(P("Kız yatağın altından uzanan eli görür.", "She sits up in bed. Her eyes widen. Medium shot, eye-level."), /A single human hand curls over the floorboards from under the bed/);
  for (const [olay, prompt] of [["Dolabın aralığından çıkan parmaklar kapıyı kavrar.", "The pale fingers grip the door. She freezes. Medium shot, eye-level."], ["Kız dolaptan çıkan elbiseyi giyer.", KARE], ["Kız elini dolaba uzatır.", KARE]]) assert.equal(P(olay, prompt), prompt, olay);
});

test("311. deneme: bulaşan ize sarılmak gibi bir amaç yüklenmez; emeği anlatan iz ve bilerek bırakılan iz kalır", () => {
  const S = (seslendirme) => [{ olay: "Baba kafesten çıkar.", seslendirme: "Baba yukarı bakıyordu!" }, { olay: "Çocuk babasına sarılır.", seslendirme }];
  for (const soz of ["O kara iz, çocuğun elini tutabilmesi içindi.", "Yüzündeki o leke, oğluna sarılabilmek içindi!", "O iz annesinin yanağına dokunmak içindi."]) assert.equal(izinAmaci(S(soz)), soz);
  for (const soz of ["O nasırlar, oğlunun okuması içindi.", "O izler, annesinin yolunu bulması içindi.", "O kara iz, babasının ilk dokunduğu yerdi.", "O eldiven, kızının elini tutmak içindi.", "Deniz kızına sarılmak içindi.", "O kilim, oğlunu uçurumdan korumak içindi!", "Söz, elini tutmak içindi.", ""]) assert.equal(izinAmaci(S(soz)), "", soz);
  // Yiyecek yarayı iyileştirmez (316. deneme)
  for (const soz of ["Simitler martının kanadındaki yarayı iyileştirmek içindi.", "O ekmek, köpeğin kırık bacağı iyileşsin içindi."]) assert.equal(izinAmaci(S(soz)), soz);
  for (const soz of ["Simitler martının yavruları içindi.", "O sargı, martının kanadı iyileşsin içindi.", "Ekmeği yaralı köpek için saklamıştı."]) assert.equal(izinAmaci(S(soz)), "", soz);
  for (const s of [null, [], [{}]]) assert.equal(izinAmaci(s), "");
});

test("311. deneme: madenci, inşaat işçisi ve itfaiyeci işinin başında başlıklıdır; motora binen kask takar, evdeki işçi takmaz", () => {
  const MAN = "A man in his late 30s, dark eyes, wearing a heavy navy canvas jacket, dark trousers, and leather boots.";
  const P = (kahraman, dunya, olay, prompt, karakter = MAN) => ({ karakter, dunya, kurgu: { kahraman }, sahneler: [{ olay, prompt }, { olay: "Adam durur.", prompt: "He stands still." }] });
  const MADEN = "Interior of a deep stone mining shaft, damp granite walls.", kafes = ["Baba kafesle yükselirken baretinin lambası yanar.", "He rises inside the iron cage."];
  for (const [p, konu, soz] of [[P("madenci baba ve küçük oğlu", MADEN, ...kafes), "madenden çıkan baba", /wearing a scuffed yellow miner's hard hat with a small round lamp on its front, a heavy navy/], [P("yorgun adam", MADEN, ...kafes), "madenden çıkan baba", /hard hat/],
    [P("genç inşaat işçisi", "A tall construction site with steel girders.", "İşçi kirişte yürür.", "He walks along the girder."), "inşaatta düşen alet", /wearing a scuffed yellow hard hat,/], [P("itfaiyeci", "A narrow hallway.", "İtfaiyeci koridora girer.", "He crawls under thick smoke."), "itfaiyeci bebeği kurtarıyor", /firefighter helmet with the visor up/]])
    assert.match(isBasligi(p, konu).karakter, soz, konu);
  for (const [p, konu] of [[P("iri yarı bir inşaat işçisi", "Interior of a dim kitchen.", "Adam bardağı indirir.", "He lowers the glass."), "örümcekten korkan işçi"], [P("madenci babasını bekleyen oğul", MADEN, "Oğlu girişte bekler.", "He waits at the entrance."), "babasını bekleyen oğul"],
    [P("madenci babası için ağlayan adam", MADEN, ...kafes), "ağlayan adam"], [P("madenci baba", MADEN, "Baba baretini çıkarıp oğluna takar.", "He takes off his hat."), "madenden çıkan baba"], [P("madenci", MADEN, ...kafes, "A man in his 40s, wearing a yellow helmet and a jacket."), "madenden çıkan baba"],
    [P("küçük çocuk", MADEN, ...kafes, "A 7-year-old boy, wearing a red coat."), "madenden çıkan baba"], [P("maden suyu satan adam", "A sunny street.", "Adam şişe uzatır.", "He hands a bottle."), "maden suyu satan adam"]])
    assert.equal(isBasligi(p, konu).karakter, p.karakter, konu);
  // Denetimin iki durumu ve yakınları: işinin başında olmayan başlık takmaz.
  const EV = (giysi) => `A man in his 60s, grey hair, wearing ${giysi}, and dark trousers.`, OTUR = ["Adam çay içer.", "He drinks tea. The fire crackles."];
  for (const [p, konu] of [[P("emekli itfaiyeci", "A small kitchen with a fire in the stove.", ...OTUR), "Emekli itfaiyeci neden uyuyamıyor?"], [P("yaşlı itfaiyeci", "A small kitchen with a fire in the stove.", ...OTUR), "uyuyamayan itfaiyeci"], [P("itfaiyeci", "A quiet street.", ...OTUR, EV("a grey cardigan")), "uyuyamayan itfaiyeci"],
    [P("itfaiyeci", "A campsite by a lake.", "Adam ateşe bakar.", "He sits by the campfire."), "kampta itfaiyeci"], [P("itfaiyeci", "A tidy fire station.", "Adam botunu siler.", "He wipes his boots."), "itfaiyeci nöbette"],
    [P("madenci", "A bedroom over a coal town.", "Adam uyanır.", "He sits up in bed.", EV("striped pajamas")), "Madenci rüyasında ne gördü?"], [P("madenci", "A bedroom over a coal town.", "Adam uyanır.", "He sits up in bed."), "Madenci rüyasında ne gördü?"], [P("madenci", "A mining town street.", "Adam yürür.", "He walks home."), "madenci eve dönüyor"],
    [P("madenci", "Interior of a small wooden house near the mine.", "Adam çorba içer.", "He eats soup."), "madenci akşam yemeğinde"], [P("inşaat işçisi", "A hospital room.", "Adam yatakta yatar.", "He looks at the construction site outside."), "inşaat işçisi hastanede"], [P("inşaat işçisi", "A construction site.", "Adam gelir.", "He walks past the crane.", EV("a dark suit")), "inşaat işçisi zengin oldu"]])
    assert.equal(isBasligi(p, konu).karakter, p.karakter, konu);
  for (const [p, konu, soz] of [[P("itfaiyeci", "Interior of a burning house, a kitchen with an old stove.", "İtfaiyeci girer.", "He steps through the door. Flames climb the wall."), "itfaiyeci mutfakta", /firefighter helmet/], [P("itfaiyeci", "A two-storey house on a narrow street.", "İtfaiyeci koşar.", "He runs to the door. Fire glows in the windows."), "itfaiyeci çocuğu kurtarıyor", /firefighter helmet/],
    [P("madenci", "A narrow gallery with a low ceiling.", "Madenci kazar.", "He swings the pickaxe at the coal face."), "madenci altın buldu", /miner's hard hat/], [P("madenci", "Interior of an old mine.", "Madenci iner.", "He climbs down the shaft."), "eski madende mahsur kalan madenci", /miner's hard hat/],
    [P("madenci", "Interior of a deep mine.", "Madenci iner.", "He steps into the cage."), "madenci emekli olduğu gün son kez iniyor", /miner's hard hat/], [P("inşaat işçisi", "A hospital construction site with a tall crane.", "İşçi yürür.", "He walks along the beam."), "inşaat işçisi düşüyor", /a scuffed yellow hard hat/]])
    assert.match(isBasligi(p, konu).karakter, soz, konu);
  const surer = P("motokurye kadın", "A cracked bridge.", "Kadın köprüye girer.", "She drives the green motorcycle toward the bridge. Her jaw is clenched, eyes narrowed, hair whipping behind her. Dust rises.");
  assert.equal(isBasligi(surer, "köprüden atlayan kurye").sahneler[0].prompt, "She drives the green motorcycle toward the bridge. She wears a plain black open-face helmet, eyes and mouth visible. Her jaw is clenched, eyes narrowed. Dust rises.");
  for (const m of ["He drives the toy motorcycle across the table.", "He repairs the motorcycle.", "He rides the motorcycle. His helmet shines.", "The boy rides a bicycle."]) assert.equal(isBasligi(P("adam", "A street.", "Adam gider.", m), "motor").sahneler[0].prompt, m);
  for (const p of [null, {}, { sahneler: [] }, { sahneler: [{}], karakter: 5 }]) assert.equal(isBasligi(p, "maden"), p);
});

test("313. deneme: kutudan çıkan kolye son karede görünür; beldeki zincir filmin başından beri beldedir", () => {
  const E = (olay, prompt) => olayinEsyasi({ karakter: "A man in his late 30s", nesne: { ad: "the sealed box" }, sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  const KUTU = "He pulls the sealed box from the tangled ferns. His shoulders heave.";
  assert.equal(E("Ajan kutuyu açtığında içindeki gümüş kolyeye sıkıca sarılır.", KUTU), "He pulls the sealed box from the tangled ferns. The box is open now, and a silver necklace hangs out of it between his fingers. His shoulders heave.");
  assert.match(E("Ajan kutuyu açıp içindeki eski mektubu çıkarır.", KUTU), /The box is open now, and an old letter comes out of it between his fingers\./);
  // açılmayan kutu, zaten görünen kolye, içinde olmayan eşya
  for (const [olay, prompt] of [["Ajan kutunun içindeki kolyeyi düşünür.", KUTU], ["Ajan içindeki kolyeye sarılır gibi kutuya sarılır.", KUTU], ["Ajan kutuyu açtığında içindeki gümüş kolyeye sıkıca sarılır.", "He lifts the silver necklace from the box."], ["Ajan kutuyu açtığında içindeki gümüş kolyeye sıkıca sarılır.", "He kneels in the ferns."]]) assert.doesNotMatch(E(olay, prompt), /is open now/, olay);
  const B = (olay, ikinci, ilk = "He descends slowly from the open door. The rope vibrates.", karakter = "A man in his late 30s") => beldekiBastan({ karakter, sahneler: [{ olay: "Ajan ipten iner.", prompt: ilk }, { olay, prompt: ikinci }] }).sahneler[0].prompt;
  const ZINCIR = "Ajan yere iner ve belindeki gümüş zinciri kontrol eder.", YERDE = "He lands on the soft floor. He checks the silver chain on his waist.";
  assert.equal(B(ZINCIR, YERDE), "He descends slowly from the open door. A silver chain hangs at his waist. The rope vibrates.");
  assert.match(B("Bekçi belindeki anahtarları tutar.", "He grips the iron keys on his belt."), /The iron keys hang at his waist\./);
  for (const [olay, ikinci, ilk, karakter] of [["Ajan beline gümüş zinciri takar, belindeki zincire bakar.", YERDE], ["Ajan zincire bakar.", YERDE], [ZINCIR, "He lands on the soft floor."], [ZINCIR, YERDE, "He grips the chain of the winch."], [ZINCIR, YERDE, "The helicopter hovers."], [ZINCIR, YERDE, undefined, "A man with a silver chain at his waist"]])
    assert.equal(B(olay, ikinci, ilk, karakter), ilk || "He descends slowly from the open door. The rope vibrates.", olay);
  for (const p of [null, {}, { sahneler: [] }, { sahneler: [{}, {}] }]) assert.equal(beldekiBastan(p), p);
});

test("313. deneme: karede kimse yokken 'Herkes kaçarken' denmez, söz kahramanın işiyle başlar; kalabalık görünüyorsa ya da herkes uyuyorsa kalır", () => {
  const H = (seslendirme, olay = "Ajan açık kapıdan ipi kavrayarak iner.", kahraman = "Genç ajan") => ({ kurgu: { kahraman }, acilis_adaylari: [seslendirme], sahneler: [{ olay, seslendirme }, { olay: "Ajan koşar.", seslendirme: "Peki, nereye?" }] });
  for (const [a, b] of [["Herkes kaçarken ajan, gümüş zinciriyle yere doğru süzülüyordu!", "Ajan gümüş zinciriyle yere doğru süzülüyordu!"], ["Herkes kaçarken o, rayların yanına doğru koşuyordu!", "Genç ajan rayların yanına doğru koşuyordu!"], ["Herkes evi terk ederken, Kenan baltasıyla çatıyı delmeye başladı!", "Kenan baltasıyla çatıyı delmeye başladı!"], ["Herkes kıyıya kaçarken o neden bu küçük sandalla açıldı?", "Genç ajan neden bu küçük sandalla açıldı?"]]) {
    const y = gorunmeyenKacan(H(a), "ajan");
    assert.equal(y.sahneler[0].seslendirme, b); assert.equal(y.acilis_adaylari[0], b); assert.equal(y.sahneler[1].seslendirme, "Peki, nereye?");
  }
  for (const [soz, olay, kahraman, konu] of [["Herkes kaçarken ajan yere doğru süzülüyordu!", "Köylüler meydandan kaçarken ajan iner."], ["Herkes kaçarken ajan yere doğru süzülüyordu!", "Annesi ve kardeşi kapıdan kaçar, ajan iner."], ["Herkes kaçarken ajan yere doğru süzülüyordu!", "Diğerleri kapıdan kaçarlar, ajan iner."], ["Herkes uyurken o, hurdalıkta bir şey inşa ediyordu!"], ["Herkes altın ararken, onlar bu eski anahtarla kapıyı zorluyordu!"], ["Herkes onun hiç uyumadığını sanıyordu, peki nasıl dinleniyordu?"], ["Herkes kaçarken o, suya doğru koşuyordu!", undefined, "anne ve oğlu"], ["Herkes kaçarken o koştu!"], ["Herkes kaçarken ajan yere doğru süzülüyordu!", undefined, undefined, "herkes kaçarken bir ajan iner"]])
    assert.equal(gorunmeyenKacan(H(soz, olay, kahraman), konu || "ajan").sahneler[0].seslendirme, soz);
  for (const p of [null, {}, { sahneler: [] }]) assert.ok(JSON.stringify(gorunmeyenKacan(p)) === JSON.stringify(p));
});

test("315. deneme: cepteki eşya ilk kareden beri cepte görünür, mekânda ikinci kez durmaz; masadaki eşya yerinde kalır", () => {
  const P = (olay, ilk, ek = {}) => ({ karakter: "A woman in her early 20s wearing a dark apron", dunya: "Interior of a large dark restaurant, polished wooden floors. The heavy gold seal lies on the left, the dark bar stands on the right.", nesne: { ad: "the heavy gold seal", tarif: "a palm-sized heavy gold seal with engravings, partially tucked into a pocket" }, sahneler: [{ olay, prompt: ilk }, { olay: "Görevliler eğilir.", prompt: "She straightens. The heavy gold seal glints in her apron pocket." }], ...ek });
  const OLAY = "Garson kız, önlüğünün cebindeki altın mühürle tepsi taşır.", TASIR = "She carries heavy trays toward the tables. The trays rattle.";
  const y = cebindenBastan(P(OLAY, TASIR));
  assert.equal(y.sahneler[0].prompt, "She carries heavy trays toward the tables. The top edge of the heavy gold seal shows above her apron pocket. The trays rattle.");
  assert.equal(y.dunya, "Interior of a large dark restaurant, polished wooden floors. The dark bar stands on the right."); assert.equal(y.sahneler[1].prompt, P(OLAY, TASIR).sahneler[1].prompt);
  // olay cebi anmıyorsa, cepte başka bir şey varsa ya da eşya zaten yazılıysa karışılmaz
  const masada = P("Garson kız masadaki mührü görür.", TASIR); assert.equal(cebindenBastan(masada), masada);
  const baska = P("Kız cebindeki mektuba dokunur.", TASIR, { nesne: { ad: "the red vase", tarif: "a tall red vase with a thin neck and a chipped rim" }, sahneler: [{ olay: "Kız cebindeki mektuba dokunur.", prompt: TASIR }, { olay: "Vazo düşer.", prompt: "The red vase falls." }] }); assert.equal(cebindenBastan(baska), baska);
  assert.equal(cebindenBastan(P(OLAY, "She touches the heavy gold seal. The trays rattle.")).sahneler[0].prompt, "She touches the heavy gold seal. The trays rattle.");
  for (const p of [null, {}, { sahneler: [] }, { sahneler: [{}, {}] }]) assert.equal(cebindenBastan(p), p);
});

test("sahnedeki giysi tarifindeki renktedir; yakın renk, iki kişinin aynı giysisi ve üstünü değiştiren kişi değişmez (319. deneme)", () => {
  const ADAM = "A man in his late 20s, wearing a long navy blue cotton shirt with a stiff white collar, dark gray canvas trousers, and brown leather boots; one single teal wool scarf";
  const kadin = { ad: "woman", tarif: "a tall woman of thirty, wearing a red dress and a white linen coat" };
  const S = (prompt, ikinci = null, olay = "Adam yürür.") => giysiCelismez({ karakter: ADAM, ikinci, sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  assert.equal(S("The cat brushes its cheek against his navy blue trousers."), "The cat brushes its cheek against his dark gray trousers.");
  assert.equal(S("Dust settles on his black leather boots."), "Dust settles on his brown leather boots.");
  assert.equal(S("She folds her black dress.", kadin), "She folds her red dress.");
  for (const x of ["He tugs his blue shirt and his grey trousers.", "He tugs his blue-grey trousers.", "His red jacket flaps.", "A blue coat hangs on the wall."]) assert.equal(S(x), x);
  assert.equal(S("He opens his navy blue trousers pocket.", null, "Adam yeni pantolonunu giyer."), "He opens his navy blue trousers pocket.");
  assert.equal(S("He buttons his black shirt.", { ad: "brother", tarif: "a boy wearing a green shirt" }), "He buttons his black shirt.");
});

test("321. deneme: telefonda görünen kişi odada durmaz, ekranın içindedir; ekrana bakan ya da odada olan kişi değişmez", () => {
  const SON = " Medium wide shot, 50mm lens, eye-level, push-in, him and the old man both whole in the frame.";
  const y = ekrandakiKisi(`He holds the smartphone. The old man appears on the screen through a video call. A thin haze hangs.${SON}`, ["old man"], "his");
  assert.match(y, /through a video call\. Only the old man's head and shoulders show, small, inside the lit smartphone screen\. A thin haze/);
  assert.match(y, /Over-the-shoulder medium shot from behind him, [^.]*the lit smartphone screen clear in the middle of the frame with the old man inside it\./);
  assert.doesNotMatch(y, /face in the foreground/); // omzun üstünden görünen yüz ayrıca istenince aynı kişi iki kez çiziliyordu (denetim, 2 Ocak)
  assert.doesNotMatch(y, /both whole/);
  assert.match(ekrandakiKisi(`She sits on the sofa. The grandson smiles at her from the tablet screen.${SON}`, ["the grandson"], "her"), /inside the lit tablet screen\. Over-the-shoulder medium shot from behind her/);
  assert.match(ekrandakiKisi(`He lifts the phone. The mother's tired face fills the screen.${SON}`, ["the mother"], "his"), /Only the mother's head and shoulders/);
  for (const m of [`The old man taps the phone screen with one finger.${SON}`, `The old man looks at the television.${SON}`, `The old man smiles at the boy on the screen.${SON}`, `The old man speaks softly. The screen glows on the table.${SON}`, `The old man appears in the doorway.${SON}`]) assert.equal(ekrandakiKisi(m, ["old man"], "his"), m);
});

test("321. deneme: kendi yaşlılığı ya da gençliği çıkan kişi kahramanın değişmeyen izini taşır; başkasıysa tarifi değişmez", () => {
  const k = { karakter: "A man in his late thirties, short dark brown hair, deep scar on his left eyebrow, wearing a charcoal shirt.", ikinci: { ad: "the old man", tarif: "an elderly man in his late sixties, thinning white hair, wearing a cream linen shirt." } };
  const p = (seslendirme, ek = {}) => kendininYasi({ ...k, ...ek, sahneler: [{ prompt: "He looks.", olay: "Adam telefona bakar.", seslendirme }] }).ikinci.tarif;
  assert.equal(p("Arayan kişi aslında kendi yaşlılığıydı."), "an elderly man in his late sixties, deep scar on his left eyebrow, thinning white hair, wearing a cream linen shirt.");
  assert.match(p("Kapıdaki adam kendi yaşlı hâliydi."), /deep scar/);
  for (const m of ["Arayan kişi babasıydı.", "Yaşlı adam kendi gençliğini arıyordu.", "Kutudaki ayakkabılar kendi çocukluğuna aitti."]) assert.equal(p(m), k.ikinci.tarif, m);
  assert.equal(p("Arayan kişi aslında kendi yaşlılığıydı.", { ikinci: { ad: "the nurse", tarif: "a young woman with red hair, wearing a white coat." } }), "a young woman with red hair, wearing a white coat.");
});

test("uçurumun olmadığı filmde söz uçurumdan söz etmez; karanlığa yürüyen adam kaymaz (329. deneme)", () => {
  const sah = (...x) => x.map(([olay, seslendirme]) => ({ olay, seslendirme })), trol = [["Korkak şövalye köprünün altındaki karanlığa doğru yürür.", "Şövalye titriyordu!"], ["Dev bir el şövalyeyi belinden kavrayıp yukarı çeker.", "Dev trol, şövalyeyi uçurumdan korumak için tutuyordu."]];
  assert.equal(gorunmeyenUcurum("köprünün altındaki trol ile korkak şövalye", { kahraman: "Korkak şövalye" }, sah(...trol)), trol[1][1]);
  assert.equal(gorunmeyenUcurum("uçurumdaki kız", {}, sah(...trol)), "");
  assert.equal(gorunmeyenUcurum("dağcı", {}, sah(["Dağcı sarp kayanın kenarında ipe asılır.", "Altında uçurum vardı!"], ["Arkadaşı onu çeker.", "Dostu onu bırakmadı."])), "");
  assert.equal(gorunmeyenUcurum("küs kardeşler", {}, sah(["İki kardeş masada oturur.", "Aralarındaki uçurum büyüyordu!"], ["Biri elini uzatır.", "Bir çay yetti."])), "");
  assert.equal(kaymadanYuru("He slides slowly toward the dark void under the bridge. His cloak sways."), "He creeps slowly toward the dark void under the bridge. His cloak sways.");
  for (const x of ["He slides down the icy slope.", "She slides toward the edge on the wet ice.", "She slides the loaves into the oven.", "She glides along the rail on her skateboard.", "The snake slides toward the nest."]) assert.equal(kaymadanYuru(x), x);
});

test("söz eşyayı geride bıraktırırken olayda aynı eşya taşınıyorsa kusurdur (71. paket, 333. deneme)", () => {
  const s = (seslendirme, olay) => geridekiEsya([{ seslendirme, olay }]);
  for (const [soz, olay] of [["Simitçi martıyı kovalamak için bütün tezgahı arkasında bırakıyordu!", "Genç simitçi, tezgahını sürerken hemen arkasından gelen beyaz martıyı kovalamak için hızla koşar."], ["Çantasını orada bıraktı ve koştu.", "Adam çantasını sırtlanıp koşar."], ["Kızağı geride bıraktı.", "Çocuk kızağını çekerek yürür."]]) assert.equal(s(soz, olay), soz);
  for (const [soz, olay] of [["Adam arabayı arkasında bıraktı.", "Adam arabadan iner ve yürür."], ["Köyünü arkasında bırakıyordu.", "Kadın valizini taşıyarak köyden çıkar."], ["Kayığını geride bırakmadı.", "Balıkçı kayığını çeker."], ["Herkesi geride bıraktı.", "Koşucu öne geçer."], ["", ""]]) assert.equal(s(soz, olay), "", soz);
});

test("yontulmamış taşın içinden eşya çıkan hikâye kusurludur; oyuk, duvar, kristal ve büyülü taş kalır (72. paket)", () => {
  const t = (konu, olay, seslendirme = "") => tasinIcindeki(konu, [{ olay, seslendirme }]);
  for (const [olay, soz] of [["Mermer ikiye ayrılır ve içinden tozların arasından eski, küçük bir ahşap oyuncak figürü çıkar.", ""], ["Genç eğilir, yere bakar.", "Mermerin içinden çocukluğundan kalan o ahşap oyuncak çıktı."], ["Kaya çatlar, içinden bir anahtar düşer.", ""]]) assert.ok(t("sabır", olay, soz), olay);
  for (const [konu, olay] of [["", "Kayanın yarığından bir yüzük çıkarır."], ["", "Taşın içinden parlak bir kristal çıkar."], ["", "Taş duvarın içinden eski bir mektup çıkar."], ["", "Mermerin içinden bir kadın yüzü belirir."], ["sihirli taş", "Taşın içinden bir yüzük çıkar."], ["taşın içindeki oyuncak", "Taşın içinden oyuncak çıkar."], ["", "Taş kırılınca içinde bir deniz kabuğu izi görür."]]) assert.equal(t(konu, olay), "", olay);
  assert.equal(tasinIcindeki("", null), "");
});

test("başkasının alıp götürdüğü eşya geri gelmeden kahramanın elinde olmaz (338. deneme, adalet)", () => {
  const dene = (kahraman, ...o) => alinanEsya({ kahraman }, o.map((olay) => ({ olay, seslendirme: "" })));
  const ekmek = ["Genç fırıncı ekmek somununu bıçağıyla ikiye ayırır.", "Güçlü bir adam ekmeğin her iki parçasını da hızla çekip kendine doğru alırken fırıncı sessizce yere bakar.", "Fırıncı bıçağı masaya bırakır ve iki eşit parçayı küçük çocuğun önüne doğru iter."];
  assert.equal(dene("Genç fırıncı", ...ekmek), ekmek[2]);
  assert.ok(dene("yaşlı kadın", "Hırsız kadının çantasını kapıp kaçar.", "Kadın çantasını göğsüne bastırır."));
  assert.ok(dene("küçük kız", "Martı kızın simidini elinden kapar.", "Kız simidini denize uzatır."));
  for (const o of [["Hırsız kadının çantasını kapıp kaçar.", "Kadın hırsızı yakalar, çantasını göğsüne bastırır."], ["Hırsız kadının çantasını kapıp kaçar.", "Kadın bastonunu kaldırır."], ["Kadın kitabı çekip alır.", "Kadın kitabı rafa koyar."], ["Hırsız çantayı kapıp kaçar.", "Hırsız çantayı masaya koyar."]]) assert.equal(dene("yaşlı kadın", ...o), "", o.join(" "));
  assert.equal(dene("küçük kız", "Martı kızın simidini elinden kapar.", "Kız yeni bir simidi martıya uzatır."), "");
  assert.equal(alinanEsya(null, null), "");
});

test("sıradan insan uzay boşluğuna konmaz: uzayı gökevinin kubbesinde ya da gecenin göğünde görür (343. deneme)", () => {
  const COCUK = "A 10-year-old boy with messy chestnut hair, wearing a cobalt blue wool sweater and brown boots.", BAHCE = "The backyard garden with soft green grass. It is a clear night under a deep indigo sky.", ODA = "A small bedroom with a wooden desk and a lamp, at night.";
  const yaz = (prompt, konu, ek = {}) => basrolYerinde(uzaydaInsan({ karakter: COCUK, dunya: BAHCE, ...ek, sahneler: [{ prompt: "He walks to the gate. Medium shot.", yer: "" }, { prompt, yer: "Elsewhere, in the vast open void between stars", ara: "Macro insert shot of the old telescope." }] }, konu)).sahneler[1];
  const arac = "The camera ascends rapidly into the pitch-black vacuum, passing through swirling cosmic dust. A tiny, lonely spacecraft with a single white satellite dish drifts silently through the center. The void feels immense and heavy. Close-up of the face, tracking shot moving upward.";
  const gece = yaz(arac, "yıldızlara gidebilir miyiz");
  assert.equal(gece.yer, "");
  assert.equal(gece.ara, "");
  assert.match(gece.prompt, /^He stands still with his head tilted back[^]*one tiny steady point of light crosses it slowly[^]*his face turned up/);
  assert.doesNotMatch(gece.prompt, /stands right there|vacuum|Close-up/);
  const delik = yaz("A huge black hole bends the light around it. A thin orange ring of glowing gas spins fast. Close-up of the face, slow push-in.", "kara delik nedir");
  assert.match(delik.yer, /planetarium/);
  assert.match(delik.prompt, /dome above him is filled with one moving picture of space: a huge black hole bends the light/);
  assert.match(yaz("The ringed planet hangs in the darkness. Wide shot.", "satürnün neden halkası var", { dunya: ODA, karakter: COCUK.replace("boy", "girl") }).prompt, /^She stands among the seats with her head/);
  assert.match(yaz(arac, "uzaya mektup yollayan çocuk", { dunya: ODA }).yer, /open hill at night/);
  // İki uzay sahnesi aynı kareyi vermez.
  const iki = uzaydaInsan({ karakter: COCUK, dunya: BAHCE, sahneler: [{ prompt: arac, yer: "" }, { prompt: arac, yer: "" }] }, "yıldız").sahneler;
  assert.notEqual(iki[0].prompt, iki[1].prompt);
  // Uzayda işi olan, uzaya zaten düşsel olarak çıkan ve yalnız benzetilen yer olduğu gibi kalır.
  for (const [prompt, konu, ek] of [["The station drifts in deep space. Wide shot.", "uzayda kalan astronot", { karakter: "A man in his 40s in a white space suit." }], ["The ship drifts in deep space. Wide shot.", "gemide doğan çocuk", { dunya: "The cockpit of a spaceship with round windows." }], ["He floats among the stars in the void of space. Wide shot.", "rüyasında uçan çocuk"], ["The ship drifts in deep space. Wide shot.", "yalnız robot", { karakter: "A small robot with round eyes." }]]) assert.equal(yaz(prompt, konu, ek).prompt, prompt, konu);
  const kuyu = { karakter: COCUK, dunya: BAHCE, sahneler: [{ prompt: "The well is dark like a black hole. A bucket swings on the rope. Wide shot.", yer: "" }] };
  assert.deepEqual(uzaydaInsan(kuyu, "kuyuya düşen kova neden battı"), kuyu);
});

test("örülen sepet, yontulan at, örülen atkı yapıldığı sahnede yarımdır; tamir edilen, kullanılan ve biten eşya değildir (2 Ocak 09:00)", () => {
  const hal = (ad, tarif, ...s) => yapilanHal({ ad, tarif }, s.map(([olay, prompt]) => ({ olay, prompt })));
  const sepet = ["the basket", "a tiny two-handful woven willow basket, pale brown wood, natural fibers, slightly frayed edges"];
  assert.deepEqual(hal(...sepet, ["Ahmet söğüt dallarından sepet örer.", "He weaves the slender willow twigs together, his hands moving deftly as he forms the tiny basket."], ["Son düğümü atar.", "He lifts the half-finished basket, tightening the final knot."], ["Kuşu sepete koyar.", "He places the fledgling into the basket."]),
    ["half-woven", "", ""]);
  const at = hal("the wooden horse", "a palm-sized carved pine horse, pale yellow", ["Dede tahta atı yontar.", "He carves the small wooden horse."], ["Dede yontmayı sürdürür.", "He shaves a curl of wood from the horse."], ["Torun atı alır.", "The boy lifts the horse."]);
  assert.deepEqual(at, ["half-carved", "half-carved", ""]);
  assert.deepEqual(hal("the red scarf", "a long red woollen scarf", ["Nine atkıyı örer.", "She knits by the window."], ["Torun takar.", "The boy wraps the scarf around his neck."]), ["half-knitted", ""]);
  // Ne işi ne eşyayı anlatan kareye yarım eşya konmaz.
  assert.deepEqual(hal("the red scarf", "a long red woollen scarf", ["Nine atkıyı örer.", "She smiles by the window."], ["Torun takar.", "The boy wraps the scarf around his neck."]), ["", ""]);
  for (const [metin, ad, durum, sonuc] of [
    ["He weaves the twigs together as he forms the tiny basket. The basket is small.", "the basket", "half-woven", "He weaves the twigs together as he forms the tiny half-woven basket. The basket is small."],
    ["He carves the small wooden horse.", "the wooden horse", "half-carved", "He carves the small half-carved wooden horse."],
    ["He hammers an axe on the anvil.", "the axe", "half-forged", "He hammers a half-forged axe on the anvil."],
    ["She lifts the half-finished basket.", "the basket", "half-woven", "She lifts the half-woven basket."],
    ["The basket weaver lifts a basket.", "the basket", "half-woven", "The basket weaver lifts a half-woven basket."],
    ["She knits by the window.", "the red scarf", "half-knitted", "She knits by the window."],
    ["She lifts the basket.", "the basket", "", "She lifts the basket."],
  ]) { const y = yarimYaz(metin, ad, durum); assert.equal(y, sonuc); assert.equal(yarimYaz(y, ad, durum), sonuc); }
  for (const x of [
    hal("the torn sail cloth", "a torn canvas sail", ["Terzi yelkeni diker.", "He sews the torn sail cloth."], ["", ""]),
    hal("the boat", "a small blue wooden boat", ["Balıkçı kayığını kıyıya çeker.", "He hauls the boat up the sand."], ["Kayığı boyar.", "He paints the boat."], ["", ""]),
    hal("the boat", "a small blue wooden boat with a broken plank", ["Balıkçı kırık kayığa tahta çakar.", "He nails a plank to the boat."], ["", ""]),
    hal("the bench", "a long oak bench", ["Adını banka kazır.", "He carves her name into the bench."], ["", ""]),
    hal("the basket", "a wicker basket", ["Kadın sepeti taşır.", "She carries the basket."], ["Sepet örer.", "She weaves the basket."], ["", ""]),
    hal(...sepet, ["Sepet örer.", "He weaves the basket."]),
  ]) assert.ok(x.every((y) => !y), JSON.stringify(x));
});

test("konunun \"için\" dediği kuş ya da çocuk sondan önce görünür; izi, yuvası varsa ve kahraman oysa yetmez sayılmaz (2 Ocak 09:00)", () => {
  const f = (konu, olaylar, kahraman = "") => gecGorunen(konu, { kahraman }, olaylar.map((olay) => ({ olay })));
  const konu = "Bahçıvan, yuvası düşen kuş için söğüt dallarından sepet örer";
  assert.equal(f(konu, ["Bahçıvan söğüt dallarını örer.", "Sepetin kenarını sıkar.", "Kuşu sepete koyup dala asar."]), "kuş");
  assert.equal(f("Dede torunu için tahta at yontar", ["Dede tahtayı yontar.", "Atı boyar.", "Torun ata biner."]), "torunu");
  assert.equal(f(konu, ["Bahçıvan çimdeki dağılmış yuvaya bakar, dalları toplar.", "Sepeti örer.", "Kuşu sepete koyar."]), "");
  assert.equal(f(konu, ["Bahçıvan kuşu bezin içine koyar.", "Sepeti örer.", "Kuş sepette durur."]), "");
  assert.equal(f("Adam kaybolan anahtarı için bahçeyi kazar", ["Adam toprağı kazar.", "Köpek gelir."]), "");
  assert.equal(f("Küçük kız annesi için çiçek toplar", ["Kız çiçek toplar.", "Annesine uzatır."], "Küçük kız"), "");
  assert.equal(f(konu, ["Kuşu sepete koyar."]), "");
});

test("hatıra eşyası yalnız son olayda elde belirmez; kutudan çıkan, önce görünen ve konuda geçen kalır (238, 240, 278. deneme)", () => {
  const f = (konu, ...olaylar) => eldeBeliren(konu, {}, olaylar.map((olay) => ({ olay })));
  assert.equal(f("Son unuyla hamur yoğuran kadın", "Kadın hamuru yoğurur.", "Hamuru tandıra yapıştırır.", "Tandırın içinden çıkan dumanlı ekmeğe bakarken, kadının elinde oğlundan kalan eski bir mektup belirir."), "mektup");
  assert.equal(f("Sazın sapını onaran ozan", "Ozan sapı yapıştırır.", "Son telleri takınca dedesinin eski fotoğrafı masada durur."), "fotoğrafı");
  assert.equal(f("Hapisten çıkan adam", "Adam kapıdan çıkar.", "Kadın adamın uzattığı eski fotoğrafa şüpheyle bakar."), "fotoğrafa");
  for (const x of [
    ["Hapisten çıkan adam", "Adam cebindeki eski fotoğrafa bakar.", "Kadın adamın uzattığı fotoğrafa bakar."],
    ["Bir mektubun yolculuğu", "Postacı torbayı taşır.", "Yaşlı kadının elinde mektup görünür."],
    ["Hazine arayan çocuk", "Çocuk toprağı kazar.", "Çocuk sandığı açar, içinden çıkan kolye elinde parlar."],
    ["Çoban ve kurt", "Çoban kurdu görür.", "Çobanın elinde değneği durur."],
    ["Dedektif", "Dedektif kapıyı çalar.", "Cebinden çıkardığı eski fotoğrafı ona uzatır."],
    ["Yüzücü kız", "Kız suya atlar.", "Kız elinde havluyla yüzünü kurular."],
  ]) assert.equal(f(...x), "", x.join(" | "));
});

test("söz, kahramanın elindeki eşyayı başka adla anmaz; genel ad ve eş anlamlı kalır (351. deneme)", () => {
  const t = (olay, seslendirme, ...sonra) => elindekiBaska([{ olay, seslendirme }, ...sonra]);
  assert.ok(t("Mavi uzaylı rampadan iner ve parmakları arasındaki parlayan tohumu göğsüne bastırır.", "Uzaylı dünyaya düşerken elindeki çiçeği sıkıca tutuyordu!"));
  assert.ok(t("Kız bekler.", "Kız neyi bekliyordu?", { olay: "Adam elindeki eski haritayı açar.", seslendirme: "Elindeki pusulaya güveniyordu!" }));
  for (const [o, z] of [
    ["Adam elindeki eski haritayı açar.", "Elindeki haritayı açtı!"], ["Adam elindeki küçük bez torbayı kavrar.", "Elindeki tek hatırayla çıktı!"],
    ["Kadın elindeki mektubu okur.", "Elindeki kağıdı okudu."], ["Kız elindeki feneri kaldırır.", "Elindeki ışık yetmiyordu."],
    ["Usta tahtayı keser.", "Usta elindeki testereyle işe girişti!"], ["Adam elindeki ipi halkaya, çengeli duvara takar.", "Elindeki çengele güveniyordu."],
  ]) assert.equal(t(o, z), "", z);
});

test("hikâye konuyu bırakıp başka bir şey anlatıyorsa yeniden yazılır; eş anlamlı sözle anlatan ve kısa konu kalır (273. deneme)", () => {
  const f = (konu, ...olaylar) => konudanKopuk(konu, olaylar.map((olay) => ({ olay, seslendirme: "" })));
  const konu = "Haksız yere hapis yatan adam otuz yıl sonra serbest kalır, kapıda bekleyen kızı onu tanımaz";
  assert.equal(f(konu, "İki avcı tilkiyi takip eder.", "Tilki dar geçitte tele takılır.", "Avcılar ceketlerini çıkarıp tilkinin başını örter."), true);
  assert.equal(f(konu, "Demir kapı açılır, ak saçlı adam dışarı çıkar.", "Genç kadın ona bakar.", "Kadın başını çevirir."), false);
  assert.equal(f("uykusu kaçan ay", "Tamirci saati açar.", "Saat çalışır."), false);
  assert.equal(f(konu, "", "", ""), false);
  // Olayı yazılmamış hikâyede olayın yerinde söz durur (hikayeDogrula): yalnız sözden karar verilmez.
  const soz = ["Avcılar durdu.", "Tilki kaçtı.", "Gece uzundu."].map((x) => ({ olay: x, seslendirme: x }));
  assert.equal(konudanKopuk(konu, soz), false);
});

test("hayvanın tarifi bedenini anlatır, duruşunu ve tuttuğunu sahne söyler (2 Ocak 09:00)", () => {
  const t = (tarif) => hayvanTarifi({ sahneler: [{ prompt: "a" }, { prompt: "b" }], ikinci: { ad: "the bird", tarif } }).ikinci.tarif;
  assert.equal(t("a small brown and yellow songbird with soft feathers, perched on a thin white cloth, beak gently holding the cloth"), "a small brown and yellow songbird with soft feathers");
  assert.equal(t("a grey donkey with shaggy fur, standing firmly on stone steps, worn leather halter"), "a grey donkey with shaggy fur, worn leather halter");
  assert.equal(t("a brown horse with a dark mane, head resting against the fence, white blaze"), "a brown horse with a dark mane, white blaze");
  assert.equal(t("a tiny, fluffy, light brown otter pup with soft fur and closed eyes, sleeping peacefully in a dry wooden nook"), "a tiny, fluffy, light brown otter pup with soft fur and closed eyes");
  for (const x of ["a small grey donkey with a white muzzle, standing on four legs, long ears", "a white duck with an orange beak, standing on two orange webbed feet", "a middle-aged man with a beard, sitting upright in a wooden bed, wearing a wool shirt", "a black crow with a strong beak, a tin ring around one leg"]) assert.equal(t(x), x);
});

test("mekânda aynı eşyaya iki yer verilmez, ilk yeri kalır (362. deneme)", () => {
  const d = (x) => tekYerde({ dunya: x }).dunya;
  assert.equal(d("Dry dusty ground. The wire fence stands in the center, dividing the two sides. The grey sky lies on the left, the wire fence stands on the right. Overcast midday."), "Dry dusty ground. The wire fence stands in the center, dividing the two sides. The grey sky lies on the left. Overcast midday.");
  assert.equal(d("The fence stands in the centre. The fence stands on the right. Dim light."), "The fence stands in the centre. Dim light.");
  for (const x of ["The workbench lies on the left, the heavy wooden workbench stands on the right. Dim light.", "The stove stands on the left, the table stands on the right.", "The stove stands on the left. The stove stands on the left, the door is on the right.", "The bakery counter stands on the left, the brick oven glows on the right."]) assert.equal(d(x), x);
  // 2 Ocak 15:00 videosu: film sokağın kendisinde geçiyor, klinik sokağın ucunda; ikisi bir yana konunca her sahnede ikinci bir sokak çizildi.
  assert.equal(d("A narrow ancient stone street in an old town, stone walls on both sides, a small clinic door at the far end. The street lies on the left, the clinic stands on the right. Daylight is pale blue."), "A narrow ancient stone street in an old town, stone walls on both sides, a small clinic door at the far end. Daylight is pale blue.");
  const cesme = tekYerde({ dunya: "An ancient stone street with old limestone buildings and a stone fountain. The fountain lies on the left, the stone street stands on the right.", sahneler: [{ prompt: "He hauls the stone upward. The fountain stands on the left, the street on the right. Medium shot." }, { prompt: "He runs down the street. Medium shot." }] });
  assert.equal(cesme.sahneler[0].prompt, "He hauls the stone upward. The fountain stands on the left. Medium shot."); assert.equal(cesme.sahneler[1].prompt, "He runs down the street. Medium shot."); // 119. deneme
  assert.deepEqual(tekYerde({}), {});
});

test("yüzüne sürülen boya sonraki sahnelerde de durur; silinince, kahraman yokken ve yalnız fırça anılınca yazılmaz (363. deneme)", () => {
  const yaz = (...x) => yuzBoyasi({ sahneler: x.map((prompt) => ({ prompt })) }).sahneler.map((y) => y.prompt);
  const ILK = "He applies dark green paint to his cheek with a trembling hand. Close-up of the face.";
  assert.deepEqual(yaz(ILK, "He spreads his arms wide. Medium shot.", "He bows, smiling. Medium shot."), [ILK, "He spreads his arms wide. Dark green paint covers his cheeks. Medium shot.", "He bows, smiling. Dark green paint covers his cheeks. Medium shot."]);
  assert.deepEqual(yaz(ILK, "He wipes the paint from his face with a cloth. Medium shot.", "He smiles. Medium shot."), [ILK, "He wipes the paint from his face with a cloth. Medium shot.", "He smiles. Medium shot."]);
  assert.match(yaz("She smears black soot across her forehead. Close-up.", "She runs into the dark. Wide shot.")[1], /Black soot covers her forehead\./);
  for (const x of [["He applies dark green paint to the wall. Wide shot.", "He smiles. Medium shot."], [ILK, "The empty stage waits under the light. Wide shot."], ["He holds the paint brush near his cheek. Close-up.", "He smiles. Medium shot."]]) assert.deepEqual(yaz(...x), x);
  assert.deepEqual(yuzBoyasi({}), {});
});

test("olayda adı geçen ana eşya, resim cümlesi unutsa da karenin tarifine girer (361. deneme)", () => {
  for (const [ad, olay] of [["the flower", "İnce bir el ağır kitabın arasına canlı bir papatya yerleştirir."], ["the flower", "Kız çiçeğin sapını tutar."], ["the large glass bottle", "Adam meydanda boş cam şişeleri sergiler."], ["the broken pocket watch", "Adam saati kurmaya odaklanır."], ["the feathered hat", "Oduncu şapkasını yere bırakır."], ["the letter", "Kadın mektubu açar."], ["the red boxes", "Çocuk sandığı iter."]]) assert.ok(olaydakiEsya(ad, olay), olay);
  for (const [ad, olay] of [["the pocket watch", "Yaşlı saatçi saat kulesinin merdivenini tırmanır."], ["the folded chair", "Yerdeki tekerlekli sandalye boştur."], ["the letter", "Kadın kaybolan mektubu düşünür."], ["the letter", "Adam mektubu arar."], ["the ring", "Yüzücü havuza atlar."], ["the pocket watch", "Adam iki saat sonra uyanır."], ["the ball", "Toplanan kalabalık bağırır."], ["the flower", "Kız çiçekçi dükkânına girer."], ["the flower", ""], ["", "Kız çiçeği tutar."]]) assert.ok(!olaydakiEsya(ad, olay), `${ad} ${olay}`);
});

test("bitirilen eşyanın tarifinde \"unfinished\" kalmaz, yarım sözü bitene kadarki sahnelere geçer (360. deneme)", () => {
  const p = (tarif, sonOlay, dunya = "Interior of a workshop. The unfinished wooden boat lies on the left.") => bitenEsya({ karakter: "A woman", dunya, nesne: { ad: "the wooden boat", tarif }, sahneler: [{ olay: "Kız tekneyi zımparalar.", prompt: "She sands the side of the wooden boat." }, { olay: "Kız çatlağı doldurur.", prompt: "She presses resin into the unfinished hull of the wooden boat." }, { olay: sonOlay, prompt: "She glides across the water in the wooden boat." }] });
  const a = p("a palm-sized unfinished wooden boat, dark oak texture", "Tamamlanan tekne suda süzülür.");
  assert.equal(a.nesne.tarif, "a palm-sized wooden boat, dark oak texture"); assert.doesNotMatch(a.dunya, /unfinished/); assert.match(a.sahneler[0].prompt, /the unfinished wooden boat/); assert.match(a.sahneler[1].prompt, /unfinished hull of the wooden boat/); assert.doesNotMatch(a.sahneler[2].prompt, /unfinished/);
  assert.equal(p("an unfinished wooden boat, dark oak", "Kız tekneyi bitirir.").nesne.tarif, "a wooden boat, dark oak"); assert.equal(p("a half-built old boat", "Kız tekneyi bitirir.").nesne.tarif, "an old boat");
  // Bitmeden biten film ve zaten bitmiş eşya olduğu gibi kalır.
  for (const [t, o] of [["an unfinished wooden boat, dark oak", "Kız yarım teknenin yanında ağlar."], ["a small wooden boat, dark oak", "Kız tekneyi bitirir."]]) assert.equal(p(t, o).nesne.tarif, t);
});

test("insan bebeği beşiğinde kalır, sandıktaki izi pati değil avuçtur; filmde köpek varsa pati onundur (359. deneme)", () => {
  const BEBEK = "a tiny human infant wrapped in thick cream-colored fleece blankets, lying peacefully in a soft padded cradle.";
  const p = (ikinci, karakter = "A young robot with a matte-grey body") => hayvanTarifi({ karakter, ikinci: { ad: "the other", tarif: ikinci }, nesne: { ad: "the chest", tarif: "a wooden chest with a small pink baby paw print on its side" }, sahneler: [{ prompt: "The robot carries the chest." }, { prompt: "It kneels.", ara: "Macro insert shot of the pink baby paw print." }] });
  const a = p(BEBEK); assert.equal(a.ikinci.tarif, BEBEK); assert.match(a.nesne.tarif, /baby handprint on its side/); assert.match(a.sahneler[1].ara, /baby handprint\./);
  assert.match(p(BEBEK, "A brown dog with short fur").nesne.tarif, /paw print/);
  assert.match(p("a brown puppy with soft fur").nesne.tarif, /paw print/);
});

test("yakın planda elle tutulan eşya kendi kendine iş yapmaz; kendi düşen, sallanan, rüzgârla oynayan olduğu gibi kalır (2 Ocak 09:00)", () => {
  const M = " Macro insert shot of the thing, eye-level, shallow depth of field, gentle push-in.";
  for (const [once, sonra] of [
    ["The needle pierces the cobalt blue linen.", "Fingers hold the needle as it pierces the cobalt blue linen."],
    ["Slender willow twigs slide over each other.", "Fingers hold slender willow twigs as they slide over each other."],
    ["The tweezers grip a small brass gear.", "Fingers hold the tweezers as they grip a small brass gear."],
    ["The cyan thread bites into the torn silk.", "A hand pulls the cyan thread as it bites into the torn silk."],
    ["The damp cloth presses against a dark crack.", "A hand holds the damp cloth as it presses against a dark crack."],
    ["The sharp metal tip of the carving knife bites into the pale wood.", "Fingers hold the carving knife as its sharp metal tip bites into the pale wood."],
  ]) { assert.equal(eleVer(once + M), sonra + M); assert.equal(eleVer(sonra + M), sonra + M); }
  for (const x of ["A hand pushes the needle through the linen.", "The photograph falls, hitting the dark wood surface.", "The compass needle turns north.", "The orange rope tightens against the tree bark.", "A twig taps the window in the wind.", "The heavy wooden wheel strikes the grey stone.", "The metal trap jaw snaps shut.", "The boy's scarf brushes his cheek.", "The key swings from its hook.", "Rust flakes fall from the swinging handle.",
    "A letter slides under the door, its edge scraping the tiles.", "The photograph slides out of the book.", "The gear turns and clicks against its neighbor.", ""]) assert.equal(eleVer(x + M), x + M); // kapının altından geleni iten görünmez, dönen dişli saatin içindedir (denetim, #1153)
  assert.equal(eleVer("The brass gear clicks into place."), "Fingers hold the brass gear as it clicks into place.");
});

test("son sahnede üç iş varsa ilki kalır: bağlama bitmiş hâliyle yazılır, başka ikinci iş düşer, yüz kalır (2 Ocak 09:00)", () => {
  const f = (prompt) => tekIs({ sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(f("He gently places the fledgling into the woven basket, its claws gripping the cloth. He smiles, then secures the basket to a sturdy branch, the rope tight against the bark, ensuring it stays secure. The basket sways lightly."),
    "He gently places the fledgling into the woven basket, its claws gripping the cloth. The basket is already tied to a sturdy branch, the rope tight against the bark. He smiles. The basket sways lightly.");
  assert.equal(f("She lifts the jar. She nods, then pours the tea into a cup. Close-up."), "She lifts the jar. She nods. Close-up.");
  assert.equal(f("He sets the child down. He grins and then hangs the lantern on the iron hook."), "He sets the child down. The lantern already hangs on the iron hook. He grins.");
  for (const x of ["He smiles, then opens the door. Wide shot.", "He runs up the steps. He sighs, then opens the door.", "She pulls him into a tight embrace. She smiles, her eyes wet."]) assert.equal(f(x), x);
  // Hikâyenin sonucu eşyanın verilmesiyse düşen o değildir: birinci iş bitmiş hâliyle yazılır (denetim, #1153).
  assert.equal(f("She ties the red ribbon around the box. She exhales, then hands the box to the boy. Medium shot."), "She hands the box to the boy. The red ribbon is already tied around the box. She exhales. Medium shot.");
  assert.equal(f("He places the fledgling into the basket, holding his breath. He smiles, then gives it to the girl. Medium shot."), "The fledgling is already in the basket. He gives it to the girl. He smiles. Medium shot.");
  assert.equal(f("She lifts the lid. She nods, then hands the lid to the man. Wide shot."), "She lifts the lid. She nods. Wide shot."); // bitmiş hâli yazılamayan iş kalır
});

test("söz sonraki sahnenin işini önceden anlatmaz; merak sorusu, koşul ve kendi sahnesinin işi sayılmaz (345. deneme)", () => {
  const f = (soz, ...olaylar) => erkenSoz(olaylar.map((olay, i) => ({ olay, seslendirme: i ? "Kimse ne olduğunu anlamadı." : soz })))?.no || 0;
  assert.equal(f("Eski evi boşaltırken, kadın her çentiğe dokunarak duraksadı!", "Kadın boş odada ağır adımlarla yürür.", "Kadın yerdeki dolap izine bakar.", "Kadın kapı pervazındaki çentikleri parmağıyla takip eder."), 1);
  assert.equal(f("Goblin dev çarkı döndürerek kertenkelenin yolunu kapatıyordu!", "Dev kertenkele ormanda hızla koşar.", "Hızlı goblin dev bir çarkın kolunu çevirir."), 1);
  assert.equal(f("Çoban asasını sertçe yere vurdu!", "Çoban elindeki asayı kavrayıp denize koşar.", "Çoban asasını denizin dibine vurur."), 1);
  assert.equal(f("Çoban asasını sertçe yere vurdu!", "Çoban elindeki asayı sertçe yere vurur.", "Deniz ikiye açılır."), 0);
  assert.equal(f("Asasını yere vurursa deniz açılacak mı?", "Çoban elindeki asayı kavrayıp denize koşar.", "Çoban asasını denizin dibine vurur."), 0);
  assert.equal(f("Çoban asasını henüz yere vurmamıştı.", "Çoban elindeki asayı kavrayıp denize koşar.", "Çoban asasını denizin dibine vurur."), 0);
  assert.equal(f("Fırtına koparken çocuk deveye sımsıkı sarılıyordu!", "Çocuk devenin tulumuna doğru koşar.", "Çocuk devenin boynuna sokulur."), 0);
});

test("soruyu yineleyip nedenini söylemeyen son söz yeniden istenir (352. deneme)", () => {
  const k = { soru: "Usta neden kılıcını yere düşen çırağa uzatıyor?", final: "Çünkü usta kılıcı yere düşen çırağa uzatıyordu." };
  assert.equal(soruyuYineleyen(k, "Usta kılıcı yere düşen çırağa uzatıyordu."), "Usta kılıcı yere düşen çırağa uzatıyordu.");
  assert.equal(soruyuYineleyen(k, "Çünkü çırak tutuşunu bulsun istiyordu."), "", "son söz nedeni söylüyorsa dokunulmaz");
  assert.equal(soruyuYineleyen({ ...k, final: "Çünkü bu bir düello değil, bir eğitimdi." }, "Bu bir düello değil, bir eğitimdi."), "");
  assert.equal(soruyuYineleyen({ soru: "Kapının ardında ne var?", final: "Kapının ardında var." }, "Kapının ardında var."), "", "neden sormayan soru başka kuralın işidir");
  assert.equal(soruyuYineleyen(undefined, "Usta bekliyordu."), ""); assert.equal(soruyuYineleyen(k, undefined), "");
});

test("\"çünkü\" ancak neden sorusuna cevaptır: kurgunun sorusu boş sorunun yerine geçer (354. deneme)", () => {
  const p = { kurgu: { soru: "Yavru fil neden çamurla bu kadar uğraşıyor?", final: "Çünkü annesi çamurda mahsur kalmıştı" }, sahneler: [{ seslendirme: "Yavru fil çamurda annesini arıyordu!" }, { olay: "Fil iter.", seslendirme: "Peki, bu küçük hortum annesini o çamurdan çıkarabilir mi!" }, { seslendirme: "Çünkü annesi çamurda mahsur kalmıştı." }] };
  const q = nedeniSorulan(p); assert.equal(q.sahneler[1].seslendirme, "Yavru fil neden çamurla bu kadar uğraşıyor?"); assert.equal(q.sahneler[1].olay, "Fil iter."); assert.equal(q.sahneler[0], p.sahneler[0]);
  const sozle = (i, seslendirme) => ({ ...p, sahneler: p.sahneler.map((x, k) => (k === i ? { ...x, seslendirme } : x)) });
  assert.equal(nedeniSorulan(sozle(1, "Hortumu çamura battı! Çıkarabilir miydi?")).sahneler[1].seslendirme, "Hortumu çamura battı! Yavru fil neden çamurla bu kadar uğraşıyor?", "sorudan önceki cümle kalır");
  for (const x of [sozle(2, "Annesi çamurdan çıktı."), sozle(1, "Peki, neden bu kadar uğraşıyordu?"), sozle(0, "Fil neden çamura girdi?"), sozle(1, "Hortumu çamura battı."), { ...p, kurgu: { ...p.kurgu, soru: "Annesini çıkarabilecek mi?" } }, { ...p, kurgu: undefined }, { sahneler: [] }, null]) assert.equal(nedeniSorulan(x), x);
});

test("çabaladığı görülen kişi için \"çabalıyor mu?\" denmez, başarıp başaramayacağı sorulur (2 Ocak 15:00 videosu)", () => {
  for (const [x, y] of [["Annesi endişeyle izlerken, yaralı köpeği kurtarmak için çabalıyor mu?", "Annesi endişeyle izlerken, yaralı köpeği kurtarabilecek mi?"], ["Çocuk son trene yetişmeye çalışıyor mu?", "Çocuk son trene yetişebilecek mi?"], ["Yavrusunu korumak için canla başla savaşıyor mu?", "Yavrusunu koruyabilecek mi?"], ["Oraya gitmek için uğraşıyor mu?", "Oraya gidebilecek mi?"], ["Kardeşler eve ulaşmaya çalışıyorlar mı?", "Kardeşler eve ulaşabilecekler mi?"]]) assert.equal(basarirMi(x), y);
  for (const x of ["Makine çalışıyor mu?", "Düşmemek için çabalıyor mu?", "Neden köpeği kurtarmaya çalışıyor?", "Treni görmek için mi bekliyor?", "Kapıyı açmaya çalışıyor mu, yoksa kaçıyor mu?", "Köpeği kurtarmaya çalışıyordu!", ""]) assert.equal(basarirMi(x), x);
  assert.equal(basarirMi("Karıncalar bizi kandırmaya çalışıyor mu?", "Karıncalar bizi kandırmaya çalışıyor mu"), "Karıncalar bizi kandırmaya çalışıyor mu?", "konu soruysa soru kalır");
  const p = { sahneler: [{ olay: "a", seslendirme: "Köpek durdu." }, { olay: "b", seslendirme: "Onu kurtarmaya çalışıyor mu?" }] }, q = denemeSorusu(p, "ayağı incinen köpek");
  assert.equal(q.sahneler[1].seslendirme, "Onu kurtarabilecek mi?"); assert.equal(q.sahneler[1].olay, "b"); assert.equal(q.sahneler[0], p.sahneler[0]);
  for (const x of [null, {}, { sahneler: [{}] }]) assert.doesNotThrow(() => denemeSorusu(x, "köpek"));
});

// 2 Ocak 15:00 videosunun (edlce93w) kendi metni: köpek sırtında taşınırken eller tasmaya sarılıydı, tasma ikinci bir köpek çizdirdi; incinen ayak hiçbir karede belli değildi.
const KOPEKLI = () => ({ karakter: "A 28-year-old man, average height, lean build, short dark hair, hazel eyes, wearing a brick red wool coat.", ikinci: {"ad": "the dog", "tarif": "a medium-sized, golden-furred, three-year-old Labrador Retriever, calm, obedient, standing about half a meter tall at the shoulder"}, ucuncu: {"ad": "the mother", "tarif": "a 70-year-old woman, silver hair in a bun, gentle face, wearing a muted gray cardigan over a soft beige dress and simple flats"}, nesne: {"ad": "the leash", "tarif": "a pristine white nylon leash, smooth, unblemished, about a foot long"}, sahneler: [
  { olay: "Veteriner ayağı incinen köpeği sırtına alıp dik taş yokuşu tırmanır.", prompt: "He climbs the steep stone slope, both arms wrapped around the pristine white nylon leash as the dog rests on his back, shoulders heaving, feet digging into the uneven cobbles, eyes fixed on the clinic doorway ahead. The leash strains slightly under his grip, the dog's tail sways with each step. The stone dust rises in a thin cloud behind him. The street stretches forward, the ancient walls framing the ascent. Soft overcast light casts a muted glow on his coat, the high collar catching a faint highlight. Three-quarter front tracking shot, steady, following his ascent." },
  { olay: "Yokuşun ortasında nefesi kesilir, annesi kenardan endişeyle izler ve tasmaya uzanır.", prompt: "He pauses midway, breath ragged, while his mother watches anxiously from the street edge, hand reaching toward the leash. The leash trembles as his grip loosens, the dog's ears perk up. A thin mist curls around their legs, the stone street glistening under soft overcast light. Medium wide shot, shallow focus, background blurred." },
  { olay: "Klinik kapısında köpeği yere bırakır, annesinin elini tutar ve birlikte içeri yürürler.", prompt: "He reaches the clinic doorway, lowers the dog gently onto the stone steps, then takes the mother's hand, both stepping together toward the entrance, the leash now slack, the dog standing close beside them. Their shoulders relax. The clinic's wooden door stands open, warm light spilling out onto the cobbles. The street behind them fades into shadow. The overcast light now catches the brick red wool coat, making it glow against the muted backdrop. Medium wide shot, steady." }] });
test("sırtta taşınan köpeğin tasması tutulmaz, eller köpeği tutar; yere bırakıldığı sahnede tasma kalır (2 Ocak 15:00 videosu)", () => {
  const r = KONULU.reduce((p, kural) => kural(p, "Genç veteriner ayağı incinen köpeği sırtında taşıyor"), KOPEKLI()).sahneler.map((x) => x.prompt);
  assert.match(r[0], /both hands holding the dog's legs in front of his chest as the dog rests on his back/); assert.doesNotMatch(r[0], /leash/); assert.match(r[0], /the dog's tail sways/i);
  assert.match(r[1], /hand reaching toward the dog/); assert.doesNotMatch(r[1], /leash/);
  assert.match(r[2], /the leash now slack/);
  assert.doesNotMatch(tasinaninTasmasi(KOPEKLI()).sahneler[0].prompt, /leash/);
  const yuruyen = { ...KOPEKLI(), sahneler: [{ olay: "Köpeği gezdirir.", prompt: "He walks along the street, one hand holding the leash, the dog trotting beside him. Medium shot." }, { olay: "b", prompt: "He stops. Medium shot." }] };
  assert.equal(tasinaninTasmasi(yuruyen).sahneler[0].prompt, yuruyen.sahneler[0].prompt, "yürüyen köpeğin tasması kalır");
  assert.equal(tasmasizTasinan("Beyaz tasma", "He climbs the slope as the dog rests on his back."), true); assert.equal(tasmasizTasinan("Beyaz tasma", "The dog trots beside him."), false); assert.equal(tasmasizTasinan("Kırık saat", "He climbs the slope as the dog rests on his back."), false);
});

test("konuda ayağı incinen hayvan her sahnede sargılı çizilir, sargı tarifin başındadır ve kısaltılınca düşmez (2 Ocak 15:00 videosu)", () => {
  const KONU = "Genç veteriner ayağı incinen köpeği sırtında taşıyarak dik yokuşu çıkar";
  assert.match(yaraliHayvan(KOPEKLI(), KONU).ikinci.tarif, /^a medium-sized, golden-furred, three-year-old Labrador Retriever with a clean white bandage around its front left paw$/);
  for (const k of ["Genç veteriner köpeği sırtında taşıyor", "Veteriner ayağı incinen köpeğin ayağını sarıyor", "Ayağı burkulan çocuk köpeğiyle eve dönüyor", "Kız yolda ayağı incinen köpeği buluyor"]) assert.equal(yaraliHayvan(KOPEKLI(), k).ikinci.tarif, KOPEKLI().ikinci.tarif, k);
});

test("tek cümlede 'then' ile zincirlenen ikinci el işi düşer; uzatma, bedenin hareketi ve tek iş kalır (2 Ocak 15:00 videosu)", () => {
  const f = (prompt) => tekIs({ karakter: "a man", sahneler: [{ prompt }, { prompt: "b" }] }).sahneler[0].prompt;
  assert.equal(f("He reaches the clinic doorway, lowers the dog gently onto the stone steps, then takes the mother's hand, both stepping together toward the entrance, the leash now slack, the dog standing close beside them. Medium wide shot."), "He reaches the clinic doorway, lowers the dog gently onto the stone steps, the leash now slack, the dog standing close beside them. Medium wide shot.");
  assert.equal(f("He puts the cup on the table, then wraps the scarf around his neck. Medium shot."), "He puts the cup on the table. Medium shot.");
  for (const x of ["She opens the box, then hands the ring to the boy.", "He steps closer to the well, bends his knees, and lowers his torso as the rope slackens, then reaches down with both hands.", "He walks to the door, then opens it slowly.", "The master lifts the sword, then puts it down."]) assert.equal(f(x), x);
});

test("dışarıdan dönen kuş camı dış pervazdan tıklatır; içerideki, ötüşen ve dış pervazı yazılan kuşa dokunulmaz (365. deneme)", () => {
  const ODA = "Interior of a cozy wooden room with a large window. The bowl lies on the left.", BAHCE = ["Elsewhere, in the rainy garden", "It hides under a leaf."], CALAN = "The canary perches on the window sill and pecks at the glass. It waits.";
  const f = (dunya, ...s) => camiCalan({ karakter: "a small canary", dunya, sahneler: s.map(([yer, prompt]) => ({ yer, prompt })) }).sahneler.at(-1).prompt;
  assert.equal(f(ODA, BAHCE, ["", CALAN]), "The canary perches on the outer windowsill just outside the closed window glass and pecks at the glass. It waits.");
  assert.equal(f(ODA, ["", "It sits on the perch."], ["", CALAN]), CALAN);
  assert.equal(f("A narrow street with a tall window.", BAHCE, ["", CALAN]), CALAN);
  for (const x of ["The canary perches on the window sill and sings.", "The canary perches on the outer sill of the window and pecks at the glass."]) assert.equal(f(ODA, BAHCE, ["", x]), x);
});

test("\"X'in Y'si\" konusunda işi yapan Y'dir: atletin rehberi, askerin köpeği; kaybolan kız, okulun köpeği ve \"altın kızı\" kural dışıdır (366. deneme)", () => {
  const REHBER = "Görmeyen atletin rehberi finalde ayağı burkulduğu hâlde ipi bırakmıyor";
  for (const [konu, ad] of [[REHBER, "atletin rehberi"], ["Savaştan dönen askerin köpeği onu tanıyor", "askerin köpeği"], ["apartman görevlisinin kızı doktor oldu", "görevlisinin kızı"], ["Kralın oğlu çobanla yer değiştiriyor", "kralın oğlu"]]) { assert.equal(isiYapan(konu)?.ad, ad, konu); assert.match(isiSatiri(konu), /kahraman odur/, konu); }
  for (const konu of ["Balıkçının kızı denizde kayboluyor", "okulun köpeği öğrencileri karşılıyor", "altın kızı buldu", "Kadın pilotun oğlu", "Babasının kızı", "uzun boylu kızı", "Atletin rehberi hakkında bilgi ver", "Yaşlı balıkçı fırtınada tekneyi kurtarıyor", ""]) { assert.equal(isiYapan(konu), null, konu); assert.equal(isiSatiri(konu), "", konu); }
  const emir = ozneyiDuzelt({ kisiler: [{ ad: "atlet", gorunus: "" }], olaylar: ["atletin ayağı burkulur.", "atlet ipi bırakmaz."], son: "Atlet ayağı burkulmasına rağmen ipi bırakmaz." }, REHBER);
  assert.deepEqual(emir.olaylar, ["Atletin rehberinin ayağı burkulur.", "Atletin rehberi ipi bırakmaz."]);
  assert.equal(emir.son, "Atletin rehberi ayağı burkulmasına rağmen ipi bırakmaz."); assert.deepEqual(emir.kisiler.map((x) => x.ad), ["atletin rehberi", "atlet"]); assert.equal(emir.ozet, `${REHBER}.`);
  // Savaştan dönen gerçekten askerdir, köpek zaten yazılıdır; konuda böyle bir söz yoksa iş emri olduğu gibi döner.
  const asker = { kisiler: [{ ad: "asker" }, { ad: "köpek" }], olaylar: ["Asker savaştan döner.", "Köpeği onu tanır."], son: "" };
  assert.equal(ozneyiDuzelt(asker, "Savaştan dönen askerin köpeği onu tanıyor"), asker); assert.equal(ozneyiDuzelt(asker, "Yaşlı balıkçı fırtınada"), asker); assert.equal(ozneyiDuzelt(null, REHBER), null);
  assert.equal(ozneyiDuzelt({ olaylar: "bozuk", son: 5 }, REHBER).son, 5);
});

test("kucaktaki bebek ana eşyanın adıyla ya da 'bundle' diye geçince bebek olarak yazılır; bez bebek, bebek arabası ve kendi adı olan bebek değişmez (33, 369. denemeler)", () => {
  const yaz = (olay, prompt, ek = {}) => kucaktakiBebek({ karakter: "A man in his late 40s, wearing a navy jacket", ikinci: null, ucuncu: null, nesne: { ad: "the baby tag", tarif: "a small metal tag" }, sahneler: [{ olay, prompt }], ...ek }).sahneler[0].prompt;
  const ENKAZ = "He crawls through the narrow gap between concrete slabs, both of his arms wrapped around the baby tag as he lifts the bundle. Dust fills the air. Waist-up shot.";
  assert.equal(yaz("Enkazda itfaiyeci, battaniyeye sarılı bebeği dikkatle yukarı kaldırır.", ENKAZ), "He kneels in the narrow gap between concrete slabs, lifting a small baby wrapped in a thick grey blanket in both arms. Dust fills the air. Waist-up shot.");
  assert.match(yaz("Bebek kucağında karda koşar.", "He runs through the snow, both of his arms wrapped around the baby tag. Waist-up shot."), /snow, holding a small bundled baby in both arms\./);
  assert.match(yaz("Paltosunu çıkarıp bebeği içine sarar.", "He pulls his wool coat open, wrapping the fabric around the tiny bundle. His eyes stay on the shivering shape. Close-up."), /around a small baby\. His eyes stay on the small baby\./);
  for (const olay of ["Kadın bez bebeği sıkıca tutar.", "Adam bebek arabasını kaldırır.", "Kız bebek künyesini uzatır.", "Adam kutuyu kaldırır."]) assert.equal(yaz(olay, ENKAZ), ENKAZ, olay);
  const ADLI = "He lifts the bundle as the baby sleeps. Waist-up shot.";
  assert.equal(yaz("Adam bebeği kaldırır.", ADLI), ADLI);
  assert.equal(yaz("Adam bebeği kaldırır.", ENKAZ, { ikinci: { ad: "the baby", tarif: "a newborn baby in a white cap" } }), ENKAZ);
});

test("penguenin ayağı perdeli, kanadı yüzgeçtir, kartalın pençesi kalır; sağı solu iki kez kuran dünyadan yineleyen düzen düşer (370. deneme)", () => {
  const P = { ikinci: null, ucuncu: null, sahneler: [{ prompt: "It waddles across the ice. Wide shot." }] };
  const t = (karakter) => perdeliAyak({ ...P, karakter }).karakter;
  assert.equal(t("A penguin with two feathered wings folded against its body, standing on two taloned feet"), "A penguin with two short stiff flippers folded against its body, standing on two webbed feet");
  assert.equal(t("A plump duck with two feathered wings and taloned feet"), "A plump duck with two feathered wings and webbed feet");
  for (const x of ["A golden eagle with two feathered wings and taloned feet", "A man in his 40s with a penguin badge and clawed feet on his slippers"]) assert.equal(t(x), x);
  const d = (dunya) => ikiDuzen({ ...P, dunya }).dunya;
  const KIYI = "The Antarctic coastline lies on the left, the icy shelf stands on the right.";
  assert.equal(d(`${KIYI} The frozen ocean lies on the left, the ice shelf stands on the right. The ground is hard ice.`), `${KIYI} The ground is hard ice.`);
  const AYRI = `${KIYI} The wooden hut lies on the left, the flag stands on the right. The ground is hard ice.`;
  assert.equal(d(AYRI), AYRI);
});

test("odun bacaya değil ocağa atılır, ateş ocakta yanar; tüten baca ve temizlenen baca değişmez (371. deneme)", async () => {
  const { ocagaOdun } = await import("../video/telegram/anlasilir.js");
  const yaz = (olay, seslendirme = "") => ocagaOdun({ sahneler: [{ olay, seslendirme }] }).sahneler[0];
  const x = yaz("Değirmenci yandaki evin bacasına odun atarak ateşi yakar.", "Değirmen dönmezse köydeki tek bacanın ateşi sönecekti.");
  assert.equal(x.olay, "Değirmenci yandaki evin ocağına odun atarak ateşi yakar."); assert.equal(x.seslendirme, "Değirmen dönmezse köydeki tek ocağın ateşi sönecekti.");
  assert.equal(yaz("Nine bacaya iki kütük atar.").olay, "Nine ocağa iki kütük atar.");
  for (const o of ["Leylek bacaya dal taşıyıp yuva yapar.", "Usta bacasına merdiven dayar.", "Bacanın dumanı göğe yükselir.", "Kedi bacaya çıkar."]) assert.equal(yaz(o).olay, o);
});

test("genel adla başlayan işte kahraman başka hâlde geçiyorsa işi konudaki öteki kişi yapar: \"Adam diz çöker ... babanın avcuna bırakır\" (374. deneme)", async () => {
  const { otekininIsi } = await import("../video/telegram/anlasilir.js");
  const yaz = (konu, olay) => otekininIsi({ sahneler: [{ olay }] }, konu).sahneler[0].olay, ISTASYON = "askerden dönen oğlunu istasyonda tanıyamayan baba";
  assert.equal(yaz(ISTASYON, "Adam diz çöker, cebinden çocuğun eski oyuncağını çıkarıp babanın avcuna usulca bırakır."), "Oğlu diz çöker, cebinden çocuğun eski oyuncağını çıkarıp babanın avcuna usulca bırakır.");
  assert.equal(yaz(ISTASYON, "Genç asker babasının kayan atkısını düzeltir."), "Oğlu babasının kayan atkısını düzeltir.");
  assert.equal(yaz("yıllar sonra kızını bulan anne", "Kadın annenin elini tutar."), "Kızı annenin elini tutar.");
  // Kahramanın kendi işi, öteki kişinin adıyla yazılmış iş ve iki yakını olan konu olduğu gibi kalır.
  for (const [konu, olay] of [[ISTASYON, "Yaşlı baba peronda bekler."], [ISTASYON, "Adam kalabalığın arasından geçer."], [ISTASYON, "Oğlu babanın elini tutar."], [ISTASYON, "Adam oğlunu görünce babanın çantasını bırakır."],
    ["kızını arayan adam", "Adam adamın elini sıkar."], ["babasını arayan çocuk", "Çocuk çocuğa bakar."], ["oğlunu ve kızını bekleyen baba", "Adam babanın elini tutar."], ["fırında çalışan baba", "Adam babaya ekmek uzatır."]]) assert.equal(yaz(konu, olay), olay, olay);
});

test("giysinin renk ölçüsü tarife geçmez, eşya kalır; yaması ana eşya olan uçurtma her sahnede aynı görünür (2 Ocak 18:00)", () => {
  const r = (x) => renkNotsuz(film("He runs.", { karakter: x })).karakter;
  assert.equal(r("A man, wearing a single teal shirt with a crisp white collar, and worn boots; the shirt is the only non-natural colour in his outfit."), "A man, wearing a single teal shirt with a crisp white collar, and worn boots.");
  assert.equal(r("A man in dark trousers; a single deep violet silk tie provides the only distinct color"), "A man in dark trousers; a single deep violet silk tie");
  assert.equal(r("A man in worn boots; his single distinctive color is a deep ochre scarf wrapped loosely around his neck"), "A man in worn boots; a deep ochre scarf wrapped loosely around his neck");
  for (const x of ["A man wearing a coat of many colors, a red cap", "A woman who gives a red scarf to the boy"]) assert.equal(r(x), x);
  const X = ["He kneels in the shade, pressing a torn piece of teal cloth onto the kite's rip.", "He grips the kite's frame, threading the teal patch with a thin needle.", "He lifts the repaired kite, running toward the open sky as the kite climbs."];
  const yama = { ad: "the kite patch", tarif: "a small square of teal fabric, palm-sized, sewn onto the kite's sail" };
  const y = tarifsizEsya(film(X, { nesne: yama }), "ressam yırtılan uçurtmayı gömleğinden kestiği kumaşla yamalar");
  for (const s of y.sahneler) assert.match(s.prompt, /plain cream diamond-shaped kite/);
  assert.match(y.sahneler[0].prompt, /onto the plain cream diamond-shaped kite's rip/);
  assert.match(tarifsizEsya(film(X, { nesne: { ...yama, tarif: "a small square of white cloth" } }), "yırtılan uçurtma").sahneler[0].prompt, /plain red diamond-shaped kite/);
  const kendisi = film(X, { nesne: { ad: "the kite", tarif: "a cream paper kite with a long tail" } });
  assert.deepEqual(tarifsizEsya(kendisi, "uçurtma"), kendisi);
});

test("yeniden yazılan söz filmde olmayan hayvan, figür ya da resim getiremez (2 Ocak 18:00)", async () => {
  const { sozeGiren } = await import("../video/telegram/anlasilir.js");
  const FILM = ["Ressam yırtılan uçurtmayı gömleğinden kestiği kumaşla yamalar.", "Ressam uçurtmayı gökyüzüne bırakır.", "Tamir edilen uçurtma gökyüzüne yükseldi, oğlumun gülüşüyle sonsuz!"];
  assert.equal(sozeGiren("Uçurtma yükselirken gömleğindeki çocuk figürü rüzgarda dalgalanıyor!", FILM), "figürü");
  assert.equal(sozeGiren("Uçurtmayı yaşlı bir köpek yakaladı!", FILM), "köpek");
  assert.equal(sozeGiren("Duvardaki resmi annesi yapmıştı!", FILM), "resmi");
  for (const x of ["Yamalı uçurtma bulutların yanına yükseldi!", "Oğlu uçurtmayı ipinden yakaladı!", "Kızıl kumaş gökyüzünde dalgalandı!"]) assert.equal(sozeGiren(x, FILM), "", x);
});

test("son söz neden diye işin kendisini söyleyemez: \"bileğini tutması gerekiyordu\" (375. deneme)", async () => {
  const { bosGerekce } = await import("../video/telegram/anlasilir.js");
  const s = (...x) => x.map((seslendirme) => ({ olay: "x", seslendirme })), soru = "Büyük kardeş neden kardeşinin bileğini bu kadar sert tutuyor?";
  assert.ok(bosGerekce({ soru }, s("Fırtına çıktığında büyük kardeş küçük kardeşin bileğini bırakmadı!", "Peki, bu sert tutuş canını mı yakıyordu?", "Çünkü büyük olan kardeşin bileğini sıkıca tutması gerekiyordu.")));
  for (const son of ["Çünkü yolun bir yanı uçurumdu!", "Gerçek sadakati kimin sunduğunu test etmek gerekiyordu.", "Çünkü yükün içindeki oyuncağı koruması gerekiyordu.", "Çünkü çantasını tutması gerekiyordu."]) assert.equal(bosGerekce({ soru }, s("Fırtına çıktı!", "Neden bırakmıyor?", son)), "", son);
});

test("iki kardeş koşuyorsa karede ikisi de vardır; ayrılan, zaten yazılan ve eşya olan çift kalır (375. deneme)", async () => {
  const { ikisiOzne } = await import("../video/telegram/anlasilir.js");
  const p = (olay, prompt, seslendirme = "") => ({ karakter: "A man in his late 20s with short dark brown hair, wearing a navy jacket", dunya: "A mountain path", ikinci: { ad: "the little brother", tarif: "a 7-year-old boy" }, sahneler: [{ olay, prompt, seslendirme }] });
  const y = (...x) => ikisiOzne(p(...x)).sahneler[0].prompt;
  assert.equal(y("Dağda yürüyen iki kardeş aniden koşmaya başlar.", "Frantic, he runs down the path. A wide shot follows him.", "Büyük kardeş küçüğün bileğini bırakmadı!"), "Frantic, he runs down the path. The little brother runs right beside him, holding hands. A wide shot follows him.");
  assert.equal(y("İki kardeş kayaya oturur.", "He sits on the rock. Medium shot."), "He sits on the rock. The little brother sits right beside him. Medium shot.");
  for (const [o, m] of [["İki kardeşten büyüğü ağaca çıkar.", "He climbs the tree."], ["İki kardeş kayaya oturur.", "They sit on the rock."], ["İki kardeş kayaya oturur.", "He sits on the rock. His little brother sits near him."], ["İki elma masada durur.", "He looks at the apples."], ["Ağabey koşar.", "He runs down the path."]]) assert.equal(y(o, m), m);
});

test("yola inen yağmur baldıra gelir, bele değil; derede yürüyen derindedir (375. deneme)", async () => {
  const { yoldakiSu } = await import("../video/telegram/anlasilir.js");
  const y = (olay, prompt) => yoldakiSu({ karakter: "A man", dunya: "A mountain path", sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  assert.equal(y("Şiddetli yağmur taş yolu dereye çevirirken adam çocuğu tutar.", "Waist-deep in the rushing water of the transformed path, he grabs the boy. The water swirls around his waist."), "Shin-deep in the rushing water of the transformed path, he grabs the boy. The shallow water runs around his shins.");
  for (const [o, m] of [["Çocuk derede yürür.", "Waist-deep in the stream, he walks."], ["Sel sokağı basar.", "Waist-deep in the flood, he walks."]]) assert.equal(y(o, m), m);
});

test("tutunulan ya da üstünde durulan korkuluk, merdiven, iskele dünyada da yazılıdır; zaten yazılan, başka yerde geçen ve mecaz kalır (denetim, 251. tur)", async () => {
  const { tutulanYer } = await import("../video/telegram/anlasilir.js");
  const y = (dunya, prompt, ek = {}) => tutulanYer({ dunya, sahneler: [{ prompt, ...ek }] }).dunya.slice(dunya.length);
  assert.equal(y("A sunny village lane. The stone stairs stand on the left.", "His daughter slides down the iron railing."), " An iron railing runs along the stairs.");
  assert.equal(y("The stormy sea lies on the left. The deck is wet.", "He grips the railing."), " A railing runs along the edge of the deck.");
  assert.equal(y("A cozy neighborhood with tiled houses.", "He climbs the shaky wooden ladder."), " A wooden ladder leans against the wall, its feet on the ground.");
  assert.equal(y("A cozy neighborhood with tiled houses.", "He climbs the swaying rope ladder."), " A rope ladder hangs straight down along the wall.");
  assert.equal(y("The windy cliffside stands on the right.", "He climbs the wooden scaffolding."), " Wooden scaffolding stands firmly against the cliff.");
  assert.equal(y("Interior of a massive clock tower with gears.", "He climbs the swaying iron spiral staircase."), " An iron spiral staircase rises along the back wall.");
  for (const [d, m, ek] of [["A sunny village lane. The stone stairs stand on the left.", "She climbs the stairs."], ["A cozy neighborhood with tiled houses.", "He climbs the wooden ladder.", { yer: "Inside a barn" }], ["A cozy neighborhood with tiled houses.", "He climbs the hill and looks at the ladder."], ["A cozy neighborhood with tiled houses.", "He leans on the table."]]) assert.equal(y(d, m, ek), "");
});

test("84. paket: kervanın önünde yürüyen kahramanın arkasında kervan vardır, yük devenin sırtındadır", async () => {
  const { kervanBasi } = await import("../video/telegram/anlasilir.js");
  const p = (olay, prompt, ek = {}) => ({ karakter: "A man in his late 40s, sturdy build, in a cream cotton tunic.", dunya: "The desert.", nesne: { ad: "the gold dust bags", tarif: "coarse tan pouches" }, sahneler: [{ olay, prompt }], ...ek });
  const yaz = (...a) => kervanBasi(p(...a)).sahneler[0].prompt;
  const YURUR = "He walks through the dunes, both of his arms wrapped around the gold dust bags. Soft light. A three-quarter front tracking shot, eye-level.";
  const x = yaz("Kral dev kervanın önünde, develerin sırtındaki altın tozu keselerini kontrol ederek yürür.", YURUR);
  assert.match(x, /one hand resting on the gold dust bags tied to the camel beside him\. Soft light\. Behind him a long line of loaded camels walks in single file\. A three-quarter/);
  assert.doesNotMatch(x, /arms wrapped/);
  assert.match(yaz("Tüccar kervanıyla birlikte çölü geçer.".replace("geçer", "geçiyor"), YURUR), /arms wrapped around the gold dust bags/); // yük devede denmiyorsa kucağında kalır
  const BOS = "He rests in the shade of the wall. A medium shot, eye-level.";
  for (const olay of ["Yolcu kervansarayın önünde bekler.", "Kral şehir kapısında altın dağıtır.", ""]) assert.equal(yaz(olay, BOS), BOS, olay);
  assert.equal(yaz("Kral kervanın önünde yürür.", "He leads the camels across the sand. A wide shot."), "He leads the camels across the sand. A wide shot.");
  assert.match(kervanBasi(p("Kız kervanın önünde yürür.", "She walks ahead. A wide shot.", { karakter: "A girl of about ten in a red dress." })).sahneler[0].prompt, /Behind her a long line/);
  const hayvan = p("Köpek kervanın önünde koşar.", "It runs ahead. A wide shot.", { karakter: "A small brown dog with floppy ears." });
  assert.equal(kervanBasi(hayvan), hayvan);
});

test("84. paket: yağmurda verilen şemsiye açıktır, ıslak palto renk değiştirmez, son karede okunan ad açıklanır", async () => {
  const { acikSemsiye, rengiKalir, yersizIslak, aciklanmayan } = await import("../video/telegram/anlasilir.js");
  const YAGMUR = "Urban street corner. Heavy rain falls from a twilight sky.", semsiye = (prompt, olay = "", dunya = YAGMUR, tarif = "a large black umbrella") => acikSemsiye({ dunya, nesne: { ad: "the umbrella", tarif }, sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  assert.equal(semsiye("She walks toward the stranger, handing him the umbrella with both hands."), "She walks toward the stranger, handing him the open umbrella with both hands.");
  assert.equal(semsiye("He stands under the large black umbrella, looking up."), "He stands under the open large black umbrella, looking up.");
  assert.equal(semsiye("He carries an umbrella through the crowd."), "He carries an open umbrella through the crowd.");
  for (const [m, ...ek] of [["She holds the closed umbrella."], ["He opens the umbrella with a click, then holds the umbrella up."], ["She holds the umbrella handle tightly."], ["He holds the umbrella.", "Adam kırık şemsiyeyi tutar."], ["He holds the umbrella.", "", "A sunny street."], ["He holds the umbrella.", "", YAGMUR, "a folded red umbrella"], ["He holds a paper umbrella."]]) assert.equal(semsiye(m, ...ek), m, m);
  const iki = acikSemsiye({ dunya: YAGMUR, sahneler: [{ olay: "", prompt: "The wind turns the umbrella inside out." }, { olay: "", prompt: "He holds the umbrella over her." }] }).sahneler[1].prompt;
  assert.equal(iki, "He holds the umbrella over her.");

  const renk = (prompt) => rengiKalir({ dunya: YAGMUR, sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(renk("She is completely drenched, her cobalt blue coat now a deep navy."), "She is completely drenched, her cobalt blue coat heavy with water.");
  for (const m of ["He spills paint, his white shirt now red.", "Drenched, she clutches her navy coat.", "Rain falls on her coat, now heavy."]) assert.equal(renk(m), m);

  const islak = (olay, prompt) => yersizIslak({ dunya: YAGMUR, sahneler: [{ olay, prompt }] }).sahneler[0].prompt;
  assert.match(islak("Genç kız, yağmurun başladığı an şemsiyesini yabancının eline bırakır.", "Soaked, she walks toward the stranger, handing him the umbrella."), /^She walks/);
  for (const [o, m] of [["Kız yağmurda koşar.", "Soaked, she runs down the street."], ["Sırılsıklam kız şemsiyesini verir.", "Soaked, she hands him the umbrella."]]) assert.equal(islak(o, m), m);

  const film = (olay, ...soz) => aciklanmayan({ sahneler: [...soz.slice(0, -1).map((s) => ({ olay: "Kız yürür.", seslendirme: s })), { olay, seslendirme: soz.at(-1) }] });
  const SON = "Kız yürürken yabancı şemsiyenin sapındaki eski ismi fark ederek şaşkınlıkla bakakalır.";
  assert.equal(film(SON, "Kız, şemsiyesini tanımadığı birine bıraktı!", "Şemsiyeyi, yağmurda kalan yabancıyı korumak için bıraktı."), SON);
  assert.equal(film(SON, "Kız, şemsiyesini tanımadığı birine bıraktı!", "Saptaki ad, yıllar önce kaybettiği kız kardeşinindi."), "");
  assert.equal(film("Dede kavanozun altındaki notu okur ve gülümser.", "Dede her gün bir kavanoz bal bırakırdı!", "Notta yalnız iki söz vardı: afiyet olsun."), "");
  for (const olay of ["Kız denizi görür ve güler.", "Adam adımını atar, kapıyı bulur.", "Çocuk kayıp köpeğini bulur."]) assert.equal(film(olay, "Kız yola çıktı!", "Sonunda vardı."), "", olay);
});

test("85. paket: çoğul tarif edilen eşyanın biri kullanılıyorsa kare de birini gösterir; hepsi, çift eşya ve başka şeyin tekliği değişmez (378. deneme, çay poşeti)", async () => {
  const { birTanesi } = await import("../video/telegram/anlasilir.js");
  const f = (ad, ...o) => ({ nesne: { ad }, sahneler: o.map(([olay, prompt]) => ({ olay, prompt })) }), y = (p) => birTanesi(p).sahneler.map((x) => x.prompt);
  const kese = y(f("the small silk tea bags", ["Kadın küçük ipek keselere dokunur.", "She reaches for the small silk tea bags."], ["Kadın, ipek keseyi hiç açmadan fincanın içine bırakır.", "She drops the small silk tea bags directly into the steaming hot water."]));
  assert.deepEqual(kese, ["She reaches for the small silk tea bags.", "She drops one of the small silk tea bags directly into the steaming hot water."]);
  assert.equal(y(f("the flour sacks", ["Adam çuvalları taşır.", "He lifts the flour sacks."], ["Adam çuvalı açar.", "He opens the flour sacks."]))[1], "He opens one of the flour sacks.");
  for (const p of [
    f("the small buttons", ["Kediler uyur, düğmeler yerde.", "He sits."], ["Kadın kediyi sever, düğmeleri toplar.", "She holds the small buttons."]),
    f("the small buttons", ["Düğmeler yerde.", "He sits."], ["Adam her düğmeyi yerine koyar.", "He places the small buttons on the coat."]),
    f("the binoculars", ["Dürbünler masada.", "He sits."], ["Dürbünü kaldırır.", "He raises the binoculars."]),
    f("the silver key", ["Anahtarlar masada.", "He sits."], ["Anahtarı kaldırır.", "He raises the silver key."]),
    f("the flour sacks", ["Adam tepeye bakar.", "He sits."], ["Adam çuvalı açar.", "He opens the flour sacks."]),
  ]) assert.equal(birTanesi(p), p, p.nesne.ad);
});

test("85. paket: buluş filminde eşya konunun adıyla çizilir, herkesin baktığını söyleyen sözün karesinde bakanlar görünür (379. deneme, ilk cep telefonu)", async () => {
  const { bulusunEsyasi, bakanlarGorunur } = await import("../video/telegram/anlasilir.js"), K = "Medium wide shot, eye-level, the whole face and both hands in the frame.";
  const f = (prompt, ad = "the cream-colored brick-sized device", tarif = "a massive cream-colored plastic device, with several thick black buttons") => ({ dunya: "New York sidewalk in 1973.", nesne: { ad, tarif }, sahneler: [{ olay: "Mühendis cihazı kaldırır.", seslendirme: "Mühendis herkesin şaşkın bakışları altında duruyordu!", prompt }] });
  const p = f(`He lifts the cream-colored brick-sized device toward his ear. The heavy device stays steady. ${K}`), y = bulusunEsyasi(p, "ilk cep telefonu");
  assert.deepEqual(y.nesne, { ad: "the cream-colored brick-sized mobile phone", tarif: "a massive cream-colored plastic mobile phone with a short black antenna, with several thick black buttons" });
  assert.equal(y.sahneler[0].prompt, `He lifts the cream-colored brick-sized mobile phone toward his ear. The heavy mobile phone stays steady. ${K}`);
  assert.equal(bulusunEsyasi(f(`He turns the wooden machine. ${K}`, "the wooden machine", "a tall wooden machine with a screw"), "matbaanın icadı").nesne.ad, "the wooden printing press");
  // Buluşu anlatmayan konu, adı zaten belli eşya ve başka iş gören makine değişmez.
  for (const [q, konu] of [[p, "telefonunu kaybeden adam"], [p, "ilk aşk"], [f("He lifts the telephone.", "the black telephone", "a heavy black telephone"), "telefonu kim buldu"], [f("He lifts the device.", "the strange device", "a strange device wired to a radio"), "ilk telefon"]]) assert.equal(bulusunEsyasi(q, konu), q, konu);
  const b = (prompt, seslendirme) => bakanlarGorunur({ sahneler: [{ olay: "", seslendirme, prompt }] }).sahneler[0].prompt;
  assert.equal(b(`She lifts the box. Her jaw tightens. ${K}`, "Herkes ona bakıyordu!"), `She lifts the box. Several people in the background turn their heads to look at her. Her jaw tightens. ${K}`);
  for (const [x, soz] of [[`He lifts the box. Pedestrians stop and stare. ${K}`, "Herkes ona bakıyordu!"], [`He lifts the box. Dust rises. ${K}`, "Herkes onu bir taş sanıyordu!"], [`He lifts the box. Dust rises. ${K}`, "Adam herkesten önce uyandı."], [`The lamp glows. Dust rises. ${K}`, "Herkes ona bakıyordu!"]]) assert.equal(b(x, soz), x, soz);
});
