/**
 * Türkiye saatini yazar. toLocaleString aynı yazıyı verir ama bot uykudan kalkınca ilk çağrısı 30 ms işlemci yer; bir mesajın hakkı 10 ms'dir.
 * Türkiye 2016'dan beri yaz kış UTC+3'tür, o yüzden saat dilimi tablosuna gerek yok.
 */
const GUNLER = ["Pazar", "Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi"];
const AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];
const iki = (n) => String(n).padStart(2, "0");
const parca = (ts) => {
  const t = new Date(Number(ts) + 3 * 3600000);
  return { gun: t.getUTCDate(), ay: t.getUTCMonth(), yil: t.getUTCFullYear(), ad: GUNLER[t.getUTCDay()], saat: `${iki(t.getUTCHours())}:${iki(t.getUTCMinutes())}` };
};

/** "1 Ocak 2027 Cuma 07:47" */
export const tamZaman = (ts) => ((p) => `${p.gun} ${AYLAR[p.ay]} ${p.yil} ${p.ad} ${p.saat}`)(parca(ts));
/** "01/01 07:47" */
export const kisaZaman = (ts) => ((p) => `${iki(p.gun)}/${iki(p.ay + 1)} ${p.saat}`)(parca(ts));
/** "Cuma 07:47" */
export const gunSaat = (ts) => ((p) => `${p.ad} ${p.saat}`)(parca(ts));
