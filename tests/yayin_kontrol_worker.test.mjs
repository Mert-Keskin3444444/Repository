// Yayın kontrolü: açılan video bir saat ve bir gün sonra YouTube'dan sorulur, sorun varsa bir kez yazılır.
import assert from "node:assert/strict";
import { test } from "node:test";

await import("../video/telegram/cloudflare_worker.js");
const { yayinKontrolZamanlayici, yayinKusurlari } = await import("../video/telegram/yayin_kontrol.js");
const DK = 60000, SAAT = 60 * DK, BAS = Date.parse("2026-12-28T09:00:00Z");

const saglam = (ek = {}) => ({ status: { uploadStatus: "processed", privacyStatus: "public", madeForKids: false, selfDeclaredMadeForKids: false, ...ek.status }, contentDetails: { definition: "hd", contentRating: {}, ...ek.contentDetails }, processingDetails: { processingStatus: "succeeded", ...ek.processingDetails } });

function kur(t, gecmis, videolar) {
  t.mock.timers.enable({ apis: ["Date"], now: BAS });
  const store = new Map([["uretim_gecmis", JSON.stringify(gecmis)]]);
  const b = { store, tg: [], istek: [], yazma: 0, videolar, ytAcik: true, json: (k) => JSON.parse(store.get(k) || "null") };
  globalThis.fetch = async (url) => {
    b.istek.push(new URL(url).searchParams.get("id"));
    if (!b.ytAcik) return Response.json({ error: { code: 403, message: "quota" } }, { status: 403 });
    return Response.json({ items: b.istek.at(-1).split(",").filter((id) => b.videolar[id]).map((id) => ({ id, ...b.videolar[id], snippet: { title: `Video <${id}>`, publishedAt: new Date(b.videolar[id].acildi ?? BAS).toISOString() } })) });
  };
  const o = {
    chatId: "7", messageId: null,
    env: { TELEGRAM_BOT_TOKEN: "T", CHAT_MEMORY: { put: async (k, v) => { b.yazma++; store.set(k, v); } } },
    a: { kvGet: async (_e, k, yok) => (store.has(k) ? JSON.parse(store.get(k)) : yok), ytAccessToken: async () => "tok", tgCall: async (_t, metod, veri) => { b.tg.push(veri); return { ok: true }; } },
  };
  b.git = async (ms) => { const son = Date.now() + ms; while (Date.now() < son) (t.mock.timers.setTime(Date.now() + 15 * DK), await yayinKontrolZamanlayici(o)); };
  return b;
}
const kayit = (id, ek = {}) => ({ id: `is${id}`, videoId: id, baslik: id, durum: "yayinda", tur: "short", ts: BAS, ...ek });

test("sağlam video bir saat ve bir gün sonra sorulur, haber gelmez, sonra bir daha bakılmaz", async (t) => {
  const b = kur(t, [kayit("aaaaaaaaaaa"), kayit("onaydabekle", { durum: "onay" }), kayit("", { durum: "hata" })], { aaaaaaaaaaa: saglam() });
  await b.git(45 * DK);
  assert.equal(b.istek.length, 0);
  await b.git(72 * SAAT);
  assert.deepEqual(b.istek, ["aaaaaaaaaaa", "aaaaaaaaaaa"]);
  assert.deepEqual([b.tg.length, b.yazma, b.json("yayin_kontrol")], [0, 2, { aaaaaaaaaaa: 0 }]);
});

test("reddedilen video bir kez haber verilir; sonradan kapatılan ülke ertesi günkü bakışta görülür", async (t) => {
  const b = kur(t, [kayit("redredredre"), kayit("ulkeulkeulk")], { redredredre: saglam({ status: { uploadStatus: "rejected", rejectionReason: "copyright" } }), ulkeulkeulk: saglam() });
  await b.git(2 * SAAT);
  assert.equal(b.tg.length, 1);
  assert.match(b.tg[0].text, /YOUTUBE'DA SORUN VAR[\s\S]*Video &lt;redredredre&gt;[\s\S]*reddetti: telif hakkı/);
  assert.deepEqual(b.tg[0].reply_markup.inline_keyboard[0].map((d) => d.url || d.callback_data), ["https://studio.youtube.com/video/redredredre/edit", "+/yt redredredre"]);
  b.videolar.ulkeulkeulk = saglam({ contentDetails: { regionRestriction: { blocked: ["DE", "RU", "TR", "JP"] } } });
  await b.git(72 * SAAT);
  assert.equal(b.tg.length, 2);
  assert.match(b.tg[1].text, /4 ülkede kapalı: Türkiye, Almanya, Rusya\.\.\./);
  assert.ok(!b.tg[1].text.includes("redredredre"));
});

test("takvimle geç açılan videoda saat açıldığı andan sayılır; çok eski ve silinmiş videolar için susulur", async (t) => {
  const gizli = { status: { uploadStatus: "processed", privacyStatus: "private" } };
  const b = kur(t, [kayit("takvimtakvi", { ts: BAS - 72 * SAAT }), kayit("eskieskiesk", { ts: BAS - 720 * SAAT }), kayit("silindisili")], { takvimtakvi: { ...saglam(gizli), acildi: BAS }, eskieskiesk: { ...saglam(gizli), acildi: BAS - 720 * SAAT } });
  await b.git(45 * DK);
  assert.equal(b.tg.length, 0);
  await b.git(30 * DK);
  assert.equal(b.tg.length, 1);
  assert.match(b.tg[0].text, /takvimtakvi[\s\S]*herkese açık değil, gizli duruyor/);
  await b.git(48 * SAAT);
  assert.equal(b.tg.length, 1);
});

test("YouTube yanıt vermezse bakış kaybolmaz, haber gelmez", async (t) => {
  const b = kur(t, [kayit("aaaaaaaaaaa")], { aaaaaaaaaaa: saglam({ status: { uploadStatus: "failed", failureReason: "codec" } }) });
  b.ytAcik = false;
  await b.git(2 * SAAT);
  assert.deepEqual([b.tg.length, b.yazma], [0, 0]);
  b.ytAcik = true;
  await b.git(15 * DK);
  assert.match(b.tg[0].text, /işleyemedi/);
});

test("kusur yazıları", () => {
  assert.deepEqual(yayinKusurlari(saglam(), true), []);
  assert.deepEqual(yayinKusurlari({}, true), []);
  assert.deepEqual(yayinKusurlari(saglam({ contentDetails: { regionRestriction: { blocked: [] } } }), true), []);
  const tek = (ek, son) => yayinKusurlari(saglam(ek), son).join("|");
  assert.match(tek({ contentDetails: { regionRestriction: { allowed: ["US", "CA"] } } }), /Yalnız 2 ülkede açık: Amerika Birleşik Devletleri, Kanada\. Türkiye'de izlenemiyor/);
  assert.match(tek({ contentDetails: { regionRestriction: { allowed: [] } } }), /Bütün ülkelerde kapalı/);
  assert.match(tek({ contentDetails: { contentRating: { ytRating: "ytAgeRestricted" } } }), /18 yaş/);
  assert.match(tek({ status: { madeForKids: true } }), /çocuklara özel/);
  assert.equal(tek({ processingDetails: { processingStatus: "processing" } }, false), "");
  assert.match(tek({ processingDetails: { processingStatus: "processing" } }, true), /Bir gündür işleniyor/);
  assert.match(tek({ status: { uploadStatus: "rejected", rejectionReason: "yeniNeden" } }), /neden belirtmedi/);
});
