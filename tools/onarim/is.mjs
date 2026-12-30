// Bir hatanın onarımı: yeniden kur, yamayı yazdır, kapıdan geçir, dene. Depoya ve ağa dokunmaz; onar.mjs ve olcum.mjs kullanır.
import { chmodSync, cpSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { cpus, tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { dersYazisi, eskiNedenler } from "./ders.mjs";
import { hataIstemi, izi } from "./istem.mjs";
import { kafeste } from "./kafes.mjs";
import { eksikIs, eriyenListe, fazlaIs, kapidanGecir, KENDI_DOSYA, korunanYer, ozellikAlani, yamaOku } from "./kapi.mjs";
import { bozukMaske, hataKaynagi } from "./kaynak.mjs";
import { ornekKaset } from "./ornek.mjs";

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
  const s = await kafeste(["tekrar.mjs", String(tohum)], { cwd: klasor, giris: JSON.stringify(kaset), saniye: 60 });
  if (s.kod === 0) return JSON.parse(s.cikti.split("\n").at(-1));
  return { cokme: s.sureDoldu ? "60 saniyede bitmedi" : (s.hata.match(/^\w*Error: .*/m)?.[0] || "çalışmadı").slice(0, 300), hatalar: [], mesajlar: [], etkiler: [], kv: {} };
}

/** İşleri çekirdek sayısı kadar yan yana yapar; sonuçlar verilen sırada döner. */
export async function yanYana(liste, is) {
  const sonuc = [], sira = [...liste.entries()];
  await Promise.all(Array.from({ length: Math.min(4, cpus().length) }, async () => {
    for (let x = sira.shift(); x; x = sira.shift()) sonuc[x[0]] = await is(x[1]);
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
export const ekranlariCek = async (klasor) =>
  Object.fromEntries(await yanYana([...EKRANLAR, ...kendiEkranlar(klasor)], async (dokun) => {
    const s = await oynat(klasor, ornekKaset({ dokun }));
    const kv = JSON.stringify(s.kv).replace(/\d{9,}|\d\d:\d\d:\d\d[.\d]*/g, "#"); // saat her oynatışta birkaç salise kayar
    return [dokun, { mesajlar: s.mesajlar, etkiler: s.etkiler, kv, hata: s.cokme || s.hatalar[0]?.mesaj || "" }];
  }));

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

/** Yapay zekânın okumak istediği işlevler ("OKU: panel.js:tarih"); yama yazdıysa ya da adı listede yoksa []. */
export const okunacaklar = (metin, kalan) => (yamaOku(metin).length ? [] : [...String(metin).matchAll(/OKU:\s*[`*]*([\w-]+\.js:\w+)/g)].map((m) => m[1]).filter((x) => kalan.includes(x)).slice(0, 3));

/**
 * sor(mesajlar, ek) → { metin } ya da { hata }: yapay zekâ. testler(yeniDosyalar) → "" ya da neden: bütün testler.
 * eski: önceki gecelerde neden olmadığı; onarimlar: botun kendi eski onarımları (ders.mjs).
 * Dönen: { durum: "onarildi" | "birakildi" | "ertele", not, yeni, denemeler, yine: başka bir gün yeniden denenebilir, duzelmis: hata artık çıkmıyor }.
 */
export async function hataOnar({ dosyalar, kaset, sor, testler, eski = [], onarimlar = [] }) {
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
    const saglam = await ekranlariCek(klasor);
    let istenen = [];
    for (let i = 0; i < DENEME_HAKKI; i++) {
      const { kaynak, kalan } = hataKaynagi({ dosyalar, hata, bozuk, kosan, istenen });
      const { metin, hata: susan, model } = await sor(hataIstemi({ hata, kaynak, kalan, bozuk, kusur: kusurlu?.kusur, kaset, dosyalar, once: denemeler, ders }), { son: i === DENEME_HAKKI - 1 });
      if (!metin) return { durum: "ertele", not: susan, denemeler };
      const okunacak = okunacaklar(metin, kalan);
      if (okunacak.length && !istenen.length) {
        istenen = okunacak; // okumak deneme sayılmaz, ama bir kez istenebilir
        i--;
        continue;
      }
      const neden = await (async () => {
        const g = kapidanGecir(dosyalar, yamaOku(metin));
        if (g.hata) return g.hata;
        return kopyada({ ...dosyalar, ...g.yeni }, async (yamali) => {
          const kaldi = await hataKaldiMi(yamali, kaset, [...new Set([tohum, 1, 2, 3])], once, dosyalar);
          if (kaldi) return kaldi;
          const simdi = await ekranlariCek(yamali);
          const bozulan = Object.keys(saglam).find((e) => !saglam[e].hata && JSON.stringify(simdi[e]) !== JSON.stringify(saglam[e])); // zaten bozuk açılan ekran değişmeli
          if (bozulan) return `Yama sağlam veriyle açılan ${bozulan} ekranını değiştirdi`;
          return (await testler(g.yeni)) || { yeni: g.yeni };
        });
      })();
      if (neden.yeni) return { durum: "onarildi", not: aciklama(metin), yeni: neden.yeni, model, denemeler };
      denemeler.push({ yama: metin, neden, model });
    }
    return { durum: "birakildi", not: "Üç denemede de bütün denemelerden geçen bir çözüm bulamadım.", denemeler, yine: true };
  });
}

/** Yapay zekânın tek cümlelik açıklaması. */
export const aciklama = (metin) => (String(metin).match(/NEDEN:\s*(.+)/)?.[1] || "").replace(/[*`_<>]/g, "").trim().slice(0, 200);

/** Yamalı botla bütün testler, deponun kafesteki kopyasında. Geçerse "", geçmezse neden; depoya dokunmaz. */
export const testEt = (depo, yeni) =>
  geciciKlasor(async (kopya) => {
    cpSync(depo, kopya, { recursive: true, filter: (yol) => !/[\\/](?:\.git|node_modules)$/.test(yol) });
    for (const [ad, kod] of Object.entries(yeni)) writeFileSync(join(kopya, "video/telegram", ad), kod);
    const liste = readdirSync(join(kopya, "tests")).filter((f) => f.endsWith(".test.mjs") && !f.startsWith("onarici")).map((f) => join("tests", f)); // onarıcının kendi denemesi: yama ona dokunamaz
    const kos = (l) => kafeste(["--test", "--test-reporter=tap", ...l], { cwd: kopya, saniye: 300, yerelAg: true });
    const s = await kos(liste);
    if (s.kod === 0) return "";
    const kalan = [...s.cikti.matchAll(/^\s*not ok \d+ - (.+)\n([\s\S]*?)\n\s*\.\.\.$/gm)].filter(([, ad]) => !ad.endsWith(".mjs"));
    // Kura çeken testler ara sıra kendiliğinden kalabiliyor: kalan dosyalar iki kez daha koşar, ikisinde de geçerse yama suçlu değildir.
    const kirik = [...new Set(kalan.map(([, , ek]) => liste.find((f) => ek.match(/^\s*location: '(.+?):\d+:\d+'/m)?.[1].endsWith(f))))];
    if (kirik.length && kirik.length < 4 && kirik.every(Boolean) && (await kos(kirik)).kod === 0 && (await kos(kirik)).kod === 0) return "";
    const beklenti = kalan[0]?.[2].match(/^\s*error: (?:\|-\n)?([\s\S]*?)\n\s*(?:code|name|stack):/m)?.[1].replace(/^ {4}/gm, "").trim().slice(0, 500);
    return `Testlerden geçmedi: ${kalan.slice(0, 3).map(([, ad]) => ad).join("; ") || "test çalışmadı"}${beklenti ? `\nİlkinde beklenen ve bulunan:\n${beklenti}` : ""}`;
  });
