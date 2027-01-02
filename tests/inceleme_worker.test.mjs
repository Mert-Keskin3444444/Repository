// Biten videonun incelemesi: kusur → ders → sonraki senaryo. Yanlış alarm ders olmamalı, ders yokken senaryo isteği değişmemeli.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { DENETCI, DERS_BASI, KUSURLAR, dersleriYenile, incelemeDersi, incelemeGeldi, kaliteNotu, nottanKusur } from "../video/telegram/inceleme.js";

const worker = (await import("../video/telegram/cloudflare_worker.js")).default;
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const VERI = (ek = {}) => ({
  is: "a1", videoId: "aaaaaaaaaaa", baslik: "Fırtına <Köprüsü>", toplam: 3, resimler: ["QUJD", "REVG"], notlar: [], dersler: [],
  sahneler: [{ no: 1, soz: "Fırtına koptu." }, { no: 2, soz: "Çocuk köprüde." }, { no: 3, soz: "Taş düştü." }], ...ek,
});

function kur({ kv = {}, groq = { kusurlar: [] }, cf } = {}) {
  const store = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const tg = [], sorulan = [], cfSorulan = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G",
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => void store.set(k, v),
      delete: async (k) => void store.delete(k),
    },
    ...(cf ? { AI: { run: async (model, govde) => { cfSorulan.push({ model, govde }); return { response: cf }; } } } : {}),
  };
  const b = { store, tg, sorulan, cfSorulan, env, groq };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (url.includes("api.telegram.org")) { tg.push({ metod: url.split("/").pop(), ...JSON.parse(init.body || "{}") }); return Response.json({ ok: true, result: { message_id: 9 } }); }
    if (url.includes("api.groq.com")) {
      sorulan.push(JSON.parse(init.body || "{}"));
      return b.groq === null ? Response.json({ error: { message: "rate limit" } }, { status: 429 }) : Response.json({ choices: [{ message: { content: typeof b.groq === "string" ? b.groq : JSON.stringify(b.groq) } }] });
    }
    return Response.json({});
  };
  return Object.assign(b, {
    gonder: (ek, anahtar = "K") => worker.fetch(new Request("https://w/kuyruk_api/done", { method: "POST", headers: { "x-mert-key": anahtar }, body: JSON.stringify({ inceleme: VERI(ek) }) }), env, { waitUntil: () => {} }),
    dokun: async (data) => {
      let p;
      await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }) }), env, { waitUntil: (x) => (p = x) });
      await p;
    },
    o: { env, chatId: "42", messageId: null, a: { kvGet: async (_, k, v = null) => (store.has(k) ? JSON.parse(store.get(k)) : v), tgCall: async () => ({}) } },
    json: (k) => JSON.parse(store.get(k) || "null"),
    son: () => tg.filter((m) => m.text).at(-1),
  });
}
const kusur = (...l) => ({ kusurlar: l.map(([sahne, kod, neden = ""]) => ({ sahne, kod, neden })) });

test("poddaki denetçinin sahnede bulduğu her kusurun botta karşılığı vardır", () => {
  // "ten" ve "pati" botta yoktu: oyuncak gibi ten puandan düşmüyor, incelemede hiç yazmıyordu (29 Aralık).
  const esik = readFileSync(new URL("../video/otonom_denetci.py", import.meta.url), "utf8").match(/^ESIK = \{([^}]+)\}/m)[1];
  const turler = [...esik.matchAll(/"(\w+)":/g)].map((m) => m[1]);
  assert.ok(turler.length > 25 && turler.includes("bacak"));
  // kayma: son karede sorulur, kare yeniden kurulur; bos: kişisiz yer resmi; bozuk: yüz portresi. Üçü de sahnenin kusuru diye yazılmaz.
  for (const tur of turler.filter((x) => !["kayma", "bos", "bozuk"].includes(x))) assert.ok(KUSURLAR[DENETCI[tur]]?.ad, tur);
  assert.deepEqual(nottanKusur(["denetçinin geçiremediği: 1. sahne ten, 2. sahne bacak, 3. sahne pati"]).k, { ten: [1], gorunum: [2], el: [3] });
  assert.deepEqual(nottanKusur(["denetçinin geçiremediği: 1. sahne ters"]).k, { karisan: [1] }); // kişi değişmedi, giysiler karıştı
  assert.deepEqual(nottanKusur(["denetçinin geçiremediği: 2. sahne itis"]).k, { eylem: [2] }); // kapıyı itmesi yazılan kişi itmiyor
});

test("kareden silinemeyen uydurma yazı kusurdur, silinen değildir", () => {
  assert.deepEqual(nottanKusur(["karelerde 1 uydurma yazı silindi, 2 silinemedi"]).k, { yazi: [] });
  assert.deepEqual(nottanKusur(["karelerde 3 uydurma yazı silindi"]), { k: {}, teknik: [], kapanan: {}, karisik: {} });
  // Podun yazdığı söz değişirse kusur sessizce kaybolur
  assert.match(readFileSync(new URL("../video/otonom_uretim.py", import.meta.url), "utf8"), /uydurma yazı silindi" \+ \(f", \{yazi\[1\]\} silinemedi"/);
});

test("başı kadrajdan çıkan klip nottan okunur, düzelen yazılmaz", () => {
  const { k, teknik } = nottanKusur(["DİKKAT: parça 2/3 kusurlu kaldı (kahramanın başı kadrajdan çıkıyor), ikinci çizim de düzeltmedi",
    "parça 1/3 üretim sırasında yeniden çizildi (kahramanın başı kadrajdan çıkıyor), düzeldi"]);
  assert.deepEqual([k, teknik], [{ kadraj: [2] }, []]);
  assert.deepEqual(nottanKusur(["DİKKAT: parça 3/3 kusurlu kaldı (elindeki eşya başka bir şeye dönüşüyor, kişi işini bırakıp kameraya bakıyor), ikinci çizim de düzeltmedi"]).k, { esya: [3], bakis: [3] });
  assert.deepEqual(nottanKusur(["DİKKAT: parça 1/3 kusurlu kaldı (kadraja film çekim aleti giriyor), ikinci çizim de düzeltmedi"]).k, { alet: [1] });
  assert.deepEqual(nottanKusur(["DİKKAT: parça 3/3 kusurlu kaldı (bütün görünmesi gereken şey kadrajdan çıkıyor), ikinci çizim de düzeltmedi"]).k, { yiten: [3] });
});

test("üretim notlarından kesin kusurlar okunur, düzelen ve teknik olanlar ayrılır", () => {
  const { k, teknik } = nottanKusur([
    "denetçinin geçiremediği: ana görsel yas, 2. sahne kisi, 5. sahne el, 5. sahne benzerlik",
    "DİKKAT: sırtı dönük kahraman kameraya döndü, yüzünü model uydurdu: parça 1, 3",
    "DİKKAT: parça 4/6 kusurlu kaldı (görüntü hiç kıpırdamıyor), ikinci çizim de düzeltmedi",
    "parça 2/6 üretim sırasında yeniden çizildi (renkler patlıyor), düzeldi",
    "parça 6/6 üretim sırasında yeniden çizildi (ortasında başka görüntüye atlıyor), kalan kusur: görüntü hiç kıpırdamıyor",
    "UYARI: yazılı kapak üretilemedi: OSError: x",
    "DİKKAT: yüz, hareket ve doku adımları bırakıldı, görüntü onlarsız yeniden büyütüldü (ESRGAN+RIFE 720p: görüntü 2 sn)",
    "1080x1920 60 fps 30.0 sn",
    "klip denetimi: 6 klibe bakıldı, 2 yeniden çizim, 5 sn",
  ]);
  assert.deepEqual(k, { gorunum: [], uzak: [5], fazla_kisi: [2], el: [5], donen: [1, 3], donuk: [4, 6] });
  assert.deepEqual(teknik, ["yazılı kapak üretilemedi", "yüz, hareket ve doku adımları bırakıldı, görüntü onlarsız yeniden büyütüldü"]);
  assert.deepEqual(nottanKusur(["parça 3/4 üretim sırasında yeniden çizildi (kişi işini bırakıp kameraya bakıyor), kameraya bakış azaldı, bitmedi, kalan kusur: kişi işini bırakıp kameraya bakıyor"]).k, { bakis: [3] });
  const eksik = nottanKusur(["DİKKAT: klip denetimi eksik kaldı: 3 klibin 3 tanesinde bakış çalışmadı, 0 yeniden çizim, 8 sn (RuntimeError: ModuleNotFoundError: No module named 'cv2')"]);
  assert.deepEqual([eksik.k, eksik.teknik], [{}, ["klip denetimi eksik kaldı"]]);
  assert.deepEqual(nottanKusur(undefined), { k: {}, teknik: [], kapanan: {}, karisik: {} });
});

test("video bitince kareler okunur, tek sessiz mesaj gelir, kareler saklanmaz; başka anahtarla gelen reddedilir", async () => {
  const b = kur({ groq: kusur([2, "soz_uyusmuyor", "çocuk <yok>"], [3, "el"], [9, "yazi"], [1, "uydurma"]) });
  assert.equal((await b.gonder({}, "yanlis")).status, 401);
  assert.equal(b.tg.length, 0);
  assert.equal((await b.gonder()).status, 200);
  assert.equal(b.tg.length, 1);
  const m = b.son();
  assert.equal(m.disable_notification, true);
  assert.match(m.text, /Fırtına &lt;Köprüsü&gt;\n\n• 2\. sahne: görüntü anlatılanı göstermiyor <i>\(çocuk &lt;yok&gt;\)<\/i>\n• 3\. sahne: el, kol ya da bacak bozuk olabilir$/);
  assert.equal(b.sorulan[0].messages[0].content.filter((x) => x.type === "image_url").length, 2);
  assert.match(b.sorulan[0].messages[0].content[0].text, /Scene 3: image 2, top row\. Turkish narration: "Taş düştü\."/);
  assert.ok(![...b.store.values()].some((v) => v.includes("QUJD")));
  await b.gonder(); // pod aynı videoyu yeniden yollarsa
  assert.equal(b.tg.length, 1);
  assert.equal(b.json("inceleme").videolar.length, 1);
});

test("Groq okuyamazsa Workers AI okur, günde en çok altı kez; ikisi de yoksa yalnız notlar yazılır", async () => {
  const b = kur({ groq: null, cf: JSON.stringify(kusur([1, "karanlik"])) });
  for (let i = 0; i < 8; i++) await b.gonder({ is: `v${i}` });
  assert.equal(b.cfSorulan.length, 6);
  assert.match(b.tg[0].text, /1\. sahne: sahne çok karanlık/);
  assert.match(b.son().text, /Üretim notlarında kusur yok[\s\S]*Kareler bu kez okunamadı/);
  const bozuk = kur({ groq: "kusur göremedim" });
  await bozuk.gonder({ notlar: ["denetçinin geçiremediği: 2. sahne kisi"] });
  assert.match(bozuk.son().text, /2\. sahne: fazladan kişi[\s\S]*okunamadı/);
  await bozuk.gonder({ is: "aksayan", notlar: ["DİKKAT: yüzler portresine döndürülemedi (bellek)"] });
  assert.match(bozuk.son().text, /üretimde aksayan bir şey var:\n🔧 yüzler portresine döndürülemedi\n/);
  assert.doesNotMatch(bozuk.son().text, /kusur yok/);
  // Ayraçtan önceki söz tek başına anlaşılmalı: "konuşma modeli", "büyütme denetimi" diye kesiliyordu
  await bozuk.gonder({ is: "yarim", notlar: ["UYARI: büyük konuşma modeli düştü (rc=1): bellek", "UYARI: 2 konuşan parçayı Kandinsky 6 çizdi, ses kişinin ama dudağı söze tam uymuyor", "DİKKAT: büyütme ince ayrıntıları değiştirmiş olabilir (büyütme denetimi, RIFE: ölçüm 1)", "klonladığın ses kullanılamadı (kayıt kısa), hikâyeyi hazır anlatıcı okudu"] });
  assert.match(bozuk.son().text, /🔧 büyük konuşma modeli düştü\n🔧 2 konuşan parçayı Kandinsky 6 çizdi, ses kişinin ama dudağı söze tam uymuyor\n🔧 büyütme ince ayrıntıları değiştirmiş olabilir\n🔧 klonladığın ses kullanılamadı, hikâyeyi hazır anlatıcı okudu\n/);
});

test("tek sahnelik kusur ders olmaz; iki videoda ya da iki sahnede görülen olur, modelin el ve yüz sözü hiç olmaz", async () => {
  const b = kur({ groq: kusur([2, "yazi"], [1, "el"], [2, "el"], [3, "yuz"]) });
  await b.gonder({ is: "v1" });
  assert.deepEqual(b.json("inceleme").dersler, {});
  assert.equal((await incelemeDersi(b.o)).metin, "");
  b.groq = kusur([1, "yazi"], [1, "el"]);
  await b.gonder({ is: "v2" });
  assert.deepEqual(Object.keys(b.json("inceleme").dersler), ["yazi"]);
  assert.ok(b.son().text.includes(`🧠 Tekrarladığı için sonraki videolarda: <i>${KUSURLAR.yazi.care[0]}</i>`));
  b.groq = kusur([1, "donuk"], [3, "donuk"]);
  await b.gonder({ is: "v3" });
  const d = await incelemeDersi(b.o);
  assert.deepEqual(d.kodlar, ["yazi.0", "donuk.0"]);
  assert.equal(d.metin, `${DERS_BASI}${KUSURLAR.yazi.care[0]} ${KUSURLAR.donuk.care[0]}\n`);
});

test("en çok üç ders ve altmış kelime girer", async () => {
  const uzun = Object.values(KUSURLAR).filter((x) => x.care).flatMap((x) => x.care).map((x) => x.split(/\s+/).length).sort((a, b) => b - a);
  assert.ok(uzun[0] + uzun[1] + uzun[2] + DERS_BASI.trim().split(/\s+/).length <= 60, uzun.slice(0, 3).join("+"));
  const dersler = Object.fromEntries(["yazi", "donuk", "esya", "karanlik"].map((k) => [k, { care: 0, ts: 1 }]));
  const v = (k) => ({ is: k, ts: 2, k: { [k]: [1] }, o: {}, d: [] });
  const b = kur({ kv: { inceleme: { videolar: [v("karanlik"), v("karanlik"), v("esya"), v("yazi")], dersler, tutan: {} } } });
  const { kodlar } = await incelemeDersi(b.o);
  assert.equal(kodlar.length, 3);
  assert.equal(kodlar[0], "karanlik.0"); // en sık görülen önce
});

test("çareler olumlu yazılır, bedenden el, kol, parmak diye söz etmez", () => {
  for (const x of Object.values(KUSURLAR).flatMap((k) => k.care || [])) assert.doesNotMatch(x, /(?:ma|me|mesin|masın)(?=[.,;]|$)|(?<!\p{L})(?:el|eli|eller|kol|kolu|parmak)(?!\p{L})|(?<!\p{L})(?:yok|hiç|değil)(?!\p{L})/u);
});

test("çare hikâyenin yerini, vaktini ve kişisini değiştirmez; çekme, itme, kucaklama yalnız insana yazılır", () => {
  assert.match(DERS_BASI, /^Konu ve hikâyedeki yer, vakit, kişi, eşya, olay aynen kalır;/);
  for (const x of Object.values(KUSURLAR).flatMap((k) => k.care || [])) {
    assert.doesNotMatch(x, /[Vv]akit|gündüz(?!se)|şafak|doğada|tenha|kalabalık|tek başına|geçsin: /, x);
    // Kuşa "çeksin" yazınca göğsünden insan kolu çıkıyor (28 Aralık, on karede on)
    for (const c of x.split(/[;:]/)) if (/çek(?:sin|mek)|it(?:sin|mek)|kaldır|kucakla|tırman|sürün/.test(c)) assert.match(c, /^\s*[İi]nsan/, x);
  }
});

test("pod yanıtı beklemeden kapanırsa da inceleme sürer ve kaydedilir", async () => {
  const b = kur({ groq: kusur([1, "yazi"]) });
  const taklit = globalThis.fetch;
  let suren, birak;
  const okundu = new Promise((r) => (birak = r));
  globalThis.fetch = async (url, ...x) => { if (String(url).includes("api.groq.com")) await okundu; return taklit(url, ...x); };
  const istek = new Request("https://w/kuyruk_api/done", { method: "POST", headers: { "x-mert-key": "K" }, body: JSON.stringify({ inceleme: VERI() }) });
  const yanit = worker.fetch(istek, b.env, { waitUntil: (x) => (suren = x) });
  while (!suren) await new Promise((r) => setImmediate(r));
  assert.equal(b.json("inceleme"), null); // model daha okuyor; Cloudflare bağlantı kopsa da bunu bekler
  birak();
  await suren;
  assert.deepEqual(b.json("inceleme").videolar[0].k, { yazi: [1] });
  await yanit;
});

test("işlenirken hata çıkarsa kareler hata defterine girmez", async () => {
  const b = kur({ groq: kusur([1, "yazi"]) });
  const istek = VERI({ resimler: ["A".repeat(900), "B".repeat(900)] });
  const o = { ...b.o, a: { ...b.o.a, tgCall: async () => { throw new TypeError("kod hatası"); } } };
  await assert.rejects(incelemeGeldi(o, istek), /kod hatası/);
  assert.match(b.sorulan[0].messages[0].content[1].image_url.url, /A{900}/); // model kareyi gördü
  assert.deepEqual(istek.resimler, []);
});

test("tutmayan ders öteki çareye geçer, o da tutmazsa bırakılır; tutan ders kalkar ve sonra oradan başlar", () => {
  let saat = 100;
  const kayit = { videolar: [], dersler: {}, tutan: {} };
  const video = (k, d = []) => { kayit.videolar.unshift({ is: String(++saat), ts: saat, k, o: {}, d }); return dersleriYenile(kayit, ++saat); };
  video({ esya: [1] });
  assert.deepEqual(video({ esya: [2] }).yeni, ["esya"]);
  video({ esya: [2] }); // ders yazılmadan önceki senaryo: sayılmaz
  video({ esya: [2] }, ["esya.0"]);
  video({}, ["esya.0"]);
  assert.deepEqual(video({ esya: [3] }, ["esya.0"]).degisen, ["esya"]);
  assert.equal(kayit.dersler.esya.care, 1);
  for (let i = 0; i < 4; i++) video({}, ["esya.1"]);
  assert.deepEqual(video({}, ["esya.1"]).kalkan, ["esya"]);
  assert.deepEqual([kayit.dersler, kayit.tutan], [{}, { esya: 1 }]);
  video({ esya: [1] });
  video({ esya: [1] });
  assert.equal(kayit.dersler.esya.care, 1); // tutan çareyle başlar
  for (let i = 0; i < 3; i++) video({ esya: [1] }, ["esya.1"]);
  assert.equal(kayit.dersler.esya.care, 0);
  let son;
  for (let i = 0; i < 3; i++) son = video({ esya: [1] }, ["esya.0"]);
  assert.deepEqual([son.birakilan, kayit.dersler], [["esya"], {}]);
  assert.deepEqual(video({ esya: [1] }).yeni, []); // hemen yeniden denenmez
  assert.deepEqual(video({ esya: [1] }).yeni, ["esya"]);
});

test("ekran kapatılıp açılır; öğrenme kapalıyken istek değişmez, mesaj kapalıyken yalnız kayıt tutulur", async () => {
  const b = kur({ groq: kusur([1, "yazi"], [2, "yazi"]) });
  await b.dokun("/inceleme");
  assert.match(b.son().text, /Henüz incelenen video yok/);
  await b.gonder({ is: "v1" });
  await b.dokun("/inceleme");
  assert.match(b.son().text, /1, 2\. sahne: karede bozuk yazı var[\s\S]*Şu an uyguladığım dersler/);
  await b.dokun("/inceleme ogren");
  assert.match(b.son().text, /tarifini değiştirmem/);
  assert.deepEqual(await incelemeDersi(b.o), { metin: "", kodlar: [] });
  await b.dokun("/inceleme ogren");
  assert.equal((await incelemeDersi(b.o)).kodlar.length, 1);
  await b.dokun("/inceleme sifirla");
  assert.deepEqual(b.json("inceleme").dersler, {});
  await b.dokun("/inceleme haber");
  const once = b.tg.length;
  await b.gonder({ is: "v2" });
  assert.equal(b.tg.length, once);
  assert.equal(b.json("inceleme").videolar.length, 2);
});

test("bozuk gelen inceleme üretim bildirimini etkilemez", async () => {
  const b = kur({ groq: null });
  await incelemeGeldi(b.o, { is: "x", baslik: null });
  assert.equal(JSON.parse(b.store.get("inceleme")).videolar[0].n, 0);
});

test("kalite notu: temiz video tam, bozuk yüz ve kayan kahraman düşük alır; karesi okunamayan video not almaz", async () => {
  const v = (k = {}, ek = {}) => ({ is: "a", b: "Film", ts: 1, n: 6, k, o: {}, d: [], ...ek });
  assert.equal(kaliteNotu(v()), 100);
  assert.equal(kaliteNotu(v({}, { kor: true })), null);
  assert.ok(kaliteNotu(v({ yazi: [2] })) >= 90 && kaliteNotu(v({ yuz: [1, 2, 3], gorunum: [4, 5], el: [2] })) < 60);
  assert.ok(kaliteNotu(v({ el: [1, 2, 3] })) < kaliteNotu(v({ el: [1] })) && kaliteNotu(v({}, { o: { el: [1] } })) > kaliteNotu(v({ el: [1] })), "çok sahnedeki daha ağır, yalnız olası olan daha hafif");
  assert.equal(kaliteNotu(v(Object.fromEntries(Object.keys(KUSURLAR).map((k) => [k, [1, 2, 3, 4]])))), 5);
});

test("not incelemede, ekranda ortalamasıyla ve videonun kartında görünür; zayıf video yeniden üretilebilir", async () => {
  const b = kur({ kv: { uretim_gecmis: [{ id: "a1", baslik: "Fırtına", ts: 1, durum: "yayinda" }, { id: "eski", baslik: "Eski", ts: 1, durum: "yayinda" }] } });
  await b.gonder({ is: "iyi" });
  assert.match(b.son().text, /VİDEO İNCELEMESİ<\/b> {2}• {2}🟢 100\/100/);
  assert.ok(!JSON.stringify(b.son().reply_markup).includes("/tekrar"));
  b.groq = kusur([1, "gorunum"], [2, "gorunum"], [3, "gorunum"], [1, "fazla_kisi"], [2, "karanlik"]);
  await b.gonder({ notlar: ["denetçinin geçiremediği: 2. sahne el"] });
  assert.match(b.son().text, /🔴 \d\d\/100/);
  assert.ok(JSON.stringify(b.son().reply_markup).includes("+/tekrar a1"));
  await b.dokun("/kayit a1");
  assert.match(b.son().text, /Kalite notu 🔴 \d\d\/100/);
  await b.dokun("/kayit eski");
  assert.doesNotMatch(b.son().text, /Kalite notu/);
  b.groq = { kusurlar: [] };
  for (let i = 0; i < 9; i++) await b.gonder({ is: `v${i}` });
  await b.dokun("/inceleme");
  assert.match(b.son().text, /Son 5 videonun ortalaması <b>100<\/b>, önceki 5 videonun 8\d/);
});
