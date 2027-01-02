/**
 * Mert'in "yapma" dediği sözler ("pod açma", "müziği kapatma", "yarın yayınlama", "dur bi dakka") ve saate bağladığı açma kapama ("podu 1 saat sonra
 * kapat", "otopilotu cumaya kadar durdur"). Küçük model "silme" sözüne silme düğmesi çıkarıyor, "1 saat sonra kapat"ı hemen kapatıyordu.
 * "Yapma" sözünde hiçbir iş yapılmaz: şimdiki durum kayıttan yazılır ki kendiliğinden olacak bir şey (otopilot, saati kurulu video) gözden kaçmasın.
 */
import { hatirlatmaKomutu, vakitSozu } from "./hatirlat_sozu.js";
import { ONAY_BEKLER, yakinNot } from "./is_sozu.js";
import { sade } from "./soru_kalibi.js";

const DOLGU = "daha|tamam|yok|hayir|dur|ya|abi|kanka|kocum|sen|sakin|lutfen|hadi|bak|simdi|simdilik|artik|hic|bence|neyse|ama|ha|hemen|sonra|begenmedim|bekle|o zaman|olur mu|tamam mi";
const BAS = new RegExp(`^(?:(?:${DOLGU}) )+`), SON = new RegExp(`(?: (?:${DOLGU}|onu|bunu|sunu|(?:(?:biraz|bi|azicik) )?(?:dinlenelim|ara verelim|mola verelim)))+$`);
const yapma = (f) => `(?:${f})m[ae](?:sana|sene|yin|yelim|yalim)?`;
const SURE = "(?:\\d+|bir|bi|iki|uc|dort|bes|on) (?:gun|hafta|saat)", SUREC = `[a-z]+ kadar|${SURE}(?:ligine|lugune|lik|luk)?`;
const GUNU = `${SUREC}|(?:bir|bi) (?:sure|muddet|sureligine)|bugun|yarin|bu (?:gun|aksam|gece|hafta)|hafta sonu|(?:pazartesi|sali|carsamba|persembe|cuma|cumartesi|pazar)(?: gunu)?`;
const POD = "(?:pod|vds|makine|sunucu)[a-z]*", KALSIN = "(?:(?:ayni|acik|oyle|boyle|oldugu gibi) )*(?:kalsin|dursun)";
const YAYINLAMAM = "Tamam, ben yayına göndermiyorum.";
const KORU = `(?:${yapma("kapat|degistir|elle|dokun|kaldir|boz|sil|cikar")}|(?:kapan|degis|kalk)m[ae]sin|${KALSIN})`;
const AYAR = [["muzi[kg][a-z]*", "müzik açık mı"], ["alt ?yazi[a-z]*", "altyazı açık mı"], ["(?:kalite|cozunurlu[kg])[a-z]*", "kalite ne"], ["(?:video[a-z]* )?sure(?:yi|si|sini|ye|sine)?", "süre kaç"], ["(?:anlatici|ses)[a-z]*", "anlatıcı kim"], ["oto ?pilot[a-z]*", "otopilot açık mı"]];
// [söz, yanıtın başı, şimdiki durumu veren soru (GÜN: sözdeki gün, yoksa bugün)]
const kur = () => [
  ...AYAR.flatMap(([ad, soru]) => [[`${ad} ${KORU}`, "Tamam, dokunmuyorum.", soru], [`${ad} ${yapma("ac")}|${ad} acilmasin`, "Tamam, açmıyorum.", soru]]),
  [`(?:4 ?k|1080p?|720p?) ${yapma("yap|cek|uret|ol")}|(?:4 ?k|1080p?|720p?) (?:olmasin|istemiyorum)`, "Tamam, dokunmuyorum.", "kalite ne"],
  [`(?:(?:${GUNU}|aksam|gece) )?${POD} (?:${yapma("kapat|durdur|elle|dokun")}|kapanmasin|${KALSIN})`, "Tamam, elle kapatmıyorum. Üretim bitince kendiliğinden kapanır, süresi /kapanma ekranında.", "pod açık mı"],
  [`${POD} (?:(?:is|isi|video|uretim)[a-z]* )?bit(?:ince|tiginde|er bitmez) (?:kapat|kapansin|kapa|kapanir)(?:sana|sene)?|(?:is|isi|video|uretim)[a-z]* bit(?:ince|tiginde|er bitmez) ${POD} (?:kapat|kapansin|kapa)(?:sana|sene)?`, "Zaten öyle: üretim bitince pod kendiliğinden kapanır. Ne kadar bekleyeceği /kapanma ekranında.", "pod açık mı"],
  [`(?:(?:${GUNU}) )?${POD} (?:(?:${GUNU}) )?(?:${yapma("ac|baslat|calistir")}|(?:acil|basla|calis)m[ae]sin)(?: (?:${GUNU}))?|(?:${POD} )?(?:bosuna|bos yere|gereksiz(?: yere)?) (?:${POD} )?(?:${yapma("ac")}|(?:acil|calis|yan)masin)`, "Tamam, ben açmıyorum.", "GÜN ne yayınlanacak"],
  [`(?:hicbir|bir|bi) ?sey ${yapma("yap")}|(?:dur )+${yapma("yap")}|${yapma("baslat")}|(?:(?:${GUNU}) )?(?:(?:yeni|baska|daha|hicbir|bi|bir|deneme) )*(?:video(?:lar|su|lari)?|deneme(?:leri|ler)?) (?:(?:${GUNU}) )?(?:${yapma("uret|yap|cek|baslat|hazirla")}|(?:uretil|yapil)mesin|istemiyorum)(?: (?:${GUNU}))?|(?:(?:${GUNU}) )?para ${yapma("harca|yak")}(?: (?:${GUNU}))?|(?:(?:${GUNU}) )?uretim[ea]? (?:${yapma("yap|basla|baslat")}|(?:olma|baslama|yapilma)sin)`, "Tamam, ben yeni video başlatmıyorum.", "GÜN ne yayınlanacak"],
  ["bugunluk (?:bu kadar )?(?:video )?(?:yeter|yeterli)|bugunluk bu kadar(?: yeter)?|(?:yeter )?bu kadar video(?: yeter(?:li)?)?|bu kadar yeter bugunluk", "Tamam, bugün yeni video başlatmıyorum.", "bugün ne yayınlanacak"],
  [`(?:(?:${GUNU}) )?(?:(?:(?:(?:son|bu|o|su) )?video(?:yu|lari|m|mi)|hepsini|hicbirini|hicbir (?:sey|video[a-z]*)|onu|bunu) )?(?:(?:${GUNU}) )?(?:${yapma("yayinla|yukle|paylas|herkese ac")}|(?:yayinlan|yuklen|paylasil)m[ae]sin)(?: (?:${GUNU}))?|(?:(?:(?:son|bu|o|su) )?video(?:yu|m|mi)|onu|bunu|sunu) (?:(?:${GUNU}) )?(?:beklet|beklemeye al|askiya al|beklesin)(?:sene|sana)?|(?:${GUNU}) (?:video )?${yapma("at")}|(?:hemen|video[a-z]*|hicbirini|hepsini) ${yapma("at")}|(?:${GUNU}) (?:yayin|video) (?:olmasin|cikmasin)|(?:yayin|video) (?:olmasin|cikmasin) (?:${GUNU})`, YAYINLAMAM, "GÜN ne yayınlanacak"],
  [`(?:(?:(?:son|ilk|eski|yeni|butun|tum|bu|su|o) )*video[a-z]*|hepsini|hicbirini|hicbir seyi|onu|bunu|sunu|(?:bir|ikin|ucun|dordun)[a-z]*c[iu]y[iu]|sonuncuyu|ilkini|baslik|kapak|kuyru[kg][a-z]*|isi|hicbir ?sey[a-z]*|(?:baslig|kapag|senaryo|aciklama|kanal|ayar)[a-z]*) (?:${yapma("sil|gizle|kaldir|cikar|bosalt|temizle|elle|dokun|degistir")}|(?:silin|gizlen|kalk)m[ae]sin|${KALSIN})|${yapma("sil|elle|dokun|gizle")}`, "Tamam, dokunmuyorum.", ""],
  [`(?:(?:hicbir|gelen|butun|tum) )?yorum[a-z]* (?:otomatik |kendin )?(?:${yapma("cevap ver|cevap yaz|yanit ver|yanit yaz|cevapla|yanitla|karis|elle|dokun|yaz")}|(?:cevap|yanit) (?:yazil|veril)mesin)`, "Tamam, yazmıyorum. Yorum yanıtı zaten sen dokunmadan gitmez.", ""],
  [`(?:(?:video|yeni) )?(?:basli[kg][a-z]*|bas(?:ligin|liklarin) (?:icine|sonuna|basina)) emoji[a-z]* (?:${yapma("koy|ekle|kullan|yaz|at|yap")}|olmasin|istemiyorum)`, "Başlıklara emoji koymuyorum. Emojili bir başlık görürsen \"başlığını değiştir\" yaz, yenilerini yazayım.", ""],
  [`(?:(?:onu|bunu|ayari) )?geri ${yapma("al|cevir|getir")}`, "Tamam, olduğu gibi kalıyor.", ""],
].map(([x, ...k]) => [new RegExp(`^(?:${x})$`), ...k]);
let kurallar; // desenler ilk "yapma" sözünde kurulur, bot açılırken değil
const GEREK = /beklet|bekleme|askiya|beklesin|m[ae](?:sana|sene|yin|yelim|yalim|sin)?(?: |$)|kalsin|dursun|yeter|istemiyorum|bit(?:ince|tiginde|er)/;
const BEKLE = /^(?:(?:dur|bekle(?:sene)?|biraz|beni|az|bi|bir|dakka|dakika|dk|saniye|sn) ?)+$/, BEKLESIN = /bekle|(?:bir?|az) (?:dakka|dakika|dk|saniye|sn)/, BOSVER = /^(?:(?:bosver(?:sene|elim)?|bos ver(?:sene)?|gerek yok|gec|onu|bunu|gitsin) ?)+$/, GECTI = /bos ?ver|gerek yok/;

const MOD_NOTU = { auto: "Yeni biten video kendiliğinden herkese açılıyor, önce sana sormamı istersen: /yayin_mod", takvim: "Yeni biten video takvimdeki boş saatte kendiliğinden açılıyor, önce sana sormamı istersen: /yayin_mod", manuel: "Yeni biten video senin onayını bekler." };
const EKI = / (?:kanka|abi|ya|lutfen|kocum|tamam|sen|hadi|hemen)$/;
const turkce = (x) => [["gun", "gün"], ["uc ", "üç "], ["dort", "dört"], ["carsamba", "çarşamba"], ["persembe", "perşembe"], ["saliya", "salıya"], ["yarin", "yarın"]].reduce((t, [a, b]) => t.replace(a, b), x);
/** "Yapma" sözünün { bas, soru }'su; soru boşsa sorulacak durum yoktur. Tanınmazsa null. */
export function yapmaSozu(metin) {
  const x = sade(metin), oz = x.replace(BAS, "").replace(SON, "");
  if (x.length > 60 || !GEREK.test(x) || /\?\s*$/.test(metin)) return null;
  const k = (kurallar ||= kur()).find(([r]) => r.test(oz) || r.test(x));
  const gunu = k?.[2] && x.match(new RegExp(`(?:^| )(${GUNU})(?= |$)`))?.[1]?.replace(/^bi.*(?:sure|muddet).*$/, ""); // "bi süre": günü belli değil
  return k ? { bas: k[1], soru: k[1] === YAYINLAMAM && !gunu ? "" : k[2].replace("GÜN", turkce(gunu || "bugün")) } : null;
}

// ───────── Saate bağlanan açma kapama ─────────
const SAATLI = /^(?:(pod|vds|makine|sunucu|oto ?pilot)[a-z]*(?: y?[iu])? )(?:(?:geri|tekrar|yeniden) )?(ac|baslat|calistir|kapat|durdur)(?:sana|sene|ar ?misin|ir ?misin|iver|alim|elim)?$/;
const PILOT = /(?:^| )oto ?pilot[a-z]*(?= |$)/, DURSUN = /(?:^| )(?:kapat|durdur|ara ver|beklet|calistirma|kapali (?:kalsin|dursun|olsun))(?:sana|sene|alim|elim)?(?= |$)/;
const KADAR = { yarina: "yarın", pazartesiye: "pazartesi", saliya: "salı", carsambaya: "çarşamba", persembeye: "perşembe", cumaya: "cuma", cumartesiye: "cumartesi", pazara: "pazar", haftaya: "haftaya" };
const araVakti = (x) => KADAR[x.match(/^(\S+) kadar$/)?.[1]] || (new RegExp(`^${SURE}(?:ligine|lugune|lik|luk)?$`).test(x) ? `${x.replace(/(gun|hafta|saat)l[iu].*$/, "$1").replace(/^bi /, "bir ").replace("gun", "gün")} sonra` : "");
/**
 * Saati gelince yapılacak açma kapama: { komut: hatırlatma, yanit, simdi: hemen yapılacak söz }. Bot podu ve otopilotu saate kuramaz:
 * o saatte Mert'e hatırlatır. "Otopilotu cumaya kadar durdur" şimdi kapatır, cuma günü açmayı hatırlatır.
 */
export function saatliSoz(metin, simdi = Date.now()) {
  const x = sade(metin).replace(BAS, "").replace(SON, "");
  if (x.length > 60 || !/pod|vds|makine|sunucu|pilot/.test(x)) return null;
  const ne = PILOT.test(x) && DURSUN.test(x) ? araVakti(x.replace(PILOT, "").replace(DURSUN, "").trim()) : "", komut = ne && hatirlatmaKomutu(`${ne} otopilotu açmamı hatırlat`, "", simdi);
  if (komut?.includes(" kur ")) return { komut, simdi: "otopilotu kapat", yanit: "Açmanı o zaman hatırlatacağım." };
  const v = vakitSozu(metin, simdi), [, kim, fiil] = (v?.ts && !v.her && sade(v.metin).replace(BAS, "").replace(SON, "").match(SAATLI)) || [];
  if (!kim || x.split(" ").length > 9) return null;
  const pod = !/pilot/.test(kim), kapat = /kapat|durdur/.test(fiil), t = new Date(v.ts + 10800000).toISOString(), ad = pod ? "Podu" : "Otopilotu";
  return { komut: `/hatirlatici kur ${t.slice(8, 10)}.${t.slice(5, 7)} ${t.slice(11, 16)} ${ad} ${kapat ? "kapat" : "aç"}`, simdi: "", yanit: `${ad} kendim saate bağlayamıyorum, o saatte sana hatırlatacağım.${pod && kapat ? " Üretim bitince zaten kendiliğinden kapanır." : ""}` };
}

/** Saate bağlanan açma kapamanın yanıtı: { yanit, isler } ya da null. kur(komut): hatırlatmayı yazar; emir(söz): hemen yapılacak sözün işleri. */
export async function saatliYanit(metin, { kur, emir }, simdi = Date.now()) {
  const s = saatliSoz(metin, simdi), isler = s?.simdi ? emir(s.simdi) : [];
  if (!s || (s.simdi && !isler?.length)) return null;
  await kur(s.komut);
  return { yanit: s.yanit, isler };
}

const DENEME_DURSUN = /^(?:ekibin |gunluk )?deneme(?:leri|ler)?(?: video(?:su|lari|larini|lar))? (?:durdur|kapat|iptal et|dursun|kapansin|bitsin|istemiyorum)(?:sana|sene|alim|elim)?$/;
/** "Yapma" sözünün yanıtı: { yanit } ya da null, "denemeleri durdur" ise işi de taşır. durum(soru): kayıttan yanıt; uretilen: şu an üretilen iş; mod: yayın modu. */
export async function yapmaYaniti(metin, gecmis, { durum, uretilen, mod }, simdi = Date.now()) {
  const suruyor = uretilen ? ' Üretilen video sürüyor, onu da durdurmamı istersen "durdur" yaz.' : "", x = sade(metin), not = yakinNot(gecmis, simdi), y = yapmaSozu(metin);
  const sor = async (soru) => (await durum(soru).catch(() => "")).replace(/^(?:Evet|Hayır), (\p{L})/u, (_, h) => h.toLocaleUpperCase("tr")).replace(/ (?:Değiştirmek|Ayarı) için: \S+$/u, "").replace(/\S+ için saati yazılmış video yok\. ?| ?Kuyrukta saati yazılmamış \d+ video var\./gu, "").trim();
  if (DENEME_DURSUN.test(x.replace(BAS, "").replace(SON, ""))) { // Mert'in kendi otopilotu açıksa deneme yapılmıyordur, o kapatılmaz
    const hal = await sor("otopilot açık mı");
    return /denemeleri açık/u.test(hal) ? { isler: [{ is: "otopilot_kapat" }] } : { yanit: `Deneme videosu zaten yapılmıyor. ${hal}`.trim() };
  }
  if (!y) {
    if (BEKLE.test(x.replace(EKI, "")) && BEKLESIN.test(x) && !/\?\s*$/.test(not)) return { yanit: `Tamam, bekliyorum.${suruyor}` }; // "ne kadar sürsün?" > "bir dakika" bekleme değildir
    return GECTI.test(x) && BOSVER.test(x.replace(BAS, "").replace(SON, "")) && (!not || /\?\s*$/.test(not)) ? { yanit: "Tamam, geçtik." } : null;
  }
  if (not.includes(ONAY_BEKLER)) return { yanit: "Tamam, dokunmuyorum. Düğmeye dokunmadıysan hiçbir şey değişmedi." };
  if (y.bas === YAYINLAMAM && !y.soru) { // gün söylenmedi: saati kurulu olan ve yeni bitecek olan yine de kendiliğinden çıkar
    const kurulu = (await Promise.all(["bugün", "yarın"].map((g) => sor(`${g} ne yayınlanacak`)))).flatMap((l) => l.match(/[^.]*herkese açılacak: .*?(?:\d\d:\d\d)\./gu) || []).map((l) => l.trim());
    return { yanit: [y.bas, ...kurulu, kurulu.length ? "Kurulu saati kaldırmak için: /takvim" : "", MOD_NOTU[mod] || ""].filter(Boolean).join("\n") };
  }
  const gunlu = / ne yayınlanacak$/.test(y.soru), hal = y.soru && ((await sor(y.soru)) || (gunlu ? await sor("otopilot açık mı") : ""));
  const bekliyor = gunlu && /otopilot açık|Otopilotun \S+ \d|deneme videoları|denemeleri açık/iu.test(hal), surec = x.match(new RegExp(`(?:^| )(${SUREC})(?= |$)`))?.[1], haftaGunu = metin.match(/(?<!\p{L})(?:pazartesi|salı|çarşamba|perşembe|cumartesi|cuma|pazar)(?!\p{L})/iu)?.[0].toLocaleLowerCase("tr");
  const ekler = [bekliyor ? `Onu da istemiyorsan "${surec ? `otopilotu ${turkce(surec)} durdur` : /deneme/u.test(hal) ? "denemeleri durdur" : haftaGunu ? `${haftaGunu} günü video yapma` : "otopilotu kapat"}" yaz.` : "", /herkese açılacak/u.test(hal) ? "Kurulu saati kaldırmak için: /takvim" : ""];
  return { yanit: [y.bas + (/başlatmıyorum|açmıyorum/u.test(y.bas) ? suruyor : ""), hal, ...ekler].filter(Boolean).join("\n") };
}
