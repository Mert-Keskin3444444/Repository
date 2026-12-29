/**
 * Başka açılış (/acilis): aynı hikâyeye iki açılış denenir, tutan kalır.
 *
 * Kuyruktaki videonun ilk sahnesi için üç açılış yazılır, dokunulan yerine geçer (ücretsiz). İlk sahnesinde bırakılan yayındaki videonun
 * hikâyesi, seçilen açılışla yeniden kuyruğa girer; öteki sahneler aynı kalır. İkisi de yayındayken ilk sahneyi geçenlerin payı karşılaştırılır
 * (koc.js terk.kalan) ve hangisinin izlettiği söylenir. Pod açılmaz, video kendiliğinden gizlenmez: ikisi de Mert'in dokunmasıyla olur.
 *
 * "Sonu Başta" (/acilis basta, geri alması /acilis duz): senaryo değişmez, çözümden hemen önceki an başa konur (video/otonom_basta.py). Kuyruktaki videoda açılıp kapanır,
 * yayındakinin hikâyesi öyle denenir.
 *
 * Düğmedeki damga gösterilen önerinin damgasıdır: öneri yenilendiyse eski mesajdaki düğme başka bir açılışı yazmasın.
 * Kayıtlar: acilis_oneri { kimlik: { ts, eski: şimdiki ilk söz, liste: [{ soz, goruntu }] } }, acilis_deneme { yeni işin kimliği: { ts, video: eski
 * videonun kimliği, baslik, eski, yeni: ilk sözler, durum: "yeni" | "eski" | "esit" } }.
 */
import { gerideKalanlar } from "./baslik.js";
import { videolariOku } from "./karne.js";
import { sahneIstegiUygula } from "./onizleme.js";
import { ANA, ciz, dugme, e, gecmisOku, isDegistir, kisa, para, sabitNotu, say } from "./panel.js";

const GUN = 86400000;
const OLCUM_GUN = 3; // koc.js de izlenmeyi bu kadar günde oturmuş sayar
const IZLENME_GUN = 7; // izleme raporu gelmiyorsa toplam izlenmeye bu kadar gün sonra bakılır
const FARK = 5; // ilk sahneyi geçenlerin payında bundan az puan rastlantıdır
const SENARYO_GUN = 30; // is_yedek bu kadar saklanır
const EKRANDA = 5, SAKLA = 40;

const oku = async (o, k) => (await o.a.kvGet(o.env, k, null, "json")) || {};
const enYeni = (kayitlar) => JSON.stringify(Object.fromEntries(Object.entries(kayitlar).sort(([, x], [, y]) => y.ts - x.ts).slice(0, SAKLA)));
const yaz = async (o, k, id, deger) => o.env.CHAT_MEMORY.put(k, enYeni({ ...(await oku(o, k)), [id]: deger }));
const damga = (x) => x.ts.toString(36);
const istegi = ({ soz, goruntu }) => `Bu sahne videonun açılışıdır: ilk karede olay çoktan başlamıştır. Görüntü: ${goruntu} Söylenecek söz: "${soz}"`;

/** Kuyruktaki iş ya da yayındaki videonun saklanan senaryosu: { is, kayit? } ya da { metin } (neden olmadığı). */
async function bul(o, kimlik) {
  const is = (await o.a.kuyrukOku(o.env)).find((k) => String(k.id) === kimlik);
  const kayit = is ? null : (await gecmisOku(o)).find((k) => k.videoId === kimlik);
  const x = is || (kayit && (await o.a.kvGet(o.env, `is_yedek:${kayit.id}`, null, "json")));
  if (!x) return { metin: kayit ? "Bu videonun senaryosu artık saklanmıyor, açılışını değiştiremem." : "Bu video artık kuyrukta değil." };
  if (x.bolumler) return { metin: "Bu film hazır bölümlerden birleşir, açılışı ayrı yazılmaz." };
  if (x.foto?.tanitim) return { metin: "Ürün tanıtımının sözleri senin yazdığın bilgiden gelir, açılışı ayrı değişmez." };
  const sabit = is && (await sabitNotu(o, is));
  if (sabit) return { metin: sabit.replace(/^⚠️ /u, "") };
  const { hazir_video, asil_id, yayin_ani, ...temiz } = x; // ilk videonun yayın saati kopyaya geçmez
  return { is: is || temiz, kayit };
}
const geriTusu = (kimlik, kayit) => [kayit ? dugme("⬅ Videoya Dön", `/yt ${kimlik}`) : dugme("⬅ İş Kartı", `/is ${kimlik}`), ANA];
const olmadi = (o, metin) => ciz(o, [`⚠️ ${metin}`], [[dugme("🎣 Başka Açılış", "/acilis"), dugme("📋 Kuyruk", "/kuyruk")], [ANA]]);

/** Uzun iş başlarken basılan mesaj bekleme yazısına döner; sonraki ekran da oraya yazılır. */
async function bekle(o, metin) {
  const r = await o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, o.messageId ? "editMessageText" : "sendMessage", { chat_id: o.chatId, text: metin, ...(o.messageId ? { message_id: o.messageId } : {}) });
  return { ...o, messageId: o.messageId || r?.result?.message_id };
}

/** Çözümden önceki sahnesi olmayan, konuşmalı ya da seçmeli videoda sonu başta gösterilmez (otonom_uretim.uret_video). */
const bastaOlur = (is) => !is.secim && !is.konusanlar?.length && is.seslendirmeler?.length >= 3;
const bastaTusu = (kimlik, is, kayit) =>
  !bastaOlur(is) || (kayit && is.sonu_basta) ? null : [is.sonu_basta ? dugme("▶️ Baştan Başlasın", `/acilis duz ${kimlik}`) : dugme("⏪ Sonu Başta Göster", `/acilis basta ${kimlik}`)];

const oneriEkrani = (o, kimlik, is, x, kayit, not = "") =>
  ciz(
    o,
    [
      not ? `${not}\n` : null,
      "🎣 <b>BAŞKA AÇILIŞ</b>",
      `Şimdiki: “${e(x.eski)}”`,
      ...x.liste.flatMap((a, i) => ["", `<b>${i + 1}.</b> “${e(a.soz)}”`, `     🖼 ${e(kisa(a.goruntu, 200))}`]),
      "",
      kayit
        ? `Dokunduğun açılışla aynı hikâye kuyruğa girer, öteki sahneler değişmez.${kayit.usd ? ` Üretimi yaklaşık ${para(kayit.usd)}.` : ""} İkisi de yayındayken üç gün sonra hangisinin izlettiğini söylerim.`
        : "Dokunduğun açılış ilk sahneye yazılır, öteki sahneler değişmez.",
    ],
    [x.liste.map((_, i) => dugme(`✅ ${i + 1}`, `/acilis sec ${kimlik} ${damga(x)}.${i}`, "success")), [dugme("🔁 Başka Üç Açılış", `/acilis yaz ${kimlik}`)], bastaTusu(kimlik, is, kayit), geriTusu(kimlik, kayit)]
  );

async function oner(o, kimlik) {
  const { is, kayit, metin } = await bul(o, kimlik);
  if (metin) return olmadi(o, metin);
  o = await bekle(o, "🎣 Hikâyene üç başka açılış yazıyorum...");
  const eski = is.seslendirmeler?.[0] || "", onceki = (await oku(o, "acilis_oneri"))[kimlik];
  const liste = await o.a.acilisYaz(o.env, is, onceki?.eski === eski ? onceki.liste.map((x) => x.soz) : []);
  if (!liste) return ciz(o, ["⚠️ Şu an başka bir açılış yazamadım, hikâye olduğu gibi duruyor."], [[dugme("🔄 Tekrar Dene", `/acilis yaz ${kimlik}`)], geriTusu(kimlik, kayit)]);
  const x = { ts: Date.now(), eski, liste };
  await yaz(o, "acilis_oneri", kimlik, x);
  await oneriEkrani(o, kimlik, is, x, kayit);
}

/** Süren deneme: yeni açılışlı hâli kuyrukta ya da yayında, sonucu daha belli değil. */
async function surenler(o) {
  const [deneme, kuyruk, gecmis] = await Promise.all([oku(o, "acilis_deneme"), o.a.kuyrukOku(o.env), gecmisOku(o)]);
  const yasiyor = (id) => kuyruk.some((k) => k.id === id) || gecmis.some((k) => k.id === id && k.durum !== "hata" && k.durum !== "silindi");
  return { deneme, gecmis, suren: new Set(Object.entries(deneme).filter(([id, x]) => !x.durum && yasiyor(id)).map(([, x]) => x.video)) };
}

async function sec(o, kimlik, secim) {
  const { is, kayit, metin } = await bul(o, kimlik);
  if (metin) return olmadi(o, metin);
  const x = (await oku(o, "acilis_oneri"))[kimlik], [d, no] = String(secim).split("."), yeni = x?.liste[no];
  if (!x || x.eski !== (is.seslendirmeler?.[0] || "")) return ciz(o, ["ℹ️ Senaryonun açılışı bu önerilerden sonra değişmiş, dokunmadım."], [[dugme("🎣 Yeni Açılışlar Yaz", `/acilis yaz ${kimlik}`)], geriTusu(kimlik, kayit)]);
  if (d !== damga(x) || !yeni) return oneriEkrani(o, kimlik, is, x, kayit, "ℹ️ Öneriler yenilenmiş, değiştirmedim. Şu ankiler bunlar:");
  if (!kayit) return sahneIstegiUygula(o, kimlik, 0, istegi(yeni));

  if ((await surenler(o)).suren.has(kimlik)) return zaten(o);
  o = await bekle(o, `⏳ Açılış değişiyor, öteki sahneler aynı kalıyor.\n🎣 “${yeni.soz}”`);
  const { senaryo, hata } = await o.a.sahneDegistir(o.env, is, 0, istegi(yeni));
  if (!senaryo) return ciz(o, [`⚠️ ${e(hata || "Yapay zekâ şu an yanıt veremedi.")} Kuyruğa bir şey eklemedim.`], [[dugme("🔄 Tekrar Dene", `/acilis sec ${kimlik} ${secim}`)], geriTusu(kimlik, kayit)]);
  await dene(o, kimlik, kayit, senaryo, x.eski, senaryo.seslendirmeler?.[0] || yeni.soz);
}

/** Kuyruktaki videoda "sonu başta"yı açar (ac) ya da kapatır; yayındaki videonun hikâyesini öyle yeniden kuyruğa koyar. */
async function basta(o, kimlik, ac) {
  const { is, kayit, metin } = await bul(o, kimlik);
  if (metin) return olmadi(o, metin);
  if (!bastaOlur(is)) return olmadi(o, "Bu açılış konuşmalı, seçmeli ve üç sahneden kısa videoda olmuyor.");
  if (ac ? is.sonu_basta : kayit || !is.sonu_basta) return olmadi(o, ac ? "Bu video zaten sonu başta göstererek açılıyor." : "Bu video zaten baştan başlıyor.");
  if (kayit && (await surenler(o)).suren.has(kimlik)) return zaten(o);
  let merak = null;
  if (ac) {
    o = await bekle(o, "⏪ Başta okunacak kısa sözü yazıyorum...");
    merak = await o.a.merakYaz(o.env, is.konu, is.seslendirmeler, { kapak: is.kapak });
  }
  if (kayit) return dene(o, kimlik, kayit, { ...is, sonu_basta: merak }, is.seslendirmeler[0], `⏪ ${merak === true ? "Sonu başta" : merak}`);
  // Söz yazılırken pod işi almış ya da senaryo yenilenmiş olabilir.
  const sabit = await sabitNotu(o, is);
  if (sabit) return olmadi(o, sabit.replace(/^⚠️ /u, ""));
  const oldu = await isDegistir(o, kimlik, (simdi) => {
    if (String(simdi.seslendirmeler) !== String(is.seslendirmeler)) return false;
    if (merak) simdi.sonu_basta = merak;
    else delete simdi.sonu_basta;
  });
  if (!oldu) return olmadi(o, "Bu video artık kuyrukta değil.");
  await ciz(
    o,
    merak
      ? ["✅ <b>SONU BAŞTA GÖRÜNECEK</b>", `🎬 ${e(kisa(is.baslik || is.konu, 110))}`, merak === true ? null : `⏪ “${e(merak)}”`, "", "Video, çözümden hemen önceki iki saniyeyle açılır, sonra hikâye başa döner. Senaryo ve üretim süresi değişmez."]
      : ["✅ Video yine baştan başlayacak.", `🎬 ${e(kisa(is.baslik || is.konu, 110))}`],
    [bastaTusu(kimlik, { ...is, sonu_basta: merak }), geriTusu(kimlik, kayit)]
  );
}

const zaten = (o) => ciz(o, ["ℹ️ Bu videonun başka açılışlı hâli zaten deneniyor, ikincisini eklemedim."], [[dugme("🎣 Denediklerin", "/acilis"), dugme("📋 Kuyruk", "/kuyruk")], [ANA]]);

/** Yayındaki videonun hikâyesini yeni açılışıyla kuyruğa koyar ve denemeyi kaydeder. */
async function dene(o, kimlik, kayit, senaryo, eski, yeni) {
  // Yazım dakikalar sürer: kuyruk ve denemeler yeniden okunur.
  const kuyruk = await o.a.kuyrukOku(o.env);
  if ((await surenler(o)).suren.has(kimlik)) return zaten(o);
  if (kuyruk.length >= 30) return ciz(o, ["⚠️ Kuyruk dolu (30 iş). Birkaçını üretince yeniden dene."], [[dugme("📋 Kuyruk", "/kuyruk")], geriTusu(kimlik, kayit)]);
  const id = `${Date.now().toString(36).slice(-6)}a`;
  await o.env.CHAT_MEMORY.put("uret_kuyruk", JSON.stringify([...kuyruk, { ...senaryo, id }]));
  await yaz(o, "acilis_deneme", id, { ts: Date.now(), video: kimlik, baslik: senaryo.baslik || kayit.baslik || "", eski, yeni });
  await ciz(
    o,
    ["✅ <b>YENİ AÇILIŞLA KUYRUKTA</b>", `🎬 ${e(kisa(senaryo.baslik || senaryo.konu, 110))}`, `🎣 “${e(yeni)}”`, "", "Eski video yayında kalır. Yenisi yayınlandıktan üç gün sonra hangisinin izlettiğini söylerim, tutmayanı tek dokunuşla gizlersin."],
    [[dugme("🖼 Sahneleri Gör (ücretsiz)", `/onizle ${id}`), dugme("🎬 İş Kartı", `/is ${id}`)], [dugme("▶️ Podu Aç ve Üret", "/uret_baslat", "success")], [ANA]]
  );
}

// ───────── Sonuç ─────────
/** Hangi açılış izletti: "yeni" | "eski" | "esit"; daha belli değilse "". y, x: { izlenme, kalan: ilk sahneyi geçenlerin yüzdesi } */
export function acilisSonucu(y, x, gecenGun) {
  if (y.kalan > 0 && x.kalan > 0) return y.kalan - x.kalan >= FARK ? "yeni" : x.kalan - y.kalan >= FARK ? "eski" : "esit";
  if (gecenGun < IZLENME_GUN) return "";
  // Eski video daha uzun süredir yayında: yenisi onu şimdiden geçtiyse açılış tutmuştur, yarısına varamadıysa tutmamıştır.
  return y.izlenme > x.izlenme ? "yeni" : y.izlenme < x.izlenme / 2 ? "eski" : "esit";
}
const SONUC = { yeni: "📈 yenisi tuttu", eski: "↩️ eskisi daha iyi", esit: "➖ başa baş" };

/** Üç günü dolan denemelerin sonucunu yazar; `haber` kapalıysa sessizce. karne.js ölçüm yaptıkça çağırır. */
export async function acilislariOlc(o, videolar, haber, simdi = Date.now()) {
  const deneme = Object.entries(await oku(o, "acilis_deneme")).filter(([, x]) => !x.durum);
  if (!deneme.length) return;
  const [gecmis, koc] = await Promise.all([gecmisOku(o), oku(o, "koc")]);
  for (const [id, x] of deneme) {
    const yeniId = gecmis.find((k) => k.id === id)?.videoId, [y, eski] = [yeniId, x.video].map((v) => videolar.find((k) => k.id === v));
    const gecen = y ? (simdi - y.ts) / GUN : 0;
    if (!y || !eski || gecen < OLCUM_GUN) continue; // birini Mert gizlediyse kararı o vermiştir
    const olcu = (v) => ({ izlenme: v.izlenme, kalan: koc.videolar?.[v.id]?.terk?.kalan });
    const durum = acilisSonucu(olcu(y), olcu(eski), gecen);
    if (!durum) continue;
    await yaz(o, "acilis_deneme", id, { ...x, durum });
    if (!haber) continue;
    const satir = (ad, soz, v) => [`<b>${ad}:</b> “${e(kisa(soz, 160))}”`, `     ${[olcu(v).kalan > 0 && `ilk sahneyi geçenler %${olcu(v).kalan}`, `${say(v.izlenme)} izlenme`].filter(Boolean).join(" • ")}`];
    const [tutan, tutmayan] = durum === "eski" ? [eski, y] : [y, eski];
    await ciz(
      o,
      [
        durum === "yeni" ? "📈 <b>YENİ AÇILIŞ TUTTU</b>" : durum === "eski" ? "↩️ <b>ESKİ AÇILIŞ DAHA İYİ ÇIKTI</b>" : "➖ <b>İKİ AÇILIŞ BAŞA BAŞ</b>",
        `🎬 ${e(kisa(x.baslik || y.baslik, 100))}`,
        "",
        ...satir("Yeni", x.yeni, y),
        ...satir("Eski", x.eski, eski),
        "",
        durum === "esit" ? "İkisi de yayında kalabilir." : "Tutmayanı gizlersen izleyici yalnız iyisini görür.",
      ],
      [durum === "esit" ? null : [dugme("🔒 Tutmayanı Gizle", `+/yt_gizle ${tutmayan.id}`)], [dugme("🎬 Videoyu Aç", `+/yt ${tutan.id}`), dugme("🎣 Başka Açılış", "+/acilis")]]
    );
  }
}

// ───────── Liste ─────────
/** Açılışı izleyiciyi tutmayan, senaryosu duran ve daha denenmemiş videolar. Hiçbirinin izleme raporu yoksa kanalın gerisinde kalanlar. */
export function tutmayanlar({ videolar, koc, gecmis, deneme, simdi = Date.now() }) {
  const denenen = new Set(Object.entries(deneme).flatMap(([id, x]) => [x.video, gecmis.find((k) => k.id === id)?.videoId]));
  const aday = videolar.filter((v) => !denenen.has(v.id) && gecmis.some((k) => k.videoId === v.id && k.ts > simdi - SENARYO_GUN * GUN));
  const terk = (v) => koc?.videolar?.[v.id]?.terk;
  if (videolar.some((v) => terk(v))) return aday.filter((v) => terk(v)?.sahne === 1).map((v) => ({ ...v, oran: terk(v).oran })).sort((x, y) => y.oran - x.oran);
  return gerideKalanlar(videolar, {}, simdi).filter((v) => aday.some((x) => x.id === v.id));
}

async function acilisEkrani(o) {
  const [okunan, koc, { deneme, gecmis, suren }] = await Promise.all([videolariOku(o), oku(o, "koc"), surenler(o)]);
  const son = [[dugme("🔄 Yenile", "/acilis"), dugme("📋 Kuyruk", "/kuyruk")], [ANA]];
  if (!okunan) return ciz(o, ["🎣 <b>BAŞKA AÇILIŞ</b>", "YouTube verisi şu an alınamadı. Birazdan yenile."], son);
  const liste = tutmayanlar({ videolar: okunan.videolar, koc, gecmis, deneme }).slice(0, EKRANDA);
  const denenen = Object.values(deneme).filter((x) => x.durum || suren.has(x.video)).slice(0, EKRANDA);
  await ciz(
    o,
    [
      "🎣 <b>BAŞKA AÇILIŞ</b>",
      "İzleyici ilk saniyelerde karar verir. Açılışı tutmayan videonun hikâyesini başka bir açılışla yeniden çekerim, hangisi izletirse söylerim.",
      "",
      ...(liste.length
        ? [`<b>${liste[0].oran ? "İlk sahnede bırakılanlar" : "Kanalın gerisinde kalanlar"}</b>`, ...liste.map((v, i) => `<b>${i + 1}.</b> ${e(kisa(v.baslik, 80))}\n     👁 ${say(v.izlenme)}${v.oran ? `, ilk sahnede yaklaşık %${v.oran} kadarı çıkıyor` : ""}`), "", "Başka açılış için numaraya dokun."]
        : ["🟢 Açılışı tutmayan video yok."]),
      koc.hata === "403" ? "\n⏱ Hangi sahnede bırakıldığını göremiyorum: YouTube oturumunda izlenme raporu izni yok." : null,
      ...(denenen.length ? ["", "<b>Denediklerin</b>", ...denenen.map((x) => `• ${e(kisa(x.baslik, 70))}\n     ${SONUC[x.durum] || "⏳ sürüyor"}`)] : []),
      "",
      "Kuyruktaki videonun açılışı ücretsiz değişir: kuyrukta videoyu aç, 🎣 Başka Açılış'a dokun.",
    ],
    [liste.length ? liste.map((v, i) => dugme(`${i + 1}`, `/acilis yaz ${v.id}`)) : null, koc.hata === "403" ? [dugme("📺 YouTube'u Yeniden Bağla", "/youtube_bagla")] : null, ...son]
  );
}

/** Açılış komutuysa çalıştırıp true döner. */
export async function acilisKomutu(cmd, parts, o) {
  if (cmd !== "/acilis") return false;
  const [, is, kimlik = "", secim = ""] = parts;
  if (!/^[\w-]{4,24}$/.test(kimlik)) await acilisEkrani(o);
  else if (is === "sec") await sec(o, kimlik, secim);
  else if (is === "basta" || is === "duz") await basta(o, kimlik, is === "basta");
  else await oner(o, kimlik);
  return true;
}
