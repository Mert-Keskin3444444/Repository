// Sosyal medya platformları. Hiçbir şey içe aktarmaz: menü de sosyal medya dosyaları da buradan okur, halka oluşmaz.
export const PLATFORMLAR = {
  tiktok: { ad: "TikTok", simge: "🎵", sinir: 2200 },
  instagram: { ad: "Instagram", simge: "📸", sinir: 2200 },
  youtube: { ad: "YouTube", simge: "▶️", sinir: 4800 },
  facebook: { ad: "Facebook", simge: "📘", sinir: 2200 },
  threads: { ad: "Threads", simge: "🧵", sinir: 480 },
  twitter: { ad: "X", simge: "✖️", sinir: 270 },
  telegram: { ad: "Telegram", simge: "📢", sinir: 1000 }, // video altına en çok 1024 harf
};

/** Videonun Türkçeden başka çıkabildiği diller (dil.js, video/otonom_dil.py). beyan: [gerçekçi video, animasyon] için yapay zekâ cümlesi, izle: Telegram kanalındaki düğme. */
export const SURUMLER = {
  en: { ad: "İngilizce", yone: "İngilizceye", bayrak: "🇬🇧", asil: "English", beyan: ["This video was made with AI.", "This animation was made with AI."], etiket: "aigenerated", izle: "▶️ Watch on YouTube" },
  es: { ad: "İspanyolca", yone: "İspanyolcaya", bayrak: "🇪🇸", asil: "Spanish", beyan: ["Este video fue hecho con IA.", "Esta animación fue hecha con IA."], etiket: "creadoconia", izle: "▶️ Ver en YouTube" },
  de: { ad: "Almanca", yone: "Almancaya", bayrak: "🇩🇪", asil: "German", beyan: ["Dieses Video wurde mit KI erstellt.", "Diese Animation wurde mit KI erstellt."], etiket: "kigeneriert", izle: "▶️ Auf YouTube ansehen" },
};

export const hesapAdi = (h) => `${PLATFORMLAR[h.platform].simge} ${PLATFORMLAR[h.platform].ad} • ${h.ad}`;

/** Asıl YouTube kanalının adı saklanır ki Yayın ekranı her açılışta Google'a sormasın. ts: kanalın bağlı olduğunun görüldüğü an. */
export const anaKanalYaz = (env, { id, ad }) => env.CHAT_MEMORY.put("sosyal_ana", JSON.stringify({ id, ad, ts: Date.now() }));
