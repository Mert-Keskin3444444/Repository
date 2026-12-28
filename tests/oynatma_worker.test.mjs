// Oynatma listeleri: dizinin bölümleri sırayla, aynı tarz tek listede; aynı video iki kez girmez, Mert'in sildiği liste geri gelmez. YouTube aynı videoyu ikinci kez kabul eder.
import assert from "node:assert/strict";
import { test } from "node:test";
import { listeKomutu, listeleriTamamla, listeSiraya, listeZamanlayici } from "../video/telegram/oynatma.js";
import { gecmisDurumu } from "../video/telegram/panel.js";

const vid = (n) => `video_____${n}`;
const kayit = (n, ek = {}) => ({ id: `g${n}`, baslik: `V${n}`, videoId: vid(n), durum: "yayinda", ts: n, ...ek });
const bolum = (n, no) => kayit(n, { tarz: "pixar", dizi: { id: "d1", bolum: no } });

function kur({ gecmis = [], kv = {}, eldeki = [] } = {}) {
  const store = new Map(Object.entries({ uretim_gecmis: gecmis, diziler: [{ id: "d1", ad: "Fener <Bekçisi>" }], ...kv }).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const b = { store, eldeki, kurulan: [], eklenen: [], tg: [], yazar: [], hata: {}, icinde: {}, okunan: 0, okuma: null, kopuk: "" }; // icinde: YouTube'daki listeler
  const env = { TELEGRAM_BOT_TOKEN: "T", CHAT_MEMORY: { put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) } };
  globalThis.fetch = async (url, init) => {
    url = String(url);
    const govde = init.body && JSON.parse(init.body);
    if (url.includes("playlists?") && !govde) return Response.json({ items: b.eldeki });
    if (url.includes("playlists?")) return b.kurulan.push(govde), Response.json({ id: `PL${b.kurulan.length}` });
    if (!govde) {
      const u = new URL(url), id = u.searchParams.get("playlistId"), bas = Number(u.searchParams.get("pageToken") || 0), hepsi = b.icinde[id] || [];
      b.okunan++;
      if (b.okuma) return Response.json({ error: { message: "x", errors: [{ reason: b.okuma }] } }, { status: 404 });
      return Response.json({ items: hepsi.slice(bas, bas + 50).map((videoId) => ({ contentDetails: { videoId } })), ...(hepsi.length > bas + 50 ? { nextPageToken: String(bas + 50) } : {}) });
    }
    const v = govde.snippet.resourceId.videoId;
    if (b.hata[v]) return Response.json({ error: { message: "x", errors: [{ reason: b.hata[v] }] } }, { status: 404 });
    b.eklenen.push([govde.snippet.playlistId, v]);
    (b.icinde[govde.snippet.playlistId] ||= []).push(v);
    if (b.kopuk === v) throw new Error("fetch failed"); // YouTube ekledi, yanıtı bize ulaşmadı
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

test("listede duran video ikinci kez eklenmez: dolu liste, kopan yanıt, kaydedilmeden yeniden başlayan yazar", async () => {
  const gecmis = [1, 2, 3].map((n) => kayit(n, { tarz: "doga" })), ESKI = { id: "ESKI", snippet: { title: "🌍 Doğa Belgeseli" } };
  const tekrarsiz = (b, id) => assert.equal(new Set(b.icinde[id]).size, b.icinde[id].length);
  // Kanaldaki aynı adlı liste: ikinci sayfasında bizim videomuz var
  const b = kur({ gecmis, eldeki: [ESKI] });
  b.icinde.ESKI = [...Array.from({ length: 60 }, (_, i) => `baska${i}`), vid(1)];
  await b.yayinda(3);
  assert.deepEqual([b.eklenen.map((x) => x[1]), b.okunan], [[vid(2), vid(3)], 2]);
  // Eklendi ama yanıtı koptu
  const c = kur({ gecmis });
  c.kopuk = vid(2);
  await c.yayinda(3);
  assert.deepEqual(c.sira(), [vid(3)]);
  c.kopuk = "";
  c.vaktiGelsin();
  await listeZamanlayici(c.o);
  assert.deepEqual([c.icinde.PL1, c.sira()], [[vid(1), vid(2), vid(3)], []]);
  // Yazar listeyi doldurdu, kaydetmeden yeniden başladı
  const d = kur({ gecmis });
  await d.yayinda(3);
  d.store.delete("listeler");
  d.eldeki = [{ ...ESKI, id: "PL1" }];
  await d.yayinda(3);
  assert.deepEqual([d.icinde.PL1.length, d.kurulan.length], [3, 1]);
  tekrarsiz(d, "PL1");
  // Mert'in listeden çıkardığı geri konmaz
  d.icinde.PL1 = [vid(1), vid(3)];
  d.store.set("uretim_gecmis", JSON.stringify([...gecmis, kayit(4, { tarz: "doga" })]));
  await d.yayinda(4);
  assert.deepEqual(d.icinde.PL1, [vid(1), vid(3), vid(4)]);
  const okunan = d.okunan;
  await d.yayinda(4);
  assert.equal(d.okunan, okunan, "eksik yoksa YouTube'a sorulmaz");
});

test("listenin içi okunamazsa ekleme yapılmaz, sonra denenir; YouTube'da silinmişse yeniden kurulmaz", async () => {
  const gecmis = [1, 2].map((n) => kayit(n, { tarz: "doga" })), kv = { listeler: { "tarz:doga": { id: "PL7", ad: "D", videolar: [vid(1)] } } };
  const b = kur({ gecmis, kv });
  b.okuma = "quotaExceeded";
  await b.yayinda(2);
  assert.deepEqual([b.eklenen, b.sira(), b.json("listeler")["tarz:doga"].videolar], [[], [vid(2)], [vid(1)]]);
  b.okuma = null;
  b.vaktiGelsin();
  await listeZamanlayici(b.o);
  assert.deepEqual([b.eklenen, b.sira()], [[["PL7", vid(2)]], []]);
  const c = kur({ gecmis, kv });
  c.okuma = "playlistNotFound";
  await c.yayinda(2);
  assert.deepEqual([c.eklenen, c.kurulan, c.sira(), c.json("listeler")["tarz:doga"].silindi], [[], [], [], true]);
  // Az önce kurulan listeyi YouTube birkaç saniye tanımayabilir: silinmiş sayılmaz
  const d = kur({ gecmis });
  d.hata = { [vid(1)]: "playlistNotFound" };
  await d.yayinda(2);
  assert.deepEqual([d.json("listeler")["tarz:doga"].silindi, d.sira()], [undefined, [vid(2)]]);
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
