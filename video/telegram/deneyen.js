/**
 * Key'siz deneyenlerin defteri: bota yazıp ya da siteye key deneyip giremeyen kim, ne zaman, kaç kez (Ayarlar → Key'ler → Key'siz Deneyenler).
 *
 * Ne yazdıkları ve denedikleri key saklanmaz. Sitede kişinin kim olduğu bilinmez: ülkesi, şehri ve cihazı yazılır, internet adresi yazılmaz.
 * Defter kapıyı yavaşlatmaz ve doldurulamaz: bir kişi günde en çok KISI_GUNLUK, bütün yabancılar GUNLUK kez yazılır. Bota ve siteye ayrı defter
 * tutulur; siteyi binlerce kez deneyen bir program bota yazanları defterden silemez.
 */
import { gun } from "./panel.js";
import { imza } from "./site_imza.js";

const DEFTER = { bot: "key_deneyen_bot", site: "key_deneyen_site" };
const EN_COK_KISI = 20, KISI_GUNLUK = 10, GUNLUK = 50, UYARI_GUNLUK = 3;

const oku = async (env, yer) => (await env.CHAT_MEMORY.get(DEFTER[yer], { type: "json" })) || { kisiler: [] };

/**
 * Denemeyi yazar. yer: "bot" ya da "site"; kim: { id, ad, kadi?, nereden? }; ne: "Geçersiz key yazdı" gibi tek söz.
 * Mert'e haber vermeye değerse true döner: kişinin o günkü ilk key denemesi, günde en çok UYARI_GUNLUK kişi.
 */
export async function deneyenYaz(env, yer, kim, ne, onemli = false) {
  const d = await oku(env, yer), ts = Date.now(), bugun = gun(ts);
  if (d.gun !== bugun) Object.assign(d, { gun: bugun, yazim: 0, uyari: 0 });
  const x = d.kisiler.find((y) => y.id === kim.id) || { ilk: ts, kez: 0 };
  if (x.gun !== bugun) Object.assign(x, { gun: bugun, bugun: 0, uyarildi: false });
  if (x.bugun >= KISI_GUNLUK || d.yazim >= GUNLUK) return false;
  const haber = onemli && !x.uyarildi && d.uyari < UYARI_GUNLUK;
  Object.assign(x, kim, { ne, son: ts, kez: x.kez + 1, bugun: x.bugun + 1, uyarildi: x.uyarildi || haber });
  if (x.bugun === KISI_GUNLUK) x.cok = true; // sonrası sayılmaz: "en az" diye gösterilir
  d.yazim++;
  if (haber) d.uyari++;
  d.kisiler = [x, ...d.kisiler.filter((y) => y !== x)].slice(0, EN_COK_KISI);
  await env.CHAT_MEMORY.put(DEFTER[yer], JSON.stringify(d));
  return haber;
}

/** { kisiler: en son deneyen başta, dolu: bugün yazılmayan deneme olabilir mi }. */
export async function deneyenler(env) {
  const defterler = await Promise.all(Object.keys(DEFTER).map((yer) => oku(env, yer)));
  return { kisiler: defterler.flatMap((d) => d.kisiler).sort((a, b) => b.son - a.son), dolu: defterler.some((d) => d.gun === gun(Date.now()) && d.yazim >= GUNLUK) };
}

const CIHAZLAR = [[/iPhone/, "iPhone"], [/iPad/, "iPad"], [/Android/, "Android"], [/Windows/, "Windows bilgisayar"], [/Macintosh/, "Mac"], [/Linux|CrOS/, "Linux bilgisayar"]];
/** Siteye key yazan tanınmayan kişi. Aynı bağlantıdan gelen aynı kişi sayılır; internet adresinin kendisi değil, geri çevrilemeyen izi saklanır. */
export async function siteZiyaretcisi(request, env) {
  const { country, city } = request.cf || {};
  let ulke = country;
  try {
    ulke = new Intl.DisplayNames(["tr"], { type: "region" }).of(country);
  } catch {} // Tor gibi ülkesi olmayan bağlantı
  const cihaz = CIHAZLAR.find(([desen]) => desen.test(request.headers.get("user-agent") || ""))?.[1] || "cihazı belirsiz";
  return { id: `s${(await imza(env, "deneyen", request.headers.get("cf-connecting-ip") || "")).slice(0, 16)}`, ad: "Siteden biri", nereden: [city, ulke, cihaz].filter(Boolean).join(", ").slice(0, 80) };
}
