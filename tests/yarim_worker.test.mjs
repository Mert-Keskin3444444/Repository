// Bot işin ortasında kapanıp açılınca kaldığı yeri bilir.
import "./ozelliksiz.mjs";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";

const { default: worker } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const DK = 60000;

function kur(kv = {}, dis = () => null) {
  const store = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const tg = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", YOUTUBE_CLIENT_ID: "a", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "c",
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) },
  };
  globalThis.fetch = async (url, init = {}) => {
    if (String(url).includes("api.telegram.org")) {
      tg.push(JSON.parse(init.body || "{}"));
      return Response.json({ ok: true, result: { message_id: 900 } });
    }
    return dis(String(url), init) || Response.json({ access_token: "t", items: [] });
  };
  const kisi = { from: { id: 42 }, chat: { id: 42 } };
  const gonder = async (update) => {
    let is;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(update) }), env, { waitUntil: (p) => (is = p) });
    return is;
  };
  return {
    env, tg, yarim: () => JSON.parse(store.get("yarim_isler") || "[]"),
    dokun: (data) => gonder({ callback_query: { id: "1", data, from: kisi.from, message: { message_id: 7, chat: kisi.chat } } }),
    yaz: (text) => gonder({ message: { text, ...kisi } }),
    zaman: () => worker.scheduled({}, env),
    haberler: () => tg.filter((m) => /YARIM KALAN/.test(m.text || "")),
    son: () => tg.filter((m) => m.text).at(-1),
  };
}

test("iş sürerken kayıtta durur, bitince ya da hata verince silinir", async () => {
  let ortada;
  const b = kur({}, (url) => { if (url.includes("youtube/v3/videos")) ortada ||= b.yarim(); return null; });
  await b.dokun("/yayinla abcdefghijk");
  assert.equal(ortada?.[0]?.komut, "/yayinla abcdefghijk");
  assert.deepEqual(b.yarim(), []);
  await b.yaz("/yayinla abcdefghijk"); // yazılan komut da izlenir
  assert.deepEqual(b.yarim(), []);
  await b.dokun("/kuyruk"); // yalnız okuyan ekran kayda hiç girmez
  assert.deepEqual(b.yarim(), []);
});

test("bot işin ortasında kapanırsa bir kez haber verir, Devam Et aynı işi sürdürür", async () => {
  const b = kur({ yarim_isler: [{ komut: "/yayinla abcdefghijk", ts: Date.now() - 5 * DK }, { komut: "/ceviri abcdefghijk", ts: Date.now() - 10000 }, { komut: "/trend", ts: Date.now() - 2 * 86400000 }] });
  await b.zaman();
  await b.zaman();
  assert.equal(b.haberler().length, 1);
  assert.match(b.haberler()[0].text, /Videoyu yayınlama/);
  assert.ok(!/çeviri|Gündem/.test(b.haberler()[0].text), "süren ve eskimiş iş yarım sayılmaz");
  assert.deepEqual(b.haberler()[0].reply_markup.inline_keyboard[0], [{ text: "▶️ Devam Et: Videoyu yayınlama", callback_data: "/yayinla abcdefghijk" }]);
  await b.dokun("/yayinla abcdefghijk");
  assert.ok(!b.yarim().some((x) => x.komut.startsWith("/yayinla")));
});

test("onarıcı iki gün susarsa Mert'e bir kez yazılır", async () => {
  const b = kur({ onarim_nabiz: String(Date.now() - 3 * 86400000) });
  await b.zaman();
  await b.zaman();
  assert.equal(b.tg.filter((m) => /KENDİNİ ONARMA DURMUŞ/.test(m.text || "")).length, 1);
  const hic = kur();
  await hic.zaman();
  assert.ok(!hic.tg.some((m) => /ONARMA DURMUŞ/.test(m.text || "")));
});

test("nerede kaldık: üretim, kuyruk, bekleyen yazım, yayın ve yarım iş tek ekranda", async () => {
  const simdi = Date.now();
  const b = kur({
    uretim_durum: { id: "a1", baslik: "Kayıp <Fener>", asama: "1/2 Görüntü", ts: simdi }, uret_kuyruk: [{ id: "a1", baslik: "Kayıp <Fener>" }, { id: "a2", baslik: "b" }], asistan_bekleyen: [{ konu: "x" }],
    yayin_plani: [{ videoId: "v", ts: simdi + 86400000 }], yarim_isler: [{ komut: "/ceviri v", ts: simdi - 5 * DK }], hata_defteri: [{ durum: "yeni" }, { durum: "onarildi" }],
  });
  await b.yaz("Nerede kaldık?");
  assert.match(b.son().text, /Üretiliyor: <b>Kayıp &lt;Fener&gt;[\s\S]*2 iş[\s\S]*bekleyen senaryo: <b>1[\s\S]*Sıradaki yayın[\s\S]*<b>1 iş[\s\S]*çeviri ekleme/);
  const bos = kur();
  await bos.dokun("/nerede");
  assert.match(bos.son().text, /üretilen video yok[\s\S]*Kuyruk boş[\s\S]*Yarım kalan iş yok/);
});
