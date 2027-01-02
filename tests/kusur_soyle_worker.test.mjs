// "2. sahnede kolu iki tane": Mert'in gördüğü kusur kaydedilir, hemen derse döner ve o sahneyi düzelten düğme gelir. Pod açılmaz, söz saklanmaz.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { incelemeDersi, incelemeGeldi, KUSURLAR } from "../video/telegram/inceleme.js";
import { kusurOku } from "../video/telegram/kusur_soyle.js";

const { default: worker } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const VID = "abcdefghijk", GUN = 86400000;
const is = (id, ek = {}) => ({ id, konu: "k", baslik: `Başlık ${id}`, sahne_promptlari: ["a", "b", "c"], seslendirmeler: ["Bir.", "İki.", "Üç."], sure: 15, ...ek });
const temel = (ek = {}) => ({
  uretim_gecmis: [{ id: "g1", videoId: VID, baslik: "Limandaki <Sandık>", tur: "short", durum: "onay", dk: 20, usd: 0.2, ts: Date.now() - 1000 }, { id: "g2", videoId: "bbbbbbbbbbb", baslik: "Eski video", tur: "short", durum: "yayinda", ts: Date.now() - GUN }],
  "is_yedek:g1": is("g1"), "is_yedek:g2": is("g2"), kurgu_sakli: [{ id: "g1", ts: Date.now(), sahne: true }], uret_kuyruk: [], ...ek,
});

function kur(kv = temel()) {
  const store = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const tg = [], disari = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K",
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, String(v)), delete: async (k) => void store.delete(k) },
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (!url.includes("api.telegram.org")) return disari.push(`${init.method || "GET"} ${url}`), Response.json({});
    const m = { metod: url.split("/").pop(), ...JSON.parse(init.body || "{}") };
    for (const d of m.reply_markup?.inline_keyboard?.flat() || []) assert.ok(Buffer.byteLength(d.callback_data || "") <= 64, d.callback_data);
    return tg.push(m), Response.json({ ok: true, result: { message_id: 9 } });
  };
  const gonder = async (u) => {
    const bitecek = [];
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(u) }), env, { waitUntil: (p) => bitecek.push(p) });
    await Promise.all(bitecek);
    return tg.filter((m) => m.text).at(-1);
  };
  return {
    store, tg, disari, env, json: (k) => JSON.parse(store.get(k) || "null"),
    yaz: (text, ek = {}) => gonder({ message: { message_id: 8, text, from: { id: 42 }, chat: { id: 42 }, ...ek } }),
    dokun: (data) => gonder({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    o: { env, chatId: "42", messageId: null, a: { kvGet: async (_, k, v = null) => (store.has(k) ? JSON.parse(store.get(k)) : v), tgCall: async () => ({}) } },
  };
}
const komutlar = (m) => m.reply_markup.inline_keyboard.flat().map((d) => d.callback_data);

test("söz kusura çevrilir: tür, sahne; ses ayrı, belirsiz söz boş kalır", () => {
  const TABLO = [
    ["2. sahnede kolu iki tane", ["el"], [2]], ["ikinci sahnede üç eli var adamın", ["el"], [2]], ["eller kollar kayık değişik duruyo", ["el"], []], ["parmakları iç içe geçmiş son sahnede", ["el"], [-1]],
    ["adam başka biri olmuş", ["gorunum"], []], ["yüzü sahneden sahneye değişiyor", ["gorunum"], []], ["kıyafeti farklı 3. sahnede", ["gorunum"], [3]], ["yüzü bozuk çıkmış", ["yuz"], []], ["gözleri kaymış", ["yuz"], []],
    ["1 ve 3. sahnede fazladan bir adam var", ["fazla_kisi"], [1, 3]], ["hiç kıpırdamıyor", ["donuk"], []], ["görüntü donuk", ["donuk"], []], ["kameraya dönüyor", ["donen"], []], ["çok karanlık olmuş", ["karanlik"], []],
    ["renkler patlamış", ["renk"], []], ["anlatılanla görüntü uymuyor", ["soz_uyusmuyor"], []], ["oyuncak gibi duruyor", ["ten"], []],
    ["kolay oldu, koltuk güzel, elbette ayakkabı", [], []], ["süre yanlış", [], []], ["yüz bin izlenme gelsin", [], []],
  ];
  for (const [soz, kodlar, nolar] of TABLO) assert.deepEqual([kusurOku(soz).kodlar, kusurOku(soz).nolar], [kodlar, nolar], soz);
  for (const soz of ["ses çok kısık", "müziği yüksek", "altyazı okunmuyor", "kapağı kötü", "ağzı sesle uyuşmuyor", "dudakları sese uymuyor"]) assert.deepEqual([kusurOku(soz).sesli, kusurOku(soz).kodlar], [true, []], soz);
  assert.ok(TABLO.flatMap(([, k]) => k).every((k) => KUSURLAR[k]));
});

test("söylenen kusur kaydedilir, hemen derse döner; o sahneyi düzelten düğme gelir, pod açılmaz", async () => {
  const b = kur();
  const m = await b.yaz("hata var: ikinci sahnede adamın kolu iki tane, gizli sözüm");
  assert.match(m.text, /KAYDETTİM[\s\S]*Limandaki &lt;Sandık&gt;[\s\S]*2\. sahne: el, kol ya da bacak bozuk[\s\S]*Bu video:[\s\S]*2\. sahneyi baştan çizerim[\s\S]*Sonraki videolar:/);
  assert.ok(m.text.includes(KUSURLAR.el.care[0]));
  assert.deepEqual(komutlar(m).slice(0, 2), ["/cizmeden g1 sahne 2 ayni", "/cizmeden g1 sahne 2 yaz"]);
  const [v] = b.json("inceleme").videolar;
  assert.deepEqual([v.is, v.k, v.m], ["g1", { el: [2] }, { el: [2] }]);
  assert.ok(!b.store.get("inceleme").includes("gizli sözüm"));
  assert.deepEqual((await incelemeDersi(b.o)).kodlar, ["el.0"]); // tekrarı beklenmedi
  assert.deepEqual(b.json("uret_kuyruk"), []);
  assert.ok(!b.disari.some((x) => x.startsWith("POST") && x.includes("runpod")), b.disari.join("\n"));
  assert.equal(b.store.has("hata_defteri"), false); // ekran hatası değil

  const s = await b.dokun("/cizmeden g1 sahne 2 ayni");
  assert.match(s.text, /2\. sahne<\/b> baştan çizilir[\s\S]*dakika sürer/);
});

test("videonun mesajına yanıt vermek yeter; hangi video olduğu düğmesinden anlaşılır, çok videolu listeden değil", async () => {
  const b = kur(), mesaj = (...k) => ({ reply_to_message: { message_id: 5, from: { is_bot: true }, text: "✅ Hazır", reply_markup: { inline_keyboard: [k.map((x) => ({ text: "a", callback_data: x }))] } } });
  const m = await b.yaz("yüzü bozuk çıkmış", mesaj("+/yt bbbbbbbbbbb"));
  assert.match(m.text, /KAYDETTİM[\s\S]*Eski video[\s\S]*yüz bozuk[\s\S]*Kareleri artık saklı değil[\s\S]*Bunu tarifle önleyemiyorum/);
  assert.deepEqual(komutlar(m).slice(0, 1), ["/tekrar g2"]);
  assert.deepEqual(b.json("inceleme").dersler, {}); // çaresi olmayan kusur ders olmaz
  assert.match((await b.yaz("sesi çok kötü", mesaj("/kayit g1"))).text, /ÇİZİLMEDEN DÜZELİR/);
  const n = b.tg.length;
  await b.yaz("hata var: kuyrukta süre yanlış", mesaj("/kayit g1", "/kayit g2"));
  assert.ok(!b.tg.slice(n).some((x) => /KAYDETTİM<|ÇİZİLMEDEN/.test(x.text || "")));
});

test("hangi kusur olduğu anlaşılmazsa düğmeyle sorulur; video yoksa söylenir", async () => {
  const b = kur();
  const m = await b.yaz("hata var: 3. sahne çok saçma olmuş");
  assert.match(m.text, /NE BOZUK\?[\s\S]*3\. sahne/);
  assert.equal(b.json("inceleme"), null);
  const dugme = komutlar(m).find((k) => k.startsWith("/kusur g1 gorunum"));
  assert.equal(dugme, "/kusur g1 gorunum 3");
  assert.match((await b.dokun(dugme)).text, /3\. sahne: kahramanın yüzü ya da giysisi değişiyor/);
  assert.match((await b.dokun("/kusur g1 el")).text, /Hangi sahnede olduğunu seçersen/);
  assert.match((await b.dokun("/kusur g1 el 9")).text, /• el, kol/); // olmayan sahne yazılmaz
  assert.match((await b.dokun("/kusur g1 __proto__ 1")).text, /NE BOZUK/);
  assert.match((await b.dokun("/kusur yok1 el")).text, /üretim kaydı yok/);
  assert.match((await kur({ uret_kuyruk: [] }).dokun("/kusur")).text, /Henüz biten video yok/);
});

test("ders tutmadıysa öteki çareye geçer; Mert'in sözü öteki derslerden önce gelir, kareler yeniden gelince silinmez", async () => {
  const eski = { is: "g1", v: VID, b: "V", ts: Date.now() - 500, n: 3, k: {}, o: { el: [1] }, d: ["el.0"] };
  const ders = (ts) => ({ care: 0, ts }), dersler = { el: ders(1), donuk: ders(1), yazi: ders(1), karanlik: ders(1) };
  const digerleri = [1, 2, 3].map((i) => ({ ...eski, is: `x${i}`, ts: 100 - i, o: {}, d: [], k: { donuk: [1], yazi: [1], karanlik: [1] } }));
  const b = kur(temel({ inceleme: { videolar: [eski, ...digerleri], dersler, tutan: {} } }));
  const m = await b.dokun("/kusur g1 el 1");
  assert.match(m.text, /Önceki çarem tutmamış, bunu deniyorum/);
  assert.ok(m.text.includes(KUSURLAR.el.care[1]));
  assert.deepEqual(b.json("inceleme").videolar[0].o, {}); // "olabilir" kesinleşti
  assert.equal((await incelemeDersi(b.o)).kodlar[0], "el.1");
  await incelemeGeldi(b.o, { is: "g1", baslik: "V", sahneler: [], resimler: [], notlar: [], dersler: ["el.0"] });
  assert.deepEqual(b.json("inceleme").videolar.find((v) => v.is === "g1").k, { el: [1] });

  const kapali = kur(temel({ inceleme: { videolar: [], dersler: {}, tutan: {}, ogren: false } }));
  const k = await kapali.dokun("/kusur g1 el 1");
  assert.match(k.text, /öğrenme kapalı/);
  assert.ok(komutlar(k).includes("/inceleme ogren"));
});

test("video fikri ve sohbet kusur sayılmaz", async () => {
  for (const soz of ["tek kolu olan bir adamın hikâyesi", "ikinci sahnede kolu bozuk robot tamir edilsin"]) {
    const b = kur();
    await b.yaz(soz);
    assert.equal(b.json("inceleme"), null, soz);
  }
});
