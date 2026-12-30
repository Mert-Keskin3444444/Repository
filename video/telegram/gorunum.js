/**
 * Videonun yazıları: altyazı stili (/altyazi), köşedeki kanal imzası (/imza) ve kapak. İlk ikisini video/otonom_altyazi.py, kapağı
 * video/otonom_kapak.py çizer.
 *
 * YouTube, Short kapağını ancak video işlendikten SONRA kabul eder; pod o ana kadar kapanmış olur. Bu yüzden kapak buraya
 * gelir, sohbete gönderilir ve 15 dakikalık zamanlayıcı işlenmesi biten videoya takar. Pod açılmaz.
 */
import { baytlar } from "./kv.js";
import { resimAdresi } from "./site_imza.js";

const ONIZLEME = "altyazi.jpg";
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
export const ABONE = "wiz_abone"; // "1": videonun sonunda "Abone Ol" etiketi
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

async function imzaEkrani(o, yeni, not = "", aboneYeni) {
  if (yeni !== undefined) await o.env.CHAT_MEMORY.put(IMZA, yeni || "-");
  const imza = yeni ?? (await imzaOku(o.env, o.a.kvGet)) ?? VARSAYILAN_IMZA;
  if (aboneYeni !== undefined) await o.env.CHAT_MEMORY.put(ABONE, aboneYeni ? "1" : "");
  const abone = aboneYeni ?? Boolean(await o.a.kvGet(o.env, ABONE));
  await o.a.tgRender(
    o.env.TELEGRAM_BOT_TOKEN, o.chatId, o.messageId,
    `${not ? `${not}\n\n` : ""}🏷 KANAL İMZASI: ${imza || "yok"}\n\nVideonun sağ üst köşesinde küçük ve soluk durur.\n\n🔔 Sonda Abone Ol: ${abone ? "açık" : "kapalı"}\nSon iki saniyede üstte kırmızı bir "ABONE OL" etiketi belirir; 8 saniyeden kısa videoda çıkmaz.\n\nİkisi de bundan sonra eklenen videolarda geçerli.`,
    { inline_keyboard: [
      [d("✍️ İmzayı Yaz", "/imza yaz")],
      [...(imza === VARSAYILAN_IMZA ? [] : [d(`↩️ ${VARSAYILAN_IMZA}`, "/imza varsayilan")]), ...(imza ? [d("🚫 İmzasız", "/imza yok")] : [])],
      [abone ? d("🔕 Abone Ol Etiketini Kapat", "/imza abone kapat") : d("🔔 Sonda Abone Ol Göster", "/imza abone ac")],
      [d("⬅ Altyazı", "/altyazi"), d("🏠 Ana Ekran", "/panel")],
    ] }
  );
}

async function imzaKomutu(o, istek, deger) {
  if (istek === "yaz") await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text: `${IMZA_ISTEMI}\nVideonun köşesinde görünecek yazıyı bu mesaja yanıt olarak yaz (en çok ${IMZA_BOYU} harf).`, reply_markup: { force_reply: true, input_field_placeholder: "Örn: @SessizKazanç" } });
  else if (istek === "abone") await imzaEkrani(o, undefined, "", { ac: true, kapat: false }[deger]);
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
    link_preview_options: { url: await resimAdresi(o.env, ONIZLEME), prefer_large_media: true, show_above_text: true },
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
  if (cmd === "/imza") return imzaKomutu(o, ...[parts[1], parts[2]].map((x) => String(x || "").toLowerCase())).then(() => true);
  if (cmd === "/kapak_sec") {
    if (/^[\w-]{11}$/.test(parts[1] || "")) await kapakSec(o, parts[1], /^[1-3]$/.test(parts[2] || "") ? Number(parts[2]) : 0);
    else await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text: "🖼 Kapağı, video yayınlanınca gelen kapak resminin altındaki numaralardan seçersin.", reply_markup: { inline_keyboard: [[d("📺 YouTube Videolarım", "+/videolar"), d("🏠 Ana Ekran", "+/panel")]] } });
    return true;
  }
  if (cmd !== "/altyazi") return false;
  const istek = String(parts[1] || "").toLowerCase();
  if (altyaziMi(istek)) await o.env.CHAT_MEMORY.put("wiz_altyazi", istek);
  const secili = altyaziMi(istek) ? istek : (await o.a.sihirbazAyar(o.env)).altyazi;
  await altyaziEkrani(o, secili, "/altyazi", `🔤 ALTYAZI STİLİ: ${altyaziAdi(secili)}\nBundan sonra eklenen videolarda geçerli. Kuyruktaki bir videonunkini kendi kartından değiştirebilirsin.`, [d("🏷 Kanal İmzası", "/imza")], MENU);
  return true;
}

// ───────── Kapak ─────────
const kapakAnahtari = (id) => `yt_kapak:${id}`;
const secenekAnahtari = (id) => `yt_kapaklar:${id}`; // "short|başlık|kapak 1|kapak 2|kapak 3"; kapaklar base64. JSON değil: ayrıştırması düğmenin işlemci hakkından yer
const secimTuslari = (id, n, secili) => [Array.from({ length: n }, (_, i) => d(`${i === secili ? "✅ " : ""}${i + 1}`, `+/kapak_sec ${id} ${i + 1}`))];

/** Kapak, işlenmesi bitince Short'a takılmak üzere saklanır. */
async function kapakBeklet(o, videoId, baslik, jpg) {
  const { env } = o;
  await env.CHAT_MEMORY.put(kapakAnahtari(videoId), jpg, { expirationTtl: KAPAK_OMRU });
  const liste = (await o.a.kvGet(env, BEKLEYEN, [], "json")).filter((x) => x.videoId !== videoId);
  await env.CHAT_MEMORY.put(BEKLEYEN, JSON.stringify([...liste, { videoId, baslik: String(baslik || "").slice(0, 100), deneme: 0, ts: Date.now() }].slice(-20)));
}

/** Podun gönderdiği kapağı sohbete yollar; Short ise videonun işlenmesini beklemek üzere saklar. */
export async function kapakGeldi(o, k) {
  const { env } = o;
  const videoId = String(k?.videoId || "");
  if (!/^[\w-]{11}$/.test(videoId) || !k.jpg) return;
  if (k.short) await kapakBeklet(o, videoId, k.baslik, k.jpg);
  const oteki = k.pano && Array.isArray(k.oteki) ? k.oteki.filter(Boolean).slice(0, 2) : [];
  if (oteki.length) await env.CHAT_MEMORY.put(secenekAnahtari(videoId), [k.short ? "short" : "", String(k.baslik || "").slice(0, 100).replaceAll("|", " "), k.jpg, ...oteki].join("|"), { expirationTtl: KAPAK_OMRU });
  const form = new FormData();
  form.append("chat_id", String(o.chatId));
  form.append("caption", `🖼 Kapak: ${String(k.baslik || "").slice(0, 200)}${oteki.length ? "\n1 numarayı seçtim. Başkasını beğendiysen numarasına dokun, YouTube'da o görünür." : ""}`);
  if (oteki.length) form.append("reply_markup", JSON.stringify({ inline_keyboard: secimTuslari(videoId, 1 + oteki.length, 0) }));
  form.append("disable_notification", "true");
  form.append("photo", new Blob([baytlar(oteki.length ? k.pano : k.jpg)], { type: "image/jpeg" }), "kapak.jpg");
  await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendPhoto`, { method: "POST", body: form, signal: AbortSignal.timeout(15000) }).catch(() => {});
}

async function kapakTak(token, videoId, b64) {
  const r = await fetch(`https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=${videoId}&uploadType=media`, {
    method: "POST",
    signal: AbortSignal.timeout(15000),
    headers: { Authorization: `Bearer ${token}`, "Content-Type": "image/jpeg" },
    body: baytlar(b64),
  }).then((x) => x.json()).catch((h) => ({ error: { message: String(h?.message || h) } }));
  return r?.items?.length ? "" : r?.error?.message || "bilinmeyen hata";
}

/** "/kapak_sec <video> <numara>": gösterilen kapaklardan birini takar. Short daha işleniyorsa işlenince takılır. no 0: numara yazılmadı, sorulur. */
export async function kapakSec(o, videoId, no) {
  const { env, a } = o, de = (text, tuslar) => a.tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text, reply_markup: { inline_keyboard: [...(tuslar || []), [d("🎬 Videoyu Aç", `+/yt ${videoId}`), d("🏠 Ana Ekran", "+/panel")]] } });
  const [short, baslik, ...kapaklar] = String((await a.kvGet(env, secenekAnahtari(videoId))) || "").split("|"), jpg = kapaklar[no - 1];
  if (!no && kapaklar.length) return de("🖼 Hangi kapak takılsın? Numarasına dokun.", secimTuslari(videoId, kapaklar.length, -1));
  if (!jpg) return de("⚠️ Bu videonun kapakları artık saklanmıyor. Kapağı YouTube Studio'dan değiştirebilirsin.");
  const tuslar = secimTuslari(videoId, kapaklar.length, no - 1);
  const oteki = (await a.kopyaKapagi?.(o, videoId, jpg, no)) || "";
  const isleniyor = short && (await a.kvGet(env, BEKLEYEN, [], "json")).some((x) => x.videoId === videoId);
  if (isleniyor) {
    await kapakBeklet(o, videoId, baslik, jpg);
    return de(`✅ ${no}. kapağı seçtin. YouTube videoyu işleyince takacağım.${oteki}`, tuslar);
  }
  const token = await a.ytAccessToken(env);
  const hata = token ? await kapakTak(token, videoId, jpg) : "YouTube bağlantısı yenilenemedi";
  await de(hata ? `❌ ${no}. kapak takılamadı: ${hata.slice(0, 200)}${oteki && "\nÖteki hesaplara yine de bu kapak gider."}` : `✅ ${no}. kapak takıldı. YouTube'da görünmesi birkaç dakika sürebilir.${oteki}`, tuslar);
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
