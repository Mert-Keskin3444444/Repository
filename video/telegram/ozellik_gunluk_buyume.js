// Günlük Büyüme Özeti: akşam 20.00'de günün izlenmesi, abone değişimi, en çok izlenen video ve ona yakışan etiketler.
const temizSayilar = (v) => Object.fromEntries(Object.entries(v || {}).filter(([, n]) => Number.isFinite(n)));

/** Son özetten bu yana izlenmeler; ilk özette karşılaştıracak gün yoktur, toplam yazılır. */
async function buyumeOlc(b) {
  const [simdiki, eski, kanal, videolar] = [temizSayilar(await b.izlenme()), await b.oku(null), (await b.kanal()).filter((x) => Number.isFinite(x?.abone)), await b.videolar()];
  const once = eski && eski.gun !== b.simdi.gun ? eski.v : eski?.once;
  const artan = Object.entries(simdiki).map(([id, n]) => ({ id, n: once ? Math.max(0, n - (once[id] || 0)) : n })).sort((x, y) => y.n - x.n);
  const [dunku, bugunku] = kanal.slice(-2).length === 2 ? kanal.slice(-2) : [];
  return {
    simdiki, once, toplam: artan.reduce((t, x) => t + x.n, 0),
    abone: bugunku ? bugunku.abone - dunku.abone : null, aboneSayisi: kanal.at(-1)?.abone ?? null,
    birinci: artan[0]?.n > 0 ? { ...artan[0], baslik: videolar.find((v) => v.videoId === artan[0].id)?.baslik || "" } : null,
  };
}
const buyumeSatirlari = (b, d) => [
  d.once ? `👀 Son özetten bu yana <b>${b.say(d.toplam)}</b> izlenme` : `👀 Videolarının toplamı <b>${b.say(d.toplam)}</b> izlenme. Günlük artışı ikinci özetten sonra yazarım.`,
  d.aboneSayisi === null ? "👥 Abone sayısı henüz ölçülmedi." : `👥 <b>${b.say(d.aboneSayisi)}</b> abone${d.abone === null ? "" : d.abone ? `, son günde ${d.abone > 0 ? "+" : "-"}${b.say(Math.abs(d.abone))}` : ", son günde değişmedi"}`,
  d.birinci ? `🏆 En çok izlenen: ${b.e(b.kisa(d.birinci.baslik || "adı kayıtlı olmayan video", 80))} (${b.say(d.birinci.n)})` : "🏆 Yeni izlenme alan video yok.",
];

export default {
  komut: "/gunluk_buyume",
  ad: "📈 Günlük Büyüme",
  aciklama: "Akşam günün izlenmesini, abone değişimini ve en çok izlenen videonu yazar",
  saatler: ["20:00"],

  async ekran(b) {
    const d = await buyumeOlc(b);
    await b.goster([...buyumeSatirlari(b, d), "", "<i>Her akşam 20.00'de etiket önerisiyle birlikte kendim yazarım.</i>"], [[b.ekranDugmesi("📊 İstatistik", "/istatistik")]]);
  },

  async zaman(b) {
    const d = await buyumeOlc(b);
    if (!Object.keys(d.simdiki).length && d.aboneSayisi === null) return; // hiç ölçüm yok: boş mesaj atılmaz
    const etiket = d.birinci?.baslik ? await b.yazdir(`Şu YouTube videosunun başlığına uyan, Türkçe aranan 5 etiket yaz. Yalnız etiketleri, başına # koyup boşlukla ayırarak yaz. BAŞLIK: ${d.birinci.baslik}`) : "";
    const etiketler = (etiket.match(/#[\p{L}\d_]{2,30}/gu) || []).slice(0, 5);
    await b.sakla({ gun: b.simdi.gun, v: d.simdiki, once: d.once || null });
    await b.bildir([...buyumeSatirlari(b, d), ...(etiketler.length ? ["", `🏷 Benzer videoda dene: ${b.e(etiketler.join(" "))}`] : [])], [[b.ekranDugmesi("📊 İstatistik", "/istatistik")]]);
  },
};
