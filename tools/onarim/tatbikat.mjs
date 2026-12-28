// Yayın korumasının canlıdaki tatbikatı: yardım ekranı bilerek bozulmuş sürüm yayınlanır, koruma onu görüp önceki sürüme dönmeli.
// Dönemezse sağlam kod hemen yeniden yayınlanır. Yalnız elle başlatılır: bot_onarim.yml → "tatbikat".
import { spawnSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { islevler, komutlar } from "./gelistir.mjs";
import { dosyalariOku } from "./is.mjs";
import { uc } from "./ortak.mjs";

const KLASOR = process.env.DEPO ? `${process.env.DEPO}video/telegram/` : fileURLToPath(new URL("../../video/telegram/", import.meta.url));
const yayinla = (surum) => spawnSync(process.execPath, [fileURLToPath(new URL("./yayinla.mjs", import.meta.url))], { env: { ...process.env, GITHUB_SHA: surum }, stdio: "inherit" }).status === 0;
const oku = (yol) => uc(yol).then((r) => r.json()).catch(() => ({}));

const { uretiyor } = await oku("/onarim/durum");
if (uretiyor !== false) {
  console.log("Video üretiliyor ya da bot okunamadı, tatbikat yapılmadı.");
  process.exit(0);
}
const once = await oku("/onarim/deneme");
const dosyalar = dosyalariOku(KLASOR);
const [dosya, islev] = komutlar(dosyalar).find((k) => k.startsWith("/yardim →")).split("→ ")[1].split(":");
const satirlar = dosyalar[dosya].split("\n");
satirlar.splice(islevler(dosyalar)[dosya].find((x) => x.ad === islev).satir, 0, '  throw new TypeError("tatbikat");');
writeFileSync(KLASOR + dosya, satirlar.join("\n"));
const yayinda = yayinla("tatbikat");
writeFileSync(KLASOR + dosya, dosyalar[dosya]);

const sonra = await oku("/onarim/deneme"), ekran = await oku("/onarim/deneme?ekran=/yardim");
if (!yayinda && sonra.surum === once.surum && ekran.hata === "") console.log("Tatbikat başarılı: bozuk sürüm canlıda görüldü, önceki sürüme dönüldü, yardım ekranı açılıyor.");
else {
  console.log("::error::Koruma çalışmadı, sağlam sürüm yeniden yayınlanıyor.");
  yayinla(once.surum || "tatbikat-sonrasi");
  process.exit(1);
}
