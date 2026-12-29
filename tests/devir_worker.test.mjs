// Devir rehberi: her sayfa açılır ve Telegram'ın sınırlarına sığar; disk kirasına yetmeyen bakiye günde bir kez, gündüz haber verilir.
import assert from "node:assert/strict";
import { mock, test } from "node:test";
import { devirKomutu, diskZamanlayici } from "../video/telegram/devir.js";
import { ekranKusuru } from "../video/telegram/onarim.js";

const OGLEN = Date.parse("2026-12-30T12:00:00+03:00"), GUN = 86400000;

function kur({ bakiye = 18.72, disk = [{ id: "d", name: "video-modeller", size: 700, dataCenter: "CA-MTL-1", type: "HIGH_PERFORMANCE" }] } = {}) {
  const tg = [], store = new Map(), b = { tg, store, disk, okuma: 0 };
  globalThis.fetch = async (url) => {
    if (!String(url).endsWith("/network-volumes")) return new Response("yok", { status: 404 });
    b.okuma++;
    return b.disk ? Response.json({ networkVolumes: b.disk }) : new Response("bakım", { status: 502 });
  };
  b.o = {
    env: { TELEGRAM_BOT_TOKEN: "T", RUNPOD_API_KEY: "K", CHAT_MEMORY: { put: async (k, v) => void store.set(k, v) } }, chatId: 42, messageId: 7,
    a: {
      kvGet: async (_e, k, v = null, tur) => (store.has(k) ? (tur === "json" ? JSON.parse(store.get(k)) : store.get(k)) : v),
      runpodHesap: async () => (bakiye === null ? null : { bakiye, pods: [] }), uretimPodlari: async () => [],
      tgCall: async (_t, metod, m) => (tg.push({ metod, ...m }), { ok: true, result: {} }),
    },
  };
  b.ac = async (...ek) => (assert.equal(await devirKomutu("/devir", ["/devir", ...ek], b.o), true), tg.at(-1));
  return b;
}
const tuslar = (m) => m.reply_markup.inline_keyboard.flat().map((t) => t.callback_data || t.url);

test("ana sayfa diskin kaç gün dayanacağını söyler, her sayfası açılır", async () => {
  const b = kur();
  const ana = await b.ac();
  assert.match(ana.text, /Bakiye <b>\$18\.72<\/b>, disk günde \$3\.27\. Hiç video yapmasan <b>yaklaşık 5 gün dayanır<\/b>/);
  const sayfalar = tuslar(ana).filter((t) => /^\/devir (?!hepsi)/.test(t));
  assert.equal(sayfalar.length, 6);
  for (const s of sayfalar) {
    const m = await b.ac(s.split(" ")[1]);
    assert.equal(ekranKusuru(m), "", s);
    assert.ok(tuslar(m).length <= 8, s);
    assert.deepEqual(tuslar(m).slice(-2), ["/devir", "/panel"]);
  }
  assert.equal(b.store.size, 0);
});

test("Sohbete Gönder ekranı değiştirmez, hepsini tek yeni mesaj yapar", async () => {
  const b = kur();
  const m = await b.ac("hepsi");
  assert.equal(m.metod, "sendMessage");
  assert.equal(ekranKusuru(m), "");
  for (const parca of [/Para ve Disk/, /Bağlantı Bozulunca/, /Rollback/, /YouTube Studio/, /Kurucu key'in yalnız bu Telegram hesabında/, /video-modeller/]) assert.match(m.text, parca);
});

test("RunPod okunamazsa ekran yine açılır, uydurma sayı yazılmaz", async () => {
  for (const b of [kur({ bakiye: null }), Object.assign(kur(), { disk: null }), kur({ disk: [] })]) {
    const m = await b.ac("para");
    assert.doesNotMatch(m.text, /günde \$|NaN|undefined/);
    assert.match((await b.ac()).text, /Merak ettiğin konuyu seç/);
  }
});

test("bakiye üç günlük kiranın altına inince günde bir kez, gündüz haber verir", async () => {
  mock.timers.enable({ apis: ["Date"], now: OGLEN - 5 * 3600000 }); // 07:00
  try {
    const b = kur();
    await diskZamanlayici(b.o, 5);
    assert.deepEqual([b.tg.length, b.okuma], [0, 0]);
    mock.timers.setTime(OGLEN);
    await diskZamanlayici(b.o, null); // RunPod okunamadı
    b.disk = null;
    await diskZamanlayici(b.o, 5); // disk okunamadı: sonraki turda yeniden denenir
    assert.equal(b.tg.length, 0);
    b.disk = [{ size: 700, type: "HIGH_PERFORMANCE" }];
    for (let i = 0; i < 4; i++) await diskZamanlayici(b.o, 5);
    assert.equal(b.tg.length, 1);
    assert.match(b.tg[0].text, /Bakiyen \$5\.00, disk günde \$3\.27 yazıyor: hiç video yapmasan yaklaşık 1 gün dayanır/);
    assert.equal(b.tg[0].acil, true);
    mock.timers.setTime(OGLEN + GUN);
    await diskZamanlayici(b.o, 1);
    assert.match(b.tg[1].text, /bir gün bile dayanmaz/);
    mock.timers.setTime(OGLEN + 2 * GUN);
    await diskZamanlayici(b.o, 9.81); // üç günlük kira: yeter
    mock.timers.setTime(OGLEN + 3 * GUN);
    b.disk = []; // disk silindi: söylenecek kira yok
    await diskZamanlayici(b.o, 0);
    mock.timers.setTime(OGLEN + 4 * GUN);
    Object.assign(b, { disk: [{ size: 700, type: "HIGH_PERFORMANCE" }], okuma: 0 });
    b.store.set("panel_ayar", JSON.stringify({ uyari: null })); // Mert bakiye uyarısını kapattı
    await diskZamanlayici(b.o, 1);
    assert.equal(b.okuma, 0);
    assert.equal(b.tg.length, 2);
  } finally {
    mock.timers.reset();
  }
});
