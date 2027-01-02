/**
 * Paylaşım sonuçları (/sosyal sonuc): bağlı hesaplardaki videoların izlenme, beğeni ve yorumları.
 *
 * KV sosyal_olcum { ts, isler: { <iş kimliği>: { izlenme, begeni, yorum } } }. Günde bir kez ve ekran açılınca yenilenir.
 */
import { coz } from "./anahtar.js";
import { gonderiOlcumleri } from "./buffer.js";
import { haberleriBul } from "./karne.js";
import { ANA, baglanti, ciz, dugme, e, kisa } from "./panel.js";
import { paylasMeta } from "./paylas.js";
import { paylasilanlar, sayi, toplam } from "./sosyal_karne.js";
import { hesapAdi, PLATFORMLAR } from "./sosyal_platform.js";
import { hesapOku, isHepsi, kanalOturumu, olcumOku } from "./sosyal_yayin.js";
import { kanalOlcumleri } from "./sosyal_youtube.js";

const TAZE_MS = 3600000;
const GUN = 86400000;
const PENCERE_MS = 30 * GUN;
/** TikTok, Instagram ve YouTube "views" verir; vermeyen platformda gösterim sayılır. */
const cevir = (m) => ({ izlenme: m.views ?? m.impressions ?? m.reach ?? 0, begeni: m.reactions ?? m.likes ?? 0, yorum: m.comments ?? 0 });

/** Kaynağından okunan ölçümler. Okunamayan hesabın eski sayıları kalır. */
async function olc(o) {
  const [{ baglantilar, hesaplar }, isler, eski] = await Promise.all([hesapOku(o), isHepsi(o), olcumOku(o)]);
  const yayinda = isler.filter((i) => i.durum === "yayinda" && i.gonderi);
  const yeni = { ...eski.isler };
  await Promise.all(
    hesaplar.map(async (h) => {
      const isleri = yayinda.filter((i) => i.h === h.id);
      if (!isleri.length || h.platform === "telegram") return; // Telegram sayıları botlara vermez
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
  return { ...eski, ts: Date.now(), isler: Object.fromEntries(yayinda.filter((i) => yeni[i.id]).map((i) => [i.id, yeni[i.id]])) };
}
const olcumYaz = async (o, kayit) => (await o.env.CHAT_MEMORY.put("sosyal_olcum", JSON.stringify(kayit)), kayit);

/**
 * Günde bir ölçer; kendi hesabında patlayan ya da 1.000, 10.000... izlenmeyi geçen video bir kez haber verilir (kural karne.js'in).
 * sosyal_olcum { ts, isler: { iş: { izlenme, begeni, yorum } }, haber, dun: { ts, v: { iş: izlenme } } }.
 */
export async function gunlukSonuc(o) {
  const kayit = await olc(o);
  const [{ hesaplar }, isler, kapali] = await Promise.all([hesapOku(o), isHepsi(o), o.a.kvGet(o.env, "karne_kapali")]);
  const haber = {}, liste = [];
  for (const h of hesaplar) {
    const videolar = isler.filter((i) => i.h === h.id && kayit.isler[i.id]).map((i) => ({ id: i.id, v: i.v, link: i.link, ts: i.bitti, ...kayit.isler[i.id] }));
    const bulunan = haberleriBul(videolar, { haber: kayit.haber, olcum: kayit.dun ? [kayit.dun] : [] });
    Object.assign(haber, bulunan.haber);
    liste.push(...bulunan.liste.map((x) => ({ ...x, h })));
  }
  // Önce kayıt: mesaj yarıda kalırsa aynı haber yinelenmesin.
  await olcumYaz(o, { ...kayit, haber, dun: { ts: kayit.ts, v: Object.fromEntries(Object.entries(kayit.isler).map(([id, x]) => [id, x.izlenme])) } });
  if (kapali) return;
  for (const { h, v, patladi, gecti, son24, tipik } of liste.slice(0, 3)) {
    const meta = await paylasMeta(o.env, v.v);
    await ciz(
      { ...o, messageId: null },
      [
        patladi ? "🔥 <b>VİDEON PATLIYOR</b>" : `🏆 <b>${sayi(gecti)} İZLENMEYİ GEÇTİ</b>`,
        e(hesapAdi(h)),
        `<b>${e(kisa(meta?.baslik || "Video", 100))}</b>`,
        "",
        patladi ? `Son bir günde <b>${sayi(son24)}</b> izlenme aldı. Bu hesaptaki tipik videon bugüne kadar toplam ${sayi(tipik)} aldı.` : null,
        `👁 ${sayi(v.izlenme)}  ❤️ ${sayi(v.begeni)}  💬 ${sayi(v.yorum)}`,
      ],
      [v.link ? [baglanti(`▶️ Aç: ${PLATFORMLAR[h.platform].ad}`, v.link)] : null, [dugme("📊 Sonuçlar", "+/sosyal sonuc"), dugme("🔕 Bu Haberleri Kapat", "+/karne haber kapat")]]
    );
  }
}

export async function sonucEkrani(o) {
  let olcum = await olcumOku(o);
  if (Date.now() - olcum.ts > TAZE_MS) olcum = await olcumYaz(o, await olc(o));
  const [{ hesaplar }, isler] = await Promise.all([hesapOku(o), isHepsi(o)]);
  const son = paylasilanlar(isler, PENCERE_MS);
  const olculen = son.filter((i) => olcum.isler[i.id]).sort((a, b) => olcum.isler[b.id].izlenme - olcum.isler[a.id].izlenme);
  const enIyi = await Promise.all(olculen.filter((i) => olcum.isler[i.id].izlenme > 0).slice(0, 3).map(async (i) => ({ i, h: hesaplar.find((x) => x.id === i.h), meta: await paylasMeta(o.env, i.v) })));
  await ciz(
    o,
    [
      "📊 <b>PAYLAŞIM SONUÇLARI</b>",
      "Son 30 gün",
      "",
      ...(hesaplar.length ? hesaplar.map((h) => `${e(hesapAdi(h))}\n     ${toplam(h, son.filter((i) => i.h === h.id), olcum, "henüz video yok")}`) : ["Henüz bağlı hesap yok. Sosyal Medya'dan bağlayınca sayıları burada görünür."]),
      ...(enIyi.length ? ["", "🏆 <b>En çok izlenenler</b>", ...enIyi.map(({ i, h, meta }, n) => `<b>${n + 1}.</b> ${e(kisa(meta?.baslik || "Video", 70))}\n     ${h ? e(hesapAdi(h)) : ""} • 👁 ${sayi(olcum.isler[i.id].izlenme)}`)] : []),
      hesaplar.some((h) => h.b) ? "\nTikTok ve Instagram sayıları günde bir kez yenilenir." : null,
    ],
    [...enIyi.filter(({ i }) => i.link).map(({ i }, n) => [{ text: `▶️ ${n + 1}. videoyu aç`, url: i.link }]), [dugme("⬅ Sosyal Medya", "/sosyal"), ANA]]
  );
}
