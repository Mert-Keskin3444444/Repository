/**
 * Google'ın uygulamayı yayınlamak için istediği iki sayfa: /uygulama (tanıtım) ve /gizlilik. Yayınlanmayan uygulamanın YouTube izni 7 günde
 * kapanır (anahtar.js kaliciNotu); adresleri Google Cloud'da "Branding" sayfasında kayıtlıdır, değişirse oradaki de değişmeli.
 *
 * Key'siz açılan tek sayfalar bunlardır. Sitenin varlığını söylemez ve ona bağlanmazlar (site_kapisi.js), kayıttan bir şey okumazlar.
 * /gizlilik gerçekte olanı anlatır: Google'dan gelen bir bilgi başka bir yere de gönderilmeye başlarsa buraya yazılır.
 */
import { hex } from "./site_imza.js";

const SAYFALAR = {
  "/uygulama": {
    ad: "MertEngine",
    govde: `<p>MertEngine, sahibinin kendi YouTube kanalına video hazırlayan ve yükleyen kişisel bir Telegram botudur. Herkese açık bir hizmet değildir, kanalı yalnız sahibi bağlar.</p>
<h2>YouTube izniyle ne yapar</h2>
<ul>
<li>Sahibinin hazırlattığı videoyu başlığı, açıklaması, kapağı ve altyazısıyla sahibinin kanalına yükler.</li>
<li>Bu videoların yazılarını, kapağını ve yayın saatini düzenler.</li>
<li>Videonun altına, sahibinin hazırlattığı ilk yorumu yazar.</li>
<li>Kanalın izlenme, beğeni, abone ve izlenme süresi sayılarını okur, sahibine özetler.</li>
<li>Videoların yorumlarını okur ve yanıt taslağı hazırlar. Yanıt, sahibi onaylamadan gönderilmez.</li>
</ul>
<h2>In English</h2>
<p>MertEngine is a personal Telegram bot that prepares videos and uploads them to its owner's own YouTube channel. It posts a first comment under those videos and reads the channel's statistics and comments for the owner. It is not offered to the public.</p>
<p><a href="/gizlilik">Gizlilik politikası (Privacy policy)</a></p>`,
  },
  "/gizlilik": {
    ad: "Gizlilik politikası",
    govde: `<p>Bu sayfa, MertEngine'in YouTube izniyle ulaştığı bilgilerle ne yaptığını anlatır. MertEngine YouTube API Hizmetleri'ni kullanır. Kanalını bağlayan kişi <a href="https://www.youtube.com/t/terms">YouTube Hizmet Şartları</a>'nı ve <a href="https://policies.google.com/privacy">Google Gizlilik Politikası</a>'nı da kabul etmiş olur.</p>
<h2>Hangi bilgiler okunur</h2>
<ul>
<li>Kanalın adı, abone sayısı ve videoları.</li>
<li>Videoların izlenme, beğeni ve izlenme süresi sayıları.</li>
<li>Videoların altındaki yorumlar ve yazanların görünen adları.</li>
<li>Konu ararken başka kanalların herkese açık videolarının başlıkları ve izlenmeleri.</li>
</ul>
<h2>Ne için kullanılır</h2>
<p>Yalnız sahibinin kanalına video yüklemek, kanalın sonuçlarını sahibine göstermek, sonraki videoların konusunu seçmek ve yorumlara yanıt taslağı hazırlamak için. Reklam için kullanılmaz, satılmaz, yapay zekâ eğitmek için verilmez.</p>
<h2>Nerede durur, kime gider</h2>
<ul>
<li>Kayıtlar uygulamanın Cloudflare hesabında durur. YouTube izni orada şifreli saklanır.</li>
<li>Sonuçlar ve yorumlar sahibine Telegram'da ve uygulamanın kendi ekranında gösterilir.</li>
<li>Videoyu üreten ve yükleyen bilgisayar RunPod'dan kiralanır, izin yükleme süresince orada kullanılır.</li>
<li>Yanıt taslağı ve konu önerisi için yorum metni ve video sonuçları Groq ya da Cloudflare'in yapay zekâ hizmetinden geçer.</li>
</ul>
<p>Bilgi bu hizmetlere yalnız yukarıdaki işler için verilir.</p>
<h2>İzni kaldırmak ve kayıtları sildirmek</h2>
<p>İzni istediğin an <a href="https://myaccount.google.com/permissions">Google hesabının izinler sayfasından</a> kaldırabilirsin, uygulama o andan sonra kanala ulaşamaz. Kayıtların silinmesi ve başka sorular için Google'ın izin ekranında MertEngine'in adına dokununca görünen e-posta adresine yaz.</p>
<h2>In English</h2>
<p>MertEngine reads the connected channel's name, statistics, videos and comments, and uploads or edits videos on that channel, only to provide these features to the channel's owner. Records are kept in the app's Cloudflare account, with the YouTube authorization encrypted. Data is processed by Telegram, RunPod, Groq and Cloudflare solely to run these features. It is never sold, used for advertising or used to train AI models. Access can be revoked at any time on the <a href="https://myaccount.google.com/permissions">Google permissions page</a>; to have records deleted, write to the developer address shown on Google's consent screen.</p>
<p>MertEngine's use and transfer of information received from Google APIs adheres to the <a href="https://developers.google.com/terms/api-services-user-data-policy">Google API Services User Data Policy</a>, including the Limited Use requirements.</p>
<p><a href="/uygulama">MertEngine nedir</a></p>`,
  },
};

const STIL = `:root{color-scheme:dark}
*{box-sizing:border-box;margin:0}
body{padding:48px 24px;background:#080706;color:#f6ead6;font:400 18px/1.6 system-ui,sans-serif}
main{width:min(640px,100%);margin:0 auto}
h1{font-size:32px;line-height:1.15;text-wrap:balance;margin-bottom:20px}
h2{font-size:20px;line-height:1.3;margin:36px 0 10px}
p+p,ul+p{margin-top:12px}
ul{padding-left:22px}
li+li{margin-top:6px}
a{color:#ffb14a}
:focus-visible{outline:2px solid #ffb14a;outline-offset:3px}`;

/** Bu iki adresin sayfası; başka adres için null. */
export function gizlilikSayfasi(request) {
  const s = ["GET", "HEAD"].includes(request.method) && SAYFALAR[new URL(request.url).pathname];
  if (!s) return null;
  const no = hex(crypto.getRandomValues(new Uint8Array(16)));
  return new Response(
    request.method === "HEAD" ? null : `<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="theme-color" content="#080706">
<title>${s.ad}</title>
<link rel="icon" href="data:,">
<style nonce="${no}">
${STIL}
</style>
</head>
<body>
<main>
<h1>${s.ad}</h1>
${s.govde}
</main>
</body>
</html>`,
    { headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Content-Security-Policy": `default-src 'none'; style-src 'nonce-${no}'; img-src data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'` } }
  );
}
