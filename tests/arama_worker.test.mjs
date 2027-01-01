// İnternet araması: Vikipedi ve haberlere bakılır, sayı sorulduysa haberin içi okunur; ağ susarsa boş döner, bilgi uydurulmaz.
import assert from "node:assert/strict";
import { test } from "node:test";
import { disSoru, disYanit, internette, yedekArama } from "../video/telegram/arama.js";
import { macSorusu, sonucSec, takimAdiyla } from "../video/telegram/mac_sonucu.js";

const VIKI = { query: { pages: {
  2: { index: 2, title: "İstanbul", extract: "İstanbul, Türkiye'nin en kalabalık şehridir. Nüfusu 15,7 milyonu aşar." },
  1: { index: 1, title: "Tuttur.com", extract: "Şans oyunları platformudur." }, // sorulan söz başlığında yok
  3: { index: 3, title: "İstanbul nüfus sayımı", extract: "" },
} } };
const haber = (baslik, an, ozet = "") => `<item><title>${baslik}</title><link>x</link><description>${ozet}</description><pubDate>${an}</pubDate></item>`;
const RSS = `<rss><channel><title>Google</title>${haber("Eski haber &amp; &quot;ilk&quot; <b>", "Mon, 05 Oct 2026 08:00:00 GMT")}${haber("<![CDATA[Yeni haber]]>", "Wed, 30 Dec 2026 22:30:00 GMT")}</channel></rss>`;

async function agla(yanit, is) {
  const ag = globalThis.fetch, adresler = [];
  globalThis.fetch = async (url) => (adresler.push(String(url)), yanit(String(url)));
  try { return { metin: await is(), adresler }; } finally { globalThis.fetch = ag; }
}
const ikisi = (u) => (u.includes("wikipedia") ? Response.json(VIKI) : new Response(u.includes("google") ? RSS : ""));

test("Vikipedi'den ilgili madde ve yeniden eskiye haberler gelir", async () => {
  const { metin, adresler } = await agla(ikisi, () => internette({ webSearch: async () => "" }, "istanbul nüfusu kaç"));
  assert.match(metin, /^Vikipedi:\n- İstanbul: İstanbul, Türkiye'nin .*15,7 milyonu aşar\.\nHaberler, yeniden eskiye:\n- 31 Aralık 2026: Yeni haber\n- 5 Ekim 2026: Eski haber & "ilk"/);
  assert.match(metin, /uydurma/);
  assert.doesNotMatch(metin, /Tuttur|nüfus sayımı|CDATA/);
  assert.match(adresler.find((u) => u.includes("wikipedia")), /gsrsearch=istanbul%20n%C3%BCfusu$/); // soru sözü aramayı boşa çıkarıyordu
});

test("kaynaklar sonuç verdiyse eski aramaya sorulmaz; biri susarsa öteki yeter, hepsi susarsa boş döner", async () => {
  let eski = 0;
  const a = { webSearch: async () => (eski++, "- bir") };
  assert.match((await agla(ikisi, () => internette(a, "istanbul"))).metin, /^Vikipedi/);
  assert.equal(eski, 0);
  assert.equal((await agla(() => new Response("", { status: 503 }), () => internette(a, "istanbul"))).metin, "- bir");
  assert.equal((await agla(() => new Response("", { status: 503 }), () => internette({ webSearch: () => { throw new Error("ağ"); } }, "istanbul"))).metin, "");
  const yalnizHaber = await agla((u) => (u.includes("wikipedia") ? new Response("<html>", { status: 200 }) : new Response(RSS)), () => internette({ webSearch: async () => { throw new Error("ağ"); } }, "istanbul"));
  assert.match(yalnizHaber.metin, /^Haberler/);
  for (const yanit of [() => { throw new Error("ağ"); }, () => new Response("bakım", { status: 503 }), () => Response.json({})]) assert.equal((await agla(yanit, () => yedekArama("istanbul nüfusu"))).metin, "");
  assert.equal((await agla(ikisi, () => yedekArama("  "))).metin, "");
});

test("sayı soruluyorsa içinde değer geçen haber ve özeti öne alınır, iki akıştan en çok dörder haber gelir", async () => {
  const gun = (n) => `Mon, ${String(n).padStart(2, "0")} Dec 2026 08:00:00 GMT`;
  const bos = [1, 2, 3, 4, 5].map((n) => haber(`Ücret ne kadar olacak ${n}`, gun(n), "Milyonlarca çalışan merakla bekliyor ...")).join("");
  const bing = `<rss>${bos}${haber("Yeni &#252;cret belli oldu", gun(22), "Ücret 36 bin 521 TL olarak açıklandı.")}</rss>`, google = `<rss>${bos}${haber("Ücret 36 bin 521 lira - Gazete", gun(23), "&lt;a href=&quot;x&quot;&gt;Ücret 36 bin 521 lira - Gazete&lt;/a&gt;")}</rss>`;
  const ag = (u) => (u.includes("wikipedia") ? Response.json({}) : new Response(u.includes("google") ? google : bing));
  const satir = async (soru) => (await agla(ag, () => yedekArama(soru))).metin.split("\n").filter((x) => x.startsWith("- "));
  const l = await satir("ücret ne kadar oldu");
  assert.deepEqual(l.slice(0, 2), ["- 23 Aralık 2026: Ücret 36 bin 521 lira - Gazete", "- 22 Aralık 2026: Yeni ücret belli oldu | Ücret 36 bin 521 TL olarak açıklandı."]);
  assert.equal(l.length, 8);
  assert.ok(!(await satir("zam haberleri")).some((x) => x.includes("36 bin"))); // sayı sorulmadıysa akışın kendi sırası korunur
});

test("sayı soruluyorsa haberin içi açılıp okunur: yalnız sorulanla ilgili ve içinde değer geçen satırlar gelir", async () => {
  const sayfa = `<html><head><script>var fiyat="1 TL telefon";</script></head><nav><li>telefon 5 TL</li></nav><p>Bu yazıda fiyat yok, telefon anlatılıyor.</p>
    <table><tr><td>Telefon 17</td>\n<td>256 GB</td><td>99.999 TL</td></tr></table><div>Buzdolabı 30.000 TL</div><p>&Uuml;st model Telefon 17 Pro 149.999 TL&#x27;den ba&#351;lıyor.</p></html>`;
  const oge = (b, an, u) => `<item><title>${b}</title><link>http://www.bing.com/news/apiclick.aspx?ref=FexRss&amp;url=${encodeURIComponent(u)}&amp;c=1</link><description>...</description><pubDate>${an}</pubDate></item>`;
  const bing = `<rss>${oge("Telefon fiyatı eski", "Mon, 10 Mar 2025 08:00:00 GMT", "https://eski.example.com/a")}${oge("Telefon fiyatları belli oldu", "Wed, 23 Dec 2026 08:00:00 GMT", "https://yeni.example.com/b?x=1")}${oge("Telefon yerel", "Wed, 23 Dec 2026 08:00:00 GMT", "http://localhost/c")}</rss>`;
  const ag = (u) => (u.includes("wikipedia") ? Response.json({}) : u.includes("bing.com") ? new Response(bing) : u.includes("yeni.example") ? new Response(sayfa) : new Response("", { status: u.includes("google") ? 200 : 403 }));
  const { metin, adresler } = await agla(ag, () => yedekArama("telefon 17 kaç para"));
  assert.match(metin, /^Haberlerin içinden:\n- 23 Aralık 2026: Telefon fiyatları belli oldu: Telefon 17 256 GB 99\.999 TL \/ Üst model Telefon 17 Pro 149\.999 TL'den başlıyor\.\nHaberler/);
  assert.doesNotMatch(metin, /Buzdolabı|5 TL|1 TL/);
  assert.ok(adresler.includes("https://yeni.example.com/b?x=1"));
  assert.ok(!adresler.some((u) => u.includes("localhost")));
  const konusma = await agla(ag, () => yedekArama("telefon haberleri"));
  assert.ok(!konusma.adresler.some((u) => u.includes("example.com"))); // sayı sorulmadıysa sayfa açılmaz
});

test("maç sonucu sorulunca yalnız en yeni maçın sonucu verilir: maç öncesi yazı, başka branş, başka takım ve ara skor sona kalır, Vikipedi'ye bakılmaz", async () => {
  const oge = (b, gun) => `<item><title>${b}</title><link>http://www.bing.com/news/apiclick.aspx?url=${encodeURIComponent(`https://s.example.com/${gun.slice(-2)}`)}</link><description>...</description><pubDate>${gun} Dec 2026 08:00:00 GMT</pubDate></item>`;
  const bing = `<rss>${oge("Mavispor Ligde 3-0 kazandı", "Tue, 01")}${oge("Mavispor maçı kaç kaç bitti", "Mon, 21")}${oge("Mavispor maçı CANLI SKOR takibi", "Tue, 22")}${oge("Morspor maçı kaç kaç bitti", "Sat, 26")}${oge("Mavispor basketbol maçı kaç kaç bitti", "Sun, 27")}</rss>`;
  const ag = (sayfa) => (u) => (u.includes("wikipedia") ? Response.json(VIKI) : u.includes("bing.com") ? new Response(bing) : new Response(u.includes("google") ? "" : sayfa(u.slice(-2))));
  const yaz = async (soru, sayfa = (g) => `<p>Mavispor maçında ilk yarı 1-0 bitti.</p><p>Mavispor maçı ${{ "01": "3-0", 21: "5-1", 22: "9-9", 26: "4-4", 27: "80-70" }[g]} kazandı.</p><p>Mavispor geçen sezon 2-2 oynamıştı.</p>`) => (await agla(ag(sayfa), () => yedekArama(soru))).metin;
  assert.match(await yaz("mavispor son maç kaç kaç"), /^Haberlerin içinden:\n- 21 Aralık 2026: Mavispor maçı 5-1 kazandı\.\nBulunan en yeni sonuç budur\.[^\n]*$/);
  assert.match(await yaz("mavispor basketbol maçı kaç kaç bitti"), /^Haberlerin içinden:\n- 27 Aralık 2026: Mavispor maçı 80-70/);
  assert.match(await yaz("mavispor son maç kaç kaç", () => "<p>Mavispor maçı bitti.</p>"), /^Haberlerin içinden:\n- 1 Aralık 2026: Mavispor Ligde 3-0 kazandı/); // en yenisinde skor yoksa bir öncekine bakılır
  assert.match(await yaz("yeşilspor son maç kaç kaç", () => ""), /^Haberler, yeniden eskiye:\n/);
});

test("maçın skoru: iki günün haberlerinde çoğunluğun yazdığı tutar, kısaltma takımın adı olur, tarih ve hafta skor sayılmaz", () => {
  const g = 86400000, sec = (...l) => sonucSec(l.map(([gun, haber, metin]) => ({ ts: gun * g, haber, metin, sayfa: 1 })), "mavispor maçı");
  assert.deepEqual(sec([9, "a", "Mavispor rakibini geçen tur 2-1 yenen takımla oynadı"], [9, "b", "Mavispor 7-0 kazandı"], [8, "c", "Morspor: 0-7 bitti"], [2, "d", "4-4 bitti"], [2, "e", "4-4"]), { ts: 8 * g, satirlar: ["Mavispor 7-0 kazandı", "Morspor: 0-7 bitti"] });
  for (const x of ["12-14 Ocak'ta bitti", "2026-2027 sezonu bitti", "2-3 hafta yok, maç bitti", "4-2-3-1 ile kazandı", "76-72 bitti"]) assert.equal(sec([9, "a", x]), null, x);
  assert.equal(takimAdiyla("gs fb'nin maçı"), "galatasaray fenerbahçe maçı");
  assert.equal(takimAdiyla("milli maç kaç kaç"), "türkiye maç kaç kaç");
  assert.equal(takimAdiyla("fbi nedir"), "fbi nedir");
  for (const x of ["gs kaç kaç", "fener ne yaptı", "derbiyi kim kazandı", "liverpool maçı nasıl bitti"]) assert.ok(macSorusu(x), x);
});

test("spor sorusu internete gider, maç ve takım sözü geçen video konusu gitmez", () => {
  for (const x of ["gs kaç kaç", "fener ne yaptı", "galatasaray dün kazandı mı", "bjk son maç", "liverpool'un son maçı", "derbiyi kim kazandı", "kupayı kim kazandı", "galatasaray maçının hakemi kim", "süper lig puan durumu nasıl", "beşiktaş maçı nasıl bitti", "kadın basketbol maçı kaç kaç"]) assert.ok(disSoru(x), x);
  for (const x of ["yaşlı boksörün son maçı", "emekli hakemin son maçı", "bir futbolcunun son maçı", "çocuğun son maçı", "Son maçı", "Beşiktaş iskelesinde martı ne yapar?", "Galatasaray lisesinde bir hayalet var mı?", "beşiktaş çarşısında kedi nerede uyur", "kaplumbağa yarışı kim kazandı", "kediler maçta ne yapar?", "derbiye giden çocuk ne yaptı",
    "şampiyon tavşan nasıl kaybeder?", "çocuk kaç kaç diye neden bağırıyor", "atlar yarışı kim kazandı", "Fener kapıya kadar yanar mı?", "iki kedi maç yapsın kim kazandı görelim", "galatasaray maçı videosu yap", "fenerin ışığı neden sönüyor", "gs ne demek"]) assert.ok(!disSoru(x), x);
});

test("yanıttaki sayı bulunanda geçmeli; aynı sayının başka yazılışı tutar, uydurma sayı tutmaz", () => {
  const bulunan = "- 23 Aralık 2026: Telefon 17 256 GB 99.999 TL / Telefon 17 512 GB 116.999 TL / net 36 bin 521 TL / litre 72,55 TL / maç 3-3 / saat 20:45 / 28 Haziran 1971 doğumlu", simdi = Date.parse("2027-01-01T05:00:00Z"), yaz = (c, soru = "telefon 17 kaç para") => disYanit(c, soru, bulunan, simdi);
  for (const c of ["99.999 TL", "99 bin 999 lira", "Telefon 17 (256 GB) 99.999 TL", "36.521 TL", "72,55 lira", "3-3 bitti, saat 20:45", "23 Aralık 2026 haberine göre", "dün (31 Aralık 2026) kayıt yok", "1) Maç 3-3 bitti.", "Sayı yok"]) assert.equal(yaz(c), c, c);
  assert.equal(yaz("Telefon 17\u202f256\u00a0GB 99\u202f999\u00a0TL"), "Telefon 17 256 GB 99.999 TL");
  assert.equal(yaz("Telefon 17\u202f116\u202f999 TL, net 36 521 TL"), "Telefon 17 116.999 TL, net 36.521 TL");
  for (const c of ["89.999 TL", "1200 dolar", "0 derece", "100 bin TL", "4-3 bitti", "saat 21:45", "55 yaşında", "89 999 TL"]) assert.equal(yaz(c), "", c);
  assert.equal(yaz("55 yaşında", "o kaç yaşında"), "55 yaşında");
});

test("gündem sorusunda aranacak söz yoksa günün manşetleri gelir", async () => {
  for (const soru of ["bugün gündemde ne var", "son dakika haberleri neler"]) {
    const { metin, adresler } = await agla(ikisi, () => yedekArama(soru));
    assert.match(metin, /^Günün manşetleri:\n• Eski haber & "ilk"\n• Yeni haber$/);
    assert.deepEqual(adresler.map((u) => u.split("?")[0]), ["https://news.google.com/rss"], soru);
  }
});
