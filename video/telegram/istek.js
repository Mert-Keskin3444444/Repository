/**
 * Mert'in düz yazıyla anlattığı video: uzun, dağınık, noktasız yazısını senaristin uyacağı iş emrine çevirir (istekCoz), senaryo ve
 * görüntü istemlerine o emri yazar, yazılan hikâyeyi (emirDenetle) ve görüntüyü (emirEksigi) emre göre denetler.
 *
 * Neden: hikâye istemi her konuya kendi dönüşünü ve finalini kurduruyor. Rastgele konuda bu iyidir; Mert olayları ve sonu kendisi
 * anlattığında ise onun yazdığı değişiyordu. İş emri yalnız Mert'in yazdığı konuda çıkarılır, hazır senaryo havuzuna uygulanmaz.
 */
const satir = (x, n = 300) => (typeof x === "string" ? x.replace(/[*_`<>|]/g, "").replace(/\s+/g, " ").trim().slice(0, n) : "");
const satirlar = (d, adet, n) => (Array.isArray(d) ? d : []).map((x) => satir(typeof x === "string" ? x : x?.olay || x?.soz || x?.ne, n)).filter((x) => x.length > 2).slice(0, adet);
const bos = (x) => /^(?:yok|boş|belirtilmedi|belirtilmemiş|söylemedi|none|null|-)\.?$/i.test(x);
const dolu = (x, n) => ((y) => (bos(y) ? "" : y))(satir(x, n));

export const EN_COK_SAHNE = 6;
const OLAY_ENCOK = 10;
const YAPIMCI = "Sen kanal sahibinin telefondan yazdığını senarist için eksiksiz bir iş emrine çeviren yapımcısın. Hiçbir isteğini düşürmez, söylemediği hiçbir şeyi eklemezsin. SADECE geçerli JSON döndür.";

const cozIstegi = (metin, baglam) =>
  `Kanal sahibi bir video istiyor. Aceleyle, noktasız, yazım hatalı ve dağınık yazmış olabilir:\n"""\n${metin}\n"""\n\n` +
  (baglam && baglam !== metin ? `Bundan önce konuşulan (yalnız bu videoyla ilgiliyse kat; çelişen yerde yukarıdaki yazı geçerli): "${baglam.slice(-1500)}"\n\n` : "") +
  "Bunu iş emrine çevir. Kurallar:\n" +
  "- Kendini düzelttiyse (\"yok öyle değil\", \"dur\", \"olmasın\") yalnız en son söylediği geçerlidir; vazgeçtiği şey hiçbir alanda geçmez.\n" +
  "- Bota söylediği sözler, selam, geçen videodan yakınma ve süre, kalite, yön, altyazı, müzik, yayın saati, kuyruk, pod sözleri iş emrine girmez.\n" +
  "- Söylemediğini ekleme, tahmin etme, süsleme: o konuda bir şey demediyse alan boş kalır (\"\" ya da []).\n" +
  "- \"O\", \"ikisi\", \"sarılıyorlar\" gibi sözlerin kimi anlattığını yanındaki cümlelerden çöz, adını yaz (\"ikisi oturuyor, çocuk uzaktan bakıyor\" dediyse oturanlardan biri çocuk değildir).\n" +
  "- Düzgün, tam cümleli Türkçe yaz; özel adlar ve sayılar aynen kalır.\n" +
  "JSON alanları, bu sırayla:\n" +
  '"kisiler": hikâyedeki kişiler ya da hayvanlar, en önemlisi başta, en çok 3 (dizi): {"ad": kısa adı, birinin yakınıysa bağıyla ("saatçi Hasan Usta", "köpeğin asker sahibi"), "gorunus": söylediği yaş, saç, giysi, eşya; söylemediyse ""}\n' +
  '"yer": söylediği yer, mevsim, vakit ve hava, tek cümle; söylemediyse ""\n' +
  '"olaylar": anlattığı olaylar, anlattığı sırayla (dizi); her öğe ekranda görülen tek an, en çok 18 kelimelik tam cümle, kimin yaptığı yazılı. Sahne sahne yazdıysa her sahne bir öğedir. Bakmak, düşünmek gibi küçük işler ayrı öğe olmaz, yanındaki olaya katılır. İzleyicinin sonda anlayacağını söylediği bilgi olaylarda geçmez, yalnız görünen kısmı yazılır ("mektubu görünce elleri titrer"); bilginin kendisi son alanına girer. Yalnız bir fikir verdiyse, sırayla olay anlatmadıysa []\n' +
  '"bilgi": görüntüde olmayan ama hikâyeyi anlamlı kılan, onun yazdığı geçmiş, neden ya da ilişki, en çok 3 kısa cümle (dizi): "İki arkadaş küsüp yirmi yıl konuşmadı."\n' +
  '"son": hikâyenin nasıl bittiği ve izleyicinin sonda ne öğreneceği, söylediyse tek cümle; söylemediyse ""\n' +
  '"ayrinti": mutlaka görünmesini istediği somut eşya ya da özellik, en çok 6 (dizi): {"ne": Türkçesi ("kapağı ezik gümüş cep saati"), "en": İngilizcesi, 1-4 kelime, son kelimesi eşyanın adı ("dented silver pocket watch")}; kişilerin giysisi kisiler alanında kalır\n' +
  '"sozler": yalnız "aynen", "bu lafı koy", "şöyle desin" diye istediği ya da tırnak içinde yazdığı sözler, harfi harfine (dizi); olayı anlatırken geçen konuşma ("diyor ki ...") buraya değil olaylara girer\n' +
  '"istemez": olmasını istemediği şeyler (dizi)\n' +
  '"duygu": istediği duygu ve anlatım ("duygulu, masal gibi"); söylemediyse ""\n' +
  '"gorunum": istediği görüntü tarzı ve kamera, İngilizce, en çok 10 kelime ("black-and-white old film look, slow aerial shot"); söylemediyse ""\n' +
  '"baslik": başlık ya da kapak yazısı için ne istediği, cümleyle ("içinde deniz geçsin"); söylemediyse ""\n' +
  '"ozet": bütün bunların özü, 15-45 kelime: kim, nerede, ne istiyor, ne oluyor ve söylediyse nasıl bitiyor.';

// Süre, yön, kalite, altyazı ve müzik işin kendi ayarıdır; hikâyeye karışırsa görüntüye "4k" diye yazılıyordu.
const AYAR_SOZU = /altyaz[ıi]|müzik|kalite|çözünürlük|saniye|(?<![a-zA-ZÀ-ɏ])(?:yatay|dikey)(?![a-zA-ZÀ-ɏ])/iu;
const AYAR_INGILIZCE = /\b(?:horizontal|vertical|widescreen|subtitles?|captions?|music|(?:high|best) quality|short video|^shorts?$|[248]k|\d{3,4}p\d*|\d+ ?fps|16:9|9:16)\b/i;
// Olayı anlatırken geçen konuşma ("diyor ki saat çalışsın") seslendirmeye harfi harfine zorlanmasın.
const AYNEN = /aynen|harfi harfine|kelimesi kelimesine|(?<![a-zA-ZÀ-ɏ])(?:bu|şu) (?:laf|söz|cümle)|(?<![a-zA-ZÀ-ɏ])(?:desin|söylesin|bağırsın|fısıldasın)/iu;
const tirnaklilar = (metin) => [...metin.matchAll(/["“”«]([^"“”»]{3,})["”»]|(?<![a-zA-ZÀ-ɏ])['‘]([^'‘’]{3,})['’](?![a-zA-ZÀ-ɏ])/gu)].map((m) => (m[1] || m[2]).trim());
const istenenSoz = (metin) => {
  const tirnakli = tirnaklilar(metin).map(yalin);
  return (soz) => AYNEN.test(metin) || tirnakli.some((x) => x.includes(yalin(soz)));
};
/** Yapay zekânın yanıtını temizler; işe yaramıyorsa null. metin: Mert'in yazısı. */
export function emirDogrula(p, metin) {
  const ozet = dolu(p?.ozet, 500);
  if (ozet.split(" ").length < 4) return null;
  const kisiler = (Array.isArray(p.kisiler) ? p.kisiler : []).map((x) => ({ ad: dolu(x?.ad ?? x, 60), gorunus: dolu(x?.gorunus, 200) })).filter((x) => x.ad).slice(0, 3);
  // İngilizce adı olmayan ayrıntı yine istenir, yalnız görüntüde aranmaz.
  const ayrinti = (Array.isArray(p.ayrinti) ? p.ayrinti : []).map((x) => ({ ne: dolu(x?.ne ?? x, 100), en: /^[a-z][a-z' -]{2,60}$/i.test(satir(x?.en)) ? satir(x.en).toLowerCase() : "" })).filter((x) => x.ne).slice(0, 6);
  return {
    ozet, kisiler, ayrinti, yer: dolu(p.yer, 250), son: dolu(p.son, 250), duygu: dolu(p.duygu, 120), gorunum: dolu(p.gorunum, 120).replace(/\.$/, "").split(/,\s*/).filter((x) => !AYAR_INGILIZCE.test(x)).join(", "), baslik: dolu(p.baslik, 120),
    olaylar: satirlar(p.olaylar, OLAY_ENCOK, 220), bilgi: satirlar(p.bilgi, 3, 160), sozler: satirlar(p.sozler, 4, 160).filter(metin === undefined ? Boolean : istenenSoz(metin)), istemez: satirlar(p.istemez, 8, 100).filter((x) => !AYAR_SOZU.test(x)).slice(0, 6),
  };
}

/** sor: botun groqJson'u. Yapay zekâ susarsa null döner, senaryo yazının kendisiyle yazılır. */
export const istekCoz = (sor, metin, baglam, secenek) => sor(YAPIMCI, cozIstegi(metin, baglam), { maxTokens: 1500, temperature: 0.1, gecerli: (p) => emirDogrula(p, `${metin}\n${baglam || ""}`), ...secenek });

/** Hikâyeden sonraki turların okuduğu konu: yazının tamamı değil özü. */
export const emirKonusu = (e) => e.ozet + (e.sozler.length ? ` Şu sözler hiç değişmeden kalır: ${e.sozler.map((x) => `'${x}'`).join(", ")}.` : "");

const SOZ_NOTU = "Mert'in kendi sözleri (hikâyeyle ilgili her ayrıntıyı mutlaka uygula, çelişirse en son söylediği geçerli; süre, kalite, kuyruk ve pod sözleri hikâyeye girmez): ";
/** Metnin sığan son parçası, cümlenin ortasından başlamadan. */
const sonCumleler = (x, n) => x.slice(-n).replace(/^[^.!?\n]*[.!?\n]+\s*(?=\S)/, "");
/**
 * İş emri çıkarılamadığında ya da ona vakit yokken senaristin okuduğu konu. İkisi birden sığmıyorsa özet düşer, Mert'in yazdığı kalır:
 * uzun yazıda ayrıntıyı özet değil o taşır. O da sığmıyorsa baştan kesilir; üst üste düzeltmede en eski söz düşer.
 */
export function sozluKonu(konu, istek, sinir) {
  if (!istek || istek === konu) return konu.slice(0, sinir);
  if (konu.length + istek.length <= sinir) return `${konu}\n\n${SOZ_NOTU}${istek}`;
  return istek.length <= sinir ? SOZ_NOTU + istek : `${konu.slice(0, sinir)}\n\n${SOZ_NOTU}${sonCumleler(istek, Math.max(500, sinir - konu.length))}`;
}

/** Mert süre söylemediyse, anlattığı olaylar sığsın diye gereken sahne sayısı. */
export const sigacakSahne = (emir, sahne) => Math.min(EN_COK_SAHNE, Math.max(sahne, emir.olaylar.length));

/** Hangi sahne hangi olayı gösterir: [[1], [2, 3], ...]. Olay sahneden azsa boş kalan sahneleri senarist ara adımla doldurur. */
export function bolusum(emir, n) {
  const k = emir.olaylar.length;
  return Array.from({ length: n }, (_, i) => (k >= n ? emir.olaylar.map((_, j) => j + 1).slice(Math.floor((i * k) / n), Math.floor(((i + 1) * k) / n)) : []));
}

// ───────── Hikâye istemi ─────────
/** Konunun altına yazılan emir. */
export function emirMetni(e) {
  return [
    "KANAL SAHİBİNİN İŞ EMRİ. Hikâye onundur: aşağıdaki kurallarla çelişirse bu emir geçerlidir, içindeki hiçbir şey atlanmaz ve başkasıyla değiştirilmez.",
    e.kisiler.length ? `Kişiler: ${e.kisiler.map((k) => k.ad + (k.gorunus ? ` (${k.gorunus})` : "")).join("; ")}` : "",
    e.yer ? `Yer ve hava: ${e.yer}` : "",
    e.olaylar.length ? `Olaylar, bu sırayla:\n${e.olaylar.map((x, i) => `${i + 1}) ${x}`).join("\n")}` : "",
    e.bilgi?.length ? `Görüntüde olmaz, bir sahnenin sözü söyler: ${e.bilgi.join(" ")}` : "",
    e.son ? `Son: ${e.son}` : "",
    e.ayrinti.length ? `Görünecek ayrıntılar: ${e.ayrinti.map((x) => x.ne).join("; ")}` : "",
    e.sozler.length ? `Harfi harfine söylenecek: ${e.sozler.map((x) => `"${x}"`).join("; ")} (bir sahnenin seslendirmesi yalnız bu sözdür ya da onu tırnaksız, aynen içerir)` : "",
    e.duygu ? `Duygu ve anlatım: ${e.duygu} (anlatıcının sesi ve sözlerin dili buna uyar)` : "",
    e.baslik ? `Başlık ve kapak için isteği: ${e.baslik}` : "",
    e.istemez.length ? `İstemedikleri (hiçbir alanda geçmez): ${e.istemez.join("; ")}` : "",
  ].filter(Boolean).join("\n") + "\n";
}
/** Mert sonu anlattıysa üç final adayı ve dönüş listesi yerine geçer. */
export const EMIR_FINALI = '"final": iş emrindeki son, en çok 12 kelimelik cümle; değiştirilmez, başka son eklenmez, ';
export const EMIR_SONU =
  "Sonu kanal sahibi yazdı: yeni dönüş, gizli kimlik, \"meğer rüyaymış\" gibi başka bir sürpriz uydurma. Merak, onun sonunu son sahneye kadar saklamaktan doğar: ipucu, o sonun baştan göz önünde duran küçük bir izidir; dönüş, onun anlattığı olaylardan biridir. ";
/** Olayları anlatıp sonu yazmadıysa: "Aslında" ile başlayan adaylar kapıda duran babayı "fotoğrafmış" çıkarıyordu, "yazma" demek yetmedi. "Çünkü" anlatılanı çürütemez. */
export const EMIR_ACIK_FINAL =
  '"final_adaylari": iş emrindeki son olayın nedenini ya da öncesini açıklayan, birbirinden farklı üç gerçek (dizi), her biri "Çünkü" ile başlayan en çok 10 kelimelik cümle, "final": adayların en mantıklısı ve onun istediği duyguya en uyanı (komik istediyse güldüren, istemediyse dokunaklı bir neden); on yaşındaki çocuk tek okuyuşta anlar; tek karede görünen bir kişiye, hayvana veya eşyaya dayanır (ruh, hayalet, zaman, kader, rüya, lanet final olamaz); iş emrinde bir sır ya da gizem varsa onun somut cevabıdır, ';
export const EMIR_ACIK_SON =
  "Kanal sahibi sonu yazmadı ama anlattığı her kişi, olay ve söz gerçekten oldu: hiçbiri hayal, rüya, fotoğraf ya da başkası çıkmaz. Son sahnede onun anlattığı son olay ya da söz görünür; sürpriz, o anın neden bu kadar önemli olduğudur (\"Çünkü o yaşlı at, yangında onu sırtında taşıyan attı\"; örneği kopyalama). ";
/** Olayları Mert anlattıysa basamakların yerine geçer. */
export function emirBasamak(e, n) {
  const b = bolusum(e, n);
  return (
    `"basamaklar": tam ${n} öğelik dizi; her öğe, iş emrindeki hangi olayın o sahnede göründüğü, en çok 14 kelime. Olaylar emirdeki sırayla bölüşülür, hiçbiri atlanmaz` +
    (b[0].length
      ? `: ${b.map((x, i) => `${i + 1}. sahne: olay ${x.join(" ve ")}`).join("; ")}. İki olay bir sahneye düşüyorsa önemlisi görüntüde olur, ötekini aynı sahnenin sözü anlatır.\n`
      : `; olay sayısı sahneden az olduğu için araya, yalnız onun olaylarını birbirine bağlayan ya da zorlaştıran adım girer: yeni kişi, yeni yer ve yeni son girmez.\n`)
  );
}
export const EMIR_KISI_YER = "Kişiler ve yerler iş emrindekilerdir, başkası eklenmez; kıyafet değişmez, vakit ve hava yalnız iş emrinde değişiyorsa değişir";
/** Örnek hikâyedeki üç final adayı, sonu belli olan hikâyede modele kendi sonunu uydurtuyordu. */
export const adaysizOrnek = (ornek) => ornek.replace(/"final_adaylari":\[[^\]]*\],?/g, "");

// ───────── Görüntü istemi ─────────
export function emirGoruntu(e) {
  const adlar = e.ayrinti.filter((x) => x.en);
  return [
    "Kanal sahibinin istedikleri, bütün alanlarda aynen uyulur:",
    e.kisiler.length ? `- Kişiler: ${e.kisiler.map((k) => k.ad + (k.gorunus ? ` (${k.gorunus})` : "")).join("; ")}.${e.kisiler.length > 2 ? " Üçüncü kişi ucuncu alanında tarif edilir; iş emri onu ikinciyle aynı sahnede istiyorsa o sahnenin prompt'unda ikisi de kısa adıyla anılır." : ""}` : "",
    e.yer ? `- Yer ve hava: ${e.yer}` : "",
    adlar.length ? `- Şu ayrıntılar görünür ve karakter, nesne, dunya ya da prompt alanlarında tam bu İngilizce adlarla yazılır: ${adlar.map((x) => `"${x.en}" (${x.ne})`).join(", ")}.` : "",
    e.gorunum ? `- Görünüm ve kamera: ${e.gorunum}; ışık, renk ve kamera cümleleri buna uyar.` : "",
    e.istemez.length ? `- Hiçbir alanda geçmez: ${e.istemez.join("; ")}.` : "",
  ].filter((x, i, d) => x && d.length > 1).join("\n") + "\n";
}

const kok = (x) => x.toLowerCase().replace(/(?<!s)s$/, "").replace(/e$/, "").replace(/v$/, "f").replace(/y$/, "i").slice(0, 6); // watches, watch; wolves, wolf; puppies, puppy
/** İstenen ayrıntılardan çizilecek metinlerin hiçbirinde adı geçmeyenler. Sıfatı farklı yazılmış sayılmaz, eşyanın kendisi aranır. */
export const emirEksigi = (emir, metin) => {
  const sozcukler = new Set((String(metin).toLowerCase().match(/[a-z]+/g) || []).map(kok));
  return (emir?.ayrinti || []).filter((x) => x.en && !sozcukler.has(kok(x.en.split(/[ -]/).at(-1))));
};
export const eksikKusuru = (eksik) =>
  eksik.length ? `istediğin ayrıntı görüntüde yok: ${eksik.map((x) => x.ne).join(", ")} (en uygun sahnenin prompt'unda ${eksik.map((x) => `"the ${x.en}"`).join(", ")} diye, işe karışarak görünsün)` : "";

const yalin = (x) => String(x).toLocaleLowerCase("tr").replace(/[^\p{L}\p{N}]+/gu, " ").trim();
/** Harfi harfine istenip hiçbir seslendirmede geçmeyen sözler. */
export const eksikSozler = (emir, seslendirmeler) => {
  const hepsi = yalin(seslendirmeler.join(" "));
  return (emir?.sozler || []).filter((x) => !hepsi.includes(yalin(x)));
};
/** Bu seslendirmede geçen, Mert'in aynen istediği sözler. */
export const istenenSozler = (emir, soz) => (emir?.sozler || []).filter((x) => yalin(soz || "").includes(yalin(x)));
/** Son düzeltme turları cümleyi uzatabilir ama onun sözünü bozamaz: bozduysa eski cümle kalır. */
export const sozuKoru = (emir, eski, yeni) => (istenenSozler(emir, eski).every((x) => yalin(yeni || "").includes(yalin(x))) ? yeni : eski);

// ───────── Hikâye denetimi ─────────
const maddeler = (e) => [
  ...e.olaylar.map((x) => `Olay: ${x}`),
  ...(e.bilgi || []).map((x) => `Sözlerde geçecek bilgi: ${x}`),
  ...(e.son ? [`Son: ${e.son}`] : []),
  ...e.kisiler.map((x) => `Kişi: ${x.ad}`),
  ...e.ayrinti.map((x) => `Ayrıntı: ${x.ne}`),
  ...e.istemez.map((x) => `İSTEMİYOR: ${x}`),
];
/**
 * Yazılan hikâyeyi emirle madde madde karşılaştırır. Yazan model kendi atladığını görmez: başka model okur. Harfi harfine söz
 * koddan aranır. Dönen: [{ madde, sahne, cozum }]; okunamazsa null.
 */
export async function emirDenetle(sor, emir, hikaye, secenek) {
  const m = maddeler(emir);
  const n = hikaye.sahneler.length;
  const soz = eksikSozler(emir, hikaye.sahneler.map((x) => x.seslendirme)).map((x) => ({ madde: `Harfi harfine söylenecek: "${x}"`, sahne: 0, cozum: "bir sahnenin sözü aynen bu olsun" }));
  if (!m.length) return soz;
  const okunan = await sor(
    "Sen kanal sahibinin isteğinin yazılıp yazılmadığını denetleyen titiz bir yapımcısın. SADECE geçerli JSON döndür.",
    `Kanal sahibinin istedikleri:\n${m.map((x, i) => `${i + 1}. ${x}`).join("\n")}\n\nYazılan video:\n${hikaye.sahneler.map((x, i) => `${i + 1}. sahne. Görüntü: ${x.olay}\n   Söz: ${x.seslendirme}`).join("\n")}\n\n` +
      "Her maddeyi tek tek ara. Görüntüde ya da sözde aynı anlamla geçiyorsa \"var\"; başka sözcüklerle anlatılması, ayrıntının kısaltılması ve iki olayın bir sahnede birleşmesi kusur değildir. Hiç geçmiyorsa \"yok\". Tersine çevrilmiş, sonradan hayal ya da yalan çıkmış, başka kişiye ya da başka sona dönmüşse \"değişmiş\". İstemediği şey videoda geçiyorsa \"değişmiş\", geçmiyorsa \"var\".\n" +
      `JSON: {"maddeler": tam ${m.length} öğelik dizi: {"no": madde numarası, "durum": "var", "yok" ya da "değişmiş", "sahne": en uygun sahnenin numarası (1-${n}), "cozum": "var" değilse o sahnenin görüntüsünde ya da sözünde ne değişmeli, en çok 15 kelime; "var" ise ""}}`,
    { maxTokens: 1200, temperature: 0.1, gecerli: (p) => (Array.isArray(p?.maddeler) && p.maddeler.length >= Math.ceil(m.length / 2) ? p.maddeler : null), ...secenek }
  );
  if (!okunan) return null;
  return [
    ...okunan.flatMap((x) => {
      const madde = m[Number(x?.no) - 1];
      const durum = satir(x?.durum).toLocaleLowerCase("tr");
      return madde && /^(?:yok|değiş|degis)/.test(durum) ? [{ madde, sahne: Math.min(n, Math.max(0, Number(x.sahne) || 0)), cozum: satir(x.cozum, 200) }] : [];
    }),
    ...soz,
  ];
}

/** Emre uymayan yerleri düzelttirir; yalnız değişen sahneler döner. gecerli(sahneler) → kabul edilecek hikâye ya da null. */
export function emreUydur(sor, emir, hikaye, sorunlar, kurallar, secenek) {
  const n = hikaye.sahneler.length;
  return sor(
    "Sen kısa film senaristisin. Kanal sahibinin isteğine uymayan yerleri düzeltir, gerisine dokunmazsın. Türkçen anadili gibi doğal ve kısadır. SADECE geçerli JSON döndür.",
    `${emirMetni(emir)}\nYazılan video:\n${hikaye.sahneler.map((x, i) => `${i + 1}. sahne\n   olay: ${x.olay}\n   seslendirme: ${x.seslendirme}`).join("\n")}\n\n` +
      `İsteğe uymayan yerler:\n${sorunlar.map((x) => `- ${x.madde}${x.sahne ? ` (${x.sahne}. sahne)` : ""}${x.cozum ? `: ${x.cozum}` : ""}`).join("\n")}\n\n` +
      `Hepsini gider. Yer açmak için iki yakın olayı bir sahnede birleştirebilirsin; sahne sayısı ${n} kalır, olayların sırası emirdeki gibidir. ${kurallar}\n` +
      'JSON: {"sahneler": [yalnız değiştirdiğin sahneler: {"no": numarası, "olay": 12-22 kelimelik tek Türkçe cümle, "seslendirme": tek Türkçe cümle}]}',
    { maxTokens: 1500, temperature: 0.4, ...secenek }
  );
}

// ───────── Tek sahne değişikliği ─────────
// Kuyruktaki işte sahneler birleştirilmiş hâlde durur: "kahraman. dünya ya da yer. (Second character: ...) (Third character: ...) (Key object: ...) eylem. stil."
const ETIKET = /^(Second character|Third character|Key object): the ([^,]+), (.+?)\. /;
/**
 * İşin birleşik sahne metinlerini parçalarına ayırır: { gorsel, ikinci, ucuncu, nesne, sahneler: [{ yer, prompt, ara }] }. Bir sahnesi bile aynı
 * parçalardan harfi harfine geri kurulamıyorsa null: yarım anlaşılan metni yeniden yazmak öteki sahnelere uymayan bir kare çizdirir.
 */
export function sahneleriAyir({ karakter, dunya, sahne_promptlari, ara_cekimler, konusanlar }) {
  if (!karakter || !dunya || !sahne_promptlari?.length) return null;
  const kisiler = []; // üç kişili hikâyede her sahne yanındaki kişilerin kendi künyesini taşır
  let nesne = null;
  const ayir = (metin, son, sira) => {
    let kalan = String(metin);
    if (!kalan.startsWith(`${karakter}. `) || !kalan.endsWith(son)) return null;
    kalan = kalan.slice(karakter.length + 2, -son.length);
    const yer = kalan.startsWith(`${dunya}. `) ? "" : kalan.match(/^(?:Inside|Elsewhere)\b[^.]*(?=\. )/)?.[0];
    if (yer === undefined) return null;
    kalan = kalan.slice((yer || dunya).length + 2);
    for (let m = kalan.match(ETIKET); m; m = kalan.match(ETIKET)) {
      // Aynı kişi bir sahnede ikinci, ötekinde üçüncü yazılabilir: künyesi hep "Second" diye tutulur, sahneye girerken sırasını alır.
      const kunye = { ad: m[2], tarif: m[3], cumle: m[0].slice(0, -2).replace(/^Third/, "Second") };
      if (m[1] === "Key object") nesne ||= kunye;
      else if (konusanlar?.[sira]?.kim === "ikinci" && m[1] === "Second character") kisiler.unshift(kunye); // konuşan hep ikinci kişidir
      else kisiler.push(kunye);
      kalan = kalan.slice(m[0].length);
    }
    return kalan ? { yer, prompt: kalan } : null;
  };
  // Çizim tarzı bütün sahnelerin sonunda aynı duran tek cümledir.
  const gorsel = String(sahne_promptlari[0]).match(/(?<=\. )(?:(?!\. ).)+$/)?.[0];
  if (!gorsel) return null;
  const sahneler = sahne_promptlari.map((x, i) => ayir(x, ` ${gorsel}`, i));
  if (!sahneler.every(Boolean)) return null;
  for (const a of ara_cekimler || []) if (sahneler[a.sahne - 1]) sahneler[a.sahne - 1].ara = ayir(a.prompt, ` ${gorsel}`)?.prompt || "";
  const [ikinci = null] = kisiler;
  return { gorsel: gorsel.replace(/\.$/, ""), ikinci, ucuncu: kisiler.find((k) => k.cumle !== ikinci.cumle) || null, nesne, sahneler };
}

const SOZ_ISTEGI = /(?<![a-zA-ZÀ-ɏ])(?:söz|cümle|laf|replik|seslendir|anlat|konuş|desin|söyle|diyor|diye)/iu;
/** Tek sahne isteğinde tırnak içinde verilen söz; tek sözcük ya da görüntüdeki bir şeyin adıysa "". */
export const istenenTekSoz = (istek) =>
  SOZ_ISTEGI.test(istek) ? tirnaklilar(istek).filter((x) => /\S\s+\S/.test(x)).join(" ") : "";

/** Tek sahneyi değiştiren istem. b: { konu, karakter, dunya, ikinci, ucuncu, nesne, gorsel, sahneler, sozler, sira, istek, boy, sozBoyu, kadraj, konusan, sozSabit, soz, onceki, sorunlar } */
export function sahneIstegi(b) {
  const no = b.sira + 1, s = b.sahneler[b.sira];
  const yeni = b.ikinci ? "ucuncu" : "ikinci"; // isteğin getirdiği yeni kişinin alanı
  const olan = { yer: s.yer, prompt: s.prompt, ...(s.ara ? { ara: s.ara } : {}), seslendirme: b.sozler[b.sira] };
  return (
    `Videonun konusu: "${satir(b.konu, 700)}"\nKahraman (sabit, her sahneye kendiliğinden eklenir): ${b.karakter}\nAna mekân (yer alanı boş olan sahneye kendiliğinden eklenir): ${b.dunya}\n` +
    (b.ikinci ? `İkinci kişi (sabit): the ${b.ikinci.ad}, ${b.ikinci.tarif}\n` : "") + (b.ucuncu ? `Üçüncü kişi (sabit): the ${b.ucuncu.ad}, ${b.ucuncu.tarif}\n` : "") + (b.nesne ? `Ana eşya (sabit): the ${b.nesne.ad}, ${b.nesne.tarif}\n` : "") + `Çizim tarzı (sabit): ${b.gorsel}\n\n` +
    `Sahneler:\n${b.sahneler.map((x, i) => `${i + 1}. Söz: ${b.sozler[i] || ""}\n   Görüntü: ${x.yer ? `${x.yer}. ` : ""}${x.prompt.split(/(?<=[.!?])\s/)[0]}`).join("\n")}\n\n` +
    `Yalnız ${no}. sahne değişecek, öteki sahneler olduğu gibi kalacak. ${no}. sahnenin şimdiki hâli:\n${JSON.stringify(olan)}\n\n` +
    `Kanal sahibinin ${no}. sahne için istediği (aceleyle ve yazım hatalı yazmış olabilir):\n"""\n${b.istek}\n"""\n\n` +
    "Kurallar:\n" +
    "- İstediğinin hepsi olsun ve ekranda açıkça görünsün. Olmasın dediği şey hiçbir alanda, olumsuz cümlede bile geçmez; yerine ne görüneceği yazılır.\n" +
    "- İsteğin dokunmadığı cümleler kelimesi kelimesine kalır, istemediği hiçbir şey eklenmez.\n" +
    '- goruntu_degisir: istek sahnede görünen bir şeyi değiştiriyorsa true; yalnız ne söyleneceğiyle ilgiliyse false, o zaman prompt "" yazılır. soz_degisir: istek söylenecek sözle ilgiliyse ya da şimdiki söz yeni görüntüyle çelişiyorsa true; yoksa false, o zaman seslendirme "" yazılır.\n' +
    `- Sahne öncekinin bıraktığı yerden başlar${b.sira < b.sahneler.length - 1 ? ", sonraki sahne ondan sonra da anlamlı kalır" : ""}; kahramanın görünüşü ve giysisi değişmez.\n` +
    `- prompt: İngilizce, ${b.boy}, 7 kısa cümle; şimdiki cümle sırası korunur: ilk cümle kahramanın bütün bedeniyle 5 saniye süren tek görünür işi, sonra yüzü, çevrenin tepkisi, doku, mekân, ışık, en son tek ölçekli ve tek hareketli kamera. ` +
    "İstenen değişiklik ilk üç cümlede geçer, ışık ve çevre cümleleri ona uyar (yağmur yağıyorsa yerler ıslak, damlalar yatık). Kahraman yeniden tarif edilmez; okunacak yazı, rakam ve şimşek yazılmaz.\n" +
    '- yer_degisir: istek bu sahnenin yerini, havasını, mevsimini ya da vaktini değiştiriyorsa true, yoksa false. false ise yer "" yazılır, sahne şimdiki yerinde kalır. ' +
    'true ise yer, 25-45 kelimelik, noktasız, İngilizce TEK cümledir; açık yer "Elsewhere, ", bir yapının içi "Inside " ile başlar. Olay yine aynı yerdeyse oranın eşyası, malzemesi ve renkleri aynen anılır, yalnız gök, hava, ışık ve zemin yeni hâliyle yazılır; vakit de cümlede geçer.\n' +
    (s.ara ? '- ara: sahnenin ortasına kesilen yakın plan. Yeni görüntüye uyuyorsa aynen kalır; uymuyorsa aynı kalıpla yeniden yazılır: bir hareket cümlesi, sonra "Macro insert shot of the [ayrıntı], eye-level, shallow depth of field, gentle push-in."\n' : "") +
    (b.sozSabit
      ? "- seslendirme bu sahnede değişmez: soz_degisir false.\n"
      : `- seslendirme: ${b.konusan ? "sahnede konuşan kişinin ağzından " : ""}${b.sozBoyu} uzunluğunda, tek, doğal ve tam Türkçe cümle. Öteki sözlerin söylediğini yinelemez, sonunu önceden söylemez.\n`) +
    (b.soz ? `- Kanal sahibinin verdiği söz harfi harfine seslendirme olur: "${b.soz}"\n` : "") +
    (b.konusan ? '- Bu sahnede kişi sözünü ekranda söyler: ilk cümlenin öznesi o kalır, "speaks" silinmez, eli ve eşyası ağzına yaklaşmaz.\n' : "") +
    (b.ucuncu ? "- İkinci ve üçüncü kişi adlarıyla anılır; istek ikisini birden istemiyorsa sahnede kahramanın yanında yalnız biri görünür.\n" : `- ${yeni}: yalnız istek sahneye yeni bir kişi ya da hayvan getiriyorsa yazılır: {"ad": prompt'ta aynen geçen kısa ad ("the grey cat"), "tarif": 12-22 İngilizce kelimeyle görünüşü}; yoksa null.\n`) +
    (b.sorunlar?.length ? `\nÖnceki denemen:\n${JSON.stringify(b.onceki)}\nBu denemede giderilecek kusurlar:\n${b.sorunlar.join("\n")}\n` : "") +
    `\nÖnce isteği anla, sonra yaz. JSON: {"anladigim": ne isteniyor, en çok 15 Türkçe kelime, "goruntu_degisir": true ya da false, "yer_degisir": true ya da false, "soz_degisir": true ya da false, "yer": "...", "prompt": "..."${s.ara ? ', "ara": "..."' : ""}, "seslendirme": "..."${b.ucuncu ? "" : `, "${yeni}": null`}}`
  );
}
