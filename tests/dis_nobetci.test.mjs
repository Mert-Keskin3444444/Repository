// Dış nöbetçi: bot susunca Mert'e o yazar. Bot, Telegram ve GitHub sahte.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { nesneTaklit } from "./nesne_taklit.mjs";

const { default: nobetci, Nabiz } = await import("../video/nobetci/nobetci_worker.js");
const { disNobetKimligi } = await import("../video/telegram/nobetci.js");
const DK = 60000;

function kur(t, { github = "gh" } = {}) {
  t.mock.timers.enable({ apis: ["Date"], now: Date.parse("2026-12-30T09:08:00Z") });
  const b = { tg: [], olay: [], tur: 0, tgAcik: true, kimlik: { token: "T", kime: "7", github }, saglik: () => Response.json({ ok: true, nobet: new Date(b.nobet).toISOString() }), nobet: Date.now() };
  const env = {
    BOT: { fetch: async () => b.saglik() },
    DIS_NOBET: {
      kimlik: async () => { if (!b.kimlik) throw new Error("çöktü"); return b.kimlik; },
      tur: async () => { b.tur++; if (b.turOlur !== false) b.nobet = Date.now(); },
    },
  };
  env.NABIZ = nesneTaklit(Nabiz, env);
  globalThis.fetch = async (url, { headers, body }) => {
    if (url.startsWith("https://api.telegram.org/botT/sendMessage")) {
      if (!b.tgAcik) throw new Error("ağ yok");
      b.tg.push(JSON.parse(body));
      return Response.json({ ok: true });
    }
    assert.equal(url, "https://api.github.com/repos/Mert-Keskin3444444/Repository/dispatches");
    b.olay.push([headers.Authorization, JSON.parse(body).event_type]);
    return new Response(null, { status: 204 });
  };
  b.bak = async (kac = 1) => { for (let i = 0; i < kac; i++) (t.mock.timers.setTime(Date.now() + 15 * DK), b.canli && (b.nobet = Date.now()), await nobetci.scheduled({}, env)); };
  b.canli = true;
  return b;
}

test("sağlam bot için hiçbir şey yazılmaz, tek aksamada da susulur", async (t) => {
  const b = kur(t);
  await b.bak(4);
  const saglam = b.saglik;
  b.saglik = () => { throw new Error("çöktü"); };
  await b.bak(2);
  b.saglik = saglam;
  await b.bak(4);
  assert.deepEqual([b.tg.length, b.olay.length, b.tur], [0, 0, 0]);
});

test("çöken bot üçüncü bakışta bir kez haber verilir, onarıcı saatte bir çağrılır, düzelince söylenir", async (t) => {
  const b = kur(t);
  await b.bak();
  const saglam = b.saglik;
  b.saglik = () => new Response("", { status: 500 });
  b.kimlik = null; // çöken bot kimlik de veremez: saklanan kullanılır
  await b.bak(2);
  assert.deepEqual([b.tg.length, b.olay.length], [0, 0]);
  await b.bak(6);
  assert.equal(b.tg.length, 1);
  assert.match(b.tg[0].text, /BOT YANIT VERMİYOR[\s\S]*HTTP 500/);
  assert.equal(b.tg[0].chat_id, "7");
  assert.ok(b.tg[0].reply_markup.inline_keyboard.flat().every((d) => d.url.startsWith("https://") && !d.callback_data), "çöken botun düğmesi çalışmaz, yalnız bağlantı");
  assert.deepEqual(b.olay, [["Bearer gh", "bot-onarim"], ["Bearer gh", "bot-onarim"]]);
  assert.equal(b.tur, 0);
  await b.bak(96);
  assert.equal(b.tg.length, 2, "sürerse günde bir");
  b.saglik = saglam;
  await b.bak(3);
  assert.deepEqual([b.tg.length, b.tg[2].text], [3, "✅ Bot yeniden çalışıyor."]);
});

test("Telegram'a ulaşılamazsa haber sonraki bakışa kalır; GitHub jetonu yoksa yalnız haber verilir", async (t) => {
  const b = kur(t, { github: "" });
  await b.bak();
  b.saglik = () => Response.json({ ok: false });
  b.tgAcik = false;
  await b.bak(4);
  b.tgAcik = true;
  await b.bak();
  assert.deepEqual([b.tg.length, b.olay.length], [1, 0]);
});

test("zamanlayıcısı duran botun turlarını nöbetçi yaptırır, Mert rahatsız edilmez; tur da olmuyorsa haber verilir", async (t) => {
  const b = kur(t);
  b.canli = false;
  await b.bak(8);
  assert.deepEqual([b.tur > 0, b.tg.length], [true, 0]);
  const once = b.tur;
  await b.bak(4);
  assert.equal(b.tur, once + 4, "duran zamanlayıcının yerine her bakışta");
  b.turOlur = false;
  await b.bak(12);
  assert.equal(b.tg.length, 1);
  assert.match(b.tg[0].text, /ZAMANLAYICISI DURDU/);
  assert.equal(b.olay.length, 0, "sürümün suçu değildir");
  // Ardından bot büsbütün çökerse bu ayrı bir haberdir.
  b.saglik = () => new Response("", { status: 500 });
  await b.bak(3);
  assert.match(b.tg.at(-1).text, /BOT YANIT VERMİYOR/);
});

test("dışarıdan ulaşılamaz: nöbetçinin adresi yoktur, kimlik yalnız servis bağlantısıyla verilir", async () => {
  assert.equal(nobetci.fetch().status, 404);
  const ayar = readFileSync(new URL("../video/nobetci/wrangler.toml", import.meta.url), "utf8");
  assert.match(ayar, /^workers_dev = false$/m);
  assert.doesNotMatch(ayar, /^routes?\b/m);
  const store = new Map();
  const ham = { TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "7", CHAT_MEMORY: { get: async (k) => store.get(k) ?? null, put: async (k, v) => void store.set(k, v) } };
  assert.deepEqual(await disNobetKimligi(ham), { token: "T", kime: "7", github: "" });
  assert.equal(store.get("dis_nobet"), new Date().toISOString().slice(0, 10));
  const { default: bot } = await import("../video/telegram/cloudflare_worker.js");
  for (const yol of ["/kimlik", "/tur", "/dis_nobet", "/saglik"]) assert.ok(!(await (await bot.fetch(new Request(`https://w${yol}`), ham, {})).text().catch(() => "")).includes('"T"'), yol);
});
