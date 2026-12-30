// Para kazanma yolu: sınırlar YouTube'un yazdığı gibi, eksik izinde uydurma sayı yok, basamak haberi bir kez.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { basamaklar, DEGISIM, gecilen, gunlukOlcum, hedefZamanlayici, kazancSatiri } from "../video/telegram/hedef.js";

const worker = (await import("../video/telegram/cloudflare_worker.js")).default;
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const GUN = 86400000;
const gunu = (n) => new Date(Date.now() + 3 * 3600000 - n * GUN).toISOString().slice(0, 10);

/** izlenme, dakika: rapor satırları; null ise izin yok. */
function kur({ abone = 320, izlenme = [["shorts", 410000], ["videoOnDemand", 900]], dakika = [["shorts", 90000], ["videoOnDemand", 720]], engaged = true, video = 4, kv = {}, kanal = true, yazarVar = false } = {}) {
  const yazar = [];
  const store = new Map(Object.entries(kv)), tg = [], sorgular = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", YOUTUBE_CLIENT_ID: "a", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "c",
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) },
  };
  const durum = { izlenme, dakika, abone };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (url.includes("api.telegram.org")) tg.push(JSON.parse(init.body || "{}"));
    else if (url.includes("oauth2")) return Response.json({ access_token: "tok" });
    else if (url.includes("youtubeanalytics")) {
      const q = new URL(url).searchParams;
      sorgular.push(q);
      if (!durum.izlenme) return Response.json({}, { status: 403 });
      if (q.get("metrics") === "engagedViews" && !engaged) return Response.json({}, { status: 400 });
      return Response.json({ rows: q.get("metrics") === "estimatedMinutesWatched" ? durum.dakika : durum.izlenme });
    } else if (url.includes("/channels")) return Response.json(kanal ? { items: [{ id: "UCkanal", statistics: { subscriberCount: String(durum.abone), viewCount: "500000", videoCount: "40" }, contentDetails: { relatedPlaylists: { uploads: "UUkanal" } } }] } : {});
    else if (url.includes("playlistItems")) return Response.json({ items: Array.from({ length: video + 1 }, (_, i) => ({ contentDetails: { videoId: `v${i}` } })) });
    else if (url.includes("/videos")) return Response.json({ items: Array.from({ length: video + 1 }, (_, i) => ({ id: `v${i}`, status: { privacyStatus: "public" }, snippet: { publishedAt: new Date(Date.now() - (i < video ? i + 1 : 200) * GUN).toISOString() } })) });
    return Response.json({ ok: true, result: { message_id: 9 } });
  };
  const son = () => tg.filter((m) => m.text).at(-1);
  return {
    store, tg, son, sorgular, durum, yazar,
    dokun: async (data) => {
      let p;
      await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }) }), env, { waitUntil: (x) => (p = x) });
      await p;
    },
    kayit: () => JSON.parse(store.get("hedef")),
    o: { env, chatId: 42, messageId: null, a: { kvGet: (e, k, v = null, tur) => env.CHAT_MEMORY.get(k, tur).then((x) => x ?? v), ytAccessToken: async () => "tok", yazaraVer: async (_e, ad, is) => (yazar.push([ad, is]), Boolean(yazarVar)), tgRender: async (_t, _c, _m, text, reply_markup) => tg.push({ text, reply_markup }), tgCall: async (_t, _m, g) => tg.push(g) } },
  };
}

test("reklam geliri sınırı 1 Şubat 2027'de iki katına çıkar, ilk basamak değişmez", () => {
  const [once, sonra] = [basamaklar(DEGISIM - 1), basamaklar(DEGISIM)];
  assert.deepEqual([once[1].shorts, once[1].saat, sonra[1].shorts, sonra[1].saat], [1e7, 4000, 2e7, 8000]);
  assert.deepEqual(once[0], sonra[0]);
  const h = { abone: 1500, video: 3, shorts: 0, saat: 4500 };
  assert.deepEqual([gecilen(h, DEGISIM - 1), gecilen(h, DEGISIM)], [2, 1]);
  assert.equal(gecilen({ ...h, video: 2 }, DEGISIM - 1), 1, "yalnız ikincisinin şartı tutuyor"); // birincide üç yeni video da istenir
  assert.equal(gecilen({ abone: 499, video: 9, shorts: 9e9, saat: 9e9 }), 0);
});

test("ekran kalanı, kısa yolu ve günde gereken izlenmeyi söyler; Shorts süresi saate sayılmaz", async ({ mock }) => {
  mock.timers.enable({ apis: ["Date"], now: DEGISIM - 20 * GUN });
  const gunluk = [30, 7, 0].map((n) => ({ gun: gunu(n), abone: 320 - n * 6, izlenme: 500000 - n * 9000 }));
  const b = kur({ kv: { kanal_gunluk: JSON.stringify(gunluk) } });
  await b.dokun("/kazanc");
  const t = b.son().text;
  assert.match(t, /<b>320<\/b> \/ 500 abone\n▰+▱+ %64 • bu hızla yaklaşık 30 gün/);
  assert.match(t, /✅ Son 90 günde 3 video/);
  assert.match(t, /<b>410\.000<\/b> \/ 3\.000\.000 Shorts izlenmesi/);
  assert.match(t, /<b>12<\/b> \/ 3\.000 saat/);
  assert.match(t, /Kısa yolun Shorts: günde <b>33\.334<\/b> izlenme gerekiyor, son 7 günde günde 9\.000 aldın/);
  assert.match(t, /1 Şubat 2027'den sonra/);
  assert.equal(b.son().reply_markup.inline_keyboard[0][0].url, "https://studio.youtube.com/channel/UCkanal/monetization");
  const n = b.sorgular.length;
  await b.dokun("/kazanc");
  assert.equal(b.sorgular.length, n, "taze ölçüm yeniden sorulmaz");
  await b.dokun("/kazanc yenile");
  assert.ok(b.sorgular.length > n);
  assert.match(await kazancSatiri(b.o), /1\. basamağı: <b>%13</);
  // Sınır değişince uyarı kalkar, yeni sınır yazılır
  assert.match(b.son().text, /10\.000\.000 Shorts izlenmesi ya da 4\.000 saat/);
  mock.timers.setTime(DEGISIM + GUN);
  await b.dokun("/kazanc yenile");
  assert.match(b.son().text, /20\.000\.000 Shorts izlenmesi ya da 8\.000 saat/);
  assert.doesNotMatch(b.son().text, /1 Şubat 2027'den sonra/);
});

test("alanı eksik ya da bozuk günlük kayıt atlanır, ekranda NaN çıkmaz", async () => {
  const saglam = { gun: gunu(60), abone: 1, izlenme: 200000 };
  for (const bozuk of [{ gun: gunu(70), abone: 1 }, { gun: gunu(70), izlenme: 1 }, { abone: 1, izlenme: 1 }, { gun: "3 < 5", abone: 1, izlenme: 1 }, null]) {
    const b = kur({ izlenme: null, kv: { kanal_gunluk: JSON.stringify([bozuk, saglam, { gun: gunu(7), abone: 300 }]) } });
    await b.dokun("/kazanc");
    assert.match(b.son().text, /<b>300\.000<\/b> \/ 3\.000\.000 izlenme/, JSON.stringify(bozuk));
    assert.doesNotMatch(b.son().text, /NaN|undefined/);
  }
});

test("rapor izni yoksa yaklaşık olduğu yazılır ve izin düğmesi çıkar; bir günlük kesintide eski rapor durur", async () => {
  const kv = { kanal_gunluk: JSON.stringify([{ gun: gunu(60), abone: 1, izlenme: 200000 }]) };
  const bagla = (x) => x.son().reply_markup.inline_keyboard.flat().some((d) => d.callback_data === "/youtube_bagla");
  const b = kur({ izlenme: null, kv: { ...kv, koc: JSON.stringify({ ts: 1, hata: "izin", videolar: {} }) } });
  await b.dokun("/kazanc");
  assert.match(b.son().text, /<b>300\.000<\/b> \/ 3\.000\.000 izlenme[^]*yaklaşık hesaplandı/);
  assert.ok(bagla(b));
  const nedensiz = kur({ izlenme: null, kv: { ...kv, koc: JSON.stringify({ ts: 1, hata: "403", videolar: {} }) } });
  await nedensiz.dokun("/kazanc");
  assert.match(nedensiz.son().text, /yaklaşık hesaplandı/);
  assert.ok(!bagla(nedensiz), "nedeni bilinmeyen redde yeniden bağlama istenmez");
  const c = kur({ engaged: false });
  await c.dokun("/kazanc");
  assert.equal(c.kayit().shorts, 410000);
  c.durum.izlenme = null;
  await c.dokun("/kazanc yenile");
  assert.deepEqual([c.kayit().shorts, c.kayit().yaklasik], [410000, undefined]);
  c.store.set("hedef", JSON.stringify({ ...c.kayit(), rapor: Date.now() - 4 * GUN }));
  await c.dokun("/kazanc yenile");
  assert.equal(c.kayit().yaklasik, true);
});

test("basamak geçilince bir kez haber gelir, günde bir ölçülür", async () => {
  const b = kur({ abone: 480, izlenme: [["SHORTS", 3200000]] });
  await hedefZamanlayici(b.o);
  assert.deepEqual([b.tg.length, b.kayit().basamak], [0, 0]);
  const dun = () => b.store.set("hedef", JSON.stringify({ ...b.kayit(), ts: Date.now() - GUN }));
  const n = b.sorgular.length;
  await hedefZamanlayici(b.o);
  assert.equal(b.sorgular.length, n);
  b.durum.abone = 510;
  dun();
  await hedefZamanlayici(b.o);
  assert.match(b.son().text, /İLK BASAMAĞINI GEÇTİN/);
  dun();
  await hedefZamanlayici(b.o);
  assert.equal(b.tg.length, 1, "aynı basamak ikinci kez yazılmaz");
  await b.dokun("/kazanc");
  assert.match(b.son().text, /✅ <b>1\. basamak tamam[^]*2\. basamak: reklam geliri<\/b>\n👥 <b>510<\/b> \/ 1\.000/);
});

test("ölçümü zamanlayıcı değil yazar yapar", async () => {
  const b = kur({ yazarVar: true });
  await hedefZamanlayici(b.o);
  assert.deepEqual([b.yazar, b.sorgular.length], [[["kazanc", { kazanc: true }]], 0]);
  await gunlukOlcum(b.o);
  await hedefZamanlayici(b.o);
  assert.equal(b.yazar.length, 1, "bugün ölçüldü");
});

test("YouTube okunamazsa ekran bunu söyler, kayıt bozulmaz", async () => {
  const b = kur({ kanal: false });
  await b.dokun("/kazanc");
  assert.match(b.son().text, /şu an alınamadı/);
  assert.equal(b.store.has("hedef"), false);
  await hedefZamanlayici(b.o);
  assert.equal(b.store.has("hedef"), false);
});
