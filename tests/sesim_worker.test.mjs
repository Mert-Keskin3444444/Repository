// Ses klonlama: kayıt nasıl gelirse gelsin yalnız izin cümlesi de içindeki metin okunmuşsa alınır, Mert seçmeden videoya girmez, silince iz kalmaz.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { videoAyari } from "../video/telegram/ayar.js";
import { sozTutuyor } from "../video/telegram/sesim.js";

const worker = (await import("../video/telegram/cloudflare_worker.js")).default;
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const METIN = "Merhaba, bu ses benim ve videolarda kullanılmasına izin veriyorum. Size öyle bir hikâye anlatacağım ki, inanamayacaksınız! Hazır mısınız? O zaman arkanıza yaslanın, başlıyoruz.";
const KAYIT = new Uint8Array(20000).map((_, i) => i % 256);
const kayitlar = (b) => [...b.store.keys()].filter((k) => k.startsWith("sesim"));

function kur({ duyulan = METIN, dosya = true, kv = {} } = {}) {
  const store = new Map(Object.entries(kv)), tg = [], b = { duyulan, dosya, bayt: KAYIT };
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", POD_ESKI_ANAHTAR: "ESKI", GROQ_API_KEY: "G",
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null, tur = o?.type || o; return v && tur === "json" ? JSON.parse(v) : v && tur === "arrayBuffer" ? new Response(v).arrayBuffer() : v; },
      put: async (k, v) => void store.set(k, v),
      delete: async (k) => void store.delete(k),
    },
  };
  let indirme = 0;
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (url.includes("/file/botT/")) { indirme++; if (!b.dosya && indirme > 1) throw new Error(`indirilemedi ${url}`); return new Response(b.bayt); }
    if (url.includes("audio/transcriptions")) return Response.json(b.duyulan ? { text: b.duyulan } : { error: { message: "dolu" } });
    if (url.endsWith("/getFile")) return Response.json({ ok: true, result: { file_path: "voice/f.oga" } });
    if (init.body instanceof FormData) {
      const f = Object.fromEntries(init.body);
      tg.push({ metod: url.split("/").at(-1), ...f, boy: f.voice.size, reply_markup: JSON.parse(f.reply_markup) });
      return b.sesGitmez ? Response.json({ ok: false }) : Response.json({ ok: true, result: { message_id: 9, voice: { file_id: "KLON" } } });
    }
    if (url.includes("api.telegram.org")) tg.push({ metod: url.split("/").at(-1), ...JSON.parse(init.body || "{}") });
    return Response.json({ ok: true, result: { message_id: 9 } });
  };
  const yolla = async (govde) => {
    let p;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(govde) }), env, { waitUntil: (x) => (p = x) });
    await p;
  };
  const son = () => tg.filter((m) => m.text).at(-1);
  const mesaj = (ek) => yolla({ update_id: 1, message: { message_id: 8, from: { id: 42 }, chat: { id: 42 }, ...ek } });
  return Object.assign(b, {
    store, tg, son, mesaj,
    dugmeler: () => (son().reply_markup?.inline_keyboard || []).flat(),
    dokun: (data) => yolla({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    // Düğmeye üstündeki yazıyla basar: ekranda olmayan düğmeye basılamaz
    bas: async (ad) => {
      const d = b.dugmeler().find((x) => x.text.includes(ad));
      assert.ok(d, `"${ad}" düğmesi yok: ${b.dugmeler().map((x) => x.text)}`);
      await b.dokun(d.callback_data);
    },
    oku: async (ek = {}, ses = {}) => {
      await b.dokun("/sesim kaydet");
      await mesaj({ voice: { file_id: "V", duration: 12, file_size: 20000, ...ses }, reply_to_message: { text: son().text }, ...ek });
    },
    ayar: () => videoAyari(env, async (_, k, v = null, tur) => { const x = store.get(k); return x === undefined ? v : tur === "json" ? JSON.parse(x) : x; }),
    kuyruk: async () => (await worker.fetch(new Request("https://w/kuyruk_api", { headers: { "x-mert-key": "K" } }), env, {})).json(),
    podYolla: async (ses, body, tur, anahtar = "K") => (await worker.fetch(new Request(`https://w/kuyruk_api/sesim?ses=${ses}`, { method: "POST", body, headers: { "x-mert-key": anahtar, "content-type": tur } }), env, {})).status,
    podIstegi: (ses, anahtar = "K") => worker.fetch(new Request(`https://w/kuyruk_api/sesim${ses ? `?ses=${ses}` : ""}`, { headers: { "x-mert-key": anahtar } }), env, {}),
  });
}

test("okunan metin saklanır, kapalı gelir; Mert açınca işe girer ve pod aynı baytları alır", async () => {
  const b = kur();
  await b.dokun("/sesim");
  assert.match(b.son().text, /izin veren kişinin sesi[\s\S]*Ünlü birinin sesi eklenmez/);
  await b.bas("Ses Ekle");
  assert.ok(b.son().text.endsWith(METIN) && b.son().reply_markup.force_reply);
  await b.oku();
  assert.match(b.son().text, /Ses eklendi[\s\S]*Kendi Sesim[\s\S]*kapalı[\s\S]*12 sn/);
  assert.equal("sesim" in (await b.ayar()), false);
  await b.bas("Bu Ses Anlatsın");
  const { soz, ses } = (await b.ayar()).sesim;
  assert.equal(soz, METIN);
  const r = await b.podIstegi(ses);
  assert.equal(b.store.get(`sesim_kayit_${ses}`).byteLength, KAYIT.length, "ham bayt: metne çevirmek botun işlemci hakkını yer");
  assert.deepEqual(new Uint8Array(await r.arrayBuffer()), KAYIT);
  for (const anahtar of ["baska", "ESKI"]) assert.equal((await b.podIstegi(ses, anahtar)).status, 401, anahtar);
  await b.dokun("/video_ayar");
  assert.match(b.son().text, /🎤 Kendi Sesim/);
  await b.bas("Ses Klonla: Kendi Sesim");
  await b.bas("Hazır Anlatıcıya Dön");
  assert.equal("sesim" in (await b.ayar()), false);
  assert.equal(kayitlar(b).length, 2, "kapatmak kaydı silmez");
});

test("birden çok ses: seçilen anlatır, ad verilir, dinlenir; silinen ötekine dokunmaz", async () => {
  const b = kur();
  await b.oku();
  await new Promise((r) => setTimeout(r, 2)); // kimlik eklendiği andan
  b.bayt = KAYIT.slice(0, 9000);
  await b.oku({ voice: undefined, audio: { file_id: "A", duration: 14, file_size: 9000 } });
  await b.bas("Ad Ver");
  await b.mesaj({ text: "  Annemin <b>  sesi ", reply_to_message: { text: b.son().text } });
  assert.match(b.son().text, /Adı değişti[\s\S]*Annemin &lt;b&gt; sesi/);
  await b.bas("Bu Ses Anlatsın");
  const { ses, ad } = (await b.ayar()).sesim;
  assert.deepEqual([ad, (await (await b.podIstegi(ses)).arrayBuffer()).byteLength], ["Annemin <b> sesi", 9000]);
  await b.bas("Dinle");
  assert.deepEqual([b.tg.at(-1).metod, b.tg.at(-1).audio], ["sendAudio", "A"]);
  await b.dokun("/sesim");
  assert.deepEqual(b.dugmeler().slice(0, 2).map((d) => d.text), ["🎤 Kendi Sesim", "✅ Annemin <b> sesi"]);
  await b.bas("Kendi Sesim");
  await b.bas("Sil");
  assert.equal((await b.ayar()).sesim.ses, ses, "seçili ses yerinde");
  await b.bas("Annemin");
  await b.bas("Sil");
  assert.match(b.son().text, /silindi\. Videoları yine hazır anlatıcılar okur/);
  assert.deepEqual([kayitlar(b), (await b.podIstegi(ses)).status, "sesim" in (await b.ayar())], [[], 404, false]);
  await b.dokun(`/sesim ac ${ses}`);
  assert.match(b.son().text, /Bu ses silinmiş/);
});

test("iletilen kayıt ve ses dosyası isteme yanıt olmadan da alınır; başka söz eskisi gibi komuttur", async () => {
  for (const ek of [
    { voice: { file_id: "V", duration: 12 }, forward_origin: { type: "user" } },
    { audio: { file_id: "A", duration: 13, title: "Kayıt" } },
    { document: { file_id: "D", mime_type: "audio/wav", file_size: 1500000 } },
  ]) {
    const b = kur();
    await b.mesaj(ek);
    assert.match(b.son().text, /Ses eklendi/, JSON.stringify(ek));
    assert.equal(kayitlar(b).length, 2);
  }
  const b = kur({ duyulan: "/panel" });
  await b.mesaj({ voice: { file_id: "V", duration: 2 } });
  assert.ok(b.tg.some((m) => /Anladım/.test(m.text)) && !kayitlar(b).length);
});

test("izin cümlesi okunmayan, uzunluğu ya da sözü uymayan kayıt alınmaz; nedeni söylenir", async () => {
  for (const [kurulum, ek, ses, neden] of [
    [{}, { voice: undefined, text: "merhaba" }, {}, /ses dosyasıyla yanıt ver/],
    [{}, {}, { duration: 2 }, /2 sn sürdü/],
    [{}, {}, { duration: 8 }, /8 sn sürdü/], // metin 176 harf: motor saniyede 24 harften hızlı okumayı almaz
    [{}, {}, { duration: 60 }, /60 sn sürdü/],
    [{}, {}, { file_size: 9e6 }, /çok büyük/],
    [{ duyulan: "Bugün hava çok güzel, <b>sahile</b> gidelim" }, {}, {}, /metne uymadı[\s\S]*Bugün hava/],
    [{ duyulan: METIN.replace(" ve videolarda kullanılmasına izin veriyorum", "") }, {}, {}, /metne uymadı/],
    [{ duyulan: METIN.replace("izin veriyorum", "izin vermiyorum") }, {}, {}, /metne uymadı/],
    [{ duyulan: "" }, {}, {}, /yazıya dökülemedi/],
    [{ dosya: false }, {}, {}, /indirilemedi/],
  ]) {
    const b = kur(kurulum);
    await b.oku(ek, ses);
    assert.match(b.son().text, neden);
    assert.ok(!b.son().text.includes("botT"), "dosya adresi yazılmaz");
    assert.deepEqual(kayitlar(b), []);
  }
});

test("kelimesi değişmişse gerçekten söylenen saklanır; altıncı ses alınmaz", async () => {
  const b = kur({ duyulan: METIN.replace("Hazır mısınız?", "Hazır mıyız?") });
  for (let i = 0; i < 6; i++) {
    await b.oku();
    await new Promise((r) => setTimeout(r, 2));
  }
  assert.match(b.son().text, /En çok 5 ses/);
  const { sesler } = JSON.parse(b.store.get("sesim"));
  assert.deepEqual([sesler.length, new Set(sesler.map((s) => s.ad)).size, sesler[0].soz, kayitlar(b).length], [5, 5, b.duyulan, 6]);
});

test("Klonu Dene: istek poda gider, örnek sohbete gelir ve bir daha okutulmadan dinlenir; okunamazsa nedeni yazar", async () => {
  const b = kur();
  await b.oku();
  assert.equal("ses_ornek" in (await b.kuyruk()), false, "Mert istemeden örnek okunmaz");
  await b.bas("Klonu Dene");
  assert.match(b.son().text, /Kuyrukta video yok[\s\S]*Şimdi açmazsan örnek, ilk videon üretilirken/);
  assert.equal(b.dugmeler()[0].callback_data, "/uret_baslat");
  const [{ ses, soz, an }] = (await b.kuyruk()).ses_ornek;
  assert.ok(soz === METIN && an > 0);
  assert.equal(await b.podYolla(ses, KAYIT, "audio/ogg", "ESKI"), 401);
  b.sesGitmez = true;
  assert.equal(await b.podYolla(ses, KAYIT, "audio/ogg"), 502, "Telegram almadıysa pod yeniden yollar");
  assert.ok("ses_ornek" in (await b.kuyruk()));
  b.sesGitmez = false;
  assert.equal(await b.podYolla(ses, KAYIT, "audio/ogg"), 204);
  const klon = b.tg.at(-1);
  assert.deepEqual([klon.metod, klon.boy, klon.reply_markup.inline_keyboard[0][0].callback_data], ["sendVoice", KAYIT.length, `+/sesim ac ${ses}`]);
  assert.equal("ses_ornek" in (await b.kuyruk()), false);
  await b.dokun(`/sesim ses ${ses}`);
  await b.bas("Klonu Dinle");
  assert.deepEqual([b.tg.at(-1).metod, b.tg.at(-1).voice], ["sendVoice", "KLON"]);

  await b.oku();
  await b.bas("Klonu Dene");
  const [ikinci] = (await b.kuyruk()).ses_ornek;
  assert.equal(await b.podYolla(ikinci.ses, JSON.stringify({ hata: "kayıt <sessiz>" }), "application/json"), 204);
  assert.match(b.son().text, /hazırlanamadı: kayıt <sessiz>/);
  assert.equal("ses_ornek" in (await b.kuyruk()), false);
  assert.equal(await b.podYolla("silinmis", KAYIT, "audio/ogg"), 204);
});

test("tek ses saklanan günlerden kalan kayıt ve kuyruktaki işi çalışmayı sürdürür", async () => {
  const b = kur({ kv: { sesim: JSON.stringify({ acik: true, soz: "Eski söz.", sn: 10, ts: 1 }), sesim_kayit: KAYIT } });
  assert.deepEqual((await b.ayar()).sesim, { soz: "Eski söz.", ses: "1", ad: "Kendi Sesim" });
  for (const ses of ["", "1"]) assert.equal((await b.podIstegi(ses)).status, 200);
  await b.oku();
  assert.equal((await b.ayar()).sesim.ses, "1", "yeni ses seçilene kadar eskisi anlatır");
  await b.dokun("/sesim sil 1");
  assert.deepEqual([(await b.podIstegi("")).status, kayitlar(b).length], [404, 2]);
});

test("okunuş defteri: yazılan kelime pod her sorduğunda gider, yenisi eskisinin yerine geçer, silinince gider", async () => {
  const b = kur();
  assert.deepEqual((await b.kuyruk()).okunus, []);
  await b.dokun("/video_ayar anlatici");
  await b.bas("Okunuş Defteri");
  await b.bas("Okunuş Ekle");
  const istem = { reply_to_message: { text: b.son().text } };
  await b.mesaj({ text: "Shakespeare = Şekspir\nNew  York → Nüv York\n<b>x</b> yanlış satır\nAI = 5", ...istem });
  assert.match(b.son().text, /2 okunuş kaydedildi[\s\S]*Shakespeare → <b>Şekspir/);
  await b.mesaj({ text: "SHAKESPEARE = Şeyksipir", ...istem });
  assert.deepEqual((await b.kuyruk()).okunus, [["New York", "Nüv York"], ["SHAKESPEARE", "Şeyksipir"]]);
  await b.mesaj({ text: "Merhaba", ...istem });
  assert.match(b.son().text, /anlayamadım, kaydetmedim/);
  await b.bas("New York");
  assert.deepEqual((await b.kuyruk()).okunus, [["SHAKESPEARE", "Şeyksipir"]]);
  await b.mesaj({ text: Array.from({ length: 40 }, (_, i) => `kelime${i} = okunuş`).join("\n"), ...istem });
  assert.equal((await b.kuyruk()).okunus.length, 30);
  assert.ok(b.dugmeler().every((d) => Buffer.byteLength(d.callback_data) <= 64) && !b.dugmeler().some((d) => /Ekle/.test(d.text)));
});

test("söz benzerliği sıraya bakar", () => {
  assert.equal(sozTutuyor(METIN, METIN.toLocaleUpperCase("tr")), 1);
  assert.ok(sozTutuyor(METIN, `${METIN} ${METIN}`) < 0.6);
  assert.ok(sozTutuyor(METIN, METIN.split(" ").reverse().join(" ")) < 0.5);
  assert.equal(sozTutuyor(METIN, ""), 0);
});

test("kuyruktaki tek video kendi sesini seçer: genel ayar ve öteki iş değişmez, silinmiş ses seçilemez, konuşmalı videoda düğme yok", async () => {
  const is = (id, ek = {}) => ({ id, konu: `konu ${id}`, baslik: `Başlık ${id}`, seslendirmeler: ["Merhaba."], sahne_promptlari: ["A cat."], prompt: "A cat.", anlatici: "masal", ...ek });
  const ses = (id, ad) => ({ id, ad, soz: `${ad} okudu.`, sn: 9, ts: 1 });
  const b = kur({ kv: { sesim: JSON.stringify({ acik: false, secili: "", sesler: [ses("s1", "Ayşe"), ses("s2", "Baba <3")] }), uret_kuyruk: JSON.stringify([is("a"), is("b"), is("c", { konusanlar: [{ kim: "kahraman", ses: "kadin_1" }] })]) } });
  const isler = () => JSON.parse(b.store.get("uret_kuyruk"));
  const sesler = () => isler().map((x) => x.anlatici_kayit?.ses);
  await b.dokun("/is_anlatici a");
  await b.bas("Klon Ses Seç");
  assert.match(b.son().text, /hazır anlatıcı/);
  await b.bas("Baba <3");
  assert.deepEqual([sesler(), isler()[0].anlatici_kayit.soz], [["s2", undefined, undefined], "Baba <3 okudu."]);
  assert.match(b.son().text, /✅ Anlatan: 🎤 Baba &lt;3[^]*🎤 Klon ses/);
  assert.equal((await b.ayar()).sesim, undefined);
  await b.dokun("/is_anlatici a klon");
  await b.bas("Hazır Anlatıcı");
  assert.deepEqual(sesler(), [undefined, undefined, undefined]);
  await b.dokun("/is_anlatici b klon:yok");
  assert.match(b.son().text, /artık kayıtlı değil/);
  await b.dokun("/is_anlatici c");
  assert.ok(!b.dugmeler().some((d) => d.text.includes("Klon")));
});
