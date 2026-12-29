/**
 * Key'le giriş (/key). Botu yalnız key'i olan kullanır; key'siz birinin yazdığı ne komuta ne yapay zekâya ulaşır, yalnız key sayılıp denenir.
 *
 * 👑 Kurucu: Mert. Key'i yalnız onun Telegram hesabında geçer, bir kez girilir, oturumu hiç kapanmaz.
 * 🛡 Admin: Mert'in açtığı key'le girer. Video hazırlar (yetki.js); pod ve yayın Mert izin verirse, ayar, hesap, anahtar, key ve site hiç.
 * 👤 Kullanıcı: yalnız video konusu ister. İstek Mert'e gelir, o kabul etmeden hiçbir şey yazılmaz ve üretilmez.
 *
 * Admin ve kullanıcı siteye de key'iyle girer, orada yalnız kendi bölümünü görür (site_kapisi.js).
 *
 * Key'in kendisi hiçbir yerde saklanmaz: numarasından ve bot anahtarından her seferinde yeniden hesaplanır.
 */
import { gizliMi } from "./anahtar.js";
import { deneyenler, deneyenYaz } from "./deneyen.js";
import { kisiBaglantisi, SITE_ADRESI } from "./site_imza.js";
import { ANA, baglanti, ciz, dugme, e, gecmisOku, ist, izlemeAdresi, kisa, parcala, tarih } from "./panel.js";

const KEYLER = "keyler", KURUCU = "kurucu_giris", ISTEKLER = "key_istek";
const HARF = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"; // birbirine benzeyen I, O, 0, 1 yok
const ONEK = { kurucu: "KURUCU", admin: "ADMIN", uye: "UYE" };
const TUR_ADI = { admin: "🛡 Admin", uye: "👤 Kullanıcı" };
const EN_COK_KEY = 100, SAYFA = 5, BEKLEYEN_SINIRI = 3, GUNLUK_SINIR = 10, KONU_HARF = 500;
const GUN = 86400;
const BIRIMLER = {
  dakika: { ad: "Dakika", sn: 60, secenek: [5, 10, 15, 30, 45] },
  saat: { ad: "Saat", sn: 3600, secenek: [1, 2, 3, 6, 12] },
  gun: { ad: "Gün", sn: GUN, secenek: [1, 2, 3, 5, 10] },
  hafta: { ad: "Hafta", sn: 7 * GUN, secenek: [1, 2, 3, 4, 6] },
  ay: { ad: "Ay", sn: 30 * GUN, secenek: [1, 2, 3, 6, 9] },
  yil: { ad: "Yıl", sn: 365 * GUN, secenek: [1, 2, 3, 5, 10] },
};
const EN_UZUN_SN = 20 * 365 * GUN;
const SURE_ISTEMI = "⏱ Key ne kadar sürsün?";
const ISTEK_ISTEMI = "🎬 Videon ne anlatsın?";

// ───────── Key'in kendisi ─────────
async function gizliParca(env, id) {
  const enc = new TextEncoder();
  const k = await crypto.subtle.importKey("raw", enc.encode(env.TELEGRAM_BOT_TOKEN), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const b = new Uint8Array(await crypto.subtle.sign("HMAC", k, enc.encode(`mert-key:${id}`)));
  return parcala([...b.slice(0, 16)].map((x) => HARF[x % 32]), 4).map((x) => x.join("")).join("-");
}
const keyMetni = async (env, k) => `${ONEK[k.tur]}-${k.id}-${await gizliParca(env, k.id)}`;
export const kurucuKeyi = async (env) => `${ONEK.kurucu}-${await gizliParca(env, "KURUCU")}`;

/** Yazının içindeki key: { metin, id }; yoksa null. Küçük harf, uzun tire ve "Ü" de anlaşılır. */
export function keyOku(yazi) {
  const m = String(yazi || "").toUpperCase().replace(/[\u2010-\u2015\u2212]/g, "-").replace(/\s*-\s*/g, "-").replace(/Ü/g, "U").match(/(?<![A-Z\d])(?:KURUCU|(?:ADMIN|UYE)-([A-Z2-9]{5}))(?:-[A-Z2-9]{4}){4}(?![A-Z\d])/);
  return m && { metin: m[0], id: m[1] || "" };
}

// ───────── Kayıt ─────────
const oku = async (env, ad) => (await env.CHAT_MEMORY.get(ad, { type: "json" })) || [];
const yaz = (env, ad, v) => env.CHAT_MEMORY.put(ad, JSON.stringify(v));
/** Tek key'i değiştirir. Liste yazmadan hemen önce yeniden okunur: Mert o sırada başka key'i, ya da bunu, kapattıysa kapanış silinmez. */
async function keyDegistir(env, id, ek) {
  const keyler = await oku(env, KEYLER);
  const k = keyler.find((x) => x.id === id);
  if (!k) return null;
  Object.assign(k, typeof ek === "function" ? ek(k) : ek);
  await yaz(env, KEYLER, keyler);
  return k;
}
/** Kurucu key'ini girdi mi. Kayıt okunamazsa evet: Mert depo arızasında kendi botunun dışında kalmaz. */
export const kurucuAcik = (env) => env.CHAT_MEMORY.get(KURUCU, { type: "json" }).then((x) => Boolean(x?.ts), () => true);

const bitti = (k) => Boolean(k.bitis) && k.bitis <= Date.now();
const acik = (k) => Boolean(k.kisi) && !k.kapali && !bitti(k);
/** Kişinin girdiği key: açık olan, birden çoksa yetkisi yüksek olan; açığı yoksa son girdiği. */
function kisininKeyi(keyler, id) {
  const onun = keyler.filter((k) => k.kisi && String(k.kisi.id) === String(id)).sort((a, b) => b.girdi - a.girdi);
  return onun.find((k) => acik(k) && k.tur === "admin") || onun.find(acik) || onun[0] || null;
}

/** guncellemeIsle'ye: kurucu için null (sınırsız), açık admin için yetkisi, başka herkes için false. */
export async function yetkisi(env, chatId) {
  if (chatId === undefined || chatId === null || String(chatId) === String(env.TELEGRAM_USER_ID)) return null;
  const k = kisininKeyi(await oku(env, KEYLER).catch(() => []), chatId);
  return k && acik(k) && k.tur === "admin" ? { tur: "admin", pod: Boolean(k.pod) } : false;
}

// ───────── Site ─────────
export const acikKey = async (env, id) => (await oku(env, KEYLER)).find((k) => k.id === id && acik(k)) || null;
export async function kisininAcikKeyi(env, kisi) {
  const k = kisininKeyi(await oku(env, KEYLER), kisi);
  return k && acik(k) ? k : null;
}
/** Siteye yazılan key: { k } ya da giremeyene { mesaj, ne: deneyenler defterine yazılacak söz, onemli }. Key'i sahiplenmek bottadır: kimin girdiğini yalnız Telegram bilir. */
export async function siteyeKeyle(env, yazi) {
  const girilen = keyOku(yazi);
  if (girilen && !girilen.id) return { mesaj: "Kurucu siteye Telegram'dan girer: botta /site yaz, Tarayıcıda Aç'a bas.", ne: "Siteye kurucu key'i yazdı" };
  const k = girilen && (await oku(env, KEYLER)).find((x) => x.id === girilen.id);
  if (!k || (await keyMetni(env, k)) !== girilen.metin) return { mesaj: "Bu key geçersiz. Harfi harfine kopyalayıp yeniden dene.", ne: "Siteye geçersiz key yazdı", onemli: true };
  if (k.kapali) return { mesaj: "Bu key kapatılmış.", ne: "Siteye kapatılmış key yazdı" };
  if (!k.kisi) return { mesaj: "Bu key daha girilmedi. Önce Telegram'da bota yapıştır, sonra burada yaz.", ne: "Siteye daha girilmemiş key yazdı" };
  return bitti(k) ? { mesaj: "Bu key'in süresi dolmuş.", ne: "Siteye süresi bitmiş key yazdı" } : { k };
}
/** Kişinin sitedeki bölümü: yalnız kendi key'i ve kendi istekleri. */
export async function kisiBolumu(o, k) {
  const [istekler, gecmis] = await Promise.all([oku(o.env, ISTEKLER), gecmisOku(o)]);
  return {
    ad: k.kisi.ad, tur: k.tur, sure: durumSozu(k), girdi: k.girdi, bitis: k.bitis, harf: KONU_HARF,
    istekler: istekler.filter((x) => x.kisi === k.kisi.id).map((x) => {
      const v = acikKayit(gecmis, x);
      return { id: x.id, konu: x.konu, ts: x.ts, durum: v ? "yayinda" : x.durum, ...(v ? { video: v.videoId, baslik: v.baslik, adres: izlemeAdresi(v.videoId, v.tur) } : {}) };
    }),
  };
}
const siteTuslari = async (o, k) => [[{ text: "⚡ Telegram'da Aç", web_app: { url: SITE_ADRESI } }], [baglanti("🖥 Tarayıcıda Aç", await kisiBaglantisi(o.env, k.kisi.id))]];
const siteEkrani = async (o, k) =>
  ciz(o, ["🌐 <b>SİTEDEKİ BÖLÜMÜN</b>", "", "Key'inin süresini, isteklerini ve videolarını yalnız sen görürsün.", "", "Tarayıcı düğmesi 10 dakika geçerlidir ve bir kez açar, kimseyle paylaşma. Başka bir cihazda sitenin adresini açıp key'ini yazman da yeter."], [...(await siteTuslari(o, k)), [k.tur === "admin" ? ANA : dugme("⬅ Geri", "/basla")]]);

// ───────── Söz ─────────
export const yetkinYok = (o) => ciz(o, ["🔒 <b>BURASI KURUCUNUN</b>", "", "Admin key'inle video hazırlarsın: konu yaz, kuyruğu düzenle, senaryoyu aç. Bu iş yalnız kurucuya açık."], [[ANA]]);

const BUYUK = [["yıl", 365 * GUN], ["ay", 30 * GUN], ["gün", GUN], ["saat", 3600], ["dakika", 60]];
/** 2714400 → "1 ay 1 gün"; en büyük iki parça. */
export function sureYaz(sn) {
  if (!sn) return "süresiz";
  if (sn < 60) return "1 dakikadan az";
  const parca = [];
  let kalan = sn;
  for (const [ad, boy] of BUYUK) {
    const n = Math.floor(kalan / boy);
    kalan -= n * boy;
    if (n) parca.push(`${n} ${ad}`);
    if (parca.length === 2) break;
  }
  return parca.join(" ");
}
const kalanSn = (k) => Math.max(0, Math.round((k.bitis - Date.now()) / 1000));
const tamTarih = (ts) => `${tarih(ts).slice(0, 5)}.${ist(ts).getUTCFullYear()} ${tarih(ts).slice(6)}`;
const kisiAdi = (x) => `${e(kisa(x.ad || "Adsız", 40))}${x.kadi ? ` (@${e(x.kadi)})` : ""}`;
/** Kullanıcı adı olmayanın adı Telegram'daki kişisini açar. */
const deneyenAdi = (x) => (/^\d+$/.test(x.id) && !x.kadi ? `<a href="tg://user?id=${x.id}">${kisiAdi(x)}</a>` : kisiAdi(x)) + (x.nereden ? ` • ${e(x.nereden)}` : "");
const durumu = (k) => (k.kapali ? "🚫" : !k.kisi ? "⚪" : bitti(k) ? "⌛" : "🟢");
const durumSozu = (k) =>
  k.kapali ? "kapatıldı" : !k.kisi ? `daha girilmedi, girilince ${k.sn ? `${sureYaz(k.sn)} sayar` : "süresiz açılır"}` : bitti(k) ? `süresi ${tamTarih(k.bitis)} bitti` : k.bitis ? `${sureYaz(kalanSn(k))} kaldı` : "süresiz";

const SAYI = { bir: 1, iki: 2, uc: 3, dort: 4, bes: 5, alti: 6, yedi: 7, sekiz: 8, dokuz: 9, on: 10, yarim: 0.5 };
/** "45 dakika", "3 ay", "1 yıl 2 ay", "iki hafta" → saniye; "süresiz" → 0; anlaşılmazsa null. */
export function keySuresi(yazi) {
  const t = String(yazi).toLocaleLowerCase("tr").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ı/g, "i").replace(/\b(bir|iki|uc|dort|bes|alti|yedi|sekiz|dokuz|on|yarim)\b/g, (x) => SAYI[x]);
  if (/suresiz|sinirsiz|sonsuz/.test(t)) return 0;
  const sn = [...t.matchAll(/(\d+(?:[.,]\d+)?) ?(dakika|dk|saat|sa\b|gun|hafta|ay|yil|sene)/g)]
    .reduce((top, [, n, b]) => top + Number(n.replace(",", ".")) * (b === "dk" ? 60 : b === "sa" ? 3600 : b === "sene" ? BIRIMLER.yil.sn : BIRIMLER[b].sn), 0);
  return sn >= 60 && sn <= EN_UZUN_SN ? Math.round(sn) : null;
}

const soyle = (o, chat_id, text, tuslar) =>
  o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id, text, parse_mode: "HTML", link_preview_options: { is_disabled: true }, ...(tuslar ? { reply_markup: { inline_keyboard: tuslar } } : {}) });
const sor = (o, text, ornek) => o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text, reply_markup: { force_reply: true, input_field_placeholder: ornek } });
const mesajiSil = (o, no) => o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "deleteMessage", { chat_id: o.chatId, message_id: no }); // key sohbette durmasın

// ───────── Kapı ─────────
/** Giremeyeni deneyenler defterine yazar, key deneyeni Mert'e haber verir. Defter yazılamazsa kapı yine çalışır. */
export async function deneyen(o, yer, kim, ne, onemli) {
  try {
    if (!(await deneyenYaz(o.env, yer, kim, ne, onemli))) return;
    await soyle(o, o.env.TELEGRAM_USER_ID, `🚪 <b>Biri girmeyi denedi, giremedi</b>\n${deneyenAdi(kim)}\n${e(ne)}`, [[dugme("🚪 Key'siz Deneyenler", "+/key deneyen")]]);
  } catch (h) {
    console.log("deneyen yazılamadı:", h?.message || h);
  }
}

/**
 * Mesaj bota geçsin mi. Yalnız key'ini girmiş kurucu ile açık admin geçer; kalan herkes yanıtını burada alır.
 * kisi: Telegram'ın bildirdiği gönderen, metin: yazı ya da düğmenin komutu, cb: düğme mi, msg: Telegram mesajı.
 */
export async function keyKapisi(o, { kisi, metin, cb, msg }) {
  const { env } = o;
  const girilen = cb ? null : keyOku(metin);
  if (String(kisi?.id) === String(env.TELEGRAM_USER_ID)) return kurucuKapisi(o, { girilen, metin, cb, msg });
  let keyler;
  try {
    keyler = await oku(env, KEYLER);
    if (girilen) return await keyGir(o, keyler, girilen, kisi, msg), false;
  } catch {
    await soyle(o, o.chatId, "⏳ Şu an key'lere bakamıyorum, birazdan yeniden dene.");
    return false;
  }
  const k = kisininKeyi(keyler, kisi?.id);
  if (!k || !acik(k)) {
    const neden = !k ? "🔑 <b>Bu bot key'le açılır.</b>" : k.kapali ? "🚫 <b>Key'in kapatıldı.</b>" : `⌛ <b>Key'inin süresi doldu.</b>\nBitiş: ${tamTarih(k.bitis)}`;
    await soyle(o, o.chatId, `${neden}\n\n${k ? "Yeni key'in varsa" : "Key'ini"} buraya yaz. Key'i olmayan botu kullanamaz.`);
    await deneyen(o, "bot", kisiKaydi(kisi).kisi, !k ? "Bota key'siz yazdı" : k.kapali ? "Key'i kapatıldıktan sonra yazdı" : "Key'inin süresi bittikten sonra yazdı");
    return false;
  }
  if (Date.now() - (k.son || 0) > SON_YAZ_MS) await keyDegistir(env, k.id, kisiKaydi(kisi)).catch(() => {});
  if (metin === "/site" || metin === "/start site") return await siteEkrani(o, k).catch(() => soyle(o, o.chatId, "⏳ Şu an yapamadım, birazdan yeniden dene.")), false;
  if (k.tur === "admin") return adminGecer(o, { metin, cb, msg });
  await kullanici(o, k, { metin, cb, msg }).catch(() => soyle(o, o.chatId, "⏳ Şu an yapamadım, birazdan yeniden dene."));
  return false;
}

async function kurucuKapisi(o, { girilen, metin, cb, msg }) {
  const { env } = o;
  if (env.KURUCU_KEYI !== "iste" || (await kurucuAcik(env))) {
    if (!girilen) return true;
    // Kendi açtığı key'i kendi sohbetine yapıştırdı: harcanmaz, yapay zekâya da gitmez, kartı açılır.
    if (girilen.id) await keyKarti(o, girilen.id);
    else await soyle(o, o.chatId, "👑 Oturumun zaten açık ve hiç kapanmaz.", [[ANA]]);
    return false;
  }
  const dogru = await kurucuKeyi(env);
  if ((cb && metin === "/key gir") || girilen?.metin === dogru) {
    await yaz(env, KURUCU, { ts: Date.now() });
    if (!cb) await mesajiSil(o, msg.message_id);
    await soyle(o, o.chatId, "👑 <b>HOŞ GELDİN KURUCU</b>\n\nOturumun açıldı ve hiç kapanmaz. Başkasına key açmak için: Ayarlar → Key'ler.", [[dugme("🔑 Key'ler", "/key"), ANA]]);
    return false;
  }
  await soyle(o, o.chatId, `👑 <b>KURUCU KEY'İN</b>\n\n<code>${dogru}</code>\n\nBu key yalnız senin Telegram hesabında geçer. Kopyalayıp buraya yapıştır ya da düğmeye bas. Bir kez girersin, oturumun hiç kapanmaz.`, [[dugme("🔓 Key'imle Gir", "/key gir", "success")]]);
  return false;
}

async function keyGir(o, keyler, girilen, kisi, msg) {
  const { env } = o;
  await mesajiSil(o, msg.message_id);
  const girmez = async (soz, ne, onemli) => {
    await soyle(o, o.chatId, soz);
    await deneyen(o, "bot", kisiKaydi(kisi).kisi, ne, onemli);
  };
  const k = girilen.id && keyler.find((x) => x.id === girilen.id);
  if (!k || (await keyMetni(env, k)) !== girilen.metin)
    return girmez("❌ Bu key geçersiz. Harfi harfine kopyalayıp yeniden dene.", girilen.metin === (await kurucuKeyi(env)) ? "Senin kurucu key'ini yazdı" : "Geçersiz key yazdı", true);
  if (k.kapali) return girmez("🚫 Bu key kapatılmış.", "Kapatılmış key yazdı");
  if (k.kisi && String(k.kisi.id) !== String(kisi.id)) return girmez("❌ Bu key'i başkası kullanıyor. Her key tek kişiliktir.", `${kisa(k.kisi.ad || "Başkası", 30)} adlı kişinin key'ini yazdı`, true);
  if (k.kisi && bitti(k)) return girmez("⌛ Bu key'in süresi dolmuş.", "Süresi bitmiş key yazdı");
  const yeni = !k.kisi;
  // Yazarken okunan kayıt esastır: Mert o anda kapattıysa kapalı kalır, başkası o anda girdiyse key onundur.
  const son = await keyDegistir(env, k.id, (x) => (x.kisi && String(x.kisi.id) !== String(kisi.id) ? {} : { ...kisiKaydi(kisi), ...(x.kisi ? {} : { girdi: Date.now(), bitis: x.sn ? Date.now() + x.sn * 1000 : 0 }) }));
  if (!son || !acik(son) || String(son.kisi.id) !== String(kisi.id)) return soyle(o, o.chatId, "❌ Bu key artık açık değil.");
  Object.assign(k, son);
  if (yeni) await soyle(o, env.TELEGRAM_USER_ID, `🔑 <b>Key'le biri girdi</b>\n${kisiAdi(k.kisi)}\n${TUR_ADI[k.tur]} • ${durumSozu(k)}`, [[dugme("🔎 Key'e Bak", `+/key bak ${k.id}`)]]);
  if (k.tur === "admin") return soyle(o, o.chatId, `🛡 <b>HOŞ GELDİN</b>\n\nAdmin key'in açıldı: ${durumSozu(k)}. Video hazırlayıp kuyruğa ekleyebilirsin.`, [[ANA, dugme("🌐 Sitem", "/site")]]);
  return kullaniciEkrani({ ...o, messageId: null }, k);
}

const SON_YAZ_MS = 3600000; // son kullanım saatte en çok bir kez yazılır: her mesajda yazmak günlük yazma hakkını bitirirdi
export const kisiKaydi = (kisi) => ({
  kisi: { id: String(kisi.id), ad: kisa([kisi.first_name, kisi.last_name].filter(Boolean).join(" "), 60), ...(kisi.username ? { kadi: String(kisi.username).slice(0, 40) } : {}) },
  son: Date.now(),
});

async function adminGecer(o, { metin, cb, msg }) {
  const dosya = !cb && (!msg.text || msg.forward_origin || msg.chat_shared);
  const yabanciYanit = !cb && msg.reply_to_message && !msg.reply_to_message.from?.is_bot; // istem taklidi: yanıt yalnız botun kendi sorusuna verilir
  if (!dosya && !yabanciYanit && !gizliMi(metin, msg?.reply_to_message?.text)) return true;
  await yetkinYok({ ...o, messageId: null });
  return false;
}

// ───────── Kullanıcı: yalnız video ister ─────────
const ISTEK_DURUM = { bekliyor: "⏳ onay bekliyor", kabul: "✅ kabul edildi, yapılacak", red: "✖️ kabul edilmedi", hazir: "🎬 hazır" };

async function kullanici(o, k, { metin, cb, msg }) {
  if (!cb && String(msg.reply_to_message?.text || "").startsWith(ISTEK_ISTEMI) && msg.reply_to_message.from?.is_bot && msg.text && !metin.startsWith("/")) return istekAl(o, k, metin);
  if (metin === "/istek") return sor(o, `${ISTEK_ISTEMI}\nBu mesaja yanıt olarak yaz, en çok ${KONU_HARF} harf.`, "Örn: Denizden korkan küçük korsan");
  if (metin === "/isteklerim") return isteklerim(o, k);
  return kullaniciEkrani(o, k);
}

const kullaniciEkrani = (o, k) =>
  ciz(o, [`👋 <b>HOŞ GELDİN ${e(kisa(k.kisi.ad, 30).toLocaleUpperCase("tr"))}</b>`, "", `🔑 Key'in: <b>${durumSozu(k)}</b>`, "", "Video İste'ye bas, konunu yaz. Kurucu onaylayınca videon yapılır, bitince buradan haber veririm."], [[dugme("🎬 Video İste", "/istek", "primary")], [dugme("📋 İsteklerim", "/isteklerim"), dugme("🌐 Sitem", "/site")]]);

async function istekAl(o, k, metin) {
  const { ok, mesaj } = await istekGonder(o, k, metin);
  await soyle(o, o.chatId, `${ok ? "📨" : "⏳"} ${mesaj}`, [[dugme("🎬 Video İste", "/istek"), dugme("📋 İsteklerim", "/isteklerim")]]);
}

/** Video isteğini yazar ve Mert'e götürür; bot da site de buradan ister. */
export async function istekGonder(o, k, metin) {
  const { env } = o;
  const red = (mesaj) => ({ ok: false, mesaj });
  const konu = [...metin.replace(/\s+/g, " ").trim()].slice(0, KONU_HARF).join("");
  const istekler = await oku(env, ISTEKLER);
  const onun = istekler.filter((x) => x.kisi === k.kisi.id);
  if ([...konu].length < 10) return red("Konuyu biraz daha anlat: kim, nerede, ne yapıyor?");
  if (onun.filter((x) => x.durum === "bekliyor").length >= BEKLEYEN_SINIRI) return red(`Onay bekleyen ${BEKLEYEN_SINIRI} isteğin var. Onlara bakılınca yenisini yaz.`);
  if (onun.filter((x) => Date.now() - x.ts < GUN * 1000).length >= GUNLUK_SINIR) return red(`Bir günde en çok ${GUNLUK_SINIR} istek yazılır, yarın yeniden dene.`);
  const x = { id: numara(8).toLowerCase(), kisi: k.kisi.id, ad: k.kisi.ad, ...(k.kisi.kadi ? { kadi: k.kisi.kadi } : {}), konu, ts: Date.now(), durum: "bekliyor" };
  await yaz(env, ISTEKLER, [x, ...istekler].slice(0, 100));
  await soyle(o, env.TELEGRAM_USER_ID, `📨 <b>VİDEO İSTEĞİ</b>\n👤 ${kisiAdi(x)}\n\n${e(konu)}`, istekTuslari(x));
  return { ok: true, mesaj: "İsteğin gönderildi. Kabul edilince ve videon bitince Telegram'dan haber veririm." };
}
const istekTuslari = (x) => [[dugme("✅ Kuyruğa Ekle", `/key kabul ${x.id}`, "success"), dugme("✖️ Geri Çevir", `/key red ${x.id}`)]];

/** İsteğin videosu herkese açıldıysa adresi. Gizli ya da onay bekleyen video kullanıcıya gösterilmez. */
const acikKayit = (gecmis, x) => x.is && gecmis.find((g) => g.id === x.is && g.durum === "yayinda" && g.videoId);
const acikVideo = (gecmis, x) => {
  const v = acikKayit(gecmis, x);
  return v ? izlemeAdresi(v.videoId, v.tur) : "";
};

async function isteklerim(o, k) {
  const [istekler, gecmis] = await Promise.all([oku(o.env, ISTEKLER), gecmisOku(o)]);
  const onun = istekler.filter((x) => x.kisi === k.kisi.id).slice(0, 8);
  const satir = (x) => {
    const adres = acikVideo(gecmis, x);
    return `• ${e(kisa(x.konu, 90))}\n   ${adres ? `🟢 yayında: <a href="${adres}">izle</a>` : x.durum === "hazir" ? "🎬 hazır, yayınlanınca bağlantısı burada" : ISTEK_DURUM[x.durum]}`;
  };
  await ciz(o, ["📋 <b>İSTEKLERİM</b>", "", ...(onun.length ? onun.map(satir) : ["Daha istek yazmadın."])], [[dugme("🎬 Video İste", "/istek", "primary"), dugme("⬅ Geri", "/basla")]]);
}

const ayni = (a, b) => String(a).replace(/\s+/g, " ").trim() === String(b).replace(/\s+/g, " ").trim();
/** isEkle'ye: kuyruğa giren konu kabul edilmiş bir istekse işe onun numarası yazılır. */
export async function istekIzi(env, konu) {
  const x = (await oku(env, ISTEKLER)).find((y) => y.durum === "kabul" && !y.is && ayni(y.konu, konu));
  return x ? { key_istek: x.id } : {};
}
/** uretimBildirimi'ne: biten iş birinin isteğiyse isteyene haber verir. */
export async function istekBitti(o, is) {
  if (!is?.key_istek) return;
  const [istekler, gecmis] = await Promise.all([oku(o.env, ISTEKLER), gecmisOku(o)]);
  const x = istekler.find((y) => y.id === is.key_istek);
  if (!x || !gecmis.some((g) => g.id === String(is.id) && g.durum !== "hata")) return;
  const ilk = x.durum !== "hazir";
  Object.assign(x, { is: String(is.id), durum: "hazir" });
  await yaz(o.env, ISTEKLER, istekler);
  const adres = acikVideo(gecmis, x);
  if (ilk) await soyle(o, x.kisi, `🎬 <b>Videon hazır</b>\n${e(kisa(is.baslik || x.konu, 120))}${adres ? "" : "\n\nYayınlanınca bağlantısı İsteklerim'de görünür."}`, [adres ? [baglanti("▶️ İzle", adres)] : null, [dugme("📋 İsteklerim", "/isteklerim")]].filter(Boolean));
}

// ───────── Kurucunun ekranları ─────────
const numara = (n) => [...crypto.getRandomValues(new Uint8Array(n))].map((x) => HARF[x % 32]).join("");
const GERI = dugme2("⬅ Key'ler", "/key");
function dugme2(text, callback_data) {
  return { text, callback_data }; // panel.js bu dosyadan sonra yüklenir: yüklenirken dugme() çağrılmaz
}

async function anaEkran(o, not) {
  const [keyler, istekler, giremeyen] = await Promise.all([oku(o.env, KEYLER), oku(o.env, ISTEKLER), giremeyenler(o.env)]);
  const say = (f) => keyler.filter(f).length;
  const bekleyen = istekler.filter((x) => x.durum === "bekliyor").length;
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      "🔑 <b>KEY'LER</b>",
      "",
      "Key'i olmayan botu kullanamaz, yazdığı yapay zekâya da gitmez.",
      "",
      `🟢 Kullanılan: <b>${say(acik)}</b> (${say((k) => acik(k) && k.tur === "admin")} admin, ${say((k) => acik(k) && k.tur === "uye")} kullanıcı)`,
      `⚪ Girilmeyi bekleyen: <b>${say((k) => !k.kisi && !k.kapali)}</b>`,
      `⌛ Süresi biten ya da kapatılan: <b>${say((k) => k.kapali || bitti(k))}</b>`,
    ],
    [
      [dugme("👤 Kullanıcı Key'i Aç", "/key yeni uye", "primary"), dugme("🛡 Admin Key'i Aç", "/key yeni admin")],
      [dugme(`📋 Bütün Key'ler (${keyler.length})`, "/key liste"), dugme(`📨 İstekler (${bekleyen})`, "/key istekler")],
      [dugme(`🚪 Key'siz Deneyenler (${giremeyen.kisiler.length})`, "/key deneyen"), dugme("👑 Kurucu Key'im", "/key kurucu")],
      [dugme("⬅ Ayarlar", "/ayarlar"), ANA],
    ]
  );
}

/** Defterdekiler; önce key'siz yazıp sonra key'iyle giren kişi çıkarılır. */
async function giremeyenler(env) {
  const [d, keyler] = await Promise.all([deneyenler(env), oku(env, KEYLER)]);
  return { ...d, kisiler: d.kisiler.filter((x) => !keyler.some((k) => acik(k) && String(k.kisi.id) === x.id)) };
}

async function deneyenEkrani(o) {
  const { kisiler, dolu } = await giremeyenler(o.env);
  const bu = kisiler.slice(0, 10);
  await ciz(
    o,
    [
      "🚪 <b>KEY'SİZ DENEYENLER</b>",
      "",
      bu.length ? "Bunlar içeri giremedi. En son deneyen başta." : "Key'siz deneyen olmadı. Biri bota key'siz yazarsa ya da siteye yanlış key girerse burada görürsün.",
      ...bu.flatMap((x) => ["", `<b>${deneyenAdi(x)}</b>`, `${e(x.ne)}`, `${x.cok ? "En az " : ""}${x.kez} kez • ${x.kez > 1 ? `ilk ${tarih(x.ilk)}, son ` : ""}${tarih(x.son)}`]),
      dolu ? "\nBugün çok deneme oldu, bir kısmı yazılmadı." : null,
    ],
    [[dugme("🔄 Yenile", "/key deneyen"), GERI]]
  );
}

const hedefAdi = (hedef, keyler) => (TUR_ADI[hedef] ? `${TUR_ADI[hedef]} key'i` : (keyler.find((k) => k.id === hedef)?.kisi?.ad && e(keyler.find((k) => k.id === hedef).kisi.ad)) || "Key");
const geri = (hedef) => (TUR_ADI[hedef] ? GERI : dugme("⬅ Key", `/key bak ${hedef}`));

/** Önce birim, sonra sayı. hedef: "uye", "admin" (yeni key) ya da süre eklenecek key'in numarası. */
async function sureEkrani(o, hedef, birim) {
  const b = BIRIMLER[birim];
  const ad = hedefAdi(hedef, await oku(o.env, KEYLER));
  const eklenen = !TUR_ADI[hedef];
  if (!b) {
    await ciz(o, [`⏱ <b>${ad}</b>`, "", eklenen ? "Ne kadar süre ekleyeyim?" : "Ne kadar geçerli olsun? Süre, kişi key'i girince başlar."], [
      ...parcala(Object.entries(BIRIMLER).map(([k, x]) => dugme(x.ad, `/key sure ${hedef} ${k}`)), 3),
      [dugme("♾ Süresiz", `/key ac ${hedef} suresiz`), geri(hedef)],
    ]);
    return;
  }
  await ciz(o, [`⏱ <b>${ad}</b>`, "", `Kaç ${b.ad.toLocaleLowerCase("tr")}${eklenen ? " ekleyeyim" : ""}?`], [
    b.secenek.map((n) => dugme(String(n), `/key ac ${hedef} ${n} ${birim}`)),
    [dugme("✍️ Kendim Yazayım", `/key yaz ${hedef}`), dugme("⬅ Geri", `/key sure ${hedef}`)],
  ]);
}

/** Yeni key açar ya da var olana süre ekler. sn 0: süresiz. */
async function sureVer(o, hedef, sn) {
  const { env } = o;
  const keyler = await oku(env, KEYLER);
  if (TUR_ADI[hedef]) {
    if (keyler.length >= EN_COK_KEY) return anaEkran(o, `⚠️ En çok ${EN_COK_KEY} key olur. Önce biten key'lerden sil.`);
    const k = { id: numara(5), tur: hedef, sn, acildi: Date.now() };
    await yaz(env, KEYLER, [k, ...keyler]);
    return keyKarti(o, k.id, `✅ ${TUR_ADI[hedef]} key'i açıldı.`);
  }
  const k = keyler.find((x) => x.id === hedef);
  if (!k) return anaEkran(o, "⚠️ Bu key silinmiş.");
  if (k.sn === 0 && !k.bitis && sn) return keyKarti(o, hedef, "♾ Bu key zaten süresiz, eklemeye gerek yok.");
  if (!k.kisi) k.sn = sn && Math.min(k.sn + sn, EN_UZUN_SN);
  else {
    k.sn = sn && k.sn + sn;
    k.bitis = sn && Math.min(Math.max(k.bitis, Date.now()) + sn * 1000, Date.now() + EN_UZUN_SN * 1000);
  }
  await yaz(env, KEYLER, keyler);
  if (k.kisi && !k.kapali) await soyle(o, k.kisi.id, `🎁 Key'inin süresi uzadı: <b>${durumSozu(k)}</b>.`);
  return keyKarti(o, hedef, sn ? `✅ ${sureYaz(sn)} eklendi.` : "✅ Key artık süresiz.");
}

/** Dokununca key'i kişiye götüren adres; bot adı okunamazsa düğme çıkmaz, key yine kopyalanır. */
async function paylasTusu(o, k, metin) {
  const ad = (await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "getMe", {}).catch(() => null))?.result?.username;
  if (!ad) return null;
  const yazi = `Bota giriş key'in: ${metin}\nBağlantıya dokun, Başlat'a bas. Süre: ${sureYaz(k.sn)}. Key tek kişiliktir.`;
  return [baglanti("📤 Kişiye Gönder", `https://t.me/share/url?url=${encodeURIComponent(`https://t.me/${ad}?start=${metin}`)}&text=${encodeURIComponent(yazi)}`)];
}

async function keyKarti(o, id, not) {
  const k = (await oku(o.env, KEYLER)).find((x) => x.id === id);
  if (!k) return anaEkran(o, "⚠️ Bu key silinmiş ya da hiç açılmamış.");
  const metin = await keyMetni(o.env, k);
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      `${durumu(k)} <b>${TUR_ADI[k.tur]} key'i</b>`,
      `<code>${metin}</code>`,
      "",
      `👤 Kullanan: <b>${k.kisi ? kisiAdi(k.kisi) : "daha kimse girmedi"}</b>`,
      `⏱ Durum: <b>${durumSozu(k)}</b>`,
      `📅 Açıldı: ${tamTarih(k.acildi)}`,
      k.kisi ? `🚪 Girdi: ${tamTarih(k.girdi)}` : null,
      k.kisi && k.bitis ? `🏁 Biter: ${tamTarih(k.bitis)}` : null,
      k.son ? `👀 Son kullanım: ${tamTarih(k.son)}` : null,
      k.tur === "admin" ? `\n🖥 Pod açma ve yayınlama izni: <b>${k.pod ? "açık" : "kapalı"}</b>${k.pod ? "\nSenin RunPod bakiyenle üretir, senin kanalına yayınlar." : ""}` : null,
      k.kisi ? null : "\nKey'e dokununca kopyalanır. Tek kişiliktir: ilk giren onu sahiplenir.",
    ],
    [
      k.kisi || k.kapali ? null : await paylasTusu(o, k, metin),
      [dugme("➕ Süre Ekle", `/key sure ${id}`, "primary"), dugme(k.kapali ? "✅ Yeniden Aç" : "🚫 Kapat", `/key ${k.kapali ? "geriac" : "kapat"} ${id}`)],
      k.tur === "admin" ? [dugme(k.pod ? "🖥 Pod ve Yayın İznini Kapat" : "🖥 Pod ve Yayın İzni Ver", `/key pod ${id} ${k.pod ? "kapat" : "ac"}`)] : null,
      [dugme("🗑 Sil", `/key sil ${id}`), dugme("📋 Bütün Key'ler", "/key liste"), GERI],
    ]
  );
}

async function listeEkrani(o, sayfa, not) {
  const keyler = await oku(o.env, KEYLER);
  const son = Math.max(0, Math.ceil(keyler.length / SAYFA) - 1);
  const s = Math.min(Math.max(0, Number(sayfa) || 0), son);
  const bu = keyler.slice(s * SAYFA, s * SAYFA + SAYFA);
  const ad = (k) => (k.kisi ? kisa(k.kisi.ad || "Adsız", 24) : k.id);
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      `📋 <b>BÜTÜN KEY'LER</b> (${keyler.length})`,
      "",
      ...(bu.length ? bu.map((k) => `${durumu(k)} <b>${k.kisi ? kisiAdi(k.kisi) : `Bekliyor ${k.id}`}</b> • ${TUR_ADI[k.tur]}\n   ⏱ ${durumSozu(k)}\n   📅 Açıldı: ${tamTarih(k.acildi)}${k.kisi ? `\n   🚪 Girdi: ${tamTarih(k.girdi)}` : ""}`) : ["Daha key açmadın."]),
    ],
    [
      ...parcala(bu.map((k) => dugme(`${durumu(k)} ${ad(k)}`, `/key bak ${k.id}`)), 2),
      [s > 0 ? dugme("◀️ Önceki", `/key liste ${s - 1}`) : null, GERI, s < son ? dugme("Sonraki ▶️", `/key liste ${s + 1}`) : null].filter(Boolean),
    ]
  );
}

async function degistir(o, id, ek, not) {
  await keyDegistir(o.env, id, ek);
  await keyKarti(o, id, not);
}

async function istekKarari(o, id, kabul) {
  const { env, a } = o;
  const istekler = await oku(env, ISTEKLER);
  const x = istekler.find((y) => y.id === id);
  if (!x) return anaEkran(o, "⚠️ Bu istek artık yok.");
  if (x.durum !== "bekliyor") return istekEkrani(o, `Bu isteğe bakmıştın: ${ISTEK_DURUM[x.durum]}`);
  x.durum = kabul ? "kabul" : "red";
  await yaz(env, ISTEKLER, istekler);
  await soyle(o, x.kisi, kabul ? `✅ İsteğin kabul edildi, videon yapılacak:\n${e(kisa(x.konu, 200))}` : `✖️ Bu istek kabul edilmedi:\n${e(kisa(x.konu, 200))}`);
  if (!kabul) return istekEkrani(o, "✖️ İstek geri çevrildi, kişiye haber verdim.");
  // Konu, Mert yazmış gibi aynı yoldan senaryoya gider: yazar varsa süresi bol olan yazar, yoksa burada.
  const komut = `/uret ${x.konu}`;
  const update = { callback_query: { data: komut, from: { id: Number(env.TELEGRAM_USER_ID) }, message: { message_id: o.messageId, chat: { id: o.chatId, type: "private" } } } };
  if (!(await a.yazaraVer(env, `istek:${id}`, update))) await a.runCommand(komut, env, o.chatId, o.messageId);
}

async function istekEkrani(o, not) {
  const bekleyen = (await oku(o.env, ISTEKLER)).filter((x) => x.durum === "bekliyor");
  const x = bekleyen[0];
  await ciz(o, [not ? `${not}\n` : null, `📨 <b>VİDEO İSTEKLERİ</b> (${bekleyen.length} bekliyor)`, "", ...(x ? [`👤 ${kisiAdi(x)} • ${tarih(x.ts)}`, "", e(x.konu)] : ["Bekleyen istek yok. Kullanıcı key'iyle girenlerin istekleri buraya gelir."])], [...(x ? istekTuslari(x) : []), [GERI, ANA]]);
}

export async function keyKomutu(cmd, parts, o) {
  if (cmd !== "/key" && cmd !== "/keyler") return false;
  if (o.env.YETKI) return yetkinYok(o).then(() => true);
  const [, ne, id = "", x, y] = parts;
  if (ne === "yeni" || ne === "sure") await sureEkrani(o, id, x);
  else if (ne === "ac") {
    const sn = x === "suresiz" ? 0 : Number(x) > 0 && Object.hasOwn(BIRIMLER, y) ? Number(x) * BIRIMLER[y].sn : null;
    await (sn === null ? sureEkrani(o, id) : sureVer(o, id, sn));
  } else if (ne === "yaz") await sor(o, `${SURE_ISTEMI}\nBu mesaja yanıt olarak yaz: 45 dakika, 5 gün, 1 yıl 2 ay ya da süresiz.\n(${id})`, "Örn: 5 gün");
  else if (ne === "bak") await keyKarti(o, id);
  else if (ne === "liste") await listeEkrani(o, id);
  else if (ne === "kapat") await degistir(o, id, { kapali: true }, "🚫 Key kapatıldı, kişi artık giremez.");
  else if (ne === "geriac") await degistir(o, id, { kapali: false }, "✅ Key yeniden açık.");
  else if (ne === "pod") await degistir(o, id, { pod: x === "ac" }, x === "ac" ? "🖥 Bu admin artık pod açabilir ve yayınlayabilir." : "🖥 Pod ve yayın izni kapandı.");
  else if (ne === "sil" && x === "evet") {
    await yaz(o.env, KEYLER, (await oku(o.env, KEYLER)).filter((k) => k.id !== id));
    await listeEkrani(o, 0, "🗑 Key silindi.");
  } else if (ne === "sil") await ciz(o, ["🗑 <b>Key silinsin mi?</b>", "", "Kullanan kişi hemen dışarıda kalır, kaydı da gider. Yalnız durdurmak için Kapat yeter."], [[dugme("🗑 Evet, Sil", `/key sil ${id} evet`, "danger"), dugme("⬅ Vazgeç", `/key bak ${id}`)]]);
  else if (ne === "kurucu") await ciz(o, ["👑 <b>KURUCU KEY'İN</b>", "", `<code>${await kurucuKeyi(o.env)}</code>`, "", "Yalnız senin Telegram hesabında geçer, başkası yazsa da açmaz. Oturumun açık ve hiç kapanmaz."], [[GERI, ANA]]);
  else if (ne === "deneyen") await deneyenEkrani(o);
  else if (ne === "istekler") await istekEkrani(o);
  else if (ne === "kabul" || ne === "red") await istekKarari(o, id, ne === "kabul");
  else await anaEkran(o);
  return true;
}

/** Süre isteminin yanıtıysa key açar ya da süre ekler. */
export async function keyYaniti(o, istem, metin) {
  if (!String(istem || "").startsWith(SURE_ISTEMI) || metin.startsWith("/") || o.env.YETKI) return false;
  const hedef = istem.match(/\((\w+)\)\s*$/)?.[1] || "uye";
  const sn = keySuresi(metin);
  if (sn === null) await ciz(o, ["⚠️ Süreyi anlayamadım. Örnek: 45 dakika, 5 gün, 3 ay, 1 yıl, süresiz."], [[dugme("✍️ Yeniden Yaz", `/key yaz ${hedef}`), GERI]]);
  else await sureVer(o, hedef, sn);
  return true;
}
