// Boş vakitte hata arama: botun bütün ekranları ve zamanlayıcısı gerçekte görülen eksiklerle çalıştırılır (eski kayıtta olmayan alan, boş liste,
// YouTube'un ya da RunPod'un hata yanıtı).
// Her turda başka bir dilim denenir; birkaç günde hepsi döner. Yapay zekâ harcamaz.
import { createHash } from "node:crypto";
import { fileURLToPath } from "node:url";
import { artArda, dosyalariOku, kopyada, oynat, yanYana } from "./is.mjs";
import { ornekDis, ornekKaset, ornekKayit } from "./ornek.mjs";

const DILIM = Number(process.env.TARAMA_BOYU || 320);
const ZORUNLU = new Set(["id", "ts", "videoId", "durum"]); // bunlarsız kayıt hiç yazılmaz
const BIRLIKTE = /^sosyal_hesap\.hesaplar\.\d\.(?:platform|ad|plan\.\w+)$/; // hesap bağlanırken hepsi birlikte yazılır; eksik hâli gerçekte olmaz, dosyası da onarıcıya kapalıdır
const HARF = "3 < 5 & <b>x</b> \"y\"";
// Para harcatan, silen ve yapay zekâya yazdıran komutlar taranmaz: hepsi sahte dünyada çalışır ama sonuçları bir şey öğretmez.
const ATLA = /uret_baslat|hepsinikapat|kapat |\/ac |sil|olustur|onay_pod|uret_|onizle|secim_|dizi_yaz|dizi_yeni|dizi_bolum|asistan|trend|film_kur|yukle|yayinla|yeni_pod|konusma|devam|senaryo|yorumlar/;

/** Kaydın bütün alanlarının yolu; liste içindeyse ilk satırınki: [["plan"], ["hesaplar"], ["hesaplar", 0, "ad"], ...] */
const yollar = (o, yol = []) =>
  Array.isArray(o) ? (o[0] && typeof o[0] === "object" ? yollar(o[0], [...yol, 0]) : []) : o && typeof o === "object" ? Object.keys(o).flatMap((k) => [[...yol, k], ...yollar(o[k], [...yol, k])]) : [];
function yolsuz(kayit, yol) {
  const kopya = structuredClone(kayit);
  delete yol.slice(0, -1).reduce((o, k) => o[k], kopya)[yol.at(-1)];
  return kopya;
}

function eksikler() {
  const liste = [];
  for (const [ad, deger] of Object.entries(ornekKayit())) {
    if (deger && typeof deger === "object" && !Array.isArray(deger)) {
      // Tek kayıt (otopilot, hesaplar, ölçüm): alanı eksik ya da içindeki listenin ilk satırı yarım kalmış.
      liste.push([`${ad} yok`, { kv: { [ad]: null } }]);
      for (const yol of yollar(deger)) if (!BIRLIKTE.test(`${ad}.${yol.join(".")}`)) liste.push([`${ad}.${yol.join(".")} yok`, { kv: { [ad]: yolsuz(deger, yol) } }]);
    }
    if (!Array.isArray(deger)) continue;
    liste.push([`${ad} boş`, { kv: { [ad]: [] } }], [`${ad} yok`, { kv: { [ad]: null } }]);
    for (const alan of new Set(deger.flatMap(Object.keys))) {
      if (ZORUNLU.has(alan)) continue;
      const degis = (f) => ({ kv: { [ad]: deger.map((x, i) => (i ? x : f({ ...x }))) } });
      liste.push([`${ad}.${alan} yok`, degis((x) => (delete x[alan], x))]);
      if (typeof deger[0][alan] === "string") liste.push([`${ad}.${alan} işaretli yazı`, degis((x) => ({ ...x, [alan]: HARF }))]);
    }
  }
  for (const x of ornekDis().filter((y) => y.metot === "GET" && y.url.includes("runpod.io"))) {
    const ad = x.url.split("/v2/")[1], govde = JSON.parse(x.govde);
    const degis = (g, durum = 200) => ({ dis: Array(6).fill({ ...x, durum, govde: typeof g === "string" ? g : JSON.stringify(g) }) });
    liste.push([`${ad} hata`, degis({ error: "internal" }, 500)], [`${ad} bozuk yanıt`, degis("<html>502</html>", 502)], [`${ad} liste yok`, degis({})]);
    for (const yol of yollar(govde)) liste.push([`${ad}.${yol.join(".")} yok`, degis(yolsuz(govde, yol))]);
  }
  for (const x of ornekDis().filter((y) => y.metot === "GET" && y.url.includes("googleapis.com/youtube"))) {
    const ad = x.url.split("/").pop(), govde = JSON.parse(x.govde);
    const degis = (g) => ({ dis: Array(6).fill({ ...x, govde: JSON.stringify(g) }) });
    liste.push([`${ad} hata`, degis({ error: { code: 403, message: "quotaExceeded" } })], [`${ad} boş`, degis({ items: [] })], [`${ad} liste yok`, degis({})]);
    for (const yol of yollar(govde.items[0])) if (yol.length > 1 || yol[0] !== "id") liste.push([`${ad}.${yol.join(".")} yok`, degis({ ...govde, items: [yolsuz(govde.items[0], yol), ...govde.items.slice(1)] })]);
  }
  return liste;
}

const SAATLI = "⏰"; // ekran değil, botun dakikada bir çalışan zamanlayıcısı: hatası Mert'e görünmez, işi sessizce durdurur
const kasetKur = (dokun, ek) => ({ ...(dokun === SAATLI ? ornekKaset({}, { ...ek, tur: "zaman" }) : ornekKaset({ dokun }, ek)), tara: true });

/** Sağlam kayıtla erişilebilen ekranlar. */
async function ekranlar(klasor) {
  const gorulen = new Set(["/panel", "/ayarlar", "/istatistik", "/yardim", "/gecmis", "/kuyruk", "/videolar", "/onaylar", "/rapor", "/sistem", "/onarim"]);
  for (let yeni = [...gorulen]; yeni.length && gorulen.size <= 90; ) {
    const acilan = await artArda(klasor, yeni.map((dokun) => ornekKaset({ dokun })));
    yeni = [...new Set(acilan.flatMap((s) => s.mesajlar).flatMap((m) => m.tuslar).map((t) => t.komut))].filter((k) => k.startsWith("/") && !ATLA.test(k) && !gorulen.has(k));
    for (const k of yeni) gorulen.add(k);
  }
  return [...gorulen];
}

/** tur: kaçıncı tarama. bilinen: defterdeki imzalar. secilen: yalnız bu ekranlar. Dönen: { imza, yer, tara, kaset } ya da null. */
export async function hataAra(dosyalar, tur, bilinen = [], secilen = null) {
  return kopyada(dosyalar, async (klasor) => {
    const komutlar = secilen || [SAATLI, ...(await ekranlar(klasor))], eksik = eksikler();
    const hepsi = komutlar.flatMap((dokun) => eksik.map(([ad, ek]) => ({ dokun, ad, ek, sira: createHash("sha1").update(dokun + ad).digest("hex") }))).sort((a, b) => (a.sira < b.sira ? -1 : 1));
    const bas = (tur * DILIM) % hepsi.length;
    const dilim = [...hepsi, ...hepsi].slice(bas, bas + DILIM);
    let bulunan = null;
    await yanYana(dilim, async (x) => {
      if (bulunan) return;
      const kaset = kasetKur(x.dokun, x.ek);
      const hata = (await oynat(klasor, kaset)).hatalar.find((h) => h.imza && !bilinen.includes(h.imza));
      if (hata) bulunan ||= { imza: hata.imza, yer: `${x.dokun === SAATLI ? "Zamanlayıcı" : x.dokun.split(" ")[0]} (${x.ad})`, tara: { dokun: x.dokun, ad: x.ad }, kaset: { ...kaset, hata } };
    });
    return bulunan;
  });
}

/** Daha önce bulunan hatanın kaseti yeniden kurulur; hata artık çıkmıyorsa null. */
export async function yenidenBul(dosyalar, { dokun, ad }) {
  const ek = eksikler().find(([x]) => x === ad)?.[1];
  if (!ek) return null;
  const kaset = kasetKur(dokun, ek);
  const hata = (await kopyada(dosyalar, (klasor) => oynat(klasor, kaset))).hatalar.find((h) => h.imza);
  return hata ? { ...kaset, hata } : null;
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const dosyalar = dosyalariOku(process.argv[3] || fileURLToPath(new URL("../../video/telegram", import.meta.url)));
  const b = await hataAra(dosyalar, Number(process.argv[2] || 0), process.argv[4]?.split(",") || []);
  console.log(b ? `${b.imza} ${b.yer}: ${b.kaset.hata.ad}: ${b.kaset.hata.mesaj} @ ${b.kaset.hata.islev}` : "yeni hata yok");
}
