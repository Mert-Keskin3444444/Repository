/**
 * Çizmeden Düzelt (/cizmeden <iş>): biten videonun sesi, müziği, altyazısı ya da kapak yazısı değişir, görüntüsü yeniden çizilmez.
 *
 * Pod, yayınlanan son videoların yazısız görüntüsünü saklar ve listesini buraya yazar (video/otonom_yeniden.py). Seçilenler, Mert "Sıraya Koy"a
 * basınca asıl işin kopyası olarak kuyruğun başına girer; pod kendiliğinden açılmaz. Yeni video hep gizli yüklenir ve takvime girmez, herkese
 * açmak Mert'in dokunuşuna kalır. Yalnız kapak değişirse yeni video yüklenmez, YouTube'daki videonun kapağı yenilenir.
 * Aynı görüntüden öteki dillerdeki sürüm de yapılır (/cizmeden <iş> dil, dil.js surumKomutu): o da yeni video yüklemez, dili seçili hesaba gider.
 *
 * "🎬 Sahneyi Değiştir" (/cizmeden <iş> sahne <numara>) tek sahneyi baştan çizdirir: Mert ne istediğini yazar, istek.js yalnız o sahnenin tarifini
 * değiştirir, onizleme.js ücretsiz taslağını gösterir. Pod o sahneyi saklanan kahraman portresine bakarak çizer ve görüntünün kopyasında yerine koyar.
 * O videonun kendi görüntüsü saklanır: ikinci bir sahnesi ondan değişir.
 */
import { anlaticiAdi, anlaticiMi, secenekEkrani } from "./ayar.js";
import { altyaziAdi, altyaziEkrani, altyaziMi } from "./gorunum.js";
import { HAZIR, muzikAdi, muzikDuzeyiMi, muzikEkrani, parcaBul } from "./muzigim.js";
import { sahneTaslagi } from "./onizleme.js";
import { ANA, ciz, dugme, e, gecmisOku, kisa, para } from "./panel.js";
import { KART_HIZI, KART_SAAT } from "./runpod.js";
import { sesimSozu } from "./sesim.js";

const SAKLI = "kurgu_sakli"; // [{ id: iş, ts, cins: okuyanın cinsi, ruh: tonu, sahne: kareleri de saklı }]
// { id: iş, ses: "kadin" | "erkek" | "klon" | "ayni", ton, muzik, parca, altyazi, kapak, sahne: { no: 1'den, istek, prompt: aynısı çizilecekse yok } }; yalnız seçilenler yazar
const TASLAK = "cizmeden_taslak";
const GUN = 6; // pod 7 gün saklar, bir günü sırada bekleyene kalır
const KAPAK_ISTEMI = "🖼 YENİ KAPAK YAZISI • #";
const KAPAK_BOYU = 40;
const SAHNE_ISTEMI = "🎬 SAHNE DEĞİŞİKLİĞİ • ";
const SESLER = { kadin: "👩 Kadın", erkek: "👨 Erkek" };
export const git = () => [[dugme("▶️ Podu Aç ve Üret", "/uret_baslat")], [dugme("📋 Kuyruk", "/kuyruk"), ANA]];

const oku = (o, k, v = null) => o.a.kvGet(o.env, k, v, "json");
export const asili = (k) => (k.yeniden?.sahne ? k.id : k.yeniden?.asil || k.id); // sahnesi değişenin görüntüsü asılınki değildir, kendi adıyla saklanır
const saklisi = (sakli, k) => sakli.find((s) => s.id === asili(k) && Date.now() - s.ts < GUN * 86400000);

/** Podun bildirdiği liste: görüntüsü duran videolar. */
export const sakliYaz = (env, liste) => env.CHAT_MEMORY.put(SAKLI, JSON.stringify(liste.map((x) => ({ id: String(x.id), ts: Number(x.ts) || 0, cins: String(x.cins || ""), ruh: String(x.ruh || ""), ...(x.sahne ? { sahne: true } : {}) }))));

const bastanUret = (id) => dugme("🔁 Baştan Üret", `/tekrar ${id}`);

/** Videonun kartındaki satır: görüntüsü saklıysa düzeltme düğmeleri, değilse baştan üretme; üretim kaydı yoksa null. */
export async function cizmedenTuslari(o, videoId) {
  const [g, sakli] = await Promise.all([gecmisOku(o), oku(o, SAKLI, [])]);
  const k = g.find((x) => x.videoId === videoId), s = k && saklisi(sakli, k);
  if (!s) return k && (await oku(o, `is_yedek:${k.id}`)) ? [bastanUret(k.id)] : null;
  return [dugme("🎛 Çizmeden Düzelt", `/cizmeden ${k.id}`), ...(s.sahne ? [dugme("🎬 Sahneyi Değiştir", `/cizmeden ${k.id} sahne`)] : [])];
}
/** Görüntüsü saklı videonun düzeltme düğmesi; saklı değilse null. */
export const cizmedenTusu = async (o, videoId) => (await cizmedenTuslari(o, videoId))?.find((d) => d.callback_data.startsWith("/cizmeden ")) || null;

export async function bul(o, id) {
  const [g, sakli, is] = await Promise.all([gecmisOku(o), oku(o, SAKLI, []), oku(o, `is_yedek:${id}`)]);
  const k = g.find((x) => x.id === id), s = k && saklisi(sakli, k);
  if (!s || !is || is.secim || is.bolumler) return null;
  return { k, is, sahneli: Boolean(s.sahne && is.sahne_promptlari?.length), simdi: { ses: is.anlatici_kayit ? "klon" : (k.yeniden?.ses && is.anlatici_cins) || s.cins, ton: (k.yeniden?.ton && is.anlatici) || s.ruh } };
}
/** Dudaklar o okumaya göre çizildi; serinin sesi de bölümden bölüme değişmez. */
export const konusuyor = (is) => Boolean(is.konusanlar?.some(Boolean));
const sesiSabit = (is) => (konusuyor(is) ? "Kişiler ekranda konuştuğu için sesi değişmez." : is.dizi ? "Serinin sesi bölümden bölüme değişmez." : "");

/** no. sahnenin (1'den) tek başına değişememe nedeni; değişebiliyorsa boş. */
const sahneEngeli = ({ is, sahneli }, no) =>
  !sahneli
    ? "Bu videonun kareleri saklı değil, sahnesi tek başına değişemez."
    : !is.sahne_promptlari[no - 1]
      ? `Bu videoda ${is.sahne_promptlari.length} sahne var.`
      : is.konusanlar?.[no - 1]
        ? `${no}. sahnede kişi ekranda konuşuyor. Dudakları sesine göre çizildiği için tek başına değişmez.`
        : "";
/** Sahnenin 5 saniyelik parçaları, 0'dan (otonom_render.parca_sahneleri). */
function parcalari(is, no) {
  const n = is.sahne_promptlari.length, adet = Math.max(1, Math.min(6, Math.ceil((Number(is.sure) || n * 5) / 5)));
  return Array.from({ length: adet }, (_, i) => i).filter((i) => Math.floor((i * n) / adet) === no - 1);
}
/** A40'ta kare, model açılışı, 60 fps ve son kurgu ~8 dakika, her 5 saniyelik klip ~7 dakikaydı, bugünkü karta çevrilir; podun açılışı ücrete dörtte bir ekler. */
function sahneBedeli(is, no) {
  const dk = Math.round((8 + 7 * Math.max(1, parcalari(is, no).length)) / KART_HIZI);
  return `⏱ Yaklaşık ${dk} dakika sürer, podun açılışıyla birlikte tahmini ${para((dk * KART_SAAT * 1.25) / 60)} tutar.`;
}

/** İlk video hiç yayınlanmadıysa öteki hesaplara, öteki dildekilere de ilk kez düzeltilen gider. */
const paylasilir = (k) => k.durum === "onay" && k.yeniden?.paylas !== false;

/** Videonun şimdiki hâlinden farklı olan seçimler. */
function degisen(t, v) {
  const { is, simdi } = v, d = {};
  if (t.sahne && !sahneEngeli(v, t.sahne.no)) d.sahne = t.sahne;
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
  if (!v) {
    const yedek = await oku(o, `is_yedek:${id}`);
    return ciz(
      o,
      ["🎛 <b>ÇİZMEDEN DÜZELT</b>", "", `Bu videonun görüntüsü saklı değil. Son 10 videonunki en çok ${GUN} gün durur; seçmeli dizi bölümleri ve filmler böyle düzeltilmez.${yedek ? " İstersen baştan üretilir." : ""}`],
      [yedek && [bastanUret(id)], [dugme("🎞 Üretim Kaydı", `/kayit ${id}`), ANA]]
    );
  }
  const { is, k, simdi } = v, d = degisen(t, v), sabit = sesiSabit(is), n = Object.keys(d).length;
  const klon = d.ses === "klon" && (await sesimSozu(o.env, o.a.kvGet));
  const kapakYeter = n === 1 && d.kapak && k.videoId;
  const dilBedeli = n && !kapakYeter && paylasilir(k) && !is.konusanlar?.some(Boolean) && (await o.a.surumBedeli(o));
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
      d.sahne ? `🎬 Sahne: <b>${d.sahne.no}. sahne</b> baştan çizilir${d.sahne.istek ? `, isteğin: ${e(kisa(d.sahne.istek, 300))}` : ", tarifi aynı kalır"}` : null,
      "",
      d.sahne ? `Öteki sahneler olduğu gibi kalır. ${sahneBedeli(is, d.sahne.no)}\n` : null,
      !n
        ? `Değişecek olanı seç. Görüntü yeniden çizilmez, bu yüzden yeni video üretmekten çok daha kısa sürer.${v.sahneli ? " Beğenmediğin tek bir sahneyse 🎬 yalnız onu baştan çizdirir." : ""}`
        : kapakYeter
          ? "Yeni video yüklenmez, YouTube'daki videonun kapağı yenilenir."
          : "Yenisi YouTube'a gizli yüklenir, sen açmadan kimse görmez. Eskisi olduğu gibi durur.",
      dilBedeli ? `🗣 ${dilBedeli}` : null,
    ],
    [
      [...(sabit ? [] : [dugme("🎙 Ses", `/cizmeden ${id} ses`)]), dugme("🎵 Müzik", `/cizmeden ${id} muzik`)],
      [dugme("🔤 Altyazı", `/cizmeden ${id} altyazi`), dugme("🖼 Kapak Yazısı", `/cizmeden ${id} kapak`)],
      v.sahneli ? [dugme("🎬 Sahneyi Değiştir", `/cizmeden ${id} sahne`)] : null,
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

/** Sahne listesi; no verilirse o sahnenin seçenekleri. */
async function sahneEkrani(o, id, t, no) {
  const v = await bul(o, id);
  if (!v) return ekran(o, id, t);
  const { is, k } = v, engel = sahneEngeli(v, no || 1), geri = [dugme("⬅ Geri", `/cizmeden ${id}`), ANA];
  if (!v.sahneli) return ciz(o, ["🎬 <b>SAHNEYİ DEĞİŞTİR</b>", "", `⚠️ ${engel} İstersen baştan üretilir.`], [[bastanUret(id)], geri]);
  const soz = (i) => (is.seslendirmeler?.[i] ? e(kisa(is.seslendirmeler[i], 200)) : "sözsüz");
  const sahneler = is.sahne_promptlari.map((_, i) => i + 1);
  if (!no || engel)
    return ciz(
      o,
      [
        no ? `⚠️ ${engel}\n` : null,
        "🎬 <b>SAHNEYİ DEĞİŞTİR</b>",
        `🎬 ${e(k.baslik)}`,
        "",
        ...sahneler.map((n) => {
          const p = parcalari(is, n);
          return `<b>${n}.</b>${p.length ? ` ${p[0] * 5}-${(p.at(-1) + 1) * 5}. saniye` : ""}${is.konusanlar?.[n - 1] ? ", kişi konuştuğu için değişmez" : ""}\n${soz(n - 1)}`;
        }),
        "",
        "Hangisi değişsin? Yalnız onun görüntüsü baştan çizilir, öteki sahneler ve bütün sözler aynı kalır. Sohbete \"son videonun 2. sahnesinde yağmur yağsın\" yazman da yeter.",
      ],
      [sahneler.filter((n) => !sahneEngeli(v, n)).map((n) => dugme(`${t.sahne?.no === n ? "✅ " : ""}${n}`, `/cizmeden ${id} sahne ${n}`)), geri]
    );
  await ciz(
    o,
    [
      `🎬 <b>${no}. SAHNE</b>`,
      soz(no - 1),
      "",
      "Ne istediğini yazarsan önce ücretsiz bir taslağını görürsün. Kahramanın yüzü ve kıyafeti öteki sahnelerdeki gibi kalır, sahnenin sözü değişmez.",
      "",
      sahneBedeli(is, no),
    ],
    [[dugme("✏️ Ne Değişsin, Yaz", `/cizmeden ${id} sahne ${no} yaz`)], [dugme("🎲 Aynı Sahneyi Baştan Çiz", `/cizmeden ${id} sahne ${no} ayni`)], [dugme("⬅ Sahneler", `/cizmeden ${id} sahne`), ANA]]
  );
}

const sahneliIs = (is, { no, prompt }) => {
  const sahne_promptlari = is.sahne_promptlari.map((p, i) => (i === no - 1 && prompt) || p);
  // Sahnenin eski yakın planı yenisini anlatmaz, onunla birlikte çıkar
  return { ...is, sahne_promptlari, prompt: sahne_promptlari.join(" ||| "), ...(is.ara_cekimler ? { ara_cekimler: is.ara_cekimler.filter((x) => x.sahne !== no) } : {}) };
};

/** Mert'in isteğini sahnenin tarifine işler, ücretsiz taslağını yollar, seçimi yazar. Dakikalar sürebilir, yazarın içinde çalışır. */
export async function sahneYaz(o, id, no, metin) {
  metin = metin.replace(/\s+/g, " ").trim().slice(0, 1000);
  const taslak = async () => { const x = await oku(o, TASLAK); return x?.id === id ? x : { id }; };
  const t = await taslak(), v = await bul(o, id), engel = v && sahneEngeli(v, no);
  if (!v || engel) return v ? sahneEkrani(o, id, t, no) : ekran(o, id, t);
  const onceki = t.sahne?.no === no ? t.sahne : { no };
  const mesaj = (await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: o.chatId, parse_mode: "HTML", text: `⏳ <b>${no}. sahnenin yeni hâli hazırlanıyor</b>\n🪄 ${e(kisa(metin, 300))}` }))?.result?.message_id;
  const { senaryo, hata } = await o.a.sahneDegistir(o.env, { ...sahneliIs(v.is, onceki), hazir_video: undefined }, no - 1, metin, { sozSabit: true });
  if (senaryo) {
    const istek = [onceki.istek, metin].filter(Boolean).join("; ").slice(-600), sahne = { no, istek, prompt: senaryo.sahne_promptlari[no - 1] };
    const { kimlik, hakBitti } = await sahneTaslagi(o, senaryo, no - 1);
    const yeni = { ...(await taslak()), sahne };
    await o.env.CHAT_MEMORY.put(TASLAK, JSON.stringify(yeni));
    await ekran(o, id, yeni, kimlik
      ? "🖼 Yukarıdaki hızlı taslaktır. Videoda sahne daha net çizilir, denetlenir ve bundan farklı olabilir. Beğenmediysen 🎬 ile yeniden yaz."
      : hakBitti ? "Taslağını gösteremedim, bugünkü ücretsiz çizim hakkı doldu. Sahne yine isteğine göre çizilir." : "Taslağını şu an çizemedim. Sahne yine isteğine göre çizilir.");
  } else await ekran(o, id, t, `⚠️ ${e(hata || "Yapay zekâ şu an yanıt veremedi.")} Birazdan yeniden yazabilirsin.`);
  if (mesaj) await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "deleteMessage", { chat_id: o.chatId, message_id: mesaj });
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
  const { anlatici_kayit, ...temiz } = d.sahne ? sahneliIs(is, d.sahne) : is;
  const ek = {
    ...(klon ? { anlatici_kayit: { soz: klon.soz, ses: klon.ses } } : SESLER[d.ses] ? { anlatici_cins: d.ses } : anlatici_kayit ? { anlatici_kayit } : {}),
    ...(d.ton ? { anlatici: d.ton, anlatici_elle: true } : {}),
    ...(d.muzik ? { muzik: d.muzik } : {}),
    ...(d.parca ? { muzik_kayit: muzik.muzik_kayit } : {}),
    ...(d.altyazi ? { altyazi: d.altyazi } : {}),
    ...(d.kapak ? { kapak: d.kapak } : {}),
  };
  await basaKoy(o, kuyruk, { k, is: temiz }, ek, {
    // Daha önce düzeltilmiş videonun sesi saklı okumada değildir, yeniden okunur; kendi kaydı olanınki oradadır
    ses: Boolean(d.ses || (asil !== k.id && k.yeniden?.ses)),
    ton: Boolean(d.ton || (asil !== k.id && k.yeniden?.ton)),
    ...(d.sahne ? { sahne: d.sahne.no } : {}),
    ...(d.parca && muzik.muzik_kayit ? { muzik: true } : {}), // dosyası gelmezse eski müzikle yenisi çıkmasın
    paylas: paylasilir(k),
    ...(Object.keys(d).length === 1 && d.kapak && k.videoId ? { kapak: k.videoId } : {}),
  }, "");
  await o.env.CHAT_MEMORY.delete(TASLAK);
}

/** /cizmeden <iş> [ses|ton|muzik|altyazi|kapak|sahne|sil|sirala] [değer]; sahne <numara> [yaz|ayni] */
export async function cizmedenKomutu(cmd, parts, o) {
  if (cmd !== "/cizmeden") return false;
  const [, id = "", ne = "", deger = "", ek = ""] = parts.map(String);
  const kayitli = await oku(o, TASLAK);
  let t = kayitli?.id === id ? kayitli : { id };
  const yaz = async (secim) => {
    t = { ...t, ...secim };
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
  } else if (ne === "sahne") {
    const no = Math.trunc(Number(deger)) || 0, v = ek && (await bul(o, id));
    if (!v || sahneEngeli(v, no)) await sahneEkrani(o, id, t, no);
    else if (ek === "ayni") {
      await yaz({ sahne: { no } });
      await ekran(o, id, t);
    } else
      await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", {
        chat_id: o.chatId,
        text: `${SAHNE_ISTEMI}${no} • #${id}\n${t.sahne?.no === no && t.sahne.istek ? `Şimdiki isteğin: ${t.sahne.istek}\n\nÜstüne ne değişsin?` : "Bu sahnenin görüntüsünde ne değişsin?"} Bu mesaja yanıt olarak yaz.`,
        reply_markup: { force_reply: true, input_field_placeholder: "Örn: gece olsun, yağmur yağsın" },
      });
  } else {
    if (ne === "sil") await yaz({ ses: "", ton: "", muzik: "", parca: "", altyazi: "", kapak: "", sahne: null });
    await ekran(o, id, t);
  }
  return true;
}

/** Kapak yazısı ya da sahne isteminin yanıtıysa seçime yazar. */
export async function cizmedenYaniti(o, istem, metin) {
  const [, no, sahneninIsi] = String(istem || "").match(/^🎬 SAHNE DEĞİŞİKLİĞİ • (\d+) • #([\w-]+)\n/u) || [];
  if (no && !metin.startsWith("/")) return sahneYaz(o, sahneninIsi, Number(no), metin).then(() => true);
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
