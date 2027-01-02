// Onarıcı denemelerinin ortak bozuk ekranı.
import { fileURLToPath } from "node:url";
import { komutlar } from "../tools/onarim/gelistir.mjs";
import { islevler } from "../tools/onarim/kaynak.mjs";
import { dosyalariOku, hataOnar, kopyada, oynat } from "../tools/onarim/is.mjs";
import { ornekKaset } from "../tools/onarim/ornek.mjs";

export const saglam = dosyalariOku(fileURLToPath(new URL("../video/telegram", import.meta.url)));
// Bozuk satır kuyruk ekranını açan işlevin başına konur: ekranın kodu değişse de deneme geçerli kalır.
export const [DOSYA, ISLEV] = komutlar(saglam).find((k) => k.startsWith("/kuyruk →")).split("→ ")[1].split(":");
export const BASLIK = saglam[DOSYA].split("\n")[islevler(saglam)[DOSYA].find((x) => x.ad === ISLEV).satir - 1];
export const o = BASLIK.match(/\((\w+)/)[1];
export const BOZUK = `  const sesler = (await ${o}.a.kuyrukOku(${o}.env)).map((k) => k.seslendirmeler.length);`;
export const DUZGUN = `  const sesler = (await ${o}.a.kuyrukOku(${o}.env)).map((k) => k.seslendirmeler?.length || 0);`;
export const boz = (kod, satir = BOZUK) => kod.replace(BASLIK, () => `${BASLIK}\n${satir}`);
export const yama = (bul, koy, ek = "") => `NEDEN: Sesi yazılmamış iş kuyruk ekranını kapatıyordu.\nDOSYA: ${DOSYA}\n<<<<<<< BUL\n${bul}\n=======\n${koy}\n>>>>>>> KOY\n${ek}`;

/** Onarır; yapay zekâ sırayla verilen yanıtları yazar, bitince susar. */
export async function onar({ dosyalar, kaset }, yanitlar = [], testler = async () => "") {
  const sorulan = [];
  const s = await hataOnar({ dosyalar, kaset, testler, sor: async (m) => (sorulan.push(m.map((x) => x.content).join("\n")), yanitlar.length ? { metin: yanitlar.shift(), model: "deneme" } : { hata: "hakkı bitti" }) });
  return { ...s, sorulan };
}
/** Kuyruk ekranına bozuk satır konmuş bot. */
export async function bozukEkran(...satirlar) {
  const dosyalar = { ...saglam, [DOSYA]: boz(saglam[DOSYA], satirlar.join("\n")) }, kaset = ornekKaset({ dokun: "/kuyruk" });
  return { dosyalar, kaset: { ...kaset, hata: await kopyada(dosyalar, async (k) => (await oynat(k, kaset)).hatalar[0]) } };
}
export const ekran = (dosyalar, kaset) => kopyada(dosyalar, async (k) => (await oynat(k, kaset)).mesajlar);
