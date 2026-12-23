// Asistan testleri: gerçek Worker girişi, sahte Telegram/RunPod/YouTube; yapay zekânın yanıtı testte yazılır.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import { asistanZamanlayici } from "../video/telegram/asistan.js";

const worker = (await import("../video/telegram/cloudflare_worker.js")).default;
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
const DEGISTIREN = /podFindAndDeploy|podStop|podResume|podTerminate/;

/** yanitlar: asistanın sırayla vereceği yanıtlar; null = model çöktü. */
function kur({ kv = {}, pods = [], yanitlar = [], senaryo = paket(2), acik = false, kvSiniri = false } = {}) {
  const store = new Map(Object.entries(kv).map(([k, v]) => [k, typeof v === "string" ? v : JSON.stringify(v)]));
  const kayit = { tg: [], gql: [], ai: [], yt: [] };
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
    if (url.includes("runpod.io")) {
      kayit.gql.push(govde.query);
      if (govde.query.includes("podStop")) return j({ data: { podStop: { id: "x", desiredStatus: "EXITED" } } });
      if (govde.query.includes("podFindAndDeploy")) return j({ data: { podFindAndDeployOnDemand: { id: "yeni1", name: "mert-engine-a40-auto" } } });
      return j({ data: { myself: { clientBalance: 10, currentSpendPerHr: 0, pods } } });
    }
    if (url.includes("groq.com")) {
      if (govde.messages[0].content.startsWith("Sen Mert'in Telegram botundaki")) {
        kayit.ai.push(govde);
        const y = yanitlar.shift();
        return y ? j({ choices: [{ message: typeof y === "string" ? { content: y } : y }] }) : j({ error: { message: "rate limit" } });
      }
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
    zararsiz: () => !kayit.gql.some((q) => DEGISTIREN.test(q)) && !kayit.yt.some((y) => y.metod !== "GET"),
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
    [{ is: "uretimi_baslat" }, "/uret_baslat"], [{ is: "seri_uretim", deger: "3" }, "/otofabrika ac 3"], [{ is: "kuyruk_sil", id: "a1" }, "/uret_sil a1"],
    [{ is: "kuyruk_temizle" }, "/uret_temizle evet"], [{ is: "pod_kapat" }, "/kapat canli9"], [{ is: "hepsini_kapat" }, "/hepsinikapat"],
    [{ is: "yayinla", id: VID }, `/yayinla ${VID}`], [{ is: "zamanla", id: VID, deger: `${yarin} 18:00` }, `/zamanla ${VID} ${Date.parse(`${yarin}T15:00:00Z`) / 1000}`],
    [{ is: "gizle", id: VID }, `/yt_gizle ${VID} evet`], [{ is: "ceviri", id: VID }, `/ceviri ${VID}`], [{ is: "yukle_tekrar", id: "g1" }, "/yukle_tekrar g1"],
    [{ is: "ayar", id: "yayin_modu", deger: "auto" }, "/yayin_mod auto"], [{ is: "yt_duzenle", id: VID, alan: "baslik", metin: "Yeni" }, /^\/asistan_yap /],
  ]) {
    const b = kur({ pods: [pod], kv: { uret_kuyruk: [is("a1"), is("a2")], uretim_gecmis: gecmis }, yanitlar: [yap(v)] });
    await b.yaz("şunu bi hallediversene kanka artık");
    assert.ok(b.zararsiz(), v.is);
    assert.equal(b.kuyruk().length, 2, v.is);
    assert.ok(!b.store.has("yt_upload_mode") && !b.store.has("otofabrika_mode") && !b.store.has("yayin_plani"), v.is);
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
    isEkle: async (e, konu, tarz, ayar) => { yazilan.push([konu, ayar.sahne]); return { is: { ...is("x"), konu }, sira: 1 }; },
  });
  const yazilan = [];
  await asistanZamanlayici({ env, chatId: "42", a }, async () => {});
  assert.deepEqual(yazilan, [["İki", 2], ["Üç", 2]]);
  assert.equal(b.json("asistan_bekleyen").length, 1);
  await asistanZamanlayici({ env, chatId: "42", a }, async () => {});
  assert.ok(!b.store.has("asistan_bekleyen"));
  assert.ok(b.zararsiz());
});

test("senaryo yazılamazsa kuyruğa girmez, Tekrar Dene aynı isteği sürdürür", async () => {
  const b = kur({ senaryo: null, yanitlar: [yap({ is: "video_ekle", konu: "Kayıp kedi", sure: 20, kalite: "4K60" })] });
  await b.yaz("kayıp kedi videosu ekle 20 saniye 4k");
  assert.equal(b.kuyruk().length, 0);
  assert.match(b.metinler(), /EKLENMEDİ/);
  const k = b.dugmeler().find((d) => d.startsWith("/asistan_yap")).split(" ")[1];
  assert.deepEqual(b.json(`asistan_is:${k}`), { is: "video_ekle", konu: "Kayıp kedi", tarz: "", sure: 20, kalite: "4K60" });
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
  assert.ok(b.kayit.gql.some((q) => q.includes("podStop")));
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
