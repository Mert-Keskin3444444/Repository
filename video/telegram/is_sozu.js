/**
 * Mert'in kısa iş sözleri: "son videoyu sil", "vazgeçtim silme", "düzeldi mi", "sesi kıs", "kuyruk ekranına süre ekle".
 * 2 Ocak 2027 sınavında küçük model "son video" deyince listenin en altındaki en eski videoyu seçti, başlamamış düzeltmeye "evet, düzeldi" dedi,
 * "vazgeçtim silme" sözünde silme düğmesi çıkardı. Hangi videonun söylendiği ve düzeltmenin nerede olduğu kayıttadır: ona sorulmaz.
 * Burada hiçbir iş yapılmaz, yalnız ne yapılacağı söylenir; silen, gizleyen, para harcatan iş yine düğmesini bekler.
 */
import { asili } from "./cizmeden.js";
import { sade, sozdenEkran } from "./yanlis.js";
import { yaziyiAc } from "./soz_defteri.js";

/** Sohbet kaydına yazılan not: düğme çıktı, Mert henüz dokunmadı. */
export const ONAY_BEKLER = "(onay düğmesi gösterildi, henüz yapılmadı)";
const ON_DK = 600000, SAAT = 3600000;
const notlar = (gecmis, sure, simdi) => gecmis.filter((m) => m.role === "model" && simdi - (m.yanit || m.ts || 0) < sure).map((m) => String(m.parts?.[0]?.text || "")).reverse();

/** Botun son on dakikadaki son yazısı, yoksa "". */
export const yakinNot = (gecmis, simdi = Date.now()) => notlar(gecmis, ON_DK, simdi)[0] || "";

// ───────── Vazgeçme ─────────
const VAZ = /^(?:vazgec(?:tim|tik|iyorum|elim)?|bosver(?:sene|elim|dim)?|iptal|gerekyok|istemiyorum|istemem|kalsin|dursun)$/;
const YAPMA = /^(?:sil|yap|gizle|kapat|ac|baslat|ekle|yukle|yayinla|degistir|gonder|uret|cek|ciz|kaldir|dokun|elle)m[ae](?:sana|sene|yin|yelim|yalim)?$/;
const RISKLI_YAPMA = /^(?:sil|gizle|kapat|yayinla|kaldir)m[ae]/;
const DOLGU = /^(?:tamam|tmm|ok|yok|hayir|dur|ya+|be|hadi|neyse|sen|sakin|hic|onu|bunu|sunu|o|bu|su|son|en|videoyu|isi|simdi|simdilik|artik|abi|kanka|kocum|et|ettim)$/;
/** "Vazgeçtim silme", "boşver kalsın": yanıtı ya da "". Sözde başka bir istek varsa karışmaz. */
function vazgecti(x, [son = ""]) {
  const l = x.replace(/\bbos ver/g, "bosver").replace(/\bvaz gec/g, "vazgec").replace(/\bgerek yok\b/g, "gerekyok").split(" ").filter(Boolean);
  const vaz = l.some((s) => VAZ.test(s)), yapma = l.some((s) => YAPMA.test(s)), bekliyor = son.includes(ONAY_BEKLER);
  if (l.length > 7 || !l.every((s) => VAZ.test(s) || YAPMA.test(s) || DOLGU.test(s))) return "";
  if (bekliyor && (vaz || yapma)) return "Tamam, vazgeçtik. Düğmeye dokunmadıysan hiçbir şey değişmedi.";
  return vaz && l.some((s) => RISKLI_YAPMA.test(s)) ? "Tamam, dokunmuyorum." : "";
}

// "İptal et", "dur", "videoyu durdur": ne olduğu söylenmez, o an süren iş kayıttan bulunur. "Vazgeçtim" süren üretimi durdurmaz, yalnız yazılanı ve az önce ekleneni anlatır.
const IPTAL_EK = "hadi|tamam|ya+|sen|hemen|simdi|lutfen|abi|kanka|yok|hayir|artik|neyse|bunu|onu|sunu|bu|o";
const IPTAL = new RegExp(`^(?:(?:${IPTAL_EK}) )*(?:(?:(?:videoyu|videoyu yapmayi|uretmeyi|yapmayi|yazmayi|senaryoyu|isi|islemi) )?(?:iptal(?: et(?:sene|elim)?)?|durdur(?:sana|alim)?)|dur(?:sana)?|videoyu (?:birak|kes|yapma|uretme)|(vazgec(?:tim|tik)?))(?: (?:${IPTAL_EK}|dur|iptal(?: et)?))*$`);
function iptal(d, x, son) {
  const m = IPTAL.exec(x), yazilan = m && d.taslaklar?.findLast((t) => t.yaziliyor);
  if (!m) return null;
  if (yazilan) return { isler: [{ is: "kuyruk_sil", id: yazilan.v.kimlik }] };
  const eklenen = /kuyru|yeni video/iu.test(son[0] || "") && d.kuyruk.findLast((k) => !(d.u && String(d.u.id) === String(k.id)));
  if (eklenen) return { isler: [{ is: "kuyruk_sil", id: String(eklenen.id) }] };
  if (d.u && !m[1]) return { isler: [{ is: "pod_kapat", id: d.h?.uretim?.[0]?.id || "" }] };
  if (m[1] && !son.length) return null; // neden vazgeçtiği belli değil
  return { yanit: son.length ? "Tamam, vazgeçtik." : "Şu an süren bir iş yok, durduracak bir şey bulamadım." };
}

// ───────── Hangi video ─────────
const SON_VIDEO = /\b(?:en )?son(?:uncu)? (?:cikan |biten |yuklenen |yukledigi\w+ |attigi\w+ |yaptigi\w+ |uretilen )?video(?!lar)/;
// "Son videodan önceki", "son video hariç", "son video kalsın": son video söyleniyor ama iş onun değil. "Son videonun altındaki yazı" yine onundur.
const SON_DEGIL = /\b(?:onceki\w*|oncesindeki\w*|haric\w*|disinda\w*|digerleri\w*)\b|\b(?:altinda|ustunde)ki(?: video|n[iea]\b)|\bson(?:uncu)? (?:\w+ )?video\w* (?:degil|kalsin|dursun|dokunma\w*|elleme\w*)\b/;
// Videoyu başka türlü tarif ediyorsa yapay zekânın seçtiği kalır.
const TARIF = /\d|\b(?:onceki|evvelki|gecen|dun\w*|ilk|eski\w*|diger\w*|obur\w*|oteki\w*|sabah\w*|aksam\w*|gece\w*|ogle\w*|pazar\w*|sali\w*|carsamba\w*|persembe\w*|cuma\w*|iki|uc|birinci\w*|ikinci\w*|ucuncu\w*|hakkinda\w*|olan)\b/;
const KAYITTAN = new Set(["sorun_bildir", "cizmeden_duzelt", "yeniden_uret"]), YOUTUBEDE = new Set(["gizle", "yayinla", "zamanla", "yt_duzenle", "ceviri"]);
const kokler = (x) => sade(x).split(" ").filter((s) => s.length > 3 && s !== "video").map((s) => s.slice(0, 5));
const adiGeciyor = (k, sozler) => ((s) => kokler(k.baslik).some((y) => s.includes(y)))(kokler(sozler));
/** Söz videoyu adıyla anıyor mu: başlığından iki söz ya da "kemal videosunu". Tek söz yetmez: "son video çok karanlık" Karanlık adlı videoyu anlatmaz. */
const adiyla = (k, x) => {
  const l = x.replace(SON_VIDEO, " ").split(" ").filter(Boolean), ad = new Set(kokler(k.baslik)), gecen = l.map((s) => s.length > 3 && ad.has(s.slice(0, 5)));
  return new Set(l.filter((_, i) => gecen[i]).map((s) => s.slice(0, 5))).size > 1 || gecen.some((g, i) => g && /^(?:video|isimli|adli)/.test(l[i + 1] || ""));
};
/** Az önce konuşulan video: botun son notlarındaki kimlik ya da başlık. */
function konusulan(d, l) {
  for (const n of l) {
    const k = d.gecmis.find((x) => new RegExp(`(?<![\\w-])${String(x.id).replace(/[^\w-]/g, "")}(?![\\w-])`).test(n) || (x.baslik && n.includes(x.baslik)));
    if (k) return k;
  }
  return null;
}
export const konusulanVideo = (d, gecmis, simdi = Date.now()) => konusulan(d, notlar(gecmis, SAAT, simdi));
/** Az önce bir video konuşuldu, yazıldı ya da bot bir şey sordu mu: "müzik olmasın" o zaman onu anlatıyor olabilir. */
export const sozBaglami = (d, gecmis, simdi = Date.now()) => Boolean(konusulanVideo(d, gecmis, simdi)) || notlar(gecmis, ON_DK, simdi).slice(0, 2).some((n) => /\?|kuyru|yeni video|senaryo|yaz[ıi]l[ıi]yor/iu.test(n));
const sonBiten = (d) => d.gecmis.find((k) => !["hata", "silindi"].includes(k.durum)), yuklu = (k) => Boolean(k.videoId) && k.durum !== "silindi"; // "silindi": YouTube'dan elle silinmiş
/** İşin videosu: söz "son video" diyorsa o; videoyu hiç tarif etmiyorsa az önce konuşulan, yoksa aynı durumdakilerin en yenisi. */
export function hangiVideo(d, v, metin, gecmis = [], simdi = Date.now()) {
  const yt = YOUTUBEDE.has(v.is), id = String(v.id || "");
  if (!yt && !KAYITTAN.has(v.is)) return v.id;
  const x = sade(metin), ad = (k) => (k ? (yt ? k.videoId : k.id) : v.id), yayinda = (k) => k.durum === "yayinda";
  const secilen = id && d.gecmis.find((k) => k.id === id || k.videoId === id);
  if (SON_VIDEO.test(x)) {
    if (SON_DEGIL.test(x) || (secilen && adiyla(secilen, x))) return v.id;
    const l = yt ? d.gecmis.filter(yuklu) : d.gecmis;
    return ad(["yayinla", "zamanla"].includes(v.is) ? l.find((k) => !yayinda(k)) || l[0] : yt || v.is === "yeniden_uret" ? l[0] : sonBiten(d));
  }
  if (!secilen || TARIF.test(x) || (v.is === "zamanla" && d.plan?.some((p) => p.videoId === id))) return v.id; // saati kurulu video: "yayın saatini iptal et"
  const sozler = [metin, ...gecmis.filter((m) => m.role === "user" && simdi - (m.ts || 0) < SAAT).map((m) => m.parts?.[0]?.text)].join(" ");
  if (adiGeciyor(secilen, sozler)) return v.id;
  const once = konusulan(d, notlar(gecmis, SAAT, simdi));
  return ad(once && (!yt || once.videoId) ? once : d.gecmis.find((k) => k.durum === secilen.durum && (!yt || k.videoId)));
}

// ───────── Düzeldi mi ─────────
/** Düzeltme ekranı. Görüntüsü artık saklı değilse (en çok 6 gün) o ekran yalnız "olmaz" der: çağıran `bastan` cümlesini ve videonun kartını kullanır. */
const cizmeden = (k, alt = "", sec = "Neyin değişeceğini aşağıdan seç.") => ({ kayit: k.id, ekran: `/cizmeden ${k.id}${alt}`, sec, bastan: "Görüntüsü artık saklı olmadığı için yalnız baştan üretilerek düzelir." });
const DUZELDI = /^(?:(?:peki|ee+|simdi|hala|o|bu|ses\w*|muzi\w*|altyazi\w*|goruntu\w*|el\w*|kol\w*|yuz\w*|sahne\w*|video\w*|son|ekran\w*|kuyruk\w*|hata\w*|sorun\w*|buton\w*|dugme\w*) )*(?:duzel(?:di|mis|tildi|ttin)|hallol(?:du|mus)|hallettin) ?m[iu]\b|^(?:(?:peki|ee+|bu|o|son|video\w*|ekran\w*) )*ne zaman (?:duzel(?:ir|ecek|tecen|tirsin|teceksin)|hallol(?:ur|acak))/;
/** Şikâyet edilen şeyin düzeltmesi nerede: { yanit, ekran } ya da null. Kayıtta olmayan düzeltmeye "evet" denmez. defter: hata defterini okuyan işlev, [{ ad, hal }]. */
export async function duzelme(d, metin, gecmis = [], defter = async () => [], simdi = Date.now()) {
  const x = sade(metin);
  if (!DUZELDI.test(x) || x.split(" ").length > 8) return null;
  const l = notlar(gecmis, 24 * SAAT, simdi), nerede = l.find((n) => /\/kusur |\/cizmeden /.test(n)) || "";
  if (/\/kusur ekran/.test(nerede) || (/\b(?:ekran|kuyruk|buton|dugme)/.test(x) && !/\bvideo/.test(x))) {
    const k = (await defter()).find((y) => y.ad === "yanlis");
    return k ? { yanit: `Son söylediğin ekran hatası: ${k.hal}.${/sırada|çalışılıyor/.test(k.hal) ? " Bitince önceki ve yeni hâlini buraya yazarım." : ""}` } : null;
  }
  if (!nerede && !/\b(?:video|ses|muzi|altyazi|el|kol|yuz|sahne)/.test(x)) return null;
  const k = (!SON_VIDEO.test(x) && konusulan(d, [nerede])) || sonBiten(d);
  if (!k) return null;
  const asil = asili(k), ad = `"${k.baslik}"`, duzeltir = (y) => y.yeniden?.asil === asil && !y.yeniden.diller, sira = d.kuyruk.findIndex(duzeltir), yeni = d.gecmis.find((y) => duzeltir(y) && y.id !== k.id && y.durum !== "hata" && (y.ts || 0) > (k.ts || 0));
  if (sira >= 0) return { yanit: d.u && String(d.u.id) === String(d.kuyruk[sira].id) ? `Şu an düzeltiliyor: ${ad}. Bitince haber veririm.` : `Daha değil. ${ad} videosunun düzeltmesi kuyrukta ${sira + 1}. sırada, podu açınca yapılır.` };
  if (yeni) return { yanit: `Düzeltilmiş hâli çıktı: "${yeni.baslik}". İzleyip hâlâ kötüyse yaz.` };
  return { yanit: `${/ne zaman/.test(x) ? `${ad} kendiliğinden düzelmez, düzeltmesi daha başlamadı.` : `Hayır, ${ad} daha düzelmedi: düzeltmesi başlamadı, kendiliğinden de başlamaz.`}`, ...cizmeden(k) };
}

// ───────── Kısa işler ─────────
const SIL = /^(?:(?:hadi|lutfen|sen|su|ya) )*(?:youtube ?\w* )?(?:son|en son|sonuncu|yayindaki|yuklenen|bu|o) video(?:yu|mu|muzu)(?: (?:youtube ?\w*|kanaldan|komple|tamamen|hemen|artik))* (?:sil|kaldir)(?:sana|iver|elim|alim|er ?misin|ir ?misin|ebilir ?misin|abilir ?misin)?$/;
const YENIDEN_YUKLE = /^(?:(?:hadi|lutfen|son|su|bu|o) )*video(?:yu|lari|mu)? (?:tekrar|yeniden|bi daha|bir daha|bidaha)(?: youtube ?\w*)? yukle(?:sene|r ?misin|yelim|yiver)?$/;
const KIS = /^(?:(?:videonun|videodaki|son|o|bu|biraz|lutfen|hadi) )*(?:ses|muzig?k?)(?:i|in|ini|inin|i de)? (?:sesini )?(?:(?:biraz|cok|az|daha) )*(?:kis|azalt|dusur)(?:sana|iver|alim|elim|ar ?misin|ir ?misin|t)?$/;
const EKRANA = /^(?:(?:bi|bir|su|lutfen|botun|bottaki|hadi) )*((?:\w+ ){0,3}?)(?:ekran|sayfa|menu|panel)(?:i|si|su)?(?:n?[ae]|y[ae]|n?d[ae]|n?[iu]n) (?!ne\b|neden|niye|nasil|kac|hangi|nerede)(?:\S+ ){1,14}(?:ekle|koy|goster|yaz|cikar|kaldir|gorunsun|yazsin|olsun)(?:sene|sana|elim|alim|r ?misin|er ?misin|ar ?misin|ir ?misin|iver)?$/;
const SADELESTIR = /^(?:(?:bi|bir|su|lutfen|botun|bottaki|hadi) )*((?:\w+ ){0,3}?)(?:ekran|sayfa|menu|panel)(?:i|si|su|yu)?(?:n?[iu])? (?:(?:biraz|daha|cok) )*(?:sadelestir|kisalt|toparla|guzellestir|duzenle|basitlestir)(?:sene|sana|elim|alim|ir ?misin|iver)?$/;
/** Kodun tek başına çözdüğü söz: { yanit }, { isler }, { sil } ya da { ekran }. Değilse null: söz her zamanki yoldan gider. */
export function isSozu(d, metin, gecmis = [], simdi = Date.now()) {
  const r = sozunIsi(d, metin, gecmis, simdi), acik = !r && yaziyiAc(metin);
  return acik ? sozunIsi(d, acik, gecmis, simdi) : r;
}
function sozunIsi(d, metin, gecmis, simdi) {
  const x = sade(metin), son = notlar(gecmis, ON_DK, simdi);
  if (!x || x.length > 160) return null;
  const vaz = vazgecti(x, son);
  if (vaz) return { yanit: vaz };
  const kesilen = iptal(d, x, son);
  if (kesilen) return kesilen;
  const once = konusulan(d, notlar(gecmis, SAAT, simdi)); // "bu video", "sesi kıs": ancak az önce biten bir video konuşulduysa bellidir, yoksa kuyruktakini de anlatabilir
  // Az önce kuyruğa video eklendiyse "son videoyu sil" onu anlatıyor olabilir: YouTube demediyse söz her zamanki yoldan gider.
  const yeniEklendi = son.slice(0, 2).some((n) => /kuyru|yeni video|yaz[ıi]l[ıi]yor/iu.test(n)) && !/youtube|yayindaki|yuklenen/.test(x);
  if (SIL.test(x) && !yeniEklendi && (!/^(?:\w+ )*(?:bu|o) video/.test(x) || once?.videoId)) return { sil: (/\b(?:bu|o) video/.test(x) && once) || d.gecmis.find(yuklu) || null };
  if (YENIDEN_YUKLE.test(x)) return { isler: [{ is: "yukle_tekrar" }] };
  if (KIS.test(x)) {
    const k = once;
    return k ? { isler: [{ is: "cizmeden_duzelt", id: k.id, deger: "muzik_kisik" }], not: /^.*\bmuzi/.test(x) ? "" : "Sesi müziği kısarak azaltıyorum, anlatanın sesi aynı kalır." } : null;
  }
  // "Hangi ekranda, ne yanlış?" sorusunun yanıtı, yanıtla düğmesi kullanılmadan yazılmış olabilir.
  const sorulan = son[0]?.match(/\/kusur ekran ([^)]+)\)?\s*$/)?.[1]?.trim();
  if (sorulan && !sozdenEkran(sorulan) && sozdenEkran(x) && x.split(" ").length <= 8 && !/\b(?:ac|goster|ekle|yap|uret|baslat|sil|koy)\b/.test(x)) return { ekran: `/kusur ekran ${sorulan}, ${metin.trim()}` };
  const yine = birDaha(d, x, son, simdi);
  if (yine) return yine;
  const yer = x.match(EKRANA) || x.match(SADELESTIR);
  if (yer && !/\b(?:video|sahne|hikaye|film|klip|foto|resim)/.test(x) && (/^(?:ana |botun )?(?:menu|panel)/.test(yer[0]) || sozdenEkran(yer[1]))) return { isler: [{ is: "bota_ozellik", metin: metin.trim() }] };
  return null;
}

// ───────── Bir daha ─────────
// "Tekrar dene" en son olmayan işi, "aynısını yap" konuşulan ya da son biten videoyu anlatır: ikisi de kayıttadır.
const SOZ_BASI = "(?:(?:hadi|tamam|ya+|e+|sen|lutfen|abi|kanka|peki|o zaman|simdi|bide|bi de) )*", SOZ_SONU = "(?: (?:abi|kanka|hadi|lutfen|ya|bakalim|simdi|o zaman))*$";
const BIR_DAHA = "(?:bi|bir) daha|bidaha|birdaha|tekrar(?:dan)?|yeniden|yine|gene|bastan|(?:bi|bir) (?:kere|kez|tane) daha", YAPSANA = "(?:yap|uret|cek|olustur|hazirla)(?:sana|sene|alim|elim|ar ?misin|er ?misin|iver)?", AYNI = "aynisi(?:ni|ndan)|ayni video(?:yu|dan)?|(son|en son) video(?:yu|dan)|(bunu|onu|bu videoyu|o videoyu|bundan)";
const DENE = new RegExp(`^${SOZ_BASI}(?:(?:${BIR_DAHA}) )+dene(?:sene|yelim|r ?misin|yiver)?${SOZ_SONU}`);
const AYNISI = new RegExp(`^${SOZ_BASI}(?:${AYNI})(?: (?:${BIR_DAHA}))*(?: ${YAPSANA})?${SOZ_SONU}`);
const YINE = new RegExp(`(?:^| )(?:${BIR_DAHA})(?: |$)`), YAPSIN = new RegExp(`(?:^| )${YAPSANA}(?: |$)`);
function birDaha(d, x, son, simdi) {
  const is = (ad, id) => ({ isler: [{ is: ad, id: String(id) }] });
  if (DENE.test(x)) {
    const k = d.gecmis[0], olmadi = k && ["hata", "yuklenemedi"].includes(k.durum) && simdi - (k.ts || 0) < 24 * SAAT;
    return olmadi && (!son.length || son[0].includes(k.baslik) || /(?:[üu]retile|y[üu]klene)me/iu.test(son[0])) ? is(k.durum === "hata" ? "yeniden_uret" : "yukle_tekrar", k.id) : null;
  }
  const yine = YINE.test(x), m = (yine || YAPSIN.test(x)) && AYNISI.exec(x);
  if (!m || ((m[1] || m[2]) && !yine)) return null; // "son videoyu yap" kuyruktakini de anlatabilir
  const k = m[1] ? sonBiten(d) : konusulan(d, son) || (!m[2] && !son.length && sonBiten(d)); // "bunu bi daha yap": ancak az önce bir video konuşulduysa bellidir
  return k ? is("yeniden_uret", k.id) : null;
}

const ALTYAZI_YOK = /^(?:(?:peki|son|bu|o|hala|niye|neden|videonun|videoda|videodaki|videosunda) )*altyazi\w* (?:(?:niye|neden|hic|hala) )*(?:yok|cikm(?:adi|amis|iyor?)|gorunm(?:uyor?|edi|emis)|gelm(?:edi|emis|iyor?))(?: (?:niye|neden|ya|ki|bunda|videoda))*$/;
/** "Altyazı yok niye": kapalı mı istenmiş, konuşması mı yok, yoksa kusur mu, kayıttan söylenir. oku: kayıt okuyan işlev. */
export async function altyaziNedeni(d, metin, oku, gecmis = [], simdi = Date.now()) {
  const x = sade(metin);
  if (!ALTYAZI_YOK.test(x)) return null;
  const k = (!SON_VIDEO.test(x) && konusulan(d, notlar(gecmis, SAAT, simdi))) || sonBiten(d), is = k && (await oku(`is_yedek:${k.id}`));
  if (!k) return null;
  const ad = `"${k.baslik}"`;
  if (!is) return { yanit: `${ad} videosunun ayarı artık kayıtlı değil, altyazı niye çıkmamış bilemiyorum.`, ...cizmeden(k, " altyazi") };
  if (is.altyazi === "yok") return { yanit: `${ad} altyazısız ayarıyla üretildi, ondan yok. Sonraki videoların stilini buradan seçersin: /altyazi.`, ...cizmeden(k, " altyazi", "Bu videoya aşağıdan altyazı ekleyebilirsin.") };
  if (Array.isArray(is.seslendirmeler) && !is.seslendirmeler.some((s) => String(s || "").trim())) return { yanit: `${ad} videosunda konuşma yok, altyazı konuşulanı yazdığı için o da yok.` };
  return { yanit: `${ad} videosunda altyazı açıktı, çıkması gerekiyordu. Çıkmadıysa bu bir hata.`, ...cizmeden(k, " altyazi", "Altyazısını aşağıdan yeniden yazdırabilirsin.") };
}

const DAHA_IYI = /^(?:(?:ayni|son|bu|o|su|videoyu|videonun|bi|bir|daha|tekrar|yeniden|bastan|yap(?:sana|sene|alim)?|uret(?:sene|elim)?|cek(?:sene|elim)?|ama|fakat|bu|sefer|kez|biraz|cok|olsun|olani|halini|lutfen) )*(?:daha|bi tik) (?:iyi\w*|guzel\w*|saglam\w*|etkileyici\w*|duzgun\w*)(?: (?:yap(?:sana|sene|alim)?|olsun|uret(?:sene|elim)?|cek(?:sene|elim)?|bir|bi|sekilde|halini|lutfen))*$/;
/** "Daha iyi olsun" tek başına söylendiyse senariste gidecek açık istek, değilse "". */
export const dahaIyi = (metin) => (DAHA_IYI.test(sade(metin)) ? "Olaylar ve kahraman aynı kalsın, anlatımı güçlensin: ilk cümle merak uyandırsın, her sahnede tek ve net bir olay olsun, son sahne şaşırtsın." : "");

const HER_GUN = /\b(?:her ?gun|gunluk|her (?:sabah|aksam|gece|ogle\w*)|sabahlari|aksamlari|geceleri)\b/, RAPORDA = /\b(?:abone\w*|izlenme\w*|bakiye\w*|harca\w*|masraf\w*|ozet\w*|rapor\w*|istatistik\w*|kac video|video sayi\w*)\b/;
const RAPOR_SOZU = /^(?:her|gun|hergun|gunluk|sabah\w*|aksam\w*|gece\w*|ogle\w*|saat|\d{1,2}|0{2}|d[ae]|t[ae]|bana|lutfen|sen|artik|bi|bir|kac|tane|video|sayi\w*|cik\w*|uret\w*|yuklen\w*|abone\w*|izlenme\w*|bakiye\w*|para\w*|kalan|ne|kadar|harca\w*|masraf\w*|ozet\w*|rapor\w*|istatistik\w*|kanal\w*|toplam|ve|ile|oldugu\w*|geldi\w*|artti\w*|mi|yaz(?:sana|arsin|ar|iver)?|at(?:sana|arsin|ar|iver)?|gonder(?:sene|irsin|ir|iver)?|bildir(?:sene|irsin|ir)?|soyle(?:sene|rsin|r)?|ver(?:sene|irsin|ir)?|yolla(?:sana|rsin|r)?|haber|misin|istiyorum|gelsin)$/;
const RAPOR_SAATLERI = [9, 12, 18, 21];
/** "Bana her gün abone sayısını yaz": günlük raporda zaten var. Kapalıysa ya da başka saat istediyse ayarı kurar. saatOku: raporun şimdiki saatini okuyan işlev, kapalıysa null verir. */
export async function raporIstegi(metin, saatOku) {
  const x = sade(metin);
  if (x.length > 90 || !(HER_GUN.test(x) || /\braporu\b.*(?:\d|sabah|ogle|aksam|gece)/.test(x)) || !RAPORDA.test(x) || !/\b(?:yaz|at|gonder|bildir|soyle|ver|yolla|istiyorum|gelsin)/.test(x) || !x.split(" ").every((s) => RAPOR_SOZU.test(s))) return null;
  const saat = await saatOku(), sayi = Number(x.match(/\b(\d{1,2})\b/)?.[1]), vakit = /aksam/.test(x) ? 18 : /gece/.test(x) ? 21 : /ogle/.test(x) ? 12 : /sabah/.test(x) ? 9 : 0;
  const istenen = sayi >= 1 && sayi <= 23 ? (sayi < 12 && vakit >= 12 && !(vakit === 12 && sayi > 9) ? sayi + 12 : sayi) : vakit, yakin = istenen ? RAPOR_SAATLERI.reduce((a, b) => (Math.abs(b - istenen) < Math.abs(a - istenen) ? b : a)) : 0;
  const icinde = "İçinde o gün çıkan video, harcama, bakiye, abone ve izlenme var.", ss = (n) => `${String(n).padStart(2, "0")}:00`;
  if (saat !== null && saat !== undefined && (!yakin || yakin === saat)) return { yanit: `Bunu zaten her gün ${ss(saat)} raporunda yazıyorum. ${icinde} Saatini değiştirmek istersen: /rapor_ayar` };
  return { isler: [{ is: "ayar", id: "gunluk_rapor", deger: String(yakin || 9) }], not: `Rapor her gün ${ss(yakin || 9)} saatinde gelecek.${istenen && istenen !== yakin ? ` Raporun saatleri ${RAPOR_SAATLERI.map(ss).join(", ")}, sana en yakını bu.` : ""} ${icinde}${(yakin || 9) === 9 ? " Sabah raporu o saate kadar olanı yazar, günün tamamı için 21:00 daha uygun." : ""}` };
}
