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

export const hesapAdi = (h) => `${PLATFORMLAR[h.platform].simge} ${PLATFORMLAR[h.platform].ad} • ${h.ad}`;

/** Asıl YouTube kanalının adı saklanır ki Yayın ekranı her açılışta Google'a sormasın. ts: kanalın bağlı olduğunun görüldüğü an. */
export const anaKanalYaz = (env, { id, ad }) => env.CHAT_MEMORY.put("sosyal_ana", JSON.stringify({ id, ad, ts: Date.now() }));
