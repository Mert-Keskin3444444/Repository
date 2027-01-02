/**
 * Bağlı hesapların sayıları: karnedeki bölüm ve toplamlar. Karne (karne.js) buradan okur; sosyal medya dosyalarını içe aktarmaz ki yükleme
 * sırası bozulmasın. Sayıları sosyal_sonuc.js ölçer.
 */
import { e } from "./panel.js";
import { hesapAdi, isPaketiAc } from "./sosyal_platform.js";

const GUN = 86400000;
export const sayi = (n) => Math.round(n).toLocaleString("tr-TR");

/** Bir hesabın verilen işlerinin toplamı. Telegram kanalının izlenme sayısını botlara vermez, orada abone sayısı yazar. */
export function toplam(h, isleri, olcum, yok) {
  const topla = (alan) => sayi(isleri.reduce((t, i) => t + (olcum.isler[i.id]?.[alan] || 0), 0));
  if (h.platform === "telegram") return [isleri.length ? `${isleri.length} video paylaşıldı` : yok, h.uye ? `👥 ${sayi(h.uye)} ${h.grup ? "üye" : "abone"}` : ""].filter(Boolean).join(" • ");
  if (!isleri.length) return yok;
  if (!isleri.some((i) => olcum.isler[i.id])) return `${isleri.length} video, sayılar yarın gelir`;
  return `${isleri.length} video • 👁 ${topla("izlenme")} • ❤️ ${topla("begeni")} • 💬 ${topla("yorum")}`;
}
export const paylasilanlar = (isler, sure) => isler.filter((i) => i.durum === "yayinda" && i.bitti > Date.now() - sure);

/** Haftalık ve aylık karnenin (karne.js) TikTok, Instagram ve öteki hesaplar bölümü. */
export async function sosyalKarnesi(o, gunler) {
  const [{ hesaplar = [] }, kayitli, olcum] = await Promise.all([["sosyal_hesap", { hesaplar: [] }], ["sosyal_is", []], ["sosyal_olcum", { isler: {} }]].map(([k, v]) => o.a.kvGet(o.env, k, v, "json")));
  const oteki = hesaplar.filter((h) => !h.ana);
  if (!oteki.length) return ["", "📲 TikTok ve Instagram bağlı değil. Bağlarsan sayıları da burada görünür: 📺 Yayın → 📲 Sosyal Medya"];
  const son = paylasilanlar(kayitli.map(isPaketiAc), gunler * GUN);
  return ["", `📲 <b>Öteki hesapların</b> (son ${gunler} günde paylaşılanlar)`, ...oteki.map((h) => `${e(hesapAdi(h))}\n     ${toplam(h, son.filter((i) => i.h === h.id), olcum, "yeni video yok")}`)];
}
