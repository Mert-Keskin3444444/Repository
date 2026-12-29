// Dış nöbetçi: bot susunca Mert'e o yazar. Bot, Telegram ve GitHub sahte.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { nesneTaklit } from "./nesne_taklit.mjs";

const { default: nobetci, Nabiz } = await import("../video/nobetci/nobetci_worker.js");
const { disNobetKimligi } = await import("../video/telegram/nobetci.js");
const DK = 60000;

const kur = (t) => (t.mock.timers.enable({ apis: ["Date"], now: Date.parse("2026-12-30T09:08:00Z") }), kur2(t, "gh"));
function kur2(t, github) {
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
    const { event_type, client_payload } = JSON.parse(body);
    b.olay.push([headers.Authorization, event_type, client_payload.neden]);
    return new Response(null, { status: b.ghKod || 204 });
  };
  /** Beş dakikalık bakış ve kusur görülünce arada kurulan birer dakikalık bakışlar. */
  b.bak = async (kac = 1) => {
    for (let i = 0; i < kac; i++) {
      t.mock.timers.setTime((b.son = (b.son ?? Date.now()) + 5 * DK));
      if (b.canli) b.nobet = Date.now();
      await nobetci.scheduled({}, env);
      for (let dk = 1; dk < 5 && env.NABIZ.bekleyen(); dk++) (t.mock.timers.setTime(b.son + dk * DK), await env.NABIZ.adim());
    }
  };
  b.canli = true;
  return b;
}

const COKTU = () => new Response("", { status: 500 });

test("sağlam bot için hiçbir şey yazılmaz, bir dakikalık aksamada da susulur", async (t) => {
  const b = kur(t);
  await b.bak(4);
  const saglam = b.saglik;
  let kez = 0;
  b.saglik = () => (++kez > 2 ? saglam() : COKTU());
  await b.bak(4);
  assert.deepEqual([b.tg.length, b.olay.length, b.tur], [0, 1, 0], "uyandırıcı ilk bakışta çağrılır, önce o da bakar");
});

test("kapanan bot ilk bakışta uyandırılır, iki dakikada Mert'e yazılır, uyanınca kaç dakika kapalı kaldığı söylenir", async (t) => {
  const b = kur(t);
  await b.bak();
  const saglam = b.saglik;
  b.saglik = COKTU;
  b.kimlik = null; // çöken bot kimlik de veremez: saklanan kullanılır
  await b.bak();
  assert.deepEqual(b.olay, [["Bearer gh", "bot-uyandir", "hata"]]);
  assert.equal(b.tg.length, 1);
  assert.match(b.tg[0].text, /BOT KAPANDI \(HTTP 500\)[\s\S]*şimdi uyandırıyorum/);
  assert.equal(b.tg[0].chat_id, "7");
  await b.bak();
  b.saglik = saglam;
  await b.bak(3);
  assert.deepEqual([b.tg.length, b.olay.length, b.tur], [2, 1, 0]);
  assert.match(b.tg[1].text, /BOT UYANDI\n10 dakika kapalı kaldı/);
});

test("yarım saatte uyanmayan bot için Mert'e elle açma yolu yazılır; uyandırıcı seyrelerek çağrılır, haber günde bir yinelenir", async (t) => {
  const b = kur(t);
  await b.bak();
  b.saglik = () => { throw new Error("çöktü"); };
  await b.bak(6);
  assert.equal(b.tg.length, 1);
  await b.bak(6);
  assert.equal(b.tg.length, 2);
  assert.match(b.tg[1].text, /UYANDIRAMADIM[\s\S]*30 dakikadır kapalı[\s\S]*Rollback/);
  assert.ok(b.tg.flatMap((m) => m.reply_markup.inline_keyboard.flat()).every((d) => d.url.startsWith("https://") && !d.callback_data), "kapalı botun düğmesi çalışmaz, yalnız bağlantı");
  assert.equal(b.olay.length, 6, "ilk saatte on dakikada bir");
  await b.bak(23 * 12);
  assert.ok(b.olay.length <= 6 + 24, String(b.olay.length));
  assert.equal(b.tg.length, 2);
  await b.bak(12);
  assert.equal(b.tg.length, 3, "sürerse günde bir");
});

test("Telegram'a ulaşılamazsa haber sonraki bakışa kalır; GitHub çağrıyı almazsa Mert'e elle başlatma düğmesi gider ve yeniden denenir", async (t) => {
  const b = kur(t);
  await b.bak();
  const saglam = b.saglik;
  b.saglik = () => Response.json({ ok: false });
  b.ghKod = 401;
  b.tgAcik = false;
  await b.bak(2);
  b.tgAcik = true;
  await b.bak();
  assert.equal(b.tg.length, 1);
  assert.match(b.tg[0].text, /anahtarı geçersiz[\s\S]*elle başlat/);
  assert.match(b.tg[0].reply_markup.inline_keyboard[0][0].url, /bot_uyandir\.yml$/);
  assert.ok(b.olay.length >= 5, "alınmayan çağrı her bakışta yinelenir");
  b.tgAcik = false;
  b.saglik = saglam;
  await b.bak(2);
  b.tgAcik = true;
  await b.bak(2);
  assert.deepEqual([b.tg.length, /UYANDI/.test(b.tg[1].text)], [2, true], "uyandığı da kaybolmaz");
  const c = kur2(t, "");
  await c.bak();
  c.saglik = COKTU;
  await c.bak();
  assert.deepEqual([c.tg.length, c.olay.length], [1, 0]);
});

test("zamanlayıcısı duran botun turlarını nöbetçi çeyrek saatte bir yaptırır, zamanlayıcıyı kurdurur; tur da olmuyorsa haber verir", async (t) => {
  const b = kur(t);
  await b.bak();
  b.canli = false;
  await b.bak(24);
  assert.ok(b.tur > 0 && b.tg.length === 0, "Mert rahatsız edilmez");
  assert.deepEqual(b.olay, [["Bearer gh", "bot-uyandir", "zaman"]]);
  const once = b.tur;
  await b.bak(12);
  assert.equal(b.tur, once + 4, "saatte dört tur");
  b.turOlur = false;
  await b.bak(24);
  assert.equal(b.tg.length, 1);
  assert.match(b.tg[0].text, /ZAMANLAYICISI DURDU/);
  // Ardından bot büsbütün çökerse bu ayrı bir haberdir.
  b.saglik = COKTU;
  await b.bak();
  assert.match(b.tg.at(-1).text, /BOT KAPANDI/);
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

test("nöbetçi botun gerçek yanıtını okur: turu yapılan bot sağlam, turları duran botun zamanlayıcısı durmuş sayılır", async (t) => {
  const b = kur(t);
  b.canli = false;
  b.turOlur = false;
  const { default: bot } = await import("../video/telegram/cloudflare_worker.js");
  const ham = { TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "7", CHAT_MEMORY: { get: async (k, o) => (k === "nobetci" ? ((o?.type || o) === "json" ? { ts: b.nobet } : JSON.stringify({ ts: b.nobet })) : null), put: async () => {} } };
  b.saglik = () => bot.fetch(new Request("https://bot/saglik"), ham, {});
  await b.bak(3);
  assert.deepEqual([b.tg.length, b.tur], [0, 0]);
  b.nobet = Date.now() - 5 * 3600000;
  await b.bak(6);
  assert.ok(b.tur > 0, "turları nöbetçi yaptırır");
  assert.ok(b.olay.some(([, , neden]) => neden === "zaman"));
  assert.match(b.tg[0].text, /ZAMANLAYICISI DURDU/);
});
