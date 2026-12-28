// Kanal imzası: seçilmediyse iş değişmemeli, seçildiyse yeni işlere yazılmalı, bozuk yazı kaydedilmemeli.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { videoAyari } from "../video/telegram/ayar.js";

const worker = (await import("../video/telegram/cloudflare_worker.js")).default;
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };

function kur(kv = {}) {
  const store = new Map(Object.entries(kv)), tg = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K",
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) },
  };
  globalThis.fetch = async (url, init = {}) => {
    if (String(url).includes("api.telegram.org")) tg.push(JSON.parse(init.body || "{}"));
    return Response.json({ ok: true, result: { message_id: 9 } });
  };
  const yolla = async (govde) => {
    let p;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(govde) }), env, { waitUntil: (x) => (p = x) });
    await p;
  };
  const son = () => tg.filter((m) => m.text).at(-1);
  return {
    store, son,
    dokun: (data) => yolla({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    yanitla: (text) => yolla({ update_id: 1, message: { message_id: 8, text, from: { id: 42 }, chat: { id: 42 }, reply_to_message: { text: son().text } } }),
    tuslar: () => son().reply_markup.inline_keyboard.flat().map((t) => t.callback_data),
    ayar: () => videoAyari(env, async (_, k, v = null) => store.get(k) ?? v),
  };
}

test("seçilmediyse ekranda bugünkü ad görünür, işe hiçbir şey yazılmaz", async () => {
  const b = kur();
  await b.dokun("/altyazi");
  assert.ok(b.tuslar().includes("/imza"));
  await b.dokun("/imza");
  assert.match(b.son().text, /KANAL İMZASI: SessizKazanç/);
  assert.deepEqual(b.tuslar(), ["/imza yaz", "/imza yok", "/imza abone ac", "/altyazi", "/panel"]);
  assert.equal("imza" in (await b.ayar()), false);
});

test("yazılan imza temizlenip kaydedilir; imzasız ve varsayılana dönüş çalışır", async () => {
  const b = kur();
  await b.dokun("/imza yaz");
  await b.yanitla("🎬 @Gece  Işığı: \"yeni\"");
  assert.match(b.son().text, /✅[\s\S]*İMZASI: @Gece Işığı yeni/);
  assert.equal((await b.ayar()).imza, "@Gece Işığı yeni");
  await b.dokun("/imza yok");
  assert.match(b.son().text, /İMZASI: yok/);
  assert.equal((await b.ayar()).imza, "");
  await b.dokun("/imza varsayilan");
  assert.equal((await b.ayar()).imza, "SessizKazanç");
});

test("çok uzun ya da çizilemeyen yazı imzayı değiştirmez, nedeni söylenir", async () => {
  const b = kur({ wiz_imza: "Eski" });
  for (const [metin, neden] of [["a".repeat(25), /en çok 24 harf[\s\S]*İMZASI: Eski/], ["🎬🎬", /çizilebilecek harf yok[\s\S]*İMZASI: Eski/]]) {
    await b.dokun("/imza yaz");
    await b.yanitla(metin);
    assert.match(b.son().text, neden);
  }
  assert.equal(b.store.get("wiz_imza"), "Eski");
});

test("sondaki Abone Ol etiketi kapalı gelir, tek düğmeyle açılıp kapanır, imzaya dokunmaz", async () => {
  const b = kur({ wiz_imza: "Eski" });
  await b.dokun("/imza");
  assert.match(b.son().text, /Sonda Abone Ol: kapalı/);
  assert.equal("abone" in (await b.ayar()), false);
  await b.dokun("/imza abone ac");
  assert.match(b.son().text, /İMZASI: Eski[\s\S]*Sonda Abone Ol: açık/);
  assert.ok(b.tuslar().includes("/imza abone kapat"));
  assert.equal((await b.ayar()).abone, true);
  await b.dokun("/imza abone kapat");
  assert.match(b.son().text, /Sonda Abone Ol: kapalı/);
  assert.equal("abone" in (await b.ayar()), false);
  await b.dokun("/imza abone"); // yarım komut hiçbir şeyi değiştirmez
  assert.deepEqual([b.store.get("wiz_abone"), b.store.get("wiz_imza")], ["", "Eski"]);
});
