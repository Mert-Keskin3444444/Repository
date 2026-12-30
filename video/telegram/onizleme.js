/**
 * Sahne önizlemesi: kuyruktaki işin sahnelerini pod açmadan çizip Telegram'a albüm olarak yollar. Beğenilmeyen senaryo,
 * GPU'ya para yazılmadan değiştirilir.
 *
 * Worker'ın kendi AI bağlantısı podun kare modelinin aynısını (FLUX.2 klein 4B) ücretsiz günlük haktan çalıştırır. Pod daha büyük
 * çizer, kareleri denetler ve kusurluyu yeniden çizer: buradaki resim taslaktır, videonun son hâli değildir.
 *
 * Resimlerin altındaki numara tek sahneyi değiştirir (/sahne): Mert ne istediğini yazar, istek.js yalnız o sahnenin sözünü ve tarifini
 * düzeltir, yalnız o kare yeniden çizilir. Düğme ve istem sahnenin izini taşır: senaryo arada değiştiyse eski düğme yenisini bozmaz.
 *
 * Site de aynı resimleri gösterir. Resimlerin tek deposu Telegram olduğu için sitede çizilen albüm sohbete de düşer.
 */
import { resimIndir } from "./foto.js";
import { baytlar } from "./kv.js";
import { ANA, aradaDegisen, ciz, dugme, e, isDegistir, kisa, sabitNotu } from "./panel.js";

const MODEL = "@cf/black-forest-labs/flux-2-klein-4b";
const EN_COK_KARE = 6;
// Kare başına 104 nöron, günlük ücretsiz hak 10.000 ve senaryoyu yazan modellerle ortak: önizleme en çok beşte birini harcar.
const GUNLUK_CIZIM = 18;
const CIZIM_MS = 60000;
const SAKLA_SN = 7 * 86400;
const SAYAC = "onizleme_gun";
const GUN_DOLDU = "Bugünkü ücretsiz önizleme hakkı doldu, gece 03:00'te yenilenir. Video üretimi bundan etkilenmez.";

/** Uzun videoda baştan sona eşit aralıklı sahneler; numaralar 0'dan başlar. */
export const secilenSahneler = (n, enCok = EN_COK_KARE) =>
  n <= enCok ? Array.from({ length: n }, (_, i) => i) : Array.from({ length: enCok }, (_, i) => Math.round((i * (n - 1)) / (enCok - 1)));

const cumleler = (x) => String(x).match(/[^.!?]+[.!?]+(?=\s|$)|[^.!?]+$/g)?.map((c) => c.trim()).filter(Boolean) || [];

/** Bütün sahnelerin sonunda birebir aynı duran cümleler videonun çizim tarzıdır. */
export function ortakStil(promptlar) {
  const [ilk, ...oteki] = promptlar.map(cumleler);
  let n = 0;
  while (n < ilk.length - 1 && oteki.every((c) => c.at(-1 - n) === ilk.at(-1 - n))) n++;
  return ilk.slice(ilk.length - (oteki.length ? n : 1)).join(" ");
}

export const portrePromptu = (is) =>
  `${String(is.karakter).replace(/[.\s]+$/, "")}, alone, the whole body visible, on a plain light grey studio background, soft even light. ${ortakStil(is.sahne_promptlari)}`.trim();
/** Kahramanı Mert'in fotoğrafındaki olan işin portresi (foto.js). */
export const fotoPortresi = (is) =>
  `The reference image is a photo or drawing of the main character: exactly the same individual, same shape, face, markings, colors and materials, now as a real solid character; everything else in it is gone. ${portrePromptu(is)}`;
export const karePromptu = (prompt) =>
  "The reference image shows the main character: exactly the same face, age, body, clothes and hair as in that image; its plain background " +
  `is not in this shot. ${prompt} Every object exists only once in the image.`;

/** Tek resim. Model yalnız çok parçalı form alır; referans görseli iki yanda da 512 pikselden küçük olmalıdır. */
async function resim(env, prompt, [en, boy], tohum, referans) {
  const form = new FormData();
  form.append("prompt", prompt);
  form.append("width", String(en));
  form.append("height", String(boy));
  form.append("seed", String(tohum));
  if (referans) form.append("input_image_0", new Blob([referans], { type: "image/jpeg" }), "kahraman.jpg");
  const govde = new Response(form);
  let sayac;
  const sure = new Promise((_, red) => { sayac = setTimeout(() => red(new Error("süre doldu")), CIZIM_MS); });
  const r = await Promise.race([env.AI.run(MODEL, { multipart: { body: govde.body, contentType: govde.headers.get("content-type") } }), sure]).finally(() => clearTimeout(sayac));
  if (!r?.image) throw new Error("boş resim");
  return baytlar(r.image);
}

/** Aynı iş hep aynı resmi versin. */
const tohumu = (id) => [...String(id)].reduce((t, h) => (t * 31 + h.charCodeAt(0)) % 100000, 7);
const HAK_BITTI = /neuron|daily free|allocation|\b(?:3036|4006)\b/i;

/** Resim alıp vermek gerçek bot anahtarı ister; sitenin mesaj yakalayan ortamında o anahtar "bot" alanındadır (site.js yakalayan). */
const botu = (o) => o.bot || o.env;

/** Seçilen sahneleri sırayla çizer. Çizilemeyen sahne atlanır; hak biterse durur. */
async function sahneleriCiz(o, is, sira) {
  const { env, a } = o;
  const yatay = is.yayin_turu === "video";
  const boy = (a, b) => (yatay ? [b, a] : [a, b]);
  const tohum = tohumu(is.id);
  const sonuc = { kareler: [], cizim: 0, hakBitti: false };
  const dene = async (...a) => {
    if (sonuc.hakBitti) return null;
    try {
      const r = await resim(env, ...a);
      sonuc.cizim++;
      return r;
    } catch (h) {
      sonuc.hakBitti = HAK_BITTI.test(String(h?.message || h));
      return null;
    }
  };
  const foto = is.foto?.kucuk ? await resimIndir(botu(o), a.tgCall, is.foto.kucuk) : null;
  const portre = is.karakter ? await dene(foto ? fotoPortresi(is) : portrePromptu(is), boy(272, 480), tohum, foto) : null;
  for (const n of sira) {
    const p = is.sahne_promptlari[n];
    const jpg = await dene(portre ? karePromptu(p) : p, boy(576, 1024), tohum + 100 * (n + 1), portre);
    if (jpg) sonuc.kareler.push({ n, jpg });
  }
  return sonuc;
}

/** Telegram albümü 2-10 resim ister, tek resim ayrı yoldan gider. Resimlerin Telegram kimliklerini döndürür. */
async function albumYolla(o, kareler) {
  const form = new FormData();
  form.append("chat_id", String(o.chatId));
  const tek = kareler.length === 1;
  const ortam = kareler.map(({ n, jpg, kimlik, yazi }) => {
    if (jpg) form.append(tek ? "photo" : `s${n}`, new Blob([jpg], { type: "image/jpeg" }), `sahne_${n + 1}.jpg`);
    else if (tek) form.append("photo", kimlik);
    return { type: "photo", media: jpg ? `attach://s${n}` : kimlik, caption: yazi };
  });
  if (tek) form.append("caption", kareler[0].yazi);
  else form.append("media", JSON.stringify(ortam));
  const r = await fetch(`https://api.telegram.org/bot${botu(o).TELEGRAM_BOT_TOKEN}/${tek ? "sendPhoto" : "sendMediaGroup"}`, { method: "POST", body: form, signal: AbortSignal.timeout(60000) })
    .then((x) => x.json()).catch(() => null);
  return r?.ok ? [r.result].flat().map((m) => m?.photo?.at(-1)?.file_id).filter(Boolean) : null;
}

const bugun = () => new Date().toISOString().slice(0, 10);
async function harcanan({ env, a }) {
  const s = await a.kvGet(env, SAYAC, null, "json");
  return s?.gun === bugun() ? s.n : 0;
}
async function harca(o, n) {
  if (n) await o.env.CHAT_MEMORY.put(SAYAC, JSON.stringify({ gun: bugun(), n: (await harcanan(o)) + n }), { expirationTtl: 2 * 86400 });
}

const ozet = (x) => [...x].reduce((t, h) => (t * 31 + h.codePointAt(0)) % 2147483647, 7).toString(36);
const resimIzi = (is) => [is.yayin_turu, is.karakter, ...(is.foto ? [is.foto.kucuk] : []), ...is.sahne_promptlari].join("\n");
const sahneIzi = (is, n) => ozet(`${is.sahne_promptlari[n]}\n${is.seslendirmeler?.[n]}`);
const senaryoIzi = (is) => JSON.stringify([is.karakter, is.sahne_promptlari, is.seslendirmeler]);
const yazisi = (is, n) => kisa(`${n + 1}/${is.sahne_promptlari.length} • ${is.seslendirmeler?.[n] || is.baslik || is.konu}`, 900);
const geriTuslari = (is) => [is ? dugme("⬅ İş Kartı", `/is ${is.id}`) : dugme("📋 Kuyruk", "/kuyruk"), ANA];
const sahneTuslari = (is, sira) => sira.map((n) => dugme(`✏️ ${n + 1}`, `/sahne ${is.id} ${n + 1} ${sahneIzi(is, n)}`));
const kaydi = (o, is) => o.a.kvGet(o.env, `onizleme:${is.id}`, null, "json").then((k) => (k?.iz === resimIzi(is) ? k : null));
/** Sahneleri çizip albüm olarak yollar ve saklar: { kareler: [{ n, kimlik }] } ya da { hata }. basla: çizim gerçekten başlarken çağrılır. */
async function cizVeYolla(o, is, basla) {
  const sira = secilenSahneler(is.sahne_promptlari.length);
  if ((await harcanan(o)) + sira.length + 1 > GUNLUK_CIZIM) return { hata: GUN_DOLDU };
  await basla?.(sira.length);
  const { kareler, cizim, hakBitti } = await sahneleriCiz(o, is, sira);
  await harca(o, cizim);
  if (!kareler.length) return { hata: hakBitti ? GUN_DOLDU : "Sahneler şu an çizilemedi. Birazdan yeniden dener misin?" };
  const kimlikler = await albumYolla(o, kareler.map((x) => ({ ...x, yazi: yazisi(is, x.n) })));
  if (!kimlikler) return { hata: "Resimler çizildi ama Telegram'a gönderilemedi. Yeniden dener misin?" };
  const gonderilen = kareler.map(({ n }, i) => ({ n, kimlik: kimlikler[i] })).filter((x) => x.kimlik);
  // Yarım albüm "eksik" diye saklanır: site onu gösterir, yeni istek ise hepsini yeniden dener.
  const eksik = gonderilen.length < sira.length;
  await o.env.CHAT_MEMORY.put(`onizleme:${is.id}`, JSON.stringify({ iz: resimIzi(is), kareler: gonderilen, ...(eksik ? { eksik } : {}) }), { expirationTtl: SAKLA_SN });
  return { kareler: gonderilen };
}
/** Önizlenemeyen işin nedeni ya da "". */
async function engeli(o, is) {
  const sabit = await sabitNotu(o, is);
  if (sabit || !is.sahne_promptlari?.length) return sabit ? sabit.replace(/^⚠️ /u, "") : "Bu işin sahnesi yok.";
  return o.env.AI ? "" : "Resim çizen yapay zekâya şu an ulaşılamıyor.";
}

// ───────── Site ─────────
/** Sitenin iş kartına: çizilmiş sahneler (iz: resmin kendisinin, yeniden çizilince değişir) ve her sahnenin söz ve tarif izi. Önizlenemeyen işte null. */
export async function onizlemeOku(o, is) {
  if (await engeli(o, is)) return null;
  const kayit = await kaydi(o, is);
  return { kareler: kayit?.kareler.map((x) => ({ n: x.n, iz: ozet(x.kimlik) })) || [], eksik: Boolean(kayit?.eksik), izler: is.sahne_promptlari.map((_, n) => sahneIzi(is, n)) };
}
/** Çizilmiş sahnenin resmi (ArrayBuffer) ya da null. */
export async function onizlemeResmi(o, is, n) {
  const kare = (await kaydi(o, is))?.kareler.find((x) => x.n === n);
  return kare ? resimIndir(o.env, o.a.tgCall, kare.kimlik) : null;
}
/** İstek yazara verilmeden önce bakılır: çizilemeyecekse nedeni, yoksa "". */
export async function onizlemeEngeli(o, is) {
  return (await engeli(o, is)) || ((await harcanan(o)) + secilenSahneler(is.sahne_promptlari.length).length + 1 > GUNLUK_CIZIM ? GUN_DOLDU : "");
}
/** Yazarın içinde çalışır: { ok, mesaj }. */
export async function onizlemeCiz(o, id) {
  const is = await isBul(o, id);
  const hata = is ? await engeli(o, is) : "Bu iş artık kuyrukta değil.";
  if (hata) return { ok: false, mesaj: hata };
  const { kareler, hata: olmayan } = await cizVeYolla(o, is);
  if (olmayan) return { ok: false, mesaj: olmayan };
  const istenen = secilenSahneler(is.sahne_promptlari.length).length;
  return { ok: true, mesaj: kareler.length < istenen ? `${istenen} sahnenin ${kareler.length} tanesi çizildi.` : "Sahneler çizildi." };
}

const isBul = async (o, id) => (await o.a.kuyrukOku(o.env)).find((k) => String(k.id) === id);

/** "/onizle <iş>" ve "/sahne <iş> <numara> <iz>" */
export async function onizlemeKomutu(cmd, parts, o) {
  if (cmd === "/sahne") return sahneSor(o, parts);
  if (cmd !== "/onizle") return false;
  const is = await isBul(o, parts[1]);
  const geri = geriTuslari(is);
  const hata = (metin) => ciz(o, [`⚠️ ${metin}`], [geri]).then(() => true);
  if (!is) return hata("Bu iş artık kuyrukta değil.");
  const engel = await engeli(o, is);
  if (engel) return hata(engel);

  const toplam = is.sahne_promptlari.length;
  // Senaryo değişmediyse aynı resimler Telegram'ın kendi deposundan yeniden gider, haktan düşmez.
  const eski = await kaydi(o, is);
  let gonderilen = eski && !eski.eksik ? eski.kareler : [];
  if (gonderilen.length && !(await albumYolla(o, gonderilen.map((x) => ({ ...x, yazi: yazisi(is, x.n) }))))) gonderilen = [];
  if (!gonderilen.length) {
    const r = await cizVeYolla(o, is, (n) => ciz(o, [`🖼 <b>${n} sahne çiziliyor</b>`, "Bir dakika kadar sürer. Pod açılmaz, ücret yazmaz."], []));
    if (r.hata) return hata(r.hata);
    gonderilen = r.kareler;
  }
  await ciz({ ...o, messageId: null }, [
    `🖼 <b>${gonderilen.length === toplam ? "Sahneler hazır" : `${toplam} sahnenin ${gonderilen.length} tanesi`}</b>`,
    "Bunlar hızlı taslak. Videoda kareler daha net çizilir, tek tek denetlenir ve bunlardan farklı olabilir.",
    "Beğenmediğin sahnenin numarasına bas, ne değişsin yaz: öteki sahneler aynı kalır.",
  ], [sahneTuslari(is, gonderilen.map((x) => x.n)), [dugme("▶️ Podu Aç ve Üret", "/uret_baslat", "success")], [dugme("🪄 Şunu Değiştir", `/duzenle istek ${is.id}`), dugme("🔁 Yeniden Yaz", `/uret_yenile ${is.id}`)], geri]);
  // "Çiziliyor" yazan mesaj eski ekranına döner.
  if (o.messageId) await o.a.runCommand(`/is ${is.id}`, o.env, o.chatId, o.messageId);
  return true;
}

// ───────── Tek sahneyi değiştirme ─────────
const SAHNE_ISTEMI = /^✏️ Sahne (\d+) • #([\w-]+) • (\w+)\n/;
const ISTEK_HARF = 1000;
const DEGISMIS = "Bu senaryo o resimlerden sonra değişti. Yeni sahnelere bakıp oradan seç.";
const yeniden = (is) => [dugme("🖼 Sahneleri Gör (ücretsiz)", `/onizle ${is.id}`)];

/** Değiştirilebilir sahne: { is } ya da { is, metin, tus } (neden değiştirilemediği). */
async function sahneBul(o, id, n, iz) {
  const is = await isBul(o, id);
  if (!is) return { metin: "Bu iş artık kuyrukta değil." };
  const sabit = await sabitNotu(o, is);
  if (sabit) return { is, metin: sabit.replace(/^⚠️ /u, "") };
  const toplam = is.sahne_promptlari?.length;
  if (iz === undefined && !is.sahne_promptlari?.[n]) return { is, metin: toplam ? `Bu videoda ${toplam} sahne var.` : "Bu işin sahnesi yok." };
  return iz === undefined || (is.sahne_promptlari?.[n] && sahneIzi(is, n) === iz) ? { is } : { is, metin: DEGISMIS, tus: yeniden(is) };
}
const olmadi = (o, { is, metin, tus }) => ciz(o, [`⚠️ ${metin}`], [tus || null, geriTuslari(is)]).then(() => false);

async function sahneSor(o, [, id, no, iz]) {
  const yeni = { ...o, messageId: null }; // resimlerin altındaki düğmeler yerinde kalsın
  const n = Number(no) - 1, s = await sahneBul(o, id, n, iz || "");
  if (s.metin) return olmadi(yeni, s).then(() => true);
  await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", {
    chat_id: o.chatId,
    text: `✏️ Sahne ${no} • #${id} • ${iz}\nBu sahnede ne değişsin? Bu mesaja yanıt olarak yaz.${s.is.seslendirmeler?.[n] ? `\n\nŞu anki sözü: ${s.is.seslendirmeler[n]}` : ""}`,
    reply_markup: { force_reply: true, input_field_placeholder: "Örn: gece olsun, yağmur yağsın" },
  });
  return true;
}

/** n. sahnenin (0'dan) taslağını çizip yollar: { kimlik: yollandıysa resmin Telegram kimliği, hakBitti }. Biten videonun sahnesinde de kullanılır (cizmeden.js). */
export async function sahneTaslagi(o, is, n) {
  // Portre saklanmaz ama aynı tohumla aynı çıkar: tek sahne iki çizim harcar.
  const hakVar = (await harcanan(o)) + 2 <= GUNLUK_CIZIM;
  const { kareler: [kare], cizim, hakBitti } = o.env.AI && hakVar ? await sahneleriCiz(o, is, [n]) : { kareler: [], cizim: 0, hakBitti: !hakVar };
  await harca(o, cizim);
  const [kimlik] = (kare && (await albumYolla(o, [{ ...kare, yazi: yazisi(is, n) }]))) || [];
  return { kimlik, hakBitti };
}

/** Sahne istemine yazılan yanıtsa sahneyi değiştirip yeniden çizer; değilse false. */
export async function sahneYaniti(o, istem, metin) {
  const [, no, id, iz] = String(istem || "").match(SAHNE_ISTEMI) || [];
  if (!no || metin.startsWith("/")) return false;
  await sahneIstegiUygula(o, id, Number(no) - 1, metin, iz);
  return true;
}

/**
 * Kuyruktaki işin n. sahnesini (0'dan başlar) isteğe göre değiştirir, kuyruğa yazar, yeni karesini çizip sonucu kendisi yazar. iz verilirse
 * sahne o izdeki hâliyle durmalıdır. Dakikalar sürer, yazarın içinde çağrılır. Sahne değiştiyse true.
 */
export async function sahneIstegiUygula(o, id, n, metin, iz) {
  const istek = metin.trim().slice(0, ISTEK_HARF), no = n + 1;
  const { is, ...engel } = await sahneBul(o, id, n, iz);
  if (engel.metin) return olmadi(o, { is, ...engel });
  const mesaj = (await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, parse_mode: "HTML", text: `⏳ <b>${no}. sahne değiştiriliyor</b>\n🪄 ${e(kisa(istek, 300))}` }))?.result?.message_id;
  o = { ...o, messageId: mesaj };

  const { senaryo, hata } = await o.a.sahneDegistir(o.env, is, n, istek);
  if (!senaryo) return olmadi(o, { is, metin: `${hata || "Yapay zekâ şu an yanıt veremedi."} Sahne olduğu gibi duruyor.`, tus: sahneTuslari(is, [n]) });
  // Yazım sürerken pod işi almış ya da Mert senaryoyu yenilemiş olabilir: o zaman yenisi kalır.
  const sabit = await sabitNotu(o, is);
  if (sabit) return olmadi(o, { is, metin: sabit.replace(/^⚠️ /u, "") });
  let yeni;
  await isDegistir(o, id, (simdi, kuyruk, i) => {
    if (simdi.hazir_video || senaryoIzi(simdi) !== senaryoIzi(is)) return false;
    yeni = kuyruk[i] = { ...senaryo, ...aradaDegisen(is, simdi) };
  });
  if (!yeni) return olmadi(o, { is, metin: DEGISMIS, tus: yeniden(is) });

  const goruntu = yeni.sahne_promptlari[n] !== is.sahne_promptlari[n];
  const { kimlik, hakBitti } = goruntu ? await sahneTaslagi(o, yeni, n) : {};
  // Öteki resimler hâlâ geçerli: sonraki "Sahneleri Gör" hepsini yeniden çizmesin.
  const anahtar = `onizleme:${id}`, eski = await o.a.kvGet(o.env, anahtar, null, "json");
  if (kimlik && eski?.iz === resimIzi(is)) await o.env.CHAT_MEMORY.put(anahtar, JSON.stringify({ ...eski, iz: resimIzi(yeni), kareler: eski.kareler.map((x) => (x.n === n ? { n, kimlik } : x)) }), { expirationTtl: SAKLA_SN });
  await ciz({ ...o, messageId: null }, [
    `✅ <b>${no}. sahne değişti</b>, öteki sahneler aynı.`,
    kimlik ? null : `🎙 ${e(kisa(yeni.seslendirmeler?.[n] || "", 300))}`,
    kimlik ? null : !goruntu ? "Yalnız sözü değişti, resmi aynı." : hakBitti ? "Yeni resmini gösteremedim: bugünkü ücretsiz çizim hakkı doldu. Video yeni hâliyle üretilir." : "Yeni resmini şu an çizemedim. Video yeni hâliyle üretilir.",
  ], [sahneTuslari(yeni, eski?.kareler?.map((x) => x.n) || [n]), [dugme("▶️ Podu Aç ve Üret", "/uret_baslat", "success")], geriTuslari(yeni)]);
  if (mesaj) await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "deleteMessage", { chat_id: o.chatId, message_id: mesaj });
  return true;
}
