/**
 * Boş H100 bekleyişi. Pod yalnız H100 ile açılır (Mert, 30 Aralık 2026: "H100 kalıcı olucak a40 falan yok"); diskin merkezinde o an boş kart
 * yoksa başlatılan iş kuyrukta durur, zamanlayıcı 15 dakikada bir dener ve kart boşalınca podu açıp Mert'e yazar. Bekleyişi yalnız Mert'in
 * başlattığı üretim kurar: otopilot kursaydı kapatılınca, molada ya da günlük hakkı dolunca da pod açılırdı. İş kalmadıysa, pod başka yoldan açıldıysa, Mert vazgeçtiyse ya da 24 saat dolduysa biter.
 * Kayıt: pod_bekliyor { ts, ikinci, haber, belirsiz }.
 */
import { ANA, ciz, dugme, e, once } from "./panel.js";

const KAYIT = "pod_bekliyor";
const EN_COK_MS = 24 * 3600000;
const KUYRUK = dugme("📋 Kuyruk", "+/kuyruk");
export const BIRAK = dugme("✖️ Beklemeyi Bırak", "/uret_baslat birak");
export const BEKLEME_SOZU = "⏳ Şu an boş H100 yok. İşin kuyrukta duruyor: 15 dakikada bir deniyorum, kart boşalınca kendim başlatıp sana yazarım.";

export const bekleyis = (env, kvGet) => kvGet(env, KAYIT, null, "json");
export const beklemeyiBirak = (env) => env.CHAT_MEMORY.delete(KAYIT);
/** Sürmekte olan bekleyişin saati korunur: 24 saat ilk denemeden sayılır. */
export async function beklemeyeAl(env, kvGet, ikinci) {
  if (!(await bekleyis(env, kvGet))) await env.CHAT_MEMORY.put(KAYIT, JSON.stringify({ ts: Date.now(), ikinci }));
}

/** Zamanlayıcının her turunda. isVar: üretilecek iş duruyor mu. ac(ikinci): uretimPoduAc; o an başka bir düğme açıyorsa boş döner. */
export async function podBekle(o, { acik, isVar }, ac) {
  const { env } = o, x = await bekleyis(env, o.a.kvGet);
  if (!x) return;
  const acildi = (not) => ciz(o, ["🟢 <b>H100 BOŞALDI, ÜRETİM BAŞLIYOR</b>", e(not)], [[KUYRUK], [ANA]]);
  if (acik || !isVar) {
    await beklemeyiBirak(env);
    return acik && x.belirsiz ? acildi("Pod açıldı, kuyruktaki işler üretiliyor.") : undefined;
  }
  if (Date.now() - x.ts > EN_COK_MS) {
    await beklemeyiBirak(env);
    return ciz(o, ["⌛ <b>24 SAATTİR BOŞ H100 YOK</b>", "Beklemeyi bıraktım, işlerin kuyrukta duruyor. İstediğinde yeniden başlat:"], [[dugme("▶️ Yeniden Dene", "/uret_baslat", "success"), KUYRUK], [ANA]]);
  }
  const pod = await ac(Boolean(x.ikinci));
  if (!pod) return;
  if (pod.bekliyor) {
    if (x.haber) return; // aynı haber yinelenmez
    await env.CHAT_MEMORY.put(KAYIT, JSON.stringify({ ...x, haber: true }));
    return ciz(o, ["⏳ <b>BOŞ H100 BEKLENİYOR</b>", `Üretim ${once(x.ts)} istendi, işin sırada duruyor. 15 dakikada bir deniyorum, kart boşalınca podu açıp sana yazarım.`], [[BIRAK, KUYRUK], [ANA]]);
  }
  // RunPod yanıt vermedi, pod açılmış olabilir: sonraki tur listeden anlar. Açılmadıysa yeniden denenir.
  if (pod.belirsiz) return env.CHAT_MEMORY.put(KAYIT, JSON.stringify({ ...x, belirsiz: true }));
  await beklemeyiBirak(env);
  if (pod.zaten) return;
  if (pod.ok) return acildi(pod.not);
  await ciz(o, ["⚠️ <b>ÜRETİM BAŞLAYAMADI</b>", e(pod.not)], [[dugme("▶️ Yeniden Dene", "/uret_baslat", "success"), KUYRUK], [ANA]]);
}
