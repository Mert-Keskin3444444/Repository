// Video koçu: ders yalnız ölçüye dayanır, isteğe tek satır girer, izin yokken bot çalışmaya devam eder.
import assert from "node:assert/strict";
import { test } from "node:test";
import { izlenmeSatiri, kocDersi, kocDurumu, kocSatiri, kocYenile } from "../video/telegram/koc.js";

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
  assert.equal(izlenmeSatiri(store.koc, "v0"), null);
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
