// Cloudflare Durable Object taklidi: her ad ayrı bir nesnedir, depo ortaktır, kurulan alarm calistir() ile çalışır.
// Botun ayrı bölgelerden çalıştığını göstermek için KV'yi eskitmek testin işidir.
export function nesneTaklit(Sinif, env) {
  const kutu = new Map();
  const alarmlar = [];
  const ac = (ad) => {
    if (!kutu.has(ad)) {
      const depo = new Map();
      const storage = {
        get: async (k) => structuredClone(depo.get(k)),
        put: async (k, v) => void depo.set(k, structuredClone(v)),
        delete: async (k) => depo.delete(k),
        setAlarm: async () => void alarmlar.push(ad),
      };
      kutu.set(ad, { depo, nesne: new Sinif({ storage }, env) });
    }
    return kutu.get(ad);
  };
  return {
    idFromName: (ad) => ad,
    get: (ad) => ({ fetch: (url, istek) => ac(ad).nesne.fetch(new Request(url, istek)) }),
    adlar: () => [...kutu.keys()],
    depo: (ad) => ac(ad).depo,
    bekleyen: () => alarmlar.length,
    /** Bot güncellenince yarıda kesilen alarmı Cloudflare yineler. */
    yinele: (ad) => void alarmlar.push(ad),
    /** Kurulmuş ilk alarmı çalıştırır. */
    adim: async () => ac(alarmlar.shift()).nesne.alarm(),
    /** Kurulmuş alarmları, çalışırken kurulanlarla birlikte bitirir. */
    calistir: async () => {
      while (alarmlar.length) await ac(alarmlar.shift()).nesne.alarm();
    },
  };
}
