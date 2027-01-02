// Mert Engine sitesi. Veri /site/api'den gelir; düğmeler Telegram botundaki komutların aynısını çalıştırır.
// Dışarıdan gelen metin yalnız h() ile, düz yazı olarak eklenir.
const BOT = "https://t.me/MertEngineBot";
const $ = (id) => document.getElementById(id);
const govde = document.body;

// ───────── Yardımcılar ─────────
function h(ad, ozellik, ...cocuk) {
  const [etiket, ...sinif] = ad.split(".");
  const el = document.createElement(etiket || "div");
  if (sinif.length) el.className = sinif.join(" ");
  for (const [k, v] of Object.entries(ozellik || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else if (k.startsWith("--")) el.style.setProperty(k, v);
    else if (k === "value") el.value = v;
    else el.setAttribute(k, v === true ? "" : v);
  }
  el.append(...cocuk.flat(3).filter((c) => c !== null && c !== undefined && c !== false && c !== ""));
  return el;
}
function s(ad, ozellik, ...cocuk) {
  const [etiket, ...sinif] = ad.split(".");
  const el = document.createElementNS("http://www.w3.org/2000/svg", etiket);
  if (sinif.length) el.setAttribute("class", sinif.join(" "));
  for (const [k, v] of Object.entries(ozellik || {})) el.setAttribute(k, v);
  el.append(...cocuk.flat().filter((c) => c !== null && c !== undefined && c !== false));
  return el;
}
const say = (n) => Number(n || 0).toLocaleString("tr-TR");
const kisaSay = (n) => Intl.NumberFormat("tr-TR", { notation: "compact", maximumFractionDigits: 1 }).format(n || 0);
const para = (n) => (n === null ? "okunamadı" : `$${Number(n || 0).toFixed(2)}`);
const BOLGE = { timeZone: "Europe/Istanbul" };
const gun = (ts) => new Date(ts).toLocaleDateString("sv-SE", BOLGE);
const gunAdi = (g) => new Date(`${g}T12:00:00Z`).toLocaleDateString("tr-TR", { day: "numeric", month: "short" });
const tarih = (ts) => new Date(ts).toLocaleString("tr-TR", { ...BOLGE, day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });
const once = (ts) => {
  const dk = Math.max(0, Math.round((Date.now() - ts) / 60000));
  return dk < 1 ? "şimdi" : dk < 60 ? `${dk} dk önce` : dk < 1440 ? `${Math.floor(dk / 60)} saat önce` : `${Math.floor(dk / 1440)} gün önce`;
};
const topla = (d, f) => d.reduce((t, x) => t + (Number(f(x)) || 0), 0);
const kalite = (r) => String(r || "720p60").replace("60", "");
const sureYaz = (sn) => (sn < 60 ? `${sn} sn` : `${Math.floor(sn / 60)} dk${sn % 60 ? ` ${sn % 60} sn` : ""}`);
const bicimAdi = (y) => (y === "video" ? "Yatay" : "Dikey");
const TONLAR = { korku: "#24323a", bilimkurgu: "#17424a", fantastik: "#4b2f57", doga: "#2f4a2a", duygu: "#6b2c2a", anime: "#6a2f4c", mitoloji: "#5d4617", tarih: "#4a3822", mini: "#2b4b4c", asmr: "#4d3c5c", pixar: "#7a4214", viral: "#7a2618", fener: "#7a4a12" };

// ───────── İstek ─────────
async function api(uc, veri) {
  let r;
  try {
    r = await fetch(`api/${uc}`, {
      method: veri ? "POST" : "GET",
      headers: { "X-Site": "1", ...(veri && { "Content-Type": "application/json" }) },
      body: veri && JSON.stringify(veri),
    });
  } catch {
    return { ok: false, mesaj: "Bağlantı kurulamadı. İnternetini kontrol et." };
  }
  if (r.status === 401) location.reload(); // oturum kapandı: sunucu bu adreste artık kapıyı verir
  const yanit = await r.json().catch(() => ({ ok: false, mesaj: "Sunucu yanıt vermedi, birazdan tekrar dene." }));
  if (yanit.yazim) baslatilan.set(yanit.yazim, Date.now());
  return yanit;
}

// Senaryo dakikalarca yazılır: istek hemen döner, sonuç "durum"la gelir ve bir kez bildirilir. Sayfa kapalıyken biten, açılınca söylenir.
const baslatilan = new Map(); // bu sayfadan istenen yazımlar ve istenme anları
let gorulen = [];
try {
  gorulen = JSON.parse(localStorage.getItem("gorulen")) || [];
} catch { /* depolama kapalı */ }
const suren = () => D.yazimlar.filter((y) => !y.sonuc);
const yeniIstendi = () => [...baslatilan.values()].some((ts) => Date.now() - ts < 20000);
const sonucYazisi = (r) => [r.mesaj, r.neden, r.kusurlar?.length && `Dikkat: ${r.kusurlar.join(", ")}. İstersen yeniden yazdır.`].filter(Boolean).join("\n");
function yazimBitti() {
  const biten = D.yazimlar.filter((y) => y.sonuc && !gorulen.includes(y.id));
  if (!biten.length) return;
  gorulen = [...gorulen, ...biten.map((y) => y.id)].slice(-20);
  try {
    localStorage.setItem("gorulen", JSON.stringify(gorulen));
  } catch { /* aynı */ }
  haber(biten.map((y) => sonucYazisi(y.sonuc)).join("\n"), biten.every((y) => y.sonuc.ok));
  dizilerZamani = 0;
  if (sekme() === "diziler") dizilerTazele();
  const yazisiz = () => !$("cekmece").querySelector(".alan .dugme.sade:not([hidden])"); // kaydedilmemiş yazı silinmesin
  // Olumsuz biten iş de kartı yeniler: "yazılıyor" yazısı kalkar, düğmeler geri gelir. Hatayla kesilenin sonucunda işin adı yoktur, kartın kendisine bakılır.
  const kart = acikCekmece.startsWith("is:") && acikCekmece.slice(3);
  if (kart && yazisiz() && (biten.some((y) => y.sonuc.id === kart) || ($("cekmece").querySelector("[data-suruyor]") && !suren().some((y) => y.is === kart)))) isAc(kart, true);
  for (const { id, sonuc } of biten) {
    // Yazılamayan konu kaybolmasın: boşsa yazı alanına geri döner.
    if (!sonuc.ok && sonuc.konu && !$("konu").value.trim()) taslak(($("konu").value = sonuc.konu));
    // Hazır senaryo birkaç saniyede gelir, kartı açılır; dakikalar sonra biten, kullanıcının baktığı yeri kapatmaz.
    const hemen = !acikCekmece && baslatilan.has(id) && yeniIstendi();
    if (sonuc.ok && sonuc.id && hemen) isAc(sonuc.id, true);
  }
}

let haberSayaci;
function haber(metin, iyi = true) {
  if (!metin) return;
  const el = $("haber");
  el.textContent = String(metin).slice(0, 320);
  el.classList.toggle("kotu", !iyi);
  if (el.matches(":popover-open")) el.hidePopover(); // açık çekmecenin üstünde kalması için yeniden en öne alınır
  el.showPopover();
  requestAnimationFrame(() => el.classList.add("acik"));
  clearTimeout(haberSayaci);
  haberSayaci = setTimeout(() => {
    el.classList.remove("acik");
    setTimeout(() => el.matches(":popover-open") && !el.classList.contains("acik") && el.hidePopover(), 300);
  }, iyi ? 4200 : 8000);
}

function sor(baslik, metin, evet, tehlikeli = false) {
  const d = $("soru");
  d.setAttribute("aria-label", baslik);
  return new Promise((coz) => {
    const bitir = (v) => {
      d.close();
      coz(v);
    };
    d.replaceChildren(
      h("h2", null, baslik),
      h("p", null, metin),
      h(".dugmeler", null, h(`button.dugme${tehlikeli ? ".kirmizi" : ""}`, { onclick: () => bitir(true) }, evet), h("button.dugme.sade", { onclick: () => bitir(false) }, "Vazgeç"))
    );
    d.oncancel = () => coz(false);
    d.showModal();
  });
}

/** Düğmeyi iş bitene kadar kilitler: çift dokunma iki iş başlatmasın. */
async function calis(dugme, is) {
  if (dugme?.disabled) return null;
  if (dugme) {
    dugme.disabled = true;
    dugme.classList.add("bekliyor");
  }
  try {
    return await is();
  } finally {
    if (dugme) {
      dugme.disabled = false;
      dugme.classList.remove("bekliyor");
    }
  }
}
/** Komutu çalıştırır, sonucu bildirir, ekranı tazeler. tamam: başarı mesajı (boşsa botun kendi cevabı). */
const komut = (dugme, metin, tamam) =>
  calis(dugme, async () => {
    const r = await api("komut", { komut: metin });
    haber(r.ok && !r.yazim ? tamam || r.mesaj : r.mesaj, r.ok);
    await tazele();
    return r;
  });
const videoKomutu = async (dugme, metin, tamam) => {
  const r = await komut(dugme, metin, tamam);
  if (r?.ok) await kanalTazele();
  return r;
};

// ───────── Durum ─────────
let D = null;
let K = null;
let DZ = null; // diziler, oylar ve film
let dizilerZamani = 0;
let filmGun = 7;
let kanalZamani = 0;
let zamanlayici;
const sekme = () => { const x = location.hash.slice(1); return ["studyo", "kuyruk", "diziler", "videolar", "rakamlar", "araclar", "ayarlar"].includes(x) ? x : "studyo"; };

/** Yalnız son istenen yanıt ekrana yazılır: bir komuttan önce yola çıkmış eski yanıt geç gelirse null döner. */
const sonIstek = {};
async function sonYanit(uc) {
  const ad = uc.split("?")[0];
  const no = (sonIstek[ad] = (sonIstek[ad] || 0) + 1);
  const r = await api(uc);
  return no === sonIstek[ad] ? r : null;
}

async function tazele() {
  clearTimeout(zamanlayici);
  const r = await sonYanit("durum");
  if (!r) return;
  if (r.ok) {
    D = r;
    ciz();
    yazimBitti();
  } else if (!D) {
    govde.classList.remove("yukleniyor");
    $("bolum").replaceChildren(h(".bolum", null, h(".bos", null, h("strong", null, "Durum okunamadı"), r.mesaj, h("br"), h("button.dugme", { onclick: (e) => calis(e.currentTarget, tazele) }, "Tekrar dene"))));
  } else haber(r.mesaj, false);
  if (!document.hidden) zamanlayici = setTimeout(tazele, yeniIstendi() ? 3000 : D?.uretim || D?.fabrikaYaziyor || D?.yazimlar.some((y) => !y.sonuc) ? 15000 : 60000);
}
async function kanalTazele() {
  kanalZamani = Date.now();
  const r = await sonYanit("kanal");
  if (!r) return;
  if (r.ok) K = r;
  else K ||= { kanal: null, videolar: [] };
  if (D) ciz();
}

async function dizilerTazele() {
  dizilerZamani = Date.now();
  const r = await sonYanit(`diziler?id=${filmGun}`);
  if (!r) return;
  if (r.ok) DZ = r;
  else {
    DZ ||= { hata: r.mesaj };
    haber(r.mesaj, false);
  }
  if (D) ciz();
}

// ───────── Stüdyo ─────────
const secili = { tur: "tek", tarz: "" };
/** Perdenin üç işi. enAz: hikâyenin sığdığı en kısa süre (dizi.js, etkilesim.js EN_AZ_SURE). */
const TURLER = {
  tek: { ad: "Tek video", enAz: 5, ekle: "Senaryoyu yaz, kuyruğa ekle", rastgele: "Rastgele, sen karar ver", ornek: "Konuyu yaz: fırtınada kaybolan yavru tilki, annesinin sesini takip ederek donmuş gölü geçiyor…" },
  dizi: { ad: "Yeni dizi", enAz: 10, ekle: "İlk bölümü yaz", rastgele: "Kahramanı sen bul", not: "Aynı kahraman, aynı anlatıcı. Her bölüm öncekini hatırlar.", ornek: "Kahramanı ve hikâyeyi anlat: denizden korkan küçük bir korsan, dedesinin haritasını buluyor…" },
  secim: { ad: "İzleyici seçsin", enAz: 15, ekle: "İki yollu hikâyeyi yaz", rastgele: "Hikâyeyi sen bul", not: "Video “A mı, B mi?” diye biter. Yorumlarda en çok istenen yol sonraki bölüm olur.", ornek: "Kahramanı iki yol arasında bırak: dağcı fırtınada ışık görüyor, gitsin mi, beklesin mi…" },
};
const taslak = (v) => {
  try {
    if (v === undefined) return localStorage.getItem("taslak") || "";
    v ? localStorage.setItem("taslak", v) : localStorage.removeItem("taslak");
  } catch { /* depolama kapalıysa taslak saklanmaz */ }
  return "";
};
function secim(ad, secenekler, deger, sec, kapali) {
  const el = h(".secim", { role: "group", "aria-label": ad }, secenekler.map(([v, yazi]) => h("button", { type: "button", "aria-pressed": String(v === deger), "data-v": v, disabled: kapali?.(v), onclick: (e) => {
    for (const b of el.children) b.setAttribute("aria-pressed", String(b === e.currentTarget));
    sec(v, e.currentTarget);
  } }, yazi)));
  return el;
}

/** Seçeneklerin altında seçilenin ne yaptığı yazar. */
function kurguSec(deger, sec) {
  const ne = h("p.metin");
  const yazdir = (v) => { const s = D.secenek.kurgu.find((x) => x.id === v).ne; ne.textContent = `${s[0].toLocaleUpperCase("tr")}${s.slice(1)}.`; };
  yazdir(deger);
  return h(".kurgu", null, secim("Kurgu", D.secenek.kurgu.map((x) => [x.id, x.ad]), deger, (v, d) => { yazdir(v); sec(v, d.textContent); }), ne);
}

/** Altyazı stilini örneğiyle seçtirir; örnek kareler altyazi.jpg içindedir. */
function altyaziSec(deger, sec) {
  const el = h(".yazilar", { role: "group", "aria-label": "Altyazı stili" }, D.secenek.altyazi.map((x) => h("button", { type: "button", title: x.ne, "aria-pressed": String(x.id === deger), onclick: (e) => {
    for (const b of el.children) b.setAttribute("aria-pressed", String(b === e.currentTarget));
    sec(x.id, x.ad);
  } }, h(`span.yazi-ornek.y-${x.id}`, { "aria-hidden": "true" }), h("strong", null, x.ad), h("span", null, x.ne))));
  return el;
}

const acilir = (ad, secenekler, deger, sec) => h("select.liste", { "aria-label": ad, onchange: (e) => sec(e.target.value) }, secenekler.map((x) => h("option", { value: x.id, selected: x.id === deger }, x.yazi || x.ad)));

/** Anlatıcı seçimi; "Dinle" seçili sesin kaydını çalar. */
let calan = null;
function anlaticiSec(deger, sec) {
  let secilen = deger;
  const dinle = h("button.dugme.sade.kucuk", { type: "button", onclick: () => {
    const sustur = calan && !calan.paused;
    calan?.pause();
    if (sustur) return;
    calan = new Audio(`ses/${secilen}.mp3`);
    calan.onplay = () => (dinle.textContent = "Durdur");
    calan.onpause = calan.onended = () => (dinle.textContent = "Dinle");
    calan.play().catch(() => haber("Ses çalınamadı.", false));
  } }, "Dinle");
  const goster = () => (dinle.hidden = !D.secenek.anlatici.some((x) => x.id === secilen && x.id !== "oto"));
  goster();
  const liste = D.secenek.anlatici.map((x) => ({ id: x.id, yazi: `${x.ad}: ${x.ne}` }));
  return h(".anlatici", null, acilir("Anlatıcı", liste, deger, (v) => { calan?.pause(); secilen = v; goster(); sec(v); }), dinle);
}

let perdeAyari = {};
/** Ayar Telegram'dan değiştiyse perde de değişir; burada seçilip henüz kullanılmayan ayar ve yazılan konu korunur. */
function perdeKur(zorla) {
  if ($("perde")?.classList.contains("mesgul")) return; // senaryo yazılıyor
  const degisen = Object.keys(D.wiz).filter((k) => D.wiz[k] !== perdeAyari[k]);
  if ($("perde") && !zorla && degisen.every((k) => D.wiz[k] === secili[k])) return void (perdeAyari = D.wiz);
  for (const k of degisen) secili[k] = D.wiz[k];
  perdeAyari = D.wiz;
  const t = TURLER[secili.tur];
  const odakta = document.activeElement?.id === "konu";
  const alan = h("textarea", { id: "konu", "aria-label": "Video konusu", maxlength: secili.tur === "tek" ? 1500 : 1200, placeholder: t.ornek, value: $("konu")?.value ?? taslak() });
  const ekle = h("button.dugme", { type: "button" }, t.ekle);
  const rastgele = h("button.dugme.sade", { type: "button" }, t.rastgele);
  const sure = Math.max(t.enAz, secili.sure);
  const perde = h("form.perde", { id: "perde" },
    h(".turler", { role: "group", "aria-label": "Ne çekilsin" }, Object.entries(TURLER).map(([k, x]) => h("button", { type: "button", "aria-pressed": String(k === secili.tur), onclick: () => { secili.tur = k; perdeKur(true); $("perde").querySelector(".turler [aria-pressed=true]").focus(); } }, x.ad))),
    alan,
    t.not ? h("p.perde-not", null, t.not) : null,
    h(".perde-ayar", null,
      secim("Biçim", [["short", "Dikey"], ["video", "Yatay"]], secili.yayin, (v) => (secili.yayin = v)),
      secim("Süre", D.secenek.sure.map((x, i, d) => [x.id, i === d.length - 1 ? x.ad : x.id]), sure, (v) => (secili.sure = v), (v) => v < t.enAz),
      secim("Kalite", [["720p60", "720p"], ["1080p60", "1080p"], ["4K60", "4K"]], secili.res, (v) => (secili.res = v)),
      h(".perde-listeler", null,
        secili.tur === "tek" ? acilir("Tarz", [{ id: "", ad: "Tarz: AI seçer" }, ...D.tarzlar], secili.tarz, (v) => (secili.tarz = v)) : null,
        [["anlatici", "Anlatıcı"], ["altyazi", "Altyazı"], ["kurgu", "Kurgu"]].filter(([k]) => D.secenek[k]).map(([k, ad]) => acilir(ad, D.secenek[k].map((x) => ({ id: x.id, yazi: `${ad}: ${x.ad}` })), secili[k], (v) => (secili[k] = v))))),
    h(".perde-son", null, ekle, rastgele)
  );
  const uret = (dugme, ek, bekleme) =>
    calis(dugme, async () => {
      const yazi = dugme.textContent;
      const diger = dugme === ekle ? rastgele : ekle;
      diger.disabled = true;
      dugme.textContent = bekleme;
      perde.classList.add("mesgul");
      const r = await yaz({ ...secili, ...ek });
      perde.classList.remove("mesgul");
      dugme.textContent = yazi;
      diger.disabled = false;
      if (r.ok && !ek.rastgele) taslak((alan.value = ""));
      // Rastgele bulunan konu kaybolmasın: yazı alanına düşer, tek dokunuşla yeniden denenir.
      if (!r.ok && r.konu && !alan.value.trim()) taslak((alan.value = r.konu));
    });
  perde.addEventListener("submit", (e) => e.preventDefault());
  const konudan = () => {
    if (alan.value.trim()) return uret(ekle, { konu: alan.value }, "Gönderiliyor…");
    haber(`Önce konuyu yaz ya da “${t.rastgele}” düğmesine dokun.`, false);
    alan.focus();
  };
  ekle.addEventListener("click", konudan);
  alan.addEventListener("input", () => taslak(alan.value));
  alan.addEventListener("keydown", (e) => e.key === "Enter" && (e.ctrlKey || e.metaKey) && konudan());
  rastgele.addEventListener("click", () => uret(rastgele, { rastgele: true }, "Gönderiliyor…"));
  $("perde-yeri").replaceChildren(perde);
  if (odakta) alan.focus();
}

/** Senaryo yazdırır. Yazara ulaşılamadıysa iş hemen yazılmıştır: sonucu bildirir ve yeni işi açar. */
async function yaz(veri) {
  const r = await api("yeni", veri);
  if (!r.ok) {
    haber(r.mesaj, false);
    return r;
  }
  haber(sonucYazisi(r));
  dizilerZamani = 0;
  await tazele();
  if (!r.yazim) await isAc(r.id, true);
  return r;
}

// Gündem fikirleri sekme kapanana kadar saklanır: her bakış yapay zekâ hakkı harcar.
let gundem = null;
try {
  gundem = JSON.parse(sessionStorage.getItem("gundem"));
} catch { /* depolama kapalı */ }
const gundemeBak = (dugme) =>
  calis(dugme, async () => {
    haber("Bugünün gündemi okunuyor, yarım dakika sürebilir.");
    const r = await api("gundem");
    if (!r.ok) return haber(r.mesaj, false);
    gundem = r;
    try {
      sessionStorage.setItem("gundem", JSON.stringify(r));
    } catch { /* aynı */ }
    haber("Fikirler hazır, en güçlüsü başta.");
    ciz();
  });
function gundemBolumu() {
  const bak = (yazi) => h("button.dugme.sade.kucuk", { onclick: (e) => gundemeBak(e.currentTarget) }, yazi);
  return h("section", null,
    h(".bolum-bas", null, h("div", null, h("h2.orta", null, "Bugünün gündemi"), h("p", null, gundem ? `Kaynak: ${gundem.kaynak}. Fikirler özgün, gerçek kişi ve marka geçmez.` : "Türkiye'de bugün konuşulanlardan özgün video fikirleri çıkarır.")), bak(gundem ? "Başka fikirler" : "Fikirleri getir")),
    gundem ? h("ol.isler", null, gundem.fikirler.map((f, i) => h("li.is", null,
      h("span.is-no", null, i + 1),
      h(".fikir", null, h("p", null, f.fikir), h("span", null, [f.gundem, f.bag].filter(Boolean).join(": "))),
      h(".oklar", null, h("button.dugme.sade.kucuk", { onclick: (e) => calis(e.currentTarget, async () => {
        await yaz({ ...secili, tur: "tek", konu: f.fikir, tarz: f.tarz });
      }) }, "Bunu yaz"))))) : null);
}

function sahneCiz() {
  const u = D.uretim;
  govde.classList.toggle("uretiyor", Boolean(u));
  $("manset").textContent = u ? "Çekim sürüyor" : "Bugün ne çekiyoruz?";
  $("alt-manset").textContent = u ? `${u.baslik}. ${u.asama || ""}` : D.pod?.liste.some((p) => p.uretim) ? "Pod açık, sıradaki işi bekliyor. İş gelmezse kendini kapatır." : "Konuyu sen yaz ya da her şeye yapay zekâ karar versin. Pod, sen başlatmadan açılmaz.";
  const n = D.kuyruk.length;
  $("sayac-sayi").replaceChildren(String(u ? u.yuzde : n), u ? h("small", null, "%") : "");
  $("sayac-yazi").textContent = u ? "tamamlandı" : n ? "iş sırada" : "kuyruk boş";
  $("sayac").setAttribute("aria-label", u ? `Üretim yüzde ${u.yuzde}` : `Kuyrukta ${n} iş`);
  $("sayac").querySelector(".sayac-supurme").style.setProperty("--aci", `${u ? u.yuzde * 3.6 : Math.min(n, 30) * 12}deg`);
  perdeKur();
  document.title = u ? `%${u.yuzde} ${u.baslik}` : "Mert Engine";
}

const toplamTahmin = () => {
  const t = D.kuyruk.map((k) => k.tahmin).filter(Boolean);
  return t.length ? `Yaklaşık ${Math.round(topla(t, (x) => x.dk))} dk, ${para(topla(t, (x) => x.usd))}.` : "";
};
/** Yazılan senaryolar: Stüdyo ve Kuyruk'un başında durur. */
const yazilanlar = () =>
  suren().map((y) => h(".baslat.yaziliyor", { role: "status" }, h("div", null, h("strong", null, y.ad),
    h("span", null, y.cizim ? "Sahneleri çiziliyor, bir dakika kadar sürer. Pod açılmaz, ücret yazmaz." : `${y.is ? "Yeniden yazılıyor, bitene kadar eskisi durur" : "Senaryo özenle yazılıyor"}. ${y.dk ? `${y.dk} dakika oldu, genelde` : "Genelde"} 3-7 dakika sürer.`))));
function baslatKarti() {
  if (D.podBekliyor) return h(".baslat", { role: "status" },
    h("div", null, h("strong", null, `Boş ${D.kart || "kart"} bekleniyor`), h("span", null, `Üretim ${once(D.podBekliyor)} istendi, işlerin kuyrukta duruyor. 15 dakikada bir denenir, kart boşalınca kendiliğinden başlar ve Telegram'a yazılır.`)),
    h("button.dugme.sade", { onclick: (e) => komut(e.currentTarget, "/uret_baslat birak", "Beklemeyi bıraktım, işlerin kuyrukta duruyor.") }, "Beklemeyi bırak"));
  if (D.denemeDisi) return h(".baslat", { role: "status" },
    h("div", null, h("strong", null, "Deneme videosu üretiliyor"), h("span", null, `Senin ${D.denemeDisi} işin bekliyor, deneme ona dokunmaz. İstersen açık pod onu da üretir.`)),
    h("button.dugme", { onclick: (e) => komut(e.currentTarget, "/uret_baslat") }, "Benimkileri de üret"));
  const n = D.kuyruk.length;
  if (!n || D.uretim) return null;
  const ureten = D.pod?.liste.some((p) => p.uretim);
  return h(".baslat", null,
    h("div", null, h("strong", null, `${n} iş çekime hazır`), h("span", null, `${toplamTahmin()} ${ureten ? "Pod zaten açık." : "Kuyruk bitince pod kendini kapatır."}`)),
    h("button.dugme", { onclick: async (e) => {
      const d = e.currentTarget;
      if (await sor("Pod açılsın mı?", `Bakiyen: ${D.pod ? para(D.pod.bakiye) : "okunamadı"}. Pod açık kaldığı sürece saatlik ücret yazar. ${toplamTahmin()}`, "Podu aç ve üret")) komut(d, "/uret_baslat");
    } }, "Podu aç ve üret")
  );
}

const yedekResim = (id) => `https://i.ytimg.com/vi/${id}/hqdefault.jpg`;
/** Kapak: YouTube kapağı olmayan (henüz işlenen) videoda yer tutucu gri resim gelir, o zaman başlık yazılır. */
// Short, youtu.be adresiyle yatay oynatıcıda açılır.
const izleAdresi = (v) => (v.yatay ? `https://youtu.be/${v.videoId}` : `https://www.youtube.com/shorts/${v.videoId}`);

function kapak(sinif, { videoId, resim, baslik, tarz, yatay, no }) {
  const yazili = () => [no ? h("b", { "aria-hidden": "true" }, no) : null, h("i", null, baslik)];
  const el = h(sinif, { "--t1": TONLAR[tarz] || "#4a3218" });
  if (!videoId) {
    el.classList.add("yazili");
    el.append(...yazili().filter(Boolean));
    return el;
  }
  const kaynaklar = [!yatay && `https://i.ytimg.com/vi/${videoId}/oar2.jpg`, resim, yedekResim(videoId)].filter(Boolean);
  const img = h("img", { alt: "", loading: "lazy" });
  const sonraki = () => {
    const k = kaynaklar.shift();
    if (k) return void (img.src = k);
    img.remove();
    el.classList.add("yazili");
    el.append(...yazili().filter(Boolean));
  };
  img.addEventListener("error", sonraki);
  img.addEventListener("load", () => img.naturalWidth <= 120 && sonraki());
  el.append(img);
  sonraki();
  return el;
}

/** YouTube videoları ile üretim kayıtlarının tek listesi. */
function videolar() {
  const kayit = new Map(D.gecmis.filter((k) => k.videoId).map((k) => [k.videoId, k]));
  const yt = (K?.videolar || []).map((v) => ({ ...v, kayit: kayit.get(v.id), videoId: v.id }));
  const varolan = new Set(yt.map((v) => v.id));
  const digerleri = D.gecmis.filter((k) => !k.videoId || !varolan.has(k.videoId)).map((k) => ({ id: k.videoId || k.id, videoId: k.videoId, baslik: k.baslik, ts: k.ts, kayit: k, gizlilik: k.durum === "yayinda" ? "public" : "private" }));
  return [...yt, ...digerleri].sort((a, b) => b.ts - a.ts).map((v) => ({
    ...v,
    yatay: v.kayit?.tur === "video",
    durum: v.gizlilik === "public" ? "yayinda" : ["hata", "yuklenemedi", "onay", "silindi"].includes(v.kayit?.durum) ? v.kayit.durum : "gizli",
    plan: D.plan.find((p) => p.videoId === v.videoId)?.ts,
  }));
}
const DURUM_ADI = { yayinda: "Yayında", onay: "Onay bekliyor", gizli: "Gizli", hata: "Üretilemedi", yuklenemedi: "Yüklenemedi", silindi: "YouTube'dan silinmiş" };

function seritKaresi(k, i) {
  const canli = D.uretim?.id === k.id;
  return h(`button.kare${k.yayin === "video" ? ".yatay" : ""}`, { onclick: () => isAc(k.id) },
    h("span.kare-kod", null, h("span", null, canli ? `%${D.uretim.yuzde}` : `Sıra ${i + 1}`), h("span", null, `${sureYaz(Number(k.sure))}, ${kalite(k.res)}`)),
    kapak(".kare-ic", { baslik: k.baslik, tarz: k.tarz, no: i + 1 }),
    h("span.kare-alt", null, canli ? "Şu an çekiliyor" : isTuru(k) || bicimAdi(k.yayin))
  );
}
const videoKaresi = (v) =>
  h(`button.kare${v.yatay ? ".yatay" : ""}`, { onclick: () => videoAc(v.id) },
    h("span.kare-kod", null, h("span", null, v.plan ? "Zamanlandı" : DURUM_ADI[v.durum]), h("span", null, gunAdi(gun(v.ts)))),
    kapak(".kare-ic", v),
    h("span.kare-alt", null, h("span.kare-ad", null, v.baslik), v.izlenme === undefined ? null : `${kisaSay(v.izlenme)} izlenme`)
  );

function jenerik() {
  const bugun = D.gecmis.filter((k) => gun(k.ts) === gun(Date.now()));
  const iyi = bugun.filter((k) => k.durum !== "hata").length;
  const hucre = (ad, deger, alt) => h("div", null, h("dt", null, ad), h("dd", null, deger), h("dd", null, alt));
  const dun = D.gunluk.find((x) => x.gun === gun(Date.now() - 86400000));
  const fark = K?.kanal && dun ? K.kanal.abone - dun.abone : null;
  return h("dl.jenerik", null,
    D.pod ? hucre("Bakiye", para(D.pod.bakiye), D.ort?.usd && D.pod.bakiye !== null ? `yaklaşık ${Math.floor(D.pod.bakiye / D.ort.usd)} videoya yeter` : "RunPod hesabı") : hucre("Bakiye", "?", "RunPod yanıt vermiyor"),
    hucre("Bugün üretilen", say(iyi), bugun.length ? `${para(topla(bugun, (k) => k.usd))} harcandı` : "henüz üretim yok"),
    hucre("Abone", K ? (K.kanal ? kisaSay(K.kanal.abone) : "?") : "…", K && !K.kanal ? "YouTube okunamadı" : fark === null ? "YouTube kanalı" : `dünden beri ${fark >= 0 ? "+" : ""}${say(fark)}`),
    hucre("İzlenme", K ? (K.kanal ? kisaSay(K.kanal.izlenme) : "?") : "…", K?.kanal ? `${say(K.kanal.video)} videoda` : "kanal toplamı")
  );
}

function studyo() {
  const v = videolar();
  const onay = v.filter((x) => x.durum === "onay" && !x.plan);
  const son = v.filter((x) => x.videoId).slice(0, 12);
  return [
    yazilanlar(),
    baslatKarti(),
    onay.length ? h(".baslat", null, h("div", null, h("strong", null, `${onay.length} video onayını bekliyor`), h("span", null, "İzle, beğenirsen herkese aç.")), h("button.dugme", { onclick: () => { suzgec = "onay"; location.hash = "videolar"; } }, "Onay bekleyenleri aç")) : null,
    D.kuyruk.length ? h("section", null, h(".bolum-bas", null, h("h2.orta", null, "Sıradaki çekimler"), h("a.dugme.sade.kucuk", { href: "#kuyruk" }, "Kuyruğu düzenle")), h(".serit", null, D.kuyruk.map(seritKaresi))) : null,
    jenerik(),
    gundemBolumu(),
    son.length ? h("section", null, h(".bolum-bas", null, h("h2.orta", null, "Son videolar"), h("a.dugme.sade.kucuk", { href: "#videolar" }, "Hepsini gör")), h(".serit", null, son.map(videoKaresi))) : null,
  ];
}

// ───────── Kuyruk ─────────
const isTuru = (k) => (k.film ? `Film, ${k.film} bölüm` : k.dizi ? `${k.dizi.ad}, ${k.dizi.bolum}. bölüm` : k.secim ? `İzleyici seçiyor, ${k.secim}. bölüm` : "");
function kuyruk() {
  const n = D.kuyruk.length;
  const satir = (k, i) => {
    const canli = D.uretim?.id === k.id;
    const tasi = (yon) => (e) => komut(e.currentTarget, `/is_tasi ${k.id} ${yon}`, "Sıra değişti.");
    return h(`li.is${canli ? ".canli" : ""}`, null,
      h("span.is-no", null, i + 1),
      h("button.is-ac", { onclick: () => isAc(k.id) }, h("strong", null, k.baslik),
        h("span", null, canli ? D.uretim.asama : [isTuru(k), bicimAdi(k.yayin), sureYaz(Number(k.sure)), kalite(k.res), D.tarzlar.find((t) => t.id === k.tarz)?.ad, k.tahmin && `~${Math.round(k.tahmin.dk)} dk`].filter(Boolean).join(", ")),
        canli ? h(".cubuk", { "--y": `${D.uretim.yuzde}%` }, h("i")) : null),
      h(".oklar", null,
        i > 1 ? h("button.ok", { title: "En başa al", "aria-label": "En başa al", onclick: tasi("bas") }, "⇈") : null,
        h("button.ok", { title: "Yukarı", "aria-label": "Yukarı taşı", disabled: i === 0, onclick: tasi("yukari") }, "↑"),
        h("button.ok", { title: "Aşağı", "aria-label": "Aşağı taşı", disabled: i === n - 1, onclick: tasi("asagi") }, "↓"))
    );
  };
  return [
    h("section", null,
      h(".bolum-bas", null, h("h2", null, "Kuyruk"), n ? h("p", null, `${n} iş var. ${toplamTahmin()} Başlığa dokununca senaryoyu okuyup değiştirebilirsin.`) : null),
      yazilanlar(),
      n ? h("ol.isler", null, D.kuyruk.map(satir)) : h(".bos", null, h("strong", null, "Çekilecek iş yok"), "Stüdyoda konuyu yaz ya da kararı yapay zekâya bırak; senaryo birkaç dakikada burada olur.", h("br"), h("a.dugme", { href: "#studyo" }, "Yeni video"))),
    baslatKarti(),
    n && !D.uretim ? h("button.dugme.kirmizi", { onclick: async (e) => { const d = e.currentTarget; if (await sor("Kuyruk boşaltılsın mı?", `${n} işin senaryosu silinir, geri gelmez.`, "Hepsini sil", true)) komut(d, "/uret_temizle evet"); } }, "Kuyruğu boşalt") : null,
  ];
}

// ───────── Çekmece ─────────
let acikCekmece = "";
function cekmece(anahtar, baslik, bilgi, ...icerik) {
  const d = $("cekmece");
  acikCekmece = anahtar;
  d.setAttribute("aria-label", baslik);
  d.replaceChildren(h(".cekmece-ic", null, h(".cekmece-bas", null, h("h2", null, baslik), h("button.kapat", { "aria-label": "Kapat", onclick: () => d.close() }, "✕")), bilgi ? h("p.bilgi", null, bilgi) : null, icerik));
  if (!d.open) d.showModal();
  d.scrollTop = 0;
}
$("cekmece").addEventListener("click", (e) => e.target === e.currentTarget && e.currentTarget.close());
$("cekmece").addEventListener("close", () => { calan?.pause(); acikCekmece = ""; $("cekmece").replaceChildren(); });

function alanFormu(ad, alan, id, deger, sinir, bitince) {
  const kutu = h("textarea", { id: `a-${alan}`, maxlength: sinir, rows: 1, value: deger || "" });
  const sayi = h("span", null, `${(deger || "").length}/${sinir}`);
  const kaydet = h("button.dugme.sade.kucuk", { hidden: true, onclick: (e) => calis(e.currentTarget, async () => {
    const r = await api("duzenle", { alan, id, metin: kutu.value });
    haber(r.ok ? `${ad} kaydedildi.` : r.mesaj, r.ok);
    if (r.ok) { kaydet.hidden = true; await bitince(); }
  }) }, "Kaydet");
  kutu.addEventListener("input", () => {
    sayi.textContent = `${kutu.value.length}/${sinir}`;
    kaydet.hidden = kutu.value.trim() === (deger || "").trim() || !kutu.value.trim();
  });
  return h(".alan", null, h("label", { for: kutu.id }, h("span", null, ad), sayi), kutu, kaydet);
}

// Sahne taslakları (onizleme.js). Resim ucu X-Site başlığı ister, <img> onu taşıyamaz: resim istenip data: adresiyle konur.
const resimler = new Map();
async function sahneResmi(img, id, n, iz) {
  const ad = `${id}:${n}:${iz}`;
  if (!resimler.has(ad)) {
    const r = await fetch(`api/kare?id=${encodeURIComponent(id)}&n=${n}`, { headers: { "X-Site": "1" } }).catch(() => null);
    const veri = r?.ok && (await r.blob().catch(() => null));
    if (!veri) return void img.replaceWith(h("p.not", null, "Resmi şu an getiremedim."));
    resimler.set(ad, await new Promise((coz) => {
      const o = new FileReader();
      o.onload = () => coz(o.result);
      o.readAsDataURL(veri);
    }));
    if (resimler.size > 30) resimler.delete(resimler.keys().next().value);
  }
  img.src = resimler.get(ad);
}
/** Kuyruktaki işin sahneleri: sözü, varsa taslak resmi, tarifi ve yalnız o sahneyi değiştiren kutu. o: önizleme bilgisi, çizilemeyen işte null. */
function sahneBolumu(k, o, mesgul) {
  const gonder = (e, uc, veri) => calis(e.currentTarget, async () => {
    const r = await api(uc, { id: k.id, ...veri });
    haber(r.mesaj, r.ok);
    await tazele();
    if (r.ok && acikCekmece === `is:${k.id}`) await isAc(k.id, true);
  });
  const degistir = (i) => {
    const kutu = h("textarea", { id: `a-sahne${i}`, rows: 1, maxlength: 1000, placeholder: "Örneğin: gece olsun, yağmur yağsın", oninput: () => { dugme.hidden = !kutu.value.trim(); } });
    const dugme = h("button.dugme.sade.kucuk", { hidden: true, onclick: (e) => gonder(e, "sahne", { n: i, iz: o.izler[i], metin: kutu.value }) }, "Yalnız bu sahneyi değiştir");
    return h("details", null, h("summary", null, "Bu sahneyi değiştir"), h(".alan", null, h("label", { for: kutu.id }, "Ne değişsin?"), kutu, dugme));
  };
  const resim = ({ n: i, iz }) => {
    const img = h(`img.taslak${k.yayin_turu === "video" ? ".yatay" : ""}`, { alt: `${i + 1}. sahnenin taslağı` });
    sahneResmi(img, k.id, i, iz);
    return img;
  };
  const kare = (i) => o?.kareler.find((x) => x.n === i);
  const adet = o?.kareler.length;
  return h("section", null, h("h3", null, "Senaryo"),
    h("ol.sahneler", null, k.seslendirmeler.map((x, i) => h("li", null, h("b", null, i + 1), h("p", null, x),
      kare(i) ? resim(kare(i)) : null,
      k.sahne_promptlari?.[i] ? h("details", null, h("summary", null, "Görüntü tarifi"), k.sahne_promptlari[i]) : null,
      o && !mesgul && k.sahne_promptlari[i] ? degistir(i) : null))),
    !o ? null : adet ? h("p.not", null, "Resimler hızlı taslak: videoda kareler daha net çizilir ve bunlardan farklı olabilir.") : null,
    !o || mesgul || (adet && !o.eksik) ? null : h(".taslak-iste", null, h("button.dugme.kucuk", { onclick: (e) => gonder(e, "onizle") }, adet ? "Eksik sahneleri yeniden çiz" : "Sahneleri gör"), h("p.not", null, "Ücretsizdir, pod açılmaz. Resimler Telegram'a da gelir.")));
}

const sesAdi = (id) => id && `anlatıcı: ${D.secenek.anlatici.find((x) => x.id === id)?.ad || id}`;
async function isAc(id, sessiz) {
  const r = await api(`is?id=${encodeURIComponent(id)}`);
  if (!r.ok) return void (sessiz || haber(r.mesaj, false));
  const k = r.is;
  const canli = D.uretim?.id === k.id;
  const kilitli = canli || k.hazir_video;
  const sabit = kilitli || k.bolumler; // film hazır bölümlerden birleşir
  const suruyor = suren().find((y) => y.is === k.id);
  const yaziliyor = suruyor && !suruyor.cizim;
  const istek = h("textarea", { id: "a-istek", rows: 1, maxlength: 500, placeholder: "Örneğin: daha komik olsun, finalde robot dans etsin" });
  const yenile = (e) => calis(e.currentTarget, async () => {
    const y = istek.value.trim() ? await api("duzenle", { alan: "istek", id: k.id, metin: istek.value }) : await api("komut", { komut: `/uret_yenile ${k.id}` });
    haber(y.ok && !y.yazim ? "Senaryo yenilendi." : y.mesaj, y.ok);
    await tazele();
    if (acikCekmece === `is:${id}`) isAc(id);
  });
  const yer = sessiz && acikCekmece === `is:${id}` ? $("cekmece").scrollTop : 0; // kart yenilenirken bakılan sahne kaymasın
  cekmece(`is:${id}`, k.baslik || k.konu, [bicimAdi(k.yayin_turu), sureYaz(Number(k.sure) || 15), kalite(k.cozunurluk), D.tarzlar.find((t) => t.id === k.tarz)?.ad, sesAdi(k.anlatici)].filter(Boolean).join(", "),
    canli ? h("p", null, "Bu video şu an çekiliyor, değiştirilemez.") : null,
    k.dizi ? h("p", null, `${k.dizi.ad} dizisinin ${k.dizi.bolum}. bölümü.`) : null,
    h("p.metin", null, k.konu),
    k.kusurlar?.length && !kilitli ? h("p.uyari", null, `Senaryo denetiminde kalan: ${k.kusurlar.join(", ")}. Yeniden yazdırabilirsin.`) : null,
    k.bolumler ? h("section", null, h("h3", null, "Filmin bölümleri"), h("ol.sahneler", null, k.bolumler.map((b, i) => h("li", null, h("b", null, i + 1), h("p", null, b.baslik))))) : null,
    k.seslendirmeler?.length ? sahneBolumu(k, r.onizleme, suruyor) : null,
    suruyor?.cizim ? h("p", { role: "status", "data-suruyor": true }, "Sahneler çiziliyor, bitince burada görünür.") : null,
    k.secim ? h("section", null, h("h3", null, "İzleyici seçecek"), yollar(k.secim)) : null,
    sabit || suruyor?.cizim ? null : yaziliyor ? h("p", { "data-suruyor": true }, "Bu senaryo şu an özenle yeniden yazılıyor, bitince burada değişir.") : h("section", null, h("h3", null, "Beğenmedin mi?"), h(".alan", null, h("label", { for: "a-istek" }, "Ne değişsin? Boş bırakırsan baştan yazılır."), istek, h("button.dugme.kucuk", { onclick: yenile }, "Senaryoyu yeniden yaz"))),
    sabit || k.dizi || k.secim ? null : h("section", null, h("h3", null, "Anlatıcı"), anlaticiSec(k.anlatici || "oto", (v) => komut(null, `/is_anlatici ${k.id} ${v}`, `Anlatıcı: ${D.secenek.anlatici.find((x) => x.id === v).ad}.`))),
    sabit || !D.secenek.kurgu || !k.kurgu || !(k.kurgu === "sinema" || k.ara_cekimler?.length) ? null : h("section", null, h("h3", null, "Kurgu"), kurguSec(k.kurgu, (v, ad) => komut(null, `/is_kurgu ${k.id} ${v}`, `Kurgu: ${ad}.`))),
    sabit ? null : h("section", null, h("h3", null, "Altyazı"), altyaziSec(k.altyazi || "oto", (v, ad) => komut(null, `/is_altyazi ${k.id} ${v}`, `Altyazı ${ad} oldu.`))),
    sabit ? null : h("section", null, h("h3", null, "Kalite"), secim("Kalite", [["720p60", "720p"], ["1080p60", "1080p"], ["4K60", "4K"]], k.cozunurluk || "720p60", (v) => komut(null, `/is_kalite ${k.id} ${v}`, `Kalite ${kalite(v)} oldu.`))),
    kilitli ? null : h("section", null, h("h3", null, "YouTube metinleri"), alanFormu("Kapak yazısı (2-4 kelime)", "kapak", k.id, k.kapak, 40, tazele), h("br"), alanFormu("Başlık", "baslik", k.id, k.baslik, 100, tazele), h("br"), alanFormu("Açıklama", "aciklama", k.id, k.aciklama, 3000, tazele), h("br"), alanFormu("İlk yorum", "yorum", k.id, k.ilk_yorum, 500, tazele)),
    canli ? null : h(".dugmeler", null, h("button.dugme.kirmizi", { onclick: async (e) => {
      const d = e.currentTarget;
      if (!(await sor("Bu iş silinsin mi?", "Senaryosu kuyruktan kalkar, geri gelmez.", "Sil", true))) return;
      if ((await komut(d, `/uret_sil ${k.id}`, "Kuyruktan silindi."))?.ok) $("cekmece").close();
    } }, "Kuyruktan sil"))
  );
  $("cekmece").scrollTop = yer;
}

const YAYIN_MODU = {
  auto: { ad: "Hemen yayınla", ne: "Üretim bitince YouTube'da hemen herkese açılır.", oldu: "Biten videolar hemen yayınlanacak." },
  takvim: { ad: "Takvimle", ne: "Gizli yüklenir, seçtiğin saatlerin ilk boşunda kendiliğinden herkese açılır.", oldu: "Biten videolar takvimdeki sıradaki saatte yayınlanacak." },
  manuel: { ad: "Onayımı bekle", ne: "YouTube'a gizli yüklenir, sen onaylayınca açılır.", oldu: "Biten videolar onayını bekleyecek." },
};

/** Şimdiden sonraki ilk 6 yayın saati, İstanbul (yıl boyu UTC+3). */
function yayinSaatleri() {
  const gece = Date.parse(`${gun(Date.now())}T00:00:00+03:00`);
  return [0, 1, 2].flatMap((g) => [9, 12, 18, 21].map((x) => gece + (g * 24 + x) * 3600000)).filter((t) => t > Date.now() + 300000).slice(0, 6);
}

async function videoAc(id) {
  const v = videolar().find((x) => x.id === id);
  if (!v) return haber("Bu video listede yok.", false);
  const k = v.kayit;
  const ek = k ? await api(`kayit?id=${encodeURIComponent(k.id)}`) : {};
  const yeniden = async () => { if (acikCekmece === `video:${id}`) await videoAc(id); };
  const dene = (metin, tamam) => async (e) => { if ((await videoKomutu(e.currentTarget, metin, tamam))?.ok) await yeniden(); };
  const oynat = v.videoId && h(`button.oynat${v.yatay ? "" : ".dikey"}`, { "aria-label": "Videoyu oynat", onclick: (e) => {
    if (v.gizlilik !== "public") return window.open(izleAdresi(v), "_blank", "noopener"); // gizli video yalnız YouTube'da, kanal hesabıyla açılır
    e.currentTarget.replaceWith(h(`.oynat.acik${v.yatay ? "" : ".dikey"}`, null, h("iframe", { src: `https://www.youtube-nocookie.com/embed/${v.videoId}?autoplay=1&rel=0`, allow: "autoplay; encrypted-media; fullscreen", allowfullscreen: true, title: v.baslik })));
  } }, h("img", { alt: "", src: v.resim || yedekResim(v.videoId) }));
  cekmece(`video:${id}`, v.baslik, [DURUM_ADI[v.durum], v.ts && tarih(v.ts), k?.dk && `${k.dk} dakikada ${para(k.usd)} ile üretildi`].filter(Boolean).join(", "),
    oynat,
    v.izlenme === undefined ? null : h("dl.jenerik", null, [["İzlenme", v.izlenme], ["Beğeni", v.begeni], ["Yorum", v.yorum]].map(([a, n]) => h("div", null, h("dt", null, a), h("dd", null, kisaSay(n))))),
    v.plan ? h("p", null, `${tarih(v.plan)} için zamanlandı, kendiliğinden yayınlanacak.`) : null,
    h(".dugmeler", null,
      v.videoId && v.durum !== "yayinda" ? h("button.dugme", { onclick: async (e) => { const d = e.currentTarget; if (await sor("Herkese açılsın mı?", "Video YouTube'da herkese görünür olur ve hazırladığın ilk yorum atılır.", "Herkese aç")) dene(`/yayinla ${v.videoId}`)({ currentTarget: d }); } }, "Herkese aç") : null,
      v.videoId ? h("a.dugme.sade", { href: izleAdresi(v), target: "_blank", rel: "noopener" }, "YouTube'da aç") : null,
      ek.tekrar ? h("button.dugme", { onclick: async (e) => { const d = e.currentTarget; if (await sor("Yükleme tekrarlansın mı?", "Video hazır: pod açılır ve önce bu video yüklenir. Kuyrukta iş varsa ardından onlar üretilir.", "Podu aç ve yükle")) dene(`/yukle_tekrar ${k.id}`)({ currentTarget: d }); } }, "Yüklemeyi tekrarla") : null,
      ek.yedek ? h("button.dugme.sade", { onclick: dene(`/tekrar ${k.id}`, "Aynı senaryo kuyruğa eklendi.") }, "Aynısını yeniden çek") : null,
      ek.yedek ? h("button.dugme.sade", { onclick: dene(`/devam ${k.id}`, "Devam bölümü kuyruğa eklendi.") }, "Devamını yaz") : null),
    v.videoId && v.durum !== "yayinda" ? h("section", null, h("h3", null, "Zamanla"), h(".dugmeler", null, v.plan ? h("button.dugme.sade.kucuk", { onclick: dene(`/zamanla ${v.videoId} iptal`, "Zamanlama iptal edildi.") }, "Zamanlamayı iptal et") : yayinSaatleri().map((t) => h("button.dugme.sade.kucuk", { onclick: dene(`/zamanla ${v.videoId} ${t / 1000}`, `${tarih(t)} için zamanlandı.`) }, tarih(t))))) : null,
    v.aciklama === undefined ? null : h("section", null, h("h3", null, "YouTube metinleri"), alanFormu("Başlık", "ytbaslik", v.videoId, v.baslik, 100, kanalTazele), h("br"), alanFormu("Açıklama", "ytaciklama", v.videoId, v.aciklama, 4500, kanalTazele)),
    v.durum === "yayinda" && v.videoId ? h(".dugmeler", null, h("button.dugme.kirmizi", { onclick: async (e) => { const d = e.currentTarget; if (await sor("Video gizlensin mi?", "İzleyiciler göremez. İstediğin zaman yeniden açabilirsin.", "Gizliye al", true)) dene(`/yt_gizle ${v.videoId} evet`, "Video gizliye alındı.")({ currentTarget: d }); } }, "Gizliye al")) : null
  );
}

// ───────── Diziler ─────────
const yollar = (x, oy, kazanan) => {
  const toplam = oy ? oy.A + oy.B : 0;
  return h(".yollar", null, [["A", x.a], ["B", x.b]].map(([harf, yol]) => h(`.yol${kazanan === harf.toLowerCase() ? ".onde" : ""}`, { "--y": `${toplam ? (100 * oy[harf]) / toplam : 0}%` }, h("b", null, harf), h("span", null, yol), oy ? h("strong", null, `${say(oy[harf])} oy`) : null)));
};
const dizilerKomutu = async (dugme, metin, tamam) => {
  const r = await komut(dugme, metin, tamam);
  await dizilerTazele();
  return r;
};

function diziAc(id) {
  const d = DZ?.diziler?.find((x) => x.id === id);
  if (!d) return haber("Bu dizi artık kayıtlı değil.", false);
  const no = (d.bolumler.at(-1)?.no || 0) + 1;
  const konu = h("textarea", { id: "a-bolum", rows: 2, maxlength: 1200, placeholder: "Örneğin: kayıp haritayı bulsun" });
  cekmece(`dizi:${id}`, d.ad, [`${d.bolumler.length} bölüm`, D.tarzlar.find((t) => t.id === d.tarz)?.ad, sesAdi(d.anlatici)].filter(Boolean).join(", "),
    h("section", null, h("h3", null, `${no}. bölüm`), h(".alan", null, h("label", { for: "a-bolum" }, "Ne olsun? Boş bırakırsan hikâyeyi yapay zekâ sürdürür."), konu,
      h("button.dugme", { onclick: (e) => calis(e.currentTarget, async () => {
        if ((await yaz({ tur: "dizi", dizi: d.id, konu: konu.value })).yazim) $("cekmece").close();
      }) }, `${no}. bölümü yaz`))),
    d.bolumler.length ? h("section", null, h("h3", null, "Şimdiye kadar"), h("ol.sahneler", null, d.bolumler.map((b) => h("li", null, h("b", null, b.no), h("p", null, b.baslik, b.kuyrukta ? h("button.satir-ici", { onclick: () => isAc(b.kuyrukta) }, "kuyrukta, aç") : null), b.ozet ? h("details", null, h("summary", null, "Ne oldu?"), b.ozet) : null)))) : null,
    h("section", null, h("h3", null, "Dizinin adı"), alanFormu("Ad", "dizi", d.id, d.ad, 40, dizilerTazele)),
    h(".dugmeler", null, h("button.dugme.kirmizi", { onclick: async (e) => {
      const b = e.currentTarget;
      if (await sor("Dizi silinsin mi?", "Yalnız dizi kaydı silinir. Videoların ve kuyruktaki bölümlerin durur.", "Diziyi sil", true) && (await dizilerKomutu(b, `/dizi_sil ${d.id} evet`, "Dizi silindi."))?.ok) $("cekmece").close();
    } }, "Diziyi sil"))
  );
}

function dizilerSayfasi() {
  if (!DZ) return [h(".bolum-bas", null, h("h2", null, "Diziler")), h(".bos", null, h("strong", null, "Bölümler ve oylar geliyor…"))];
  if (DZ.hata) return [h(".bolum-bas", null, h("h2", null, "Diziler")), h(".bos", null, h("strong", null, "Diziler okunamadı"), DZ.hata, h("br"), h("button.dugme", { onclick: (e) => calis(e.currentTarget, dizilerTazele) }, "Tekrar dene"))];
  const yeni = (tur) => () => { secili.tur = tur; perdeKur(true); location.hash = "studyo"; };
  const dizi = (d) => {
    const son = d.bolumler.at(-1);
    return h("button.dizi", { onclick: () => diziAc(d.id), "--t1": TONLAR[d.tarz] || "#4a3218" },
      h("b", { "aria-hidden": "true" }, d.bolumler.length), h("strong", null, d.ad),
      h("span", null, son ? `Son bölüm: ${son.baslik}` : "Bölümü yok, ilkini yazdır."));
  };
  const devam = (x, harf) => (e) => dizilerKomutu(e.currentTarget, `/secim_devam ${x.id} ${harf}`, `${x.bolum + 1}. bölüm kuyruğa eklendi.`);
  const oylama = (x) => h("li.oylama", null,
    h("div", null, h("strong", null, x.baslik), h("p", null, !x.yayinda ? "Henüz yayında değil; yayınlanınca yorumlardaki A ve B'ler sayılır." : x.oy?.hata ? `Yorumlar okunamadı: ${x.oy.hata}` : !x.oy ? "Son 5 bölümün oyları sayılır." : x.oy.A + x.oy.B ? (x.kazanan ? "Önde olan yolun devamını yazabilirsin." : "Berabere, kararı sen ver.") : "Henüz oy yok. Beklemek istemezsen kararı sen ver.")),
    yollar(x, x.oy && !x.oy.hata ? x.oy : null, x.kazanan),
    x.yayinda ? h(".dugmeler", null, (x.kazanan ? [x.kazanan] : ["a", "b"]).map((harf) => h("button.dugme.sade.kucuk", { onclick: devam(x, harf) }, `${harf.toUpperCase()} yolunun devamını yaz`))) : null);
  const f = DZ.film;
  const secilen = f.bolumler.filter((b) => b.secili).length;
  return [
    h("section", null, h(".bolum-bas", null, h("h2", null, "Diziler"), h("p", null, "Aynı kahraman, aynı anlatıcı. Her bölüm öncekini hatırlar.")),
      DZ.diziler.length ? h(".diziler", null, DZ.diziler.map(dizi), h("button.dizi.bos-dizi", { onclick: yeni("dizi") }, h("strong", null, "Yeni dizi"), h("span", null, "Kahramanını anlat ya da bana bırak.")))
        : h(".bos", null, h("strong", null, "Henüz dizin yok"), "Bir kahraman düşün, hikâyesi bölüm bölüm sürsün. Bitmiş bir videonun devamını da Videolar'dan yazdırabilirsin.", h("br"), h("button.dugme", { onclick: yeni("dizi") }, "İlk diziyi kur"))),
    h("section", null, h(".bolum-bas", null, h("div", null, h("h2.orta", null, "İzleyici seçiyor"), h("p", null, "Video iki yolun arasında biter, yorumlar sonraki bölümü belirler.")), h("button.dugme.sade.kucuk", { onclick: yeni("secim") }, "Yeni hikâye")),
      DZ.secimler.length ? h("ul.oylamalar", null, DZ.secimler.map(oylama)) : h("p.metin", null, "Şu an oylamada bölüm yok.")),
    h("section", null, h(".bolum-bas", null, h("div", null, h("h2.orta", null, "Uzun film"), h("p", null, "Bitmiş bölümler yeniden çekilmeden tek videoda birleşir.")),
      secim("Kaç günün bölümleri", [[7, "7 gün"], [14, "14 gün"], [30, "30 gün"]], f.gun, (v) => { filmGun = v; dizilerTazele(); })),
      f.bolumler.length ? h("ul.film", null, f.bolumler.map((b) => h("li", null, h("button", { "aria-pressed": String(b.secili), disabled: b.eski, onclick: (e) => calis(e.currentTarget, async () => { const r = await api("komut", { komut: `/film_sec ${b.id} ${f.gun}` }); if (!r.ok) haber(r.mesaj, false); await dizilerTazele(); }) }, h("span.kutu", { "aria-hidden": "true" }, b.secili ? "✓" : ""), h("span", null, b.baslik), h("small", null, b.eski ? "yenisi filmde" : sureYaz(b.sn)))))) : h("p.metin", null, `Son ${f.gun} günde biten video yok.`),
      f.kuyrukta ? h("p", null, "Kuyrukta bekleyen bir film var. ", h("button.satir-ici", { onclick: () => isAc(f.kuyrukta) }, "Filmi aç"))
        : secilen >= 2 ? h(".dugmeler", null, h("button.dugme", { onclick: (e) => { haber("Filmin başlığı ve açıklaması yazılıyor."); dizilerKomutu(e.currentTarget, `/film_kur ${f.gun}`, "Film kuyruğa eklendi."); } }, `Filmi hazırla: ${secilen} bölüm, ${sureYaz(f.sn)}`))
          : f.bolumler.length ? h("p.metin", null, "Film için en az 2 bölüm seç.") : null,
      f.sigmayan ? h("p.metin", null, `${f.sigmayan} eski bölüm sığmadı: film en çok 13 dakika olabilir.`) : null),
  ];
}

// ───────── Videolar ─────────
let suzgec = "hepsi";
function videolarSayfasi() {
  const hepsi = videolar();
  const grup = { hepsi, yayinda: hepsi.filter((v) => v.durum === "yayinda"), onay: hepsi.filter((v) => v.durum === "onay"), gizli: hepsi.filter((v) => v.durum === "gizli"), sorunlu: hepsi.filter((v) => ["hata", "yuklenemedi"].includes(v.durum)) };
  const adlar = { hepsi: "Hepsi", yayinda: "Yayında", onay: "Onay bekleyen", gizli: "Gizli", sorunlu: "Sorunlu" };
  if (!grup[suzgec].length) suzgec = "hepsi";
  const afis = (v) => h("button.afis", { onclick: () => videoAc(v.id) },
    (() => {
      const el = kapak(".afis-ic", v);
      if (v.durum !== "yayinda") el.append(h(`span.etiket${v.durum === "onay" ? ".onay" : ["hata", "yuklenemedi"].includes(v.durum) ? ".hata" : ""}`, null, v.plan ? tarih(v.plan) : DURUM_ADI[v.durum]));
      return el;
    })(),
    h("span.afis-ad", null, v.baslik),
    h("span.afis-sayi", null, v.izlenme === undefined ? once(v.ts) : `${kisaSay(v.izlenme)} izlenme, ${gunAdi(gun(v.ts))}`));
  return [h("section", null,
    h(".bolum-bas", null, h("h2", null, "Videolar"), hepsi.length ? h(".suzgec", null, secim("Süzgeç", Object.keys(adlar).filter((a) => a === "hepsi" || grup[a].length).map((a) => [a, `${adlar[a]} ${grup[a].length}`]), suzgec, (v) => { suzgec = v; ciz(); })) : null),
    K && !K.kanal ? h("p.metin", null, "YouTube şu an okunamadı, yalnız üretim kayıtları görünüyor.") : null,
    hepsi.length ? h(".afisler", null, grup[suzgec].map(afis)) : h(".bos", null, h("strong", null, K ? "Henüz video yok" : "Videolar geliyor…"), K ? "İlk videon bitince burada görünür." : "")
  )];
}

// ───────── Rakamlar ─────────
let EN = 560; // grafik genişliği: telefonda küçülür ki yazılar okunur kalsın
function ipucu(x, y, metin) {
  const g = metin.length * 7.6 + 22;
  const sol = Math.min(EN - g, Math.max(0, x - g / 2));
  return s("g.ipucu", null, s("rect", { x: sol, y: y - 40, width: g, height: 30, rx: 4 }), s("text", { x: sol + g / 2, y: y - 20, "text-anchor": "middle" }, metin));
}
const tablo = (basliklar, satirlar) => h("details.tablo", null, h("summary", null, "Tablo olarak göster"), h("table", null, h("tr", null, basliklar.map((b) => h("th", null, b))), satirlar.map((r) => h("tr", null, r.map((c) => h("td", null, c))))));

function sutunlar(veri, birim) {
  const H = 210, T = 46, en = Math.max(1, ...veri.map((d) => d.n)), adim = EN / veri.length, gen = Math.min(24, adim - 6);
  const enCok = veri.findLastIndex((d) => d.n === en);
  return s("svg", { viewBox: `0 0 ${EN} ${H + 30}`, role: "img", "aria-label": veri.map((d) => `${gunAdi(d.gun)}: ${d.n} ${birim}`).join(", ") },
    s("line.eksen", { x1: 0, x2: EN, y1: H, y2: H }),
    veri.map((d, i) => {
      const x = i * adim + (adim - gen) / 2, y = H - ((H - T) * d.n) / en, r = Math.min(4, H - y);
      return s("g.nokta", { tabindex: 0 },
        d.n ? s(`path.veri${i === veri.length - 1 ? ".uc" : ""}`, { d: `M${x} ${H}V${y + r}q0 ${-r} ${r} ${-r}h${gen - 2 * r}q${r} 0 ${r} ${r}V${H}z` }) : null,
        d.n && i === enCok ? s("text.deger", { x: x + gen / 2, y: y - 9, "text-anchor": "middle" }, String(d.n)) : null,
        i % 3 === (veri.length - 1) % 3 ? s("text", { x: x + gen / 2, y: H + 23, "text-anchor": i === veri.length - 1 ? "end" : "middle", ...(i === veri.length - 1 && { dx: gen / 2 }) }, gunAdi(d.gun)) : null,
        s("rect.vur", { x: i * adim, y: 0, width: adim, height: H }),
        ipucu(x + gen / 2, Math.max(T, y), `${gunAdi(d.gun)}: ${d.n} ${birim}`));
    }));
}

function cizgi(veri, birim) {
  const H = 210, T = 46, enAz = Math.min(...veri.map((d) => d.n)), enCok = Math.max(...veri.map((d) => d.n)), fark = enCok - enAz || 1;
  const X = (i) => 6 + ((EN - 12) * i) / (veri.length - 1), Y = (n) => H - 14 - ((H - 14 - T) * (n - enAz)) / fark;
  const yol = veri.map((d, i) => `${i ? "L" : "M"}${X(i)} ${Y(d.n)}`).join("");
  const son = veri.length - 1, ara = (EN - 12) / son;
  return s("svg", { viewBox: `0 0 ${EN} ${H + 30}`, role: "img", "aria-label": `${gunAdi(veri[0].gun)} ${say(veri[0].n)}, ${gunAdi(veri[son].gun)} ${say(veri[son].n)} ${birim}` },
    s("line.eksen", { x1: 0, x2: EN, y1: H, y2: H }),
    s("path.alan", { d: `${yol}L${X(son)} ${H}L${X(0)} ${H}z` }), s("path.cizgi", { d: yol }),
    s("text", { x: 0, y: H + 23 }, gunAdi(veri[0].gun)), s("text", { x: EN, y: H + 23, "text-anchor": "end" }, gunAdi(veri[son].gun)),
    s("circle.veri.uc", { cx: X(son), cy: Y(veri[son].n), r: 5 }), s("text.deger", { x: EN, y: Y(veri[son].n) - 13, "text-anchor": "end" }, say(veri[son].n)),
    veri.map((d, i) => s("g.nokta", { tabindex: 0 }, s("rect.vur", { x: X(i) - ara / 2, y: 0, width: ara, height: H }), ipucu(X(i), Math.max(T, Y(d.n) - 4), `${gunAdi(d.gun)}: ${say(d.n)} ${birim}`))));
}

function rakamlar() {
  EN = Math.min(560, innerWidth - 36);
  const gunler = Array.from({ length: 14 }, (_, i) => gun(Date.now() - (13 - i) * 86400000));
  const iyi = D.gecmis.filter((k) => k.durum !== "hata");
  const uretim = gunler.map((g) => ({ gun: g, n: iyi.filter((k) => gun(k.ts) === g).length }));
  const ay = D.gecmis.filter((k) => k.ts > Date.now() - 30 * 86400000);
  const izlenme = D.gunluk.map((g) => ({ gun: g.gun, n: g.izlenme })).slice(-30);
  if (K?.kanal) {
    if (izlenme.at(-1)?.gun === gun(Date.now())) izlenme.pop();
    izlenme.push({ gun: gun(Date.now()), n: K.kanal.izlenme });
  }
  const enIyi = (K?.videolar || []).filter((v) => v.gizlilik === "public" && v.izlenme).sort((a, b) => b.izlenme - a.izlenme).slice(0, 6);
  const hucre = (ad, deger, alt) => h("div", null, h("dt", null, ad), h("dd", null, deger), h("dd", null, alt));
  return [
    h("section", null, h(".bolum-bas", null, h("h2", null, "Rakamlar")),
      h("dl.jenerik", null,
        hucre("Son 30 günde üretilen", say(ay.filter((k) => k.durum !== "hata").length), `${ay.filter((k) => k.durum === "hata").length} hata`),
        hucre("Son 30 günde harcanan", para(topla(ay, (k) => k.usd)), "yalnız üretim, depolama hariç"),
        D.ort ? hucre("Video başına", para(D.ort.usd), `ortalama ${Math.round(D.ort.dk)} dakika`) : hucre("Video başına", "?", "ilk üretimden sonra hesaplanır"),
        K?.kanal ? hucre("Abone", kisaSay(K.kanal.abone), K.kanal.ad) : null)),
    h(".grafikler", null,
      h("section.grafik", null, h("h2.orta", null, "Günlük üretim"), h("p", null, "Son 14 günde biten videolar"), sutunlar(uretim, "video"), tablo(["Gün", "Video"], uretim.map((d) => [gunAdi(d.gun), d.n]))),
      h("section.grafik", null, h("h2.orta", null, "Toplam izlenme"), izlenme.length > 1
        ? [h("p", null, "Kanalın her gün ölçülen toplamı"), cizgi(izlenme, "izlenme"), tablo(["Gün", "Toplam izlenme"], izlenme.map((d) => [gunAdi(d.gun), say(d.n)]))]
        : h("p", null, "Ölçüm her gün kendiliğinden yapılıyor. İki günlük kayıt birikince grafik burada çizilir.")),
      enIyi.length ? h("section.grafik", null, h("h2.orta", null, "En çok izlenenler"), h("p", null, "Son 50 video içinde"), h("ol.yatay-cubuk", null, enIyi.map((v) => h("li", null, h("button", { onclick: () => videoAc(v.id), "--y": `${(100 * v.izlenme) / enIyi[0].izlenme}%` }, h("span.ad", null, v.baslik), h("span.sira", null, h("i"), say(v.izlenme))))))) : null),
  ];
}

// ───────── Ayarlar ─────────
let saglik = null;
function ayarlar() {
  const satir = (ad, aciklama, ...sag) => h(".ayar", null, h("div", null, h("strong", null, ad), aciklama ? h("p", null, aciklama) : null), sag);
  const saatler = [[9, "09"], [12, "12"], [18, "18"], [21, "21"], [null, "Kapalı"]];
  const ayarSec = (ad, secenek, deger, kmt) => secim(ad, secenek, deger, (v) => komut(null, `${kmt} ${v ?? "kapat"}`, "Kaydedildi."));
  const videoAyar = (k, v) => komut(null, `/video_ayar ${k} ${v}`, `Yeni videolarda ${D.secenek[k].find((x) => x.id === v).ad}.`);
  const pod = (p) => satir(p.ad, `${p.gpu}, ${para(p.ucret)}/saat${p.acik ? (p.acikSn ? `, ${Math.round(p.acikSn / 60)} dakikadır açık` : ", açılıyor") : ", kapalı"}${p.yuk === null ? "" : `, GPU yükü %${p.yuk}`}${p.baska ? ". Başka projenin podu, buradan kapatılmaz." : ""}`,
    p.acik && !p.baska ? h("button.dugme.kirmizi.kucuk", { onclick: async (e) => {
      const d = e.currentTarget;
      if (await sor("Pod kapatılsın mı?", D.uretim && p.uretim ? `Şu an çekilen video yarıda kalır: ${D.uretim.baslik}` : "Ücret yazmayı durdurur, dosyaların kalır.", "Podu kapat", true)) komut(d, `/kapat ${p.id} evet`);
    } }, "Kapat") : null);
  const ureten = D.pod?.liste.some((p) => p.uretim);
  const fabrika = async (n, d) => {
    if (await sor(`${n} video art arda üretilsin mi?`, "Konuları, senaryoları ve tarzları AI seçer. İlk senaryo hazır olunca pod açılır; istediğin adet bitince ya da bakiye 2 doların altına inince durur.", "Başlat")) komut(d, `/otofabrika ac ${n}`, `Oto-Fabrika ${n} video için başladı.`);
  };
  return [h(".bolum-bas", null, h("h2", null, "Ayarlar")), h(".ayarlar", null,
    h("section", null, h("h2.orta", null, "Yayın ve bildirim"),
      satir("Biten video", YAYIN_MODU[D.mod].ne, secim("Yayın modu", Object.entries(YAYIN_MODU).map(([k, x]) => [k, x.ad]), D.mod, (v) => komut(null, `/yayin_mod ${v}`, YAYIN_MODU[v].oldu))),
      D.mod === "takvim" ? satir("Yayın saatleri", "Her gün seçili her saatte bir video çıkar. Değişiklik yeni bitenlere uygulanır.", h(".secim", { role: "group", "aria-label": "Yayın saatleri" }, D.takvim.secenek.map((s) =>
        h("button", { type: "button", "aria-pressed": String(D.takvim.saatler.includes(s)), onclick: (e) => komut(e.currentTarget, `/takvim saat ${s}`, "Saatler değişti.") }, String(s).padStart(2, "0"))))) : D.plan.length ? satir("Saati verilmiş videolar", `${D.plan.length} video yine vakti gelince herkese açılır.`,
        h("button.dugme.kirmizi.kucuk", { onclick: (e) => komut(e.currentTarget, "/takvim bosalt", "Takvim boşaldı, videolar onayını bekliyor.") }, "Hepsini takvimden çıkar")) : null,
      satir("Kalite Kapısı", "Açıkken kusurlu çıkan video kendiliğinden yayınlanmaz, kusuruyla birlikte Telegram'a gelir.", secim("Kalite Kapısı", [["ac", "Açık"], ["kapat", "Kapalı"]], D.kapi ? "ac" : "kapat", (v) =>
        komut(null, `/yayin_mod kapi ${v}`, v === "ac" ? "Kusurlu video önce sana gelecek." : "Kalite Kapısı kapandı."))),
      satir("Günlük rapor", "Üretim, harcama ve kanal özeti Telegram'a gelir.", ayarSec("Günlük rapor saati", saatler, D.ayar.rapor, "/rapor_ayar")),
      satir("Üretim hatırlatması", "Telegram'a başlatma düğmesi gelir; pod kendiliğinden açılmaz.", ayarSec("Hatırlatma saati", saatler, D.ayar.hatirlat, "/hatirlat")),
      satir("Düşük bakiye uyarısı", "Bakiye bu tutarın altına inince bir kez haber verir.", ayarSec("Uyarı sınırı", [[1, "$1"], [2, "$2"], [5, "$5"], [10, "$10"], [null, "Kapalı"]], D.ayar.uyari, "/uyari"))),
    h("section", null, h("h2.orta", null, "Yeni videolar"),
      satir("Anlatıcı", "Sesi ve müziğin havasını belirler. Oto seçiliyken hikâyenin duygusuna göre AI seçer.", anlaticiSec(D.wiz.anlatici, (v) => videoAyar("anlatici", v))),
      D.secenek.kurgu ? satir("Kurgu", "Sinema, sahnelerin ortasına yakın plan keser; her biri üretimi biraz uzatır.", secim("Kurgu", D.secenek.kurgu.map((x) => [x.id, x.ad]), D.wiz.kurgu, (v) => videoAyar("kurgu", v))) : null,
      D.secenek.acilis ? satir("Açılış", "Sonu Başta seçilince çözümden hemen önceki an başta görünür, sonra hikâye başa döner. Video yaklaşık 2 saniye uzar.", secim("Açılış", D.secenek.acilis.map((x) => [x.id, x.ad]), D.wiz.acilis, (v) => videoAyar("acilis", v))) : null,
      satir("Ses motoru", "Seçtiğin motor çalışmazsa sıradakine geçilir.", acilir("Ses motoru", D.secenek.tts.map((x) => ({ id: x.id, yazi: x.ne ? `${x.ad}: ${x.ne}` : x.ad })), D.wiz.tts, (v) => videoAyar("tts", v))),
      satir("Altyazı stili", "Örneğe dokun, bundan sonra eklenen videolarda o kullanılsın."), altyaziSec(D.wiz.altyazi, (v, ad) => komut(null, `/altyazi ${v}`, `Yeni videolarda altyazı: ${ad}.`))),
    h("section", null, h("h2.orta", null, "Pod ve üretim"),
      D.pod ? satir("RunPod bakiyesi", `${D.pod.bakiye === null ? "Bakiye okunamadı" : para(D.pod.bakiye)}, şu an saatte ${para(D.pod.saatlik)} harcanıyor.`, h("a.dugme.sade.kucuk", { href: "https://www.runpod.io/console/user/billing", target: "_blank", rel: "noopener" }, "Bakiye yükle")) : satir("RunPod yanıt vermiyor", "Pod durumu okunamadı, birazdan yeniden denenecek."),
      D.pod && (D.pod.liste.length ? D.pod.liste.map(pod) : satir("Pod", "Açık pod yok. Üretimi başlatınca açılır, iş bitince kapanır.")),
      ureten ? satir("Poddaki videolar", "Pod açıkken ham dosyaları izle ve indir.", h("button.dugme.sade.kucuk", { onclick: (e) => {
        const pencere = window.open("", "_blank"); // tarayıcı, bekledikten sonra açılan pencereyi engeller
        calis(e.currentTarget, async () => {
          const r = await api("komut", { komut: "/link" });
          const adres = r.mesaj?.match(/https:\/\/[\w-]+-8080\.proxy\.runpod\.net\/\?k=[0-9a-f]{32}/)?.[0];
          if (adres && pencere) { pencere.opener = null; pencere.location = adres; }
          else { pencere?.close(); haber(adres ? "Tarayıcı yeni pencereyi engelledi." : r.mesaj, false); }
        });
      } }, "Aç")) : null,
      satir("Oto-Fabrika", D.fabrika ? (D.fabrikaYaziyor ? `İlk senaryo yazılıyor, hazır olunca pod açılacak (${D.fabrika} video).` : D.podBekliyor ? `Boş ${D.kart || "kart"} bekleniyor, ${D.fabrika} video sırada.` : ureten || !D.pod ? `Çalışıyor, ${D.fabrika} video daha üretecek.` : `Pod kapalı, ${D.fabrika} video bekliyor. Pod açılınca sürer.`) : "Art arda video üretir, bütün kararları AI verir.", D.fabrika ? h("button.dugme.kirmizi.kucuk", { onclick: (e) => komut(e.currentTarget, "/otofabrika kapat", "Oto-Fabrika durdu.") }, "Durdur") : h(".dugmeler", null, [1, 3, 5].map((n) => h("button.dugme.sade.kucuk", { onclick: (e) => fabrika(n, e.currentTarget) }, `${n} video`))))),
    h("section", null, h("h2.orta", null, "Sistem"),
      satir("Bağlantılar", "Telegram, RunPod, YouTube ve senaryo servisini dener.", h("button.dugme.sade.kucuk", { onclick: (e) => calis(e.currentTarget, async () => {
        const r = await api("komut", { komut: "/sistem" });
        saglik = r.mesaj?.split("\n").filter((x) => /^(🟢|🔴)/u.test(x)) || [];
        if (!saglik.length) haber(r.mesaj, false);
        ciz();
      }) }, "Kontrol et")),
      saglik?.length ? h("ul.saglik", null, saglik.map((x) => h(`li${x.startsWith("🔴") ? ".kotu" : ""}`, null, h(`span.isaret${x.startsWith("🟢") ? ".acik" : ""}`), h("span", null, x.replace(/^\S+\s/, "").replaceAll(" • ", ", "))))) : null,
      satir("Bu cihazdaki oturum", "Sen çıkana kadar açık kalır.", h("button.dugme.sade.kucuk", { onclick: () => api("cikis", {}).then(() => { history.replaceState(null, ""); location.reload(); }) }, "Çıkış yap"))))];
}

// ───────── Araçlar ─────────
// Botun ekranları: metin ve düğmeler sunucudan botun gönderdiği gibi gelir (site.js ekran). Yeni ekran buraya ve site.js ARAC'a birer satırla girer.
const ARACLAR = [
  ["Üretim", [
    ["/otopilot", "Otopilot", "Seçtiğin saatlerde ya da aralıksız, verdiğin kotaya ve paraya göre kendiliğinden üretir."],
    ["/fikir", "Fikir defteri", "Aklına geleni yaz, sırası gelince filme dönüşsün."],
    ["/foto", "Kahramanların", "Fotoğrafını gönderdiğin hayvan, oyuncak ya da çizimle yeni film."],
    ["/tanitim", "Ürün tanıtımı", "Ürününün fotoğrafından ve yazdığın bilgiden kısa reklam videosu."],
    ["/plan", "Haftalık plan", "Gelecek yedi günün konuları, tek dokunuşla onayla."],
    ["/takim", "Ayar takımları", "Video ayarlarını adla sakla, tek dokunuşla geç."],
    ["/ilham", "İlham kanalları", "Beğendiğin kanallarda tutan yapıdan özgün fikirler."],
    ["/gunler", "Özel günler", "Yaklaşan bayram ve günlere uygun film fikirleri."],
    ["/sesim", "Ses klonlama", "Videoları kendi sesin ya da izin veren bir yakının anlatsın."],
    ["/muzigim", "Kendi müziğim", "Videolarda anlatımın altında senin müziğin çalsın."],
    ["/telaffuz", "Okunuş defteri", "Yanlış okunan ad bir kez yazılır, hep doğru okunur."],
    ["/imza", "Kanal imzası", "Videonun köşesinde duran yazı ve sondaki Abone Ol etiketi."],
  ]],
  ["Yayın", [
    ["/takvim", "Yayın takvimi", "Hangi video, hangi gün ve saatte açılacak."],
    ["/sosyal", "Sosyal medya", "TikTok, Instagram ve öteki YouTube hesaplarının saati, günü ve dili."],
    ["/ceviri", "Dünyaya aç", "Başlık, açıklama ve altyazı başka dillerde."],
    ["/listeler", "Oynatma listeleri", "Dizilerin ve tarzların kendi listesine dizilir."],
    ["/acilis", "Başka açılış", "İlk sahnede bırakılan videonun hikâyesi başka açılışla denenir, tutan kalır."],
    ["/basliklar", "Yeni başlık", "Az izlenen videoya üç yeni başlık, seçtiğin YouTube'a yazılır."],
  ]],
  ["Kanal", [
    ["/rehber", "Rehber", "Neyin kurulu olduğu ve sırada ne olduğu."],
    ["/vitrin", "Kanal sayfan", "Kanalının açıklaması, anahtar kelimeleri ve tanıtım videosu."],
    ["/karne", "Karne", "Hangi süre, tarz ve saat tutuyor; sıradaki videolara ne uygulanıyor."],
    ["/kazanc", "Para kazanma yolu", "YouTube ortaklığına ne kaldı."],
    ["/yorumlar", "Yorumlar", "Yanıt bekleyen yorumlar, hazır yanıtlarıyla."],
    ["/inceleme", "Video incelemesi", "Biten videolarda görülen kusurlar ve çareleri."],
  ]],
];
// Para harcatan ya da herkese görünen işten önce bir kez sorulur.
const ONAYLI = [
  ["/otopilot ac", "Otopilot açılsın mı?", "Podu kendisi açar, seçtiğin saatlerde ve verdiğin kota kadar üretir. İstediğin an kapatırsın.", "Otopilotu aç"],
  ["/uret_baslat", "Pod açılsın mı?", "Kuyruktaki videolar üretilir. Pod açık kaldığı sürece saatlik ücret yazar.", "Podu aç ve üret"],
  ["/yukle_tekrar", "Pod açılsın mı?", "Hazır video yeniden yüklenir, kuyrukta iş varsa ardından üretilir.", "Podu aç ve yükle"],
  ["/vitrin yaz", "Kanalına yazılsın mı?", "Açıklama, anahtar kelimeler ve tanıtım videosu YouTube'daki kanal sayfanda değişir. Eskisine dönebilirsin.", "Kanalıma yaz"],
  ["/yayinla", "Herkese açılsın mı?", "Video YouTube'da herkese görünür olur ve hazırladığın ilk yorum atılır.", "Herkese aç"],
  ["/yorum hepsi", "Bütün yanıtlar gönderilsin mi?", "Gördüğün yanıtların hepsi yorumların altına, senin adınla yazılır.", "Hepsini gönder"],
];
const araclar = () => [h(".bolum-bas", null, h("h2", null, "Araçlar")), h(".araclar", null, ARACLAR.map(([grup, liste]) => h("section", null, h("h2.orta", null, grup),
  liste.map(([kmt, ad, ne]) => h("button.arac", { onclick: (e) => aracAc(e.currentTarget, ad, { komut: kmt }) }, h("strong", null, ad), h("span", null, ne))))))];

/** Botun yazısı (Telegram'ın HTML'i) sayfanın kendi ögeleriyle yeniden kurulur; tanınmayan etiketin yalnız metni kalır. */
function yaziCiz(html) {
  const cevir = (d) => [...d.childNodes].map((n) => {
    if (n.nodeType === 3) return n.data;
    if (["B", "I", "CODE"].includes(n.nodeName)) return h(n.nodeName, null, cevir(n));
    return n.nodeName === "A" && /^https:/.test(n.getAttribute("href")) ? h("a", { href: n.getAttribute("href"), target: "_blank", rel: "noopener" }, cevir(n)) : cevir(n);
  });
  return cevir(new DOMParser().parseFromString(`<body>${html}`, "text/html").body);
}

/** Aracın ekranını çekmecede açar; ekrandaki düğme ve yazı da buradan geçer, yeni hâli aynı yere gelir. */
async function aracAc(dugme, ad, veri) {
  const anahtar = `arac:${ad}`;
  const ilk = acikCekmece !== anahtar;
  const r = await calis(dugme, () => api("ekran", veri));
  if (!r) return;
  if (!ilk) tazele();
  if (!r.ekranlar) return haber(r.mesaj, r.ok);
  if (!ilk && acikCekmece !== anahtar) return; // beklerken kapattı
  const kayma = ilk ? 0 : $("cekmece").scrollTop;
  const [{ baslik, bilgi }] = r.ekranlar;
  cekmece(anahtar, baslik || ad, bilgi, r.ekranlar.map((x) => ekranCiz(ad, x)));
  $("cekmece").scrollTop = kayma;
}
function ekranCiz(ad, x) {
  const kutu = x.istem && h("textarea", { id: "a-istem", rows: 3, maxlength: 4000, placeholder: x.ornek });
  const tus = (t) => t.komut ? h(`button.dugme.kucuk${{ ana: "", kirmizi: ".kirmizi", secili: ".sade.secili" }[t.tur] ?? ".sade"}`, { onclick: async (e) => {
    const d = e.currentTarget, soru = ONAYLI.find(([k]) => t.komut.startsWith(k));
    if (!soru || (await sor(...soru.slice(1)))) aracAc(d, ad, { komut: t.komut });
  } }, t.ad) : h("a.dugme.sade.kucuk", { href: t.url || BOT, target: "_blank", rel: "noopener" }, t.telegram ? `${t.ad} (Telegram'da)` : t.ad);
  return h("section.ekran", null,
    kutu ? h("label.metin", { for: "a-istem" }, yaziCiz(x.metin)) : h("p.metin", null, yaziCiz(x.metin)),
    kutu ? h(".alan", null, kutu, h("button.dugme", { onclick: (e) => aracAc(e.currentTarget, ad, { istem: x.istem, yazi: kutu.value }) }, "Gönder"),
      h("button.dugme.sade", { onclick: (e) => aracAc(e.currentTarget, ad, { komut: ARACLAR.flatMap(([, liste]) => liste).find((t) => t[1] === ad)[0] }) }, "Vazgeç")) : null,
    x.tuslar.map((satir) => h(".dugmeler", null, satir.map(tus))));
}

// ───────── Çizim ─────────
const SAYFALAR = { studyo, kuyruk, diziler: dizilerSayfasi, videolar: videolarSayfasi, rakamlar, araclar, ayarlar };
let cizilen = "";
function ciz() {
  if (!D) return;
  const ad = sekme();
  govde.classList.remove("yukleniyor");
  govde.dataset.sekme = ad;
  for (const a of $("sekmeler").children) a.hash === `#${ad}` ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current");
  const acik = D.pod?.liste.some((p) => p.acik && !p.baska);
  $("ust-durum").replaceChildren(h(`span.isaret${acik ? ".acik" : ""}`), acik ? "Pod açık" : "Pod kapalı", D.pod ? `, ${para(D.pod.bakiye)}` : "");
  sahneCiz();
  if (ad === "diziler" && Date.now() - dizilerZamani > 120000) dizilerTazele();
  // Değişmeyen bölüm yeniden kurulmaz: kaydırma, odak ve kapaklar yerinde kalır.
  const anahtar = JSON.stringify([ad, D, K, DZ, gundem, suzgec, saglik, gun(Date.now())]);
  if (anahtar === cizilen) return;
  const ayniSayfa = cizilen.startsWith(`["${ad}"`);
  cizilen = anahtar;
  const kaymalar = ayniSayfa ? [...document.querySelectorAll(".serit,.suzgec")].map((x) => x.scrollLeft) : [];
  $("bolum").replaceChildren(h(".bolum", null, SAYFALAR[ad]()));
  document.querySelectorAll(".serit,.suzgec").forEach((x, i) => (x.scrollLeft = kaymalar[i] || 0));
}

function basla() {
  govde.dataset.sekme = "studyo";
  const hash = new URLSearchParams(location.hash.slice(1));
  const telegram = hash.has("tgWebAppData");
  if (telegram || hash.has("giris")) history.replaceState(null, "", `${location.pathname}#studyo`); // giriş bilgisi adreste ve geçmişte kalmasın
  if (telegram) {
    const b = h("script", { src: "https://telegram.org/js/telegram-web-app.js" });
    b.addEventListener("load", () => {
      const w = window.Telegram?.WebApp;
      if (!w) return;
      w.ready();
      w.expand();
      if (w.isVersionAtLeast("6.9")) for (const renk of ["setHeaderColor", "setBackgroundColor"]) w[renk]("#080706");
      if (w.isVersionAtLeast("7.7")) w.disableVerticalSwipes(); // sayfayı kaydırmak siteyi kapatmasın
      // Telegram'ın geri düğmesi açık çekmeceyi kapatır.
      w.BackButton.onClick(() => $("cekmece").close());
      new MutationObserver(() => ($("cekmece").open ? w.BackButton.show() : w.BackButton.hide())).observe($("cekmece"), { attributeFilter: ["open"] });
    });
    document.head.append(b);
  }
  tazele().then(() => D && kanalTazele());
}
addEventListener("hashchange", () => {
  if (new URLSearchParams(location.hash.slice(1)).has("giris")) return basla();
  ciz();
  scrollTo(0, 0);
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden) return clearTimeout(zamanlayici);
  tazele();
  if (Date.now() - kanalZamani > 300000) kanalTazele();
});
basla();
