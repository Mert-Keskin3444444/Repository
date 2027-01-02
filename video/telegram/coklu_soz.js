/**
 * Tek mesajda birden çok istek ya da soru: "altyazıyı kapat müziği de kapat", "bakiye kaç kuyrukta ne var", "takvimi ve istatistikleri aç".
 * Parçaların her birini kod tek başına anlıyorsa hepsi sırayla yapılır; biri bile anlaşılmazsa mesajın tamamı eskisi gibi yapay zekâya gider.
 */
import { sade } from "./soru_kalibi.js";

const EN_COK_PARCA = 4, EN_COK_SOZ = 18;
// Cümlenin bitebileceği söz: emir, soru eki ya da soru sözü.
const BITIS = /^(?:(?:kapat|kaldir|ac|goster|getir|bosalt|temizle|yap|sil|durdur|baslat|gizle|yayinla|onayla|koy|at|cek|uret|ekle|yukle|bagla)(?:sana|sene)?|(?:koy|ekle|yaz|yap|kapat|sil|yayinla|uret|yukle)m[ae]|olsun|olmasin|kalsin|m[iu](?:yiz|yim|sin)?|var|yok|kac|ne|nerede|nasil|artik|\w{2,}[dt][iu][mk]?)$/;
const FIIL = /^(?:kapat|kaldir|ac|goster|getir|bosalt|temizle|sil|durdur|baslat|gizle|olsun|olmasin)(?:sana|sene)?$/;
const BAGLAC = /^(?:ve|sonra|ayrica|bide|hem|ile|ardindan|sonrasinda)$/, BAS = /^(?:(?:ve|ile|hem(?: de)?|sonra(?: da)?|ondan sonra|daha sonra|ardindan|sonrasinda|ayrica|bide|b[iı] de|bir de|de|da) )+/, NEZAKET = /^(?:sag ?ol|saol|eyvallah|tesekkur(?:ler)?|tamam(?: m[iı])?|hadi|lutfen|noldu|ne oldu)(?: (?:kanka|abi|hocam))?$/;
const YARIDA = /^(?:kac|ne|nerede|nasil)$/; // "bakiye kaç kuyrukta ne var" bölünür, "5 dolara kaç video çıkar" bölünmez: ardından gelen de soru olmalı
const BOS = Object.freeze({});

/**
 * coz(parca): kod bu sözü tek başına anlıyorsa ne olduğunu döndürür, anlamıyorsa boş. Dönen: parçaların sonuçları, sırasıyla; iki parçaya bölünemiyorsa null.
 * Ortak söz paylaşılır: "takvimi ve karneyi aç" içinde "aç", "müzik olmasın altyazı da olmasın artık" içinde "artık" ikisine de aittir.
 */
export function parcala(metin, coz) {
  const sozler = String(metin).trim().split(/\s+/), n = sozler.length, duz = sozler.map(sade);
  if (n < 4 || n > EN_COK_SOZ) return null;
  const isaret = sozler.map((s) => /[,.;!?]$/.test(s)), bagli = duz.map((s) => BAGLAC.test(s)), ikili = (i) => /^b[iı]r?$/.test(duz[i] || "") && duz[i + 1] === "de";
  // i: parçanın ilk sözünün bulunabileceği yerler.
  const sinir = Array.from({ length: n + 1 }, (_, i) => i > 0 && (i === n || isaret[i - 1] || bagli[i] || ikili(i) || BITIS.test(duz[i - 1])));
  if (sinir.filter(Boolean).length < 2) return null;
  const fiil = duz.findLast((s) => FIIL.test(s)), hep = duz.includes("artik") ? "artik" : /bundan sonra/.test(duz.join(" ")) ? "bundan sonra" : "", bilinen = new Map();
  const parca = (a, b) => {
    const ad = `${a}-${b}`;
    if (!bilinen.has(ad)) {
      const soz = sozler.slice(a, b).join(" ").replace(/[,.;!]+$/, ""), kisa = sade(soz).replace(BAS, ""), baglandi = b < n && (isaret[b - 1] || bagli[b]);
      const yazi = soz.split(/\s+/).slice(-kisa.split(" ").length).join(" "); // bağlaçsız, Mert'in harfleriyle
      const sonuc = !kisa ? null : NEZAKET.test(kisa) ? BOS : (b - a > 1 || isaret[a - 1] || bagli[a] || baglandi || b === n) && (coz(yazi) || (hep && !kisa.includes(hep) && coz(`${yazi} ${hep}`)) || (baglandi && fiil && !duz.slice(a, b).some((s) => BITIS.test(s)) && coz(`${yazi} ${fiil}`)));
      bilinen.set(ad, sonuc || null);
    }
    return bilinen.get(ad);
  };
  const bol = (a, kalan) => {
    if (a === n) return [];
    if (!kalan) return null;
    for (let b = n; b > a; b--) {
      if (!sinir[b] || (a === 0 && b === n)) continue;
      const r = parca(a, b), devam = r && bol(b, kalan - 1);
      if (devam && (b === n || isaret[b - 1] || !YARIDA.test(duz[b - 1]) || devam[0]?.soru)) return [r, ...devam];
    }
    return null;
  };
  const l = bol(0, EN_COK_PARCA)?.filter((r, i, h) => r !== BOS && h.findIndex((x) => JSON.stringify(x) === JSON.stringify(r)) === i); // aynı iş iki kez yapılmaz
  return l?.length ? l : null;
}
