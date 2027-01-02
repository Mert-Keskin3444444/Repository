// Dünyaya aç: yayına giren video bir kez çevrilir, var olan çeviri ve etiketler silinmez, YouTube'un günlük hakkı bitirilmez.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { ceviriZamanlayici, cumleler, srtYaz } from "../video/telegram/ceviri.js";
import { gecmisDurumu, gecmiseYaz } from "../video/telegram/panel.js";
import { nesneTaklit } from "./nesne_taklit.mjs";

const { default: worker, SenaryoYazari } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const VID = "abcdefghijk";
const SRT = "1\n00:00:00,100 --> 00:00:02,000\nKüçük robot siste\n\n2\n00:00:02,000 --> 00:00:04,500\nyalnız kaldı.\n\n3\n00:00:05,000 --> 00:00:09,000\nKapı açıldı mı?\n\n";
const DILLER = ["en", "de", "es", "fr", "ar", "pt", "ru", "ja"];
/** Yapay zekâ: başlık isteğine her dil için başlık, altyazı isteğine her dil için cümle sayısı kadar satır. */
const YAZ = (istek) => {
  const alt = istek.match(/Şu dillere çevir: (.*?)\. Her/);
  if (!alt) return Object.fromEntries(istek.match(/Diller: (.*)/)[1].split(", ").map((d) => [d, { title: `T <${d}>`, description: `D ${d}` }]));
  const n = Number(istek.match(/tam (\d+) öğelik/)[1]);
  return Object.fromEntries(alt[1].match(/\b[a-z]{2}(?= \()/g).map((d) => [d, Array.from({ length: n }, (_, i) => `${d} line ${i + 1}.`)]));
};

function kur({ yaz = YAZ, kv = {}, parcalar = [{ id: "TR", snippet: { language: "tr", trackKind: "standard" } }], cevrili = {}, video = true } = {}) {
  const store = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const b = { yaz, parcalar, video, cevrili, baslik: "Siste Kalan Robot", put: [], altyazi: [], tg: [], istek: [], yukleme: null };
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", YOUTUBE_CLIENT_ID: "a", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "c",
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) },
  };
  env.YAZAR = nesneTaklit(SenaryoYazari, env);
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (url.includes("api.telegram.org")) b.tg.push(JSON.parse(init.body || "{}"));
    else if (url.includes("oauth2")) return Response.json({ access_token: "tok" });
    else if (url.includes("groq.com")) {
      const g = JSON.parse(init.body).messages.at(-1).content;
      b.istek.push(g);
      return Response.json({ choices: [{ message: { content: JSON.stringify((await b.yaz(g)) ?? "yok") } }] });
    } else if (url.includes("/upload/youtube/v3/captions")) {
      if (b.yukleme) return Response.json({ error: { message: b.yukleme } }, { status: 403 });
      const [, meta, srt] = init.body.split("--mert-altyazi-parcasi").map((x) => x.split("\r\n\r\n")[1]);
      b.altyazi.push({ ...JSON.parse(meta).snippet, srt: srt.trim() });
      return Response.json({ id: "yeni" });
    } else if (url.includes("/captions/TR?tfmt=srt")) return new Response(SRT);
    else if (url.includes("/captions?")) return Response.json({ items: b.parcalar });
    else if (url.includes("/videos?") && init.method === "PUT") {
      const p = JSON.parse(init.body);
      b.put.push(p);
      b.baslik = p.snippet.title;
      if (p.id === VID) b.cevrili = p.localizations || b.cevrili;
      return Response.json({ id: VID });
    } else if (url.includes("/videos?")) return Response.json({ items: b.video ? [{ id: VID, snippet: { title: b.baslik, description: "Açıklama", categoryId: "24", tags: ["x", "y"] }, localizations: url.includes(VID) ? b.cevrili : {} }] : [] });
    return Response.json({ ok: true, result: { message_id: 9 } });
  };
  const yolla = async (govde) => {
    let p;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(govde) }), env, { waitUntil: (x) => (p = x) });
    await p;
  };
  const kvGet = async (_e, k, v = null, tur) => (await env.CHAT_MEMORY.get(k, tur)) ?? v;
  const yazaraVer = async (_e, ad, is) => (await env.YAZAR.get(env.YAZAR.idFromName(ad)).fetch("https://yazar/", { method: "POST", body: JSON.stringify(is) })).ok;
  return Object.assign(b, {
    store, o: { env, chatId: 42, messageId: null, a: { kvGet, yazaraVer } },
    son: () => b.tg.filter((m) => m.text).at(-1),
    json: (k) => JSON.parse(store.get(k) || "null"),
    tur: async () => { await ceviriZamanlayici(b.o); await env.YAZAR.calistir(); },
    dokun: async (data) => { await yolla({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }); await env.YAZAR.calistir(); },
    baslikYaz: async (text) => { await yolla({ update_id: Math.random(), message: { message_id: 8, text, from: { id: 42 }, chat: { id: 42 }, reply_to_message: { text: `✏️ Video başlığı • #${VID}\nYenisini yaz` } } }); await env.YAZAR.calistir(); },
  });
}
const kayit = (durum, ek = {}) => ({ id: "g1", baslik: "B", videoId: VID, durum, ts: Date.now(), ...ek });

test("altyazı cümle cümle birleşir; uzun çeviri aynı süreye bölünür", () => {
  const c = cumleler(SRT.replace(/\n/g, "\r\n"));
  assert.deepEqual(c, [{ bas: 0.1, son: 4.5, metin: "Küçük robot siste yalnız kaldı." }, { bas: 5, son: 9, metin: "Kapı açıldı mı?" }]);
  assert.deepEqual(cumleler("bozuk"), []);
  assert.equal(srtYaz(c, ["Alone.", "Did it open?"]), "1\n00:00:00,100 --> 00:00:04,500\nAlone.\n\n2\n00:00:05,000 --> 00:00:09,000\nDid it open?\n");
  const uzun = cumleler(srtYaz(c, [`${"word ".repeat(39)}end`, "x"]).replaceAll("end", "end."));
  assert.deepEqual([uzun[0].bas, uzun[0].son, uzun[0].metin.split(" ").length], [0.1, 4.5, 40]);
  const satirlar = srtYaz(c, [`${"word ".repeat(39)}end`, "x"]).split("\n").filter((x) => x.startsWith("word"));
  assert.equal(satirlar.length, 3);
  assert.ok(satirlar.every((x) => x.length > 50 && x.length < 85), satirlar.map((x) => x.length).join());
});

test("elle çeviri: 8 dilde başlık, eksik dillerde altyazı; etiketler ve ses dili durur", async () => {
  const b = kur({ cevrili: { it: { title: "Mano" } }, parcalar: [{ id: "OTO", snippet: { language: "tr", trackKind: "ASR" } }, { id: "TR", snippet: { language: "tr", trackKind: "standard" } }, { id: "EN", snippet: { language: "en-US", trackKind: "standard" } }] });
  await b.dokun(`/ceviri ${VID}`);
  const [p] = b.put;
  assert.deepEqual([p.snippet.tags, p.snippet.defaultAudioLanguage, p.snippet.title], [["x", "y"], "tr", "Siste Kalan Robot"]);
  assert.deepEqual(Object.keys(p.localizations).sort(), [...DILLER, "it"].sort());
  assert.equal(p.localizations.en.title, "T en", "YouTube < ve > kabul etmez");
  assert.deepEqual(b.altyazi.map((x) => x.language), ["es", "pt", "ar"]);
  assert.equal(b.altyazi[0].srt, "1\n00:00:00,100 --> 00:00:04,500\nes line 1.\n\n2\n00:00:05,000 --> 00:00:09,000\nes line 2.");
  assert.match(b.son().text, /Siste Kalan Robot[^]*İngilizce, Almanca[^]*Altyazı: İspanyolca, Portekizce, Arapça/);
  assert.equal(b.json("ceviri_birim").n, 50 + 50 + 200 + 3 * 400);
});

test("yayına giren video sıraya girer, yazarda bir kez çevrilir; ilki haber verilir, sonrakiler sessizdir", async () => {
  const b = kur({ kv: { uretim_gecmis: [kayit("onay")] } });
  await b.tur();
  assert.equal(b.put.length, 0);
  await gecmisDurumu(b.o, VID, "yayinda");
  await gecmisDurumu(b.o, VID, "yayinda");
  assert.equal(b.json("ceviri_sira").length, 1);
  await b.tur();
  assert.deepEqual([b.put.length, b.altyazi.length, b.json("ceviri_sira")], [1, 4, []]);
  assert.match(b.son().text, /VİDEON DÜNYAYA AÇILDI/);
  const n = b.tg.length;
  await b.tur();
  await gecmiseYaz(b.o, null, { id: "g2", message: "✅ Bitti: Yeni\nhttps://youtu.be/ABCDEFGHIJK" });
  assert.equal(b.json("ceviri_sira")[0].id, "ABCDEFGHIJK");
  await b.tur();
  assert.deepEqual([b.put.length, b.tg.length], [2, n]);
  await gecmiseYaz(b.o, null, { id: "g3", message: "Yüklendi https://youtu.be/ABCDEFGHIJ2", yayin: { videoId: "ABCDEFGHIJ2" } });
  assert.deepEqual(b.json("ceviri_sira"), [], "onay bekleyen gizli video çevrilmez");
});

test("eksik kalan yeniden denenir, var olan yinelenmez; üçüncüde bırakılır, silinen video hemen düşer", async () => {
  const b = kur({ kv: { ceviri_sira: [{ id: VID, deneme: 0 }], ceviri_tanitim: "1" }, cevrili: Object.fromEntries(DILLER.map((d) => [d, { title: d }])) });
  b.yukleme = "quota";
  for (const kalan of [1, 1, 0]) {
    b.store.delete("ceviri_birim"); // günlük hak iki videoya yeter: üçüncü deneme ertesi günün hakkıyla yapılır
    await b.tur();
    assert.equal(b.json("ceviri_sira").length, kalan);
    const n = b.istek.length;
    await b.tur();
    assert.equal(b.istek.length, n, "bekleme dolmadan yeniden denenmez");
    b.store.set("ceviri_sira", JSON.stringify(b.json("ceviri_sira").map((x) => ({ ...x, bekle: 1 }))));
  }
  assert.deepEqual([b.put.length, b.altyazi.length], [0, 0]);
  const c = kur({ kv: { ceviri_sira: [{ id: VID, deneme: 0 }] }, video: false });
  await c.tur();
  assert.deepEqual([c.json("ceviri_sira"), c.tg.length], [[], 0]);
});

test("başlık değişince çeviriler yenilenir; çevrilirken değişen başlığın üstüne eskisi yazılmaz", async () => {
  const b = kur({ kv: { ceviri_sira: [{ id: VID, deneme: 0 }], ceviri_tanitim: "1" } });
  await b.tur();
  assert.equal(b.cevrili.en.title, "T en");
  b.yaz = (g) => (g.includes("Başlık: Yeni Ad") ? Object.fromEntries(DILLER.map((d) => [d, { title: `Yeni ${d}` }])) : YAZ(g));
  await b.baslikYaz("Yeni Ad");
  assert.match(b.son().text, /değişti\. Çevirilerini de birazdan yenilerim/);
  await b.tur();
  assert.deepEqual([b.baslik, b.cevrili.en.title, b.cevrili.ja.title, b.json("ceviri_sira")], ["Yeni Ad", "Yeni en", "Yeni ja", []]);

  const c = kur({ kv: { ceviri_sira: [{ id: VID, deneme: 0 }] } });
  c.yaz = (g) => { c.baslik = "Mert'in Adı"; return YAZ(g); };
  await c.tur();
  assert.deepEqual([c.baslik, c.put.length, c.altyazi.length, c.json("ceviri_sira").length], ["Mert'in Adı", 0, 4, 1]);
  await c.baslikYaz("Çevrilmemiş Videonun Adı");
  assert.ok(!/yenilerim/.test(c.son().text));

  const d = kur({ kv: { ceviri_sira: [{ id: VID, deneme: 0 }] } }); // başlık çevrildi, altyazı sürerken Mert başlığı değiştirdi
  d.yaz = async (g) => { if (g.includes("cümle cümle") && d.baslik !== "Son Ad") await d.baslikYaz("Son Ad"); return YAZ(g); };
  await d.tur();
  assert.deepEqual(d.json("ceviri_sira"), [{ id: VID, deneme: 0, bastan: true }]);
});

test("günlük hak dolduysa ertesi güne kalır; kapatılınca sıra boşalır ve yeni video girmez", async () => {
  const gun = new Date().toLocaleDateString("en-CA", { timeZone: "America/Los_Angeles" });
  const b = kur({ kv: { ceviri_sira: [{ id: VID, deneme: 0 }], ceviri_birim: { gun, n: 4500 }, uretim_gecmis: [kayit("onay")] } });
  await b.tur();
  assert.deepEqual([b.put.length, b.json("ceviri_sira").length], [0, 1]);
  b.store.set("ceviri_birim", JSON.stringify({ gun: "2020-01-01", n: 9000 }));
  await b.dokun("/ceviri");
  assert.match(b.son().text, /DÜNYAYA AÇ[^]*Sırada 1 video/);
  await b.dokun("/ceviri oto kapat");
  assert.match(b.son().text, /Yalnız sen isteyince/);
  await gecmisDurumu(b.o, VID, "yayinda");
  await b.tur();
  assert.equal(b.put.length, 0);
  await b.dokun("/ceviri son");
  assert.equal(b.put.length, 1, "elle istenince yine çevrilir");
  await b.dokun("/ceviri oto ac");
  assert.equal(b.store.has("ceviri_kapali"), false);
});

test("yapay zekâ susarsa neden yazılır ve yeniden denenir; cümle sayısı tutmayan altyazı yüklenmez", async () => {
  const b = kur({ yaz: () => null });
  await b.dokun(`/ceviri ${VID}`);
  assert.match(b.son().text, /Çevrilemedi[^]*yapay zekâ başlığı çeviremedi/);
  assert.equal(b.son().reply_markup.inline_keyboard[0][0].callback_data, `/ceviri ${VID}`);
  const c = kur({ yaz: (g) => (g.includes("cümle cümle") ? { en: ["one"], es: ["uno", "dos"], pt: ["um", ""], ar: "x" } : YAZ(g)) });
  await c.dokun(`/ceviri ${VID}`);
  assert.deepEqual(c.altyazi.map((x) => x.language), ["es"]);
  assert.match(c.son().text, /Eksik kalan: yapay zekâ altyazının hepsini çeviremedi/);
  const d = kur({ parcalar: [] });
  await d.dokun(`/ceviri ${VID}`);
  assert.ok(!/Altyazı|Eksik/.test(d.son().text), "altyazısı olmayan eski video eksik sayılmaz");
});

test("günde altı video çıkınca hak bölünür: her videonun başlığı sekiz dile, altyazısı İngilizceye çevrilir; az video çıkan günde altyazı dört dildedir", async () => {
  const cevir = async (kac, ek = {}) => { const b = kur({ kv: { ceviri_sira: [{ id: VID, deneme: 0 }], ceviri_tanitim: "1", uretim_gecmis: Array.from({ length: kac }, (_, i) => kayit("yayinda", { id: `g${i}`, ts: Date.now() - i * 36e5 })), ...ek } }); await b.tur(); return b; };
  const alti = await cevir(6);
  assert.deepEqual([alti.put.length, alti.altyazi.map((x) => x.language), alti.json("ceviri_sira")], [1, ["en"], []]);
  assert.equal((await cevir(2)).altyazi.length, 4);
  assert.equal((await cevir(3)).altyazi.length, 3);
  // Altıncı video da aynı günün hakkına sığar; dolan hakta video ertesi güne kalır.
  const gun = new Date().toLocaleDateString("en-CA", { timeZone: "America/Los_Angeles" }), harcandi = (n) => ({ ceviri_birim: { gun, n } });
  assert.equal((await cevir(6, harcandi(5 * 700))).put.length, 1);
  assert.equal((await cevir(6, harcandi(4500))).put.length, 0);
});
