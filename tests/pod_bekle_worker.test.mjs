// Boş H100 bekleyişi: iş kuyrukta durur, zamanlayıcı dener, kart boşalınca pod bir kez açılır. İş kalmadıysa ya da Mert vazgeçtiyse pod açılmamalı.
import "./ozelliksiz.mjs";
import assert from "node:assert/strict";
import { createHash, createHmac } from "node:crypto";
import { mock, test } from "node:test";
import { nesneTaklit } from "./nesne_taklit.mjs";
import { podAcan, runpodTaklit } from "./runpod_taklit.mjs";

const { yazimSonucu } = await import("../video/telegram/otopilot_durum.js");
const { default: worker, SenaryoYazari } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const DK = 60000, YOK = [400, "There are no longer any instances available with the requested specifications."];
const IS = { id: "a", konu: "x", baslik: "Fener", sahne_promptlari: ["p"], seslendirmeler: ["s"], sure: 15, cozunurluk: "720p60" };

function kur({ kv = {}, bakiye = 100, gql = null, ortam = {} } = {}) {
  const store = new Map(Object.entries({ uret_kuyruk: [IS], nobetci: { ts: Date.now() + 30 * 24 * 60 * DK, youtube: "acik" }, ...kv }).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const tg = [], runpod = [], b = { store, tg, pods: [], hata: { ac: YOK } };
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", YOUTUBE_CLIENT_ID: "c", YOUTUBE_CLIENT_SECRET: "s", YOUTUBE_REFRESH_TOKEN: "r", ...ortam,
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => void store.set(k, v),
      delete: async (k) => void store.delete(k),
    },
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (url.includes("api.telegram.org")) { tg.push({ metod: url.split("/").pop(), ...JSON.parse(init.body || "{}") }); return Response.json({ ok: true, result: { url: "https://w/", message_id: 900 } }); }
    if (url.includes("runpod.io")) return runpodTaklit(url, init, runpod, { pods: b.pods, bakiye, hata: b.hata, gql });
    return Response.json({});
  };
  return Object.assign(b, {
    env,
    dokun: async (data) => {
      let p;
      await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }) }), env, { waitUntil: (x) => (p = x) });
      await p;
    },
    tur: async (n = 1) => { for (let i = 0; i < n; i++) { mock.timers.setTime(Date.now() + 15 * DK); await worker.scheduled({}, env, {}); } },
    otopilot: async () => (await (await worker.fetch(new Request("https://w/saglik", { headers: { "x-onarim": "onarim" } }), { ...env, ONARIM_OZET: createHash("sha256").update("onarim").digest("hex") }, {})).json()).otopilot,
    acilan: () => runpod.filter(podAcan).length,
    bekliyor: () => JSON.parse(store.get("pod_bekliyor") || "null"),
    haber: (desen) => tg.filter((m) => m.metod === "sendMessage" && desen.test(m.text || "")),
    son: () => tg.filter((m) => m.text).at(-1),
  });
}
const dene = (ad, is) =>
  test(ad, async () => {
    mock.timers.enable({ apis: ["Date"], now: Date.parse("2026-12-30T17:00:00Z") });
    try { await is(); } finally { mock.timers.reset(); }
  });
const veri = (m) => (m.reply_markup?.inline_keyboard || []).flat().map((d) => d.callback_data);
const ACILDI = /H100 BOŞALDI/, BEKLENIYOR = /BOŞ H100 BEKLENİYOR/;

dene("boş H100 yoksa iş bekler, Mert'e bir kez yazılır; kart boşalınca pod bir kez açılır", async () => {
  const b = kur();
  await b.dokun("/uret_baslat");
  assert.match(b.son().text, /Şu an boş H100 yok[\s\S]*15 dakikada bir deniyorum/);
  assert.ok(veri(b.son()).includes("/uret_baslat birak") && !veri(b.son()).includes("/uret_baslat"));
  await b.tur(4);
  assert.equal(b.acilan(), 5); // düğme ve dört tur, her birinde tek istek
  assert.equal(b.haber(BEKLENIYOR).length, 1);
  await b.dokun("/panel");
  assert.match(b.son().text, /Üretim<\/b>: ⏳ boş H100 bekleniyor/);
  assert.ok(veri(b.son()).includes("/uret_baslat birak"));
  b.hata = {};
  await b.tur();
  assert.equal(b.haber(ACILDI).length, 1);
  assert.equal(b.bekliyor(), null);
  b.pods = [{ id: "yeni1", name: "mert-engine-h100-auto", desiredStatus: "RUNNING" }];
  const acilan = b.acilan();
  await b.tur(3);
  assert.equal(b.acilan(), acilan);
});

dene("iş silinince, Durdur'a ya da Beklemeyi Bırak'a basılınca bekleyiş pod açmadan biter", async () => {
  for (const [kv, bitir] of [
    [{}, (b) => b.store.set("uret_kuyruk", "[]")],
    [{}, (b) => b.dokun("/uret_baslat birak")],
    [{ uret_kuyruk: [], otofabrika_mode: "on", otofabrika_kalan: "2", pod_bekliyor: { ts: Date.now(), ikinci: false } }, (b) => b.dokun("/otofabrika kapat")],
  ]) {
    const b = kur({ kv });
    if (!kv.pod_bekliyor) await b.dokun("/uret_baslat");
    await b.tur();
    assert.ok(b.bekliyor(), "iş dururken beklenir");
    await bitir(b);
    b.hata = {};
    const once = b.acilan();
    await b.tur(2);
    assert.deepEqual([b.acilan(), b.bekliyor(), b.haber(ACILDI).length], [once, null, 0]);
  }
});

dene("kimse üretim başlatmadıysa kuyrukta iş olsa da bot kendiliğinden pod açmaz", async () => {
  const b = kur();
  b.hata = {};
  await b.tur(8);
  assert.equal(b.acilan(), 0);
});

dene("otopilotun bulamadığı kart bekleyişe girmez: kapatılınca ya da saati geçince pod açılmaz; Mert'in başlattığı bekleyiş sürer", async () => {
  const otopilot = { acik: true, saatler: ["21:00"], kota: 1, gunluk: 50, sinir: 0, acildi: 1 }; // 18:00 UTC
  const kv = () => ({ otopilot, uretim_gecmis: [{ id: "g", durum: "yayinda", dk: 20, usd: 1.5, ts: Date.now() - 48 * 60 * DK }] });
  for (const bitir of [(b) => b.dokun("/otopilot kapat"), (b) => b.tur(24)]) { // kapatır ya da o saatin dört denemesi biter
    const b = kur({ kv: kv() });
    await b.tur(5);
    assert.ok(b.acilan() > 0, "otopilot denedi");
    assert.equal(b.bekliyor(), null);
    await bitir(b);
    b.hata = {};
    const once = b.acilan();
    await b.tur(8);
    assert.deepEqual([b.acilan(), b.haber(BEKLENIYOR).length], [once, 0]);
    mock.timers.setTime(Date.parse("2026-12-30T17:00:00Z"));
  }
  const m = kur({ kv: { ...kv(), uret_kuyruk: [IS] } });
  await m.dokun("/uret_baslat");
  await m.dokun("/otopilot kapat");
  await m.tur();
  assert.ok(m.bekliyor());
  m.hata = {};
  await m.tur();
  assert.equal(m.haber(ACILDI).length, 1);
});

dene("yanıtı kaybolan açılışta ikinci pod istenmez; pod listede görünürse haber verilir, görünmezse yeniden denenir", async () => {
  const b = kur();
  await b.dokun("/uret_baslat");
  b.hata = { ac: [502, "bad gateway"] };
  await b.tur();
  assert.ok(b.bekliyor().belirsiz);
  b.pods = [{ id: "yeni1", name: "mert-engine-h100-auto", desiredStatus: "RUNNING" }];
  const once = b.acilan();
  await b.tur(2);
  assert.deepEqual([b.acilan(), b.bekliyor(), b.haber(ACILDI).length], [once, null, 1]);
  const c = kur();
  await c.dokun("/uret_baslat");
  c.hata = { ac: [502, "bad gateway"] };
  await c.tur();
  c.hata = {};
  await c.tur();
  assert.equal(c.haber(ACILDI).length, 1);
});

dene("24 saat boş kart çıkmazsa beklemek biter ve Mert'e yazılır; başka engel de haber verilir", async () => {
  const b = kur();
  await b.dokun("/uret_baslat");
  await b.tur(98);
  assert.equal(b.haber(/24 SAATTİR BOŞ H100 YOK/).length, 1);
  assert.equal(b.bekliyor(), null);
  const c = kur({ gql: () => ({ errors: [{ message: "bad request" }] }) });
  await c.dokun("/uret_baslat");
  c.hata = { ac: [422, "additional properties not allowed"] };
  await c.tur(2);
  assert.equal(c.haber(/ÜRETİM BAŞLAYAMADI/).length, 1);
  assert.equal(c.bekliyor(), null);
});

dene("deneme podu açılmadıysa nedeni /saglik'ten tek satırda okunur; konu ve pod kimliği yazılmaz", async () => {
  const b = kur({ kv: { uret_kuyruk: [{ ...IS, deneme: true }] }, ortam: { DENEME_SAATLERI: "09:00,2026-12-30 20:10" } });
  await b.tur();
  assert.equal(await b.otopilot(), "deneme, bugün 0/6 pod • seans 20:10: 1. deneme 20:15, pod açılamadı • kuyruk 1 iş (1 deneme), seri 0 • hazır senaryo yok • son açma isteği 20:15: boş H100 yok");
  b.hata = {};
  await b.tur(2);
  assert.match(await b.otopilot(), /bugün 1\/3 pod • seans 20:10: 2\. deneme 20:45 •[\s\S]*son açma isteği 20:45: açıldı$/);
  b.pods = [{ id: "yeni1", name: "mert-engine-h100-auto", desiredStatus: "RUNNING" }];
  b.store.set("uretim_durum", JSON.stringify({ id: "a", baslik: "Fener", asama: "parça 2/4", ts: Date.now() }));
  assert.match(await b.otopilot(), /hazır senaryo yok • üretim %\d+ \(20:45\) • son açma isteği/);
  assert.ok(!/Fener|yeni1/.test(await b.otopilot()));
});

test("senaryo yazılamayan denemede hangi modelin neden düştüğü okunur; tırnak içi ve uzun kimlik günlüğe çıkmaz", async () => {
  const b = kur({ kv: { uret_kuyruk: [], otofabrika_mode: "on", otofabrika_kalan: "1" } });
  b.env.YAZAR = nesneTaklit(SenaryoYazari, b.env);
  const yaz = async () => {
    await b.env.YAZAR.get(b.env.YAZAR.idFromName("fabrika")).fetch("https://yazar/", { method: "POST", body: JSON.stringify({ fabrika: { ac: true } }) });
    await b.env.YAZAR.calistir();
    return b.otopilot();
  };
  assert.match(await yaz(), /seri 1 • senaryo yazılamadı • son yazım (\S+ )?\d\d:\d\d: yazılamadı \([^•]*sn [^•]*\)$/);
  assert.equal(b.acilan(), 0);
  await yazimSonucu(b.env, "hata", ['TypeError: "Fener" org_01k3cp7mqzfrr9ty2x8v4w5n6d okunamadı']);
  assert.match(await b.otopilot(), /: hata \(TypeError: … … okunamadı\)$/);
});

dene("deneme podu açıkken Mert'in bekleyen işi iki ekranda da görünür, düğmesi işi açık poda verir", async () => {
  const b = kur({ ortam: { DENEME_SAATLERI: "09:00,2026-12-30 20:10" } });
  b.hata = {};
  await b.tur();
  assert.deepEqual([b.acilan(), JSON.parse(b.store.get("deneme_disi"))], [1, ["a"]]);
  assert.match(await b.otopilot(), /kuyruk 1 iş \(0 deneme, 1 ayrılmış\)/);
  b.pods = [{ id: "yeni1", name: "mert-engine-h100-auto", desiredStatus: "RUNNING" }];
  for (const ekran of ["/panel", "/kuyruk"]) {
    await b.dokun(ekran);
    assert.match(b.son().text.replace(/<\/?b>/g, ""), /Açık pod deneme videosu üretiyor, senin 1 işin bekliyor/);
    assert.equal(veri(b.son()).filter((x) => x === "/uret_baslat").length, 1);
  }
  await b.dokun("/uret_baslat");
  await b.dokun("/panel");
  assert.doesNotMatch(b.son().text, /deneme videosu/);
  assert.deepEqual([b.acilan(), b.store.has("deneme_disi"), JSON.parse(b.store.get("uret_kuyruk")).length], [1, false, 1]);
});

dene("deneme senaryosu yazılırken Mert Oto-Fabrika'yı başlatırsa bekleyen işi de verilir, pod hemen açılır", async () => {
  const b = kur({ ortam: { DENEME_SAATLERI: "09:00,2026-12-30 20:10" } });
  b.hata = {};
  b.env.YAZAR = nesneTaklit(SenaryoYazari, b.env);
  await b.tur();
  assert.deepEqual([b.acilan(), b.store.has("deneme_disi")], [0, true]);
  await b.dokun("/otofabrika ac 2");
  assert.deepEqual([b.acilan(), b.store.has("deneme_disi")], [1, false]);
});
