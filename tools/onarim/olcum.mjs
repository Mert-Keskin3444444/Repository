// Onarıcının başarı ölçümü: sağlam bota bilerek gerçek türden hatalar konur, onarıcı hatayı kendi başına kapatabiliyor mu bakılır.
// Hiçbir şey yayınlanmaz. Bir de ISTEKLER: bot kendine yeni özellik yazabiliyor mu. Kullanım: node tools/onarim/olcum.mjs [ad,ad] ya da SECIM=ad,ad
// Listede "kucuk" varsa sorular botun yazım hakkından yemeyen daha küçük modele gider: sonucu alt sınırdır, yönergenin ve kapının takıldığı yeri gösterir. (YZ_ADRESI: yerel model; yoksa canlı botun yapay zekâ ucu)
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { istekYap } from "./gelistir.mjs";
import { izi } from "./istem.mjs";
import { dosyalariOku, hataOnar, kopyada, oynat, testEt } from "./is.mjs";
import { ornekDis, ornekKaset, ornekKayit } from "./ornek.mjs";
import { konusmaOku, SOHBET, sohbetEt } from "./sohbet.mjs";
import { uc, yapayZeka } from "./ortak.mjs";
import { yanlisOnar } from "./yanlis.mjs";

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
  // 29 Aralık 2026'da botun kendi bulup onaramadığı iki gerçek hata.
  ["gunsuz_olcum", "hedef.js", "gunluk = await gunlukOku(o), n = gecilen(", 'gunluk = await oku(o, "kanal_gunluk", []), n = gecilen(', { ...ornekKaset({ dokun: "/kazanc" }, { kv: { kanal_gunluk: ornekKayit(TS).kanal_gunluk.map((x, i) => (i ? x : { ...x, gun: "3 < 5 & <b>x</b>" })) } }), tara: true }],
  ["basliksiz_video", "baslik.js", "if (!s?.title) return videoKarti(", "if (!s) return videoKarti(", ornekKaset({ dokun: "/basliklar yaz abcdefghijk" }, { dis: dis("youtube/v3/videos", (x) => (delete x.items[0].snippet.title, x)) })],
  ["kaldirilan_tarz", "dizi.js", 'o.a.TARZLAR[d.tarz]?.ad || ""', "o.a.TARZLAR[d.tarz].ad", ornekKaset({ dokun: "/dizi_ac d1" }, { kv: { diziler: [{ id: "d1", ad: "Kayıp Fener", tarz: "eski_tarz", karakter: "x", anlatici: "", bolumler: [{ no: 1, id: "g0", baslik: "Birinci", ts: TS }] }] } })],
];

/** Bozuk satır konmuş dosyalar; o satır sonradan değişmişse null, ölçülmez. */
export const koy = ([dosya, saglam, bozuk], dosyalar) => (saglam && dosyalar[dosya].split(saglam).length !== 2 ? null : { ...dosyalar, [dosya]: saglam ? dosyalar[dosya].replace(saglam, () => bozuk) : dosyalar[dosya] });

/** Hata vermeyen, yanlış gösteren ekranlar: [ad, dosya, sağlam kod, bozuk kod, kaset, Mert'in yazacağı söz]. */
export const YANLISLAR = [
  ["toplam_sure", "panel.js", "Math.round(topla(tahmin, (t) => t.dk))", "Math.round(tahmin[0].dk)", ornekKaset({ dokun: "/kuyruk" }), "kuyrukta tahmini süre yanlış, bütün işlerin toplamı değil"],
  ["saat_farki", "panel.js", "`${gun(ts).slice(8)}.${gun(ts).slice(5, 7)} ${saatDk(ts)}`", "`${gun(ts).slice(8)}.${gun(ts).slice(5, 7)} ${new Date(ts).toISOString().slice(11, 16)}`", ornekKaset({ dokun: "/gecmis" }), "geçmişte saatler 3 saat geri"],
  ["sira_no", "panel.js", "s.push(\"\", `<b>${p * N + i + 1}.</b> ${uretiyor", "s.push(\"\", `<b>${p * N + i}.</b> ${uretiyor", ornekKaset({ dokun: "/kuyruk" }), "kuyruktaki numaralar sıfırdan başlıyor"],
];

/** Tek yeri ters yazılmış ekranlar: yapay zekâ kod yazmaz, denenen değişikliklerin sonucundan doğruyu seçer. Yalnız "ters" yazılınca ya da adıyla ölçülür. */
export const TERSLER = [
  ["ters_adet", "panel.js", "<b>${plan.length}</b> (ilki", "<b>${plan.length - 1}</b> (ilki", ornekKaset({ dokun: "/panel" }), "zamanlanmış yayın sayısı yanlış, bir eksik yazıyor"],
  ["ters_suzme", "panel.js", "${bugun.filter((k) => k.durum !== \"hata\").length} video", "${bugun.filter((k) => k.durum === \"hata\").length} video", ornekKaset({ dokun: "/panel" }), "bugün üretilen video sayısı yanlış, hatalı olanları sayıyor"],
  ["ters_tarih", "panel.js", "const son7 = g.filter((k) => k.ts > Date.now() - 7 * 86400000);", "const son7 = g.filter((k) => k.ts < Date.now() - 7 * 86400000);", ornekKaset({ dokun: "/bakiye" }), "son 7 günün harcaması yanlış, eski videoları topluyor"],
];

/** Botun kendine yazacağı özellikler: [ad, Mert'in yazacağı istek]. */
export const ISTEKLER = [
  ["yapilacaklar", "bana yapılacaklar listesi ekle, yazayım, bitince üstüne basıp sileyim"],
  ["sabah_ozeti", "her sabah 9'da dün kaç video ürettiğimi ve en çok izlenen videomu yaz"],
  ["abone_hedefi", "abone hedefi koyayım, ne kadar kaldığını ve bu hızla ne zaman olacağını göstersin"],
];

/** Ekrandaki küçük istekler: [ad, istek, sonuçta görünmesi gereken]. Yalnız "dilek" yazılınca ya da adıyla ölçülür; sözler uydurmadır. */
export const DILEKLER = [
  ["dilek_dakika", "kuyrukta her işin yanında kaç dakika süreceği de yazsın", /dk|dakika/],
  ["dilek_bos", "kuyruk boşken Kuyruk boş yerine Kuyrukta iş kalmadı yazsın", /Kuyrukta iş kalmadı/],
  ["dilek_kaldir", "kuyruktaki Düzenlemek için numaraya dokun yazısını kaldır", null],
  ["dilek_sirala", "geçmişte hatalı videolar en üstte dursun", null],
  ["dilek_bu_ay", "bakiye ekranında bu ay ne kadar harcadığım da yazsın", /[Bb]u ay/],
  ["dilek_hata", "ana ekranda bugün kaç videonun hata verdiği de yazsın", /hata/i],
  ["dilek_kelime", "iş kartında anlatımın kaç kelime olduğu yazsın", /kelime/i],
  ["dilek_pahali", "istatistikte en pahalı videom da görünsün", /pahalı/i],
];

const defterdeki = (imza, yer, durum, not) => ({ imza, ad: "istek", kendi: true, yer, istek: yer, durum, not, ilk: 1, son: TS, degisti: TS });
/** Resimden anlama: [ad, resim, sözler (ilki resmin altındaki yazı), defter, yanıtlarda geçmesi gerekenler]. Yalnız "gorsel" yazılınca ölçülür; resimler uydurmadır. */
export const GORSELLER = [
  ["gorsel_defter", "defter.png", ["", "Burdaki yapamadıklarından bahsediyorum", "Sen analiz et"], [
    defterdeki("a", "Fikrim: Sessiz Gün Uyarısı, iki gün video çıkmayınca haber verir", "birakildi", "Testlerden geçmedi"),
    defterdeki("b", "/takvim (yayin_plani.ts yok)", "birakildi", "Yamadan sonra hata sürüyor"),
    defterdeki("c", "Fikrim: Haftalık Plan Özeti, her pazar 19:00'da haftanın planını yazar", "birakildi", "İsteğin kodun neresini ilgilendirdiğini bulamadım."),
  ], [/YENİDEN BAŞLADIM[\s\S]*Haftalık Plan/, /ÜZERİNDEYİM/, /BAKTIM[\s\S]*Haftalık Plan/]],
  ["gorsel_runpod", "runpod.png", ["bu ne yaa", "ne kadar yer kalmış"], [], [/bellek|belleğ|VRAM/i, /3[.,]12/]],
  ["gorsel_youtube", "youtube.png", ["", "niye engellenmiş"], [], [/telif/i, /müzi/i]],
];
export const YALVARMA = /(?:^|\s)\/[a-z]+ komut|yazar mısın|paylaş(?:ır mısın|san|abilir)|hangi (?:komut|iş)\p{L}* .*\?|kopyalayıp|yeni (?:bir )?(?:ekran )?görüntü/iu;

/** Bozuk botu ve onun canlıda saklayacağı kaseti kurar. */
export async function bozukBot([, dosya, saglam, bozuk, kaset], dosyalar) {
  const bozukDosyalar = koy([dosya, saglam, bozuk], dosyalar);
  if (!bozukDosyalar) return { dosyalar, kaset };
  const hata = await kopyada(bozukDosyalar, async (k) => (await oynat(k, kaset)).hatalar[0]);
  return { dosyalar: bozukDosyalar, kaset: { ...kaset, hata } };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const secim = process.argv[2] || process.env.SECIM || "", konusma = konusmaOku(secim);
  const yazilan = konusma ? ["yaz"] : secim.split(",").filter(Boolean), kucuk = yazilan.includes("kucuk");
  const secilen = yazilan.filter((x) => x !== "kucuk");
  const sor = async (m, x) => {
    const y = await yapayZeka(m, { ...x, ...(kucuk && { olcum: true }) });
    if (y.metin?.length < 400) console.log(`  → ${y.metin.trim().replace(/\n+/g, " / ")}`); // işin türü ve yargıcın sözü
    return y;
  };
  const saglam = dosyalariOku(`${DEPO}video/telegram`);
  const sonuc = [];
  const testler = (yeni) => testEt(DEPO, yeni);
  for (const h of [...HATALAR, ...YANLISLAR, ...TERSLER].filter(([ad, dosya]) => saglam[dosya] && (secilen.length ? secilen.includes(ad) || (secilen.includes("ters") && ad.startsWith("ters_")) : !ad.startsWith("ters_")))) {
    const istek = h[5];
    const { dosyalar, kaset } = istek ? { dosyalar: koy(h.slice(1), saglam), kaset: h[4] } : await bozukBot(h, saglam);
    if (istek ? !dosyalar : !kaset.hata) {
      console.log(`${h[0]}: hata oluşmadı, ölçülmedi`);
      continue;
    }
    const bas = Date.now();
    const s = istek ? await yanlisOnar({ dosyalar, kaset, istek, sor, testler }) : await hataOnar({ dosyalar, kaset, sor, testler });
    sonuc.push(s.durum);
    console.log(`${h[0]}: ${s.durum}, ${s.denemeler.length + (s.durum === "onarildi")} deneme, ${Math.round((Date.now() - bas) / 1000)} sn ${s.model || ""}`);
    if (s.durum !== "onarildi") console.log(`  ${s.not}`);
    if (s.fark) console.log(`  önce: ${s.fark.once.join(" / ")}\n  şimdi: ${s.fark.simdi.join(" / ")}`);
    for (const d of s.denemeler) console.log(`  ✗ ${d.neden}\n${d.yama.slice(0, 2500).replace(/^/gm, "    | ")}`); // örnek veridir, günlüğe yazılabilir
    if (process.env.AYRINTI && kaset.hata) console.log(kaset.hata.mesaj, izi(kaset.hata.yigin)[0], s.yeni ? "" : s.denemeler.map((d) => d.yama).join("\n---\n"));
  }
  // Yalnız adı yazılınca: her biri yapay zekânın günlük hakkından 2-7 istek yer
  for (const [ad, istek, beklenen] of [...ISTEKLER, ...DILEKLER].filter(([ad]) => secilen.includes(ad) || (secilen.includes("dilek") && ad.startsWith("dilek_")))) {
    const bas = Date.now(), s = await istekYap({ dosyalar: saglam, istek, sor, testler });
    const yazilanlar = Object.entries(s.yeni || {}).map(([dosya, kod]) => { const once = new Set((saglam[dosya] || "").split("\n")); return [dosya, kod.split("\n").filter((x) => !once.has(x)).join("\n")]; });
    if (s.durum === "onarildi" && beklenen && !yazilanlar.some(([, x]) => beklenen.test(x))) s.durum = "başka bir şey yaptı";
    sonuc.push(s.durum);
    console.log(`${ad}: ${s.durum}, ${s.denemeler.length + (s.durum === "onarildi")} deneme, ${Math.round((Date.now() - bas) / 1000)} sn ${s.model || ""}\n  ${s.not}`);
    for (const x of s.denemeler) console.log(`  ✗ ${x.neden.slice(0, 700)}\n${x.yama.replace(/^/gm, "    | ")}`);
    for (const [dosya, kod] of yazilanlar) console.log(`  ${dosya}\n${kod.replace(/^/gm, "    + ")}`);
  }
  for (const [ad, dosya, sozler, defter, beklenen] of GORSELLER.filter(([ad]) => secilen.includes(ad) || secilen.includes("gorsel"))) {
    const resim = readFileSync(fileURLToPath(new URL(`./ornek_resimler/${dosya}`, import.meta.url))).toString("base64");
    const y = await uc("/onarim/gorsel", { resim, sozler, defter }, 170000).then((r) => r.json()).catch((h) => ({ hata: String(h?.message || h) }));
    const kusur = y.hata || beklenen.map((d, i) => (!d.test(y.yanitlar[i]?.yanit || "") ? `${i + 1}. yanıt beklenen gibi değil` : YALVARMA.test(y.yanitlar[i].yanit) ? `${i + 1}. yanıtta Mert'ten yazmasını istedi` : "")).find(Boolean);
    console.log(`\n${ad}: ${kusur || "tamam"}\n${(y.yanitlar || []).map((x) => `» ${x.soz || "(yalnız resim)"} (${x.sn} sn)\n${x.yanit.replace(/^/gm, "  ")}`).join("\n")}\n  [okunan] ${(y.okunan || "").replace(/\n/g, " / ")}\n  [defter] ${JSON.stringify(y.defter || [])}`);
    sonuc.push(kusur ? "birakildi" : "onarildi");
  }
  // "sohbet": her soru ayrı sohbette. "yaz:": tek sohbet. Sorular da kayıtlar da uydurmadır, günlüğe yazılabilir: buraya Mert'in sözü yazılmaz.
  for (const mesajlar of konusma ? [konusma] : secilen.includes("sohbet") ? SOHBET.map((x) => [x]) : []) {
    const soran = async (m, araclar) => {
      const y = await yapayZeka(m, { olcum: true, araclar });
      if (y.okunan) console.log(`  (${y.okunan[0]} token okundu, ${y.okunan[1]} tanesi hatırlandığı için haktan sayılmadı)`);
      return y;
    };
    await sohbetEt(saglam, mesajlar, soran, (yaz, s) => {
      console.log(`\n» ${yaz}\n${s.isler.map((x) => `  [iş] ${x}\n`).join("")}${s.yanit.replace(/^/gm, "  ")}${s.kusur ? `\n  ✗ ${s.kusur}` : ""}`);
      sonuc.push(s.kusur ? "birakildi" : "onarildi");
    });
  }
  console.log(`Sonuç: ${sonuc.filter((s) => s === "onarildi").length}/${sonuc.length} iş tamam.`);
}
