// Takvim, dünya saati ve birim soruları kodla yanıtlanır; başka söz taşıyan cümle bu sorulardan sayılmaz.
import assert from "node:assert/strict";
import { readdirSync, readFileSync } from "node:fs";
import { test } from "node:test";
import { hesapCevabi } from "../video/telegram/hesap_sozu.js";
import { tarihCevabi } from "../video/telegram/tarih_sozu.js";

const SIMDI = Date.parse("2026-12-28T09:00:00Z"); // Pazartesi, İstanbul'da 12:00
const sor = (soz, simdi = SIMDI) => tarihCevabi(soz, simdi);

test("özel gün, tarih, gün adı ve 'şu kadar sonra' takvimden okunur", () => {
  for (const [soz, yanit] of Object.entries({
    "yılbaşına kaç gün var": "Yılbaşı 31 Aralık 2026 Perşembe, 3 gün var.", "kaç gün kaldı yılbaşına": "Yılbaşı 31 Aralık 2026 Perşembe, 3 gün var.",
    "ramazan ne zaman": "Ramazan 8 Şubat 2027 Pazartesi, 42 gün var. Ramazan Bayramı 9 Mart 2027 Salı.", "bayrama ne kadar kaldı": "Ramazan Bayramı 9 Mart 2027 Salı, 71 gün var.",
    "Kurban Bayramı'na kaç ay var": "Kurban Bayramı 16 Mayıs 2027 Pazar, yaklaşık 4,6 ay var.", "sevgililer gününe kaç hafta var": "Sevgililer Günü 14 Şubat 2027 Pazar, 6 hafta 6 gün var.", "anneler günü ne zaman": "Anneler Günü 9 Mayıs 2027 Pazar, 132 gün var.",
    "15 şubat hangi gün": "15 Şubat 2027 Pazartesi, 49 gün var.", "29 ekim hangi güne geliyor": "29 Ekim 2027 Cuma, 305 gün var.", "29 Ekim 1923 hangi gündü": "29 Ekim 1923 Pazartesi, 37.681 gün geçti.", "28 aralık hangi gün": "28 Aralık 2026 Pazartesi, bugün.",
    "15 aralıktan beri kaç gün geçti": "15 Aralık 2026 Salı, 13 gün geçti.", "ayın 15 i ne günü": "15 Ocak 2027 Cuma, 18 gün var.", "ayın 15'ine kaç gün var": "15 Ocak 2027 Cuma, 18 gün var.",
    "yarın günlerden ne": "Yarın 29 Aralık 2026 Salı.", "3 gün sonra ayın kaçı": "31 Aralık 2026 Perşembe.", "iki hafta sonra günlerden ne": "11 Ocak 2027 Pazartesi.", "10 gün önce ayın kaçıydı": "18 Aralık 2026 Cuma.",
    "cumaya kaç gün var": "1 Ocak 2027 Cuma, 4 gün var.", "bu cuma ayın kaçı": "1 Ocak 2027 Cuma, 4 gün var.", "haftaya salı ayın kaçı": "5 Ocak 2027 Salı, 8 gün var.",
  })) assert.equal(sor(soz), yanit, soz);
  assert.equal(sor("yarın günlerden ne", Date.parse("2026-12-28T22:30:00Z")), "Yarın 30 Aralık 2026 Çarşamba.", "gün İstanbul'un gece yarısında değişir");
  assert.equal(sor("ramazan ne zaman", Date.parse("2028-06-01T09:00:00Z")), "", "bilinen Ramazan tarihi bitince uydurulmaz");
});

test("dünya saati yaz saatiyle birlikte saat dilimi tablosunun dediği gibidir", () => {
  const YER = { japonyada: "Asia/Tokyo", korede: "Asia/Seoul", çinde: "Asia/Shanghai", hindistanda: "Asia/Kolkata", dubaide: "Asia/Dubai", "azerbaycan da": "Asia/Baku", moskovada: "Europe/Moscow", mekkede: "Asia/Riyadh", iranda: "Asia/Tehran", pakistanda: "Asia/Karachi", taylandda: "Asia/Bangkok", özbekistanda: "Asia/Tashkent",
    "Londra'da": "Europe/London", portekizde: "Europe/Lisbon", almanyada: "Europe/Berlin", fransada: "Europe/Paris", hollandada: "Europe/Amsterdam", isviçrede: "Europe/Zurich", ispanyada: "Europe/Madrid", norveçte: "Europe/Oslo", yunanistanda: "Europe/Athens", ukraynada: "Europe/Kiev", kıbrısta: "Asia/Nicosia",
    amerikada: "America/New_York", kanadada: "America/Toronto", chicagoda: "America/Chicago", "los angeles ta": "America/Los_Angeles", meksikada: "America/Mexico_City", brezilyada: "America/Sao_Paulo", arjantinde: "America/Argentina/Buenos_Aires", avustralyada: "Australia/Sydney" };
  const anlar = [];
  for (let t = Date.parse("2027-01-01T00:30:00Z"); t < Date.parse("2028-01-01T00:00:00Z"); t += 11 * 3600000) anlar.push(t);
  for (const [yer, dilim] of Object.entries(YER)) {
    const saat = new Intl.DateTimeFormat("en-GB", { timeZone: dilim, hour: "2-digit", minute: "2-digit", hourCycle: "h23" });
    for (const t of anlar) assert.equal(sor(`${yer} saat kaç`, t).match(/saat (\d\d:\d\d)/)?.[1], saat.format(t), `${yer} ${new Date(t).toISOString()}`);
  }
  assert.equal(sor("saat kaç japonyada"), "Japonya: saat 18:00. Bizden 6 saat ileride.");
  assert.equal(sor("Japonya'da saat kaç", Date.parse("2026-12-28T17:00:00Z")), "Japonya: saat 02:00, orada 29 Aralık 2026 Salı. Bizden 6 saat ileride.");
  assert.equal(sor("almanyayla saat farkı kaç"), "Almanya: saat 10:00. Bizden 2 saat geride.");
});

test("birim çevirme: zaman küsuratla değil alt birimiyle söylenir", () => {
  for (const [soz, yanit] of Object.entries({
    "3 saat 20 dk kaç saniye": "12.000 saniye eder.", "90 dakika kaç saat eder": "1 saat 30 dakika eder.", "200 saniye kaç dakika": "3 dakika 20 saniye eder.", "bir günde kaç saat var": "24 saat eder.", "2 buçuk saat kaç dakika": "150 dakika eder.", "1,5 saat kaç dk": "90 dakika eder.", "30 dk kaç saat": "0,5 saat eder.",
    "45 gün kaç hafta": "6 hafta 3 gün eder.", "1 gb kaç mb": "1.024 MB eder.", "5 km kaç metre": "5.000 metre eder.", "1 mil kaç km": "1,61 kilometre eder.", "5 inç kaç cm": "12,7 santim eder.", "1.000 gram kaç kilo": "1 kilo eder.",
  })) assert.equal(hesapCevabi(soz), yanit, soz);
  for (const soz of ["son 3 gün kaç saat çalıştı", "video kaç saniye", "3 gün kaç video çıkar", "15 dakika kaldı", "1 saat kaç para", "10 m kaç dakika", "10 mm kaç km", "1 saatte kaç video çıkar"]) assert.equal(hesapCevabi(soz), "", soz);
});

test("içinde başka söz olan cümle takvim ya da birim sorusu sayılmaz", () => {
  for (const soz of ["15 şubatta video yap", "yılbaşı videosu yap", "ramazan videosu ne zaman çıkacak", "cuma ne zaman video var", "3 gün sonra ne zaman yayınlansın", "3 gün kaldı", "bayramda ne yapalım", "saat kaçta japonya maçı", "yarın ne olacak", "yarın ne zaman", "15 ocakta ne oldu", "pazar günü ne yapalım", "yılbaşında kaç video yapalım",
    "içinde saat kaç", "videoya ne kadar kaldı", "31 şubat hangi gün", "1 ocakta kaç gün tatil var", "ayın 15 inde ne kadar harcadık", "ramazan bayramı ne zamandı", "saat kaç", "bugün günlerden ne", "japonyada saat kaçta uyanırlar"]) assert.equal(sor(soz), "", soz);
  // Botun söz defterindeki, bilgi defterindeki ve öteki testlerindeki bütün kısa sözler: hiçbiri buraya düşmez.
  const kok = new URL("../", import.meta.url), takilan = [], BENIM = /^(?:tarih_sozu|hesap_sozu|hatirlat_sozu)\./;
  for (const yer of ["tests/", "video/telegram/"]) for (const f of readdirSync(new URL(yer, kok)).filter((ad) => /\.m?js$/.test(ad) && !BENIM.test(ad) && !/^(?:yontem|anlasilir)\.js$/.test(ad)))
    for (const m of readFileSync(new URL(yer + f, kok), "utf8").matchAll(/"((?:[^"\\\n]|\\.){4,2000})"/g)) for (const s of m[1].split(" | ")) if (s.length < 70 && /ka[cç]|ne |hangi/iu.test(s) && sor(s) && s !== "bayram ne zaman") takilan.push(`${f}: ${s}`);
  assert.deepEqual(takilan, []);
});
