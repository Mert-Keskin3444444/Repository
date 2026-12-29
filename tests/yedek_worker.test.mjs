// Yedek: dosyada şifre olmamalı, değiştirilmiş dosya yüklenmemeli, geri yükleme bugünkü işleri silmemeli ve otopilotu açmamalı.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { yedekZamanlayici } from "../video/telegram/yedek.js";
import { nesneTaklit } from "./nesne_taklit.mjs";

const { default: worker, SenaryoYazari } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const SAAT = 3600000;
const ESKI = () => ({
  yt_upload_mode: "takvim", yayin_takvim: ["12", "18"], panel_ayar: { rapor: 9 }, pod_bosta_sn: "120", wiz_sure: "30", otopilot: { acik: true, video: 3 }, inceleme: { ders: "eski" },
  yayin_plani: [{ videoId: "gecmisgecmi", ts: Date.now() - SAAT }, { videoId: "gelecekgele", ts: Date.now() + SAAT }],
  uret_kuyruk: [{ id: "k1", baslik: "Kuyruktaki" }, { id: "g1", baslik: "Bitmiş" }], uretim_gecmis: [{ id: "g2", ts: 2 }, { id: "g1", ts: 1 }], diziler: [{ id: "d1", ad: "Dizi" }], "is_yedek:g1": { baslik: "Bitmiş" },
  yt_izin: { gizli: "SIR" }, anahtarlar: { groq: "SIR" }, buffer_hesap: "SIR", pod_nabiz: "1",
});

function kur(kv = {}) {
  const store = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const tg = [], dosyalar = [], b = { store, tg, dosyalar, gelen: null, dosyaOk: true };
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K",
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => void store.set(k, v),
      delete: async (k) => void store.delete(k),
    },
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (url.endsWith("/sendDocument")) { dosyalar.push({ ad: init.body.get("document").name, icerik: await init.body.get("document").text(), yazi: init.body.get("caption") }); return Response.json({ ok: b.dosyaOk, description: "hata" }); }
    if (url.endsWith("/getFile")) return Response.json({ ok: true, result: { file_path: "documents/f.json" } });
    if (url.includes("/file/botT/")) return b.gelen === null ? new Response("yok", { status: 404 }) : new Response(b.gelen);
    if (url.includes("api.telegram.org")) { tg.push({ metod: url.split("/").pop(), ...JSON.parse(init.body || "{}") }); return Response.json({ ok: true, result: { message_id: 9 } }); }
    return Response.json({});
  };
  const yolla = async (govde) => {
    let p;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(govde) }), env, { waitUntil: (x) => (p = x) });
    await p;
  };
  return Object.assign(b, {
    env,
    dokun: (data) => yolla({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    dosyaGonder: (gelen, file_name = "mert_yedek_2026-12-28.json", kim = 42) => { b.gelen = gelen; return yolla({ update_id: 1, message: { message_id: 8, from: { id: kim }, chat: { id: kim }, document: { file_id: "F", file_name, file_size: 1000, mime_type: "application/json" } } }); },
    o: { env, chatId: "42", messageId: null, a: { kvGet: async (_, k, v = null) => (store.has(k) ? JSON.parse(store.get(k)) : v), yazaraVer: async () => false } },
    json: (k) => JSON.parse(store.get(k) || "null"),
    son: () => tg.filter((m) => m.text).at(-1),
    tuslar: () => tg.filter((m) => m.text).at(-1).reply_markup.inline_keyboard.flat().map((t) => t.callback_data),
  });
}
const yedekle = async (kv = ESKI()) => { const b = kur(kv); await b.dokun("/yedek al"); return b.dosyalar[0].icerik; };

test("yedek dosyası sohbete gelir, içinde ayarlar ve işler var, şifre ve hesap kaydı yok", async () => {
  const b = kur(ESKI());
  await b.dokun("/yedek al");
  assert.match(b.dosyalar[0].ad, /^mert_yedek_\d{4}-\d\d-\d\d\.json$/);
  assert.match(b.dosyalar[0].yazi, /2 video kaydı, 2 kuyruk işi, 1 dizi/);
  const veri = JSON.parse(JSON.parse(b.dosyalar[0].icerik).veri);
  assert.deepEqual(JSON.parse(veri["is_yedek:g1"]), { baslik: "Bitmiş" });
  assert.equal(veri.wiz_sure, "30");
  assert.ok(!b.dosyalar[0].icerik.includes("SIR") && !("pod_nabiz" in veri));
  assert.match(b.son().text, /gönderildi[\s\S]*Son yedek/);
});

test("boş bota geri yükleme her şeyi getirir; otopilot kapalı gelir, vakti geçmiş yayın ve bitmiş iş geri girmez", async () => {
  const dosya = await yedekle(), b = kur();
  await b.dosyaGonder(dosya);
  assert.match(b.son().text, /Kuyruk: 1 kayıt[\s\S]*Otopilot kapalı gelir/);
  assert.equal(b.store.has("uret_kuyruk"), false, "düğmeye basılmadan yazılmaz");
  await b.dokun("/yedek geri");
  assert.deepEqual(b.json("otopilot"), { acik: false, video: 3 });
  assert.deepEqual(b.json("yayin_plani").map((x) => x.videoId), ["gelecekgele"]);
  assert.deepEqual(b.json("uretim_gecmis").map((x) => x.id), ["g2", "g1"]);
  assert.deepEqual(b.json("uret_kuyruk").map((x) => x.id), ["k1"]);
  assert.equal(b.store.get("yt_upload_mode"), "takvim");
  assert.equal(b.store.get("pod_bosta_sn"), "120");
  assert.deepEqual(b.json("inceleme"), { ders: "eski" });
  assert.match(b.dosyalar[0].yazi, /önceki hâlin/);
  await b.dokun("/yedek geri");
  assert.match(b.son().text, /süresi doldu/);
});

test("dolu botta bugünkü işler ve öğrenilenler kalır, eksikler eklenir", async () => {
  const dosya = await yedekle(), b = kur({ uret_kuyruk: [{ id: "yeni" }], diziler: [{ id: "d1", ad: "Yeni ad" }], inceleme: { ders: "yeni" }, uretim_gecmis: [{ id: "g3", ts: 3 }], uret_biten: ["k1"], wiz_sure: "60" });
  await b.dosyaGonder(dosya);
  await b.dokun("/yedek geri");
  assert.deepEqual(b.json("uret_kuyruk"), [{ id: "yeni" }]);
  assert.deepEqual(b.json("diziler"), [{ id: "d1", ad: "Yeni ad" }]);
  assert.deepEqual(b.json("inceleme"), { ders: "yeni" });
  assert.deepEqual(b.json("uretim_gecmis").map((x) => x.id), ["g3", "g2", "g1"]);
  assert.equal(b.store.get("wiz_sure"), "30");
});

test("geri yükleme yayın modunu değiştirecekse ve video herkese açılacaksa düğmeden önce açıkça yazılır", async () => {
  const oto = await yedekle({ ...ESKI(), yt_upload_mode: "auto", yayin_plani: [{ videoId: "gelecekgele", ts: Date.parse("2099-05-04T09:00:00Z") }] });
  const b = kur(); // hiç seçilmemiş mod elle onaydır
  await b.dosyaGonder(oto);
  assert.match(b.son().text, /📺 Yayın modu, biten video: gizli yüklenir, sen onaylarsın → <b>hemen herkese açılır<\/b>/);
  assert.match(b.son().text, /Yayın sırası: 1 video eklenir ve <b>herkese açılır<\/b>: 04\.05 12:00/);
  assert.equal(b.store.has("yt_upload_mode"), false);
  const ayni = kur({ yt_upload_mode: "auto" });
  await ayni.dosyaGonder(oto);
  assert.doesNotMatch(ayni.son().text, /Yayın modu/);
  const bozuk = kur({ yt_upload_mode: "takvim" });
  await bozuk.dosyaGonder(await yedekle({ ...ESKI(), yt_upload_mode: "bilinmeyen" }));
  await bozuk.dokun("/yedek geri");
  assert.equal(bozuk.store.get("yt_upload_mode"), "takvim");
});

test("değiştirilmiş, yabancı ya da bozuk dosya yüklenmez", async () => {
  const dosya = await yedekle(), x = JSON.parse(dosya);
  for (const [gelen, beklenen] of [
    [JSON.stringify({ ...x, veri: x.veri.replace("takvim", "auto") }), /içi değiştirilmiş/], [JSON.stringify({ ...x, ts: x.ts + 1 }), /içi değiştirilmiş/], ["{}", /yedek değil/], ["bozuk", /yedek değil/], [null, /indirilemedi/],
  ]) {
    const b = kur();
    await b.dosyaGonder(gelen);
    assert.match(b.son().text, beklenen);
    assert.equal(b.store.has("yedek_bekleyen"), false);
  }
});

test("başkasının gönderdiği yedek ve başka adlı dosya işlem başlatmaz", async () => {
  const dosya = await yedekle(), b = kur();
  await b.dosyaGonder(dosya, undefined, 99);
  assert.match(b.son().text, /Bu bot key'le açılır/);
  await b.dosyaGonder(dosya, "rapor.json");
  assert.equal(b.tg.filter((m) => m.text).length, 1);
  assert.equal(b.store.has("yedek_bekleyen"), false);
});

test("aynı yedek ikinci kez yüklenecek bir şey bulmaz; vazgeçince hiçbir şey değişmez", async () => {
  const kv = { ...ESKI(), otopilot: { acik: false, video: 3 }, uret_kuyruk: [{ id: "k1" }] }, dosya = await yedekle(kv), b = kur(kv);
  await b.dosyaGonder(dosya);
  assert.match(b.son().text, /zaten burada/);
  const c = kur();
  await c.dosyaGonder(dosya);
  assert.deepEqual(c.tuslar(), ["/yedek geri", "/yedek vazgec"]);
  await c.dokun("/yedek vazgec");
  assert.deepEqual([...c.store.keys()].filter((k) => !k.startsWith("webhook")), []);
});

test("önceki hâl gönderilemezse geri yükleme yapılmaz", async () => {
  const dosya = await yedekle(), b = kur();
  await b.dosyaGonder(dosya);
  b.dosyaOk = false;
  await b.dokun("/yedek geri");
  assert.match(b.son().text, /gönderilemedi/);
  assert.equal(b.store.has("uretim_gecmis"), false);
});

test("haftalık yedek pazar akşamı bir kez gelir, kapatılınca gelmez", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: Date.parse("2026-12-27T17:10:00Z") }); // pazar 20:10 İstanbul
  const b = kur(ESKI());
  await yedekZamanlayici(b.o);
  t.mock.timers.setTime(Date.parse("2026-12-27T17:25:00Z"));
  await yedekZamanlayici(b.o);
  assert.equal(b.dosyalar.length, 1);
  t.mock.timers.setTime(Date.parse("2027-01-03T16:00:00Z")); // pazar 19:00
  await yedekZamanlayici(b.o);
  assert.equal(b.dosyalar.length, 1);
  t.mock.timers.setTime(Date.parse("2027-01-03T17:10:00Z"));
  await yedekZamanlayici(b.o);
  assert.equal(b.dosyalar.length, 2);
  await b.dokun("/yedek oto");
  t.mock.timers.setTime(Date.parse("2027-01-10T17:10:00Z"));
  await yedekZamanlayici(b.o);
  assert.equal(b.dosyalar.length, 2);
});

test("yedek işleri yazarda yapılır: botun işlemci hakkı dolu geçmişe yetmez; kesilen iş yarım kalmaz", async () => {
  const b = kur(ESKI());
  const yazar = (b.env.YAZAR = nesneTaklit(SenaryoYazari, b.env));
  await b.dokun("/yedek");
  assert.match(b.son().text, /Henüz yok|henüz yok/); // ekran yazarı beklemez
  await b.dokun("/yedek al");
  assert.equal(b.dosyalar.length, 0);
  await yazar.calistir();
  assert.equal(b.dosyalar.length, 1);

  const c = kur(), dosya = b.dosyalar[0].icerik;
  const yazarC = (c.env.YAZAR = nesneTaklit(SenaryoYazari, c.env));
  await c.dosyaGonder(dosya);
  assert.equal(c.store.has("yedek_bekleyen"), false);
  await yazarC.calistir();
  assert.match(c.son().text, /Geri yüklersem/);
  const asil = c.env.CHAT_MEMORY.put;
  let kalan = 2; // iki kayıt yazıldıktan sonra bot güncellenir
  c.env.CHAT_MEMORY.put = async (...x) => (kalan-- > 0 ? asil(...x) : new Promise(() => {}));
  await c.dokun("/yedek geri");
  void yazarC.calistir();
  await new Promise((r) => setTimeout(r, 50));
  c.env.CHAT_MEMORY.put = asil;
  yazarC.yinele("7:/yedek geri");
  await yazarC.calistir();
  assert.match(c.son().text, /geri yüklendi/);
  assert.deepEqual([c.json("uret_kuyruk").length, c.json("uretim_gecmis").length, c.store.get("yt_upload_mode"), c.store.has("yedek_bekleyen")], [1, 2, "takvim", false]);
});

test("haftalık yedek de yazarda gider; Telegram düşerse aynı akşam yeniden denenir, senaryo uyarısı çıkmaz", async (t) => {
  t.mock.timers.enable({ apis: ["Date"], now: Date.parse("2026-12-27T17:10:00Z") });
  const b = kur(ESKI());
  const yazar = (b.env.YAZAR = nesneTaklit(SenaryoYazari, b.env));
  b.o.a.yazaraVer = async (env, ad, is) => (await env.YAZAR.get(ad).fetch("https://yazar/", { method: "POST", body: JSON.stringify(is) })).text();
  b.dosyaOk = false;
  await yedekZamanlayici(b.o);
  await yazar.calistir();
  assert.equal(b.json("yedek"), null);
  b.dosyaOk = true;
  t.mock.timers.setTime(Date.parse("2026-12-27T17:25:00Z"));
  await yedekZamanlayici(b.o);
  await yazar.calistir();
  assert.equal(b.json("yedek").ts, Date.parse("2026-12-27T17:25:00Z"));
  await yedekZamanlayici(b.o);
  await yazar.calistir();
  assert.equal(b.dosyalar.length, 2); // biri düştü, biri gitti
  assert.equal(b.tg.filter((m) => m.text).length, 0);
});
