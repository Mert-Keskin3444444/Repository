/**
 * Video arşivi geçidi: pod biten videoyu buraya bırakır, Claude oturumu alıp projenin kalıcı klasörüne koyar.
 * KV yalnız geçici duraktır; kopya kalıcı klasörde doğrulanmadan hiçbir şey silinmez, süre sonu yoktur.
 *
 * Yazma: pod'un zaten kullandığı x-mert-key. Okuma: saklanan bir şifre yok. Oturum rastgele bir R üretir,
 * depodaki kendi claude/ dalına `.arsiv/<sha256(R)>.txt` (içinde bitiş zamanı) koyar ve R'yi gönderir. Depoya
 * yazabilen biri bu Worker'ı zaten değiştirebilir; yani yeni bir yetki doğmaz.
 */
const REPO = "Mert-Keskin3444444/Repository";
const ON_EK = "arsiv:";
const PARCA_SINIRI = 24 * 1024 * 1024; // KV tek değerde en çok 25 MiB
const TOPLAM_SINIRI = 700 * 1024 * 1024; // KV'nin 1 GB'ı botun kuyruğuyla ortak: yer hep kalsın
const IZIN_SURESI_SN = 86400;

const yanit = (veri, status = 200) => Response.json(veri, { status });

async function okumaIzni(istek) {
  const [, dal, r] = (istek.headers.get("authorization") || "").match(/^Bearer (claude\/[\w-]{1,80}):([\w-]{32,128})$/) || [];
  if (!r) return false;
  const ozet = new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(r)));
  const ad = [...ozet].map((b) => b.toString(16).padStart(2, "0")).join("");
  const dosya = await fetch(`https://raw.githubusercontent.com/${REPO}/refs/heads/${dal}/.arsiv/${ad}.txt`);
  if (!dosya.ok) return false;
  const kalan = Number((await dosya.text()).trim()) - Date.now() / 1000;
  return kalan > 0 && kalan <= IZIN_SURESI_SN;
}

async function anahtarlar(env, onEk) {
  const hepsi = [];
  for (let cursor; ;) {
    const s = await env.CHAT_MEMORY.list({ prefix: onEk, cursor });
    hepsi.push(...s.keys);
    if (s.list_complete) return hepsi;
    cursor = s.cursor;
  }
}

async function kayitlar(env) {
  const metalar = (await anahtarlar(env, ON_EK)).filter((k) => k.name.endsWith(":meta"));
  return metalar.map((k) => ({ id: k.name.slice(ON_EK.length, -5), ...k.metadata }));
}

/** /arsiv yolundaki isteği karşılar; başka yol için null döner. */
export async function arsivIstegi(request, env) {
  const [kok, id, no, fazla] = new URL(request.url).pathname.split("/").slice(1);
  if (kok !== "arsiv") return null;
  const pod = Boolean(env.RUNPOD_API_KEY) && request.headers.get("x-mert-key") === env.RUNPOD_API_KEY;
  if (!pod && !(await okumaIzni(request).catch(() => false))) return yanit({ ok: false, error: "unauthorized" }, 401);
  if (fazla !== undefined || (id && !/^[\w-]{1,80}$/.test(id)) || (no && !/^\d{1,3}$/.test(no))) return yanit({ ok: false, error: "adres" }, 400);
  const meta = `${ON_EK}${id}:meta`;
  const m = request.method;

  if (!id) return m === "GET" ? yanit({ ok: true, videolar: await kayitlar(env) }) : yanit({ ok: false }, 405);

  if (m === "POST" && pod && !no) {
    // tamam=false: yer ayırır; tamam=true: bütün parçalar yazıldı
    const v = await request.json().catch(() => null);
    if (!v || !(v.boyut > 0) || !(v.parca > 0) || !/^[0-9a-f]{64}$/.test(v.sha256)) return yanit({ ok: false, error: "bilgi eksik" }, 400);
    const digerleri = (await kayitlar(env)).filter((k) => k.id !== id).reduce((t, k) => t + (k.boyut || 0), 0);
    if (digerleri + v.boyut > TOPLAM_SINIRI) return yanit({ ok: false, error: "yer yok" }, 507);
    await env.CHAT_MEMORY.put(meta, JSON.stringify(v), { metadata: { boyut: v.boyut, parca: v.parca, tamam: Boolean(v.tamam) } });
    return yanit({ ok: true });
  }
  if (m === "PUT" && pod && no) {
    const uzunluk = Number(request.headers.get("content-length"));
    if (!(uzunluk > 0 && uzunluk <= PARCA_SINIRI)) return yanit({ ok: false, error: "parça boyu" }, 413);
    await env.CHAT_MEMORY.put(`${ON_EK}${id}:${no}`, request.body);
    return yanit({ ok: true });
  }
  if (m === "GET") {
    const govde = await env.CHAT_MEMORY.get(no ? `${ON_EK}${id}:${no}` : meta, "stream");
    return govde ? new Response(govde, { headers: { "Cache-Control": "no-store" } }) : yanit({ ok: false, error: "yok" }, 404);
  }
  if (m === "DELETE" && !pod && !no) {
    const silinecek = (await anahtarlar(env, `${ON_EK}${id}:`)).map((k) => k.name).filter((k) => k !== meta);
    for (const k of [...silinecek, meta]) await env.CHAT_MEMORY.delete(k); // meta en son: yarım kalırsa yeniden denenebilir
    return yanit({ ok: true });
  }
  return yanit({ ok: false, error: "method_not_allowed" }, 405);
}
