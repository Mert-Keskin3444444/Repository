// Yenilikler ekranı: her düğme botun gerçek bir ekranını açar, ekran hiçbir şey yazmaz ve sekiz seçeneği geçmez.
import assert from "node:assert/strict";
import { test } from "node:test";
import { bulunanKomutlar } from "../video/telegram/bul.js";
import { BOLUMLER, yenilikKomutu } from "../video/telegram/yenilik.js";

async function ac(komut) {
  const tg = [];
  const o = {
    env: { TELEGRAM_BOT_TOKEN: "T", CHAT_MEMORY: { put: async () => assert.fail("ekran kayıt yazdı") } }, chatId: 42, messageId: 7,
    a: { tgCall: async (_t, metod, m) => (tg.push({ metod, ...m }), { ok: true, result: {} }), tgRender: async (_t, _c, _m, text, reply_markup) => void tg.push({ text, reply_markup }) },
  };
  const parts = komut.split(" ");
  assert.equal(await yenilikKomutu(parts[0], parts, o), true);
  const m = tg.at(-1);
  return { metin: m.text, tuslar: m.reply_markup.inline_keyboard.flat().map((x) => x.callback_data) };
}

test("bölümler listelenir; her bölümde özelliğin ne işe yaradığı ve düğmesi vardır", async () => {
  const ana = await ac("/yenilikler");
  assert.deepEqual(ana.tuslar, [...BOLUMLER.map((_, i) => `/yenilikler ${i + 1}`), "/rehber", "/panel"]);
  for (const [i, b] of BOLUMLER.entries()) {
    const { metin, tuslar } = await ac(`/yenilikler ${i + 1}`);
    assert.ok(tuslar.length <= 8 && metin.length < 3500, b.ad);
    for (const [ad, ne, komut] of b.satirlar) assert.ok(metin.includes(ad) && metin.includes(ne) && (!komut || tuslar.includes(komut)), ad);
    assert.deepEqual(tuslar.slice(-2), ["/yenilikler", "/panel"]);
  }
  for (const olmayan of ["/yenilikler 9", "/yenilikler x"]) assert.deepEqual((await ac(olmayan)).tuslar, ana.tuslar);
});

test("her düğme botun bilinen bir ekranını açar", () => {
  const komutlar = BOLUMLER.flatMap((b) => b.satirlar.map(([, , k]) => k)).filter(Boolean);
  assert.deepEqual(komutlar.filter((k) => !bulunanKomutlar.has(k.split(" ")[0]) && k !== "/uret_sihirbaz"), []);
});
