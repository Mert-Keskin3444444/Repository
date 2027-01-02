/**
 * Yayın takvimi (/takvim): pod bir kez açılıp birkaç video üretir, kanala her gün seçilen saatlerde birer birer çıkarlar.
 *
 * "Takvim" yayın modunda biten video YouTube'a gizli yüklenir (pod "auto" olmayan her modda böyle yapar) ve burada, dolu olmayan
 * ilk saate konur. Vakti gelince panelZamanlayici herkese açar ve ilk yorumu atar. Kayıtlar: yayin_plani [{ videoId, ts }]
 * (elle /zamanla ile ortaktır, dolu saate ikinci video konmaz) ve yayin_takvim { saatler }.
 */
import { ANA, ciz, dugme, e, gun, kisa, tarih } from "./panel.js";

// Donuk: bu listeler ekrana aynen gider, yerinde değiştiren bir satır yayın saatini bozmadan hata verir.
export const TAKVIM_SAATLERI = Object.freeze([9, 12, 15, 18, 21, 23]); // günün altı deneme saatiyle aynı (wrangler.toml): karne 23:00'te çıkanı da sayar
const VARSAYILAN = Object.freeze([18]);
const GUN = 86400000;
const PAY_MS = 30 * 60000; // yeni yüklenen videonun yüksek kalitesi YouTube'da işlensin, Mert de izlemeye vakit bulsun
const YAKIN_MS = 90 * 60000; // elle başka saate konan video da yakınındaki takvim saatini doldurur
const GUNLER = Object.freeze(["Pazar", "Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi"]);

const oku = (o, k, v = null) => o.a.kvGet(o.env, k, v, "json");
const yaz = (o, k, v) => o.env.CHAT_MEMORY.put(k, JSON.stringify(v));
const saatAdi = (s) => `${String(s).padStart(2, "0")}:00`;
const gecerli = (liste) => TAKVIM_SAATLERI.filter((s) => liste.map(Number).includes(s));

/** Günlük yayın saatleri; bozuk ya da boş kayıtta varsayılan. */
export async function takvimSaatleri(o) {
  const s = gecerli([(await oku(o, "yayin_takvim"))?.saatler || []].flat());
  return s.length ? s : VARSAYILAN;
}

/** Dolu olmayan ilk `adet` yayın anı, eskiden yeniye. */
export function bosSaatler(saatler, plan, adet, simdi = Date.now()) {
  const gece = Date.parse(`${gun(simdi)}T00:00:00+03:00`);
  const bos = [];
  // Dolu saat sayısı planın boyunu aşamaz: bu kadar güne bakınca yeterince boş saat mutlaka çıkar.
  for (let g = 0; g <= plan.length + adet + 1 && bos.length < adet; g++) {
    for (const s of saatler) {
      const t = gece + g * GUN + s * 3600000;
      if (bos.length < adet && t >= simdi + PAY_MS && !plan.some((p) => Math.abs(p.ts - t) < YAKIN_MS)) bos.push(t);
    }
  }
  return bos;
}

/** "Bugün 18:00", "Yarın 09:00", "Çarşamba 31.12 18:00" */
export function gunluSaat(ts, simdi = Date.now()) {
  const g = gun(ts), [gunAy, saat] = tarih(ts).split(" ");
  if (g === gun(simdi)) return `Bugün ${saat}`;
  if (g === gun(simdi + GUN)) return `Yarın ${saat}`;
  return `${GUNLER[new Date(`${g}T00:00:00Z`).getUTCDay()]} ${gunAy} ${saat}`;
}

const GUN_ADI = ["pazar", "pazartesi", "salı", "çarşamba", "perşembe", "cuma", "cumartesi"];
// "Saat 8de evden çıkar" hikâyedir: araya yalnız videoyu ya da kanalı anan söz girebilir.
const YAYIN_FIILI = "(?:yayınla(?!n?d|n?m)|yayına\\s+(?:gir|al|ver)|yayında\\s+ol|herkese\\s+(?:açık\\s+olsun|aç(?!t|ıld|ıyo))|çıksın|paylaş(?!t|ıld|ıyo)|yükle(?!n?d|n?m|n?iyo))";
const SAYI_ADI = ["sıfır", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz"], SAYILAR = SAYI_ADI.slice(1).join("|");
const AY_ADI = ["ocak", "şubat", "mart", "nisan", "mayıs", "haziran", "temmuz", "ağustos", "eylül", "ekim", "kasım", "aralık"];
const HAFTANIN_GUNU = `(?:${[...GUN_ADI].sort((x, y) => y.length - x.length).join("|")})(?:\\s+gün[üu])?`;
const YAYIN_GUNU = `(?:(?<gunu>bugün|yarın|(?:öbür|ertesi) gün|(?<sonra>\\d{1,2}|${SAYILAR}) gün sonra|(?<ayin>\\d{1,2})\\s+(?<ay>${AY_ADI.join("|")})(?:['’]?[dt][ae])?|haftaya(?:\\s+${HAFTANIN_GUNU})?|${HAFTANIN_GUNU})\\s+)?`;
const YAYIN_SAATI = `${YAYIN_GUNU}(?:(?:bu\\s+)?(?<vakit>sabah|öğlen?|öğleden sonra|akşam|gece)\\p{L}*\\s+)?(?<saatli>saat\\s+)?(?:(?<sa>\\d{1,2})|(?:(?<on>on|yirmi)\\s*)?(?<bir>${SAYILAR})?(?<=\\p{L}{2}))(?:[:.](?<dk>\\d{2})|(?<bucuk>\\s*buçuk))?(?!\\d|\\s*(?:saniye|sn|sahne|video|dakika|dk|yaş|kişi|tane|gün|hafta|${AY_ADI.join("|")}|\\.))`;
const SAATTE = "(?:\\s*['’]?(?<eki>[dt][ea]|y?[ae]|[iıuü])|\\s*['’])?(?!\\p{L})";
const YAYIN_SOZU = [`${YAYIN_SAATI}${SAATTE}(?:\\s+(?:gibi|civarı|olunca|için|bu|bunu|onu|video|youtube|instagram|tiktok|kanal|herkese|otomatik|kendiliğinden)['’]?\\p{L}*)*\\s+${YAYIN_FIILI}`, `${YAYIN_FIILI}\\p{L}*\\s+${YAYIN_SAATI}${SAATTE}`].map((r) => new RegExp(`(?<!\\p{L})${r}`, "u"));
/** "Akşam sekizde" saattir; "bir de yayınla", "onda çıksın" değildir: yazıyla söylenen saatin önünde gün, vakit ya da "saat", sonunda -de aranır. */
const yayinSozu = (metin) => YAYIN_SOZU.map((r) => String(metin).toLocaleLowerCase("tr").match(r)).find((m) => m && (m.groups.sa || (/^[dt]/.test(m.groups.eki || "") && (m.groups.gunu || m.groups.vakit || m.groups.saatli))));
/** Yayın sözü çıkarılmış yazı: "yarın 18'de çıksın" senaryoya girmesin. */
export function yayinsiz(metin) {
  const m = yayinSozu(metin), yazi = String(metin);
  return m ? `${yazi.slice(0, m.index)} ${yazi.slice(m.index + m[0].length).replace(/^\p{L}+/u, "")}`.replace(/\s+/g, " ").trim() : yazi;
}
/** "yarın 18'de çıksın", "cuma akşam 8de yayınla" → yayın anı; söz yayınla ilgili değilse ya da saat söylenmediyse 0. */
export function yayinOku(metin, simdi = Date.now()) {
  const m = yayinSozu(metin);
  if (!m) return 0;
  const { gunu = "", vakit = "", sa, on, bir, bucuk } = m.groups, dk = bucuk ? 30 : m.groups.dk || 0;
  let saat = Number(sa ?? ({ on: 10, yirmi: 20 }[on] || 0) + Math.max(0, SAYI_ADI.indexOf(bir)));
  if (saat > 24 || Number(dk) > 59) return 0;
  if (vakit === "gece" && saat === 12) saat = 24;
  else if (saat < 12 && (/^(?:akşam|öğleden)/.test(vakit) || (vakit === "gece" && saat > 5) || (/^öğle/.test(vakit) && saat < 6) || (!vakit && !/^0/.test(sa || "") && saat && saat < 8))) saat += 12; // "yarın 6da çıksın" sabaha karşı değildir
  const gece = Date.parse(`${gun(simdi)}T00:00:00+03:00`), an = gece + saat * 3600000 + Number(dk) * 60000;
  if (gunu.startsWith("öbür")) return an + 2 * GUN;
  if (gunu === "yarın" || gunu.startsWith("ertesi")) return an + GUN;
  const { sonra, ayin, ay } = m.groups, bugun = new Date(`${gun(simdi)}T00:00:00Z`);
  if (sonra) return an + (Number(sonra) || SAYI_ADI.indexOf(sonra)) * GUN;
  if (ay) {
    const tarih = (yil) => Date.UTC(yil, AY_ADI.indexOf(ay), Number(ayin)) - bugun, fark = tarih(bugun.getUTCFullYear());
    if (new Date(+bugun + fark).getUTCDate() !== Number(ayin) || (an + fark <= simdi && fark > -60 * GUN)) return 0; // 30 şubat ya da geçen haftanın günü
    return an + (fark < 0 ? tarih(bugun.getUTCFullYear() + 1) : fark);
  }
  if (gunu.startsWith("haftaya")) {
    const h = GUN_ADI.indexOf(gunu.split(/\s+/)[1]), pazartesi = (8 - bugun.getUTCDay()) % 7 || 7;
    return an + (h < 0 ? 7 : pazartesi + ((h + 6) % 7)) * GUN;
  }
  const hafta = GUN_ADI.indexOf(gunu.split(" ")[0]);
  if (hafta >= 0) {
    const fark = (hafta - bugun.getUTCDay() + 7) % 7;
    return an + (fark || (an > simdi ? 0 : 7)) * GUN;
  }
  if (an > simdi) return an;
  return gunu ? 0 : an + GUN; // "bugün 15'te" ama saat geçmiş
}

/** Videoları sırayla boş saatlere koyar. Döner: videoId -> yayın anı; zaten planlı video yerinde kalır. */
export async function takvimeKoy(o, videolar) {
  const [plan, saatler] = await Promise.all([oku(o, "yayin_plani", []), takvimSaatleri(o)]);
  const yeniler = [...new Set(videolar)].filter((v) => !plan.some((p) => p.videoId === v));
  const bos = bosSaatler(saatler, plan, yeniler.length);
  const son = [...plan, ...yeniler.map((videoId, i) => ({ videoId, ts: bos[i] }))];
  if (yeniler.length) await yaz(o, "yayin_plani", son);
  return Object.fromEntries(son.filter((p) => videolar.includes(p.videoId)).map((p) => [p.videoId, p.ts]));
}

/** Mert videoyu isterken saat verdiyse o ana koyar; saat bu arada geçtiyse ilk zamanlayıcı turunda açılır. */
async function saatineKoy(o, videoId, an) {
  const plan = await oku(o, "yayin_plani", []);
  const ts = plan.find((p) => p.videoId === videoId)?.ts || Math.max(an, Date.now());
  if (!plan.some((p) => p.videoId === videoId)) await yaz(o, "yayin_plani", [...plan, { videoId, ts }]);
  return ts;
}

/**
 * Takvim modunda ya da istenirken saati söylenen (yayinAni) biten videonun bildirimi: metin ve düğmeler onay yerine yayın saatini
 * gösterir. Mod kapalıysa ya da Mert videoyu takvimden çıkardıysa null. "Onayımla" modunda verilen saat de düğmesini bekler.
 */
export async function takvimBildirimi(o, videoId, metin, yayinAni = 0) {
  const mod = await o.a.yayinModu(o.env);
  if (mod === "takvim" && yayinAni < Date.now()) yayinAni = 0; // söylediği saat geçmiş: sıradaki boş saate girer
  if (mod === "auto") yayinAni ||= (await oku(o, "yayin_plani", [])).find((p) => p.videoId === videoId)?.ts || 0; // bildirim ikinci kez geldi, iş kuyruktan düşmüş
  if ((mod !== "takvim" && !yayinAni) || (await oku(o, "uretim_gecmis", [])).some((k) => k.videoId === videoId && k.takvim_disi)) return null;
  if (mod === "manuel") {
    if (yayinAni < Date.now() + PAY_MS) return null;
    return {
      text: `${metin}\n\n🗓 ${gunluSaat(yayinAni)} çıksın demiştin. Aşağıdaki düğmeye basarsan o saatte kendiliğinden açılır.`,
      tuslar: [[dugme(`🗓 ${gunluSaat(yayinAni)} Yayınla`, `/zamanla ${videoId} ${yayinAni / 1000}`, "success")], [dugme("🚀 Hemen Yayınla", `/yayinla ${videoId}`), dugme("⏰ Başka Saat", `+/zamanla ${videoId}`)], [dugme("✏️ Düzenle", `+/yt ${videoId}`)]],
    };
  }
  const ts = yayinAni ? await saatineKoy(o, videoId, yayinAni) : (await takvimeKoy(o, [videoId]))[videoId];
  const [ilk, , ...kalan] = String(metin).split("\n"); // ikinci satır "aşağıdan yayınla" der, burada geçersizdir
  return {
    text: [ilk.replace(/^✅ HAZIR, ONAYINI BEKLİYOR/, "✅ HAZIR, TAKVİMDE"), `🗓 ${gunluSaat(ts)} kendiliğinden yayınlanacak. O zamana kadar gizli; beğenmezsen takvimden çıkar.`, ...kalan].join("\n"),
    tuslar: [
      [dugme("🚀 Beklemeden Yayınla", `/yayinla ${videoId}`, "success")],
      [dugme("⏰ Saati Değiştir", `+/zamanla ${videoId}`), dugme("🛑 Takvimden Çıkar", `+/zamanla ${videoId} iptal`)],
      [dugme("🗓 Takvim", "+/takvim"), dugme("✏️ Düzenle", `+/yt ${videoId}`)],
    ],
  };
}

const siradaOlmayan = (gecmis, plan) => gecmis.filter((k) => k.durum === "onay" && k.videoId && !k.takvim_disi && !plan.some((p) => p.videoId === k.videoId)).reverse(); // önce biten önce çıkar

/** Takvim kapalıyken planda kalan videolar için uyarı; plan boşsa ya da takvim açıksa null. Elle verilen saatler de plandadır, moddan bağımsız yayınlanır. */
export const kalanPlanNotu = (mod, plan) => (mod !== "takvim" && plan.length ? `⚠️ Saati verilmiş ${plan.length} video yine vakti gelince herkese açılır.` : null);
export const bosaltTusu = () => dugme("🛑 Hepsini Takvimden Çıkar", "/takvim bosalt", "danger");

async function takvimEkrani(o, { not = "", mod: yeniMod, saatler: yeniSaatler, plan: yeniPlan } = {}) {
  const [okunanMod, okunanSaatler, okunanPlan, gecmis, kuyruk] = await Promise.all([o.a.yayinModu(o.env), takvimSaatleri(o), oku(o, "yayin_plani", []), oku(o, "uretim_gecmis", []), o.a.kuyrukOku(o.env).catch(() => [])]);
  // Az önce yazılan değer KV'den eski okunabilir: ekran onu elden alır.
  const mod = yeniMod || okunanMod, acik = mod === "takvim", saatler = yeniSaatler || okunanSaatler, plan = yeniPlan || okunanPlan;
  const sira = [...plan].sort((x, y) => x.ts - y.ts).slice(0, 15);
  const bekleyen = siradaOlmayan(gecmis, plan);
  const adi = (id) => gecmis.find((k) => k.videoId === id)?.baslik || `Video ${id}`;
  const bos = bosSaatler(saatler, plan, 1)[0];
  await ciz(
    o,
    [
      not ? `${not}\n` : null,
      `🗓 <b>YAYIN TAKVİMİ</b>  •  ${acik ? "🟢 açık" : "⚪ kapalı"}`,
      acik ? "Biten her video gizli yüklenir, sıradaki boş saatte kendiliğinden herkese açılır." : "Açarsan biten videolar hemen çıkmaz: her biri sıradaki boş saatte kendiliğinden herkese açılır. Pod bir kez açılır, kanal her gün yayın yapar.",
      kalanPlanNotu(mod, plan),
      "",
      `Günlük saatler: <b>${saatler.map(saatAdi).join(", ")}</b>`,
      ...(sira.length ? ["", ...sira.flatMap((p, i) => [`<b>${i + 1}.</b> ${gunluSaat(p.ts)}`, `     ${e(kisa(adi(p.videoId), 80))}`])] : ["", "Sırada video yok."]),
      plan.length > sira.length ? `… ve ${plan.length - sira.length} video daha` : null,
      "",
      `İlk boş saat: <b>${gunluSaat(bos)}</b>${kuyruk.length ? ` • kuyrukta ${kuyruk.length} iş` : ""}`,
      bekleyen.length ? `🔔 Takvimde olmayan, onay bekleyen ${bekleyen.length} video var.` : null,
      sira.length ? "Saatini değiştirmek veya çıkarmak için numaraya dokun." : null,
    ],
    [
      ...Array.from({ length: Math.ceil(sira.length / 5) }, (_, i) => sira.slice(i * 5, i * 5 + 5).map((p, n) => dugme(`${i * 5 + n + 1}`, `/yt ${p.videoId}`))),
      bekleyen.length ? [dugme(`➕ Bekleyen ${bekleyen.length} Videoyu Takvime Diz`, "/takvim diz")] : null,
      plan.length ? [bosaltTusu()] : null,
      ...[0, 3].map((i) => TAKVIM_SAATLERI.slice(i, i + 3).map((s) => dugme(`${saatler.includes(s) ? "✅ " : ""}${saatAdi(s)}`, `/takvim saat ${s}`))),
      [acik ? dugme("🚀 Yayın Modunu Değiştir", "/yayin_mod") : dugme("🗓 Takvimi Aç", "/takvim ac", "success")],
      [dugme("🔄 Yenile", "/takvim"), ANA],
    ]
  );
}

/** Takvim komutuysa çalıştırıp true döner. */
export async function takvimKomutu(cmd, parts, o) {
  if (cmd !== "/takvim") return false;
  const [, is = "", deger = ""] = parts;
  if (is === "saat" && TAKVIM_SAATLERI.includes(Number(deger))) {
    const eski = await takvimSaatleri(o), s = Number(deger);
    const saatler = eski.includes(s) ? eski.filter((x) => x !== s) : gecerli([...eski, s]);
    if (!saatler.length) await takvimEkrani(o, { not: "⚠️ En az bir saat seçili kalmalı. Takvimi kapatmak için yayın modunu değiştir." });
    else {
      await yaz(o, "yayin_takvim", { saatler });
      await takvimEkrani(o, { saatler, not: "✅ Saatler değişti. Takvimdeki videolar yerinde kalır, yeniler bu saatlere konur." });
    }
  } else if (is === "ac") {
    const saatler = gecerli(deger.split(","));
    if (saatler.length) await yaz(o, "yayin_takvim", { saatler });
    await o.env.CHAT_MEMORY.put("yt_upload_mode", "takvim");
    await takvimEkrani(o, { mod: "takvim", not: "✅ Yayın takvimi açıldı.", ...(saatler.length ? { saatler } : {}) });
  } else if (is === "diz") {
    const [gecmis, plan] = await Promise.all([oku(o, "uretim_gecmis", []), oku(o, "yayin_plani", [])]);
    const bekleyen = siradaOlmayan(gecmis, plan);
    await takvimeKoy(o, bekleyen.map((k) => k.videoId));
    await takvimEkrani(o, { not: bekleyen.length ? `✅ ${bekleyen.length} video takvime dizildi, vakti gelince herkese açılacak.` : "✅ Takvime dizilecek video kalmamış." });
  } else if (is === "bosalt") {
    await yaz(o, "yayin_plani", []);
    await takvimEkrani(o, { plan: [], not: "🛑 Takvim boşaldı. Videolar gizli kaldı, onayını bekliyor." });
  } else await takvimEkrani(o);
  return true;
}

/** Zamanlayıcı son planlı videoyu yayınladıysa: takvim sürsün diye haber verir, kendisi pod açmaz. */
export async function takvimBosaldi(o) {
  if ((await o.a.yayinModu(o.env)) !== "takvim") return;
  const n = (await o.a.kuyrukOku(o.env)).length;
  await ciz(
    o,
    ["🗓 <b>TAKVİMDE VİDEO KALMADI</b>", n ? `Kuyrukta ${n} iş hazır; üretilirse takvim kendiliğinden dolar.` : "Kuyruk da boş. Birkaç video üretirsen takvim kendiliğinden dolar."],
    [n ? [dugme("▶️ Podu Aç ve Üret", "/uret_baslat", "success")] : [dugme("🎲 Rastgele", "+/uret_rastgele", "primary"), dugme("🏭 Oto-Fabrika", "+/otofabrika")], [dugme("🗓 Takvim", "+/takvim"), dugme("⚡ Panel", "+/panel")]]
  );
}
