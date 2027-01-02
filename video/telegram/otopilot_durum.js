/**
 * Otopilotun ve denemelerin o anki hâli, tek satır. Pod beklenen saatte açılmadıysa nedeni buradan okunur: /saglik'in yetkili yanıtı verir,
 * yarım saatte bir koşan tools/onarim/uyandir.mjs günlüğe yazar. O günlük herkese açıktır: konu, başlık, tutar ve pod kimliği yazılmaz.
 */
import { gun, ist, uretimOku, uretiyorMu, yuzde } from "./panel.js";
import { otopilotAyari, podunIsleri } from "./otopilot.js";
import { KART_ADI } from "./runpod.js";

const KAYIT = "pod_son"; // son açma isteği: { ts, ok, neden }
const YAZIM = "yazim_son"; // otopilotun son senaryosu: { ts, sonuc, neden }
const NEDENLER = [
  [/boş \S+ yok/, `boş ${KART_ADI} yok`], [/yanıt vermedi|açılmış olabilir/, "RunPod'un yanıtı belirsiz"], [/zaten açık/, "pod zaten açık"], [/podu kuyruktaki videoları üretmiyor/, "başka pod açık"],
  [/Bakiyen/, "bakiye yetmiyor"], [/YouTube/, "YouTube oturumu kapalı"], [/kuruş|kota/i, "kota"],
];
const nedenAdi = (not) => NEDENLER.find(([d]) => d.test(not))?.[1] || "başka neden";

export const podSonucu = async (env, { ok, not } = {}) => // kaydedilemezse pod açma yine de sürer
  env.CHAT_MEMORY.put(KAYIT, JSON.stringify({ ts: Date.now(), ok, neden: ok && !/zaten açık/.test(not) ? "açıldı" : nedenAdi(String(not)) })).catch(() => {});

/** Yazarın son işi: "başladı" kaldıysa iş yarıda kesilmiştir. iz: hangi model neden düştü; tırnak içi (senaryodan parça olabilir) ve uzun kimlikler atılır. */
export const yazimSonucu = (env, sonuc, iz = []) =>
  env.CHAT_MEMORY.put(YAZIM, JSON.stringify({ ts: Date.now(), sonuc, neden: sonuc === "yazıldı" ? "" : iz.slice(-4).join(", ").replace(/["'“«`].*?["'”»`]/g, "…").replace(/[\w-]{20,}/g, "…").slice(0, 240) })).catch(() => {});

const saat = (ts) => ist(ts).toISOString().slice(11, 16);
const an = (ts) => (gun(ts) === gun() ? saat(ts) : `${gun(ts)} ${saat(ts)}`);

export async function otopilotDurumu(o) {
  const { env, a } = o, oku = (k) => a.kvGet(env, k, null, "json");
  const [ayar, d, x, kuyruk, mod, kalan, hazir, ara, yazar, bekleyen, pod, yazim, uretim, kartHaberi] = await Promise.all([
    otopilotAyari(o), oku("otopilot_gun"), oku("otopilot_deneme"), a.kuyrukOku(env), a.kvGet(env, "otofabrika_mode"), a.kvGet(env, "otofabrika_kalan", "0"),
    a.kvGet(env, "otofabrika_hazir"), a.kvGet(env, "otofabrika_ara"), a.yazarDurumu(env, "fabrika"), oku("pod_bekliyor"), oku(KAYIT), oku(YAZIM), uretimOku(o), a.kvGet(env, "kart_haberi"),
  ]);
  const seans = d?.gun === gun() && d.seans ? d : null;
  const ayrik = kuyruk.length - (await podunIsleri(env, kuyruk)).length; // denemenin dokunmadığı işler; deneme bitince sıfırlanmalı
  return [
    !ayar.acik ? (x?.kapali ? "kapalı, denemeler durdurulmuş" : "kapalı") : ayar.deneme ? `deneme, bugün ${x.gun === gun() ? x.acilis || 0 : 0}/${ayar.kota} pod` : "Mert'in ayarıyla açık",
    seans && `seans ${seans.seans}: ${seans.deneme || 0}. deneme${seans.son ? ` ${saat(seans.son)}` : ""}${seans.hak > 1 ? `, ${seans.hak} video hakkı` : ""}${seans.acilamadi ? ", pod açılamadı" : ""}${seans.engel ? ", YouTube kapalı" : ""}${seans.bitti ? ", bitti" : ""}`,
    `kuyruk ${kuyruk.length} iş (${kuyruk.filter((k) => k.deneme).length} deneme${ayrik ? `, ${ayrik} ayrılmış` : ""}), seri ${mod === "on" ? Number(kalan) || 0 : 0}`,
    yazar.suruyor ? "senaryo yazılıyor" : hazir ? "senaryo hazır" : ara ? "senaryo yazılamadı" : "hazır senaryo yok",
    uretiyorMu(uretim) && `üretim %${yuzde(uretim.asama)} (${an(uretim.ts)})`,
    bekleyen && `boş ${KART_ADI} bekleniyor`,
    yazim && `son yazım ${an(yazim.ts)}: ${yazim.sonuc}${yazim.neden ? ` (${yazim.neden})` : ""}`,
    pod && `son açma isteği ${an(pod.ts)}: ${pod.neden}`,
    kartHaberi === KART_ADI && `kart ${KART_ADI}, haberi verildi`,
  ].filter(Boolean).join(" • ");
}
