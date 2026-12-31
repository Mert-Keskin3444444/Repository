// Trend Özeti: sabah 08.00'de günün üç konusu, her biri için özgün bir video başlığı ve kendi videolarına göre izlenme beklentisi.
const ADET = 3;

/** Yayınlanan son videoların ortadaki izlenmesi: uydurma tahmin yerine kendi kanalının sayısı. Üçten az video varsa null. */
async function kendiOrtasi(b) {
  const izlenme = await b.izlenme();
  const l = (await b.videolar()).filter((v) => Number.isFinite(izlenme[v.videoId])).slice(0, 10).map((v) => izlenme[v.videoId]).sort((x, y) => x - y);
  return l.length < 3 ? null : l[Math.floor(l.length / 2)];
}
/** Günün konuları ve başlıkları; aynı gün ikinci kez açılınca yapay zekâya yeniden sorulmaz. */
async function trendHazirla(b) {
  const kayit = await b.oku(null);
  if (kayit?.gun === b.simdi.gun && kayit.liste?.length) return kayit.liste;
  const konular = (await b.gundem()).slice(0, 8);
  if (!konular.length) return [];
  const metin = await b.yazdir(`Aşağıda Türkiye'de bugün en çok aranan konular var. Kısa hikâye videosuna en uygun ${ADET} farklı konuyu seç. Her biri için özgün, merak uyandıran, en çok 60 harflik bir video başlığı yaz; gerçek kişi, takım, marka adı kullanma. Her konu bir satır olsun ve şöyle yazılsın: numara|başlık. Başka şey yazma.\n${konular.map((x, i) => `${i + 1}. ${x.ad}${x.haber ? ` (${x.haber})` : ""}`).join("\n")}`);
  const basliklar = new Map([...metin.matchAll(/(\d+)\s*[|.)]\s*([^|\d][^|\n]*?)(?=\s*(?:\n|\d+\s*\||$))/g)].map(([, no, baslik]) => [Number(no) - 1, baslik.replace(/["“”]/g, "").trim()]).filter(([i, x]) => konular[i] && x));
  // Yapay zekâ susarsa ya da eksik yazarsa özet yarım kalmaz: konular başlıksız da gelir.
  const secilen = [...basliklar.keys(), ...konular.keys()].filter((i, n, l) => l.indexOf(i) === n).slice(0, ADET);
  const liste = secilen.map((i) => ({ konu: b.kisa(konular[i].ad, 80), baslik: b.kisa(basliklar.get(i) || "", 90) }));
  if (basliklar.size) await b.sakla({ gun: b.simdi.gun, liste });
  return liste;
}
async function trendSatirlari(b) {
  const [liste, n] = [await trendHazirla(b), await kendiOrtasi(b)];
  if (!liste.length) return null;
  return [
    ...liste.flatMap((x, i) => [`<b>${i + 1}.</b> ${b.e(x.konu)}`, ...(x.baslik ? [`     🎬 ${b.e(x.baslik)}`] : [])]),
    "",
    n === null ? "👀 İzlenme tahmini için en az üç yayınlanmış videonun ölçümü gerekiyor." : `👀 Beklenen izlenme: yaklaşık <b>${b.say(n)}</b> (son videolarının ortası)`,
  ];
}

export default {
  komut: "/trend_ozeti",
  ad: "🔥 Trend Özeti",
  aciklama: "Sabah günün üç konusunu, başlık önerisini ve izlenme beklentisini yazar",
  saatler: ["08:00"],

  async ekran(b) {
    await b.goster((await trendSatirlari(b)) || ["Gündem şu an okunamadı. Birazdan yeniden aç."], [[b.dugme("🔄 Yenile")]]);
  },

  async zaman(b) {
    const s = await trendSatirlari(b);
    if (s) await b.bildir([...s, "", "<i>Beğendiğinin başlığını bana yaz, videosunu hazırlayayım.</i>"]);
  },
};
