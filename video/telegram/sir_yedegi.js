/**
 * Botun gizli değerlerinin (Telegram, RunPod, Groq, YouTube, GitHub anahtarları) mühürlü yedeği. Worker Cloudflare'den silinirse gizli değerleri
 * de gider, yeniden yayınlanan bot anahtarsız doğar ve Mert'i duymaz. Yedek KV'de durur, KV worker'la silinmez.
 *
 * Bot yalnız mühürler, açamaz: YEDEK_ANAHTAR açık anahtardır. Açan özel anahtar CLOUDFLARE_API_TOKEN'dan türetilir, onu yalnız GitHub'daki
 * yayın işi bilir (tools/onarim/sir.mjs). KV'yi ya da /onarim/sir yanıtını gören biri şifreli yazıdan başka şey görmez.
 */
const KAYIT = "anahtar_yedegi"; // adında "anahtar" geçen kayıt kasete ve yamaya girmez (kaset.js GIZLI_KAYIT)
const YAYIN_DEGERLERI = ["SURUM", "ONARIM_OZET", "YEDEK_ANAHTAR"]; // her yayında yeniden verilir
const P256 = { name: "ECDH", namedCurve: "P-256" };
const b64 = (b) => btoa(String.fromCharCode(...new Uint8Array(b)));
const bayt = (metin) => new TextEncoder().encode(metin);

/** Değerler ya da açık anahtar değiştiyse yedeği yeniler. Anahtarsız doğmuş bot sağlam yedeği ezmez. */
export async function sirYedekle(ham) {
  if (!ham.YEDEK_ANAHTAR || !ham.TELEGRAM_BOT_TOKEN) return;
  const sirlar = JSON.stringify(Object.fromEntries(Object.entries(ham).filter(([ad, d]) => typeof d === "string" && !YAYIN_DEGERLERI.includes(ad)).sort()));
  const iz = b64(await crypto.subtle.digest("SHA-256", bayt(`yedek:${ham.YEDEK_ANAHTAR}:${sirlar}`))).slice(0, 16);
  if ((await ham.CHAT_MEMORY.get(KAYIT, { type: "json" }))?.iz === iz) return;
  const alici = await crypto.subtle.importKey("raw", Uint8Array.from(atob(ham.YEDEK_ANAHTAR), (c) => c.charCodeAt(0)), P256, false, []);
  const cift = await crypto.subtle.generateKey(P256, true, ["deriveKey"]);
  const anahtar = await crypto.subtle.deriveKey({ name: "ECDH", public: alici }, cift.privateKey, { name: "AES-GCM", length: 256 }, false, ["encrypt"]);
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const v = await crypto.subtle.encrypt({ name: "AES-GCM", iv }, anahtar, bayt(sirlar));
  await ham.CHAT_MEMORY.put(KAYIT, JSON.stringify({ iz, ts: Date.now(), gonderen: b64(await crypto.subtle.exportKey("raw", cift.publicKey)), iv: b64(iv), v: b64(v) }));
}

export const sirYedegi = (env) => env.CHAT_MEMORY.get(KAYIT, "text");
