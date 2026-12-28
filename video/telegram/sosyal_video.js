/**
 * Mert'in bota attığı kendi videosu ve paylaşım yazısının düzenlenmesi.
 *
 * Bota gelen video paylas.js'teki kopyaların arasına girer ve kartı açılır; düğmeye basılmadan hiçbir yerde yayınlanmaz.
 * Mesajın altındaki yazı paylaşım yazısıdır: ilk satır başlık, kalanı açıklama, # ile yazılanlar etiket.
 */
import { ciz, dugme, e, kisa } from "./panel.js";
import { kopyaAl, metaYaz, paylasMeta } from "./paylas.js";
import { PLATFORMLAR } from "./sosyal_platform.js";
import { gonderi, kartAc } from "./sosyal_yayin.js";

const INDIRME_SINIRI = 20 * 1024 * 1024; // Telegram botlara en çok 20 MB dosya indirtir
const BASLIK_SINIRI = 95; // YouTube en çok 100 harf alır
const YAZI_SINIRI = 2200;

/** "Başlık\naçıklama #etiket" → { baslik, aciklama, etiketler }. */
function yaziCoz(metin) {
  const etiketler = [...metin.matchAll(/#([\p{L}\p{N}_]+)/gu)].map((x) => x[1]);
  const [baslik, ...kalan] = metin.replace(/#[\p{L}\p{N}_]+/gu, "").trim().split("\n");
  return { baslik: baslik.replace(/\s+/g, " ").trim(), aciklama: kalan.join("\n").trim(), etiketler: [...new Set(etiketler)] };
}

export async function yaziIste(o, id) {
  const meta = await paylasMeta(o.env, id);
  if (!meta) return kartAc(o, id);
  const simdiki = meta.baslik && [meta.baslik, meta.aciklama, (meta.etiketler || []).map((x) => `#${x}`).join(" ")].filter(Boolean).join("\n");
  const kendileri = Object.keys(meta.yazilar || {}).map((p) => `${PLATFORMLAR[p].simge} <b>${PLATFORMLAR[p].ad}</b>'a giden:\n${e(gonderi(p, meta).text)}`);
  const ayri = kendileri.length ? `\n\n${kendileri.join("\n\n")}\n\nYeni yazı gönderirsen her yere seninki gider.` : meta.yazilar || meta.kendi ? "" : "\n\nTikTok ya da Instagram bağlıysa onlara buradan ayrı, kısa bir yazı hazırlarım.";
  await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", {
    chat_id: o.chatId,
    text: `✏️ Paylaşım yazısı • #${id}\nBu mesaja yanıt olarak yaz: ilk satır <b>başlık</b>, altı açıklama, etiketler # ile.${simdiki ? `\n\nŞu anki (dokununca kopyalanır):\n<code>${e(simdiki)}</code>` : ""}${ayri}`,
    parse_mode: "HTML",
    reply_markup: { force_reply: true, input_field_placeholder: "Başlık, altına açıklama ve #etiketler" },
  });
}

/** Paylaşım yazısı istemine verilen yanıt. Başka mesaj için false döner. */
export async function yaziYaniti(o, istem, metin) {
  const [, id] = String(istem || "").match(/^✏️ Paylaşım yazısı • #([\w-]+)\n/) || [];
  if (!id || metin.startsWith("/")) return false;
  const uyar = (m) => o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text: `⚠️ ${m} Aynı mesaja yeniden yanıtla.` });
  const yazi = yaziCoz(metin);
  const meta = await paylasMeta(o.env, id);
  if (!meta) await kartAc(o, id);
  else if (!yazi.baslik) await uyar("İlk satıra bir başlık yaz.");
  else if ([...yazi.baslik].length > BASLIK_SINIRI) await uyar(`Başlık ${[...yazi.baslik].length} harf, en çok ${BASLIK_SINIRI} olabilir.`);
  else if (metin.length > YAZI_SINIRI) await uyar(`Yazı ${metin.length} harf, en çok ${YAZI_SINIRI} olabilir.`);
  else {
    await metaYaz(o.env, id, { ...meta, ...yazi, yazilar: {} });
    await kartAc(o, id, "✅ Yazı değişti. Daha önce paylaşılan yerlerde eskisi kalır.");
  }
  return true;
}

/** Mesajdaki video dosyası. GIF de video/mp4 belgesi olarak gelir, o paylaşılacak video değildir. */
export const videosu = (msg) => msg?.video || (!msg?.animation && String(msg?.document?.mime_type || "").startsWith("video/") ? msg.document : null);

/** Botun gönderdiği videoyu Mert geri iletmişse yapay zekâ videosudur; paylaşım yazısı altındaki kopyalanır yazıdır. */
const bottanMi = (msg) => Boolean(msg.forward_origin?.sender_user?.is_bot);
const altYazi = ({ caption = "", caption_entities: bicim }) => {
  const kod = bicim?.find((x) => x.type === "code");
  return kod ? caption.slice(kod.offset, kod.offset + kod.length) : caption;
};

/** Bota atılan videoyu kopyaların arasına alır ve kartını açar. */
export async function videoMesaji(o, msg) {
  const v = videosu(msg);
  const yapay = bottanMi(msg);
  const olmadi = (neden) => ciz(o, ["⚠️ <b>VİDEO ALINAMADI</b>", neden, yapay ? "Botun ürettiği videoyu geri göndermen gerekmez: kopyası 30 gün bende durur, Videolar'dan paylaş." : null], [[yapay ? dugme("🎬 Videolar", "/sosyal videolar") : null, dugme("📲 Sosyal Medya", "/sosyal")].filter(Boolean)]);
  if (v.file_size > INDIRME_SINIRI) return olmadi(`Video ${Math.ceil(v.file_size / 1048576)} MB. Telegram botlara en çok 20 MB'lık dosya verir. Videoyu <b>dosya olarak değil, video olarak</b> gönderirsen Telegram küçültür; yine büyükse kısalt.`);
  const id = `m${msg.message_id}`;
  const yol = (await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "getFile", { file_id: v.file_id }))?.result?.file_path;
  const dosya = yol && (await fetch(`https://api.telegram.org/file/bot${o.env.TELEGRAM_BOT_TOKEN}/${yol}`, { signal: AbortSignal.timeout(25000) }).catch(() => null));
  if (!dosya?.ok) return olmadi("Telegram dosyayı vermedi. Videoyu bir daha gönder.");
  const yazi = yaziCoz(altYazi(msg));
  const meta = { kendi: true, yapay, gercekci: yapay, sha256: v.file_unique_id, ...yazi, baslik: [...yazi.baslik].slice(0, BASLIK_SINIRI).join(""), dikey: v.width ? v.height > v.width : true, en: v.width || 0, boy: v.height || 0, sure: v.duration || 0 };
  if (!(await kopyaAl(o, id, await dosya.arrayBuffer(), meta))) return olmadi("Botun video alanı dolu: sırada bekleyen videolar yer tutuyor. Onları paylaşınca ya da vazgeçince yeniden gönder.");
  await kartAc({ ...o, messageId: null }, id, "📥 Videon hazır. Düğmeye basmadan hiçbir yerde yayınlanmaz.");
  if (!meta.baslik) await yaziIste(o, id);
}
