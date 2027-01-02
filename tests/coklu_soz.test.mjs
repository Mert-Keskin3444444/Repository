// Tek mesajdaki birden çok istek: her parçayı kod tek başına anlıyorsa bölünür, biri bile anlaşılmazsa bölünmez.
import assert from "node:assert/strict";
import { test } from "node:test";
import { ayarSozu } from "../video/telegram/ayar_sozu.js";
import { parcala } from "../video/telegram/coklu_soz.js";
import { gunSorusu, tamSoru } from "../video/telegram/gun_sorusu.js";

const SIMDI = Date.parse("2027-01-06T10:00:00Z");
const d = { kuyruk: [{ id: "a1", baslik: "Bir" }, { id: "a2", baslik: "İki" }], gecmis: [{ id: "v1", videoId: "AAAAAAAAAAA", durum: "yayinda", baslik: "Ada" }], u: null, h: { uretim: [] } };
const coz = (x) => { const soru = gunSorusu(tamSoru(x)); return soru ? { soru } : ayarSozu(d, x, [], [], SIMDI); };
const bol = (x) => (parcala(x, coz) || []).map((r) => r.soru || r.yanit || r.ekran || r.isler.map((v) => [v.is, v.id, v.deger].filter(Boolean).join(" ")).join("+")).join(" + ");

test("iki istek, iki soru, ortak fiil ve ortak 'artık' ayrılır", () => {
  for (const [soz, olmali] of [
    ["altyazıyı kapat müziği de kapat", "ayar altyazi yok + ayar muzik yok"], ["müziği kapat, altyazıyı aç", "ayar muzik yok + ayar altyazi oto"], ["altyazı olmasın müzik de olmasın artık", "ayar altyazi yok + ayar muzik yok"],
    ["takvimi ve istatistikleri aç", "ekran takvim + ekran istatistik"], ["takvimi aç bi de istatistikleri göster", "ekran takvim + ekran istatistik"], ["otopilotu kapat sonra kuyruğu boşalt sağol kanka", "otopilot_kapat + kuyruk_temizle"],
    ["bakiye kaç kuyrukta ne var", "kacGun + siradaki"], ["bugün kaç video çıktı kuyrukta ne var", "adet + siradaki"], ["müziği kapat müziği de kapat", "ayar muzik yok"],
  ]) assert.equal(bol(soz), olmali, soz);
});

test("bir parçası bile anlaşılmayan, hikâye anlatan ve tek istek olan söz bölünmez", () => {
  for (const soz of ["altyazıyı kapat bi de kedili bir hikâye düşün", "kedi kapıyı kapatıyor sonra ışığı açıyor", "5 dolara kaç video çıkar", "20 dolara kaç video çıkar", "çocuk perdeyi aç dedi annesi kapat dedi", "otopilotu kapat", "müziği kapat",
    "robot ışığı kapat komutunu duydu ve kapıyı aç dedi", "kapat kapat kapat dedi adam", "", "altyazıyı kapat ".repeat(12)]) assert.equal(bol(soz), "", soz);
});
