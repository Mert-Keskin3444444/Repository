// Onarıcının yapamayıp elle bitirilen işler: defterde "yapamadım" diye kalmasın, onarıcı aynı işi ikinci kez yazmasın.
// Yalnız botun kendi fikirleri ve kendi bulduğu hatalar yazılır; Mert'in isteği buraya girmez (depo herkese açık).
export const ELLE_BITEN = [
  { desen: /^Trend ?Özet/i, durum: "eklendi", not: "Her sabah 08.00'de üç konu, başlık önerisi ve izlenme beklentisi yazıyorum: 🔥 Trend Özeti." },
  { desen: /^Günlük Büyüme Özeti/i, durum: "eklendi", not: "Her akşam 20.00'de izlenme, abone ve en çok izlenen videoyu yazıyorum: 📈 Günlük Büyüme." },
  { desen: /^\/kazanc\b.*Kalan: ?2\.999\.000/i, durum: "eklendi", not: "Para Kazanma Yolu ekranında ne kadar izlenme ve saat kaldığı yazıyor." },
  // Hataları 28 ve 29 Aralık'ta kodda düzeltildi; kayıtları eski olduğu için onarıcı yeniden kurup göremiyordu.
  { desen: /^\/kazanc \(kanal_gunluk\.gun işaretli yazı\)/, durum: "duzelmis", not: "Bu hata artık çıkmıyor." },
  { desen: /^\/basliklar \(videos\.snippet\.title yok\)/, durum: "duzelmis", not: "Bu hata artık çıkmıyor." },
];
const ACIK = ["birakildi", "yetmedi", "yeni", "deneniyor"];
/** Defterde hâlâ açık duran ama elle bitmiş işler: [{ imza, durum, not }]. */
export const elleBitenler = (defter) =>
  defter.filter((k) => k.kendi && ACIK.includes(k.durum)).flatMap((k) => {
    const x = ELLE_BITEN.find((y) => y.desen.test(String(k.yer || "").replace(/<\/?[a-z]+>/gi, "").trim()));
    return x ? [{ imza: k.imza, durum: x.durum, not: x.not }] : [];
  });
