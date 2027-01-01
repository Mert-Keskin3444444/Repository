// Hata defteri: kod hatası okunan kayıtlarla birlikte saklanır, Mert yanıtsız kalmaz, defter bozulsa da bot çalışır.
import "./ozelliksiz.mjs";
import assert from "node:assert/strict";
import { createHash, createHmac } from "node:crypto";
import { test } from "node:test";
import { kaydet, kodHatasi } from "../video/telegram/kaset.js";
import { GELISTIR_ISTEMI } from "../video/telegram/onarim.js";

const { default: worker } = await import("../video/telegram/cloudflare_worker.js");
const ANAHTAR = "gizli";
const BOT = "123456:TELEGRAM-ANAHTARI";
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", BOT).update("mert-engine-webhook-v1").digest("hex") };
const SAAT = 3600000;

/** dis(url, govde): dış yanıt; Telegram için { ok: false, ... } döndürürse mesaj reddedilir. */
function kur(kv = {}, dis = () => null) {
  const store = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const tg = [], yazilan = [];
  const env = {
    TELEGRAM_BOT_TOKEN: BOT, TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "RUNPOD-ANAHTARI", GROQ_API_KEY: "GROQ-ANAHTARI", SURUM: "s1",
    ONARIM_OZET: createHash("sha256").update(ANAHTAR).digest("hex"),
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => { yazilan.push(k); store.set(k, v); },
      delete: async (k) => void store.delete(k),
    },
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    const govde = typeof init.body === "string" ? JSON.parse(init.body) : null;
    const ozel = dis(url, govde);
    if (url.includes("api.telegram.org")) {
      tg.push({ metod: url.split("/").pop(), ...govde });
      return Response.json(ozel || { ok: true, result: { message_id: 900 } });
    }
    return ozel instanceof Response ? ozel : Response.json(ozel || {});
  };
  const gonder = async (update) => {
    let is;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(update) }), env, { waitUntil: (p) => (is = p) });
    await is;
  };
  const kisi = { from: { id: 42 }, chat: { id: 42 } };
  return {
    env, store, tg, yazilan,
    dokun: (data) => gonder({ callback_query: { id: "1", data, from: kisi.from, message: { message_id: 7, chat: kisi.chat } } }),
    yaz: (text, reply_to_message) => gonder({ message: { text, ...kisi, reply_to_message } }),
    uc: (yol, govde) => worker.fetch(new Request("https://w/onarim/" + yol, { method: govde ? "POST" : "GET", headers: { "x-onarim": ANAHTAR }, body: govde && JSON.stringify(govde) }), env, {}),
    son: () => tg.filter((m) => m.text).at(-1),
    defter: () => JSON.parse(store.get("hata_defteri") || "[]"),
    kaset: (i = 0) => store.get(`hata_kaset:${JSON.parse(store.get("hata_defteri"))[i].imza}`),
  };
}
const calisan = { onarim_nabiz: String(Date.now()) };
const bozuk = { uret_kuyruk: [null] }; // kuyruk ekranı bu kayıtla TypeError verir

test("kod hatası defterde, okunan kayıtlar ve basılan düğme kasette durur", async () => {
  const b = kur({ ...bozuk, ...calisan });
  await b.dokun("/kuyruk");
  assert.match(b.son().text, /^Hata: [\s\S]*kendim onarmayı deneyeceğim/);
  const [k] = b.defter();
  assert.deepEqual([k.ad, k.yer, k.durum], ["TypeError", "/kuyruk", "yeni"]);
  const kaset = JSON.parse(b.kaset());
  assert.equal(kaset.tur, "mesaj");
  assert.equal(kaset.veri.callback_query.data, "/kuyruk");
  assert.equal(kaset.kv.uret_kuyruk, "[null]");
  assert.equal(kaset.hata.imza, k.imza);
  assert.match(kaset.hata.yigin, /TypeError/);
});

test("aynı hata saatte bir kez yazılır; onarımdan sonra dönerse ikinci yama istenmez", async () => {
  const b = kur(bozuk);
  await b.dokun("/kuyruk");
  const n = b.yazilan.length;
  await b.dokun("/kuyruk");
  assert.equal(b.yazilan.length, n);
  const eskit = (durum) => b.store.set("hata_defteri", JSON.stringify([{ ...b.defter()[0], son: Date.now() - 2 * SAAT, durum }]));
  eskit("onarildi");
  await b.dokun("/kuyruk");
  assert.equal(b.defter().length, 1);
  assert.equal(b.defter()[0].durum, "yetmedi");
  eskit("birakildi");
  await b.dokun("/kuyruk");
  assert.equal(b.defter()[0].durum, "birakildi");
});

test("onarıcı çalışmıyorsa onarım sözü verilmez; defter yazılamasa da Mert yanıt alır", async () => {
  const b = kur(bozuk);
  b.env.CHAT_MEMORY.put = async () => { throw new Error("KV günlük yazma hakkı doldu"); };
  await b.dokun("/kuyruk");
  assert.match(b.son().text, /^Hata: /);
  assert.doesNotMatch(b.son().text, /onar/);
});

test("ağ kesintisi, dolan hak ve bozuk dış yanıt kod hatası sayılmaz", () => {
  const h = (Tur, m) => Object.assign(new Tur(m));
  for (const x of [h(TypeError, "fetch failed"), h(SyntaxError, "Unexpected token '<', \"<html>\" is not valid JSON"), h(TypeError, "Network connection lost."), h(Error, "HTTP 429"), h(TypeError, "429 rate limit"), new DOMException("The operation was aborted due to timeout", "TimeoutError"), null]) assert.equal(kodHatasi(x), false, String(x));
  assert.equal(kodHatasi(h(TypeError, "Cannot read properties of undefined (reading 'id')")), true);
});

test("anahtarlar ve oturum yanıtı kasete girmez", async () => {
  const b = kur({ anahtarlar: "{}", yt_izin: "x", uretim_gecmis: [{ id: "a", videoId: "abcdefghijk", baslik: "x", durum: "onay", ts: 1 }] }, (url) => (url.includes("oauth2") ? { access_token: "YOUTUBE-OTURUMU" } : url.includes("googleapis.com/youtube") ? { items: [null], iz: "GROQ-ANAHTARI" } : null));
  Object.assign(b.env, { YOUTUBE_CLIENT_ID: "ytkimlik1", YOUTUBE_CLIENT_SECRET: "ytgizli12", YOUTUBE_REFRESH_TOKEN: "ytyenile1" });
  await b.dokun("/onaylar");
  assert.ok(b.defter().length, "ekran bozuk yanıtla hata vermeliydi");
  const metin = b.kaset();
  JSON.parse(metin);
  assert.match(metin, /googleapis\.com\/youtube/); // dış yanıt kasette
  for (const gizli of [BOT, "RUNPOD-ANAHTARI", "GROQ-ANAHTARI", "YOUTUBE-OTURUMU", "ytgizli12", "ytyenile1", "yt_izin"]) assert.ok(!metin.includes(gizli), gizli);
});

test("Mert'in sohbete yapıştırdığı yeni anahtar ve podun ortamı kasete girmez", async () => {
  const anahtarlar = ["gsk_YENI1234567890abcdef", "rpa_YENI1234567890ABCDEF", "github_pat_YENI1234567890_abc", "ghp_YENI1234567890abcdef", "1//0YENIyenile-anahtari_12", "Zx9YENIonEkiOlmayan_0123456789", "4/0YENIkod-abc_123"];
  for (const metin of [...anahtarlar.slice(0, 6).map((a) => `/kuyruk ${a}`), `/kuyruk https://localhost/?state=x&code=${anahtarlar[6]}&scope=y`]) {
    const b = kur(bozuk, (url) => (url.includes("runpod.io") && url.endsWith("/pods") ? { pods: [{ id: "p1", name: "mert-engine", status: "EXITED", env: { GROQ_API_KEY: "POD-ICINDEKI-ANAHTAR" } }] } : null));
    await b.yaz(metin);
    const kaset = b.kaset();
    JSON.parse(kaset);
    assert.match(kaset, /\/kuyruk .*GIZLI/);
    assert.match(kaset, /mert-engine/);
    for (const a of [...anahtarlar, "POD-ICINDEKI-ANAHTAR"]) assert.ok(!kaset.includes(a), a);
  }
});

test("🔑 istemine yazılan hiçbir söz kasete girmez", async () => {
  const b = kur(bozuk);
  await b.yaz("/kuyruk kisasifre", { text: "🔑 Yeni anahtarı yapıştır" });
  assert.ok(!b.kaset().includes("kisasifre"));
});

test("kasetli ortamda kayıt adları listelenebilir", async () => {
  const kv = { get: async () => null, list: async ({ prefix }) => ({ keys: [{ name: `${prefix}1` }] }) };
  assert.deepEqual(await kaydet({ TELEGRAM_BOT_TOKEN: BOT, CHAT_MEMORY: kv }, "mesaj").CHAT_MEMORY.list({ prefix: "a:" }), { keys: [{ name: "a:1" }] });
});

test("Telegram'ın reddettiği ekran biçimsiz gider ve deftere yazılır", async () => {
  const b = kur({}, (url, g) => (g?.parse_mode === "HTML" ? { ok: false, error_code: 400, description: "Bad Request: can't parse entities: Can't find end tag corresponding to start tag b" } : null));
  await b.dokun("/kuyruk");
  assert.equal(b.son().parse_mode, undefined);
  assert.doesNotMatch(b.son().text, /<b>|&lt;/);
  assert.ok(b.son().reply_markup.inline_keyboard.length);
  assert.equal(b.defter()[0].ad, "TelegramReddi");
  const d = kur({}, (url, g) => (g?.reply_markup ? { ok: false, error_code: 400, description: "Bad Request: BUTTON_DATA_INVALID" } : null));
  await d.dokun("/kuyruk");
  assert.equal(d.son().reply_markup, undefined);
  assert.ok(d.son().text);
});

test("değişmeyen ve silinmiş mesaj kusur sayılmaz", async () => {
  for (const description of ["Bad Request: message is not modified", "Bad Request: message to edit not found"]) {
    const b = kur({}, (url) => (url.endsWith("editMessageText") ? { ok: false, error_code: 400, description } : null));
    await b.dokun("/kuyruk");
    assert.deepEqual(b.defter(), [], description);
  }
});

test("zamanlayıcıda sessizce geçilen kod hatası da deftere girer, kalan işler sürer", async () => {
  const b = kur({ yayin_plani: [null] });
  await worker.scheduled({}, b.env);
  assert.ok(b.defter().some((k) => k.yer === "15 dakikalık kontrol"), JSON.stringify(b.defter()));
});

test("pod hatada yeniden denesin: üretim haberi hatası deftere yazılır ve pod yine hata görür", async () => {
  const b = kur(bozuk);
  const haber = () => worker.fetch(new Request("https://w/kuyruk_api/done", { method: "POST", headers: { "x-mert-key": "RUNPOD-ANAHTARI" }, body: JSON.stringify({ id: "a1", ok: true, videoId: "abcdefghijk", baslik: "B" }) }), b.env, {});
  await assert.rejects(haber(), TypeError);
  assert.equal(b.defter()[0].yer, "üretim haberi");
  assert.equal(JSON.parse(b.kaset()).veri.id, "a1");
});

test("onarıcının uçları: durum, kaset ve sonuç", async () => {
  const b = kur(bozuk);
  await b.dokun("/kuyruk");
  const { imza } = b.defter()[0];
  const d = await (await b.uc("durum")).json();
  assert.deepEqual([d.surum, d.kapali, d.defter.length], ["s1", false, 1]);
  assert.ok(b.store.get("onarim_nabiz"));
  assert.equal((await b.uc("kaset?imza=yok")).status, 404);
  assert.equal((await (await b.uc(`kaset?imza=${imza}`)).json()).hata.imza, imza);
  const n = b.tg.length;
  await b.uc("sonuc", { imza, durum: "deneniyor" });
  assert.equal(b.tg.length, n); // iş bitmeden Mert'e yazılmaz
  await b.uc("sonuc", { imza, durum: "onarildi", commit: "c1" });
  assert.match(b.son().text, /Bir hatamı kendim onardım/);
  assert.equal(b.son().reply_markup.inline_keyboard[0][0].callback_data, `/onarim geri ${imza}`);
  await b.dokun(`/onarim geri ${imza}`);
  assert.equal((await (await b.uc("durum")).json()).geri, imza);
  await b.uc("sonuc", { imza: "s1", durum: "uyandi", yeni: { ad: "surum", yer: "Son sürüm açılmıyordu, çalışan önceki sürüme dönüldü." } });
  assert.match(b.son().text, /uyandırıldım[\s\S]*önceki sürüme dönüldü\. Bu arada/);
  assert.equal((await (await b.uc("durum")).json()).geri, imza, "Mert'in geri al isteği uyandırmada kaybolmaz");
  await b.uc("sonuc", { imza, durum: "geri_alindi" });
  assert.equal((await (await b.uc("durum")).json()).geri, null);
  assert.match(b.son().text, /geri alındı/);
});

test("onarıcının kendi bulduğu iş defterde görünür, başarısız denemesi Mert'e yazılmaz", async () => {
  const b = kur();
  await b.uc("sonuc", { imza: "k1", durum: "birakildi", yeni: { ad: "TypeError", yer: "/gecmis" } });
  assert.equal(b.tg.length, 0);
  await b.uc("sonuc", { imza: "k2", durum: "onarildi", yeni: { ad: "TypeError", yer: "/gecmis" } });
  assert.match(b.son().text, /kendim onardım/);
  assert.deepEqual(b.defter().map((k) => k.imza), ["k1", "k2"]);
});

test("yama ucu günlük hakkı aşmaz; Groq doluysa Cloudflare'e geçer", async () => {
  const b = kur({}, (url) => (url.includes("groq.com") ? Response.json({ error: { message: "rate limit" } }, { status: 429 }) : null));
  b.env.AI = { run: async () => ({ output: [{ type: "message", content: [{ type: "output_text", text: "yama" }] }] }) };
  assert.deepEqual(await (await b.uc("yama", { mesajlar: [] })).json(), { model: "cloudflare gpt-oss-120b", metin: "yama" });
  b.store.set(`onarim_yz:${new Date().toISOString().slice(0, 10)}`, "24");
  assert.equal((await (await b.uc("yama", { mesajlar: [] })).json()).hata, "günlük hak doldu");
});

test("botun kendi fikirleri günlük hakkın tamamını yiyemez; ölçüm botun hakkından yemez, yanıtsız istek sayılmaz", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: Date.UTC(2026, 11, 30, 10) });
  let kapali = true, metin = "yama", okunan = 4500;
  const modeller = [];
  const b = kur({}, (url, govde) => {
    if (!url.includes("groq.com")) return null;
    modeller.push(govde.model);
    return kapali ? Response.json({ error: { message: "rate limit" } }, { status: 429 }) : Response.json({ choices: [{ message: { content: metin } }], usage: { prompt_tokens: okunan, completion_tokens: 900, prompt_tokens_details: { cached_tokens: okunan > 5000 ? 0 : 3900 } } });
  });
  const gun = new Date().toISOString().slice(0, 10), yama = async (x) => (await b.uc("yama", { mesajlar: [], ...x })).json();
  assert.match((await yama()).hata, /rate limit/);
  assert.equal(b.store.has(`onarim_yz:${gun}`), false);
  kapali = false;
  b.store.set(`onarim_yz:${gun}`, "12");
  assert.equal((await yama({ kendi: true })).dolu, true);
  assert.equal((await yama()).metin, "yama");
  assert.equal(b.store.get(`onarim_yz:${gun}`), "13");
  const olculen = await yama({ olcum: true });
  assert.deepEqual([olculen.model, olculen.okunan], ["groq gpt-oss-20b", [4500, 3900]]); // kaçı hatırlandı: hak hesabı buna göre
  assert.deepEqual([b.store.get(`onarim_yz:${gun}`), b.store.get(`onarim_olcum:${gun}`), modeller.at(-1)], ["13", "1", "openai/gpt-oss-20b"]);
  okunan = 9500; // uzun soru, canlı sohbetin de kullandığı modelin günlük hakkından okuttuğu kadar yer
  await yama({ olcum: true });
  assert.equal(b.store.get(`onarim_olcum:${gun}`), "5"); // 1 + 10.400 token
  okunan = 4500;
  metin = "";
  assert.equal((await yama({ olcum: true })).bos, true); // düşünürken hakkı bitti: onarıcı bir kez daha, az düşünerek sorar
  assert.equal((await yama({ olcum: true, az: true })).bos, undefined);
  b.store.set(`onarim_olcum:${gun}`, "28"); // elle başlatılan sınav botun kendi alıştırmasının payına dokunamaz
  assert.deepEqual([(await yama({ olcum: true })).dolu, (await yama({ olcum: true, alistirma: true })).dolu], [true, undefined]);
  b.store.set(`onarim_olcum:${gun}`, "40");
  assert.equal((await yama({ olcum: true, alistirma: true })).dolu, true);
});

test("gündüz iki fikir yazan bot, yapamadığını gece artan hakla yeniden dener; Mert'e yine yer kalır", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: Date.UTC(2026, 11, 30, 19, 59) });
  const b = kur({ "onarim_yz:2026-12-30": "12" }, (url) => (url.includes("groq.com") ? Response.json({ choices: [{ message: { content: "yama" } }] }) : null));
  const yama = async (x) => (await b.uc("yama", { mesajlar: [], ...x })).json();
  assert.equal((await yama({ kendi: true })).dolu, true);
  t.mock.timers.setTime(Date.UTC(2026, 11, 30, 20));
  for (let i = 0; i < 5; i++) assert.equal((await yama({ kendi: true })).metin, "yama"); // bir iş: yerini seçer, üç kez yazar, sayıları bir kez daha hesaplatır
  assert.equal((await yama({ kendi: true })).dolu, true);
  for (let i = 0; i < 3; i++) assert.equal((await yama()).metin, "yama");
  assert.equal((await yama()).dolu, true);
});

test("kısa istekte düşünmeye ve yazmaya daha çok yer kalır, istekle yanıt birlikte Groq'un dakikalık sınırını aşmaz", async () => {
  const yer = [], b = kur({}, (url, govde) => (url.includes("groq.com") ? (yer.push(govde.max_completion_tokens), Response.json({ choices: [{ message: { content: "yama" } }] })) : null));
  for (const harf of [6000, 12000, 15000]) await b.uc("yama", { mesajlar: [{ role: "user", content: "x".repeat(harf) }] });
  assert.deepEqual(yer, [4500, 3355, 2244]);
});

test("istek yine de sınırı aşarsa servisin söylediği kadar kısaltılıp bir kez daha sorulur; hesap adı günlüğe düşmez", async () => {
  let hep = false;
  const yer = [], b = kur({}, (url, govde) => {
    if (!url.includes("groq.com")) return null;
    yer.push(govde.max_completion_tokens);
    return hep || yer.length === 1
      ? Response.json({ error: { message: "Request too large for model `openai/gpt-oss-120b` in organization `org_gizli` service tier `on_demand` on tokens per minute (TPM): Limit 8000, Requested 8143, please reduce your message size and try again." } }, { status: 413 })
      : Response.json({ choices: [{ message: { content: "yama" } }] });
  });
  const yama = async () => (await b.uc("yama", { mesajlar: [{ role: "user", content: "x".repeat(15000) }] })).json();
  assert.equal((await yama()).model, "groq gpt-oss-120b");
  assert.deepEqual(yer, [2244, 2244 - 143 - 50]);
  hep = true;
  const { hata } = await yama();
  assert.equal(yer.length, 4); // bir kez kısaltılır, sonra öteki modele geçilir
  assert.match(hata, /Limit 8000, Requested 8143/);
  assert.doesNotMatch(hata, /org_gizli/);
});

test("zor işi önce güçlü model yazar: gündüz bir kez, gece artan hakla; susarsa öteki yazar", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: Date.UTC(2026, 11, 30, 10) });
  const b = kur({}, (url) => (url.includes("groq.com") ? Response.json({ choices: [{ message: { content: "groq yaması" } }] }) : null));
  let susar = false;
  b.env.AI = { run: async (model) => { if (susar) throw new Error("hak doldu"); return { response: `${model} yaması` }; } };
  const yama = async (x) => (await (await b.uc("yama", { mesajlar: [], ...x })).json()).model;
  assert.equal(await yama(), "groq gpt-oss-120b");
  assert.deepEqual([await yama({ guclu: true }), await yama({ guclu: true })], ["cloudflare kimi-k2.5", "groq gpt-oss-120b"]);
  t.mock.timers.setTime(Date.UTC(2026, 11, 30, 21));
  susar = true;
  assert.equal(await yama({ guclu: true }), "groq gpt-oss-120b");
  susar = false;
  assert.deepEqual([await yama({ guclu: true }), await yama({ guclu: true })], ["cloudflare kimi-k2.5", "groq gpt-oss-120b"]);
  assert.equal(b.store.get("onarim_yz:2026-12-30"), "6"); // hangisi yazarsa yazsın bir istek bir hak
});

test("günün hakkı bitince bekleyen iş Mert'e bir kez yazılır, sırada kalır", async () => {
  const b = kur(calisan);
  await b.yaz("/gelistir yapılacaklar listesi ekle");
  const { imza } = b.defter()[0], once = b.tg.length;
  for (let i = 0; i < 2; i++) {
    await b.uc("sonuc", { imza, durum: "deneniyor" });
    await b.uc("sonuc", { imza, durum: "yeni", not: "Yapay zekâ yanıt vermedi.", dolu: true });
  }
  assert.equal(b.tg.length, once + 1);
  assert.match(b.son().text, /sırada bekliyor[\s\S]*yapılacaklar listesi ekle[\s\S]*03\.00/);
  assert.equal(b.defter()[0].durum, "yeni");
});

test("yeni özellik isteği düğmeden ve mesaja yanıttan deftere girer", async () => {
  const b = kur(calisan);
  await b.dokun("/gelistir");
  assert.ok(b.son().text.startsWith(GELISTIR_ISTEMI) && b.son().reply_markup.force_reply);
  await b.yaz("Kuyrukta toplam süre de yazsın <3", { text: b.son().text });
  assert.match(b.son().text, /İsteğini deftere yazdım: Kuyrukta toplam süre de yazsın &lt;3/);
  await b.yaz("/evrim Kuyrukta toplam süre de yazsın <3"); // aynı istek iki kez yazılmaz
  assert.equal(b.defter().length, 1);
  assert.deepEqual([b.defter()[0].ad, b.defter()[0].durum, b.defter()[0].istek], ["istek", "yeni", "Kuyrukta toplam süre de yazsın <3"]);
  await b.uc("sonuc", { imza: b.defter()[0].imza, durum: "birakildi", not: "Testlerden geçemedi." });
  assert.match(b.son().text, /yapamadım[\s\S]*Testlerden geçemedi/);
});

test("kendini onarma tek düğmeyle kapanır ve açılır", async () => {
  const b = kur(calisan);
  await b.dokun("/onarim kapat");
  assert.match(b.son().text, /⏸ Kapalı/);
  assert.equal((await (await b.uc("durum")).json()).kapali, true);
  await b.dokun("/onarim ac");
  assert.match(b.son().text, /🟢 Açık/);
  assert.equal((await (await b.uc("durum")).json()).kapali, false);
});
