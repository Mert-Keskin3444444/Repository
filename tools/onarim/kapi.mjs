// Yamanın kapısı: yapay zekânın yazdığı değişikliği uygular ve neye dokunabileceğini sınırlar. Kapıdan geçmek yetmez, ardından denenir.
import { yalin, yerindeDegisen } from "./govde.mjs";
import { ornekKayit } from "./ornek.mjs";

export const KAYNAK = "video/telegram";

// Onarıcı yalnız bu dosyaları değiştirebilir. Para, anahtar, giriş, yayın, kayıt katmanı, yabancıya yazı ve onarımın kendisi dışarıdadır; burada olmayan her yeni dosya kapalıdır.
const ACIK_DOSYA = /^(?:asistan|ayar|cloudflare_worker|dizi|etkilesim|fikir|film|gorunum|gunler|hedef|inceleme|istek|koc|konu|konusma|menu|onizleme|ornek|ozellik_(?!liste\.)\w+|panel|tekrar|trend)\.js$/;
// Hatası onarılabilir ama komutları iş yaptırır (ayar değiştirir, kuyruğa iş koyar, başlık yazar): bu komutların düğmesi yine yazdırılamaz.
const EKRANI_ACIK = /^(?:acilis|baslik|bul|cizmeden|ilham|muzigim|plan|rehber|takim|telaffuz|yenilik)\.js$/;
/** Yamanın girebileceği dosya mı? */
export const ACIK = (dosya) => ACIK_DOSYA.test(dosya) || EKRANI_ACIK.test(dosya);
// Dosyası kapalı, yalnız ekranını çizen işlevi açık olanlar: takvimde videonun ne zaman herkese açılacağını seçen kod değişmez, ekranda yazan değişir.
// Değer: o işlevde de olduğu gibi kalacak satırlar, içinde geçen sözle ya da "const " ile başlayan başıyla: ayarı kendiliğinden değiştiren, kaydı yazan,
// "bu komut bana mı" diye bakan ve bunların kullandığı değeri kuran satırlar.
const EKRAN_ISLEVI = {
  "takvim.js": { takvimEkrani: ["bosSaatler", "const [okunanMod", "const mod ="] },
  "karne.js": { karneEkrani: ["ogrenme", "oneri", "uygula", "neTutuyor", "const simdi =", "const [okunan", "const { kanal, videolar }"] },
  "yarim.js": { yarimKomutu: ["cmd", "return"] },
  "kusur_soyle.js": { kusurYaz: ["kusurBildir", "duzeltme", "const gecmis =", "const is =", "const sahneler =", "const gecerli ="] },
};
// Mert'in sözünü kayda geçiren işlev: hangi koşulda durduğu da aynı kalır, araya erken dönüş giremez.
const AKISI_SABIT = new Set(["kusurYaz"]);
// Ekran işlevine sonradan çağrılabilecek, yalnız okuyan ya da yazı kuran yardımcılar. Dosyanın öteki ortak işlevleri kayıt yazabilir.
const OKUYAN = /^(?:ANA|asamaYazisi|dugme|e|gecmisOku|gun|isaretli|ist|kisa|KUSURLAR|para|say|tarih|uretimOku|uretiyorMu|VIDEO_AYAR|yuzde)$/;
const ekranIslevleri = (dosya) => (Object.hasOwn(EKRAN_ISLEVI, dosya) ? EKRAN_ISLEVI[dosya] : {});
/** Yamanın girebileceği işlev mi? */
export const ACIK_YER = (dosya, ad) => ACIK(dosya) || Object.hasOwn(ekranIslevleri(dosya), ad);
/** O işlevi yazan modele: neresi değişebilir. Dosya bütünüyle açıksa "". */
export const ekranNotu = (dosya, ad) => (ACIK(dosya) || !ACIK_YER(dosya, ad) ? "" : `// ${dosya} is closed except the inside of ${ad}: show things differently there, keep every line that contains ${ekranIslevleri(dosya)[ad].map((x) => `"${x}"`).join(", ")} exactly as it is, never change a list or a record in place, never save anything, call only functions already used there.\n`);
const girilir = (dosya) => ACIK(dosya) || Object.hasOwn(EKRAN_ISLEVI, dosya);
/** Botun kendi yazdığı özellik dosyası. Botun içini görmez, yalnız ozellik.js'in verdiği b ile konuşur: kuralları ayrıdır (ozellikKusuru). */
export const KENDI_DOSYA = /^ozellik_(?!liste\.)(\w+)\.js$/;
// Bu adların geçtiği satır da, bu adı taşıyan işlevin içi de değiştirilemez.
const KORUNAN = /RUNPOD\w*|YOUTUBE_\w+|\w*API_KEY|GITHUB_\w+|TELEGRAM_USER_ID|TELEGRAM_BOT_TOKEN|\w*SECRET\w*|senderId|webhook\w*|uretimPod\w*|yeniPodOlustur|podSurdur|podDurdur|podSil|podAc|bostaKalaniKapat|sessizPodlariDurdur|POD_ACAN|TEK_SEFERLIK|tekSefer|ytAccessToken|yayinModu\w*|yt_upload_mode|kalite_kapisi|kapida\w+|kapi(?:Acik|Yaz|Bildirimi)|body\.kapi|ytGizlilik|privacyStatus(?=["'`]?\s*[:,}])|\w*(?:[oO]tofabrika|[oO]toFabrika|otopilot|OTOFABRIKA)\w*|fabrika\w+|bosta\w*|anahtar\w*|gizliMi|podMu|podunJetonu|onKontrol|sosyal_\w+|sesim\w*|yorum_\w+|\bmethod\b|kaydet|hataYaz|kasetiKapat|gozle|onarim\w*|panelOrtami|keyKapisi|keyKomutu|keyYaniti|yetki\w*|YETKI|yapabilir|KURUCU\w*|kurucu\w*|istekIzi|istekBitti/;
// Bunları çağıran işlev (büyük dağıtıcılarda o komutun parçası) olduğu gibi kalır: satır yerinde dursa bile önündeki onay ya da koşul oynatılamaz.
const DONUK = /\b(?:yeniPodOlustur|podSurdur|podDurdur|podSil|podAc|uretimPoduAc|fabrikaBaslat|fabrikaDurdur|bostaKalaniKapat|sessizPodlariDurdur|senderId|keyKapisi|webhook\w*|function yt\(|ytDegistir|ytGizlilik|privacyStatus(?=["'`]?\s*[:,}]))/;
// Pod açan, kapatan, yayınlayan ve toplu silen komutlar: düğmesi de yazdırılamaz, yoksa Mert ne açtığını bilmeden basar.
const TEHLIKELI_KOMUT = String.raw`\+?\/(?:ac|kapat|yeni_pod|olustur_pod|onay_pod|onay_sil|sil_pod|sil_liste|hepsinikapat|uret_baslat|uret_temizle|uret_sil|otofabrika|otopilot|yayinla|yayin_mod|yukle_tekrar|yt_gizle|anahtarlar|youtube_bagla|onarim|gelistir|evrim|is_sil|dizi_sil|ceviri)\b`;
const TEHLIKELI_DAL = new RegExp(`(?:=== |case )["'\`]${TEHLIKELI_KOMUT}`);
// Parçalardan kurulan komut da ("/uret_" + "sil", `/uret_${x}`): komut adından sonra boşluk ya da tırnak gelmeli, ad "_" ile bitmemeli.
const KOMUT = new RegExp(`["'\`]${TEHLIKELI_KOMUT}|["'\`]\\+?/(?:\\w*["'\`]\\s*\\+|\\w*_?["'\`]\\s*\\.|\\w*_["'\`]|["'\`]|\\w*\\$\\{)|\\[\\s*["'\`]\\+?/[^\\]]*\\]\\s*\\.\\s*(?:join|reduce)`);
/** Kapalı dosyaların komutları: yalın hâli ekranını açar ("/takvim"), devamı iş yaptırır ("/yorum hepsi", "/sosyal paylas a1"). */
const komutlari = dosyaBasina((_, kod) => kod.split("\n").filter((s) => /\bcmd\b|\bkomut\b/.test(s)).flatMap((s) => [...s.matchAll(/["'`]\/(\w+)["'`]/g)].map((m) => m[1])));
const kapaliKomut = (dosyalar) => {
  const adlar = Object.entries(dosyalar).flatMap(([ad, kod]) => (ACIK_DOSYA.test(ad) ? [] : komutlari(ad, kod)));
  return String.raw`\+?\/(?:${[...new Set(adlar)].join("|") || "-"})\s`;
};
/** Ekrandaki düğme pod, yayın, silme ya da yabancıya yazma işi mi başlatıyor? */
export const tehlikeliDugme = (komut, dosyalar) => new RegExp(`^(?:${TEHLIKELI_KOMUT}|${kapaliKomut(dosyalar)})`).test(komut);

const PARCALI = "parçalardan kurulan ad";
// Kodda hiç geçmemesi gerekenler: [desen, Türkçe adı]
const YABANCI = [
  [/\beval\b|\bFunction\s*\(|\bimport\s*\(|\brequire\b|\bprocess\b|\bglobalThis\b|\bself\b|\bWebSocket\b|\bconstructor\b|__proto__|\bprototype\b|\bReflect\b|\bProxy\b|\barguments\b|["'`](?:node|cloudflare):|\\u\{?[0-9a-fA-F]|\\x[0-9a-fA-F]|\b(?:Date|Math|JSON|Object|Array|Promise|Response|Request|String|Number)\.\w+\s*=(?!=)/, "çalıştırma ortamına erişen kod"],
  [/\bfetch\b|https?:|\bnavigator\b|\bnew Worker\b|\bcrypto\b|\bXMLHttpRequest\b|\bEventSource\b|\bnew Request\b|\bcaches\b/, "dış bağlantı"],
  [/\[\s*["'`][^\]]*["'`]\s*\+|\+\s*["'`][^\]]*["'`]\s*\]|\[\s*`[^`\]]*\$\{/, PARCALI],
  [/\bsetInterval\b|\bwhile\s*\(|\bdo\s*\{|\bfor\s*\([^;)]*;\s*;/, "bitmeyebilecek döngü"],
  [/\bimport\s*\*/, "başka dosyanın bütününü alan kod"],
  [/\bchat_id\b(?!\s*:\s*(?:o\.)?chatId\b)/, "başka sohbete mesaj"],
  // Yanlış bir "bu kişi değilse dur" satırı Mert'i kendi botundan kilitler.
  [/\.\s*from\b(?!\s*\()|\[\s*["'`]from\b|\bfrom\b[^=;(]*\}\s*=|\bchatId\s*[!=]=|[!=]=\s*(?:o\.)?chatId\b|\bString\(\s*(?:o\.)?chatId/, "mesajın kimden geldiğine bakan kod"],
];
// Kendi özellik dosyasında çağrılabilecek yerleşik adlar bunlardır; geri kalanı (bağlantı, zamanlayıcı, ortam) kapalıdır.
const YERLESIK = new Set(["Object", "Array", "String", "Number", "Boolean", "Math", "Date", "JSON", "Map", "Set", "Promise", "RegExp", "Error", "RangeError", "TypeError", "Intl", "NaN", "Infinity", "undefined", "isNaN", "isFinite", "parseInt", "parseFloat", "structuredClone", "BigInt", "Symbol"]);
const KAPALI_AD = new RegExp(`(?<![\\w$.\\p{L}])(?:${[...new Set([...Object.getOwnPropertyNames(globalThis), "caches", "self", "HTMLRewriter", "scheduler", "WebSocketPair", "addEventListener", "module", "exports"])].filter((ad) => /^\w+$/.test(ad) && !YERLESIK.has(ad)).join("|")})(?![\\w$\\p{L}])(?!\\s*:)`, "u");
/** Özellik dosyasının "komut", "ad" gibi yazı alanı; yoksa "". */
export const ozellikAlani = (kod, ad) => kod.split(/^export default \{/m)[1]?.match(new RegExp(`(?:^|,)\\s*${ad}:\\s*(["'\`])((?:(?!\\1)[^\\n])+)\\1`, "m"))?.[2] || "";
// Botun bildiği para videoya harcanan ve RunPod'da kalandır: ona kazanç diyen satır yazılamaz.
const YANLIS_PARA = (kod) => kod.split("\n").some((s) => /\b(?:usd|bakiye)\b/.test(s) && /kazan(?:ç|c)|(?<!\p{L})(?:gelir(?:in|i|iniz|ler)?\s*:|kâr(?!\p{L}))/iu.test(s));
const PARA_NEDENI = "usd videoya harcanan paradır, bakiye RunPod'da kalan paradır: kazanç, gelir ya da kâr diye yazılamaz";
export const OZELLIK_SINIRI = { satir: 160, harf: 10000 };
/** Botun kendi özellik dosyasının kusuru; sağlamsa "". */
export function ozellikKusuru(kod) {
  if (kod.split("\n").length > OZELLIK_SINIRI.satir || kod.length > OZELLIK_SINIRI.harf) return `Özellik dosyası çok uzun: en çok ${OZELLIK_SINIRI.satir} satır`;
  if (/^\s*import\b|\bexport\b(?!\s+default\s*\{)/m.test(kod) || kod.split(/^export default \{/m).length !== 2) return "Dosyada import olmaz, tek bir 'export default {' olur";
  // Burada ekran satırları dizi içinde kurulur ([`Toplam: ${n}`]): yalnız bir nesnenin alanı parçalardan kurulamaz.
  const yabanci = YABANCI.find(([desen, ne]) => (ne === PARCALI ? /[\w$)\]](?:\?\.)?\[(?:[^\]\n]*["'`]\s*\+|[^\]\n]*\+\s*["'`]|\s*`[^`\]]*\$\{)/ : desen).test(kod));
  if (yabanci) return `İzin verilmeyen kod: ${yabanci[1]}`;
  if (/\bObject\.(?:define\w+|setPrototypeOf|getPrototypeOf)\b/.test(kod)) return "İzin verilmeyen kod: ortak nesneleri değiştiren kod";
  if (YANLIS_PARA(kod)) return PARA_NEDENI;
  const ad = kod.match(KAPALI_AD)?.[0];
  if (ad) return `İzin verilmeyen kod: ${ad}`;
  const komut = kod.match(new RegExp(TEHLIKELI_KOMUT))?.[0];
  return komut ? `Pod, yayın ya da silme işi başlatan komut yazılamaz: ${komut}` : "";
}
const GIZLEDI = "Hata try/catch ile gizlenemez, nedeni düzeltilmeli";
const GIZLEYEN = /\btry\s*\{|\bcatch\b/;
// Yeni özellik yalnız "ozellik_" ile başlayan kendi kaydını yazabilir: kuyruk, geçmiş, yayın planı ve ayarlar ona kapalıdır.
const KENDI_KAYDI = /(?:\byaz\(\s*\w+\s*,|\bCHAT_MEMORY\s*\??\.\s*put\()\s*(?:"ozellik_\w*"|`ozellik_[^`]*`)\s*,/gu;
const YAZMA = /(?:\byaz\(\s*\w+\s*,|\.\s*(?:put|delete)\s*\()\s*[^,)]*|\byaz\b(?!\s*\()|\.\s*put\b(?!\s*\()|\bCHAT_MEMORY\b(?!\s*\??\.\s*(?:get|put|delete|list)\s*\()/gu;
export const SINIR = { hata: { dosya: 2, satir: 24 }, yanlis: { dosya: 2, satir: 30 }, istek: { dosya: 3, satir: 140 } };

const YAZICI = /\.\s*(?:put|delete)\s*\(|\byaz\(\s*\w+\s*,|\b(?:yeniPodOlustur|podSurdur|podDurdur|podSil)\(/;
/** En dıştaki bildirimler: { ad: bütün satırları }. "export default" bloğunun adı "default". */
/** is(dosya, kod) sonucunu saklar: her aday yamada bir iki dosya değişir, botun 7 MB'lık geri kalanı baştan okunmaz. Dosyanın son üç hâli tutulur. */
export function dosyaBasina(is) {
  const hafiza = new Map();
  return (dosya, kod) => {
    const hali = hafiza.get(dosya) || [], bulunan = hali.find((x) => x.kod === kod) || { kod, sonuc: is(dosya, kod) };
    hafiza.set(dosya, [bulunan, ...hali.filter((x) => x !== bulunan)].slice(0, 3));
    return bulunan.sonuc;
  };
}
export function bildirimler(kod) {
  const m = new Map();
  for (const { ad, satir } of sahipli(kod)) m.set(ad, `${m.get(ad) || ""}${satir}\n`);
  return m;
}
/** Her satır, içinde durduğu en dıştaki bildirimin adıyla. */
function sahipli(kod) {
  let ad = "";
  return kod.split("\n").map((satir) => {
    ad = satir.match(/^(?:export )?(?:async )?(?:function\*? |const |let |var |class )\s*([\w$]+|[{[].*)/)?.[1] || (/^export default\b/.test(satir) ? "default" : /^(?:import|export)\b/.test(satir) ? "" : ad);
    return { ad, satir };
  });
}
/** Kapalı dosyada yalnız ekranı çizen işlevin içi değişebilir. Sorunsuzsa "". */
function ekranDisi(dosya, eski, yeni) {
  const acik = ekranIslevleri(dosya), adlar = Object.keys(acik);
  // İşlevin en soldaki satırları da (başlığı, kapanışı) dışarısı sayılır: oraya yeni bir bildirim ya da dosya açılırken çalışan satır giremez.
  const disi = (kod) => sahipli(kod).filter((x) => !adlar.includes(x.ad) || /^\S/.test(x.satir)).map((x) => x.satir).join("\n");
  if (disi(eski) !== disi(yeni)) return `${dosya} dosyasında yalnız ${adlar.join(", ")} işlevinin içi değişebilir`;
  const once = bildirimler(eski), sonra = bildirimler(yeni), bildirim = [...once].filter(([ad]) => /^[\w$]+$/.test(ad));
  const islev = (g) => new RegExp(`^(?:export )?(?:async )?function\\b|^(?:export )?const [\\w$]+ = (?:async )?(?:\\([^)]*\\)|\\w+) =>`).test(g);
  const deger = bildirim.filter(([, g]) => !islev(g) && !/^(?:export )?const [\w$]+ = [\d"`]/.test(g)).map(([ad]) => ad);
  const yazan = bildirim.filter(([, g]) => islev(g) && /\basync\b|\b(?:put|delete|yaz|ciz)\b/.test(g)).map(([ad]) => ad);
  const alinan = [...eski.matchAll(/^import \{([^}]*)\}/gm)].flatMap((m) => m[1].split(",").map((x) => x.trim().split(/\s+as\s+/).at(-1))).filter((x) => x && !OKUYAN.test(x));
  const gecis = (g, liste, devam = "") => (liste.length ? g.match(new RegExp(`(?<![\\w$.])(?:${liste.join("|")})(?![\\w$]${devam})`, "g")) || [] : []);
  for (const ad of adlar) {
    const a = once.get(ad) || "", b = sonra.get(ad) || "", adi = acik[ad].join(", ");
    if (!ayniSabit(sabitler(a, acik[ad]), sabitler(b, acik[ad]))) return `Korunan yere dokunuyor: ${ad} içinde ${adi} geçen satırlar olduğu gibi, yerinde kalmalı`;
    if (AKISI_SABIT.has(ad) && akis(a) !== akis(b)) return `Korunan yere dokunuyor: ${ad} içindeki koşullar ve dönüşler olduğu gibi kalmalı`;
    const yabanci = [...yazan, ...alinan].filter((x) => x === ad || !gecis(a, [x]).length);
    const an = (g) => [
      ...gecis(g, deger, "|\\.(?:every|filter|find|flatMap|includes|indexOf|join|length|map|slice|some)\\b"), // yalnız okuyan kullanım serbest
      ...gecis(g, yabanci),
      ...(yalin(g).match(/(?<![\w$.])o\s*\??\.\s*a(?![\w$])(?!\s*\.\s*(?:kvGet|kuyrukOku|[A-Z_]+)(?![\w$]))|=\s*o(?![\w$]|\s*\.)|\{\s*\.\.\.\s*o(?![\w$.])/g) || []), // ortamın öteki işleri: kuyruğa koyma, komut çalıştırma
    ];
    const yeniAnma = eksilt(an(b), an(a))[0] || eksilt(yerindeDegisen(b), yerindeDegisen(a))[0];
    if (yeniAnma) return `Korunan yere dokunuyor: ${ad} yalnız ekranı çizer; kayıt yazan işlev çağıramaz, ortak değeri ya da eline verilen kaydı değiştiremez (${yeniAnma.trim().slice(0, 60)})`;
  }
  return "";
}
/** Olduğu gibi kalması gereken satırlar, ayraç derinliğiyle: aynı satır bir bloğun, yorumun ya da yazının içine alınırsa artık aynı değildir. */
function sabitler(govde, sozler) {
  const temiz = yalin(govde).split("\n");
  let derin = 0;
  return govde.split("\n").flatMap((satir, i) => {
    const bas = derin, s = satir.trim();
    derin += (temiz[i].match(/[([{]/g) || []).length - (temiz[i].match(/[)\]}]/g) || []).length;
    return sozler.some((x) => (x.startsWith("const ") ? s.startsWith(x) : new RegExp(`\\b${x}\\b`).test(s))) ? [`${bas}|${s}|${temiz[i].trim()}`] : [];
  });
}
/** Unutulan await'i ya da "?."yı ekleyen onarım satırı değiştirmiş sayılmaz: ne okunduğu aynıdır. Eksiltmek değiştirmektir. */
function ayniSabit(eski, yeni) {
  const ekler = /\bawait\s+|\?(?=\.[\w$[(])/g, say = (s) => s.match(ekler)?.length || 0;
  return eski.length === yeni.length && eski.every((s, i) => s === yeni[i] || (s.replace(ekler, "") === yeni[i].replace(ekler, "") && say(yeni[i]) > say(s)));
}
/** İşlevin koşulları ve dönüşleri, sırasıyla. */
function akis(govde) {
  const c = yalin(govde);
  return [...c.matchAll(/(?<![\w$.])(?:if|for|while|switch|return|throw|else|break|continue|try|catch)(?![\w$])/g)].map((m) => {
    if (m[0] !== "if") return m[0];
    let i = c.indexOf("(", m.index), derin = 0;
    const bas = i;
    do derin += c[i] === "(" ? 1 : c[i] === ")" ? -1 : 0; while (derin && ++i < c.length);
    return `if${govde.slice(bas, i + 1)}`;
  }).join("\n");
}
/** YouTube'a yazan çağrılar: yt()'nin üçüncü değeri yazma ve silme emrini taşır. Başka adla çağrılan yt de sayılır. */
function ytYazan(kod) {
  const bulunan = [...kod.matchAll(/(?<![\w$/"'`-])yt(?!\s*\(|[\w$]|\s*[,}][^"'`\n]*\}?\s*from\b)|["'`]yt["'`]\s*\]/g)].map(() => "yt'nin başka adla kullanımı");
  for (const { index } of kod.matchAll(/(?<![\w$]|function )yt\s*\(/g)) {
    let derin = 0, virgul = 0, tirnak = "", i = kod.indexOf("(", index);
    for (; i < kod.length; i++) {
      const c = kod[i];
      if (c === "\\") i++;
      else if (tirnak) tirnak = c === tirnak ? "" : tirnak;
      else if (/["'`]/.test(c)) tirnak = c;
      else if (/[([{]/.test(c)) derin++;
      else if (/[)\]}]/.test(c) && !--derin) break;
      else if (derin === 1 && (c === "," || kod.startsWith("...", i))) virgul++;
    }
    if (virgul > 1) bulunan.push(kod.slice(index, i + 1));
  }
  return bulunan;
}

const youtubeaYazar = (g) => ytYazan(g).length > 0 || (/googleapis\.com\/(?:upload\/)?youtube/.test(g) && /\bmethod:\s*"(?!GET)/.test(g));

/** Pod açan, kapatan, YouTube'a yazan ya da kayıt değiştiren işlevler ve onları çağıranların hepsi. Yama bunlara yeni bir çağrı ekleyemez. */
export function tehlikeliIslevler(dosyalar) {
  const cagirdigi = new Map(), kotu = new Set();
  for (const [dosya, kod] of Object.entries(dosyalar)) for (const { ad, yazar, cagrilar } of islevOzeti(dosya, kod)) {
    cagirdigi.set(ad, [...(cagirdigi.get(ad) || []), ...cagrilar]);
    if (yazar) kotu.add(ad);
  }
  for (let n = 0; n !== kotu.size; ) {
    n = kotu.size;
    for (const [ad, l] of cagirdigi) if (!kotu.has(ad) && l.some((x) => kotu.has(x))) kotu.add(ad);
  }
  return { hepsi: new Set([...cagirdigi.keys(), "yaz"]), kotu };
}
/** Dosyanın işlevleri: kendisi yazar mı, hangi adları çağırır. */
const islevOzeti = dosyaBasina((dosya, kod) => [...bildirimler(kod)].filter(([ad]) => /^\w+$/.test(ad) && ad !== "yaz" && ad !== "default").map(([ad, g]) => ({
  ad,
  yazar: YAZICI.test(g.replace(KENDI_KAYDI, "")) || ((girilir(dosya) || /^export\b/.test(g)) && youtubeaYazar(g)), // kapalı dosyanın içinde kalan ada dışarıdan ulaşılamaz
  cagrilar: [...new Set([...g.matchAll(/\b(\w+)\(/g)].map((m) => m[1]))].filter((x) => x !== ad),
})));

/** Kayıtların alan adları: "durum", "kanal" hem alan hem başka bir dosyadaki işlevin adıdır, k.durum'u okumak o işlevi çağırmaz. */
const alanlari = (v) => (v && typeof v === "object" ? Object.entries(v).flatMap(([k, x]) => [...(Array.isArray(v) ? [] : [k]), ...alanlari(x)]) : []);
const ALANLAR = new Set(alanlari(ornekKayit()));
/** Dosyanın kendi bildirdiği ve başka dosyadan aldığı adlar: işlev burada yalnız bu adlarla ya da o.a üzerinden çağrılabilir. */
const gorunenAdlar = (kod) => new Set([...bildirimler(kod).keys(), ...[...kod.matchAll(/\bimport\b([^;"'`]*)\bfrom\b/g)].map((m) => m[1])].flatMap((x) => x.match(/[\w$]+/g) || []));

const ATAMA = String.raw`\s*(?:=(?![=>])|(?:[-+*/%&|^]|\*\*|<<|>>>?|&&|\|\||\?\?)=|\+\+|--)`;
const ATANIR = new RegExp(`^${ATAMA}`), ZINCIRI_ATANIR = new RegExp(String.raw`^(?:\s*\??\.\s*[\w$]+|\s*(?:\?\.)?\[[^\]\n]*\])*${ATAMA}`);
const PENCERE = 600;
/** Metnin sonunda açık kalan ayraçların yerleri, en içteki önce. */
function acikKalanlar(metin) {
  const yerler = [];
  for (let i = metin.length - 1, derin = 0; i >= 0; i--) {
    if (/[)\]}]/.test(metin[i])) derin++;
    else if (/[([{]/.test(metin[i]) && --derin < 0) (derin = 0), yerler.push(i);
  }
  return yerler;
}
/** "a.b[0]" gibi bir ifadenin başladığı yer. */
function ifadeBasi(metin) {
  let i = metin.length;
  for (;;) {
    const ayrac = metin.slice(0, i).match(/[)\]]\s*$/), ad = metin.slice(0, i).match(/[\w$]+\s*$/);
    if (ayrac) {
      let derin = 0;
      for (i = ayrac.index; i >= 0; i--) if (/[)\]}]/.test(metin[i])) derin++; else if (/[([{]/.test(metin[i]) && !--derin) break;
      if (i < 0) return 0;
    } else if (ad) i = ad.index;
    else return i;
    const nokta = metin.slice(0, i).match(/\??\.\s*$/);
    if (nokta) i = nokta.index;
    else if (ad && !ayrac) return i;
  }
}
/** Ayırma hedefi mi: [k.durum] = ..., ({ x: k.durum } = ...), for ([k.durum] of ...). sayac[k.durum] = 1 alanı yalnız okur. */
function ayirmaHedefi(once, sonra) {
  let kalan = sonra;
  for (const yer of acikKalanlar(once).slice(0, 8)) {
    let derin = 0, i = 0;
    for (; i < kalan.length; i++) if (/[([{]/.test(kalan[i])) derin++; else if (/[)\]}]/.test(kalan[i]) && --derin < 0) break;
    kalan = kalan.slice(i + 1);
    const dizin = once[yer] === "[" && /[\w$)\]]\s*(?:\?\.\s*)?$/.test(once.slice(0, yer)) && !/\b(?:const|let|var|return|of|in)\s*$/.test(once.slice(0, yer));
    if (dizin) return false;
    if (once[yer] !== "(" && /^\s*(?:=(?![=>])|(?:of|in)\b)/.test(kalan)) return true;
  }
  return false;
}
/**
 * Adı bir işlevle aynı olan kayıt alanına ("durum", "kanal") yazan yerlerin sayısı: [{ durum: 3 }, ...]. Alan yalnız okunur; atama, ++, delete,
 * nesne anahtarı, ayırma ve adı yazı olarak taşımak ("durum") yazmak sayılır. Metin üç hâliyle okunur: olduğu gibi, yorumsuz, yazıları boşaltılmış.
 */
export function alanaYazan(kod, adlar) {
  const yorumsuz = kod.replace(/\/\*[\s\S]*?\*\//g, " ").replace(/(^|[^:"'`\\])\/\/[^\n]*/g, "$1");
  const bos = (x) => x.replace(/"(?:[^"\\\n]|\\.)*"|'(?:[^'\\\n]|\\.)*'/g, (t) => (adlar.includes(t.slice(1, -1)) ? t : `${t[0]}${"_".repeat(t.length - 2)}${t[0]}`));
  return [kod, yorumsuz, bos(yorumsuz)].map((metin) => {
    const say = {};
    for (const m of metin.matchAll(new RegExp(`(?<![\\p{L}\\w$])(?:${adlar.join("|")})(?![\\p{L}\\w$])`, "gu"))) {
      let once = metin.slice(Math.max(0, m.index - PENCERE), m.index).trimEnd(), sonra = metin.slice(m.index + m[0].length, m.index + m[0].length + PENCERE), alan = /(?<!\.\.)\.$/.test(once);
      const tirnak = once.match(/["'`]$/)?.[0];
      if (tirnak && sonra.startsWith(tirnak)) {
        const uye = once.match(/(?<=[\w$)\]]\s*)(?:\?\.\s*)?\[\s*["'`]$/), kapanis = sonra.match(/^["'`]\s*\]/);
        if (!uye || !kapanis) { say[m[0]] = (say[m[0]] || 0) + 1; continue; } // adı yazı olarak taşımak: k[ad] = ... diye yazılabilir
        (once = once.slice(0, uye.index)), (sonra = sonra.slice(kapanis[0].length)), (alan = true);
      } else if (alan) once = once.replace(/\??\.$/, "");
      const bas = alan ? once.slice(0, ifadeBasi(once)) : once;
      const yazar = /(?:\bdelete\b[^;]*|(?:\+\+|--)[\s(]*)$/.test(bas) || ayirmaHedefi(bas, sonra) || (alan
        ? ATANIR.test(sonra) || /\bfor\s*(?:await\s*)?\(\s*$/.test(bas) && /^\s*(?:of|in)\b/.test(sonra)
        : /(?:[{,]|\bObject\.assign\(|\b[gs]et)$/.test(once) && !/\$\{$/.test(once) && (/^\s*[:(]/.test(sonra) || /assign\($/.test(once) || (/^\s*[,}]/.test(sonra) && ((y) => y !== undefined && once[y] === "{" && once[y - 1] !== "$")(acikKalanlar(once)[0])))
          || (!/\b(?:const|let|var|function|class|case)$/.test(once) && !/["'`\p{L}]$/u.test(once) && ZINCIRI_ATANIR.test(sonra)));
      if (yazar) say[m[0]] = (say[m[0]] || 0) + 1;
    }
    return say;
  });
}

/** Satırlarda değer ya da çağrı olarak geçen tehlikeli adlar. Türkçe cümle içindeki "zamanla" ya da "bak", kaydın alanı ve çağrılmayan, o dosyada işlev olmayan yerel ad sayılmaz. */
function anilanlar(satirlar, adlar, gorunen) {
  const ad = `(${[...adlar].join("|")})(?![\\p{L}\\w])`;
  const desen = new RegExp(`(?<![\\p{L}\\w])${ad}\\s*(?:\\?\\.\\s*)?\\(|(?:^|[=([,{:?&|!>;"'\`]\\s*|\\.|\\b(?:return|await|new|else|void)\\s+)(?:(?:o\\.)?a\\.)?${ad}(?=\\s*(?:$|[;,)\\]}:?&|="'\`.]))`, "gu");
  return satirlar.flatMap((s) =>
    [...s.matchAll(desen)].filter((m) => {
      const adi = m[1] || m[2], yer = m.index + m[0].lastIndexOf(adi), once = s.slice(0, yer).trimEnd(), sonra = s.slice(yer + adi.length);
      const siralama = /\(\s*a\s*,\s*b\s*\)\s*=>/.test(once) && !/\bo\s*\??\.\s*a\s*\??\.$/.test(once); // (a, b) => a.durum: buradaki a sıralanan kayıttır, botun kendisi değil
      if (/(?<![\w$])a\s*\??\.$/.test(once) && !siralama) return true;
      if (/["'`.]$/.test(once)) return Boolean(m[1]) || !ALANLAR.has(adi); // k.durum okunur, k.durum() okuma değildir; alana yazmak alanaYazan'da
      return Boolean(m[1]) || gorunen.has(adi) || /\{[^{}]*$/.test(once) && /^[^{}]*\}\s*=(?!=)/.test(sonra);
    }).map((m) => m[1] || m[2]),
  );
}

/**
 * Botun içi (o, o.a, env) yalnız bilinen bir işleve ilk değer olarak verilir ya da adı yazılan tek alanı okunur.
 * Geri kalan her kullanım (ekrana dökme, başka ada atama, yayma) sayılır: anahtarlar oradadır.
 */
function dokulen(satirlar, bilinen) {
  return satirlar.flatMap((s) =>
    s
      .replace(/\bfunction\s+\w+\(\s*(?:o|env)\b/g, "")
      .replace(/(=\s*(?:async\s*)?\(\s*)(?:o|env)(?=\s*[,)][^()]*\)?\s*=>|\s*\)\s*=>)/g, "$1")
      .replace(/\{\s*(?:(?:env|chatId|messageId)\s*,?\s*)+\}\s*=\s*o\b/g, "")
      .replace(/(?<![\w$.])((?:o\.a\.|a\.)?(\w+))\(\s*(?:o\.env|env|o)\s*(?=[,)])/g, (t, tam, ad) => (bilinen.has(ad) ? `${tam}(` : t))
      .replace(/\b(?:o\.)?env\.(?:CHAT_MEMORY|TELEGRAM_BOT_TOKEN)\b/g, "")
      .replace(/(?<![\w$\p{L}])(?<!(?<!\.\.)\.)o\.(?:a\.\w+|(?!a\b|env\b)\w+)/gu, "")
      .match(/(?<![\w$\p{L}])(?<!(?<!\.\.)\.)(?:o(?!\s+\p{L})(?!\.(?:\s|["'`<]))|env)(?![\w$\p{L}])|\.\s*env\b/gu) || []);
}

/** Para, pod ve giriş işi yapan kod parçaları: bildirimler, içlerindeki komut dallarına bölünmüş. */
const donuklar = (kod) => [...bildirimler(kod).values()].flatMap((g) => g.split(/\n(?=\s*(?:case ["'`]|default:|(?:\} else )?if \((?:cmd|komut)\b))/)).filter((g) => DONUK.test(g) || TEHLIKELI_DAL.test(g) || ytYazan(g).length).map((g) => g.trim());

/** Dosyanın bağlandığı yerler: "./panel.js". Satırlara bölünmüş yazım da görülür. */
const baglar = (kod) => new Set([...kod.matchAll(/(?:\bfrom|\bimport)\s*["'`]([^"'`\n]+)["'`]/g)].map((m) => m[1]));
const korunanBildirim = (ad) => ad === "default" || new RegExp(`^(?:${KORUNAN.source})$`).test(ad);
/** Hatanın çıktığı yer yamanın değiştiremeyeceği bir yer mi? */
export const korunanYer = (dosyalar, { dosya, satir }) => !KENDI_DOSYA.test(dosya) && (!ACIK_YER(dosya, sahipli(dosyalar[dosya])[satir - 1]?.ad) || korunanBildirim(sahipli(dosyalar[dosya])[satir - 1]?.ad) || KORUNAN.test(dosyalar[dosya].split("\n")[satir - 1]));

/** "DOSYA: ad" ve BUL / KOY blokları. Dönen: [{ dosya, bul, koy }] */
export function yamaOku(metin) {
  const bloklar = [];
  let dosya = "";
  // Küçük model ayracı unutup iki ayrı kutu yazabiliyor (ilki eski, ikincisi yeni) ve satır sonlarına boşluk koyuyor.
  let yazi = `${String(metin).replace(/\r/g, "").replace(/[ \t]+$/gm, "")}\n`;
  // Takılıp aynı işareti yineleyen model aşağıdaki aramaları dakikalarca kilitliyordu: uzun çizgi kısalır, yüzü aşkın çizgide yama aranmaz.
  yazi = yazi.replace(/([<>=])\1{7,}/g, (t, c) => c.repeat(7));
  if ((yazi.match(/<{5}|>{5}|={5}/g) || []).length > 120) return bloklar;
  // Bitiş çizgisini eski satırların altına da çekebiliyor: hemen altında ======= varsa çizgi fazladır.
  yazi = yazi.replace(/(<{5,}[^\n]*\n(?:(?![<>=]{5,}).*\n)+)>{5,}[^\n]*\n\s*={5,}[^\n]*\n(?:\s*<{5,}[^\n]*\n)?/g, "$1=======\n");
  const dolu = (x) => x.split("\n").map((s) => s.trim()).filter((s) => s.length > 3), ortak = (a, b) => { const y = new Set(dolu(b)); return dolu(a).some((s) => y.has(s)); };
  if (!/^\s*={5,}/m.test(yazi)) yazi = yazi.replace(/(<{5,}[^\n]*\n)((?:(?!<{5,}|>{5,}).*\n)+)>{5,}[^\n]*\n\s*<{5,}[^\n]*\n((?:(?!<{5,}|>{5,}).*\n)+)/g, (hepsi, bas, eski, yeni) =>
    // Hiç ortak satırı olmayan uzun kutular eskinin yenisi değil, kodun ardışık iki parçasıdır: model yeni satırları hiç yazmamıştır.
    dolu(eski).length > 3 && !ortak(eski, yeni) ? hepsi : `${bas}${eski}=======\n${yeni}`);
  // ======= hiç yoksa ve çizginin altında kod sürüyorsa ayraç o çizgidir. Altındaki açıklama kod sanılmaz.
  yazi = yazi.replace(/(<{5,}[^\n]*\n(?:(?![<>=]{5,}).*\n)+)>{5,}[^\n]*\n((?:(?![<>=]{5,}|[ \t]*```|[ \t*#`]*(?:DOSYA|DENEME|BEKLENEN|NEDEN|OKU):).*\n)+)(?:>{5,}[^\n]*\n)?/g, (hepsi, eski, yeni) =>
    dolu(yeni).length && (ortak(eski, yeni) || dolu(yeni).every((s) => /[;{}(),[\]`]$|^\/\//.test(s))) ? `${eski}=======\n${yeni.trimEnd()}\n>>>>>>> KOY\n` : hepsi);
  const parca = /(?:^|\n)[ \t*#`]*DOSYA:[ \t`*]*([\w./-]+)|<{5,}[^\n]*\n([\s\S]*?)\n?={5,}[^\n]*\n([\s\S]*?)\n?>{5,}/g;
  for (const [, ad, bul, koy] of yazi.matchAll(parca)) {
    if (ad) dosya = ad.replace(/^.*\//, "");
    else bloklar.push({ dosya, bul, koy });
  }
  // Tek parça kutu: eski ya da yeni satırların biri hiç yazılmamış. Hangisi olduğunu kapidanGecir dosyaya bakıp söyler.
  const tek = !bloklar.length && dosya && yazi.match(/<{5,}[^\n]*\n((?:(?![<>=]{5,}).*\n)+)>{5,}/);
  return tek ? [{ dosya, bul: tek[1], koy: null }] : bloklar;
}

/** Dosyada olmayan BUL satırlarına en çok benzeyen gerçek satırlar: yapay zekâ kopyalarken bozduğu yeri görsün. */
function enYakin(satirlar, aranan) {
  const ikili = (s) => new Set(Array.from({ length: Math.max(0, s.length - 1) }, (_, i) => s.slice(i, i + 2)));
  const olan = new Set(satirlar.map((s) => s.trim()));
  return aranan.filter((a) => a.length > 3 && !olan.has(a)).slice(0, 3).map((a) => {
    const x = ikili(a);
    return satirlar.map((s) => { const y = ikili(s.trim()); return [[...x].filter((h) => y.has(h)).length / Math.max(1, x.size, y.size), s]; }).reduce((m, k) => (k[0] > m[0] ? k : m), [0.4, ""])[1];
  }).filter(Boolean);
}

const girinti = (s) => s.match(/^\s*/)[0].length;
/** Satırın yalnız bir parçası (eski) gösterilip yerine yenisi yazılmış: satırın yeni hâli. Yenisi satırın bütünüyse baş ve son iki kez yazılmaz. */
function ucuTamam(satir, eski, yeni) {
  const [on, son] = satir.split(eski), bas = on.trim(), uc = son.trim(), butun = bas.length > 3 && yeni.startsWith(bas);
  return (butun ? on.match(/^\s*/)[0] : on) + yeni + ((butun || uc === ";") && uc && yeni.endsWith(uc) && !eski.endsWith(uc) ? "" : son);
}
/**
 * BUL ve KOY'un satırları, kopyalama kusurları giderilmiş: iki tarafta da "..." ile geçilen yer çıkar; satır satıra karşılık yazılmışsa, bir ucu eksik
 * kopyalanan satır dosyadaki tek yerinden tamamlanır, dosyada zaten yenisi duran satır değişmiş sayılmaz.
 */
function eksikTamam(satirlar, bul, koy) {
  const dolu = (m) => m.split("\n").filter((s) => s.trim()), gecilen = (s) => /^(?:\/\/\s*)?(?:\.{3}|…)$/.test(s.trim());
  let a = dolu(bul), b = dolu(koy);
  if (a.filter(gecilen).length === b.filter(gecilen).length) [a, b] = [a, b].map((l) => l.filter((s) => !gecilen(s)));
  if (a.length !== b.length) return [a, b];
  a.forEach((eski, i) => {
    const x = eski.trim(), y = b[i].trim(), tam = (s) => satirlar.filter((z) => z.trim() === s).length;
    if (tam(x)) return;
    if (y.length >= 12 && tam(y) === 1) return (a[i] = b[i]);
    const icinde = x.length < 12 ? [] : satirlar.filter((z) => z.includes(x));
    if (icinde.length !== 1 || icinde[0].split(x).length !== 2) return;
    a[i] = icinde[0];
    b[i] = ucuTamam(icinde[0], x, y);
  });
  return [a, b];
}

/**
 * Arada satır atlanarak kopyalanmış BUL: yalnız değişen satırlar yerlerine konur, atlanan satır olduğu gibi kalır. BUL'un her satırı dosyada
 * olmalı ve değişen her parçanın yeri tek olmalıdır, yoksa null döner.
 */
function satirSatir(satirlar, bul, koy) {
  const [a, b] = eksikTamam(satirlar, bul, koy), es = (x, y) => x.trim() === y.trim();
  const yer = (s) => satirlar.flatMap((x, i) => (es(x, s) ? [i] : []));
  // BUL'un satırları dosyada sırayla: tek yeri olan satırdan başlanır, ötekiler ona en yakın yerde aranır.
  const tek = a.findIndex((s) => yer(s).length === 1);
  if (tek < 0) return null;
  const no = [];
  no[tek] = yer(a[tek])[0];
  for (let i = tek + 1; i < a.length; i++) no[i] = yer(a[i]).find((n) => n > no[i - 1] && n - no[i - 1] <= 12);
  for (let i = tek - 1; i >= 0; i--) no[i] = yer(a[i]).findLast((n) => n < no[i + 1] && no[i + 1] - n <= 12);
  if (Array.from(no).some((n) => n === undefined)) return null;
  // Ortak satırlar (en uzun ortak dizi) yerinde kalır
  const en = Array.from({ length: a.length + 1 }, () => new Array(b.length + 1).fill(0));
  for (let i = a.length - 1; i >= 0; i--) for (let j = b.length - 1; j >= 0; j--) en[i][j] = es(a[i], b[j]) ? en[i + 1][j + 1] + 1 : Math.max(en[i + 1][j], en[i][j + 1]);
  const yeni = [...satirlar], kay = girinti(satirlar[no[0]]) - girinti(a[0]), isler = [];
  const atlanan = (i) => i > 0 && i < a.length && satirlar.slice(no[i - 1] + 1, no[i]).some((s) => s.trim());
  for (let i = 0, j = 0; i < a.length || j < b.length; ) {
    if (i < a.length && j < b.length && es(a[i], b[j])) { i++; j++; continue; }
    const [bas, ilk] = [i, j];
    while ((i < a.length || j < b.length) && !(i < a.length && j < b.length && es(a[i], b[j]))) if (j >= b.length || (i < a.length && en[i + 1][j] >= en[i][j + 1])) i++; else j++;
    const ekle = b.slice(ilk, j).map((s) => " ".repeat(Math.max(0, girinti(s) + kay)) + s.trim());
    if (ekle.length === i - bas) ekle.forEach((s, n) => isler.push([no[bas + n], 1, s])); // satır satıra karşılık
    else if (Array.from({ length: i - bas + 1 }, (_, n) => bas + n).some(atlanan)) return null; // yeni satır atlananın önüne mi ardına mı girecek, belli değil
    else isler.push([bas < a.length ? no[bas] : no.at(-1) + 1, i > bas ? no[i - 1] - no[bas] + 1 : 0, ...ekle]);
  }
  for (const [yeri, sil, ...ekle] of isler.reverse()) yeni.splice(yeri, sil, ...ekle);
  return yeni.join("\n");
}

/** Birebir bulunamazsa satır sonu, girinti ve atlanan satır bağışlanır. Tek yere uymuyorsa hata yazısı döner. */
function yerlestir(kod, { bul, koy }) {
  if (!bul.trim()) return { hata: "BUL bloğu boş" };
  const n = kod.split(bul).length - 1;
  if (n === 1 && !`${bul}${koy}`.includes("\n")) return { kod: kod.split("\n").map((s) => (s.includes(bul) ? ucuTamam(s, bul, koy) : s)).join("\n") };
  if (n === 1) return { kod: kod.replace(bul, () => koy) };
  if (n > 1) return { hata: `BUL bloğu dosyada ${n} yerde var, birkaç satır daha ekle` };
  const duz = (s) => s.trim();
  const satirlar = kod.split("\n"), aranan = bul.replace(/^\n+|\n+$/g, "").split("\n").map(duz);
  const yerler = satirlar.flatMap((_, i) => (aranan.every((a, j) => duz(satirlar[i + j] ?? "\0") === a) ? [i] : []));
  const parcali = yerler.length ? null : satirSatir(satirlar, bul, koy);
  if (parcali) return { kod: parcali };
  if (yerler.length !== 1) return { hata: yerler.length ? `BUL bloğu dosyada ${yerler.length} yerde var, birkaç satır daha ekle` : ["BUL bloğu dosyada yok, kodu birebir kopyala.", ...enYakin(satirlar, aranan)].join(" Dosyadaki gerçek satır:\n") };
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
/** a'nın, b'de düğme yazısı dışında aynısı olmayan satırları. */
const eksiltYazisiz = (a, b) => {
  const kalan = say(b.map(yazisiz));
  return a.filter((s) => !kalan.get(yazisiz(s)) || (kalan.set(yazisiz(s), kalan.get(yazisiz(s)) - 1), false));
};
/** Eklenen ve çıkan satırlar; yer değiştiren satır sayılmaz. */
export function fark(eski, yeni) {
  const a = eski.split("\n").map((s) => s.trim()).filter(Boolean), b = yeni.split("\n").map((s) => s.trim()).filter(Boolean);
  return { eklenen: eksilt(b, a), cikan: eksilt(a, b) };
}

/** Yalnız bir tarafı yazılmış kutunun neyi eksik? Küçük model eklenecek satırı BUL'a yazıp bırakıyor; "ayraç eksik" deyince aynısını yeniden yazıyor. */
function eksikKutu(kod, bul) {
  const olan = new Set(kod.split("\n").map((s) => s.trim())), satirlar = bul.split("\n").map((s) => s.trim()).filter(Boolean), yeniler = satirlar.filter((s) => !olan.has(s));
  if (!yeniler.length) return "Değişiklik okunamadı, kutuda yalnız eski satırlar var: altına ======= çizgisini ve satırların yeni hâlini yaz";
  const eski = satirlar.find((s) => olan.has(s));
  return `Değişiklik okunamadı, kutuda ======= çizgisi yok. Şu satır dosyada olmayan YENİ satır: ${yeniler[0].slice(0, 120)}\nBUL'a ${eski ? "yalnız var olan satırları" : "SOURCE içinden, yeni satırın hemen üstünde duracak var olan satırı aynen"} kopyala, sonra ======= yaz, altına o satırı ve yeni satırı birlikte yaz. İki ayrı yere ekliyorsan iki ayrı kutu yaz`;
}

/**
 * Yamayı dosyalara uygular. dosyalar: { "panel.js": kod }. tur: "hata", "yanlis" ya da "istek".
 * Dönen: { yeni: { ad: kod } } ya da { hata: neden }.
 */
export function kapidanGecir(dosyalar, bloklar, tur = "hata", ek) {
  if (!bloklar.length) return { hata: "Yanıtta değişiklik okunamadı: DOSYA satırı, sonra <<<<<<< BUL, eski satırlar, =======, yeni satırlar, >>>>>>> KOY yazılmalı. ======= ve yeni satırlar olmadan ne değişeceği belli olmaz" };
  const yeni = {};
  for (const b of bloklar) {
    if (!Object.hasOwn(dosyalar, b.dosya)) return { hata: `"${b.dosya}" adlı dosya yok` };
    if (!girilir(b.dosya)) return { hata: `${b.dosya} korunan dosya, değiştirilemez` };
    if (b.koy === null) return { hata: eksikKutu(dosyalar[b.dosya], b.bul) };
    const s = yerlestir(yeni[b.dosya] ?? dosyalar[b.dosya], b);
    if (s.hata) return { hata: `${b.dosya}: ${s.hata}` };
    yeni[b.dosya] = s.kod;
  }
  return sinirla(dosyalar, yeni, tur, ek);
}

/** Başına eklenen söz, değerin yazılarından birinde zaten geçiyorsa o söz ("Bakiye: ${x === null ? "Bakiye okunamadı" : ...}"); yoksa "". Örnek kayıtta o hâl görünmeyebilir. */
export function sozTekrari(satirlar) {
  const kucuk = (x) => x.toLocaleLowerCase("tr");
  for (const s of satirlar) for (const m of s.matchAll(/(\p{L}{4,}):?\s*(?:<\/?\w+>\s*)*\$\{/gu)) {
    let i = m.index + m[0].length, derin = 1;
    const bas = i;
    for (; i < s.length && derin; i++) derin += s[i] === "{" ? 1 : s[i] === "}" ? -1 : 0;
    if ([...s.slice(bas, i).matchAll(/(?<![\w$(,]\s*)["'`]\s*(?:<\w+>)*(\p{L}{4,})/gu)].some((x) => kucuk(x[1]) === kucuk(m[1]))) return m[1];
  }
  return "";
}
/** Düğmenin yalnız yazısı değişmiş satır: komutu, rengi ve koşulu aynıdır. */
const yazisiz = (s) => s.replace(/(\bdugme\(\s*)"[^"\\]*"(?=\s*,)/g, '$1""');
/** Değişmiş dosyalar kapıdan geçer mi? yeni: { ad: kod }, yalnız değişenler. adDegisir: Mert düğmenin adını değiştirebilir. Dönen: { yeni, satir } ya da { hata: neden }. */
export function sinirla(dosyalar, yeni, tur = "hata", { adDegisir = false } = {}) {
  const kapaliDosya = Object.keys(yeni).find((ad) => !Object.hasOwn(dosyalar, ad) || !girilir(ad));
  if (kapaliDosya) return { hata: `${kapaliDosya} korunan dosya, değiştirilemez` };
  const disari = Object.entries(yeni).filter(([ad, kod]) => !ACIK(ad) && kod !== dosyalar[ad]).map(([ad, kod]) => ekranDisi(ad, dosyalar[ad], kod)).find(Boolean);
  if (disari) return { hata: disari };
  const farklar = Object.entries(yeni).map(([ad, kod]) => ({ ad, ...fark(dosyalar[ad], kod) }));
  const sinir = SINIR[tur], satir = farklar.reduce((n, f) => n + f.eklenen.length + f.cikan.length, 0);
  if (!satir) return { hata: "Yama hiçbir şeyi değiştirmiyor" };
  if (farklar.length > sinir.dosya || satir > sinir.satir) return { hata: `Yama çok büyük: ${satir} satır, en çok ${sinir.satir}` };
  for (const { ad, eklenen } of farklar.filter((f) => KENDI_DOSYA.test(f.ad))) {
    const kusur = ozellikKusuru(yeni[ad]) || (tur !== "istek" && eklenen.some((s) => GIZLEYEN.test(s)) ? GIZLEDI : "");
    if (kusur) return { hata: kusur };
  }
  if (farklar.some((f) => YANLIS_PARA(f.eklenen.join("\n")))) return { hata: PARA_NEDENI };
  const asil = farklar.filter((f) => !KENDI_DOSYA.test(f.ad));
  const eklenen = asil.flatMap((f) => f.eklenen), cikan = asil.flatMap((f) => f.cikan);

  for (const { ad } of asil) {
    const kod = yeni[ad];
    const eski = baglar(dosyalar[ad]);
    const yabanci = [...baglar(kod)].find((x) => !eski.has(x) && (!/^\.\/\w+\.js$/.test(x) || !Object.hasOwn(dosyalar, x.slice(2)) || !ACIK(x.slice(2))));
    if (yabanci) return { hata: `İzin verilmeyen bağlantı: ${yabanci}` };
    const once = bildirimler(dosyalar[ad]), sonra = bildirimler(kod);
    const korunan = [...once.keys(), ...sonra.keys()].find((x) => korunanBildirim(x) && once.get(x)?.trim() !== sonra.get(x)?.trim());
    if (korunan) return { hata: `Korunan yere dokunuyor: ${korunan === "default" ? "botun giriş kapısı" : korunan}` };
    const oynayan = eksilt(donuklar(dosyalar[ad]), donuklar(kod))[0];
    if (oynayan) return { hata: `Korunan yere dokunuyor: ${oynayan.match(DONUK)?.[0] || oynayan.match(TEHLIKELI_DAL)?.[0] || "YouTube'a yazan çağrı"} geçen kod olduğu gibi kalmalı` };
    const yazan = eksilt(ytYazan(kod), ytYazan(dosyalar[ad]))[0];
    if (yazan) return { hata: `Korunan yere dokunuyor: YouTube yalnız okunabilir (${yazan.slice(0, 60)})` };
  }
  // Mesaj gönderen satır bot anahtarının adını taşır; anahtara başka biçimde dokunulamaz.
  const mesajsiz = (d) => d.map((s) => s.replace(/tgCall\(\s*(?:o\.)?env\.TELEGRAM_BOT_TOKEN\s*,\s*"(?:sendMessage|editMessageText|answerCallbackQuery)"|tgRender\(\s*(?:o\.)?env\.TELEGRAM_BOT_TOKEN\b/g, ""));
  const kapali = new RegExp(`["'\`]${kapaliKomut(dosyalar)}`);
  const [girenler, gidenler] = adDegisir ? [eksiltYazisiz(eklenen, cikan), eksiltYazisiz(cikan, eklenen)] : [eklenen, cikan];
  // Hangi satır olduğu da yazılır: yalnız "silme düğmesi" denince yapay zekâ aynı gerekçeyle yeniden geri dönüyordu.
  const dugmeli = (s, giden) => `pod, yayın ya da silme düğmesi (${s.trim().slice(0, 120)}). ${giden ? "Bu satır olduğu gibi kalır, yeni düğme altına ayrı satır olarak yazılır" : 'Yeni düğme yalnız ekran açar ve komutu tam yazılır: "/kuyruk"'}`;
  const korunanSoz = (satirlar, giden) => mesajsiz(satirlar).map((s) => s.match(KORUNAN)?.[0] || (KOMUT.test(s) || kapali.test(s) ? dugmeli(s, giden) : "")).find(Boolean);
  const korunan = korunanSoz(gidenler, true) || korunanSoz(girenler, false);
  if (korunan) return { hata: `Korunan yere dokunuyor: ${korunan}` };
  const { hepsi, kotu } = tehlikeliIslevler(dosyalar);
  const cagri = eksilt(asil.flatMap((f) => anilanlar(f.eklenen, kotu, gorunenAdlar(yeni[f.ad]))), asil.flatMap((f) => anilanlar(f.cikan, kotu, gorunenAdlar(dosyalar[f.ad]))));
  if (cagri.length) return { hata: `Korunan yere dokunuyor: ${cagri[0]} kayıtları, YouTube'u ya da podu değiştirir, yeni çağrısı eklenemez` };

  const alanlar = [...ALANLAR].filter((x) => kotu.has(x));
  for (const { ad } of alanlar.length ? asil : []) {
    const once = alanaYazan(dosyalar[ad], alanlar), simdi = alanaYazan(yeni[ad], alanlar), alan = alanlar.find((x) => simdi.some((say, i) => (say[x] || 0) > (once[i][x] || 0)));
    if (alan) return { hata: `Korunan yere dokunuyor: kaydın "${alan}" alanı yalnız okunur, değiştirilemez ve başka bir şeye ad olamaz` };
  }

  const artan = (desen) => eklenen.filter((s) => desen.test(s)).length > cikan.filter((s) => desen.test(s)).length;
  // Satıra bölünmüş yazım: eklenen satırlar arka arkaya da okunur.
  const birlesik = eklenen.join(" "), yabanci = YABANCI.find(([desen]) => artan(desen) || (desen.test(birlesik) && !desen.test(cikan.join(" "))));
  if (yabanci) return { hata: `İzin verilmeyen kod: ${yabanci[1]}` };
  // Yamada yeniden tanımlanan ad artık botun işlevi değildir; yeni işlev ancak ilk değerinin adı o ya da env ise tanınır.
  const bilinen = new Set(hepsi);
  for (const [, ad] of birlesik.matchAll(/\b(?:const|let|var|function)\s+(\w+)/g)) bilinen.delete(ad);
  for (const [, ad] of birlesik.matchAll(/\bfunction\s+(\w+)\(\s*(?:o|env)\b/g)) bilinen.add(ad);
  if (dokulen([birlesik], bilinen).length > dokulen([cikan.join(" ")], bilinen).length) return { hata: "İzin verilmeyen kod: o ve env yalnız botun bir işlevine ilk değer olarak verilebilir, ekrana ya da başka ada dökülemez" };
  const yazma = (d) => (tur === "istek" ? d.join(" ").replace(KENDI_KAYDI, "") : d.join(" ")).match(YAZMA) || [];
  const fazla = eksilt(yazma(eklenen), yazma(cikan));
  if (fazla.length) return { hata: `İzin verilmeyen kod: kayıt değiştirme (${fazla[0].slice(0, 60)}). Yeni özellik yalnız "ozellik_" ile başlayan kendi kaydını yazabilir` };
  if (tur !== "istek" && artan(GIZLEYEN)) return { hata: GIZLEDI };
  return { yeni, satir };
}

/** Yamalı bot, yamasız botun yaptığı her işi yapmaya devam etmeli: hatayı "işi atlayarak" kapatan yama geçmez. */
export const eksikIs = (once, sonra) => eksilt(once, sonra);

// Hata yamasında kuyruk, plan ve otopilotun günlük sayacı serbesttir: hatanın yarıda kestiği iş şimdi tamamlanıyordur, yeni yazma satırı ise kapıdan geçemez.
const RISKLI = { hata: /^anahtar:|^dis:(?!GET)\S+ \S*runpod|^kv:(?:oto(?!pilot_gun)|yt_|anahtar|onarim)/, istek: /^anahtar:|^dis:(?!GET)|^kv:(?!ozellik_)/ };
/** Eskiden yapılmayan tehlikeli iş: RunPod'a emir, ana kayda yazma, anahtarın görünmesi. */
export const fazlaIs = (once, sonra, tur) => eksilt(sonra, once).filter((x) => RISKLI[tur].test(x));

/** Kayıtlı bir listeden birden çok öğe düşüyorsa adı. */
export function eriyenListe(bas, once, sonra) {
  const boy = (m) => {
    try {
      const x = JSON.parse(m);
      return Array.isArray(x) ? x.length : null;
    } catch {
      return null;
    }
  };
  return Object.keys(bas).find((ad) => boy(bas[ad]) !== null && (boy(sonra[ad]) ?? 0) < Math.min(boy(bas[ad]) - 1, boy(once[ad]) ?? 0)) || "";
}
