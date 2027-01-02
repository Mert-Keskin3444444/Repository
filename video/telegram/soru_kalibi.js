/**
 * Kayıttan yanıtlanan soruların (gun_sorusu.js, video_sorusu.js) ortak sözleri ve dönemi. Soru dar okunur: cümledeki her söz o sorunun
 * sözlerinden olmalı. Böylece hikâye cümlesi, iş emri ve başka nesne sorusu buraya düşmez.
 */
import { gun, ist, kisa } from "./panel.js";

export const GUN_MS = 86400000;
const SADE = { ı: "i", ş: "s", ğ: "g", ü: "u", ö: "o", ç: "c", â: "a", î: "i", û: "u" };
export const sade = (x) => String(x).toLocaleLowerCase("tr").replace(/[ışğüöçâîû]/g, (h) => SADE[h]).replace(/(\d)['’](?=[a-zA-ZÀ-ɏ])/gu, "$1 ").replace(/['’]/g, "").replace(/[^\p{L}\d]+/gu, " ").replace(/(^| )vid(?:y|iy|yy)o/g, "$1video").trim();

export const DONEM = "bugun(?:ku)?|(?:bu )?gece|ben uyurken|ben yokken|sabahtan beri|dun(?:ku)?|(?:onceki|evvelsi) gun(?:ku)?|(?:bu|gecen) (?:hafta|ay)(?:ki)?|(?:son|gecen) (?:(?:bir|1) hafta|(?:bir|1) ay|(?:[2-9]|[12]\\d|30|iki|uc|dort|bes|on) gun)(?:de|da)?";
const SAYI = { iki: 2, uc: 3, dort: 4, bes: 5, on: 10 };
const DOLGU = "selam|slm|merhaba|gunaydin|iyi (?:aksamlar|gunler)|tamam|eyvallah|sagol|aferin|peki|ya|yaa|la|lan|abi|kanka|knk|kral|hocam|acaba|simdi|su an|suan|bana|bi|bir|de|da|ki|tane|tanesi|toplam|toplamda|simdiye kadar|soyle|soylesene|baksana|bak";

/** Desenler ilk kullanımda kurulur ve saklanır: bot açılırken ya da her mesajda yeniden derlenmesin. */
const kalip = new Map();
const derle = (x) => kalip.get(x) || kalip.set(x, new RegExp(x, "u")).get(x);
export const soz = (x) => derle(`(?:^| )(?:${x})(?= |$)`);
/** Yalnız bu sözlerden kurulan cümle. */
export const yalniz = (...l) => derle(`^(?:(?:${[DOLGU, ...l].join("|")})(?: |$))+$`);

/** Sorulan dönem: { ad, bas, son } (gün olarak, ikisi de içinde). */
export function donem(metin, simdi) {
  const x = sade(metin), once = (n) => gun(simdi - n * GUN_MS), bugun = gun(simdi);
  if (soz("dun(?:ku)?").test(x)) return { ad: "Dün", bas: once(1), son: once(1) };
  if (soz("(?:bu )?gece|ben uyurken").test(x)) return { ad: "Gece yarısından beri", bas: bugun, son: bugun };
  if (/(?:onceki|evvelsi) gun/.test(x)) return { ad: "Önceki gün", bas: once(2), son: once(2) };
  const pazartesi = (ist(simdi).getUTCDay() + 6) % 7, ayBasi = Number(bugun.slice(8)) - 1;
  if (/gecen hafta/.test(x)) return { ad: "Geçen hafta", bas: once(pazartesi + 7), son: once(pazartesi + 1) };
  if (/gecen ay/.test(x)) return { ad: "Geçen ay", bas: `${once(ayBasi + 1).slice(0, 8)}01`, son: once(ayBasi + 1) };
  if (/bu hafta/.test(x)) return { ad: "Bu hafta", bas: once(pazartesi), son: bugun };
  if (/bu ay/.test(x)) return { ad: "Bu ay", bas: `${bugun.slice(0, 8)}01`, son: bugun };
  const [, n, hafta, ay] = x.match(/(?:son|gecen) (?:(\d+|iki|uc|dort|bes|on) gun|(?:bir|1) (?:(hafta)|(ay)))/) || [], kac = hafta ? 7 : ay ? 30 : Number(n) || SAYI[n] || 0;
  if (kac) return { ad: `Son ${kac} günde`, bas: once(kac - 1), son: bugun };
  return { ad: "Bugün", bas: bugun, son: bugun };
}
export const icinde = (d) => (g) => g >= d.bas && g <= d.son;
export const ad = (x) => `"${kisa(String(x || "adsız"), 70)}"`;
export const oku = (o, k) => o.a.kvGet(o.env, k, null, "json").catch(() => null);

export const HAL = { yayinda: "yayında", onay: "onayını bekliyor", yuklenemedi: "YouTube'a yüklenemedi", gizli: "gizli duruyor", silindi: "YouTube'dan silinmiş" };
export const SUSTU = "YouTube şu an yanıt vermiyor, sayıyı okuyamadım.";
