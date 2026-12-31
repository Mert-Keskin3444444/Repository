/**
 * Düşünme yolu: küçük modelin tek başına yapamadığı akıl yürütme adımlarını kod önceden yapar ya da ona sırayla söyler. Hepsi yalnız o mesaj için
 * yönergeye eklenir, sabit yönerge büyümez (söz defteri ve bilgi defteri gibi).
 *   hesap: "10 dolarla kaç gün", "kuyruk kaçta biter" → sonuçlar burada hesaplanır, model yalnız anlatır; çarpıp bölerken yanılıyordu
 *   koşul: "param yeterse başlat yoksa söyle" → koşul DURUM'dan çözülür, tutan kol yapılır
 *   çok iş: "ilkini sil, ikinciyi dikey yap, kaç param var" → hiçbiri atlanmaz, aradaki soru da yanıtlanır
 *   kanal: "ne yapsam büyür", "hangisi kötü gitmiş" → videoların gerçek sayıları okunup sıralanmış hâlde önüne konur; yoksa genel öğüt veriyordu
 *   kod, anlatım: dört cümle sınırı kalkar
 */
const kucuk = (x) => String(x).toLocaleLowerCase("tr");
const HESAP = /(?<!\p{L})ka[cç]\s+(?:g[uü]n|video|tane|adet|para(?!\p{L})|dolar|dakika|saat|lira)|ka[cç]ta\s+bit|ne kadar(?:a| s[uü]r| tut| gider| yet)|ka[cç]a\s+(?:mal|gel|patl)|yeter\s+mi|(?:en ge[cç]|ne zaman)\s+(?:\p{L}+\s+){0,2}ba[sş]la|ne zaman bit|(?<!\p{L})hesapla(?!r)/u;
const SAYMA = /ka[cç]\s+\p{L}+\s+(?:\p{L}+\s+)?(?:var|kald|gitti|harca|sonra kapan)/u; // "kuyrukta kaç video var" hesap istemez
const KOSUL = /(?<!\p{L})(?<!ne )(?:yoksa|de[gğ]ilse|yeterse|yetmezse|yetiyorsa|varsa|fazlaysa|azsa|olmazsa|bittiyse|bitmediyse|a[cç][ıi]ksa|kapal[ıi]ysa)(?!\p{L})/u;
const EMIR = /(?<!\p{L})(?:sil|yap|de[gğ]i[sş]tir|al|ekle|yay[ıi]nla|gizle|ba[sş]lat|durdur|kapat|a[cç]|koy|ta[sş][ıi]|s[oö]yle|g[oö]ster|yaz|haz[ıi]rla|[cç][ıi]ks[ıi]n|olsun|ertele|iptal et|[uü]ret|ba[gğ]la|d[uü]zelt)(?!\p{L})/gu;
const COK_VIDEO = /\d{1,2}[:.]\d{2}(?!\d).*\d{1,2}[:.]\d{2}(?!\d).*video|(?<!\p{L})(?:ikisi|[uü][cç][uü]|d[oö]rd[uü]|hepsi)\s+de\s+(?:\p{L}|\d)/u; // "20:00 de kedi, 21:00 de köpek videosu, ikisi de 20 saniye"
const KOD_DILI = /(?<!\p{L})(?:html|css|javascript|js|python|sql|regex|json|bash|c\+\+|java|php|excel form[uü]l\p{L}*)(?!\p{L})/u;
const KOD_ISTEGI = /(?<!\p{L})(?:kod(?:u|unu|lar[ıi])?\s+(?:yaz|ver|at|haz[ıi]rla)|kod\s+[oö]rne[gğ]i|script\s+yaz|program\s+yaz|sayfa\s+(?:kodu\s+)?yaz|fonksiyon\s+yaz)/u;
const BOTUN_KODU = /(?<!\p{L})(?:senin|kendi|kendin\p{L}*|botun|koduna|kodundaki|kodunda)(?!\p{L})/u;
const ANLATIM = /(?<!\p{L})(?:anlat(?:sana|[ıi]r m[ıi]s[ıi]n)?|a[cç][ıi]kla(?:sana|r m[ıi]s[ıi]n)?|[oö][gğ]ret(?:sene|ir misin)?|ad[ıi]m ad[ıi]m|detayl[ıi]|uzun uzun|ba[sş]tan sona)(?!\p{L})/u;
const ONERI = /(?<!\p{L})(?:sence|[oö]nerir misin|[oö]nerin|tavsiye|ne yapsam|ne yapal[ıi]m|ne yapmal[ıi]\p{L}*|hangisi(?:ni)?|k[iı]yasla|kar[sş][ıi]la[sş]t[ıi]r|neden sence|mant[ıi]kl[ıi] m[ıi])(?!\p{L})/u;
const ITIRAZ = /(?<!\p{L})(?:[oö]yle de[gğ]il|onu demedim|yanl[ıi][sş] anlad[ıi]n|anlamad[ıi]n|onu sormad[ıi]m|ne alaka|dikkatli oku|iyi d[uü][sş][uü]n)(?!\p{L})/u;

// Kanal sorusu: tek başına yeten söz ("ne çeksem", "hangisi tuttu") ya da genel soru ("ne yapsam", "kötü gitmiş") ile yanında kanal sözü.
// "Hata var ne yapsam", "video iyi gidiyor mu şu an", "Venedik kanalında" kanal sorusu değildir; iş emri veren söz de değildir.
const KANAL_KESIN = /(?<!\p{L})(?:(?:ne|nas[ıi]l bir video)\s+[cç]eks(?:em|ek)|hangi(?:si)?\s+(?:video\p{L}*\s+)?tut(?:tu|mu[sş]|mad[ıi]|mam[ıi][sş])|(?:niye|neden)\s+(?:\p{L}+\s+){0,3}(?:izlenm|tutmu|tutmad)\p{L}*|video\p{L}*\s+(?:\p{L}+\s+){0,2}(?:izlenm[iı]yo|tutm[uı]yo)\p{L}*|en\s+(?:iyi|k[oö]t[uü]|[cç]ok|az)\s+(?:giden|izlenen|tutan)\s+video\p{L}*|kanal(?:[ıi]m[ıi]?z?)?\s+(?:nas[ıi]l|ne durumda))(?!\p{L})/u;
const KANAL_SORU = /(?<!\p{L})(?:ne\s+yaps(?:am|ak)|nas[ıi]l\s+(?:gid|b[uü]y)\p{L}*|(?:iyi|k[oö]t[uü])\s+(?:gid|git)\p{L}*|en\s+(?:iyi|k[oö]t[uü]|[cç]ok|az)|hangi(?:si)?)(?!\p{L})/u;
const KANAL_SOZU = /(?<!\p{L})(?:kanal(?:[ıi]m\p{L}*)?(?=\s+(?:nas|b[uü]y|gid|iyi|k[oö]t|ne|daha))|kanal[ıi]m\p{L}*|izlen(?:m|en|di)\p{L}*|abone\p{L}*|be[gğ]eni\p{L}*|youtube\p{L}*|shorts?\p{L}*|hangi\s+video\p{L}*|video(?:lar|dan|lar[ıi]m)\p{L}*)(?!\p{L})/u;
const KANAL_DISI = /(?<!\p{L})(?:pod|kart(?!\p{L})|h100|a40|[uü]retim|kuyruk|hata|bakiye|para|ucuz|pahal[ıi]|ses(?!\p{L}|s)|sesi|model|a[cç][ıi]lm[ıi]yo|[sş]u an)/u;
const kanalMi = (x) => !KANAL_DISI.test(x) && ![...x.matchAll(EMIR)].some(([e]) => !/s[oö]yle|g[oö]ster/u.test(e)) && (KANAL_KESIN.test(x) || (KANAL_SORU.test(x) && KANAL_SOZU.test(x)));

/** Mesajın türleri. Hikâye anlatan uzun yazıda hiçbiri aranmaz: oradaki "yoksa", "anlat" kahramanın sözüdür. */
export function turleri(metin) {
  const x = kucuk(metin).trim();
  if (x.split(/\s+/).length > 45) return {};
  const kod = (KOD_ISTEGI.test(x) || (KOD_DILI.test(x) && /[oö]rnek|yaz|nas[ıi]l|ne i[sş]e|nedir|ne demek|[oö][gğ]ret/u.test(x))) && !BOTUN_KODU.test(x);
  const emir = new Set(x.match(EMIR) || []).size;
  return {
    hesap: HESAP.test(x) && !SAYMA.test(x), kosul: KOSUL.test(x) && emir > 0, cok: COK_VIDEO.test(x) || (emir > 1 && /[,;\n]|(?<!\p{L})(?:ve|sonra|bi(?:r)? ?de|ayr[ıi]ca|de|da)(?!\p{L})/u.test(x)),
    kod, anlatim: ANLATIM.test(x) && !kod, oneri: ONERI.test(x), itiraz: ITIRAZ.test(x), kanal: kanalMi(x),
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
 * Sorunun gerektirdiği hesaplar, yapılmış hâlde. d: { bakiye, dk, usd: video başına ortalama, kuyruk: { adet, dk, usd }, uretiyor, kira: diskin günlüğü, kanal: kanalOzeti'nin yazısı }.
 */
export function hesaplar(metin, d, simdi = Date.now()) {
  if (!d.usd || !d.dk) return [];
  const x = kucuk(metin), l = [], butce = sayi(x, /(\d+(?:[.,]\d+)?)\s*(?:\$|dolar)/u) || (/\$(\d+)/.test(x) ? Number(x.match(/\$(\d+)/)[1]) : 0) || d.bakiye;
  const gunde = sayi(x, /g[uü]n(?:de|l[uü]k)\s+(\d{1,2})/u), adet = sayi(x, /(?<![\d.,])(\d{1,2})\s+(?:tane\s+|adet\s+)?video/u);
  const saat = x.match(/(?<!\d)([01]?\d|2[0-3])(?:[:.]([0-5]\d))?(?:'?\s?(?:de|da|te|ta)(?!\p{L}))/u);
  if (saat && /en ge[cç]|yeti[sş]|ne zaman ba[sş]la|ka[cç]ta ba[sş]la/u.test(x)) {
    const dk = Number(saat[1]) * 60 + Number(saat[2] || 0) - Math.ceil(d.dk + POD_PAYI_DK + 15), y = (dk + 1440) % 1440;
    // Tek satır: yanında başka sayı görünce küçük model payı atlayıp kendisi çıkarıyordu.
    return [`${saat[1]}:${saat[2] || "00"} için bir video en geç ${String(Math.floor(y / 60)).padStart(2, "0")}:${String(y % 60).padStart(2, "0")}'de başlamalı (15 dakika pay dahil; boş kart beklenirse daha erken).`];
  }
  l.push(`Video başına: ${sureYaz(d.dk)}, ${para(d.usd)}.`);
  if (butce) l.push(`${para(butce)} ile en çok ${Math.floor(butce / d.usd)} video çıkar${d.kira ? ` (disk kirası günde ${para(d.kira)}, ayrıca düşer)` : ""}.`);
  if (butce && gunde) l.push(`Günde ${gunde} video: günde ${para(gunde * d.usd)} video${d.kira ? ` + ${para(d.kira)} disk = ${para(gunde * d.usd + d.kira)}` : ""}; ${para(butce)} yaklaşık ${(butce / (gunde * d.usd + (d.kira || 0))).toFixed(1).replace(".", ",").replace(",0", "")} gün yeter.`);
  if (adet && adet !== gunde) l.push(`${adet} video: ${sureYaz(adet * d.dk)}, ${para(adet * d.usd)}.`);
  if (d.kuyruk?.adet) l.push(`Kuyruktaki ${d.kuyruk.adet} işin hepsi: ${sureYaz(d.kuyruk.dk + POD_PAYI_DK)}, ${para(d.kuyruk.usd)}; ${d.uretiyor ? "şu an üretilen bitince sıradakiler başlar" : `şimdi başlarsa ${saatYaz(simdi + (d.kuyruk.dk + POD_PAYI_DK) * 60000)} gibi biter`}.`);
  return l;
}

const OTURMA_GUN = 2; // yeni videonun izlenmesi daha oturmamıştır, kötü gitti sayılmaz
/**
 * Kanalın gerçek sayıları, sıralanmış hâlde: hangisi iyi, hangisi zayıf modele bırakılmaz. kanal: { abone, izlenme }; videolar: YouTube'un verdiği liste;
 * olcu(id): o videonun izlenme süresi ve bırakıldığı yer; ders: video koçunun ölçtüğü ders. Yayında video yoksa "".
 */
export function kanalOzeti({ kanal, videolar, olcu = () => "", ders = "" }, simdi = Date.now()) {
  const l = videolar.filter((v) => v.status?.privacyStatus === "public").map((v) => {
    const ts = Date.parse(v.snippet?.publishedAt) || simdi;
    return { ad: `"${String(v.snippet?.title || "").replace(/\s+/g, " ").slice(0, 60)}"`, n: Number(v.statistics?.viewCount || 0), begeni: Number(v.statistics?.likeCount || 0), ts, gun: (simdi - ts) / GUN_MS, olcu: olcu(v.id) };
  }).sort((a, b) => b.ts - a.ts);
  if (!l.length) return "";
  const sayi = (n) => n.toLocaleString("tr-TR"), once = (g) => (g < 1 ? `${Math.max(1, Math.round(g * 24))} saat önce` : `${Math.round(g)} gün önce`);
  const oturan = l.filter((v) => v.gun >= OTURMA_GUN).sort((a, b) => b.n - a.n), ort = oturan.reduce((t, v) => t + v.n, 0) / (oturan.length || 1);
  const yaz = (v) => `${v.ad} ${sayi(v.n)} izlenme, ${v.begeni} beğeni, ${once(v.gun)}${v.olcu ? ` (${v.olcu})` : ""}`;
  return [
    `Kanal: ${sayi(kanal.abone)} abone, toplam ${sayi(kanal.izlenme)} izlenme. Son yayın ${once(l[0].gun)}.`,
    ...(oturan.length > 2 ? [`Oturmuş ${oturan.length} videonun ortalaması ${sayi(Math.round(ort))} izlenme.`, `En iyi giden: ${yaz(oturan[0])}.`, `İkinci: ${yaz(oturan[1])}.`, `En zayıf: ${yaz(oturan.at(-1))}.`] : []),
    `Son beş yayın: ${l.slice(0, 5).map((v) => `${v.ad} ${sayi(v.n)}, ${once(v.gun)}`).join("; ")}.`,
    ders && `Ölçülen ders: ${ders}.`,
  ].filter(Boolean).join("\n");
}

const GUN_MS = 86400000;
const CIKIS = /(?<!\p{L})(?:[cç][ıi]ks[ıi]n|yay[ıi]nla(?!n?d|n?m)|yay[ıi]na\s+(?:gir|al|ver)|payla[sş](?!t|[ıi]ld|[ıi]yo))/u;
const SAATLER = /(?:(?<![\p{L}])(?<gun>bug[uü]n|yar[ıi]n|(?:[oö]b[uü]r|ertesi) g[uü]n|pazartesi|sal[ıi]|[cç]ar[sş]amba|per[sş]embe|cumartesi|cuma|pazar)\s+)?(?:(?<vakit>sabah|[oö][gğ]leden sonra|[oö][gğ]len?|ak[sş]am|gece)\p{L}*\s+)?(?:saat\s+)?(?<![\d.,:])(?<sa>[01]?\d|2[0-4])(?:[:.](?<dk>[0-5]\d))?(?:\s*['’]?\s?(?:de|da|te|ta)(?!\p{L})|(?<=[:.]\d\d)(?=\s*(?:ve|ile|,)\s*\d{1,2}[:.]\d\d))/gu;
/**
 * "Yarın 20:00 de kedi, 21:00 de köpek videosu çıksın" → iki yayın anı, yazılış sırasıyla; söylenmeyen gün ve vakit öncekinden sürer.
 * Tek saat ya da yayın sözü yoksa [], o zaman takvim.js yayinOku geçerlidir. oku: yayinOku.
 */
export function yayinlariOku(metin, oku, simdi = Date.now()) {
  const x = kucuk(metin);
  if (!CIKIS.test(x) || x.split(/\s+/).length > 60) return [];
  let gun = "", vakit = "", onceki = 0;
  const l = [...x.matchAll(SAATLER)].map(({ groups: g }) => {
    if (g.gun) [gun, vakit] = [g.gun, ""];
    vakit = g.vakit || vakit;
    const v = /^0/.test(g.sa) && !g.vakit && (!vakit || Number(g.sa) < 6) ? "sabah" : vakit, soz = `${v} ${g.sa}:${g.dk || "00"} de yayınla`; // "01:00" gece birdir, öğleden sonra bir değil
    let an = oku(`${gun} ${soz}`.trim(), simdi) || (g.gun ? 0 : oku(soz.trim(), simdi));
    if (an && !g.gun && an <= onceki && (Number(g.sa) % 24) < 6) an += GUN_MS; // 23:00'ten sonra söylenen 01:00 ertesi gündür
    return (onceki = an);
  });
  return l.length > 1 && l.every(Boolean) ? l : [];
}

/** Yalnız hesap soran mesajın arkasına yazılan not: küçük model "en geç kaçta başlatmam gerek" sözünü yeni video sanıyor ya da payı atlayıp kendi hesabını yapıyordu. */
export const hesapNotu = (l) => `\n\n[Bot notu: Mert hesap soruyor, iş istemiyor. Hesap yapıldı:\n${l.map((x) => `- ${x}`).join("\n")}\nSorduğuna uyan sonucu en çok 3 kısa cümleyle söyle; burada yoksa DURUM'dan yanıtla. Sayıları değiştirme, yeniden hesaplama, sormadığını yazma. Yazdığı bir hikâyeyse yalnız HİKÂYE yaz.]`;
const SAYILAR = /\d{1,2}:\d{2}|\d+(?:[.,]\d+)?/g;
/**
 * Modelin yazdığı her sayı kaynakta var mı? Küçük model hazır hesabı görüp yine kendi hesabını yazabiliyor: 19:28 yerine 19:48 dedi. Tutmuyorsa kodun
 * cümlesi gider. Yuvarlama sayılır ("2,9 gün" yerine "3 gün"), saat birebir aranır.
 */
export function sayilarTutar(cevap, kaynak) {
  const oku = (x) => (String(x).match(SAYILAR) || []), sayi = (x) => Number(x.replace(",", "."));
  const var_ = oku(kaynak), saatler = new Set(var_.filter((x) => x.includes(":"))), n = var_.filter((x) => !x.includes(":")).map(sayi);
  return oku(cevap).every((x) => (x.includes(":") ? saatler.has(x) : n.some((y) => y === sayi(x) || Math.round(y) === sayi(x))));
}
/** Kısa ve botun işi üzerine hesap sorusu mu? Hikâyedeki "kaç gün kaldığını bilmiyor" değildir. */
export const hesapSorusuMu = (metin) => metin.split(/\s+/).length <= 16 && /video|dolar|\$|(?<!\p{L})para(?!\p{L}{3})|kuyruk|s[ıi]rada|ba[sş]la|(?<!\p{L})bite|yeter|[uü]ret|bakiye|(?<!\p{L})tutar/iu.test(metin);

/** Üretim yetişsin diye en az iki saat sonraki yayın saati (İstanbul): "bugün 18:00" ya da "yarın 12:00". */
export function yayinSaati(simdi = Date.now()) {
  const saat = (simdi / 3600000 + 3) % 24, s = [12, 15, 18, 21].find((x) => x - saat >= 2);
  return s ? `bugün ${s}:00` : "yarın 12:00";
}

/** Yönergeye bu mesaj için eklenecek yazı; gerek yoksa "". */
export function yolMetni(t, metin, d, simdi) {
  const h = t.hesap ? hesaplar(metin, d, simdi) : [];
  const l = [
    d.kanal && `KANALIN GERÇEK SAYILARI (şimdi okundu, sıralaması yapıldı; yanıtını buna dayandır, en az bir videoyu adı ve sayısıyla an, sayı uydurma):\n${d.kanal}`,
    h.length && `HESAP (yapıldı, bu sayıları kullan, yeniden hesaplama; soruya uyanı söyle ve yaklaşık de):\n${h.join("\n")}`,
    t.kosul && "KOŞULLU İSTEK: koşulu önce DURUM'daki sayıyla kendin çöz. Yalnız tutan kolu yap, ötekini hiç yapma; hangisinin neden tuttuğunu `yap`taki yanit alanına tam cümleyle yaz.",
    t.cok && "BİRDEN ÇOK İSTEK: mesajdaki her isteği say, her biri için `islemler`e ayrı öğe yaz, hiçbirini atlama. Arada bilgi de sorduysa yanıtını `yanit` alanına tam cümleyle yaz.",
    (t.cok || t.kosul) && d.bakiye > 0 && /(?<!\p{L})para(?:m|m[ıi]z|n[ıi]n)?(?!\p{L})|bakiye|cebimde|kasa(?:da|m)/iu.test(metin) && `PARASINI DA SORDU: "param" RunPod bakiyesidir, ${para(d.bakiye)}. Sorduysa \`yanit\` alanına "Hesabında ${para(d.bakiye)} var." yaz.`, // küçük model "param"ı parametre sanıyordu
    d.kanal && (t.oneri || /ne yapsam|ne [cç]eksem/iu.test(metin)) && `ÖNERİ İSTEDİ: en iyi giden iki videonun ortak yanını (konu, kahraman, duygu) söyle, ona benzeyen TEK yeni video konusu öner, yayın saati olarak ${yayinSaati(simdi)} de. İş başlatma, komut adı yazma; son cümlen "İstersen kuyruğa yazayım mı?" olsun.`,
    !d.kanal && t.oneri && "ÖNERİ İSTEDİ: genel öğüt sıralama. DURUM'daki ya da `bak` ile okuduğun gerçek sayıya dayanan TEK öneri ver, nedenini ve nasıl yapılacağını söyle.",
    t.kod && "KOD İSTEDİ: bu bir sohbet sorusudur, video ya da bota özellik değildir. Tek cümle açıklama yaz, sonra tam çalışan kodu ``` satırları arasına koy (en çok 40 satır). Dört cümle sınırı burada geçmez.",
    t.anlatim && "ANLATMANI İSTEDİ: ekran açma, kendin anlat. Dört cümle sınırı burada geçmez: sırayla, en çok 8 kısa cümle.",
    t.itiraz && "SENİ YANLIŞ BULDU: önceki yanıtını yineleme. Önceki mesajını kelime kelime yeniden oku, ne istediğini tek cümleyle söyle ve doğrusunu yap.",
  ].filter(Boolean);
  return l.length ? `\n\nBU MESAJ İÇİN\n${l.map((s) => `- ${s}`).join("\n")}` : "";
}
