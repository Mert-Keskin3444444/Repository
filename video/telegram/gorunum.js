/**
 * Videonun yazıları: altyazı stili (/altyazi), köşedeki kanal imzası (/imza) ve kapak. İlk ikisini video/otonom_altyazi.py, kapağı
 * video/otonom_kapak.py çizer.
 *
 * YouTube, Short kapağını ancak video işlendikten SONRA kabul eder; pod o ana kadar kapanmış olur. Bu yüzden kapak buraya
 * gelir, sohbete gönderilir ve 15 dakikalık zamanlayıcı işlenmesi biten videoya takar. Pod açılmaz.
 */
const ONIZLEME = "https://mert-engine-telegram.itiraf814-ed1.workers.dev/site/altyazi.jpg";
const BEKLEYEN = "kapak_bekleyen"; // [{ videoId, baslik, deneme, ts }]; resim yt_kapak:<videoId> anahtarında
const KAPAK_OMRU = 2 * 86400;
const DENEME_SINIRI = 3;

// Anahtarlar otonom_altyazi.STILLER ile aynıdır (test denetler).
export const ALTYAZILAR = {
  oto: { ad: "🎭 Oto", ne: "videonun duygusuna göre ben seçerim" },
  parlak: { ad: "✨ Parlak", ne: "söylenen kelime ışık saçar" },
  etiket: { ad: "🏷 Etiket", ne: "söylenen kelime renkli kutuda" },
  neon: { ad: "🌌 Neon", ne: "neon tabela gibi yanar" },
  karaoke: { ad: "🎤 Karaoke", ne: "kelimeler okundukça renkle dolar" },
  tek: { ad: "💥 Tek Kelime", ne: "ekranda tek dev kelime" },
  klasik: { ad: "🔤 Klasik", ne: "sade, söylenen kelime renkli" },
  yok: { ad: "🚫 Yazısız", ne: "altyazı olmaz" },
};
export const altyaziMi = (x) => Object.hasOwn(ALTYAZILAR, x);
export const altyaziAdi = (x) => ALTYAZILAR[altyaziMi(x) ? x : "oto"].ad;

const d = (text, callback_data) => ({ text, callback_data });
const MENU = [d("⬅ Video Ayarları", "/video_ayar"), d("🏠 Ana Ekran", "/panel")];

// ───────── Kanal imzası ─────────
const IMZA = "wiz_imza"; // yazı; "-" imzasız; kayıt yoksa otonom_altyazi.IMZA
export const VARSAYILAN_IMZA = "SessizKazanç";
const IMZA_BOYU = 24;
export const IMZA_ISTEMI = "🏷 KANAL İMZASI";
/** Yazı tipinde olmayan harf ve altyazı dosyasını bozacak işaret girmez (otonom_altyazi.imza_yaz ile aynı kural, test denetler). */
export const imzaYaz = (x) => String(x || "").normalize("NFC").replace(/[^0-9A-Za-zÀ-ſ @._&!#+-]+/g, " ").replace(/\s+/g, " ").trim();
/** İşe yazılacak imza: Mert hiç seçmediyse undefined, imzasız dediyse boş. */
export const imzaOku = async (env, kvGet) => {
  const x = await kvGet(env, IMZA);
  return x === null ? undefined : x === "-" ? "" : imzaYaz(x).slice(0, IMZA_BOYU);
};

async function imzaEkrani(o, yeni, not = "") {
  if (yeni !== undefined) await o.env.CHAT_MEMORY.put(IMZA, yeni || "-");
  const imza = yeni ?? (await imzaOku(o.env, o.a.kvGet)) ?? VARSAYILAN_IMZA;
  await o.a.tgRender(
    o.env.TELEGRAM_BOT_TOKEN, o.chatId, o.messageId,
    `${not ? `${not}\n\n` : ""}🏷 KANAL İMZASI: ${imza || "yok"}\n\nVideonun sağ üst köşesinde küçük ve soluk durur. Bundan sonra eklenen videolarda geçerli.`,
    { inline_keyboard: [
      [d("✍️ İmzayı Yaz", "/imza yaz")],
      [...(imza === VARSAYILAN_IMZA ? [] : [d(`↩️ ${VARSAYILAN_IMZA}`, "/imza varsayilan")]), ...(imza ? [d("🚫 İmzasız", "/imza yok")] : [])],
      [d("⬅ Altyazı", "/altyazi"), d("🏠 Ana Ekran", "/panel")],
    ] }
  );
}

async function imzaKomutu(o, istek) {
  if (istek === "yaz") await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text: `${IMZA_ISTEMI}\nVideonun köşesinde görünecek yazıyı bu mesaja yanıt olarak yaz (en çok ${IMZA_BOYU} harf).`, reply_markup: { force_reply: true, input_field_placeholder: "Örn: @SessizKazanç" } });
  else await imzaEkrani(o, { yok: "", varsayilan: VARSAYILAN_IMZA }[istek]);
}

/** İmza isteminin yanıtıysa kaydeder. */
export async function imzaYaniti(o, istem, metin) {
  if (!String(istem || "").startsWith(`${IMZA_ISTEMI}\n`) || metin.startsWith("/")) return false;
  const yeni = imzaYaz(metin);
  if (!yeni) await imzaEkrani(o, undefined, "⚠️ Bu yazıda çizilebilecek harf yok, imza değişmedi.");
  else if (yeni.length > IMZA_BOYU) await imzaEkrani(o, undefined, `⚠️ İmza en çok ${IMZA_BOYU} harf olabilir, seninki ${yeni.length}. Değişmedi.`);
  else await imzaEkrani(o, yeni, "✅ İmza kaydedildi.");
  return true;
}

/** Stil seçme ekranı. komut: seçimi uygulayan komutun başı ("/altyazi" ya da "/is_altyazi <id>"). alt: en alttaki düğme satırları. */
export async function altyaziEkrani(o, secili, komut, ust, ...alt) {
  const tuslar = Object.entries(ALTYAZILAR).map(([k, s]) => d(`${k === secili ? "✅ " : ""}${s.ad}`, `${komut} ${k}`));
  const govde = {
    chat_id: o.chatId,
    text: [ust, "", ...Object.values(ALTYAZILAR).map((s) => `${s.ad}: ${s.ne}`)].join("\n"),
    link_preview_options: { url: ONIZLEME, prefer_large_media: true, show_above_text: true },
    reply_markup: { inline_keyboard: [...Array.from({ length: Math.ceil(tuslar.length / 2) }, (_, i) => tuslar.slice(i * 2, i * 2 + 2)), ...alt] },
  };
  if (o.messageId) {
    const r = await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "editMessageText", { ...govde, message_id: o.messageId });
    if (r?.ok || /not modified/i.test(String(r?.description || ""))) return;
  }
  await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", govde);
}

/** Görünüm komutuysa çalıştırıp true döner. */
export async function gorunumKomutu(cmd, parts, o) {
  if (cmd === "/imza") return imzaKomutu(o, String(parts[1] || "").toLowerCase()).then(() => true);
  if (cmd !== "/altyazi") return false;
  const istek = String(parts[1] || "").toLowerCase();
  if (altyaziMi(istek)) await o.env.CHAT_MEMORY.put("wiz_altyazi", istek);
  const secili = altyaziMi(istek) ? istek : (await o.a.sihirbazAyar(o.env)).altyazi;
  await altyaziEkrani(o, secili, "/altyazi", `🔤 ALTYAZI STİLİ: ${altyaziAdi(secili)}\nBundan sonra eklenen videolarda geçerli. Kuyruktaki bir videonunkini kendi kartından değiştirebilirsin.`, [d("🏷 Kanal İmzası", "/imza")], MENU);
  return true;
}

// ───────── Kapak ─────────
const kapakAnahtari = (id) => `yt_kapak:${id}`;

/** Podun gönderdiği kapağı sohbete yollar; Short ise videonun işlenmesini beklemek üzere saklar. */
export async function kapakGeldi(o, k) {
  const { env } = o;
  const videoId = String(k?.videoId || "");
  if (!/^[\w-]{11}$/.test(videoId) || !k.jpg) return;
  if (k.short) {
    await env.CHAT_MEMORY.put(kapakAnahtari(videoId), k.jpg, { expirationTtl: KAPAK_OMRU });
    const liste = (await o.a.kvGet(env, BEKLEYEN, [], "json")).filter((x) => x.videoId !== videoId);
    await env.CHAT_MEMORY.put(BEKLEYEN, JSON.stringify([...liste, { videoId, baslik: String(k.baslik || "").slice(0, 100), deneme: 0, ts: Date.now() }].slice(-20)));
  }
  const form = new FormData();
  form.append("chat_id", String(o.chatId));
  form.append("caption", `🖼 Kapak: ${String(k.baslik || "").slice(0, 200)}`);
  form.append("disable_notification", "true");
  form.append("photo", new Blob([baytlar(k.jpg)], { type: "image/jpeg" }), "kapak.jpg");
  await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendPhoto`, { method: "POST", body: form, signal: AbortSignal.timeout(15000) }).catch(() => {});
}

const baytlar = (b64) => Uint8Array.from(atob(b64), (h) => h.charCodeAt(0));

async function kapakTak(token, videoId, b64) {
  const r = await fetch(`https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=${videoId}&uploadType=media`, {
    method: "POST",
    signal: AbortSignal.timeout(15000),
    headers: { Authorization: `Bearer ${token}`, "Content-Type": "image/jpeg" },
    body: baytlar(b64),
  }).then((x) => x.json()).catch((h) => ({ error: { message: String(h?.message || h) } }));
  return r?.items?.length ? "" : r?.error?.message || "bilinmeyen hata";
}

/** İşlenmesi biten Short'lara kapağını takar. Takılamazsa nedenini bir kez söyler. */
export async function kapakZamanlayici(o) {
  const { env, a } = o;
  const liste = await a.kvGet(env, BEKLEYEN, [], "json");
  if (!liste.length) return;
  const token = await a.ytAccessToken(env);
  if (!token) return;
  const r = await fetch(`https://www.googleapis.com/youtube/v3/videos?part=processingDetails&id=${liste.map((x) => x.videoId).join(",")}`, {
    signal: AbortSignal.timeout(8000),
    headers: { Authorization: `Bearer ${token}` },
  }).then((x) => x.json()).catch(() => null);
  if (!Array.isArray(r?.items)) return;
  const biten = new Set();
  const hatalar = new Map();
  for (const x of liste) {
    const durum = r.items.find((v) => v.id === x.videoId)?.processingDetails?.processingStatus;
    const eski = Date.now() - x.ts > (KAPAK_OMRU - 3600) * 1000;
    if (!durum && Date.now() - x.ts < 3600000) continue; // yeni yüklenen video listeye geç düşebilir
    if (durum !== "succeeded") {
      if (durum !== "processing" || eski) biten.add(x.videoId); // silinmiş ya da YouTube'un işleyemediği video
      continue;
    }
    const jpg = await a.kvGet(env, kapakAnahtari(x.videoId));
    const hata = jpg ? await kapakTak(token, x.videoId, jpg) : "";
    if (hata) hatalar.set(x.videoId, hata);
    if (!hata || x.deneme + 1 >= DENEME_SINIRI) biten.add(x.videoId);
    if (hata && biten.has(x.videoId)) {
      await a.tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", {
        chat_id: o.chatId,
        text: `🖼 Kapak takılamadı: ${x.baslik}\nYouTube'un yanıtı: ${hata.slice(0, 200)}\n\nYouTube, Short kapağını her kanala açmıyor. Video yayında kalır, yalnız kapağını YouTube seçer. Kapak resmi yukarıda sohbette duruyor.`,
        reply_markup: { inline_keyboard: [[{ text: "📺 YouTube Studio", url: `https://studio.youtube.com/video/${x.videoId}/edit` }]] },
      });
    }
  }
  if (!biten.size && !hatalar.size) return;
  // Bu arada yeni kapak gelmiş olabilir: yazmadan hemen önce yeniden okunur.
  const son = (await a.kvGet(env, BEKLEYEN, [], "json")).filter((x) => !biten.has(x.videoId)).map((x) => (hatalar.has(x.videoId) ? { ...x, deneme: x.deneme + 1 } : x));
  await env.CHAT_MEMORY.put(BEKLEYEN, JSON.stringify(son));
  for (const id of biten) await env.CHAT_MEMORY.delete(kapakAnahtari(id)).catch(() => {});
}
