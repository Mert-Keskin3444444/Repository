/**
 * Düşünme yolu: küçük modelin tek başına yapamadığı akıl yürütme adımlarını kod önceden yapar ya da ona sırayla söyler. Hepsi yalnız o mesaj için
 * yönergeye eklenir, sabit yönerge büyümez (söz defteri ve bilgi defteri gibi).
 *   hesap: "10 dolarla kaç gün", "kuyruk kaçta biter" → sonuçlar burada hesaplanır, model yalnız anlatır; çarpıp bölerken yanılıyordu
 *   koşul: "param yeterse başlat yoksa söyle" → koşul DURUM'dan çözülür, tutan kol yapılır
 *   çok iş: "ilkini sil, ikinciyi dikey yap, kaç param var" → hiçbiri atlanmaz, aradaki soru da yanıtlanır
 *   kanal: "ne yapsam büyür", "hangisi kötü gitmiş" → videoların gerçek sayıları okunup sıralanmış hâlde önüne konur; yoksa genel öğüt veriyordu
 *   durum: "pod açık mı", "sırada ne var" → yanıtı kayıttadır, cümlesini kod yazar
 *   duygu: "canım sıkkın, izlenmiyo" → konuşulur, ekran açılmaz
 *   kod, anlatım: dört cümle sınırı kalkar
 */
import { kodTuru } from "./kod_sozu.js";
import { gunSaat as saatYaz } from "./zaman_yaz.js";

// Söz arayan desenlerde harf [a-zA-ZÀ-ɏ] diye yazılır: \p{L} bütün dünya yazılarını kapsar ve ilk kullanımda desen başına 1-10 ms derlenir, mesajın
// bütün hakkı 10 ms'dir. Yabancı yazıdaki adları toplayan ya da temizleyen desenlerde \p{L} kalır.
const kucuk = (x) => String(x).toLocaleLowerCase("tr");
const HESAP = /(?<![a-zA-ZÀ-ɏ])ka[cç]\s+(?:g[uü]n|video|tane|adet|para(?![a-zA-ZÀ-ɏ])|dolar|dakika|saat|lira)|ka[cç]ta\s+bit|ne kadar(?:a| s[uü]r| tut| gider| yet)|ka[cç]a\s+(?:mal|gel|patl)|yeter\s+mi|(?:en ge[cç]|ne zaman)\s+(?:[a-zA-ZÀ-ɏ]+\s+){0,2}ba[sş]la|ne zaman bit|(?<![a-zA-ZÀ-ɏ])hesapla(?!r)/u;
const SAYMA = /ka[cç]\s+[a-zA-ZÀ-ɏ]+\s+(?:[a-zA-ZÀ-ɏ]+\s+)?(?:var|kald|gitti|harca|sonra kapan)/u; // "kuyrukta kaç video var" hesap istemez
// Mert poda "vds" de der, soru ekini de bitişik yazar ("pod açıkmı", "para yiyomu"). "Çamaşır makinesi çalışıyor mu" pod sorusu değildir.
const SORU_EKI = String.raw`\s*m[ıiuü](?:y[dm][a-zA-ZÀ-ɏ]*)?(?![a-zA-ZÀ-ɏ])`, PODLAR = String.raw`(?<![a-zA-ZÀ-ɏ])(?:pod|vds|sunucu|h100)[a-zA-ZÀ-ɏ]*|(?<![a-zA-ZÀ-ɏ])makine(?![a-zA-ZÀ-ɏ])`;
// Söz iki sırayla da gelir: "pod açık mı", "açık mı pod". Kapalı deseninde "açık mı (yoksa) kapalı mı" da geçer.
const podDeseni = (hal, arada = "") => new RegExp(String.raw`(?:${PODLAR}|^makine[a-zA-ZÀ-ɏ]*)\s+(?:[a-zA-ZÀ-ɏ]+\s+){0,2}?${arada}(?:${hal})${SORU_EKI}|(?<![a-zA-ZÀ-ɏ])(?:${hal})${SORU_EKI}\s+(?:[a-zA-ZÀ-ɏ]+\s+)?(?:${PODLAR})$`, "u");
const ACIK_HAL = String.raw`a[cç][ıi]k(?:\s+(?:kalm[ıi][sş]|kald[ıi]|unutulmu[sş]))?|a[cç][ıi]ld[ıi]|[cç]al[ıi][sş][ıi]yo[a-zA-ZÀ-ɏ]*?|duruyo[a-zA-ZÀ-ɏ]*?`;
const POD_ACIK = podDeseni(ACIK_HAL), POD_KAPALI = podDeseni("kapal[ıi]|kapand[ıi]|kapanm[ıi][sş]|kapat[ıi]ld[ıi]|kapatt[ıi]n|durdu", String.raw`(?:(?:${ACIK_HAL})${SORU_EKI}\s+(?:yoksa\s+)?)?`);
const PARA_YIYOR = new RegExp(String.raw`(?<![a-zA-ZÀ-ɏ])para\s+(?:yiyo|gidiyo|yaz[ıi]yo|harc[ıi]yo)[a-zA-ZÀ-ɏ]*?${SORU_EKI}`, "u");
const SIRA_SORU = new RegExp(String.raw`(?<![a-zA-ZÀ-ɏ])(?:s[ıi]rada|kuyrukta)\s+(?:(?:ne(?:ler)?|hangi[a-zA-ZÀ-ɏ]*)\s*(?:[a-zA-ZÀ-ɏ]+\s+)?(?:var|bekliyo[a-zA-ZÀ-ɏ]*|kald[ıi])(?![a-zA-ZÀ-ɏ])|ka[cç]\s+(?:tane\s+)?(?:(?:i[sş]|video)\s+)?(?:var|bekliyo[a-zA-ZÀ-ɏ]*|kald[ıi])(?![a-zA-ZÀ-ɏ])|(?:bi[r]?\s*)?[sş]ey\s+(?:[a-zA-ZÀ-ɏ]+\s+)?var${SORU_EKI})|(?<![a-zA-ZÀ-ɏ])kuyruk\s+bo[sş]${SORU_EKI}`, "u");
const podSorusu = (x) => POD_ACIK.test(x) || POD_KAPALI.test(x) || PARA_YIYOR.test(x);
// "Bi video yüklenememiş niye": küçük model nedeni "internet bağlantın" diye uyduruyordu. Fotoğraf, ses ve öteki hesapların yüklemesi bu soru değildir.
const YUKLEME = /(?<![a-zA-ZÀ-ɏ])y[uü]kle(?:(?:ne?|ye)?me(?:mi[sş]|d[iı]|z)|(?:ne?|ye)?m[iı]yo)[a-zA-ZÀ-ɏ]*/u, NIYE = /(?<![a-zA-ZÀ-ɏ])(?:ni[yç]e|neden|ni[cç]in|sebe[pb][a-zA-ZÀ-ɏ]*|ne oldu|noldu)(?![a-zA-ZÀ-ɏ])/u;
const BASKA_YUKLEME = /(?<![a-zA-ZÀ-ɏ])(?:insta[a-zA-ZÀ-ɏ]*|ig|tik\s*tok[a-zA-ZÀ-ɏ]*|tt|face[a-zA-ZÀ-ɏ]*|foto[a-zA-ZÀ-ɏ]*|resim[a-zA-ZÀ-ɏ]*|g[oö]rsel[a-zA-ZÀ-ɏ]*|kapa[kğ][a-zA-ZÀ-ɏ]*|ses[a-zA-ZÀ-ɏ]*|m[uü]zi[kğ][a-zA-ZÀ-ɏ]*|altyaz[a-zA-ZÀ-ɏ]*|sayfa[a-zA-ZÀ-ɏ]*|site[a-zA-ZÀ-ɏ]*|bot[a-zA-ZÀ-ɏ]*|uygulama[a-zA-ZÀ-ɏ]*|model[a-zA-ZÀ-ɏ]*|internet[a-zA-ZÀ-ɏ]*|ekran[a-zA-ZÀ-ɏ]*|panel[a-zA-ZÀ-ɏ]*|men[uü][a-zA-ZÀ-ɏ]*|s[uü]re[a-zA-ZÀ-ɏ]*|h[ıi]z[a-zA-ZÀ-ɏ]*)(?![a-zA-ZÀ-ɏ])/u;
const VIDEO_ADI = /(?<![a-zA-ZÀ-ɏ])(?:video[a-zA-ZÀ-ɏ]*|youtube[a-zA-ZÀ-ɏ]*|yt|shorts?)(?![a-zA-ZÀ-ɏ])/u, DOLGU = /(?<![a-zA-ZÀ-ɏ])(?:bi|bir|bu|[sş]u|o|son|en|h[aâ]l[aâ]|ya|la|abi|kanka|acaba|ki|ne|neymi[sş]|oldu|yine|gene|d[uü]nk[uü]|bug[uü]nk[uü]|sabahki|ak[sş]amki|s[oö]yle)(?![a-zA-ZÀ-ɏ])/gu;
/** Sözde video ya da YouTube geçmiyorsa başka bir ad da geçmemeli: "gemiye yükleyemediği sandık neden ağır" bir hikâyedir. */
const yuklenemediMi = (x) => YUKLEME.test(x) && NIYE.test(x) && !BASKA_YUKLEME.test(x) && (VIDEO_ADI.test(x) || !/\p{L}{2}/u.test(x.replace(YUKLEME, " ").replace(NIYE, " ").replace(DOLGU, " ")));
const DUYGU = /(?<![a-zA-ZÀ-ɏ])(?:can[ıi]m\s+(?:[cç]ok\s+)?s[ıi]k[a-zA-ZÀ-ɏ]*|moral[a-zA-ZÀ-ɏ]*\s+(?:[cç]ok\s+)?(?:bozuk|bozul|s[ıi]f[ıi]r)[a-zA-ZÀ-ɏ]*|b[ıi]kt[ıi]m|heves[a-zA-ZÀ-ɏ]*\s+(?:kalmad|ka[cç]t)[a-zA-ZÀ-ɏ]*|[uü]zg[uü]n[uü]m|pes\s+edi?yo[a-zA-ZÀ-ɏ]*)(?![a-zA-ZÀ-ɏ])/u;
// "Bıktım eller hep bozuk" dert değil video şikâyetidir, kusur kaydı açılır. "Moralim bozuk"taki "bozuk" sayılmasın diye duygu sözü önce çıkarılır.
const SIKAYET = /(?<![a-zA-ZÀ-ɏ])(?:el(?:i|in|ler[a-zA-ZÀ-ɏ]*)?|kol(?:u|lar[a-zA-ZÀ-ɏ]*)?|parma[kğ][a-zA-ZÀ-ɏ]*|y[uü]z(?:[uü]|[uü]n|ler[a-zA-ZÀ-ɏ]*)?|g[oö]z(?:[uü]|ler[a-zA-ZÀ-ɏ]*)|sa[cç](?:[ıi]|lar[a-zA-ZÀ-ɏ]*)|ses(?:i|ler[a-zA-ZÀ-ɏ]*)?|bozu[kl][a-zA-ZÀ-ɏ]*|kusur[a-zA-ZÀ-ɏ]*|hata[a-zA-ZÀ-ɏ]*)(?![a-zA-ZÀ-ɏ])/u;
// Fiyatı sorulan şey bizim video ya da pod değil: başka ürün, kur, hikâyedeki para. "youtube premium kaç para"ya video hesabı, "iphone kaç dolar"a pod ücreti yazılıyordu.
const FIYAT = /(?<![a-zA-ZÀ-ɏ])(?:ka[cç]\s+(?:para|dolar|lira|tl|euro|kuru[sş])|fiyat[a-zA-ZÀ-ɏ]*|[uü]cret[a-zA-ZÀ-ɏ]*|ne kadar(?=\W*$|\s+(?:para|eder|ediyo|tut|[oö]d[uü]yo)[a-zA-ZÀ-ɏ]*))(?![a-zA-ZÀ-ɏ])/u;
const BASKA_URUN = /(?<![a-zA-ZÀ-ɏ])(?:premium|iphone|samsung|xiaomi|telefon[a-zA-ZÀ-ɏ]*|tablet|televizyon|laptop|araba[a-zA-ZÀ-ɏ]*|bilet[a-zA-ZÀ-ɏ]*|netflix|spotify|chatgpt|gpt|claude|gemini|midjourney|seedance|runway|kling|veo|sora|capcut|elevenlabs|higgsfield|buffer|groq|cloudflare|github|abonelik|d[oö]viz|alt[ıi]n|euro|sat[ıi]n\s+al[a-zA-ZÀ-ɏ]*|evde\s+al[a-zA-ZÀ-ɏ]*|hik[aâ]ye(?:de|deki)|filmde|masalda|(?:dolar|euro)\s+ka[cç]\s+(?:tl|lira)|dolar\s+ka[cç]\s+(?:tl|lira))(?![a-zA-ZÀ-ɏ])/u;
const BIZIM_FIYAT = /(?<![a-zA-ZÀ-ɏ])(?:videoya|videoda|videonun|pod[a-zA-ZÀ-ɏ]*|vds[a-zA-ZÀ-ɏ]*|bakiye[a-zA-ZÀ-ɏ]*|kuyruk[a-zA-ZÀ-ɏ]*|harcad[a-zA-ZÀ-ɏ]*)(?![a-zA-ZÀ-ɏ])/u;
export const baskaFiyat = (metin) => FIYAT.test(kucuk(metin)) && BASKA_URUN.test(kucuk(metin)) && !BIZIM_FIYAT.test(kucuk(metin));
// Buffer ile yapay zekânın ücretini bilgi defteri bilir; öteki ürünlerde defterdeki para satırı yanıltır, güncel fiyat aranır.
export const disFiyat = (metin) => baskaFiyat(metin) && !/(?<![a-zA-ZÀ-ɏ])(?:buffer|groq|cloudflare)/u.test(kucuk(metin));
const BASKASININ = /(?<![a-zA-ZÀ-ɏ])(?:diyen|dedi|diyor|diye)(?![a-zA-ZÀ-ɏ])/u; // anlatılan birinin sözü: "canım sıkkın diyen bir çocuk"
const KOSUL = /(?<![a-zA-ZÀ-ɏ])(?<!ne )(?:yoksa|de[gğ]ilse|yeterse|yetmezse|yetiyorsa|varsa|fazlaysa|azsa|olmazsa|bittiyse|bitmediyse|a[cç][ıi]ksa|kapal[ıi]ysa)(?![a-zA-ZÀ-ɏ])/u;
const EMIR = /(?<![a-zA-ZÀ-ɏ])(?:sil|yap|de[gğ]i[sş]tir|al|ekle|yay[ıi]nla|gizle|ba[sş]lat|durdur|kapat|a[cç]|koy|ta[sş][ıi]|s[oö]yle|g[oö]ster|yaz|haz[ıi]rla|[cç][ıi]ks[ıi]n|olsun|ertele|iptal et|[uü]ret|ba[gğ]la|d[uü]zelt)(?![a-zA-ZÀ-ɏ])/gu;
const COK_VIDEO = /\d{1,2}[:.]\d{2}(?!\d).*\d{1,2}[:.]\d{2}(?!\d).*video|(?<![a-zA-ZÀ-ɏ])(?:ikisi|[uü][cç][uü]|d[oö]rd[uü]|hepsi)\s+de\s+(?:[a-zA-ZÀ-ɏ]|\d)/u; // "20:00 de kedi, 21:00 de köpek videosu, ikisi de 20 saniye"
const ANLATIM = /(?<![a-zA-ZÀ-ɏ])(?:anlat(?:sana|[ıi]r m[ıi]s[ıi]n)?|a[cç][ıi]kla(?:sana|r m[ıi]s[ıi]n)?|[oö][gğ]ret(?:sene|ir misin)?|ad[ıi]m ad[ıi]m|detayl[ıi]|uzun uzun|ba[sş]tan sona)(?![a-zA-ZÀ-ɏ])/u;
const ONERI = /(?<![a-zA-ZÀ-ɏ])(?:sence|[oö]nerir misin|[oö]nerin|tavsiye|ne yapsam|ne yapal[ıi]m|ne yapmal[ıi][a-zA-ZÀ-ɏ]*|hangisi(?:ni)?|k[iı]yasla|kar[sş][ıi]la[sş]t[ıi]r|neden sence|mant[ıi]kl[ıi] m[ıi])(?![a-zA-ZÀ-ɏ])/u;
const ITIRAZ = /(?<![a-zA-ZÀ-ɏ])(?:[oö]yle de[gğ]il|onu demedim|yanl[ıi][sş] anlad[ıi]n|anlamad[ıi]n|onu sormad[ıi]m|ne alaka|dikkatli oku|iyi d[uü][sş][uü]n)(?![a-zA-ZÀ-ɏ])/u;

// Kanal sorusu: tek başına yeten söz ("ne çeksem", "hangisi tuttu") ya da genel soru ("ne yapsam", "kötü gitmiş") ile yanında kanal sözü.
// "Hata var ne yapsam", "video iyi gidiyor mu şu an", "Venedik kanalında" kanal sorusu değildir; iş emri veren söz de değildir.
const KANAL_KESIN = /(?<![a-zA-ZÀ-ɏ])(?:(?:ne|nas[ıi]l bir video)\s+[cç]eks(?:em|ek)|hangi(?:si)?\s+(?:video[a-zA-ZÀ-ɏ]*\s+)?tut(?:tu|mu[sş]|mad[ıi]|mam[ıi][sş])|(?:niye|neden)\s+(?:[a-zA-ZÀ-ɏ]+\s+){0,3}(?:izlenm|tutmu|tutmad|abone\s+(?:gelm|artm|olmu|kazanam))[a-zA-ZÀ-ɏ]*|(?:niye|neden)\s+(?:[a-zA-ZÀ-ɏ]+\s+){0,2}(?:az|d[uü][sş][uü]k|k[oö]t[uü]|[cç]ok|iyi)\s+(?:izlen|tut)(?:di|iyo|mi[sş]|tu|uyo|mu[sş])[a-zA-ZÀ-ɏ]*|(?:az|[cç]ok|k[oö]t[uü])\s+izlen(?:di|iyo|mi[sş])[a-zA-ZÀ-ɏ]*\s+(?:niye|neden)|video[a-zA-ZÀ-ɏ]*\s+(?:[a-zA-ZÀ-ɏ]+\s+){0,2}(?:izlenm[iı]yo|tutm[uı]yo)[a-zA-ZÀ-ɏ]*|(?:izlenm[iı]yo|tutm[uı]yo)[a-zA-ZÀ-ɏ]*\s+(?:[a-zA-ZÀ-ɏ]+\s+)?(?:video|kanal)[a-zA-ZÀ-ɏ]*|en\s+(?:iyi|k[oö]t[uü]|[cç]ok|az)\s+(?:giden|izlenen|tutan)\s+video[a-zA-ZÀ-ɏ]*|(?:izlenme|abone|be[gğ]eni)(?:ler|ler[iı]m|lar|m|miz)?\s+(?:hi[cç]\s+|hep\s+|[cç]ok\s+)?(?:gelm[iı]yo|artm[ıi]yo|y[uü]kselm[iı]yo|d[uü][sş](?:t[uü]|[uü]yo|[uü]k)|durdu|yok(?!\s+olan)|az(?:ald[ıi]|al[ıi]yo)?)[a-zA-ZÀ-ɏ]*|kanal(?:[ıi]m[ıi]?z?)?\s+(?:nas[ıi]l|ne durumda|b[uü]y[uü]m[uü]yo[a-zA-ZÀ-ɏ]*))(?![a-zA-ZÀ-ɏ])/u;
const KANAL_SORU = /(?<![a-zA-ZÀ-ɏ])(?:ne\s+yaps(?:am|ak)|nas[ıi]l\s+(?:gid|b[uü]y)[a-zA-ZÀ-ɏ]*|(?:iyi|k[oö]t[uü])\s+(?:gid|git)[a-zA-ZÀ-ɏ]*|en\s+(?:iyi|k[oö]t[uü]|[cç]ok|az)|hangi(?:si)?)(?![a-zA-ZÀ-ɏ])/u;
const KANAL_SOZU = /(?<![a-zA-ZÀ-ɏ])(?:kanal(?:[ıi]m[a-zA-ZÀ-ɏ]*)?(?=\s+(?:nas|b[uü]y|gid|iyi|k[oö]t|ne|daha))|kanal[ıi]m[a-zA-ZÀ-ɏ]*|izlen(?:m|en|di)[a-zA-ZÀ-ɏ]*|abone[a-zA-ZÀ-ɏ]*|be[gğ]eni[a-zA-ZÀ-ɏ]*|youtube[a-zA-ZÀ-ɏ]*|shorts?[a-zA-ZÀ-ɏ]*|hangi\s+video[a-zA-ZÀ-ɏ]*|video(?:lar|dan|lar[ıi]m)[a-zA-ZÀ-ɏ]*)(?![a-zA-ZÀ-ɏ])/u;
const KANAL_DISI = /(?<![a-zA-ZÀ-ɏ])(?:pod|kart(?![a-zA-ZÀ-ɏ])|h100|a40|[uü]retim|kuyruk|hata|bakiye|para|ucuz|pahal[ıi]|ses(?![a-zA-ZÀ-ɏ]|s)|sesi|model|a[cç][ıi]lm[ıi]yo|[sş]u an)/u;
const kanalMi = (x) => !KANAL_DISI.test(x) && ![...x.matchAll(EMIR)].some(([e]) => !/s[oö]yle|g[oö]ster/u.test(e)) && (KANAL_KESIN.test(x) || (KANAL_SORU.test(x) && KANAL_SOZU.test(x)));

const NEDEN = /(?<![a-zA-ZÀ-ɏ])(?:neden|niye|ni[cç]in)(?![a-zA-ZÀ-ɏ])/iu;
/** Mesajın türleri. Hikâye anlatan uzun yazıda hiçbiri aranmaz: oradaki "yoksa", "anlat" kahramanın sözüdür. */
export function turleri(metin) {
  const x = kucuk(metin).trim();
  if (x.split(/\s+/).length > 45) return kodTuru(metin) ? { kod: true } : {};
  const kod = Boolean(kodTuru(metin));
  const emirler = new Set(x.match(EMIR) || []), emir = emirler.size, isYok = ![...emirler].some((e) => !/s[oö]yle|g[oö]ster/u.test(e));
  return {
    hesap: HESAP.test(x) && !SAYMA.test(x) && !baskaFiyat(x), kosul: KOSUL.test(x) && emir > 0, cok: COK_VIDEO.test(x) || (emir > 1 && /[,;\n]|(?<![a-zA-ZÀ-ɏ])(?:ve|sonra|bi(?:r)? ?de|ayr[ıi]ca|de|da)(?![a-zA-ZÀ-ɏ])/u.test(x)),
    kod, anlatim: ANLATIM.test(x) && !kod, oneri: ONERI.test(x), itiraz: ITIRAZ.test(x), kanal: kanalMi(x),
    yukleme: isYok && yuklenemediMi(x) && !BASKASININ.test(x),
    durum: isYok && !BASKASININ.test(x) && (podSorusu(x) ? "pod" : SIRA_SORU.test(x) && "sira"), duygu: isYok && DUYGU.test(x) && !BASKASININ.test(x) && !SIKAYET.test(x.replace(DUYGU, " ")),
  };
}

/** Büyük modelin önce düşünmesi gereken mesaj mı? Günlük isteklerin çoğu değildir: büyük modelin hakkı senaryoyla ortaktır. */
export const zorMu = (t) => Boolean(t.kosul || t.cok || t.oneri || t.itiraz || t.kod);

const sureYaz = (dk) => (dk < 60 ? `${Math.round(dk)} dakika` : `${Math.floor(dk / 60)} saat${Math.round(dk % 60) ? ` ${Math.round(dk % 60)} dakika` : ""}`);
const para = (n) => `$${n.toFixed(2)}`;
const sayi = (x, desen) => ((m) => m && Number(m[1].replace(",", ".")))(x.match(desen));
/**
 * "Pod açık mı", "sırada ne var": yanıtın cümleleri, kayıttan. d: hesaplar'ınki ve acik: açık podların saatlik ücretleri (RunPod okunamadıysa null),
 * sirada: kuyruktaki başlıklar, uretilen: şu an üretilenin { ad, yuzde } bilgisi. Küçük model "para yiyor da yok" diye anlatıyordu.
 */
export function durumlar(metin, d) {
  const x = kucuk(metin), l = [], uretilen = d.uretilen && `Şu an "${d.uretilen.ad}" üretiliyor, %${d.uretilen.yuzde} bitti.`;
  if (podSorusu(x)) {
    // Söz sorulduğu yöne göre başlar: "kapalı mı"ya pod açıkken "Evet" denmez. İkisi birden sorulduysa evet hayır yazılmaz.
    const kapali = POD_KAPALI.test(x), ikisi = kapali && POD_ACIK.test(x), sozu = (acik) => (ikisi ? "Pod" : acik === kapali ? "Hayır, pod" : "Evet, pod");
    if (!d.acik) l.push("RunPod şu an yanıt vermiyor, pod açık mı göremiyorum.");
    else if (!d.acik.length) l.push(`${sozu(false)} kapalı, kart parası yazmıyor.`, ...(d.kira ? [`Yalnız disk kirası işliyor, günde ${para(d.kira)}.`] : []));
    else l.push(`${sozu(true)} açık${d.acik.length > 1 ? ` (${d.acik.length} tane)` : ""}, saatte ${para(d.acik.reduce((t, n) => t + n, 0))} yazıyor.`, uretilen || "Şu an video üretmiyor.");
  }
  if (SIRA_SORU.test(x)) {
    if (uretilen && !l.includes(uretilen)) l.push(uretilen);
    const s = d.sirada || [], fazla = s.length - 5;
    l.push(s.length ? `Sırada ${s.length} video var: ${s.slice(0, 5).map((ad) => `"${ad}"`).join(", ")}${fazla > 0 ? ` ve ${fazla} video daha` : ""}.` : "Sırada video yok.");
  }
  return l;
}
const POD_PAYI_DK = 5; // açılış ve kapanış: ilk H100 denemesinde 28 dakikanın 26,4'ü çizimdi

/**
 * Sorunun gerektirdiği hesaplar, yapılmış hâlde. d: { bakiye, dk, usd: video başına ortalama, kuyruk: { adet, dk, usd }, uretiyor, kira: diskin günlüğü, kanal: kanalOzeti'nin yazısı }.
 */
export function hesaplar(metin, d, simdi = Date.now()) {
  if (!d.usd || !d.dk) return [];
  const x = kucuk(metin), l = [], butce = sayi(x, /(\d+(?:[.,]\d+)?)\s*(?:\$|dolar)/u) || (/\$(\d+)/.test(x) ? Number(x.match(/\$(\d+)/)[1]) : 0) || d.bakiye;
  const gunde = sayi(x, /g[uü]n(?:de|l[uü]k)\s+(\d{1,2})/u), adet = sayi(x, /(?<![\d.,])(\d{1,2})\s+(?:tane\s+|adet\s+)?video/u);
  const saat = x.match(/(?<!\d)([01]?\d|2[0-3])(?:[:.]([0-5]\d))?(?:'?\s?(?:de|da|te|ta)(?![a-zA-ZÀ-ɏ]))/u);
  if (saat && /en ge[cç]|yeti[sş]|ne zaman ba[sş]la|ka[cç]ta ba[sş]la/u.test(x)) {
    const dk = Number(saat[1]) * 60 + Number(saat[2] || 0) - Math.ceil(d.dk + POD_PAYI_DK + 15), y = (dk + 1440) % 1440;
    // Tek satır: yanında başka sayı görünce küçük model payı atlayıp kendisi çıkarıyordu.
    return [`${saat[1]}:${saat[2] || "00"} için bir video en geç ${String(Math.floor(y / 60)).padStart(2, "0")}:${String(y % 60).padStart(2, "0")}'de başlamalı (15 dakika pay dahil; boş kart beklenirse daha erken).`];
  }
  const yalnizBitis = /ka[cç]ta\s+bit|ne zaman bit/u.test(x) && !adet && !gunde && !/para|dolar|\$|ka[cç]\s+(?:video|tane)|tut/u.test(x); // sormadığı bakiyeyi dinlemesin
  if (!yalnizBitis) l.push(`Video başına: ${sureYaz(d.dk)}, ${para(d.usd)}.`);
  if (butce && !yalnizBitis) l.push(`${para(butce)} ile en çok ${Math.floor(butce / d.usd)} video çıkar${d.kira ? ` (disk kirası günde ${para(d.kira)}, ayrıca düşer)` : ""}.`);
  if (butce && gunde) l.push(`Günde ${gunde} video: günde ${para(gunde * d.usd)} video${d.kira ? ` + ${para(d.kira)} disk = ${para(gunde * d.usd + d.kira)}` : ""}; ${para(butce)} yaklaşık ${(butce / (gunde * d.usd + (d.kira || 0))).toFixed(1).replace(".", ",").replace(",0", "")} gün yeter.`);
  if (adet && adet !== gunde) l.push(`${adet} video: ${sureYaz(adet * d.dk)}, ${para(adet * d.usd)}.`);
  if (d.kuyruk?.adet) l.push(`Kuyruktaki ${d.kuyruk.adet} ${d.kuyruk.adet > 1 ? "işin hepsi" : "iş"} ${sureYaz(d.kuyruk.dk + POD_PAYI_DK)} sürer, ${para(d.kuyruk.usd)} tutar; ${d.uretiyor ? "şu an üretilen bitince sıradakiler başlar" : `şimdi başlarsa ${saatYaz(simdi + (d.kuyruk.dk + POD_PAYI_DK) * 60000)} gibi biter`}.`);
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
    `Son video: ${yaz(l[0])}. ${l[0].gun < OTURMA_GUN ? `Daha yeni, izlenmesi en erken ${OTURMA_GUN} günde oturur` : oturan.length > 2 && ort ? `Ortalamanın yüzde ${Math.round((l[0].n / ort) * 100)}'i kadar izlendi` : "Karşılaştıracak kadar eski video yok"}.`,
    `Son beş yayın: ${l.slice(0, 5).map((v) => `${v.ad} ${sayi(v.n)}, ${once(v.gun)}`).join("; ")}.`,
    ders && `Ölçülen ders: ${ders}.`,
  ].filter(Boolean).join("\n");
}

const GUN_MS = 86400000;
const CIKIS = /(?<![a-zA-ZÀ-ɏ])(?:[cç][ıi]ks[ıi]n|yay[ıi]nla(?!n?d|n?m)|yay[ıi]na\s+(?:gir|al|ver)|payla[sş](?!t|[ıi]ld|[ıi]yo))/u;
const SAATLER = /(?:(?<![a-zA-ZÀ-ɏ])(?<gun>bug[uü]n|yar[ıi]n|(?:[oö]b[uü]r|ertesi) g[uü]n|pazartesi|sal[ıi]|[cç]ar[sş]amba|per[sş]embe|cumartesi|cuma|pazar)\s+)?(?:(?<vakit>sabah|[oö][gğ]leden sonra|[oö][gğ]len?|ak[sş]am|gece)[a-zA-ZÀ-ɏ]*\s+)?(?:saat\s+)?(?<![\d.,:])(?<sa>[01]?\d|2[0-4])(?:[:.](?<dk>[0-5]\d))?(?:\s*['’]?\s?(?:de|da|te|ta)(?![a-zA-ZÀ-ɏ])|(?<=[:.]\d\d)(?=\s*(?:ve|ile|,)?\s*\d{1,2}[:.]\d\d)|(?=(?:\s*(?:ve|ile|,)\s*\d{1,2}(?:[:.]\d\d)?){1,5}\s*['’]?\s?(?:de|da|te|ta)(?![a-zA-ZÀ-ɏ])))/gu;
// Arka arkaya sayılan saatsiz vakitler: "sabah öğlen akşam" → "sabah 9:00 de, öğlen 12:00 de, akşam 20:00 de". Hikâyede geçen tek "sabah" bu değildir.
const VAKIT_ADI = "(?:sabah(?:leyin)?|[oö][gğ]len?(?:leyin)?|ak[sş]am(?:leyin)?|gece)", ARDARDA = new RegExp(`(?<![a-zA-ZÀ-ɏ])${VAKIT_ADI}(?:(?:\\s*,\\s*|\\s+)(?:ve\\s+|bir?\\s+de\\s+)?${VAKIT_ADI})+(?![a-zA-ZÀ-ɏ])(?!\\s*(?:saat\\s*\\d|\\d{1,2}(?:[:.]\\d\\d|\\s*['’]?\\s?(?:de|da|te|ta|bu[cç]uk)(?![a-zA-ZÀ-ɏ])|\\s*(?:,|ve|$))))`, "u"), VAKIT_SAATI = { s: "sabah 9:00", "ö": "öğlen 12:00", o: "öğlen 12:00", a: "akşam 8:00", g: "gece 11:00" };
const vakitliYaz = (x) => x.replace(ARDARDA, (b) => b.match(new RegExp(VAKIT_ADI, "gu")).map((v) => `${VAKIT_SAATI[v[0]]} de`).join(", "));
const GUN_ADI = "(?:pazartesi|sal[ıi]|[cç]ar[sş]amba|per[sş]embe|cumartesi|cuma|pazar)(?: g[uü]n[uü])?";
// Saatten uzakta söylenen gün. "Pazar yerinde kedi" gün değildir: gün adı cümlenin başında, sonunda ya da sayının, vaktin, yayın sözünün önünde aranır.
const UZAK_GUN = new RegExp(`(?<![a-zA-ZÀ-ɏ])(?:bug[uü]n|yar[ıi]n|(?:[oö]b[uü]r|ertesi) g[uü]n|(?:haftaya )?${GUN_ADI}(?=\\s*$|,|\\s+(?:\\d|saat|sabah|[oö][gğ]le|ak[sş]am|gece|i[cç]in|ve|bir?|iki|[uü][cç]|d[oö]rt|be[sş]|video|[cç][ıi]ks[ıi]n|yay[ıi]n|payla[sş]))|(?<=^${GUN_ADI}))(?![a-zA-ZÀ-ɏ])`, "gu");
// Bir güne sığmayan istek: her gün çıkan yayın otopilotun işidir, "haftaya" ile "üç gün sonra" hangi gün olduğunu söylemez.
const COK_GUN = new RegExp(`(?<![a-zA-ZÀ-ɏ])(?:her ?g[uü]n|her (?:sabah|[oö][gğ]le|ak[sş]am|gece|hafta|ay|${GUN_ADI})|g[uü]nl[uü]k (?:\\d|iki|[uü][cç]|sabah|video)|g[uü]nde (?:\\d|bir|iki|[uü][cç])|haftaya(?! ${GUN_ADI})|(?:gelecek|[oö]n[uü]m[uü]zdeki|bu) hafta|hafta ?(?:sonu|i[cç]i)|(?:\\d+|bir|iki|[uü][cç]|d[oö]rt|be[sş]) (?:g[uü]n|hafta|ay) (?:sonra|boyunca))(?![a-zA-ZÀ-ɏ])`, "u");
const SAYILAR_ADI = { bir: 1, bi: 1, iki: 2, "üç": 3, uc: 3, "dört": 4, dort: 4, "beş": 5, bes: 5 };
const KONUSUZ = /(?<![a-zA-ZÀ-ɏ])(?:bug[uü]n|yar[ıi]n|[oö]b[uü]r g[uü]n|(?:pazartesi|sal[ıi]|[cç]ar[sş]amba|per[sş]embe|cumartesi|cuma|pazar)(?: g[uü]n[uü])?|haftaya|i[cç]in|bana|kanala|youtube[ae]?|toplam|tane|adet|ayr[ıi]|video(?:yu|lar[ıi]?)?|[cç][ıi]ks[ıi]n(?:lar)?|yay[ıi]nla(?:n?s[ıi]n)?|yay[ıi]na (?:al|girsin)|payla[sş](?:[ıi]ls[ıi]n)?|ve|bi(?:r)? ?de|saat|de|da|te|ta|olsun|kanka|abi|hadi|sabah(?:leyin)?|[oö][gğ]len?(?:leyin)?|ak[sş]am(?:leyin)?|gece|(?:\d+|bir?|iki|[uü][cç]|d[oö]rt|be[sş])(?![:.\d]))(?![a-zA-ZÀ-ɏ])|\d{1,2}[:.]\d{2}|[,.!]/gu;
/** "Yarın 3 video çıksın sabah öğlen akşam": konu yazılmamış, sayısı ve saatleri belli videolar. Kaç video olduğu; söz bu değilse 0. */
export function konusuzVideolar(metin, oku, simdi = Date.now()) {
  const x = kucuk(metin), n = yayinlariOku(metin, oku, simdi).length, adet = x.match(/(?<![a-zA-ZÀ-ɏ\d])(\d|bir?|iki|[uü][cç]|d[oö]rt|be[sş])\s+(?:tane\s+|ayr[ıi]\s+)?video/u)?.[1];
  return n > 1 && /video/u.test(x) && (!adet || (Number(adet) || SAYILAR_ADI[adet]) === n) && !x.replace(KONUSUZ, " ").trim() ? n : 0;
}
/**
 * "Yarın 20:00 de kedi, 21:00 de köpek videosu çıksın" → iki yayın anı, yazılış sırasıyla; söylenmeyen gün ve vakit öncekinden sürer.
 * Tek saat ya da yayın sözü yoksa [], o zaman takvim.js yayinOku geçerlidir. oku: yayinOku.
 */
export function yayinlariOku(metin, oku, simdi = Date.now()) {
  const x = vakitliYaz(kucuk(metin));
  if (!CIKIS.test(x) || x.split(/\s+/).length > 60 || COK_GUN.test(x)) return [];
  const gunler = [...new Set(x.match(UZAK_GUN) || [])];
  if (gunler.length > 1 && gunler.length > new Set([...x.matchAll(SAATLER)].map((m) => m.groups.gun).filter(Boolean)).size) return []; // "yarın ve öbür gün sabah akşam": dört yayın demektir
  let gun = gunler.length === 1 ? gunler[0] : "", vakit = "", onceki = 0; // "yarın 3 video çıksın sabah öğlen akşam": gün saatten uzakta söylenmiş
  const l = [...x.matchAll(SAATLER)].map(({ groups: g }) => {
    if (g.gun) [gun, vakit] = [g.gun, ""];
    vakit = g.vakit || vakit;
    const v = /^0/.test(g.sa) && !g.vakit && (!vakit || Number(g.sa) < 6) ? "sabah" : vakit, soz = `${v} ${g.sa}:${g.dk || "00"} de yayınla`; // "01:00" gece birdir, öğleden sonra bir değil
    let an = oku(`${gun} ${soz}`.trim(), simdi) || (g.gun ? 0 : oku(soz.trim(), simdi));
    if (an && !g.gun && an <= onceki && (Number(g.sa) % 24) < 6) an += GUN_MS; // 23:00'ten sonra söylenen 01:00 ertesi gündür
    return (onceki = an), { an, gun };
  });
  // Cuma öğlen "cuma sabah akşam": sabah geçtiyse ikisi de gelecek cumadır, akşam bugüne düşmez.
  const anlar = l.map(({ an, gun: g }) => (new RegExp(`^${GUN_ADI}$`, "u").test(g) && l.some((y) => y.gun === g && y.an - an > 5 * GUN_MS) ? an + 7 * GUN_MS : an));
  return l.length > 1 && l.every((v) => v.an) ? anlar : [];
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
export const hesapSorusuMu = (metin) => metin.split(/\s+/).length <= 16 && /video|dolar|\$|(?<![a-zA-ZÀ-ɏ])(?:pod|makine|vds|sunucu|h100)|(?<![a-zA-ZÀ-ɏ])para(?![a-zA-ZÀ-ɏ]{3})|kuyruk|s[ıi]rada|ba[sş]la|(?<![a-zA-ZÀ-ɏ])bite|yeter|[uü]ret|bakiye|(?<![a-zA-ZÀ-ɏ])tutar/iu.test(metin);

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
    (t.cok || t.kosul) && d.bakiye > 0 && /(?<![a-zA-ZÀ-ɏ])para(?:m|m[ıi]z|n[ıi]n)?(?![a-zA-ZÀ-ɏ])|bakiye|cebimde|kasa(?:da|m)/iu.test(metin) && `PARASINI DA SORDU: "param" RunPod bakiyesidir, ${para(d.bakiye)}. Sorduysa \`yanit\` alanına "Hesabında ${para(d.bakiye)} var." yaz.`, // küçük model "param"ı parametre sanıyordu
    d.kanal && NEDEN.test(metin) && `NEDENİNİ SORDU: önce sayıyı ortalamayla karşılaştır; video yeniyse "karar vermek için erken" de. Nedeni yalnız yukarıdaki ölçüden söyle (yüzde kaçı izlendi, hangi sahnede bırakıldı, tutan videodan konuca farkı); ölçü yoksa nedenini bilmediğini açıkça söyle. Saat, etiket, süre, kapak gibi genel sebepler sayma. Son cümlede sonraki video için TEK somut adım yaz.`,
    d.kanal && !NEDEN.test(metin) && (t.oneri || /ne yapsam|ne [cç]eksem/iu.test(metin)) && `ÖNERİ İSTEDİ: en iyi giden iki videonun ortak yanını (konu, kahraman, duygu) söyle, ona benzeyen TEK yeni video konusu öner, yayın saati olarak ${yayinSaati(simdi)} de. İş başlatma, komut adı yazma; son cümlen "İstersen kuyruğa yazayım mı?" olsun.`,
    !d.kanal && t.oneri && "ÖNERİ İSTEDİ: genel öğüt sıralama. DURUM'daki ya da `bak` ile okuduğun gerçek sayıya dayanan TEK öneri ver, nedenini ve nasıl yapılacağını söyle.",
    t.kod && "KOD SORUSU: bu bir sohbet sorusudur, video, video kusuru ya da bota özellik değildir, iş çağırma. Kısa açıkla, sonra tam çalışan kısa kodu ``` satırları arasına koy. Dosya ya da kayıt silen komut yazarsan neyi sildiğini söyle.",
    t.anlatim && "ANLATMANI İSTEDİ: ekran açma, kendin anlat. Dört cümle sınırı burada geçmez: sırayla, en çok 8 kısa cümle.",
    t.duygu && `MORALİ BOZUK, iş istemiyor: ekran açma, iş başlatma. İlk cümlede onu anladığını kendi sözünle söyle, klişe kurma, "canım" gibi hitap yazma. Sonra ${d.kanal ? "yukarıdaki sayılardan" : "DURUM'dan"} gerçekten iyi giden bir şeyi göster ve bugün yapılabilecek TEK küçük adımı öner.`,
    t.itiraz && "SENİ YANLIŞ BULDU: önceki yanıtını yineleme. Önceki mesajını kelime kelime yeniden oku, ne istediğini tek cümleyle söyle ve doğrusunu yap.",
  ].filter(Boolean);
  return l.length ? `\n\nBU MESAJ İÇİN\n${l.map((s) => `- ${s}`).join("\n")}` : "";
}
