// Uyandırmanın canlıdaki tatbikatı: bot bilerek kapatılır; dış nöbetçi bunu görüp bot_uyandir.yml'yi çağırmalı, o da önceki sürüme dönmeli.
// 12 dakikada dönmezse sağlam sürüm buradan geri konur. Yalnız elle başlatılır: bot_uyandir.yml → "uyandir_tatbikat". Mert'e nöbetçinin
// "BOT KAPANDI" ve "BOT UYANDI" mesajları gider; bu arada yazdıklarını Telegram bekletir.
import { spawnSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { ortamda, uc, WRANGLER, YAYIN_DEGERLERI } from "./ortak.mjs";
import { sirDurumu, YEDEK_ANAHTAR } from "./sir.mjs";
import { surumler } from "./uyandir.mjs";

const KLASOR = fileURLToPath(new URL("../../video/telegram/", import.meta.url));
const EN_COK_MS = Number(ortamda("EN_COK_MS") || 12 * 60000);
const bekle = (ms) => new Promise((r) => setTimeout(r, ortamda("ARA_MS") ? Number(ortamda("ARA_MS")) : ms));
const wrangler = (...a) => spawnSync(WRANGLER[0], [...WRANGLER.slice(1), ...a], { cwd: KLASOR, encoding: "utf8" });
const oku = (yol) => uc(yol).then((r) => r.json()).catch(() => ({}));
const kod = () => uc("/saglik").then((r) => r.status).catch(() => 0);
const birak = (neden) => {
  console.log(`::error::${neden}`);
  process.exit(1);
};

const { uretiyor } = await oku("/onarim/durum");
if (uretiyor !== false) birak("Video üretiliyor ya da bot okunamadı, tatbikat yapılmadı.");
const { dis_nobet } = await oku("/saglik");
if (dis_nobet !== new Date().toISOString().slice(0, 10)) birak("Dış nöbetçi bugün bota uğramamış, tatbikat yapılmadı.");
const sir = await sirDurumu();
if (!sir?.yedek.TELEGRAM_BOT_TOKEN || sir.eksik.length) birak("Gizli değerlerin yedeği açılamadı ya da eksik, tatbikat yapılmadı.");
console.log(`Mühürlü yedek açılıyor: ${Object.keys(sir.yedek).length} gizli değer tam.`);
const [saglam] = surumler();
const { surum } = await oku("/onarim/deneme");
if (!saglam) birak("Canlıdaki sürüm okunamadı, tatbikat yapılmadı.");
// Bot turunu :00, :15, :30, :45'te yapar: kapalı geçen dakikalar iki turun arasına sığsın.
if (!ortamda("ARA_MS")) while (new Date().getUTCMinutes() % 15 !== 5) await bekle(10000);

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
