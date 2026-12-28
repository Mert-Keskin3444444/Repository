// Yorumlar: yalnız yanıt bekleyen yorum gelir, görülmeyen taslak gönderilmez, giden iki kez gitmez, izleyicinin isteği deftere düşer.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { yorumZamanlayici } from "../video/telegram/yorum.js";
import { nesneTaklit } from "./nesne_taklit.mjs";

const { default: worker, SenaryoYazari } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const YANIT = { c1: "Köprüdeki o an bizi de çok uğraştırdı, fark etmene sevindik!", c2: "Haklısın, sonu biraz hızlı bitti.", c3: "Denizaltı fikri çok güzel!" };
const ISTEK = "Fırtınada batan denizaltısından kurtulmaya çalışan yaşlı bir kaptan son hava tüpünü arar";
const GUN = 86400000;

const yorum = (id, metin, { kim = "izleyici", yanitlayan = [], toplam = yanitlayan.length, gun = 0, video = "v1" } = {}) => ({
  snippet: { videoId: video, totalReplyCount: toplam, topLevelComment: { id, snippet: { authorDisplayName: `<${kim}>`, authorChannelId: { value: kim }, textOriginal: metin, publishedAt: new Date(Date.now() - gun * GUN).toISOString() } } },
  replies: { comments: yanitlayan.map((k) => ({ snippet: { authorChannelId: { value: k } } })) },
});
const UC = () => [yorum("c1", "Köprü sahnesi <harika>"), yorum("c2", "Sonu çok hızlı bitti"), yorum("c3", "Denizaltı videosu da yapın")];
/** Yapay zekânın yanıtı: istekteki her yoruma, yorumun metnine göre. */
const YAZ = (istek) => ({
  yanitlar: [...istek.matchAll(/^\{"no":(\d+).*?"yorum":"(.*)"\}$/gm)].map(([, no, metin]) => ({ no: Number(no), yanit: /Köprü/.test(metin) ? YANIT.c1 : /Sonu/.test(metin) ? YANIT.c2 : /Denizaltı/.test(metin) ? YANIT.c3 : /küfür/.test(metin) ? "" : "Bunu duymak güzel!", istek: /Denizaltı/.test(metin) ? ISTEK : "" })),
});

function kur({ yorumlar = UC(), yaz = YAZ, kv = {}, bagli = true } = {}) {
  const store = new Map(Object.entries(kv)), tg = [], giden = [], istekler = [], yazar = [];
  const b = { yorumlar, yaz, hata: {}, kopan: {}, altinda: {}, arada: {} };
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", ...(bagli ? { YOUTUBE_CLIENT_ID: "a", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "c" } : {}),
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) },
  };
  env.YAZAR = nesneTaklit(SenaryoYazari, env);
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (url.includes("api.telegram.org")) tg.push({ yol: url.split("/").pop(), ...JSON.parse(init.body || "{}") });
    else if (url.includes("oauth2")) return Response.json({ access_token: "tok" });
    else if (url.includes("groq.com")) {
      const g = JSON.parse(init.body).messages.map((m) => m.content).join("\n");
      istekler.push(g);
      await b.arada.yaz?.();
      return Response.json({ choices: [{ message: { content: JSON.stringify(b.yaz(g) ?? "yok") } }] });
    } else if (url.includes("/channels")) return Response.json({ items: [{ id: "KANAL", snippet: { title: "Mert Studio" }, statistics: {}, contentDetails: {} }] });
    else if (url.includes("commentThreads")) return Response.json(b.yorumlar ? { items: b.yorumlar } : { error: { message: "quota <exceeded>" } });
    else if (url.includes("/comments?") && !init.body) {
      const id = new URL(url).searchParams.get("parentId");
      if (b.altinda[id] === null) throw new TypeError("Network connection lost.");
      return Response.json({ items: (b.altinda[id] || []).map((k) => ({ snippet: { authorChannelId: { value: k } } })) });
    } else if (url.includes("/comments?")) {
      const s = JSON.parse(init.body).snippet;
      if (b.hata[s.parentId]) return Response.json({ error: { code: 403, message: b.hata[s.parentId] } }, { status: 403 });
      await b.arada.gonder?.(s.parentId);
      if (b.kopan[s.parentId]) throw new DOMException("The operation was aborted due to timeout", "TimeoutError");
      giden.push([s.parentId, s.textOriginal]);
      return Response.json({ id: `y${giden.length}` });
    } else if (url.includes("/videos?")) return Response.json({ items: [{ id: "v1", snippet: { title: "Köprüdeki Son Adım" } }] });
    return Response.json({ ok: true, result: { message_id: 9 } });
  };
  const yolla = async (govde) => {
    let p;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(govde) }), env, { waitUntil: (x) => (p = x) });
    await p;
  };
  const son = () => tg.filter((m) => m.text).at(-1);
  const kvGet = async (_e, k, v = null, tur) => (await env.CHAT_MEMORY.get(k, tur)) ?? v;
  return Object.assign(b, {
    store, tg, giden, istekler, son, yazar,
    dokun: (data) => yolla({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    yanitla: async (text) => { await yolla({ update_id: Math.random(), message: { message_id: 8, text, from: { id: 42 }, chat: { id: 42 }, reply_to_message: { text: son().text } } }); await env.YAZAR.calistir(); },
    tus: (ad) => (son().reply_markup?.inline_keyboard || []).flat().find((t) => t.text.includes(ad))?.callback_data,
    aksam: async () => { await env.YAZAR.get(env.YAZAR.idFromName("yorum")).fetch("https://yazar/", { method: "POST", body: JSON.stringify({ yorum: true }) }); await env.YAZAR.calistir(); },
    kayit: () => JSON.parse(store.get("yorum_taslak")),
    o: { env, chatId: 42, messageId: null, a: { kvGet, yazaraVer: async (_e, ad, is) => (yazar.push([ad, is]), true) } },
  });
}

test("yanıt bekleyenler videosu ve hazır yanıtıyla tek ekranda; kanalın yanıtladığı, oy, simge ve eski yorum gelmez", async () => {
  const b = kur({ yorumlar: [yorum("k1", "Sizce ne yapsın?", { kim: "KANAL" }), yorum("k2", "Yanıtlandı bile", { yanitlayan: ["ali", "KANAL"] }), yorum("k3", "A"), yorum("k4", "❤️🔥"), yorum("k5", "Geçen yılın yorumu", { gun: 40 }), ...UC(), yorum("c4", "Eline sağlık", { yanitlayan: ["ali"] }), yorum("c5", "küfür küfür"), yorum("c6", "Altıncı yorum")] });
  await b.dokun("/yorumlar");
  const t = b.son().text;
  assert.match(t, /6 yanıt bekliyor/);
  assert.match(t, /<b>1\. &lt;izleyici&gt;<\/b> • <i>Köprüdeki Son Adım<\/i>\nKöprü sahnesi &lt;harika&gt;\n✍️ <i>Köprüdeki o an/);
  assert.match(t, /küfür küfür\n✍️ Buna sen yaz/);
  assert.match(t, /sıradaki 1 yorum gelir/);
  for (const yok of ["Sizce", "Yanıtlandı", "❤️", "Geçen yılın", "Altıncı"]) assert.ok(!t.includes(yok), yok);
  assert.equal(b.istekler.length, 1, "beş yorum tek istekte yazılır");
  assert.match(b.istekler[0], /"video":"Köprüdeki Son Adım"/);
  assert.equal(b.giden.length, 0);
  await b.dokun("/yorumlar");
  assert.equal(b.istekler.length, 1, "yazılmış taslak ve bilerek boş bırakılan yeniden sorulmaz");
});

test("hepsi tek dokunuşla gider, giden bir daha çıkmaz; listesi değişmiş eski ekran göndermez", async () => {
  const b = kur();
  await b.dokun("/yorumlar");
  const eski = b.tus("3 Yanıtı da Gönder");
  b.yorumlar = [yorum("c9", "Yeni gelen"), ...UC()];
  await b.dokun("/yorumlar");
  await b.dokun(eski);
  assert.match(b.son().text, /Liste değişmiş[^]*Yeni gelen/);
  assert.equal(b.giden.length, 0);
  await b.dokun(b.tus("4 Yanıtı da Gönder"));
  assert.deepEqual(b.giden, [["c9", "Bunu duymak güzel!"], ["c1", YANIT.c1], ["c2", YANIT.c2], ["c3", YANIT.c3]]);
  assert.match(b.son().text, /✅ 4 yanıt YouTube'da[^]*Yanıt bekleyen yorum yok/);
  await b.dokun("/yorumlar"); // YouTube yanıtı listeye geç koyar
  assert.match(b.son().text, /Yanıt bekleyen yorum yok/);
});

test("gönderilemeyen yanıtın taslağı durur, nedeni yazılır, yeniden denenir", async () => {
  const b = kur();
  b.hata = { c2: "comments <disabled>" };
  await b.dokun("/yorumlar");
  await b.dokun(b.tus("3 Yanıtı da Gönder"));
  assert.match(b.son().text, /✅ 2 yanıt YouTube'da\.\n❌ Yanıt gönderilemedi: comments &lt;disabled&gt;/);
  assert.deepEqual(b.kayit().liste.map((y) => y.id), ["c2"]);
  b.hata = {};
  await b.dokun(b.tus("✅ Yanıtı Gönder"));
  assert.deepEqual(b.giden.map(([id]) => id), ["c1", "c3", "c2"]);
});

test("yanıt gelmeden kopan gönderim: YouTube'a bakılır, yazılmışsa bir daha gitmez, bakılamıyorsa gönderilmez", async () => {
  const b = kur();
  b.kopan = { c1: true, c2: true };
  b.altinda = { c1: ["ali", "KANAL"], c2: null }; // c1 yazılmış ama yanıtı bize ulaşmamış, c2 bilinmiyor
  await b.dokun("/yorumlar");
  await b.dokun(b.tus("3 Yanıtı da Gönder"));
  assert.match(b.son().text, /✅ 2 yanıt YouTube'da\.\n❌ Yanıt gönderilemedi: [^\n]+\nYeniden gönderirsen önce YouTube'a bakarım/);
  assert.deepEqual([b.kayit().liste.map((y) => y.id), b.giden.map(([id]) => id)], [["c2"], ["c3"]]);
  b.kopan = {};
  await b.dokun("/yorumlar"); // yenilenince de unutulmaz
  await b.dokun(b.tus("✅ Yanıtı Gönder"));
  assert.deepEqual([b.kayit().liste.length, b.giden.length], [1, 1]);
  b.altinda = { c2: ["KANAL"] };
  await b.dokun(b.tus("✅ Yanıtı Gönder"));
  assert.match(b.son().text, /YouTube'da[^]*Yanıt bekleyen yorum yok/);
  assert.equal(b.giden.length, 1);
});

test("liste yenilenirken ya da başka yanıt yazılırken gönderilen yorum geri gelmez", async () => {
  const b = kur();
  await b.dokun("/yorumlar");
  b.yorumlar = [yorum("c9", "Yeni gelen"), ...UC()];
  b.arada.yaz = async () => { b.arada = {}; await b.dokun("/yorum"); await b.dokun(b.tus("3 Yanıtı da Gönder")); };
  await b.dokun("/yorumlar"); // eski liste okunmuş, yapay zekâ beklenirken üçü gitti
  assert.deepEqual([b.giden.length, b.kayit().liste.map((y) => y.id), b.kayit().biten], [3, ["c9"], ["c1", "c2", "c3"]]);

  const c = kur();
  await c.dokun("/yorumlar");
  c.arada.yaz = async () => { c.arada = {}; await c.dokun("/yorum ac c1"); await c.dokun(c.tus("✅ Gönder")); };
  c.yaz = () => ({ yanitlar: [{ no: 1, yanit: "Bambaşka bir yanıt", istek: "" }] });
  await c.dokun("/yorum baska c1");
  assert.match(c.son().text, /artık listede değil/);
  assert.deepEqual([c.kayit().liste.map((y) => y.id), c.kayit().biten], [["c2", "c3"], ["c1"]]);

  const d = kur(); // gönderim sürerken yenilenen liste, yoldakini bekliyor göstermez
  await d.dokun("/yorumlar");
  const hepsi = d.tus("3 Yanıtı da Gönder");
  d.arada.gonder = async (id) => { if (id === "c2") { await d.dokun("/yorumlar"); assert.match(d.son().text, /Yanıt bekleyen yorum yok/); } };
  await d.dokun(hepsi);
  assert.deepEqual([d.giden.length, d.kayit().liste, d.kayit().yolda], [3, [], {}]);
});

test("kalabalık yorumda kanalın yanıtı aranır: YouTube listede yalnız birkaç yanıtı verir", async () => {
  const b = kur({ yorumlar: [yorum("c1", "Köprü sahnesi", { yanitlayan: ["ali"], toplam: 9 }), yorum("c2", "Sonu çok hızlı bitti", { yanitlayan: ["ali"], toplam: 7 })] });
  b.altinda = { c1: ["ali", "KANAL"], c2: ["ali"] };
  await b.dokun("/yorumlar");
  assert.deepEqual(b.kayit().liste.map((y) => y.id), ["c2"]);
});

test("tek yorum: başka yanıt, kendi yanıtı, geçme; değişmiş taslağın eski düğmesi göndermez", async () => {
  const b = kur();
  await b.dokun("/yorumlar");
  await b.dokun("/yorum ac c1");
  const eski = b.tus("✅ Gönder");
  b.yaz = () => ({ yanitlar: [{ no: 1, yanit: "Köprüyü bir hafta bekledik desek?", istek: "" }] });
  await b.dokun(b.tus("Başka Yanıt"));
  assert.match(b.son().text, /bir hafta bekledik/);
  assert.match(b.istekler.at(-1), /Şu yanıt beğenilmedi[^]*uğraştırdı/);
  await b.dokun(eski);
  assert.match(b.son().text, /göndermedim[^]*bir hafta bekledik/);
  assert.equal(b.giden.length, 0);
  await b.dokun(b.tus("✅ Gönder"));
  assert.deepEqual(b.giden, [["c1", "Köprüyü bir hafta bekledik desek?"]]);

  await b.dokun("/yorum yaz c2");
  assert.ok(b.son().reply_markup.force_reply);
  await b.yanitla("Sonraki daha uzun olacak 🙂");
  assert.deepEqual(b.giden[1], ["c2", "Sonraki daha uzun olacak 🙂"]);
  await b.dokun("/yorum gec c3");
  await b.dokun("/yorumlar");
  assert.match(b.son().text, /Yanıt bekleyen yorum yok/);
  await b.dokun(eski);
  assert.match(b.son().text, /artık listede değil/);
  assert.equal(b.giden.length, 2);
});

test("izleyicinin istediği video fikir defterine eklenir, yanıtı bekler", async () => {
  const b = kur();
  await b.dokun("/yorumlar");
  assert.match(b.son().text, /💡 Bir video istiyor/);
  await b.dokun(b.tus("💡 3"));
  assert.match(b.son().text, /İstediği video<\/b>\nFırtınada batan/);
  await b.dokun(b.tus("Fikir Defterine"));
  assert.match(b.son().text, /1\. sıraya eklendi/);
  assert.equal(JSON.parse(b.store.get("fikirler"))[0].metin, ISTEK);
  assert.equal(b.kayit().liste.length, 3);
});

test("bağlantı ya da ad içeren taslak konmaz; yapay zekâ susarsa yorumlar yine görünür, sonra yeniden yazılır", async () => {
  const b = kur({ yaz: () => ({ yanitlar: [{ no: 1, yanit: "Şuna bak: https://x.y", istek: "" }, { no: 2, yanit: "@hesap yazın", istek: "" }, { no: 3, yanit: "a".repeat(400), istek: "" }] }) });
  await b.dokun("/yorumlar");
  assert.equal(b.son().text.match(/Buna sen yaz/g).length, 3);
  assert.equal(b.tus("Gönder"), undefined);
  const c = kur({ yaz: () => null });
  await c.dokun("/yorumlar");
  assert.match(c.son().text, /Köprü sahnesi[^]*Buna sen yaz/);
  c.yaz = YAZ;
  await c.dokun("/yorumlar");
  assert.match(c.son().text, /uğraştırdı/);
});

test("YouTube bağlı değilse ya da yorumları vermezse neden yazılır; eski düğmeler listeyi açar", async () => {
  const b = kur({ bagli: false });
  await b.dokun("/yorumlar");
  assert.match(b.son().text, /bağlantısı eksik/);
  assert.equal(b.tus("Bağla"), "/youtube_bagla");
  const c = kur({ yorumlar: null });
  await c.dokun("/yorumlar");
  assert.match(c.son().text, /okunamadı: quota &lt;exceeded&gt;/);
  const d = kur();
  await d.dokun("/yorum_gonder k1");
  assert.match(d.son().text, /3 yanıt bekliyor/);
  assert.equal(d.giden.length, 0);
});

test("akşam haberi yalnız yeni yorum varsa, günde bir ve yazarda; kapatılınca gelmez", async (t) => {
  const b = kur();
  await b.aksam();
  assert.match(b.son().text, /YENİ YORUMLARIN VAR[^]*3 yanıt bekliyor/);
  assert.equal(b.son().yol, "sendMessage");
  const n = b.tg.length;
  await b.aksam();
  assert.equal(b.tg.length, n, "aynı yorumlar ikinci akşam yeniden gelmez");

  t.mock.timers.enable({ apis: ["Date"], now: Date.parse("2027-01-05T15:59:00Z") });
  await yorumZamanlayici(b.o);
  t.mock.timers.setTime(Date.parse("2027-01-05T16:05:00Z")); // İstanbul 19:05
  await yorumZamanlayici(b.o);
  assert.deepEqual(b.yazar, [["yorum", { yorum: true }]]);
  b.store.set("yorum_gun", "2027-01-05");
  await yorumZamanlayici(b.o);
  b.store.delete("yorum_gun");
  await b.dokun("/yorum haber kapat");
  assert.match(b.son().text, /haber vermem/);
  await yorumZamanlayici(b.o);
  assert.equal(b.yazar.length, 1);
  await b.dokun("/yorum haber ac");
  assert.equal(b.store.has("yorum_kapali"), false);
});
