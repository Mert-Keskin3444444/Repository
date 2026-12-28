// Oynatma listeleri: dizinin bölümleri sırayla, aynı tarz tek listede; aynı video iki kez girmez, Mert'in sildiği liste geri gelmez.
import assert from "node:assert/strict";
import { test } from "node:test";
import { listeKomutu, listeleriTamamla, listeSiraya, listeZamanlayici } from "../video/telegram/oynatma.js";
import { gecmisDurumu } from "../video/telegram/panel.js";

const vid = (n) => `video_____${n}`;
const kayit = (n, ek = {}) => ({ id: `g${n}`, baslik: `V${n}`, videoId: vid(n), durum: "yayinda", ts: n, ...ek });
const bolum = (n, no) => kayit(n, { tarz: "pixar", dizi: { id: "d1", bolum: no } });

function kur({ gecmis = [], kv = {}, eldeki = [] } = {}) {
  const store = new Map(Object.entries({ uretim_gecmis: gecmis, diziler: [{ id: "d1", ad: "Fener <Bekçisi>" }], ...kv }).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const b = { store, eldeki, kurulan: [], eklenen: [], tg: [], yazar: [], hata: {} };
  const env = { TELEGRAM_BOT_TOKEN: "T", CHAT_MEMORY: { put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) } };
  globalThis.fetch = async (url, init) => {
    url = String(url);
    const govde = init.body && JSON.parse(init.body);
    if (url.includes("playlists?") && !govde) return Response.json({ items: b.eldeki });
    if (url.includes("playlists?")) return b.kurulan.push(govde), Response.json({ id: `PL${b.kurulan.length}` });
    const v = govde.snippet.resourceId.videoId;
    if (b.hata[v]) return Response.json({ error: { message: "x", errors: [{ reason: b.hata[v] }] } }, { status: 404 });
    b.eklenen.push([govde.snippet.playlistId, v]);
    return Response.json({ id: "i" });
  };
  b.o = {
    env, chatId: 42, messageId: null,
    a: {
      TARZLAR: { pixar: { ad: "🎈 Animasyon" }, doga: { ad: "🌍 Doğa Belgeseli" } },
      kvGet: async (_e, k, v = null, tur) => { const x = store.get(k); return x === undefined ? v : tur === "json" ? JSON.parse(x) : x; },
      ytAccessToken: async () => "tok", tgCall: async (_t, _m, g) => (b.tg.push(g), { ok: true }), yazaraVer: async (_e, ad, is) => (b.yazar.push([ad, is]), false),
    },
  };
  b.json = (k) => JSON.parse(store.get(k) || "null");
  b.vaktiGelsin = () => b.store.set("liste_sira", JSON.stringify(b.json("liste_sira").map((x) => ({ ...x, bekle: 1 }))));
  b.sira = () => b.json("liste_sira").map((x) => x.id);
  b.yayinda = async (...n) => { for (const x of n) await listeSiraya(b.o, vid(x)); await listeZamanlayici(b.o); };
  return b;
}

test("ikinci bölümde dizinin listesi kurulur, bölümler sırasıyla girer; sonraki sona eklenir", async () => {
  const b = kur({ gecmis: [bolum(1, 1)] });
  await b.yayinda(1);
  assert.deepEqual([b.kurulan.length, b.json("liste_sira")], [0, []]);
  b.store.set("uretim_gecmis", JSON.stringify([bolum(3, 1), bolum(2, 2), kayit(9, { tarz: "doga" }), { ...bolum(8, 3), durum: "onay" }]));
  await b.yayinda(2);
  assert.deepEqual([b.kurulan[0].snippet.title, b.kurulan[0].status.privacyStatus], ["Fener Bekçisi", "public"]);
  assert.deepEqual(b.eklenen, [["PL1", vid(3)], ["PL1", vid(2)]]);
  assert.match(b.tg[0].text, /İLK OYNATMA LİSTEN[^]*Fener Bekçisi<\/b> • 2 video/);
  b.store.set("uretim_gecmis", JSON.stringify([bolum(3, 1), bolum(2, 2), bolum(8, 3)]));
  await b.yayinda(8, 2);
  assert.deepEqual([b.eklenen.length, b.eklenen[2], b.kurulan.length, b.tg.length], [3, ["PL1", vid(8)], 1, 1]);
});

test("aynı tarz tek listede; kanalda aynı adlı liste varsa o kullanılır, uzun geçmiş turlara bölünür", async () => {
  const b = kur({ gecmis: Array.from({ length: 30 }, (_, i) => kayit(i + 10, { tarz: "doga" })), eldeki: [{ id: "ESKI", snippet: { title: "🌍 Doğa Belgeseli" } }] });
  await b.yayinda(39);
  assert.deepEqual([b.kurulan.length, b.eklenen.length, b.eklenen[0], b.sira()], [0, 10, ["ESKI", vid(20)], [vid(39)]]);
  await listeZamanlayici(b.o);
  assert.deepEqual([b.eklenen.length, b.eklenen.at(-1)[1], b.json("liste_sira")], [20, vid(39), []]);
  assert.deepEqual(b.yazar, [["liste", { liste: true }], ["liste", { liste: true }]]);
});

test("silinen video atlanır, hak dolunca kalan bekler, Mert'in sildiği liste yeniden kurulmaz", async () => {
  const gecmis = [1, 2, 3].map((n) => kayit(n, { tarz: "doga" })), b = kur({ gecmis });
  b.hata = { [vid(1)]: "videoNotFound", [vid(3)]: "quotaExceeded" };
  await b.yayinda(3);
  assert.deepEqual([b.eklenen.map((x) => x[1]), b.sira()], [[vid(2)], [vid(3)]]);
  await listeZamanlayici(b.o);
  assert.equal(b.yazar.length, 1, "YouTube geri çevirince her turda denenmez");
  b.vaktiGelsin();
  b.hata = { [vid(3)]: "playlistNotFound" };
  await listeleriTamamla(b.o);
  assert.deepEqual([b.json("listeler")["tarz:doga"].silindi, b.json("liste_sira")], [true, []]);
  b.hata = {};
  b.store.set("uretim_gecmis", JSON.stringify([...gecmis, kayit(4, { tarz: "doga" })]));
  await b.yayinda(4);
  assert.deepEqual([b.kurulan.length, b.eklenen.length], [1, 1]);
  await listeKomutu("/listeler", ["/listeler"], b.o);
  assert.match(b.tg.at(-1).text, /Henüz liste yok/);

  const c = kur({ gecmis });
  c.hata = { [vid(1)]: "forbidden" };
  await c.yayinda(3);
  for (const kalan of [1, 1, 0]) {
    c.vaktiGelsin();
    await listeZamanlayici(c.o);
    assert.equal(c.sira().length, kalan);
  }
  assert.deepEqual([c.kurulan.length, c.json("listeler")["tarz:doga"].videolar], [1, []]);
});

test("video herkese açılınca sıraya girer; kapatılınca girmez, ekranda listeler görünür", async () => {
  const b = kur({ gecmis: [{ ...kayit(1, { tarz: "doga" }), durum: "onay" }, kayit(2, { tarz: "doga" })], kv: { listeler: { "tarz:pixar": { id: "PL9", ad: "🎈 <A>", videolar: ["x"] } } } });
  await gecmisDurumu(b.o, vid(1), "yayinda");
  assert.deepEqual([b.sira(), b.json("ceviri_sira")[0].id], [[vid(1)], vid(1)]);
  await listeKomutu("/listeler", ["/listeler", "kapat"], b.o);
  assert.match(b.tg.at(-1).text, /list=PL9">🎈 &lt;A&gt;<\/a> • 1 video[^]*eklemiyorum/);
  await listeSiraya(b.o, vid(2));
  await listeZamanlayici(b.o);
  assert.deepEqual([b.sira().length, b.yazar.length], [1, 0]);
  await listeKomutu("/listeler", ["/listeler", "ac"], b.o);
  assert.equal(b.store.has("liste_kapali"), false);
});
