/**
 * Yayın takvimi (/takvim): pod bir kez açılıp birkaç video üretir, kanala her gün seçilen saatlerde birer birer çıkarlar.
 *
 * "Takvim" yayın modunda biten video YouTube'a gizli yüklenir (pod "auto" olmayan her modda böyle yapar) ve burada, dolu olmayan
 * ilk saate konur. Vakti gelince panelZamanlayici herkese açar ve ilk yorumu atar. Kayıtlar: yayin_plani [{ videoId, ts }]
 * (elle /zamanla ile ortaktır, dolu saate ikinci video konmaz) ve yayin_takvim { saatler }.
 */
import { ANA, ciz, dugme, e, gun, kisa, tarih } from "./panel.js";

export const TAKVIM_SAATLERI = [9, 12, 15, 18, 21];
const VARSAYILAN = [18];
const GUN = 86400000;
const PAY_MS = 30 * 60000; // yeni yüklenen videonun yüksek kalitesi YouTube'da işlensin, Mert de izlemeye vakit bulsun
const YAKIN_MS = 90 * 60000; // elle başka saate konan video da yakınındaki takvim saatini doldurur
const GUNLER = ["Pazar", "Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi"];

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

/** Videoları sırayla boş saatlere koyar. Döner: videoId -> yayın anı; zaten planlı video yerinde kalır. */
export async function takvimeKoy(o, videolar) {
  const [plan, saatler] = await Promise.all([oku(o, "yayin_plani", []), takvimSaatleri(o)]);
  const yeniler = [...new Set(videolar)].filter((v) => !plan.some((p) => p.videoId === v));
  const bos = bosSaatler(saatler, plan, yeniler.length);
  const son = [...plan, ...yeniler.map((videoId, i) => ({ videoId, ts: bos[i] }))];
  if (yeniler.length) await yaz(o, "yayin_plani", son);
  return Object.fromEntries(son.filter((p) => videolar.includes(p.videoId)).map((p) => [p.videoId, p.ts]));
}

/** Takvim modunda biten videonun bildirimi: metin ve düğmeler onay yerine yayın saatini gösterir. Mod kapalıysa ya da Mert videoyu takvimden çıkardıysa null. */
export async function takvimBildirimi(o, videoId, metin) {
  if ((await o.a.yayinModu(o.env)) !== "takvim" || (await oku(o, "uretim_gecmis", [])).some((k) => k.videoId === videoId && k.takvim_disi)) return null;
  const ts = (await takvimeKoy(o, [videoId]))[videoId];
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
      TAKVIM_SAATLERI.map((s) => dugme(`${saatler.includes(s) ? "✅ " : ""}${saatAdi(s)}`, `/takvim saat ${s}`)),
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
