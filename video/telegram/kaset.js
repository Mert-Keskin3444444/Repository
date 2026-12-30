/**
 * Hata defteri. Bot bir işi yaparken okuduğu kayıtlar ve dışarıdan gelen yanıtlar bellekte tutulur; iş kod hatasıyla biterse bunlar
 * "kaset" olarak saklanır. Onarıcı (tools/onarim) kaseti yeniden oynatıp aynı hatayı görür, yamasını da aynı kasetle dener.
 *
 * Kaset sohbet metni içerebilir: yalnız botun kendi kaydında 14 gün durur, /onarim/ uçlarından anahtarla okunur; depoya ve herkese açık
 * yayın günlüğüne yazılmaz. Buradaki hiçbir işlev hata fırlatmaz: defter çalışmasa da bot çalışır.
 */
import { gizliMi } from "./anahtar.js";
import { hataYazisi } from "./panel.js";

export const DEFTER = "hata_defteri";
export const kasetAdi = (imza) => `hata_kaset:${imza}`;
export const DEFTER_BOYU = 20; // en eski hata düşer; günde en çok bu kadar yeni hata yazılır (KV günde 1.000 yazma verir)
const SAAT = 3600000;
export const KASET_SN = 14 * 86400;
const OMUR_MS = 16 * 60000; // yazarın alarmı en çok 15 dakika sürer: bundan eski kaset kapanmadan kalmıştır
const GOVDE_SINIRI = 300000;
// Anahtar taşıyan kayıt ve adres kasete hiç girmez.
export const GIZLI_KAYIT = /anahtar|token|secret|sifre|parola|jeton|oturum|giris|izin|(?:^|_)key|^asistan_ders$/i;
const GIZLI_ADRES = /oauth2|\/token\b/i;

const acik = new Set(); // süren işlerin kasetleri

export async function ozet(metin) {
  const h = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(metin));
  return [...new Uint8Array(h)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

// ───────── Kayıt ─────────
/** Yanıtın gövdesi, bot onu okuduğu anda kasete de geçer: fazladan okuma ve bekleme yok. */
function yanitiDinle(istek, ek, yanit) {
  const url = typeof istek === "string" ? istek : istek.url || String(istek);
  if (/api\.telegram\.org\/bot[^/]+\/(?:send|edit|answer|delete|set)/.test(url)) return;
  const kayit = { url, metot: ek?.method || istek.method || "GET", durum: yanit.status, govde: null };
  for (const k of acik) k.ag.push(kayit);
  if (!(yanit instanceof Response)) return;
  const metin = yanit.text;
  yanit.text = async () => (kayit.govde = await metin.call(yanit));
  yanit.json = async () => JSON.parse(await yanit.text());
}

function agiDinle() {
  const asil = globalThis.fetch;
  if (asil.dinliyor) return;
  const dinleyen = async (istek, ek) => {
    try {
      const yanit = await asil.call(globalThis, istek, ek);
      if (acik.size) yanitiDinle(istek, ek, yanit);
      return yanit;
    } catch (h) {
      for (const k of acik) k.ag.push({ url: String(istek?.url || istek), metot: ek?.method || "GET", kopuk: String(h?.message || h) });
      throw h;
    }
  };
  dinleyen.dinliyor = true;
  globalThis.fetch = dinleyen;
}

/** İşin ortamını, okuduğunu kasete alan ortama çevirir. tur: mesaj, yazar, zaman, bildirim ya da kuyruk; veri: işi başlatan istek. */
export function kaydet(env, tur, veri = null) {
  const kv = env.CHAT_MEMORY;
  if (!kv || env.KASET || (typeof env.TELEGRAM_BOT_TOKEN !== "string" && !env.KASET_DENE)) return env; // site deftere yazmaz; yayın denemesi bu yolu da dener
  const kaset = { tur, veri, ts: Date.now(), kv: {}, ag: [], ai: [], ek: { YAZIM_NOTU: env.YAZIM_NOTU, AYAR: env.AYAR } };
  Object.defineProperty(kaset, "asil", { value: kv }); // saklanırken yazılmaz
  const yazilan = new Set();
  for (const k of acik) if (Date.now() - k.ts > OMUR_MS) acik.delete(k);
  acik.add(kaset);
  agiDinle();
  return {
    ...env,
    KASET: kaset,
    CHAT_MEMORY: {
      get: async (ad, tur) => {
        const bicim = tur?.type || tur || "text";
        if (bicim !== "text" && bicim !== "json") return kv.get(ad, tur);
        const metin = await kv.get(ad, "text");
        if (!(ad in kaset.kv) && !yazilan.has(ad) && !GIZLI_KAYIT.test(ad)) kaset.kv[ad] = metin;
        return bicim === "json" && metin !== null ? JSON.parse(metin) : metin;
      },
      put: (ad, deger, ek) => {
        yazilan.add(ad);
        return kv.put(ad, deger, ek);
      },
      delete: (ad) => {
        yazilan.add(ad);
        return kv.delete(ad);
      },
      list: (ek) => kv.list(ek), // adları kasete girmez; ardından okunan kayıtlar girer
    },
    ...(env.AI && {
      AI: {
        models: (...a) => env.AI.models(...a),
        run: async (model, ...a) => {
          const yanit = await env.AI.run(model, ...a);
          kaset.ai.push({ model, yanit });
          return yanit;
        },
      },
    }),
  };
}

/** İş bitti. Telegram'ın reddettiği ekran varsa o da deftere yazılır. */
export async function kasetiKapat(env) {
  const kaset = env.KASET;
  if (!kaset) return;
  acik.delete(kaset);
  if (kaset.red) await hataYaz(env, kaset.red);
}

// ───────── Telegram'ın reddettiği ekran ─────────
const RED = /can't parse entities|text is empty|is too long|BUTTON_\w*INVALID|inline keyboard|reply markup|REPLY_MARKUP/i;
const duz = (x) => String(x || "").replace(/<\/?[a-z][^>]*>/gi, "").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&amp;/g, "&").slice(0, 4000);

/** Bozuk ekran Telegram'da hiç görünmez. Biçimsiz, o da olmazsa düğmesiz gönderilir ki Mert yanıtsız kalmasın; kusur deftere geçer. */
export async function reddiKurtar(yanit, veri, gonder) {
  if (yanit?.ok !== false || !RED.test(yanit.description) || !("text" in veri)) return yanit;
  const hata = Object.assign(new Error(`Telegram: ${yanit.description}`), { name: "TelegramReddi" });
  for (const k of acik) k.red ||= hata;
  const sade = { ...veri, parse_mode: undefined, text: duz(veri.text).trim() || "⚠️ Bu ekranın yazısı boş geldi." };
  const ikinci = await gonder(sade);
  return ikinci?.ok === false && RED.test(ikinci.description) ? gonder({ ...sade, reply_markup: undefined }) : ikinci;
}

// ───────── Defter ─────────
const KOD_HATASI = new Set(["TypeError", "ReferenceError", "RangeError", "SyntaxError", "TelegramReddi"]);
/** Ağ kesintisi, dolan günlük hak ve bozuk dış yanıt kodun kusuru değildir: onları nöbetçi izler. */
export const kodHatasi = (h) => KOD_HATASI.has(h?.name) && hataYazisi(h) === String(h.message) && !/\b429\b|rate limit|quota/i.test(h.message);

const ARACI = new Set(["tgCall", "reddiKurtar", "ciz", "tgRender", "Array", "Object", "Promise", "JSON", "new"]);
/** Hatanın çıktığı işlevin adı. Satır numarası her sürümde kayar, işlev adı kalır. */
export const hataYeri = (h) => {
  const adlar = [...String(h?.stack || "").matchAll(/\bat (?:async )?(?:Object\.|Array\.|Module\.)?([\w$]+)/g)].map((m) => m[1].replace(/\d+$/, "")); // paketleyici aynı adlı işleve sayı ekler: yaz2
  return adlar.find((ad) => !ARACI.has(ad)) || "bilinmiyor";
};

/** Mert'in göreceği yer adı. Yazdığı metin değil, yalnız komutun kendisi geçer. */
function nerede({ tur, veri }) {
  const komut = String(veri?.callback_query?.data || veri?.message?.text || "").match(/^\+?(\/\w+)/)?.[1];
  return komut || { mesaj: "yazdığın mesaj", yazar: "senaryo yazımı", zaman: "15 dakikalık kontrol", bildirim: "üretim haberi", kuyruk: "podun kuyruğu okuması" }[tur] || tur;
}

async function defterle(env, hata) {
  const kaset = env.KASET;
  if (!kaset || !kodHatasi(hata)) return null;
  const islev = hataYeri(hata), simdi = Date.now();
  const imza = (await ozet(`${hata.name}|${String(hata.message).replace(/\d+/g, "#").slice(0, 200)}|${islev}`)).slice(0, 10);
  const defter = (await kaset.asil.get(DEFTER, "json")) || [];
  const eski = defter.find((k) => k.imza === imza);
  if (eski && simdi - eski.son < SAAT) return { ...eski, kasetIste: false };
  if (!eski && defter.filter((k) => simdi - k.ilk < 24 * SAAT).length >= DEFTER_BOYU) return null;
  // Onarımdan sonra aynı hata yine çıktıysa ikinci yama yazılmaz: neden başka yerdedir, insan bakar.
  const kayit = eski
    ? { ...eski, son: simdi, durum: eski.durum === "onarildi" ? "yetmedi" : eski.durum }
    : { imza, ad: hata.name, mesaj: String(hata.message).slice(0, 200), islev, yer: nerede(kaset), ilk: simdi, son: simdi, durum: "yeni" };
  await kaset.asil.put(DEFTER, JSON.stringify([...defter.filter((k) => k !== eski), kayit].slice(-DEFTER_BOYU)));
  return { ...kayit, kasetIste: !eski || ["yeni", "yetmedi"].includes(kayit.durum) };
}

// Mert'in sohbete yapıştırdığı, henüz env'de olmayan anahtarlar: Groq, RunPod, GitHub, Google, Hugging Face, Telegram ve Google dönüş adresi.
const ANAHTAR_BICIMI = /\b(?:gsk_|rpa_|rps_|github_pat_|gh[pousr]_|hf_|sk-|AIza|ya29\.|GOCSPX-|1\/\/0)[\w-]{8,}|\b\d{8,10}:[\w-]{30,}|(?<=[?&]code=)[^&\s"\\]+/g;
// Ön eki olmayan anahtar (Buffer gibi): sohbete yazılmış, içinde rakam olan boşluksuz uzun söz.
const yapistirilan = ({ text, reply_to_message } = {}) =>
  String(text || "").match(gizliMi(text || "", reply_to_message?.text) ? /\S{8,}/g : /(?<!\S)(?=\S*\d)(?!https?:)[\w.~+/=-]{20,}(?!\S)/g) || [];
/** Biçiminden anahtar olduğu anlaşılan sözler süzülür. */
export const anahtarsiz = (metin) => String(metin).replace(ANAHTAR_BICIMI, "GIZLI");
/** Botun kendi anahtarları ve sohbete yapıştırılanlar kasette hiç geçmesin. */
const gizle = (env, metin) =>
  Object.entries(env)
    .filter(([ad, d]) => typeof d === "string" && d.length >= 8 && !/^\d+$/.test(d) && !["YAZIM_NOTU", "SURUM"].includes(ad))
    .map(([, d]) => d)
    .concat(yapistirilan(env.KASET.veri?.message))
    .reduce((m, d) => m.replaceAll(JSON.stringify(d).slice(1, -1), "GIZLI"), metin)
    .replace(ANAHTAR_BICIMI, "GIZLI");

/** Kasetin saklanacak yazısı: anahtarlar süzülmüştür. */
export function kasetYazisi(env, ek = {}) {
  const { asil, red, ...kaset } = env.KASET;
  const ag = kaset.ag.map((x) => {
    if (GIZLI_ADRES.test(x.url)) return { ...x, url: x.url.split("?")[0], govde: '{"access_token":"GIZLI","expires_in":3600}' };
    if (String(x.govde).length > GOVDE_SINIRI) return { ...x, govde: null };
    return x.url.includes("runpod.io") ? { ...x, govde: x.govde?.replace(/"env"\s*:\s*(?:\{[^{}]*\}|\[[^\[\]]*\])/g, '"env":{}') } : x; // podun ortamında anahtarlar durur
  });
  return gizle(env, JSON.stringify({ ...kaset, ag, surum: env.SURUM || "", ...ek }));
}
const kasetSakla = async (env, kayit, hata) =>
  env.KASET.asil.put(kasetAdi(kayit.imza), kasetYazisi(env, { hata: { imza: kayit.imza, ad: hata.name, mesaj: hata.message, islev: kayit.islev, yigin: String(hata.stack).slice(0, 3000) } }), { expirationTtl: KASET_SN });

const NOTLAR = {
  yeni: "🔧 Hatayı deftere yazdım, kendim onarmayı deneyeceğim.",
  deneniyor: "🔧 Bu hatayı şu an onarmaya çalışıyorum.",
  onarildi: "🔧 Bu hatanın onarımı yayınlandı, birazdan yeniden dene.",
  yetmedi: "🔧 Bu hatayı bir kez onarmıştım, yetmemiş. Defterde duruyor.",
};
/**
 * Kod hatasını deftere yazar. soyle: Mert'e gidecek mesajı gönderen işlev; onarım notuyla ya da boş yazıyla her zaman bir kez çağrılır.
 * Kaset en sonda saklanır: büyük kayıt yarıda kesilse de Mert mesajını almış olur.
 */
export async function hataYaz(env, hata, soyle) {
  const kayit = await defterle(env, hata).catch(() => null);
  if (soyle) {
    const calisiyor = kayit && (await onariciCalisiyor(env.KASET.asil).catch(() => false));
    await soyle(calisiyor ? NOTLAR[kayit.durum] || "" : "");
  }
  if (kayit?.kasetIste) await kasetSakla(env, kayit, hata).catch(() => {});
}

/** İşi kasete alarak yapar. Kod hatası deftere yazılır ve yine çağırana ulaşır: pod gördüğü yanıta göre yeniden dener. */
export async function gozle(env, tur, veri, is) {
  const kayitli = kaydet(env, tur, veri);
  const yakala = (h) => hataYaz(kayitli, h);
  try {
    return await is(kayitli, yakala);
  } catch (h) {
    await yakala(h);
    throw h;
  } finally {
    await kasetiKapat(kayitli);
  }
}

/** Onarıcı son iki saatte bakmış ve Mert onu kapatmamışsa. Çalışmayan onarıcı için söz verilmez. */
export async function onariciCalisiyor(kv) {
  const [nabiz, kapali] = await Promise.all([kv.get("onarim_nabiz", "text"), kv.get("onarim_kapali", "text")]);
  return !kapali && Date.now() - Number(nabiz || 0) < 2 * SAAT;
}
