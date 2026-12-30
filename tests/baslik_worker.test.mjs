// Başlık tazeleme: yalnız geride kalan video önerilir, başlık yalnız dokununca değişir, sonuç üç gün sonra ölçülür, eskisi geri gelir.
import "./ozelliksiz.mjs";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { mock, test } from "node:test";
import { gerideKalanlar } from "../video/telegram/baslik.js";
import { runpodTaklit } from "./runpod_taklit.mjs";

const { default: worker } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const SAAT = 3600000, GUN = 24 * SAAT;
const kimlik = (n) => `video${String(n).padStart(6, "0")}`, V = kimlik(1);
const video = (n, izlenme, yas, ek = {}) => ({ id: kimlik(n), baslik: `Video ${n} <3`, ts: Date.now() - yas, izlenme, ...ek });
const ESKILER = () => [300, 320, 280, 310, 290, 305].map((x, i) => video(i + 10, x, (5 + i) * GUN));
const UC = ["Kopan Halatın Ucunda Kim Vardı Acaba?", "Son Düğüm Yirmi Metre Yukarıda Çözülüyor", "Fırtınada Tek Eliyle Tuttuğu Tekne"];

function kur({ videolar, kv = {}, yaz = () => ({ basliklar: UC }) } = {}) {
  const store = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const tg = [], b = { store, tg, videolar, yaz, istekler: [], yazilan: [], hata: "" };
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", YOUTUBE_CLIENT_ID: "a", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "c",
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) },
  };
  const yanit = (v) => ({
    id: v.id, snippet: { title: v.baslik, description: v.aciklama || "Kaptan halatı bırakmaz. #shorts https://a.b", publishedAt: new Date(v.ts).toISOString(), categoryId: "24", tags: ["deniz"], defaultLanguage: "tr" },
    status: { privacyStatus: v.gizli ? "private" : "public" }, statistics: { viewCount: String(v.izlenme) }, ...(v.ceviri ? { localizations: { en: { title: "x" } } } : {}),
  });
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    const j = (x) => Response.json(x);
    if (url.includes("api.telegram.org")) { tg.push({ metod: url.split("/").pop(), ...JSON.parse(init.body || "{}") }); return j({ ok: true, result: { url: "https://w/", message_id: 900 } }); }
    if (url.includes("runpod.io")) return runpodTaklit(url, init, []);
    if (url.includes("oauth2")) return j({ access_token: "t" });
    if (url.includes("groq.com")) {
      const g = JSON.parse(init.body).messages.map((m) => m.content).join("\n");
      b.istekler.push(g);
      return j({ choices: [{ message: { content: JSON.stringify(b.yaz(g) ?? "yok") } }] });
    }
    if (url.includes("/channels")) return j({ items: [{ snippet: { title: "Kanal" }, statistics: { subscriberCount: 5, viewCount: 900, videoCount: b.videolar.length }, contentDetails: { relatedPlaylists: { uploads: "U" } } }] });
    if (url.includes("playlistItems")) return j({ items: b.videolar.map((v) => ({ contentDetails: { videoId: v.id } })) });
    if (url.includes("/videos?") && init.method === "PUT") {
      if (b.hata) return Response.json({ error: { message: b.hata } }, { status: 403 });
      const { id, snippet } = JSON.parse(init.body);
      b.yazilan.push(snippet);
      b.videolar.find((v) => v.id === id).baslik = snippet.title;
      return j({ id });
    }
    if (url.includes("/videos?")) { const id = new URL(url).searchParams.get("id"); return j({ items: b.videolar.filter((v) => id.split(",").includes(v.id)).map(yanit) }); }
    return j({});
  };
  return Object.assign(b, {
    dokun: async (data) => {
      let p;
      await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }) }), env, { waitUntil: (x) => (p = x) });
      await p;
    },
    zaman: () => worker.scheduled({}, env),
    json: (k) => JSON.parse(store.get(k) || "null"),
    son: () => tg.filter((m) => m.text).at(-1),
    tus: (ad) => (b.son().reply_markup?.inline_keyboard || []).flat().find((t) => t.text.includes(ad))?.callback_data,
    metinler: (r) => tg.filter((m) => r.test(m.text || "")),
  });
}
/** Saati sabitler; ilerlet(ms) ile geçer. */
async function saatle(is) {
  mock.timers.enable({ apis: ["Date"], now: Date.parse("2026-12-30T14:00:00+03:00") });
  try { await is((ms) => mock.timers.setTime(Date.now() + ms)); } finally { mock.timers.reset(); }
}
const GECMIS = { uretim_gecmis: [{ id: "g1", videoId: V, baslik: "V", tur: "short", durum: "yayinda", ts: 1 }], "is_yedek:g1": { id: "g1", konu: "k", seslendirmeler: ["Halat koptu.", "Tekne kayalara gidiyor!"] } };

test("yalnız izlenmesi oturmuş, tipik videonun yarısını almamış ve daha denenmemiş video geride sayılır", () => {
  const liste = [...ESKILER(), video(1, 90, 6 * GUN), video(2, 40, 8 * GUN), video(3, 5, GUN), video(4, 5, 90 * GUN), video(5, 200, 6 * GUN), video(6, 1, 6 * GUN)];
  assert.deepEqual(gerideKalanlar(liste, { [kimlik(6)]: {} }).map((v) => v.id), [kimlik(2), kimlik(1)]);
  assert.deepEqual(gerideKalanlar(liste.slice(-4), {}), []); // tipik video bilinmiyor
});

test("öneri videonun sözlerinden yazılır; bozuk, uzun, yinelenen başlık elenir ve dokunmadan hiçbir şey değişmez", () =>
  saatle(async () => {
    const b = kur({ videolar: [...ESKILER(), video(1, 60, 6 * GUN)], kv: GECMIS, yaz: () => ({ basliklar: ["kısa", "video 1 3", `"${UC[0]}" #shorts`, UC[0], "a".repeat(120), "Yaşlı kaptan <b>son anda</b> fırtınada kurtarıldı", UC[1]] }) });
    await b.dokun("/basliklar");
    assert.match(b.son().text, /1\.<\/b> Video 1 &lt;3\n +👁 60, tipik videon 303/);
    await b.dokun(b.tus("1"));
    assert.match(b.istekler[0], /Halat koptu\. Tekne kayalara gidiyor!/);
    assert.match(b.istekler[0], /en çok izlenen başlıklar: \["Video 11 <3","Video 13 <3","Video 15 <3"\]/);
    assert.deepEqual(b.json("baslik_oneri")[V].liste, UC.slice(0, 2));
    assert.match(b.son().text, /Şimdiki: Video 1 &lt;3[\s\S]*1\.<\/b> Kopan Halatın/);
    assert.equal(b.yazilan.length, 0);
    await b.dokun(b.tus("Başka Üç")); // beğenilmeyenler isteğe girer, aynı başlık yeniden önerilmez: iki yeni başlık çıkmazsa söylenir
    assert.match(b.istekler[1], /Beğenilmeyen öneriler, bunlara benzemesin: \["Kopan Halatın/);
    assert.match(b.son().text, /yeni başlık yazamadım/);
  }));

test("seçilen başlık öteki alanlar korunarak yazılır; eski mesajdaki düğme yenilenen öneriyi yazmaz, hata söylenir", () =>
  saatle(async (ilerlet) => {
    const b = kur({ videolar: [...ESKILER(), video(1, 60, 6 * GUN, { ceviri: true })], kv: GECMIS });
    await b.dokun(`/basliklar yaz ${V}`);
    const eskiTus = b.tus("✅ 2");
    ilerlet(1000);
    b.yaz = () => ({ basliklar: ["Dalgaların Arasında Kalan Son Halat", "Kaptan Neden Tekneyi Bırakmıyor?"] });
    await b.dokun(b.tus("Başka Üç"));
    await b.dokun(eskiTus);
    assert.equal(b.yazilan.length, 0);
    assert.match(b.son().text, /Öneriler yenilenmiş[\s\S]*Dalgaların Arasında/);
    b.hata = "quota <exceeded>";
    await b.dokun(b.tus("✅ 1"));
    assert.match(b.son().text, /Değiştirilemedi: quota &lt;exceeded&gt;/);
    assert.equal(b.json("baslik_deneme"), null);
    b.hata = "";
    await b.dokun(b.tus("✅ 1"));
    assert.deepEqual(b.yazilan, [{ title: "Dalgaların Arasında Kalan Son Halat", description: "Kaptan halatı bırakmaz. #shorts https://a.b", categoryId: "24", tags: ["deniz"], defaultLanguage: "tr" }]);
    assert.match(b.son().text, /Başlık değişti\. 3 gün sonra[\s\S]*Çevirilerini de birazdan/);
    const d = b.json("baslik_deneme")[V];
    assert.deepEqual([d.eski, d.izlenme, Math.round(d.once)], ["Video 1 <3", 60, 10]); // 6 günde 60
    assert.equal(b.json("ceviri_sira")[0].id, V);
  }));

test("YouTube başlığı vermezse öneri istenmez, video okunamadı denir", () =>
  saatle(async () => {
    const b = kur({ videolar: [...ESKILER(), video(1, 60, 6 * GUN, { baslik: undefined })], kv: GECMIS });
    await b.dokun(`/basliklar yaz ${V}`);
    assert.match(b.son().text, /Video YouTube'dan okunamadı/);
    assert.equal(b.istekler.length, 0);
  }));

const degismis = async (kv = {}) => {
  const b = kur({ videolar: [...ESKILER(), video(1, 60, 6 * GUN)], kv: { ...GECMIS, ...kv } });
  await b.dokun(`/basliklar yaz ${V}`);
  await b.dokun(b.tus("✅ 1"));
  return b;
};

test("düğmeye iki kez basılınca asıl başlık kayıttan silinmez", () =>
  saatle(async () => {
    const b = kur({ videolar: [...ESKILER(), video(1, 60, 6 * GUN)], kv: GECMIS });
    await b.dokun(`/basliklar yaz ${V}`);
    const ilk = b.tus("✅ 1");
    await b.dokun(ilk);
    await b.dokun(ilk);
    assert.equal(b.json("baslik_deneme")[V].eski, "Video 1 <3");
    await b.dokun(`/basliklar geri ${V}`);
    assert.equal(b.videolar.at(-1).baslik, "Video 1 <3");
  }));

test("üç gün sonra sonuç bir kez söylenir: artış işe yaradı, azalış fark ettirmedi ve eski başlık geri gelir", () =>
  saatle(async (ilerlet) => {
    const b = await degismis();
    ilerlet(2 * GUN);
    await b.zaman();
    assert.equal(b.metinler(/İŞE YARADI|FARK ETTİRMEDİ/).length, 0);
    ilerlet(GUN + SAAT);
    b.videolar.at(-1).izlenme = 60 + 5;
    await b.zaman();
    ilerlet(4 * SAAT);
    await b.zaman();
    const [m, ...fazla] = b.metinler(/FARK ETTİRMEDİ/);
    assert.equal(fazla.length, 0);
    assert.match(m.text, /Önce günde 10, sonra günde 2 izlenme/);
    await b.dokun(m.reply_markup.inline_keyboard[0][1].callback_data.slice(1));
    assert.equal(b.videolar.at(-1).baslik, "Video 1 <3");
    assert.equal(b.json("baslik_deneme")[V].durum, "geri");
    await b.dokun(`/basliklar geri ${V}`);
    assert.match(b.son().text, /geri alınacak bir başlığı yok/);

    const c = await degismis();
    ilerlet(3 * GUN + SAAT);
    c.videolar.at(-1).izlenme = 60 + 90;
    await c.zaman();
    assert.match(c.metinler(/İŞE YARADI/)[0].text, /Önce günde 10, sonra günde 30 izlenme/);
    await c.dokun("/basliklar");
    assert.match(c.son().text, /Değiştirdiklerin[\s\S]*işe yaradı: günde 10 iken günde 30/);
  }));

test("haberler kapalıysa sonuç yalnız ekranda durur; başlığı Mert sonradan değiştirdiyse sonuç çıkarılmaz", () =>
  saatle(async (ilerlet) => {
    const b = await degismis({ karne_kapali: "1" });
    ilerlet(3 * GUN + SAAT);
    await b.zaman();
    assert.equal(b.metinler(/İŞE YARADI|FARK ETTİRMEDİ/).length, 0);
    assert.equal(b.json("baslik_deneme")[V].durum, "degismedi");
    const c = await degismis();
    c.videolar.at(-1).baslik = "Elle yazdığım başlık";
    ilerlet(3 * GUN + SAAT);
    await c.zaman();
    assert.equal(c.json("baslik_deneme")[V].durum, undefined);
  }));
