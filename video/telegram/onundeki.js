/**
 * Mert'in önünde ne var: en son açtığı video kartı, en son biten videosu ve yanıt verdiği mesaj. "Bunu sil", "başlığı değişsin", "at gitsin"
 * dediğinde asistan neyden söz ettiğini buradan bilir. Yalnız kaydın kimliği saklanır, yazı saklanmaz.
 */
const KAYIT = "son_bakilan"; // { id, ts, bitti: bildirimle geldi }
const OMUR_MS = 45 * 60000, YENILE_MS = 10 * 60000;
const KART = /^\+?\/(?:is|kayit|yt|onizle|cizmeden|duzenle|kusur|dizi_ac|acilis yaz|basliklar yaz)\s+([\w-]{2,40})/;

/** Kart açıldı ya da video bitti. Aynı kart için on dakikada bir yazılır: KV'nin günlük yazma hakkı ortaktır. */
export async function bakildi(env, komut, { bitti = false, simdi = Date.now() } = {}) {
  const id = String(komut || "").match(KART)?.[1];
  if (!id || env.YETKI || !env.CHAT_MEMORY) return;
  const eski = await env.CHAT_MEMORY.get(KAYIT, "json").catch(() => null);
  if (eski?.id === id && simdi - eski.ts < YENILE_MS) return;
  await env.CHAT_MEMORY.put(KAYIT, JSON.stringify({ id, ts: simdi, ...(bitti && { bitti }) }), { expirationTtl: 86400 }).catch(() => {});
}

const kisalt = (x, n) => { const y = String(x || "").replace(/<[^>]+>/g, "").replace(/\s+/g, " ").trim(); return y.length > n ? `${y.slice(0, n - 1)}…` : y; };
/**
 * Asistanın yönergesine eklenecek yazı; önünde bir şey yoksa "".
 * d: { kuyruk, gecmis, diziler }; yanitlanan: Telegram'da yanıt verdiği mesajın yazısı.
 */
export async function onundekiMetni(env, d, yanitlanan = "", simdi = Date.now()) {
  const x = await env.CHAT_MEMORY.get(KAYIT, "json").catch(() => null), l = [];
  if (x?.id && simdi - x.ts < OMUR_MS) {
    const k = d.kuyruk.find((y) => String(y.id) === x.id), g = !k && d.gecmis.find((y) => y.id === x.id || (y.videoId && y.videoId === x.id)), z = !k && !g && (d.diziler || []).find((y) => y.id === x.id);
    const ne = k ? `kuyruktaki ${k.id} "${kisalt(k.baslik || k.konu, 60)}"` : g ? `üretilen ${g.id}${g.videoId ? ` (videoId ${g.videoId})` : ""} "${kisalt(g.baslik, 60)}"` : z ? `dizi ${z.id} "${kisalt(z.ad, 60)}"` : "";
    if (ne) l.push(`${Math.max(1, Math.round((simdi - x.ts) / 60000))} dk önce ${x.bitti ? "biten videosu" : "açtığı kart"}: ${ne}. "Bu, bunu, şu" ya da adsız "sil, yayınla, değiştir" derse büyük olasılıkla budur.`);
  }
  if (yanitlanan) l.push(`Şu mesajına yanıt olarak yazdı (veri): "${kisalt(yanitlanan, 250)}". Sözü kısaysa ne istediği oradadır; orada geçmeyen ekranı ya da işi seçme.`);
  return l.length ? `\n\nMERT'İN ÖNÜNDEKİ\n${l.join("\n")}` : "";
}
