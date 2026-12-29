// Kendi müziğim: atılan dosya saklanır ama Mert açmadan hiçbir videoya girmez; seçilmediğinde işin alanları bugünküyle aynı kalır.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { videoAyari } from "../video/telegram/ayar.js";
import { ekranKusuru } from "../video/telegram/onarim.js";

const worker = (await import("../video/telegram/cloudflare_worker.js")).default;
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const SARKI = new Uint8Array(50000).map((_, i) => i % 251);
const IS = { id: "a1", konu: "fener", baslik: "Fener", prompt: "p", sahne_promptlari: ["p"], seslendirmeler: ["s"], sure: 5, cozunurluk: "720p60", yayin_turu: "short", altyazi: "oto", anlatici: "huzun" };

function kur(kv = {}) {
  const store = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)])), tg = [], b = { indirilir: true };
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", POD_ESKI_ANAHTAR: "ESKI", GROQ_API_KEY: "G",
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) },
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (url.includes("/file/botT/")) { b.indirilen = url; return b.indirilir ? new Response(SARKI) : new Response("", { status: 404 }); }
    if (url.includes("audio/transcriptions")) return Response.json({ text: "kuyruğu göster" });
    if (url.endsWith("/getFile")) { b.istenen = JSON.parse(init.body).file_id; return Response.json({ ok: true, result: { file_path: "music/f.mp3" } }); }
    if (url.includes("api.telegram.org")) {
      const m = { metod: url.split("/").at(-1), ...JSON.parse(init.body || "{}") };
      tg.push(m);
      if (m.text && m.reply_markup?.inline_keyboard) assert.equal(ekranKusuru(m), "", m.text);
    }
    return Response.json({ ok: true, result: { message_id: 9 } });
  };
  const yolla = async (govde) => {
    let p;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(govde) }), env, { waitUntil: (x) => (p = x) });
    await p;
  };
  const son = () => tg.filter((m) => m.text).at(-1);
  return Object.assign(b, {
    store, tg, son, json: (k) => JSON.parse(store.get(k) || "null"),
    mesaj: (ek) => yolla({ update_id: 1, message: { message_id: 8, from: { id: 42 }, chat: { id: 42 }, ...ek } }),
    dugmeler: () => (son().reply_markup?.inline_keyboard || []).flat(),
    dokun: (data) => yolla({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    bas: async (ad) => {
      const d = b.dugmeler().find((x) => x.text.includes(ad));
      assert.ok(d, `"${ad}" düğmesi yok: ${b.dugmeler().map((x) => x.text)}`);
      assert.ok(Buffer.byteLength(d.callback_data) <= 64, d.callback_data);
      await b.dokun(d.callback_data);
    },
    ekle: async (audio = {}) => {
      await b.dokun("/muzigim ekle");
      await b.mesaj({ audio: { file_id: "M1", duration: 95, file_size: 4000000, mime_type: "audio/mpeg", title: "Gece_Yolu", ...audio }, reply_to_message: { text: son().text } });
    },
    ayar: () => videoAyari(env, async (_, k, v = null, tur) => { const x = store.get(k); return x === undefined ? v : tur === "json" ? JSON.parse(x) : x; }),
    pod: (id, anahtar = "K") => worker.fetch(new Request(`https://w/kuyruk_api/muzik?id=${id}`, { headers: { "x-mert-key": anahtar } }), env, {}),
  });
}

test("atılan müzik saklanır, kapalı gelir; açılınca ayara girer, pod dosyayı alır, silinince iz kalmaz", async () => {
  const b = kur();
  await b.dokun("/video_ayar anlatici");
  await b.bas("Kendi Müziğim");
  assert.match(b.son().text, /YouTube videoyu kapatabilir ya da gelirini kesebilir/);
  await b.bas("Müzik Ekle");
  assert.ok(b.son().reply_markup.force_reply);
  await b.ekle();
  assert.match(b.son().text, /Müziklerine eklendi[\s\S]*Gece Yolu[\s\S]*kapalı[\s\S]*1:35/);
  assert.equal("muzigim" in (await b.ayar()), false);
  await b.bas("Videolarımda Çalsın");
  const { id, ad } = (await b.ayar()).muzigim;
  assert.equal(ad, "Gece Yolu");
  const r = await b.pod(id);
  assert.deepEqual(new Uint8Array(await r.arrayBuffer()), SARKI);
  assert.equal(b.istenen, "M1");
  for (const anahtar of ["baska", "ESKI"]) assert.equal((await b.pod(id, anahtar)).status, 401, anahtar);
  assert.equal((await b.pod("yok")).status, 404);
  b.indirilir = false;
  assert.equal((await b.pod(id)).status, 502);
  await b.dokun("/video_ayar");
  assert.match(b.son().text, /🎼 Gece Yolu/);
  await b.dokun(`/muzigim parca ${id}`);
  await b.bas("Dinle");
  assert.deepEqual([b.tg.at(-1).metod, b.tg.at(-1).audio], ["sendAudio", "M1"]);
  await b.dokun(`/muzigim ad ${id}`);
  await b.mesaj({ text: "  Kanal <müziğim>  ", reply_to_message: { text: b.son().text } });
  assert.match(b.son().text, /Adı değişti[\s\S]*Kanal müziğim/);
  await b.bas("Sil");
  assert.match(b.son().text, /silindi\. Yeni videoların müziğini yine ben seçerim/);
  assert.deepEqual(b.json("muzigim"), { secili: "", liste: [] });
  await b.dokun(`/muzigim ac ${id}`);
  assert.match(b.son().text, /Bu müzik silinmiş/);
});

test("\"müziksiz\" açıkken seçilen müzik duyulur; müziksize dönülünce işe girmez", async () => {
  const b = kur({ wiz_muzik: "yok" });
  await b.ekle();
  await b.bas("Videolarımda Çalsın");
  assert.equal((await b.ayar()).muzik, "oto");
  await b.dokun("/video_ayar muzik yok");
  assert.match(b.son().text, /Müzik: 🔇 Müziksiz/);
  await b.dokun("/video_ayar");
  assert.doesNotMatch(b.son().text, /Gece Yolu/);
});

test("yanıt vermeden atılan şarkı müziklere eklenir; sesli mesaj, telefon kaydı ve kısa kayıt eskisi gibi söz sayılır", async () => {
  const eklenen = [
    { audio: { file_id: "A", duration: 180, mime_type: "audio/mpeg" } },
    { audio: { file_id: "A", duration: 180, mime_type: "audio/mp4", performer: "Mert" } },
    { caption: "Bu müziği kullan", document: { file_id: "A", file_name: "yol.flac", mime_type: "application/octet-stream" } },
  ];
  for (const m of eklenen) {
    const b = kur();
    await b.mesaj(m);
    assert.match(b.son().text, /Müziklerine eklendi/, JSON.stringify(m));
    assert.deepEqual([b.json("muzigim").secili, b.json("muzigim").liste[0].dosya[1]], ["", "A"]);
  }
  for (const m of [{ voice: { file_id: "V", duration: 40, mime_type: "audio/ogg" } }, { audio: { file_id: "V", duration: 60, mime_type: "audio/mp4" } }, { audio: { file_id: "V", duration: 12, mime_type: "audio/mpeg" } }]) {
    const b = kur();
    await b.mesaj(m);
    assert.ok(b.tg.some((x) => /Anladım/.test(x.text)) && !b.store.has("muzigim"), JSON.stringify(m));
  }
});

test("uygun olmayan dosya nedeni söylenerek geri çevrilir, on birinci müzik alınmaz", async () => {
  for (const [ses, neden] of [[{ file_size: 21 * 1024 * 1024 }, /20 MB'den büyük/], [{ duration: 3 }, /en az 5 saniye/]]) {
    const b = kur();
    await b.ekle(ses);
    assert.match(b.son().text, neden);
    assert.ok(!b.store.has("muzigim"));
  }
  const b = kur();
  await b.dokun("/muzigim ekle");
  await b.mesaj({ text: "yok", reply_to_message: { text: b.son().text } });
  assert.match(b.son().text, /müzik dosyasıyla yanıt ver/);
  const liste = Array.from({ length: 10 }, (_, i) => ({ id: `m${i}`, ad: `${i + 1}. Müzik`, sn: 0, ts: 1, dosya: ["Audio", "X"] }));
  const dolu = kur({ muzigim: { secili: "", liste } });
  await dolu.dokun("/muzigim ekle");
  assert.match(dolu.son().text, /En çok 10 müzik/);
  assert.ok(!dolu.dugmeler().some((d) => /Ekle/.test(d.text)));
  await dolu.mesaj({ audio: { file_id: "A", duration: 180, mime_type: "audio/mpeg" } });
  assert.equal(dolu.json("muzigim").liste.length, 10);
});

const MUZIKLER = { secili: "", liste: [{ id: "m1", ad: "Şarkım", sn: 95, ts: 1, dosya: ["Audio", "X"] }] };

test("kuyruktaki tek video kendi müziğini seçer; öteki iş ve genel ayar değişmez, dizi bölümünde de düğme var", async () => {
  const b = kur({ muzigim: MUZIKLER, uret_kuyruk: [{ ...IS, muzik: "yok" }, { ...IS, id: "a2", dizi: { id: "d1", ad: "Dizi", bolum: 2 } }] });
  const is = (i = 0) => b.json("uret_kuyruk")[i];
  await b.dokun("/is a1");
  await b.bas("Anlatıcı");
  await b.bas("🎵 Müzik");
  assert.match(b.son().text, /Şu an: <b>🔇 yok/);
  await b.bas("Şarkım");
  assert.match(b.son().text, /✅ Müzik: 🎼 Şarkım[\s\S]*🎵 🎼 Şarkım/);
  assert.deepEqual([is().muzik_kayit, "muzik" in is()], [{ id: "m1", ad: "Şarkım" }, false]);
  await b.dokun("/is_muzik a1 kisik");
  assert.match(b.son().text, /🎼 Şarkım, 🔉 kısık/);
  await b.dokun("/is_muzik a1 parca:silinen");
  assert.match(b.son().text, /⚠️ Bu müzik silinmiş/);
  await b.dokun("/is_muzik a1");
  await b.bas("Hikâyeye Göre Seçilen");
  await b.dokun("/is_muzik a1 oto");
  assert.deepEqual(is(), IS, "hazır müziğe dönünce iş ilk hâline gelir");
  assert.deepEqual([b.json("muzigim"), is(1).muzik_kayit], [MUZIKLER, undefined]);
  await b.dokun("/is a2");
  await b.bas("🎵 Müzik");
  await b.bas("Şarkım");
  assert.equal(is(1).muzik_kayit.id, "m1");
});

test("yazıyla istenince ekranı açılır", async () => {
  for (const soz of ["kendi müziğim", "Müziklerim", "kendi müzik"]) {
    const b = kur({ muzigim: MUZIKLER });
    await b.mesaj({ text: soz });
    assert.match(b.son().text, /KENDİ MÜZİĞİM/, soz);
  }
});
