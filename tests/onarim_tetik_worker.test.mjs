// Bot onarıcıyı kendisi başlatır: GitHub'ın zamanlayıcısı saatlerce gecikebiliyor.
import assert from "node:assert/strict";
import { test } from "node:test";
import { onarimKomutu, onarimNobeti } from "../video/telegram/onarim.js";

const DK = 60000;
function bot({ kv = {}, jeton = "github_pat_x", yanit = 204 } = {}) {
  const kayit = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)])), giden = [], mesajlar = [];
  globalThis.fetch = async (url, ek) => {
    giden.push({ url: String(url), ek });
    return new Response(yanit === 204 ? null : "{}", { status: yanit });
  };
  const tgCall = async (_, metod, veri) => (mesajlar.push(veri), { ok: true, result: { message_id: 1 } });
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", GITHUB_TOKEN: jeton,
    CHAT_MEMORY: { get: async (k, t) => { const v = kayit.get(k) ?? null; return v && (t?.type || t) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void kayit.set(k, String(v)), delete: async (k) => void kayit.delete(k) },
  };
  return { o: { env, chatId: "42", messageId: null, a: { tgCall, GITHUB_REPO: "a/b", kvGet: async (e, k, v = null, t = "text") => (await e.CHAT_MEMORY.get(k, t)) ?? v } }, kayit, giden, mesajlar };
}
const hata = (durum) => ({ imza: "x1", ad: "TypeError", yer: "/kuyruk", durum, degisti: Date.now(), son: Date.now() });
const nabiz = (dk) => String(Date.now() - dk * DK);

test("işi olan bot onarıcıyı çağırır; işi yoksa saatte bir, kapalıysa ve video üretilirken hiç", async () => {
  const say = async (kv, ek) => { const b = bot({ kv, ...ek }); await onarimNobeti(b.o); return b; };
  const b = await say({ hata_defteri: [hata("yeni")], onarim_nabiz: nabiz(5) });
  assert.equal(b.giden[0].url, "https://api.github.com/repos/a/b/dispatches");
  assert.deepEqual(JSON.parse(b.giden[0].ek.body), { event_type: "bot-onarim" });
  await onarimNobeti(b.o); // az önce çağrıldı, aynı iş için ikinci koşu açılmaz
  assert.equal(b.giden.length, 1);
  assert.equal((await say({ hata_defteri: [hata("onarildi")], onarim_nabiz: nabiz(5) })).giden.length, 0);
  assert.equal((await say({ onarim_nabiz: nabiz(70) })).giden.length, 1);
  assert.equal((await say({ hata_defteri: [hata("yeni")], onarim_kapali: "1", onarim_nabiz: nabiz(70) })).giden.length, 0);
  assert.equal((await say({ onarim_geri: "x1", onarim_kapali: "1", onarim_nabiz: nabiz(5) })).giden.length, 1); // geri alma kapalıyken de yapılır
  assert.equal((await say({ hata_defteri: [hata("yeni")], onarim_nabiz: nabiz(70), uretim_durum: { id: "a1", baslik: "x", asama: "çizim", ts: Date.now() } })).giden.length, 0);
  assert.equal((await say({ hata_defteri: [hata("yeni")], onarim_nabiz: nabiz(70) }, { yanit: 500 })).giden.length, 1);
  assert.equal((await say({ hata_defteri: [hata("yeni")], onarim_nabiz: nabiz(70) }, { jeton: "" })).giden.length, 0);
});

test("istek yazılınca hemen başlar; anahtar yoksa ya da reddedilirse ekran bunu ve çözümünü yazar", async () => {
  const yaz = async (ek) => { const b = bot(ek); await onarimKomutu("/gelistir", "/gelistir Kuyrukta süre yazsın".split(" "), b.o); return { ...b, ekran: JSON.stringify(b.mesajlar) }; };
  const b = await yaz();
  assert.equal(b.giden.length, 1);
  assert.ok(!b.ekran.includes("GitHub anahtarı"));
  assert.match((await yaz({ jeton: "" })).ekran, /GitHub anahtarı yok.*\/anahtarlar github/);
  assert.match((await yaz({ yanit: 403 })).ekran, /kabul edilmedi \(HTTP 403\).*\/anahtarlar github/);
});
