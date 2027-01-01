// Hatırlatıcı: Mert saatini ve ne olduğunu yazar, vakti gelince bot haber verir.
const yinelenme = (her) => (!her ? "" : her === "ay" ? "her ay" : her === 1 ? "her gün" : her === 7 ? "her hafta" : `${her} günde bir`);

export default {
  komut: "/hatirlatici",
  ad: "⏰ Hatırlatıcı",
  aciklama: "Yazdığın saatte sana haber verir",
  surekli: true,

  async ekran(b, [is, no, ...soz]) {
    if (is === "kur") return this.yanit(b, [no, ...soz].join(" ")); // asistan: "yarın sabah 9 da ara" → kur 02.01 09:00 Ara
    let liste = await b.oku([]);
    if (is === "sik") return b.goster(["Aynı şeyi günde en çok beş kez hatırlatırım.", "Saatlerini yaz: \"her gün 10:00, 13:00, 16:00 ve 19:00 da su içmemi hatırlat\"."], [[b.dugme("➕ Ekle", "ekle")]]);
    if (is === "ekle") return b.sor("Saat kaçta, neyi hatırlatayım?", "yarın 9:00 videoyu kontrol et");
    if (is === "sil") {
      liste = liste.filter((x) => String(x.no) !== no);
      await b.sakla(liste);
    }
    const satirlar = liste.map((x, i) => `<b>${i + 1}.</b> ${b.tarih(x.ts)}${x.her ? `, ${yinelenme(x.her)}` : ""} • ${b.e(b.kisa(x.metin, 120))}`);
    await b.goster(
      [...(satirlar.length ? satirlar : ["Bekleyen hatırlatma yok."]), "", "<i>En çok 15 dakika geç gelebilir.</i>"],
      [[b.dugme("➕ Ekle", "ekle")], liste.slice(0, 6).map((x, i) => b.dugme(`🗑 ${i + 1}`, `sil ${x.no}`))]
    );
  },

  async yanit(b, metin, soru = "") {
    const v = b.vakit(metin); // { ts, metin, her, diger }: "yarın 9:00 ara", "her gün 9:00 ve 21:00 ilaç iç" (diger: öteki saatler)
    const ne = v ? v.metin || soru.match(/Ne zaman hatırlatayım: (.+)\?/)?.[1] : metin;
    if (!v && ne) return b.sor(`Ne zaman hatırlatayım: ${b.kisa(ne, 120)}?`, "yarın 9:00 ya da 2 saat sonra");
    if (!ne) return b.sor("Neyi hatırlatayım? Saatiyle birlikte yaz.", "18:30 videoyu kontrol et");
    const liste = await b.oku([]), her = yinelenme(v.her), anlar = [v.ts, ...(v.diger || [])];
    liste.push(...anlar.map((ts, i) => ({ no: b.simdi.ts + i, ts, metin: ne, ...(v.her && { her: v.her, gun: Number(b.tarih(ts).slice(0, 2)) }) })));
    await b.sakla(liste.sort((x, y) => x.ts - y.ts).slice(0, 30));
    const gec = v.ts - b.simdi.ts < 3 * 3600000 ? ["", "<i>En çok 15 dakika geç gelebilir.</i>"] : [];
    await b.goster([`✅ ${her ? `${her[0].toLocaleUpperCase("tr")}${her.slice(1)}, ${anlar[1] ? "ilkleri" : "ilki"} ` : ""}${anlar.map((ts) => b.tarih(ts)).join(", ")} için yazdım: ${b.e(b.kisa(ne, 120))}`, ...gec], [[b.dugme("📋 Hepsi")]]);
  },

  async zaman(b) {
    const liste = await b.oku([]);
    const gelen = liste.filter((x) => x.ts <= b.simdi.ts);
    if (!gelen.length) return;
    const sonraki = gelen.filter((x) => x.her).map((x) => ({ ...x, ts: b.sonraki(x.ts, x.her, b.simdi.ts, x.gun) }));
    await b.sakla([...liste.filter((x) => x.ts > b.simdi.ts), ...sonraki].sort((x, y) => x.ts - y.ts));
    // Günlük mesaj hakkı dolduysa hatırlatma kaybolmaz, hak yenilenince gelir.
    if (!(await b.bildir(gelen.map((x) => `🔔 ${b.e(x.metin)}`)))) await b.sakla(liste);
  },
};
