/**
 * Kayıttan yanıtlanan soruların (gun_sorusu.js, video_sorusu.js) ortak sözleri ve dönemi. Soru dar okunur: cümledeki her söz o sorunun
 * sözlerinden olmalı. Böylece hikâye cümlesi, iş emri ve başka nesne sorusu buraya düşmez.
 */
import { gun, ist, kisa } from "./panel.js";

export const GUN_MS = 86400000;
const SADE = { ı: "i", ş: "s", ğ: "g", ü: "u", ö: "o", ç: "c", â: "a", î: "i", û: "u" };
export const sade = (x) => String(x).toLocaleLowerCase("tr").replace(/[ışğüöçâîû]/g, (h) => SADE[h]).replace(/(\d)['’](?=[a-zA-ZÀ-ɏ])/gu, "$1 ").replace(/['’]/g, "").replace(/[^\p{L}\d]+/gu, " ").replace(/(^| )vid(?:y|iy|yy)o/g, "$1video").trim();

export const DONEM = "bugun(?:ku)?|dun(?:ku)?|(?:onceki|evvelsi) gun(?:ku)?|(?:bu|gecen) (?:hafta|ay)(?:ki)?|(?:son|gecen) (?:7 gun|bir hafta|30 gun|bir ay)(?:de|da)?";
const DOLGU = "peki|ya|yaa|abi|kanka|knk|kral|hocam|acaba|simdi|su an|suan|bana|bi|bir|de|da|ki|tane|tanesi|toplam|toplamda|simdiye kadar|soyle|soylesene|baksana|bak";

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
  if (/(?:onceki|evvelsi) gun/.test(x)) return { ad: "Önceki gün", bas: once(2), son: once(2) };
  const pazartesi = (ist(simdi).getUTCDay() + 6) % 7, ayBasi = Number(bugun.slice(8)) - 1;
  if (/gecen hafta/.test(x)) return { ad: "Geçen hafta", bas: once(pazartesi + 7), son: once(pazartesi + 1) };
  if (/gecen ay/.test(x)) return { ad: "Geçen ay", bas: `${once(ayBasi + 1).slice(0, 8)}01`, son: once(ayBasi + 1) };
  if (/bu hafta/.test(x)) return { ad: "Bu hafta", bas: once(pazartesi), son: bugun };
  if (/bu ay/.test(x)) return { ad: "Bu ay", bas: `${bugun.slice(0, 8)}01`, son: bugun };
  if (/(?:son|gecen) (?:7 gun|bir hafta)/.test(x)) return { ad: "Son 7 günde", bas: once(6), son: bugun };
  if (/(?:son|gecen) (?:30 gun|bir ay)/.test(x)) return { ad: "Son 30 günde", bas: once(29), son: bugun };
  return { ad: "Bugün", bas: bugun, son: bugun };
}
export const icinde = (d) => (g) => g >= d.bas && g <= d.son;
export const ad = (x) => `"${kisa(String(x || "adsız"), 70)}"`;
export const oku = (o, k) => o.a.kvGet(o.env, k, null, "json").catch(() => null);

export const HAL = { yayinda: "yayında", onay: "onayını bekliyor", yuklenemedi: "YouTube'a yüklenemedi", gizli: "gizli duruyor", silindi: "YouTube'dan silinmiş" };
export const SUSTU = "YouTube şu an yanıt vermiyor, sayıyı okuyamadım.";
