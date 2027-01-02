// Anlamadığı sözde susmaz: kod tanırsa yapar, iki işe geliyorsa düğmeyle sorar, basılan anlamı bir daha sormaz. Yapay zekâ kapalıyken de.
import "./ozelliksiz.mjs";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { niyetler } from "../video/telegram/niyet.js";
import { nesneTaklit } from "./nesne_taklit.mjs";
import { degistiren, runpodTaklit } from "./runpod_taklit.mjs";

const { default: worker, SenaryoYazari, OrtakDeger } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const VID = "abcdefghijk";
const GECMIS = [{ id: "g1", videoId: VID, durum: "yayinda", baslik: "Deniz Feneri", dk: 20, usd: 0.2, ts: Date.now() - 7200000 }];
const KUYRUK = [{ id: "aaaa1111", konu: "Konu", tarz: "anime", baslik: "Başlık", aciklama: "A", etiketler: ["a"], ilk_yorum: "Y", sahne_promptlari: ["p"], seslendirmeler: ["s"], sure: 10, sahneler: 2, cozunurluk: "720p60", tts: "oto", yayin_turu: "short" }];

/** yanit: yapay zekânın sırayla vereceği yazılar; boşsa hiç yanıt vermez. secim: listeden seçtiği satır. */
function kur({ kv = {}, yanit = [], secim = null } = {}) {
  const store = new Map(Object.entries({ uretim_gecmis: GECMIS, uret_kuyruk: KUYRUK, ...kv }).map(([k, v]) => [k, JSON.stringify(v)])), tg = [], ai = [], secilen = [], runpod = [], yt = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", YOUTUBE_CLIENT_ID: "a", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "c",
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) },
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    const govde = typeof init.body === "string" ? JSON.parse(init.body) : null, j = (x) => Response.json(x);
    if (url.includes("api.telegram.org")) {
      tg.push({ metod: url.split("/").pop(), ...govde });
      for (const t of govde?.reply_markup?.inline_keyboard?.flat() || []) assert.ok(Buffer.byteLength(t.callback_data || "") <= 64, t.callback_data);
      return j({ ok: true, result: { message_id: 900 } });
    }
    if (url.includes("runpod.io")) return runpodTaklit(url, init, runpod, { pods: [] });
    if (url.includes("groq.com")) {
      ai.push(govde);
      if (govde.messages[0].content.startsWith("Topics a Turkish owner")) return secilen.push(govde), secim === null ? j({ error: { message: "rate limit" } }) : j({ choices: [{ message: { content: Array.isArray(secim) ? secim[secilen.length - 1] : secim } }] });
      const y = govde.messages[0].content.startsWith("Sen Mert'in Telegram botundaki") ? yanit.shift() : null;
      return y ? j({ choices: [{ message: { content: y } }] }) : j({ error: { message: "rate limit" } });
    }
    if (url.includes("oauth2.googleapis")) return j({ access_token: "tok" });
    if (url.includes("googleapis.com/youtube") && (init.method || "GET") !== "GET") yt.push(url);
    return j({ items: [] });
  };
  const gonder = async (govde) => {
    const isler = [], ctx = { waitUntil: (p) => void isler.push(p) };
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(govde) }), env, ctx);
    while (isler.length) await isler.shift();
  };
  nesneTaklit(env, { SenaryoYazari, OrtakDeger });
  const kisi = { from: { id: 42 }, chat: { id: 42, type: "private" } }, json = (k) => JSON.parse(store.get(k) || "null");
  const dugmeler = () => tg.flatMap((m) => m.reply_markup?.inline_keyboard?.flat() || []);
  let no = 0;
  return {
    tg, ai, secilen, yt, runpod, json, dugmeler, store,
    son: () => tg.findLast((m) => m.text)?.text || "",
    yaz: (text) => { tg.length = 0; return gonder({ update_id: ++no, message: { message_id: 5 + no, text, date: 1, ...kisi } }); },
    dokun: (data) => { tg.length = 0; return gonder({ update_id: ++no, callback_query: { id: "c", data, from: kisi.from, message: { message_id: 9, chat: kisi.chat } } }); },
    bas: async (ad) => { const t = dugmeler().find((x) => x.text.includes(ad)); assert.ok(t, `${ad}: ${dugmeler().map((x) => x.text)}`); tg.length = 0; await gonder({ update_id: ++no, callback_query: { id: "c", data: t.callback_data, from: kisi.from, message: { message_id: 900, chat: kisi.chat } } }); },
  };
}

test("tanınan söz yapay zekâya sorulmadan düz hâliyle yanıtlanır, sohbete Mert'in yazdığı geçer", async () => {
  const b = kur();
  await b.yaz("sn vido nldu");
  assert.match(b.son(), /Deniz Feneri/);
  assert.equal(b.ai.length, 0);
  const l = b.json("chat:42");
  assert.equal(l.filter((m) => m.role === "user").map((m) => m.parts[0].text).join("|"), "sn vido nldu");
  assert.equal(l.at(-1).yanit, l[0].ts);
  await b.yaz("günaydın müzik sesi çok baskın");
  assert.equal(b.store.get("wiz_muzik").replace(/"/g, ""), "kisik");
});

test("her düğmenin sözünü kod anlar: basınca aynı soru yeniden gelmez, yapay zekâya gerek kalmaz", async () => {
  const YAZAN = /yeni video yap|dikey bir|yatay bir/; // senaryoyu yapay zekâ yazar
  for (const { ad, soz } of niyetler()) {
    const b = kur({ kv: { "asistan_de:k": { asil: "x y", adaylar: [{ ad, soz }] } } });
    await b.dokun("/asistan_de k 0");
    assert.ok(!/^(?:Hangisini|Tam anlayamadım|Bunu mu)/.test(b.son()) || /yayınla$/.test(soz), `${soz}: ${b.son()}`);
    if (!YAZAN.test(soz) && !/yayınla$|kaç para/.test(soz)) assert.equal(b.ai.length, 0, soz);
  }
});

test("iki işe gelen söz sorulur; basılan anlam yapılır, para, silme ve yayın yine kendi düğmesini bekler", async () => {
  const b = kur();
  await b.yaz("at gitsin");
  assert.match(b.son(), /Hangisini/);
  assert.equal(b.ai.length, 0);
  await b.bas("yayınla");
  assert.ok(b.tg.some((m) => m.metod === "editMessageText" && /👉/.test(m.text)));
  assert.equal(b.yt.length + b.runpod.filter((x) => degistiren?.(x)).length, 0);
  await b.yaz("sil");
  await b.bas("Kuyruğu boşalt");
  assert.equal(b.json("uret_kuyruk").length, 1);
  assert.ok(b.dugmeler().some((t) => /İşi Sil/.test(t.text)));
  await b.yaz("sil");
  await b.bas("Hiçbiri");
  assert.match(b.son(), /bir şey yapmadım/);
  // Eski düğme ikinci kez iş yapmaz.
  await b.yaz("göster");
  const eski = b.dugmeler()[0].text;
  for (const k of [...b.store.keys()]) if (k.startsWith("asistan_de:")) b.store.delete(k);
  await b.bas(eski);
  assert.match(b.son(), /eskidi/);
});

test("yapay zekâ yanıt vermeyince en yakın anlamlar sorulur, basılan öğrenilir ve bir daha sorulmaz, 'öyle değil' unutturur", async () => {
  const b = kur(), soz = "şu müzik olayını bi hallet";
  await b.yaz(soz);
  assert.match(b.son(), /istiyorsun/);
  await b.bas("Müziği k");
  const [es] = b.json("asistan_ders").esler;
  assert.equal(es.soz, soz);
  const n = b.ai.length;
  await b.yaz(soz);
  assert.equal(b.ai.length, n, "öğrenilen söz yapay zekâya gitti");
  assert.doesNotMatch(b.son(), /istiyorsun/);
  await b.yaz("öyle değil");
  assert.equal(b.json("asistan_ders").esler?.length || 0, 0);
  assert.match(b.son(), /Yanlış anlamışım/);
  assert.ok(!b.dugmeler().some((t) => t.text.includes("Müziği kıs")), "yanlış çıkan anlam yeniden önerildi");
});

test("sorulan anlam yazıyla da seçilir; birden çok seçenekte 'evet' seçim sayılmaz", async () => {
  const b = kur();
  await b.yaz("göster");
  await b.yaz("ikincisi");
  assert.match(b.tg.map((m) => m.text).join("\n"), /GEÇMİŞ/);
  const c = kur({ yanit: ["Neyi istediğini yazar mısın"] });
  await c.yaz("sil");
  await c.yaz("evet");
  assert.equal(c.json("uret_kuyruk").length, 1);
  assert.ok(!c.dugmeler().some((t) => /İşi Sil/.test(t.text)));
});

test("yapay zekâ da anlamadıysa yanıtın altına en yakın anlamlar düğme olur; anladıysa olmaz", async () => {
  const b = kur({ yanit: ["Ne demek istediğini anlamadım."] });
  await b.yaz("şu müzik olayını bi hallet");
  assert.match(b.son(), /anlamadım[\s\S]*biri mi/);
  assert.ok(b.dugmeler().some((t) => t.callback_data.startsWith("/asistan_de ")));
  const c = kur({ yanit: ["Müzik olayını anlattım işte."] });
  await c.yaz("şu müzik olayını bi hallet");
  assert.ok(!c.dugmeler().some((t) => t.callback_data?.startsWith("/asistan_de ")));
  // Kısa söze soruyla karşılık verdiyse de seçenekler soruyla birlikte gelir.
  const e = kur({ yanit: ["Müzikte neyi değiştireyim?"] });
  await e.yaz("şu müzik olayını bi hallet");
  assert.match(e.son(), /değiştireyim\?[\s\S]*biri mi/);
  assert.ok(e.dugmeler().some((t) => t.callback_data?.startsWith("/asistan_de ")));
});

test("ilk model listede olmayan bir şey yazarsa ya da yakın anlam varken 'hiçbiri' derse ikinci modele sorulur; uzak sözde sorulmaz", async () => {
  const b = kur({ secim: ["cebimizde mangır", "bakiyem ne kadar"] });
  await b.yaz("cebimizde mangır kaldı mıydı");
  assert.match(b.tg.map((m) => m.text).join("\n"), /\$|[Bb]akiye/);
  assert.equal(new Set(b.secilen.map((x) => x.model)).size, 2);
  const c = kur({ secim: ["0", "0"], yanit: ["Peki."] });
  await c.yaz("şunların topunu birden uçuruver");
  assert.equal(c.secilen.length, 1);
  const e = kur({ secim: ["0", "0"], yanit: ["Peki."] });
  await e.yaz("şu müzik olayını bi hallet");
  assert.equal(e.secilen.length, 2);
  assert.ok(!e.dugmeler().some((t) => t.callback_data?.startsWith("/asistan_de ")));
});

test("'öyle demedim' deyince önceki sözün öteki anlamları sorulur; önceki söz yoksa başka türlü yazması istenir, yapay zekâya gidilmez", async () => {
  const b = kur({ yanit: ["Peki, nasıl istersen."], secim: "0" });
  await b.yaz("müzik sesi çok baskın");
  await b.yaz("öyle demedim ya");
  assert.match(b.son(), /Bunlardan biri mi/);
  assert.ok(b.dugmeler().some((t) => t.callback_data?.startsWith("/asistan_de ")) && !b.dugmeler().some((t) => /Müziği kıs/.test(t.text)));
  const c = kur({ yanit: ["Peki, nasıl istersen."] });
  await c.yaz("anlamadın beni");
  assert.match(c.son(), /başka türlü yaz/);
  assert.equal(b.ai.length + c.ai.length, 0);
  // Düzeltmenin yanında yeni istek varsa onu okuyan modele gider.
  const e = kur({ yanit: ["Tamam, kediyi siyah yaparım."] });
  await e.yaz("öyle değil kedi siyah olsun");
  assert.match(e.son(), /siyah/);
});

test("yarım yazılan tek söz de anlaşılır, silen ya da yayınlayan tahmin sorulur", async () => {
  const b = kur();
  await b.yaz("bakiy");
  assert.match(b.tg.map((m) => m.text).join("\n"), /\$|[Bb]akiye/);
  await b.yaz("müziksiz");
  assert.equal(b.ai.length, 0);
  assert.ok(!b.store.has("wiz_muzik"));
  await b.bas("Müziği kapat");
  assert.equal(b.store.get("wiz_muzik").replace(/"/g, ""), "yok");
});

test("yapay zekâ yokken bilinen sorunun yanıtı bilgi defterinden gelir, hikâye kaybolmaz, uzak söz uydurulmaz", async () => {
  const b = kur();
  await b.yaz("neden izlenmiyoruz");
  assert.match(b.son(), /ilk saniye/);
  await b.yaz("uzayda yalnız kalan astronot yapsana");
  assert.ok(b.dugmeler().some((t) => t.callback_data?.startsWith("/asistan_yap")));
  await b.yaz("bisikletimi boyat şunu iyi geceler");
  assert.ok(!b.dugmeler().some((t) => t.callback_data?.startsWith("/asistan_de ")));
});

test("kodun tanımadığı kısa sözün anlamı listeden seçtirilir, işi kod yapar; iki kez aynı seçilen söz bir daha sorulmaz", async () => {
  const b = kur({ secim: "bakiyem ne kadar" });
  for (const n of [1, 2, 2]) {
    await b.yaz("cebimizde mangır kaldı mıydı");
    assert.match(b.tg.map((m) => m.text).join("\n"), /\$|[Bb]akiye/);
    assert.equal(b.secilen.length, n);
  }
  assert.equal(b.ai.length, b.secilen.length, "uzun sohbet çağrısı yapıldı");
  await b.yaz("öyle değil");
  await b.yaz("cebimizde mangır kaldı mıydı");
  assert.equal(b.secilen.length, 2, "düzeltilen seçim yinelendi");
  // Para, silme ve yayın seçilse de düğmesini bekler.
  const c = kur({ secim: "Kuyruğu boşalt." });
  await c.yaz("şunların topunu birden uçuruver");
  await c.bas("Kuyruğu boşalt");
  assert.equal(c.json("uret_kuyruk").length, 1);
  assert.ok(c.dugmeler().some((t) => /İşi Sil/.test(t.text)));
  // Ayarı değiştiren ya da kuyruğa iş ekleyen seçim sorulur; basılınca yapılır ve öğrenilir.
  const m = kur({ secim: "müziği kapat", kv: { wiz_muzik: "normal" } });
  await m.yaz("şu tıngırtıyı istemiyom artık");
  assert.equal(m.json("wiz_muzik"), "normal");
  assert.match(m.dugmeler()[0].callback_data, /^\/asistan_de /);
  await m.bas("üziği kapat");
  assert.notEqual(m.store.get("wiz_muzik"), JSON.stringify("normal"));
  assert.equal(m.tg.filter((x) => x.metod === "sendChatAction").length, 1, "basılan söz baştan sona bir kez okunur");
  const a = kur({ secim: "son videoyu baştan üret" });
  await a.yaz("şunu bidaha elden geçiriver");
  assert.equal(a.json("uret_kuyruk").length, 1);
  // Neden diye sorana emir seçilmez, sohbet yanıtlar; kodun yakın bulduklarından hiçbiri seçilmediyse de sorulur.
  const n = kur({ secim: "podu (makineyi, sunucuyu, vds'yi) kapat", yanit: ["İş bitince para yazmasın diye."] });
  await n.yaz("o aleti niye hep kapatıyosun ki");
  assert.match(n.son(), /para yazmasın/);
  const f = kur({ secim: "son videoyu sil" });
  await f.yaz("alttaki yazıları kaldır gitsin");
  assert.deepEqual(f.dugmeler().slice(0, 2).map((t) => t.text), ["🗑 Son videoyu sil", "🚫 Altyazıyı kapat"]);
  // Hiçbiri (0), hikâye ve uzun söz sohbete gider.
  const d = kur({ secim: "0", yanit: ["Buradayım.", "Olur.", "Tamam."] });
  await d.yaz("canım pizza istiyo");
  assert.match(d.son(), /Buradayım/);
  assert.equal(d.secilen.length, 1);
  await d.yaz("kedi ile köpek kavga etsin");
  assert.equal(d.secilen.length, 1);
});

test("kodun yakın bulmadığı anlamı iki model ayrı ayrı söylemezse yapılmaz, sorulur; videoya kusur yazan anlam hep sorulur", async () => {
  const OTOPILOT = "otopilot açık mı, kendi kendine video yapıyor mu";
  const b = kur({ secim: [OTOPILOT, "0"] });
  await b.yaz("yavaşsın bugün");
  assert.deepEqual(b.dugmeler().map((t) => t.text), ["✈️ Otopilot açık mı", "Hiçbiri"]);
  assert.match(b.son(), /Bunu mu istiyorsun/);
  const c = kur({ secim: [OTOPILOT, "son video kaç izlendi"] });
  await c.yaz("yavaşsın bugün");
  assert.deepEqual([c.dugmeler()[0].text, c.dugmeler().length], ["✈️ Otopilot açık mı", 3]);
  const d = kur({ secim: OTOPILOT });
  await d.yaz("yavaşsın bugün");
  assert.match(d.son(), /[Oo]topilot/);
  assert.equal(d.secilen.length, 2);
  // Sohbet sözünün düğmesi olmaz: modeller ayrılırsa sohbet yanıtlar.
  const e = kur({ secim: ["canı sıkkın, üzgün, yorgun", "0"], yanit: ["Buradayım."] });
  await e.yaz("yavaşsın bugün");
  assert.match(e.son(), /Buradayım/);
  // Kusur kaydı modelin seçimiyle yazılmaz.
  const k = kur({ secim: "konuşurken ağzı oynamıyor, ses görüntüyle uyuşmuyor, önce ya da geç geliyor" });
  await k.yaz("sesi kulağımı tırmalıyo");
  assert.ok(k.dugmeler().some((t) => /Ağız sese uymuyor/.test(t.text)));
  assert.doesNotMatch(k.tg.map((m) => m.text || "").join("\n"), /KAYDETTİM/);
  // Ayrıntısı olan istek düğmeye çevrilip ayrıntısını yitirmez.
  const v = kur({ secim: "yeni video yap", yanit: ["Tavşanlı bir hikâye yazayım mı?"] });
  await v.yaz("tavşanlı olsun");
  assert.match(v.son(), /Tavşanlı/);
});

test("yazım hatası düzelince kodun tanıdığı söz yapay zekâsız yapılır; harfi tahmin edilen iş önce sorulur, basınca yapılır", async () => {
  const b = kur();
  await b.yaz("müziği kpaat");
  assert.equal(b.store.get("wiz_muzik").replace(/"/g, ""), "yok");
  await b.yaz("bakiyye ne kadar");
  assert.match(b.son(), /\$|[Bb]akiye/);
  await b.yaz("altyazıyı kapst");
  assert.match(b.son(), /Hangisini/);
  assert.ok(!b.store.has("wiz_altyazi"), "sorulmadan ayar değişmez");
  await b.bas("Altyazıyı kapat");
  assert.equal(b.store.get("wiz_altyazi").replace(/"/g, ""), "yok");
  assert.equal(b.ai.length, 0);
});
