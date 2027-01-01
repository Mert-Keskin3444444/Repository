/**
 * Yanıtı botun kaydında duran günlük sorular: "bugün kaç video çıktı", "bu ay ne kadar harcadım", "sıradaki deneme kaçta", "kaç abonem var",
 * "son video kaç izlendi", "son videonun linkini at", "onay bekleyen var mı", "son videoda ne kusur vardı", "otopilot açık mı", "pod niye açılmadı". Küçük model bunlara tahmin ya da başka bilgi yazıyordu; cümleyi artık kod kurar.
 * Soru dar okunur: cümledeki her söz o sorunun sözlerinden olmalı. Böylece hikâye cümlesi, iş emri ve başka nesne sorusu buraya düşmez.
 */
import { kaliteNotu, KUSURLAR } from "./inceleme.js";
import { kurCevabi, kurOku, kurSorusu, liraEkle } from "./kur.js";
import { defterim, yeri } from "./onarim.js";
import { otopilotAyari } from "./otopilot.js";
import { paylasMeta } from "./paylas.js";
import { gecmisOku, gun, ist, izlemeAdresi, kanalOku, kisa, para, say, sonVideolar, tarih } from "./panel.js";
import { hesapOku, isOku } from "./sosyal_yayin.js";

const GUN_MS = 86400000, EN_COK_SOZ = 9, BEKLEME_MS = 5000;
const SADE = { ı: "i", ş: "s", ğ: "g", ü: "u", ö: "o", ç: "c", â: "a", î: "i", û: "u" };
const sade = (x) => String(x).toLocaleLowerCase("tr").replace(/[ışğüöçâîû]/g, (h) => SADE[h]).replace(/(\d)['’](?=\p{L})/gu, "$1 ").replace(/['’]/g, "").replace(/[^\p{L}\d]+/gu, " ").trim();

const DONEM = "bugun(?:ku)?|dun(?:ku)?|(?:onceki|evvelsi) gun(?:ku)?|(?:bu|gecen) (?:hafta|ay)(?:ki)?|(?:son|gecen) (?:7 gun|bir hafta|30 gun|bir ay)(?:de|da)?";
const DOLGU = "peki|ya|yaa|abi|kanka|knk|kral|hocam|acaba|simdi|su an|suan|bana|bi|bir|de|da|ki|tane|tanesi|toplam|toplamda|simdiye kadar|soyle|soylesene|baksana|bak";
const VIDEO = "video(?:m|muz|lar|larim|larimiz|yu|nun|su)?";
const SORU_EKI = "(?:mi|mu)?";
/** Yalnız bu sözlerden kurulan cümle. */
const yalniz = (...l) => new RegExp(`^(?:(?:${[DOLGU, ...l].join("|")})(?: |$))+$`, "u");
const soz = (x) => new RegExp(`(?:^| )(?:${x})(?= |$)`, "u");

const CIKTI = `(?:yuklen(?:di|mis)|yukledi[kn]?|yayinlan(?:di|mis)|yayinladi[kn]?|yayina girdi|paylasil(?:di|mis)|paylasti[kn]?|cik(?:ti|mis)|cikardi[kn]?|bit(?:ti|mis)|uretil(?:di|mis)|uretti[kn]?|yap(?:ti[kn]?|tim|ildi|ilmis|mis)|ati?l?di[kn]?|atti[kn]?)${SORU_EKI}`;
const GITTI = `harca(?:di[mkn]?|nan|nmis|ndi|ma(?:m|miz)?|misi[mz])?|masraf(?:im|imiz)?|gider(?:im|imiz)?|gitti|gitmis|yaktik?|yakmisiz|tuttu|tutmus|odedi[mk]`;
const DENEME = "deneme(?:ler|nin|si|miz|leri)?", SAATI = "ne zaman|kacta|saat kacta|saati? kac";
const ABONE = "abone(?:m|miz|ler|lerim|lerimiz|si|miz)?", IZLENME = "izlenme(?:m|miz|ler|lerim|lerimiz|si)?";
const IZLENDI = `izlen(?:di|mis)${SORU_EKI}`, KUSUR = "(?:kusur|hata|sorun|bozukluk)(?:u|si|lar|lari|lu)?";

const BITTI = "(?:yuklendi|yayinlandi|yayinda|cikti|bitti|hazir|onayda|herkese acik|yayina girdi) ?m[iu]";
const OTOPILOT = "otopilot(?:um|umuz|un)?", CALISIR = "(?:acik|kapali|kapandi|durdu|aktif|calisiyo?r?|calisiyor|duruyo?r?) ?m[iu]", BAGLI = "(?:koptu|kopmus|kopuk|gitti|kapandi|bagli|var) ?m[iu]";
const YERLER = { tiktok: "TikTok", instagram: "Instagram" }, YERE = "(?:youtub(?:e|ea|a|da)|youtubeda|tiktok(?:a|ta|da)|insta(?:gram)?(?:a|da|ya))", ULASTI = "(?:gitti|gonderildi|yuklendi|atildi|paylasildi|yayinlandi|cikti|dustu|yayinda) ?m[iu]";
const ONARDI = "(?:duzelttin|onardin|tamir ettin|cozdun|duzeltmissin|onarmissin)", OGRENDI = "(?:ogrendin|ogrenmissin|ogrendin mi)", YAPTI = "(?:yaptin|yapmissin)";
const TURLER = {
  adet: (x) => soz(DONEM).test(x) && soz(VIDEO).test(x) && soz(CIKTI).test(x) && /(?:^| )kac|m[iu](?: |$)/u.test(x) &&
    yalniz(DONEM, VIDEO, CIKTI, "kac", "mi|mu", "hic", "youtubea?|kanala").test(x),
  harcama: (x) => soz(DONEM).test(x) && soz(GITTI).test(x) && /(?:^| )(?:kac|ne)(?: |$)/u.test(x) &&
    yalniz(DONEM, GITTI, VIDEO, "kac|ne|kadar|para|dolar|dolari?|lira(?:m|miz)?|tl|videolara|videoya|pod(?:a|lara)?|vds(?:ye|ya)?|runpoda?|oldu|var").test(x),
  deneme: (x) => soz(DENEME).test(x) && (soz(SAATI).test(x) || /(?:^| )kac(?: video)? (?:deneme )?(?:kaldi|var)(?: |$)|(?:^| )var(?: ?m[iu])(?: |$)/u.test(x)) &&
    yalniz(DENEME, SAATI, VIDEO, "bugun(?:ku)?|yarin(?:ki)?|aksam(?:ki)?|sabah(?:ki)?|oglen(?:ki)?", "siradaki|sonraki|diger|oteki|yeni|[123]|ilk|ikinci|ucuncu", "kac|kaldi|daha|hala|var(?: ?m[iu])?|olacak|yapilacak|baslayacak|baslar|cikacak|gelecek").test(x),
  kanal: (x) => (soz(ABONE).test(x) || soz(IZLENME).test(x)) && /(?:^| )(?:kac|ne kadar)(?: |$)|(?:artti|geldi|var|oldu|artmis|gelmis) ?m[iu](?: |$)|sayi/u.test(x) &&
    yalniz(DONEM, ABONE, IZLENME, "abone sayi(?:m|si|miz)|izlenme sayi(?:m|si|miz)|sayi(?:m|si|miz)", "kanal(?:im|imiz|in|da|imizin|imin)?", "(?:var|oldu|olduk|olmus|olmusuz|artti|artmis|geldi|gelmis|kazandi[mk]|aldi[mk]|almisiz)(?: ?m[iu])?", "kac|ne kadar|ne|hic").test(x),
  izlenen: (x) => soz(`son(?:uncu)? (?:(?:yuklenen|yayinlanan|cikan) )?${VIDEO}`).test(x) && soz(IZLENDI + `|${IZLENME}`).test(x) && /(?:^| )(?:kac|ne kadar|nasil)(?: |$)/u.test(x) &&
    yalniz("en son|son|sonuncu", VIDEO, IZLENDI, IZLENME, "kac|ne kadar|nasil|kisi|kez|kere|defa|aldi|almis|var|yuklenen|yayinlanan|cikan").test(x),
  son: (x) => (soz(`son(?:uncu)? ${VIDEO}|son (?:biten|cikan|uretilen) ${VIDEO}`).test(x) && soz(`${BITTI}|ne (?:oldu|durumda)`).test(x) || /(?:^| )en son (?:ne|hangi video) (?:uretildi|cikti|bitti|yapildi)(?: |$)/u.test(x)) &&
    yalniz("en son|son|sonuncu|biten|cikan|uretilen", VIDEO, BITTI, "ne oldu|ne durumda|ne|hangi|uretildi|cikti|bitti|yapildi", "youtubea?|kanala|hala").test(x),
  bitti: (x) => new RegExp(`(?:^| )(?:uretim|${VIDEO}) (?:hala |daha )?(?:bitti|hazir) ?m[iu]$`, "u").test(x) && yalniz("uretim", VIDEO, "(?:bitti|hazir) ?m[iu]", "hala|daha").test(x),
  ulasti: (x) => soz(YERE).test(x) && soz(ULASTI).test(x) && yalniz(YERE, ULASTI, VIDEO, "en son|son|sonuncu", "hala|daha").test(x) || new RegExp(`^(?:${VIDEO}) (?:yuklendi|yayinlandi|paylasildi) ?m[iu]$`, "u").test(x),
  link: (x) => soz(`son(?:uncu)? (?:(?:biten|cikan|yuklenen|yayinlanan) )?${VIDEO}`).test(x) && soz("link(?:i|ini)?|adres(?:i|ini)|url(?:si|sini)?").test(x) &&
    yalniz("en son|son|sonuncu|biten|cikan|yuklenen|yayinlanan", VIDEO, "link(?:i|ini)?|adres(?:i|ini)|url(?:si|sini)?", "youtube", "at|atsana|ver|versene|yolla|yollasana|gonder|gondersene|ne|nerede|lazim|var mi").test(x),
  onay: (x) => soz("onay(?:imi|ini|da|a)?").test(x) && /(?:^| )(?:kac|hangi|hangileri|neler|ne)(?: |$)|(?:var|bekliyor) ?m[iu](?: |$)/u.test(x) && soz("bekl(?:eyen|eyenler|eyenim|iyor)(?: ?m[iu])?|onayda").test(x) &&
    yalniz("onay(?:imi|ini|da|a)?", "bekl(?:eyen|eyenler|eyenim|iyor)(?: ?m[iu])?", VIDEO, "kac|hangi|hangileri|neler|ne|hala|baska", "var(?: ?m[iu])?").test(x),
  yaptigi: (x) => soz(`${ONARDI}|${OGRENDI}|${YAPTI}`).test(x) && soz(`${DONEM}|en son|son`).test(x) && soz("ne|neyi|neler|neleri|hangi").test(x) &&
    yalniz(DONEM, "en son|son", ONARDI, OGRENDI, YAPTI, "ne|neyi|neler|neleri|hangi|yeni|sen", "hata(?:yi|lari|ni|larini)?", "kendin(?:de|i)|kodun(?:da|u)|kodundaki|botta").test(x),
  otopilot: (x) => soz(OTOPILOT).test(x) && soz(`${CALISIR}|ne durumda`).test(x) && yalniz(OTOPILOT, CALISIR, "ne durumda", "hala|daha").test(x),
  baglanti: (x) => soz("youtube(?:un|umuz)?").test(x) && soz(`${BAGLI}|${CALISIR}`).test(x) && yalniz("youtube(?:un|umuz)?", BAGLI, CALISIR, "baglanti(?:si|miz|m)?|oturum(?:u|umuz)?|hesab(?:i|im|imiz)|hesap", "hala|daha|yine").test(x),
  acilmadi: (x) => soz("ni[yc]e|neden").test(x) && soz(`pod(?:u|lar)?|vds|sunucu|${DENEME}|bugun(?:ku)?`).test(x) && soz("acilmadi|acilmiyo?r?|acilmamis|olmadi|olmamis|yapilmadi|baslamadi|cikmadi|gecikti|gelmedi|uretilmedi").test(x) &&
    yalniz("pod(?:u|lar)?|vds|sunucu", DENEME, VIDEO, "bugun(?:ku)?|sabah(?:ki)?|aksam(?:ki)?|oglen(?:ki)?", "ni[yc]e|neden", "acilmadi|acilmiyo?r?|acilmamis|olmadi|olmamis|yapilmadi|baslamadi|cikmadi|gecikti|gelmedi|uretilmedi", "hala|daha").test(x),
  kusur: (x) => soz("son (?:biten |cikan )?video(?:da|daki|nun|muzda|mda)").test(x) && soz(KUSUR).test(x) && /(?:^| )(?:ne|neler|neydi|neymis|hangi|kac)(?: |$)|m[iu](?: |$)/u.test(x) &&
    yalniz("en son|son|biten|cikan", "video(?:da|daki|nun|muzda|mda)", KUSUR, "ne|neler|neydi|neymis|hangi|kac|hic|mi|mu", "(?:var|vardi|varmis|cikti|cikmis|buldun|gordun|bulundu)(?: ?m[iu])?").test(x),
};

/** Günlük sorunun türü; değilse "". "onay"ın ve "baglanti"nın yanıtı ekrandır, düğmeleri orada (asistan.js). */
export function gunSorusu(metin) {
  const x = sade(metin);
  if (kurSorusu(metin, sade)) return "kur";
  return x && x.split(" ").length <= EN_COK_SOZ ? Object.keys(TURLER).find((t) => TURLER[t](x)) || "" : "";
}

/** Sorulan dönem: { ad, bas, son } (gün olarak, ikisi de içinde). */
function donem(metin, simdi) {
  const x = sade(metin), once = (n) => gun(simdi - n * GUN_MS), bugun = gun(simdi);
  if (soz("dun(?:ku)?").test(x)) return { ad: "Dün", bas: once(1), son: once(1) };
  if (/(?:onceki|evvelsi) gun/.test(x)) return { ad: "Önceki gün", bas: once(2), son: once(2) };
  const pazartesi = (ist(simdi).getUTCDay() + 6) % 7, ayBasi = Number(bugun.slice(8)) - 1;
  if (/gecen hafta/.test(x)) return { ad: "Geçen hafta", bas: once(pazartesi + 7), son: once(pazartesi + 1) };
  if (/gecen ay/.test(x)) return { ad: "Geçen ay", bas: `${once(ayBasi + 1).slice(0, 8)}01`, son: once(ayBasi + 1) };
  if (/bu hafta/.test(x)) return { ad: "Bu hafta", bas: once(pazartesi), son: bugun };
  if (/bu ay/.test(x)) return { ad: "Bu ay", bas: `${bugun.slice(0, 8)}01`, son: bugun };
  if (/(?:son|gecen) (?:7 gun|bir hafta)/.test(x)) return { ad: "Son 7 günde", bas: once(6), son: bugun };
  if (/(?:son|gecen) (?:30 gun|bir ay)/.test(x)) return { ad: "Son 30 günde", bas: once(29), son: bugun };
  return { ad: "Bugün", bas: bugun, son: bugun };
}

const HAL = { yayinda: "yayında", onay: "onayını bekliyor", yuklenemedi: "YouTube'a yüklenemedi", gizli: "gizli duruyor", silindi: "YouTube'dan silinmiş" };
const ad = (x) => `"${kisa(String(x || "adsız"), 70)}"`;
const oku = (o, k) => o.a.kvGet(o.env, k, null, "json").catch(() => null);
const icinde = (d) => (g) => g >= d.bas && g <= d.son;

/** Kayıt sorulan dönemin başına uzanmıyorsa söylenir: eksik sayı tam sanılmasın. */
const eksikKayit = (gecmis, d) => { // "geçen ay harcanmadı" demek, kaydı 20 Aralık'ta başlayan botta yanlış olurdu
  const ilk = gecmis.at(-1)?.ts;
  return ilk && gun(ilk) > d.bas && d.bas !== d.son && `Üretim kaydımın başı ${tarih(ilk)}, öncesini sayamam.`;
};

function adetCumlesi(gecmis, d, uretilen, simdi) {
  const l = gecmis.filter((k) => icinde(d)(gun(k.ts))), biten = l.filter((k) => k.durum !== "hata"), hata = l.length - biten.length;
  const haller = Object.entries(HAL).map(([k, soz]) => [biten.filter((x) => x.durum === k).length, soz]).concat([[biten.filter((x) => !HAL[x.durum]).length, "kaydı eksik"]]).filter(([n]) => n);
  return [
    !biten.length ? `${d.ad} biten video yok.` : biten.length === 1 ? `${d.ad} 1 video bitti: ${ad(biten[0].baslik)}, ${HAL[biten[0].durum] || "kaydı eksik"}.`
      : `${d.ad} ${biten.length} video bitti: ${haller.length === 1 ? `hepsi ${haller[0][1]}` : haller.map(([n, soz]) => `${n} tanesi ${soz}`).join(", ")}.`,
    hata > 0 && `${hata} video üretilemedi.`, eksikKayit(gecmis, d),
    uretilen && d.son === gun(simdi) && `Şu an ${ad(uretilen.ad)} üretiliyor, %${uretilen.yuzde} bitti.`,
  ];
}

function sonCumlesi(tur, gecmis, uretilen) {
  const son = gecmis[0], suAn = uretilen && `${ad(uretilen.ad)} üretiliyor, %${uretilen.yuzde} bitti.`, hali = son && `Son video ${ad(son.baslik)}: ${son.durum === "hata" ? "üretilemedi" : HAL[son.durum] || "kaydı eksik"} (${tarih(son.ts)}).`;
  if (tur === "bitti") return suAn ? [`Hayır, ${suAn}`] : ["Şu an üretilen video yok.", hali];
  if (tur === "link") {
    const k = gecmis.find((x) => x.videoId && !["yuklenemedi", "silindi"].includes(x.durum));
    return [k ? `${ad(k.baslik)}: ${izlemeAdresi(k.videoId, k.tur)}` : "YouTube'a yüklenmiş video görünmüyor.", k && k.durum !== "yayinda" && "Daha herkese açık değil, yalnız kendi hesabınla açılır."];
  }
  return [hali || "Daha biten video yok.", suAn && `Şu an ${suAn}`];
}

/** Kendi kodunda neyi düzelttiği ve ne öğrendiği, hata defterinden ve alıştırma kaydından. "Bugün ne yaptın"a videolar da eklenir. */
async function yaptigiCumlesi(o, metin, gecmis, d, uretilen, simdi) {
  const x = sade(metin), ogrenme = soz(OGRENDI).test(x), donemli = soz(DONEM).test(x), ne = (k) => `"${kisa(yeri(k), 60)}"`;
  const [defter, alistirma, ders] = await Promise.all([defterim(o.env).catch(() => []), oku(o, "asistan_alistirma"), oku(o, "asistan_ders")]);
  const biten = defter.filter((k) => ["onarildi", "eklendi"].includes(k.durum)).sort((a, b) => (b.degisti || b.son) - (a.degisti || a.son)), l = biten.filter((k) => icinde(d)(gun(k.degisti || k.son))), son = biten[0];
  const sonu = son ? `En son ${tarih(son.degisti || son.son)} ${ne(son)} işini bitirdim.` : "Defterimde bitmiş onarım yok.";
  const dersler = (ders?.dersler || []).filter((k) => !k.kendi && icinde(d)(gun(k.ts))).length, soruluslar = (alistirma?.gunler || []).filter((g) => icinde(d)(g.gun)).reduce((t, g) => t + (g.ogrendi || 0), 0);
  const ogrendigi = dersler + soruluslar ? `${d.ad} ${[dersler && `seninle konuşurken ${dersler} söz`, soruluslar && `kendi alıştırmamda ${soruluslar} yeni soruluş`].filter(Boolean).join(", ")} öğrendim.` : ogrenme && `${d.ad} yeni bir söz öğrenmedim.`;
  if (ogrenme) return [ogrendigi];
  const onardigi = !donemli ? sonu : l.length ? `${d.ad} kodumda ${l.length} işi bitirdim: ${l.slice(0, 4).map(ne).join(", ")}${l.length > 4 ? ` ve ${l.length - 4} iş daha` : ""}.` : `${d.ad} kodumda bitirdiğim onarım yok. ${son ? sonu : ""}`.trim();
  return [...(soz(YAPTI).test(x) ? adetCumlesi(gecmis, d, uretilen, simdi) : []), onardigi, donemli && ogrendigi];
}

/** Son video o hesaba gitti mi: TikTok ve Instagram'ınki paylaşım kaydındadır (sosyal_yayin.js), YouTube'unki üretim geçmişinde. */
async function ulastiCumlesi(o, yer) {
  const [{ hesaplar }, isler] = await Promise.all([hesapOku(o), isOku(o)]), l = hesaplar.filter((h) => h.platform === yer), yerAdi = YERLER[yer];
  if (!l.length) return [`Bağlı ${yerAdi} hesabı yok, video oraya gitmiyor.`, "Bağlamak için: /sosyal bagla"];
  const kapali = !l.some((h) => h.acik) && `${yerAdi} hesabında yükleme kapalı, yeni video gitmez. Açmak için: /sosyal`;
  const is = isler.filter((i) => l.some((h) => h.id === i.h)).sort((a, b) => (b.bitti || b.ts || 0) - (a.bitti || a.ts || 0))[0];
  if (!is) return [`${yerAdi} hesabına daha video gönderilmedi.`, kapali];
  const baslik = (await paylasMeta(o.env, is.v))?.baslik, an = is.bitti || is.ts;
  const hali = { yayinda: `yayında${an ? ` (${tarih(an)})` : ""}`, hata: `yüklenemedi, nedeni: ${is.hata || "kayıtta yok"}`, iptal: "sıradan çıkarıldı, gönderilmedi", gonderildi: "gönderildi, yayınlanması bekleniyor", planli: `sırada${an ? `, saati ${tarih(an)}` : ""}` }[is.durum] || "sırada, önce YouTube'da yayınlanmasını bekliyor";
  return [`${yerAdi} için son video${baslik ? ` ${ad(baslik)}` : ""}: ${hali}.`, is.durum === "yayinda" && is.link, kapali];
}

function harcamaCumlesi(gecmis, d, pod, kira) {
  const l = gecmis.filter((k) => k.usd > 0 && icinde(d)(gun(k.ts))), cizim = l.reduce((t, k) => t + Number(k.usd), 0);
  const podda = Object.entries(pod?.gunler || {}).reduce((t, [g, usd]) => t + (icinde(d)(g) ? Number(usd) || 0 : 0), 0), fark = podda - cizim;
  return [
    !cizim && !podda ? `${d.ad} videoya para harcanmadı.` : fark >= 0.05 ? `${d.ad} pod için yaklaşık ${para(podda)} gitti: ${l.length} videonun çizimi ${para(cizim)}, açılış ve bekleme ${para(fark)}.`
      : `${d.ad} ${l.length} videonun çizimine ${para(cizim)} gitti.`,
    eksikKayit(gecmis, d), kira > 0 && `Disk kirası ayrıca günde ${para(kira)}.`,
  ];
}

async function denemeCumlesi(o, simdi) {
  const ayar = await otopilotAyari(o), kayit = await oku(o, "otopilot_deneme"), saatler = [...new Set([...(ayar.saatler || []), ...(ayar.ek || [])])].sort();
  if (!ayar.deneme || !saatler.length) return [ayar.acik && ayar.mod === "saat" && saatler.length ? `Ekibin denemeleri şu an yapılmıyor, senin otopilotun açık: ${saatler.join(", ")}.` : kayit?.kapali ? "Deneme videoları durdurulmuş." : "Kurulu deneme saati yok."];
  const an = ist(simdi).toISOString().slice(11, 16), kalan = saatler.filter((s) => s > an), acilan = kayit?.gun === gun(simdi) ? kayit.acilis || 0 : 0;
  return [
    kalan.length ? `Sıradaki deneme bugün saat ${kalan[0]}.` : `Bugünün deneme saatleri bitti, sıradaki yarın saat ${ayar.saatler[0]}.`,
    `Her günün saatleri ${ayar.saatler.join(", ")}.`, acilan ? `Bugün deneme için pod ${acilan} kez açıldı.` : "Bugün deneme için pod daha açılmadı.",
  ];
}

const SUSTU = "YouTube şu an yanıt vermiyor, sayıyı okuyamadım.";
async function otopilotCumlesi(o, metin) {
  const ayar = await otopilotAyari(o), ters = /kapa[ln]|durdu/iu.test(metin), saat = ayar.mod === "araliksiz" ? "aralıksız üretiyor" : `saatleri ${(ayar.saatler || []).join(", ")}`;
  return [ayar.deneme ? `Senin otopilotun kapalı. Ekibin günlük denemeleri açık, ${saat}.` : ayar.acik ? `${ters ? "Hayır" : "Evet"}, otopilot açık, ${saat}.` : `${ters ? "Evet" : "Hayır"}, otopilot kapalı.`, "Ayarı için: /otopilot"];
}

/** Pod ya da deneme neden başlamadı: son açma isteği ve senaryo yazımı (otopilot_durum.js). Kayıtta neden yoksa yok denir. */
async function acilmadiCumlesi(o, simdi) {
  const [pod, yazim, bekleyen, deneme] = await Promise.all(["pod_son", "yazim_son", "pod_bekliyor", "otopilot_deneme"].map((k) => oku(o, k))), bugun = (x) => x?.ts && gun(x.ts) === gun(simdi);
  return [
    deneme?.kapali && "Deneme videoları durdurulmuş.",
    bugun(yazim) && yazim.sonuc !== "yazıldı" && `Bugünkü son senaryo (${tarih(yazim.ts)}) ${yazim.sonuc === "başladı" ? "yarıda kaldı" : "yazılamadı"}.`,
    !pod ? "Kayıtta pod açma isteği yok." : pod.ok ? `Son pod isteği ${tarih(pod.ts)}, pod açıldı.` : `Son pod isteği ${tarih(pod.ts)}, açılamadı: ${pod.neden || "nedeni kayıtta yok"}.`,
    bekleyen && "15 dakikada bir yeniden deniyorum, kart boşalınca kendim başlatırım.",
  ];
}

const isaretli = (n) => `${n > 0 ? "+" : ""}${say(n)}`;
async function kanalCumlesi(o, tur, metin, simdi) {
  const token = await o.a.ytAccessToken(o.env).catch(() => ""), k = token && (await kanalOku(o, token).catch(() => null));
  if (!k) return [SUSTU];
  if (tur === "izlenen") {
    const l = (await sonVideolar(token, k.liste, 10).catch(() => [])).filter((v) => v.status?.privacyStatus === "public");
    if (!l.length) return ["Son videoların arasında herkese açık olan yok, bu yüzden izlenme sayısı da yok."];
    return [`Yayındaki son video ${ad(l[0].snippet?.title)}: ${say(l[0].statistics?.viewCount)} izlenme, ${say(l[0].statistics?.likeCount)} beğeni.`];
  }
  // Ölçüm gece yarısı yapılır: bir günün değişimi o günün ölçümünden ertesi günün ölçümüne (bugün için şu ana) kadardır.
  const gunluk = (await oku(o, "kanal_gunluk")) || [], olcum = (g) => gunluk.find((x) => x.gun === g), bugun = gun(simdi);
  const donemler = soz(DONEM).test(sade(metin)) ? [donem(metin, simdi)] : [donem("bugün", simdi), donem("son 7 gün", simdi)];
  const degisim = donemler.map((d) => [d.ad, olcum(d.bas), d.son === bugun ? k : olcum(bugun)]).filter(([, x, y]) => x && y).map(([soz, x, y]) => `${soz} ${isaretli(y.abone - x.abone)} abone ve ${isaretli(y.izlenme - x.izlenme)} izlenme geldi.`);
  return [`Kanalın ${say(k.abone)} abonesi ve toplam ${say(k.izlenme)} izlenmesi var.`, ...(degisim.length || !soz(DONEM).test(sade(metin)) ? degisim : ["O dönemin başındaki sayı kayıtta yok, değişimi söyleyemem."])];
}

async function kusurCumlesi(o) {
  const v = (await oku(o, "inceleme"))?.videolar?.[0];
  if (!v) return ["Daha incelediğim video yok."];
  const yaz = (k, ek = "") => Object.entries(k || {}).filter(([kod]) => KUSURLAR[kod]).map(([kod, nolar]) => `${nolar.length ? `${nolar.join(", ")}. sahnede ` : ""}${KUSURLAR[kod].ad}${ek}`), l = [...yaz(v.k), ...yaz(v.o, " olabilir")], n = kaliteNotu(v);
  return [`Son incelediğim video ${ad(v.b)}${n === null ? "" : `, notu 100 üzerinden ${n}`}.`, l.length ? `Gördüklerim: ${l.join("; ")}.` : v.kor ? "Karelerini okuyamadım, üretim notlarında kusur yok." : "Göze batan kusur görmedim."];
}

/** Sorunun yanıtı olan cümleler. uretilen: şu an üretilenin { ad, yuzde } bilgisi. */
export async function gunCevabi(o, tur, metin, hesap = {}, simdi = Date.now()) {
  const { uretilen, kira = 0 } = hesap;
  if (tur === "kur") return kurCevabi(kurSorusu(metin, sade), await kurOku(o.env, simdi), hesap);
  const d = donem(metin, simdi);
  const gecmis = ["adet", "harcama", "son", "bitti", "link", "ulasti", "yaptigi"].includes(tur) ? (await gecmisOku(o)) || [] : [], son = gecmis[0];
  const yer = tur === "ulasti" && Object.keys(YERLER).find((y) => sade(metin).includes(y.slice(0, 5)));
  const l = yer ? await ulastiCumlesi(o, yer) : tur === "yaptigi" ? await yaptigiCumlesi(o, metin, gecmis, d, uretilen, simdi) : tur === "adet" ? adetCumlesi(gecmis, d, uretilen, simdi) : tur === "harcama" ? harcamaCumlesi(gecmis, d, d.bas > gun(simdi - 32 * GUN_MS) && (await oku(o, "pod_harcama")), kira) : tur === "deneme" ? await denemeCumlesi(o, simdi)
    : tur === "otopilot" ? await otopilotCumlesi(o, metin) : tur === "acilmadi" ? await acilmadiCumlesi(o, simdi) : tur === "kusur" ? await kusurCumlesi(o)
    : ["son", "bitti", "link", "ulasti"].includes(tur) ? sonCumlesi(tur, gecmis, uretilen)
    : await Promise.race([kanalCumlesi(o, tur, metin, simdi), new Promise((ok) => setTimeout(ok, BEKLEME_MS, [SUSTU]))]);
  const satirlar = l.filter(Boolean);
  return tur === "harcama" && /\$[1-9]|\$0\.(?!00)/.test(satirlar.join(" ")) && /(?<!\p{L})(?:lira|tl)/iu.test(metin) ? liraEkle(satirlar, await kurOku(o.env, simdi)) : satirlar;
}
