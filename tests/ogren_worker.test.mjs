// Asistan sohbetten öğrenir: takıldığı söz ve Mert'in düzelttiği söz saklanır, iş olunca ders olur, sözün kendisi bottan çıkmaz.
import "./ozelliksiz.mjs";
import assert from "node:assert/strict";
import { createHash, createHmac } from "node:crypto";
import { test } from "node:test";
import { BILGI, bilgiAdi } from "../video/telegram/bilgi_defteri.js";
import { GIZLI_KAYIT } from "../video/telegram/kaset.js";
import { ALISTIRMA_ISI, dersMetni, duzeltiyor, ogren, ogrendigi, takilmaSayisi } from "../video/telegram/ogren.js";
import { nesneTaklit } from "./nesne_taklit.mjs";
import { dogruMu, GOREVLER } from "../tools/onarim/alistirma.mjs";

const { default: worker, OrtakDeger } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const yap = (...islemler) => ({ tool_calls: [{ id: "c1", type: "function", function: { name: "yap", arguments: JSON.stringify({ islemler }) } }] });

function kur(yanitlar) {
  const store = new Map(), giden = [], sorulan = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", GROQ_API_KEY: "G", ONARIM_OZET: createHash("sha256").update("gizli").digest("hex"),
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) },
  };
  globalThis.fetch = async (url, init = {}) => {
    const govde = typeof init.body === "string" ? JSON.parse(init.body) : null;
    if (String(url).includes("api.telegram.org")) return giden.push(govde), Response.json({ ok: true, result: { message_id: 900 } });
    if (!String(url).includes("groq.com")) return Response.json({});
    if (!govde.messages[0].content.startsWith("Sen Mert'in Telegram botundaki")) return Response.json({ error: { message: "yok" } });
    sorulan.push(govde);
    const y = yanitlar.shift();
    return Response.json(y ? { choices: [{ message: typeof y === "string" ? { content: y } : y }] } : { error: { message: "rate limit" } });
  };
  const gonder = async (u) => {
    let p;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(u) }), env, { waitUntil: (x) => (p = x) });
    await p;
  };
  return {
    env, store, giden, sorulan,
    yaz: (text) => gonder({ message: { text, from: { id: 42 }, chat: { id: 42 } } }),
    dokun: (data) => gonder({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    ders: () => JSON.parse(store.get("asistan_ders") || '{"takilan":[],"dersler":[]}'),
    yonerge: () => sorulan.at(-1).messages.slice(0, 2).map((m) => m.content).join("\n"),
  };
}

test("takıldığı söz başka türlü söylenip iş olunca ders olur, benzeri gelince yönergeye girer; Mert dersi siler", async () => {
  const b = kur([
    "Bunu yapamam, böyle bir özellik yok.", "Bunu yapamam, böyle bir özellik yok.",
    yap({ is: "ekran", deger: "bakiye" }),
    yap({ is: "ekran", deger: "bakiye" }),
    "Bugün hava güzel.",
  ]);
  await b.yaz("cüzdanda ne kaldı bi zahmet söylesene kanka");
  assert.deepEqual(b.ders().takilan.map((x) => x.neden), ["yapamam"]);
  assert.equal(b.ders().dersler.length, 0);
  await b.yaz("kanka cüzdanda derken bakiyemi soruyorum onu aç");
  const [ders] = b.ders().dersler;
  assert.deepEqual([ders.soz, ders.isler[0].is], ["cüzdanda ne kaldı bi zahmet söylesene kanka", "ekran"]);
  assert.ok(!b.sorulan[0].messages[1].content.includes("ÖĞRENDİKLERİN"));
  await b.yaz("cüzdanda ne kaldı söylesene");
  assert.match(b.yonerge(), /ÖĞRENDİKLERİN[^]*"cüzdanda ne kaldı bi zahmet söylesene kanka" = "kanka cüzdanda derken/);
  await b.yaz("bana bi fıkra anlat hadi sen");
  assert.ok(!b.yonerge().includes("ÖĞRENDİKLERİN"), "ilgisiz söze ders karışmaz");

  await b.dokun("/onarim ders");
  const ekran = b.giden.findLast((m) => m.text?.includes("SOHBETTE ÖĞRENDİKLERİM"));
  assert.match(ekran.text, /“cüzdanda ne kaldı bi zahmet söylesene kanka” deyince/);
  await b.dokun(ekran.reply_markup.inline_keyboard[0][0].callback_data);
  assert.equal(b.ders().dersler.length, 0);
});

test("Mert 'öyle değil' deyip düzeltince önceki sözü ders olur; düzgün giden sohbette kayıt tutulmaz", async () => {
  const b = kur(["Merhaba, buradayım.", yap({ is: "ekran", deger: "bakiye" }), yap({ is: "ekran", deger: "istatistik" })]);
  await b.yaz("selam kanka nasılsın bugün iyi misin");
  assert.ok(!b.store.has("asistan_ders"));
  await b.yaz("bana durumu bi göstersene hadi ya");
  assert.ok(!b.store.has("asistan_ders"), "iş oldu, düzeltilmedi");
  await b.yaz("yok öyle değil izlenmeleri göster dedim sana");
  const { takilan, dersler } = b.ders();
  assert.deepEqual(takilan.map((x) => x.neden), ["duzeltti"]);
  assert.deepEqual([dersler[0].soz, dersler[0].dogru], ["bana durumu bi göstersene hadi ya", "yok öyle değil izlenmeleri göster dedim sana"]);
});

test("ilgisiz ikinci söz ders doğurmaz; dolgu sözler benzerlik sayılmaz", async () => {
  const b = kur(["Bunu yapamam, böyle bir özellik yok.", "Bunu yapamam, böyle bir özellik yok.", yap({ is: "ekran", deger: "bakiye" })]);
  await b.yaz("kanka kadının sesini hemen değiştir de göster bana");
  await b.yaz("kanka hemen bakiyemi göster bana bugün");
  assert.deepEqual([b.ders().takilan.length, b.ders().dersler.length], [1, 0]);
});

test("ders ortak kayıttan okunur: eski KV kopyası dersi kaybettirmez, unutulanı geri getirmez", async () => {
  const b = kur(["Bunu yapamam, böyle bir özellik yok.", "Bunu yapamam, böyle bir özellik yok.", yap({ is: "ekran", deger: "bakiye" }), "Bugün hava güzel."]);
  b.env.ORTAK = nesneTaklit(OrtakDeger, b.env);
  const eski = b.env.CHAT_MEMORY.get;
  b.env.CHAT_MEMORY.get = async (k, o) => (k === "asistan_ders" ? null : eski(k, o)); // KV hâlâ ilk hâlini okuyor
  await b.yaz("cüzdanda ne kaldı bi zahmet söylesene kanka");
  await b.yaz("kanka cüzdanda kalan bakiyemi aç bakayım");
  assert.equal(b.ders().dersler.length, 1);
  const durum = await (await worker.fetch(new Request("https://w/onarim/durum", { headers: { "x-onarim": "gizli" } }), b.env, {})).json();
  assert.deepEqual([durum.rapor.sohbet.takildi, durum.rapor.sohbet.ders], [1, 1]);
  await b.dokun(`/onarim unut ${b.ders().dersler[0].ts}`);
  await b.yaz("cüzdanda ne kaldı söylesene");
  assert.ok(b.ders().dersler.length === 0 && !b.yonerge().includes("ÖĞRENDİKLERİN"));
});

test("ders ekranında en çok 8 düğme olur", async () => {
  const b = kur([]);
  b.store.set("asistan_ders", JSON.stringify({ takilan: [], dersler: Array.from({ length: 9 }, (_, i) => ({ ts: i + 1, soz: `söz ${i}`, dogru: `doğru ${i}`, isler: [] })) }));
  await b.dokun("/onarim ders");
  const tuslar = b.giden.findLast((m) => m.text?.includes("SOHBETTE ÖĞRENDİKLERİM")).reply_markup.inline_keyboard.flat();
  assert.equal(tuslar.length, 8);
  assert.equal(tuslar[0].callback_data, "/onarim unut 9");
});

test("dilekler ve dersler birlikteyken de en çok 8 düğme olur, sığmayanların sayısı yazılır", async () => {
  const dersler = Array.from({ length: 9 }, (_, i) => ({ ts: i + 1, soz: `söz ${i}`, dogru: `doğru ${i}`, isler: [] })), konu = Array.from({ length: 12 }, (_, i) => `muvaffakiyetsizleştiricileştirilmiş kahramanlaştırılamayanlar${i}`);
  for (const [dilek, n, tus, yazi] of [[{ demez: ["abi", "kanka"], emoji: false }, 9, 8, /Daha eski 6 ders/], [{ konu, boy: "kisa" }, 9, 8, /8 dileğin daha var[^]*Daha eski 8 ders/], [{ konu }, 0, 8, /6 dileğin daha var/], [{ emoji: false }, 1, 4, /Sohbette emoji kullanmam/]]) {
    const b = kur([]);
    b.store.set("asistan_ders", JSON.stringify({ takilan: [], dersler: dersler.slice(0, n), dilek }));
    await b.dokun("/onarim ders");
    const m = b.giden.findLast((x) => x.text?.includes("SOHBETTE ÖĞRENDİKLERİM")), tuslar = m.reply_markup.inline_keyboard.flat();
    assert.equal(tuslar.length, tus);
    assert.match(m.text, yazi);
    for (const t of tuslar) assert.ok(Buffer.byteLength(t.callback_data) <= 64, t.callback_data);
  }
});

test("düzeltme sözleri tanınır, sıradan istek düzeltme sayılmaz", () => {
  for (const x of ["öyle değil", "Yok ya öyle değil, kuyruğu aç", "yanlış anladın", "hayır, onu demedim", "anlamadın beni", "onu değil öbürünü"]) assert.ok(duzeltiyor(x), x);
  for (const x of ["kuyrukta süre yanlış yazıyo", "video güzel değil mi", "yeni video yap", "sesi değiştir"]) assert.ok(!duzeltiyor(x), x);
});

test("öğrenilen söz bottan çıkmaz: hata kaydına girmez, onarıcıya yalnız sayısı gider", async () => {
  const gizli = "cüzdanımdaki gizli söz";
  const b = kur([]);
  b.store.set("asistan_ders", JSON.stringify({ takilan: [{ ts: Date.now(), soz: gizli, neden: "yapamam" }, { ts: Date.now() - 2 * 86400000, soz: gizli, neden: "bos" }], dersler: [{ ts: 1, soz: gizli, dogru: gizli, isler: [] }] }));
  assert.ok(GIZLI_KAYIT.test("asistan_ders"));
  const yanit = await (await worker.fetch(new Request("https://w/onarim/durum", { headers: { "x-onarim": "gizli" } }), b.env, {})).text();
  assert.ok(!yanit.includes("cüzdan"), yanit);
  const { rapor, raporYazisi } = JSON.parse(yanit);
  assert.deepEqual(rapor.sohbet, { takildi: 2, nedenler: { yapamam: 1, bos: 1 }, ders: 1 });
  assert.match(raporYazisi.join("\n"), /Sohbet: 2 kez takıldım, 1 söz öğrendim/);
  assert.deepEqual(takilmaSayisi({ takilan: [], dersler: [] }), { takildi: 0, nedenler: {}, ders: 0 });
});

test("kişisel bilgi ve uzun rakam ders olarak saklanmaz", async () => {
  const b = kur(["Bunu yapamam, böyle bir özellik yok.", "Bunu yapamam, böyle bir özellik yok."]);
  await b.yaz("ali@ornek.com adresine 05321234567 numarasından haber sal");
  assert.ok(!/ali@|0532/.test(b.store.get("asistan_ders")), b.store.get("asistan_ders"));
  assert.equal(dersMetni({ dersler: [] }, "kuyruk"), "");
});

test("alıştırma görevleri botta gerçekten var, hiçbiri para harcatmaz, silmez, yayınlamaz", async () => {
  for (const [is, deger] of GOREVLER) {
    assert.ok(ALISTIRMA_ISI.has(is), is);
    if (!["ekran", "bagla"].includes(is)) continue;
    const b = kur([yap({ is, deger })]);
    await b.yaz("kanka şurayı bi hallet hele görelim");
    assert.ok(b.giden.length && !b.giden.some((m) => /Ekranlar:|Dokunmadan yapmam/.test(m.text || "")), `${is} ${deger}: ${b.giden.at(-1)?.text}`);
  }
  assert.ok(dogruMu([{ function: { name: "ekran", arguments: '{"deger":"bakiye"}' } }], GOREVLER[0]) && !dogruMu([], GOREVLER[0]));
  assert.ok(!dogruMu([{ function: { name: "yap", arguments: '{"islemler":[{"is":"ekran","deger":"bakiye"},{"is":"hepsini_kapat"}]}' } }], GOREVLER[0]), "yanına başka iş ekleyen geçmez");
});

test("alıştırmada öğrenilen ders bota yazılır; tehlikeli iş ders olmaz, Mert'in dersi önce gelir", async () => {
  const b = kur(["Merhaba."]);
  const yolla = (govde, anahtar = "gizli") => worker.fetch(new Request("https://w/onarim/ders", { method: "POST", headers: { "x-onarim": anahtar }, body: JSON.stringify(govde) }), b.env, {});
  assert.equal((await yolla({}, "yanlis")).status, 401);
  await yolla({ n: 3, dogru: 1, dersler: [
    { soz: "kasayı göstersene ne kalmış", dogru: "bakiye ekranını açmak", isler: [{ is: "ekran", deger: "bakiye", id: "x" }] },
    { soz: "hepsini uçur gitsin", dogru: "podları kapatmak", isler: [{ is: "hepsini_kapat" }] },
  ] });
  assert.deepEqual(b.ders().dersler.map(({ ts, ...x }) => x), [{ soz: "kasayı göstersene ne kalmış", dogru: "bakiye ekranını açmak", isler: [{ is: "ekran", deger: "bakiye" }], kendi: true }]);
  const durum = await (await worker.fetch(new Request("https://w/onarim/durum", { headers: { "x-onarim": "gizli" } }), b.env, {})).json();
  assert.deepEqual([durum.rapor.alistirma.soz, durum.rapor.alistirma.dogru, durum.rapor.alistirma.ogrendi], [3, 1, 1]);
  assert.ok(Date.now() - durum.rapor.alistirma.son < 60000);
  const soz = "kasayı göstersene ne kalmış";
  assert.ok(dersMetni({ dersler: [{ soz, dogru: "kendi", isler: [], kendi: true }, { soz, dogru: "Mert", isler: [] }] }, soz).indexOf('"Mert"') < dersMetni({ dersler: [{ soz, dogru: "kendi", isler: [], kendi: true }, { soz, dogru: "Mert", isler: [] }] }, soz).indexOf('"kendi"'));
});

test("yarıda kalan alıştırma sırasını yakmaz: hak yenilenince yeniden yapılır, daha geç de kalmaz", async (t) => {
  const { alistirmaYaz } = await import("../video/telegram/ogren.js"), YARIM_GUN = 43200000;
  const sonra = async (saat, yarim) => {
    const b = kur([]), simdi = Date.parse(`2027-01-05T${saat}:00Z`);
    t.mock.timers.enable({ apis: ["Date"], now: simdi });
    await alistirmaYaz(b.env, { yarim });
    t.mock.timers.reset();
    return new Date(JSON.parse(b.store.get("asistan_alistirma")).son + YARIM_GUN).toISOString().slice(5, 16);
  };
  assert.deepEqual([await sonra("18:46", true), await sonra("06:46", true), await sonra("18:46", undefined)], ["01-06T00:00", "01-05T18:46", "01-06T06:46"]);
});

test("alıştırmada öğrenilen soruluş bota yazılır: aynı soru gelince bilgisi yönergeye girer, ekranda görünür", async () => {
  const b = kur(["Sebebi disk kirası.", "Sebebi disk kirası."]), soz = "makine uyurken cüzdandan ne eksiliyo", bilgi = bilgiAdi(BILGI.find(([, x]) => x.includes("disk"))[0]);
  const yolla = (govde) => worker.fetch(new Request("https://w/onarim/ders", { method: "POST", headers: { "x-onarim": "gizli" }, body: JSON.stringify(govde) }), b.env, {});
  await b.yaz(soz);
  assert.ok(!JSON.stringify(b.sorulan.at(-1)).includes("Bot notu"));
  await yolla({ n: 2, dogru: 1, bilgiler: [{ soz, bilgi }, { soz: "", bilgi }, { soz: "x", bilgi: "" }] });
  await yolla({ n: 1, bilgiler: [{ soz, bilgi }] });
  assert.deepEqual(b.ders().bilgiler.map(({ ts, ...x }) => x), [{ soz, bilgi }], "ikinci kez yazılmaz");
  await b.yaz(soz);
  assert.ok(JSON.stringify(b.sorulan.at(-1)).includes("Bot notu"));
  await b.yaz("/onarim ders");
  assert.match(b.giden.at(-1).text, /1 yeni soru biçimi/);
});

test("kendi raporu: yapamadığını da yazar, video başlığı ve söz girmez; /onarim ekranında görünür", async () => {
  const b = kur([]), ts = Date.now();
  b.store.set("hata_defteri", JSON.stringify([{ imza: "a", ad: "istek", yer: "gizli yer", durum: "onarildi", degisti: ts }, { imza: "b", ad: "TypeError", yer: "x", durum: "birakildi", degisti: ts }, { imza: "c", ad: "istek", yer: "y", durum: "onarildi", degisti: ts - 9 * 86400000 }]));
  b.store.set("inceleme", JSON.stringify({ videolar: [{ is: "g1", b: "Gizli Başlık", ts, n: 2, k: { fazla_kisi: [1] }, o: {}, d: [] }, { is: "g2", b: "Gizli Başlık", ts, n: 2, k: {}, o: {}, d: [] }], dersler: { fazla_kisi: { care: 0, ts } }, tutan: {} }));
  const { raporYazisi } = await (await worker.fetch(new Request("https://w/onarim/durum", { headers: { "x-onarim": "gizli" } }), b.env, {})).json();
  assert.deepEqual(raporYazisi, [
    "🔧 Kodum: 1 işi bitirdim, 1 işi yapamadım.",
    "🎬 Videolar: 2 videoya baktım, 1 tanesinde kusur gördüm. En çok: fazladan kişi ya da ikinci bir kahraman var (1). Şu an 1 ders uyguluyorum.",
    "💬 Sohbet: hiç takılmadım, 0 söz öğrendim.",
  ]);
  await b.dokun("/onarim");
  assert.match(b.giden.findLast((m) => m.text?.includes("KENDİNİ ONARMA VE")).text, /Son 7 günde kendi başıma<\/b>\n🔧 Kodum: 1 işi bitirdim/);
});

test("uzun ve tekrarlı söz saklanırken botu kilitlemez, e-posta yine kapanır", async () => {
  const kayit = [], o = { env: { CHAT_MEMORY: { put: async (k, v) => void kayit.push(v) } }, a: { kvGet: async () => null } };
  const basla = performance.now();
  for (const metin of ["@a".repeat(2000), "ali@ornek.com yaz"]) await ogren(o, { metin, neden: "hata" });
  assert.ok(performance.now() - basla < 1000);
  assert.equal(JSON.parse(kayit[1]).takilan[0].soz, "… yaz");
});

test("iki kez aynı anlaşılan söz üçüncüde yapay zekâya sorulmadan ekranı açar; 'öyle değil' deyince unutulur", async () => {
  const b = kur([yap({ is: "ekran", deger: "karne" }), yap({ is: "ekran", deger: "karne" }), "Peki, hangisini istiyorsun", yap({ is: "ekran", deger: "karne" })]);
  const SOZ = "kanalın röntgenini çek bakayım";
  await b.yaz(SOZ);
  await b.yaz(SOZ);
  assert.equal(b.sorulan.length, 2);
  assert.equal(b.ders().bilinen[0].n, 2);
  const once = b.giden.length;
  await b.yaz(SOZ);
  assert.equal(b.sorulan.length, 2, "üçüncüde yapay zekâya sorulmaz");
  assert.ok(b.giden.slice(once).some((m) => /KARNE/.test(m.text || "")), "ekran açılır");
  await b.dokun("/onarim ders");
  assert.match(b.giden.findLast((m) => m.text?.includes("SOHBETTE ÖĞRENDİKLERİM")).text, /Yapay zekâya sormadan açtıklarım: “kanalın röntgenini çek bakayım”/);
  await b.yaz("öyle değil");
  assert.equal((b.ders().bilinen || []).length, 0);
  const soru = b.sorulan.length;
  await b.yaz(SOZ);
  assert.equal(b.sorulan.length, soru + 1, "yanlış çıkan söz yeniden yapay zekâya sorulur");
  assert.equal((b.ders().bilinen || []).length, 0, "düzeltilen söz aynı yanlışla yeniden ezberlenmez");
});

test("yalnız tek başına anlaşılan ve ekran açan söz ezberlenir", async () => {
  let kayit = null;
  const o = { a: { kvGet: async () => kayit }, env: { CHAT_MEMORY: { put: async (_, v) => void (kayit = JSON.parse(v)) } } };
  const gor = async (metin, is, ek = {}) => { for (let i = 0; i < 2; i++) await ogren(o, { metin, isler: [is], tek: true, ...ek }); return kayit && ogrendigi({ dersler: [], ...kayit }, metin); };
  const KARNE = { is: "ekran", deger: "karne" };
  assert.deepEqual(await gor("kanalın röntgenini çek", KARNE), { isler: [KARNE] });
  assert.deepEqual(ogrendigi(kayit, "Kanalın röntgenini çek!"), { isler: [KARNE] }, "büyük harf ve işaret sayılmaz");
  assert.equal(ogrendigi(kayit, "kanalın röntgenini çek de bi bakalım"), null, "benzeri değil kendisi");
  for (const soz of ["onu aç", "öbürünü göster", "evet", "ikincisini göster", "o ekranı aç", "sonuncuyu aç", "aynısını göster"]) assert.equal(await gor(soz, KARNE), null, soz);
  for (const is of [{ is: "gizle" }, { is: "pod_kapat" }, { is: "yayinla" }, { is: "ayar", alan: "muzik", deger: "yok" }]) assert.equal(await gor("şalteri indir", is), null, is.is);
  assert.equal(await gor("röntgen zamanı", KARNE, { tek: false }), null, "video konuşulurken söylenen söz ezberlenmez");
  await ogren(o, { metin: "kanalın röntgenini çek", isler: [{ is: "ekran", deger: "istatistik" }], tek: true });
  assert.equal(ogrendigi(kayit, "kanalın röntgenini çek"), null, "bu kez başka anlaşıldıysa saymaya baştan başlar");
  const ders = { soz: "kanalın röntgenini çek", dogru: "haftalık karneyi aç", isler: [KARNE] };
  assert.deepEqual(ogrendigi({ dersler: [ders] }, "kanalın röntgenini çek"), { isler: [KARNE] }, "Mert'in öğrettiği söz ilk seferde");
  assert.equal(ogrendigi({ dersler: [{ ...ders, isler: [{ is: "yayinla" }] }] }, "kanalın röntgenini çek"), null);
  assert.equal(ogrendigi({ dersler: [{ ...ders, kendi: true }] }, "kanalın röntgenini çek"), null, "alıştırmada uydurduğu söz yapay zekâya ipucu kalır");
});
