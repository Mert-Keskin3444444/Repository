// Yönetim paneli testleri: gerçek Worker girişi, sahte Telegram/RunPod/YouTube. Telegram'ın reddedeceği ekran burada kırılır.
import "./ozelliksiz.mjs";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { VIDEO_AYAR } from "../video/telegram/ayar.js";
import { yuzde } from "../video/telegram/panel.js";
import { degistiren, runpodTaklit } from "./runpod_taklit.mjs";

const worker = (await import("../video/telegram/cloudflare_worker.js")).default;
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const VID = "abcdefghijk";
const bugun = () => new Date(Date.now() + 3 * 3600000).toISOString().slice(0, 10);
const istSaat = () => new Date(Date.now() + 3 * 3600000).getUTCHours();
const is = (id, ek = {}) => ({
  id, konu: `Konu ${id} <b>&`, tarz: "anime", baslik: `Başlık ${id} <3`, aciklama: "Açıklama", etiketler: ["a", "b"], ilk_yorum: "Yorum",
  sahne_promptlari: ["p1", "p2"], seslendirmeler: ["s1", "s2"], sure: 10, sahneler: 2, cozunurluk: "720p60", tts: "oto", yayin_turu: "short", ...ek,
});
const pod = { id: "canli9", name: "mert-engine-a40-auto", desiredStatus: "RUNNING", costPerHr: 0.44, machine: { gpuDisplayName: "A40" }, runtime: { uptimeInSeconds: 3600, gpus: [{ gpuUtilPercent: 90, memoryUtilPercent: 60 }] } };
const paket = {
  baslik: "Yeni Başlık Işıkla Gelir mi?", aciklama: "Sisli ormanda yürüyen küçük robot ışık saçan bir kapı bulur. Sizce ardında ne var?", hashtagler: ["orman", "robot", "gizem"], ilk_yorum: "Ne dersin?",
  karakter: "A small round brushed-copper robot with one glowing amber eye, a dented left shoulder and a frayed red wool scarf",
  dunya: "A misty pine forest with one round moss-covered stone door taller than a man, warm amber light and deep green shadows",
  kurgu: { amac: "a", engel: "b", donus: "c", final: "d" },
  sahneler: [1, 2].map((i) => ({ seslendirme: `Oysa bu ${i}. sahnede anlatıcının cümlesi hikâyeyi hiç durmadan bir sonrakine taşır.`, prompt: "It walks slowly through a foggy pine forest while warm lantern light rolls over wet leaves and drifting mist. ".repeat(3) })),
};

/** Telegram'ın HTML ve düğme kuralları; bozuk ekranda gerçek API 400 döner ve Mert hiçbir şey görmez. */
function gecerliMesaj(m) {
  if (m.parse_mode === "HTML") {
    const yigin = [];
    for (const [etiket, kapat, ad] of m.text.matchAll(/<(\/?)([a-z]+)[^>]*>/g)) {
      assert.ok(["b", "i", "code", "pre", "blockquote"].includes(ad) || /^<(\/a|a href="https:[^"\s]+")>$/.test(etiket), `izinsiz etiket ${etiket}: ${m.text}`);
      if (!kapat) yigin.push(ad);
      else assert.equal(yigin.pop(), ad, `kapanmayan etiket: ${m.text}`);
    }
    assert.deepEqual(yigin, [], m.text);
    assert.ok(!/<(?!\/?(a|b|i|code|pre|blockquote)\b)/.test(m.text) && !/&(?!amp;|lt;|gt;)/.test(m.text), `kaçırılmamış karakter: ${m.text}`);
  }
  assert.ok(m.text.length > 0 && m.text.length <= 4096);
  assert.ok(!/undefined|NaN|null|\[object/.test(m.text), m.text);
  for (const satir of m.reply_markup?.inline_keyboard || []) {
    assert.ok(satir.length >= 1 && satir.length <= 8);
    for (const d of satir) {
      assert.ok(d.text && [d.callback_data, d.url, d.web_app?.url].filter(Boolean).length === 1, JSON.stringify(d));
      if (d.callback_data) assert.ok(Buffer.byteLength(d.callback_data) <= 64, d.callback_data);
      if (d.style) assert.ok(["primary", "success", "danger"].includes(d.style));
    }
  }
}

function kur({ kv = {}, pods = [], bakiye = 10, groq, runpodYok = false, ytYok = false, yorumlar = [] } = {}) {
  // Testler pazartesi 10'da da koşar: o saatte gelen karne sayılan mesajlara karışmasın.
  const store = new Map(Object.entries({ karne_gun: bugun(), gun_kapali: "1", plan_kapali: "1", yorum_kapali: "1", nobetci: { ts: Date.now() }, ...kv }).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const kayit = { tg: [], runpod: [], yt: [], yazma: 0 };
  const video = { id: VID, status: { privacyStatus: "private", embeddable: true }, statistics: { viewCount: "1200", likeCount: "60", commentCount: "4" }, snippet: { title: "Video <1>", description: "Eski & açıklama", categoryId: "24", tags: ["x", "y"], defaultLanguage: "tr", publishedAt: "2026-12-20T10:00:00Z" } };
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", YOUTUBE_CLIENT_ID: "a", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "c",
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => { kayit.yazma++; store.set(k, v); },
      delete: async (k) => void store.delete(k),
      list: async () => ({ keys: [], list_complete: true }),
    },
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    const govde = typeof init.body === "string" ? JSON.parse(init.body) : null;
    const j = (x) => Response.json(x);
    if (url.includes("api.telegram.org")) {
      const m = { metod: url.split("/").pop(), ...govde };
      kayit.tg.push(m);
      if (m.text) gecerliMesaj(m);
      return j({ ok: true, result: m.metod === "getWebhookInfo" ? { url: "https://w/" } : { message_id: 900 } });
    }
    if (url.includes("runpod.io")) {
      if (runpodYok) return runpodYok === "hata" ? Response.json({ errors: [{ message: "Rate limited" }], title: "Too Many Requests", status: 429 }, { status: 429 }) : new Response("bad gateway", { status: 502 });
      return runpodTaklit(url, init, kayit.runpod, { pods, bakiye, saatlik: 0.12 });
    }
    if (url.includes("groq.com/openai/v1/models")) return j({ data: [1, 2] });
    if (url.includes("groq.com")) { kayit.groq = govde; const c = groq?.(govde); return j({ choices: [{ message: { content: c ? JSON.stringify(c) : "bozuk{" } }] }); }
    if (url.includes("oauth2.googleapis")) return j(ytYok ? { error: "x" } : { access_token: "tok" });
    if (url.includes("googleapis.com/youtube")) {
      kayit.yt.push({ url, metod: init.method || "GET", govde });
      if (url.includes("commentThreads")) return j(init.method === "POST" ? { id: "y1" } : { items: yorumlar });
      if (url.includes("channels")) return j({ items: [{ id: "k", snippet: { title: "Kanal & Co" }, statistics: { subscriberCount: "110", viewCount: "5000", videoCount: "9" }, contentDetails: { relatedPlaylists: { uploads: "UU" } } }] });
      if (url.includes("playlistItems")) return j({ items: [{ contentDetails: { videoId: VID }, snippet: { resourceId: { videoId: VID } } }] });
      if (init.method === "PUT") { if (govde.status) Object.assign(video.status, govde.status); if (govde.snippet) video.snippet = { ...govde.snippet }; return j(structuredClone(video)); }
      return j({ items: [structuredClone(video)] });
    }
    if (url.includes("api.github.com")) return j(url.includes("/runs") ? { workflow_runs: [{ conclusion: "success", display_title: "son", updated_at: new Date().toISOString() }] } : []);
    if (url.includes("huggingface.co")) return j([]);
    throw new Error("beklenmeyen istek: " + url);
  };
  const gonder = async (u) => {
    let p;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(u) }), env, { waitUntil: (x) => (p = x) });
    await p;
  };
  return {
    env, store, kayit, video,
    dokun: (data) => gonder({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    yaz: (text, istem) => gonder({ message: { text, from: { id: 42 }, chat: { id: 42 }, ...(istem ? { reply_to_message: { text: istem } } : {}) } }),
    bitti: (body) => worker.fetch(new Request("https://w/kuyruk_api/done", { method: "POST", headers: { "x-mert-key": "K" }, body: JSON.stringify(body) }), env, {}),
    zaman: () => worker.scheduled({}, env),
    json: (k) => JSON.parse(store.get(k) || "null"),
    son: () => kayit.tg.filter((m) => m.text).at(-1),
    metinler: () => kayit.tg.filter((m) => m.text).map((m) => m.text).join("\n---\n"),
  };
}
const dugmeler = (m) => (m.reply_markup?.inline_keyboard || []).flat();
const veri = (m) => dugmeler(m).map((d) => d.callback_data).filter(Boolean);
const gecmisKaydi = (id, durum, ek = {}) => ({ id, baslik: `Video ${id} <>&`, tur: "short", sure: 10, res: "720p60", videoId: durum === "hata" ? "" : VID, durum, dk: durum === "hata" ? 0 : 20, usd: durum === "hata" ? 0 : 0.2, ts: Date.now(), ...ek });
const HER_SEY = () => ({
  uret_kuyruk: [is("a1"), is("a2"), is("a3", { hazir_video: "/x.mp4" })],
  uretim_gecmis: ["yayinda", "onay", "yuklenemedi", "hata", "gizli"].map((d, i) => gecmisKaydi(`g${i}`, d)),
  "is_yedek:g0": is("g0"), "yt_tekrar:g2": is("g2", { hazir_video: "/x.mp4" }),
  yayin_plani: [{ videoId: VID, ts: Date.now() + 86400000 }],
  kurgu_sakli: [{ id: "g0", ts: Date.now() }],
});

// Menü sade kalsın derken hiçbir özellik kaybolmasın: hepsine ana ekrandan düğmeyle ulaşılır.
const OZELLIKLER = [
  "/uret_rastgele", "/uret_konu", "/uret_sihirbaz", "/video_ayar", "/altyazi", "/trend", "/dizi", "/konusma", "/secim", "/oylar", "/film", "/otofabrika", "/kuyruk", "/gecmis", "/videolar", "/yorumlar", "/istatistik", "/yayin_mod",
  "/podlar", "/video_durum", "/link", "/bakiye", "/depolama", "/gpulist", "/uyari", "/rapor_ayar", "/kapanma", "/kapanma yaz", "/sessiz", "/sessiz yaz", "/anahtarlar", "/anahtarlar groq", "/youtube_bagla", "/sosyal", "/sosyal bagla tiktok", "/repo", "/arge", "/yardim", "/onarim", "/ozellikler", "/gelistir", "/nerede", "+/site", "/fikir", "/gunler", "/ilham", "/ilham yaz", "/takim", "/takim yaz", "/kazanc", "/foto", "/foto ekle",
];

test("menüler sade: ana ekranda ve her menüde en çok sekiz seçenek var", async () => {
  for (const ortam of [{ pods: [pod], kv: HER_SEY() }, { pods: [] }]) {
    for (const komut of ["/panel", "/kat_video", "/ozel", "/kat_yt", "/ayarlar", "/bildirimler", "/sistem"]) {
      const b = kur(ortam);
      await b.dokun(komut);
      assert.ok(veri(b.son()).length <= 8, `${komut}: ${veri(b.son()).length} seçenek`);
    }
  }
});

test("paneldeki her düğme çalışan bir ekrana gider ve Telegram'ın kabul edeceği mesaj üretir", async () => {
  // Her düğmeye temiz bir botta dokunulur; çıkan yeni düğmeler de sıraya girer.
  for (const ortam of [{ pods: [pod] }, { pods: [] }]) {
    const gorulen = new Set(["/panel"]);
    for (const komut of gorulen) {
      const b = kur({ ...ortam, kv: HER_SEY(), groq: () => paket });
      await b.dokun(komut);
      const metin = b.metinler();
      assert.ok(b.son(), `${komut}: hiç yanıt yok`);
      assert.ok(!/^Hata:/m.test(metin), `${komut}: ${metin}`);
      for (const m of b.kayit.tg) for (const v of veri(m)) if (!/^\/(uret_(sec|tarz)|olustur_pod|evrim)/.test(v)) gorulen.add(v);
    }
    for (const k of ["/is a1", "/kayit g0", `/yt ${VID}`, "/sistem", "/onaylar", "/rapor", "/hatirlat 18", "/is_sil a1", "/takvim", "/takvim ac", "/takvim saat 12", "/karne", "/karne haber kapat", "/otopilot", "/otopilot ac", "/inceleme", "/yedek", "/sosyal hesap ana", ...OZELLIKLER]) assert.ok(gorulen.has(k), `${k} hiçbir ekrandan açılamıyor`);
    assert.ok(gorulen.size > 70, String(gorulen.size));
  }
});

test("RunPod ve YouTube çökükken ekranlar kırılmaz, nedenini söyler", async () => {
  const b = kur({ runpodYok: true, ytYok: true });
  for (const k of ["/panel", "/podlar", "/bakiye", "/videolar", "/istatistik", "/rapor", "/sistem"]) {
    await b.dokun(k);
    assert.ok(!/^Hata:/.test(b.son().text), `${k}: ${b.son().text}`);
  }
  assert.match(b.son().text, /🔴 <b>RunPod[\s\S]*🔴 <b>YouTube/);
});

test("ana ekran canlı durumu gösterir; düğmeyle açılınca sohbete ikinci mesaj atmaz", async () => {
  const b = kur({ pods: [pod], kv: { ...HER_SEY(), uretim_durum: { id: "a1", baslik: "Kapı", asama: "1/2 Görüntü: parça 1/2 bitti, ~4 dk kaldı", ts: Date.now() } } });
  await b.dokun("/panel");
  assert.equal(b.kayit.tg.filter((m) => m.text).length, 1);
  assert.match(b.son().text, /Kapı[\s\S]*%40[\s\S]*3 iş[\s\S]*1 açık[\s\S]*\$10\.00/);
  await b.yaz("⚡ Panel");
  await b.yaz("⚡ Panel");
  assert.equal(b.kayit.tg.filter((m) => m.reply_markup?.keyboard).length, 1);
});

test("alt klavyedeki her tuş doğru ekranı açar", async () => {
  const b = kur({ kv: HER_SEY() });
  await b.yaz("/start");
  const tuslar = b.kayit.tg.find((m) => m.reply_markup?.keyboard).reply_markup.keyboard.flat().map((t) => t.text);
  const beklenen = [/MERT ENGINE/, /YENİ VİDEO/, /ÜRETİM KUYRUĞU/, /<b>YAYIN<\/b>/];
  assert.equal(tuslar.length, beklenen.length);
  for (const [i, t] of tuslar.entries()) {
    await b.yaz(t);
    assert.match(b.son().text, beklenen[i], t);
  }
  // Eski alt klavye Telegram'da bir süre daha görünür.
  for (const [t, ekran] of [["🎞 Geçmiş", /GEÇMİŞİ/], ["📺 YouTube", /<b>YAYIN<\/b>/], ["💰 Finans", /FİNANS/]]) {
    await b.yaz(t);
    assert.match(b.son().text, ekran, t);
  }
});

test("kuyrukta sıra ve kalite değişir, diğer işler bozulmaz", async () => {
  const b = kur({ kv: { uret_kuyruk: [is("a"), is("b"), is("c")] } });
  const sira = () => b.json("uret_kuyruk").map((k) => k.id).join("");
  await b.dokun("/is_tasi c bas");
  assert.equal(sira(), "cab");
  await b.dokun("/is_tasi a asagi");
  assert.equal(sira(), "cba");
  await b.dokun("/is_tasi c yukari"); // zaten başta
  assert.equal(sira(), "cba");
  await b.dokun("/is_kalite b 4K60");
  await b.dokun("/is_kalite b 8K");
  assert.deepEqual(b.json("uret_kuyruk").map((k) => k.cozunurluk), ["720p60", "4K60", "720p60"]);
  await b.dokun("/is_sil b");
  assert.equal(sira(), "cba");
  await b.dokun(veri(b.son())[0]);
  assert.equal(sira(), "ca");
});

test("başlık yanıtla değişir; uzun veya geçersiz metin reddedilir, eski istemler sohbeti bozmaz", async () => {
  const b = kur({ kv: { uret_kuyruk: [is("a")] } });
  await b.dokun("/duzenle baslik a");
  const istem = b.son();
  assert.equal(istem.reply_markup.force_reply, true);
  await b.yaz("Yepyeni Başlık", istem.text);
  assert.equal(b.json("uret_kuyruk")[0].baslik, "Yepyeni Başlık");
  await b.yaz("x".repeat(101), istem.text);
  await b.yaz("a <b> c", istem.text);
  assert.equal(b.json("uret_kuyruk")[0].baslik, "Yepyeni Başlık");
  await b.yaz("/kuyruk", istem.text);
  assert.match(b.son().text, /ÜRETİM KUYRUĞU/);
});

test("Şunu Değiştir senaryoyu yerinde yeniler; AI yanıt vermezse eski iş aynen kalır", async () => {
  const iyi = kur({ kv: { uret_kuyruk: [is("a"), is("b"), is("c")] }, groq: () => paket });
  await iyi.dokun("/duzenle istek b");
  await iyi.yaz("daha komik olsun", iyi.son().text);
  const k = iyi.json("uret_kuyruk");
  assert.deepEqual(k.map((x) => x.id), ["a", "b", "c"]);
  assert.deepEqual([k[1].baslik, k[1].konu, k[1].istek, k[1].cozunurluk], [paket.baslik, is("b").konu, "daha komik olsun", "720p60"]);
  const kotu = kur({ kv: { uret_kuyruk: [is("a")] } });
  await kotu.dokun("/uret_yenile a");
  assert.deepEqual(kotu.json("uret_kuyruk"), [is("a")]);
  assert.match(kotu.son().text, /eski senaryo aynen duruyor/);
  // AI yazarken pod bu işi üretmeye başladı: video eski senaryoyla çıkar, kayıt değişmez.
  const gec = kur({ kv: { uret_kuyruk: [is("a")] }, groq: () => (gec.store.set("uretim_durum", JSON.stringify({ id: "a", baslik: "B", asama: "1/2", ts: Date.now() })), paket) });
  await gec.dokun("/uret_yenile a");
  assert.deepEqual(gec.json("uret_kuyruk"), [is("a")]);
  assert.match(gec.son().text, /şu an üretiliyor, değiştirilemez/);
});

test("senaryo yeniden yazılırken kartta değiştirilen kalite, altyazı ve başlık geri alınmaz", async () => {
  const yaz = async (arada) => {
    const b = kur({ kv: { uret_kuyruk: [is("a"), is("b")] }, groq: () => (b.store.set("uret_kuyruk", JSON.stringify([is("a", arada), is("b")])), paket) });
    await b.dokun("/uret_yenile a");
    return b.json("uret_kuyruk")[0];
  };
  const bir = await yaz({ cozunurluk: "4K60", altyazi: "kapali", baslik: "Mert'in başlığı" });
  assert.deepEqual([bir.cozunurluk, bir.altyazi, bir.baslik], ["4K60", "kapali", "Mert'in başlığı"]);
  assert.notDeepEqual(bir.seslendirmeler, is("a").seslendirmeler);
  // Arada senaryonun kendisi de değiştiyse başlık yeni senaryonundur, ayar yine kalır.
  const iki = await yaz({ cozunurluk: "4K60", baslik: "Öteki senaryonun başlığı", seslendirmeler: ["x1", "x2"] });
  assert.deepEqual([iki.cozunurluk, iki.baslik], ["4K60", paket.baslik]);
});

test("biten iş süresi, maliyeti ve adresiyle geçmişe düşer; yinelenen bildirim ve yükleme tekrarı çift saymaz", async () => {
  const b = kur({ kv: { uret_kuyruk: [is("a")] } });
  const mesaj = `✅ YAYINDA: B\nhttps://youtu.be/${VID}\n📱 Short • 10 sn • 720p60 • 21 dk sürdü • ~$0.21 • Kalan bakiye: $9.00`;
  await b.bitti({ id: "a", message: mesaj });
  await b.bitti({ id: "a", message: mesaj });
  const [k, ...fazla] = b.json("uretim_gecmis");
  assert.equal(fazla.length, 0);
  assert.deepEqual([k.durum, k.videoId, k.dk, k.usd], ["yayinda", VID, 21, 0.21]);
  await b.dokun("/tekrar a");
  assert.equal(b.json("uret_kuyruk").length, 1);
  assert.notEqual(b.json("uret_kuyruk")[0].id, "a");
  // İlk videoya verilen yayın saati kopyaya geçmez: geçmiş saatte açılmasın.
  const y = kur({ kv: { "is_yedek:a": is("a", { yayin_ani: 1798300800000 }) } });
  await y.dokun("/tekrar a");
  assert.equal(y.json("uret_kuyruk")[0].yayin_ani, undefined);

  const t = kur({ pods: [pod], kv: { uret_kuyruk: [is("z")] } });
  await t.bitti({ id: "z", message: "⚠️ VİDEO HAZIR, YOUTUBE'A YÜKLENEMEDİ: B\nNeden: YouTube oturumu düştü\n📱 Short • 20 dk sürdü • ~$0.20", tekrar: is("z", { hazir_video: "/v.mp4" }) });
  assert.deepEqual([t.json("uretim_gecmis")[0].durum, t.json("uretim_gecmis")[0].neden], ["yuklenemedi", "YouTube oturumu düştü"]);
  await t.dokun("/yukle_tekrar z");
  const yeni = t.json("uret_kuyruk")[0];
  await t.bitti({ id: yeni.id, message: `✅ YAYINDA: B\nhttps://youtu.be/${VID}\n1 dk sürdü • ~$0.01` });
  assert.deepEqual(t.json("uretim_gecmis").map((x) => [x.durum, x.dk, "neden" in x]), [["yayinda", 21, false]]);
});

test("süren üretimin yaklaşık bitiş saati geçmişteki benzerlerinden yazılır", async () => {
  const saat = (dk) => new Date(Date.now() + (dk + 180) * 60000).toISOString().slice(11, 16);
  const haber = (b, asama, is_id = "a") => b.bitti({ ilerleme: { is_id, baslik: "B", asama } });
  const gecmis = [gecmisKaydi("g1", "yayinda", { dk: 50, usd: 0.49 }), gecmisKaydi("g2", "yayinda", { dk: 70, usd: 0.69 }), gecmisKaydi("g3", "yayinda", { sure: 60, dk: 500, usd: 4.92 })];
  const b = kur({ pods: [pod], kv: { uret_kuyruk: [is("a", { sure: 10, cozunurluk: "720p60" }), is("z", { sure: 45 }), is("h", { sure: 10, cozunurluk: "720p60", hazir_video: "/v.mp4" })], uretim_gecmis: gecmis } });
  const olasi = [saat(60), saat(61)];           // dakika sınırında bir sonraki dakikaya geçebilir
  await haber(b, "1/2 Görüntü: parça 1/2 bitti");
  const ilk = b.son().text.match(/yaklaşık bitiş (\d\d:\d\d)/)?.[1];
  assert.ok(olasi.includes(ilk), b.son().text);
  b.store.set("uretim_gecmis", "[]");           // tahmin işin başında bir kez yapılır, sonra kaymaz
  await haber(b, "1/2 60 fps yapılıyor");
  assert.ok(b.son().text.includes(`60 fps yapılıyor • yaklaşık bitiş ${ilk}`));
  await b.dokun("/kuyruk");
  assert.ok(b.son().text.includes(`yaklaşık bitiş ${ilk}`));
  b.store.set("uretim_durum", JSON.stringify({ ...b.json("uretim_durum"), bitis: Date.now() - 1000 }));
  await haber(b, "2/2 YouTube'a yükleniyor");
  assert.doesNotMatch(b.son().text, /yaklaşık bitiş/);      // tutmayan tahmin gösterilmez
  b.store.set("uretim_gecmis", JSON.stringify(gecmis));
  for (const id of ["z", "h", "yok"]) {         // benzeri yok, yalnız yükleme, kuyrukta yok
    await haber(b, "1/2 Görüntü", id);
    assert.doesNotMatch(b.son().text, /yaklaşık bitiş/, id);
  }
});

test("daemon'un bildirim biçimi değişirse geçmiş sessizce boş kalmasın", () => {
  const daemon = readFileSync(new URL("../video/otonom_daemon.py", import.meta.url), "utf8");
  assert.ok(daemon.includes("dk sürdü • ~${est_cost:.2f}"));
  const uretim = readFileSync(new URL("../video/otonom_uretim.py", import.meta.url), "utf8");
  assert.ok(uretim.includes("seslendirme yapılıyor") && uretim.includes("1/2 60 fps"));
  assert.deepEqual(["1/2 Görüntü ve ses üretiliyor (15 sn • 720p60 • Ses: oto)", "1/2 Görüntü: parça 2/3 bitti", "1/2 Görüntü bitti, seslendirme yapılıyor", "1/2 60 fps yapılıyor", "1/2 60 fps: %50 bitti, ~2 dk kaldı", "1/2 Son kurgu yapılıyor", "2/2 YouTube'a yükleniyor"].map(yuzde), [5, 50, 75, 80, 86, 93, 95]);
  // Konuşan sahneler önce çizilir ve saatler sürebilir: çubuk %5'te takılı kalmasın
  assert.deepEqual([1, 2, 3].map((n) => yuzde(`1/2 Görüntü: konuşan sahne ${n}/3 çizildi, ~40 dk kaldı`)), [20, 30, 40]);
  assert.ok(uretim.includes("1/2 Son kurgu yapılıyor") && readFileSync(new URL("../video/runpod/hd60.py", import.meta.url), "utf8").includes("ILERLEME=1/2 60 fps: %"));
});

test("video başlığı değişince etiketler ve açıklama korunur; gizleme onay ister", async () => {
  const b = kur({ kv: { uretim_gecmis: [gecmisKaydi("g", "yayinda")] } });
  b.video.status.privacyStatus = "public";
  await b.dokun(`/duzenle ytbaslik ${VID}`);
  await b.yaz("Yeni Ad", b.son().text);
  const s = b.kayit.yt.find((y) => y.metod === "PUT").govde.snippet;
  assert.deepEqual([s.title, s.description, s.tags, s.categoryId, s.defaultLanguage], ["Yeni Ad", "Eski & açıklama", ["x", "y"], "24", "tr"]);
  await b.dokun(`/yt_gizle ${VID}`);
  assert.equal(b.video.status.privacyStatus, "public");
  await b.dokun(`/yt_gizle ${VID} evet`);
  assert.equal(b.video.status.privacyStatus, "private");
  assert.equal(b.json("uretim_gecmis")[0].durum, "gizli");
});

test("zamanlanan video vaktinde bir kez yayınlanır, vakti gelmeyene dokunulmaz", async () => {
  const b = kur({ kv: { uretim_gecmis: [gecmisKaydi("g", "onay")], [`yt_onay:${VID}`]: { yorum: "Selam", baslik: "B" } } });
  await b.dokun(`/zamanla ${VID}`);
  const secenekler = veri(b.son()).filter((v) => /^\/zamanla \S+ \d+$/.test(v));
  assert.ok(secenekler.length === 6 && secenekler.every((v) => Number(v.split(" ")[2]) * 1000 > Date.now()));
  await b.dokun(secenekler[0]);
  await b.zaman();
  assert.equal(b.video.status.privacyStatus, "private");
  b.store.set("yayin_plani", JSON.stringify([{ videoId: VID, ts: Date.now() - 1000 }]));
  await b.zaman();
  await b.zaman();
  assert.equal(b.kayit.yt.filter((y) => y.metod === "PUT").length, 1);
  assert.equal(b.kayit.yt.filter((y) => y.metod === "POST").length, 1);
  assert.equal(b.json("uretim_gecmis")[0].durum, "yayinda");
});

test("günlük rapor günde bir kez gelir, kapalıysa ve güncellemenin ilk günü gelmez", async () => {
  const raporlar = (b) => b.kayit.tg.filter((m) => /GÜNLÜK RAPOR/.test(m.text || "")).length;
  const ay = { rapor: istSaat(), uyari: 2, hatirlat: istSaat() };
  const ilk = kur({ kv: { panel_ayar: ay } });
  await ilk.zaman();
  assert.equal(raporlar(ilk), 0);
  // Senaryo hazırlığının günlük hakkı dolu: burada yalnız raporun yazmaları sayılır.
  const b = kur({ kv: { panel_ayar: ay, panel_durum: { rapor: "2026-01-01", hatirlat: "2026-01-01" }, hazir_rastgele: { gun: new Date().toISOString().slice(0, 10), deneme: 9, liste: [] } } });
  await b.zaman();
  await b.zaman();
  assert.equal(raporlar(b), 1);
  assert.equal(b.kayit.tg.filter((m) => /ÜRETİM VAKTİ/.test(m.text || "")).length, 1);
  const listeler = b.kayit.tg.filter((m) => m.metod === "setMyCommands");
  assert.deepEqual(listeler.map((m) => [m.scope?.chat_id, m.commands.length > 1]), [[undefined, false], ["42", true]]); // bütün komutları yalnız Mert görür
  assert.equal(b.json("kanal_gunluk")[0].gun, bugun());
  const onceki = b.kayit.yazma;
  await b.zaman(); // değişen bir şey yoksa KV'ye yazma yok (günlük sınır 1000)
  assert.equal(b.kayit.yazma, onceki);
  const kapali = kur({ kv: { panel_ayar: { rapor: null, uyari: null, hatirlat: null }, panel_durum: { rapor: "2026-01-01" } }, bakiye: 0.1 });
  await kapali.zaman();
  assert.equal(kapali.kayit.tg.filter((m) => m.text).length, 0);
});

test("kanal büyümesi gün gün sayılır: dünkü artış bugünkünün içine katılmaz", async () => {
  const g = (n) => new Date(Date.now() + 3 * 3600000 - n * 86400000).toISOString().slice(0, 10);
  const olcum = (n, abone, izlenme) => ({ gun: g(n), abone, izlenme, video: 9 }); // sahte kanal şu an 110 abone, 5000 izlenme
  const gunluk = [olcum(7, 40, 100), olcum(6, 60, 1000), olcum(1, 90, 4000), olcum(0, 105, 4700)];
  const b = kur({ kv: { kanal_gunluk: gunluk } });
  await b.dokun("/rapor");
  assert.match(b.son().text, /110 abone \(bugün \+5, dün \+15\) • 5\.000 izlenme \(bugün \+300, dün \+700\)/);
  await b.dokun("/istatistik");
  assert.match(b.son().text, /Bugün: \+5 abone • \+300 izlenme\n7 gün: \+50 abone • \+4\.000 izlenme/);
  assert.match(b.son().text, /Bugün: \d+ video • \d+ hata • Harcama: \$/); // k.usd RunPod'a ödenendir: bot kendi değişikliğinde "Kazanç" yazmıştı
  const eksik = kur({ kv: { kanal_gunluk: gunluk.slice(0, 3) } }); // bu gece YouTube okunamadı
  await eksik.dokun("/rapor");
  assert.match(eksik.son().text, /110 abone \(dünden beri \+20\)/);
  const yeni = kur();
  await yeni.dokun("/rapor");
  assert.match(yeni.son().text, /110 abone • 5\.000 izlenme/);
  assert.match(yeni.son().text, /^💰 Bakiye: \$\d/m);
  const kisitli = kur({ bakiye: null }); // podlar okunuyor, bakiye izni yok: bot kendi değişikliğinde "Bakiye: Bakiye okunamadı" yazmıştı
  await kisitli.dokun("/rapor");
  assert.match(kisitli.son().text, /^💰 Bakiye: okunamadı/m);
  const yok = kur({ runpodYok: true });
  await yok.dokun("/rapor");
  assert.match(yok.son().text, /^💰 Bakiye okunamadı$/m);
});

test("düşük bakiye bir kez uyarır; RunPod okunamadığında sahte uyarı gelmez", async () => {
  const b = kur({ bakiye: 1.5 });
  await b.zaman();
  await b.zaman();
  assert.equal(b.kayit.tg.filter((m) => /BAKİYE AZALDI/.test(m.text || "")).length, 1);
  const yok = kur({ runpodYok: true });
  await yok.zaman();
  assert.equal(yok.kayit.tg.filter((m) => m.text).length, 0);
});

test("panel ve zamanlayıcı kendiliğinden pod açmaz; üretim sürerken kapatma onay ister", async () => {
  const b = kur({ kv: { ...HER_SEY(), panel_ayar: { hatirlat: istSaat() }, panel_durum: { rapor: "2026-01-01", hatirlat: "2026-01-01" } } });
  for (const k of ["/panel", "/kuyruk", "/podlar", "/hatirlat 9", "/ayarlar"]) await b.dokun(k);
  await b.zaman();
  assert.ok(!b.kayit.runpod.some(degistiren));
  const u = kur({ pods: [pod], kv: { uretim_durum: { id: "a", baslik: "Kapı", asama: "1/2", ts: Date.now() } } });
  await u.dokun("/kapat canli9");
  assert.ok(!u.kayit.runpod.some((g) => g.islem === "durdur"));
  await u.dokun(veri(u.son())[0]);
  assert.ok(u.kayit.runpod.some((g) => g.islem === "durdur"));
});

test("bildirim altındaki '+' düğmesi bildirimi silmeden yeni ekran açar", async () => {
  const b = kur();
  await b.dokun("+/panel");
  assert.ok(!b.kayit.tg.some((m) => m.metod === "editMessageText"));
  assert.match(b.son().text, /MERT ENGINE/);
});

test("RunPod hata döndürünce hiçbir ekran 'pod yok' veya '$0' demez; zamanlayıcı bir kez haber verir", async () => {
  for (const runpodYok of ["hata", "502"]) {
    const b = kur({ runpodYok, kv: { uret_kuyruk: [is("a")] } });
    for (const k of ["/panel", "/podlar", "/hepsinikapat", "/kapat", "/ac", "/sil_liste", "/depolama", "/bakiye", "/rapor", "/video_durum", "/link", "/uret_baslat", "/otofabrika ac 1", "/sistem"]) {
      await b.dokun(k);
      assert.ok(!/pod yok|Pod: ⚪|KAPALI|0\/0|\$0(\.00)?\b|bulunamadı|POD SİL/i.test(b.son().text), `${k}: ${b.son().text}`);
    }
    await b.dokun("/hepsinikapat");
    assert.match(b.son().text, /KAPATILAMADI/);
    const once = b.kayit.tg.length;
    for (let i = 0; i < 4; i++) await b.zaman();
    assert.equal(b.kayit.tg.slice(once).filter((m) => /ulaşamıyorum/.test(m.text || "")).length, 1);
  }
});

test("yinelenen bildirim ilk kaydın ayrıntısını ve yayın durumunu silmez; düzenleme istemi satır sonlarını korur", async () => {
  const b = kur({ kv: { uret_kuyruk: [is("a", { aciklama: "Bir\n\nİki" })] } });
  await b.dokun("/duzenle aciklama a");
  assert.ok(b.son().text.includes("<code>Bir\n\nİki</code>"));
  const body = { id: "a", message: "✅ HAZIR: B\n21 dk sürdü • ~$0.21", yayin: { videoId: VID, yorum: "", baslik: "B" } };
  await b.bitti(body);
  await b.dokun(`/yayinla ${VID}`);
  await b.bitti(body);
  const [k, ...fazla] = b.json("uretim_gecmis");
  assert.deepEqual([k.sure, k.res, k.durum, fazla.length], [10, "720p60", "yayinda", 0]);
});

const kurguAcik = async (calis) => {
  const { gizli } = VIDEO_AYAR.kurgu;
  delete VIDEO_AYAR.kurgu.gizli;
  try {
    await calis();
  } finally {
    if (gizli) VIDEO_AYAR.kurgu.gizli = gizli;
  }
};

test("gizli ayar hiçbir ekranda görünmez, yazılamaz ve işe geçmez", async () => {
  if (!VIDEO_AYAR.kurgu.gizli) return;
  const b = kur({ kv: { wiz_kurgu: "sade" }, groq: () => paket });
  for (const k of ["/video_ayar", "/uret_sihirbaz", "/ayarlar", "/video_ayar kurgu sinema"]) {
    await b.dokun(k);
    assert.ok(!/(?<!bilim ?)kurgu|yakın plan/i.test(b.son().text + JSON.stringify(dugmeler(b.son()))), k);
  }
  assert.equal(b.store.get("wiz_kurgu"), "sade");
  await b.dokun("/uret_sure 10");
  await b.dokun("/uret kayıp yıldız");
  assert.ok(!("kurgu" in b.json("uret_kuyruk")[0]));
});

test("her video ayarı ekrandan değişir, işe yazılır ve varsayılana döner; geçersiz değer hiçbir yoldan kaydedilmez", () => kurguAcik(async () => {
  const b = kur({ kv: { wiz_res: "8K", wiz_tts: "voxcpm2" }, groq: () => paket });
  await b.dokun("/video_ayar");
  assert.match(b.son().text, /Kalite: <b>720p[\s\S]*Ses motoru: <b>🎭 Oto/); // eski ve bozuk kayıt varsayılan sayılır
  for (const [alan, t] of Object.entries(VIDEO_AYAR)) {
    await b.dokun(t.ust ? `/video_ayar ${t.ust}` : "/video_ayar"); // ust: seçenekleri o ayarın ekranında durur
    assert.ok(veri(b.son()).includes(t.ekran || `/video_ayar ${alan}${t.ust ? ` ${t.varsayilan}` : ""}`), alan);
    if (t.ekran) continue;
    await b.dokun(`/video_ayar ${alan}`);
    const secenek = veri(b.son()).filter((v) => v.startsWith(`/video_ayar ${alan} `));
    assert.equal(secenek.length, Object.keys(t.degerler).length);
    await b.dokun(secenek.at(-1));
    assert.equal(b.store.get(t.kv), Object.keys(t.degerler).at(-1));
    assert.match(b.son().text, t.ust ? { cins: /\n✅ 👤 Anlatan: 👨 Erkek/, muzik: /\n✅ 🎵 Müzik: 🔇 Müziksiz/ }[alan] : /^✅/);
  }
  const once = b.kayit.yazma;
  for (const k of ["/video_ayar res 8K", "/video_ayar sure constructor", "/uret_res 8K", "/uret_sure 7", "/uret_tts espeak"]) {
    await b.dokun(k);
    assert.match(b.son().text, /^⚠️[\s\S]*seçenekler/, k);
  }
  assert.equal(b.kayit.yazma, once);
  await b.dokun("/uret_sure 10sn");
  await b.dokun("/uret_res 4k");
  await b.dokun("/uret kayıp yıldız");
  const [k] = b.json("uret_kuyruk");
  assert.deepEqual([k.sure, k.cozunurluk, k.kurgu, k.anlatici, k.anlatici_elle, k.tts, k.yayin_turu, k.anlatici_cins, k.muzik], [10, "4K60", "sade", "sinematik", true, "chatterbox", "video", "erkek", "yok"]);
  await b.dokun("/video_ayar sifirla");
  for (const [alan, t] of Object.entries(VIDEO_AYAR)) assert.ok((b.store.get(t.kv) ?? t.varsayilan) === t.varsayilan || b.store.get(t.kv) === "8K", alan);
  assert.ok(!veri(b.son()).includes("/video_ayar sifirla"));
}));

test("anlatıcı seçenekleri podun ve senaristin tanıdığı seslerle aynıdır", () => {
  const anahtarlar = (dosya, bas) => [...readFileSync(new URL(dosya, import.meta.url), "utf8").split(bas)[1].split("\n}")[0].matchAll(/^ {2,4}"?(\w+)"?: /gm)].map((m) => m[1]).sort();
  const bende = Object.keys(VIDEO_AYAR.anlatici.degerler).filter((k) => k !== "oto").sort();
  assert.deepEqual(bende, anahtarlar("../video/otonom_audio.py", "RUHLAR = {"));
  assert.deepEqual(bende, anahtarlar("../video/telegram/cloudflare_worker.js", "ANLATICILAR = {"));
});

test("kuyruktaki işin anlatıcısı ve kurgusu değişir; elle seçilen ses yeniden yazınca korunur, serinin sesi değişmez", async () => {
  const b = kur({ kv: { uret_kuyruk: [is("a", { anlatici: "macera", kurgu: "sinema", ara_cekimler: ["x"] }), is("d", { dizi: { id: "d1", ad: "Dizi", bolum: 2, karakter: "A fox" }, anlatici: "masal" })] }, groq: () => ({ ...paket, anlatici: "korku" }) });
  const ilk = () => b.json("uret_kuyruk")[0];
  await b.dokun("/is_anlatici a huzun");
  assert.deepEqual([ilk().anlatici, ilk().anlatici_elle], ["huzun", true]);
  await b.dokun("/is_kurgu a sade");
  await b.dokun("/uret_yenile a");
  assert.deepEqual([ilk().baslik, ilk().anlatici, ilk().kurgu], [paket.baslik, "huzun", "sade"]);
  await b.dokun("/is_kurgu a sinema"); // yakın planı yazılmamış senaryoda geri dönüş yok
  assert.equal(ilk().kurgu, "sade");
  await b.dokun("/is_anlatici a oto");
  await b.dokun("/uret_yenile a");
  assert.deepEqual([ilk().anlatici, ilk().anlatici_elle], ["korku", undefined]);
  await b.dokun("/is d");
  assert.ok(!veri(b.son()).some((v) => v.startsWith("/is_anlatici")));
  await b.dokun("/is_anlatici d korku");
  assert.equal(b.json("uret_kuyruk")[1].anlatici, "masal");
});

test("üretilen iş hiçbir yoldan silinmez; ötekiler silinir", async () => {
  const kv = { uret_kuyruk: [is("a"), is("b"), is("c")], uretim_durum: { id: "a", baslik: "B", asama: "1/2", ts: Date.now() } };
  const b = kur({ pods: [pod], kv });
  await b.dokun("/uret_sil a");
  assert.match(b.son().text, /^⚠️.*üretiliyor/);
  await b.dokun("/uret_temizle");
  assert.match(b.son().text, /2 iş silinsin mi\?/);
  await b.dokun("/uret_temizle evet");
  assert.deepEqual(b.json("uret_kuyruk").map((k) => k.id), ["a"]);
  await b.dokun("/uret_temizle evet");
  assert.deepEqual(b.json("uret_kuyruk").map((k) => k.id), ["a"]);
});

test("pod işi bitirmeden kapanırsa kuyruk kilitli kalmaz: başlatma düğmesi görünür, iki tur sonra bir kez haber verilir", async () => {
  const kv = { uret_kuyruk: [is("a")], uretim_durum: { id: "a", baslik: "Kapı", asama: "1/2 Görüntü: parça 1/2 bitti", ts: Date.now() } };
  const b = kur({ kv });
  await b.dokun("/kuyruk");
  assert.ok(veri(b.son()).includes("/uret_baslat"));
  const yarida = () => b.kayit.tg.filter((m) => /YARIDA KALDI/.test(m.text || "")).length;
  await b.zaman();
  assert.equal(yarida(), 0);
  await b.zaman();
  await b.zaman();
  assert.equal(yarida(), 1);
  assert.ok(!b.store.has("uretim_durum"));
  // Pod açıkken veya RunPod okunamazken yarıda kaldı denmez.
  for (const ek of [{ pods: [pod] }, { runpodYok: true }]) {
    const s = kur({ kv, ...ek });
    for (let i = 0; i < 3; i++) await s.zaman();
    assert.ok(s.store.has("uretim_durum") && !/YARIDA/.test(s.metinler()));
  }
});

test("Oto-Fabrika pod kapalıyken çalışıyor demez; videoları başlatma düğmesi sunar", async () => {
  const kv = { otofabrika_mode: "on", otofabrika_kalan: "3" };
  const kapali = kur({ kv });
  await kapali.dokun("/otofabrika");
  assert.match(kapali.son().text, /pod kapalı, 3 video bekliyor/);
  assert.equal(veri(kapali.son())[0], "/otofabrika ac 3");
  const acik = kur({ kv, pods: [pod] });
  await acik.dokun("/otofabrika");
  assert.match(acik.son().text, /çalışıyor, 3 video/);
});

test("Studio'dan açılan veya silinen video onay listesinden düşer; YouTube okunamazsa liste olduğu gibi kalır", async () => {
  const kv = { uretim_gecmis: [gecmisKaydi("g1", "onay"), gecmisKaydi("g2", "onay", { videoId: "silinmis0001", ts: Date.now() - 2 * 3600000 }), gecmisKaydi("g3", "onay", { videoId: "yeniyuklenen" })] };
  const b = kur({ kv });
  b.video.status.privacyStatus = "public";
  await b.dokun("/onaylar");
  assert.match(b.son().text, /1 video/); // yeni yüklenen, YouTube listesine düşmese de bekler
  assert.deepEqual(b.json("uretim_gecmis").map((k) => k.durum), ["yayinda", "silindi", "onay"]);
  const kopuk = kur({ kv, ytYok: true });
  await kopuk.dokun("/onaylar");
  assert.match(kopuk.son().text, /3 video/);
});

test("pod kendiliğinden kapandıysa Kapat komutu yarıda kalan işin kilidini açar", async () => {
  for (const komut of ["/kapat", "/hepsinikapat"]) {
    const b = kur({ kv: { uret_kuyruk: [is("a")], uretim_durum: { id: "a", baslik: "B", asama: "1/2", ts: Date.now() } } });
    await b.dokun(komut);
    await b.dokun("/uret_sil a");
    assert.deepEqual(b.json("uret_kuyruk"), [], komut);
  }
});

test("yorum yanıtı yalnız izleyicinin yanıtlanmamış yorumuna yazılır; kanalın kendi yorumu atlanır", async () => {
  const yorum = (id, kim, yanit = []) => ({ snippet: { topLevelComment: { id, snippet: { authorDisplayName: kim, authorChannelId: { value: kim }, textOriginal: `metin ${id}` } } }, replies: { comments: yanit.map((k) => ({ snippet: { authorChannelId: { value: k } } })) } });
  const b = kur({ yorumlar: [yorum("c1", "k"), yorum("c2", "ali", ["k"]), yorum("c3", "ayse", ["ali"]), yorum("c4", "veli")] });
  await b.dokun("/yorumlar");
  assert.match(b.metinler(), /metin c3[\s\S]*metin c4/);
  assert.ok(!/metin c[12]/.test(b.metinler()));
});

test("iş kartı üretmeden önce tahmini süreyi ve ücreti yazar; ölçülmüş video yoksa süre uydurmaz", async () => {
  const kart = async (gecmis, ek = {}) => {
    const b = kur({ kv: { uret_kuyruk: [is("a", { sure: 15, ...ek })], uretim_gecmis: gecmis } });
    await b.dokun("/is a");
    return b.son().text;
  };
  const ayni = gecmisKaydi("g1", "yayinda", { sure: 15, dk: 36, usd: 0.35 }), farkli = gecmisKaydi("g2", "yayinda", { sure: 30, dk: 70, usd: 0.69 });
  const h100 = gecmisKaydi("g3", "yayinda", { sure: 15, dk: 20, usd: 1.46 }); // öbür kartın süresi ve parası A40'ınki gibi gösterilmez
  assert.match(await kart([ayni, farkli]), /⏱ Tahmini 36 dk • \$0[.,]35 \(bu ayardaki/);
  assert.match(await kart([h100, ayni]), /⏱ Tahmini 36 dk • \$0[.,]35/);
  assert.match(await kart([h100]), /⏱ Tahmini 34 dk • \$0[.,]33 \(A40 kartında henüz video çizilmedi, eski sürelerden hesaplandı\)/);
  assert.match(await kart([farkli]), /⏱ Tahmini 70 dk • \$0[.,]69 \(son videolarının ortalaması, ayarları farklı\)/);
  assert.match(await kart([]), /⏱ Pod açıkken saati \$0[.,]59; ilk videondan sonra/);
  assert.ok(!/⏱/.test(await kart([ayni], { yeniden: { ses: "kadin" } })), "çizmeden düzeltme üretim gibi hesaplanmaz");
});

test("kart değişince Mert'e bir kez yazılır: bütün videolar A40'la, tahmini süre ve para, boş kart yoksa bekleme", async () => {
  const h100 = gecmisKaydi("g1", "yayinda", { sure: 15, dk: 12, usd: 0.88 }), a40 = gecmisKaydi("g2", "yayinda", { sure: 15, dk: 36, usd: 0.35 });
  const haberler = (b) => b.kayit.tg.filter((m) => m.metod === "sendMessage" && /KART DEĞİŞTİ/.test(m.text));
  const b = kur({ kv: { uretim_gecmis: [h100] } }), asil = globalThis.fetch;
  globalThis.fetch = async (url, x = {}) => (/KART DE/.test(String(x.body)) ? Response.json({ ok: false, error_code: 502 }, { status: 502 }) : asil(url, x));
  await b.zaman();
  assert.ok(!b.store.has("kart_haberi"), "gitmeyen haber verilmiş sayılmaz");
  globalThis.fetch = asil;
  await b.zaman();
  await b.zaman();
  assert.equal(haberler(b).length, 1);
  assert.match(haberler(b)[0].text, /KART DEĞİŞTİ: A40[\s\S]*bütün videoların A40 kartıyla[\s\S]*saati \$0\.59, öncekinin \$4\.39[\s\S]*Cosmos3[\s\S]*30-40 dakika[\s\S]*\$0\.39[\s\S]*Boş A40 yoksa iş bekler, başka karta geçmem/);
  for (const uretim_gecmis of [[], [a40, h100]]) {
    const c = kur({ kv: { uretim_gecmis } });
    await c.zaman();
    assert.equal(haberler(c).length, 0);
  }
});

test("yakın planı olmayan kısa video sinema kurgusu gibi gösterilmez; süre tahmini yakın planlıyla karışmaz", async () => {
  const ara = [{ sahne: 2, prompt: "x" }];
  const gecmis = [gecmisKaydi("g1", "yayinda", { sure: 15, dk: 30, usd: 0.3, kurgu: "sinema" }), gecmisKaydi("g2", "yayinda", { sure: 15, dk: 20, usd: 0.2 })];
  const b = kur({ kv: { uret_kuyruk: [is("a", { kurgu: "sinema" }), is("b", { sure: 15, kurgu: "sinema", ara_cekimler: ara })], uretim_gecmis: gecmis } });
  await b.dokun("/is a");
  assert.ok(!/kurgu/i.test(b.son().text) && !veri(b.son()).some((v) => v.startsWith("/is_kurgu")));
  await b.dokun("/is b");
  assert.ok(/Sinema kurgusu/.test(b.son().text) && veri(b.son()).includes("/is_kurgu b sade"));
  await b.dokun("/video_ayar");
  assert.match(b.son().text, /ortalaması: 30 dk/);
  await b.dokun("/video_ayar kurgu sade");
  assert.match(b.son().text, /ortalaması: 20 dk/);
  for (const [id, beklenen] of [["a", undefined], ["b", "sinema"]]) {
    await b.bitti({ id, message: "✅ hazır" });
    assert.equal(b.json("uretim_gecmis").find((k) => k.id === id).kurgu, beklenen);
  }
});

test("açık podun canlı yükü tek tek okunur, kapalı pod sorulmaz; pod gizli anahtarları ekrana ve kayda çıkmaz", async () => {
  const acik = { id: "p1", name: "mert-engine-a40-auto", desiredStatus: "RUNNING", runtime: { uptimeInSeconds: 7200, gpus: [{ gpuUtilPercent: 97, memoryUtilPercent: 81 }] } };
  const b = kur({ pods: [acik, { id: "p2", name: "mert-eski", desiredStatus: "EXITED" }] });
  await b.dokun("/podlar");
  assert.match(b.son().text, /1\/2 açık[\s\S]*2\.0 saat açık[\s\S]*%97 • VRAM %81/);
  assert.deepEqual([...new Set(b.kayit.runpod.filter((g) => g.yol.startsWith("/v2/pods/")).map((g) => g.id))], ["p1"]);
  assert.ok(!JSON.stringify([...b.store]).includes("GIZLI") && !b.metinler().includes("GIZLI"));
});
