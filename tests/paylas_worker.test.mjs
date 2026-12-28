// Paylaşım geçidi: podun bıraktığı video, imzalı adres, parça okuma, Telegram'a dosya, yer açma.
import assert from "node:assert/strict";
import { randomBytes } from "node:crypto";
import { test } from "node:test";
import { hazirYazi, paylasAdresi, paylasListe } from "../video/telegram/paylas.js";

const worker = (await import("../video/telegram/cloudflare_worker.js")).default;
const VIDEO = randomBytes(2500);
const bilgi = (ek = {}) => ({
  is: "is1", baslik: "Kaptan <Son> & Fener", aciklama: "Fırtınada tek ışık kaldı.\n\n#deniz #fener", etiketler: ["shorts", "deniz", "fener", "firtina", "hikaye", "gizem", "dram"], ilk_yorum: "Sen ne yapardın?",
  dikey: true, gercekci: true, youtube: "abcdefghijk", en: 1080, boy: 1920, sure: 24.02, boyut: VIDEO.length, parca: 3, parca_boyu: 1000, sha256: "a".repeat(64), kapak: Buffer.from("JPG").toString("base64"), kapak_an: 3.5, tamam: true, ...ek,
});

function kur({ telegram = () => ({ ok: true }) } = {}) {
  const depo = new Map();
  const giden = [];
  const env = {
    RUNPOD_API_KEY: "K", TELEGRAM_BOT_TOKEN: "T", TELEGRAM_USER_ID: "42",
    CHAT_MEMORY: {
      get: async (k, tur) => {
        const v = depo.get(k)?.v;
        if (!v) return null;
        const r = new Response(v);
        return tur === "json" ? r.json() : tur === "stream" ? r.body : tur === "arrayBuffer" ? r.arrayBuffer() : r.text();
      },
      put: async (k, v, o) => void depo.set(k, { v: Buffer.from(await new Response(v).arrayBuffer()), metadata: o?.metadata, ttl: o?.expirationTtl }),
      delete: async (k) => void depo.delete(k),
      list: async ({ prefix, cursor = 0 }) => {
        const hepsi = [...depo].filter(([k]) => k.startsWith(prefix)).map(([name, d]) => ({ name, metadata: d.metadata }));
        return { keys: hepsi.slice(cursor, cursor + 2), list_complete: cursor + 2 >= hepsi.length, cursor: cursor + 2 };
      },
    },
  };
  globalThis.fetch = async (url, init) => {
    const metod = String(url).split("/").pop();
    const istek = new Request(url, init);
    const m = { metod, ...(metod === "sendVideo" ? Object.fromEntries(await istek.formData()) : await istek.json()) };
    giden.push(m);
    return Response.json(telegram(m));
  };
  const iste = (yol, method = "GET", headers = {}, body) => worker.fetch(new Request(new URL(yol, "https://w"), { method, body, headers: { ...headers, ...(body ? { "content-length": String(body.length) } : {}) } }), env, { waitUntil: () => {} });
  const pod = (yol, method, body) => iste(yol, method, { "x-mert-key": "K" }, typeof body === "object" && !Buffer.isBuffer(body) ? JSON.stringify(body) : body);
  const birak = async (id = "is1", ek = {}) => {
    const r = await pod(`/paylas/${id}`, "POST", { boyut: ek.boyut || VIDEO.length, parca: 3 });
    if (r.status !== 200) return r;
    for (let i = 0; i < 3; i++) await pod(`/paylas/${id}/${i}`, "PUT", VIDEO.subarray(i * 1000, i * 1000 + 1000));
    return pod(`/paylas/${id}`, "POST", bilgi({ is: id, ...ek }));
  };
  return { env, depo, giden, iste, pod, birak };
}

test("biten video, dosyası ve kopyalanacak yazısıyla Telegram'a düşer; aynı video ikinci kez gelmez", async () => {
  const a = kur();
  assert.equal((await a.birak()).status, 200);
  assert.equal(a.giden.length, 1);
  const [m] = a.giden;
  assert.equal(m.metod, "sendVideo");
  assert.equal(m.chat_id, "42");
  assert.deepEqual([m.width, m.height, m.duration], ["1080", "1920", "24"]);
  assert.ok(Buffer.from(await m.video.arrayBuffer()).equals(VIDEO), "video bayt bayt aynı");
  assert.match(m.caption, /<code>Kaptan &lt;Son&gt; &amp; Fener\n\nFırtınada tek ışık kaldı\.\n\n#deniz #fener #firtina #hikaye #yapayzeka<\/code>/);
  assert.ok(m.caption.replace(/<[^>]+>/g, "").length <= 1024);
  await a.birak();
  assert.equal(a.giden.length, 1, "yanıtı kaybolan bırakma yeniden gelirse ikinci dosya gitmez");
  assert.ok([...a.depo.values()].every((d) => d.ttl > 0), "kopyalar kendiliğinden silinir");
});

test("Telegram dosyayı almazsa ya da video 50 MB'ı aşarsa indirme bağlantısı gider", async () => {
  for (const [ayar, ek] of [[{ telegram: (m) => ({ ok: m.metod !== "sendVideo" }) }, {}], [{}, { boyut: 60 * 2 ** 20 }]]) {
    const a = kur(ayar);
    await a.birak("is1", ek);
    const m = a.giden.at(-1);
    assert.equal(m.metod, "sendMessage");
    const { url } = m.reply_markup.inline_keyboard[0][0];
    assert.match(url, /^https:\/\/[^/]+\/paylas\/is1\/\d{10}\/[0-9a-f]{64}\/video\.mp4$/);
  }
});

test("imzalı adres videoyu, kapağı ve istenen aralığı verir; bozuk ya da süresi dolmuş adres vermez", async () => {
  const a = kur();
  await a.birak();
  const adres = await paylasAdresi(a.env, "is1");
  const r = await a.iste(adres);
  assert.equal(r.headers.get("content-type"), "video/mp4");
  assert.equal(r.headers.get("content-length"), "2500");
  assert.ok(Buffer.from(await r.arrayBuffer()).equals(VIDEO));
  for (const [aralik, bas, son] of [["bytes=0-9", 0, 9], ["bytes=990-1010", 990, 1010], ["bytes=1000-1999", 1000, 1999], ["bytes=500-", 500, 2499], ["bytes=-7", 2493, 2499], ["bytes=0-99999", 0, 2499]]) {
    const p = await a.iste(adres, "GET", { range: aralik });
    assert.equal(p.status, 206);
    assert.equal(p.headers.get("content-range"), `bytes ${bas}-${son}/2500`);
    assert.ok(Buffer.from(await p.arrayBuffer()).equals(VIDEO.subarray(bas, son + 1)), aralik);
  }
  assert.equal((await a.iste(adres, "GET", { range: "bytes=2500-" })).status, 416);
  const bas = await a.iste(adres, "HEAD");
  assert.deepEqual([bas.status, bas.headers.get("content-length")], [200, "2500"]);
  assert.equal(await (await a.iste(await paylasAdresi(a.env, "is1", "kapak.jpg"))).text(), "JPG");
  assert.equal((await a.iste(await paylasAdresi(a.env, "is1", "video.mp4", -5))).status, 403);
  assert.equal((await a.iste(adres.replace("is1", "is2"))).status, 403);
  assert.equal((await a.iste(adres.replace("video.mp4", "kapak.jpg"))).status, 403);
  assert.equal((await a.iste(adres.replace(/[0-9a-f]\/video/, "x/video"))).status, 403);
  assert.equal((await a.iste(await paylasAdresi(a.env, "yok"))).status, 404);
  assert.equal((await a.iste(adres, "DELETE")).status, 405);
});

test("pod anahtarı olmadan yazılamaz, eksik bilgi ve bozuk adres reddedilir", async () => {
  const a = kur();
  assert.equal((await a.iste("/paylas/is1", "POST", {}, "{}")).status, 401);
  assert.equal((await a.iste("/paylas/is1/0", "PUT", { "x-mert-key": "yanlış".normalize("NFD").replace(/[^a-z]/g, "") }, "abc")).status, 401);
  assert.equal((await a.pod("/paylas/is1", "POST", { boyut: 0, parca: 1 })).status, 400);
  assert.equal((await a.pod("/paylas/is1", "POST", { boyut: 5, parca: 1, tamam: true })).status, 400);
  assert.equal((await a.pod("/paylas/is%2F1", "POST", {})).status, 400);
  assert.equal((await a.pod("/paylas/is1/0/x", "PUT", "a")).status, 400);
  assert.equal((await a.pod("/paylas/is1", "GET")).status, 405);
  assert.equal(a.depo.size, 0);
});

test("yer dolunca önce yarım kalan, sonra en eski kopya silinir; tek başına sığmayan video reddedilir", async (t) => {
  const a = kur();
  let simdi = Date.now();
  t.mock.method(Date, "now", () => (simdi += 1000));
  const duran = () => [...new Set([...a.depo.keys()].map((k) => k.split(":")[1]))];
  // Parçaların gerçek boyu küçük: 60 MB'lık parça gibi sayılsınlar diye kayıttaki boyları büyütülür.
  const buyut = (id) => { for (const [k, d] of a.depo) if (k.startsWith(`paylas:${id}:`) && /:\d+$/.test(k)) d.metadata.boyut = 20 * 2 ** 20; };
  await a.birak("eski");
  buyut("eski");
  await a.birak("orta");
  buyut("orta");
  // Pod ikinci parçadan sonra kapandı: bilgisi yok, parçaları duruyor
  await a.pod("/paylas/yarim", "POST", { boyut: 60 * 2 ** 20, parca: 3 });
  for (const i of [0, 1]) await a.pod(`/paylas/yarim/${i}`, "PUT", "abc");
  buyut("yarim");
  assert.deepEqual(duran(), ["eski", "orta", "yarim"], "üçü birlikte sınırın altında");
  assert.deepEqual((await paylasListe(a.env)).map((k) => k.id), ["orta", "eski"], "yarım kopya paylaşılabilir görünmez");
  await a.pod("/paylas/yeni", "POST", { boyut: 50 * 2 ** 20, parca: 3 });
  assert.deepEqual(duran(), ["eski", "orta"], "yarım kopyanın parçaları da yer tutar ve ilk o silinir");
  await a.pod("/paylas/yeni", "POST", { boyut: 90 * 2 ** 20, parca: 5 });
  assert.deepEqual(duran(), ["orta"], "sonra en eski");
  await a.pod("/paylas/orta", "POST", { boyut: 190 * 2 ** 20, parca: 10 });
  assert.deepEqual(duran(), ["orta"], "yeniden yollanan video kendi eski kopyasına yer açtırmaz");
  assert.equal((await a.birak("dev", { boyut: 300 * 2 ** 20 })).status, 507);
});

test("hazır yazı platform sınırına sığar, etiketler sonda ve en çok beş tane kalır", () => {
  const y = hazirYazi(bilgi({ aciklama: "çok uzun ".repeat(400) }), 500);
  assert.ok(y.length <= 500);
  assert.equal(y.match(/#/g).length, 5);
  assert.ok(y.endsWith("#yapayzeka"));
  assert.equal(hazirYazi({ baslik: "Tek", aciklama: "Tek", etiketler: [] }), "Tek\n\n#yapayzeka");
});
