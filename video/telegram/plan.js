/**
 * Haftalık plan (/plan): önümüzdeki yedi günün konuları tek ekranda. Konu önce yaklaşan özel günden, izleyicinin yorumlarda istediğinden ve
 * Mert'in fikir defterinden gelir, kalan günlere yenisi yazılır. Mert istediği günü değiştirir, tek dokunuşla onaylar.
 *
 * Onaylanan konu, günüyle (f.gun) fikir defterine girer: otomatik üretim o günden önce kullanmaz, günü gelince ilk onu alır. Otomatik üretim
 * kapalıysa o sabah konu düğmesiyle hatırlatılır. Onaylanmayan plan hiçbir şeyi değiştirmez; bot bunun için pod açmaz.
 * Kayıtlar: hafta_plani { ts: damga, onay, gunler: [{ gun, id, fikir, kaynak, ad, son }], yedek: [fikir] }, plan_haber { oneri: gün, sabah: gün },
 * plan_kapali "1".
 */
import { EN_COK, fikirleriOku, fikirleriYaz } from "./fikir.js";
import { ozelGunler } from "./gunler.js";
import { ANA, ciz, dugme, e, gun, ist, kisa, parcala } from "./panel.js";
import { AYLAR, trendFikirleri } from "./trend.js";
import { izleyiciKonulari } from "./yorum.js";

const GUN = 86400000;
const GUN_SAYISI = 7;
const ONERI_SAATI = 18, SABAH_SAATI = 10; // İstanbul
const EN_COK_ISTEK = 2, EN_COK_DEFTER = 3; // hafta tek kaynaktan dolmasın
const ADLAR = ["Pazar", "Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi"];
const KISA_AD = ["Paz", "Pzt", "Sal", "Çar", "Per", "Cum", "Cmt"];
const KAYNAK = { ozel: "🎉", istek: "💬", defter: "💡", yeni: "✨", kendi: "✏️" };
const ISTEM = "🗓 Günün konusu";
const HARF = 1500;

const oku = async (o) => {
  const p = await o.a.kvGet(o.env, "hafta_plani", null, "json");
  return p?.gunler.at(-1).gun >= gun(Date.now()) ? p : null; // günleri geçen plan yok sayılır
};
/** Damga her yazışta değişir: "Onayla" yalnız o an ekranda görünen planı onaylar. */
async function yaz(o, p) {
  const yeni = { ...p, ts: Math.max(Date.now(), (p.ts || 0) + 1) };
  await o.env.CHAT_MEMORY.put("hafta_plani", JSON.stringify(yeni));
  return yeni;
}
const damga = (p) => p.ts.toString(36);
const haftaGunu = (g) => new Date(`${g}T00:00:00Z`).getUTCDay();
const gunYazi = (g) => `${Number(g.slice(8))} ${AYLAR[Number(g.slice(5, 7)) - 1]}`;
const oncekiGun = (g) => new Date(Date.parse(g) - GUN).toISOString().slice(0, 10);
const gunSonu = (g) => Date.parse(g) + GUN - 3 * 3600000; // İstanbul'da o günün bitişi
const otomatikMi = async (o) => {
  const [otopilot, fabrika, kapali] = await Promise.all([o.a.kvGet(o.env, "otopilot", null, "json"), o.a.kvGet(o.env, "otofabrika_mode"), o.a.kvGet(o.env, "fikir_kapali")]);
  return Boolean(!kapali && (otopilot?.acik || fabrika === "on"));
};

// ───────── Planı kurma ─────────
/** Yarından başlayan yedi gün. Konu bulunamayan gün boş kalır: otomatik üretim o gün konuyu kendisi bulur. Hiç konu çıkmazsa null. */
async function kur(o) {
  const { env, a } = o, simdi = Date.now(), bugun = gun(simdi);
  const gunler = Array.from({ length: GUN_SAYISI }, (_, i) => ({ gun: gun(simdi + (i + 1) * GUN), fikir: "" }));
  const doldur = (konular, kaynak) => konular.forEach((x) => { const g = gunler.find((y) => !y.fikir); if (g) Object.assign(g, x, { kaynak }); });
  // Özel günün videosu bir gün önce çıkar; günü yarınsa yarın.
  const yakin = ozelGunler(simdi).filter((g) => g.kala >= 1 && g.kala <= GUN_SAYISI + 1).slice(0, 2);
  const [ozeller, istekler, defter] = await Promise.all([
    Promise.all(yakin.map((g) => trendFikirleri(o, [{ ad: g.ad, arama: "", haberler: [] }], 40000, g).then((x) => x[0]?.fikir, () => ""))),
    izleyiciKonulari(o).then((x) => x.liste || [], () => []),
    fikirleriOku(a.kvGet, env),
  ]);
  yakin.forEach((g, i) => {
    const once = oncekiGun(g.gun), yer = gunler.find((x) => x.gun === (once > bugun ? once : g.gun));
    if (ozeller[i] && !yer.fikir) Object.assign(yer, { fikir: ozeller[i], kaynak: "ozel", ad: g.ad, son: gunSonu(g.gun) });
  });
  doldur(istekler.slice(0, EN_COK_ISTEK).map(({ fikir }) => ({ fikir })), "istek");
  doldur(defter.filter((f) => !f.gun && !f.son && !f.olmadi).slice(0, EN_COK_DEFTER).map((f) => ({ fikir: f.metin, id: f.id })), "defter");
  const eksik = gunler.filter((g) => !g.fikir).length, yeniler = await a.planKonulari(env, eksik + 1);
  doldur(yeniler.slice(0, eksik).map((fikir) => ({ fikir })), "yeni");
  return gunler.some((g) => g.fikir) ? yaz(o, { onay: 0, gunler, yedek: yeniler.slice(eksik) }) : null;
}

/** Planın konularını günleriyle deftere işler; defterdeki fikir yerinde kalır, yalnız günü yazılır. Sığmayan sayısını döner. */
async function deftereYaz(o, p) {
  const liste = await fikirleriOku(o.a.kvGet, o.env), ts = Date.now(), grup = ts.toString(36);
  let sigmayan = 0;
  p.gunler.forEach((g, i) => {
    if (!g.fikir) return;
    const eski = liste.find((f) => f.id === g.id);
    if (eski) eski.gun = g.gun;
    else if (liste.length >= EN_COK) sigmayan++;
    else liste.push({ id: (g.id = `${grup}p${i}`), metin: g.fikir, ts, grup: g.id, gun: g.gun, ...(g.son ? { son: g.son } : {}) });
  });
  await fikirleriYaz(o.env, liste);
  return sigmayan;
}
/** Onaylı planda bir günün konusunu defterde de değiştirir; konu artık defterde değilse (senaryosu yazıldıysa) false. */
async function defterdeDegis(o, eski, yeni) {
  const liste = await fikirleriOku(o.a.kvGet, o.env), sira = liste.findIndex((f) => f.id === eski.id);
  if (eski.fikir && sira < 0) return false;
  if (eski.kaynak === "defter") delete liste[sira].gun; // Mert'in kendi fikri silinmez, günsüz bekler
  else if (sira >= 0) liste.splice(sira, 1);
  if (yeni.fikir) {
    const ts = Date.now();
    yeni.id = `${ts.toString(36)}p`;
    liste.push({ id: yeni.id, metin: yeni.fikir, ts, grup: yeni.id, gun: yeni.gun });
  }
  await fikirleriYaz(o.env, liste);
  return true;
}

// ───────── Ekranlar ─────────
const YAZILDI = "✅ Bu günün konusu defterden çıktı, yani senaryosu yazıldı ya da sen sildin. Artık değişmez.";

async function ekran(o, p, { not = "", haber = false, kapali: yeniKapali } = {}) {
  const [defter, otomatik, kapaliKv] = await Promise.all([p?.onay ? fikirleriOku(o.a.kvGet, o.env) : [], otomatikMi(o), o.a.kvGet(o.env, "plan_kapali")]);
  const kapali = yeniKapali ?? Boolean(kapaliKv), yazilan = (g) => p.onay && g.fikir && !defter.some((f) => f.id === g.id);
  const bugun = gun(Date.now()), kalan = p?.gunler.filter((g) => g.gun >= bugun && !yazilan(g)) || [];
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      `🗓 <b>${haber ? "GELECEK HAFTANIN PLANI" : "HAFTALIK PLAN"}</b>${p ? `  •  ${gunYazi(p.gunler[0].gun)} - ${gunYazi(p.gunler.at(-1).gun)}` : ""}`,
      ...(p
        ? p.gunler.map((g) => `\n<b>${KISA_AD[haftaGunu(g.gun)]} ${Number(g.gun.slice(8))}</b> ${yazilan(g) ? "✅" : g.fikir ? KAYNAK[g.kaynak] : "▫️"} ${g.ad ? `<b>${e(g.ad)}:</b> ` : ""}${g.fikir ? e(kisa(g.fikir, 170)) : "<i>Boş, otomatik üretim konuyu o gün bulur.</i>"}`)
        : ["Önümüzdeki yedi günün konularını hazırlarım: yaklaşan özel günler, izleyicinin yorumlarda istedikleri, fikir defterin ve yeni konular.", "Beğenmediğin günü değiştirir, tek dokunuşla onaylarsın."]),
      p ? "\n🎉 özel gün  💬 izleyici istedi  💡 defterinden  ✨ yeni" : null,
      !p ? null : !p.onay ? "Bir günü değiştirmek için ona bas. Onaylamadan hiçbir şey üretilmez." : otomatik ? "✈️ Otomatik üretim açık: her gün önce o günün konusunu çeker." : "Otomatik üretim kapalı: her sabah 10:00'da o günün konusunu düğmesiyle getiririm.",
    ],
    [
      p && !p.onay ? [dugme("✅ Planı Onayla", `/plan onay ${damga(p)}`, "success")] : null,
      !p ? [dugme("🗓 Yedi Günü Planla", "/plan kur", "primary")] : null,
      ...parcala(kalan.map((g) => dugme(`${KISA_AD[haftaGunu(g.gun)]} ${Number(g.gun.slice(8))}`, `/plan ac ${g.gun}`)), 4),
      p && !p.onay ? [dugme("🔄 Baştan Kur", "/plan kur")] : null,
      p?.onay && !otomatik ? [dugme("✈️ Otopilot", "/otopilot")] : null,
      [dugme(kapali ? "⚪ Kendiliğinden gelsin" : "🟢 Pazar akşamı kendisi gelir", `/plan ${kapali ? "ac" : "kapat"}`)],
      [dugme("💡 Fikir Defteri", "/fikir"), ANA],
    ]
  );
}

const gunKarti = (o, p, g, not = "") =>
  ciz(
    o,
    [
      not ? `${not}\n` : null,
      `🗓 <b>${ADLAR[haftaGunu(g.gun)].toLocaleUpperCase("tr")}</b>  •  ${gunYazi(g.gun)}${g.ad ? `, ${e(g.ad)}` : ""}`,
      g.fikir ? `<blockquote expandable>${e(g.fikir.slice(0, 3000))}</blockquote>` : "Bu gün boş. Otomatik üretim açıksa konuyu o gün kendisi bulur.",
    ],
    [
      [dugme("🔁 Başka Konu", `/plan baska ${g.gun}`), dugme("✏️ Kendim Yazayım", `/plan yaz ${g.gun}`)],
      g.fikir ? [dugme("🗑 Bu Günü Boş Bırak", `/plan bos ${g.gun}`)] : null,
      [dugme("⬅ Plan", "/plan"), ANA],
    ]
  );

/** Günün konusunu değiştirip kartını gösterir. yeni: { fikir, kaynak }. */
async function degistir(o, p, g, yeni, not, yedek = p.yedek) {
  const y = { gun: g.gun, ...yeni };
  if (p.onay && !(await defterdeDegis(o, g, y))) return ekran(o, p, { not: YAZILDI });
  const son = await yaz(o, { ...p, yedek, gunler: p.gunler.map((x) => (x === g ? y : x)) });
  await gunKarti(o, son, y, not);
}

/** Uzun iş tek mesajda ilerlesin: düğmeden gelmediyse önce mesajı açılır. */
async function bekle(o, metin) {
  const r = await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, o.messageId ? "editMessageText" : "sendMessage", { chat_id: o.chatId, text: metin, ...(o.messageId ? { message_id: o.messageId } : {}) });
  return { ...o, messageId: o.messageId || r?.result?.message_id };
}

/** Günün konusu istemine verilen yanıtsa uygular; değilse false. */
export async function planYaniti(o, istem, metin) {
  const [, tarih] = String(istem || "").match(new RegExp(`^${ISTEM} • #(\\d{4}-\\d\\d-\\d\\d)\n`)) || [];
  if (!tarih || metin.startsWith("/")) return false;
  const p = await oku(o), g = p?.gunler.find((x) => x.gun === tarih), fikir = metin.trim();
  if (!g) await ekran(o, p, { not: "ℹ️ Bu gün artık planda değil." });
  else if (!/\p{L}{2}/u.test(fikir) || fikir.length > HARF) await gunKarti(o, p, g, `⚠️ Konu yazıyla ve en çok ${HARF} harf olmalı. Yeniden dene.`);
  else await degistir(o, p, g, { fikir, kaynak: "kendi" }, "✅ Konuyu yazdım.");
  return true;
}

/** Plan komutuysa çalıştırıp true döner. */
export async function planKomutu(cmd, parts, o) {
  if (cmd !== "/plan") return false;
  const [, is = "", deger = ""] = parts, kv = o.env.CHAT_MEMORY;
  if (is === "ac" && !deger) await kv.delete("plan_kapali").then(async () => ekran(o, await oku(o), { kapali: false, not: "🟢 Her pazar 18:00'de gelecek haftanın planını getiririm." }));
  else if (is === "kapat") await kv.put("plan_kapali", "1").then(async () => ekran(o, await oku(o), { kapali: true, not: "⚪ Plan ve sabah hatırlatması kendiliğinden gelmez. Buradan istediğin zaman kurarsın." }));
  else if (is === "kur") {
    const eski = await oku(o); // eski bir mesajdaki "Baştan Kur" onaylanmış haftayı sessizce silmesin
    if (eski?.onay && eski.gunler.at(-1).gun > gun(Date.now())) return ekran(o, eski, { not: "ℹ️ Bu haftayı onayladın, baştan kurmadım. İstediğin güne basıp konusunu değiştirebilirsin." }).then(() => true);
    const o2 = await bekle(o, "🗓 Önümüzdeki yedi günün konularını hazırlıyorum, bir iki dakika sürebilir..."), p = await kur(o2);
    await ekran(o2, p || (await oku(o2)), { not: p ? "" : "⚠️ Yapay zekâ şu an yanıt vermedi, plan kurulamadı. Birazdan yeniden dene." });
  } else {
    const p = await oku(o), g = p?.gunler.find((x) => x.gun === deger);
    if (is === "onay" && p && !p.onay) {
      if (deger !== damga(p)) return ekran(o, p, { not: "ℹ️ Plan değişmiş, onaylamadım. Şu anki bu:" }).then(() => true);
      const sigmayan = await deftereYaz(o, p), son = await yaz(o, { ...p, onay: Date.now() });
      await ekran(o, son, { not: `✅ Plan onaylandı, konular günleriyle fikir defterinde.${sigmayan ? ` ${sigmayan} konu sığmadı, defter ${EN_COK} fikir alıyor.` : ""}` });
    } else if (!g || !["ac", "baska", "yaz", "bos"].includes(is)) await ekran(o, p);
    else if (is === "baska") {
      const o2 = p.yedek.length ? o : await bekle(o, "🔁 Bu güne başka bir konu arıyorum...");
      const [fikir, ...yedek] = p.yedek.length ? p.yedek : await o.a.planKonulari(o.env, 3);
      await (fikir ? degistir(o2, p, g, { fikir, kaynak: "yeni" }, "🔁 Yeni konu bu.", yedek) : gunKarti(o2, p, g, "⚠️ Şu an yeni bir konu bulamadım, birazdan yeniden dene."));
    } else if (is === "yaz") {
      await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", {
        chat_id: o.chatId,
        text: `${ISTEM} • #${g.gun}\n${gunYazi(g.gun)} ${ADLAR[haftaGunu(g.gun)]} gününün konusunu bu mesaja yanıt olarak yaz.`,
        reply_markup: { force_reply: true, input_field_placeholder: "Örn: Karda kalan postacı köye ilaç yetiştirir" },
      });
    } else if (is === "bos") await degistir(o, p, g, { fikir: "" }, "🗑 Bu günü boş bıraktım.");
    else await gunKarti(o, p, g);
  }
  return true;
}

// ───────── Kendiliğinden gelenler ─────────
const haberOku = (o) => o.a.kvGet(o.env, "plan_haber", {}, "json");
const haberYaz = (o, haber) => o.env.CHAT_MEMORY.put("plan_haber", JSON.stringify(haber));

/** Pazar akşamı ya da planın son günü yenisini önerir; onaylı planın konusunu, otomatik üretim kapalıysa sabah hatırlatır. */
export async function planZamanlayici(o) {
  const simdi = Date.now(), saat = ist(simdi).getUTCHours(), bugun = gun(simdi);
  if (saat !== ONERI_SAATI && saat !== SABAH_SAATI) return;
  const [kapali, haber, p] = await Promise.all([o.a.kvGet(o.env, "plan_kapali"), haberOku(o), oku(o)]);
  if (kapali) return;
  if (saat === ONERI_SAATI) {
    const sirasi = p ? p.gunler.at(-1).gun === bugun : haftaGunu(bugun) === 0;
    if (sirasi && haber.oneri !== bugun && !(await o.a.yazaraVer(o.env, "plan", { plan: true }))) await planHaberi(o);
    return;
  }
  const g = p?.onay && haber.sabah !== bugun && p.gunler.find((x) => x.gun === bugun && x.fikir);
  if (!g || (await otomatikMi(o)) || !(await fikirleriOku(o.a.kvGet, o.env)).some((f) => f.id === g.id)) return;
  await haberYaz(o, { ...haber, sabah: bugun }); // önce yazılır: mesaj yarıda kalırsa her turda yinelenmesin
  await ciz(
    o,
    ["🗓 <b>BUGÜNÜN VİDEOSU</b>", `<blockquote>${e(kisa(g.fikir, 600))}</blockquote>`, "Senaryosunu yazıp kuyruğa koyarım, podu sen açarsın."],
    [[dugme("🎬 Senaryosunu Yaz", `+/fikir uret ${g.id}`, "success")], [dugme("🗓 Plan", "+/plan"), dugme("🔕 Hatırlatma", "+/plan kapat")]]
  );
}
export async function planHaberi(o) {
  const haber = await haberOku(o), bugun = gun(Date.now());
  if (haber.oneri === bugun) return;
  await haberYaz(o, { ...haber, oneri: bugun });
  const p = await kur(o);
  if (p) await ekran(o, p, { haber: true });
}
