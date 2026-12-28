/**
 * Kaldığı yer. Bot bir işin ortasında kapanırsa (yeni sürüm, Cloudflare'in süre sınırı) işin adı kayıtta kalır; 15 dakikalık kontrol bunu
 * görür ve Mert'e "Devam Et" düğmesiyle yazar. Kendisi yeniden başlatmaz: iş bitmiş olabilir, pod açan düğmeye de yalnız Mert basar.
 * Senaryo yazımı burada tutulmaz: yazarın alarmı kesilen yazımı kendisi baştan alır.
 */
import { DEFTER } from "./kaset.js";
import { ANA, asamaYazisi, ciz, dugme, e, kisa, tarih, uretimOku, uretiyorMu, yuzde } from "./panel.js";

const KAYIT = "yarim_isler";
const OLU_MS = 3 * 60000; // Worker yanıttan sonra en çok 30 saniye yaşar
const UNUT_MS = 86400000;
const ISLER = {
  yayinla: "Videoyu yayınlama", yorum_gonder: "Yorum yanıtını gönderme", ceviri: "Videoya çeviri ekleme", yukle_tekrar: "Videoyu yeniden yükleme", trend: "Gündem fikri bulma",
  film_kur: "Uzun videoyu kurma", takvim: "Videoları takvime dizme", uret_baslat: "Üretimi başlatma", ac: "Podu açma", olustur_pod: "Yeni pod açma", otofabrika: "Oto-Fabrika'yı başlatma",
};
const oku = (o, ad) => o.a.kvGet(o.env, ad, [], "json");
const adi = (komut) => ISLER[komut.match(/^\/(\w+)/)?.[1]] || "Senaryo yazma";

/** İşi yaparken adını kayıtta tutar. Hata veren iş yarım sayılmaz: hatası Mert'e zaten yazılır. */
export async function izle(env, komut, calis) {
  const is = { komut: komut.replace(/^\+/, "").slice(0, 64), ts: Date.now() };
  const kv = env.CHAT_MEMORY;
  const degis = async (f) => kv?.put(KAYIT, JSON.stringify(f((await kv.get(KAYIT, { type: "json" })) || [])));
  const yazildi = degis((l) => [...l.filter((x) => x.komut !== is.komut), is].slice(-10)).catch(() => {});
  try {
    return await calis();
  } finally {
    await yazildi;
    await degis((l) => l.filter((x) => x.komut !== is.komut)).catch(() => {});
  }
}

const kalanlar = async (o) => (await oku(o, KAYIT)).filter((x) => x.ts < Date.now() - OLU_MS && x.ts > Date.now() - UNUT_MS);
const tuslar = (isler) => isler.map((x) => [dugme(`▶️ Devam Et: ${adi(x.komut)}`, x.komut)]);

/** 15 dakikalık kontrol: yarım kalan her iş bir kez haber verilir. */
export async function yarimZamanlayici(o) {
  const yeni = (await kalanlar(o)).filter((x) => !x.haber);
  if (!yeni.length) return;
  // Önce kayıt: yazılamazsa aynı haber her 15 dakikada bir gelirdi.
  await o.env.CHAT_MEMORY.put(KAYIT, JSON.stringify((await oku(o, KAYIT)).filter((x) => x.ts > Date.now() - UNUT_MS).map((x) => (yeni.some((y) => y.komut === x.komut) ? { ...x, haber: true } : x))));
  await ciz(o, ["⏸ <b>YARIM KALAN İŞ VAR</b>", "Bunu yaparken bot yeniden başladı, bittiğini göremedim:", ...yeni.map((x) => `• ${adi(x.komut)} • ${tarih(x.ts)}`)], [...tuslar(yeni), [dugme("📍 Nerede Kaldık", "+/nerede"), dugme("⚡ Panel", "+/panel")]]);
}

/** /nerede: bot kapanıp açılsa da kayıttan okunan son durum. */
export async function yarimKomutu(cmd, _parts, o) {
  if (cmd !== "/nerede") return false;
  const [uretim, kuyruk, yazilacak, yarim, plan, defter] = await Promise.all([uretimOku(o), o.a.kuyrukOku(o.env), oku(o, "asistan_bekleyen"), kalanlar(o), oku(o, "yayin_plani"), oku(o, DEFTER)]);
  const siradaki = plan.filter((p) => p.ts > Date.now()).sort((a, b) => a.ts - b.ts)[0];
  const onarim = defter.filter((k) => ["yeni", "deneniyor"].includes(k.durum)).length;
  const bas = kuyruk[0];
  await ciz(
    o,
    [
      "📍 <b>NEREDE KALDIK</b>",
      "",
      uretiyorMu(uretim) ? `⚙️ Üretiliyor: <b>${e(kisa(uretim.baslik, 80))}</b> • %${yuzde(uretim.asama)}\n<i>${e(asamaYazisi(uretim))}</i>` : "⚙️ Şu an üretilen video yok.",
      bas ? `📋 Kuyrukta <b>${kuyruk.length} iş</b> var, sıradaki: ${e(kisa(bas.baslik || bas.konu, 80))}` : "📋 Kuyruk boş.",
      yazilacak.length ? `✍️ Yazılmayı bekleyen senaryo: <b>${yazilacak.length}</b>, sırayla kendim yazıyorum.` : null,
      siradaki ? `🗓 Sıradaki yayın: <b>${tarih(siradaki.ts)}</b>` : null,
      onarim ? `🔧 Defterimde <b>${onarim} iş</b> var, sırayla bakıyorum.` : null,
      ...(yarim.length ? ["", "⏸ <b>Yarım kalan</b>", ...yarim.map((x) => `• ${adi(x.komut)} • ${tarih(x.ts)}`)] : ["", "✅ Yarım kalan iş yok."]),
    ],
    [...tuslar(yarim), [dugme("📋 Kuyruk", "/kuyruk"), ANA]]
  );
  return true;
}
