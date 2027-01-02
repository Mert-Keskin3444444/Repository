/**
 * Yeni bağlanan hesap boş kalmasın: Mert düğmeye basınca botta kopyası duran eski videolar o hesaba eskiden yeniye, günde bir tane yüklenir.
 *
 * Düğme hesaba "doldur" işareti koyar ya da kaldırır, video kalmayınca işaret kendiliğinden kalkar. Açılan iş olağan yükleme işidir
 * (sosyal_yayin.js), "dolgu" alanında günü yazar. O hesapta işi olan video, nasıl bitmiş olursa olsun, bir daha seçilmez: aynı video iki
 * kez gitmez, "Paylaşma" denen geri gelmez.
 */
import { ciz, dugme, e, gun } from "./panel.js";
import { paylasListe, paylasMeta, SAKLA_SN } from "./paylas.js";
import { hesapAdi } from "./sosyal_platform.js";
import { acikMi, diliUyar, hesapOku, hesapYaz, isHepsi, isYaz, vakti } from "./sosyal_yayin.js";
import { bosSaatler, gunluSaat, takvimSaatleri } from "./takvim.js";

const SAATLER = [12, 15, 21, 18, 9]; // yeni videonun çıktığı takvim saatine denk gelmeyen ilki
const PAY_MS = 3600000;

/** Hesaba hiç gitmemiş, YouTube'da herkese açık ve `ts` anında kopyası hâlâ duran videoların kimlikleri, eskisi önce. */
export async function eskiVideolar(o, h, isler, ts = Date.now()) {
  const [kopyalar, gecmis] = await Promise.all([paylasListe(o.env), o.a.kvGet(o.env, "uretim_gecmis", [], "json")]);
  const acikta = new Set(gecmis.filter((k) => k.videoId && k.durum === "yayinda").map((k) => k.videoId));
  const adaylar = kopyalar.filter((k) => k.ts + SAKLA_SN * 1000 > ts + PAY_MS && !isler.some((i) => i.v === k.id && i.h === h.id)).reverse();
  const metalar = await Promise.all(adaylar.map((k) => paylasMeta(o.env, k.id)));
  return adaylar.filter((_, n) => metalar[n] && !metalar[n].kendi && diliUyar(h, metalar[n]) && acikta.has(metalar[n].youtube)).map((k) => k.id);
}

/** Sıradaki eski video için iş açar. Döner: açıldıysa ya da bugünün sırası doluysa true, video kalmadıysa false. */
async function siradakiniAc(o, h, hemen = false) {
  const dolu = (isler) => isler.some((i) => i.h === h.id && (["planli", "gonderildi"].includes(i.durum) || i.dolgu >= gun(Date.now()) || (i.durum === "hata" && i.anahtar)));
  const isler = await isHepsi(o);
  if (dolu(isler)) return true;
  const saatler = await takvimSaatleri(o);
  const ts = h.plan ? vakti(h, isler) : hemen ? Date.now() : bosSaatler([SAATLER.find((s) => !saatler.includes(s)) ?? SAATLER[0]], [], 1)[0];
  const [v] = await eskiVideolar(o, h, isler, ts);
  if (!v) return false;
  const guncel = await isHepsi(o); // videolar okunurken yeni video sıraya girmiş olabilir
  if (!dolu(guncel) && !guncel.some((i) => i.v === v && i.h === h.id)) await isYaz(o, [...guncel, { id: `${v}.${h.id}`, v, h: h.id, durum: "planli", ts, deneme: 0, dolgu: gun(ts) }]);
  return true;
}

async function isaretle(o, id, doldur) {
  const kayit = await hesapOku(o);
  const h = kayit.hesaplar.find((x) => x.id === id);
  if (h) await hesapYaz(o, (Object.assign(h, { doldur }), kayit));
  return h;
}

/** Düğme: açınca ilk video hemen yola çıkar, kapatınca daha gönderilmemiş olan sıradan kalkar. Ekrana yazılacak notu döner. */
export async function dolguAyarla(o, id, ac) {
  const h = await isaretle(o, id, ac || undefined);
  if (!h) return "";
  if (!ac) {
    // Platforma ulaşmış olabilecek iş durur: kaydı silinirse aynı video ikinci kez seçilirdi.
    const gitmedi = (i) => i.h === id && i.dolgu && i.durum === "planli" && !i.kuruluyor && !i.oturum && !i.kilit;
    await isYaz(o, (await isHepsi(o)).filter((i) => !gitmedi(i)));
    return "⏹ Eski videolar durduruldu. Yeni biten videolar gitmeyi sürdürür.";
  }
  if (acikMi(h) && (await eskiVideolar(o, h, await isHepsi(o))).length) {
    await siradakiniAc(o, h, true);
    return "⏪ Başladı, eski videolar günde bir tane yüklenecek.";
  }
  await isaretle(o, id, undefined);
  return acikMi(h) ? "Botta bu hesaba yüklenecek başka eski video yok." : "Hesap şu an yükleme alamıyor.";
}

/** Zamanlayıcı: işaretli hesaplara günün eski videosunu koyar, bitince haber verir. */
export async function dolguIlerlet(o, hesaplar) {
  for (const h of hesaplar.filter((x) => x.doldur && acikMi(x))) {
    if (await siradakiniAc(o, h)) continue;
    await isaretle(o, h.id, undefined);
    await ciz({ ...o, messageId: null }, [`✅ <b>${e(hesapAdi(h))}</b>: yüklenecek eski video kalmadı.`, "Bundan sonra yalnız yeni biten videolar gider."], [[dugme("📊 Sonuçlar", "+/sosyal sonuc"), dugme("📲 Sosyal Medya", "+/sosyal")]]);
  }
}

/** Hesap ekranındaki satır ve düğme; söylenecek bir şey yoksa ikisi de null. */
export async function dolguEkrani(o, h, isler) {
  if (!acikMi(h)) return {};
  const n = (await eskiVideolar(o, h, isler)).length;
  if (h.doldur) {
    const siradaki = isler.find((i) => i.h === h.id && i.dolgu && i.durum === "planli" && i.ts > Date.now());
    return { satir: `\n⏪ Eski videolar günde bir tane yükleniyor${siradaki ? `, sıradaki ${gunluSaat(siradaki.ts)}` : ""}. ${n ? `Kalan: ${n}` : "Sonuncusu da sırasını aldı"}.`, tus: [dugme("⏹ Eski Videoları Durdur", `/sosyal doldur ${h.id} 0`)] };
  }
  return n ? { satir: `\n⏪ Bu hesaba gitmemiş ${n} eski video botta duruyor. İstersen günde bir tane yüklenir; elinle yüklediğin varsa o da gider.`, tus: [dugme(`⏪ Eski Videoları da Yükle (${n})`, `/sosyal doldur ${h.id} 1`)] } : {};
}
