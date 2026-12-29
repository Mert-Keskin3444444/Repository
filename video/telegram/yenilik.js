/**
 * Yenilikler (/yenilikler): son eklenen özellikler tek yerde, her biri kendi ekranını açan düğmesiyle. Hiçbir şeyi kendisi açmaz.
 * Yeni özellik BOLUMLER'deki yerine bir satırla girer: [ad, ne işe yarar, komut]; komutu "" olanın ekranı yoktur, nasıl kullanıldığı yazar.
 * Bölümde en çok altı düğme olur (tests/yenilik_worker.test.mjs sayar).
 */
import { TARZLAR } from "./tarz.js";
import { ANA, ciz, dugme } from "./panel.js";

export const BOLUMLER = [
  {
    ad: "🪄 Video yaparken",
    satirlar: [
      ["🎨 Görünümler", `Gerçekçi, 3D, çizgi film, resim ve piksel: ${Object.keys(TARZLAR).length} tarz, örnek resimleriyle.`, "/uret_sihirbaz"],
      ["⏪ Sonu Başta", "Video çözümden hemen önceki anla açılır, sonra başa döner.", "/video_ayar acilis"],
      ["🎚 Ayar Takımları", "Süre, ses ve kalite ayarlarını adla sakla, tek dokunuşla geç.", "/takim"],
      ["⭐ Kahramanlarım", "Fotoğrafını attığın hayvan, oyuncak, eşya ya da çizim filmin kahramanı olur.", "/foto"],
      ["🛍 Ürün Tanıtımı", "Ürününün fotoğrafından reklam videosu.", "/tanitim"],
      ["📖 Tahmini süre ve ücret", "Senaryo hazır olunca ve işin kartında kendiliğinden yazar.", ""],
    ],
  },
  {
    ad: "🎙 Ses ve müzik",
    satirlar: [
      ["🎙 Ses Klonlama", "Videoyu senin sesin ya da izin aldığın birinin sesi anlatır.", "/sesim"],
      ["🎼 Kendi Müziğim", "Yüklediğin müzik anlatımın altında çalar.", "/muzigim"],
      ["🌍 Yabancı Dilde Sürüm", "Aynı video bağlı hesabına İngilizce, İspanyolca ya da Almanca anlatımla gider.", "/sosyal"],
      ["🗣 Okunuş Defteri", "Yanlış okunan adı bir kez düzelt, hep öyle okunur.", "/telaffuz"],
    ],
  },
  {
    ad: "🎛 Biten video",
    satirlar: [
      ["🎞 Sahneyi Değiştir", "Videonun kartından yalnız beğenmediğin sahne yeniden çizilir. Yazman da yeter: “2. sahnede yağmur yağsın”.", "/gecmis"],
      ["🌍 Başka Dilde Yap", "Aynı kartta Çizmeden Düzelt'in içinde: ses, müzik, altyazı ve dil değişir, görüntü yeniden çizilmez.", ""],
      ["🚦 Kalite Kapısı", "Kusurlu çıkan video herkese açılmaz, nedeniyle sana gelir. Yayın Modu'ndan açılır.", "/yayin_mod"],
      ["🔎 Video İncelemeleri", "Bot biten her videoyu izler, kendi bulduğu ve senin yazdığın kusura göre sonrakini ayarlar.", "/inceleme"],
    ],
  },
  {
    ad: "📲 Yayın ve kanal",
    satirlar: [
      ["📲 Sosyal Medya", "TikTok, Instagram, Telegram kanalı ve başka YouTube kanalları; gün ve saat kendiliğinden.", "/sosyal"],
      ["🔭 İlham Kanalları", "Beğendiğin kanallarda tutan yapıdan özgün fikir.", "/ilham"],
      ["🗓 Haftalık Plan", "Haftanın konularını gün gün hazırlar.", "/plan"],
      ["🏅 Karne", "Neyin tuttuğunu çıkarır, sonraki videoları ona göre ayarlar.", "/karne"],
      ["💬 Yorumlar", "Gelen yoruma yanıt önerir, sen onaylarsın.", "/yorumlar"],
    ],
  },
  {
    ad: "🤖 Bot kendi kendine",
    satirlar: [
      ["🔑 Key'ler", "Bota yalnız key'i olan girer. Süreli kullanıcı ve admin key'i aç, kim kullanıyor gör.", "/key"],
      ["✈️ Otopilot", "Seçtiğin saatlerde, verdiğin bütçe kadar üretir. Yalnız sen açarsın.", "/otopilot"],
      ["🧰 Hata Defteri", "Bot kendi hatasını bulur, kodunu düzeltir ve sana yazar.", "/onarim"],
      ["🧩 Özelliklerim", "Bota yeni özellik iste, kendisi yazıp eklesin.", "/ozellikler"],
      ["📍 Nerede Kaldık", "Kapanıp açılsa da kaldığı yeri bilir.", "/nerede"],
      ["📘 Tek Başına Kullanma", "Bir sorunda ne yapacağın: bakiye, bağlantı, yedek, key.", "/devir"],
      ["🆘 Ekran görüntüsü yardımı", "Takıldığın ekranın görüntüsünü at, neye basacağını söylerim.", ""],
    ],
  },
];

const SAYFA = "/yenilikler";
const ikiserli = (tuslar) => Array.from({ length: Math.ceil(tuslar.length / 2) }, (_, i) => tuslar.slice(i * 2, i * 2 + 2));

async function yenilikEkrani(o, no) {
  const bolum = BOLUMLER[no - 1];
  if (!bolum)
    return ciz(
      o,
      ["🆕 <b>YENİLİKLER</b>", "Son eklenenler. Bölüme bas, denemek istediğini aç.", "", ...BOLUMLER.map((b) => `<b>${b.ad}</b>\n${b.satirlar.map(([ad]) => ad.replace(/^\S+ /, "")).join(", ")}`)],
      [...ikiserli(BOLUMLER.map((b, i) => dugme(b.ad, `${SAYFA} ${i + 1}`))), [dugme("🧭 Rehber", "/rehber"), ANA]]
    );
  return ciz(
    o,
    [`🆕 <b>${bolum.ad.replace(/^\S+ /, "").toLocaleUpperCase("tr")}</b>`, "", ...bolum.satirlar.map(([ad, ne]) => `<b>${ad}</b>\n${ne}`)],
    [...ikiserli(bolum.satirlar.filter(([, , komut]) => komut).map(([ad, , komut]) => dugme(ad, komut))), [dugme("⬅ Yenilikler", SAYFA), ANA]]
  );
}

/** Yenilikler komutuysa çalıştırıp true döner. */
export async function yenilikKomutu(cmd, parts, o) {
  if (cmd !== SAYFA) return false;
  await yenilikEkrani(o, Number(parts[1]) || 0);
  return true;
}
