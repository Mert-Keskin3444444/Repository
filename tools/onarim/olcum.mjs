// Onarıcının başarı ölçümü: sağlam bota bilerek gerçek türden hatalar konur, onarıcı hatayı kendi başına kapatabiliyor mu bakılır.
// Hiçbir şey yayınlanmaz. Kullanım: node tools/onarim/olcum.mjs [ad,ad]  (YZ_ADRESI: yerel model; yoksa canlı botun yapay zekâ ucu)
import { fileURLToPath } from "node:url";
import { izi } from "./istem.mjs";
import { dosyalariOku, hataOnar, kopyada, oynat, testEt } from "./is.mjs";
import { ornekDis, ornekKaset, ornekKayit } from "./ornek.mjs";
import { yapayZeka } from "./ortak.mjs";

const DEPO = fileURLToPath(new URL("../../", import.meta.url));
const TS = Date.parse("2026-12-28T09:00:00Z");
const kuyrukta = (degis) => ({ uret_kuyruk: ornekKayit(TS).uret_kuyruk.map((x, i) => (i ? x : degis({ ...x }))) });
const eksik = (...alanlar) => kuyrukta((x) => (alanlar.forEach((a) => delete x[a]), x));
const dis = (parca, degis) => { const x = structuredClone(ornekDis().find((y) => y.url.includes(parca) && y.metot === "GET")); return [{ ...x, govde: JSON.stringify(degis(JSON.parse(x.govde))) }, { ...x, govde: JSON.stringify(degis(JSON.parse(x.govde))) }]; };

/** [ad, dosya, sağlam kod, bozuk kod, kaset]. Bozukluk gerçekte görülen türlerdir: eksik alan, unutulan await, yanlış ad, kaçırılmamış yazı. */
export const HATALAR = [
  ["basliksiz_is", "panel.js", "e(kisa(k.baslik || k.konu, 90))}`, `     ${turu(k.yayin_turu)}", "e(k.baslik.slice(0, 90))}`, `     ${turu(k.yayin_turu)}", ornekKaset({ dokun: "/kuyruk" }, { kv: eksik("baslik") })],
  ["etiketsiz_is", "panel.js", "is.etiketler?.length ? e(", "is.etiketler.length ? e(", ornekKaset({ dokun: "/is a1" }, { kv: eksik("etiketler") })],
  ["youtube_hata_yaniti", "panel.js", "(pl?.items || []).map(", "pl.items.map(", ornekKaset({ dokun: "/videolar" }, { dis: dis("playlistItems", () => ({ error: { code: 403, message: "quota" } })) })],
  ["olcumsuz_kanal", "panel.js", "const s = k.statistics || {};", "const s = k.statistics;", ornekKaset({ dokun: "/videolar" }, { dis: dis("channels", (x) => (delete x.items[0].statistics, x)) })],
  ["olcumsuz_video", "panel.js", "Number(b.statistics?.viewCount || 0) - Number(a.statistics?.viewCount || 0)", "Number(b.statistics.viewCount) - Number(a.statistics.viewCount)", ornekKaset({ dokun: "/istatistik" }, { dis: dis("youtube/v3/videos", (x) => { const v = x.items[0]; v.status.privacyStatus = "public"; const y = structuredClone(v); delete y.statistics; return { items: [v, y] }; }) })],
  ["kacirilmamis_baslik", "panel.js", "`🎬 <b>${e(kisa(is.baslik || is.konu, 110))}</b>`,\n    `${uretiliyor", "`🎬 <b>${kisa(is.baslik || is.konu, 110)}</b>`,\n    `${uretiliyor", ornekKaset({ dokun: "/is a1" }, { kv: kuyrukta((x) => ({ ...x, baslik: "3 < 5 mi <b>dersin" })) })],
  ["yanlis_ad", "panel.js", "if (tahmin.length) s.push(`Tahmini", "if (tahminler.length) s.push(`Tahmini", ornekKaset({ dokun: "/kuyruk" })],
  ["unutulan_await", "panel.js", "async function isDegistir(o, id, degistir) {\n  const kuyruk = await o.a.kuyrukOku(o.env);", "async function isDegistir(o, id, degistir) {\n  const kuyruk = o.a.kuyrukOku(o.env);", ornekKaset({ dokun: "/is_tasi a2 bas" })],
  ["bos_plan", "panel.js", 'oku(o, "yayin_plani", []), uretimOku(o)]);\n  // İlk', 'oku(o, "yayin_plani"), uretimOku(o)]);\n  // İlk', ornekKaset(null, { tur: "zaman", kv: { yayin_plani: null } })],
  ["kaldirilan_tarz", "dizi.js", 'o.a.TARZLAR[d.tarz]?.ad || ""', "o.a.TARZLAR[d.tarz].ad", ornekKaset({ dokun: "/dizi_ac d1" }, { kv: { diziler: [{ id: "d1", ad: "Kayıp Fener", tarz: "eski_tarz", karakter: "x", anlatici: "", bolumler: [{ no: 1, id: "g0", baslik: "Birinci", ts: TS }] }] } })],
  ["bozuk_tarihli_plan", "takvim.js", "", "", ornekKaset({ dokun: "/takvim" }, { kv: { yayin_plani: [{ videoId: "abcdefghijk", ts: "yarin" }] } })],
];

/** Bozuk botu ve onun canlıda saklayacağı kaseti kurar. */
export async function bozukBot([, dosya, saglam, bozuk, kaset], dosyalar) {
  if (saglam && dosyalar[dosya].split(saglam).length !== 2) return { dosyalar, kaset }; // o satır sonradan değişmiş: ölçülmez
  const bozukDosyalar = { ...dosyalar, [dosya]: saglam ? dosyalar[dosya].replace(saglam, () => bozuk) : dosyalar[dosya] };
  const hata = await kopyada(bozukDosyalar, async (k) => (await oynat(k, kaset)).hatalar[0]);
  return { dosyalar: bozukDosyalar, kaset: { ...kaset, hata } };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const secilen = process.argv[2]?.split(",");
  const saglam = dosyalariOku(`${DEPO}video/telegram`);
  const sonuc = [];
  for (const h of HATALAR.filter(([ad, dosya]) => saglam[dosya] && (!secilen || secilen.includes(ad)))) {
    const { dosyalar, kaset } = await bozukBot(h, saglam);
    if (!kaset.hata) {
      console.log(`${h[0]}: hata oluşmadı, ölçülmedi`);
      continue;
    }
    const bas = Date.now();
    const s = await hataOnar({ dosyalar, kaset, sor: yapayZeka, testler: (yeni) => testEt(DEPO, yeni, { geriAl: true }) });
    sonuc.push(s.durum);
    console.log(`${h[0]}: ${s.durum}, ${s.denemeler.length + (s.durum === "onarildi")} deneme, ${Math.round((Date.now() - bas) / 1000)} sn ${s.model || ""}`);
    if (s.durum === "ertele") console.log(`  ${s.not}`);
    for (const d of s.denemeler) console.log(`  ✗ ${d.neden}`);
    if (process.env.AYRINTI) console.log(kaset.hata.mesaj, izi(kaset.hata.yigin)[0], s.yeni ? "" : s.denemeler.map((d) => d.yama).join("\n---\n"));
  }
  console.log(`Sonuç: ${sonuc.filter((s) => s === "onarildi").length}/${sonuc.length} hata kendi başına kapandı.`);
}
