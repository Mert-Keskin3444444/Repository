/**
 * Özel günler (/gunler): yılbaşı, bayram, Anneler Günü gibi günler yaklaşınca bot o güne uygun video fikirleri çıkarıp haber verir.
 *
 * Otomatik üretim (Otopilot ya da Oto-Fabrika) açıksa en güçlü fikir defterin başına konur; günü geçerse üretilmez. Bot bunun için pod açmaz.
 * Kayıtlar: gun_kapali "1" (haber verme), gun_soylenen [haberi verilmiş günler, "yilbasi-2026"].
 */
import { fikriOneKoy } from "./fikir.js";
import { ANA, ciz, dugme, e, gun, ist, parcala } from "./panel.js";
import { AYLAR, trendFikirleri } from "./trend.js";

const GUN = 86400000;
const HABER_GUN = 4; // fikrin yazılıp çizilip yayımlanmasına ve izlenmesine vakit kalsın
const SAATLER = [11, 21];
// Dini bayramların ilk günü: vakithesaplama.diyanet.gov.tr/icerik.php?icerik=184 ve Diyanet 2027 takvimi. Listesi biten yılda o gün hiç çıkmaz.
const RAMAZAN = ["2027-03-09", "2028-02-26"], KURBAN = ["2027-05-16", "2028-05-05"];
/** Ayın n. pazarı. */
const pazar = (yil, ay, n) => {
  const ilk = new Date(Date.UTC(yil, ay - 1, 1)).getUTCDay();
  return `${yil}-${String(ay).padStart(2, "0")}-${String(((7 - ilk) % 7) + 1 + (n - 1) * 7).padStart(2, "0")}`;
};
const her = (gg) => (yil) => `${yil}-${gg}`;
const listeden = (liste) => (yil) => liste.find((g) => g.startsWith(`${yil}`));
// Havası görüntüyle anlatılır; çizilemeyen yazı, bayrak ve ibadet geçmez.
const GUNLER = [
  ["sevgililer", "Sevgililer Günü", her("02-14"), "ince bir jest, yarım kalmış bir söz, mum ışığı, tek bir çiçek"],
  ["kediler", "Dünya Kediler Günü", her("02-17"), "bir kedinin inadı, merakı ve beklenmedik dostluğu"],
  ["kadinlar", "Dünya Kadınlar Günü", her("03-08"), "işinin ustası bir kadının zoru başarması"],
  ["ramazan", "Ramazan Bayramı", listeden(RAMAZAN), "bayram sabahı telaşı, yeni ayakkabı, şeker toplayan çocuklar, kapısı çalınan yaşlı komşu"],
  ["cocuk", "23 Nisan Çocuk Bayramı", her("04-23"), "çocukların hayal gücü, gösteri heyecanı, uçurtma, balon"],
  ["hidirellez", "Hıdırellez", her("05-05"), "gül ağacına dilek bağlanan bahar gecesi, küçük bir ateş, tutulan dilek"],
  ["anneler", "Anneler Günü", (yil) => pazar(yil, 5, 2), "annesine kendi eliyle bir şey yetiştirmeye çalışan biri, eski bir hatıra"],
  ["kurban", "Kurban Bayramı", listeden(KURBAN), "uzaktan köye dönen aile, kalabalık sofra, küslerin barışması"],
  ["genclik", "19 Mayıs Gençlik Bayramı", her("05-19"), "ilk büyük yarışına ya da gösterisine çıkan bir genç"],
  ["babalar", "Babalar Günü", (yil) => pazar(yil, 6, 3), "babayla çocuğun birlikte onardığı bir şey, söylenmemiş bir teşekkür"],
  ["zafer", "30 Ağustos Zafer Bayramı", her("08-30"), "bando provası, eski bir madalya, gururla bekleyen bir dede"],
  ["hayvanlar", "Hayvanları Koruma Günü", her("10-04"), "yolda kalmış bir hayvana uzanan el"],
  ["cumhuriyet", "Cumhuriyet Bayramı", her("10-29"), "fener alayı, havai fişek, meydana yetişmeye çalışan bir çocuk"],
  ["cadilar", "Cadılar Bayramı", her("10-31"), "oyma balkabağı feneri, sisli sokak, tatlı bir ürperti"],
  ["ogretmen", "Öğretmenler Günü", her("11-24"), "yıllar sonra öğretmeninin kapısını çalan bir öğrenci"],
  ["uzungece", "Yılın En Uzun Gecesi", her("12-21"), "bitmek bilmeyen karanlık, soba başı, dışarıda kar, bir sır"],
  ["yilbasi", "Yılbaşı", her("12-31"), "yılın son gecesi, kar, ışıklı süsler, gece yarısına yetişmeye çalışan biri"],
];

/** Sıradaki özel günler, en yakını başta: [{ id, ad, hava, gun: "2026-12-31", kala, anahtar }]. Bugünkünün kala'sı 0'dır. */
export function ozelGunler(simdi = Date.now()) {
  const bugun = gun(simdi), yil = Number(bugun.slice(0, 4));
  return [yil, yil + 1]
    .flatMap((y) => GUNLER.map(([id, ad, bul, hava]) => ({ id, ad, hava, gun: bul(y), anahtar: `${id}-${y}` })))
    .filter((g) => g.gun >= bugun)
    .map((g) => ({ ...g, kala: Math.round((Date.parse(g.gun) - Date.parse(bugun)) / GUN) }))
    .sort((a, b) => a.kala - b.kala);
}

const kalaYazi = ({ kala }) => (kala ? `${kala} gün kaldı` : "bugün");
const gunYazi = (g) => `${Number(g.gun.slice(8))} ${AYLAR[Number(g.gun.slice(5, 7)) - 1]}`;

async function ekran(o, not = "", kapali) {
  kapali ??= Boolean(await o.a.kvGet(o.env, "gun_kapali"));
  const gunler = ozelGunler().slice(0, 6);
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      "🎉 <b>ÖZEL GÜNLER</b>",
      "Güne bas, ona uygun video fikirleri çıkarayım.",
      "",
      ...gunler.map((g) => `<b>${g.ad}</b>: ${gunYazi(g)}, ${kalaYazi(g)}`),
      "",
      kapali ? "Gün yaklaşınca haber vermiyorum." : `Güne ${HABER_GUN} gün kala fikirlerle haber veririm. Otopilot açıksa en iyisini kendiliğinden sıraya koyarım.`,
    ],
    [...parcala(gunler.map((g) => dugme(g.ad, `/gunler fikir ${g.id}`)), 2), [dugme(kapali ? "⚪ Yaklaşınca haber ver" : "🟢 Yaklaşınca haber ver", `/gunler ${kapali ? "ac" : "kapat"}`)], [dugme("⬅ Fikir Defteri", "/fikir"), ANA]]
  );
}

/** Güne uygun fikirleri yazar. haber: zamanlayıcıdan geldi, otomatik üretim açıksa en güçlüsü sıraya konur. */
async function fikirVer(o, g, haber) {
  const { env, a } = o;
  const fikirler = await trendFikirleri(o, [{ ad: g.ad, arama: "", haberler: [] }], haber ? 40000 : undefined, g);
  const bas = `🎉 <b>${g.ad.toLocaleUpperCase("tr")}</b>  •  ${gunYazi(g)}, ${kalaYazi(g)}`;
  const kapat = haber ? dugme("🔕 Özel günleri haber verme", "/gunler kapat") : dugme("⬅ Özel Günler", "/gunler");
  if (!fikirler.length) return ciz(o, [bas, "", haber ? "Bu güne özel bir video iyi izlenir. Fikir ister misin?" : "⚠️ Şu an uygun bir fikir çıkaramadım. Birazdan yeniden dene."], [[dugme(haber ? "💡 Fikir Ver" : "🔄 Tekrar Dene", `/gunler fikir ${g.id}`, "primary")], [kapat, ANA]]);
  const [otopilot, fabrika] = await Promise.all([a.kvGet(env, "otopilot", null, "json"), a.kvGet(env, "otofabrika_mode")]);
  const sirada = haber && (otopilot?.acik || fabrika === "on") && (await fikriOneKoy(env, a.kvGet, fikirler[0].fikir, Date.parse(g.gun) + GUN - 3 * 3600000));
  const k = Date.now().toString(36);
  await env.CHAT_MEMORY.put(`wiz:${k}`, JSON.stringify(fikirler), { expirationTtl: 86400 * 2 });
  await ciz(
    o,
    [bas, "Numaraya dokun, senaryosu yazılıp kuyruğa girsin.", "", ...fikirler.map((f, i) => `<b>${i + 1}.</b> ${e(f.fikir)}`), sirada ? "\n✈️ İlkini otomatik üretimin sırasına koydum, sıradaki video o." : null],
    [fikirler.map((_, i) => dugme(`${i + 1}`, !i && sirada ? `/fikir uret ${sirada}` : `/uret_sec ${k}.${i}`)), sirada ? [dugme("🗑 İlkini Sıradan Çıkar", `/fikir sil ${sirada}`)] : [dugme("🔄 Başka Fikirler", `/gunler fikir ${g.id}`)], [kapat, ANA]]
  );
}

/** Haberi verilmemiş yakın gün varsa yazara verir; her gün için bir kez. */
export async function gunZamanlayici(o) {
  const simdi = Date.now(), saat = ist(simdi).getUTCHours();
  if (saat < SAATLER[0] || saat >= SAATLER[1]) return;
  const yakin = ozelGunler(simdi).filter((g) => g.kala >= 1 && g.kala <= HABER_GUN);
  if (!yakin.length) return;
  const [kapali, soylenen] = await Promise.all([o.a.kvGet(o.env, "gun_kapali"), o.a.kvGet(o.env, "gun_soylenen", [], "json")]);
  const g = !kapali && yakin.find((x) => !soylenen.includes(x.anahtar));
  if (g && !(await o.a.yazaraVer(o.env, "gun", { ozelGun: g.anahtar }))) await gunHaberi(o, g.anahtar);
}
export async function gunHaberi(o, anahtar) {
  const g = ozelGunler().find((x) => x.anahtar === anahtar), soylenen = await o.a.kvGet(o.env, "gun_soylenen", [], "json");
  if (!g || soylenen.includes(anahtar)) return;
  await o.env.CHAT_MEMORY.put("gun_soylenen", JSON.stringify([...soylenen, anahtar].slice(-10))); // önce yazılır: yarıda kalırsa ikinci haber gitmesin
  await fikirVer(o, g, true);
}

/** Özel gün komutuysa çalıştırıp true döner. */
export async function gunKomutu(cmd, parts, o) {
  if (cmd !== "/gunler") return false;
  const [, is, id] = parts, kv = o.env.CHAT_MEMORY;
  const g = is === "fikir" && ozelGunler().find((x) => x.id === id);
  if (g) await fikirVer(o, g);
  else if (is === "ac") await kv.delete("gun_kapali").then(() => ekran(o, "🟢 Özel gün yaklaşınca haber veririm.", false));
  else if (is === "kapat") await kv.put("gun_kapali", "1").then(() => ekran(o, "⚪ Artık haber vermem. Fikir istersen güne basman yeter.", true));
  else await ekran(o);
  return true;
}
