/**
 * Yayında kodun dışında duran büyük listeler. Cloudflare botu sıkıştırılmış en çok 3 MB alır; 2 Ocak 2027'de bot 2,3 MB'tı ve konu bilgisi listeleri
 * onu bir günde 1 MB büyütmüştü. paket_hazirla.mjs yayından hemen önce bu listeleri koddan alıp siteyle giden bir dosyaya koyar (sitenin sınırı dosya
 * başına 25 MB). Kaynakta hiçbir şey değişmez: liste yine kendi dosyasında yazılır, testler onu oradan okur.
 *
 * Liste eşzamanlı okunur, dosya ise beklenerek gelir: listeye bakan iş başlamadan önce bir kez `await listeleriGetir(env)` denir.
 */
const DISARIDA = false; // yayında true olur (paket_hazirla.mjs)
const ADRES = "https://bot/veri/listeler.json"; // yalnız botun kendisi okur, site kapısı bu adresi açmaz
const ARA_MS = [200, 1000];

let raf = null, suren = null;
/** Listeler okununca artar: listeden türeyen her şey o zaman yeniden kurulur (paketteki birKez). */
export let nesil = 0;

async function oku(env) {
  const r = await env.ASSETS.fetch(new Request(ADRES));
  if (!r.ok) throw new Error(`HTTP ${r.status}`);
  const x = await r.json();
  if (!Object.keys(x || {}).length) throw new Error("dosya boş");
  return x;
}

/** Listeleri bir kez okur; aynı anda isteyenler aynı okumayı bekler. Okunamazsa iş durmaz, konu bilgisi olmadan sürer ve sonraki iş yeniden dener. */
export async function listeleriGetir(env) {
  if (!DISARIDA || raf) return;
  suren ??= (async () => {
    for (let i = 0; !raf; i++) {
      try {
        raf = await oku(env);
        nesil++;
      } catch (h) {
        console.error(`[veri] listeler okunamadı: ${h?.message}`);
        if (i >= ARA_MS.length) return;
        await new Promise((r) => setTimeout(r, ARA_MS[i]));
      }
    }
  })().finally(() => { suren = null; });
  await suren;
}

/** Yayındaki kodda listenin yerinde duran çağrı; yazan paket_hazirla.mjs'tir. */
export const raftan = (ad) => {
  if (!raf?.[ad]) console.error(`[veri] ${ad} okunmadan istendi`);
  return raf?.[ad] || [];
};

/** Yayın denemesi için: dosya yerinde ve okunuyorsa "", değilse nedeni. */
export const listeDenemesi = async (env) => (!DISARIDA ? "" : oku(env).then(() => "", (h) => `konu listeleri okunamadı: ${h?.message}`));
