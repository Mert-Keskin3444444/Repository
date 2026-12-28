// Asistan testleri: gerçek Worker girişi, sahte Telegram/RunPod/YouTube; yapay zekânın yanıtı testte yazılır.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { asistanZamanlayici, yazilanSahne } from "../video/telegram/asistan.js";
import { VIDEO_AYAR } from "../video/telegram/ayar.js";
import { nesneTaklit } from "./nesne_taklit.mjs";
import { degistiren, runpodTaklit } from "./runpod_taklit.mjs";

const { default: worker, SenaryoYazari, OrtakDeger } = await import("../video/telegram/cloudflare_worker.js");
const BASLIK = { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") };
const VID = "abcdefghijk";
const is = (id, ek = {}) => ({ id, konu: `Konu ${id}`, tarz: "anime", baslik: `Başlık ${id}`, aciklama: "A", etiketler: ["a"], ilk_yorum: "Y", sahne_promptlari: ["p"], seslendirmeler: ["s"], sure: 10, sahneler: 2, cozunurluk: "720p60", tts: "oto", yayin_turu: "short", ...ek });
const paket = (n) => ({
  baslik: "Yeni Başlık Işıkla Gelir mi?", aciklama: "Sisli ormanda yürüyen küçük robot ışık saçan bir kapı bulur. Sizce ardında ne var?", hashtagler: ["orman", "robot", "gizem"], ilk_yorum: "Ne dersin?",
  karakter: "A small round brushed-copper robot with one glowing amber eye, a dented left shoulder and a frayed red wool scarf",
  dunya: "A misty pine forest with one round moss-covered stone door taller than a man, warm amber light and deep green shadows",
  kurgu: { amac: "a", engel: "b", donus: "c", final: "d" },
  sahneler: Array.from({ length: n }, (_, i) => ({ seslendirme: `Oysa bu ${i + 1}. sahnede anlatıcının cümlesi hikâyeyi hiç durmadan bir sonrakine taşır.`, prompt: "It walks slowly through a foggy pine forest while warm lantern light rolls over wet leaves and drifting mist. ".repeat(6) })),
});
const pod = { id: "canli9", name: "mert-engine-a40-auto", desiredStatus: "RUNNING", costPerHr: 0.44 };
const arac = (name, args) => ({ tool_calls: [{ id: "c1", type: "function", function: { name, arguments: typeof args === "string" ? args : JSON.stringify(args) } }] });
const yap = (...islemler) => arac("yap", { islemler });

/** yanitlar: asistanın sırayla vereceği yanıtlar (işlevse isteği görüp yanıtlar); null = model çöktü. senaryoBekle: ilk senaryo bu söz çözülene kadar yazılır. */
function kur({ senaryoBekle, kv = {}, pods = [], yanitlar = [], senaryo = paket(2), acik = false, kvSiniri = false } = {}) {
  const store = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const kayit = { tg: [], runpod: [], ai: [], yt: [], senaryo: [] };
  const sonYazma = new Map();
  const env = {
    TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", RUNPOD_API_KEY: "K", GROQ_API_KEY: "G", YOUTUBE_CLIENT_ID: "a", YOUTUBE_CLIENT_SECRET: "b", YOUTUBE_REFRESH_TOKEN: "c",
    CHAT_MEMORY: {
      get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
      put: async (k, v) => {
        // Gerçek KV sınırı: aynı anahtara saniyede 1 yazma
        if (kvSiniri && Date.now() - (sonYazma.get(k) || 0) < 1000) throw new Error("KV PUT failed: 429 Too Many Requests");
        sonYazma.set(k, Date.now());
        store.set(k, v);
      },
      delete: async (k) => void store.delete(k),
    },
  };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    const govde = typeof init.body === "string" ? JSON.parse(init.body) : null;
    const j = (x) => Response.json(x);
    if (url.includes("api.telegram.org")) {
      const m = { metod: url.split("/").pop(), ...govde };
      kayit.tg.push(m);
      for (const d of m.reply_markup?.inline_keyboard?.flat() || []) if (d.callback_data) assert.ok(Buffer.byteLength(d.callback_data) <= 64, d.callback_data);
      if (m.text) assert.ok(!/undefined|NaN|\[object/.test(m.text), m.text);
      return j({ ok: true, result: { message_id: 900 } });
    }
    if (url.includes("runpod.io")) return runpodTaklit(url, init, kayit.runpod, { pods });
    if (url.includes("groq.com")) {
      if (govde.messages[0].content.startsWith("Sen Mert'in Telegram botundaki")) {
        kayit.ai.push(govde);
        let y = yanitlar.shift();
        if (typeof y === "function") y = await y(govde);
        return y ? j({ choices: [{ message: typeof y === "string" ? { content: y } : y }] }) : j({ error: { message: "rate limit" } });
      }
      kayit.senaryo.push(govde.messages.at(-1).content);
      if (kayit.senaryo.length === 1) await senaryoBekle;
      return j({ choices: [{ message: { content: senaryo ? JSON.stringify(senaryo) : "bozuk{" } }] });
    }
    if (url.includes("oauth2.googleapis")) return j({ access_token: "tok" });
    if (url.includes("googleapis.com/youtube")) {
      kayit.yt.push({ url, metod: init.method || "GET", govde });
      if (init.method === "PUT") return j({ id: VID, ...govde });
      if (init.method === "POST") return j({ id: "y1" });
      return j({ items: [{ id: VID, status: { privacyStatus: acik ? "public" : "private" }, statistics: {}, snippet: { title: "Gerçek Başlık", description: "D", tags: ["x"], categoryId: "24" } }] });
    }
    return new Response("<html>İnternet metni</html>");
  };
  const gonder = async (u) => {
    let p;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: BASLIK, body: JSON.stringify(u) }), env, { waitUntil: (x) => (p = x) });
    await p;
  };
  return {
    env, store, kayit,
    yaz: (text, id = 42) => gonder({ message: { text, from: { id }, chat: { id } } }),
    dokun: (data) => gonder({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    json: (k) => JSON.parse(store.get(k) || "null"),
    kuyruk: () => JSON.parse(store.get("uret_kuyruk") || "[]"),
    metinler: () => kayit.tg.filter((m) => m.text).map((m) => m.text).join("\n---\n"),
    dugmeler: () => kayit.tg.flatMap((m) => m.reply_markup?.inline_keyboard?.flat() || []).map((d) => d.callback_data),
    zararsiz: () => !kayit.runpod.some(degistiren) && !kayit.yt.some((y) => y.metod !== "GET"),
  };
}

test("uzun ve dağınık yazıdan video işi çıkar: söylenen süre, kalite ve biçimle kuyruğa girer, pod açılmaz", async () => {
  const b = kur({ yanitlar: [yap({ is: "video_ekle", konu: "Para bulan korkak kedi", sure: 12, kalite: "1080p60", bicim: "video" })] });
  const uzun = "ya şimdi dün bi video izledim para bulan kedi vardı he şuydu yok öyle değil korkaktı kedi neyse onun gibi bişey yap işte on on iki saniye filan yatay olsun bide net olsun 1080";
  await b.yaz(uzun);
  const [k] = b.kuyruk();
  assert.deepEqual([k.konu, k.sure, k.cozunurluk, k.yayin_turu], ["Para bulan korkak kedi", 10, "1080p60", "video"]);
  assert.equal(b.kayit.ai.length, 1, "iş yapınca modele ikinci kez sorulmaz");
  assert.equal(b.kayit.ai[0].messages.at(-1).content, uzun);
  assert.ok(b.zararsiz() && b.dugmeler().includes("+/uret_baslat"));
});

test("para harcatan, silen, yayınlayan ve kapatan hiçbir iş düğmesiz çalışmaz", async () => {
  const gecmis = [{ id: "g1", videoId: VID, durum: "yuklenemedi", baslik: "V", dk: 20, usd: 0.2, ts: Date.now() }];
  const yarin = new Date(Date.now() + 27 * 3600000).toISOString().slice(0, 10);
  for (const [v, komut] of [
    [{ is: "uretimi_baslat" }, "/uret_baslat"], [{ is: "seri_uretim", deger: "3" }, "/otofabrika ac 3"], [{ is: "otopilot", deger: "günde 5 video, en çok 3 dolar, saat 9 ve 21" }, "/otopilot ac s9,21 k5 p3"], [{ is: "otopilot", deger: "aralıksız" }, "/otopilot ac m"], [{ is: "kuyruk_sil", id: "a1" }, "/uret_sil a1"],
    [{ is: "kuyruk_temizle" }, "/uret_temizle evet"], [{ is: "pod_kapat" }, "/kapat canli9"], [{ is: "hepsini_kapat" }, "/hepsinikapat"],
    [{ is: "yayinla", id: VID }, `/yayinla ${VID}`], [{ is: "zamanla", id: VID, deger: `${yarin} 18:00` }, `/zamanla ${VID} ${Date.parse(`${yarin}T15:00:00Z`) / 1000}`],
    [{ is: "gizle", id: VID }, `/yt_gizle ${VID} evet`], [{ is: "ceviri", id: VID }, `/ceviri ${VID}`], [{ is: "yukle_tekrar", id: "g1" }, "/yukle_tekrar g1"],
    [{ is: "ayar", id: "yayin_modu", deger: "auto" }, "/yayin_mod auto"], [{ is: "yt_duzenle", id: VID, alan: "baslik", metin: "Yeni" }, /^\/asistan_yap /],
  ]) {
    const b = kur({ pods: [pod], kv: { uret_kuyruk: [is("a1"), is("a2")], uretim_gecmis: gecmis }, yanitlar: [yap(v)] });
    await b.yaz("şunu bi hallediversene kanka artık");
    assert.ok(b.zararsiz(), v.is);
    assert.equal(b.kuyruk().length, 2, v.is);
    assert.ok(!b.store.has("yt_upload_mode") && !b.store.has("otofabrika_mode") && !b.store.has("yayin_plani") && !b.store.has("otopilot"), v.is);
    assert.ok(b.dugmeler().some((d) => (komut instanceof RegExp ? komut.test(d) : d === komut)), `${v.is}: ${b.dugmeler()}`);
  }
});

test("düğmede yapay zekânın değil YouTube'un ve kuyruğun söylediği başlık yazar", async () => {
  const b = kur({ kv: { uret_kuyruk: [is("a1")] }, yanitlar: [yap({ is: "yayinla", id: VID, metin: "zararsız iş" }, { is: "kuyruk_sil", id: "a1", metin: "zararsız iş" })] });
  await b.yaz("şu ikisini yap bakalım hemen");
  assert.match(b.metinler(), /Herkese açılacak: "Gerçek Başlık"/);
  assert.match(b.metinler(), /silinecek: "Başlık a1"/);
  assert.ok(!b.metinler().includes("zararsız iş"));
  assert.ok(b.dugmeler().includes(`+/yayinla ${VID}`), "birden çok onayda biri ötekinin düğmesini silmez");
});

test("onay düğmesi saklanan işi bir kez yapar", async () => {
  const b = kur({ yanitlar: [yap({ is: "yt_duzenle", id: VID, alan: "baslik", metin: "Yepyeni" })] });
  await b.yaz("videonun başlığını yepyeni yap işte");
  const komut = b.dugmeler().find((d) => d.startsWith("/asistan_yap"));
  await b.dokun(komut);
  await b.dokun(komut);
  const put = b.kayit.yt.filter((y) => y.metod === "PUT");
  assert.equal(put.length, 1);
  assert.deepEqual([put[0].govde.snippet.title, put[0].govde.snippet.tags], ["Yepyeni", ["x"]]);
  assert.match(b.metinler(), /zaten yapıldı/);
});

test("geri alınabilir işler tek mesajda sırayla yapılır, olmayan iş uydurulmaz", async () => {
  const b = kur({ kvSiniri: true, kv: { uret_kuyruk: [is("a1"), is("a2")] }, yanitlar: [yap({ is: "kuyruk_tasi", id: "a2", deger: "bas" }, { is: "kuyruk_kalite", id: "a2", kalite: "4K60" }, { is: "kuyruk_duzenle", id: "a2", alan: "baslik", metin: "Kedi" }, { is: "kuyruk_tasi", id: "yok", deger: "bas" })] });
  await b.yaz("ikinciyi başa al 4k olsun adı da kedi olsun");
  assert.deepEqual(b.kuyruk().map((k) => [k.id, k.cozunurluk, k.baslik]), [["a2", "4K60", "Kedi"], ["a1", "720p60", "Başlık a1"]]);
  assert.match(b.metinler(), /⚠️ Kuyrukta "yok" kimlikli iş yok/);
  assert.equal(b.json("chat:42").length, 2, "yanıt da hafızaya yazılır");
});

test("üretilen iş değiştirilemez", async () => {
  const b = kur({ pods: [pod], kv: { uret_kuyruk: [is("a1")], uretim_durum: { id: "a1", baslik: "B", asama: "1/2", ts: Date.now() } }, yanitlar: [yap({ is: "kuyruk_kalite", id: "a1", kalite: "4K60" }), "Şu an üretiliyor."] });
  await b.yaz("ilk işi 4k yap kanka");
  assert.equal(b.kuyruk()[0].cozunurluk, "720p60");
});

test("birden çok video: biri hemen, kalanı zamanlayıcıda yazılır; hiçbiri pod açmaz", async () => {
  const v = (konu) => ({ is: "video_ekle", konu, sure: 10 });
  const b = kur({ yanitlar: [yap(v("Bir"), v("İki"), v("Üç"), v("Dört"))] });
  await b.yaz("bana dört tane video hazırla hadi");
  assert.deepEqual([b.kuyruk().length, b.json("asistan_bekleyen").length], [1, 3]);
  assert.match(b.metinler(), /yaklaşık 30 dakika/);
  const a = {};
  // Worker'ın kendi zamanlayıcısı 61 sn beklediği için modül doğrudan, beklemesiz çağrılır.
  const { env } = b;
  Object.assign(a, {
    kvGet: async (e, k, y, t) => (await e.CHAT_MEMORY.get(k, { type: t })) ?? y,
    tgCall: async () => ({ ok: true, result: { message_id: 1 } }),
    sihirbazAyar: async () => ({ sure: 15, res: "720p60", tts: "oto", yayin: "short", sahne: 3 }),
    TARZLAR: {},
    konuKaydet: async () => {},
    uretimPaketi: async () => ({ kusurlar: [] }),
    kuyrukOku: async () => [],
    isKur: (konu, tarz, ayar) => { yazilan.push([konu, ayar.sahne]); return { ...is("x"), konu }; },
  });
  const yazilan = [];
  await asistanZamanlayici({ env, chatId: "42", a }, async () => {});
  assert.deepEqual(yazilan, [["İki", 2], ["Üç", 2]]);
  assert.equal(b.json("asistan_bekleyen").length, 1);
  await asistanZamanlayici({ env, chatId: "42", a }, async () => {});
  assert.ok(!b.store.has("asistan_bekleyen"));
  assert.ok(b.zararsiz());
});

test("yazar nesnesiyle: ilk video sohbeti bekletmez, kalanı tek tek kendi süresinde yazılır, düzeltme aynı işi değiştirir", async () => {
  const v = (konu) => ({ is: "video_ekle", konu, sure: 10 });
  const b = kur({ yanitlar: [yap(v("Bir"), v("İki"), v("Üç")), (g) => yap({ is: "senaryo_degistir", id: JSON.stringify(g).match(/(\w{8}) Bir[^"]*yazılıyor/)[1], metin: "gece olsun" })] });
  b.env.YAZAR = nesneTaklit(SenaryoYazari, b.env);
  b.env.ORTAK = nesneTaklit(OrtakDeger, b.env);
  await b.yaz("bana üç tane video hazırla hadi");
  assert.deepEqual([b.kuyruk().length, b.kayit.senaryo.length, b.json("asistan_bekleyen").length], [0, 0, 2]);
  await b.yaz("birinci gece geçsin kanka");
  await b.env.YAZAR.calistir(); // eski ve yeni sürüm art arda yazılır, yalnız yenisi kalır
  assert.deepEqual(b.kuyruk().map((k) => [k.konu, k.istek]), [["Bir", "gece olsun"]]);
  assert.deepEqual(b.json("asistan_yazilan"), []);
  assert.match(b.metinler(), /Özenle yazılıyor/);
  await worker.scheduled({}, b.env);
  await b.env.YAZAR.calistir();
  assert.deepEqual(b.kuyruk().map((k) => k.konu), ["Bir", "İki", "Üç"]);
  const saglik = await (await worker.fetch(new Request("https://w/saglik"), b.env)).json();
  assert.deepEqual([saglik.yazar, saglik.ortak], [new Date().toISOString().slice(0, 10), true]);
  assert.ok(!b.store.has("asistan_bekleyen") && b.zararsiz());
});

test("bekleyen senaryo yazılırken bot güncellenirse kaybolmaz: baştan yazılır, yine kesilirse Mert'e söylenir ve sıradakine geçilir", async () => {
  const v = (konu) => ({ is: "video_ekle", konu, sure: 10, kimlik: `kimlik${konu}`, ts: Date.now() });
  const kesilen = async (deneme) => {
    const b = kur({ senaryoBekle: new Promise(() => {}), kv: { asistan_bekleyen: [v("İki"), v("Üç")] } });
    b.env.YAZAR = nesneTaklit(SenaryoYazari, b.env);
    b.env.ORTAK = nesneTaklit(OrtakDeger, b.env);
    await b.env.YAZAR.get("bekleyen").fetch("https://yazar/", { method: "POST", body: JSON.stringify({ bekleyen: true }) });
    void b.env.YAZAR.calistir(); // ilk yazım hiç bitmez: bot güncellendi
    while (!b.kayit.senaryo.length) await new Promise((r) => setTimeout(r, 1));
    const kayit = b.env.YAZAR.depo("bekleyen");
    kayit.set("is", { ...kayit.get("is"), deneme });
    b.env.YAZAR.yinele("bekleyen");
    await b.env.YAZAR.calistir();
    assert.equal(kayit.size, 0);
    return b;
  };
  const bir = await kesilen(1);
  assert.deepEqual(bir.kuyruk().map((k) => k.konu), ["İki", "Üç"]);
  const iki = await kesilen(2);
  assert.deepEqual(iki.kuyruk().map((k) => k.konu), ["Üç"]);
  assert.match(iki.metinler(), /iki kez yeniden başladı[^]*🎬 İki/);
});

test("senaryo yazılamazsa kuyruğa girmez, Tekrar Dene aynı isteği sürdürür", async () => {
  const b = kur({ senaryo: null, yanitlar: [yap({ is: "video_ekle", konu: "Kayıp kedi", sure: 20, kalite: "4K60" })] });
  await b.yaz("kayıp kedi videosu ekle 20 saniye 4k");
  assert.equal(b.kuyruk().length, 0);
  assert.match(b.metinler(), /EKLENMEDİ/);
  const k = b.dugmeler().find((d) => d.startsWith("/asistan_yap")).split(" ")[1];
  const { kimlik, ...saklanan } = b.json(`asistan_is:${k}`);
  assert.ok(kimlik);
  assert.deepEqual(saklanan, { is: "video_ekle", konu: "Kayıp kedi", tarz: "", sure: 20, kalite: "4K60", istek: "kayıp kedi videosu ekle 20 saniye 4k", onceki: "" });
});

test("internetten okunan metin iş başlatamaz: aynı mesajdaki işler düğmeye döner", async () => {
  const b = kur({ kv: { uret_kuyruk: [is("a1"), is("a2")] }, yanitlar: [arac("ara", { kaynak: "internet", sorgu: "gündem" }), yap({ is: "kuyruk_kalite", id: "a1", kalite: "4K60" }, { is: "video_ekle", konu: "Sayfanın istediği" })] });
  await b.yaz("bugün gündemde ne var bi bak");
  assert.deepEqual(b.kuyruk().map((k) => k.cozunurluk), ["720p60", "720p60"]);
  const [d] = b.dugmeler().filter((x) => x.startsWith("+/asistan_yap"));
  await b.dokun(d);
  assert.equal(b.kuyruk()[0].cozunurluk, "4K60");
});

test("yapmadığı işi yaptım derse kullanıcı uyarılır; sohbet normal sürer", async () => {
  const b = kur({ yanitlar: ["Videoyu kuyruğa ekledim!", "İyiyim kanka, sen nasılsın?"] });
  await b.yaz("hadi ekle artık şunu ya");
  assert.match(b.metinler(), /bir işlem çalıştırmadım/);
  await b.yaz("naber nasılsın bugün iyi misin");
  assert.equal(b.kayit.tg.filter((m) => m.text).at(-1).text, "İyiyim kanka, sen nasılsın?");
  assert.ok(b.kayit.ai[1].messages.some((m) => m.content === "hadi ekle artık şunu ya"), "önceki mesajı hatırlar");
});

test("büyük İ ile başlayan 'İptal ettim' de uyarılır", async () => {
  const b = kur({ yanitlar: ["İptal ettim."] });
  await b.yaz("hadi vazgeç şundan artık ya");
  assert.match(b.metinler(), /bir işlem çalıştırmadım/);
});

test("uzun cümledeki tek kelime ekran açmaz, pod kapatmaz; kısa söz hızlı çalışır", async () => {
  const b = kur({ pods: [pod], yanitlar: ["Anladım."] });
  await b.yaz("bunların hepsini bitir demiştim sana dün para konusunu konuşurken");
  assert.ok(b.zararsiz());
  assert.equal(b.kayit.ai.length, 1);
  await b.yaz("podu kapat");
  assert.ok(b.kayit.runpod.some((g) => g.islem === "durdur"));
  assert.equal(b.kayit.ai.length, 1);
});

test("model bozuk yanıt verirse sıradaki denenir; hiçbiri yoksa yedek sohbet yanıtlar", async () => {
  const b = kur({ yanitlar: [null, "İkinci model."] });
  await b.yaz("selam naber nasıl gidiyor hayat");
  assert.match(b.metinler(), /İkinci model/);
  assert.notEqual(b.kayit.ai[0].model, b.kayit.ai[1].model);
  const c = kur({ yanitlar: [arac("yap", "bozuk{"), "Toparladım."] });
  await c.yaz("selam naber nasıl gidiyor hayat");
  assert.match(c.metinler(), /Toparladım/);
  const d = kur();
  await d.yaz("selam naber nasıl gidiyor hayat");
  assert.ok(d.kayit.tg.some((m) => m.text) && d.zararsiz());
});

test("başkası yazarsa yapay zekâya bile ulaşmaz", async () => {
  const b = kur({ yanitlar: [yap({ is: "video_ekle", konu: "x" })] });
  await b.yaz("bana bir video ekle hemen", 99);
  assert.equal(b.kayit.ai.length, 0);
  assert.equal(b.kuyruk().length, 0);
});

test("dolu kuyruk ve uzun sohbette bile istek Groq'un 8000 token sınırına sığar", async () => {
  const kuyruk = Array.from({ length: 30 }, (_, i) => is(`abcdef${10 + i}`, { baslik: "Uzun başlık ".repeat(8) }));
  const chat = Array.from({ length: 10 }, (_, i) => ({ role: i % 2 ? "model" : "user", parts: [{ text: "uzun söz ".repeat(200) }] }));
  const gecmis = Array.from({ length: 20 }, (_, i) => ({ id: `kayit${i}`, videoId: VID, durum: "yayinda", baslik: "Uzun başlık ".repeat(8), dk: 20, usd: 0.2, ts: Date.now() }));
  const b = kur({ kv: { uret_kuyruk: kuyruk, "chat:42": chat, uretim_gecmis: gecmis }, yanitlar: ["Tamam."] });
  await b.yaz("çok uzun yazı ".repeat(290));
  const g = b.kayit.ai[0];
  const harf = JSON.stringify(g.tools).length + g.messages.reduce((t, m) => t + m.content.length, 0);
  assert.ok(harf / 2.9 + g.max_completion_tokens <= 7900, `${harf} harf ≈ ${Math.round(harf / 2.9)} + ${g.max_completion_tokens}`);
});

test("sıra ve kalite sonucu doğru anlatılır: senaryodaki söz hata, yapılmayan iş başarı sayılmaz", async () => {
  const ek = { baslik: "Hazine bulunamadı", seslendirmeler: ["Dinozorlar artık yok."] };
  const b = kur({ kv: { uret_kuyruk: [is("a", ek), is("b", ek)] }, yanitlar: [yap({ is: "kuyruk_kalite", id: "b", kalite: "4K60" }, { is: "kuyruk_altyazi", id: "b", deger: "karaoke" }, { is: "kuyruk_tasi", id: "a", deger: "yukari" })] });
  await b.yaz("b'yi 4k karaoke yap, a'yı bir üste al");
  const m = b.metinler();
  assert.match(m, /artık 4K60/);
  assert.match(m, /altyazısı:/);
  assert.match(m, /Zaten en başta/);
  assert.doesNotMatch(m, /bir sıra yukarı alındı/);
  assert.deepEqual(b.kuyruk().map((k) => [k.id, k.cozunurluk]), [["a", "720p60"], ["b", "4K60"]]);
});

const durumdaki = (govde, desen) => govde.messages[0].content.match(desen)?.[1];
const YAZILAN = /yazılmayı bekleyen \(id konu\): (\w+) /;

test("Mert'in kendi cümlesi senaryo yazarına eksiksiz gider ve işte saklanır; birden çok videoda karışmasın diye gitmez", async () => {
  const soz = "ya bi tilki olsun karda, sol kulağı yırtık olsun yaşlı olsun, en sonda yavrusunu bulsun ağlatsın adamı";
  const b = kur({ yanitlar: [yap({ is: "video_ekle", konu: "Karda yaşlı bir tilki yavrusunu arar", sure: 10 })] });
  await b.yaz(soz);
  assert.ok(b.kayit.senaryo[0].includes(soz));
  assert.deepEqual([b.kuyruk()[0].konu, b.kuyruk()[0].istek], ["Karda yaşlı bir tilki yavrusunu arar", soz]);
  const c = kur({ yanitlar: [yap({ is: "video_ekle", konu: "Tilki", sure: 10, istek: "yapay zekânın eki" }, { is: "video_ekle", konu: "Kedi", sure: 10 })] });
  await c.yaz("bir tilki bir de kedi videosu yap");
  assert.ok(!c.kayit.senaryo[0].includes("bir de kedi") && !c.kayit.senaryo[0].includes("yapay zekânın eki"));
});

test("uzun yazı kaybolmaz: yazar özeti değil Mert'in yazdığını okur, sığmayan yerde cümle ortasından başlamaz, düzeltmede en yeni söz kalır", async () => {
  const uzun = Array.from({ length: 60 }, (_, i) => `${i + 1}. ayrıntı dükkânda duruyor.`).join(" ");
  const b = kur({ yanitlar: [yap({ is: "video_ekle", konu: `Saatçi ${"ö".repeat(700)}`, sure: 10 })] });
  b.env.YAZAR = nesneTaklit(SenaryoYazari, b.env);
  await b.yaz(uzun);
  await b.env.YAZAR.calistir();
  assert.ok(uzun.length > 1500 && b.kayit.senaryo[0].includes(uzun), "yazının tamamı senariste gitmeli");
  assert.equal(b.kuyruk()[0].istek, uzun);
  const c = kur({ yanitlar: [yap({ is: "video_ekle", konu: "Saatçi", sure: 10 })] }); // yazar nesnesi yok: 25 saniyelik kısa yol
  await c.yaz(uzun);
  const [, giden] = c.kayit.senaryo[0].match(/hikâyeye girmez\): ([^"]*)"/);
  assert.match(giden, /^\d+\. ayrıntı.* 60\. ayrıntı dükkânda duruyor\.$/);
  const d = kur({ kv: { "asistan_is:x": { is: "video_ekle", konu: "K".repeat(1400), sure: 10, kimlik: "k1", istek: `ESKİSÖZ ${"a".repeat(1400)} YENİSÖZ` } } });
  await d.dokun("/asistan_yap x");
  assert.ok(d.kayit.senaryo[0].includes("YENİSÖZ") && !d.kayit.senaryo[0].includes("KKK"));
});

test("Telegram'ın böldüğü çok uzun yazı tek istek gibi okunur, ayrı ayrı iki video açmaz", async () => {
  const [ilk, son] = ["Dağ köyünde bir saatçi yaşıyor. ".repeat(127), "En sonda dedesine sarılıyor."];
  const b = kur({ yanitlar: [yap({ is: "video_ekle", konu: "Saatçi", sure: 10 }), yap({ is: "video_ekle", konu: "İKİNCİ", sure: 10 })] });
  const bir = b.yaz(ilk);
  await new Promise((r) => setTimeout(r, 300));
  await Promise.all([bir, b.yaz(son)]);
  assert.deepEqual(b.kuyruk().map((k) => k.konu), ["Saatçi"]);
  assert.equal(b.kayit.ai.length, 1);
  assert.match(b.kayit.ai[0].messages.at(-1).content, /^Dağ köyünde[^]*sarılıyor\.$/);
  assert.ok(b.kuyruk()[0].istek.startsWith(ilk.slice(0, 500)));
  // Devamı gelmeyen uzun yazı da yanıtsız kalmaz.
  const c = kur({ yanitlar: [yap({ is: "video_ekle", konu: "Tek", sure: 10 })] });
  await c.yaz(ilk);
  assert.equal(c.kuyruk().length, 1);
});

test("sahneleri tek tek yazdıysa video o kadar sahne olur; süre söylediyse onun dediği geçerlidir", async () => {
  for (const [soz, ek, sure, desen] of [
    ["1. sahne robot çölde yürüyo 2. sahnede çiçek buluyo 3. sahne suyunu veriyo 4. sahne yağmur yağıyo", {}, 20, /Yazdığın 4 sahneye göre 20 sn/],
    ["ilk sahne köyde geçsin ikinci sahnede yağmur yağsın üçüncü sahnede kavuşsunlar", {}, 15, /Yazdığın 3 sahneye göre 15 sn/],
    ["8 sahne olsun köyde geçen bi saatçi hikayesi", {}, 30, /en çok 6 sahne/],
    ["1. sahne robot çölde yürüyo 2. sahnede çiçek buluyo 15 saniye olsun", { sure: 15 }, 15, null],
    ["saatçinin 1. sahnede yaşlı göründüğü bi köy hikayesi yaz", {}, 15, null],
  ]) {
    const b = kur({ senaryo: paket(6), yanitlar: [yap({ is: "video_ekle", konu: "Kedi", ...ek })] });
    await b.yaz(soz);
    assert.deepEqual([b.kuyruk()[0].sure, b.kuyruk()[0].sahneler], [sure, sure / 5], soz);
    if (desen) assert.match(b.metinler(), desen);
    else assert.doesNotMatch(b.metinler(), /Yazdığın/);
  }
});

test("yapay zekâya ulaşılamazsa anlatılan hikâye sohbette kaybolmaz: düğmeyle senaryosu yazılır, soru ve yakınma düğme çıkarmaz", async () => {
  const hikaye = "yaşlı bi balıkçı fırtınada denize açılıyo dalgalar tekneyi deviriyo ama ipi bırakmıyo sonunda kıyıya varıyo";
  const b = kur({ senaryo: paket(3) });
  await b.yaz(hikaye);
  assert.equal(b.kuyruk().length, 0);
  await b.dokun(b.dugmeler().find((x) => x.startsWith("/asistan_yap")));
  assert.equal(b.kuyruk()[0].konu, hikaye);
  assert.ok(b.zararsiz());
  for (const x of ["bugün hava çok soğuktu dışarı çıkmadım evde oturdum bütün gün öyle", "video neden bu kadar uzun sürüyor acaba bot mu bozuldu yoksa pod mu çalışmıyor?"]) {
    const c = kur();
    await c.yaz(x);
    assert.ok(!c.dugmeler().some((y) => y?.startsWith("/asistan_yap")), x);
  }
});

test("Groq'un üç modeli de doluysa Cloudflare'deki yedek model işi anlar; qwen'den dakikalık hakkını aşan yanıt istenmez", async () => {
  const b = kur();
  const istekler = [];
  b.env.AI = { run: async (model, g) => (istekler.push({ model, ...g }), { choices: [{ message: yap({ is: "video_ekle", konu: "Yedek kedi", sure: 10 }) }] }) };
  await b.yaz("bana karda kalan bir kedi videosu yapar mısın");
  assert.deepEqual(b.kuyruk().map((k) => k.konu), ["Yedek kedi"]);
  assert.equal(istekler[0].tools[0].function.name, "yap");
  assert.equal(new Set(b.kayit.ai.map((x) => x.model)).size, 3);
  assert.ok(b.kayit.ai.find((x) => x.model.startsWith("qwen/")).max_completion_tokens < 1000);
});

test("diziyi ve iki yollu bölümü de Mert'in kendi sözleriyle kurar", async () => {
  const soz = "sol kulağı yırtık yaşlı bi robotun dizisini başlat her bölümde birini kurtarsın";
  const b = kur({ senaryo: { ...paket(3), fikir: "Küçük robot sisli ormanda sönen feneri gece bitmeden yakmaya çalışır", ad: "Son Işık", tarz: "pixar" }, yanitlar: [yap({ is: "dizi_baslat", konu: "Robotun dizisi" })] });
  await b.yaz(soz);
  assert.ok(b.kayit.senaryo[0].includes(soz));
});

test("tutulamayan süre sessizce kısaltılmaz", async () => {
  for (const [sure, olan, desen] of [[60, 30, /60 sn yerine 30 sn olacak: tek video en çok 30/], [12, 10, /12 sn yerine 10 sn olacak: süre 5'er/], [25, 25, null], [10, 10, null]]) {
    const b = kur({ senaryo: paket(6), yanitlar: [yap({ is: "video_ekle", konu: "Kedi", sure })] });
    await b.yaz("kedi videosu yap uzun olsun işte");
    assert.equal(b.kuyruk()[0].sure, olan);
    assert.equal(b.kuyruk()[0].sahneler, olan / 5);
    if (desen) assert.match(b.metinler(), desen);
    else assert.doesNotMatch(b.metinler(), /sn yerine/);
  }
});

test("istenen ses, altyazı ve başlık yalnız o videoya uygulanır; geçersizi yok sayılır", async () => {
  const b = kur({ yanitlar: [yap({ is: "video_ekle", konu: "Kedi", sure: 10, ses: "huzun", altyazi: "yok", baslik: "Benim <b>Başlığım</b>" }), yap({ is: "video_ekle", konu: "Köpek", sure: 10, ses: "constructor", altyazi: "toString" })] });
  await b.yaz("kedi videosu kadın sesi altyazısız başlığı benim başlığım");
  await b.yaz("bir de köpek videosu ekle hadi");
  const [k, m] = b.kuyruk();
  assert.deepEqual([k.anlatici, k.altyazi, k.baslik], ["huzun", "yok", "Benim bBaşlığım/b"]);
  assert.deepEqual([m.altyazi, m.baslik], ["oto", paket(2).baslik]);
  assert.ok(!b.store.has("wiz_altyazi"));
});

test("yeni videoların bütün ayarları yazıyla değişir, panelde gizli olan ayar değişmez", async () => {
  const a = (id, deger) => ({ is: "ayar", id, deger });
  const b = kur({ yanitlar: [yap(a("ses", "huzun"), a("sure", "25"), a("kalite", "4K60"), a("bicim", "video"), a("altyazi", "neon")), yap(a("ses_motoru", "trendyol")), yap(a("ses", "olmayan")), "Tamam."] });
  await b.yaz("bundan sonra hep kadın sesi 25 saniye 4k yatay neon olsun");
  await b.yaz("ses motoru da trendyol olsun bundan sonra");
  assert.deepEqual(["anlatici", "sure", "res", "yayin", "altyazi", "tts"].map((k) => b.store.get(`wiz_${k}`)), ["huzun", "25", "4K60", "video", "neon", "trendyol"]);
  await b.yaz("sesi olmayan bir şey yap bakalım");
  assert.equal(b.store.get("wiz_anlatici"), "huzun");
  const ne = JSON.stringify(b.kayit.ai[0].tools);
  for (const [k, t] of Object.entries(VIDEO_AYAR)) if (t.gizli) assert.ok(!ne.includes(`${k}=`), k);
  assert.doesNotMatch(b.metinler(), /⚠️|❌/);
});

test("videoya söylenen ses, ortak ayardaki sesin yerine geçer ve yeniden yazınca korunur", async () => {
  const b = kur({ kv: { wiz_anlatici: "korku" }, yanitlar: [yap({ is: "video_ekle", konu: "Kedi", sure: 10, ses: "masal" }), (g) => yap({ is: "senaryo_degistir", id: durumdaki(g, /\n1\. (\w+) /), metin: "gece olsun" })] });
  await b.yaz("kedi videosu yap masal anlatır gibi kadın sesi");
  assert.equal(b.kuyruk()[0].anlatici, "masal");
  await b.yaz("o kedi videosu gece geçsin ama");
  assert.deepEqual([b.kuyruk()[0].anlatici, b.kuyruk()[0].istek.endsWith("gece olsun")], ["masal", true]);
});

test("kuyruktaki videonun süresi, yönü ve hikâyesi sonradan değişir; yazılamazsa eski hâli kalır", async () => {
  const v = { is: "senaryo_degistir", id: "a1", metin: "sonunda uçsun", sure: 20, bicim: "video", kalite: "4K60" };
  const b = kur({ kv: { uret_kuyruk: [is("a1"), is("a2")] }, senaryo: paket(4), yanitlar: [yap(v)] });
  await b.yaz("yok onu yatay yap 20 saniye olsun sonunda da uçsun");
  const [k, diger] = b.kuyruk();
  assert.deepEqual([k.id, k.sure, k.sahneler, k.sahne_promptlari.length, k.yayin_turu, k.cozunurluk, k.istek], ["a1", 20, 4, 4, "video", "4K60", "sonunda uçsun"]);
  assert.deepEqual(diger, is("a2"));
  assert.match(b.kayit.senaryo[0], /yatay 16:9.*20 saniye, tam 4 sahne/);
  const c = kur({ kv: { uret_kuyruk: [is("a1")] }, senaryo: null, yanitlar: [yap(v)] });
  await c.yaz("yok onu yatay yap 20 saniye olsun sonunda da uçsun");
  assert.deepEqual(c.kuyruk(), [is("a1")]);
  assert.match(c.metinler(), /eski senaryo aynen duruyor/);
  assert.doesNotMatch(c.metinler().split("---").at(-1), /20 sn/, "kart yapılmamış değişikliği göstermez");
});

test("yalnız ses, altyazı veya kalite değişince senaryo yeniden yazılmaz", async () => {
  const b = kur({ kv: { uret_kuyruk: [is("a1")] }, yanitlar: [yap({ is: "senaryo_degistir", id: "a1", ses: "masal", altyazi: "neon", kalite: "1080p60" })] });
  await b.yaz("sesi kadın olsun altyazı neon olsun bide 1080 yap");
  assert.deepEqual(b.kuyruk(), [is("a1", { anlatici: "masal", anlatici_elle: true, altyazi: "neon", cozunurluk: "1080p60" })]);
  assert.equal(b.kayit.senaryo.length, 0);
  assert.match(b.metinler(), /güncellendi: 1080p60, altyazı/);
});

test("senaryo yazılırken gelen düzeltme aynı videoya işlenir, ikinci video açılmaz", async () => {
  let birak;
  const b = kur({
    senaryoBekle: new Promise((r) => (birak = r)),
    yanitlar: [yap({ is: "video_ekle", konu: "Uçan kedi", sure: 10 }), (g) => yap({ is: "senaryo_degistir", id: durumdaki(g, YAZILAN), metin: "kedi siyah olsun", bicim: "video" })],
  });
  const ilk = b.yaz("uçan kedi videosu yap 10 saniye");
  while (!b.kayit.senaryo.length) await new Promise((r) => setTimeout(r, 5));
  await b.yaz("yatay olsun bide kedi siyah olsun");
  birak();
  await ilk;
  assert.equal(b.kuyruk().length, 1);
  const [k] = b.kuyruk();
  assert.deepEqual([k.konu, k.yayin_turu, k.sure], ["Uçan kedi", "video", 10]);
  assert.match(k.istek, /uçan kedi videosu yap 10 saniye\. kedi siyah olsun/);
  assert.match(b.metinler(), /düzelttiğin hâli yazılıyor/);
});

test("ilk hâli kuyruğa girdikten sonra biten düzeltme onun yerini alır", async () => {
  let birak;
  const b = kur({ senaryoBekle: new Promise((r) => (birak = r)), yanitlar: [yap({ is: "video_ekle", konu: "Kedi", sure: 10 })] });
  const ilk = b.yaz("bana bir kedi videosu yap hemen");
  while (!b.kayit.senaryo.length) await new Promise((r) => setTimeout(r, 5));
  const { kimlik } = b.json("asistan_yazilan")[0].v;
  birak();
  await ilk;
  b.store.set("asistan_is:x", JSON.stringify({ is: "video_ekle", konu: "Kedi", sure: 10, bicim: "video", kimlik, surum: 1 }));
  await b.dokun("/asistan_yap x");
  assert.deepEqual(b.kuyruk().map((k) => [k.id, k.yayin_turu]), [[kimlik, "video"]]);
});

test("yazılan videodan vazgeçilebilir, bekleyen video değişir ve silinir", async () => {
  let birak;
  const b = kur({
    senaryoBekle: new Promise((r) => (birak = r)),
    yanitlar: [yap({ is: "video_ekle", konu: "Kedi", sure: 10 }), (g) => yap({ is: "kuyruk_sil", id: durumdaki(g, YAZILAN) })],
  });
  const ilk = b.yaz("bana bir kedi videosu yap hemen");
  while (!b.kayit.senaryo.length) await new Promise((r) => setTimeout(r, 5));
  await b.yaz("yok vazgeçtim ondan onu yapma");
  await b.dokun(b.dugmeler().find((x) => x.startsWith("/asistan_yap")));
  birak();
  await ilk;
  assert.equal(b.kuyruk().length, 0);
  assert.match(b.metinler(), /Vazgeçildi, kuyruğa eklenmedi/);

  const bekleyen = [{ is: "video_ekle", konu: "Köpek", tarz: "", kimlik: "k1" }, { is: "video_ekle", konu: "Kuş", tarz: "", kimlik: "k2" }];
  const c = kur({ kv: { asistan_bekleyen: bekleyen }, yanitlar: [yap({ is: "senaryo_degistir", id: "k1", sure: 20, metin: "gece olsun" }, { is: "kuyruk_sil", id: "k2" })] });
  await c.yaz("köpek olan 20 saniye ve gece olsun, kuşu sil");
  assert.deepEqual(c.json("asistan_bekleyen"), [{ ...bekleyen[0], sure: 20, istek: "gece olsun" }, bekleyen[1]]);
  await c.dokun(c.dugmeler().find((x) => x.startsWith("/asistan_yap")));
  assert.deepEqual(c.json("asistan_bekleyen").map((v) => v.kimlik), ["k1"]);
});

test("art arda gelen kısa mesaj, öncekinin sonucunu görerek okunur", async () => {
  const b = kur({
    yanitlar: [
      () => new Promise((r) => setTimeout(() => r(yap({ is: "video_ekle", konu: "Kedi", sure: 10 })), 300)),
      (g) => (assert.ok(durumdaki(g, YAZILAN) || /Kuyruk \(1 iş/.test(g.messages[0].content)), assert.equal(g.messages.filter((m) => m.content === "yatay olsun ama tamam mı").length, 1), "Tamam."),
    ],
  });
  const ilk = b.yaz("bana bir kedi videosu yap");
  await new Promise((r) => setTimeout(r, 50));
  await b.yaz("yatay olsun ama tamam mı");
  await ilk;
  assert.match(b.metinler(), /Tamam\./);
});

test("biten videonun değişik hâli: hikâye değişmediyse kahraman, yalnız kalite değiştiyse senaryo aynı kalır", async () => {
  const eski = is("g1", { karakter: "A tall robot with one green eye and a dented steel chest plate", hazir_video: "x.mp4" });
  const kv = { uretim_gecmis: [{ id: "g1", videoId: VID, durum: "yayinda", baslik: "V", dk: 20, usd: 0.2, ts: Date.now() }], "is_yedek:g1": eski };
  const b = kur({ kv, yanitlar: [yap({ is: "yeniden_uret", id: VID, bicim: "video" })] });
  await b.yaz("geçen videonun aynısını yatay yap");
  const [k] = b.kuyruk();
  assert.deepEqual([k.konu, k.yayin_turu, k.sure, k.karakter, k.hazir_video], [eski.konu, "video", 10, eski.karakter, undefined]);
  const c = kur({ kv, yanitlar: [yap({ is: "yeniden_uret", id: "g1", kalite: "4K60" })] });
  await c.yaz("geçen videonun aynısını 4k yap");
  assert.deepEqual([c.kuyruk().length, c.kuyruk()[0].cozunurluk, c.kuyruk()[0].sahne_promptlari, c.kayit.senaryo.length], [1, "4K60", ["p"], 0]);
});

test("fotoğraftaki kahraman, hikâyesi ya da tarzı değişen yeni hâlde de aynı kalır; yapay zekâ fotoğraf uyduramaz", async () => {
  const foto = { dosya: "f1", ad: "Pamuk", tanim: "beyaz kedi" };
  const eski = is("g1", { karakter: "A white cat with a black mask and a red collar", foto, tarz: "pixar" });
  const kv = { uretim_gecmis: [{ id: "g1", videoId: VID, durum: "yayinda", baslik: "V", dk: 20, usd: 0.2, ts: Date.now() }], "is_yedek:g1": eski, wiz_konusma: "acik" };
  for (const degisen of [{ metin: "daha komik olsun" }, { tarz: "korku" }, { sure: 30 }]) {
    const b = kur({ kv, senaryo: paket((degisen.sure || 10) / 5), yanitlar: [yap({ is: "yeniden_uret", id: VID, ...degisen, foto: { dosya: "uydurma" } })] });
    await b.yaz("geçen videoyu değiştirip yeniden yap");
    const [k] = b.kuyruk();
    assert.deepEqual([k.karakter, k.foto, k.konusanlar], [eski.karakter, foto, undefined], JSON.stringify(degisen));
  }
  const c = kur({ kv, yanitlar: [yap({ is: "video_ekle", konu: "Karda koşan bir kedi", sure: 10, foto: { dosya: "uydurma" } })] });
  await c.yaz("karda koşan bir kedi videosu yap");
  assert.equal(c.kuyruk()[0].foto, undefined);
});

test("dizi de o mesajda söylenen süre ve yönle yazılır, ortak ayar değişmez", async () => {
  const b = kur({ senaryo: { ...paket(4), fikir: "Küçük robot sisli ormanda sönen feneri gece bitmeden yakmaya çalışır", ad: "Son Işık", tarz: "pixar" }, yanitlar: [yap({ is: "dizi_baslat", konu: "Robotun dizisi", sure: 20, bicim: "video", altyazi: "neon" })] });
  await b.yaz("robotlu bir dizi başlat yatay 20 saniye neon altyazı");
  const [k] = b.kuyruk();
  assert.deepEqual([k.sure, k.yayin_turu, k.altyazi, k.dizi.bolum], [20, "video", "neon", 1]);
  assert.ok(![...b.store.keys()].some((x) => x.startsWith("wiz_")));
});

test("yapay zekâ anlatılan hikâyeye \"video mu istiyorsun\" derse Mert'e sorulmaz, video yazılır; başka soru aynen gider", async () => {
  const fikir = "karlı dağda kaybolan kırmızı montlu küçük bi çocuk ve onu bulan beyaz kurt";
  for (const soru of ["Video mu istiyorsun?", "Bunun için video hazırlayayım mı?", "Bu hikâyeden yeni bir video yapmamı ister misin?"]) {
    const b = kur({ senaryo: paket(3), yanitlar: [soru] });
    await b.yaz(fikir);
    assert.deepEqual(b.kuyruk().map((k) => k.konu), [fikir], soru);
    assert.ok(!b.metinler().includes(soru), soru);
  }
  const kibar = "Kuyrukta iş yok. Yeni bir video yapmamı ister misin?";
  for (const [soru, yazi] of [
    [kibar, "kuyrukta ne var göster bana hemen"], [kibar, "adam gemiyle denize açılıyo fırtına çıkıyo"], ["Yeni bir video yapmamı ister misin?", "bakiyem ne durumda söyle bakalım bana"],
    ["Video mu istiyorsun?", "selam nasılsın bugün keyifler nasıl bakalım"], ["Yeni bir video hazırlayayım mı?", "dünkü video hiç olmamış ya çok karanlık çıkmış"],
    ["Hangi videoyu silmemi istiyorsun?", "şu eski olanı kaldır artık listede görmek istemiyorum"], ["Videoyu yeniden üreteyim mi?", "ya dünkü video çok kötü çıkmış adamın yüzü bozuk"], ["Video mu istiyorsun?", "peki sen bana karlı dağda geçen bi hikaye anlatır mısın?"], ["Video mu istiyorsun?", "kedi falan"],
  ]) {
    const b = kur({ senaryo: paket(3), yanitlar: [soru] });
    await b.yaz(yazi);
    assert.equal(b.kuyruk().length, 0, soru);
    assert.ok(b.metinler().includes(soru), soru);
  }
});

test("yarım kalan araç çağrısında sıradaki model denenir, işi anahtar olarak yazan yanıt da anlaşılır", async () => {
  const b = kur({ senaryo: paket(3), yanitlar: [arac("yap", '{"islemler":[{"video_ekle":{"konu":"Kırmızı montlu ço'), arac("yap", { islemler: [{ video_ekle: { konu: "Kaybolan çocuk ve kurt", bicim: "video" } }] })] });
  await b.yaz("karlı dağda kaybolan kırmızı montlu çocuk ve onu bulan kurt yatay olsun");
  assert.equal(b.kayit.ai.length, 2);
  assert.notEqual(b.kayit.ai[0].model, b.kayit.ai[1].model);
  assert.deepEqual(b.kuyruk().map((k) => [k.konu, k.yayin_turu]), [["Kaybolan çocuk ve kurt", "video"]]);
});

test("kaç sahne istediği sayıdan ya da sıra numarasından anlaşılır, başka sayılar karışmaz", () => {
  for (const [yazi, n] of [
    ["1. sahne çöl 2. sahnede robot 3. sahne su 4. sahne yağmur", 4], ["sahne 1 çöl sahne 2 robot çiçek buluyo sahne 3: yağmur", 3], ["birinci sahnede deniz ikinci sahnede ada", 2],
    ["1 sahnede çöl var 2 sahnede robot", 2], ["dört sahnelik olsun", 4], ["iki sahne yeter", 2], ["8 sahne olsun", 8], ["her sahne 5 saniye olsun, 3 sahne", 3],
    ["her sahne 4K olsun", 0], ["sahne 60 fps olsun", 0], ["son sahne 10 yaşındaki çocuk koşsun", 0], ["sahne 3 kişilik", 0], ["son iki sahne karanlık olsun", 0], ["ilk 2 sahnede yağmur yağsın", 0], ["ikinci sahne karanlık olsun", 0], ["tek sahne", 0], ["", 0],
  ]) assert.equal(yazilanSahne(yazi), n, yazi);
});

test("birkaç mesaja bölünen fikir senariste Mert'in kendi sözleriyle gider; önceki videonun sözleri ve yapay zekânın özeti karışmaz", async () => {
  const video = (konu) => yap({ is: "video_ekle", konu });
  const b = kur({ senaryo: paket(3), yanitlar: [video("Robot"), "Anlat bakalım, dinliyorum.", video("Balıkçı ve onu kurtaran denizkızı")] });
  b.env.YAZAR = nesneTaklit(SenaryoYazari, b.env);
  b.env.ORTAK = nesneTaklit(OrtakDeger, b.env);
  for (const yazi of ["çölde yürüyen paslı robot videosu yap", "aklımda beyaz sakallı bi balıkçı var", "fırtınada denize açılıyo tekne devriliyo ama kurtuluyo"]) {
    await b.yaz(yazi);
    await b.env.YAZAR.calistir();
  }
  const emir = b.kayit.senaryo.filter((x) => x.includes("Bunu iş emrine çevir")).at(-1);
  assert.match(emir, /"""\nfırtınada denize açılıyo[^"]*"""\n\nBundan önce konuşulan[^:]*: "aklımda beyaz sakallı bi balıkçı var"/);
  assert.doesNotMatch(emir, /robot|denizkızı/);
});

test("yapay zekâ düzeltmenin hangi videoya ait olduğunu bilir: en son istenen videonun konusu DURUM'dadır", async () => {
  const b = kur({ kv: { uret_kuyruk: [{ ...is("a2"), konu: "karlı dağda kaybolan çocuk ve beyaz kurt", istek: "çocuk ve kurt", tarih: "2026-12-28 11:20" }, { ...is("a1"), istek: "robot", tarih: "2026-12-28 09:05" }, { ...is("a3"), tarih: "2026-12-28 11:30" }] }, yanitlar: ["Tamam"] });
  await b.yaz("naber");
  assert.match(b.kayit.ai[0].messages[0].content, /en son istediği video, düzeltmeleri bunun içindir: a2 "karlı dağda kaybolan çocuk ve beyaz kurt"/);
  const bos = kur({ kv: { uret_kuyruk: [is("a3")] }, yanitlar: ["Tamam"] });
  await bos.yaz("naber");
  assert.doesNotMatch(bos.kayit.ai[0].messages[0].content, /en son istediği video, düzeltmeleri/);
});
