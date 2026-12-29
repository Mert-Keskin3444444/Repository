// Key'le giriş: key'i olmayanın yazdığı hiçbir komuta ve yapay zekâya ulaşmaz; kurucu, admin ve kullanıcı ne açabilir; süre, kapatma, istek.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { readFileSync, readdirSync } from "node:fs";
import { test } from "node:test";
import { keyOku, keySuresi, kurucuKeyi, sureYaz, yetkisi } from "../video/telegram/keyler.js";
import { OrtakDeger } from "../video/telegram/kv.js";
import { kurucuBaglantisi } from "../video/telegram/site.js";
import { yapabilir } from "../video/telegram/yetki.js";
import { nesneTaklit } from "./nesne_taklit.mjs";
import { runpodTaklit } from "./runpod_taklit.mjs";

const { default: worker, SenaryoYazari } = await import("../video/telegram/cloudflare_worker.js");
const MERT = 42, ALI = 7, VID = "abcdefghijk", GUN = 86400000;
const is = (id, ek = {}) => ({ id, konu: `Konu ${id}`, tarz: "anime", baslik: `Başlık ${id}`, aciklama: "A", ilk_yorum: "Y", etiketler: ["a"], sahne_promptlari: ["p"], seslendirmeler: ["s"], sure: 15, sahne: 1, cozunurluk: "720p60", yayin_turu: "short", tts: "piper", ...ek });

function kur({ kv = {}, acik = true, iste = true, bozuk = false } = {}) {
  const store = new Map(Object.entries({ uret_kuyruk: [is("a1")], ...(acik ? { kurucu_giris: { ts: 1 } } : {}), ...kv }).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const tg = [], disari = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: String(MERT), RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", ...(iste ? { KURUCU_KEYI: "iste" } : {}),
    CHAT_MEMORY: {
      get: async (k, o) => { if (bozuk) throw new Error("KV yok"); const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => void store.set(k, String(v)), delete: async (k) => void store.delete(k), list: async () => ({ keys: [], list_complete: true }),
    },
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (url.includes("api.telegram.org")) {
      const metod = url.split("/").pop();
      tg.push({ metod, ...(typeof init.body === "string" ? JSON.parse(init.body) : {}) });
      return Response.json({ ok: true, result: metod === "getMe" ? { username: "mert_bot" } : { message_id: 900, url: "https://w/" } });
    }
    disari.push(url);
    if (url.includes("runpod.io")) return runpodTaklit(url, init, [], { pods: [], bakiye: 9.5, saatlik: 0 });
    return Response.json({});
  };
  const gonder = async (update) => {
    tg.length = disari.length = 0;
    const bitecek = [];
    await worker.fetch(new Request("https://w/", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") }, body: JSON.stringify(update) }), env, { waitUntil: (p) => bitecek.push(p) });
    await Promise.all(bitecek);
    return tg.filter((m) => m.text);
  };
  const kisi = (id) => ({ id, is_bot: false, first_name: id === MERT ? "Mert" : "Ali", last_name: "Y<b>", ...(id === MERT ? {} : { username: "ali_y" }) });
  const yaz = (id, text, ek = {}) => gonder({ update_id: 1, message: { message_id: 8, from: kisi(id), chat: { id, type: "private" }, ...(text === null ? {} : { text }), ...ek } });
  const bas = (id, data) => gonder({ update_id: 2, callback_query: { id: "c", data, from: kisi(id), message: { message_id: 9, from: { id: 1, is_bot: true }, chat: { id, type: "private" }, text: "x" } } });
  const son = () => tg.filter((m) => m.text).at(-1);
  const json = (k) => JSON.parse(store.get(k) || "null");
  /** Mert key açar; key'in kendisini kartından okur. */
  const keyAc = async (tur, sure = "suresiz") => { await bas(MERT, `/key ac ${tur} ${sure}`); return son().text.match(/<code>(.+?)<\/code>/)[1]; };
  return { env, store, tg, disari, yaz, bas, son, json, keyAc };
}
const tuslar = (m) => (m?.reply_markup?.inline_keyboard || []).flat();
const cerez = (r) => r.headers.get("set-cookie")?.match(/oturum=([^;]*)/)?.[1];
const komutlar = (m) => tuslar(m).map((t) => t.callback_data).filter(Boolean);

test("key'i olmayan ne yazarsa yazsın, ne gönderirse göndersin: yazdığı yapay zekâya, RunPod'a, kuyruğa ve Mert'e gitmez", async () => {
  const b = kur();
  const once = JSON.stringify([...b.store]);
  const denemeler = [
    ["merhaba, bana bir şiir yaz"], ["/panel"], ["/uret Kayıp yıldız"], ["/uret_baslat"], ["/key"], ["/key ac admin suresiz"], ["/start"], ["/start site"], ["/site"], ["/anahtarlar"], ["/istek"], ["UYE-ABCDE-AAAA-BBBB-CCCC-DDDD"], ["gsk_abcdefghijklmnopqrstuvwxyz0123456789"],
    ["Pıt yıldızı bulur", { reply_to_message: { message_id: 3, text: "🎬 Videon ne anlatsın?", from: { id: 1, is_bot: true } } }], ["süresiz", { reply_to_message: { message_id: 3, text: "⏱ Key ne kadar sürsün?\n(admin)", from: { id: 1, is_bot: true } } }],
    [null, { voice: { file_id: "v" } }], [null, { photo: [{ file_id: "f" }], caption: "bu ne?" }], [null, { document: { file_id: "d", file_name: "mert_yedek_1.json", file_size: 10 } }], [null, { video: { file_id: "vv" } }], [null, { sticker: { file_id: "s" } }],
  ];
  for (const [text, ek] of denemeler) {
    const yanit = (await b.yaz(ALI, text, ek)).filter((m) => String(m.chat_id) !== String(MERT) || !/^🚪 <b>Biri girmeyi denedi/.test(m.text)); // key deneyeni Mert duyar
    assert.equal(yanit.length, 1, String(text));
    assert.equal(yanit[0].chat_id, ALI);
    assert.match(yanit[0].text, /key/i);
    assert.deepEqual(b.disari, [], String(text));
  }
  for (const d of ["/panel", "+/uret_baslat", "/key gir", "/key pod ABCDE ac", "/hepsinikapat", "/yayinla abcdefghijk"]) {
    assert.match((await b.bas(ALI, d)).at(-1).text, /Bu bot key'le açılır/, d);
    assert.deepEqual(b.disari, []);
  }
  assert.equal(JSON.stringify([...b.store].filter(([k]) => k !== "webhook_dogrulandi" && k !== "key_deneyen_bot")), once);
});

test("key'siz deneyen deftere yazılır: Mert kim, ne zaman, kaç kez görür; yazdığı ve denediği key saklanmaz", async () => {
  const b = kur(), YANLIS = "UYE-ABCDE-AAAA-BBBB-CCCC-DDDD";
  await b.bas(MERT, "/key");
  assert.ok(tuslar(b.son()).some((t) => t.text === "🚪 Key'siz Deneyenler (0)" && t.callback_data === "/key deneyen"));
  await b.bas(MERT, "/key deneyen");
  assert.match(b.son().text, /Key'siz deneyen olmadı/);

  assert.deepEqual((await b.yaz(ALI, "gizli bir söz")).map((m) => m.chat_id), [ALI], "yalnız yazana haber verilmez");
  const uyari = (await b.yaz(ALI, YANLIS)).find((m) => String(m.chat_id) === String(MERT));
  assert.match(uyari.text, /Biri girmeyi denedi, giremedi<\/b>\nAli Y&lt;b&gt; \(@ali_y\)\nGeçersiz key yazdı/);
  assert.ok(!(await b.yaz(ALI, YANLIS)).some((m) => String(m.chat_id) === String(MERT)), "aynı kişi için günde bir haber");
  await b.bas(MERT, "/key deneyen");
  assert.match(b.son().text, /Ali Y&lt;b&gt; \(@ali_y\)<\/b>\nGeçersiz key yazdı\n3 kez • ilk \d\d\.\d\d \d\d:\d\d, son \d\d\.\d\d \d\d:\d\d/);
  assert.doesNotMatch(b.store.get("key_deneyen_bot"), /gizli|ABCDE/);

  // Key'iyle giren artık bu listede durmaz; key'i kapanınca denerse geri gelir
  await b.yaz(ALI, await b.keyAc("uye"));
  await b.bas(MERT, "/key deneyen");
  assert.match(b.son().text, /Key'siz deneyen olmadı/);
  await b.bas(MERT, `/key kapat ${b.json("keyler")[0].id}`);
  await b.yaz(ALI, "/panel");
  await b.bas(MERT, "/key deneyen");
  assert.match(b.son().text, /Key'i kapatıldıktan sonra yazdı\n4 kez/);
});

test("deneyenler defteri doldurulamaz: kişi ve gün sınırı, en çok üç haber; defter yazılamazsa kapı yine kapalıdır", async () => {
  const b = kur(), YANLIS = "ADMIN-ABCDE-AAAA-BBBB-CCCC-DDDD";
  let yazma = 0, haber = 0;
  const put = b.env.CHAT_MEMORY.put;
  b.env.CHAT_MEMORY.put = async (k, v) => { if (k.startsWith("key_deneyen")) yazma++; return put(k, v); };
  for (let i = 0; i < 25; i++) haber += (await b.yaz(ALI, YANLIS)).filter((m) => String(m.chat_id) === String(MERT)).length;
  assert.deepEqual([yazma, haber], [10, 1]);
  await b.bas(MERT, "/key deneyen");
  assert.match(b.son().text, /En az 10 kez/);
  for (let id = 100; id < 190; id++) haber += (await b.yaz(id, YANLIS)).filter((m) => String(m.chat_id) === String(MERT)).length;
  assert.deepEqual([yazma, haber, b.json("key_deneyen_bot").kisiler.length], [50, 3, 20]);
  await b.bas(MERT, "/key deneyen");
  assert.match(b.son().text, /bir kısmı yazılmadı/);
  assert.ok(b.son().text.length < 4096);
  const saat = Date.now;
  try {
    Date.now = () => saat() + GUN;
    await b.yaz(300, "merhaba");
    assert.equal(yazma, 51, "ertesi gün yeniden yazılır");
  } finally { Date.now = saat; }
  b.env.CHAT_MEMORY.put = async () => { throw new Error("KV dolu"); };
  const yanit = await b.yaz(ALI, YANLIS);
  assert.deepEqual([yanit.length, yanit[0].chat_id], [1, ALI]);
  assert.match(yanit[0].text, /geçersiz/);
});

test("Mert'in kurucu key'ini yazan başkası ayrıca söylenir, yine giremez", async () => {
  const b = kur();
  const yanit = await b.yaz(ALI, await kurucuKeyi(b.env));
  assert.match(yanit.find((m) => m.chat_id === ALI).text, /geçersiz/);
  assert.match(yanit.find((m) => String(m.chat_id) === String(MERT)).text, /Senin kurucu key'ini yazdı/);
  assert.match((await b.yaz(ALI, "/panel")).at(-1).text, /Bu bot key'le açılır/);
});

test("grupta kimseye yanıt verilmez; sahte webhook, site ve kuyruk uçları kapalıdır, podun ucu kendi anahtarıyla çalışır", async () => {
  const b = kur();
  for (const id of [MERT, ALI]) assert.equal((await b.yaz(id, "/panel", { chat: { id: -100, type: "supergroup" } })).length, 0);
  const iste = (yol, ek) => worker.fetch(new Request(`https://w${yol}`, ek), b.env, {});
  assert.equal((await iste("/", { method: "POST", body: JSON.stringify({ message: { from: { id: MERT }, chat: { id: MERT }, text: "/panel" } }) })).status, 401);
  for (const yol of ["/site/api/durum", "/kuyruk_api"]) assert.equal((await iste(yol)).status, 401, yol);
  for (const yol of ["/site/api/komut", "/site/api/giris", "/kuyruk_api/done"]) assert.equal((await iste(yol, { method: "POST", body: "{}" })).status, 401, yol);
  assert.equal((await (await iste("/kuyruk_api", { headers: { "x-mert-key": "K" } })).json()).queue.length, 1);
});

test("kurucu key'ini bir kez girer, oturumu hiç kapanmaz; key'i ona gösterilir, başkasında geçmez", async () => {
  const b = kur({ acik: false });
  const [m] = await b.yaz(MERT, "/panel");
  const key = await kurucuKeyi(b.env);
  assert.match(m.text, new RegExp(`KURUCU KEY[\\s\\S]*${key}`));
  assert.deepEqual(komutlar(m), ["/key gir"]);
  await b.yaz(MERT, "KURUCU-AAAA-BBBB-CCCC-DDDD");
  assert.equal(b.store.has("kurucu_giris"), false);

  assert.match((await b.yaz(ALI, key))[0].text, /geçersiz/); // Mert'in key'i sızsa bile yalnız onun hesabında
  assert.equal(b.store.has("kurucu_giris"), false);

  await b.yaz(MERT, ` ${key.toLowerCase().replaceAll("-", "–")} `); // telefon tireyi uzatır, harfi küçültür
  assert.match(b.son().text, /HOŞ GELDİN KURUCU/);
  assert.ok(b.tg.some((x) => x.metod === "deleteMessage"));
  const saat = Date.now;
  try {
    Date.now = () => saat() + 3650 * GUN;
    await b.yaz(MERT, "⚡ Panel");
    assert.ok(komutlar(b.son()).includes("/ayarlar"));
  } finally {
    Date.now = saat;
  }
  const c = kur({ acik: false });
  await c.bas(MERT, "/key gir");
  assert.match(c.son().text, /HOŞ GELDİN KURUCU/);
  await c.bas(MERT, "/panel");
  assert.ok(komutlar(c.son()).includes("/ayarlar"));
});

test("Mert hiç kilitlenmez: depo okunamazsa ya da ayar silinirse geçer; başkası o sırada da geçemez", async () => {
  const b = kur({ bozuk: true, acik: false });
  await b.yaz(MERT, "/ayarlar");
  assert.ok(!/KURUCU KEY/.test(b.tg.map((m) => m.text).join()));
  assert.match((await b.yaz(ALI, "/panel")).at(-1).text, /birazdan yeniden dene/);
  assert.deepEqual(b.disari, []);
  const c = kur({ iste: false, acik: false });
  await c.yaz(MERT, "/ayarlar");
  assert.ok(komutlar(c.son()).includes("/key"));
  assert.match((await c.yaz(ALI, "/panel")).at(-1).text, /Bu bot key'le açılır/);
});

test("Mert key açar: birim, sayı ve yazıyla süre; kartta key, süre ve gönderme bağlantısı durur", async () => {
  const b = kur();
  await b.bas(MERT, "/key");
  assert.ok(komutlar(b.son()).includes("/key yeni uye") && komutlar(b.son()).includes("/key yeni admin"));
  await b.bas(MERT, "/key yeni uye");
  for (const x of ["dakika", "saat", "gun", "hafta", "ay", "yil"]) {
    assert.ok(komutlar(b.son()).includes(`/key sure uye ${x}`), x);
    await b.bas(MERT, `/key sure uye ${x}`);
    assert.ok(tuslar(b.son()).length <= 8 && komutlar(b.son()).some((k) => k.startsWith("/key ac uye ") && k.endsWith(x)), x);
    await b.bas(MERT, "/key yeni uye");
  }
  const key = await b.keyAc("uye", "3 gun");
  assert.match(key, /^UYE-/);
  assert.match(b.son().text, /3 gün sayar[\s\S]*Açıldı: \d\d\.\d\d\.\d{4} \d\d:\d\d/);
  assert.ok(decodeURIComponent(tuslar(b.son())[0].url).includes(`https://t.me/mert_bot?start=${key}`));
  assert.ok(!b.store.get("keyler").includes(key.slice(-19))); // key'in kendisi saklanmaz
  await b.yaz(MERT, "1 yıl 2 ay", { reply_to_message: { message_id: 3, text: "⏱ Key ne kadar sürsün?\nBu mesaja yanıt olarak yaz\n(admin)", from: { id: 1, is_bot: true } } });
  assert.deepEqual(b.json("keyler").map((k) => [k.tur, k.sn / 86400]), [["admin", 425], ["uye", 3]]);
  // Kendi açtığı key'i kendi sohbetine yapıştırınca harcanmaz, yapay zekâya gitmez, kartı açılır.
  await b.yaz(MERT, key);
  assert.match(b.son().text, /daha kimse girmedi/);
  assert.deepEqual(b.disari, []);
});

test("kişi key'le girer: süre girince başlar, key tek kişiliktir, Mert kim olduğunu görür", async () => {
  const b = kur();
  const key = await b.keyAc("uye", "2 gun");
  const m = await b.yaz(ALI, `/start ${key}`); // bağlantıya dokunup Başlat'a bastı
  assert.match(m.find((x) => x.chat_id === ALI).text, /HOŞ GELDİN ALİ[\s\S]*2 gün kaldı/);
  assert.match(m.find((x) => String(x.chat_id) === "42").text, /Ali Y&lt;b&gt; \(@ali_y\)/);
  assert.match((await b.yaz(8, key))[0].text, /başkası kullanıyor/);
  const bos = await b.keyAc("admin"); // numarası doğru, gizli parçası uydurma: girmez, key harcanmaz
  assert.match((await b.yaz(8, bos.replace(/.{4}$/, (x) => (x === "AAAA" ? "BBBB" : "AAAA"))))[0].text, /geçersiz/);
  assert.match((await b.yaz(8, bos.replace("ADMIN", "UYE")))[0].text, /geçersiz/);
  assert.equal(b.json("keyler")[0].kisi, undefined);
  await b.bas(MERT, `/key sil ${b.json("keyler")[0].id} evet`);
  const [k] = b.json("keyler");
  assert.ok(Math.abs(k.bitis - Date.now() - 2 * GUN) < 5000);
  await b.bas(MERT, "/key liste");
  assert.match(b.son().text, /Ali Y&lt;b&gt; \(@ali_y\)[\s\S]*(?:1 gün 23 saat|2 gün) kaldı[\s\S]*Açıldı: [\s\S]*Girdi: /);
  await b.bas(MERT, `/key bak ${k.id}`);
  assert.match(b.son().text, /Kullanan: [\s\S]*@ali_y[\s\S]*Biter: \d\d\.\d\d\.\d{4}/);
});

test("süresi dolan ve kapatılan key anında kapanır, açık ekranın düğmesi de çalışmaz; süre eklenince ve açılınca geri gelir", async () => {
  const b = kur();
  await b.yaz(ALI, await b.keyAc("admin", "5 dakika"));
  const [{ id }] = b.json("keyler");
  await b.bas(ALI, "/kuyruk");
  assert.match(b.son().text, /Başlık a1/);
  const saat = Date.now;
  try {
    Date.now = () => saat() + 6 * 60000;
    assert.match((await b.bas(ALI, "/kuyruk")).at(-1).text, /süresi doldu/);
    assert.equal(await yetkisi(b.env, ALI), false); // yazarda bekleyen işi de koşmaz
    await b.bas(MERT, `/key ac ${id} 1 saat`);
    assert.match(b.tg.find((x) => x.chat_id === "7" && x.text).text, /uzadı: <b>1 saat kaldı/);
    await b.bas(ALI, "/kuyruk");
    assert.match(b.son().text, /Başlık a1/);
  } finally {
    Date.now = saat;
  }
  await b.bas(MERT, `/key kapat ${id}`);
  assert.match((await b.bas(ALI, "/kuyruk")).at(-1).text, /Key'in kapatıldı/);
  await b.bas(MERT, `/key geriac ${id}`);
  await b.bas(ALI, "/kuyruk");
  assert.match(b.son().text, /Başlık a1/);
  await b.bas(MERT, `/key sil ${id}`);
  assert.equal(b.json("keyler").length, 1); // önce sorar
  await b.bas(MERT, `/key sil ${id} evet`);
  assert.match((await b.bas(ALI, "/kuyruk")).at(-1).text, /Bu bot key'le açılır/);
});

test("admin video hazırlar; pod, yayın, ayar, hesap, anahtar, key ve site ona kapalıdır, sohbeti yapay zekâya gitmez", async () => {
  const b = kur({ kv: { uretim_gecmis: [{ id: "g1", baslik: "V", videoId: VID, durum: "onay", ts: Date.now(), res: "720p60", sure: 15 }] } });
  await b.yaz(ALI, await b.keyAc("admin"));
  await b.bas(ALI, "/panel");
  const acilan = new Set(["/panel"]);
  for (const k of acilan) { // admin'in gördüğü her düğme çalışır, hiçbiri kapalı bir işe götürmez
    await b.bas(ALI, k);
    assert.ok(b.son(), k);
    assert.ok(!/BURASI KURUCUNUN|^Hata:/m.test(b.son().text), `${k}: ${b.son().text}`);
    for (const v of b.tg.flatMap(komutlar)) if (!/^\+?\/(uret_(sec|tarz|rastgele|yenile|sil)|trend|dizi|konusma|secim|film|fikir|onizle|tekrar|devam)/.test(v)) acilan.add(v.replace(/^\+/, ""));
  }
  assert.ok(acilan.size > 8, String(acilan.size));
  const kapali = ["/uret_baslat", "/hepsinikapat", "/kapat a1 evet", `/yayinla ${VID}`, `/yt_gizle ${VID} evet`, "/yayin_mod auto", "/otopilot ac", "/otofabrika ac 3", "/ayarlar", "/video_ayar sure 60", "/anahtarlar", "/youtube_bagla", "/sosyal bagla", "/site cik", "/key", "/key ac admin suresiz", "/key kurucu", "/yedek al", "/onarim", "/gelistir x", "/uret_temizle evet", "/olustur_pod x", "/kazanc", "/imza yaz", "/sesim", "/asistan_yap x", "/kapanma 30 sn", "/bilinmeyen"];
  const once = b.store.get("uret_kuyruk") + b.store.get("keyler");
  for (const k of kapali) for (const yol of ["bas", "yaz"]) {
    await b[yol](ALI, k);
    assert.match(b.son().text, /BURASI KURUCUNUN/, k);
    assert.deepEqual(b.disari, [], k);
  }
  for (const [text, ek] of [["merhaba nasılsın"], ["podu aç"], ["gsk_abcdefghijklmnopqrstuvwxyz0123456789abcdefghijklmnop"], [null, { voice: { file_id: "v" } }], [null, { photo: [{ file_id: "f" }] }], ["Yeni Ad", { reply_to_message: { message_id: 3, text: "⏱ Key ne kadar sürsün?\n(admin)", from: { id: ALI, is_bot: false } } }], ["süresiz", { reply_to_message: { message_id: 3, text: "⏱ Key ne kadar sürsün?\n(admin)", from: { id: 1, is_bot: true } } }]]) {
    await b.yaz(ALI, text, ek);
    assert.match(b.son().text, /BURASI KURUCUNUN/, String(text));
    assert.deepEqual(b.disari, [], String(text));
  }
  assert.equal(b.store.get("uret_kuyruk") + b.store.get("keyler"), once);
  // Botun sorusunu kendi mesajıyla taklit edip ona yanıt verirse ayar değişmez.
  await b.yaz(ALI, "20 dakika", { reply_to_message: { message_id: 3, text: "⏱ Pod boşta kaç saniye ya da dakika beklesin?\n", from: { id: ALI, is_bot: false } } });
  assert.match(b.son().text, /BURASI KURUCUNUN/);
  assert.equal(b.store.has("pod_bosta_sn"), false);
  // Denetimde bulunan delikler: çift boşluk ve satır sonu, Buffer anahtarı, kapalı işlerin istemi, RunPod bakiyesi.
  for (const k of [`/duzenle  ytbaslik ${VID}`, "/fikir  oto ac", "/fikir\noto ac", "/start\tsite", "/gunler  ac", "buf_abcdefghijklmnop1234567890"]) {
    await b.yaz(ALI, k);
    assert.match(b.son().text, /BURASI KURUCUNUN/, k);
    assert.deepEqual(b.disari, [], k);
  }
  b.store.set("sosyal_istem", JSON.stringify({ ts: Date.now(), platform: "tiktok" }));
  const bot = (text) => ({ reply_to_message: { message_id: 3, text, from: { id: 1, is_bot: true } } });
  const onceki = JSON.stringify([...b.store]);
  for (const istem of ["⏱ Pod boşta kaç saniye ya da dakika beklesin?\n", "🔑 Buffer anahtarını yapıştır", "🌙 Sessiz saatler hangi saatler arası olsun?", `✏️ Video başlığı • #${VID}\nŞu anki`, "🛠 Bota ne ekleyeyim?"]) {
    await b.yaz(ALI, "20 dakika boyunca uzun bir yazı yazıyorum 23 08", bot(istem));
    assert.match(b.son().text, /BURASI KURUCUNUN/, istem);
    assert.deepEqual(b.disari, [], istem);
  }
  assert.equal(JSON.stringify([...b.store]), onceki);
  await b.bas(ALI, "/panel");
  assert.match(b.son().text, /Pod: ⚪ kapalı/);
  assert.ok(!/Bakiye|9\.50/.test(b.son().text), b.son().text);
  await b.bas(MERT, "/panel");
  assert.match(b.son().text, /Bakiye: <b>\$9\.50/);
  await b.yaz(ALI, "📋 Kuyruk");
  assert.match(b.son().text, /Başlık a1/);
});

test("tuşlar yenilenince ilk paneli admin açsa da yeni hızlı tuşlar Mert'e yine gelir", async () => {
  const b = kur({ kv: { panel_durum: { klavye: "eski" } } });
  await b.yaz(ALI, await b.keyAc("admin"));
  assert.match((await b.yaz(ALI, "/panel")).map((m) => m.text).join(), /Hızlı tuşlar hazır/);
  assert.equal(b.json("panel_durum").klavye, "eski");
  for (const gelir of [true, false]) assert.equal((await b.yaz(MERT, "/panel")).some((m) => /Hızlı tuşlar hazır/.test(m.text)), gelir);
});

test("senaryosu sırada bekleyen adminin key'i kapanırsa iş başlamaz", async () => {
  const b = kur();
  await b.yaz(ALI, await b.keyAc("admin"));
  const yazarlar = (b.env.YAZAR = nesneTaklit(SenaryoYazari, b.env));
  await b.yaz(ALI, "/uret Küçük korsan haritayı arıyor");
  assert.equal(yazarlar.bekleyen(), 1);
  await b.bas(MERT, `/key kapat ${b.json("keyler")[0].id}`);
  b.tg.length = b.disari.length = 0;
  await yazarlar.calistir();
  assert.deepEqual([b.tg.length, b.disari.length], [0, 0]);
});

test("pod ve yayın iznini yalnız Mert verir; izinle bile ayar, hesap ve key kapalı kalır", async () => {
  const b = kur();
  await b.yaz(ALI, await b.keyAc("admin"));
  const [{ id }] = b.json("keyler");
  assert.deepEqual(await yetkisi(b.env, ALI), { tur: "admin", pod: false });
  await b.bas(MERT, `/key pod ${id} ac`);
  assert.match(b.son().text, /izni: <b>açık/);
  const y = await yetkisi(b.env, ALI);
  for (const k of ["/uret_baslat", "+/uret_baslat ikinci", `/yayinla ${VID}`, "/podlar", "/hepsinikapat"]) assert.equal(yapabilir(y, k), true, k);
  for (const k of ["/ayarlar", "/anahtarlar runpod", "/key", "/site", "/start site", "/otopilot ac", "/yayin_mod auto", "/sosyal", "/olustur_pod x", "/uret_baslatx", "/uret_temizle evet"]) assert.equal(yapabilir(y, k), false, k);
  assert.equal(await yetkisi(b.env, MERT), null);
});

test("bottaki bütün komutlardan yalnız listedekiler admin'e açık: yeni gelen komut kapalı başlar", () => {
  const D = new URL("../video/telegram/", import.meta.url);
  const hepsi = new Set(readdirSync(D).filter((x) => x.endsWith(".js")).flatMap((x) => [...readFileSync(new URL(x, D), "utf8").matchAll(/["'`]\+?(\/[a-z][a-z_]+)(?=["'` ])/g)].map((m) => m[1])));
  assert.ok(hepsi.size > 120);
  const acik = [...hepsi].filter((k) => yapabilir({ tur: "admin", pod: false }, k));
  for (const k of acik) assert.ok(!/baslat|kapat|pod|yayinla|gizle|ayar|anahtar|key|site|onarim|gelistir|yedek|sosyal|otopilot|otofabrika|yayin_mod|temizle|bagla|kazanc|bakiye/.test(k), k);
  assert.ok(acik.length < 70, String(acik.length));
});

test("kullanıcı yalnız video ister: istek Mert'e gelir, kabul edilince senaryoya gider, videosu açılınca bağlantısı kişiye gelir", async () => {
  const b = kur();
  await b.yaz(ALI, await b.keyAc("uye", "1 ay"));
  for (const k of ["/panel", "/uret Kayıp yıldız", "/uret_baslat", "/kuyruk", "/key", "/site cik"]) for (const yol of ["bas", "yaz"]) {
    await b[yol](ALI, k);
    assert.match(b.son().text, /HOŞ GELDİN/, k);
    assert.deepEqual(b.disari, []);
  }
  await b.bas(ALI, "/istek");
  assert.equal(b.son().reply_markup.force_reply, true);
  const istem = { reply_to_message: { message_id: 3, text: b.son().text, from: { id: 1, is_bot: true } } };
  await b.yaz(ALI, "kısa", istem);
  assert.match(b.son().text, /biraz daha anlat/);
  const m = await b.yaz(ALI, "Denizden korkan  küçük\nkorsan <b>haritayı</b> arıyor", istem);
  const mert = m.find((x) => String(x.chat_id) === "42");
  assert.match(mert.text, /VİDEO İSTEĞİ[\s\S]*Denizden korkan küçük korsan &lt;b&gt;haritayı/);
  assert.deepEqual(b.disari, []); // kabul edilmeden yapay zekâya gitmez
  for (let i = 0; i < 4; i++) await b.yaz(ALI, `Denizden korkan küçük korsan ${i}`, istem);
  assert.match(b.son().text, /Onay bekleyen 3 isteğin var/);
  assert.equal(b.json("key_istek").length, 3);

  const yazarlar = nesneTaklit(SenaryoYazari, b.env);
  b.env.YAZAR = yazarlar;
  const id = b.json("key_istek").at(-1).id;
  await b.bas(MERT, `/key kabul ${id}`);
  assert.match(b.tg.find((x) => x.chat_id === "7" && x.text).text, /kabul edildi/);
  assert.equal(yazarlar.depo(`istek:${id}`).get("is").update.callback_query.data, "/uret Denizden korkan küçük korsan <b>haritayı</b> arıyor");
  await b.bas(MERT, `/key kabul ${id}`);
  assert.match(b.son().text, /bakmıştın/);
  await b.bas(MERT, `/key red ${b.json("key_istek")[0].id}`);
  assert.match(b.tg.find((x) => x.chat_id === "7" && x.text).text, /kabul edilmedi/);

  b.store.set("uret_kuyruk", JSON.stringify([is("k1", { key_istek: id })]));
  const bitti = await worker.fetch(new Request("https://w/kuyruk_api/done", { method: "POST", headers: { "x-mert-key": "K" }, body: JSON.stringify({ id: "k1", message: `✅ Yayınlandı: Korsan\nhttps://www.youtube.com/shorts/${VID}` }) }), b.env, {});
  assert.equal(bitti.status, 200);
  const haber = b.tg.find((x) => x.chat_id === "7" && /Videon hazır/.test(x.text));
  assert.ok(tuslar(haber).some((t) => t.url?.includes(VID)));
  await b.bas(ALI, "/isteklerim");
  assert.match(b.son().text, /yayında/);
});

test("kuyruğa giren iş, kabul edilen isteğin numarasını taşır", async () => {
  const { istekIzi } = await import("../video/telegram/keyler.js");
  const b = kur({ kv: { key_istek: [{ id: "x1", konu: "Küçük korsan arıyor", durum: "kabul" }, { id: "x2", konu: "Başka konu", durum: "bekliyor" }] } });
  assert.deepEqual(await istekIzi(b.env, "Küçük  korsan arıyor "), { key_istek: "x1" });
  assert.deepEqual(await istekIzi(b.env, "Başka konu"), {});
});

test("site: yalnız key'ini girmiş kurucuya açılır, oturumu kapanmaz; /site cik bütün tarayıcıları kapatır", async () => {
  const b = kur({ acik: false });
  const api = async (uc, { veri, oturum } = {}) => worker.fetch(new Request(`https://w/site/api/${uc}`, { method: veri ? "POST" : "GET", headers: oturum ? { authorization: `Bearer ${oturum}` } : {}, body: veri && JSON.stringify(veri) }), b.env, {});
  const kod = async () => (await kurucuBaglantisi(b.env)).split("#giris=")[1];
  const red = await api("giris", { veri: { kod: await kod() } });
  assert.equal(red.status, 401);
  assert.match((await red.json()).mesaj, /bota key'ini gir/);
  await b.bas(MERT, "/key gir");
  const oturum = cerez(await api("giris", { veri: { kod: await kod() } }));
  const saat = Date.now;
  try {
    Date.now = () => saat() + 3000 * GUN;
    assert.equal((await api("yok", { oturum })).status, 404); // girdi, yalnız uç yok
  } finally {
    Date.now = saat;
  }
  await b.bas(MERT, "/site cik");
  assert.match(b.son().text, /çıkış yaptım/);
  assert.equal((await api("yok", { oturum })).status, 401);
  b.env.CHAT_MEMORY.get = async () => { throw new Error("KV yok"); };
  assert.equal((await api("yok", { oturum })).status, 503); // depo arızası tarayıcının oturumunu sildirmez
});

test("key kaydı bölgeler arasında eskimez: kapatılan key ortak kayıttan okunur", async () => {
  const b = kur();
  b.env.ORTAK = nesneTaklit(OrtakDeger, b.env);
  await b.yaz(ALI, await b.keyAc("admin"));
  const eski = b.store.get("keyler"), [{ id }] = JSON.parse(eski);
  await b.bas(MERT, `/key kapat ${id}`);
  b.store.set("keyler", eski); // başka bölgede bir dakika eski kalan KV kopyası
  assert.match((await b.bas(ALI, "/kuyruk")).at(-1).text, /Key'in kapatıldı/);
});

test("Mert kapatırken kişinin son kullanımı yazılırsa kapanış silinmez; iki kişi aynı anda girerse key birinindir", async () => {
  const b = kur();
  await b.yaz(ALI, await b.keyAc("admin"));
  const kapali = [{ ...b.json("keyler")[0], son: 0, kapali: true }];
  const acik = [{ ...kapali[0], kapali: false }];
  b.store.set("keyler", JSON.stringify(acik));
  const get = b.env.CHAT_MEMORY.get;
  let okuma = 0;
  b.env.CHAT_MEMORY.get = async (k, o) => { const v = await get(k, o); if (k === "keyler" && ++okuma === 1) b.store.set("keyler", JSON.stringify(kapali)); return v; }; // kapı okuduktan hemen sonra kapatıldı
  await b.bas(ALI, "/kuyruk");
  assert.equal(b.json("keyler")[0].kapali, true);
  assert.ok(!/Başlık a1/.test(b.tg.map((m) => m.text).join()));
  b.env.CHAT_MEMORY.get = get;

  const key = await b.keyAc("uye", "1 gun");
  okuma = 0;
  b.env.CHAT_MEMORY.get = async (k, o) => {
    const v = await get(k, o);
    if (k === "keyler" && ++okuma === 1) b.store.set("keyler", JSON.stringify(b.json("keyler").map((x, i) => (i ? x : { ...x, kisi: { id: "8", ad: "Can" }, girdi: 1, bitis: Date.now() + GUN }))));
    return v;
  };
  await b.yaz(9, key);
  assert.match(b.son().text, /artık açık değil/);
  assert.equal(b.json("keyler")[0].kisi.id, "8");
});

test("key ve süre yazımı", () => {
  assert.equal(keyOku("key'im: üye-abcde-aaaa-bbbb-cccc-dddd teşekkürler").metin, "UYE-ABCDE-AAAA-BBBB-CCCC-DDDD");
  for (const x of ["UYE-ABCDE-AAAA-BBBB-CCCC", "UYE-ABCDE-AAAA-BBBB-CCCC-DDDDE", "kurucu", ""]) assert.equal(keyOku(x), null, x);
  for (const [x, sn] of [["45 dakika", 2700], ["2 saat", 7200], ["bir gün", 86400], ["iki hafta", 14 * 86400], ["3 ay", 90 * 86400], ["1 yıl 2 ay", 425 * 86400], ["yarım saat", 1800], ["süresiz", 0], ["merhaba", null], ["5", null], ["900 yıl", null]]) assert.equal(keySuresi(x), sn, x);
  assert.deepEqual([0, 30, 2700, 90000, 400 * 86400].map(sureYaz), ["süresiz", "1 dakikadan az", "45 dakika", "1 gün 1 saat", "1 yıl 1 ay"]);
});
