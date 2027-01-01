// Botu yayınlar, canlıda dener, bozuksa önceki sürüme döner. deploy-worker.yml çalıştırır: node tools/onarim/yayinla.mjs
// Günlüğü herkese açıktır: anahtar, hesap ve sohbet metni yazılmaz.
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { uc, WRANGLER, YAYIN_DEGERLERI } from "./ortak.mjs";
import { YEDEK_ANAHTAR } from "./sir.mjs";

const KLASOR = fileURLToPath(new URL("../../video/telegram/", import.meta.url));
const ARA_MS = Number(process.env.ARA_MS || 4000);
const SURUM = process.env.GITHUB_SHA || "";
const bekle = () => new Promise((r) => setTimeout(r, ARA_MS));
const yaz = (cikti) => console.log(cikti.replace(/[^\s"(]+@[^\s")]+/g, "***")); // wrangler yayını yapanın e-postasını da basıyor

function wrangler(...ek) {
  const r = spawnSync(WRANGLER[0], [...WRANGLER.slice(1), ...ek], { cwd: KLASOR, encoding: "utf8", stdio: ["ignore", "pipe", "pipe"], maxBuffer: 32 * 1024 * 1024 });
  if (r.stderr) yaz(r.stderr);
  return { ok: r.status === 0, cikti: r.stdout || "", hata: r.stderr || "" };
}

/** Kesin yanıt verilemiyorsa null: ağ kesintisi ve dolan günlük hak yeni sürümün suçu değildir. */
async function sor(yol) {
  try {
    const r = await uc(yol);
    if (r.status >= 500) return { hata: `HTTP ${r.status}` };
    return r.ok ? await r.json().catch(() => null) : null;
  } catch {
    return null;
  }
}

/** Kırık ekranlar: { ekran: hata }. Her ekran üç kez denenir, bir kez bile açılan ekran sağlamdır. */
async function kirikEkranlar(ekranlar) {
  const kirik = {};
  for (const yol of ["/saglik", ...ekranlar.map((e) => `/onarim/deneme?ekran=${encodeURIComponent(e)}`)]) {
    for (let i = 0; i < 3; i++) {
      const d = await sor(yol);
      const ad = decodeURIComponent(yol.split("=")[1] || yol);
      delete kirik[ad];
      if (!d?.hata || (ad === "zamanlayici" && d.hata === "HTTP 503")) break; // işlemci hakkı doldu: tur, düğme gibi kısa sürmez
      kirik[ad] = d.hata;
      if (i < 2) await bekle();
    }
  }
  return kirik;
}

const onceki = (() => {
  const { cikti } = wrangler("deployments", "status", "--json");
  try {
    return JSON.parse(cikti.slice(cikti.indexOf("{"))).versions.find((v) => v.percentage === 100)?.version_id || "";
  } catch {
    return "";
  }
})();
console.log(onceki ? `Canlıdaki sürüm: ${onceki}` : "::warning::Canlıdaki sürüm okunamadı; bozulursa bir önceki yüklemeye dönülür.");
const eskiListe = (await sor("/onarim/deneme"))?.ekranlar;
const zatenKirik = eskiListe ? await kirikEkranlar(eskiListe) : {};
if (Object.keys(zatenKirik).length) console.log("Yayından önce de kırık olan ekranlar:", zatenKirik);

// Cloudflare yeni sürümü bir kez açar, açılış 1 saniyeyi aşarsa almaz (10021). Ölçü makineden makineye iki kat oynuyor: 1 Ocak 2027'de 555 ms'lik sürümden sonraki
// reddedildi, aynısı ikinci denemede geçti. Yalnız bu hata yeniden denenir, ötekiler (bozuk kod, yetki) hemen düşer.
const ACILIS_UZUN = /\b10021\b|startup exceeded CPU/i, ACILIS_UYARI_MS = 700;
let yayin;
for (let i = 1; i <= 3; i++) {
  yayin = wrangler("deploy", ...YAYIN_DEGERLERI(SURUM, YEDEK_ANAHTAR));
  yaz(yayin.cikti);
  if (yayin.ok || i === 3 || !ACILIS_UZUN.test(yayin.hata + yayin.cikti)) break;
  console.log(`::warning::Botun açılışı Cloudflare'in süre sınırını aştı, ${i + 1}. kez deneniyor.`);
  await new Promise((r) => setTimeout(r, ARA_MS * 5));
}
const acilis = Number(yayin.cikti.match(/Startup Time: (\d+) ms/)?.[1] || 0);
if (acilis > ACILIS_UYARI_MS) console.log(`::warning::Botun açılışı ${acilis} ms sürdü, sınır 1000 ms. Dosyaların en üstünde yapılan hesap azaltılmalı.`);
if (!yayin.ok) {
  console.log("::error::Cloudflare yeni sürümü kabul etmedi. Bot eski sürümle çalışıyor.");
  process.exit(1);
}

let canli = null;
for (let i = 0; i < 20 && canli?.surum !== SURUM; i++) {
  if (i) await bekle();
  canli = await sor("/onarim/deneme");
}
// 500 dönen bot hiç açılmıyordur. Yanıt hiç yoksa ağa bakılır, sürüm suçlanmaz.
let yeniKirik = canli?.hata ? { "/onarim/deneme": canli.hata } : {};
if (canli?.surum === SURUM) {
  const kirik = await kirikEkranlar(canli.ekranlar);
  yeniKirik = Object.fromEntries(Object.entries(kirik).filter(([ekran, hata]) => zatenKirik[ekran] !== hata));
} else if (!canli?.hata) console.log("::warning::Yeni sürüm canlıda görülemedi, ekranlar denenmedi.");

if (!Object.keys(yeniKirik).length) {
  if (canli?.surum === SURUM) console.log(`Canlı bot denendi, ${canli.ekranlar.length} ekran açılıyor.`);
  let saglik = null; // öteki alanlar konu ve puan taşır, herkese açık günlüğe yazılmaz
  for (let i = 0; i < 5 && !saglik?.baglanti; i++) {
    if (i) await bekle(); // yayından hemen sonra bir istek hâlâ eski sürüme düşebiliyor: yeni alan o yanıtta yoktur
    saglik = await sor("/saglik");
  }
  const { koc, baglanti, runpod, runpod_yetki } = saglik || {};
  if (koc) console.log(`Video koçu: ${koc}`);
  if (baglanti) console.log(`Bağlantılar: ${baglanti}`);
  if (runpod_yetki) console.log(`RunPod: ${runpod}, pod açıp kapatma yetkisi: ${runpod_yetki}`);
  process.exit(0);
}
console.log("::error::Yeni sürüm canlıda kırık:", yeniKirik);
const geri = wrangler("rollback", ...(onceki ? [onceki] : []), "--yes", "--message", `Otomatik geri dönüş: ${SURUM.slice(0, 7)} canlıda kırık`);
if (!geri.ok) yaz(geri.cikti);
await bekle();
const saglam = geri.ok && !(await sor("/saglik"))?.hata;
console.log(saglam ? "Önceki sürüme dönüldü, bot çalışıyor." : "::error::Önceki sürüme DÖNÜLEMEDİ, bot kırık olabilir.");
process.exit(1);
