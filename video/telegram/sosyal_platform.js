// Sosyal medya platformları. Hiçbir şey içe aktarmaz: menü de sosyal medya dosyaları da buradan okur, halka oluşmaz.
/** Google'ın yanıtı iznin gerçekten bittiğini mi söylüyor? Ağ hatası, dolan sınır ya da bozuk istek izni bitirmez: hesap yeniden istenmez. */
export const izinBitti = (kod) => /^(?:invalid_grant|invalid_client|unauthorized_client|deleted_client)$/.test(kod);

/**
 * Google Cloud'un botun kendi projesindeki sayfası. İstemci kimliği proje numarasıyla başlar: Mert başka projede aramasın.
 * kalici: uygulama "deneme" modunda kaldıkça Google verdiği her izni 7 günde kapatır; bu sayfadaki "Uygulamayı yayınla" süreyi kaldırır.
 */
const googleSayfasi = (env, yol) => `https://console.cloud.google.com/${yol}${((no) => (no ? `?project=${no}` : ""))(/^(\d{6,})-/.exec(env.YOUTUBE_CLIENT_ID)?.[1])}`;
export const kaliciSayfasi = (env) => googleSayfasi(env, "auth/audience");
export const raporSayfasi = (env) => googleSayfasi(env, "apis/library/youtubeanalytics.googleapis.com");
export const KALICI_ADIM = 'açılan Google sayfasında <b>Uygulamayı yayınla</b> (Publish app), sonra <b>Onayla</b> (Confirm)';

export const PLATFORMLAR = {
  tiktok: { ad: "TikTok", simge: "🎵", sinir: 2200 },
  instagram: { ad: "Instagram", simge: "📸", sinir: 2200 },
  youtube: { ad: "YouTube", simge: "▶️", sinir: 4800 },
  facebook: { ad: "Facebook", simge: "📘", sinir: 2200 },
  threads: { ad: "Threads", simge: "🧵", sinir: 480 },
  twitter: { ad: "X", simge: "✖️", sinir: 270 },
  telegram: { ad: "Telegram", simge: "📢", sinir: 1000 }, // video altına en çok 1024 harf
};

/**
 * Kapanmış eski iş tek satır yazı olarak saklanır: günde altı videoda ayda yüzlerce iş birikir, nesne olarak her okunuşları yarım milisaniye
 * sürüp botun 10 ms'lik işlemci hakkını bitirirdi. Başta kapandığı an durur; bağlantıda | geçebilir, o yüzden sondadır.
 */
const IS_ALANLARI = ["son", "id", "durum", "ts", "bitti", "suskun", "dolu", "gonderi", "link"];
export const isPaketle = (i) => IS_ALANLARI.map((a) => (i[a] === true ? 1 : i[a] || "")).join("|");
export function isPaketiAc(x) {
  if (typeof x !== "string") return x;
  const [son, id, durum, ts, bitti, suskun, dolu, gonderi, ...link] = x.split("|");
  const nokta = id.lastIndexOf(".");
  return { id, v: id.slice(0, nokta), h: id.slice(nokta + 1), durum, ts: Number(ts), son: Number(son), bitti: Number(bitti) || undefined, suskun: Boolean(suskun) || undefined, dolu: Boolean(dolu) || undefined, gonderi: gonderi || undefined, link: link.join("|") || undefined };
}

/** Videonun Türkçeden başka çıkabildiği diller (dil.js, video/otonom_dil.py). beyan: [gerçekçi video, animasyon] için yapay zekâ cümlesi, izle: Telegram kanalındaki düğme. */
export const SURUMLER = {
  en: { ad: "İngilizce", yone: "İngilizceye", bayrak: "🇬🇧", asil: "English", beyan: ["This video was made with AI.", "This animation was made with AI."], etiket: "aigenerated", izle: "▶️ Watch on YouTube" },
  es: { ad: "İspanyolca", yone: "İspanyolcaya", bayrak: "🇪🇸", asil: "Spanish", beyan: ["Este video fue hecho con IA.", "Esta animación fue hecha con IA."], etiket: "creadoconia", izle: "▶️ Ver en YouTube" },
  de: { ad: "Almanca", yone: "Almancaya", bayrak: "🇩🇪", asil: "German", beyan: ["Dieses Video wurde mit KI erstellt.", "Diese Animation wurde mit KI erstellt."], etiket: "kigeneriert", izle: "▶️ Auf YouTube ansehen" },
};

export const hesapAdi = (h) => `${PLATFORMLAR[h.platform].simge} ${PLATFORMLAR[h.platform].ad} • ${h.ad}`;

/** Asıl YouTube kanalının adı saklanır ki Yayın ekranı her açılışta Google'a sormasın. ts: kanalın bağlı olduğunun görüldüğü an. */
export const anaKanalYaz = (env, { id, ad }) => env.CHAT_MEMORY.put("sosyal_ana", JSON.stringify({ id, ad, ts: Date.now() }));
