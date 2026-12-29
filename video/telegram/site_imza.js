/**
 * Sitenin adresi ve imzaları. Başka dosyadan bir şey almaz: tarz.js ve keyler.js gibi erken yüklenen dosyalar da kullanır.
 */
export const SITE_ADRESI = "https://mert-engine-telegram.itiraf814-ed1.workers.dev/site/";
export const BAGLANTI_SN = 600;

export const simdiSn = () => Math.floor(Date.now() / 1000);
export async function hmac(anahtar, metin) {
  const enc = new TextEncoder();
  const k = await crypto.subtle.importKey("raw", typeof anahtar === "string" ? enc.encode(anahtar) : anahtar, { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  return new Uint8Array(await crypto.subtle.sign("HMAC", k, enc.encode(metin)));
}
export const hex = (b) => [...b].map((x) => x.toString(16).padStart(2, "0")).join("");
export const imza = async (env, tur, metin) => hex(await hmac(env.TELEGRAM_BOT_TOKEN, `mert-site-${tur}:${metin}`));

/**
 * 10 dakika geçerli, tek kullanımlık giriş adresi. Kod # işaretinden sonradır: sunucu kaydına ve önizlemeye düşmez.
 * kisi: key'le giren kişinin Telegram numarası; verilmezse bağlantı kurucunundur.
 */
export async function girisBaglantisi(env, kisi = "") {
  const govde = `${simdiSn() + BAGLANTI_SN}.${hex(crypto.getRandomValues(new Uint8Array(12)))}${kisi ? `.${kisi}` : ""}`;
  return `${SITE_ADRESI}#giris=${govde}.${await imza(env, "giris", govde)}`;
}

/** Bot mesajındaki örnek resmin adresi. Resmi Telegram'ın sunucusu indirir, oturumu yoktur: dosyayı imza açar. Resim değişirse surum artar, Telegram eskisini saklıyor. */
export const resimImzasi = async (env, dosya) => (await imza(env, "resim", dosya)).slice(0, 32);
/** Denemede ve sitede bot anahtarının yerinde mesajı yakalayan işlev durur: orada resim indirilmez, adres imzasız kalır. */
export const resimAdresi = async (env, dosya, surum = 1) => `${SITE_ADRESI}${dosya}?i=${typeof env.TELEGRAM_BOT_TOKEN === "string" ? await resimImzasi(env, dosya) : ""}&${surum}`;
