// Kanal sayfası: yalnız dokununca değişmeli, dokunulmayan alan silinmemeli, Mert'in kendi yazdığı hâl her zaman geri gelmeli.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { anahtarYaz } from "../video/telegram/vitrin.js";

const { default: worker } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const ACIKLAMA = "Burada birkaç saniyede başlayıp biten kısa filmler izlersin. Buzlu iskelede son tekneye yetişen kedi, sönen feneri yakan küçük robot ve fırtınada halatı bırakmayan kaptan bu filmlerden birkaçı.\n\nVideolar yapay zekâ ile yapılıyor. Sıradaki hikâyeyi kaçırmamak için abone ol.";
const ANAHTAR = ["Kısa Film", "yapay zeka", "animasyon", "#macera", "kedi", "x", "kedi"];
const KANAL = { title: "Kanal", description: "Benim eski açıklamam", country: "TR", keywords: "film", moderateComments: true };

function kur({ kanal = KANAL, videolar = 4, oneri = { aciklama: ACIKLAMA, anahtar: ANAHTAR } } = {}) {
  const store = new Map(), tg = [], yazilan = [];
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", YOUTUBE_CLIENT_ID: "a", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "c",
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) },
  };
  const b = { store, tg, yazilan, kanal: { ...kanal }, oneri, hata: "" };
  const liste = Array.from({ length: videolar }, (_, i) => ({ id: `video${String(i).padStart(6, "0")}`, snippet: { title: `Film ${i} <3`, publishedAt: new Date(Date.now() - i * 86400000).toISOString() }, status: { privacyStatus: "public" }, statistics: { viewCount: String(i * 100) } }));
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    const j = (x, status = 200) => Response.json(x, { status });
    if (url.includes("api.telegram.org")) { tg.push({ metod: url.split("/").pop(), ...JSON.parse(init.body || "{}") }); return j({ ok: true, result: { message_id: 900 } }); }
    if (url.includes("oauth2")) return j({ access_token: "t" });
    if (url.includes("groq.com")) return j({ choices: [{ message: { content: JSON.stringify(b.oneri ?? "yok") } }] });
    if (url.includes("/channels") && init.method === "PUT") {
      if (b.hata) return j({ error: { message: b.hata } }, 403);
      const g = JSON.parse(init.body);
      yazilan.push(g);
      b.kanal = { title: b.kanal.title, ...g.brandingSettings.channel }; // gönderilmeyen alan silinir
      return j(g);
    }
    if (url.includes("/channels")) return j({ items: [{ id: "UC1", snippet: { title: "Kanal" }, statistics: { videoCount: videolar }, contentDetails: { relatedPlaylists: { uploads: "U" } }, brandingSettings: { channel: b.kanal, image: { bannerExternalUrl: "https://yt3/x" } } }] });
    if (url.includes("playlistItems")) return j({ items: liste.map((v) => ({ contentDetails: { videoId: v.id } })) });
    if (url.includes("/videos?")) { const id = new URL(url).searchParams.get("id").split(","); return j({ items: liste.filter((v) => id.includes(v.id)) }); }
    return j({});
  };
  const yolla = async (govde) => { let p; await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(govde) }), env, { waitUntil: (x) => (p = x) }); await p; };
  return Object.assign(b, {
    dokun: (data) => yolla({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    yanitla: (text, istem) => yolla({ message: { message_id: 8, text, from: { id: 42 }, chat: { id: 42 }, reply_to_message: { text: istem, from: { is_bot: true } } } }),
    son: () => tg.filter((m) => m.text).at(-1),
    tus: (ad) => (b.son().reply_markup?.inline_keyboard || []).flat().find((t) => t.text.includes(ad))?.callback_data,
  });
}

test("öneri dokunmadan yazılmaz; yazılınca dokunulmayan alanlar ve kapak yerinde kalır", async () => {
  const b = kur();
  await b.dokun("/videolar");
  await b.dokun(b.tus("Kanal Sayfam"));
  assert.match(b.son().text, /Benim eski açıklamam[\s\S]*Tanıtım videosu yok/);
  assert.equal(b.tus("Eskisine"), undefined);
  await b.dokun(b.tus("Ben Hazırlayayım"));
  assert.match(b.son().text, /buzlu iskelede|Buzlu iskelede/);
  assert.match(b.son().text, /kısa film, yapay zeka, animasyon, macera, kedi\n[\s\S]*Film 3 &lt;3/); // en çok izlenen
  assert.equal(b.yazilan.length, 0);
  await b.dokun(b.tus("Kanalıma Yaz"));
  assert.deepEqual(b.yazilan, [{ id: "UC1", brandingSettings: { channel: { defaultLanguage: "tr", description: ACIKLAMA, country: "TR", keywords: '"kısa film" "yapay zeka" animasyon macera kedi', moderateComments: true, unsubscribedTrailer: "video000003" }, image: { bannerExternalUrl: "https://yt3/x" } } }]);
  assert.match(b.son().text, /Kanal sayfan yenilendi[\s\S]*Tanıtım videosu<\/b>: Film 3/);
});

test("eskisine dönünce Mert'in kendi sayfası gelir, arada ikinci öneri ve çift dokunuş olsa da", async () => {
  const b = kur();
  await b.dokun("/vitrin oner");
  const ilk = b.tus("Kanalıma Yaz");
  await b.dokun(ilk);
  await b.dokun(ilk);
  assert.equal(b.yazilan.length, 1, "aynı öneri iki kez yazılmaz");
  await new Promise((r) => setTimeout(r, 3));
  b.oneri = { aciklama: ACIKLAMA.replace("Burada", "Bu kanalda"), anahtar: ANAHTAR };
  await b.dokun("/vitrin oner");
  await b.dokun(ilk); // eski mesajdaki düğme yeni öneriyi yazmasın
  assert.equal(b.yazilan.length, 1);
  assert.match(b.son().text, /Öneri yenilenmiş/);
  await b.dokun(b.tus("Kanalıma Yaz"));
  assert.match(b.kanal.description, /^Bu kanalda/);
  await b.dokun(b.tus("Eskisine Dön"));
  assert.equal(b.kanal.description, KANAL.description);
  assert.equal(b.kanal.keywords, "film");
  assert.equal(b.kanal.unsubscribedTrailer, undefined);
  assert.equal(b.kanal.country, "TR");
  assert.equal(b.tus("Eskisine"), undefined);
});

test("Mert açıklamayı kendisi yazar; uzunsa yazılmaz, YouTube reddederse eski hâli saklanmış sayılmaz", async () => {
  const b = kur();
  await b.dokun("/vitrin elle");
  const istem = b.son().text;
  await b.yanitla("a".repeat(1001), istem);
  assert.match(b.son().text, /1\.001 harf/);
  b.hata = "quota <exceeded>";
  await b.yanitla("Yeni açıklamam", istem);
  assert.match(b.son().text, /Yazılamadı: quota &lt;exceeded&gt;/);
  assert.equal(b.store.has("vitrin"), false);
  b.hata = "";
  await b.yanitla("Yeni <b>açıklamam", istem);
  assert.equal(b.kanal.description, "Yeni baçıklamam");
  assert.equal(b.kanal.keywords, "film");
});

test("uydurma vaat içeren öneri kabul edilmez, az videolu kanalda öneri yazılmaz", async () => {
  const b = kur({ oneri: { aciklama: `Her gün yeni film! ${ACIKLAMA}`, anahtar: ANAHTAR } });
  await b.dokun("/vitrin oner");
  assert.match(b.son().text, /öneri yazamadım/);
  const c = kur({ videolar: 2 });
  await c.dokun("/vitrin oner");
  assert.match(c.son().text, /en az üç yayınlanmış video/);
  assert.ok(anahtarYaz(Array(60).fill("uzun arama sözü")).length <= 500);
});
