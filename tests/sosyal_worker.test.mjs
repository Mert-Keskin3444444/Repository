// Sosyal medya: Buffer anahtarıyla hesap bağlama, biten videonun hesaplara yüklenmesi, gün ve saat planı, hatalar. Buffer ve Telegram sahtedir.
import "./ozelliksiz.mjs";
import assert from "node:assert/strict";
import { createHash, createHmac } from "node:crypto";
import { test } from "node:test";
import { gizliMi, sifrele } from "../video/telegram/anahtar.js";
import { kanalaKoy } from "../video/telegram/sosyal_telegram.js";
import { gonderi } from "../video/telegram/sosyal_yayin.js";
import { kanalOlcumleri } from "../video/telegram/sosyal_youtube.js";
import { isPaketiAc, isPaketle } from "../video/telegram/sosyal_platform.js";
import { uydurmaMi } from "../video/telegram/sosyal_yazi.js";

const worker = (await import("../video/telegram/cloudflare_worker.js")).default;
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const ANAHTAR = "buf_1a2B3c4D5e6F7g8H9i0J";
const VID = "abcdefghijk";
const DK = 60000;
const KANALLAR = () => [
  { id: "kt", name: "mertvideo", displayName: "Mert <Video>", externalLink: "https://www.tiktok.com/@mertvideo?a=1&b=2", service: "tiktok", type: "business", serviceId: "1", isDisconnected: false, isLocked: false },
  { id: "ki", name: "mert.video", displayName: null, service: "instagram", type: "business", serviceId: "2", isDisconnected: false, isLocked: false },
  { id: "ky", name: "Kanal & Co", displayName: "Kanal & Co", service: "youtube", type: "channel", serviceId: "UC1", isDisconnected: false, isLocked: false },
  { id: "kp", name: "pano", displayName: "pano", service: "pinterest", type: "business", serviceId: "3", isDisconnected: false, isLocked: false },
];

function gecerliMesaj(m) {
  const yigin = [];
  for (const [etiket, kapat, ad] of m.text.matchAll(/<(\/?)([a-z]+)[^>]*>/g)) {
    assert.ok(ad !== "a" || /^<(\/a|a href="https:[^"\s]+")>$/.test(etiket), etiket);
    if (!kapat) yigin.push(ad);
    else assert.equal(yigin.pop(), ad, m.text);
  }
  assert.deepEqual(yigin, [], m.text);
  assert.ok(m.parse_mode !== "HTML" || !/&(?!amp;|lt;|gt;)/.test(m.text), m.text);
  assert.ok(m.text.length <= 4096 && !/undefined|NaN|null|\[object/.test(m.text), m.text);
  for (const satir of m.reply_markup?.inline_keyboard || []) {
    assert.ok(satir.length >= 1 && satir.length <= 8);
    for (const d of satir) {
      assert.ok(d.text && [d.callback_data, d.url].filter(Boolean).length === 1, JSON.stringify(d));
      if (d.callback_data) assert.ok(Buffer.byteLength(d.callback_data) <= 64, d.callback_data);
    }
  }
}

function kur({ kv = {}, kanallar = KANALLAR(), buffer = {}, youtube = {}, groq = null, simdi = Date.parse("2026-12-28T10:00:00Z") } = {}) {
  const depo = new Map(Object.entries(kv).map(([k, v]) => [k, { v: typeof v === "string" ? v : JSON.stringify(v) }]));
  const saat = { t: simdi };
  const kayit = { tg: [], buffer: [], yukleme: [], gonderiler: [], groq: [] };
  const durum = { gecerli: true, kanallar, ...buffer };
  const yt = { izin: true, alinan: null, video: null, istekler: [], ...youtube };
  const a = {};
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", YOUTUBE_CLIENT_ID: "a", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "c", ...(groq ? { GROQ_API_KEY: "G" } : {}),
    CHAT_MEMORY: {
      get: async (k, o) => {
        const v = depo.get(k)?.v;
        const tur = o?.type || o;
        if (v === undefined) return null;
        return tur === "json" ? JSON.parse(v) : tur === "stream" ? new Response(v).body : tur === "arrayBuffer" ? new Response(v).arrayBuffer() : String(v);
      },
      put: async (k, v, o) => void depo.set(k, { v: typeof v === "string" ? v : Buffer.from(await new Response(v).arrayBuffer()), metadata: o?.metadata }),
      delete: async (k) => void depo.delete(k),
      list: async ({ prefix }) => ({ keys: [...depo].filter(([k]) => k.startsWith(prefix)).map(([name, d]) => ({ name, metadata: d.metadata })), list_complete: true }),
    },
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    const j = (x, status = 200, headers) => Response.json(x, { status, headers });
    if (url.includes("api.telegram.org/file/")) return new Response("abcdef");
    if (url.includes("api.telegram.org")) {
      const metod = url.split("/").pop();
      const m = { metod, ...(metod === "sendVideo" ? Object.fromEntries(await new Request(url, init).formData()) : JSON.parse(init.body)) };
      kayit.tg.push(m);
      if (m.text) gecerliMesaj(m);
      const ozel = a.tgYanit?.(metod, m);
      if (ozel instanceof Error) throw ozel;
      if (ozel) return ozel instanceof Response ? ozel : j(ozel);
      return j({ ok: true, result: metod === "getWebhookInfo" ? { url: "https://w/" } : metod === "getFile" ? { file_path: "videos/1.mp4" } : { message_id: 900 + kayit.tg.length } });
    }
    if (url.includes("uploads.buffer.com") || url === "https://api.buffer.com") {
      const govde = JSON.parse(init.body);
      kayit.buffer.push(govde);
      if (init.headers.Authorization !== `Bearer ${ANAHTAR}` && init.headers.Authorization !== `Bearer ${durum.yeniAnahtar}`) return j({ errors: [{ message: "Not authorized", extensions: { code: "UNAUTHORIZED" } }] });
      if (!durum.gecerli && init.headers.Authorization === `Bearer ${ANAHTAR}`) return j({ errors: [{ message: "x", extensions: { code: "UNAUTHORIZED" } }] }, 401);
      if (durum.yogun) return j({ errors: [{ message: "Too many", extensions: { code: "RATE_LIMIT_EXCEEDED" } }] }, 429, { "Retry-After": String(durum.yogun === true ? 600 : durum.yogun) });
      if (url.includes("uploads")) {
        kayit.yukleme.push(govde);
        const dosya = await worker.fetch(new Request(govde.url), env, {});
        assert.equal(dosya.status, 200, "Buffer videoyu imzalı adresten indirebilir");
        assert.equal((await dosya.arrayBuffer()).byteLength, 6);
        return j({ id: `medya${kayit.yukleme.length}`, status: durum.isleniyor ? "processing" : "ready" }, durum.isleniyor ? 202 : 200);
      }
      const { query: q, variables: v } = govde;
      if (q.includes("account")) return j({ data: { account: { id: durum.sahip || "sahip1", organizations: [{ id: "org1" }] } } });
      if (q.includes("channels(")) return j({ data: { channels: durum.kanallar } });
      if (q.includes("assets(")) return j({ data: { assets: { edges: v.ids.map((id) => ({ node: { id, status: durum.isleniyor ? "processing" : "ready" } })) } } });
      if (q.includes("createPost")) {
        if (durum.ret) return j({ data: { createPost: { message: durum.ret } } });
        const g = { id: `g${kayit.gonderiler.length + 1}`, status: "scheduled", text: v.girdi.text, dueAt: v.girdi.dueAt || null, externalLink: null, error: null, createdAt: new Date(saat.t).toISOString(), girdi: v.girdi };
        kayit.gonderiler.push(g);
        if (durum.http502) { durum.http502 = false; return new Response("bad gateway", { status: 502 }); }
        if (durum.yanitKaybolur) { durum.yanitKaybolur = false; throw new Error("fetch failed"); }
        return j({ data: { createPost: { post: g } } });
      }
      if (q.includes("post(") && durum.sorguHatasi) return durum.sorguHatasi();
      if (q.includes("post(")) return j({ data: { post: { ...kayit.gonderiler.find((g) => g.id === v.id), ...durum.sonuc } } });
      if (q.includes("posts(") && durum.bozukYanit) return j({ data: { posts: {} } });
      if (q.includes("posts(")) return j({ data: { posts: { edges: kayit.gonderiler.filter((g) => v.girdi.filter.channelIds.includes(g.girdi.channelId) && g.createdAt >= v.girdi.filter.createdAt.start).map((node) => ({ node: { ...node, metrics: q.includes("metrics") ? durum.olcum?.[node.id] : undefined } })) } } });
      throw new Error("bilinmeyen sorgu: " + q);
    }
    if (url.includes("oauth2.googleapis")) {
      const form = Object.fromEntries(new URLSearchParams(init.body));
      if (yt.jetonHatasi && form.refresh_token === "ek-izin") return yt.jetonHatasi();
      if (form.code) return j({ access_token: "ektok", refresh_token: "ek-izin", scope: "https://www.googleapis.com/auth/youtube.force-ssl", ...yt.jeton });
      if (form.refresh_token !== "ek-izin") return yt.anaIzin === false ? j({ error: "invalid_grant" }, 400) : j({ access_token: "tok", ...yt.anaJeton });
      return yt.izin ? j({ access_token: "ektok" }) : j({ error: "invalid_grant" }, 400);
    }
    if (url.includes("googleapis.com") && (init.headers.Authorization === "Bearer ektok" || /upload|oturum|part=status/.test(url))) return ekYoutube(url, init, j);
    if (yt.anaSusar && url.includes("googleapis.com/youtube")) return j({ error: { message: "x" } }, 500);
    if (url.includes("googleapis.com/youtube")) return j({ items: [{ id: "UC1", snippet: { title: "Kanal & Co" }, statistics: { subscriberCount: "1250", viewCount: "98000", videoCount: yt.anaVideo ?? "42" } }] });
    if (url.includes("groq.com")) {
      const istek = JSON.parse(init.body);
      kayit.groq.push(istek.messages.map((m) => m.content).join("\n"));
      const yanit = typeof groq === "function" ? groq(kayit.groq.length) : groq;
      return yanit ? j({ choices: [{ message: { content: JSON.stringify(yanit) } }] }) : j({ error: { message: "limit" } }, 429);
    }
    if (url.includes("runpod.io")) return j({});
    return j({});
  };
  // Ek kanalın YouTube'u: sürdürülebilir yükleme oturumu, kapak, yorum, video durumu
  const ekYoutube = async (url, init, j) => {
    const bos = (status, headers) => new Response(null, { status, headers });
    if (url.includes("thumbnails/set") && yt.kapakHatasi) return j({ error: { errors: [{ reason: "quotaExceeded" }] } }, 403);
    if (url.includes("thumbnails/set")) { yt.kapak = Buffer.from(init.body).toString(); return j({}); }
    if (url.includes("commentThreads")) { yt.yorum = JSON.parse(init.body).snippet; return j({}); }
    if (url.includes("uploadType=resumable")) {
      yt.istekler.push(JSON.parse(init.body));
      assert.equal(init.headers["X-Upload-Content-Length"], "6");
      yt.alinan = Buffer.alloc(0);
      return bos(200, { location: `https://www.googleapis.com/oturum/${yt.istekler.length}` });
    }
    if (url.includes("/oturum/")) {
      if (yt.oturumOldu) { yt.oturumOldu = false; return bos(404); }
      const aralik = init.headers["Content-Range"] || "";
      if (!aralik.startsWith("bytes */")) {
        const gelen = Buffer.from(await new Response(init.body).arrayBuffer());
        assert.equal(aralik, yt.alinan.length ? `bytes ${yt.alinan.length}-5/6` : "");
        if (yt.yaridaKes) { yt.yaridaKes = false; yt.alinan = gelen.subarray(0, 2); throw new Error("fetch failed"); }
        yt.alinan = Buffer.concat([yt.alinan, gelen]);
        if (yt.alinan.length === 6) yt.video = `yeni${yt.istekler.length}`;
        if (yt.yanitKaybolur) { yt.yanitKaybolur = false; throw new Error("fetch failed"); }
      }
      return yt.alinan.length === 6 ? j({ id: yt.video }) : bos(308, yt.alinan.length ? { range: `bytes=0-${yt.alinan.length - 1}` } : {});
    }
    if (url.includes("/channels?")) return j({ items: [{ id: yt.kanal || "UC2", snippet: { title: "İkinci <Kanal>" }, statistics: {} }] });
    if (yt.sorguHatasi && url.includes("part=status")) return j({ error: { message: "x" } }, yt.sorguHatasi);
    if (url.includes("part=statistics")) return j({ items: [{ id: "yeni1", statistics: { viewCount: "9500", likeCount: "80", commentCount: "4" } }] });
    if (url.includes("/videos?")) return j({ items: yt.silindi ? [] : [{ status: { privacyStatus: yt.gizli ? "private" : "public" }, processingDetails: { processingStatus: yt.isleniyor ? "processing" : "succeeded" } }] });
    throw new Error("beklenmeyen YouTube isteği: " + url);
  };
  const gonder = async (u) => {
    let p;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify({ update_id: 1, ...u }) }), env, { waitUntil: (x) => (p = x) });
    await p;
  };
  const pod = (yol, method, body) => worker.fetch(new Request("https://w" + yol, { method, body, headers: { "x-mert-key": "K", "content-length": String(body.length) } }), env, { waitUntil: () => {} });
  Object.assign(a, {
    env, depo, kayit, durum, saat, yt,
    podIste: async (yol, govde, anahtar = "K") => {
      const r = await worker.fetch(new Request(`https://w${yol}`, { headers: { "x-mert-key": anahtar }, ...(govde ? { method: "POST", body: JSON.stringify(govde) } : {}) }), env, { waitUntil: () => {} });
      return { kod: r.status, ...(await r.json()) };
    },
    dokun: (data) => gonder({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    yaz: (text, istem) => gonder({ message: { message_id: 55, text, from: { id: 42 }, chat: { id: 42 }, ...(istem ? { reply_to_message: { text: istem } } : {}) } }),
    mesaj: (msg) => gonder({ message: { message_id: 56, from: { id: 42 }, chat: { id: 42, type: "private" }, ...msg } }),
    video: (ek = {}, caption, tur = "video", mesaj = {}) => gonder({ message: { message_id: 55, from: { id: 42 }, chat: { id: 42 }, caption, ...(tur === "animation" ? { document: { file_id: "F", mime_type: "video/mp4" } } : {}), [tur]: { file_id: "F", file_unique_id: "U", file_size: 6, width: 720, height: 1280, duration: 20, ...ek }, ...mesaj } }),
    zaman: () => worker.scheduled({}, env),
    birak: async (id = "is1", ek = {}) => {
      await pod(`/paylas/${id}`, "POST", JSON.stringify({ boyut: 6, parca: 1 }));
      await pod(`/paylas/${id}/0`, "PUT", "abcdef");
      return pod(`/paylas/${id}`, "POST", JSON.stringify({ is: id, tamam: true, boyut: 6, parca: 1, parca_boyu: 1000, sha256: `sha-${id}`, baslik: `Fener ${id}`, aciklama: "Işık söndü.", etiketler: ["deniz"], ilk_yorum: "Sence?", dikey: true, gercekci: true, youtube: VID, en: 1080, boy: 1920, sure: 24, kapak_an: 3.2, ...ek }));
    },
    json: (k) => JSON.parse(depo.get(k)?.v || "null"),
    son: () => kayit.tg.filter((m) => m.text).at(-1),
    isler: () => JSON.parse(depo.get("sosyal_is")?.v || "[]"),
  });
  return a;
}
const dugmeler = (m) => (m.reply_markup?.inline_keyboard || []).flat();
const veri = (m) => dugmeler(m).map((d) => d.callback_data).filter(Boolean);
const saatli = (t, a) => t.mock.method(Date, "now", () => a.saat.t);
const bagli = async (t, ayar) => {
  const a = kur(ayar);
  saatli(t, a);
  await a.dokun("+/sosyal anahtar");
  await a.yaz(ANAHTAR, a.son().text);
  a.kayit.tg.length = 0;
  return a;
};
const gecmis = (durum) => [{ id: "is1", videoId: VID, durum, baslik: "Fener", tur: "short", ts: 1 }];

test("hesap bağlama: adımlar düğmeyle ilerler, anahtar şifreli saklanır, mesajı silinir, hesaplar listelenir", async (t) => {
  const a = kur();
  saatli(t, a);
  await a.dokun("/sosyal");
  assert.match(a.son().text, /TikTok ve Instagram'ı bir kez bağlaman yeterli/);
  await a.dokun("/sosyal bagla");
  await a.dokun("/sosyal bagla tiktok");
  assert.deepEqual(dugmeler(a.son()).filter((d) => d.url).map((d) => new URL(d.url).hostname), ["login.buffer.com", "publish.buffer.com", "publish.buffer.com"]);
  assert.match(a.son().text, /yalnız gizli/);
  await a.dokun("+/sosyal anahtar");
  const istem = a.son();
  assert.ok(istem.reply_markup.force_reply && istem.text.startsWith("🔑"));
  await a.yaz(` ${ANAHTAR} `, istem.text);
  assert.ok(a.kayit.tg.some((m) => m.metod === "deleteMessage" && m.message_id === 55), "anahtar sohbette kalmaz");
  assert.match(a.son().text, /✅ Bağlandı:.*Mert &lt;Video&gt;.*mert\.video/);
  assert.match(a.son().text, /YouTube • Kanal &amp; Co(<\/a>)?\n {5}⚠️ botun zaten yüklediği ana kanal/, "aynı kanala iki kez yüklenmez");
  const { hesaplar, baglantilar } = a.json("sosyal_hesap");
  assert.deepEqual(hesaplar.map((h) => [h.id, h.platform, h.acik]), [["h1", "tiktok", true], ["h2", "instagram", true], ["h3", "youtube", false]]);
  assert.equal(baglantilar.length, 1);
  const hepsi = JSON.stringify([...a.depo].map(([k, d]) => [k, String(d.v)])) + JSON.stringify(a.kayit.tg);
  assert.ok(!hepsi.includes(ANAHTAR), "anahtar açık hâliyle hiçbir yerde durmaz");
  await a.dokun("/sosyal yenile");
  assert.match(a.son().text, /yeni hesap yok/);
  assert.equal(a.json("sosyal_hesap").hesaplar.length, 3);
});

test("adımları okuyup Buffer'dan dönen Mert anahtarı düğmeye basmadan, yanıtlamadan yapıştırsa da tanınır; istem yokken uzun sözcük sohbettir", async (t) => {
  const on_eksiz = ANAHTAR.replace("buf_", "Zx9");
  const a = kur({ buffer: { yeniAnahtar: on_eksiz } });
  saatli(t, a);
  await a.yaz(on_eksiz);
  assert.equal(a.json("sosyal_hesap"), null);
  await a.dokun("/sosyal bagla instagram");
  assert.match(a.son().text, /profesyonel/);
  const adimlar = a.son().text;
  await a.yaz(on_eksiz);
  assert.equal(a.json("sosyal_hesap").hesaplar.length, 3);
  assert.ok(![...a.depo].some(([, d]) => String(d.v).includes(on_eksiz)), "anahtar sohbet geçmişine düşmez");
  assert.ok(gizliMi(on_eksiz, adimlar.replace(/<[^>]+>/g, "")), "adımlara yanıt verilirse de yazara verilmez");
  assert.ok(gizliMi(ANAHTAR, "Ana ekran"));
  const b = kur();
  saatli(t, b);
  await b.yaz(ANAHTAR);
  assert.equal(b.json("sosyal_hesap").hesaplar.length, 3, "Buffer ön ekli anahtar her zaman tanınır");
});

test("yanlış anahtar ve hesapsız Buffer anlaşılır biçimde söylenir", async (t) => {
  const a = kur();
  saatli(t, a);
  for (const yanlis of ["buf_yanlisanahtar123456", "merhaba dünya"]) {
    await a.yaz(yanlis, "🔑 Buffer anahtarını yapıştır\nx");
    assert.match(a.son().text, /BUFFER BAĞLANMADI/);
    assert.ok(!a.son().text.includes(yanlis));
    assert.equal(a.json("sosyal_hesap"), null);
  }
  a.durum.kanallar = [];
  await a.yaz(ANAHTAR, "🔑 Buffer anahtarını yapıştır\nx");
  assert.match(a.son().text, /bağlı hesap yok/);
  await a.dokun("/sosyal bagla tiktok");
  assert.ok(veri(a.son()).includes("/sosyal yenile"), "anahtar bir kez istenir");
});

test("otomatik modda biten video bütün açık hesaplara gider, dosya bir kez yüklenir, sonuç bağlantısıyla karta yazılır", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "auto" } });
  assert.equal((await a.birak()).status, 200);
  assert.equal(a.kayit.yukleme.length, 1);
  assert.deepEqual(a.kayit.gonderiler.map((g) => g.girdi.channelId), ["kt", "ki"]);
  const [tt, ig] = a.kayit.gonderiler.map((g) => g.girdi);
  assert.deepEqual([tt.mode, tt.schedulingType, tt.dueAt], ["shareNow", "automatic", undefined]);
  assert.deepEqual(tt.assets, [{ video: { id: "medya1", metadata: { thumbnailOffset: 3200 } } }]);
  assert.deepEqual(tt.metadata, { tiktok: { isAiGenerated: true } });
  assert.equal(tt.text, "Fener is1\n\nIşık söndü.\n\n#deniz #yapayzeka");
  assert.deepEqual(ig.metadata.instagram, { type: "reel", shouldShareToFeed: true, isAiGenerated: true, firstComment: "Sence?" });
  assert.ok(!a.kayit.tg.some((m) => m.metod === "sendVideo"), "hesap bağlıyken dosya ayrıca atılmaz");
  a.durum.sonuc = { status: "sent", externalLink: "https://tiktok.com/@m/1" };
  a.saat.t += 15 * DK;
  await a.zaman();
  assert.deepEqual(a.isler().map((i) => i.durum), ["yayinda", "yayinda"]);
  assert.ok(dugmeler(a.son()).some((d) => d.url === "https://tiktok.com/@m/1"));
  await a.zaman(); // günlük yoklama
  const oncesi = a.kayit.buffer.length;
  await a.birak();
  await a.zaman();
  assert.equal(a.kayit.gonderiler.length, 2, "aynı video ikinci kez yüklenmez");
  assert.equal(a.kayit.buffer.length, oncesi);
});

test("onaylı modda YouTube'da yayınlanmasını bekler; düğmeyle hemen de paylaşılır, vazgeçilir", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "manuel", uretim_gecmis: gecmis("onay") } });
  await a.birak();
  await a.zaman();
  assert.equal(a.kayit.gonderiler.length, 0);
  assert.match(a.kayit.tg.filter((m) => m.text).map((m) => m.text).join(), /YouTube'da yayınlanınca gider/);
  a.depo.set("uretim_gecmis", { v: JSON.stringify(gecmis("yayinda")) });
  await a.zaman();
  assert.equal(a.kayit.gonderiler.length, 2);
  await a.birak("is2", { youtube: "zzzzzzzzzzz" });
  await a.dokun("/sosyal iptal is2");
  assert.match(a.son().text, /paylaşılmayacak/);
  await a.zaman();
  assert.equal(a.kayit.gonderiler.length, 2);
  await a.dokun("/sosyal paylas is2");
  assert.equal(a.kayit.gonderiler.length, 4);
});

test("bir video yalnız seçilen hesapta paylaşılabilir; kapalı hesap da elle seçilir", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "manuel", uretim_gecmis: gecmis("onay") } });
  await a.dokun("/sosyal ac h1 0");
  await a.birak();
  await a.dokun("/sosyal video is1");
  assert.ok(["/sosyal paylas is1 h1", "/sosyal paylas is1 h2"].every((k) => veri(a.son()).includes(k)));
  await a.dokun("/sosyal paylas is1 h1");
  assert.deepEqual(a.kayit.gonderiler.map((g) => g.girdi.channelId), ["kt"]);
  assert.deepEqual(a.isler().map((i) => [i.h, i.durum]), [["h2", "bekler"], ["h1", "gonderildi"]]);
  assert.equal(new Set(a.kayit.tg.filter((m) => m.metod === "editMessageText").map((m) => m.message_id)).size, 1, "durum aynı kartta güncellenir");
});

test("YouTube'dan silinen videonun bekleyen işleri kapanır", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "manuel", uretim_gecmis: gecmis("silindi") } });
  await a.birak();
  assert.deepEqual(a.isler().map((i) => i.durum), ["iptal", "iptal"]);
});

test("kendi günü ve saati olan hesapta videolar sırayla dizilir, Buffer'a tam saatiyle verilir", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "takvim", uretim_gecmis: gecmis("onay") } });
  await a.dokun("/sosyal ac h2 0");
  await a.dokun("/sosyal plan h1 1");
  for (const g of [1, 3, 4, 5, 6, 0]) await a.dokun(`/sosyal gun h1 ${g}`);
  assert.deepEqual(a.json("sosyal_hesap").hesaplar[0].plan, { gunler: [2], saatler: [18] });
  await a.dokun("/sosyal gun h1 2");
  assert.deepEqual(a.json("sosyal_hesap").hesaplar[0].plan.gunler, [2], "son gün kaldırılamaz");
  await a.dokun("/sosyal saat h1 21");
  await a.dokun("/sosyal saat h1 18");
  await a.birak("is1");
  await a.birak("is2");
  // 28 Aralık 2026 pazartesi: salı 21:00 (18:00 UTC) ve bir hafta sonrası
  assert.deepEqual(a.isler().map((i) => new Date(i.ts).toISOString()), ["2026-12-29T18:00:00.000Z", "2027-01-05T18:00:00.000Z"]);
  await a.zaman();
  assert.equal(a.kayit.gonderiler.length, 0);
  a.saat.t = Date.parse("2026-12-29T17:46:00Z");
  await a.zaman();
  assert.deepEqual(a.kayit.gonderiler.map((g) => [g.girdi.mode, g.girdi.dueAt]), [["customScheduled", "2026-12-29T18:00:00.000Z"]]);
  await a.zaman();
  assert.equal(a.kayit.gonderiler.length, 1);
  assert.match(a.son().text, /Bugün 21:00/);
});

test("Buffer'ın yanıtı kaybolursa gönderi önce aranır, ikinci kez kurulmaz", async (t) => {
  for (const kusur of ["yanitKaybolur", "http502"]) {
    const a = await bagli(t, { kv: { yt_upload_mode: "auto" }, kanallar: KANALLAR().slice(0, 1), buffer: { [kusur]: true } });
    await a.birak();
    assert.equal(a.kayit.gonderiler.length, 1);
    assert.equal(a.isler()[0].durum, "planli");
    a.saat.t += 15 * DK;
    await a.zaman();
    assert.equal(a.kayit.gonderiler.length, 1, kusur);
    assert.deepEqual([a.isler()[0].durum, a.isler()[0].gonderi], ["gonderildi", "g1"]);
    t.mock.restoreAll();
  }
});

test("yüklemedeki kod hatası hata defterine düşer, video yeniden denenir; ağ hatası deftere girmez", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "auto" }, kanallar: KANALLAR().slice(0, 1), buffer: { yanitKaybolur: true, bozukYanit: true } });
  await a.birak();
  assert.equal(a.json("hata_defteri"), null);
  a.saat.t += 15 * DK;
  await a.zaman();
  const [k, ...kalan] = a.json("hata_defteri");
  assert.deepEqual([k.ad, k.islev, kalan.length, a.isler()[0].durum], ["TypeError", "gonderiAra", 0, "planli"]);
  a.durum.bozukYanit = false;
  a.saat.t += 15 * DK;
  await a.zaman();
  assert.deepEqual([a.isler()[0].durum, a.kayit.gonderiler.length], ["gonderildi", 1]);
});

test("kurulan gönderinin durumu okunamayınca ikinci gönderi kurulmaz: anahtar yenilenince ve Yeniden Dene'de yalnız durumu sorulur", async (t) => {
  const iki = { kv: { yt_upload_mode: "auto" }, buffer: { yeniAnahtar: "buf_yenisi1234567890abc" } };
  const surdur = async (a, n) => { for (; n; n--) { a.saat.t += 60 * DK; await a.zaman(); } };
  const bitir = async (a, neden) => {
    assert.deepEqual([a.kayit.gonderiler.length, a.isler().map((i) => i.durum).join()], [2, "gonderildi,gonderildi"], neden);
    a.durum.sonuc = { status: "sent", externalLink: "https://x.com/1" };
    await surdur(a, 1);
    assert.deepEqual([a.kayit.gonderiler.length, a.isler().map((i) => i.durum).join()], [2, "yayinda,yayinda"], neden);
    t.mock.restoreAll();
  };
  let a = await bagli(t, iki);
  await a.birak();
  a.durum.gecerli = false;
  await surdur(a, 3);
  assert.equal(a.isler().map((i) => i.durum).join(), "hata,hata");
  await a.yaz(a.durum.yeniAnahtar, "🔑 Buffer anahtarını yapıştır\nx");
  await bitir(a, "anahtar yenilendi");
  for (const komut of ["/sosyal dene is1", "/sosyal paylas is1"]) {
    a = await bagli(t, iki);
    await a.birak();
    a.durum.sorguHatasi = () => new Response("bad gateway", { status: 502 });
    await surdur(a, 8);
    assert.equal(a.isler().map((i) => i.durum).join(), "hata,hata");
    a.durum.sorguHatasi = null;
    await a.dokun(komut);
    await bitir(a, komut);
  }
  a = await bagli(t, iki);
  await a.birak();
  a.durum.sorguHatasi = () => Response.json({ data: { post: null }, errors: [{ message: "yok", extensions: { code: "NOT_FOUND" } }] });
  await surdur(a, 1);
  assert.equal(a.isler().map((i) => i.durum).join(), "iptal,iptal", "Buffer'dan silinen gönderi");
  t.mock.restoreAll();
  a = await bagli(t, iki);
  await a.birak();
  a.durum.sonuc = { status: "error", error: { message: "Video çok kısa" } };
  await surdur(a, 1);
  a.durum.sonuc = null;
  await a.dokun("/sosyal dene is1");
  assert.equal(a.kayit.gonderiler.length, 4, "platformun geri çevirdiği gönderi yeniden kurulur");
});

test("ek kanalda durumu okunamayan video yeniden yüklenmez", async (t) => {
  for (const kusur of [{ sorguHatasi: 403 }, { izin: false }]) {
    const a = await kanalli(t);
    await a.birak();
    assert.equal(a.isler()[0].durum, "gonderildi");
    Object.assign(a.yt, kusur);
    a.saat.t += 15 * DK;
    await a.zaman();
    assert.equal(a.isler()[0].durum, "hata");
    Object.assign(a.yt, { sorguHatasi: 0, izin: true, oturumOldu: true });
    await a.dokun("/sosyal dene is1");
    a.saat.t += 15 * DK;
    await a.zaman();
    assert.deepEqual([a.isler()[0].durum, a.yt.istekler.length], ["yayinda", 1]);
    t.mock.restoreAll();
  }
});

test("Buffer iki saat susarsa haber verilir; Şimdi Paylaş ya da Yeniden Dene ikinci gönderi kurmaz, durumu sorar", async (t) => {
  for (const komut of ["/sosyal paylas is1", "/sosyal paylas is1 h1", "/sosyal dene is1"]) {
    const a = await bagli(t, { kv: { yt_upload_mode: "auto" }, kanallar: KANALLAR().slice(0, 1) });
    await a.birak();
    a.saat.t += 150 * DK;
    await a.zaman();
    assert.equal(a.isler()[0].durum, "hata");
    await a.dokun(komut);
    assert.deepEqual([a.isler()[0].durum, a.kayit.gonderiler.length], ["gonderildi", 1], komut);
    a.durum.sonuc = { status: "sent", externalLink: "https://tiktok.com/@m/1" };
    a.saat.t += 15 * DK;
    await a.zaman();
    assert.deepEqual([a.isler()[0].durum, a.kayit.gonderiler.length], ["yayinda", 1], komut);
    t.mock.restoreAll();
  }
});

test("videoyu işlemesi süren Buffer beklenir, yoğunsa söylediği süre kadar durulur", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "auto" }, kanallar: KANALLAR().slice(0, 1), buffer: { isleniyor: true } });
  await a.birak();
  assert.equal(a.kayit.gonderiler.length, 0);
  a.durum.isleniyor = false;
  a.durum.yogun = true;
  a.saat.t += 5 * DK;
  await a.zaman();
  const [is] = a.isler();
  assert.equal(is.sonra, a.saat.t + 600000);
  a.durum.yogun = false;
  a.saat.t += 11 * DK;
  await a.zaman();
  assert.equal(a.kayit.gonderiler.length, 1);
  assert.equal(a.kayit.yukleme.length, 1);
});

test("platform reddederse neden ve düğmeler gelir, yeniden denenince geçer", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "auto" }, kanallar: KANALLAR().slice(0, 1), buffer: { ret: "Video <too> long" } });
  await a.birak();
  const uyari = a.kayit.tg.filter((m) => m.text).find((m) => /yüklenemedi/.test(m.text));
  assert.match(uyari.text, /Video &lt;too&gt; long/);
  assert.deepEqual(veri(uyari), ["+/sosyal dene is1", "+/sosyal dosya is1", "+/sosyal"]);
  a.durum.ret = null;
  await a.dokun("+/sosyal dene is1");
  assert.equal(a.isler()[0].durum, "gonderildi");
  assert.equal(a.kayit.yukleme.length, 1);
  await a.dokun("/sosyal dosya is1");
  assert.ok(a.kayit.tg.some((m) => m.metod === "sendVideo"));
});

test("anahtarın süresi dolunca haber gelir; yenisi yapıştırılınca düşen yüklemeler kendiliğinden sürer", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "auto" }, kanallar: KANALLAR().slice(0, 1), buffer: { yeniAnahtar: "buf_yenisi1234567890abc" } });
  a.durum.gecerli = false;
  const metinler = () => a.kayit.tg.filter((m) => m.text).map((m) => m.text).join();
  const saat = async (n = 1) => { for (; n; n--) { a.saat.t += 60 * DK; await a.zaman(); } };
  await a.birak();
  assert.doesNotMatch(metinler(), /yüklenemedi|koptu/, "tek ret yüzünden yeni anahtar istenmez");
  await saat(2);
  assert.match(metinler(), /geçersiz ya da süresi dolmuş/);
  await saat(2);
  assert.match(a.son().text, /Buffer bağlantısı koptu/);
  const sayi = a.kayit.tg.length;
  a.saat.t += 24 * 60 * DK;
  await a.zaman();
  assert.ok(!a.kayit.tg.slice(sayi).some((m) => /koptu/.test(m.text || "")), "aynı kopma her gün yeniden söylenmez");
  await a.yaz(a.durum.yeniAnahtar, "🔑 Buffer anahtarını yapıştır\nx");
  await a.zaman();
  assert.equal(a.kayit.gonderiler.length, 1);
  assert.equal(a.json("sosyal_hesap").baglantilar.length, 1);
});

test("Buffer'da sonradan kopan hesap video beklemeden bildirilir; kişisel Instagram'ın çaresi yazar", async (t) => {
  const a = await bagli(t);
  await a.zaman();
  a.durum.kanallar[0].isDisconnected = true;
  a.durum.kanallar[1].type = "profile";
  a.saat.t += 24 * 60 * DK;
  await a.zaman();
  assert.match(a.son().text, /Yükleme alamayan hesap var: .*TikTok.*Instagram/);
  await a.dokun("/sosyal hesap h2");
  assert.match(a.son().text, /Profesyonel hesaba geç/);
  await a.birak();
  assert.equal(a.kayit.gonderiler.length, 0, "alamayacağı bilinen hesaba yüklenmez");
  assert.ok(a.kayit.tg.some((m) => m.metod === "sendVideo"), "dosya elle paylaşılsın diye gelir");
});

/** n kez birer saat ilerletir, o sırada gelen mesajları döner. */
const saatler = async (a, n = 1) => {
  const bas = a.kayit.tg.length;
  for (; n; n--) { a.saat.t += 60 * DK; await a.zaman(); }
  return a.kayit.tg.slice(bas).map((m) => m.text).filter((x) => x && !/RunPod|🎉/.test(x)).join("\n");
};

test("Buffer sağlam anahtarı bir an tanımazsa Mert'ten bir şey istenmez; gerçekten kopan bağlantı düzelince kendiliğinden sürer", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "auto" }, kanallar: KANALLAR().slice(0, 1) });
  const b = () => a.json("sosyal_hesap").baglantilar[0];
  await a.zaman();
  a.durum.gecerli = false;
  assert.equal(await saatler(a, 21), "", "ertesi sabahki yoklama ilk reddi sessizce sayar");
  assert.deepEqual([b().bozuk, b().ret], [false, 1]);
  a.durum.gecerli = true;
  assert.equal(await saatler(a, 2), "");
  assert.deepEqual([b().bozuk, b().ret], [false, 0], "sağlam yanıt sayacı sıfırlar");

  a.durum.gecerli = false;
  assert.match(await saatler(a, 26), /Buffer bağlantısı koptu/);
  await a.birak();
  await saatler(a, 3);
  assert.equal(a.isler()[0].durum, "hata");
  a.durum.gecerli = true;
  assert.match(await saatler(a, 2), /kendiliğinden düzeldi, yapman gereken bir şey yok: 🎵 TikTok/);
  assert.deepEqual([b().bozuk, a.isler()[0].durum, a.kayit.gonderiler.length], [false, "gonderildi", 1], "düşen video da kendiliğinden gider");
});

test("/saglik bağlantıların durumunu adsız ve kimliksiz söyler: yayın günlüğü herkese açıktır", async (t) => {
  const a = await bagli(t);
  Object.assign(a.env, { ONARIM_OZET: createHash("sha256").update("onarim").digest("hex") });
  const sor = async (basliklar) => (await worker.fetch(new Request("https://w/saglik", { headers: basliklar }), a.env, {})).json();
  const { baglanti } = await sor({ "x-onarim": "onarim" });
  assert.match(baglanti, /^YouTube açık \(izin süresi bilinmiyor\); Buffer anahtarı sağlam; tiktok sağlam; instagram sağlam/);
  for (const ozel of ["mert", "Kanal & Co", "UC1", ANAHTAR, "sahip1"]) assert.ok(!baglanti.toLowerCase().includes(ozel.toLowerCase()), ozel);
  assert.equal((await sor({})).baglanti, undefined);
});

test("kopuk görünen bağlantı, ekran açılınca yeniden denenir: düzelmişse yeniden bağlama istenmez", async (t) => {
  const a = await bagli(t, { kanallar: KANALLAR().slice(0, 1) });
  const bozuk = a.json("sosyal_hesap");
  bozuk.baglantilar[0].bozuk = true;
  a.depo.set("sosyal_hesap", { v: JSON.stringify(bozuk) });
  await a.dokun("/sosyal");
  assert.doesNotMatch(a.son().text, /anahtarının süresi/);
  assert.ok(!veri(a.son()).includes("+/sosyal anahtar"));
  a.durum.gecerli = false;
  a.depo.set("sosyal_hesap", { v: JSON.stringify(bozuk) });
  await a.dokun("/sosyal");
  assert.match(a.son().text, /anahtarının süresi dolmuş ya da silinmiş[^]*Hesaplarını yeniden bağlaman gerekmez/);
  await a.dokun("+/sosyal anahtar");
  assert.match(a.son().text, /1 year/, "yenilerken de sürenin bir yıl seçileceği yazar");
});

test("Buffer'da görünmeyen hesap silinmez: yeniden eklenince ya da başka üyelikten gelince ayarlarıyla sürer", async (t) => {
  const a = await bagli(t, { kanallar: KANALLAR().slice(0, 2), buffer: { yeniAnahtar: "buf_yenisi1234567890abc" } });
  const h = () => a.json("sosyal_hesap").hesaplar.map((x) => [x.id, x.kanal, x.b, x.acik, Boolean(x.plan), Boolean(x.kopuk)]);
  await a.zaman();
  await a.dokun("/sosyal plan h1 1");
  await a.dokun("/sosyal ac h2 0");
  const [tiktok, instagram] = a.durum.kanallar;
  a.durum.kanallar = [instagram];
  await a.dokun("/sosyal yenile");
  assert.deepEqual(h(), [["h1", "kt", "b1", true, true, false], ["h2", "ki", "b1", false, false, false]], "tek eksik yanıtta hesap ne silinir ne kopar");
  assert.match(await saatler(a), /Yükleme alamayan hesap var: 🎵 TikTok/);
  await a.dokun("/sosyal hesap h1");
  assert.match(a.son().text, /Buffer'da artık görünmüyor, orada yeniden ekle/);
  assert.ok(veri(a.son()).includes("/sosyal kaldir h1"), "yalnız o hesap kaldırılabilir");
  const n = a.depo.get("sosyal_hesap");
  await saatler(a);
  assert.equal(a.depo.get("sosyal_hesap"), n, "değişmeyen kayıt yeniden yazılmaz");
  a.durum.kanallar = [{ ...tiktok, id: "kt-yeni" }, instagram];
  assert.match(await saatler(a), /kendiliğinden düzeldi/);
  assert.deepEqual(h().sort(), [["h1", "kt-yeni", "b1", true, true, false], ["h2", "ki", "b1", false, false, false]]);

  // Anahtarı ölen üyeliğin yerine başka Buffer üyeliği: aynı TikTok ve Instagram, ayrı kimlikler.
  a.durum.gecerli = false;
  await saatler(a, 26);
  assert.equal(a.json("sosyal_hesap").baglantilar[0].bozuk, true);
  a.durum.sahip = "sahip2";
  a.durum.kanallar = a.durum.kanallar.map((k) => ({ ...k, id: `${k.id}-2` }));
  await a.yaz(a.durum.yeniAnahtar, "🔑 Buffer anahtarını yapıştır");
  assert.deepEqual(h().sort(), [["h1", "kt-yeni-2", "b2", true, true, false], ["h2", "ki-2", "b2", false, false, false]]);
  assert.deepEqual(a.json("sosyal_hesap").baglantilar.map((x) => x.id), ["b2"], "ölen anahtar bir daha sorulmaz");
});

test("hesap kaydı okunamazsa hiçbir hesap silinmez", async (t) => {
  const a = await bagli(t);
  const kayit = a.depo.get("sosyal_hesap").v, asil = a.env.CHAT_MEMORY.get;
  a.env.CHAT_MEMORY.get = async (k, o) => { if (k === "sosyal_hesap") throw new Error("KV yanıt vermedi"); return asil(k, o); };
  for (const komut of ["/sosyal ac h1 0", "/sosyal yenile", "/sosyal kaldir h9 evet"]) await a.dokun(komut);
  await a.yaz(ANAHTAR, "🔑 Buffer anahtarını yapıştır");
  await a.zaman();
  assert.equal(a.depo.get("sosyal_hesap").v, kayit);
});

const kanalli = async (t, { hesap = {}, ...ayar } = {}) => {
  const gizli = await sifrele({ TELEGRAM_BOT_TOKEN: "T" }, "ek-izin");
  const a = kur({ ...ayar, kv: { yt_upload_mode: "auto", sosyal_hesap: { baglantilar: [], hesaplar: [{ id: "h1", platform: "youtube", kanal: "UC2", ad: "İkinci & Kanal", acik: true, plan: null, gizli, ...hesap }] }, ...ayar.kv } });
  saatli(t, a);
  return a;
};

test("ek YouTube kanalı Google izniyle eklenir, asıl kanalın oturumuna dokunulmaz; aynı kanal iki kez eklenmez", async (t) => {
  const a = kur({ kv: { yt_upload_mode: "auto" } });
  saatli(t, a);
  const izinVer = async () => {
    await a.dokun("/sosyal bagla youtube");
    assert.match(a.son().text, /BAŞKA YOUTUBE KANALI EKLE/);
    const adres = new URL(dugmeler(a.son()).find((d) => d.url?.startsWith("https://accounts.google.com/")).url);
    const state = adres.searchParams.get("state");
    await a.yaz(`http://127.0.0.1:8765/?state=${state}&code=4%2Fabc&scope=x`);
    return state;
  };
  const state = await izinVer();
  assert.match(a.son().text, /✅ Bağlandı: ▶️ YouTube • İkinci &lt;Kanal&gt;/);
  assert.deepEqual(a.json("sosyal_hesap").hesaplar.map((h) => [h.id, h.kanal, h.acik]), [["h1", "UC2", true]]);
  assert.equal(a.json("anahtarlar"), null, "asıl kanalın oturumu değişmez");
  assert.ok(![...a.depo.values()].some((d) => String(d.v).includes("ek-izin")), "izin açık yazılmaz");
  await a.yaz(`http://127.0.0.1:8765/?state=${state}&code=4%2Fabc&scope=x`);
  assert.match(a.son().text, /BAĞLANMADI/, "aynı adres ikinci kez geçmez");
  assert.ok(veri(a.son()).includes("/sosyal bagla youtube") && !veri(a.son()).includes("/youtube_bagla"));
  await a.dokun("/sosyal ac h1 0");
  a.yt.jeton = { refresh_token_expires_in: 604800 };
  await izinVer();
  assert.match(a.son().text, /7 gün sonra/);
  assert.deepEqual(a.json("sosyal_hesap").hesaplar.map((h) => [h.id, h.acik]), [["h1", false]], "yeniden bağlanan kanalın ayarı durur");
  a.yt.kanal = "UC1";
  await izinVer();
  assert.match(a.son().text, /BU ZATEN ANA KANALIN/);
  assert.equal(a.json("sosyal_hesap").hesaplar.length, 1);
});

test("bağlı hesaplar tek listede: ana kanal adı ve abonesiyle, ötekiler profil bağlantısıyla, eksik platform 'bağlı değil'", async (t) => {
  const a = await bagli(t, { kanallar: KANALLAR().slice(0, 1) });
  const listele = async () => (await a.yaz("Bağlı olan hesaplarımı göster"), a.son());
  let m = await listele();
  assert.match(m.text, /Bağlı hesapların \(2\)/);
  assert.match(m.text, /<a href="https:\/\/www\.youtube\.com\/channel\/UC1">▶️ YouTube • Kanal &amp; Co<\/a>\n {5}🟢 ana kanal, bot doğrudan yükler • 👥 1\.250 abone/);
  assert.match(m.text, /<a href="https:\/\/www\.tiktok\.com\/@mertvideo\?a=1&amp;b=2">🎵 TikTok • Mert &lt;Video&gt;<\/a>\n {5}🟢/);
  assert.match(m.text, /📸 Instagram\n {5}⚪ bağlı değil/);
  assert.ok(!/TikTok\n {5}⚪/.test(m.text), "bağlı platform eksik sayılmaz");

  await a.dokun("/sosyal hesap h1");
  assert.match(a.son().text, /@mertvideo\n[\s\S]*henüz video yüklenmedi/);
  assert.ok(dugmeler(a.son()).some((d) => d.url === "https://www.tiktok.com/@mertvideo?a=1&b=2"));
  await a.dokun("/sosyal hesap ana");
  assert.match(a.son().text, /1\.250 abone • 🎬 42 video • 👁 98\.000 izlenme/);
  assert.ok(!/Google bu izni/.test(a.son().text));
  a.yt.anaJeton = { refresh_token_expires_in: 3 * 86400 };
  await a.dokun("/sosyal hesap ana");
  assert.match(a.son().text, /Google bu izni 3 gün sonra kapatır[^]*Kalıcı Yap/);

  a.yt.anaSusar = true;
  assert.match((await listele()).text, /YouTube • Kanal &amp; Co<\/a>\n {5}🟡 ana kanal, YouTube şu an yanıt vermedi/, "ad son bilinen, durum dürüst");
  a.yt.anaIzin = false;
  m = await listele();
  assert.match(m.text, /Bağlı hesapların \(1\)[\s\S]*⚠️ bağlı değil, izni kapanmış/);
  await a.dokun("/sosyal hesap ana");
  assert.ok(veri(a.son()).includes("+/youtube_bagla"));
});

test("Yayın ekranı bağlı hesapları adıyla yazar, ana kanalın adını bir kez okur, kopanı işaretler", async (t) => {
  const a = await bagli(t);
  await a.dokun("/kat_yt");
  assert.match(a.son().text, /Bağlı hesapların<\/b>\n▶️ Kanal &amp; Co\n🎵 Mert &lt;Video&gt;\n📸 mert\.video$/);
  a.yt.anaSusar = true;
  a.depo.set("nobetci", { v: JSON.stringify({ ts: a.saat.t + DK, youtube: "kapali" }) });
  await a.dokun("/kat_yt");
  assert.match(a.son().text, /▶️ Kanal &amp; Co ⚠️ bağlantısı kopmuş/);
  a.saat.t += 2 * DK;
  a.yt.anaSusar = false;
  a.yt.jeton = { refresh_token: "yeni-ana" };
  await a.dokun("/youtube_bagla");
  const state = new URL(dugmeler(a.son()).find((d) => d.url?.startsWith("https://accounts.google.com/")).url).searchParams.get("state");
  a.yt.kanal = "UC9";
  await a.yaz(`http://127.0.0.1:8765/?state=${state}&code=4%2Fabc&scope=x`);
  assert.match(a.son().text, /YOUTUBE BAĞLANDI/);
  await a.dokun("/kat_yt");
  assert.match(a.son().text, /▶️ İkinci &lt;Kanal&gt;\n/, "yeniden bağlanan kanal yeni adıyla, kopuk yazılmadan görünür");
});

test("bir turda en çok altı iş yürür (dış istek sınırı), kalanı ve günlük yoklama sonraki tura kalır", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "auto" } });
  await a.birak();
  const [ornek] = a.isler();
  a.depo.set("sosyal_is", { v: JSON.stringify(Array.from({ length: 8 }, (_, n) => ({ ...ornek, id: `is1.${n}`, durum: "gonderildi", ts: a.saat.t }))) });
  a.durum.sonuc = { status: "sent", externalLink: "https://tiktok.com/@m/1" };
  a.saat.t += 15 * DK;
  await a.zaman();
  assert.equal(a.isler().filter((i) => i.durum === "yayinda").length, 6);
  await a.zaman();
  assert.equal(a.isler().filter((i) => i.durum === "yayinda").length, 8);
  assert.equal(a.depo.has("sosyal_yoklama"), false);
  await a.zaman();
  assert.ok(a.depo.has("sosyal_yoklama"));
});

test("ek YouTube kanalına video bilgisiyle doğrudan yüklenir, işlenince kapağı ve ilk yorumu takılır", async (t) => {
  const a = await kanalli(t, { youtube: { isleniyor: true } });
  await a.birak("is1", { kapak: Buffer.from("JPG").toString("base64") });
  assert.equal(a.yt.alinan.toString(), "abcdef");
  const [{ snippet, status }] = a.yt.istekler;
  assert.deepEqual([snippet.title, snippet.tags, snippet.categoryId], ["Fener is1", ["deniz"], "24"]);
  assert.match(snippet.description, /^Işık söndü\.\n\nBu video yapay zekâ ile üretildi\./);
  assert.deepEqual(status, { selfDeclaredMadeForKids: false, containsSyntheticMedia: true, privacyStatus: "public" });
  a.saat.t += 15 * DK;
  await a.zaman();
  assert.equal(a.yt.kapak, undefined, "kapak, video işlenmeden takılmaz");
  a.yt.isleniyor = false;
  a.saat.t += 15 * DK;
  await a.zaman();
  assert.deepEqual([a.yt.kapak, a.yt.yorum.videoId, a.yt.yorum.topLevelComment.snippet.textOriginal], ["JPG", "yeni1", "Sence?"]);
  assert.ok(dugmeler(a.son()).some((d) => d.url === "https://www.youtube.com/shorts/yeni1"));
  assert.equal(a.kayit.buffer.length, 0);
});

test("yarıda kesilen ya da yanıtı kaybolan YouTube yüklemesi kaldığı yerden sürer, video iki kez çıkmaz", async (t) => {
  for (const kusur of ["yaridaKes", "yanitKaybolur"]) {
    const a = await kanalli(t, { youtube: { [kusur]: true } });
    await a.birak();
    assert.equal(a.isler()[0].durum, "planli");
    a.saat.t += 15 * DK;
    await a.zaman();
    assert.deepEqual([a.isler()[0].durum, a.isler()[0].gonderi, a.yt.istekler.length, a.yt.alinan.toString()], ["gonderildi", "yeni1", 1, "abcdef"], kusur);
    t.mock.restoreAll();
  }
  const a = await kanalli(t, { youtube: { yaridaKes: true } });
  await a.birak();
  a.yt.oturumOldu = true;
  a.saat.t += 15 * DK;
  await a.zaman();
  assert.deepEqual([a.isler()[0].gonderi, a.yt.alinan.toString()], ["yeni2", "abcdef"], "ölen oturumun yerine yenisi açılır");
});

test("planlı video ek kanala gizli yüklenir, saatinde YouTube açar", async (t) => {
  const a = await kanalli(t, { hesap: { plan: { gunler: [0, 1, 2, 3, 4, 5, 6], saatler: [18] } }, simdi: Date.parse("2026-12-28T14:20:00Z") });
  await a.birak();
  assert.equal(a.yt.istekler.length, 0);
  a.saat.t = Date.parse("2026-12-28T14:45:00Z");
  await a.zaman();
  assert.deepEqual([a.yt.istekler[0].status.privacyStatus, a.yt.istekler[0].status.publishAt], ["private", "2026-12-28T15:00:00.000Z"]);
  a.saat.t += 14 * DK;
  await a.zaman();
  assert.equal(a.isler()[0].durum, "gonderildi");
  a.saat.t += 16 * DK;
  await a.zaman();
  assert.equal(a.isler()[0].durum, "yayinda");
});

test("ek kanalın izni kapanınca haber gelir, asıl kanal ve öteki hesaplar etkilenmez", async (t) => {
  const a = await kanalli(t, { youtube: { izin: false } });
  await a.birak();
  const uyari = a.kayit.tg.filter((m) => m.text).find((m) => /yüklenemedi/.test(m.text));
  assert.match(uyari.text, /izni kapanmış, yeniden bağlanmalı/);
  assert.ok(veri(uyari).includes("+/sosyal bagla youtube"));
  await a.zaman();
  assert.match(a.son().text, /Yükleme alamayan hesap var: .*İkinci &amp; Kanal/);
  await a.dokun("/sosyal hesap h1");
  assert.ok(veri(a.son()).includes("/sosyal bagla youtube"));
  await a.dokun("/sosyal kaldir h1 evet");
  assert.deepEqual(a.json("sosyal_hesap").hesaplar, []);
});

test("Google'ın geçici hatası ek kanalı koparmaz; kopuk işaretlenen kanal izni sağlamsa kendiliğinden döner", async (t) => {
  const a = await kanalli(t);
  a.yt.jetonHatasi = () => Response.json({ error: "invalid_request" }, { status: 400 });
  await a.zaman();
  assert.ok(!a.json("sosyal_hesap").hesaplar[0].kopuk && !a.kayit.tg.some((m) => /Yükleme alamayan/.test(m.text)));
  a.yt.jetonHatasi = null;
  a.yt.izin = false;
  assert.match(await saatler(a, 24), /Yükleme alamayan hesap var/);
  a.yt.izin = true;
  assert.match(await saatler(a), /kendiliğinden düzeldi/);
  assert.equal(a.json("sosyal_hesap").hesaplar[0].kopuk, false);
});

test("süreli ek kanal izni kapanmadan haber verilir ve kalıcı yapma yolu yazar", async (t) => {
  const a = await kanalli(t, { hesap: { biter: Date.parse("2026-12-31T10:30:00Z") } });
  assert.doesNotMatch(await saatler(a, 24), /KAPANMAK ÜZERE/);
  assert.match(await saatler(a, 22), /KAPANMAK ÜZERE[^]*Uygulamayı yayınla/);
  assert.ok(dugmeler(a.son()).some((d) => d.url === "https://console.cloud.google.com/auth/audience"));
});

test("sonuçlar hesap hesap toplanır, en çok izlenen başta, sayı videonun kartında da görünür", async (t) => {
  const gizli = await sifrele({ TELEGRAM_BOT_TOKEN: "T" }, "ek-izin");
  const a = await bagli(t, { kv: { yt_upload_mode: "auto" } });
  await a.dokun("/sosyal sonuc");
  assert.match(a.son().text, /henüz video yok/);
  const kayit = a.json("sosyal_hesap");
  kayit.hesaplar.push({ id: "h4", platform: "youtube", kanal: "UC2", ad: "İkinci", acik: true, plan: null, gizli });
  a.depo.set("sosyal_hesap", { v: JSON.stringify(kayit) });
  await a.birak();
  a.durum.sonuc = { status: "sent", externalLink: "https://tiktok.com/@m/1" };
  a.saat.t += 15 * DK;
  await a.zaman();
  a.durum.olcum = { g1: [{ type: "views", value: 1234 }, { type: "reactions", value: 56 }, { type: "comments", value: 7 }] };
  a.saat.t += 26 * 60 * DK;
  await a.zaman(); // günlük yoklama sayıları da yeniler
  assert.deepEqual(a.json("sosyal_olcum").isler, { "is1.h1": { izlenme: 1234, begeni: 56, yorum: 7 }, "is1.h4": { izlenme: 9500, begeni: 80, yorum: 4 } });
  a.durum.olcum = { g1: [{ type: "views", value: 2000 }] };
  await a.dokun("/sosyal sonuc");
  assert.match(a.son().text, /1 video • 👁 1\.234 • ❤️ 56 • 💬 7/, "bir saat içinde yeniden sorulmaz");
  assert.match(a.son().text, /mert\.video\n {5}1 video, sayılar yarın gelir/);
  assert.match(a.son().text, /<b>1\.<\/b> Fener is1\n.*İkinci • 👁 9\.500\n<b>2\.<\/b> Fener is1\n.*TikTok/);
  a.durum.gecerli = false;
  a.saat.t += 2 * 60 * DK;
  await a.dokun("/sosyal sonuc");
  assert.match(a.son().text, /👁 1\.234/, "okunamayan hesabın eski sayısı kalır");
  await a.dokun("/sosyal video is1");
  assert.match(a.son().text, /✅ yayında • 👁 9\.500/);
});

test("bağlı hesapta patlayan ya da bini geçen video bir kez haber verilir, haberler kapalıysa gelmez; gece mesaj gitmez", async (t) => {
  const kur_ = async (kv = {}) => {
    const a = await bagli(t, { kanallar: KANALLAR().slice(0, 1), kv: { yt_upload_mode: "auto", ...kv } });
    const isler = Array.from({ length: 7 }, (_, n) => ({ id: `v${n}.h1`, v: `v${n}`, h: "h1", durum: "yayinda", gonderi: `g${n}`, link: "https://tiktok.com/1", ts: a.saat.t, bitti: a.saat.t - 5 * 24 * 60 * DK }));
    a.depo.set("sosyal_is", { v: JSON.stringify(isler) });
    a.kayit.gonderiler.push(...isler.map((i) => ({ id: i.gonderi, status: "sent", text: "", createdAt: new Date(i.bitti).toISOString(), girdi: { channelId: "kt" } })));
    const izlenme = (...d) => (a.durum.olcum = Object.fromEntries(d.map((value, n) => [`g${n}`, [{ type: "views", value }]])));
    const haberler = () => a.kayit.tg.filter((m) => /PATLIYOR|İZLENMEYİ GEÇTİ/.test(m.text || ""));
    izlenme(200, 210, 190, 205, 1500, 220, 900);
    await a.zaman();
    assert.equal(haberler().length, 0, "ilk ölçümde eski sayılar haber olmaz");
    return { a, izlenme, haberler };
  };
  const { a, izlenme, haberler } = await kur_();
  izlenme(210, 215, 195, 900, 1600, 225, 1100);
  a.saat.t = Date.parse("2026-12-28T22:00:00Z"); // İstanbul'da gece 01:00
  await a.zaman();
  assert.equal(haberler().length, 0);
  a.saat.t = Date.parse("2026-12-29T07:15:00Z");
  await a.zaman();
  assert.equal(haberler().length, 2);
  assert.match(haberler()[0].text, /VİDEON PATLIYOR[^]*TikTok • Mert &lt;Video&gt;[^]*Son bir günde <b>695<\/b> izlenme aldı/);
  assert.match(haberler()[1].text, /1\.000 İZLENMEYİ GEÇTİ/);
  assert.ok(veri(haberler()[0]).includes("+/karne haber kapat"));
  a.saat.t += 24 * 60 * DK;
  await a.zaman();
  assert.equal(haberler().length, 2, "aynı haber yinelenmez");
  t.mock.restoreAll();
  const b = await kur_({ karne_kapali: "1" });
  b.izlenme(210, 215, 195, 900, 1600, 225, 1100);
  b.a.saat.t += 24 * 60 * DK;
  await b.a.zaman();
  assert.equal(b.haberler().length, 0);
});

test("karnede bağlı hesapların sayıları da var; hesap yokken ne gerektiği tek satırda yazar", async (t) => {
  const youtube = { anaVideo: "0" };
  const bos = kur({ youtube });
  saatli(t, bos);
  await bos.dokun("/karne");
  assert.match(bos.son().text, /TikTok ve Instagram bağlı değil\. Bağlarsan/);
  bos.depo.set("sosyal_hesap", { v: JSON.stringify({ baglantilar: [] }) }); // hesap listesi olmayan kayıt karneyi kapatmaz
  await bos.dokun("/karne");
  assert.match(bos.son().text, /TikTok ve Instagram bağlı değil\. Bağlarsan/);
  await bos.dokun("/sosyal sonuc");
  assert.match(bos.son().text, /Henüz bağlı hesap yok\. Sosyal Medya'dan bağlayınca/);
  t.mock.restoreAll();
  const a = await bagli(t, { youtube, kv: { yt_upload_mode: "auto" } });
  const is = (n, gunOnce) => ({ id: `v${n}.h1`, v: `v${n}`, h: "h1", durum: "yayinda", gonderi: `g${n}`, ts: 1, bitti: a.saat.t - gunOnce * 24 * 60 * DK });
  a.depo.set("sosyal_is", { v: JSON.stringify([isPaketle({ ...is(2, 20), son: a.saat.t }), is(1, 2)]) });
  a.depo.set("sosyal_olcum", { v: JSON.stringify({ ts: a.saat.t, isler: { "v1.h1": { izlenme: 1200, begeni: 30, yorum: 2 }, "v2.h1": { izlenme: 800, begeni: 10, yorum: 1 } } }) });
  await a.dokun("/karne");
  assert.match(a.son().text, /son 7 günde[^]*TikTok • Mert &lt;Video&gt;\n {5}1 video • 👁 1\.200 • ❤️ 30 • 💬 2\n📸 Instagram • mert\.video\n {5}yeni video yok/);
  assert.ok(!/botun zaten|Kanal &amp; Co\n/.test(a.son().text), "ana kanal ikinci kez yazılmaz");
  await a.dokun("/karne 30");
  assert.match(a.son().text, /2 video • 👁 2\.000/);
});

test("Mert'in attığı video yazısıyla kart olur, düğmeye basınca ana kanal dahil her yere gider, yapay zekâ beyanı ona kalır", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "auto" } });
  await a.video({}, "Tatil  günü\nDenizde bir sabah. #deniz\n#tatil #deniz");
  assert.match(a.son().text, /Videon hazır\. Düğmeye basmadan hiçbir yerde yayınlanmaz/);
  assert.match(a.son().text, /ana kanalın\n {5}⚪ paylaşılmadı/);
  assert.deepEqual([a.isler().length, a.kayit.gonderiler.length, a.yt.istekler.length], [0, 0, 0]);
  await a.dokun("/sosyal paylas m55");
  assert.deepEqual(a.kayit.gonderiler.map((g) => g.girdi.channelId), ["kt", "ki"]);
  const [tt] = a.kayit.gonderiler.map((g) => g.girdi);
  assert.deepEqual([tt.text, tt.metadata.tiktok.isAiGenerated, tt.aiAssisted], ["Tatil günü\n\nDenizde bir sabah.\n\n#deniz #tatil", false, false]);
  const [{ snippet, status }] = a.yt.istekler;
  assert.deepEqual([snippet.title, snippet.tags, status.containsSyntheticMedia, status.privacyStatus], ["Tatil günü", ["deniz", "tatil"], false, "public"]);
  assert.ok(!/yapay/i.test(snippet.description));
  a.saat.t += 15 * DK;
  await a.zaman();
  assert.equal(a.isler().find((i) => i.h === "ana").durum, "yayinda");
  await a.dokun("/sosyal sonuc");
});

test("bağlı hesap yokken Mert'in videosu ana kanala gider: düşen yükleme zamanlayıcıyla yeniden denenir, yayınlanınca kart söyler", async (t) => {
  const a = kur({ youtube: { yaridaKes: true } });
  saatli(t, a);
  await a.video({}, "Tatil");
  await a.dokun("/sosyal paylas m55");
  assert.deepEqual(a.isler().map((i) => [i.h, i.durum]), [["ana", "planli"]]);
  for (let n = 0; n < 3; n++) {
    a.saat.t += 15 * DK;
    await a.zaman();
  }
  assert.deepEqual([a.isler()[0].durum, a.yt.istekler.length, a.yt.alinan.toString()], ["yayinda", 1, "abcdef"]);
  assert.match(a.son().text, /ana kanalın\n {5}✅ yayında/);
});

test("paylaşım yazısı istemine yapıştırılan anahtar videonun başlığı olmaz", async (t) => {
  const a = kur();
  saatli(t, a);
  await a.video({}, "Tatil");
  await a.dokun("+/sosyal yazi m55");
  await a.yaz(ANAHTAR, a.son().text);
  assert.equal(a.json("sosyal_hesap").hesaplar.length, 3);
  assert.equal(a.json("paylas:m55:meta").baslik, "Tatil");
});

test("botun gönderdiği video geri iletilirse yapay zekâ beyanı açık gelir, yazısı altındaki kopyalanır yazıdır; başka videoda kart hatırlatır", async (t) => {
  const a = await bagli(t);
  await a.video({}, "Tatil");
  assert.match(a.son().text, /Yapay zekâ ile üretildiyse aşağıdan "evet" yap/);
  const yazi = "Fener 🌊\n\nIşık söndü.\n\n#deniz #yapayzeka", bas = "📥 Fener 🌊\nVideonun dosyası.\n\n";
  const iletilen = { forward_origin: { type: "user", sender_user: { id: 1, is_bot: true } }, caption_entities: [{ type: "bold", offset: 3, length: 8 }, { type: "code", offset: bas.length, length: yazi.length }] };
  await a.video({}, `${bas}${yazi}\n\nElle paylaşırken seçeneği aç.`, "video", iletilen);
  assert.ok(!/üretildiyse/.test(a.son().text) && dugmeler(a.son()).some((d) => /Yapay Zekâ: evet/.test(d.text)));
  await a.dokun("/sosyal paylas m55 h1");
  const { girdi } = a.kayit.gonderiler[0];
  assert.deepEqual([girdi.text, girdi.metadata.tiktok.isAiGenerated], ["Fener 🌊\n\nIşık söndü.\n\n#deniz #yapayzeka", true]);
  await a.video({ file_size: 40 * 1024 * 1024 }, "", "video", iletilen);
  assert.match(a.son().text, /kopyası 30 gün bende durur/);
  assert.ok(veri(a.son()).includes("/sosyal videolar"));
});

test("yazısız video başlığı istenmeden paylaşılmaz; yazı ve yapay zekâ beyanı sonradan değişir", async (t) => {
  const a = await bagli(t);
  await a.video();
  const istem = a.son();
  assert.ok(istem.reply_markup.force_reply && istem.text.startsWith("✏️ Paylaşım yazısı • #m55"));
  await a.dokun("/sosyal video m55");
  assert.match(a.son().text, /Paylaşmadan önce başlığını/);
  assert.ok(!veri(a.son()).some((d) => d.startsWith("/sosyal paylas")));
  await a.yaz("#etiket", istem.text);
  assert.match(a.son().text, /İlk satıra bir başlık yaz/);
  await a.yaz("a".repeat(96), istem.text);
  assert.match(a.son().text, /96 harf/);
  await a.yaz("Yeni <başlık>\naçıklama #bir", istem.text);
  assert.ok(veri(a.son()).includes("/sosyal paylas m55 h1"));
  await a.dokun("/sosyal yapay m55");
  assert.ok(dugmeler(a.son()).some((d) => /Yapay Zekâ: evet/.test(d.text)));
  await a.dokun("/sosyal paylas m55 h1");
  assert.deepEqual([a.kayit.gonderiler.length, a.kayit.gonderiler[0].girdi.metadata.tiktok.isAiGenerated], [1, true]);
  assert.match(a.kayit.gonderiler[0].girdi.text, /^Yeni <başlık>\n\naçıklama\n\n#bir #yapayzeka$/);
  await a.birak();
  await a.dokun("+/sosyal yazi is1");
  assert.match(a.son().text, /<code>Fener is1\nIşık söndü\.\n#deniz<\/code>/, "üretilen videonun yazısı da düzenlenir");
});

test("botun alamayacağı büyük video ve GIF", async (t) => {
  const a = await bagli(t);
  await a.video({ file_size: 40 * 1024 * 1024 });
  assert.match(a.son().text, /Video 40 MB.*en çok 20 MB/);
  await a.video({}, "", "animation");
  assert.equal(a.json("paylas:m55:meta"), null);
});

test("bütün düğmeler çalışan ekrana gider", async (t) => {
  const gorulen = new Set(["/sosyal"]);
  for (const komut of gorulen) {
    const a = await bagli(t, { kv: { yt_upload_mode: "manuel", uretim_gecmis: gecmis("onay") } });
    await a.dokun("/sosyal plan h1 1");
    await a.birak();
    a.kayit.tg.length = 0;
    await a.dokun(komut);
    assert.ok(a.son() || a.kayit.tg.some((m) => m.metod === "sendVideo"), komut);
    for (const m of a.kayit.tg) {
      assert.ok(!/^Hata:/.test(m.text || ""), `${komut}: ${m.text}`);
      for (const v of veri(m)) if (/^\+?\/sosyal/.test(v)) gorulen.add(v);
    }
  }
  for (const k of ["/sosyal bagla youtube", "/sosyal kaldir b1 evet", "/sosyal video is1", "/sosyal gun h1 0", "/sosyal saat h1 21", "/sosyal dil h1 en", "/sosyal dil h1 tr", "/sosyal paylas is1"]) assert.ok(gorulen.has(k), k);
});

test("her platformun gönderisi kendi sınırına uyar", () => {
  const meta = { baslik: "A <b> B", aciklama: "uzun söz ".repeat(900), etiketler: ["a", "b", "c", "d", "e", "f"], dikey: true, sure: 200, gercekci: true };
  for (const [p, sinir] of [["tiktok", 2200], ["instagram", 2200], ["threads", 500], ["twitter", 280], ["youtube", 5000]]) {
    const g = gonderi(p, meta);
    assert.ok(g.text.length <= sinir, `${p}: ${g.text.length}`);
    assert.equal(g.text.match(/#/g).length, 5);
  }
  const yt = gonderi("youtube", { ...meta, aciklama: "Kısa söz." });
  assert.deepEqual([yt.metadata.youtube.title, yt.metadata.youtube.type, yt.metadata.youtube.categoryId], ["A b B", "regularVideo", "24"]);
  assert.equal(yt.text, "Kısa söz.\n\nBu video yapay zekâ ile üretildi.\n\n#a #b #c #d #yapayzeka");
  assert.equal(gonderi("youtube", { ...meta, sure: 30 }).metadata.youtube.type, "short");
});

// ───────── Platforma göre yazı (sosyal_yazi.js) ─────────
const YAZI = {
  tiktok: { yazi: "Fener sönünce denizde kim yol gösterir? Kısa bir deniz hikâyesi.", etiketler: ["Fener", "#deniz", "fyp", "keşfet", "deniz feneri", "gemi"] },
  instagram: { yazi: "Fırtına çıktı ve ışık söndü. Bekçinin tek bir gecesi var. Sen olsan ne yapardın?", etiketler: ["fener", "deniz", "bekçi", "gece"] },
};
const kaynakli = { baslik: "Fener Sönünce", aciklama: "Işık söndü, bekçi fırtınada tek başına kaldı." };

test("TikTok ve Instagram kendi kısa yazısını alır, YouTube'unki değişmez; video başına tek istek gider, Workers AI kullanılmaz", async (t) => {
  const a = await bagli(t, { groq: YAZI, kv: { yt_upload_mode: "auto" } });
  await a.birak("is1", kaynakli);
  const [tt, ig] = a.kayit.gonderiler.map((g) => g.text);
  assert.equal(tt, "Fener sönünce denizde kim yol gösterir? Kısa bir deniz hikâyesi.\n\n#fener #deniz #denizfeneri #gemi #yapayzeka");
  assert.equal(ig, "Fırtına çıktı ve ışık söndü. Bekçinin tek bir gecesi var. Sen olsan ne yapardın?\n\n#fener #deniz #bekçi #gece #yapayzeka");
  assert.equal(a.kayit.groq.length, 1);
  assert.match(a.kayit.groq[0], /Title: Fener Sönünce\nDescription: Işık söndü[^]*everyday Turkish/);
  assert.match(a.son().text, /kendi kısa yazısı gider/);
  const meta = a.json("paylas:is1:meta");
  assert.match(gonderi("youtube", meta).text, /^Işık söndü, bekçi fırtınada/);
  await a.dokun("+/sosyal yazi is1");
  assert.match(a.son().text, /TikTok<\/b>'a giden:\nFener sönünce denizde[^]*Instagram<\/b>'a giden:[^]*her yere seninki gider/);
  await a.yaz("Benim başlığım\nBenim açıklamam #kendi", a.son().text);
  assert.match(gonderi("tiktok", a.json("paylas:is1:meta")).text, /^Benim başlığım\n\nBenim açıklamam\n\n#kendi #yapayzeka$/, "Mert'in yazısı her yerde geçer");
  await a.birak("is1", kaynakli);
  assert.equal(a.json("paylas:is1:meta").baslik, "Benim başlığım", "pod aynı dosyayı yeniden bırakınca Mert'in yazısı silinmez");
  assert.equal(a.kayit.groq.length, 1);
});

test("model yazamazsa ya da uydurursa ortak yazı gider ve yeniden sorulmaz; Mert'in kendi videosuna dokunulmaz", async (t) => {
  for (const [groq, istek] of [[() => null, 3], [{ ...YAZI, tiktok: { ...YAZI.tiktok, yazi: "Gerçek bir olay: 1987 yılında Fener söndü ve kimse kurtulamadı." } }, 3]]) {
    const a = await bagli(t, { groq, kv: { yt_upload_mode: "auto" } });
    await a.birak("is1", kaynakli);
    assert.ok(a.kayit.gonderiler.every((g) => g.text.startsWith("Fener Sönünce\n\nIşık söndü")), a.kayit.gonderiler[0].text);
    assert.equal(a.kayit.groq.length, istek, "her model bir kez denenir");
    assert.deepEqual(a.json("paylas:is1:meta").yazilar, {});
    t.mock.restoreAll();
  }
  const a = await bagli(t, { groq: YAZI });
  await a.video({}, "Kendi başlığım\nAçıklama");
  await a.dokun("/sosyal paylas m55 h1");
  assert.match(a.kayit.gonderiler[0].text, /^Kendi başlığım/);
  assert.equal(a.kayit.groq.length, 0);
});

test("yanıtı kaybolan gönderi, yazıldığı yazıyla aranır: arada yeni yazı üretilmez", async (t) => {
  const a = await bagli(t, { groq: YAZI, kanallar: KANALLAR().slice(0, 1), buffer: { yanitKaybolur: true }, kv: { yt_upload_mode: "auto" } });
  await a.birak("is1", kaynakli);
  a.saat.t += 15 * DK;
  await a.zaman();
  assert.equal(a.kayit.gonderiler.length, 1);
  assert.equal(a.kayit.groq.filter((x) => x.includes("one caption for TikTok")).length, 1);
  assert.equal(a.isler()[0].durum, "gonderildi");
});

test("yazıya kaynakta olmayan sayı, ad ve iddia giremez", () => {
  const kaynak = "Kaan'ın Son Işığı\nFırtınada 3 gemi yolunu arar.";
  for (const iyi of ["Kaan feneri yakabilecek mi? 3 gemi yolda.", "Bu gece Kaan'ı kimse duymuyor. Işık sönüyor."]) assert.ok(!uydurmaMi(iyi, kaynak), iyi);
  for (const kotu of ["Bu fırtınada Ahmet geri döner mi?", "Fırtınada 30 gemi kayboldu.", "Yaşanmış bir gece.", "Gerçek bir hikâye anlatıyoruz.", "Rekor kıran video.", "Based on a true story."]) assert.ok(uydurmaMi(kotu, kaynak), kotu);
});

test("videonun bilgisi değişince ömrü uzamaz: dosyası silinen video paylaşılabilir görünmez", async (t) => {
  const a = await bagli(t);
  await a.birak();
  a.saat.t += 20 * 24 * 60 * DK;
  const put = t.mock.method(a.env.CHAT_MEMORY, "put");
  await a.dokun("/sosyal yapay is1");
  const [, , ayar] = put.mock.calls.map((c) => c.arguments).find(([k]) => k === "paylas:is1:meta");
  assert.equal(ayar.expirationTtl, 10 * 86400);
});

// ───────── Yeni hesabı eski videolarla doldurma (sosyal_dolgu.js) ─────────
const GUN = 24 * 60 * DK;
/** Hesap bağlanmadan önce bitmiş videolar: üçü yayında, biri onayda, biri Mert'in kendi videosu. */
const arsivli = async (t, { adet = 3, ...ayar } = {}) => {
  const kayit = (n, durum = "yayinda") => ({ id: `e${n}`, videoId: `yt${n}`, durum, baslik: `Eski ${n}`, ts: 1 });
  const a = kur({ kanallar: KANALLAR().slice(0, 1), ...ayar, kv: { yt_upload_mode: "auto", uretim_gecmis: [...Array.from({ length: adet }, (_, i) => kayit(i + 1)), kayit(9, "onay"), kayit(8)], ...ayar.kv } });
  saatli(t, a);
  for (let n = 1; n <= adet; n++) { await a.birak(`e${n}`, { youtube: `yt${n}` }); a.saat.t += 60 * DK; }
  await a.birak("e9", { youtube: "yt9" });
  await a.birak("e8", { youtube: "yt8", kendi: true });
  await a.yaz("/sosyal");
  await a.dokun("+/sosyal anahtar");
  await a.yaz(ANAHTAR, a.son().text);
  return a;
};
const gun_ = async (a, n = 1) => { for (let i = 0; i < n * 24; i++) { a.saat.t += 60 * DK; if (a.durum.sonuc === undefined) a.durum.sonuc = { status: "sent" }; await a.zaman(); } };
const gidenler = (a) => a.kayit.gonderiler.map((g) => g.text.match(/Fener (\w+)/)[1]);

test("yeni hesap düğmeyle eski videolarla dolar: ilki hemen, sonra günde bir, eskisi önce; onaysız ve kendi videosu gitmez, bitince söylenir", async (t) => {
  const a = await arsivli(t);
  assert.match(a.son().text, /✅ Bağlandı:.*\n⏪ Eski videolarını da yüklemek için/);
  assert.equal(a.kayit.gonderiler.length, 0, "düğmeye basılmadan eski video gitmez");
  await gun_(a);
  assert.equal(a.kayit.gonderiler.length, 0);
  await a.dokun("/sosyal hesap h1");
  assert.match(a.son().text, /gitmemiş 3 eski video/);
  a.kayit.tg.length = 0;
  await a.dokun("/sosyal doldur h1 1");
  assert.match(a.kayit.tg.find((m) => m.text).text, /Başladı[^]*günde bir tane yükleniyor\. Kalan: 2\./);
  assert.deepEqual(gidenler(a), ["e1"]);
  await a.dokun("/sosyal doldur h1 1");
  assert.deepEqual(gidenler(a), ["e1"], "ikinci dokunuş ikinci video yollamaz");
  await gun_(a);
  assert.deepEqual(gidenler(a), ["e1", "e2"]);
  await gun_(a);
  assert.deepEqual(gidenler(a), ["e1", "e2", "e3"]);
  const an = a.kayit.gonderiler.slice(1).map((g) => new Date(g.createdAt).getUTCHours() + 3);
  assert.ok(an.every((s) => s === 11 || s === 12), "öğlen gider, akşam çıkan yeni videoyla çakışmaz");
  await gun_(a);
  assert.ok(a.kayit.tg.some((m) => /yüklenecek eski video kalmadı/.test(m.text || "")));
  assert.equal(a.json("sosyal_hesap").hesaplar[0].doldur, undefined);
  await gun_(a, 2);
  assert.equal(a.kayit.gonderiler.length, 3);
});

test("eski videolar durdurulur: sıradaki gitmez, yeniden başlatınca kaldığı yerden sürer; bağlantı kaldırılıp yeniden kurulsa da video iki kez gitmez", async (t) => {
  const a = await arsivli(t);
  await a.dokun("/sosyal doldur h1 1");
  a.durum.sonuc = { status: "sent" };
  for (let i = 0; i < 12 && !a.isler().some((x) => x.durum === "planli"); i++) { a.saat.t += 60 * DK; await a.zaman(); }
  assert.match((await a.dokun("/sosyal hesap h1"), a.son().text), /sıradaki (Bugün|Yarın) 12:00/);
  await a.dokun("/sosyal doldur h1 0");
  assert.match(a.son().text, /durduruldu/);
  await gun_(a, 2);
  assert.deepEqual(gidenler(a), ["e1"]);
  await a.dokun("/sosyal kaldir b1 evet");
  await a.dokun("+/sosyal anahtar");
  await a.yaz(ANAHTAR, a.son().text);
  assert.equal(a.json("sosyal_hesap").hesaplar[0].id, "h1");
  await a.dokun("/sosyal doldur h1 1");
  await gun_(a, 3);
  assert.deepEqual(gidenler(a), ["e1", "e2", "e3"]);
});

test("eski video gönderilirken yanıt kaybolursa ikinci kez kurulmaz; anahtar ölünce sıradaki video beklemede kalır", async (t) => {
  const a = await arsivli(t);
  a.durum.yanitKaybolur = true;
  await a.dokun("/sosyal doldur h1 1");
  a.durum.sonuc = { status: "sent" };
  for (let i = 0; i < 4; i++) { a.saat.t += 15 * DK; await a.zaman(); }
  assert.deepEqual(gidenler(a), ["e1"]);
  assert.equal(a.isler()[0].durum, "yayinda");
  a.durum.gecerli = false;
  await gun_(a, 4);
  assert.deepEqual(a.isler().map((i) => [i.v, i.durum]), [["e1", "yayinda"], ["e2", "hata"]], "her gün yeni bir hata açılmaz");
});

test("60 işten eskisi de hangi videonun hangi hesaba gittiğini ve gönderisini unutmaz; kopyanın ömrü geçince silinir", async (t) => {
  const a = await arsivli(t, { adet: 1 });
  const biten = Array.from({ length: 80 }, (_, i) => ({ id: `x${i}.h1`, v: `x${i}`, h: "h1", durum: "yayinda", ts: a.saat.t, bitti: a.saat.t, son: a.saat.t, link: "https://x", gonderi: `p${i}`, medya: "m" }));
  a.depo.set("sosyal_is", { v: JSON.stringify([{ ...biten[0], id: "e1.h1", v: "e1" }, ...biten]) });
  await a.birak("yeni", { youtube: "yt8" });
  const paket = a.isler().find((i) => typeof i === "string" && i.includes("|e1.h1|")), e1 = isPaketiAc(paket);
  assert.deepEqual([e1.durum, e1.gonderi, e1.link, e1.medya], ["yayinda", "p0", "https://x", undefined], "30 günlük sonuçlar gönderiden okunur");
  const tuhaf = { son: 5, id: "a-b.h12", v: "a-b", h: "h12", durum: "iptal", ts: 3, dolu: true, suskun: true, gonderi: "g", link: "https://x/?a=1|2" };
  assert.deepEqual(JSON.parse(JSON.stringify(isPaketiAc(isPaketle(tuhaf)))), tuhaf);
  await a.dokun("/sosyal doldur h1 1");
  assert.match(a.kayit.tg.filter((m) => m.text).at(-1).text, /başka eski video yok/);
  assert.deepEqual(gidenler(a), ["yeni"]);
  a.kayit.gonderiler.push(...biten.map((i) => ({ id: i.gonderi, status: "sent", text: "", createdAt: new Date(a.saat.t).toISOString(), girdi: { channelId: "kt" } })));
  a.durum.olcum = Object.fromEntries(biten.map((i) => [i.gonderi, [{ type: "views", value: 10 }]]));
  await a.dokun("/sosyal sonuc");
  assert.match(a.son().text, /81 video • 👁 810 /, "altmıştan eskisinin izlenmesi de toplamdadır");
  await a.dokun("/sosyal video e1");
  assert.ok(dugmeler(a.son()).some((d) => d.url === "https://x"), "eski videonun kartında bağlantısı durur");
  const once = a.kayit.gonderiler.length;
  await a.dokun("/sosyal paylas e1");
  assert.equal(a.kayit.gonderiler.length, once, "elle basılsa da ikinci kez gitmez");
  a.saat.t += 32 * GUN;
  await a.birak("yeni2", { youtube: "yt8" });
  assert.ok(!JSON.stringify(a.isler()).includes("e1.h1"));
});

// ───────── Günde altı video ─────────
test("günde altı video iki hesaba da eksiksiz gider, ağır davranan platformda bile Buffer'ın aylık istek hakkı aşılmaz", async (t) => {
  const a = await bagli(t, { simdi: Date.parse("2027-01-04T00:00:00Z"), kv: { yt_upload_mode: "auto" }, kanallar: KANALLAR().slice(0, 2), buffer: { isleniyor: true } });
  const GUNLER = 3, istek = () => a.kayit.buffer.length - a.kayit.yukleme.length, basta = istek();
  const cikis = [9, 12, 15, 18, 21, 23].map((s) => (s - 3) * 60 + 20); // İstanbul saati, video 20 dakikada biter
  for (let dk = 0; dk < GUNLER * 24 * 60; dk += 5) {
    a.saat.t += 5 * DK;
    a.durum.isleniyor = cikis.includes(dk % 1440); // kopya yüklenirken değil, sonraki turda hazır
    if (a.durum.isleniyor) await a.birak(`g${dk}`);
    for (const g of a.kayit.gonderiler) if (Date.now() - Date.parse(g.createdAt) >= 40 * DK) Object.assign(g, { status: "sent", externalLink: "https://x.com/1" });
    if (dk % 15 === 0) await a.zaman();
  }
  assert.equal(a.kayit.gonderiler.length, GUNLER * 6 * 2);
  assert.ok(a.isler().every((i) => i.durum === "yayinda"), JSON.stringify(a.isler().filter((i) => i.durum !== "yayinda")));
  const aylik = (istek() - basta) / GUNLER * 30;
  assert.ok(aylik <= 2000, `iki hesabın hakkı ayda 2.000, harcanan ${aylik}`);
});

test("Buffer'ın istek hakkı dolunca hiçbir video düşmez: bir kez haber verilir, yenilenince kendiliğinden gider", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "auto" }, kanallar: KANALLAR().slice(0, 2) });
  a.durum.yogun = 30 * 3600;
  for (const id of ["v1", "v2"]) await a.birak(id);
  const haber = () => a.kayit.tg.filter((m) => /İSTEK HAKKI DOLDU/.test(m.text || ""));
  for (let i = 0; i < 29; i++) { a.saat.t += 60 * DK; await a.zaman(); }
  assert.equal(haber().length, 1);
  assert.match(haber()[0].text, /kendiliğinden gider: <b>Yarın 19:00<\/b>\nHiçbir video düşmedi/);
  assert.deepEqual(a.isler().map((i) => [i.durum, i.deneme, i.kota]), Array(4).fill(["planli", 0, undefined]));
  a.durum.yogun = false;
  a.saat.t += 2 * 60 * DK;
  await a.zaman();
  assert.equal(a.kayit.gonderiler.length, 4);
});

test("Buffer'ın bir türlü işleyemediği dosya sonsuza dek sorulmaz: yeniden yüklenir, yine olmazsa haber verilir", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "auto" }, kanallar: KANALLAR().slice(0, 1), buffer: { isleniyor: true } });
  const basta = a.kayit.buffer.length;
  await a.birak();
  for (let i = 0; i < 24 * 4; i++) { a.saat.t += 15 * DK; await a.zaman(); }
  const [is] = a.isler();
  assert.deepEqual([is.durum, is.hata, a.kayit.yukleme.length], ["hata", "Buffer videoyu iki saatte işleyemedi", 5]);
  assert.ok(a.kayit.buffer.length - basta < 40, `${a.kayit.buffer.length - basta} istek`);
});

test("seçtiği saatler yetmeyen hesabın sırası alanı doldurmaz: yeni video ona girmez, öteki hesaba gider, nedeni yazar", async (t) => {
  for (const mod of ["auto", "manuel"]) {
    const a = await bagli(t, { kv: { yt_upload_mode: mod, uretim_gecmis: [1, 2, 3, 4, 5].map((n) => ({ id: `s${n}`, videoId: `yt${n}`, durum: "onay", ts: 1 })) }, kanallar: KANALLAR().slice(0, 2) });
    await a.dokun("/sosyal plan h1 1");
    assert.deepEqual(a.json("sosyal_hesap").hesaplar[0].plan.saatler, [9, 12, 15, 18, 21, 23], "altı videoya altı saat");
    for (const s of [9, 12, 15, 21, 23]) await a.dokun(`/sosyal saat h1 ${s}`);
    for (let n = 1; n <= 5; n++) {
      await a.birak(`s${n}`, { youtube: `yt${n}` });
      a.depo.get(`paylas:s${n}:0`).metadata.boyut = 50 * 1048576; // gerçek bir kopyanın boyu
      a.depo.set("uretim_gecmis", { v: JSON.stringify(a.json("uretim_gecmis").map((k) => (k.videoId === `yt${n}` ? { ...k, durum: "yayinda" } : k))) });
      a.saat.t += 20 * DK;
      await a.zaman();
    }
    const h1 = a.isler().filter((i) => i.h === "h1").map((i) => `${i.v} ${i.durum}`);
    assert.deepEqual(h1, ["s1 planli", "s2 planli", "s3 planli", "s4 iptal", "s5 iptal"], mod);
    assert.equal(a.kayit.gonderiler.filter((g) => g.girdi.channelId === "ki").length, 5, "plansız hesap hepsini alır");
    await a.dokun("/sosyal video s5");
    assert.match(a.son().text, /TikTok • Mert &lt;Video&gt;\n {5}⚪ hesabın sırası dolu, bu video girmedi/);
    await a.dokun("/sosyal hesap h1");
    assert.match(a.son().text, /Sırada 3 video var, sonuncusu: Çarşamba[^\n]*18:00\n⚠️ Seçtiğin saatler yetmiyor: sıra dolduğu için son 7 günde 2 video/);
    await a.dokun("/sosyal paylas s5 h1");
    assert.deepEqual(a.kayit.gonderiler.filter((g) => g.girdi.channelId === "kt").length, 1, "elle yine gider");
    t.mock.restoreAll();
  }
});

test("ek kanalda ellinin üstündeki videoların sayıları da okunur; kapağı takılamayan video kartta yazar", async (t) => {
  const istenen = [];
  t.mock.method(globalThis, "fetch", async (url) => {
    const idler = new URL(url).searchParams.get("id").split(",");
    istenen.push(idler.length);
    return Response.json({ items: idler.map((id) => ({ id, statistics: { viewCount: "3" } })) });
  });
  const sonuc = await kanalOlcumleri("tok", Array.from({ length: 120 }, (_, n) => `v${n}`));
  assert.deepEqual([istenen, Object.keys(sonuc).length, sonuc.v0.views], [[50, 50, 20], 120, 3]);
  t.mock.restoreAll();
  const a = await kanalli(t, { youtube: { kapakHatasi: true } });
  await a.birak("is1", { kapak: Buffer.from("JPG").toString("base64") });
  a.saat.t += 15 * DK;
  await a.zaman();
  assert.match(a.son().text, /✅ yayında • kapak eklenemedi/);
});

// ───────── Öteki dillerde sesli sürüm (dil.js) ─────────
const EN = { baslik: "The Light Went Out", aciklama: "One keeper, one storm.", etiketler: ["sea"], ilk_yorum: "What would you do?", dil: "en", asil: "is1" };

test("dili İngilizce olan hesaba videonun yalnız İngilizcesi, ötekilere yalnız Türkçesi gider", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "auto" } });
  await a.dokun("/sosyal hesap h1");
  assert.ok(veri(a.son()).includes("/sosyal dil h1 en") && !/İngilizce anlatılan/.test(a.son().text));
  await a.dokun("/sosyal dil h1 en");
  assert.match(a.son().text, /🗣 İngilizce[\s\S]*İngilizce anlatılan[\s\S]*tahminen 4 dk fazla çalışır \(yaklaşık \$0\.04\)/);
  await a.birak("is1");
  assert.deepEqual(a.kayit.gonderiler.map((g) => g.girdi.channelId), ["ki"]);
  await a.birak("is1-en", EN);
  assert.deepEqual(a.kayit.gonderiler.map((g) => g.girdi.channelId), ["ki", "kt"]);
  assert.equal(a.kayit.gonderiler[1].girdi.text, "The Light Went Out\n\nOne keeper, one storm.\n\n#sea #aigenerated");
  assert.match(a.son().text, /The Light Went Out[\s\S]*🇬🇧 İngilizce sürüm[\s\S]*TikTok/);
  assert.ok(!/Instagram/.test(a.son().text));
  await a.dokun("/sosyal videolar");
  assert.match(a.son().text, /🇬🇧 The Light Went Out/);
  await a.dokun("/sosyal paylas is1 h1");
  assert.equal(a.kayit.gonderiler.length, 2, "Türkçe video İngilizce hesaba elle de gitmez");
  await a.dokun("/sosyal dil h1 tr");
  assert.ok(!/İngilizce anlatılan/.test(a.son().text) && a.json("sosyal_hesap").hesaplar[0].dil === undefined);
});

test("İngilizce sürüm Türkçesi YouTube'da yayınlanınca çıkar, hesabı kapandıysa hiçbir şey gelmez, dili değişen hesabın bekleyeni düşer", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "manuel", uretim_gecmis: gecmis("onay") } });
  await a.dokun("/sosyal dil h1 en");
  await a.birak("is1-en", EN);
  assert.deepEqual(a.isler().map((i) => [i.id, i.durum]), [["is1-en.h1", "bekler"]]);
  await a.birak("is1");
  await a.dokun("/sosyal dil h2 en"); // Türkçesi sıradayken
  a.depo.set("uretim_gecmis", { v: JSON.stringify(gecmis("yayinda")) });
  await a.zaman();
  assert.deepEqual(a.kayit.gonderiler.map((g) => [g.girdi.channelId, g.girdi.text.split("\n")[0]]), [["kt", EN.baslik]]);
  assert.equal(a.isler().find((i) => i.id === "is1.h2").durum, "iptal");
  await a.dokun("/sosyal ac h1 0");
  await a.dokun("/sosyal ac h2 0");
  a.kayit.tg.length = 0;
  await a.birak("is2-en", { ...EN, asil: "is2" });
  assert.deepEqual(a.kayit.tg, []);
});

test("ek YouTube kanalına İngilizce sürüm İngilizce bilgisiyle yüklenir", async (t) => {
  const a = await kanalli(t, { hesap: { dil: "en" } });
  await a.birak("is1");
  assert.equal(a.yt.istekler.length, 0);
  await a.birak("is1-en", EN);
  const [{ snippet }] = a.yt.istekler;
  assert.deepEqual([snippet.title, snippet.defaultLanguage, snippet.defaultAudioLanguage], [EN.baslik, "en", "en"]);
  assert.match(snippet.description, /^One keeper, one storm\.\n\nThis video was made with AI\.\n\n#sea #aigenerated$/);
});

test("İngilizce sürüme yer açılırken Türkçesinin kopyası silinmez", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "auto" } });
  const MB = 1048576, koy = (id, ts, boyut) => {
    a.depo.set(`paylas:${id}:0`, { v: "x", metadata: { boyut, ts } });
    a.depo.set(`paylas:${id}:meta`, { v: JSON.stringify({ baslik: id, boyut, ts }), metadata: { ts } });
  };
  koy("is1", 1, 90 * MB);
  koy("eski", 2, 60 * MB);
  assert.equal((await a.podIste("/paylas/is1-en", { boyut: 80 * MB, parca: 4, asil: "is1" })).kod, 200);
  assert.ok(a.depo.has("paylas:is1:meta") && !a.depo.has("paylas:eski:meta"));
});

test("pod İngilizce sürümü yalnız açık İngilizce hesap varken yapar; sonucu hesap ekranında yazar", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "auto", uret_kuyruk: [{ id: "k1", baslik: "x", ts: Date.now() }] } });
  assert.equal((await a.podIste("/kuyruk_api")).dil, undefined);
  await a.dokun("/sosyal dil h1 en");
  assert.equal((await a.podIste("/kuyruk_api")).dil, "en");
  await a.dokun("/sosyal ac h1 0");
  assert.equal((await a.podIste("/kuyruk_api")).dil, undefined);
  await a.dokun("/sosyal ac h1 1");
  assert.equal((await a.podIste("/kuyruk_api/dil", { sonuc: { baslik: "Fener", sn: 203 } }, "yanlis")).kod, 401);
  assert.equal((await a.podIste("/kuyruk_api/dil", { sonuc: { baslik: "Fener", sn: 203 } })).ok, true);
  await a.dokun("/sosyal hesap h1");
  assert.match(a.son().text, /son videoda 3 dk fazla çalıştı \(yaklaşık \$0\.03\)/);
  await a.podIste("/kuyruk_api/dil", { sonuc: { baslik: "Fener <1>", neden: "İngilizce anlatım görüntüye sığmadı (3.0 sn taştı)" } });
  assert.match(a.son().text, /İNGİLİZCE SÜRÜM YAPILAMADI[\s\S]*Fener &lt;1&gt;[\s\S]*Türkçesi etkilenmedi\. Neden: İngilizce anlatım/);
  await a.dokun("/sosyal hesap h1");
  assert.match(a.son().text, /"Fener &lt;1&gt;" İngilizceye çevrilemedi: İngilizce anlatım görüntüye sığmadı/);
});

test("çeviri satır satır, sahneye sığacak kadar kısa ve İngilizce harflerle gelir; bozuk yanıt kabul edilmez", async (t) => {
  const TR = { baslik: "Şahin Son Işığı Yaktı", aciklama: "Fener söndü.", etiketler: ["deniz"], ilk_yorum: "Sence?", kapak: "SON IŞIK", satirlar: ["Şahin fenere koştu.", "", "Işık söndü."], sahne_sn: 5 };
  const iyi = { satirlar: ["1. Şahin ran to the lighthouse — alone.", "The light went out."], baslik: "Şahin Lit the Last Light", aciklama: "The lighthouse went dark.", ilk_yorum: "What would you do?", kapak: "LAST LIGHT", etiketler: ["Sea", "light house", "sea", 5] };
  const sor = async (groq, govde = TR) => {
    const a = kur({ groq });
    saatli(t, a);
    const r = await a.podIste("/kuyruk_api/dil", govde);
    t.mock.restoreAll();
    return { ...r, istek: a.kayit.groq };
  };
  const { metin, istek } = await sor(iyi);
  assert.deepEqual(metin, { satirlar: ["Shahin ran to the lighthouse, alone.", "", "The light went out."], baslik: "Shahin Lit the Last Light", aciklama: iyi.aciklama, ilk_yorum: iyi.ilk_yorum, kapak: iyi.kapak, etiketler: ["sea", "lighthouse", "5"] });
  assert.match(istek[0], /1\. Şahin fenere koştu\.\n2\. Işık söndü\.[\s\S]*exactly 2 strings[\s\S]*at most 11 words/);
  assert.doesNotMatch(istek[0], /teaser/);
  assert.match((await sor(iyi, { ...TR, merak: true })).istek[0], /Line 2 is not part of the story[\s\S]*at most 6 words and never revealing the ending/, "başa konan sözün sırası söylenir");
  for (const dil of ["es", "de"]) assert.match((await sor(iyi, { ...TR, dil, merak: true })).istek[0], /Line 2 is not part of the story/, dil);
  assert.equal((await sor((n) => (n === 1 ? { ...iyi, satirlar: iyi.satirlar.slice(1) } : iyi))).metin.satirlar.length, 3, "ilk model satır atlarsa sıradaki yazar");
  for (const bozuk of [{ satirlar: ["Only one line."] }, { satirlar: ["He waited 30 years.", "Gone."] }, { satirlar: ["The keeper ran ".repeat(9), "The light went out ".repeat(5)] }, { kapak: "" }, { satirlar: ["Он побежал.", "Gone."] }]) {
    assert.deepEqual((({ ok, hata }) => [ok, hata])(await sor({ ...iyi, ...bozuk })), [false, "yapay zekâ sözleri çeviremedi"], JSON.stringify(bozuk).slice(0, 60));
  }
  for (const govde of [{}, { ...TR, satirlar: ["", ""] }, { ...TR, sahne_sn: 0 }]) assert.equal((await sor(iyi, govde)).hata, "metin eksik");
});

// ───────── Telegram kanalı ─────────
const KANAL_NO = -1001234567890;
/** Sahte kanal: `uye` botun oradaki durumu, `ret` sendVideo ve sendMessage'a kanaldan gelen yanıt. */
const telegramli = (a, k = {}) => {
  const kanal = { tip: "channel", ad: "Fener & Film", kullanici: "fenerfilm", uye: { status: "administrator", can_post_messages: true }, abone: 1520, giden: [], ...k };
  a.tgYanit = (metod, m) => {
    if (String(m.chat_id) !== String(kanal.no || KANAL_NO)) return undefined;
    if (kanal.sus) return new Response("bad gateway", { status: 502 });
    if (metod === "getChat") return kanal.uye ? { ok: true, result: { id: KANAL_NO, type: kanal.tip, title: kanal.ad, username: kanal.kullanici, permissions: kanal.izin } } : { ok: false, error_code: 400, description: "Bad Request: chat not found" };
    if (metod === "getChatMember") return kanal.uye ? { ok: true, result: kanal.uye } : { ok: false, error_code: 403, description: "Forbidden: bot is not a member of the channel chat" };
    if (metod === "getChatMemberCount") return { ok: true, result: kanal.abone };
    const ret = typeof kanal.ret === "function" ? kanal.ret(metod, m) : kanal.ret;
    if (ret) return ret;
    kanal.giden.push(m);
    return { ok: true, result: { message_id: 70 + kanal.giden.length, chat: { id: KANAL_NO, username: kanal.kullanici } } };
  };
  return kanal;
};
const kanalliBot = async (t, { kanal, hesap = {}, ...ayar } = {}) => {
  const a = kur({ ...ayar, kv: { yt_upload_mode: "auto", uretim_gecmis: gecmis("yayinda"), sosyal_hesap: { baglantilar: [], hesaplar: [{ id: "h1", platform: "telegram", kanal: String(KANAL_NO), ad: "Fener & Film", kullanici: "fenerfilm", link: "https://t.me/fenerfilm", uye: 1520, acik: true, plan: null, ...hesap }] }, ...ayar.kv } });
  saatli(t, a);
  return { a, kanal: telegramli(a, kanal) };
};
const kanalSec = (a, chat_id = KANAL_NO) => a.mesaj({ chat_shared: { request_id: 1, chat_id } });

test("Telegram kanalı tek dokunuşla bağlanır: düğme kanalı seçtirir, bot yönetici olur, olağan klavye geri gelir; aynı kanal iki kez eklenmez", async (t) => {
  const a = kur({ kv: { yt_upload_mode: "auto" } });
  saatli(t, a);
  telegramli(a);
  await a.dokun("/sosyal");
  assert.match(a.son().text, /📢 Telegram\n {5}⚪ bağlı değil/);
  await a.dokun("/sosyal bagla");
  assert.ok(veri(a.son()).includes("/sosyal bagla telegram"));
  await a.dokun("/sosyal bagla telegram");
  const [[kanal, grup], [vazgec]] = a.son().reply_markup.keyboard;
  assert.deepEqual([kanal, grup].map((d) => d.request_chat.chat_is_channel), [true, false]);
  for (const { request_chat: r } of [kanal, grup]) for (const [izin, var_] of Object.entries(r.bot_administrator_rights)) assert.ok(!var_ || r.user_administrator_rights[izin], `kişinin izni botunkini kapsar: ${izin}`);
  assert.deepEqual([kanal.request_chat.bot_administrator_rights.can_post_messages, kanal.request_chat.bot_administrator_rights.can_promote_members], [true, false], "bot yalnız gereken izni ister");
  await kanalSec(a);
  assert.ok(a.kayit.tg.some((m) => m.reply_markup?.is_persistent), "olağan alt klavye geri konur");
  assert.match(a.son().text, /✅ Bağlandı[\s\S]*📢 Telegram • Fener &amp; Film[\s\S]*1\.520 abone/);
  await kanalSec(a);
  assert.deepEqual(a.json("sosyal_hesap").hesaplar.map((h) => [h.id, h.platform, h.kanal, h.acik]), [["h1", "telegram", String(KANAL_NO), true]]);
  await a.dokun("/hesaplar");
  assert.match(a.son().text, /Bağlı hesapların \(2\)[\s\S]*<a href="https:\/\/t\.me\/fenerfilm">📢 Telegram • Fener &amp; Film<\/a>/);
  await a.dokun("/sosyal bagla telegram");
  await a.yaz(vazgec.text);
  assert.match(a.son().text, /kanal bağlanmadı/);
  assert.ok(a.son().reply_markup.is_persistent);
  await a.dokun("/sosyal kaldir h1 evet");
  await a.dokun("/sosyal bagla telegram");
  await a.mesaj({ text: "Yeni film", forward_origin: { type: "channel", chat: { id: KANAL_NO, title: "x" }, message_id: 3 } });
  assert.equal(a.json("sosyal_hesap").hesaplar.length, 1, "kanaldan iletilen mesaj da bağlar");
});

test("bot kanalda değilse ya da izni yoksa neden ve çare yazar; Telegram susarsa kayıt bozulmaz; büyüyen grubun yeni kimliği alınır", async (t) => {
  const a = kur();
  saatli(t, a);
  const kanal = telegramli(a, { uye: null });
  await kanalSec(a);
  assert.match(a.son().text, /KANAL BAĞLANMADI<\/b>\nNeden: bot orada değil[\s\S]*Yönetici Ekle/);
  assert.equal(a.json("sosyal_hesap"), null);
  kanal.uye = { status: "administrator", can_post_messages: false };
  await a.dokun(veri(a.son())[0]);
  assert.match(a.son().text, /paylaşma izni yok/);
  kanal.sus = true;
  await a.dokun(veri(a.son())[0]);
  assert.match(a.son().text, /Telegram yanıt vermedi/);
  Object.assign(kanal, { sus: false, tip: "supergroup", kullanici: undefined, uye: { status: "member" }, izin: { can_send_videos: true } });
  const sahte = a.tgYanit;
  a.tgYanit = (metod, m) => (m.chat_id === "-55" ? { ok: false, error_code: 400, description: "Bad Request: group chat was upgraded to a supergroup chat", parameters: { migrate_to_chat_id: KANAL_NO } } : sahte(metod, m));
  await kanalSec(a, -55);
  assert.match(a.son().text, /1\.520 üye/);
  assert.deepEqual(a.json("sosyal_hesap").hesaplar.map((h) => [h.kanal, h.grup]), [[String(KANAL_NO), true]]);
});

test("grupta ve kanalda yazılanlar komut değildir: bot orada Mert'e bile yanıt vermez", async (t) => {
  const a = kur();
  saatli(t, a);
  for (const from of [{ id: 42 }, { id: 7 }]) await a.mesaj({ text: "/bakiye", from, chat: { id: -100555, type: "supergroup" } });
  assert.equal(a.kayit.tg.length, 0);
  await a.mesaj({ text: "/bakiye", from: { id: 7 }, chat: { id: 7, type: "private" } });
  assert.match(a.son().text, /Bu bot key'le açılır/);
});

test("herkese açılan video kanala dosyası, kapağı, yazısı ve YouTube düğmesiyle bir kez gider; sohbetteki bilgi sızmaz", async (t) => {
  const { a, kanal } = await kanalliBot(t);
  await a.birak("is1", { baslik: "Fener & <Deniz>" });
  assert.equal(kanal.giden.length, 1);
  const [m] = kanal.giden;
  assert.deepEqual([m.metod, m.caption, m.parse_mode, m.supports_streaming, m.width], ["sendVideo", "<b>Fener &amp; &lt;Deniz&gt;</b>\n\nIşık söndü.\n\n#deniz #yapayzeka", "HTML", "true", "1080"]);
  assert.equal(await m.video.text(), "abcdef");
  assert.match(m.cover, /\/paylas\/is1\/\d+\/\w+\/kapak\.jpg$/);
  assert.deepEqual(JSON.parse(m.reply_markup).inline_keyboard, [[{ text: "▶️ YouTube'da İzle", url: `https://www.youtube.com/shorts/${VID}` }]]);
  assert.deepEqual(a.isler().map((i) => [i.durum, i.link]), [["yayinda", "https://t.me/fenerfilm/71"]]);
  assert.ok(dugmeler(a.son()).some((d) => d.url === "https://t.me/fenerfilm/71"));
  await a.birak();
  await a.zaman();
  await a.dokun("/sosyal paylas is1");
  assert.equal(kanal.giden.length, 1, "aynı video ikinci kez gitmez");
  await a.dokun("/sosyal sonuc");
  assert.match(a.son().text, /Fener &amp; Film\n {5}1 video paylaşıldı • 👥 1\.520 abone/);
});

test("gizli, onay bekleyen ya da silinen video kanala gitmez; açılınca gider, Mert isterse bağlantısız hemen gider", async (t) => {
  const { a, kanal } = await kanalliBot(t, { kv: { uretim_gecmis: gecmis("gizli") } });
  await a.birak();
  assert.match(a.son().text, /YouTube'da yayınlanınca gider/);
  await a.zaman();
  assert.equal(kanal.giden.length, 0);
  a.depo.set("uretim_gecmis", { v: JSON.stringify(gecmis("yayinda")) });
  await a.zaman();
  assert.equal(kanal.giden.length, 1);
  a.depo.set("uretim_gecmis", { v: JSON.stringify(gecmis("onay")) });
  await a.birak("is2");
  await a.dokun("/sosyal paylas is2 h1");
  assert.equal(kanal.giden.length, 2);
  assert.equal(kanal.giden[1].reply_markup, undefined, "açılmamış videonun bağlantısı verilmez");
  await a.birak("is3");
  a.depo.set("uretim_gecmis", { v: JSON.stringify(gecmis("silindi")) });
  await a.zaman();
  assert.deepEqual([kanal.giden.length, a.isler().find((i) => i.v === "is3").durum], [2, "iptal"]);
});

test("İngilizce kanala yalnız İngilizce sürüm gider, Türkçe videonun bağlantısı verilmez", async (t) => {
  const { a, kanal } = await kanalliBot(t, { hesap: { dil: "en" } });
  await a.birak("is1");
  await a.birak("is1-en", { dil: "en", asil: "is1", baslik: "The Lamp" });
  assert.deepEqual(kanal.giden.map((m) => [m.caption.split("\n")[0], m.reply_markup]), [["<b>The Lamp</b>", undefined]]);
});

test("kanalın kendi günü ve saati: video sırasını bekler; beklerken gizlenirse gitmez, yeniden açılınca gider", async (t) => {
  const { a, kanal } = await kanalliBot(t, { hesap: { plan: { gunler: [1], saatler: [18] } } });
  await a.birak();
  assert.equal(new Date(a.isler()[0].ts).toISOString(), "2026-12-28T15:00:00.000Z");
  a.saat.t = Date.parse("2026-12-28T14:45:00Z");
  await a.zaman();
  assert.equal(kanal.giden.length, 0, "saatinden önce gitmez");
  a.depo.set("uretim_gecmis", { v: JSON.stringify(gecmis("gizli")) });
  a.saat.t = Date.parse("2026-12-28T15:00:00Z");
  await a.zaman();
  assert.deepEqual([kanal.giden.length, a.isler()[0].durum], [0, "bekler"]);
  a.depo.set("uretim_gecmis", { v: JSON.stringify(gecmis("yayinda")) });
  await a.zaman(); // yeni sırası bir hafta sonrası
  assert.equal(new Date(a.isler()[0].ts).toISOString(), "2027-01-04T15:00:00.000Z");
  a.saat.t = Date.parse("2027-01-04T15:00:00Z");
  await a.zaman();
  assert.equal(kanal.giden.length, 1);
});

test("yanıtı kaybolan gönderi yinelenmez, Mert bakıp karar verir; yarıda kopan yükleme kendiliğinden yeniden gider", async (t) => {
  const { a, kanal } = await kanalliBot(t, { kanal: { ret: () => new Response("bad gateway", { status: 502 }) } });
  await a.birak();
  const denendi = () => a.kayit.tg.filter((m) => m.metod === "sendVideo").length;
  assert.equal(denendi(), 1);
  assert.match(a.isler()[0].hata, /gitmiş olabilir/);
  kanal.ret = null;
  for (let i = 0; i < 3; i++) {
    a.saat.t += 60 * DK;
    await a.zaman();
  }
  await a.dokun("/sosyal paylas is1");
  assert.equal(denendi(), 1, "gitmiş olabilecek video kendiliğinden ikinci kez gitmez");
  await a.dokun("/sosyal dene is1");
  assert.deepEqual([kanal.giden.length, a.isler()[0].durum], [1, "yayinda"]);

  const asil = globalThis.fetch;
  let kopacak = 1;
  globalThis.fetch = (url, init) => (String(url).endsWith("/sendVideo") && kopacak-- > 0 ? Promise.reject(new Error("fetch failed")) : asil(url, init));
  a.depo.set("uretim_gecmis", { v: JSON.stringify(gecmis("yayinda")) });
  await a.birak("is2");
  assert.match(a.isler()[1].hata, /bağlantı koptu/);
  a.saat.t += 15 * DK;
  await a.zaman();
  assert.deepEqual([kanal.giden.length, a.isler()[1].durum], [2, "yayinda"]);
});

test("bot kanaldan çıkarılınca neden yazılır, iş takılmaz; yeniden bağlanınca düşen video gider", async (t) => {
  const { a, kanal } = await kanalliBot(t, { kanal: { ret: { ok: false, error_code: 403, description: "Forbidden: bot was kicked from the channel chat" } } });
  await a.birak();
  const uyari = a.kayit.tg.find((m) => /video yüklenemedi/.test(m.text || ""));
  assert.match(uyari.text, /çıkarılmış ya da izni alınmış/);
  assert.ok(veri(uyari).includes("+/sosyal bagla telegram"));
  await a.dokun("/sosyal hesap h1");
  assert.match(a.son().text, /⚠️ bot orada paylaşamıyor/);
  await a.birak("is2");
  assert.equal(a.isler().length, 1, "yazılamayan kanala yeni iş açılmaz");
  const asil = globalThis.fetch;
  globalThis.fetch = async (url, init) => (String(url).endsWith("/sendVideo") ? Response.json({ ok: false, error_code: 403, description: "Forbidden" }) : asil(url, init));
  await a.dokun("/sosyal dene is1");
  assert.equal(a.isler()[0].durum, "hata", "dosyanın sonunu beklemeden gelen ret de tanınır");
  globalThis.fetch = asil;
  kanal.ret = null;
  await kanalSec(a);
  await a.zaman();
  assert.deepEqual([kanal.giden.length, a.isler()[0].durum], [1, "yayinda"]);
});

test("günlük yoklama: çıkarılan bot video beklemeden haber verir, elle geri eklenince kendiliğinden sürer", async (t) => {
  const { a, kanal } = await kanalliBot(t);
  const uye = kanal.uye;
  kanal.uye = null;
  await a.zaman();
  assert.match(a.son().text, /Yükleme alamayan hesap var: 📢 Telegram • Fener &amp; Film/);
  Object.assign(kanal, { uye, ad: "Yeni Ad" });
  a.saat.t += 24 * 60 * DK;
  await a.zaman();
  assert.deepEqual(a.json("sosyal_hesap").hesaplar.map((h) => [h.ad, h.kopuk]), [["Yeni Ad", false]]);
});

test("Telegram kapağı almazsa video kapaksız gider; 50 MB'tan büyük video YouTube önizlemesiyle gider, bağlantısı yoksa söylenir", async (t) => {
  const { a, kanal } = await kanalliBot(t, { kanal: { ret: (_, m) => m.cover && { ok: false, error_code: 400, description: "Bad Request: failed to get HTTP URL content" } } });
  await a.birak();
  assert.deepEqual([kanal.giden.length, kanal.giden[0].cover], [1, undefined]);
  const buyut = (id) => a.depo.set(`paylas:${id}:meta`, { ...a.depo.get(`paylas:${id}:meta`), v: JSON.stringify({ ...a.json(`paylas:${id}:meta`), boyut: 60 * 1024 * 1024 }) });
  a.depo.set("uretim_gecmis", { v: JSON.stringify(gecmis("onay")) });
  for (const id of ["is2", "is3"]) {
    await a.birak(id);
    buyut(id);
  }
  await a.dokun("/sosyal paylas is2");
  assert.match(a.isler().find((i) => i.v === "is2").hata, /50 MB'tan büyük/);
  a.depo.set("uretim_gecmis", { v: JSON.stringify(gecmis("yayinda")) });
  await a.zaman();
  const m = kanal.giden[1];
  assert.deepEqual([m.metod, m.link_preview_options.url, m.link_preview_options.show_above_text], ["sendMessage", `https://www.youtube.com/shorts/${VID}`, true]);
  assert.match(m.text, /^<b>Fener is3<\/b>/);
  assert.equal(a.isler().find((i) => i.v === "is3").durum, "yayinda");
});

test("Kalite Kapısı'nda duran video YouTube'da açılana kadar hiçbir hesaba gitmez; gün planı olan hesap da bekler", async (t) => {
  for (const [kv, ek] of [
    [{ yt_upload_mode: "auto", uretim_gecmis: [{ ...gecmis("onay")[0], kapi: true }] }, {}],
    [{ yt_upload_mode: "auto", uretim_gecmis: gecmis("onay") }, { kapi: true }], // pod kapıyı açık okudu, bitiş haberi sonra yazıldı
    [{ yt_upload_mode: "auto", kalite_kapisi: "ac" }, {}], // haber daha ulaşmadı
    [{ yt_upload_mode: "takvim", uretim_gecmis: [{ ...gecmis("onay")[0], kapi: true }] }, {}],
  ]) {
    const a = await bagli(t, { kv });
    if (kv.yt_upload_mode === "takvim") await a.dokun("/sosyal plan h1 1");
    await a.birak("is1", ek);
    await a.zaman();
    assert.equal(a.kayit.gonderiler.length, 0, JSON.stringify([kv, ek]));
    assert.ok(a.isler().every((i) => i.durum === "bekler"));
    a.depo.set("uretim_gecmis", { v: JSON.stringify([{ ...gecmis("yayinda")[0], kapi: true }]) });
    await a.zaman();
    assert.ok(a.isler().every((i) => i.durum !== "bekler"), "yayınlanınca hepsi yola çıkar");
  }
  const kusursuz = await bagli(t, { kv: { yt_upload_mode: "auto", kalite_kapisi: "ac", uretim_gecmis: gecmis("yayinda") } });
  await kusursuz.birak();
  assert.equal(kusursuz.kayit.gonderiler.length, 2);
  const yuklenemedi = await bagli(t, { kv: { yt_upload_mode: "auto", kalite_kapisi: "ac" } });
  await yuklenemedi.birak("is1", { youtube: "" }); // kusursuz video, YouTube almasa da öteki hesaplara gider
  assert.equal(yuklenemedi.kayit.gonderiler.length, 2);
});

const ES = { baslik: "La Luz Se Apagó", aciklama: "Un farero, una tormenta.", etiketler: ["mar", "señal"], ilk_yorum: "¿Qué harías tú?", dil: "es", asil: "is1" };

test("hesap dört dilden birine ayarlanır, her dilin videosu yalnız kendi hesabına gider", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "auto", uret_kuyruk: [{ id: "k1", baslik: "x", ts: Date.now() }] } });
  await a.dokun("/sosyal dil h1 es");
  const dugmeler = a.son().reply_markup.inline_keyboard.flat().filter((d) => d.text.includes("🗣")).map((d) => d.text);
  assert.deepEqual(dugmeler, ["🗣 Türkçe", "🗣 İngilizce", "✅ 🗣 İspanyolca", "🗣 Almanca"]);
  assert.match(a.son().text, /🗣 İspanyolca[\s\S]*İspanyolca anlatılan/);
  assert.ok(!/sırayla yapılır/.test(a.son().text));
  let kuyruk = await a.podIste("/kuyruk_api");
  assert.deepEqual([kuyruk.dil, kuyruk.diller], [undefined, ["es"]], "yalnız İngilizceyi bilen pod İspanyolca istenince İngilizce yapmaz");
  await a.dokun("/sosyal dil h2 en");
  assert.match(a.son().text, /diller sırayla yapılır/);
  kuyruk = await a.podIste("/kuyruk_api");
  assert.deepEqual([kuyruk.dil, kuyruk.diller], ["en", ["en", "es"]]);
  await a.birak("is1");
  await a.birak("is1-es", ES);
  assert.deepEqual(a.kayit.gonderiler.map((g) => [g.girdi.channelId, g.girdi.text]), [["kt", "La Luz Se Apagó\n\nUn farero, una tormenta.\n\n#mar #señal #creadoconia"]]);
  assert.match(a.son().text, /🇪🇸 İspanyolca sürüm/);
  await a.birak("is1-en", EN);
  assert.deepEqual(a.kayit.gonderiler.map((g) => g.girdi.channelId), ["kt", "ki"]);
  await a.dokun("/sosyal videolar");
  assert.ok(a.son().text.includes("🇬🇧 The Light") && a.son().text.includes("🇪🇸 La Luz"));
  await a.dokun("/sosyal dil h2 xx");
  assert.equal(a.json("sosyal_hesap").hesaplar.find((h) => h.id === "h2").dil, undefined);
});

test("ek YouTube kanalına Almanca sürüm Almanca bilgisi ve beyanıyla yüklenir", async (t) => {
  const a = await kanalli(t, { hesap: { dil: "de" } });
  await a.birak("is1-de", { baslik: "Das Licht Ging Aus", aciklama: "Ein Wärter, ein Sturm.", etiketler: ["stürme"], ilk_yorum: "Und du?", dil: "de", asil: "is1", gercekci: false });
  const [{ snippet }] = a.yt.istekler;
  assert.deepEqual([snippet.title, snippet.defaultLanguage, snippet.defaultAudioLanguage], ["Das Licht Ging Aus", "de", "de"]);
  assert.match(snippet.description, /^Ein Wärter, ein Sturm\.\n\nDiese Animation wurde mit KI erstellt\.\n\n#stürme #kigeneriert$/);
});

test("her dilin sonucu ayrı yazılır; sürüm yapılırken pod boşta sayılmaz", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "auto" } });
  await a.dokun("/sosyal dil h1 de");
  await a.podIste("/kuyruk_api/dil", { dil: "de", satirlar: ["Işık söndü."], sahne_sn: 5, baslik: "Fener" });
  assert.equal(a.depo.get("dil_suruyor").v, "de");
  await a.podIste("/kuyruk_api/dil", { sonuc: { dil: "de", is: "is1", baslik: "Fener", neden: "işin süre sınırına az kalmıştı" } });
  assert.ok(!a.depo.has("dil_suruyor") && !a.depo.has("dil_son"));
  assert.match(a.son().text, /ALMANCA SÜRÜM YAPILAMADI[\s\S]*süre sınırına az kalmıştı/);
  assert.deepEqual(veri(a.son()), ["+/cizmeden is1 dil"]);
  await a.dokun("/sosyal hesap h1");
  assert.match(a.son().text, /"Fener" Almancaya çevrilemedi: işin süre/);
  await a.dokun("/sosyal dil h1 en");
  assert.ok(!/çevrilemedi/.test(a.son().text));
  assert.equal((await a.podIste("/kuyruk_api/dil", { dil: "xx", satirlar: ["a"], sahne_sn: 5 })).hata, "bu dil yok");
});

test("İspanyolca ve Almanca çeviride o dilin harfleri kalır, Türkçe harf kalmaz; başka dilde gelen yanıt kabul edilmez", async (t) => {
  const TR = { baslik: "Şahin Son Işığı Yaktı", aciklama: "Fener söndü.", etiketler: ["deniz"], ilk_yorum: "Sence?", kapak: "SON IŞIK", satirlar: ["Şahin fenere koştu.", "", "Işık söndü."], sahne_sn: 5 };
  const sor = async (dil, groq) => {
    const a = kur({ groq });
    saatli(t, a);
    const r = await a.podIste("/kuyruk_api/dil", { ...TR, dil });
    t.mock.restoreAll();
    return { ...r, istek: a.kayit.groq };
  };
  const es = { satirlar: ["Şahin corrió al faro… ¡solo, en la niebla!", "¿Quién apagó la señal?"], baslik: "La Última Señal de Çağrı", aciklama: "El faro se apagó.", ilk_yorum: "¿Qué harías tú?", kapak: "ÚLTIMA SEÑAL", etiketler: ["Señal", "faro viejo", "misterio"] };
  const e = await sor("es", es);
  assert.deepEqual(e.metin, { ...es, satirlar: ["Shahin corrió al faro… ¡solo, en la niebla!", "", "¿Quién apagó la señal?"], baslik: "La Última Señal de Chagri", etiketler: ["señal", "faroviejo", "misterio"] });
  assert.match(e.istek[0], /natural spoken Spanish[\s\S]*exactly 2 strings[\s\S]*Latin American Spanish/);
  const de = { satirlar: ["Şahin rannte zum großen Leuchtturm.", "Dann war das Licht für immer aus."], baslik: "Das Letzte Licht", aciklama: "Der Turm wurde dunkel.", ilk_yorum: "Was würdest du tun?", kapak: "LETZTES LICHT", etiketler: ["Türme", "Café"] };
  const d = await sor("de", de);
  assert.deepEqual([d.metin.satirlar[0], d.metin.satirlar[2], d.metin.etiketler], ["Schahin rannte zum großen Leuchtturm.", "Dann war das Licht für immer aus.", ["türme", "cafe"]]);
  for (const bozuk of [{ satirlar: TR.satirlar.filter(Boolean) }, { satirlar: ["He ran to the lighthouse.", "It went out."] }, { satirlar: ["Он побежал.", "Gone."] }, { satirlar: ["El faro 30.", "Se apagó."] }])
    assert.equal((await sor("es", { ...es, ...bozuk })).ok, false, JSON.stringify(bozuk));
});

test("platform yazısı İspanyolca sürümde İspanyolca istenir, Almancada ortak yazı gider", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "auto" }, groq: { tiktok: { yazi: "La luz del faro se apagó en plena tormenta.", etiketler: ["faro"] }, instagram: { yazi: "Un farero, una tormenta y la luz se apagó. ¿Qué harías tú en ese faro?", etiketler: ["faro"] } } });
  await a.dokun("/sosyal dil h1 es");
  await a.dokun("/sosyal dil h2 de");
  await a.birak("is1-es", { ...ES, aciklama: "Un farero, una tormenta. El faro se apagó." });
  assert.match(a.kayit.groq.at(-1), /everyday Spanish[^]*single Spanish words/);
  const sayi = a.kayit.groq.length;
  await a.birak("is1-de", { baslik: "Das Licht Ging Aus", aciklama: "Ein Wärter, ein Sturm.", etiketler: ["sturm"], ilk_yorum: "Und du?", dil: "de", asil: "is1" });
  assert.equal(a.kayit.groq.length, sayi);
  assert.deepEqual(a.kayit.gonderiler.map((g) => g.girdi.text.split("\n")[0]), ["La luz del faro se apagó en plena tormenta.", "Das Licht Ging Aus"]);
});

test("Telegram kanalındaki YouTube düğmesi videonun dilindedir", async () => {
  const giden = [];
  const o = { env: { TELEGRAM_BOT_TOKEN: "T" }, a: { tgCall: async (_, metod, veri) => (giden.push(veri), { ok: true, result: { message_id: 7, chat: { username: "k" } } }) } };
  for (const dil of [undefined, "en", "es", "de"]) assert.deepEqual(await kanalaKoy(o, { kanal: "-1001" }, "is1", { baslik: "Fener", boyut: 1e8, dil }, "https://youtu.be/x"), { link: "https://t.me/k/7" });
  assert.deepEqual(giden.map((m) => m.reply_markup.inline_keyboard[0][0].text), ["▶️ YouTube'da İzle", "▶️ Watch on YouTube", "▶️ Ver en YouTube", "▶️ Auf YouTube ansehen"]);
});

test("Kalite Kapısı'nda duran video Telegram kanalına da gitmez; Mert YouTube'da yayınlayınca gider", async (t) => {
  for (const mod of ["auto", "takvim", "manuel"]) {
    const { a, kanal } = await kanalliBot(t, { kv: { yt_upload_mode: mod, uretim_gecmis: [{ ...gecmis("onay")[0], kapi: true }] } });
    await a.birak("is1", { kapi: true });
    await a.zaman();
    assert.deepEqual([kanal.giden.length, a.isler()[0].durum], [0, "bekler"], mod);
    a.depo.set("uretim_gecmis", { v: JSON.stringify([{ ...gecmis("yayinda")[0], kapi: true }]) });
    await a.zaman();
    assert.deepEqual([kanal.giden.length, a.isler()[0].durum], [1, "yayinda"], mod);
  }
});

test("Buffer'a verilen video, bağlantı kaldırılıp yeniden kurulunca ikinci kez gönderilmez: durumu sorulur", async (t) => {
  for (const komut of ["/sosyal paylas is1", "/sosyal paylas is1 h1"]) {
    const a = await bagli(t, { kv: { yt_upload_mode: "auto" }, kanallar: KANALLAR().slice(0, 1) });
    await a.birak();
    assert.deepEqual([a.isler()[0].durum, a.kayit.gonderiler.length], ["gonderildi", 1]);
    await a.dokun("/sosyal kaldir b1 evet");
    a.saat.t += 15 * DK;
    await a.zaman();
    assert.equal(a.isler()[0].durum, "iptal", "kaldırılan hesabın işi sürmez, kopyası yer tutmaz");
    await a.dokun("+/sosyal anahtar");
    await a.yaz(ANAHTAR, a.son().text);
    assert.equal(a.json("sosyal_hesap").hesaplar[0].id, "h1");
    a.durum.sonuc = { status: "sent", externalLink: "https://tiktok.com/@m/1" };
    await a.dokun(komut);
    a.saat.t += 15 * DK;
    await a.zaman();
    assert.deepEqual([a.isler()[0].durum, a.kayit.gonderiler.length], ["yayinda", 1], komut);
    t.mock.restoreAll();
  }
});

test("ileri saat verilen ya da düzeltilen video YouTube'da açılmadan hiçbir hesaba gitmez, otomatik modda da", async (t) => {
  const ileri = Date.parse("2026-12-31T15:00:00Z");
  for (const [ad, kv, ek] of [
    ["saat verildi", { yt_upload_mode: "auto", uretim_gecmis: gecmis("onay"), "is_yedek:is1": { id: "is1", yayin_ani: ileri } }, {}],
    ["saat verildi, hesabın kendi günü var, takvim", { yt_upload_mode: "takvim", uretim_gecmis: gecmis("onay"), "is_yedek:is1": { id: "is1", yayin_ani: ileri } }, {}],
    ["düzeltilen video", { yt_upload_mode: "takvim", uretim_gecmis: [{ ...gecmis("onay")[0], takvim_disi: true }] }, {}],
    ["bitiş haberi daha ulaşmadı", { yt_upload_mode: "auto" }, { bekle: true }],
    ["gizlendikten sonra gelen yabancı sürüm", { yt_upload_mode: "auto", uretim_gecmis: gecmis("gizli") }, {}],
  ]) {
    const a = await bagli(t, { kv });
    if (kv.yt_upload_mode === "takvim") await a.dokun("/sosyal plan h1 1");
    await a.birak("is1", ek);
    await a.zaman();
    assert.equal(a.kayit.gonderiler.length, 0, ad);
    assert.ok(a.isler().every((i) => i.durum === "bekler"), ad);
    const yazim = t.mock.method(a.env.CHAT_MEMORY, "put");
    await a.zaman();
    assert.deepEqual(yazim.mock.calls.filter((c) => /^(sosyal_|paylas:)/.test(c.arguments[0])), [], `${ad}: beklerken kayıt yazılmaz`);
    a.depo.set("uretim_gecmis", { v: JSON.stringify(gecmis("yayinda")) });
    for (let i = 0; i < 4; i++) {
      await a.zaman();
      a.saat.t += 15 * DK;
    }
    assert.ok(a.isler().every((i) => i.durum !== "bekler"), `${ad}: açılınca yola çıkar`);
    if (kv.yt_upload_mode === "auto") assert.equal(a.kayit.gonderiler.length, 2, `${ad}: her hesaba bir kez`);
    t.mock.restoreAll();
  }
  const planli = await bagli(t, { kv: { yt_upload_mode: "takvim", uretim_gecmis: gecmis("onay") } });
  await planli.dokun("/sosyal plan h1 1");
  await planli.birak();
  assert.deepEqual(planli.isler().map((i) => i.durum).sort(), ["bekler", "planli"], "olağan videoda kendi günü olan hesap takvimi beklemez");
});

test("sırası gelmeden YouTube'da gizlenen ya da silinen video öteki hesaplara gitmez; Mert elle paylaşırsa gider", async (t) => {
  for (const [durum, beklenen] of [["gizli", "bekler"], ["silindi", "iptal"]]) {
    const a = await bagli(t, { kv: { yt_upload_mode: "auto", uretim_gecmis: gecmis("yayinda") }, kanallar: KANALLAR().slice(0, 1) });
    await a.dokun("/sosyal plan h1 1");
    await a.birak();
    const [{ ts }] = a.isler();
    assert.ok(ts > a.saat.t && a.isler()[0].durum === "planli");
    a.depo.set("uretim_gecmis", { v: JSON.stringify(gecmis(durum)) });
    a.saat.t = ts;
    await a.zaman();
    assert.deepEqual([a.kayit.gonderiler.length, a.kayit.yukleme.length, a.isler()[0].durum], [0, 0, beklenen], durum);
    if (durum === "gizli") {
      a.depo.set("uretim_gecmis", { v: JSON.stringify(gecmis("yayinda")) });
      await a.zaman();
      assert.equal(a.isler()[0].durum, "planli", "yeniden açılınca sırasına girer");
      a.saat.t = a.isler()[0].ts;
      await a.zaman();
    } else await a.dokun("/sosyal paylas is1");
    assert.equal(a.kayit.gonderiler.length, 1, "yeniden açılan da elle paylaşılan da gider");
    t.mock.restoreAll();
  }
});

test("YouTube'un almadığı video öteki hesapları bekletmez: saat verildiyse o saatte, verilmediyse hemen gider, nedeni kartta yazar", async (t) => {
  const ileri = Date.parse("2026-12-28T15:00:00Z");
  const a = await bagli(t, { kv: { yt_upload_mode: "auto", "is_yedek:is1": { id: "is1", yayin_ani: ileri } } });
  await a.birak("is1", { youtube: "", bekle: true });
  assert.deepEqual([a.kayit.gonderiler.length, a.isler().map((i) => [i.durum, i.ts])], [0, [["planli", ileri], ["planli", ileri]]]);
  assert.match(a.son().text, /YouTube bu videoyu almadı/);
  a.saat.t = ileri;
  await a.zaman();
  assert.equal(a.kayit.gonderiler.length, 2);
  await a.birak("is2", { youtube: "" });
  assert.equal(a.kayit.gonderiler.length, 4);
  t.mock.restoreAll();
  const onayli = await bagli(t, { kv: { yt_upload_mode: "manuel" } });
  await onayli.birak("is1", { youtube: "" });
  assert.equal(onayli.kayit.gonderiler.length, 0);
  assert.match(onayli.son().text, /Şimdi Paylaş dersen gider/);
  assert.doesNotMatch(onayli.son().text, /YouTube'da yayınlanınca/);
  t.mock.restoreAll();
  const { a: b, kanal } = await kanalliBot(t, {});
  await b.birak("is1", { youtube: "" });
  assert.deepEqual([kanal.giden.length, kanal.giden[0]?.reply_markup], [1, undefined], "Telegram kanalına da bağlantısız gider");
});

/** Ana kanaldaki videonun başlığı, açıklaması ve kapağı: YouTube'un sahte kaydı. */
const anaVideo = (a, snippet) => {
  const asil = globalThis.fetch, yt = { snippet: { categoryId: "24", ...snippet }, kapak: "" };
  globalThis.fetch = async (url, init = {}) => {
    if (init.headers?.Authorization === "Bearer tok" && /youtube\/v3\/videos\?/.test(url)) {
      if (init.method === "PUT") yt.snippet = JSON.parse(init.body).snippet;
      return Response.json({ id: VID, items: [{ id: VID, snippet: yt.snippet, statistics: {}, status: { privacyStatus: "private" } }] });
    }
    if (/thumbnails\/set/.test(url)) return (yt.kapak = Buffer.from(init.body).toString()), Response.json(yt.kapakRet ? { error: { message: "forbidden" } } : { items: [{}] });
    return asil(url, init);
  };
  return yt;
};
const YT = { title: "Fener is1", description: "Işık söndü.\n\nBu video yapay zekâ ile üretildi.\n\n#shorts #deniz #yapayzeka" };

test("YouTube'daki başlık ya da açıklama değişince sırada bekleyen paylaşım da yenisiyle gider; Mert'in kendi paylaşım yazısı kalır", async (t) => {
  const a = await bagli(t, { kv: { yt_upload_mode: "manuel", uretim_gecmis: gecmis("onay") } });
  anaVideo(a, YT);
  await a.birak("is1", { yazilar: { tiktok: { yazi: "eski kısa yazı", etiketler: [] } } });
  await a.birak("is1-en", { dil: "en", asil: "is1", baslik: "The Lamp" });
  await a.yaz("Son Işık", `✏️ Video başlığı • #${VID}\n`);
  assert.match(a.son().text, /Video başlığı değişti\..*Öteki hesaplara da yenisi gider/);
  await a.yaz("Fenerci son kez yaktı.\n\nBu video yapay zekâ ile üretildi.\n\n#shorts #deniz #yapayzeka", `✏️ Video açıklaması • #${VID}\n`);
  let m = a.json("paylas:is1:meta");
  assert.deepEqual([m.baslik, m.aciklama, m.yazilar], ["Son Işık", "Fenerci son kez yaktı.", undefined]);
  assert.equal(a.json("paylas:is1-en:meta").baslik, "The Lamp");
  await a.dokun("/sosyal paylas is1");
  assert.ok(a.kayit.gonderiler.length === 2 && a.kayit.gonderiler.every((g) => g.text.startsWith("Son Işık\n\nFenerci son kez yaktı.\n\n#deniz")), a.kayit.gonderiler[0].text);
  await a.yaz("Son Işık 2", `✏️ Video başlığı • #${VID}\n`);
  assert.doesNotMatch(a.son().text, /Öteki hesaplara/, "giden paylaşım değişmez");
  // Mert'in paylaşıma özel yazısı
  await a.yaz("Benim başlığım\nBenim açıklamam", "✏️ Paylaşım yazısı • #is1\n");
  await a.yaz("Üçüncü", `✏️ Video başlığı • #${VID}\n`);
  await a.yaz("Yeni açıklama", `✏️ Video açıklaması • #${VID}\n`);
  m = a.json("paylas:is1:meta");
  assert.deepEqual([m.baslik, m.aciklama, m.yazilar], ["Benim başlığım", "Benim açıklamam", {}]);
});

test("seçilen kapak öteki hesaplara da gider: resmi, TikTok ve Instagram'ın istediği anı; anı bilinmeyen eski kayıtta an değişmez", async (t) => {
  const JPG = ["bir", "iki", "uc"].map((x) => Buffer.from(x).toString("base64"));
  for (const [ek, ret, an] of [[{ kapak_anlar: [3.2, 7.5, 9] }, false, 7.5], [{ kapak_anlar: [3.2, 7.5, 9] }, true, 7.5], [{}, false, 3.2]]) {
    const a = await bagli(t, { kv: { yt_upload_mode: "manuel", uretim_gecmis: gecmis("onay"), [`yt_kapaklar:${VID}`]: ["", "Fener", ...JPG].join("|") } });
    const yt = anaVideo(a, YT);
    yt.kapakRet = ret; // YouTube kapağı almasa da seçim öteki hesaplarda geçerlidir
    await a.birak("is1", { kapak: JPG[0], kapak_an: 3.2, ...ek });
    await a.dokun(`+/kapak_sec ${VID} 2`);
    assert.deepEqual([yt.kapak, a.depo.get("paylas:is1:kapak").v.toString(), a.json("paylas:is1:meta").kapak_an], ["iki", "iki", an]);
    assert.match(a.son().text, ret ? /takılamadı: forbidden\nÖteki hesaplara yine de bu kapak gider/ : /Öteki hesaplara da yenisi gider/);
    await a.dokun("/sosyal paylas is1");
    assert.equal(a.kayit.gonderiler[0].girdi.assets[0].video.metadata.thumbnailOffset, an * 1000);
    t.mock.restoreAll();
  }
});
