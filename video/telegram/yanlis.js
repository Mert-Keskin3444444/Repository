/**
 * "Hata var: kuyrukta süre yanlış". Hata vermeyen ama yanlış gösteren ekranı bot kendisi göremez; Mert söyler, ekran deftere yazılır.
 * Yazdığı söz deftere yalnız veri olarak girer, burada hiçbir komut çalıştırmaz. Açılacak ekran aşağıdaki listeden seçilir: hepsi yalnız okur.
 */
import { anahtarsiz } from "./kaset.js";
import { kusurOku, kusurYaz, mesajVideosu } from "./kusur_soyle.js";
import { yanlisBildir } from "./onarim.js";
import { OZELLIKLER } from "./ozellik_liste.js";
import { kisa } from "./panel.js";

const ISTEM = "🔎 Hangi ekranda, ne yanlış?";
// Sıra önemli: "video ayarı" ayarlardan, "otofabrika" fabrikadan önce aranır.
const EKRANLAR = [
  [/kuyru/, "/kuyruk"], [/takvim|yayin plan/, "/takvim"], [/karne/, "/karne"], [/istatistik/, "/istatistik"], [/kazanc|para kazanma/, "/kazanc"], [/onay/, "/onaylar"],
  [/gecmis|uretilenler/, "/gecmis"], [/videolar/, "/videolar"], [/bakiye|harcama/, "/bakiye"], [/\bpod/, "/podlar"], [/rapor/, "/rapor"], [/otopilot/, "/otopilot"], [/fabrika/, "/otofabrika"],
  [/video ayar/, "/video_ayar"], [/\bayar/, "/ayarlar"], [/yardim|komutlar/, "/yardim"], [/nerede kal/, "/nerede"], [/sosyal|tiktok|instagram/, "/sosyal"], [/hesaplar/, "/hesaplar"], [/inceleme/, "/inceleme"],
  [/fikir/, "/fikir"], [/ozel gun/, "/gunler"], [/imza/, "/imza"], [/sesim/, "/sesim"], [/muzi[gk]/, "/muzigim"], [/yorum/, "/yorum"], [/\bdizi/, "/dizi"], [/\bfilm/, "/film"], [/\boylar|\boylama/, "/oylar"],
  [/hata defter|kendini onar/, "/onarim"], [/yeni video/, "/kat_video"], [/panel|ana ekran|ana menu/, "/panel"],
];
const KENDI = Object.values(OZELLIKLER); // botun kendi yazdığı ekranlar
const ACILAN = new Set([...EKRANLAR.map(([, k]) => k), ...KENDI.map((x) => x.komut)]);
/** Bu ekran deftere "yanlış gösteriyor" diye yazılabilir mi? */
export const bildirilir = (komut) => ACILAN.has(komut);
/** Düğmenin açtığı ekran; ekran değil de iş yaptıran düğmeyse "". */
const dugmeEkrani = (komut) => {
  const [, ad, id = ""] = String(komut).match(/^\+?(\/\w+)(?: ([\w-]+))?$/) || [];
  if (ad === "/is_sil" && id) return `/is ${id}`; // iş kartı
  if (ad === "/tekrar" && id) return `/kayit ${id}`; // geçmişteki videonun kartı
  if ((ad === "/yt" && id.length === 11) || (ad === "/karne" && id === "30")) return `${ad} ${id}`;
  return ACILAN.has(ad) ? ad : "";
};

export const sade = (x) => String(x || "").toLocaleLowerCase("tr").normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ı/g, "i").replace(/[^a-z0-9]+/g, " ").trim();
const adindan = (yazi) => KENDI.find((x) => yazi.includes(sade(x.ad)))?.komut || EKRANLAR.find(([desen]) => desen.test(yazi))?.[1] || "";
/** "Takvimde kuyruktaki video yok": önce "-de" ile söylenen ilk yer. */
export const sozdenEkran = (soz) => {
  const t = sade(soz);
  return t.split(" ").filter((k) => /[dt][ae]$/.test(k)).map(adindan).find(Boolean) || adindan(t);
};
/** Yanıt verilen mesaj hangi ekrandı: kartın düğmesi, "Yenile" düğmesi ya da başlığı. */
const mesajEkrani = (m) => {
  const tuslar = (m?.reply_markup?.inline_keyboard || []).flat().filter((d) => d.callback_data);
  const kendi = tuslar.map((d) => d.callback_data.match(/^\/ozellikler kapat (\w+)$/)?.[1]).find((ad) => Object.hasOwn(OZELLIKLER, ad || ""));
  if (kendi) return OZELLIKLER[kendi].komut;
  const kart = tuslar.map((d) => dugmeEkrani(d.callback_data)).find((k) => k.includes(" ") && !k.startsWith("/karne"));
  const yenile = tuslar.find((d) => /Yenile$/.test(d.text));
  return (tuslar.some((d) => /^\+?\/(?:is_sil|tekrar) /.test(d.callback_data)) && kart) || dugmeEkrani(yenile?.callback_data) || adindan(sade(String(m?.text || "").split("\n")[0]));
};

const SOZ = /^(?:bu(?:rada| ekran(?:da)?)? )?(?:(?:hata|yanlış(?:lık)?|sorun|bozukluk) var|ekran (?:yanlış|hatalı|bozuk)|(?:yanlış|hatalı|bozuk) ekran)(?![a-zA-ZÀ-ɏ])(?! m[ıi])(\s*:)?[\s:;,.!-]*/u;
/** "Hata var: ..." ise { soz, acik }. acik: iki noktayla ya da ekran diyerek yazılmış, başka bir şey sanılamaz. "Hata var mı?" sorudur, null döner. */
export function sikayet(metin) {
  const duz = String(metin).replace(/\s+/g, " ").trim();
  const m = duz.toLocaleLowerCase("tr").match(SOZ);
  return m && { soz: duz.slice(m[0].length), acik: Boolean(m[1]) || m[0].includes("ekran") };
}

/** Asistanın ilettiği şikâyet: sözdeki ekran deftere yazılır, hangi ekran olduğu anlaşılmazsa sorulur. */
export async function ekraniBildir(o, metin) {
  const soz = kisa(anahtarsiz(metin), 400), ekran = sozdenEkran(soz);
  return ekran && soz ? yanlisBildir(o, o.a.guncellemeIsle, ekran, soz) : ekranSor(o, ekran, soz);
}

const VIDEO_SOZU = /\b(?:bozuk|kotu|garip|tuhaf|sacma|yanlis|hatali|degisik|fazla|eksik|olmamis|kayik|kopuk|cirkin|duzgun degil|iki tane|uc tane|degisiyor?|kipirdamiyor?|uymuyor?)\b/;
/** Mert'in yazısı bir ekranın yanlışını ya da videodaki kusuru söylüyorsa kaydeder, true döner. Başkasından iletilen mesaj onun sözü sayılmaz. */
export async function yanlisYaniti(o, msg, metin, isle) {
  if (metin.startsWith("/") || msg?.forward_origin || String(msg?.from?.id) !== String(o.env.TELEGRAM_USER_ID) || String(o.chatId) !== String(o.env.TELEGRAM_USER_ID)) return false;
  const asil = msg.reply_to_message, istem = String(asil?.text || "");
  const satir = (ad) => istem.match(new RegExp(`^${ad}: (.+)$`, "m"))?.[1] || "";
  const soruldu = istem.startsWith(ISTEM);
  // Videonun mesajına "kolu bozuk çıkmış" diye yanıt: "hata var" demesi gerekmez
  const videosu = asil && !soruldu && metin.length <= 300 ? await mesajVideosu(o, asil) : null, kusur = kusurOku(metin);
  const kusuru = () => kusurYaz(o, { id: videosu ? String(videosu.id) : "", ...kusur }).then(() => true);
  if (videosu && !sikayet(metin) && (kusur.kodlar.length || kusur.sesli) && VIDEO_SOZU.test(sade(metin))) return kusuru();
  const s = soruldu ? { soz: [satir("Yazdığın"), metin].filter(Boolean).join(". "), acik: true } : sikayet(metin);
  if (!s || (!s.acik && asil && !asil.reply_markup?.inline_keyboard)) return false; // "Konunu yaz" istemine "Sorun var diyen robot" yanıtı konudur
  const soz = kisa(anahtarsiz(s.soz), 400);
  const ekran = (soruldu && dugmeEkrani(satir("Ekran"))) || (asil && !soruldu && mesajEkrani(asil)) || sozdenEkran(soruldu ? metin : soz) || sozdenEkran(soz);
  if (!soruldu && (kusur.kesin || (!ekran && kusur.video && kusur.kodlar.length))) return kusuru(); // kartı ya da ekranı değil, videonun kendisi bozuk
  if (ekran && soz) return yanlisBildir(o, isle, ekran, soz).then(() => true);
  if (!s.acik && !asil && soz) return false; // "Sorun var, videoda ses yok": ekran değil, sohbet
  await ekranSor(o, ekran, soz);
  return true;
}
const ekranSor = (o, ekran, soz) =>
  o.a.tgCall(o.env.TELEGRAM_BOT_TOKEN, "sendMessage", {
    chat_id: o.chatId, text: [ISTEM, ekran && `Ekran: ${ekran}`, soz && `Yazdığın: ${soz}`, "Bu mesaja yanıt yaz."].filter(Boolean).join("\n"),
    reply_markup: { force_reply: true, input_field_placeholder: "Örn: kuyrukta süre yanlış" },
  });
