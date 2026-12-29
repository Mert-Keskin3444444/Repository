/**
 * Fikir defteri (/fikir): Mert aklına geleni yazar, Otopilot ve Oto-Fabrika konuyu önce buradan, sırayla alır; defter boşsa konuyu bot bulur.
 *
 * Fikir ancak senaryosu üretime verilince defterden düşer. Yazılamayan fikir bir süre bekler, sıra ötekilere geçer; üç kez olursa atlanır.
 * Kayıtlar: fikirler [{ id, metin, ts, grup, olmadi, bekle: bundan önce yeniden denenmez, son: özel günün fikri bundan sonra üretilmez, gun: haftalık planın (plan.js) günü, ondan önce üretilmez }], fikir_kapali "1" (otomatik üretim deftere bakmaz), fikir_silinen { sira, fikir }.
 */
import { ANA, ciz, dugme, e, gun, kisa, parcala, tarih } from "./panel.js";

export const EN_COK = 50;
const HARF = 4000;
const SAYFA = 10;
const EN_COK_DENEME = 3;
const BEKLEME_SAAT = [1, 6, 0]; // yapay zekâ susunca bütün fikirler birkaç dakikada hakkını tüketmesin
export const ISTEM = "💡 Fikrini yaz";

export const fikirleriOku = async (kvGet, env) => (await kvGet(env, "fikirler", [], "json")) || [];
const yaz = (env, liste) => env.CHAT_MEMORY.put("fikirler", JSON.stringify(liste));
export const fikirleriYaz = yaz;

const gunuGecti = (f) => f.son < Date.now();
const gunuGelmedi = (f) => f.gun > gun(Date.now());
const atlanir = (f) => (f.olmadi || 0) >= EN_COK_DENEME || gunuGecti(f);

// ───────── Üretimin kullandıkları ─────────
/** Otomatik üretimin sıradaki konusu; defter boşsa ya da Mert kapattıysa boş. */
export async function siradakiFikir(env, kvGet) {
  const [liste, kapali] = await Promise.all([fikirleriOku(kvGet, env), kvGet(env, "fikir_kapali")]);
  if (kapali) return "";
  const uygun = liste.filter((f) => !atlanir(f) && !gunuGelmedi(f) && !(f.bekle > Date.now()));
  return (uygun.filter((f) => f.gun).sort((x, y) => x.gun.localeCompare(y.gun))[0] || uygun[0])?.metin || "";
}
export const fikirDuruyor = async (env, kvGet, metin) => (await fikirleriOku(kvGet, env)).some((f) => f.metin === metin);
/** Senaryosu üretime verilen konu defterdeyse düşer. */
export async function fikirKullanildi(env, kvGet, metin) {
  const liste = await fikirleriOku(kvGet, env);
  if (liste.some((f) => f.metin === metin)) await yaz(env, liste.filter((f) => f.metin !== metin));
}
/** Senaryosu yazılamadı: kusur fikirde de olabilir yapay zekâda da. */
export async function fikirOlmadi(env, kvGet, metin) {
  const liste = await fikirleriOku(kvGet, env);
  const say = (f) => ({ ...f, olmadi: (f.olmadi || 0) + 1, bekle: Date.now() + (BEKLEME_SAAT[f.olmadi || 0] || 0) * 3600000 });
  if (liste.some((f) => f.metin === metin)) await yaz(env, liste.map((f) => (f.metin === metin ? say(f) : f)));
}
/** Otomatik üretimin sıradaki konusu yapar; kimliğini, defter kapalı ya da doluysa boş döner. */
export async function fikriOneKoy(env, kvGet, metin, son) {
  const [liste, kapali] = await Promise.all([fikirleriOku(kvGet, env), kvGet(env, "fikir_kapali")]);
  if (kapali || liste.length >= EN_COK) return "";
  const ts = Date.now(), grup = ts.toString(36), id = `${grup}0`;
  await yaz(env, [{ id, metin, ts, grup, son }, ...liste]);
  return id;
}
/** Otopilot ve Oto-Fabrika ekranlarının satırı; alınacak fikir yoksa null. */
export async function fikirSatiri(o) {
  const f = await siradakiFikir(o.env, o.a.kvGet);
  return f ? `💡 Sıradaki konu defterinden: <i>${e(kisa(f, 120))}</i>` : null;
}

// ───────── Yazıdan fikre ─────────
const MADDE = /^(?:[-•*–]|\d{1,2}[.)])\s+/;
/** Bir mesajdaki fikirler. Maddeliyse her madde, boş satırla ayrılmışsa her paragraf, değilse her satır; yarım kalan satır öncekine eklenir. */
export function fikirlereBol(metin) {
  const satirlar = String(metin || "").replace(/\r/g, "").split("\n").map((s) => s.trim());
  const maddeli = satirlar.some((s) => MADDE.test(s));
  const paragrafli = !maddeli && satirlar.some((s, i) => !s && i > 0 && i < satirlar.length - 1);
  const liste = [];
  let yeni = true;
  for (const s of satirlar) {
    if (!s) { yeni = true; continue; }
    const devam = maddeli ? !MADDE.test(s) : paragrafli ? !yeni : /^\p{Ll}/u.test(s) || /,$/.test(liste.at(-1) || "");
    if (devam && liste.length) liste[liste.length - 1] += ` ${s}`;
    else liste.push(s.replace(MADDE, ""));
    yeni = false;
  }
  return liste.map((x) => x.slice(0, HARF)).filter((x) => /\p{L}{2}/u.test(x));
}

const KIME = "(?:fikirler(?:im)?e|fikir defter(?:ime|ine|e)|defter(?:ime|e))", KOY = "(?:ekle|yaz|kaydet|koy|not et)";
const YAZILIS = [
  /^(?:(?:yeni|bir|şu|bu) )*(?:fikir(?:ler(?:im)?)?|fikrim)(?: şu)?\s*:\s*/u,
  new RegExp(`^(?:(?:bunu|şunu|bunları|şunları) )?${KIME} (?:(?:bunu|şunu|bunları|şunları) )?${KOY}(?:\\s*[:,.]\\s*|\\s+)`, "u"),
];
const SONDA = new RegExp(`[\\s,.;:]+(?:(?:bunu|şunu|bunları|bu) )?(?:da )?${KIME} ${KOY}[.!]*$`, "u");
const BOS = /^(?:(?:bunu|şunu|onu|bunları|şunları|onları|bu|şu|o|fikri|fikirleri|mesajı|da|de|lütfen)(?!\p{L})[\s,.:;!]*)*$/u;
/** "fikir: ..." ya da "... bunu fikirlere ekle" diye yazılan mesajdaki fikir; öyle değilse boş, fikrin kendisi yazılmamışsa null. */
export function fikirYazisi(metin) {
  const m = String(metin || "").trim(), kucuk = m.toLocaleLowerCase("tr"); // boyu değişmez, kesim asıl yazıdan yapılır
  if (m.startsWith("/")) return "";
  const bas = YAZILIS.map((d) => kucuk.match(d)?.[0].length).find(Boolean);
  const son = ` ${kucuk}`.search(SONDA);
  if (!bas && son < 0) return "";
  const fikir = bas ? m.slice(bas) : m.slice(0, Math.max(0, son - 1));
  return BOS.test(fikir.toLocaleLowerCase("tr")) ? null : fikir;
}

// ───────── Ekranlar ─────────
const gunAy = (g) => `${g.slice(8)}.${g.slice(5, 7)}`;
const bul = (liste, id) => liste.findIndex((f) => f.id === id);

async function defter(o, { not = "", sayfa = 0, liste: eldeki, kapali: yeniKapali, tuslar = [] } = {}) {
  const [okunan, kapaliKv] = await Promise.all([eldeki || fikirleriOku(o.a.kvGet, o.env), o.a.kvGet(o.env, "fikir_kapali")]);
  const kapali = yeniKapali ?? Boolean(kapaliKv);
  const son = Math.max(0, Math.ceil(okunan.length / SAYFA) - 1), s = Math.min(Math.max(0, sayfa), son);
  const gorunen = okunan.slice(s * SAYFA, (s + 1) * SAYFA);
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      `💡 <b>FİKİR DEFTERİ</b>${okunan.length ? `  •  ${okunan.length} fikir` : ""}`,
      kapali ? "Otomatik üretim deftere bakmıyor, konuyu kendisi buluyor." : "Aklına geleni yaz, dursun. Otopilot ve Oto-Fabrika konuyu sırayla buradan alır; defter boşalınca ben bulurum.",
      "",
      ...(gorunen.length ? gorunen.map((f, i) => `<b>${s * SAYFA + i + 1}.</b> ${gunuGecti(f) ? "⌛ " : atlanir(f) ? "⚠️ " : f.gun ? `📅 ${gunAy(f.gun)} ` : ""}${e(kisa(f.metin, 140))}`) : ["Defter boş. Eklemek için düğmeye bas ya da düz yaz:", "<i>fikir: karda kalan postacı köye ilaç yetiştirir</i>"]),
      gorunen.length ? "\n<i>Üretmek, öne almak ya da silmek için numarasına bas.</i>" : null,
    ],
    [
      ...tuslar,
      [dugme("➕ Fikir Ekle", "/fikir yaz", "primary")],
      [dugme("🗓 Haftalık Plan", "/plan"), dugme("🎉 Özel Günler", "/gunler")],
      [dugme("🔭 İlham Kanalları", "/ilham")],
      ...parcala(gorunen.map((f, i) => dugme(`${s * SAYFA + i + 1}`, `/fikir ac ${f.id}`)), 5),
      son ? [s ? dugme("⬅ Önceki", `/fikir s ${s - 1}`) : null, s < son ? dugme("Sonraki ➡", `/fikir s ${s + 1}`) : null].filter(Boolean) : null,
      [dugme(kapali ? "⚪ Otomatik üretim buradan alsın" : "🟢 Otomatik üretim buradan alır", `/fikir oto ${kapali ? "ac" : "kapat"}`)],
      [dugme("✈️ Otopilot", "/otopilot"), dugme("🪄 Yeni Video", "/kat_video"), ANA],
    ]
  );
}

async function fikirKarti(o, liste, sira) {
  const f = liste[sira];
  await ciz(
    o,
    [
      `💡 <b>${sira + 1}. FİKİR</b>`,
      `<blockquote expandable>${e(f.metin.slice(0, 3000))}</blockquote>`,
      gunuGecti(f) ? "⌛ Özel günü geçti, otomatik üretim bunu atlıyor. Öne alırsan yine de üretir." : atlanir(f) ? "⚠️ Senaryosu üç kez yazılamadı, otomatik üretim bunu atlıyor. Öne alırsan yeniden dener." : f.bekle > Date.now() ? `⏳ Senaryosu yazılamadı, ${tarih(f.bekle)} sonrasında yeniden denenir.` : f.gun ? `📅 Haftalık planda ${gunAy(f.gun)} gününün konusu.` : null,
      "🎬 Senaryosunu yazıp kuyruğa koyarım. Pod açılmaz, ücret yazmaz.",
    ],
    [
      [dugme("🎬 Senaryosunu Yaz", `/fikir uret ${f.id}`, "success")],
      [sira || f.olmadi || f.gun || gunuGecti(f) ? dugme("⬆️ En Öne Al", `/fikir bas ${f.id}`) : null, dugme("🗑 Sil", `/fikir sil ${f.id}`)].filter(Boolean),
      [dugme("⬅ Defter", "/fikir"), ANA],
    ]
  );
}

export async function fikirEkle(o, metin) {
  const liste = await fikirleriOku(o.a.kvGet, o.env);
  const ayni = (x) => x.toLocaleLowerCase("tr").replace(/[^\p{L}\d]+/gu, " ").trim();
  const elde = new Set(liste.map((f) => ayni(f.metin)));
  const ts = Date.now(), grup = ts.toString(36);
  const bolunen = fikirlereBol(metin), gelen = bolunen.filter((x) => !elde.has(ayni(x)) && elde.add(ayni(x)));
  const yeniler = gelen.slice(0, Math.max(0, EN_COK - liste.length)).map((m, i) => ({ id: `${grup}${i.toString(36)}`, metin: m, ts, grup }));
  if (!bolunen.length) return defter(o, { liste, not: "⚠️ Bu mesajda yazıya dönen bir fikir göremedim." });
  if (!yeniler.length) return defter(o, { liste, not: gelen.length ? `⚠️ Defter dolu (${EN_COK} fikir). Yer açmak için birini sil ya da üret.` : "ℹ️ Bu zaten defterinde." });
  const son = [...liste, ...yeniler];
  await yaz(o.env, son);
  const sigmayan = gelen.length - yeniler.length;
  await defter(o, {
    liste: son,
    sayfa: Math.floor((son.length - 1) / SAYFA),
    not: `✅ ${yeniler.length > 1 ? `${yeniler.length} fikir` : `${son.length}. sıraya`} eklendi.${sigmayan ? ` ${sigmayan} tanesi sığmadı, defter ${EN_COK} fikir alıyor.` : ""}`,
    tuslar: [yeniler.length > 1 ? [dugme("🔗 Bunların Hepsi Tek Fikir", `/fikir bir ${grup}`)] : [dugme("🎬 Senaryosunu Hemen Yaz", `/fikir uret ${yeniler[0].id}`, "success")]],
  });
}

/** Fikir istemine verilen yanıt, "fikir: ..." diye yazılan mesaj ya da defteri soran söz. Öyle değilse false döner. */
export async function fikirYaniti(o, yanitlanan, metin) {
  if (/^(?:fikirler(?:im)?|fikir defter(?:i|im))$/.test(metin.trim().toLocaleLowerCase("tr"))) return defter(o).then(() => true);
  let fikir = String(yanitlanan?.text || "").startsWith(ISTEM) && !metin.startsWith("/") ? metin : fikirYazisi(metin);
  if (fikir === "") return false;
  if (fikir === null && !yanitlanan?.from?.is_bot) fikir = yanitlanan?.text; // kendi mesajına yanıt verip "bunu deftere yaz" dedi
  await (fikir ? fikirEkle(o, fikir) : defter(o, { not: "ℹ️ Hangi fikri yazacağımı göremedim. Fikri de aynı mesaja yaz." }));
  return true;
}

/** Fikir komutuysa çalıştırıp true döner. */
export async function fikirKomutu(cmd, parts, o) {
  if (cmd !== "/fikir" && cmd !== "/fikirler") return false;
  const [, is = "", deger = ""] = parts, kv = o.env.CHAT_MEMORY, tek = parts.length <= 3;
  const kimlikli = tek && ["ac", "uret", "bas", "sil", "bir"].includes(is) && /^[a-z\d]{6,12}$/.test(deger);
  if (!is) await defter(o);
  else if (is === "yaz" && !deger) {
    await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", {
      chat_id: o.chatId,
      text: `${ISTEM}, bu mesaja yanıt olarak gönder.\nBirkaç fikrin varsa her birini ayrı satıra yaz. Uzun bir hikâye anlatacaksan satır atlamadan yaz.`,
      reply_markup: { force_reply: true, input_field_placeholder: "Örn: Karda kalan postacı köye ilaç yetiştirir" },
    });
  } else if (is === "s" && tek) await defter(o, { sayfa: Number(deger) || 0 });
  else if (is === "oto" && /^(ac|kapat)$/.test(deger)) {
    const ac = deger === "ac";
    await (ac ? kv.delete("fikir_kapali") : kv.put("fikir_kapali", "1"));
    await defter(o, { kapali: !ac, not: ac ? "🟢 Otomatik üretim konuyu önce buradan alır." : "⚪ Defter duruyor, otomatik üretim ona bakmaz. Fikri kendin açıp yazdırabilirsin." });
  } else if (is === "geri" && !deger) {
    const x = await o.a.kvGet(o.env, "fikir_silinen", null, "json"), liste = await fikirleriOku(o.a.kvGet, o.env);
    if (!x || bul(liste, x.fikir.id) >= 0) return defter(o, { liste, not: "Geri alınacak fikir yok." }).then(() => true);
    liste.splice(x.sira, 0, x.fikir);
    await yaz(o.env, liste);
    await kv.delete("fikir_silinen");
    await defter(o, { liste, not: "↩️ Fikir yerine döndü." });
  } else if (kimlikli) {
    const liste = await fikirleriOku(o.a.kvGet, o.env);
    const sira = is === "bir" ? liste.findIndex((f) => f.grup === deger) : bul(liste, deger), f = liste[sira];
    if (!f) await defter(o, { liste, not: "Bu fikir artık defterde değil." });
    else if (is === "ac") await fikirKarti(o, liste, sira);
    else if (is === "uret") await o.a.konuyuYaz(o, f.metin); // kuyruğa girince defterden düşer
    else if (is === "bas") {
      const { olmadi, bekle, son, gun: _, ...temiz } = f, yeni = [temiz, ...liste.filter((x) => x !== f)];
      await yaz(o.env, yeni);
      await defter(o, { liste: yeni, not: "⬆️ En öne aldım, otomatik üretim sırada bunu kullanır." });
    } else if (is === "sil") {
      const yeni = liste.filter((x) => x !== f);
      await Promise.all([yaz(o.env, yeni), kv.put("fikir_silinen", JSON.stringify({ sira, fikir: f }), { expirationTtl: 86400 })]);
      await defter(o, { liste: yeni, not: `🗑 Silindi: ${e(kisa(f.metin, 80))}`, tuslar: [[dugme("↩️ Geri Al", "/fikir geri")]] });
    } else {
      const parcalar = liste.filter((x) => x.grup === deger);
      const yeni = liste.filter((x) => x.grup !== deger || x === f).map((x) => (x === f ? { ...f, metin: parcalar.map((p) => p.metin).join(" ").slice(0, HARF) } : x));
      await yaz(o.env, yeni);
      await defter(o, { liste: yeni, not: "🔗 Tek fikir yaptım." });
    }
  } else await fikirEkle(o, parts.slice(1).join(" "));
  return true;
}
