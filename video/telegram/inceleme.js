/**
 * Biten videonun incelemesi (/inceleme): kusurları bulur, tekrarlayanı derse çevirir, sonraki senaryo o derse göre yazılır.
 *
 * Kusur iki yerden gelir: poddaki kare denetçisinin ve üretimin notları (kesin sayılır) ile videodan alınan kareleri okuyan görsel model
 * (ikinci göz: el ve yüzü küçük karede sık yanlış gördüğü için onlarda yalnız "olabilir" yazılır, ders çıkmaz). Kareler saklanmaz.
 * Ders, aynı kusur iki videoda ya da bir videonun iki sahnesinde görülünce goruntuIstegi'ne bir cümle olarak girer; o dersle yazılan
 * videolarda kusur sürerse öteki çare denenir, o da tutmazsa ders bırakılır, kusur kesilirse cümle kalkar.
 * Her videoya görülen kusurlardan bir kalite notu çıkar (kaliteNotu): izlenme tahmini değildir, videoları birbiriyle kıyaslamak içindir.
 * Mert'in kendi söylediği kusur (kusur_soyle.js) kesindir: tekrarı beklenmez, ders hemen başlar ve öteki derslerden önce uygulanır.
 * Botun üretim sürerken kendi kapattığı kusur (kendi_kapat.js) videoda yoktur, nottan götürmez; ama tarif onu yine doğurduğu için derse sayılır.
 * Kayıt "inceleme": { videolar: [{ is, v, b, ts, n, k: {kusur: [sahne]}, o: {olabilir}, d: [ders kodu], t: [teknik], m: Mert'in söylediği,
 * p: botun kapattığı, z: tarifi karışık olduğu için denetçinin takıldığı doğru kare }], dersler, tutan, cf, ogren, haber }.
 */
import { ANA, ciz, dugme, e, kisa } from "./panel.js";
import { cfSor, groqSor } from "./model.js";

const SAKLANAN = 30;
const BAKILAN = 6; // dersler son bu kadar videoya bakar
const EN_COK_DERS = 3;
const DENEME = 3; // bir çare bu kadar videoda denenince karar verilir
const TEMIZ = 5; // dersli bu kadar video temizse cümle kalkar
const CF_GUNLUK = 6; // Workers AI'ın günlük ücretsiz hakkı ortaktır: inceleme başına ~230 birim

/**
 * çare: goruntuIstegi'ne giren cümleler, sırayla denenir. Çaresi olmayan kusur yalnız yazılır. Hepsi olumlu yazılır: çizen model adı geçen
 * her şeyi çizer, "aynasız" diyen tarife ayna koyar. El, kol, parmak sözü hayvan kahramanın kanadını kola çevirir; çekmek, itmek, kaldırmak,
 * kucaklamak da öyle: bu işler yalnız insan kahramana yazılır. Hikâyenin yerini, vaktini, kişisini ve olayını değiştiren çare yazılmaz.
 */
export const KUSURLAR = {
  fazla_kisi: {
    ad: "fazladan kişi ya da ikinci bir kahraman var",
    en: "an extra person, a crowd, or a duplicate of the main character that the narration does not mention",
    care: ["Kadraj yalnız kahramanı ve varsa ikinci kişiyi alsın; sahnenin tarifinde yalnız onların adı geçsin.", "Kahramanın arkasını o yerin sade bir yüzeyi doldursun: duvar, kaya, sis ya da gökyüzü."],
  },
  gorunum: {
    ad: "kahramanın yüzü ya da giysisi değişiyor",
    en: "the main character's face, age, hair, clothes or species visibly changes between scenes",
    care: ["Kahramanın giysisi ya da tüyü tek renk olsun, tek belirgin ayrıntı taşısın, yalnız tarifinde yazılsın.", "Kahraman her sahnede aynı uzaklıktan ve yandan görünsün; yakın yüz çekimi tek sahnede olsun."],
  },
  esya: {
    ad: "ana eşya değişiyor ya da çoğalıyor",
    en: "the key object changes shape, colour or size between scenes or from the first to the last frame of one scene, or appears twice",
    care: ["Ana nesne iri, tek parça ve tek renk olsun; adı yalnız işe yaradığı sahnede geçsin.", "Ana nesne bütün sahnelerde aynı yerde dursun, kahraman onun yanına gelsin."],
  },
  soz_uyusmuyor: {
    ad: "görüntü anlatılanı göstermiyor",
    en: "the scene does not show the person, object or event its narration names, or shows it the wrong way round: what should lie underneath is on top",
    care: ["Sahnenin sözünde adı geçen kişi ya da şey, 1. cümlede kısa adıyla görünsün.", "Sözdeki olay o anda oluyormuş gibi gösterilsin; geçmiş, sonuç ve duygu tek görünen harekete çevrilsin."],
  },
  donuk: {
    ad: "görüntü neredeyse hiç kıpırdamıyor",
    en: "first, middle and last frame of the scene are almost identical, nothing happens",
    care: ["Kahraman sahnedeki işi yer değiştirerek yapsın: yürüsün, koşsun, yüzsün ya da uçsun.", "Kahraman kadrajı boydan boya geçsin, çevrede su, toz ya da kumaş kendiliğinden aksın."],
  },
  eylem: {
    ad: "sahnedeki iş tarif edildiği gibi yapılmıyor",
    en: "the action the narration names never reaches its target or result: the tool does not touch the thing it should hit",
    care: ["Her sahnede tek hareket olsun: insan yürüsün, çeksin ya da itsin; hayvan koşsun, atlasın, uçsun.", "İş, kahramanın sürdürdüğü anda ve bütün bedeniyle gösterilsin; başlangıcını ve sonucunu söz anlatsın."],
  },
  ayni_kadraj: {
    ad: "ardışık sahneler birbirinin aynısı gibi",
    en: "two neighbouring scenes look like the same shot: same framing, same pose, same background",
    care: ["Ardışık iki sahne mekânın ayrı köşesinde geçsin; biri geniş, öbürü bel üstü çekim olsun.", "Kamera her sahnede başka bir uzaklıktan ve başka bir yandan baksın."],
  },
  yazi: {
    ad: "karede bozuk yazı var",
    en: "garbled letters on signs, pages or screens inside the scene (ignore the captions and the small channel name at the top right)",
    care: ["Kitap, ekran, harita gibi yazılı eşya kapalı dursun; duvarlar düz taş, ahşap ya da sıva.", "Kahramanın çevresini o yerin düz taşı, ahşabı, suyu, bitkisi ya da gökyüzü doldursun."],
  },
  karanlik: {
    ad: "sahne çok karanlık, olay seçilmiyor",
    en: "so dark that the main character or the action cannot be made out",
    care: ["Kahramana parlak bir ışık vursun: gündüzse güneş, geceyse yanındaki iri lamba, ateş ya da dolunay.", "Kahramanın giysisi açık renk olsun ve arka plandan ayrılsın."],
  },
  donen: {
    ad: "sırtı dönük kahraman kameraya dönüyor",
    care: ["İlk sahne üç çeyrek önden açılsın; kahraman bütün sahnelerde yandan ya da önden görünsün.", "Kahraman her sahnede başından sonuna aynı yöne ilerlesin, ilk sahne üç çeyrek önden açılsın."],
  },
  bakis: {
    ad: "kişi işini bırakıp kameraya bakıyor",
    en: "a character stops what they are doing and stares into the camera although the narration does not ask for it",
    care: ["Kahraman sahne boyunca yaptığı işe ya da gittiği yere baksın.", "Kahraman üç çeyrek önden görünsün, yüzü olayın olduğu yöne dönük kalsın."],
  },
  kadraj: {
    ad: "kahramanın başı kadrajdan çıkıyor",
    en: "the main character's head is in the first frame but the last frame shows only the torso, legs or feet",
    care: ["Olay kahramanın baş ve göğüs hizasında geçsin; başı sahnenin başından sonuna görünsün.", "Yakın çekim yerine bel üstü çekim olsun; kahramanın baktığı şey yüzüyle aynı yükseklikte dursun."],
  },
  el: {
    ad: "el, kol ya da bacak bozuk",
    en: "a clearly deformed, extra or missing hand, arm or leg; count the hands in every frame: one person alone never shows three hands, and no arm of theirs reaches in from the opposite edge",
    care: ["İş bütün bedenle ve adımla görünsün; yakın çekim yüzde ya da eşyada olsun.", "İnsan yürüsün ya da iri bir eşyayı kucaklasın; hayvan koşsun, uçsun ya da yüzsün."],
  },
  // Denetçinin "ters" kusuru: kişi değişmiyor, yanındakinin giysisi ya da saçı onda. 1 Ocak'ta (cy4ya4ut) rapor bunu "yüzü ya da giysisi değişiyor" diye yazdı
  karisan: { ad: "iki kişinin giysisi ya da saçı birbirine karışmış" },
  // Bütün karenin ana görsele benzerliği: duruş ya da öne geçen bir hayvan da düşürür (1 Ocak, dazzpn08: çocuk ve giysisi aynıydı). Yüz değişti denmez
  uzak: { ad: "sahne ana görsele az benziyor" },
  yuz: { ad: "yüz bozuk", en: "a clearly distorted face" },
  ten: { ad: "ten oyuncak gibi duruyor" },
  renk: { ad: "renkler patlıyor" },
  atlama: { ad: "sahnenin ortasında görüntü atlıyor" },
  yiten: {
    ad: "bütün görünmesi gereken şey kadrajdan çıkıyor",
    en: "the object or animal the scene is about is in the first frame but has left the picture in the last frame",
  },
  alet: {
    ad: "karede film çekim aleti görünüyor",
    en: "filming equipment such as a camera tripod, a light stand or a boom microphone is visible although the narration is not about filming",
  },
};
// Kusurun nottan götürdüğü: hikâyeyi bozan ve gözü tırmalayan çok, yalnız süsü bozan az.
const AGIRLIK = { yuz: 16, atlama: 14, gorunum: 13, ten: 12, el: 12, renk: 12, soz_uyusmuyor: 12, fazla_kisi: 10, karanlik: 9, donuk: 9, karisan: 8, uzak: 4, esya: 8, eylem: 7, kadraj: 10, alet: 9, yiten: 9, bakis: 7, ayni_kadraj: 6, yazi: 5, donen: 4 };
const IKINCI_GOZ = new Set(["el", "yuz"]); // görsel modelin bunlardaki sözü kesin sayılmaz

// Poddaki denetçinin adları (video/otonom_denetci.py) ve üretim notlarının sözleri (otonom_uretim.py, otonom_klip_denetimi.py)
export const DENETCI = {
  kisi: "fazla_kisi", kimse: "fazla_kisi", ikiz: "fazla_kisi", el: "el", kol: "el", ayak: "el", uzuv: "el", pati: "el", eylem: "eylem", renk: "renk",
  nesne: "esya", sonuk: "esya", yirtik: "esya", acik: "esya", islak: "gorunum", tek: "esya", iki: "esya", cift: "esya", sizma: "esya", benzerlik: "uzak", gorunum: "gorunum", yas: "gorunum", orta: "gorunum",
  cins: "gorunum", cocuk: "gorunum", cikan: "gorunum", ters: "karisan", yuz: "gorunum", goz: "gorunum", tur: "gorunum", bas: "gorunum",
  bacak: "gorunum", bassiz: "gorunum", ten: "ten", itis: "eylem",
};
const NOTLAR = [[/kameraya dön/, "donen"], [/başı kadrajdan çık/, "kadraj"], [/başka bir şeye dönüş/, "esya"], [/bırakıp kameraya bak/, "bakis"], [/çekim aleti giriyor/, "alet"], [/gereken şey kadrajdan çık/, "yiten"], [/hiç kıpırdamıyor/, "donuk"], [/renkler patlıyor/, "renk"], [/başka görüntüye atlıyor/, "atlama"],
  [/uydurma yazı.* silinemedi/, "yazi"]]; // otonom_yazi.py: silme tutmadı; not sahnesini söylemez

const oku = async (o) => ({ videolar: [], dersler: {}, tutan: {}, ...(await o.a.kvGet(o.env, "inceleme", null, "json")) });
const yaz = (o, k) => o.env.CHAT_MEMORY.put("inceleme", JSON.stringify(k));
const ekle = (x, kod, no) => { x[kod] = [...new Set([...(x[kod] || []), no])].filter(Boolean).sort((a, b) => a - b); };

/** Üretim notlarından kesin kusurlar, onların dışında kalan teknik uyarılar, botun kapattıkları ve tarifi karışık çıkan sahneler. */
export function nottanKusur(notlar) {
  const k = {}, teknik = [], kapanan = {}, karisik = {};
  const DENETIM = [[/denetçinin geçiremediği: (.+)/, k], [/^bot kapattı: (.+)/, kapanan], [/^kare doğruymuş, bot tarifi sadeleştirdi: (.+)/, karisik]]; // otonom_uretim.py, otonom_sadelestir.py
  for (const n of (Array.isArray(notlar) ? notlar : []).map(String)) {
    const [liste, yer] = DENETIM.map(([d, x]) => [n.match(d)?.[1], x]).find(([x]) => x) || [];
    if (liste) {
      for (const p of liste.split(",")) {
        const [, no, ad] = p.match(/(?:(\d+)\. sahne|ana görsel) (\p{L}+)/u) || [];
        if (DENETCI[ad]) ekle(yer, DENETCI[ad], Number(no) || 0);
      }
      continue;
    }
    if (/düzeldi$/.test(n)) continue; // üretim sırasında düzeltilmiş
    const suren = n.split("kalan kusur: ").at(-1); // ikinci çizimde giden kusur sayılmaz
    const bulunan = NOTLAR.filter(([d]) => d.test(suren));
    const nolar = (n.match(/parça ([\d, ]+)/)?.[1] || "").split(",").map(Number).filter(Boolean);
    for (const [, kod] of bulunan) for (const no of nolar.length ? nolar : [0]) ekle(k, kod, no);
    // Ayraçtan sonrası ölçüm ve hata dökümüdür, Mert'e yazılmaz; bütünü üretim notlarında durur.
    if (!bulunan.length && /UYARI|DİKKAT|^klonladığın ses kullanılamadı/.test(n)) teknik.push(n.replace(/^(?:UYARI|DİKKAT): /, "").replace(/ \([^)]*\), /, ", ").split(/ \(|: /)[0].slice(0, 160));
  }
  return { k, teknik, kapanan, karisik };
}

// ───────── Görsel model ─────────
const GORUR = Object.entries(KUSURLAR).filter(([, x]) => x.en);
function gorselIstek(v) {
  const sira = v.sahneler.map((x, i) => `- Scene ${x.no}: image ${Math.floor(i / 2) + 1}, ${i % 2 ? "bottom" : "top"} row. Turkish narration: "${x.soz}"`).join("\n");
  return (
    "These contact sheets come from one short AI-generated film. Every row is one scene: its first, middle and last frame, left to right. The middle frame may be a deliberate close-up of an object. " +
    `The big captions and the channel name at the top right are added on purpose.\n${sira}\n\n` +
    `Find defects a viewer would notice. Codes:\n${GORUR.map(([kod, x]) => `- ${kod}: ${x.en}`).join("\n")}\n\n` +
    "Report a defect only when you can point at it in the frames; when unsure, leave it out. Most scenes have none. " +
    'Answer with JSON only: {"kusurlar":[{"sahne":<scene number>,"kod":"<code>","neden":"<at most 8 Turkish words>"}]}'
  );
}
function yanitiCoz(metin, sahneler) {
  const ham = JSON.parse(String(metin).match(/\{[\s\S]*\}/)?.[0] || "null");
  if (!Array.isArray(ham?.kusurlar)) return null;
  const nolar = new Set(sahneler.map((x) => x.no));
  return ham.kusurlar
    .filter((x) => KUSURLAR[x?.kod]?.en && nolar.has(Number(x.sahne)))
    .slice(0, 12)
    .map((x) => ({ no: Number(x.sahne), kod: x.kod, neden: String(x.neden || "").replace(/\s+/g, " ").slice(0, 80) }));
}
/** Kareleri okuyup kusur listesi döner; hiçbir model okuyamazsa null. */
async function karelereBak({ env }, v, kayit) {
  const content = [{ type: "text", text: gorselIstek(v) }, ...v.resimler.map((x) => ({ type: "image_url", image_url: { url: `data:image/jpeg;base64,${x}` } }))];
  const messages = [{ role: "user", content }];
  if (env.GROQ_API_KEY) {
    try {
      const { r, d } = await groqSor(env, { model: "qwen/qwen3.8-27b", messages, temperature: 0, reasoning_effort: "none", max_completion_tokens: 700, response_format: { type: "json_object" } }, 25000);
      const x = r.ok !== false && yanitiCoz(d?.choices?.[0]?.message?.content, v.sahneler);
      if (x) return x;
    } catch { /* sıradaki model */ }
  }
  const bugun = new Date().toISOString().slice(0, 10); // Cloudflare hakkı UTC gece yarısı yenilenir
  const bugunku = kayit.cf?.gun === bugun ? kayit.cf.n : 0;
  if (!env.AI || bugunku >= CF_GUNLUK) return null;
  kayit.cf = { gun: bugun, n: bugunku + 1 };
  try {
    const govde = { messages, max_tokens: 600, temperature: 0 };
    const { d } = await cfSor(env, "@cf/meta/llama-4-scout-17b-16e-instruct", govde, govde);
    const y = d?.response ?? d?.choices?.[0]?.message?.content;
    return yanitiCoz(typeof y === "object" ? JSON.stringify(y) : y, v.sahneler);
  } catch {
    return null;
  }
}

// ───────── Dersler ─────────
const kodu = (kusur, care) => `${kusur}.${care}`;
/** Tarifin doğurduğu kusur: videoda kalan, botun kapattığı ve denetçinin karışık bulduğu. */
const dogan = (v, kusur) => [v.k, v.p, v.z].flatMap((x) => (x?.[kusur] ? (x[kusur].length ? x[kusur] : [0]) : []));
/** Son videolara göre dersleri yeniler; değişiklikleri { yeni, degisen, kalkan, birakilan } kusur adlarıyla döner. */
export function dersleriYenile(kayit, simdi = Date.now()) {
  const son = kayit.videolar.slice(0, BAKILAN), fark = { yeni: [], degisen: [], kalkan: [], birakilan: [] };
  for (const [kusur, { care }] of Object.entries(KUSURLAR)) {
    if (!care) continue;
    const ders = kayit.dersler[kusur];
    if (!ders) {
      const gorulen = son.filter((v) => v.ts > (kayit.birakilan?.[kusur] || 0) && dogan(v, kusur).length);
      if (gorulen.length < 2 && !(son[0] === gorulen[0] && gorulen[0] && dogan(gorulen[0], kusur).filter(Boolean).length >= 2)) continue;
      kayit.dersler[kusur] = { care: kayit.tutan[kusur] ?? 0, ts: simdi };
      fark.yeni.push(kusur);
      continue;
    }
    const denenen = kayit.videolar.filter((v) => v.d.includes(kodu(kusur, ders.care)) && v.ts > ders.ts);
    if (denenen.length >= TEMIZ && denenen.slice(0, TEMIZ).every((v) => !dogan(v, kusur).length)) {
      kayit.tutan[kusur] = ders.care;
      delete kayit.dersler[kusur];
      fark.kalkan.push(kusur);
    } else if (denenen.length >= DENEME && denenen.slice(0, DENEME).filter((v) => dogan(v, kusur).length).length >= 2) {
      if (!ders.ikinci) {
        kayit.dersler[kusur] = { care: (ders.care + 1) % care.length, ts: simdi, ikinci: true };
        fark.degisen.push(kusur);
      } else {
        delete kayit.dersler[kusur];
        delete kayit.tutan[kusur];
        kayit.birakilan = { ...kayit.birakilan, [kusur]: simdi }; // yeniden denenmesi için bundan sonraki videolarda tekrarlaması gerekir
        fark.birakilan.push(kusur);
      }
    }
  }
  return fark;
}

const siklik = (kayit, kusur) => kayit.videolar.slice(0, BAKILAN).filter((v) => dogan(v, kusur).length).length;
const uygulanan = (kayit) => (kayit.ogren === false ? [] : Object.keys(kayit.dersler).filter((k) => KUSURLAR[k]?.care).sort((a, b) => Boolean(kayit.dersler[b].mert) - Boolean(kayit.dersler[a].mert) || siklik(kayit, b) - siklik(kayit, a)).slice(0, EN_COK_DERS));

/** Mert'in gördüğü kusurlar kayda ve hemen derse yazılır. nolar boşsa sahnesi belli değildir. Dönen: { dersler: [{ care, degisti: önceki çare tutmamış }], kapali: dersler uygulanmıyor }. */
export async function kusurBildir(o, { is, videoId, baslik, ts }, kodlar, nolar) {
  const kayit = await oku(o), simdi = Date.now(), dersler = [];
  let v = kayit.videolar.find((x) => x.is === is);
  if (!v) {
    v = { is, v: videoId || "", b: kisa(baslik, 80), ts: Number(ts) || simdi, n: 0, k: {}, o: {}, d: [], kor: true };
    kayit.videolar = [...kayit.videolar, v].sort((a, b) => b.ts - a.ts).slice(0, SAKLANAN);
  }
  v.m ||= {};
  for (const kod of kodlar) {
    for (const no of nolar.length ? nolar : [0]) for (const yer of [v.k, v.m]) ekle(yer, kod, no);
    delete v.o[kod];
    const { care } = KUSURLAR[kod], ders = kayit.dersler[kod];
    if (!care) continue;
    const degisti = Boolean(ders && !ders.ikinci && v.d.includes(kodu(kod, ders.care))); // bu video o dersle yazılmıştı
    if (!ders || degisti) kayit.dersler[kod] = { care: degisti ? (ders.care + 1) % care.length : kayit.tutan[kod] ?? 0, ts: simdi, ...(degisti && { ikinci: true }) };
    kayit.dersler[kod].mert = true;
    dersler.push({ care: care[kayit.dersler[kod].care], degisti });
  }
  await yaz(o, kayit);
  return { dersler, kapali: kayit.ogren === false };
}

/** Ders hikâyeyi değiştirmez, yoksa görüntü anlatılanla uyuşmaz: yalnız onun boş bıraktığını doldurur. */
export const DERS_BASI = "Konu ve hikâyedeki yer, vakit, kişi, eşya, olay aynen kalır; onların söylemediği yerde şunlar geçerli: ";
/** Görüntü tarifini yazan modele giren cümle: { metin, kodlar }. Ders yoksa metin boştur ve istek değişmez. */
export async function incelemeDersi(o) {
  const kayit = await oku(o);
  const kusurlar = uygulanan(kayit);
  return {
    metin: kusurlar.length ? `${DERS_BASI}${kusurlar.map((k) => KUSURLAR[k].care[kayit.dersler[k].care]).join(" ")}\n` : "",
    kodlar: kusurlar.map((k) => kodu(k, kayit.dersler[k].care)),
  };
}

// ───────── Kalite notu ─────────
/** İncelenen videonun 0-100 notu; kareleri okunamadıysa null, yalnız notlara bakıp yüksek not verilmez. Aynı kusur çok sahnedeyse daha çok götürür. */
export function kaliteNotu(v) {
  if (v.kor) return null;
  const ceza = (kusurlar, pay) => Object.entries(kusurlar || {}).reduce((t, [kod, nolar]) => t + pay * (AGIRLIK[kod] || 5) * Math.min(2, 1 + 0.4 * (Math.max(1, nolar.length) - 1)), 0);
  return Math.max(5, Math.round(100 - ceza(v.k, 1) - ceza(v.o, 0.3) - 2 * (v.t?.length || 0)));
}
const ZAYIF = 60;
export const notYazisi = (n) => (n === null ? "" : `${n >= 90 ? "🟢" : n >= 75 ? "🟡" : n >= ZAYIF ? "🟠" : "🔴"} ${n}/100`);
/** Videonun üretim geçmişindeki kartına giren satır; incelenmediyse null. */
export async function kaliteSatiri(o, is) {
  const v = (await oku(o)).videolar.find((x) => x.is === is), n = v ? kaliteNotu(v) : null;
  return n === null ? null : `🔎 Kalite notu ${notYazisi(n)}`;
}

// ───────── Mesaj ve ekran ─────────
const nerede = (nolar) => (nolar.length ? `${nolar.join(", ")}. sahne: ` : "");
const kusurSatirlari = (v, neden = {}) => [
  ...Object.entries(v.k).map(([kod, nolar]) => `• ${nerede(nolar)}${e(KUSURLAR[kod].ad)}${neden[kod] ? ` <i>(${e(neden[kod])})</i>` : ""}`),
  ...Object.entries(v.o).map(([kod, nolar]) => `• ${nerede(nolar)}${e(KUSURLAR[kod].ad)} olabilir`),
];
const kapananSatirlari = (v) => Object.entries(v.p || {}).map(([kod, nolar]) => `🛠 ${nerede(nolar)}${e(KUSURLAR[kod].ad)} <i>(video bitmeden kendim düzelttim)</i>`);
const DEGISIM = {
  yeni: (k, c) => `🧠 Tekrarladığı için sonraki videolarda: <i>${e(c)}</i>`,
  degisen: (k, c) => `🔁 "${KUSURLAR[k].ad}" sürüyor, başka çare deniyorum: <i>${e(c)}</i>`,
  kalkan: (k) => `🎉 "${KUSURLAR[k].ad}" kusuru kesildi.`,
  birakilan: (k) => `🤷 "${KUSURLAR[k].ad}" senaryoyla düzelmedi, bu dersi bıraktım.`,
};

/** Poddan gelen kareler ve notlar. Aynı video ikinci kez gelirse kaydı yenilenir, mesaj yinelenmez. */
export async function incelemeGeldi(o, v) {
  // Kareler gelen istekten alınır: iş hatayla biterse hata defteri isteği olduğu gibi saklar, resimler oraya girmesin
  v = { ...v, sahneler: (v.sahneler || []).slice(0, 6), resimler: (v.resimler || []).splice(0).slice(0, 3) };
  const kayit = await oku(o);
  const gorulen = v.resimler.length && v.sahneler.length ? await karelereBak(o, v, kayit) : null;
  const { k, teknik, kapanan, karisik } = nottanKusur(v.notlar);
  const olabilir = {}, neden = {};
  for (const x of gorulen || []) {
    if (IKINCI_GOZ.has(x.kod) && !k[x.kod]?.includes(x.no)) ekle(olabilir, x.kod, x.no);
    else {
      ekle(k, x.kod, x.no);
      neden[x.kod] ||= x.neden;
    }
  }
  const eski = kayit.videolar.find((x) => x.is === v.is), eskisi = Boolean(eski);
  for (const [kod, nolar] of Object.entries(eski?.m || {})) {
    for (const no of nolar.length ? nolar : [0]) ekle(k, kod, no); // kareler yeniden gelse de Mert'in söylediği silinmez
    delete olabilir[kod];
  }
  const video = { is: v.is, v: v.videoId || "", b: kisa(v.baslik, 80), ts: Date.now(), n: v.sahneler.length, k, o: olabilir, d: (Array.isArray(v.dersler) ? v.dersler : []).map(String).slice(0, 5), ...(teknik.length ? { t: teknik.slice(0, 4) } : {}), ...(gorulen ? {} : { kor: true }), ...(eski?.m && { m: eski.m }), ...(Object.keys(kapanan).length && { p: kapanan }), ...(Object.keys(karisik).length && { z: karisik }) };
  kayit.videolar = [video, ...kayit.videolar.filter((x) => x.is !== v.is)].slice(0, SAKLANAN);
  const fark = eskisi ? {} : dersleriYenile(kayit);
  await yaz(o, kayit);
  if (kayit.haber === false || eskisi) return;
  const satirlar = kusurSatirlari(video, neden), puan = kaliteNotu(video);
  const degisim = kayit.ogren === false ? [] : Object.entries(fark).flatMap(([tur, l]) => l.map((x) => DEGISIM[tur](x, KUSURLAR[x].care[kayit.dersler[x]?.care ?? 0])));
  await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", {
    chat_id: o.chatId,
    parse_mode: "HTML",
    disable_notification: true,
    text: [
      `🔎 <b>VİDEO İNCELEMESİ</b>${puan === null ? "" : `  •  ${notYazisi(puan)}`}\n${e(video.b)}\n`,
      ...(satirlar.length ? satirlar : [gorulen ? `✅ ${video.n} sahneye baktım, göze batan kusur yok.` : video.t ? "✅ Görüntüde kusur yazmıyor, üretimde aksayan bir şey var:" : "✅ Üretim notlarında kusur yok."]),
      ...kapananSatirlari(video),
      ...(video.t || []).map((x) => `🔧 ${e(x)}`),
      gorulen ? null : "<i>Kareler bu kez okunamadı, yalnız üretim notlarına baktım.</i>",
      degisim.length ? "" : null,
      ...degisim,
    ].filter((x) => x !== null).join("\n"),
    reply_markup: { inline_keyboard: [...(puan !== null && puan < ZAYIF ? [[dugme("🔁 Yeniden Üret", `+/tekrar ${video.is}`)]] : []), [dugme("🙋 Gözden Kaçan Kusur Var", `+/kusur ${video.is}`)], [dugme("🔎 Bütün İncelemeler", "+/inceleme"), dugme("🔕 Bu Mesajı Kapat", "+/inceleme haber")]] },
  });
}

async function incelemeEkrani(o, kayit, not = "") {
  const son = kayit.videolar.slice(0, 5), dersler = uygulanan(kayit);
  const notlar = kayit.videolar.map(kaliteNotu).filter((n) => n !== null), orta = (d) => Math.round(d.reduce((t, n) => t + n, 0) / d.length);
  const [yeni, onceki] = [notlar.slice(0, 5), notlar.slice(5, 10)];
  const sayim = Object.keys(KUSURLAR).map((k) => [k, kayit.videolar.filter((v) => v.k[k]).length]).filter(([, n]) => n).sort((a, b) => b[1] - a[1]).slice(0, 4);
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      "🔎 <b>VİDEO İNCELEMELERİ</b>",
      "Her video bitince karelerine ve üretim notlarına bakarım. Tekrarlayan kusura göre sonraki videonun tarifini değiştiririm.",
      ...son.flatMap((v) => ["", `🎬 <b>${e(kisa(v.b, 60))}</b>${kaliteNotu(v) === null ? "" : `  ${notYazisi(kaliteNotu(v))}`}`, ...(kusurSatirlari(v).length ? kusurSatirlari(v) : ["• kusur görünmedi"]), ...kapananSatirlari(v)]),
      son.length ? null : "\nHenüz incelenen video yok. İlk video bitince burada görünür.",
      yeni.length === 5 ? `\n📈 Son 5 videonun ortalaması <b>${orta(yeni)}</b>${onceki.length === 5 ? `, önceki 5 videonun ${orta(onceki)}` : ""}. Not görülen kusurlardan çıkar, izlenmeyi tahmin etmez.` : null,
      sayim.length ? `\n📊 Son ${kayit.videolar.length} videoda en çok: ${sayim.map(([k, n]) => `${e(KUSURLAR[k].ad)} (${n})`).join(", ")}` : null,
      dersler.length ? "\n🧠 <b>Şu an uyguladığım dersler</b>" : null,
      ...dersler.map((k) => `• ${e(KUSURLAR[k].care[kayit.dersler[k].care])}`),
    ],
    [
      [dugme(kayit.ogren === false ? "⚪ Derslerden öğren" : "🟢 Derslerden öğren", "/inceleme ogren"), dugme(kayit.haber === false ? "⚪ Video başına mesaj" : "🟢 Video başına mesaj", "/inceleme haber")],
      Object.keys(kayit.dersler).length ? [dugme("↩️ Dersleri Sıfırla", "/inceleme sifirla")] : null,
      [dugme("🙋 Kusur Söyle", "/kusur"), dugme("🎞 Geçmiş", "/gecmis")],
      [ANA],
    ]
  );
}

/** İnceleme komutuysa çalıştırıp true döner. */
export async function incelemeKomutu(cmd, parts, o) {
  if (cmd !== "/inceleme") return false;
  const kayit = await oku(o), is = parts[1];
  let not = "";
  if (is === "ogren" || is === "haber") {
    kayit[is] = kayit[is] === false;
    not = is === "ogren" ? (kayit.ogren ? "✅ Açıldı: tekrarlayan kusura göre sonraki videoları ayarlarım." : "✅ Kapandı: kusurları yazarım ama videoların tarifini değiştirmem.") : kayit.haber ? "✅ Her video bitince inceleme mesajı gelir." : "✅ İnceleme mesajı gelmez, sonuçlar burada durur.";
    await yaz(o, kayit);
  } else if (is === "sifirla") {
    Object.assign(kayit, { dersler: {}, tutan: {}, birakilan: Object.fromEntries(Object.keys(KUSURLAR).map((k) => [k, Date.now()])) });
    not = "✅ Dersler silindi, bundan sonraki videolardan yeniden öğrenirim.";
    await yaz(o, kayit);
  }
  await incelemeEkrani(o, kayit, not);
  return true;
}
