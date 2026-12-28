/**
 * Paylaşım sonuçları (/sosyal sonuc): bağlı hesaplardaki videoların izlenme, beğeni ve yorumları.
 *
 * KV sosyal_olcum { ts, isler: { <iş kimliği>: { izlenme, begeni, yorum } } }. Günde bir kez ve ekran açılınca yenilenir.
 */
import { coz } from "./anahtar.js";
import { gonderiOlcumleri } from "./buffer.js";
import { ANA, ciz, dugme, e, kisa } from "./panel.js";
import { paylasMeta } from "./paylas.js";
import { hesapAdi } from "./sosyal_platform.js";
import { hesapOku, isOku, kanalOturumu, olcumOku } from "./sosyal_yayin.js";
import { kanalOlcumleri } from "./sosyal_youtube.js";

const TAZE_MS = 3600000;
const PENCERE_MS = 30 * 86400000;
export const sayi = (n) => Math.round(n).toLocaleString("tr-TR");
/** TikTok, Instagram ve YouTube "views" verir; vermeyen platformda gösterim sayılır. */
const cevir = (m) => ({ izlenme: m.views ?? m.impressions ?? m.reach ?? 0, begeni: m.reactions ?? m.likes ?? 0, yorum: m.comments ?? 0 });

/** Ölçümleri kaynağından yeniden okur. Okunamayan hesabın eski sayıları kalır. */
export async function sonuclariYenile(o) {
  const [{ baglantilar, hesaplar }, isler, eski] = await Promise.all([hesapOku(o), isOku(o), olcumOku(o)]);
  const yayinda = isler.filter((i) => i.durum === "yayinda" && i.gonderi);
  const yeni = { ...eski.isler };
  await Promise.all(
    hesaplar.map(async (h) => {
      const isleri = yayinda.filter((i) => i.h === h.id);
      if (!isleri.length) return;
      try {
        const sonuc = h.gizli
          ? await kanalOlcumleri(await kanalOturumu(o, h), isleri.map((i) => i.gonderi))
          : await gonderiOlcumleri(await coz(o.env, baglantilar.find((b) => b.id === h.b)?.gizli), h.org, [h.kanal], Date.now() - PENCERE_MS);
        for (const i of isleri) if (sonuc[i.gonderi]) yeni[i.id] = cevir(sonuc[i.gonderi]);
      } catch (x) {
        console.log(`sonuç okunamadı ${h.id}: ${x?.message || x}`);
      }
    })
  );
  const kayit = { ts: Date.now(), isler: Object.fromEntries(yayinda.filter((i) => yeni[i.id]).map((i) => [i.id, yeni[i.id]])) };
  await o.env.CHAT_MEMORY.put("sosyal_olcum", JSON.stringify(kayit));
  return kayit;
}

export async function sonucEkrani(o) {
  let olcum = await olcumOku(o);
  if (Date.now() - olcum.ts > TAZE_MS) olcum = await sonuclariYenile(o);
  const [{ hesaplar }, isler] = await Promise.all([hesapOku(o), isOku(o)]);
  const son = isler.filter((i) => i.durum === "yayinda" && i.bitti > Date.now() - PENCERE_MS);
  const olculen = son.filter((i) => olcum.isler[i.id]).sort((a, b) => olcum.isler[b.id].izlenme - olcum.isler[a.id].izlenme);
  const satir = (h) => {
    const isleri = son.filter((i) => i.h === h.id);
    const topla = (alan) => sayi(isleri.reduce((t, i) => t + (olcum.isler[i.id]?.[alan] || 0), 0));
    if (!isleri.length) return "henüz video yok";
    if (!isleri.some((i) => olcum.isler[i.id])) return `${isleri.length} video, sayılar yarın gelir`;
    return `${isleri.length} video • 👁 ${topla("izlenme")} • ❤️ ${topla("begeni")} • 💬 ${topla("yorum")}`;
  };
  const enIyi = await Promise.all(olculen.filter((i) => olcum.isler[i.id].izlenme > 0).slice(0, 3).map(async (i) => ({ i, h: hesaplar.find((x) => x.id === i.h), meta: await paylasMeta(o.env, i.v) })));
  await ciz(
    o,
    [
      "📊 <b>PAYLAŞIM SONUÇLARI</b>",
      "Son 30 gün",
      "",
      ...(hesaplar.length ? hesaplar.map((h) => `${e(hesapAdi(h))}\n     ${satir(h)}`) : ["Henüz bağlı hesap yok."]),
      ...(enIyi.length ? ["", "🏆 <b>En çok izlenenler</b>", ...enIyi.map(({ i, h, meta }, n) => `<b>${n + 1}.</b> ${e(kisa(meta?.baslik || "Video", 70))}\n     ${h ? e(hesapAdi(h)) : ""} • 👁 ${sayi(olcum.isler[i.id].izlenme)}`)] : []),
      hesaplar.some((h) => h.b) ? "\nTikTok ve Instagram sayıları günde bir kez yenilenir." : null,
    ],
    [...enIyi.filter(({ i }) => i.link).map(({ i }, n) => [{ text: `▶️ ${n + 1}. videoyu aç`, url: i.link }]), [dugme("⬅ Sosyal Medya", "/sosyal"), ANA]]
  );
}
