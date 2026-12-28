// Hatırlatıcı: Mert saatini ve ne olduğunu yazar, vakti gelince bot haber verir.
export default {
  komut: "/hatirlatici",
  ad: "⏰ Hatırlatıcı",
  aciklama: "Yazdığın saatte sana haber verir",
  surekli: true,

  async ekran(b, [is, no]) {
    let liste = await b.oku([]);
    if (is === "ekle") return b.sor("Saat kaçta, neyi hatırlatayım?", "18:30 videoyu kontrol et");
    if (is === "sil") {
      liste = liste.filter((x) => String(x.no) !== no);
      await b.sakla(liste);
    }
    const satirlar = liste.map((x, i) => `<b>${i + 1}.</b> ${b.tarih(x.ts)} • ${b.e(b.kisa(x.metin, 120))}`);
    await b.goster(
      [...(satirlar.length ? satirlar : ["Bekleyen hatırlatma yok."]), "", "<i>En çok 15 dakika geç gelebilir.</i>"],
      [[b.dugme("➕ Ekle", "ekle")], liste.slice(0, 6).map((x, i) => b.dugme(`🗑 ${i + 1}`, `sil ${x.no}`))]
    );
  },

  async yanit(b, metin) {
    const v = b.vakit(metin); // { ts, metin }: "yarın 9:00 ara" da olur
    if (!v?.metin) return b.sor("Saati ve neyi hatırlatacağımı birlikte yaz.", "18:30 videoyu kontrol et");
    const liste = await b.oku([]);
    liste.push({ no: b.simdi.ts, ts: v.ts, metin: v.metin });
    await b.sakla(liste.sort((x, y) => x.ts - y.ts).slice(0, 30));
    await b.goster([`✅ ${b.tarih(v.ts)} için yazdım: ${b.e(b.kisa(v.metin, 120))}`], [[b.dugme("📋 Hepsi")]]);
  },

  async zaman(b) {
    const liste = await b.oku([]);
    const gelen = liste.filter((x) => x.ts <= b.simdi.ts);
    if (!gelen.length) return;
    await b.sakla(liste.filter((x) => x.ts > b.simdi.ts));
    await b.bildir(gelen.map((x) => `🔔 ${b.e(x.metin)}`));
  },
};
