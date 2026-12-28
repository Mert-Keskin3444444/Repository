/**
 * Konuşmalı video: hikâyeyi anlatıcı değil, ekrandaki kişiler kendi sesiyle söyler (/konusma).
 *
 * Kısa dizi uygulamalarının (NetShort, ReelShort, DramaBox) düzeni: her sahnede yüzü görünen tek kişi konuşur, her söz öncekine cevaptır,
 * hikâye suçlama ya da itirafla açılır, bölüm merakta biter. "konusma" ayarı (ayar.js) bütün türlerde geçerlidir; /konusma ekranı tür
 * seçtirip konuşmalı dizi başlatır.
 *
 * İşe yazılan alan: konusanlar = sahne başına { kim: "kahraman" | "ikinci", ses, ad } ya da null (o sözü anlatıcı okur). Sesi okuyan ve dudağı
 * söze uyduran taraf video/otonom_konusma.py; ses adları oradaki SESLER ile aynıdır (test denetler).
 */
import { TARZLAR } from "./tarz.js";

export const konusmali = (ayar) => ayar?.konusma === "acik";
// Kahramanı insan olmayan ya da sözsüz anlatılan tarzlarda konuşma açılmaz, video her zamanki gibi anlatıcıyla çıkar.
// Hamur, piksel ve kâğıt yüzde dudağı söze uyduran model tutmaz: o insan yüzünü arar.
const KONUSMAYAN_TARZ = new Set(["doga", "mini", "asmr", "fener", ...Object.keys(TARZLAR).filter((k) => TARZLAR[k].malzeme)]);
export const konusurMu = (ayar, tarz) => konusmali(ayar) && !KONUSMAYAN_TARZ.has(tarz);

// ───────── Kimin sesi ─────────
// Cinsiyet ve yaş başına ses sayısı. Aynı videoda iki kişi aynı sesle konuşmaz.
const SES_SAYISI = { kadin_genc: 2, kadin_olgun: 2, kadin_yasli: 1, erkek_genc: 2, erkek_olgun: 2, erkek_yasli: 1, cocuk_kiz: 1, cocuk_erkek: 1 };
export const SESLER = Object.entries(SES_SAYISI).flatMap(([k, n]) => Array.from({ length: n }, (_, i) => `${k}${i + 1}`));
// Önce kişinin adı aranır, zamire yalnız ad yoksa bakılır: "his mother, a woman of sixty" erkek, "a woman's locket around his neck" kadın değildir.
const KADIN_ADI = /\b(?:\w*woman|girl|(?:grand|step)?mother|(?:grand|step)?daughter|wife|widow|lady|(?:step)?sister|aunt|niece|bride|queen|princess|duchess|empress|waitress|actress|hostess|heiress|nun|nanny|maid|female|granny|grandma)\b(?!['’]s?\b)/i;
const ERKEK_ADI = /\b(?:(?!\w*woman\b|human\b|german\b|roman\b|norman\b|ottoman\b|shaman\b)\w*man|boy|(?:grand|step)?father|(?:grand|step)?son|husband|widower|(?:step)?brother|uncle|nephew|groom|king|prince|duke|emperor|waiter|monk|male|grandpa)\b(?!['’]s?\b)/i;
const [KADIN_ZAMIRI, ERKEK_ZAMIRI] = [/\b(?:she|her)\b/i, /\b(?:he|his|him)\b/i];
const kadinMi = (tarif) => {
  for (const cift of [[KADIN_ADI, ERKEK_ADI], [KADIN_ZAMIRI, ERKEK_ZAMIRI]]) {
    const [k, e] = cift.map((r) => tarif.search(r));
    if (k >= 0 || e >= 0) return k >= 0 && (e < 0 || k < e);
  }
  return false;
};
const ONLUKLAR = { twent: 20, thirt: 30, fort: 40, fift: 50, sixt: 60, sevent: 70, eight: 80, ninet: 90 };
const KUCUKLER = { five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, eleven: 11, twelve: 12 };

/** Tarifte yazan yaş; yazmıyorsa sözünden ("elderly", "young", "boy") tahmin. */
export function yasi(tarif) {
  const t = String(tarif).toLowerCase();
  const rakam = t.match(/\b(\d{1,2})[- ]years?[- ]old\b/)?.[1] || t.match(/\b(?:aged?|of|about|around|nearly|almost|over) (\d{1,2})\b(?![.,]?\d|[- ]?(?:cm|kg|m\b|cent|met))/)?.[1] || t.match(/,\s*(\d{1,2})\s*(?=,|$)/)?.[1] || t.match(/\bin (?:his|her|their) (?:early |mid |late )?(\d0)s\b/)?.[1];
  if (rakam) return Number(rakam);
  const kucuk = t.match(/\b(five|six|seven|eight|nine|ten|eleven|twelve)[- ]years?[- ]old\b/)?.[1];
  if (kucuk) return KUCUKLER[kucuk];
  if (/\bteen(?:s|age\w*)?\b|\b(?:thir|four|fif|six|seven|eigh|nine)teen[- ]year/.test(t)) return 17;
  const onluk = t.match(/\b(twent|thirt|fort|fift|sixt|sevent|eight|ninet)(?:ies\b|y(?:-\w+)?[- ]years?[- ]old\b)/)?.[1];
  if (onluk) return ONLUKLAR[onluk];
  if (/\bmiddle[- ]aged\b/.test(t)) return 48;
  if (/\byoung (?:wo)?man\b/.test(t)) return 25;
  if (/\b(?:elderly|aged|ancient|old (?:wo)?man|old lady|grand(?:mother|father|ma|pa)|granny|white-?haired|gr[ae]y-?haired|(?:white|gr[ae]y|silver) (?:hair|beard)|stooped|wrinkled)\b/.test(t)) return 68;
  if (/\b(?:boy|girl|child|kid|toddler)\b/.test(t)) return 9;
  if (/\b(?:young|youthful|student|bride|groom)\b/.test(t)) return 25;
  return 42;
}

/** Görünüş tarifine uyan ses. dolu: videodaki öteki kişinin sesi. Aynı tarif hep aynı sesi verir: dizide ses bölümden bölüme değişmez. */
export function sesSec(tarif, dolu = "") {
  const t = String(tarif);
  const kadin = kadinMi(t);
  const yas = yasi(t);
  const tur = yas < 13 ? (kadin ? "cocuk_kiz" : "cocuk_erkek") : `${kadin ? "kadin" : "erkek"}_${yas < 36 ? "genc" : yas < 60 ? "olgun" : "yasli"}`;
  // Tek sesli yaşta ikinci kişi komşu yaşın sesini alır: iki dede aynı sesle atışmaz.
  const komsu = { yasli: "olgun", olgun: "yasli", genc: "olgun" }[tur.split("_")[1]];
  const adaylar = [tur, ...(tur.startsWith("cocuk") ? [kadin ? "cocuk_erkek" : "cocuk_kiz"] : [`${tur.split("_")[0]}_${komsu}`])].flatMap((x) => SESLER.filter((s) => s.replace(/\d$/, "") === x));
  const ilk = adaylar.filter((s) => s.replace(/\d$/, "") === tur);
  let iz = 7;
  for (const c of t.toLowerCase().replace(/[^a-z]/g, "")) iz = (iz * 31 + c.charCodeAt(0)) >>> 0;
  const secilen = ilk[iz % ilk.length];
  return secilen !== dolu ? secilen : [...ilk, ...adaylar].find((s) => s !== dolu);
}

export const konusanMi = (x) => x === "kahraman" || x === "ikinci";
/** Modelin yazdığı "konusan" alanı: "kahraman", "ikinci", "anlatici"; tanınmazsa boş. */
export const konusanAdi = (x) => {
  const s = String(x ?? "").toLocaleLowerCase("tr").replace(/[^a-zçğıöşü]/g, "");
  return /^(?:kahraman|hero)/.test(s) ? "kahraman" : /^(?:ikinci|öteki|second)/.test(s) ? "ikinci" : /^(?:anlat|narrat|dışses)/.test(s) ? "anlatici" : "";
};

/** Sahnelerin işe yazılacak konuşanları; kimse konuşmuyorsa null. ikinci: { ad, tarif } ya da null. */
export function konusanlariKur(sahneler, karakter, ikinci) {
  const kahramanSesi = sesSec(karakter);
  const ikinciSesi = ikinci ? sesSec(`${ikinci.ad}, ${ikinci.tarif}`, sahneler.some((x) => x.konusan === "kahraman") ? kahramanSesi : "") : "";
  const liste = sahneler.map(({ konusan }) =>
    konusan === "ikinci" && ikinci ? { kim: "ikinci", ses: ikinciSesi, ad: `the ${ikinci.ad}` } : konusan === "kahraman" ? { kim: "kahraman", ses: kahramanSesi, ad: "" } : null
  );
  return liste.some(Boolean) ? liste : null;
}

/** Dizide daha önce konuşan kişi aynı sesle döner. sesler: { kahraman, "the old woman": ses }. Yeni kişi kahramanın sesini alamaz. */
export function sesleriSabitle(konusanlar, sesler = {}) {
  if (!konusanlar) return konusanlar;
  const kahraman = sesler.kahraman || konusanlar.find((k) => k?.kim === "kahraman")?.ses || "";
  return konusanlar.map((k) => {
    if (!k) return k;
    const bilinen = k.kim === "kahraman" ? kahraman : sesler[k.ad];
    if (bilinen) return { ...k, ses: bilinen };
    return k.ses === kahraman ? { ...k, ses: SESLER.find((s) => s !== kahraman && s.replace(/\d$/, "") === k.ses.replace(/\d$/, "")) || SESLER.find((s) => s !== kahraman && s.split("_")[0] === k.ses.split("_")[0]) } : k;
  });
}
/** Ekranda okunan senaryo: anlatıcılı videoda düz metin, konuşmalıda her söz ayrı satır. */
export const sozMetni = ({ seslendirmeler = [], konusanlar }) =>
  konusanlar ? seslendirmeler.map((x, i) => `${{ kahraman: "🔵", ikinci: "🟠" }[konusanlar[i]?.kim] || "🎙"} ${x}`).join("\n") : seslendirmeler.join(" ");
export const sesDefteri = (konusanlar, sesler = {}) =>
  (konusanlar || []).filter(Boolean).reduce((d, k) => ({ ...d, [k.kim === "kahraman" ? "kahraman" : k.ad]: k.ses }), sesler);

/**
 * Dizide anlatıcının sesi de bölümden bölüme değişmez: cinsi ve klonlanan sesi ilk bölümde ne ise öyle sürer. d: { bolum, okur }, okur ilk
 * bölümden kalan kayıttır; kaydı olmayan eski dizileri tonun asıl anlatıcısı okumuştu.
 */
export function okuruSabitle(is, d) {
  const okur = Object.fromEntries(["anlatici_cins", "anlatici_kayit"].map((k) => [k, (d.bolum > 1 ? d.okur : is)?.[k]]));
  return { is: { ...is, ...okur }, okur: Object.values(okur).some(Boolean) ? { okur } : {} };
}

// ───────── Senaryo: söz turu ─────────
// Kural listesinden çok daha iyi anlaşılıyor: her söz öncekine cevaptır ve yeni bir şeyi açığa çıkarır. İstekte yalnız biri gider.
const ORNEKLER = {
  dram: {
    konu: "Genç garson, yaşlı müşterinin parmağında annesiyle gömülen yüzüğü görür",
    kurgu: {
      kahraman: "genç garson kız ve zengin, yaşlı bir kadın", amac: "Yüzüğün kadının eline nasıl geçtiğini öğrenmek", engel: "Kadın her soruda sertleşip kapıya yöneliyor",
      final_adaylari: ["Aslında yaşlı kadın, varlığını hiç bilmediği anneannesiydi", "Aslında yüzüğü mezardan kızın babası almıştı", "Aslında kadın o yüzüğü yıllar önce kendi çizmişti"],
      final: "Aslında yaşlı kadın, varlığını hiç bilmediği anneannesiydi", ipucu: "Kızın boynundaki kolyede aynı mavi taş", yanilgi: "İzleyici kadını mezar soyguncusu sanır",
      soru: "Yüzük kadının eline nasıl geçti?", bedel: "Kadın giderse cevap da onunla gidecek", donus: "Kadın yüzüğün ikizini kendi kızına taktığını haykırır",
    },
    sahneler: [
      { olay: "Genç garson, masada oturan yaşlı kadının bileğini tutup mavi taşlı yüzüğe doğru eğilir, kadın elini çekmeye çalışır.", konusan: "kahraman", seslendirme: "Bu yüzük annemle gömüldü, sizin parmağınızda ne işi var?" },
      { olay: "Yaşlı kadın bileğini kurtarıp ayağa kalkar, elini göğsüne bastırır, devrilen fincandan masaya kahve yayılır.", konusan: "ikinci", seslendirme: "Çek elini! İkizini kızımın parmağına ben taktım, ben!" },
      { olay: "Garson geri çekilirken boynundaki mavi taşlı kolyeyi avucunda sıkar, yaşlı kadın elini ona uzatır.", konusan: "kahraman", seslendirme: "Kızınız mı? Annem ölürken bana kimsemiz yok demişti!" },
    ],
    acilis: ["Bu yüzüğü annemin parmağına ben taktım, onu kimden aldınız?", "Hesabı ödemeden önce söyleyin, annemi nereden tanıyorsunuz?"],
    baslik: "Annesiyle gömülen yüzük bu kadının parmağında",
  },
  komedi: {
    konu: "Yeni işe giren genç, çay getirmesini istediği adamın patron olduğunu bilmez",
    kurgu: {
      kahraman: "ilk iş günündeki genç adam ve yaşlı, sade giyimli bir adam", amac: "Toplantıdan önce sıcak bir çay içmek", engel: "Yaşlı adam her cevabında onu biraz daha köşeye sıkıştırıyor",
      final_adaylari: ["Aslında çay istediği adam şirketin sahibiydi", "Aslında yaşlı adam da ilk gününü yaşıyordu", "Aslında toplantı, onu denemek için kurulmuştu"],
      final: "Aslında çay istediği adam şirketin sahibiydi", ipucu: "Duvardaki büyük portrede aynı bıyık", yanilgi: "İzleyici adamı çaycı sanır",
      soru: "Yaşlı adam neden hiç kızmıyor?", bedel: "İlk gününde işinden olabilir", donus: "Genç, duvardaki portreyle adamı yan yana görür",
    },
    sahneler: [
      { olay: "Takım elbiseli genç adam, mutfak kapısındaki yaşlı adama boş çay bardağını uzatıp saatini gösterir.", konusan: "kahraman", seslendirme: "Dayı, çayım soğudu, bir koşu tazele de toplantıya yetişeyim!" },
      { olay: "Yaşlı adam bardağı yavaşça alır, gülümseyerek başını yana eğer ve demliğe uzanır.", konusan: "ikinci", seslendirme: "Hemen evladım! Yanına şeker mi koyayım, yoksa istifanı mı?" },
      { olay: "Genç adam duvardaki portreye, sonra yaşlı adama bakıp bir adım geriler ve kravatını çekiştirir.", konusan: "kahraman", seslendirme: "Durun bir dakika, o portredeki bıyık... Siz misiniz o?" },
    ],
    acilis: ["Bak dayıcım, bu şirkette yükselmek istiyorsan önce çayı öğren!", "Sen buraların eskisisin, patron dedikleri adam nasıl biri?"],
    baslik: "İlk iş gününde çayı kimden istediğini bilmiyordu",
  },
};
export function ornekDiyalog(ton) {
  const { konu, kurgu, sahneler, acilis, baslik } = ORNEKLER[ton === "eglence" ? "komedi" : "dram"];
  return `ÖRNEK (yalnız düzenini ve ritmini al; konusunu, kişilerini, cümlelerini kopyalama). Konu: "${konu}"\n${JSON.stringify({ kurgu, acilis_adaylari: [sahneler[0].seslendirme, ...acilis], anlatici: ton === "eglence" ? ton : "sinematik", sahneler, baslik })}\n\n`;
}

/** hikayeIstegi'nin konuşmalı videoda değişen parçaları. sinir: söz boyunu anlatan cümle; dizi: bölüm merakta biter; secimli: son sözü bot yazar. */
export const sozTuru = (n, sinir, { dizi, secimli }) => ({
  kisiler:
    "KONUŞMALI VİDEO: hikâyeyi dış ses anlatmaz, kişiler ekranda birbirine söyler. Konudaki kahraman ve olay aynen kalır. Karşısında onunla yüzleşen TEK kişi bulunur: konuda biri varsa odur, yoksa ondan bir şey isteyen ya da saklayan birini sen koy. İkisi de insan olsun; konunun kahramanı hayvan, robot ya da eşyaysa kimse konuşmaz, bütün konusan alanlarına \"anlatici\" yaz. Yüzleşme tek mekânda, aralarında bir adım varken geçer.\n\n",
  acilis:
    n > 1
      ? '"acilis_adaylari": ilk sahnede ekrandaki kişinin karşısındakine söyleyeceği, birbirinden farklı üç ilk söz (dizi): biri suçlama, biri itiraf, biri akla aykırı bir istek. Her birinde bu hikâyenin elle tutulur bir eşyası, yeri ya da kişisi geçer; her tartışmaya uyan genel söz olmaz ("Bunu bana nasıl yaparsın?").\n'
      : "",
  alanlar: '{"olay","konusan","seslendirme"}',
  olay:
    "- olay: o 5 saniyede ekranda görülen şey, 12-22 kelimelik tek Türkçe cümle: konuşan kişinin sözünü söylerken yaptığı TEK küçük ve sürekli iş (masaya eğilmek, zarfı uzatmak, kolundan tutmak, geri çekilmek gibi) ve karşısındakinin görünür tepkisi. " +
    (n > 1 ? "1. sahne yüzleşmenin tam ortasında açılsın ve ipucu orada görünsün. Her olay öncekinin sonucuyla başlasın, aynı hareket iki kez olmasın. " : "") +
    "Kahraman ve karşısındaki kişi; tek mekân; vakit, hava ve kıyafet değişmez; okunacak yazı, rakam veya ekran yok.\n",
  soz:
    '- konusan: o sahnede yüzü görünen ve sözü kendi ağzıyla söyleyen TEK kişi: "kahraman" ya da "ikinci" (karşısındaki). ' +
    (n > 1 ? "Söz sırası ikisi arasında gidip gelir, ikisi de en az bir kez konuşur. " : "") +
    (secimli ? 'Son sahnede kimse konuşmaz, orada "anlatici" yaz.\n' : n > 3 ? 'Kimsenin konuşamayacağı eylem sahnesinde "anlatici" yaz, en çok bir sahnede.\n' : "\n") +
    `- seslendirme: konusan kişinin o an karşısındakine söylediği söz, harfi harfine; bir ya da iki kısa cümle. ${sinir} ` +
    "Ağızdan çıktığı gibi günlük Türkçe: içten, kesik, gerekirse devrik; resmî, şiirli ya da çeviri kokan söz yok. Anlatım cümlesi (\"Elif mektubu açtı\"), \"dedi\", tırnak, konuşanın adı ve parantez içi not yazma. " +
    "Her söz öncekine CEVAPTIR ve yeni bir şeyi açığa çıkarır: bir sır, bir bedel, bir tehdit ya da bir itiraf. İkisinin de bildiği şeyi birbirine anlatmazlar (YANLIŞ: \"Biliyorsun, ben senin on yıllık karınım.\" DOĞRU: \"On yıl aynı sofraya oturduk, bir kez bile söylemedin!\"). Duygunun adı söylenmez, duyguyu ele veren somut şey söylenir (\"Çok üzgünüm\" yerine \"Odasını hâlâ toplayamadım.\"). " +
    (n > 1
      ? "İlk söz, acilis_adaylari içinden en çok \"neden?\" dedirtenin harfi harfine aynısıdır; selam, tanışma ve hatırlatma yok. Her sözde güç el değiştirir: bir önce üstün olan şimdi köşeye sıkışır. Son sözden öncekiler finali saklar. " +
        (secimli
          ? "Hikâye çözülmez, kimse sonucu söylemez. "
          : dizi
          ? "Bu bir dizi bölümü: final sondan ikinci sözde ortaya çıkar, son söz yarım kalan bir itiraf, beklenmeyen bir ad ya da yeni bir tehditle sonraki bölümü açtırır. "
          : "Son söz finali kişinin kendi ağzından, tek okuyuşta anlaşılır biçimde söyler ya da ona tek adım bırakır; ders ve özet yok. ") +
        "En az bir söz gerçek soru (mı, neden, nasıl, kim), en az biri ünlem olsun.\n"
      : "Tek söz hem isteği hem engeli duyursun, merak uyandırsın.\n"),
});

// ───────── Senaryo: görüntü turu ─────────
/**
 * goruntuIstegi'nin konuşmalı videoda sahneleri anlatan bölümü (7 cümlelik hareket tarifinin yerine). boy: sahneye kalan kelime.
 * Çekim cümlesi istenmez, konusanMetin yazar: model omuz üstü yerine geniş çekim yazınca dudak görünmüyordu.
 */
export const goruntuTuru = (n, boy, kadraj) =>
  `"sahneler": tam ${n} öğelik dizi; i. öğe hikâyenin i. olayını gösterir: {"yer","prompt"}.\n` +
  '- yer: yüzleşme ana mekânda geçiyorsa "". Konuşma olmayan bir sahne başka yerdeyse orayı malzemesiyle anlatan, "Inside" ya da "Elsewhere" ile başlayan noktasız tek cümle.\n' +
  '- prompt, KONUŞAN SAHNE (hikâyede konusan alanı "kahraman" ya da "ikinci"): kişi sözünü ekranda söyler, dudağı kendi sesine göre oynatılır. En çok 45 kelimelik üç cümle:\n' +
  '  1) KONUŞMA: öznesi KONUŞAN kişidir (kahraman "He" ya da "She", karşısındaki ikinci alanındaki adıyla): konuşurken yaptığı TEK küçük ve sürekli iş ve kime konuştuğu ("She leans across the table toward the old woman and speaks, her fingers closing around the ring"). "speaks" geçsin, sözün kendisi yazılmasın. Yürümez, arkasını dönmez, yiyip içmez; eli, saçı, atkısı ve bardağı yüzüne yaklaşmaz.\n' +
  '  2) YÜZ: sözün duygusunu taşıyan, 5 saniyede değişen tek ifade; gözü karşısındakinin gözünde ("Her brows pull together and her eyes fill, fixed on the old woman"). Yüzde damla yazma, "tear-filled eyes" yeter.\n' +
  "  3) IŞIK: sahnede görünen tek kaynaktan, yandan vurur; ağzı ve gözleri aydınlıktır. Rengini yazma, o yalnız dunya alanında geçer.\n" +
  "  Çekim ölçeği, kamera, lens ve karşıdakinin duruşu yazılmaz: her konuşan sahne, dinleyenin bulanık omzu üstünden göğüs üstü çekimdir ve bu cümle otomatik eklenir.\n" +
  `- prompt, KONUŞMA OLMAYAN SAHNE: ${boy}, beş kısa cümle: kahramanın bütün bedeniyle 5 saniye sürdürdüğü tek iş ("He" ya da "She" ile başlar), yüzü ve baktığı yer, işin çevrede yarattığı görünür sonuç, ışığın yönü, tek çekim ölçeği ("waist-up medium shot" gibi) ve tek kamera hareketi. Ağzı kapalıdır.\n` +
  `Kadraj: ${kadraj}. Yüzleşme boyunca ikisi aynı yerde ve aynı taraflarda durur: kahraman solda, karşısındaki sağda. Görünüşleri tekrar tarif etme (karakter, ikinci ve dunya sahnelere otomatik eklenir), kahramanı "he/she", ötekini kısa adıyla an. ` +
  "Ana nesneyi yalnız elde ya da masada göründüğü sahnede, hep aynı kısa adla an; hâli yalnız olayla değişsin. Vakit, hava, kıyafet ve ışık değişmesin, ikisi dışında belirgin kişi olmasın, ikinci alanı null olmasın. Etiket listesi, soyut kavram, koku, ses, okunacak yazı, rakam, logo ve kesme (cut) yok.";

const AGIZ = "(?:his|her|its|their|the)\\s+(?:[\\w-]+\\s+)?(?:mouth|lips|chin|jaw)\\b";
// Yalnız ağza değen el ya da eşya: "his fingers grip the table while his jaw tightens" ve "lifts his chin" yüz ifadesidir, kalır.
const AGIZ_ORTEN = new RegExp(
  `\\b(?:(?:cover|hid|wip|touch|cup|rub|brush)\\w*\\s+${AGIZ}|(?:(?:hold|held|lift|rais|bring|brought|put|press|clamp|clap|bury|buri|pull)\\w*|(?:hand|palm|finger|fist|sleeve|scarf|shawl|veil|mask|cup|glass|handkerchief|napkin|collar)s?)\\b[^,.;]*?\\b(?:over|across|against|to|toward|on|at|near|around)\\s+${AGIZ})`,
  "i"
);
/** Cümleden ağzı örten işi çıkarır. Örten iş cümlenin kendisiyse geriye özne kalmaz, cümle bütünüyle düşer. */
function agziAc(cumle) {
  const kalan = cumle.replace(/[.!?…]+$/, "").split(/,\s+/).map((yan) => {
    const parca = yan.split(/\s+(?=(?:and|while|as|with)\s)/);
    if (AGIZ_ORTEN.test(parca[0])) return "";
    // "and wipes his chin with a napkin": atılan işin aracı da gider
    return parca.filter((x, i) => !AGIZ_ORTEN.test(x) && !(/^with\s/.test(x) && AGIZ_ORTEN.test(parca[i - 1] || ""))).join(" ");
  });
  const metin = kalan.filter(Boolean).join(", ");
  if (!metin || (!kalan[0] && /^(?:\w+ing|and|while|as|with)\b/i.test(metin))) return "";
  return `${metin[0].toUpperCase()}${metin.slice(1)}${cumle.match(/[.!?…]+$/)?.[0] || "."}`;
}
/**
 * Konuşan sahnenin metni: ağzı örten söz çıkar, çekim cümlesi hep aynıdır. Dudağı oynatan ağ yüzü önden ya da yarım profilden, ağzı açıkta
 * görmelidir; karede yüzü görünen tek kişi konuşandır. Kahraman solda sağa, karşısındaki sağda sola bakar: konuşan değişince yönler karışmaz.
 */
export function konusanMetin(prompt, { kim, konusan, dinleyen, iyelik, cumlele, cekimMi }) {
  const [bas, ...kalan] = cumlele(prompt).map(agziAc);
  const ilk = bas || `${konusan[0].toUpperCase()}${konusan.slice(1)} speaks to ${dinleyen}.`;
  const bakis = kim === "kahraman" ? "right" : "left";
  return [
    /\bspeak\w*\b/i.test(ilk) ? ilk : ilk.replace(/[.!?]*$/, `, speaking to ${dinleyen}.`),
    ...kalan.filter((c) => c.length > 12 && !cekimMi(c)),
    `Chest-up medium close-up at eye level over ${dinleyen}'s blurred shoulder, ${konusan}'s face three-quarters to the ${bakis}, ${iyelik} whole mouth visible and in sharp focus.`,
  ].join(" ");
}

// ───────── Denetim ─────────
// Anlatıcı sözüne konan ölçülerden diyalogda geçersiz olanlar: devrik söz, yarım cümle, "Sen?" gibi eksiz soru ve doğrudan söylenen final kusur değildir.
const ANLATICI_OLCUSU = /^(?:cümle sonunda kopuk söz|fiilsiz veya devrik|yavaş açılış|soyut veya klişe son|son söz kurgudaki|yüklemi özneye|eksik tamlayan|soru olmayan cümlede soru)/;
export const diyalogKusurlari = (kusurlar, sozler) => {
  const anlatan = sozler.filter((x) => /(?<!\p{L})(?:dedi|diye (?:sordu|bağırdı|fısıldadı|haykırdı|mırıldandı))(?!\p{L})/u.test(x.toLocaleLowerCase("tr"))).length;
  return [...kusurlar.filter(([ad]) => !ANLATICI_OLCUSU.test(ad)), ...(anlatan ? [["anlatıcı gibi konuşan söz (kişi karşısındakine kendi ağzıyla söylesin)", anlatan]] : [])];
};
/** Konuşanı belli sahnelerin paketteki kusurları. */
export function konusanKusurlari(sahneler, konusanlar) {
  const kim = (konusanlar || []).map((k) => k?.kim || "");
  if (sahneler.some((x) => konusanMi(x.konusan)) && !kim.some(Boolean)) return ["konuşacak insan yok, sözleri anlatıcı okuyacak"];
  if (sahneler.some((x, i) => x.konusan === "ikinci" && !kim[i])) return ["ikinci kişi konuşuyor ama ikinci alanında tarifi yok"];
  return kim.length > 2 && new Set(kim.filter(Boolean)).size < 2 ? ["karşılıklı konuşma yok, hep aynı kişi konuşuyor"] : [];
}
// "Dinle: bu ev senin değil!" ve "Saat üç: ya şimdi ya hiç!" sözün kendisidir: addan sonra söz büyük harfle başlar.
const KONUSAN_ADI = /^\s*(?:\p{Lu}[\p{L}']{1,15}(?:\s\p{Lu}[\p{L}']{1,15})?|(?:[Yy]aşlı|[Gg]enç|[Kk]üçük)\s\p{L}{2,15}|[İi]kinci(?:\skişi)?|kahraman|karşısındaki|anlatıcı)?\s*:\s*(?=\p{Lu})/u;
/** "Elif: Gitme!", "(kahraman söylüyor): Gitme!" ve tırnak okunmaz, altyazıda da görünmesin. */
export const sozuTemizle = (soz) => String(soz).replace(/["“”«»]/g, "").replace(/\s*\([^)]*\)\s*/g, " ").replace(KONUSAN_ADI, "").trim();

export const EDITOR_KURALI =
  'BU PAKET KONUŞMALIDIR: konusan alanı dolu sahnede sözü ekrandaki kişi söyler. O sahnelerde aşağıdaki 4, 7, 9 ve 10. maddeler yerine şunlara bak: sözler birbirine cevap mı, ağızdan çıktığı gibi doğal mı; prompt\'un ilk cümlesinde KONUŞAN kişi "speaks" ile konuşuyor ve tek küçük iş yapıyor mu; yüzü görünen tek kişi o mu, ağzı açıkta mı? Göğüs üstü çekimi, konusan alanını ve konuşma sırasını değiştirme, konuşan sahneyi bedensel eyleme çevirme.\n';
export const SOZ_EDITORU = "Sen anadili Türkçe olan, bölümü bir sonrakini açtıran kısa diziler yazan bir diyalog yazarısın. SADECE geçerli JSON döndür.";
export const SOZ_EDITOR_KURALI =
  "Bunlar ekrandaki kişilerin birbirine söylediği sözlerdir: konuşanı, sırayı ve anlamı koru, anlatıcı cümlesine çevirme. Her söz öncekine cevap olsun ve yeni bir şeyi açığa çıkarsın. Günlük konuşma Türkçesi yaz; KISA yazan sözü dolguyla değil bir sır, bedel ya da tehditle uzat. Tırnak, \"dedi\" ve konuşanın adı olmaz; soru işareti yalnız gerçek soruya konur. ";

// ───────── Türler ve ekran ─────────
/** Kısa dizi uygulamalarında en çok izlenen kalıplar. ne: ekranda görünen, yon: senaristin gördüğü. */
export const TURLER = {
  gizli: { ad: "👑 Gizli Kimlik", yon: "herkesin hor gördüğü sade kişinin gerçekte kim olduğu, onu en çok ezenlerin önünde ortaya çıkar" },
  intikam: { ad: "🔥 İntikam ve Dönüş", yon: "haksızlığa uğrayıp gönderilen kişi yıllar sonra güçlenmiş olarak döner ve hesabı tek tek sorar" },
  aile: { ad: "💔 Aile Sırrı", yon: "yıllarca saklanan bir akrabalık, değiştirilen bebek ya da ölü sanılan biri aileyi karşı karşıya getirir" },
  ihanet: { ad: "🗡 İhanet", yon: "kahraman en güvendiği kişinin kurduğu tuzağı öğrenir ve bildiğini belli etmeden oyunu tersine çevirir" },
  ask: { ad: "❤️ İmkânsız Aşk", yon: "ayrı dünyalardan iki kişi bir anlaşma yüzünden yan yana kalır, birinin sakladığı şey her şeyi tehlikeye atar" },
  sans: { ad: "⏳ İkinci Şans", yon: "kahraman hayatını mahveden günün sabahına geri döner, olacakları yalnız o bilir ve bu kez başka seçer" },
  gerilim: { ad: "😱 Gerilim", yon: "karşısındaki kişi bilmemesi gereken bir şeyi bilir; her bölüm kimin yalan söylediği değişir" },
  mahalle: { ad: "😄 Mahalle Komedisi", yon: "küçük bir yanlış anlama komşular arasında büyür, herkes haklı çıkmaya çalıştıkça iş sarpa sarar" },
  donem: { ad: "🏰 Dönem Dizisi", yon: "eski bir konakta ya da sarayda verilen yemin, saklanan soy ve taht hesabı iki kişiyi karşı karşıya getirir" },
  fantastik: { ad: "🐺 Fantastik", yon: "sıradan sandığı komşusunun insan olmadığını öğrenen kahraman, sırrı saklamakla ele vermek arasında kalır" },
};
export const turMu = (x) => Object.hasOwn(TURLER, x);
/** Senaryoyu biçimleyen kurallar: biri değişince hazır senaryolar yeniden elden geçer (cloudflare_worker.js kodIzi). */
export const KONUSMA_KURALLARI = [sesSec, kadinMi, KADIN_ADI, ERKEK_ADI, yasi, sozuTemizle, KONUSAN_ADI, diyalogKusurlari, ornekDiyalog, JSON.stringify(ORNEKLER), sozTuru, goruntuTuru, konusanMetin, agziAc, AGIZ_ORTEN, ANLATICI_OLCUSU, konusanKusurlari, EDITOR_KURALI, SOZ_EDITOR_KURALI];
/** Konu yazan isteklerin konuşmalı videodaki hâli: bedensel iş, kovalamaca ve hayvan kahraman yerine iki insanın yüzleşmesi aranır. */
export const KONUSMALI_KONU = {
  olcu:
    "Video KONUŞMALI olacak: konu, iki insanın aynı yerde yüz yüze geldiği ve birinin ötekinden bir şey sakladığı ya da istediği andır; gerilim koşudan, kazadan değil söylenen sözden doğar. Kahraman insan olsun; belirli bir işi, belirli bir yeri ve biçimi belli TEK bir ana eşyası bulunsun. Dönüm noktası, o eşyayı gören ya da veren kişinin söylediği sözle gelsin. En çok iki kişi ve tek mekân olsun. ",
  fark:
    'Kişilerin yaşı, işi ve birbirine yakınlığı (anne ile kızı, patron ile işçisi, eski iki dost, gelin ile kayınvalide) her konuda başka olsun; meslek ve ad tekrar etmesin. Cümleleri farklı kur: "...meden önce ...meli", "zaman daralıyor" ve "... ne olur?" kalıplarını kullanma.',
  kaliplar: Object.values(TURLER).map((t) => t.yon),
  fikir: "belirli iki insan, belirli mekân, birinin ötekinden istediği ya da sakladığı somut şey, sonunu merak ettiren dönüm noktası",
  cekim: "tek mekânda, iki yüzün yakın çekimi ve karşılıklı sözle anlatılabilirlik",
  sorgu: "Kimin kimden ne istediği ya da ne sakladığı belli mi, tek mekânda iki kişinin yüz yüze konuşmasıyla anlatılabiliyor mu?",
};
/** Konuşmalı dizinin bölüm planına eklenen kalıp. onceki: bu ilk bölüm değil. */
export const diziKalibi = (tur, onceki) =>
  (turMu(tur) ? `Dizinin türü ${TURLER[tur].ad.replace(/^\S+\s/, "")}: ${TURLER[tur].yon}. ` : "") +
  (onceki
    ? "Bölüm, öncekinin merakta bıraktığı anın devamıdır: aynı iki kişi yüzleşmeyi sürdürür ya da sırrı bilen yeni biri karşısına çıkar; saklanan şeyden bir parça daha ortaya dökülür, güç el değiştirir. "
    : "On bölüm sürecek kadar katmanlı tek bir büyük sır kur, ilk bölümde yalnız ucu görünsün. ");

/** /konusma: tür seçip konuşmalı dizi başlatır, konuşmayı bütün videolar için açıp kapatır. */
export async function konusmaKomutu(cmd, parts, o, diziBaslat) {
  if (cmd !== "/konusma") return false;
  const { env, a } = o;
  const secim = String(parts[1] || "").toLowerCase();
  if (turMu(secim) || secim === "sen") {
    const messageId = o.messageId || (await a.tgCall(env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, text: "🎭 Hazırlanıyor..." }))?.result?.message_id;
    const tur = turMu(secim) ? secim : Object.keys(TURLER)[Math.floor(Math.random() * Object.keys(TURLER).length)];
    await diziBaslat({ ...o, messageId }, parts.slice(2).join(" ").trim(), undefined, { konusma: "acik", tur });
    return true;
  }
  if (/^(?:ac|kapat)$/.test(secim)) await env.CHAT_MEMORY.put("wiz_konusma", secim === "ac" ? "acik" : "kapali");
  const acik = /^(?:ac|kapat)$/.test(secim) ? secim === "ac" : konusmali(await a.sihirbazAyar(env));
  const tuslar = Object.entries(TURLER).map(([k, t]) => ({ text: t.ad, callback_data: `/konusma ${k}` }));
  await a.tgRender(
    env.TELEGRAM_BOT_TOKEN,
    o.chatId,
    o.messageId,
    [
      "🎭 KONUŞMALI DİZİ",
      "Anlatıcı yok: kişiler ekranda kendi sesiyle konuşur, dudakları söze uyar. Her kişinin yüzü, kıyafeti ve sesi bölümden bölüme aynı kalır, her bölüm merakta biter.",
      "",
      "Bir tür seç, diziyi kurup ilk bölümü yazayım. En iyi süre 30 saniye (6 sahne).",
      "⏱ Konuşan her sahne yaklaşık 14 dakikada çizilir (tahmin, ekran kartında henüz ölçülmedi). İlk konuşmalı videoda bir kez 67 GB model iner.",
      "",
      `Öteki videolarda (sihirbaz, rastgele, trend, etkileşimli): ${acik ? "🎭 kişiler konuşuyor" : "🎙 hikâyeyi anlatıcı söylüyor"}`,
    ].join("\n"),
    {
      inline_keyboard: [
        ...Array.from({ length: Math.ceil(tuslar.length / 2) }, (_, i) => tuslar.slice(i * 2, i * 2 + 2)),
        [{ text: "🎲 Türü Sen Seç", callback_data: "/konusma sen" }, { text: "📺 Dizilerim", callback_data: "/dizi" }],
        [{ text: acik ? "🎙 Öteki Videolarda Anlatıcıya Dön" : "🎭 Bütün Videolarda Kişiler Konuşsun", callback_data: `/konusma ${acik ? "kapat" : "ac"}` }],
        [{ text: "⬅ Yeni Video", callback_data: "/kat_video" }, { text: "🏠 Ana Ekran", callback_data: "/panel" }],
      ],
    }
  );
  return true;
}
