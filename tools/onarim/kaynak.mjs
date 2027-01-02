// Yapay zekâya hangi işlevlerin kaynağı gösterilecek: hatanın geçtiği yerler, bozuk yazıyı yazan işlev, sonra o ekranda çalışan ötekiler.
import { ACIK_YER, bildirimler, dosyaBasina, ekranNotu, KENDI_DOSYA } from "./kapi.mjs";
import { DAGITICI, islevParcasi, izi } from "./istem.mjs";

const BASLIK = /^(?:export )?(?:async )?(?:function (\w+)|const (\w+) = (?:async )?(?:\([^)]*\)|\w+) =>)/;

/** { "panel.js": [{ ad, satir }] }: yalnız değiştirilebilen dosyalardaki işlevler. */
export function islevler(dosyalar) {
  const m = {};
  for (const [ad, kod] of Object.entries(dosyalar)) {
    if (KENDI_DOSYA.test(ad)) {
      m[ad] = [{ ad: "ekran", satir: kod.split("\n").findIndex((s) => s.startsWith("export default")) + 1 }]; // özellik bütün hâlinde okunur
      continue;
    }
    m[ad] = kod.split("\n").flatMap((s, i) => { const x = s.match(BASLIK); return x && ACIK_YER(ad, x[1] || x[2]) ? [{ ad: x[1] || x[2], satir: i + 1 }] : []; });
    if (!m[ad].length) delete m[ad];
  }
  return m;
}

const sozleri = (m) => new Set(String(m).match(/\p{L}{4,}/gu) || []);
/** Botun kendi yazıları. Söz defteri kod değil günlük konuşmadır: oradaki sözler sayılırsa kayıttaki aynı sözler maskesiz kalır. */
export const botunYazilari = (dosyalar) => Object.entries(dosyalar).filter(([ad]) => !["soz_defteri.js", "bilgi_defteri.js"].includes(ad));
const dosyaSozleri = dosyaBasina((_, kod) => new Set(kod.match(/\p{L}+/gu) || []));
/** Bozuk satırdaki kodda yazan sözler kalır, kayıttan gelenler maskelenir: yapay zekâ satırı tanır, içeriği görmez. */
export function bozukMaske(satirlar, dosyalar) {
  const bilinen = botunYazilari(dosyalar).map((x) => dosyaSozleri(...x));
  return satirlar.map((s) => s.replace(/\p{L}+/gu, (w) => (bilinen.some((x) => x.has(w)) ? w : w.replace(/\p{L}/gu, "x"))).replace(/\d{5,}/g, (r) => "0".repeat(r.length)));
}

/** Bu sırada çalışan, değiştirilebilen işlevler: [{ ad, satir, dosya, kimlik, govde }] */
export const calisanlar = (dosyalar, kosan) =>
  Object.entries(islevler(dosyalar)).flatMap(([dosya, l]) => {
    const govde = bildirimler(dosyalar[dosya]);
    return l.filter((x) => kosan[dosya]?.includes(x.ad) && !DAGITICI.has(x.ad)).map((x) => ({ ...x, dosya, kimlik: `${dosya}:${x.ad}`, govde: govde.get(x.ad) || "" }));
  });
/** Yazıyı bozan işlev çoğu kez izde yoktur: yazdığı sözlerden bulunur, en çok iki işlev. */
export function yazanIslevler({ dosyalar, bozuk = [], kosan = {}, liste = calisanlar(dosyalar, kosan) }) {
  const aranan = sozleri(bozuk.join(" "));
  if (!aranan.size) return [];
  const uyan = (x) => [...sozleri(x.govde)].filter((s) => aranan.has(s)).length;
  return liste.map((x) => ({ x, n: uyan(x) })).filter((y) => y.n > 0).sort((a, b) => b.n - a.n || a.x.govde.length - b.x.govde.length).filter((y, i, l) => i < 2 && y.n >= 0.75 * l[0].n).map((y) => y.x);
}

/**
 * Her ekranı hangi işlevin yazdığı, ekran kafeste açılarak bulunur: komuttan işleve giden yol koda bakarak her zaman görünmez.
 * ekranlar: is.mjs ekranlariCek(klasor, true). Dönen: [{ ekran, baslik, metin, yazan: ["panel.js:kuyrukEkrani"], kapali: yazan dosya değiştirilemez }]
 */
export function ekranYerleri(dosyalar, ekranlar) {
  const govdeler = Object.entries(dosyalar).flatMap(([dosya, kod]) => [...bildirimler(kod)].map(([ad, govde]) => ({ dosya, ad, govde, kimlik: `${dosya}:${ad}` })));
  return Object.entries(ekranlar).map(([ekran, { mesajlar, kosan = {} }]) => {
    const satirlar = mesajlar.flatMap((m) => [...m.metin.replace(/<[^>]+>/g, "").split("\n"), ...m.tuslar.map((t) => t.yazi)]);
    const yazan = yazanIslevler({ dosyalar, bozuk: satirlar, liste: govdeler.filter((x) => kosan[x.dosya]?.includes(x.ad) && !DAGITICI.has(x.ad)) });
    const acik = yazan.filter((x) => ACIK_YER(x.dosya, x.ad)).map((x) => x.kimlik);
    return { ekran, baslik: (satirlar[0] || "").trim(), metin: satirlar.join("\n"), yazan: acik, kapali: !yazan[0] || !ACIK_YER(yazan[0].dosya, yazan[0].ad) };
  });
}

/**
 * Hatanın kaynağı. bozuk: ekrandaki kusurlu satırlar; kosan: o sırada çalışan işlevler; istenen: yapay zekânın okumak istedikleri ("panel.js:tarih").
 * Dönen: { kaynak, kalan: gösterilmeyen işlevlerin adları }.
 */
export function hataKaynagi({ dosyalar, hata, bozuk = [], kosan = {}, istenen = [], sinir = 13000, ekSinir = 9000 }) {
  const parcalar = [], gorulen = new Set();
  let harf = 0;
  const ekle = (dosya, satir, enCok, sigan) => {
    const p = islevParcasi(dosyalar[dosya], satir, enCok), kimlik = `${dosya}:${p.bas}`, ad = p.metin.match(BASLIK);
    if (gorulen.has(kimlik) || (parcalar.length && harf + p.metin.length > sigan)) return gorulen.has(kimlik);
    gorulen.add(kimlik);
    harf += p.metin.length;
    parcalar.push(`// ${dosya}, lines ${p.bas}-${p.son}\n${ekranNotu(dosya, ad?.[1] || ad?.[2])}${p.metin}`);
    return true;
  };
  const liste = calisanlar(dosyalar, kosan);
  for (const x of liste.filter((y) => istenen.includes(y.kimlik))) ekle(x.dosya, x.satir, 90, sinir);
  const yazan = yazanIslevler({ dosyalar, bozuk, kosan, liste });
  for (const x of yazan) ekle(x.dosya, x.satir, 90, sinir);
  for (const [sira, c] of izi(hata.yigin).slice(0, 5).entries()) if (!sira || !DAGITICI.has(c.islev)) ekle(c.dosya, c.satir, sira ? 40 : 90, sinir);
  // Gösterilen kodun çağırdığı küçük yardımcılar: neden çoğu kez bir adım ötededir.
  const metin = parcalar.join("\n"), cagrilan = liste.filter((x) => new RegExp(`(?<![\\w$])${x.ad}\\(`).test(metin)).sort((a, b) => a.govde.length - b.govde.length);
  const kalan = [...cagrilan.filter((x) => !ekle(x.dosya, x.satir, 60, ekSinir)), ...liste.filter((x) => !cagrilan.includes(x) && !istenen.includes(x.kimlik) && !yazan.includes(x))];
  return { kaynak: parcalar.join("\n\n"), kalan: [...new Set(kalan.map((x) => x.kimlik))].filter((k) => !istenen.includes(k)) };
}
