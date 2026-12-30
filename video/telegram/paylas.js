/**
 * Paylaşım geçidi (/paylas): biten videonun kopyası pod kapanmadan buraya bırakılır. Video dosyası hazır yazısıyla Telegram'a düşer,
 * öteki platformlar da videoyu buradan, imzalı ve süreli adresten çeker. Pod kapalıyken de paylaşılabilsin diye kopya bir ay durur.
 *
 * KV: paylas:<iş>:<no> video parçaları, paylas:<iş>:kapak kapak resmi, paylas:<iş>:meta bilgiler (podun yolladığı alanlar + ts).
 */
import { sessizMi } from "./sessiz.js";
import { podMu } from "./anahtar.js";
import { e, kisa } from "./panel.js";
import { SITE_ADRESI } from "./site.js";
import { baytlar, dayanikliKv } from "./kv.js";
import { bekleyenVideolar, videoGeldi } from "./sosyal_yayin.js";
import { SURUMLER } from "./sosyal_platform.js";

const ON_EK = "paylas:";
const PARCA_SINIRI = 24 * 1024 * 1024; // KV tek değerde en çok 25 MiB
const TOPLAM_SINIRI = 200 * 1024 * 1024; // KV'nin 1 GB'ını video arşivi (700 MiB) ve botun bütün kayıtlarıyla paylaşır: dolarsa bot hiçbir şey yazamaz
export const SAKLA_SN = 30 * 86400;
const ADRES_SN = 86400;
export const TELEGRAM_SINIRI = 49 * 1024 * 1024; // bot en çok 50 MB dosya yollayabilir
const DOSYALAR = { "video.mp4": "video/mp4", "kapak.jpg": "image/jpeg" };

const yanit = (veri, status = 200) => Response.json(veri, { status });
const anahtar = (id, ek) => `${ON_EK}${id}:${ek}`;

async function imza(env, metin) {
  const enc = new TextEncoder();
  const k = await crypto.subtle.importKey("raw", enc.encode(env.TELEGRAM_BOT_TOKEN), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return [...new Uint8Array(await crypto.subtle.sign("HMAC", k, enc.encode(`mert-paylas:${metin}`)))].map((b) => b.toString(16).padStart(2, "0")).join("");
}

/** Dosyanın herkese açık ama tahmin edilemeyen, süresi dolan adresi. */
export async function paylasAdresi(env, id, dosya = "video.mp4", sure = ADRES_SN) {
  const son = Math.floor(Date.now() / 1000) + sure;
  return `${new URL(SITE_ADRESI).origin}/paylas/${id}/${son}/${await imza(env, `${id}/${son}/${dosya}`)}/${dosya}`;
}

export const paylasMeta = (env, id) => env.CHAT_MEMORY.get(anahtar(id, "meta"), "json").catch(() => null);

/** Bilgi sonradan değişse de ömrü uzamaz: video parçalarından uzun yaşarsa dosyası silinmiş video paylaşılabilir görünürdü. */
const omru = (ts) => Math.max(60, SAKLA_SN - Math.max(0, Math.floor((Date.now() - ts) / 1000)));
export const metaYaz = (env, id, meta) => env.CHAT_MEMORY.put(anahtar(id, "meta"), JSON.stringify(meta), { expirationTtl: omru(meta.ts), metadata: { ts: meta.ts } });

/** Kapak resmi (base64); ts: videonun geldiği an. */
export async function kapakYaz(env, id, kapak, ts) {
  const jpg = baytlar(kapak);
  await env.CHAT_MEMORY.put(anahtar(id, "kapak"), jpg, { expirationTtl: omru(ts), metadata: { boyut: jpg.length } });
}

async function anahtarlar(env, onEk) {
  const hepsi = [];
  for (let cursor; ;) {
    const s = await env.CHAT_MEMORY.list({ prefix: onEk, cursor });
    hepsi.push(...s.keys);
    if (s.list_complete) return hepsi;
    cursor = s.cursor;
  }
}

/** Bütün kopyalar, yenisi önce: [{ id, boyut, ts, tamam }]. tamam=false: pod yükleme ortasında kapanmış, parçaları yer tutuyor. */
async function kopyalar(env) {
  const hepsi = {};
  for (const { name, metadata = {} } of await anahtarlar(env, ON_EK)) {
    const [, id, ek] = name.match(/^paylas:([^:]+):(.+)$/);
    const k = (hepsi[id] ||= { id, boyut: 0, ts: 0, tamam: false });
    k.boyut += metadata.boyut || 0;
    if (ek === "meta") Object.assign(k, { ts: metadata.ts, tamam: true });
    else if (!k.tamam) k.ts = Math.max(k.ts, metadata.ts || 0);
  }
  return Object.values(hepsi).sort((x, y) => y.ts - x.ts);
}

/** Paylaşılabilir videolar, yenisi önce. */
export const paylasListe = async (env) => (await kopyalar(env)).filter((k) => k.tamam);

export async function paylasSil(env, id) {
  for (const k of await anahtarlar(env, `${ON_EK}${id}:`)) await env.CHAT_MEMORY.delete(k.name);
}

/** Yeni video sığana kadar önce yarım kalmış, sonra en eski kopyalar silinir; `duran`: paylaşılmayı bekleyenler, onlara dokunulmaz. */
async function yerAc(env, id, boyut, duran) {
  const digerleri = (await kopyalar(env)).filter((k) => k.id !== id);
  const silinecek = [...digerleri.filter((k) => k.tamam && !duran.has(k.id)), ...digerleri.filter((k) => !k.tamam)];
  let toplam = digerleri.reduce((t, k) => t + k.boyut, boyut);
  while (toplam > TOPLAM_SINIRI) {
    const eski = silinecek.pop();
    if (!eski) return false;
    await paylasSil(env, eski.id);
    toplam -= eski.boyut;
  }
  return true;
}

/** Tek parçalık videoyu (Mert'in bota attığı) kopyaların arasına koyar. Yer yoksa false. */
export async function kopyaAl(o, id, bayt, meta) {
  const boyut = bayt.byteLength;
  if (!(await yerAc(o.env, id, boyut, await bekleyenVideolar(o)))) return false;
  await o.env.CHAT_MEMORY.put(anahtar(id, 0), bayt, { expirationTtl: SAKLA_SN, metadata: { boyut, ts: Date.now() } });
  await metaYaz(o.env, id, { ...meta, boyut, parca: 1, parca_boyu: PARCA_SINIRI, ts: Date.now() });
  return true;
}

// Uzunluğu baştan bilinen akış: alıcılar dosya boyunu görmeden indirmeyi reddedebilir. Node'da (testler) yoktur.
const akisKur = (uzunluk) => (globalThis.FixedLengthStream ? new FixedLengthStream(uzunluk) : new TransformStream());

/** Videonun [bas, son] baytlarını akışa yazar. Tam parçalar belleğe alınmadan geçer. */
async function parcalariYaz(env, id, meta, yazilan, bas, son) {
  for (let no = Math.floor(bas / meta.parca_boyu); no * meta.parca_boyu <= son; no++) {
    const ilk = no * meta.parca_boyu;
    const parca = await env.CHAT_MEMORY.get(anahtar(id, no), "stream");
    if (!parca) throw new Error(`video parçası yok: ${id} ${no}`);
    if (bas <= ilk && son >= Math.min(ilk + meta.parca_boyu, meta.boyut) - 1) await parca.pipeTo(yazilan, { preventClose: true });
    else {
      const bayt = new Uint8Array(await new Response(parca).arrayBuffer());
      const w = yazilan.getWriter();
      await w.write(bayt.subarray(Math.max(0, bas - ilk), son - ilk + 1));
      w.releaseLock();
    }
  }
}

/** Videonun [bas, son] baytları; okuyan aldıkça KV'den gelir. */
export function videoAkisi(env, id, meta, bas, son, ctx) {
  const { readable, writable } = akisKur(son - bas + 1);
  const yazma = parcalariYaz(env, id, meta, writable, bas, son).then(() => writable.close()).catch((h) => writable.abort(h).catch(() => {}));
  ctx?.waitUntil?.(yazma);
  return readable;
}

export const kapakResmi = (env, id) => env.CHAT_MEMORY.get(anahtar(id, "kapak"), "arrayBuffer");

function aralik(istek, boyut) {
  const [, a, b] = (istek.headers.get("range") || "").match(/^bytes=(\d*)-(\d*)$/) || [];
  if (!a && !b) return null;
  const bas = a ? Number(a) : Math.max(0, boyut - Number(b));
  return { bas, son: a && b ? Math.min(Number(b), boyut - 1) : boyut - 1 };
}

async function dosyaVer(istek, env, ctx, id, dosya) {
  const basliklar = { "Content-Type": DOSYALAR[dosya], "Cache-Control": "private, no-store" };
  const govdesiz = istek.method === "HEAD";
  if (dosya === "kapak.jpg") {
    const jpg = await kapakResmi(env, id);
    return jpg ? new Response(govdesiz ? null : jpg, { headers: { ...basliklar, "Content-Length": String(jpg.byteLength) } }) : new Response("yok", { status: 404 });
  }
  const meta = await paylasMeta(env, id);
  if (!meta) return new Response("yok", { status: 404 });
  const a = aralik(istek, meta.boyut);
  if (a && (a.bas > a.son || a.bas >= meta.boyut)) return new Response(null, { status: 416, headers: { "Content-Range": `bytes */${meta.boyut}` } });
  const { bas, son } = a || { bas: 0, son: meta.boyut - 1 };
  const cevap = {
    status: a ? 206 : 200,
    headers: { ...basliklar, "Accept-Ranges": "bytes", "Content-Length": String(son - bas + 1), ...(a ? { "Content-Range": `bytes ${bas}-${son}/${meta.boyut}` } : {}) },
  };
  if (govdesiz) return new Response(null, cevap);
  return new Response(videoAkisi(env, id, meta, bas, son, ctx), cevap);
}

const ETIKET_SINIRI = 5; // TikTok daha fazlasını kabul etmez, Instagram da artık en çok beşini önerir

const kes = (metin, n) => (metin.length > n ? `${metin.slice(0, n - 1).replace(/[\uD800-\uDBFF]$/, "").trimEnd()}…` : metin); // satırlar korunur, emoji bölünmez

/** Videonun yapay zekâ ile üretildiği söylenir mi? Botun videolarında hep, Mert'in kendi attığında o isterse. */
export const yapayMi = (meta) => meta.yapay !== false;

/** Platforma yapıştırılacak yazı: başlık, açıklama, en çok beş etiket. */
export function hazirYazi(meta, sinir = 2200) {
  const beyan = yapayMi(meta) ? [SURUMLER[meta.dil]?.etiket || "yapayzeka"] : [];
  const etiketler = [...new Set(meta.etiketler || [])].filter((x) => x && !["shorts", ...beyan].includes(x.toLowerCase()));
  const son = [...etiketler.slice(0, ETIKET_SINIRI - beyan.length), ...beyan].map((x) => `#${x}`).join(" ");
  const aciklama = String(meta.aciklama || "").replace(/#[\p{L}\p{N}_]+/gu, "").replace(/[ \t]+$/gm, "").trim();
  const bas = meta.baslik + (aciklama && aciklama !== meta.baslik ? `\n\n${aciklama}` : "");
  return `${kes(bas, sinir - son.length - 2)}\n\n${son}`.trim();
}

/** Video dosyasını Telegram'a yükler; dosya belleğe alınmadan parça parça geçer. Yanıta eklenen tam: dosyanın sonu da yollandı. */
export async function telegramaYukle(env, id, meta, alanlar) {
  const enc = new TextEncoder();
  const sinir = `mert${crypto.randomUUID()}`;
  const bas = enc.encode(
    Object.entries({ ...alanlar, ...(sessizMi() && { disable_notification: true }) }).map(([k, v]) => `--${sinir}\r\nContent-Disposition: form-data; name="${k}"\r\n\r\n${v}\r\n`).join("") +
      `--${sinir}\r\nContent-Disposition: form-data; name="video"; filename="${id}.mp4"\r\nContent-Type: video/mp4\r\n\r\n`
  );
  const son = enc.encode(`\r\n--${sinir}--\r\n`);
  const { readable, writable } = akisKur(bas.length + meta.boyut + son.length);
  const yaz = async (bayt) => {
    const w = writable.getWriter();
    await w.write(bayt);
    w.releaseLock();
  };
  let tam = false;
  (async () => {
    await yaz(bas);
    await parcalariYaz(env, id, meta, writable, 0, meta.boyut - 1);
    await yaz(son);
    await writable.close();
    tam = true;
  })().catch((h) => writable.abort(h).catch(() => {}));
  const r = await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendVideo`, {
    method: "POST",
    headers: { "Content-Type": `multipart/form-data; boundary=${sinir}` },
    body: readable,
    duplex: "half", // Node ister, Cloudflare yok sayar
    signal: AbortSignal.timeout(150000),
  }).catch(() => null);
  const sonuc = { ...(await r?.json().catch(() => ({}))), tam };
  if (!tam) await readable.cancel().catch(() => {}); // Telegram dosyanın sonunu beklemeden geri çevirdi ya da bağlantı koptu: yazan uç beklenmez
  return sonuc;
}

/** Biten video dosyası, TikTok ve Instagram'a yapıştırılacak yazısıyla. Yollanamazsa indirme bağlantısı gider. */
export async function dosyayiYolla(o, id, meta) {
  const yazi = (uzunluk) => [
    `📥 <b>${e(kisa(meta.baslik, 90))}</b>`,
    "Videonun dosyası. Yazı aşağıda, dokununca kopyalanır.",
    "",
    `<code>${e(hazirYazi(meta, uzunluk))}</code>`,
    ...(yapayMi(meta) ? ["", "Elle paylaşırken platformun <b>yapay zekâ ile üretildi</b> seçeneğini aç."] : []),
  ].join("\n");
  if (meta.boyut <= TELEGRAM_SINIRI) {
    // Telegram video altına en çok 1024 harf alır
    const alanlar = { chat_id: o.chatId, caption: yazi(700), parse_mode: "HTML", width: meta.en, height: meta.boy, duration: Math.round(meta.sure), supports_streaming: true };
    if ((await telegramaYukle(o.env, id, meta, alanlar)).ok) return true;
  }
  const r = await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", {
    chat_id: o.chatId,
    text: yazi(2200),
    parse_mode: "HTML",
    reply_markup: { inline_keyboard: [[{ text: "📥 Videoyu İndir (7 gün geçerli)", url: await paylasAdresi(o.env, id, "video.mp4", 7 * 86400) }]] },
  });
  return Boolean(r?.ok);
}

/** Bağlı hesap varsa oraya yüklenir, yoksa Mert elle paylaşsın diye dosyası Telegram'a gider. Öteki dildeki sürümün hesabı arada kapandıysa bir şey gelmez. */
async function geldi(o, id, meta) {
  if (!(await videoGeldi(o, id, meta)) && !meta.dil) await dosyayiYolla(o, id, meta);
}

/** Podun bıraktığı parçalar: önce yer ayrılır, sonra parçalar, en son bütün bilgiyle "tamam". */
async function podYazar(istek, env, ctx, panelOrtami, id, no) {
  if (istek.method === "PUT" && /^\d{1,2}$/.test(no || "")) {
    const uzunluk = Number(istek.headers.get("content-length"));
    if (!(uzunluk > 0 && uzunluk <= PARCA_SINIRI)) return yanit({ ok: false, error: "parça boyu" }, 413);
    await env.CHAT_MEMORY.put(anahtar(id, no), istek.body, { expirationTtl: SAKLA_SN, metadata: { boyut: uzunluk, ts: Date.now() } });
    return yanit({ ok: true });
  }
  if (istek.method !== "POST" || no) return yanit({ ok: false, error: "method_not_allowed" }, 405);
  const v = await istek.json().catch(() => null);
  if (!(v?.boyut > 0) || !(v.parca > 0)) return yanit({ ok: false, error: "bilgi eksik" }, 400);
  const o = panelOrtami(dayanikliKv(env), env.TELEGRAM_USER_ID);
  if (!v.tamam) {
    if (await yerAc(env, id, v.boyut, (await bekleyenVideolar(o)).add(v.asil))) return yanit({ ok: true }); // öteki dildeki sürüm Türkçesini silmez
    await o.a.tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", {
      chat_id: env.TELEGRAM_USER_ID,
      text: "📦 Paylaşım alanı dolu: sırada bekleyen videolar yer tutuyor, yeni video öteki hesaplara şimdilik gidemedi. Sıradakileri paylaşınca ya da vazgeçince yer açılır.",
      reply_markup: { inline_keyboard: [[{ text: "🎬 Videolar", callback_data: "+/sosyal videolar" }]] },
    });
    return yanit({ ok: false, error: "yer yok" }, 507);
  }
  if (!v.baslik || !(v.parca_boyu > 0)) return yanit({ ok: false, error: "bilgi eksik" }, 400);
  const { kapak, tamam, ...bilgi } = v;
  const eski = await paylasMeta(env, id);
  if (kapak) await kapakYaz(env, id, kapak, eski?.ts || Date.now());
  // Aynı dosya yeniden bırakıldıysa Mert'in değiştirdiği yazı ve hazır platform yazıları kalır.
  const yazi = eski?.yazilar && eski.sha256 === bilgi.sha256 ? { baslik: eski.baslik, aciklama: eski.aciklama, etiketler: eski.etiketler, yazilar: eski.yazilar } : {};
  const meta = { ...bilgi, ...yazi, ts: eski?.ts || Date.now() };
  await metaYaz(env, id, meta);
  // Aynı video yeniden geldiyse (yanıt podda kaybolmuş ya da yalnız YouTube yüklemesi tekrarlanmış) Mert'e ikinci kez gitmez.
  if (eski?.sha256 !== meta.sha256) {
    const is = geldi(o, id, meta).catch((h) => console.log(`paylaşım bildirilemedi: ${h?.message || h}`));
    ctx?.waitUntil?.(is); // pod o arada kapanırsa da sürer
    await is;
  }
  return yanit({ ok: true });
}

/** /paylas yolundaki isteği karşılar; başka yol için null döner. */
export async function paylasIstegi(istek, env, ctx, panelOrtami) {
  const [kok, id, ...kalan] = new URL(istek.url).pathname.split("/").slice(1);
  if (kok !== "paylas") return null;
  if (!/^[\w-]{1,60}$/.test(id || "")) return yanit({ ok: false, error: "adres" }, 400);
  if (kalan.length === 3) {
    const [son, i, dosya] = kalan;
    if (!DOSYALAR[dosya] || !/^\d{10}$/.test(son) || Number(son) < Date.now() / 1000 || i !== (await imza(env, `${id}/${son}/${dosya}`))) return new Response("bağlantının süresi dolmuş", { status: 403 });
    return ["GET", "HEAD"].includes(istek.method) ? dosyaVer(istek, env, ctx, id, dosya) : yanit({ ok: false, error: "method_not_allowed" }, 405);
  }
  if (!podMu(env, istek)) return yanit({ ok: false, error: "unauthorized" }, 401);
  return kalan.length < 2 ? podYazar(istek, env, ctx, panelOrtami, id, kalan[0]) : yanit({ ok: false, error: "adres" }, 400);
}
