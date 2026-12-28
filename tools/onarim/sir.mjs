// Botun gizli değerlerinin mühürlü yedeğini açar (video/telegram/sir_yedegi.js). Özel anahtar CLOUDFLARE_API_TOKEN'dan türetilir.
// Değerler günlüğe yazılmaz: depo ve günlük herkese açıktır.
import { spawnSync } from "node:child_process";
import { createDecipheriv, createECDH, createHmac } from "node:crypto";
import { fileURLToPath } from "node:url";
import { ortamda, uc, WRANGLER } from "./ortak.mjs";

const KLASOR = fileURLToPath(new URL("../../video/telegram/", import.meta.url));
const cift = createECDH("prime256v1");
cift.setPrivateKey(createHmac("sha256", ortamda("CLOUDFLARE_API_TOKEN")).update("mert-engine-sir-yedegi-v1").digest());
export const YEDEK_ANAHTAR = cift.getPublicKey("base64");

export function yedegiAc({ gonderen, iv, v }) {
  const veri = Buffer.from(v, "base64");
  const c = createDecipheriv("aes-256-gcm", cift.computeSecret(Buffer.from(gonderen, "base64")), Buffer.from(iv, "base64"));
  c.setAuthTag(veri.subarray(-16));
  return JSON.parse(Buffer.concat([c.update(veri.subarray(0, -16)), c.final()]).toString());
}

const wrangler = (ek, input) => spawnSync(WRANGLER[0], [...WRANGLER.slice(1), "secret", ...ek], { cwd: KLASOR, encoding: "utf8", input });

/** { yedek: yedekteki değerler, eksik: canlı botta bulunmayanların adları }; yedek ya da liste okunamazsa null. */
export async function sirDurumu() {
  try {
    const yedek = yedegiAc(await (await uc("/onarim/sir")).json());
    const { stdout } = wrangler(["list"]);
    const canli = JSON.parse(stdout.slice(stdout.indexOf("["))).map((x) => x.name);
    return { yedek, eksik: Object.keys(yedek).filter((ad) => !canli.includes(ad)) };
  } catch {
    return null;
  }
}

/** Yeniden kurulan bota eksik gizli değerlerini geri verir; canlıda duranlara dokunmaz. */
export async function sirlariGeriKoy() {
  const d = await sirDurumu();
  if (!d) return console.log("::error::Gizli değerlerin yedeği okunamadı."), false;
  if (!d.eksik.length) return true;
  const s = wrangler(["bulk"], JSON.stringify(Object.fromEntries(d.eksik.map((ad) => [ad, d.yedek[ad]]))));
  console.log(s.status === 0 ? `${d.eksik.length} gizli değer yedekten geri kondu.` : "::error::Gizli değerler geri konamadı.");
  return s.status === 0;
}
