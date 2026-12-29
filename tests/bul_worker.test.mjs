// Bot içinde arama: ek, büyük harf ve Türkçe işaret fark etmemeli, her sonuç gerçekten açılmalı, hiçbir şey değişmemeli.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { bulunanKomutlar, eslesme } from "../video/telegram/bul.js";

const { default: worker } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const KV = {
  uret_kuyruk: [{ id: "k1", baslik: "Buzda Kalan Kedi", konu: "kedi buzdan kurtulur" }],
  uretim_gecmis: [{ id: "g1", baslik: "Kedinin Son Treni <3", ts: Date.parse("2026-12-20T09:00Z"), durum: "yayinda" }, { id: "g2", baslik: "Fırtınadaki Kaptan", ts: Date.parse("2026-12-21T09:00Z"), durum: "yayinda" }],
  fikirler: [{ id: "f1fikir", metin: "Kör kedi yağmurda evine döner", ts: 1, grup: "g" }],
  kahramanlar: [{ id: "h1", ad: "Pamuk", tanim: "beyaz kedi" }],
};
function kur() {
  const store = new Map(Object.entries(KV).map(([k, v]) => [k, JSON.stringify(v)])), tg = [], yazilan = [], sohbet = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G",
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => { yazilan.push(k); store.set(k, v); }, delete: async (k) => void store.delete(k) },
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (url.includes("api.telegram.org")) { tg.push({ metod: url.split("/").pop(), ...JSON.parse(init.body || "{}") }); return Response.json({ ok: true, result: { message_id: 900 } }); }
    if (url.includes("groq.com")) sohbet.push(init.body);
    return Response.json({});
  };
  const yolla = async (govde) => { let p; await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(govde) }), env, { waitUntil: (x) => (p = x) }); await p; };
  const b = {
    yazilan, sohbet,
    yaz: (text, istem) => yolla({ message: { message_id: 8, text, from: { id: 42 }, chat: { id: 42 }, ...(istem ? { reply_to_message: { text: istem, from: { is_bot: true } } } : {}) } }),
    dokun: (data) => yolla({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    son: () => tg.filter((m) => m.text).at(-1),
    tuslar: () => (b.son().reply_markup?.inline_keyboard || []).flat().map((t) => t.callback_data),
  };
  return b;
}

test("ek, büyük harf ve Türkçe işaret fark etmez; sözün bütün parçaları aranır", () => {
  assert.ok(eslesme(["yorumlarim"], "💬 Yorumlar"));
  assert.ok(eslesme(["altyazi"], "🔤 Altyazı Stili") && eslesme(["muzik", "ses"], "SES ve MÜZİK"));
  assert.equal(eslesme(["kedi", "tren"], "Buzda kalan kedi"), 0);
  assert.equal(eslesme(["ses"], "adres"), 0, "sözün ortasına bakılmaz");
});

test("aynı söz videoda, kuyrukta ve fikirde bulunur; düğmeler doğru yeri açar, kayıt değişmez", async () => {
  const b = kur();
  await b.yaz("/bul KEDİ");
  assert.match(b.son().text, /1\.<\/b> ⏳ Buzda Kalan Kedi[\s\S]*🎬 Kedinin Son Treni &lt;3 <i>\(20\.12\)[\s\S]*💡 Kör kedi/);
  assert.deepEqual(b.tuslar().slice(0, 3), ["/is k1", "/kayit g1", "/fikir ac f1fikir"]);
  await b.yaz("bul: pamuk");
  assert.equal(b.tuslar()[0], "/foto ac h1");
  assert.deepEqual([b.yazilan.filter((k) => KV[k]), b.sohbet], [[], []]);
  await b.yaz("/bul zürafa");
  assert.match(b.son().text, /bulamadım/);
});

test("ekran adıyla ya da işiyle bulunur; istem yanıtı ve 'nerede' sorusu da arar", async () => {
  const b = kur();
  for (const [soz, komut] of [["tiktok", "/sosyal"], ["para", "/bakiye"], ["reklam", "/tanitim"], ["sonu başta", "/video_ayar"], ["sesimi klonla", "/sesim"], ["derleme", "/film"], ["gelecek hafta", "/plan"], ["vds kapanma süresi", "/kapanma"], ["kalite notu", "/inceleme"]]) {
    await b.yaz(`/bul ${soz}`);
    assert.ok(b.tuslar().includes(komut), `${soz}: ${b.tuslar()}`);
  }
  await b.yaz("/bul takvim");
  assert.equal(b.tuslar()[0], "/takvim");
  await b.dokun("/bul");
  await b.yaz("altyazı", b.son().text);
  assert.equal(b.tuslar()[0], "/altyazi");
  await b.yaz("Yayın takvimi nerede?");
  assert.equal(b.tuslar()[0], "/takvim");
  assert.equal(b.sohbet.length, 0);
  await b.yaz("telefonum nerede?");
  assert.ok(b.sohbet.length, "ekran olmayan söz sohbete gider");
});

test("asistanın açabildiği ve sitedeki her ekran aramada da var", () => {
  const oku = (ad) => readFileSync(new URL(`../video/telegram/${ad}`, import.meta.url), "utf8");
  const asistan = oku("asistan.js").match(/const EKRANLAR = \{([\s\S]*?)\n\};/)[1];
  const site = oku("public/site/app.js").match(/const ARACLAR = \[([\s\S]*?)\n\];/)[1];
  const komutlar = [...`${asistan}\n${site}`.matchAll(/"(\/[a-z_]+)"/g)].map((m) => m[1]);
  assert.ok(komutlar.length > 40);
  assert.deepEqual([...new Set(komutlar)].filter((k) => !bulunanKomutlar.has(k)), []);
});
