// Yayın takvimi testleri: gerçek Worker girişi, sahte Telegram ve YouTube. Bot, asistan ve site aynı takvimi kullanır.
import "./ozelliksiz.mjs";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { kusurSozleri } from "../video/telegram/kalite_kapisi.js";
import { kurucuBaglantisi } from "../video/telegram/site.js";
import { TAKVIM_SAATLERI, bosSaatler, gunluSaat, yayinOku, yayinsiz } from "../video/telegram/takvim.js";
import { degistiren, runpodTaklit } from "./runpod_taklit.mjs";

const worker = (await import("../video/telegram/cloudflare_worker.js")).default;
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const [V1, V2, V3] = ["aaaaaaaaaaa", "bbbbbbbbbbb", "ccccccccccc"];
const an = (metin) => Date.parse(`${metin}+03:00`); // İstanbul saati
const istSaat = (ts) => new Date(ts + 3 * 3600000).getUTCHours();
const kayit = (id, videoId, durum = "onay") => ({ id, baslik: `Video ${id} <>&`, tur: "short", sure: 10, res: "720p60", videoId, durum, dk: 20, usd: 0.2, ts: Date.now() });

function kur({ kv = {}, ai } = {}) {
  const store = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const tg = [], runpod = [], yayin = [];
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
    const b = typeof init.body === "string" ? JSON.parse(init.body) : null;
    if (url.includes("api.telegram.org")) { tg.push({ metod: url.split("/").pop(), ...b }); return Response.json({ ok: true, result: { url: "https://w/", message_id: 900 } }); }
    if (url.includes("runpod.io")) return runpodTaklit(url, init, runpod);
    if (url.includes("groq.com")) return Response.json({ choices: [{ message: { tool_calls: [{ id: "c1", type: "function", function: { name: "yap", arguments: JSON.stringify({ islemler: ai }) } }] } }] });
    if (url.includes("oauth2")) return Response.json({ access_token: "t" });
    if (url.includes("commentThreads")) return Response.json(init.method === "POST" ? { id: "y" } : { items: [] });
    if (url.includes("googleapis.com/youtube")) {
      const id = b?.id || new URL(url).searchParams.get("id") || V1;
      if (init.method === "PUT" && b.status?.privacyStatus === "public") yayin.push(id);
      const video = { id, status: { privacyStatus: "private", ...b?.status }, snippet: { title: "V", categoryId: "24", publishedAt: "2026-12-20T10:00:00Z" }, statistics: {} };
      return Response.json(init.method === "PUT" ? video : { items: [video] });
    }
    return Response.json({});
  };
  const gonder = async (u) => {
    let p;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(u) }), env, { waitUntil: (x) => (p = x) });
    await p;
  };
  const api = (uc, veri, ek = {}) => worker.fetch(new Request(`https://w/${uc}`, { method: veri ? "POST" : "GET", headers: { "x-mert-key": "K", ...ek }, body: veri && JSON.stringify(veri) }), env, {});
  return {
    env, store, tg, runpod, yayin, api,
    dokun: (data) => gonder({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    yaz: (text) => gonder({ message: { text, from: { id: 42 }, chat: { id: 42 } } }),
    bitti: (id, videoId, satirlar = podunSozu(id)) => api("kuyruk_api/done", { id, message: [...satirlar, "📱 Short • 10 sn • 720p60 • 20 dk sürdü • ~$0.20"].join("\n"), yayin: { videoId, yorum: "Y", baslik: `Video ${id}` } }),
    zaman: () => worker.scheduled({}, env),
    json: (k) => JSON.parse(store.get(k) || "null"),
    son: () => tg.filter((m) => m.text).at(-1),
  };
}
const veri = (m) => (m.reply_markup?.inline_keyboard || []).flat().map((d) => d.callback_data).filter(Boolean);
/** Podun gizli yüklenen video için yazdığı iki satır, kaynağından okunur: orada değişirse bot metni düzeltemez ve test burada kırılır. */
const podunSozu = (baslik) => {
  const [, ilk, ikinci] = readFileSync(new URL("../video/otonom_daemon.py", import.meta.url), "utf8").match(/return \[f"([^"]*BEKL[^"]*)\{baslik\}", "([^"]+)"\]/);
  return [ilk + baslik, ikinci];
};

test("boş saat: geçmiş ve çok yakın saat atlanır, elle konan video yakınındaki saati doldurur, gün kendiliğinden ilerler", () => {
  const simdi = an("2026-12-30T17:40:00");
  assert.deepEqual(bosSaatler([18], [], 2, simdi), [an("2026-12-31T18:00:00"), an("2027-01-01T18:00:00")]); // 20 dakika yetmez; yıl değişir
  assert.deepEqual(bosSaatler([12, 18, 21], [], 3, simdi), [an("2026-12-30T21:00:00"), an("2026-12-31T12:00:00"), an("2026-12-31T18:00:00")]);
  assert.deepEqual(bosSaatler([18], [{ videoId: V1, ts: an("2026-12-31T19:15:00") }], 1, simdi), [an("2027-01-01T18:00:00")]);
  assert.deepEqual(bosSaatler([18], [{ videoId: V1, ts: an("2026-12-31T20:00:00") }], 1, simdi), [an("2026-12-31T18:00:00")]);
  const dolu = Array.from({ length: 40 }, (_, i) => ({ videoId: `v${i}`, ts: an("2026-12-31T18:00:00") + i * 86400000 }));
  assert.deepEqual(bosSaatler([18], dolu, 1, simdi), [an("2026-12-31T18:00:00") + 40 * 86400000]);
  assert.equal(bosSaatler([9], [], 1, an("2026-12-31T00:30:00"))[0], an("2026-12-31T09:00:00")); // İstanbul'da yeni gün, UTC'de eskisi
  assert.deepEqual(["2026-12-30T21:00:00", "2026-12-31T09:00:00", "2027-01-02T18:00:00"].map((t) => gunluSaat(an(t), simdi)), ["Bugün 21:00", "Yarın 09:00", "Cumartesi 02.01 18:00"]);
});

test("Mert'in seçtiği otomatik yayın değişmez: pod 'auto' okur, takvim ekranı ve biten video ona dokunmaz", async () => {
  const b = kur({ kv: { yt_upload_mode: "auto", uretim_gecmis: [kayit("g", V3)] } });
  for (const k of ["/takvim", "/takvim saat 12", "/ayarlar", "/yayin_mod", "/onaylar", "/panel"]) await b.dokun(k);
  await b.zaman();
  assert.equal(b.store.get("yt_upload_mode"), "auto");
  assert.equal((await (await b.api("kuyruk_api")).json()).yt_upload_mode, "auto");
  await b.bitti("a", V1, ["✅ YAYINDA: Video a", `https://youtube.com/shorts/${V1}`]);
  assert.equal(b.json("yayin_plani"), null);
  assert.doesNotMatch(b.son().text, /TAKVİM/);

  // Hiç seçim yapılmamışsa varsayılan yine onaydır; takvim kendiliğinden açılmaz.
  const ilk = kur();
  assert.notEqual((await (await ilk.api("kuyruk_api")).json()).yt_upload_mode, "auto");
  await ilk.bitti("a", V1);
  assert.equal(ilk.json("yayin_plani"), null);
  assert.match(ilk.son().text, /ONAYINI BEKLİYOR/);
});

test("takvimde biten videolar sırayla ayrı saatlere konur, bildirim saatini söyler ve onay istemez", async () => {
  const b = kur({ kv: { yayin_takvim: { saatler: [18] } } });
  await b.dokun("/takvim ac 12,18");
  assert.equal(b.store.get("yt_upload_mode"), "takvim");
  assert.notEqual((await (await b.api("kuyruk_api")).json()).yt_upload_mode, "auto"); // pod gizli yükler, vaktinden önce çıkmaz
  await b.bitti("a", V1);
  const m = b.son();
  assert.match(m.text, /^✅ HAZIR, TAKVİMDE: a\n🗓 .+ \d\d:00 kendiliğinden yayınlanacak/);
  assert.doesNotMatch(m.text, /ONAYINI|aşağıdan/);
  assert.match(m.text, /📱 Short/);
  assert.ok([`/yayinla ${V1}`, `+/zamanla ${V1}`, `+/zamanla ${V1} iptal`].every((x) => veri(m).includes(x)), veri(m).join());
  await b.bitti("b", V2);
  await b.bitti("a", V1); // podun yinelenen bildirimi ikinci yer tutmaz
  const plan = b.json("yayin_plani");
  assert.deepEqual(plan.map((p) => p.videoId), [V1, V2]);
  assert.ok(plan[1].ts > plan[0].ts && plan.every((p) => p.ts > Date.now() && [12, 18].includes(istSaat(p.ts))));

  await b.dokun("/takvim");
  assert.match(b.son().text, /🟢 açık[\s\S]*12:00, 18:00[\s\S]*Video a[\s\S]*Video b/);
  await b.dokun(`/zamanla ${V1} iptal`);
  await b.bitti("c", V3); // boşalan saat yeniden dolar
  assert.equal(b.json("yayin_plani").find((p) => p.videoId === V3).ts, plan[0].ts);
  assert.deepEqual(b.yayin, []);
});

test("vakti gelen video bir kez yayınlanır; takvim boşalınca pod açmadan haber verilir", async () => {
  const b = kur({ kv: { yt_upload_mode: "takvim", uretim_gecmis: [kayit("a", V1), kayit("b", V2)], yayin_plani: [{ videoId: V1, ts: Date.now() - 1000 }, { videoId: V2, ts: Date.now() + 9e6 }] } });
  await b.zaman();
  assert.deepEqual(b.yayin, [V1]);
  assert.ok(!b.tg.some((m) => /TAKVİMDE VİDEO KALMADI/.test(m.text)));
  b.store.set("yayin_plani", JSON.stringify([{ videoId: V2, ts: Date.now() - 1000 }]));
  await b.zaman();
  await b.zaman();
  assert.deepEqual(b.yayin, [V1, V2]);
  assert.equal(b.tg.filter((m) => /TAKVİMDE VİDEO KALMADI/.test(m.text)).length, 1);
  assert.ok(!b.runpod.some(degistiren));

  // Takvim kapalıyken elle zamanlanan son video yayınlanınca bu haber gelmez.
  const elle = kur({ kv: { yt_upload_mode: "auto", yayin_plani: [{ videoId: V1, ts: Date.now() - 1000 }] } });
  await elle.zaman();
  assert.deepEqual(elle.yayin, [V1]);
  assert.ok(!elle.tg.some((m) => /TAKVİMDE/.test(m.text)));
});

test("saatler açılıp kapanır, son saat kaldırılamaz; bekleyen videolar önce biten önce dizilir", async () => {
  const b = kur({ kv: { uretim_gecmis: [kayit("yeni", V1), kayit("yayinda", V3, "yayinda"), kayit("eski", V2)] } });
  await b.dokun("/takvim");
  assert.match(b.son().text, /⚪ kapalı[\s\S]*<b>18:00<\/b>/);
  await b.dokun("/takvim saat 18");
  assert.match(b.son().text, /En az bir saat/);
  await b.dokun("/takvim saat 9");
  await b.dokun("/takvim saat 18");
  assert.deepEqual(b.json("yayin_takvim"), { saatler: [9] });
  await b.dokun("/takvim saat 7"); // düğmede olmayan saat
  assert.deepEqual(b.json("yayin_takvim"), { saatler: [9] });
  assert.ok(veri(b.son()).includes("/takvim diz"));
  await b.dokun("/takvim diz");
  const plan = b.json("yayin_plani");
  assert.deepEqual(plan.map((p) => [p.videoId, istSaat(p.ts)]), [[V2, 9], [V1, 9]]);
  assert.ok(!veri(b.son()).includes("/takvim diz"));
  assert.ok(!b.store.has("yt_upload_mode")); // bekleyenleri dizmek yayın modunu değiştirmez
  b.store.set("yayin_takvim", JSON.stringify({ saatler: ["x", 3] })); // bozuk kayıt takvimi kırmaz
  await b.dokun("/takvim");
  assert.match(b.son().text, /<b>18:00<\/b>/);
});

test("takvimden çıkarılan video toplu dizmeyle ve yinelenen bildirimle geri girmez; elle saat verilince işaret kalkar", async () => {
  const d = kur({ kv: { yt_upload_mode: "takvim", yayin_plani: [{ videoId: V1, ts: Date.now() + 86400000 }], uretim_gecmis: [kayit("a", V1), kayit("b", V2)] } });
  await d.dokun(`/zamanla ${V1} iptal`);
  assert.deepEqual(d.json("yayin_plani"), []);
  await d.dokun("/takvim");
  assert.match(JSON.stringify(d.son()), /Bekleyen 1 Videoyu/);
  await d.dokun("/takvim diz");
  assert.deepEqual(d.json("yayin_plani").map((p) => p.videoId), [V2]);
  await d.bitti("a", V1);
  assert.deepEqual(d.json("yayin_plani").map((p) => p.videoId), [V2], "podun yinelediği bildirim takvime sokmaz");
  const ts = Math.floor(Date.now() / 1000) + 7200;
  await d.dokun(`/zamanla ${V1} ${ts}`);
  assert.deepEqual(d.json("yayin_plani").map((p) => p.videoId).sort(), [V1, V2]);
  assert.ok(d.json("uretim_gecmis").every((k) => !("takvim_disi" in k)));
});

test("takvim kapanınca saati verilmiş videolar ekranda söylenir ve tek dokunuşla takvimden çıkar", async () => {
  const plan = [{ videoId: V1, ts: Date.now() + 3600000 }, { videoId: V2, ts: Date.now() + 7200000 }];
  const d = kur({ kv: { yt_upload_mode: "takvim", yayin_plani: plan, uretim_gecmis: [kayit("a", V1), kayit("b", V2)] } });
  await d.dokun("/yayin_mod manuel");
  assert.match(d.son().text, /Saati verilmiş 2 video yine vakti gelince herkese açılır/);
  assert.ok(veri(d.son()).includes("/takvim bosalt"));
  await d.dokun("/takvim");
  assert.match(d.son().text, /kapalı[\s\S]*Saati verilmiş 2 video/);
  await d.dokun("/takvim bosalt");
  assert.deepEqual(d.json("yayin_plani"), []);
  assert.match(d.son().text, /Takvim boşaldı/);
  assert.ok(!/Saati verilmiş/.test(d.son().text) && !veri(d.son()).includes("/takvim bosalt"));
  assert.deepEqual(d.yayin, []);
  await d.dokun("/yayin_mod manuel");
  assert.ok(!/Saati verilmiş/.test(d.son().text));
});

test("asistan takvimi ancak düğmeye basılınca açar", async () => {
  for (const [is, komut, saatler] of [[{ is: "yayin_takvimi", deger: "12:00 ve 18:00" }, "/takvim ac 12,18", { saatler: [12, 18] }], [{ is: "ayar", id: "yayin_modu", deger: "takvim" }, "/takvim ac", null]]) {
    const b = kur({ kv: { yt_upload_mode: "auto" }, ai: [is] });
    await b.yaz("her gün 12 ve 18'de sırayla yayınlansın");
    assert.equal(b.store.get("yt_upload_mode"), "auto");
    const dugme = veri(b.son()).find((x) => x.endsWith(komut));
    assert.ok(dugme, veri(b.son()).join());
    await b.dokun(dugme);
    assert.equal(b.store.get("yt_upload_mode"), "takvim");
    assert.deepEqual(b.json("yayin_takvim"), saatler);
  }
  const b = kur({ ai: [{ is: "yayin_takvimi", deger: "gece 3" }] });
  await b.yaz("her gün gece 3'te yayınlansın");
  assert.match(b.son().text, /9:00, 12:00, 15:00, 18:00, 21:00, 23:00/);
});

test("site takvimi açar, saatlerini değiştirir ve durumda gösterir", async () => {
  const b = kur({ kv: { yt_upload_mode: "auto", uretim_gecmis: [kayit("a", V1)] } });
  const giris = await b.api("site/api/giris", { kod: (await kurucuBaglantisi(b.env)).split("#giris=")[1] });
  const oturum = giris.headers.get("set-cookie").match(/oturum=([^;]+)/)[1];
  const site = async (uc, v) => (await b.api(`site/api/${uc}`, v, { Authorization: `Bearer ${oturum}` })).json();
  assert.equal((await site("durum")).mod, "auto");
  for (const komut of ["/yayin_mod takvim", "/takvim saat 21", "/takvim diz"]) assert.ok((await site("komut", { komut })).ok, komut);
  const d = await site("durum");
  assert.equal(d.mod, "takvim");
  assert.deepEqual(d.takvim, { saatler: [18, 21], secenek: TAKVIM_SAATLERI });
  assert.deepEqual(d.plan.map((p) => p.videoId), [V1]);
  assert.ok(!(await site("komut", { komut: "/takvim saat 7" })).ok);
  assert.equal(b.tg.filter((m) => m.text).length, 0); // sohbete mesaj düşmez
});

test("yayın saati yazıdan okunur; hikâyedeki saat ve saatsiz söz yayın sayılmaz", () => {
  const simdi = an("2026-12-28T19:10:00"); // pazartesi
  for (const [yazi, beklenen] of [
    ["yaşlı bi balıkçı fırtınada denize açılıyo yarın 18'de çıksın", "2026-12-29T18:00:00"], ["Yarın akşam 8de yayınlansın", "2026-12-29T20:00:00"],
    ["kedi videosu yap cuma 18:30da youtubeye yükle", "2027-01-01T18:30:00"], ["saat 21 de yayınla", "2026-12-28T21:00:00"],
    ["18de çıksın", "2026-12-29T18:00:00"], ["çıksın yarın 18de", "2026-12-29T18:00:00"], ["yarın 6da çıksın", "2026-12-29T18:00:00"],
    ["gece 12de yayına girsin", "2026-12-29T00:00:00"], ["öbür gün sabah 9 da yayınlansın", "2026-12-30T09:00:00"],
    ["pazartesi 18de çıksın", "2027-01-04T18:00:00"], ["pazartesi günü 21de çıksın", "2026-12-28T21:00:00"], ["yarın öğlen 1de paylaş", "2026-12-29T13:00:00"],
    ["yarın akşam sekizde yayınla", "2026-12-29T20:00:00"], ["saat yirmi birde paylaş", "2026-12-28T21:00:00"], ["sabah dokuz buçukta yayınlansın", "2026-12-29T09:30:00"], ["yarın akşam 8 buçukta çıksın", "2026-12-29T20:30:00"],
    // Günü tarihle ya da uzaktan söylenen: hepsi "yarın" sanılıyordu
    ["2 gün sonra 18'de yayınla", "2026-12-30T18:00:00"], ["üç gün sonra akşam 8de çıksın", "2026-12-31T20:00:00"], ["ertesi gün 10'da yayınla", "2026-12-29T10:00:00"],
    ["5 ocakta 18de yayınla", "2027-01-05T18:00:00"], ["31 Aralık’ta 20’de çıksın", "2026-12-31T20:00:00"], ["haftaya cuma 19da yayınla", "2027-01-08T19:00:00"],
    ["haftaya pazar 19da çıksın", "2027-01-10T19:00:00"], ["haftaya 19da yayınla", "2027-01-04T19:00:00"],
    // Başında sıfır olan saat söylendiği gibidir: 01:00 öğleden sonra bire kuruluyordu
    ["yarın 01:00 de yayınla", "2026-12-29T01:00:00"], ["07.00 da çıksın", "2026-12-29T07:00:00"], ["yarın 7de çıksın", "2026-12-29T19:00:00"], ["yarın akşam 08:00 de paylaş", "2026-12-29T20:00:00"],
    ["saat 21:30'da youtube'a yükle", "2026-12-28T21:30:00"], ["yarın akşam altıda herkese açılsın", "2026-12-29T18:00:00"], ["yarın 14'te instagram'a paylaş", "2026-12-29T14:00:00"],
  ]) assert.equal(yayinOku(yazi, simdi), an(beklenen), yazi);
  for (const yazi of ["adam saat 8de evden çıkar yolda kedi bulur", "kapı akşam 8de açılsın", "30 şubat 18de yayınla", "27 aralık 20de çıksın", "3 gün sonra yayınla", "kedi 3 gün 3 gece yürüsün sonra eve çıksın", "asker akşam 8de nöbete gider", "5 çocuk ormana gitsin", "15 saniye olsun yayınla", "2 video yap yayınla", "4k olsun yayınla", "yarın yayınla", "dün 18de yayınlandı bu", "bugün 15de çıksın", "bunu birde yayınla", "on kere yayınla", "onda çıksın", "saat 12de kapıdan hayalet çıksın", "ses on saniye sonra çıksın", "kedi yarın sabah 7de çıkar evden", "yarın 25te çıksın"])
    assert.equal(yayinOku(yazi, simdi), 0, yazi);
  assert.equal(yayinsiz("Yaşlı balıkçı denize açılsın, yarın 18'de çıksın 20 saniye"), "Yaşlı balıkçı denize açılsın, 20 saniye");
  assert.equal(yayinsiz("Kedi balık tutsun bu akşam 9'da paylaş"), "Kedi balık tutsun");
  assert.equal(yayinsiz("Adam saat 8de evden çıkar"), "Adam saat 8de evden çıkar");
});

test("istenirken saati söylenen video gizli bekler ve saatinde açılır; 'Onayımla' modunda saat düğmesini bekler", async () => {
  const ts = Math.floor(Date.now() / 60000) * 60000 + 5 * 3600000, is = { id: "a", baslik: "Video a", yayin_ani: ts };
  const oto = kur({ kv: { yt_upload_mode: "auto", uret_kuyruk: [is] } });
  await oto.bitti("a", V1);
  assert.deepEqual(oto.json("yayin_plani"), [{ videoId: V1, ts }]);
  assert.match(oto.son().text, new RegExp(gunluSaat(ts)));
  assert.doesNotMatch(oto.son().text, /ONAYINI BEKLİYOR/);
  await oto.bitti("a", V1); // pod aynı haberi yineledi
  assert.deepEqual(oto.json("yayin_plani"), [{ videoId: V1, ts }]);
  assert.doesNotMatch(oto.son().text, /ONAYINI BEKLİYOR/);
  await oto.zaman();
  assert.deepEqual(oto.yayin, []);
  oto.store.set("yayin_plani", JSON.stringify([{ videoId: V1, ts: Date.now() - 1000 }]));
  await oto.zaman();
  assert.deepEqual(oto.yayin, [V1]);
  assert.equal(oto.store.get("yt_upload_mode"), "auto");

  const elle = kur({ kv: { yt_upload_mode: "manuel", uret_kuyruk: [is] } });
  await elle.bitti("a", V1);
  assert.equal(elle.json("yayin_plani"), null);
  const dugme = veri(elle.son())[0];
  assert.equal(dugme, `/zamanla ${V1} ${ts / 1000}`);
  await elle.dokun(dugme);
  assert.deepEqual(elle.json("yayin_plani"), [{ videoId: V1, ts }]);
});

const KUSUR = [{ kod: "kare_el", sahne: [3], an: 12 }, { kod: "kare_kol", sahne: [1] }, { kod: "donuk", sahne: [2] }, { kod: "muzik", sahne: [] }];
/** Podun bitiş bildirimi: gizli yüklenende yayin alanı vardır, herkese açılanda yoktur (otonom_daemon.py). */
const podBitirdi = (b, id, videoId, { gizli = true, ...ek } = {}) => b.api("kuyruk_api/done", {
  id, message: [...(gizli ? podunSozu(`Fener ${id}`) : [`✅ YAYINDA: Fener ${id}`, `https://youtube.com/shorts/${videoId}`]), "📱 Short • 15 sn • 720p60 • 20 dk sürdü • ~$0.20"].join("\n"),
  ...(gizli ? { yayin: { videoId, yorum: "Y", baslik: `Fener ${id}` } } : {}), kusur: KUSUR, ...ek,
});
const uretilen = (id, ek = {}) => ({ id, konu: "x", baslik: `Fener ${id}`, sahne_promptlari: ["a"], seslendirmeler: ["b"], sure: 15, yayin_turu: "short", ...ek });

test("Kalite Kapısı kapalı gelir, tek düğmeyle açılır; pod ancak o zaman haberdar olur, yayın modu değişmez", async () => {
  const b = kur({ kv: { yt_upload_mode: "auto" } });
  await b.dokun("/yayin_mod");
  assert.match(b.son().text, /Kalite Kapısı kapalı/);
  assert.ok(!("kalite_kapisi" in (await (await b.api("kuyruk_api")).json())));
  await b.dokun(veri(b.son()).find((x) => /kapi/.test(x)));
  assert.match(b.son().text, /OTOMATİK[\s\S]*Kalite Kapısı açık/);
  assert.deepEqual([(await (await b.api("kuyruk_api")).json()).kalite_kapisi, b.store.get("yt_upload_mode")], [true, "auto"]);
  await b.dokun("/yayin_mod kapi ac"); // eski ekrandaki düğme ikinci kez kapatmaz
  assert.equal(b.store.get("kalite_kapisi"), "ac");
  await b.dokun(veri(b.son()).find((x) => /kapi/.test(x)));
  assert.match(b.son().text, /Kalite Kapısı kapalı/);
  assert.ok(!("kalite_kapisi" in (await (await b.api("kuyruk_api")).json())));
  b.store.set("yayin_plani", JSON.stringify([{ videoId: V1, ts: Date.now() + 9e6 }]));
  await b.dokun("/yayin_mod manuel");
  assert.ok(veri(b.son()).length <= 8 && veri(b.son()).includes("/takvim bosalt"), veri(b.son()).join());
});

test("kapı açıkken kusurlu video takvime girmez: kusuru, kare düğmesi ve kararıyla gelir; kusursuz video yoluna gider", async () => {
  const b = kur({ kv: { yt_upload_mode: "takvim", kalite_kapisi: "ac", uret_kuyruk: [uretilen("a"), uretilen("b")] } });
  await podBitirdi(b, "a", V1);
  const m = b.son(), url = m.reply_markup.inline_keyboard.flat().map((x) => x.url).filter(Boolean);
  assert.match(m.text, /^🛡 KUSURLU ÇIKTI, SENİ BEKLİYOR: Fener a\n/);
  assert.match(m.text, /⚠️ 1, 3\. sahne: el, kol ya da bacak bozuk\n⚠️ 2\. sahne: görüntü neredeyse hiç kıpırdamıyor\n⚠️ Müzik konamadı\n\n📱 Short/);
  assert.doesNotMatch(m.text, /ONAYINI|undefined/);
  assert.deepEqual(veri(m), [`/yayinla ${V1}`, "+/tekrar a", `+/zamanla ${V1}`, `+/yt ${V1}`]);
  assert.deepEqual(url, [`https://www.youtube.com/shorts/${V1}`, `https://youtu.be/${V1}?t=12`]);
  assert.equal(b.json("yayin_plani"), null);
  await b.bitti("b", V2);
  assert.match(b.son().text, /TAKVİMDE/);
  await podBitirdi(b, "a", V1); // podun yinelenen bildirimi de takvime sokmaz
  await b.dokun("/takvim diz");
  await b.zaman();
  assert.deepEqual([b.json("yayin_plani").map((p) => p.videoId), b.yayin], [[V2], []]);

  await b.dokun("/onaylar");
  assert.match(b.son().text, /Fener a[\s\S]*🛡 1, 3\. sahne: el/);
  await b.dokun(`/yt ${V1}`);
  assert.match(b.son().text, /🛡 Müzik konamadı/);
  await b.dokun(`/yayinla ${V1}`);
  assert.deepEqual([b.yayin, b.json("uretim_gecmis").find((k) => k.id === "a").durum], [[V1], "yayinda"]);
  await b.dokun("/onaylar");
  assert.doesNotMatch(b.son().text, /Fener a/);
});

test("saati söylenen kusurlu video o saate konmaz, düğmeyle konur", async () => {
  const ts = Date.now() + 5 * 3600000;
  const b = kur({ kv: { yt_upload_mode: "auto", kalite_kapisi: "ac", uret_kuyruk: [uretilen("a", { yayin_ani: ts })] } });
  await podBitirdi(b, "a", V1);
  assert.match(b.son().text, /çıksın demiştin, o saate de konmadı/);
  assert.equal(b.json("yayin_plani"), null);
  const dugmesi = veri(b.son()).find((x) => x.startsWith("/zamanla"));
  await b.dokun(dugmesi);
  assert.deepEqual(b.json("yayin_plani").map((p) => [p.videoId, Math.floor(p.ts / 1000)]), [[V1, Math.floor(ts / 1000)]]);
});

test("kapı kapalıyken kusurlu video bugünkü gibi yayınlanır, kapı yalnız bir kez önerilir", async () => {
  for (const [mod, gizli] of [["auto", false], ["takvim", true]]) {
    const b = kur({ kv: { yt_upload_mode: mod, uret_kuyruk: [uretilen("a"), uretilen("b")] } });
    await podBitirdi(b, "a", V1, { gizli });
    assert.match(b.son().text, /^✅ (?:YAYINDA|HAZIR, TAKVİMDE)[\s\S]*İstersen Kalite Kapısı'nı aç/);
    assert.ok(veri(b.son()).includes("+/yayin_mod kapi ac") && veri(b.son()).length <= 8);
    await podBitirdi(b, "b", V2, { gizli });
    assert.doesNotMatch(b.son().text, /Kalite Kapısı/);
    assert.ok(b.json("uretim_gecmis").every((k) => !k.kapi && !k.kusur && !k.takvim_disi));
    assert.equal(b.json("yayin_plani")?.length, gizli ? 2 : undefined);
  }
  const elle = kur({ kv: { uret_kuyruk: [uretilen("a")] } }); // onayımla modunda zaten Mert açar
  await podBitirdi(elle, "a", V1);
  assert.match(elle.son().text, /ONAYINI BEKLİYOR/);
  assert.doesNotMatch(elle.son().text, /Kalite Kapısı|KUSURLU/);
  const kapatti = kur({ kv: { yt_upload_mode: "auto", kalite_kapisi: "kapat" } });
  await podBitirdi(kapatti, "a", V1, { gizli: false });
  assert.doesNotMatch(kapatti.son().text, /Kalite Kapısı/);
});

test("kusurlu sahnelerin kareleri resim olarak gelir; tanınmayan kusur kodu da anlaşılır yazılır", async () => {
  const b = kur({ kv: { kalite_kapisi: "ac" } });
  assert.equal((await b.api("kuyruk_api/done", { kusur_kare: { videoId: V1, baslik: "Fener", sahneler: [1, 3, 4], resimler: ["AAAA", "AAAA"] } })).status, 200);
  assert.equal(b.tg.filter((m) => m.metod === "sendPhoto").length, 2);
  await podBitirdi(b, "a", V1, { kusur: [{ kod: "kare_yepyeni", sahne: [2] }, { kod: "yuz", sahne: [] }, { bozuk: 1 }] });
  assert.match(b.son().text, /⚠️ 2\. sahne: kare, tarifine uymuyor\n⚠️ Yüz, kişinin kendi portresine döndürülemedi/);
});

test("kapıdan söz eden pod kodları bottaki adlarla karşılanır", () => {
  const pod = readFileSync(new URL("../video/otonom_kalite.py", import.meta.url), "utf8");
  const kodlar = [...pod.matchAll(/^    \("(\w+)", re\.compile/gm), ...pod.match(/KLIP = \{(.+)\}/)[1].matchAll(/"(\w+)": /g)].map((m) => m[1]);
  assert.equal(kodlar.length, 18);
  for (const kod of kodlar) assert.doesNotMatch(kusurSozleri([{ kod, sahne: [1] }])[0], /tarifine uymuyor/, kod);
});
