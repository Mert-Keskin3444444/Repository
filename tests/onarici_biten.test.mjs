// Onarıcının "yapamadım" dediği işler: elle bitenler defterde kapanır ve gerçekten bitmiştir; yeni araçlar boş kayıtta da çalışır.
import assert from "node:assert/strict";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { elleBitenler } from "../tools/onarim/elle_biten.mjs";
import { dosyalariOku, kopyada, oynat } from "../tools/onarim/is.mjs";
import { ornekKaset } from "../tools/onarim/ornek.mjs";
import { yenidenBul } from "../tools/onarim/tara.mjs";

// Mert bu araçları kaldırtabilir: o zaman denemeleri de atlanır, yayın durmaz.
const arac = async (ad) => (await import(`../video/telegram/ozellik_${ad}.js`).catch(() => ({}))).default;
const [buyume, trend] = await Promise.all(["gunluk_buyume", "trend_ozeti"].map(arac));
const dosyalar = dosyalariOku(fileURLToPath(new URL("../video/telegram", import.meta.url)));
const kisa = (x, n) => (x.length > n ? `${x.slice(0, n - 1)}…` : x);
/** Özelliğin gördüğü b, sahte veriyle. */
function el({ gun = "2026-12-31", kayit = null, izlenme = {}, kanal = [], videolar = [], gundem = [], yazdir = "" } = {}) {
  const b = { e: (x) => String(x).replace(/</g, "&lt;"), kisa, say: (n) => String(n), simdi: { gun }, kayit, giden: [], sorulan: [], dugme: (yazi) => yazi, ekranDugmesi: (yazi) => yazi };
  return Object.assign(b, { goster: async (s) => void b.giden.push(s.join("\n")), bildir: async (s) => void b.giden.push(s.join("\n")), oku: async (v) => structuredClone(b.kayit) ?? v, sakla: async (v) => void (b.kayit = v), izlenme: async () => izlenme, kanal: async () => kanal, videolar: async () => videolar, gundem: async () => gundem, yazdir: async (x) => (b.sorulan.push(x), yazdir) });
}

test("elle biten kendi işleri kapanır; Mert'in isteğine ve bitmiş işe dokunulmaz", () => {
  const is = (imza, yer, ek = {}) => ({ imza, yer, kendi: true, durum: "birakildi", ...ek });
  const l = elleBitenler([
    is("a", "TrendÖzet – ekran: günün 3 trend konusu"), is("b", "Günlük Büyüme Özeti – ekran: o günün izlenme"), is("c", "/kazanc - 📱 <b>1.000</b> / 3.000.000 izlenme, 90 günde satırına “Kalan: 2.999.000 iz"),
    is("d", "/kazanc (kanal_gunluk.gun işaretli yazı)"), is("e", "/basliklar (videos.snippet.title yok)", { durum: "yeni" }),
    is("f", "TrendÖzet ekle", { kendi: false }), is("g", "TrendÖzet", { durum: "onarildi" }), is("h", "/kuyruk (uret_kuyruk yok)"),
  ]);
  assert.deepEqual(l.map((x) => [x.imza, x.durum]), [["a", "eklendi"], ["b", "eklendi"], ["c", "eklendi"], ["d", "duzelmis"], ["e", "duzelmis"]]);
});

test("düzeldi denen iki hata gerçekten çıkmıyor", async () => {
  for (const x of [{ dokun: "/kazanc", ad: "kanal_gunluk.gun işaretli yazı" }, { dokun: "/basliklar", ad: "videos.snippet.title yok" }]) assert.equal(await yenidenBul(dosyalar, x), null, x.ad);
});

test("iki yeni araç botun içinde boş ve dolu kayıtla açılır, saatinde çalışır; kazanç ekranı kalanı yazar", { skip: !buyume || !trend }, async () => {
  await kopyada(dosyalar, async (klasor) => {
    for (const [dokun, saat, soz] of [["/gunluk_buyume", "20:00", /Günlük Büyüme/], ["/trend_ozeti", "08:00", /Trend Özeti/]]) for (const veri of [{ dokun }, { zaman: saat }]) {
      const s = await oynat(klasor, { ...ornekKaset({ dokun }), ...(veri.zaman && { veri: [veri] }) });
      assert.deepEqual([s.cokme || "", s.hatalar], ["", []], dokun);
      if (veri.dokun) assert.match(s.mesajlar[0].metin, soz);
      assert.ok(s.mesajlar.every((m) => !m.kusur && !/undefined|NaN/.test(m.metin)), JSON.stringify(s.mesajlar));
    }
    const k = await oynat(klasor, ornekKaset({ dokun: "/kazanc" }));
    assert.match(k.mesajlar.at(-1).metin, /Kalan: [\d.]+ izlenme[\s\S]*Kalan: [\d.]+ saat/);
  });
});

test("günlük büyüme: ilk özet karşılaştırma uydurmaz, ikincisi yalnız artışı yazar; hiç ölçüm yoksa susar", { skip: !buyume }, async () => {
  const videolar = [{ videoId: "v1", baslik: "Demirci <Usta>" }, { videoId: "v2", baslik: "Fener" }];
  const b = el({ gun: "2026-12-30", izlenme: { v1: 100, v2: 900 }, videolar });
  await buyume.zaman(b);
  assert.match(b.giden[0], /toplamı <b>1000<\/b>[\s\S]*ikinci özetten sonra[\s\S]*Abone sayısı henüz ölçülmedi/);
  const c = el({ kayit: b.kayit, izlenme: { v1: 400, v2: 910, v3: 5 }, videolar, kanal: [{ gun: "x", abone: 10 }, { gun: "y", abone: 13 }], yazdir: "#demirci #usta güzel" });
  await buyume.zaman(c);
  assert.match(c.giden[0], /bu yana <b>315<\/b>[\s\S]*<b>13<\/b> abone, son günde \+3[\s\S]*Demirci &lt;Usta> \(300\)[\s\S]*#demirci #usta$/);
  await buyume.ekran(c);
  assert.match(c.giden[1], /bu yana <b>315<\/b>/, "aynı gün yeniden açılınca artış sıfırlanmaz");
  const bos = el();
  await buyume.zaman(bos);
  assert.equal(bos.giden.length, 0);
});

test("trend özeti: hep üç konu yazar, yapay zekâ susunca da; aynı gün ikinci kez sormaz, tahmin kendi videolarından", { skip: !trend }, async () => {
  const gundem = ["kar yağışı", "altın", "yılbaşı"].map((ad) => ({ ad, haber: "" })), videolar = ["a", "b", "c"].map((videoId) => ({ videoId }));
  const b = el({ gundem, videolar, izlenme: { a: 10, b: 500, c: 90 }, yazdir: "3|Son Geri Sayım\n1|Karın Sakladığı Kapı" });
  await trend.ekran(b);
  assert.match(b.giden[0], /1\.<\/b> yılbaşı\n.*Son Geri Sayım\n<b>2\.<\/b> kar yağışı\n.*Karın Sakladığı Kapı\n<b>3\.<\/b> altın[\s\S]*yaklaşık <b>90<\/b>/);
  await trend.zaman(b);
  assert.equal(b.sorulan.length, 1);
  const sessiz = el({ gundem });
  await trend.ekran(sessiz);
  assert.match(sessiz.giden[0], /kar yağışı[\s\S]*altın[\s\S]*yılbaşı[\s\S]*en az üç yayınlanmış/);
  const bos = el();
  await trend.zaman(bos);
  await trend.ekran(bos);
  assert.match(bos.giden.join(), /^Gündem şu an okunamadı/);
});
