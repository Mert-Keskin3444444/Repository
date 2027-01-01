// Bot onarıcıyı kendisi başlatır: GitHub'ın zamanlayıcısı saatlerce gecikebiliyor.
import assert from "node:assert/strict";
import { test } from "node:test";
import { onarimKomutu, onarimNobeti } from "../video/telegram/onarim.js";

const DK = 60000;
function bot({ kv = {}, jeton = "github_pat_x", yanit = 204, biter } = {}) {
  const kayit = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)])), giden = [], mesajlar = [];
  globalThis.fetch = async (url, ek) => {
    giden.push({ url: String(url), ek });
    return new Response(yanit === 204 ? null : "{}", { status: yanit, headers: biter ? { "GitHub-Authentication-Token-Expiration": biter } : {} });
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

test("GitHub anahtarı bitmeden 14 gün önce ve geçersiz olunca yazılır; aynı haber üç gün yinelenmez", async () => {
  const bak = async (ek, kv = {}) => { const b = bot({ kv: { onarim_nabiz: nabiz(70), ...kv }, ...ek }); await onarimNobeti(b.o); return { ...b, yazi: b.mesajlar.map((m) => m.text).join("\n") }; };
  const gun = (n) => new Date(Date.now() + n * 1440 * DK - DK).toISOString().slice(0, 19).replace("T", " ");
  const b = await bak({ biter: `${gun(9)} UTC` });
  assert.match(b.yazi, /GITHUB ANAHTARI 9 GÜN SONRA BİTİYOR/);
  assert.match(JSON.stringify(b.mesajlar[0].reply_markup), /\/anahtarlar github/);
  b.kayit.delete("onarim_tetik"); // bir sonraki saatlik çağrı
  await onarimNobeti(b.o);
  assert.equal(b.giden.length, 2);
  assert.equal(b.mesajlar.length, 1);
  assert.match((await bak({ biter: `${gun(9)} +0000` })).yazi, /9 GÜN SONRA/); // GitHub iki biçimde yazabiliyor
  assert.match((await bak({ yanit: 401 })).yazi, /GITHUB ANAHTARI GEÇERSİZ/);
  // Süresiz ya da daha uzun süreli anahtar, geçici hata ve eksik yetki haber verilmez.
  for (const ek of [{}, { biter: `${gun(40)} UTC` }, { biter: "bilinmiyor" }, { yanit: 503 }, { yanit: 403 }]) assert.equal((await bak(ek)).mesajlar.length, 0, JSON.stringify(ek));
});

test("internet araması günde bir kez denenir, kaç sonuç geldiği yazılır; arama çökse de nöbet sürer", async () => {
  const b = bot({ kv: { onarim_nabiz: nabiz(5) } });
  let arandi = 0, sonuc = () => "- bir\n- iki";
  b.o.a.webSearch = async () => (arandi++, sonuc());
  const olcum = () => JSON.parse(b.kayit.get("arama_olcumu"));
  await onarimNobeti(b.o);
  await onarimNobeti(b.o);
  assert.equal(arandi, 1);
  assert.deepEqual([olcum().n, olcum().yedek, olcum().hava, olcum().deprem], [2, 0, 0, 0]); // bu denemede öteki kaynaklar yanıt vermiyor
  b.kayit.set("arama_olcumu", JSON.stringify({ gun: "2026-01-01", n: 2 }));
  sonuc = () => "";
  await onarimNobeti(b.o);
  assert.equal(olcum().n, 0); // boş dönen arama da sayıdır
  b.kayit.set("arama_olcumu", JSON.stringify({ gun: "2026-01-01", n: 2 }));
  sonuc = () => { throw new Error("ağ"); };
  await onarimNobeti(b.o);
  assert.deepEqual([olcum().gun > "2026-01-01", olcum().n], [true, 0]);
});
