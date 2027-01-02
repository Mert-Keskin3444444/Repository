/**
 * Bir önceki söze bağlı kısa sözler: "dün" (az önce bugünü sormuştu), "yeter mi" (az önce bakiyeyi sormuştu), "geri al" (az önce bir ayar değişti).
 * Tek başına bir şey demezler, önlerindeki sözle birlikte kodla anlaşılırlar; önlerinde uyan bir şey yoksa boş döner ve söz her zamanki yoldan gider.
 */
import { gunSorusu, tamSoru } from "./gun_sorusu.js";
import { yakinNot } from "./is_sozu.js";
import { DONEM, sade } from "./soru_kalibi.js";

const ON_DK = 600000, KAC_SOZ = 4;
const DONEMLI = new Set(["adet", "harcama", "bitti", "kusur", "kanal", "izlenen", "deneme", "yaptigi", "hataOldu"]); // dönemi değişince aynı soru kalan türler
const BAS = /^(?:(?:peki|ya|ee+|e|tamam|hmm+|bide|bi de|bir de) )+/, SON = / (?:ya|peki|kac|ne kadar|ne oldu|nasildi)$/;
const YALNIZ_DONEM = new RegExp(`^(?:${DONEM})(?:kiler|ki|nun|nin)?$`), DONEM_YERI = new RegExp(`(^| )(?:${DONEM})(?= |$)`);
// [botun az önce söylediği (boşsa hiçbir şey konuşulmadı: "bakiye" ekranı sohbete yazılmadan açılır), Mert'in eklediği, ikisinin birlikte sorduğu]
const ARDINDAN = [
  [/^$|^Bakiye \$|^💰|ekran açıldı: \/bakiye/u, /^(?:bu )?(?:para |bakiye )?(?:yeter|yetiyo?r?|yetecek) ?m[iu]$|^ne kadar (?:gider|yeter|dayanir)$|^kac gun (?:gider|yeter|dayanir)$/, "bakiye ne zaman biter"],
  [/^Bakiye \$|^💰|ekran açıldı: \/bakiye/u, /^(?:bu parayla |bununla )?kac video (?:cikar|yapar|yapariz|eder)$/, "bu parayla kaç video çıkar"],
  [/(?:Kuyrukta|Sırada) \d+ video|ekran açıldı: \/kuyruk/u, /^(?:hepsi |toplam |bunlar )?(?:kac para|ne kadar|kac dolar) ?(?:tutar|eder|yazar|tutuyo?r?)?$|^(?:hepsi |bunlar )?(?:ne zaman|kacta) (?:biter|bitiyo?r?|bitecek)$|^(?:hepsi |toplam |bunlar )?(?:ne kadar|kac dakika|kac saat) (?:surer|suruyo?r?|surecek)$/, "bi video kaç para"], // yanıt kuyruğun tamamını da sayar
];

/** Sözün önündekiyle birlikte sorduğu tam soru ("dün" → "dun kac video cikti"); yoksa "". */
export function devamSorusu(metin, gecmis, simdi = Date.now()) {
  const x = sade(metin).replace(BAS, "").replace(SON, "");
  if (!x || x.length > 40) return "";
  if (!YALNIZ_DONEM.test(x)) {
    const y = sade(metin).replace(BAS, ""), uyan = ARDINDAN.filter(([, k]) => k.test(y)), not = uyan.length ? yakinNot(gecmis, simdi) : "";
    return uyan.find(([bot]) => bot.test(not))?.[2] || "";
  }
  const sorulan = gecmis.filter((m) => m.role === "user" && simdi - m.ts < ON_DK).slice(-KAC_SOZ).reverse().map((m) => m.parts?.[0]?.text || "");
  const once = sorulan.find((s) => !YALNIZ_DONEM.test(sade(s).replace(BAS, "").replace(SON, ""))); // "dün" > "geçen hafta": ikisi de ilk soruyu sürdürür
  const soru = once ? tamSoru(once) : "", tur = soru && gunSorusu(soru);
  if (!DONEMLI.has(tur)) return "";
  const eski = sade(soru), yeni = DONEM_YERI.test(eski) ? eski.replace(DONEM_YERI, `$1${x}`) : `${x} ${eski}`;
  return gunSorusu(yeni) === tur ? yeni : "";
}

// ───────── Yarım emir ─────────
// Mert'in bir önceki sözünün konusu: "müzik açık mı" → "kapat", "sesi kadın yap" → "yok erkek olsun".
const KONUSU = [[/oto ?pilot/, "otopilotu"], [/muzi[kg]/, "müziği"], [/alt ?yazi/, "altyazıyı"], [/(?:^| )(?:ses[iu]?(?: |$)|anlatici|seslendir|kadin|erkek)/, "sesi"], [/(?:^| )sure(?:yi|si|sini)?(?: |$)|saniye/, "süreyi"], [/yatay|dikey|shorts?(?: |$)/, "yeni videolar"], [/kalite|4 ?k(?: |$)|1080|720/, "kaliteyi"], [/kuyru|(?:^| )sirada/, "kuyruğu"], [/takvim/, "takvimi"], [/sessiz saat/, "sessiz saatleri"], [/(?:^| )(?:pod|vds|makine|sunucu)/, "podu"]];
// Sözde yapılacak bir şey ya da yeni bir değer olmalı: "tamam", "bak", "su" bir şey istemez.
const ISTEK = /\d|(?:^| )(?:ac|kapa|goster|getir|sil|bosalt|temizle|iptal|durdur|baslat|kaldir|degis|yap|ol(?:sun|masin)|al(?= |$)|koy|kis|artir|azalt|ekle|kadin|erkek|yatay|dikey|normal)/;
const FIIL = /(?:^| )(ac|goster|kapat|kaldir|getir)(?:sana|sene)?(?: |$)/, EK_BASI = /^(?:(?:yok|hayir|tamam|peki|e|ya|o zaman|iyi|dur|hadi|bide|bi de|bir de) )+/, EK_SONU = /(?: (?:o zaman|madem|geri|da|de|kanka|abi|hadi|ya|lutfen|artik))+$/;
/**
 * Yarım emrin önündekiyle tamamlanmış hâlleri, denenecek sırayla: "kapat" → ["müziği kapat", "müziği kapat artık"], "istatistikleri de" → ["istatistikleri aç"].
 * Önceki sözün tek konusu olmalı ve tek bir videoyu anlatmamalı. Hangisinin gerçekten bir iş olduğuna çağıran bakar (ayarSozu).
 */
export function yarimEmir(metin, gecmis, simdi = Date.now()) {
  const x = sade(metin), once = gecmis.findLast((m) => m.role === "user"), y = sade(once?.parts?.[0]?.text || "");
  if (!x || x.split(" ").length > 5 || /\?\s*$/.test(metin) || !y || simdi - once.ts > ON_DK || /(?:^| )(?:(?:bu|su|o|son|ilk|ikinci|sonuncu) video|video(?:yu|nun|ya|da|daki))(?: |$)/.test(y)) return [];
  const oz = x.replace(EK_BASI, "").replace(EK_SONU, ""), konular = KONUSU.filter(([k]) => k.test(y)), fiil = y.match(FIIL)?.[1];
  if (/ (?:da|de)$/.test(x) && oz && fiil && !FIIL.test(oz)) return [`${oz} ${fiil}`]; // "müziği de"
  if (!ISTEK.test(oz) || konular.length !== 1 || (/hepsi/.test(oz) && konular[0][1] !== "kuyruğu") || KONUSU.some(([k, ad]) => k.test(oz) && ad !== konular[0][1])) return []; // kendi konusunu söylüyor
  const ad = konular[0][1];
  if ((ad === "süreyi" && !/^\d+(?: ?(?:sn|saniye)\S*)?(?: (?:yap|ol)\S*)?$/.test(oz)) || (ad === "yeni videolar" && !/yatay|dikey/.test(oz))) return [];
  return [`${ad} ${oz}`, `${ad} ${oz} artık`, `${oz} artık`, ...(/ /.test(oz) ? [] : [`${ad} ${oz} olsun artık`]), ...(/kuyru|otopilot/.test(ad) ? [oz.replace(/(^| )tane(?= |$)/, "$1video")] : [])]; // "bi tane daha ekle"
}

// ───────── Geri alma ─────────
const GERI = /^(?:(?:tamam|yok|ya|hadi|onu|bunu|ayari|abi|kanka|dur) )*(?:geri (?:al|ac|getir|cevir)(?:sana|sene)?|eski hal(?:ine|ini)? (?:getir|don|dondur)(?:sene)?|(?:eskisi|onceki) gibi (?:olsun|kalsin|yap)|eskiye don|vazgec(?:tim|tik)?|istemiyorum|boyle olmasin)(?: (?:kanka|abi|lutfen|hadi|ya))?$/;
/** kayit: son ayar değişikliği { ts, satir: bota yazdırdığı, isler: eski hâline getiren işler }. Bot en son onu söylediyse geri alınacak işler, yoksa null. */
export const geriAlinacak = (metin) => GERI.test(sade(metin));
export function geriIsleri(kayit, gecmis, simdi = Date.now()) {
  const not = kayit?.isler?.length && simdi - kayit.ts < ON_DK ? yakinNot(gecmis, simdi) : "";
  return not && not.includes(kayit.satir) ? { isler: kayit.isler } : null;
}
