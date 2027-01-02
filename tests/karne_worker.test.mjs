// Haftalık karne ve patlayan video haberi: gerçek Worker girişi, sahte Telegram ve YouTube, elle ilerletilen saat.
import "./ozelliksiz.mjs";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { mock, test } from "node:test";
import { haberleriBul, neTutuyor, tutanDersi } from "../video/telegram/karne.js";
import { nesneTaklit } from "./nesne_taklit.mjs";
import { degistiren, runpodTaklit } from "./runpod_taklit.mjs";

const { default: worker, SenaryoYazari } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const SAAT = 3600000, GUN = 24 * SAAT;
const PAZARTESI = Date.parse("2026-12-28T10:05:00+03:00");
const kimlik = (n) => `video${String(n).padStart(6, "0")}`;
const video = (n, izlenme, yas, ek = {}) => ({ id: kimlik(n), baslik: `Video ${n} <3`, ts: Date.now() - yas, izlenme, begeni: 5, yorum: 2, ...ek });

function kur({ kv = {}, videolar = [], abone = 110, izlenme = 5000 } = {}) {
  const store = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const tg = [], runpod = [], b = { store, tg, runpod, videolar, okuma: 0, ytYok: false };
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", YOUTUBE_CLIENT_ID: "a", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "c",
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => void store.set(k, v),
      delete: async (k) => void store.delete(k),
    },
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    const j = (x) => Response.json(x);
    if (url.includes("api.telegram.org")) { tg.push({ metod: url.split("/").pop(), ...JSON.parse(init.body || "{}") }); return j({ ok: true, result: { url: "https://w/", message_id: 900 } }); }
    if (url.includes("runpod.io")) return runpodTaklit(url, init, runpod);
    if (url.includes("oauth2")) return j(b.ytYok ? {} : { access_token: "t" });
    if (url.includes("/channels")) return j({ items: [{ snippet: { title: "Kanal" }, statistics: { subscriberCount: abone, viewCount: izlenme, videoCount: b.videolar.length }, contentDetails: { relatedPlaylists: { uploads: "U" } } }] });
    if (url.includes("playlistItems")) { b.okuma++; return j({ items: b.videolar.map((v) => ({ contentDetails: { videoId: v.id } })) }); }
    if (url.includes("/videos?")) return j({ items: b.videolar.map((v) => ({ id: v.id, snippet: { title: v.baslik, publishedAt: new Date(v.ts).toISOString() }, status: { privacyStatus: v.gizli ? "private" : "public" }, statistics: { viewCount: String(v.izlenme), likeCount: String(v.begeni), commentCount: String(v.yorum) } })) });
    return j({});
  };
  return Object.assign(b, {
    env,
    dokun: async (data) => {
      let p;
      await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }) }), env, { waitUntil: (x) => (p = x) });
      await p;
    },
    zaman: () => worker.scheduled({}, env),
    json: (k) => JSON.parse(store.get(k) || "null"),
    metinler: (r) => tg.filter((m) => r.test(m.text || "")),
    son: () => tg.filter((m) => m.text).at(-1),
  });
}
const veri = (m) => (m.reply_markup?.inline_keyboard || []).flat().map((d) => d.callback_data).filter(Boolean);
/** Saati sabitler; ilerlet(ms) ile geçer. */
async function saatle(simdi, is) {
  mock.timers.enable({ apis: ["Date"], now: simdi });
  try { await is((ms) => mock.timers.setTime(Date.now() + ms)); } finally { mock.timers.reset(); }
}
const ESKILER = () => [300, 320, 280, 310, 290, 305].map((x, i) => video(i + 10, x, (5 + i) * GUN));

test("patlayan video bir kez haber verilir, devamını çekmek tek düğmedir; ölçüm üç saatte bir yapılır", () =>
  saatle(Date.parse("2026-12-30T14:00:00+03:00"), async (ilerlet) => {
    const b = kur({ videolar: [...ESKILER(), video(1, 40, 2 * SAAT)], kv: { uretim_gecmis: [{ id: "g1", videoId: kimlik(1), baslik: "V", tur: "short", durum: "yayinda", ts: Date.now() }], "is_yedek:g1": { id: "g1", konu: "k" } } });
    await b.zaman();
    assert.equal(b.metinler(/PATLIYOR|GEÇTİ/).length, 0);
    const v = b.videolar.at(-1);
    v.izlenme = 640;
    ilerlet(15 * 60000);
    const once = b.okuma;
    await b.zaman(); // ölçüm vakti gelmedi
    assert.equal(b.okuma, once);
    ilerlet(3 * SAAT);
    for (let i = 0; i < 3; i++) { await b.zaman(); ilerlet(3 * SAAT); v.izlenme += 100; }
    const [m, ...fazla] = b.metinler(/PATLIYOR/);
    assert.equal(fazla.length, 0);
    assert.match(m.text, /Video 1 &lt;3[\s\S]*Yayına gireli 5 saat oldu ve <b>640<\/b> izlenme aldı\. Kanalın tipik videosu bugüne kadar toplam 303 aldı/);
    assert.ok(["+/devam g1", "+/yorumlar", "+/karne haber kapat"].every((x) => veri(m).includes(x)), veri(m).join());
    assert.ok(!b.runpod.some(degistiren));
  }));

test("ölçümü ve karneyi zamanlayıcı değil yazar yapar", () =>
  saatle(PAZARTESI, async (ilerlet) => {
    const b = kur({ videolar: [...ESKILER(), video(1, 640, 2 * SAAT)] });
    b.env.YAZAR = nesneTaklit(SenaryoYazari, b.env);
    await b.zaman();
    assert.deepEqual([b.json("video_olcum"), b.metinler(/PATLIYOR|KARNE/).length], [null, 0]);
    await b.env.YAZAR.calistir();
    assert.deepEqual([Boolean(b.json("video_olcum")), b.metinler(/PATLIYOR/).length, b.metinler(/KARNE/).length], [true, 1, 1]);
    ilerlet(15 * 60000);
    await b.zaman();
    assert.ok(!b.env.YAZAR.depo("karne").has("is"), "ölçüm ve karne vakti gelmeden yazar çağrılmaz");
  }));

test("eski video yeniden canlanırsa son 24 saatinden anlaşılır; kademe haberi ilk ölçümde yağmaz", () =>
  saatle(Date.parse("2026-12-30T14:00:00+03:00"), async (ilerlet) => {
    const b = kur({ videolar: [...ESKILER(), video(1, 12000, 20 * GUN), video(2, 900, 9 * GUN)] });
    await b.zaman();
    for (let i = 0; i < 8; i++) { ilerlet(3 * SAAT); await b.zaman(); }
    assert.equal(b.metinler(/PATLIYOR|GEÇTİ/).length, 0); // 12.000 izlenme zaten vardı
    b.videolar.at(-1).izlenme = 1650;
    ilerlet(3 * SAAT);
    await b.zaman();
    assert.equal(b.metinler(/PATLIYOR/).length, 1);
    assert.match(b.metinler(/PATLIYOR/)[0].text, /Son 24 saatte <b>750<\/b> izlenme/);
    assert.equal(b.metinler(/GEÇTİ/).length, 0); // aynı anda 1.000'i geçti: tek mesaj yeter
    b.videolar.at(-1).izlenme = 10400;
    ilerlet(3 * SAAT);
    await b.zaman();
    assert.match(b.son().text, /10\.000 İZLENMEYİ GEÇTİ/);
  }));

test("az izlenen ya da az videolu kanalda, kapalıyken ve YouTube okunamazken haber çıkmaz", () =>
  saatle(Date.parse("2026-12-30T14:00:00+03:00"), async (ilerlet) => {
    const kucuk = [3, 5, 4, 6, 2].map((x, i) => video(i + 10, x, 6 * GUN));
    assert.equal(haberleriBul([...kucuk, video(1, 60, 5 * SAAT)], null).liste.length, 0); // tipiğin 15 katı ama 60 izlenme
    assert.equal(haberleriBul([...kucuk.slice(1), video(1, 9000, 5 * SAAT)], null).liste.length, 0); // tipik video bilinmiyor
    const b = kur({ videolar: [...ESKILER(), video(1, 5000, 5 * SAAT)] });
    b.ytYok = true;
    await b.zaman();
    assert.equal(b.json("video_olcum"), null);
    b.ytYok = false;
    await b.dokun("/karne haber kapat");
    assert.match(b.son().text, /kapandı/);
    await b.zaman();
    assert.equal(b.metinler(/PATLIYOR/).length, 0);
    assert.ok(b.json("video_olcum").ts); // kapalıyken ölçüm sürer
    await b.dokun("/karne haber ac");
    ilerlet(3 * SAAT);
    await b.zaman();
    assert.equal(b.metinler(/PATLIYOR/).length, 0); // kapalıyken olan sonradan yağmaz
  }));

test("karne pazartesi 10'da bir kez gelir: tam yedi günü önceki haftayla kıyaslar, haftanın videolarını sıralar", () =>
  saatle(PAZARTESI - SAAT, async (ilerlet) => {
    const g = (n) => new Date(Date.now() + 3 * SAAT - n * GUN).toISOString().slice(0, 10);
    const videolar = [...ESKILER().map((v) => ({ ...v, ts: v.ts - 6 * GUN })), video(1, 700, 2 * GUN), video(2, 9000, 30 * GUN), video(3, 50, GUN, { gizli: true })];
    const b = kur({
      videolar, abone: 200, izlenme: 9999,
      kv: {
        panel_durum: { rapor: g(0), hatirlat: g(0), kanal: g(0) }, // bugünün ölçümü gece yapılmış
        kanal_gunluk: [{ gun: g(14), abone: 100, izlenme: 1000, video: 1 }, { gun: g(7), abone: 105, izlenme: 2000, video: 2 }, { gun: g(0), abone: 117, izlenme: 3500, video: 3 }],
        video_olcum: { ts: Date.now(), olcum: [{ ts: Date.now() - 7 * GUN, v: { [kimlik(2)]: 7800, [kimlik(10)]: 299 } }], haber: { [kimlik(2)]: [1, 1], [kimlik(1)]: [1, 0] } },
        uretim_gecmis: [{ id: "g1", videoId: kimlik(1), durum: "yayinda", usd: 0.25, dk: 20, ts: Date.now() - 2 * GUN }, { id: "g2", videoId: "", durum: "hata", usd: 0, dk: 0, ts: Date.now() }],
      },
    });
    await b.zaman();
    assert.equal(b.metinler(/KARNE/).length, 0);
    ilerlet(SAAT);
    for (let i = 0; i < 4; i++) { await b.zaman(); ilerlet(15 * 60000); }
    assert.equal(b.metinler(/HAFTALIK KARNE/).length, 1);
    const { text } = b.metinler(/HAFTALIK KARNE/)[0];
    assert.match(text, /21\.12 - 27\.12/);
    assert.match(text, /<b>\+1\.500<\/b> izlenme \(önceki hafta \+1\.000, %50 artış\)/);
    assert.match(text, /<b>\+12<\/b> abone \(önceki hafta \+5, %140 artış\)/);
    assert.match(text, /1 video yayınlandı • 1 video üretildi \(\$0\.25\)/);
    assert.match(text, /🥇 Video 2[^\n]*\n\s+👁 \+1\.200 izlenme\n🥈 Video 1[^\n]*\n\s+👁 \+700 izlenme\n🥉 Video 10/);
    assert.doesNotMatch(text, /undefined|NaN|null/);
  }));

test("karne ölçüm birikmeden ve YouTube kopukken de açılır", async () => {
  const b = kur({ videolar: [video(1, 5, GUN)] });
  await b.dokun("/karne");
  assert.match(b.son().text, /7 günlük ölçüm birikince[\s\S]*henüz yeterli video yok/);
  b.ytYok = true;
  await b.dokun("/karne");
  assert.match(b.son().text, /şu an alınamadı/);
});

test("ne tutuyor: saat, tarz ve süre ancak yeterli video ve belirgin farkla söylenir", () => {
  const an = (gun, saat) => Date.parse(`2026-12-${String(gun).padStart(2, "0")}T${saat}:20:00+03:00`);
  const simdi = an(28, 12);
  const videolar = [[4, "21", 950], [5, "21", 900], [6, "20", 1100], [7, "21", 1000], [8, "12", 300], [9, "12", 250], [10, "12", 420], [11, "11", 280], [12, "03", 9000]].map(([g, s, izl], i) => ({ ...video(i, izl, 0), ts: an(g, s) }));
  const gecmis = videolar.map((v, i) => ({ videoId: v.id, tarz: i < 4 ? "anime" : "pixar", sure: 15 }));
  const t = neTutuyor(videolar, gecmis, simdi);
  assert.deepEqual([t.saat.ad, t.saat.kat, t.tarz.ad, t.sure], ["21", "3,4", "anime", null]);
  const gece = videolar.map((v) => (v.ts % GUN === an(4, "21") % GUN ? { ...v, ts: v.ts + 1.8 * 3600000 } : v)).filter((v) => v.ts !== an(6, "20"));
  assert.equal(neTutuyor([...gece, { ...video(20, 980, 0), ts: an(13, "23") }], gecmis, simdi).saat.ad, "23"); // günün son denemesi de bir saattir
  assert.equal(neTutuyor(videolar.slice(1), gecmis, simdi).saat, null); // üç videoyla karar verilmez
  assert.equal(neTutuyor(videolar, gecmis, an(12, 12)).saat, null); // izlenmesi oturmamış video sayılmaz
});

/** 21:00'de çıkan 20 saniyelikler tutuyor, 12:00'de çıkan 15 saniyelikler tutmuyor. */
function tutanKanal(kv = {}) {
  const videolar = Array.from({ length: 10 }, (_, i) => ({ ...video(i, i < 5 ? 1000 + i : 200 + i, 0), ts: Date.parse(`2026-12-${10 + i}T${i < 5 ? 21 : 12}:10:00+03:00`) }));
  return kur({ videolar, kv: { uretim_gecmis: videolar.map((v, i) => ({ id: `g${i}`, videoId: v.id, durum: "yayinda", tarz: "anime", sure: i < 5 ? 20 : 15, ts: v.ts })), ...kv } });
}

test("pazartesi karnesi süreyi ve takvim saatini en çok izlenene göre ayarlar; geri alınan bir daha değişmez", () =>
  saatle(PAZARTESI, async (ilerlet) => {
    const b = tutanKanal({ yt_upload_mode: "takvim", yayin_takvim: { saatler: [12, 18] } });
    await b.dokun("/karne"); // elle açılan ekran yalnız önerir
    assert.match(b.son().text, /Buna göre önerim[\s\S]*15 yerine 20 saniye[\s\S]*12:00 yerine 21:00/);
    assert.equal(b.store.get("wiz_sure"), undefined);
    await b.zaman();
    const m = b.metinler(/Buna göre ayarladım/)[0];
    assert.ok(veri(m).includes("+/karne geri"));
    assert.deepEqual([b.store.get("wiz_sure"), b.json("yayin_takvim").saatler], ["20", [18, 21]]);
    assert.match(b.json("kanal_dersi").metin, /20 saniyelik videolar ötekilerin/);
    await b.dokun("/karne geri");
    assert.deepEqual([b.store.get("wiz_sure"), b.json("yayin_takvim").saatler], ["15", [12, 18]]);
    ilerlet(7 * GUN);
    await b.zaman();
    assert.equal(b.metinler(/HAFTALIK KARNE/).length, 3);
    assert.equal(b.metinler(/Buna göre ayarladım/).length, 1);
    assert.equal(b.store.get("wiz_sure"), "15");
  }));

test("kendini ayarlama kapalıyken ve otomatik yayında Mert'in ayarlarına dokunulmaz", () =>
  saatle(PAZARTESI, async () => {
    const kapali = tutanKanal({ yt_upload_mode: "takvim", yayin_takvim: { saatler: [12] } });
    await kapali.dokun("/karne ogren kapat");
    await kapali.zaman();
    assert.equal(kapali.metinler(/HAFTALIK KARNE/).length, 2);
    assert.equal(kapali.metinler(/ayarladım/).length, 0);
    assert.deepEqual([kapali.store.get("wiz_sure"), kapali.json("yayin_takvim").saatler], [undefined, [12]]);
    const oto = tutanKanal({ yt_upload_mode: "auto" });
    await oto.zaman();
    assert.deepEqual([oto.store.get("yt_upload_mode"), oto.store.get("yayin_takvim")], ["auto", undefined]);
    assert.equal(oto.store.get("wiz_sure"), "20");
    assert.equal(oto.store.get("otopilot"), undefined);
    // Otomatik yayında yayın saatini otopilotun üretim saati belirler; açık olan otopilot kapanmaz, kapalı olan açılmaz.
    const pilot = tutanKanal({ yt_upload_mode: "auto", otopilot: { acik: true, saatler: ["12:00"], kota: 1, sinir: 10 }, otopilot_gun: { gun: "2026-12-28", bitti: true } });
    await pilot.zaman();
    assert.deepEqual([pilot.json("otopilot").acik, pilot.json("otopilot").saatler, pilot.json("otopilot").sinir], [true, ["21:00"], 10]);
    await pilot.dokun("/karne geri");
    assert.deepEqual(pilot.json("otopilot").saatler, ["12:00"]);
  }));

test("aylık karne ayın birinde gelir ve hiçbir ayarı değiştirmez", () =>
  saatle(Date.parse("2027-01-01T10:05:00+03:00"), async () => {
    const b = tutanKanal();
    await b.zaman();
    assert.equal(b.metinler(/AYLIK KARNE<\/b>  •  02\.12 - 31\.12/).length, 1);
    assert.equal(b.metinler(/HAFTALIK/).length, 0);
    assert.equal(b.store.get("wiz_sure"), undefined);
    await b.dokun("/karne 30");
    assert.match(b.son().text, /AYLIK KARNE/);
  }));

test("konu seçen yapay zekâya tutan tarz ve süre söylenir; az videoda ve kapalıyken boş kalır", () =>
  saatle(PAZARTESI, async () => {
    const ders = (n, kv = {}) => {
      const liste = Array.from({ length: n }, (_, i) => ({ id: kimlik(i), status: { privacyStatus: "public" }, statistics: { viewCount: String(i % 2 ? 900 : 200) }, snippet: { title: "V", publishedAt: new Date(PAZARTESI - (5 + i) * GUN).toISOString() } }));
      const gecmis = liste.map((v, i) => ({ videoId: v.id, tarz: i % 2 ? "anime" : "pixar", sure: 15 }));
      return tutanDersi({ env: {}, a: { kvGet: async (_, k, v = null) => ({ uretim_gecmis: gecmis, ...kv })[k] ?? v } }, liste);
    };
    assert.match(await ders(8), /^Bu kanalda "anime" tarzındaki videolar ötekilerin 4,5 katı izleniyor: [^\n]+\n$/);
    assert.equal(await ders(7), "");
    assert.equal(await ders(8, { karne_ogrenme: "kapali" }), "");
  }));
