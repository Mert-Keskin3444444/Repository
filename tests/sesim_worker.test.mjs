// Kendi sesim: yalnız o anda konuşulan ve metne uyan kayıt alınır, Mert açmadan videoya girmez, silince iz kalmaz.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { videoAyari } from "../video/telegram/ayar.js";
import { sozTutuyor } from "../video/telegram/sesim.js";

const worker = (await import("../video/telegram/cloudflare_worker.js")).default;
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const METIN = "Merhaba, bu benim kendi sesim. Size öyle bir hikâye anlatacağım ki, inanamayacaksınız! Hazır mısınız? O zaman arkanıza yaslanın, başlıyoruz.";
const KAYIT = new Uint8Array(20000).map((_, i) => i % 256);

function kur({ duyulan = METIN, dosya = true } = {}) {
  const store = new Map(), tg = [], b = { duyulan, dosya };
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", POD_ESKI_ANAHTAR: "ESKI", GROQ_API_KEY: "G",
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null, tur = o?.type || o; return v && tur === "json" ? JSON.parse(v) : v && tur === "arrayBuffer" ? new Response(v).arrayBuffer() : v; },
      put: async (k, v) => void store.set(k, v),
      delete: async (k) => void store.delete(k),
    },
  };
  let indirme = 0;
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (url.includes("/file/botT/")) { indirme++; if (!b.dosya && indirme > 1) throw new Error(`indirilemedi ${url}`); return new Response(KAYIT); }
    if (url.includes("audio/transcriptions")) return Response.json(b.duyulan ? { text: b.duyulan } : { error: { message: "dolu" } });
    if (url.endsWith("/getFile")) return Response.json({ ok: true, result: { file_path: "voice/f.oga" } });
    if (url.includes("api.telegram.org")) tg.push(JSON.parse(init.body || "{}"));
    return Response.json({ ok: true, result: { message_id: 9 } });
  };
  const yolla = async (govde) => {
    let p;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(govde) }), env, { waitUntil: (x) => (p = x) });
    await p;
  };
  const son = () => tg.filter((m) => m.text).at(-1);
  return Object.assign(b, {
    store, tg, son,
    dokun: (data) => yolla({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    oku: async (ek = {}, ses = {}) => {
      await b.dokun("/sesim kaydet");
      await yolla({ update_id: 1, message: { message_id: 8, from: { id: 42 }, chat: { id: 42 }, voice: { file_id: "V", duration: 10, file_size: 20000, ...ses }, reply_to_message: { text: son().text }, ...ek } });
    },
    ayar: () => videoAyari(env, async (_, k, v = null, tur) => { const x = store.get(k); return x === undefined ? v : tur === "json" ? JSON.parse(x) : x; }),
    podIstegi: (anahtar) => worker.fetch(new Request("https://w/kuyruk_api/sesim", { headers: { "x-mert-key": anahtar } }), env, {}),
  });
}

test("okunan metin saklanır, kapalı gelir; Mert açınca işe girer ve pod aynı baytları alır", async () => {
  const b = kur();
  await b.dokun("/sesim kaydet");
  assert.ok(b.son().text.endsWith(METIN) && b.son().reply_markup.force_reply);
  await b.oku();
  assert.match(b.son().text, /Sesini tanıdım[\s\S]*ilk videoda duyacaksın[\s\S]*kapalı[\s\S]*10 sn/);
  assert.equal("sesim" in (await b.ayar()), false);
  await b.dokun("/sesim ac");
  assert.equal((await b.ayar()).sesim, METIN);
  const r = await b.podIstegi("K");
  assert.equal(b.store.get("sesim_kayit").byteLength, KAYIT.length, "ham bayt: metne çevirmek botun işlemci hakkını yer");
  assert.deepEqual(new Uint8Array(await r.arrayBuffer()), KAYIT);
  for (const anahtar of ["baska", "ESKI"]) assert.equal((await b.podIstegi(anahtar)).status, 401, anahtar);
  await b.dokun("/video_ayar");
  assert.match(b.son().text, /kendi sesin/);
});

test("silince kayıt, söz ve podun alacağı ses gider", async () => {
  const b = kur();
  await b.oku();
  await b.dokun("/sesim ac");
  await b.dokun("/sesim sil");
  assert.match(b.son().text, /silindi/);
  assert.deepEqual([...b.store.keys()].filter((k) => k.startsWith("sesim")), []);
  assert.equal((await b.podIstegi("K")).status, 404);
  assert.equal("sesim" in (await b.ayar()), false);
});

test("iletilen ses, yazı, uzunluğu uymayan ve metne uymayan kayıt alınmaz; nedeni söylenir", async () => {
  for (const [kurulum, ek, ses, neden] of [
    [{}, { forward_origin: { type: "user" } }, {}, /kendin konuşarak/],
    [{}, { voice: undefined, audio: { file_id: "A", duration: 10 } }, {}, /kendin konuşarak/],
    [{}, { voice: undefined, text: "merhaba" }, {}, /kendin konuşarak/],
    [{}, {}, { duration: 2 }, /2 sn sürdü/],
    [{}, {}, { duration: 60 }, /60 sn sürdü/],
    [{ duyulan: "Bugün hava çok güzel, <b>sahile</b> gidelim" }, {}, {}, /metne uymadı[\s\S]*Bugün hava/],
    [{ duyulan: "" }, {}, {}, /yazıya dökülemedi/],
    [{ dosya: false }, {}, {}, /indirilemedi/],
  ]) {
    const b = kur(kurulum);
    await b.oku(ek, ses);
    assert.match(b.son().text, neden);
    assert.ok(!b.son().text.includes("botT"), "dosya adresi yazılmaz");
    assert.deepEqual([...b.store.keys()].filter((k) => k.startsWith("sesim")), []);
  }
});

test("yeniden kayıt eskisinin yerine geçer, açık kalır; kelimesi değişmişse gerçekten söylenen saklanır", async () => {
  const b = kur();
  await b.oku();
  await b.dokun("/sesim ac");
  b.duyulan = METIN.replace("Hazır mısınız?", "Hazır mıyız?");
  await b.oku();
  assert.equal((await b.ayar()).sesim, b.duyulan);
});

test("söz benzerliği sıraya bakar", () => {
  assert.equal(sozTutuyor(METIN, METIN.toLocaleUpperCase("tr")), 1);
  assert.ok(sozTutuyor(METIN, `${METIN} ${METIN}`) < 0.6);
  assert.ok(sozTutuyor(METIN, METIN.split(" ").reverse().join(" ")) < 0.5);
  assert.equal(sozTutuyor(METIN, ""), 0);
});
