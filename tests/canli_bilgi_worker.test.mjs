// Hava ve deprem: soruyu dar tanır, yanıtı ölçümden yazar, kaynak susarsa uydurmaz.
import assert from "node:assert/strict";
import { test } from "node:test";
import { canliCevap, canliDevam, canliSoru, DEPREM_YOK, HAVA_YOK } from "../video/telegram/canli_bilgi.js";

const GUN = 86400000, SIMDI = Date.parse("2027-01-01T05:30:00Z"); // Cuma 08:30
async function agla(yanit, is) {
  const ag = globalThis.fetch, adresler = [];
  globalThis.fetch = async (url) => (adresler.push(String(url)), yanit(String(url)));
  try { return { metin: await is(), adresler }; } finally { globalThis.fetch = ag; }
}
/** degis(saat) → [derece, kod, ihtimal] */
const tahmin = (degis, simdi = "2027-01-01T08:15") => {
  const h = Array.from({ length: 192 }, (_, n) => degis(n));
  return { current: { time: simdi, temperature_2m: 8.9, apparent_temperature: 6.4, weather_code: 2 }, hourly: { time: h.map((_, n) => new Date(Date.parse("2027-01-01T00:00:00Z") + n * 3600000).toISOString().slice(0, 16)), temperature_2m: h.map((x) => x[0]), weather_code: h.map((x) => x[1]), precipitation_probability: h.map((x) => x[2]) } };
};
const YERLER = { niğde: { name: "Niğde", feature_code: "PPLA", population: 91039 }, bursa: { name: "Bursa", feature_code: "PPLA", population: 2e6 }, köy: { name: "Köy", feature_code: "PPL", population: 300 }, almanya: { name: "Almanya", feature_code: "PCLI", population: 8e7 } };
const hava = (degis, simdi) => (u) => (u.includes("geocoding") ? Response.json({ results: [YERLER[decodeURIComponent(u.split("name=")[1])]].filter(Boolean).map((y) => ({ ...y, latitude: 1, longitude: 2 })) }) : Response.json(tahmin(degis, simdi)));

test("hava ve deprem soruları tanınır; hikâye, video, para ve sohbet sözleri karışmaz", () => {
  for (const s of ["hava nasıl", "kanka hava soğukmu", "yarın ankarada yağmur yağacakmı", "İzmir'de hafta sonu hava nasıl", "hava bugün bursada nasıl", "bana istanbul hava durumunu söyle", "bu akşam şemsiye alayım mı", "sence yarın kar yağar mı", "londrada kaç derece"]) assert.equal(canliSoru(s)?.ne, "hava", s);
  for (const s of ["deprem mi oldu", "az önce deprem mi oldu", "son depremler", "izmirde deprem oldu mu", "en son deprem nerede oldu"]) assert.equal(canliSoru(s)?.ne, "deprem", s);
  for (const s of ["hava çok güzel", "sahnede kar yağacak mı", "hikayede yağmur var mı", "videoda hava nasıl", "kâr var mı", "bu videodan kar var mı", "pod kaç derece", "hava kararınca kurt geliyor mu köye", "kar yağınca çocuk donuyor mu", "video havaya uçtu", "deprem videosu", "deprem oluyor", "Evde deprem oluyor.", "evde deprem oldu mu", "deprem neden oluyor", "deprem nasıl olur", "1999 depremi kaç büyüklüğündeydi", "depremi anlatan video var mı", "merhaba", "su kaç derecede kaynar"]) assert.equal(canliSoru(s), null, s);
  assert.deepEqual(canliSoru("İzmir'de yarın kar yağacak mı").yer, ["izmir"]);
  assert.equal(canliSoru("malatyada deprem oldu mu").il, "malatya");
});

test("hava yanıtı saatlik tahminden yazılır: şu an, günün kalanı, yarın, hafta sonu, yağmur sorusu", async () => {
  const yaz = async (soz, degis, simdi) => (await agla(hava(degis, simdi), () => canliCevap(canliSoru(soz)))).metin;
  const acik = (n) => [n < 8 ? -20 : n < 24 ? 14 : 3, 2, 0]; // geçen saatlerin derecesi yazılmaz
  assert.match(await yaz("hava nasıl", acik), /^İstanbul: şu an 9 derece \(hissedilen 6\), hava parçalı bulutlu\. Günün kalanında 14 derece, yağış beklenmiyor\.\nBaşka şehir/);
  assert.equal(await yaz("niğdede yarın hava nasıl", acik), "Niğde: yarın 3 derece, yağış beklenmiyor.");
  const yagis = (n) => [n % 24 === 20 ? 4 : 10, n % 24 >= 18 ? 61 : 3, n % 24 >= 18 ? 70 : 10];
  assert.equal(await yaz("bursada yarın yağmur yağacak mı", yagis), "Evet, yağmur bekleniyor. Bursa: yarın 4 ile 10 derece arası, yağmur bekleniyor (ihtimal yüzde 70).");
  assert.equal(await yaz("bursada yarın sabah yağmur yağacak mı", yagis), "Hayır, yağmur görünmüyor. Bursa: yarın sabah 10 derece.");
  assert.match(await yaz("bursada yarın kar yağacak mı", yagis), /^Hayır, kar görünmüyor\. .*yağmur bekleniyor/);
  assert.match(await yaz("bursada yarın yağmur yağacak mı", () => [-2, 73, 90]), /^Yağmur değil, kar görünüyor\. .*-2 derece, kar bekleniyor/);
  assert.match(await yaz("yarın akşam şemsiye lazım mı", yagis), /^Şemsiyeni al\. /);
  assert.match(await yaz("bursada yarın yağmur yağacak mı", () => [9, 61, 35]), /^Yağmur yağabilir, kesin değil\. .*yağmur olabilir \(ihtimal yüzde 35\)/);
  assert.equal((await yaz("bursa 5 günlük hava durumu", acik)).split("\n").length, 8);
  assert.equal(await yaz("bu sabah hava nasıl", acik, "2027-01-01T20:10"), ""); // sorulan vakit geçti
});

test("yer bulunamazsa boş döner, kaynak susarsa uydurulmaz; kısa devam sözü önceki sorunun yerini ve gününü alır", async () => {
  const acik = () => [5, 0, 0];
  for (const s of ["köyde hava nasıl", "almanyada hava nasıl", "fırın kaç derece"]) assert.equal((await agla(hava(acik), () => canliCevap(canliSoru(s)))).metin, "", s);
  for (const yanit of [() => { throw new Error("ağ"); }, () => new Response("limit", { status: 429 }), () => Response.json({})]) {
    assert.equal((await agla(yanit, () => canliCevap(canliSoru("hava nasıl")))).metin, HAVA_YOK);
    assert.equal((await agla(yanit, () => canliCevap(canliSoru("son depremler")))).metin, DEPREM_YOK);
  }
  let n = 0;
  assert.match((await agla((u) => (n++ ? hava(acik)(u) : new Response("", { status: 503 })), () => canliCevap(canliSoru("hava nasıl")))).metin, /^İstanbul/); // tek aksaklık yanıtı düşürmez
  const d = canliDevam("peki yarın?", "ankarada bu akşam yağmur yağacak mı");
  assert.deepEqual([d.yer, d.gun, d.parca, d.sorulan], [["ankarada"], 1, "", "yagmur"]);
  assert.deepEqual([canliDevam("izmirde?", "yarın ankarada hava nasıl").yer, canliDevam("izmirde?", "yarın ankarada hava nasıl").gun], [["izmirde"], 1]);
  for (const [s, o] of [["teşekkürler", "hava nasıl"], ["yarın 3 video daha yapalım mı", "hava nasıl"], ["peki yarın?", "pod açık mı"], ["peki yarın?", undefined], ["kaç para?", "hava nasıl"], ["yarın ne yapıyoz", "hava nasıl"], ["iptal?", "hava nasıl"]]) assert.equal(canliDevam(s, o), null, s);
});

test("deprem yanıtı AFAD listesinden: saat Türkiye saatidir, en büyüğü ayrıca yazılır", async () => {
  const e = (date, magnitude, location, province) => ({ date, magnitude, location, province });
  const liste = [e("2027-01-01T04:24:35", "3.1", "Hekimhan (Malatya)", "Malatya"), e("2026-12-31T17:45:00", "4.8", "Ege Denizi - [135.92 km] Datça (Muğla)", "Muğla"), e("2026-12-30T06:25:46", "3", "Akdeniz", "Antalya")];
  const { metin, adresler } = await agla(() => Response.json(liste), () => canliCevap(canliSoru("az önce deprem mi oldu"), SIMDI));
  assert.equal(metin, "En son 3 ve üstü deprem: bugün 07:24, Hekimhan (Malatya), 3,1 büyüklüğünde.\nÖncekiler:\n• dün 20:45, Ege Denizi, Datça (Muğla) açıkları, 4,8\n• 30 Aralık 09:25, Akdeniz, 3,0\nSon 2 günün en büyüğü: dün 20:45, Ege Denizi, Datça (Muğla) açıkları, 4,8.\nKaynak: AFAD\nYeni bir sarsıntı AFAD listesine birkaç dakika sonra düşer.");
  assert.match(adresler[0], /start=2026-12-30%2005:30:00&end=2027-01-01%2006:30:00&minmag=3$/);
  const ilde = async (soz, l = liste) => (await agla(() => Response.json(l), () => canliCevap(canliSoru(soz), SIMDI))).metin;
  assert.match(await ilde("malatyada deprem oldu mu"), /^En son deprem: bugün 07:24, Hekimhan/);
  assert.match(await ilde("bursada deprem oldu mu"), /^Sorduğun yerde son 2 günde .* deprem yok/);
  assert.match(await ilde("deprem oldu mu", []), /son 2 günde 3 ve üstü deprem yok/);
});
