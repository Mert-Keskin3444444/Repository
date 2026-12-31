// Biten videonun haberi: Mert'inki kaybolmaz, ekibinki bir kez ve herkese açık depoya konusuz gider.
import "./ozelliksiz.mjs";
import assert from "node:assert/strict";
import { readFileSync, readdirSync } from "node:fs";
import { test } from "node:test";
import { haberSatiri, kalanHaberler, sonucuSoyle } from "../video/telegram/haber.js";

const { default: worker } = await import("../video/telegram/cloudflare_worker.js");
const YAYINDA = "✅ YAYINDA: Gizli Konu\nhttps://www.youtube.com/shorts/D-9gH8bfxiI\n⚠️ ilk yorum atılamadı (HTTP 403: gizli ayrıntı)\n📱 Short • 15 sn • 1080p60 • 24 dk sürdü • ~$1.77 • Kalan bakiye: $190.11";
const KUSUR = [{ kod: "yuz", sahne: [2] }];

/** telegram(n), github(n): n. isteğe verilen yanıt; undefined olağan yanıttır, "kopuk" ağ hatasıdır. */
function kur({ telegram = () => undefined, github = () => undefined, jeton = "gh", kv = {} } = {}) {
  let yazma = 0;
  const store = new Map(Object.entries({ uret_kuyruk: [{ id: "a1", baslik: "Gizli Konu", deneme: true }], ...kv }).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)])), tg = [], haber = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "r", GITHUB_TOKEN: jeton,
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => { yazma += k === "haber_kalan"; store.set(k, v); }, delete: async (k) => { yazma += k === "haber_kalan"; store.delete(k); } },
  };
  const yanitla = (y, olagan) => { if (y === "kopuk") throw new TypeError("fetch failed"); return y || olagan; };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (url.endsWith("/sendMessage")) return yanitla(telegram(tg.push(JSON.parse(init.body))), Response.json({ ok: true, result: { message_id: 9 } }));
    if (url.endsWith("/dispatches")) return yanitla(github(haber.push({ url, ...JSON.parse(init.body) })), new Response(null, { status: 204 }));
    return Response.json({});
  };
  const bitti = (govde) => worker.fetch(new Request("https://w/kuyruk_api/done", { method: "POST", headers: { "x-mert-key": "r" }, body: JSON.stringify(govde) }), env, { waitUntil() {} });
  const o = { env, a: { GITHUB_REPO: "a/b", tgCall: async (_, metod, m) => (await fetch(`https://api.telegram.org/botT/${metod}`, { body: JSON.stringify(m) })).json().catch(() => ({})) } };
  return { store, tg, haber, bitti, kalan: () => kalanHaberler(o), yazma: () => yazma, soyle: () => sonucuSoyle(o, { chat_id: "42", text: YAYINDA }), tur: () => worker.scheduled({}, env, { waitUntil() {} }), sonuclar: () => tg.filter((m) => m.text === YAYINDA).length };
}

test("video yayınlanınca ekibe bir kez haber gider; konu, adres ve tutar yazılmaz", async () => {
  const b = kur();
  assert.equal((await b.bitti({ id: "a1", message: YAYINDA, kusur: KUSUR })).status, 200);
  assert.match(b.tg[0].text, /YAYINDA: Gizli Konu/);
  assert.equal(b.haber.length, 1);
  assert.equal(b.haber[0].url, "https://api.github.com/repos/Mert-Keskin3444444/Repository/dispatches");
  assert.equal(b.haber[0].event_type, "video-haberi");
  const { satir } = b.haber[0].client_payload;
  assert.match(satir, /^🎬 Deneme videosu yayında • \d\d:\d\d • 24 dk sürdü • kusur: 2\. sahne: yüz.* • uyarı: ilk yorum atılamadı$/);
  assert.doesNotMatch(satir, /Gizli|shorts|D-9gH8bfxiI|\$|403|ayrıntı/i);
  await b.bitti({ id: "a1", message: YAYINDA }); // pod yanıtı alamayıp yineledi
  assert.equal(b.haber.length, 1);
});

test("satır videonun gerçek sonucunu yazar, nedeni bilinmeyen hatanın metnini sızdırmaz", () => {
  const an = Date.UTC(2026, 11, 31, 6, 28);
  assert.equal(haberSatiri(null, { id: "x", message: YAYINDA.split("\n⚠️")[0] }, an), "🎬 Video yayında • 09:28 • kesin kusur yok");
  assert.match(haberSatiri({ yeniden: {} }, { message: "✅ HAZIR, ONAYINI BEKLİYOR: G", yayin: { videoId: "v" } }), /^🎬 Düzeltilen video hazır, gizli yüklendi/);
  assert.match(haberSatiri({}, { message: "", yayin: { videoId: "v" }, kapi: true, kusur: KUSUR }), /kusurlu çıktı, gizli, Mert'in kararını bekliyor/);
  assert.match(haberSatiri({ deneme: true }, { message: "⚠️ VİDEO HAZIR, YOUTUBE'A YÜKLENEMEDİ: G\nNeden: YouTube oturumu geçersiz (süresi dolmuş)", tekrar: {} }), /^❌ Deneme videosu üretildi ama YouTube'a yüklenemedi • .* • neden: YouTube oturumu düşmüş$/);
  assert.match(haberSatiri({}, { message: "❌ ÜRETİM BIRAKILDI: G\n2 denemede de tamamlanamadı: pod yarıda kapandı" }), /^❌ Video üretilemedi • .* • neden: pod yarıda kapandı$/);
  const s = haberSatiri({}, { message: "❌ ÜRETİM BAŞARISIZ: Gizli\nKeyError: 'gizli karakter'" });
  assert.match(s, /neden: tanınmadı, notlarına bakılsın$/);
  assert.doesNotMatch(s, /gizli/i);
});

test("satırın tanıdığı sözler podun yazdığı sözlerdir", () => {
  const pod = ["otonom_daemon.py", "otonom_yayin.py", "otonom_film.py"].map((d) => readFileSync(new URL(`../video/${d}`, import.meta.url), "utf8")).join("\n");
  for (const soz of ["kapak üretilemedi", "kapak yüklenemedi", "ilk yorum atılamadı", "altyazı düğmesi", "bölüm atlandı", "Pod yüklemenin hemen ardından kapanmış", "dk sürdü", "Kod güncellenemedi", "YouTube oturumu", "süre sınırı", "biçim yanlış", "ses eklenemedi", "dosya bulunamadı", "pod yarıda kapandı"]) assert.ok(pod.includes(soz), soz);
});

test("Telegram o an almazsa sonuç kaybolmaz, 15 dakikalık tur bir kez daha yollar", async () => {
  for (const ariza of [new Response("<html>Bad Gateway</html>", { status: 502 }), Response.json({ ok: false, error_code: 429, description: "Too Many Requests" }), "kopuk"]) {
    const b = kur({ telegram: (n) => (n === 1 ? ariza : undefined) });
    await b.soyle();
    assert.equal(b.sonuclar(), 1);
    await b.tur();
    assert.equal(b.sonuclar(), 2);
    await b.tur();
    assert.equal(b.sonuclar(), 2);
  }
  const red = kur({ telegram: (n) => (n === 1 ? Response.json({ ok: false, error_code: 403, description: "bot was blocked by the user" }) : undefined) });
  await red.soyle();
  await red.tur();
  assert.equal(red.sonuclar(), 1); // kesin red yinelenmez
});

test("gidemeyen ekip haberi de yinelenir; GitHub anahtarı yoksa bot aynı çalışır", async () => {
  const b = kur({ github: (n) => (n === 1 ? new Response(null, { status: 502 }) : n === 2 ? "kopuk" : undefined) });
  await b.bitti({ id: "a1", message: YAYINDA });
  const haberler = () => b.haber.filter((h) => h.event_type === "video-haberi").length;
  for (const beklenen of [2, 3, 3]) {
    await b.tur();
    assert.equal(haberler(), beklenen);
  }
  const anahtarsiz = kur({ jeton: "" });
  await anahtarsiz.bitti({ id: "a1", message: YAYINDA });
  assert.deepEqual([anahtarsiz.haber.length, anahtarsiz.sonuclar(), anahtarsiz.store.has("haber_kalan")], [0, 1, false]);
});

test("kalıcı arıza KV'nin günlük yazma hakkını bitirmez: turda tek yazış, dört denemeden sonra bırakılır, 4xx hiç saklanmaz", async () => {
  const b = kur({ github: () => new Response(null, { status: 502 }), kv: { haber_kalan: Array.from({ length: 10 }, (_, i) => ({ satir: `s${i}`, n: 1 })) } });
  for (const [tur, gonderilen, yazilan] of [[1, 10, 1], [2, 20, 2], [3, 30, 3], [4, 30, 3], [5, 30, 3]]) {
    await b.kalan();
    assert.deepEqual([tur, b.haber.length, b.yazma()], [tur, gonderilen, yazilan]);
  }
  assert.ok(!b.store.has("haber_kalan"));
  for (const status of [401, 403, 404, 422]) {
    const r = kur({ github: () => new Response(null, { status }) });
    await r.bitti({ id: "a1", message: YAYINDA });
    assert.deepEqual([r.haber.length, r.yazma()], [1, 0]);
  }
});

test("yeni işlevler başka dosyadakiyle aynı adı taşıyıp botun kendi kendini onarmasını kilitlemez", async () => {
  const { tehlikeliIslevler } = await import("../tools/onarim/kapi.mjs");
  const klasor = new URL("../video/telegram/", import.meta.url);
  const { kotu } = tehlikeliIslevler(Object.fromEntries(readdirSync(klasor).filter((x) => x.endsWith(".js")).map((x) => [x, readFileSync(new URL(x, klasor), "utf8")])));
  // Onarıcı işlevleri adıyla tanır. Adı "gonder" olan yeni bir işlev, içinde gonder() geçen tgCall'ı ve onu çağıran yüz ekranı korunan yer saydırmıştı.
  assert.deepEqual(["tgCall", "tgRender", "ciz", "kuyrukEkrani", "gecmisEkrani"].filter((x) => kotu.has(x)), []);
});
