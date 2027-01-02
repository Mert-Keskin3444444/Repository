/**
 * Botun kendi kendine ne yaptığının raporu: kodu, videoları, sohbeti. Mert günlük raporunda ve /onarim ekranında, ekip onarıcının günlüğünde okur.
 * Günlük herkese açık olduğu için raporda yalnız sayılar ve kusur türleri vardır: başlık, söz ve istek girmez.
 */
import { KUSURLAR } from "./inceleme.js";
import { takilmaSayisi } from "./ogren.js";

export const RAPOR_GUN = 7;
const DEFTER = "hata_defteri"; // kaset.js'teki ad; oradan alınırsa panel.js ile dosyalar birbirini bekler

export async function kendiRaporu(env, simdi = Date.now()) {
  const oku = (ad) => env.CHAT_MEMORY.get(ad, "json").catch(() => null);
  const [defter, inceleme, ders, alistirma] = await Promise.all([DEFTER, "inceleme", "asistan_ders", "asistan_alistirma"].map(oku));
  const yeni = (ts) => simdi - ts < RAPOR_GUN * 86400000;
  const isler = (Array.isArray(defter) ? defter : []).filter((k) => yeni(k.degisti || k.son)), say = (...d) => isler.filter((k) => d.includes(k.durum)).length;
  const videolar = (inceleme?.videolar || []).filter((v) => yeni(v.ts)), kusurlar = {};
  for (const v of videolar) for (const kod of Object.keys(v.k || {})) if (KUSURLAR[kod]) kusurlar[kod] = (kusurlar[kod] || 0) + 1;
  const gunler = (alistirma?.gunler || []).filter((g) => yeni(Date.parse(g.gun))), topla = (alan) => gunler.reduce((t, g) => t + (g[alan] || 0), 0);
  return {
    kod: { bitti: say("onarildi", "eklendi"), yapamadi: say("birakildi", "yetmedi"), geri: say("geri_alindi"), sirada: say("yeni", "deneniyor") },
    video: { bakilan: videolar.length, kapanan: videolar.reduce((t, v) => t + Object.values(v.p || {}).flat().length, 0), kusurlu: videolar.filter((v) => Object.keys(v.k || {}).length).length, kusurlar, ders: inceleme?.ogren === false ? 0 : Object.keys(inceleme?.dersler || {}).length },
    sohbet: takilmaSayisi({ takilan: ders?.takilan || [], dersler: ders?.dersler || [], bilinen: ders?.bilinen }, simdi, RAPOR_GUN),
    alistirma: { soz: topla("n"), dogru: topla("dogru"), ogrendi: topla("ogrendi"), son: alistirma?.son || 0 },
  };
}

/** Raporun okunan hâli. Yapamadığı da yazılır. */
export function raporSatirlari({ kod, video, sohbet, alistirma }) {
  const sik = Object.entries(video.kusurlar).sort((a, b) => b[1] - a[1]).slice(0, 2).map(([k, n]) => `${KUSURLAR[k].ad} (${n})`);
  return [
    kod.bitti + kod.yapamadi + kod.geri + kod.sirada
      ? `🔧 Kodum: ${kod.bitti} işi bitirdim, ${kod.yapamadi} işi yapamadım${kod.geri ? `, ${kod.geri} değişikliğim geri alındı` : ""}${kod.sirada ? `, ${kod.sirada} iş sırada` : ""}.`
      : "🔧 Kodum: hata çıkmadı, bekleyen iş yok.",
    video.bakilan ? `🎬 Videolar: ${video.bakilan} videoya baktım, ${video.kusurlu ? `${video.kusurlu} tanesinde kusur gördüm. En çok: ${sik.join(", ")}` : "kusur görmedim"}.${video.kapanan ? ` ${video.kapanan} kusuru video bitmeden kendim düzelttim.` : ""}${video.ders ? ` Şu an ${video.ders} ders uyguluyorum.` : ""}` : "🎬 Videolar: incelenecek yeni video çıkmadı.",
    `💬 Sohbet: ${sohbet.takildi ? `${sohbet.takildi} kez takıldım` : "hiç takılmadım"}, ${sohbet.ders} söz öğrendim.${sohbet.bilinen ? ` ${sohbet.bilinen} sözü artık yapay zekâya sormadan yapıyorum.` : ""}${alistirma.soz ? ` Kendi alıştırmamda ${alistirma.soz} sözün ${alistirma.dogru} tanesini ilk seferde doğru anladım.` : ""}`,
  ];
}
