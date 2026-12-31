/**
 * Düşünme yolu: küçük modelin tek başına yapamadığı akıl yürütme adımlarını kod önceden yapar ya da ona sırayla söyler. Hepsi yalnız o mesaj için
 * yönergeye eklenir, sabit yönerge büyümez (söz defteri ve bilgi defteri gibi).
 *   hesap: "10 dolarla kaç gün", "kuyruk kaçta biter" → sonuçlar burada hesaplanır, model yalnız anlatır; çarpıp bölerken yanılıyordu
 *   koşul: "param yeterse başlat yoksa söyle" → koşul DURUM'dan çözülür, tutan kol yapılır
 *   çok iş: "ilkini sil, ikinciyi dikey yap, kaç param var" → hiçbiri atlanmaz, aradaki soru da yanıtlanır
 *   kod, anlatım: dört cümle sınırı kalkar
 */
const kucuk = (x) => String(x).toLocaleLowerCase("tr");
const HESAP = /(?<!\p{L})ka[cç]\s+(?:g[uü]n|video|tane|adet|para(?!\p{L})|dolar|dakika|saat|lira)|ka[cç]ta\s+bit|ne kadar(?:a| s[uü]r| tut| gider| yet)|ka[cç]a\s+(?:mal|gel|patl)|yeter\s+mi|(?:en ge[cç]|ne zaman)\s+(?:\p{L}+\s+){0,2}ba[sş]la|ne zaman bit|(?<!\p{L})hesapla(?!r)/u;
const SAYMA = /ka[cç]\s+\p{L}+\s+(?:\p{L}+\s+)?(?:var|kald|gitti|harca|sonra kapan)/u; // "kuyrukta kaç video var" hesap istemez
const KOSUL = /(?<!\p{L})(?<!ne )(?:yoksa|de[gğ]ilse|yeterse|yetmezse|yetiyorsa|varsa|fazlaysa|azsa|olmazsa|bittiyse|bitmediyse|a[cç][ıi]ksa|kapal[ıi]ysa)(?!\p{L})/u;
const EMIR = /(?<!\p{L})(?:sil|yap|de[gğ]i[sş]tir|al|ekle|yay[ıi]nla|gizle|ba[sş]lat|durdur|kapat|a[cç]|koy|ta[sş][ıi]|s[oö]yle|g[oö]ster|yaz|haz[ıi]rla|[cç][ıi]ks[ıi]n|olsun|ertele|iptal et|[uü]ret|ba[gğ]la|d[uü]zelt)(?!\p{L})/gu;
const KOD_DILI = /(?<!\p{L})(?:html|css|javascript|js|python|sql|regex|json|bash|c\+\+|java|php|excel form[uü]l\p{L}*)(?!\p{L})/u;
const KOD_ISTEGI = /(?<!\p{L})(?:kod(?:u|unu|lar[ıi])?\s+(?:yaz|ver|at|haz[ıi]rla)|kod\s+[oö]rne[gğ]i|script\s+yaz|program\s+yaz|sayfa\s+(?:kodu\s+)?yaz|fonksiyon\s+yaz)/u;
const BOTUN_KODU = /(?<!\p{L})(?:senin|kendi|kendin\p{L}*|botun|koduna|kodundaki|kodunda)(?!\p{L})/u;
const ANLATIM = /(?<!\p{L})(?:anlat(?:sana|[ıi]r m[ıi]s[ıi]n)?|a[cç][ıi]kla(?:sana|r m[ıi]s[ıi]n)?|[oö][gğ]ret(?:sene|ir misin)?|ad[ıi]m ad[ıi]m|detayl[ıi]|uzun uzun|ba[sş]tan sona)(?!\p{L})/u;
const ONERI = /(?<!\p{L})(?:sence|[oö]nerir misin|[oö]nerin|tavsiye|ne yapsam|ne yapal[ıi]m|ne yapmal[ıi]\p{L}*|hangisi(?:ni)?|k[iı]yasla|kar[sş][ıi]la[sş]t[ıi]r|neden sence|mant[ıi]kl[ıi] m[ıi])(?!\p{L})/u;
const ITIRAZ = /(?<!\p{L})(?:[oö]yle de[gğ]il|onu demedim|yanl[ıi][sş] anlad[ıi]n|anlamad[ıi]n|onu sormad[ıi]m|ne alaka|dikkatli oku|iyi d[uü][sş][uü]n)(?!\p{L})/u;

/** Mesajın türleri. Hikâye anlatan uzun yazıda hiçbiri aranmaz: oradaki "yoksa", "anlat" kahramanın sözüdür. */
export function turleri(metin) {
  const x = kucuk(metin).trim();
  if (x.split(/\s+/).length > 45) return {};
  const kod = (KOD_ISTEGI.test(x) || (KOD_DILI.test(x) && /[oö]rnek|yaz|nas[ıi]l|ne i[sş]e|nedir|ne demek|[oö][gğ]ret/u.test(x))) && !BOTUN_KODU.test(x);
  const emir = new Set(x.match(EMIR) || []).size;
  return {
    hesap: HESAP.test(x) && !SAYMA.test(x), kosul: KOSUL.test(x) && emir > 0, cok: emir > 1 && /[,;\n]|(?<!\p{L})(?:ve|sonra|bi(?:r)? ?de|ayr[ıi]ca|de|da)(?!\p{L})/u.test(x),
    kod, anlatim: ANLATIM.test(x) && !kod, oneri: ONERI.test(x), itiraz: ITIRAZ.test(x),
  };
}

/** Büyük modelin önce düşünmesi gereken mesaj mı? Günlük isteklerin çoğu değildir: büyük modelin hakkı senaryoyla ortaktır. */
export const zorMu = (t) => Boolean(t.kosul || t.cok || t.oneri || t.itiraz || t.kod);

const sureYaz = (dk) => (dk < 60 ? `${Math.round(dk)} dakika` : `${Math.floor(dk / 60)} saat${Math.round(dk % 60) ? ` ${Math.round(dk % 60)} dakika` : ""}`);
const para = (n) => `$${n.toFixed(2)}`;
const saatYaz = (ts) => new Date(ts).toLocaleString("tr-TR", { timeZone: "Europe/Istanbul", weekday: "long", hour: "2-digit", minute: "2-digit" });
const sayi = (x, desen) => ((m) => m && Number(m[1].replace(",", ".")))(x.match(desen));
const POD_PAYI_DK = 5; // açılış ve kapanış: ilk H100 denemesinde 28 dakikanın 26,4'ü çizimdi

/**
 * Sorunun gerektirdiği hesaplar, yapılmış hâlde. d: { bakiye, dk, usd: video başına ortalama, kuyruk: { adet, dk, usd }, uretiyor, kira: diskin günlüğü }.
 */
export function hesaplar(metin, d, simdi = Date.now()) {
  if (!d.usd || !d.dk) return [];
  const x = kucuk(metin), l = [], butce = sayi(x, /(\d+(?:[.,]\d+)?)\s*(?:\$|dolar)/u) || (/\$(\d+)/.test(x) ? Number(x.match(/\$(\d+)/)[1]) : 0) || d.bakiye;
  const gunde = sayi(x, /g[uü]n(?:de|l[uü]k)\s+(\d{1,2})/u), adet = sayi(x, /(?<![\d.,])(\d{1,2})\s+(?:tane\s+|adet\s+)?video/u);
  l.push(`Video başına: ${sureYaz(d.dk)}, ${para(d.usd)}.`);
  if (butce) l.push(`${para(butce)} ile en çok ${Math.floor(butce / d.usd)} video çıkar${d.kira ? ` (disk kirası günde ${para(d.kira)}, ayrıca düşer)` : ""}.`);
  if (butce && gunde) l.push(`Günde ${gunde} video: günde ${para(gunde * d.usd)} video${d.kira ? ` + ${para(d.kira)} disk = ${para(gunde * d.usd + d.kira)}` : ""}; ${para(butce)} yaklaşık ${(butce / (gunde * d.usd + (d.kira || 0))).toFixed(1).replace(".", ",").replace(",0", "")} gün yeter.`);
  if (adet && adet !== gunde) l.push(`${adet} video: ${sureYaz(adet * d.dk)}, ${para(adet * d.usd)}.`);
  if (d.kuyruk?.adet) l.push(`Kuyruktaki ${d.kuyruk.adet} işin hepsi: ${sureYaz(d.kuyruk.dk + POD_PAYI_DK)}, ${para(d.kuyruk.usd)}; ${d.uretiyor ? "şu an üretilen bitince sıradakiler başlar" : `şimdi başlarsa ${saatYaz(simdi + (d.kuyruk.dk + POD_PAYI_DK) * 60000)} gibi biter`}.`);
  const saat = x.match(/(?<!\d)([01]?\d|2[0-3])(?:[:.]([0-5]\d))?(?:'?\s?(?:de|da|te|ta)(?!\p{L}))/u);
  if (saat && /en ge[cç]|yeti[sş]|ne zaman ba[sş]la|ka[cç]ta ba[sş]la/u.test(x)) {
    const dk = Number(saat[1]) * 60 + Number(saat[2] || 0) - Math.ceil(d.dk + POD_PAYI_DK + 15), y = (dk + 1440) % 1440;
    l.push(`${saat[1]}:${saat[2] || "00"} için bir video en geç ${String(Math.floor(y / 60)).padStart(2, "0")}:${String(y % 60).padStart(2, "0")}'de başlamalı (15 dakika pay dahil; boş kart beklenirse daha erken).`);
  }
  return l;
}

/** Yönergeye bu mesaj için eklenecek yazı; gerek yoksa "". */
export function yolMetni(t, metin, d, simdi) {
  const h = t.hesap ? hesaplar(metin, d, simdi) : [];
  const l = [
    h.length && `HESAP (yapıldı, bu sayıları kullan, yeniden hesaplama; soruya uyanı söyle ve yaklaşık de):\n${h.join("\n")}`,
    t.kosul && "KOŞULLU İSTEK: koşulu önce DURUM'daki sayıyla kendin çöz. Yalnız tutan kolu yap, ötekini hiç yapma; hangisinin neden tuttuğunu `yap`taki yanit alanına yaz.",
    t.cok && "BİRDEN ÇOK İSTEK: mesajdaki her isteği say, her biri için `islemler`e ayrı öğe yaz, hiçbirini atlama. Arada bilgi de sorduysa yanıtını `yanit` alanına yaz.",
    t.oneri && "ÖNERİ İSTEDİ: genel öğüt sıralama. DURUM'daki ya da `bak` ile okuduğun gerçek sayıya dayanan TEK öneri ver, nedenini ve nasıl yapılacağını söyle.",
    t.kod && "KOD İSTEDİ: bu bir sohbet sorusudur, video ya da bota özellik değildir. Tek cümle açıklama yaz, sonra tam çalışan kodu ``` satırları arasına koy (en çok 40 satır). Dört cümle sınırı burada geçmez.",
    t.anlatim && "ANLATMANI İSTEDİ: ekran açma, kendin anlat. Dört cümle sınırı burada geçmez: sırayla, en çok 8 kısa cümle.",
    t.itiraz && "SENİ YANLIŞ BULDU: önceki yanıtını yineleme. Önceki mesajını kelime kelime yeniden oku, ne istediğini tek cümleyle söyle ve doğrusunu yap.",
  ].filter(Boolean);
  return l.length ? `\n\nBU MESAJ İÇİN\n${l.map((s) => `- ${s}`).join("\n")}` : "";
}
