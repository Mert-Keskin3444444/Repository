/**
 * Botun üretim sürerken kendi kapattığı kusur: poddaki denetçinin dört denemede geçiremediği sahnenin olayını tek görünen işe indirir.
 *
 * Pod (video/otonom_sadelestir.py) yalnız o sahnenin olay cümlelerini, sözünü ve geçmeyen soruyu yollar; yalnız yeni olay döner. Kahraman, yer,
 * eşya ve kamera cümlesi podda aynen kalır. Kare o tarifle bir daha denenir ve ancak eskisinden iyi çıkarsa videoya girer. Yazılamazsa boş
 * döner, video eski karesiyle sürer. Kapananlar üretim notuyla gelir, incelemeye ve derse inceleme.js yazar.
 */
const EN_AZ = 5, EN_COK = 45; // kelime
const SURE_MS = 17000; // pod 20 sn bekler

// Denetçinin sorusu (video/otonom_denetci.py) geçmediyse yeni olayda aranan. Denetçinin öteki adları poddan hiç gelmez.
const EL = "The hands or legs came out deformed. Choose a version of the action where the hands are simple: resting flat on something, hanging at the sides, or both hands around one large object. Whole legs stand or walk plainly.";
export const NEDEN = {
  eylem: "The picture did not show the action as written. The sentence packs several moves together, or names a move that a photograph cannot show.",
  nesne: "The object of the scene could not be seen in the picture. Name it with its plain everyday name, say that it is large and in front, and where exactly it is.",
  cift: "The object appeared twice. Name it only once.",
  ikiz: "The same animal or person was drawn twice, because the event talks about it in more than one place. Leave out what its ears, tail or legs do, its shadow and its reflection.",
  kisi: "Extra people appeared. Name only the people that are already in the event, and use the word \"alone\" when there is one person.",
  sizma: "Something worn by the main character looked as if the other one were wearing it, because the two are pressed together. Show each of them clearly, with as little touching as the narration allows, and never mention that worn thing.",
  el: EL, kol: EL, ayak: EL, bacak: EL, uzuv: EL,
};

const kelimeler = (x) => x.toLowerCase().match(/[\p{L}'’-]+/gu) || [];
// Kırık eşya ve uyuyan kişi yeni olayda da öyle yazmalı, yoksa sağlam ve uyanık çizilir. Islaklığı, açık kapağı ve önceki sahnede kırılanı pod kendisi ekler
// (otonom_islak, otonom_acik, otonom_kirik). Yerin çatlağı ya da duran sandık ("lies") hâl sayılmaz: gerçek iki tarif bu yüzden boşuna geri dönmüştü.
const HAL = [/\b(?:broken|shatter\w*|shards?|jagged|smashed|torn)\b/i, /\b(?:asleep|sleep\w*)\b/i];
// Çekim sözleri. Hikâyenin kendi eşyası olabilir ("old photograph", "camera"): eski olayda ya da eşyanın adında geçen sayılmaz.
const CEKIM = /\b(?:cameras?|close-?ups?|shots?|lens(?:es)?|(?:in|into|out of|fills?|filling|of) (?:the )?frame|zoom\w*|narrat\w*|captions?|text|photo\w*|pictures?)\b/gi;
// Sadeleşmesi gereken sözler: eskisinde geçse de alınmaz.
const YASAK = /\b(?:without|not|never|no longer|then|suddenly|begins?|starts?|about to|tries|seems?|before|after)\b|n['’]t\b/i;
const ZAMIR = { he: "he", his: "he", him: "he", she: "she", her: "she", hers: "she", they: "they", their: "they", it: "it", its: "it" };
const ozneler = (x) => new Set(kelimeler(x).map((k) => ZAMIR[k]).filter(Boolean));

/** Yeni olayın alınmama nedeni; alınabiliyorsa "". Kişi, giysi, yer ve eşya tarifinin aynı kaldığına ayrıca pod bakar. */
export function olayKusuru(yeni, { olay, kisiler = [], nesne = "", kusur = "", soru = "" }) {
  const n = kelimeler(yeni).length, cumle = yeni.split(/[.!?]+(?:\s|$)/).filter((x) => x.trim());
  if (n < EN_AZ || n > EN_COK || cumle.length > 2 || !/[.!]$/.test(yeni)) return "boy";
  if (/[^\x20-\x7e’–é]/.test(yeni) || /[|:"\d]/.test(yeni)) return "harf";
  const bilinen = `${olay} ${nesne}`.toLowerCase();
  if (YASAK.test(yeni) || (yeni.match(CEKIM) || []).some((x) => !bilinen.includes(x.toLowerCase()))) return "söz";
  if (cumle.some((x) => (x.match(/\b(?:and|while|as)\b/gi) || []).length > 2)) return "çok iş";
  const once = ozneler(olay), sonra = ozneler(yeni);
  if ([...sonra].some((x) => x !== "it" && !once.has(x)) || (["he", "she", "they"].some((x) => once.has(x)) && ![...sonra].some((x) => x !== "it"))) return "kişi";
  // İkinci kişi olayda adıyla geçiyorsa yenisinde de geçer: "the granddaughter, a girl of nine" -> granddaughter
  const adlar = kisiler.map((x) => kelimeler(String(x).split(",")[0]).at(-1)).filter(Boolean);
  if (adlar.some((x) => kelimeler(olay).includes(x) !== kelimeler(yeni).includes(x))) return "kişi";
  // Eşyanın adı kaybolursa denetçi onu bir daha sormaz, kusur kapanmış sanılırdı: "the glass bottle, a short..." -> bottle
  const esya = kelimeler(nesne.split(/[,.]/)[0]).at(-1);
  if (esya && (kusur === "nesne" || kusur === "cift" || kelimeler(olay).includes(esya)) && !kelimeler(yeni).includes(esya)) return "eşya";
  // Ötekine geçen giysi yeni olayda anılırsa denetçi onu bir daha sormaz: "Can you see the teal scarf on the grandson?" -> scarf
  if (kusur === "sizma" && kelimeler(yeni).includes(kelimeler(soru.match(/\bsee the (.+?) (?:on the|in this) /)?.[1] || "").at(-1))) return "giysi";
  // İki kez çizilen hayvan yeni olayda en çok bir kez anılır: "the dog lies across his shoulders ..., the dog's ears perk up" yine iki köpek çizdirirdi
  const ikiz = ikizAdi(kusur, soru);
  if (ikiz && gecisi(yeni, ikiz) > 1) return "ikiz";
  if (HAL.some((x) => x.test(olay) && !x.test(yeni))) return "hâl";
  return kelimeler(yeni).join(" ") === kelimeler(olay).join(" ") ? "aynı" : "";
}

// İki kez çizilen hayvanın sorudaki adı: "Can you see more than one dog in this image?" -> dog. Kişi sorusunda ad yoktur.
const ikizAdi = (kusur, soru) => (kusur === "ikiz" && kelimeler(soru.match(/\bmore than one (.+?) in this /)?.[1] || "").at(-1)?.replace(/s$/, "")) || "";
const gecisi = (x, ad) => kelimeler(x).filter((k) => k.replace(/(?:['’]s|s['’]?)$/, "") === ad).length;

export function kapatmaIstegi({ kusur, soru, olay, soz, kahraman, kisiler, nesne, yer }) {
  const ikiz = ikizAdi(kusur, soru), ikizinYeri = ikiz && olay.split(/(?<=[.!?])\s+/).find((x) => gecisi(x, ikiz));
  // olayKusuru'nun aradığı adlar: söylenmeyince küçük model üç kişiden birini ya da eşyayı unutuyordu
  const anilan = [...new Set([...kisiler.map((x) => x.split(",")[0]), nesne.split(/[,.]/)[0]].map((x) => kelimeler(x).at(-1)).filter((x) => x && kelimeler(olay).includes(x)))];
  return [
    "One shot of a short live-action style film was drawn four times and the checker rejected it every time.",
    `Main character: ${kahraman}`,
    ...kisiler.map((x) => `Also in the shot: ${x}`),
    nesne ? `Key object: ${nesne}` : null,
    yer ? `Place: ${yer}` : null,
    soz ? `Turkish narration heard during this shot: "${soz}"` : null,
    `The event as written now: "${olay}"`,
    `Why it failed: ${NEDEN[kusur]}${soru ? ` The checker's question was: "${soru}"` : ""}`,
    "",
    "Rewrite the event so that a single photograph can show it clearly:",
    "- ONE simple whole-body action, caught in the middle of doing it, in the present tense. Pick the one move that carries the narration and drop the rest.",
    `- The same story moment: the same people, called by the same words as now, the same object${nesne ? ` ("${nesne.split(/[,.]/)[0].trim()}", by exactly this name)` : ""}, the same place, the same result. Whatever is already broken, open, wet, lit or lying stays so and is said so.`,
    "- Say where the character is and what the character touches or looks at, with plain concrete words.",
    anilan.length ? `- Each of these words must be in it: ${anilan.join(", ")}.` : null,
    ikizinYeri ? `- Write the word "${ikiz}" exactly once. The ${ikiz} stays where it is now: "${ikizinYeri}"` : null,
    "- Leave out smoke, dust, light, weather, sounds, feelings, body tension, comparisons, camera words, clothes and everything that is absent.",
    `- One sentence, two at most, 10 to 30 words in total, starting with the same word as now ("${olay.split(/\s/)[0]}").`,
    'JSON: {"olay": "..."}',
  ].filter((x) => x !== null).join("\n");
}

/** Podun isteği: { kusur, soru, olay, soz, kahraman, kisiler, nesne, yer }. Dönen { olay } ya da { hata }. */
export async function kapatIstegi(o, v) {
  const yazi = (x, n = 700) => String(x ?? "").replace(/\s+/g, " ").trim().slice(0, n);
  const is = { kusur: String(v?.kusur || ""), soru: yazi(v?.soru, 300), olay: yazi(v?.olay, 1200), soz: yazi(v?.soz, 300), kahraman: yazi(v?.kahraman, 1100), kisiler: (Array.isArray(v?.kisiler) ? v.kisiler : []).slice(0, 2).map((x) => yazi(x, 300)).filter(Boolean), nesne: yazi(v?.nesne, 300), yer: yazi(v?.yer) };
  if (!Object.hasOwn(NEDEN, is.kusur) || is.olay.length < 10) return { ok: false, hata: "sahne eksik" };
  const iz = [];
  const olay = await o.a.groqJson(o.env, "You are the director of a short film. You rewrite one event so an image model can draw it. Answer with valid JSON only.", kapatmaIstegi(is), {
    maxTokens: 1500, temperature: 0.3, butce: SURE_MS, iz, // düşünme de bu sınırdan yer: 700 ile üç yanıttan biri boş kaldı
    modeller: ["openai/gpt-oss-120b", "qwen/qwen3.8-27b", "openai/gpt-oss-20b"],
    gecerli: (p) => {
      const x = yazi(p?.olay, 400).replace(/[‘’]/g, "'").replace(/[—–]/g, ", ");
      const kusur = x ? olayKusuru(x, is) : "boş";
      if (kusur) iz.push(kusur);
      return kusur ? null : x;
    },
  });
  return olay ? { ok: true, olay } : { ok: false, hata: `yazılamadı: ${iz.join(", ").slice(0, 200)}` };
}
