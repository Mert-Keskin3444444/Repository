// Rehber: eksik adımlar düğmesiyle, tamamlananlar işaretiyle görünür; okunamayan adım yanlış söylenmez, ekran hiçbir şeyi kendisi açmaz.
import assert from "node:assert/strict";
import { test } from "node:test";
import { rehberKomutu } from "../video/telegram/rehber.js";

async function ac({ kv = {}, token = "t", bakiye = 9, mod = "manuel" } = {}) {
  const tg = [], yazilan = [];
  const o = {
    env: { TELEGRAM_BOT_TOKEN: "T", CHAT_MEMORY: { put: async (k) => void yazilan.push(k) } }, chatId: 42, messageId: 7,
    a: {
      kvGet: async (_e, k, v = null) => kv[k] ?? v, ytOturum: async () => ({ token, kapali: !token }), yayinModu: async () => mod,
      runpodHesap: async () => (bakiye === null ? null : { bakiye, pods: [] }), uretimPodlari: async () => [],
      tgCall: async (_t, metod, m) => (tg.push({ metod, ...m }), { ok: true, result: {} }), tgRender: async (_t, _c, _m, text, reply_markup) => void tg.push({ text, reply_markup }),
    },
  };
  assert.equal(await rehberKomutu("/rehber", ["/rehber"], o), true);
  assert.deepEqual(yazilan, []);
  const m = tg.at(-1);
  return { metin: m.text, tuslar: JSON.stringify(m.reply_markup).match(/"(?:callback_data|url)":"[^"]+"/g).map((x) => x.split('":"')[1].slice(0, -1)) };
}

test("yeni kurulan botta eksik adımlar sırayla ve düğmesiyle gelir, en çok sekiz düğme olur", async () => {
  const { metin, tuslar } = await ac({ token: null, bakiye: 0.4 });
  assert.match(metin, /0\/4[\s\S]*⬜ <b>YouTube kanalını bağla<\/b>[\s\S]*⬜ <b>Bakiye yükle<\/b>[\s\S]*İstersen[\s\S]*⬜ <b>Otopilotu aç<\/b>/);
  assert.deepEqual(tuslar, ["/youtube_bagla", "https://www.runpod.io/console/user/billing", "/kat_video", "/yayin_mod", "/yenilikler", "/devir", "/yardim", "/panel"]);
  assert.doesNotMatch(metin, /İngilizce/); // bağlı hesap yokken anlatılmaz
});

test("tamamlanan adım işaretlenir ve düğmesi kalkar; RunPod okunamazsa bakiye için bir şey söylenmez", async () => {
  const { metin, tuslar } = await ac({
    bakiye: null, mod: "takvim",
    kv: {
      uretim_gecmis: [{ id: "g", durum: "yayinda" }], otopilot: { acik: true }, fikirler: [{ id: "f" }], kahramanlar: [{ id: "k" }], sesim: { acik: true },
      sosyal_hesap: { hesaplar: [{ id: "a", platform: "youtube", ana: true }, { id: "h", platform: "tiktok" }] },
    },
  });
  assert.match(metin, /Kurulum tamam/);
  assert.doesNotMatch(metin, /[Bb]akiye/);
  assert.deepEqual([metin.match(/✅/g).length, metin.match(/⬜ <b>[^<]+/g)], [8, ["⬜ <b>Yabancı dilde sesli sürümü aç"]]);
  assert.deepEqual(tuslar, ["/sosyal", "/yenilikler", "/devir", "/yardim", "/panel"]);
});
