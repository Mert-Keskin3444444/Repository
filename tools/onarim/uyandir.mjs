// Kapanan botu uyandırır. bot_uyandir.yml çalıştırır: dış nöbetçi (video/nobetci) çağırınca hemen, GitHub'ın kendi zamanlayıcısıyla da arada bir.
// Böylece bot da nöbetçi de, ikisi birden Cloudflare'de dursa bile, dışarıdan ayağa kaldırılır. onar.mjs de her turda önce bunu sorar.
//   açılmıyor (HTTP 500, 503)  → çalışan en yakın önceki sürüme dönülür
//   silinmiş (HTTP 404)        → daldaki kod yeniden yayınlanır, gizli değerler yedekten geri konur
//   zamanlayıcısı durmuş       → zamanlayıcı yeniden kurulur
//   nöbetçi durmuş             → nöbetçi yeniden yayınlanır
//   Cloudflare anahtarı bitiyor → bot Mert'e nasıl yenileyeceğini yazar
// Pod açmaz, para harcamaz.
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { ortamda, uc, WRANGLER, YAYIN_DEGERLERI } from "./ortak.mjs";
import { sirlariGeriKoy, YEDEK_ANAHTAR } from "./sir.mjs";

const KOK = fileURLToPath(new URL("../../", import.meta.url));
const NOBET_ESKI_MS = 100 * 60000; // botun nöbeti saatte bir tazelenir
const EN_COK_ADAY = 6;
const ANAHTAR_UYARI_GUN = 14;
const MESAJ = "Otomatik geri dönüş: canlı bot açılmıyordu";
const bekle = (ms) => new Promise((r) => setTimeout(r, ortamda("ARA_MS") ? Number(ortamda("ARA_MS")) : ms));
const wrangler = (klasor, ...a) => spawnSync(WRANGLER[0], [...WRANGLER.slice(1), ...a], { cwd: `${KOK}video/${klasor}`, encoding: "utf8", maxBuffer: 1 << 26 });

/**
 * Bot açıksa { saglik }, kapalıysa { kapali: HTTP kodu }. Ağ kesintisi, dolan günlük hak ve Cloudflare arızası botun kapanması değildir: {}.
 * Tek tük 503 yoğunlukta da çıkar, bu yüzden bütün bakışlar kapalı demelidir.
 */
async function bak(kac, ara) {
  let kapali = 0;
  for (let i = 0; i < kac; i++) {
    if (i) await bekle(ara);
    const r = await uc("/saglik").catch(() => null);
    if (r?.ok) return { saglik: await r.json().catch(() => ({})) };
    if (![404, 500, 503].includes(r?.status)) return {};
    kapali = r.status;
  }
  return { kapali };
}
const acildi = async () => Boolean((await bak(3, 5000)).saglik);

/** Yeniden eskiye, bir kez yayında kalmış sürümler; ilki şimdikidir. */
export function surumler() {
  const { stdout = "" } = wrangler("telegram", "deployments", "list", "--json");
  try {
    const liste = JSON.parse(stdout.slice(stdout.indexOf("["))).sort((a, b) => Date.parse(b.created_on) - Date.parse(a.created_on));
    return [...new Set(liste.map((d) => d.versions.find((v) => v.percentage === 100)?.version_id).filter(Boolean))];
  } catch {
    return [];
  }
}

async function oncekiSurumeDon() {
  const [simdiki, ...adaylar] = surumler();
  const don = (...ek) => wrangler("telegram", "rollback", ...ek, "--yes", "--message", MESAJ).status === 0;
  if (!simdiki) return don() && (await acildi()); // liste okunamadı: Cloudflare bir öncekini kendisi seçer
  for (const surum of adaylar.slice(0, EN_COK_ADAY)) if (don(surum) && (await acildi())) return true;
  don(simdiki);
  return false;
}

async function yenidenKur() {
  const surum = spawnSync("git", ["rev-parse", "HEAD"], { cwd: KOK, encoding: "utf8" }).stdout.trim();
  if (wrangler("telegram", "deploy", ...YAYIN_DEGERLERI(surum, YEDEK_ANAHTAR)).status !== 0 || !(await acildi())) return false;
  await sirlariGeriKoy();
  wrangler("nobetci", "deploy"); // silinen bota bağlı nöbetçi yenisini görsün
  return acildi();
}

/** Uyandırmanın da yayının da yetkisi olan Cloudflare anahtarının kalan günü: süresizse null, geçersizse 0, sorulamadıysa undefined. */
async function anahtarinGunu() {
  for (const kimin of ["user", `accounts/${ortamda("CLOUDFLARE_ACCOUNT_ID")}`]) {
    const r = await fetch(`${ortamda("CF_ADRESI") || "https://api.cloudflare.com/client/v4"}/${kimin}/tokens/verify`, { headers: { Authorization: `Bearer ${ortamda("CLOUDFLARE_API_TOKEN")}` }, signal: AbortSignal.timeout(15000) }).catch(() => null);
    if (!r || r.status === 429 || r.status >= 500) return undefined;
    const { success, result } = await r.json().catch(() => ({}));
    if (success) return result.status !== "active" ? 0 : result.expires_on ? Math.max(0, Math.floor((Date.parse(result.expires_on) - Date.now()) / 86400000)) : null;
  }
  return 0;
}

/** Bot açıksa ya da kapalı olduğundan emin olunamıyorsa true; kapalıysa uyandırmayı dener ve false döner: o turda başka iş yapılmaz. */
export async function botuUyandir() {
  const { saglik, kapali } = await bak(4, 20000);
  if (kapali) {
    console.log(`Canlı bot açılmıyor: HTTP ${kapali}.`);
    const uyandi = await (kapali === 404 ? yenidenKur() : oncekiSurumeDon());
    if (!uyandi) console.log("::error::Canlı bot uyandırılamadı.");
    else {
      console.log(kapali === 404 ? "Bot silinmişti, yeniden kuruldu ve açıldı." : "Canlı bot hata veriyordu, önceki sürüme dönüldü.");
      const yer = kapali === 404 ? "Bot silinmişti, yeniden kuruldu." : "Son sürüm açılmıyordu, çalışan önceki sürüme dönüldü.";
      await uc("/onarim/sonuc", { imza: `s${Date.now().toString(36)}`, durum: "uyandi", yeni: { ad: "surum", yer } }).catch(() => {}); // bot Mert'e yazar
    }
    return false;
  }
  if (saglik?.nobet && (ortamda("NEDEN") === "zaman" || Date.now() - Date.parse(saglik.nobet) > NOBET_ESKI_MS))
    console.log(wrangler("telegram", "triggers", "deploy").status === 0 ? "Botun zamanlayıcısı yeniden kuruldu." : "::error::Botun zamanlayıcısı kurulamadı.");
  if (saglik?.otopilot) console.log(`Otopilot: ${saglik.otopilot}`);
  const gun = (geri) => new Date(Date.now() - geri * 86400000).toISOString().slice(0, 10);
  if (saglik && "dis_nobet" in saglik && ![gun(0), gun(1)].includes(saglik.dis_nobet))
    console.log(wrangler("nobetci", "deploy").status === 0 ? "Dış nöbetçi durmuştu, yeniden yayınlandı." : "::error::Dış nöbetçi yayınlanamadı.");
  const kalan = saglik && (await anahtarinGunu());
  if (kalan !== null && kalan <= ANAHTAR_UYARI_GUN) {
    console.log(`::warning::Cloudflare anahtarı ${kalan ? `${kalan} gün sonra bitiyor` : "geçersiz"}.`);
    await uc("/onarim/anahtar", { kalan }).catch(() => {}); // bot Mert'e yazar
  }
  return true;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) console.log((await botuUyandir()) ? "Bot açık." : "Uyandırma bitti.");
