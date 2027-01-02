/**
 * Hikâyenin gerçekte tutması: ilk H100 denemesinin (30 Aralık 2026, alz5c0g9) görüntüsü çok iyi, hikâyesi bozuktu. Tencereye içilecek bir
 * karışıma kükürt döküldü, ikinci sahnede kırılan şişe üçüncüde yeniden kullanıldı, açılış sorusunun sorduğu fırlatma filmde hiç olmadı, sönük
 * fener son sahneyi aydınlattı. Kuralların hepsi izin listesidir: tanınmayan söz, eşya ya da iş hiçbir şeyi değiştirmez.
 */
import { K, tembel } from "./tembel.js";
const kucuk = (x) => String(x || "").toLocaleLowerCase("tr");
const cumleler = (x) => String(x || "").split(/(?<=[.!?])\s+/);

// ───────── Kimyasal, yenen ve içilen şeye karışmaz ─────────
// "Kükürtlü su", "kükürt kokan kaplıca", "cıva gibi çocuk", "zehirli mantar" birer yer, huy ya da türdür: kimyasal bir yere dökülmüyordur.
const DEYIM = "(?!\\p{L}*\\s+(?:gibi|kok|renk|sarısı))";
const ZEHIR = tembel(() => new RegExp(`(?<!\\p{L})(?:kükür[td](?!l[üu])|cıva(?!l[ıi])|tiner(?!l)|arsenik(?!l)|siyanür(?!l)|kezzap|tuz ruhu|amonya[kğ](?!l)|antifriz)${DEYIM}`, "u"));
// Bunlar yenen şeyin yanında olağandır (deterjanla yıkanan tencere, zehirlenen çobana yetişen ilaç): ancak içine katılınca sayılır.
const KATILAN = tembel(() => new RegExp(`(?<!\\p{L})(?:zehir(?!l)|zehr[iea]|asi[td](?!l)|çamaşır suyu|deterjan(?!l)|böcek ilac|fare zehr|benzin(?!l)|gaz ?yağı)${DEYIM}`, "u"));
const YENEN = K.u`(?<!\p{L})(?:tencere|çorba|yeme[kğ](?!\p{L}*\s+(?:masa|oda|için))|yiyece[kğ]|içece[kğ]|içki|şerbet|şurup|iksir|ila[cç]|şifa|hamur|ekme[kğ](?!\s+(?:tekne|para))|aş[ıi]na(?!\p{L})|süt(?:[üe]|ün|üne|ünü|ten)?(?!\p{L})|kahve(?!\s*reng|\p{L}*\s+leke)|(?:bardak|fincan|demli)\s+çay|çay(?:danlık|\s+bardağ)|reçel|turşu|yoğurt|pilav|salata|limonata|içir|içiyor|içti|içer(?!i)|yudum)`;
const KATAR = K.u`(?<!\p{L})(?:kat(?:ar|ıp|tı|ıyor|arak|an|ılan|ılır|mak)|karıştır|ekle(?!m)|dök(?!ül)|damlat|serp|boşalt|içir|kaynat)`;
const ONLEYEN = K.u`(?<!\p{L})(?:engelle|durdur|önle|uyar[ıaıd]|iç(?:il)?me(?:den|sin)|ye(?:n)?me(?:den|sin))`;
// Editör, iki genç çırağın olduğu bir Osmanlı meyhanesini seçti: içki, kumar ve sigara çocukların da izlediği kanalda yayını kısıtlatır. Yalnız yapay zekânın
// yazdığı adaylara bakılır, Mert'in yazdığı konu bu süzgeçten geçmez. "Esrarengiz", "kumaral", "rakım", "biraz", "şarapnel", "konağın esrarı", "sigara böreği", "şarap rengi" başka sözlerdir.
const KISITLI = K.u`(?<!\p{L})(?:meyhane|birahane|pavyon|kumar(?!al)|içki(?!n)|rakı(?!m)|viski|sarhoş|uyuşturucu|nargile|esrar(?!engiz|lı|ı)|şarap(?!nel|\s+reng)|sigara(?!\s+böre)|bira(?!z|der|ra))`;
export const kisitliKonu = (metin) => KISITLI.test(String(metin || "").toLocaleLowerCase("tr"));
// "On yaşındaki çırak üzümü ezer" konusunda yazar "kışlık şarap fıçıları doluyor" diye bitirdi (122. deneme): çocuk ve içki aynı filmde. Konu içkiden söz etmiyorsa hikâye geri döner.
export const kisitliSoz = (konu, metinler) => {
  if (kisitliKonu(konu)) return "";
  const x = metinler.map((m) => String(m || "")).find((m) => KISITLI.test(m.toLocaleLowerCase("tr")));
  return x ? x.slice(0, 140) : "";
};
/** Kimyasalı yenen, içilen ya da ilaç olan şeye katan cümle; yoksa "". Katılmasını önleyen kahramanın konusu kalır. */
export function kimyasalli(metin) {
  return cumleler(kucuk(metin)).find((c) => {
    const kimyasal = c.match(ZEHIR) || (KATAR.test(c) && c.match(KATILAN));
    return kimyasal && !ONLEYEN.test(c) && !/panzehir/.test(c) && YENEN.test(c.replace(/böcek ilac\p{L}*|fare zehr\p{L}*/gu, ""));
  }) || "";
}

// ───────── Kırılan, yanan eşya geri gelmez ─────────
const KIRILGAN = "bottle|jar|vase|vial|flask|phial|mirror|lantern|lamp|bulb|pot|bowl|cup|mug|jug|pitcher|plate|teapot|teacup|urn|pane|globe|hourglass";
const YANICI = "letter|map|photograph|photo|note|book|notebook|diary|paper|scroll|drawing|painting";
const SAHIPLI = "(?:the|his|her|its|their)\\s+((?:(?!(?:and|or|of|with|into|against|from|to|on|in)\\b)[\\w-]+\\s+){0,3})";
const ARDI = "(?=\\s*(?:[,.;:!?]|$)|\\s+(?:and|in|into|on|onto|against|with|over|at|to|as|while|before|under|beneath|between|by|for|across|down|apart|completely)\\b)";
const KIRAR = [
  [KIRILGAN, tembel(() => new RegExp(`\\b(?:snaps|breaks|shatters|smashes|crushes)\\s+${SAHIPLI}(${KIRILGAN})\\b${ARDI}`, "i"))],
  [KIRILGAN, tembel(() => new RegExp(`\\b${SAHIPLI}(${KIRILGAN})\\s+(?:(?:slips|falls|drops|hits|strikes|crashes)\\b[^.;]{0,60}?\\b(?:and|,)\\s+)?(?:shatters|smashes|bursts|explodes|splinters|breaks(?=\\s*(?:[,.;]|$)|\\s+(?:apart|into|against|on|to pieces)\\b))`, "i"))],
  [YANICI, tembel(() => new RegExp(`\\b(?:burns|incinerates|shreds)\\s+${SAHIPLI}(${YANICI})\\b${ARDI}`, "i"))],
  [YANICI, tembel(() => new RegExp(`\\b${SAHIPLI}(${YANICI})\\s+(?:burns|crumbles)\\s+(?:to|into)\\s+(?:ash|ashes|dust)\\b`, "i"))],
];
const ONARIR = K.i`\b(?:repair(?:s|ed|ing)?|mend(?:s|ed|ing)?|glu(?:e|es|ed|ing)|restor(?:e|es|ed|ing)|reassembl\w+|reattach\w*|kintsugi|(?:puts?|fits?|joins?|piec(?:es|ing)|press(?:es)?)\b[^.;]{0,40}\b(?:back together|together again|together))\b`;
const BOZUK = K.i`\b(?:broken|shattered|smashed|crushed|burn(?:t|ed)|burning|charred|torn|shredded|cracked|ruined|scattered)\b`;
const PARCA = K.i`\b(?:shards?|fragments?|pieces?|splinters?|remains|remnants|ashes|ash|neck|base|rim|stump|scraps?|slivers?)\s+of\s*$`;
const BASKASI = K.i`\b(?:another|new|second|other|spare|fresh|next|different|third|remaining|last|empty)\b`;
const sozler = (x) => String(x || "").toLowerCase().match(/[a-z]+/g) || [];
/** Eşyanın kırıldığı ya da yandığı ilk sahne: { sahne, ad, sifat, yanan }; onarılıyorsa ya da kırılan yoksa null. */
export function kirilanEsya(sahneler) {
  for (const [sahne, metin] of sahneler.entries()) {
    for (const [liste, desen] of KIRAR) {
      const m = String(metin || "").match(desen);
      if (m && !BASKASI.test(m[1]) && !sahneler.slice(sahne).some((x) => ONARIR.test(x))) return { sahne, ad: m[2].toLowerCase(), sifat: m[1].trim(), yanan: liste === YANICI };
    }
  }
  return null;
}
/** Kırılan eşyayı sağlammış gibi anan ya da kırığından bir şey döken yer; yoksa "". */
export function geriGelen(metin, kirilan) {
  const desen = new RegExp(`\\b${SAHIPLI}(${kirilan.ad})\\b(?!['’]s\\s+(?:shards|pieces|remains)|\\s+(?:shards|fragments|pieces|glass|neck))`, "gi");
  for (const m of String(metin || "").matchAll(desen)) {
    const once = metin.slice(Math.max(0, m.index - 60), m.index);
    const ortak = !m[1].trim() || !kirilan.sifat || sozler(m[1]).some((x) => sozler(kirilan.sifat).includes(x)) || BOZUK.test(m[1]);
    if (!ortak || BASKASI.test(m[1]) || PARCA.test(once)) continue; // "the water jar" kırılan "the oil jar" değildir
    if (!BOZUK.test(m[1]) || /\b(?:pours?|tips?|empties|drinks?|sips?|spills?)\b[^.;]*\b(?:from|out of)\s*$/i.test(once)) return m[0];
  }
  return "";
}
const RENK = K.i`\b(?:(?:deep|dark|pale|light|bright)\s+)?(?:amber|blue|green|red|brown|white|black|yellow|orange|purple|pink|gray|grey|turquoise|teal|clear|golden)\b`;
const MALZEME = K.i`\b(?:glass|clay|ceramic|porcelain|terracotta|earthenware|crystal|stoneware)\b`;
const KIRILMAZ = K.i`\b(?:paper|plastic|wooden|wood|metal|tin|iron|steel|copper|brass|bronze|silver|leather|cardboard)\b`;
/** Kırıldığı anın yakın planı: yarım saniye önce parçalanan şişe yakın planda sapasağlam duruyordu. Ahşap, metal kap parçalanmaz: "". */
export function parcaPlani(kirilan, tarif = "") {
  if (kirilan.yanan) return "Thin black ash flakes curl and drift in the draft. Macro insert shot of the curled ash flakes, faint orange edges fading to gray, shallow depth of field";
  const anlatilan = `${kirilan.sifat} ${tarif}`;
  if (KIRILMAZ.test(anlatilan) && !MALZEME.test(anlatilan) && !/^(?:lantern|lamp|bulb|mirror|globe|hourglass)$/.test(kirilan.ad)) return "";
  const malzeme = anlatilan.match(MALZEME)?.[0].toLowerCase() || (/^(?:pot|bowl|cup|mug|plate|teapot|teacup|urn|vase|pitcher|jug)$/.test(kirilan.ad) ? "ceramic" : "glass");
  const renk = tarif.match(RENK)?.[0].toLowerCase();
  const parca = `${renk ? `${renk} ` : ""}${malzeme} shards`;
  return `Scattered ${parca} slide apart and settle where they fell. Macro insert shot of the ${parca}, sharp broken edges catching the light, shallow depth of field`;
}

// ───────── Açılış sorusunun sorduğu iş filmde görünür ─────────
// Satır: sorulan iş, olayda onun yerine geçen Türkçe sözler ve İngilizce prompt'taki karşılıkları. Işığın "casts shadows"u fırlatmak değildir.
const ISLER = [
  ["fırlat|savur|at", "fırlat|savur|at", "(?:throw|cast)(?:s|ing)?\\b(?!\\s+(?:[\\w-]+\\s+){0,3}(?:shadows?|light|glow|glances?|reflections?|patterns?))|threw|hurl|toss|fling|flung|lob|pitches|sling|slung|launch"],
  ["kır|parçala", "kır|parçala", "break|broke|snap|smash|shatter|crush|crack|split|burst|splinter"],
  ["yak|tutuştur", "yak|tutuş|alev", "burn|light|lit|ignit|torch|flame|fire|blaze|kindl|spark|strik"],
  ["koş", "koş|fırla(?!t)|atıl|kaç|seğirt|hızla", "r[ua]n|sprint|rac|dash|rush|charg|bolt|hurr|flee|chas"],
  ["göm", "göm|toprağ|çukur", "bur(?:y|i)|dig|dug|cover|earth|soil"],
  ["yırt", "yırt|kopar", "tear|tore|rip|shred"],
  ["devir", "devir|devril|yık", "topple|knock|tip|push|overturn|fall|crash|shov|kick"],
];
// "Kalbini kırdı", "çığlık attı", "yüzünü yastığa gömdü", "kendini denize attı" sorulan işin kendisi değildir.
const MECAZ = K.u`(?<!\p{L})(?:kendi(?:ni|sini)|kalbini|gururunu|rekor\p{L}*|direksiyon\p{L}*|canını|içini|yüreğini|yüzünü|başını|kafasını|saç\p{L}*|tehdit\p{L}*|elini|gözünü|sırtına|omzuna|cebine|boynuna|ölüme|tehlikeye|ateşe\s+canını)(?!\p{L})`;
// "Attı" ancak bir şeyi bir yere atmaktır: "ağını denize attı".
const ATAR = K.u`(?<!\p{L})\p{L}+[ıiuü]\s+(?:\p{L}+\s+){0,3}\p{L}+[ae]\s+at(?:tı|ıyor|ar|mış|acak)(?:du|tı|ydı)?["”’]?\s*\?`;
const cekimli = (kokler) => `(?<!\\p{L})(?:${kokler.split("|").map((k) => (k === "at" ? "at(?=tı|ıyor|ar(?!a|l)|ıp|mış|acak|arak)" : k)).join("|")})`;
const SORULAN = ISLER.map(([kokler, benzeri, ing]) => [tembel(() => new RegExp(`(?<!\\p{L})(?:neden|niçin|niye)(?!\\p{L}).*${cekimli(kokler)}(?:tı|ti|tu|tü|dı|di|du|dü|ıyor|iyor|uyor|üyor|ar|er|ır|ir|ur|ür|mış|miş|muş|müş)(?:du|tı|ti|tu|tü)?["”’]?\\s*\\?`, "u")), tembel(() => new RegExp(cekimli(benzeri), "u")), tembel(() => new RegExp(`\\b(?:${ing})`, "i"))]);
/** "Neden şişeyi ateşe fırlattı?" diye açılan filmde fırlatma yoksa sorulan iş; varsa, tanınmıyorsa ya da soru başkaysa "". */
export function sorulupGorunmeyen(acilis, olaylar) {
  const soz = kucuk(acilis), olay = olaylar.join(" ");
  const bulunan = SORULAN.find(([soru]) => soru.test(soz));
  if (!bulunan || !olay.trim() || MECAZ.test(soz) || (/(?<!\p{L})at\p{L}*["”’]?\s*\?/u.test(soz) && !ATAR.test(soz)) || bulunan[1].test(kucuk(olay)) || bulunan[2].test(olay)) return "";
  return soz.replace(/["”’?\s]+$/, "").split(/\s+/).at(-1);
}

// ───────── Sönük lamba ışık vermez ─────────
const LAMBA = "(?:lantern|lamp|candle|torch|oil lamp|chandelier)";
const SONUK = tembel(() => new RegExp(`\\b(${LAMBA})s?\\b(?:\\s+(?!(?:and|the|a|an|while|as)\\b)[\\w-]+){0,2}\\s+unlit\\b|\\bunlit\\s+(?:[\\w-]+\\s+){0,2}(${LAMBA})s?\\b`, "i"));
const LAMBA_ISIGI = `(?:(?:soft|warm|dim|faint|golden|amber|flickering|gentle|yellow|orange)\\s+){0,2}`;
/** Dünyası "a lantern hanging unlit" diyen filmde sahnenin "soft lantern light" sözü "soft light" olur; lambayı yakan filme dokunulmaz. */
export function sonukLamba(dunya, sahneler) {
  const m = String(dunya || "").match(SONUK), ad = (m?.[1] || m?.[2] || "").toLowerCase();
  const yanar = new RegExp(`\\b(?:light(?:s|ing)|ignit\\w+|kindl\\w+|strik\\w+|relight\\w*|turn\\w* on|switch\\w* on|flar\\w+|flicker\\w* (?:on|to life)|glow\\w*|burn\\w*|lit)\\b[^.;]{0,40}\\b${ad}s?\\b(?!\\s*light)|\\b${ad}s?\\b(?!\\s*light)[^.;]{0,40}\\b(?:flares?|glows?|glowing|burns?|burning|ignites?|catches|flickers?|flickering|blazes?|lit|shines?)\\b|\\bmatch(?:es)?\\b`, "i");
  if (!ad || sahneler.some((x) => yanar.test(x))) return sahneler;
  const isik = new RegExp(`\\b(${LAMBA_ISIGI})${ad}[- ]?light\\b`, "gi");
  return sahneler.map((x) => String(x || "").replace(isik, (tam, sifat) => (/^[A-Z]/.test(tam) ? ((y) => y[0].toUpperCase() + y.slice(1))(`${sifat || "soft "}light`) : `${sifat || "soft "}light`)));
}

// "The antique lantern hangs unlit on a wooden peg" yazan filmin ilk sahnesinde "the antique lantern provides a soft, flickering amber light" vardı: aynı
// fener bir cümlede sönük, ötekinde yanıyor. İlk sahnede yanıyorsa ve hiçbir sahnede yakılmıyorsa film boyunca yanar.
const YAKAR = K.i`\b(?:strikes?|ignit\w+|kindl\w+|relight\w*|lights? (?:the|his|her|a|an) (?:[\w-]+ ){0,2}(?:lantern|lamp|candle|torch|chandelier|wick)s?|turn\w* on|switch\w* on|(?:flares?|flickers?|bursts?|springs?) (?:on|up|to life|into (?:life|flame))|match(?:es)?)\b`;
export function yananLamba(p) {
  const dunya = String(p?.dunya || ""), m = dunya.match(SONUK), ad = (m?.[1] || m?.[2] || "").toLowerCase();
  if (!ad || !Array.isArray(p.sahneler) || p.sahneler.some((x) => YAKAR.test(String(x?.prompt || "")))) return p;
  const yaniyor = new RegExp(`\\b${ad}s?\\s+(?:\\w+ly\\s+)?(?:provides?|casts?|gives?|throws?|sheds?|glows?|burns?|flickers?|shines?|illuminates?)\\b|\\b(?:glowing|burning|flickering|blazing|lit)\\s+(?:[\\w-]+\\s+){0,2}${ad}s?\\b`, "i");
  return yaniyor.test(String(p.sahneler[0]?.prompt || "")) ? { ...p, dunya: dunya.replace(SONUK, (x) => x.replace(/\bunlit\b/i, "lit")).replace(/\b(A)n (?=lit\b)/gi, "$1 ") } : p;
}
// "He pulls back from the workbench as the camera moves away, revealing the tiny toy ship": eylem cümlesindeki kamera ikinci bir hareket ister.
const KAMERALI = K.gi`\s+as the camera (?:moves|pulls|glides|drifts|slides) (?:away|back|out)(?=\s*[,.])`;
export const kamerasiz = (p) => (Array.isArray(p?.sahneler) ? { ...p, sahneler: p.sahneler.map((x) => (x?.prompt ? { ...x, prompt: String(x.prompt).replace(KAMERALI, "") } : x)) } : p);

// Çocuk ile köpeğinin filminde son çekim "Waist-up medium shot of all three of them, the boy embracing the dog" diyordu (356. deneme): kareye üçüncü bir kişi çizilir.
// Filmin tek yan kişisi varsa ve ikisi de tekse o söz "both of them"dir.
const UCU_SOZU = K.gi`\b(?:all\s+|the\s+)?three\s+of\s+them\b`, TEKTIR = K.i`^(?:an?|the|one|his|her)\s+(?!(?:[\w-]+\s+){0,3}(?:pair|couple|trio|group|crowd|flock|herd|pack|family|twins|brothers|sisters|children|men|women|friends|puppies|kittens|cubs|ducklings|chicks|geese|mice|sheep|horses|dogs|cats|birds|wolves|sons|daughters|soldiers|neighbou?rs)\b)`;
const BIRI_DAHA = K.i`\b(?:an?|another|one|two|three|old|young)\s+(?:[\w-]+\s+){0,2}(?:man|woman|boy|girl|stranger|neighbou?r|men|women|children|friends)\b`;
export function ikisiKalir(p) {
  if (!Array.isArray(p?.sahneler)) return p;
  const yan = [p.ikinci, p.ucuncu].filter((k) => k?.ad), kahraman = String(p.karakter || "").trim();
  if (yan.length !== 1 || !TEKTIR.test(kahraman) || !TEKTIR.test(String(yan[0].tarif || "").trim())) return p;
  const sahneler = p.sahneler.map((x) => (typeof x?.prompt === "string" && UCU_SOZU.test(x.prompt) && !BIRI_DAHA.test(x.prompt) ? { ...x, prompt: x.prompt.replace(UCU_SOZU, "both of them") } : x));
  return sahneler.some((x, i) => x !== p.sahneler[i]) ? { ...p, sahneler } : p;
}
// "Key object: the red spot, a bright red, smooth skin patch located on the throat of the father stork" (357. deneme): bedenin izi ya da uzvu
// eşya kartına yazılınca masada duran bir benek, kopuk bir kuyruk çizilir. İz zaten sahibinin tarifindedir; eşya kartı düşer. Tahta el, uçağın kanadı, haritadaki işaret eşyadır; sargılı pati (252) sahibinin tarifine eklenir.
const BEDEN_IZI = K.i`\b(?:spot|mark|birthmark|scar|stripe|mole|freckle|paw|ear|tail|wing|beak|muzzle|hoof|hand|foot|leg|arm|finger)s?$`, BEDENDE = K.i`\b(?:skin|fur|furry|plumage|feathered|throat|neck|cheek|forehead|chin|wrist|shoulder|chest|belly|paw|snout|muzzle)\b`;
const ESYADA_IZ = K.i`\b(?:wood|wooden|carved|stone|marble|bronze|iron|steel|metal|brass|plastic|porcelain|clay|paper|map|wall|door|doorframe|floor|cloth|fabric|leather|aircraft|airplane|plane|glass|bottle|vase|jar|crystal|mirror|wax|ceramic|toy|doll|puppet|robot|statue|clock|prosthetic|costume|glove|stuffed|bandage[ds]?|bandaged|cast|sling|collar|keychain|ring|ink|paint(?:ed)?|chalk)\b`;
// "the little brother's wrist, a small, pale wrist with a thin blue fabric bracelet" (375. deneme): kişinin bileği eşya kartına yazılınca kopuk bir el çizilir. Kart düşer, bilekteki bileklik sahibinin tarifine geçer.
const KISININ_UZVU = K.i`^(?:the\s+)?((?!(?:[\w-]+\s+)*(?:doll|statue|puppet|clock|robot|mannequin|toy|scarecrow|snowman|figure|teddy)['’])(?:[\w-]+\s+){0,3}?[\w-]+)['’]s?\s+(?:(?:[\w-]+)\s+){0,2}?(?:wrists?|hands?|arms?|faces?|shoulders?|ankles?|fingers?|palms?|cheeks?|knees?|legs?|foot|feet|hair|eyes?)$`;
const UZUVDAKI = K.i`\bwith\s+(an?\s+(?:[\w-]+,?\s+){0,4}?(bracelet|ring|watch|wristband|anklet))\b`;
export const kisininUzvu = (p) => {
  const ad = String(p?.nesne?.ad || "").trim(), kim = ad.match(KISININ_UZVU)?.[1]?.toLowerCase();
  if (!kim || /\b(?:wooden|wood|prosthetic|carved|stone|marble|bronze|iron|steel|metal|porcelain|clay|plaster|mechanical|robotic|artificial)\b/i.test(`${ad} ${String(p.nesne.tarif || "").split(/\bwith\b/)[0]}`)) return p;
  const takili = String(p.nesne.tarif || "").match(UZUVDAKI), ekle = (k) => (takili && typeof k?.tarif === "string" && String(k.ad || "").toLowerCase().replace(/^(?:the|an?)\s+/, "") === kim && !new RegExp(`\\b${takili[2]}\\b`, "i").test(k.tarif) ? { ...k, tarif: `${k.tarif.replace(/[.\s]+$/, "")}, ${takili[1]} on one ${/ring/i.test(takili[2]) ? "finger" : /anklet/i.test(takili[2]) ? "ankle" : "wrist"}` } : k);
  return { ...p, nesne: null, ikinci: ekle(p.ikinci), ucuncu: ekle(p.ucuncu) };
};
export const bedeninIzi = (p) => (p?.nesne?.ad && BEDEN_IZI.test(String(p.nesne.ad).trim()) && BEDENDE.test(String(p.nesne.tarif || "")) && !ESYADA_IZ.test(`${p.nesne.ad} ${p.nesne.tarif}`) ? { ...p, nesne: null } : p);
// "The baby stork flaps its wings frantically, jumping repeatedly in place ... Close-up of the face" (357. deneme): beş saniye yalnız gaga görünür, çırpılan kanat kadrajın dışında kalır. Bütün bedeniyle iş yapan hayvanın yüz çekimi açılır.
const HAYVAN_BEDENI = K.i`^(?!(?:(?:an?|the|one|its)\s+)?(?:(?:single|small|big|cold|warm|thin|last|first)\s+)?(?:tears?|water|sweat|rain|wind|dust|sand|snow|light|drops?|river|stream|shadow|crack)\b)[^.]*?\b(?:flaps?|flapping|jumps?|jumping|leaps?|hops?|hopping|runs?|running|gallops?|swims?|swimming|flies|flying|climbs?|digs?|digging|pounces?|trots?|dives?|glides?|soars?|sprints?|hauls?|hauling|drags?|dragging|tugs?|tugging|heaves?|pushes|pulls|rolls\s+(?:over|onto))\b`, HAYVAN_YUZU = K.i`\b(?:(?:extreme|tight|big)\s+)?close-?up(?:\s+shot)?\s+(?:of|on)\s+(?:the|its|his|her)\s+(?:[\w'’-]+\s+){0,3}?(?:face|eyes?|expression|head)\b|\b(?:three-quarter\s+)?front\s+tracking\s+shot\s+showing\s+(?:the|its|his|her)\s+whole\s+face\b(?![^.]*\bmoving\s+back\b)`;
export const hayvanBedeni = (prompt) => (HAYVAN_YUZU.test(String(prompt || "")) && HAYVAN_BEDENI.test(String(prompt).split(/(?<=[.!?])\s+/)[0]) ? prompt.replace(HAYVAN_YUZU, (c) => `${/^[A-Z]/.test(c) ? "M" : "m"}edium wide ${/tracking/i.test(c) ? "tracking shot from the side" : "shot"}, its whole body in the frame`) : prompt);

// "The dog bowl sits beneath the descending weight": kabın adındaki köpek filmin köpeği sayıldı, yalnız yüzün göründüğü sahneye köpeğin tarifi de
// yazıldı. Köpeğin kendisi filmdeyse eşyasının adından düşer; pod da kişiyi bu addan tanır. "The dog's collar" köpeğin üstündedir, kalır.
const HAYVANIN = "dog|puppy|cat|kitten|horse|pony|bird|goat|lamb|rabbit", HAYVAN_ESYASI = "bowl|dish|leash|bed|toy|food|cage|kennel|crate|basket|blanket";
export function hayvanEsyasi(p) {
  const adlar = [p?.karakter, p?.ikinci?.ad, p?.ikinci?.tarif, p?.ucuncu?.ad, p?.ucuncu?.tarif].map((x) => String(x || "").split(",")[0]).join(" ").toLowerCase();
  const tur = HAYVANIN.split("|").filter((x) => new RegExp(`\\b${x}\\b`).test(adlar)).join("|");
  if (!tur || !Array.isArray(p.sahneler)) return p;
  const r = new RegExp(`\\b(?:${tur})\\s+((?:(?:old|small|empty|metal|ceramic|wooden|leather|red|blue|torn)\\s+){0,2})(${HAYVAN_ESYASI})(s?)\\b`, "gi");
  const yaz = (x) => (typeof x === "string" ? x.replace(r, "$1$2$3") : x);
  return { ...p, dunya: yaz(p.dunya), ...(p.nesne ? { nesne: { ...p.nesne, ad: yaz(p.nesne.ad), tarif: yaz(p.nesne.tarif) } } : {}), sahneler: p.sahneler.map((x) => (x ? { ...x, prompt: yaz(x.prompt), ...(x.ara ? { ara: yaz(x.ara) } : {}) } : x)) };
}
// "The dog trots happily toward them ... Waist-up medium shot": pod bel üstü çekimi "göğsün altı kadraj dışında" diye çizdirir, yerdeki köpek ya hiç
// görünmez ya da göğüs boyunda çizilir (yerel 13 hayvanlı sahnenin 6'sı). Ayakta duran insanın yanında yerde iş gören küçük hayvan varsa çekim dize iner.
// Kucaktaki, masadaki, sarılınan hayvan ve diz çöken kahraman bel üstü çekime sığar: onlara dokunulmaz.
const YER_HAYVANI = "dog|puppy|hound|wolf|fox|cat|kitten|goat|lamb|sheep|piglet|pig|rabbit|tortoise|turtle|hedgehog|duckling|duck|goose|penguin";
const YERDE_YAPAR = "shiver|tremble|cower|huddle|trot|run|walk|wag|stand|sit|lie|wait|sniff|bark|watch|circle|follow|jump|leap|rest|dig|paw|bound|emerge|scamper|dart|limp|dash|rush|stop|freeze|crouch|step|stay|move|hop|pad|bounce|curl|approach|shake|struggle|bend|sleep|lift|turn|kick|lick|drag|push|pull|nudge|creep|slink|crawl|slide|roll|scratch|chase|pounce|eat|drink";
const YERDEKI = tembel(() => new RegExp(`\\b(?:the|a|an|his|her|their)\\s+(?:[\\w-]+\\s+){0,2}?(?:${YER_HAYVANI})(?:,\\s+an?\\s+[^,.;]{3,60}(?:,\\s+[^,.;]{3,40})?,)?\\s+(?:(?:\\w+ly|still)\\s+)?(?:${YERDE_YAPAR.split("|").map((x) => `${x}(?:s|es|ning|ting|ping|ging|ing)?`).join("|")}|carr(?:y|ies|ying)|lying|running|sitting|circling|bouncing|emerging|moving|freezing|shaking|struggling|sliding|chasing|pouncing|nudging)\\b|\\b(?:and|with)\\s+(?:the|his|her|their)\\s+(?:\\w+\\s+)?(?:${YER_HAYVANI})\\s+(?:together|beside|at\\s+(?:his|her|their)\\s+(?:feet|side|heels))\\b|\\b(?:stands?|standing)\\s+(?:near|beside|next\\s+to|over|behind)\\s+(?:the|his|her|their)\\s+(?:[\\w-]+\\s+){0,2}?(?:${YER_HAYVANI})\\b(?!['’])`, "gi"));
const YUKARIDA = tembel(() => new RegExp(`\\b(?:hold|hug|embrac|cradl|carr[yi]|lift|clutch|scoop|pick|pull|strok|pet|pat|grip|gather)\\w*\\s+(?:up\\s+)?(?:[\\w'’-]+\\s+){0,5}?(?:${YER_HAYVANI})\\b|\\b(?:arms?|hands?)\\s+(?:wrapped\\s+)?(?:around|on|against)\\s+(?:[\\w'’-]+\\s+){0,3}?(?:${YER_HAYVANI}|each|them)\\b|\\b(?:into|in|against|on|onto|to)\\s+(?:his|her|their)\\s+(?:arms|lap|chest|shoulders?)\\b|\\b(?:${YER_HAYVANI})\\b[^.;]*\\b(?:on|onto|atop|inside|in)\\s+(?:the|a|an|his|her|its)\\s+(?:[\\w-]+\\s+){0,3}?(?:bench|workbench|table|counter|shelf|window\\s?sill|sill|ledge|branch|roof|desk|bed|sofa|couch|chair|stool|crate|barrel|rock|boulder|wall|railing|saddle|cart|seat|basket|boat|deck)\\b`, "i"));
export const ALCALDI = K.i`\b(?:kneel\w*|knelt|crouch\w*|squat\w*|sits?|sitting|seated|lies|lying|crawl\w*|bends?|bending|swims?|swimming|drives?|driving|steers?|rides?|riding|rows?|rowing|on (?:his|her|their|one) knees?|on all fours|lower(?:s|ing) (?:him|her)self)\b`;
// "The handcart sits in the center, the little brother stands beside him, the dog sits near them ... Waist-up medium shot" (111. deneme): oturan araba kahramanın çömeldiğini göstermez.
export const DURAN_ESYA = K.gi`\b(?:the|a|an|his|her|its)\s+(?:[\w-]+\s+){0,3}?(?:\w*cart|wagon|sled|boat|box|chest|crate|barrel|basket|bucket|bag|sack|lantern|lamp|table|bench|chair|stall|stone|rock|boulder|log|ladder|rope|kite|drum|bowl|jar|pot|kettle|tool|hammer|wheel|plank|book|map|hat|house|hut|cabin|village|workshop|bridge|road|street|sea|river|lake)s?\s+(?:now\s+|still\s+)?(?:sits?|lies|lie|(?:is|are)\s+(?:sitting|lying))\b`;
export const BEL_USTU = K.gi`\b(?:waist-?up(?:\s+medium)?|medium(?:\s+waist-?up)?)(?=\s+(?:(?!(?:wide|close|long|full)\b)[\w-]+\s+){0,2}shot\b)`;
const BEDENLE = tembel(() => new RegExp(`^(?!(?:the|an?)\\s+(?:[\\w-]+\\s+){0,2}?(?:${YER_HAYVANI})\\b)(?:[A-Z][a-z]+(?:ed|ing)?,\\s+)?(?:he|she|they|the\\s+(?:[\\w-]+\\s+){0,2}?[\\w-]+)(?:\\s+and\\s+(?:the|his|her)\\s+(?:[\\w-]+\\s+){0,2}?[\\w-]+)?\\s+(?:[a-z]+ly\\s+)?(?:push|pull|strain|heav|climb|drag|haul|lift|shov|run|rush|sprint|rac|dash|leap|jump|swing|shoulder|strid|walk|trudg|wad|stumbl|charg|hurr)(?:e?s|ies)?\\b`, "i"));
const YUZ_CEKIMI = K.gi`\b(?:(?:extreme|tight)\s+)?close-?up(?:\s+(?:handheld|tracking|steadicam|dolly))?(?:\s+shot)?(?!\s+(?:of|on)\s+(?!(?:the|his|her)\s+(?:[\w-]+\s+)?(?:face|eyes|expression)\b))(?:\s+(?:of|on)\s+(?:the|his|her)\s+(?:[\w-]+\s+)?(?:face|eyes|expression)\b)?`;
// "The donkey climbs the stone steps with trembling legs ... Close-up of the face" (100. deneme): işi yapan hayvandır, tırnağı ve basamak yüz çekiminde görünmez; üstelik karede
// önce insanın tarifi yazdığından yüz onun yüzü çizilir. Yürüyen, tırmanan hayvanla başlayan sahne bütün bedeni gösterir; yüzü dönen, bakan hayvanın yakın çekimi kalır.
const HAYVAN_OZNE = tembel(() => new RegExp(`^(?:The|His|Her|Their|An?)\\s+(?:[\\w-]+\\s+){0,2}?(?:${YER_HAYVANI}|donkey|mule|horse|mare|stallion|foal|pony|camel|ox|cow|calf|bull|buffalo|deer|reindeer|bear|lion|tiger|elephant)\\s+(?:[a-z]+ly\\s+)?(?:climbs|gallops|trots|runs|leaps|jumps|pulls|drags|hauls|charges|races|sprints|swims|bounds|walks|scrambles|steps|digs|plods|trudges)\\b(?!\\s+(?:[a-z]+ly\\s+)?(?:beside|behind|after|past|along|alongside|near|next|around|ahead)\\b)`));
// "The dragon spreads its colossal, leathery wings ... Waist-up medium shot" (87. deneme): kanadını açan ejderha göğüs kadrajına da dize inen kadraja da sığmaz.
const DEV_CANLI = K.i`\bthe\s+(?:[\w-]+\s+){0,2}?(?:dragon|wyvern|griffin|phoenix|whale|elephant|mammoth|dinosaur|kraken|sea\s+serpent|colossus|giant\s+(?:eagle|bird|squid|octopus|robot))\s+(?:\w+ly\s+)?(?:(?:spreads|unfolds|opens|unfurls|beats|flaps)\s+(?:its|his|her)\s+(?:[\w-]+,?\s+){0,3}?wings|lands|soars|swoops|rears|breaches|lifts\s+off|takes\s+(?:off|flight)|rises|emerges)\b`;
export function hayvanKadraji(prompt) {
  const metin = String(prompt || "");
  if (DEV_CANLI.test(metin)) return metin.replace(BEL_USTU, (x) => `${/^[A-Z]/.test(x) ? "W" : "w"}ide`);
  const oznesi = HAYVAN_OZNE.test(metin) ? metin.replace(YUZ_CEKIMI, (x) => `${/^[A-Z]/.test(x) ? "M" : "m"}edium wide shot`) : metin;
  if (oznesi !== metin) return oznesi;
  YERDEKI.lastIndex = 0;
  if (!YERDEKI.test(metin) || YUKARIDA.test(metin) || ALCALDI.test(metin.replace(YERDEKI, " ").replace(DURAN_ESYA, " "))) return prompt;
  const genis = metin.replace(BEL_USTU, (x) => `${/^[A-Z]/.test(x) ? "M" : "m"}edium wide`);
  // "He pushes against the stone with his entire weight ... The dog trots toward the crack ... Close-up of the face" (98. deneme): bütün bedenle yapılan iş ve
  // yerdeki köpek yüz çekimine sığmaz, köpek adamın yanağında çizilir. Duran, bakan kahramanın yüz çekimi kalır.
  return BEDENLE.test(genis) ? genis.replace(YUZ_CEKIMI, (x) => `${/^[A-Z]/.test(x) ? "M" : "m"}edium wide shot`) : genis;
}
// "...; he carries a heavy, rusted iron baseball bat" karakterin sabit tarifinde, aynı sopa bir de ana nesne satırında (31 Aralık, 84. deneme): sopa iki kez çizilir ve elden bırakıldığı
// sahnede de elde kalır. Ana nesneyle aynı eşyaysa ve bir sahne onu zaten anıyorsa tariften çıkar; bavul, baston gibi başka eşya kalır.
const TASIDIGI = K.i`\s*(?:[;,]\s*(?:(?:and|while)\s+)?|\.\s+)(?:(?:he|she)\s+(?:always\s+|usually\s+)?(?:carries|holds|grips|clutches|is\s+(?:carrying|holding|gripping|clutching))|carrying|holding|gripping|clutching)\s+((?:an?|the|his|her)\s+[^;.]*?)(?=\s*(?:[;.]|,\s+(?:and\s+)?(?:wearing|with|he|she)\b|$))`;
export function elindekiNesne(p) {
  const karakter = String(p?.karakter || ""), m = karakter.match(TASIDIGI), ad = String(p?.nesne?.ad || "").toLowerCase().match(/[a-z]+(?=\s*$)/)?.[0] || "";
  if (!m || ad.length < 3 || !Array.isArray(p.sahneler) || !p.sahneler.some((x) => new RegExp(`\\b${ad}\\b`, "i").test(String(x?.prompt || "")))) return p;
  // Aynı cümlede başka bir eşya da taşınıyorsa ("a bat and a lantern") cümle olduğu gibi kalır.
  if (/\band\s+(?:an?|the|his|her)\s/i.test(m[1])) return p;
  // Taşınan şey eşyanın kendisi olmalı: "a brown leather bag with a red letter sticking out" çantadır, mektup konusunda da kalır.
  const [bas] = m[1].match(new RegExp(`^.*?\\b${ad}\\b`, "i")) || [];
  if (!bas || /\b(?:with|of|in|inside|containing|holding|full|from)\b|,\s+(?:an?|the|his|her)\s/i.test(bas)) return p;
  const kalan = m[1].slice(bas.length).replace(/^[^,]*/, ""); // parça ilk virgülde biter: ardındaki "grey hair" kahramanındır
  return { ...p, karakter: karakter.replace(m[0], () => kalan) };
}
// "Her breath heavy and visible" gündüz, spor salonunda (31 Aralık, 88. deneme): ağızdan çıkan buhar ayaz çizdirir. Soğuk hiç anılmıyorsa ve yer kapalı ya da sıcaksa düşer.
const NEFES_BUHARI = K.gi`\b(breath(?:ing)?\s+(?:(?:is|was|comes?)\s+)?(?:heavy|labou?red|ragged|quick|fast))(?:\s+and|,)\s+visible\b(?:\s+in\s+the\s+(?:still\s+|warm\s+)?air)?`;
// "Breath visible in the cool air" yanan demirci ocağının başında (30 Aralık canlı paketi): tek soğuk söz buharın kendi sözüdür.
const NEFESI_GORUNEN = K.gi`,?\s*(?:and\s+)?(?:(?:his|her|their)\s+)?breath\s+(?:is\s+)?visible\s+in\s+the\s+(?:cool|cold|chilly|still|warm)\s+(?:[\w-]+\s+)?air(?=\s*[,.;])`;
const ATES_BASI = K.i`\binterior\b[^.]*\b(?:forge|smithy|foundry|bakery|kitchen|boiler)\b|\b(?:glowing|burning|blazing|crackling|roaring)\s+(?:forge|hearth|fire(?:place)?|furnace|oven|stove)\b`;
const SOGUK_SOZ = K.i`\b(?:cold|cool|chill\w*|freez\w*|frozen|frost\w*|frigid|snow\w*|ic[ey]|winter\w*|blizzard|glaci\w*|arctic|misty?|foggy?|night|dawn)\b`;
export function buharsizNefes(paket) {
  const sahnesi = Array.isArray(paket?.sahneler) ? paket.sahneler : [], ocakli = ATES_BASI.test([paket?.dunya, ...sahnesi.map((x) => x?.prompt)].join(" ")) && !SOGUK_SOZ.test([paket?.dunya, ...sahnesi.map((x) => String(x?.prompt || "").replace(NEFESI_GORUNEN, ""))].join(" "));
  const p = ocakli ? { ...paket, sahneler: sahnesi.map((x) => (typeof x?.prompt === "string" ? { ...x, prompt: x.prompt.replace(NEFESI_GORUNEN, "") } : x)) } : paket;
  if (!Array.isArray(p?.sahneler) || !/\binterior\b|\b(?:midday|noon|sunny|summer|desert|tropical|warm)\b/i.test(String(p.dunya || "")) || SOGUK_SOZ.test([p.dunya, ...p.sahneler.flatMap((x) => [x?.yer, x?.prompt])].join(" "))) return p;
  return { ...p, sahneler: p.sahneler.map((x) => (typeof x?.prompt === "string" ? { ...x, prompt: x.prompt.replace(NEFES_BUHARI, "$1") } : x)) };
}
// Balıkçı martının kanadını fileyle sarıyor, on saniye sonra martı göğe yükseliyor (31 Aralık). İyileşmesi ya da geçen zaman anlatılıyorsa olur.
const KUS_TR = "(?:kuş(?!a[kt]|k)|martı|kartal|şahin|güvercin|serçe|leyle[kğ]|karga|baykuş|kırlangı[çc]|turna|kuğu|papağan|örde[kğ]|albatros|atmaca)";
// Kanat kuşun olmalı: "pencerenin kırık kanadını", "değirmenin kanadını", "kanadı kırık uçağı", "yavrusunu kanadıyla sararak" sayılmaz (denetim, #831).
// Araya başka bir nesne girerse ("kanadını tutup yelkeni bağlar") sarılan kanat değildir.
const KUSUN = `(?<!\\p{L})(${KUS_TR})(?:n?[ıiuü]n|\\s+(yavru)sunun)\\s+(?:(?:kırık|kırılan|yaralı|kanayan|incinen|incinmiş|sol|sağ|tek|bir|ıslak|küçük|minik)\\s+)*`;
const ARADA = "(?:(?:eski|kendi|iki|yeni|kuru|sıkı|gazlı|pamuklu|ilaçlı|yünlü|kırmızı|sarı|mavi|\\p{L}*[^ıiuü\\s\\p{P}])\\s+){0,5}?";
const SARAR_FIILI = "(?:sar(?:ar|ıp|ıyor|arak|mala\\p{L}*|maya|dı)|bağla\\p{L}*|sabitle\\p{L}*|düğüml\\p{L}*|dola(?:r|yıp|yarak|maya|dı)|alçı\\p{L}*)";
const KANAT_SARAN = [
  tembel(() => new RegExp(`${KUSUN}kana(?:dını|tlarını)\\s+${ARADA}${SARAR_FIILI}`, "u")),
  tembel(() => new RegExp(`${KUSUN}kana(?:dına|tlarına)\\s+(?:\\p{L}+\\s+){0,3}?(?:atel|bandaj|sargı|bez|alçı|kumaş|mendil)\\p{L}*\\s+(?:sar|tak|bağla|yap|koy|dola)`, "u")),
  tembel(() => new RegExp(`${KUSUN}(?:kanadı\\s+(?:kırık|kırıl|yaralı|sarılı|sarılır)|(?<=(?:kırık|kırılan|yaralı|kanayan|incinen|incinmiş)\\s+)kana[dt])(?!\\p{L}*yl[ae])`, "u")),
  tembel(() => new RegExp(`(?<!\\p{L})(?:kanadı\\s+(?:kırık|kırılan|kırılmış|yaralı|sarılı|incinmiş)|(?:kırık|yaralı)\\s+kanatlı)\\s+(?:(?:bir|küçük|minik|yaşlı|genç|beyaz|siyah|gri|zavallı|ürkek|yaralı|yabani|vahşi|dev|yalnız|(yavru))\\s+)*(${KUS_TR})`, "u")),
];
const UCUS = "(?:havalan(?:ır|ıp|dı|ıyor|arak)|kanat çırp(?:arak|ıp|ar|tı|ıyor)|(?:gökyüzüne|göğe|göklere|havaya) (?:doğru )?(?:yüksel|süzül|karış|uç)\\p{L}*|uç(?:up|ar|arak|uyor|tu)(?!\\p{L}))";
const KUS_UCAR = tembel(() => new RegExp(`(?<!\\p{L})${KUS_TR}[^.!?]*(?<!\\p{L})${UCUS}`, "u"));
// Uçan kuşun kendisidir: kuş yalın ve tekildir, uçuşa kadar başka bir özne geçmez ("kuş kutuda uyurken helikopter havalanır").
const KENDI_UCAR = tembel(() => new RegExp(`(?<!\\p{L})(?:(yavru)\\s+)?(${KUS_TR})(?:\\s+(yavru)su)?,?\\s+(?:(?:bir|an|kez|kere|ilk|son|tekrar|yeniden|yine|sonunda|özgür|doğru|artık|kanat|ağır|usul|\\p{L}+(?:[dt][ae]n?|[ynlcç][ae]|[ıiuü]p|[ae]r[ae]k|n?[ıiuü]n|[yn][ıiuü])),?\\s+){0,7}?${UCUS}`, "u"));
const IYILESIR = K.u`iyileş|günler|haftalar|aylar|ertesi|bahar|(?:gün|hafta|ay|yıl)\s+sonra|zamanla`;
/** Kanadı kırık ya da yeni sarılmış kuşu aynı filmde uçuran olay; yoksa "". Konu uçmasını istiyorsa, başka bir kuş uçuyorsa kalır. */
export function sariliUcan(konu, hikaye) {
  const olay = (hikaye?.sahneler || []).map((x) => kucuk(`${x?.olay || ""}. ${x?.seslendirme || ""}`)), k = kucuk(String(konu || ""));
  if (KUS_UCAR.test(k) || IYILESIR.test(`${k} ${olay.join(" ")}`)) return "";
  const kus = (x, desenler) => { for (const d of desenler) { const m = x.match(d); if (m) { const g = m.slice(1).filter(Boolean), y = g.includes("yavru"); return { ad: g.find((z) => z !== "yavru").slice(0, 4), y }; } } return null; };
  let sarili = kus(k, KANAT_SARAN);
  for (let i = 0; i < olay.length; i++) {
    const ucan = sarili && kus(olay[i], [KENDI_UCAR]);
    if (ucan && ucan.y === sarili.y && (ucan.ad === sarili.ad || [ucan.ad, sarili.ad].includes("kuş"))) return String(hikaye.sahneler[i].olay || "").trim();
    sarili ||= kus(olay[i], KANAT_SARAN);
  }
  return "";
}
// "Seksen yaşındaki usta dev sütunu ağır ağır kaldırırken" (31 Aralık): tonlarca ağırlığı çıplak elle hiç kimse kaldıramaz. Devrileni omuzuyla tutmak, itmek ve
// makara, halat, kaldıraç kullanmak olur; güçlü yaratık, robot ve büyü de olur.
// Kaldırılan o olmalı: "dev heykeli örten bezi", "dev heykeli selamlayıp şapkayı", "dev sütunu temizlerken fırçayı kaldırır" sayılmaz (denetim, #831).
const DEV_YUK = K.u`(?<!\p{L})(?:dev|devasa|koca(?:man)?|tonluk|tonlarca)\s+(?:(?:bir|taş|mermer|granit|bronz|demir|antik|eski|kırık|çatlak|yosunlu|devrilen|devrilmiş|düşen|gri|siyah|beyaz)\s+){0,2}?(?:sütun(?:u|ları)|heykel(?:i|leri)|kaya(?:yı|ları)|anıt(?:ı|ları)|obeliski|blo(?:ğu|kları))\s+(?:(?:iki|kendi|başının|(?!\p{L}*(?:[ıiuü]p|[ae]r[ae]k|ken|[ıiuü]nc[ae]|n[ıiuü]n|m[ae]k|için)\s)\p{L}*[^ıiuü\s\p{P}])\s+){0,4}?(?:\p{L}+[ae]r[ae]k\s+)?(?:kaldır(?!ım|aç|am|ıl)|sırtla(?!n))\p{L}*`;
const YUK_ALETI = K.u`makara|kaldıraç|manivela|levye|halat|vinç|kriko|palanga|zincir|rampa|tomruk|(?<!\p{L})(?:fil|öküz|at)(?:ler|lar)?(?!\p{L})|robot|(?<!\p{L})dev(?=\s+(?:adam|yaratık|goril|ayı))|ejderha|büyü(?!k)|sihir|süper|tanrı|herkül|mitoloj|kaldıramaz|kaldıramı`;
/** İnsanın çıplak elle dev bir sütunu, kayayı kaldırdığı olay; yoksa "". */
export function devKaldiran(konu, hikaye) {
  if (YUK_ALETI.test(kucuk([konu, ...(hikaye?.sahneler || []).map((x) => x?.olay)].join(" ")))) return "";
  return String((hikaye?.sahneler || []).find((x) => DEV_YUK.test(kucuk(x?.olay)))?.olay || "").trim();
}
// "They crouch from left to right toward the sealed door": yön kalıbı çömelmiş, diz çökmüş, duran kişiye de yazılmış. Yürümeyen kişi hedefe bakar.
const DURAN_YON = K.gi`\b(crouch(?:es)?|kneels?|squats?|stands?|sits?)\s+from\s+(?:left\s+to\s+right|right\s+to\s+left)\s+(?:in)?to(?:wards?)?\s+(?=(?:the|a|an|his|her|their)\s)`;
// "He kneels on the rocks, struggling to wrap the old net around the bird from right to left toward the sea", "He saws a sliver of wood from left to right
// toward the workbench": yürüyüş kalıbı elle yapılan işe yazılmış (yerel 34 kısa filmin 7'si). Yer değiştiren, taşıyan, iten kahramanın yönü kalır.
const EL_ISI_YONU = K.i`^((?:[^.]{0,40}?,\s+)?(?:he|she|they|the\s+(?:[\w-]+\s+){1,3}?)\s*(?:kneels?|crouch(?:es)?|squats?|sits?|(?:leans?|bends?|hunch(?:es)?|stoops?)\s+(?:\w+ly\s+|close\s+)?over|sands?|saws?|sews?|stitch(?:es)?|carves?|kneads?|polish(?:es)?|hammers?|knits?|ties?|knots?|wraps?|mends?|repairs?|paints?|(?:pull|mov|push|guid|draw|work|driv|slid|pass|weav)(?:e?s|es)?\s+(?:a|the|his|her)\s+(?:[\w-]+\s+){0,2}(?:needle|paintbrush|brush|chisel))\b[^.]*?)\s+from\s+(?:left\s+to\s+right|right\s+to\s+left)(?:\s+(?:in)?to(?:wards?)?\s+(?:the|a|an|his|her|their)\s+(?:(?!(?:and|as|while)\b)[^\s.,;]+\s*){1,5})?(?=\s*[.,;]|\s+(?:and|as|while)\b|$)`;
const YER_DEGISTIREN = K.i`\b(?:roll|slid|rid|driv|row|paddl|steer|sail|fl(?:y|ies)|glid|rac|mov|drift|float|run|walk|march|climb|crawl|swim|push|pull|drag|haul|carr|lift|throw|swing|toss|pass|slip|skid|turn|look|gaz|star|glanc|crossing|spin|gallop|trot|canter|horse(?!sho)|pony|donkey|camel|sled(?!ge)|sleigh|cart|wagon|ski|skat|surf|leap|jump|dash|sprint|rush|chas)\w*\b`;
// "He crouches behind the wall as the enemy patrol from left to right": yön yan cümledeki devriyenindir (denetim, #831).
const BASKA_OZNE = K.i`\b(?:as|while|when|where|until|before)\s+(?!(?:he|she|they)\b)`;
const eldeYonsuz = (c) => { const m = c.match(EL_ISI_YONU); return m && !BASKA_OZNE.test(m[1]) && !YER_DEGISTIREN.test(m[1].replace(/\b(?:pull|mov|push|guid|draw|work|driv|slid|pass|weav)(?:e?s|es)?\s+(?:a|the|his|her)\s+(?:[\w-]+\s+){0,2}(?:needle|paintbrush|brush|chisel)\b/i, "")) ? c.replace(EL_ISI_YONU, (x, bas) => bas) : c; };
// "He hauls the heavy fishing net from right to left toward the wooden box" (kutu ağın içinde), "They push the ancient seal aside from right to left toward the
// metal rod" (çubuk elinde): yön kalıbının hedefine ana nesne yazılmış. Yeri dünyada yazılmayan, elde ya da işin içinde olan ana nesneye doğru çekilmez, itilmez.
const NESNEYE = K.i`^((?:[^.]{0,40}?,\s+)?(?:he|she|they|the\s+(?:[\w-]+\s+){1,3}?|he\s+and\s+[^.,]{3,40}?)\s*(?:haul|pull|push|drag|heav|lift|tug|shov)(?:e?s|es|e)?\s+(?:the|a|an|his|her|their)\s+[^.,;]*?)\s+from\s+(?:left\s+to\s+right|right\s+to\s+left)\s+towards?\s+(?:the|a|an|his|her|their)\s+([^.,;]+?)(?=\s*[.,;]|$)`;
const nesneyeYonsuz = (p) => { const ad = String(p.nesne?.ad || "").trim().toLowerCase().replace(/^(?:the|an?)\s+/, ""), son = ad.split(/\s+/).at(-1); return (c) => { const m = son && c.match(NESNEYE); return m && m[2].toLowerCase() === ad && !new RegExp(`\\b${son}\\b`, "i").test(`${p.dunya || ""} ${m[1]}`) ? c.replace(NESNEYE, (x, bas) => bas) : c; }; };
// "Leaning his weight into the knots from left to right toward the net", "eyes fixed on the crashing waves from right to left": yaslanan bedenin, bakan gözün yönü olmaz.
const YERINDE_YON = K.gi`\b((?:pull|draw|tug|haul|reel)(?:s|ing)\s+(?:the|a|his|her)\s+(?:[\w-]+\s+){1,3}towards?\s+(?:himself|herself|(?:his|her)\s+(?:chest|body))|(?:leaning|pressing|throwing|putting)\s+(?:his|her|their)\s+(?:[a-z]+\s+)?weight\s+(?:in|on)?to\s+the\s+[\w-]+|eyes\s+(?:fixed|locked|focused)\s+on\s+(?:(?!\b(?:as|while|who|that|moving|running|crossing|drifting|flying|passing|sweeping|rolling|sailing)\b)[^,.;])*?)(?<!ing)\s+from\s+(?:left\s+to\s+right|right\s+to\s+left)(?:\s+towards?\s+(?:the|a|an|his|her)\s+(?:(?!(?:and|as|while)\b)[^\s.,;]+\s*){1,4})?(?=\s*[.,;]|\s+(?:and|as|while)\b|$)`;
export const yonsuzDuran = (p) => (Array.isArray(p?.sahneler) ? { ...p, sahneler: p.sahneler.map((x) => (typeof x?.prompt === "string" ? { ...x, prompt: x.prompt.replace(DURAN_YON, "$1 facing ").replace(YERINDE_YON, "$1").split(/(?<=[.!?])\s+/).map(eldeYonsuz).map(nesneyeYonsuz(p)).join(" ") } : x)) } : p);
// "A violet silk scarf wrapped loosely around her neck" sabit tariftedir, sonra aynı atkı kuzunun beline bağlanır: kahraman boynunda ikinci bir atkıyla çizilir.
// Parça tariften çıkar; kullanıldığı sahneye dek üstünde olduğunu sahnenin kendisi söyler. Sonradan yine takılıyorsa ya da takıldığı yer yazılmamışsa dokunulmaz.
const PARCA_ADI = "scarf|shawl|sash|belt|bandanna|bandana|kerchief|handkerchief|ribbon|apron|scrap|cloth|turban|headscarf|strap|cord|rope|twine|strip|lace|bandage|chain";
const USTU = "(?:his|her)\\s+(?:\\w+\\s+)?(?:neck|waist|shoulders?|wrist|head|hips|hair|arm|chest|(?:hem|sleeve|cuff|collar|lapel|pocket|belt)\\b)";
const BAGLI = "(?:tied|wrapped|knotted|draped|looped|slung|wound|coiled|fastened|buckled)";
// "She pulls the scarf tighter", "over her nose against the dust", "around the lower half of her face": atkı sahibinin üstünde kalır (denetim, #826).
// Verilmiş sayılması için çıkarıldığı, yırtıldığı ya da başka bir şeye bağlandığı açıkça yazmalıdır.
const BEDENI = "(?:neck|waist|shoulders?|wrists?|head|hips?|hair|arms?|chest|face|nose|mouth|chin|ears?|eyes?|lips|cheeks?|forehead|throat|body|hands?|fingers?|palms?|legs?|knees?|ankles?)";
const BASKA_YER = `(?:its|(?:the|an?)(?!\\s+(?:[\\w-]+\\s+){0,2}(?:${BEDENI}|side|left|right|front|back)\\b))\\s(?![^.;,]*\\b(?:his|her|their)\\s+(?:[\\w-]+\\s+){0,2}${BEDENI}\\b)`, BASKASINA = `(?:\\w+ly\\s+)?(?:around|to|onto|over|across)\\s+${BASKA_YER}`;
// "He pulls his mustard yellow scarf from his neck to cover the fox's head" (31 Aralık): atkı ana nesne değil, sabit tarifte yalnız "a single mustard yellow
// scarf" yazıyor. Boynundan çıkarıp verdiği atkı o sahnede hem boynunda hem elinde çizilir; çıkardığı sahneden sonra tarifte durmaz.
const BOYUN_PARCASI = K.i`\s*[;,]\s*(?:and\s+)?(?:with\s+)?(?:one|an?)\s+(?:single\s+)?((?:[\w-]+\s+){0,4}(scarf|shawl|bandanna|bandana|kerchief))(\s+(?:is\s+)?(?:tied|wrapped|knotted|draped|looped|slung|wound)\s+[^;,.]*\b(?:his|her)\s+(?:neck|shoulders?))?(?=\s*[;,.]|\s*$)`;
// "his neck" kahramanın boynudur: söz "The second hunter ..." cümlesinin ardına düşerse atkı onun boynuna geçer.
const ustundeki = (metin, cumle) => { const bas = metin.search(/(?:^|(?<=[.!?]\s+))(?:He|She)\b/); return bas > 0 ? metin.slice(0, bas) + araya(metin.slice(bas), cumle) : araya(metin, cumle); };
const boynundanAlan = (p) => {
  const [parca, ad, son, bag] = typeof p?.karakter === "string" && Array.isArray(p.sahneler) ? p.karakter.match(BOYUN_PARCASI) || [] : [];
  if (!parca) return p;
  const onun = /\b(?:woman|girl|lady|\w*mother|queen)\b/i.test(p.karakter) ? "her" : /\b(?:man|boy|\w*father|king)\b/i.test(p.karakter) ? "his" : "";
  if (!onun) return p;
  // Yalnız kahramanın kendisi çıkarırsa ve aynı cümlede başka birine ya da bir eşyaya veriyorsa; "from his neck up over his nose" atkı üstünde kalır.
  const alir = new RegExp(`(?:^|[.!?]\\s+)(?:He|She|The\\s+first\\s+[\\w-]+)\\s+(?:[^.;]*?\\s)??(?:pulls|takes|unwinds|unwraps|slips|removes|unties|lifts)\\s+(?:his|her|the)\\s+(?:[\\w-]+\\s+){0,4}?${son}\\s+(?:from|off)\\s+(?:around\\s+)?${onun}\\s+(?:neck|shoulders?)\\b[^.;]*?\\b(?:(?:cover|shield|warm|swaddle|blindfold|bandage|bind|wrap)s?\\s+(?:the|its)\\s(?![^.;]*\\b(?:his|her|their)\\s+(?:[\\w-]+\\s+){0,2}${BEDENI}\\b)|(?:wrap|tie|drape|bind|loop|knot|lay|place|fasten|wind)s?\\s+it\\s+${BASKASINA})`, "i");
  const metin = p.sahneler.map((x) => String(x?.prompt || "")), ilk = metin.findIndex((x) => alir.test(x));
  const boynunda = new RegExp(`\\b${son}\\b[^.;]*\\b(?<!from\\s)(?:around|on|over|at|to)\\s+${onun}\\s+(?:own\\s+)?(?:neck|shoulders?)\\b`, "i");
  if (ilk < 0 || metin.slice(ilk).some((x) => boynunda.test(x))) return p;
  const cumle = `The ${ad} is ${bag ? bag.trim().replace(/^is\s+/i, "") : `wrapped around ${onun} neck`}.`;
  return {
    ...p, karakter: p.karakter.replace(parca, ""),
    sahneler: p.sahneler.map((x, i) => (i >= ilk || !metin[i] || new RegExp(`\\b${son}\\b`, "i").test(metin[i]) ? x : { ...x, prompt: ustundeki(metin[i], cumle) })),
  };
};
export function verilenParca(ham) {
  const p = boynundanAlan(ham);
  const ad = String(p?.nesne?.ad || "").trim().replace(/^(?:the|an?|his|her)\s+/i, ""), son = ad.match(new RegExp(`\\b(${PARCA_ADI})$`, "i"))?.[1];
  if (!son || typeof p.karakter !== "string" || !Array.isArray(p.sahneler)) return p;
  const parca = p.karakter.match(new RegExp(`\\s*[;,]\\s*(?:and\\s+)?(?:with\\s+)?(?:one|an?)\\s+(?:[\\w-]+,\\s+)?[^;,.]*\\b${son}\\s+(?:is\\s+)?(${BAGLI}\\s+[^;,.]*\\b${USTU})(?=\\s*[;,.]|\\s*$)`, "i"));
  if (!parca) return p;
  const ustunde = new RegExp(`\\b${son}\\b[^.;]*\\b(?:around|on|over|at|to)\\s+${USTU}\\b`, "i");
  const adiyla = `(?:the|his|her)\\s+(?:[\\w'’-]+\\s+){0,4}?${son}\\b`;
  const baskasinda = new RegExp([
    `\\b(?:unties|removes|takes\\s+off)\\s+${adiyla}`, `\\b(?:unwinds|unwraps|pulls|takes|slips)\\s+${adiyla}\\s+(?:off|from)\\s+(?:around\\s+)?(?:his|her)\\s+head\\b`, `\\btears?\\s+${adiyla}\\s+(?:into|apart|in\\s+(?:half|two))\\b`, `\\b(?:uses?|using)\\s+${adiyla}\\s+(?:as|to)\\b`,
    `\\b(?:ties|tying|wraps?|wrapping|loops?|looping|knots?|throws?|lowers?|winds?|binds?|drapes?)\\s+${adiyla}\\s+${BASKASINA}`, `\\b${son}\\s+(?:is\\s+|now\\s+)*(?:\\w+ly\\s+)?${BAGLI}\\s+${BASKASINA}`,
    // "A thick leather strap is looped around his waist", sonra "pulls the strap through the gap between the door and the frame", "secures the door with the strap" (138. deneme): kapıyı tutan kayış belinde ikinci kez çizilir.
    `\\b(?:pulls?|threads?|pass(?:es)?|slides?|feeds?|runs?|push(?:es)?|slips?|stretch(?:es)?)\\s+${adiyla}\\s+(?:\\w+ly\\s+|tight\\s+)?(?:through|between|under|across|around)\\s+${BASKA_YER}`,
    `\\b(?:secures?|fastens?|binds?|ties?|lash(?:es)?|holds?|fix(?:es)?|straps?|anchors?|bandages?)\\s+(?:the|an?)\\s+(?:[\\w-]+\\s+){1,5}?(?:with|using)\\s+${adiyla}`,
    // "A thick sailor's rope is coiled around his right wrist", sonra "extending the sailor's rope toward the oak branch", "the rope now holds the swing firmly" (135. deneme): halat hem bileğinde hem dalda.
    `\\b(?:extend|throw|toss|hurl)(?:s|es|ing)\\s+${adiyla}\\s+(?:up\\s+|out\\s+)?(?:toward|towards|over|across|onto|to)\\s+${BASKA_YER}`, `(?:^|[.!?]\\s+)${adiyla}\\s+(?:now\\s+)?(?:holds|secures|supports|anchors|connects)\\s+(?:the|its)\\s(?![^.;,]*\\b${BEDENI}\\b)`,
    // "The horse's head is lowered, eyes covered by the saffron silk cloth" (31 Aralık): paltosunun ucundaki bez atın gözündedir.
    `(?:^|[.!?]\\s+)the\\s+(?!(?:[\\w-]+\\s+){0,2}(?:man|woman|boy|girl)\\b)(?![^.]*\\b(?:his|her|their)\\s+(?:[\\w-]+\\s+)?${BEDENI}\\b)[^.]*\\b(?:covered|blindfolded|bandaged)\\s+(?:by|with)\\s+${adiyla}`,
  ].join("|"), "i");
  const metin = p.sahneler.map((x) => String(x?.prompt || "")), ilk = metin.findIndex((x) => baskasinda.test(x) && !ustunde.test(x));
  if (ilk < 0 || metin.slice(ilk).some((x) => ustunde.test(x))) return p;
  const cumle = `The ${ad} is ${parca[1]}.`;
  return {
    ...p, karakter: p.karakter.replace(parca[0], ""),
    sahneler: p.sahneler.map((x, i) => (i >= ilk || !metin[i] || new RegExp(`\\b${son}\\b`, "i").test(metin[i]) ? x : { ...x, prompt: ustundeki(metin[i], cumle) })),
  };
}
// "Eyes fixed on the tiny creature": filmin yavru kedisidir ama adıyla anılmadığı için tarifi o sahneye yazılmaz, her karede başka hayvan çizilir.
// Filmde tek yan hayvan varsa ve sahne onu hiç anmıyorsa adı yazılır; devin, yılanın "giant creature" sözüne dokunulmaz.
const YAN_HAYVAN = "dog|puppy|cat|kitten|horse|foal|bird|goat|lamb|calf|rabbit|wolf|fox|cub|deer|fawn|sheep|donkey|owl|crow|dove|pigeon|seagull|hedgehog|turtle|tortoise";
const ADSIZ_HAYVAN = K.gi`\b(the)\s+((?:tiny|little|small|frightened|trembling|shivering|poor|young|soaked|wet|injured|wounded|helpless)\s+)+(?:creature|animal)\b`;
// "Eyes fixed on the fleeing orange shape": kovalanan tilkidir. Sahnede başka yan kişi yoksa adı yazılır; varsa (kare iki kişiliktir) bakış ileriye döner.
// Evcil hayvanın filminde "the creature" çoğu kez karşıdaki yaratıktır (denetim, #858): kaçtığı, titrediği yazmıyorsa söz olduğu gibi kalır.
const IZLENEN_SEKIL = K.gi`\b(fixed|locked|focused|trained)\s+on\s+the\s+(?:[\w-]+\s+){0,3}(?:shape|blur|creature|animal|beast)\b(?:\s+ahead)?(?=\s*[,.;])`;
const HALI = K.i`\b(?:fleeing|running|trembling|shivering|darting|trapped|wounded|injured|escaping|retreating|limping|struggling)\s`;
const EVCIL = K.i`\b(?:dog|puppy|hound|cat|kitten|horse|foal|goat|lamb|calf|sheep|donkey|rabbit)$`;
export const izleneniCevir = (metin, ad, baskasi) =>
  metin.replace(IZLENEN_SEKIL, (m, bakis) => (EVCIL.test(ad) && !HALI.test(m) ? m : baskasi ? `${bakis} straight ahead` : `${bakis} on the ${m.match(HALI)?.[0] || ""}${ad}`));
export function hayvaninAdi(p) {
  if (!Array.isArray(p?.sahneler)) return p;
  const adlar = [p.ikinci, p.ucuncu].map((k) => String(k?.ad || "").trim().replace(/^(?:the|an?|his|her)\s+/i, "")).filter((x) => new RegExp(`\\b(?:${YAN_HAYVAN})$`, "i").test(x));
  if (adlar.length !== 1 || new RegExp(`\\b(?:${YAN_HAYVAN})\\b`, "i").test(String(p.karakter || "").split(",")[0])) return p;
  const son = new RegExp(`\\b${adlar[0].split(/\s+/).at(-1)}\\b`, "i");
  const oteki = [p.ikinci, p.ucuncu].map((k) => String(k?.ad || "").trim().split(/\s+/).at(-1)).filter((x) => x && !son.test(x)).map((x) => new RegExp(`\\b${x.replace(/[^\w-]/g, "")}\\b`, "i"));
  const adla = (metin) => { const y = metin.replace(ADSIZ_HAYVAN, `$1 ${adlar[0]}`), baskasi = oteki.some((r) => r.test(y)); return izleneniCevir(y, adlar[0], baskasi); };
  return { ...p, sahneler: p.sahneler.map((x) => (typeof x?.prompt === "string" && !son.test(x.prompt) ? { ...x, prompt: adla(x.prompt) } : x)) };
}
// "Gözü ağın dibindeki metal kutuya takılır ... ağların arasından eski ve değerli bir ahşap kutuyu çıkarır" (31 Aralık, 78. deneme): aynı kutu iki sahnede iki ayrı kutu çizilir.
// Son sahnenin malzemesi geçerlidir. Yalnız bilinen birkaç eşya; kutu bir cümlede iki kez geçiyorsa ("ahşap kutunun içindeki metal kutu") gerçekten ikidir.
// "Müzedeki cam kutuyu kırar ... altın kutuyu masaya koyar", "demir çubukla taşı kaldırır": iş yapılan eşya başkasıdır. Önceki yalnız görülüyor, parlıyor, beliriyorsa çevrilir (denetim, #862).
const ESYA_MALZEMESI = "metal|demir|çelik|ahşap|tahta|taş|cam|deri|altın|gümüş|bronz|bakır|pirinç|kâğıt|kağıt|bez|mermer|porselen|kristal|plastik";
const MADEN = K.duz`^(?:metal|demir|çelik|altın|gümüş|bronz|bakır|pirinç)$`, AGAC = K.duz`^(?:ahşap|tahta)$`;
const MALZEMELI = tembel(() => new RegExp(`(?<!\\p{L})(${ESYA_MALZEMESI})(\\s+(?:bir\\s+)?)(kutu|sandı[kğ]|kolye|madalyon|çubu[kğ]|mühü?r|levha)(?=(?:\\p{L}{0,8})(?!\\p{L}))`, "giu"));
const GORULEN = K.iu`^\p{L}{0,4}(?<!l[ae])\s+(?:\p{L}+\s+){0,2}?(?:takıl|ilişir|ilişti|fark\s+ed|fark\s+etti|gör(?:ür|dü|üyor|ünür|ünüyor|erek|üp|ünce)|görün|parla|parıl|belir)\p{L}*(?:\s*[.,;!?…]|\s*$)`;
export function tekMalzeme(sahneler) {
  const kok = (x) => x.toLocaleLowerCase("tr").replace(/ğ$/, "k"), bul = (x) => [...String(x?.olay || "").matchAll(MALZEMELI)].map((m) => [kok(m[3]), m[1].toLocaleLowerCase("tr")]);
  const hepsi = sahneler.map(bul), son = hepsi.at(-1) || [];
  const gecer = new Map(son.filter(([e], i) => son.findIndex(([y]) => y === e) === i && !sahneler.some((x) => (String(x?.olay || "").toLocaleLowerCase("tr").match(new RegExp(`(?<!\\p{L})${e.replace(/k$/, "[kğ]")}`, "gu")) || []).length > 1 || /(?<!\p{L})(?:öteki|diğer|ikinci|başka|sahte)(?!\p{L})/iu.test(x?.olay || ""))));
  for (const x of sahneler.slice(0, -1)) for (const m of String(x?.olay || "").matchAll(MALZEMELI)) if (!GORULEN.test(x.olay.slice(m.index + m[0].length))) gecer.delete(kok(m[3]));
  const ayri = (a, b) => a !== b && !(MADEN.test(a) && MADEN.test(b)) && !(AGAC.test(a) && AGAC.test(b));
  const cevir = (metin) => (typeof metin === "string" ? metin.replace(MALZEMELI, (m, malzeme, ara, esya) => { const g = gecer.get(kok(esya)); return g && ayri(malzeme.toLocaleLowerCase("tr"), g) ? `${/^\p{Lu}/u.test(malzeme) ? g[0].toLocaleUpperCase("tr") + g.slice(1) : g}${ara}${esya}` : m; }) : metin);
  return gecer.size ? sahneler.map((x) => ({ ...x, olay: cevir(x.olay), seslendirme: cevir(x.seslendirme) })) : sahneler;
}
// Dünyada "the giant column lies on the left", ana nesne "the marble column": iki ad iki ayrı sütun çizdirir (31 Aralık). Dünyadaki ad ana nesneninkinden
// yalnız boy ve yaş sıfatıyla ayrılıyorsa aynı şeydir, ana nesnenin adını alır. Rengi, malzemesi başka olan ("the red door", "the stone door") başka eşyadır.
// Cep saati ile meydanın dev saati, oyuncak tekne ile kıyıdaki büyük tekne ayrı eşyadır (denetim, #831): el kadar ana nesnede dokunulmaz.
const EL_KADAR = K.i`\b(?:toy|pocket|paper|model|miniature|scale|tiny|small|little|figurine|wrist|(?:palm|hand|thumb|fist|finger|coin|matchbox|egg|pocket)[- ](?:sized?|long|tall|wide)|size of (?:a|his|her|the) (?:palm|hand|thumb|fist|finger|coin|matchbox|egg))\b`;
const BOY_SIFATI = "giant|massive|huge|heavy|large|big|great|tall|towering|enormous|colossal|immense|old|ancient|thick";
// "The broken wooden boat stands on the right", ana nesne "the small wooden boat, a small, battered wooden boat": aynı tekne (72. deneme). Tarifte de yazan sıfat ayırmaz,
// ikisi de yıpranmışsa "broken" ile "battered" de ayırmaz. "Small" tekneyi, evi el kadar yapmaz.
const YIPRANMIS = K.i`\b(?:broken|battered|damaged|weathered|cracked|rusted|rusty|leaking|wrecked|worn|splintered|peeling|shattered)\b`;
const OYUNCAK = K.i`\b(?:toy|paper|model|miniature|figurine|carved|snow\s+globe)\b`;
const BUYUK_TUR = K.duz`^(?:boat|sailboat|ship|raft|cart|wagon|car|truck|van|plane|house|hut|cabin|cottage|barn|bridge|door|gate|tower|windmill|tent|well)$`;
export function esyaninAdi(p) {
  const ad = String(p?.nesne?.ad || "").trim().replace(/^(?:the|an?)\s+/i, ""), sozler2 = ad.toLowerCase().split(/\s+/), son = sozler2.at(-1);
  if (typeof p?.dunya !== "string" || sozler2.length < 2 || (BUYUK_TUR.test(son) ? OYUNCAK : EL_KADAR).test(`${ad} ${p.nesne.tarif || ""}`) || !/^[a-z]+$/.test(son) || /s$/.test(son)) return p;
  const desen = new RegExp(`\\b(the|an?)\\s+((?:[\\w-]+\\s+){1,4}?)${son}(?=\\s+(?:lies|stands|sits|rests|leans|towers|rises)\\b)`, "gi");
  const ayni = [...p.dunya.matchAll(new RegExp(`\\b${son}s?\\b`, "gi"))].length === 1;
  return ayni ? { ...p, dunya: p.dunya.replace(desen, (m, bir, sifat) => (!sozler2.slice(0, -1).every((x) => sifat.toLowerCase().trim().split(/\s+/).includes(x)) && sifat.toLowerCase().trim().split(/\s+/).every((x) => sozler2.includes(x) || new RegExp(`^(?:${BOY_SIFATI})$`).test(x) || new RegExp(`\\b${x.replace(/[^a-z-]/g, "")}\\b`, "i").test(p.nesne.tarif || "") || (YIPRANMIS.test(x) && YIPRANMIS.test(`${ad} ${p.nesne.tarif || ""}`))) ? `${/^[A-Z]/.test(bir) ? "The" : "the"} ${ad}` : m)) } : p;
}
// "Şef kedi Pamuk" konusunda sahneler "Pamuk rolls out dough" yazıyor, tarif ise adsız "A cat ..." (31 Aralık, 81. deneme): görüntü modeli Pamuk'un kim olduğunu bilmez,
// "He" arayan bütün kurallar da o sahneyi atlar. Hikâyenin kahraman alanında adı geçen, görüntü metninde artıksız yazılan ad zamire döner.
const AD_ZAMIRI = { his: ["He", "he", "him", "His", "his"], her: ["She", "she", "her", "Her", "her"], its: ["It", "it", "it", "Its", "its"] };
export function adiylaAnilan(p) {
  const metinler = Array.isArray(p?.sahneler) ? p.sahneler.map((x) => String(x?.prompt || "")) : [], tarif = String(p?.karakter || "");
  const ilk = String(p?.kurgu?.kahraman || "").split(/\s+(?:ve|ile)\s+|,/)[0], yanlar = [p?.ikinci, p?.ucuncu].map((k) => `${k?.ad || ""} ${k?.tarif || ""}`).join(" ");
  const ad = [...ilk.matchAll(/(?<!\p{L})\p{Lu}\p{Ll}{2,}(?!\p{L})/gu)].map((m) => m[0]).find((x) => { const bas = new RegExp(`(?:^|[.!?]\\s+)${x}(?:['’]s)?\\s+[a-z]`, "u"); return metinler.some((y) => bas.test(y)) && !metinler.some((y) => new RegExp(`(?<!\\p{L})(?:(?:[Tt]he|[Aa]n?|[Hh]is|[Hh]er|[Ii]ts)\\s+${x}|${x.toLowerCase()})(?!\\p{L})`, "u").test(y)) && !`${tarif} ${yanlar}`.includes(x); });
  if (!ad) return p;
  const say = (z) => (`${tarif} ${metinler.join(" ")}`.match(new RegExp(`\\b${z}\\b`, "gi")) || []).length;
  const cins = /\b(?:woman|girl|lady|grandmother|queen|princess)\b/i.test(tarif) ? "her" : /\b(?:man|boy|gentleman|grandfather|king|prince)\b/i.test(tarif) ? "his" : tarif.match(/\b(his|her|its)\b/i)?.[1].toLowerCase() || ["his", "her", "its"].sort((a, b) => say(b) - say(a))[0];
  const [O, o, onu, Onun, onun] = AD_ZAMIRI[cins], d = (x, b) => new RegExp(x.replaceAll("@", ad), b);
  const cevir = (metin) => (typeof metin === "string" ? metin.replace(d("(^|[.!?]\\s+)@['’]s(?!\\p{L})", "gu"), `$1${Onun}`).replace(d("(^|[.!?]\\s+)@(?!\\p{L})", "gu"), `$1${O}`).replace(d("(?<!\\p{L})@['’]s(?!\\p{L})", "gu"), onun)
    .replace(d("(?<!\\p{L})(as|while|when|where|until|before|because|that|and)\\s+@(?=\\s+(?:is|has|[a-z]{2,}s)\\s)", "gu"), `$1 ${o}`).replace(d("(?<!\\p{L})@(?!\\p{L})", "gu"), onu) : metin);
  return { ...p, nesne: p.nesne?.tarif ? { ...p.nesne, tarif: cevir(p.nesne.tarif) } : p.nesne, sahneler: p.sahneler.map((x) => ({ ...x, prompt: cevir(x?.prompt), ...(x?.ara ? { ara: cevir(x.ara) } : {}) })) };
}
// Düzeltme turu ikinci çocuğa "Leo" adını verdi (31 Aralık, 84. deneme): "Second character: the Leo". Görüntü modeli özel adı tanımaz; yan kişi tarifindeki adla anılır,
// kahraman da aynıysa "the second boy" olur. Yalnız tek sözcüklük, her yerde büyük harfle ve artıksız yazılan ad çevrilir.
const YAN_ADI = K.u`^(?:the\s+)?(\p{Lu}\p{Ll}{1,11})$`;
const YAN_SOZU = K.i`^(?:(?:an?|the)\s+)?(?:(?!(?:with|in|wearing|who|and|of)\b)[\w-]+,?\s+){0,5}?(boy|girl|man|woman|child|toddler|baby|dog|puppy|cat|kitten|horse|pony|wolf|fox|bear|lion|tiger|bird|parrot|owl|eagle|rabbit|robot|dragon)\b`;
const ROL_ADI = K.i`^(?:grand\w+|mother|father|mom|mum|dad|uncle|aunt|captain|doctor|nurse|chef|coach|king|queen|prince|princess|santa|god|goddess|boy|girl|man|woman|child|baby|dog|puppy|cat|kitten|horse|wolf|fox|bear|lion|tiger|bird|robot|dragon|defenders?|crowd|players?)$`;
export function yanOzelAdi(p) {
  if (!Array.isArray(p?.sahneler)) return p;
  let yeni = p;
  for (const alan of ["ikinci", "ucuncu"]) {
    const kisi = yeni[alan], ad = String(kisi?.ad || "").trim().match(YAN_ADI)?.[1], soz = String(kisi?.tarif || "").match(YAN_SOZU)?.[1]?.toLowerCase();
    const metinler = yeni.sahneler.map((x) => `${x?.yer || ""} ${x?.prompt || ""} ${x?.ara || ""}`).join(" ");
    if (!ad || !soz || ROL_ADI.test(ad) || new RegExp(`(?<![\\w-])${ad.toLowerCase()}(?![\\w-])`).test(`${metinler} ${kisi.tarif}`)) continue;
    const oteki = [yeni.karakter, yeni[alan === "ikinci" ? "ucuncu" : "ikinci"]?.tarif].filter((x) => String(x || "").match(YAN_SOZU)?.[1]?.toLowerCase() === soz).length;
    const kisa = `${["", "second ", "third "][oteki]}${soz}`, cevir = (x) => (typeof x === "string" ? x.replace(new RegExp(`(^|[.!?]\\s+)(?:[Tt]he\\s+)?${ad}(?![\\w-])`, "g"), `$1The ${kisa}`).replace(new RegExp(`(?<![\\w-])(?:the\\s+)?${ad}(?![\\w-])`, "g"), `the ${kisa}`) : x);
    yeni = { ...yeni, [alan]: { ...kisi, ad: `the ${kisa}`, tarif: cevir(kisi.tarif) }, ...(yeni.nesne?.tarif ? { nesne: { ...yeni.nesne, tarif: cevir(yeni.nesne.tarif) } } : {}), sahneler: yeni.sahneler.map((x) => (x ? { ...x, prompt: cevir(x.prompt), ...(x.yer ? { yer: cevir(x.yer) } : {}), ...(x.ara ? { ara: cevir(x.ara) } : {}) } : x)) };
  }
  return yeni;
}
// Çobanın yanındaki torun "the shepherd boy", çoban "The shepherd" (100. deneme): iki ad da aynı sözle başlıyor. Kod oğlanı kahraman sanıp cümlesini başa alıyor, model de
// samanı kimin tuttuğunu karıştırıyor. Yetişkin kahramanın mesleğiyle anılan çocuk "the boy" olur. Çırak, yardımcı gibi sözler çocuğun kendi işidir, onlara dokunulmaz.
export const MESLEK = "shepherd|fisherman|farmer|baker|miner|archaeologist|blacksmith|carpenter|captain|sailor|diver|nurse|doctor|tailor|hunter|potter|weaver|gardener|beekeeper|woodcutter|lumberjack|mason|firefighter|mechanic|postman|villager|nomad|merchant|musician|painter|sculptor|clockmaker|watchmaker|cook|chef|driver|pilot|explorer|climber|lighthouse keeper|keeper|ferryman|stonemason|glassblower|coppersmith";
const MESLEKLI_COCUK = tembel(() => new RegExp(`^(?:the\\s+)?(?:(?:young|little|small)\\s+)?(${MESLEK})\\s+(boy|girl|child|kid|lad)$`, "i"));
export function isiKarisan(p) {
  if (!Array.isArray(p?.sahneler) || !/^\s*(?:an?\s+)?(?:[\w-]+,?\s+){0,3}?(?:man|woman)\b/i.test(String(p.karakter || ""))) return p;
  for (const alan of ["ikinci", "ucuncu"]) {
    const [, is, cocuk] = String(p[alan]?.ad || "").trim().match(MESLEKLI_COCUK) || [];
    if (!is) continue;
    const metin = p.sahneler.map((x) => `${x?.prompt || ""} ${x?.ara || ""}`).join(" "), kisa = `the ${cocuk.toLowerCase()}`;
    if (!new RegExp(`\\bthe\\s+${is}\\b(?!\\s+${cocuk}\\b)`, "i").test(metin) || new RegExp(`\\b${kisa}\\b`, "i").test(`${metin} ${p[alan === "ikinci" ? "ucuncu" : "ikinci"]?.ad || ""}`)) continue;
    const r = new RegExp(`\\b(t)he\\s+(?:(?:young|little|small)\\s+)?${is}\\s+${cocuk}\\b`, "gi"), cevir = (x) => (typeof x === "string" ? x.replace(r, (_, t) => `${t}${kisa.slice(1)}`) : x);
    p = { ...p, [alan]: { ...p[alan], ad: kisa }, sahneler: p.sahneler.map((x) => (x ? { ...x, prompt: cevir(x.prompt), ...(x.yer ? { yer: cevir(x.yer) } : {}), ...(x.ara ? { ara: cevir(x.ara) } : {}) } : x)) };
  }
  return p;
}
// Düzeltme turu 84'ün finalini baştan yazdı: gülümseyen yaşlı amca gitti, iki çocuk kaçtı; kusur azaldığı için paket kabul edildi. Son sahnede ya da filmin tek sahnesinde
// görünen yan kişi düzeltmede kayboluyorsa o sahne eski hâliyle kalır.
export function finaliKoru(eski, yeni) {
  if (!Array.isArray(eski?.sahneler) || !Array.isArray(yeni?.sahneler)) return yeni;
  const kokler = (k) => String(k?.ad || "").toLowerCase().match(/[a-z]+(?=\s*$)/)?.[0] || "", anar = (x, ad) => new RegExp(`\\b${ad}\\b`, "i").test(String(x?.prompt || "")), son = eski.sahneler.length - 1, geri = new Set();
  for (const alan of ["ikinci", "ucuncu"]) {
    const ad = kokler(eski[alan]);
    if (ad.length < 3) continue;
    // Aynı alandaki kişinin adı değiştiyse ("the man" yerine "the ranger") yeni adıyla aranır; adı öteki alana geçtiyse ya da duruyorsa kendi adıyla.
    const bugun = [kokler(yeni.ikinci), kokler(yeni.ucuncu)].includes(ad) || !kokler(yeni[alan]) ? [ad] : [ad, kokler(yeni[alan])];
    const nerede = eski.sahneler.flatMap((x, i) => (anar(x, ad) ? [i] : [])), kaybolan = nerede.filter((i) => !bugun.some((b) => anar(yeni.sahneler[i], b)));
    if (kaybolan.includes(son)) geri.add(son);
    if (kaybolan.length === nerede.length) kaybolan.forEach((i) => geri.add(i));
  }
  return geri.size ? { ...yeni, sahneler: yeni.sahneler.map((x, i) => (geri.has(i) ? { ...x, prompt: eski.sahneler[i].prompt, yer: eski.sahneler[i].yer } : x)) } : yeni;
}
// "He and the second boy swing the rusty baseball bat" (31 Aralık, 84. deneme): bir sopayı iki kişi savuramaz, dört el tek sopada birbirine karışır. İşi kahraman yapar,
// öteki yanındadır. İki kişinin birlikte ittiği, çektiği, kaldırdığı ağır şey kalır.
const TEK_ELLIK = K.duz`(^|[.!?]\s+)(He|She)\s+and\s+((?:the|his|her)\s+(?:[a-z'-]+\s+){0,2}[a-z'-]+)\s+(swing|throw|hurl|toss|kick|fire|shoot|aim|strike|write|paint|stab)\s+(?![^.!?]*\b(?:nets?|ropes?|anchor|chains?|logs?|ladder|crates?|sacks?|boat|raft|sail|stretcher|blanket|beam|trunk|boulder)\b|(?:the|an?|their)\s+(?:heavy|huge|giant|massive|enormous)\b(?![^.!?]*\b(?:bat|stick|sword|hammer|club|axe|spear|racket)\b))((?:the|a|an|his|her|their)\s+[^.!?]*)([.!?])`;
const TEKIL_FIIL = { toss: "tosses" };
export const tekElden = (p) => (Array.isArray(p?.sahneler) ? { ...p, sahneler: p.sahneler.map((x) => (typeof x?.prompt === "string" ? { ...x, prompt: x.prompt.replace(TEK_ELLIK, (_, bas, o, yan, fiil, gerisi, son) => `${bas}${o} ${TEKIL_FIIL[fiil] || `${fiil}s`} ${gerisi.replace(/^their\b/, o === "She" ? "her" : "his").replace(/,?\s+their\s+(?:bodies|arms|shoulders)\s+/, `, ${o === "She" ? "her" : "his"} body `)}, ${yan} right beside ${o === "She" ? "her" : "him"}${son}`) } : x)) } : p);
// Çocuklar sokakta donup kalmışken ortadaki sahneye "Inside the small dark room, dusty wooden shelves" yazıldı (84. deneme): olay bir yere girildiğini söylemiyor, önceki ve sonraki
// sahne sokakta. Yalnız dışarıda geçen filmin iki dış sahnesi arasında, olayı hiçbir kapalı yeri anmayan oda ana mekâna döner.
const ODA_YERI = K.i`^inside\s+(?:the|an?|his|her)\s+(?:(?:small|tiny|narrow|cramped|dark|dim|dimly|lit|dusty|empty|bare|old|quiet|cold|wooden|low|plain|shadowy|gloomy|abandoned),?\s+){0,4}(?:room|kitchen|hallway|corridor|attic|basement|cellar|house|home|apartment|office)\b`; // "lantern room" gibi adı olan oda bilerek seçilmiş yerdir
const ICERI_TR = K.u`(?<!\p{L})(?:iç(?:in|er|eri)|oda|salon|mutfa|koridor|banyo|bodrum|tavan ara|çatı|ev(?!r|l|et|cil)|bina|apartman|ofis|okul|hastane|dükk|atölye|depo|kulübe|gir|kapı(?:yı|dan|nın)|eşi[kğ]|merdiven|pencereden|kaç|sığın|saklan|raf|yata[kğ]|masa|duvar)`;
export function bosunaIceri(p) {
  const s = p?.sahneler;
  if (!Array.isArray(s) || s.length < 3 || !/\b(?:street|road|alley|field|forest|shore|beach|meadow|yard|garden|square|plaza|park|hillside|mountain|valley|desert|harbou?r|bridge|playground)\b/i.test(String(p.dunya || "").split(".")[0]) || /^(?:interior|inside)\b/i.test(p.dunya)) return p;
  const bos = (i) => !String(s[i]?.yer || "").trim();
  return { ...p, sahneler: s.map((x, i) => (i > 0 && i < s.length - 1 && bos(i - 1) && bos(i + 1) && ODA_YERI.test(String(x?.yer || "").trim()) && String(x?.olay || "").split(/\s+/).length > 3 && !ICERI_TR.test(kucuk(x.olay))
    ? { ...x, yer: "", prompt: String(x.prompt || "").split(/(?<=[.!?])\s+/).filter((c, k) => !k || !/\b(?:of|in|inside|across|around)\s+the\s+(?:[\w-]+\s+){0,2}?(?:room|kitchen|hallway|corridor|attic|basement|cellar|house|apartment|office)\b|\bthe\s+dark\s+interior\b/i.test(c)).join(" ") } : x)) };
}
// ───────── Direksiyondaki kahraman aracın içindedir ─────────
// "İki taksici trafikte kapışıyor" (31 Aralık, 83. deneme): dünya "asphalt road", ana nesne "the taxi, ... palm-sized in frame", her sahnede "The taxi sits in the center" yazıldı,
// adam da "swerves the taxi" diyordu. Hiçbir cümle onu koltuğa oturtmadığı için yolun ortasında, yanında ikinci bir taksiyle çizilirdi. Kare kodu (otonom_kareler.py ARACTA)
// yer "The front seat of a ... taxi" diye başlarsa kahramanı direksiyonun başına oturtur; metin de öyle başlar.
const ARAC_TR = [[K.u`(?<!\p{L})taksi(?!t|m)`, "taxi"], [K.u`(?<!\p{L})kamyonet`, "pickup truck"], [K.u`(?<!\p{L})(?:kamyon|tır(?!\p{L}))`, "truck"], [K.u`(?<!\p{L})(?:minibüs|dolmuş)`, "minibus"], [K.u`(?<!\p{L})otobüs`, "bus"], [K.u`(?<!\p{L})ambulans`, "ambulance"], [K.u`(?<!\p{L})(?:araba(?!cı)|otomobil|ara[çc](?=\p{L}|\s))`, "car"]];
const SURER_TR = K.u`(?<!\p{L})(?:direksiyon\p{L}*\s+(?:\p{L}+\s+){0,2}?(?:kır|çevir|tut|kavra|sarıl|geç|otur|salla|bırak|kilitle)|gaza\s+(?:\p{L}+\s+)?bas|gazı\s+kökle|(?:frene\s+(?:\p{L}+\s+)?bas|fren\s+yap)|vites\p{L}*\s+(?:\p{L}+\s+)?(?:at|değiştir|büyüt|düşür)|(?:taksi|kamyon|araba|otobüs|minibüs|dolmuş|ambulans|otomobil|ara[çc])\p{L}*\s+(?:\p{L}+\s+){0,2}?(?:sür(?:er|ü|dü)|kullan(?:ır|ıyor|ırken|dı)))`;
const KAPALI_ARAC = "(?:pickup\\s+truck|taxi|cab|truck|lorry|pickup|van|minibus|minivan|bus|ambulance|sedan|car)";
const KABINDE = tembel(() => new RegExp(`^(?:(?:the|an?)\\s+)?(?:[\\w-]+,?\\s+){0,3}?(?:cab(?:in)?|front\\s+seat|driver['’]?s?\\s+seat|inside|interior)\\s+(?:of\\s+)?(?:the|an?|his|her)\\s+(?:[\\w-]+,?\\s+){0,4}?${KAPALI_ARAC}\\b`, "i"));
const DIREKSIYONDA = tembel(() => new RegExp(`^(?:[^.]{0,60}?,\\s+)?(?:he|she|the\\s+(?:[\\w-]+\\s+){0,2}?driver)\\s+(?:\\w+ly\\s+)?(?:(?:steers|drives|swerves|maneuvers|manoeuvres|guides(?![^.]*\\b(?:hands?|lift|ramp|pushing)\\b)|speeds|races|accelerates|brakes)\\s+(?:the|his|her)\\s+(?:[\\w-]+\\s+){0,3}?${KAPALI_ARAC}\\b(?!\\s+(?:keys?|doors?|hood|bonnet|trunk|seats?|windows?|jack|battery|part)\\b)|(?:grips|holds|turns|spins|jerks|yanks|twists|clutches|squeezes)\\s+(?:the|his|her)\\s+(?:[\\w-]+\\s+)?steering\\s+wheel\\b(?!\\s+of\\s+(?:the|an?|his|her)\\s+(?:[\\w-]+\\s+){0,3}?(?:ship|boat|yacht|ferry|trawler|tractor|submarine|machine)\\b)|(?:slams|hits|stomps|presses|pumps|steps|floors)\\s+(?:(?:on|down)\\s+){0,2}the\\s+(?:[\\w-]+\\s+)?(?:brakes?|gas|accelerator|throttle|pedal)\\b|sits\\s+(?:behind|at)\\s+the\\s+(?:steering\\s+)?wheel\\b)`, "i"));
const aracAdi = (p) => {
  const ad = [p?.nesne?.ad, ...(p?.sahneler || []).map((x) => x?.prompt), p?.dunya].map((x) => String(x || "").match(new RegExp(`\\b${KAPALI_ARAC}\\b`, "i"))?.[0].toLowerCase()).find(Boolean) || "";
  const renk = `${new RegExp(`\\b${KAPALI_ARAC}$`, "i").test(p?.nesne?.ad || "") ? `${p.nesne.ad} ${p.nesne.tarif || ""}` : ""}`.match(/\b(?:yellow|white|red|blue|navy blue|black|green|grey|gray|orange|silver|brown|beige)\b/i)?.[0].toLowerCase() || (ad === "taxi" ? "yellow" : "");
  return ad ? `${renk ? `${renk} ` : ""}${ad}` : "";
};
// Kokpitteki pilot da öyle: kare kodu yer "The cockpit of a ..." diye başlar ve tarifte "pilot" geçerse onu koltuğuna oturtur.
const UCAK_TR = K.u`(?<!\p{L})(helikopter|uça[kğ](?!s))`;
const UCAR_TR = K.u`(?<!\p{L})(?:kokpit\p{L}*|lövye\p{L}*|levye\p{L}*|kumanda kolu\p{L}*|(?:uçağ|helikopter)(?:ı|i|ini)\s+(?:\p{L}+\s+){0,3}?(?:indir|kaldır|düzelt|çevir|yükselt|alçalt|kullan|sür|tut|doğrult))`;
const kokpitSatiri = (konu, olaylar) => {
  const arac = kucuk(`${konu} ${olaylar.join(" ")}`).match(UCAK_TR)?.[1], ucan = olaylar.flatMap((x, i) => (UCAR_TR.test(kucuk(x)) ? [i + 1] : []));
  if (!arac || !ucan.length) return "";
  const yer = `The cockpit of a small [renk] ${/^heli/.test(arac) ? "helicopter" : "plane"}, [kumanda kolu, göstergeler ve koltuk], [gökyüzü ya da yer] behind the windshield`;
  return `Kahraman ${ucan.length === olaylar.length ? "her sahnede" : `${ucan.join(". ve ")}. sahnede`} kokpitin İÇİNDEDİR, pilot koltuğunda oturur: ${ucan.length === olaylar.length ? `dunya "${yer}" diye başlar` : `o sahnenin yer alanı "${yer.replace("The cockpit", "Inside the cockpit")}" olur`}; ilk cümle "He grips the control yoke ..." gibi eliyle yaptığı işi anlatır, karakterin giysisinde "pilot jacket" geçer. Uçak "nesne" alanına yazılmaz.\n`;
};
// At arabası, el arabası, bebek ve oyuncak arabası direksiyonu olan araç değildir (denetimin ters örnekleri).
const ARABA_DEGIL = K.gu`(?<!\p{L})(?:oyuncak|at|eşek|öküz|el|bebek|pazar|market|alışveriş|maket|model|pedallı|çocuk|kumandalı)\s+(?:araba|kamyon|taksi|otobüs|tır|araç|arac)\p{L}*`;
/** Görüntü isteğine eklenecek satır; kahraman hiçbir olayda direksiyonda ya da kokpitte değilse "". */
export function surusSatiri(konu, hepsi) {
  const olaylar = hepsi.map((x) => kucuk(x).replace(ARABA_DEGIL, " "));
  const arac = ARAC_TR.find(([r]) => r.test(`${kucuk(konu).replace(ARABA_DEGIL, " ")} ${olaylar.join(" ")}`))?.[1], direksiyon = olaylar.some((x) => SURER_TR.test(kucuk(x)));
  if (!arac || !direksiyon) return kokpitSatiri(konu, olaylar);
  // Direksiyondaki kahraman "şeridi boşaltıp kenara çekilir" derken de koltuğundadır.
  const suren = olaylar.flatMap((x, i) => (SURER_TR.test(kucuk(x)) || /(?<!\p{L})(?:şerid?t?\p{L}*|(?:kenara|sağa|sola)\s+(?:\p{L}+\s+)?çek)/u.test(kucuk(x)) ? [i + 1] : []));
  const yer = `"The front seat of a [renk] ${arac}, [direksiyon, gösterge paneli ve koltuk], [dışarısı] behind the windshield"`;
  return `Kahraman ${suren.length === olaylar.length ? "her sahnede" : `${suren.join(". ve ")}. sahnede`} direksiyonda, aracın İÇİNDEDİR: ${suren.length === olaylar.length ? `dunya ${yer} diye başlar` : `o sahnenin yer alanı ${yer.replace("The front", "Inside the front")} olur`}; ilk cümle "He grips the steering wheel ..." gibi direksiyondaki işi anlatır, çekim "seen from the passenger side" olur. Araç "nesne" alanına yazılmaz, sahnede "the ${arac} stands ..." denmez.\n`;
}
const ICINDE_DIYOR = tembel(() => new RegExp(`^[^.]*\\binside\\s+(?:the|an?|his|her)\\s+(?:[\\w-]+\\s+){0,4}?${KAPALI_ARAC}\\b`, "i")); // kare kodu bu yazımı kendisi koltuğa oturtur
const DISARIDAN = tembel(() => new RegExp(`^(?:the|his|her)\\s+(?:[\\w-]+\\s+){0,2}?(?:${KAPALI_ARAC}(?!\\s+(?:behind|ahead|beside|in\\s+front|door|window|seat|interior|cabin|radio))|tires?|tyres?|wheels|exhaust|bumper)\\b`, "i"));
const KAMERA_GORULEN = K.i`^the\s+(?:camera|scene|view)\s+is\s+(?:seen|shown|placed|positioned|framed)\s+from\s+the\s+passenger(?:[’']s)?\s+(?:side|seat)`;
export function direksiyonda(p) {
  if (!Array.isArray(p?.sahneler) || !p.sahneler.length || /\b(?:toy|model|miniature|convertible|cabriolet|open-top)\b/i.test(`${p.karakter} ${p.nesne?.ad} ${p.nesne?.tarif}`)) return p;
  const surer = p.sahneler.map((x) => DIREKSIYONDA.test(String(x?.prompt || "").trim())), arac = aracAdi(p), dunya = String(p.dunya || "").trim().replace(/[.]+$/, "");
  if (!surer.some(Boolean) || !arac || !dunya) return p;
  const icerde = KABINDE.test(dunya), hepsi = icerde || surer.every(Boolean), onu = /^\W*(?:an?\s+)?(?:[\w-]+\s+){0,3}?(?:woman|girl)\b/i.test(String(p.karakter || "")) ? "her" : "him";
  const disari = dunya.replace(/^(?:interior|exterior)\s+of\s+/i, "").replace(/\s+(?:stands?|lies|lie|sits?|rises?|stretch(?:es)?)\s+on\s+the\s+(?:far\s+)?(?:left|right)\b/gi, "");
  // "The camera is seen from the passenger side" (163. deneme): kamera sözü bakılan yere döner, yoksa koltukta bir kamera çizilir; arkadaki cam ön cam değildir.
  const yandan = `Waist-up medium shot seen from the passenger side, eye-level, gentle push-in, the steering wheel in front of ${onu}.`;
  const bakis = (metin) => { const c = metin.replace(/\b(?:windshield|windscreen)(?=\s+behind\s+(?:him|her)\b)/gi, "rear window").replace(/\bwith\s+both\s+sides\s+of\s+(his|her)\s+body\b/i, "with both hands, $1 body").split(/(?<=[.!?])\s+/), var_ = c.some((x) => KAMERA_GORULEN.test(x)); return var_ ? [...c.filter((x) => !KAMERA_GORULEN.test(x) && !/\b(?:shot|close-up)\b/i.test(x)), yandan].join(" ") : c.join(" "); };
  const yaz = (metin) => bakis(metin).split(/(?<=[.!?])\s+/).filter((c, i) => !i || !DISARIDAN.test(c)).map((c, i) => (i ? c : c
    .replace(/,?\s*(?:moving\s+)?from\s+(?:right\s+to\s+left|left\s+to\s+right)(?:\s+(?:towards?|into|along|past)\s+the\s+[^,.]+)?/i, "").replace(/\b(?:swerves|maneuvers|manoeuvres|speeds|races)(?=\s+(?:the|his|her)\s)/i, "steers")
    .replace(/^((?:[^.]{0,60}?,\s+)?(?:he|she|the\s+(?:[\w-]+\s+){0,2}?driver)\s+)((?:\w+ly\s+)?(?:slams|hits|stomps|presses|pumps|steps|floors)\b)/i, "$1grips the steering wheel and $2")))
    .map((c) => (/\b(?:shot|close-up|camera)\b/i.test(c) ? c.replace(/\btracking\s+shot\b/gi, "shot").replace(/,?\s*moving\s+(?:back(?:wards?)?\s+)?(?:in\s+front\s+of|ahead\s+of|with|beside|alongside)\s+(?:him|her)(?:\s+at\s+[\w\s-]+?(?:speed|pace))?(?=[,.]|$)/i, `, seen from the passenger side, the steering wheel in front of ${onu}`).replace(/,\s*shot(?=[,.]|$)/gi, "") : c)).join(" ");
  return {
    ...p,
    ...(hepsi && !icerde ? { dunya: `The front seat of a ${arac}, the black steering wheel and the dashboard in front. Behind the windows, ${disari[0].toLowerCase()}${disari.slice(1)}` } : {}),
    ...(hepsi && new RegExp(`\\b${KAPALI_ARAC}$`, "i").test(String(p.nesne?.ad || "").trim()) ? { nesne: null } : {}),
    sahneler: p.sahneler.map((x, i) => (!surer[i] ? x : { ...x, prompt: yaz(String(x.prompt)), ...(!hepsi && !String(x.yer || "").trim() && !ICINDE_DIYOR.test(x.prompt) ? { yer: `Inside the front seat of the ${arac}, the steering wheel and the dashboard in front of ${onu}, the street behind the windows` } : hepsi ? { yer: "" } : {}) })),
  };
}
// "The flour cloud lies on the left, the wooden counter stands on the right" (81. deneme): düzen kalıbına un bulutu yazılmış, dünya her sahneye girdiği için finalde de
// havada un bulutu asılı kalır. Havada duran şeyin yeri düşer, ötekininki kalır.
const HAVADAKI = "(?:the\\s+)(?:[\\w-]+\\s+){0,3}(?:cloud|smoke|steam|sparks?|glow|light|sunlight|moonlight|shadow|breeze|wind|smell|scent|aroma|sound|echo)s?\\s+(?:lies?|stands?|sits?|rests?|hangs?|drifts?)\\s+(?:on|to)\\s+the\\s+(?:left|right)(?:\\s+side)?";
const HAVADA_BAS = tembel(() => new RegExp(`(^|[.!?]\\s+)${HAVADAKI}\\s*,\\s*(?:(?:and|while)\\s+)?the(?=\\s)`, "gi")), HAVADA_SON = tembel(() => new RegExp(`\\s*,\\s*(?:(?:and|while)\\s+)?${HAVADAKI}(?=\\s*(?:[.!?]|$))`, "gi"));
// "Standing on four paws, wearing a small teal silk apron": önlüklü aşçı kedi hamuru dört ayak üstünde açamaz. "No visible clothing on limbs" da anılanı çizdirir.
const DORT_AYAK = K.i`\bstanding\s+on\s+(?:(?:its|his|her|all)\s+)?four\s+(?:\w+\s+)?(?:paws|legs)\b`, INSAN_GIYSISI = K.i`\b(?:apron|trousers|pants|overalls|suit|uniform|shirt|tunic|dress|robe|dungarees)\b`; // "coat" tüydür, yelek giyen kurtarma köpeği dört ayağının üstünde kalır
const DORT_AYAKLI = K.i`\b(?:horse|pony|foal|mare|stallion|donkey|mule|cow|bull|ox|oxen|calf|buffalo|bison|camel|deer|stag|elk|moose|elephant|giraffe|zebra|sheep|ram|rhino\w*|hippo\w*)\b`;
export function duzgunTarif(p) {
  const k = p?.karakter, d = p?.dunya, zamir = String(k || "").match(/\b(his|her|its)\b/i)?.[1].toLowerCase() || "its";
  return { ...p, ...(typeof k === "string" ? { karakter: (INSAN_GIYSISI.test(k) && !DORT_AYAKLI.test(k) ? k.replace(DORT_AYAK, `standing upright on ${zamir} hind legs`) : k).replace(/\s*[,;]\s*(?:with\s+)?no\s+(?:visible\s+)?(?:clothing|clothes|garments?|shoes|footwear)\b[^,;.]*/gi, "") } : {}),
    ...(typeof d === "string" ? { dunya: d.replace(HAVADA_BAS, "$1The").replace(HAVADA_SON, "") } : {}) };
}
// "The son reaches out ... gently touching the man's shoulder. The man's expression shifts" (31 Aralık, 79. deneme): oğul da otuzlarında bir adam, "the man" iki kişiyi
// birden anlatır. Yanındaki aynı cinsten genç yetişkinse ve o cümlede kendi adıyla anılıyorsa yaşlı kahraman "the old man" olur.
const YASLI = K.i`^(?:an?\s+)?(?:[\w-]+,?\s+){0,3}?(man|woman)\b(?=[^.;]*?\b(?:in\s+(?:his|her)\s+(?:early\s+|mid[- ]?|late\s+)?(?:[6-9]0s|sixties|seventies|eighties|nineties)|[6-9]\d[- ]years?[- ]old|elderly)\b)|^(?:an?\s+)?(?:elderly|old|[6-9]\d[- ]year[- ]old)\s+(man|woman)\b`;
export function yasliAdam(p) {
  const y = String(p?.karakter || "").match(YASLI), cins = (y?.[1] || y?.[2] || "").toLowerCase();
  if (!cins || !Array.isArray(p.sahneler)) return p;
  const genc = [p.ikinci, p.ucuncu].filter((k) => new RegExp(`^(?:an?\\s+)?(?:[\\w-]+,?\\s+){0,3}?${cins}\\b`, "i").test(String(k?.tarif || "").trim())), ad = genc.map((k) => String(k.ad || "").trim().replace(/^(?:the|an?)\s+/i, ""));
  if (genc.length !== 1 || YASLI.test(genc[0].tarif.trim()) || !ad[0] || new RegExp(`\\b\\w*${cins}$|\\bold\\b`, "i").test(ad[0])) return p;
  const o = new RegExp(`\\bThe ${ad[0]}\\b[^.!?]*\\bthe ${cins}\\b(?!\\s+(?:who|in|with|from|beside|behind|named)\\b)`), hepsi = new RegExp(`\\b([Tt])he ${cins}(?=['’]s\\b|\\b(?!\\s+(?:who|in|with|from|beside|behind|named)\\b))`, "g");
  return { ...p, sahneler: p.sahneler.map((x) => (typeof x?.prompt === "string" && o.test(x.prompt) ? { ...x, prompt: x.prompt.replace(hepsi, `$1he old ${cins}`) } : x)) };
}
// "The small white box glows softly in the warm light": yazar ışığın vurmasını anlatıyor, kutu ise içinden ışık saçarken çizilir. Kendi ışığı olan şey kalır.
const ISIK_VEREN = K.i`\b(?:lamps?|lanterns?|candles?|fires?|flames?|embers?|coals?|torch(?:es)?|bulbs?|moon|sun|stars?|eyes?|windows?|screens?|crystals?|orbs?|neon|signs?|metal|iron|glass|lava|fireflies|firefly|jellyfish|sky|horizon|portals?|runes?|spheres?)\b`;
const VURAN_ISIK = K.gi`(^|[.!?]\s+)((?:the|his|her|its|their|a|an)\s+(?:[\w'’-]+\s+){0,4}?[\w'’-]+)\s+glow(s?)\s+(?:(?:softly|gently|warmly|faintly|quietly)\s+)?(?:in|under)\s+(?=the\s+(?:[\w-]+\s+){0,3}(?:light|candlelight|sunlight|lamplight|moonlight|firelight|daylight)\b)`;
export const yansiyanIsik = (p) => (Array.isArray(p?.sahneler) ? { ...p, sahneler: p.sahneler.map((x) => (typeof x?.prompt === "string" ? { ...x, prompt: x.prompt.replace(VURAN_ISIK, (m, bas, ne, tek) => (ISIK_VEREN.test(ne) ? m : `${bas}${ne} ${tek ? "is" : "are"} lit by `)) } : x)) } : p);
// Cümle ilk cümleden sonra girer; metin noktasız bitiyorsa önce nokta konur ("He ties the rope A storm rages", denetim, #850).
const araya = (metin, cumle) => metin.trim().replace(/[^.!?]$/, "$&.").replace(/(?<=[.!?])\s+|$/, (b) => ` ${cumle}${b}`);
// "Fırtına dindiğinde balıkçı sepetteki yavruya sarılır", oysa dünya "under a relentless storm, with sea spray misting the air": dünya her sahneye girdiği için
// finalde de fırtına çizilir (31 Aralık). Finalde dinen hava dünyadan çıkar, onu önceki dış sahneler kendi cümlesiyle söyler. Islak zemin ve gri gök kalır.
const DINDI = K.iu`(?<!\p{L})(?<!(?:[iİ]ç|kalb|yüreğ|ruh|zihn|kafas|göğs|gözler|aralar)\p{L}{1,2}[dt][ae]ki\s)(?:fırtına|yağmur|sağanak|tipi|kar(?: yağışı)?)\s+(?:nihayet\s+|sonunda\s+|artık\s+)?(?:din|kesil|durul|dur|bit)(?:ince|unca|di|du|ti|er|ir|ur|iyor|uyor|miş|muş|diğinde|duğunda|tiğinde)(?!\p{L})`;
const DINDI_EN = K.i`\b(?:storm|rain|downpour|blizzard|snowfall)\s+(?:(?:has|have|had)\s+)?(?:now\s+|finally\s+)?(?:subsided|passed|ended|stopped|cleared|calmed|eased|died\s+down)\b|\bafter\s+the\s+(?:storm|rain|downpour|blizzard)\b`;
const YAGAN = "storm|thunderstorm|rainstorm|rain|downpour|blizzard|snowstorm|snowfall";
const HAVA_EKI = [
  K.gi`,?\s*(?:\s(?:with|and)\s+)?(?:the\s+)?(?:(?:heavy|driving|thick|cold|fine|hard|relentless|salty)\s+)*(?:sea\s+spray|spray|rain|sleet|raindrops|hail|snow|snowflakes)\s+(?:misting|lashing|pouring|falling|whipping|driving|beating|streaking|pounding|filling|hammering|blowing|swirling|drumming)\b[^,.;]*`,
  tembel(() => new RegExp(`\\s+(?:under|in|during|amid)\\s+(?:(?:an?|the)\\s+)?(?:[\\w-]+,?\\s+){0,3}?(?:${YAGAN})\\b(?!\\s+(?:clouds?|sky|light|and)\\b)`, "gi")),
];
const YAGIS_CUMLESI = tembel(() => new RegExp(`^(?:(?:an?|the)\\s+)?(?:[\\w-]+,?\\s+){0,3}?(?:${YAGAN})\\s+(?!clouds?\\b|sky\\b|and\\b|drains?\\b)[a-z]+s\\b`, "i"));
const YAGAN_VAR = tembel(() => new RegExp(`\\b(?:${YAGAN})\\b(?!\\s+(?:puddles|drains?|barrels?|gutters?)|-)`, "i"));
const FIRTINA_SAHNESI = { storm: "A storm rages, hard wind driving through the air.", rain: "Heavy rain pours down.", snow: "Thick snow whips through the air." };
export function dinenHava(p) {
  const s = Array.isArray(p?.sahneler) ? p.sahneler : [], son = s.at(-1);
  if (s.length < 2 || typeof p.dunya !== "string" || /^\s*(?:the\s+|an?\s+)?(?:interior|inside)\b/i.test(p.dunya) || !(DINDI.test(String(son?.olay || "")) || DINDI_EN.test(String(son?.prompt || "")))) return p;
  if (!YAGAN_VAR.test(p.dunya) && !/\b(?:stormy|rainy)\b/i.test(p.dunya)) return p;
  const soz = `${son?.olay || ""} ${son?.prompt || ""}`, tur = /(?<!\p{L})(?:tipi|kar(?: yağışı)?)(?!\p{L})|\b(?:blizzard|snowstorm|snowfall)\b/iu.test(`${soz} ${p.dunya}`) ? "snow" : /(?<!\p{L})(?:yağmur|sağanak)|\b(?:rain|downpour)\s+(?:has|have|had|stop|end)/iu.test(soz) ? "rain" : "storm";
  // "A sudden downpour creates splashing puddles on the uneven stones": yağmurun kendi cümlesi bütünüyle düşer, yer söylüyorsa kalır.
  const yagissiz = p.dunya.split(/(?<=[.!?])\s+/).filter((c, i) => !i || !YAGIS_CUMLESI.test(c) || /\bon\s+the\s+(?:left|right)\b/i.test(c)).join(" ");
  const dunya = HAVA_EKI.reduce((m, r) => m.replace(r, ""), yagissiz).replace(/\bstorm\s+(?=clouds?\b)/gi, "").replace(/\b(an?\s+)?(?:stormy|rainy)(?:,\s*|\s+)(?=([a-z]))/gi, (_, bir, h) => (bir ? `${bir[0]}${/[aeiou]/i.test(h) ? "n" : ""} ` : ""));
  // Yağış cümlenin kendisiyse ("A violent storm rages over the cliffs") sökülünce cümle bozulur: dokunulmaz.
  if (YAGAN_VAR.test(dunya) || /\b(?:is|are|with|and|under|a|an|the)\s*[.,;]|(?:^|[.]\s*)[,;]/i.test(dunya)) return p;
  return {
    ...p, dunya,
    sahneler: s.map((x, i) => {
      const metin = String(x?.prompt || "");
      if (!metin) return x;
      if (i === s.length - 1) return DINDI_EN.test(metin) || /\bcalm|\bstill\s+(?:air|sea|water)\b/i.test(metin) ? x : { ...x, prompt: araya(metin, `The ${tur} has passed, the air is still.`) };
      if (/^\s*(?:the\s+)?in(?:side|terior)\b/i.test(String(x?.yer || "")) || /\b(?:storm\w*|wind|gusts?|rain\w*|spray|downpour|blizzard|snow\w*)\b/i.test(metin)) return x;
      return { ...x, prompt: araya(metin, FIRTINA_SAHNESI[tur]) };
    }),
  };
}
// "Medium wide shot, handheld shot, it and the dog both whole in the frame" (372. deneme, kahraman kedi): kamera cümlesindeki "it" kutu da olabilir, köpek de. Kahramanı hayvan olan filmde çekim onu adıyla söyler.
const ITLI_KADRAJ = K.i`\b(?:it\s+and\s+(?=the\s+(?:[\w-]+\s+){1,3}?both\b)|(?<=\band\s+)it(?=\s+both\b))`;
export function adiylaKadraj(metin, tarif) {
  if (!ITLI_KADRAJ.test(metin)) return metin;
  const ad = String(tarif || "").split(/[.;,]|\s(?:with|wearing|has|and|standing|sitting)\s/)[0].match(/^\s*(?:an?|the|one)\s+(?:[\w-]+\s+){0,5}?([a-z]{3,})\s*$/i)?.[1]?.toLowerCase();
  return ad ? metin.replace(ITLI_KADRAJ, (m) => (/and/.test(m) ? `the ${ad} and ` : `the ${ad}`)) : metin;
}
// "kedi ve köpek aynı kutuyu paylaşamıyor yağmur başlıyor" (372. deneme): dünya "heavy rain falls" diyordu, dünya her kareye girdiği için yağmur daha ilk sahnede yağıyor, başlayan bir şey kalmıyordu.
// Yağış filmin içinde başlıyorsa dünyadan çıkar; başladığı sahne ve sonrası onu kendi cümlesiyle söyler. Başlamadan önceki toprak kurudur.
const YAGIS_BASLAR = K.iu`(?<!\p{L})(?<!(?:[iİ]ç|kalb|yüreğ|ruh|zihn|kafas)\p{L}{1,2}[dt][ae]ki\s)(yağmur|sağanak|fırtına|tipi|kar|dolu)(?:\s+(?:birden(?:bire)?|aniden|ansızın|bir\s+anda|yeniden|iri\s+iri))?\s+(?:yağmaya\s+)?(?:başl[aıu]|bastır|boşan|indir(?:ir|iyor|di|ince)|çık(?:ıyor|ar|tı|ınca)|kop(?:uyor|ar|tu|unca)|patl[aı])\p{L}*`;
const YAGIS_ANILAN = K.iu`(?<!\p{L})(?:yağmur|sağanak|fırtına|tipi|sırılsıklam|ıslan|ıslak|şemsiye|kar(?:ın|lar|lı)?(?!\p{L}))`, YAGIS_ANILAN_EN = tembel(() => new RegExp(`\\b(?:${YAGAN}|raindrops?|snowflakes?|hail|soaked|drenched|umbrella)\\b|\\bwet\\s+(?:fur|hair|coat|clothes)\\b`, "i"));
const YAGIS_TUMCESI = K.gi`(?:,\s*(?:and\s+|as\s+|while\s+)?|\s+(?:and|as|while)\s+)(?:the\s+)?(?:(?:heavy|driving|thick|cold|fine|hard|relentless|steady|light|soft)\s+)*(?:rain|sleet|hail|snow|raindrops|snowflakes)\s+(?:\w+ly\s+)?(?:falls?|pours?|lash(?:es)?|streams?|hammers?|beats?|drums?|drifts?|swirls?|whips?|turns?|transforms?|floods?|soaks?|comes?\s+down)\b(?![^.;]*\bon\s+the\s+(?:left|right)\b)[^.;]*`;
const BASLAYAN = { rain: "Rain starts to pour down, darkening the ground.", snow: "Thick snow starts to fall.", storm: "A storm breaks, hard wind driving through the air." };
const ISLAK_ONCE = K.gi`(^|[.!?]\s+)(?:soaked|drenched|wet|dripping)(?:\s+(?:to\s+the\s+bone|through))?(?:\s+and\s+|,\s+)([a-z])`, ISLAK_GIYSI = K.gi`\b(?:wet|soaked|drenched|rain-soaked)\s+(?=(?:[\w-]+\s+){0,2}?(?:canvas|fabric|cloth|clothes|hair|coat|jacket|trousers|shirt|wool|scarf|sleeves?|boots|rocks?|stones?|ground|grass)\b)`;
const SUYA_GIREN = K.iu`(?<!\p{L})(?:su(?:ya|dan|da|yun)?(?!\p{L})|dere|deniz|göl(?!ge)|ırma[kğ]|nehir|nehr|ıslat|yıka)`, ACILAN_HAVA = K.iu`(?<!\p{L})(?:bulutlar\p{L}*\s+(?:\p{L}+\s+){0,2}?(?:açıl|dağıl|aralan)|güneş\p{L}*\s+(?:\p{L}+\s+){0,2}?(?:aç|çık|doğ|parla)|gökkuşağı|(?:fırtına|yağmur|sağanak|tipi|kar)\s+(?:\p{L}+\s+)?(?:din|kesil|durul|dur|bit))`;
export function baslayanHava(p, konu) {
  const s = Array.isArray(p?.sahneler) ? p.sahneler : [], olay = (x) => String(x?.olay || ""), metin = (x) => String(x?.prompt || "");
  if (s.length < 2 || typeof p.dunya !== "string" || /^\s*(?:the\s+|an?\s+)?(?:interior|inside)\b/i.test(p.dunya) || (!YAGAN_VAR.test(p.dunya) && !/\b(?:stormy|rainy|snowy)\b/i.test(p.dunya))) return p;
  const baslar = s.findIndex((x) => YAGIS_BASLAR.test(olay(x))), anilir = s.findIndex((x) => YAGIS_ANILAN.test(olay(x)) || YAGIS_ANILAN_EN.test(metin(x)));
  // "dağda yürüyen iki kardeş birden fırtına çıkıyor" (375. deneme): yağmuru ilk anan olay ikincisiydi, ama ilk sahne "Soaked and frantic, he runs" diyordu; olaylar söylüyorsa erken ıslanan söz düşer.
  const olayda = baslar >= 0 ? baslar : YAGIS_BASLAR.test(String(konu || "")) ? s.findIndex((x) => YAGIS_ANILAN.test(olay(x))) : -1;
  if (olayda > 0 && anilir < olayda && s.slice(0, olayda).every((x) => !YAGIS_ANILAN.test(olay(x)) && !SUYA_GIREN.test(olay(x)))) {
    const kuru = (m) => m.replace(ISLAK_ONCE, (_, bas, c) => (c ? `${bas}${bas ? c.toLowerCase() : c.toUpperCase()}` : bas)).replace(ISLAK_GIYSI, "");
    const q = { ...p, sahneler: s.map((x, i) => (i < olayda && metin(x) ? { ...x, prompt: kuru(metin(x)) } : x)) };
    return q.sahneler.slice(0, olayda).some((x) => YAGIS_ANILAN_EN.test(metin(x))) ? p : baslayanHava(q, konu);
  }
  const k = baslar >= 0 ? baslar : YAGIS_BASLAR.test(String(konu || "")) ? anilir : -1;
  if (k < 1 || anilir < k) return p; // ilk sahnede başlıyor ya da önce anılıyor: dünya doğrudur
  const ad = (olay(s[k]).match(YAGIS_BASLAR) || String(konu || "").match(YAGIS_BASLAR) || [])[1]?.toLocaleLowerCase("tr"), tur = /^(?:tipi|kar)$/.test(ad) ? "snow" : ad === "fırtına" && !/\brain/i.test(p.dunya) ? "storm" : "rain";
  const yagissiz = p.dunya.split(/(?<=[.!?])\s+/).filter((c, i) => !i || !YAGIS_CUMLESI.test(c) || /\bon\s+the\s+(?:left|right)\b/i.test(c)).join(" ").replace(YAGIS_TUMCESI, "");
  const dunya = HAVA_EKI.reduce((m, r) => m.replace(r, ""), yagissiz).replace(/\bstorm\s+(?=clouds?\b)/gi, "").replace(/\s+and\s+(?:stormy|rainy|snowy)(?=\s*[.,;])/gi, "").replace(/\b(an?\s+)?(?:stormy|rainy|snowy|rain-soaked|wet|damp|soaked)(?:,\s*|\s+(?:and\s+)?)(?=([a-z]))/gi, (_, bir, h) => (bir ? `${bir[0]}${/[aeiou]/i.test(h) ? "n" : ""} ` : ""));
  if (YAGAN_VAR.test(dunya) || /\b(?:is|are|with|and|under|a|an|the)\s*[.,;]|(?:^|[.]\s*)[,;]/i.test(dunya) || dunya.length < 30) return p;
  return { ...p, dunya, sahneler: s.map((x, i) => {
    if (i < k || !metin(x) || /^\s*(?:the\s+)?in(?:side|terior)\b/i.test(String(x?.yer || ""))) return x;
    if (i === k) return /\b(?:starts?|begins?|breaks?)\b[^.]*\b(?:rain|pour|snow|storm|fall)|\bheavy\s+downpour\b/i.test(metin(x)) ? x : { ...x, prompt: araya(metin(x), BASLAYAN[tur]) };
    if (ACILAN_HAVA.test(olay(x))) return /\b(?:rain|snow|storm)\b[^.]*\b(?:stop|pass|end|clear)/i.test(metin(x)) ? x : { ...x, prompt: araya(metin(x), `The ${tur} has passed, the air is still.`) };
    return /\b(?:heavy|hard|pouring|driving|steady|thick)\s+(?:rain|snow)\b|\b(?:rain|snow)\s+(?:falls|pours|lashes|hammers)\b/i.test(metin(x)) ? x : { ...x, prompt: araya(metin(x), FIRTINA_SAHNESI[tur]) };
  }) };
}
// Yazar tarz satırını her prompt'un sonuna kopyalayınca aynı cümle iki kez gidiyor, sahnenin payından 160 harf yiyordu.
export function tarzKopyasiz(p, gorsel) {
  const bas = String(gorsel || "").split(",")[0].trim().toLowerCase();
  if (bas.length < 12 || !Array.isArray(p?.sahneler)) return p;
  const sil = (x) => {
    if (typeof x !== "string" || !x.toLowerCase().includes(bas)) return x;
    const kalan = x.split(/(?<=[.!?])\s+/).filter((c) => !c.toLowerCase().startsWith(bas)).join(" ");
    return kalan.length > 30 ? kalan : x;
  };
  return { ...p, sahneler: p.sahneler.map((x) => (x ? { ...x, prompt: sil(x.prompt), ...(x.ara ? { ara: sil(x.ara) } : {}) } : x)) };
}
// "The dark churning sea stands on the right", "the village valley stands on the right" (68 kısa filmin 6'sı): yerleşim kalıbındaki "stands" düz yere de
// yazılmış, ayakta duran deniz duvar gibi çizilir. Yalnız yerin kendisi özneyse; "the bridge over the river stands" köprüdür, kalır.
const DUZ_YER = K.gi`((?:^|[.;,]\s+|\band\s+)(?:the|an?)\s+(?:(?!(?:of|over|by|near|across|beside|in|on|with|along|above|below|under|behind|and)\b)[\w'’-]+\s+){0,4}?(?:sea|ocean|river|lake|water|valley|shore|shoreline|coastline|bank|riverbank|beach|abyss|road|path|field|meadow|plain|desert|bay|pond|stream|creek|swamp|marsh|street|gorge|canyon|ravine|corridor|hallway|passage|passageway|alley|alleyway)(?:\s+(?:below|beyond))?\s+)stands(?=\s+(?:on|to|at)\s+the\s+(?:far\s+)?(?:left|right)\b)`;
// "The heavy wooden door lies on the left" (138. deneme, 124 dünyanın 14'ü): aynı kalıbın öbür yarısı ayakta duran şeye yazılmış, kapı yerde yatar çizilir. Devrilmiş, kopmuş olan yatar.
const YAN_SIFATI = "(?:^|[.;,]\\s+|\\band\\s+)(?:the|an?)\\s+(?:(?!(?:of|over|by|near|across|beside|in|on|with|along|above|below|under|behind|and|fallen|toppled|collapsed|overturned|uprooted|unhinged|detached|severed|torn|shattered|broken|wrecked|dismantled)\\b)[\\w'’-]+\\s+){0,4}?", YANDA = "\\s+lies(?=\\s+(?:on|to|at)\\s+the\\s+(?:far\\s+)?(?:left|right)\\b)";
const DIK_SEY = tembel(() => new RegExp(`(${YAN_SIFATI}(?:door|gate|workbench|table|bed|bed\\s+frame|bookcase|wardrobe|cupboard|cabinet|stall|staircase|hearth|fireplace|oven|stove|kiln|well|waterwheel|tower|building|house|hut|cottage|cabin|barn|wall|counter|bookshelf))${YANDA}`, "gi")), ACIKLIK = tembel(() => new RegExp(`(${YAN_SIFATI}(?:window|doorway|entrance|exit|archway|opening))${YANDA}`, "gi"));
// "The long dark corridor stands on the right", "the window stands on the left" (82, 106, 131. denemeler): boşluk ayakta durmaz, duvar gibi çizilir.
const DURAN_BOSLUK = tembel(() => new RegExp(`(${YAN_SIFATI.replace("|torn|shattered|broken|wrecked|dismantled", "")}(?:window|entrance|exit|opening))${YANDA.replace("lies", "stands")}`, "gi"));
export const yatanYer = (p) => (typeof p?.dunya === "string" ? { ...p, dunya: p.dunya.replace(DUZ_YER, "$1lies").replace(...(/\b(?:sea|ocean|raft|wreckage|debris|rubble)\b/i.test(p.dunya) ? ["", ""] : [DIK_SEY, "$1 stands"])).replace(ACIKLIK, "$1 is").replace(DURAN_BOSLUK, "$1 is") } : p);
// "The apprentice boys run toward the barrel", tarifi "two young boys": sayı sahnede yazmayınca iki çırak üç çizildi (denetimin çizimi, 31 Aralık).
const COGUL_AD = K.i`^(?:the\s+)?((?!(?:two|three|four|five|other|second)\b)[\w-]+(?:\s+[\w-]+){0,2}?(?:[^s\s]s|men|women|children|people))$`;
export function sayiliCogul(p) {
  if (!Array.isArray(p?.sahneler)) return p;
  return [p.ikinci, p.ucuncu].reduce((q, k) => {
    const ad = String(k?.ad || "").trim().match(COGUL_AD)?.[1], sayi = String(k?.tarif || "").match(/^(?:an?\s+(?:pair|group)\s+of\s+)?(two|three|four)\b/i)?.[1].toLowerCase();
    if (!ad || !sayi) return q;
    const yalin = new RegExp(`\\b(the)\\s+(?=${ad}\\b)`, "i");
    return { ...q, sahneler: q.sahneler.map((x) => (typeof x?.prompt === "string" ? { ...x, prompt: x.prompt.replace(yalin, `$1 ${sayi} `) } : x)) };
  }, p);
}
// "The rival collapses on the slick track": düşmeden önceki ve sonraki hâli aynı karede iki ayrı kişi çizildi (denetimin çizimi, 31 Aralık). Düşmüş hâli yazılır;
// düştüğünü olay ve ses anlatır. Yalnız filmin kişileri için; "collapses into his arms", "falls to her knees" kalır. Yerde
// ne yaptığı yazılmıyorsa da dokunulmaz: yalnız "lies on the ground" hareketsiz sahnedir.
const DUSTUGU_YER = "(?:ground|floor|track|ice|snow|sand|road|deck|street|grass|mud|stones?|rocks?|pavement|asphalt|cobblestones|stage|platform|pier|dock|sidewalk|earth|soil|gravel)";
export function dusmusHali(p) {
  if (!Array.isArray(p?.sahneler)) return p;
  const adlar = [p.ikinci, p.ucuncu].map((k) => String(k?.ad || "").trim().replace(/^(?:the|an?|his|her)\s+/i, "")).filter((x) => /^[\w -]+$/.test(x));
  const dusen = new RegExp(`((?:^|[.!?]\\s+)(?:he|she${adlar.map((x) => `|the\\s+${x}`).join("")}))\\s+(?:(?:suddenly|slowly|finally|heavily)\\s+)?(?:collapses|falls|topples|slumps|crumples)\\s+(?:(?:down|hard|heavily|sideways|backwards?)\\s+)?(?:on|onto|to)\\s+(?=the\\s+(?:[\\w-]+\\s+){0,3}?${DUSTUGU_YER}\\b[^.!?,]*,)`, "gi");
  return { ...p, sahneler: p.sahneler.map((x) => (typeof x?.prompt === "string" ? { ...x, prompt: x.prompt.replace(dusen, "$1 lies on ") } : x)) };
}
// Sahnede "35mm lens", tarz satırında "50mm lens" (40 kısa filmin 5'i, 11 sahne): aynı karede iki mercek istenmiş oluyor. Tarzın merceği bütün filmde aynıdır.
export function tekMercek(p, gorsel) {
  const mercek = String(gorsel || "").match(/\b\d+mm lens\b/)?.[0];
  if (!mercek || !Array.isArray(p?.sahneler)) return p;
  return { ...p, sahneler: p.sahneler.map((x) => (typeof x?.prompt === "string" ? { ...x, prompt: x.prompt.replace(/\b\d+mm lens\b/g, mercek) } : x)) };
}
// "She runs up the stairs, legs driving, boots striking the steps ... Waist-up medium shot": göğüsten kesilen karede koşu da bisiklet de görünmez.
// Yalnız cümle bacağın işini ya da binilen şeyi açıkça söylüyorsa. Suda yüzenin bacağı zaten görünmez.
const BACAK_ISI = K.i`\b(?:legs?|boots?|feet|foot|shoes|sneakers|sandals|hooves|heels)\s+(?:\w+ly\s+)?(?:(?:driv|strik|pound|pump|hammer|splash|skidd|slidd?|slipp|churn|digg|slapp|hitt|thudd|scrambl|crunch|stumbl|pedall?)ing|strikes?|pounds?|pumps?|hammers?|skids?|slides?|drives?|digs?)\b`;
const BINEN = K.i`\b(?:rides?|riding|pedals?|pedall?ing|gallops?|galloping)\b[^.;]*\b(?:bicycle|bike|tricycle|scooter|skateboard|sled|horse|pony|donkey|mule|camel)\b|\bsteer(?:s|ing)?\s+(?:the|a|an|his|her)\s+(?:[\w-]+\s+){0,2}?(?:bicycle|bike|scooter|sled|horse|pony|donkey|mule|camel)\b|\b(?:atop|astride)\s+(?:the|a|an|his|her)\s+(?:[\w-]+\s+){0,2}(?:bicycle|bike|tricycle|horse|pony|donkey|mule|camel)\b`;
const SUDA = K.i`\b(?:swim|swam|swimming|swims|underwater|(?:waist|knee|chest|neck)-deep|beneath the (?:surface|waves|water))\b`;
// "She leaps high into the air toward the hoop ... Waist-up medium shot" (31 Aralık, 88. deneme): sıçrayanın ayağının yerden kesildiği görünmez.
const SICRAYAN = K.i`\b(?:he|she)\s+(?:leaps|jumps|vaults|springs)\s+(?:high|up|into\s+the\s+air|over|across|off|from|toward)\b`;
// "The burlap strips are visible around the horse's ankles ... Waist-up medium shot" (102. deneme): filmin cevabı atın sarılı ayağıdır, göğüsten kesilen karede görünmez. Ayağı dizine alıp bağlayan çömelmiş kahraman kalır.
const SARILI_AYAK = K.i`\b(?:tied|wrapped|bound|secured|fastened|strapped|visible|bandaged)\s+(?:\w+ly\s+)?(?:to|around|on|over)\s+(?:the|its|his|her|each)\s+(?:[\w'’-]+\s+){0,2}?(?:hoo(?:f|ves)|ankles?|paws?|feet)\b|\b(?:hooves|paws|ankles)\s+(?:are\s+|now\s+)*(?:tied|wrapped|bound|bandaged|covered)\b`;
const ayagiSarili = (x) => SARILI_AYAK.test(x) && !ALCALDI.test(x.replace(DURAN_ESYA, " ").replace(/\b(?:grandson|granddaughter|boy|girl|child)\s+(?:sits?|sitting)\b/gi, " "));
// "Ankle-deep in the juice, he steps in place", "Shin-deep in the water, he places the flat stones", "thrusts the shovel into the knee-deep snow" (118, 120, 122. denemeler): iş ayağın dibindedir, bel üstü çekim onu keser.
const SIG_YERDE = K.i`\b(?:(?:ankle|shin|calf)-deep|knee-deep\s+(?:snow|mud|sand|grain|clay))\b`, DERIN = K.i`\b(?:waist|chest|neck)-deep\b`, DURUP_BAKAN = K.i`^(?:[A-Z][^.]*?-deep[^.,]*,\s+)?(?:he|she|it)\s+(?:stares?|looks?|gaz(?:es)?|watch(?:es)?|listens?|stops?|halts?|freezes|pauses?)\b`;
const sigIs = (prompt) => SIG_YERDE.test(prompt) && !DERIN.test(prompt) && !DURUP_BAKAN.test(prompt);
export const bacakKadraji = (prompt) => (typeof prompt === "string" && (sigIs(prompt) || ((ayagiSarili(prompt) || BACAK_ISI.test(prompt) || BINEN.test(prompt) || SICRAYAN.test(prompt)) && !SUDA.test(prompt))) ? prompt.replace(BEL_USTU, (x) => `${/^[A-Z]/.test(x) ? "M" : "m"}edium wide`) : prompt);
// "A single bright violet thread is woven into his jacket hem": elli dokuz kahramanın on beşinde ayırt edici parça dikişteki tek iplikti. Uzaktan
// görünmez, çizilirse eteğinden parlak bir ip sarkar. Hikâyenin ipliği (kesilen, bağlanan, eşlenen) kalır.
const DIKIS_IPLIGI = K.i`\s*[;,.]\s*(?:and\s+)?(?:a|one)\s+single\s+(?:[\w-]+\s+){0,3}threads?\s+(?:(?:is|are)\s+)?(?:woven|stitched|sewn|embroidered|hangs|hanging)\s+(?:in|into|from|along|on)\s+(?:his|her|its|the)\s+[\w'’-]+(?:\s+[\w'’-]+){0,2}(?=\s*(?:[.;,]|$))`;
export const ipliksiz = (p) => (typeof p?.karakter === "string" && ![...(Array.isArray(p.sahneler) ? p.sahneler : []).map((x) => x?.prompt), p.nesne?.ad, p.nesne?.tarif].some((x) => /\bthread/i.test(String(x || ""))) ? { ...p, karakter: p.karakter.replace(DIKIS_IPLIGI, "") } : p);

// ───────── Üstünde durulan tekne dünyada yazar, takılan pervane dönmez ─────────
// "The stormy harbor lies on the left, the wooden pier stands on the right": balıkçı "the tilting deck" üstündeydi ama tekneyi hiçbir alan
// anlatmıyordu; her sahnede başka tekne ya da iskele çizilirdi. Yalnız konunun küçük teknesi tanınır, gemiye dokunulmaz.
const TEKNELI = K.u`(?<!\p{L})(?:tekne(?!k|r)|yelkenli)`;
const TEKNE = K.i`\b(?:\w*boats?|\w*ships?|vessel|trawler|yacht|schooner|ferry|raft|skiff|dinghy|deck)\b`;
const GUVERTE = K.i`\b(?:the|his|her|their)\s+(?:[\w-]+,?\s+){0,2}deck\b(?!\s+(?:of\s+(?:cards|the\s+(?:bus|house|bridge|cabin))|chair))`;
// "Fırtınalı denizde kürek çeken balıkçı ... yardımcıları kürek çeker" (31 Aralık, 78. deneme): dünya yalnız denizi ve kayalığı anlatıyor, ilk sahne tekneyi hiç
// anmıyordu; adam suyun ortasında ya da kıyıda, tekne her sahnede başka çizilirdi. Kürek çekilen filmde ana mekândaki bütün sahneler aynı teknededir.
const KUREKLI = K.u`(?<!\p{L})(?:kürek(?:ler\p{L}*)?\s+çek|küreklere\s+asıl)`;
const KUREK_CEKEN = K.i`\brow(?:s|ing)?\b(?=\s+(?:\w+ly\s+)?(?:the\s+(?:[\w-]+\s+){0,3}boat|towards?|through|against|across|from|hard|with|past|over|away)\b)|\boars?\b`;
const KARADA = K.i`\b(?:on|onto|along|across|over|against)\s+(?:the|a|an|his|her|their)\s+(?:[\w-]+,?\s+){0,3}(?:shore(?:line)?|beach|sand|pebbles|pier|dock|jetty|quay|harbou?r|rocks?|bank|riverbank|cliffs?|ground|grass|floor)\b`;
function kurekte(p, konu, dunya) {
  const ana = p.sahneler.filter((x) => !String(x?.yer || "").trim()).map((x) => String(x?.prompt || ""));
  if (!KUREKLI.test(kucuk([konu, ...p.sahneler.map((x) => x?.olay)].join(" "))) || ana.length < 2 || !ana.some((x) => KUREK_CEKEN.test(x)) || ana.some((x) => KARADA.test(x) || /\bunder ?water\b|\b(?:swims?|dives?|sinks?)\b/i.test(x))) return p;
  return { ...p, dunya: `The wet wooden floor of a small weathered brown wooden rowing boat with two long oars. ${dunya}` };
}
// "Kırk yaşındaki balıkçı, kayıkta su almayı önlemek için" (canlı clbi6f7x, 1 Ocak 09:00): dünya üç sahnede de "The small wooden dock stretches over gentle rippling water" dedi; adam kayığın çatlağını
// iskelede ayakta kapatıyor, ikinci karede kayık hiç yok, üçüncüde birden suyun ortasında. Konu kayığın içinde geçiyorsa zemin kayıktır, iskele dünyadan çıkar. Kıyıda, karada geçen iş kalır.
const KAYIKTA = K.u`(?<!\p{L})(?<!ayağında(?:ki)?\s)(?:kayı(?:kta|ğında|ğıyla|ğının?\s+içinde|kla)|sandal(?:da|ında|ıyla|ının?\s+içinde|la))(?!\p{L})`, KIYIDA_GECEN = K.u`(?<!\p{L})(?:kıyı|iskele|rıhtım|liman|sahil|kumsal|karaya|karada|yanaş|tersane|atölye)`, ISKELELI = K.i`\b(?:docks?|piers?|jetty|quay|wharf|target\s+water)\b`;
function kayigaKoy(p, konu, dunya) {
  const ana = p.sahneler.filter((x) => !String(x?.yer || "").trim()).map((x) => String(x?.prompt || ""));
  if (!KAYIKTA.test(kucuk(konu)) || KIYIDA_GECEN.test(kucuk([konu, ...p.sahneler.map((x) => x?.olay)].join(" "))) || !ana.length || ana.some((x) => KARADA.test(x) || /\bunder ?water\b|\b(?:swims?|dives?|sinks?|capsiz\w+|overturn\w+)\b/i.test(x))) return p;
  const gok = dunya.match(/\bunder\s+(?:an?|the)\s+[^.,;]*\bsky\b/i)?.[0], kalan = dunya.split(/(?<=[.!?])\s+/).filter((c) => !ISKELELI.test(c));
  const yanlar = kalan.some((c) => /\bon\s+the\s+(?:left|right)\b/i.test(c)) ? "" : " The pointed bow lies on the left, the flat stern stands on the right.";
  // Küçük kayıkta ayakta iş görülmez: çatlağı kapatan diz çöker, kürek çeken oturur. İş ilk cümlede kalır, duruş ikincidedir.
  const o = /\b(?:woman|girl|female)\b/i.test(String(p.karakter || "").slice(0, 80)) ? "She" : "He", duruslu = (m) => {
    if (/\b(?:he|she)\s+(?:\w+ly\s+)?(?:kneels|crouches|sits|squats|stands|lies)\b|\b(?:kneeling|crouching|sitting|seated|squatting|bench)\b|\bon\s+(?:one|both|his|her)\s+knees?\b/i.test(m.split(/(?<=[.!?])\s+/).slice(0, 3).join(" ")) || !/^(?:he|she)\s/i.test(m)) return m;
    const durus = /^[^.]*\b(?:oars?|rows?|rowing|paddl\w+)\b/i.test(m) ? `${o} sits on the wooden bench, one hand on each oar.` : /^[^.]*\b(?:press|push|stuff|wedg|plug|slid|jam|patch|bail|scoop|hammer|nail|seal|block)\w*\b/i.test(m) ? `${o} kneels on the boat floor in shallow water.` : "";
    return durus ? m.replace(/^(he|she)\s+lunges\s+forward\b/i, "$1 leans forward").replace(/(?<=[.!?])\s+/, ` ${durus} `) : m;
  };
  p = { ...p, sahneler: p.sahneler.map((x) => (String(x?.yer || "").trim() || typeof x?.prompt !== "string" ? x : { ...x, prompt: duruslu(x.prompt) })) };
  return { ...p, dunya: `The wet wooden floor of a small weathered brown wooden rowing boat with two long oars, open water all around${gok && !/\bsky\b/i.test(kalan.join(" ")) ? ` ${gok}` : ""}.${yanlar} ${kalan.join(" ")}`.trim() };
}
export function guvertede(p, konu) {
  const k = kucuk(konu), dunya = String(p?.dunya || "").trim();
  if (dunya && Array.isArray(p.sahneler) && !/^interior\b/i.test(dunya) && !TEKNE.test([dunya, p.karakter, p.nesne?.ad, p.nesne?.tarif].join(" "))) {
    const y = [kayigaKoy, kurekte].map((f) => f(p, konu, dunya)).find((q) => q !== p);
    if (y) return y;
  }
  if (!dunya || !Array.isArray(p.sahneler) || !TEKNELI.test(k) || /^interior\b/i.test(dunya)) return p;
  if (TEKNE.test([dunya, p.karakter, p.nesne?.ad, p.nesne?.tarif].join(" ")) || p.sahneler.some((x) => String(x?.yer || "").trim()) || !p.sahneler.some((x) => GUVERTE.test(String(x?.prompt || "")))) return p;
  const tekne = /yelkenli/.test(k) ? "small white wooden sailboat" : /balıkçı/.test(k) ? "small weathered white fishing boat" : "small weathered white wooden boat";
  return { ...p, dunya: `The wet wooden deck of a ${tekne}. ${dunya}` };
}
// "Teknenin pervanesine dolanan ağları keser" konusunda sahneler "the spinning propeller" yazdı: adam dönen pervaneye elini uzatıyordu.
const TAKILI = K.u`(?<!\p{L})(pervane|çark(?!ı?felek|ı?feleğ)|dişli)\p{L}*\s+(?:dolan|takıl|sıkış)`;
const DONEN = K.gi`\b(?:spinning|churning|whirling|whirring|rotating|turning)\s+(propeller|blades?|gears?|cogs?|wheel)\b`;
export function takiliCark(p, konu) {
  if (!TAKILI.test(kucuk(konu)) || !Array.isArray(p?.sahneler)) return p;
  const son = p.sahneler.length - 1; // sonunda kurtulan pervane dönebilir
  return { ...p, sahneler: p.sahneler.map((x, i) => (i < son && x?.prompt ? { ...x, prompt: String(x.prompt).replace(DONEN, "jammed $1") } : x)) };
}

// ───────── Olayda kahramanla birlikte iş gören, görüntüden düşmez ─────────
// "İki çocuk ve köpekleri küreyi itiyor" olayının prompt'unda tek çocuk, "robot çocuklara tutunarak" olayınınkinde yalnız robot vardı. Uzaktan
// görülen, koşulan, aranan canlı bilerek kadraj dışında kalabilir: yalnız aynı işi gören, tutunulan, kucaktaki canlı sorulur.
const UZAKTAKI = K.u`(?<!\p{L})(?:doğru|uza[kğ]|peş|için|gör|fark|bekle|ara(?:r|y)|bul|seslen|bağır|özle|düşün|hatırla|bırak|kurtar|koru|ulaş|çağır|izle)`;
const YAN_CANLILAR = [
  ["köpe[kğ]", "köpe(?:k|ği|kleri)", K.i`\b(?:dog|puppy|hound|husky|retriever|shepherd dog|sheepdog|terrier|collie|mastiff)\b`],
  ["kedi", "kedi(?:si|leri)?", K.i`\b(?:cat|kitten)\b`],
  ["at", "at(?:ı|ları)", K.i`\b(?:horse|mare|stallion|pony)\b`],
  ["(?:çocu[kğ]|torun)", "(?:çocu(?:k|ğu|klar|kları)|torun(?:u|ları))", K.i`\b(?:child|boy|girl|kid|toddler|son|daughter|grandson|granddaughter)\b`],
];
const CIFT_OLAY = K.u`(?<!\p{L})iki\s+(?:\p{L}+\s+)?(?:çocuk|kardeş|arkadaş|savaşçı|kadın|adam|asker|denizci)(?!\p{L})`;
const YAN_INSAN = K.i`\b(?:man|woman|boy|girl|child|warrior|soldier|sailor)\b`;
/** Olayda kahramanla birlikte iş gören yan kişinin kısa adı; yoksa "". yanlar: [{ ad, tarif }] */
export function yanindaOlan(olay, yanlar) {
  const x = kucuk(olay), kim = (r) => yanlar.find((k) => r.test(`${k.ad} ${String(k.tarif).split(",")[0]}`))?.ad;
  if (!x || UZAKTAKI.test(x)) return "";
  const cift = CIFT_OLAY.test(x) && kim(YAN_INSAN);
  if (cift) return cift;
  for (const [kok, yalin, r] of YAN_CANLILAR) {
    const birlikte = `(?<!\\p{L})(?:(?:ve|ile)\\s+(?:\\p{L}+\\s+){0,2}${yalin}(?!\\p{L})|${kok}\\p{L}*\\s+(?:tutun|sarıl|yaslan|birlikte|beraber)|(?:kucağında|sırtında|omzunda|yanında)(?:ki)?\\s+(?:\\p{L}+\\s+){0,2}${kok}\\p{L}*(?!\\p{L}))`;
    const ad = new RegExp(birlikte, "u").test(x) && kim(r);
    if (ad) return ad;
  }
  return "";
}

// "Davulcu sert bir vuruş yapar" (323. deneme, davul neden sert çalınır): üç karede de davulcu yoktu, davul kendi kendine çalıyordu. "Askerler gemileri iter"
// (165) olayında da gemiyi padişah tek başına itiyordu. Yalnız cümlenin öznesi olan, İngilizcesi belli iş sahibine bakılır; kahramanın kendisi sorulmaz.
const IS_SAHIPLERI = [
  ["davulcu", "drummer"], ["zurnacı", "zurna player", "piper|musician"], ["kemancı", "violinist", "fiddler|musician"], ["balıkçı", "fisherman", "fisher\\w*|angler"], ["çoban", "shepherd", "shepherd\\w*|herder"], ["bekçi", "watchman", "guard|keeper"],
  ["satıcı", "vendor", "seller|merchant|shopkeeper"], ["tüccar", "merchant", "trader"], ["şoför", "driver"], ["polis", "police officer", "police\\w*|officer|cop"], ["doktor", "doctor", "surgeon|physician|medic"], ["hemşire", "nurse"], ["öğretmen", "teacher"],
  ["garson", "waiter", "waitress|server"], ["aşçı", "cook", "chef"], ["fırıncı", "baker"], ["demirci", "blacksmith", "smith"], ["marangoz", "carpenter"], ["kaptan", "captain", "skipper"], ["denizci", "sailor", "crewman|crew"], ["asker", "soldier", "troops?|army|guards?|warrior"],
  ["padişah", "sultan", "king|ruler"], ["cellat", "executioner"], ["hırsız", "thief", "thieves|burglar|robber"], ["avcı", "hunter"], ["hakem", "referee", "umpire"], ["berber", "barber"], ["terzi", "tailor", "seamstress"], ["postacı", "mail carrier", "postm[ae]n|postwoman"],
  ["itfaiyeci", "firefighter", "firem[ae]n"], ["pilot", "pilot"], ["hamal", "porter"], ["çiftçi", "farmer"], ["muhafız", "guard", "guardsm[ae]n|soldier"], ["müşteri", "customer", "client|shopper|patron"],
];
const IS_SIFATI = "(?:(?:bir|iki|üç|dört|birkaç|diğer|öteki|genç|iri|yorgun|kızgın|öfkeli|şaşkın|köyün|sarayın|geminin|\\p{L}{2,}l[ıiuü])\\s+){0,3}";
const IS_ADININ_ARDI = "(?=\\s*,|\\s+(?!çocu|kız|kadın|adam|oğlan|genç|dede|nine|teyze|amca|usta|baba|anne|gibi|kıyafet|kılığ|ol(?:an|ur|ma|du|mak)|\\p{L}+s[ıiuü](?:n|yl|\\s|$)|ordu|heykel|resm))";
/** Olayın öznesi kahramandan başka bir iş sahibiyse ve karede hiç yoksa İngilizce adı; yoksa "". */
export function karesizIsSahibi(olay, kahraman, kare) {
  const x = kucuk(olay).trim(), kim = kucuk(kahraman);
  for (const [tr, ad, es] of IS_SAHIPLERI) {
    if (!x.includes(tr) || kim.includes(tr)) continue;
    const ozne = new RegExp(`(?:^|(?:ken|[ıiuü]nc[ae])\\s+)${IS_SIFATI}${tr}(?:l[ae]r)?${IS_ADININ_ARDI}`, "u").test(x);
    if (ozne && !new RegExp(`\\b(?:${ad}${es ? `|${es}` : ""})s?\\b`, "i").test(kare)) return ad;
  }
  return "";
}

// Kahraman "ak saçlı usta" iken tarifi "A man in his 50s", sahneleri bir "He", bir "The master" diyordu (352. deneme): yanında çırak da varken resim modeli üçüncü bir adam çizebilir.
// Kendi adı geçen 17 film var (çoban, gezgin, marangoz, bekçi). İş tarife yazılınca ikisi aynı kişi olur; sahnelere dokunulmaz.
const KAHRAMAN_ISLERI = [...IS_SAHIPLERI, ["usta", "master", "craftsman|artisan"], ["çırak|çırağ", "apprentice"], ["gezgin|yolcu", "traveler", "traveller|wanderer"], ["müzisyen", "musician"], ["piyanist", "pianist", "musician"], ["ressam", "painter", "artist"], ["heykeltıraş", "sculptor", "artist"],
  ["saatçi", "watchmaker", "clockmaker"], ["bahçıvan", "gardener"], ["dağcı", "climber", "mountaineer"], ["dalgıç", "diver"], ["madenci", "miner"], ["savaşçı", "warrior", "fighter"], ["şövalye", "knight"], ["dansçı", "dancer"], ["öğrenci", "student", "pupil"], ["oduncu", "woodcutter", "lumberjack"], ["pastacı", "pastry chef", "baker"],
  // "Görmeyen atletin rehberi" filminde tarif "A man in his late 30s", sahneler "The guide trips" diyordu (366. deneme); antrenör (170) da öyleydi.
  ["rehber", "guide"], ["antrenör", "trainer", "coach"], ["boksör", "boxer", "fighter"], ["atlet|koşucu", "athlete", "runner"], ["kaleci", "goalkeeper", "goalie"], ["futbolcu", "footballer", "striker|player"], ["sürücü", "driver"], ["yüzücü", "swimmer"], ["bisikletçi|bisikletli", "cyclist", "rider"], ["halterci", "weightlifter", "lifter"],
  ["gazeteci|muhabir", "journalist", "reporter"], ["fotoğrafçı", "photographer"], ["bilim (?:insan|adam|kadın)ı", "scientist", "researcher"], ["mühendis", "engineer"], ["dedektif", "detective", "investigator"], ["kütüphaneci", "librarian"], ["çöpçü|temizlikçi", "cleaner", "sweeper|janitor"], ["makinist", "driver", "engineer"], ["kurye", "courier", "rider"],
  ["tamirci", "mechanic", "repairman"], ["çömlekçi", "potter"], ["kunduracı|ayakkabıcı", "shoemaker", "cobbler"], ["büyücü", "wizard", "sorcerer|magician"], ["sihirbaz", "magician"], ["cadı", "witch"], ["kral", "king"], ["kraliçe", "queen"], ["prens", "prince"], ["prenses", "princess"], ["korsan", "pirate"], ["keşiş", "monk"], ["gelin", "bride"], ["damat", "groom"],
  ["kameraman", "cameraman", "videographer"], ["şarkıcı", "singer"], ["oyuncu", "actor", "actress"], ["palyaço", "clown"], ["cambaz", "acrobat"], ["astronot", "astronaut"], ["arkeolog", "archaeologist"], ["samuray", "samurai"], ["kovboy", "cowboy"], ["mahkum|mahkûm|tutuklu", "prisoner", "inmate"], ["simyacı", "alchemist"], ["saraç|derici", "leatherworker", "saddler"]];
/** Kahramanın sahnelerde geçen ama tarifinde olmayan işi ("the shepherd"); yanındakinin adı ya da tarifi aynı işi söylüyorsa "". */
export function kahramaninIsi(kahraman, bilinen, sahneler) {
  const metin = sahneler.join(" ");
  for (const kim of kucuk(kahraman).split(/,|(?<!\p{L})(?:ve|ile|yanındaki)(?!\p{L})/u).map((x) => x.trim()).filter(Boolean)) {
    const is = KAHRAMAN_ISLERI.find(([tr]) => new RegExp(`(?<!\\p{L})(?:${tr})(?:s?[ıiuü])?(?:\\s+(?:kız|oğlan|çocuk|kadın|adam|genç))?\\s*$`, "u").test(kim));
    if (!is) return "";
    const adlar = `${is[1]}${is[2] ? `|${is[2]}` : ""}`;
    // "Genç boksör ve yaşlı antrenörü" (170. deneme): boksörün tarifi yan kişide yazılıysa kahraman sıradaki kişidir.
    if (new RegExp(`\\b(?:${adlar})\\b`, "i").test(bilinen)) continue;
    return metin.match(new RegExp(`\\bthe\\s+(?:(?!(?:and|or|of|to|with|in|on|at|for|his|her|other|another|second|new|rival)\\b)[a-z-]+\\s+){0,2}?(${adlar})\\b(?=['’]s\\b|\\s+(?:\\w+ly\\s+)?[a-z]+s\\b|\\s*[,.;]|\\s+(?:and|with|from|in|on|as|while)\\b)`, "i"))?.[1].toLowerCase() || "";
  }
  return "";
}

// ───────── Gitmiş eşya çizilmez ─────────
// "the heavy fishing nets now gone from the deck" (322. deneme, üçüncü sahne): resim modeli yokluğu çizemez, adı geçen ağları güverteye koyar; kare kodu da
// ana eşyanın tarifini eklerdi. Işık, hava ve kişi dışarıdadır: "the light is gone" karanlığı anlatır.
const GITMEYEN = "light|lights|sun|moon|star|stars|storm|rain|snow|fog|mist|smoke|wind|clouds?|ice|flame|flames|fire|glow|colou?r|water|sea|[a-z]*m[ae]n|[a-z]*wom[ae]n|boy|girl|child|people|crowd|everyone|[a-z]+er";
const YOK_ARASI = tembel(() => new RegExp(`,\\s*(?:with\\s+|and\\s+)?(?:the|his|her|its)\\s+(?:[\\w-]+\\s+){0,4}?(?!(?:${GITMEYEN})\\s)[a-z]+\\s+(?:now|already|all|long|completely)\\s+gone(?:\\s+from\\s+(?:the|his|her|its)\\s+[\\w\\s-]{2,30}?)?(?=[,.;!]|$)`, "gi"));
const YOK_CUMLESI = tembel(() => new RegExp(`^(?:The|His|Her|Its)\\s+(?:[\\w-]+\\s+){0,4}?(?!(?:${GITMEYEN})\\s)[a-z]+\\s+(?:is|are)\\s+(?:now\\s+|already\\s+|all\\s+|completely\\s+)?gone(?:\\s+from\\s+(?:the|his|her|its)\\s+[\\w\\s-]{2,30}?)?(?:,\\s+leaving\\s+[^.]*)?\\.$`));
/** "..., the nets now gone from the deck" ve "The bags are gone." sözlerini atar; geriye cümle kalmıyorsa dokunmaz. */
export function gitmisSozsuz(metin) {
  const x = String(metin || "");
  if (!x.includes(" gone")) return x;
  const yeni = cumleler(x.replace(YOK_ARASI, "")).filter((c) => !YOK_CUMLESI.test(c)).join(" ");
  return yeni.trim() ? yeni : x;
}

// ───────── Olayda anılan ipucu karede görünür ─────────
// "İki avcı, ellerindeki boş tüfeklerle tilkiyi takip eder", ipucu "Avcıların elindeki boş ve paslı av tüfekleri", oysa ilk sahnenin prompt'unda tüfek yok
// (31 Aralık): final, izleyicinin hiç görmediği bir eşyaya dayanır. Yalnız İngilizcesi belli eşyalara bakılır; ipucu da o sahnenin olayı da adını söylemelidir.
export const IPUCU_ESYASI = [
  ["tüfe[kğ]", "rifle", "guns?|shotguns?|muskets?"], ["atkı|fular", "scarf", "scarves|shawl|cloth"], ["şapka|kasket", "hat", "caps?|beret|beanie"], ["oyunca[kğ]|bez bebe[kğ]", "toy", "dolls?|teddy|puppet|figurine|model"],
  ["fotoğraf", "photograph", "photos?|pictures?|portraits?|camera"], ["tasma", "leather collar", "(?:dog|cat|its|old|worn|frayed|red|blue|brass|metal|studded|'s)\\s+collar|collar\\s+(?:around|on)\\s+(?:its|the\\s+(?:dog|cat|wolf|horse))|leash|harness"], ["mektu[pb]", "letter", "envelopes?|papers?|notes?"], ["kolye|madalyon", "necklace", "pendants?|lockets?|medallions?|amulets?|chain"],
  ["yüzü[kğ](?!oyun|\\p{L}*\\s+parma[kğ])", "ring", "band"], ["pusula", "compass", "compasses"], ["harita", "map", "parchment|scroll"], ["defter", "notebook", "books?|diary|journal"], ["kita[pb](?!e|lı[kğ])", "book", "notebook|volume|tome"], ["madalya(?!on)", "medal", "medals"],
  ["fener(?!bahçe)", "lantern", "lamps?|flashlight|torch|lighthouse"], ["künye", "tag", "tags"], ["eldiven", "glove", "mittens?"], ["bıça[kğ](?!\\p{L}*\\s+sırt)|hançer", "knife", "knives|daggers?|blades?"], ["baston", "cane", "sticks?|staff"],
  ["düdü[kğ]", "whistle", "whistles"], ["gözlü[kğ]", "glasses", "goggles|spectacles"], ["rozet", "badge", "pins?|brooch"], ["mendil", "handkerchief", "kerchief|cloth"], ["matara", "canteen", "flask|bottle"], ["bilet", "ticket", "slip|paper"],
  ["(?:cep|kol|köstekli|altın|gümüş) saat", "watch", "watches|clocks?|medallions?|bracelets?"], ["(?<!elektrik )anahtar", "key", "keychain|keyring|keyhole|wrench|spanner"], ["zil(?!iyon)|çan(?!a[kğ]|ta|kır)", "bell", "\\w*bells?"], ["kutu(?!p|r)", "box", "\\w*box(?:es)?|case|crate|(?<!(?:his|her|its|their)\\s)chest|package|container"], ["ayakkabı", "shoe", "boots?|sneakers|slippers|sandals"],
  ["yuva(?!rla|l)", "nest", "den|burrow|hole"], ["tüy(?!\\s+gibi|ler\\p{L}*\\s+ürper)", "feather", "plume|down"], ["düğme", "button", "buttons"], ["yuma[kğ]", "yarn", "threads?|twine|string|spool"], ["mum(?!ya|lu)", "candle", "candlelight"], ["mama kab|k[aâ]se(?!r|t)", "bowl", "dish"], ["battaniye", "blanket", "quilt"],
  ["şemsiye", "umbrella", "parasol"], ["kurdele", "ribbon", "bow"], ["bilezi[kğ]|bilekli[kğ]", "bracelet", "bangle|wristband"], ["küpe(?!şte)", "earring", "earrings"], ["bavul|valiz", "suitcase", "luggage|trunk|bag"], ["çanta", "bag", "satchel|backpack|purse|pouch|rucksack|sack|knapsack|pack|\\w*bags?"], ["zarf(?!ında(?!\\p{L}))", "envelope", "letters?|papers?"],
  ["halat", "rope", "cords?|lines?"], ["heykel(?!t[ıi]ra)", "statue", "sculpture|figure|bust|figurine"], ["ayna", "mirror", "mirrored|reflection"], ["maske", "mask", "masked"], ["boncu[kğ]", "bead", "beaded"], ["tohum", "seed", "seedling"], ["cüzdan", "wallet", "purse|billfold"],
].map(([tr, ad, benzeri]) => [tembel(() => new RegExp(`(?<!\\p{L})(?:${tr})(?![cç][ıiuü])(?!l[ıiuü](?!\\p{L}))(?!\\p{L}*\\s+ses)`, "u")), tembel(() => new RegExp(`\\b(?:${ad}s?|${benzeri})\\b`, "i")), ad]);
// Aranan, bulunamayan, çalınan, özlenen, hatırlanan eşya o sahnede yoktur ("Zili çalar" oradadır); çan sesi de görünmez. "Gözlüklü adam" eşyayı değil kişiyi söyler.
export const ORADA_YOK = K.u`(?<!\p{L})(?:kayb|kayıp|yitir|yitik|ara(?:r|y(?:an|ıp|ış|acak)|ma(?:ya|k)|dı|n(?:an|ıyor|ır|dı))|arıyor|bulam[aı]|bulun(?:amaz|am[ıa]y|mu?yor)|çalın|olma(?:dı[kğ]|ya[nc]|z)|özl[eü]|unut|yok(?!uş|sul)|hatırla|anımsa|hayal|düşün|rüya|yerinde değil)`;
// İpucunun kendisi son sözüdür: "Halat izi" halat değildir.
const ipucuBasi = (ipucu) => kucuk(ipucu).match(/\p{L}+/gu)?.at(-1) || "";
const IZ = K.u`^(?:iz(?:i|ler|leri)?|gölge(?:si|ler|leri)?|yansıma(?:sı|ları)?)$`;
const olayinEsyasi = (ipucu, olay) => (ORADA_YOK.test(kucuk(olay)) || IZ.test(ipucuBasi(ipucu)) ? null : IPUCU_ESYASI.find(([tr]) => tr.test(kucuk(ipucu)) && tr.test(kucuk(olay))) || null);
// Sesi, kokusu, titreyişi olan ipucu karede bir eşya değildir.
const GORUNMEZ = K.u`(?<!\p{L})(?:ses(?!siz)|tıkırtı|mırıltı|vızıltı|uğultu|fısıltı|çırpış|çırpınış|koku|nefes|sıcaklı[kğ]|titreşim|sarsıntı|his)`;
// "Sandığın içindeki mektup" baştan gösterilirse cevap açılışta söylenir: saklı duran ipucu ancak olay onu gösteriyorsa istenir.
const SAKLI = K.u`(?<!\p{L})(?:içinde(?:ki\p{L}*)?|altında(?:ki\p{L}*)?|ardında(?:ki\p{L}*)?|sakl[ıa]\p{L}*|gizl[ie]\p{L}*)(?!\p{L})`;
// "Annesinin ölümü", "kadının suskunluğu", "saatin durması" karede eşya değildir: "onu adı, rengi ve yeriyle yaz" denince yazar ölü anneyi ilk kareye koyar (denetim, #858).
// Tasma, düğme, sandık, gözlük, parmaklık aynı seslerle biter ama eşyadır.
const SOYUT = K.u`^(?:ölüm|sevgi|sevda|aşk|özlem|korku(?!lu[kğ])|anı(?:s[ıi]|lar\p{L}*)?$|hatıra|acı(?:s[ıi]|lar\p{L}*)?$|umu[td]|keder|hüz[üu]?n|pişman|vicdan|sır(?:r\p{L}*|lar\p{L}*)?$|yalan|düşünce|inan[cç]|şüphe|kuşku|merak|gurur|öfke|yas[ıi]?$|hayal|rüya|kararı?$|davranış|bakış|gülüş|gülümse|duruş|yürüyüş|susuş|söz(?:ü|ler\p{L}*)?$|gerçe[kğ]|geçmiş|sadakat|güven|cesaret|sab[ır]|zaman|eme[kğ]|niyet|huzur|üzüntü|sevin[cç])`;
const EYLEMI = K.u`m[ae]s[ıi]$|[dt][ıiuü]ğ[ıiuü]$`, HALI_ADI = K.u`l[ıiuü][kğ][ıiuü]?$`;
const ESYA_ADI = K.u`^(?:(?:el|tas|as|yaz|sar|dol|kıy|bas|kaz|oy|kav|hur|ya|ar|sine|lok|doku|dondur)ması|(?:çiz|düğ|çeş|dil|işle|döv|süsle|ör|böl|kes)mesi|(?:san|fın|kan)dığı|(?:yas|yır|ar|fıs)tığı|(?:pa|las|çen|ker|plas|te)tiği|gediği|kütüğü|koltuğu|düdüğü|(?:ba|göz|baş|ön|ter|yağmur|çaydan|şeker|tuz|biber|kol|kulak|kitap|mezar|batak|diz|mum|kül|sabun|çalı|taş|kum|saz|ayakkabı|parmak|korku|çiçek|anahtar|bıçak|ok|göğüs|omuz|ağız|boyun|bilek|gece|gelin|ağaç|odun|kömür|buz|yem|su|ara|pul|çul|kı|de|çe|o|i|bö|havlu|tepsi|fişek|ekmek|ateş|yüz|kapak)l[ıiuü][kğ][ıiuü]?)$`;
const soyutMu = (bas) => SOYUT.test(bas) || ((EYLEMI.test(bas) || HALI_ADI.test(bas)) && !ESYA_ADI.test(bas));
const govde = (k) => k.slice(0, 4).replace(/[ğbcd]$/, (h) => ({ ğ: "k", b: "p", c: "ç", d: "t" })[h]);
// "Ağda titreyen bir tüy": yazar tüyü beyaz, finalde çıkan kuşu renksiz yazdı; ikisi ayrı renkte çizilirse cevap tutmaz.
const HAYVAN_PARCASI = K.u`^(?:tüy(?:ü|ler\p{L}*)?|pati(?:si|ler\p{L}*)?|pençe(?:si|ler\p{L}*)?|gaga(?:sı|lar\p{L}*)?|yele(?:si|ler\p{L}*)?|toyna(?:k|ğı|klar\p{L}*))$`; // patika, patik, yelek değil
/** Görüntü yazarına: ipucu hangi sahnelerin olayında geçiyorsa o prompt'larda, hiçbirinde geçmiyorsa ilk sahnede görünür. */
export function ipucuSatiri(ipucu, olaylar) {
  const metin = kucuk(ipucu).trim().replace(/["”.]+/g, ""), sozler = metin.match(/\p{L}+/gu) || [];
  if (sozler.length < 2 || GORUNMEZ.test(metin) || !olaylar.some((o) => String(o || "").trim())) return "";
  if (soyutMu(ipucuBasi(ipucu)) && !IPUCU_ESYASI.some(([tr]) => tr.test(metin))) return "";
  const son = govde(sozler.at(-1)), gecen = olaylar.map((o) => Boolean(olayinEsyasi(ipucu, o)) || (kucuk(o).match(/\p{L}+/gu) || []).some((k) => govde(k) === son)), nolar = olaylar.flatMap((o, i) => (gecen[i] && !ORADA_YOK.test(kucuk(o)) ? [i + 1] : []));
  if (!nolar.length && (gecen.some(Boolean) || SAKLI.test(metin))) return "";
  return `Finalin ipucu ("${String(ipucu).trim().replace(/["”.]+/g, "")}") izleyicinin gözü önünde durur: ${nolar.length ? `${nolar.join(". ve ")}. sahnenin` : "hiçbir olay onu yazmıyor, bu yüzden 1. sahnenin"} prompt'u onu İngilizce adı, rengi ve durduğu yerle ${nolar.length ? "" : "küçük ama seçilir bir ayrıntı olarak "}ilk iki cümlede söyler, anlamını açıklamaz.${HAYVAN_PARCASI.test(ipucuBasi(ipucu)) ? " Rengi finaldeki hayvanınkiyle aynıdır." : ""}\n`;
}
/** İpucu eşyasını olayı söyleyip prompt'u göstermeyen sahnede o eşyanın adı; yoksa "". Yüzün yakın planı eşyayı almaz: başka sahnede görünüyorsa (filmde) yeter. */
export function ipucuGorunmeyen(ipucu, olay, gorunen, nesneAdi = "", filmde = "") {
  const [, en, adi] = olayinEsyasi(ipucu, olay) || [];
  if (!en || en.test(gorunen) || (/\bclose-?up\b/i.test(gorunen) && en.test(filmde))) return "";
  const ad = String(nesneAdi || "").trim().replace(/^(?:the|an?)\s+/i, "");
  return `the ${en.test(ad) ? ad : adi}`;
}

// "Yırtık ağın düğümlerini iğneyle birleştirir" yazan sahnenin prompt'unda iğne yok (70. deneme), "bastonuyla yürür" yazanda baston yok (27): eller boşlukta iş yapar.
// Yalnız olayın "-yla, ile" diye andığı, tek anlamlı el aletlerine bakılır; yüzün yakın planı aleti almaz.
const EL_ALETI = [
  ["kür(?:ek|eğiy)", "shovel", "spade|oars?|paddles?"], ["çekiç|çekiciy", "hammer", "mallet|sledge\\w*"], ["testerey?|testeresiy", "saw", "saws|sawing|\\w*saw"], ["balta|baltası", "axe", "ax|hatchet"], ["iğne|iğnesi", "needle", "needles|hook"],
  ["bıça[kğ]|bıçağıy", "knife", "blade|dagger"], ["makas|makasıy", "scissors", "shears"], ["fırça|fırçası", "brush", "\\w*brush\\w*"], ["süpürge|süpürgesi", "broom", "brush"], ["tırmı[kğ]|tırmığıy", "rake", "rakes"], ["keski|keskisi", "chisel", "chisels"],
  ["fener(?!bahçe)|feneriy?", "lantern", "flashlights?|torch(?:es)?|lamps?|beam"], ["levye", "crowbar", "bar|lever|rod"], ["baston|bastonuy", "cane", "stick|staff"], ["değne[kğ]|değneğiy", "staff", "stick|cane|crook|pole|rod"], ["sopa|sopası", "stick", "sticks|bat|staff|pole|rod|bar|branch|cane"], ["merdiven", "ladder", "ladders|stairs?|steps|stairway|staircase"],
].map(([tr, ad, benzeri]) => [tembel(() => new RegExp(`(?<!\\p{L})(?:${tr})(?:y?l[ae]|\\s+ile)(?!\\p{L})`, "u")), tembel(() => new RegExp(`\\b(?:${ad}s?|${benzeri})\\b`, "i")), ad]);
export function aletiGorunmeyen(olay, gorunen, dunya = "") {
  const o = kucuk(olay), bul = !ORADA_YOK.test(o) && !/\bclose-?up\b/i.test(gorunen) && EL_ALETI.find(([tr, en]) => tr.test(o) && !en.test(gorunen));
  if (bul?.[2] === "ladder" && bul[1].test(dunya)) return ""; // evin merdiveni elde taşınmaz
  return bul ? `the ${bul[2]}` : "";
}
/** İpucu eşyasını hiçbir olay yazmıyor ve finalden önce hiçbir kare göstermiyorsa eşyanın adı: izleyici onu ilk kez cevapla birlikte görür (49: "eski bir köpek tasması"). */
export function ipucuGecKalan(ipucu, olaylar, oncekiler, nesneAdi = "") {
  const metin = kucuk(ipucu), bul = !IZ.test(ipucuBasi(ipucu)) && !GORUNMEZ.test(metin) && !SAKLI.test(metin) && !ORADA_YOK.test(metin) && olaylar.some((o) => String(o || "").trim()) && IPUCU_ESYASI.find(([tr]) => tr.test(metin));
  if (!bul || bul[1].test(oncekiler) || olaylar.some((o) => bul[0].test(kucuk(o)))) return "";
  const ad = String(nesneAdi || "").trim().replace(/^(?:the|an?)\s+/i, "");
  return `the ${bul[1].test(ad) ? ad : bul[2]}`;
}

// ───────── Editör cümleyi düzeltirken filmden kimseyi çıkarmaz ─────────
// "İki arkeolog ve sadık köpekleri ... sütunu omuzlarlar" cümlesi editörden "Arkeolog ... sütunu tüm gücüyle omuzlar" diye döndü; film tek kişiyle yazıldı.
const KISI_KOKLERI = ["iki(?=\\s)", "üç(?=\\s)", "köpe[kğ]", "kedi", "kurt(?!ar|ul)|kurdu", "at(?:ı|ıyla|la|lar|ları|larıyla)?(?!\\p{L})", "kuş(?!a[kğt])", "kuzu", "çocu[kğ]", "torun", "oğl(?!a[kğ])|oğul", "kız(?:ı|ıyla|lar|ları|larıyla)?(?!\\p{L})", "anne", "baba", "dede", "nine", "karde[şs]", "çıra[kğ]", "arkadaş", "eş(?:i|iyle|leri)(?!\\p{L})", "yavru", "çift(?:i|in|le)?(?!\\p{L})"].map((k) => tembel(() => new RegExp(`(?<!\\p{L})(?:${k})`, "u")));
/** Eski cümlede olup yenisinde olmayan ilk kişi ya da sayı; hepsi duruyorsa "". */
export const kisisiDusen = (eski, yeni) => KISI_KOKLERI.map((r) => kucuk(eski).match(r)?.[0]).find((x, i) => x && !KISI_KOKLERI[i].test(kucuk(yeni))) || "";

// "He hauls the small, shivering dog ..., both arms wrapped tightly around the lead dog": filmde tek köpek var, "lead dog" kızak takımının başıdır ve ikinci köpek
// çizdirir (320 sahnenin 17'si). Sürü, takım ya da ikinci bir köpek yoksa adı yalnız türüdür.
const ONDER = K.gi`\b(the)\s+lead\s+(dog|cat|horse|goat|wolf|sheep|donkey|camel|mule|bird|elephant|puppy|kitten)\b`;
const SURULU = K.i`\b(?:sled|sleigh|pack|herd|flock|team|convoy|caravan|dogs|cats|horses|goats|wolves|donkeys|camels|mules|birds|elephants|puppies|kittens|(?:second|other|another|younger|older)\s+(?:dog|cat|horse|goat|wolf|sheep|donkey|camel|mule|bird|elephant|puppy|kitten))\b`;
const metinde = (p, f) => {
  const yaz = (x) => (typeof x === "string" ? f(x) : x), kisi = (k) => (k && typeof k === "object" ? { ...k, ad: yaz(k.ad), tarif: yaz(k.tarif) } : k);
  return { ...p, karakter: yaz(p.karakter), dunya: yaz(p.dunya), ...("ikinci" in p ? { ikinci: kisi(p.ikinci) } : {}), ...("ucuncu" in p ? { ucuncu: kisi(p.ucuncu) } : {}), ...("nesne" in p ? { nesne: kisi(p.nesne) } : {}), sahneler: p.sahneler.map((x) => (x ? { ...x, yer: yaz(x.yer), prompt: yaz(x.prompt), ...("ara" in x ? { ara: yaz(x.ara) } : {}) } : x)) };
};
export function tekHayvanAdi(p) {
  if (!Array.isArray(p?.sahneler)) return p;
  const hepsi = [p.karakter, p.dunya, p.ikinci?.ad, p.ikinci?.tarif, p.ucuncu?.ad, p.ucuncu?.tarif, ...p.sahneler.flatMap((x) => [x?.prompt, x?.yer, x?.ara])].map((x) => String(x || "")).join(" ");
  return hepsi.search(ONDER) >= 0 && !SURULU.test(hepsi) ? metinde(p, (x) => x.replace(ONDER, "$1 $2")) : p;
}
// "yer": "The long metal ladder lies horizontally across the thin ice." üç sahnede de yazıldı (94. deneme): bu bir yer değil, eşyanın dünyadaki duruşudur. "Elsewhere" sayılınca
// ortadaki sahne donmuş gölü ve göğü kaybediyordu. En az iki sahnede aynıysa ve dayandığı zemin dünyadaysa dünyanın cümlesi olur.
const DURUS = K.i`^(?:(?:elsewhere|inside),?\s+)?((?:the|an?)\s+(?:[\w-]+\s+){1,5}?(?:lies|rests|stretches|leans|hangs|stands|sits)\s+(?:[a-z]+\s+){0,2}?(?:across|on|over|along|against|atop|upon)\s+the\s+(?:[\w-]+\s+){0,2}([\w-]+))\.?$`;
export function esyaDurusu(p) {
  if (!Array.isArray(p?.sahneler) || typeof p.dunya !== "string") return p;
  const yerler = p.sahneler.map((x) => String(x?.yer || "").replace(/\s+/g, " ").trim()), duruslar = yerler.map((y) => y.match(DURUS)), ilk = duruslar.find(Boolean);
  const ayni = (m) => m && m[1].toLowerCase() === ilk[1].toLowerCase();
  // Düzeltme turu onu tek sahnede bıraktı: eşya başka sahnede de anılıyorsa duruş yine bütün filmindir.
  const esya = ilk?.[1].match(/^(?:the|an?)\s+(?:[\w-]+\s+)*?([\w-]+)\s+(?:lies|rests|stretches|leans|hangs|stands|sits)\b/i)?.[1], baskada = esya && p.sahneler.some((x, i) => !duruslar[i] && new RegExp(`\\b${esya}\\b`, "i").test(String(x?.prompt || "")));
  if (!ilk || (duruslar.filter(ayni).length < 2 && !baskada) || !new RegExp(`\\b${ilk[2]}\\b`, "i").test(p.dunya)) return p;
  const cumle = `${ilk[1][0].toUpperCase()}${ilk[1].slice(1)}.`, uzun = `${p.dunya} ${cumle}`.split(/\s+/).length > 62;
  return { ...p, dunya: uzun || p.dunya.toLowerCase().includes(ilk[1].toLowerCase()) ? p.dunya : `${p.dunya.replace(/([^.!?])\s*$/, "$1.")} ${cumle}`, sahneler: p.sahneler.map((x, i) => (ayni(duruslar[i]) ? { ...x, yer: "" } : x)) };
}
// Dünya "The leaking fuel tank lies on the left" diyor, son sahnede tank kuru (97. deneme): dünya her sahneye girdiği için onarılan tank son karede yine akıtır. Olayın değiştirdiği
// hâl dünyanın değil sahnenindir: sıfat dünyadan düşer, değişene kadarki sahneler onu kendi cümlesinde söyler.
const DEGISEN = [
  ["leaking", K.i`\b(?:dry|sealed|patched|stops?\s+leaking|no\s+longer\s+leaks?)\b`], ["burning|blazing|flaming", K.i`\b(?:extinguished|smou?ldering|put\s+out|(?:fire|flames?)\s+(?:is|are|goes|go|dies?)\s+out)\b`],
  ["locked|closed|shut|sealed", K.i`\b(?:opens?|open|opened|ajar|swings?\s+(?:wide|back|inward|outward))\b`], ["broken|jammed|stuck", K.i`\b(?:repaired|mended|fixed|sturdy|intact|stands?\s+(?:\w+ly\s+)?(?:upright|firm|steady|straight)|without\s+wobbling|whole\s+again|spins?|turns?\s+(?:again|smoothly|freely)|works?\s+again)\b`],
  ["unlit|extinguished", K.i`\b(?:lit|burns?|blaz(?:es|ing)|glows?|alight|flares?)\b`],
];
export function degisenHal(p) {
  if (typeof p?.dunya !== "string" || !Array.isArray(p.sahneler) || p.sahneler.length < 2) return p;
  let dunya = p.dunya, sahneler = p.sahneler;
  // Yazar ana mekânı her sahnenin yer alanına yeniden yazıyor ("Inside the massive engine room"): o sahne de oradadır.
  const ilkCumle = p.dunya.split(/[.;]\s/)[0].toLowerCase(), orada = (x) => (String(x?.yer || "").toLowerCase().match(/[a-z]{4,}/g) || []).every((k) => k === "inside" || ilkCumle.includes(k));
  for (const [hal, sonra] of DEGISEN) {
    const m = dunya.match(new RegExp(`\\b(?:the|an?)\\s+((?:[\\w-]+\\s+){0,2}?)(${hal})\\s+((?:[\\w-]+\\s+){0,2}?)([a-z]{3,})(?=\\s+(?:lies|stands|sits|rises|hangs|is)\\b)`, "i"));
    if (!m) continue;
    const [, , sifat, , ad] = m, degisir = (x) => String(x?.prompt || "").split(/(?<=[.!?])\s+/).some((c) => new RegExp(`\\b${ad}\\b(?!['’-])`, "i").test(c) && sonra.test(c.replace(new RegExp(`\\b(?:${hal})\\b`, "gi"), " ")) && !/\b(?:tries|trying|refuses|won't|not|almost|half)\b/i.test(c));
    const ilk = sahneler.findIndex((x, i) => i && orada(x) && degisir(x));
    if (ilk < 0) continue;
    const sil = (x) => x.replace(new RegExp(`\\b(${hal})\\s+(?=(?:[\\w-]+\\s+){0,2}?${ad}\\b)`, "gi"), "").replace(/\b([Aa]n?)\s+(?=([a-z]))/g, (_, a, h) => `${a[0]}${/[aeiou]/.test(h) ? "n" : ""} `);
    dunya = sil(dunya);
    // "The broken chair lies on the left", son sahnede sandalye "stands perfectly upright" (133. deneme): kahramanın elinden geçen eşya bir de sabit yerinde durmaz, dünyada yalnız ötekinin yeri kalır.
    if (/broken/.test(hal) && sahneler.filter((x) => new RegExp(`(?:^|[.!?]\\s+)(?:He|She)\\s[^.;]*?\\b(?:the|his|her|its)\\s+(?:[\\w-]+\\s+){0,3}?${ad}\\b(?!['’-])`).test(String(x?.prompt || ""))).length > 1)
      dunya = dunya.replace(new RegExp(`(^|[.;]\\s+)The\\s+(?:[\\w-]+\\s+){0,2}?${ad}\\s+(?:lies|stands|sits)\\s+on\\s+the\\s+(?:left|right),\\s+(?:and\\s+)?the\\b`, "i"), "$1The");
    // Değişmeden önceki sahne eşyayı sıfatsız anıyorsa sıfatı kendi söyler: açılışta tank yine sızdırır, kapı yine kapalıdır.
    sahneler = sahneler.map((x, i) => (typeof x?.prompt !== "string" ? x : { ...x, prompt: i >= ilk ? sil(x.prompt) : new RegExp(`\\b(?:${hal})\\b[^.;]*\\b${ad}\\b|\\b${ad}\\b[^.;]*\\b(?:${hal})\\b`, "i").test(x.prompt) ? x.prompt : x.prompt.replace(new RegExp(`\\b(the|his|her|its)\\s+((?:[\\w-]+\\s+){0,2}?${ad})\\b(?!['’-])`, "i"), `$1 ${sifat.toLowerCase()} $2`) }));
  }
  return dunya === p.dunya ? p : { ...p, dunya, sahneler };
}
export const MANTIK_KURALLARI = () => [KISININ_UZVU, UZUVDAKI, String(kisininUzvu), ISLAK_ONCE, ISLAK_GIYSI, SUYA_GIREN, ACILAN_HAVA, String(ikisiKalir), ITLI_KADRAJ, String(adiylaKadraj), YAGIS_BASLAR, YAGIS_ANILAN, String(YAGIS_ANILAN_EN), YAGIS_TUMCESI, JSON.stringify(BASLAYAN), String(baslayanHava), String(bedeninIzi), String(hayvanBedeni), JSON.stringify(KAHRAMAN_ISLERI), String(kahramaninIsi), KAYIKTA, KIYIDA_GECEN, ISKELELI, String(kayigaKoy), DIK_SEY, ACIKLIK, DURAN_BOSLUK, String(yatanYer), PARCA_ADI, BAGLI, String(verilenParca), SIG_YERDE, DERIN, DURUP_BAKAN, String(sigIs), String(bacakKadraji), KISITLI, String(kisitliSoz), DEV_CANLI, SARILI_AYAK, String(ayagiSarili), EL_ALETI.join(), String(aletiGorunmeyen), DURAN_ESYA, YERINDE_YON, YIPRANMIS, BUYUK_TUR, OYUNCAK, String(esyaninAdi), DEGISEN.join(), String(degisenHal), MESLEKLI_COCUK, String(isiKarisan), HAYVAN_OZNE, ONDER, SURULU, String(tekHayvanAdi), DURUS, String(esyaDurusu), BEDENLE, YUZ_CEKIMI, TEK_ELLIK, String(tekElden), ODA_YERI, ICERI_TR, String(bosunaIceri), ARAC_TR.join(), SURER_TR, KAPALI_ARAC, KABINDE, DIREKSIYONDA, String(aracAdi), UCAK_TR, UCAR_TR, String(kokpitSatiri), ARABA_DEGIL, String(surusSatiri), ICINDE_DIYOR, DISARIDAN, KAMERA_GORULEN, String(direksiyonda), YAN_ADI, YAN_SOZU, ROL_ADI, String(yanOzelAdi), String(finaliKoru), SICRAYAN, NEFES_BUHARI, NEFESI_GORUNEN, ATES_BASI, SOGUK_SOZ, String(buharsizNefes), TASIDIGI, String(elindekiNesne), JSON.stringify(AD_ZAMIRI), String(adiylaAnilan), HAVADA_BAS, HAVADA_SON, DORT_AYAK, INSAN_GIYSISI, DORT_AYAKLI, String(duzgunTarif), YASLI, String(yasliAdam), KUREKLI, KUREK_CEKEN, KARADA, String(kurekte), NESNEYE, String(nesneyeYonsuz), MALZEMELI, GORULEN, MADEN, AGAC, String(tekMalzeme), String(ipucuGecKalan), IZLENEN_SEKIL, HALI, EVCIL, String(izleneniCevir), String(ipucuBasi), IZ, SOYUT, EYLEMI, HALI_ADI, ESYA_ADI, String(soyutMu), HAYVAN_PARCASI, String(ipucuGorunmeyen), String(ipucuSatiri), IPUCU_ESYASI.join(), ORADA_YOK, String(olayinEsyasi), GORUNMEZ, SAKLI, String(govde), String(boynundanAlan), String(ustundeki), BOYUN_PARCASI, String(dinenHava), String(araya), DINDI, DINDI_EN, HAVA_EKI.join(), YAGIS_CUMLESI, YAGAN_VAR, JSON.stringify(FIRTINA_SAHNESI), sayiliCogul, COGUL_AD, dusmusHali, DUSTUGU_YER, String(yatanYer), DUZ_YER, tekMercek, esyaninAdi, BOY_SIFATI, devKaldiran, DEV_YUK, YUK_ALETI, EL_KADAR, sariliUcan, KUS_TR, KUSUN, ARADA, ...KANAT_SARAN, KUS_UCAR, KENDI_UCAR, IYILESIR, String(eldeYonsuz), EL_ISI_YONU, BASKA_OZNE, YER_DEGISTIREN, KISITLI, kimyasalli, ZEHIR, KATILAN, YENEN, KATAR, ONLEYEN, kirilanEsya, JSON.stringify(KIRAR.map(String)), ONARIR, BOZUK, PARCA, BASKASI, geriGelen, parcaPlani, RENK, MALZEME, KIRILMAZ, sorulupGorunmeyen, JSON.stringify(ISLER), MECAZ, ATAR, sonukLamba, SONUK, yananLamba, YAKAR, kamerasiz, KAMERALI, ipliksiz, DIKIS_IPLIGI, hayvanEsyasi, HAYVANIN, HAYVAN_ESYASI, hayvanKadraji, YERDEKI, YUKARIDA, ALCALDI, BEL_USTU, bacakKadraji, tarzKopyasiz, verilenParca, hayvaninAdi, yansiyanIsik, ISIK_VEREN, VURAN_ISIK, YAN_HAYVAN, ADSIZ_HAYVAN, PARCA_ADI, USTU, BAGLI, BEDENI, BASKASINA, yonsuzDuran, DURAN_YON, BACAK_ISI, BINEN, SUDA, guvertede, TEKNELI, TEKNE, GUVERTE, takiliCark, TAKILI, DONEN, yanindaOlan, karesizIsSahibi, IS_SAHIPLERI, IS_SIFATI, IS_ADININ_ARDI, gitmisSozsuz, GITMEYEN, YOK_ARASI, YOK_CUMLESI, UZAKTAKI, YAN_CANLILAR, CIFT_OLAY, YAN_INSAN, kisisiDusen].map(String);
