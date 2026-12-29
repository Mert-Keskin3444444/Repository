// Key'le girenin kendi bölümü: key'inin süresi, istekleri, videoları. Dışarıdan gelen metin yalnız düz yazı olarak eklenir.
const $ = (id) => document.getElementById(id);
const DURUM = { bekliyor: "Onay bekliyor", kabul: "Kabul edildi, yapılacak", red: "Kabul edilmedi", hazir: "Hazır, yayınlanınca burada açılır", yayinda: "Yayında" };
const tarih = (ts) => new Date(ts).toLocaleString("tr-TR", { timeZone: "Europe/Istanbul", day: "numeric", month: "long", hour: "2-digit", minute: "2-digit" });
let harf = 500, zamanlayici, cizilen = "";

function kur(ad, ozellik, ...cocuk) {
  const el = Object.assign(document.createElement(ad), ozellik);
  el.append(...cocuk);
  return el;
}

async function api(uc, veri) {
  try {
    const r = await fetch(`/site/api/${uc}`, { method: veri ? "POST" : "GET", headers: { "X-Site": "1", "Content-Type": "application/json" }, body: veri && JSON.stringify(veri) });
    if (r.status === 401) yenidenGir(); // key kapandı ya da süresi doldu: sunucu bu adreste artık kapıyı verir
    return await r.json();
  } catch {
    return { ok: false, mesaj: "Bağlantı kurulamadı. İnternetini kontrol et." };
  }
}
function yenidenGir() {
  history.replaceState(null, "");
  location.reload();
}
const cik = () => api("cikis", {}).then((r) => (r.ok ? yenidenGir() : durum(r.mesaj)));

function durum(mesaj) {
  $("durum").textContent = mesaj;
  $("durum").className = mesaj ? "kotu" : "";
}

function satir(x) {
  const alt = kur("p", { className: "alt" }, kur("b", {}, DURUM[x.durum]), `, ${tarih(x.ts)}`);
  const li = kur("li", { className: x.durum }, kur("p", {}, x.konu), alt);
  if (x.adres) li.append(kur("a", { href: x.adres, target: "_blank", rel: "noopener" }, kur("img", { src: `https://i.ytimg.com/vi/${x.video}/mqdefault.jpg`, alt: "", loading: "lazy" }), kur("span", {}, "İzle")));
  return li;
}

async function tazele() {
  clearTimeout(zamanlayici);
  const r = await api("benim");
  if (!document.hidden) zamanlayici = setTimeout(tazele, 60000);
  if (!r.ok) return durum(r.mesaj);
  durum("");
  $("icerik").hidden = false;
  harf = r.harf;
  say();
  $("ad").textContent = r.ad ? `Merhaba ${r.ad}` : "Merhaba";
  $("key").replaceChildren(`${r.tur === "admin" ? "Admin" : "Kullanıcı"} key'i: `, kur("b", {}, r.sure), r.bitis ? `, bitiş ${tarih(r.bitis)}` : "");
  const yeni = JSON.stringify(r.istekler);
  if (yeni === cizilen) return;
  cizilen = yeni;
  $("liste").replaceChildren(...(r.istekler.length ? r.istekler.map(satir) : [kur("li", { className: "bos" }, "Daha istek yazmadın. Yukarıya konunu yaz, kabul edilince videon yapılır.")]));
}

function say() {
  const n = [...$("konu").value.trim()].length;
  $("sayi").textContent = n > harf ? `${n - harf} harf fazla` : `${n} / ${harf}`;
  $("gonder").disabled = n > harf;
}
$("konu").addEventListener("input", say);
$("cik").addEventListener("click", cik);
$("istek").addEventListener("submit", async (olay) => {
  olay.preventDefault();
  $("gonder").disabled = true;
  const r = await api("istek", { konu: $("konu").value });
  $("mesaj").textContent = r.mesaj || "";
  $("mesaj").className = r.ok ? "" : "kotu";
  if (r.ok) $("konu").value = "";
  say();
  if (r.ok) tazele();
});
document.addEventListener("visibilitychange", () => (document.hidden ? clearTimeout(zamanlayici) : tazele()));

/** Aynı tarayıcıda başka biri (örneğin kurucu) kendi bağlantısını açtıysa önceki oturum bırakılır, giriş kapıda yeniden yapılır. */
function yeniGiris() {
  const bilgi = new URLSearchParams(location.hash.slice(1));
  return (bilgi.has("giris") || bilgi.has("tgWebAppData")) && Date.now() - (history.state?.kapi || 0) > 20000;
}
addEventListener("hashchange", () => yeniGiris() && cik());
if (yeniGiris()) cik();
else tazele();
