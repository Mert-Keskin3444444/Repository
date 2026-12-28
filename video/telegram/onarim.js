/**
 * Botun kendini denemesi. Yeni sürüm yayınlanınca tools/onarim/yayinla.mjs bu uçtan canlı botun ekranlarını açtırır;
 * biri kırıksa önceki sürüme döner. Deneme sohbete mesaj atmaz, kayda yazmaz, para harcatan hiçbir şeye dokunmaz.
 */

/** Yalnız okuyan ekranlar. "/" ile başlayan düğme, ötekiler Mert'in yazdığı mesaj gibi işlenir. */
export const DENENEN_EKRANLAR = ["/panel", "/kat_video", "/uret_sihirbaz", "/kuyruk", "/gecmis", "/onaylar", "/otofabrika", "/ayarlar", "/video_ayar", "/yardim", "kuyruk"];
const ETIKETLER = new Set(["b", "i", "u", "s", "a", "code", "pre", "blockquote", "tg"]);

async function ozet(metin) {
  const h = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(metin));
  return [...new Uint8Array(h)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

/** Telegram'ın reddedeceği ya da içi bozuk mesajın kusuru, sağlamsa "". Mesajın kendisi yazılmaz: yayın günlüğü herkese açık. */
export function ekranKusuru(m) {
  const metin = String(m.text || "");
  if (!metin.trim()) return "boş mesaj";
  if (metin.length > 4096) return "4096 harften uzun mesaj";
  if (/\bundefined\b|\bNaN\b|\[object /.test(metin)) return "metinde undefined, NaN ya da [object";
  if (m.parse_mode === "HTML") {
    const acik = [];
    for (const [, kapat, ad] of metin.matchAll(/<(\/?)([a-z]+)[^>]*>/g)) {
      if (!ETIKETLER.has(ad)) return `izinsiz etiket <${ad}>`;
      if (!kapat) acik.push(ad);
      else if (acik.pop() !== ad) return `yanlış kapanan etiket </${ad}>`;
    }
    if (acik.length) return `kapanmayan etiket <${acik.at(-1)}>`;
    if (/<(?!\/?[a-z])/.test(metin)) return "kaçırılmamış < işareti";
  }
  for (const d of (m.reply_markup?.inline_keyboard || []).flat()) {
    if (!d?.text) return "yazısız düğme";
    if (d.callback_data && new TextEncoder().encode(d.callback_data).length > 64) return "64 baytı aşan düğme";
  }
  return "";
}

/** Ekranı canlı kayıtla açar; mesajlar Telegram'a gitmez, kayıt değişmez. */
async function ekranDene(env, isle, ekran) {
  const mesajlar = [];
  const kv = env.CHAT_MEMORY;
  const denemeEnv = {
    ...env,
    YAZAR: undefined,
    AI: undefined,
    CHAT_MEMORY: { get: (ad, tur) => kv.get(ad, tur), put: async () => {}, delete: async () => {} },
    TELEGRAM_BOT_TOKEN: async (metod, veri) => {
      if (veri?.text) mesajlar.push(veri);
      return { ok: true, result: { message_id: 1 } };
    },
  };
  const id = Number(env.TELEGRAM_USER_ID);
  const chat = { id }, from = { id };
  await isle(denemeEnv, ekran.startsWith("/") ? { callback_query: { data: ekran, from, message: { message_id: 1, chat } } } : { message: { text: ekran, from, chat } });
  if (!mesajlar.length) return "ekran hiç mesaj göndermedi";
  // Dış bağlantı kopukluğu sürümün kusuru değildir: eski sürüme dönmek onu düzeltmez.
  const hata = mesajlar.map((m) => String(m.text)).find((t) => /^Hata:/.test(t) && !/bağlantı kurulamadı/.test(t));
  return hata ? hata.slice(0, 200) : mesajlar.map(ekranKusuru).find(Boolean) || "";
}

/** Yalnız yayın işinin bildiği anahtarla açılır: botta anahtarın kendisi değil özeti durur (ONARIM_OZET). isle: guncellemeIsle. */
export async function onarimIstegi(request, env, isle) {
  const url = new URL(request.url);
  if (!url.pathname.startsWith("/onarim/")) return null;
  if (!env.ONARIM_OZET || (await ozet(request.headers.get("x-onarim") || "")) !== env.ONARIM_OZET) return new Response("unauthorized", { status: 401 });
  if (url.pathname !== "/onarim/deneme") return new Response("", { status: 404 });
  const surum = env.SURUM || "";
  const ekran = url.searchParams.get("ekran");
  if (!ekran) return Response.json({ surum, ekranlar: DENENEN_EKRANLAR });
  if (!DENENEN_EKRANLAR.includes(ekran)) return new Response("", { status: 404 });
  const hata = await ekranDene(env, isle, ekran).catch((h) => String(h?.message || h).slice(0, 200));
  return Response.json({ surum, ekran, hata });
}
