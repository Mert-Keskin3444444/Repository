// Yayından önce çalışır (wrangler.toml [build]): botun dosyalarını .paket/ klasörüne koyar, büyük listeleri koddan alıp public/veri/listeler.json'a yazar.
// Nedeni ve okunuşu: veri.js. Yalnız şu biçimdeki liste taşınır: satır başında `const AD = birKez(() => [`, sonda tek başına `]);`, içinde yalnız yazı,
// sayı, null ve dizi. Öteki listeler kodda kalır, hiçbir şey bozulmaz.
import { cpSync, mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { isDeepStrictEqual } from "node:util";

const KLASOR = fileURLToPath(new URL("./", import.meta.url));
const EN_AZ = 100_000; // bundan küçük liste kodda kalır
// Liste dosyası okunamadan bir iş başladıysa birKez boş listeyi sonsuza dek saklardı: paketteki hâli, listeler gelince bir kez yeniden kurar.
const BIR_KEZ = "export const birKez = (kur) => { let x; return () => (x ??= kur()); };";
const YENILENEN = "export const birKez = (kur) => { let x, n = -1; return () => { if (n !== nesil) { x = kur(); n = nesil; } return x; }; };";
const LISTE = /^const (\w+) = birKez\(\(\) => (\[\n[\s\S]*?\n\])\);$/gm;

/** Listenin değeri; içinde işlev ya da düzenli ifade olan, yani yazıya çevrilince değişen liste için null. */
function saf(govde) {
  try {
    const deger = new Function(`"use strict"; return ${govde};`)(), yazi = JSON.stringify(deger);
    return isDeepStrictEqual(JSON.parse(yazi), deger) ? deger : null;
  } catch {
    return null; // dosyanın başka bir adını kullanıyor
  }
}

/** Dosyanın yeni hâli; ayrılan listeler `raf`a yazılır. */
export function ayir(kaynak, raf) {
  let ayrilan = 0;
  const yeni = kaynak.replace(LISTE, (hepsi, ad, govde) => {
    const deger = Buffer.byteLength(govde) < EN_AZ ? null : saf(govde);
    if (!deger) return hepsi;
    if (raf[ad]) throw new Error(`${ad} adında iki büyük liste var, birinin adı değişmeli`);
    raf[ad] = deger;
    ayrilan++;
    return `const ${ad} = birKez(() => raftan("${ad}"));`;
  });
  return ayrilan ? `import { raftan } from "./veri.js";\n${yeni}` : kaynak;
}

/** Botun yayınlanacak dosyalarını `hedef`e, listeleri `veri`ye yazar; listelerin adlarını döner. */
export function hazirla(hedef = `${KLASOR}.paket/`, veri = `${KLASOR}public/veri/`) {
  const raf = {};
  for (const k of [hedef, veri]) {
    rmSync(k, { recursive: true, force: true });
    mkdirSync(k, { recursive: true });
  }
  for (const ad of readdirSync(KLASOR).filter((x) => x.endsWith(".js"))) {
    const kaynak = readFileSync(KLASOR + ad, "utf8"), yeni = ayir(kaynak, raf);
    if (yeni === kaynak) cpSync(KLASOR + ad, hedef + ad);
    else writeFileSync(hedef + ad, yeni);
  }
  const adlar = Object.keys(raf);
  if (adlar.length) {
    const okuyan = readFileSync(`${KLASOR}veri.js`, "utf8"), acik = okuyan.replace("const DISARIDA = false;", "const DISARIDA = true;");
    if (acik === okuyan) throw new Error("veri.js'teki DISARIDA satırı bulunamadı");
    writeFileSync(`${hedef}veri.js`, acik);
    const tembel = readFileSync(`${KLASOR}tembel.js`, "utf8"), yenilenen = tembel.replace(BIR_KEZ, YENILENEN);
    if (yenilenen === tembel) throw new Error("tembel.js'teki birKez satırı değişmiş, paket_hazirla.mjs BIR_KEZ de değişmeli");
    writeFileSync(`${hedef}tembel.js`, `import { nesil } from "./veri.js";\n${yenilenen}`);
    writeFileSync(`${veri}listeler.json`, JSON.stringify(raf));
  }
  return adlar;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) console.log(`Koddan ayrılan listeler: ${hazirla().join(", ") || "yok"}`);
