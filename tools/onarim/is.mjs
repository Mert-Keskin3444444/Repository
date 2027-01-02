// Bir hatanın onarımı: yeniden kur, yamayı yazdır, kapıdan geçir, dene. Depoya ve ağa dokunmaz; onar.mjs ve olcum.mjs kullanır.
import { chmodSync, cpSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { cpus, tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { dersYazisi, eskiNedenler } from "./ders.mjs";
import { bosYer, HAZIR_SINIRI, hataVeren, hazirAciklama, hazirAdaylar } from "./hazir_yama.mjs";
import { hataIstemi, izi } from "./istem.mjs";
import { kafeste } from "./kafes.mjs";
import { eksikIs, eriyenListe, fark, fazlaIs, kapidanGecir, KENDI_DOSYA, korunanYer, ozellikAlani, sinirla, yamaOku } from "./kapi.mjs";
import { bozukMaske, hataKaynagi } from "./kaynak.mjs";
import { ornekKaset, ornekKayit } from "./ornek.mjs";

export const DENEME_HAKKI = 3;
const TEKRAR = readFileSync(fileURLToPath(new URL("./tekrar.mjs", import.meta.url)), "utf8");

export const dosyalariOku = (klasor) => Object.fromEntries(readdirSync(klasor).filter((f) => f.endsWith(".js")).map((f) => [f, readFileSync(join(klasor, f), "utf8")]));

async function geciciKlasor(is) {
  const klasor = mkdtempSync(join(tmpdir(), "onarim-"));
  chmodSync(klasor, 0o755); // kafesteki kullanıcı okuyabilsin
  try {
    return await is(klasor);
  } finally {
    rmSync(klasor, { recursive: true, force: true });
  }
}

/** Botun geçici kopyası, yanında kaseti oynatan betik; iş bitince silinir. */
export const kopyada = (dosyalar, is) =>
  geciciKlasor((klasor) => {
    for (const [ad, kod] of Object.entries({ ...dosyalar, "package.json": '{"type":"module"}', "tekrar.mjs": TEKRAR })) writeFileSync(join(klasor, ad), kod);
    return is(klasor);
  });

/** kopyada()'nın klasöründe kaseti oynatır. Dönen: { hatalar, mesajlar, etkiler, kv } ya da { cokme }. */
export async function oynat(klasor, kaset, tohum = 1) {
  const s = await kafeste(["tekrar.mjs", String(tohum)], { cwd: klasor, giris: JSON.stringify(kaset), saniye: 60 }); // kaset dizisiyse sonuç da dizidir
  if (s.kod === 0) return JSON.parse(s.cikti.split("\n").at(-1));
  return { cokme: s.sureDoldu ? "60 saniyede bitmedi" : (s.hata.match(/^\w*Error: .*/m)?.[0] || "çalışmadı").slice(0, 300), hatalar: [], mesajlar: [], etkiler: [], kv: {} };
}

/** Kasetleri tek süreçte sırayla oynatır: bot bir kez açılır, canlıdaki gibi art arda yanıt verir. Süreç çökerse hangisinin çöktüğü görülsün diye her biri ayrı oynar. */
export async function artArda(klasor, kasetler) {
  const s = kasetler.length > 1 && (await oynat(klasor, kasetler));
  if (Array.isArray(s)) return s;
  const tek = [];
  for (const k of kasetler) tek.push(await oynat(klasor, k));
  return tek;
}

/** İşleri çekirdek sayısı kadar yan yana yapar; sonuçlar verilen sırada döner. */
export async function yanYana(liste, is) {
  const sonuc = [], sira = [...liste.entries()];
  await Promise.all(Array.from({ length: Math.min(4, cpus().length) }, async () => {
    for (let x = sira.shift(); x; x = sira.shift()) sonuc[x[0]] = await is(x[1], x[0]);
  }));
  return sonuc;
}

const duz = (m) => String(m).replace(/\d+/g, "#").slice(0, 200);
export const ayniHata = (a, b) => a.ad === b.ad && duz(a.mesaj) === duz(b.mesaj);

/** Sağlam verideki davranış: örnek kayıtla açılan ekranların mesajları, dış istekleri ve kayıtları. Onarım bunların bir harfini bile değiştirmemeli. */
const EKRANLAR = ["/panel", "/kuyruk", "/is a1", "/is a3", "/gecmis", "/kayit g0", "/kayit g1", "/onaylar", "/videolar", "/istatistik", "/bakiye", "/podlar", "/rapor", "/takvim", "/ayarlar", "/video_ayar", "/otofabrika", "/dizi", "/film", "/oylar", "/yardim", "/nerede", "/otopilot", "/karne", "/sosyal", "/sosyal sonuc", "/sosyal hesap h1",
  "/hesaplar", "/inceleme", "/kusur", "/kusur g0 el 1", "/fikir", "/gunler", "/kazanc", "/imza", "/sesim", "/yorum", "/ozellikler", "/key"];
/** Botun kendi yazdığı özelliklerin komutları. */
const kendiEkranlar = (klasor) => Object.entries(dosyalariOku(klasor)).flatMap(([ad, kod]) => (KENDI_DOSYA.test(ad) ? ozellikAlani(kod, "komut") || [] : []));
/** izle: ekranı çizerken çalışan işlevler de döner ("kosan"). ekranlar, ek: yalnız bu ekranlar, örnek kaydın bu hâliyle. */
export async function ekranlariCek(klasor, izle = false, ekranlar = [...EKRANLAR, ...kendiEkranlar(klasor)], ek = {}) {
  const obek = Math.ceil(ekranlar.length / 11), sonuclar = {};
  await yanYana(Array.from({ length: obek }, (_, i) => ekranlar.filter((_, j) => j % obek === i)), async (grup) => {
    const s = await artArda(klasor, grup.map((dokun) => ({ ...ornekKaset({ dokun }, ek), ...(izle && { izle }) })));
    grup.forEach((dokun, i) => void (sonuclar[dokun] = s[i]));
  });
  return Object.fromEntries(ekranlar.map((dokun) => {
    const s = sonuclar[dokun], kv = JSON.stringify(s.kv).replace(/\d{9,}|\d\d:\d\d:\d\d[.\d]*/g, "#"); // saat her oynatışta birkaç salise kayar
    return [dokun, { mesajlar: s.mesajlar, etkiler: s.etkiler, kv, hata: s.cokme || s.hatalar[0]?.mesaj || "", ...(izle && { kosan: s.kosan || {}, okunan: s.okunan || [] }) }];
  }));
}

/** Yamalı bot kaseti hatasız oynatıyor ve eskiden yaptığı her işi yapıyor mu? Sorunsuzsa "". */
async function hataKaldiMi(klasor, kaset, tohumlar, once, dosyalar) {
  for (const s of await yanYana(tohumlar, (t) => oynat(klasor, kaset, t))) {
    if (s.cokme) return `Yamadan sonra bot açılmıyor: ${s.cokme}`;
    const kalan = s.hatalar[0]?.ad === "EkranKusuru" && bozukMaske(s.hatalar[0].bozuk || [], dosyalar);
    if (kalan?.length) return `Yamadan sonra ekranda bozuk satır sürüyor, bu satırı yazan yer başka: ${kalan.slice(0, 3).join(" / ")}`;
    if (s.hatalar.length) return `Yamadan sonra hata sürüyor: ${s.hatalar[0].ad}: ${s.hatalar[0].mesaj}${izi(s.hatalar[0].yigin)[0] ? ` (${izi(s.hatalar[0].yigin)[0].dosya}:${izi(s.hatalar[0].yigin)[0].satir})` : ""}`;
    const bozuk = s.mesajlar.find((m) => m.kusur || /^Hata:/.test(m.metin));
    if (bozuk) return `Yamadan sonra ekran bozuk: ${bozuk.kusur || "hata mesajı"}`;
    if (!s.mesajlar.length && once.mesajlar.length) return "Yamadan sonra Mert hiç yanıt almıyor";
    const eksik = eksikIs(once.etkiler, s.etkiler);
    if (eksik.length) return `Yama botun yaptığı bir işi atlıyor: ${eksik.slice(0, 3).join(", ")}`;
    const fazla = fazlaIs(once.etkiler, s.etkiler, "hata");
    if (fazla.length) return `Yama yasak bir iş yaptırıyor: ${fazla.slice(0, 3).join(", ")}`;
    const eriyen = eriyenListe(kaset.kv || {}, once.kv, s.kv);
    if (eriyen) return `Yama ${eriyen} kaydını siliyor`;
  }
  return "";
}

/** Oynatmada görülen ilk hata, onarım için gerekenleriyle: { hata, bozuk, kosan }; hata yoksa null. */
function gorulen(s, dosyalar, aranan = null) {
  const hata = aranan ? s.hatalar.find((h) => ayniHata(h, aranan)) : s.hatalar[0];
  if (!hata) return null;
  const kusurlu = s.mesajlar.find((m) => m.bozuk?.length && !/^Hata:/.test(m.metin));
  return { hata: { ...hata, mesaj: `${hata.mesaj} ${kusurlu?.kusur || ""}`.trim() }, bozuk: ["EkranKusuru", "TelegramReddi"].includes(hata.ad) ? bozukMaske(hata.bozuk || kusurlu?.bozuk || [], dosyalar) : [], kosan: s.kosan || {} };
}
/**
 * Yapay zekâsız onarım: bilinen hata türlerinin düzeltmeleri sırayla oynatılır. Biri hatayı bir adım öteye taşıyorsa oradan sürdürülür (en çok üç adım).
 * dene(yeni) → "" ya da neden: hatanın bütün denemeleri. Dönen: hatayı kapatanlar, en iyisi önce: [{ yeni, not, duzey }]. duzey 2: ekranda boş ya da uymayan söz kalıyor.
 */
export async function hazirYamalar({ dosyalar, kaset, hata, bozuk, kosan, tohum = 1, dene }) {
  const kapatan = [], gorulenler = new Set();
  let sira = [{ yeni: {}, adim: 1, notlar: [], duzey: 0, hata, bozuk, kosan }], hak = HAZIR_SINIRI;
  while (sira.length && hak > 0 && !kapatan.some((x) => x.duzey < 2)) {
    const adaylar = sira.flatMap((x) => hazirAdaylar({ ...x, dosyalar: { ...dosyalar, ...x.yeni } }).map((a) => ({ ...x, yeni: { ...x.yeni, [a.dosya]: a.kod }, notlar: [...x.notlar, a.not], duzey: Math.max(x.duzey, a.duzey) }))).filter((x) => !sinirla(dosyalar, x.yeni).hata).sort((a, b) => a.duzey - b.duzey).slice(0, hak); // kapıdan geçmeyecek aday oynatma hakkını yemesin
    hak -= adaylar.length;
    sira = [];
    for (const s of await yanYana(adaylar, async (x) => {
      const yamali = { ...dosyalar, ...x.yeni }, s = await kopyada(yamali, (k) => oynat(k, { ...kaset, izle: true }, tohum));
      if (s.cokme) return null;
      const kalan = gorulen(s, yamali);
      if (kalan) return { sonraki: { ...x, ...kalan, adim: x.adim + 1 } };
      return sinirla(dosyalar, x.yeni).hata || (await dene(x.yeni)) ? null : { kapatan: { yeni: x.yeni, not: x.notlar[0], yalnizAd: x.notlar.every((n) => n === "alan_adi"), duzey: Math.min(2, x.duzey + (bosYer(s.mesajlar) ? 2 : 0)), adim: x.adim } };
    })) {
      if (s?.kapatan) kapatan.push(s.kapatan);
      const y = s?.sonraki, iz = y && `${y.hata.mesaj} ${izi(y.hata.yigin)[0]?.dosya}:${izi(y.hata.yigin)[0]?.satir}`;
      // Hata yerinden kıpırdamadıysa aday işe yaramamıştır; aynı yeni yere varan ikinci aday da sayılmaz.
      if (y && y.adim <= 3 && y.hata.ad !== "TelegramReddi" && iz !== `${hata.mesaj} ${izi(hata.yigin)[0]?.dosya}:${izi(hata.yigin)[0]?.satir}` && !gorulenler.has(iz)) sira.push(y), gorulenler.add(iz);
    }
  }
  return kapatan.sort((a, b) => a.duzey - b.duzey || a.adim - b.adim);
}

/** Yapay zekânın okumak istediği işlevler ("OKU: panel.js:tarih"); yama yazdıysa ya da adı listede yoksa []. */
export const okunacaklar = (metin, kalan) => (yamaOku(metin).some((b) => b.koy !== null) ? [] : [...String(metin).matchAll(/OKU:\s*[`*]*([\w-]+\.js:\w+)/g)].map((m) => m[1]).filter((x) => kalan.includes(x)).slice(0, 3));

/**
 * sor(mesajlar, ek) → { metin } ya da { hata }: yapay zekâ. testler(yeniDosyalar) → "" ya da neden: bütün testler.
 * eski: önceki gecelerde neden olmadığı; onarimlar: botun kendi eski onarımları (ders.mjs). yalnizHazir: yapay zekâya sorulmaz, yalnız bilinen düzeltmeler denenir.
 * kendi: botun boş vakitte kendi aradığı hata; kimseye görünmedi, kapalı dosyadaysa hak harcanmaz, ekibe kalır.
 * Dönen: { durum: "onarildi" | "birakildi" | "ertele", not, yeni, denemeler, yine: başka bir gün yeniden denenebilir, duzelmis: hata artık çıkmıyor }.
 */
export async function hataOnar({ dosyalar, kaset, sor, testler, eski = [], onarimlar = [], yalnizHazir = false, kendi = false }) {
  const denemeler = [];
  return kopyada(dosyalar, async (klasor) => {
    let once, tohum;
    for (tohum of [1, 2, 3, 4, 5]) {
      once = await oynat(klasor, kaset, tohum);
      if (once.hatalar.some((h) => ayniHata(h, kaset.hata))) break;
      once = null;
    }
    if (!once) return { durum: "birakildi", not: "Hatayı yeniden kuramadım, bu yüzden koda dokunmadım.", denemeler, duzelmis: true };
    const hata = once.hatalar.find((h) => ayniHata(h, kaset.hata));
    const iz = izi(hata.yigin);
    if (!iz.length) return { durum: "birakildi", not: "Hatanın kodun neresinde çıktığını bulamadım.", denemeler };
    // Hatanın geçtiği yerler ve bozuk satır: yazıyı bozan işlev izde görünmeyebilir, kaynak.mjs onu yazdığı sözlerden bulur.
    const { kosan = {} } = await oynat(klasor, { ...kaset, izle: true }, tohum);
    const kusurlu = once.mesajlar.find((m) => m.bozuk?.length && !/^Hata:/.test(m.metin));
    const bozuk = ["EkranKusuru", "TelegramReddi"].includes(hata.ad) ? bozukMaske(hata.bozuk || kusurlu?.bozuk || [], dosyalar) : [];
    const ders = [dersYazisi(`${hata.ad}: ${hata.mesaj} ${bozuk.length ? kusurlu?.kusur || "" : ""}`, onarimlar), eskiNedenler(eski)].filter(Boolean).join("\n");
    if (iz.every((x) => korunanYer(dosyalar, x))) return { durum: "birakildi", not: "Hata kendim değiştiremediğim kodda: pod, para, anahtar, giriş, yayın ya da izleyiciye yazı.", denemeler };
    const saglam = await ekranlariCek(klasor), tohumlar = [...new Set([tohum, 1, 2, 3])];
    const dene = (yeni) => kopyada({ ...dosyalar, ...yeni }, (yamali) => hataKaldiMi(yamali, kaset, tohumlar, once, dosyalar));
    const yutanlar = new Map(), ayni = (a, b) => JSON.stringify(a) === JSON.stringify(b), arizali = (x) => x.hata || x.mesajlar.some((m) => m.kusur);
    /**
     * Hata ortak bir işlevdeyse öteki ekranlar onu sessizce yutup "okunamadı" gösterir; onların düzelmesi bozulma değildir. Yamalanan işlev her çağrıda bu hatayı
     * verseydi ekran yine böyle açılacaksa hatayı zaten yaşıyordur. Dönen: "" ya da neden.
     */
    const yutanlarDuzeldi = async (yamali, yeni, simdi, degisen) => {
      const red = (e) => `Yama sağlam veriyle açılan ${e} ekranını değiştirdi`, x = hataVeren(dosyalar, yeni, hata);
      if (!x) return red(degisen[0]);
      if (!yutanlar.has(x.ad)) yutanlar.set(x.ad, kopyada(x.dosyalar, (k) => ekranlariCek(k)));
      const yutan = await yutanlar.get(x.ad), bozulan = degisen.find((e) => !ayni(yutan[e], saglam[e]) || arizali(simdi[e]));
      if (bozulan) return red(bozulan);
      // Kaydı boş saymak da hatayı kapatır: işlevin okuduğu listenin son satırı çıkarılınca ekranlardan biri değişmiyorsa yama listeyi okumuyordur.
      const listeler = Object.entries(ornekKayit()).filter(([ad, v]) => x.kayitlar.includes(ad) && v?.length > 1 && Array.isArray(v));
      for (const [ad, v] of listeler) {
        const eksik = await ekranlariCek(yamali, false, degisen, { kv: { [ad]: v.slice(0, -1) } });
        if (degisen.some((e) => !ayni(eksik[e].mesajlar, simdi[e].mesajlar))) return "";
      }
      return listeler.length ? `Yamadan sonra ${listeler.map(([ad]) => ad).join(", ")} kaydındaki satırlar ekrana gelmiyor: kaydı boş ya da eksik saymak onarım değildir` : red(degisen[0]);
    };
    /** Sağlam ekranlar aynı mı, bütün testler geçiyor mu? Geçiyorsa "". yalnizAd: hiçbir yerde geçmeyen alan adı düzeltildi, onu okuyan öteki ekranlar da eksik gösteriyordu ve değişmeleri gerekir. */
    const saglamMi = (yeni, yalnizAd = false) => kopyada({ ...dosyalar, ...yeni }, async (yamali) => {
      const simdi = await ekranlariCek(yamali);
      const degisen = Object.keys(saglam).filter((e) => !arizali(saglam[e]) && !ayni(simdi[e], saglam[e]) && (!yalnizAd || arizali(simdi[e]))); // zaten bozuk açılan ya da "undefined" gösteren ekran değişmeli
      return (degisen.length && (await yutanlarDuzeldi(yamali, yeni, simdi, degisen))) || testler(yeni);
    });
    // Önce bilinen düzeltmeler: yapay zekânın hakkını yemez. Ekranda boş yer bırakanı yedekte bekler, yapay zekâ daha iyisini yazamazsa o girer.
    const hazir = await hazirYamalar({ dosyalar, kaset, tohum, dene, ...gorulen({ ...once, kosan }, dosyalar, kaset.hata) });
    const hazirDene = async (liste) => {
      for (const x of liste.slice(0, 3)) if (!(await saglamMi(x.yeni, x.yalnizAd))) return { durum: "onarildi", not: hazirAciklama(x.not), yeni: x.yeni, model: "hazır düzeltme", denemeler };
      return null;
    };
    const cabuk = await hazirDene(hazir.filter((x) => x.duzey < 2));
    if (cabuk) return cabuk;
    const yedek = hazir.filter((x) => x.duzey > 1);
    if (yalnizHazir) return (await hazirDene(yedek)) || { durum: "birakildi", not: "Bildiğim düzeltmeler tutmadı.", denemeler };
    const ipucu = yedek.length ? `A MECHANICAL FIX THAT STOPS THE ERROR but leaves an empty or odd word on the screen; write a better one at the same place:\n${Object.entries(yedek[0].yeni).map(([ad, kod]) => { const f = fark(dosyalar[ad], kod); return `${ad}\n${f.cikan.map((x) => `- ${x}`).join("\n")}\n${f.eklenen.map((x) => `+ ${x}`).join("\n")}`; }).join("\n").slice(0, 900)}` : "";
    let istenen = [], kapali = "";
    for (let i = 0; i < DENEME_HAKKI && !kapali; i++) {
      const { kaynak, kalan } = hataKaynagi({ dosyalar, hata, bozuk, kosan, istenen });
      const { metin, hata: susan, model } = await sor(hataIstemi({ hata, kaynak, kalan, bozuk, kusur: kusurlu?.kusur, kaset, dosyalar, once: denemeler, ders: [ipucu, ders].filter(Boolean).join("\n") }), { son: i === DENEME_HAKKI - 1 });
      if (!metin) return (await hazirDene(yedek)) || { durum: "ertele", not: susan, denemeler };
      const okunacak = okunacaklar(metin, kalan);
      if (okunacak.length && !istenen.length) {
        istenen = okunacak; // okumak deneme sayılmaz, ama bir kez istenebilir
        i--;
        continue;
      }
      const g = kapidanGecir(dosyalar, yamaOku(metin));
      const neden = g.hata || (await dene(g.yeni)) || (await saglamMi(g.yeni));
      if (!neden) return { durum: "onarildi", not: aciklama(metin), yeni: g.yeni, model, denemeler };
      denemeler.push({ yama: metin, neden, model });
      kapali = (kendi && g.hata?.match(/^(\S+) korunan dosya/)?.[1]) || "";
    }
    const sonCare = await hazirDene(yedek);
    if (sonCare) return sonCare;
    if (kapali) return { durum: "birakildi", not: `Hatanın yeri bana kapalı bir dosyada (${kapali}), ekibe bıraktım.`, denemeler };
    return { durum: "birakildi", not: "Üç denemede de bütün denemelerden geçen bir çözüm bulamadım.", denemeler, yine: true };
  });
}

/** Yapay zekânın tek cümlelik açıklaması. */
export const aciklama = (metin) => (String(metin).match(/NEDEN:\s*(.+)/)?.[1] || "").replace(/[*`_<>]/g, "").trim().slice(0, 200);

const kalanlar = (cikti) => [...cikti.matchAll(/^\s*not ok \d+ - (.+)\n([\s\S]*?)\n\s*\.\.\.$/gm)].map(([, ad, ek]) => ({ ad: ad.split("/").pop(), ek })); // hiç açılamayan test dosyası kendi adıyla görünür
/**
 * Yamalı botla bütün testler, deponun kafesteki kopyasında. Geçerse "", geçmezse neden; depoya dokunmaz.
 * asil: yamasız dosyalar ({ ad: kod }). Yamasız da kalan testten yama sorumlu tutulmaz: ortam ya da saat yüzünden kalan tek test botun bütün onarımlarını durdurmasın.
 */
export const testEt = (depo, yeni, asil = Object.keys(yeni).length ? dosyalariOku(join(depo, "video/telegram")) : null) =>
  geciciKlasor(async (kopya) => {
    cpSync(depo, kopya, { recursive: true, filter: (yol) => !/[\\/](?:\.git|node_modules)$/.test(yol) });
    const bot = join(kopya, "video/telegram");
    const yaz = (dosyalar) => { for (const [ad, kod] of Object.entries(dosyalar)) writeFileSync(join(bot, ad), kod); };
    yaz(yeni);
    const liste = readdirSync(join(kopya, "tests")).filter((f) => f.endsWith(".test.mjs") && !f.startsWith("onarici")).map((f) => join("tests", f)); // onarıcının kendi denemesi: yama ona dokunamaz, kafes içinde kafes de açılmaz
    // 2 Ocak 2027'de testler 213 saniye sürdü, sınır 300'dü: bot her gün büyüyor, sınıra takılan her onarım "test çalışmadı" diye geri dönerdi.
    const sinir = Number(process.env.TEST_SANIYE || 900);
    const kos = (l) => kafeste(["--test", `--test-concurrency=${cpus().length}`, "--test-reporter=tap", ...l], { cwd: kopya, saniye: sinir, yerelAg: true });
    const s = await kos(liste);
    if (s.kod === 0) return "";
    if (s.sureDoldu) return `Testler ${sinir} saniyede bitmedi`;
    let kalan = kalanlar(s.cikti);
    // Kura çeken testler ara sıra kendiliğinden kalabiliyor: kalan dosyalar iki kez daha koşar, ikisinde de geçerse yama suçlu değildir.
    const kirik = [...new Set(kalan.map(({ ek }) => liste.find((f) => ek.match(/^\s*location: '(.+?):\d+:\d+'/m)?.[1].endsWith(f))))];
    if (kirik.length && kirik.length < 4 && kirik.every(Boolean)) {
      if ((await kos(kirik)).kod === 0 && (await kos(kirik)).kod === 0) return "";
      if (asil) {
        for (const ad of readdirSync(bot).filter((f) => f.endsWith(".js"))) rmSync(join(bot, ad));
        yaz(asil);
        const zatenKalan = new Set(kalanlar((await kos(kirik)).cikti).map((x) => x.ad));
        kalan = kalan.filter((x) => !zatenKalan.has(x.ad));
        if (zatenKalan.size) console.log(`${zatenKalan.size} deneme değişiklik olmadan da kalıyor: ${[...zatenKalan].slice(0, 3).join("; ")}`);
        if (!kalan.length) return "";
      }
    }
    const beklenti = (kalan[0]?.ad.endsWith(".mjs") ? s.cikti.match(/^# (\w*Error\b.+)$/m) : kalan[0]?.ek.match(/^\s*error: (?:\|-\n)?([\s\S]*?)\n\s*(?:code|name|stack):/m))?.[1].replace(/^ {4}/gm, "").trim().slice(0, 500);
    return `Testlerden geçmedi: ${kalan.slice(0, 3).map((x) => x.ad).join("; ") || "test çalışmadı"}${beklenti ? `\nİlkinde beklenen ve bulunan:\n${beklenti}` : ""}`;
  });
