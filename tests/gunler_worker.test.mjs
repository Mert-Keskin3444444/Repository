// Özel günler: takvim doğru olmalı, haber bir kez gelmeli, sıraya konan fikir günü geçince üretilmemeli, bot bunun için pod açmamalı.
import assert from "node:assert/strict";
import { test } from "node:test";
import { fikriOneKoy, siradakiFikir } from "../video/telegram/fikir.js";
import { gunHaberi, gunKomutu, gunZamanlayici, ozelGunler } from "../video/telegram/gunler.js";

const FIKIRLER = ["Yılın son gecesi karda kalan tamirci, meydandaki eski saati gece yarısına yetiştirmeye çalışır ama dişli kırılır", "Kapıcı kız son dakikada söner sönmez bütün apartmanın ışıklarını tek bir el feneriyle yeniden yakmaya koyulur"];

function kur({ kv = {}, yazarVar = false, yanit = { fikirler: FIKIRLER.map((fikir, i) => ({ fikir, tarz: "sicak", puan: 9 - i })) } } = {}) {
  const store = new Map(Object.entries(kv)), tg = [], istemler = [], yazar = [];
  const kvGet = async (env, k, v = null, tur) => { const x = await env.CHAT_MEMORY.get(k); return x === null ? v : tur === "json" ? JSON.parse(x) : x; };
  const o = {
    chatId: "42", messageId: null,
    env: { TELEGRAM_BOT_TOKEN: "T", CHAT_MEMORY: { get: async (k) => store.get(k) ?? null, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) } },
    a: {
      kvGet, KONU_MODELLER: [], TARZLAR: { sicak: { yon: "sıcak" } },
      konuHafizasi: async () => ({ dizin: [], gecmis: [] }), sihirbazAyar: async () => ({}), konuTarifi: () => ({ olcu: "Ölçü." }), konuYeni: () => true, konuHatirla: async () => {}, tekSatir: (x) => String(x || "").trim(),
      groqJson: async (_e, _s, istem, { gecerli }) => (istemler.push(istem), gecerli(yanit)),
      tgCall: async (_t, _m, g) => (tg.push(g), { ok: true, result: { message_id: 5 } }), tgRender: async (_t, c, m, text, reply_markup) => void tg.push({ chat_id: c, message_id: m, text, reply_markup }),
      yazaraVer: async (_e, ad, is) => (yazar.push([ad, is]), yazarVar),
    },
  };
  return { o, store, tg, istemler, yazar, son: () => tg.at(-1), tuslar: () => tg.at(-1).reply_markup.inline_keyboard.flat(), sira: () => siradakiFikir(o.env, kvGet), kvGet };
}
const saatte = async (iso, is) => {
  const asil = Date.now;
  Date.now = () => Date.parse(iso);
  try { return await is(); } finally { Date.now = asil; }
};

test("takvim: sabit, pazar ve dini günler doğru güne düşer", () => {
  const bul = (iso, id) => ozelGunler(Date.parse(iso)).find((g) => g.id === id);
  assert.deepEqual([bul("2027-01-01T09:00Z", "anneler").gun, bul("2027-01-01T09:00Z", "babalar").gun], ["2027-05-09", "2027-06-20"]);
  assert.equal(bul("2026-04-01T09:00Z", "anneler").gun, "2026-05-10");
  assert.deepEqual([bul("2027-01-01T09:00Z", "ramazan").gun, bul("2027-06-01T09:00Z", "kurban").gun], ["2027-03-09", "2028-05-05"]);
  assert.equal(bul("2028-06-01T09:00Z", "ramazan"), undefined, "takvimi bilinmeyen bayram uydurulmaz");
  assert.deepEqual([bul("2026-12-28T12:00Z", "yilbasi").kala, bul("2026-12-30T21:30Z", "yilbasi").kala], [3, 0], "gün İstanbul'a göre döner");
  assert.deepEqual(ozelGunler(Date.parse("2026-12-31T21:00Z"))[0].anahtar, "sevgililer-2027");
});

test("haber yalnız yakında, gündüz ve bir kez verilir; işi yazar yapar", async () => {
  const b = kur({ yazarVar: true });
  await saatte("2026-12-26T12:00Z", () => gunZamanlayici(b.o));
  await saatte("2026-12-28T05:00Z", () => gunZamanlayici(b.o));
  await saatte("2026-12-31T12:00Z", () => gunZamanlayici(b.o));
  assert.deepEqual(b.yazar, []);
  await saatte("2026-12-28T12:00Z", () => gunZamanlayici(b.o));
  assert.deepEqual(b.yazar, [["gun", { ozelGun: "yilbasi-2026" }]]);
  await saatte("2026-12-28T12:01Z", () => gunHaberi(b.o, "yilbasi-2026"));
  await saatte("2026-12-28T12:15Z", () => gunZamanlayici(b.o));
  await saatte("2026-12-28T12:16Z", () => gunHaberi(b.o, "yilbasi-2026"));
  assert.deepEqual([b.yazar.length, b.tg.length], [1, 1]);
  assert.match(b.son().text, /YILBAŞI<\/b> {2}• {2}31 Aralık, 3 gün kaldı[\s\S]*1\.<\/b> Yılın son gecesi/);
  assert.equal(b.store.has("fikirler"), false, "otomatik üretim kapalıyken deftere dokunulmaz");
  assert.match(b.istemler[0], /Yılbaşı 3 gün sonra[\s\S]*GÖRÜNTÜDEN/);
  assert.doesNotMatch(b.istemler[0], /gündem satırının numarası/);

  const kapali = kur({ kv: { gun_kapali: "1" } });
  await saatte("2026-12-28T12:00Z", () => gunZamanlayici(kapali.o));
  assert.deepEqual([kapali.yazar, kapali.tg], [[], []]);
});

test("aynı haftadaki iki günün ikisi de haber verilir", async () => {
  const b = kur({ kv: { gun_soylenen: '["sevgililer-2027"]' }, yazarVar: true });
  await saatte("2027-02-13T12:00Z", () => gunZamanlayici(b.o));
  assert.deepEqual(b.yazar[0][1], { ozelGun: "kediler-2027" });
});

test("otopilot açıksa en iyisi sıranın başına girer, günü geçince üretilmez", async () => {
  const b = kur({ kv: { otopilot: '{"acik":true}', fikirler: JSON.stringify([{ id: "eski000", metin: "Eski fikir", ts: 1, grup: "e" }]) } });
  await saatte("2026-12-28T12:00Z", () => gunZamanlayici(b.o));
  assert.match(b.son().text, /İlkini otomatik üretimin sırasına koydum/);
  assert.equal(await saatte("2026-12-31T20:59Z", b.sira), FIKIRLER[0]);
  assert.equal(await saatte("2026-12-31T21:01Z", b.sira), "Eski fikir");
  assert.ok(b.tuslar().some((t) => /^\/fikir sil [a-z\d]{6,12}$/.test(t.callback_data)));
  assert.ok(b.tuslar().every((t) => Buffer.byteLength(t.callback_data) <= 64));
});

test("defter kapalı ya da doluysa Mert'in fikirlerine dokunulmaz", async () => {
  const dolu = JSON.stringify(Array.from({ length: 50 }, (_, i) => ({ id: `dolu${i}00`, metin: `f${i}`, ts: 1, grup: "d" })));
  for (const kv of [{ fikir_kapali: "1" }, { fikirler: dolu }]) {
    const b = kur({ kv });
    assert.equal(await fikriOneKoy(b.o.env, b.kvGet, "yeni", Date.now() + 1000), "");
    assert.equal(b.store.get("fikirler"), kv.fikirler);
  }
});

test("ekran: güne basınca fikir gelir, yapay zekâ susarsa yeniden denenir", async () => {
  const b = kur();
  await gunKomutu("/gunler", ["/gunler"], b.o);
  assert.match(b.son().text, /ÖZEL GÜNLER/);
  const gun = b.tuslar().find((t) => t.callback_data.startsWith("/gunler fikir ")).callback_data;
  await gunKomutu("/gunler", gun.split(" "), b.o);
  const [, k] = b.tuslar()[0].callback_data.match(/^\/uret_sec ([a-z\d]+)\.0$/);
  assert.equal(JSON.parse(b.store.get(`wiz:${k}`))[0].fikir, FIKIRLER[0]);
  await gunKomutu("/gunler", ["/gunler", "kapat"], b.o);
  assert.equal(b.store.get("gun_kapali"), "1");
  await gunKomutu("/gunler", ["/gunler", "ac"], b.o);
  assert.equal(b.store.has("gun_kapali"), false);

  const sessiz = kur({ yanit: null });
  await gunKomutu("/gunler", gun.split(" "), sessiz.o);
  assert.match(sessiz.son().text, /yeniden dene/);
  assert.equal(await gunKomutu("/baska", [], sessiz.o), false);
});
