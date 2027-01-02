/**
 * Mert'in sohbet için kalıcı dilekleri: "bana abi deme", "emoji kullanma", "cevapları kısa tut". Yapay zekâ bunları sohbet geçmişi kayınca unutuyordu.
 * Bir kez söylenen dilek kayıtta durur: emojiyi ve hitabı kod düzeltir, yanıtın boyu yapay zekâya her mesajda yeniden söylenir. Mert ekrandan siler.
 */
import { ESI } from "./konu_oner.js";
import { dersOku, dersYaz } from "./ogren.js";
import { sade } from "./soru_kalibi.js";

// Dilekler öğrenilen derslerin kaydında durur (dilek): { demez: ["abi"], hitap: "patron", emoji: false, boy: "kisa" | "uzun", konu: ["hayvan"] (botun kendi seçtiği konuda olmayacaklar) }
// Yazılışı → kökü aynı olan söylenişleri. Listede olmayan söz hitap sanılmaz: "bana yalan deme", "bana öyle deme" başka şeydir.
const HITAP = { abi: "abi|abicim|abim", abla: "abla|ablacım", kanka: "kanka|kankam|knk", hocam: "hocam|hoca", patron: "patron|patronum", reis: "reis|reisim", kral: "kral|kralım", "başkan": "başkan|başkanım", "Mert Bey": "mert bey", Mert: "mert", "beyefendi": "beyefendi", usta: "usta|ustam", "koçum": "koçum|koç", dostum: "dostum|dost", "kardeşim": "kardeşim|kardeş|kardo", efendim: "efendim|efendi", "şefim": "şefim|şef", "müdürüm": "müdürüm|müdür", "canım": "canım", "komutanım": "komutanım|komutan" };
const ADLAR = Object.entries(HITAP).flatMap(([ad, l]) => l.split("|").map((x) => [sade(x), ad, x])), AD = ADLAR.map(([x]) => x).sort((a, b) => b.length - a.length).join("|");
const KALICI = "artik|bundan (?:sonra|boyle)|bi daha|bir daha|hep|her zaman|hic", SUS = `${KALICI}|lutfen|ya|yaa|la|lan|sakin|sen|bak|tamam mi|olur mu|falan|filan|kanka|abi`;
const ARADA = new RegExp(`(?:^| )(?:${KALICI}|lutfen)(?= |$)`, "gu"), desen = new Map();
const tam = (x, kalip) => (desen.get(kalip) || desen.set(kalip, new RegExp(`^(?:(?:${SUS}) )*?(?:${kalip})(?: (?:${SUS}))*$`, "u")).get(kalip)).exec(x);
const YAZI = "(?:ceva[pb]|yanit|mesaj|yazi)(?:lar)?(?:i|in|im|ini|lari|larini|larin|da|ta|larda|larinda)?", YAZARKEN = `${YAZI}|sohbette|yazarken|konusurken|bana|benimle`;

const LISTE = "(?:benim )?(?:dileklerim|tercihlerim)(?:i)?(?: (?:goster|yaz|say|soyle|neler|neydi|ac|listele))?|(?:benim )?(?:neleri|neyi|nelerden|ne) (?:sevmedigimi|istemedigimi|hoslanmadigimi) (?:biliyor? ?mu ?sun|hatirliyor? ?mu ?sun|soyle|yaz)";

/** Sözdeki dilek: { ne, deger, kalici } ya da null. ne "liste": Mert dileklerini soruyor. kalici: tek bir yazıyı değil bundan sonrasını anlattığı kesin. */
export function dilekOku(metin) {
  const soz = sade(metin), x = soz.replace(ARADA, " ").replace(/\s+/g, " ").trim(); // "bana bi daha kanka deme"
  if (!x || soz.length > 70 || !/de(?:me|sene|yebil)?(?= |$)|diye|emoji|kisa|uzun|uzat|normal|eskisi|detay|samimi|sicak|icten|arkadas|resmi|ciddi|robot|dilek|tercih|(?:sevme|isteme|hoslanma)dig/.test(x)) return null;
  if (tam(x, LISTE)) return { ne: "liste", kalici: true };
  const hitapYok = tam(x, `bana (${AD})(?: diye)? (?:deme(?:yin|sene)?|hitap etme|seslenme|yazma|demeyi birak|demeni istemiyorum)`) || tam(x, `(${AD}) deme bana`);
  if (hitapYok) return { ne: "demez", deger: ADLAR.find(([y]) => y === hitapYok[1])[1], kalici: true };
  const hitap = tam(x, `bana (?:sadece |yalniz |yalnizca )?(${AD})(?: diye)? (?:de|diyebilirsin|desene|hitap et|seslen|diyeceksin)`);
  if (hitap) return { ne: "hitap", deger: ADLAR.find(([y]) => y === hitap[1])[1], kalici: true };
  const EMOJI = "emoji(?:ler|leri|yi)?|gulucuk|ifade(?:ler|leri)? emoji", KOYMA = "kullanma|koyma|atma|yazma|ekleme|gonderme|yapma|istemiyorum|olmasin|kaldir|birak|kullanmani istemiyorum";
  if (tam(x, `(?:(?:${YAZARKEN}) )?(?:${EMOJI}) (?:${KOYMA})`) || tam(x, `(?:(?:${YAZARKEN}) )?emojisiz (?:yaz|konus|cevap ver|olsun)`)) return { ne: "emoji", deger: false, kalici: true };
  if (tam(x, `(?:(?:${YAZARKEN}) )?(?:${EMOJI}) (?:kullan|koy|kullanabilirsin|koyabilirsin|geri (?:koy|getir)|serbest|olsun)`) || tam(x, "emojili (?:yaz|konus)")) return { ne: "emoji", deger: true, kalici: true };
  const SADE = "(?:ceva[pb]|yanit|mesaj)(?:lar)?(?:in|lari|larin)?", kalici = new RegExp(`(?:^| )(?:${KALICI}|${YAZI})(?= |$)`, "u").test(soz), DE = "yaz|konus|(?:cevap|yanit) ver|cevapla|yanitla|tut";
  if (tam(x, `(?:(?:${YAZARKEN}) )?(?:daha |cok |biraz daha |biraz )?(?:kisa kisa|kisa ve oz|kisaca|kisa)(?: (?:${YAZARKEN}))? (?:${DE})`) || tam(x, `(?:${YAZI}) (?:daha |cok )?kisa olsun`) || tam(x, `(?:${SADE}) (?:cok |fazla |asiri |hep )?(?:uzun|uzun oluyo?r?)`) || tam(x, `(?:${SADE} |bana )?(?:cok |fazla |asiri |hep )?(?:uzun (?:uzun )?(?:yaziyo|anlatiyo|konusuyo)r?s?[iu]?n|uzatiyo?r?s?[iu]?n)`) || tam(x, `(?:daha |cok |biraz daha |biraz )?(?:kisa kisa|kisa) (?:${DE}) bana`) || tam(x, `(?:(?:${YAZARKEN}) )?(?:bu kadar |boyle |o kadar |cok )?(?:uzun uzun|uzun|uzatarak) (?:yazma|konusma|anlatma|(?:cevap|yanit) verme)`) || tam(x, `(?:${YAZI}|lafi|sozu) (?:bu kadar |cok )?uzatma`))
    return { ne: "boy", deger: "kisa", kalici };
  if (tam(x, `(?:(?:${YAZARKEN}) )?(?:daha |cok |biraz daha )?(?:uzun uzun|uzun|detayli|ayrintili)(?: (?:${YAZARKEN}))? (?:${DE}|anlat|olsun)`)) return new RegExp(`(?:^| )(?:${KALICI})(?= |$)`, "u").test(soz) ? { ne: "boy", deger: "uzun", kalici } : null; // "detaylı anlat" az önceki yanıtın devamını ister
  const ton = tam(x, `(?:(?:${YAZARKEN}) )?(?:daha |cok |biraz daha |biraz )?(samimi|sicak|icten|arkadas gibi|arkadasca|resmi|ciddi)(?: bir dille| bi dille)? (?:${DE})`), tersi = tam(x, `(?:(?:${YAZARKEN}) )?(?:bu kadar |boyle |cok )?(samimi|resmi|ciddi|robot gibi) (?:yazma|konusma)`);
  if (ton || tersi) return { ne: "ton", deger: /resmi|ciddi/.test((ton || tersi)[1]) === Boolean(ton) && tersi?.[1] !== "robot gibi" ? "ciddi" : "samimi", kalici };
  return tam(x, `(?:(?:${YAZARKEN}) )?(?:normal|eskisi gibi|eski gibi) (?:${DE})`) && { ne: "boy", deger: "", kalici: true };
}

// "Hayvan videosu yapma", "videolarda kavga olmasın": botun kendi seçtiği konular bunlardan uzak durur, Mert'in yazdığı konuya karışmaz.
const YAPMA = "yapma(?:yin|yalim|sana)?|uretme|cekme|secme|yazma|onerme|istemiyorum|olmasin|gecmesin|gosterme|kullanma|koyma|yer almasin|gormek istemiyorum|sevmiyorum", KONULU = "videosu|videolari|konusu|konulari|icerigi|icerikleri|hikayesi|hikayeleri|konulu (?:video|hikaye)(?:lar)?|temali (?:video|hikaye)(?:lar)?";
// Konu değil ayar, kusur ya da üretimin kendisi: "deneme videosu yapma", "videolarda bozuk el olmasın", "korku videosu yapma" (tarzdır, sözü geçmez).
const KONU_DEGIL = /(?:^| )(?:bu|su|o|son|yeni|ilk|bugun|yarin|aksam|sabah|gece|bir|bi|baska|daha|kisa|uzun|yatay|dikey|ayni|oyle|boyle|hangi|hicbir|youtube|shorts?|tiktok|insta\S*|deneme|test|reklam|tanitim|ornek|muzi\S*|ses\S*|altyazi\S*|konusma\S*|konusan|yazi\S*|anlat\S*|logo\S*|imza\S*|emoji\S*|hata\S*|kusur\S*|boz\S*|sorun\S*|kopuk\S*|titre\S*|kayma\S*|sacma\S*|kotu\S*|mantiksiz\S*|el|eller|kol|kollar|parmak\S*|yuz|yuzler|bacak\S*|ayak\S*|goz|gozler|baslik\S*|kapak\S*|etiket\S*|filigran\S*|efekt\S*|gecis\S*|kork\S*|geril\S*|kom[ie]\S*|duygu\S*|belgesel|kalite\S*|net\S*|video\S*|\d+)(?= |$)/;
const HARF = "a-zA-ZÀ-ɏ", EK = `(?:(?:l[ae]r|[ıiuü]m[ıiuü]z|[ıiuü]m|n?[ıiuü]n|s?[ıiuü]|[yn]?[ıiuüae]|[dt][ae]n?|l[ıiuü][kğ]?|s[ıiuü]z|y?l[ae]|[cç][ıiuü])){0,4}(?![${HARF}])`;
const HAYVAN = "kedi|köpe[kğ]|eni[kğ]|ine[kğ]|dana|buzağı|boğa|öküz|manda|at(?!l)|tay|kısra[kğ]|eşe[kğ]|katır|deve|koyun|kuzu|koç|keçi|oğla[kğ]|tavu[kğ]|horoz|civciv|hindi(?!stan)|kaz(?![aı])|örde[kğ]|kuğu|güvercin|serçe|karga|kuzgun|saksağan|leyle[kğ]|martı|papağan|baykuş|kartal|şahin|atmaca|flamingo|pelikan|penguen|tavus|balı[kğ](?![cç])|somon|yunus|balina|orka|ahtapot|denizatı|yengeç|ıstakoz|karides|kaplumbağa|fok|mors|samur|kunduz|aslan|kaplan|leopar|çita|puma|jaguar|panter|vaşa[kğ]|kurt|tilki|çakal|sırtlan|ayı|panda|koala|kanguru|maymun|babun|goril|şempanze|orangutan|fil|gergedan|zürafa|zebra|geyi[kğ]|ceylan|karaca|antilop|bizon|domuz|tavşan|sinca[pb]|fare|hamster|kirpi|köstebe[kğ]|rakun|porsu[kğ]|gelinci[kğ]|yarasa|yılan|timsah|kertenkele|bukalemun|kurbağa|semender|salyangoz|arı|böce[kğ]|karınca|kelebe[kğ]|tırtıl|örümce[kğ]|çekirge|sine[kğ]|solucan|lama|alpaka|kuş|yavru|dinozor|hayvan";
const ESANLAM = [[/^hayvan/, HAYVAN], [/^kavga/, "dövüş|yumru[kğ]|tokat"], [/^dovus/, "kavga|yumru[kğ]|tokat"], [/^silah/, "tüfe[kğ]|tabanca|mermi|kurşun"], [/^araba/, "otomobil"]], IKIZ = { i: "[ıi]", u: "[uü]", o: "[oö]", s: "[sş]", c: "[cç]", g: "[gğ]" };
const arayan = new Map(); // desen bir kez kurulur: konu önerirken yüzlerce cümle sınanır
function arayici(soz) {
  const s = sade(soz), yazilan = String(soz).toLocaleLowerCase("tr"), kok = (/[ışğüöç]/.test(yazilan) ? yazilan : yazilan.replace(/[iuoscg]/g, (h) => IKIZ[h])).replace(/k$/, "[kğ]").replace(/p$/, "[pb]").replace(/(?:t|d)$/, "[td]");
  const diger = ESANLAM.find(([r]) => r.test(s))?.[1], es = !diger && ESI.find(([r]) => r.test(s) || r.test(yazilan))?.[1];
  return [new RegExp(`(?<![${HARF}])(?:${kok}${diger ? `|${diger}` : ""})${EK}`, "u"), es].filter(Boolean);
}
/** Konu cümlesi bu sözü anıyor mu: kendisi ekleriyle, eş anlamlısı ya da türü ("hayvan" → "kedi"). Mert "kopek" yazsa da konu "köpek" diye aranır. */
export const konuAnar = (konu, soz) => (arayan.get(soz) || arayan.set(soz, arayici(soz)).get(soz)).some((r) => r.test(String(konu).toLocaleLowerCase("tr")));
/** Sözdeki konu dileği: { ne: "konu", deger, kalksin } ya da null. */
export function konuDilegi(metin, eski = []) {
  const soz = sade(metin), x = soz.replace(ARADA, " ").replace(/\s+/g, " ").trim();
  if (soz.length > 70 || !/video|konu|hikaye|icerik/.test(x)) return null;
  const AD = "((?:[a-z]{2,} )?[a-z]{3,})", kelime = (k) => k.split(" ").map((y) => String(metin).toLocaleLowerCase("tr").split(/[^\p{L}\d]+/u).find((z) => sade(z) === y) || y).join(" ");
  const [, k] = tam(x, `${AD} (?:${KONULU}) (?:${YAPMA})`) || tam(x, `(?:videolar(?:da|im(?:iz)?da|in icinde)|hikayeler(?:de|in icinde)|konular(?:da|in icinde)) ${AD} (?:${YAPMA})`) || tam(x, `${AD}l[iu] (?:video|videolar|konu|konular|hikaye|hikayeler) (?:${YAPMA})`) || [];
  if (k) return KONU_DEGIL.test(k) || (!new RegExp(`(?:^| )${k}(?: |$)`).test(x) && !konuAnar(k, "hayvan") && !ESI.some(([r]) => r.test(k))) ? null : { ne: "konu", deger: kelime(k), kalici: true };
  const [, geri] = tam(x, `${AD} (?:${KONULU}) (?:yapabilirsin|uretebilirsin|serbest|olabilir|olsun|yine yap|tekrar yap|yap|uret)`) || [];
  const silinen = geri && eski.find((y) => sade(y) === geri);
  return silinen ? { ne: "konu", deger: silinen, kalksin: true, kalici: true } : null;
}
/** Botun kendi seçeceği konuyu sınayan işlev; dilek yoksa null. */
export async function istenmezKonu(env) {
  const l = (!env.YETKI && (await env.CHAT_MEMORY?.get("asistan_ders", "json").catch(() => null))?.dilek?.konu) || [];
  return l.length ? (konu) => l.some((x) => konuAnar(konu, x)) : null;
}

/** Dileği öncekilere ekler; karşıtı düşer: "bana patron de" dendiyse patron artık yasak değildir. */
export function ekle(t, { ne, deger, kalksin }) {
  const { demez = [], ...kalan } = t;
  if (ne === "konu") return { ...t, konu: [...(t.konu || []).filter((x) => sade(x) !== sade(deger)), ...(kalksin ? [] : [deger])].slice(-12) };
  if (ne === "demez") return { ...kalan, demez: [...new Set([...demez, deger])].slice(-8), ...(kalan.hitap === deger && { hitap: "" }) };
  if (ne === "boy" && !deger) delete kalan.ton; // "normal yaz" ikisini de geri alır
  return { ...kalan, demez: ne === "hitap" ? demez.filter((x) => x !== deger) : demez, [ne]: deger };
}
const SOYLE = {
  demez: (x) => `Tamam, sana "${x}" demem.`, hitap: (x) => `Tamam, sana "${x}" derim.`,
  emoji: (x) => (x ? "Tamam, sohbette emoji kullanırım." : "Tamam, sohbette emoji kullanmam. Menü düğmelerindeki simgeler durur."),
  konu: (x, kalksin) => (kalksin ? `Tamam, kendi seçtiğim konularda ${x} yine olabilir.` : `Tamam, kendi seçtiğim konularda ${x} olmaz. Konuyu sen yazarsan yine yaparım.`),
  ton: (x) => (x === "samimi" ? "Tamam, arkadaş gibi konuşurum." : "Tamam, daha ciddi yazarım."),
  boy: (x) => ({ kisa: "Tamam, bundan sonra kısa yazarım.", uzun: "Tamam, bundan sonra ayrıntılı yazarım." })[x] || "Tamam, eskisi gibi yazarım.",
};
/** Söz dilekse saklar ve yanıtını döndürür, değilse "". tekYazi: az önce bir video ya da yazı konuşuldu, "kısa yaz" onu anlatıyor olabilir. */
export async function dilekSozu(o, metin, tekYazi) {
  const okunan = o.env.YETKI ? null : dilekOku(metin), olabilir = !okunan && !o.env.YETKI && o.a.KONU_DILEGI && /v[iı]d|konu|hik[aâ]ye/iu.test(metin); // KONU_DILEGI: konu seçen kod dileği okuyor
  if (!okunan && !olabilir) return "";
  const d = await dersOku(o), x = okunan || konuDilegi(metin, d.dilek?.konu);
  if (!x || (!x.kalici && tekYazi())) return "";
  const eski = d.dilek || {}, liste = x.ne === "liste" && dilekSatirlari(eski);
  if (liste) return liste.length ? `Aklımda tuttuklarım:\n${liste.map((y) => `• ${y.ad}`).join("\n")}\nUnutmamı istediğini buradan silersin: /onarim ders` : "Henüz sohbet için bir dilek söylemedin. \"Emoji kullanma\", \"cevapları kısa tut\", \"bana abi deme\" gibi yaz, unutmam.";
  await dersYaz(o, { ...d, dilek: ekle(eski, x) });
  return `${SOYLE[x.ne](x.deger, x.kalksin)} Unutmam, istemezsen söyle yeter.`;
}

/** Yapay zekâya her mesajda verilen hatırlatma. */
export function dilekNotu(t) {
  const l = [t.demez?.length && `ona ${t.demez.map((x) => `"${x}"`).join(", ")} deme`, t.hitap && `ona "${t.hitap}" de`, t.emoji === false && "emoji kullanma", t.boy === "kisa" && "en çok 2 kısa cümle yaz", t.boy === "uzun" && "ayrıntılı anlat, 8 cümleye kadar yazabilirsin", t.ton === "samimi" && "arkadaş gibi, sıcak ve günlük konuş", t.ton === "ciddi" && "ciddi ve saygılı yaz, şaka yapma"].filter(Boolean);
  return l.length ? `\n\nMERT'İN KALICI DİLEKLERİ: ${l.join("; ")}.` : "";
}

const SIMGE = /(?![©®™])(?:\p{Extended_Pictographic}|[\u{1F1E6}-\u{1F1FF}])(?:[\u{FE0F}\u{200D}\u{1F3FB}-\u{1F3FF}]|\p{Extended_Pictographic})* ?|\u{FE0F}?\u{20E3}/gu, TIRNAK = `[“"][^”"\\n]*[”"]`;
// Bu sözler yalnız seslenmedir; "kral", "usta" gibi ötekiler hikâyede kişi de olur, yalnız virgülle ayrıldıysa seslenmedir.
const SESLENME = /^(?:abi|abicim|kankam?|knk|hocam|reisim|kralım|koçum|canım|patronum)$/u;
// "Abi kardeşine sarılıyor": virgülsüz başlayan cümle üçüncü kişinin işini anlatıyor, bottan ya da Mert'ten söz etmiyorsa "abi" hikâyenin kişisidir.
const KISININ_ISI = /(?:[ıiuü]yor|[aeıiuü]r|[dt][ıiuü]|m[ıiuü]ş)(?:l[ae]r)?\s*$/iu, BOTTAN = /(?<![a-zA-ZÀ-ɏ])(?:ben|sen|biz|siz|bana|sana|pod|video|kuyru|bakiye|para|dolar|üret|deneme|kanal|youtube|telegram|otopilot|abone|izlen|yükle|yay[ıi]n|saat|dakika|bugün|yar[ıi]n|dün|şu an|hepsi|iş|her şey|var|yok|ayar|müzik|ses|altyaz[ıi]|kapa[kğ]|düğme|ekran|hata|sorun|birazdan|şimdi|hemen|az önce|henüz|hazır|tamam|çalış|başlıyor|bitiyor|oluyor|olur)/iu;
const hikayeCumlesi = (kalan) => KISININ_ISI.test(kalan) && !BOTTAN.test(kalan);
/** Yanıta dilekleri uygular. Tırnak içindeki sözler (video adı, Mert'in kendi yazdığı) değişmez. */
export function dilekle(yazi, t) {
  let y = String(yazi);
  if (t.emoji === false) y = y.replace(SIMGE, "").replace(/[ \t]+$/gm, "").replace(/^ +/gm, "");
  for (const ad of t.demez || []) {
    const son = "(?![a-zA-ZÀ-ɏ])", hepsi = HITAP[ad].split("|"), k = `(?:${hepsi.join("|")})${son}`, yalin = `(?:${hepsi.filter((x) => SESLENME.test(x)).join("|") || "(?!)"})${son}`;
    y = y.replace(new RegExp(`${TIRNAK}|(^|[.!?…] |\\n)(?:${k}, *|${yalin} +)(\\p{L})`, "giu"), (b, once, harf, yer, hepsi_) => (harf === undefined || (!b.includes(",") && hikayeCumlesi(hepsi_.slice(yer + b.length - 1).split(/[.!?…\n]/)[0])) ? b : `${once}${harf.toLocaleUpperCase("tr")}`));
    y = y.replace(new RegExp(`${TIRNAK}|(?:, ?${k}|(?<!(?:^|[^a-zA-ZÀ-ɏ])(?:bir|iki|üç|büyük|küçük|iyi|genç|yaşlı)) ${yalin})(?=[.!?…,]|\\n|$)`, "giu"), (b) => (/^[“"]/.test(b) ? b : ""));
  }
  if (t.hitap && !y.toLocaleLowerCase("tr").includes(t.hitap.toLocaleLowerCase("tr"))) {
    const m = /^[^“”"\n]*?[\p{L}\d]{2}(?=[.!?](?:\s|$))/u.exec(y); // ilk cümlenin sonuna: "Kuyrukta 2 video var patron."
    if (m) y = `${m[0]} ${t.hitap}${y.slice(m[0].length)}`;
  }
  return y;
}

// Telegram düğmenin komutunda 64 bayttan uzununu kabul etmez, biri uzunsa bütün ekranı reddeder: uzun söz kısaltılmış hâliyle aranır.
const dugmeSozu = (x) => sade(x).replace(/ /g, "_").slice(0, 40);
/** Ekranda görünen satırlar: [{ ad, no }]; no, "Unut" düğmesinin sözüdür. */
export const dilekSatirlari = (t) => [
  ...(t.demez || []).map((x) => ({ ad: `Sana "${x}" demem`, no: `demez:${x.replace(/ /g, "_")}` })), t.hitap && { ad: `Sana "${t.hitap}" derim`, no: "hitap" }, t.emoji === false && { ad: "Sohbette emoji kullanmam", no: "emoji" },
  ...(t.konu || []).map((x) => ({ ad: `Kendi seçtiğim konuda ${x} olmaz`, no: `konu:${dugmeSozu(x)}` })), t.boy && { ad: t.boy === "kisa" ? "Kısa yazarım" : "Ayrıntılı yazarım", no: "boy" }, t.ton && { ad: t.ton === "samimi" ? "Arkadaş gibi konuşurum" : "Ciddi yazarım", no: "ton" },
].filter(Boolean);
/** "Unut" düğmesi. Kaydın yeni hâlini döndürür. */
export async function dilekUnut(o, no) {
  const d = await dersOku(o), { demez = [], ...t } = d.dilek || {}, [ne, deger] = String(no).split(":");
  if (ne === "konu") t.konu = (t.konu || []).filter((x) => dugmeSozu(x) !== deger);
  else if (ne !== "demez") delete t[ne];
  d.dilek = { ...t, demez: ne === "demez" ? demez.filter((x) => x.replace(/ /g, "_") !== deger) : demez };
  await dersYaz(o, d);
  return d;
}
