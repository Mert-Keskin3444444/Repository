// Otopilot: para harcayan tek kendiliğinden iş. Kapalıyken, sınır dolunca, bakiye yetmeyince ya da RunPod okunamayınca pod açılmamalı.
import "./ozelliksiz.mjs";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { readFileSync } from "node:fs";
import { mock, test } from "node:test";
import { nesneTaklit } from "./nesne_taklit.mjs";
import { podAcan, runpodTaklit } from "./runpod_taklit.mjs";
import { komutKodu, metindenAyar, otopilotAyari, otopilotSaati, otopilotSaatiYaz } from "../video/telegram/otopilot.js";
import { KART_SAAT } from "../video/telegram/runpod.js";

const { default: worker, SenaryoYazari } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const DK = 60000, SAAT = 60 * DK, GUN = 24 * SAAT;
const SABAH = Date.parse("2026-12-30T08:50:00+03:00");
const is = (id) => ({ id, konu: `Konu ${id}`, tarz: "anime", baslik: `Başlık ${id}`, sahne_promptlari: ["p"], seslendirmeler: ["s"], sure: 15, cozunurluk: "720p60", yayin_turu: "short" });
// Denemelerin tutarları saati 0,59 dolarlık A40 ile kuruldu: kart değişirse C hepsini yenisinin saatine taşır, d ekrandaki yazılışıdır.
const C = KART_SAAT / 0.59, d = (x) => `\\$${(x * C).toFixed(2).replace(".", "\\.")}`;
const biten = (id, yas, { usd = 0.25 * C, ...ek } = {}) => ({ id, baslik: `V ${id}`, videoId: "aaaaaaaaaaa", durum: "yayinda", dk: Math.round((usd * 60) / KART_SAAT), usd, ts: SABAH - yas, ...ek });
const POD = { id: "p1", name: "mert-engine-a40", desiredStatus: "RUNNING" };

function kur({ kv = {}, pods = [], bakiye = 10 * C, runpod: ayar = {}, env: ekEnv = {} } = {}) {
  const store = new Map(Object.entries({ uretim_gecmis: [biten("g1", GUN), biten("g2", 2 * GUN)], nobetci: { ts: SABAH + 9 * GUN, youtube: "acik" }, ...kv }).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const tg = [], runpod = [], b = { store, tg, runpod, pods, bakiye, kopuk: false };
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", YOUTUBE_CLIENT_ID: "c", YOUTUBE_CLIENT_SECRET: "s", YOUTUBE_REFRESH_TOKEN: "r", ...ekEnv,
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => void store.set(k, v),
      delete: async (k) => void store.delete(k),
    },
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (url.includes("api.telegram.org")) { tg.push({ metod: url.split("/").pop(), ...JSON.parse(init.body || "{}") }); return Response.json({ ok: true, result: { url: "https://w/", message_id: 900 } }); }
    if (url.includes("runpod.io")) return b.kopuk ? new Response("bad gateway", { status: 502 }) : runpodTaklit(url, init, runpod, { pods: b.pods, bakiye: b.bakiye, ...ayar });
    return Response.json({});
  };
  return Object.assign(b, {
    env,
    dokun: async (data) => {
      let p;
      await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }) }), env, { waitUntil: (x) => (p = x) });
      await p;
    },
    yanitla: async (istem, text) => {
      let p;
      await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify({ message: { text, from: { id: 42 }, chat: { id: 42 }, reply_to_message: { text: istem } } }) }), env, { waitUntil: (x) => (p = x) });
      await p;
    },
    zaman: () => worker.scheduled({}, env),
    json: (k) => JSON.parse(store.get(k) || "null"),
    acilan: () => runpod.filter(podAcan).length,
    haberler: () => tg.filter((m) => /^✈️ <b>OTOPİLOT<\/b>\n/.test(m.text || "")).map((m) => m.text),
    son: () => tg.filter((m) => m.text).at(-1),
  });
}
const saatle = async (is) => {
  mock.timers.enable({ apis: ["Date"], now: SABAH });
  try { await is((ms) => mock.timers.setTime(Date.now() + ms)); } finally { mock.timers.reset(); }
};
/** Bir gün boyunca zamanlayıcı 15 dakikada bir çalışır. */
const gunBoyu = async (b, ilerlet, saat = 15) => { for (let i = 0; i < saat * 4; i++) { await b.zaman(); ilerlet(15 * DK); } };
const veri = (m) => (m.reply_markup?.inline_keyboard || []).flat().map((d) => d.callback_data).filter(Boolean);
const ACIK = (ek = {}) => ({ otopilot: { acik: true, saatler: ["09:00"], kota: 2, gunluk: 5 * C, sinir: 10 * C, acildi: SABAH - 5 * GUN, ...ek } });
const metin = (m) => String(m.text || "");

test("Mert açmadıkça otopilot hiçbir zaman pod açmaz; ekranı kotayı ve parayı gösterir", () =>
  saatle(async (ilerlet) => {
    const b = kur({ kv: { uret_kuyruk: [is("a")] } });
    await b.dokun("/otopilot");
    assert.match(metin(b.son()), /⚪ kapalı[\s\S]*Her gün 09:00[\s\S]*en çok \$1\.00[\s\S]*günde yaklaşık <b>3 video<\/b>[\s\S]*bot kendiliğinden pod açmaz/);
    b.store.set("uretim_gecmis", JSON.stringify([biten("g1", GUN, { usd: 1.2 })]));
    await b.dokun("/otopilot");
    assert.match(metin(b.son()), /bir videoya yetmiyor: bir video yaklaşık \$1\.20/);
    b.store.set("uretim_gecmis", "[]");
    for (const k of ["/otopilot kota 3", "/otopilot mod araliksiz", "/otopilot gunluk 5", "/otopilot mola", "/otopilot secenek", "/otopilot yaz"]) await b.dokun(k); // yalnız ayar değişir, açılmaz
    await b.dokun("/otopilot");
    assert.match(metin(b.son()), /⚪ kapalı[\s\S]*aralıksız, gece 00-08 molalı[\s\S]*3 video, en çok \$5\.00/);
    await gunBoyu(b, ilerlet, 24);
    assert.equal(b.acilan(), 0);
    assert.equal(b.haberler().length, 0);
  }));

test("kota saatlere bölünür: önce kuyruk, eksik kalanı yeni video; ertesi gün yeniden başlar", () =>
  saatle(async (ilerlet) => {
    const b = kur({ kv: { uret_kuyruk: [is("a")] } });
    for (const k of ["/otopilot saat 18:00", "/otopilot kota 3", "/otopilot gunluk 40", "/otopilot sinir 100", "/otopilot ac"]) await b.dokun(k);
    assert.match(metin(b.son()), /🟢 açık[\s\S]*sıradaki: <b>Bugün 09:00/);
    await b.zaman(); // 08:50
    assert.equal(b.acilan(), 0);
    ilerlet(15 * DK);
    await b.zaman();
    assert.equal(b.acilan(), 1);
    assert.deepEqual([b.store.get("otofabrika_mode"), b.store.get("otofabrika_kalan")], ["on", "1"]); // 3 videonun 2'si sabah: biri kuyruktan
    assert.match(b.haberler()[0], /<b>2 video<\/b> için başladım[\s\S]*1 iş kuyruktan, 1 yeni video/);
    b.pods = [POD];
    ilerlet(15 * DK);
    await gunBoyu(b, ilerlet, 1);
    b.pods = []; // üretim bitti, pod kapandı
    b.store.set("uret_kuyruk", "[]");
    b.store.set("otofabrika_mode", "off");
    await gunBoyu(b, ilerlet, 7);
    assert.equal(b.acilan(), 1);
    await gunBoyu(b, ilerlet, 2); // 18:00
    assert.equal(b.acilan(), 2);
    assert.equal(b.store.get("otofabrika_kalan"), "1");
    assert.equal(b.json("otopilot_gun").verilen, 3);
    b.store.set("otofabrika_mode", "off");
    await gunBoyu(b, ilerlet, 14); // ertesi gün 09:00
    assert.equal(b.acilan(), 3);
  }));

test("saati geçmişken açılırsa o saat üretmez; durdurunca bekleyen de silinir", () =>
  saatle(async (ilerlet) => {
    const b = kur();
    ilerlet(2 * SAAT); // 10:50
    await b.dokun("/otopilot ac s9 k5 p3 d12345 b7"); // asistanın düğmesi bütün ayarları birlikte verir
    const { kota, gunluk, saatler, gunler, bitis } = b.json("otopilot");
    assert.deepEqual({ kota, gunluk, saatler, gunler, bitis }, { kota: 5, gunluk: 3, saatler: ["09:00"], gunler: "12345", bitis: Date.parse("2027-01-06T00:00:00+03:00") });
    assert.match(metin(b.son()), /Hafta içi 09:00[\s\S]*sıradaki: <b>Yarın 09:00/);
    await gunBoyu(b, ilerlet, 6);
    assert.equal(b.acilan(), 0);
    b.store.set("otofabrika_mode", "on");
    b.store.set("otofabrika_kalan", "2");
    await b.dokun("/otopilot kapat");
    assert.deepEqual([b.store.get("otofabrika_mode"), b.store.get("otofabrika_kalan")], ["off", "0"]);
    await gunBoyu(b, ilerlet, 24);
    assert.equal(b.acilan(), 0);
    b.store.set("otofabrika_mode", "on"); // Mert'in kendi başlattığı seri üretim, zaten kapalı otopilotun düğmesiyle durmaz
    await b.dokun("/otopilot kapat");
    assert.equal(b.store.get("otofabrika_mode"), "on");
  }));

test("video sayısını para belirler: günlük kota, 30 günlük sınır ve bakiyeden en azı", () =>
  saatle(async (ilerlet) => {
    const uretilen = async (ek) => {
      mock.timers.setTime(SABAH + 15 * DK);
      const b = kur({ ...ek, kv: { ...ACIK({ kota: 0, ...ek.otopilot }), ...ek.kv } });
      await b.zaman();
      assert.equal(b.acilan(), 1);
      return b.store.get("otofabrika_kalan");
    };
    // Video 0,25 C; podun açılışı 0,03 C ve tutarların oynama payı da sayılır.
    assert.equal(await uretilen({ otopilot: { gunluk: C } }), "3");
    assert.equal(await uretilen({ bakiye: 2 + 0.8 * C }), "2"); // hesapta en az $2 kalır
    assert.equal(await uretilen({ bakiye: 20, otopilot: { taban: 20 - C } }), "3");
    assert.equal(await uretilen({ otopilot: { sinir: C } }), "1"); // 30 günde yarısı harcanmış
    assert.equal(await uretilen({ otopilot: { sinir: 0, gunluk: 3 * C } }), "10");
    assert.equal(await uretilen({ otopilot: { kota: 2 } }), "2");
    assert.equal(await uretilen({ otopilot: { gunluk: C, saatler: ["09:00", "18:00"] } }), "2"); // para akşama da kalır
    // Tutarı çok oynayan videolarda pay büyür: ortalaması aynı olan üretimlerden bir güne daha azı sığar.
    const gecmis = (l) => ({ uretim_gecmis: l.map((usd, i) => biten(`s${i}`, GUN + i * SAAT, { usd: usd * C, dk: usd * 100 })) });
    assert.equal(await uretilen({ otopilot: { gunluk: 2 * C }, kv: gecmis([0.25, 0.25, 0.25, 0.25]) }), "7");
    assert.equal(await uretilen({ otopilot: { gunluk: 2 * C }, kv: gecmis([0.1, 0.4, 0.1, 0.4]) }), "6");
    ilerlet(0);
  }));

test("günlük para sınırı: açılış ve oynama payıyla sığmayan video yarına kalır, nedeni tek satırdır", () =>
  saatle(async (ilerlet) => {
    // İki videonun ortalaması kotaya tam sığar, podun açılışıyla sığmaz: eskiden ikisi de verilir, kota aşılırdı.
    const b = kur({ kv: { ...ACIK({ mod: "araliksiz", kota: 0, gunluk: C, sinir: 0 }), uretim_gecmis: [1, 2, 3, 4].map((i) => biten(`g${i}`, i * GUN, { usd: 0.5 * C })) } });
    ilerlet(15 * DK);
    await b.zaman();
    assert.equal(b.acilan(), 1);
    assert.equal(b.store.get("otofabrika_kalan"), "1");
    b.store.set("otofabrika_kalan", "0"); // pod videoyu çizdi, bir saate yakın açık kaldı ve kapandı
    b.store.set("otofabrika_mode", "off");
    b.pods = [POD];
    for (let i = 0; i < 4; i++) { ilerlet(15 * DK); await b.zaman(); }
    assert.equal(b.store.get("otofabrika_kalan"), "0"); // çizilen varken yenisi verilmez
    b.pods = [];
    b.store.set("uretim_gecmis", JSON.stringify([biten("yeni", 0, { ts: Date.now(), usd: 0.5 * C }), ...b.json("uretim_gecmis")]));
    ilerlet(15 * DK);
    await gunBoyu(b, ilerlet, 5);
    assert.equal(b.acilan(), 1);
    assert.equal(b.haberler().length, 2); // başlama ve durma
    assert.match(b.haberler()[1], /^✈️ <b>OTOPİLOT<\/b>\n⏸ Bugünlük durdum\. Bugünkü para kotan \$1\.00, \$\d\.\d\d harcandı\. Bir video yaklaşık \$\d\.\d\d tutar, sığmayan yarına kalır\.$/);
    ilerlet(GUN - 7 * SAAT); // ertesi gün
    await b.zaman();
    assert.equal(b.acilan(), 2);
  }));

test("bakiye, kota ve art arda hata pod açtırmaz, nedeni bir kez yazılır", () =>
  saatle(async (ilerlet) => {
    const dene = async (ek) => {
      mock.timers.setTime(SABAH + 15 * DK);
      const b = kur({ ...ek, kv: { ...ACIK(ek.otopilot), ...ek.kv } });
      await gunBoyu(b, ilerlet, 5);
      assert.equal(b.acilan(), 0);
      assert.equal(b.haberler().length, 1);
      return b;
    };
    assert.match((await dene({ bakiye: 1.9 })).haberler()[0], /Bugünlük durdum\. Bakiye \$1\.90, hesapta en az \$2\.00/);
    assert.match((await dene({ otopilot: { sinir: 5 * C }, kv: { uretim_gecmis: Array.from({ length: 20 }, (_, i) => biten(`d${i}`, GUN + i * SAAT)) } })).haberler()[0], new RegExp(`30 günlük sınırın ${d(5)}, ${d(5)} harcandı`));
    assert.match((await dene({ otopilot: { gunluk: C }, kv: { uretim_gecmis: Array.from({ length: 4 }, (_, i) => biten(`b${i}`, i * DK)) } })).haberler()[0], new RegExp(`Bugünkü para kotan ${d(1)}, ${d(1)} harcandı`));
    // Pod kuyruğun tamamını üretir: kuyruğa yetmeyen para podu açtırmaz.
    assert.match((await dene({ otopilot: { gunluk: 5 * C }, kv: { uret_kuyruk: Array.from({ length: 21 }, (_, i) => is(`k${i}`)) } })).haberler()[0], /Kuyruktaki 21 iş bekliyor: hepsi birden sığmıyor/);
    for (const durum of ["hata", "yuklenemedi"]) {
      const hatali = await dene({ kv: { uretim_gecmis: [1, 2, 3].map((i) => biten(`h${i}`, i * SAAT, { durum, usd: 0.1 * C })) } });
      assert.match(hatali.haberler()[0], /Durdum[\s\S]*Son üç üretim hata verdi/);
      assert.equal(hatali.json("otopilot").acik, false);
      await hatali.dokun("/otopilot ac"); // Mert yeniden açınca eski hatalar sayılmaz
      ilerlet(GUN - 5 * SAAT);
      await hatali.zaman();
      assert.equal(hatali.acilan(), 1);
    }
  }));

test("aralıksız: açılınca hemen başlar, pod açıkken sıra dolu tutulur, kota dolunca durur, ertesi gün sürer", () =>
  saatle(async (ilerlet) => {
    const b = kur({ kv: { uret_kuyruk: [is("a")] } });
    await b.dokun("/otopilot sinir 100");
    await b.dokun("/otopilot ac m k5 p37");
    assert.equal(b.acilan(), 1);
    assert.match(b.haberler()[0], /Aralıksız üretim başladı/);
    assert.equal(b.store.get("otofabrika_kalan"), "2");
    b.pods = [POD];
    b.store.set("uret_kuyruk", "[]");
    // Pod 30 dakikada bir video alır.
    let alinan = 0;
    for (let i = 0; i < 24; i++) {
      ilerlet(15 * DK);
      await b.zaman();
      const kalan = Number(b.store.get("otofabrika_kalan"));
      assert.ok(kalan <= 2);
      if (i % 2 && kalan && b.store.get("otofabrika_mode") === "on") { b.store.set("otofabrika_kalan", String(kalan - 1)); alinan++; }
    }
    assert.equal(alinan, 5);
    assert.equal(b.acilan(), 1);
    assert.match(b.haberler().at(-1), /Günlük kotan doldu: 5 video\. Sıradaki üretim Yarın 00:00/);
    b.pods = [];
    b.store.set("otofabrika_mode", "off");
    await gunBoyu(b, ilerlet, 8);
    assert.equal(b.acilan(), 1);
    await gunBoyu(b, ilerlet, 3); // gece yarısı; bu kez pod açılıyor ama video çıkmıyor
    assert.equal(b.acilan(), 3);
    assert.match(b.haberler().at(-1), /iki kez açıldı ama video çıkmadan kapandı/);
    await gunBoyu(b, ilerlet, 12);
    assert.equal(b.acilan(), 3);
  }));

test("aralıksız: para kotası, süren videonun parasını da sayar; molada ve süre dolunca durur", () =>
  saatle(async (ilerlet) => {
    const b = kur({ pods: [POD], kv: ACIK({ mod: "araliksiz", kota: 0, gunluk: 1.2 * C, mola: true, bitis: SABAH + 40 * SAAT }) });
    ilerlet(15 * DK);
    await b.zaman();
    assert.equal(b.store.get("otofabrika_kalan"), "2");
    b.store.set("uretim_gecmis", JSON.stringify([biten("x", 0, { ts: Date.now() }), biten("y", 0, { ts: Date.now() })])); // 0,50 C gitti, biri çiziliyor, biri sırada
    b.store.set("otofabrika_kalan", "1");
    ilerlet(15 * DK);
    await b.zaman();
    assert.equal(b.store.get("otofabrika_kalan"), "1");
    mock.timers.setTime(Date.parse("2026-12-31T00:20:00+03:00"));
    await b.zaman(); // mola başladı
    assert.deepEqual([b.store.get("otofabrika_mode"), b.store.get("otofabrika_kalan")], ["off", "0"]);
    b.pods = [];
    b.store.delete("pod_harcama"); // denemedeki saat atlaması podu bütün gece açık göstermesin
    mock.timers.setTime(Date.parse("2026-12-31T08:05:00+03:00"));
    await b.zaman();
    assert.equal(b.acilan(), 1);
    mock.timers.setTime(SABAH + 41 * SAAT);
    await b.zaman();
    assert.equal(b.json("otopilot").acik, false);
    assert.match(b.haberler().at(-1), /Seçtiğin süre doldu/);
    assert.equal(b.store.get("otofabrika_kalan"), "0");
  }));

test("kota, videonun yazdığı tutara değil podun gerçekten açık kaldığı süreye bakar", () =>
  saatle(async (ilerlet) => {
    const tut = (b) => Math.round(Object.values(b.json("pod_harcama").gunler).reduce((x, y) => x + y, 0) / C * 1000) / 1000;
    const b = kur({ pods: [POD], kv: { otopilot: JSON.stringify({ acik: false }) } });
    for (let i = 0; i < 4; i++) { ilerlet(15 * DK); await b.zaman(); } // bir saat açık
    assert.equal(tut(b), 0.59);
    b.kopuk = true;
    ilerlet(15 * DK);
    await b.zaman(); // RunPod okunamadı: tur atlanır, süre sonraki turda sayılır
    assert.equal(tut(b), 0.59);
    b.kopuk = false;
    ilerlet(15 * DK);
    await b.zaman();
    assert.equal(tut(b), 0.885);
    b.pods = [];
    ilerlet(15 * DK);
    await b.zaman(); // son aralığın yarısı
    ilerlet(15 * DK);
    await b.zaman();
    assert.equal(tut(b), 0.959);
    // Geçmişte 0,50 C yazıyor, günlük kota C: yeni videoya yer var sanılmaz.
    b.store.set("uretim_gecmis", JSON.stringify([biten("x", 0, { ts: Date.now() }), biten("y", 0, { ts: Date.now() })]));
    b.store.set("otopilot", JSON.stringify({ acik: true, mod: "araliksiz", gunluk: C, kota: 0 }));
    await b.zaman();
    assert.equal(b.acilan(), 0);
    assert.match(b.haberler().at(-1), new RegExp(`para kotan ${d(1)}, ${d(0.9588)} harcandı\\. Bir video yaklaşık ${d(0.4794)}`));
  }));

test("kota, açık podun kendi saat ücretini sayar", () =>
  saatle(async (ilerlet) => {
    const b = kur({ pods: [{ ...POD, costPerHr: 2.99 }], kv: { otopilot: JSON.stringify({ acik: false }) } });
    for (let i = 0; i < 4; i++) { ilerlet(15 * DK); await b.zaman(); }
    const tut = () => Object.values(b.json("pod_harcama").gunler).reduce((x, y) => x + y, 0);
    assert.ok(Math.abs(tut() - 2.99) < 1e-6);
    b.pods = [];
    ilerlet(15 * DK);
    await b.zaman();
    assert.ok(Math.abs(tut() - 2.99 * 1.125) < 1e-6, "kapanan podun son aralığı da kendi ücretiyle yazılır");
  }));

test("bir kez düşen pod otopilotu kilitlemez: günde bir video yine denenir", () =>
  saatle(async () => {
    const pod = (usd) => ({ bas: SABAH - 3 * GUN, son: SABAH - 2 * GUN, acik: false, gunler: { "2026-12-28": usd * C } });
    for (const [gecmis, gunluk, acilir] of [
      [[biten("h", 2 * GUN, { durum: "hata", usd: 0.2 * C })], 1, 1], // hiç başarılı video yok, tahmin zaten bol: oranla büyütülmez
      [[biten("x", 2 * GUN, { usd: 0.6 * C })], 1, 1], // çizim 0,60; boş geçen payla 1,20 ama kotaya sığar
      [[biten("x", 2 * GUN, { usd: 1.2 * C })], 1, 0], // çizimin kendisi kotadan pahalı
    ]) {
      const b = kur({ kv: { ...ACIK({ mod: "araliksiz", kota: 0, gunluk: gunluk * C, sinir: 0 }), uretim_gecmis: gecmis, pod_harcama: pod(1.2) } });
      await b.zaman();
      assert.equal(b.acilan(), acilir, JSON.stringify(gecmis));
    }
  }));

test("Mert kotasını düz yazıyla girer; anlaşılmayan yazı ayarı değiştirmez, hiçbiri otopilotu açmaz", () =>
  saatle(async () => {
    const b = kur();
    await b.dokun("/otopilot yaz");
    const istem = b.son();
    assert.equal(istem.reply_markup.force_reply, true);
    await b.yanitla(istem.text, "günde 5 video, en çok 3 dolar, saat 14:30 ve 21:00, hafta sonu");
    const { acik, kota, gunluk, saatler, gunler } = b.json("otopilot");
    assert.deepEqual({ acik, kota, gunluk, saatler, gunler }, { acik: false, kota: 5, gunluk: 3, saatler: ["14:30", "21:00"], gunler: "67" });
    assert.match(metin(b.son()), /Hafta sonu 14:30, 21:00[\s\S]*5 video, en çok \$3\.00/);
    const once = b.store.get("otopilot");
    await b.yanitla(istem.text, "merhaba");
    assert.match(metin(b.son()), /ayara çeviremedim/);
    assert.equal(b.store.get("otopilot"), once);
    for (const [yazi, beklenen] of [
      ["aralıksız, günde 4 dolar", { mod: "araliksiz", gunluk: 4 }], ["7/24 üret, 2,5$", { mod: "araliksiz", gunluk: 2.5 }], ["ayda 40 dolar, hesapta 5 dolar kalsın", { sinir: 40, taban: 5 }],
      ["hafta içi saat 9, 2 video, 1 hafta boyunca", { gunler: "12345", mod: "saat", saatler: ["09:00"], kota: 2, sure: 7 }], ["paraya göre yap", { kota: 0 }], ["günde 900 video", {}],
    ]) {
      assert.deepEqual(metindenAyar(yazi), beklenen, yazi);
      assert.ok(Buffer.byteLength(`/otopilot ac ${komutKodu(beklenen)}`) <= 60);
    }
  }));

test("gün sözleri: 'hariç', 'üretme' ve 'cumaya kadar' istenen günleri verir", () => {
  // "pazar hariç günde 1 video" yalnız pazar üretiyordu (2 Ocak)
  for (const [yazi, gunler] of [
    ["pazar hariç günde 1 video", "123456"], ["hafta sonu hariç her gün", "12345"], ["Hafta sonları dışında günde 2 video", "12345"], ["cumartesi ve pazar günleri hariç saat 9", "12345"],
    ["hafta içi, cuma hariç", "1234"], ["hafta sonu, cuma hariç", "1234"], ["PAZAR HARİÇ HER GÜN", "123456"], ["pazar günleri üretme", "123456"], ["pazarları video yapmasın", "123456"], ["pazar kapalı olsun", "123456"],
    ["pazar günü üretme, cumartesi üret", "6"], ["pazar günü çalışmaya başla", "7"], ["cumartesi yükleme yap", "6"], ["pazar 2 video yap", "7"], ["hafta içi ve cumartesi", "123456"], ["salı, perşembe", "24"], ["çarşamba ile cuma", "35"],
    ["pazartesiden cumaya kadar", "12345"], ["pazartesi-cuma 2 video", "12345"], ["cumadan pazartesiye kadar", "1567"], ["hafta sonu", "67"], ["her gün", ""], ["hafta içi ve hafta sonu", ""],
    ["günde 2 video", undefined], ["bir hafta sonra bak", undefined], ["müzik hariç günde 1 video", undefined], ["her gün hafta içi hafta sonu hariç", undefined],
  ]) assert.equal(metindenAyar(yazi).gunler, gunler, yazi);
});

test("RunPod okunamazken karar verilmez; Mert'in açık podu bitene kadar beklenir", () =>
  saatle(async (ilerlet) => {
    ilerlet(15 * DK);
    const b = kur({ kv: ACIK(), pods: [POD] });
    await b.zaman();
    b.pods = [];
    b.kopuk = true;
    await b.zaman();
    assert.deepEqual([b.runpod.filter(podAcan).length, b.haberler().length], [0, 0]);
    b.kopuk = false;
    ilerlet(SAAT);
    await b.zaman();
    assert.equal(b.acilan(), 1);
  }));

test("boş GPU yoksa yarım saatte bir, en çok dört kez dener; üretilemeyen pay sonraki saate kalır", () =>
  saatle(async (ilerlet) => {
    ilerlet(15 * DK);
    const ayar = { hata: { ac: [500, "There are no instances currently available"] } };
    const b = kur({ kv: { ...ACIK({ saatler: ["09:00", "15:00"], kota: 4 }), uret_kuyruk: [is("a"), is("b")] }, runpod: ayar });
    await b.zaman();
    assert.match(b.haberler()[0], /Pod henüz açılamadı, yarım saatte bir yeniden deneyeceğim/);
    const tekDeneme = b.acilan();
    await gunBoyu(b, ilerlet, 5);
    assert.equal(b.acilan(), 4 * tekDeneme);
    assert.equal(b.haberler().length, 2);
    assert.match(b.haberler()[1], /A40 açılamadı: .+ Sonraki saatte yeniden denerim\./);
    assert.equal(b.json("otopilot_gun").verilen, 0);
    delete ayar.hata;
    await gunBoyu(b, ilerlet, 2);
    assert.equal(b.store.get("otofabrika_kalan"), "2"); // günün 4 videosu: 2 kuyruktan, 2 yeni
  }));

test("YouTube oturumu kapalıyken para harcanmaz, bir kez haber verilir; bağlanınca kendiliğinden başlar", () =>
  saatle(async (ilerlet) => {
    const b = kur({ kv: { ...ACIK(), uret_kuyruk: [is("a")], nobetci: { ts: SABAH + 9 * GUN, youtube: "kapali" } } });
    ilerlet(15 * DK);
    await gunBoyu(b, ilerlet, 2);
    assert.equal(b.acilan(), 0);
    assert.equal(b.haberler().length, 1);
    assert.match(b.haberler()[0], /YouTube oturumu kapalı/);
    b.store.set("nobetci", JSON.stringify({ ts: SABAH + 9 * GUN, youtube: "acik" }));
    await b.zaman();
    assert.equal(b.acilan(), 1);
  }));

test("karar Mert'inse (açık deneme podu) yarım saatte bir denenmez, nedeni ve düğmesi bir kez gelir", () =>
  saatle(async (ilerlet) => {
    const b = kur({ kv: { ...ACIK(), uret_kuyruk: [is("a")] }, pods: [{ id: "d1", name: "deneme", desiredStatus: "RUNNING" }] });
    ilerlet(15 * DK);
    await gunBoyu(b, ilerlet, 3);
    assert.equal(b.acilan(), 0);
    assert.equal(b.haberler().length, 1);
    assert.match(b.haberler()[0], /açık olan "deneme" podu/);
    assert.ok(b.tg.some((m) => veri(m).includes("+/uret_baslat ikinci")));
  }));

test("otopilot üretimi bağlı takımla başlatır; bağlı değilse takım kaydına hiç dokunmaz", () =>
  saatle(async (ilerlet) => {
    ilerlet(15 * DK);
    const takimlar = [{ id: "korku01", ad: "Gece Korku", a: { sure: "20" } }];
    const b = kur({ kv: { ...ACIK({ takim: "korku01" }), takimlar } });
    await b.zaman();
    assert.deepEqual([b.store.get("otofabrika_mode"), b.store.get("otofabrika_takim")], ["on", "korku01"]);
    const c = kur({ kv: { ...ACIK(), takimlar } });
    await c.zaman();
    assert.deepEqual([c.store.get("otofabrika_mode"), c.store.has("otofabrika_takim")], ["on", false]);
  }));

// ───────── Ekibin deneme videoları (Mert, 30 Aralık: "Günde vds 3 kere kullanabilirsiniz", zamanlı; 2 Ocak: "günde video yayınlamayı 6 ya çıkar") ─────────
const DENEME = { env: { DENEME_SAATLERI: "09:00,15:00,21:00" }, bakiye: 50 };
const CANLI = { ...DENEME, env: { DENEME_SAATLERI: readFileSync(new URL("../video/telegram/wrangler.toml", import.meta.url), "utf8").match(/^DENEME_SAATLERI = "(.*)"$/m)[1] } };
/** Zamanlayıcının her turunda açılan podların saati (İstanbul). Pod bir tur açık kalır, sonra işini bitirip kapanır. */
const izle = async (b, ilerlet, saat) => {
  const acilanlar = [];
  for (let i = 0; i < saat * 4; i++) {
    const once = b.acilan();
    await b.zaman();
    b.pods = b.acilan() > once ? [POD] : [];
    if (b.acilan() > once) acilanlar.push(new Date(Date.now() + 3 * SAAT).toISOString().slice(8, 16).replace("T", " "));
    if (b.pods.length) b.store.set("otofabrika_mode", "off"); // pod işi aldı
    ilerlet(15 * DK);
  }
  return acilanlar;
};

test("denemeler: canlıdaki altı saatin altısında da birer video açılır, ayarsız tarz olmaz, gece yarısını geçince yenisi açılmaz", () =>
  saatle(async (ilerlet) => {
    const b = kur({ ...CANLI, kv: { otopilot_deneme: { bas: 1 } } }), tarzlar = [], put = b.env.CHAT_MEMORY.put;
    b.env.CHAT_MEMORY.put = (k, v, ...x) => (k === "otofabrika_takim" && v && tarzlar.push(v), put.call(b.env.CHAT_MEMORY, k, v, ...x));
    ilerlet(15 * DK);
    const gunun = (g) => ["09", "12", "15", "18", "21", "23"].map((s) => `${g} ${s}:05`);
    assert.deepEqual(await izle(b, ilerlet, 47), [...gunun("30"), ...gunun("31")]);
    assert.equal(b.json("otopilot_deneme").acilis, 6);
    assert.deepEqual(tarzlar.slice(0, 6), ["duygu", "macera", "tarih", "duygu", "macera", "tarih"].map((t) => `deneme:${t}`));
  }));

test("denemeler: bir videosu uzayan günde de altısı para sınırına takılmaz, uzayan pod sınırı geçince yenisi açılmaz", () =>
  saatle(async () => {
    // Kartın değiştiği gün: üç deneme H100'le (6,8 dolar), 21:00 A40'la çizildi; 23:00 de açılır. Açık unutulan pod 17 saatte 10 dolar eder.
    for (const [harcanan, beklenen] of [[6.8 + 0.6, 1], [10, 0]]) {
      const b = kur({ ...CANLI, bakiye: 180, kv: { otopilot_deneme: { bas: 1, gun: "2026-12-30", acilis: 5 }, pod_harcama: { gunler: { "2026-12-30": harcanan } } } });
      mock.timers.setTime(Date.parse("2026-12-30T23:05:00+03:00"));
      await b.zaman();
      assert.equal(b.acilan(), beklenen, String(harcanan));
    }
  }));

test("denemeler: önce haber, sonra yalnız üç saatte birer video; gün dönünce yeniden", () =>
  saatle(async (ilerlet) => {
    const b = kur(DENEME);
    await b.zaman(); // 08:50
    assert.match(b.haberler()[0], /Günde 3 deneme videosuna başlıyorum: 09:00, 15:00, 21:00/);
    assert.deepEqual([b.acilan(), veri(b.son()).includes("/otopilot kapat"), b.store.has("otopilot")], [0, true, false]);
    ilerlet(15 * DK);
    assert.deepEqual(await izle(b, ilerlet, 47), ["30 09:05", "30 15:05", "30 21:05", "31 09:05", "31 15:05", "31 21:05"]);
    assert.deepEqual([b.json("otopilot_deneme").gun, b.json("otopilot_deneme").acilis], ["2026-12-31", 3]);
    assert.ok(!b.store.has("otofabrika_takim")); // biten denemenin ayarı Mert'in üretimine kalmaz
    assert.deepEqual(b.haberler().slice(1, 4).map((m) => m.match(/Günün (\d)\. deneme videosu başladı/)?.[1]), ["1", "2", "3"]);
  }));

test("denemeler: gece yarısını geçen video ertesi günün parasına yazılsa da günün denemeleri açılır", () =>
  saatle(async (ilerlet) => {
    // İlk H100 videosunun ölçüsü: 28 dakika açık pod, 26,4 dakika üretim. Günlük 8 dolarla 21:00 denemesi açılmıyordu.
    const video = (ts) => ({ ...biten(`v${ts}`, 0), ts, dk: 26.4, usd: 1.93 });
    const b = kur({ ...DENEME, bakiye: 200, kv: { uretim_gecmis: [video(SABAH - 8.5 * SAAT)] } }), acilanlar = [];
    b.store.set("pod_harcama", JSON.stringify({ bas: SABAH - 10 * SAAT, son: SABAH - 8 * SAAT, acik: false, gunler: { "2026-12-30": 2.75 } }));
    let kapanis = 0;
    for (let i = 0; i < 15 * 4; i++) {
      if (kapanis && Date.now() >= kapanis) {
        b.store.set("uretim_gecmis", JSON.stringify([video(kapanis - DK), ...b.json("uretim_gecmis")]));
        b.store.set("otofabrika_mode", "off");
        b.pods = [];
        kapanis = 0;
      }
      const once = b.acilan();
      await b.zaman();
      if (b.acilan() > once) {
        acilanlar.push(new Date(Date.now() + 3 * SAAT).toISOString().slice(11, 16));
        b.pods = [POD];
        kapanis = Date.now() + 28 * DK;
      }
      ilerlet(15 * DK);
    }
    assert.deepEqual(acilanlar, ["09:05", "15:05", "21:05"]);
  }));

test("denemeler: Durdur kalıcıdır, kayıt silinse ya da yedekten dönülse de yeniden başlamaz", () =>
  saatle(async (ilerlet) => {
    const b = kur({ ...DENEME, kv: { otopilot: { acik: false, saatler: ["12:00"], kota: 7 } } });
    await b.zaman();
    await b.dokun("/otopilot");
    assert.match(metin(b.son()), /🟢 açık[\s\S]*pod günde en çok 6 kez açılır[\s\S]*09:00, 15:00, 21:00/);
    await b.dokun("/otopilot kapat");
    assert.deepEqual([b.json("otopilot").kota, b.json("otopilot").saatler, b.json("otopilot").acik], [7, ["12:00"], false]); // Mert'in kendi ayarı durur
    assert.deepEqual(await izle(b, ilerlet, 30), []);
    b.store.delete("otopilot");
    assert.deepEqual(await izle(b, ilerlet, 30), []);
    assert.equal(b.haberler().length, 1);
  }));

test("denemeler: Mert'in kendi otopilotu açıksa ona dokunulmaz, denemenin ayarını değiştirirse otopilot onun olur", () =>
  saatle(async (ilerlet) => {
    const b = kur({ ...DENEME, kv: ACIK({ kota: 1 }) });
    assert.deepEqual(await izle(b, ilerlet, 24), ["30 09:05"]);
    assert.ok(!b.store.has("otopilot_deneme") && !b.haberler().some((m) => /deneme/.test(m)));
    const c = kur(DENEME);
    await c.zaman();
    await c.dokun("/otopilot kota 1");
    assert.deepEqual([c.json("otopilot").acik, c.json("otopilot").kota, c.json("otopilot").deneme], [true, 1, undefined]);
    await c.dokun("/otopilot kapat");
    assert.deepEqual(await izle(c, ilerlet, 30), []);
  }));

test("denemeler: karnenin saat önerisi yalnız Mert'in kaydına yazılır, denemenin ayarı oraya girmez", () =>
  saatle(async () => {
    const b = kur({ ...DENEME, env: { DENEME_SAATLERI: "09:00" }, kv: { otopilot_deneme: { bas: 1 }, otopilot: { acik: false, kota: 2, saatler: ["18:00"] } } });
    const o = { env: b.env, a: { kvGet: async (_, k, v = null) => b.json(k) ?? v } };
    assert.equal((await otopilotAyari(o)).deneme, true);
    assert.equal(otopilotSaati(await otopilotAyari(o)), null, "denemenin saati öneriye konu olmaz");
    await otopilotSaatiYaz(o, "20:00");
    const { acik, kota, saatler, deneme, ek } = b.json("otopilot");
    assert.deepEqual([acik, kota, saatler, deneme, ek], [false, 2, ["20:00"], undefined, undefined]);
    assert.equal((await otopilotAyari(o)).deneme, true, "denemeler sürer");
  }));

const YOK = [400, "There are no longer any instances available with the requested specifications."];
test("denemeler: boş A40 yokken hak yanmaz, saatinin sonuna kadar 15 dakikada bir denenir; saati geçen deneme Mert'in poduna kalmaz", () =>
  saatle(async (ilerlet) => {
    const tur = async (b, n) => { for (let i = 0; i < n; i++) { ilerlet(15 * DK); await b.zaman(); } };
    const runpod = { hata: { ac: YOK } }, b = kur({ ...DENEME, kv: { otopilot_deneme: { bas: 1 } }, runpod });
    await tur(b, 20); // 13:50
    assert.deepEqual([b.json("otopilot_deneme").acilis, b.haberler().length, b.store.has("pod_bekliyor")], [0, 1, false]);
    assert.match(b.haberler()[0], /Deneme videosu için boş A40 yok, 15 dakikada bir/);
    assert.equal(b.acilan(), 20, "her turda bir istek");
    delete runpod.hata; // kart boşaldı
    const once = b.acilan();
    await tur(b, 3);
    b.pods = [POD];
    await tur(b, 1);
    assert.deepEqual([b.acilan() - once, b.json("otopilot_deneme").acilis], [1, 1]);
    assert.match(b.haberler()[1], /Günün 1\. deneme videosu başladı/);
    mock.timers.setTime(SABAH);
    const c = kur({ ...DENEME, env: { DENEME_SAATLERI: "09:00" }, kv: { otopilot_deneme: { bas: 1 } }, runpod: { hata: { ac: YOK } } });
    await tur(c, 27); // 15:35, saatin altı saatlik penceresi kapandı
    assert.deepEqual([c.store.get("otofabrika_mode"), c.store.has("otofabrika_takim")], ["off", false]);
  }));

test("denemeler: açılmış olabilecek pod da sayılır, günün hakkı geçilmez; dünün sayısı bugünü tutmaz", () =>
  saatle(async (ilerlet) => {
    const b = kur({ ...DENEME, kv: { otopilot_deneme: { bas: 1 } }, runpod: { hata: { ac: [502, "bad gateway"] } } });
    ilerlet(15 * DK);
    for (let i = 0; i < 50; i++) { await b.zaman(); ilerlet(15 * DK); }
    assert.deepEqual([b.acilan(), b.json("otopilot_deneme").acilis], [6, 6]);
    assert.deepEqual([b.store.get("otofabrika_mode"), b.store.get("otofabrika_takim") || ""], ["off", ""], "hakkı dolan deneme Mert'in poduna kalmaz");
    for (const [gun, beklenen] of [["2026-12-30", 0], ["2026-12-29", 1]]) {
      const c = kur({ ...DENEME, kv: { otopilot_deneme: { bas: 1, gun, acilis: 6 } } });
      mock.timers.setTime(SABAH + 15 * DK);
      await c.zaman();
      assert.equal(c.acilan(), beklenen, gun);
    }
  }));

test("denemeler: senaryoyu yazar yazarken hak düşülmüş durur, senaryo çıkmazsa pod açılmaz ve hak geri gelir", () =>
  saatle(async (ilerlet) => {
    const b = kur({ ...DENEME, kv: { otopilot_deneme: { bas: 1 } } });
    b.env.YAZAR = nesneTaklit(SenaryoYazari, b.env);
    ilerlet(15 * DK);
    await b.zaman();
    assert.deepEqual([b.acilan(), b.json("otopilot_deneme").acilis], [0, 1]);
    mock.timers.reset(); // yazarın kendi beklemeleri gerçek saatle geçer
    b.store.set("otofabrika_kalan", "0"); // yazım sürerken Durdur'a basıldı
    await b.env.YAZAR.calistir();
    assert.deepEqual([b.acilan(), JSON.parse(b.store.get("otopilot_deneme")).acilis], [0, 0]);
  }));

test("denemeler: yarıda ölen yazar günün pod hakkını yemez, 23:00 yine açılır", () =>
  saatle(async (ilerlet) => {
    // 2 Ocak 21:00: yazar iki kez öldü, üç pod açılmışken sayaç 5/6'ydı; bu kayıtta acilis alanı yoktu.
    const gun = "2026-12-30", olen = { gun, seans: "21:00", hak: 1, pay: 1, verilen: 4, deneme: 2, son: Date.parse(`${gun}T21:30:00+03:00`) };
    for (const [kayit, acilis, saat, beklenen] of [
      [olen, 5, "22:00", 4],
      [{ ...olen, acilis: 3 }, 4, "22:00", 4],
      [{ ...olen, deneme: 4, acilis: 3, son: Date.parse(`${gun}T22:30:00+03:00`) }, 4, "23:00", 4], // son deneme ölünce saat değişti
      [{ ...olen, acilis: 3, acilamadi: true, neden: "RunPod yanıt vermedi" }, 4, "22:00", 5], // açılmış olabilecek pod sayılır
    ]) {
      const b = kur({ ...CANLI, kv: { otofabrika_mode: "on", otofabrika_kalan: "1", otofabrika_takim: "deneme:macera", otopilot_deneme: { bas: 1, gun, acilis }, otopilot_gun: kayit } }), ad = JSON.stringify([kayit, saat]);
      mock.timers.setTime(Date.parse(`${gun}T${saat}:00+03:00`));
      await b.zaman();
      assert.deepEqual([b.acilan(), b.json("otopilot_deneme").acilis], [1, beklenen], ad);
      // Pod gerçekten açılınca bir hak gider.
      b.pods = [POD]; ilerlet(15 * DK); await b.zaman();
      assert.deepEqual([b.json("otopilot_deneme").acilis, b.json("otopilot_gun").bitti], [beklenen, true], ad);
    }
    // Yazar üçüncü denemede başardı: pod açık, ölen iki denemenin hakkı döner.
    const c = kur({ ...CANLI, pods: [POD], kv: { otopilot_deneme: { bas: 1, gun, acilis: 6 }, otopilot_gun: { ...olen, deneme: 3 } } });
    mock.timers.setTime(Date.parse(`${gun}T22:15:00+03:00`));
    await c.zaman();
    assert.equal(c.json("otopilot_deneme").acilis, 4);
  }));

test("denemeler: senaryosu yazılamayan saat bitti sayılmaz, dört kez denenir ve sonraki saate kalır", () =>
  saatle(async (ilerlet) => {
    const b = kur({ ...DENEME, kv: { otopilot_deneme: { bas: 1 } } });
    const istenen = [];
    const yazar = async (_, init) => { // işi alır ama modeller susar, senaryo çıkmaz: fabrikaYaz hakkı geri verir
      if (init?.method !== "POST") return Response.json({ suruyor: false });
      if (JSON.parse(init.body).fabrika.ac) istenen.push(new Date(Date.now() + 3 * SAAT).toISOString().slice(11, 16));
      const k = b.json("otopilot_deneme");
      b.store.set("otopilot_deneme", JSON.stringify({ ...k, acilis: 0 }));
      return new Response("alindi");
    };
    b.env.YAZAR = { idFromName: (n) => n, get: () => ({ fetch: yazar }) };
    ilerlet(15 * DK);
    for (let i = 0; i < 20; i++) { await b.zaman(); ilerlet(15 * DK); }
    assert.deepEqual([istenen, b.acilan()], [["09:05", "09:35", "10:05", "10:35"], 0]);
    assert.match(b.haberler().at(-1), /senaryosu yazılamadı\. Sonraki saatte yeniden denerim/);
    ilerlet(60 * DK); // 15:05
    await b.zaman();
    assert.equal(istenen.length, 5);
  }));

test("denemeler: boş kart bulunamayan saatin videosu sıradaki saatin podunda çizilir; bir podda en çok iki, son saatte kalanların hepsi, günde altı video", () =>
  saatle(async (ilerlet) => {
    const runpod = { hata: { ac: YOK } }, b = kur({ ...CANLI, kv: { otopilot_deneme: { bas: 1 } }, runpod }), verilen = [];
    const git = async (s) => { for (const t = Date.parse(`2026-12-30T${s}:00+03:00`); Date.now() < t; ) { ilerlet(15 * DK); await b.zaman(); } };
    // Pod açılır, işlerini alır, kapanır.
    const ciz = async () => {
      verilen.push([b.json("otopilot_gun").seans, b.store.get("otofabrika_kalan"), b.store.get("otofabrika_takim")]);
      b.pods = [POD];
      await b.zaman();
      b.store.set("otofabrika_kalan", "0");
      b.pods = [];
    };
    await git("14:50"); // 09:00 ve 12:00 kartsız geçti
    assert.deepEqual([b.json("otopilot_deneme").acilis, b.json("otopilot_gun").hak], [0, 2]);
    delete runpod.hata;
    for (const s of ["15:05", "18:05", "21:05", "23:05"]) {
      const once = b.acilan();
      await git(s);
      assert.equal(b.acilan() - once, 1, s);
      await ciz();
    }
    // Aynı poddaki filmler ayrı tarzda: önce kaçan saatinki, sonra saatin kendisininki.
    assert.deepEqual(verilen, [["15:00", "2", "deneme:macera,tarih"], ["18:00", "2", "deneme:tarih,duygu"], ["21:00", "1", "deneme:macera"], ["23:00", "1", "deneme:tarih"]]);
    assert.deepEqual([b.json("otopilot_deneme").acilis, b.json("otopilot_gun").verilen], [4, 6]);
    assert.ok(b.haberler().some((m) => /Günün 1-2\. deneme videoları başladı.*Boş A40 bulunamayan saatin videosu da bu podda/.test(m)));
    // Dört saat kartsız geçti: 21:00 ikisini, günün son saati kalan dördünü çizer.
    for (const [s, once, beklenen, tarzlar] of [["21:05", { seans: "18:00", hak: 4, pay: 2 }, "2", "duygu,macera"], ["23:05", { seans: "21:00", hak: 5, pay: 2, bitti: true }, "4", "tarih,duygu,macera,tarih"]]) {
      b.store.set("otopilot_deneme", JSON.stringify({ bas: 1, gun: "2026-12-30", acilis: 0 }));
      b.store.set("otopilot_gun", JSON.stringify({ gun: "2026-12-30", verilen: 2, deneme: 4, ...(!once.bitti && { acilamadi: true, neden: "boş A40 yok" }), ...once }));
      mock.timers.setTime(Date.parse(`2026-12-30T${s}:00+03:00`));
      await b.zaman();
      assert.deepEqual([b.store.get("otofabrika_kalan"), b.store.get("otofabrika_takim")], [beklenen, `deneme:${tarzlar}`], s);
      b.store.set("otofabrika_kalan", "0");
    }
    // Gün dönünce dünün kaçanı istenmez.
    b.store.set("otopilot_gun", JSON.stringify({ gun: "2026-12-30", seans: "23:00", hak: 3, pay: 2, verilen: 6, deneme: 4, acilamadi: true, neden: "boş A40 yok" }));
    mock.timers.setTime(Date.parse("2026-12-31T09:05:00+03:00"));
    await b.zaman();
    assert.equal(b.store.get("otofabrika_kalan"), "1");
  }));

test("denemeler: ikinci videosunu çizemeden kapanan podun kalanı sıradaki saate taşınmaz, Mert'in üretimine de kalmaz", () =>
  saatle(async (ilerlet) => {
    const b = kur({ ...CANLI, kv: { otopilot_deneme: { bas: 1 }, otopilot_gun: { gun: "2026-12-30", seans: "09:00", hak: 1, pay: 1, verilen: 1, deneme: 9, acilamadi: true, neden: "⏳ A40 açılamadı: boş A40 yok" } } });
    mock.timers.setTime(Date.parse("2026-12-30T12:05:00+03:00"));
    await b.zaman();
    assert.equal(b.store.get("otofabrika_kalan"), "2");
    b.pods = [POD]; ilerlet(15 * DK); await b.zaman();
    b.store.set("otofabrika_kalan", "1"); // ilk video verildi, pod düştü
    b.pods = []; ilerlet(15 * DK); await b.zaman();
    assert.deepEqual([b.acilan(), b.store.get("otofabrika_mode"), b.store.has("otofabrika_takim")], [1, "off", false]);
    mock.timers.setTime(Date.parse("2026-12-30T15:05:00+03:00"));
    await b.zaman();
    assert.deepEqual([b.acilan(), b.store.get("otofabrika_kalan")], [2, "1"]);
  }));

test("denemeler: parası yetmeyen ya da YouTube'u kapalı saat taşınmaz, kartsızlıktan kalan hak taşınır", () =>
  saatle(async () => {
    const kartsiz = { pay: 1, acilamadi: true, neden: "⏳ A40 açılamadı: boş A40 yok" };
    for (const [onceki, kalan] of [
      [{ hak: 1, deneme: 0, bitti: true }, "1"],
      [{ hak: 1, deneme: 0, engel: true }, "1"],
      [{ hak: 2, deneme: 0, bitti: true }, "2"],
      [{ hak: 1, deneme: 3, ...kartsiz, bitti: true }, "2"],
    ]) {
      const b = kur({ ...CANLI, kv: { otopilot_deneme: { bas: 1 }, otopilot_gun: { gun: "2026-12-30", seans: "09:00", verilen: 1, ...onceki } } });
      mock.timers.setTime(Date.parse("2026-12-30T12:05:00+03:00"));
      await b.zaman();
      assert.equal(b.store.get("otofabrika_kalan"), kalan, JSON.stringify(onceki));
    }
    // Kartsız geçen saatin ikinci turunda YouTube kapalı çıktı: çizilmeyen video sayıdan iki kez düşülmez.
    const c = kur({ ...CANLI, kv: { nobetci: { youtube: "kapali" }, otopilot_deneme: { bas: 1 }, otopilot_gun: { gun: "2026-12-30", seans: "12:00", verilen: 2, hak: 1, deneme: 1, son: 1, ...kartsiz } } });
    mock.timers.setTime(Date.parse("2026-12-30T12:35:00+03:00"));
    await c.zaman();
    assert.deepEqual([c.json("otopilot_gun").verilen, c.json("otopilot_gun").engel], [1, true]);
    c.store.delete("nobetci");
    mock.timers.setTime(Date.parse("2026-12-30T15:05:00+03:00"));
    await c.zaman();
    assert.deepEqual([c.store.get("otofabrika_kalan"), c.json("otopilot_gun").verilen], ["2", 3]);
  }));

test("denemeler: tek seferlik saat yalnız o gün çalışır, pod açılan saatin videosu sonrakine eklenmez", () =>
  saatle(async (ilerlet) => {
    const b = kur({ ...DENEME, env: { DENEME_SAATLERI: "09:00,15:00,21:00,2026-12-30 10:30,2026-12-29 11:30, bozuk" }, kv: { otopilot_deneme: { bas: SABAH + 14 * SAAT } } });
    ilerlet(15 * DK);
    assert.deepEqual(await izle(b, ilerlet, 30), ["30 10:35", "31 09:05"]);
    // Senaryosu yazılamayan saat telafi edilmez: yalnız boş kart bulunamayan saatin videosu taşınır.
    mock.timers.setTime(SABAH);
    const c = kur({ ...DENEME, kv: { otopilot_deneme: { bas: 1 }, otopilot_gun: { gun: "2026-12-30", seans: "15:00", verilen: 0, deneme: 6, bitti: true } } });
    mock.timers.setTime(SABAH + 12.25 * SAAT);
    await c.zaman();
    assert.deepEqual([c.acilan(), c.store.get("otofabrika_kalan")], [1, "1"]);
  }));

test("denemeler: Mert'in kendi başlattığı videolar günün hakkına girmez, hak bitse de açılır", () =>
  saatle(async () => {
    const b = kur({ ...DENEME, kv: { otopilot_deneme: { bas: 1, gun: "2026-12-30", acilis: 6 }, otofabrika_takim: "deneme:duygu", uret_kuyruk: [is("a")] } });
    await b.dokun("/uret_baslat");
    assert.deepEqual([b.acilan(), b.json("otopilot_deneme").acilis], [1, 6]);
  }));

test("denemeler: açık pod, az bakiye ya da kapalı YouTube varken pod açılmaz", () =>
  saatle(async (ilerlet) => {
    ilerlet(15 * DK);
    const kv = { otopilot_deneme: { bas: 1 } };
    for (const [ad, x] of Object.entries({
      "açık pod": { pods: [POD] },
      bakiye: { bakiye: 2.2 },
      "para kotası": { kv: { ...kv, pod_harcama: { gunler: { "2026-12-30": 20 } } } },
      youtube: { kv: { ...kv, nobetci: { ts: SABAH + 9 * GUN, youtube: "kapali" } } },
    })) {
      const b = kur({ ...DENEME, kv, ...x });
      for (let i = 0; i < 3; i++) await b.zaman();
      assert.equal(b.acilan(), 0, ad);
      assert.ok(b.haberler().length <= 1, ad);
    }
  }));

const podaVerilen = async (b) => (await (await worker.fetch(new Request("https://w/kuyruk_api", { headers: { "x-mert-key": "K" } }), b.env, {})).json()).queue.map((k) => k.id);
const kuyruk = (b, f) => b.store.set("uret_kuyruk", JSON.stringify(f(b.json("uret_kuyruk"))));

test("denemeler: Mert'in kuyrukta bekleyen işi denemeyi durdurmaz, deneme podu da onu üretmez", () =>
  saatle(async (ilerlet) => {
    const b = kur({ ...DENEME, kv: { otopilot_deneme: { bas: 1 }, uret_kuyruk: [is("a"), is("b")] } });
    ilerlet(15 * DK);
    await b.zaman();
    assert.equal(b.acilan(), 1);
    b.pods = [POD];
    assert.deepEqual(await podaVerilen(b), []);
    kuyruk(b, (l) => [...l, { ...is("deneme"), deneme: true }]); // bot denemenin senaryosunu kuyruğa koydu
    b.store.set("otofabrika_kalan", "0");
    assert.deepEqual(await podaVerilen(b), ["deneme"]);
    kuyruk(b, (l) => [...l, is("yeni")]); // Mert o sırada yeni video istedi: açık podda hemen üretilir
    assert.deepEqual(await podaVerilen(b), ["deneme", "yeni"]);
    kuyruk(b, (l) => l.filter((k) => k.id !== "deneme" && k.id !== "yeni"));
    b.pods = []; // pod işini bitirip kapandı
    for (let i = 0; i < 8; i++) { ilerlet(15 * DK); await b.zaman(); }
    assert.equal(b.acilan(), 1, "Mert'in işi için kendiliğinden pod açılmaz");
    assert.deepEqual(b.json("uret_kuyruk").map((k) => k.id), ["a", "b"]);
    await b.dokun("/uret_baslat");
    assert.equal(b.acilan(), 2);
    assert.deepEqual(await podaVerilen(b), ["a", "b"]);
  }));

test("denemeler: Mert'in dokunuşu bekleyen işlerini geri verir, durdurması deneme poduna onları ürettirmez", () =>
  saatle(async (ilerlet) => {
    ilerlet(15 * DK);
    const basla = async () => {
      const b = kur({ ...DENEME, kv: { otopilot_deneme: { bas: 1 }, uret_kuyruk: [is("a")] } });
      await b.zaman();
      b.pods = [POD];
      assert.deepEqual([b.acilan(), await podaVerilen(b)], [1, []]);
      return b;
    };
    const b = await basla(); // deneme podu açıkken "Üret": ikinci pod açılmaz, açık pod onun işini de alır
    await b.dokun("/uret_baslat");
    assert.deepEqual([b.acilan(), await podaVerilen(b)], [1, ["a"]]);
    const c = await basla(); // denemeleri durdurdu: "Üret" demedi, süren pod işine dokunmaz
    await c.dokun("/otopilot kapat");
    await c.zaman();
    assert.deepEqual(await podaVerilen(c), []);
    c.pods = [];
    await c.zaman();
    assert.deepEqual([c.acilan(), await podaVerilen(c)], [1, ["a"]]);
    const e = await basla(); // kendi otopilotunu açtı: bekleyenler onun
    await e.dokun("/otopilot ac");
    await e.zaman();
    assert.deepEqual(await podaVerilen(e), ["a"]);
    const f = kur({ ...DENEME, kv: { otopilot_deneme: { bas: 1 }, uret_kuyruk: [is("a")], pod_bekliyor: { ts: Date.now() } }, runpod: { hata: { ac: YOK } } }); // başlattığı üretim boş kart bekliyor: kart önce onun
    await f.zaman();
    assert.deepEqual([f.store.has("otofabrika_takim"), f.store.has("pod_bekliyor"), f.runpod.filter((g) => g.islem === "ac").length], [false, true, 1]);
  }));

test("denemeler: podu düşen denemenin kuyrukta kalan işi sıradaki denemede bir kez daha üretilir, yine düşerse kuyruktan çıkar", () =>
  saatle(async (ilerlet) => {
    const b = kur({ ...DENEME, kv: { otopilot_deneme: { bas: 1 }, uret_kuyruk: [is("mert"), { ...is("a"), deneme: true }] } });
    ilerlet(15 * DK);
    await b.zaman();
    assert.deepEqual([b.acilan(), await podaVerilen(b), b.store.get("otofabrika_mode")], [1, ["a"], "off"], "yeni senaryo yazılmaz, kalan iş üretilir");
    for (let i = 0; i < 8; i++) { ilerlet(15 * DK); await b.zaman(); }
    assert.equal(b.acilan(), 1);
    for (let i = 0; i < 16; i++) { ilerlet(15 * DK); await b.zaman(); } // 15:05: iş yine duruyor, pod onu bitirememiş
    assert.deepEqual([b.json("uret_kuyruk").map((k) => k.id), b.store.get("otofabrika_takim"), b.acilan()], [["mert"], "deneme:macera", 2]);
    assert.equal(b.haberler().filter((x) => /iki kez yarıda kaldı/.test(x)).length, 1);
  }));
