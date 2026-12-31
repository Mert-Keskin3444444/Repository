// Canlı botun /onarim/ uçlarıyla konuşma. Anahtar yalnız yayın yetkisi olan yerde (GitHub'ın gizli ayarları) hesaplanabilir.
import { createHash, createHmac } from "node:crypto";

export const ortamda = (ad) => process.env[ad] || "";
export const ADRES = process.env.BOT_ADRESI || "https://mert-engine-telegram.itiraf814-ed1.workers.dev";
export const WRANGLER = (process.env.WRANGLER || "npx -y wrangler@4.176.0").split(" ");
const ANAHTAR = createHmac("sha256", process.env.CLOUDFLARE_API_TOKEN || "").update("mert-engine-onarim-v1").digest("hex");
export const ANAHTAR_OZETI = createHash("sha256").update(ANAHTAR).digest("hex");

/** Her yayında bota yeniden verilen değerler (gizli değildir). */
export const YAYIN_DEGERLERI = (surum, yedekAnahtari) => ["--var", `SURUM:${surum}`, "--var", `ONARIM_OZET:${ANAHTAR_OZETI}`, "--var", `YEDEK_ANAHTAR:${yedekAnahtari}`];

export async function uc(yol, govde, ms = 25000) {
  return fetch(`${ADRES}${yol}`, { method: govde ? "POST" : "GET", headers: { "x-onarim": ANAHTAR }, body: govde && JSON.stringify(govde), signal: AbortSignal.timeout(ms) });
}

const ara = () => Number(process.env.ARA_MS || 62000);
let son = 0; // Groq'un hakkı dakikalıktır: arka arkaya iki uzun istek ikincisini reddettirir

/** secenek: onarim.js yamaYazdir'daki yargic, uzun, kendi, olcum, alistirma. Yanıt { metin, model } ya da { hata }. YZ_ADRESI verilirse yerel model (OpenAI biçimi) yanıtlar. */
export async function yapayZeka(mesajlar, secenek = {}) {
  try {
    if (process.env.YZ_ADRESI) {
      const d = await (await fetch(process.env.YZ_ADRESI, { method: "POST", body: JSON.stringify({ messages: mesajlar, max_tokens: 3000 }), signal: AbortSignal.timeout(1500000) })).json();
      const metin = d.choices[0].message.content;
      return { model: "yerel", metin: metin.split("<|channel|>final<|message|>").at(-1) };
    }
    const iste = async (ek) => {
      if (!secenek.yargic) {
        await new Promise((r) => setTimeout(r, Math.max(0, son + ara() - Date.now())));
        son = Date.now();
      }
      return (await uc("/onarim/yama", { mesajlar, ...secenek, ...ek }, 170000)).json();
    };
    const y = await iste();
    const az = y.bos && (await iste({ az: true }));
    return az && (az.metin || !y.metin) ? az : y; // model hakkını düşünürken bitirdiyse bir kez daha, az düşünerek
  } catch (h) {
    return { hata: String(h?.message || h) };
  }
}
