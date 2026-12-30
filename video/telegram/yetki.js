/** Admin key'iyle giren neyi açabilir (keyler.js). Başka dosyadan bir şey almaz: panel.js ekranı çizerken buna bakar. */
// Kapalı liste: burada olmayan her komut, yarın eklenecek olan da, yalnız kurucunundur.
const ADMIN_ACIK = new RegExp(`^/(?:${[
  "start|panel|yeni|kat_video|ozel|yayin|kat_yt|takvim|onaylar|istatistik|kanal|karne|karne 30|inceleme|oylar|videolar|sonvideolar|gunler|fikirler|trend",
  "(?:uret|uret_konu|uret_liste|uret_prompt|uret_rastgele|uret_sec|uret_sihirbaz|uret_tarz|uret_sil|uret_yenile|kuyruk|gecmis|kayit|onizle|tekrar|devam)(?: .*)?",
  "(?:is|sahne|is_sil|is_tasi|is_kalite|is_altyazi|is_anlatici|is_kurgu|is_muzik|dizi|dizi_ac|dizi_bolum|dizi_yaz|dizi_yazdir|dizi_yeni|konusma|secim|secim_yaz|secim_devam|film|film_kur|film_sec)(?: .*)?",
  "duzenle (?!yt).*|fikir(?: (?!oto).*)?|gunler fikir .*|trend .*",
].join("|")})$`, "s");
const ADMIN_POD = /^\/(?:uret_baslat(?: (?:ikinci|birak))?|podlar|bakiye|hepsinikapat|(?:kapat|yayinla|yt|yt_gizle|zamanla|yukle_tekrar|takvim|basliklar|kapak_sec|duzenle yt\S*) .*)$/s;
export const yapabilir = (yetki, komut) => {
  const k = String(komut || "").replace(/^\+/, "").replace(/\s+/g, " ").trim(); // komut da boşlukları böyle ayırır: "/fikir  oto" listeyi atlatmasın
  return !yetki || ADMIN_ACIK.test(k) || (yetki.pod && ADMIN_POD.test(k));
};
/** Admin'in ekranında yalnız çalışan düğmeler durur. */
export const yetkiliTuslar = (yetki, tuslar) => (yetki ? tuslar.map((s) => (s || []).filter((t) => !t.callback_data || yapabilir(yetki, t.callback_data))) : tuslar);
