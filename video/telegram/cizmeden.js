/**
 * Çizmeden Düzelt (/cizmeden <iş>): biten videonun sesi, müziği, altyazısı ya da kapak yazısı değişir, görüntüsü yeniden çizilmez.
 *
 * Pod, yayınlanan son videoların yazısız görüntüsünü saklar ve listesini buraya yazar (video/otonom_yeniden.py). Seçilenler, Mert "Sıraya Koy"a
 * basınca asıl işin kopyası olarak kuyruğun başına girer; pod kendiliğinden açılmaz. Yeni video hep gizli yüklenir ve takvime girmez, herkese
 * açmak Mert'in dokunuşuna kalır. Yalnız kapak değişirse yeni video yüklenmez, YouTube'daki videonun kapağı yenilenir.
 * Aynı görüntüden öteki dillerdeki sürüm de yapılır (/cizmeden <iş> dil, dil.js surumKomutu): o da yeni video yüklemez, dili seçili hesaba gider.
 */
import { anlaticiAdi, anlaticiMi, secenekEkrani } from "./ayar.js";
import { altyaziAdi, altyaziEkrani, altyaziMi } from "./gorunum.js";
import { ANA, ciz, dugme, e, gecmisOku } from "./panel.js";
import { HAZIR, muzikAdi, muzikDuzeyiMi, muzikEkrani, parcaBul } from "./muzigim.js";
import { sesimSozu } from "./sesim.js";

const SAKLI = "kurgu_sakli"; // [{ id: iş, ts, cins: okuyanın cinsi, ruh: tonu }]
const TASLAK = "cizmeden_taslak"; // { id: iş, ses: "kadin" | "erkek" | "klon" | "ayni", ton, muzik, parca, altyazi, kapak }; yalnız seçilenler yazar
const GUN = 6; // pod 7 gün saklar, bir günü sırada bekleyene kalır
const KAPAK_ISTEMI = "🖼 YENİ KAPAK YAZISI • #";
const KAPAK_BOYU = 40;
const SESLER = { kadin: "👩 Kadın", erkek: "👨 Erkek" };
export const git = () => [[dugme("▶️ Podu Aç ve Üret", "/uret_baslat")], [dugme("📋 Kuyruk", "/kuyruk"), ANA]];

const oku = (o, k, v = null) => o.a.kvGet(o.env, k, v, "json");
export const asili = (k) => k.yeniden?.asil || k.id;
const saklisi = (sakli, k) => sakli.find((s) => s.id === asili(k) && Date.now() - s.ts < GUN * 86400000);

/** Podun bildirdiği liste: görüntüsü duran videolar. */
export const sakliYaz = (env, liste) => env.CHAT_MEMORY.put(SAKLI, JSON.stringify(liste.map((x) => ({ id: String(x.id), ts: Number(x.ts) || 0, cins: String(x.cins || ""), ruh: String(x.ruh || "") }))));

/** Görüntüsü saklı videonun kartındaki düğme; saklı değilse null. */
export async function cizmedenTusu(o, videoId) {
  const [g, sakli] = await Promise.all([gecmisOku(o), oku(o, SAKLI, [])]);
  const k = g.find((x) => x.videoId === videoId);
  return k && saklisi(sakli, k) ? dugme("🎛 Çizmeden Düzelt", `/cizmeden ${k.id}`) : null;
}

export async function bul(o, id) {
  const [g, sakli, is] = await Promise.all([gecmisOku(o), oku(o, SAKLI, []), oku(o, `is_yedek:${id}`)]);
  const k = g.find((x) => x.id === id), s = k && saklisi(sakli, k);
  if (!s || !is || is.secim || is.bolumler) return null;
  return { k, is, simdi: { ses: is.anlatici_kayit ? "klon" : (k.yeniden?.ses && is.anlatici_cins) || s.cins, ton: (k.yeniden?.ton && is.anlatici) || s.ruh } };
}
/** Dudaklar o okumaya göre çizildi; serinin sesi de bölümden bölüme değişmez. */
export const konusuyor = (is) => Boolean(is.konusanlar?.some(Boolean));
const sesiSabit = (is) => (konusuyor(is) ? "Kişiler ekranda konuştuğu için sesi değişmez." : is.dizi ? "Serinin sesi bölümden bölüme değişmez." : "");

/** Videonun şimdiki hâlinden farklı olan seçimler. */
function degisen(t, { is, simdi }) {
  const d = {};
  if (!sesiSabit(is)) {
    if (t.ses && (["klon", "ayni"].includes(t.ses) || t.ses !== simdi.ses)) d.ses = t.ses; // klon ya da okunuş defteri değişmiş olabilir
    if (t.ton && t.ton !== simdi.ton) d.ton = t.ton;
  }
  if (t.muzik && t.muzik !== (is.muzik || "oto")) d.muzik = t.muzik;
  if (t.parca && t.parca !== (is.muzik_kayit?.id || HAZIR) && (t.muzik || is.muzik) !== "yok") d.parca = t.parca;
  if (t.altyazi && t.altyazi !== (is.altyazi || "oto")) d.altyazi = t.altyazi;
  if (t.kapak && t.kapak !== is.kapak) d.kapak = t.kapak;
  return d;
}

/** Seçimden sonraki müzik: { muzik: düzey, muzik_kayit }; seçilen parça bu arada silindiyse muzik_kayit null. */
const yeniMuzik = async (o, is, d) => ({ muzik: d.muzik || is.muzik, muzik_kayit: d.parca ? await parcaBul(o, d.parca) : is.muzik_kayit });

const sesAdi = ({ ses, ton }, klonAdi = "Klonlanan ses") => [ses === "klon" ? `🎤 ${klonAdi}` : SESLER[ses], ton && anlaticiAdi(ton)].filter(Boolean).join(", ");
const satir = (ad, eski, yeni) => `${ad}: ${e(eski)}${yeni ? `, yenisi <b>${e(yeni)}</b>` : ""}`;

async function ekran(o, id, t, not = "") {
  const v = await bul(o, id);
  if (!v)
    return ciz(o, ["🎛 <b>ÇİZMEDEN DÜZELT</b>", "", `Bu videonun görüntüsü saklı değil. Son 10 videonunki en çok ${GUN} gün durur; seçmeli dizi bölümleri ve filmler böyle düzeltilmez.`], [[dugme("🎞 Üretim Kaydı", `/kayit ${id}`), ANA]]);
  const { is, k, simdi } = v, d = degisen(t, v), sabit = sesiSabit(is), n = Object.keys(d).length;
  const klon = d.ses === "klon" && (await sesimSozu(o.env, o.a.kvGet));
  const kapakYeter = n === 1 && d.kapak && k.videoId;
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      "🎛 <b>ÇİZMEDEN DÜZELT</b>",
      `🎬 ${e(k.baslik)}`,
      "",
      sabit ? `🎙 ${sabit}` : satir("🎙 Ses", sesAdi(simdi), (d.ses || d.ton) && sesAdi({ ...simdi, ...d, ...(d.ses === "ayni" ? { ses: simdi.ses } : {}) }, klon?.ad) + (d.ses === "ayni" ? ", baştan okunur" : "")),
      satir("🎵 Müzik", muzikAdi(is), (d.muzik || d.parca) && muzikAdi(await yeniMuzik(o, is, d))),
      satir("🔤 Altyazı", altyaziAdi(is.altyazi), d.altyazi && altyaziAdi(d.altyazi)),
      satir("🖼 Kapak", is.kapak || k.baslik, d.kapak),
      "",
      !n
        ? "Değişecek olanı seç. Görüntü yeniden çizilmez, bu yüzden yeni video üretmekten çok daha kısa sürer."
        : kapakYeter
          ? "Yeni video yüklenmez, YouTube'daki videonun kapağı yenilenir."
          : "Yenisi YouTube'a gizli yüklenir, sen açmadan kimse görmez. Eskisi olduğu gibi durur.",
    ],
    [
      [...(sabit ? [] : [dugme("🎙 Ses", `/cizmeden ${id} ses`)]), dugme("🎵 Müzik", `/cizmeden ${id} muzik`)],
      [dugme("🔤 Altyazı", `/cizmeden ${id} altyazi`), dugme("🖼 Kapak Yazısı", `/cizmeden ${id} kapak`)],
      n || konusuyor(is) ? null : [dugme("🌍 Başka Dilde Yap", `/cizmeden ${id} dil`)],
      n ? [dugme("✅ Sıraya Koy", `/cizmeden ${id} sirala`, "success"), dugme("↩️ Seçimi Sil", `/cizmeden ${id} sil`)] : null,
      [k.videoId ? dugme("⬅ Video", `/yt ${k.videoId}`) : dugme("⬅ Üretim Kaydı", `/kayit ${id}`), ANA],
    ]
  );
}

async function sesEkrani(o, id, t) {
  const klon = await sesimSozu(o.env, o.a.kvGet);
  const sec = (k, ad) => dugme(`${t.ses === k ? "✅ " : ""}${ad}`, `/cizmeden ${id} ses ${k}`);
  await secenekEkrani(o, "anlatici", t.ton || "", `/cizmeden ${id} ton`, dugme("⬅ Geri", `/cizmeden ${id}`), "Seçmediğin şey eskisi gibi kalır, 🎭 Oto eski tonu bırakır. Yanlış okunan sözü okunuş defterine yazdıysan aynı sesle baştan okut.", [
    [...Object.entries(SESLER).map(([k, ad]) => sec(k, ad)), ...(klon ? [sec("klon", `🎤 ${klon.ad}`)] : [])],
    [sec("ayni", "🔁 Aynı Sesle Baştan Okut"), dugme("🗣 Okunuş Defteri", "/telaffuz")],
  ]);
}

/** İşi kuyruğun başına koyar; pod kendiliğinden açılmaz. */
export async function basaKoy(o, kuyruk, { k, is }, ek, yeniden, not) {
  if (kuyruk.length >= 30) throw new Error("Kuyruk dolu (30 iş). Önce birkaçını üret veya sil.");
  const { hazir_video, asil_id, yayin_ani, ...temiz } = is; // yayin_ani ilk videonun saatiydi
  const yeni = {
    ...temiz, ...ek, elle: true, id: `${Date.now().toString(36).slice(-6)}d`,
    hazir_video: `kurgu:${asili(k)}`, // senaryosu ve görüntüsü değişmeyen hazır iş sayılsın
    yeniden: { asil: asili(k), eski: k.videoId || "", ...yeniden },
    tarih: new Date().toISOString().slice(0, 16).replace("T", " "),
  };
  await o.env.CHAT_MEMORY.put("uret_kuyruk", JSON.stringify([yeni, ...kuyruk]));
  await ciz(o, [`✅ Sıranın başına kondu: <b>${e(k.baslik)}</b>${not}`, "", "Pod açıkken kendiliğinden yapılır, kapalıysa aşağıdan aç."], git());
}

async function sirala(o, id, t) {
  const v = await bul(o, id), d = v && degisen(t, v);
  if (!v || !Object.keys(d).length) return ekran(o, id, t, v ? "⚠️ Önce neyin değişeceğini seç." : "");
  const { k, is } = v, asil = asili(k);
  const klon = d.ses === "klon" && (await sesimSozu(o.env, o.a.kvGet));
  if (d.ses === "klon" && !klon) return ekran(o, id, { ...t, ses: "" }, "⚠️ Klonlanan ses artık açık değil, başka bir ses seç.");
  const muzik = await yeniMuzik(o, is, d);
  if (muzik.muzik_kayit === null) return ekran(o, id, { ...t, parca: "" }, "⚠️ Seçtiğin müzik silinmiş, başka bir müzik seç.");
  const kuyruk = await o.a.kuyrukOku(o.env);
  if (kuyruk.some((x) => x.yeniden?.asil === asil && !x.yeniden.diller)) return ciz(o, ["⚠️ Bu videonun düzeltmesi zaten sırada. Değiştirmek için önce kuyruktan sil."], git());
  const { anlatici_kayit, ...temiz } = is;
  const ek = {
    ...(klon ? { anlatici_kayit: { soz: klon.soz, ses: klon.ses } } : SESLER[d.ses] ? { anlatici_cins: d.ses } : anlatici_kayit ? { anlatici_kayit } : {}),
    ...(d.ton ? { anlatici: d.ton, anlatici_elle: true } : {}),
    ...(d.muzik ? { muzik: d.muzik } : {}),
    ...(d.parca ? { muzik_kayit: muzik.muzik_kayit } : {}),
    ...(d.altyazi ? { altyazi: d.altyazi } : {}),
    ...(d.kapak ? { kapak: d.kapak } : {}),
  };
  await basaKoy(o, kuyruk, { k, is: temiz }, ek, {
    // Daha önce düzeltilmiş videonun sesi saklı okumada değildir, yeniden okunur
    ses: Boolean(d.ses || k.yeniden?.ses),
    ton: Boolean(d.ton || k.yeniden?.ton),
    ...(d.parca && muzik.muzik_kayit ? { muzik: true } : {}), // dosyası gelmezse eski müzikle yenisi çıkmasın
    paylas: k.durum === "onay" && k.yeniden?.paylas !== false, // hiç yayınlanmadıysa öteki hesaplara da ilk kez bu gider
    ...(Object.keys(d).length === 1 && d.kapak && k.videoId ? { kapak: k.videoId } : {}),
  }, "");
  await o.env.CHAT_MEMORY.delete(TASLAK);
}

/** /cizmeden <iş> [ses|ton|muzik|altyazi|kapak|sil|sirala] [değer] */
export async function cizmedenKomutu(cmd, parts, o) {
  if (cmd !== "/cizmeden") return false;
  const [, id = "", ne = "", deger = ""] = parts.map(String);
  const kayitli = await oku(o, TASLAK);
  let t = kayitli?.id === id ? kayitli : { id };
  const yaz = async (ek) => {
    t = { ...t, ...ek };
    await o.env.CHAT_MEMORY.put(TASLAK, JSON.stringify(t));
  };
  if (ne === "sirala") await sirala(o, id, t);
  else if (ne === "ses" && (["klon", "ayni"].includes(deger) || Object.hasOwn(SESLER, deger))) {
    await yaz({ ses: t.ses === deger ? "" : deger });
    await ekran(o, id, t);
  } else if (ne === "ton" && anlaticiMi(deger)) {
    await yaz({ ton: deger === "oto" ? "" : deger });
    await ekran(o, id, t);
  } else if (ne === "ses") await sesEkrani(o, id, t);
  else if (ne === "muzik" && muzikDuzeyiMi(deger)) {
    await yaz({ muzik: deger });
    await ekran(o, id, t);
  } else if (ne === "muzik" && deger.startsWith("parca:")) {
    const is = await oku(o, `is_yedek:${id}`);
    await yaz({ parca: deger.slice(6), ...((t.muzik || is?.muzik) === "yok" ? { muzik: "oto" } : {}) }); // müziksiz videoda seçilen müzik duyulsun
    await ekran(o, id, t);
  } else if (ne === "muzik") {
    const is = (await oku(o, `is_yedek:${id}`)) || {};
    await muzikEkrani(o, await yeniMuzik(o, is, t), `/cizmeden ${id} muzik`, dugme("⬅ Geri", `/cizmeden ${id}`), `🎬 ${e(is.baslik || "")}`);
  } else if (ne === "altyazi" && altyaziMi(deger)) {
    await yaz({ altyazi: deger });
    await ekran(o, id, t);
  } else if (ne === "altyazi") {
    const is = await oku(o, `is_yedek:${id}`);
    await altyaziEkrani(o, t.altyazi || is?.altyazi || "oto", `/cizmeden ${id} altyazi`, "🔤 ALTYAZI STİLİ", [dugme("⬅ Geri", `/cizmeden ${id}`)]);
  } else if (ne === "kapak") {
    const is = await oku(o, `is_yedek:${id}`);
    await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", {
      chat_id: o.chatId,
      text: `${KAPAK_ISTEMI}${id}\nKapakta yazacak sözü bu mesaja yanıt olarak yaz (en çok ${KAPAK_BOYU} harf, 2-4 kelime en iyisi).${is?.kapak ? `\n\nŞu anki: ${is.kapak}` : ""}`,
      reply_markup: { force_reply: true, input_field_placeholder: "Yeni kapak yazısı" },
    });
  } else {
    if (ne === "sil") await yaz({ ses: "", ton: "", muzik: "", parca: "", altyazi: "", kapak: "" });
    await ekran(o, id, t);
  }
  return true;
}

/** Kapak yazısı isteminin yanıtıysa seçime yazar. */
export async function cizmedenYaniti(o, istem, metin) {
  const [, id] = String(istem || "").match(/^🖼 YENİ KAPAK YAZISI • #([\w-]+)\n/u) || [];
  if (!id || metin.startsWith("/")) return false;
  const yeni = metin.replace(/[<>]/g, " ").replace(/\s+/g, " ").trim(), kayitli = await oku(o, TASLAK);
  const t = kayitli?.id === id ? kayitli : { id };
  if (!yeni || [...yeni].length > KAPAK_BOYU) await ekran(o, id, t, `⚠️ Kapak yazısı en çok ${KAPAK_BOYU} harf olabilir, seninki ${[...yeni].length}. Değişmedi.`);
  else {
    await o.env.CHAT_MEMORY.put(TASLAK, JSON.stringify({ ...t, kapak: yeni }));
    await ekran(o, id, { ...t, kapak: yeni });
  }
  return true;
}
