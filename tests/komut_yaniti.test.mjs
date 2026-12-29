// Yazılan ya da dokunulan hiçbir komut yanıtsız kalmaz: eksik, fazla ya da yanlış yazılsa da bot bir şey söyler, ekranda "undefined" görünmez.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { readFileSync, readdirSync } from "node:fs";
import { test } from "node:test";
import { ornekDis, ornekKayit } from "../tools/onarim/ornek.mjs";

const { default: worker } = await import("../video/telegram/cloudflare_worker.js");
const BOT = "123456:TELEGRAM-ANAHTARI", MERT = 987654321, KLASOR = new URL("../video/telegram/", import.meta.url);
const imza = createHmac("sha256", BOT).update("mert-engine-webhook-v1").digest("hex");
const kod = readdirSync(KLASOR).filter((f) => f.endsWith(".js")).map((f) => readFileSync(new URL(f, KLASOR), "utf8")).join("\n");
const KOMUTLAR = [...new Set([...kod.matchAll(/["`]\+?(\/[a-z_]{2,})[ "`$]/g)].map((m) => m[1]))].filter((k) => !/^\/(mnt|workspace|tmp|root)$/.test(k)).sort();

/** Botun bu mesaja ya da dokunuşa verdiği yanıtlar; dışarıya gerçek istek çıkmaz. */
async function yanitlar(kayit, update, yazma = null) {
  const store = new Map(Object.entries(kayit).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)])), tg = [], bitecek = [];
  const env = {
    TELEGRAM_BOT_TOKEN: BOT, TELEGRAM_USER_ID: String(MERT), RUNPOD_API_KEY: "r", GITHUB_TOKEN: "g", YOUTUBE_CLIENT_ID: "y", YOUTUBE_CLIENT_SECRET: "y", YOUTUBE_REFRESH_TOKEN: "y",
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => { if (yazma) throw new Error(yazma); store.set(k, String(v)); }, delete: async (k) => void store.delete(k),
      list: async ({ prefix = "" } = {}) => ({ keys: [...store.keys()].filter((k) => k.startsWith(prefix)).map((name) => ({ name })), list_complete: true }),
    },
  };
  globalThis.fetch = async (url, ek = {}) => {
    url = String(url);
    if (url.includes("api.telegram.org")) return tg.push({ metod: url.split("/").pop(), ...(typeof ek.body === "string" ? JSON.parse(ek.body) : {}) }), Response.json({ ok: true, result: { message_id: 900 } });
    return new Response(ornekDis().find((y) => y.url === url.split("?")[0] && y.metot === (ek.method || "GET"))?.govde ?? "{}", { status: 200 });
  };
  await worker.fetch(new Request("https://w/", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": imza }, body: JSON.stringify({ update_id: 1, ...update }) }), env, { waitUntil: (p) => bitecek.push(p) });
  await Promise.all(bitecek);
  return tg.filter((x) => /^(send|edit)/.test(x.metod) || (x.metod === "answerCallbackQuery" && x.text));
}

/** Her komut yazılarak ve dokunularak denenir; yanıtsız kalanlar ve yanıtında bozuk geçenler. */
async function kusurlular(kayitlar, ekler, bozuk, yazma) {
  const kusurlu = [], kisi = { from: { id: MERT }, chat: { id: MERT } }, gunluk = console.error;
  console.error = () => {};
  try {
    for (const kayit of kayitlar) for (const komut of KOMUTLAR) for (const ek of ekler) {
      const text = komut + ek;
      for (const update of [{ message: { message_id: 8, text, ...kisi } }, { callback_query: { id: "q", data: text, from: kisi.from, message: { message_id: 8, chat: kisi.chat, text: "ekran" } } }]) {
        const gelen = await yanitlar(kayit, update, yazma), metin = gelen.map((x) => x.text || x.caption || "").join("\n");
        if (!gelen.length || bozuk.test(metin)) kusurlu.push(`${text} (${update.message ? "yazıldı" : "dokunuldu"}): ${metin.slice(0, 120) || "yanıt yok"}`);
      }
    }
  } finally { console.error = gunluk; }
  return kusurlu;
}

test("hiçbir komut yanıtsız kalmaz, ekranda bozuk değer görünmez", async () => {
  assert.ok(KOMUTLAR.length > 140 && KOMUTLAR.includes("/kapak_sec"), String(KOMUTLAR.length));
  assert.deepEqual(await kusurlular([ornekKayit(), {}], ["", " x", " 9", " abcdefghijk"], /undefined|NaN|\[object|\bnull\b/), []);
});

test("günlük kayıt hakkı dolunca da her komut yanıtlanır, nedeni Türkçe yazar", async () => {
  assert.deepEqual(await kusurlular([ornekKayit()], ["", " 1"], /\bKV\b/, "KV put() limit exceeded for the day."), []);
  const [m] = await yanitlar(ornekKayit(), { message: { message_id: 8, text: "/evrim x", from: { id: MERT }, chat: { id: MERT } } }, "KV put() limit exceeded for the day.");
  assert.match(m.text, /bugünkü ücretsiz kayıt hakkı doldu, gece 03:00'te/);
});
