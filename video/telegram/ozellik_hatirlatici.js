// Hatırlatıcı: Mert saatini ve ne olduğunu yazar, vakti gelince bot haber verir.
export default {
  komut: "/hatirlatici",
  ad: "⏰ Hatırlatıcı",
  aciklama: "Yazdığın saatte sana haber verir",
  surekli: true,

  async ekran(b, [is, no, ...soz]) {
    if (is === "kur") return this.yanit(b, [no, ...soz].join(" ")); // asistan: "yarın sabah 9 da ara" → kur 02.01 09:00 Ara
    let liste = await b.oku([]);
    if (is === "ekle") return b.sor("Saat kaçta, neyi hatırlatayım?", "yarın 9:00 videoyu kontrol et");
    if (is === "sil") {
      liste = liste.filter((x) => String(x.no) !== no);
      await b.sakla(liste);
    }
    const satirlar = liste.map((x, i) => `<b>${i + 1}.</b> ${b.tarih(x.ts)}${x.her ? (x.her > 1 ? ", her hafta" : ", her gün") : ""} • ${b.e(b.kisa(x.metin, 120))}`);
    await b.goster(
      [...(satirlar.length ? satirlar : ["Bekleyen hatırlatma yok."]), "", "<i>En çok 15 dakika geç gelebilir.</i>"],
      [[b.dugme("➕ Ekle", "ekle")], liste.slice(0, 6).map((x, i) => b.dugme(`🗑 ${i + 1}`, `sil ${x.no}`))]
    );
  },

  async yanit(b, metin, soru = "") {
    const v = b.vakit(metin); // { ts, metin }: "yarın 9:00 ara", "2 saat sonra ara" da olur
    const [, her, kalan] = v?.metin.match(/^(?:her (gün|hafta)(?: |$))?(.*)$/s) || [];
    const ne = kalan || (v ? soru.match(/Ne zaman hatırlatayım: (.+)\?/)?.[1] : metin);
    if (!v && ne) return b.sor(`Ne zaman hatırlatayım: ${b.kisa(ne, 120)}?`, "yarın 9:00 ya da 2 saat sonra");
    if (!ne) return b.sor("Neyi hatırlatayım? Saatiyle birlikte yaz.", "18:30 videoyu kontrol et");
    const liste = await b.oku([]);
    liste.push({ no: b.simdi.ts, ts: v.ts, metin: ne, ...(her && { her: her === "gün" ? 1 : 7 }) });
    await b.sakla(liste.sort((x, y) => x.ts - y.ts).slice(0, 30));
    await b.goster([`✅ ${her ? `Her ${her}, ilki ` : ""}${b.tarih(v.ts)} için yazdım: ${b.e(b.kisa(ne, 120))}`, ...(v.ts - b.simdi.ts < 3 * 3600000 ? ["", "<i>En çok 15 dakika geç gelebilir.</i>"] : [])], [[b.dugme("📋 Hepsi")]]);
  },

  async zaman(b) {
    const liste = await b.oku([]);
    const gelen = liste.filter((x) => x.ts <= b.simdi.ts);
    if (!gelen.length) return;
    const gun = 86400000;
    // Yinelenen, bot bir süre durduysa kaçan günleri atlayıp gelecek vaktine geçer.
    const sonraki = gelen.filter((x) => x.her).map((x) => ({ ...x, ts: x.ts + Math.ceil((b.simdi.ts - x.ts + 1) / (x.her * gun)) * x.her * gun }));
    await b.sakla([...liste.filter((x) => x.ts > b.simdi.ts), ...sonraki].sort((x, y) => x.ts - y.ts));
    // Günlük mesaj hakkı dolduysa hatırlatma kaybolmaz, hak yenilenince gelir.
    if (!(await b.bildir(gelen.map((x) => `🔔 ${b.e(x.metin)}`)))) await b.sakla(liste);
  },
};
