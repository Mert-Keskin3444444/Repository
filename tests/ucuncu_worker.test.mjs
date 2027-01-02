// Üç kişili hikâye: kahraman her sahnede, yanında iki kişiden yalnız biri ve onun değişmeyen tarifi (cloudflare_worker.js yanKisiler).
import assert from "node:assert/strict";
import { readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { pathToFileURL } from "node:url";
import { bolumNotu, kisileriSabitle } from "../video/telegram/dizi.js";
import { GERCEK_OLAYLAR } from "../video/telegram/gercek.js";
import { sahneleriAyir } from "../video/telegram/istek.js";

const KAYNAK = new URL("../video/telegram/cloudflare_worker.js", import.meta.url);
const kopya = join(tmpdir(), `ucuncu_worker_${process.pid}.mjs`);
writeFileSync(kopya, readFileSync(KAYNAK, "utf8").replace(/from "\.\//g, `from "${new URL("./", KAYNAK).href}`) + "\nexport { panelOrtami, paketDogrula, goruntuIstegi, hikayeIstegi, goruntuyuDuzelt, eksigiTamamla, TARZLAR, IKI_YAN, BELIRSIZ_KISI, TARIFSIZ_UCUNCU, TARIFSIZ_KISI, canliSay, yasAraligi, yanKisiler, hayvanMi, anaNesne, YAPMA_PARCASI, duzPaket };\n");
const { panelOrtami, paketDogrula, goruntuIstegi, hikayeIstegi, goruntuyuDuzelt, eksigiTamamla, TARZLAR, IKI_YAN, BELIRSIZ_KISI, TARIFSIZ_UCUNCU, TARIFSIZ_KISI, canliSay, yasAraligi, yanKisiler, hayvanMi, anaNesne, YAPMA_PARCASI, duzPaket } = await import(pathToFileURL(kopya).href).finally(() => rmSync(kopya, { force: true }));

const KONU = "Yaşlı balıkçı fırtınada torununu ve köpeğini kurtarmak için sandala atlar";
const BALIKCI = "An old fisherman in his seventies, stout and stooped, with a thick white beard, pale grey eyes and deep wrinkles, wearing a mustard yellow waterproof jacket, dark wool trousers and black rubber boots";
const DUNYA = "A small stone harbor under a heavy slate-grey storm sky in the late afternoon. The rough green sea lies on the left, the white stone boathouse stands on the right, wet black stones and coiled ropes along the quay, grey and green palette";
const TORUN = { ad: "the granddaughter", tarif: "a seven-year-old girl with two black braids, a round freckled face, a bright red knitted sweater, blue jeans and white sneakers" };
const KOPEK = { ad: "the dog", tarif: "a large shaggy brown sheepdog with floppy ears, a white chest, amber eyes and a worn green leather collar" };
const GERISI = "His jaw is set and his eyes stay fixed on the work. Spray bursts over the stones and runs back into the sea. Grey light falls from the left. A waist-up tracking shot at eye level moves alongside him.";
const SOZLER = ["Yaşlı balıkçı o gün denize neden tek başına açıldı?", "Kayalıkta iki küçük can onu saatlerdir bekliyordu!", "Dalgalar sandalı her seferinde biraz daha geri itti.", "Halatın öbür ucunda artık bütün ailesi vardı."];
const ILK = [
  "He hauls the wooden rowboat down the wet slipway, boots digging into the stones, shoulders heaving",
  "He pulls the granddaughter over the side of the boat with both arms, back bending hard",
  "He drags the dog out of the foam by its collar, knees pressed against the planks",
  "He wraps his jacket around the girl on the quay, arms closing tight around her shoulders",
];
const paket = (ilk = ILK, ek = {}) => ({
  baslik: "Balıkçı Denize Neden Tek Başına Açıldı?", aciklama: "Yaşlı bir balıkçı fırtınada denize açılıyor. Sen olsan ne yapardın?", ilk_yorum: "O dalgaya sen girer miydin?", anlatici: "sinematik", kapak: "Fırtınada tek başına",
  karakter: BALIKCI, ikinci: TORUN, ucuncu: KOPEK, nesne: null, dunya: DUNYA,
  kurgu: { kahraman: "yaşlı balıkçı, torunu ve köpeği", amac: "torununu kurtarmak", engel: "yükselen dalgalar", donus: "halatı kayaya bağlar", final: "torunu kıyıya çıkar" },
  sahneler: ilk.map((x, i) => ({ yer: "", prompt: `${x}. ${GERISI}`, ara: "", seslendirme: SOZLER[i] })),
  ...ek,
});
const olc = (p, konu = KONU, istek) => paketDogrula(p, p.sahneler.length, TARZLAR.sinematik, konu, istek);
const yanlari = (p) => p.sahneler.map((x) => (x.prompt.match(/Second character: the ([^,]+),/g) || []).map((y) => y.slice(22, -1)).join("+"));

test("üç kişili hikâyede her sahne yanındaki kişinin kendi tarifini taşır, kişinin tarifi her sahnede aynıdır", () => {
  const p = olc(paket());
  assert.deepEqual(yanlari(p), ["", "granddaughter", "dog", "granddaughter"], 'son sahnede "the girl" torundur');
  assert.ok(![IKI_YAN, TARIFSIZ_UCUNCU, TARIFSIZ_KISI].some((k) => p.kusurlar.includes(k)), p.kusurlar.join());
  const cumle = (i) => p.sahneler[i].prompt.match(/Second character: .+?\.(?= )/)[0];
  assert.equal(cumle(1), cumle(3));
  assert.match(cumle(2), /the dog, a large shaggy brown sheepdog .* worn green leather collar\.$/);
  // Yazar kişiyi yalnız ucuncu alanına yazdıysa o tek yan kişidir: çıktı ikinci alanına yazılmış gibi olur.
  const tek = paket(ILK.map((x) => x.replace("the dog", "the net")));
  assert.deepEqual(olc({ ...tek, ikinci: null, ucuncu: TORUN }).sahneler, olc({ ...tek, ucuncu: undefined }).sahneler);
});

test("üçüncü kişisi olmayan senaryonun metni harfi harfine aynı kalır", () => {
  const iki = paket(ILK.map((x) => x.replace("the dog", "the net")));
  const temel = olc({ ...iki, ucuncu: undefined });
  for (const ucuncu of [null, "", {}, { ad: "the dog", tarif: "" }, { ...TORUN }]) assert.deepEqual(olc({ ...iki, ucuncu }), temel);
  assert.deepEqual(yanlari(temel), ["", "granddaughter", "", "granddaughter"]);
});

test("küçük kardeşi tarifli hikâyede finalde çıkan ağabey tarifsiz sayılır, kahramanın kendisi sayılmaz", () => {
  const KUCUK = { ad: "the little brother", tarif: "a 6-year-old boy with messy blond hair and pale skin, wearing a yellow cotton shirt and blue shorts" };
  const KIZ = "A woman in her early twenties, slender and athletic, with olive skin, dark brown eyes and long raven hair, wearing a teal wool coat, dark linen trousers and brown leather boots";
  const kardesli = (son, karakter = KIZ, ozne = "She", ek = {}) => olc(paket(["runs along the muddy bank, boots splashing", "pulls the little brother out of the foam by the arm", "wraps the coat around the little brother, back bending", son]
    .map((x) => `${ozne} ${x}`), { karakter, ikinci: KUCUK, ucuncu: null, ...ek }), "Genç kadın ırmağa düşen küçük kardeşini kurtarır");
  const SON = "holds the little brother tight as the older brother hauls them in with a thick rope";
  assert.deepEqual(kardesli(SON).nerede[TARIFSIZ_UCUNCU], [{ no: 4, soz: "older brother" }]);
  const ERKEK = "A man in his early twenties, slender and athletic, with olive skin, dark brown eyes and short raven hair, wearing a teal wool coat, dark linen trousers and brown leather boots";
  for (const p of [
    kardesli("lifts the little brother onto the dry stones, shoulders heaving"),
    kardesli("carries the little brother up the bank. The older brother breathes hard", ERKEK, "He"),
    kardesli(SON, KIZ, "She", { ucuncu: { ad: "the older brother", tarif: "a tall man in his thirties with a dark beard, wearing a long orange raincoat and black rubber boots" } }),
  ]) assert.ok(!p.kusurlar.includes(TARIFSIZ_UCUNCU), JSON.stringify(p.nerede));
});

test("iki yan kişi ara sahnede birlikteyse kusurdur, önce anılanın tarifi girer; kanal sahibinin kendi hikâyesinde kusur sayılmaz", () => {
  const ortada = (x) => [ILK[0], ILK[1], x, ILK[3]];
  const ikisi = ortada("He kneels on the quay and holds the dog while the granddaughter leans against his shoulder, arms shaking");
  const p = olc(paket(ikisi));
  assert.ok(p.kusurlar.includes(IKI_YAN));
  assert.deepEqual(p.nerede[IKI_YAN].map((x) => x.no), [3]);
  assert.equal(yanlari(p)[2], "dog");
  assert.ok(!olc(paket(ikisi, { emir: { kisiler: [], olaylar: [], ayrinti: [], sozler: [], istemez: [] } })).kusurlar.includes(IKI_YAN));
  assert.ok(!olc(paket(ikisi), KONU, "üçü birlikte olsun").kusurlar.includes(IKI_YAN));
  // Fotoğraftaki kişi ve evi anılan kişi orada değildir; eli anılan oradadır.
  for (const [x, kisi] of [
    ["He holds the dog close and looks at the photo of the granddaughter on the wall, shoulders shaking", "dog"],
    ["He carries the dog past the granddaughter's empty room, boots dragging on the boards", "dog"],
    ["He grips the granddaughter's cold hands and pulls her up the ladder, back bending hard", "granddaughter"],
  ]) {
    const q = olc(paket(ortada(x)));
    assert.ok(!q.kusurlar.includes(IKI_YAN), x);
    assert.equal(yanlari(q)[2], kisi, x);
  }
});

test("öteki kişi yalnız kendi cümlesinde geçiyorsa kod çıkarır; çıkaramadığı sahnede editöre kimin kalacağı söylenir", () => {
  const yanyana = "He lifts the granddaughter onto the wet slipway with both arms, back bending. The dog crouches beside her with matted fur";
  const p = olc(paket([ILK[0], yanyana, ILK[2], ILK[3]]));
  assert.ok(!p.kusurlar.includes(IKI_YAN), p.kusurlar.join());
  assert.deepEqual(yanlari(p), ["", "granddaughter", "dog", "granddaughter"]);
  assert.doesNotMatch(p.sahneler[1].prompt, /crouches/);
  // Köpeğin başka sahnesi yoksa silinmez; ardından "Its ..." geliyorsa da metne dokunulmaz.
  assert.ok(olc(paket([ILK[0], yanyana, ILK[3], ILK[0]])).kusurlar.includes(IKI_YAN));
  assert.ok(olc(paket([ILK[0], `${yanyana}. Its ears lie flat against its head`, ILK[2], ILK[3]])).kusurlar.includes(IKI_YAN));
  // Gerçek modelin hikâyesi: ikisi iki sahnede birlikteydi, "yalnız biri kalsın" denince köpek filmden siliniyordu.
  const q = olc(paket([ILK[0], "He rows hard toward the granddaughter and the dog on the black rock, arms pulling the oars", "He pulls the granddaughter and the dog into the boat with both arms, back bending", ILK[0]]));
  assert.deepEqual(q.nerede[IKI_YAN], [{ no: 2, soz: "yalnız the granddaughter kalsın" }, { no: 3, soz: "yalnız the dog kalsın" }]);
});

test("tarifi yazılmamış başka bir kişi kusurdur; cinsi yazmayan kahraman, kalabalık ve resimdeki kişi değildir", () => {
  const sahnede = (cumle, ek) => olc(paket([ILK[0], ILK[1], cumle, ILK[3]], { ucuncu: null, ...ek }));
  for (const [cumle, soz] of [["He lifts the old woman onto the slipway, arms locked under hers", "woman"], ["He hands the oar to a young boy on the quay, arms stretched out", "boy"]]) {
    const p = sahnede(cumle);
    assert.deepEqual(p.nerede[TARIFSIZ_UCUNCU], [{ no: 3, soz }], cumle);
  }
  // Konudaki hayvan da birden çok sahnede tarifsiz kalmaz; bir kez geçen kalır.
  const kopekli = (n) => olc(paket([ILK[0], ILK[1], ILK[2], n > 1 ? "He carries the wet dog up the slipway in both arms, knees bending low" : ILK[3]], { ucuncu: null }));
  assert.deepEqual(kopekli(2).nerede[TARIFSIZ_UCUNCU], [{ no: 3, soz: "the dog" }, { no: 4, soz: "the wet dog" }]);
  assert.ok(!kopekli(1).kusurlar.includes(TARIFSIZ_UCUNCU));
  // Tür adı hikâyenin kahramanındadır, sahneler onu yalnız "the bird" diye anar (31 Aralık).
  const martili = (kahraman, bir = "the injured bird", iki = "the bird's feathers") => olc({ ...paket([ILK[0], ILK[1], `He kneels on the slipway and wraps the net around ${bir}, shoulders hunched`, `He leans over ${iki}, jaw set`], { ucuncu: null }), kurgu: { kahraman } });
  assert.deepEqual(martili("Yaşlı balıkçı ve yaralı martı").nerede[TARIFSIZ_UCUNCU]?.map((x) => x.no), [3, 4]);
  for (const [k, ...x] of [["Yaşlı balıkçı"], ["Yaşlı balıkçı ve yaralı martı", "the bird house", "the bird cage"]]) assert.ok(!martili(k, ...x).kusurlar.includes(TARIFSIZ_UCUNCU), k);
  // Tarifi yazılınca kusur biter ve sahneye girer.
  const p = sahnede("He lifts the old woman onto the slipway, arms locked under hers", { ucuncu: { ad: "the neighbor", tarif: "an old woman with a grey bun, a long purple wool coat, a black skirt and brown leather boots" } });
  assert.ok(!p.kusurlar.includes(TARIFSIZ_UCUNCU));
  assert.equal(yanlari(p)[2], "neighbor");
  const VATMAN = "A retired tram driver in a faded navy uniform coat with brass buttons, round glasses, short silver hair, grey trousers and polished black shoes";
  for (const [cumle, ek] of [
    ["The old man pushes the brass lever forward with both hands, shoulders leaning in", { karakter: VATMAN }],
    ["He runs through the square as children throw petals and women wave from the balconies, arms pumping", {}],
    ["He runs past a boy in the crowd, boots splashing through the puddles", {}],
    ["He wipes the faded photograph of a woman with his sleeve, shoulders shaking", {}],
    ["He carries the net past the woman's empty stall, boots dragging", {}],
    ["The old man turns the brass key with both hands, shoulders leaning in", { karakter: BALIKCI.replace("An old fisherman in his seventies", "A fifty-five-year-old lock keeper").replace("a thick white beard, ", "") }],
    ["He drags a man-high wooden crate across the stones, heels digging in", { karakter: BALIKCI.replace("fisherman", "sailor") }],
  ]) assert.ok(!sahnede(cumle, ek).kusurlar.includes(TARIFSIZ_UCUNCU), cumle);
});

test("adları benzeyen iki yan kişi karışmaz; iki kişiye birden uyan söz kimseye yazılmaz", () => {
  const BUYUK = { ad: "the older brother", tarif: "a tall teenage boy with short red hair, a green canvas jacket, black trousers and brown boots" };
  const KUCUK = { ad: "the younger brother", tarif: "a six-year-old boy with curly blond hair, an orange striped sweater, grey shorts and blue sandals" };
  const p = olc(paket([ILK[0], "He pulls the younger brother over the side of the boat with both arms, back bending hard", "He throws the rope to the older brother with one long swing, hips turning", "He lifts the boy by the shoulders, knees bending low"], { ikinci: BUYUK, ucuncu: KUCUK }), "Yaşlı balıkçı iki kardeşi kurtarır");
  assert.deepEqual(yanlari(p), ["", "younger brother", "older brother", ""]);
  const coban = olc(paket([ILK[0], "He pulls the shepherd boy over the side of the boat with both arms, back bending hard", "He throws the rope to the boy with one long swing, hips turning", ILK[0]], { ikinci: { ...KUCUK, ad: "the boy" }, ucuncu: { ...BUYUK, ad: "the shepherd boy" } }));
  assert.deepEqual(yanlari(coban), ["", "shepherd boy", "boy", ""]);
});

test("kişi yaşını ve cinsini söyleyen sözden de tanınır; sahiplik sözü künyeye girmez", () => {
  const KAPTAN = "A ferry captain in her forties, a strong woman with short curly red hair and green eyes, wearing a navy wool captain's coat with brass buttons, dark grey trousers and black rubber boots";
  const OGUL = { ad: "her son", tarif: "a thin boy of eleven with straight black hair, a grey hooded sweatshirt, an orange life vest, blue jeans and black sneakers" };
  const NINE = { ad: "the grandmother", tarif: "a small old woman of seventy-five with white hair in a bun, round glasses, a purple cardigan and a long brown skirt" };
  const kaptanli = paket(["She pulls the boy away from the broken railing with both arms, back bending", "She kneels in front of the old woman and wraps a blanket around her shoulders", "The woman turns the big wooden wheel with both hands, shoulders leaning in", "She sits on the bench with her son asleep against her shoulder, hand on his hair"], { karakter: KAPTAN, ikinci: OGUL, ucuncu: NINE });
  // Ortak fiziği balıkçının filmi için yazılmıştı: kadın kaptanda "His jaw" ikinci kişiyi, oğlunu anlatırdı.
  const kaptan = olc({ ...kaptanli, sahneler: kaptanli.sahneler.map((x) => ({ ...x, prompt: x.prompt.replace("His jaw is set and his eyes", "Her jaw is set and her eyes") })) });
  assert.deepEqual(yanlari(kaptan), ["son", "grandmother", "", "son"]);
  assert.ok(![IKI_YAN, BELIRSIZ_KISI, TARIFSIZ_UCUNCU].some((k) => kaptan.kusurlar.includes(k)), kaptan.kusurlar.join());
  // Kahramanın cinsi tarifinde değil sahnelerinde yazılı.
  const doktor = olc(paket(["The doctor lifts the patient onto the bench with both arms, back bending", "The doctor takes the lamp from the nurse and raises it, arm stretched out", "He presses a towel against the old man's arm, shoulders leaning in", "The woman hands him a blanket and he spreads it with both hands"], {
    karakter: "A young doctor in a white coat with short black hair, brown eyes, blue trousers and white shoes",
    ikinci: { ad: "the patient", tarif: "an old man of seventy with a bald head, a grey beard, striped blue pajamas and brown slippers" }, ucuncu: { ad: "the nurse", tarif: "a tall woman of thirty with red hair in a bun, a green uniform dress and white shoes" },
  }), "Doktor, hasta ve hemşire vapurda mahsur kalır");
  assert.deepEqual(yanlari(doktor), ["patient", "nurse", "patient", "nurse"]);
  for (const [tarif, yas] of [["A fifty-five-year-old lock keeper", [55, 55]], ["A man in his late forties", [40, 49]], ["a girl of seven with braids", [7, 7]], ["a 72-year-old man", [72, 72]], ["A teenager in her teens", [13, 19]], ["a woman, aged eighty, in a coat", [80, 80]], ["A man in an old coat of three colors", null], ["one of three sisters", null]]) assert.deepEqual(yasAraligi(tarif), yas, tarif);
});

test("ikizler: ikisine birden uyan söz ve çoğul yazılan iki kişi kusurdur", () => {
  const IKIZ = [{ ad: "the first twin", tarif: "a girl of seven with blonde braids, a red raincoat, blue jeans and white boots" }, { ad: "the second twin", tarif: "a girl of seven with dark curls, a green raincoat, black leggings and yellow boots" }];
  const ikizli = (son, [ikinci, ucuncu] = IKIZ) => olc(paket(["He lifts the first twin over the railing with both arms, back bending", "He carries the second twin up the ladder, boots slipping", son, ILK[0]], { ikinci, ucuncu }), "Balıkçı fırtınada ikizleri kurtarır");
  const belirsiz = ikizli("He kneels and hugs the girl on the bench, arms closing around her");
  assert.deepEqual(belirsiz.nerede[BELIRSIZ_KISI], [{ no: 3, soz: "girl" }]);
  assert.deepEqual(yanlari(belirsiz), ["first twin", "second twin", "", ""]);
  for (const son of ["He holds the twins by the hands and runs along the quay, coat flying", "He carries both girls up the slipway, one on each arm, knees bending", "He kneels on the stones and hugs them, shoulders shaking", "He pulls them both close under his jacket, back bending low"]) {
    const p = ikizli(son);
    assert.deepEqual([p.nerede[IKI_YAN]?.map((x) => x.no), p.kusurlar.includes(BELIRSIZ_KISI)], [[3], false], son);
  }
  for (const son of ["He runs past the children on the quay, arms pumping", "He grabs the wet ropes and pulls them hand over hand, back bending"]) assert.ok(!olc(paket([ILK[0], ILK[1], son, ILK[3]])).kusurlar.includes(IKI_YAN), son);
  const YAVRU = [{ ad: "the grey kitten", tarif: "a tiny grey kitten with blue eyes, white paws and a short tail" }, { ad: "the black kitten", tarif: "a tiny black kitten with yellow eyes, a white tail tip and long whiskers" }];
  assert.ok(ikizli("He carries both kittens up the slipway inside his jacket, knees bending", YAVRU).kusurlar.includes(IKI_YAN));
});

test("yazara konudaki yöntemin gerçekte nasıl yapıldığı söylenir, tanınmayan konuda söylenmez", () => {
  const ayar = { sahne: 3, sure: 15, yayin: "short" }, istek = (konu) => hikayeIstegi(konu, TARZLAR.duygu, ayar);
  assert.match(istek("Adam, ince buzdaki köpeğe merdivenin üstünde sürünerek ulaşır"), /Konudaki iş buysa gerçekte böyle yapılır, olaylar ve sözler buna uyar; konu başka bir işi anlatıyorsa bu satırı yok say: Merdiven dik durmaz/);
  assert.match(istek("Bir dede torununa eski saatini bırakır"), /kurma düğmesi/); assert.doesNotMatch(istek("Bir dede torununa sabretmeyi öğretir"), /gerçekte böyle yapılır/);
});

test("ucuncu alanı yalnız konu ya da hikâye üç canlı sayıyorsa istenir; konuşmalı videoda istenmez", () => {
  const ayar = { sahne: 4, sure: 20, yayin: "short" };
  const hikaye = (kahraman = "", konusan) => ({ kurgu: { kahraman }, sahneler: SOZLER.map((seslendirme) => ({ olay: "Bir iş olur.", seslendirme, ...(konusan ? { konusan } : {}) })) });
  const istek = (konu, h = hikaye(), a = ayar) => goruntuIstegi(konu, h, TARZLAR.sinematik, a);
  const TEK = "Bir postacı karda son mektubu yetiştirmek için buz tutmuş köprüden geçer";
  for (const konu of [KONU, "Üç kardeş ormanda kaybolan köpeklerini arar", "Anne kedi ile iki yavrusu selden kaçar", "Dede, torunu ve komşusu köyün kuyusunu kazar"]) {
    assert.match(istek(konu), /"ucuncu": hikâyedeki üçüncü kişi/, konu);
    assert.match(hikayeIstegi(konu, TARZLAR.sinematik, ayar), /konudaki öteki iki kişi ya da hayvan, başkası yok/, konu);
  }
  for (const konu of [TEK, "Fenerci kız sönen feneri dedesi için yeniden yakar", "Küçük tilki annesine su taşımak için yarışır", "Göçebe, develeri serbest bırakıp su kokusunu takip eder", "Kızıl saçlı kız kızağıyla kuşatılan köye annesinin ilacını götürür"]) {
    assert.doesNotMatch(istek(konu), /ucuncu/, konu);
    assert.match(hikayeIstegi(konu, TARZLAR.sinematik, ayar), /Kahraman ve en çok bir kişi daha; en çok iki mekân/, konu);
  }
  // Yılın, yaşın sayısı kişi sayısı değildir (356. deneme); "askerden dönen baba" tek kişidir, "fare dostu" bir faredir.
  for (const [konu, n] of [["Kaybolan köpeğini üç yıl sonra bulan çocuk", 2], ["on iki yaşındaki çırak ve ustası", 2], ["askerden dönen baba ve küçük kızı", 2], ["Şef kedi Pamuk ve küçük fare dostu", 2], ["üç yıl sonra üç kardeş", 3], ["asker ve doktor", 2], ["iki kurt ve tilki", 3]]) assert.equal(canliSay(konu), n, konu);
  for (const [konu, n] of [["Kaptan fırtınada ikizleri kurtarır", 3], ["Genç balıkçı, yaşlı balıkçıyı ve köpeğini kurtarır", 3], ["Doktor, hasta ve hemşire vapurda mahsur kalır", 3], ["Kız, hasta annesine ilaç götürür", 2], ["Yaşlı balıkçı ağını atar, balıkçı eve döner", 1], ["Doktor hastaneye yetişir", 1],
    // "Atıyla", "ejderhadan" ek almış ayrı canlılardır; "kaptan kız" ve "genç kadın dalgıç" tek kişidir.
    ["İki taksici trafikte kapışır", 2], ["Kaleci penaltıyı kurtarır", 1], ["Futbolculuk okulunda antrenör", 1], ["Genç postacı kadın atıyla yanan köprüden yaralı kovboyu kurtarır", 3], ["Yaşlı arıcı, yardımcısı ve oğlu kovanı taşır", 3], ["Arıcılıkla geçinen çoban", 1], ["Yaşlı kadın komşusuna yardımcı olur", 2], ["İki arkeolog ve sadık köpekleri sarsılan sütunu omuzlar", 3], ["İki defineci ve küçük köpeği uçurumun kenarına asılır", 3], ["Eczacı, komşusuna oyuncak bir korsanlık haritası verir", 2], ["Mimarinin sırrını çözen berber", 1], ["Oyuncu kedi yavrusu ile yaşlı balıkçı", 2], ["Oyuncu minik yavru kedi ile dede", 2], ["Oyuncu ile köpek", 2], ["Anne kedi yavrusunu arar", 2], ["Yaşlı oduncu, alevler yaklaşınca yanındaki köylü ile korucuyla beraber durur", 3], ["Arkeolog kumun altındaki kapıyı açar", 1], ["Şövalye atıyla ejderhadan prensesi kurtarır", 4], ["Çoban köpeğiyle kaybolan turisti bulur", 3], ["Kaptan kız fırtınada koşar", 1], ["Genç kadın dalgıç batık gemide balinayı kurtarır", 2], ["Yaşlı kaptan teknesiyle açılır", 1], ["Balıkçı ahtapotla dost olur", 2], ["Çoban kurtla arkadaş olur, dostunu kurtarır", 3]]) assert.equal(canliSay(konu), n, konu);
  assert.match(istek(TEK, hikaye("postacı, yaşlı kadın ve köpeği")), /"ucuncu"/);
  assert.match(istek(TEK, hikaye(), { ...ayar, emir: { kisiler: [{ ad: "a" }, { ad: "b" }, { ad: "c" }], ayrinti: [], istemez: [], olaylar: [] } }), /"ucuncu"/);
  assert.doesNotMatch(istek(KONU, hikaye("", "kahraman")), /"ucuncu"/);
});

test("editör ucuncu alanını yazmazsa kişi kaybolmaz; eksik tarifi düzeltme turu yazdırır", async () => {
  const ham = paket();
  assert.deepEqual(eksigiTamamla({ sahneler: ham.sahneler }, ham).ucuncu, KOPEK);
  assert.deepEqual(eksigiTamamla({ sahneler: ham.sahneler, ucuncu: null }, ham).ucuncu, KOPEK);
  const eksik = paket([ILK[0], ILK[1], "He lifts the old woman onto the slipway, arms locked under hers", ILK[3]], { ucuncu: undefined });
  const KOMSU = { ad: "the old woman", tarif: "a thin woman in her eighties with a grey bun, a long purple wool coat, a black skirt and brown leather boots" };
  let sorulan = "";
  globalThis.fetch = async (_, init) => {
    sorulan = JSON.parse(init.body).messages.map((m) => m.content).join("\n");
    return new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify({ sahneler: [], ucuncu: KOMSU }) } }] }));
  };
  const onceki = olc(eksik);
  const x = await goruntuyuDuzelt({ GROQ_API_KEY: "G" }, eksik, KONU, { sahne: 4 }, onceki, 20000, [], ["openai/gpt-oss-20b"]);
  assert.match(sorulan, /3\. sahne \("woman"\): sahnede kim olduğu ucuncu alanında yazılmamış/);
  assert.match(sorulan, /"ikinci", "ucuncu", "nesne" alanları da/);
  assert.ok(onceki.kusurlar.includes(TARIFSIZ_UCUNCU) && !x.paket.kusurlar.includes(TARIFSIZ_UCUNCU));
  assert.equal(yanlari(x.paket)[2], "old woman");
});

test("kuyruktaki üç kişili işin tek sahnesi değişince herkes kendi tarifiyle kalır", async () => {
  const p = olc(paket());
  const is = { id: "abc", konu: KONU, tarz: "sinematik", karakter: p.karakter, dunya: p.dunya, anlatici: "sinematik", sahne_promptlari: p.sahneler.map((x) => x.prompt), prompt: "", seslendirmeler: SOZLER, sure: 20, sahneler: 4 };
  const parca = sahneleriAyir(is);
  assert.deepEqual([parca.ikinci.ad, parca.ucuncu.ad], ["granddaughter", "dog"]);
  const degistir = async (sira, prompt, ek = {}, is2 = is) => {
    let sorulan = "";
    globalThis.fetch = async (_, init) => {
      sorulan = JSON.parse(init.body).messages.map((m) => m.content).join("\n");
      return new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify({ goruntu_degisir: true, yer_degisir: false, soz_degisir: false, yer: "", seslendirme: "", prompt, ...ek }) } }] }));
    };
    const o = panelOrtami({ GROQ_API_KEY: "G" }, 42);
    return { r: await o.a.sahneDegistir(o.env, is2, sira, "halat kopsun"), sorulan };
  };
  const { r, sorulan } = await degistir(2, `He hauls the dog up the broken rope hand over hand, shoulders heaving. ${GERISI}`);
  assert.match(sorulan, /Üçüncü kişi \(sabit\): the dog, a large shaggy/);
  assert.deepEqual(r.senaryo.sahne_promptlari.filter((_, i) => i !== 2), is.sahne_promptlari.filter((_, i) => i !== 2));
  assert.ok(r.senaryo.sahne_promptlari[2].includes(`${parca.ucuncu.cumle}. He hauls the dog up the broken rope`), r.senaryo.sahne_promptlari[2]);
  assert.ok(!r.senaryo.sahne_promptlari[2].includes("granddaughter"));
  // İki kişili işin sahnesine istekle gelen üçüncü kişi kendi tarifiyle girer.
  const iki = { ...is, sahne_promptlari: is.sahne_promptlari.map((x, i) => (i === 2 ? x.replace(`${parca.ucuncu.cumle}. `, "").replace("the dog out of the foam by its collar", "the net out of the foam") : x)) };
  const yeni = await degistir(2, `He drags the dog out of the foam by its collar, knees pressed against the planks. ${GERISI}`, { ucuncu: KOPEK }, iki);
  assert.match(yeni.sorulan, /- ucuncu: yalnız istek sahneye yeni bir kişi/);
  assert.ok(yeni.r.senaryo.sahne_promptlari[2].includes("Second character: the dog, a large shaggy brown sheepdog"), yeni.r.senaryo.sahne_promptlari[2]);
});

const EMIR = { kisiler: [], olaylar: [], ayrinti: [], sozler: [], istemez: [] };
const UCU = "He kneels on the quay and holds the dog while the granddaughter leans against his shoulder, arms shaking";
const FENER = { ad: "the brass lantern", tarif: "a palm-sized round brass lantern with scratched glass and a small amber flame" };

test("kanal sahibi üçünü aynı sahnede isterse sahne ikisinin de tarifini taşır: önce anılan ikinci, öteki üçüncü", () => {
  const p = olc(paket([ILK[0], ILK[1], ILK[2], `${UCU}. The brass lantern burns beside him`], { emir: EMIR, nesne: FENER }));
  const son = p.sahneler[3].prompt, kunye = (x) => `the ${x.ad.slice(4)}, ${x.tarif}`;
  assert.ok(son.includes(`. Second character: ${kunye(KOPEK)}. Third character: ${kunye(TORUN)}. Key object: the brass lantern, `), son);
  assert.ok(son.length <= 1600, son.length);
  assert.ok(son.includes("holds the dog while the granddaughter leans"));
  // Tek başına göründüğü sahnede aynı tarifle yine ikincidir.
  assert.ok(p.sahneler[1].prompt.includes(`Second character: ${kunye(TORUN)}. `));
  assert.ok(p.sahneler.slice(0, 3).every((x) => !x.prompt.includes("Third character")));
  // Kendisi istemediyse ara sahne kusurludur, yalnız biri kalsın istenir. Düzeltilemeyip ikisi de anılıyorsa öteki tarifsiz çizilmez.
  const ara = olc(paket([ILK[0], UCU, ILK[2], ILK[3]]));
  assert.deepEqual(ara.nerede[IKI_YAN].map((x) => x.no), [2]);
  assert.deepEqual(ara.sahneler.map((x) => x.prompt.includes("Third character")), [false, true, false, false]);
  const istek = goruntuIstegi(KONU, { kurgu: {}, sahneler: SOZLER.map((seslendirme) => ({ olay: "Bir iş olur.", seslendirme })) }, TARZLAR.sinematik, { sahne: 4, sure: 20, yayin: "short", emir: { ...EMIR, kisiler: [{ ad: "dede" }, { ad: "torun" }, { ad: "köpek" }] } });
  assert.match(istek, /İş emri üçünü aynı sahnede istiyorsa o sahnede ikisi de kısa adıyla anılır, yeri ve işi ayrı ayrı yazılır; o prompt \d+-\d+ kelime olur\./);
});

test("filmin son sahnesinde üçü buluşabilir: kusur sayılmaz, ikisinin de tarifi girer, ikizlerin çoğulu da olur", () => {
  for (const son of ["He pulls the granddaughter and the dog close on the bench, one arm around each of them", "He leads the granddaughter across the wet quay by the hand, the dog trotting beside them"]) {
    const p = olc(paket([ILK[0], ILK[1], ILK[2], son])), x = p.sahneler[3].prompt;
    assert.ok(![IKI_YAN, "hareketsiz sahne"].some((k) => p.kusurlar.includes(k)), p.kusurlar.join());
    assert.ok(x.includes(". Second character: the granddaughter, ") && x.includes(". Third character: the dog, "), x);
  }
  // Ara sahnede ikisi birdense, finalde görünmeleri kimin kalacağını değiştirmez: orada az görünen kalır.
  const p = olc(paket([ILK[0], ILK[1], UCU, "He pulls the granddaughter and the dog close on the bench, one arm around each of them"]));
  assert.deepEqual(p.nerede[IKI_YAN], [{ no: 3, soz: "yalnız the dog kalsın" }]);
  assert.match(hikayeIstegi(KONU, TARZLAR.sinematik, { sahne: 4, sure: 20, yayin: "short" }), /üçü yalnız SON olayda buluşabilir/);
});

test("üçünün birlikte olduğu iş geri okunur, sahnesi değişir ve dizide aynı görünür", async () => {
  const p = olc(paket([ILK[0], UCU, ILK[2], ILK[1]], { emir: EMIR }));
  const is = { id: "abc", konu: KONU, tarz: "sinematik", karakter: p.karakter, dunya: p.dunya, anlatici: "sinematik", sahne_promptlari: p.sahneler.map((x) => x.prompt), prompt: "", seslendirmeler: SOZLER, sure: 20, sahneler: 4 };
  const parca = sahneleriAyir(is);
  assert.deepEqual([parca.ikinci.ad, parca.ucuncu.ad], ["dog", "granddaughter"]);
  assert.match(parca.ucuncu.cumle, /^Second character: the granddaughter, a seven-year-old/);
  assert.match(parca.sahneler[1].prompt, /^He kneels on the quay/);
  // Konuşan kişi hep ikincidir: ilk anılan o olmasa da.
  assert.equal(sahneleriAyir({ ...is, konusanlar: [null, null, null, { kim: "ikinci" }] }).ikinci.ad, "granddaughter");
  const prompt = `He carries the granddaughter up the slipway while the dog runs beside him, boots splashing. ${GERISI}`;
  globalThis.fetch = async () => new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify({ goruntu_degisir: true, yer_degisir: false, soz_degisir: false, yer: "", seslendirme: "", prompt }) } }] }));
  const o = panelOrtami({ GROQ_API_KEY: "G" }, 42);
  const yeni = (await o.a.sahneDegistir(o.env, is, 3, "köpek de yanlarında koşsun")).senaryo.sahne_promptlari;
  assert.ok(yeni[3].includes(`${parca.ucuncu.cumle}. ${parca.ikinci.cumle.replace("Second", "Third")}. He carries the granddaughter`), yeni[3]);
  assert.deepEqual(yeni.slice(0, 3), is.sahne_promptlari.slice(0, 3));

  const not = bolumNotu(is);
  assert.deepEqual(not.kisiler.map((k) => k.ad), ["dog", "granddaughter"]);
  const eski = "the granddaughter, an eight-year-old girl with a short blonde bob, a yellow raincoat, grey trousers and red boots";
  const sabit = kisileriSabitle(is, [{ ad: "granddaughter", tarif: eski }]).sahne_promptlari;
  assert.ok(sabit[1].includes(`Third character: ${eski}. `) && sabit[3].includes(`Second character: ${eski}. `), sabit.join("\n"));
});

test("kahramanı iki kişi olan filmde ikincisi kaybolmaz: istek onu ister, eksikse kusur sayılır, düzeltme kurdun üstüne yazmaz", async () => {
  const KENT = "İki savaşçı ve bir kurt antik kentte mühürlü sandığı kayanın altından çeker";
  const SAVASCI = "A man in his late 30s, muscular build, tan skin, short dark hair, deep brown eyes, wearing a long charcoal linen tunic, navy blue canvas trousers and worn brown leather boots";
  const KURT = { ad: "the wolf", tarif: "a large grey wolf with thick fur, amber eyes and a bushy tail, standing on four powerful paws" };
  const IKINCI = { ad: "the second warrior", tarif: "a man in his 40s with a braided red beard, a shaved head, a green wool cloak, grey trousers and black boots" };
  const eylem = ["He hauls the rope toward the chest, shoulders heaving", "He steps back as the wolf bares its teeth at the shadow", "He lifts the lid of the chest with both hands, the wolf beside him"];
  const p = (ek = {}, kahraman = "iki savaşçı ve bir kurt") => ({ ...paket(eylem, { karakter: SAVASCI, ikinci: null, ucuncu: KURT, dunya: "The stone plaza of a ruined city paved with cracked grey marble slabs, a sealed chest lies on the left, crumbling stone arches stand on the right, clear midday light", ...ek }), kurgu: { ...paket().kurgu, kahraman } });
  const eksigi = (x, konu = KENT) => olc(x, konu).kusurlar.find((k) => /biri eksik/.test(k)) || "";
  assert.match(eksigi(p()), /^konuda iki savaşçı var, filmde biri eksik; o da "ucuncu" alanında/);
  assert.match(eksigi(p({ ucuncu: null, sahneler: undefined, ...{ sahneler: paket(eylem.map((x) => x.replace(/ as the wolf.*|, the wolf.*/, " from the shadow"))).sahneler } })), /o da "ikinci" alanında/);
  assert.match(eksigi(p({}, "Savaşçılar ve kurt")), /iki savaşçı/);
  assert.equal(eksigi(p({}, "Savaşçıların kurdu"), "Kurt sandığı çeker"), "");
  // "Taksici Selim ve rakibi Murat": konudaki iki taksiciden biri hiçbir sahnede yoksa kusurdur; konu tek kişiyi söylüyorsa değildir.
  const ikinci = (konu, kahraman, ek = {}) => olc({ ...p({ ikinci: null, ucuncu: null, ...ek }, kahraman), sahneler: paket(["He swings the door open", "He steps back from the shadow", "He lifts the lid of the chest"]).sahneler }, konu).kusurlar.some((k) => /ikincisi hiçbir sahnede görünmüyor/.test(k));
  assert.ok(ikinci("İki savaşçı kapıda kapışır", "Savaşçı Selim ve rakibi Murat"));
  assert.ok(!ikinci("Savaşçı kapıda bekler", "Savaşçı Selim ve rakibi Murat"));
  // İkinci savaşçı görünüyorsa, kahraman tek kişiyse ya da "iki" başka bir şeyi sayıyorsa kusur yoktur.
  assert.equal(eksigi(p({ ikinci: KURT, ucuncu: IKINCI, sahneler: paket([eylem[0].replace("He hauls", "He and the second warrior haul"), ...eylem.slice(1)]).sahneler })), "");
  for (const [konu, kahraman] of [[KENT, "genç bir savaşçı"], ["Limanda bir çırak zinciri çeker", "Genç çırak ve yanındaki iki işçi"], ["İki çocuk babası bir işçi", "İki çocuk babası bir işçi"], ["İki asker botu bulan adam", "yaşlı adam"], ["Adam ve kurdu, iki dost", "iki dost"], ["İki yolcu taşıyan pilot dağa iner", "iki yolcu taşıyan pilot"], ["İki asker arkadaşını taşıyan doktor", "iki asker arkadaşını taşıyan doktor"]]) assert.equal(eksigi(p({}, kahraman), konu), "", kahraman);
  // İstek ikinci savaşçıyı baştan ister; tek kahramanlı hikâyenin isteği değişmez.
  const istek = (kahraman) => goruntuIstegi(KENT, { kurgu: { kahraman }, sahneler: SOZLER.slice(0, 3).map((x) => ({ olay: x, seslendirme: x })) }, TARZLAR.sinematik, { sahne: 3, sure: 15, yayin: "short" });
  assert.match(istek("iki savaşçı ve bir kurt"), /kahramanı iki kişi \(savaşçı\).*"ikinci" null kalmaz/);
  for (const x of ["genç bir savaşçı", "Genç çırak ve yanındaki iki işçi"]) assert.doesNotMatch(istek(x), /kahramanı iki kişi/);
  // Kurt yalnız "ucuncu" alanına yazılmıştı; gelen ikinci savaşçı onun yerine geçmez.
  globalThis.fetch = async () => new Response(JSON.stringify({ choices: [{ message: { content: JSON.stringify({ sahneler: [{ no: 1, prompt: `He and the second warrior haul the rope toward the chest, shoulders heaving. ${GERISI}` }], ucuncu: IKINCI }) } }] }));
  const x = await goruntuyuDuzelt({ GROQ_API_KEY: "G" }, p(), KENT, { sahne: 3 }, olc(p(), KENT), 20000, [], ["openai/gpt-oss-20b"]);
  assert.deepEqual([x.ham.ikinci.ad, x.ham.ucuncu.ad], ["the wolf", "the second warrior"]);
  assert.deepEqual(yanlari(x.paket), ["second warrior", "wolf", "wolf"]);
});

test("iki yaşlı işçinin tarifi çocuğun sahnesine yazılmaz, sözlerin anlattığı tekne filmde eksikse söylenir, limanın kendi zemini ayrı yer sayılmaz", () => {
  const LIMAN = "Viktorya limanında genç bir çırak ağır çapa zincirini çekerek teknesini iskeleye bağlar";
  const CIRAK = "A man in his early 20s, lean and wiry build, tanned skin, short messy brown hair, dark eyes, wearing a long coarse charcoal linen shirt, worn navy blue wool trousers and heavy dark leather boots";
  const ISCILER = { ad: "the two workers", tarif: "two older men, weathered skin, grey hair, wearing heavy brown canvas aprons over stained tan shirts" };
  const RIHTIM = "Victorian era harbor, cobblestone pier, wooden docks, dark grey stone walls. The churning sea lies on the left, the wooden pier stands on the right. A heavy grey sky looms, white-capped waves crashing against the stone";
  const ilk = ["He hauls the heavy anchor chain toward the pier, shoulders heaving", "The two workers pull the chain beside him, boots sliding", "He holds the taut chain while a small child clings to a floating plank behind it"];
  const soz = ["Fırtına yaklaşırken bu çırak neden zinciri çekiyor?", "Zincir çözülünce tekne kıyıdan hızla uzaklaşacak!", "Çırak tekneyi değil, dalgaların arasındaki çocuğu kurtardı!"];
  const yaz = ({ dunya = RIHTIM, yer = "Elsewhere, on the wet cobblestone edge", isler = ilk, ikinci = ISCILER, konu = LIMAN, sozler = soz } = {}) => {
    const p = paket(isler, { karakter: CIRAK, ikinci, ucuncu: null, dunya });
    return olc({ ...p, kurgu: { ...p.kurgu, kahraman: "genç çırak" }, sahneler: p.sahneler.map((x, i) => ({ ...x, seslendirme: sozler[i], yer: i === 2 ? yer : "" })) }, konu);
  };
  const a = yaz();
  assert.deepEqual(yanlari(a), ["", "two workers", ""]);
  assert.match(a.sahneler[1].prompt, /the two workers, two older men/);
  assert.deepEqual(a.nerede[TARIFSIZ_UCUNCU], [{ no: 3, soz: "child" }]);
  assert.match(a.sahneler[2].prompt, /The churning sea lies on the left/);
  const TEKNE = /sözlerin anlattığı "tekne" görüntüde hiç yok/;
  assert.ok(a.kusurlar.some((k) => TEKNE.test(k)), a.kusurlar.join());
  // Teknesi yazılan film, sözde ya da konuda anılmayan tekne kusur değildir; "gemici", "trend" araç sayılmaz.
  for (const x of [{ dunya: RIHTIM.replace("wooden docks", "an old fishing boat at the wooden docks") }, { sozler: soz.map((s) => s.replace("tekneyi", "zinciri").replace("tekne", "halat")) }, { konu: "Genç bir çırak limanda zinciri çeker" }, { konu: "Gemrik'te trend olan çırak", sozler: ["Bu trend nereden çıktı?", "Trend büyüdü ve herkes geldi!", "Trend bitti ama o kaldı."] }]) assert.ok(!yaz(x).kusurlar.some((k) => /görüntüde hiç yok/.test(k)), JSON.stringify(x));
  // "Tren hiç gelmedi" diyen filmde tren istenmez.
  const GAR = { dunya: "A quiet old railway platform with wet grey tiles, iron benches on the left, a brick waiting room on the right, pale morning light", konu: "Tren garında bekleyen köpek sahibini arar" };
  for (const [soz2, istenir] of [["Ama o tren hiç gelmedi.", false], ["Son treni kaçırdı!", false], ["Gelen tren artık yok.", false], ["Tren durdu ve kapıları açıldı!", true]]) assert.equal(yaz({ ...GAR, sozler: ["Bu köpek kimi bekliyor?", soz2, "Yine de her sabah oradaydı."] }).kusurlar.some((k) => /görüntüde hiç yok/.test(k)), istenir, soz2);
  // Uzay gemisinin koridoru, arabanın direksiyonu taşıtın kendisidir; adı konudan seçilir.
  const uzay = (dunya, konu, arac) => yaz({ dunya, konu, sozler: [`Bu ${arac} neden durdu?`, "Işıklar birer birer söndü!", `Sonunda ${arac} yeniden çalıştı!`] }).kusurlar.find((k) => /görüntüde hiç yok/.test(k)) || "";
  assert.equal(uzay("Interior of a narrow spacecraft corridor, ribbed metal walls, dim amber emergency lights, dark steel floor", "Mühendis uzay gemisini onarır", "gemi"), "");
  assert.equal(uzay("A dusty desert road at midday, hot haze, a cracked dashboard and steering wheel in front, red hills on the right", "Adam çölde arabasını onarır", "araba"), "");
  assert.match(uzay("A dusty desert road at midday, hot haze over the cracked asphalt, red rocky hills on the right", "Adam çölde kamyonunu onarır", "kamyon"), /"kamyon" görüntüde hiç yok.*\("truck"\)/);
  // "Yük arabası" el arabasıdır: antik sokağa otomobil istenmez, "handcart" arabanın kendisidir (31 Aralık, 111. deneme).
  assert.equal(uzay("A stone-paved uphill street, market stalls on the right, a wooden handcart filled with baskets on the left, midday sun", "Genç hamal yokuştan kayan yük arabasını durdurur", "araba"), "");
  assert.match(uzay("A stone-paved uphill street, market stalls on the right, a steep slope on the left, midday sun", "Genç hamal yokuştan kayan yük arabasını durdurur", "araba"), /\("wooden cart"\)/);
  assert.match(uzay("A quiet paved street, brick houses on the right, a small park on the left, midday sun", "Genç adam atölyenin önünde arabasını onarır", "araba"), /\("car"\)/);
  // Çocuk olan ya da yaşı bilinmeyen yan kişi "the child" sözüyle anılabilir; yetişkinin yanında "they" kalır.
  const COCUK = { ad: "the boy", tarif: "a 7-year-old boy, messy blonde hair, pale skin, wearing a teal knitted sweater and dark denim jeans" };
  assert.equal(yanlari(yaz({ ikinci: COCUK }))[2], "boy");
  assert.equal(yanlari(yaz({ isler: [ilk[0], ilk[1], "He holds the taut chain with the workers while a small child clings to a plank"] }))[2], "two workers");
  // Başka malzeme ya da adı olan yer ayrı kalır.
  assert.doesNotMatch(yaz({ yer: "Elsewhere, on the wet marble floor" }).sahneler[2].prompt, /The churning sea lies on the left/);
  assert.match(yaz({ yer: "Elsewhere, on the edge of the wooden pier" }).sahneler[2].prompt, /The churning sea lies on the left/);
});

test("olayın içindeki hayvan dünyanın düzeninden düşer; kuzu, koyun, inek konudan tanınır", () => {
  const ZEYTINLIK = "Dusty ancient olive grove, dry cracked earth with scattered silver-green leaves, gnarled olive trees with thick bark. ";
  const YERLESIM = "The wounded lamb lies on the left, the giant snake stands on the right";
  const isler = ["He pushes the rusty knife between the thick scales of the snake", "He widens the gap between the snake and the lamb, straining", "He pulls the lamb out of the loosened coils of the snake"];
  const dunyasi = (yerlesim, x = isler) => olc(paket(x, { ikinci: null, ucuncu: null, dunya: `${ZEYTINLIK}${yerlesim}. Afternoon sun, pale dusty sky` }), "Yaşlı köylü yılanın sardığı kuzuyu kurtarır").dunya;
  assert.doesNotMatch(dunyasi(YERLESIM), /lamb|snake|\bon the (?:left|right)\b/);
  assert.match(dunyasi(YERLESIM), /thick bark\. Afternoon sun/);
  assert.match(dunyasi("The wounded lamb lies on the left, the stone well stands on the right"), /thick bark\. The stone well stands on the right\. Afternoon/);
  // Tek sahnede anılan hayvan, heykel, sürü ve hayvanın adını taşıyan yapı dünyada kalır.
  for (const [yerlesim, x] of [
    ["The wounded deer lies on the left, the stone well stands on the right", ["He walks down the dusty path", "He climbs over the fallen trunk", "He lifts the deer out of the ditch"]],
    ["The stone lion stands on the left, the iron gate stands on the right", ["He touches the lion with one hand", "He pushes the lion aside", "He walks through the gate"]],
    ["The dense flock of sheep lies on the left, the stone well stands on the right", ["He calls the sheep", "He counts the sheep", "He walks beside the sheep"]],
    ["The horse barn stands on the left, the stone well stands on the right", ["He leads the horse", "He feeds the horse", "He rides the horse"]],
  ]) assert.match(dunyasi(yerlesim, x), new RegExp(yerlesim), yerlesim);
  const hayvani = (konu) => (goruntuIstegi(konu, { kurgu: {}, sahneler: SOZLER.map((x) => ({ olay: x, seslendirme: x })) }, TARZLAR.sinematik, { sahne: 4, sure: 20, yayin: "short" }).match(/Konudaki hayvan \(([^)]*)\)/) || ["", ""])[1];
  for (const [konu, hayvan] of [
    ["Yaşlı köylü dev bir yılanın sarmaladığı yaralı bir kuzuyu kurtarır", "snake, lamb"], ["Çoban kayıp kuzusunu kar fırtınasında arar", "lamb"], ["Çoban koyunlarını kurda karşı korur", "wolf, sheep"], ["Çiftçi ineğini satmak zorunda kalır", "cow"], ["Horoz ötünce bütün köy uyanır", "rooster"], ["Avcı kurdun izini sürer", "wolf"], ["Çocuk yaralı kurdu kurtarır", "wolf"],
    ["Aşçı kuzu çevirme yapar", ""], ["Kaza yapan sürücü köpeğini arıyor", "dog"], ["Arkeolog kazı alanında bir çömlek buluyor", ""], ["Aşçı kazanı karıştırır", ""], ["yaban kazı göç eder", "goose"], ["kazlar göle iner", "goose"], ["Çocuk kazını arar", "goose"], ["tilki kazı kovalıyor", "fox, goose"], ["Öküzgözü üzümü toplayan kadın", ""], ["Çakal Carlos yakalanıyor", ""], ["Karaca Ahmet türbesinde dua eden kadın", ""], ["Kurbağalıdere kıyısında balık tutan çocuk", ""], ["Çitayla çevrili bahçe", ""], ["Kuzum dedi yaşlı kadın", ""], ["Dağcı çadırı kurdu ve bekledi", ""], ["Bu tuzağı sen mi kurdun", ""], ["Balıkçı küçük koyun kıyısında oturur", ""], ["Kuzeni ile yarışan çocuk", ""], ["Asansör inerken durur", ""], ["aslan ceylanı kovalıyor", "lion, gazelle"], ["çocuk zebraya bakar", "zebra"], ["leylek yuvasını onarır", "stork"], ["Ceylan gözlü kız gülümser", ""], ["Aşçı tavuk döner keser", ""], ["Boğaz köprüsünde koşan adam", ""], ["Kadın kazağını örer", ""], ["Yüzücü kurbağalama yüzer", ""], ["Dedektif tabancanın horozunu çeker", ""], ["Kuğulu Park'ta buluşan çift", ""], ["Mektubu masaya koyun", ""], ["İnek sütü satan adam", ""],
    ["Terzi köprüde sıkışan küçük kuşu kurtarır", "bird"], ["Çocuk yaralı bir kartalı ve kuş yuvasını bulur", "eagle"], ["Fırıncı kuş sesiyle uyanır", ""], ["Dağcı uçuruma kuş bakışı bakar", ""], ["Dokumacı kuşak örer", ""], ["Kuşkulu bekçi kapıyı dinler", ""],
  ]) assert.equal(hayvani(konu), hayvan, konu);
  // Konuyu açan hayvan kahramandır, "ikinci" için örnek verilen öteki hayvandır (162. deneme).
  for (const [konu, ad] of [["aslan ceylanı kovalıyor", "gazelle"], ["kedi köpekten kaçıyor", "dog"], ["Çiftçi ineğini satmak zorunda kalır", "cow"]]) assert.match(goruntuIstegi(konu, { kurgu: {}, sahneler: SOZLER.map((x) => ({ olay: x, seslendirme: x })) }, TARZLAR.sinematik, { sahne: 4, sure: 20, yayin: "short" }), new RegExp(`tüyü ve boyuyla \\("the ${ad}"\\)`), konu);
  // Köpeğin ağzındaki top aynı anda yerde yatmaz; yerden alınmayan ve avuca sığmayan küre kalır.
  const TOP = { ad: "the lost sphere", tarif: "a palm-sized, bright yellow rubber ball with a textured bumpy surface" }, YATAN = "The lost sphere lies on the stone floor";
  const toplu = (son, nesne = TOP) => olc(paket(["He walks down the dusty path", "He climbs over the fallen trunk", son], { ikinci: null, ucuncu: null, nesne, dunya: `${ZEYTINLIK}${YATAN}. Afternoon sun, pale dusty sky` }), "Yaşlı köylü kayıp küreyi arar").dunya;
  assert.doesNotMatch(toplu("The man grips the lost sphere, jaw set"), /sphere/);
  assert.doesNotMatch(toplu("The lost sphere glints in his hands as he kneels"), /sphere/);
  assert.match(toplu("He stares at the lost sphere, jaw set"), new RegExp(YATAN));
  assert.match(toplu("The man grips the lost sphere, jaw set", { ...TOP, tarif: "a massive, man-high transparent glass sphere with swirling refractions" }), new RegExp(YATAN));
  // İlk göründüğü sahnede yerinden oynatılan sütun ve sandık dünyada bir kez daha yatmaz; önce yanına gidilen, halatla çekilen, yalnız itilmeye çalışılan kalır.
  const SUTUN = { ad: "the marble column", tarif: "a man-high white marble pillar with grey veins" }, YERI = "The marble column lies on the left, the temple altar stands on the right";
  const sutunlu = (ilk, yeri = YERI, orta = "He heaves the marble column upward, jaw set") => olc(paket([ilk, orta, "He slams the marble column down into the crack"], { ikinci: null, ucuncu: null, nesne: SUTUN, dunya: `An ancient marble temple hall with a cracked stone floor. ${yeri}. Afternoon sun, pale dusty sky` }), "Fırıncı mermer sütunu çatlağa taşır").dunya;
  assert.match(sutunlu("He heaves the marble column upward from left to right toward the altar"), /floor\. The temple altar stands on the right\. Afternoon/);
  assert.doesNotMatch(sutunlu("He pushes the marble column aside from left to right toward the altar", "The marble column lies on the left, resting on a damp stone step"), /column/);
  for (const ilk of ["He runs from right to left toward the marble column", "He hauls the heavy rope from right to left toward the marble column", "He pushes the marble column with his shoulder, boots sliding", "He pulls a heavy sack over the marble column"]) assert.match(sutunlu(ilk), /The marble column lies on the left/, ilk);
  // Çekilen kapı yerinde durur.
  const kapi = olc(paket(["He pulls the bronze door back from left to right, shoulders heaving", "He steps through the bronze door", "He closes the bronze door"], { ikinci: null, ucuncu: null, nesne: { ad: "the bronze door", tarif: "a man-high bronze door with a round handle" }, dunya: "An ancient marble temple hall with a cracked stone floor. The bronze door stands on the left, the temple altar stands on the right. Afternoon sun, pale dusty sky" }), "Fırıncı tapınağın kapısını açar").dunya;
  assert.match(kapi, /The bronze door stands on the left/);
  // Konu hayvanı anmasa da hikâyenin kahramanı "Yaşlı balıkçı ve yaralı martı" ise tarifi istenir.
  assert.match(goruntuIstegi("Yaşlı balıkçı fırtınada bir cana sarılır", { kurgu: { kahraman: "Yaşlı balıkçı ve yaralı martı" }, sahneler: SOZLER.map((x) => ({ olay: x, seslendirme: x })) }, TARZLAR.sinematik, { sahne: 4, sure: 20, yayin: "short" }), /Konudaki hayvan \(gull\)/);
});

test("üç kişilik finalde kucaklaşma yalnız final olayı onu anlatıyorsa istenir", () => {
  const istek = (son) => goruntuIstegi("İki savaşçı ve bir kurt mühürlü sandığı açar", { kurgu: { kahraman: "iki savaşçı ve bir kurt" }, sahneler: ["Savaşçılar halatı çeker.", "Kurt gölgeye hırlar.", son].map((olay) => ({ olay, seslendirme: olay })) }, TARZLAR.sinematik, { sahne: 3, sure: 15, yayin: "short" });
  for (const x of ["Savaşçılar sandığın kapağını açar, içinden bir ayna çıkar.", "Çocuklar büyük un çuvalına sarılarak onu durdurur.", "Kurt, kanadı sarılı kuşa bakar.", "Usta kutuyu kucağına alır."]) { assert.doesNotMatch(istek(x), /one arm around each/, x); assert.match(istek(x), /final olayının işini yapar/, x); }
  for (const x of ["Dede torununa ve köpeğine sarılır.", "Antikacılar kedileri kucaklarına alarak uzaklaşır.", "Kardeşler sonunda annelerine kavuşur.", "İki dost birbirine sımsıkı sarılıp ağlar."]) assert.match(istek(x), /one arm around each/, x);
});

test("çiftin ilki kahramandır, zamirle anılır; ikincisi yalnız finalde görünüyorsa ilk sahnede de istenir", () => {
  const KENT = "İki savaşçı ve bir kurt antik kentte mühürlü sandığı kayanın altından çeker";
  const SAVASCI = "A man in his late 30s, muscular build, tan skin, short dark hair, deep brown eyes, wearing a long charcoal linen tunic, navy blue canvas trousers and worn brown leather boots";
  const KURT = { ad: "the wolf", tarif: "a large grey wolf with thick fur, amber eyes and a bushy tail, standing on four powerful paws" };
  const IKINCI = { ad: "the second warrior", tarif: "a man in his 40s with a braided red beard, a shaved head, a green wool cloak, grey trousers and black boots" };
  const isler = ["The first warrior tightens the rope around the chest, shoulders heaving", "The first warrior steps back as the shadow stretches toward the wolf", "The first warrior lifts the lid while the second warrior holds the wolf beside the first warrior's knee"];
  const p = (x = isler, ek = {}, konu = KENT, kahraman = "iki savaşçı ve bir kurt") => { const y = paket(x, { karakter: SAVASCI, ikinci: IKINCI, ucuncu: KURT, dunya: "The stone plaza of a ruined city paved with cracked grey marble slabs, a sealed chest lies on the left, crumbling stone arches stand on the right, clear midday light", ...ek }); return olc({ ...y, kurgu: { ...y.kurgu, kahraman } }, konu); };
  const a = p();
  assert.deepEqual(yanlari(a), ["", "wolf", "second warrior"]);
  assert.match(a.sahneler[0].prompt, /\. He tightens the rope around the chest/);
  assert.match(a.sahneler[2].prompt, /He lifts the lid while the second warrior holds the wolf beside his knee/);
  assert.ok(!a.kusurlar.includes("kahramanın eylemi olmayan sahne"), a.kusurlar.join());
  // "The two adventurers scramble": ikinci adıyla anılmayınca tarifi o sahneye yazılmıyordu (31 Aralık).
  const ikili = p([isler[0], "The two warriors run across the plaza, shoulders heaving", isler[2]]);
  assert.match(ikili.sahneler[1].prompt, /He and the second warrior run across the plaza/);
  assert.equal(yanlari(ikili)[1], "second warrior");
  assert.match(p([isler[0], isler[1], "He looks at the two warriors carved on the arch, holding the wolf beside him"]).sahneler[2].prompt, /the two warriors carved/);
  // Tanınan bedensel işle açılan çift filminde kod ikisini yan yana koyar; tanınmayan işte ve söz birini ayırdığında yazardan istenir (31 Aralık).
  const acilis = (is, soz = "Savaşçılar sandığa ulaşmak için her şeyi göze aldı!") => { const y = p([is, ...isler.slice(1)], { sahneler: [is, ...isler.slice(1)].map((prompt, i) => ({ seslendirme: i ? "Savaşçılar gölgeden hızla geri çekildi!" : soz, prompt: `${prompt}. The torch flame bends in the hot wind. Medium wide shot, 35mm lens.`, yer: "", ara: "" })) }); return y.sahneler[0].prompt; };
  assert.match(acilis("He crawls through the narrow gap, legs pushing through the dust"), /He and the second warrior crawl through the narrow gap/);
  assert.match(acilis("Soaked, he carries the rope toward the chest, shoulders heaving"), /he and the second warrior carry the rope toward/i);
  for (const [is, yalin] of [["pushes", "push"], ["crouches", "crouch"], ["rushes", "rush"], ["marches", "march"], ["dashes", "dash"], ["races", "race"], ["struggles", "struggle"], ["hurries", "hurry"], ["rides", "ride"], ["digs", "dig"]]) assert.match(acilis(`He ${is} across the dusty plaza, shoulders heaving`), new RegExp(`He and the second warrior ${yalin} across`), is);
  assert.match(acilis("He crawls through the narrow gap, legs pushing through the dust", "Savaşçılardan biri sandığa tek başına sürünüyordu!"), /\. He crawls through/);
  // Olay ikisini birlikte anlatırken sahne yalnız ikincisini yazıyordu; kahraman karede işsiz duruyordu (45. deneme).
  const orta = (is, olay = "Savaşçılar yokuş yukarı tırmanırken kayayı omuzlar.") => { const y = [isler[0], is, isler[2]]; return p(y, { sahneler: y.map((prompt, i) => ({ olay: i === 1 ? olay : "", seslendirme: "Savaşçılar gölgeden hızla geri çekildi!", prompt: `${prompt}. The torch flame bends in the hot wind behind him. Medium wide shot, 35mm lens.`, yer: "", ara: "" })) }).sahneler[1].prompt; };
  assert.match(orta("The second warrior heaves the boulder upward, his face flushed"), /\. He and the second warrior heave the boulder upward, his face flushed/);
  for (const [is, olay] of [["The second warrior heaves the boulder upward, his face flushed", "Savaşçılardan biri kayayı omuzlar."], ["The second warrior heaves the boulder upward, his face flushed", "Genç savaşçı kayayı omuzlar."], ["The second warrior pulls him away from the shadow", undefined], ["The second warrior heaves the boulder upward. He holds the rope beside him", undefined], ["The second warrior stares at the shadow", undefined]]) assert.match(orta(is, olay), /\. The second warrior (?:heaves|pulls|stares)/, `${is} | ${olay}`);
  const TEK = 'iki savaşçı yalnız bir sahnede birlikte; bu sahnede de "the second warrior" kahramanla aynı işi yan yana yapsın';
  assert.deepEqual(a.nerede[TEK], [{ no: 1, soz: "" }]);
  assert.ok(!p([isler[0].replace("The first warrior tightens", "He and the second warrior tighten"), ...isler.slice(1)]).kusurlar.includes(TEK));
  // Anne tilkinin yanındaki "the first cub" kendi tarifi olan yavrudur; tek kahramanlı filmde "the first warrior" başka biri olabilir.
  const TILKI = "A slender red fox with thick orange fur, a white chest, amber eyes and a long bushy tail, standing on four sturdy paws with dark pads";
  const yavru = p(["The fox runs along the riverbank through the smoke", "The fox carries the first cub by its scruff across the stones", "The fox stands on the bank as the second cub trots toward her"], { karakter: TILKI, ikinci: { ad: "the first cub", tarif: "a small fox kit with pale orange fur, tiny ears and a white tail tip" }, ucuncu: { ad: "the second cub", tarif: "a tiny fox kit with dark russet fur, black eyes and one torn ear" } }, "Anne tilki iki yavrusunu yangından kurtarır", "anne tilki");
  assert.match(yavru.sahneler[1].prompt, /carries the first cub by its scruff/);
  assert.match(p(isler, {}, "Yaşlı kral savaşçılarını sınar", "yaşlı kral").sahneler[0].prompt, /The first warrior tightens/);
});

test("sahnelerin adıyla andığı iş kahramanın tarifine yazılır, sahne zamirle başlar; kovalayan bekçi kahraman sayılmaz", () => {
  const ADAM = "A man in his late 60s, weathered skin with deep wrinkles, silver-grey stubble, stout build, amber eyes, wearing a coarse ochre linen tunic, dark brown wool trousers and worn leather sandals";
  const COCUK = { ad: "the boy", tarif: "a 10-year-old boy, messy dark hair, tan skin, wearing a light grey cotton tunic and short brown breeches" };
  const yaz = (isler, ek = {}) => olc(paket(isler, { karakter: ADAM, ikinci: COCUK, ucuncu: null, dunya: "Interior of a busy Roman market hall with stone pillars and terracotta floors, a wooden stall stands on the right, soft daylight", ...ek }), "Yaşlı fırıncı hamuru yere düşürmemek için çabalar");
  const FIRINCI = ["The baker hauls the heavy dough from the stall, shoulders straining as the baker groans", "The baker stumbles while the boy lunges toward the baker's side, arm stretching", "The baker and the boy pull the flour sack against the stall, backs bending"];
  const a = yaz(FIRINCI);
  assert.ok(a.sahneler.every((x) => x.prompt.startsWith("A man in his late 60s, a baker, weathered skin")), a.sahneler[0].prompt.slice(0, 90));
  assert.match(a.sahneler[0].prompt, /He hauls the heavy dough from the stall, shoulders straining as he groans/);
  assert.match(a.sahneler[1].prompt, /He stumbles while the boy lunges toward the baker's side/);
  assert.match(a.sahneler[2].prompt, /He and the boy pull the flour sack/);
  // Çocuk çırak da böyledir (118. deneme); "Shin-deep in the stream, the apprentice places ..." cümlesinde özne yine odur.
  const CIRAK = { karakter: "A 10-year-old boy, small and lean, tan skin, hazel eyes, messy short brown hair, wearing a coarse ochre linen tunic, dark brown cotton trousers and worn leather sandals", ikinci: { ad: "the neighbor man", tarif: "a sturdy man in his forties, short dark hair, wearing a charcoal wool vest and tan linen trousers" } };
  const c = yaz(["Bent over the stall, the apprentice lifts the heavy dough, arms trembling", "The apprentice stumbles against the pillar, boots sliding", "The neighbor man helps the apprentice set the flour sack down"], CIRAK).sahneler.map((x) => x.prompt);
  assert.ok(c.every((x) => x.startsWith("A 10-year-old boy, an apprentice, small and lean")), c[0].slice(0, 90));
  assert.match(c[0], /Bent over the stall, he lifts the heavy dough/);
  assert.match(c[1], /He stumbles against the pillar/);
  assert.match(c[2], /The neighbor man helps the apprentice/);
  const degismez = (isler, ek) => assert.doesNotMatch(yaz(isler, ek).sahneler[0].prompt, /late 60s, an? \w+,/);
  degismez(["He runs through the hall, arms pumping", "The guard leaps over the stall, boots sliding", "The guard falls against the pillar, arms flailing"]);
  degismez(["The guard chases him through the hall, boots pounding", "The guard leaps over the stall, boots sliding", "The guard falls against the pillar, arms flailing"]);
  degismez(FIRINCI, { ikinci: { ad: "the baker", tarif: "an old man with a white apron, a bald head and a grey moustache, black trousers" } });
  degismez([FIRINCI[0], "The dough slides off the stall as the boy catches it", "The boy pulls the flour sack against the stall, back bending"]);
});

test("yan kişinin adı tarifindeki cinse uyar, 'ten years' yaş olur, iri ve eski sözü aynı koridoru başka yer yapmaz", () => {
  const OGLAN = "A boy in his ten years, lean build, hazel eyes, messy chestnut hair, wearing a long teal linen tunic, dark brown canvas trousers and tan leather sandals";
  const KIZ = { ad: "the second boy", tarif: "a seven-year-old girl, blonde braided hair, blue eyes, a pale yellow cotton dress with a simple white collar" };
  const YAVRU = { ad: "the dog", tarif: "a small golden retriever puppy with soft cream fur, a black nose and a wagging tail" };
  const KORIDOR = "Interior of an ancient stone corridor, dusty limestone floors, weathered sandstone pillars. The sealed chest lies on the left, the iron gate stands on the right. Pale blue daylight filters through high cracks";
  const isler = ["He and the second boy run toward the iron gate, arms pumping", "He and the second boy strain against the iron gate, shoulders heaving", "He pushes the bone toy under the gate, the second boy watching, the dog barking"];
  const yaz = ({ yer = "Inside the massive stone corridor", ikinci = KIZ, karakter = OGLAN, dunya = KORIDOR } = {}) => { const p = paket(isler, { karakter, ikinci, ucuncu: YAVRU, dunya }); return olc({ ...p, kurgu: { ...p.kurgu, kahraman: "iki çocuk ve köpekleri" }, sahneler: p.sahneler.map((x, i) => ({ ...x, yer: i ? yer : "" })) }, "İki çocuk ve köpekleri demir kapıyı omuzlarıyla iter"); };
  const a = yaz();
  assert.ok(a.sahneler.every((x) => /^A 10-year-old boy, lean build/.test(x.prompt)), a.sahneler[0].prompt.slice(0, 60));
  assert.deepEqual(yanlari(a), ["girl", "girl", "girl"]);
  assert.match(a.sahneler[1].prompt, /He and the girl strain against the iron gate/);
  assert.ok(a.sahneler.every((x) => !/second boy/.test(x.prompt) && /the iron gate stands on the right/.test(x.prompt)));
  // Kahraman da kızsa ad "the second girl" kalır; tarifi adına uyan kişiye dokunulmaz.
  assert.equal(yanlari(yaz({ karakter: OGLAN.replace("A boy in his", "A girl in her") }))[0], "second girl");
  assert.equal(yanlari(yaz({ ikinci: { ...KIZ, tarif: KIZ.tarif.replace("girl", "boy") } }))[0], "second boy");
  // Başka adlı oda ya da dar koridorun yanındaki iri koridor ayrı yerdir.
  assert.doesNotMatch(yaz({ yer: "Inside the massive wine cellar" }).sahneler[1].prompt, /gate stands on the right/);
  assert.doesNotMatch(yaz({ dunya: KORIDOR.replace("an ancient stone corridor", "a narrow stone corridor") }).sahneler[1].prompt, /gate stands on the right/);
});

test("kahramanın yanına çöktüğü hayvan ara sahneden düşmez, 'iki mahzun avcı' çift sayılır, tüfek adam boyunda çizilmez", () => {
  const AVCI = "A man in his late 40s, sturdy build, deep brown eyes, short grey hair, wearing a long dark brown canvas coat, charcoal grey wool trousers and worn brown leather boots";
  const IKINCI = { ad: "the second hunter", tarif: "a younger man in his 20s, lean build, blonde hair, wearing a navy blue linen shirt and tan trousers" };
  const TILKI = { ad: "the fox", tarif: "a small wild fox with thick orange fur, a white-tipped bushy tail and black-tipped ears" };
  const isler = ["The first hunter runs across the cobblestones, arms pumping. The fox darts between the walls", "The first hunter reaches the passage, dropping the rusty rifles. He kneels beside the trapped animal. The fox struggles against a thin wire. The second hunter approaches from the right", "The first hunter pulls the fox toward the light while the second hunter holds the wire"];
  const film = (x = isler, kahraman = "iki mahzun avcı ve tilki") => { const y = paket(x, { karakter: AVCI, ikinci: IKINCI, ucuncu: TILKI, nesne: { ad: "the rusty rifles", tarif: "Two long, heavy iron rifles with rusted barrels and scratched wooden stocks, man-high" }, dunya: "A historical city square with uneven cobblestone pavement, a narrow stone passage lies on the left, limestone walls stand on the right, clear midday light" }); return olc({ ...y, kurgu: { ...y.kurgu, kahraman } }, "İki mahzun avcı tele takılan tilkiyi dar geçitten kurtarır"); };
  const a = film();
  assert.deepEqual(yanlari(a).slice(0, 2), ["fox", "fox"]);
  assert.match(a.sahneler[0].prompt, /\. He runs across the cobblestones/);
  assert.match(a.sahneler[1].prompt, /He kneels beside the trapped fox\. The fox struggles against a thin wire/);
  assert.match(a.sahneler[1].prompt, /Key object: the rusty rifles, two long, heavy iron rifles with rusted barrels and scratched wooden stocks, arm-long\./);
  assert.match(a.sahneler[2].prompt, /fox.*second hunter/s);
  // Hayvanı kahramanın cümlesi anmıyorsa ara sahnede yine az görünen kalır.
  assert.equal(yanlari(film([isler[0], isler[1].replace("the trapped animal", "the stone wall"), isler[2]]))[1], "second hunter");
  // Tilki o sahneden çıkınca bakılan "turuncu şey" de çıkar; tilki duruyorsa söz kalır.
  const bakis = "He and the second hunter run across the cobblestones, eyes fixed on the fleeing orange shape";
  assert.match(film([`${bakis}. The fox darts ahead`, isler[1], isler[2]]).sahneler[0].prompt, /run across the cobblestones, eyes fixed straight ahead\./);
  assert.match(film([`${isler[0]}. His eyes stay fixed on the fleeing orange shape`, isler[1], isler[2]]).sahneler[0].prompt, /fixed on the fleeing orange shape/);
  // Tilki çıkarken ağzındaki ana nesne kalır, tasmasına bakan göz ileriye döner.
  const agzinda = `${bakis.replace(/, eyes.*/, "")}, boots skidding. His eyes dart toward the rusty rifles held firmly in the fox's mouth. Dust rises from the dry ground`, tasma = "He clings to the stone edge, arms trembling. His eyes are wide and fixed on the fox's leather collar. The second hunter grips his shoulder tightly. The fox bristles against the cold stone";
  const top = [film([agzinda, isler[1], isler[2]]).sahneler[0].prompt, film([isler[0], tasma, isler[2]]).sahneler[1].prompt];
  assert.match(top[0], /His eyes dart toward the rusty rifles\./);
  assert.match(top[1], /His eyes are wide and fixed straight ahead\./);
  assert.ok(!/fox/.test(top[0] + top[1]), top[0] + top[1]);
  // Olay ikisini anlatıyorsa finali tek kişi yapmaz; söz birini ayırıyorsa ya da film çift filmi değilse dokunulmaz.
  const son = (olay, prompt = "He pulls the fox upward onto the stable stone ground, shoulders heaving", kahraman = "iki mahzun avcı ve tilki") => {
    const y = paket([`${bakis}`, tasma, prompt], { karakter: AVCI, ikinci: IKINCI, ucuncu: TILKI });
    return olc({ ...y, kurgu: { ...y.kurgu, kahraman }, sahneler: y.sahneler.map((x, i) => (i === 2 ? { ...x, olay } : x)) }, "İki mahzun avcı tele takılan tilkiyi dar geçitten kurtarır").sahneler[2].prompt;
  };
  const finali = son("Adamlar tilkiyi güvenle yukarı çeker.");
  assert.match(finali, /\. He and the second hunter pull the fox upward onto the stable stone ground/);
  assert.ok(finali.includes("the second hunter, a younger man in his 20s") && finali.includes("Third character: the fox, "), finali);
  assert.match(son("Adamlar tilkiyi kucaklar.", "He pulls the fox close on the stone floor, one arm around the shivering animal"), /He and the second hunter kneel on the stone floor, pulling the fox close, their arms around the shivering animal/);
  for (const x of [son("Avcılardan biri tilkiyi yukarı çeker."), son("Avcı tilkiyi yukarı çeker."), son("Adamlar tilkiyi yukarı çeker.", undefined, "yaşlı avcı ve tilki"), son("Adamlar tilkiyi yukarı çeker.", "He pulls the fox upward with his brother, alone on the ledge"), son("Adamlar atkılarıyla tilkiyi örter.", "He pulls the yellow scarf from his neck, covering the fox"), son("Adamlar tilkiyi kucaklar.", "He lifts the fox against his chest, eyes glistening")]) assert.ok(!/He and the second hunter pull/.test(x), x);
  for (const kim of ["yaşlı avcı", "iki av tüfeği"]) assert.match(film(isler, kim).sahneler[0].prompt, /(?:The first hunter|He) runs/, kim);
});

test("gerçek olayın görünüşü yalnız görüntü yazarına gider, hikâye beş bilgiyle kalır", () => {
  const konu = "Kimsenin güvenmediği ilk otomobili kocasından habersiz alan kadın, tamircisiz ve benzincisiz yollarda uzun bir yolculuğa çıkıyor.", ayar = { sahne: 3, sure: 15, yayin: "short" };
  assert.doesNotMatch(hikayeIstegi(konu, TARZLAR.tarih, ayar), /tel ispitli/);
  assert.match(goruntuIstegi(konu, { kurgu: {}, sahneler: Array(3).fill({ olay: "Kadın yola çıkar.", seslendirme: "Yol çok uzundu!" }) }, TARZLAR.tarih, ayar), /tel ispitli/);
});

test("kahramanı hayvan olan gerçek olayda başrol hayvanındır, film onu yapan insanlara kaymaz (182. deneme)", () => {
  const ayar = { sahne: 3, sure: 15, yayin: "short" }, KOYUN = GERCEK_OLAYLAR.find((g) => g.ad === "Balondaki koyun").konu, BENZ = GERCEK_OLAYLAR.find((g) => g.ad === "Bertha Benz").konu;
  const hikaye = { kurgu: { kahraman: "koyun" }, sahneler: ["Koyun sepette başını uzatır.", "Koyun havada aşağı bakar.", "Koyun çimene basar."].map((olay) => ({ olay, seslendirme: "Koyun yukarıdan bakıyordu." })) };
  assert.match(hikayeIstegi(KOYUN, TARZLAR.tarih, ayar), /Bu filmin kahramanı: koyun\./);
  assert.match(goruntuIstegi(KOYUN, hikaye, TARZLAR.tarih, ayar), /"karakter" filmin kahramanı olan hayvanın tarifidir, "A \.\.\. sheep/);
  assert.doesNotMatch(hikayeIstegi(BENZ, TARZLAR.tarih, ayar), /Bu filmin kahramanı/);
  const film = (karakter) => paketDogrula(paket(undefined, { karakter, ikinci: null, ucuncu: null, kurgu: hikaye.kurgu, sahneler: hikaye.sahneler.map((x) => ({ ...x, yer: "", ara: "", prompt: `The sheep lifts its head over the rim of the wicker basket and looks down. ${GERISI.replace(/\b[Hh]is\b/g, "its").replace("him", "it")}` })) }), 3, TARZLAR.tarih, KOYUN).kusurlar.join(" ");
  assert.match(film("A man in his late 20s, sturdy build, tan skin, short dark hair, wearing a long cream linen shirt, green wool breeches and worn brown leather boots"), /kahramanı olan hayvanı anlatmıyor/);
  assert.doesNotMatch(film("A white sheep with thick curly cream wool, a narrow black face, amber eyes, thin black legs and a red ribbon tied loosely around its neck"), /kahramanı olan hayvanı anlatmıyor/);
});

test("kutsal kişinin ya da Atatürk'ün konusunda yazardan onu kahraman yapması istenmez", () => {
  const ayar = { sahne: 3, sure: 15, yayin: "short" };
  for (const konu of ["Hz. Musa denizi yarıyor", "Atatürk'ü bekleyen çocuk"]) {
    const x = hikayeIstegi(konu, TARZLAR.duygu, ayar);
    assert.match(x, /"kahraman": olaya tanık olan kişi ya da hayvan/); assert.match(x, /yazılan olay aynen kalır/); assert.doesNotMatch(x, /başkasıyla değiştirme/);
  }
  assert.match(hikayeIstegi("Yaşlı balıkçı ağını onarıyor", TARZLAR.duygu, ayar), /"kahraman": konudaki kahraman ve/);
});

test("sırtta taşınan köpek, torun yanlarında yürüdü diye sahneden çıkmaz (246. deneme)", () => {
  const film = (kopek) => paketDogrula(paket(undefined, { dunya: "The steep stone street of an old town, paved with grey cobblestones, old stone houses on the right under a pale overcast sky", kurgu: {}, sahneler: [
    { olay: "Balıkçı sırtındaki köpeği dik yokuşta taşır.", seslendirme: "Balıkçı ağır bir yükle yokuşu çıkıyordu!", prompt: "He climbs the steep street with the dog across his shoulders. " + GERISI.replace(/Spray.*?sea\. /, "") },
    { olay: "Torunu yanında yürür.", seslendirme: "Torunu ona destek oluyordu, yük neden ağırdı?", prompt: `He climbs the steep stones, while the granddaughter walks by his side. ${kopek} ${GERISI.replace(/Spray.*?sea\. /, "")}` },
    { olay: "Balıkçı köpeği torununun kucağına bırakır.", seslendirme: "Çünkü köpeğin ayağı yolda incinmişti!", prompt: "He lowers the dog into the granddaughter's arms. " + GERISI.replace(/Spray.*?sea\. /, "") }].map((x) => ({ yer: "", ara: "", ...x })) }), 3, TARZLAR.macera, "Yaşlı balıkçı ayağı incinen köpeğini sırtında taşır").sahneler[1].prompt;
  for (const k of ["The heavy weight of the dog shifts against his shoulders.", ""]) { const x = film(k); assert.match(x, /The dog lies across his shoulders, behind the neck/); assert.match(x, /Third character: the dog, a large shaggy brown sheepdog/); assert.match(x, /Second character: the granddaughter/); }
  assert.doesNotMatch(film("").replace(/a (?:close-up|waist-up)/gi, ""), /The dog lies across[^]*close-up/i);
});

test("konu üçünü birlikte söylüyorsa ilk sahnedeki üçlü kusur sayılmaz, ara sahnedeki sayılır; istek de ilk ve son sahneyi üçlü ister (1 Ocak 15:00 videosu, 49. paket)", () => {
  const ikisi = "He kneels on the quay and holds the dog while the granddaughter leans against his shoulder, arms shaking", UCLU = "Yaşlı balıkçı, torunu ve köpeğiyle fırtınada sandalı kıyıya çeker";
  const nerede = (konu, ...x) => (olc(paket(x), konu).nerede[IKI_YAN] || []).map((y) => y.no);
  assert.deepEqual(nerede(UCLU, ikisi, ILK[1], ILK[2], ILK[3]), []);
  assert.deepEqual(nerede(KONU, ikisi, ILK[1], ILK[2], ILK[3]), [1]);
  assert.deepEqual(nerede(UCLU, ikisi, ILK[1], ikisi, ILK[3]), [3]);
});

test("fırıncının kızının babası ikinci kişidir: kız kahraman adından, baba gündelik adından tanınır (49. paket)", () => {
  const KIZI = "A baker's daughter of ten, two braids, freckled face, wearing a yellow wool dress, white apron and brown leather shoes";
  const kusurlu = (karakter, ilk) => olc(paket([ilk, "She stirs the dough with both hands", "She carries the tray to the window", "She sets the bread on the sill"].map((x) => (/^A man/.test(karakter) ? x.replace(/^She/, "He") : x)), { karakter, ikinci: null, ucuncu: null }), "Fırıncının kızı ilk ekmeğini pişirir").kusurlar.includes(TARIFSIZ_KISI);
  for (const x of ["Her dad lifts the heavy tray beside her", "She waits. He lifts the heavy tray above her head", "The big man lifts the heavy tray beside her"]) assert.ok(kusurlu(KIZI, x), x);
  for (const x of ["She lifts the heavy tray", "The girl lifts the heavy tray", "She dusts the photo of her dad"]) assert.ok(!kusurlu(KIZI, x), x);
  assert.ok(!kusurlu("A man in his forties, tall, short brown hair, wearing a grey coat, black trousers and brown leather boots, holding his daughter's photo", "He lifts the heavy tray"));
});

test("yan kişinin tarifi birkaç sözcük uzun diye ceketi ya da bütün giysisi düşmez; giysisiz uzun tarif yine kısalır (49. paket)", () => {
  const torun = (tarif) => olc(paket(ILK, { ikinci: { ad: "the granddaughter", tarif } })).sahneler[1].prompt.match(/Second character: the granddaughter, [^.]+\./)[0];
  const A = "a woman in her late thirties with a black ponytail and a wind-burned face, wearing a yellow rescue jacket, black trousers and grey climbing boots";
  assert.equal(torun(A), `Second character: the granddaughter, ${A}.`);
  const B = "a girl of seven with two long black braids, a round freckled face, pale green eyes and a bandage around her left hand, wearing a white cotton shirt and brown wool trousers";
  assert.match(torun(B), /wearing a white cotton shirt and brown wool trousers\.$/);
  const C = "a girl of seven with two long black braids, a round freckled face with a small nose, an upright posture with calm hands, a gentle voice, a quiet way of walking and a shy smile";
  assert.ok(torun(C).split(/\s+/).length < 30, torun(C));
});

test("çekimin 'both of them whole in the frame' sözü henüz gelmemiş üçüncü kişiyi sahneye çağırmaz; olayın 'both of them' sözü çağırır (57. paket)", () => {
  const { ucuncu } = yanKisiler(paket(), BALIKCI, ILK);
  for (const c of ["Medium wide shot, eye-level, gentle push-in, both of them whole in the frame", "Medium wide shot from the side, eye-level, both of them in the frame", "Wide shot, both of them fully visible in the frame"]) assert.equal(ucuncu.geciyor(`${ILK[1]}. ${c}.`), false, c);
  for (const c of ["He hugs both of them", "He pulls them both close", "He looks at both of them in the doorway"]) assert.equal(ucuncu.geciyor(`He climbs onto the quay. ${c}.`), true, c);
});

test("yan hayvan türüyle anılınca da odur: frigatebird, the bird, the black bird, the seabird (denetim notu)", () => {
  const KUS = { ad: "frigatebird", tarif: "a large black seabird with long pointed wings, a forked tail and a hooked grey beak" };
  const ilk = ["He holds the granddaughter's hand under the mast", "He opens the cage and the black bird climbs into the dark", "He looks up as the seabird circles above the mast", "He lifts the granddaughter onto the quay with both arms"];
  const y = yanKisiler({ ikinci: TORUN, ucuncu: KUS }, BALIKCI, ilk);
  assert.deepEqual(ilk.map((x) => [y.ikinci.geciyor(x), y.ucuncu.geciyor(x)]), [[true, false], [false, true], [false, true], [true, false]]);
  const tek = yanKisiler({ ikinci: KUS }, BALIKCI, ilk).ikinci;
  assert.ok(tek.geciyor("The bird rattles its cage."));
  // Arka plandaki başka kuş, kafes, oyuncak ve kuş sürüsü o değildir.
  for (const x of ["A bird flies across the sky.", "He hangs the bird cage on a hook.", "He holds the wooden bird.", "The birds scatter from the roof."]) assert.ok(!tek.geciyor(x), x);
  // "swallow" fiil de olur: kuş olduğu sıfatından anlaşılır (denetim, 111. tur)
  const kirlangic = yanKisiler({ ikinci: { ad: "the swallow", tarif: "a small dark blue swallow with a forked tail" } }, BALIKCI, []).ikinci;
  assert.ok(kirlangic.geciyor("The bird carries mud to the beam.") && !kirlangic.geciyor("He swallows hard."));
  const elci = yanKisiler({ ikinci: { ad: "envoy", tarif: "an Egyptian envoy in his forties, shaved head, wearing a white linen robe and a wide gold collar" } }, BALIKCI, []).ikinci;
  for (const x of ["The Egyptian enters and takes the tablet.", "He hands the tablet to the Egyptian."]) assert.ok(elci.geciyor(x), x);
  for (const x of ["The Egyptian statues stand in a row.", "He studies the Egyptian tablet."]) assert.ok(!elci.geciyor(x), x);
  // Öteki kişi de kuşsa "the bird" ikisinden hangisi belli değildir.
  const iki = yanKisiler({ ikinci: { ad: "the crow", tarif: "a small black crow with glossy feathers, a bent left wing and bright black eyes" }, ucuncu: KUS }, BALIKCI, []);
  assert.ok(!iki.ikinci.geciyor("The bird lands on the rail.") && !iki.ucuncu.geciyor("The bird lands on the rail."));
});

test("85. paket: cinsiyle ya da türüyle anılan yan hayvanın tarifi sahneye girer; kürk, başka hayvan, insan ve ağaç o değildir (denetim, 2 Ocak)", () => {
  const H = "A woman in her 30s, slender build, olive skin, wearing a long cream linen blouse and a green wool skirt";
  const metin = (ad, tarif, soz) => olc(paket(["She waits by the gate", soz, "She looks at the sea", "She walks home"], { karakter: H, ikinci: { ad, tarif } })).sahneler[1].prompt;
  for (const [ad, tarif, soz, kunye] of [
    ["the dog", "a large gray wolfhound with amber eyes", "The wolfhound bounds ahead", "a large gray wolfhound dog with amber eyes"], ["the horse", "a chestnut gelding with a white blaze", "The gelding rears", "a chestnut gelding horse with a white blaze"],
    ["the monkey", "a small capuchin with a white face", "The capuchin grabs the key", "a small capuchin monkey with a white face"], ["the goat", "a white kid with tiny horns", "The kid leaps onto the rock", "a white kid goat with tiny horns"],
    ["the companion", "a small red fox with a white chest and bright eyes", "The fox darts past her", "a small red fox with"], ["the animal", "a young brown bear cub with round ears and dark eyes", "The bear cub growls", "a young brown bear cub"],
    ["the big cat", "a spotted snow leopard with pale green eyes", "The leopard crouches", "a spotted snow leopard with"], ["the horse", "a tall black Friesian with a long wavy mane", "The Friesian rears", "a tall black Friesian horse with"], ["the ox", "a massive black yak with long curved horns", "The yak snorts", "a massive black yak"],
  ]) assert.ok(metin(ad, tarif, soz).includes(`Second character: ${ad}, ${kunye}`), `${ad}: ${metin(ad, tarif, soz)}`);
  for (const [ad, tarif, soz] of [["the companion", "a small red fox with a white chest and bright eyes", "The fox fur collar warms her neck"], ["the horse", "a chestnut gelding with a white blaze", "The chestnut falls from the tree"], ["the dog", "a large gray wolfhound with amber eyes", "She opens the window"]]) assert.ok(!metin(ad, tarif, soz).includes("Second character"), soz);
  // Türü zaten yazılı hayvan, giyinik insan ve eşya ikinci kez adlandırılmaz.
  for (const [ad, tarif, soz] of [["the cub", "a tiny, fluffy white polar bear cub with soft, pale fur", "The cub sleeps beside her"], ["the dog", "a small brown dog with one white ear", "The dog runs beside her"]]) assert.ok(metin(ad, tarif, soz).includes(`Second character: ${ad}, ${tarif}`), metin(ad, tarif, soz));
});

test("adıyla anılmayan yan kişi de tanınır: zamiri, çoğulu, sıfatı ve giysisiyle; tarifi filmin hiçbir sahnesinden düşmez (denetimin 121 ve 122. turu)", () => {
  const CAYCI = "A tea picker, about sixty-two, sun-browned wrinkled face, wearing a flowered headscarf and a purple cardigan";
  const MAGARA = "A cave explorer, about thirty-four, short brown hair, wearing a red climbing helmet and a grey overall";
  const USTA = "A Roman mosaic layer, about thirty-nine, short curly dark hair, wearing a beige tunic and leather sandals";
  const FOTO = "A wedding photographer, about thirty-two, short platinum hair, red glasses, wearing a black blazer and grey trousers";
  const KOPRU = "An Inca bridge builder, about forty, long black hair, wearing a red and yellow woven tunic and grass sandals";
  const torun = { ad: "grandson", tarif: "a boy of about fifteen, lanky, black hair, wearing a black hoodie, blue jeans and white sneakers" };
  const mahsur = { ad: "trapped man", tarif: "a stocky man of about fifty, grey beard, blue eyes, wearing a torn green jacket, black trousers and one black boot" };
  const senator = { ad: "senator", tarif: "a heavy man of about sixty, bald head, double chin, wearing a white toga and red leather shoes" }, kole = { ad: "slave girl", tarif: "a thin girl of about twelve, tangled brown hair, wearing a torn grey tunic, barefoot" };
  const damat = { ad: "groom", tarif: "a tall man of about thirty, neat black hair, clean-shaven, wearing a navy suit and brown shoes" }, nine = { ad: "grandmother", tarif: "a tiny woman of about eighty-five, silver curls, wrinkled face, wearing a lilac dress and white shoes" };
  const kardes = { ad: "brother", tarif: "a younger man of about twenty-five, short black hair, a scar across his nose, wearing a brown woven tunic and grass sandals" }, lama = { ad: "llama", tarif: "a white llama with brown ears, a red tassel on each ear, a pack of rope on its back" };
  const bak = (karakter, [ikinci, ucuncu], sahneler) => { const y = yanKisiler({ ikinci, ucuncu }, karakter, Object.keys(sahneler)); for (const [x, beklenen] of Object.entries(sahneler)) assert.equal(`${y.ikinci.geciyor(x) ? "2" : ""}${y.ucuncu?.geciyor(x) ? "3" : ""}`, beklenen, x); };
  bak(CAYCI, [torun], {
    "Her hands snip the leaves. The teenager leans against the hut.": "2", "The basket tumbles downhill. He sprints after the basket and throws himself on it.": "2", "She ties her apron around his waist, chuckling.": "2",
    "The teen shrugs.": "2", "The youngster shrugs.": "2", "The lad runs.": "2", "The youth runs.": "2", "She hands him the basket.": "2", "They sit side by side on the wall.": "2", "She laughs and he shrugs.": "2",
    // Onun orada olmadığı sahneler
    "She fills the basket with leaves.": "", "She reads his letter under the lamp.": "", "The dog wags his tail.": "", "An old vendor lifts his cap.": "", "She holds a photo of him, his smile faded.": "", "She waits for him at the gate.": "",
    "She remembers a song from her youth.": "", "The villagers clap. They laugh.": "", "Two women cross the road.": "", "His jacket hangs on the nail.": "", "The child shoe lies on the step.": "", "The waves rise, they crash on the rocks.": "",
  });
  bak(MAGARA, [mahsur], {
    "The trapped man's boot is stuck fast. He cuts the laces.": "2", "Both men collapse at the foot of the ladder.": "2", "The two men sit down.": "2", "The bearded one raises his foot.": "2", "The older man lifts his head.": "2", "The two of them climb toward the light.": "2",
    "The trapped man's jacket lies on the rock.": "", "He tightens the rope around his waist.": "", "The men on the surface pull the cable.": "", "The red one falls from the shelf.": "",
  });
  bak(USTA, [senator, kole], { "The girl sets the tile. The senator's anger drains away; he kneels beside them.": "23", "The senator's smile fades.": "2", "The senator's toga brushes the wet floor.": "2", "The senator's letter lies on the table.": "", "The bald man points at the floor.": "2" });
  bak(FOTO, [damat, nine], { "The groom laughs. She lowers the camera.": "2", "The old lady and the young man dance alone under the bulbs.": "23", "The young man dances.": "2", "The old lady dances.": "3", "The elderly woman smiles at the young man.": "23", "She checks the lens with a soft cloth.": "" });
  bak(KOPRU, [kardes, lama], { "The brothers lie on their backs. The llama spits.": "23", "The two brothers hug.": "2", "The younger one wraps the rope around the post.": "2", "The younger brother wraps the rope.": "2", "He twists the grass between his palms.": "" });
  bak(KOPRU, [kardes], { "The brothers lie on their backs.": "2", "The younger one wraps the rope.": "2", "The younger man ties the knot.": "2", "The older one holds the post.": "" });
  // Yaşı ikiyle biten kahraman iki kişi değildir; "two braids" da öyle.
  assert.deepEqual([yasAraligi(FOTO), yasAraligi("a boy, about eight, with freckles"), yasAraligi("A woman, 45, with grey hair"), yasAraligi("a girl with two braids, three freckles on her nose")], [[32, 32], [8, 8], [45, 45], null]);
  // Hiçbir sahnede anılmayan kişi: kayanın ardından uzanan el onundur; fotoğraftaki rahmetli eş hiçbir sahneye konmaz.
  const el = ["A pale hand waves weakly from behind the broken rock.", "He crawls through the narrow gap.", "He climbs the ladder toward the light."];
  const gizli = yanKisiler({ ikinci: mahsur }, MAGARA, el).ikinci, rahmetli = yanKisiler({ ikinci: { ad: "late wife", tarif: "a woman with soft wavy chestnut hair and a gentle smile, seen only in a small faded photograph" } }, MAGARA, el).ikinci;
  assert.deepEqual(el.map((x) => gizli.geciyor(x)), [true, false, false]);
  assert.ok(!el.some((x) => rahmetli.geciyor(x)));
});

test("filmdeki tek yan hayvan 'the animal' ve 'its tail' ile, tek yan insan 'his companion' ve 'the other man' ile tanınır (64. paket)", () => {
  const USTA = "A carpenter, about forty-five, short grey hair, wearing a brown leather apron and a white linen shirt";
  const kopek = { ad: "dog", tarif: "a large brown sheepdog with floppy ears, a white chest and a worn green collar" }, musteri = { ad: "customer", tarif: "a tall man of about sixty, bald head, grey moustache, wearing a black wool coat and polished shoes" }, kizi = { ad: "daughter", tarif: "a girl of about nine, two brown braids, freckled face, wearing a yellow dress and white sandals" };
  const bak = ([ikinci, ucuncu], sahneler) => { const y = yanKisiler({ ikinci, ucuncu }, USTA, Object.keys(sahneler)); for (const [x, beklenen] of Object.entries(sahneler)) assert.equal(`${y.ikinci.geciyor(x) ? "2" : ""}${y.ucuncu?.geciyor(x) ? "3" : ""}`, beklenen, x); };
  bak([kopek], { "The animal limps toward him.": "2", "Its tail sweeps the dust.": "2", "The creature lifts its head and sniffs his hand.": "2", "A crow lands on the sill. Its wings fold.": "", "He carves the wooden animal with a small knife.": "", "He sharpens the blade, its edge flashing.": "", "He hammers a nail. It bends.": "" });
  bak([musteri], { "The stranger nods and sets down the chair.": "2", "The other man kneels by the crate.": "2", "His companion lifts the lamp.": "2", "He nods.": "", "The visitor's letter lies on the bench.": "", "The villagers greet their friends. The stranger passes.": "" });
  bak([kizi], { "The stranger nods and sets down the chair.": "", "The other man kneels by the crate.": "", "Her braids swing as she laughs.": "2", "He lifts her onto the bench.": "2", "He carves her name into the wood.": "", "He remembers her laugh.": "" });
  // "She hugs" ile başlayan sahne marangozun değil kızınındır: kahramanın cinsi filmin "his" sözünden okunur.
  bak([kizi, kopek], { "The animal limps toward him.": "3", "She hugs the animal.": "23", "Its tail sweeps the dust.": "3", "She lifts the hammer.": "2", "His friend waves from the road.": "2" });
});

test("'a small mother cat' tarifi eksik bir anne sayılmaz, 'the mother bears' annedir (317. deneme)", () => {
  const kedi = { ad: "the cat", tarif: "a small grey tabby cat with white paws, a striped tail and bright green eyes" };
  const film = (son) => olc({ ...paket([ILK[0], "He lowers the light toward the moss, back bending", son]), ikinci: kedi, ucuncu: null }, "Yaşlı balıkçı kayalıkta bir kedi bulur").kusurlar;
  for (const x of ["A small mother cat steps out of the shadows toward him, tail raised", "The father penguin walks past the cat, wings out"]) assert.ok(![TARIFSIZ_UCUNCU, TARIFSIZ_KISI].some((k) => film(x).includes(k)), x);
  assert.ok([TARIFSIZ_UCUNCU, TARIFSIZ_KISI].some((k) => film("The young mother bears the cat in her arms and walks toward him").includes(k)));
  // 86. deneme: yan kişi "the mother lion" ise "the fur of the mother" onundur; kız kardeş ise hâlâ tarifi yazılmamış biridir.
  const aslan = { ad: "the mother lion", tarif: "a massive adult lioness with a scarred muzzle, thick tawny fur and deep amber eyes" };
  const suru = (son) => olc({ ...paket([ILK[0], "He lowers the light toward the moss, back bending", son]), ikinci: aslan, ucuncu: null }, "Yaşlı balıkçı kayalıkta bir aslan görür").kusurlar;
  assert.ok(!suru("The mother lion steps out of the shadows toward him, the light catching the thick fur of the mother").includes(TARIFSIZ_UCUNCU));
  assert.ok(suru("The mother lion steps out of the shadows toward him, the sister walking behind her").includes(TARIFSIZ_UCUNCU));
});

test("kahramanın cinsi ara tanımından, sakalından ve kendi adının öznesinden okunur; yan kişi işinin eş adıyla ve saç rengiyle tanınır (denetimin 308 filmi)", () => {
  const bak = (karakter, [ikinci, ucuncu], sahneler) => { const y = yanKisiler({ ikinci, ucuncu }, karakter, Object.keys(sahneler)); for (const [x, beklenen] of Object.entries(sahneler)) assert.equal(`${y.ikinci.geciyor(x) ? "2" : ""}${y.ucuncu?.geciyor(x) ? "3" : ""}`, beklenen, x); };
  const savasci = { ad: "warrior", tarif: "a tall man of about forty, long black topknot, scarred cheek, wearing dark red lacquered armor" }, kesis = { ad: "monk", tarif: "a thin man of about thirty, shaved head, wearing a black robe and rope belt" };
  const kiz = { ad: "girl", tarif: "a girl of about eight, two black braids, wearing a yellow dress and sandals" }, kralice = { ad: "empress", tarif: "a tall woman of about thirty, black hair under a gold crown, wearing a purple silk robe" };
  const yegen = { ad: "niece", tarif: "a girl of about sixteen, long red braid, freckled face, wearing a yellow raincoat" }, kaptan = { ad: "captain", tarif: "a stocky man of about fifty, bald head, wearing a black wool coat and white cap" };
  bak("A Japanese tea master of seventy-eight, a tiny woman with a white bun, wearing a grey kimono and white socks", [savasci], { "The man in armor bows.": "2", "She pours the tea.": "", "The man takes the bowl with both hands.": "2", "The swordsman lowers his head.": "2", "The warrior's armor stands in the corner.": "" });
  bak("A Byzantine bell ringer of sixty-six, hunched, half deaf, a grey beard, wearing a brown wool robe", [kesis, kiz], { "The churchman holds the ladder.": "2", "The ringer pulls the rope with his whole weight.": "", "The girl claps.": "3", "She covers her ears.": "3", "The priest nods.": "2", "The priest's letter lies on the step.": "" });
  bak("A Byzantine mosaic master of sixty-eight, nearly blind, white hair, wearing a grey tunic and leather sandals", [kralice], { "The master feels the wall with his fingertips.": "", "The crowned woman guides it.": "2", "He sets the last gold stone.": "", "She smiles.": "2" });
  bak("A lighthouse keeper, about sixty, white beard, wearing a navy sweater and rubber boots", [yegen, kaptan], { "The redhead snatches the matches and runs up.": "2", "The red paint peels from the rail.": "", "The keeper throws the rope.": "", "The blonde waves from the pier.": "" });
  // Eş ad kahramanın kendi işiyse ya da saç rengi ikisinde de varsa söz kimseye yazılmaz.
  bak("A fisherman, about seventy, white beard, wearing a yellow raincoat", [{ ad: "angler", tarif: "a young man of about twenty, short black hair, wearing a green vest and waders" }], { "The fisherman lowers the net.": "", "The angler laughs.": "2" });
  bak("A baker, about thirty, a woman with long red hair, wearing a white apron", [yegen], { "The redhead opens the oven.": "", "The girl carries the tray.": "2" });
});

test("adı hiç anılmayan hayvan uzvuyla, iki kişilik filmde öteki kişi kadrajıyla tanınır; tarifsiz üçüncü kişi ya da başka hayvan varsa kimse eklenmez (denetimin 123-125. turu)", () => {
  const bak = (karakter, [ikinci, ucuncu], sahneler) => { const y = yanKisiler({ ikinci, ucuncu }, karakter, Object.keys(sahneler)); for (const [x, beklenen] of Object.entries(sahneler)) assert.equal(`${y.ikinci.geciyor(x) ? "2" : ""}${y.ucuncu?.geciyor(x) ? "3" : ""}`, beklenen, x); };
  const KAPTAN = "A whaling captain, about fifty, grey beard, wearing a navy wool coat and black boots", BEKCI = "A museum guard, about fifty, grey moustache, wearing a navy uniform and black shoes";
  const kalamar = { ad: "giant squid", tarif: "a giant red squid with two huge yellow eyes, eight thick arms and two long pale tentacles" }, dinozor = { ad: "baby dinosaur", tarif: "a dog-sized green baby dinosaur with round amber eyes and a short tail" };
  const fok = { ad: "seal", tarif: "a young grey seal with huge black eyes, long whiskers and two broad front flippers" }, cocuk = { ad: "boy", tarif: "a boy of about nine, short brown hair, wearing a red jacket, blue jeans and white sneakers" };
  bak(KAPTAN, [kalamar], { "A huge eye opens in the dark water.": "2", "A tentacle curls around the mast.": "2", "The creature sinks.": "2", "He swings the axe.": "", "He keeps an eye on the horizon.": "", "Medium shot at eye level, the captain's eyes wide.": "", "The tail of the rope snaps.": "" });
  bak(BEKCI, [dinozor], { "The little creature sneezes.": "2", "He kneels and offers a biscuit to the tiny visitor.": "2", "He locks the gate.": "", "The visitor's chair stands empty.": "" });
  // Hiç tanınmadıysa kuyruğu ya da gözü yeter; tanındıysa yetmez, "the tail of the kite" onun olmayabilir.
  bak(BEKCI, [dinozor], { "He locks the gate.": "", "A short green tail slips behind the crate.": "2", "He lifts the lamp.": "" });
  // Fok hayvandır: adı anılmayan sahnede insan zamiriyle çağrılmaz, yüzgeciyle tanınır.
  bak(BEKCI, [fok, cocuk], { "The seal rolls onto its back.": "2", "A flipper slaps the wet floor.": "2", "The boy claps.": "3", "He locks the gate.": "" });
  // Kaplumbağa üç sahnede de adıyla anılmıyordu (223. tur): kabuğu, hörgücü, toynağı ve bıyığı da onundur; insanın kabuğu soyması onun değildir.
  const kaplumbaga = { ad: "turtle", tarif: "an old turtle with moss on its shell and a wrinkled neck" };
  bak(BEKCI, [cocuk, kaplumbaga], { "The boy hauls the rope up.": "2", "It comes up with the bucket: a shell, four slow legs, an offended face.": "3", "He laughs and wipes his hands.": "" });
  bak(BEKCI, [cocuk, kaplumbaga], { "The turtle blinks.": "3", "The boy picks up a shell from the sand.": "2" });
  const USTA = "A chess master of seventy, white beard, wearing a brown wool coat and grey trousers", rakip = { ad: "rival", tarif: "a thin man of about forty, black hair, round glasses, wearing a navy suit and a white shirt" };
  bak(USTA, [rakip], { "He makes his move. The other leans forward.": "2", "He moves the knight. Medium wide shot, both of them whole in the frame.": "2", "One hand holds the cup. The other trembles.": "", "He picks one pawn. The other falls.": "", "He stares at the board.": "" });
  bak(USTA, [rakip], { "A waiter brings tea.": "", "He makes his move. The other leans forward.": "", "He moves the knight. Medium wide shot, both of them whole in the frame.": "" });
  // Yabancı son sahnede geliyorsa öncekilerde öteki yine rakiptir (denetimin 148. turu).
  bak(USTA, [rakip], { "He makes his move. The other leans forward.": "2", "He moves the knight. Medium wide shot, both of them whole in the frame.": "2", "A waiter brings tea.": "" });
  // "The groom", "the boy": yetmişlik terzinin yanındaki yirmi altılık damattır (147. tur, tarifi hiçbir sahneye girmiyor, kare terziyi ikiye katlıyordu).
  const TERZI = "An old tailor of seventy-one, short, round glasses, wearing a grey waistcoat and black shoes", damat = { ad: "bridegroom", tarif: "a lanky young man of twenty-six with a big nose, wearing a half-sewn navy suit and socks" };
  bak(TERZI, [damat], { "The groom stands on a stool.": "2", "The boy takes the needle from him.": "2", "He puts out the lamp.": "", "A boy presses his nose to the glass.": "" });
  bak(USTA, [rakip], { "He strokes the horse. Medium wide shot, both of them whole in the frame.": "", "The rival nods.": "2" });
});

test("işinin adında geçen eşya kahramanın kendisi sayılmaz, tarifi filmde kalır: piyano taşıyıcısı, saat onarıcısı (denetimin 125. turu)", () => {
  const tarif = (ad) => `an old black upright ${ad} with a cracked side panel and two brass pedals`;
  const esyasi = (ad, karakter) => olc({ ...paket([0, 1, 2].map((i) => `The ${ad} stands in the middle of the yard. ${ILK[i]}`)), karakter, ikinci: null, ucuncu: null, nesne: { ad, tarif: tarif(ad) } }, "Taşıyıcı ağır yükü tek başına taşır");
  const yaz = (x) => JSON.stringify(x);
  assert.match(yaz(esyasi("piano", "A deaf piano mover, about fifty, thick neck, wearing a grey vest and brown boots")), /Key object: the piano/);
  assert.match(yaz(esyasi("clock", "An old clock repairer, about seventy, round glasses, wearing a black waistcoat")), /Key object: the clock/);
  assert.doesNotMatch(yaz(esyasi("piano", "A small white piano with a cracked lid and four thin wooden legs")), /Key object: the piano/);
});

test("fok, sırtlan, öküz, yılan balığı, mamut gibi hayvanlar da hayvan sayılır; balmumu mühür, inşaat vinci ve hayvanla çalışan kişi sayılmaz", () => {
  for (const x of "seal,hyena,ox,yak,eel,porcupine,skunk,trout,goldfish,clownfish,narwhal,wasp,mosquito,mammoth,unicorn,triceratops,puma,wildcat,ibex,marmot,mongoose,condor,ram,calf,cobra,python,axolotl,starfish,shrimp,seal pup,ox calf".split(",")) assert.ok(hayvanMi(`A small grey ${x} with bright dark eyes`), x);
  assert.ok(hayvanMi("A tall white crane with a black neck and grey wings"));
  for (const x of ["A red wax seal with a crest", "A yellow construction crane with a steel hook", "A fly fisherman with a grey beard", "A crane operator in a yellow helmet", "A cricket player in white", "A swift, agile boy with black hair", "A mammoth ship with three masts", "A puma trainer in a red coat", "A mammoth hunter in furs", "A woman with a mole on her cheek"]) assert.ok(!hayvanMi(x), x);
});

test("üçü birden diyen çekim iki yan kişiyi de getirir; tutulan dizgin hayvanı, hırsız martıyı gösterir; uzun tarifte süs gider, giysi kalır (denetimin 129-131. turu)", () => {
  const bak = (karakter, [ikinci, ucuncu], sahneler) => { const y = yanKisiler({ ikinci, ucuncu }, karakter, Object.keys(sahneler)); for (const [x, beklenen] of Object.entries(sahneler)) assert.equal(`${y.ikinci.geciyor(x) ? "2" : ""}${y.ucuncu?.geciyor(x) ? "3" : ""}`, beklenen, x); return y; };
  const SEF = "A station master named Hikmet, about sixty, grey moustache, wearing a navy uniform and a red cap";
  const cocuk = { ad: "boy", tarif: "a thin boy of about nine, freckles, brown hair, wearing a green sweater and grey shorts" }, nine = { ad: "old woman", tarif: "a small woman of about seventy-five, white bun, wearing a grey coat, a small hat with a feather and white gloves" };
  bak(SEF, [cocuk, nine], { "He waters the daisies.": "", "The boy counts the trains.": "2", "The glass door opens. A small hat with a feather, two white gloves, a suitcase. Medium wide shot, all three of them whole in the frame.": "23", "The three of them sit on the bench.": "23" });
  // Söz her sahnede aynıysa kalıptır; eşya da üç tane olabilir, kalabalıkta üç kişi başkasıdır.
  bak(SEF, [cocuk, nine], { "He waters the daisies. Wide shot, all three of them whole in the frame.": "", "The boy counts the trains. Wide shot, all three of them whole in the frame.": "2" });
  bak(SEF, [cocuk, nine], { "Three candles burn. All three of them fall.": "", "The boy lights three of them.": "2", "The soldiers wait, all three of them whole in the frame.": "" });
  const coban = "A yak herder named Tenzin, about fifty, weathered face, wearing a maroon wool coat and a fur hat", yak = { ad: "yak", tarif: "a huge black yak with long shaggy hair, curved horns and a red woven blanket on its back" };
  bak(coban, [yak], { "Snow whips across the pass, one hand gripping the yak's blanket.": "2", "He rests his cheek against the yak's blanket.": "2", "He tightens the yak's saddle.": "2", "He hangs the yak's blanket on the wall.": "", "He folds the yak's blanket.": "", "He sleeps on the yak's blanket on the floor.": "", "He finds the yak's bridle in the grass.": "", "He holds the yak's collar.": "" });
  const kopek = "A scruffy ginger dog with one torn ear and a white chest", marti = { ad: "gull", tarif: "a fat white gull with grey wings, a yellow beak and pink legs" };
  bak(kopek, [marti], { "The dog guards the simit.": "", "A scream from above, and half a simit is gone. He barks; the thief laughs from the railing.": "2", "He sleeps.": "" });
  // Adı hiç geçmeyen tek yan hayvan: kendinden memnun olan, başını eğen "it" papağandır; masada duran "it" eşya da olabilir.
  const papagan = { ad: "parrot", tarif: "a bright green parrot with a yellow head and a hooked grey beak" }, KIZ = "A girl of eight with two brown braids, wearing a yellow raincoat and red boots";
  bak(KIZ, [papagan], { "She runs into the park.": "", "It is on top of the slide and very pleased with itself.": "2", "It tilts its head.": "2", "It sits on the table.": "", "It looks old and dusty.": "" });
  bak(KIZ, [papagan], { "The parrot lands on the slide.": "2", "It tilts its head.": "" });
  // Trendeki zürafa ile biletçi, miğferdeki kirpi (denetimin 232 ve 233. turu): kirpikli yüz, uzun dil, "somebody has moved in", "It sneezes" tek hayvanındır; konuşan el biletçinindir.
  const biletci = { ad: "conductor", tarif: "a stout woman of about fifty, grey bun, wearing a dark blue uniform and a flat cap" }, zurafa = { ad: "giraffe", tarif: "a young giraffe with brown patches, long eyelashes and two short horns" }, yolcu = "A thin man of about thirty named Tarik, short black hair, wearing a brown coat and grey trousers";
  bak(yolcu, [biletci, zurafa], { "Tickets, says the hand under his nose.": "2", "Beside the window a face with long eyelashes is chewing on something small and yellow.": "3", "A tongue as blue as her uniform comes in and takes her cap.": "3", "He counts the empty seats.": "", "A tongue of flame rises from the stove.": "", "He looks at the hand of the clock.": "" });
  const kirpi = { ad: "hedgehog", tarif: "a small round hedgehog with brown spines and a pale pointed face" }, lejyoner = "A Roman soldier named Marcus, about twenty, short brown hair, wearing a red tunic and a dented iron helmet";
  bak(lejyoner, [kirpi], { "He sets the helmet down by the fire.": "", "When he wants to put it on again, somebody has moved in.": "2", "He holds the helmet behind his back. It sneezes.": "2", "It shines in the sun.": "", "Someone has moved the tent.": "" });
  bak(kopek, [marti], { "The gull watches.": "2", "The thief runs out of the shop.": "" }); // martı adıyla anılıyorsa hırsız başka biri olabilir
  const giyimi = (tarif) => yanKisiler({ ikinci: { ad: "sultan", tarif } }, "A miniature painter named Nigar, about thirty, long black hair, wearing a cream tunic", []).ikinci.cumle;
  assert.equal(giyimi("a tall man of about forty, trimmed black beard, stern dark eyes, wearing a green silk kaftan with gold embroidery, a large white turban and yellow leather boots"), "Second character: the sultan, a tall man of about forty, trimmed black beard, wearing a green silk kaftan, a large white turban and yellow leather boots");
  assert.match(giyimi("a lean man of about thirty-five, short blond hair, sharp blue eyes, wearing a dark green field jacket with brass buttons, grey wool trousers, black boots and a brown leather belt"), /jacket.*trousers, black boots and a brown leather belt$/);
  assert.match(giyimi("a boy of about ten, curly black hair, stern dark eyes, wearing a red hoodie, blue jeans and white sneakers"), /stern dark eyes/); // sığan tarife dokunulmaz
});

test("kahramanı hayvan olan filmin ekibi kareye girer; renk, giysi ve mahmuzla anılan kişi tanınır (denetimin 135-137. turu)", () => {
  const bak = (karakter, [ikinci, ucuncu], sahneler) => { const y = yanKisiler({ ikinci, ucuncu }, karakter, Object.keys(sahneler)); for (const [x, beklenen] of Object.entries(sahneler)) assert.equal(`${y.ikinci.geciyor(x) ? "2" : ""}${y.ucuncu?.geciyor(x) ? "3" : ""}`, beklenen, x); };
  const EJDER = "A small green dragon the size of a pony, with short orange wings and a round belly, wearing a red neckerchief";
  const sef = { ad: "the fire chief", tarif: "a broad-shouldered woman in her fifties with cropped grey hair, wearing a navy fire coat with yellow stripes" }, dalma = { ad: "the dalmatian", tarif: "a lean white dog with black spots and a red leather collar" };
  bak(EJDER, [sef, dalma], { "He sneezes and a small flame jumps out. The chief's shadow falls over him. She holds out a helmet.": "2", "The boss covers her eyes.": "2", "The spotted one holds the ladder. He climbs up.": "3", "He waits alone.": "" });
  const kiz = { ad: "the girl", tarif: "a girl of seven with two black braids, wearing a yellow raincoat and blue boots" };
  bak(EJDER, [kiz], { "He sneezes.": "", "His mother lands beside him. She folds her wings.": "", "She laughs and takes his paw.": "2", "The owl lands. She hoots.": "", "The mother dragon waits.": "" });
  const asci = { ad: "the head chef", tarif: "a huge man in his fifties with a thick black moustache, wearing a white turban and a red apron" }, yengec = { ad: "the crab", tarif: "a small red crab with one big claw and two short black eyes" };
  bak("A kitchen boy of twelve with curly hair, wearing a grey tunic", [asci, yengec], { "The giant in the turban leans over him.": "2", "The red one climbs onto his knee.": "3", "The red one glows on the cake.": "", "The red apron hangs on the hook.": "" });
  const kopek = { ad: "the dog", tarif: "a black stray dog with torn ears and a long thin tail" };
  bak("A young woman of thirty with a blonde bun, wearing a green coat", [kopek], { "Something black and furious bites her sleeve.": "2", "Something black falls from the roof.": "" });
  const haydut = { ad: "the bandit", tarif: "a tall man of forty with a scarred cheek, wearing a dusty black coat and spurs on his boots" };
  bak("A barmaid of thirty with red hair, a woman in a green dress", [haydut], { "Spurs cross the floor.": "2", "She pours a glass.": "" });
  bak("A barmaid of thirty with red hair, a woman in a green dress and brown boots", [haydut], { "Boots stop at the door.": "" }); // çizme ikisinde de var
  // Kalabalık başka cümledeyse "all three of them" filmin kişileridir; üç dansçı kendileridir.
  const hasta = { ad: "the patient", tarif: "an old man of eighty with thin white hair, wearing a striped hospital gown" }, hemsire = { ad: "the nurse", tarif: "a young woman of twenty-five with a black bun, wearing a blue uniform" };
  bak("A surgeon of fifty, a man with silver hair, wearing a white coat", [hasta, hemsire], { "The dancers do not see him. Wide shot, all three of them whole in the frame.": "23", "Three dancers bow to him. Wide shot, all three of them whole in the frame.": "", "The nurse laughs.": "3" });
});

test("ana eşya ve yan hayvan hiç adıyla anılmasa da bir kareye girer: boru, yazma kitap, tahta at, panda (denetimin 229. turu)", () => {
  const ADAM = "An old man in his 70s, grey beard, wearing a brown apron", bak = (ad, tarif, sahneler) => { const e = anaNesne({ ad, tarif }, ADAM, "", Object.keys(sahneler)); for (const [x, v] of Object.entries(sahneler)) assert.equal(e.geciyor(x), v, x); };
  bak("the alphorn", "a three-metre curved wooden instrument with a wide bell", { "The horn is longer than the hut.": true, "He climbs the path.": false });
  bak("the manuscript", "a thick hand-written volume with a cracked leather cover", { "Four paw prints cross the Gospel of Matthew.": true, "He bends over the page.": true, "He pours the milk.": false });
  bak("the wooden horse", "a knee-high carved toy with red wheels", { "He opens the belly with a small knife.": true, "He sweeps the floor.": false });
  bak("the daisy petals", "tiny white petals with yellow centers", { "A single small daisy petal rests on the cloth.": true, "He kneads the dough.": false });
  // Hiçbir eş ad da yoksa: elle tutulduğu sahne, yoksa son sahne; yitip gittiyse, kahraman hayvansa ya da ışıksa hiçbiri. "Ana nesne yok" kusuru yine sorulur.
  const filmi = (sahneler, ek = {}) => paketDogrula(paket(undefined, { ikinci: null, ucuncu: null, kurgu: {}, karakter: ADAM, dunya: "A small wooden workshop with a long bench, warm lamp light. The bench lies on the left, the door stands on the right", nesne: { ad: "the astrolabe", tarif: "a round brass plate with engraved rings and a thin pointer" }, sahneler: sahneler.map((prompt, i) => ({ olay: `Yaşlı adam işini sürdürür ${i}.`, seslendirme: "Bir şey oldu.", yer: "", prompt })), ...ek }), 3, TARZLAR.sinematik, "yaşlı adam").sahneler.map((x) => (/Key object:/.test(x.prompt) ? 1 : 0)).join("");
  const S = ["He walks to the bench, shoulders low. Medium shot.", "He puts it down between the two cups. Medium shot.", "He smiles at the door, shoulders loose. Medium shot."], T = [S[0], "He wipes his forehead with a cloth. Medium shot.", S[2]];
  assert.equal(filmi(S), "010"); assert.equal(filmi(T), "001");
  assert.equal(filmi([S[0], T[1], "He looks at his palms, empty-handed, and laughs. Medium shot."]), "000");
  // "Gitti" sözü eşyanın kendisi içindir (denetimin 236-240. turu): kesilen ses, pastanın eksik dilimi ve kayıp parça eşyayı kareden düşürmez.
  for (const x of ["He looks into the box. It is gone.", "He opens the door, and it has vanished."]) assert.equal(filmi([S[0], T[1], `${x} Medium shot.`]), "000", x);
  for (const x of ["He holds his breath until it is gone.", "He laughs at the cake, three slices missing.", "One piece is missing, and the admiral has it."]) assert.notEqual(filmi([S[0], T[1], `${x} Medium shot.`]), "000", x);
  assert.equal(filmi(T, { karakter: "A large grey seal with dark spots and long whiskers" }), "000");
  assert.equal(filmi(T, { nesne: { ad: "the golden light", tarif: "a warm golden light with soft drifting edges" } }), "000");
  const COCUK = "A boy of eight with curly black hair, wearing a red sweater and blue jeans", panda = { ad: "the panda", tarif: "a small round panda with black ears, black eye patches and white fur" };
  const yan = (x) => yanKisiler({ ikinci: panda }, COCUK, ["He opens his bag at the bench.", x]).ikinci.geciyor(x);
  for (const x of ["The lunch has grown two black ears.", "It eats the last dumpling.", "Something follows them down the stairs."]) assert.ok(yan(x), x);
  for (const x of ["He waits for the bus.", "It lies on the bench."]) assert.ok(!yan(x), x);
});

test("ana eşya hiçbir sahnede adıyla anılmıyorsa eş adı tanınır; kişide ya da mekânda geçen ad ve başka eşya sayılmaz (denetimin isteği, 2 Ocak)", () => {
  const ADAM = "An old man in his 70s, grey beard, wearing a brown apron", bak = (ad, tarif, sahneler, dunya = "") => { const e = anaNesne({ ad, tarif }, ADAM, "", Object.keys(sahneler), [], dunya); for (const [x, v] of Object.entries(sahneler)) assert.equal(e.geciyor(x), v, x); };
  bak("the medallion", "a round bronze medallion with a worn eagle", { "He lifts the small disc to the light.": true, "He polishes the disc with a cloth.": true, "He opens the door.": false });
  bak("the letter", "a yellowed letter folded twice, with a red wax seal", { "He unfolds the paper.": true, "His eyes move over the page.": true, "He sits down on the bench.": false });
  bak("the book", "a thick leather-bound book with a brass clasp", { "He opens the heavy volume.": true, "He closes the door.": false });
  bak("the letter", "a small lead letter block with an inked face", { "He unfolds the paper.": false, "He turns the wheel.": false });
  bak("the watch", "a silver pocket watch with a cracked lid", { "He picks up the timepiece.": true, "He looks out.": false });
  bak("the map", "a torn map with a red line across it", { "He pins the sheet to the wall.": false, "He walks out.": false }, "A workshop with a paper lamp, a sheet hanging by the window.");
  bak("the blowpipe", "a long steel blowpipe with a wooden grip", { "He turns the pipe in the furnace.": true, "He wipes his forehead.": false });
  bak("the bulb", "a clear glass light bulb with a coiled filament", { "He holds the glass lamp up to his eye.": true, "He sweeps the floor.": false });
  bak("the plant", "a small green plant in a clay pot", { "She strokes the curled leaf.": true, "She wipes dust from the leaves.": true, "She closes the door.": false });
  // Adı bir sahnede geçiyorsa öteki ad başka bir eşya olabilir: eskisi gibi yalnız kendi adı aranır.
  bak("the letter", "a yellowed letter folded twice, with a red wax seal", { "He holds the letter.": true, "He wraps the fish in the paper.": false });
});

test("resim, heykel ve yontu gösterdiği kişiyle ya da hayvanla, eşya dokusuyla anılınca da tanınır; filmde yaşayan kişi, hayvan ve başka eşyanın madeni sayılmaz (denetimin okuduğu üç film, 2 Ocak)", () => {
  const ADAM = "An old man in his 70s, grey beard, wearing a brown apron", bak = (ad, tarif, sahneler, dunya = "", yanlar = []) => { const e = anaNesne({ ad, tarif }, ADAM, "", Object.keys(sahneler), yanlar, dunya); for (const [x, v] of Object.entries(sahneler)) assert.equal(e.geciyor(x), v, x); };
  bak("the painting", "a half-finished portrait of a young sailor", { "He stares at the sailor's unfinished eyes.": true, "He drags the brush down the canvas.": true, "He adds light to his cheek.": false, "He opens the window.": false });
  // Denizci filmin ikinci kişisiyse "the sailor" odur, resim değil.
  bak("the painting", "a half-finished portrait of a young sailor", { "The sailor walks through the door.": false, "He drags the brush down the canvas.": true }, "", ["the sailor a young sailor in a blue coat"]);
  bak("the statue", "a marble statue of a winged woman with a broken arm", { "He brushes dust off the woman's shoulder.": true, "He climbs the ladder.": false });
  bak("the dragon head", "a carved oak dragon head with open jaws", { "He runs his thumb over the dragon's teeth.": true, "The dragon seems to wake.": true, "He sweeps the floor.": false });
  // "The dog collar" köpeğin kendisi değildir.
  bak("the dog collar", "a worn red leather collar with a brass tag", { "The dog runs across the yard.": false, "He sits down.": false });
  bak("the carabiner", "a scratched blue steel carabiner with a screw lock", { "He snaps the blue ring shut.": true, "His thumb presses the scratched metal.": true, "He leans on the scratched metal door.": false, "He looks down.": false });
});

// 1.200 bozma denemesi (denetim, 2 Ocak): yapay zekâ metin yerine sayı, dizi ya da nesne döndürürse film hazırlanamıyordu.
test("bozuk gelen alan filmi durdurmaz: sayı, dizi, nesne ve özel işaretli ad; metni doğru gelen paket olduğu gibi kalır", () => {
  const saglam = { baslik: "Son ekmek", karakter: "A baker in his 50s, wearing a white apron", dunya: "A small bakery lies on the left", ikinci: { ad: "the robot", tarif: "a small metal robot with one blue lamp" }, ucuncu: null, nesne: { ad: "the loaf", tarif: "a round dark loaf" }, sahneler: [{ prompt: "He kneads the dough.", ara: "Flour falls.", yer: "", olay: "He kneads.", seslendirme: "Usta hamuru yoğurur." }] };
  assert.equal(duzPaket(saglam), saglam);
  // İki gerçek filmde mekân nesne olarak geldi (250, 280): tarifi bütün karelerden düşüyordu.
  assert.equal(duzPaket({ ...saglam, dunya: { ad: "the stone steps", tarif: "An ancient street with steep steps." } }).dunya, "An ancient street with steep steps.");
  const isaretli = duzPaket({ ...saglam, ikinci: { ad: "the C++ robot", tarif: "a small metal robot" }, sahneler: [{ prompt: "The C++ robot waves. He hugs the C++ robot." }] });
  assert.equal(isaretli.ikinci.ad, "the C robot");
  assert.match(isaretli.sahneler[0].prompt, /hugs the C robot\.$/);
  assert.equal(duzPaket({ ...saglam, ikinci: { ad: "the boy (age 5)", tarif: "a boy" } }).ikinci.ad, "the boy");
  assert.deepEqual(duzPaket({ ...saglam, ikinci: "the neighbour, a woman of forty in a green coat" }).ikinci, { ad: "the neighbour", tarif: "a woman of forty in a green coat" });
  assert.deepEqual([duzPaket(null), duzPaket([1]), duzPaket({ sahneler: 5 }), duzPaket({ sahneler: [null, "He waits."] })], [{}, {}, { sahneler: [] }, { sahneler: [{}, { prompt: "He waits." }] }]);
  for (const bozuk of [5, true, null, undefined, [["a"]], { a: 1 }, "x (y) [z] $& \\"]) for (const yol of [["karakter"], ["dunya"], ["nesne"], ["ikinci"], ["ucuncu"], ["sahneler"], ["ikinci", "ad"], ["ikinci", "tarif"], ["nesne", "ad"], ["nesne", "tarif"], ["sahneler", 0], ["sahneler", 0, "prompt"], ["sahneler", 0, "ara"]]) {
    const q = structuredClone(saglam);
    yol.slice(0, -1).reduce((o, k) => o[k], q)[yol.at(-1)] = bozuk;
    assert.doesNotThrow(() => paketDogrula(q, 1, TARZLAR.sinematik, "son ekmek"), `${yol.join(".")} = ${JSON.stringify(bozuk)}`);
  }
});

// Parçası parantezli yazılan satır ("(?:wind-up|winding)\\s+key") dikey çizgiden bölününce yarım kalıyor, oyuncak robot, kukla ya da bebek olan film hazırlanamıyordu (#1113'ten beri, denetim buldu).
test("yapma eşyanın her türü ana eşya olabilir: hiçbir ad hata atmaz, kurma anahtarı ve ipi eşyanındır", () => {
  const ADAM = "An old man in his 70s, grey beard, wearing a brown apron";
  const adlar = [...new Set(YAPMA_PARCASI.flatMap(([a]) => a.replace(/\(\?[:=!<]+|[()?]|\\\\s\+/g, " ").split("|")).map((x) => x.trim()).filter(Boolean))];
  assert.ok(adlar.includes("robot") && adlar.includes("ballerina"));
  for (const ad of adlar) for (const s of ["toy", "wooden", "wind-up", "porcelain"]) assert.ok(anaNesne({ ad: `the ${s} ${ad}`, tarif: `a palm-sized ${s} ${ad} with a red base` }, ADAM, "", ["He holds it."], []), `${s} ${ad}`);
  for (const [, parca] of YAPMA_PARCASI) for (const x of parca.split("|")) assert.doesNotThrow(() => new RegExp(`\\b(?:${x})\\b`, "i"), x);
  const e = anaNesne({ ad: "the toy robot", tarif: "a palm-sized tin toy robot with square shoulders" }, ADAM, "", ["He turns the wind-up key."], []);
  for (const [x, v] of [["He turns the wind-up key twice.", true], ["The winding key clicks.", true], ["He turns the door key.", false]]) assert.equal(e.geciyor(x), v, x);
});

test("ana eşya yalnız parçasıyla anılınca da tarifi kareye girer; başka eşyanın parçası sayılmaz (denetimin 135-137. turu)", () => {
  const KIZ = "A 9-year-old girl with black braids, wearing a yellow raincoat and red boots";
  const bak = (ad, tarif, karakter, sahneler, yanlar = []) => { const e = anaNesne({ ad, tarif }, karakter, "", Object.keys(sahneler), yanlar); for (const [x, beklenen] of Object.entries(sahneler)) assert.equal(e.geciyor(x), beklenen, x); };
  bak("the glass bird", "a palm-sized bird of clear blue glass with a red beak and two thin wings", KIZ, { "She pulls out a wing from the snow.": true, "The red beak glows in the dark.": true, "The little thing sits on her palm.": true, "Her red boots sink.": false });
  bak("the toy train", "a hand-sized tin toy train with a red engine, three wheels and a bent chimney", KIZ, { "She winds the red engine.": true, "It spins its three wheels.": true, "The bent chimney shines.": true, "She sits on the red chair.": false });
  bak("the pizza box", "a flat white cardboard box tied with a red string, grease stains on its lid", "A courier of twenty-five in a green jacket", { "He unties the red string.": true, "He rings the bell.": false, "The red light blinks.": false });
  bak("the diary", "a small brown leather diary with one burned edge and yellowed pages", KIZ, { "She touches the burned edge.": true, "The charred edge crumbles.": true, "She stops at the edge of the cliff.": false });
  // Kuşun kendisi filmde canlıysa kanat onundur; gerçek atın yelesi fenerin parçası değildir.
  bak("the wooden bird", "a palm-sized carved bird of pale wood with a chipped base", KIZ, { "A wing brushes her cheek.": false, "The wooden bird falls.": true }, ["the crow a black crow with glossy wings and a sharp beak"]);
  bak("the lantern", "an arm-long brass lantern with a cracked green glass and a brass ring", "A rider with a black horse", { "She lifts the brass ring.": true, "The horse shakes its mane.": false, "The green door opens.": false });
});

test("adı hiç anılmayan ana eşya parçasından, biçiminden ya da yapılan işten tanınır (denetimin 172-189. turu)", () => {
  const ADAM = "A man of sixty with a white beard, pale skin, wearing a grey wool apron and brown trousers", KIZ = "A young woman with brown skin and short curls, wearing a green shirt and dark jeans";
  const bak = (ad, tarif, sahneler, karakter = KIZ, yanlar = [], dunya = "") => { const e = anaNesne({ ad, tarif }, karakter, "", Object.keys(sahneler), yanlar, dunya); for (const [x, beklenen] of Object.entries(sahneler)) assert.equal(e.geciyor(x), beklenen, `${ad}: ${x}`); };
  // Biçimi ve türüyle
  bak("neon sign", "a small red neon sign in the shape of a heart", { "He holds a glass tube over the flame and turns it until it sags.": false, "The heart flickers, dies, and then burns steady.": true, "Her heart pounds.": false, "They walk into the heart of the city.": false }, ADAM);
  bak("cuckoo", "a tiny carved wooden cuckoo with a missing beak", { "He holds the little bird between two fingers and blows the dust off its wings.": true, "He finds the splinter with his tongue.": false, "He sets the bird behind its door.": true }, ADAM);
  bak("owl", "a big owl welded from spoons and gears", { "He holds a spoon against the breast.": true, "One wing hangs lower than the other.": true, "He screws two headlights into the head. The eyes open.": true, "He opens his eyes and shakes his head.": false }, ADAM);
  // Filmde gerçek bir hayvan varsa baş onundur.
  bak("owl", "a big owl welded from spoons and gears", { "The head turns toward the sound.": false }, ADAM, ["the dog a black dog with a grey muzzle"]);
  // Parçasıyla
  bak("drum", "a small goatskin hand drum with red cords", { "The guide taps the skin with two fingers.": true, "The rain is cold on her skin.": false, "He taps the table.": false }, KIZ);
  bak("saz", "a long-necked wooden saz with seven strings", { "He tightens the last peg and plucks a string.": true, "The string breaks and whips across his cheek.": true, "All seven sound together.": true, "A string of lights hangs over the square.": false }, ADAM);
  bak("globe", "a snow globe with a tiny wooden chalet inside", { "She lowers the tiny chalet into the glass with long tweezers.": true, "She seals the bottom with wax and turns it over.": true, "One flake lets go, then a hundred.": true, "She drinks a glass of tea.": false, "Snow falls behind the glass door.": false });
  bak("cake", "a five-tier white wedding cake with sugar roses", { "The top tier tilts a finger's width.": true, "She drops the piping bag and holds the top with both hands.": true, "He holds the top shelf steady.": false });
  bak("press", "an old iron hand press with a round handle", { "He leans on the iron handle, and nothing moves.": true, "He turns the door handle.": false, "He tears a piece of bread and lets the oil soak in.": false }, ADAM);
  bak("vial", "a small glass vial with a blue label", { "She reads the label, then the list.": true, "She draws the liquid into a syringe.": true, "She closes the door.": false });
  bak("tile", "a square white tile with a half-painted blue tulip", { "The line climbs the petal without a tremor.": true, "The fly walks into the wet blue.": true, "Six tiny footprints run across the white.": true, "She hangs up the wet blue coat.": false });
  bak("jug", "a tall red clay jug with two handles", { "The neck grows thin as paper.": true, "She crushes the whole thing into a lump.": false, "The horse lowers its neck.": false });
  // Yalnız işiyle; başka bir aletle ya da başkasının yaptığı iş sayılmaz.
  bak("rolling pin", "a very long thin wooden rolling pin", { "She rolls the dough so thin that her hand shines through it.": true, "She rolls the dough with a bottle.": false, "A tear opens in the middle.": false });
  bak("toothbrush", "a soft green toothbrush", { "She holds the blackened bird between her knees and brushes the foam into its neck.": true, "She opens her hands.": false }, KIZ, ["the bird a small black bird covered in oil"]);
  bak("skateboard", "a scratched skateboard with a shark painted underneath", { "The board rolls away.": true, "She rolls down the curve, the gown flying behind her.": true, "A car speeds down the street.": false, "He moves a pawn on the chess board.": false });
  bak("the old broom", "a worn straw broom with a long handle", { "She sweeps the leaves into a pile.": true, "A cold light sweeps the floor.": false });
  // Kahramanın mesleğinde adı geçen eşya ("drone pilot") kahramanın kendisi değildir; "skin" kahramanın tenidir, su tulumu değil. Beş sözcüklü ad da kabul edilir.
  bak("drone", "a small white racing drone with orange propellers", { "The drone dives between the rocks.": true, "An orange propeller spins away.": true, "The boy drops to his knees.": false }, "A drone pilot of eighteen, lanky, curly brown hair, wearing a grey hoodie and torn jeans");
  bak("the heavy water skin", "a large, bulging tan leather pouch with thick dark straps", { "He clings to the heavy water skin.": true, "Sand pelts his skin.": false }, "A 10-year-old boy with sun-browned skin, dark messy hair, wearing a teal linen shirt");
  bak("the thick dark oak wood staff", "an arm-long, heavy dark oak wood staff with a rough texture", { "He strikes the staff hard against the seabed.": true }, ADAM);
  // Oğlak insan çocuğu değildir: kısa tarifi yeter.
  assert.match(yanKisiler({ ikinci: { ad: "kid goat", tarif: "a white kid goat with black knees" } }, KIZ, ["The kid goat stands on the highest stone."]).ikinci.cumle, /a white kid goat with black knees/);
});

test("yalnız resimde görünen kişi, resmin tarifinde kendi yüzü ve giysisiyle yazılır; canlıysa ya da cinsi uymuyorsa resme dokunulmaz (324. deneme)", () => {
  const KIZ = "A woman in her early 20s, slender build, hazel eyes, dark braided hair, wearing a long emerald green silk kaftan, a wide sash and simple leather slippers.";
  const sultan = { ad: "the sultan", tarif: "An older man, heavy features, salt-and-pepper beard, wearing a large white silk turban and a gold-embroidered crimson kaftan." };
  const tuval = { ad: "the canvas", tarif: "A large rectangular linen canvas on a wooden easel, showing a half-finished portrait of a man." };
  const DEVAMI = "Her jaw is set and her eyes stay fixed on the linen. Soft light falls from the left. A waist-up medium shot at eye level holds her.";
  const film = (ek, son = "She presses a fingertip onto the canvas, the sultan's portrait now complete.") => olc({ ...paket(["She brushes the canvas with dry bristles", "She leans toward the canvas with trembling hands", "x"].map((x) => x)), karakter: KIZ, ikinci: sultan, ucuncu: null, nesne: tuval, dunya: "Interior of a grand Ottoman palace chamber with blue and white tiles. The brass candlestick stands on the left, the tiled wall on the right.",
    sahneler: ["She brushes the canvas with dry bristles, shoulders tense.", "She leans toward the canvas with trembling hands.", son].map((x, i) => ({ yer: "", prompt: `${x} ${DEVAMI}`, ara: "", seslendirme: SOZLER[i] })), ...ek }, "padişahın resmini yapan kız").sahneler[0].prompt.match(/Key object: [^.]*\./)?.[0] || "";
  assert.match(film({}), /portrait of an older man with salt-and-pepper beard wearing a large white silk turban and a gold-embroidered crimson kaftan/);
  assert.match(film({}, "The sultan steps into the room and looks at the canvas."), /portrait of a man/);
  assert.match(film({ nesne: { ...tuval, tarif: tuval.tarif.replace("a man", "a woman") } }), /portrait of a woman/);
  // Fotoğrafta kimin olduğu yalnız sahnede yazılıysa tarife geçer; iki ayrı kişi anılıyorsa dokunulmaz (326. deneme).
  const foto = { ad: "the old photograph", tarif: "A palm-sized rectangular paper with curled, yellowed edges and a faded sepia tone." };
  const fotolu = (son) => film({ ikinci: null, nesne: foto, sahneler: ["She holds the old photograph against her chest.", "She lowers the old photograph with trembling hands.", son].map((x, i) => ({ yer: "", prompt: `${x} ${DEVAMI.replace("the linen", "it")}`, ara: "", seslendirme: SOZLER[i] })) });
  assert.match(fotolu("She looks up from the old photograph, and the stranger mirrors the man in the picture."), /Key object: the old photograph, [^.]*faded sepia tone, showing a man/);
  assert.doesNotMatch(fotolu("She presses the old photograph to her chest."), /showing a/);
  const istek = (olay) => goruntuIstegi("köy", { kurgu: { kahraman: "ressam kız" }, sahneler: [{ olay, seslendirme: "x" }, { olay: "Kız güler.", seslendirme: "y" }, { olay: "Kız gider.", seslendirme: "z" }] }, TARZLAR.sinematik, { sahneSayisi: 3 });
  for (const x of ["Kız padişahın resmini yapar.", "Adam boynundaki eski fotoğrafa bakar.", "Çocuk tablodaki kadına gülümser."]) assert.match(istek(x), /kimi gösterdiğini söyler/, x);
  for (const x of ["Fotoğrafçı tepeye tırmanır.", "Kız fotoğraf makinesini kırar.", "Resmi kıyafetli adam koşar."]) assert.doesNotMatch(istek(x), /kimi gösterdiğini söyler/, x);
});

test("çekimdeki 'both of them' kahramanla o sahnede tanınan yan kişidir; üçüncü kişi sahneye eklenmez (denetim, 2 Ocak)", () => {
  const bak = (karakter, [ikinci, ucuncu], sahneler) => { const y = yanKisiler({ ikinci, ucuncu }, karakter, Object.keys(sahneler)); for (const [x, beklenen] of Object.entries(sahneler)) assert.equal(`${y.ikinci.geciyor(x) ? "2" : ""}${y.ucuncu?.geciyor(x) ? "3" : ""}`, beklenen, x); };
  const hasta = { ad: "the patient", tarif: "an old man of about eighty, thin white hair, wearing a hospital gown and striped socks" }, cerrah = { ad: "the surgeon", tarif: "a tall man of about fifty, grey hair, wearing green scrubs and a surgical cap" };
  bak("A woman of thirty-one with black curly hair, wearing a white nurse uniform", [hasta, cerrah], {
    "The old man rolls his drip stand down the corridor. She takes his hand. A medium wide shot captures both of them, slowly pushing in.": "2",
    "The surgeon pulls off his cap. She laughs. A medium shot holds the two of them, handheld.": "3",
    "The surgeon claps for the patient. A medium wide shot captures both of them, slowly pushing in.": "23",
    "She hugs both of them. A medium wide shot, slowly pushing in.": "23",
  });
  const porsuk = { ad: "the badger", tarif: "a big badger with a white stripe and round spectacles" }, bocek = { ad: "the firefly", tarif: "a tiny firefly with a bright yellow light" };
  bak("A hedgehog, small and round, with brown spines and a wet black nose", [porsuk, bocek], { "The badger comes out with a leaf on his head. A medium wide shot captures both of them, handheld.": "2", "The firefly blinks in the lantern. The badger bows.": "23" });
});

test("adı anılmayan kurt, trol, canavar ve yavru fil sahnede tanınır; dalga, gemi, rüya ve başka hayvan sayılmaz (denetimin 144 ve 146. turu)", () => {
  const COCUK = "A boy of nine, small, freckles, messy blond hair, wearing blue pajamas";
  const bak = (karakter, [ikinci, ucuncu], sahneler) => { const y = yanKisiler({ ikinci, ucuncu }, karakter, Object.keys(sahneler)); for (const [x, beklenen] of Object.entries(sahneler)) assert.equal(`${y.ikinci.geciyor(x) ? "2" : ""}${y.ucuncu?.geciyor(x) ? "3" : ""}`, beklenen, x); };
  const kurt = { ad: "the wolf", tarif: "a gaunt grey wolf with a limp and yellow eyes" }, canavar = { ad: "the monster", tarif: "a round shaggy purple monster with two small horns and big yellow eyes" };
  const yamak = { ad: "the squire", tarif: "a freckled boy of thirteen with red hair, wearing a padded brown jacket and green hose" }, trol = { ad: "the troll", tarif: "a huge moss-covered troll with one broken tusk and tiny eyes" };
  bak(COCUK, [kurt], { "It does not come closer. It holds up one paw, and the iron on it rattles.": "2", "The gray shadow bolts, stops at the edge of the trees, and looks back. The sheep are all still there.": "2", "They rest by the fire. Wide shot, static, both of them whole in the frame.": "2",
    "The shadow of the tree grows longer.": "", "The dog barks. It holds up one paw.": "", "It lies open on the table.": "", "A man steps in. Wide shot, both of them whole in the frame.": "" });
  bak(COCUK, [canavar], { "The light trembles, and so does the thing in the wardrobe.": "2", "The beast sneezes.": "2", "The giant wave crashes over the pier.": "", "The giant ships pass slowly.": "", "The thing he wants is on the shelf.": "", "He dreams of the beast.": "", "The cat sleeps on the chair. Wide shot, both of them whole in the frame.": "" });
  bak("A knight of about forty-five, tall, grey stubble, a broken nose, wearing dented steel armor", [yamak, trol], { "Two hands as big as doors come over the edge.": "3", "The monster leans down and sneezes.": "3", "The giant puts the thumb in its mouth.": "3", "The squire hides behind his master.": "2" });
  const yavru = { ad: "the elephant", tarif: "a baby elephant with sparse reddish hair and a pink-edged ear" }, anne = { ad: "the mother elephant", tarif: "a huge grey elephant with long tusks and a painted forehead" };
  bak(COCUK, [yavru, anne], { "He goes under, and a small trunk curls around his arm and pulls.": "2", "A huge trunk lifts him out.": "3", "A trunk curls around his arm.": "" });
});

test("ana eşya rengiyle, madeniyle, parçasıyla, eş adıyla ya da 'it' diye anılınca da tarifi kareye girer; başkasının rengi, kapağı ve telleri sayılmaz (denetimin 138-143. turu)", () => {
  const KADIN = "A woman of forty with a grey bun, wearing a green apron and brown clogs";
  const bak = (ad, tarif, sahneler, { karakter = KADIN, yanlar = [], dunya = "" } = {}) => { const e = anaNesne({ ad, tarif }, karakter, "", Object.keys(sahneler), yanlar, dunya); for (const [x, beklenen] of Object.entries(sahneler)) assert.equal(e.geciyor(x), beklenen, `${ad}: ${x}`); };
  bak("the atlas", "a huge blue atlas with brass corners", { "The blue one is on the top shelf.": true, "The book itself appears in his arms.": true, "It lies open across her knees.": true, "She tucks it under her arm.": true, "The blue one barks.": false, "She walks past the book shop.": false, "It rains.": false });
  bak("the atlas", "a huge blue atlas with brass corners", { "The blue one is on the top shelf.": false }, { karakter: "A girl of nine, wearing a blue dress" });
  bak("the watch", "a silver pocket watch with a bent lid", { "She breathes on the silver, polishes it on her cardigan.": true, "She presses the lid shut.": true, "Her nose almost touches the gears.": true, "The giant gears shudder.": false, "Silver light falls on the floor.": false });
  bak("the watch", "a silver pocket watch with a bent lid", { "She lifts the lid of the pot.": false, "She closes the lid.": false }, { dunya: "A kitchen with a pot and its lid on the stove" });
  bak("the map", "an old parchment map with a red wax seal", { "The falcon sets one claw on the seal.": true });
  bak("the umbrella", "a long black umbrella with a duck-head handle", { "She is asleep with the duck's beak against her cheek.": true, "The duck swims away.": false });
  bak("the flower", "a rare blue bellflower growing from a crack in the rock", { "She stretches toward a speck of blue on the cliff.": true, "He hangs beside the blossom.": true, "The bell-shaped petals nod.": true, "Her hat falls.": false });
  bak("the figure", "a small stone figure of a sparrow", { "The mason presses the stone sparrow into the niche.": true, "A bird flies past.": false });
  bak("the music box", "a walnut music box with a dancing brass bird", { "On the piano the bird goes round and round.": true, "A bird flies past.": false, "The bird sits on the branch.": false });
  bak("the violin", "an old violin with a long crack across its belly", { "She tilts the old instrument toward the skylight.": true, "She squeezes warm glue into the split.": true, "The crack in the wall widens.": false });
  bak("the accordion", "a red accordion with a torn strap", { "She holds the bellows shut.": true, "She plays and stamps her boot.": true, "She plays with the cat.": false, "She plays cards.": false });
  bak("the chest", "a walnut dowry chest with carved tulips and an iron lock", { "She lifts a small lace collar out of it.": true, "She lifts a small lace collar from the drawer.": false });
  bak("the simit", "a ring of bread covered in sesame seeds", { "He joins the ends into a ring.": true, "The peel slides into the oven with six rings in a row.": true, "He rings the bell.": false });
  bak("the seed", "a wrinkled brown seed the size of a fingernail", { "The husk has split.": true });
  // "It" yandaki kediyi de gösterebilir.
  bak("the ball", "a small red rubber ball with white stripes", { "It rests on the rug.": false }, { yanlar: ["the cat a black cat with green eyes"] });
});

test("eşyayı parçası, kısa adı, tarifindeki adı ya da işi de anar; başka eşyanın aynı adlı parçası sayılmaz (denetimin 147-149. turu)", () => {
  const ADAM = "A man of forty, wearing a plain grey coat";
  for (const [ad, tarif, evet, hayir] of [
    ["scale", "a small brass balance scale with two pans", ["The merchant piles silver coins on one pan until it touches the ground.", "He lays the crust on the empty pan.", "He pushes the beam with his finger."], ["A beam of light falls on the floor.", "He stirs the soup."]],
    ["amulet", "a round jade amulet on a leather cord", ["She lays the jade in her palm."], ["He walks along the jade river."]], ["snow globe", "a small glass snow globe with a tiny chalet inside", ["It takes the ball between two fingers."], ["A ball rolls down the hill."]],
    ["whistle", "a small tin whistle on a red cord", ["He blows it once and waits.", "He blows hard, cheeks round."], ["He blows out the lamp."]], ["recipe", "a yellowed handwritten page with a grease stain", ["He holds the page at arm's length."], ["He kneads the dough."]], ["fish", "one large silver fish with a red tail", ["He shows him how to scale it on the plank.", "Scales fly like sparks."], ["He rows the boat."]],
    ["shovel", "a wide coal shovel with a cracked handle", ["The handle snaps. She stares at the two pieces."], ["She turns the door handle.", "She opens the drawer handle."]], ["net", "a wide brown fishing net with cork floats", ["They haul it in hand over hand."], ["He hauls the boat up."]],
    ["bathtub", "a white enamel bathtub with iron feet", ["She climbs into the tub."], ["She opens the tap."]], ["seedling", "a small green seedling in a glass tube", ["He taps the glass with one finger."], ["He opens the door."]],
    ["old telephone", "a vintage black rotary telephone with a coiled cord", ["She stares at the phone."], ["The man outside holds a phone to his ear."]], ["gloves", "a pair of thick red wool gloves", ["She wears them and waves.", "She pulls them on."], ["She wears a coat."]],
  ]) { const e = anaNesne({ ad, tarif }, ADAM, "", [...evet, ...hayir], []); for (const x of evet) assert.ok(e.geciyor(x), `${ad}: ${x}`); for (const x of hayir) assert.ok(!e.geciyor(x), `${ad}: ${x}`); }
});

test("iki kardeşin yanındaki canavar, kurdun bulduğu kuzu ve torun adı anılmadan da tanınır; başka canlı, tren ışığı ve resim sayılmaz (denetimin 150 ve 151. turu)", () => {
  const bak = (karakter, yanlar, sahneler) => {
    const y = yanKisiler({ ikinci: yanlar[0], ucuncu: yanlar[1] }, karakter, Object.keys(sahneler));
    for (const [x, beklenen] of Object.entries(sahneler)) assert.equal([y.ikinci?.geciyor(x) && "2", y.ucuncu?.geciyor(x) && "3"].filter(Boolean).join(), beklenen, x);
  };
  const KARDESLER = "Two brothers of about eight, identical twins with messy blond hair and freckles, wearing yellow striped pajamas and bare feet";
  bak(KARDESLER, [{ ad: "the monster", tarif: "a chubby purple furry monster with three round yellow eyes and tiny horns" }], {
    "The closet door creaks. Three yellow dots shine between the slats. Medium wide shot, side view.": "2", "They pull the door open. Medium wide shot, side view, both brothers whole in the frame.": "",
    "The purple thing sits among the coats, sucking its thumb. The boys look at each other. Medium wide shot, static, all three of them whole in the frame.": "2",
  });
  bak(KARDESLER, [{ ad: "the dog", tarif: "a small brown dog with a white chest" }], {
    "They share the bread. Wide shot, all three of them whole in the frame.": "2", "A cat watches from the wall. Wide shot, all three of them whole in the frame.": "", "Three children wave from the bridge, all three of them whole in the frame.": "", "Three yellow lights blink on the crane.": "",
  });
  const KURT = "A wolf with thick grey fur, yellow eyes and a scar across its muzzle", kuzu = { ad: "the lamb", tarif: "a tiny white lamb with a wet pink nose and a red thread around its neck" };
  bak(KURT, [kuzu, { ad: "the shepherd", tarif: "an old man of about seventy with a white moustache, wearing a brown felt cloak and leather boots" }], {
    "Something bleats under the snow. The wolf digs. They stare at each other. Medium wide shot, both of them whole in the frame.": "2", "It closes its jaws around the red thread and lifts. The little body swings above the drifts.": "2",
    "An old man steps out with a lantern. On the threshold lies the lost one, steaming.": "2,3", "Something barks far away.": "", "A painting of the lost one hangs on the wall.": "",
  });
  bak(KURT, [kuzu], { "They rest by the stream. Wide shot, both of them whole in the frame.": "2", "A crow lands on the branch, both of them whole in the frame.": "", "The small stone rolls down the hill.": "" });
  bak("A grandmother of seventy-six, tiny, wrinkled skin, silver braid, wearing a purple knitted vest over a flowered dress", [{ ad: "the granddaughter", tarif: "a woman of twenty-four with short blue-dyed hair, wearing a black hoodie, ripped jeans and grey socks" }], {
    "The sheet of dough becomes so thin that the blue hair shines through it.": "2", "The old hands guide the young ones. Close medium shot, both faces and all four hands in the frame.": "2", "She kneads the dough alone.": "",
  });
  bak("A man of forty with short black hair, wearing a grey coat", [{ ad: "the monster", tarif: "a big green monster with two yellow eyes" }], { "Two yellow eyes open in the dark.": "2", "The green thing in his hand is a bottle.": "" });
});

test("kemanın deliği ve teli, haritadaki mürekkep, vazonun çatlağı, yere düşen top ve camın ardındaki yeşillik ana eşyadır (denetimin 150 ve 151. turu)", () => {
  for (const [ad, tarif, karakter, dunya, evet, hayir] of [
    ["the violin", "an unvarnished spruce violin with a dark fingerboard", "A violin maker of forty-seven, slender, wearing a green linen apron over a grey shirt", "A workshop in Cremona, unvarnished violins hanging on a wire", ["She reaches through the sound hole and sets the post upright. She plucks the first string."], ["She sweeps the floor."]],
    ["the vase", "a white porcelain vase with a blue dragon", "A ceramic restorer of thirty-three, wearing a white lab coat", "A museum workshop, drawers full of shards", ["He draws a thin shining line along the crack."], ["He looks at the crack in the wall.", "Light falls through a crack in the door."]],
    ["the map", "a large parchment map painted with ships and coastlines", "An Ottoman mapmaker of fifty-eight, wearing a white turban", "A palace study, low table, inkpots", ["The cat walks across the wet ink and leaves four paw prints.", "He bends over the stains and tilts his head.", "The old man rolls up the parchment."], ["He looks at the stains on his sleeve.", "He drinks his tea."]],
    ["the ball", "an orange basketball with worn black seams", "A basketball player of nineteen, very tall, dark skin, short black hair, wearing an orange jersey and black shorts", "A small indoor court", ["It drops outside. He sits under the basket."], ["He sits on the bench."]],
    ["the plant", "a tiny tomato plant with a single red fruit in a glass pot", "A small cleaning robot with a round white body, one green camera eye and two thin rubber arms", "A deserted space station, a greenhouse behind glass", ["Behind the glass something green is moving.", "One of its arms holds a drop of water above the smallest leaf."], ["It rolls past sleeping screens."]],
  ]) { const e = anaNesne({ ad, tarif }, karakter, "", [...evet, ...hayir], [], dunya); for (const x of evet) assert.ok(e.geciyor(x), `${ad}: ${x}`); for (const x of hayir) assert.ok(!e.geciyor(x), `${ad}: ${x}`); }
});

test("kafes teli, metronomun sarkacı, yırtılan uçurtma, kırık kılıç, gaga maskesi ve adsız yuvarlak şey ana eşyadır (denetimin 152-155. turu)", () => {
  const ADAM = "A man of forty, wearing a plain grey coat", KADIN = "the widow, a woman of eighty with a bent back, wearing a black shawl";
  for (const [ad, tarif, dunya, evet, hayir] of [
    ["the birdcage", "a small round brass birdcage with a yellow canary inside", "A narrow street at night", ["A yellow head looks out between the bars.", "He presses the wire to his cheek."], ["He climbs over the wire fence."]],
    ["the metronome", "a wooden pyramid-shaped metronome with a brass arm", "An empty concert hall", ["The pendulum swings. One note, then another."], ["He counts his steps."]],
    ["the kite", "a large diamond kite made of old newspaper with a tail of colored rags", "A rooftop garden", ["The paper rips from corner to corner.", "He sticks it over the tear.", "The tail of rags snakes up into the gold."], ["She wipes a tear from his cheek."]],
    ["the sword", "a long steel sword with a brown leather grip", "A medieval smithy with a glowing forge", ["The knight throws two pieces of steel on the anvil.", "The two halves glow white and become one.", "He holds the grip out to her."], ["He tightens his grip on the rope."]],
    ["the bread", "a round dark loaf with a cracked crust", "A small stone kitchen with a wooden shelf", ["He breaks the dark loaf in half.", "The loaf cools by the window."], ["He pulls the loaf pan from the shelf.", "A loaf falls from the cart."]],
    ["the patchwork kite", "a large, rectangular sail of stitched red silk", "A windy hill above a village", ["The red sail climbs over the roofs."], ["The boats lower their sails."]],
    ["the cloth", "a small rectangular piece of soft white cotton", "A quiet kitchen", ["She folds the cloth."], ["He eats the last piece."]],
    ["the lantern", "a small brass ship lantern with green glass", "A stormy rocky coast", ["She climbs the stairs with the green glass swinging from her teeth."], ["He drinks a glass of water."]],
    ["the waterskin", "a round brown leather waterskin with a wooden plug", "A sandy desert at night", ["She pulls the plug with her teeth."], ["He lies down on the sand."]],
    ["the teddy bear", "a worn brown teddy bear with one button eye", "A bright operating room", ["Thread goes through fur, once, twice.", "She holds up the patient."], ["The patient sleeps in the next room."]],
    ["the coffee pot", "a small copper coffee pot with a long wooden handle", "A tiny coffeehouse, copper trays on the shelf", ["He pushes the copper deep into the sand.", "The foam climbs to the rim."], ["He lifts the copper tray from the shelf."]],
    ["the wristwatch", "a man's silver wristwatch with a cracked glass", "A narrow shop filled with wall clocks", ["The tiny wheel drops and rolls under the cupboard.", "It ticks. She closes her eyes."], ["Every clock on the wall strikes at the same time."]],
    ["the ice cream cone", "a tall cone with one white scoop on a long metal rod", "A seaside promenade", ["Quick as a cat, she snatches it from the rod."], ["She folds her arms and turns her back."]],
    ["the mask", "a white leather plague mask with a long curved beak", "A narrow medieval street in Venice", ["A frightened eye looks out at the beak.", "He takes off the bird face."], ["She pushes a warm loaf into his gloves."]],
    ["the red tile", "a square white tile with a raised red tulip", "A tile workshop in Iznik", ["Under it a tulip burns red."], ["A tulip grows by the door."]],
    ["the fishing net", "a wide green fishing net with cork floats", "A small harbor, a stone pier", ["He spreads the torn part over his knee.", "The last knot tightens. He holds it up."], ["He digs in the sand."]],
    ["the marble rose", "a white marble rose with thin curled petals", "A workshop with a tall window", ["His nose nearly touches the stone.", "The chisel frees the last petal."], ["He walks down the stone steps."]],
    ["the pocket watch", "a small golden pocket watch with an engraved swallow on the lid", "A narrow shop", ["A scratch runs through the wing."], ["He looks out of the window."]],
    ["the puppet", "a wooden puppet with a red hat and painted cheeks", "A small workshop", ["She holds a tiny arm against the shoulder."], ["She rests her arm on the table."]],
    ["the potato", "a small brown potato, lumpy and dusty", "A glass greenhouse on Mars", ["Then something round. She holds it up."], ["An alarm flashes."]],
  ]) { const e = anaNesne({ ad, tarif }, ADAM, "", [...evet, ...hayir], [KADIN], dunya); for (const x of evet) assert.ok(e.geciyor(x), `${ad}: ${x}`); for (const x of hayir) assert.ok(!e.geciyor(x), `${ad}: ${x}`); }
  // Eşya başka sahnede tanınıyorsa adsız "something cold" o değildir.
  const mektup = anaNesne({ ad: "the letter", tarif: "a folded yellow letter with a red wax stamp" }, ADAM, "", ["He takes out the letter and reads it.", "Something cold runs down his neck."], [], "A snowy village road");
  assert.ok(!mektup.geciyor("Something cold runs down his neck."));
});

test("at üstündeki polis, bigudili komşu ve sesiyle, patisiyle anılan yavru kedi filmin kişisidir; çocuklu filmde küçük olan çocuktur (denetimin 152-155. turu)", () => {
  const bak = (karakter, yanlar, sahneler) => {
    const y = yanKisiler({ ikinci: yanlar[0], ucuncu: yanlar[1] }, karakter, Object.keys(sahneler));
    for (const [x, beklenen] of Object.entries(sahneler)) assert.equal([y.ikinci?.geciyor(x) && "2", y.ucuncu?.geciyor(x) && "3"].filter(Boolean).join(), beklenen, x);
  };
  bak("A police horse named Storm, a black stallion with a white star on his forehead and a silver bridle", [{ ad: "the policewoman", tarif: "a woman of twenty-eight with a short black ponytail, wearing a navy uniform, a white helmet and tall black boots" }, { ad: "the runaway boy", tarif: "a boy of nine with a dirty face, wearing a grey hoodie, torn jeans and one sneaker" }], {
    "Hooves slip on the tracks. The officer pulls the reins, and sparks jump under the shoes. Medium wide shot, both of them whole in the frame.": "2",
    "Between two bins a kid sits with his knees pulled up. Medium wide shot, both of them in the frame.": "3",
  });
  bak("Three young musicians in their twenties: a bald drummer in a yellow shirt, a red-haired singer in a black dress and a long-haired guitarist in a denim jacket", [{ ad: "the neighbor", tarif: "a woman of sixty with curlers in her hair, wearing a flowered housecoat and pink slippers" }], {
    "The drummer hits a cooking pot. Wide shot, all three of them whole in the frame.": "", "The door flies open. The woman in curlers raises a broom. Medium wide shot, all four of them in the frame.": "2",
    "She turns the broom around and plays it like a guitar. Wide shot, all four of them in the frame.": "2",
  });
  const KEDI = { ad: "the kitten", tarif: "a tiny grey kitten with big green eyes and a thin tail" };
  bak("A sumo wrestler of twenty-nine, a huge man with a black topknot and a calm face, wearing only a dark blue belt", [{ ad: "the cleaner", tarif: "a tiny woman of seventy-five with a bent back, wearing a grey work jacket, grey trousers and white socks" }, KEDI], {
    "The giant stamps his foot, and dust rises. Something squeaks under the bench. Wide shot, the whole man in the frame.": "3", "He holds out a finger as thick as a sausage. A paw touches it. The cleaner puts down her bucket.": "2,3",
    "The little one sleeps in his hair. She brings him tea on tiptoe.": "2,3", "The door squeaks. He looks up.": "",
  });
  bak("A carpenter of forty, a broad man with a brown beard, wearing a canvas apron", [{ ad: "the son", tarif: "a boy of six with red hair, wearing a green sweater" }, KEDI], { "The little one laughs and claps.": "2" });
});

test("aksanlı İngilizce ad harfini yitirmez, tarifi sahnesine girer; sızmış Türkçe metin yine tanınır (denetim, 2 Ocak)", () => {
  const esi = { ad: "the fiancée", tarif: "a young woman of twenty-six with long black hair, wearing a pale café-brown coat, a white scarf and brown boots" };
  const kol = { ad: "the soufflé dish", tarif: "a small white porcelain soufflé dish with a chipped blue rim" };
  const sahneler = [
    "He hauls the wooden rowboat down the wet slipway, boots digging into the stones, shoulders heaving",
    "He pulls the fiancée over the side of the boat with both arms, back bending hard",
    "He lifts the soufflé dish out of the crate and holds it against his chest with both hands",
    "He wraps his jacket around the fiancée on the quay, arms closing tight around her shoulders",
  ];
  const p = olc(paket(sahneler, { ikinci: esi, ucuncu: null, nesne: kol }));
  assert.deepEqual(yanlari(p), ["", "fiancee", "", "fiancee"]);
  assert.match(p.sahneler[2].prompt, /Key object: the souffle dish, a small white porcelain souffle dish/);
  for (const x of p.sahneler) assert.doesNotMatch(x.prompt, /[^\u0000-\u024f]|[éèêñç]/);
  // Türkçe harfli görüntü metni İngilizce sayılmaz.
  assert.equal(olc(paket(["Yaşlı balıkçı sandalı iskeleden aşağıya doğru iter ve kürekleri sıkıca kavrar", ...sahneler.slice(1)], { ikinci: esi, ucuncu: null })), null);
});

test("topu, kılıcın ağzı, piyanonun tuşu, güveç kabı ve kuklanın figürü ana eşyadır; koli müzik kutusu değildir, karganın kısa tarifi düşmez (denetimin 156-171. turu)", () => {
  const ADAM = "A man of forty, wearing a plain grey coat", KIZ = "the girl, a girl of nine with two braids, wearing a yellow dress";
  for (const [ad, tarif, dunya, evet, hayir] of [
    ["the basketball", "an old orange basketball with a worn grey patch", "An outdoor court, a bent hoop", ["He bounces the ball once."], ["He ties his shoe."]],
    ["the fencing foil", "a thin silver fencing foil with a red leather grip", "A wooden fencing hall", ["The blade bends against the girl's shoulder."], ["She opens the tall window."]],
    ["the grand piano", "a black grand piano with a long scratch on its side", "An empty concert hall", ["He props up the lid and leans inside.", "The girl lays her hands on the keys.", "He plucks the bare strings.", "Every chord makes the red seats tremble."], ["The girl picks up the house keys.", "He closes the lid of his toolbox."]],
    ["the soufflé", "a golden cheese soufflé in a white ramekin", "A small restaurant kitchen", ["He carries the ramekin to the table."], ["He wipes the counter."]],
    ["the propeller", "a large wooden propeller with a splintered tip", "A grass airfield", ["He runs his thumb over the splintered tip.", "He saws the other blade to the same length."], ["He pulls his goggles down."]],
    ["the fish soup", "a big dented pot of fish soup", "A harbor quay at dusk", ["He sets the pot down between them."], ["He coils the rope."]],
    ["the compass", "a cracked brass compass", "A foggy mountain ridge", ["The needle spins and stops."], ["He pulls his hood up."]],
    ["the gauntlet", "a heavy steel gauntlet with a dent in the knuckles", "A smithy with a glowing forge", ["The steel rings against the anvil."], ["He unbuttons his coat."]],
    ["the puppet", "a leather phoenix puppet with red and gold feathers", "A small shadow theater", ["The phoenix stumbles across the screen."], ["He blows out the lamp."]],
    ["the puppet", "a grey sock puppet with two button eyes", "A hospital room", ["He pulls a sock over his hand.", "The sock bows to the girl."], ["He sits on the edge of the bed."]],
    ["the mural", "a mural of a running white horse on a grey wall", "A narrow street at night", ["A horse's neck appears under his brush."], ["He climbs down the ladder."]],
    ["the gavel", "a dark wooden gavel", "A courtroom with high windows", ["He lifts the gavel and waits."], ["He closes the file."]],
    ["the music box", "a small round music box of dark wood with a brass key", "An almost empty apartment", ["The box plays three notes."], ["The mover tapes the last box shut.", "He carries the cardboard box down the stairs.", "He stacks another box by the door."]],
  ]) { const e = anaNesne({ ad, tarif }, ADAM, "", [...evet, ...hayir], [KIZ], dunya); for (const x of evet) assert.ok(e.geciyor(x), `${ad}: ${x}`); for (const x of hayir) assert.ok(!e.geciyor(x), `${ad}: ${x}`); }
  const bak = (yanlar, sahneler) => { const y = yanKisiler({ ikinci: yanlar[0], ucuncu: yanlar[1] }, ADAM, Object.keys(sahneler)); for (const [x, beklenen] of Object.entries(sahneler)) assert.equal([y.ikinci?.geciyor(x) && "2", y.ucuncu?.geciyor(x) && "3"].filter(Boolean).join(), beklenen, x); };
  bak([{ ad: "the raven", tarif: "a large glossy black raven" }], { "The raven lands on the railing.": "2", "He climbs the stairs alone.": "" });
  bak([{ ad: "the seagull", tarif: "a large white seagull with grey wings, a yellow beak and one missing toe" }, { ad: "the boy", tarif: "a boy of eight with freckles, wearing a blue sweater" }], { "The gull lands on the edge of the boat.": "2", "The boy laughs and throws a fish.": "3" });
  assert.equal(yanKisiler({ ikinci: { ad: "the man", tarif: "a tall old man" } }, ADAM, ["The man waves."]).ikinci, null);
});

test("kareye adı yazılmadan giren hayvan, müşteri ve yabancı kendi kişisidir; yer sözünden sonraki 'she' tek kadındır (denetimin 236-240. turu)", () => {
  const bak = (karakter, [ikinci, ucuncu], sahneler) => { const y = yanKisiler({ ikinci, ucuncu }, karakter, Object.keys(sahneler)); for (const [x, beklenen] of Object.entries(sahneler)) assert.equal(`${y.ikinci.geciyor(x) ? "2" : ""}${y.ucuncu?.geciyor(x) ? "3" : ""}`, beklenen, x); };
  const ADAM = "A man of sixty with a grey beard, wearing a brown coat", KADIN = "A woman of thirty with a black bob, wearing a mustard raincoat";
  const hakem = { ad: "the referee", tarif: "a young woman of thirty with a blonde ponytail, wearing a striped shirt" }, kaz = { ad: "the goose", tarif: "a big white goose with an orange beak" };
  bak(ADAM, [hakem, kaz], { "He opens the bag.": "", "What comes out is white, offended, and louder than the crowd.": "3", "What comes out is a surprise.": "" });
  bak(ADAM, [kaz], { "He opens the bag.": "", "Nobody has bitten him so politely, and the whistle belongs to someone else.": "2", "Nobody has seen the goal.": "" });
  bak(KADIN, [{ ad: "the pigeon", tarif: "a grey pigeon with one white wing feather" }], { "She looks up at the wire.": "", "Tangled, tired, one wing out.": "2", "She counts the steps.": "" });
  bak(KADIN, [{ ad: "the fox", tarif: "a thin red fox with a white tail tip" }], { "She closes the hen house.": "", "On the wall sits somebody red.": "2", "Something red falls from the roof.": "", "Somebody red haired walks by.": "" });
  bak(ADAM, [{ ad: "the deer", tarif: "a young brown deer with short antlers" }], { "He drives through the forest.": "", "Two eyes on the other side of the road.": "2", "He switches off the lamps.": "" });
  bak(ADAM, [{ ad: "the tourist", tarif: "a tall woman of forty in a yellow dress, a camera around her neck" }], { "He sets the table.": "", "Today only one customer has come, with a camera.": "2", "One customer with an umbrella waits.": "" });
  bak(ADAM, [{ ad: "the stranger", tarif: "a tall woman of forty in a wet black coat" }, { ad: "the dog", tarif: "a small brown dog" }], { "He lights the lamp.": "", "Somebody has come in with the storm.": "2", "The dog barks.": "3" });
  bak(ADAM, [{ ad: "the granddaughter", tarif: "a girl of eight with red braids, wearing a blue dress" }], { "He repairs the clock.": "", "On the last step she turns around.": "2", "Behind the old wooden counter she counts the coins.": "2", "In the morning he opens the shop.": "" });
  assert.equal(anaNesne({ ad: "the triangle", tarif: "a steel bar bent into three sides, hanging on a white string" }, ADAM, "", ["The steel turns on its string."]).geciyor("The steel turns on its string."), true);
});

test("adı değil tarifi anılan yan kişi ve yeni doğan hayvan kendi sahnesinde tanınır (denetimin 241-242. turu)", () => {
  const bak = (karakter, [ikinci, ucuncu], sahneler) => { const y = yanKisiler({ ikinci, ucuncu }, karakter, Object.keys(sahneler)); for (const [x, beklenen] of Object.entries(sahneler)) assert.equal(`${y.ikinci.geciyor(x) ? "2" : ""}${y.ucuncu?.geciyor(x) ? "3" : ""}`, beklenen, x); };
  const COBAN = "A shepherd of sixty with a grey beard, wearing a brown felt coat", KADIN = "A woman of thirty with a black bob, wearing a mustard raincoat";
  const kuzu = { ad: "the lamb", tarif: "a small white lamb with a black face" }, tay = { ad: "the foal", tarif: "a newborn brown foal with a white star on its forehead and long thin legs" };
  bak(COBAN, [kuzu], { "He digs into the snow.": "", "It comes out backwards, furious and alive.": "2", "Across his shoulders it weighs nothing.": "2", "It comes out of the chimney in grey rings.": "" });
  bak(KADIN, [tay], { "She kneels in the straw.": "", "It comes out with the sound of a cork.": "2", "Only the star is still dry.": "2" });
  bak(KADIN, [tay], { "She walks across the field.": "", "She counts every star above the barn.": "", "The star is bright tonight.": "" });
  bak(COBAN, [{ ad: "the dog", tarif: "a small black and white terrier with a torn ear" }], { "He opens the gate.": "", "The terrier sits down in front of it.": "2", "He buys a terrier's collar.": "" });
  // Kahramanın kendisi de aynı cinstense cins adı kimseyi göstermez.
  bak("A brown terrier with a short tail", [{ ad: "the pup", tarif: "a small white terrier with a black ear" }], { "He runs across the yard.": "", "The terrier digs under the fence.": "" });
  const bilgin = { ad: "the astronomer", tarif: "a tall man of seventy with a white beard, wearing a white silk robe" }, usta = { ad: "the smith", tarif: "a broad man of forty with a black beard, wearing a leather apron" };
  bak(KADIN, [bilgin, usta], { "She lifts the lamp.": "", "\"Look up,\" says the one in white silk.": "2", "The one in the leather apron shakes his head.": "3", "The one in red boots is missing.": "" });
  bak(KADIN, [bilgin, { ...usta, tarif: "a broad man of forty in a white silk shirt" }], { "She lifts the lamp.": "", "The one in white silk bows.": "" });
});

test("yalnız 'it' diye anılan ana eşya: açılan kitap, taranan dal ve fırından çıkan kadran eşyanın karesidir; duman ve ses değildir (denetimin 241-242. turu)", () => {
  const ADAM = "An old man in his 70s, grey beard, wearing a brown apron";
  const kartlar = (nesne, sahneler) => paketDogrula(paket(undefined, { ikinci: null, ucuncu: null, kurgu: {}, karakter: ADAM, dunya: "A small wooden workshop with a long bench, warm lamp light. The bench lies on the left, the door stands on the right", nesne, sahneler: sahneler.map((prompt, i) => ({ olay: `Yaşlı adam işini sürdürür ${i}.`, seslendirme: "Bir şey oldu.", yer: "", prompt: `${prompt} Medium shot.` })) }), 3, TARZLAR.sinematik, "yaşlı adam").sahneler.map((x) => (/Key object:/.test(x.prompt) ? 1 : 0)).join("");
  assert.equal(kartlar({ ad: "the almanac", tarif: "a thick old almanac with a green cloth cover" }, ["He walks to the bench, shoulders low.", "He opens it where it falls open by itself.", "He smiles at the door, shoulders loose."])[1], "1");
  assert.equal(kartlar({ ad: "the enamel dial", tarif: "a round white enamel dial with black numbers" }, ["He walks to the bench, shoulders low.", "He bends over the kiln; when it comes out it is orange.", "He smiles at the door, shoulders loose."])[1], "1");
  assert.equal(kartlar({ ad: "the olive tree", tarif: "a gnarled old olive tree with silver leaves" }, ["He walks to the bench, shoulders low.", "He combs it from top to bottom.", "He smiles at the door, shoulders loose."])[1], "1");
});

test("işiyle anılan kahraman kendi cümlesinde 'He' olur, yan kişinin cümlesinden sonra iş adı kalır; iş tarife de yazılır (366. deneme)", () => {
  const REHBER = "A man in his late 30s, athletic build, short dark hair, wearing a cobalt blue running shirt and grey shorts";
  const film = (kahraman) => paketDogrula(paket(undefined, { karakter: REHBER, ikinci: { ad: "the blind athlete", tarif: "a man in his 20s with a shaved head, wearing a black blindfold and a white tank top" }, ucuncu: null, kurgu: { kahraman }, dunya: "An outdoor stadium under a pale sky. The red running track lies on the left, the white bleachers stand on the right", sahneler: [
    "The guide and the blind athlete run side by side toward the finish line. The guide's jaw is set. Three-quarter front tracking shot showing the whole face, eye-level, moving at running speed.", "He winces in sudden pain. The guide trips on the track edge and his ankle twists. Medium shot.", "The blind athlete slows down. The guide pushes forward, teeth clenched. Medium shot.",
  ].map((prompt, i) => ({ olay: ["Rehber ve atlet yan yana koşar.", "Rehberin ayağı burkulur.", "Rehber ipi bırakmadan koşar."][i], seslendirme: SOZLER[i], yer: "", ara: "", prompt })) }), 3, TARZLAR.sinematik, "Görmeyen atletin rehberi ipi bırakmıyor").sahneler.map((x) => x.prompt);
  const [bir, iki, uc] = film("atletin rehberi");
  assert.match(bir, /^A man in his late 30s, a guide, athletic build/); assert.match(bir, /He and the blind athlete run side by side/); assert.match(bir, /His jaw is set/); assert.match(bir, /showing both whole faces/);
  assert.match(iki, /He winces in sudden pain\. He trips on the track edge/); assert.match(uc, /The blind athlete slows down\. The guide pushes forward/);
  // İş emrinde kahraman başka biriyse (koşan iki atlet) rehber üçüncü bir kişidir, dokunulmaz.
  assert.match(film("iki atlet")[1], /The guide trips on the track edge/);
});
