// Mert istemeden pod açılmaz (28 Aralık): zamanlayıcı, yarım iş, üretim saati, eksik bakiye ya da yabancı biri podu açamaz. Tek istisna
// onun 30 Aralık ve 2 Ocak sözleriyle günde en çok altı kez açılan deneme videolarıdır (DENEME_SAATLERI, otopilot_worker.test.mjs).
import "./ozelliksiz.mjs";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { kurucuBaglantisi } from "../video/telegram/site.js";
import { podAcan, runpodTaklit } from "./runpod_taklit.mjs";

const { default: worker } = await import("../video/telegram/cloudflare_worker.js");
const is = (id) => ({ id, konu: "Kapı", baslik: "Kapı", tarz: "Anime", sahne_promptlari: ["p"], seslendirmeler: ["s"], sure: 5 });

function kur(kv = {}, pods = [{ id: "eski1", name: "mert-engine-a40-auto", desiredStatus: "EXITED" }]) {
  const store = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const runpod = [], tg = [], sorulan = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", YOUTUBE_CLIENT_ID: "i", YOUTUBE_CLIENT_SECRET: "s", YOUTUBE_REFRESH_TOKEN: "r",
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => void store.set(k, v),
      delete: async (k) => void store.delete(k),
    },
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    // Kapalı üretim podu listede duruyor: yalnız "yeni pod" değil, onu sürdürmek de açmaktır.
    if (url.includes("runpod.io")) return runpodTaklit(url, init, runpod, { pods });
    if (url.includes("oauth2.googleapis.com")) return Response.json({ access_token: "x" }); // YouTube kopuksa pod Mert'e sorulmadan açılmaz
    if (url.includes("groq.com") && String(init.body).includes("Sen Mert'in Telegram botundaki")) return sorulan.push(init.body), Response.json({ choices: [{ message: { content: "Tamam." } }] });
    if (url.includes("api.telegram.org")) tg.push({ metod: url.split("/").pop(), ...JSON.parse(init.body || "{}") });
    return Response.json(url.includes("api.telegram.org") ? { ok: true, result: { message_id: 1, url: "https://w/" } } : {});
  };
  const gonder = async (govde) => {
    const biten = [];
    const headers = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
    await worker.fetch(new Request("https://w/", { method: "POST", headers, body: JSON.stringify(govde) }), env, { waitUntil: (p) => biten.push(p) });
    await Promise.all(biten);
  };
  const dokun = (data, kim = 42) => gonder({ callback_query: { id: "1", data, from: { id: kim }, message: { message_id: 7, chat: { id: kim } } } });
  const yaz = (text) => gonder({ message: { text, from: { id: 42 }, chat: { id: 42 } } });
  return { env, store, runpod, tg, sorulan, dokun, yaz, acan: () => runpod.filter(podAcan).length };
}

test("zamanlayıcı iki gün boyunca hiçbir saatte pod açmaz: kuyruk dolu, iş yarım, üretim saati gelmiş, fabrika açık kalmış", async (t) => {
  const basla = Date.UTC(2026, 11, 26, 21, 0); // cumartesi gecesi: pazar günkü film teklifi de içinde
  t.mock.timers.enable({ apis: ["Date"], now: basla });
  const b = kur({
    uret_kuyruk: [is("a1"), is("b2")],
    uretim_durum: { id: "a1", baslik: "Kapı", asama: "2/6", ts: basla, bas: basla },
    panel_ayar: { uyari: 20, rapor: 9, hatirlat: 18 },
    otofabrika_mode: "on", otofabrika_kalan: "3",
    yayin_plani: [{ videoId: "v1", baslik: "B", ts: basla + 3600000 }],
    sesim: { acik: true, secili: "s1", sesler: [{ id: "s1", ad: "Ses", soz: "s", sn: 9, ts: basla, istek: basla }] },
  });
  for (let i = 0; i < 2 * 96; i++) {
    t.mock.timers.setTime(basla + i * 15 * 60000);
    await worker.scheduled({}, b.env, {});
    // Kapanmakta olan pod ya da başkası kuyruğu sorsa da
    if (i % 8 === 0) await worker.fetch(new Request("https://w/kuyruk_api", { headers: { "x-mert-key": "K" } }), b.env, {});
  }
  assert.ok(b.runpod.length >= 192, "zamanlayıcı RunPod'a gerçekten bakıyor");
  assert.ok(b.tg.some((m) => /YARIDA KALDI/.test(m.text)) && b.tg.some((m) => /ÜRETİM VAKTİ/.test(m.text)), "yarım iş ve üretim saati gerçekten geçti");
  assert.equal(b.acan(), 0);
});

test("podu yalnız Mert'in dokunuşu açar", async () => {
  const b = kur({ uret_kuyruk: [is("a1")] });
  for (const komut of ["/uret_baslat", "/otofabrika ac 3", "/ac", "/ac eski1", "/olustur_pod NVIDIA A40"]) await b.dokun(komut, 999);
  assert.equal(b.acan(), 0);
  await b.dokun("/uret_baslat");
  assert.ok(b.acan() >= 1);
});

test("kuyruk boşken pod yalnız istenmiş klon örneği için ve yine Mert'in dokunuşuyla açılır", async () => {
  const ses = { id: "s1", ad: "Ses", soz: "s", sn: 9, ts: 1 };
  for (const [istek, acilir] of [[undefined, false], [Date.now(), true]]) {
    const b = kur({ sesim: { acik: false, secili: "", sesler: [{ ...ses, istek }] } });
    await b.dokun("/sesim dene s1");
    if (!istek) { // istek düğmeyle geldi; pod hâlâ kapalı
      assert.equal(b.acan(), 0);
      await b.dokun("/sesim sil s1");
    }
    await b.dokun("/uret_baslat");
    assert.equal(b.acan() >= 1, acilir);
    assert.match(b.tg.filter((m) => m.text).at(-1).text, acilir ? /Klonlanan sesin örneği[\s\S]*kendini kapatır/ : /Kuyruk boş/);
  }
});

test("site de Mert'in kapısından geçer: girişsiz istek ve Araçlar'ın okuma ekranları pod açmaz", async () => {
  const b = kur({ uret_kuyruk: [is("a1")] });
  const istek = async (uc, veri, oturum) => { const r = await worker.fetch(new Request(`https://w/site/api/${uc}`, { method: "POST", headers: oturum ? { Authorization: `Bearer ${oturum}` } : {}, body: JSON.stringify(veri) }), b.env, {}); return { oturum: r.headers.get("set-cookie")?.match(/oturum=([^;]+)/)?.[1], ...(await r.json()) }; };
  for (const uc of ["komut", "ekran"]) for (const oturum of ["", `1999999999.${"a".repeat(64)}`]) assert.equal((await istek(uc, { komut: "/uret_baslat" }, oturum)).ok, false);
  const { oturum } = await istek("giris", { kod: (await kurucuBaglantisi(b.env)).split("#giris=")[1] });
  for (const komut of ["/otopilot", "/otopilot ac", "/takvim", "/karne", "/ac", "/ac eski1", "/olustur_pod NVIDIA A40"]) await istek("ekran", { komut }, oturum);
  assert.equal(b.acan(), 0);
  assert.ok((await istek("ekran", { komut: "/uret_baslat" }, oturum)).ok);
  assert.ok(b.acan() >= 1);
});

// Bot "TikTok'u bağlayayım mı?" diye sorunca yazılan "aç" ücretli pod açıyordu.
const dedi = (soz, dk = 1) => ({ "chat:42": [{ role: "user", parts: [{ text: "x" }], ts: 1 }, { role: "model", parts: [{ text: soz }], yanit: Date.now() - dk * 60000 }] });
test("yazıyla pod yalnız adıyla ve açık emirle açılır: tek söz, soru ve olumsuz cümle açmaz", async () => {
  for (const soz of [
    "aç", "Aç", "ac", "aç!", "start", "on", "başlat", "çalıştır", "kaldır", "tamam aç", "evet başlat", "hadi aç", "aç bakalım", "yeniden başlat", "hepsini aç", "tekrar çalıştır",
    "podu açma", "vds açma sakın", "pod açık mı", "podu açayım mı", "pod açıldı mı", "sunucu açılsın mı", "pod neden açık", "vds aç mı dedim", "podu kim açtı",
  ]) for (const kv of [{}, dedi("TikTok'u bağlayayım mı?"), dedi("Üretimi başlatayım mı?")]) {
    const b = kur({ uret_kuyruk: [is("a1")], ...kv });
    await b.yaz(soz);
    assert.equal(b.acan(), 0, soz);
  }
  for (const soz of ["podu aç", "pod aç", "vds'yi aç", "sunucuyu başlat", "hadi podu aç", "makineyi çalıştır"]) {
    const b = kur({ uret_kuyruk: [is("a1")] });
    await b.yaz(soz);
    assert.ok(b.acan() >= 1, soz);
  }
});

test("tek söz konuşmanın devamıysa asistana gider; açık podu kapatmak tek sözle kalır", async () => {
  const ACIK = [{ id: "acik1", name: "mert-engine-h100-auto", desiredStatus: "RUNNING" }];
  // [bot az önce ne dedi, Mert ne yazdı, asistana gider mi, açık podlar]
  for (const [kv, soz, asistan, pods] of [
    [dedi("TikTok'u bağlayayım mı?"), "aç", true], [{}, "aç", true], [{}, "kaldır", true], [dedi("Hangisini istemiyorsun?"), "sil", true],
    [dedi("Otopilot açık, günde 1 video."), "kapat", true], [dedi("Otopilot açık, günde 1 video."), "kapat", false, ACIK], [{}, "kapat", false, ACIK], [{}, "kapat", false], [dedi("Otopilot açık.", 30), "kapat", false],
    [dedi("Hangi hesabı bağlayalım?"), "youtube", true], [dedi("YouTube bağlı."), "youtube", false], [{}, "youtube", false], [dedi("Neler yapayım?"), "kuyruk", false], [dedi("Neler yapayım?"), "bakiye", false],
  ]) {
    const b = kur(kv, pods);
    await b.yaz(soz);
    assert.equal(b.sorulan.length > 0, asistan, `${JSON.stringify(kv).slice(0, 160)} → ${soz}`);
    assert.equal(b.runpod.some((g) => g.islem === "durdur"), Boolean(pods), soz);
  }
});
