// "3 konu öner": istek tanınır, konular hazır sahnelerden ya da modelden gelir, numara ya da "ikinciyi yap" o konuyu üretir.
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import { test } from "node:test";
import "./ozelliksiz.mjs";
import { DOGA_ANLARI, karisikKonu } from "../video/telegram/konu.js";
import { konuIstegi, konuSecimi, oneriMi, oneriNotu, tohumlar } from "../video/telegram/konu_oner.js";
import { TEMA_SAHNE, TUR_SAHNE } from "../video/telegram/konu_tohumu.js";
import { kimyasalli, kisitliKonu } from "../video/telegram/mantik.js";
import { hassasMi } from "../video/telegram/trend.js";

const { default: worker } = await import("../video/telegram/cloudflare_worker.js");
const UCAKTA = ["Hostes uçakta çay arabasını bırakır, araba koridorda kendiliğinden öne kayar", "Pilot uçağın camındaki kuşu görür, silecekle ona yol gösterir", "Yaşlı yolcu uçakta valizini açar, içinden uyuyan torunu çıkar", "Uçak pistte çiçek açar, yolcular çiçek tarlasına dönüşür", "Uçaktaki bebek ağlar, bütün yolcular sırayla ona yüzünü buruşturur"];
const SAHNELER = [...Object.values(TUR_SAHNE).flat(), ...TEMA_SAHNE.flatMap(([, l]) => l), ...DOGA_ANLARI];
const buyuk = (t) => t[0].toLocaleUpperCase("tr") + t.slice(1), sahnesi = (yazi) => SAHNELER.filter((t) => yazi.includes(buyuk(t)));

function kur({ konular = [UCAKTA], oylar = null, yanitlar = [], kv = {} } = {}) {
  const store = new Map(Object.entries(kv)), kayit = { tg: [], ai: [], konu: [], sinav: [] };
  const env = { TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42", GROQ_API_KEY: "G", CHAT_MEMORY: {
    get: async (k, o) => { const v = store.get(k) ?? null; return v && (o?.type || o) === "json" ? JSON.parse(v) : v; },
    put: async (k, v) => void store.set(k, v), delete: async (k) => void store.delete(k) } };
  globalThis.fetch = async (url, init = {}) => {
    url = String(url);
    const govde = typeof init.body === "string" ? JSON.parse(init.body) : null, yaz = (m) => Response.json({ choices: [{ message: m }] });
    if (url.includes("api.telegram.org")) return kayit.tg.push({ metod: url.split("/").pop(), ...govde }), Response.json({ ok: true, result: { message_id: 900 } });
    if (!url.includes("groq.com")) return Response.json({});
    const son = govde.messages.at(-1).content;
    if (son.includes("Kanal sahibi senden video konusu istiyor")) {
      kayit.konu.push(son);
      const l = konular.length > 1 ? konular.shift() : konular[0];
      return l ? yaz({ content: JSON.stringify({ fikirler: l.map((fikir) => ({ fikir, tarz: "sinematik" })) }) }) : Response.json({ error: { message: "rate limit" } });
    }
    if (son.includes("Video konusu adayları")) return kayit.sinav.push(son), oylar ? yaz({ content: JSON.stringify({ oylar }) }) : Response.json({ error: { message: "rate limit" } });
    kayit.ai.push(govde);
    const y = yanitlar.shift();
    return y ? yaz(typeof y === "string" ? { content: y } : y) : Response.json({ error: { message: "rate limit" } });
  };
  const gonder = async (u) => {
    let p;
    await worker.fetch(new Request("https://w/", { method: "POST", headers: { "X-Telegram-Bot-Api-Secret-Token": createHmac("sha256", "T").update("mert-engine-webhook-v1").digest("hex") }, body: JSON.stringify(u) }), env, { waitUntil: (x) => (p = x) });
    await p;
  };
  return {
    store, kayit,
    yaz: (text) => gonder({ message: { text, from: { id: 42 }, chat: { id: 42 } } }),
    dokun: (data) => gonder({ callback_query: { id: "1", data, from: { id: 42 }, message: { message_id: 7, chat: { id: 42 } } } }),
    son: () => kayit.tg.filter((m) => m.text).at(-1),
  };
}

test("konu isteği tanınır; eski videonun konusunu soran, deftere yazan ve video isteyen söz karışmaz", () => {
  for (const [soz, adet] of [["hayvanlı 3 kısa video konusu önersene", 3], ["konu öner", 3], ["bana fikir ver", 3], ["iki tane komik konu bul", 2], ["beş konu üret korkulu", 5], ["9 konu öner", 5], ["konu lazım", 3], ["bugün ne çekelim", 3], ["ne yapsak bugün", 3], ["sence ne çeksek", 3], ["aklına konu geliyo mu", 3], ["yarın için fikir ver", 3], ["video için fikir versene", 3], ["fikir at ortaya", 3], ["fikir lazım acil", 3], ["konu önerisi", 3], ["konu önerisi yap", 3], ["video önerisi ver", 3], ["osmanlıda geçen 2 fikir", 2], ["yaz tatili konusu öner", 3], ["10 konu öner", 5], ["konu öner ama robotlu olsun", 3], ["ne konusu yapsak", 3], ["konu öner denizde geçsin", 3], ["fikir ver bana bugün için", 3], ["fikrin var mı", 3], ["yeni bi fikir var mı", 3]])
    assert.equal(konuIstegi(soz)?.adet, adet, soz);
  for (const soz of ["ramazanda ne çekelim", "yılbaşına ne çeksek", "okullar açılınca ne çekelim", "yılbaşı için ne yapsak"]) assert.equal(konuIstegi(soz)?.istek, soz, soz); // model konusu sorulan videoyu hemen kuyruğa yazıyordu
  for (const soz of ["bayramda ne yapalım", "kapağa ne çekelim", "ne yapalım", "ne yapsam kanal büyür", "ne çekeceğimi bilmiyorum", "son videonun konusu ne", "konusunu değiştir", "fikir defterini aç", "fikrimi deftere yaz", "ikinciyi yap", "bu konuyu yap", "adam karısına fikir verir, kadın uçurtma yapar", "konu yaz kedi balık tutuyor", "konu ver ben üreteyim", "başka konu konuşalım", "tatil yeri öner", "kuyruktaki 3 konu", "şu iki fikir", "robotlu olsun", "kedi konusu işleyen video yap", "hediye için fikir ver", "anneme isim öner", "fikir ver diye bağıran adam", "3 işi sil", "bugün gündemde ne var ona göre fikir ver bana", "trendlere bak konu öner", "ses niye kısık geliyo fikrin var mı", "beğenmedim", "daha komik olsun", "konuşma ekle", "yaşlı balıkçı denize açılsın"])
    assert.equal(konuIstegi(soz), null, soz);
  const eski = { istek: "hayvanlı 3 konu öner", konular: ["a", "b", "c"] };
  for (const soz of ["yok bunlar olmaz daha komik olsun", "beğenmedim", "başka", "daha korkunç olsun", "hepsi sıkıcı ya"])
    assert.deepEqual(konuIstegi(soz, eski), { adet: 3, istek: `hayvanlı 3 konu öner. ${soz}`, olmaz: eski.konular }, soz);
  for (const soz of ["robotlu olsun", "kedi olmaz köpek olsun", "değişik bişey yap"]) assert.ok(konuIstegi(soz, eski)?.olmaz.length === 3, soz);
  for (const soz of ["yeni videoyu daha sonra yayınla", "daha önce yaptığımız video neydi", "daha sonra bakarım", "video daha hazır olmadı mı", "bu olmadı sil", "başka konu konuşalım", "yatay olsun", "ikinciyi yap daha uzun olsun", "ikinciyi yap 20 saniye", "2 olsun", "tamam", "bakiyem ne", "sesi daha yüksek olsun", "üçüncüyü çek", "son videonun altyazısı daha büyük olsun"])
    assert.equal(konuIstegi(soz, eski), null, soz);
  assert.ok(oneriMi("💡 KONU ÖNERİLERİ\n\n1) x") && !oneriMi("Konu önerileri hazır") && oneriNotu(null) === "");
});

test("hazır sahneler kısa, yalın ve çekilebilirdir; istek kendi sahnelerini bulur, karşılanmayan söz şart olur", () => {
  for (const t of SAHNELER.filter((x) => !DOGA_ANLARI.includes(x))) assert.ok(t.split(" ").length <= 16 && !karisikKonu(t) && !hassasMi(t) && !kimyasalli(t) && !kisitliKonu(t) && !/[.!?]$/.test(t), t);
  assert.equal(new Set(SAHNELER).size, SAHNELER.length);
  for (const [soz, aranan] of [["denizde geçen 3 konu öner", /deniz|balıkçı|martı|dalgıç|yunus|korsan/], ["kedili konu öner", /kedi/], ["uzayda geçen komik fikir ver", /uzay|astronot/], ["robotlu 3 konu ver", /robot/], ["denizde geçen korkunç bi konu öner", /deniz|balıkçı|dalgıç/], ["hayvanlı 3 konu öner. yok bunlar olmaz daha komik olsun", /^(?!.*(?:bekçi|asker))/]]) {
    const { sart, liste } = tohumlar(soz);
    assert.ok(sart === "" && liste.length >= 3 && liste.every((t) => aranan.test(t)), `${soz}: ${sart} ${liste.filter((t) => !aranan.test(t))}`);
  }
  for (const [soz, kalan] of [["at yarışı konusu öner", "at yarışı"], ["buzdolabı konusu öner", "buzdolabı"], ["kedi ve köpekli konu öner", "kedi ve köpekli"], ["penguenli konu öner", "penguenli"], ["uçakta geçen 3 konu öner", "uçakta geçen"], ["düğünde geçen konu öner", "düğünde geçen"]]) {
    const { sart, liste, ornek } = tohumlar(soz);
    assert.ok(sart === kalan && ornek.length === 3 && liste.every((t) => /penguen|uçak|düğün/.test(t)) && (liste.length || !/penguen|düğün/.test(soz)) && !liste.some((t) => t.includes("yürüdüğünü")), soz);
  }
  // "Kedisiz" kediyi çıkarır, "kedi olmaz köpek olsun" yalnız köpek ister; bir konunun sahnesi benzer adlı başka konuya verilmez.
  for (const [soz, olmaz] of [["kedisiz konu öner", /kedi/], ["robotsuz bir konu bul", /robot/], ["savaşsız tarih konusu öner", /savaş|nöbetçi|okçu|şövalye/], ["kedili konu öner. kedi olmaz köpek olsun", /kedi/], ["osmanlıda geçen 2 fikir", /şövalye|Viking|okçu/], ["futbol konulu fikir ver", /boksör|halterci/], ["hayvansız konu öner", /kedi|köpek|martı|horoz/], ["insansız konu öner", /adam|çocuk|kız|oduncu|değirmenci/], ["korkunç olmasın konu öner", /ışığın yürüdüğünü|boş salıncağa/], ["konu öner ama robotlu olsun", /^(?!.*robot)/], ["3 konu öner. kedi olmaz köpek olsun", /^(?!.*köpe)/]]) {
    const { sart, liste } = tohumlar(soz);
    assert.ok(sart === "" && liste.length >= 3 && !liste.some((t) => olmaz.test(t)), `${soz}: ${sart} ${liste.filter((t) => olmaz.test(t))}`);
  }
  for (const soz of ["çocuklara uygun konu öner", "ne konusu yapsak", "yaz tatili konusu öner"]) assert.ok(tohumlar(soz).sart === "" && tohumlar(soz).liste.length >= 5, soz);
  for (const soz of ["konu önerir misin", "bana konu verir misin", "3 konu bulur musun", "konu önerebilir misin", "fikir verebilir misin", "konu bulabilir misin", "konu yazar mısın", "3 tane konu yazar mısın", "şöyle güzel bi video konusu bul bana", "konu üretir misin"]) assert.ok(konuIstegi(soz) && tohumlar(soz).sart === "" && tohumlar(soz).liste.length > 100, soz);
  for (const soz of ["3 konu öner", "kardeşim konu öner", "bana konu at", "video önerisi ver", "fikir lazım acil", "bana güzel bir konu bul", "başka konu", "komik konu bul", "korkunç 2 konu ver", "duygusal bi fikir ver"]) assert.ok(tohumlar(soz).sart === "" && tohumlar(soz).liste.length >= 12, soz);
});

test("konular hazır sahnelerden numaralı gelir, yapay zekâ beklenmez; beğenilmeyince hepsi değişir", async () => {
  const b = kur();
  await b.yaz("hayvanlı 3 konu öner");
  const ilk = b.son(), ilkler = sahnesi(ilk.text);
  assert.equal(ilkler.length, 3, ilk.text);
  assert.match(ilk.text, /^💡 KONU ÖNERİLERİ\n\n1\) [^]*\n\n2\) [^]*\n\n3\) /);
  const tuslar = ilk.reply_markup.inline_keyboard;
  assert.deepEqual(tuslar[0].map((d) => d.text), ["1", "2", "3"]);
  assert.match(tuslar[0][1].callback_data, /^\/uret_sec \w+\.1$/);
  const wiz = JSON.parse([...b.store].find(([k]) => k.startsWith("wiz:"))[1]);
  assert.ok(wiz.length === 3 && wiz.every((x, i) => ilk.text.includes(`${i + 1}) ${x.fikir}`)));
  await b.yaz("yok bunlar olmaz daha komik olsun");
  const ikinciler = sahnesi(b.son().text);
  assert.ok(ikinciler.length === 3 && !ikinciler.some((t) => ilkler.includes(t)), b.son().text);
  await b.dokun("/konu_oner");
  const ucuncu = sahnesi(b.son().text);
  assert.ok(ucuncu.length === 3 && !ucuncu.some((t) => [...ilkler, ...ikinciler].includes(t)), b.son().text);
  assert.deepEqual([b.kayit.ai.length, b.kayit.konu.length], [0, 0]);
});

test("hazır sahnesi olmayan istek modele yazdırılır, başka model sınar, geçemeyen gösterilmez; \"ikinciyi yap ama karlı olsun\" tam cümleyle modele gider", async () => {
  const gecer = { olur: "evet", gorulur: "evet", istek: "evet" };
  const b = kur({ oylar: [gecer, { ...gecer, istek: "hayır" }, gecer, { ...gecer, olur: "hayır" }, gecer], yanitlar: ["Tamam."] });
  await b.yaz("uçakta geçen 3 konu öner");
  assert.ok(b.kayit.konu[0].includes('İstekteki "uçakta geçen" sözünü') && b.kayit.sinav[0].includes(UCAKTA[3]));
  assert.ok([UCAKTA[0], UCAKTA[2], UCAKTA[4]].every((k, i) => b.son().text.includes(`${i + 1}) ${k}`)) && !b.son().text.includes(UCAKTA[3]), b.son().text);
  await b.yaz("ikinciyi yap ama karlı olsun");
  assert.equal(b.kayit.konu.length, 1);
  assert.ok(JSON.stringify(b.kayit.ai[0].messages).includes(`2) ${UCAKTA[2]}`));
  const sessiz = kur({ konular: [null] });
  await sessiz.yaz("uçakta geçen 3 konu öner");
  assert.match(sessiz.son().text, /iyi bir konu çıkaramadım/);
  assert.equal(sessiz.son().reply_markup.inline_keyboard[0][0].callback_data, "/uret_rastgele");
});

test("listeden seçim sözden okunur: numarası, sırası, \"sen seç\", \"hepsini yap\"; başka istek taşıyan söz seçim sayılmaz", () => {
  const liste = { konular: ["A", "B", "C"], tarzlar: ["", "komik", ""] }, sec = (s) => { const r = konuSecimi(s, liste); return r && (r.yanit ? "yok" : r.isler.map((x) => `${x.is === "video_ekle" ? "" : x.is}${x.konu}${x.tarz || ""}${x.sure || ""}`).join()); };
  const SECIM = {
    A: ["1", "ilkini yap", "birinci güzelmiş", "tamam 1 olsun", "sen seç", "en iyisini sen seç", "farketmez", "sen karar ver", "kafana göre yap", "hangisi iyiyse onu yap"], Bkomik: ["2", "2.", "2yi yap", "2'yi yap", "ikincisi güzel", "2 numara olsun", "2 nolu olan", "hadi ikinciyi yapalım"],
    Bkomik20: ["ikinciyi yap 20 saniye"], C: ["3", "üçüncü konuyu yap", "sonuncu olsun", "sonuncusunu çek"], "A,Bkomik,C": ["hepsini yap", "üçünü de yap"], yok: ["5", "7", "beşinci"],
  };
  for (const [ne, l] of Object.entries(SECIM)) for (const s of l) assert.equal(sec(s), ne, s);
  for (const s of ["iki video yap", "2 konu daha ver", "3 tane daha", "ikinciyi yap ama kedi olsun", "ilk videoyu sil", "son videoyu gizle", "son video kaç izlendi", "2 dakika", "bi tane yap", "güzel", "bunu yap", "2 olmaz", "ikinci sahne", "1 dolar kaç lira", "en iyisi hangisi", "son video"]) assert.equal(sec(s), null, s);
  assert.equal(konuSecimi("2", null), null);
});

test("\"ikincisi güzel\" sohbet modeline sorulmadan o konunun senaryosunu yazdırır", async () => {
  const b = kur();
  await b.yaz("3 komik konu öner");
  const [, ikinci] = b.son().text.match(/^2\) (.{20})/m);
  await b.yaz("ikincisi güzel");
  assert.equal(b.kayit.ai.filter((x) => x.tools).length, 0, "sohbet modeline sorulmaz");
  assert.match(b.kayit.tg.map((m) => m.text || "").join("\n"), new RegExp(`Yeni video: .${ikinci}`));
});

test("sayısı ve saatleri belli, konusu yazılmamış videolar için konu sorulmaz: üçü de kendi saatiyle hazırlanır", async () => {
  const b = kur();
  await b.yaz("yarın 3 video çıksın sabah öğlen akşam");
  assert.equal(b.kayit.ai.filter((x) => x.tools).length, 0, "sohbet modeline sorulmaz");
  const yazi = b.kayit.tg.map((m) => m.text || "").join("\n");
  assert.equal(yazi.match(/konusuna ben karar veriyorum/g)?.length, 3, yazi);
  for (const saat of ["09:00", "12:00", "20:00"]) assert.ok(yazi.includes(saat), `${saat}: ${yazi}`);
  // Kuyrukta saati yazılmamış video varken söz onlar için olabilir, kararı asistan verir.
  const dolu = kur({ kv: { uret_kuyruk: JSON.stringify([{ id: "k1", baslik: "Saatsiz video", sahne_promptlari: ["a"], seslendirmeler: ["b"] }]) }, yanitlar: ["Kuyruktaki videoyu mu diyorsun?"] });
  await dolu.yaz("yarın 2 video çıksın sabah akşam");
  assert.ok(dolu.kayit.ai.some((x) => x.tools));
});
