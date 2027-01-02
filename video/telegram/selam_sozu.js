/**
 * Selam, teşekkür, veda ve "ne durumdayız". En sık yazılan sözlerdi ama yapay zekâya gidiyordu: her biri günlük haktan yiyor, hak bitince
 * selama bile yanıt gelmiyordu. Selamın yanına kayıttaki gerçek durum yazılır (gun_sorusu.js), uydurma bir şey eklenmez.
 */
import { sade, soz, yalniz } from "./soru_kalibi.js";

const SELAM = "selam(?:lar)?|slm|merhaba(?:lar)?|mrb|mrhb|hey|heyy|alo|sa|as|selam[iu]n ?aleyk[iu]m|aleyk[iu]m ?selam|gunaydin|iyi (?:gunler|aksamlar|sabahlar)|hayirli (?:sabahlar|aksamlar|gunler)|tunaydin|(?:hos|hosh) geldin|orda ?m[iu]s[iu]n|burda ?m[iu]s[iu]n|orada ?m[iu]s[iu]n|burada ?m[iu]s[iu]n";
const HAL = "naber|nbr|ne ?haber|nasilsin(?:iz)?|nasil gidiyo?r?|iyi ?m[iu]s[iu]n|ne var ne yok|n[ae]piyo(?:n|sun|rsun)|ne yapiyo(?:n|sun|rsun)|ne yapiyon|napan|keyifler nasil|keyfin nasil";
const TESEKKUR = "(?:cok )?(?:tesekkurler|tesekkur ederim|tesekkur ettim|tesekkur|tsk|tskler|tesekkurederim|sag ?ol(?:asin|un)?|saol(?:asin)?|eyvallah|eyv)|el(?:in|ler)e? saglik|ellerine saglik|eline koluna saglik|allah razi olsun";
const OVGU = "aferin|bravo|helal(?: olsun)?|harikasin|supersin|super(?: olmus)?|harika|mukemmel(?:sin)?|adamsin|kralsin|iyisin|guzel is|iyi is|cok iyi(?:sin)?|muhtesem(?:sin)?|efsane(?:sin)?|begendim|cok begendim|cok guzel(?: olmus)?";
const VEDA = "iyi geceler|gorusuruz|gorusmek uzere|hosca ?kal|bay ?bay|bye|bb|ben (?:kactim|yatiyorum|cikiyorum|gidiyorum|uyuyorum)|yatiyorum(?: ben)?|uyuyorum|bugunluk bu kadar(?: yeter)?|kolay gelsin|allaha emanet(?: ol)?|hadi bana eyvallah";
const EK = "her ?sey yolunda ?m[iu]|cok|hadi|tamam(?:dir)?|ok|oldu|sen|dostum|kardesim|kocum|reis|patron|usta|bot|botum|canim|bugun|herkese|yine|be|ok(?:ey)?|ve|benden|simdilik|bu aksam|bu gece";
const GENEL = "(?:biz )?ne durumda(?:yiz)?|ne alemde(?:yiz)?|durum(?:lar)? (?:ne|nedir|nasil)|son durum(?: ne| nedir)?|genel durum(?: ne| nedir)?|vaziyet(?: ne| nedir| nasil)?|isler (?:nasil|ne durumda|ne alemde)(?: gidiyo?r?)?|durumu (?:soyle|anlat|ozetle|yaz)|(?:bana )?(?:bi |bir )?ozet gec|bi durum ver";

const TURLER = [["veda", VEDA], ["hal", HAL], ["tesekkur", TESEKKUR], ["ovgu", OVGU], ["selam", SELAM]];
const ISI = /s[ea]l[ae]m|slm|m[e]?rh?a?b|gunay|tunay|iyi |iyis|hayirli|hos|aley|hey|alo|^sa$|^as$|sa |as |or?a?da ?m|bur|nab|nbr|haber|nasil|ne var|napi|yapi|napan|keyif|tes|tsk|sag|sao|eyv|allah|afer|bravo|helal|hari|super|mukem|adams|krals|guzel|muht|efsa|begen|gorus|bay|bye|bb|kactim|yatiyo|cikiyo|gidiyo|uyuyo|bu kadar|gelsin|emanet/;
/** "selam", "hal", "tesekkur", "ovgu", "veda", "genel" ya da "". Yanında başka söz varsa selam değildir: "selam bakiye kaç" bakiye sorusudur. */
export function selamSozu(metin) {
  const x = sade(metin);
  if (!x || x.length > 60) return "";
  if (/durum|alem|vaziyet|isler|ozet/.test(x) && soz(GENEL).test(x) && yalniz(GENEL, SELAM, HAL, EK, "su anda?|simdi|su ?an").test(x)) return "genel";
  if (!ISI.test(x) || !yalniz(EK, ...TURLER.map(([, k]) => k)).test(x)) return "";
  return TURLER.find(([, k]) => soz(k).test(x))?.[0] || "";
}

const SAG = ["Rica ederim.", "Ne demek, buradayım.", "Rica ederim, bir şey lazım olursa yaz."], OVUNC = ["Sağ ol, sevindim.", "Sağ ol, böyle devam.", "Sevindim, sağ ol."];
/** Selamın karşılığı: Mert nasıl selam verdiyse öyle. */
function karsilik(x, tur) {
  if (/aleyk[iu]m|(?:^| )sa(?= |$)/.test(x)) return "Aleyküm selam!";
  const es = [["gunaydin|iyi sabahlar|hayirli sabahlar", "Günaydın!"], ["iyi aksamlar|hayirli aksamlar", "İyi akşamlar!"], ["iyi gunler|hayirli gunler|tunaydin", "İyi günler!"], ["(?:orda|burda|orada|burada) ?m[iu]s[iu]n|alo", "Buradayım."], ["iyi geceler", "İyi geceler!"], ["kolay gelsin", "Sağ ol!"], ["hos geldin", "Hoş buldum!"]].find(([k]) => soz(k).test(x));
  return es ? es[1] : tur === "veda" ? "Görüşürüz!" : soz(SELAM).test(x) ? "Selam!" : "";
}
const tam = (x) => (TAM ||= new RegExp(`^${BASTAKI}(?: (?:${HITAP}|${BASTAKI}))*$`, "u")).test(x);
let TAM;
/** Yanıtın cümleleri. d: { durum: kayıttan genel durum cümleleri, suren: şu an üretilenin cümlesi, deneme: sıradaki deneme }. */
export function selamYaniti(tur, metin, d, simdi = Date.now()) {
  const x = sade(metin), sec = (l) => l[Math.floor(simdi / 60000) % l.length];
  if (tur === "genel") return d.durum;
  if (tur === "tesekkur") return [sec(SAG)];
  if (tur === "ovgu") return [sec(OVUNC)];
  if (tur === "veda") return [karsilik(x, tur), d.suren ? `${d.suren} Bitince haber veririm.` : d.deneme];
  return [karsilik(x, tur), tur === "hal" && !/yapiyo|napi|napan/.test(x) && "İyiyim, sağ ol.", ...d.durum.slice(0, 3)];
}

// "As kadını elinde tutar": "as" söz başında selam sayılmaz.
const BASTAKI = `(?:${SELAM.replace("|as|", "|")}|iyi geceler|${HAL}|${TESEKKUR})`, HITAP = "kanka|kanki|knk|abi|abicim|hocam|kral|dostum|kardesim|kocum|reis|patron|usta|bot|botum|canim|ya|la|lan";
/** "Günaydın kanka yüklendi mi" → ["Günaydın!", "yüklendi mi"]: selamın ardındaki söz tek başınaymış gibi okunur. Ardında söz yoksa ["", metin]. */
export function selamsiz(metin) {
  const l = String(metin).trim().split(/\s+/);
  if (l.length < 2 || l.length > 20 || !ISI.test(sade(l.slice(0, 2).join(" "))) || selamSozu(metin)) return ["", metin];
  for (let n = Math.min(5, l.length - 1); n; n--) {
    const bas = sade(l.slice(0, n).join(" "));
    if (tam(bas)) return /^(?:ve|ile|icin|olsun|isler|uretim(?:ler)?|(?:ver|ed|et|di[yl]|gonder|soyle|dile)[a-z]*)$/.test(sade(l[n])) ? ["", metin] : [karsilik(bas, soz(SELAM).test(bas) ? "selam" : ""), l.slice(n).join(" ")];
  }
  return ["", metin];
}
