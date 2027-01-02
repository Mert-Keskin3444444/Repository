// Onarıcı uçtan uca: Mert'in istediği özellik ve yanlış dediği ekran. Yazılır, denenir, yayınlanır, geri alınır. Ortamı onarici_ortami.mjs kurar.
import assert from "node:assert/strict";
import { test } from "node:test";
import { koy, YANLISLAR } from "../tools/onarim/olcum.mjs";
import { ornekKayit } from "../tools/onarim/ornek.mjs";
import { ORNEK, ORNEK_DENEMESI } from "../tools/onarim/ozellik_yaz.mjs";
import { yanlisOnar } from "../tools/onarim/yanlis.mjs";
import { BASLIK, DOSYA, ISLEV, o, saglam, yama } from "./onarici_ornegi.mjs";
import { GIZLI, deftere, dokun, git, kaynakKoy, kuyrukVer, kv, mesajlar, onarici, sorulan, soyle, uzak, yanitla } from "./onarici_ortami.mjs";

test("istenen özellik yazılır: ikinci model beğenmezse yeniden yazılır, yapay zekâ susarsa istek sırada kalır", async () => {
  kaynakKoy(saglam[DOSYA]);
  kuyrukVer((x) => x);
  kv.delete("hata_defteri");
  await dokun("/gelistir Kuyruk ekranı açılınca sesleri say");
  yanitla([]);
  await onarici();
  assert.deepEqual([deftere()[0].durum, deftere()[0].tur], ["yeni", 0]);

  const ozellik = (yazi) => yama(BASLIK, `${BASLIK}\n  await ${o}.a.tgCall(${o}.env.TELEGRAM_BOT_TOKEN, "sendMessage", { chat_id: ${o}.chatId, text: "${yazi}" });`, `DENEME: {"dokun":"/kuyruk"}\nBEKLENEN: ${yazi}`);
  yanitla([`OKU: ${DOSYA}:${ISLEV}`, ozellik("Ses: yazıldı"), "HAYIR: sayı yok", ozellik("6 ses var"), "EVET"]);
  const s = await onarici();
  assert.equal(deftere()[0].durum, "onarildi", s.cikti + sorulan.at(-1));
  assert.equal(s.gecmis[0], "Bota istenen özellik eklendi");
  assert.match(s.soylenen, /İstediğin değişiklik yayında/);
  assert.match(await dokun("/kuyruk"), /6 ses var/);

  await dokun(`/onarim geri ${deftere()[0].imza}`); // Mert beğenmedi
  const g = await onarici();
  assert.equal(deftere()[0].durum, "geri_alindi", g.cikti);
  assert.match(g.gecmis[0], /^Revert "Bota istenen/);
  assert.match(g.soylenen, /geri alındı/);
  assert.ok(!(await dokun("/kuyruk")).includes("6 ses var"));
});

test("yanlış gösteren ekran: Mert söyler, bot nedenini bulur; yapay zekâ başlıkları görmez, içerik dışarı çıkmaz", async () => {
  const YANLIS = [DOSYA, "Math.round(topla(tahmin, (t) => t.dk))", "Math.round(tahmin[0].dk)"];
  kaynakKoy(koy(YANLIS, saglam)[DOSYA]);
  kv.delete("hata_defteri");
  kuyrukVer((x) => x);
  kv.set("uretim_gecmis", JSON.stringify(ornekKayit().uretim_gecmis));
  assert.match(await dokun("/kuyruk"), /Tahmini: 20 dk/);
  await soyle(`hata var: ${GIZLI} ile öteki iki işin süresi kuyrukta toplanmıyor`);
  assert.match(mesajlar[0].text, /Deftere yazdım[\s\S]*Ekran: \/kuyruk/);
  const [k] = deftere();
  assert.deepEqual([k.ad, k.ekran, k.durum], ["yanlis", "/kuyruk", "yeni"]);
  assert.match(kv.get(`hata_kaset:${k.imza}`), /uret_kuyruk/);

  yanitla([yama(YANLIS[2], "24"), "HAYIR: değer koda yazılmış", yama(YANLIS[2], YANLIS[1]), "EVET"]);
  const s = await onarici();
  assert.equal(deftere()[0].durum, "onarildi", s.cikti + sorulan.at(-1));
  assert.ok(!sorulan.join("").includes(GIZLI), "başlık yapay zekâya gitti");
  assert.match(sorulan[0], /COMPLAINT \(data\)[\s\S]*Xxxxxxx xxxxx/); // hangi işten söz edildiği maskeli de olsa görünür
  assert.match(sorulan[2], /YOUR LAST ANSWER FAILED: Sonucu okuyan ikinci model beğenmedi/);
  assert.match(s.soylenen, /Yazdığın hatayı düzelttim[\s\S]*Önce:[\s\S]*20 dk[\s\S]*Şimdi:[\s\S]*60 dk/);
  assert.match(s.gecmis[0], /^Bot, yanlış gösterdiği söylenen ekranı düzeltti$/);
  assert.match(await dokun("/kuyruk"), /Tahmini: 60 dk/);

  await soyle("hata var: kuyrukta fiyatlar yanlış");
  yanitla(["OLMAZ: Fiyatlar kayıtlarla aynı."]);
  assert.match((await onarici()).soylenen, /düzeltemedim[\s\S]*Fiyatlar kayıtlarla aynı/);
  assert.equal(deftere()[1].durum, "birakildi");
});

test("yama başka bir ekranı bozuk açtırıyorsa ikinci modele sorulmaz, yapay zekâ nerede ve neden bozulduğunu öğrenir", async () => {
  // 29 Aralık 2026 ölçümü: üç denemenin üçü de aynı yerde takıldı, çünkü yalnız "başka ekranda NaN var" yanıtını alıyordu.
  const h = YANLISLAR.find(([ad]) => ad === "saat_farki"), dosyalar = koy(h.slice(1), saglam), sorulan = [];
  const kotu = "export const tarih = (ts) => { const d = new Date(ts + 10800000), n = (x) => String(x).padStart(2, \"0\"); return `${n(d.getUTCDate())}.${n(d.getUTCMonth() + 1)} ${n(d.getUTCHours())}:${n(d.getUTCMinutes())}`; };";
  const yanit = [kotu, h[2] && `export const tarih = (ts) => ${h[2]};`].map((k) => ({ metin: yama(dosyalar[DOSYA].match(/^export const tarih = .*$/m)[0], k) }));
  const sor = async (m, ek) => (ek?.yargic ? { metin: "EVET" } : (sorulan.push(m[1].content), yanit.shift()));
  const s = await yanlisOnar({ dosyalar, kaset: h[4], istek: h[5], sor, testler: async () => "" });
  assert.deepEqual([s.durum, s.denemeler.length], ["onarildi", 1], JSON.stringify(s.denemeler.map((d) => d.neden)));
  assert.match(sorulan[1], /YOUR LAST ANSWER FAILED: Yama \/panel ekranını da değiştirdi ama orası bozuk: .*NaN.*tarih\(\) başka yerde değer verilmeden de çağrılıyor/);
});

test("yeni özellik kendi dosyasında yazılır, kullanılır, geliştirilir, bölünür ve kaldırılır", async () => {
  kaynakKoy(saglam[DOSYA]);
  kv.delete("hata_defteri");
  const ajanda = (s) => s.replaceAll("/hatirlatici", "/ajanda_deneme").replace("⏰ Hatırlatıcı", "🗒 Ajanda");
  const yazim = (kod, deneme = ORNEK_DENEMESI) => `NEDEN: Yazdığın saatte haber verir.\nKOD:\n\`\`\`js\n${ajanda(kod)}\`\`\`\n${ajanda(deneme)}`;
  await dokun("/gelistir Yazdığım saatte bana haber veren bir ajanda ekle");
  yanitla(["YENI", yazim(ORNEK.replace("b.vakit(metin)", "b.saat(metin)")), yazim(ORNEK.replace("async zaman(b) {", "async zaman(b) {\n    await fetch(\"x\");")), yazim(ORNEK), "EVET"]);
  let s = await onarici();
  assert.equal(deftere()[0].durum, "onarildi", s.cikti + sorulan.at(-1));
  assert.match(sorulan[2], /YOUR LAST ANSWER FAILED: Deneme hata verdi: TypeError: b\.saat is not a function/);
  assert.match(sorulan[3], /YOUR LAST ANSWER FAILED: İzin verilmeyen kod: dış bağlantı/);
  const [k] = deftere();
  assert.equal(k.ekran, "/ajanda_deneme");
  assert.match(s.soylenen, /İstediğin değişiklik yayında/);
  assert.match(await dokun("/ajanda_deneme"), /🗒 Ajanda[\s\S]*Bekleyen hatırlatma yok/);
  assert.match(await dokun("/ozellikler"), /Ajanda/);

  // Var olan özellik değişir; ikinci bir iş ("büyük istek") parçalara bölünür, parçalar sırayla yapılır.
  await dokun("/gelistir Ajandada liste boşken Ajandan boş yazsın, sonra da onu kaldır");
  yanitla(["ADIM: Ajandada liste boşken Ajandan boş yazsın\nADIM: Ajanda özelliğini kaldır", "DEGISTIR: ajanda_deneme", yazim(ORNEK.replace("Bekleyen hatırlatma yok.", "Ajandan boş."), 'DENEME: {"dokun":"/hatirlatici ekle"}\nDENEME: {"yaz":"18:30 x"}\nDENEME: {"zaman":"18:30"}\nDENEME: {"dokun":"/hatirlatici"}\nBEKLENEN: Ajandan boş'), "EVET"]);
  s = await onarici();
  assert.match(s.soylenen, /değişiklik yayında[\s\S]*Sırada:<\/b> Ajanda özelliğini kaldır/, s.cikti + sorulan.at(-1));
  assert.match(await dokun("/ajanda_deneme"), /Ajandan boş/);
  assert.deepEqual([deftere().at(-1).durum, deftere().at(-1).parca], ["yeni", true]);
  yanitla(["KALDIR: ajanda_deneme"]);
  s = await onarici();
  assert.match(s.soylenen, /Ajanda özelliğini kaldırdım/, s.cikti);
  assert.ok(!(await dokun("/ozellikler")).includes("Ajanda"));
  assert.equal(git(uzak, "ls-tree", "--name-only", "feat/evrim-motoru", "video/telegram/ozellik_ajanda_deneme.js"), "");

  await dokun("/gelistir Podu her sabah aç");
  yanitla(["OLMAZ: Podu yalnız sen açarsın."]);
  assert.match((await onarici()).soylenen, /yapamadım[\s\S]*yalnız sen açarsın/);
});

test("eklenen özellik, üstüne başkası eklense de geri alınır; hatası onarılır, özellik kaybolmaz", async () => {
  kv.delete("hata_defteri");
  const yazim = (ad, kod = ORNEK) => `NEDEN: x\nKOD:\n\`\`\`js\n${kod.replaceAll("/hatirlatici", `/${ad}`).replace("⏰ Hatırlatıcı", ad)}\`\`\`\n${ORNEK_DENEMESI.replaceAll("/hatirlatici", `/${ad}`)}`;
  const BOZUK_SATIR = 'b.e(b.kisa(x.metin, 120))', kirik = ORNEK.replace(BOZUK_SATIR, "b.e(x.metin.slice(0, 120))");
  for (const [ad, kod] of [["birinci_oz", kirik], ["ikinci_oz", ORNEK]]) {
    await dokun(`/gelistir ${ad} ekle`);
    yanitla(["YENI", yazim(ad, kod), "EVET"]);
    const s = await onarici();
    assert.equal(deftere().at(-1).durum, "onarildi", s.cikti + sorulan.at(-1));
  }
  kv.set("ozellik_birinci_oz", JSON.stringify([{ no: 1, ts: Date.now() + 1e8 }])); // eski kayıtta metin yok
  assert.match(await dokun("/birinci_oz"), /Hata/);
  yanitla([`NEDEN: Yazısız kayıt da gösterilir.\nDOSYA: ozellik_birinci_oz.js\n<<<<<<< BUL\nb.e(x.metin.slice(0, 120))\n=======\nb.e(b.kisa(x.metin || "", 120))\n>>>>>>> KOY`]);
  const s = await onarici();
  assert.match(s.soylenen, /kendim onardım/, s.cikti + sorulan.at(-1));
  assert.match(await dokun("/birinci_oz"), /birinci_oz[\s\S]*1\./);
  await dokun(`/onarim geri ${deftere()[0].imza}`);
  const g = await onarici();
  assert.equal(deftere()[0].durum, "geri_alindi", g.cikti);
  const liste = await dokun("/ozellikler");
  assert.ok(!liste.includes("birinci_oz") && liste.includes("ikinci_oz"));

  // Doğru kodu başka özelliğin adıyla yazan modele dosya baştan yazdırılmaz, yalnız adı sorulur; saatinde yazan özellik ekran istemez.
  const SAYI = `export default {
  komut: "/ikinci_oz", ad: "ikinci_oz", aciklama: "Her sabah bekleyen video sayısını yazar", saatler: ["09:00"],
  async zaman(b) {
    const bekleyen = await b.kuyruk();
    await b.bildir(["Bekleyen video sayısı: " + bekleyen.length]);
  },
};`;
  await dokun("/gelistir Her sabah kaç videonun beklediğini yaz");
  yanitla(["YENI", `NEDEN: x\nKOD:\n\`\`\`js\n${SAYI}\n\`\`\`\nDENEME: {"zaman":"09:00"}\nBEKLENEN: Bekleyen video sayısı: 3`, "AD: 🌅 Sabah Sayısı", "EVET"]);
  const a = await onarici();
  assert.equal(deftere().at(-1).ekran, "/sabah_sayisi", a.cikti + sorulan.at(-1));
  assert.match(sorulan[2], /NAMES IN USE:[^\n]*ikinci_oz/);
  assert.match(await dokun("/sabah_sayisi"), /🌅 Sabah Sayısı[\s\S]*her gün 09:00/);
});
