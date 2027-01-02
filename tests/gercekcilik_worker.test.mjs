// Gerçekçi tarzda kare modelini çizgi filme kaydıran sözler: boya gibi gök, parlak renk, yarısı simsiyah yüz.
import assert from "node:assert/strict";
import { readFileSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { pathToFileURL } from "node:url";
import { penceresiz, cikistakiGok, boyasiz, gercekGok, gokIstendi, gunessiz, gunessizSahne, hayaletsiz, kapaliGok, sadeUfuk, tarzIsigi, yeraltiGok, yumusakGolge } from "../video/telegram/gercekcilik.js";
import { TARZLAR } from "../video/telegram/tarz.js";

const KAYNAK = new URL("../video/telegram/cloudflare_worker.js", import.meta.url);
const kopya = join(tmpdir(), `gercekcilik_worker_${process.pid}.mjs`);
writeFileSync(kopya, readFileSync(KAYNAK, "utf8").replace(/from "\.\//g, `from "${new URL("./", KAYNAK).href}`) + "\nexport { goruntuIstegi, hikayeIstegi, konununAraci, paketDogrula, sesKusurlari };\n");
const { goruntuIstegi, hikayeIstegi, konununAraci, paketDogrula, sesKusurlari } = await import(pathToFileURL(kopya).href).finally(() => rmSync(kopya, { force: true }));

const ADAM = "A lean man in his early forties with short dark hair, brown eyes, a vivid crimson wool scarf, a sand-colored linen coat, dark trousers and worn leather boots";
const DUNYA = "Endless dunes of cracked ochre sand stretch under a blazing orange sky, a dry clay basin lies on the left, a weathered wooden crate stands on the right, midday heat haze";
const paket = (ek = {}, sahne = {}) => ({
  baslik: "Göçebe suyu nasıl buldu?", aciklama: "Çölde kalan göçebe suyun izini sürer. Sizce nereye gidiyor?", ilk_yorum: "Siz olsanız hangi yöne giderdiniz?",
  karakter: ADAM, ikinci: null, nesne: null, dunya: DUNYA, anlatici: "erkek",
  sahneler: ["He digs into the dry clay with both hands, shoulders heaving", "He runs down the long dune, boots sliding in the sand", "He drags the crate across the clay, back bending hard"].map((x) => ({
    yer: "", ara: "", seslendirme: "Göçebe suyun kokusunu aldı ve durmadan kazdı!",
    prompt: `${x}. His vivid crimson wool scarf whips under the blazing orange sky. Side light strikes from the left, half of his face in deep shadow. Waist-up medium tracking shot, 35mm lens.`, ...sahne,
  })),
  ...ek,
});
const olc = (p, tarz = "sinematik", konu = "Göçebe çölde su arar", istek) => {
  const x = paketDogrula(p, p.sahneler.length, TARZLAR[tarz], konu, istek);
  return { ...x, metin: x.sahneler.map((s) => s.prompt).join("\n") };
};

test("gerçekçi tarzda gök boyanmaz, renk abartısı düşer, gölgedeki yüz yarısı görünür; kusur doğmaz", () => {
  for (const tarz of ["sinematik", "doga", "mitoloji", "western"]) {
    const { metin, kusurlar } = olc(paket(), tarz);
    assert.ok(!/blazing|vivid|orange|deep shadow/i.test(metin), metin);
    assert.ok(metin.includes("under a pale hazy blue sky") && metin.includes("under the blue sky") && metin.includes("half of his face in soft open shade"), metin);
    assert.ok(metin.includes("a crimson wool scarf") && metin.includes("His crimson wool scarf whips"), metin);
    assert.ok(!kusurlar.some((k) => /gökyüzü|vakit/.test(k)), String(kusurlar));
  }
});

test("gün batımında renk ufka iner; kızıl gezegende, neon şehirde, çizilen görünümde ve Mert göğü kendisi istediğinde gök yazıldığı gibi kalır", () => {
  assert.match(olc(paket({ dunya: DUNYA.replace("midday heat haze", "sunset") })).metin, /under a pale sky with a soft orange glow on the horizon[\s\S]*under the sky\./);
  assert.match(olc(paket({ dunya: DUNYA.replace("Endless dunes", "Endless dunes of Mars") })).metin, /under an orange sky/);
  assert.match(olc(paket(), "neon").metin, /vivid crimson wool scarf[\s\S]*under a blazing orange sky|under a blazing orange sky[\s\S]*vivid crimson/);
  assert.match(olc(paket(), "anime").metin, /blazing orange sky[\s\S]*half of his face in deep shadow/);
  assert.match(olc(paket(), "sinematik", "Göçebe turuncu gökyüzünün altında su arar").metin, /orange sky/);
  // Yerel yapay zekânın gün batımı hikâyesi: konu yalnız vakti söylüyor, gök yine boyanıyordu.
  const batan = paket({ dunya: "Exterior of a high stone windmill platform, dry grassy ground. The broken blade lies on the left, the windmill stands on the right. Sunset sky with deep orange and bruised purple hues, heavy winds whipping through the grass" });
  batan.sahneler[2].prompt = "She ties the rope to the blade, shoulders heaving. The windmill stands tall against the purple horizon. Waist-up medium tracking shot, 35mm lens.";
  const aksam = olc(batan, "sinematik", "Yaşlı kadın gün batımında kopan yel değirmeni kanadını bağlar").metin;
  assert.match(aksam, /Sunset sky, pale with a soft orange glow on the horizon, heavy winds[\s\S]*stands tall against the horizon\./);
  assert.ok(!/purple|deep orange/i.test(aksam), aksam);
  assert.match(olc(batan, "sinematik", "Yaşlı kadın mor gökyüzü altında kanadı bağlar").metin, /bruised purple hues[\s\S]*purple horizon/);
  // Tek sahnesi değişen işte kahraman ve dünya öteki sahnelerle aynı kalır.
  assert.match(olc(paket(), "sinematik", "Göçebe çölde su arar", "koşsun").metin, /vivid crimson wool scarf, a sand-colored[\s\S]*under a blazing orange sky/);
});

test("göğün rengini istemek başka, gün batımını ya da göğü yalnız anmak başkadır", () => {
  for (const x of ["kızıl gökyüzü altında koşar", "gök mora döner", "mor bir gökyüzünde uçar", "gökyüzü alev alev", "gökyüzü kan kırmızı", "gökkuşağı peşinde", "gökyüzü turuncuya döner", "ufuk kıpkırmızı olur", "kuzey ışıkları altında", "a red sky over the sea"]) assert.ok(gokIstendi(x), x);
  for (const x of ["gün batımında kopan kanadı bağlar", "gökyüzünden düşen dev altın balık", "gökdelenin tepesinde kırmızı balon", "gün batımında sarı montlu kız", "yıldızlı gökyüzü altında uyur", "gökyüzünün altından geçer", "gün batarken kırmızı fener yakar"]) assert.ok(!gokIstendi(x), x);
  assert.equal(gercekGok("orange and purple hues fill the sky, sunset"), "the sky is pale with a soft orange glow on the horizon, sunset");
  assert.equal(sadeUfuk("a tower against a deep orange horizon, a blue horizon"), "a tower against a horizon, a blue horizon");
  assert.equal(sadeUfuk("He walks to the red horizon", "The dusty plain of Mars"), "He walks to the red horizon");
});

test("son sözde anılan ama orada olmayan kişi gerçek filmde hayalet diye çizilmez; hayalet istenen konuda ve fantastikte kalır", () => {
  const SU = "He cups the cool water to his face, splashing it on his dry skin. The water flows over his chin and onto the tunic. The grandfather's spirit appears faintly in the shimmering reflection of the water. His eyes close in relief. High-angle medium shot, slow push-in.";
  const p = { ikinci: { ad: "the grandfather", tarif: "a spectral figure in a faded white linen robe, with long silver hair" }, sahneler: [{ prompt: "He runs to the well. Dust flies. He kneels." }, { prompt: SU }] };
  const x = hayaletsiz(p, TARZLAR.sinematik, "göçebe çölde su arar");
  assert.equal(x.ikinci, null);
  assert.ok(!/grandfather|spirit/.test(x.sahneler[1].prompt) && x.sahneler[1].prompt.includes("onto the tunic. His eyes close"), x.sahneler[1].prompt);
  assert.equal(x.sahneler[0], p.sahneler[0]);
  assert.equal(hayaletsiz({ ...p, ikinci: null }, TARZLAR.noir, "göçebe su arar").sahneler[1].prompt, x.sahneler[1].prompt);
  for (const [tarz, konu] of [["sinematik", "dedesinin ruhu göçebeye yol gösterir"], ["sinematik", "evdeki hayalet"], ["sinematik", "Perili köşkte bir gece"], ["korku", "eski eve musallat olan şey"], ["korku", "cinli değirmen"], ["sinematik", "ruhlar kuyuda konuşur"], ["fantastik", "göçebe su arar"], ["mitoloji", "göçebe su arar"]]) assert.equal(hayaletsiz(p, TARZLAR[tarz], konu), p, konu);
  for (const konu of ["perişan göçebe su arar", "ruhsatsız maden", "cinayeti çözen dedektif", "cinsi bilinmeyen köpek", "periskoptan bakan kaptan"]) assert.equal(hayaletsiz(p, TARZLAR.sinematik, konu).ikinci, null, konu);
  // Etten kemikten kişi ve benzeyen sözler yerinde kalır; kişi başka cümlede iş yapıyorsa senaryoya dokunulmaz.
  for (const c of ["The ghost crab runs over the sand.", "She sets the spirit level on the beam.", "The team spirit is high.", "A translucent jellyfish floats by the boat."]) {
    const y = { ikinci: { ad: "the grandfather", tarif: "a man in his seventies with a white beard" }, sahneler: [{ prompt: `He runs. ${c} The grandfather waves. He stops. Medium shot.` }] };
    assert.deepEqual(hayaletsiz(y, TARZLAR.sinematik, "göçebe su arar"), y, c);
  }
  const isli = { ...p, sahneler: [{ prompt: "He pulls the rope while the grandfather holds the lamp. Dust flies. He kneels. Medium shot." }] };
  assert.deepEqual(hayaletsiz(isli, TARZLAR.sinematik, "göçebe su arar"), isli);
});

test("kar fırtınasında ve gecede tarzın güneşi, kırda pencere ışığı, metro tünelinde gökyüzü yazılmaz", () => {
  const isik = (tarz, dunya, konu, istek) => olc(paket({ dunya }), tarz, konu, istek).metin;
  const TIPI = "A steep rocky cliffside during a heavy blizzard. The jagged precipice lies on the left, the snowy valley stands on the right. The sky is slate grey, thick snow swirling in the wind";
  assert.ok(!/sunlight/.test(isik("macera", TIPI)) && isik("macera", TIPI).includes("sweeping natural landscape, motivated natural light, true-to-life colors"));
  assert.match(isik("macera", TIPI, "Göçebe çölde su arar", "koşsun"), /warm natural sunlight/);
  assert.match(isik("macera", DUNYA), /warm natural sunlight/);
  assert.match(isik("macera", "Interior of a vast stone chamber with cracked mosaics. The column lies on the left, the arch stands on the right"), /adventure film frame, motivated natural light, true-to-life colors/);
  assert.doesNotMatch(isik("western", DUNYA.replace("midday heat haze", "at night")), /desert sunlight/);
  assert.equal(tarzIsigi(TARZLAR.macera.gorsel, "A snowy valley under a clear blue sky"), TARZLAR.macera.gorsel);
  // Eski kentin sokağında uçsuz bucaksız manzara istenmez; kıyı kasabasında, dağın eteğindeki kentte istenir.
  assert.doesNotMatch(tarzIsigi(TARZLAR.macera.gorsel, "A narrow cobbled street in an ancient city, tall sandstone walls. The gate stands on the right"), /landscape/);
  assert.match(tarzIsigi(TARZLAR.macera.gorsel, "A narrow cobbled street in an ancient city, tall sandstone walls. The gate stands on the right"), /film frame, warm natural sunlight/);
  for (const d of ["A town square below snowy mountains", "A dirt road through a wheat field, the city far on the horizon"]) assert.match(tarzIsigi(TARZLAR.macera.gorsel, d), /sweeping natural landscape/, d);
  assert.doesNotMatch(tarzIsigi(TARZLAR.tarih.gorsel, "A wide battlefield, grey sky"), /window/);
  // Yazar tarzın sözünü yer cümlesine kopyalıyor: sisli nehirde kayığın içinde ateş yanıyordu (31 Aralık 21:00 videosu, denetim).
  assert.doesNotMatch(TARZLAR.tarih.gorsel, /window|fire|candle|hearth/);
  // Soğuk renkli dünyada yüze sıcak ışık vurmaz; serin esinti ışık değildir, sıcak lamba ve açık gök kalır.
  for (const d of ["A rocky shore under a pale grey morning sky. Misty with soft, diffused natural light and a muted blue-grey color palette", "Twilight sky with a soft pink glow, dim blue light casting long shadows", "Thin ice under a pale grey winter sky. Soft, diffused daylight with a cool, desaturated palette"]) assert.match(tarzIsigi(TARZLAR.duygu.gorsel, d), /soft natural light/, d);
  for (const d of ["A garden with a cool light breeze", "A misty pier in cool blue light, amber lamps on the posts", "A street at dusk, cold blue light, windows glowing with candlelight", "A camp in cold blue light, firelight on the tents", "A square in cool blue light and lamplight", "A meadow under a clear blue sky, cool light"]) assert.equal(tarzIsigi(TARZLAR.duygu.gorsel, d), TARZLAR.duygu.gorsel, d);
  const ten = (stil, konu = "Yaşlı kadın bahçede kedisini arar", yuz = "with deeply wrinkled sun-kissed skin and silver hair tied in a loose bun") => { const y = paket({ karakter: `A woman in her late 70s, petite and frail, ${yuz}, wearing a long wool cardigan and grey trousers` }); return olc(y, stil, konu).karakter; };
  assert.match(ten("duygu"), /deeply wrinkled tanned skin/);
  assert.match(ten("anime"), /sun-kissed skin/);
  assert.match(ten("duygu", undefined, "with pale skin and sun-kissed blonde hair in a loose bun"), /with pale skin and blonde hair in a loose bun/);
  assert.match(ten("duygu", undefined, "with sun-kissed, freckled cheeks and grey hair"), /with tanned, freckled cheeks and grey hair/);
  // "Bruised slate grey" gök de kapalıdır (49. deneme); aralığından güneş süzülen bulutlu gök kalır.
  assert.match(tarzIsigi(TARZLAR.macera.gorsel, "A cobblestone street. The sky is a heavy, bruised slate grey, filled with thick clouds"), /motivated natural light/);
  for (const d of ["A gorge. The sky is a heavy grey sky with gaps. Warm natural sunlight filters through", "A gorge under a pale grey sky with bright gaps in the clouds", "A dark pine forest, blue sky above"]) assert.equal(tarzIsigi(TARZLAR.macera.gorsel, d), TARZLAR.macera.gorsel, d);
  // Fırtınalı kıyıda duygu tarzının sıcak ışığı göğün ışığıyla çelişir; içeride, lambanın yanında ve açık havada kalır.
  assert.match(tarzIsigi(TARZLAR.duygu.gorsel, "Stormy rocky coastline with black basalt stones. A heavy grey sky with driving rain. Dim, cool natural light"), /handheld movement, soft natural light, natural skin tones/);
  assert.match(tarzIsigi(TARZLAR.duygu.gorsel, "Black basalt rocks and wet pebbles. The sky is a heavy, bruised charcoal grey. Dim, moody twilight light"), /soft natural light/);
  for (const d of ["Interior of a workshop, a stormy sky outside the window", "A stormy harbor under a heavy grey sky, warm lamps on the pier", "A quiet village garden in the afternoon", "A dark alley under a leaden sky at sunset", "A dark pine forest, blue sky above", "A dark pine forest under a pale sky", "A field, the sky above heavy stone walls"]) assert.equal(tarzIsigi(TARZLAR.duygu.gorsel, d), TARZLAR.duygu.gorsel, d);
  for (const d of ["Interior of a stone hall", "A camp by the river, a campfire burns"]) assert.equal(tarzIsigi(TARZLAR.tarih.gorsel, d), TARZLAR.tarih.gorsel);
  const TUNEL = "Interior of a dark concrete metro tunnel. The rising water lies on the left, the rusted iron valve stands on the right. Midnight, pitch black sky visible through a distant vent, heavy mist drifting through the air";
  assert.equal(yeraltiGok(TUNEL), TUNEL.replace("pitch black sky visible through a distant vent, ", ""));
  assert.ok(!/\bsky visible/.test(isik("korku", TUNEL)));
  for (const d of ["A cave mouth above the sea, grey sky, waves", "A stone tunnel under a hill, blue sky, grass", "A tall lighthouse, grey sky"]) assert.equal(yeraltiGok(d), d);
});

test("tarifi tek sahnede geçen köpek ikinci kişi olur ve her sahnede aynı çizilir; tarifi hiç yazılmadıysa hazır tarif gelir, hazırı yoksa kusurdur", () => {
  const KONU = "Fırıncı kadın sabah yağmurunda sokak köpeğinin peşinden koşar";
  const kopekli = (tarif) => {
    const p = paket();
    p.sahneler[1].prompt = `She pushes through the narrow passage, shoulders heaving. The lead dog,${tarif} scurries away from the heavy bins. Waist-up medium tracking shot, 35mm lens.`;
    p.sahneler[2].prompt = "She wraps the dog in her blue apron, back bending hard. The dog's collar features a small metal tag with the bakery's name engraved. Waist-up medium tracking shot, 35mm lens.";
    return p;
  };
  const KUSUR = "ikinci kişi var ama ikinci alanında tarifi yok";
  const x = olc(kopekli(" a scruffy terrier with wet matted brown fur,"), "duygu", KONU);
  const [bir, iki, uc] = x.sahneler.map((s) => s.prompt), CUMLE = "Second character: the dog, a scruffy terrier with wet matted brown fur.";
  assert.ok(!bir.includes("Second character") && iki.includes(CUMLE) && uc.includes(CUMLE), iki);
  assert.ok(iki.includes("The dog scurries away") && !x.kusurlar.includes(KUSUR), String(x.kusurlar));
  assert.ok(uc.includes("features a small metal tag.") && !/engraved/.test(uc), uc);
  const hazir = olc(kopekli(""), "duygu", KONU);
  assert.ok(!hazir.kusurlar.includes(KUSUR) && hazir.sahneler.slice(1).every((s) => s.prompt.includes("Second character: the dog, a medium-sized brown dog with floppy ears and a white chest.")));
  const vasak = kopekli("");
  vasak.sahneler.forEach((s) => (s.prompt = s.prompt.replace(/\bdog\b/g, "lynx")));
  assert.ok(olc(vasak, "duygu", "Fırıncı kadın sabah yağmurunda vaşağın peşinden koşar").kusurlar.includes(KUSUR));
  // Küçük robot da öyledir: "the robot's casing" onu gösterir, "the robot's toolbox" göstermez.
  const robotlu = (son) => { const p = paket(); p.sahneler[1].prompt = "She braces the pipe while the small robot thrusts its arm into the tear. Waist-up medium tracking shot, 35mm lens."; p.sahneler[2].prompt = `${son} Waist-up medium tracking shot, 35mm lens.`; const x = olc(p, "bilimkurgu", "Mühendis küçük robotuyla sızan boruyu kapatır"); assert.ok(!x.kusurlar.includes(KUSUR)); return /Second character: the robot, a knee-high dented grey steel robot/.test(x.sahneler[2].prompt); };
  assert.ok(robotlu("She leans hard against the small robot's casing, shoulders shaking.") && !robotlu("She drags the robot's toolbox across the floor, back bending hard."));
  // Tek sahnesi değişen işte yeni kişi uydurulmaz. Konuda geçmese de yazarın kendisinin tarif ettiği köpek ikinci kişidir, tarifsizi değildir.
  assert.doesNotMatch(olc(kopekli(" a scruffy terrier with wet matted brown fur,"), "duygu", KONU, "koşsun").metin, /Second character/);
  assert.match(olc(kopekli(" a scruffy terrier with wet matted brown fur,"), "duygu", "Fırıncı kadın yağmurda koşar").metin, /Second character: the dog, a scruffy terrier dog with wet matted brown fur/);
  assert.doesNotMatch(olc(kopekli(""), "duygu", "Fırıncı kadın yağmurda koşar").metin, /Second character/);
});

test("avlu ve meydan iç mekân sayılmaz; eşyanın yazısı düşer, eşya kalır; ufkun ışığı iki renk olmaz", () => {
  const dunyali = (dunya) => olc(paket({ dunya })).metin;
  assert.match(dunyali("Interior of a stone castle courtyard, cobblestone floor. The well lies on the left, the gate stands on the right. Grey sky, midday"), /\. A stone castle courtyard, cobblestone floor/);
  assert.match(dunyali("Interior of a large earthen pit, the ground is thick with straw. The mud lies on the left, the wooden frames stand on the right. Grey sky, midday"), /\. A large earthen pit, the ground/);
  assert.match(dunyali("Interior of a narrow desert canyon, red sandstone walls, midday"), /\. A narrow desert canyon, red sandstone/);
  for (const ic of ["Interior of a dark mine pit, wooden beams, midday", "Interior of a cave overlooking a canyon, wet stone, midday", "Interior of a quarry office, metal desks, midday", "Interior of a garden shed, wooden shelves, midday", "Interior of a quiet courthouse, oak benches, midday", "Interior of a small bakery overlooking the town square, wooden shelves, midday", "Interior of a cozy room facing the garden, oak table, midday"]) assert.ok(dunyali(ic).includes(ic.split(",")[0]), ic);
  const yazili = paket();
  yazili.sahneler[0].prompt = "He digs up a silver ring engraved with his father's initials, shoulders heaving. A sign with red words painted on the wall shakes. Waist-up medium tracking shot, 35mm lens.";
  assert.match(olc(yazili).metin, /digs up a silver ring, shoulders heaving\. A sign shakes\./);
  assert.match(olc(paket({ karakter: "A man in his late seventies with a short silver beard and brown eyes. He wears a long beige linen shirt, dark wool trousers and worn brown leather boots. His single distinctive item is a cobalt blue wooden cane" })).metin, /leather boots\. He has a cobalt blue wooden cane\./);
  assert.equal(gercekGok("Sunset sky is deep purple, warm orange light on the horizon"), "Sunset sky is pale, warm orange light on the horizon");
});

test("istekteki kalıbın boş yeri ve onluk çocuk yaşı görüntü metnine geçmez; tek kediye sürü adı istenmez", () => {
  const KIZ = "A girl in her 7s, small build, with messy chestnut hair and hazel eyes, a cobalt blue raincoat, dark grey trousers and yellow rubber boots";
  const dunyali = (dunya, konu) => olc(paket({ karakter: KIZ, dunya }), "pixar", konu || "Küçük kız çatıdaki yavru kediyi kurtarır").metin;
  const SOKAK = "A cozy street with terracotta-roofed houses. The target lies on the left, the houses stand on the right. It is a cloudy afternoon";
  const metin = dunyali(SOKAK);
  assert.match(metin, /^A 7-year-old girl, small build/);
  assert.ok(!/target/i.test(metin) && metin.includes("houses. The houses stand on the right. It is a cloudy"), metin);
  assert.doesNotMatch(dunyali("A cozy street with houses. The houses stand on the right, the goal lies on the left. It is a cloudy afternoon"), /goal/);
  assert.match(dunyali(SOKAK, "Küçük okçu hedefi tek okla vurur"), /The target lies on the left/);
  // "The goal, a safe crossing, lies on the left" (bipddbg3): elle tutulmayan hedef düşer, somut olan kendi adıyla kalır.
  assert.doesNotMatch(dunyali("A cozy street. The goal, a safe crossing, lies on the left, the houses stand on the right. It is a cloudy afternoon"), /goal|crossing/);
  assert.match(dunyali("A cozy street. The goal, a wooden gate, stands on the left, the houses stand on the right. It is a cloudy afternoon"), /A wooden gate stands on the left, the houses stand on the right/);
  assert.match(olc(paket({ karakter: "A small teapot in his mid-adult stage, cylindrical body made of turquoise ceramic, a stout handle on the side, a small spout and two round black eyes painted on the front" }), "kil", "Küçük çaydanlık karlı bahçede zıplar").metin, /^A small teapot, cylindrical body/);
  for (const k of ["A young singer in her stage costume, long black hair, slim build, warm brown eyes and silver boots", "A ballerina in her white stage dress, hair in a tight bun, slim build and pale satin shoes"])
    assert.ok(olc(paket({ karakter: k }), "sinematik").metin.startsWith(k.slice(0, 40)), k);
  const istek = (konu) => goruntuIstegi(konu, { kurgu: {}, sahneler: Array(4).fill({ olay: "Kız koşar.", seslendirme: "Kız durmadan koştu!" }) }, TARZLAR.pixar, { sahne: 4, sure: 20, yayin: "short" });
  assert.match(istek("Küçük kız çatıdan atlar, yavru kediyi kurtarır"), /boyuyla \("the cat"\)/);
  assert.match(istek("Göçebe develeri serbest bırakır, develer suya koşar"), /boyuyla \("the lead camel"\)/);
  assert.match(istek("Küçük kız sepet örer"), /Düğüm, dikiş, örgü, vida ve sarma iki eli de ister: eşya masada ya da kucakta durur, başka el işi yazılmaz, yoksa üçüncü kol çizilir/); // 2 Ocak 09:00: kaldırılan sepetin düğümünü üçüncü el atıyordu
  assert.match(istek("uykusu kaçan ay"), /Kahraman ay \(the moon\) kendisidir: "karakter" "A \[boyu\] \[rengi\] moon/); // 349. deneme: ayın yerine saat tamircisi vardı
  assert.doesNotMatch(istek("Küçük kız sepet örer"), /kendisidir: "karakter"/);
});

test("tarzın cümlesi dünya tarifinde yinelenmez; dünyanın kendi ayrıntısı kalır", () => {
  const ISTASYON = "The train station platform is made of polished grey granite. The tracks lie on the left, the station stands on the right. Nighttime under a deep indigo sky";
  const say = (metin) => metin.split("\n")[0].match(/crisp line art/gi).length;
  const metin = olc(paket({ dunya: `${ISTASYON}. Luminous sky, vivid harmonious colors, hand-painted anime film look, detailed painted backgrounds, crisp line art.` }), "anime").metin;
  assert.ok(say(metin) === 1 && metin.includes("Nighttime under a deep indigo sky. "), metin);
  assert.match(olc(paket({ dunya: `${ISTASYON}. Luminous sky, wet rails, crisp line art.` }), "anime").metin, /indigo sky\. Wet rails\./);
  // Tek ortak söz raslantıdır, cümle olduğu gibi kalır.
  assert.match(olc(paket({ dunya: `${ISTASYON}. Luminous sky, wet rails.` }), "anime").metin, /Luminous sky, wet rails\./);
});

test("dünyanın hedefine giden sahne içeride sayılmaz, final taşınmaz; elde taşınan eşya insan boyunda yazılmaz", () => {
  const CADDE = "Exterior of a ruined metropolitan street, cracked asphalt covered in thick dust. The subway entrance stands on the right, the sand wall lies on the left. Pale hazy sunlight, a sandstorm over the ground";
  const yaz = (iki, keman = "the wooden violin", boy = "man-sized") => olc({ ...paket({ dunya: CADDE, nesne: { ad: keman, tarif: `a polished dark mahogany body, slightly scratched, ${boy}, with thin silver strings` } }), sahneler: [
    ["", "He runs through the swirling dust toward the sand wall, boots striking the asphalt"], ["Inside the hollowed-out bus shell", iki], ["Inside the subway station", `He plays ${keman} on the stone floor, his shoulders swaying`],
  ].map(([yer, x]) => ({ yer, ara: "", seslendirme: "Kemancı fırtınada kemanını bırakmadı ve durmadan yürüdü!", prompt: `${x}. Fine dust drifts past his face. Waist-up medium tracking shot, 35mm lens.` })) }, "kiyamet", "Kemancı fırtınada metroya kaçar");
  const giden = yaz("He pushes the metal cart toward the subway entrance, back bending hard");
  assert.ok(/Exterior of a ruined/.test(giden.sahneler[1].prompt) && /Inside the subway station/.test(giden.sahneler[2].prompt), giden.metin);
  assert.ok(!giden.kusurlar.some((k) => /ana mekâna hiç dönmüyor/.test(k)), String(giden.kusurlar));
  assert.ok(!/man-sized/.test(giden.metin) && /mahogany body, slightly scratched, with thin silver strings/.test(giden.metin), giden.metin);
  // Hepsi başka yerdeyse ana mekâna, yazılan yerin eşyasını anmayan sahne döner.
  const hepsi = olc({ ...paket({ dunya: CADDE }), sahneler: [["", "He runs toward the sand wall, boots striking the asphalt"], ["Inside the hollowed-out bus shell", "He pulls the old man up by the arm, back bending hard"], ["Inside the small ticket office with a wooden counter and brass bars", "He climbs over the ticket counter between the brass bars, shoulders straining"]]
    .map(([yer, x]) => ({ yer, ara: "", seslendirme: "Kemancı fırtınada kemanını bırakmadı ve durmadan yürüdü!", prompt: `${x}. Fine dust drifts past his face. Waist-up medium tracking shot, 35mm lens.` })) }, "kiyamet", "Adam fırtınada kaçar");
  assert.ok(/Exterior of a ruined/.test(hepsi.sahneler[1].prompt) && /Inside the small ticket office/.test(hepsi.sahneler[2].prompt), hepsi.metin);
  // Otobüsün kendi içinde yaptığı iş orada kalır; kürek gerçekten insan boyundadır.
  assert.match(yaz("He pulls the violin case from under a bus seat, back bending hard").sahneler[1].prompt, /Inside the hollowed-out bus shell/);
  assert.match(yaz("He lifts the long oar over the seats", "the long oar", "man-high").metin, /man-high/);
});

test("açılmamış kapıyı iten sahne kapının önündedir; açıldıktan sonraki ve başka kapıdaki sahne kendi yerinde kalır", () => {
  // 98. deneme: arkeolog ikinci sahnede kapıya omuz veriyor, kapı üçüncü sahnede açılıyordu; ikinci sahne kapının ardındaki geçitte yazılmıştı.
  const KENT = "Ancient ruins of a desert city, sandy ground with scattered limestone pebbles, weathered sandstone walls. The ancient stone gate stands on the right, the vast desert expanse lies on the left. Pale blue midday sky, dry dusty air with fine sand";
  const yaz = (iki, uc = "He heaves the gate open, his shoulders dropping") => olc({ ...paket({ dunya: KENT }), sahneler: [["", "He drops the empty backpack onto the sandy ground and lunges toward the ancient stone gate"], ["Inside the narrow stone passage", iki], ["", uc]]
    .map(([yer, x]) => ({ yer, ara: "", seslendirme: "Arkeolog kapıyı omzuyla itti ve durmadan yüklendi!", prompt: `${x}. Fine dust drifts past his face. Waist-up medium tracking shot, 35mm lens.` })) }, "macera", "Arkeolog eski kent kapısını omzuyla iter").sahneler[1].prompt;
  assert.match(yaz("He pushes against the heavy gate with his entire weight, back bending hard"), /Ancient ruins of a desert city/);
  for (const x of ["He pushes the gate wide open and steps through, back bending hard", "He walks along the wall, his palm on the cold stone", "He pushes against the wooden door with his shoulder, back bending hard"]) assert.match(yaz(x), /Inside the narrow stone passage/, x);
  assert.match(yaz("He pushes against the heavy gate with his entire weight", "He sits on the sandy ground, his shoulders dropping"), /Inside the narrow stone passage/);
});

test("dünyada anılan kıyının yanı ayrı yer değildir, uzaktakinin yanı ayrıdır; köprü kol boyunda yazılmaz", () => {
  const yaz = (yer, dunya) => olc({ ...paket({ dunya, nesne: { ad: "the log bridge", tarif: "a thick charred wooden log with peeling bark, roughly arm-long" } }), sahneler: [["", "He runs through the smoke"], [yer, "He crawls over the log bridge, shoulders shaking"], ["", "He drags the wet branch over the stones, back bending"]]
    .map(([y, x]) => ({ yer: y, ara: "", seslendirme: "Adam yanan ormandan nehre doğru durmadan koştu!", prompt: `${x}. Ash drifts past his face. Waist-up medium tracking shot, 35mm lens.` })) }, "doga", "Adam orman yangınından kaçar");
  // Aynı merdiven boşluğu iki yer sayılınca kapısını kaybeder; dünyanın içindeki köşe ve komşu oda ayrı yerdir.
  const MERDIVEN = "Interior of a narrow, dimly lit apartment stairwell with aged beige concrete steps and a small storage room, leading to the boiler room. The heavy wooden door stands on the right, the steep staircase lies on the left. Midday, soft grey light";
  assert.doesNotMatch(yaz("Inside the narrow beige stairwell", MERDIVEN).metin, /Inside the/);
  assert.match(yaz("Inside the small storage room", MERDIVEN).metin, /Inside the small storage room/);
  assert.match(yaz("Inside the narrow apartment", MERDIVEN).metin, /Inside the narrow apartment/);
  assert.match(yaz("Inside the small train", "Interior of a small train station hall, damp and old. The ticket desk stands on the right, the iron gate lies on the left. Midday, soft grey light").metin, /Inside the small train/);
  assert.doesNotMatch(yaz("Inside the damp sea cave", "Interior of a dark, damp sea cave and wet rock floor. The pool lies on the left, the rock shelf stands on the right. Midday, soft grey light").metin, /Inside the damp/);
  // Antik tiyatronun ve tünelin dışı anlatılmaz, "Interior of" yazmasa da orasıdır; fenerin dışını anlatan dünyada fenerin içi ayrıdır.
  const YANLAR = " The cracked marble floor lies on the left, the massive stone arch stands on the right. Midday, pale grey light";
  assert.doesNotMatch(yaz("Inside the crumbling stone amphitheater", `A crumbling ancient stone amphitheater.${YANLAR}`).metin, /Inside the/);
  assert.match(yaz("Inside the white stone lighthouse", `A white stone lighthouse on a cliff.${YANLAR}`).metin, /Inside the white stone lighthouse/);
  assert.match(yaz("Inside the dark mine tunnel", `A rocky mountainside with a dark mine tunnel.${YANLAR}`).metin, /Inside the dark mine tunnel/);
  assert.match(yaz("Inside the dark boiler room", MERDIVEN).metin, /Inside the dark boiler room/);
  const ORMAN = "A scorched forest edge bordering a wide, rushing river. The river lies on the left, the burning forest stands on the right. A heavy grey sky filled with smoke";
  const kiyi = yaz("Elsewhere, by the rushing river", ORMAN);
  assert.ok(kiyi.sahneler[1].prompt.includes("the burning forest stands on the right") && !/Elsewhere/.test(kiyi.metin) && !/arm-long/.test(kiyi.metin), kiyi.metin);
  assert.match(yaz("Elsewhere, by the old mill", ORMAN).metin, /Elsewhere, by the old mill/);
  assert.match(yaz("Elsewhere, by the rushing river", ORMAN.replace("wide, rushing river. The river lies", "clearing. The clearing lies").replace("filled with smoke", "over a distant rushing river")).metin, /Elsewhere, by the rushing river/);
});

test("dünyanın sağını solunu yineleyen cümle sahneden düşer, işi ya da yeni bir şeyi anlatan kalır", () => {
  const KOY = "An icy rural mountain road covered in thick white snow. The snow-clogged path lies on the left, a cluster of small wooden cottages stands on the right. A pale overcast grey sky, soft daylight";
  const yaz = (cumle) => olc({ ...paket({ dunya: KOY }), sahneler: ["He shovels the deep snow away, back bending", "He pushes the old cart uphill, shoulders straining", "He drags the wooden plank over the snow, breath steaming"]
    .map((x) => ({ yer: "", ara: "", seslendirme: "Yaşlı adam karda durmadan yolu açtı ve yürüdü!", prompt: `${x}. ${cumle} Snow drifts past his face. Waist-up medium tracking shot, 35mm lens.` })) }, "sinematik", "Yaşlı adam karda yolu açar").sahneler[1].prompt;
  const say = (x) => x.match(/on the right/g).length;
  assert.equal(say(yaz("The snow-clogged path lies on the left, the cottages stand on the right.")), 1);
  assert.equal(say(yaz("The path on the left and the cottages on the right.")), 1);
  assert.match(yaz("A broken lantern lies on the right."), /A broken lantern lies on the right\./);
  assert.match(yaz("The cottages on the right tremble in the wind."), /The cottages on the right tremble/);
});

test("içi anlatılan yapıya doğru giden kahraman dışarıda çizilir; havasız yere çıkan insan bütün filmde başlık takar", () => {
  const SERA = "Interior of a geodesic glass greenhouse on Mars. The seedling beds lie on the left, the steel airlock stands on the right. Dark volcanic soil on the ground. A pale ochre sky behind the glass, a swirling dust storm. Soft daylight";
  const KADIN = "A woman in her late thirties, athletic build, olive skin, dark brown eyes, short black hair, wearing a sand-colored canvas jumpsuit with a high collar and thick rubber boots";
  const yaz = (ilk, ek = {}, konu = "Mars'ta astronot kadın serasını korur", tarz = "bilimkurgu") => olc({ ...paket({ dunya: SERA, karakter: KADIN, ...ek }), sahneler: [ilk, "She presses a silver blanket against the cracked glass, shoulders straining", "She lifts the broken pot off the ground, back bending"]
    .map((x) => ({ yer: "", ara: "", seslendirme: "Astronot kadın fırtınada durmadan serasına koştu!", prompt: `${x}. Dust drifts past her face. Waist-up medium tracking shot, 35mm lens.` })) }, tarz, konu);
  const kosan = "She runs across the red Martian soil toward the greenhouse, legs driving";
  const x = yaz(kosan);
  assert.match(x.sahneler[0].prompt, /Elsewhere, on the rocky red plain outside the geodesic glass greenhouse on Mars, in a dust storm/);
  assert.ok(x.sahneler.every((y) => y.prompt.includes("a clear glass space helmet sealed to the collar")) && /Interior of a geodesic/.test(x.sahneler[1].prompt), x.metin);
  // İnce tulum kalın uzay giysisi olur; rengi, işareti, çizmesi kalır. Zaten kalın yazılan ve Mert'in kendisinin tulum istediği giysi değişmez.
  assert.ok(x.sahneler.every((y) => y.prompt.includes("wearing a thick sand-colored spacesuit with quilted padding, ribbed joints at the elbows and knees and a life-support pack on the back")) && !/jumpsuit/.test(x.metin), x.metin);
  for (const [once, sonra] of [
    ["a fitted white pressure suit with orange shoulder stripes, grey gloves", "a thick white spacesuit with orange shoulder stripes, quilted padding, ribbed joints at the elbows and knees and a life-support pack on the back, grey gloves"],
    ["a navy blue jumpsuit, dark utility trousers, and black boots", "a thick navy blue spacesuit with quilted padding, ribbed joints at the elbows and knees and a life-support pack on the back, and black boots"],
    ["a bulky white space suit, grey gloves", "a bulky white space suit, grey gloves"], ["a dark blue suit and a tie", "a dark blue suit and a tie"],
  ]) assert.ok(yaz(kosan, { karakter: KADIN.replace(/a sand-colored.*$/, once) }).metin.includes(sonra), once);
  assert.match(yaz(kosan, {}, "Mars'ta tulumlu astronot kadın serasını korur").metin, /canvas jumpsuit/);
  // İçeride kalan, başlığı yazılmış olan, robot olan ve başlığını çıkaran kişiye başlık eklenmez.
  const iceride = yaz("She walks between the seedling beds toward the steel airlock, legs driving");
  assert.ok(!/helmet|outside the/.test(iceride.metin), iceride.metin);
  assert.ok(!/glass space helmet/.test(yaz(kosan, { karakter: `${KADIN}, a white helmet with a gold visor` }).metin));
  assert.ok(!/helmet/.test(yaz(kosan, { karakter: "A small robot with a dented silver metal body, two round blue glass eyes, rubber treads, thin steel arms and one bright orange stripe on its chest" }).metin));
  assert.ok(!/helmet/.test(yaz(kosan, {}, "Astronot kadın Mars'ta başlığını çıkarıp nefes alır").metin));
  // Dünya'da geçen filmde uzay sözü başlık taktırmaz; konusu uzay olsa da olmasa da.
  const kaskli = (dunya, konu = "Uzay meraklısı kadın Mars'ı arar") => /helmet/.test(yaz("She drags the heavy crate forward, legs driving", { dunya: `${dunya} The old well lies on the left, the stone gate stands on the right. Soft daylight` }, konu).metin);
  for (const d of ["A wide open space between the old houses of a mountain village.", "A quiet village street under lunar light.", "The marble temple of Mars in ancient Rome at noon.", "A harbor quay, an asteroid streaks across the night sky.", "A dusty workshop, a deep scratch mars the wooden surface.",
    "The cramped cockpit of a small ship in deep space.", "The glass dome of a colony on Mars."]) assert.ok(!kaskli(d), d);
  for (const d of ["The barren red surface of Mars, jagged rocks.", "A rocky plain on Mars, a pale ochre sky.", "The grey lunar plain, sharp black shadows.", "A dusty crater on the Moon, a black sky.", "The red plain beside the dome of a colony on Mars.", "A broken satellite drifting in outer space, distant stars."]) assert.ok(kaskli(d), d);
  // Konusunda ve sesinde uzay geçmeyen filmde yer adı tek başına yetmez.
  assert.ok(!/helmet/.test(olc(paket({ dunya: "The barren red surface of Mars, jagged rocks. The old well lies on the left, the stone gate stands on the right", karakter: KADIN }), "sinematik", "Kadın çölde kuyuya koşar").metin));
  // Kapısına giden içeridedir.
  assert.doesNotMatch(yaz("She walks toward the greenhouse door, legs driving").metin, /outside the/);
});

test("gerçekçi tarzda giysi ve iğne ışık saçmaz; ışıklı eşya, konusu parlayan ve çizilen tarz değişmez", () => {
  const HEMSIRE = "A woman in her late thirties, athletic build, pale skin, dark brown hair tied in a bun, wearing a teal cotton scrub top and navy trousers; a single glowing violet pin on her collar";
  const yaz = (karakter, tarz = "korku", konu = "Hemşire hastanede çocuğu arar") => olc(paket({ karakter }), tarz, konu).metin;
  assert.match(yaz(HEMSIRE), /a single violet pin on her collar/);
  assert.match(yaz(HEMSIRE.replace("violet pin", "violet LED light")), /glowing violet LED light/);
  assert.match(yaz(HEMSIRE, "korku", "Hemşirenin parlayan iğnesi yolu gösterir"), /glowing violet pin/);
  assert.match(yaz(HEMSIRE, "pixar"), /glowing violet pin/);
});

test("göğe ve renge benzeyen sözlere dokunulmaz", () => {
  for (const x of [
    "rough grey sea under a dark grey sky", "a clear blue sky, red roofs", "the sky above the red roofs is grey", "midday with bright sun, clear sky, soft golden light, muted palette",
    "a pale sky with a faint orange glow near the horizon at dawn", "a stone pier at midnight, a black starry sky",
  ]) assert.equal(gercekGok(x), x);
  for (const x of ["a neon green pharmacy sign", "a blazing torch and a fiery oven", "vivid memories of the red house", "a bright orange rain jacket"]) assert.equal(boyasiz(x), x);
  for (const x of ["He stands in deep shadow", "the cat hides its head in the shadow of the wall", "The stairs vanish in darkness"]) assert.equal(yumusakGolge(x), x);
  assert.equal(boyasiz("He runs. Vivid crimson cloth flutters over a vibrant, saturated orange coat."), "He runs. Crimson cloth flutters over an orange coat.");
  assert.equal(gercekGok("a heavy, overcast sky in deep violet and purple hues, dusk"), "a heavy, overcast sky, muted grey, dusk");
  // Uzun ve yinelenen metinde desenler yavaşlamaz.
  for (const x of ["sky, tinged ", "vivid, ", "deep orange and ", "half of his face ", "the orange-red-gold ", "gökyüzü ", "kızıl ", "the spirit ", "his old spirit gently ", ", warm natural "]) {
    const uzun = x.repeat(400), bas = process.cpuUsage(); // duvar saati değil işlemci süresi: dolu makinede boşuna kalmasın
    hayaletsiz({ sahneler: [{ prompt: uzun }] }, TARZLAR.sinematik, ""), boyasiz(uzun), yumusakGolge(uzun), gercekGok(uzun), sadeUfuk(uzun), gokIstendi(uzun), tarzIsigi(uzun, uzun), yeraltiGok(`A tunnel. ${uzun}`);
    const ms = process.cpuUsage(bas).user / 1000;
    assert.ok(ms < 200, `${x}: ${Math.round(ms)} ms`);
  }
});

test("yazara gerçekçi tarzda gerçek gök, gerçek kumaş rengi ve yumuşak yüz ışığı söylenir; çizilen görünümde eski sözler kalır", () => {
  const istek = (tarz) => goruntuIstegi("Göçebe çölde su arar", { kurgu: {}, sahneler: Array(4).fill({ olay: "Göçebe kazar.", seslendirme: "Göçebe durmadan kazdı!" }) }, TARZLAR[tarz], { sahne: 4, sure: 20, yayin: "short" });
  // Tek örneği model kopyalıyor: parça konuya göre döner, hep iki seçenektir, aynı konuda aynı kalır.
  const parca = (konu) => goruntuIstegi(konu, { kurgu: {}, sahneler: Array(3).fill({ olay: "Göçebe kazar.", seslendirme: "Göçebe durmadan kazdı!" }) }, TARZLAR.sinematik, { sahne: 3, sure: 15, yayin: "short" }).match(/uzaktan seçilen parça \(([^)]+)\)/)[1];
  const parcalar = ["Göçebe çölde su arar", "Terzi yelkeni diker", "Çiftçi atını kurtarır", "Kaptan feneri yakar", "Arkeolog kapıyı açar", "Çırak köprüyü kurar", "Fırıncı ekmeği böler", "Dağcı ipi keser"].map(parca);
  assert.ok(new Set(parcalar).size >= 3 && parcalar.every((x) => x.split("/").length === 2), parcalar.join());
  assert.equal(parca("Terzi yelkeni diker"), parcalar[1]);
  assert.match(istek("sinematik"), /TEK ayırt edici renk olsun[\s\S]*göğün gerçek rengi[\s\S]*the shaded side of \[his\] face still softly lit/);
  assert.match(istek("anime"), /TEK doygun renk olsun[\s\S]*gökyüzünün rengi[\s\S]*yüzün bir yanı gölgede kalır/);
  assert.doesNotMatch(istek("neon"), /göğün gerçek rengi/);
  assert.match(istek("sinematik"), /orada olmayan \("dedesi saklamıştı"\) çizilmez/);
});

test("gerçekçi görünümlerin hepsi gerçek film karesi diye başlar, boya ve parlama sözü geçmez", () => {
  for (const [k, t] of Object.entries(TARZLAR).filter(([, x]) => x.grup === "gercek")) {
    assert.match(t.gorsel, /^Real live-action [^,]*\bframe\b/, k);
    assert.doesNotMatch(t.gorsel, /\blook\b|painterly|magical|epic fantasy|animat|vivid|golden/i, k);
  }
});

test("bütün sahneler başka yerdeyse yerini adıyla anan final kalır, kırda süren komşu sahneler ana mekâna döner", () => {
  const SIRT = "The misty highland ridge, damp mossy earth and grey stones. The resting place lies on the left, the village valley below stands on the right. A pale grey dawn sky hangs heavy with thick fog. Soft natural light";
  const KIZ = "A young woman in her late teens, athletic build, olive skin, hazel eyes, dark chestnut hair in a rough braid, wearing a long teal linen tunic, dark charcoal wool trousers and brown leather boots";
  const yaz = (yer, son = "She throws a dry branch onto the woodpile, igniting the village hearth") => olc({ ...paket({ dunya: SIRT, karakter: KIZ }), sahneler: [["", "She runs across the damp ridge, legs driving"], [yer, "She pulls the broken arrow out of the bark, back bending"], [yer, "She pushes the heavy shield forward, shoulders straining"], ["Inside the village square", son]]
    .map(([y, x]) => ({ yer: y, ara: "", seslendirme: "Genç kız sisin içinde durmadan yukarı doğru koştu!", prompt: `${x}. Dust drifts past her face. Waist-up medium tracking shot, 35mm lens.` })) }, "sinematik", "Genç kız sisli tepede ok arar").sahneler.map((x) => /misty highland ridge/.test(x.prompt));
  assert.deepEqual(yaz("Inside the misty hollow"), [true, true, true, false]);
  // Kapalı yerde komşu sahne yerinde kalır, yalnız sonuncusu döner.
  assert.deepEqual(yaz("Inside the smoky blacksmith workshop"), [true, false, true, false]);
});

test("yerin iki sıfatı arasındaki virgül adını bölmez: aynı atölye ayrı yer sayılmaz", () => {
  const ATOLYE = "Interior of a dim, rustic sewing atelier with heavy oak beams and stone floors. The wooden workbench stands on the left, the tall arched window stands on the right. A stormy night rages outside, warm orange candlelight on the walls";
  const yaz = (yer, dunya = ATOLYE) => olc({ ...paket({ dunya }), sahneler: ["He pulls the heavy cloth around his chest, shoulders straining", "He crawls across the cold floor, dragging the cloth behind him", "He lifts the cloth over the small flame, arms shaking"]
    .map((x) => ({ yer, ara: "", seslendirme: "Terzi mumu korumak için kumaşa sarındı ve yürüdü!", prompt: `${x}. Dust drifts past his face. Waist-up medium tracking shot, 35mm lens.` })) }, "sinematik", "Terzi fırtınada mumu korur").sahneler.map((x) => /tall arched window is on the right|round well mouth/.test(x.prompt));
  assert.deepEqual(yaz("Inside the dim, rustic sewing atelier"), [true, true, true]);
  assert.deepEqual(yaz("Inside the dimly lit, rustic sewing atelier"), [true, true, true]);
  assert.deepEqual(yaz("Inside the dry, stone well", "Interior of a dry, narrow stone well with a round well mouth high above, pale daylight on the damp walls, moss and grey stones"), [true, true, true]);
  // Sıfatları aynı olsa da başka oda ayrı yerdir.
  assert.deepEqual(yaz("Inside the dim, rustic wine cellar")[1], false);
});

test("kuyunun başındaki oda bütün sahnelerde aynıdır, kuyunun dibi kendi duvarları ve ışığıyla yazılır", () => {
  // 96. deneme: "Yaşlı köylü sarığını çözüp kuyudaki torununa sarkıtır".
  const KUYU = "Interior of a stone well-room, damp limestone walls, mossy floor, a deep dark circular stone well stands on the right, the heavy iron bucket lies on the left, dim grey daylight filtering through a small high slit";
  const yaz = (yerler, dunya = KUYU) => olc({ ...paket({ dunya }), sahneler: ["He unwinds the long cloth from his head, shoulders working", "He lowers the long cloth hand over hand, heels digging in", "He pulls the long cloth tight around the boy, arms shaking"]
    .map((x, i) => ({ yer: yerler[i], ara: "", seslendirme: "Köylü sarığını çözdü ve karanlığa doğru sarkıttı!", prompt: `${x}. Dust drifts past his face. Waist-up medium tracking shot, 35mm lens.` })) }, "sinematik", "Köylü sarığını kuyuya sarkıtır").sahneler.map((x) => x.prompt);
  const ODA = "Inside the small round stone room, damp limestone walls", oda = yaz([ODA, ODA, "Elsewhere, in the dark depths of the well"]);
  for (const x of oda.slice(0, 2)) assert.match(x, /circular stone well stands on the right/);
  assert.match(oda[2], /Elsewhere, at the bottom of the deep stone well, round stone walls close on every side, pale daylight falling from the opening far above\./);
  assert.doesNotMatch(oda[2], /stands on the right/);
  // Kuyunun başı ve bütünü kuyuda geçen film olduğu gibi kalır; başka bir oda ilk sahnenin yeri diye ana mekân olmaz.
  for (const y of ["Elsewhere, beside the old stone well in the yard", "Elsewhere, leaning over the depths of the old well", "Inside the old stone well house with wooden beams"]) assert.doesNotMatch(yaz(["", "", y])[2], /at the bottom of the deep/, y);
  assert.doesNotMatch(yaz(["", "", "Inside the dark bottom of the well"], "Interior of a dry, narrow stone well, moss and grey stones, pale daylight")[2], /Elsewhere/);
  assert.match(yaz(["Inside the cramped attic room", "Inside the cramped attic room", ""], "Interior of a rustic house, oak table on the left, the door stands on the right, daylight")[1], /Inside the cramped attic room/);
});

test("itilen sandık avuç kadar yazılmaz; yerine başkası çıkan eşya adıyla anılıp çizilmez", () => {
  const yaz = (ad, tarif, isler) => olc({ ...paket({ nesne: { ad, tarif } }), sahneler: isler.map((x) => ({ yer: "", ara: "", seslendirme: "Muhafız sandığı yağmurdan korumak için itti ve bekledi!", prompt: `${x}. Dust drifts past his face. Waist-up medium tracking shot, 35mm lens.` })) }, "sinematik", "Muhafız sandığı yağmurdan korur");
  const esyasi = (p) => p.sahneler.map((x) => (x.prompt.match(/Key object: ([^.]*)\./) || ["", ""])[1]);
  const KUTU = "a small, palm-sized wooden box with ornate brass engravings and a heavy red wax seal";
  const a = yaz("the antique sealed chest", KUTU, ["He pushes the antique sealed chest toward the alley, boots skidding", "He pulls a burlap sack over the chest, arms straining", "He lifts the sack to reveal the dog's quilted bed underneath instead of the chest"]);
  assert.deepEqual(esyasi(a), [...Array(2).fill("the antique sealed chest, a wooden box with ornate brass engravings and a heavy red wax seal"), ""]);
  assert.match(a.sahneler[2].prompt, /reveal the dog's quilted bed underneath\. /);
  // Elde açılan mücevher kutusu ve masada itilen kitap küçük kalır; "instead of running" cümlede kalır.
  for (const [ad, isler] of [["the jewel chest", ["He opens the jewel chest with two fingers, leaning closer", "He holds the jewel chest up to the light, arm raised", "He walks instead of running, clutching the jewel chest"]], ["the leather book", ["He pushes the leather book across the counter, arm stretching", "He lifts the leather book over his head, arms shaking", "He walks instead of running, clutching the leather book"]]]) {
    const b = yaz(ad, KUTU, isler);
    assert.ok(esyasi(b).every((x) => /small, palm-sized/.test(x)), ad);
    assert.match(b.sahneler[2].prompt, /instead of running/);
  }
});

test("rengi yazılmayan kilim her sahnede aynı renktir; rengi, malzemesi ya da sahnesi söyleyen eşyaya dokunulmaz", () => {
  const yaz = (nesne, ilk = "She pulls a needle through the ancient rug, leaning forward") => olc({ ...paket({ nesne }), sahneler: [ilk, "She hauls the ancient rug toward the wall, shoulders heaving", "She knots the ancient rug around the stones, arms straining"].map((x) => ({ yer: "", ara: "", seslendirme: "Yaşlı kadın yırtık kilimi fırtınadan önce dikmeye çalıştı!", prompt: `${x}. Dust drifts past her face. Waist-up medium tracking shot, 35mm lens.` })) }, "sinematik", "Yaşlı kadın kilimi onarır").sahneler.map((x) => (x.prompt.match(/Key object: ([^.]*)\./) || ["", ""])[1]);
  const KILIM = { ad: "the ancient rug", tarif: "a large, heavy woven rug with intricate geometric patterns, thick wool texture and frayed edges" };
  assert.deepEqual(yaz(KILIM), Array(3).fill("the ancient rug, a large, heavy woven rug in faded red and cream with intricate geometric patterns, thick wool texture and frayed edges"));
  assert.doesNotMatch(yaz({ ...KILIM, tarif: "a large woven rug with navy blue geometric patterns, thick wool texture and frayed edges" })[0], /faded red/);
  assert.doesNotMatch(yaz(KILIM, "She pulls a needle through the dark green rug, leaning over the ancient rug")[1], /faded red/);
  assert.doesNotMatch(yaz({ ad: "the iron needle", tarif: "a long thin iron needle with a round eye, a worn tip and a wool rug thread" }, "She pushes the iron needle through the ancient rug, leaning forward")[0], /faded red/);
});

test("finalde çekilen örtü eşyanın tarifinde durmaz, un yüze değil giysiye yazılır", () => {
  const ASCI = "A man in his late 60s, stout build, weathered face with deep wrinkles and grey stubble, wearing a long coarse linen tunic, charcoal grey wool trousers and worn brown leather boots; his skin is perpetually dusted with fine white flour";
  const HAMUR = { ad: "the dough", tarif: "a massive, soft mound of pale white dough, covered by a thin linen cloth" };
  const yaz = (son, nesne = HAMUR, karakter = ASCI) => olc({ ...paket({ nesne, karakter }), sahneler: ["He kneads the dough on the wooden table, shoulders heaving", "He lifts the dough with both arms, back bending", son].map((x) => ({ yer: "", ara: "", seslendirme: "Yaşlı aşçı hamuru fırtınadan önce hazırlamaya çalıştı!", prompt: `${x}. Dust drifts past his face. Waist-up medium tracking shot, 35mm lens.` })) }, "sinematik", "Yaşlı aşçı hamur yoğurur").sahneler[0].prompt;
  const a = yaz("He pulls the thin linen cloth over the dough, arms stretching");
  assert.match(a, /Key object: the dough, a massive, soft mound of pale white dough\. /);
  assert.match(a, /leather boots; faint traces of fine white flour on his sleeves\. /);
  // Örtüsüne dokunulmayan eşya örtülü kalır; kurumlu yüz madencinin kendisidir.
  assert.match(yaz("He pushes the dough toward the oven, back bending"), /covered by a thin linen cloth/);
  assert.match(yaz("He pushes the dough toward the oven, back bending", HAMUR, ASCI.replace("fine white flour", "black coal soot")), /his skin is perpetually dusted with black coal soot/);
});

test("tek yanlı ayrıntının yanı yazılır, yüz ifadesi tarifte donmaz, geçici hâl kişinin adında kalmaz", () => {
  const KOSUCU = "A man in his early twenties, athletic build, tanned skin, short dark hair, amber eyes, wearing a cobalt blue jersey, charcoal shorts";
  const BLADE = `${KOSUCU} and a matte black carbon-fiber prosthetic running blade with an orange shock absorber`;
  const yaz = (karakter, konu = "Genç koşucu yağmurda koşar", ek = {}) => olc(paket({ karakter, ...ek }), "sinematik", konu);
  const hep = (x, r) => x.sahneler.every((y) => r.test(y.prompt));
  assert.ok(hep(yaz(BLADE), /running blade in place of the left lower leg with an orange shock absorber/));
  assert.ok(hep(yaz(BLADE, "Sağ bacağı protez koşucu yağmurda koşar"), /in place of the right lower leg/));
  assert.ok(hep(yaz(`${KOSUCU}, a black eye patch and a canvas bag slung over one shoulder`), /eye patch over the left eye and a canvas bag slung over the left shoulder/));
  assert.ok(hep(yaz(`${KOSUCU}, a thin scar across his cheek`), /scar across his left cheek/));
  assert.ok(hep(yaz(`${KOSUCU}, a deep cut across his cheek`), /cut across his left cheek/));
  // Yanı yazılmış, iki yanı da olan, insan olmayan ve giysi kesimi değişmez; saçı gözünü örten ya da göz kırpan kişiye bant takılmaz.
  for (const x of ["dark trousers cut at the knee", "black hair cut at the shoulder", "a long wool coat cut above the knee", "dark hair covering one eye", "a wide hat hiding one eye", "one eye closed", "a prosthetic right leg", "a thin scar above his right eyebrow", "two prosthetic legs", "a red glove on one hand and a blue glove on the other"]) assert.ok(hep(yaz(`${KOSUCU}, ${x}`), new RegExp(x)), x);
  // İfade cümlesi düşer, görünüş kalır.
  for (const x of ["; his expression is one of pure grit", ", with a look of fierce determination"]) {
    const m = yaz(`${KOSUCU}${x}`);
    assert.ok(!/grit|determination/.test(m.metin) && hep(m, /charcoal shorts/), m.metin);
  }
  assert.ok(hep(yaz(`${KOSUCU}, his face weathered by pain and wind`), /his face weathered by pain and wind/));

  // "Fallen" o anın hâlidir; "He remains" düşen rakibindir, koşucunun işi sayılmaz.
  const RAKIP = { ad: "the fallen rival", tarif: "a man in his thirties, messy blonde hair, pale skin, wearing a soaked crimson singlet and grey shorts" };
  const kosu = (karakter, ikinci = RAKIP) => yaz(karakter, "Genç koşucu düşen rakibini kaldırır", { ikinci, sahneler: ["He runs hard down the wet track, arms pumping. Rain hits his face", "The fallen rival rests on the slick track, clutching his knee. He remains on the ground while the rain pours down", "He pulls the fallen rival up by the arm, back bending"]
    .map((x) => ({ yer: "", ara: "", seslendirme: "Genç koşucu yağmurda durmadan ileri doğru koştu!", prompt: `${x}. Waist-up medium tracking shot, 35mm lens.` })) });
  const k = kosu(KOSUCU);
  assert.ok(!/fallen/i.test(k.metin) && /Second character: the rival, a man in his thirties/.test(k.metin), k.metin);
  assert.match(k.sahneler[1].prompt, /The rival rests on the slick track, clutching his knee\. He remains/);
  assert.ok(k.kusurlar.includes("kahramanın eylemi olmayan sahne"), k.kusurlar.join());
  // "The shivering boy" battaniyenin altında ısındığı finalde de titrer çizilir; yaralı kişinin sargısı kalır.
  assert.match(kosu(KOSUCU, { ...RAKIP, ad: "the shivering rival" }).metin, /Second character: the rival, /);
  assert.match(kosu(KOSUCU, { ...RAKIP, ad: "the wounded rival" }).metin, /Second character: the wounded rival, /);
  // Yalnız eşyası görünen kişi sahnede değildir, tarifi onu kahramanın yanına çizdirir; elini uzatan ise görünür.
  const izi = (x) => yaz(KOSUCU, "Genç koşucu rakibini geçiyor", { ikinci: { ...RAKIP, ad: "the rival" }, sahneler: [x, "The rival runs beside him, shoulders tense. He pushes ahead", "He raises both arms at the finish line"].map((y) => ({ yer: "", ara: "", seslendirme: "Genç koşucu yağmurda durmadan ileri doğru koştu!", prompt: `${y}. Waist-up medium tracking shot, 35mm lens.` })) }).sahneler.map((y) => /Second character/.test(y.prompt));
  assert.deepEqual(izi("He runs hard past the rival's parked yellow car, arms pumping"), [false, true, false]);
  assert.deepEqual(izi("He runs hard, the rival's hand on his shoulder, arms pumping"), [true, true, false]);
  // Kahraman da oğlansa onları yalnız bu söz ayırır.
  assert.match(kosu("A 12-year-old boy, tanned skin, short dark hair, amber eyes, wearing a cobalt blue jersey, charcoal shorts and white running shoes", { ad: "the fallen boy", tarif: "a 7-year-old boy, messy blonde hair, wearing a soaked crimson singlet and grey shorts" }).metin.replaceAll("rival", "boy"), /the fallen boy/);
});

test("tek gözlü insanın gözü yüzünün ortasına yazılmaz; kucaklanan çan avuç içi kadar değildir", () => {
  const KAPTAN = (goz) => `A man in his late sixties, tall and weathered, ${goz}, salt-and-pepper beard, wearing a navy wool tunic, charcoal trousers and brown leather boots`;
  const CAN = { ad: "the brass bell", tarif: "a heavy, palm-sized bell made of tarnished yellow brass with deep scratches and a thick hemp rope" };
  const yaz = (karakter, ilk = "He hugs the brass bell against his chest, back bending", konu = "Tek gözlü yaşlı kaptan torununu çanla arar") => olc({ ...paket({ karakter, nesne: CAN }), sahneler: [ilk, "He squeezes the brass bell between both forearms, eyes narrowed", "He ties the wet rope around the brass bell, jaw tight"]
    .map((x) => ({ yer: "", ara: "", seslendirme: "Yaşlı kaptan sisin içinde durmadan çanı çaldı!", prompt: `${x}. Close-up of the face, focusing on his single amber eye.` })) }, "sinematik", konu);
  const a = yaz(KAPTAN("one single amber eye in the middle of his face, a dark leather eye patch over the left eye"));
  // Son sahnede ipi bağlayan eller kadraja girer (31 Aralık): çekim gözü değil işi gösterir.
  assert.ok(a.sahneler.every((x, i) => /, an amber right eye, /.test(x.prompt) && (i === 2 ? /both hands in the frame/ : /focusing on his amber eye/).test(x.prompt)) && !/middle of his face|single amber eye/.test(a.metin), a.metin);
  assert.match(yaz(KAPTAN("one good amber eye"), undefined, "Yaşlı kaptan torununu çanla arar").metin, /an amber right eye, a dark leather eye patch over the left eye/);
  assert.match(yaz(KAPTAN("one amber eye"), undefined, "Yaşlı kaptan torununu çanla arar").metin, /tall and weathered, one amber eye, /);
  assert.match(yaz(KAPTAN("one amber eye")).metin, /an amber right eye, a dark leather eye patch over the left eye/);
  assert.match(yaz(KAPTAN("one blue eye and one brown eye")).metin, /one blue eye and one brown eye/);
  assert.match(yaz(KAPTAN("one amber eye"), "He hauls the brass bell toward his chest, back bending").metin, /the brass bell, a heavy bell made of tarnished yellow brass/);
  // Bir eliyle salladığı çan gerçekten avuç içi kadar olabilir.
  assert.match(yaz(KAPTAN("brown eyes"), "He lifts the brass bell off the wet table, back bending").metin, /a heavy, palm-sized bell/);
  assert.doesNotMatch(yaz(KAPTAN("brown eyes"), "He walks along the pier, both of his arms wrapped around the brass bell").metin, /palm-sized/); // arıcının kucağındaki kovan (31 Aralık)
});

test("tarifi yazılmayan taşıt her sahnede aynı renktedir, yanan evdeki final kırık köprüye taşınmaz", () => {
  const KOPRU = "The crumbling concrete bridge structure with rusted steel rebar. The broken road lies on the left, the burning house stands on the right. A pale grey sky, drifting smoke. Soft daylight";
  const KURYE = "A woman in her late twenties, athletic build, tan skin, hazel eyes, dark brown hair in a bun, wearing a cropped black nylon jacket, violet canvas trousers and dark grey leather boots";
  const yaz = (cumleler, { yerler = [], konu = "Motokurye yıkılan köprüden geçer", ...ek } = {}, tarz = "macera") => olc({ ...paket({ dunya: KOPRU, karakter: KURYE, ...ek }), sahneler: cumleler
    .map((x, i) => ({ yer: yerler[i] || "", ara: "", seslendirme: "Genç kurye yıkılan köprüde durmadan ileri sürdü!", prompt: `${x}. Dust drifts past her face. Waist-up medium tracking shot, 35mm lens.` })) }, tarz, konu).sahneler.map((x) => x.prompt);
  const SUR = "She drives the motorcycle hard toward the gap, leaning low", ATLA = "She leaps the motorcycle across the gap, arms braced", CIK = "She runs up the charred stairs, legs driving";
  const a = yaz([SUR, ATLA, CIK]);
  assert.ok(/drives the dark green motorcycle/.test(a[0]) && /leaps the dark green motorcycle/.test(a[1]), a.join("\n"));
  // Bir sahne rengini söylüyorsa ötekiler onu alır; tarifli, tek sahnelik, başkasının ve tek tonlu dünyanın taşıtı değişmez.
  assert.match(yaz([SUR.replace("the motorcycle", "the old red motorcycle"), ATLA, CIK])[1], /leaps the red motorcycle/);
  assert.match(yaz([SUR, ATLA, CIK], { nesne: { ad: "the motorcycle", tarif: "a heavy matte silver motorcycle with a round headlight and a torn seat" } })[1], /leaps the motorcycle/);
  assert.match(yaz([SUR, CIK, "She pushes the wet door open, shoulder first"])[0], /drives the motorcycle/);
  assert.match(yaz([SUR.replace("motorcycle", "car"), "She runs past the police car, legs driving", CIK])[0], /drives the car/);
  assert.match(yaz([SUR, ATLA, CIK], {}, "noir")[0], /drives the motorcycle/);
  // Yalnız "wooden" denen kayık rengini söylememiştir; dünyada anılan, sepeti üstünde tarif edilen taşıt da aynı renktedir (226, 76, 232. denemeler).
  const kayik = yaz(["She sands the curved edge of the wooden boat", "She pushes the heavy wooden boat off the rocks, back bending", CIK]);
  assert.match(yaz(["She leans forward in the swaying boat", "She pulls the wooden boat ashore, back bending", CIK])[0], /in the swaying brown wooden boat/);
  assert.ok(/of the brown wooden boat/.test(kayik[0]) && /pushes the heavy brown wooden boat/.test(kayik[1]), kayik.join("\n"));
  const kiyi = yaz(["She unties the knots on the boat", "She pushes the boat off the rocks, back bending", CIK], { dunya: "A rocky shore with wet dark stones. The small wooden boat lies on the left, the tall lighthouse stands on the right. A pale sky. Soft daylight" });
  assert.ok(/The small brown wooden boat lies on the left/.test(kiyi[0]) && /pushes the brown wooden boat/.test(kiyi[1]), kiyi.join("\n"));
  assert.match(yaz([SUR.replace("motorcycle", "bicycle"), ATLA.replace("motorcycle", "bicycle"), CIK], { nesne: { ad: "the medicine", tarif: "white cardboard medicine boxes, palm-sized, held in a wicker basket on the bicycle" } })[0], /drives the dark green bicycle/);
  // Birleşik ad bölünmez, malzemesi belli tekneye ahşap yazılmaz.
  const cift = (ad, oteki = ad) => yaz([`She steers the ${ad} hard to the side, leaning low`, `She pushes the ${oteki} off the rocks, back bending`, CIK]).slice(0, 2).map((x) => x.match(/(?:steers|pushes) the [\w -]*?(?= hard| off)/)[0]);
  assert.deepEqual(cift("delivery van"), ["steers the dark blue delivery van", "pushes the dark blue delivery van"]);
  // Yük arabası yük treni değildir; tekerin altına konan taş avuç kadar değildir (43. paket, 253. deneme).
  assert.deepEqual(cift("cargo cart"), ["steers the brown wooden cargo cart", "pushes the brown wooden cargo cart"]);
  assert.deepEqual(cift("cargo boat"), ["steers the cargo boat", "pushes the cargo boat"]);
  const tas = (son) => yaz(["She grips the grey stone with both hands", son, CIK], { nesne: { ad: "the grey stone", tarif: "a large, smooth grey granite stone with rounded edges, palm-sized" } }).slice(0, 2).join(" ");
  assert.doesNotMatch(tas("She thrusts the grey stone under the spinning wheel"), /palm-sized/);
  assert.match(tas("She lays the grey stone on the wall"), /palm-sized/);
  assert.deepEqual(cift("old fishing boat", "boat"), ["steers the old brown wooden fishing boat", "pushes the brown wooden boat"]);
  for (const x of ["rescue boat", "speed boat", "inflatable boat"]) assert.deepEqual(cift(x), [`steers the ${x}`, `pushes the ${x}`]);
  // Renk yalnız taşıtın öbeğine girer; özneye, ele, dalgaya yazılmaz.
  for (const [cumle, beklenen] of [["The man drives the car", "The man drives the dark blue car"], ["The girl steers her boat", "The girl steers her brown wooden boat"], ["The dog pulls the sled", "The dog pulls the brown wooden sled"], ["His hand grips the bicycle", "His hand grips the dark green bicycle"],
    ["The courier leaves his motorcycle beside the bridge", "The courier leaves his dark green motorcycle beside the bridge"], ["The wave lifts the fishing boat", "The wave lifts the brown wooden fishing boat"], ["The boy pushes his old hay cart", "The boy pushes his old brown wooden hay cart"], ["The dust hides the road as the truck turns", "The dust hides the road as the dark blue truck turns"]]) {
    const x = yaz([`She runs along the wet road, legs driving. ${cumle}`, `She drags the heavy crate, back bending. ${cumle}`, CIK]).slice(0, 2);
    for (const y of x) {
      assert.ok(y.includes(beklenen), `${beklenen}: ${y}`);
      for (const [, obek] of y.matchAll(/\b(?:dark green|dark blue|brown wooden) ((?:[\w-]+ ){0,3}?(?:car|boat|sled|bicycle|motorcycle|cart|truck))\b/g)) assert.doesNotMatch(obek, /\b(?:the|an?|his|her|its|their)\b/);
      assert.equal((y.match(/dark green|dark blue|brown wooden/g) || []).length, 1, y);
    }
  }
  // "In open air between the bridge gap" köprünün kendisidir; koridordaki final yerinde kalır.
  const KORIDOR = "Inside the smoky hallway of the burning house";
  const b = yaz([SUR, ATLA, CIK, "She holds the inhaler to the lips of the sleeping man, leaning close"], { yerler: ["", "Elsewhere, in open air between the bridge gap", KORIDOR, KORIDOR] });
  assert.deepEqual(b.map((x) => /crumbling concrete bridge/.test(x)), [true, true, false, false], b.join("\n"));
});

test("belgeselde yaban hayvanının takısı olmaz; evcil hayvan, kuşun kendi tüyü, masal dünyası ve konunun istediği eşya kalır", () => {
  const AYI = "A mother polar bear with a massive build, thick creamy-white fur, small black nose and dark eyes. Her fur is matted with ice crystals. One single bright turquoise bead is embedded deep within her thick neck fur as a unique mark";
  const yaz = (karakter, tarz = "doga", konu = "Anne kutup ayısı yavrusunu kıyıya taşır", ek = {}) => olc({ ...paket({ karakter, ...ek }), sahneler: ["The bear runs over the cracked ice, paws pounding", "The bear drags the cub out of the water, shoulders straining", "The bear pushes through the deep snow, head low"]
    .map((x) => ({ yer: "", ara: "", seslendirme: "Anne ayı kırılan buzda durmadan kıyıya koştu!", prompt: `${x}. The turquoise bead glints on its neck. Waist-up medium tracking shot, long telephoto lens.` })) }, tarz, konu);
  const a = yaz(AYI);
  assert.ok(!/bead|turquoise/.test(a.metin) && a.sahneler.every((x) => /dark eyes, a small pale scar above the left eye\. Her fur is matted/.test(x.prompt)), a.metin);
  const TILKI = "A young red fox with thick orange fur, a white chest and amber eyes, wearing a small cyan silk scarf around its neck";
  assert.ok(!/scarf/.test(yaz(TILKI, "doga", "Kaçan tilki büyük nehri geçer").metin));
  // "Polar bear mother" da hayvandır; aynı parçadaki göz rengi boncukla birlikte düşmez.
  const ANNE = yaz("A polar bear mother with thick white fur, dark brown eyes and one single bright turquoise bead embedded within her thick neck fur");
  assert.ok(!/bead/.test(ANNE.metin) && /thick white fur, dark brown eyes, a small pale scar above the left eye/.test(ANNE.metin), ANNE.metin);
  assert.match(yaz(TILKI, "sinematik", "Kaçan tilki büyük nehri geçer").metin, /cyan silk scarf/);
  assert.ok(!/bead/.test(yaz(AYI, "sinematik").metin));
  assert.match(yaz("A black-capped crow with glossy feathers, a white collar of feathers and dark eyes").metin, /white collar of feathers/);
  assert.match(yaz(AYI, "pixar").metin, /turquoise bead/);
  assert.match(yaz(AYI, "doga", "Boynunda boncuk olan ayı yavrusunu arar").metin, /turquoise bead/);
  assert.match(yaz("A scruffy brown terrier dog with wiry fur and dark eyes, wearing a red leather collar").metin, /red leather collar/);
  assert.match(yaz("A woman in her thirties, brown eyes, black hair, wearing a grey coat, dark trousers and a red wool scarf").metin, /red wool scarf/);
});

test("kimdi ve neydi ile biten cümle sorudur; kucakta koşulan puset değil bebektir", () => {
  const yaz = (ses, prompt = "He runs down the long dune, boots sliding in the sand") => olc({ ...paket(), sahneler: paket().sahneler.map((x, i) => (i === 1 ? { ...x, seslendirme: ses, prompt: `${prompt}. Waist-up medium tracking shot, 35mm lens.` } : x)) });
  const SAHTE = "soru olmayan cümlede soru işareti";
  for (const x of ["Durakta tek başına ağlayan kimdi?", "Kapının ardındaki ses neydi?", "Bu eski anahtar kiminki?", "Son trenin yolcusu kimmiş?", "Bunca yol nedendi?"]) assert.ok(!yaz(x).kusurlar.includes(SAHTE), x);
  for (const x of ["Göçebe suyun yanına kaçtı?", "Kapıda kimse yoktu?"]) assert.ok(yaz(x).kusurlar.includes(SAHTE), x);
  const kos = (x) => yaz("Hiçbir araba durmadı, koştu!", x).sahneler[1].prompt;
  assert.match(kos("He runs through the snow, both of his arms wrapped around the baby stroller"), /arms wrapped around the bundled baby\./);
  assert.match(kos("He pushes the baby stroller through the deep snow, back bending"), /pushes the baby stroller/);
  assert.match(kos("He holds the baby stroller against his chest, running through the snow"), /holds the bundled baby against his chest/);
  for (const x of ["He holds the stroller in place, leaning into the wind", "He carries the stroller up the icy stairs", "He holds the stroller close to the wall, back bending"]) assert.match(kos(x), /(?:holds|carries) the stroller/, x);
});

test("gece filminde ışığın doğduğunu anlatan yan cümle bütünüyle düşer, yanındaki iş kalır", () => {
  const GARAJ = "Interior of a dim garage, concrete floor, wooden workbenches. The workbench lies on the left, the heavy garage door stands on the right. Nighttime, pitch black sky visible through a high window, dim warm tungsten lamp light";
  const yaz = (cumle, dunya = GARAJ) => olc({ ...paket({ dunya }), sahneler: paket().sahneler.map((x, i) => (i === 2 ? { ...x, prompt: `${cumle}. Waist-up medium tracking shot, 35mm lens.` } : x)) }, "duygu", "Baba bir gecede bisiklet yapar").sahneler[2].prompt;
  assert.match(yaz("He pushes the bicycle forward as the morning light begins to filter through the door, back bending"), /pushes the bicycle forward, back bending\./);
  assert.match(yaz("He pushes the bicycle forward as the first morning light breaks over the wall and lifts the seat"), /forward as the first light breaks over the wall and lifts the seat\./);
  assert.match(yaz("As the morning breaks, he pushes the bicycle forward"), /\. He pushes the bicycle forward\./);
  assert.match(yaz("He pushes the bicycle forward as the lamp light begins to fade, back bending"), /as the lamp light begins to fade, back bending/);
  assert.match(yaz("He pushes the bicycle forward as the morning light begins to filter through the door", GARAJ.replace("Nighttime, pitch black sky", "Early morning, pale sky")), /as the morning light begins to filter through the door\./);
});

test("koşu kamerası yalnız koşanındır, sahipsiz gölge çizilmez, karın altı su altı değildir", () => {
  const KAR = "A vast, snow-covered mountain slope under a pale grey sky. The deep snow drifts lie on the left, the jagged granite peaks stand on the right. Diffuse daylight";
  const ON = "Three-quarter front tracking shot showing the whole face, moving back in front of him at running speed, crisp detail";
  const yaz = (is, { kamera = ON, ses = "Köpeğinin sesi karın altından geliyordu, durmadan kazdı!" } = {}) => {
    const x = olc({ ...paket({ dunya: KAR, karakter: ADAM.replace("sand-colored linen coat", "navy blue parka") }), sahneler: paket().sahneler.map((s, i) => (i ? s : { ...s, seslendirme: ses, prompt: `${is}. ${kamera}.` })) }, "macera", "Dağcı çığ altında kalan köpeğini kurtarır");
    return { metin: x.sahneler[0].prompt, kusurlar: x.kusurlar };
  };
  const KAZAR = "He kneels on the frozen slope, digging into the thick snow from right to left toward the deep drifts. His breath forms thick clouds in the cold air";
  assert.match(yaz(KAZAR).metin, /Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame\./); // kazan adamın elleri de karededir (35. paket)
  assert.match(yaz("He pulls the grandson and the dog close on the bench, one arm around each of them", { kamera: "Medium wide shot, 35mm, tracking shot moving back in front of him at running speed" }).metin, /Medium wide shot, eye-level, gentle push-in, him and the dog both whole in the frame\./);
  assert.match(yaz("He kneels and claws at the ice, digging down into the snow").metin, /gentle push-in/);
  assert.match(yaz("He braces his trembling legs against the rock, straining to hold the rope").metin, /gentle push-in/); // fıçıyı tutan hamal koşu kamerasıyla çekilecekti
  // Elinin altındaki işi yapan yerindedir; aynı fiiller yolda geçiyorsa (yön, bacak, adım) kamera kalır (denetim, #831).
  for (const x of ["He strains to lift the heavy iron lid, jaw set", "She pours the hot tea with trembling hands", "He opens the letter slowly, eyes narrowed", "She stirs the soup, steam curling up", "He bends over the map, tracing the coast", "She shields the candle with one palm", "He tears the sealed envelope open", "She whispers to the dog, one hand on its collar", "He struggles to untie the frozen knot"]) assert.match(yaz(x).metin, /gentle push-in/, x);
  for (const x of ["He strains against the wind from left to right toward the tower", "She raises the torch high, legs driving", "He opens the gate and bursts into the yard", "She shields her face, boots striking the ice", "He struggles to keep up with the horse", "He tears after the thief", "She lifts the hem of her coat. Her boots pound the snow"]) assert.match(yaz(x).metin, /at (?:running|walking) speed/, x);
  assert.match(yaz("He braces himself, sprinting through the falling rocks").metin, /at running speed/);
  // "He watches the sliding cargo cart ... at running speed" (243. deneme): durup baktığı açıkça yazılanın önünden koşulmaz; bakarken koşan, kürek çeken, atta giden yol alır.
  for (const x of ["He watches the sliding cargo cart from right to left", "He stares at the runaway wagon, jaw set", "He freezes, eyes locked on the rolling barrel"]) assert.match(yaz(x).metin, /gentle push-in/, x);
  for (const x of ["He watches the wolf over his shoulder, legs pumping through the snow"]) assert.match(yaz(x).metin, /at (?:running|walking) speed/, x);
  assert.match(yaz("He climbs up the icy slope, shoulders heaving").metin, /moving back in front of him at walking speed, crisp detail/);
  // Tanınmayan fiilde kamera cümlesi olduğu gibi kalır: yanlışlıkla duran sahne, hızlı kameradan kötüdür (denetim, #784).
  for (const x of ["He darts between the grey trees", "He crosses the river", "He cuts through the deep drifts", "He crashes through the door", "He dives under the falling beam", "He storms down the corridor", "He follows the trail of blood", "He clutches the satchel, weaving between the cars", "He sits in the kayak, paddling through the rapids", "He looks back over his shoulder, legs pumping through the snow", "He holds the torch high and heads down the tunnel", "He grips the reins as the horse tears across the plain"]) assert.match(yaz(x).metin, /moving back in front of him at running speed/, x);
  for (const x of ["The camera keeps moving back in front of him at running speed", "The shot is moving back in front of him at running speed"]) assert.match(yaz(KAZAR, { kamera: `${x}, 35mm lens` }).metin, / The camera pushes in gently, 35mm lens\./, x);
  for (const x of ["He runs down the long slope, boots sliding in the snow", "Soaked, he sprints through the deep snow, legs driving", "He drives the dog sled across the ice, leaning low", "He clutches the rope, jaw set. He runs toward the drifts"]) assert.match(yaz(x).metin, /moving back in front of him at running speed/, x);
  // Kutuyu açanın, diz çökenin önünden yürüyüş hızıyla kaçılmaz; atta, salda, trende oturan ya da yürürken bir şey açan yol alır.
  const YURUYUS = { kamera: "Three-quarter front tracking shot showing the whole face, moving back in front of him at walking speed" };
  for (const x of ["He opens the small wooden box on the stone pedestal, his expression softening into realization", "He kneels in the deep snow, digging with both hands"]) assert.match(yaz(x, YURUYUS).metin, /whole face(?: and both hands in the frame)?, gentle push-in\.|gentle push-in, (?:the whole face and both hands|him and the boy both whole) in the frame\./, x);
  for (const x of ["He heaves his entire weight against the ancient column from left to right, shoulders straining", "He kneels on the wooden boat, pulling the boy close with one arm", "He settles back as the lamp glows, shoulders dropping", "He pulls his wool cap off and bows his head", "He holds the glowing crystal in both hands, leaning toward the massive head", "He leans over the sleeping baby, breath held"]) assert.match(yaz(x, YURUYUS).metin, /whole face(?: and both hands in the frame)?, gentle push-in\.|gentle push-in, (?:the whole face and both hands|him and the boy both whole) in the frame\./, x);
  for (const x of ["He leans his shoulder into the wind and walks along the ridge", "He pulls the scarf close to his chin, boots digging into the mud", "He sits back on the horse as it trots along the shore", "He sinks into the water and swims toward the raft", "He grips the reins, leaning forward as the horse tears across the plain", "He leans down over the handlebars, legs pumping", "He holds the lamp high, bending low as he moves down the tunnel"]) assert.match(yaz(x, YURUYUS).metin, /moving back in front of him at walking speed/, x);
  // Diz çökenin yönü elindeki işindir (244. deneme): "toward the path" onu yürütmez. Kızakta diz çöken, kalkıp koşan yol alır.
  assert.doesNotMatch(yaz("He kneels in the thick sludge, placing the wooden pieces one by one in front of the boy from right to left toward the path", YURUYUS).metin, /walking speed/);
  // "Soaked, she reaches down ... to retrieve the cream envelope" (342. deneme): yerden bir şey alan da yürümez; alıp yürüyen yürür.
  for (const x of ["Soaked, he reaches down from right to left toward the muddy path to retrieve the envelope", "He bends down to pick up the coin", "He reaches out to touch the cold iron bell"]) assert.doesNotMatch(yaz(x, YURUYUS).metin, /walking speed/, x);
  for (const x of ["He bends down to pick up the coin, then walks toward the gate", "He leans forward to lift the cart, pushing it along the road", "He reaches for the far bank, wading through the river"]) assert.match(yaz(x, YURUYUS).metin, /walking speed/, x);
  for (const x of ["He kneels on the sled, sliding down toward the village", "He kneels, then rises and walks toward the gate", "He kneels at the door. He runs toward the gate"]) assert.match(yaz(x, YURUYUS).metin, /walking speed/, x);
  for (const x of ["He opens the wooden door and steps into the hall", "He opens the umbrella as the crowd surges", "He opens his arms and heads for the finish line", "He sits on the horse, crossing the shallow river", "He sits on the wooden raft, both hands on the pole", "He looks at the folded map, brows tight", "He kneels, then crawls under the beam"]) assert.match(yaz(x, YURUYUS).metin, /moving back in front of him at walking speed/, x);
  // Koşan çocuktur, kollarını açan durur (297. deneme); kollarını açıp yürüyen yol alır.
  for (const x of ["He opens his arms wide as the little boy runs toward him from the right", "He pulls the boy into a tight embrace, draping his coat over his shoulders"]) { const m = yaz(x, YURUYUS).metin; assert.match(m, /gentle push-in/, x); assert.doesNotMatch(m, /walking speed|tracking shot, gentle/, x); }
  for (const x of ["He spreads his arms and walks along the wall", "He opens his arms for balance on the high wire", "He stretches out his arms, running toward the boy"]) assert.match(yaz(x, YURUYUS).metin, /at (?:walking|running) speed/, x);
  assert.match(yaz("He pulls the loaded sled along the ridge, legs driving", { kamera: YURUYUS.kamera.replace("walking", "pulling") }).metin, /in front of him at walking speed/);
  assert.match(yaz("He rolls out dough on the wooden counter, flour puffing", { kamera: YURUYUS.kamera.replace("walking", "working") }).metin, /showing the whole face, gentle push-in|shot, eye-level, gentle push-in, the whole face and both hands in the frame/);
  const GOLGE = `${KAZAR}. A single patch of dark shadow sits in the center`;
  assert.ok(!/shadow/.test(yaz(GOLGE).metin) && !/shadow/.test(yaz(`${KAZAR}. A dark shadow falls across the snowy slope`).metin));
  assert.match(yaz(GOLGE, { ses: "Üzerine düşen dev gölge kimindi, dağcı bilmiyordu!" }).metin, /dark shadow sits in the center/);
  assert.match(yaz(`${KAZAR}. His shadow stretches down the slope before him`).metin, /His shadow stretches/);
  const SU_ALTI = (x) => yaz(x).kusurlar.some((k) => /su altında geçiyor/.test(k));
  assert.ok(!SU_ALTI(`${KAZAR}. His eyes are fixed on a point beneath the surface`));
  assert.ok(SU_ALTI("He pushes the heavy stone aside beneath the surface, bubbles rising past his face") && SU_ALTI("He drags the rope under the water, arms straining"));
});

test("sahne sığmayınca filmin cevabını söyleyen gölge ve son hâl, doku cümlesinden önce kesilmez", () => {
  const UZUN = "Interior of a vast ancient stone temple with towering cracked marble pillars, carved limestone walls and a wide floor of broken flagstones. The sealed chest lies on the left, the toppled stone slab stands on the right. Pale grey morning daylight falls through a collapsed section of the roof, fine limestone dust hanging in the air";
  const EK = { dunya: UZUN, karakter: "A lean man in his early forties with short dark hair greying at the temples, a trimmed beard, brown eyes, tanned skin and a thin scar across the left eyebrow, wearing a crimson wool cloak over a padded brown leather tunic, a wide belt with a round iron buckle, dark grey trousers and worn knee-high leather boots", ikinci: { ad: "the second warrior", tarif: "A broad-shouldered woman in her thirties with long braided black hair, a dark green wool cloak over a brown leather breastplate, grey trousers and tall laced boots" }, nesne: { ad: "the sealed chest", tarif: "A knee-high oak chest bound with tarnished silver bands, a heavy iron clasp on the front and a polished bronze mirror fixed inside the lid" } };
  const TOZ = "Tiny grains of pale limestone dust drift slowly down between the cracked marble pillars and settle on the broken flagstones around the open chest", ISILTI = "Small glints of light bounce off the tarnished silver bands of the lid", BEZ = "A torn banner of faded ochre cloth sways gently above the broken flagstones beside the collapsed wall";
  const yaz = (cumleler, ses) => olc({ ...paket(EK), sahneler: paket().sahneler.map((x, i) => (i === 2 ? { ...x, seslendirme: ses, prompt: `${cumleler.join(". ")}. Waist-up medium tracking shot, 35mm lens.` } : x)) }, "macera", "İki savaşçı tapınaktaki sandığı açar").sahneler[2].prompt;
  const AYNA = ["He flings the lid of the sealed chest wide open, eyes brightening with sudden realization, shoulders dropping in relief", "The second warrior stands beside him, one hand on the cracked slab, watching the light", "The bright daylight hits the bronze mirror, casting the giant shadow onto the pillars", TOZ, BEZ, ISILTI];
  const golgeli = yaz(AYNA, "Meğer o korkunç gölge, sandığın içindeki aynadan geliyordu!");
  assert.ok(golgeli.length <= 1600 && golgeli.includes("casting the giant shadow onto the pillars") && golgeli.includes("a dark green wool cloak over a brown leather breastplate") && !golgeli.includes(TOZ), golgeli);
  assert.ok(!yaz(AYNA, "Meğer aradıkları şey, sandığın içindeki eski bir aynaydı!").includes("casting the giant shadow"));
  const SON_HAL = "The old slab now rests across the gap, stopping the pale sand from leaking";
  const sonHal = yaz([AYNA[0], AYNA[1], TOZ, BEZ, ISILTI, SON_HAL], "Taş artık zemindeki o büyük yarayı kapatıyor.");
  assert.ok(sonHal.length <= 1600 && sonHal.includes(SON_HAL) && !sonHal.includes(BEZ), sonHal);
});

test("on dört yaşındaki çırak yetişkin çizilmez, onarılan uçurtma yırtık kalmaz, terasın balkonu ayrı yer sayılmaz", () => {
  const KULE = "The stone terrace of a tall round tower, weathered grey granite blocks. The wide sea lies on the left, the tower door stands on the right. A pale overcast grey sky, soft daylight";
  const CIRAK = "A man in his 14s, slender build, dark brown eyes, short black hair, wearing a coarse linen tunic, dusty ochre trousers and brown leather sandals";
  const yaz = (ek = {}, cumleler = ["He leans hard against the stone railing, pulling the thread", "He pulls the thread through the torn silk, shoulders heaving", "He throws the repaired silk kite into the wind, arms swinging up"], yerler = ["", "Inside the stone balcony, weathered granite", ""]) =>
    olc({ ...paket({ dunya: KULE, karakter: CIRAK, nesne: { ad: "the colorful kite", tarif: "a large, torn orange silk kite, made of thin weathered fabric and wooden struts" }, ...ek }), sahneler: cumleler.map((x, i) => ({ yer: yerler[i], ara: "", seslendirme: "Genç çırak rüzgâra karşı ipi bırakmadan çekti!", prompt: `${x}. The colorful kite snaps in the wind. Waist-up medium tracking shot, 35mm lens.` })) }, "tarih", "Genç çırak yırtılan kanadı onarır").sahneler.map((x) => x.prompt);
  const a = yaz();
  assert.ok(a.every((x) => /^A 14-year-old boy, slender build/.test(x)), a[0]);
  assert.ok(a.every((x) => /the colorful kite, a large orange silk kite, made of/.test(x)), a[2]);
  assert.ok(/The stone terrace of a tall round tower/.test(a[1]) && !/balcony/.test(a[1]), a[1]);
  // Yırtığı hiçbir sahne söylemiyorsa ya da onarılmıyorsa tarif kalır; karşıdaki balkon başka yerdir.
  assert.match(yaz({}, ["He leans hard against the stone railing, pulling the thread", "He pulls the thread through the torn silk, shoulders heaving", "He throws the silk kite into the wind, arms swinging up"])[0], /a large, torn orange silk kite/);
  assert.match(yaz({}, undefined, ["", "Elsewhere, on the opposite stone balcony", ""])[1], /opposite stone balcony/);
  for (const [once, sonra] of [["A woman in her 25s, tall build", "A 25-year-old woman, tall build"], ["A man in his 82s, thin build", "An 82-year-old man, thin build"], ["A man in his early teens, slender build", "A boy in his early teens, slender build"], ["A boy in his 7th year, slender build", "A 7-year-old boy, slender build"], ["An old woman in her 81st year, thin build", "An 81-year-old woman, thin build"], ...["A student in his 3rd year", "A soldier in his 5th year", "A doctor in her 6th year", "A prisoner in his 12th year", "A sailor in his 20th year", "A man in his 5th year"].map((x) => [`${x}, slender build`, `${x}, slender build`]), ["A man in his early 40s, broad build", "A man in his early 40s, broad build"], ["A woman in her late teens, slim build", "A woman in her late teens, slim build"],
    ["An old woman in her 82s, thin build", "An 82-year-old woman, thin build"], ["A man in his 12 years, slender build", "A 12-year-old boy, slender build"], ["A woman of nine years, slender build", "A 9-year-old girl, slender build"], ["A young fisherman in his 14s, slender build", "A 14-year-old boy, slender build"], ["A young apprentice in his 16s, slender build", "A 16-year-old apprentice boy, slender build"]])
    assert.ok(yaz({ karakter: CIRAK.replace("A man in his 14s, slender build", once) })[0].startsWith(sonra), once);
  // "Eyes fixed ahead" ya da başka eşyanın onarılması atkının yırtığını silmez.
  for (const x of ["He runs along the terrace, eyes fixed ahead", "He lifts the repaired wooden ladder over the wall, back bending"]) assert.match(yaz({ nesne: { ad: "the red scarf", tarif: "a torn red wool scarf, frayed at both ends" } }, ["He leans hard against the stone railing, his torn red scarf flying", "He pulls the rope hand over hand, shoulders heaving. The red scarf whips", `${x}. The red scarf whips`])[2], /the red scarf, a torn red wool scarf/, x);
});

test("konunun adını koyduğu eşya ya da ses filmde yoksa bilinir; tanınmayan söz hiçbir şey yapmaz", () => {
  const film = (...x) => ({ sahneler: x.map((olay) => ({ olay, seslendirme: olay })) });
  const F = film("Yaşlı adam karda köpeğini arar.", "Yaşlı adam ağır ağır yürür, izleri takip eder.");
  // Denetimin 41 konuluk denemesinden (#788): zarf, duygu, kişi, beden, yer adı ve "ile kaplı" araç değildir.
  for (const x of ["Asker asla geri dönmez", "Kadın böyle bir gece görmemişti", "Çocuk özellikle geceyi seçer", "Çoban yayla yolunda kalır", "Kışla nöbetçisi kapıyı açar", "İşçi azimle duvarı örer", "Kadın ısrarla kapıyı çalar", "Genç hırsla koşar", "Çırak hevesle işe başlar", "Anne şefkatle bebeğini sarar", "Bekçi sadakatle bekler", "Gelin mutlulukla döner", "Çocuk şaşkınlıkla bakar", "Yaşlı adam yalnızlıkla boğuşur", "İki kardeş tesadüfle buluşur", "Asker ölümle yüzleşir", "Kadın geçmişiyle yüzleşir", "Yaşlı adam hafızasıyla savaşır", "Kız gülümsemesiyle herkesi kandırır", "Palyaço kahkahayla güler", "Boksör mücadeleyle kazanır", "Asker canıyla öder", "İşçi tüm gücüyle iter", "Adam bacağıyla kapıyı iter", "Dağcı buzla kaplı duvara tırmanır", "Kaptan fırtınayla boğuşarak ilerler", "Kurtla karşılaşan çoban kaçar", "Yaşlı kadın komşusuyla barışır", "Ayşe ile Mehmet kaçar", "Çoban ile köpeği dağda kalır", "Kız tarla yolunda kaybolur", "Kemancı kendi sesinden korkar", "Çocuk annesinin sesinden uzaklaşır", "Işıkla dolu odada uyanır", "Fenerle dolu sokakta koşar", "Halatla örülü köprüden geçer", "Neyle karşılaşacağını bilmeyen adam mağaraya girer"]) assert.equal(konununAraci(x, F), "", x);
  for (const [x, arac] of [["Kız uçurtmasıyla çatıdan iner", "uçurtmasıyla"], ["Demirci çekiciyle zinciri kırar", "çekiciyle"], ["Asker telsiz ile yardım ister", "telsiz"], ["Kör adam bastonuyla yolu bulur", "bastonuyla"], ["Çoban sürüsünü kaval sesinden bulur", "kaval sesi"], ["Dağcı köpeğini havlama sesinden bulur", "havlama sesi"]]) assert.equal(konununAraci(x, F), arac, x);
  for (const [x, f] of [["Balıkçı teknesiyle açılır", "Balıkçı sandalı dalgalara iter."], ["Kör adam bastonuyla yolu bulur", "Kör adam değneğini yere vurur."], ["Baba bebeği ağlama sesinden bulur", "Bebek enkazın altında ağlıyordu."], ["Bekçi el feneriyle çocuğu arar", "Bekçinin fenerinin ışığı söner."]]) assert.equal(konununAraci(x, film(f)), "", x);
  // Eski hazır senaryonun olayı İngilizcedir, dizi bölümünün konusu uzundur: ikisinde de susulur.
  assert.equal(konununAraci("Kız uçurtmasıyla çatıdan iner", film("The girl runs over the roof.")), "");
});

test("tamirci sahnesi yağmurlu sokağa taşınmaz, yatakta uyuyan dede saatçinin tarifini almaz", () => {
  const SOKAK = "Dark cobblestone street, wet and reflective. The narrow alleyway lies on the left, the closed wooden shop doors stand on the right. Nighttime under a heavy charcoal sky, torrential rain falling vertically";
  const KIZ = "A woman in her early 20s, slender build, pale skin, deep hazel eyes, messy chestnut hair, wearing a long dark navy wool coat, charcoal grey cotton trousers and worn black leather boots";
  const SAATCI = { ad: "the watchmaker", tarif: "an elderly man with white thinning hair, wrinkled skin, wearing a stained beige canvas apron over a grey linen shirt" };
  const KOSAR = "She runs from right to left toward the distant shop lights, the vintage watch pressed against her chest";
  const TEZGAH = "She leans forward, offering the vintage watch to the watchmaker. The workbench is covered in fine metallic dust and tiny gears";
  const YATAK = "She leans over the bed, pressing the ticking vintage watch against the ear of the sleeping grandfather";
  const yaz = (cumleler = [KOSAR, TEZGAH, YATAK], { yerler = ["", "Inside the small dark workshop, wooden counters and cluttered tools", "Inside the dim bedroom, soft shadows and a heavy wooden bed"], ikinci = SAATCI, dunya = SOKAK } = {}) =>
    olc({ ...paket({ dunya, karakter: KIZ, ikinci, nesne: { ad: "the vintage watch", tarif: "a palm-sized circular brass timepiece with a cracked glass face" } }), sahneler: cumleler.map((x, i) => ({ yer: yerler[i], ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. Waist-up medium shot, 50mm lens` })) }, "duygu", "Genç kız, hasta dedesinin eski saatini gece yağmurunda kapı kapı dolaşıp tamir ettirir");
  const a = yaz(), s = a.sahneler.map((x) => x.prompt);
  // "The dry river bed" yatak değildir.
  assert.match(yaz([KOSAR, TEZGAH, "She runs along the dry river bed laughing, the watch high in her hand"]).sahneler[2].prompt, /cobblestone street/);
  assert.match(s[1], /Inside the small dark workshop/);
  assert.doesNotMatch(s[1], /cobblestone/);
  assert.match(s[2], /Inside the dim bedroom/);
  assert.match(s[1], /Second character: the watchmaker/);
  assert.doesNotMatch(s[2], /Second character/);
  assert.ok(a.kusurlar.some((k) => /ucuncu alanında yazılmamış/.test(k)), a.kusurlar.join(" | "));
  // Odasının eşyasını anmayan son sahne eskisi gibi ana mekâna döner.
  assert.match(yaz([KOSAR, TEZGAH, "She lifts the ticking watch high and laughs, shoulders loose"]).sahneler[2].prompt, /cobblestone street/);
  // "The baby sleeps soundly beside her" (340. deneme): bebeğin başındaki anne, final diye gecelikle meydana taşınmaz.
  const EVDE = ["", "Inside the dim hallway of a stone house", "Inside the dim hallway of a stone house"];
  for (const x of ["The baby sleeps soundly beside her as she lifts the watch", "She sets the ticking watch on the table and laughs, shoulders loose"]) assert.match(yaz([KOSAR, "She carries the vintage watch from the bright doorway into the dark hallway", x], { yerler: EVDE }).sahneler[2].prompt, /Inside the dim hallway of a stone house/, x);
  // "Side light from the window" (342. deneme): kırda geçen filmin vagon ve oda sahnesi çamurlu yola taşınmaz; penceresi, duvarı, mumu olmayan son sahne eskisi gibi döner.
  const KIR_YOLU = "Exterior of a muddy rural path, damp earth and scattered pebbles. The muddy path lies on the left, a dense thicket of dark pine trees stands on the right. Overcast gray sky, persistent soft rain";
  const VAGON = ["", "Inside the dark wooden train carriage, dim light", "Inside the small dim room, wooden walls"], OTURUR = "She presses the vintage watch against her chest, eyes lowered. Side light from the window illuminates her profile";
  const v = yaz(["She reaches down toward the muddy path to retrieve the vintage watch", OTURUR, "She opens the vintage watch with both thumbs, shoulders loose. The candle flame flickers in the corner"], { yerler: VAGON, ikinci: null, dunya: KIR_YOLU }).sahneler.map((x) => x.prompt);
  assert.match(v[0], /muddy rural path/); assert.match(v[1], /Inside the dark wooden train carriage/); assert.doesNotMatch(v[1], /muddy rural path/); assert.match(v[2], /Inside the small dim room/); assert.doesNotMatch(v[2], /muddy rural path/);
  assert.match(yaz(["She reaches down toward the muddy path", OTURUR, "She lifts the ticking watch high and laughs, shoulders loose"], { yerler: VAGON, ikinci: null, dunya: KIR_YOLU }).sahneler[2].prompt, /muddy rural path/);
  // "The dark interior of the boat is in the background" (358. deneme): içini anlatan sahne dışarı taşınmaz; içi yalnız kapıdan görünüyorsa taşınabilir.
  const ICI = ["", "Inside the small wooden hull", "Inside the small wooden hull"], SIKAR = "She presses the vintage watch against the crack";
  assert.match(yaz(["She reaches down toward the muddy path", `${SIKAR}. The dark interior of the boat is in the background`, "She laughs, shoulders loose, and the interior of the boat glows"], { yerler: ICI, ikinci: null, dunya: KIR_YOLU }).sahneler[1].prompt, /Inside the small wooden hull/);
  // "The shelter's interior is dark" (359. deneme): dışarıda başlayıp aynı içeride süren film düzeltmeye gönderilmez; içeri sahnelerinden biri içini hiç anmıyorsa ana mekâna döner.
  const girer = yaz(["She reaches down toward the muddy path", `${SIKAR}. The boat's interior is dark and shadowed`, "She laughs, shoulders loose, and the boat's interior glows"], { yerler: ICI, ikinci: null, dunya: KIR_YOLU });
  for (const i of [1, 2]) assert.match(girer.sahneler[i].prompt, /Inside the small wooden hull/); assert.ok(!girer.kusurlar.some((k) => /ana mekâna hiç dönmüyor/.test(k)), girer.kusurlar.join());
  // Çocukluk resminde ak saçlı çocuk çizilmez; yaşlı adamın resmi ve kahramanın kendi saçı olduğu gibi kalır.
  const resim = (x) => yaz([KOSAR, OTURUR, x], { yerler: VAGON, ikinci: null, dunya: KIR_YOLU }).sahneler[2].prompt;
  assert.match(resim("She holds a small photograph by the window. The photograph shows a child with similar silver-tinted hair and bright eyes"), /a child with dark brown hair and bright eyes/);
  assert.match(resim("She holds a small photograph by the window. The photograph shows an old man with silver hair and a boy"), /an old man with silver hair/);
  assert.match(resim("Her silver hair falls over the window sill. She smiles at the photograph of a girl"), /Her silver hair falls/);
  // Yazar aynı kişiyi genel adla ("the old man") anlatmışsa dede o olabilir; saatçinin adı geçen sahnede ve dedeli saatte de kişi değişmez.
  assert.match(yaz(undefined, { ikinci: { ...SAATCI, ad: "the old man" } }).sahneler[2].prompt, /Second character: the old man/);
  for (const x of ["She hugs the watchmaker tightly, her grandfather's cap in her hand", "The old man lifts the watch to the lamp and smiles, his hands steady", "The watchmaker winds the tall grandfather clock on the wall, sleeves rolled"]) {
    const b = yaz([KOSAR, TEZGAH, x]);
    assert.match(b.sahneler[2].prompt, /Second character: the watchmaker/, x);
    assert.ok(!b.kusurlar.some((k) => /ucuncu alanında yazılmamış/.test(k)), x);
  }
  // Kahraman yaşlı bir adamsa dede kendisidir.
  const dede = olc({ ...paket({ dunya: SOKAK, karakter: ADAM.replace("early forties", "late seventies"), ikinci: SAATCI }), sahneler: ["He runs toward the shop lights", "He hands the watch to the watchmaker", "The grandfather lifts the ticking watch high and laughs"].map((x) => ({ yer: "", ara: "", seslendirme: paket().sahneler[0].seslendirme, prompt: `${x}. Waist-up medium shot, 50mm lens` })) }, "duygu", "Dede eski saatini tamir ettirir");
  assert.ok(!dede.kusurlar.some((k) => /ucuncu alanında yazılmamış/.test(k)), dede.kusurlar.join(" | "));
});

test("ton sözü gündüz ışığını silmez, kızak ayakta durmaz, uzaktaki köye varan son sahne köydedir", () => {
  const YAMAC = "A steep, snow-covered mountain slope with jagged icy ridges. The wreckage of a plane lies on the left, the distant village valley stands on the right. The sky is a pale, freezing grey with heavy swirling snow obscuring the horizon. Harsh, flat daylight with a cold blue tint and visible wind-blown snow particles";
  const PILOT = "A woman in her late 30s, athletic build, tan skin, hazel eyes, dark brown hair tied in a tight bun, wearing a heavy navy blue parka, charcoal grey thermal trousers and weathered black leather boots";
  const KIZAK = { ad: "the sled", tarif: "a wooden sled made of dark pine, roughly man-high, with thick hemp ropes" };
  const yaz = (son = "She pulls the sled into the village outskirts, shoulders heaving", { dunya = YAMAC, nesne = KIZAK, orta = "She pulls the sled through the deep snow, shoulders heaving" } = {}) =>
    olc({ ...paket({ dunya, karakter: PILOT, nesne }), sahneler: ["She hauls the empty sled across the slope, legs straining through deep snow", orta, son].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. Waist-up medium tracking shot, 35mm lens` })) }, "macera", "Kadın pilot yaralı yolcuyu kızakla köye çeker").sahneler.map((x) => x.prompt);
  const a = yaz();
  assert.match(a[0], /Harsh, flat daylight/);
  assert.doesNotMatch(a[0], /tint/);
  assert.match(a[0], /a wooden sled made of dark pine, roughly man-long/);
  assert.match(a[2], /Elsewhere, on the snowy edge of the village, its first houses standing close on both sides, under a pale freezing grey sky with heavy swirling snow/);
  assert.doesNotMatch(a[2], /wreckage/);
  // 78. yerel senaryo: gök yüklemle yazılınca düşüyor, köyün kenarı "filled with driving rain" kalıyordu.
  const gokle = (x) => yaz(undefined, { dunya: YAMAC.replace("The sky is a pale, freezing grey with heavy swirling snow obscuring the horizon", x) })[2];
  assert.match(gokle("A heavy grey sky hangs low, filled with driving snow"), /close on both sides, under a heavy grey sky, in driving snow/);
  assert.match(gokle("A pale overcast sky looms over the horizon, grey and heavy"), /close on both sides, under a pale overcast sky\b/);
  // Köye doğru giden, köyün ışıklarını gören ya da köyü uzakta olmayan filmin sahnesi ana mekânda kalır; ortadaki sahne taşınmaz.
  for (const x of ["She pulls the sled toward the village, shoulders heaving", "She runs down into the village valley, shoulders heaving", "She pulls the sled past the last ridge, the village glowing below"]) assert.match(yaz(x)[2], /The wreckage of a plane/, x);
  assert.match(yaz(undefined, { dunya: YAMAC.replace("the distant village valley", "the village square") })[2], /The wreckage of a plane/);
  assert.match(yaz("She lifts the rope high, laughing", { orta: "She pulls the sled into the village, shoulders heaving" })[1], /The wreckage of a plane/);
  // Kapı gibi ayakta duran eşyanın boyu değişmez.
  assert.match(yaz(undefined, { nesne: { ad: "the wooden shield", tarif: "a wooden shield made of dark pine, roughly man-high, with thick hemp ropes" }, orta: "She drags the wooden shield through the deep snow, shoulders heaving" })[1], /roughly man-high/);
});

test("konunun istemediği maske yüzü örtmez, avuç içi bebek düzgün yazılır, çarşıdaki yıkık dükkânın içi sokak olmaz", () => {
  const CARSI = "Street of the Ottoman bazaar, cobblestone ground covered in ash, wooden shop structures with carved facades, the burning bazaar stands on the right, the smoke-filled alley lies on the left, daytime with a heavy grey sky";
  const KADIN = "A woman in her early 20s, slender build, olive skin, dark brown eyes, thick raven hair tucked under a mask, wearing a long coarse linen tunic, charcoal grey wool trousers and worn leather boots";
  const BEBEK = { ad: "the rag doll", tarif: "a palm-sized, tattered cloth doll made of faded cream linen with mismatched button eyes" };
  const DUKKAN = "Inside the ruined shop, charred timber and floating ash";
  const yaz = (karakter = KADIN, konu = "Genç bir kadın tulumbacı kılığına girip kardeşini kurtarır") => olc({ ...paket({ dunya: CARSI, karakter, nesne: BEBEK }), sahneler: [
    ["", "She runs from left to right toward the burning bazaar, the rag doll against her chest, eyes narrowed behind the tulumbacı mask"],
    [DUKKAN, "She pushes through the collapsing wooden beams, shoulders heaving, the charred timber cracking over the shop"],
    [DUKKAN, "She pulls the rag doll away from the heat, moving toward the exit with a sudden burst of speed. Ash swirls around her"],
  ].map(([yer, x], i) => ({ yer, ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. Waist-up medium tracking shot, 35mm lens` })) }, "tarih", konu).sahneler.map((x) => x.prompt);
  const a = yaz();
  assert.ok(a.every((x) => x.includes("raven hair tucked under a plain cloth cap, wearing") && !/mask/.test(x)), a[0]);
  assert.match(a[0], /against her chest, eyes narrowed\./);
  assert.match(a[0], /the rag doll, a palm-sized, tattered cloth doll/);
  assert.match(a[2], /Inside the ruined shop/);
  // Sesin kendisi çizilmez: "The sound vibrates through the air" cümlesi yer tutar, müzik kutusu kalır.
  const ses = olc(paket({}, { prompt: "He blows the silver whistle, cheeks puffed out. The sound vibrates through the air as dust dances. The music box stands on the crate. Waist-up medium shot, 35mm lens" })).metin;
  assert.ok(!/The sound/.test(ses) && /The music box stands/.test(ses), ses);
  // Yüzü örten parça tek başına düşer; konunun istediği, işin gereği olan ve mecaz olan maske kalır.
  assert.match(yaz(KADIN.replace("hair tucked under a mask", "hair, a black cloth mask covering her mouth and nose"))[0], /thick raven hair, wearing a long/);
  assert.match(yaz(undefined, "Maskeli kadın tulumbacı kardeşini kurtarır")[0], /tucked under a mask[\s\S]*behind the tulumbac[ıi] mask/);
  assert.match(yaz(KADIN.replace("tucked under a mask", "tied back, a clear diving mask"))[0], /a clear diving mask/);
});

test("atölyenin içinde ikinci atölye ve odanın ortasında deniz çizilmez, kıyıda duran terzi denizin içinde durmaz", () => {
  const ATOLYE = "Interior of a dim seaside workshop, wooden floorboards with salt stains, iron tools. The stormy sea lies on the left, the workshop stands on the right. Twilight, a heavy charcoal sky, violent wind rattling the windowpanes";
  const TERZI = "A 45-year-old man, sturdy build, dark brown eyes, wearing a charcoal grey heavy canvas apron over a faded navy linen shirt, dark brown wool trousers and worn leather boots";
  const YELKEN = { ad: "the torn sail cloth", tarif: "a large piece of heavy cream canvas with a jagged dark rip and frayed edges" };
  const DENIZ = "Elsewhere, out in the stormy sea below the workshop";
  const yaz = (son = "He holds the torn sail cloth against the wind, bracing for the storm. Eyes searching the crashing waves", { dunya = ATOLYE, yer = DENIZ, karakter = TERZI } = {}) =>
    olc({ ...paket({ dunya, karakter, nesne: YELKEN }), sahneler: ["He sews the torn sail cloth, shoulders tensing", "He knots the snapped thread, leaning forward. Fine textures of the cream canvas are visible", son].map((x, i) => ({ yer: i > 1 ? yer : "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. Waist-up medium shot, 50mm lens, tracking shot moving back in front of him at running speed` })) }, "duygu", "Terzi fırtınada yırtık yelkeni diker").sahneler.map((x) => x.prompt);
  const a = yaz();
  assert.match(a[0], /iron tools\. The stormy sea shows through the windows on the left\. Twilight/);
  assert.match(a[1], /Key object: the torn sail cloth/);
  // Fener odasının içinde ikinci deniz feneri ve odanın solunda okyanus yoktur (230. deneme).
  assert.match(yaz(undefined, { dunya: "Interior of a lighthouse lantern room, circular glass walls, metal floor plates. The dark, churning ocean lies on the left, the white stone lighthouse tower stands on the right. Nighttime, stormy grey sky", yer: "" })[0], /metal floor plates\. The dark, churning ocean shows through the windows on the left\. Nighttime/);
  assert.match(a[2], /Elsewhere, on the shore beside the stormy sea below the workshop/);
  // "Sail cloth" ve "crashing waves" koşu değildir: elinde kumaş tutan adamın önünden kamera koşmaz.
  assert.match(a[2], /(?<!tracking )shot, eye-level, gentle push-in/);
  // Penceresi yazılmayan yerin denizi, başka adlı eşya ve dışarıda geçen dünya olduğu gibi kalır.
  assert.match(yaz(undefined, { dunya: ATOLYE.replace("violent wind rattling the windowpanes", "violent wind") })[0], /The stormy sea lies on the left\. Twilight/);
  assert.match(yaz(undefined, { dunya: ATOLYE.replace("the workshop stands on the right", "the workshop door stands on the right") })[0], /shows through the windows on the left, the workshop door stands on the right/);
  assert.match(yaz(undefined, { dunya: "A dim seaside workshop on a cliff. The stormy sea lies on the left, the workshop stands on the right. Twilight" })[0], /The stormy sea lies on the left, the workshop stands on the right/);
  // Göğün göründüğü lomboz ya da pencere yazılıysa deniz de oradan görünür, ikinci pencere açılmaz (210. deneme).
  // Tek pencerenin yanı söylenmişse sokak ondan görünür, öbür yanda ikinci pencere açılmaz (291. deneme).
  assert.match(yaz(undefined, { dunya: "Interior of a dim, quiet living room with dark oak floorboards. The window stands on the right, the street lies on the left. Midnight, deep indigo sky" })[0], /the street shows through the window\. Midnight/);
  // Gece otobüsünün içinde şehir meydanı durmaz, camların dışındadır (307. deneme).
  assert.match(yaz(undefined, { dunya: "Interior of a dim moving bus with worn blue velvet seats. The dark city square lies on the left, the bus interior stands on the right. Nighttime, pitch-black sky visible through windows", yer: "" })[0], /velvet seats\. The dark city square shows through the windows on the left\. Nighttime/);
  // Buz pistinin içinde, sağda ikinci bir salon binası durmaz (308. deneme); raf ve çark kalır.
  assert.match(yaz(undefined, { dunya: "Interior of a vast ice rink with a milky white surface. The deep dark crack lies on the left, the massive glass arena structure stands on the right. Midday, pale winter light", yer: "" })[0], /The deep dark crack lies on the left\. Midday/);
  assert.match(yaz(undefined, { dunya: "Interior of a small rustic workshop, plank floor. The anvil stands on the left, the tall shelf structure stands on the right. Midday, pale winter light", yer: "" })[0], /the tall shelf structure stands on the right/);
  assert.match(yaz(undefined, { dunya: "Interior of a rustic stone mill courtyard, muddy ground. The well stands on the left, the tall brick building stands on the right. Midday, pale winter light", yer: "" })[0], /the tall brick building stands on the right/);
  const kamara = yaz(undefined, { dunya: "Interior of a rustic wooden ship cabin, aged oak walls. The ocean waves lie on the left, the massive wooden helm stands on the right. Late afternoon, a pale grey sky visible through the porthole" })[0];
  assert.match(kamara, /The massive wooden helm stands on the right\. Late afternoon, the ocean and a pale grey sky visible through the porthole/); assert.doesNotMatch(kamara, /ocean waves lie|shows through/);
  assert.match(yaz(undefined, { dunya: "Interior of a rustic wooden ship cabin, aged oak walls. The ocean waves lie on the left, the massive wooden helm stands on the right. Late afternoon" })[0], /The ocean shows through the windows on the left, the massive wooden helm/);
  // Suya giren ya da teknedeki kahraman denizde kalır; kahramanın giydiği kumaş eşya sayılmaz.
  for (const x of ["He stands waist-deep, gripping the sail cloth", "He holds the sail cloth knee-deep in foam", "He swims through the dark waves, arms driving", "He stands in the small boat, holding the sail cloth", "He holds his breath under the surface, cheeks puffed"]) assert.match(yaz(x)[2], /out in the stormy sea/, x);
  assert.doesNotMatch(yaz(undefined, { karakter: TERZI.replace("charcoal grey heavy canvas apron", "heavy cream canvas apron") })[1], /Key object/);
});

test("kapalı gökten güneş inmez, parçanın boyu eşyaya yazılmaz, görünmeyen hava cümlesi düşer, sandığın içi oda sayılmaz", () => {
  const KENT = "The ancient stone plaza of a ruined city, paved with cracked grey marble slabs. The sealed chest lies on the left, the stone arches stand on the right. The sky is a pale, overcast grey. Warm natural sunlight filters through the dust. The atmosphere is heavy with ancient silence.";
  const SANDIK = { ad: "the sealed chest", tarif: "a heavy wooden chest with iron bands, palm-sized lid, featuring a bright metallic surface on its top" };
  const yaz = (dunya = KENT, nesne = SANDIK, son = "He lifts the lid of the sealed chest, eyes on the empty wooden interior") => olc({ ...paket({ dunya, nesne }), sahneler: ["He hauls the sealed chest, shoulders heaving", "He pushes the stone away, boots sliding", son].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. Waist-up medium tracking shot, 35mm lens` })) }, "macera", "Adam sandığı açar");
  const a = yaz();
  assert.match(a.metin, /The sky is a pale grey with bright gaps in the clouds\. Warm natural sunlight filters through the dust\. /);
  assert.doesNotMatch(a.metin, /silence|palm-sized/);
  assert.match(a.metin, /a heavy wooden chest with iron bands, featuring a bright metallic surface/);
  const ICERIDE = /iç mekânda geçiyor/;
  assert.ok(!a.kusurlar.some((k) => ICERIDE.test(k)), a.kusurlar.join());
  // Güneşi olmayan kapalı gök, yağmur, ışığı anlatan hava cümlesi, eşyanın kendi boyu ve gerçek iç mekân olduğu gibi kalır.
  assert.match(yaz(KENT.replace("Warm natural sunlight filters through the dust.", "Soft even light.")).metin, /pale, overcast grey/);
  assert.match(yaz(KENT.replace("overcast grey.", "overcast grey. Steady rain falls.")).metin, /pale, overcast grey/);
  assert.match(yaz(KENT.replace("heavy with ancient silence", "thick with a blue-gray palette")).metin, /The atmosphere is thick with a blue-gray palette/);
  // 81. yerel senaryo: durduğu tezgâh eşyanın görünüşü değildir; tezgâh başında çalışanın önünden geri çekilinmez.
  const sapka = yaz(KENT, { ad: "the party hat", tarif: "a tiny cone-shaped paper hat, bright polka-dotted pattern, sitting upright on the wooden counter" }, "He lifts the party hat, shoulders heaving");
  assert.match(sapka.metin, /bright polka-dotted pattern\./);
  assert.doesNotMatch(sapka.metin, /sitting upright/);
  // 79. yerel senaryo: ayakkabı kutusu avuç içi kadar yazılmıştı; oyuncağı öyle kalır.
  assert.match(yaz(KENT, { ad: "the shoebox", tarif: "a rectangular cardboard shoebox, slightly damp at the corners, light tan color, palm-sized" }, "He opens the shoebox, shoulders heaving").metin, /damp at the corners, light tan color\./);
  // Avuç kadar fener ve ekmek bıçağı olmaz (107 ve 136. denemeler); boy düşünce "a antique" kalmaz.
  assert.match(yaz(KENT, { ad: "the old lantern", tarif: "a palm-sized antique brass lantern with a cracked glass pane and a tarnished handle" }, "He lifts the old lantern, shoulders heaving").metin, /Key object: the old lantern, an antique brass lantern with a cracked glass pane/);
  assert.match(yaz(KENT, { ad: "the bread knife", tarif: "a small silver steel knife with a dark wooden handle and scratched edges, palm-sized" }, "He grips the bread knife, shoulders heaving").metin, /scratched edges\./);
  assert.match(yaz(KENT, { ad: "the baby boots", tarif: "a pair of knitted wool boots, light tan color, slightly damp at the toes, palm-sized" }, "He lifts the baby boots, shoulders heaving").metin, /palm-sized/);
  assert.match(yaz(KENT, { ad: "the toy basket", tarif: "a woven straw toy basket, slightly damp at the corners, light tan color, palm-sized" }, "He opens the toy basket, shoulders heaving").metin, /palm-sized/);
  assert.match(yaz(KENT, { ad: "the brass box", tarif: "a small brass box, palm-sized, with a scratched lid and a tiny lock" }, "He opens the brass box, shoulders heaving").metin, /a small brass box, palm-sized, with a scratched lid/);
  assert.ok(yaz(KENT, SANDIK, "He carries the sealed chest into the dark interior of the cabin").kusurlar.some((k) => ICERIDE.test(k)));
});

test("gündüz sahnesi sokak lambasıyla aydınlanmaz; gece filminde, dünyasında lamba olan sokakta ve lambanın kendisi işin içindeyken kalır", () => {
  const SOKAK = "The cobblestone street of a quiet bakery district, wet and reflective. The bakery stands on the right, the narrow alley lies on the left. A pale grey morning sky, steady rain falling, soft diffused morning light";
  const yaz = (dunya = SOKAK, isik = "The light comes from a dim street lamp, casting long shadows") => olc(paket({ dunya }, { prompt: `She pushes past the wooden crates, shoulders heaving. ${isik}. The walls are dark and mossy. Waist-up medium tracking shot, 35mm lens` }), "duygu", "Fırıncı kadın yağmurda sokak köpeğinin peşinden koşar").metin;
  assert.doesNotMatch(yaz(), /street lamp/);
  assert.match(yaz(), /The walls are dark and mossy/);
  assert.match(yaz(SOKAK.replace("A pale grey morning sky, steady rain falling, soft diffused morning light", "Night, a dark sky, steady rain falling")), /dim street lamp/);
  assert.match(yaz(SOKAK.replace("wet and reflective", "wet and reflective, with iron street lamps")), /dim street lamp/);
  assert.match(yaz(undefined, "A broken street lamp blocks the alley"), /A broken street lamp blocks/);
  // Cümlede kişinin işi varsa yalnız lambanın yan cümlesi düşer.
  assert.match(yaz(undefined, "A street lamp flickers beside her, she lifts the wooden box"), /heaving\. She lifts the wooden box\. The walls/);
  assert.match(yaz(undefined, "A street lamp lights her wet face"), /A street lamp lights her wet face/);
});

test("sözlerin genç dediği kahraman kırkına yakın çizilmez, dev kumaşa kol boyu yazılmaz", () => {
  const TERZI = "A man in his late 30s, lean build, weathered face with deep lines, hazel eyes, short dark hair, wearing a long charcoal linen tunic, dark olive canvas trousers and worn brown leather boots";
  const IPEK = { ad: "the massive silk fabric", tarif: "a colossal, billowing sheet of lavender silk, arm-long and incredibly lightweight, catching the wind" };
  const yaz = (kahraman, { karakter = TERZI, nesne = IPEK } = {}) => olc({ ...paket({ karakter, nesne, kurgu: { kahraman } }, { prompt: "He pins the massive silk fabric to the bridge, shoulders heaving. Waist-up medium tracking shot, 35mm lens" }) }, "duygu", "Köprüde bir terzi ipek kumaşı yere iğneler").metin;
  for (const k of ["Genç terzi ve köprüdeki küçük kuş", "sokakta yaşayan genç adam", "genç bir kadın pilot", "genç terzi Ayşe", "genç ama yorgun işçi", "Genç okçu kız"]) assert.match(yaz(k), /A man in his mid 20s, lean build, young face, hazel eyes/, k);
  // Genç olan başkasıysa, sözler genç demiyorsa, saçı kırsa ya da otuzlarının başındaysa yaşı değişmez.
  for (const k of ["Genç kızın dedesi", "genç çırağın yaşlı ustası", "yorgun terzi", "yaşlı usta ve genç çırağı", "orta yaşlı, genç ruhlu adam", "", "genç kızını arayan baba", "genç eşini kaybeden adam", "genç oğlunu bekleyen anne", "genç köpeğini arayan adam", "genç sporcuyu çalıştıran antrenör", "en genç torununu taşıyan dede", "genç kalmak isteyen kadın", "genç sanılan kaptan", "bir zamanlar genç olan boksör"]) assert.match(yaz(k), /in his late 30s, lean build, weathered face/, k);
  assert.match(yaz("genç terzi", { karakter: TERZI.replace("short dark hair", "short grey hair") }), /in his late 30s/);
  // 199. deneme: "Genç saat ustası" kırlaşan şakaklı bir adamdı.
  for (const k of ["Genç saat ustası", "genç köy öğretmeni", "genç balık satıcısı", "genç arkeolog"]) assert.match(yaz(k, { karakter: TERZI.replace("short dark hair", "short dark hair with slight graying at temples") }), /in his mid 20s[^.]*short dark hair(?=,)/, k);
  for (const k of ["genç dağ rehberi", "genç öğretmen", "genç bir berber", "genç çoban", "Genç mucit Ali"]) assert.match(yaz(k), /in his mid 20s/, k); // 244. deneme
  assert.match(yaz("Genç mucit Nikola Tesla"), /A man in his (?!mid 20s)/); // adı soyadı belli kişi kendi yaşındadır
  assert.match(yaz("genç kızın ustası"), /in his late 30s/);
  assert.match(yaz("genç terzi", { karakter: TERZI.replace("late 30s", "early 30s") }), /in his early 30s, lean build, weathered face/);
  assert.match(yaz("genç terzi"), /a colossal, billowing sheet of lavender silk, incredibly lightweight, catching the wind/);
  assert.match(yaz("genç terzi", { nesne: { ad: "the massive silk fabric", tarif: "a thin sheet of lavender silk, arm-long and light, with frayed edges" } }), /lavender silk, light, with frayed edges/);
  assert.match(yaz("genç terzi", { nesne: { ad: "the silk fabric", tarif: "a thin sheet of lavender silk, arm-long and light, with frayed edges" } }), /lavender silk, arm-long and light/);
});

test("dar sokaklı kentte koridor sokaktır, ayrı ve kapalı yer sayılmaz; yapının koridoru kendi yerinde kalır", () => {
  const KENT = "An ancient stone city with narrow winding alleys and towering sandstone walls. The cobblestone ground is uneven. The high watchtower stands on the right. The sky is a pale, dusty blue under a clear midday sun";
  const yaz = ({ dunya = KENT, yer = "Inside the steep stone corridor", ilk = "He rolls the glass sphere forward, shoulders straining. Sandstone walls frame the dim corridor", orta = "He heaves the sphere up the incline, legs shaking. High walls loom behind him" } = {}) =>
    olc({ ...paket({ dunya }), sahneler: [ilk, orta, "He pushes the sphere against the tower, arms locked"].map((x, i) => ({ yer: i === 1 ? yer : "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. Waist-up medium tracking shot, 35mm lens` })) }, "macera", "Adam cam küreyi dar sokaklardan geçirir");
  const a = yaz(), ilkler = a.sahneler.map((x) => x.prompt);
  assert.match(ilkler[0], /Sandstone walls frame the dim alley/);
  assert.match(ilkler[1], /narrow winding alleys/);
  assert.ok(!a.kusurlar.some((k) => /iç mekânda geçiyor|ana mekâna hiç/.test(k)), a.kusurlar.join());
  assert.match(yaz({ yer: "Inside the dim stone corridor", orta: "He pushes past the wooden door, shoulders heaving" }).sahneler[1].prompt, /Inside the dim stone corridor/);
  assert.match(yaz({ yer: "Inside the narrow hospital corridor" }).sahneler[1].prompt, /Inside the narrow hospital corridor/);
  assert.match(yaz({ dunya: KENT.replace("narrow winding alleys", "broad paved squares") }).sahneler[0].prompt, /the dim corridor/);
});

test("yer değiştiren kahramanın hedefi dünyanın bir yanındaysa yönü yazılır; uzanan, bakan, duran kişiye ve yönü belli cümleye dokunulmaz", () => {
  // Gerçek deneme (30 Aralık): ocak sağdaydı, yön yazılmamıştı; adam kameraya yürüdü, ocak arkasında kaldı.
  const OCAK = "Interior of a modest stone forge, the floor a dark packed earth dusted with ash. The pot lies on the left, the forge stands on the right. Soft daylight filters through a small high window";
  const yaz = (is, dunya = OCAK) => olc({ ...paket({ dunya }), sahneler: [is, "He stirs the coals, shoulders heaving", "He pours the water, back bending"].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. Three-quarter front tracking shot showing the whole face, 35mm lens` })) }, "sinematik", "Yaşlı demirci ocağı canlandırır").sahneler[0].prompt;
  assert.match(yaz("He lifts the bottle from the bench, trembling hands gripping the glass, and walks deliberately toward the glowing forge"), /and walks deliberately from left to right toward the glowing forge/);
  assert.match(yaz("Soaked, he drags the sack toward the iron pot, shoulders heaving"), /he drags the sack from right to left toward the iron pot, shoulders heaving/i);
  assert.match(yaz("He hurries toward the forge as the fire dies"), /He hurries from left to right toward the forge as the fire dies/);
  for (const is of ["He steps closer, reaching toward the forge", "He leans his weight toward the forge", "He runs to a halt, eyes fixed toward the forge", "He walks away from the pot toward the forge", "He runs from left to right toward the forge", "He runs straight at the camera toward the forge",
    "He rushes in, throwing the coal toward the forge", "He runs as the smoke drifts toward the forge", "He walks toward the narrow door", "He carries the bucket, his gaze turned toward the forge"]) assert.ok(yaz(is).includes(is), `${is} => ${yaz(is)}`);
  // Atölyenin içindeki "forge" ocaktır, ikinci atölye değildir; köyün demirhanesi yapıdır.
  assert.match(yaz("He walks toward the forge"), /The pot lies on the left, the forge hearth stands on the right/);
  assert.match(yaz("He walks toward the forge", "A muddy village square with stone houses. The well lies on the left, the forge stands on the right. Soft daylight"), /the forge stands on the right[\s\S]*He walks from left to right toward the forge/);
  // Hedef iki yanda da varsa yön bilinmez.
  assert.match(yaz("He walks toward the forge", OCAK.replace("The pot lies", "The old forge lies")), /He walks toward the forge/);
});

test("dünyada solda duran eşya açılışta ortada çizilmez; sonraki sahne, başka eşya ve eylem cümlesi kalır", () => {
  const TAPINAK = "Interior of a grand ancient temple hall, stone floors with dusty textures. The marble column lies on the left, the stone altar stands on the right. Dim afternoon light through high slits";
  const yaz = (cumle, sira = 0) => olc({ ...paket({ dunya: TAPINAK }), sahneler: ["He hauls the rope upward, shoulders straining", "He braces his boots, jaw set", "He wipes the dust away, shoulders dropping"].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. ${i === sira ? `${cumle}. ` : ""}Three-quarter front tracking shot showing the whole face, 35mm lens` })) }, "sinematik", "Usta tapınağın sütununu kaldırır").sahneler[sira].prompt;
  for (const x of ["The column stands in the center, partially obscured by shadows", "The marble column sits half buried in the center"]) {
    assert.ok(!yaz(x).includes("in the center"), yaz(x));
    assert.ok(yaz(x, 1).includes(x), yaz(x, 1));
  }
  for (const x of ["The crack stands in the center, splitting the floor", "Dust swirls around the column in the center", "The column stands firm, dust settling in the center"]) assert.ok(yaz(x).includes(x), yaz(x));
});

test("içine eğildiği tekne avuç içi kadar değildir, teknenin içi oda sayılmaz, ipin yönü tekneye döner, kum tanesi cümlesi düşer", () => {
  const KIYI = "A coastal village shore with jagged dark rocks and wet sand. The crashing white waves lie on the left, the broken wooden boat stands on the right. A heavy grey sky, soft daylight";
  const TEKNE = { ad: "the small wooden boat", tarif: "a small, battered wooden boat with peeling white paint and salt-crusted edges, palm-sized in scale relative to the man" };
  const film = (iki, nesne = TEKNE) => olc({ ...paket({ dunya: KIYI, nesne }), sahneler: ["He hauls the thick rope hand over hand, heels digging into the wet sand from right to left toward the small wooden boat. A single grain of sand rests on the dark wool of his trouser", iki, "He sits on the wet sand beside the small wooden boat, shoulders dropping"].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. Waist-up medium tracking shot, 35mm lens` })) }, "duygu", "Yaşlı balıkçı kırık tekneyi halatla kıyıya bağlar");
  const x = film("He leans deeply into the small wooden boat, back bending, eyes searching the dark interior"), ilk = x.sahneler[0].prompt;
  assert.ok(/Key object: the small wooden boat, a small, battered wooden boat with peeling white paint and salt-crusted edges\./.test(ilk), ilk);
  assert.ok(ilk.includes("into the wet sand from left to right toward the small wooden boat") && !/grain of sand/.test(ilk), ilk);
  assert.ok(!x.kusurlar.some((k) => /iç mekânda/.test(k)), String(x.kusurlar));
  assert.match(film("He lifts the small wooden boat to his eyes, brows tight").sahneler[0].prompt, /palm-sized/);
  assert.match(film("He leans into the toy wooden boat, brows tight", { ...TEKNE, ad: "the toy wooden boat" }).metin, /palm-sized/);
  assert.ok(film("He walks down the dim corridor, shoulders heaving").kusurlar.some((k) => /iç mekânda/.test(k)));
});

test("kuyuya sarkıtılan sarığın, düğümlenen ipin kısa boyu yazılmaz; boyundaki atkının, eldeki ipin boyu kalır", () => {
  const film = (ilk, ad, tarif) => olc({ ...paket({ dunya: "A dry village yard with a round stone well on the left and a low mud wall on the right. Soft daylight", nesne: { ad, tarif } }), sahneler: [ilk, "He braces both feet against the stone rim, shoulders tense", "He sits on the dry ground beside the well, breathing out"].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. Medium wide shot, 35mm lens` })) }, "macera", "Yaşlı köylü kuyunun başında bekler").metin;
  const SARIK = ["the white turban", "a long, soft white cotton fabric with heavy woven edges, arm-long when folded"];
  for (const x of ["He lowers the white turban into the dark well, arms straining", "The white turban dangles over the edge of the well as he grips it", "He unwinds the white turban from his head, jaw set"]) { const m = film(x, ...SARIK); assert.ok(m.includes("heavy woven edges") && !/arm-long|when folded/.test(m), m); }
  assert.match(film("He holds the white turban against his chest, jaw set", ...SARIK), /arm-long when folded/);
  assert.match(film("He wraps the grey rope around the post, jaw set", "the grey rope", "a thin grey hemp rope with a frayed end, arm-long"), /arm-long/);
});

test("hayvanın bel üstü çekimi 'medium' olur, 'medium' iki kez yazılmaz", () => {
  const kartal = (cekim) => olc({ ...paket({ karakter: "An ancient golden eagle, sharp amber eyes, dark brown feathers, a small pale scar above the left eye", dunya: "A mountain pass, a wooden bridge lies on the left, grey cliffs stand on the right, soft daylight" }), sahneler: [0, 1, 2].map((i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `The eagle dives past the cliffs, wings beating hard. ${cekim} captures the motion` })) }, "doga", "Kartal vadiyi geçer").sahneler[0].prompt;
  for (const x of ["Medium waist-up shot", "A waist-up medium shot", "A medium waist-up tracking shot", "Waist-up shot"]) {
    const son = kartal(x);
    assert.match(son, /medium (?:tracking )?shot captures/i, son);
    assert.doesNotMatch(son, /waist|medium medium/i);
  }
});

test("gündüz açık havada kapanış karesinin fonu siyah olmaz; geceye, loş yere ve ayrı mekâna dokunulmaz", () => {
  const FON = "The background remains dark and out of focus";
  const yaz = (dunya, yer = "") => olc(paket({ dunya }, { yer, prompt: `He runs down the long dune, boots sliding in the sand. ${FON}. Waist-up medium tracking shot, 35mm lens.` }), "tarih").sahneler[0].prompt;
  const CIFTLIK = "A dusty farm path lies on the left, the old wooden barn stands on the right. The ground is dry, cracked earth under a pale grey sky";
  assert.match(yaz(CIFTLIK), /The background remains out of focus/);
  // "Ters dikişler sıcağı hapseder" karede görünmez: kumaşın içindeki hava boşluğu çizilmeye kalkılır.
  const dikis = olc(paket({}, { prompt: "He pulls the torn blanket up to his chin, his movements steady. The internal air pockets within the reversed stitching trap the heat against his skin. He presses the wool against his chest, trapping the warmth. The air hangs still over the trap door. Waist-up medium shot, 50mm lens." }), "duygu").sahneler[0].prompt;
  assert.ok(!/air pockets|trapping the warmth/.test(dikis) && /He presses the wool against his chest\. The air hangs still over the trap door/.test(dikis), dikis);
  const kilise = olc(paket({ dunya: CIFTLIK }, { prompt: "He runs down the long dune, boots sliding in the sand. A single strand of coarse hair caught on a stone edge is visible. The barn stands dark in the background. A single strand of white hair drifts near his temple. Waist-up medium tracking shot, 35mm lens." }), "tarih").sahneler[0].prompt;
  assert.ok(/The barn stands in the background\. A single strand of white hair drifts near his temple/.test(kilise) && !/coarse hair/.test(kilise), kilise);
  for (const dunya of [`${CIFTLIK} at night, moonlit clouds`, "Interior of an old barn, wooden beams and dusty straw, a wooden table lies on the left, pale light through the cracks"]) assert.match(yaz(dunya), /remains dark and out of focus/, dunya);
});

test("üç sahnesi de aynı koridorda geçen film ana mekânındadır", () => {
  // 82. yerel senaryo: gece bekçisi baştan sona koridorda, ortadaki sahne hastanenin duvarını kaybediyordu.
  const HASTANE = "Interior of a derelict hospital, cracked white tiles on the floor, peeling pale green paint on the walls. The rusted metal bed frame lies on the left, the long dark corridor stands on the right. Night, cold grey atmosphere";
  const YER = "Inside the long dark corridor, cracked white tiles";
  const yaz = (yerler) => olc({ ...paket({ dunya: HASTANE }), sahneler: ["He walks quickly toward the dark end of the corridor, shoulders tight", "He crawls forward on the cold tiles, shoulders heaving", "He lowers the flashlight to the floor, shoulders dropping"]
    .map((x, i) => ({ yer: yerler[i], ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. Close-up of the face, 35mm lens` })) }, "korku", "Terk edilmiş hastanede gece bekçisi ses duyuyor");
  const a = yaz([YER, YER, YER]);
  assert.ok(a.sahneler.every((x) => /peeling pale green paint/.test(x.prompt)), a.metin);
  assert.ok(!a.kusurlar.some((k) => /ana mekâna hiç dönmüyor/.test(k)), a.kusurlar.join());
  assert.match(yaz(["", "Inside the tiled operating room", ""]).sahneler[1].prompt, /Inside the tiled operating room/);
});

test("karakter hikâyenin kahramanını anlatır: çocuk kahraman yetişkin çizilmez, cinsi ve yaşı ters yazılan tarif kusurdur", () => {
  // 84. yerel senaryo: kahraman "top oynayan çocuklar", karakter "A man in his late 30s".
  const GIYSI = "short messy brown hair, wearing a faded teal cotton polo shirt with a ribbed collar, dark grey canvas trousers, and worn brown leather sneakers";
  const yaz = (kahraman, karakter, konu = "Kahraman kaybolan topu arar", ek = {}) => olc(paket({ kurgu: { kahraman, amac: "topu bulmak", engel: "duvar yüksek", donus: "kapı açılır", final: "top bulunur" }, karakter: `${karakter}, ${GIYSI}`, ...ek }), "sinematik", konu);
  const ters = (...x) => yaz(...x).kusurlar.some((k) => /karakter alanı hikâyenin kahramanını anlatmıyor/.test(k));
  const cocuk = yaz("Top oynayan çocuklar ve mahalleli amca", "A man in his late 30s, medium build, dark stubble, weathered face with deep lines");
  assert.ok(cocuk.sahneler.every((x) => x.prompt.startsWith("A 10-year-old boy, slim build, short messy brown hair")), cocuk.sahneler[0].prompt);
  assert.ok(!/stubble|medium build|weathered face|deep lines/.test(cocuk.metin), cocuk.metin);
  assert.match(yaz("Top oynayan çocuklar", "A man in his 10s, slim build").sahneler[0].prompt, /^A 10-year-old boy, slim build, short messy brown hair/);
  assert.match(yaz("Fenerci", "A 34-year-old man in his 30s, slim build").sahneler[0].prompt, /^A 34-year-old man, slim build/);
  assert.match(yaz("9 yaşındaki kız", "A woman in her 20s, slim build").sahneler[0].prompt, /^A 9-year-old girl, slim build, short messy brown hair/);
  // Görüntü isteği de kahramanın kim olduğunu baştan söyler; belirsizse satır eklenmez.
  const istek = (kahraman) => goruntuIstegi("Kahraman topu arar", { kurgu: { kahraman }, sahneler: [1, 2, 3].map(() => ({ olay: "Kahraman topu arar.", seslendirme: "Top nerede?" })) }, TARZLAR.duygu, { sahne: 3, sure: 15 });
  for (const [kahraman, bas] of [["Top oynayan çocuklar", "A 10-year-old boy"], ["11 yaşındaki kız", "An 11-year-old girl"], ["Yaşlı balıkçı", "An elderly woman in her 70s"], ["Dede ve torunu", "An elderly man in his 70s"], ["Kadın pilot", "A woman"]]) assert.ok(istek(kahraman).includes(`"${bas} ..." diye başlar`), kahraman);
  for (const kahraman of ["Fenerci", "Küçük robot", "Balıkçının kızı", ""]) assert.doesNotMatch(istek(kahraman), /hikâyenin kahramanını \(/);
  for (const [kahraman, karakter] of [["Yaşlı balıkçı", "A man in his 30s, rugged build"], ["Kadın basketbolcu", "A man in his 20s, tall build"], ["Dede ve torunu", "A woman in her 70s, thin frame"], ["Yaşlı fırıncı kadın", "A woman in her 20s, slim build"]]) assert.ok(ters(kahraman, karakter), kahraman);
  // Uyan, belirsiz kalan ve başkasının adını taşıyan sözlerde hiçbir şey söylenmez.
  for (const [kahraman, karakter] of [
    ["Orta yaşlı fırıncı kadın", "A woman in her late 30s, medium build"], ["Yaşlı balıkçı", "An elderly man in his 70s, rugged build"], ["Balıkçının kızı", "A man in his 40s, rugged build"], ["Çocuk doktoru", "A man in his 40s, slim build"],
    ["Genç kızını arayan baba", "A man in his 40s, rugged build"], ["Fenerci", "A woman in her 50s, medium build"], ["İtfaiyeci kadın Elif", "A woman in her 30s, athletic build"], ["Küçük Zeynep", "A man in his 40s, rugged build"], ["Çoban çocuk", "A 12-year-old shepherd boy, slim build"],
  ]) {
    assert.ok(!ters(kahraman, karakter), kahraman);
    assert.ok(yaz(kahraman, karakter).sahneler[0].prompt.startsWith(karakter), `${kahraman}: ${yaz(kahraman, karakter).sahneler[0].prompt.slice(0, 90)}`);
  }
});

test("sopa savuran kahraman koşmaz; tarifteki sopa ana nesneyle aynıysa bir kez yazılır; havada titreşen ses çizilmez", () => {
  const SOPA = { ad: "the rusted baseball bat", tarif: "an arm-long heavy iron baseball bat, covered in thick orange rust" };
  const yaz = (is, karakter = ADAM, nesne = SOPA) => olc({ ...paket({ karakter, nesne }), sahneler: [is, "He lowers the rusted baseball bat, shoulders dropping", "He drags the crate across the clay, back bending hard"].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. A three-quarter front tracking shot showing the whole face, moving back in front of him at running speed` })) });
  const x = yaz("He swings the rusted baseball bat toward the left, his body twisting with the force. A faint, crackling static sound seems to vibrate through the air", `${ADAM}; he carries a heavy, rusted iron baseball bat`);
  assert.match(x.sahneler[0].prompt, /gentle push-in, the whole face and both hands in the frame/);
  assert.ok(!/he carries|static sound/.test(x.metin), x.metin);
  assert.match(yaz("He runs across the clay, swinging the rusted baseball bat").sahneler[0].prompt, /at running speed/);
  assert.match(yaz("He lowers the rusted baseball bat, shoulders dropping", `${ADAM}; he carries a canvas bag on his back`).metin, /he carries a canvas bag/);
});

test("konuda geçmeyen ikinci kişi finalin sürpriziyse açılış onu söylemez; konuda ya da amaçta geçiyorsa söyler", () => {
  const SOZ = ["Herkes şampiyonluk beklerken, Elif sadece babasına verdiği sözü tutmaya çalışıyordu!", "Bu son saniye basketi, sadece bir kupa için miydi?", "O top, babasının son vasiyetini potaya ulaştırdı."];
  const sizar = (konu, ek = {}) => {
    const p = paket({ kurgu: { kahraman: "Genç basketbolcu Elif ve babası", amac: "Bir saniye kala basket atmak", engel: "Rakiplerin sert savunması", donus: "Derin bir nefes alır", final: "Elif babasının son isteğini yerine getiriyordu", ipucu: "Elif'in bileğindeki eski deri bileklik", yanilgi: "Elif şampiyonluk için oynuyor", soru: "Elif neden titriyor?", ...ek } });
    return olc({ ...p, sahneler: p.sahneler.map((x, i) => ({ ...x, seslendirme: SOZ[i] })) }, "sinematik", konu).kusurlar.includes("finali önceden söyleyen söz");
  };
  assert.ok(sizar("Kadın basketbolcu son saniyede sayı atıyor"));
  assert.ok(!sizar("Kadın basketbolcu babası için son saniyede sayı atıyor"));
  assert.ok(!sizar("Kadın basketbolcu son saniyede sayı atıyor", { amac: "Babasına verdiği sözü tutmak" }));
});

test("finalin \"... değil\" diye geri çevirdiği söz açılışta geri çevrilmez; konu öyle diyorsa ya da başka bir şey geri çevriliyorsa söylenir", () => {
  const sizar = (ilk, konu = "Dedektif kayıp kolyenin peşinde", final = "Aslında dedektif kolyeyi değil, Leyla'nın kaybettiği çocukluk fotoğrafını arıyordu") => {
    const p = paket({ kurgu: { kahraman: "Dedektif Demir ve kolyenin sahibi Leyla", amac: "Kayıp kolyeyi karanlık sokaklarda bulmak", engel: "Yağmurlu gecede her köşede beliren gölgeler", donus: "Cebindeki fotoğrafı uzatır", final, ipucu: "Dedektifin cebindeki yırtık ve eski bir fotoğraf", yanilgi: "İzleyici dedektifin değerli bir takıyı geri getirdiğini sanır", soru: "Dedektif neden kolyeyi bulduğunda duraksadı?" } });
    return olc({ ...p, sahneler: p.sahneler.map((x, i) => ({ ...x, seslendirme: [ilk, "Yağmur bastırdı, sokağın sonunda bir gölge belirdi!", "Aradığı mücevher değil, bir kadının çocukluk fotoğrafıymış!"][i] })) }, "noir", konu).kusurlar.includes("finali önceden söyleyen söz");
  };
  assert.ok(sizar("Dedektif Demir, yağmurun altında kolyeyi değil, bambaşka bir şeyi arıyordu!"));
  for (const x of [["Dedektif Demir kolyeyi yağmurun altında, karanlık sokakta arıyordu!"], ["Bu yağmurda o sokağa girmek hiç kolay değildi!"], ["Köşede bekleyen gölge dost değil, iz süren biriydi!"], ["Demir kolyeyi değil, başka bir şeyi arıyordu!", "Dedektif kolyeyi değil fotoğrafı arıyor"]]) assert.ok(!sizar(...x), x[0]);
});

test("seyircinin yanlış sandığı şey görüntü isteğine girmez, gerçek olanı ve ipucu girer", () => {
  const kurgu = { kahraman: "iki çocuk", amac: "Sandığı açmak", yanilgi: "İzleyici sandığın içinde korkunç bir canavar olduğunu sanır", soru: "Canavar onları yutacak mı?", bedel: "Sandık denize kayacak", final: "Aslında içindeki bir köpekti", ipucu: "Sandığın üstündeki pati izi" };
  const istek = goruntuIstegi("İki çocuk sahildeki sandığı açar", { kurgu, sahneler: Array(3).fill({ olay: "Çocuklar sandığa koşar.", seslendirme: "Sandık açılıyordu!" }) }, TARZLAR.macera, { sahne: 3, sure: 15, yayin: "short" });
  assert.doesNotMatch(istek, /canavar/i);
  for (const x of ["Aslında içindeki bir köpekti", "pati izi", "Sandık denize kayacak", '"amac":"Sandığı açmak"']) assert.ok(istek.includes(x), x);
  assert.equal(kurgu.yanilgi.length > 0, true); // hikâyenin kendisi değişmez, sözleri yazan turlar okumaya devam eder
});

test("kapalı gri göğün altında tarzın sıcak güneşi yazılmaz; bulut aralığı, gün batımı, açık gök ve içerisi kalır", () => {
  const KIYI = "The muddy riverbank with a small wooden cottage standing on the right, the raging river lies on the left. Pale grey sky, overcast weather. Warm natural sunlight filters through the clouds";
  assert.equal(kapaliGok(KIYI), true);
  assert.match(gunessiz(KIYI), /Soft grey daylight filters through the clouds$/);
  assert.match(tarzIsigi(TARZLAR.macera.gorsel, "Jagged cliffs above the waves. A pale grey sky hangs above"), /, soft natural daylight, true-to-life/);
  for (const d of ["A gorge under a pale grey sky with bright gaps in the clouds", "A harbor under a grey sky at sunset", "A valley under a clear blue sky, grey rocks", "Interior of a barn, grey sky through the window", "A grey stone wall under the sun"]) assert.equal(kapaliGok(d), false, d);
  const film = (dunya) => olc(paket({ dunya }), "macera", "Çiftçi taşan dereyi durdurmak için un çuvallarını üst üste yığar").metin;
  assert.doesNotMatch(film(KIYI), /warm natural sunlight/i);
  assert.match(film(KIYI.replace("Pale grey sky, overcast weather", "Clear blue sky")), /warm natural sunlight/i);
});

test("suyun içindeki kahraman dünyanın evini yerinde gösteriyorsa kıyıdadır, açık suya taşınmaz", () => {
  const dunya = "The muddy riverbank with a small wooden cottage standing on the right. The raging river lies on the left, flowing with turbulent waves. Daytime with a pale grey sky";
  const film = (son) => { const p = paket({ dunya }); p.sahneler[1] = { ...p.sahneler[1], yer: "", prompt: `Waist-deep in the water, he stacks the flour sacks one by one to form a makeshift dam. The sacks thud against each other. ${son} Wet canvas fibers cling to the mud-streaked surfaces. Close-up of the face, handheld shot, shallow depth of field.` }; return olc(p, "macera", "Çiftçi un çuvallarını yığar").sahneler[1].prompt; };
  assert.doesNotMatch(film("The cottage stands on the right, protected by the new wall."), /Elsewhere/);
  assert.match(film("The waves roll past his shoulders."), /Elsewhere, out in the open river just off the riverbank/);
});

test("havası olmayan yerde başlık açılmaz, dışarıdaki köpek de giysili ve başlıklıdır", () => {
  const KADIN = "A woman in her late twenties, athletic build, brown eyes, short dark hair, wearing a bulky white spacesuit with teal straps, a clear glass space helmet", KONU = "Astronot Mars'ta köpek buluyor";
  const KOPEK = { ad: "the dog", tarif: "a medium-sized golden retriever with thick honey-colored fur, four sturdy legs, and a calm, soulful expression" };
  const yaz = (ilk, { konu = KONU, ikinci = KOPEK, dunya = "The Martian surface, a vast plain of crimson dust and ochre rocks. The dented rover lies on the left, a small metal shelter stands on the right. Soft daylight" } = {}) => olc({ ...paket({ dunya, karakter: KADIN }), ikinci, sahneler: [ilk, "She wraps both arms around the dog, its honey-colored fur matted with grit, shoulders shaking", "She carries the dog toward the metal shelter, legs driving"]
    .map((x) => ({ yer: "", ara: "", seslendirme: "Astronot kadın fırtınada durmadan köpeğine koştu!", prompt: `${x}. Dust drifts past her face. Waist-up medium tracking shot, 35mm lens.` })) }, "bilimkurgu", konu);
  const ACIK = /havası olmayan yerde başlık/;
  for (const x of ["She struggles to open her heavy helmet, hands trembling as she guides the hose toward the dog", "She pulls her own oxygen mask off and fits it onto the dog's snout", "She holds the oxygen hose close to the dog's mouth, arms shaking"]) assert.ok(yaz(x).kusurlar.some((k) => ACIK.test(k)), x);
  for (const x of ["She lifts the crate beside the spare helmet, back bending", "She lifts one hand to her helmet light, elbow bent", "She presses her glass helmet against the dog's helmet, shoulders dropping"]) assert.ok(!yaz(x).kusurlar.some((k) => ACIK.test(k)), x);
  assert.ok(!yaz("She pulls her helmet off and breathes in", { konu: "Astronot Mars'ta kaskını çıkarıp nefes alır" }).kusurlar.some((k) => ACIK.test(k)));
  assert.ok(!yaz("She pulls her helmet off beside the dog", { dunya: "Interior of a geodesic glass dome on Mars. The seedling beds lie on the left, the steel airlock stands on the right. Soft daylight" }).kusurlar.some((k) => ACIK.test(k)));
  const x = yaz("She runs toward the dog, legs driving");
  assert.ok(x.sahneler.every((y) => /golden retriever with thick honey-colored fur, in a small padded white spacesuit with a clear glass bubble helmet/.test(y.prompt)) && !/fur matted/.test(x.metin), x.metin);
  // Robot köpek nefes almaz, uzaylının giysisi gerekmez, kubbenin içindeki köpek çıplak kalır, Dünya'daki köpeğe giysi giydirilmez.
  for (const [ek, ad] of [[{ ikinci: { ad: "the dog", tarif: "a small robot dog with dented silver metal legs, two round blue glass eyes and one orange stripe" } }, "robot"], [{ konu: "Astronot Mars'ta uzaylı köpek buluyor" }, "uzaylı"],
    [{ dunya: "Interior of a geodesic glass dome on Mars. The seedling beds lie on the left, the steel airlock stands on the right. Soft daylight" }, "kubbe"], [{ konu: "Kadın çölde köpeğini buluyor", dunya: "A wide desert plain of red sand. The old well lies on the left, the stone gate stands on the right. Soft daylight" }, "çöl"]])
    assert.doesNotMatch(yaz("She runs toward the dog, legs driving", ek).metin, /padded white spacesuit/, ad);
});

// 31 Aralık 09:00 filmi: yazar üç sahnede de kamera yazmadı, kod ikinciye "A close-up shot pushes in on the action" ekledi; kamera baltaya indi, adamın başı beş saniye kadrajın dışında kaldı.
test("yazılmayan kamerayı sahnenin sırası değil yapılan iş seçer; bütün bedenle yapılan iş yüz çekiminde kalmaz", () => {
  const ADAM = "A man in his mid-forties, lean and weathered, dark brown eyes, short graying hair, wearing a faded charcoal work shirt, dark denim trousers and brown leather boots";
  const cek = (cumleler, ek = {}, kamera = "") => olc({ ...paket({ karakter: ADAM }), ...ek, sahneler: cumleler.map((x) => ({ yer: "", ara: "", seslendirme: "Yaşlı adam fırtınada durmadan işine devam etti!", prompt: `${x}. Dust drifts past his face.${kamera ? ` ${kamera}.` : ""}` })) }, "sinematik", "Yaşlı adam fırtınada evini korur")
    .sahneler.map((x) => x.prompt.match(/[^.]*\b(?:shot|[Cc]lose-up)\b[^.]*/)[0].trim());
  const KOSU = "He runs across the wet yard from right to left, legs driving", BAKIS = "He spots a small hand in the dark gap", YIGMA = "He stacks the heavy flour sacks one by one", DIKIS = "He sews the torn cloth with small quick stitches";
  assert.deepEqual(cek([KOSU, BAKIS, YIGMA]), ["Three-quarter front tracking shot showing the whole face, moving back in front of him at running speed, eye-level", "Close-up of the face, eye-level, gentle push-in, shallow depth of field", "Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame"]);
  assert.deepEqual(cek([YIGMA, KOSU, DIKIS]), ["Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame", "Medium wide tracking shot from the side, moving beside him at running speed, eye-level", "Close-up shot, eye-level, gentle push-in, the whole face and both hands in the frame"]);
  assert.match(cek([KOSU, "Waist-deep in the water, he drags the sacks toward the wall", BAKIS])[1], /^Waist-up medium shot/);
  assert.match(cek([KOSU, "He steers the old truck through the mud, elbows tight", BAKIS])[1], /^Waist-up medium shot/);
  // Yerinde yapılan iş yola çıkmak değildir; yan yana iki kişi bel üstüne sığmaz.
  for (const x of ["He moves the needle through the blanket", "He pulls the net toward his chest, back bending", "He unwinds the scarf from his neck"]) assert.doesNotMatch(cek([x, BAKIS, KOSU])[0], /moving back|moving beside/, x);
  assert.match(cek([KOSU, "He ties the rope around the post beside the boy", BAKIS], { ikinci: { ad: "the boy", tarif: "a 9-year-old boy, curly red hair, freckled cheeks, wearing a mustard wool sweater and grey shorts" } })[1], /^Medium wide shot/);
  assert.ok(!cek([KOSU, BAKIS, YIGMA, DIKIS, KOSU]).join().includes("the action"));
  // Yakın çekim izin listesidir: listede olmayan iş hangi sırada olursa olsun bütün bedeniyle görünür (denetim, #891).
  for (const x of ["dances alone in the rain", "falls to his knees", "hangs from the gate by one hand", "tiptoes along the ledge", "slips and falls", "kicks the ball", "bends down and picks up the coin", "spins around and raises his arms", "sits down on the bench", "steps back from the well", "sweeps the floor", "hugs the old dog", "enters the house", "dismounts the horse in the square", "slips on the wet step, eyes wide", "braces his shoulder against a massive pillar, eyes narrowed", "turns back toward the runner", "reaches the hospital entrance", "pushes the metal rod into the crevice from left to right", "pulls the dog into the boat alongside the boy", "opens the heavy chest", "reaches toward the chimney, his body far over the edge"])
    for (const i of [1, 2]) { const c = [KOSU, KOSU, KOSU]; c[i] = `He ${x}`; assert.match(cek(c)[i], /^Medium wide shot/, x); }
  for (const x of ["writes a letter", "ties the thin string", "opens the small tin box", "lights a match", "turns the brass key", "repairs the tiny clock gear", "pours tea into the cup", "drinks from the bottle", "plays the violin", "pulls the cyan thread through the torn silk, leaning forward toward the sky"]) assert.match(cek([KOSU, `He ${x}`, YIGMA])[1], /^Close-up shot/, x);
  // Yanındakinin yürümesi duran kahramanı yola çıkarmaz.
  assert.match(cek([KOSU, "He halts abruptly, the helper walking closely beside him", YIGMA])[1], /^Close-up of the face/);
  // Yazarın bel üstü çekimi de yalnız yüze sığan işte yakına çevrilir; hiçbiri sığmıyorsa yüz çekimi eksik sayılmaz.
  assert.match(cek([KOSU, "He kicks the ball across the yard", YIGMA], {}, "Medium shot, 50mm lens")[1], /^Medium shot/);
  // Çaydanlığın eli yoktur.
  assert.doesNotMatch(cek(["It hops through the deep snow", "It holds the small lid over the snail", "It gathers dry twigs"], { karakter: "A small teapot, round body made of bright turquoise ceramic with a glossy finish, a stout handle on the side, a short spout and two tiny black eyes" }).join(), /hands/);
  // Yakın çekimde bota çarpan su kamerayı aşağı indirir; işin kendisi ayaktaysa ve geniş çekimde kalır.
  const suyu = (x) => olc({ ...paket({ karakter: ADAM }), sahneler: [KOSU, x, YIGMA].map((y) => ({ yer: "", ara: "", seslendirme: "Yaşlı adam fırtınada durmadan işine devam etti!", prompt: `${y}. Cold rain laps at his boots. His jaw is tight, breath held` })) }, "sinematik", "Yaşlı adam fırtınada evini korur").sahneler.map((y) => /laps at his boots/.test(y.prompt));
  assert.deepEqual(suyu(BAKIS), [true, false, true]);
  assert.match(cek([KOSU, "He strains against the iron gate, legs digging into the stone", BAKIS])[1], /^Medium wide shot/);
  // Yazarın yüz çekimi: çuval yığan, kum kazan geniş çekilir, bakan ve iplik geçiren yakında kalır; direksiyondaki de öyle.
  const YUZ = "Close-up of the face, 50mm lens, focusing on his intense gaze, handheld shot";
  assert.equal(cek([KOSU, YIGMA, BAKIS], {}, YUZ)[1], "Medium wide shot, 50mm lens, handheld shot");
  for (const x of ["He pulls the needle through the thick cloth", "He tightens the bolts on the lamp, breath held"]) assert.equal(cek([KOSU, x, BAKIS], {}, YUZ)[1], "Close-up shot, the whole face and both hands in the frame, 50mm lens, handheld shot", x);
  for (const x of [BAKIS, "He grips the steering wheel, eyes widening", "He leans forward, eyes wide, staring at the door", "He falls asleep, face calm", "He slips the key into the lock, jaw tight", "He spins the brass dial, eyes narrowed"]) assert.equal(cek([KOSU, x, BAKIS], {}, YUZ)[1], YUZ, x);
  for (const x of ["He slips on the wet step, eyes wide", "He leaps across the gap, eyes wide", "He dismounts the horse, face calm"]) assert.match(cek([KOSU, x, BAKIS], {}, YUZ)[1], /^Medium wide shot/, x);
});

test("iki kişiyi tek tarifle yazan adda bir kişi kalır, eksik kişi yazara söylenir; yalnız bir sahnede tanıtılan hayvan ikinci kişi olur", () => {
  const TARIF = "A young man in his 30s, short dark hair, tan skin, wearing a coarse tan canvas vest over a cream linen shirt";
  const yaz = (ikinci, cumleler) => olc({ ...paket(), ikinci, sahneler: cumleler.map((x) => ({ yer: "", ara: "", seslendirme: "Arıcı kovanı durmadan taşımaya devam etti!", prompt: `${x}. Dust drifts in the pale light. Waist-up medium shot, 35mm lens.` })) }, "sinematik", "Arıcı kovanı taşır");
  const a = yaz({ ad: "the assistant and son", tarif: TARIF }, ["He walks along the path, both arms around the hive", "The assistant and son walk beside him", "He opens the small lid, the assistant and the son watching"]);
  assert.match(a.metin, /Second character: the assistant, a young man/);
  assert.match(a.metin, /The assistant walks beside him/);
  assert.doesNotMatch(a.metin, /and (?:the )?son/);
  assert.ok(a.kusurlar.some((x) => /iki ayrı kişiyi/.test(x)), a.kusurlar.join());
  // Siyah beyaz kedi tek canlıdır, "both" diye anlatılan ikizler iki kişidir.
  assert.match(yaz({ ad: "the twin boy and girl", tarif: "Both seven years old, curly red hair, freckled cheeks, wearing matching mustard wool sweaters and grey shorts" }, ["He walks along the path", "The twin boy and girl run beside him", "He kneels beside them"]).metin, /twin boy and girl/);
  const b = yaz(null, ["He walks along the dark path", "He lowers the lamp to the ground", "The cat, a small ginger tabby with soft fur, approaches him"]);
  assert.match(b.metin, /Second character: the cat, a small ginger tabby cat with soft fur\. (?:Key object[^.]*\. )?The cat approaches him/);
  assert.equal(b.metin.match(/Second character/g).length, 1);
  // Tarifi kısa kalan hayvan sahnede yazıldığı gibi durur.
  assert.match(yaz(null, ["He walks along the dark path", "He lowers the lamp to the ground", "The cat, a grey tabby, approaches him"]).metin, /The cat, a grey tabby, approaches him/);
});

test("güverteden denize atlayan kahraman finalde beline kadar suyla güverteye konmaz; iki kolla sarılan vazo avuca sığmaz", () => {
  const DENIZ = "Elsewhere, in the churning white foam below the ship";
  const vazolu = (yerler, cumleler) => olc({ ...paket({ dunya: "The deck of a massive wooden galley, dark oak planks with salt crust, the ocean lies on the left; a stormy grey sky above, foamy waves crashing against the hull", nesne: { ad: "the golden vase", tarif: "a palm-sized, heavy golden vase with intricate swirling engravings and a polished surface" } }), sahneler: cumleler.map((x, i) => ({ yer: yerler[i], ara: "", seslendirme: "Denizci altın vazoyu dalgalardan korumaya çalıştı!", prompt: `${x}. Salt spray drifts past. Waist-up medium shot, 35mm lens.` })) }, "mitoloji", "Denizci altın vazoyu fırtınadan korur");
  const a = vazolu(["", DENIZ, DENIZ], ["He grips the golden vase with both of his arms wrapped around it", "He plunges into the dark water, clutching the golden vase", "Waist-deep in the water, he holds the golden vase as the waves calm"]);
  assert.match(a.sahneler[2].prompt, /Elsewhere, in the churning white foam below the ship/);
  assert.doesNotMatch(a.sahneler[2].prompt, /The deck of a massive wooden galley/);
  assert.ok(!a.kusurlar.some((k) => /ana mekâna hiç dönmüyor/.test(k)), a.kusurlar.join());
  assert.match(a.metin, /the golden vase, a heavy golden vase with intricate/);
  // Sudan çıkmış kahraman güverteye döner.
  assert.match(vazolu(["", DENIZ, "Elsewhere, on the wet planks near the mast"], ["He grips the golden vase", "He plunges into the dark water, clutching the golden vase", "He kneels on the deck, the golden vase in his lap"]).sahneler[2].prompt, /The deck of a massive wooden galley/);
});

test("meydanın, tarlanın içi oda değildir: göğüyle \"Elsewhere\" yazılır, oda içeride kalır", () => {
  const yer = (y) => olc({ ...paket({ dunya: "A misty highland ridge, damp mossy earth, grey stones on the left, a wooden fence on the right. A pale grey dawn sky hangs heavy with thick fog", nesne: null }), sahneler: [["", "She runs across the damp ridge toward the wooden fence"], ["", "She kneels beside the grey stones, both hands on the moss"], [y, "She leans over the burning woodpile, her hands open to the flames"]].map(([k, x]) => ({ yer: k, ara: "", seslendirme: "Kız köyün sönen ateşini yeniden yaktı!", prompt: `${x}. Medium wide shot, eye-level.` })) }).sahneler[2].prompt;
  assert.match(yer("Inside the village square"), /Elsewhere, in the village square, under a pale grey dawn sky/);
  assert.match(yer("Inside the frozen wheat field at the foot of the hill"), /Elsewhere, in the frozen wheat field at the foot of the hill/);
  // "Elsewhere, In the dry creek bed": yer adı küçük harfle sürer.
  assert.match(yer("In the dry creek bed below the ridge"), /Elsewhere, in the dry creek bed below the ridge/);
  for (const y of ["Inside the small village bakery, brick oven and wooden shelves", "Inside the covered market square, wooden stalls", "Inside the garden shed, tools on the wall"]) assert.match(yer(y), new RegExp(y.split(",")[0]));
});

test("posta çantası insan boyunda değildir, \"pale, dusty blue\" gök başka yerde de görünür", () => {
  const p = paket({ dunya: "The dusty desert plain with a dry creek bed below, cracked earth and a burning wooden bridge on the right. The sky is a pale, dusty blue. Hard sunlight casts sharp shadows", nesne: { ad: "the leather mail bag", tarif: "a heavy, dark brown leather mail bag with brass buckles and worn edges, man-sized" } });
  const a = olc({ ...p, sahneler: [["", "He runs across the cracked earth, the leather mail bag on his shoulder"], ["In the dry creek bed", "He climbs down the loose stones, the leather mail bag in his hand"], ["", "He kneels on the cracked earth and opens the leather mail bag"]].map(([yer, x]) => ({ yer, ara: "", seslendirme: "Postacı çantasını yangından kurtardı!", prompt: `${x}. Medium wide shot, eye-level.` })) });
  assert.match(a.metin, /Key object: the leather mail bag, a heavy, dark brown leather mail bag with brass buckles and worn edges\./);
  assert.match(a.sahneler[1].prompt, /Elsewhere, in the dry creek bed, under a pale dusty blue sky/);
});

test("ana nesnenin tarifi cümlenin ortasında küçük harfle başlar, özel sıfat büyük kalır; ileri atılan kahraman yüz çekiminde kalmaz", () => {
  const film = (nesne, iki = "He braces both feet against the stone rim, shoulders tense. Medium wide shot, 35mm lens") => olc({ ...paket({ dunya: "A dry village yard with a round stone well on the left and a low mud wall on the right. Soft daylight", nesne }), sahneler: [`He lifts ${nesne.ad} from the ground. Medium wide shot, 35mm lens`, iki, `He sets ${nesne.ad} down beside the well. Medium wide shot, 35mm lens`].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: x })) }, "macera", "Yaşlı köylü kuyunun başında bekler");
  assert.match(film({ ad: "the old net", tarif: "Coarse, tan-colored rope mesh, frayed at the edges" }).metin, /Key object: the old net, coarse, tan-colored/);
  assert.match(film({ ad: "the old carpet", tarif: "Turkish wool weave, deep red with a frayed edge" }).metin, /Key object: the old carpet, Turkish wool/);
  assert.match(film({ ad: "the old net", tarif: "a coarse tan rope mesh, frayed at the edges" }, "The elderly man lunges forward, both of his arms wrapped around the leather reins. Close-up of the face, handheld shot").sahneler[1].prompt, /medium wide shot, handheld/i);
});

test("kapalı gökte sahnenin güneşi de gündüz ışığı olur, güneşin açtığını söyleyen sahne kalır", () => {
  assert.equal(gunessizSahne("The shaded side of her face is softly lit by the sun. Soft sunlight illuminates the scene. The sunlight catches the brass."), "The shaded side of her face is softly lit by the grey daylight. Soft daylight illuminates the scene. The daylight catches the brass.");
  for (const x of ["The clouds part and warm sunlight floods the yard.", "The sun shines warmly on the scene.", "A sun-bleached stone wall.", "She smiles at the sunlit coin."]) assert.equal(gunessizSahne(x), x);
  const film = (dunya) => olc({ ...paket({ dunya }), sahneler: [0, 1, 2].map((i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: "He pulls the rope toward the pillar, shoulders heaving. Soft sunlight hits the side of his face. Medium wide shot, 35mm lens" })) }, "macera", "Adam ipi sütuna bağlar").sahneler[0].prompt;
  assert.match(film("An ancient stone street. A pale grey sky hangs above. A market stall lies on the left, a stone pillar stands on the right"), /Soft daylight hits/);
  assert.match(film("An ancient stone street. A clear blue sky hangs above. A market stall lies on the left, a stone pillar stands on the right"), /Soft sunlight hits/);
});

test("eşeğin boynundaki yuları çözen kahraman yüz çekiminde kalmaz; çekilen ip kol boyunda, tentenin tarifi çırpınır yazılmaz; tentenin adı bez de olsa tarifi gelir", () => {
  const TENTE = { ad: "the market tent", tarif: "a large heavy canvas sheet, cream-colored, flapping violently in the wind, arm-long thick hemp rope attached to one corner" };
  const film = (iki, nesne = TENTE) => olc({ ...paket({ karakter: "A woman in her late 30s, tan skin, dark braided hair, wearing a long teal linen tunic and dark brown wool trousers", dunya: "An ancient stone street. A clear blue sky hangs above. A market stall lies on the left, a stone pillar stands on the right", nesne, ikinci: { ad: "the donkey", tarif: "a sturdy grey donkey, coarse thick fur, long ears" } }),
    sahneler: ["She hauls the rope of the market tent toward the pillar, shoulders heaving. Medium wide shot, 35mm lens", iki, "She ties the market tent to the pillar. The donkey stands near her. Medium wide shot, 35mm lens"].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: x })) }, "macera", "Kadın tüccar eşeğiyle tenteyi sütuna bağlar").sahneler[1].prompt;
  const x = film("She leans down quickly to untie the leather halter from the donkey's neck. Her eyes dart to the wind-blown canvas. Close-up of the face, handheld shot");
  assert.match(x, /medium wide shot, handheld/i);
  assert.match(x, /Key object: the market tent, a large heavy canvas sheet, cream-colored, long thick hemp rope attached to one corner\./);
  assert.match(film("She sews the torn button on her tunic with a needle. Close-up of the face, handheld shot"), /close-up/i);
  const IPEK = { ad: "the massive fabric", tarif: "a colossal, billowing sheet of iridescent lavender silk, incredibly lightweight" };
  assert.match(film("She pulls the massive fabric toward the donkey. Medium wide shot", IPEK), /billowing sheet of iridescent lavender silk/);
});

test("kapalı geçidin göğü çıkışın ötesindedir; penceresi, yarığı ya da açık tavanı olan yer ve sokak kalır", () => {
  assert.equal(cikistakiGok("Interior of a dark stone archway, heavy granite walls, the exit lies on the left. The sky is a dim twilight grey, air is thick with dust"), "Interior of a dark stone archway, heavy granite walls, the exit lies on the left. The sky beyond the exit is a dim twilight grey, air is thick with dust");
  for (const d of ["An ancient street, the exit lies on the left. The sky is grey", "Interior of a barn, the entrance lies on the left. The sky is a pale grey seen through high openings", "Interior of a workshop, a tall window on the right, the exit is on the left. The sky is grey", "Interior of a dark stone archway. The sky is grey", "Interior of a cave, the mouth lies on the left, warm lamp light"]) assert.equal(cikistakiGok(d), d);
});

test("yere indirilen meşale yüz çekiminde kalmaz; yere dayanan kulak ve elde tutulan mektup kalır", () => {
  const film = (iki) => olc({ ...paket({ karakter: "A man in his early 20s, tan skin, short messy dark hair, wearing a long ochre linen tunic and dark brown canvas trousers", dunya: "Interior of a dark stone archway, the exit lies on the left. The sky is a dim twilight grey", nesne: { ad: "the torch", tarif: "a long wooden stick with a burning cloth bundle tied to the end" } }),
    sahneler: ["He walks from right to left toward the exit, both of his arms wrapped around the torch. Medium wide shot, 35mm lens", iki, "He lifts the torch above his head. Medium wide shot, 35mm lens"].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: x })) }, "tarih", "Genç çırak karanlık kemerli geçidi yanan bezle aydınlatır").sahneler;
  const [bir, iki] = film("He lowers the torch toward the ground, eyes wide with concern. The wet cobblestones gleam. Close-up of the face, focusing on his wide, concerned eyes, eye-level, medium wide shot");
  assert.match(iki.prompt, /medium wide shot, eye-level\./i);
  assert.match(bir.prompt, /both his hands gripping the torch/);
  assert.match(bir.prompt, /The sky beyond the exit is a dim twilight grey/);
  for (const x of ["He presses his ear to the ground, eyes closed. Close-up of the face, eye-level", "He holds his breath above the ice, eyes wide. Close-up of the face, eye-level", "He holds the folded letter in his hands, eyes wet. Close-up of the face, eye-level"]) assert.match(film(x)[1].prompt, /close-up/i, x);
});

test("finaldeki yoldaşı ikinci söz dost diye önceden söylemez; başka bir dost geçen film kalır", () => {
  const sizar = (iki, final = "Aslında keçi, genç kızın tek yoldaşıydı") => {
    const p = paket({ kurgu: { kahraman: "Yaşlı çoban ve kızı", amac: "Keçiyi derin çukurun ötesine geçirmek", engel: "Sokaktaki derin çukur", donus: "Kalası bastırıp sabitler", final, ipucu: "Kızın elindeki boş bağ", yanilgi: "Çobanın sıradan bir hayvanı geçirdiği sanılır", soru: "Çoban neden bu yolu seçti?" } });
    return olc({ ...p, sahneler: p.sahneler.map((x, i) => ({ ...x, seslendirme: ["Çoban derin çukurun üstüne kalas uzattı!", iki, "Bu küçük keçi, kızın tek yoldaşıydı."][i] })) }, "macera", "Yaşlı çoban, kızı ve keçisiyle çukura kalas uzatır").kusurlar.includes("finali önceden söyleyen söz");
  };
  assert.ok(sizar("Kızın tek dostu kalasın üstünde titriyordu!"));
  assert.ok(!sizar("Kalas çatırdadı, keçi yarı yolda durdu!"));
  assert.ok(!sizar("Kızın tek dostu kalasın üstünde titriyordu!", "Aslında kalas, çobanın evinin son kirişiydi"));
});

test("bütün bedenle itilen taş avuç içi kadar yazılmaz; yuvaya itilen küçük taş ve cepteki eşya kalır", () => {
  const film = (ilk, nesne = { ad: "the stone", tarif: "a single, ancient sandstone fragment, weathered and cracked, about the size of a palm" }) => olc({ ...paket({ karakter: "A man in his late thirties, salt-and-pepper hair, wearing a dark brown leather jacket and dark trousers", dunya: "A mountain pass at night. The bridge lies on the left", nesne }),
    sahneler: [ilk, `He looks at ${nesne.ad}, jaw set. Medium wide shot, 35mm lens`, `He walks away from ${nesne.ad}. Medium wide shot, 35mm lens`].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: x })) }, "macera", "Çakıl dağ geçidindeki taşı iter").sahneler[0].prompt;
  assert.match(film("He pushes the trembling stone, his shoulders tense. Medium wide shot, 35mm lens"), /Key object: the stone, a single, ancient sandstone fragment, weathered and cracked\./);
  assert.match(film("He pushes the stone into the slot, his shoulders tense. Medium wide shot, 35mm lens"), /about the size of a palm/);
  assert.match(film("He grips the stone in one hand. Medium wide shot, 35mm lens"), /about the size of a palm/);
});

test("odanın içine tarz cümlesi sokak, yağmur ve bozkır yazmaz; susuz yerde su ayrıntısı da düşer", () => {
  const t = (tarz, dunya, gece = false) => tarzIsigi(TARZLAR[tarz].gorsel, dunya, gece), ODA = "Interior of a small room, wooden walls. A window lies on the left", SOKAK = "A narrow street at night, wet stones";
  assert.doesNotMatch(t("noir", ODA), /streets/);
  assert.doesNotMatch(t("neon", ODA), /streets|\brain\b/);
  assert.doesNotMatch(t("western", ODA), /landscape/);
  assert.doesNotMatch(t("korku", ODA), /mist/);
  for (const [tarz, soz] of [["noir", /wet reflective streets/], ["neon", /wet streets.*light rain/], ["korku", /drifting mist/]]) assert.match(t(tarz, SOKAK, true), soz);
  assert.match(t("doga", "The endless dunes, the distant mirage of water glimmering faintly"), /fine natural texture$/);
  assert.match(t("doga", "A shallow river bends through the reeds"), /water detail$/);
});

test("kayık yaklaşırken çekim yüzde kalmaz; bekleyen adamın ve duran kayığın yüz çekimi kalır", () => {
  const film = (iki) => olc({ ...paket({ karakter: "A 75-year-old man, tall and lean, short silver hair, wearing a long indigo wool tunic and dark charcoal linen trousers", dunya: "A misty shore. The dark sea lies on the left, the black rocks stand on the right" }),
    sahneler: ["He hauls heavy logs across the sand. Medium wide shot, 35mm lens", iki, "He pulls the rope. Medium wide shot, 35mm lens"].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: x })) }, "tarih", "Taş ustası sisli kıyıda dönen kayığı bekler").sahneler[1].prompt;
  assert.match(film("He watches the waves, eyes fixed on the mist. A small wooden boat slowly drifts closer, its silhouette sharpening. A close-up of the face, handheld shot, focusing on his intense expression"), /medium wide shot, handheld shot\./i);
  for (const x of ["He watches the waves, eyes fixed on the mist. The wind lifts his hair. A close-up of the face, handheld shot", "He watches the waves, eyes wet. The old boat lies on the sand behind him. A close-up of the face, handheld shot"]) assert.match(film(x), /close-up of the face/i, x);
});

test("döndürülen dev su küpü göğüs boyundadır, insan boyunda heykel öyle kalır", () => {
  const film = (nesne) => olc({ ...paket({ karakter: "A 68-year-old woman, silver hair tied in a tight bun, wearing a long indigo linen tunic and a dark brown wool skirt", dunya: "A rustic stone courtyard. The heavy wooden door lies on the left, the stone well stands on the right", nesne }),
    sahneler: [`She tilts ${nesne.ad} and turns it on its bottom edge. Medium wide shot, 35mm lens`, `She steadies ${nesne.ad}. Medium wide shot, 35mm lens`, `She wipes ${nesne.ad}. Medium wide shot, 35mm lens`].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: x })) }, "tarih", "Çömlekçi kadın dev su küpünü döndürerek kapıya götürür").sahneler[0].prompt;
  assert.match(film({ ad: "the giant water jar", tarif: "a massive terracotta vessel, man-high, heavy reddish clay with rough unglazed texture" }), /massive terracotta vessel, chest-high,/);
  assert.match(film({ ad: "the marble statue", tarif: "a massive white marble statue, man-high, chipped at the base" }), /man-high/);
  assert.match(film({ ad: "the shepherd's staff", tarif: "an arm-long wooden staff with a worn brown leather wrap around its tip" }), /staff, a chest-high wooden staff with/);
  assert.match(film({ ad: "the thick hemp rope", tarif: "a heavy, coarse brown hemp rope, thick and frayed with visible fibers, man-high in length" }), /visible fibers, several paces long\./);
  assert.match(film({ ad: "the flat stones", tarif: "smooth grey river stones, palm-sized and oval-shaped, with slightly wet surfaces" }), /river stones, each wide enough to stand on and oval-shaped/);
  assert.match(film({ ad: "the carved stone", tarif: "a smooth grey river stone, palm-sized, with a spiral cut into it" }), /palm-sized/);
});

test("ayakla çiğnenen çamur yüz yakın planında çekilmez, iş görünür", () => {
  const film = (ilk) => olc({ ...paket({ karakter: "A 12-year-old girl, sun-kissed skin, messy dark hair, wearing a coarse ochre linen tunic and a dark brown wool skirt", dunya: "A wide shallow earthen pit in an open yard. The straw lies on the left, the wooden frames stand on the right" }),
    sahneler: [`${ilk}. Her face shows intense focus. Close-up of the face, handheld shot`, "She lifts the wooden frame. Medium wide shot, 35mm lens", "She wipes her hands on her skirt. Medium wide shot, 35mm lens"].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: x })) }, "tarih", "Çoban kız kerpiç çamurunu çiğner").sahneler[0].prompt;
  for (const x of ["She stomps rhythmically into the thick mud", "She treads the wet clay with both feet", "She tramples the mud and straw"]) assert.doesNotMatch(film(x), /close-up/i, x);
  assert.match(film("She stares at the cracked wooden frame"), /close-up/i);
});

test("açık havadaki dünyaya kopyalanan pencere ışığı düşer; odada ve gerçek pencerenin yanında kalır", () => {
  assert.equal(penceresiz("A mill courtyard. Overcast pale gray sky, muted earthy colors with natural window light."), "A mill courtyard. Overcast pale gray sky, muted earthy colors.");
  for (const x of ["Interior of a mill. Grey sky outside, natural window light.", "A stone room with soft window light.", "A street under a blue sky. Tall windows glow, soft window light falls on the snow.", undefined]) assert.equal(penceresiz(x), x);
});

test("elle yapılan iş: yüz çekimi iki eli de alır, çocuk ayakkabısı ikinci kişi sayılmaz, tek odada geçen film her sahnede o odadadır", () => {
  const ATOLYE = "Interior of a dim cobbler workshop, wooden workbench with old leather scraps. The workbench stands on the right, the heavy wooden door lies on the left. Warm amber light from a single oil lamp.";
  const film = (isler, yer = "Inside the small wooden workshop") => olc({ ...paket({ dunya: ATOLYE }), sahneler: isler.map((x, i) => ({ yer, ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: x })) }, "duygu", "Genç kunduracı tabanı kopan çocuk ayakkabısını iri iğneyle diker");
  const KUYRUK = ". His brow furrows, eyes fixed on the seam. Close-up of the face, 50mm lens, handheld movement";
  const x = film([`He pushes a massive iron needle through the thick sole of the child shoe${KUYRUK}`, `He pulls the waxed thread through the gap between the sole and the upper${KUYRUK}`, `He rests the shoe on the table. A tear runs down his cheek${KUYRUK}`]);
  assert.match(x.sahneler[0].prompt, /pushes a thick finger-long iron needle through/);
  for (const i of [0, 1]) assert.match(x.sahneler[i].prompt, /Close-up shot, the whole face and both hands in the frame, 50mm lens/);
  assert.ok(x.sahneler.every((y) => y.prompt.includes("Interior of a dim cobbler workshop")), x.metin);
  assert.ok(!x.kusurlar.includes("ikinci kişi var ama ikinci alanında tarifi yok"), x.kusurlar.join());
  // Yalnız iki sahnenin yeri yazılmış, boyu başka ama zemini dünyanın sözü (138. deneme): orası yine atölyedir. Başka zeminli oda ayrı yerdir.
  const yerli = (yer) => olc({ ...paket({ dunya: "Interior of a rustic wooden workshop, sawdust-covered floor, heavy timber beams. The workbench stands on the right." }), sahneler: ["", yer, yer].map((y, i) => ({ yer: y, ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `He ties the strap${KUYRUK}` })) }, "duygu", "Marangoz kapıyı kayışla bağlar").sahneler[1].prompt;
  assert.match(yerli("Inside the small wooden workshop, sawdust-covered floor"), /Interior of a rustic wooden workshop/);
  assert.doesNotMatch(yerli("Inside the small wooden cellar, wet stone floor"), /Interior of a rustic wooden workshop/);
  // Adı tek söz olan sınıf ikinci bir sınıf değildir (189. deneme); "another classroom", koridor ve adı genel oda ayrı kalır.
  const sinif = (yer, dunya = "Interior of a 1950s American elementary school classroom with polished oak floorboards. The green chalkboard stands on the right.") => olc({ ...paket({ dunya }), sahneler: ["", yer, yer].map((y, i) => ({ yer: y, ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `He ties the strap${KUYRUK}` })) }, "duygu", "Öğretmen kapıyı kayışla bağlar").sahneler[1].prompt;
  assert.match(sinif("Inside the silent classroom with dusty wooden floors"), /green chalkboard/);
  for (const x of ["Inside another classroom with dusty floors", "Inside the school hallway by the heavy entrance"]) assert.doesNotMatch(sinif(x), /green chalkboard/, x);
  // Gerçekten orada olan çocuk kusurdur; bakan yüzün yakın çekimi, büyük kapıyı iten adam ve başka oda olduğu gibi kalır.
  assert.ok(film([`He sews the shoe while the boy's shoes splash in the puddle${KUYRUK}`, `He pulls the thread${KUYRUK}`, `He rests the shoe on the table${KUYRUK}`]).kusurlar.includes("ikinci kişi var ama ikinci alanında tarifi yok"));
  assert.match(film([`He sews the shoe${KUYRUK}`, `He stares at the shoe${KUYRUK}`, `He sews the shoe${KUYRUK}`]).sahneler[1].prompt, /Close-up of the face, 50mm lens/);
  assert.doesNotMatch(film([`He sews the shoe${KUYRUK}`, `He sews the coat${KUYRUK}`, `He sews the shoe${KUYRUK}`], "Inside the narrow attic").sahneler[1].prompt, /Interior of a dim cobbler workshop/);
});

test("85. paket: yapmaya çalıştığı iş de elleriyle görünür; yüzünü çeviren, adı söylenmeyen iş ve bakış yüz çekiminde kalır (378. deneme)", () => {
  const KUYRUK = ". Her brow furrows in frustration. Close-up of the face, eye-level, handheld shot";
  const orta = (is) => olc({ ...paket({ dunya: "Interior of a rustic kitchen, heavy oak table. The sink stands on the right." }), sahneler: [0, 1, 2].map((i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${i === 1 ? is : "She sews the shoe"}${KUYRUK}` })) }, "duygu", "Kadın çay yapraklarını fincana döker").sahneler[1].prompt;
  for (const is of ["She struggles to pour loose tea leaves into a porcelain cup, using a small silver spoon with trembling hands", "She tries to thread the needle", "She begins to carefully write a letter"]) assert.match(orta(is), /Close-up shot, the whole face and both hands in the frame, eye-level/, is);
  for (const is of ["She tries to remember the old song", "She struggles to breathe in the dusty air", "She begins to look around the kitchen"]) assert.match(orta(is), /Close-up of the face, eye-level/, is);
});

test("yüz çekimi işi ve yanındakini kesmez: eğilip çalışanın elleri, büyük işte bütün iş, dokunulan ya da yanında duran kişi kadrajdadır", () => {
  const COCUK = { ad: "the little boy", tarif: "a 6-year-old boy, messy dark hair, pale face, wearing a faded blue cotton shirt and grey linen shorts" }, KOPEK = { ad: "the dog", tarif: "a small brown dog with short fur and a white chest" };
  const orta = (is, ikinci = null, kamera = "Close-up of the face, 50mm lens, handheld movement") => olc({ ...paket({ dunya: "Interior of a rustic stone cottage, earthen floor. The wooden table stands on the right, the hearth lies on the left. Warm lamp light.", ikinci }), sahneler: ["He walks into the cottage, snow on his shoulders", is, "He sits down by the hearth, shoulders sinking"].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. His brow furrows. ${i === 1 ? kamera : "Medium wide shot, 50mm lens"}` })) }, "duygu", "Yorgun bir öğretmen küçük çocuğa bakar").sahneler[1].prompt;
  assert.match(orta("He leans over the tilted chair, wrapping the leather strip around the fractured leg", null, "Three-quarter front tracking shot showing the whole face, 50mm lens"), /Close-up shot, eye-level, gentle push-in, the whole face and both hands in the frame/);
  assert.match(orta("He kneels on the earthen floor, pressing the dough against the wall of the oven", null, "Three-quarter front tracking shot showing the whole face, 50mm lens"), /Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame/);
  assert.match(orta("He pulls the leather strip tighter, jaw set"), /Close-up shot, the whole face and both hands in the frame/);
  assert.match(orta("He carefully applies clear, viscous resin into the deep cracks of the broken bowl, his movements heavy with intent"), /Close-up shot, the whole face and both hands in the frame/);
  assert.match(orta("He leans toward the sleeping little boy, watching his slow breathing", COCUK), /Waist-up medium shot, both faces in the frame, 50mm lens/);
  assert.match(orta("He halts abruptly, the little boy sitting close beside him", COCUK), /Waist-up medium shot, both faces in the frame/);
  assert.match(orta("He wraps his old coat around the dog, breath shaking", KOPEK), /Waist-up medium shot, 50mm lens/);
  // Canlı yazar kamera cümlesi yazmıyor, çekimi kod koyuyor: çocuk o çekimde de görünür.
  assert.match(orta("He leans toward the sleeping little boy, watching his slow breathing", COCUK, "The lamp flickers"), /Waist-up medium shot, eye-level, gentle push-in, both faces in the frame/);
  // Uzaktan bakılan ve yalnız düşünülen kişide, konuşmayan yüzde yakın çekim kalır.
  for (const [x, k] of [["He stares toward the little boy on the far side of the river", COCUK], ["He listens to the wind, eyes wide", null], ["He watches the dog through the window", KOPEK]]) assert.match(orta(x, k), /Close-up of the face, 50mm lens/, x);
});

test("aynı sahnede kendi işini yapan ikinci kişi ve asıl olay yüz çekiminde kaybolmaz; uzaktaki ve yalnız bakılan kişide yüz kalır", () => {
  const TILKI = { ad: "the fox", tarif: "a small wild creature with dense orange fur and a bushy tail with a black tip" }, DEDE = { ad: "the elderly man", tarif: "an elderly man in his 70s, thin white hair, pale face, wearing a grey wool cardigan and brown trousers" }, EJDER = { ad: "the dragon", tarif: "a massive creature with teal scales, amber eyes and long leathery wings" };
  const YUZ = "Close-up of the face, 50mm lens", KAMERASIZ = "The dust drifts in the light";
  const orta = (is, ikinci = null, kamera = YUZ) => olc({ ...paket({ dunya: "A narrow stone passage under a pale overcast sky. The tall rock wall stands on the right, the dry bushes lie on the left.", ikinci }), sahneler: ["He walks along the stone passage, dust on his coat", is, "He sits down on a rock, shoulders sinking"].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. ${i === 1 ? kamera : "Medium wide shot, 50mm lens"}` })) }, "macera", "Yaşlı avcı dar geçitte tilkiyi kurtarır").sahneler[1].prompt;
  const genis = /Medium wide shot(?:, eye-level, gentle push-in)?(?:, 50mm lens)?(?:, him and the [a-z ]+ both whole in the frame|, all of them whole in the frame)?\./, ikisi = /Waist-up medium shot(?:, eye-level, gentle push-in)?, both faces in the frame/;
  for (const k of [YUZ, KAMERASIZ]) {
    assert.match(orta("He approaches the narrow gap, eyes filled with sudden concern. The fox struggles against a thin wire", TILKI, k), genis);
    assert.match(orta("The elderly man pulls him by his arms, eyes wide with effort", DEDE, k), genis);
    assert.match(orta("He holds the medicine bag near the elderly man's face, eyes wide", DEDE, k), ikisi);
    assert.match(orta("He holds the elderly man close, eyes wet", DEDE, k), ikisi);
    assert.match(orta("He leans over the dragon's wounded wing, his jaw clenched", EJDER, k), genis);
  }
  assert.doesNotMatch(orta("He reaches the gap, eyes wide. The fox struggles against a thin wire", TILKI, "Close-up of the face, handheld shot, focusing on the intense, worried eyes"), /worried eyes/);
  for (const x of ["He tightens the bolts on the makeshift bicycle", "He pulls the knife back, revealing the lamb behind the rock", "He watches as the dry bushes catch fire"]) assert.doesNotMatch(orta(x, null, KAMERASIZ), /close-?up/i, x);
  for (const [x, k] of [["He stares at the ground. The fox watches from the distant ridge", TILKI], ["The elderly man stares at the wall, eyes wet", DEDE], ["He watches as his breath fogs in the cold air", null], ["He looks at the fox, eyes wide", TILKI]]) assert.match(orta(x, k), /Close-up of the face, 50mm lens/, x);
  assert.match(orta("He tightens the small bolts on the brass lamp", null, KAMERASIZ), /Close-up shot, eye-level, gentle push-in, the whole face and both hands in the frame/);
});

test("eşyayı kahramana tutan çocuk yüz çekiminde kadraj dışında kalmaz (35. deneme)", () => {
  const KIZ = { ad: "the girl", tarif: "a young girl around eight, braided auburn hair, wearing a green wool dress and brown boots" };
  const film = (ilk) => olc({ ...paket({ dunya: "A dry open yard under a pale overcast sky. The stone pen stands on the left, the low wall stands on the right.", ikinci: KIZ }), sahneler: ["He sits on the low wall, breathing slowly", "He stares at the horizon", "He sits down, shoulders sinking"].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: i === 1 ? `${ilk}. The dust drifts in the light. Close-up of the face, 50mm lens` : `${x}. Medium wide shot, 50mm lens` })) }, "tarih", "Dede torununun getirdiği kuşa bakar").sahneler[1].prompt;
  for (const x of ["He tilts his head as the girl holds up a small wooden bird", "He smiles while the girl shows him the old map"]) assert.match(film(x), /both faces in the frame/, x);
  assert.match(film("He stares at the wall as the girl sleeps far behind"), /Close-up of the face/);
});

test("götürülen sürü ve taş yandan görünür, ayağın dibindeki iş bel üstünde kesilmez, dev eşya ve üçüncü kişi geniş çekim ister", () => {
  const KOMSU = { ad: "the neighbor", tarif: "a middle-aged man, short grey hair, wearing a blue linen tunic and brown trousers" }, KIZ = { ad: "the second neighbor", tarif: "a young woman, braided auburn hair, wearing a green wool shawl and a tan skirt" };
  const film = (ilk, { ikinci = null, ucuncu = null, sira = 0, kamera = "" } = {}) => olc({ ...paket({ dunya: "A dry open yard under a pale overcast sky. The stone pen stands on the left, the low wall stands on the right.", ikinci, ucuncu }), sahneler: ["He sits on the low wall, breathing slowly", "He stares at the horizon", "He sits down, shoulders sinking"].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: i === sira ? `${ilk}. The dust drifts in the light${kamera}` : `${x}. Medium wide shot, 50mm lens` })) }, "tarih", "Çoban sürüyü ağıla sokar").sahneler[sira].prompt;
  for (const x of ["He herds the sheep from right to left toward the stone pen", "He pushes the stone block from right to left toward the path", "He leads the donkey along the low wall", "He hauls heavy logs from left to right toward the shore", "He walks heavily through the thick sludge from right to left", "He walks steadily beside the horse, the strips tied to its hooves"]) assert.match(film(x), /Medium wide tracking shot from the side, moving beside him at walking speed/, x);
  // Tek başına koşan ya da arabasını süren kahramanda önden çekim kalır.
  for (const x of ["He runs from right to left toward the stone pen", "He pushes through the dusty bushes toward the stone pen", "He drags his feet toward the stone pen"]) assert.match(film(x), /Three-quarter front tracking shot showing the whole face/, x);
  for (const x of ["He thrusts the shovel into the knee-deep snow", "Ankle-deep in the mud, he holds the wooden stake upright", "Shin-deep in the water, he places the flat stones one by one"]) for (const kamera of ["", ". Waist-up medium shot, 50mm lens"]) assert.match(film(x, { kamera }), /Medium wide shot/, x);
  // Bele kadar suda bacak görünmez; ayak bileği çamurdayken yalnız bakan kahramanda çekim değişmez.
  assert.match(film("He stands waist-deep in the dark water, gripping the rope", { kamera: ". Waist-up medium shot, 50mm lens" }), /Waist-up medium shot/);
  assert.match(film("Ankle-deep in the mud, he stares at the sky", { kamera: ". Waist-up medium shot, 50mm lens" }), /Waist-up medium shot/);
  // Devrilen büyük sandık yakın çekime sığmaz, göğse bastırılan fotoğraf sığar ("chest" iki ayrı şeydir).
  assert.match(film("He strains against the lurching wooden chest, pulling the final knot tight", { sira: 1 }), /Medium wide shot/);
  assert.match(film("He presses the old photograph against his chest, shoulders shaking", { sira: 1 }), /Close-up shot, eye-level, gentle push-in, the whole face and both hands in the frame/);
  assert.match(film("He turns the massive wooden wheel, the neighbor standing beside him", { ikinci: KOMSU, sira: 1, kamera: ". Close-up of the face, 50mm lens" }), /Medium wide shot, 50mm lens/);
  assert.match(film("He grips the wooden box, the neighbor resting beside him, the second neighbor near them", { ikinci: KOMSU, ucuncu: KIZ, sira: 1, kamera: ". Close-up of the face, 50mm lens" }), /Medium wide shot, 50mm lens/);
  assert.match(film("He grips the wooden box, the neighbor resting beside him", { ikinci: KOMSU, sira: 1, kamera: ". Close-up of the face, 50mm lens" }), /Waist-up medium shot, both faces in the frame, 50mm lens/);
});

test("üç sahnesi de aynı geniş çekim olan filmde eldeki iş yakına gelir; yere, suya, ikinci kişiye bakan iş geniş kalır", () => {
  const KOMSU = { ad: "the neighbor", tarif: "a middle-aged man, short grey hair, wearing a blue linen tunic and brown trousers" };
  const film = (isler, ikinci = null) => olc({ ...paket({ dunya: "Interior of a dim stone workshop, packed earth floor. The heavy door stands on the left, the workbench stands on the right.", ikinci }), sahneler: isler.map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. The dust drifts in the light` })) }, "duygu", "Yaşlı usta kapıyı kayışla bağlar").sahneler.map((s) => (/Waist-up medium shot, eye-level, gentle push-in, the whole face and both hands in the frame/.test(s.prompt) ? "B" : /Medium wide shot, eye-level, gentle push-in/.test(s.prompt) ? "G" : "?")).join("");
  const AGIR = "He heaves the heavy wooden door into place, shoulders shaking", KAPI = "He shoves the heavy wooden door shut with his whole weight, jaw set";
  assert.equal(film([AGIR, "He pulls the thick leather strap through the narrow gap between the door and the frame, his muscles tensing. His brow furrows", KAPI]), "GBG");
  assert.equal(film([AGIR, KAPI, "He pulls the thick leather strap through the narrow gap between the door and the frame, his muscles tensing. His brow furrows"]), "GGB");
  // Yakına gelecek sahne yalnız açılışsa açılış yaklaşır.
  assert.equal(film(["He pulls the thick leather strap through the narrow gap between the door and the frame, his muscles tensing. His brow furrows", AGIR, KAPI]), "BGG");
  // Yaklaşınca işi ya da gelen kişiyi kesecek sahnede film olduğu gibi kalır.
  for (const [x, k] of [["He drops the leather strap beside the heavy door. His brow furrows", null], ["He pulls the strap through the gap between the door and the cold ground. His brow furrows", null], ["He pulls the thick leather strap through the narrow gap between the door and the frame. His brow furrows as the neighbor waits", KOMSU], ["He kneels by the heavy door, pulling the thick leather strap through the narrow gap between the door and the frame. His brow furrows", null]]) assert.equal(film([AGIR, x, KAPI], k), "GGG", x);
});

test("ana eşya sahnede anlatılıyorsa yüz çekiminde kesilmez; sürünenin kamerası emekleme hızında gider", () => {
  const KOLYE = { ad: "the silver necklace", tarif: "a thin tarnished silver necklace with a small oval pendant" }, FICI = { ad: "the massive wooden barrel", tarif: "a massive oak barrel with rusted iron hoops" };
  const orta = (is, nesne, kamera = "The rain falls hard", karakter = ADAM) => olc({ ...paket({ nesne, karakter }), sahneler: ["He walks along the shore, shoulders hunched", is, "He sits down on the stones, shoulders sinking"].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. ${i === 1 ? kamera : "The rain falls hard"}` })) }, "sinematik", "Balıkçı kolyeyi bulur").sahneler[1].prompt;
  // 66. deneme: kolyeyi bulan adamın yalnız yüzü çekiliyordu.
  assert.match(orta("He pauses, eyes widening as he notices the silver necklace caught in his fingers", KOLYE), /Waist-up medium shot, eye-level, gentle push-in, the whole face and both hands in the frame/);
  assert.match(orta("He pauses, eyes widening as he notices the silver necklace in his hands", KOLYE, "Close-up of the face, 50mm lens"), /Waist-up medium shot, 50mm lens, the whole face and both hands in the frame/);
  // Yerde duran küçük eşya ve devrilen fıçı bel üstüne sığmaz.
  assert.match(orta("He pauses, eyes widening as he notices the silver necklace on the wet stones", KOLYE), /Medium wide shot, eye-level, gentle push-in, the whole face and both hands in the frame/);
  assert.match(orta("He gasps for air as the massive wooden barrel tilts toward the right", FICI), /Medium wide shot/);
  // Eşya sahnede geçmiyorsa ya da yalnız bakışın gittiği yerse yüz kalır.
  for (const x of ["He stares into the rain, eyes wide", "He freezes, eyes fixed on the silver necklace"]) assert.match(orta(x, KOLYE), /Close-up of the face/, x);
  assert.match(orta("He crawls forward on the cold stones, eyes wide", null), /at crawling speed/);
  assert.match(orta("He walks forward along the cold stones, eyes wide", null), /at walking speed/);
});

test("kameraya gelen kuşsa kamera koşan kahramanınki olmaz (198. deneme, dünyanın en hızlı hayvanı)", () => {
  const ADAM = "A man in his mid 20s, lean build, hazel eyes, short dark hair, wearing a long olive canvas jacket, dark brown cotton trousers and tan leather boots";
  const yaz = (prompt) => olc(paket({ karakter: ADAM }, { prompt }), "doga", "Tepede bir gözlemci gökyüzünü izler").metin;
  const kus = yaz("He watches the descent, shoulders dropping. The peregrine falcon dives straight toward the camera, wings tucked tightly. Dust drifts past his shoulder. The vast sky fills the background");
  assert.match(kus, /the whole peregrine falcon in the upper left of the foreground, him standing farther back on the right, clear sky between them, nothing covering him/);
  assert.doesNotMatch(kus, /running speed/);
  assert.match(yaz("He runs straight toward the camera, breathing hard. Dust rises behind him. The vast sky fills the background"), /moving back in front of him at running speed/);
});

test("akvaryumdaki fok evin içine çizilmez, tarifinde yüzmez, yakın çekim bütün bedeni istemez (186. deneme)", () => {
  const EV = "Inside the small round cottage, wooden walls and a stone floor", FOK = "A plump, grey and dark spotted seal, with large black eyes, smooth wet skin, swimming through water or sliding on its belly with a thick neck.";
  const p = paket({ karakter: FOK, dunya: "Interior of a rustic coastal cottage, wooden beams. The white bathtub lies on the left", ikinci: { ad: "the fisherman", tarif: "a man with grey stubble, wearing a yellow raincoat" } });
  p.sahneler = [["Balıkçı, küvetin içindeki fok yavrusuna balık uzatır.", "The seal slides its belly across the wet tub. Medium wide shot, 35mm lens."], ["Hoover, büyük bir akvaryumun içinde ağır ağır süzülür.", "The seal swims slowly through the deep blue water of a large glass tank, eyes fixed on the surface. The seal's spots appear blurred through the thick glass. A close-up of the face, handheld shot."],
    ["Hoover, akvaryumun camına burnunu dayar.", "The seal presses its nose against the cold glass, its mouth opening. The fisherman stands nearby. A waist-up medium shot."]].map(([olay, prompt]) => ({ olay, prompt, yer: EV, ara: "", seslendirme: "Fok balıkçının sesini taklit etti!" }));
  const x = olc(p, "sinematik", "Balıkçının evinde büyüttüğü fok akvaryumda konuşuyor").sahneler.map((s) => s.prompt);
  assert.match(x[0], /cottage/);
  for (const y of x.slice(1)) { assert.match(y, /inside a large public aquarium/); assert.doesNotMatch(y, /cottage|bathtub/); }
  for (const y of x) { assert.doesNotMatch(y, /sliding on its belly/); assert.doesNotMatch(y, /close-up[^.]*whole head and body/i); }
});

test("hiçbir şey söylemeyen 'dünya değişiyordu' sözü geri gönderilir, neyin değiştiğini söyleyen kalır (186. deneme)", () => {
  const k = (...soz) => JSON.stringify(sesKusurlari(soz));
  assert.match(k("Fok küvette oynuyordu.", "Balıkçı onu beslerken dünya değişiyordu!", "Sonra konuştu!"), /beylik/);
  assert.match(k("Fok küvette oynuyordu.", "Fok büyüyünce her şey değişti mi?", "Sonra konuştu!"), /beylik/);
  assert.doesNotMatch(k("Fok küvette oynuyordu.", "Fokun sesi bir gecede değişti!", "Sonra konuştu!"), /beylik/);
});

test("ikinci kişi hayvansa ve iş onunsa kadraj onu ister, tarif yarım kalmaz (188. deneme)", () => {
  const p = paket({ karakter: "A man in his late 40s, bearded, wearing a mustard yellow wool waistcoat and dark brown canvas trousers; he has a weathered, determined face.", ikinci: { ad: "the baboon", tarif: "a large, grey-brown furred baboon with a long snout" } });
  p.sahneler[1].prompt = "The baboon pushes the low wooden trolley toward the railway tracks, its thick fur rippling. The trolley creaks under the weight.";
  p.sahneler[2].prompt = "He hands a dried apricot to the baboon. The railway tracks run behind them.";
  const x = olc(p, "sinematik", "Demiryolu işaretçisi babuna makas kollarını öğretiyor").sahneler.map((s) => s.prompt);
  assert.match(x[1], /the baboon whole in the frame/);
  assert.match(x[2], /him and the baboon both whole in the frame/);
  assert.match(x[0], /he has a weathered face\b/);
  // İfade tarife yazılınca üç sahnede de aynı yüz donar.
  assert.doesNotMatch(olc(paket({ karakter: "A man in his late 30s, short dark hair, wearing a navy blue jacket and black rubber boots; his expression is intense and desperate." })).metin, /his expression is intense/);
});

test("yazarın ezberden yazdığı takip çekimi, yerinde çalışan kişinin önünden kaçmaz; giden, araç süren, hızı söylenen ve konusunda kamerayı isteyen kalır (35. paket)", () => {
  const yaz = (is, { kamera = "Three-quarter front tracking shot showing the whole face, 50mm lens, handheld movement", konu = "Köyün ustası işini yapar", ...ek } = {}) => olc({ ...paket(ek), sahneler: paket().sahneler.map((s, i) => (i ? s : { ...s, prompt: `${is}. His brow furrows with focus. ${kamera}.` })) }, "duygu", konu).sahneler[0].prompt;
  for (const x of ["He pulls the torn net taut with one hand, knotting the twine with the other", "He kneads the dough vigorously on the wooden table, his shoulders heaving", "He hauls the thick rope hand over hand, shoulders heaving", "He settles the final gear into place, and the clock starts ticking"]) { const y = yaz(x); assert.ok(!/tracking/i.test(y) && /eye-level, gentle push-in, the whole face and both hands in the frame\./.test(y), y); }
  assert.ok(!/tracking/i.test(yaz("He pulls the knife back, his shoulders dropping", { kamera: "Waist-up medium shot, 50mm lens, tracking shot moving back in front of him" })));
  for (const x of ["He runs across the clay toward the crate", "He drives the vintage tractor through the deep snow", "He rows the small wooden boat through crashing waves", "He descends the stone stairs rapidly, boots striking the hard steps"]) assert.match(yaz(x), /tracking/i, x);
  for (const x of ["He wanders through the ruined hall", "He makes his way through the crowd", "He heads toward the lit window", "He carries the sack up the stone stairs"]) assert.match(yaz(x), /tracking shot/i, x); // denetim, #991
  for (const x of ["He cycles along the dirt road", "He steps over the fallen log", "He edges along the narrow ledge", "He ducks under the low branch", "She floats through the silent corridor", "He hops across the wet stones", "He passes under the stone arch"]) assert.match(yaz(x), /tracking shot/i, x); // denetim, #996
  for (const x of ["He passes the bowl of soup to the girl", "He steps back and studies the clock", "He threads the needle, the yarn gliding through his fingers"]) assert.doesNotMatch(yaz(x), /tracking/i, x);
  assert.match(yaz("He darts between the grey trees", { kamera: "Three-quarter front tracking shot showing the whole face, moving back in front of him at running speed" }), /at running speed/);
  assert.match(yaz("He kneads the dough on the wooden table", { konu: "Kamera ustanın önünde dolaşsın, hamur yoğursun" }), /tracking shot/i);
});

test("kamera yazılmayınca binici bindiği şeyle yandan izlenir, merdiven inen ve top süren kadrajdan kaçmaz; yerinde iş yakın kalır (31, 0, 3, 12, 21, 88. denemeler)", () => {
  const yaz = (is) => olc({ ...paket(), sahneler: paket().sahneler.map((s, i) => (i ? s : { ...s, prompt: `${is}. The wind pulls at his coat.` })) }, "duygu", "Köyün ustası yola çıkar").sahneler[0].prompt;
  for (const [x, r] of [["He drives the dark green motorcycle rapidly toward the cracking bridge", /tracking shot from the side, moving beside him at the same speed, eye-level, him and the motorcycle both whole/], ["He rows the small wooden boat through the waves toward the cliffs", /him and the boat both whole/], ["He flies down the steep slope on the bicycle", /him and the bicycle both whole/], ["He steers the horse down the rocky slope", /him and the horse both whole/], ["He swims toward the sinking ship", /tracking shot from the side/], ["He descends the stone stairs rapidly", /from the side, moving beside him at running speed/], ["He makes his way through the crowd", /tracking shot/], ["He crosses the street with a tray", /from the side, moving beside him at walking speed, eye-level, him whole/], ["He walks across the swaying rope bridge", /tracking shot from the side/]]) assert.match(yaz(x), r, x);
  for (const x of ["He drives the iron nail into the wooden board", "He rides the carousel horse, laughing", "He guides the thread through the needle", "He repairs the bicycle on the side of the road", "He moves the lantern toward the wall"]) assert.doesNotMatch(yaz(x), /tracking/, x);
});

test("iri ama sığan hayvan da kadrajda sayılır: yılan ve anne aslan bütün görünür, ejderha zorlanmaz (46, 86. denemeler)", () => {
  const yap = (ad, tarif, cumle) => olc(paket({ ikinci: { ad, tarif }, sahneler: [0, 1, 2].map(() => ({ yer: "", ara: "", seslendirme: "Köylü yılanın yanında durdu!", prompt: `${cumle}. Dust drifts past. Medium wide shot, eye-level.` })) }), "sinematik", "Köylü yılanla karşılaşır").sahneler[1].prompt;
  assert.match(yap("the snake", "a huge snake with olive green scales, darker bands along its back and a flat head", "He pushes the rusty knife into the gap beside the snake, back bending"), /him and the snake both whole in the frame/);
  assert.doesNotMatch(yap("the dragon", "a colossal dragon with obsidian scales, leathery wings and a long tail", "He pushes the heavy stone toward the dragon, back bending"), /him and the dragon both whole in the frame/);
  const aslan = olc(paket({ karakter: "A young lion cub with a soft golden-tan coat and small rounded ears, four sturdy legs, a short tufted tail and amber eyes", ikinci: { ad: "the mother lion", tarif: "a massive, powerful adult lioness with a scarred muzzle and thick tawny fur" }, sahneler: ["The lion cub walks through the dry grass, nose low", "The lion cub stops and looks around", "The mother lion emerges from the shadows, moving toward the cub. The cub's posture relaxes"].map((x) => ({ yer: "", ara: "", seslendirme: "Yavru aslan sürüsünü arıyordu!", prompt: `${x}. Dry grass bends under its feet. Medium wide shot, eye-level.` })) }), "doga", "Aslan yavrusu sürüsünü kaybediyor").sahneler[2].prompt;
  assert.match(aslan, /the cub and the mother lion both whole in the frame/);
});

test("köşeli ayraç görüntü metnine girmez (119. deneme)", () => {
  const { metin } = olc(paket({ karakter: ADAM.replace("sand-colored linen coat", "[cobalt blue] linen coat") }));
  assert.ok(/cobalt blue linen coat/.test(metin) && !/[[\]]/.test(metin), metin.slice(0, 400));
});

test("sıfatların arasındaki virgül cümleyi bölmez: battaniye adsız kalmaz (237. deneme)", () => {
  const { metin } = olc(paket({ sahneler: [0, 1, 2].map((i) => ({ yer: "", ara: "", seslendirme: "Battaniyeyi sepetin üstüne çekiyor!", prompt: `He pulls a thick, worn dark ${["brown", "green", "grey"][i]} blanket over the basket with a faint smell of bread, snow falling around him. Medium wide shot, eye-level.` })) }));
  assert.ok(!/pulls a thick\./.test(metin), metin.slice(0, 600)); assert.ok(/a thick, worn dark brown blanket/.test(metin), metin.slice(0, 600));
});

test("dünyanın söylediği yer sahnede bir daha yazılmaz, kapalı gökten altın ışın inmez (238. deneme)", () => {
  const dene = (ek, dunya) => olc(paket({ dunya, sahneler: [0, 1, 2].map((i) => ({ yer: "", ara: "", seslendirme: "Hamuru yoğuruyor!", prompt: `She presses the ${["pale", "soft", "warm"][i]} dough flat with both palms. ${ek} Flour dust hangs in the air. Medium wide shot, eye-level.` })) })).metin;
  const D = "Interior of a rustic stone cottage, earthen floor. The wooden table stands on the left, the stone stove stands on the right. Dim light, gray sky visible outside, dusty air with soft golden rays hitting the floor.";
  const m = dene("The flour jar sits on the left, the stone stove stands on the right.", D);
  assert.ok(/The flour jar sits on the left\./.test(m), m.slice(0, 900)); assert.ok(!/jar sits on the left, the stone stove/.test(m), m.slice(0, 900));
  assert.ok(/soft pale rays hitting the floor/.test(m) && !/golden rays/.test(m), m.slice(0, 900));
  assert.ok(/The flour jar is on the left\./.test(dene("The stone stove stands on the right, the flour jar on the left.", D)));
  assert.ok(/soft golden rays hitting the floor/.test(dene("She waits.", D.replace("gray sky visible outside", "sunset outside"))));
});

test("finalde işi yapan hayvan sahneyi açar, kahraman ona bakar; yalnız yüzü anlatan cümle öne geçmez (244. deneme, 40. paket)", () => {
  const son = (prompt) => { const p = paket({ karakter: "A man in his mid 20s, lean build, hazel eyes, short dark hair, wearing a moss green canvas jacket, dark trousers and brown boots", ikinci: { ad: "the donkey", tarif: "a small donkey with a grey coat, long ears and a white muzzle" } }, { prompt }); return olc(p).metin; };
  assert.match(son("The donkey steps onto the wooden planks, lifting its hooves from the mud. His face relaxes into a relieved smile. Medium wide shot, eye-level."), /He watches as the donkey steps onto the wooden planks, lifting its hooves from the mud\. His face relaxes/);
  assert.match(son("The donkey stands in the yard. He strokes its neck with one hand. Medium wide shot, eye-level."), /He strokes its neck with one hand\. The donkey stands in the yard/);
});

test("kişinin baktığı, masada duran küçük eşya yüz çekiminde kadraja girer; anılmayan ya da bakılmayan eşya yüz çekimini bozmaz (255. deneme, 43. paket)", () => {
  const orta = (prompt) => olc(paket({ sahneler: ["He closes the door.", prompt, "He opens the window."].map((x) => ({ yer: "", ara: "", seslendirme: "Kimi bekliyor?", prompt: /Close/.test(x) ? x : `${x} Medium wide shot, eye-level.` })) })).metin;
  assert.match(orta("He looks toward the glass, his expression heavy. A single empty tea glass sits on the dark wooden table. Close-up of the face, handheld shot, eye-level."), /Waist-up medium shot, the whole face and the tea glass in the frame/);
  assert.match(orta("He looks toward the door, his expression heavy. A single empty tea glass sits on the dark wooden table. Close-up of the face, eye-level."), /Close-up of the face/);
  assert.match(orta("He looks down, a tear on his cheek. Close-up of the face, eye-level."), /Close-up of the face/);
});

test("kilitli kapıyı dışarıdan kıran kişi içeriye konmaz, içeride masaya ekmek koyan dışarı taşınmaz; yarım cümle kalmaz (256. deneme, 43. paket)", () => {
  const D = "Exterior of a rustic stone cottage lane. The cobblestone path lies on the left, the weathered wooden door stands on the right. A pale grey overcast sky hangs above.";
  const film = (ikinciSahne) => olc(paket({ dunya: D, sahneler: [["", "He runs toward the wooden door, eyes fixed on the locked door ahead. Medium wide shot, eye-level."], ["Inside the small stone entryway", ikinciSahne], ["Inside the small stone entryway", "He places the warm bread onto a wooden table. Soft light from a side window illuminates the bread. Medium wide shot, eye-level."]].map(([yer, prompt]) => ({ yer, ara: "", seslendirme: "Kapıya koştu!", prompt })) })).metin.split("\n");
  const m = film("He swings the heavy iron lever with all his strength against the rusty lock. A dull, heavy metallic clatter echoes through the space. Medium wide shot, eye-level.");
  assert.equal(m.length, 3); assert.ok(!/Inside the small stone entryway/.test(m[1]), m[1]); assert.match(m[2], /Inside the small stone entryway/);
  assert.ok(!/A dull\./.test(m[1]), m[1]);
  assert.match(film("He kneels beside the stove, strikes the lock of the cage and frees the trapped cat. Medium wide shot, eye-level.")[1], /Inside the small stone entryway/);
});

test("dışarıda bulunan eşya içerinin dünyasına yazılmaz; baştan görünen fener yerinde kalır (270. deneme)", () => {
  const FENER = { ad: "the small lantern", tarif: "a small metal lantern, matte black finish, with a glass lens and a sturdy handle" };
  const film = (sahneler, son) => olc({ ...paket({ dunya: "Interior of a weathered nylon tent, the ground is frozen rocky soil. The small lantern lies on the left, the tent fabric stands on the right. Nighttime, cold blue and grey tones.", nesne: FENER }), sahneler: sahneler.map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, olay: i === 2 ? son : "Dağcı çadırın içinde bekler.", prompt: `${x}. Medium wide shot, 50mm lens.` })) }, "duygu", "Dağcı çadırının üstüne düşen dev gölgeyi görür").dunya;
  const SON = "He looks through the narrow opening at the small lantern glowing on the snow";
  const disarida = film(["He holds his breath inside the sleeping bag", "He pulls the zipper downward with trembling fingers", SON], "Dağcı çadırın hemen dışındaki küçük fenerin dibinde duran tilkiyi görür.");
  assert.doesNotMatch(disarida, /lantern/);
  assert.match(disarida, /The tent fabric stands on the right/);
  for (const [ilk, son] of [["The small lantern glows beside his sleeping bag", "Dağcı çadırın hemen dışındaki tilkiyi görür."], ["He holds his breath inside the sleeping bag", "Dağcı küçük feneri yakar."]]) assert.match(film([ilk, "He pulls the zipper downward with trembling fingers", SON], son), /small lantern lies on the left/, son);
});

test("surun üstündeki nöbetçi avluda durmaz, hendeğe düşen anahtarın yanında beline kadar çizilmez, anahtar el boyundadır (271. deneme)", () => {
  const film = (olaylar, istemler, yerler = ["", "", "Elsewhere, in the dark moat below the rampart"], konu = "Nöbetçi kalenin kapısını kilitler, anahtarı surlardan düşürür") => olc({ ...paket({ dunya: "A stone castle courtyard, grey granite walls and uneven cobblestone floor. The castle gate stands on the right, the rampart stands on the left. Overcast grey sky, dim daylight.", nesne: { ad: "the key", tarif: "a massive iron key, arm-long, heavy and pitted with rust, dark grey metal" } }), sahneler: istemler.map((x, i) => ({ yer: yerler[i], ara: "", seslendirme: paket().sahneler[i].seslendirme, olay: olaylar[i], prompt: x })) }, "tarih", konu);
  const KAPI = "He slams the heavy wooden castle gate shut with both arms. Medium wide shot, eye-level.", SUR = "He leans against the stone teeth, eyes wide. The massive iron key slips from his trembling fingers. Waist-up medium shot, eye-level.", HENDEK = "The key falls through the air and strikes the stone wall. He watches from above, shoulders sagging in despair. The heavy iron key splashes into the murky moat. Waist-up medium shot, eye-level, tracking shot moving down toward the water, deep focus.";
  const r = film(["Nöbetçi kapıyı kapatır.", "Nöbetçi surun taş dişleri arasında dururken kemerindeki halkaya bakar.", "Demir anahtar karanlık hendeğe yuvarlanır."], [KAPI, SUR, HENDEK]).sahneler.map((x) => x.prompt);
  assert.match(r[1], /on top of the high stone rampart, between its stone teeth/);
  assert.match(r[1], /hand-long iron key slips/);
  assert.match(r[2], /in the dark moat below the rampart/);
  assert.match(r[2], /High above, he leans over the edge, small against the sky\..*Low-angle wide shot, static camera, the high edge and the dark water below both in the frame/);
  assert.ok(!r.some((x) => /massive iron key|arm-long|watches from above|Waist-up medium shot, eye-level, tracking/.test(x)));
  // Surlara aşağıdan bakan nöbetçi avludadır; konu dev bir anahtar istiyorsa boyu kalır.
  assert.doesNotMatch(film(["Nöbetçi kapıyı kapatır.", "Nöbetçi avludan surlara doğru bakar.", "Demir anahtar karanlık hendeğe yuvarlanır."], [KAPI, SUR, HENDEK]).sahneler[1].prompt, /on top of the high stone rampart/);
  assert.match(film(["Nöbetçi kapıyı kapatır.", "Nöbetçi avluda durur.", "Anahtar hendeğe düşer."], [KAPI, SUR, HENDEK], undefined, "Dev anahtarı taşıyan nöbetçi").sahneler[1].prompt, /massive iron key/);
});

test("bel planında iş yapan iki kişinin ikisi de karededir; sürünen ve uzaktaki kişide çekim açılır, yalnız kişide kalır (269. deneme)", () => {
  const COCUK = { ad: "the little boy", tarif: "a 6-year-old boy, messy dark hair, pale face, wearing a faded blue cotton shirt and grey linen shorts" }, HEYKEL = { ad: "the statue man", tarif: "an adult man coated in thick matte grey stone paint, grey coat and grey trousers" }, KOMSU = { ad: "the old neighbor", tarif: "an elderly man in his 70s, thin white hair, wearing a grey wool cardigan and brown trousers" };
  const son = (is, ikinci = null, kamera = "Waist-up medium shot, 50mm lens") => olc({ ...paket({ dunya: "Interior of a rustic stone cottage, earthen floor. The wooden table stands on the right, the hearth lies on the left. Warm lamp light.", ikinci }), sahneler: ["He walks into the cottage, snow on his shoulders", "He rubs his hands by the hearth", is].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. ${i === 2 ? kamera : "Medium wide shot, 50mm lens"}` })) }, "duygu", "Yorgun bir öğretmen küçük çocuğa bakar").sahneler[2].prompt;
  assert.match(son("He hands the warm bread to the old neighbor, his hands trembling", KOMSU), /Waist-up medium shot, both faces in the frame, 50mm lens/);
  // Ayakta duran altı yaşındaki çocuk bel planına yalnız saçıyla girer: çekim açılır; diz çöküp konuşulan çocuk sığar.
  assert.match(son("He hands the warm bread to the little boy, his hands trembling", COCUK), /Medium wide shot, 50mm lens, him and the little boy both whole in the frame/);
  assert.match(son("The statue man suddenly jerks his torso forward and sneezes. The guard recoils sharply, throwing the brush into the air", HEYKEL), /Waist-up medium shot, both faces in the frame/);
  assert.match(son("He brushes the dust off the cheek of the statue man", HEYKEL), /both faces in the frame/);
  assert.match(son("He smiles. The little boy crawls out from under the table", COCUK), /Medium wide shot, 50mm lens, him and the little boy both whole in the frame/);
  for (const [x, k] of [["He folds the letter and looks at the fire", null], ["The little boy pulls the soft blanket around his shivering body", COCUK]]) assert.doesNotMatch(son(x, k), /both faces in the frame/, x);
  assert.match(son("He hands the warm bread to the little boy", COCUK, "Waist-up medium shot of him and the little boy, 50mm lens"), /shot of him and the little boy, 50mm lens\./);
});

test("kaybolan köpek öğretmen ikinci alanını alsa da her sahnede kendi tarifiyle gelir; koridordaki final bahçeye çekilmez (274. deneme)", () => {
  const sahneler = [
    { yer: "", prompt: "He kneels slowly toward the thick bushes on the left, his hands trembling slightly as he reaches for the dog food packet. His hazel eyes are fixed on the dark leaves. The silver foil crinkles softly under his touch. Three-quarter front tracking shot showing the whole face, 50mm lens, handheld shot." },
    { yer: "Inside the overgrown school garden corner", prompt: "He reaches into the dark thicket, his arms extending to pull the shivering dog toward his chest. The dog, a small golden retriever with matted fur and wet nose, leans heavily into his cobalt blue sweater. His face softens with relief. Close-up of the face, 50mm lens, handheld shot, gentle push-in." },
    { yer: "Inside the school corridor", prompt: "He walks through the crowded hallway, both of his arms wrapped tightly around the sleeping dog. The teacher stops in her tracks, looking directly into his eyes with a warm, bright smile. His shoulders relax. Waist-up medium shot, 50mm lens, handheld shot, tracking shot moving backward in front of him." },
  ];
  const r = olc(paket({
    karakter: "A 10-year-old boy with messy chestnut hair, pale skin, and wide hazel eyes, wearing a cobalt blue wool sweater with a high ribbed collar, dark charcoal cotton trousers, and worn brown leather boots",
    ikinci: { ad: "the teacher", tarif: "A kind woman in her 40s, with soft wavy blonde hair, wearing a sage green linen blouse and beige trousers." },
    dunya: "Exterior of a school courtyard with overgrown green bushes and damp stone paths. The school building stands on the right, the dense shrubbery lies on the left. A pale grey sky hangs over a misty morning.",
    nesne: { ad: "the dog food packet", tarif: "a small crinkled silver foil packet with faded red edges, palm-sized" },
    sahneler: sahneler.map((x) => ({ ara: "", seslendirme: "Herkes başka yöne bakarken o sessizce arıyordu.", ...x })),
  }), "duygu", "Kimsenin görmediği sessiz çocuk, okulun kaybolan köpeğini tek başına bulup geri getirir");
  const [bir, iki, uc] = r.sahneler.map((x) => x.prompt);
  assert.ok(!/character: the dog/.test(bir), bir); // mama paketi köpeğin kendisi değildir
  for (const x of [iki, uc]) assert.match(x, /character: the dog, a small golden retriever with matted fur and wet nose/);
  assert.match(iki, /\. Exterior of a school courtyard/);
  assert.match(uc, /\. Inside the school corridor/);
  assert.match(uc, /Third character: the teacher, a kind woman/);
  assert.ok(!r.kusurlar.includes("hikâye ana mekâna hiç dönmüyor"), r.kusurlar.join("; "));
});

test("kar meleği yukarıdan görünür ve kanat çizdirmez; bakılan ayak izi ve yerdeki oyuncak kadraja girer (276. deneme)", () => {
  const kur = (prompt, ek = {}) => olc(paket({
    karakter: "A girl, 7 years old, petite build, bright blue eyes, messy blonde hair under a bright violet wool beanie; a thick navy blue padded jumpsuit with a high collar, matching waterproof boots",
    ikinci: { ad: "the father", tarif: "A man in his late 30s, short brown hair, wearing a heavy charcoal grey parka and dark trousers." },
    dunya: "An expansive snowy field under a pale morning sky. The small wooden fence stands on the right, the distant pine forest lies on the left.",
    nesne: { ad: "the small teddy bear", tarif: "a palm-sized, soft light brown plush teddy bear with stitched dark eyes" },
    sahneler: [prompt, prompt, prompt].map((x) => ({ yer: "", ara: "", seslendirme: "Babası onu izlemek için sessizce yanına gelmişti.", prompt: x })), ...ek,
  }), "duygu", "Karda melek yapan kız, ertesi sabah kendi izinin yanında ikinci bir iz bulur").sahneler[0].prompt;
  const melek = kur("She lies on the fresh snow, arms spreading wide to form large angel wings. Her rosy cheeks glow. Medium wide shot, eye-level, gentle push-in.");
  assert.match(melek, /arms spreading wide to press a wide snow-angel shape into the snow\./);
  assert.match(melek, /High-angle medium wide shot from straight above, the whole body and the shape in the snow in the frame/);
  assert.ok(!/angel wings/.test(melek), melek);
  // Melek gibi yüz kanat değildir; biçimi yapan kişi değilse kar meleği sayılmaz.
  assert.match(kur("She makes an angelic face in the snow. Medium wide shot, eye-level."), /makes an angelic face in the snow/);
  assert.match(kur("She watches. The snow forms angel wings on the statue. Medium wide shot, eye-level."), /The snow forms angel wings on the statue/);
  const iz = kur("She kneels in the snow, eyes fixed on a second set of footprints beside her own. She reaches out a gloved hand toward the mysterious trail. Close-up of the face, 50mm lens, gentle handheld movement.");
  assert.match(iz, /Medium wide shot from slightly above, the whole body and the footprints on the ground in the frame/);
  assert.match(iz, /reaches out a hand toward/); // tarifinde eldiven yok
  for (const [karakter, cumle] of [["A surgeon in her 40s, light skin, short dark hair, green scrubs and a surgical cap.", "She reaches out a gloved hand toward the open tray."], ["A burglar in his 30s, short dark hair, a plain black sweater and dark trousers.", "He reaches out a gloved hand toward the safe."], ["A boxer in his 20s, short black hair, red shorts and white boots.", "He raises his gloved fists."]]) assert.match(kur(`${cumle} Medium wide shot, eye-level.`, { karakter }), /gloved (?:hand|fists)/, karakter);
  const ayi = kur("She stops at the small teddy bear, looking up at the father. The small teddy bear sits bright and soft against the white ground. Waist-up medium shot, 50mm lens, static camera.");
  assert.match(ayi, /Medium wide shot, 50mm lens, static camera, the whole body and the small teddy bear on the ground in the frame\./);
  // Elindeki oyuncak bel planında kalır, kanatlı gerçek melek melek kalır.
  assert.match(kur("She holds the small teddy bear against her chest and smiles. Her boots rest on the snow. Waist-up medium shot, 50mm lens, static camera."), /Waist-up medium shot/);
  assert.match(kur("She stares at an angel with white wings in the snow. Medium wide shot, eye-level, static camera."), /an angel with white wings/);
});

test("mekân yazısı nesne olarak gelse de okunur: film yersiz ve saatsiz kalmaz (250 ve 280. deneme, 49. paket)", () => {
  const duz = olc(paket()), nesneli = olc(paket({ dunya: { ad: "the dunes", tarif: DUNYA } }));
  assert.equal(nesneli.metin, duz.metin); assert.deepEqual(nesneli.kusurlar, duz.kusurlar); assert.ok(!nesneli.kusurlar.includes("sabit mekân tarifi yok"));
  for (const dunya of [{ ad: "the dunes" }, "", null]) assert.ok(olc(paket({ dunya })).kusurlar.includes("sabit mekân tarifi yok"));
});

test("ahtapotun kolu kusur değildir, hayvanın tek yazılan gözü çifte döner (50. paket)", () => {
  const G = (karakter, prompt, konu = "Ahtapot dar delikten geçer") => olc(paket({ karakter, kurgu: { kahraman: "hayvan", amac: "kurtulmak", engel: "dar delik", donus: "sıkışır", final: "açık denize çıkar" } }, { prompt }), "doga", konu);
  const AHTAPOT = "A young octopus with eight flexible arms, two rows of pale suction cups, and a soft mantle; its skin is mottled sandy brown, featuring a single large, intelligent eye positioned on the side of its head";
  const x = G(AHTAPOT, "The young octopus grips the jagged stone, pulling its body forward with its eight arms. Wide full-body shot, high-angle.");
  assert.doesNotMatch(x.kusurlar.join(), /hayvanda insan uzvu/);
  assert.match(x.metin, /featuring large, intelligent eyes, one on each side of its head/);
  assert.match(G(AHTAPOT, "The young octopus grips the stone with its human hands. Wide full-body shot.").kusurlar.join(), /hayvanda insan uzvu/);
  assert.match(G("A grey wolf with long arms and thick fur", "The wolf runs across the snow. Wide full-body shot.", "Kurt karda koşar").kusurlar.join(), /hayvanda insan uzvu/);
  assert.match(G("A scruffy brown dog with a single amber eye and short fur", "The dog runs across the snow. Wide full-body shot.", "Tek gözlü köpek karda koşar").metin, /a single amber eye/);
});

test("yazıyla yazılan yaş okunur: çocuk imparator yetişkin çizilmez, sandık dolap boyunda olmaz, göğün yarım sözü yere eklenmez (289. deneme, 52. paket)", () => {
  const GIYSI = "pale skin, short messy dark hair, wearing a long cream silk tunic, dark brown linen trousers and simple leather sandals";
  const SALON = "Interior of a vast marble hall with cracked white columns and dusty floors. The throne stands on the left, the bronze door stands on the right. A pale grey sky visible through high, ruined arches. Soft, diffused daylight illuminates the dust motes in the air";
  const yaz = (kahraman, karakter, ek = {}) => olc({ ...paket({ karakter: `${karakter}, ${GIYSI}`, kurgu: { kahraman, amac: "tacı korumak", engel: "kapı kırılır", donus: "tacı uzatır", final: "hazine boştur" }, dunya: SALON, ...ek }), sahneler: ["The hero extends the golden crown toward the door, shoulders trembling", "The hero kneels beside the empty treasure chest, reaching inside", "The hero walks between the broken columns and tall weeds, shoulders slumped"]
    .map((x, i) => ({ yer: i > 1 ? "Elsewhere, in the ruined forum" : "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. Medium wide shot, 35mm lens` })) }, "tarih", "Roma nasıl yıkıldı");
  const bas = (...x) => yaz(...x).sahneler[0].prompt;
  const SANDIK = { nesne: { ad: "the empty treasure chest", tarif: "a man-high wooden chest with rusted iron edges and a broken lid" } };
  const a = yaz("On yaşındaki imparator ve miğferli komutan", "A man in his early childhood, small frame", SANDIK);
  assert.match(a.sahneler[0].prompt, /^A 10-year-old boy, slim build, pale skin/);
  assert.match(a.sahneler[1].prompt, /Key object: the empty treasure chest, a knee-high wooden chest/);
  assert.match(a.sahneler[2].prompt, /Elsewhere, in the ruined forum, a pale grey sky, in daylight/);
  assert.match(bas("On iki yaşındaki çırak", "A man in his late 30s, medium build"), /^A 12-year-old boy, slim build/);
  assert.match(bas("On beş yaşındaki saat çırağı", "A man in his late 30s, medium build"), /^A 15-year-old boy, slim build/);
  // Yaşı hikâyede yazılmayan çocuk da yetişkin çizilmez; yetişkinin yaşı, çocuğunu arayan babanın kendi yaşı değişmez.
  assert.match(bas("Terk edilmiş saraydaki gölge", "A boy in his early childhood, small frame"), /^A 6-year-old boy, small frame/);
  assert.match(bas("Kırk yaşındaki balıkçı", "A man in his early 40s, medium build"), /^A man in his early 40s, medium build/);
  assert.match(bas("On yaşındaki kızını arayan baba", "A man in his late 30s, medium build"), /^A man in his late 30s, medium build/);
  // Adam boyu dolap adam boyu kalır.
  const DOLAP = { nesne: { ad: "the wooden wardrobe", tarif: "a man-high wooden wardrobe with rusted iron edges and a broken door" } };
  assert.match(olc(paket(DOLAP), "tarih", "Adam dolabı açar").metin + olc(paket({ ...DOLAP }, { prompt: "He opens the wooden wardrobe with both hands. Medium wide shot, 35mm lens" }), "tarih", "Adam dolabı açar").metin, /a man-high wooden wardrobe/);
});

test("keman ustası keman değildir: ustanın yaptığı eşyanın tarifi her sahneye yazılır (denetimin bulduğu kusur, 52. paket)", () => {
  const yaz = (karakter, ad, tarif, prompt) => olc(paket({ karakter, nesne: { ad, tarif } }, { prompt }), "duygu", "Usta eserini bitirir").metin;
  const KEMAN = ["the violin", "a dark red violin with a cracked spruce top and a worn ebony fingerboard", "He lifts the violin from the bench with both hands. Medium wide shot, 35mm lens"];
  assert.match(yaz("A violin maker in his fifties, lean build, grey beard, wearing a brown leather apron over a white linen shirt and dark trousers", ...KEMAN), /Key object: the violin, a dark red violin with a cracked spruce top/);
  assert.match(yaz("A kite maker in his fifties, lean build, grey beard, wearing a brown leather apron over a white linen shirt and dark trousers", "the kite", "a large red silk kite with a bamboo frame and a long blue tail", "He lifts the kite from the bench with both hands. Medium wide shot, 35mm lens"), /Key object: the kite, a large red silk kite/);
  assert.match(yaz("A bell founder in his fifties, lean build, grey beard, wearing a brown leather apron over a white linen shirt and dark trousers", "the bell", "a large bronze bell with a cracked rim and a thick iron clapper", "He lifts the bell from the bench with both hands. Medium wide shot, 35mm lens"), /Key object: the bell, a large bronze bell/);
  // Kahramanın kendisi olan şey ayrıca eşya diye yazılmaz.
  assert.doesNotMatch(yaz("A small robot with a dented brass body, round glass eyes and thin jointed arms, rusted at the shoulders", "the robot", "a small brass robot with round glass eyes and thin jointed arms", "The robot lifts a cup from the bench. Medium wide shot, 35mm lens"), /Key object: the robot/);
});

test("302. deneme: bakılan hayvan karaltı değil kendisi çizilir; hayvanı soran konuda kahraman o hayvandır", () => {
  const sahne = (olay, prompt) => olc(paket({}, { olay, prompt: `${prompt} His boots sink into the sand. Medium wide shot, 35mm lens.` })).metin;
  assert.match(sahne("Göçebe uzaktaki zürafayı izler.", "He kneels low, eyes fixed on the distant silhouette."), /eyes fixed on the distant giraffe\./);
  assert.match(sahne("Göçebe kaçan tilkiyi takip eder.", "He runs after a fleeing orange shape."), /a fleeing orange fox\./);
  // hayvan zaten karedeyse, iki hayvan varsa, olay gölgeyi anlatıyorsa ya da karaltı bir kişininse dokunulmaz
  for (const [olay, prompt] of [["Göçebe zürafayı izler.", "He watches the giraffe, a tall silhouette in the haze."], ["Göçebe tilkiyi ve kurdu izler.", "He kneels, eyes fixed on the distant shape."], ["Göçebe çadıra düşen ayı gölgesini izler.", "He holds his breath, eyes fixed on the dark shape."], ["Göçebe uzaktaki adamı izler.", "He kneels, eyes fixed on the distant figure."]]) assert.ok(!/distant (?:fox|wolf)|dark bear|tall giraffe/.test(sahne(olay, prompt)), olay);
  const istek = (konu, tarz = "sinematik") => hikayeIstegi(konu, TARZLAR[tarz], { sahne: 3 }, [], "");
  assert.doesNotMatch(istek("mısırlılar kediye neden tapardı"), /sorulan hayvanın kendisidir/);
  for (const konu of ["zürafa nasıl uyur", "balık uyur mu", "köpekbalığı uyur mu", "en zehirli yılan"]) assert.match(istek(konu), /Kahraman sorulan hayvanın kendisidir/, konu);
  for (const konu of ["kediler neden mırlar", "sivrisinek neden ısırır", "örümcek ağı ne kadar sağlam", "gökyüzü neden mavi"]) assert.match(istek(konu), /Kahraman bunu merak edip deneyen ya da gözleyen biridir/, konu);
});

test("303. deneme: devenin taşıdığı tulum onun sırtında çizilir, yerde ikizi durmaz; deve ayağıyla göründüğü karede de tarifini alır", () => {
  const p = paket({ karakter: "A 10-year-old boy with sun-browned skin, dark messy hair, intense amber eyes, a dusty teal linen shirt, ochre cotton trousers and worn brown leather sandals",
    dunya: "The vast desert with endless yellow sand dunes under a pale grey sky. The heavy water skin lies on the left, the camel stands on the right. Thick airborne grit blurs the horizon.",
    nesne: { ad: "the heavy water skin", tarif: "a large, bulging tan leather pouch with thick dark straps" } });
  p.sahneler = [["Çocuk, devenin sırtındaki sallanan su tulumuna doğru koşar.", "He runs through the yellow sand toward the heavy water skin. The camel's large, wide feet kick up dust behind him. Medium wide shot, 35mm lens."],
    ["Çocuk tulumu sıkıca tutar.", "He clings to the heavy water skin with both hands. The camel's long, thick eyelashes flutter in the dust. Waist-up medium shot, 35mm lens."],
    ["Çocuk devenin boynuna sokulur.", "He buries his face into the camel's neck. The camel moves forward with steady steps. Medium wide shot, 35mm lens."]].map(([olay, prompt]) => ({ ...p.sahneler[0], olay, prompt }));
  const { metin, sahneler } = olc(p, "macera", "deve ile çocuk");
  assert.match(sahneler[0].prompt, /toward the camel\. The camel stands whole in the frame, the heavy waterskin strapped across its back\./);
  assert.doesNotMatch(metin, /water ?skin lies on the left/);
  for (const s of sahneler) assert.match(s.prompt, /Second character: the camel, a tall camel/);
  for (const s of sahneler.slice(0, 2)) assert.match(s.prompt, /Key object: the heavy waterskin, a large/);
  assert.match(sahneler[1].prompt, /clings to the heavy waterskin/);
});

test("1 Ocak videoları: her videoya uyan ikinci söz, inen tehlike ve sulanan merdiven söz kusurudur; amacı söyleyen soru değildir", () => {
  const k = (...soz) => JSON.stringify(sesKusurlari(soz, "sinematik", undefined, "Küçük kız donmuş kapıyı açmaya çalışır")), ILK = "Kapı buz tutmuştu, içeride ateş sönmek üzereydi!", SON = "Kapıyı açan, kardeşinin içeriden ittiği kürekti.";
  for (const x of ["Peki, neden bu kırık parçayı bu kadar büyük bir titizlikle onarıyor?", "Peki, bu yaşlı adam neden bu kadar büyük bir riski göze aldı?", "Ama bu kadar titiz çalışmasının sebebi neydi?"]) assert.match(k(ILK, x, SON), /her videoya uyan soru/, x);
  for (const x of ["Kardeşi donmadan bu buzlu kapı açılabilir mi?", "Teknesini batmaktan kurtarmak için neden bu kadar acele ediyordu?", "Peki, köpek neden her ışık huzmesinden kaçıyordu?", "Böyle karanlık bir gecede küçük baykuş neden bir an bile durmadı?", "Tuzlu su bu kadar soğukta neden donmuyor, yoksa yanılıyor mu?"]) assert.doesNotMatch(k(ILK, x, SON), /her videoya uyan soru/, x);
  assert.match(k("Suyun bulanması merdiveni gizler, ama asıl tehlike dibe iner.", "Kardeşi donmadan bu buzlu kapı açılabilir mi?", SON), /anlamı olmayan iş/);
  assert.match(k(ILK, "Kardeşi donmadan bu buzlu kapı açılabilir mi?", "Çocuk, ıslak ipiyle susuz kalmış köpeği serinletiyor!"), /anlamı olmayan iş/);
  for (const x of ["Tehlike her adımda biraz daha büyüyor, yol ise bitmiyordu!", "Korku içine işlemişti, yine de merdivenden aşağı indi!"]) assert.doesNotMatch(k(x, "Kardeşi donmadan bu buzlu kapı açılabilir mi?", SON), /anlamı olmayan iş/, x);
});

test("308. deneme: işin kendi tehlikesi işin sebebi değildir; 'tek sebebi neydi' her videoya uyan sorudur", () => {
  const k = (...soz) => JSON.stringify(sesKusurlari(soz, "sinematik", undefined, "buz pateni yapan kız")), ILK = "Buzdaki derin çatlağa rağmen kız durmadan kayıyordu!", NEDEN = "Kız neden çatlağın üstünden geçmek zorunda?";
  for (const x of ["Düşerse, babasının ona aldığı o gümüş madalyayı kaybedecekti.", "Çünkü kayarsa bacağı bir daha kırılacaktı.", "Dengesini kaybederse elindeki vazo kırılacaktı."]) assert.match(k(ILK, NEDEN, x), /işin kendi tehlikesini söylüyor/, x);
  // bedel başkasına düşüyorsa sebeptir; neden sorulmayan filmde tehlike söylenebilir
  for (const x of ["Batarsa, karşı köye ilaç hiç ulaşmayacaktı.", "Karşı kıyıdaki küçük kardeşi onu bekliyordu.", "Sütun çökerse, köpeğin saklandığı tünel kapanacaktı!"]) assert.doesNotMatch(k(ILK, NEDEN, x), /işin kendi tehlikesini/, x);
  assert.doesNotMatch(k(ILK, "Çatlak her saniye biraz daha açılıyordu.", "Düşerse, gümüş madalyasını kaybedecekti."), /işin kendi tehlikesini/);
  assert.match(k(ILK, "Peki, bu tehlikeli dansın tek sebebi neydi?", "Karşı kıyıdaki küçük kardeşi onu bekliyordu."), /her videoya uyan soru/);
});

test("işi çalgısını söyleyen kişi çaldığı, telini ya da yayını tuttuğu sahnede çalgının tarifi girer; oyun, ışık teli ve papyon girmez (denetim, 110. tur)", () => {
  const KEMANCI = "A 26-year-old violinist, slim build, short black hair, brown eyes, wearing a long grey wool coat over a dark blue sweater, black trousers and worn brown boots";
  const KEMAN = { ad: "the violin", tarif: "an old violin with a missing string, dark varnished wood and a worn black chin rest" };
  const yaz = (ilk, karakter = KEMANCI, ek = {}) => olc({ ...paket({ karakter, nesne: KEMAN, ...ek }), sahneler: ["He raises the violin to his shoulder", ilk, "He lowers the violin into its open case"].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. Medium wide shot, eye-level, gentle push-in.` })) }).sahneler[1].prompt;
  for (const x of ["He plays with closed eyes as people walk past", "A string snaps and curls beside his cheek", "He turns one peg and listens", "He puts the bow into the small bare hand of the child"]) assert.match(yaz(x), /Key object: the violin, an old violin with a missing string/, x);
  for (const x of ["He climbs the stairs toward the street", "He plays with the small dog beside the bench", "He fixes the string of lights above the door", "He straightens his bow tie"]) assert.doesNotMatch(yaz(x), /Key object/, x);
  // keman yapan usta çalmaz
  assert.doesNotMatch(yaz("He plays a slow tune on the radio", KEMANCI.replace("violinist", "violin maker")), /Key object/);
});

test("ana eşya parçasıyla, kabıyla ya da eş adıyla anıldığı sahnede de tarifini alır; aynı söz başka eşyanınsa almaz (denetim, #1100)", () => {
  const yaz = (ad, tarif, ilk, karakter) => olc({ ...paket(karakter ? { karakter } : {}), nesne: { ad, tarif }, sahneler: [`He lifts ${ad} from the table`, ilk, `He puts ${ad} on the shelf`].map((x, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. Medium wide shot, eye-level, gentle push-in.` })) }).sahneler[1].prompt;
  const PUSULA = ["the compass", "a small brass compass with a cracked glass face and a worn leather cord"], FIDAN = ["the sapling", "a tiny green sapling with two leaves in a tall glass jar"], BILET = ["the train ticket", "a small rectangular paper slip, pale cream color, slightly crumpled edges"], KUTU = ["the music box", "a small wooden music box with brass corners and a red lining"];
  for (const [[ad, tarif], x] of [[PUSULA, "The needle swings slowly toward the north"], [FIDAN, "He holds the tall jar against his chest"], [FIDAN, "The small plant bends in the wind"], [BILET, "He reaches for the pale cream paper slip"], [KUTU, "He lifts the lid with two fingers"]]) assert.match(yaz(ad, tarif, x), new RegExp(`Key object: ${ad}`), x);
  for (const [[ad, tarif], x] of [[PUSULA, "He walks along the wall toward the window"], [KUTU, "He lifts the lid of the copper pot"], [FIDAN, "He fills the glass with water"], [BILET, "He folds his coat over the chair"]]) assert.doesNotMatch(yaz(ad, tarif, x), /Key object/, x);
  assert.doesNotMatch(yaz(...PUSULA, "The needle pierces the cloth", "A 50-year-old tailor with short grey hair and brown eyes, wearing a white shirt and a brown vest, a silver needle pinned on the collar"), /Key object/);
});

test("durup bakan hayvanın kamerası da durur; koşan, yürüyen hayvanınki gider (314. deneme)", () => {
  const KOPEK = "A large dog with short black fur, a muscular build, a white patch on the chest and bright brown eyes", IKI = "A black dog with short sleek fur and a white dog with thick fluffy fur, both with wet noses and bright eyes";
  const yaz = (x, karakter = KOPEK) => olc({ ...paket({ karakter }), nesne: null, sahneler: ["The dog runs across the meadow", "The dog sniffs the ground", x].map((y, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${y}. Medium shot, tracking shot, moving back in front of it at walking speed.` })) }, "viral", "iki köpek bir kemik").sahneler[2].prompt;
  for (const [x, k] of [["The black dog and the white dog stare into the small hole in the thicket", IKI], ["The dog stares at the closed gate"], ["The dog sits beside the empty bowl"], ["The dog freezes, ears raised"], ["The cat and the dog struggle inside the box, pushing against each other", "A cat with soft orange fur and bright green eyes, a small sturdy body"], ["The dog curls up inside the basket"]]) { assert.doesNotMatch(yaz(x, k), /walking speed/, x); assert.match(yaz(x, k), /gentle push-in/, x); }
  assert.match(yaz("The black dog and the white dog stare into the small hole in the thicket", IKI), /both whole in the frame/);
  for (const x of ["The dog walks along the fence from left to right", "The dog stares ahead, then trots toward the gate", "The dog sits in the cart as it rolls down the road"]) assert.match(yaz(x), /at (?:walking|running) speed/, x);
});

test("iki yana açılan kollar dikey bel planında kesilmez, çekim açılır; öne uzanan kol, resimdeki kişi ve geniş plan kalır (363. deneme)", () => {
  const yaz = (x, cekim = "Waist-up medium shot, eye-level, push-in") => olc({ ...paket(), sahneler: ["He opens the door", x, "He closes the door"].map((y, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${y}. ${cekim}.` })) }).sahneler[1].prompt;
  for (const x of ["He stretches his arms out wide under the spotlight", "He waits between the heavy red curtains, arms spread wide like branches", "He opens his arms wide and laughs"]) assert.match(yaz(x), /Medium wide shot, the whole face and both hands in the frame, eye-level/, x);
  assert.match(yaz("He spreads his arms wide", "Close-up of the face, eye-level, push-in"), /Medium wide shot, the whole face and both hands in the frame/);
  for (const x of ["He looks at the photograph of a boy, arms spread wide", "He looks at the closed door"]) assert.doesNotMatch(yaz(x), /Medium wide shot, the whole face/, x);
  assert.match(yaz("He spreads his arms wide", "Full-body wide shot, eye-level, push-in"), /Full-body wide shot/);
});

test("lambaya uzanan kadının çekimi yalnız yüz değildir, eller de kareye girer; çocuğa uzanan el bu kurala girmez (310. deneme)", () => {
  const yaz = (x) => olc({ ...paket(), sahneler: ["He opens the door", x, "He closes the door"].map((y, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${y}. Close-up of the face, 50mm lens, eye-level, push-in shot.` })) }).sahneler[1].prompt;
  assert.match(yaz("He reaches for the lamp on the nightstand with trembling hands, fingers stretching toward the switch"), /Medium wide shot, the whole face and both hands in the frame/);
  // Tel örgünün ardından el sallayan kardeşin eli yüz çekiminin dışında kalıyordu (362. deneme).
  assert.match(yaz("He raises his arm toward the left, looking through the metal gaps"), /Medium wide shot, the whole face and both hands in the frame/);
  assert.doesNotMatch(yaz("He raises his eyes toward the left, looking through the metal gaps"), /both hands in the frame/);
  // İşi yapan parmaklar cümlede adıyla yazılıysa yüz çekimi onları da alır (164, 199, 235 ve 307. denemeler).
  assert.match(yaz("He leans forward, both of his arms reaching toward the trembling mechanical fingers"), /Medium wide shot, the whole face and both hands in the frame/);
  for (const x of ["He kneads the fine dust and wet clay together, his fingers working deeply into the mass", "He bends toward the open table clock, his fingers gently nudging the brass cogs", "He rubs the condensation from the window with a trembling hand"]) assert.match(yaz(x), /lose-up shot, the whole face and both hands in the frame/, x);
  for (const x of ["He listens to the silence, his hands cold", "He looks at the child with a gentle smile", "He remembers her fingers on the piano"]) assert.match(yaz(x), /Close-up of the face/, x);
  assert.doesNotMatch(yaz("He reaches for the stars in the dark sky"), /Medium wide shot, the whole face and both hands/);
});

test("bıçak, çekiç ve makas kol boyunda yazılmaz; balta ve değnek boyunu korur (338. deneme)", () => {
  const yaz = (ad, tarif) => olc(paket({ nesne: { ad, tarif } }, { prompt: `He lifts ${ad} from the table with one hand. Waist-up medium tracking shot, 35mm lens` }), "duygu", "Fırıncı ekmeği böler").metin;
  assert.match(yaz("the rusty bread knife", "a long, thin steel blade with a dark wooden handle, arm-long"), /dark wooden handle, forearm-long/);
  assert.match(yaz("the knife", "an arm-long iron knife with a cracked dark wooden handle"), /a forearm-long iron knife/);
  // Boyu silinen tarifin başında "a unfinished", "an wooden" kalmaz (360. deneme).
  assert.match(yaz("the wooden boat", "a palm-sized unfinished wooden boat, dark oak texture, small star on the hull"), /boat, an unfinished wooden boat/);
  assert.match(yaz("the heavy steel axe", "a large, arm-long tool with a dark steel blade and a worn handle"), /, arm-long tool/);
});

test("robot kahraman insan sayılmaz: 'It falls' cümlesine eşyanın tarifi girmez, kolu olan robotun uzandığı bebek kadraja girer (339. deneme)", () => {
  const ROBOT = "A human-sized dented grey steel robot with a round head and two glowing amber eyes, wearing a worn cobalt blue wool vest, standing on heavy rusted iron feet";
  const yaz = (karakter) => olc({ ...paket({ karakter }), ikinci: { ad: "the baby", tarif: "a tiny toddler with soft blonde curls, wearing a pale cream cotton romper" }, nesne: { ad: "the metal finger", tarif: "a thick, blunt grey steel finger with a rounded tip and silver scratched edges" }, sahneler: [
    "It falls heavily onto the wooden floor, metal joints locking. A wide tracking shot shows the whole body, 35mm", "It reaches out toward the baby, its heavy body swaying. The baby wobbles in front of it, eyes wide. A close-up of the face shows the amber eyes dimming, 35mm", "The baby grips the metal finger tightly, pulling the robot forward. Medium wide shot, 35mm",
  ].map((prompt, i) => ({ yer: "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt })) }, "mini", "yürümeyi öğrenen robot").sahneler.map((x) => x.prompt);
  const [bir, iki, uc] = yaz(ROBOT);
  assert.doesNotMatch(bir, /Key object/);
  assert.match(iki, /medium wide shot/i);
  assert.doesNotMatch(iki, /close-up/i);
  assert.match(uc, /Key object: the metal finger/);
});

test("sokaktaki kapının basamağı ayrı yapı değildir, kapalı gökten güneş inmez, 'small round stone hut' aynı kulübedir (2 Ocak 15:00 videosu, 364. deneme)", () => {
  const sokak = olc({ ...paket(), karakter: "A 28-year-old man, average height, lean build, short dark hair, hazel eyes, wearing a brick red wool coat with a high collar, dark denim trousers, and sturdy leather boots.", ikinci: {"ad": "the dog", "tarif": "a medium-sized, golden-furred, three-year-old Labrador Retriever, calm, obedient, standing about half a meter tall at the shoulder"}, ucuncu: {"ad": "the mother", "tarif": "a 70-year-old woman, silver hair in a bun, gentle face, wearing a muted gray cardigan over a soft beige dress and simple flats"}, nesne: null, dunya: "A narrow ancient stone street in an old town, cobblestones uneven and damp, stone walls on both sides, a small clinic door at the far end. The street lies on the left, the clinic stands on the right. Daylight is pale blue, soft overcast, a light mist clings to the stones, warm sunlight filters through narrow gaps, casting gentle shadows.", sahneler: [{"yer": "", "ara": "", "prompt": "He climbs the steep stone slope, both arms wrapped around the pristine white nylon leash as the dog rests on his back, shoulders heaving, feet digging into the uneven cobbles, eyes fixed on the clinic doorway ahead. The leash strains slightly under his grip, the dog's tail sways with each step. The stone dust rises in a thin cloud behind him. The street stretches forward, the ancient walls framing the ascent. Soft overcast light casts a muted glow on his coat, the high collar catching a faint highlight. Three-quarter front tracking shot, steady, following his ascent."}, {"yer": "", "ara": "", "prompt": "He pauses midway, breath ragged, while his mother watches anxiously from the street edge, hand reaching toward the leash. The leash trembles as his grip loosens, the dog's ears perk up. A thin mist curls around their legs, the stone street glistening under soft overcast light. Medium wide shot, shallow focus, background blurred."}, {"yer": "", "ara": "", "prompt": "He reaches the clinic doorway, lowers the dog gently onto the stone steps, then takes the mother's hand, both stepping together toward the entrance, the leash now slack, the dog standing close beside them. Their shoulders relax. The clinic's wooden door stands open, warm light spilling out onto the cobbles. The street behind them fades into shadow. The overcast light now catches the brick red wool coat, making it glow against the muted backdrop. Medium wide shot, steady."}].map((x, i) => ({ ...x, seslendirme: paket().sahneler[i].seslendirme })) }, "macera", "genç veteriner ayağı incinen köpeği sırtında taşıyor");
  assert.ok(!sokak.kusurlar.some((k) => /merdiven, köprü, çatı/.test(k)), sokak.kusurlar.join()); // bu kusur sahneyi kapalı bir merdiven boşluğuna taşıttı
  assert.doesNotMatch(sokak.sahneler[2].prompt, /overcast/); assert.match(sokak.sahneler[2].prompt, /stone steps/);
  for (const x of sokak.sahneler) assert.match(x.prompt, /bandage around its front left paw/);
  const kulube = (yer, dunya = "Interior of a small rustic stone hut, with a dirt floor and timber beams. The stone fireplace stands on the right, the wooden door stands on the left. Morning light through a small window.") => olc({ ...paket(), nesne: null, dunya, sahneler: ["He holds the lid with both hands", "He lies on coarse straw, slowly opening his eyes", "He places the lid on the shelf"].map((x, i) => ({ yer: i === 1 ? yer : "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. Medium wide shot, eye-level, gentle push-in.` })) }).sahneler[1].prompt;
  assert.match(kulube("Inside the small round stone hut"), /stone fireplace stands on the right/);
  assert.doesNotMatch(kulube("Inside the small round stone tower"), /stone fireplace stands on the right/);
  assert.doesNotMatch(kulube("Inside the large stone hut", "Interior of a tiny crowded stone hut, with a dirt floor. The stone fireplace stands on the right. Morning light through a small window."), /stone fireplace stands on the right/, "karşıt boy başka kulübedir");
});

test("camdaki yağmur izi dışarıdaki sahnenin göğüne yazılmaz, 'small wooden room' şirin odanın kendisidir (365. deneme)", () => {
  const ODA = "Interior of a cozy wooden room with a large window. The empty bowl lies on the left, the wooden window sill stands on the right. Outside, a dark blue twilight sky with falling rain streaks visible on the glass.";
  const film = (yer, dunya = ODA, yerler = [yer, "Elsewhere, under a dark wooden eaves", yer]) => olc({ ...paket(), nesne: null, dunya, sahneler: ["He opens the cage door with one hand", "He waits under the wet eave, shivering", "He sits down at the table"].map((x, i) => ({ yer: yerler[i], ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. Medium wide shot, eye-level, gentle push-in.` })) });
  const f = film("Inside the small wooden room");
  assert.match(f.sahneler[1].prompt, / Elsewhere, under a dark wooden eaves, a dark blue twilight sky with falling rain\. /); assert.match(f.sahneler[2].prompt, /The empty bowl lies on the left/);
  assert.ok(!f.kusurlar.some((k) => /ana mekâna hiç dönmüyor/.test(k)), f.kusurlar.join());
  const orta = (dunya) => film("", dunya, ["", "Inside the small wooden room", ""]).sahneler[1].prompt;
  assert.match(orta(ODA), /The empty bowl lies on the left/); assert.doesNotMatch(orta(ODA.replace("cozy", "vast")), /The empty bowl lies on the left/, "geniş salonda küçük oda başka yerdir");
});

test("gece şehri iç mekân değildir; ilk sahnesi fırının tezgâhında geçen film fırında başlar, sokak lambası oraya girmez (367. deneme)", () => {
  const SEHIR = "Interior of a quiet sleeping city at night. The cobblestone streets lie on the left, the dark stone buildings stand on the right. A deep indigo sky hangs above.";
  const film = (ilk, dunya = SEHIR) => olc({ ...paket(), dunya, nesne: { ad: "the street lamp", tarif: "a tall wrought-iron street lamp with a frosted glass globe and a matte black finish" }, sahneler: [ilk, "He reaches for the street lamp on the corner", "He sits down on the curb"].map((x, i) => ({ yer: i ? "" : "Inside the warm bakery with wooden counters", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. Medium wide shot, eye-level, gentle push-in.` })) }).sahneler.map((x) => x.prompt);
  const [bir, iki] = film("He tiptoes from right to left toward the bakery counter, eyes fixed on the glowing lamp");
  assert.match(bir, /Inside the warm bakery with wooden counters/); assert.doesNotMatch(bir, /street lamp|cobblestone streets/);
  assert.match(iki, /A quiet sleeping city at night\. The cobblestone streets/); assert.match(iki, /Key object: the street lamp/);
  assert.match(film("He walks along the curb with slow steps")[0], /cobblestone streets lie on the left/, "fırını anmayan ilk sahne ana mekândadır");
  assert.match(film("He walks along the curb", "Interior of a small city apartment. The bed lies on the left, the desk stands on the right.")[1], /Interior of a small city apartment/);
});

test("yalnız ilk sahnesi başka yerde geçen film orada başlar: enkaz, şato, kulis; adı değişen aynı oda ve ana mekânın eşyasını anan sahne yerinde kalır (363, 364, 369. denemeler)", () => {
  const film = (dunya, yerler, ilk) => olc({ ...paket(), dunya, nesne: null, sahneler: [ilk, "He walks along the floor with slow steps", "He stops and lifts his head"].map((x, i) => ({ yer: yerler[i], ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. Medium wide shot, eye-level, gentle push-in.` })) }).sahneler.map((x) => x.prompt);
  const HASTANE = "Interior of a modern hospital, polished white marble floors. The bright white hallway lies on the left, the reception desk stands on the right. Midday, soft daylight.";
  const [bir, iki] = film(HASTANE, ["Inside the dark debris-filled void", "Inside the modern hospital", "Inside the modern hospital"], "He pushes a slab aside. The debris lies on the left, the collapsed ceiling stands on the right");
  assert.match(bir, /Inside the dark debris-filled void\./, "enkazın altına gün ışığı yazılmaz"); assert.doesNotMatch(bir, /hospital|reception desk/); assert.match(iki, /Interior of a modern hospital/);
  // Yeri andığı eşyadan değil, yalnız ilk sahneye başka yapı yazılmasından belli olan film.
  const KULUBE = "Interior of a small rustic stone hut, with a dirt floor. The stone fireplace stands on the right, the wooden door stands on the left. Morning light through a small window.";
  const sato = (ilk, yerler = ["Inside the grand stone castle hall", "Inside the small round stone hut", "Inside the small round stone hut"]) => film(KULUBE, yerler, ilk)[0];
  assert.match(sato("He holds the crown with both hands, dust motes dancing in the torchlight"), /Inside the grand stone castle hall\./);
  assert.match(sato("He holds the crown with both hands beside the stone fireplace"), /stone hut/, "kulübenin ocağını anan sahne kulübededir");
  assert.match(sato("He holds the crown with both hands", ["Inside the grand stone castle hall", "", ""]), /stone hut/, "öteki sahneler yerini yazmadıysa ilkin yeri okunmaz");
  assert.match(sato("He holds the crown with both hands", ["Inside the rustic stone hut", "Inside the small round stone hut", "Inside the small round stone hut"]), /stone hut/);
});

test("suyun altında süzülen son sahne buzun üstündeki ana mekâna taşınmaz; suyu yalnız kıyıdan gören sahne döner (370. deneme)", () => {
  const BUZ = "The Antarctic coastline lies on the left, the icy shelf stands on the right. The ground is hard, white ice under a pale grey sky.", DERIN = "Elsewhere, in the dark churning water below the ice shelf";
  const film = (son) => olc({ ...paket(), karakter: "A penguin with a sleek black back, a white belly and a bright orange beak", dunya: BUZ, nesne: null, sahneler: ["The penguin waddles across the hard white ice", "The penguin plunges into the dark water below the ice", son].map((x, i) => ({ yer: i ? DERIN : "", ara: "", seslendirme: paket().sahneler[i].seslendirme, prompt: `${x}. Medium shot, eye-level, tracking shot.` })) });
  const kalan = film("The penguin glides through the deep ocean, its body cutting through the water");
  assert.match(kalan.sahneler[2].prompt, /in the dark churning water below the ice shelf/); assert.doesNotMatch(kalan.sahneler[2].prompt, /hard, white ice/);
  assert.match(film("The penguin stands on the rim and shakes its head").sahneler[2].prompt, /hard, white ice/);
});

test("başlığa emoji konmaz; konuya emojiyi yazan kişi isterse kalır, harf ve noktalama bozulmaz (83. paket)", () => {
  const b = (baslik, konu) => olc(paket({ baslik }), "sinematik", konu).baslik;
  assert.equal(b("🔥 Çölde son damlayı arayan göçebe 😱"), "Çölde son damlayı arayan göçebe");
  assert.equal(b("Çölde son damlayı arayan göçebe 👨‍👩‍👧 kim?"), "Çölde son damlayı arayan göçebe kim?");
  assert.equal(b("Çölde son damla 💧, göçebe ve kum 🇹🇷"), "Çölde son damla, göçebe ve kum");
  assert.equal(b("Çölde 3 gün, 2 kova ve 1 göçebe"), "Çölde 3 gün, 2 kova ve 1 göçebe");
  assert.match(b("Çölde su arayan göçebe 🐪", "Göçebe çölde su arar, başlığa 🐪 koy"), /🐪$/u);
});

test("84. paket: pazarda biten hikâyenin finali pazarda kalır, tezgâhlar çölün ortasına kurulmaz", () => {
  const COL = "The desert expanse with rolling sand dunes. The dunes stand on the right, the horizon lies on the left. Pale blue daytime sky, clear air with fine sand drifting low on the ground";
  const SOZ = ["Kral çölde altın dağıttı, sonra kimse onu istemedi!", "Şehir kapısında herkese avuç avuç altın verdi.", "Altın bollaşınca ekmeğin fiyatı göğe çıktı."];
  const yaz = (son, tezgah = "amidst the stalls, looking at the chaos", tezgahlar = " The market stalls stand on the right.") => olc({ ...paket({ karakter: "A man in his late 40s, sturdy build, short beard, in a long cream cotton tunic and a saffron scarf", dunya: COL }), sahneler: [
    { yer: "", ara: "", seslendirme: SOZ[0], prompt: "He walks steadily through the dunes, eyes fixed on the distant path. Waist-up medium tracking shot, 35mm lens." },
    { yer: "Inside the city gate made of sun-dried mud bricks", ara: "", seslendirme: SOZ[1], prompt: "He holds out a small cloth pouch toward the crowd. Close-up of his face, 85mm lens." },
    { yer: son, ara: "", seslendirme: SOZ[2], prompt: `He stops ${tezgah}, his shoulders slumped.${tezgahlar} Waist-up medium tracking shot, 35mm lens.` },
  ] }, "tarih", "altınlarıyla çölü geçen kral").sahneler.map((x) => x.prompt);
  const a = yaz("Elsewhere, in the bustling marketplace");
  assert.match(a[2], /Elsewhere, in the bustling marketplace/);
  assert.match(a[1], /city gate/);
  assert.doesNotMatch(a[2], /rolling sand dunes/);
  // Tezgâhı karede durmayan yerde eski kural geçerlidir: final filmin ana yerine döner.
  assert.doesNotMatch(yaz("Elsewhere, in the old courtyard", "beside the wall", "")[2], /marketplace/);
});
