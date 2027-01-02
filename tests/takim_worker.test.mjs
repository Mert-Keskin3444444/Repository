// Ayar takımları: yalnız görünüş ve ses saklanır, Mert dokunmadan hiçbir ayar değişmez, takım bağlı değilken otomatik üretim eskisiyle aynıdır.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { acikAyarlar, VIDEO_AYAR } from "../video/telegram/ayar.js";
import { DENEME_KONUSU, ISTEM, takimliAyar, uretimTakimi } from "../video/telegram/takim.js";

const { default: worker } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const KORKU = { id: "korku01", ad: "Gece Korku", a: { anlatici: "korku", sure: "20", res: "1080p60" }, tarz: "korku" };

function kur(kv = {}) {
  const store = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)])), tg = [], yazilan = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G",
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => { yazilan.push(k); store.set(k, v); },
      delete: async (k) => { yazilan.push(k); store.delete(k); },
    },
  };
  globalThis.fetch = async (url, init = {}) => {
    if (String(url).includes("api.telegram.org")) { tg.push({ metod: String(url).split("/").pop(), ...JSON.parse(init.body || "{}") }); return Response.json({ ok: true, result: { message_id: 900 } }); }
    return Response.json({});
  };
  const yolla = async (govde) => { let p; await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(govde) }), env, { waitUntil: (x) => (p = x) }); await p; };
  const son = () => tg.filter((m) => m.text).at(-1);
  const kvGet = async (_, k, v = null, tip) => (await env.CHAT_MEMORY.get(k, tip)) ?? v;
  return {
    env, tg, store, yazilan, son, kvGet, json: (k) => JSON.parse(store.get(k) || "null"),
    ayarlar: () => yazilan.filter((k) => k.startsWith("wiz_") || k === "yt_upload_mode" || k === "otopilot"),
    yaz: (text, istem) => yolla({ message: { message_id: 8, text, from: { id: 42 }, chat: { id: 42 }, ...(istem ? { reply_to_message: { text: istem, from: { is_bot: true } } } : {}) } }),
    dokun: (data) => yolla({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    tuslar: () => (son().reply_markup?.inline_keyboard || []).flat().map((t) => t.callback_data),
  };
}

test("hazır takım eklemek ayarı değiştirmez, geçmek değiştirir; tarzında konu önerir", async () => {
  const b = kur();
  await b.dokun("/takim");
  assert.ok(["korku", "masal", "belgesel"].every((k) => b.tuslar().includes(`/takim hazir ${k}`)));
  assert.equal(b.json("takimlar"), null);
  await b.dokun("/takim hazir korku");
  const [t] = b.json("takimlar");
  assert.deepEqual([t.ad, t.tarz, b.ayarlar().length], ["Gece Korku", "korku", 0]);
  await b.dokun("/takim hazir korku"); // iki kez basmak ikinci takım yaratmaz
  assert.equal(b.json("takimlar").length, 1);
  await b.dokun(`/takim gec ${t.id}`);
  assert.deepEqual([b.store.get("wiz_anlatici"), b.ayarlar()], ["korku", ["wiz_anlatici"]]);
  assert.ok(b.tuslar().includes("/uret_tarz korku"));
  assert.match(b.son().text, /✅ <b>Gece Korku<\/b>:/);
});

test("adla kaydedilir, aynı ad yenilenir, sekizden fazlası olmaz; yalnız görünüş ve ses saklanır", async () => {
  const b = kur({ wiz_res: "4K60", wiz_muzik: "yok", yt_upload_mode: "auto" });
  await b.dokun("/takim yaz");
  assert.ok(b.son().text.startsWith(ISTEM));
  await b.yaz("  <Bayram>   Özel ", b.son().text);
  assert.deepEqual(Object.keys(b.json("takimlar")[0].a), acikAyarlar().map(([k]) => k));
  assert.deepEqual([b.json("takimlar")[0].ad, b.json("takimlar")[0].a.res, b.json("takimlar")[0].a.muzik], ["<Bayram> Özel", "4K60", "yok"]);
  assert.match(b.son().text, /&lt;Bayram&gt; Özel/);
  b.store.set("wiz_res", "1080p60");
  await b.yaz("BAYRAM özel", ISTEM);
  assert.deepEqual(b.json("takimlar").map((t) => t.a.res), ["1080p60"]);
  b.store.set("takimlar", JSON.stringify(Array.from({ length: 8 }, (_, i) => ({ ...KORKU, id: `takim0${i}`, ad: `Takım ${i}` }))));
  await b.yaz("Dokuzuncu", ISTEM);
  assert.equal(b.json("takimlar").length, 8);
  assert.match(b.son().text, /En çok 8 takım/);
});

test("sonradan eklenen açılış ayarı da takıma girer; eski takım videoyu düz açar", async () => {
  const b = kur({ wiz_acilis: "ac", takimlar: [KORKU] });
  await b.yaz("Sonlu", ISTEM);
  const t = b.json("takimlar").at(-1);
  assert.equal(t.a.acilis, "ac");
  await b.dokun("/takim gec korku01"); // açılış ayarı çıkmadan önce kaydedilmiş takım
  assert.notEqual(b.store.get("wiz_acilis"), "ac");
  await b.dokun(`/takim gec ${t.id}`);
  assert.equal(b.store.get("wiz_acilis"), "ac");
});

test("yazıyla geçilir ve kaydedilir; başka anlamdaki söze karışmaz", async () => {
  const b = kur({ takimlar: [KORKU, { id: "masal01", ad: "Çocuk Masalı", a: {} }] });
  await b.yaz("korku takımına geç");
  assert.deepEqual([b.store.get("wiz_anlatici"), b.store.get("wiz_sure"), b.store.get("wiz_res")], ["korku", "20", "1080p60"]);
  await b.yaz("bunu masal diye kaydet");
  assert.equal(b.json("takimlar").at(-1).ad, "masal");
  assert.equal(b.json("takimlar").at(-1).a.anlatici, "korku");
  const once = b.store.get("takimlar");
  b.yazilan.length = 0;
  for (const soz of ["bunu fikir diye kaydet", "Fenerbahçe takımına geç"]) await b.yaz(soz);
  assert.deepEqual([b.store.get("takimlar"), b.ayarlar()], [once, []]);
});

test("tablodan ya da tarzlardan kalkan değer varsayılana döner", async () => {
  const b = kur({ takimlar: [{ id: "eski001", ad: "Eski", a: { anlatici: "kaldirildi", res: "8K", sure: "25" }, tarz: "olmayan" }], wiz_anlatici: "korku" });
  await b.dokun("/takim ac eski001");
  assert.match(b.son().text, /Tarz: <b>serbest<\/b>/);
  await b.dokun("/takim gec eski001");
  assert.deepEqual([b.store.get("wiz_anlatici"), b.store.get("wiz_sure"), b.store.get("wiz_res")], ["oto", "25", undefined]);
  assert.ok(!b.tuslar().some((k) => k.startsWith("/uret_tarz")));
});

test("tarz seçilir, takım yenilenir ve silinir; ayarlar yerinde kalır", async () => {
  const b = kur({ takimlar: [KORKU] });
  await b.dokun("/takim tarz korku01 cizgi");
  assert.ok(b.tuslar().includes("/takim koy korku01 anime"));
  await b.dokun("/takim koy korku01 anime");
  assert.equal(b.json("takimlar")[0].tarz, "anime");
  await b.dokun("/takim koy korku01 yok");
  assert.ok(!("tarz" in b.json("takimlar")[0]));
  await b.dokun("/takim yenile korku01");
  assert.equal(b.json("takimlar")[0].a.anlatici, VIDEO_AYAR.anlatici.varsayilan);
  await b.dokun("/takim sil korku01");
  assert.deepEqual([b.json("takimlar"), b.ayarlar()], [[], []]);
  await b.dokun("/takim gec korku01");
  assert.match(b.son().text, /artık yok/);
});

test("otopilota bağlanır ve çözülür; bağlı değilken ayar aynen kalır, elle başlatma bağı siler", async () => {
  const b = kur({ takimlar: [KORKU], otopilot: { acik: false } });
  await b.dokun("/otopilot takim");
  assert.ok(b.tuslar().includes("/otopilot takim korku01"));
  await b.dokun("/otopilot takim korku01");
  assert.deepEqual([b.json("otopilot").takim, b.json("otopilot").acik], ["korku01", false]);
  assert.match(b.son().text, /Ayar takımı:<\/b> Gece Korku/);
  await b.dokun("/otopilot takim olmayan");
  assert.equal(b.json("otopilot").takim, "korku01");

  const ayar = { sure: 15, sahne: 3, res: "720p60", anlatici: "oto" }, o = { env: b.env, a: { kvGet: b.kvGet } };
  assert.equal(await takimliAyar(b.env, b.kvGet, ayar), ayar); // otopilot daha başlatmadı
  await uretimTakimi(o, "korku01");
  const t = await takimliAyar(b.env, b.kvGet, ayar);
  assert.deepEqual([t.sure, t.sahne, t.res, t.anlatici, t.takimTarz], [20, 4, "1080p60", "korku", "korku"]);
  await b.dokun("/otofabrika ac 1");
  assert.equal(b.store.get("otofabrika_takim"), undefined);
  await uretimTakimi(o, "korku01");
  await b.dokun("/takim sil korku01");
  assert.equal(await takimliAyar(b.env, b.kvGet, ayar), ayar); // silinen takım
  await b.dokun("/otopilot takim yok");
  assert.equal(b.json("otopilot").takim, "");
});

test("84. paket: aynı podda arka arkaya çizilen iki deneme filmi ayrı tarzdadır, tek tarz eskisi gibidir", async () => {
  const ayar = { sure: 20, sahne: 4, res: "1080p60", anlatici: "oto" };
  const tarz = async (id, kalan) => { const b = kur({ otofabrika_takim: id, ...(kalan === undefined ? {} : { otofabrika_kalan: String(kalan) }) }), t = await takimliAyar(b.env, b.kvGet, ayar); return [t.takimTarz, t.deneme, t.sure]; };
  const MACERA = DENEME_KONUSU.macera, TARIH = DENEME_KONUSU.tarih;
  assert.deepEqual(await tarz("deneme:macera,tarih", 2), ["macera", MACERA, 15]);
  assert.deepEqual(await tarz("deneme:macera,tarih", 1), ["tarih", TARIH, 15]);
  assert.deepEqual(await tarz("deneme:macera,tarih", 0), ["tarih", TARIH, 15]);
  assert.deepEqual(await tarz("deneme:macera,tarih"), ["tarih", TARIH, 15]);
  assert.deepEqual(await tarz("deneme:macera, tarih", 5), ["macera", MACERA, 15]);
  for (const kalan of [0, 1, 2]) assert.deepEqual(await tarz("deneme:duygu", kalan), ["duygu", DENEME_KONUSU.duygu, 15]);
  assert.deepEqual(await tarz("deneme:macera,", 2), ["macera", MACERA, 15]);
  const b = kur({ otofabrika_takim: "deneme:" });
  assert.equal(await takimliAyar(b.env, b.kvGet, ayar), ayar);
});
