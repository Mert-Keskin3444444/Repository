// Yayın korumasının canlıdaki tatbikatı: yardım ekranı bilerek bozulmuş sürüm yayınlanır, koruma onu görüp önceki sürüme dönmeli.
// Dönemezse sağlam kod hemen yeniden yayınlanır. Yalnız elle başlatılır: bot_onarim.yml → "tatbikat".
import { spawnSync } from "node:child_process";
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { uc } from "./ortak.mjs";

const KLASOR = process.env.DEPO ? `${process.env.DEPO}video/telegram/` : fileURLToPath(new URL("../../video/telegram/", import.meta.url));
function yayinla(surum) {
  const r = spawnSync(process.execPath, [fileURLToPath(new URL("./yayinla.mjs", import.meta.url))], { env: { ...process.env, GITHUB_SHA: surum }, encoding: "utf8", stdio: ["ignore", "pipe", "inherit"] });
  console.log(r.stdout.replace(/^::error::/gm, "")); // tatbikatta kırık görülmesi beklenir
  return r.stdout;
}
const oku = (yol) => uc(yol).then((r) => r.json()).catch(() => ({}));

const { uretiyor } = await oku("/onarim/durum");
if (uretiyor !== false) {
  console.log("Video üretiliyor ya da bot okunamadı, tatbikat yapılmadı.");
  process.exit(0);
}
const once = await oku("/onarim/deneme");
const DOSYA = `${KLASOR}panel.js`, saglam = readFileSync(DOSYA, "utf8");
const bozuk = saglam.replace('case "/yardim":', '$&\n      throw new TypeError("tatbikat");');
writeFileSync(DOSYA, bozuk);
// Yazımı bozuk dosyayı Cloudflare zaten almaz: o zaman koruma denenmiş olmaz.
const denenir = bozuk !== saglam && spawnSync(process.execPath, ["--check", DOSYA], { stdio: "inherit" }).status === 0;
const cikti = denenir ? yayinla("tatbikat") : "";
writeFileSync(DOSYA, saglam);
if (!denenir) {
  console.log("::error::Yardım ekranı bozulamadı, tatbikat yapılmadı. Canlı bota dokunulmadı.");
  process.exit(1);
}

const sonra = await oku("/onarim/deneme"), ekran = await oku("/onarim/deneme?ekran=/yardim");
const saglamda = sonra.surum === once.surum && ekran.hata === "";
if (saglamda && /canlıda kırık:[\s\S]*yardim/.test(cikti)) console.log("Tatbikat başarılı: bozuk sürüm canlıda görüldü, önceki sürüme dönüldü, yardım ekranı açılıyor.");
else if (saglamda) {
  console.log("::error::Tatbikat sayılmaz: bozuk sürüm canlıda hiç görülmedi. Canlı bot sağlam.");
  process.exit(1);
} else {
  console.log("::error::Koruma çalışmadı, sağlam sürüm yeniden yayınlanıyor.");
  yayinla(once.surum || "tatbikat-sonrasi");
  process.exit(1);
}
