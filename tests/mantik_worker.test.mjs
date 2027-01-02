// İlk H100 denemesinin (30 Aralık 2026, alz5c0g9) dört hikâye kusuru: zehirli iş, geri gelen kırık şişe, filmde olmayan soru, sönük fenerin ışığı.
import assert from "node:assert/strict";
import { readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { pathToFileURL } from "node:url";
import { ikisiKalir, kisininUzvu, baslayanHava, adiylaKadraj, bedeninIzi, hayvanBedeni, kahramaninIsi, karesizIsSahibi, gitmisSozsuz, kisitliSoz, aletiGorunmeyen, degisenHal, esyaDurusu, isiKarisan, tekHayvanAdi, bosunaIceri, tekElden, direksiyonda, surusSatiri, yanOzelAdi, finaliKoru, buharsizNefes, elindekiNesne, adiylaAnilan, duzgunTarif, yasliAdam, tekMalzeme, bacakKadraji, dinenHava, ipucuGecKalan, ipucuGorunmeyen, ipucuSatiri, geriGelen, guvertede, hayvanEsyasi, hayvanKadraji, hayvaninAdi, ipliksiz, kamerasiz, kimyasalli, kirilanEsya, kisisiDusen, kisitliKonu, esyaninAdi, devKaldiran, sariliUcan, parcaPlani, sonukLamba, sorulupGorunmeyen, takiliCark, tarzKopyasiz, tekMercek, yatanYer, sayiliCogul, dusmusHali, verilenParca, yananLamba, yanindaOlan, yansiyanIsik, yonsuzDuran } from "../video/telegram/mantik.js";
import { karisikKonu, sartliIsler } from "../video/telegram/konu.js";

const KAYNAK = new URL("../video/telegram/cloudflare_worker.js", import.meta.url);
const kopya = join(tmpdir(), `mantik_worker_${process.pid}.mjs`);
writeFileSync(kopya, readFileSync(KAYNAK, "utf8").replace(/from "\.\//g, `from "${new URL("./", KAYNAK).href}`) + "\nexport { paketDogrula, goruntuIstegi, hikayeOku, takimKonusu, konuJurisi, TARZLAR, GERI_GELEN, insanFilmi };\n");
const { paketDogrula, goruntuIstegi, hikayeOku, takimKonusu, konuJurisi, TARZLAR, GERI_GELEN, insanFilmi } = await import(pathToFileURL(kopya).href).finally(() => rmSync(kopya, { force: true }));

const KONU = "Yaşlı demirci, ocağındaki alevi söndürmemek için kükürt şişesiyle mendili tek hamlede sarmalayıp şişeyi kırarak son damla yanan kükürdü tencerenin altına itti.";
const DEMIRCI = "A weathered old blacksmith in his late seventies, lean and slightly stooped, deep-set brown eyes, a thin white beard, wearing a coarse charcoal wool shirt with a high collar, a faded brown leather apron, rough brown trousers and sturdy black leather boots";
const DUNYA = "Interior of a modest stone forge, the floor a dark packed earth dusted with ash, walls of rough gray stone with iron hooks and a single brass lantern hanging unlit on its hook; The pot lies on the left, the forge stands on the right; soft amber light filters through a small high window";
const SISE = { ad: "the sulfur bottle", tarif: "a short thick glass bottle, deep amber, with a single cracked seam, palm-sized, its surface dull from heat" };
const SOZLER = ["Demirci, elindeki mendille neden kükürt şişesini ateşe doğru fırlattı?", "Bu tehlikeli hamle, ocaktaki son alevi kurtarmak içindi!", "Sabah köy yine onun dövdüğü nallarla yola çıktı."];
const SAHNELER = [
  "He lifts the sulfur bottle, wrapped in a cloth, from the bench and walks deliberately toward the glowing forge, shoulders straining. A close-up handheld shot follows him, 50mm lens.",
  "He snaps the bottle in one swift motion, crushing it against the iron rim of the forge. The sulfur sizzles on the coals. A waist-up medium tracking shot at eye level moves alongside him.",
  "He steps forward, planting both feet on the floor, then pours the remaining sulfur vapor from the broken bottle onto the coals, arms extending. A waist-up medium shot follows his gaze, while soft lantern light reflects off the pot's surface.",
];
const ARA = "The bottle trembles as sparks strike its side. Macro insert shot of the sulfur bottle, deep amber glass with a cracked seam, eye-level, shallow depth of field, gentle push-in.";
const paket = (sahneler = SAHNELER, ek = {}, ara = ARA) => ({
  baslik: "Yaşlı demirci sönmekteki ocağı nasıl canlandırdı?", aciklama: "Yaşlı bir demirci ocağının son alevini korumaya çalışıyor. Siz olsanız ne yapardınız?", ilk_yorum: "O ocağın başında siz ne yapardınız?", anlatici: "sinematik",
  karakter: DEMIRCI, ikinci: null, nesne: SISE, dunya: DUNYA,
  kurgu: { kahraman: "yaşlı demirci", amac: "ocağı canlı tutmak", engel: "sönen alev", donus: "şişeyi ocakta kırar", final: "ocak yeniden yanar" },
  sahneler: sahneler.map((prompt, i) => ({ yer: "", prompt, ara: i === 1 ? ara : "", seslendirme: SOZLER[i] })),
  ...ek,
});
const olc = (p, istek) => paketDogrula(p, 3, TARZLAR.duygu, "Yaşlı demirci ocağındaki son alevi söndürmemek için uğraşır", istek);

test("kimyasalı yenen, içilen ya da ilaç olan şeye katan cümle tanınır; yalnız biri geçiyorsa ya da katılması önleniyorsa dokunulmaz", () => {
  for (const x of [
    KONU, "Kükürt, tenceredeki o şifalı karışımı kaynatmak için tek çareydi.", "Aşçı çorbaya çamaşır suyu döküp rengini açar.", "Şifacı kadın cıvayı şuruba damlatır.", "Genç simyacı zehri şerbete katıp kralı iyileştirir.",
  ]) assert.ok(kimyasalli(x), x);
  for (const x of [
    "Kükürt ocağında göçükte kalan madenci, son feneriyle arkadaşını çıkarır.", "Zehirli yılanı bebeğin süt kabından uzaklaştıran çoban köpeği", "Yılan zehriyle baygın düşen çobana dağın öbür yanından ilaç yetiştiren çocuk",
    "Kükürtlü kaplıcada şifa arayan yaşlı kadın", "Kükürt kokulu mağarada ilaç kutusunu arayan dağcı", "Cıva gibi bir çocuk fırından ekmek kapıp kaçar", "Bulaşıkçı, dibi tutmuş tencereyi deterjanla ovar",
    "Çorbaya zehir katıldığını gören çırak, kral içmeden tencereyi devirir.", "Kahve lekesine çamaşır suyu döken terzi gelinliği kurtarır", "Benzini biten kamyoncu, köylünün verdiği ekmeği paylaşır",
    "Zehir gibi soğukta çorba dağıtan kadın, son kaseyi köpeğe verir", "Yemek masasının altına saklanan çocuk cıva dolu termometreyi kırar", "Ressam tinerle fırçasını temizler. Kedi sütünü içer.",
  ]) assert.equal(kimyasalli(x), "", x);
});

test("kırılan şişe sonraki sahnede kullanılırsa kusurdur ve sağlam tarifi o sahneye yazılmaz; kırıldığı sahnenin ara planı yalnız parçalarını gösterir", () => {
  const p = olc(paket());
  assert.deepEqual(p.nerede[GERI_GELEN], [{ no: 3, soz: "the broken bottle" }]);
  assert.deepEqual(p.sahneler.map((x) => x.prompt.includes("Key object: the sulfur bottle")), [true, true, false]);
  const [ara] = p.ara_cekimler;
  assert.equal(ara.sahne, 2);
  assert.match(ara.prompt, /Macro insert shot of the deep amber glass shards, sharp broken edges/);
  assert.ok(!/\bbottle\b/.test(ara.prompt), ara.prompt);
  // Yerde duran parçalar kusur değildir, parçaları anlatan ara plan yazıldığı gibi kalır.
  const parcali = "Sparks whip over the broken pieces of the bottle on the coals. Macro insert shot of the glowing amber splinters, eye-level, shallow depth of field, gentle push-in.";
  const iyi = olc(paket([SAHNELER[0], SAHNELER[1], "He pumps the bellows with both arms, boots braced among the shards of the bottle. A waist-up medium shot follows him at eye level."], {}, parcali));
  assert.ok(!iyi.kusurlar.includes(GERI_GELEN), iyi.kusurlar.join());
  assert.match(iyi.ara_cekimler[0].prompt, /Sparks whip over the broken pieces of the bottle/);
  assert.ok(!iyi.ara_cekimler[0].prompt.includes("Key object"), iyi.ara_cekimler[0].prompt);
  // Mert'in değiştirdiği tek sahnede onun dediği kalır.
  assert.ok(!olc(paket(), "şişeyi yeniden kullansın").kusurlar.includes(GERI_GELEN));
});

test("onarılan, başka olan ya da yalnız bir yanı kırılan eşya geri gelmiş sayılmaz", () => {
  const bak = (...x) => { const k = kirilanEsya(x); return k && x.slice(k.sahne + 1).map((y) => geriGelen(y, k)).join(""); };
  assert.equal(bak("The vase slips from her hands and shatters on the floor.", "She hugs the vase to her chest."), "the vase");
  assert.equal(bak("She burns the letter over the candle flame.", "She holds the letter to her heart."), "the letter");
  assert.equal(bak("The vase slips from her hands and shatters on the floor.", "She gathers the pieces of the vase, tears on her cheek."), "");
  assert.equal(bak("She smashes the oil jar against the wall.", "She lifts the water jar."), "");
  assert.equal(bak("He breaks the bottle against the hull.", "He raises the new bottle.", "He steps over the broken bottle."), "");
  for (const x of [
    ["The vase slips from her hands and shatters on the floor.", "She kneels and glues the vase with gold lacquer.", "She lifts the vase."],
    ["He snaps the lantern shut.", "He raises the lantern."], ["The bottle breaks the surface of the water.", "He grabs the bottle."], ["The boy breaks the bottle's wax seal.", "He tilts the bottle."],
    ["He breaks the bread in half.", "He eats the bread."], ["He breaks the glass case with his elbow.", "He raises the lamp."],
  ]) assert.equal(kirilanEsya(x), null, x[0]);
  assert.match(parcaPlani({ ad: "vase", sifat: "" }, "a tall round vase, white and glossy"), /Macro insert shot of the white ceramic shards/);
  assert.equal(parcaPlani({ ad: "cup", sifat: "paper" }), "", "kâğıt bardak parçalanmaz");
});

test("açılış sorusunun sorduğu iş filmde yoksa kusurdur; görünüyorsa, mecazsa ya da tanınmıyorsa değildir", () => {
  const kusuru = (p) => olc(p).kusurlar.find((k) => k.startsWith("açılış sözü kahramanın neden"));
  assert.match(kusuru(paket()), /"fırlattı"/);
  assert.equal(kusuru(paket([SAHNELER[0], "He hurls the bottle into the forge, shoulder whipping forward. Sparks burst over the rim. A waist-up medium tracking shot moves alongside him.", SAHNELER[1]])), undefined);
  assert.equal(sorulupGorunmeyen("Demirci neden şişeyi ateşe fırlattı?", ["The flickering fire casts dancing shadows on the walls", "He snaps the bottle"]), "fırlattı", "ışığın gölge düşürmesi fırlatmak değildir");
  assert.equal(sorulupGorunmeyen("Balıkçı neden son ağını denize attı?", ["Balıkçı ağını sandala çeker, ateş yakar."]), "attı");
  for (const [soz, ...olay] of [
    ["Balıkçı neden son ağını denize attı?", "Balıkçı ağı denize atar."], ["Kadın neden kendi evini yakıyor?", "Kadın meşaleyi çatıya tutar, saman tutuşur."], ["Kral neden tacını toprağa gömdü?", "He digs a hole and lays the crown inside."],
    ["Kadın neden kocasının kalbini kırdı?", "Kadın trene biner."], ["Adam neden kendini denize attı?", "Adam iskeleden atlar."], ["Çocuk neden çığlık attı?", "Çocuk geri çekilir."], ["Neden kimse ona yardım etmedi?", "Adam yürür."],
    ["Demirci şişeyi ateşe fırlattı!", "Demirci şişeyi kırar."], ["Demirci neden şişeyi ateşe fırlattı?", ""],
  ]) assert.equal(sorulupGorunmeyen(soz, olay), "", soz);
});

test("dünyası sönük fenerli filmde sahneyi fener aydınlatmaz; fener hikâyede yanıyorsa ışığı kalır", () => {
  assert.match(olc(paket()).sahneler[2].prompt, /while soft light reflects off the pot/);
  const [ilk, son] = sonukLamba(DUNYA, ["He lights the lantern with a match.", "Soft lantern light fills the forge."]);
  assert.deepEqual([ilk, son], ["He lights the lantern with a match.", "Soft lantern light fills the forge."]);
  assert.deepEqual(sonukLamba("a brass lantern on its hook", ["soft lantern light"]), ["soft lantern light"]);
  assert.deepEqual(sonukLamba("an unlit oil lamp on the table", ["the warm lamplight on her face"]), ["the warm light on her face"]);
});

test("hikâyede kabı kırılan sahne varsa görüntü yazarına parçaların dönmeyeceği söylenir; kapağı kırılan piyanoda söylenmez", () => {
  const iste = (...olay) => goruntuIstegi("Demirci ocağı korur", { kurgu: {}, sahneler: olay.map((x) => ({ olay: x, seslendirme: "Demirci ocağın başında bekledi." })) }, TARZLAR.duygu, { sahne: 3, sure: 15, yayin: "short" });
  assert.match(iste("Demirci koşar.", "Şişeyi ocağın demirine vurup kırar.", "Körüğü çeker."), /kırıldığı yeri de söyler \("against the iron rim"[^\n]*Kırılan eşya sonraki prompt'larda geçmez/);
  assert.ok(!/Kırılan eşya sonraki/.test(iste("Piyanist yürür.", "Buz tutmuş kapağı dirseğiyle kırıp kaldırır.", "Piyanoyu çalar.")));
  assert.ok(!/Kırılan eşya sonraki/.test(iste("Vazoyu düşürüp kırar.", "Parçaları altınla yapıştırır.", "Vazoyu rafa koyar.")));
});

/** Groq'a giden istekleri `yanit` cevaplar. */
async function groqla(yanit, is) {
  const eski = globalThis.fetch, istekler = [];
  globalThis.fetch = async (_, { body }) => {
    const metin = JSON.parse(body).messages.at(-1).content;
    istekler.push(metin);
    return Response.json({ choices: [{ message: { content: JSON.stringify(yanit(metin, istekler.length)) } }] });
  };
  try { return [await is(), istekler]; } finally { globalThis.fetch = eski; }
}
const ENV = (ek = {}) => ({ GROQ_API_KEY: "x", TELEGRAM_USER_ID: "1", CHAT_MEMORY: { get: async () => null, put: async () => {}, delete: async () => {} }, ...ek });

test("hikâyeyi okuyan hakem kusur bulmasa da kimyasalı ve filmde olmayan soruyu kod bulur; konuyu öyle yazan Mert ise kalır", async () => {
  const hakem = () => ({ istek: "ocağı yakmak", sonuc: "oldu", olmaz: "", sans: "", ayni: "", geri: "", eksik: "", yeni: "kükürdün işi", puan: { kanca: 6, merak: 6, surpriz: 6, duygu: 6, akis: 6 } });
  const hikaye = { sahneler: [
    { olay: "Demirci şişeyi beze sarıp ocağa yürür.", seslendirme: SOZLER[0] }, { olay: "Şişeyi ocağın demirine vurup kırar.", seslendirme: SOZLER[1] },
    { olay: "Kırık şişeden kalanı tencereye döker.", seslendirme: "Kükürt, tenceredeki o şifalı karışımı kaynatmak için tek çareydi." },
  ] };
  const [okunan, [istek]] = await groqla(hakem, () => hikayeOku(ENV(), "Yaşlı usta ocağını söndürmemeye çalışır", hikaye, "duygu", [], 9000));
  assert.deepEqual(okunan.kusurlar, ["olmaz", "soru"]);
  assert.match(okunan.notlar[0], /Bu kimyasal zehirdir/);
  assert.match(okunan.notlar[1], /neden "fırlattı" diye soruyor/);
  assert.match(istek, /"geri": önceki sahnede kırılan, yanan, dökülen ya da biten eşyayı/);
  assert.deepEqual((await groqla(hakem, () => hikayeOku(ENV(), KONU, hikaye, "duygu", [], 9000)))[0].kusurlar, ["soru"]);
  // 305. deneme: "Peki tüm bu değerli yükleri neden denize fırlatmıştı?" ikinci sözdü, yük hiçbir olayda denize atılmıyordu.
  const gemi = { sahneler: [{ olay: "Kaptan güvertede ahşap kolyesini tutar.", seslendirme: "Fırtına gemiyi yutmak üzereydi!" }, { olay: "Kaptan halatı var gücüyle çeker.", seslendirme: "Peki tüm bu değerli yükleri neden denize fırlatmıştı?" }, { olay: "Sandaldaki çocuk kaptanın kucağına düşer.", seslendirme: "Sandaldaki, kaptanın küçük kardeşiydi." }] };
  assert.ok((await groqla(hakem, () => hikayeOku(ENV(), "Yük taşıyan gemi", gemi, "macera", [], 9000)))[0].kusurlar.includes("soru"));
  const [geri] = await groqla(() => ({ ...hakem(), geri: "3. sahnede kırılan şişe yeniden dökülüyor" }), () => hikayeOku(ENV(), KONU, { sahneler: hikaye.sahneler.map((x) => ({ ...x, seslendirme: "Demirci ocağın başında durdu." })) }, "duygu", [], 9000));
  assert.deepEqual(geri.kusurlar, ["geri"]);
  // İşin gerçekte nasıl yapıldığı hakeme de söylenir (94. deneme: buzun üstüne yatırılan merdivenin "tepesine" çıkılıyordu).
  const BUZ = "Adam, ince buzdaki köpeğe merdivenin üstünde sürünerek ulaşır", [, [buz]] = await groqla(hakem, () => hikayeOku(ENV(), BUZ, hikaye, "duygu", [], 9000));
  assert.match(buz, /Konudaki iş buysa gerçekte böyle yapılır ve tersini gösteren sahne "olmaz" sayılır; konu başka bir işi anlatıyorsa bu satırı yok say: Merdiven dik durmaz/);
  assert.doesNotMatch(istek, /gerçekte böyle yapılır/);
  const [cati] = await groqla(hakem, () => hikayeOku(ENV(), BUZ, { sahneler: [{ olay: "Adam buzun üzerindeki köpeğe uzanır.", seslendirme: "Buz çatlıyordu." }, { olay: "Adam sürünür.", seslendirme: "Adam durmadı." }, { olay: "Adam köpeğe sarılır.", seslendirme: "Evinin çatısındaki köpeğini böyle kurtarmıştı!" }] }, "duygu", [], 9000));
  assert.match(cati.notlar[0], /böyle bir yer yok/);
  const kare = (konu) => goruntuIstegi(konu, { kurgu: { kahraman: "adam" }, sahneler: Array(3).fill({ olay: "Adam ilerler.", seslendirme: "Adam ilerledi!" }) }, TARZLAR.duygu, { sahne: 3, sure: 15, yayin: "short" });
  assert.match(kare(BUZ), /Konudaki iş buysa karede böyle durur, prompt'lar buna uyar; konu başka bir işi anlatıyorsa bu satırı yok say: Merdiven dik durmaz/);
  assert.doesNotMatch(kare("Yaşlı usta ocağını söndürmemeye çalışır"), /buysa karede/);
});

test("yazarın yazdığı deneme konusu editörden geçer: dört aday yazılır, sağlamı seçilir; zehirli konu adaya giremez, acelede tek konu yazılır", async () => {
  const YENI = ["Yaşlı marangoz sel basan atölyede kopan rafı ipe asılarak yerinde tutar", "Genç terzi yırtılan yelkeni kaptan denize açılmadan elleriyle diker", "Fırıncı kadın sönen ocağın önünde son hamuru göğsünde ısıtarak yoğurur"];
  const yanit = (metin) => {
    if (/konu adayı:/.test(metin)) return { oylar: metin.match(/^\d+\. .+$/gm).slice(0, 4).map((x, i) => ({ no: i + 1, yarar: i === 1 ? "evet" : "hayır", beden: "evet", acik: "evet", cekim: "evet", merak: "evet", kusur: "", fikir: "", neden: "" })) };
    return { fikirler: [KONU, ...YENI] };
  };
  const ayar = { sure: 15, sahne: 3, takimTarz: "duygu", deneme: "Kahraman tek bir yetişkin olsun ve elleriyle yakından görünen bir iş yapsın." };
  const [konu, istekler] = await groqla(yanit, () => takimKonusu(ENV({ YAZIM_NOTU: "yazar" }), "duygu", ayar));
  assert.match(istekler[0], /^4 ayrı video konusu bul\. Hepsinin ortak şartı: Kahraman tek bir yetişkin olsun .* her konu cümlesinde açıkça yazsın, istenen kişi sayısı tam olsun; kahraman gerçek bir insandır, yaşı ve işi şarttaki gibidir\. Cümle çekimli fiille biter\.\nSırasıyla/);
  // Şartla çelişen sözler (robotlu kahraman, iki kişi sınırı, başka yerin ilhamı) istekte kalmaz.
  for (const x of [/farklı türde olsun/, /En çok iki kişi/, /İlham/]) assert.ok(!x.test(istekler[0]), String(x));
  const juri = istekler.find((x) => /konu adayı:/.test(x));
  assert.ok(!/kükürt/.test(juri) && YENI.every((x) => juri.includes(x)), juri);
  assert.match(juri, /"sart": .*istenen şu: "Kahraman tek bir yetişkin olsun[\s\S]*"merak", "sart", "kusur"/); // robotlu konu "iki insan, bir hayvan" istenen denemeye seçilmişti
  assert.deepEqual(konu, { fikir: YENI[1], tarz: "duygu" });
  const [tek, aceleci] = await groqla(yanit, () => takimKonusu(ENV(), "duygu", ayar));
  assert.equal(aceleci.length, 1);
  assert.match(aceleci[0], /^1 ayrı video konusu bul\. Şartı: Kahraman tek/);
  const [, sartsiz] = await groqla(yanit, () => takimKonusu(ENV({ YAZIM_NOTU: "yazar" }), "duygu", { ...ayar, deneme: undefined }));
  assert.ok(/farklı türde olsun/.test(sartsiz[0]) && /En çok iki kişi/.test(sartsiz[0]) && /İlham/.test(sartsiz[0]) && !/şart/.test(sartsiz[0].split("Şu eski")[0]), sartsiz[0]);
  const [, ucKisi] = await groqla(yanit, () => takimKonusu(ENV({ YAZIM_NOTU: "yazar" }), "macera", { ...ayar, takimTarz: "macera", deneme: "Aynı sahnelerde iki insan ve bir hayvan birlikte görünsün." }));
  assert.match(ucKisi[0], /istenen kişi sayısı tam olsun \(özne "\[kişi\], \[ondan yaşça çok farklı yakını\] ve \[hayvanı\]yla \[yer\] \.\.\."/);
  assert.match(ucKisi[0], /işi baştaki kişi yapar/); // "iki arkeolog ve köpekleri": birbirine benzeyen iki kişi karışıyordu
  // "Eski kentin taş zemininde buz tutan deliğe merdiven serip köpeğe doğru sürünür": rastgele yöntem şartın yerine uymuyordu.
  assert.equal(ucKisi[0].match(/Yapılan iş aynen şudur, kişileri sen bul: \[kişi\], \[yakını\] ve (?:eşeğiyle|köpeğiyle|atıyla|keçisiyle) eski kentin taş sokağında /g)?.length, 4);
  assert.ok(!/Olay iskeleti|gerçek yöntem olsun/.test(ucKisi[0]) && /nedenini koru, başka iş, eşya ya da tehlike ekleme/.test(ucKisi[0]), ucKisi[0]);
  // Örnek kişi yazılınca model sekiz konunun beşinde onu aynen kopyaladı: kalıp verilir. "Aynı karede görünsün" sözü konuya geçmez.
  const [, yasli] = await groqla(yanit, () => takimKonusu(ENV({ YAZIM_NOTU: "yazar" }), "tarih", { ...ayar, takimTarz: "tarih", deneme: "Kahraman bir çocuk ya da yaşlı bir insan olsun; sonunda üç kişi aynı karede görünsün." }));
  assert.match(yasli[0], /"\[yaşı\] yaşındaki \[işi\]" kalıbıyla .* "kare" ve "görülür" yazılmaz/);
  assert.ok(tek.fikir && !/kükür/.test(tek.fikir), tek.fikir);
  // Editör cümleyi düzeltirken kimyasalı yemeğe katarsa o aday da düşer.
  const [secim] = await groqla(() => ({ oylar: [{ no: 1, yarar: "evet", beden: "evet", acik: "evet", cekim: "evet", merak: "evet", fikir: "Yaşlı marangoz sel basan atölyede rafı ipe asılarak tutar, kükürdü çorbaya katar" }] }), () => konuJurisi(ENV(), [{ fikir: YENI[0], tarz: "duygu" }], 9000, [], "?"));
  assert.equal(secim.secim, 0);
});

test("güvertede geçen filmin teknesi dünyada yazar: küçük teknenin adı konudan gelir; tekne yazılmışsa, güverte anılmıyorsa ya da konu gemiyse dokunulmaz", () => {
  const LIMAN = "The stormy harbor lies on the left, the wooden pier stands on the right.";
  const film = (dunya, prompt, ek = {}) => ({ karakter: "A man", dunya, sahneler: [{ prompt }, { prompt: "He looks up.", ...ek }] });
  const G = "He fights against the tilting deck, hacking at the heavy net.";
  assert.equal(guvertede(film(LIMAN, G), "Genç balıkçı, teknenin pervanesine dolanan ağları keser").dunya, `The wet wooden deck of a small weathered white fishing boat. ${LIMAN}`);
  assert.match(guvertede(film(LIMAN, "She grips the rope on the wet deck."), "Yelkenli fırtınada savrulur").dunya, /^The wet wooden deck of a small white wooden sailboat\. /);
  for (const [konu, x] of [
    ["Balıkçı teknesinde ağ çeken adam", film("A small red boat rocks on the sea.", G)],
    ["Tekneyi bekleyen kız", film(LIMAN, "She waits on the wooden deck of the house.")],
    ["Teknede kumar oynayan denizciler", film(LIMAN, "He shuffles the deck of cards.")],
    ["Teknik ekip köprüyü onarır", film("The bridge spans the river.", G)],
    ["Gemi kaptanı fırtınada dümeni tutar", film(LIMAN, G)],
    ["Tekneden inen balıkçı", film(LIMAN, "He walks along the pier.")],
    ["Balıkçı teknesinde ağ çeken adam", film(LIMAN, G, { yer: "a narrow alley" })],
  ]) assert.equal(guvertede(x, konu).dunya, x.dunya, konu);
});

test("bir şeyin takıldığı pervane ve çark finale kadar dönmez; takılmayan döner", () => {
  const film = (m) => ({ sahneler: [{ prompt: m }, { prompt: m }] });
  const yaz = (m, konu) => takiliCark(film(m), konu).sahneler.map((x) => x.prompt);
  assert.deepEqual(yaz("He leans toward the spinning propeller.", "Teknenin pervanesine dolanan ağı keser"), ["He leans toward the jammed propeller.", "He leans toward the spinning propeller."]);
  assert.match(yaz("He pulls near the turning wheel.", "Değirmen çarkına takılan dalı çıkarır")[0], /the jammed wheel/);
  for (const [m, konu] of [["He watches the spinning propeller.", "Dönen pervaneye bakan çocuk"], ["The spinning wheel shines.", "Çarkıfeleğe takılan uçurtma"], ["The rotating gears hum.", "Dişli takımını onaran usta"]]) assert.equal(yaz(m, konu)[0], m, konu);
});

test("robotun tarifinden insan yaşı düşer, kalanı aynı kalır; insanın yaşı durur", () => {
  const metin = (karakter) => olc(paket(undefined, { karakter })).sahneler[0].prompt;
  const GOVDE = "bulky oxidized brass body with visible rivets, two round amber eyes, heavy matte grey metal limbs, scuffed and dented surface";
  assert.ok(metin(`A robot in his late 40s equivalent, ${GOVDE}`).startsWith("A robot, bulky oxidized brass body"));
  assert.ok(metin(`A tall rusty robot in its early thirties, ${GOVDE}`).startsWith("A tall rusty robot, bulky"));
  assert.match(metin(DEMIRCI), /late seventies/);
});

test("olayda kahramanla birlikte iş gören kişi ya da hayvan prompt'ta yoksa kusurdur; uzaktan görülen, aranan ya da zaten yan kişisi olan sahne değildir", () => {
  const COCUK = { ad: "the second boy", tarif: "a 12-year-old boy, straight black hair, pale skin, wearing a short teal linen shirt" }, KOPEK = { ad: "the dog", tarif: "a medium-sized golden retriever with thick wavy fur and a bushy tail" };
  for (const [olay, ad] of [
    ["İki çocuk ve köpekleri, dar taş sokakta devasa cam küreyi omuzlarıyla itiyor.", "the second boy"],
    ["Robot, sarsılan teknede çocuklara tutunarak yırtık yelkeni diker.", "the second boy"],
    ["Kadın ve köpeği yokuşu birlikte tırmanır.", "the dog"],
    ["Yaşlı adam kucağındaki küçük köpekle merdiveni çıkar.", "the dog"],
  ]) assert.equal(yanindaOlan(olay, [COCUK, KOPEK]), ad, olay);
  for (const olay of [
    "Balıkçı, kayalıkların dibinde titreyen küçük bir çocuk ve köpeği uzaktan fark eder.", "Fırıncı kadın dükkândan çıkıp köpeğin peşinden koşar.", "Robot çocukları korumak için tüm gücüyle beze asılır.",
    "Çocuk taştan taşa atlar.", "Demirci, çekiç ve atölyenin körüğüyle demiri döver.", "Kedi şemsiyenin üstünden koşar.", "",
  ]) assert.equal(yanindaOlan(olay, [COCUK, KOPEK]), "", olay);
  const yalniz = "He pushes the pot from right to left toward the forge, shoulders straining under the weight. A waist-up medium tracking shot at eye level moves alongside him, 35mm lens.";
  const film = (olay, prompt = yalniz) => {
    const p = paket([yalniz, "He lifts the sulfur bottle beside the grandson, shoulders straining. A waist-up medium shot follows them at eye level.", prompt], { ikinci: { ad: "the grandson", tarif: "a 9-year-old boy, curly red hair, freckled cheeks, wearing a mustard wool sweater and grey shorts" } });
    p.sahneler[2].olay = olay;
    return olc(p);
  };
  const [KUSUR] = Object.entries(film("Demirci ve torunu tencereyi ocağa iter.").nerede).find(([, n]) => n[0].soz === "the grandson") || [];
  assert.match(KUSUR || "", /olayında kahramanla birlikte iş gören/);
  for (const p of [film("Demirci tencereyi ocağa iter."), film(undefined), film("Demirci ve torunu tencereyi ocağa iter.", yalniz.replace("He pushes", "He and the grandson push")), film("Demirci ve torunu tencereyi ocağa iter.", "He stares at the glowing forge, jaw tight, shoulders rising with each breath. A close-up of the face, 50mm lens, eye-level.")])
    assert.ok(!p.kusurlar.includes(KUSUR), p.kusurlar.join());
});

test("editör konuyu düzeltirken filmden kişi ya da hayvan çıkaramaz; çıkarırsa yazarın cümlesi kalır", async () => {
  const IKILI = "İki arkeolog ve sadık köpekleri, eski kentin taş zemininde sarsılan antik sütunu tutmak için ağırlığı omuzlarlar.";
  const TEK = "Arkeolog, eski kentin taş zemininde sarsılan antik sütunu devrilmesin diye tüm gücüyle omuzlayarak tutar.", IYI = "İki arkeolog ile köpekleri, eski kentin taş zemininde devrilen antik sütunu sırt sırta omuzlayıp ayakta tutar.";
  assert.equal(kisisiDusen(IKILI, TEK), "iki");
  assert.equal(kisisiDusen("Kızı ve atı ile giden çoban", "Kızıl atıyla giden çoban"), "kızı");
  for (const [a, b, kim] of [["Kadın arkadaşıyla kayayı iter", "Kadın kayayı iter", "arkadaş"], ["Balıkçı ve eşi ağı çeker", "Balıkçı ağı çeker", "eşi"], ["Dalgıç yavru foku kurtarır", "Dalgıç foku kurtarır", "yavru"], ["Yaşlı çift fırını yakar", "Yaşlı fırıncı fırını yakar", "çift"]]) assert.equal(kisisiDusen(a, b), kim, a);
  for (const [a, b] of [[IKILI, IYI], ["Yaşlı demirci atölyesinde kızgın demiri döver", "Demirci, işliğinde demiri çekiçle döver"], ["Çiftçi eşit iki parçaya böler", "Çiftçi iki parçaya böler"], ["Atkısını ikiye bölen terzi", "Terzi atkıyı keser"], ["Genç dağcı, uçurumdaki arkadaşını kurtarmak için kuşağını ip yapar", "Genç dağcı uçurumdaki arkadaşını yukarı çeker"]]) assert.equal(kisisiDusen(a, b), "", a);
  const oy = (fikir) => ({ oylar: [{ no: 1, yarar: "evet", beden: "evet", acik: "evet", cekim: "evet", merak: "evet", fikir }] });
  for (const [duzelti, beklenen] of [[TEK, IKILI], [IYI, IYI]]) {
    const [x] = await groqla(() => oy(duzelti), () => konuJurisi(ENV(), [{ fikir: IKILI, tarz: "macera" }], 9000, [], "?"));
    assert.equal(x.fikir, beklenen);
  }
});

test("iki kişi tek \"ikinci\" alanına yazıldıysa adları ve tarifleriyle ayrılır; tarifi ayrılmayan ya da üçüncüsü yazılmış film olduğu gibi kalır", () => {
  const FINAL = "He pulls the villager and the ranger close beside the forge, one arm around each of them. A medium wide shot follows them at eye level, 35mm lens.";
  const film = (ikinci, ucuncu) => olc(paket([SAHNELER[0], "He lifts the pot beside the villager, shoulders straining under the weight. A waist-up medium shot follows them at eye level.", FINAL], { ikinci, ucuncu })).sahneler[2].prompt;
  const AD = "the villager and the ranger";
  const son = film({ ad: AD, tarif: "a sturdy man in a tan linen shirt and a young ranger in a forest green heavy wool jacket" });
  assert.match(son, /Second character: the villager, a sturdy man in a tan linen shirt\. Third character: the ranger, a young ranger in a forest green heavy wool jacket/);
  assert.ok(!/Third character/.test(film({ ad: AD, tarif: "two sturdy men in tan linen shirts and dark wool trousers" })));
  assert.ok(!/Third character/.test(film({ ad: "the villager", tarif: "a sturdy man in a tan linen shirt and a dark green wool jacket" })));
  // "the assistant and son", tek genç adam tarifi (31 Aralık): iki kişiden biri filmden düşer, düzeltme turu ayrı yazdırır.
  const GENC = "a young man in his 30s, short dark hair, tan skin, wearing a coarse tan canvas vest over a cream linen shirt";
  const kusuru = (ikinci, ucuncu) => olc(paket([SAHNELER[0], "He lifts the pot beside the son, shoulders straining under the weight. A waist-up medium shot follows them at eye level.", SAHNELER[2]], { ikinci, ucuncu })).kusurlar.some((k) => /iki ayrı kişiyi tek adla/.test(k));
  assert.ok(kusuru({ ad: "the assistant and son", tarif: GENC }));
  for (const [ad, tarif, ucuncu] of [["the son", GENC], ["the black and white cat", "a small black and white cat with green eyes and a long bushy tail"], [AD, "two sturdy men in tan linen shirts and dark wool trousers"], ["the assistant and son", GENC, { ad: "the dog", tarif: "a small brown terrier with wiry fur and floppy ears" }]]) assert.ok(!kusuru({ ad, tarif }, ucuncu), ad);
});

test("aynı yüklemde iki soru sözü kalmaz (\"nasıl kurtarabilir mi?\"); \"mühürü\" \"mührü\" olur, \"omuz omuza\" kalır", () => {
  const soz = (x) => { const p = paket(); p.sahneler[1].seslendirme = x; return olc(p).sahneler[1].seslendirme; };
  assert.equal(soz("Bu kadar küçük bir parça, koca gemiyi nasıl kurtarabilir mi?"), "Bu kadar küçük bir parça, koca gemiyi nasıl kurtarabilir?");
  assert.equal(soz("Demirci o ateşe neden geri döndü mü?"), "Demirci o ateşe neden geri döndü?");
  assert.equal(soz("Leyla'nın geçmişi silinecekti, peki ya gerçek buydu?"), "Leyla'nın geçmişi silinecekti, peki ya gerçek bu muydu?");
  assert.equal(soz("Bekçinin duyduğu ses gerçekten öyleydi?"), "Bekçinin duyduğu ses gerçekten öyle miydi?");
  assert.equal(soz("Herkes onun karada koştuğunu sanıyordu, peki ya gökyüzündeki o gölgeydi?"), "Herkes onun karada koştuğunu sanıyordu, peki ya gökyüzündeki o gölge?");
  assert.equal(soz("Peki ya yaşlı adam haklıydı?"), "Peki ya yaşlı adam haklıysa?");
  for (const x of ["Peki ya çocuğun bütün hayatı?", "Peki ya kapının ardındaki gerçek neydi?", "Aradığı kolye işte tam olarak buydu!", "Ya köprü o gelmeden çökerse?", "Peki ya kadının geçmişi, peki ya geçmiş?"]) assert.equal(soz(x), x);
  assert.equal(soz("Muhafız antik mühürü bırakıp şehire koştu, ağızını açmadı!"), "Muhafız antik mührü bırakıp şehre koştu, ağzını açmadı!");
  for (const x of ["Köylüler omuz omuza verip mühürlü kapıyı itti!", "İki kardeş burun buruna geldi, nehirler taşmıştı.", "Göğüs göğüse çarpıştılar, kimse geri adım atmadı!", "Akıllı köpek şehirlerarası yolda resimli kutuyu buldu.", "Peki bunu nasıl yapacağını gerçekten biliyor mu?", "Köy bu soğukta ateşsiz kalabilir mi?", "Neden mi? Çünkü köyün son ateşi buydu!", "Neden sonra kapı yeniden açıldı mı?", "Neden sustu, yoksa korktu mu?"]) assert.equal(soz(x), x);
});

test("ilk sahnesinde fener yanan filmin dünyasında da fener yanar; fener filmde yakılıyorsa ya da yandığı yazılmıyorsa sönük kalır", () => {
  const film = (dunya, ...m) => ({ dunya, sahneler: m.map((prompt) => ({ prompt })) });
  const D = "Interior of a rustic workshop. The antique lantern hangs unlit on a wooden peg.";
  assert.equal(yananLamba(film(D, "He saws the wood. The antique lantern provides a soft, flickering amber light from the side.", "He sands it.")).dunya, D.replace("unlit", "lit"));
  assert.equal(yananLamba(film("An unlit brass lantern stands on the shelf.", "The glowing brass lantern lights his cheek.")).dunya, "An lit brass lantern stands on the shelf.".replace("An lit", "A lit"));
  for (const x of [film(D, "He saws the wood in soft lantern light."), film(D, "He strikes a match. The lantern glows.", "He saws."), film(D, "He saws the wood.", "The lantern flickers to life."), film(D, "He saws the wood.", "The lantern glows."), film("The lantern hangs lit.", "The lantern glows.")]) assert.equal(yananLamba(x).dunya, x.dunya);
  assert.equal(kamerasiz(film("", "He pulls back from the workbench as the camera moves away, revealing the tiny toy ship.")).sahneler[0].prompt, "He pulls back from the workbench, revealing the tiny toy ship.");
  assert.equal(kamerasiz(film("", "He runs as the camera follows him.")).sahneler[0].prompt, "He runs as the camera follows him.");
});

test("dikişteki tek iplik kahramanın tarifinden düşer; hikâyede iplik iş görüyorsa ve atkı gibi görünen parça olduğu gibi kalır", () => {
  const yaz = (karakter, prompt = "He runs.", nesne) => ipliksiz({ karakter, nesne, sahneler: [{ prompt }] }).karakter;
  const K = "A man in his 30s, lean build, wearing a tan canvas jacket and worn brown leather boots";
  assert.equal(yaz(`${K}; one single bright violet thread stitched into his jacket hem.`), `${K}.`);
  assert.equal(yaz(`${K}; a single cobalt blue thread is woven into his tunic's hem`), K);
  assert.equal(yaz(`${K}. One single turquoise thread is woven into his tunic cuff.`), `${K}.`);
  for (const x of [`${K}; a single bright cyan silk scarf tied around his neck.`, `${K}; a single bright cyan thread wound around his wrist.`]) assert.equal(yaz(x), x);
  const iplikli = `${K}; a single bright cyan thread woven into his tunic hem.`;
  assert.equal(yaz(iplikli, "He pulls the cyan thread through the torn silk."), iplikli);
  assert.equal(yaz(iplikli, "He runs.", { ad: "the thread", tarif: "a long cyan thread" }), iplikli);
});

test("köpeğin kabı köpek sayılmaz: film köpekliyse eşyanın adından hayvan düşer, köpeğin kendisi ve köpeksiz film olduğu gibi kalır", () => {
  const KOPEK = { ad: "the dog", tarif: "a medium-sized golden retriever with thick fur, wet nose and a sturdy build" };
  const film = (prompt, ikinci = KOPEK) => hayvanEsyasi({ karakter: "A man in his 30s", dunya: "A stone hall.", ikinci, nesne: { ad: "the dog bowl", tarif: "a small dented ceramic bowl" }, sahneler: [{ prompt }] });
  const x = film("The dog bowl sits beneath the column. He lifts the old dog leash.");
  assert.equal(x.sahneler[0].prompt, "The bowl sits beneath the column. He lifts the old leash.");
  assert.equal(x.nesne.ad, "the bowl");
  for (const m of ["The dog runs beside the bowl. The dog's head turns.", "The mail clerk fastens a small shiny metal tag to the dog's collar."]) assert.equal(film(m).sahneler[0].prompt, m);
  assert.equal(film("The dog bowl sits on the floor.", null).sahneler[0].prompt, "The dog bowl sits on the floor.");
  const p = olc(paket([SAHNELER[0], "He pushes the pot, jaw clenched. The dog bowl rattles beneath the falling stone. A waist-up medium shot follows him at eye level.", "He hugs the dog beside the forge, boots planted wide. A medium wide shot follows them at eye level."], { ikinci: KOPEK }));
  assert.deepEqual(p.sahneler.map((y) => /Second character: the dog/.test(y.prompt)), [false, false, true]);
});

test("aynı yere iki renk gün ışığı yazılmaz: soluk mavi ışığın yanında tarzdan kopyalanan sarı güneş rengini bırakır", () => {
  const film = (isik) => olc(paket(SAHNELER, { dunya: `A vast ancient stone chamber with cracked mosaics. The workbench lies on the left, the brick forge stands on the right. ${isik}` })).sahneler[0].prompt;
  const x = film("Pale blue daylight filters through ceiling cracks, hazy air, warm natural sunlight hitting the stone surfaces.");
  assert.match(x, /Pale blue daylight filters through ceiling cracks/);
  assert.doesNotMatch(x, /warm natural sunlight/i);
  assert.match(film("Warm natural sunlight filters through ceiling cracks, hazy air."), /Warm natural sunlight filters/);
  assert.match(film("Night, cool blue moonlight through a high window, dim warm tungsten lamp light."), /cool blue moonlight through a high window, dim warm tungsten lamp light/);
});

test("yerdeki köpek bel üstü çekimde görünmez: çekim dize iner; kucaktaki, tezgâhtaki hayvan, diz çöken kahraman ve öteki çekimler kalır", () => {
  const yaz = hayvanKadraji;
  assert.equal(yaz("The dog trots happily toward them. Waist-up medium shot, tracking shot, the dog trotting beside them."), "The dog trots happily toward them. Medium wide shot, tracking shot, the dog trotting beside them.");
  assert.equal(yaz("The cat, a small ginger tabby with soft fur, approaches him. The cat drags the empty food bowl across the tiles. Waist-up medium shot."), "The cat, a small ginger tabby with soft fur, approaches him. The cat drags the empty food bowl across the tiles. Medium wide shot."); // denetim, 82. senaryo
  assert.equal(yaz("The puppy shakes the water from its coat. Waist-up medium shot."), "The puppy shakes the water from its coat. Medium wide shot.");
  assert.equal(yaz("The dog wags its tail on the dry padding. A waist-up medium tracking shot."), "The dog wags its tail on the dry padding. A medium wide tracking shot.");
  // 111. deneme: karede oturan araba kahramanı oturtmaz; ayakta duranın yanındaki tilki de yerdedir (73).
  assert.equal(yaz("He exhales deeply. The handcart sits in the center, the little brother stands beside him, the dog sits near them. A waist-up medium shot."), "He exhales deeply. The handcart sits in the center, the little brother stands beside him, the dog sits near them. A medium wide shot.");
  assert.equal(yaz("He stands beside the small fox, shoulders low. Waist-up medium shot."), "He stands beside the small fox, shoulders low. Medium wide shot.");
  for (const x of ["The second hunter sits on the stone, the dog sits near them. Waist-up medium shot.", "He stands beside the dog's empty bed. Waist-up medium shot."]) assert.equal(yaz(x), x);
  // Kanadını açan ejderha göğüs kadrajına sığmaz (87. deneme); başını eğen, uzakta duran ejderha kadrajı değiştirmez.
  assert.equal(yaz("She holds the crystal. The dragon spreads its colossal, leathery wings. Waist-up medium shot, eye-level."), "She holds the crystal. The dragon spreads its colossal, leathery wings. Wide shot, eye-level.");
  for (const x of ["The dragon lowers its head to her. Waist-up medium shot.", "The dragon spreads its wings. Close-up of the face.", "The elephant toy rises. Waist-up medium shot."]) assert.equal(yaz(x), x);
  // Bütün bedenle yapılan işin yanında yerde hayvan varsa yüz çekimi de dize iner (98. deneme); duran, bakan kahramanın yüzü ve işin yakını kalır.
  assert.equal(yaz("He pushes against the stone with his entire weight. The dog trots toward the crack. Close-up of the face, handheld shot."), "He pushes against the stone with his entire weight. The dog trots toward the crack. Medium wide shot, handheld shot.");
  assert.equal(yaz("Soaked, he pulls a sack over the chest. The dog shivers beside him. A close-up of the face, handheld shot."), "Soaked, he pulls a sack over the chest. The dog shivers beside him. A medium wide shot, handheld shot.");
  for (const x of ["He stares at the gate. The dog trots toward the crack. Close-up of the face.", "The dog runs beside him to the gate. Close-up of the face.", "He pushes the gate. The dog trots past. Close-up of the work being done, 35mm.", "He pushes the gate. The dog trots past. Close-up on the dog's paws.", "He pushes the gate. The gate creaks. Close-up of the face."]) assert.equal(yaz(x), x);
  for (const x of [
    "He kneels beside the dog. The dog wags its tail. A waist-up medium shot.", "He pulls the tiny kitten into his chest. The kitten watches him. Waist-up medium shot.", "The cat sits on the wooden workbench. A waist-up medium shot.",
    "He pulls the old dog close, one arm around each of them. The dog stands still. Waist-up medium shot.", "He rows hard while the dog sits near. Waist-up medium shot.", "The dog trots beside him. A close-up of the face.", "The dog runs ahead. A medium close-up shot.",
    "The dog runs ahead. A wide full-body shot.", "The horse trots past. Waist-up medium shot.", "The dog bowl sits there. Waist-up medium shot.",
  ]) assert.equal(yaz(x), x);
  const film = (ek) => olc(paket([SAHNELER[0], SAHNELER[1], "He drags the heavy pot from the forge as the dog trots toward him, shoulders heaving. A waist-up medium shot follows them at eye level."], { ikinci: { ad: "the dog", tarif: "a medium-sized golden retriever with thick fur and a red collar" }, ...ek })).sahneler[2].prompt;
  assert.match(film(), /medium wide shot/i);
  assert.doesNotMatch(film(), /waist-up/i);
  assert.doesNotMatch(film({ karakter: "A large grey wolf with amber eyes, thick fur and a pale scar across its muzzle" }), /medium wide/i);
});

test("koşan bacak ve binilen bisiklet göğüsten kesilmez: bel üstü çekim dize iner; elin topuğu, duran bisiklet, yüzen ve yakın plan kalır", () => {
  assert.equal(bacakKadraji("She runs up the stairs, legs driving, boots striking the steps. Waist-up medium shot, tracking shot."), "She runs up the stairs, legs driving, boots striking the steps. Medium wide shot, tracking shot.");
  assert.equal(bacakKadraji("The girl rides the small bicycle through the door. A waist-up medium shot."), "The girl rides the small bicycle through the door. A medium wide shot.");
  for (const x of ["He swims, legs kicking hard. Medium shot.", "The bicycle stands by the wall. Medium shot.", "He steers the boat past a horse. Waist-up medium shot.", "The heels of his hands sliding along the rope. Waist-up medium shot.", "He rides the bicycle downhill. Close-up of the face.", "He runs, boots pounding the road. A full-body tracking shot."]) assert.equal(bacakKadraji(x), x);
  // Filmin cevabı atın sarılı ayağıysa ayak karede olmalı (102. deneme); ayağı dizine alıp bağlayan çömelmiş kahraman ve sarılı el kalır.
  assert.equal(bacakKadraji("He walks beside the horse, the old burlap strips now securely tied to the hooves. The grandson sits safely in the saddle. Waist-up medium shot."), "He walks beside the horse, the old burlap strips now securely tied to the hooves. The grandson sits safely in the saddle. Medium wide shot.");
  for (const x of ["He kneels, a cloth wrapped around the horse's hoof. Waist-up medium shot.", "The rope is tied to the post. Waist-up medium shot.", "A bandage is wrapped around his hand. Waist-up medium shot."]) assert.equal(bacakKadraji(x), x);
});

test("yanan ahırdan çıkan çiftçi: çimende dönüp ahıra bakan sahne dışarıdadır, kopyalanan tarz satırı bir kez geçer, atın yelesinden boş göz kalmaz", () => {
  const AHIR = "Interior of a large wooden barn filled with thick black smoke, wooden beams and hay scattered on the floor. The open field lies on the left, the stalls stand on the right. Orange glow of the fire and dim daylight.";
  const TARZ = TARZLAR.duygu.gorsel;
  const AT = { ad: "the horse", tarif: "a large chestnut horse with a thick mane and wide, panicked eyes, muscular build, wearing a dark leather bridle" };
  const film = (son, dunya = AHIR) => olc(paket(["He hauls the horse through the thick smoke, shoulders heaving, jaw clenched. A three-quarter front tracking shot shows his face.", "He pulls the bridle hard, teeth gritted. A close-up of the face.", `${son} A waist-up medium shot, handheld. ${TARZ}.`], { dunya, ikinci: AT, nesne: null })).sahneler[2].prompt;
  const x = film("He stands on the grass, breathing heavily, looking back at the burning barn. The horse lowers its head beside him.");
  assert.match(x, /outside the large wooden barn/i);
  assert.equal(x.split(TARZ.split(",")[0]).length, 2);
  assert.match(x, /a thick mane, muscular build/);
  assert.doesNotMatch(film("He sits on the hay-covered floor, looking back at the barn door. The horse lowers its head beside him."), /outside the/i);
  assert.doesNotMatch(film("He steps into the open doorway, shoulders heaving, looking back at the forge.", DUNYA), /outside the/i);
  assert.equal(tarzKopyasiz({ sahneler: [{ prompt: `${TARZ}.` }] }, TARZ).sahneler[0].prompt, `${TARZ}.`);
  // 31 Aralık: "back" yazılmadan bakan da çimdedir; içeride kapıya, direğe bakan ve karın adını taşıyan yerde duran değildir.
  assert.match(film("He stands on the grass of the open field, chest heaving, looking at the burning barn. The horse stands calm beside him."), /outside the large wooden barn/i);
  assert.match(film("He sits on the wet grass, watching the barn. The horse stands calm beside him."), /outside the large wooden barn/i);
  for (const is of ["He stands on the grass, looking at the barn door", "He stands on the snow-dusted floor, looking at the barn", "He leans on the stall, looking at the barn", "He hauls the horse, thinking of the grass, looking at the barn"]) assert.doesNotMatch(film(`${is}. The horse lowers its head beside him.`), /outside the/i, is);
  // Ahırın içinde ikinci bir yanan ahır durmaz, düzen ilk cümlede yazılsa da.
  const ikinciAhir = film("He pulls the horse along the stalls.", "Interior of a large wooden barn with charred beams, the burning barn stands on the right, the open field lies on the left, dim daylight through the smoke.");
  assert.ok(/the open field lies on the left/.test(ikinciAhir) && !/burning barn/.test(ikinciAhir), ikinciAhir);
});

test("paslı anahtar: elde çevrilen anahtar yerde bir daha çizilmez, çömelen kişiye yön yazılmaz, aralanan kapı içeriden görünür, köpek tek kalan kahramanın yanındadır", () => {
  const MEYDAN = "Ancient stone city plaza with weathered sandstone paving. The sealed stone door stands on the right, the heavy rusted key lies on the left. Clear midday sky.";
  const ek = {
    dunya: MEYDAN, nesne: { ad: "the rusty key", tarif: "a heavy iron key covered in thick orange rust" },
    ikinci: { ad: "the second archaeologist", tarif: "a woman in her 30s, blonde hair in a tight braid, wearing a sage green vest over a white cotton shirt" },
    ucuncu: { ad: "the dog", tarif: "a medium-sized golden retriever with thick honey-colored fur and a dark brown leather collar" },
  };
  const film = (son, yer = "", daha = {}) => {
    const p = paket([
      "He and the second archaeologist crouch from left to right toward the sealed stone door. The rusty key grinds in the lock. A three-quarter front tracking shot shows his face.",
      "He turns the key with sudden force, shoulders heaving, teeth gritted. The second archaeologist watches closely. The dog trots beside them, tail raised. The stone slab groans in its frame. Fine sand falls from the edge. A close-up of the face.",
      son,
    ], { ...ek, ...daha });
    p.sahneler[2].yer = yer;
    return olc(p);
  };
  const SON = "He pulls the second archaeologist and the dog close, one arm around each of them. The heavy stone door now stands ajar behind them. A waist-up medium shot.";
  const x = film(SON, "Inside the cool stone chamber"), hepsi = x.sahneler.map((y) => y.prompt).join("\n");
  assert.doesNotMatch(hepsi, /key lies on the left/);
  assert.match(x.sahneler[0].prompt, /The sealed stone door stands on the right\./);
  assert.match(x.sahneler[0].prompt, /crouch facing the sealed stone door/);
  assert.match(x.sahneler[1].prompt, /The dog stands close beside him/); // anahtarı çeviren adam yerinde durur, köpek de durur
  const YABANCI = /ana mekânın eşyasını/;
  assert.ok(!x.kusurlar.some((k) => YABANCI.test(k)), x.kusurlar.join());
  assert.ok(!film(SON.replace("now stands ajar behind them", "stands open"), "Inside the cool stone chamber").kusurlar.some((k) => YABANCI.test(k)));
  assert.ok(film(SON.replace("now stands ajar behind them", "glows in the sun"), "Inside the cool stone chamber").kusurlar.some((k) => YABANCI.test(k)));
  // Fener yerinde ışık verir, sandık zaten yerdedir: ikisi de dünyada kalır.
  assert.match(film(SON, "", { dunya: MEYDAN.replace("heavy rusted key", "heavy oak chest") }).sahneler[0].prompt, /heavy oak chest lies on the left/);
  assert.equal(yonsuzDuran({ sahneler: [{ prompt: "He runs from left to right toward the door." }] }).sahneler[0].prompt, "He runs from left to right toward the door.");
  const yerinde = (prompt) => yonsuzDuran({ sahneler: [{ prompt }] }).sahneler[0].prompt; // yaslanan bedenin, bakan gözün yönü olmaz (76, 91)
  assert.equal(yerinde("He struggles, leaning his weight into the knots from left to right toward the heavy fishing net. Rain falls."), "He struggles, leaning his weight into the knots. Rain falls.");
  assert.equal(yerinde("His muscles tense, eyes fixed on the crashing waves from right to left."), "His muscles tense, eyes fixed on the crashing waves.");
  assert.equal(yerinde("He leans against the railing, pulling the cyan thread toward himself from right to left."), "He leans against the railing, pulling the cyan thread toward himself.");
  for (const x of ["Eyes fixed on the car racing from left to right, he waits.", "Eyes fixed on the wolf as it runs from left to right.", "He runs from left to right toward the net, eyes fixed on the door.", "He pushes the cart from left to right toward the gate, leaning his weight into the handle."]) assert.equal(yerinde(x), x);
});

test("sürünün tarifi kuzunun tarifi sayılmaz: iki sahnede görünen kuzu tarifsizse kusurdur, tarifi yazılınca kusur kalkar", () => {
  const SURU = { ad: "the flock", tarif: "a group of fluffy white sheep with thick woolly coats and dark hooves, moving through the deep snow" };
  const KUZU = { ad: "the lamb", tarif: "a small newborn lamb with short curly cream wool, a black nose and thin dark legs, wearing a tiny brass bell" };
  const film = (ek) => paketDogrula(paket([
    "She runs through the deep snow, legs driving through the white drifts. A three-quarter front tracking shot shows her whole face.",
    "She ties the wool scarf around the lamb's middle and hauls it upward, shoulders heaving. A close-up of the face.",
    "She pulls the lamb into her chest, both arms wrapped around it, as the flock comes out of the mist. A waist-up medium shot.",
  ], { karakter: "A shepherd girl of sixteen with long dark brown hair and a teal wool tunic, brown trousers and leather boots", dunya: "A snowy mountain ridge with grey rocks. The cliff edge lies on the left, the valley stands on the right. Dim grey daylight.", nesne: null, ikinci: SURU, ...ek }), 3, TARZLAR.duygu, "Çoban kız fırtınada uçuruma düşen kuzuyu atkısıyla yukarı çeker").kusurlar;
  const TARIFSIZ = /ucuncu alanında yazılmamış/;
  assert.ok(film().some((k) => TARIFSIZ.test(k)), film().join());
  const tam = film({ ucuncu: KUZU });
  assert.ok(!tam.some((k) => TARIFSIZ.test(k)), tam.join());
});

test("finalde dinen fırtına dünyadan çıkar, önceki dış sahnelerde kendi cümlesiyle sürer; süren, içerideki ve yürekteki fırtınaya dokunulmaz", () => {
  // 31 Aralık: "The storm has subsided into a soft mist" finali "under a relentless storm" dünyasıyla çiziliyordu.
  const KIYI = "A stormy coastal village shore with jagged dark rocks and wet sand. The crashing white waves lie on the left, the broken wooden boat stands on the right. The sky is a heavy charcoal gray under a relentless storm, with sea spray misting the air.";
  const film = (dunya, olay, son = "He opens the gate, shoulders dropping. Medium shot.", yer = "") => ({ dunya, sahneler: [{ olay: "İpi çeker", yer, prompt: "He hauls the rope, back bending. Medium shot." }, { olay: "İpi bağlar", prompt: "He leans into the wind. Close-up." }, { olay, prompt: son }] });
  const x = dinenHava(film(KIYI, "Fırtına dindiğinde balıkçı yavruya sarılır", "He sits on the sand. The storm has subsided into a soft mist. Medium shot."));
  assert.equal(x.dunya, "A coastal village shore with jagged dark rocks and wet sand. The crashing white waves lie on the left, the broken wooden boat stands on the right. The sky is a heavy charcoal gray.");
  assert.deepEqual(x.sahneler.map((s) => s.prompt), ["He hauls the rope, back bending. A storm rages, hard wind driving through the air. Medium shot.", "He leans into the wind. Close-up.", "He sits on the sand. The storm has subsided into a soft mist. Medium shot."]);
  const SOKAK = "An ancient cobblestone street. The gate stands on the right. The sky is a heavy grey, filled with thick storm clouds. A sudden downpour creates splashing puddles on the uneven stones.";
  const y = dinenHava(film(SOKAK, "Yağmur dindiğinde muhafız kapıyı açar"));
  assert.equal(y.dunya, "An ancient cobblestone street. The gate stands on the right. The sky is a heavy grey, filled with thick clouds.");
  assert.ok(/back bending\. Heavy rain pours down\./.test(y.sahneler[0].prompt) && /The rain has passed, the air is still\. Medium shot\./.test(y.sahneler[2].prompt), JSON.stringify(y.sahneler));
  assert.equal(dinenHava(film("A white mountain pass, snow swirling in the air. A fierce blizzard hides the peaks.", "Tipi dinince kız kulübeye varır")).dunya, "A white mountain pass.");
  const noktasiz = dinenHava({ dunya: SOKAK, sahneler: [{ prompt: "He ties the rope" }, { olay: "Yağmur dindiğinde güler", prompt: "He smiles" }] });
  assert.deepEqual(noktasiz.sahneler.map((s) => s.prompt), ["He ties the rope. Heavy rain pours down.", "He smiles. The rain has passed, the air is still."]);
  assert.equal(dinenHava(film(SOKAK, "Yağmur dinince kapıyı açar", undefined, "Inside the gatehouse")).sahneler[0].prompt, "He hauls the rope, back bending. Medium shot.");
  for (const p of [film(SOKAK, "Yağmur altında muhafız kapıyı açar"), film(SOKAK, "Kaptan fırtınayı geçince karaya çıkar"), film(SOKAK, "Kızın içindeki fırtına diner"), film(SOKAK, "İçindeki fırtına dindi, muhafız gülümser"), film("A road under a light rain and thick fog. The gate stands on the left.", "Yağmur dindiğinde muhafız güler"), film("Interior of a cabin, rain lashing the window.", "Yağmur dindiğinde kız dışarı bakar"),
    film("A dry field under a clear blue sky.", "Yağmur dindiğinde çiftçi güler"), film("A violent storm rages over the cliffs. The boat lies on the left.", "Fırtına dindiğinde balıkçı güler"), { sahneler: null }, { dunya: SOKAK, sahneler: [{ prompt: "He runs." }] }]) assert.equal(dinenHava(p), p);
});

test("kuzuya bağlanan atkı kahramanın boynunda ikinci kez çizilmez: tariften çıkar, bağlanana dek boynunda olduğunu sahne söyler", () => {
  const KIZ = "A shepherd girl of sixteen with long dark brown hair, wearing a teal wool tunic and brown boots; a single bright violet silk scarf wrapped loosely around her neck.";
  const film = (iki, son = "She pulls the lamb into her chest.", karakter = KIZ, ad = "the violet scarf") => ({ karakter, nesne: { ad, tarif: "a long violet silk scarf" }, sahneler: [{ prompt: "She runs through the snow. Medium shot." }, { prompt: iki }, { prompt: son }] });
  const x = verilenParca(film("She hauls the violet scarf upward, feet digging in. The scarf is tied firmly around the lamb's middle."));
  assert.equal(x.karakter, "A shepherd girl of sixteen with long dark brown hair, wearing a teal wool tunic and brown boots.");
  assert.equal(x.sahneler[0].prompt, "She runs through the snow. The violet scarf is wrapped loosely around her neck. Medium shot.");
  assert.doesNotMatch(x.sahneler[2].prompt, /scarf/);
  assert.equal(verilenParca({ ...film("She ties the violet scarf to the branch."), sahneler: [{ prompt: "She runs through the snow" }, { prompt: "She ties the violet scarf to the branch." }] }).sahneler[0].prompt, "She runs through the snow. The violet scarf is wrapped loosely around her neck.");
  for (const p of [
    film("She pulls the violet scarf tighter around her neck."), film("The wind lifts the violet scarf behind her."),
    film("She ties the violet scarf to the branch.", "She walks home, the scarf around her neck again."),
    film("She ties the violet scarf to the branch.", undefined, KIZ.replace(" wrapped loosely around her neck", "")),
    film("She hauls the rope upward.", undefined, KIZ, "the rope"),
  ]) assert.deepEqual(verilenParca(p), p);
  // Atkı sahibinin üstünde kalan işte verilmiş sayılmaz (denetim, #826).
  for (const is of [
    "She pulls the scarf tighter", "She pulls the scarf over her nose against the dust", "She pulls the scarf", "She pulls the scarf to the side", "She wraps the scarf around the lower half of her face", "She wraps the scarf over the nose and mouth",
    "The scarf is wrapped tightly around her face", "She throws the scarf back over her shoulder", "She loops the scarf around the back of her head", "She holds the scarf to the light", "She uses the scarf",
  ]) assert.deepEqual(verilenParca(film(`${is}.`, "She walks on.")), film(`${is}.`, "She walks on."), is);
  for (const is of ["She ties the violet scarf to the branch", "She wraps the scarf around the lamb", "She throws the scarf over the edge", "She takes off the scarf", "She tears the scarf into strips", "She uses the scarf as a rope", "The scarf is tied to its collar"])
    assert.doesNotMatch(verilenParca(film(`${is}.`, "She walks on.")).karakter, /scarf/, is);
  // Belinden çözdüğü kayışla kapıyı bağlayan marangozun belinde ikinci kayış kalmaz (138. deneme).
  const KAYIS = "A man in his late 40s, wearing a charcoal canvas apron and worn leather work boots; a thick, dark brown aged leather strap is looped around his waist.";
  const kapi = (iki) => ({ karakter: KAYIS, nesne: { ad: "the thick leather strap", tarif: "a wide leather strap" }, sahneler: [{ prompt: "He heaves the wooden door upward. Medium shot." }, { prompt: iki }, { prompt: "He sits down." }] });
  for (const is of ["He pulls the thick leather strap through the narrow gap between the door and the frame.", "He secures the wooden door with the thick leather strap."]) {
    const x = verilenParca(kapi(is));
    assert.equal(x.karakter, "A man in his late 40s, wearing a charcoal canvas apron and worn leather work boots.", is);
    assert.equal(x.sahneler[0].prompt, "He heaves the wooden door upward. The thick leather strap is looped around his waist. Medium shot.");
  }
  for (const is of ["He pulls the leather strap tighter around his waist.", "He pulls the strap across the shoulder.", "He holds the lamp, the strap swinging.", "He secures the wooden door with a nail."]) assert.deepEqual(verilenParca(kapi(is)), kapi(is), is);
  // Ana nesne atkı olmasa da kahraman boynundakini çıkarıp tilkinin başını örtünce tarifte ikinci atkı kalmaz (31 Aralık).
  const AVCI = "A man in his late 40s, short grey hair; long brown coat, worn leather boots; a single mustard yellow scarf.";
  const avci = (ilk, is, son = "He walks on.", karakter = AVCI) => ({ karakter, nesne: { ad: "the rusty rifles", tarif: "two long iron rifles" }, sahneler: [ilk, is, son].map((prompt) => ({ prompt })) });
  const verdi = verilenParca(avci("The second hunter waits. He runs toward the passage. Medium shot.", "He pulls his mustard yellow scarf from his neck to cover the fox's head."));
  assert.equal(verdi.karakter, "A man in his late 40s, short grey hair; long brown coat, worn leather boots.");
  assert.equal(verdi.sahneler[0].prompt, "The second hunter waits. He runs toward the passage. The mustard yellow scarf is wrapped around his neck. Medium shot.");
  const kizdan = verilenParca(avci("She runs.", "She unwinds the violet scarf from around her neck and ties it to the pole.", "She smiles.", KIZ));
  assert.ok(!/scarf/.test(kizdan.karakter) && kizdan.sahneler[0].prompt === "She runs. The bright violet silk scarf is wrapped loosely around her neck.", JSON.stringify(kizdan));
  for (const is of ["He pulls his scarf from his neck up over his nose.", "He pulls his scarf from his neck to cover the lower half of his face.", "He pulls his scarf from his neck to wipe his brow.", "The second hunter pulls his scarf from his neck to cover the fox's head.", "She pulls the scarf from her neck to cover the fox's head."]) assert.match(verilenParca(avci("He runs.", is)).karakter, /mustard yellow scarf/, is);
  assert.match(verilenParca(avci("He runs.", "He takes the scarf off his neck and ties it to the pole.", "He wraps the scarf around his neck again.")).karakter, /mustard yellow scarf/);
  // Paltosunun ucundaki bez atın gözünü örterken palto ikinci bir bezle çizilmez (31 Aralık).
  const CIFTCI = "A man in his 70s, short silver hair, wearing a long charcoal wool coat, dark brown trousers and heavy leather boots; a single piece of bright saffron silk cloth tied to his coat hem.", BEZ = "the saffron silk cloth";
  const at = (is, iki = "He hauls the horse forward.") => verilenParca({ ...film(iki, "He stands on the grass.", CIFTCI, BEZ), sahneler: [is, iki, "He stands on the grass."].map((prompt) => ({ prompt })) });
  assert.doesNotMatch(at("He drags the horse. The horse's head is lowered, eyes covered by the saffron silk cloth.").karakter, /cloth/);
  const ikinci = at("He runs into the smoke.", "He pulls hard. The horse is blindfolded with the saffron silk cloth.");
  assert.ok(!/cloth/.test(ikinci.karakter) && ikinci.sahneler[0].prompt.endsWith("The saffron silk cloth is tied to his coat hem."), JSON.stringify(ikinci));
  for (const is of ["The man's mouth is covered by the saffron silk cloth.", "The smoke rises, his mouth covered with the saffron silk cloth.", "He coughs, mouth covered by the saffron silk cloth."]) assert.match(at(is).karakter, /cloth tied to his coat hem/, is);
});

test("adıyla anılmayan yavru kedi adını alır; adı geçen sahne, iki hayvanlı film ve dev yaratık kalır", () => {
  const KEDI = { ad: "the cat", tarif: "a tiny soaked ginger kitten" };
  const film = (prompt, ek = {}) => hayvaninAdi({ karakter: "A woman in her late 70s, petite and frail", ikinci: null, ucuncu: KEDI, sahneler: [{ prompt }], ...ek }).sahneler[0].prompt;
  assert.equal(film("She sews the button, eyes fixed on the tiny creature."), "She sews the button, eyes fixed on the cat.");
  for (const [x, ek] of [["The cat blinks. She holds the tiny creature.", {}], ["The giant creature rises.", {}], ["She lifts the tiny creature.", { ikinci: { ad: "the dog", tarif: "a brown dog" } }], ["He lifts the small creature.", { karakter: "A stray dog, brown fur" }]]) assert.equal(film(x, ek), x);
});

test("ışığın vurduğu kutu kendisi ışık saçmaz; fener, köz, göz, kristal ve kendiliğinden parlayan şey kalır", () => {
  const yaz = (prompt) => yansiyanIsik({ sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(yaz("He smiles. The small white box glows softly in the warm light."), "He smiles. The small white box is lit by the warm light.");
  assert.equal(yaz("The stone tiles glow under the intense light."), "The stone tiles are lit by the intense light.");
  for (const x of ["The antique lantern glows softly in the dim light.", "The robot's amber eye glows in the low light.", "The crystal glows under the pale light.", "The amulet glows brightly.", "The heated iron glows in the dark."]) assert.equal(yaz(x), x);
});

test("içkili, kumarlı, sigaralı konu aday olamaz; benzeyen gündelik sözler kalır", () => {
  for (const x of ["Osmanlı meyhanesinde hamal fıçıyı iki çırakla tutar.", "Kumarhanede son parasını koyan adam", "Sarhoş kaptan gemiyi kayalara sürer.", "Birasını döken garson", "ŞARAP mahzeninde kaybolan çocuk", "Sigarasını ormana atan sürücü"]) assert.ok(kisitliKonu(x), x);
  for (const x of ["Kumaral kız esrarengiz kutuyu açar.", "2000 rakımda biraz su arayan dağcı", "Sigara böreği saran nine", "Şarap rengi yelkeni diken terzi", "Birader kardeşini kurtarır.", "Çocuk kumsalda fıçıyı iter.", "Rakibini kurtaran boksör", "Şarapnel yarası olan asker", "Konağın esrarını çözen torun"]) assert.ok(!kisitliKonu(x), x);
});

test("iki çırağın sayısı sahnede de yazılır; düşen kişi yerde yatarken çizilir", () => {
  const CIRAKLAR = { ad: "the apprentice boys", tarif: "two young boys, 12 years old, messy dark hair" };
  const say = (prompt, ikinci = CIRAKLAR) => sayiliCogul({ ikinci, sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(say("The apprentice boys run toward the barrel. The apprentice boys shout."), "The two apprentice boys run toward the barrel. The apprentice boys shout.");
  assert.equal(say("He pulls the apprentice boys close."), "He pulls the two apprentice boys close.");
  for (const [x, k] of [["The two workers struggle.", { ad: "the two workers", tarif: "two older men" }], ["The villagers shout.", { ad: "the villagers", tarif: "a group of angry men" }], ["The princess runs.", { ad: "the princess", tarif: "two braids, a girl" }], ["The boy runs.", { ad: "the boy", tarif: "a boy with two scars" }]]) assert.equal(say(x, k), x);
  const dus = (prompt, ad = "the rival") => dusmusHali({ ikinci: { ad, tarif: "a runner" }, sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(dus("The rival collapses on the slick track, clutching his knee in pain."), "The rival lies on the slick track, clutching his knee in pain.");
  assert.equal(dus("Rain pours. She falls hard onto the wet cobblestones, one hand reaching for the letter."), "Rain pours. She lies on the wet cobblestones, one hand reaching for the letter.");
  for (const x of ["The bride collapses into him.", "He collapses on the cold ground.", "He falls to his knees on the floor.", "The column collapses onto the floor.", "Dust falls on the ground.", "He falls to the rhythm of the drum.", "The rival falls behind."]) assert.equal(dus(x), x);
});

test("deniz ve vadi ayakta durmaz, uçurum ve köprü durur", () => {
  const yaz = (dunya) => yatanYer({ dunya }).dunya;
  // Kapı, tezgâh, ocak ayakta durur, pencere ve çıkış bir açıklıktır; kopmuş, devrilmiş olan ve denizde yüzen yatar (138. deneme).
  assert.equal(yaz("A workshop. The heavy wooden door lies on the left, the workbench stands on the right."), "A workshop. The heavy wooden door stands on the left, the workbench stands on the right.");
  assert.equal(yaz("A dark archway, the exit lies on the left. The small window lies on the right."), "A dark archway, the exit is on the left. The small window is on the right.");
  for (const x of ["A street. The fallen wooden door lies on the left.", "The stormy sea lies on the right, the wooden door lies on the left.", "A field. The fallen tree lies on the left, the axe lies on the right.", "A room. The broken wooden table lies on the left."]) assert.equal(yaz(x), x);
  // Pencere, koridor, geçit ayakta durmaz; karyola yatmaz (82, 106, 131. denemeler).
  assert.equal(yaz("A ward. The rusted metal bed frame lies on the left, the long dark corridor stands on the right."), "A ward. The rusted metal bed frame stands on the left, the long dark corridor lies on the right.");
  assert.equal(yaz("A room. The broken bowl lies in the center, the window stands on the left."), "A room. The broken bowl lies in the center, the window is on the left.");
  assert.equal(yaz("The rocky shoreline lies on the left, the dark churning sea stands on the right. Dim light"), "The rocky shoreline lies on the left, the dark churning sea lies on the right. Dim light");
  assert.equal(yaz("The cave lies on the left, the village valley below stands on the right."), "The cave lies on the left, the village valley below lies on the right.");
  for (const x of ["The river lies on the left, the jagged cliffs stand on the right.", "The stone bridge over the river stands on the right.", "The old house by the sea stands on the left.", "The sea wall stands on the right.", "A fisherman stands on the left of the river."]) assert.equal(yaz(x), x);
});

test("sahnenin merceği tarz satırınınkiyle aynıdır; tarzda mercek yoksa yazarınki kalır", () => {
  const yaz = (prompt, gorsel) => tekMercek({ sahneler: [{ prompt }] }, gorsel).sahneler[0].prompt;
  assert.equal(yaz("He runs. Waist-up medium shot, 35mm lens, eye-level.", "Real live-action drama film frame, 50mm lens, soft warm light"), "He runs. Waist-up medium shot, 50mm lens, eye-level.");
  for (const [x, g] of [["Medium shot, 35mm lens.", "Real live-action film frame shot on 35mm, natural light"], ["Medium shot, long telephoto lens.", "Drama film frame, 50mm lens"], ["The camera lens on the table glints.", "Drama film frame, 50mm lens"]]) assert.equal(yaz(x, g), x);
});

test("kürek çekilen filmin teknesi dünyada yazar; kıyıda duran, dünyası tekneyi anlatan ya da kürek çekilmeyen film değişmez", () => {
  // 78. yerel senaryo: ilk sahne ağ çeken adamı gösteriyor, tekneyi hiçbir alan anlatmıyordu.
  const DENIZ = "The stormy sea lies on the left, the rocky coastline stands on the right.", KONU = "70 yaşındaki balıkçı ağlarını çekmek için kürek çekerken dalgayı görür";
  const film = (...x) => ({ karakter: "A man", dunya: DENIZ, sahneler: x.map((y) => (typeof y === "string" ? { prompt: y } : y)) });
  const AG = "He hauls the heavy fishing net.", KUREK = "The first assistant and the second assistant row frantically toward the rocky shore.", KIYI = { yer: "on the wet rocky shore", prompt: "He grips the box on the rocks." };
  assert.equal(guvertede(film(AG, KUREK, KIYI), KONU).dunya, `The wet wooden floor of a small weathered brown wooden rowing boat with two long oars. ${DENIZ}`);
  assert.match(guvertede(film(AG, "He pulls the wooden oars through the foam."), "Balıkçı küreklere asılır").dunya, /rowing boat/);
  for (const [konu, x] of [
    [KONU, film(AG, KUREK, KIYI.prompt)],
    [KONU, film("He walks along the pier.", KUREK)],
    [KONU, film(KUREK, { yer: "in the cabin", prompt: AG })],
    [KONU, { ...film(AG, KUREK), dunya: `A small blue boat rocks on the sea. ${DENIZ}` }],
    [KONU, film("Two rows of nets hang above him.", "A row of gulls watches.")],
    ["Bahçıvan kürek ile kar atar", film(AG, KUREK)],
  ]) assert.equal(guvertede(x, konu).dunya, x.dunya, `${konu} ${x.sahneler[0].prompt}`);
});

test("işin içindeki ana nesneye doğru çekilmez, itilmez; yeri dünyada yazan ya da koşulan nesnenin yönü kalır", () => {
  const yaz = (prompt, ad, dunya = "") => yonsuzDuran({ dunya, nesne: { ad }, sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(yaz("Soaked, he hauls the heavy fishing net from right to left toward the wooden box. His jaw is set.", "the wooden box"), "Soaked, he hauls the heavy fishing net. His jaw is set.");
  assert.equal(yaz("He and the second archaeologist push the ancient seal aside from right to left toward the metal rod.", "the metal rod"), "He and the second archaeologist push the ancient seal aside.");
  for (const [x, ad, dunya] of [
    ["He hauls the heavy ropes from right to left toward the sealed chest.", "the sealed chest", "The sealed chest lies on the left."],
    ["She runs from right to left toward the wooden box.", "the wooden box"],
    ["He pushes the cart from left to right toward the iron gate.", "the wooden box"],
    ["He drags the wooden box from left to right toward the door.", "the wooden box"],
  ]) assert.equal(yaz(x, ad, dunya), x);
});

test("elle yapılan işe yürüyüş yönü yazılmaz; yer değiştirenin, taşıyanın yönü kalır", () => {
  const yaz = (prompt) => yonsuzDuran({ sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(yaz("He kneels on the wet basalt rocks, struggling to wrap the old net around the injured bird from right to left toward the sea. His jaw is set."), "He kneels on the wet basalt rocks, struggling to wrap the old net around the injured bird. His jaw is set.");
  assert.equal(yaz("He sands a rusted metal piece from right to left toward the workbench, his shoulders tensing."), "He sands a rusted metal piece, his shoulders tensing.");
  assert.equal(yaz("He hammers the glowing horseshoe from left to right toward the anvil."), "He hammers the glowing horseshoe.");
  assert.equal(yaz("He leans over the tilted wooden chair, wrapping the leather strip around the fractured leg from left to right toward the workbench."), "He leans over the tilted wooden chair, wrapping the leather strip around the fractured leg.");
  assert.equal(yaz("She pulls a silver needle through the thick weave, leaning forward from left to right toward the stone house."), "She pulls a silver needle through the thick weave, leaning forward.");
  assert.equal(yaz("He moves the silver needle through the inner layers of the torn blanket from right to left toward the wooden table."), "He moves the silver needle through the inner layers of the torn blanket.");
  assert.equal(yaz("She draws the fine brush across the canvas from left to right toward the lamp, jaw set."), "She draws the fine brush across the canvas, jaw set.");
  for (const x of [
    "He pushes the file cabinet from right to left toward the door.", "He pushes the needle aside and rushes from right to left toward the door.",
    "He runs from right to left toward the cracked arch, boots thudding.", "He sits in the kayak, paddling from left to right toward the falls.", "She kneels on the sled, sliding from left to right toward the frozen gate.",
    "He kneels and pushes the crate from right to left toward the ramp.", "He crouches behind the wall as the enemy patrol from left to right toward the gate.", "He hauls the thick rope from right to left toward the chest.", "He crouches low, crawling from left to right toward the door.", "He leans over the handlebars, racing from left to right toward the gate.", "She bends over the oars, rowing from left to right toward the pier.", "She sews the sail. The boat drifts from left to right toward the pier.",
    "She sits on the galloping horse from left to right toward the hill.", "He sits on the cart from left to right toward the village.", "He sits tall in the saddle, trotting from left to right toward the gate.",
  ]) assert.equal(yaz(x), x);
});

test("kanadı yeni sarılan ya da kırık kuş aynı filmde uçmaz; iyileşirse, konu istiyorsa ya da başka bir şey havalanıyorsa olur", async () => {
  const film = (...olaylar) => ({ sahneler: olaylar.map((olay) => ({ olay, seslendirme: "Balıkçı kıyıda durdu." })) });
  const KONUSU = "Yaşlı balıkçı fırtınalı kıyıda yaralı bir martıyı kurtarmaya çalışır", SARAR = "Balıkçı, martının kanadını eski fileyle sıkıca bağlar.", UCAR = "Balıkçı gülümser, martı kanat çırparak gökyüzüne yükselir.";
  assert.equal(sariliUcan(KONUSU, film("Balıkçı kayalara diz çöker.", SARAR, UCAR)), UCAR);
  assert.equal(sariliUcan("Çocuk kanadı kırık bir güvercini saklar", film("Çocuk kutuyu açar.", "Güvercin havalanıp çatıya uçar.")), "Güvercin havalanıp çatıya uçar.");
  for (const [konu, f] of [
    [KONUSU, film(SARAR, "Balıkçı martıyı kucağında eve götürür.")], [KONUSU, film(SARAR, "Günler sonra martı kanat çırparak gökyüzüne yükselir.")], [KONUSU, film(SARAR, "Fırtına uçurtmayı gökyüzüne yükseltir.")],
    [KONUSU, film("Martılar havalanır.", SARAR)], ["Kanadı kırık kartal iyileşip göğe yükselir", film(SARAR, UCAR)], ["Balıkçı ağa takılan martıyı çözer", film("Balıkçı ağı keser.", UCAR)], [KONUSU, film(SARAR, "Kurtarma helikopteri havalanır, kuş kutuda uyur.")],
    // Kanat kuşun değilse, araya başka nesne giriyorsa ya da uçan başka bir kuşsa kusur yoktur (denetim, #831).
    ["", film("Kız pencerenin kırık kanadını bağlar.", "Bir kuş havalanır.")], ["Kanadı kırık uçağı onaran pilot", film("Pilot motoru söker.", "Martılar havalanır.")], ["", film("Usta değirmenin kanadını halatla bağlar.", "Kuş havalanır.")],
    ["", film("Kız kelebeğin kanadını sarar.", "Kuş göğe yükselir.")], ["", film("Çocuk meleğin kanadını sarar.", "Güvercin havalanır.")], ["", film("Kartal yavrusunu kanadıyla sararak korur.", "Kartal havalanır.")],
    [KONUSU, film(SARAR, "Martılar havalanır.")], [KONUSU, film(SARAR, "Kartal havalanır.")], [KONUSU, film(SARAR, "Martı kutuda uyurken helikopter havalanır.")], ["", film("Balıkçı martının kanadını tutup yelkeni bağlar.", UCAR)], ["", film("Kız kartalın yavrusunun kanadını sarar.", "Kartal havalanır.")],
  ]) assert.equal(sariliUcan(konu, f), "", JSON.stringify(f));
  for (const f of [film("Balıkçı leyleğin kanadını sarar.", "Leylek göğe yükselir."), film("Kız ördeğin kırık kanadını temiz bir bezle sarar.", "Ördek havalanır."), film("Doktor kartalın kanadına atel takar.", "Kartal kanat çırparak göğe yükselir."), film("Kız kuş yavrusunun kanadını sarar.", "Yavru kuş havalanır."), film("Martının kanadı kırık.", "Kuş birden balıkçının avucundan havalanır.")]) assert.equal(sariliUcan("", f), f.sahneler[1].olay);
  const hakem = () => ({ istek: "kuşu kurtarmak", sonuc: "oldu", olmaz: "", sans: "", ayni: "", geri: "", eksik: "", yeni: "kolye", puan: { kanca: 6, merak: 6, surpriz: 6, duygu: 6, akis: 6 } });
  const [okunan] = await groqla(hakem, () => hikayeOku(ENV(), KONUSU, film("Balıkçı kayalara diz çöker.", SARAR, UCAR), "duygu", [], 9000));
  assert.deepEqual(okunan.kusurlar, ["olmaz"]);
  assert.match(okunan.notlar[0], /yeni sarılmış kuş birkaç saniye sonra uçamaz/);
});

test("dev sütunu, kayayı kimse çıplak elle kaldıramaz; omuzla tutmak, itmek, makara, robot ve küçük taş olur", async () => {
  const film = (olay) => ({ sahneler: [{ olay: "Usta tozu siler.", seslendirme: "Usta durdu." }, { olay, seslendirme: "Usta durdu." }] });
  const KALDIRIR = "Seksen yaşındaki mermer ustası, dev sütunu ağır ağır kaldırırken zemindeki tozların sızdığını fark eder.";
  assert.equal(devKaldiran("Mermer ustası sütunu yerine oturtur", film(KALDIRIR)), KALDIRIR);
  for (const x of ["Çoban devasa kayayı iki eliyle havaya kaldırır.", "Adam koca bir kayayı tek başına kaldırır.", "Kız dev taş heykeli zorlanarak kaldırır.", "Adam dev kayayı başının üstüne kaldırır."]) assert.equal(devKaldiran("Çoban yolu açar", film(x)), x);
  for (const [konu, x] of [
    ["", "Usta dev sütunu makarayla yavaşça kaldırır."], ["", "Arkeolog sarsılan dev sütunu omuzlayarak tutar."], ["", "Kemerin altındaki küçük kızın üstündeki taşı kaldırır."], ["", "Çocuklar devasa kapıyı omuzlarıyla iter."],
    ["Robot işçi tapınağı onarır", KALDIRIR], ["", "Usta dev sütunun yanında elini kaldırır."], ["", "Usta dev sütunu görünce kollarını kaldırır."], ["", "Adam dev kayayı kaldıramaz, geri çekilir."], ["", "Turist dev heykelin önündeki kaldırımda oturur."],
    ["", "Usta dev heykeli örten bezi kaldırır."], ["", "Asker dev heykeli selamlayıp şapkayı kaldırır."], ["", "Usta dev sütunu temizlerken fırçayı kaldırır."], ["", "Asker dev heykeli selamlayarak el kaldırır."], ["", "Kocaman adam küçük heykeli kaldırır."], ["", "Usta dev heykeli silmek için bez kaldırır."],
  ]) assert.equal(devKaldiran(konu, film(x)), "", x);
});

test("dünyadaki eşya ana nesneyle aynıysa onun adını alır; rengi, malzemesi ya da sayısı başka olan kalır", () => {
  const yaz = (dunya, ad, tarif = "") => esyaninAdi({ dunya, nesne: { ad, tarif } }).dunya;
  // El kadar ana nesne ile dünyadaki büyüğü iki ayrı eşyadır (denetim, #831).
  for (const [d, ad, tarif] of [["The giant clock rises above the square.", "the pocket clock"], ["The large boat rests on the shore.", "the toy boat"], ["The large key rests on the wall.", "the brass key", "palm-sized, polished brass"]]) assert.equal(yaz(d, ad, tarif), d);
  assert.equal(yaz("Interior of a temple. The giant column lies on the left, the altar stands on the right.", "the marble column"), "Interior of a temple. The marble column lies on the left, the altar stands on the right.");
  assert.equal(yaz("A shore. The waves lie on the left, the broken wooden boat stands on the right.", "the small wooden boat", "a small, battered wooden boat with peeling white paint, palm-sized in scale"), "A shore. The waves lie on the left, the small wooden boat stands on the right.");
  assert.equal(yaz("A tunnel. The rusted iron valve stands on the right.", "the rusty valve", "an arm-long iron wheel, orange with rust"), "A tunnel. The rusty valve stands on the right.");
  for (const [d, ad, tarif] of [["A shore. The broken wooden boat stands on the right.", "the wooden toy boat", "a small carved boat"], ["The broken wooden boat stands on the right.", "the small red boat", "a freshly painted red boat"], ["The rusted iron gate stands on the right.", "the wooden gate", "a heavy oak gate"]]) assert.equal(yaz(d, ad, tarif), d);
  assert.equal(yaz("A square. The well lies on the left, a massive old statue stands on the right.", "the old bronze statue"), "A square. The well lies on the left, the old bronze statue stands on the right.");
  for (const [d, ad] of [["The red door stands on the left.", "the stone door"], ["The giant column lies on the left, a broken column stands on the right.", "the marble column"], ["The tall columns stand on the left.", "the marble column"], ["The giant column of smoke rises.", "the marble column"], ["The giant altar stands on the left.", "the marble column"], ["The massive wooden chest lies on the left.", "the wooden chest"]]) assert.equal(yaz(d, ad), d);
});

test("finalin dayandığı ipucu eşyası olayda yazıyorsa karede de görünür; adı bilinmeyen, aranan ya da zaten görünen eşyaya dokunulmaz", () => {
  const TUFEK = "Avcıların elindeki boş ve paslı av tüfekleri", KOSU = "İki avcı, ellerindeki boş tüfeklerle tilkiyi takip eder.", KOSAR = "He runs across the cobblestones, boots striking the stone.";
  assert.equal(ipucuGorunmeyen(TUFEK, KOSU, KOSAR, "the rusty hunting rifles"), "the rusty hunting rifles");
  assert.equal(ipucuGorunmeyen(TUFEK, KOSU, KOSAR, "the red scarf"), "the rifle"); // ana nesne başka eşyaysa sözlükteki ad
  assert.equal(ipucuGorunmeyen("Oduncunun yere bıraktığı tüylü şapka", "Oduncu şapkasını yere bırakır.", "He kneels on the dry needles.", ""), "the hat");
  for (const [ipucu, olay, gorunen, filmde] of [
    [TUFEK, KOSU, `${KOSAR} The rusty rifle hangs on his back.`], [TUFEK, "Avcılar tilkiyi kucaklar.", KOSAR], ["Kovanın içindeki kanat çırpışları", KOSU, KOSAR], [undefined, undefined, KOSAR],
    ["Oyuncakçının eski önlüğü", "Yaşlı oyuncakçı kapıya koşar.", KOSAR], ["Çanaktaki kırık taş", "Kadın çanağı taşır.", KOSAR], ["Kutup yıldızı", "Kaptan kutup yıldızına bakar.", KOSAR], ["Uzaktan gelen çan sesi", "Çoban çan sesini duyar.", KOSAR],
    ["Kızın kaybettiği mektup", "Kız kayıp mektubu arar.", KOSAR], ["Yere düşen yüzü koyun adam", "Adam yüzükoyun yatar.", KOSAR], ["Mezardaki kırık kitabe", "Arkeolog kitabeyi siler.", KOSAR], ["Kapının anahtar deliği", "Kız anahtar deliğinden bakar.", "She peers through the keyhole."], ["Kapıdaki posta kutusu", "Kadın posta kutusuna uzanır.", "She reaches for the mailbox."], ["Kayadaki deniz feneri", "Kaptan fenere doğru kürek çeker.", "He rows toward the lighthouse."],
    ["Ağa sıkışmış fotoğraf", "Balıkçı fotoğrafı fark eder.", "He pulls the needle. Close-up of the face, 50mm lens.", "He lifts the old photograph."],
  ]) assert.equal(ipucuGorunmeyen(ipucu, olay, gorunen, "", filmde), "", olay);
  assert.equal(ipucuGorunmeyen("Duvardaki eski fener", "Madenci feneri yere bırakır.", `${KOSAR} Soft light hits his chest.`), "the lantern");
  assert.equal(ipucuGorunmeyen("Dedesinin tahta kutusu", "Çocuk kutuyu göğsüne bastırır.", "He runs, arms against his chest."), "the box");
  // Denetimin örnekleri (#854): orada olmayan eşya kahramanın eline yazılmaz.
  for (const [ipucu, olay] of [
    ["Kaptanın pusulası", "Kaptan pusulasını arıyor."], ["Kaptanın pusulası", "Kaptan pusulasını arıyordu."], ["Kaptanın pusulası", "Kaptan pusulasının arayışında yürür."], ["Kaptanın pusulası", "Kaptan pusulasını bulamaz."], ["Kaptanın pusulası", "Kaptan pusulasını bulamayınca durur."],
    ["Kadının yüzüğü", "Kadın yüzüğünün çalındığını anlar."], ["Kadının yüzüğü", "Kadın çalınan yüzüğün izini sürer."], ["Kızın kolyesi", "Kız kolyenin olmadığını görür."], ["Çocuğun atkısı", "Çocuk atkısını özler."], ["Evin anahtarı", "Adam elektrik anahtarına basar."],
    ["Dedenin kitabı", "Kız kitaplığın önünde durur."], ["Avcının bıçağı", "Avcı bıçak sırtı kayalıkta yürür."], ["Adamın gözlüğü", "Gözlüklü adam kapıya koşar."], ["Madencinin feneri", "Çocuk Fenerbahçe formasıyla koşar."], ["Kadının yüzüğü", "Kadın yüzük parmağını sarar."],
    ["Heykelin kırık ucu", "Heykeltıraş taşı yontar."], ["Kuşun yuvası", "Top yokuştan yuvarlanır."], ["Kuşun tüyü", "Tüy gibi hafif kız koşar."], ["Kuşun tüyü", "Adamın tüyleri ürperir."], ["Eski kase", "Kız kaseti takar."], ["Eski zarf", "İki gün zarfında köye varır."],
  ]) assert.equal(ipucuGorunmeyen(ipucu, olay, KOSAR), "", olay);
  for (const [ipucu, olay, ad] of [["Kulenin çanı", "Çırak çanı çalar.", "the bell"], ["Kapının zili", "Postacı zili çalar.", "the bell"], ["Kaptanın pusulası", "Kaptan arada bir pusulasına bakar.", "the compass"], ["Dedenin kitabı", "Kız kitabı göğsüne bastırır.", "the book"], ["Avcının bıçağı", "Avcı arabadan bıçağını alır.", "the knife"], ["Kumaşın altındaki kuş yuvası", "Kumaşın altındaki yuva görünür.", "the nest"], ["Sütundan sızan tüy", "Arkeolog tüyü fark eder.", "the feather"]]) assert.equal(ipucuGorunmeyen(ipucu, olay, KOSAR), ad, olay);
  assert.equal(ipucuGorunmeyen("Yoksul kızın kolyesi", "Yoksul kız kolyesini sıkar.", KOSAR), "the necklace");
  // Görüntü yazarı baştan uyarılır; yine unutursa o sahne düzeltmeye gider.
  assert.match(ipucuSatiri(TUFEK, [KOSU, "Tüfeklerini yere fırlatırlar.", "Tilkiyi çekerler."]), /^Finalin ipucu \("Avcıların elindeki boş ve paslı av tüfekleri"\) .*: 1\. ve 2\. sahnenin prompt'u onu İngilizce adı/);
  // Hiçbir olayın yazmadığı ipucu ilk sahneye konur; sözlükte olmayan eşya sözünden tanınır. Ses, koku, aranan eşya ve olaysız hikâye satır istemez.
  assert.match(ipucuSatiri("Çuvalın altından sarkan eski bir köpek tasması", ["Muhafız sandığı iter.", "Çuvalı köpeğin üstüne çeker."]), /hiçbir olay onu yazmıyor, bu yüzden 1\. sahnenin/);
  assert.match(ipucuSatiri("Çırağın elindeki renkli iplik yumağı", ["Çırak korkuluğa yaslanır.", "Çırak yumağını kavrar."]), /durur: 2\. sahnenin/);
  assert.match(ipucuSatiri("Tarladaki eski pulluk", ["Çiftçi pulluğa asılır."]), /durur: 1\. sahnenin/);
  for (const [ipucu, ...olay] of [["Kovanın içindeki ses", KOSU], ["Saatin içinden gelen tıkırtı", KOSU], ["Kızın kaybettiği mektup", "Kız kayıp mektubu arar."], ["Kadının asmaların dibine sakladığı kedi yavrusu", KOSU], [TUFEK, "", ""], ["", KOSU], [undefined, KOSU]]) assert.equal(ipucuSatiri(ipucu, olay), "", ipucu);
  // Hiçbir olayın yazmadığı ipucu ilk kez finalde görünüyorsa cevapla birlikte gelir (49. deneme).
  const TASMA = "Çuvalın altından sarkan eski bir köpek tasması", OLAYLAR = ["Muhafız sandığı iter.", "Çuvalı köpeğin üstüne çeker.", "Çuvalı kaldırır."];
  assert.equal(ipucuGecKalan(TASMA, OLAYLAR, "A tunic with a high collar. He pushes the chest."), "the leather collar");
  for (const [ipucu, olaylar, onceki] of [
    [TASMA, OLAYLAR, "An old leather collar hangs from the sack."], [TASMA, ["Muhafız tasmayı bulur.", ...OLAYLAR], "He runs."], ["Çuvaldan gelen zil sesi", OLAYLAR, "He runs."], ["Kızın kaybettiği mektup", OLAYLAR, "He runs."], ["Sandığın içindeki eski mektup", OLAYLAR, "He runs."], ["Paltonun altına sakladığı mektup", OLAYLAR, "He runs."], ["Tarladaki pulluk", OLAYLAR, "He runs."], [TASMA, ["", "", ""], "He runs."], [undefined, OLAYLAR, ""],
  ]) assert.equal(ipucuGecKalan(ipucu, olaylar, onceki), "", String(ipucu));
  // Ölüm, suskunluk, durma karede eşya değildir; aynı seslerle biten tasma, düğme, parmaklık ve listede olmayan kafes yazılır. Halatın izi halat değildir.
  for (const x of ["Annesinin ölümü", "Yaşlı kadının suskunluğu", "Saatin durması", "Dedesine olan özlemi", "Çocuğun hastalığı", "Babasının anısı", "Kadının boş bakışları", "Kedinin hep aynı yöne baktığı", "Ustanın sabrı"]) assert.equal(ipucuSatiri(x, OLAYLAR), "", x);
  for (const x of ["Yerdeki ekmek kırıntıları", "Masadaki boş kafes", "Kapıdaki halat izi", "Köpeğin boynundaki tasması", "Çocuğun kopan düğmesi", "Kapının paslı parmaklığı", "Teknenin balığı", "Ceketin yaması", "Odadaki sandığı", "Kedinin yastığı", "Bebeğin örgü patiği", "Kamyonun lastiği", "Tahtadaki çentiği", "Yelkenin yırtığı", "Dedenin boş koltuğu", "Ormandaki kütüğü", "Karlı patika"]) assert.match(ipucuSatiri(x, ["Adam koşar.", "Adam durur.", "Adam bakar."]), /1\. sahnenin prompt'u/, x);
  assert.match(ipucuSatiri("Ağın arasından görünen küçük, titreyen bir tüy", OLAYLAR), /Rengi finaldeki hayvanınkiyle aynıdır\.\n$/);
  for (const x of ["Kapıdaki çamurlu pati", "Kedinin patisi", "Kartalın kırık pençesi", "Atın yelesi", "Yerdeki tüyler"]) assert.match(ipucuSatiri(x, OLAYLAR), /hayvanınkiyle/, x);
  for (const x of ["Kapının kırık kanadı", "Zarfın üstündeki eski pulu", "Köpeğin boynundaki tasması", "Ormandaki karlı patika", "Çocuğun kırmızı yelek", "Bebeğin örgü patiği"]) assert.doesNotMatch(ipucuSatiri(x, OLAYLAR), /hayvanınkiyle/, x);
  assert.equal(ipucuGecKalan("Kapıdaki halat izi", ["Adam koşar.", "Adam durur."], ""), "");
  assert.equal(ipucuGecKalan("Kapıdaki kopuk halat", ["Adam koşar.", "Adam durur."], ""), "the rope");
  const film = (olay, prompt = SAHNELER[0], ek = {}) => { const p = paket([prompt, ...SAHNELER.slice(1)], ek); p.kurgu = { ...p.kurgu, ipucu: "Demircinin boynundaki eski madalya" }; p.sahneler[0].olay = olay; return p; };
  const OLAY = "Demirci madalyasını sıkıp ocağa koşar.", eksik = olc(film(OLAY)), [KUSUR] = Object.entries(eksik.nerede).find(([, n]) => n[0].soz === "the medal") || [];
  assert.match(KUSUR || "", /ipucu eşyası/);
  assert.deepEqual(eksik.nerede[KUSUR], [{ no: 1, soz: "the medal" }]);
  assert.ok(!olc(film("Demirci boynundaki madalyayı sıkıp ocağa koşar.")).kusurlar.includes(KUSUR)); // boynunda olduğu belli olanı kod kendisi yazar (olayinEsyasi)
  for (const p of [film("Demirci ocağa koşar."), film(OLAY, `${SAHNELER[0]} A tarnished silver medal swings on his chest.`), film(OLAY, undefined, { karakter: DEMIRCI.replace(/\.?$/, "; a tarnished silver medal around his neck.") })]) assert.ok(!olc(p).kusurlar.includes(KUSUR), JSON.stringify(olc(p).kusurlar));
  const gec = olc(film("Demirci ocağa koşar."));
  assert.deepEqual(gec.nerede["hikâyenin ipucu finalden önce hiçbir prompt'ta görünmüyor"], [{ no: 1, soz: "the medal" }]);
  assert.ok(!eksik.kusurlar.some((k) => /finalden önce/.test(k)));
  // Olay yazılmayınca yerine anlatıcının sözü geçer: "Boynundaki madalya ona yetiyordu" karede madalya istemez.
  const sozlu = film(OLAY); sozlu.sahneler[0].olay = sozlu.sahneler[0].seslendirme = "Boynundaki madalya ona yetiyordu, ocağa doğru koştu!";
  assert.ok(!olc(sozlu).kusurlar.includes(KUSUR));
  const istek = (ipucu) => goruntuIstegi("Yaşlı demirci ocağını canlandırır", { kurgu: { kahraman: "yaşlı demirci", ipucu }, sahneler: [{ olay: OLAY, seslendirme: "a" }, { olay: "Ocak yanar.", seslendirme: "b" }, { olay: "Güler.", seslendirme: "c" }] }, TARZLAR.duygu, { sahne: 3, sure: 5, boyut: "1080x1920" });
  assert.match(istek("Demircinin boynundaki eski madalya"), /Finalin ipucu \("Demircinin boynundaki eski madalya"\) .* 1\. sahnenin/);
  assert.doesNotMatch(istek("Ocağın kokusu"), /Finalin ipucu/);
});

test("kovalanan hayvan 'turuncu şekil' diye anılmaz: yalnızsa adıyla yazılır, yanında başkası varsa bakış ileriye döner", () => {
  const TILKI = { ad: "the fox", tarif: "a small wild fox with thick orange fur" }, AVCI = { ad: "the second hunter", tarif: "a younger man in his 20s, lean build" };
  const yaz = (prompt, ek = { ikinci: AVCI, ucuncu: TILKI }) => hayvaninAdi({ karakter: "A man in his late 40s, sturdy build", ...ek, sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(yaz("He runs, eyes fixed on the fleeing orange shape."), "He runs, eyes fixed on the fleeing fox.");
  assert.equal(yaz("He and the second hunter run, eyes fixed on the fleeing orange shape ahead."), "He and the second hunter run, eyes fixed straight ahead.");
  assert.equal(yaz("His gaze is locked on the trapped animal, jaw set.", { ikinci: TILKI }), "His gaze is locked on the trapped fox, jaw set.");
  for (const x of ["He runs, eyes fixed on the fleeing orange shape. The fox darts ahead.", "His eyes stay fixed on the distant shape of the ship.", "He runs, eyes fixed on the horizon."]) assert.equal(yaz(x), x);
  // Köpekli filmde "the creature" karşıdaki yaratık olabilir: kaçtığı yazmıyorsa söz kalır.
  const KOPEK = { ikinci: { ad: "the dog", tarif: "a large shaggy brown sheepdog" } };
  assert.equal(yaz("He raises the torch, eyes fixed on the creature.", KOPEK), "He raises the torch, eyes fixed on the creature.");
  assert.equal(yaz("He runs, eyes fixed on the fleeing animal.", KOPEK), "He runs, eyes fixed on the fleeing dog.");
  const kayikci = { ikinci: AVCI };
  assert.equal(yaz("He rows, eyes fixed on the dark shape.", kayikci), "He rows, eyes fixed on the dark shape.");
});

test("aynı kutu bir sahnede metal, finalde ahşap olmaz", () => {
  const olay = (...o) => tekMalzeme(o.map((x) => ({ olay: x, seslendirme: x }))).map((x) => x.olay).join(" | ");
  // 78. yerel senaryo: balıkçı ağın dibinde metal kutu görüyor, kıyıda ahşap kutu çıkarıyordu.
  assert.equal(olay("Gözü ağın dibindeki metal kutuya takılır.", "Dalga yaklaşır.", "Ağların arasından eski bir ahşap kutuyu çıkarır."), "Gözü ağın dibindeki ahşap kutuya takılır. | Dalga yaklaşır. | Ağların arasından eski bir ahşap kutuyu çıkarır.");
  assert.match(olay("Uzakta metal bir sandığı fark eder, koşar.", "Koşar.", "Ahşap sandığı açar."), /^Uzakta ahşap bir sandığı/);
  assert.match(olay("Çamurda cam kolye parlar.", "Eğilir.", "Altın kolyeyi takar."), /^Çamurda altın kolye parlar/);
  // Denetimin ters örnekleri (#862): kırılan, itilen, açılan, atılan ya da alet olan eşya başkasıdır.
  for (const x of [["Müzedeki cam kutuyu kırar.", "Kaçar.", "Altın kutuyu masaya koyar."], ["Demir çubukla taşı kaldırır.", "Kazar.", "Kristal çubuğu bulur."], ["Taş levhayı iter.", "Eğilir.", "Altın levhayı okur."], ["Plastik kutuyu çöpe atar.", "Yürür.", "Ahşap kutuyu açar."], ["Tahta sandığı açar, boştur.", "Yanındaki demir sandığı fark eder.", "Demir sandığı kaldırır."], ["Metal bir sandığı taşır.", "Koşar.", "Ahşap sandığı açar."], ["Metal kutuyu görür ve kırar.", "Koşar.", "Ahşap kutuyu açar."]]) assert.equal(olay(...x), x.join(" | "));
  // İç içe iki kutu, öteki kutu, iki ayrı kılıç ve iki ayrı duvar olduğu gibi kalır.
  for (const x of [["Ahşap kutuyu açar.", "Kutunun içinden küçük metal kutu çıkar."], ["Ahşap kutuyu taşır.", "Diğer metal kutuyu açar."], ["Tahta kılıcını sallar.", "Kral ona çelik kılıcı verir."], ["Taş duvarı iter.", "Tahta duvarı kırar."], ["Demir levhayı kaldırır.", "Metal levhayı atar."]]) assert.equal(olay(...x), x.join(" | "));
});

test("iki adamdan yaşlısı, oğlunun cümlesinde \"the old man\" diye anılır", () => {
  const YASLI = "A man in his late 70s, frail build, weathered face", OGUL = { ad: "the son", tarif: "a man in his late 30s, short dark hair, wearing a navy blue jacket" };
  const yaz = (prompt, karakter = YASLI, ikinci = OGUL) => yasliAdam({ karakter, ikinci, sahneler: [{ prompt }] }).sahneler[0].prompt;
  // 79. yerel senaryo: iki kişi de "a man", omzuna dokunulan belli değildi.
  assert.equal(yaz("The son reaches out, gently touching the man's shoulder. The man's expression shifts."), "The son reaches out, gently touching the old man's shoulder. The old man's expression shifts.");
  assert.equal(yaz("The son hugs the man.", "An elderly man, thin white hair"), "The son hugs the old man.");
  assert.equal(yaz("The son hugs the man.", "A man in his late sixties, tall"), "The son hugs the old man.");
  for (const [x, k, i] of [
    ["The son hugs the man.", "A man in his 40s, short dark hair"],
    ["The boy hugs the man.", YASLI, { ad: "the boy", tarif: "a 5-year-old boy, messy hair" }],
    ["The friend hugs the man.", YASLI, { ad: "the friend", tarif: "a man in his 70s, white beard" }],
    ["The young man hugs the man.", YASLI, { ad: "the young man", tarif: "a man in his 20s, dark hair" }],
    ["He looks up at the man beside him.", YASLI],
    ["The daughter hugs the man.", YASLI, { ad: "the daughter", tarif: "a woman in her 30s, dark hair" }],
  ]) assert.equal(yaz(x, k, i), x);
});

test("özel adıyla anılan kahraman zamire döner; yan kişinin adı, cins ad ve tarifte yazan ad kalır", () => {
  // 81. yerel senaryo: "Şef kedi Pamuk", tarif adsız bir kedi; görüntü modeli Pamuk'un kim olduğunu bilmez.
  const KEDI = "A fluffy white Persian cat with bright amber eyes, a silk ribbon tied around his neck", FARE = { ad: "the mouse", tarif: "a tiny brown field mouse" };
  const yaz = (prompt, { karakter = KEDI, kahraman = "Şef kedi Pamuk ve küçük fare dostu", ikinci = FARE } = {}) => adiylaAnilan({ karakter, ikinci, kurgu: { kahraman }, sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(yaz("Pamuk rolls out dough. Pamuk's ears twitch. The mouse smiles at Pamuk as Pamuk slides the pizza. Pamuk and the mouse sit close."), "He rolls out dough. His ears twitch. The mouse smiles at him as he slides the pizza. He and the mouse sit close.");
  assert.equal(yaz("Elif runs. The dog follows Elif's bag.", { karakter: "A 7-year-old girl, brown hair", kahraman: "Elif ile köpeği" }), "She runs. The dog follows her bag.");
  for (const [x, ek] of [
    ["Pamuk rolls out dough.", { karakter: `Pamuk, ${KEDI}` }],
    ["Ayşe runs. He follows.", { kahraman: "Ali ve Ayşe", ikinci: { ad: "Ayşe", tarif: "a girl" } }],
    ["The Robot runs. Robot arms swing.", { kahraman: "Robot" }],
    ["Balıkçı runs. He follows.", { kahraman: "yaşlı balıkçı" }],
  ]) assert.equal(yaz(x, ek), x);
});

test("havadaki bulutun yeri dünyada yazmaz, önlüklü kedi dört ayak üstünde durmaz", () => {
  const d = (dunya) => duzgunTarif({ dunya }).dunya, k = (karakter) => duzgunTarif({ karakter }).karakter;
  assert.equal(d("A cozy kitchen. The flour cloud lies on the left, the wooden counter stands on the right. Warm light."), "A cozy kitchen. The wooden counter stands on the right. Warm light.");
  assert.equal(d("The old barn stands on the left, while the thick smoke rests on the right."), "The old barn stands on the left.");
  for (const x of ["The smoke-filled alley lies on the left, the gate stands on the right.", "The red dust lies on the left, the glass dome stands on the right.", "The lighthouse stands on the left, the sea lies on the right."]) assert.equal(d(x), x);
  assert.equal(k("A white cat, standing on four paws, wearing a teal apron, no visible clothing on limbs, a ribbon around his neck."), "A white cat, standing upright on his hind legs, wearing a teal apron, a ribbon around his neck.");
  for (const x of ["A grey wolf, standing on four paws, wearing a red collar.", "A man with no beard, wearing a coat.", "A brown horse with a glossy coat, standing on four legs.", "A golden retriever wearing an orange rescue vest, standing on four legs.", "A white donkey in a festive dress blanket, standing on four legs."]) assert.equal(k(x), x);
});

test("spor salonunda ağızdan buhar çıkmaz, sıçrayanın ayakları görünür, kumaş hışırtısı çizilmez", () => {
  // 88. yerel senaryo: kadın basketbolcu son saniyede sayı atıyor.
  const SALON = "Interior of a large basketball arena, polished oak floor, midday light from high skylights";
  const yaz = (dunya, prompt) => buharsizNefes({ dunya, sahneler: [{ prompt }] }).sahneler[0].prompt;
  // 30 Aralık canlı paketi: yanan demirci ocağının başında ağızdan buhar çıkıyordu; soğuk gecede kalır.
  assert.equal(yaz("Interior of a modest stone forge, pale gray afternoon", "He walks toward the glowing forge. His face stays fixed on the flame, breath visible in the cool air."), "He walks toward the glowing forge. His face stays fixed on the flame.");
  assert.equal(yaz("A snowy forest at night", "He feeds the crackling fire, breath visible in the cold air."), "He feeds the crackling fire, breath visible in the cold air.");
  assert.equal(yaz(SALON, "She dribbles the ball toward the hoop, her breath heavy and visible. Her damp forehead shines."), "She dribbles the ball toward the hoop, her breath heavy. Her damp forehead shines.");
  assert.equal(yaz(SALON, "His breathing is heavy and visible."), "His breathing is heavy.");
  for (const [dunya, prompt] of [["Interior of a frozen warehouse, midday", "Her breath heavy and visible."], [SALON, "His breathing is heavy and visible in the cold air."], ["A rocky ridge under a pale sky", "Her breath heavy and visible."], [SALON, "The ball is heavy and visible."]]) assert.equal(yaz(dunya, prompt), prompt);
  assert.equal(bacakKadraji("She leaps high into the air toward the hoop. Waist-up medium shot, 35mm lens."), "She leaps high into the air toward the hoop. Medium wide shot, 35mm lens.");
  for (const x of ["Her heart leaps. Waist-up medium shot.", "The cat jumps off the shelf. Waist-up medium shot.", "She leaps into the air. A close-up of the face."]) assert.equal(bacakKadraji(x), x);
});

test("ana nesneyle aynı eşya sabit tariften çıkar; başka eşya, iki eşya ve hiçbir sahnede anılmayan eşya kalır", () => {
  const yaz = (karakter, ad = "the rusted baseball bat", prompt = "He swings the rusted baseball bat") => elindekiNesne({ karakter, nesne: { ad, tarif: "a heavy bat" }, sahneler: [{ prompt }] }).karakter;
  assert.equal(yaz("A lean man, dark trousers; he carries a heavy, rusted iron baseball bat."), "A lean man, dark trousers.");
  assert.equal(yaz("A lean man in a grey coat, holding an old baseball bat, wearing brown boots"), "A lean man in a grey coat, wearing brown boots");
  for (const x of ["A lean man; he carries a canvas bag.", "A lean man; he carries a bat and a lantern.", "A lean man with a bat tattoo on his arm."]) assert.equal(yaz(x), x);
  // Çantanın içinden görünen mektup taşınan eşyanın kendisi değildir; silinen parça ilk virgülde biter, saç kalır.
  const mektup = "A lean man, carrying a brown leather bag with a red letter sticking out, grey hair";
  assert.equal(yaz(mektup, "the letter", "He opens the letter"), mektup);
  assert.equal(yaz("A lean man, carrying an old bat with a taped grip, grey hair", "the bat", "He swings the bat"), "A lean man, grey hair");
  assert.equal(yaz("A lean man; he carries a baseball bat.", "the rusted baseball bat", "He runs"), "A lean man; he carries a baseball bat.");
});

test("yan kişi özel adıyla değil tarifindeki adla anılır", () => {
  const OGLAN = "A 10-year-old boy, slim build, short brown hair", LEO = "a 9-year-old boy, energetic build, curly blonde hair";
  const yaz = (ek, prompt, karakter = OGLAN) => yanOzelAdi({ karakter, ikinci: null, ucuncu: null, ...ek, sahneler: [{ yer: "", prompt }] });
  const x = yaz({ ucuncu: { ad: "Leo", tarif: LEO } }, "He runs while Leo follows behind him. Leo jumps over a puddle, eyes on Leo's ball.");
  assert.equal(x.ucuncu.ad, "the second boy");
  assert.equal(x.sahneler[0].prompt, "He runs while the second boy follows behind him. The second boy jumps over a puddle, eyes on the second boy's ball.");
  assert.equal(yaz({ ikinci: { ad: "the Mira", tarif: "a young woman with red hair" } }, "The Mira lifts the lamp.").sahneler[0].prompt, "The woman lifts the lamp.");
  assert.equal(yaz({ ikinci: { ad: "Rex", tarif: "a large brown dog with a white chest" } }, "Rex barks at the door.").sahneler[0].prompt, "The dog barks at the door.");
  for (const kisi of [{ ad: "the old man", tarif: "an elderly man in his 80s" }, { ad: "Grandpa", tarif: "an elderly man in his 80s" }, { ad: "The Captain", tarif: "a man in his 50s" }, { ad: "Leo", tarif: "curly blonde hair, a yellow shirt" }, { ad: "Rose", tarif: "a young woman holding a rose" }]) {
    const p = { karakter: OGLAN, ikinci: kisi, sahneler: [{ prompt: `${kisi.ad} opens the door.` }] };
    assert.deepEqual(yanOzelAdi(p), p, kisi.ad);
  }
});

test("düzeltme turu finaldeki kişiyi sahneden silemez", () => {
  const AMCA = { ad: "the old man", tarif: "an elderly man in his 80s" }, COCUK = { ad: "the second boy", tarif: "a 9-year-old boy" };
  const eski = { ikinci: AMCA, ucuncu: null, sahneler: [{ yer: "", prompt: "He swings the bat." }, { yer: "", prompt: "He stands frozen." }, { yer: "Inside the small room", prompt: "The old man opens the door and smiles." }] };
  const yaz = (son, ek = {}) => finaliKoru(eski, { ...eski, ucuncu: COCUK, sahneler: [{ yer: "", prompt: "He swings the bat beside the second boy." }, eski.sahneler[1], { yer: "", prompt: son }], ...ek });
  const x = yaz("He runs across the street while the second boy follows him.");
  assert.deepEqual(x.sahneler[2], eski.sahneler[2]);
  assert.match(x.sahneler[0].prompt, /beside the second boy/);
  assert.equal(yaz("He lowers the bat as the old man smiles at him.").sahneler[2].prompt, "He lowers the bat as the old man smiles at him.");
  assert.equal(yaz("He lowers the bat as the neighbour smiles.", { ikinci: { ad: "the neighbour", tarif: AMCA.tarif }, ucuncu: null }).sahneler[2].prompt, "He lowers the bat as the neighbour smiles.");
  assert.equal(finaliKoru({ ...eski, ikinci: null }, { ...eski, sahneler: [{ prompt: "a" }, { prompt: "b" }, { prompt: "c" }] }).sahneler[2].prompt, "c");
});

test("direksiyondaki kahraman aracın içindedir; araçtan inen, oyuncak araba süren ve sürüyü güden dışarıda kalır", () => {
  // 83. yerel senaryo: "İki taksici trafikte kapışıyor". Dünya asfalt yoldu, taksi avuç içi kadar bir eşyaydı.
  const TAKSI = { ad: "the taxi", tarif: "a yellow sedan-style vehicle with a dented bumper; palm-sized in frame" };
  const YOL = "Urban asphalt road with yellow lane markings; the glass skyscrapers stand on the right, the empty lane lies on the left. Midday";
  const yaz = (sahneler, ek = {}) => direksiyonda({ karakter: "A man in his 30s, navy shirt", dunya: YOL, nesne: TAKSI, ...ek, sahneler: sahneler.map((prompt) => ({ yer: "", prompt })) });
  const x = yaz(["He swerves the taxi sharply from right to left toward the empty lane, his body jolting. The tires screech against the asphalt. The taxi sits in the center. Three-quarter front tracking shot, eye-level, moving back in front of him at driving speed.",
    "He slams the brakes hard, eyes widening. White smoke billows from the taxi behind him. Close-up of the face."]);
  // "The camera is seen from the passenger side" kamera çizdirir, "windshield behind him" ön camı arkaya koyar (163. deneme).
  const kamerali = "He grips the steering wheel with both sides of his body leaning forward. Rain runs down the windshield behind him. A close-up of the face. The camera is seen from the passenger side.";
  assert.equal(yaz([kamerali, "He turns the steering wheel."]).sahneler[0].prompt, "He grips the steering wheel with both hands, his body leaning forward. Rain runs down the rear window behind him. Waist-up medium shot seen from the passenger side, eye-level, gentle push-in, the steering wheel in front of him.");
  assert.equal(x.dunya, "The front seat of a yellow taxi, the black steering wheel and the dashboard in front. Behind the windows, urban asphalt road with yellow lane markings; the glass skyscrapers, the empty lane. Midday");
  assert.equal(x.nesne, null);
  assert.equal(x.sahneler[0].prompt, "He steers the taxi sharply, his body jolting. Three-quarter front shot, eye-level, seen from the passenger side, the steering wheel in front of him.");
  assert.equal(x.sahneler[1].prompt, "He grips the steering wheel and slams the brakes hard, eyes widening. White smoke billows from the taxi behind him. Close-up of the face.");
  // Yalnız bir sahnede sürüyorsa film dışarıda kalır, o sahnenin yeri aracın içidir.
  const karma = yaz(["He steers the taxi along the road.", "He climbs out of the taxi and runs. Tracking shot."]);
  assert.equal(karma.dunya, YOL);
  assert.deepEqual(karma.nesne, TAKSI);
  assert.match(karma.sahneler[0].yer, /^Inside the front seat of the yellow taxi, the steering wheel and the dashboard in front of him/);
  assert.deepEqual(karma.sahneler[1], { yer: "", prompt: "He climbs out of the taxi and runs. Tracking shot." });
  for (const [sahneler, ek] of [[["He leans on the taxi, arms crossed."]], [["He drives the sheep across the road."]], [["He steers the taxi across the carpet."], { nesne: { ad: "the toy taxi", tarif: "a small toy taxi" } }], [["The bus stops beside him."]], [["He steers the boat through the waves."], { nesne: null, dunya: "The open sea" }]]) {
    const p = { karakter: "A man", dunya: YOL, nesne: TAKSI, ...ek, sahneler: sahneler.map((prompt) => ({ yer: "", prompt })) };
    assert.deepEqual(direksiyonda(p), p, sahneler[0]);
  }
  const satir = (konu, ...olaylar) => surusSatiri(konu, olaylar);
  assert.match(satir("İki taksici trafikte kapışıyor", "Selim direksiyonu sertçe kırar.", "Aniden fren yapar.", "Şeridi boşaltıp kenara çekilir."), /her sahnede direksiyonda.*dunya "The front seat of a \[renk\] taxi/);
  assert.match(satir("Kamyoncu yolda kalan kızı bulur", "Kamyonu dağ yolunda sürer.", "Kamyondan iner."), /1\. sahnede direksiyonda.*Inside the front seat of a \[renk\] truck/);
  assert.match(satir("Kadın pilot fırtınada uçağı indiriyor", "Kokpitte levyeyi iki eliyle çeker.", "Uçağı bulutların altına indirir."), /her sahnede kokpitin.*dunya "The cockpit of a small \[renk\] plane/);
  assert.match(satir("Pilot helikopterle dağcıyı kurtarıyor", "Helikopteri kayalığa doğru alçaltır.", "Dağcıya elini uzatır."), /1\. sahnede kokpitin.*Inside the cockpit of a small \[renk\] helicopter/);
  for (const x of [["Çocuk kâğıt uçağını kurtarıyor", "Uçağını ağaçtan indirir gibi dalı sallar."], ["Yolcu uçakta kayboluyor", "Koridorda yürür."], ["Taksici kayıp yolcuyu arar", "Taksinin yanında bekler."], ["Kaptan fırtınada direksiyonu kırar", "Dümeni çevirir."], ["Çocuk oyuncağını arar", "Kutuyu kenara çeker."],
    ["Çocuk oyuncak arabayı kurtarır", "Çocuk oyuncak arabayı halıda sürer."], ["Köylü tohumu yetiştirir", "Köylü at arabasını çamurda sürüyor."], ["Köylü tohumu yetiştirir", "Adam el arabasını hızla sürer."], ["Anne yokuşta koşar", "Anne bebek arabasını sürüyor."]]) assert.equal(satir(...x), "", x[1]);
  assert.match(satir("Şoför yolu açar", "Adam arabayı dar yolda sürer."), /The front seat of a \[renk\] car/);
  // Geminin dümeni, arabanın anahtarı, dışarıdan elle yönlendirilen araba koltuk değildir.
  for (const c of ["He turns the steering wheel of the old ship.", "He drives the car keys into the sand.", "He guides the car onto the lift with his hand."]) {
    const p = { karakter: "A man", dunya: YOL, nesne: { ad: "the car", tarif: "a red car" }, sahneler: [{ yer: "", prompt: c }] };
    assert.deepEqual(direksiyonda(p), p, c);
  }
});

test("tek sopayı iki çocuk birden savurmaz; birlikte itilen taş kalır; sokaktaki olay bir anlığına odaya girmez", () => {
  const el = (prompt) => tekElden({ sahneler: [{ prompt }] }).sahneler[0].prompt;
  assert.equal(el("He and the second boy swing the rusty bat toward the ball from right to left. Shards fly."), "He swings the rusty bat toward the ball from right to left, the second boy right beside him. Shards fly.");
  assert.equal(el("She and the old man throw their stone into the water."), "She throws her stone into the water, the old man right beside her.");
  // Ağır ağ, halat, çapa gerçekten birlikte atılır.
  for (const x of ["He and the boy throw the heavy net into the sea.", "He and the boy toss the rope over the wall.", "He and the second archaeologist push the massive column upward.", "He and the second boy run toward the gate.", "The two boys swing the bat."]) assert.equal(el(x), x);
  const ODA = "Inside the small dark room, dusty wooden shelves", yer = (olay, ek = {}) => bosunaIceri({ dunya: "A dusty neighborhood street with low brick walls. The window lies on the left", ...ek, sahneler: [{ yer: "", olay: "Çocuk topa vurur ve cam kırılır.", prompt: "He swings the bat." }, { yer: ODA, olay, prompt: "He stares at the glass. The shadows of the room press closer. His hands tremble." }, { yer: "", olay: "Yaşlı amca gülümser.", prompt: "He steps back." }] }).sahneler[1];
  const x = yer("Çocuklar korkuyla yere bakarken camın arasından tozlar sızar.");
  assert.equal(x.yer, "");
  assert.equal(x.prompt, "He stares at the glass. His hands tremble.");
  for (const olay of ["Çocuk karanlık odaya girer ve yere bakar.", "Çocuk evin içinde yere çöküp bekler.", "Çocuk mutfağa kaçıp yere çöker."]) assert.equal(yer(olay).yer, ODA, olay);
  assert.equal(yer("Çocuklar korkuyla yere bakarken tozlar sızar.", { dunya: "Interior of a farmhouse, a yard behind the window" }).yer, ODA);
});

test("denemenin şartına uyan işler tek ve yalındır, yapay zekâ susunca konu onlardan kurulur", async () => {
  await import("../video/telegram/cloudflare_worker.js"); // önce işçi: takim.js ile otopilot.js birbirini yükler
  const { DENEME_KONUSU } = await import("../video/telegram/takim.js");
  for (const [tarz, sart] of Object.entries(DENEME_KONUSU)) {
    const s = sartliIsler(sart);
    assert.ok(s.isler.length >= 12 && new Set(s.isler).size === s.isler.length, tarz);
    for (const is of s.isler) assert.ok(!karisikKonu(is), is);
    for (let i = 0; i < 200; i++) {
      const konu = s.tohum();
      assert.ok(!karisikKonu(konu) && !/undefined|\[|\s{2}/.test(konu), konu);
      if (tarz === "macera") assert.match(konu, /^\p{Lu}\p{L}+(?: \p{L}+)?, (?:\p{L}+ ){1,2}ve (?:eşeğiyle|köpeğiyle|atıyla|keçisiyle) eski kentin taş sokağında /u);
    }
  }
  // Çekilmiş iş arkaya geçer, liste kısalmaz; şart tanınmıyorsa eski yöntem listesi kullanılır.
  const hepsi = sartliIsler(DENEME_KONUSU.duygu).isler, eski = hepsi[0], l = sartliIsler(DENEME_KONUSU.duygu, (x) => x !== eski).isler;
  assert.deepEqual([l.length, l.at(-1)], [hepsi.length, eski]);
  assert.equal(sartliIsler("Kahraman bir robot olsun."), null);
  assert.equal(sartliIsler(""), null);
});

test("kuş ve hayvan bedeni kuralları insan kahramana yazılmaz, yanındaki hayvana tek cümle yeter", () => {
  for (const [konu, kahraman, tur] of [
    ["Dağcı zirveye tırmanır", "Dağcı", "insan"], ["Yaşlı köylü sarığını sarkıtır", "Yaşlı köylü ve kuyudaki torunu", "insan"], ["Balıkçı ağını örer", "Kadın balıkçı", "insan"],
    ["Çoban atını kurtarır", "Çoban", "yaninda"], ["Arkeolog kapıyı iter", "Arkeolog, dedesi ve köpeği", "yaninda"], ["Kurt adama yaklaşır", "Yaşlı adam ve kurt", "yaninda"],
    ["Dolunay", "Kurt adam", ""], ["Kedi aşçı pizza yapar", "Şef kedi Pamuk", ""], ["Robot kapıyı açar", "Küçük robot", ""], ["Kıyıda", "Deniz kızı", ""], ["Kıyıda", "", ""],
  ]) assert.equal(insanFilmi(konu, kahraman), tur, kahraman);
  const istek = (konu, kahraman) => goruntuIstegi(konu, { kurgu: { kahraman }, sahneler: Array(3).fill({ olay: "Dağcı ipe asılır.", seslendirme: "Dağcı ipe asıldı!" }) }, TARZLAR.macera, { sahne: 3, sure: 15, yayin: "short" });
  assert.doesNotMatch(istek("Dağcı zirveye tırmanır", "Dağcı"), /hayvan ya da yaratıksa|Yandaki hayvan/);
  const yan = istek("Çoban atını kurtarır", "Çoban");
  assert.ok(/Yandaki hayvan kendi bedeniyle yazılır/.test(yan) && !/hayvan ya da yaratıksa/.test(yan));
  assert.match(istek("Kedi aşçı pizza yapar", "Şef kedi Pamuk"), /Kahraman hayvan ya da yaratıksa türünün gerçek anatomisini/);
});

test("tek köpekli filmde 'lead dog' yazılmaz; sürüde, kızakta ve ikinci köpekte kalır", () => {
  const f = (prompt, ek = {}) => tekHayvanAdi({ karakter: "A man", dunya: "A frozen lake", ikinci: null, sahneler: [{ prompt, yer: "", ara: "" }], ...ek });
  const x = f("He hauls the small dog, both arms wrapped around the lead dog.", { ucuncu: { ad: "the lead dog", tarif: "a white dog" } });
  assert.equal(x.sahneler[0].prompt, "He hauls the small dog, both arms wrapped around the dog.");
  assert.equal(x.ucuncu.ad, "the dog");
  for (const y of ["The lead dog pulls the sled.", "The lead dog runs ahead of the pack.", "The lead dog barks at the second dog.", "The lead horse rears, the horses follow."]) assert.equal(f(y).sahneler[0].prompt, y);
  assert.equal(f("The lead climber pulls the rope.").sahneler[0].prompt, "The lead climber pulls the rope.");
  assert.equal(tekHayvanAdi(null), null);
});

test("yer alanına yazılan eşyanın duruşu dünyanın cümlesi olur, sahne başka yer sayılmaz", () => {
  // 94. deneme: üç sahnenin de yeri "The long metal ladder lies horizontally across the thin ice." idi.
  const GOL = "The frozen lake lies on the left, the small wooden house stands on the right. The thin ice covers the dark water under a pale grey winter sky", DURUR = "The long metal ladder lies horizontally across the thin ice";
  const f = (yerler, dunya = GOL) => esyaDurusu({ dunya, sahneler: yerler.map((yer) => ({ yer, prompt: "He crawls." })) });
  const x = f([`${DURUR}.`, `Elsewhere, ${DURUR.toLowerCase()}`, `${DURUR}.`]);
  assert.equal(x.dunya, `${GOL}. ${DURUR}.`);
  assert.deepEqual(x.sahneler.map((y) => y.yer), ["", "", ""]);
  // Düzeltme turu duruşu yalnız ilk sahnede bıraktı, merdiven ikinci sahnede de anılıyor.
  const tek = esyaDurusu({ dunya: GOL, sahneler: [{ yer: `${DURUR}.`, prompt: "He crawls." }, { yer: "", prompt: "The ice beneath the ladder groans." }, { yer: "", prompt: "He smiles." }] });
  assert.ok(tek.dunya.endsWith(`${DURUR}.`) && tek.sahneler[0].yer === "", tek.dunya);
  // Tek sahnedeki duruş, dünyada olmayan zemin ve gerçek yer kalır.
  for (const y of [["", `${DURUR}.`, ""], ["", "A steep wooden ladder leans against the terracotta tiles.", "A steep wooden ladder leans against the terracotta tiles."], ["", "Inside the narrow stone passage", "Inside the narrow stone passage"], ["Elsewhere, on the far shore of the frozen lake", "Elsewhere, on the far shore of the frozen lake", ""]]) assert.deepEqual(f(y).sahneler.map((z) => z.yer), y);
  assert.equal(esyaDurusu(undefined), undefined);
});

test("çobanın yanındaki 'the shepherd boy' sahnelerde 'the boy' olur; çırağın, çocuk kahramanın ve tek çobanın adına dokunulmaz", () => {
  const p = { karakter: "A man in his late 60s, short grey beard, ochre wool tunic", ikinci: { ad: "the shepherd boy", tarif: "a 7-year-old boy, teal cotton shirt" }, ucuncu: { ad: "the donkey", tarif: "a grey donkey" },
    sahneler: [{ yer: "", prompt: "The shepherd holds the fresh straw in his right hand." }, { yer: "", prompt: "The donkey climbs the steps. The shepherd boy watches from a step above.", ara: "Macro insert shot of the shepherd boy's hand." }] };
  const y = isiKarisan(p);
  assert.equal(y.ikinci.ad, "the boy");
  assert.deepEqual(y.sahneler.map((x) => x.prompt), ["The shepherd holds the fresh straw in his right hand.", "The donkey climbs the steps. The boy watches from a step above."]);
  assert.equal(y.sahneler[1].ara, "Macro insert shot of the boy's hand.");
  const ayni = (ek) => { const q = { ...p, ...ek }; assert.deepEqual(isiKarisan(q), q, JSON.stringify(ek).slice(0, 120)); };
  ayni({ karakter: "A 9-year-old boy, messy brown hair" });
  ayni({ ikinci: { ad: "the apprentice boy", tarif: "a 12-year-old boy" }, sahneler: [{ prompt: "The apprentice boy runs. The apprentice lifts the hammer." }] });
  ayni({ ikinci: { ad: "the older boy", tarif: "a 12-year-old boy" }, sahneler: [{ prompt: "The older boy runs. The older man waits." }] });
  ayni({ sahneler: [{ prompt: "He holds the straw while the shepherd boy waits." }] });
  ayni({ ucuncu: { ad: "the boy", tarif: "a 5-year-old boy" } });
  assert.deepEqual(isiKarisan({}), {});
});

test("işi yapan hayvansa yüz çekimi bütün bedenini gösterecek kadar açılır; bakan hayvanın ve adamın yüzü kalır", () => {
  const E = "Its hooves scrape against the grey stone. Close-up of the face, 50mm lens, eye-level.";
  assert.equal(hayvanKadraji(`The donkey climbs the stone steps with trembling legs. ${E}`), `The donkey climbs the stone steps with trembling legs. ${E.replace("Close-up of the face", "Medium wide shot")}`);
  assert.match(hayvanKadraji("His grey dog slowly climbs the ladder. A close-up of the face, 35mm lens."), /A medium wide shot, 35mm lens/);
  for (const x of [`The donkey turns its head toward the straw. ${E}`, `The man strokes the donkey. ${E}`, `The horse stands still, breathing hard. ${E}`, "The donkey climbs the steps. Close-up of the hooves, 50mm lens."]) assert.equal(hayvanKadraji(x), x);
});

test("üç sahnesi de dünyanın adını andığı aynı açık yerde geçen filmde ortadaki sahne mekânını kaybetmez", () => {
  const dunya = "The stone steps lie on the left, the high mountain ridge stands on the right. Ancient grey stone stairs wind upward through a rugged cliffside under a pale, clear blue sky";
  const kur = (yerler, d = dunya) => { const p = paket(undefined, { dunya: d }); p.sahneler = p.sahneler.map((x, i) => ({ ...x, yer: yerler[i] })); return olc(p).sahneler[1].prompt; };
  assert.doesNotMatch(kur(["The stone steps", "The stone steps", "The stone steps"]), /Elsewhere/);
  assert.match(kur(["The stone steps", "The old stone chapel at the foot of the hill", "The stone steps"]), /Elsewhere|Inside/);
});

test("tarifli oğlandan başka 'a small child' tarifsiz kişidir, 'like a child' değildir", () => {
  const p = (ilk) => paket([ilk, SAHNELER[1], SAHNELER[2]].map((x) => x), { ikinci: { ad: "the boy", tarif: "a 7-year-old boy, messy brown hair, teal cotton shirt and tan shorts" } });
  const var_ = (x) => olc(p(x)).kusurlar.some((k) => /bir kişi daha var/.test(k));
  assert.equal(var_("The smith holds the lantern toward a small child. The boy stands near them, looking at the flame. The orange light trembles on the wall. Waist-up medium shot, 35mm lens, eye-level."), true);
  assert.equal(var_("The smith holds the lantern toward the boy. The boy laughs like a small child. The orange light trembles on the wall. Waist-up medium shot, 35mm lens, eye-level."), false);
});

test("olayın değiştirdiği hâl dünyada kalmaz: onarılan tank, açılan sandık son karede eski hâliyle çizilmez", () => {
  const f = (dunya, ...m) => { const y = degisenHal({ dunya, sahneler: m.map((x) => (typeof x === "string" ? { yer: "", prompt: x } : x)) }); return [y.dunya, ...y.sahneler.map((x) => x.prompt)]; };
  const ODA = "Interior of a dim engine room. The leaking fuel tank lies on the left, the engine core stands on the right";
  assert.deepEqual(f(ODA, "The robot runs to the fuel tank.", { yer: "Inside the dim engine room", prompt: "The robot steps back. The leaking fuel tank is now silent and dry." }),
    ["Interior of a dim engine room. The fuel tank lies on the left, the engine core stands on the right", "The robot runs to the leaking fuel tank.", "The robot steps back. The fuel tank is now silent and dry."]);
  assert.deepEqual(f("An unlit lantern hangs on the left", "He reaches for the unlit lantern.", "The lantern glows in his hand."), ["A lantern hangs on the left", "He reaches for the unlit lantern.", "The lantern glows in his hand."]);
  for (const x of [["The closed iron gate stands on the right", "He pushes the gate.", "He tries to open the gate."], ["The closed iron gate stands on the right", "He runs.", { yer: "Inside the old tower", prompt: "The gate of the tower opens." }], ["The burning house stands on the right", "She runs to the house.", "She carries the boy away from the house."],
    ["The broken bridge lies on the left", "He runs.", "The bridge sways."], ["The gate stands on the right", "He runs.", "The gate opens."]]) assert.deepEqual(f(...x), [x[0], ...x.slice(1).map((y) => y.prompt || y)], x[0]);
  // Onarılan sandalye (133. deneme): elden geçen eşya bir de sabit yerinde durmaz, son karede devrik çizilmez; kahramanın dokunmadığı köprü yerinde kalır.
  assert.deepEqual(f("A wooden workshop. The broken chair lies on the left, the workbench stands on the right.", "He leans over the tilted wooden chair, wrapping the strip around the leg.", "He pulls the strip tighter.", "He places the now sturdy chair beside the uncle. The chair stands perfectly upright."),
    ["A wooden workshop. The workbench stands on the right.", "He leans over the broken tilted wooden chair, wrapping the strip around the leg.", "He pulls the strip tighter.", "He places the now sturdy chair beside the uncle. The chair stands perfectly upright."]);
  assert.equal(f("The broken bridge lies on the left, the mill stands on the right.", "She runs past the mill.", "She waves her arms.", "The bridge is repaired, sunlight on the planks.")[0], "The bridge lies on the left, the mill stands on the right.");
  assert.deepEqual(degisenHal({}), {});
});

test("olayda aletle yapılan iş prompt'ta aletsiz kalmaz: iğnesiz dikiş, bastonsuz yürüyüş söylenir; başka söz, yakın plan ve evin merdiveni kusur değildir", () => {
  for (const [olay, prompt, alet] of [
    ["Yorgun balıkçı yırtık ağın düğümlerini titizlikle iğneyle birleştirir.", "He hunches over the rocks, pulling a tangled net toward his chest.", "the needle"],
    ["Yaşlı piyanist bastonuyla karlı meydanda yürür.", "He walks across the snowy square.", "the cane"],
    ["Küreğiyle karı kenara atar.", "He clears the snow.", "the shovel"], ["Çocuk paslı bir sopa ile topa vurur.", "He strikes the ball.", "the stick"], ["Bileziği çekiçle çakar.", "He strikes the bracelet.", "the hammer"],
    ["Dedektif elindeki fenerle yerdeki izleri takip eder.", "He walks through the heavy rain toward the corner.", "the lantern"],
  ]) assert.equal(aletiGorunmeyen(olay, prompt), alet, olay);
  for (const [olay, prompt, dunya] of [
    ["Bileziği çekiçle çakar.", "He strikes the bracelet with a mallet."], ["Ağı iğneyle diker.", "He leans in. Close-up of the face."], ["İğneleyici sözlerle güler.", "He laughs."], ["Kürek çeker.", "He leans back."], ["Madenci feneriyle duvarı aydınlatır.", "The beam of his flashlight sweeps the wall."], ["Kalası testereyle keser.", "He is sawing the plank."],
    ["Çekici yere bırakır.", "He bends down."], ["Baltayla kapıyı kıramaz, baltayı arar.", "He pushes the door."], ["Merdivenle çatıya çıkar.", "He climbs up.", "A yard with a wooden ladder on the left"],
  ]) assert.equal(aletiGorunmeyen(olay, prompt, dunya), "", olay);
});

test("konu içkiden söz etmiyorsa hikâye şarapla bitmez; şarap rengi ve kumaral kız içki değildir", () => {
  const K = "10 yaşındaki çırak büyük taş teknede üzümü ayağıyla ezer";
  assert.equal(kisitliSoz(K, ["Mor su küpe akar.", "Komşular yardıma gelince kışlık şarap fıçıları doluyor."]), "Komşular yardıma gelince kışlık şarap fıçıları doluyor.");
  assert.equal(kisitliSoz(K, ["Mor su küpe akar.", "Komşular pekmezi kaynatır.", undefined, "Şarap rengi sular akar.", "Kumaral kız biraz su içer."]), "");
  assert.equal(kisitliSoz("Usta şarap mahzeninin kapısını onarır", ["Şarap fıçısı devrilir."]), "");
});

test("başından çözüp ipe bağladığı sarık sonraki sahnelerde başında da durmaz; başında kalan sarığa dokunulmaz", () => {
  const film = (...l) => ({ karakter: "A man in his 70s, tall and thin; wearing a charcoal wool tunic and worn leather sandals; a long, bright cream silk turban wrapped around his head", nesne: { ad: "the white turban", tarif: "a long strip of cream silk" }, sahneler: l.map((x) => ({ prompt: x })) });
  const x = verilenParca(film("He frantically unwinds the white turban from his head, his hands trembling.", "He pulls the rope with all his strength."));
  assert.equal(x.karakter, "A man in his 70s, tall and thin; wearing a charcoal wool tunic and worn leather sandals");
  for (const p of [film("He pulls the rope.", "He walks on."), film("He unwinds the white turban from his head.", "He wraps the white turban around his head."), film("The wind pulls the white turban.", "He walks on.")]) assert.deepEqual(verilenParca(p), p);
});

test("bileğindeki halat dala uzanınca tariften düşer; bileğinde kalan halat ve boynuna çekilen atkı kalır (135. deneme)", () => {
  const K = "A man in his mid 20s, wearing a navy blue shirt, and brown leather boots; a thick, weathered amber-colored sailor's rope is coiled tightly around his right wrist.";
  const uc = (...x) => ({ karakter: K, nesne: { ad: "the amber sailor's rope", tarif: "a thick hemp rope" }, sahneler: x.map((prompt) => ({ prompt, yer: "" })) });
  assert.doesNotMatch(verilenParca(uc("He reaches out, extending the amber sailor's rope toward the oak branch.", "He tightens the knot.")).karakter, /wrist/);
  const x = verilenParca(uc("He looks up at the branch.", "He smiles. The amber sailor's rope now holds the swing firmly to the branch."));
  assert.doesNotMatch(x.karakter, /wrist/);
  assert.match(x.sahneler[0].prompt, /The amber sailor's rope is coiled tightly around his right wrist\./);
  for (const p of [uc("He looks up at the branch.", "He grips the amber sailor's rope."), uc("He looks up.", "The amber sailor's rope holds his wrist tight.")]) assert.equal(verilenParca(p).karakter, K);
});

test("kayıkta geçen iş iskelede çizilmez: zemin kayıktır, çatlağı kapatan diz çöker, kürek çeken oturur (canlı clbi6f7x)", () => {
  const ISKELE = "The small wooden dock stretches over gentle rippling water under a pale blue sky. The dock planks are weathered gray wood. The target water lies on the left, the dock stands on the right. A light breeze creates faint ripples on the surface.";
  const KAYIK = "The wet wooden floor of a small weathered brown wooden rowing boat with two long oars, open water all around under a pale blue sky. The pointed bow lies on the left, the flat stern stands on the right. A light breeze creates faint ripples on the surface.";
  const film = (dunya, ...x) => ({ karakter: "A man in his forties, navy work shirt.", dunya, sahneler: x.map(([olay, prompt, yer = ""]) => ({ olay, prompt, yer })) });
  const konu = "Kırk yaşındaki balıkçı, kayıkta su almayı önlemek için ahşap çatlağına ıslak bez batırır.";
  const q = guvertede(film(ISKELE, ["Bezi çatlağa bastırır", "He lunges forward, both arms pressing the cloth deep into the crack. His eyes narrow."], ["Kürek çeker", "He pulls the oars. The cloth lies beside him."], ["Uyur", "He sleeps in the boat."]), konu);
  assert.equal(q.dunya, KAYIK);
  assert.deepEqual(q.sahneler.map((x) => x.prompt), ["He leans forward, both arms pressing the cloth deep into the crack. He kneels on the boat floor in shallow water. His eyes narrow.", "He pulls the oars. He sits on the wooden bench, one hand on each oar. The cloth lies beside him.", "He sleeps in the boat."]);
  // Oturan, diz çöken ikinci kez anlatılmaz; yerleşimi yazan dünya kendi yönünü korur.
  assert.equal(guvertede(film(ISKELE, ["Kürek çeker", "He sits and pulls the oars. He smiles."]), konu).sahneler[0].prompt, "He sits and pulls the oars. He smiles.");
  assert.match(guvertede(film("The stormy sea lies on the left, the rocky cliffs stand on the right.", ["Arar", "She looks around."]), "Fırtınada kayığıyla kardeşini arayan kız").dunya, /open water all around\. The stormy sea lies on the left, the rocky cliffs stand on the right\.$/);
  for (const [k, f] of [["Balıkçı kıyıda kayığını onarır", film(ISKELE, ["Onarır", "He hammers."])], ["Balıkçı kayıkta uyur", film(ISKELE, ["İskeleye bağlar", "He ties the rope."])], ["Balıkçı kayıkta oturur", film(ISKELE, ["Oturur", "He steps onto the wooden dock."])],
    ["Yaşlı adam iskelede balık tutar", film(ISKELE, ["Tutar", "He holds the rod."])], ["Kız ayağında sandalla yürür", film(ISKELE, ["Yürür", "She walks."])], [konu, film("A small wooden boat on a calm lake.", ["Bastırır", "He presses the cloth."])], [konu, film("Interior of a workshop.", ["Bastırır", "He presses the cloth."])]])
    assert.deepEqual(guvertede(f, k), f, k);
});

test("olayın öznesi olan iş sahibi karede yoksa kusurdur: davul kendi kendine çalmaz (323. deneme)", () => {
  for (const [olay, kahraman, kare, ad] of [
    ["Davulcu sert bir vuruş yapar ve çocuğun gözleri titreyen deriye kilitlenir.", "meraklı bir çocuk", "He stares intensely at the drum.", "drummer"],
    ["Çocuk kulağını kapatırken davulcu tokmağı indirir.", "çocuk", "The boy covers his ears.", "drummer"],
    ["Askerler, ağır gemileri kızaklar üzerinde iter.", "Sultan Mehmet", "He heaves against the weight.", "soldier"],
    ["İki polis kapıyı kırar.", "hırsız", "The thief hides under the table.", "police officer"],
  ]) assert.equal(karesizIsSahibi(olay, kahraman, kare), ad, olay);
  for (const [olay, kahraman, kare] of [
    ["Davulcu tokmağı kaldırır.", "yaşlı davulcu", "He raises the mallet."], ["Davulcu tokmağı kaldırır.", "çocuk", "The drummer raises the mallet."], ["Çocuk davulcuya bakar.", "çocuk", "He looks up."],
    ["Davulcu kıyafetli çocuk koşar.", "çocuk", "He runs."], ["Köylü çocuk demirciye sarılır.", "genç demirci", "The boy hugs him."], ["Asker ordusu yaklaşır.", "Diyojen", "Dust rises."],
    ["Balıkçı teknesi yanaşır.", "kız", "A boat slides in."], ["Polis arabası geçer.", "kadın", "A car passes."], ["Terzi teyze kapıyı açar.", "kız", "A woman opens the door."], ["", "", ""],
  ]) assert.equal(karesizIsSahibi(olay, kahraman, kare), "", olay);
  const film = (olay, ek = "") => {
    const p = paket([`He covers his ears beside the forge.${ek} A waist-up medium shot holds him at eye level.`, SAHNELER[1], SAHNELER[2]]);
    p.sahneler[0].olay = olay;
    return olc(p).kusurlar.join(" ");
  };
  assert.match(film("Davulcu tokmağı deriye indirir."), /birlikte iş gören/);
  assert.doesNotMatch(film("Davulcu tokmağı deriye indirir.", " A drummer strikes the wide drum."), /birlikte iş gören/);
  assert.doesNotMatch(film("Demirci kulaklarını kapatır."), /birlikte iş gören/);
});

test("gitmiş eşyanın adı kareden düşer: resim modeli yokluğu çizemez (322. deneme)", () => {
  assert.equal(gitmisSozsuz("He steers the boat through a massive swell, the heavy fishing nets now gone from the deck, as he moves toward the light."), "He steers the boat through a massive swell, as he moves toward the light.");
  assert.equal(gitmisSozsuz("He rows. The empty net bags are gone, leaving the boat stable."), "He rows.");
  for (const x of ["The empty net bags are gone.", "The light is gone. He waits.", "He looks up, the storm now gone, smiling.", "The old fisherman is gone. She cries.", "Her brother is gone. She waits.", "He rows on."]) assert.equal(gitmisSozsuz(x), x);
  const son = olc(paket([SAHNELER[0], SAHNELER[1].replace("bottle", "iron rod").replace(", crushing it", ", pressing it"), "He steps forward, the sulfur bottle now gone from the bench, planting both feet on the floor. A waist-up medium shot follows his gaze."])).sahneler[2].prompt;
  assert.doesNotMatch(son, /sulfur bottle|Key object/);
  assert.match(son, /He steps forward, planting both feet/);
});

// 352. deneme: "He maintains a centered stance ... The master holds the wooden sword", tarif "A man in his 50s"; yanında çırak varken üçüncü bir adam çizilebilirdi.
test("sahnede işiyle anılan kahramanın işi bulunur; yanındakinin işi, tarifte yazan iş ve sahnede geçmeyen iş yazdırmaz", () => {
  const cirak = "A man in his 50s the apprentice a young man in his late teens";
  assert.equal(kahramaninIsi("ak saçlı usta ve genç çırak", cirak, ["He waits.", "The master holds the wooden sword."]), "master");
  assert.equal(kahramaninIsi("ak saçlı kılıç ustası", "A man in his 60s", ["The master's hand rests."]), "master");
  assert.equal(kahramaninIsi("yorgun gezgin, kardeşi ve köpeği", "A man in his 30s", ["The traveler pauses, breathing hard."]), "traveler");
  assert.equal(kahramaninIsi("müze bekçisi ve heykel sandığı adam", "A man in his 40s", ["The guard freezes."]), "guard");
  assert.equal(kahramaninIsi("müze bekçisi ve heykel sandığı adam", "A man in his 40s the statue man", ["The museum guard carefully sweeps the brush."]), "guard");
  // 366 ve 170. deneme: rehber ve ikinci sırada yazılan antrenör; boksörün tarifi yan kişidedir.
  assert.equal(kahramaninIsi("atletin rehberi", "A man in his late 30s the blind athlete a man in his 20s", ["The guide trips on the track edge."]), "guide");
  assert.equal(kahramaninIsi("Genç boksör ve yaşlı antrenörü", "A man in his late 50s the young boxer a young man in red shorts", ["The trainer ducks sharply to the left."]), "trainer");
  assert.equal(kahramaninIsi("Genç boksör ve annesi", "A man in his 20s the mother a woman in a shawl", ["The trainer ducks sharply to the left."]), "");
  // Çırak ikinci kişidir; kahraman adsız bir adamsa işi yoktur.
  assert.equal(kahramaninIsi("yaşlı adam ve genç çırak", cirak, ["The apprentice lunges."]), "");
  assert.equal(kahramaninIsi("genç çırak ve ustası", cirak, ["The apprentice lunges."]), "");
  // "Kaptanın kızı" kaptan değildir; iş sahnede hiç geçmiyorsa tarif uzamaz.
  assert.equal(kahramaninIsi("kaptanın kızı", "A girl of ten", ["The captain waves."]), "");
  assert.equal(kahramaninIsi("genç fırıncı", "A man in his 20s", ["He kneads the dough."]), "");
  // "The captain chair" eşyadır.
  assert.equal(kahramaninIsi("yaşlı kaptan", "A man in his 60s", ["He sits in the captain chair."]), "");
});

test("iki kişilik filmin çekimi üç kişi saymaz; gerçekten üç kişi varsa söz kalır (356. deneme)", () => {
  const SON = "The boy kneels on the ground. Waist-up medium shot of all three of them, the boy embracing the dog on the path, 50mm lens.";
  const kur = (prompt, ek = {}) => ikisiKalir({ karakter: "A 10-year-old boy with messy chestnut hair", ikinci: null, ucuncu: { ad: "the dog", tarif: "an old grey dog with matted fur" }, sahneler: [{ prompt }], ...ek }).sahneler[0].prompt;
  assert.match(kur(SON), /shot of both of them, the boy embracing/);
  for (const [prompt, ek] of [[SON, { ikinci: { ad: "the mother", tarif: "a woman in a blue coat" } }], [SON, { ucuncu: { ad: "the puppies", tarif: "two brown puppies with floppy ears" } }], [SON, { karakter: "Two brothers in matching red sweaters" }], [SON, { ucuncu: null }], ["An old man waits beside the boy and the dog, all three of them whole in the frame.", {}]]) assert.equal(kur(prompt, ek), prompt);
});

test("bedenin izi ya da uzvu eşya kartı olmaz; bütün bedeniyle iş yapan hayvanın yüz çekimi açılır (357. deneme)", () => {
  const nesne = (ad, tarif) => bedeninIzi({ nesne: { ad, tarif } }).nesne;
  assert.equal(nesne("the red spot", "a bright red, smooth skin patch located on the throat of the father stork"), null);
  assert.equal(nesne("the white tail", "a long, soft fluffy tail of pale fur with a black tip, thick as a forearm, chest to ankle"), null);
  for (const [ad, tarif] of [["the bandaged paw", "a small white cotton bandage wrapped around a golden furry paw"], ["the height marks", "small, shallow notches carved into the wooden doorframe"], ["the wooden hand", "a carved oak hand, wrist-thick, with a worn palm"], ["the red mark", "a round ink mark on the neck of the old map"], ["the plane wing", "a dented aircraft wing with a torn skin of aluminium"], ["the old collar", "a faded leather strap around the neck of the dog"]]) assert.ok(nesne(ad, tarif), ad);
  const CIRPAR = "The baby stork flaps its wings frantically against the wind, jumping repeatedly in place. It looks upward. Close-up of the face, handheld shot, shallow depth of field.";
  assert.match(hayvanBedeni(CIRPAR), /Medium wide shot, its whole body in the frame, handheld shot/);
  for (const x of ["The old dog lowers its head onto its paws. Close-up of the face, 50mm lens.", "Rain runs down the window beside the cat. Close-up of the face.", "The fox runs along the ridge. Wide shot, 35mm lens.", "A tear runs down its cheek. Close-up of its face.", "A cold stream runs past the fox. Close-up of its eyes."]) assert.equal(hayvanBedeni(x), x);
  // 358. deneme: bezi çeken su samurunun yalnız yüzü görünüyordu; yanında giden kamera sözünü başka kural yazar.
  assert.equal(hayvanBedeni("The otter hauls the heavy sail cloth toward the crack. Three-quarter front tracking shot showing the whole face, eye-level."), "The otter hauls the heavy sail cloth toward the crack. Medium wide tracking shot from the side, its whole body in the frame, eye-level.");
  assert.match(hayvanBedeni("The fox runs along the ridge. Three-quarter front tracking shot showing the whole face, moving back in front of it at running speed."), /showing the whole face, moving back/);
  assert.equal(hayvanBedeni("The cat leaps onto the wall. Extreme close-up of its eyes, soft light."), "The cat leaps onto the wall. Medium wide shot, its whole body in the frame, soft light.");
  assert.equal(hayvanBedeni("The dog runs fast. Close-up of the small dog's face."), "The dog runs fast. Medium wide shot, its whole body in the frame.");
  for (const [ad, tarif] of [["the glass ear", "a clear glass ear on a stand"], ["the red mark", "a round mark on the neck of a bottle"]]) assert.equal(nesne(ad, tarif).ad, ad);
});

test("yağmur filmin içinde başlıyorsa ilk sahnede yağmaz: dünyadan çıkar, başladığı sahne söyler; hep yağan, içeride duyulan ve yürekteki kalır (372. deneme)", () => {
  const BAHCE = "Exterior of a rainy garden, the ground is dark wet soil and green grass. The box lies on the left, a large leafy bush stands on the right. The sky is a heavy overcast grey, heavy rain falls with visible streaks, creating small splashes on the mud.";
  const film = (dunya, ...s) => ({ dunya, sahneler: s.map(([olay, prompt, yer]) => ({ olay, prompt, ...(yer ? { yer } : {}) })) }), K = "kedi ve köpek aynı kutuyu paylaşamıyor yağmur başlıyor";
  const x = baslayanHava(film(BAHCE, ["Kedi ile köpek itişir", "The cat and the dog struggle inside the box. Medium shot."], ["Sert yağmur damlaları düşerken köpek dışarı savrulur", "The dog slides out. Medium shot."], ["Kedi kıvrılır", "The cat curls up. Medium shot."]), K);
  assert.equal(x.dunya, "Exterior of a garden, the ground is dark soil and green grass. The box lies on the left, a large leafy bush stands on the right. The sky is a heavy overcast grey.");
  assert.deepEqual(x.sahneler.map((s) => s.prompt), ["The cat and the dog struggle inside the box. Medium shot.", "The dog slides out. Rain starts to pour down, darkening the ground. Medium shot.", "The cat curls up. Heavy rain pours down. Medium shot."]);
  const PAZAR = "A busy open-air market street under a stormy grey sky, rain pouring down. The stall stands on the left.";
  const y = baslayanHava(film(PAZAR, ["Kadın tezgâhı kurar", "She lays out the scarves."], ["Birden yağmur bastırır", "She pulls the cloth over the stall."], ["İçeri girer", "She sits by the stove.", "Inside the shop"]), "pazarcı kadın");
  assert.equal(y.dunya, "A busy open-air market street under a grey sky. The stall stands on the left.");
  assert.equal(y.sahneler[2].prompt, "She sits by the stove.");
  assert.match(baslayanHava(film("A snowy village square at dusk, thick snow falling from the sky. The well stands on the left.", ["Çocuk bekler", "The boy waits."], ["Kar yağmaya başlar", "The boy lifts his face."]), "").sahneler[1].prompt, /Thick snow starts to fall\.$/);
  for (const [p, k] of [[film(BAHCE, ["Yağmur altında kedi yürür", "The cat walks."], ["Yağmur bastırır", "The cat runs."]), K], [film(BAHCE, ["Kedi yürür", "The cat walks."], ["Yağmurda kedi koşar", "The cat runs."]), "kedi"], [film(BAHCE, ["Kız yürür", "She walks."], ["Kızın içindeki fırtına kopar", "She runs."]), "kız"], [film(BAHCE, ["Yağmur başlar", "She walks."], ["Kız koşar", "She runs."]), ""],
    [film("A dry field under a clear blue sky.", ["Kız yürür", "She walks."], ["Yağmur başlar", "She runs."]), ""], [film("Interior of a cabin, rain lashing the window.", ["Kız yürür", "She walks."], ["Yağmur başlar", "She runs."]), ""], [{ sahneler: null }, ""]]) assert.equal(baslayanHava(p, k), p);
});

test("kahramanı hayvan olan filmde çekim 'it and the dog' demez, adını söyler (372. deneme)", () => {
  assert.equal(adiylaKadraj("He runs. Medium wide shot, it and the dog both whole in the frame.", "A cat with soft orange fur and green eyes"), "He runs. Medium wide shot, the cat and the dog both whole in the frame.");
  assert.equal(adiylaKadraj("Medium shot, the dog and it both whole in the frame.", "A small grey mouse, big ears"), "Medium shot, the dog and the mouse both whole in the frame.");
  for (const [m, t] of [["He ties it and the dog barks.", "A cat with fur"], ["Medium shot, it and the dog both whole.", "soft orange fur"]]) assert.equal(adiylaKadraj(m, t), m);
});

test("yağmur ikinci sahnede başlıyorsa ilk sahne ıslak başlamaz, hava açılınca yağmaz (375. deneme)", () => {
  const film = (ilk, olay1 = "Dağda yürüyen iki kardeş koşmaya başlar") => ({ dunya: "High mountain rocky terrain with sparse patches of dry grass. The winding stone path lies on the left. Violent winds flatten the grass, and rain turns the stone path into a rushing stream of muddy water. The atmosphere is dim and stormy.",
    sahneler: [{ olay: olay1, prompt: ilk }, { olay: "Şiddetli yağmur taş yolu dereye çevirirken ağabey kardeşini sürükler", prompt: "He drags the boy under the heavy downpour. Medium shot." }, { olay: "Bulutlar açılıp patika parladığında ağabey kardeşine sarılır", prompt: "He hugs the boy. Medium shot." }] });
  const KONU = "dağda yürüyen iki kardeş birden fırtına çıkıyor", x = baslayanHava(film("Soaked and frantic, he runs down the slope. The wet canvas trousers whip in the wind."), KONU);
  assert.equal(x.dunya, "High mountain rocky terrain with sparse patches of dry grass. The winding stone path lies on the left. Violent winds flatten the grass. The atmosphere is dim.");
  assert.equal(x.sahneler[0].prompt, "Frantic, he runs down the slope. The canvas trousers whip in the wind.");
  assert.equal(x.sahneler[1].prompt, "He drags the boy under the heavy downpour. Medium shot.");
  assert.equal(x.sahneler[2].prompt, "He hugs the boy. The rain has passed, the air is still. Medium shot.");
  // Islaklık sözü ikinci cümledeyse de yeni cümle büyük harfle başlar (denetim).
  for (const [once, sonra] of [["He holds the boy's hand. Soaked and frantic, he runs down the slope.", "He holds the boy's hand. Frantic, he runs down the slope."], ["He runs down the slope. Soaked through, she follows him.", "He runs down the slope. She follows him."]]) assert.equal(baslayanHava(film(once), KONU).sahneler[0].prompt, sonra);
  // Yağmur ilk karede gerçekten yağıyorsa, adam sudan çıkmışsa ya da konu başlayan yağmuru anlatmıyorsa dokunulmaz.
  for (const [p, k] of [[film("He runs through the pouring rain."), KONU], [film("Soaked and frantic, he runs.", "Adam dereden çıkıp koşar"), KONU], [film("Soaked and frantic, he runs."), "iki kardeş"]]) assert.equal(baslayanHava(p, k), p);
});

test("kişinin bileği, eli eşya kartı olmaz; bilekteki bileklik sahibine geçer, tahta el ve bebeğin yüzü eşyadır (375. deneme)", () => {
  const p = (ad, tarif) => ({ nesne: { ad, tarif }, ikinci: { ad: "the little brother", tarif: "a 7-year-old boy with short brown hair" } });
  const x = kisininUzvu(p("the little brother's wrist", "a small, pale wrist with a thin blue fabric bracelet"));
  assert.equal(x.nesne, null);
  assert.equal(x.ikinci.tarif, "a 7-year-old boy with short brown hair, a thin blue fabric bracelet on one wrist");
  assert.equal(kisininUzvu(p("the father's hand", "a large rough hand")).nesne, null);
  for (const q of [p("the old man's wooden hand", "a carved wooden hand"), p("the clock's hands", "two thin black hands"), p("the doll's face", "a painted face"), p("the brother's watch", "a silver watch"), p("the king's chest", "a small oak chest"), p("the girl's hair ribbon", "a red ribbon"), { nesne: null }, {}]) assert.equal(kisininUzvu(q), q);
});
