/**
 * Videoların kendisi sorulunca kayıttan yanıt: "son videonun adı ne", "son videoya kaç yorum geldi", "dünkü video kaç izlendi", "en çok izlenen
 * videom hangisi", "toplam kaç video var", "sıradaki video ne zaman çıkacak", "pod bugün kaç saat çalıştı", "saat kaç". Soruyu gun_sorusu.js
 * tanıtır, dar okuma kuralı aynıdır (soru_kalibi.js). Küçük model bunların çoğunu DURUM'da göremiyor, sayıyı tahmin ediyordu.
 */
import { tipikIzlenme } from "./karne.js";
import { otopilotAyari } from "./otopilot.js";
import { gecmisOku, gun, ist, izlemeAdresi, kanalOku, para, say, sonVideolar, tarih } from "./panel.js";
import { KART_SAAT } from "./runpod.js";
import { ad, donem, DONEM, GUN_MS, HAL, icinde, oku, sade, soz, SUSTU, yalniz } from "./soru_kalibi.js";
import { TARZLAR } from "./tarz.js";
import { tamZaman } from "./zaman_yaz.js";

const VIDEO = "video(?:m|mun|muz|muzun|nun|ya|ma|muza|da|daki|mda|muzda|lar|larim|larimiz|larin|larimin|larimizin|lara|lardan|yu|su|n)?";
const CIKAN = "biten|cikan|yuklenen|yayinlanan|uretilen|cikardigimiz|yaptigin|yaptigimiz|attigimiz|attigin|yukledigimiz|yukledigin|yayinladigimiz", ADET = { iki: 2, uc: 3, dort: 4, bes: 5, on: 10 }, KAC_TANE = `\\d{1,2}|${Object.keys(ADET).join("|")}`;
const SON = `son(?:uncu)? (?:(?:${CIKAN}) )?${VIDEO}`, SON_KAC = `son (?:${KAC_TANE}) ${VIDEO}`;
const IZLENDI = "izlen(?:di|mis)(?: ?m[iu])?|izlenme(?:si|leri)?", BEGENI = "begeni(?:si|ler|leri)?|begen(?:ildi|ilmis)|like(?:i)?", YORUM = "yorum(?:u|lar|lari)?";
const GELDI = "(?:geldi|gelmis|var|aldi|almis|oldu|yapildi|yazildi|atildi)(?: ?m[iu])?";
const CIKTI = "cik(?:ti|mis)|bit(?:ti|mis)|yuklen(?:di|mis)|yukledik|yayinlan(?:di|mis)|yayinladik|yapildi|yaptik|uretil(?:di|mis)|urettik|atti[km]|atmisiz";
const KUNYE = "ad(?:i|ini)|isim|ismi(?:ni)?|baslig(?:i|ini)|konu(?:su|sunu)|tarz(?:i|ini|da|daydi)?|sure(?:si|sini)|uzunlug(?:u|unu)|kalite(?:si|sini)|cozunurlug(?:u|unu)|kac (?:saniye|sn|dakika|dk|k)(?:lik|likti|ydi)?|kaca|kac para|maliyeti(?:ni)?|ne hakkinda(?:ydi)?|ne zaman|kacta|hangisi(?:ydi)?|neydi|neymis|ne kadar(?:a)?";
const NE = "ne|neydi|nedir|neymis|kac|kaca|kacta|hangi|hangisi|hangisiydi";
const EN = "daha (?:cok|az)|en (?:cok|fazla|az|iyi|kotu|populer|pahali|pahaliya|ucuz|ucuza|uzun|maliyetli)", PAHA = "pahali(?:ya)?|ucuz(?:a)?|maliyetli|uzun suren";
const OLCU = `izlen(?:en|di|mis)|begenil(?:en|di)|begeni (?:alan|aldi|almis)|yorum (?:alan|aldi|almis|gelen|geldi)|en iyi|en kotu|populer|tutan|patlayan|${PAHA}`;
const YENI = `(?:siradaki|sonraki|yeni) ${VIDEO}`, GELECEK = "(?:cikacak|gelecek|yayinlanacak|yuklenecek|baslayacak|uretilecek|yapilacak|olacak)(?: ?m[iu])?|cikiyo?r?|cikar|gelir|baslar", URETIYOR = "uretil(?:iyo?r?|iyor)|uretiyorsun|uretiyosun|uretilen", YAPIYOR = "yapiyo(?:n|sun|rsun|ruz|z)";
const KIYAS = "(?:kiyasla|karsilastir)(?:sana|r ?m[iu]s[iu]n|yalim|alim)?";
const POD = "pod(?:u|un|lar)?|vds|sunucu|makine|h100|kart", ACIK = "calis(?:ti|mis|iyo?r?)|acik(?:ti|mis)?|acik kal(?:di|mis)|acilali|kullandi[mk]|kullanildi", KAC_SAAT = "kac (?:saat|dakika|dk)(?:tir|ti|dir)?|ne kadar(?:dir)?";

/** Bu sözlerden biri geçmiyorsa aşağıdaki desenler hiç kurulmaz: günlük sohbetin ilk mesajı 6 ms daha hafif olur. */
export const VIDEO_ISI = /video|izlenen|cikacak|uretil|uretiyo|siradaki|en son|pod|vds|sunucu|makine|h100|kart|saat|gun|ayin|tarih/;
export const VIDEO_TURLERI = {
  kunye: (x) => (soz(SON).test(x) && (soz(KUNYE).test(x) || / ne$/.test(x)) || soz("en son ne zaman").test(x) && (soz(VIDEO).test(x) && soz(CIKTI).test(x) || soz("yukledi[kn]|yayinladi[kn]").test(x))) &&
    yalniz("en son|son|sonuncu", CIKAN, VIDEO, KUNYE, NE, CIKTI, "surdu|surmus|tuttu|mal oldu|patladi|idi|yukledin|yayinladin|soyler misin").test(x),
  izlenen: (x) => (soz(`${SON}|${SON_KAC}`).test(x) || soz(`(?:${DONEM}) (?:(?:${CIKAN}) )?${VIDEO}`).test(x) && soz(`(?:bugun|dun|hafta|ay|gun)k[iu]|${CIKAN}`).test(x)) && soz(`${IZLENDI}|${BEGENI}|${YORUM}`).test(x) &&
    /(?:^| )(?:kac|ne kadar|nasil)(?: |$)|(?:geldi|gelmis|var|aldi|almis|begenildi) ?m[iu](?: |$)/.test(x) && yalniz("en son|son|sonuncu", DONEM, CIKAN, VIDEO, IZLENDI, BEGENI, YORUM, GELDI, KAC_TANE, "kac|ne kadar|nasil|hic|kisi|kez|kere|defa|mi").test(x),
  enler: (x) => soz(EN).test(x) && (soz(VIDEO).test(x) || /izlenen(?:i|im|imiz)? (?:hangisi|ne|neydi)$/.test(x)) && soz(OLCU).test(x) && yalniz(EN, OLCU, "izleneni(?:m|miz)?", VIDEO, DONEM, "(?:bu|gecen) (?:haftanin|ayin)", NE, "kanal(?:da|daki|in|im|imda|imdaki|imin)?|bugune kadar(?:ki)?|benim|bizim|begeni|yorum|izlenme|alan|yapimi|uretimi|suren|goster|var").test(x),
  // "Son iki videoyu kıyasla", "en son hangi video tuttu": sayılar YouTube'da, modele bırakılınca tahmin yazıyordu.
  kiyas: (x) => soz(KIYAS).test(x) && soz(VIDEO).test(x) && yalniz(KIYAS, "son|en son", KAC_TANE, CIKAN, VIDEO, "birbiriyle|arasinda|izlenme(?:leri|lerini|si|sini)?|hangisi|daha iyi").test(x),
  tutan: (x) => soz("tuttu|tutmus|tutan|patladi|patlamis|patlayan").test(x) && soz("en son|son").test(x) && soz("hangi|hangisi").test(x) && yalniz("en son|son", "hangi|hangisi", VIDEO, "tuttu|tutmus|tutan|patladi|patlamis|patlayan", "iyi|cok").test(x),
  toplam: (x) => soz("kac").test(x) && soz(VIDEO).test(x) && !soz(DONEM).test(x) && soz("toplam(?:da)?|simdiye kadar|bugune kadar|kanal(?:da|im|imda|imizda)?|video(?:m|muz)|yayinda").test(x) &&
    yalniz("kac", VIDEO, "kanal(?:da|im|imda|imizda)?|bugune kadar|yayinda", "var|oldu|olduk|birikti|yuklu", CIKTI).test(x),
  // "Yarın kaç video çıkacak": bu söze para hesabı ("en çok 11 video") yanıt diye veriliyordu.
  cikacak: (x) => soz("yarin(?:ki)?|bugun(?:ku)?|(?:bu )?aksam").test(x) && (soz(`kac|hangi|hangileri|ne|neler`).test(x) || /yarin/.test(x)) && (soz(VIDEO).test(x) && soz(`${GELECEK}|var(?: ?m[iu])?`).test(x) || soz("cikacak|yayinlanacak|yuklenecek").test(x)) &&
    yalniz("yarin(?:ki)?|bugun(?:ku)?|(?:bu )?aksam", VIDEO, GELECEK, "kac|hangi|hangileri|ne|neler|ne zaman|kacta|var(?: ?m[iu])?", "youtubea?|kanala|yayina|daha").test(x) && !/^(?:yarin|bugun) ne olacak$/.test(x),
  siradaki: (x) => (soz(YENI).test(x) && soz(`${NE}|ne zaman|var m[iu]|${GELECEK}`).test(x) || soz("bugun|yarin|aksam(?:a)?").test(x) && soz(VIDEO).test(x) && soz("(?:cikacak|gelecek|yayinlanacak|olacak) ?m[iu]|ne zaman").test(x) && soz(GELECEK).test(x) ||
    (soz(URETIYOR).test(x) || soz(VIDEO).test(x) && soz(YAPIYOR).test(x)) && soz("ne|hangi|hangisi|neyi").test(x) || soz(VIDEO).test(x) && soz("ne zaman|kacta").test(x) && soz(`${GELECEK}|(?:bugun|yarin|aksam)ki ${VIDEO}|bugunku ${VIDEO}`).test(x) || /^siradaki (?:ne|hangisi)$/.test(x)) && yalniz("siradaki|sonraki|yeni|son|bugun(?:ku)?|yarin(?:ki)?|aksam(?:a|ki)?|bu aksam|hangi gun", VIDEO, NE, "neyi|ne zaman|saat kacta|ne hakkinda|konusu|adi|var m[iu]|baska", GELECEK, URETIYOR, YAPIYOR).test(x),
  podSuresi: (x) => soz(POD).test(x) && soz(KAC_SAAT).test(x) && soz(ACIK).test(x) && yalniz(POD, KAC_SAAT, ACIK, DONEM, "toplam(?:da)?|suredir").test(x),
  saat: (x) => soz("saat kac|(?:bugun )?gunlerden ne|ayin kac[iu]|(?:bugun|hangi) (?:hangi gun|gundeyiz)|ne gunu|tarih ne|bugunun tarihi(?: ne)?").test(x) && yalniz("saat kac|oldu|bugun|gunlerden ne|ayin kac[iu]|hangi gun(?:deyiz)?|ne gunu|tarih ne|bugunun tarihi|ne|su anda").test(x),
};

const sureYaz = (dk) => (dk < 1 ? "bir dakikadan az" : dk < 60 ? `${Math.round(dk)} dakika` : `${Math.floor(dk / 60)} saat${Math.round(dk % 60) ? ` ${Math.round(dk % 60)} dakika` : ""}`);
const uzunluk = (sn) => (sn < 60 ? `${sn} saniye` : `${Math.floor(sn / 60)} dakika${sn % 60 ? ` ${sn % 60} saniye` : ""}`);
const biten = (gecmis) => gecmis.filter((k) => k.durum !== "hata");

function kunyeCumlesi(gecmis) {
  const k = biten(gecmis)[0];
  if (!k) return ["Daha biten video yok."];
  const tarz = k.tarz && String(TARZLAR[k.tarz]?.ad || k.tarz).replace(/[^\p{L}\d\s]/gu, "").trim();
  return [
    `Son video ${ad(k.baslik)}: ${[k.sure && uzunluk(Number(k.sure)), k.tur === "video" ? "yatay" : "dikey", k.res, tarz && `tarzı ${tarz}`].filter(Boolean).join(", ")}.`,
    `${tarih(k.ts)} bitti, ${HAL[k.durum] || "durumu kayıtta yok"}.`, k.dk > 0 && `Yapımı ${sureYaz(k.dk)} sürdü, ${para(k.usd)} tuttu.`,
  ];
}

/** Kanalın son 50 videosundan herkese açık olanlar, en yeni başta; YouTube yanıt vermezse null. */
async function yayindakiler(o) {
  const token = await o.a.ytAccessToken(o.env).catch(() => ""), kanal = token && (await kanalOku(o, token).catch(() => null));
  const l = kanal && (await sonVideolar(token, kanal.liste, 50).catch(() => null));
  return l && { kanal, l: l.filter((v) => v.status?.privacyStatus === "public").map((v) => ({ ad: v.snippet?.title, id: v.id, ts: Date.parse(v.snippet?.publishedAt) || 0, izlenme: Number(v.statistics?.viewCount) || 0, begeni: Number(v.statistics?.likeCount) || 0, yorum: Number(v.statistics?.commentCount) || 0 })) };
}
const sayilari = (v) => `${say(v.izlenme)} izlenme, ${say(v.begeni)} beğeni, ${say(v.yorum)} yorum`;

async function izlenenCumlesi(o, metin, simdi) {
  const y = await yayindakiler(o), x = sade(metin), sayi = x.match(new RegExp(`son (${KAC_TANE}) video`))?.[1], kac = sayi && Math.min(20, ADET[sayi] || Number(sayi));
  if (!y) return [SUSTU];
  if (!kac && !soz(DONEM).test(x)) return y.l.length ? [`Yayındaki son video ${ad(y.l[0].ad)}: ${sayilari(y.l[0])}.`] : ["Son videoların arasında herkese açık olan yok, bu yüzden izlenme sayısı da yok."];
  const d = donem(metin, simdi), l = kac ? y.l.slice(0, kac) : y.l.filter((v) => icinde(d)(gun(v.ts))), giren = kac ? "Yayındaki son" : `${d.ad} yayına giren`;
  if (!l.length) return [kac ? "Kanalda herkese açık video yok." : `${d.ad} herkese açılan video yok.`, y.l.length > 0 && `Yayındaki son video ${ad(y.l[0].ad)} (${tarih(y.l[0].ts)}): ${sayilari(y.l[0])}.`];
  return l.length === 1 ? [`${giren} video ${ad(l[0].ad)}: ${sayilari(l[0])}.`]
    : [`${giren} ${l.length} video toplam ${say(l.reduce((t, v) => t + v.izlenme, 0))} kez izlendi:`, ...l.slice(0, 5).map((v) => `${ad(v.ad)} ${say(v.izlenme)} izlenme, ${say(v.begeni)} beğeni${v === l.slice(0, 5).at(-1) ? "." : ";"}`), l.length > 5 && `Öteki ${l.length - 5} video da bu toplamın içinde.`];
}

async function enlerCumlesi(o, metin, simdi) {
  const x = sade(metin), az = soz("en (?:az|kotu|ucuz|ucuza)").test(x), d = /hafta|(?:^| )(?:bu|gecen) ay|bugun|dun|(?:7|30) gun|bir ay/.test(x) ? donem(x.replace(/haftanin/, "hafta").replace(/ayin/, "ay"), simdi) : null, arasi = d ? `${d.ad} yayına giren` : "Son";
  const sirala = (l, f) => [...l].sort((a, b) => (az ? f(a) - f(b) : f(b) - f(a)));
  if (soz(PAHA).test(x)) {
    const sureli = /uzun suren/.test(x), l = biten((await gecmisOku(o)) || []).filter((k) => k.usd > 0 && k.dk > 0 && (!d || icinde(d)(gun(k.ts)))), k = sirala(l, (v) => (sureli ? v.dk : v.usd))[0];
    return [k ? `Kaydımdaki ${l.length} videonun ${sureli ? "yapımı en uzun süreni" : az ? "en ucuzu" : "en pahalısı"} ${ad(k.baslik)}: ${para(k.usd)} tuttu, yapımı ${sureYaz(k.dk)} sürdü (${tarih(k.ts)}).` : "Tutarı kayıtlı video yok."];
  }
  const y = await yayindakiler(o);
  if (!y) return [SUSTU];
  const neye = /begen/.test(x) ? "begeni" : /yorum/.test(x) ? "yorum" : "izlenme", sozu = { begeni: "beğenilen", yorum: "yorum alan", izlenme: "izlenen" }[neye];
  const hepsi = y.l.filter((v) => !d || icinde(d)(gun(v.ts))), eski = hepsi.filter((v) => simdi - v.ts > GUN_MS), l = az && eski.length ? eski : hepsi, v = sirala(l, (k) => k[neye])[0]; // yeni çıkan video daha izlenmemiştir, en kötü o sanılmasın
  if (!v) return [d ? `${d.ad} herkese açılan video yok.` : "Kanalda herkese açık video yok."];
  return [l.length === 1 ? `${d ? `${d.ad} yayına giren` : "Yayında"} tek video var, ${ad(v.ad)}: ${sayilari(v)}.` : `${arasi} ${l.length} videonun içinde en ${az ? "az" : "çok"} ${sozu} ${ad(v.ad)}: ${sayilari(v)} (${tarih(v.ts)}).`, l.length < hepsi.length && "Son bir günde çıkanları saymadım, daha yeniler.", izlemeAdresi(v.id)];
}

async function toplamCumlesi(o) {
  const [gecmis, y] = await Promise.all([gecmisOku(o), yayindakiler(o)]), l = biten(gecmis || []), sayi = (h) => l.filter((k) => k.durum === h).length;
  const gerisi = ["onay", "gizli", "yuklenemedi", "silindi"].map((h) => [sayi(h), HAL[h]]).filter(([n]) => n).map(([n, soz_]) => `${n} tanesi ${soz_}`).join(", ");
  return [y && `Kanalında herkese açık ${say(y.kanal.video)} video var.`, l.length ? `Üretim kaydımda ${tarih(l.at(-1).ts)} tarihinden beri ${l.length} biten video var${gerisi ? `, ${gerisi}` : ""}.` : "Üretim kaydımda biten video yok.", !y && SUSTU];
}

/** deneme: sıradaki denemenin cümleleri (gun_sorusu.js). */
async function siradakiCumlesi(o, hesap, simdi, deneme) {
  const [plan, gecmis, ayar, denemesi] = await Promise.all([oku(o, "yayin_plani"), gecmisOku(o), otopilotAyari(o), deneme()]), ileri = (Array.isArray(plan) ? plan : []).filter((p) => p.ts > simdi).sort((a, b) => a.ts - b.ts)[0];
  const s = hesap.sirada || [], adi = ileri && (gecmis || []).find((k) => k.videoId === ileri.videoId)?.baslik;
  const l = [
    hesap.uretilen && `Şu an ${ad(hesap.uretilen.ad)} üretiliyor, %${hesap.uretilen.yuzde} bitti.`,
    hesap.yazilan && `${ad(hesap.yazilan)} senaryosu yazılıyor.`,
    s.length > 0 && `Kuyrukta ${s.length} video var, ilk sıradaki ${ad(s[0])}.${hesap.acik && !hesap.acik.length && !(ayar.acik && !ayar.deneme) ? " Pod kapalı, kuyruk sen podu açınca başlar." : ""}`,
    ileri && `${adi ? ad(adi) : "Zamanlanmış video"} ${tarih(ileri.ts)} saatinde herkese açılacak.`,
  ].filter(Boolean);
  return [...(l.length ? l : ["Sırada bekleyen video yok."]), /^Sıradaki deneme|^Bugünün deneme/.test(denemesi[0]) && denemesi[0]];
}

/** O gün herkese açılacaklar: takvimdekiler, kuyrukta saati yazılanlar; yanında otopilotun ve denemelerin saatleri. */
async function cikacakCumlesi(o, metin, hesap, simdi) {
  const yarin = /yarin/.test(sade(metin)), g = gun(simdi + (yarin ? GUN_MS : 0)), gunu = yarin ? "Yarın" : "Bugün", su = ist(simdi).toISOString().slice(11, 16), saat = (ts) => tarih(ts).slice(-5);
  const [plan, gecmis, ayar] = await Promise.all([oku(o, "yayin_plani"), gecmisOku(o), otopilotAyari(o)]), gunNo = String(ist(simdi + (yarin ? GUN_MS : 0)).getUTCDay() || 7);
  const l = [...(Array.isArray(plan) ? plan : []).map((p) => ({ ts: p.ts, ad: (gecmis || []).find((k) => k.videoId === p.videoId)?.baslik })), ...(hesap.planli || [])].filter((v) => v.ts > simdi && gun(v.ts) === g).sort((a, b) => a.ts - b.ts);
  const acik = ayar.deneme || (ayar.acik && ayar.mod !== "araliksiz" && (!ayar.gunler || ayar.gunler.includes(gunNo))), saatler = acik ? [...new Set([...(ayar.saatler || []), ...((!yarin && ayar.ek) || [])])].sort().filter((s) => yarin || s > su) : [];
  const saatsiz = (hesap.sirada?.length || 0) - (hesap.planli?.length || 0);
  return [
    l.length ? `${gunu} ${l.length} video herkese açılacak: ${l.map((v) => `${v.ad ? ad(v.ad) : "adı kayıtta olmayan video"} saat ${saat(v.ts)}`).join(", ")}.` : `${gunu} için saati yazılmış video yok.`,
    saatler.length > 0 && `${ayar.deneme ? "Ekibin deneme videoları" : "Otopilotun"} ${gunu.toLowerCase()} ${saatler.join(", ")} için kurulu, her saatte bir video üretilir.`,
    ayar.acik && !ayar.deneme && ayar.mod === "araliksiz" && "Otopilot aralıksız üretiyor, biten video yayın ayarına göre çıkar.",
    saatsiz > 0 && `Kuyrukta saati yazılmamış ${saatsiz} video var.`,
  ];
}

async function podSuresi(o, metin, hesap, simdi) {
  const x = sade(metin), acikMi = hesap.acik?.length > 0;
  if (/kac (?:saat|dakika|dk)(?:tir|dir)|ne kadardir|acilali|suredir/.test(x)) return [!hesap.acik ? "RunPod şu an yanıt vermiyor, pod açık mı göremiyorum." : !acikMi ? "Pod şu an kapalı." : hesap.acikSn >= 60 ? `Pod ${sureYaz(hesap.acikSn / 60).replace(/saat$/, "saattir").replace(/dakika$/, "dakikadır")} açık.` : "Pod daha yeni açıldı."];
  const d = donem(metin, simdi), kayit = await oku(o, "pod_harcama"), usd = Object.entries(kayit?.gunler || {}).reduce((t, [g, n]) => t + (icinde(d)(g) ? Number(n) || 0 : 0), 0);
  if (d.bas < gun(simdi - 32 * GUN_MS)) return ["Pod süresini 32 gün geriye kadar tutuyorum, o dönemin tamamı kayıtta yok."];
  return [usd > 0.005 ? `${d.ad} pod yaklaşık ${sureYaz((usd / KART_SAAT) * 60)} açık kaldı, ${para(usd)} tuttu.` : `${d.ad} pod hiç açılmadı.`, acikMi && d.son === gun(simdi) && "Şu an da açık."];
}

/** Sorunun yanıtı olan cümleler. hesap: asistan.js hesapVerisi'nin verdikleri. */
const gundelik = (v, simdi) => v.izlenme / Math.max(1, (simdi - v.ts) / GUN_MS);
/** Yaşları başka olan videolar günde aldıkları izlenmeyle karşılaştırılır: eski video yalnız eski diye önde görünmesin. */
async function kiyasCumlesi(o, metin, simdi) {
  const y = await yayindakiler(o), sayi = sade(metin).match(new RegExp(`(?:^| )(${KAC_TANE}) video`))?.[1];
  if (!y) return [SUSTU];
  const l = y.l.slice(0, Math.min(5, Math.max(2, ADET[sayi] || Number(sayi) || 2)));
  if (l.length < 2) return ["Karşılaştırmak için yayında en az iki video olmalı."];
  const [ilk, ikinci] = [...l].sort((a, b) => gundelik(b, simdi) - gundelik(a, simdi)), yeni = l.some((v) => simdi - v.ts < 2 * GUN_MS);
  return [...l.map((v) => `${ad(v.ad)} (${tarih(v.ts)}): ${sayilari(v)}${v === l.at(-1) ? "." : ";"}`),
    Math.round(gundelik(ilk, simdi)) === Math.round(gundelik(ikinci, simdi)) ? "Günde aldıkları izlenme aşağı yukarı aynı." : `Günde ${say(Math.round(gundelik(ilk, simdi)))} izlenmeyle ${ad(ilk.ad)} önde.`, yeni && "İki günden yeni olan var, sayılar daha oturmadı."];
}
/** Öbürlerinin ortancasının en az bir buçuk katını izleten en yeni video. */
async function tutanCumlesi(o, simdi) {
  const y = await yayindakiler(o);
  if (!y) return [SUSTU];
  const k = y.l.map((v) => [v, tipikIzlenme(y.l, v.id, simdi)]), [v, tipik] = k.find(([x, t]) => t && x.izlenme >= 1.5 * t) || [];
  if (v) return [`En son tutan video ${ad(v.ad)} (${tarih(v.ts)}): ${sayilari(v)}. Öbür videoların çoğu ${say(tipik)} dolayında kalıyor.`];
  return [k.some(([, t]) => t) ? "Son videoların içinde öbürlerinden belirgin çok izlenen yok." : "Tuttu diyebilmek için karşılaştıracak yeterince video yok.", "En çok izleneni görmek için: /istatistik"];
}
export async function videoCevabi(o, tur, metin, hesap, simdi, deneme) {
  if (tur === "kunye") return kunyeCumlesi((await gecmisOku(o)) || []);
  if (tur === "siradaki") return siradakiCumlesi(o, hesap, simdi, deneme);
  if (tur === "cikacak") return cikacakCumlesi(o, metin, hesap, simdi);
  if (tur === "kiyas") return kiyasCumlesi(o, metin, simdi);
  if (tur === "tutan") return tutanCumlesi(o, simdi);
  if (tur === "podSuresi") return podSuresi(o, metin, hesap, simdi);
  if (tur === "saat") return [`${/saat/.test(sade(metin)) ? `Saat ${tamZaman(simdi).slice(-5)}, bugün` : "Bugün"} ${tamZaman(simdi).slice(0, -6)}.`];
  return tur === "toplam" ? toplamCumlesi(o) : tur === "enler" ? enlerCumlesi(o, metin, simdi) : izlenenCumlesi(o, metin, simdi);
}
