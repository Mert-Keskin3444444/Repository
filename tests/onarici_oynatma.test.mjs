// Onarıcının hızı yargısını değiştirmemeli. Ekranlar tek süreçte art arda oynatılır (bot bir kez açılır). Sonuç, her ekranı kendi sürecinde açmakla aynı olmalı; biri süreci düşürürse ötekilerinki kaybolmamalı.
import assert from "node:assert/strict";
import { test } from "node:test";
import { ekranlariCek, kopyada, oynat } from "../tools/onarim/is.mjs";
import { dosyaBasina, tehlikeliIslevler } from "../tools/onarim/kapi.mjs";
import { ornekKaset } from "../tools/onarim/ornek.mjs";
import { BASLIK, boz, DOSYA, o, saglam } from "./onarici_ornegi.mjs";

const EKRANLAR = ["/panel", "/kuyruk", "/is a1", "/istatistik", "/takvim", "/kusur g0 el 1", "/fikir", "/kazanc"];
const oz = ({ mesajlar, etkiler, kosan, okunan }) => ({ mesajlar, etkiler, kosan, okunan });

test("art arda oynatılan ekran, kendi sürecinde açılanla aynı mesajı, işi ve çalışan işlevleri verir", () =>
  kopyada(saglam, async (klasor) => {
    const birlikte = await ekranlariCek(klasor, true, EKRANLAR);
    assert.deepEqual(Object.keys(birlikte), EKRANLAR);
    assert.match(birlikte["/kuyruk"].mesajlar[0].metin, /./);
    for (const dokun of EKRANLAR) assert.deepEqual(oz(birlikte[dokun]), oz(await oynat(klasor, { ...ornekKaset({ dokun }), izle: true })), dokun);
  }));

test("geride kalan iş sonraki ekranın mesajlarına karışmaz, saat ve zar her ekranda baştan başlar", async () => {
  const gec = `  ${o}.env.CHAT_MEMORY.get("x").then(() => setTimeout(() => ${o}.a.tgCall(${o}.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: 1, text: "geç kalan" }), 1));\n  await ${o}.a.tgCall(${o}.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: 1, text: "zar " + Math.random() });`;
  await kopyada({ ...saglam, [DOSYA]: boz(saglam[DOSYA], gec) }, async (klasor) => {
    const s = await oynat(klasor, ["/kuyruk", "/istatistik", "/kuyruk", "/takvim"].map((dokun) => ornekKaset({ dokun })));
    for (const i of [1, 3]) assert.ok(!JSON.stringify(s[i].mesajlar).includes("geç kalan"), "başka ekranın işi karıştı");
    const zar = s.map((x) => x.mesajlar.find((m) => m.metin.startsWith("zar "))?.metin);
    assert.ok(zar[0] && zar[0] === zar[2], "aynı ekran aynı zarı görmeli");
  });
});

test("süreci düşüren ekran yalnız kendini düşürür: ötekiler yine açılır", () =>
  kopyada({ ...saglam, [DOSYA]: saglam[DOSYA].replace(BASLIK, () => `${BASLIK}\n  process.exit(3);`) }, async (klasor) => {
    const s = await ekranlariCek(klasor, false, EKRANLAR.slice(0, 4));
    assert.equal(s["/kuyruk"].hata, "çalışmadı");
    for (const dokun of ["/panel", "/istatistik"]) assert.deepEqual([s[dokun].hata, s[dokun].mesajlar.length > 0], ["", true], dokun);
  }));

test("değişmeyen dosya baştan okunmaz, değişen dosyadaki tehlikeli işlev yine görülür", () => {
  let okuma = 0;
  const say = dosyaBasina((dosya, kod) => (okuma++, `${dosya}:${kod.length}`));
  assert.deepEqual([say("a.js", "xx"), say("a.js", "xx"), say("b.js", "xx"), say("a.js", "xxx"), say("a.js", "xx"), okuma], ["a.js:2", "a.js:2", "b.js:2", "a.js:3", "a.js:2", 3]);
  const ek = '\nconst aracisi = (o) => yeniYazan(o);\nexport async function yeniYazan(o) { await o.env.CHAT_MEMORY.put("uret_kuyruk", "[]"); }\n';
  const once = tehlikeliIslevler(saglam).kotu, sonra = tehlikeliIslevler({ ...saglam, [DOSYA]: saglam[DOSYA] + ek }).kotu;
  assert.deepEqual([...sonra].filter((x) => !once.has(x)).sort(), ["aracisi", "yeniYazan"]);
  assert.deepEqual(tehlikeliIslevler(saglam).kotu, once);
});
