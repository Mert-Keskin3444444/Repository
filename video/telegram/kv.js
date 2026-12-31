/**
 * Cloudflare KV aynı anahtara saniyede en çok 1 yazma kabul eder, fazlasında put() 429 fırlatır. Tek mesajda birkaç iş
 * ya da hızlı art arda düğme basışı kuyruğu yarım bırakmasın: 429'da kısa bekleyip yeniden dener, başka hatayı saklamaz.
 */
const BEKLE_MS = 1100;
const DENEME = 4;

async function sabirla(yaz) {
  for (let i = 1; ; i++) {
    try {
      return await yaz();
    } catch (h) {
      if (i >= DENEME || !/\b429\b/.test(String(h?.message || h))) throw h;
      await new Promise((r) => setTimeout(r, BEKLE_MS));
    }
  }
}

/**
 * KV'nin yazdığı değer başka bölgede bir dakika eski okunabilir. Kuyruğa bot, site, zamanlayıcı ve senaryo yazarı (SenaryoYazari) ayrı
 * bölgelerden yazar: yeni iş "kuyruk boş" görünür, eski listeyi geri yazan onu silerdi. Okunup üstüne yazılan bu listelerin aslı tek
 * yerdeki OrtakDeger nesnesindedir; KV'deki kopya, nesneye ulaşılamadığında ve listenin nesneye daha hiç yazılmadığı ilk günde okunur.
 */
// Her ad kendi satırında: aynı anda eklenen iki ad birleşirken çakışmasın.
const ORTAK = new Set([
  "uret_kuyruk",
  "uret_biten",
  "uret_yenilenen",
  "asistan_bekleyen",
  "asistan_ders",
  "cizmeden_taslak",
  "diziler",
  "secimler",
  "hazir_rastgele",
  "hazir_verilen",
  "otofabrika_mode",
  "otofabrika_kalan",
  "otofabrika_hazir",
  "otofabrika_takim",
  "takimlar",
  "yayin_plani",
  "hata_defteri",
  "otopilot",
  "otopilot_gun",
  "otopilot_deneme",
  "deneme_disi",
  "sosyal_hesap",
  "sosyal_is",
  "anahtarlar",
  "yt_izin",
  "yarim_isler",
  "fikirler",
  "yorum_taslak",
  "yorum_soz",
  "ceviri_sira",
  "liste_sira",
  "listeler",
  "kahramanlar",
  "kahraman_aday",
  "urunler",
  "vitrin",
  "hafta_plani",
  "baslik_oneri",
  "baslik_deneme",
  "acilis_oneri",
  "acilis_deneme",
  "sesim",
  "muzigim",
  "okunus",
  "keyler",
  "kurucu_giris",
  "key_istek",
  "key_deneyen_bot",
  "key_deneyen_site",
  "site_nesil",
  "pod_bekliyor",
  "son_gorsel",
]);

/** Durable Object: 200 değer, 204 silinmiş, 404 hiç yazılmamış. */
export class OrtakDeger {
  constructor(durum) {
    this.kayit = durum.storage;
  }

  async fetch(istek) {
    const ad = new URL(istek.url).pathname.slice(1);
    if (istek.method !== "GET") {
      await this.kayit.put(ad, istek.method === "PUT" ? await istek.text() : null);
      return new Response("ok");
    }
    const deger = await this.kayit.get(ad);
    return deger === undefined ? new Response("", { status: 404 }) : deger === null ? new Response(null, { status: 204 }) : new Response(deger);
  }
}

async function ortagaSor(env, ad, istek) {
  for (let i = 1; ; i++) {
    try {
      const r = await env.ORTAK.get(env.ORTAK.idFromName("ortak")).fetch(`https://ortak/${ad}`, istek);
      if (r.ok || r.status === 404) return r;
      throw new Error(`ortak kayıt ${r.status}`);
    } catch (h) {
      if (i >= 3) throw h;
      await new Promise((r) => setTimeout(r, 200 * i));
    }
  }
}

/** /saglik için: ortak kayıt yanıt veriyor mu. */
/** KV'de base64 saklanan resmin baytları. Uint8Array.from(..., işlev) 200 KB'ta ~20 ms işlemci yer, düğmenin hakkı 10 ms. */
export function baytlar(b64) {
  if (Uint8Array.fromBase64) return Uint8Array.fromBase64(b64);
  const metin = atob(b64), u = new Uint8Array(metin.length);
  for (let i = 0; i < metin.length; i++) u[i] = metin.charCodeAt(i);
  return u;
}

export const ortakCalisiyor = async (env) => Boolean(env.ORTAK) && ortagaSor(env, "saglik").then(() => true, () => false);

export function dayanikliKv(env) {
  const kv = env.CHAT_MEMORY;
  if (!kv) return env;
  const ortak = (ad) => env.ORTAK && (ORTAK.has(ad) || ad.startsWith("ozellik_")); // botun kendi yazdığı özelliklerin kaydına Mert de zamanlayıcı da yazar
  return {
    ...env,
    CHAT_MEMORY: {
      // kesin: okunan kaydın üstüne yazılacak. Asıl kayda ulaşılamadıysa eski kopya verilmez, hata verilir: eskisi yenisinin üstüne yazılırdı.
      get: async (ad, tur) => {
        const r = ortak(ad) ? await ortagaSor(env, ad).catch((h) => {
          if (tur?.kesin) throw h;
          return null;
        }) : null;
        if (!r || r.status === 404) return kv.get(ad, tur?.kesin ? { type: tur.type } : tur);
        if (r.status === 204) return null;
        const metin = await r.text();
        return (tur?.type || tur) === "json" ? JSON.parse(metin) : metin;
      },
      // Asıl kayıt yazılamazsa hata verilir; kopyası yazılamazsa iş yine tamamdır.
      put: async (ad, deger, ek) => {
        if (!ortak(ad)) return sabirla(() => kv.put(ad, deger, ek));
        await ortagaSor(env, ad, { method: "PUT", body: deger });
        await sabirla(() => kv.put(ad, deger, ek)).catch(() => {});
      },
      delete: async (ad) => {
        if (!ortak(ad)) return sabirla(() => kv.delete(ad));
        await ortagaSor(env, ad, { method: "DELETE" });
        await sabirla(() => kv.delete(ad)).catch(() => {});
      },
      list: (secim) => kv.list(secim),
    },
  };
}
