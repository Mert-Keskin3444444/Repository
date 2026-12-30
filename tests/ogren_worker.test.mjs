// Asistan sohbetten öğrenir: takıldığı söz ve Mert'in düzelttiği söz saklanır, iş olunca ders olur, sözün kendisi bottan çıkmaz.
import "./ozelliksiz.mjs";
import assert from "node:assert/strict";
import { createHash, createHmac } from "node:crypto";
import { test } from "node:test";
import { GIZLI_KAYIT } from "../video/telegram/kaset.js";
import { dersMetni, duzeltiyor, takilmaSayisi } from "../video/telegram/ogren.js";
import { nesneTaklit } from "./nesne_taklit.mjs";
import { dosyalariOku } from "../tools/onarim/is.mjs";
import { konusmaKusuru, konusmaOku, sohbetEt } from "../tools/onarim/sohbet.mjs";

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
    yonerge: () => sorulan.at(-1).messages[0].content,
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
  assert.ok(!b.sorulan[0].messages[0].content.includes("ÖĞRENDİKLERİN"));
  await b.yaz("cüzdanda ne kaldı söylesene");
  assert.match(b.yonerge(), /MERT'İN SÖZLERİNDEN ÖĞRENDİKLERİN[^]*"cüzdanda ne kaldı bi zahmet söylesene kanka" = "kanka cüzdanda derken/);
  await b.yaz("bugün nasılsın iyi misin sen");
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
  assert.deepEqual([durum.sohbet.takildi, durum.sohbet.ders], [1, 1]);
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
  assert.deepEqual(JSON.parse(yanit).sohbet, { takildi: 1, nedenler: { yapamam: 1 }, ders: 1 });
  assert.deepEqual(takilmaSayisi({ takilan: [], dersler: [] }), { takildi: 0, nedenler: {}, ders: 0 });
});

test("kişisel bilgi ve uzun rakam ders olarak saklanmaz", async () => {
  const b = kur(["Bunu yapamam, böyle bir özellik yok.", "Bunu yapamam, böyle bir özellik yok."]);
  await b.yaz("ali@ornek.com adresine 05321234567 numarasından haber sal");
  assert.ok(!/ali@|0532/.test(b.store.get("asistan_ders")), b.store.get("asistan_ders"));
  assert.equal(dersMetni({ dersler: [] }, "kuyruk"), "");
});

test("sohbet ölçümü: soru kafesin dışında yanıtlanır, bot işi yapar; uzun ve teknik söz kusur sayılır", async () => {
  const dosyalar = dosyalariOku(new URL("../video/telegram", import.meta.url).pathname);
  const yanit = [{ metin: "", cagri: [{ id: "1", type: "function", function: { name: "yap", arguments: JSON.stringify({ islemler: [{ is: "ekran", deger: "kuyruk" }] }) } }] }];
  const [s] = await sohbetEt(dosyalar, ["sırada ne varmış bi baksana kanka"], async (m, araclar) => (assert.ok(m[0].content.length > 1000 && araclar.length), yanit.shift() || { hata: "bitti" }));
  assert.deepEqual([s.kusur, s.isler.length], ["", 1]);
  assert.match(s.yanit, /Başlık a1/);
  assert.equal(konusmaKusuru("Bakiyende 10 dolar var."), "");
  assert.match(konusmaKusuru("Bir. İki. Üç. Dört. Beş. Altı tane."), /uzun|yanıt/);
  assert.match(konusmaKusuru("Bunun için /kuyruk yaz."), /komut/);
});

test("botla kendi sistemimizden konuşulur: aynı sohbette önceki mesajları ve öğrendiğini hatırlar, düğmesine basılır", async () => {
  assert.deepEqual(konusmaOku("yaz: selam, nasılsın | kuyruğu aç"), ["selam, nasılsın", "kuyruğu aç"]);
  assert.equal(konusmaOku("kucuk,sohbet"), null);
  const dosyalar = dosyalariOku(new URL("../video/telegram", import.meta.url).pathname);
  const cagri = (v) => ({ metin: "", cagri: [{ id: "1", type: "function", function: { name: "yap", arguments: JSON.stringify({ islemler: [v] }) } }] });
  const yanit = [{ metin: "Bunu yapamam, böyle bir özellik yok." }, { metin: "Bunu yapamam, böyle bir özellik yok." }, cagri({ is: "kuyruk_temizle" }), { metin: "Tamam." }];
  const sorulan = [];
  const s = await sohbetEt(dosyalar, ["bekleyenlerin hepsini uçursana be kanka", "bekleyenlerin hepsini sil kanka", "Vazgeç", "bekleyenlerin hepsini uçursana"], async (m) => (sorulan.push(m), yanit.shift() || { hata: "bitti" }));
  assert.match(s[1].yanit, /Dokunmadan yapmam/);
  assert.ok(s[1].tuslar.some((t) => t.yazi === "Vazgeç") && !s[2].kusur && s[2].isler.length === 0, JSON.stringify(s[2]).slice(0, 300));
  assert.match(sorulan[2].map((m) => m.content).join("\n"), /uçursana be kanka/, "önceki mesajı hatırlar");
  assert.match(sorulan[3][0].content, /ÖĞRENDİKLERİN[^]*uçursana be kanka/, "öğrendiğini hatırlar");
});
