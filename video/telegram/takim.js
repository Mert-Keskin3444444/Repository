/**
 * Ayar takımları (/takim): video ayarlarını bir adla saklar, hepsine tek dokunuşla geçilir. İstenirse otopilot da bir takımla üretir.
 *
 * Takımda yalnız videonun görünüşü ve sesi durur: ayar.js VIDEO_AYAR'ın görünen alanları ve isteğe bağlı bir tarz. Yayın modu, para, kota ve
 * hesaplar buraya girmez. Alanlar tablodan okunur: tabloya eklenen ayar takıma kendiliğinden girer, tablodan ya da tarzlardan kalkan değer
 * varsayılana döner. Hazır takımlar yalnız öneridir, Mert eklemeden kaydedilmez; eklemek de geçmek değildir.
 * Kayıtlar: takimlar [{ id, ad, a: { alan: değer }, tarz? }], otofabrika_takim: süren otomatik üretimin takımı (otopilot yazar, elle başlatma siler).
 */
import { acikAyarlar, ayarOzeti, ayarYaz, degerBul, VIDEO_AYAR } from "./ayar.js";
import { ANA, ciz, dugme, e, parcala } from "./panel.js";
import { GRUPLAR } from "./tarz.js";
import { K } from "./tembel.js";

export const ISTEM = "🎚 Takımın adını yaz";
const EN_COK = 8, AD_HARF = 24;
const HAZIR = {
  korku: { ad: "Gece Korku", a: { anlatici: "korku", kurgu: "sinema" }, tarz: "korku" },
  masal: { ad: "Çocuk Masalı", a: { anlatici: "masal", cins: "kadin" }, tarz: "pixar" },
  belgesel: { ad: "Doğa Belgeseli", a: { anlatici: "belgesel", muzik: "kisik" }, tarz: "doga" },
};

const listele = (x) => (Array.isArray(x) ? x : []);
const oku = async (env, kvGet) => listele(await kvGet(env, "takimlar", [], "json"));
const oOku = (o) => oku(o.env, o.a.kvGet);
const yaz = (o, l) => o.env.CHAT_MEMORY.put("takimlar", JSON.stringify(l));
const sade = (x) => String(x || "").toLocaleLowerCase("tr").replace(/[^\p{L}\d]+/gu, " ").trim();
const adTemizle = (x) => [...String(x || "").replace(/\s+/g, " ").trim()].slice(0, AD_HARF).join("").trim();

/** Takımın bugün geçerli ayarları; kayıtta olmayan ya da artık bulunmayan değer varsayılandır. */
const degerleri = (t) => Object.fromEntries(acikAyarlar().map(([k, x]) => [k, degerBul(k, t.a?.[k]) || x.varsayilan]));
const simdiki = (ayar) => Object.fromEntries(acikAyarlar().map(([k]) => [k, String(ayar[k])]));
const ayniMi = (t, ayar) => Object.entries(degerleri(t)).every(([k, d]) => String(ayar[k]) === d);
const tarzi = (o, t) => (Object.hasOwn(o.a.TARZLAR, t.tarz || "") ? t.tarz : "");
/** Varsayılandan farklı ayarlar ve tarz, kısa. */
function ozet(o, t) {
  const d = degerleri(t), farkli = acikAyarlar().filter(([k, x]) => !["yayin", "sure", "res"].includes(k) && d[k] !== x.varsayilan).map(([k]) => VIDEO_AYAR[k].degerler[d[k]].ad);
  return [ayarOzeti(d), ...farkli, tarzi(o, t) && `tarz ${o.a.TARZLAR[t.tarz].ad}`].filter(Boolean).join(" • ");
}

// ───────── Otomatik üretim ─────────
/** Ekibin deneme videosu (otopilot.js): Mert'in o günkü ayarları, 15 saniye, ekin adını taşıdığı tarz. Takımlar listesinde görünmez. Konusunu
 * Mert'in fikir defterinden almaz (fabrikaKonusu), motorun en zorlandığı insanları ister. */
export const DENEME_TAKIMI = "deneme:";
export const DENEME_KONUSU = {
  duygu: "Kahraman tek bir yetişkin olsun ve elleriyle yakından görünen bir iş yapsın: bir şeyi bağlasın, onarsın ya da yoğursun.",
  macera: "Aynı sahnelerde iki insan ve bir hayvan birlikte görünsün; eski bir kentin taş zemininde yürüsünler.",
  tarih: "Kahraman bir çocuk ya da yaşlı bir insan olsun; sonunda üç kişi aynı karede görünsün.",
};
/** Takımla başlatılmış otomatik üretimin ayarı; takım yoksa ya da silindiyse verilen ayarın kendisi. */
export async function takimliAyar(env, kvGet, ayar) {
  const id = await kvGet(env, "otofabrika_takim");
  // "deneme:macera,tarih": aynı podda arka arkaya çizilen filmler ayrı tarzdadır. Kalan, film podun eline verilince düşer: iki kaldıysa ilk, bir kaldıysa son tarz.
  const tarzlar = id?.startsWith(DENEME_TAKIMI) ? id.slice(DENEME_TAKIMI.length).split(",").map((x) => x.trim()).filter(Boolean) : [];
  const tarz = tarzlar.length > 1 ? tarzlar[Math.max(0, tarzlar.length - Math.max(1, Number(await kvGet(env, "otofabrika_kalan", "0")) || 0))] : tarzlar[0];
  if (tarz) return { ...ayar, sure: 15, sahne: 3, takim: "Deneme", takimTarz: tarz, deneme: DENEME_KONUSU[tarz] };
  const t = id && (await oku(env, kvGet)).find((x) => x.id === id);
  if (!t) return ayar;
  const d = degerleri(t), sure = Number(d.sure);
  return { ...ayar, ...d, sure, sahne: Math.ceil(sure / 5), takim: t.ad, ...(t.tarz ? { takimTarz: t.tarz } : {}) };
}
/** Otomatik üretim başlarken: otopilot bağlı takımı, elle başlatma boşu yazar. Değişmediyse KV'ye dokunulmaz. */
export async function uretimTakimi(o, id = "") {
  const eski = (await o.a.kvGet(o.env, "otofabrika_takim")) || "";
  if (eski !== id) await (id ? o.env.CHAT_MEMORY.put("otofabrika_takim", id) : o.env.CHAT_MEMORY.delete("otofabrika_takim"));
}
export const takimAdi = async (o, id) => (id && (await oOku(o)).find((t) => t.id === id)?.ad) || "";
/** Otopilotun takım seçme ekranı. */
export async function takimSecEkrani(o, secili) {
  const l = await oOku(o);
  await ciz(
    o,
    ["🎚 <b>OTOPİLOTUN TAKIMI</b>", "", "Otopilot videoları seçtiğin takımın ayarlarıyla üretir. Kendi başlattığın videolar bundan etkilenmez.", "", ...l.map((t) => `<b>${e(t.ad)}</b>: ${e(ozet(o, t))}`), l.length ? null : "Henüz takımın yok."],
    [
      ...parcala(l.map((t) => dugme(`${t.id === secili ? "✅ " : ""}${t.ad}`, `/otopilot takim ${t.id}`)), 2),
      [dugme(`${l.some((t) => t.id === secili) ? "" : "✅ "}🎛 O Günkü Video Ayarları`, "/otopilot takim yok")],
      [dugme("🎚 Ayar Takımları", "/takim"), dugme("⬅ Otopilot", "/otopilot secenek")],
      [ANA],
    ]
  );
}

// ───────── Ekranlar ─────────
const hazirTuslari = (l) => (l.length >= EN_COK ? [] : Object.entries(HAZIR).filter(([, h]) => !l.some((t) => sade(t.ad) === sade(h.ad))).map(([k, h]) => dugme(`➕ ${h.ad}`, `/takim hazir ${k}`)));

async function ekran(o, { not = "", l, ayar, ek = [] } = {}) {
  l ??= await oOku(o);
  ayar ??= await o.a.sihirbazAyar(o.env);
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      "🎚 <b>AYAR TAKIMLARI</b>",
      "",
      ...(l.length
        ? [...l.map((t) => `${ayniMi(t, ayar) ? "✅ " : ""}<b>${e(t.ad)}</b>: ${e(ozet(o, t))}`), "", "Takıma dokun, yeni videoların ayarları hemen ona geçsin."]
        : ["Kalite, süre, ses ve altyazı ayarlarını bir adla sakla, sonra hepsine tek dokunuşla geç.", "", "Hazır takımlardan birini ekleyebilir ya da şimdiki ayarlarını kaydedebilirsin. Ekleyince ayarların değişmez."]),
      l.length ? `<i>Yazman da yeter: "${e(l[0].ad)} takımına geç"</i>` : null,
    ],
    [
      ...ek,
      ...parcala(l.map((t) => dugme(`${ayniMi(t, ayar) ? "✅ " : ""}${t.ad}`, `/takim gec ${t.id}`)), 2),
      ...(l.length ? [] : parcala(hazirTuslari(l), 2)),
      [dugme("💾 Şimdiki Ayarları Kaydet", "/takim yaz"), ...(l.length ? [dugme("✏️ Düzenle", "/takim duzen")] : [])],
      [dugme("🎛 Video Ayarları", "/video_ayar"), dugme("⬅ Yeni Video", "/kat_video")],
      [ANA],
    ]
  );
}

async function duzenEkrani(o, not = "") {
  const l = await oOku(o);
  await ciz(
    o,
    [not ? `${not}\n` : null, "✏️ <b>TAKIMLARI DÜZENLE</b>", "", l.length ? "Tarzını seçmek, yenilemek ya da silmek istediğin takıma dokun." : "Takımın yok.", hazirTuslari(l).length ? "➕ olanlar hazır takımlardır." : null],
    [...parcala(l.map((t) => dugme(t.ad, `/takim ac ${t.id}`)), 2), ...parcala(hazirTuslari(l), 2), [dugme("⬅ Ayar Takımları", "/takim"), ANA]]
  );
}

const takimEkrani = (o, t, not = "") =>
  ciz(
    o,
    [
      not ? `${not}\n` : null,
      `🎚 <b>${e(t.ad)}</b>`,
      "",
      ...acikAyarlar().map(([k, x]) => `${x.ad}: <b>${x.degerler[degerleri(t)[k]].ad}</b>`),
      `🎨 Tarz: <b>${tarzi(o, t) ? o.a.TARZLAR[t.tarz].ad : "serbest"}</b>`,
      "",
      "Tarz seçiliyse takıma geçince o tarzda konular önerebilirim, otopilot da bu takımla o tarzda üretir.",
    ],
    [
      [dugme("▶️ Bu Takıma Geç", `/takim gec ${t.id}`, "primary")],
      [dugme("🎨 Tarzını Seç", `/takim tarz ${t.id}`), dugme("💾 Şimdiki Ayarlarla Yenile", `/takim yenile ${t.id}`)],
      [dugme("🗑 Sil", `/takim sil ${t.id}`, "danger"), dugme("⬅ Düzenle", "/takim duzen")],
      [ANA],
    ]
  );

function tarzEkrani(o, t, sekme) {
  const grup = Object.hasOwn(GRUPLAR, sekme) ? sekme : o.a.TARZLAR[tarzi(o, t)]?.grup || "gercek";
  return ciz(
    o,
    [`🎨 <b>${e(t.ad)}</b> takımının tarzı`, "", "Serbest kalırsa tarza her videoda konuya göre ben karar veririm."],
    [
      ...parcala(Object.entries(GRUPLAR).map(([k, ad]) => dugme(`${k === grup ? "👉 " : ""}${ad}`, `/takim tarz ${t.id} ${k}`)), 3),
      ...parcala(Object.entries(o.a.TARZLAR).filter(([, x]) => x.grup === grup).map(([k, x]) => dugme(`${k === t.tarz ? "✅ " : ""}${x.ad}`, `/takim koy ${t.id} ${k}`)), 2),
      [dugme(`${tarzi(o, t) ? "" : "✅ "}🎲 Serbest`, `/takim koy ${t.id} yok`), dugme("⬅ Takım", `/takim ac ${t.id}`)],
      [ANA],
    ]
  );
}

// ───────── İşler ─────────
async function gec(o, t, l) {
  let ayar = await o.a.sihirbazAyar(o.env);
  for (const [k, d] of Object.entries(degerleri(t))) ayar = await ayarYaz(o, ayar, k, d);
  const k = tarzi(o, t);
  await ekran(o, { l, ayar, not: `✅ <b>${e(t.ad)}</b> takımına geçtin. Bundan sonra eklenen videolarda geçerli.`, ek: k ? [[dugme(`💡 ${o.a.TARZLAR[k].ad} Konuları Öner`, `/uret_tarz ${k}`, "primary")]] : [] });
}

/** Aynı adlı takım varsa yenilenir (tarzı kalır), yoksa eklenir. */
async function kaydet(o, ham) {
  const ad = adTemizle(ham), l = await oOku(o);
  if (!sade(ad)) return ekran(o, { l, not: "⚠️ Takım için bir ad yaz." });
  const eski = l.find((t) => sade(t.ad) === sade(ad));
  if (!eski && l.length >= EN_COK) return ekran(o, { l, not: `⚠️ En çok ${EN_COK} takım saklanır. Yer açmak için Düzenle'den birini sil.` });
  const ayar = await o.a.sihirbazAyar(o.env), a = simdiki(ayar);
  const yeni = eski ? l.map((t) => (t === eski ? { ...t, a } : t)) : [...l, { id: Date.now().toString(36), ad, a }];
  await yaz(o, yeni);
  await ekran(o, { l: yeni, ayar, not: `✅ Şimdiki ayarların <b>${e(eski?.ad || ad)}</b> takımına kaydedildi.` });
}

export async function takimYaniti(o, istem, metin) {
  if (!String(istem || "").startsWith(ISTEM) || metin.startsWith("/")) return false;
  await kaydet(o, metin);
  return true;
}

const BASKA_SEY = K.iu`fikir|fikr|defter|konu|video|taslak|senaryo|başlık|hatırlat|(?<!\p{L})not(?!\p{L})`;
/** "korku takımına geç", "bunu masal diye kaydet". Adı geçen takım yoksa false: yazı başka bir şey anlatıyordur. */
export async function takimSozu(o, metin) {
  const m = String(metin || "").trim();
  const kayit = m.match(/^(?:bunu|bunlar[ıi]|(?:bu|şu ?anki|şimdiki) ayarlar[ıi](?:m[ıi])?|ayarlar[ıi](?:m[ıi])?)\s+["“']?(.{2,40}?)["”']?\s+(?:diye|ad[ıi]yla|tak[ıi]m[ıi] olarak)\s+(?:kaydet|sakla)[.!]?$/iu);
  // "bunu fikir diye kaydet" ayarlardan söz etmiyordur.
  if (kayit && !(/^bun/iu.test(m) && BASKA_SEY.test(kayit[1]))) return kaydet(o, kayit[1].replace(/\s+tak[ıi]m[ıi]$/iu, "")).then(() => true);
  const soz = sade(m.match(/^["“']?(.{2,40}?)["”']?\s+tak[ıi]m[ıi](?:na\s+geç|n[ıi]\s+(?:kullan|seç|aç))[.!]?$/iu)?.[1]);
  if (!soz) return false;
  const l = await oOku(o), uyan = l.filter((t) => ` ${sade(t.ad)} `.includes(` ${soz} `)), t = l.find((x) => sade(x.ad) === soz) || (uyan.length === 1 ? uyan[0] : null);
  if (t) await gec(o, t, l);
  else if (uyan.length) await ekran(o, { l, not: "Bu ada uyan birden çok takım var, hangisi?" });
  else return false;
  return true;
}

export async function takimKomutu(cmd, parts, o) {
  if (cmd !== "/takim") return false;
  const [, is = "", id = "", deger = ""] = parts;
  if (is === "yaz") {
    await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", {
      chat_id: o.chatId,
      text: `${ISTEM}, bu mesaja yanıt olarak.\nŞimdiki video ayarların bu adla saklanır. Var olan bir adı yazarsan o takım yenilenir.`,
      reply_markup: { force_reply: true, input_field_placeholder: "Örn: Gece Korku" },
    });
    return true;
  }
  if (is === "duzen") return duzenEkrani(o).then(() => true);
  const l = await oOku(o);
  if (is === "hazir" && Object.hasOwn(HAZIR, id)) {
    const h = HAZIR[id];
    const var_ = l.find((t) => sade(t.ad) === sade(h.ad));
    if (!var_ && l.length >= EN_COK) await ekran(o, { l, not: `⚠️ En çok ${EN_COK} takım saklanır.` });
    else {
      const t = var_ || { id: Date.now().toString(36), ...h, a: degerleri(h) };
      if (!var_) await yaz(o, [...l, t]);
      await takimEkrani(o, t, var_ ? "" : "✅ Eklendi. Video ayarların değişmedi, geçmek için düğmeye bas.");
    }
    return true;
  }
  const t = l.find((x) => x.id === id);
  if (!is) await ekran(o, { l });
  else if (!t) await ekran(o, { l, not: "Bu takım artık yok." });
  else if (is === "gec") await gec(o, t, l);
  else if (is === "tarz") await tarzEkrani(o, t, deger);
  else if (is === "sil") {
    await yaz(o, l.filter((x) => x !== t));
    await duzenEkrani(o, `🗑 <b>${e(t.ad)}</b> silindi. Video ayarların değişmedi.`);
  } else if (is === "yenile" || (is === "koy" && (deger === "yok" || Object.hasOwn(o.a.TARZLAR, deger)))) {
    const { tarz, ...kalan } = t;
    const yeni = is === "yenile" ? { ...t, a: simdiki(await o.a.sihirbazAyar(o.env)) } : deger === "yok" ? kalan : { ...kalan, tarz: deger };
    await yaz(o, l.map((x) => (x === t ? yeni : x)));
    await takimEkrani(o, yeni, "✅ Kaydedildi.");
  } else await takimEkrani(o, t);
  return true;
}
