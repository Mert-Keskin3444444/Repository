// Bir hatanın onarımı: yeniden kur, yamayı yazdır, kapıdan geçir, dene. Depoya ve ağa dokunmaz; onar.mjs ve olcum.mjs kullanır.
import { spawn, spawnSync } from "node:child_process";
import { existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { cpus, tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { hataIstemi, izi } from "./istem.mjs";
import { eksikIs, kapidanGecir, yamaOku } from "./kapi.mjs";
import { ornekKaset } from "./ornek.mjs";

export const DENEME_HAKKI = 3;
const TEKRAR = fileURLToPath(new URL("./tekrar.mjs", import.meta.url));
// Yapay zekânın yazdığı kod yalnız bu ortamla çalışır: anahtar görmez.
export const TEMIZ_ORTAM = { PATH: process.env.PATH, HOME: tmpdir(), TZ: "UTC" };

export const dosyalariOku = (klasor) => Object.fromEntries(readdirSync(klasor).filter((f) => f.endsWith(".js")).map((f) => [f, readFileSync(join(klasor, f), "utf8")]));

/** Botun geçici kopyası; iş bitince silinir. */
export async function kopyada(dosyalar, is) {
  const klasor = mkdtempSync(join(tmpdir(), "onarim-"));
  try {
    writeFileSync(join(klasor, "package.json"), '{"type":"module"}');
    for (const [ad, kod] of Object.entries(dosyalar)) writeFileSync(join(klasor, ad), kod);
    return await is(klasor);
  } finally {
    rmSync(klasor, { recursive: true, force: true });
  }
}

/** Kaseti ayrı süreçte oynatır. Dönen: { hatalar, mesajlar, etkiler } ya da { cokme }. */
export function oynat(klasor, kaset, tohum = 1) {
  const gecici = mkdtempSync(join(tmpdir(), "kaset-"));
  const giris = join(gecici, "kaset.json"), cikti = join(gecici, "cikti.json");
  writeFileSync(giris, JSON.stringify(kaset));
  return new Promise((bitti) => {
    const s = spawn(process.execPath, [TEKRAR, klasor, giris, cikti, String(tohum)], { env: TEMIZ_ORTAM, cwd: gecici, stdio: ["ignore", "ignore", "pipe"], timeout: 60000, killSignal: "SIGKILL" });
    let yazi = "";
    s.stderr.on("data", (d) => void (yazi = (yazi + d).slice(-20000)));
    s.on("close", (kod, isaret) => {
      const tamam = kod === 0 && existsSync(cikti);
      const cokme = isaret ? "60 saniyede bitmedi" : (yazi.match(/^\w*Error: .*/m)?.[0] || "çalışmadı").slice(0, 300);
      const sonuc = tamam ? JSON.parse(readFileSync(cikti, "utf8")) : { cokme, hatalar: [], mesajlar: [], etkiler: [] };
      rmSync(gecici, { recursive: true, force: true });
      bitti(sonuc);
    });
  });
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

/** Sağlam verideki davranış: örnek kayıtla açılan ekranların tamamı. Onarım bunların bir harfini bile değiştirmemeli. */
const EKRANLAR = ["/panel", "/kuyruk", "/is a1", "/is a3", "/gecmis", "/kayit g0", "/kayit g1", "/onaylar", "/videolar", "/istatistik", "/bakiye", "/podlar", "/rapor", "/takvim", "/ayarlar", "/video_ayar", "/otofabrika", "/dizi", "/film", "/oylar", "/yardim"];
export const ekranlariCek = async (klasor) =>
  Object.fromEntries(await yanYana(EKRANLAR, async (dokun) => {
    const s = await oynat(klasor, ornekKaset({ dokun }));
    return [dokun, { mesajlar: s.mesajlar, hata: s.cokme || s.hatalar[0]?.mesaj || "" }];
  }));

/** Yamalı bot kaseti hatasız oynatıyor ve eskiden yaptığı her işi yapıyor mu? Sorunsuzsa "". */
async function hataKaldiMi(klasor, kaset, tohumlar, once) {
  for (const s of await yanYana(tohumlar, (t) => oynat(klasor, kaset, t))) {
    if (s.cokme) return `Yamadan sonra bot açılmıyor: ${s.cokme}`;
    if (s.hatalar.length) return `Yamadan sonra hata sürüyor: ${s.hatalar[0].ad}: ${s.hatalar[0].mesaj}${izi(s.hatalar[0].yigin)[0] ? ` (${izi(s.hatalar[0].yigin)[0].dosya}:${izi(s.hatalar[0].yigin)[0].satir})` : ""}`;
    const bozuk = s.mesajlar.find((m) => m.kusur || /^Hata:/.test(m.metin));
    if (bozuk) return `Yamadan sonra ekran bozuk: ${bozuk.kusur || "hata mesajı"}`;
    if (!s.mesajlar.length && once.mesajlar.length) return "Yamadan sonra Mert hiç yanıt almıyor";
    const eksik = eksikIs(once.etkiler, s.etkiler);
    if (eksik.length) return `Yama botun yaptığı bir işi atlıyor: ${eksik.slice(0, 3).join(", ")}`;
  }
  return "";
}

/**
 * sor(mesajlar) → { metin } ya da { hata }: yapay zekâ. testler(yeniDosyalar) → "" ya da neden: bütün testler.
 * Dönen: { durum: "onarildi" | "birakildi" | "ertele", not, yeni, denemeler }.
 */
export async function hataOnar({ dosyalar, kaset, sor, testler }) {
  const denemeler = [];
  return kopyada(dosyalar, async (klasor) => {
    let once, tohum;
    for (tohum of [1, 2, 3, 4, 5]) {
      once = await oynat(klasor, kaset, tohum);
      if (once.hatalar.some((h) => ayniHata(h, kaset.hata))) break;
      once = null;
    }
    if (!once) return { durum: "birakildi", not: "Hatayı yeniden kuramadım, bu yüzden koda dokunmadım.", denemeler };
    const hata = once.hatalar.find((h) => ayniHata(h, kaset.hata));
    if (!izi(hata.yigin).length) return { durum: "birakildi", not: "Hatanın kodun neresinde çıktığını bulamadım.", denemeler };
    const saglam = await ekranlariCek(klasor);
    for (let i = 0; i < DENEME_HAKKI; i++) {
      const { metin, hata: susan, model } = await sor(hataIstemi({ hata, kaset, dosyalar, once: denemeler }));
      if (!metin) return { durum: "ertele", not: susan, denemeler };
      const neden = await (async () => {
        const g = kapidanGecir(dosyalar, yamaOku(metin));
        if (g.hata) return g.hata;
        return kopyada({ ...dosyalar, ...g.yeni }, async (yamali) => {
          const kaldi = await hataKaldiMi(yamali, kaset, [...new Set([tohum, 1, 2, 3])], once);
          if (kaldi) return kaldi;
          const simdi = await ekranlariCek(yamali);
          const bozulan = EKRANLAR.find((e) => !saglam[e].hata && JSON.stringify(simdi[e]) !== JSON.stringify(saglam[e])); // zaten bozuk açılan ekran değişmeli
          if (bozulan) return `Yama sağlam veriyle açılan ${bozulan} ekranını değiştirdi`;
          return (await testler(g.yeni)) || { yeni: g.yeni };
        });
      })();
      if (neden.yeni) return { durum: "onarildi", not: aciklama(metin), yeni: neden.yeni, model, denemeler };
      denemeler.push({ yama: metin, neden, model });
    }
    return { durum: "birakildi", not: "Üç denemede de bütün denemelerden geçen bir çözüm bulamadım.", denemeler };
  });
}

/** Yapay zekânın tek cümlelik açıklaması. */
export const aciklama = (metin) => (String(metin).match(/NEDEN:\s*(.+)/)?.[1] || "").replace(/[*`_<>]/g, "").trim().slice(0, 200);

/** Yamayı depodaki bota yazıp bütün testleri çalıştırır. Geçerse "" döner ve yama depoda kalır; geçmezse (ya da geriAl) dosyalar eski hâline döner. */
export function testEt(depo, yeni, { geriAl = false } = {}) {
  const klasor = join(depo, "video/telegram");
  const eski = Object.fromEntries(Object.keys(yeni).map((ad) => [ad, readFileSync(join(klasor, ad), "utf8")]));
  for (const [ad, kod] of Object.entries(yeni)) writeFileSync(join(klasor, ad), kod);
  const liste = readdirSync(join(depo, "tests")).filter((f) => f.endsWith(".test.mjs") && !f.startsWith("onarici")).map((f) => join("tests", f)); // onarıcının kendi denemesi: yama ona dokunamaz
  const s = spawnSync(process.execPath, ["--test", ...liste], { cwd: depo, env: TEMIZ_ORTAM, encoding: "utf8", timeout: 300000, maxBuffer: 1 << 26 });
  if (s.status !== 0 || geriAl) for (const [ad, kod] of Object.entries(eski)) writeFileSync(join(klasor, ad), kod);
  if (s.status === 0) return "";
  const kalan = [...s.stdout.matchAll(/^\s*(?:not ok \d+ - |✖ )(.+)/gm)].map((m) => m[1].replace(/\s*\(.*ms\)$/, "")).filter((t) => !t.endsWith(".mjs"));
  return `Testlerden geçmedi: ${[...new Set(kalan)].slice(0, 3).join("; ") || "test çalışmadı"}`;
}
