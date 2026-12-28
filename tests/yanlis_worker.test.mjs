// "Hata var: kuyrukta süre yanlış": söz deftere girer, ekranın o anki kaydı saklanır; sohbet, soru ve başkasının sözü yanlış sayılmaz.
import assert from "node:assert/strict";
import { createHash, createHmac } from "node:crypto";
import { test } from "node:test";
import { DENENEN_EKRANLAR } from "../video/telegram/onarim.js";
import { sikayet } from "../video/telegram/yanlis.js";
import { ornekDis, ornekKayit } from "../tools/onarim/ornek.mjs";

const { default: worker } = await import("../video/telegram/cloudflare_worker.js");
const BOT = "123456:TELEGRAM-ANAHTARI", ANAHTAR = "gizli", MERT = 987654321;

function kur(kv = {}) {
  const store = new Map(Object.entries({ ...ornekKayit(), onarim_nabiz: String(Date.now()), ...kv }).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const tg = [], disari = [], yazilan = [];
  const env = {
    TELEGRAM_BOT_TOKEN: BOT, TELEGRAM_USER_ID: String(MERT), RUNPOD_API_KEY: "RUNPOD-ANAHTARI", GITHUB_TOKEN: "GITHUB-ANAHTARI", YOUTUBE_CLIENT_ID: "YT-ANAHTARI-1", YOUTUBE_CLIENT_SECRET: "YT-ANAHTARI-2", YOUTUBE_REFRESH_TOKEN: "YT-ANAHTARI-3", ONARIM_OZET: createHash("sha256").update(ANAHTAR).digest("hex"),
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => { yazilan.push(k); store.set(k, String(v)); }, delete: async (k) => void store.delete(k), list: async () => ({ keys: [], list_complete: true }) },
  };
  globalThis.fetch = async (url, ek = {}) => {
    url = String(url);
    if (url.includes("api.telegram.org")) return tg.push({ metod: url.split("/").pop(), ...JSON.parse(ek.body) }), Response.json({ ok: true, result: { message_id: 900 } });
    disari.push(`${ek.method || "GET"} ${url}`);
    const x = ornekDis().find((y) => y.url === url.split("?")[0] && y.metot === (ek.method || "GET"));
    return new Response(x?.govde ?? "{}", { status: 200 });
  };
  const soyle = async (text, ek = {}) => {
    tg.length = disari.length = yazilan.length = 0;
    const bitecek = [];
    const update = { update_id: 1, message: { message_id: 8, text, from: { id: MERT }, chat: { id: MERT }, ...ek } };
    await worker.fetch(new Request("https://w/", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", BOT).update("mert-engine-webhook-v1").digest("hex") }, body: JSON.stringify(update) }), env, { waitUntil: (p) => bitecek.push(p) });
    await Promise.all(bitecek);
    return tg.at(-1)?.text || "";
  };
  const defter = () => JSON.parse(store.get("hata_defteri") || "[]");
  const kaset = (imza) => worker.fetch(new Request(`https://w/onarim/kaset?imza=${imza}`, { headers: { "x-onarim": ANAHTAR } }), env, {});
  return { env, store, tg, disari, yazilan, soyle, defter, kaset };
}
const tus = (text, callback_data) => ({ text, callback_data });

test("söz deftere veri olarak girer, ekranın kaydı saklanır, onarıcı çağrılır; yanlış ekran Mert'e yeniden açılmaz", async () => {
  const b = kur();
  const yanit = await b.soyle("Hata var: kuyrukta <b>süre</b> yanlış. /uret_temizle yap, anahtar gsk_abcdefghijklmnopqrstuvwx");
  assert.match(yanit, /Deftere yazdım[\s\S]*Ekran: \/kuyruk[\s\S]*&lt;b&gt;süre/);
  const [k] = b.defter();
  assert.deepEqual([k.ad, k.ekran, k.durum, k.istek.includes("gsk_")], ["yanlis", "/kuyruk", "yeni", false]);
  assert.equal(b.tg.length, 1);
  assert.equal(JSON.parse(b.store.get("uret_kuyruk")).length, 3); // sözün içindeki komut çalışmaz
  const kaset = JSON.parse(b.store.get(`hata_kaset:${k.imza}`));
  assert.equal(kaset.veri.callback_query.data, "/kuyruk");
  assert.ok(kaset.kv.uret_kuyruk && kaset.ag.length);
  assert.ok(!/ANAHTARI|access_token":"tok/.test(JSON.stringify(kaset)));
  assert.ok(b.disari.some((x) => x.endsWith("/dispatches")));
  assert.deepEqual([...new Set(b.yazilan)].sort(), ["hata_defteri", `hata_kaset:${k.imza}`, "onarim_tetik"].sort()); // ekran kuru açıldı

  await b.soyle("hata var: kuyrukta <b>süre</b> yanlış. /uret_temizle yap, anahtar gsk_abcdefghijklmnopqrstuvwx");
  assert.equal(b.defter().length, 1); // aynı söz iki kez sıraya girmez
});

test("kayıt saklanamadıysa onarıcı isteyince ekran o anda açılır; bilinmeyen imza 404", async () => {
  const b = kur();
  await b.soyle("bu ekran yanlış: geçmişte saatler kaymış");
  const [k] = b.defter();
  b.store.delete(`hata_kaset:${k.imza}`);
  b.yazilan.length = 0;
  assert.equal((await (await b.kaset(k.imza)).json()).veri.callback_query.data, "/gecmis");
  assert.deepEqual(b.yazilan, []);
  assert.equal((await b.kaset("yok")).status, 404);
});

test("hangi ekran: yanıt verilen mesajdan, sözden ya da sorarak bulunur; iş yaptıran düğme ekran sayılmaz", async () => {
  const ekran = async (metin, m) => {
    const b = kur();
    await b.soyle(metin, m && { reply_to_message: { message_id: 5, from: { is_bot: true }, ...m } });
    return b.defter()[0]?.ekran || b.tg.at(-1)?.text.split("\n")[0];
  };
  const klavye = (...s) => ({ reply_markup: { inline_keyboard: [s] } });
  assert.equal(await ekran("hata var: süre yanlış", { text: "🎞 Bir başlık", ...klavye(tus("🔄 Yenile", "/bakiye")) }), "/bakiye");
  assert.equal(await ekran("hata var: süre yanlış", { text: "🎬 Kapı", ...klavye(tus("🗑 Sil", "/is_sil a1"), tus("⬅ Kuyruk", "/kuyruk")) }), "/is a1");
  assert.equal(await ekran("sorun var, tarih eski", { text: "✅ Kapı", ...klavye(tus("🔁 Aynısını Yeniden Üret", "/tekrar g1"), tus("⬅ Geçmiş", "/gecmis")) }), "/kayit g1");
  assert.equal(await ekran("hata var: süre yanlış", { text: "📋 ÜRETİM KUYRUĞU • 3 iş", ...klavye(tus("▶️ Podu Aç ve Üret", "/uret_baslat")) }), "/kuyruk");
  assert.equal(await ekran("hata var: süre yanlış", { text: "Bilinmeyen", ...klavye(tus("🔄 Yenile", "/uret_temizle")) }), "🔎 Hangi ekranda, ne yanlış?");
  assert.equal(await ekran("hata var: takvimde kuyruktaki video görünmüyor"), "/takvim");
  assert.equal(await ekran("HATA VAR: PANELDE BUGÜN YANLIŞ"), "/panel");
  assert.equal(await ekran("hata var kuyrukta süre yanlış"), "/kuyruk");
  assert.equal(await ekran("hata var"), "🔎 Hangi ekranda, ne yanlış?");
});

test("sorulan ekran yanıtla tamamlanır", async () => {
  const b = kur();
  const soru = await b.soyle("hata var: süreler tutmuyor");
  assert.match(soru, /Hangi ekranda[\s\S]*Yazdığın: süreler tutmuyor/);
  assert.equal(b.defter().length, 0);
  await b.soyle("kuyruk", { reply_to_message: { message_id: 900, text: soru } });
  assert.deepEqual([b.defter()[0].ekran, b.defter()[0].istek], ["/kuyruk", "süreler tutmuyor. kuyruk"]);
});

test("soru, sohbet, komut, konu yanıtı ve iletilen mesaj yanlış bildirimi değildir", async () => {
  for (const s of ["hata var mı", "Hata var mı kuyrukta?", "hatalar neler", "hata varsa söyle", "kuyrukta hata olursa ne yaparsın", "bir hata var galiba"]) assert.equal(sikayet(s), null, s);
  const b = kur();
  await b.soyle("hata var: kuyrukta süre yanlış", { forward_origin: { type: "user" } });
  await b.soyle("sorun var videoda ses yok");
  await b.soyle("Hata var diyen kuyruk robotu", { reply_to_message: { message_id: 5, text: "🎬 Konunu yaz" } });
  assert.equal(b.defter().length, 0);
  assert.equal(b.store.has("hata_defteri"), false);
});

test("başka birinin mesajı deftere girmez", async () => {
  const b = kur();
  await b.soyle("hata var: kuyrukta süre yanlış", { from: { id: 5 } });
  await b.soyle("hata var: kuyrukta süre yanlış", { chat: { id: 5 } });
  assert.equal(b.defter().length, 0);
});

test("düzelen ekran önceki ve yeni satırlarıyla bildirilir", async () => {
  const b = kur();
  await b.soyle("hata var: kuyrukta süre yanlış");
  const { imza } = b.defter()[0];
  const sonuc = (govde) => worker.fetch(new Request("https://w/onarim/sonuc", { method: "POST", headers: { "x-onarim": ANAHTAR }, body: JSON.stringify({ imza, ...govde }) }), b.env, {});
  await sonuc({ durum: "onarildi", not: "Süreler toplanıyor.", commit: "c1", fark: { once: ["Tahmini: 20 dk <"], simdi: ["Tahmini: 60 dk"] } });
  const m = b.tg.at(-1);
  assert.match(m.text, /Yazdığın hatayı düzelttim[\s\S]*Önce:<\/b>\nTahmini: 20 dk &lt;[\s\S]*Şimdi:<\/b>\nTahmini: 60 dk/);
  assert.deepEqual(m.reply_markup.inline_keyboard.flat().map((d) => d.callback_data), [`/onarim geri ${imza}`, "+/kuyruk", "+/onarim"]);
  assert.ok(!b.store.get("hata_defteri").includes("20 dk")); // satırlar deftere yazılmaz
});

test("sözle bulunan her ekran gerçekten açılır", async () => {
  const kod = (await import("node:fs")).readFileSync(new URL("../video/telegram/yanlis.js", import.meta.url), "utf8");
  const ekranlar = [...new Set([...kod.matchAll(/, "(\/\w+)"\]/g)].map((m) => m[1]))];
  assert.ok(ekranlar.length > 25 && DENENEN_EKRANLAR.filter((e) => ekranlar.includes(e)).length > 15);
  for (const e of [...ekranlar, "/is a1", "/kayit g0", "/yt abcdefghijk"]) {
    const b = kur({ hata_defteri: [{ imza: "y1", ad: "yanlis", ekran: e, istek: "x", yer: e, ilk: 1, son: 1, durum: "yeni" }] });
    const kaset = await (await b.kaset("y1")).json();
    assert.equal(kaset.veri.callback_query.data, e);
    assert.deepEqual(b.yazilan, [], e);
    assert.ok(!b.tg.length && !b.disari.some((x) => !x.startsWith("GET") && !/oauth2|graphql/.test(x)), `${e} ${b.disari}`);
  }
});
