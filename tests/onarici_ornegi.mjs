// Onarıcı denemelerinin ortak bozuk ekranı.
import { fileURLToPath } from "node:url";
import { komutlar } from "../tools/onarim/gelistir.mjs";
import { islevler } from "../tools/onarim/kaynak.mjs";
import { dosyalariOku } from "../tools/onarim/is.mjs";

export const saglam = dosyalariOku(fileURLToPath(new URL("../video/telegram", import.meta.url)));
// Bozuk satır kuyruk ekranını açan işlevin başına konur: ekranın kodu değişse de deneme geçerli kalır.
export const [DOSYA, ISLEV] = komutlar(saglam).find((k) => k.startsWith("/kuyruk →")).split("→ ")[1].split(":");
export const BASLIK = saglam[DOSYA].split("\n")[islevler(saglam)[DOSYA].find((x) => x.ad === ISLEV).satir - 1];
export const o = BASLIK.match(/\((\w+)/)[1];
export const BOZUK = `  const sesler = (await ${o}.a.kuyrukOku(${o}.env)).map((k) => k.seslendirmeler.length);`;
export const DUZGUN = `  const sesler = (await ${o}.a.kuyrukOku(${o}.env)).map((k) => k.seslendirmeler?.length || 0);`;
export const boz = (kod, satir = BOZUK) => kod.replace(BASLIK, () => `${BASLIK}\n${satir}`);
export const yama = (bul, koy, ek = "") => `NEDEN: Sesi yazılmamış iş kuyruk ekranını kapatıyordu.\nDOSYA: ${DOSYA}\n<<<<<<< BUL\n${bul}\n=======\n${koy}\n>>>>>>> KOY\n${ek}`;
