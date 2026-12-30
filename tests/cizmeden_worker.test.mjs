// Çizmeden Düzelt: yalnız Mert'in dokunuşuyla sıraya girmeli, seçilmeyen hiçbir şeyi değiştirmemeli, yeni video kendiliğinden herkese açılmamalı.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { KART_HIZI, ortalama } from "../video/telegram/panel.js";
import { ekranKusuru } from "../video/telegram/onarim.js";
import { nesneTaklit } from "./nesne_taklit.mjs";
import { runpodTaklit } from "./runpod_taklit.mjs";

const { default: worker, OrtakDeger } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const VID = "abcdefghijk", VID2 = "ABCDEFGHIJK", GUN = 86400000;
const IS = {
  id: "a1", konu: "fener", tarz: "anime", baslik: "Fener <1>", aciklama: "Açıklama", etiketler: ["a"], ilk_yorum: "Yorum", kapak: "SON IŞIK", sahne_promptlari: ["p1", "p2"],
  seslendirmeler: ["s1", "s2"], sure: 10, cozunurluk: "720p60", tts: "oto", yayin_turu: "short", altyazi: "neon", anlatici: "huzun", imza: "Kanal",
};
const KLON = { acik: true, secili: "s1", sesler: [{ id: "s1", ad: "Benim", soz: "Merhaba.", sn: 9, ts: 1 }] };

function kur({ is = {}, kayit = {}, sakli = Date.now(), kv = {} } = {}) {
  const tg = [], runpod = [];
  const store = new Map(Object.entries({
    "is_yedek:a1": { ...IS, ...is }, kurgu_sakli: sakli ? [{ id: "a1", ts: sakli, cins: "kadin", ruh: "huzun" }] : [],
    uretim_gecmis: [{ id: "a1", baslik: IS.baslik, videoId: VID, durum: "yayinda", tur: "short", sure: 10, res: "720p60", dk: 20, usd: 0.2, ts: 1, ...kayit }], ...kv,
  }).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", YOUTUBE_CLIENT_ID: "a", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "c",
    CHAT_MEMORY: { get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; }, put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k), list: async () => ({ keys: [], list_complete: true }) },
  };
  env.ORTAK = nesneTaklit(OrtakDeger, env);
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    if (url.includes("api.telegram.org")) {
      const m = { metod: url.split("/").pop(), ...(typeof init.body === "string" ? JSON.parse(init.body) : {}) };
      tg.push(m);
      if (m.text && m.reply_markup?.inline_keyboard) assert.equal(ekranKusuru(m), "", m.text);
      return Response.json({ ok: true, result: { message_id: 900 } });
    }
    if (url.includes("runpod.io")) return runpodTaklit(url, init, runpod, { pods: [], bakiye: 10, saatlik: 0.1 });
    if (url.includes("oauth2")) return Response.json({ access_token: "tok" });
    if (url.includes("/youtube/v3/videos")) return Response.json({ items: [{ id: VID, status: { privacyStatus: url.includes(VID2) ? "private" : "public" }, statistics: { viewCount: "5" }, snippet: { title: "Fener" } }] });
    return Response.json({ items: [] });
  };
  const gonder = async (u) => {
    const p = [];
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(u) }), env, { waitUntil: (x) => p.push(x) });
    await Promise.all(p);
    return tg.filter((m) => m.text).at(-1);
  };
  const kimden = { from: { id: 42 }, chat: { id: 42 } };
  return {
    env, store, tg, runpod,
    dokun: (data) => gonder({ callback_query: { id: String(Math.random()), data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    yanitla: (text, istem) => gonder({ update_id: Math.random(), message: { message_id: 8, text, ...kimden, reply_to_message: { text: istem } } }),
    pod: async (body) => {
      const r = await worker.fetch(new Request("https://w/kuyruk_api/done", { method: "POST", headers: { "x-mert-key": "K" }, body: JSON.stringify(body) }), env, {});
      assert.equal(r.status, 200);
      return tg.filter((m) => m.text).at(-1);
    },
    kuyruk: async () => (await env.CHAT_MEMORY.get("uret_kuyruk", "json")) || (await ortak(env, "uret_kuyruk")) || [],
    json: (k) => JSON.parse(store.get(k) || "null"),
  };
}
const ortak = async (env, ad) => (await env.ORTAK.get(env.ORTAK.idFromName("ortak")).fetch(`https://ortak/${ad}`).then((r) => (r.ok ? r.json() : null)).catch(() => null));
const veri = (m) => m.reply_markup.inline_keyboard.flat().map((d) => d.callback_data).filter(Boolean);
const DUGME = "/cizmeden a1";

test("düğme yalnız görüntüsü saklı videonun kartında çıkar", async () => {
  assert.ok(veri(await kur().dokun(`/yt ${VID}`)).includes(DUGME));
  for (const ortam of [{ sakli: 0 }, { sakli: Date.now() - 6.1 * GUN }, { kayit: { id: "b2" } }]) assert.ok(!veri(await kur(ortam).dokun(`/yt ${VID}`)).includes(DUGME));
  const b = kur({ sakli: 0 });
  await b.pod({ sakli: [{ id: "a1", ts: Date.now() }], sessiz: true });
  assert.equal(b.tg.length, 0); // liste sessizce yazılır
  assert.ok(veri(await b.dokun(`/yt ${VID}`)).includes(DUGME));
  for (const ortam of [{ sakli: 0 }, { is: { secim: { seri: "s", bolum: 1 } } }]) assert.match((await kur(ortam).dokun(DUGME)).text, /saklı değil/);
});

test("seçilen değişir, seçilmeyen aynı kalır; kuyruğa yalnız Sıraya Koy yazar ve pod açmaz", async () => {
  const b = kur({ kv: { uret_kuyruk: [{ ...IS, id: "z9" }] } });
  let m = await b.dokun(DUGME);
  assert.ok(!veri(m).includes(`${DUGME} sirala`)); // değişen yokken sıraya konmaz
  assert.match((await b.dokun(`${DUGME} sirala`)).text, /Önce neyin değişeceğini seç/);
  await b.dokun(`${DUGME} ses kadin`); // zaten o okuyor: pod boşuna açılmasın
  assert.ok(!veri(await b.dokun(`${DUGME} ton huzun`)).includes(`${DUGME} sirala`));
  await b.dokun(`${DUGME} sil`);
  assert.ok(veri(await b.dokun(`${DUGME} ses`)).includes(`${DUGME} ses erkek`));
  await b.dokun(`${DUGME} ses erkek`);
  m = await b.dokun(`${DUGME} altyazi karaoke`);
  assert.match(m.text, /Ses: 👩 Kadın, 💧 Hüzün, yenisi <b>👨 Erkek, 💧 Hüzün<\/b>\n🎵 Müzik: normal\n🔤 Altyazı: 🌌 Neon, yenisi <b>🎤 Karaoke<\/b>\n🖼 Kapak: SON IŞIK\n[\s\S]*gizli yüklenir/);
  assert.equal((await b.kuyruk()).length, 1);
  await b.dokun(`${DUGME} sirala`);
  const [yeni, eski] = await b.kuyruk();
  assert.equal(eski.id, "z9");
  const { id, tarih, hazir_video, yeniden, elle, altyazi, anlatici_cins, ...ayni } = yeni;
  const { id: _i, altyazi: _a, ...asil } = IS;
  assert.deepEqual(ayni, asil);
  assert.deepEqual([hazir_video, elle, altyazi, anlatici_cins], ["kurgu:a1", true, "karaoke", "erkek"]);
  assert.deepEqual(yeniden, { asil: "a1", eski: VID, ses: true, ton: false, paylas: false });
  assert.equal(b.runpod.filter((x) => x.metod && x.metod !== "GET").length, 0);
  assert.match((await b.dokun(`${DUGME} altyazi tek`)).text, /Tek Kelime/);
  assert.match((await b.dokun(`${DUGME} sirala`)).text, /zaten sırada/);
  assert.equal((await b.kuyruk()).length, 2);
  // Kuyruktaki kartında senaryosu, kalitesi değiştirilemez
  assert.deepEqual(veri(await b.dokun(`/is ${id}`)).filter((x) => x.includes(id)), [`/uret_prompt ${id}`, `/is_sil ${id}`]);
});

test("yalnız kapak değişirse yeni video yüklenmez; hiç yayınlanmayan video öteki hesaplara gidebilir", async () => {
  const b = kur({ kayit: { durum: "onay" } });
  await b.dokun(`${DUGME} kapak`);
  const istem = b.tg.at(-1).text;
  assert.match((await b.yanitla("x".repeat(41), istem)).text, /en çok 40 harf/);
  assert.match((await b.yanitla("Fener Söndü", istem)).text, /Fener Söndü[\s\S]*Yeni video yüklenmez/);
  await b.dokun(`${DUGME} sirala`);
  const [yeni] = await b.kuyruk();
  assert.equal(yeni.kapak, "Fener Söndü");
  assert.deepEqual(yeni.yeniden, { asil: "a1", eski: VID, ses: false, ton: false, paylas: true, kapak: VID });
});

test("dudağı söze uyan videoda ve seride ses seçilmez, klonlanan ses işe yazılır", async () => {
  for (const is of [{ konusanlar: [null, { ad: "Can" }] }, { dizi: { id: "d", ad: "D", bolum: 2 } }]) {
    const b = kur({ is });
    assert.ok(!veri(await b.dokun(DUGME)).includes(`${DUGME} ses`));
    await b.dokun(`${DUGME} ses erkek`); // eski ekrandan gelen dokunuş
    assert.match((await b.dokun(`${DUGME} sirala`)).text, /Önce neyin/);
  }
  const b = kur({ kv: { sesim: KLON }, is: { anlatici_cins: "kadin" } });
  await b.dokun(`${DUGME} ses klon`);
  await b.dokun(`${DUGME} ton korku`);
  await b.dokun(`${DUGME} sirala`);
  const [yeni] = await b.kuyruk();
  assert.deepEqual([yeni.anlatici_kayit, yeni.anlatici, yeni.anlatici_elle, yeni.yeniden.ses, yeni.yeniden.ton], [{ soz: "Merhaba.", ses: "s1" }, "korku", true, true, true]);
  // Klonlanan sesle çıkmış videoya hazır anlatıcı seçilirse klon işten çıkar
  const c = kur({ is: { anlatici_kayit: { soz: "x", ses: "s1" } } });
  await c.dokun(`${DUGME} ses kadin`);
  await c.dokun(`${DUGME} sirala`);
  assert.deepEqual([(await c.kuyruk())[0].anlatici_kayit, (await c.kuyruk())[0].anlatici_cins], [undefined, "kadin"]);
});

test("düzeltilen video takvim modunda bile kendiliğinden yayına girmez, ortalamayı bozmaz, ikinci kez de düzeltilir", async () => {
  const b = kur({ kv: { yt_upload_mode: "takvim" } });
  await b.dokun(`${DUGME} ses erkek`);
  await b.dokun(`${DUGME} sirala`);
  const { id } = (await b.kuyruk())[0];
  const m = await b.pod({ id, message: "✅ HAZIR, ONAYINI BEKLİYOR: Fener\n📱 Short • 10 sn • 720p60 • 6 dk sürdü • ~$0.06", yayin: { videoId: VID2, yorum: "Yorum", baslik: "Fener" } });
  assert.match(m.text, /Eski video olduğu gibi duruyor/);
  assert.ok(veri(m).includes(`/yayinla ${VID2}`) && veri(m).includes(`+/yt_gizle ${VID}`));
  assert.deepEqual(b.json("yayin_plani") || (await ortak(b.env, "yayin_plani")) || [], []);
  assert.match(m.text, /Eski video olduğu gibi duruyor/);
  const g = b.json("uretim_gecmis");
  assert.deepEqual([g[0].id, g[0].durum, g[0].takvim_disi, g[0].yeniden], [id, "onay", true, { asil: "a1", eski: VID, ses: true, ton: false, paylas: false }]);
  assert.equal(ortalama(g).dk, 20 / KART_HIZI); // yalnız asıl videonun 20 dakikası, H100'e çevrilmiş
  // Yedeği tekrar üretilirse baştan çizilir
  assert.deepEqual([b.json(`is_yedek:${id}`).hazir_video, b.json(`is_yedek:${id}`).yeniden], [undefined, undefined]);
  // Düzeltilmişin düzeltmesi asıl görüntüden yapılır, yeni sesi yeniden okunur
  assert.ok(veri(await b.dokun(`/yt ${VID2}`)).includes(`/cizmeden ${id}`));
  await b.dokun(`/cizmeden ${id} altyazi tek`);
  await b.dokun(`/cizmeden ${id} sirala`);
  const [iki] = await b.kuyruk();
  assert.deepEqual([iki.hazir_video, iki.anlatici_cins, iki.altyazi, iki.yeniden], ["kurgu:a1", "erkek", "tek", { asil: "a1", eski: VID2, ses: true, ton: false, paylas: false }]);
});

test("eskisi takvimde bekliyorsa haber bunu söyler, gizlenince takvimden de çıkar", async () => {
  const b = kur({ kayit: { durum: "onay" }, kv: { yayin_plani: [{ videoId: VID, ts: Date.now() + 86400000 }] } });
  await b.dokun(`${DUGME} altyazi karaoke`);
  await b.dokun(`${DUGME} sirala`);
  const m = await b.pod({ id: (await b.kuyruk())[0].id, message: "✅ HAZIR, ONAYINI BEKLİYOR: Fener", yayin: { videoId: VID2, yorum: "", baslik: "Fener" } });
  assert.match(m.text, /Eski video hâlâ takvimde/);
  await b.dokun(`+/yt_gizle ${VID} evet`);
  assert.deepEqual(await ortak(b.env, "yayin_plani"), []);
});

test("müzik düzeyi değişir, yanlış okunan söz aynı sesle baştan okutulur", async () => {
  let b = kur({ is: { muzik: "kisik", anlatici_kayit: { soz: "Merhaba.", ses: "s1" } }, kv: { sesim: KLON } });
  await b.dokun(`${DUGME} muzik kisik`); // zaten öyle
  assert.match((await b.dokun(`${DUGME} sirala`)).text, /Önce neyin/);
  assert.ok(veri(await b.dokun(`${DUGME} muzik`)).includes(`${DUGME} muzik oto`));
  assert.match((await b.dokun(`${DUGME} muzik yok`)).text, /Müzik: 🔉 kısık, yenisi <b>🔇 yok<\/b>/);
  await b.dokun(`${DUGME} sirala`);
  let [yeni] = await b.kuyruk();
  assert.deepEqual([yeni.muzik, yeni.yeniden.ses, yeni.anlatici_kayit], ["yok", false, { soz: "Merhaba.", ses: "s1" }]);
  b = kur({ is: { anlatici_cins: "erkek" }, kayit: { yeniden: { asil: "a1", ses: true } } });
  assert.match((await b.dokun(`${DUGME} ses ayni`)).text, /Ses: 👨 Erkek, 💧 Hüzün, yenisi <b>👨 Erkek, 💧 Hüzün, baştan okunur<\/b>/);
  await b.dokun(`${DUGME} sirala`);
  [yeni] = await b.kuyruk();
  assert.deepEqual([yeni.anlatici_cins, yeni.yeniden.ses, yeni.yeniden.ton], ["erkek", true, false]);
});

test("biten videoya Mert'in kendi müziği konur; hazır müziğe dönülünce kalkar, silinen müzik söylenir", async () => {
  const MUZIKLER = { secili: "", liste: [{ id: "m1", ad: "Şarkım", sn: 95, ts: 1, dosya: ["Audio", "X"] }, { id: "m2", ad: "Öteki", sn: 0, ts: 2, dosya: ["Audio", "Y"] }] };
  let b = kur({ is: { muzik: "yok" }, kv: { muzigim: MUZIKLER } });
  assert.ok(veri(await b.dokun(`${DUGME} muzik`)).includes(`${DUGME} muzik parca:m1`));
  assert.match((await b.dokun(`${DUGME} muzik parca:m1`)).text, /Müzik: 🔇 yok, yenisi <b>🎼 Şarkım<\/b>/);
  await b.dokun(`${DUGME} sirala`);
  let [yeni] = await b.kuyruk();
  assert.deepEqual([yeni.muzik_kayit, yeni.muzik, yeni.yeniden.muzik, yeni.yeniden.ses], [{ id: "m1", ad: "Şarkım" }, "oto", true, false]);

  const KENDI = { is: { muzik_kayit: { id: "m1", ad: "Şarkım" } }, kv: { muzigim: MUZIKLER } };
  b = kur(KENDI);
  assert.match((await b.dokun(DUGME)).text, /Müzik: 🎼 Şarkım\n/);
  await b.dokun(`${DUGME} muzik parca:m1`); // zaten çalan
  assert.match((await b.dokun(`${DUGME} sirala`)).text, /Önce neyin/);
  await b.dokun(`${DUGME} muzik parca:hazir`);
  await b.dokun(`${DUGME} sirala`);
  [yeni] = await b.kuyruk();
  assert.deepEqual(["muzik_kayit" in yeni, yeni.yeniden.muzik], [false, undefined]);

  b = kur(KENDI); // müziğe dokunulmazsa eskisi kalır
  await b.dokun(`${DUGME} altyazi karaoke`);
  await b.dokun(`${DUGME} sirala`);
  assert.deepEqual((await b.kuyruk())[0].muzik_kayit, { id: "m1", ad: "Şarkım" });

  b = kur({ kv: { muzigim: MUZIKLER } });
  await b.dokun(`${DUGME} muzik parca:m2`);
  b.store.set("muzigim", JSON.stringify({ secili: "", liste: [] }));
  await b.dokun(`${DUGME} sirala`);
  assert.equal((await b.kuyruk()).length, 0, "silinen müzikle iş sıraya girmez");
});

test("ilk videoya verilen yayın saati düzeltilene geçmez; Mert ona ayrıca saat verirse uyulur", async () => {
  const an = Date.now() + 5 * 3600000;
  for (const saat of [0, an]) {
    const b = kur({ is: { yayin_ani: an - 3600000 }, kv: { yt_upload_mode: "takvim" } });
    await b.dokun(`${DUGME} altyazi karaoke`);
    await b.dokun(`${DUGME} sirala`);
    const [is] = await b.kuyruk();
    assert.equal(is.yayin_ani, undefined);
    if (saat) await b.env.ORTAK.get(b.env.ORTAK.idFromName("ortak")).fetch("https://ortak/uret_kuyruk", { method: "PUT", body: JSON.stringify([{ ...is, yayin_ani: saat }]) });
    const m = await b.pod({ id: is.id, message: "✅ HAZIR, ONAYINI BEKLİYOR: Fener", yayin: { videoId: VID2, yorum: "", baslik: "Fener" } });
    const plan = b.json("yayin_plani") || (await ortak(b.env, "yayin_plani")) || [];
    assert.deepEqual(plan.map((p) => [p.videoId, p.ts]), saat ? [[VID2, an]] : [], m.text);
  }
});

test("biten video sonradan başka dilde yapılır: yalnız o dilde açık hesabı olan dil sıraya girer, aynı dil iki kez girmez", async () => {
  const hesap = (id, dil) => ({ id, platform: "tiktok", ad: id, acik: true, kanal: `k${id}`, org: "o", ...(dil ? { dil } : {}) });
  const b = kur({ is: { yayin_ani: 5 }, kv: { sosyal_hesap: { anahtar: "x", hesaplar: [hesap("h1", "es"), hesap("h2", "de"), hesap("h3")] }, "paylas:a1-de:meta": { baslik: "Fertig", ts: Date.now(), dil: "de" } } });
  assert.ok(veri(await b.dokun(DUGME)).includes(`${DUGME} dil`));
  let m = await b.dokun(`${DUGME} dil`);
  assert.match(m.text, /🇬🇧 İngilizce: bu dilde açık hesabın yok\n🇪🇸 İspanyolca: yapılabilir\n🇩🇪 Almanca: hazır/);
  assert.deepEqual(veri(m).filter((x) => /dil |video/.test(x)), [`${DUGME} dil es`, "/sosyal video a1-de"]);
  for (const olmaz of ["en", "de", "xx"]) await b.dokun(`${DUGME} dil ${olmaz}`);
  assert.deepEqual(await b.kuyruk(), []);
  m = await b.dokun(`${DUGME} dil es`);
  assert.match(m.text, /Sıranın başına kondu[\s\S]*🇪🇸 İspanyolca sürüm/);
  const [yeni] = await b.kuyruk();
  assert.deepEqual([yeni.hazir_video, yeni.yeniden, yeni.yayin_ani, yeni.elle, yeni.seslendirmeler], ["kurgu:a1", { asil: "a1", eski: VID, diller: ["es"], kim: "a1", ses: false, ton: false }, undefined, true, IS.seslendirmeler]);
  assert.equal(b.runpod.filter((x) => x.metod && x.metod !== "GET").length, 0, "pod kendiliğinden açılmaz");
  m = await b.dokun(`${DUGME} dil`);
  assert.match(m.text, /🇪🇸 İspanyolca: sırada/);
  await b.dokun(`${DUGME} dil es`);
  assert.equal((await b.kuyruk()).length, 1);
  assert.match((await b.dokun(`/is ${yeni.id}`)).text, /🌍 İspanyolca sürümü yapılacak/);
  // Dil işi sıradayken sesi, altyazısı da düzeltilebilir
  await b.dokun(`${DUGME} altyazi tek`);
  await b.dokun(`${DUGME} sirala`);
  assert.equal((await b.kuyruk()).length, 2);
  // Biten iş sessizce kapanır, geçmişe yeni video yazılmaz
  await b.pod({ id: yeni.id, sessiz: true });
  assert.match((await b.dokun(`${DUGME} dil`)).text, /🇪🇸 İspanyolca: yapılabilir/); // sürüm gelmediyse yeniden denenebilir
  assert.equal(b.json("uretim_gecmis").length, 1);
});

test("ekranda konuşan kişili videoda başka dil önerilmez", async () => {
  const b = kur({ is: { konusanlar: [null, { ad: "Can" }] }, kv: { sosyal_hesap: { hesaplar: [{ id: "h1", platform: "tiktok", ad: "a", acik: true, dil: "es" }] } } });
  assert.ok(!veri(await b.dokun(DUGME)).includes(`${DUGME} dil`));
  await b.dokun(`${DUGME} dil es`);
  assert.deepEqual(await b.kuyruk(), []);
});

test("düzeltilen videonun kendiliğinden çıkan sürümü ikinci kez yapılmaz; sonradan yapılanı düzeltilmiş videoya bağlanır", async () => {
  const kayit = (id, videoId, ek) => ({ id, baslik: IS.baslik, videoId, durum: "onay", tur: "short", sure: 10, ts: 1, ...ek });
  const hesap = (dil) => ({ id: dil, platform: "tiktok", ad: dil, acik: true, kanal: dil, org: "o", dil });
  const b = kur({ kv: {
    uretim_gecmis: [kayit("d1", VID2, { yeniden: { asil: "a1", ses: true } }), kayit("a1", VID), kayit("s1", "SAHNESIYENI", { yeniden: { asil: "a1", sahne: 2 } })],
    "is_yedek:d1": { ...IS, id: "d1", anlatici_cins: "erkek", yeniden: { asil: "a1", ses: true } },
    sosyal_hesap: { anahtar: "x", hesaplar: [hesap("es"), hesap("de")] }, "paylas:d1-es:meta": { baslik: "El Faro", ts: Date.now(), dil: "es" }, "paylas:s1-de:meta": { baslik: "Neu", ts: Date.now(), dil: "de" },
  } });
  for (const id of ["d1", "a1"]) {
    const m = await b.dokun(`/cizmeden ${id} dil`);
    assert.match(m.text, /İspanyolca: hazır\n🇩🇪 Almanca: yapılabilir/, id); // sahnesi değişenin görüntüsü başkadır, sürümü sayılmaz
    assert.ok(veri(m).includes("/sosyal video d1-es"));
  }
  await b.dokun("/cizmeden d1 dil es");
  assert.equal((await b.kuyruk()).length, 0);
  await b.dokun("/cizmeden d1 dil de");
  const [is] = await b.kuyruk();
  assert.deepEqual([is.anlatici_cins, is.yeniden], ["erkek", { asil: "a1", eski: VID2, diller: ["de"], kim: "d1", ses: true, ton: false }]);
});
