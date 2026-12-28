// Yamanın kapısı: yapay zekânın yazdığı değişikliği uygular ve neye dokunabileceğini sınırlar. Kapıdan geçmek yetmez, ardından denenir.
export const KAYNAK = "video/telegram";

// Para, anahtar, giriş, yayın yetkisi, kayıt katmanı ve onarımın kendisi: bunları yalnız insan değiştirir.
const YASAK_DOSYA = /^(?:kv|runpod|onarim|kaset|anahtar|yedek|deneme|nobetci|site|sosyal\w*|arsiv|model|kapanma|otopilot)\.js$/;
const KORUNAN = /RUNPOD\w*|YOUTUBE_\w+|\w*API_KEY|GITHUB_\w+|TELEGRAM_USER_ID|TELEGRAM_BOT_TOKEN|\w*SECRET\w*|senderId|webhook\w*|\bpod(?:Durdur|Sil|Surdur|Listesi)\b|yeniPodOlustur|uretimPod\w*|POD_ACAN|sessizPodlariDurdur|hepsinikapat|uret_baslat|onay_pod|olustur_pod|sil_pod|ytAccessToken|yayinModu|yt_upload_mode|ytGizlilik|privacyStatus|OTOFABRIKA_MIN_BAKIYE|fabrikaBakiyesi|bosta\w*|anahtar\w*|gizliMi|onKontrol|kaydet|hataYaz|kasetiKapat|gozle|onarim\w*/g;
const YASAK_KOD = [
  [/\beval\b|\bFunction\s*\(|\bimport\s*\(|\brequire\b|\bprocess\b|globalThis|\bWebSocket\b|\bconstructor\b|__proto__/, "çalıştırma ortamına erişen kod"],
  [/\bfetch\s*\(|https?:\/\//, "yeni dış bağlantı"],
  [/\bsetInterval\b|while\s*\(\s*(?:true|1)\s*\)|for\s*\(\s*;\s*;\s*\)/, "bitmeyen döngü"],
  [/CHAT_MEMORY\s*\??\.\s*delete/, "kayıt silme"],
  [/CHAT_MEMORY\s*\??\.\s*put\s*\(\s*["'`](?:uret_|uretim_|yayin_|panel_|diziler|hazir_|otofabrika)/, "ana kayıtları değiştirme"],
];
const GIZLEYEN = /\btry\s*\{|\bcatch\b/;
export const SINIR = { hata: { dosya: 2, satir: 24 }, istek: { dosya: 3, satir: 140 } };

/** "DOSYA: ad" ve BUL / KOY blokları. Dönen: [{ dosya, bul, koy }] */
export function yamaOku(metin) {
  const bloklar = [];
  let dosya = "";
  const parca = /(?:^|\n)[ \t*#`]*DOSYA:[ \t`*]*([\w./-]+)|<{5,}[^\n]*\n([\s\S]*?)\n?={5,}[^\n]*\n([\s\S]*?)\n?>{5,}/g;
  for (const [, ad, bul, koy] of String(metin).replace(/\r/g, "").matchAll(parca)) {
    if (ad) dosya = ad.replace(/^.*\//, "");
    else bloklar.push({ dosya, bul, koy });
  }
  return bloklar;
}

/** Birebir bulunamazsa satır sonu ve girinti farkı bağışlanır. Tek yere uymuyorsa hata yazısı döner. */
function yerlestir(kod, { bul, koy }) {
  if (!bul.trim()) return { hata: "BUL bloğu boş" };
  const n = kod.split(bul).length - 1;
  if (n === 1) return { kod: kod.replace(bul, () => koy) };
  if (n > 1) return { hata: `BUL bloğu dosyada ${n} yerde var, birkaç satır daha ekle` };
  const duz = (s) => s.trim();
  const satirlar = kod.split("\n"), aranan = bul.replace(/^\n+|\n+$/g, "").split("\n").map(duz);
  const yerler = satirlar.flatMap((_, i) => (aranan.every((a, j) => duz(satirlar[i + j] ?? "\0") === a) ? [i] : []));
  if (yerler.length !== 1) return { hata: yerler.length ? `BUL bloğu dosyada ${yerler.length} yerde var, birkaç satır daha ekle` : "BUL bloğu dosyada yok, kodu birebir kopyala" };
  const girinti = (s) => s.match(/^\s*/)[0].length;
  const fark = girinti(satirlar[yerler[0]]) - girinti(bul.replace(/^\n+/, "").split("\n")[0]);
  const yeni = koy.split("\n").map((s) => (fark > 0 && s ? " ".repeat(fark) + s : s.slice(Math.min(-Math.min(fark, 0), girinti(s)))));
  satirlar.splice(yerler[0], aranan.length, ...yeni);
  return { kod: satirlar.join("\n") };
}

const say = (dizi) => dizi.reduce((m, x) => m.set(x, (m.get(x) || 0) + 1), new Map());
const eksilt = (a, b) => {
  const kalan = say(b);
  return a.filter((x) => !kalan.get(x) || (kalan.set(x, kalan.get(x) - 1), false));
};
/** Eklenen ve çıkan satırlar; yer değiştiren satır sayılmaz. */
export function fark(eski, yeni) {
  const a = eski.split("\n").map((s) => s.trim()).filter(Boolean), b = yeni.split("\n").map((s) => s.trim()).filter(Boolean);
  return { eklenen: eksilt(b, a), cikan: eksilt(a, b) };
}

/**
 * Yamayı dosyalara uygular. dosyalar: { "panel.js": kod }. tur: "hata" ya da "istek".
 * Dönen: { yeni: { ad: kod } } ya da { hata: neden }.
 */
export function kapidanGecir(dosyalar, bloklar, tur = "hata") {
  if (!bloklar.length) return { hata: "Yanıtta DOSYA satırı ve BUL/KOY bloğu yok" };
  const yeni = {};
  for (const b of bloklar) {
    if (!Object.hasOwn(dosyalar, b.dosya)) return { hata: `"${b.dosya}" adlı dosya yok` };
    if (YASAK_DOSYA.test(b.dosya)) return { hata: `${b.dosya} korunan dosya, değiştirilemez` };
    const s = yerlestir(yeni[b.dosya] ?? dosyalar[b.dosya], b);
    if (s.hata) return { hata: `${b.dosya}: ${s.hata}` };
    yeni[b.dosya] = s.kod;
  }
  const farklar = Object.entries(yeni).map(([ad, kod]) => fark(dosyalar[ad], kod));
  const eklenen = farklar.flatMap((f) => f.eklenen), cikan = farklar.flatMap((f) => f.cikan);
  const sinir = SINIR[tur];
  if (!eklenen.length && !cikan.length) return { hata: "Yama hiçbir şeyi değiştirmiyor" };
  if (Object.keys(yeni).length > sinir.dosya || eklenen.length + cikan.length > sinir.satir) return { hata: `Yama çok büyük: ${eklenen.length + cikan.length} satır, en çok ${sinir.satir}` };
  const korunan = (d) => d.flatMap((s) => s.match(KORUNAN) || []);
  // Mesaj gönderen yeni satır bot anahtarının adını taşır; anahtarın kendisine başka yerde dokunulamaz.
  const mesajsiz = tur === "istek" ? eklenen.map((s) => s.replace(/(?:tgCall|tgRender)\(\s*(?:o\.)?env\.TELEGRAM_BOT_TOKEN/g, "")) : eklenen;
  const degisen = [...eksilt(korunan(mesajsiz), korunan(cikan)), ...eksilt(korunan(cikan), korunan(eklenen))];
  if (degisen.length) return { hata: `Korunan yere dokunuyor: ${[...new Set(degisen)].slice(0, 3).join(", ")}` };
  for (const [desen, ad] of YASAK_KOD) if (eklenen.some((s) => desen.test(s) && !cikan.some((c) => desen.test(c)))) return { hata: `İzin verilmeyen kod: ${ad}` };
  if (tur === "hata" && eklenen.filter((s) => GIZLEYEN.test(s)).length > cikan.filter((s) => GIZLEYEN.test(s)).length) return { hata: "Hata try/catch ile gizlenemez, nedeni düzeltilmeli" };
  return { yeni, satir: eklenen.length + cikan.length };
}

/** Yamalı bot, yamasız botun yaptığı her işi yapmaya devam etmeli: hatayı "işi atlayarak" kapatan yama geçmez. */
export const eksikIs = (once, sonra) => eksilt(once, sonra);
