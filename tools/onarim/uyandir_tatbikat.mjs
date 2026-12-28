// Uyandırmanın canlıdaki tatbikatı: bot bilerek kapatılır; dış nöbetçi bunu görüp bot_uyandir.yml'yi çağırmalı, o da önceki sürüme dönmeli.
// 12 dakikada dönmezse sağlam sürüm buradan geri konur. Yalnız elle başlatılır: bot_uyandir.yml → "uyandir_tatbikat". Mert'e nöbetçinin
// "BOT KAPANDI" ve "BOT UYANDI" mesajları gider; bu arada yazdıklarını Telegram bekletir. Mert botu kullanırken başlamaz: önce 20 dakikalık
// sessizlik beklenir. İş 40 dakikada kesildiği için :13, :28, :43 ya da :58'de başlat, yoksa sessizlik kapatma dakikasına yetişmez.
import { spawn, spawnSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { ADRES, ortamda, uc, WRANGLER, YAYIN_DEGERLERI } from "./ortak.mjs";
import { sirDurumu, YEDEK_ANAHTAR } from "./sir.mjs";
import { surumler } from "./uyandir.mjs";

const KLASOR = fileURLToPath(new URL("../../video/telegram/", import.meta.url));
const EN_COK_MS = Number(ortamda("EN_COK_MS") || 12 * 60000);
const SESSIZ_MS = Number(ortamda("SESSIZ_MS") || 20 * 60000), IZLEME_EN_COK_MS = Number(ortamda("IZLEME_MS") || 25 * 60000);
const bekle = (ms) => new Promise((r) => setTimeout(r, ortamda("ARA_MS") ? Number(ortamda("ARA_MS")) : ms));
const wrangler = (...a) => spawnSync(WRANGLER[0], [...WRANGLER.slice(1), ...a], { cwd: KLASOR, encoding: "utf8" });
const oku = (yol) => uc(yol).then((r) => r.json()).catch(() => ({}));
const kod = () => uc("/saglik").then((r) => r.status).catch(() => 0);
let kayit = null;
const kaydiKapat = () => {
  if (kayit?.pid && kayit.exitCode === null) process.kill(-kayit.pid);
  kayit = null;
};
process.on("exit", kaydiKapat);
const birak = (neden) => {
  console.log(`::error::${neden}`);
  process.exit(1);
};

const uretimeBak = async () => (await oku("/onarim/durum")).uretiyor === false || birak("Video üretiliyor ya da bot okunamadı, tatbikat yapılmadı.");

// Okunamayan kaydın hatası da yazılmaz: içinde Mert'in mesajı olabilir.
const olayOku = (yazi) => {
  try {
    return JSON.parse(yazi.slice(yazi.search(/^\{/m))).event || {};
  } catch {
    return {};
  }
};

/**
 * Bot 20 dakika kullanılmayana kadar bekler. Gelen istekler canlı kayıttan sayılır, içerikleri günlüğe yazılmaz. Kaydın kopmadığı,
 * kendi yolladığımız ve botun geri çevirdiği istek orada görülerek anlaşılır.
 */
async function sessizlikBekle() {
  kayit = spawn(WRANGLER[0], [...WRANGLER.slice(1), "tail", "--format", "json", "--method", "POST"], { cwd: KLASOR, stdio: ["ignore", "pipe", "ignore"], detached: true });
  const izlemeBasi = Date.now();
  let kalan = "", yoklama = 0, sessizlikBasi = 0;
  kayit.on("error", () => {});
  kayit.stdout.setEncoding("utf8").on("data", (x) => {
    const olaylar = (kalan + x).split(/(?<=^\})\n/m);
    kalan = olaylar.pop();
    for (const olay of olaylar) {
      const { request, response } = olayOku(olay);
      const { host, pathname: yol } = new URL(request?.url || "yok:");
      if (host !== new URL(ADRES).host) continue; // botun kendi nesnelerine yazdığı istek (https://yazar/, https://ortak/) 15 dakikada bir gelir
      if (yol === "/tatbikat_izleme") {
        yoklama = Date.now();
        sessizlikBasi ||= yoklama;
      } else if (!yol.startsWith("/onarim/") && response?.status !== 401) sessizlikBasi = Date.now();
    }
  });
  for (;;) {
    await fetch(`${ADRES}/tatbikat_izleme`, { method: "POST" }).catch(() => {});
    await bekle(15000);
    const simdi = Date.now(), izleniyor = simdi - yoklama < 60000;
    // Bot turunu :00, :15, :30, :45'te yapar: kapalı geçen dakikalar iki turun arasına sığsın.
    const sirasi = ortamda("ARA_MS") || [5, 6].includes(new Date().getUTCMinutes() % 15);
    if (sirasi && izleniyor && simdi - sessizlikBasi >= SESSIZ_MS) return kaydiKapat();
    if (simdi - izlemeBasi > IZLEME_EN_COK_MS) birak(izleniyor ? "Bot şu an kullanılıyor, tatbikat yapılmadı." : "Bota gelen istekler izlenemedi, tatbikat yapılmadı.");
  }
}

await uretimeBak();
const { dis_nobet } = await oku("/saglik");
if (dis_nobet !== new Date().toISOString().slice(0, 10)) birak("Dış nöbetçi bugün bota uğramamış, tatbikat yapılmadı.");
const sir = await sirDurumu();
if (!sir?.yedek.TELEGRAM_BOT_TOKEN || sir.eksik.length) birak("Gizli değerlerin yedeği açılamadı ya da eksik, tatbikat yapılmadı.");
console.log(`Mühürlü yedek açılıyor: ${Object.keys(sir.yedek).length} gizli değer tam.`);
await sessizlikBekle();
await uretimeBak();
const [saglam] = surumler(); // beklerken yeni sürüm yayınlanmış olabilir
const { surum } = await oku("/onarim/deneme");
if (!saglam) birak("Canlıdaki sürüm okunamadı, tatbikat yapılmadı.");
console.log("Bot 20 dakikadır kullanılmıyor, video üretilmiyor: kapatılıyor.");

const GIRIS = `${KLASOR}giris.js`, asil = readFileSync(GIRIS, "utf8");
const kapali = asil
  .replace("export default bot;", 'const kapat = () => { throw new Error("tatbikat"); };\nexport default { fetch: kapat, scheduled: kapat };')
  .replace(/^( {2}(?:async )?(?:kimlik|tur)\(\) \{)$/gm, "$1\n    kapat();");
if ((kapali.match(/kapat\(\);/g) || []).length !== 2) birak("Giriş dosyası beklenen biçimde değil, tatbikat yapılmadı.");
writeFileSync(GIRIS, kapali);
const yayin = wrangler("deploy", ...YAYIN_DEGERLERI("tatbikat", YEDEK_ANAHTAR));
writeFileSync(GIRIS, asil);
if (yayin.status !== 0) birak("Kapalı sürüm yayınlanamadı, canlı bota dokunulmadı.");

const bas = Date.now();
const sure = () => Math.round((Date.now() - bas) / 1000);
let goruldu = false, son = 0;
while (Date.now() - bas < EN_COK_MS) {
  son = await kod();
  if (son === 500 && !goruldu) console.log(`${sure()} sn: bot kapandı.`);
  goruldu ||= son === 500;
  if (goruldu && son === 200) break;
  if (!goruldu && sure() > 90) break;
  await bekle(5000);
}
if (!goruldu || son !== 200) {
  const geri = wrangler("rollback", saglam, "--yes", "--message", "Tatbikat bitti: sağlam sürüm geri kondu");
  birak(`${goruldu ? "Bot 12 dakikada uyanmadı" : "Bot hiç kapanmadı, tatbikat sayılmaz"}; sağlam sürüm ${geri.status === 0 ? "buradan geri kondu" : "GERİ KONAMADI"}.`);
}
const sonra = await oku("/onarim/deneme");
if (sonra.surum !== surum) birak(`Bot açıldı ama başka bir sürümle: ${sonra.surum || "?"}.`);
console.log(`Tatbikat başarılı: bot ${sure()} saniye kapalı kaldı, dışarıdan uyandırıldı, önceki sürüm çalışıyor.`);
