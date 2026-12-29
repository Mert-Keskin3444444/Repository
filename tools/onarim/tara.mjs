// Boş vakitte hata arama: botun bütün ekranları gerçekte görülen eksiklerle açılır (eski kayıtta olmayan alan, boş liste, YouTube'un hata yanıtı).
// Her turda başka bir dilim denenir; birkaç günde hepsi döner. Yapay zekâ harcamaz.
import { createHash } from "node:crypto";
import { fileURLToPath } from "node:url";
import { dosyalariOku, kopyada, oynat, yanYana } from "./is.mjs";
import { ornekDis, ornekKaset, ornekKayit } from "./ornek.mjs";

const DILIM = Number(process.env.TARAMA_BOYU || 320);
const ZORUNLU = new Set(["id", "ts", "videoId", "durum"]); // bunlarsız kayıt hiç yazılmaz
const HARF = "3 < 5 & <b>x</b> \"y\"";
// Para harcatan, silen ve yapay zekâya yazdıran komutlar taranmaz: hepsi sahte dünyada çalışır ama sonuçları bir şey öğretmez.
const ATLA = /uret_baslat|hepsinikapat|kapat |\/ac |sil|olustur|onay_pod|uret_|onizle|secim_|dizi_yaz|dizi_yeni|dizi_bolum|asistan|trend|film_kur|yukle|yayinla|yeni_pod|konusma|devam|senaryo|yorumlar/;

function eksikler() {
  const liste = [];
  for (const [ad, deger] of Object.entries(ornekKayit())) {
    if (!Array.isArray(deger)) continue;
    liste.push([`${ad} boş`, { kv: { [ad]: [] } }], [`${ad} yok`, { kv: { [ad]: null } }]);
    for (const alan of new Set(deger.flatMap(Object.keys))) {
      if (ZORUNLU.has(alan)) continue;
      const degis = (f) => ({ kv: { [ad]: deger.map((x, i) => (i ? x : f({ ...x }))) } });
      liste.push([`${ad}.${alan} yok`, degis((x) => (delete x[alan], x))]);
      if (typeof deger[0][alan] === "string") liste.push([`${ad}.${alan} işaretli yazı`, degis((x) => ({ ...x, [alan]: HARF }))]);
    }
  }
  for (const x of ornekDis().filter((y) => y.metot === "GET" && y.url.includes("googleapis.com/youtube"))) {
    const ad = x.url.split("/").pop(), govde = JSON.parse(x.govde);
    const degis = (g) => ({ dis: Array(6).fill({ ...x, govde: JSON.stringify(g) }) });
    liste.push([`${ad} hata`, degis({ error: { code: 403, message: "quotaExceeded" } })], [`${ad} boş`, degis({ items: [] })], [`${ad} liste yok`, degis({})]);
    const alt = (o, yol = []) => (o && typeof o === "object" && !Array.isArray(o) ? Object.keys(o).flatMap((k) => [[...yol, k], ...alt(o[k], [...yol, k])]) : []);
    for (const yol of alt(govde.items[0])) {
      if (yol.length === 1 && yol[0] === "id") continue;
      const kopya = structuredClone(govde);
      delete yol.slice(0, -1).reduce((o, k) => o[k], kopya.items[0])[yol.at(-1)];
      liste.push([`${ad}.${yol.join(".")} yok`, degis(kopya)]);
    }
  }
  return liste;
}

/** Sağlam kayıtla erişilebilen ekranlar. */
async function ekranlar(klasor) {
  const gorulen = new Set(["/panel", "/ayarlar", "/istatistik", "/yardim", "/gecmis", "/kuyruk", "/videolar", "/onaylar", "/rapor", "/sistem", "/onarim"]);
  for (let yeni = [...gorulen]; yeni.length && gorulen.size <= 90; ) {
    const acilan = await yanYana(yeni, (dokun) => oynat(klasor, ornekKaset({ dokun })));
    yeni = [...new Set(acilan.flatMap((s) => s.mesajlar).flatMap((m) => m.tuslar).map((t) => t.komut))].filter((k) => k.startsWith("/") && !ATLA.test(k) && !gorulen.has(k));
    for (const k of yeni) gorulen.add(k);
  }
  return [...gorulen];
}

/** tur: kaçıncı tarama. bilinen: defterdeki imzalar. secilen: yalnız bu ekranlar. Dönen: { imza, yer, tara, kaset } ya da null. */
export async function hataAra(dosyalar, tur, bilinen = [], secilen = null) {
  return kopyada(dosyalar, async (klasor) => {
    const komutlar = secilen || (await ekranlar(klasor)), eksik = eksikler();
    const hepsi = komutlar.flatMap((dokun) => eksik.map(([ad, ek]) => ({ dokun, ad, ek, sira: createHash("sha1").update(dokun + ad).digest("hex") }))).sort((a, b) => (a.sira < b.sira ? -1 : 1));
    const bas = (tur * DILIM) % hepsi.length;
    const dilim = [...hepsi, ...hepsi].slice(bas, bas + DILIM);
    let bulunan = null;
    await yanYana(dilim, async (x) => {
      if (bulunan) return;
      const kaset = { ...ornekKaset({ dokun: x.dokun }, x.ek), tara: true };
      const hata = (await oynat(klasor, kaset)).hatalar.find((h) => h.imza && !bilinen.includes(h.imza));
      if (hata) bulunan ||= { imza: hata.imza, yer: `${x.dokun.split(" ")[0]} (${x.ad})`, tara: { dokun: x.dokun, ad: x.ad }, kaset: { ...kaset, hata } };
    });
    return bulunan;
  });
}

/** Daha önce bulunan hatanın kaseti yeniden kurulur; hata artık çıkmıyorsa null. */
export async function yenidenBul(dosyalar, { dokun, ad }) {
  const ek = eksikler().find(([x]) => x === ad)?.[1];
  if (!ek) return null;
  const kaset = { ...ornekKaset({ dokun }, ek), tara: true };
  const hata = (await kopyada(dosyalar, (klasor) => oynat(klasor, kaset))).hatalar.find((h) => h.imza);
  return hata ? { ...kaset, hata } : null;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const dosyalar = dosyalariOku(process.argv[3] || fileURLToPath(new URL("../../video/telegram", import.meta.url)));
  const b = await hataAra(dosyalar, Number(process.argv[2] || 0), process.argv[4]?.split(",") || []);
  console.log(b ? `${b.imza} ${b.yer}: ${b.kaset.hata.ad}: ${b.kaset.hata.mesaj} @ ${b.kaset.hata.islev}` : "yeni hata yok");
}
