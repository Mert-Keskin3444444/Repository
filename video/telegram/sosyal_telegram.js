/**
 * Mert'in Telegram kanalı ya da grubu da bir hesaptır: YouTube'da herkese açılan video oraya da düşer. Aracı, anahtar ve ücret yoktur, bot
 * doğrudan yazar (core.telegram.org/bots/api, 29 Aralık 2026'da okundu).
 *
 * Bağlama: klavyedeki düğme kanalı seçtirir (request_chat), Telegram botu yönetici yapar ve kimliği "chat_shared" mesajıyla yollar;
 * olmazsa kanaldan iletilen mesajdan tanınır. Kanala giden yazı videonun başlığından, açıklamasından ve etiketlerinden sıfırdan kurulur:
 * Mert'in sohbetindeki hiçbir mesaj kopyalanmaz.
 */
import { YuklemeHatasi } from "./buffer.js";
import { ALT_KLAVYE, e, kisa } from "./panel.js";
import { hazirYazi, paylasAdresi, telegramaYukle, TELEGRAM_SINIRI } from "./paylas.js";
import { PLATFORMLAR } from "./sosyal_platform.js";

const VAZGEC = "⬅ Kanal Seçmekten Vazgeç";
const BEKLER = "sosyal_kanal_istem"; // bağlama ekranı açıldı: iletilen kanal mesajı bağlama sayılır, klavye geri konacak
const tg = (o, metod, veri) => o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, metod, veri);

// ───────── Bağlama ─────────
/** Telegram, düğmede sayılan izinleri kanalı seçen kişide arar ve bota verir: yönetici ekleyemeyeceği kanal listede çıkmaz. */
const izinler = (verilen) => ({
  ...Object.fromEntries("is_anonymous can_manage_chat can_delete_messages can_manage_video_chats can_restrict_members can_promote_members can_change_info can_invite_users can_post_stories can_edit_stories can_delete_stories can_send_welcome_messages".split(" ").map((x) => [x, false])),
  ...Object.fromEntries(verilen.map((x) => [x, true])),
});
const sec = (text, no, kanal) => {
  const bot = ["can_manage_chat", ...(kanal ? ["can_post_messages"] : [])];
  return { text, request_chat: { request_id: no, chat_is_channel: kanal, user_administrator_rights: izinler([...bot, "can_promote_members", "can_invite_users"]), bot_administrator_rights: izinler(bot) } };
};

export async function kanalIste(o) {
  await o.env.CHAT_MEMORY.put(BEKLER, "1", { expirationTtl: 86400 });
  await tg(o, "sendMessage", {
    chat_id: o.chatId,
    parse_mode: "HTML",
    text: [
      "📢 <b>TELEGRAM KANALINI BAĞLA</b>",
      "",
      "<b>1.</b> Alttaki <b>📢 Kanalımı Seç</b> düğmesine bas, kanalını seç.",
      "<b>2.</b> Telegram botu yönetici yapmak ister, kabul et.",
      "",
      "Hepsi bu. YouTube'da herkese açılan her video kanalına da kendiliğinden düşer.",
      "",
      "Kanalın yoksa Telegram'da kalem simgesine, sonra Yeni Kanal'a bas. Düğmeyle olmazsa botu kanalına yönetici yap ve kanaldan bir mesajı bana ilet.",
    ].join("\n"),
    reply_markup: { keyboard: [[sec("📢 Kanalımı Seç", 1, true), sec("👥 Grubumu Seç", 2, false)], [{ text: VAZGEC }]], resize_keyboard: true, one_time_keyboard: true },
  });
}

/** Seçim düğmelerinin yerine olağan alt klavyeyi koyar. */
async function klavyeyiKoy(o, text) {
  await o.env.CHAT_MEMORY.delete(BEKLER);
  await tg(o, "sendMessage", { chat_id: o.chatId, text, reply_markup: ALT_KLAVYE });
}

export async function kanalVazgec(o, metin) {
  if (metin !== VAZGEC) return false;
  await klavyeyiKoy(o, "Tamam, kanal bağlanmadı.");
  return true;
}
/** dugmeyle: seçim düğmesine basıldı, klavye her durumda değişir. */
export const kanalSecildi = async (o, dugmeyle) => (dugmeyle || (await o.env.CHAT_MEMORY.get(BEKLER))) && klavyeyiKoy(o, "👍 Aldım, deniyorum.");

/** Bağlama beklerken kanaldan iletilen mesajın kanalı; başka mesajda boş. */
export const iletilenKanal = async (o, msg) => (msg?.forward_origin?.type === "channel" && (await o.env.CHAT_MEMORY.get(BEKLER)) ? String(msg.forward_origin.chat.id) : "");

/** Kanalın ya da grubun kimliği, adı, üyesi ve botun neden yazamadığı (neden; yazabiliyorsa boş). Telegram yanıt vermediyse null. */
export async function kanalBilgisi(o, kanal) {
  const sor = (metod, ek) => tg(o, metod, { chat_id: kanal, ...ek }).catch(() => null);
  const [sohbet, botu, uye] = await Promise.all([sor("getChat"), sor("getChatMember", { user_id: Number(String(o.env.TELEGRAM_BOT_TOKEN).split(":")[0]) }), sor("getChatMemberCount")]);
  const tasindi = [sohbet, botu].find((r) => r?.parameters?.migrate_to_chat_id); // yöneticisi değişen küçük grup büyük gruba dönüşür, kimliği değişir
  if (tasindi) return kanalBilgisi(o, String(tasindi.parameters.migrate_to_chat_id));
  if ([sohbet, botu].some((r) => !r?.ok && !(r?.error_code >= 400 && r.error_code < 500 && r.error_code !== 429))) return null;
  const c = sohbet.result, b = botu.result;
  const yok = !c || !b || ["left", "kicked"].includes(b.status);
  const yonetici = ["administrator", "creator"].includes(b?.status);
  const yazar = c?.type === "channel" ? yonetici && b.can_post_messages : yonetici || (b?.status === "restricted" ? b.can_send_videos : c?.permissions?.can_send_videos !== false);
  return {
    kanal,
    ...(c && { ad: kisa(c.title, 40), kullanici: c.username || "", link: c.username ? `https://t.me/${c.username}` : "", grup: c.type !== "channel" }),
    ...(uye?.ok && { uye: uye.result }),
    neden: yok ? "bot orada değil, çıkarılmış olabilir" : yazar ? "" : "botun orada paylaşma izni yok",
  };
}

// ───────── Gönderme ─────────
const YAZAMIYOR = /chat not found|not enough rights|have no rights|administrator rights|not a member|was kicked|was deactivated|CHAT_\w+_(?:FORBIDDEN|REQUIRED)/i;

/** Yazı ve altındaki YouTube düğmesi. */
function mesaji(meta, youtube) {
  const yazi = hazirYazi(meta, PLATFORMLAR.telegram.sinir);
  const adi = yazi.startsWith(meta.baslik) ? meta.baslik : "";
  const duz = adi ? `<b>${e(adi)}</b>${e(yazi.slice(adi.length))}` : e(yazi);
  return { yazi: duz, dugme: youtube && { inline_keyboard: [[{ text: meta.dil === "en" ? "▶️ Watch on YouTube" : "▶️ YouTube'da İzle", url: youtube }]] } };
}

/**
 * Videoyu kanala koyar. Dosya Telegram'ın bota verdiği sınırdan büyükse YouTube bağlantısı büyük önizlemeyle gider.
 * Döner: { link } ya da { hata: YuklemeHatasi, yazamiyor?, tasindi?: grubun yeni kimliği, belirsiz?: gitmiş olabilir }.
 */
export async function kanalaKoy(o, h, v, meta, youtube) {
  const { yazi, dugme } = mesaji(meta, youtube);
  const ortak = { chat_id: h.kanal, parse_mode: "HTML" };
  const kesinMi = (r) => r?.ok || (r?.error_code >= 400 && r.error_code < 500);
  let r;
  if (meta.boyut <= TELEGRAM_SINIRI) {
    const alanlar = { ...ortak, caption: yazi, width: meta.en, height: meta.boy, duration: Math.round(meta.sure), supports_streaming: true, ...(dugme && { reply_markup: JSON.stringify(dugme) }) };
    const yolla = (ek) => telegramaYukle(o.env, v, meta, { ...alanlar, ...ek });
    r = await yolla(meta.kapak_an >= 0 ? { cover: await paylasAdresi(o.env, v, "kapak.jpg") } : {});
    if (r.error_code === 400 && meta.kapak_an >= 0 && !YAZAMIYOR.test(r.description) && !r.parameters) r = await yolla({}); // kapağı alamadıysa kapaksız
    if (!kesinMi(r) && !r.tam) return { hata: new YuklemeHatasi("video Telegram'a yüklenirken bağlantı koptu") }; // dosya bitmeden kopan yükleme yayınlanmaz
  } else if (youtube) {
    r = await tg(o, "sendMessage", { ...ortak, text: yazi, link_preview_options: { url: youtube, prefer_large_media: true, show_above_text: true }, reply_markup: dugme }).catch(() => null);
  } else return { hata: new YuklemeHatasi("video 50 MB'tan büyük, Telegram botlardan daha büyüğünü almaz", { kalici: true }) };
  if (r?.ok) {
    const { message_id: no, chat } = r.result;
    const uzun = String(h.kanal).match(/^-100(\d+)$/)?.[1];
    return { link: chat?.username ? `https://t.me/${chat.username}/${no}` : uzun ? `https://t.me/c/${uzun}/${no}` : "" };
  }
  if (!kesinMi(r)) return { belirsiz: true, hata: new YuklemeHatasi("Telegram yanıt vermedi, video gitmiş olabilir. Orada görmüyorsan Yeniden Dene'ye bas", { kalici: true }) };
  if (r.parameters?.migrate_to_chat_id) return { tasindi: String(r.parameters.migrate_to_chat_id), hata: new YuklemeHatasi("grup taşındı, yeni yerine gönderilecek") };
  if (r.error_code === 429) return { hata: new YuklemeHatasi("Telegram'ın istek sınırı doldu", { bekle: r.parameters?.retry_after || 60 }) };
  if (r.error_code === 403 || YAZAMIYOR.test(r.description)) return { yazamiyor: true };
  return { hata: new YuklemeHatasi(`Telegram kabul etmedi: ${r.description}`) };
}
