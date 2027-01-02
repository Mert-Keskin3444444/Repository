// Video koçu: ders yalnız ölçüye dayanır, isteğe tek satır girer, izin yokken bot çalışmaya devam eder.
import assert from "node:assert/strict";
import { test } from "node:test";
import { ilkKalan, izlenmeSatiri, kocDersi, kocDurumu, kocSatiri, kocYenile, terkYeri, raporEksigi } from "../video/telegram/koc.js";

const GUN = 86400000;
const SORU = ["Yaşlı balıkçı fenerini neden denize attı?", "Son."];
const DUZ = ["Yaşlı balıkçı fenerini denize attı.", "Son."];
const v = (sozler, izlenme, ek = {}) => ({ sozler, izlenme, gun: 10, ...ek });

test("ders ancak belirgin farkla ve yeterli örnekle çıkar", () => {
  const soru = [900, 800, 700, 600].map((x) => v(SORU, x)), duz = [300, 250, 200, 150].map((x) => v(DUZ, x));
  assert.match(kocDersi([...soru, ...duz]), /^İlk söz soruyla başlasın; böyle yazılan 4 video/);
  assert.match(kocDersi([...soru.map((x) => ({ ...x, sozler: DUZ })), ...duz.map((x) => ({ ...x, sozler: SORU }))]), /^İlk söz soru olmasın/);
  assert.equal(kocDersi([...soru.slice(1), ...duz]), "", "üç video örnek sayılmaz");
  // Tek patlayan video dersi belirlemez.
  assert.equal(kocDersi([9000, 100, 110, 120].map((x) => v(SORU, x)).concat([200, 210, 220, 230].map((x) => v(DUZ, x)))).startsWith("İlk söz soruyla"), false);
  assert.equal(kocDersi([...soru, ...duz].map((x) => ({ ...x, izlenme: 500 }))), "", "eşit sonuç ders değildir");
  assert.equal(kocDersi([...soru, ...duz].map((x) => ({ ...x, izlenme: x.izlenme / 10 }))), "", "az izlenme rastlantıdır");
  assert.equal(kocDersi([...soru.map((x) => ({ ...x, gun: 1 })), ...duz]), "", "yeni videonun izlenmesi oturmamıştır");
  assert.equal(kocDersi([...soru, ...duz].map((x) => ({ ...x, sozler: undefined }))), "");
  assert.equal(kocDersi([]), "");
});

test("sayı geçen ilk söz tanınır; 'bir' ve 'onun' sayı sanılmaz", () => {
  const sayili = [900, 800, 700, 600].map((x) => v(["Kapının kapanmasına üç dakika kaldı."], x));
  assert.match(kocDersi([...sayili, ...[90, 91, 92, 93].map((x) => v(["Onun bir feneri vardı."], x + 100))]), /belirli bir sayı/);
  assert.equal(kocDersi([...sayili.map((x) => ({ ...x, sozler: ["Onun bir feneri vardı, yüzü soldu."] })), ...[190, 191, 192, 193].map((x) => v(DUZ, x))]), "");
});

test("izlenme süresi varsa ders ona bakar", () => {
  const sureli = (sn, yuzde) => Array.from({ length: 8 }, (_, i) => v(i % 2 ? SORU : DUZ, 500, { sn, yuzde }));
  assert.match(kocDersi(sureli(4, 27)), /4\. saniyede bırakıyor: .*ilk cümlede/);
  assert.match(kocDersi(sureli(7, 45)), /7\. saniyede bırakıyor: o saniyeden önce/);
  assert.equal(kocDersi(sureli(14, 95)), "");
  for (const d of [sureli(4, 27), sureli(7, 45)]) assert.ok(kocDersi(d).length <= 200);
});

test("günde altı video yayınlanınca oturmuş videolar yine ders verir", async () => {
  const videolar = Array.from({ length: 50 }, (_, i) => ({ id: `v${i}`, status: { privacyStatus: "public" }, statistics: { viewCount: String(i < 30 ? 10 : (i % 2 ? 900 : 200) + i) }, snippet: { publishedAt: new Date(Date.now() - (i / 6) * GUN).toISOString() } }));
  const kv = { uretim_gecmis: videolar.map((x) => ({ id: x.id, videoId: x.id })), ...Object.fromEntries(videolar.map((x, i) => [`is_yedek:${x.id}`, { seslendirmeler: i % 2 ? SORU : DUZ }])) };
  const store = {}, eskiFetch = globalThis.fetch;
  globalThis.fetch = async () => Response.json({ error: { code: 403 } }, { status: 403 });
  await kocYenile({ CHAT_MEMORY: { put: async (k, x) => void (store[k] = JSON.parse(x)) } }, async (_, k, y) => kv[k] ?? y, "tok", videolar);
  globalThis.fetch = eskiFetch;
  assert.match(store.koc.ders, /^İlk söz soruyla/);
});

test("günlük kayıt: izin yoksa izlenmeyle çalışır, süre varsa karta düşer, istek satırı eskiyince kalkar", async () => {
  const kv = { uretim_gecmis: Array.from({ length: 8 }, (_, i) => ({ id: `i${i}`, videoId: `v${i}` })) };
  for (let i = 0; i < 8; i++) kv[`is_yedek:i${i}`] = { seslendirmeler: i < 4 ? SORU : DUZ };
  const store = {};
  const env = { CHAT_MEMORY: { put: async (k, x) => void (store[k] = JSON.parse(x)) } };
  const oku = async (_, k, y) => kv[k] ?? y;
  const videolar = Array.from({ length: 8 }, (_, i) => ({ id: `v${i}`, status: { privacyStatus: "public" }, statistics: { viewCount: String(900 - i * 90), likeCount: "5" }, snippet: { publishedAt: new Date(Date.now() - 9 * GUN).toISOString() } }));
  let istek;
  globalThis.fetch = async (url) => { istek = new URL(url); return Response.json({ error: { code: 403 } }, { status: 403 }); };
  await kocYenile(env, oku, "tok", [...videolar, { ...videolar[0], id: "gizli", status: { privacyStatus: "private" } }]);
  assert.equal(istek.searchParams.get("filters"), "video==v0,v1,v2,v3,v4,v5,v6,v7");
  assert.match(store.koc.ders, /^İlk söz soruyla/);
  assert.equal(kocDurumu(store.koc), "8 video, izlenme süresi okunamadı (403)");
  assert.deepEqual([izlenmeSatiri(store.koc, "v0"), raporEksigi({}, store.koc)], [null, null], "nedeni bilinmeyen redde YouTube'u yeniden bağlaması istenmez");
  globalThis.fetch = async () => Response.json({ error: { code: 403, errors: [{ reason: "insufficientPermissions" }], details: [{ reason: "ACCESS_TOKEN_SCOPE_INSUFFICIENT" }] } }, { status: 403 });
  await kocYenile(env, oku, "tok", videolar);
  assert.match(izlenmeSatiri(store.koc, "v0"), /okunamıyor: .*izni yok\. Ayarlar → Sistem → Anahtarlar'dan/);
  assert.equal(izlenmeSatiri(store.koc, "baska"), null);
  assert.equal(raporEksigi({}, store.koc).tus.callback_data, "/youtube_bagla");
  // Rapor servisi hiç açılmamışsa YouTube'u yeniden bağlamak işe yaramaz: Mert'ten o istenmez, açılacak sayfa gösterilir.
  const eskiFetch = globalThis.fetch;
  globalThis.fetch = async () => Response.json({ error: { code: 403, errors: [{ reason: "accessNotConfigured" }], details: [{ reason: "SERVICE_DISABLED" }] } }, { status: 403 });
  await kocYenile(env, oku, "tok", videolar);
  const eksik = raporEksigi({ YOUTUBE_CLIENT_ID: "123456789012-abc.apps.googleusercontent.com" }, store.koc);
  assert.match(eksik.neden, /yeniden bağlaman gerekmez/);
  assert.equal(eksik.tus.url, "https://console.cloud.google.com/apis/library/youtubeanalytics.googleapis.com?project=123456789012");
  assert.equal(raporEksigi({}, { hata: "ağ" }), null);
  globalThis.fetch = async () => Response.json({ error: { code: 403, errors: [{ reason: "forbidden" }] } }, { status: 403 });
  await kocYenile(env, oku, "tok", videolar);
  assert.match(kocDurumu(store.koc), /\(403 forbidden\)$/, "bilinmeyen redin nedeni yayın günlüğünden okunur");
  globalThis.fetch = eskiFetch;
  await kocYenile(env, oku, "tok", [...videolar, { ...videolar[0], id: "gizli", status: { privacyStatus: "private" } }]);
  assert.match(kocSatiri(store.koc), /ölçülen ders: İlk söz soruyla.*\n$/);
  assert.equal(kocSatiri({ ...store.koc, ts: Date.now() - 22 * GUN }), "");
  assert.equal(kocSatiri(null) + kocSatiri({ ts: Date.now(), ders: "" }), "");

  globalThis.fetch = async () => Response.json({ rows: videolar.map((x) => [x.id, 500, 4.4, 29.3]) });
  await kocYenile(env, oku, "tok", videolar);
  assert.equal(izlenmeSatiri(store.koc, "v3"), "⏱ Ortalama 4 saniye izlendi (%29)");
  assert.match(store.koc.ders, /4\. saniyede/);
  globalThis.fetch = async () => { throw new Error("ağ koptu"); };
  await kocYenile(env, oku, "tok", videolar);
  assert.equal(store.koc.hata, "ağ");
});

/** sahneler: her sahnenin sonunda kalan izleyici oranı; başta 1,2 (Short başa sarar). */
const egri = (...sahneler) => Array.from({ length: 100 }, (_, i) => {
  const x = (i / 99) * sahneler.length, n = Math.min(Math.floor(x), sahneler.length - 1), once = n ? sahneler[n - 1] : 1.2;
  return [(i + 1) / 100, once + (sahneler[n] - once) * (x - n)];
});

test("en çok bırakılan sahne bulunur; son sahne ve belirsiz eğri sayılmaz", () => {
  assert.deepEqual(terkYeri(egri(1.1, 0.6, 0.55, 0.5), 4, 20), { sahne: 2, bas: 5, son: 10, oran: 45 });
  assert.deepEqual(terkYeri(egri(0.6, 0.55, 0.5).reverse(), 3, 15), { sahne: 1, bas: 0, son: 5, oran: 50 });
  assert.equal(terkYeri(egri(1.18, 1.15, 1.1, 0.2), 4, 20), null, "bitirip çıkan terk etmiş sayılmaz");
  assert.equal(terkYeri([], 4, 20), null);
  assert.equal(terkYeri(egri(0, 0, 0, 0), 4, 20).sahne, 1);
  assert.equal(terkYeri(egri(1, 0.5), 2, 10), null);
  assert.deepEqual([ilkKalan(egri(0.6, 0.45, 0.4).reverse(), 3), ilkKalan(egri(1.3, 1.2, 0.5), 3), ilkKalan([], 3), ilkKalan(egri(0, 0, 0), 3)], [50, 100, 0, 0]);
});

test("sonu başta gösteren videoda sahneler baştaki parça kadar kayar, parça ilk sahneye sayılır", async () => {
  // 15 saniyelik hikâyenin başında 2,5 saniye: izleyici 2. sahnede (7,5-12,5. saniye) çıkıyor.
  const s = Array.from({ length: 100 }, (_, i) => [(i + 1) / 100, i / 99 < 0.7 ? 1 : 0.4]);
  assert.deepEqual(terkYeri(s, 3, 17.5, 2.5 / 17.5), { sahne: 2, bas: 8, son: 12, oran: 60 });
  const erken = Array.from({ length: 100 }, (_, i) => [(i + 1) / 100, i / 99 < 0.4 ? 1 : 0.4]);
  assert.deepEqual([ilkKalan(erken, 3), ilkKalan(erken, 3, 2.5 / 17.5)], [100, 40]);
  const kv = { uretim_gecmis: [{ id: "a", videoId: "va" }, { id: "b", videoId: "vb" }], "is_yedek:a": { seslendirmeler: ["Bir.", "İki.", "Üç."], sonu_basta: "Neden?" }, "is_yedek:b": { seslendirmeler: ["Bir.", "İki.", "Üç."] } };
  const videolar = ["va", "vb"].map((id) => ({ id, status: { privacyStatus: "public" }, statistics: { viewCount: "900" }, snippet: { publishedAt: new Date(Date.now() - 9 * GUN).toISOString() } }));
  globalThis.fetch = async (url) => Response.json({ rows: new URL(url).searchParams.get("dimensions") === "video" ? videolar.map((x) => [x.id, 900, 17.5, 100]) : erken });
  await kocYenile({ CHAT_MEMORY: { put: async (k, x) => void (kv[k] = JSON.parse(x)) } }, async (_, k, y) => kv[k] ?? y, "tok", videolar);
  assert.deepEqual(["va", "vb"].map((k) => [kv.koc.videolar[k].terk.sahne, kv.koc.videolar[k].terk.kalan, "basta" in kv.koc.videolar[k]]), [[1, 40, false], [2, 100, false]]);
});

test("aynı sahnede bırakılan videolar senariste ders olur, dağınıksa olmaz", () => {
  const t = (...nolar) => nolar.map((sahne) => v(DUZ, 500, { sn: 14, yuzde: 95, terk: { sahne } }));
  assert.match(kocDersi(t(2, 2, 2, 2, 1)), /en çok 2\. sahnede çıkıyor \(5 videonun 4 tanesinde\): o sahnede yeni bir tehlike/);
  assert.match(kocDersi(t(1, 1, 1, 1)), /1\. sahnede.*ilk cümlede/);
  for (const l of [t(2, 2, 2), t(2, 2, 2, 2, 1, 1, 3, 3), []]) assert.equal(kocDersi(l), "");
  assert.ok(kocDersi(t(2, 2, 2, 2, 2)).length <= 200);
});

test("terk yeri günde sekiz videoda ölçülür, sırayla yenilenir, ötekilerin ölçümü kalır", async () => {
  const n = 12, kv = { uretim_gecmis: Array.from({ length: n }, (_, i) => ({ id: `i${i}`, videoId: `v${i}` })) }, sorulan = [];
  for (let i = 0; i < n; i++) kv[`is_yedek:i${i}`] = { seslendirmeler: ["Bir.", "İki.", "Üç.", "Dört."] };
  const env = { CHAT_MEMORY: { put: async (k, x) => void (kv[k] = JSON.parse(x)) } };
  const oku = async (_, k, y) => kv[k] ?? y;
  const videolar = Array.from({ length: n }, (_, i) => ({ id: `v${i}`, status: { privacyStatus: "public" }, statistics: { viewCount: "900" }, snippet: { publishedAt: new Date(Date.now() - (i === 11 ? 1 : 9) * GUN).toISOString() } }));
  let kopuk = false;
  globalThis.fetch = async (url) => {
    const q = new URL(url).searchParams;
    if (q.get("dimensions") === "video") return Response.json({ rows: videolar.map((x) => [x.id, 900, 13.3, 66.5]) });
    assert.deepEqual([q.get("dimensions"), q.get("metrics")], ["elapsedVideoTimeRatio", "audienceWatchRatio"]);
    if (kopuk) return Response.json({}, { status: 429 });
    sorulan.push(q.get("filters").replace("video==", ""));
    return Response.json({ rows: egri(1.1, 0.6, 0.55, 0.5) });
  };
  await kocYenile(env, oku, "tok", videolar);
  assert.deepEqual(sorulan, ["v0", "v1", "v2", "v3", "v4", "v5", "v6", "v7"]);
  assert.equal(izlenmeSatiri(kv.koc, "v3"), "⏱ Ortalama 13 saniye izlendi (%67)\n📉 En çok 2. sahnede bırakılıyor (5-10. saniye): oraya gelenlerin yaklaşık %45 kadarı");
  assert.match(kv.koc.ders, /2\. sahnede çıkıyor/);
  await kocYenile(env, oku, "tok", videolar);
  assert.deepEqual(sorulan.slice(8, 11), ["v8", "v9", "v10"], "önce hiç ölçülmeyenler; dünkü yeni video beklenir");
  assert.equal(kv.koc.videolar.v11.terk, undefined);
  kopuk = true;
  await kocYenile(env, oku, "tok", videolar);
  assert.equal(kv.koc.videolar.v3.terk.sahne, 2, "kota dolunca eski ölçüm kalır");
});
