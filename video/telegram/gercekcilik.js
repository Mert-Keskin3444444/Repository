/**
 * Gerçekçi tarzda boya gibi duran sözler. Mert (29 Aralık): "ortam, yüz, ten, görünüş çizgi film kalitesinde".
 *
 * Kare modeli sözü olduğu gibi boyar: "blazing orange sky" düz turuncu bir duvar, "half of his face in shadow" ortadan ikiye bölünmüş
 * simsiyah bir yüz çizdi (Susuz Göçebe). Yazara kural söylenir, kaçanı burası düzeltir. Çizilen görünümlere dokunulmaz.
 */
import { K, tembel } from "./tembel.js";
const RENK = "(?:red|crimson|scarlet|orange|amber|copper|yellow|gold(?:en)?|green|emerald|lime|teal|turquoise|cyan|blue|cobalt|purple|violet|magenta|pink|coral)";
const BOYA = "(?:blazing|fiery|vivid|vibrant|neon|electric|lurid|flaming|garish|dazzling|(?:(?:highly|richly|deeply)[ -])?saturated)";
const TON = "(?:deep|pale|dark|bright|light|soft|rich|dusty|dull|burnt|blood|rose|hot|faint|warm|burning|glowing|molten|brilliant|intense|luminous)";
// "Neon green pharmacy sign" gerçekten ışıklı tabeladır.
const BOYA_SOZU = tembel(() => new RegExp(`\\b(?:(an?)\\s+)?${BOYA}(?:(?:\\s*,\\s*|\\s+and\\s+|\\s+)${BOYA})*(?:\\s*,\\s*|[\\s-]+)(?=((?:${TON}[\\s-]+)?${RENK})\\b(?!(?:[\\s-]+[\\w-]+){0,2}\\s+(?:signs?|lights?|tubes?|lamps?|letters|glow)\\b))(\\w)`, "gi"));
const tanim = (bir, ad) => (bir ? `${bir[0]}${/^[aeiou]/i.test(ad) ? "n" : ""} ` : "");
/** "Vivid red wool scarf" düz boya gibi çizilir: rengin adı kalır, abartısı düşer. */
export const boyasiz = (metin) => (typeof metin === "string" ? metin.replace(BOYA_SOZU, (m, bir, ad, harf) => tanim(bir, ad) + (!bir && /^[A-Z]/.test(m) ? harf.toUpperCase() : harf)) : metin);

// "A single glowing violet pin on her collar": hemşirenin iğnesi hastanede lamba gibi yanar. Işıklı olması gereken eşya (fener, LED, kolye taşı) kalır.
const PARLAYAN_GIYSI = tembel(() => new RegExp(`\\b(?:glowing|luminous|luminescent|shimmering|iridescent|radiant)\\s+(?=(?:${TON}[\\s-]+)?${RENK}\\s+(?:[\\w-]+\\s+){0,2}(?:pin|brooch|button|badge|patch|ribbon|thread|stripe|scarf|shawl|belt|sash|bow|cuff|collar|hat|cap|beanie|gloves?|jacket|coat|vest|shirt|dress|boots?|shoes?|socks?)\\b)`, "gi"));
const PARLAK_KONU = K.iu`parla|ışıl|ışık|sihir|büyü|fosfor`;
const YUZ_YANI = "(?:hal(?:f|ves)|sides?|cheeks?|face|head|features|profile|rest|part(?:ly|ially)?|eyes?|jaw)";
const KOYU = "(?:(?:deep|dark|full|heavy|hard|harsh|black|pitch|inky|total|complete|dense|thick|near|stark|sharp|cold)[\\s-]+)*(?:shadows?|darkness|blackness|shade)\\b";
const YUZ_GOLGESI = tembel(() => new RegExp(`(\\b${YUZ_YANI}\\b[^.,;]{0,40}?\\bin\\s+)${KOYU}(?!\\s+(?:of|under|beneath|behind)\\b)`, "gi"));
/** Yüzün yarısını simsiyah bırakan ışık: yönü kalır, gölgedeki yan da görünür ("open shade" fotoğrafçının yumuşak gölgesidir). */
export const yumusakGolge = (metin) => (typeof metin === "string" ? metin.replace(YUZ_GOLGESI, "$1soft open shade").replace(/\bhalf-lit (?=face|head|profile)/gi, "softly lit ") : metin);

const GOK = "(?:sky|skies)";
const HER_RENK = `(?:${RENK}|indigo|gr[ae]y|black|white|silver|navy)`;
const GOK_BOYASI = K.i`\b(?:red|crimson|scarlet|orange|amber|copper|yellow|gold(?:en)?|green|emerald|lime|teal|turquoise|purple|violet|magenta|pink|coral)\b`;
const GOK_SIFATI = `(?:${TON}|${BOYA}|bruised|smoky|dramatic|muted|hazy|stormy)[\\s-]+`;
const GOK_DIZISI = `(?:${GOK_SIFATI})*${HER_RENK}(?:(?:\\s*,\\s*(?:and\\s+)?|\\s+and\\s+|[\\s-]+)(?:${GOK_SIFATI})*${HER_RENK})*`;
const ONDEKI = tembel(() => new RegExp(`\\b(?:(an?)\\s+)?(${GOK_DIZISI})((?:\\s+(?!(?:and|or|of|in|on|with|under)\\b)[a-z-]+){0,2}?)\\s+(${GOK})\\b`, "gi"));
const FIIL = "(?:is|are|glows?|burns?|blazes?|turns?|hangs)";
const BAG = `(?:now|all|with|in|an?|the|hints?|streaks?|bands?|shades?|of|tinged|tinted|streaked|painted|washed|stained|lit|ablaze|awash|aglow|alight|glowing|burning|${TON}|${BOYA})`;
const ARDINDAN = tembel(() => new RegExp(`\\b(${GOK})(\\s+(?:overhead|above(?!\\s+(?:the|an?|his|her|its)\\b)))?(?:,(?=\\s+(?:now\\s+)?(?:tinged|tinted|streaked|painted|washed|stained|lit|ablaze|glowing|burning)\\b))?((?:\\s+(?:${FIIL}|${BAG}))+)\\s+(${GOK_DIZISI})(?:\\s+(?:light|glow|haze|hues?|tones?|blaze))?(?![^.,;]*\\bhorizon\\b)(?=\\s*(?:[,.;!]|$)|\\s+(?:at|over|and|as|behind|in|with|while|above|during|near)\\b)`, "gi"));
const DOLDURAN = tembel(() => new RegExp(`\\b(?:the\\s+)?(${GOK_DIZISI})\\s+(?:light|glow|hues?|tones?|streaks?|clouds)\\s+(?:fills?|paints?|streaks?|wash(?:es)?|floods?|lights?|covers?)\\s+the\\s+(${GOK})\\b`, "gi"));
const ALCAK_GUNES = K.i`\b(?:sunset|sundown|sunrise|daybreak|dusk|dawn|twilight|golden hour|late[- ]afternoon|early morning|evening)\b`;
const KAPALI = K.i`\b(?:overcast|storm(?:s|y|ing)?|rain(?:s|y|ing|fall)?|thunder\w*|downpour|heavy (?:grey |gray |dark )?clouds|snow(?:s|y|ing|fall)?|blizzard|fogg?y?)\b`;
const GECE = K.i`\b(?:night|midnight|moonlight|moonlit|starlit|starry)\b`;
// "Gün batımında" yalnız vakittir, ufuktaki parıltı onu karşılar; göğün rengini Mert kendisi söylediyse kalır.
const TR_RENK = "(?:kızıl|kırmızı|kıpkırmızı|mor|pembe|turuncu|yeşil|sarı|altın(?!da)|(?:alev|ateş|kan)(?!\\p{L}))";
const TR_GOK = "(?:gök(?!kuşağı|delen)|bulut|ufuk|ufk|gün ?bat)";
const GOK_ISTEGI = tembel(() => new RegExp(`gökkuşağı|kuzey ışı|(?<!\\p{L})${TR_RENK}(?:\\s+\\p{L}+)?\\s+${TR_GOK}|${TR_GOK}\\p{L}*(?<![dt][ae]n?|ken)\\s+(?:\\p{L}+\\s+)?${TR_RENK}(?!\\p{L}{3})|\\b(?:${RENK})\\s+sky\\b`, "iu"));
export const gokIstendi = (istenen) => GOK_ISTEGI.test(istenen);
// Göğün gerçekten boyandığı dünya: kızıl gezegen, kum fırtınası, yangın, kuzey ışığı. Orada yalnız abartı sözü düşer.
const BOYALI_DUNYA = K.i`\b(?:mars|martian|planet|alien|moon base|aurora|northern lights|volcan\w*|lava|wildfire|burning (?:city|forest|building)|sand ?storm|dust ?storm|haboob|eclipse|nebula|underwater)\b`;
const UFUK = K.gi` with an? (?:[\w-]+ ){0,3}(?:glow|haze) (?:low )?(?:on|near|along|at|above) the horizon`;
/** Dünya tarifindeki göğü gerçek fotoğraftaki gibi yazar: gündüz soluk mavi ve puslu, renk yalnız alçak güneşte ve ufka yakın. */
export const gercekGok = (dunya) => {
  if (typeof dunya !== "string" || BOYALI_DUNYA.test(dunya)) return dunya;
  const kapali = KAPALI.test(dunya), alcak = !kapali && ALCAK_GUNES.test(dunya), gece = !ALCAK_GUNES.test(dunya) && GECE.test(dunya);
  // "Purple sky, warm orange light on the horizon": ufkun ışığı zaten yazılıysa ikinci renk eklenmez.
  const ufukIsikli = /\b(?:glow|light|haze|band|streaks?)\s+(?:low\s+)?(?:on|near|along|at|above) the horizon\b/i.test(dunya);
  const parilti = (renk) => ufukIsikli ? "" : ` with a soft ${/orange|red|crimson|scarlet|amber|copper|coral/i.test(renk) ? "orange" : /gold|yellow/i.test(renk) ? "golden" : "pink"} glow on the horizon`;
  const renk = gece ? "dark blue" : kapali ? "muted grey" : alcak ? "pale" : "pale hazy blue";
  return dunya
    .replace(DOLDURAN, (m, dizi, gok) => (GOK_BOYASI.test(dizi) ? `${/^[A-Z]/.test(m) ? "The" : "the"} ${gok} is ${renk}${alcak ? parilti(dizi) : ""}` : m))
    .replace(ONDEKI, (m, bir, dizi, ara, gok) => (GOK_BOYASI.test(dizi) ? `${tanim(bir, renk)}${renk}${ara} ${gok}${alcak ? parilti(dizi) : ""}` : m))
    .replace(ARDINDAN, (m, gok, yon = "", bag, dizi) => {
      if (!GOK_BOYASI.test(dizi)) return m;
      const fiil = new RegExp(`\\b${FIIL}\\b`, "i").test(bag) ? (gok === "skies" ? " are" : " is") : ",";
      return `${gok}${yon}${fiil} ${renk}${alcak ? parilti(dizi) : ""}`;
    });
};
/** Sahne göğe renk yazamaz; ufuktaki parıltı yalnız dünya tarifindedir. */
// "Against the purple horizon": ufkun boyası da düşer, ışığı vakit zaten söylüyor.
const BOYALI_UFUK = tembel(() => new RegExp(`\\b(?:(an?)\\s+)?(${GOK_DIZISI})\\s+(?=horizon\\b)`, "gi"));
export const sadeUfuk = (metin, dunya = "") => (typeof metin === "string" && !BOYALI_DUNYA.test(dunya) ? metin.replace(BOYALI_UFUK, (m, bir, dizi) => (GOK_BOYASI.test(dizi) ? (bir ? `${bir[0]} ` : "") : m)) : metin);
export const ufuksuz = (dunya) => dunya.replace(UFUK, "");

/** Görüntü yazarının isteğindeki üç söz; çizilen görünümde ve tanıtımda eskisi kalır. */
export const gercekciMi = (stil) => stil?.grup === "gercek";
/** Rengi de gerçek olan tarz: neon şehrin göğü ve yağmurluğu parlak olabilir, siyah beyaz filmde renk zaten yazılmaz. */
export const gercekRenkli = (stil) => gercekciMi(stil) && !stil.tekTon && !/\bneon\b/i.test(stil.gorsel || "");
// Kahramanı uzaktan ayıran parça. Model tek örneği kopyalıyor: istekte yalnız atkı yazınca iki filmin ikisinde kahraman mavi atkılı çıktı, çölde de çıkardı.
// Örnek konuya göre döner, hep iki seçenek verilir ki yerin iklimine ve işe uyan seçilsin. Aynı konuda hep aynıdır.
const AYIRT_EDEN = ["yelek/atkı", "bere/önlük", "şapka/yelek", "mont/atkı", "önlük/şapka"]; // kemer, askı ve omuz çantası her sahnede başka biçim alıyor, elindeki eşyaya geçiyordu (31 Aralık)
export const ayirtEden = (konu) => AYIRT_EDEN[[...String(konu || "")].reduce((t, h) => (t * 31 + h.codePointAt(0)) % 9973, 7) % AYIRT_EDEN.length];
export const giysiRengi = (stil) =>
  gercekRenkli(stil)
    ? 'TEK ayırt edici renk olsun, gerçek kumaş boyası gibi ("[brick red] wool"; vivid, neon yazma)'
    : stil?.tekTon
    ? 'TEK ayırt edici ton ya da desen olsun ("pale striped"; renk adı yazma)'
    : "TEK doygun renk olsun";
export const gokMaddesi = (stil) =>
  gercekRenkli(stil)
    ? "göğün gerçek rengi (gündüz soluk mavi ya da gri; sıcak renk yalnız batımda, ufukta)"
    : "gökyüzünün rengi";
export const yuzIsigi = (stil) =>
  gercekciMi(stil)
    ? 'yandan yumuşakça vurur, yüzün öteki yanı da açıkça seçilir ("the shaded side of [his] face still softly lit")'
    : "yandan ya da arkadan vurur, yüzün bir yanı gölgede kalır";

// Metro tünelinde "pitch black sky visible through a distant vent" yazılınca tavanda gök deliği çiziliyor. Ağzı ya da çıkışı anılan yer kalır.
const YERALTI = K.i`\b(?:tunnels?|underground|caves?|caverns?|sewers?|mine ?shaft|coal mine|subway|metro|basement|cellar|bunker|catacombs?|crypt)\b`;
const YERUSTU = K.i`\b(?:mouth|entrance|exit|opening|skylight|hatch|above ground|outside|hill\w*|mountain\w*|cliffs?|beach|valley|street)\b`;
export const yeraltiGok = (dunya) => {
  const c = String(dunya).split(/(?<=\.)\s+/);
  if (!YERALTI.test(c[0]) || YERUSTU.test(dunya) || !/\bsk(?:y|ies)\b/i.test(dunya)) return dunya;
  return c.map((x) => {
    const kalan = x.replace(/\.$/, "").split(/,\s+/).filter((y) => !/\bsk(?:y|ies)\b/i.test(y)).join(", ").replace(/^and\s+/i, "");
    return kalan ? kalan[0].toUpperCase() + kalan.slice(1) + (x.endsWith(".") ? "." : "") : "";
  }).filter(Boolean).join(" ").replace(/\.$/, (n) => (String(dunya).endsWith(".") ? n : ""));
};
// "Interior of a dark stone archway ..., the exit lies on the left. The sky is a dim twilight grey" (106. deneme): kapalı yerde gök tavana çizilir. Çıkışı anılan yerde gök o çıkıştan görünür.
const KAPALI_YER = K.i`^Interior\s+of\b`, GOK_OZNE = K.i`(^|[.;,]\s+)(the\s+sky)(?=\s+(?:is|has|glows|remains|stays)\b)`;
const ACIK_TAVAN = K.i`\b(?:roofless|open[- ](?:air|roof(?:ed)?|top(?:ped)?)|collapsed|broken\s+(?:roof|ceiling)|gaps?|cracks?|holes?|slits?|skylight|windows?|through|outside|beyond|glass|transparent|courtyard|stadium|arena)\b`;
export const cikistakiGok = (dunya) => {
  const d = String(dunya || ""), yer = d.match(/\bthe\s+(?:[\w-]+\s+)?(exit|entrance|opening|doorway|mouth)\s+(?:lies|is|stands|sits|opens|waits)\b/i)?.[1];
  return !yer || !KAPALI_YER.test(d) || ACIK_TAVAN.test(d) ? d : d.replace(GOK_OZNE, (_, bas, gok) => `${bas}${gok} beyond the ${yer.toLowerCase()}`);
};
// Tarzın değişmez cümlesindeki güneş kar fırtınasında, gecede ve tünelde öteki sözlerle çelişiyor; "window and fire light" kırda pencere çizdiriyor.
const ACIK_HAVA = K.i`\b(?:clear (?:[\w-]+ )?sk(?:y|ies)|sunny|sunlit|sunlight|bright sun|blue sk(?:y|ies))\b`;
const GENIS_MANZARA = K.i`,\s*sweeping natural landscape\b`; // taş odanın ya da mağaranın içinde geçen filmde duvarın yerine vadi açar
// "Narrow cobbled street in an ancient city" dünyasında "sweeping natural landscape" sokağın yerine vadi ister: denemenin macerası hep eski kentte geçer (31 Aralık).
const KENT = K.i`\b(?:streets?|alley\w*|square|plaza|market(?:place)?|bazaar|courtyard|town|city|cit(?:y|adel)\s+(?:gate|wall)s?)\b`, KIR_SOZU = K.i`\b(?:valleys?|mountains?|cliffs?|forests?|seas?|ocean|coast\w*|shore|deserts?|hills?|hillside|canyon|lake|river|fields?|steppe|plains?|jungle)\b`;
const TARZ_GUNESI = K.i`(,\s*)(?:[\w-]+\s+){0,3}sunlight\b`, OCAK_ISIGI = K.i`\bnatural window and fire light\b`;
// "A heavy grey sky with driving rain ... Dim, cool natural light" altında duygu tarzının "soft warm light" sözü: yüz sıcak, deniz soğuk ışıkta çizilir.
// Dışarıda, kapalı gökte ve sıcak bir ışık kaynağı anılmıyorsa tarz da göğün ışığına uyar.
// "A dark pine forest, blue sky above" kapalı gök değildir (denetim, #831): koyuluk göğün kendi sıfatı olmalı.
const SERT_GOK = K.i`\b(?:storm\w*|torrential|driving rain|heavy rain|blizzard|overcast|(?:heavy|leaden|slate|charcoal|bruised|dark)(?:[\s,-]+(?:and|heavy|leaden|slate|charcoal|bruised|dark|low|grey|gray|black|blue|purple|cloudy|clouded|rainy|winter|evening|morning|cold|steel|iron))*[\s,-]+sky|sky\s+(?:(?:is|hangs?|looms?|turns?|grows?|an?|low|low and|thick and|thick|deep|very)[\s,]+){0,4}(?:heavy|leaden|slate|bruised|dark))\b`;
const ACIK_GOK = K.i`\bclear (?:[\w-]+ )?sk(?:y|ies)\b|(?<!\b(?:dark|slate|steel|charcoal|grey|gray|leaden)[\s-])\bblue sk(?:y|ies)\b|\bsunny\b`;
const SICAK_KAYNAK = K.i`\b(?:warm\w*|amber|golden|orange|sunset|sunrise|sun|sunlight|sunlit|fire(?:s|light|lit|place|places)?|flames?|embers?|candle(?:s|light|lit)?|lanterns?|lamp(?:s|light|lit)?|torch(?:es|light|lit)?|sunshine|hearth|furnace|forge|lights)\b`, TARZ_SICAK = K.i`(,\s*soft )warm(?= light\b)`;
// "Pale grey morning sky ... a muted blue-grey color palette" altında da (31 Aralık, 76. deneme): soğuk renkli dünyada yüze sıcak ışık vurmaz.
const SOGUK_ISIK = K.i`\b(?:cool|cold|bluish|blue(?:-gr[ae]y)?|gr[ae]y-blue)(?:[- ]toned)?,?\s+(?:(?:natural|moody|dim|diffused|misty|desaturated|muted|subdued)\s+)?(?:colou?r\s+)?(?:light(?!\s+(?:breeze|wind|rain|mist|snow))|palette|tones|atmosphere)\b`;
// "Pale grey sky, overcast weather ... Warm natural sunlight filters through the clouds" (95. deneme): yazar tarzın güneşini kapalı göğe kopyalıyor, aynı karede iki ayrı ışık istenir.
// Işık göğe uyar. Bulutun aralığından süzülen ışın, gün batımı ve açık gök yerinde kalır.
const GRI_GOK = K.i`\bovercast\b|\b(?:pale|flat|dull|leaden|uniform|heavy|solid)?[\s,]*gr[ae]y(?:ish)?\s+(?:(?:morning|winter|autumn|afternoon|cloudy)\s+)?sky\b|\bsky\s+(?:is|hangs?|remains)\s+(?:an?\s+)?(?:(?:pale|flat|dull|heavy|low|solid|soft)[,\s]+)*gr[ae]y\b`;
const GOKTE_ARALIK = K.i`\b(?:gaps?|breaks?|breaking|parting|parted|patch(?:es|y)?|rays?|shafts?|beams?|sunset|sunrise|dawn|dusk|golden\s+hour|partly|partially|clear|blue|sunny)\b`;
const KOPYA_GUNES = K.gi`\b(w)arm\s+(?:natural\s+|bright\s+|golden\s+)?sunlight\b`;
// "Overcast pale gray sky ... muted earthy colors with natural window light" değirmenin avlusunda (124. deneme): tarzın sözü açık havaya kopyalanınca avluya pencere ışığı istenir, tarz cümlesi de orayı oda sanır.
const PENCERE_ISIGI = K.gi`,?\s+(?:(?:with|in|under|and|by)\s+)?(?:(?:soft|natural|warm|dim|pale|gentle)\s+)*window(?:\s+and\s+fire)?\s+light(?:ing)?\b`, GOK_GORUNUR = K.i`\bsk(?:y|ies)\b`;
export const penceresiz = (dunya) => (typeof dunya !== "string" || KAPALI_YER.test(dunya) || !GOK_GORUNUR.test(dunya) || /\bwindows?\b/i.test(dunya.replace(PENCERE_ISIGI, "")) ? dunya : dunya.replace(PENCERE_ISIGI, ""));
export const kapaliGok = (dunya) => GRI_GOK.test(dunya) && !GOKTE_ARALIK.test(dunya) && !/^interior\b/i.test(dunya);
export const gunessiz = (metin) => String(metin).replace(KOPYA_GUNES, (_, w) => `${w === "W" ? "S" : "s"}oft grey daylight`);
// Kapalı gri gökte sahnenin "softly lit by the sun", "Soft sunlight illuminates" sözü de göğe uyar (103. deneme). Güneşin açtığını söyleyen sahne kalır.
const GUNES_ACAR = K.i`\b(?:sun(?:light)?|sky|clouds?)\s+(?:\w+ly\s+)?(?:shines?|breaks?|bursts?|rises?|emerges?|appears?|returns?|comes?|clears?|parts?|opens?)\b|\b(?:sunset|sunrise|first\s+(?:ray|light))\b`;
export const gunessizSahne = (metin) => (GUNES_ACAR.test(metin) ? metin : String(metin).replace(/\blit\s+by\s+the\s+(?:\w+\s+)?sun(?:light)?\b(?!-)/gi, "lit by the grey daylight").replace(/\b(?:(s)oft|warm|bright|golden|gentle|pale|natural)\s+(?:natural\s+|golden\s+|warm\s+)?sunlight\b/gi, (m) => (/^[A-Z]/.test(m) ? "Soft daylight" : "soft daylight")).replace(/\b([Tt])he\s+sunlight\b/g, "$1he daylight"));
// Tarzın değişmez cümlesi odanın içine de "wet reflective streets", "light rain", "wide dusty landscape", "drifting mist" yazıyordu; göçebenin çölüne de "water detail" (canlı 8j963kz3): modelin
// gözünde bunlar sahnenin eşyasıdır, odaya sokak ve yağmur çizilir.
const DIS_SOZU = K.gi`,\s*(?:wet\s+(?:reflective\s+)?streets|light\s+rain|wide\s+dusty\s+landscape|sweeping\s+natural\s+scale|drifting\s+mist)\b`;
const SU_VAR = K.i`(?<!mirage\s+of\s+)\b(?:water\w*|seas?|ocean|rivers?|lakes?|streams?|ponds?|waves?|shores?|coast\w*|beach|reef|swamp|marsh|rain\w*|ice|icy|snow\w*|wet|flood\w*|creek|spring)\b`;
export const tarzIsigi = (gorsel, dunya, gece) => {
  if (!SU_VAR.test(dunya)) gorsel = gorsel.replace(/\s+and\s+water\s+detail\b/i, "");
  const kapaliYer = /^interior\b/i.test(dunya) || YERALTI.test(String(dunya).split(/\.\s/)[0]);
  if (/^interior\b/i.test(dunya)) gorsel = gorsel.replace(DIS_SOZU, "");
  if (gece || kapaliYer || ((KAPALI.test(dunya) || SERT_GOK.test(dunya)) && !ACIK_HAVA.test(dunya))) gorsel = gorsel.replace(TARZ_GUNESI, "$1motivated natural light");
  else if (kapaliGok(dunya) && !ACIK_HAVA.test(dunya)) gorsel = gorsel.replace(TARZ_GUNESI, "$1soft natural daylight");
  const ilk = String(dunya).split(/[.;]\s/)[0];
  if (kapaliYer || (KENT.test(ilk) && !KIR_SOZU.test(dunya))) gorsel = gorsel.replace(GENIS_MANZARA, "");
  if (!kapaliYer && (SERT_GOK.test(dunya) || SOGUK_ISIK.test(dunya)) && !ACIK_GOK.test(dunya) && !SICAK_KAYNAK.test(dunya)) gorsel = gorsel.replace(TARZ_SICAK, "$1natural");
  return kapaliYer || /\b(?:windows?|(?:camp|bon)?fires?|torch(?:es)?|candles?|lanterns?|lamps?|hearth|furnace|forge)\b/i.test(dunya) ? gorsel : gorsel.replace(OCAK_ISIGI, "motivated natural light");
};

// Son sözde anılan ama orada olmayan kişi ("dedesi suyu o taşla saklamıştı") gerçek filmde saydam bir hayalet olarak çizilmesin.
const HAYALET = K.i`\b(?:spectral|ghostly|ghost|apparition|phantom|ethereal|translucent|see-through|spirit)\b`;
const HAYALET_CUMLE = K.i`\b(?:the|an?|his|her|its|\w+'s)\s+(?:[\w-]+\s+)?(?:spirit|ghost|apparition|phantom|spectral (?:figure|form|shape))\s+(?:of\b|(?:\w+ly\s+)?(?:appears?|fades?|hovers?|smiles?|watches|stands?|emerges?|floats?|looks|materiali[sz]es|flickers?|reaches|nods|rises|glows?)\b)`;
const HAYALET_ISTEK = K.iu`hayalet|hortla|musallat|lanetli|(?<!\p{L})(?:ruh(?!sat|ban)|cin(?!ayet|s|nas|net|göz|çe)|peri(?!şan|yod|skop|fer|met)|melek)|rüya|sihir|büyülü|büyücü|efsane|ghost|spirit`;
const HAYALLI_TARZ = K.iu`fantast|mitoloj|efsane|(?<!\p{L})büyü(?!\p{L})`;
export const hayaletsiz = (p, stil, istenen) => {
  if (!Array.isArray(p?.sahneler) || HAYALET_ISTEK.test(istenen) || HAYALLI_TARZ.test(`${stil?.ad} ${stil?.yon}`)) return p;
  const cumleler = (m) => String(m).split(/(?<=[.!?])\s+(?=[A-Z])/);
  let sahneler = p.sahneler;
  const at = (gider) => sahneler.map((x) => {
    if (typeof x?.prompt !== "string") return x;
    const c = cumleler(x.prompt), kalan = c.filter((y, i) => !i || !gider(y));
    return kalan.length < c.length && kalan.length >= 3 ? { ...x, prompt: kalan.join(" ") } : x;
  });
  const yok = {};
  for (const alan of ["ikinci", "ucuncu"]) {
    const ad = String(p[alan]?.ad || "").match(/[\w-]+$/)?.[0];
    if (!ad || !HAYALET.test(p[alan].tarif || "")) continue;
    const gecer = new RegExp(`\\b${ad}\\b`, "i"), ozne = new RegExp(`^(?:(?:the|his|her|an?)\\s+)?(?:[\\w-]+\\s+){0,2}${ad}\\b`, "i");
    const yeni = at((y) => gecer.test(y) && (ozne.test(y) || HAYALET.test(y)));
    if (yeni.some((x) => gecer.test(`${x?.prompt} ${x?.ara || ""}`))) continue;
    sahneler = yeni; yok[alan] = null;
  }
  sahneler = at((y) => HAYALET_CUMLE.test(y));
  return { ...p, ...yok, sahneler };
};

// Mars'ta dışarıda koşan astronot kumaş tulumla, başı açık yazıldı. Havasız yere çıkan insan bütün filmde aynı başlığı takar, yüzü camdan görünür.
// Yer kipi aranır: "a wide open space between the houses", "lunar light", "the temple of Mars" ve gökten geçen asteroit Dünya'dadır.
const ZEMIN = "(?:soil|surface|ground|dust|plains?|dunes?|rocks?|desert|terrain|regolith|craters?|canyon|valley|landscape|highlands?|ridge|cliffs?|slope|sand)";
const HAVASIZ = tembel(() => new RegExp(`\\b(?:on (?:Mars|the Moon|an? (?:[\\w-]+\\s+){0,2}asteroid)|(?:Martian|lunar|Mars(?!\\s+(?:the|an?|its|his|her)\\b)|Moon['’]s) (?:[\\w-]+\\s+){0,2}${ZEMIN}|${ZEMIN} of (?:Mars|the Moon|an? (?:[\\w-]+\\s+){0,2}asteroid)|(?:in|into|through) (?:(?:the )?(?:vacuum|void|emptiness|blackness|darkness) of )?(?:(?:outer|deep) )?space(?=\\s*(?:[,.;]|$|(?:above|near|beside|outside|around|with|under|over)\\b))|(?:floating|drifting|tethered) in (?:the )?open space|spacewalk\\w*)\\b`, "i"));
const HAVASIZ_ZEMIN = tembel(() => new RegExp(`\\b(?:across|over|on|through|along)\\s+the\\s+(?:[\\w-]+\\s+){0,2}(?:Martian|lunar)\\s+(?:[\\w-]+\\s+)?${ZEMIN}\\b`, "i"));
// Konusunda uzay geçmeyen filme başlık takılmaz.
const UZAY_KONUSU = K.iu`uzay|mars|astronot|kozmonot|gezegen|astero|gök\s?taş|krater|yörünge|roket|koloni|(?<!\p{L})ay(?:['’]|da|ın)`;
// "The cramped cockpit of a ship in deep space" içeridir, "the red plain beside the dome" dışarıdır.
const ICERI = K.i`^(?:inside|(?:the\s+|an?\s+)?interior|(?:(?!(?:outside|beside|near|by|around|behind|before|beyond|of|in|on|at|with|above|below|under|and|to)\b)[\w'’-]+\s+){0,5}(?:cockpit|cabin|module|corridor|airlock|laboratory|control room|spaceship|spacecraft|space station|dome|greenhouse|habitat))\b`;
const BASLIKLI = K.i`\b(?:helmet|visor)\b`;
const INSAN_ADI = K.i`\b(?:man|woman|boy|girl|person|teenager|child|astronaut|cosmonaut|engineer|scientist|pilot|explorer|botanist|miner)\b`;
const INSAN_DISI = K.i`\b(?:robot|android|droid|alien|rover|dog|cat)\b`;
const BASLIK_ISTEK = K.iu`başlıksız|kasksız|(?:başlığını|kaskını)\s+(?:çıkar|at)|nefes al|terraform`;
// Tulumbacı kılığına giren kadının saçı "tucked under a mask" yazıldı, sahnede "eyes narrowed behind the mask": yüzü örtülü kahramanın yüzü hiçbir
// karede tutmaz ve tulumbacı maske takmazdı. Konunun istemediği maske düşer; dalgıç, gaz, kaynak maskesi işin parçasıdır.
const MASKE_ISTEK = K.iu`maske|peçe|haydut|hırsız|soygun|ninja|palyaço|cerrah|ameliyat|doktor|hemşire|salgın|dalgıç|dalış|kaynakç|(?<!\p{L})gaz(?!\p{L}|ete|i\p{L})|kahraman|karnaval|tiyatro|eskrim|arıc|zorro|mask`;
const MASKE = "(?:(?!(?:diving|dive|snorkel|scuba|oxygen|gas|welding|welder\\S*|surgical|dust|respirator|sleep|death|the|an?|and|with|of)\\b)[\\p{L}'’-]+\\s+){0,3}(?:mask|balaclava)\\b(?!\\s+of\\b)";
const MASKE_ALTI = tembel(() => new RegExp(`\\b((?:tucked|hidden|gathered|tied|pinned|concealed)\\s+(?:up\\s+)?(?:under|beneath|behind|inside))\\s+(?:an?|the|her|his)\\s+${MASKE}`, "iu"));
const MASKE_PARCASI = tembel(() => new RegExp(`,\\s+(?:and\\s+)?(?:wearing\\s+)?an?\\s+${MASKE}(?:\\s+(?:covering|hiding|over|across|on|pulled)\\s+[^,.;]*)?(?=[,.;]|$)`, "iu"));
const MASKE_ARDI = tembel(() => new RegExp(`\\s+(?:from\\s+)?(?:behind|under|beneath|through)\\s+(?:the|an?|her|his)\\s+${MASKE}`, "giu"));
export const maskesiz = (p, istenen) => {
  if (typeof p?.karakter !== "string" || !Array.isArray(p.sahneler) || MASKE_ISTEK.test(istenen) || !INSAN_ADI.test(p.karakter.slice(0, 60))) return p;
  const karakter = p.karakter.replace(MASKE_ALTI, "$1 a plain cloth cap").replace(MASKE_PARCASI, "");
  if (karakter === p.karakter) return p;
  const acik = (x) => (typeof x === "string" ? x.replace(MASKE_ARDI, "") : x);
  return { ...p, karakter, sahneler: p.sahneler.map((x) => (x && typeof x === "object" ? { ...x, prompt: acik(x.prompt), ara: acik(x.ara) } : x)) };
};
// Dışarı çıkan astronotun "a fitted white pressure suit"i ince bir tulum gibi çizildi (denetimin denemesi, 30 Aralık). Yazarın rengi kalır, kumaşı kalınlaşır.
const INCE_GIYSI = K.i`\ban?\s+((?:(?!(?:an?|the|with|and|over|under|in|of|wearing|wears|dressed|(?:wo)?man|girl|boy|astronaut)\b)[\w-]+,?\s+){0,6}?)(?:jumpsuit|(?:pressure|space|flight|EVA)[- ]?suit|coveralls?)\b(?:\s+with\s+([^,.;]*))?(?:\s+over\s+[^,.;]*)?(?:,\s+(?:(?!with\b)[\w-]+\s+){0,4}(?:trousers|pants|leggings))?( and\b)?`;
const KALIN = K.i`\b(?:bulky|thick|padded|quilted|multi-?layer\w*|pressurized|articulated)\b`;
const GIYSI_RENGI = K.i`\b(?:(?:dark|light|pale|deep|bright)\s+)?(?:(?:charcoal|navy|slate|olive|sand|rust|cream|silver|steel)[- ])?(?:white|grey|gray|black|blue|orange|red|green|yellow|beige|tan|silver|colou?red)\b`;
const INCE_SOZ = K.gi`\b(?:jumpsuit|(?:pressure|flight) suit)\b`;
const YAKA = K.i`\b(?:collar|neck\w*|zip\w*|sleeves?|cuffs?)\b`;
const AYRI_GIYIM = K.i`\b(?:boots?|shoes|gloves?|belt|scarf|cap)\b`;
const SIRT = " and a life-support pack on the back"; // göğüsteki donanımı da o getirdi (denetimin ikinci çizimi); uzun tarife sığmaz
const kalinGiysili = (t) => typeof t !== "string" ? t : t.replace(INCE_GIYSI, (m, once, isaret = "", ve) => {
  if (KALIN.test(once)) return m;
  // "With a high collar and thick rubber boots": yaka düşer, çizme kalır.
  const parca = isaret.split(/\s+and\s+/).filter((x) => x && !YAKA.test(x)), [giyim, iz] = [true, false].map((v) => parca.filter((x) => AYRI_GIYIM.test(x) === v).map((x) => `${x}, `).join(""));
  return `a thick ${once.match(GIYSI_RENGI)?.[0].toLowerCase() || "white"} spacesuit with ${iz}quilted padding${t.split(/\s+/).length > 48 ? " and" : ","} ribbed joints at the elbows and knees${t.split(/\s+/).length > 48 ? "" : SIRT}${giyim ? `, ${giyim.replace(/, $/, "")}` : ""}${ve ? "," : ""}`;
});
// "She pulls her own oxygen mask off and fits it onto the dog's snout" (85. deneme): Mars'ta, dışarıda. Başlık orada hiç açılmaz, hortum ve maske uzatılmaz.
const BASLIK_ACAN = K.i`\b(?:open(?:s|ing)?|remov(?:es|ing)|unlatch(?:es|ing)?|unseal(?:s|ing)?|unlock(?:s|ing)?|lift(?:s|ing)?|tak(?:es|ing)\s+off|pull(?:s|ing)?\s+off|tear(?:s|ing)?\s+off|rip(?:s|ping)?\s+off)\s+(?:up\s+)?(?:his|her|their|the)\s+(?:own\s+)?(?:(?!(?:hand|arm|glove|visor's|helmet's)\b)[\w-]+\s+){0,3}(?:helmet|visor|oxygen\s+mask|face\s?mask)\b(?!['’-]|\s+(?:light|lamp|bag|crate|strap))|\b(?:pull|tak|lift|tear|rip)(?:e?s|ing)\s+(?:his|her|their|the)\s+(?:own\s+)?(?:[\w-]+\s+){0,2}(?:helmet|visor|oxygen\s+mask)\s+off\b|\boxygen\s+(?:hose|tube|mask|line)\s+(?:[\w'’-]+\s+){0,6}?(?:mouth|muzzle|snout|nose|lips|face)\b`;
const disardaMi = (p, x) => {
  const yer = String(x?.yer || p.dunya || "");
  return (!ICERI.test(yer) && HAVASIZ.test(yer)) || HAVASIZ_ZEMIN.test(x?.prompt || "");
};
/** Havasız yerde, dışarıda başlığını açan ya da maskesini başkasına uzatan sahnenin eşleşmesi; yoksa null. */
export const havasizdaAcan = (p, x, istenen) => (!BASLIK_ISTEK.test(istenen) && UZAY_KONUSU.test(istenen) && disardaMi(p, x) && String(x?.prompt || "").match(BASLIK_ACAN)) || null;
// Aynı denemede köpek Mars'ta çıplak tüyüyle duruyordu: dışarıda görünen hayvan da giysili ve başlıklıdır. Robot, uzaylı, oyuncak hayvan nefes almaz.
const HAVALI_HAYVAN = K.i`\b(?:dog|puppy|retriever|terrier|shepherd dog|sheepdog|labrador|husky|collie|poodle|spaniel|beagle|cat|kitten|tabby|monkey|chimpanzee|rabbit|goat|lamb|fox)\b`;
const NEFESSIZ = K.i`\b(?:robot\w*|mechanical|android|droid|alien|metal(?:lic)?|toy|plush|stuffed|statue|holog\w+|ghost\w*|glowing|translucent|six-legged|eight-legged)\b`;
const HAYVAN_GIYSISI = "in a small padded white spacesuit with a clear glass bubble helmet";
const YALIN_TUY = K.gi`,\s+(?:its|the\s+[a-z]+['’]s)\s+(?:[\w-]+\s+){0,3}(?:fur|coat)\s+(?:is\s+)?(?:matted|dusted|streaked|caked|ruffl\w+|blow\w+|stained|covered|coated|tangled|rippl\w+|flutter\w*)\b[^,.;]*(?=[,.;]|$)|(?<=[.!?]\s)(?:A|The)\s+(?:single\s+|few\s+)?(?:strands?|tufts?)\s+of\s+(?:[\w-]+\s+)?fur\b[^.;]*[.;]\s*`;
const giyimliHayvan = (p, istenen) => {
  if (/uzaylı|yaratı[kğ]|yaşayan|yerli|oyunca[kğ]|robot|masal|hayalet/iu.test(istenen)) return p;
  const giydir = (k) => {
    if (!k?.tarif || !k.ad || !HAVALI_HAYVAN.test(`${k.ad} ${k.tarif.slice(0, 70)}`) || INSAN_ADI.test(k.tarif.slice(0, 40)) || NEFESSIZ.test(k.tarif) || /\b(?:helmet|spacesuit|space\s+suit|pressure\s+suit)\b/i.test(k.tarif)) return k;
    const ad = k.ad.replace(/^(?:the|an?|his|her)\s+/i, "").split(/\s+/).at(-1).replace(/[^\w-]/g, "");
    const [bas, ...kalan] = k.tarif.replace(/[.\s]*$/, "").split(/[,.;]\s+/); // giysinin altında kalan bacak ve bakış düşer, rengi kalır
    return ad && p.sahneler.some((x) => disardaMi(p, x) && new RegExp(`\\b${ad}\\b`, "i").test(x?.prompt || "")) ? { ...k, tarif: [bas, HAYVAN_GIYSISI, ...kalan.filter((x) => GIYSI_RENGI.test(x))].join(", ") } : k;
  };
  const ikinci = giydir(p.ikinci), ucuncu = giydir(p.ucuncu);
  if (ikinci === p.ikinci && ucuncu === p.ucuncu) return p;
  return { ...p, ...(p.ikinci ? { ikinci } : {}), ...(p.ucuncu ? { ucuncu } : {}), sahneler: p.sahneler.map((x) => (typeof x?.prompt === "string" ? { ...x, prompt: x.prompt.replace(YALIN_TUY, "") } : x)) };
};
export const baslikli = (ham, istenen) => {
  if (!Array.isArray(ham?.sahneler) || BASLIK_ISTEK.test(istenen)) return ham;
  if (!UZAY_KONUSU.test([istenen, ...ham.sahneler.map((x) => x?.seslendirme)].join(" "))) return ham;
  const p = giyimliHayvan(ham, istenen), disarida = p.sahneler.some((x) => disardaMi(p, x));
  const eksik = (t) => typeof t === "string" && INSAN_ADI.test(t.slice(0, 60)) && !INSAN_DISI.test(t.slice(0, 40)) && !BASLIKLI.test(t);
  if (!disarida) return p;
  const kalin = (t) => (typeof t === "string" && !/tulum/iu.test(istenen) && INSAN_ADI.test(t.slice(0, 60)) && !INSAN_DISI.test(t.slice(0, 40)) ? kalinGiysili(t) : t);
  const yan = (k) => (k ? { ...k, tarif: kalin(eksik(k.tarif) ? k.tarif.replace(/^[^,.;]+/, "$& in a clear glass space helmet") : k.tarif) } : k);
  const degisti = [p.karakter, p.ikinci?.tarif, p.ucuncu?.tarif].some((t) => kalin(t) !== t);
  const giysi = (t) => (degisti && typeof t === "string" ? t.replace(INCE_SOZ, "spacesuit") : t);
  return {
    ...p, karakter: kalin(eksik(p.karakter) ? `${p.karakter.replace(/[.\s]*$/, "")}, a clear glass space helmet sealed to the collar` : p.karakter),
    ...(p.ikinci ? { ikinci: yan(p.ikinci) } : {}), ...(p.ucuncu ? { ucuncu: yan(p.ucuncu) } : {}),
    ...(degisti ? { sahneler: p.sahneler.map((x) => (x && typeof x === "object" ? { ...x, prompt: giysi(x.prompt), ara: giysi(x.ara) } : x)) } : {}),
  };
};

// "The background remains dark and out of focus" (31 Aralık), oysa dünya gri gündüz göğü altında bir çiftlik: kapanış karesi stüdyodaki gibi siyah fonda çizilir.
const KARANLIK_FON = K.gi`\b(background\s+(?:remains|is|stays|sits))\s+(?:completely\s+|very\s+)?(?:dark|black)\s+and\s+(?=out\s+of\s+focus|blurr|soft)`;
const KARARAN_YAPI = K.gi`\b(stands?|looms?|rises?|sits?)\s+dark\s+(?=in\s+the\s+(?:distant\s+)?background\b)`; // "The cathedral stands dark in the background"
const LOS_DUNYA = K.i`^interior\b|\b(?:dark(?:ness|ened)?|dim(?:ly)?|dusk|twilight|night|midnight|moonl\w+|candle\w*|torch\w*|cave|tunnel|underground|cellar|basement)\b`;
// Parlak rengi Mert kendisi istediyse kalır; "üç canlı", "alevler" renk değildir.
const PARLAK_ISTEK = K.duz`fosforlu|(?:canlı|parlak|neon|doygun|alev)\s+(?:renk|kırmızı|turuncu|sarı|yeşil|mavi|pembe|mor)|cırtlak`;
/** ham: yazarın paketi. sabit: yalnız bir sahnesi değişen işte kahraman ve dünya öteki sahnelerle aynı kalmalı. */
// "Sun-kissed skin" ten rengini değil yüze vuran güneşi çizdirir: sisli kıyıda, fırtınada, içeride ten esmer yazılır.
// "Sun-kissed blonde hair" saçtır, yalnız söz düşer.
const GUNES_OPMUS = K.gi`\bsun-?\s?kissed\b(?:\s+(?=((?:[\w-]+\s+){0,2}(?:hair|curls|locks|waves|strands|braids?|ponytail|beard|fur|highlights|streaks))\b))?`;
export const gercekcilestir = (ham, stil, istenen, sabit) => {
  if (!gercekciMi(stil) || !ham) return ham;
  const p = sabit ? ham : maskesiz(baslikli(hayaletsiz(ham, stil, istenen), istenen), istenen);
  const renk = !gercekRenkli(stil) || PARLAK_ISTEK.test(istenen) ? (x) => x : boyasiz;
  const sonuk = PARLAK_KONU.test(istenen) ? renk : (x) => (typeof x === "string" ? renk(x).replace(PARLAYAN_GIYSI, "").replace(GUNES_OPMUS, (m, sac) => (sac ? "" : m.replace(/sun-?\s?kissed/i, "tanned"))) : x);
  const kisi = (k) => (k?.tarif ? { ...k, tarif: sonuk(k.tarif) } : k);
  const fon = (metin, yer) => (typeof metin === "string" && p.dunya && !LOS_DUNYA.test(p.dunya) && !String(yer || "").trim() ? metin.replace(KARANLIK_FON, "$1 ").replace(KARARAN_YAPI, "$1 ") : metin);
  const sahne = (x) => (x && typeof x === "object" ? { ...x, prompt: fon(renk(yumusakGolge(x.prompt)), x.yer), yer: renk(x.yer), ara: renk(x.ara) } : x);
  return {
    ...p,
    ...(sabit ? {} : { karakter: sonuk(p.karakter), dunya: renk(p.dunya), ...(p.ikinci ? { ikinci: kisi(p.ikinci) } : {}), ...(p.ucuncu ? { ucuncu: kisi(p.ucuncu) } : {}), ...(p.nesne ? { nesne: kisi(p.nesne) } : {}) }),
    ...(Array.isArray(p.sahneler) ? { sahneler: p.sahneler.map(sahne) } : {}),
  };
};

export const GERCEKCILIK_KURALLARI = () => [PENCERE_ISIGI, GOK_GORUNUR, String(penceresiz), DIS_SOZU, SU_VAR, GUNES_ACAR, KAPALI_YER, GOK_OZNE, ACIK_TAVAN, String(cikistakiGok), String(gunessizSahne), BASLIK_ACAN, String(havasizdaAcan), HAVALI_HAYVAN, NEFESSIZ, HAYVAN_GIYSISI, YALIN_TUY, String(giyimliHayvan), String(disardaMi), GRI_GOK, GOKTE_ARALIK, KOPYA_GUNES, KENT, KIR_SOZU, String(tarzIsigi), KARANLIK_FON, KARARAN_YAPI, LOS_DUNYA, boyasiz, BOYA_SOZU, yumusakGolge, YUZ_GOLGESI, gercekGok, ONDEKI, ARDINDAN, DOLDURAN, gokIstendi, GOK_ISTEGI, ALCAK_GUNES, KAPALI, GECE, BOYALI_DUNYA, GOK_BOYASI, ufuksuz, UFUK, sadeUfuk, BOYALI_UFUK, PARLAYAN_GIYSI, PARLAK_KONU, gercekRenkli, JSON.stringify(AYIRT_EDEN), giysiRengi, gokMaddesi, yuzIsigi, PARLAK_ISTEK, yeraltiGok, YERALTI, YERUSTU, tarzIsigi, SERT_GOK, SOGUK_ISIK, GUNES_OPMUS, ACIK_GOK, SICAK_KAYNAK, TARZ_SICAK, ACIK_HAVA, TARZ_GUNESI, OCAK_ISIGI, hayaletsiz, HAYALET, HAYALET_CUMLE, HAYALET_ISTEK, HAYALLI_TARZ, baslikli, HAVASIZ, HAVASIZ_ZEMIN, UZAY_KONUSU, ICERI, BASLIKLI, INSAN_ADI, INSAN_DISI, BASLIK_ISTEK, maskesiz, MASKE_ISTEK, MASKE_ALTI, MASKE_PARCASI, MASKE_ARDI, kalinGiysili, SIRT, YAKA, AYRI_GIYIM, INCE_GIYSI, KALIN, GIYSI_RENGI, INCE_SOZ, gercekcilestir];
