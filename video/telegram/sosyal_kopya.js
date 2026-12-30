/**
 * Mert YouTube'daki başlığı, açıklamayı ya da kapağı değiştirince videonun öteki hesaplara gidecek kopyası da değişir.
 * panel.js ve gorunum.js bunu ortamın `a` sözlüğünden çağırır: sosyal dosyaları panel.js'i içe alır, tersi döngü olurdu.
 */
import { kapakYaz, metaYaz, paylasListe, paylasMeta } from "./paylas.js";
import { isOku } from "./sosyal_yayin.js";

const NOT = " Öteki hesaplara da yenisi gider.";

/** Videonun Türkçe kopyalarını `degistir`den geçirir. Sırada bekleyen paylaşımı değiştiyse mesajın sonuna eklenecek not, yoksa boş. Hata YouTube'daki değişikliği düşürmez. */
async function kopyalariDegistir(o, videoId, degistir) {
  try {
    const kopyalar = await Promise.all((await paylasListe(o.env)).map(async ({ id }) => ({ id, meta: await paylasMeta(o.env, id) })));
    const degisen = new Set();
    for (const { id, meta } of kopyalar) {
      if (meta?.youtube !== videoId || meta.dil) continue;
      const yeni = await degistir(id, meta);
      if (!yeni) continue;
      await metaYaz(o.env, id, yeni);
      degisen.add(id);
    }
    return degisen.size && (await isOku(o)).some((i) => degisen.has(i.v) && ["bekler", "planli"].includes(i.durum)) ? NOT : "";
  } catch (h) {
    console.log(`paylaşım kopyası değişmedi ${videoId}: ${h?.message || h}`);
    return "";
  }
}

/** YouTube açıklamasının sonundaki yapay zekâ cümlesi ve etiketler kopyada durmaz: her platformunki ayrıca eklenir. */
const sade = (x) => x.replace(/^Bu (?:video|animasyon) yapay zekâ ile üretildi\.[ \t]*$/gmu, "").replace(/(?:\s*#[\p{L}\p{N}_]+)+\s*$/u, "").replace(/\n{3,}/g, "\n\n").trim();

/** alan: title ya da description. Mert paylaşıma ayrı yazı koyduysa (YouTube'daki eskisine benzemez) onunki kalır. */
export const kopyaYazisi = (o, videoId, alan, eski, yeni) =>
  kopyalariDegistir(o, videoId, (_, meta) => {
    const [ad, ayni, deger] = alan === "title" ? ["baslik", meta.baslik.slice(0, 100) === eski, yeni] : ["aciklama", eski.startsWith((meta.aciklama || meta.baslik).slice(0, 500)), sade(yeni)];
    if (!ayni) return null;
    const { yazilar, ...kalan } = meta; // TikTok ve Instagram'ın kısa yazısı yeni başlıktan yeniden yazılır; boş {} ortak yazı demektir, durur
    return { ...kalan, ...(yazilar && !Object.keys(yazilar).length ? { yazilar } : {}), [ad]: deger };
  });

/** jpg: seçilen kapak (base64), no: 1-3. kapak_anlar podun yazdığı kapak anlarıdır; eski kayıtta yoktur, o zaman an değişmez. */
export const kopyaKapagi = (o, videoId, jpg, no) =>
  kopyalariDegistir(o, videoId, async (id, meta) => {
    await kapakYaz(o.env, id, jpg, meta.ts);
    return { ...meta, kapak_an: meta.kapak_anlar?.[no - 1] ?? meta.kapak_an };
  });
