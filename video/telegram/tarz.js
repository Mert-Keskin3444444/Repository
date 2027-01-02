/**
 * Videonun görünümü ve türü.
 *
 * Görünüm (tarz) her sahnenin nasıl çizildiğini söyler; tür, konunun ne anlattığını. Gerçekçi tarzların çoğu ikisini birden taşır
 * ("Korku", "Mitoloji"); çizilen dünyalar (piksel, hamur, sulu boya) yalnız görünümdür, türleri her konuda başka seçilir: aynı
 * görünümde komedi de gizem de çıkar, konular tükenmez.
 *
 * yon: fikre ve senaryoya yön verir. gorsel: her sahne prompt'unun sonuna aynen eklenir, sahneler arası görünüm tutarlı kalır; tek cümledir
 * ve çizilen görünümde "animated" sözü geçer: kare ve video tarafı gerçek hayvan, deri ve doku işlerini o sözü görünce yapmaz
 * (otonom_kareler.CIZIM). Gerçekçi görünüm "Real live-action ... frame" diye başlar: "... look" diye başlayan ve "painterly", "magical", "golden"
 * diyen sahneler çizgi film gibi çıkıyordu (Mert, 29 Aralık). tekTon: siyah beyaz ya da tek renkli dünya. malzeme: o dünyada her şeyin yapıldığı şey; gözenek ve kumaş lifi yerine o anlatılır.
 * Adı değişen tarz eski işlerde bulunamaz: işler ve hazır senaryolar tarzı adıyla da saklar.
 * Çizilen her görünüm kare modeliyle (FLUX.2 klein) bir insanlı, bir hayvanlı hikâyede denendi; tutmayan görünüm buraya girmedi.
 */
import { karistir } from "./konu.js";
import { resimAdresi } from "./site_imza.js";
import { K } from "./tembel.js";

export const TARZLAR = {
  // ── Gerçekçi ──
  sinematik: { ad: "🎬 Sinematik", grup: "gercek", yon: "gerçekçi, duygusu güçlü kısa film", gorsel: "Real live-action film frame shot on 35mm, motivated natural light, soft highlight rolloff, shallow depth of field, visible skin pores, natural film grain, restrained color" },
  viral: { ad: "🔥 Viral", grup: "gercek", yon: "ilk saniyede şaşırtan, 'bu nasıl olur' dedirten tek bir görsel sürpriz", gorsel: "Real live-action film frame, motivated natural light, visible skin and surface texture, natural film grain, crisp focus on the subject" },
  duygu: { ad: "❤️ Duygusal", grup: "gercek", yon: "sözsüz de anlaşılan küçük bir iyilik, kavuşma veya cesaret anı", gorsel: "Real live-action drama film frame, 50mm lens, gentle handheld movement, soft warm light, natural skin tones, visible skin pores, natural film grain" },
  macera: { ad: "🧭 Macera", grup: "gercek", yon: "vahşi doğada ya da eski bir yapıda, her adımı tehlikeli bir yolculuk; aranan şey somut", gorsel: "Real live-action adventure film frame, sweeping natural landscape, warm natural sunlight, true-to-life colors, crisp detail, natural film grain" },
  korku: { ad: "😱 Korku / Gizem", grup: "gercek", yon: "kan ve şiddet olmadan, atmosferle geren gizem; ürküten şeyin sebebi sonunda somut ve şaşırtıcı çıkar", gorsel: "Real live-action thriller film frame, low-key light with readable detail in the shadows, cold muted colors, drifting mist, visible skin pores, film grain" },
  noir: { ad: "🕵️ Kara Film", grup: "gercek", tekTon: true, yon: "siyah beyaz bir gece şehrinde, 1940'larda geçen dedektif gizemi; küçük bir iz büyük yalanı açığa çıkarır", gorsel: "Real live-action 1940s film noir frame in black and white, hard side light, deep shadows, wet reflective streets, drifting smoke, film grain" },
  bilimkurgu: { ad: "🚀 Bilim Kurgu", grup: "gercek", yon: "uzay, gelecek veya teknoloji üzerine tek güçlü 'ya olsaydı' fikri", gorsel: "Real live-action science fiction film frame, practical light sources, thin haze, precise hard-surface detail, muted teal and amber palette, film grain" },
  neon: { ad: "🌃 Neon Şehir", grup: "gercek", yon: "yağmurlu bir gelecek şehrinin gecesinde kurye, tamirci ya da kaçak; hızlı ve gergin tek bir iş", gorsel: "Real live-action neon-lit night city film frame, wet streets, glowing magenta and cyan reflections, light rain, shallow depth of field, film grain" },
  kiyamet: { ad: "🏚 Kıyamet Sonrası", grup: "gercek", yon: "doğanın geri aldığı boş şehirlerde hayatta kalan birinin umutlu mücadelesi; elindeki son şey çok değerli", gorsel: "Real live-action post-apocalyptic film frame, overgrown ruins, pale hazy sunlight, rust and moss, muted colors, natural film grain" },
  western: { ad: "🤠 Vahşi Batı", grup: "gercek", yon: "çöl kasabasında ya da uçsuz bozkırda at, tren ve toz; silahla değil akılla kazanılan bir hesaplaşma", gorsel: "Real live-action western film frame, wide dusty landscape, hard dry desert sunlight, weathered wood and leather, true-to-life colors, natural film grain" },
  fantastik: { ad: "🐉 Fantastik", grup: "gercek", yon: "büyü, efsanevi yaratıklar ve keşif duygusu", gorsel: "Real live-action fantasy film frame, sweeping natural scale, soft natural backlight, real costume fabric and creature detail, true-to-life colors, film grain" },
  mitoloji: { ad: "🏛 Mitoloji", grup: "gercek", yon: "Türk, Yunan, Mısır veya İskandinav mitlerinden az bilinen bir an; mite sadık kal", gorsel: "Real live-action historical epic film frame, monumental scale, soft natural light, weathered stone and bronze, true-to-life colors, natural film grain" },
  tarih: { ad: "📜 Tarih", grup: "gercek", yon: "gerçek bir dönemin günlük yaşamından bir an; uydurma olay, tarih veya rakam verme", gorsel: "Real live-action period film frame, natural window and fire light, authentic materials and clothing, muted earthy colors, natural film grain" },
  seksen: { ad: "📼 80'ler Filmi", grup: "gercek", yon: "1980'lerde mahalle, bisiklet, kaset ve radyo; nostaljik ve sıcak bir çocukluk macerası", gorsel: "Real live-action 1980s film frame shot on vintage film stock, soft halation glow, warm faded colors, gentle haze, visible film grain" },
  doga: { ad: "🌍 Doğa Belgeseli", grup: "gercek", yon: "gerçek bir hayvan veya doğa olayı; bilimsel olarak doğru bilgi ver, emin olmadığın bilgiyi yazma", gorsel: "Real live-action wildlife documentary frame, long telephoto lens, shallow depth of field, natural light, true-to-life colors, fine natural texture and water detail" },
  asmr: { ad: "✨ Tatmin Edici", grup: "gercek", yon: "izlemesi rahatlatıcı, kusursuz tekrar eden veya dönüşen tek bir hareket", gorsel: "Real live-action macro film frame, glossy tactile materials, smooth continuous motion, clean seamless background, soft diffused light" },
  // ── 3D ve oyuncak ──
  pixar: { ad: "🧸 3D Animasyon", grup: "oyuncak", yon: "sıcak, esprili aile animasyonu; sevimli bir kahraman", gorsel: "High-end stylized 3D animated feature look, soft subsurface shading, expressive eyes, warm global illumination, clean detailed textures" },
  kil: { ad: "🏺 Hamur Animasyon", grup: "oyuncak", yon: "elle yoğrulmuş hamur kahramanların sakar ve sıcak macerası", malzeme: "plasticine with fingerprints", gorsel: "Animated claymation stop-motion look, sculpted plasticine figures with visible fingerprints, handmade miniature set, tactile clay texture, soft studio lamps" },
  kece: { ad: "🧶 Keçe Kukla", grup: "oyuncak", yon: "yünden ve keçeden küçük bir dünyada yumuşacık bir dostluk ya da kurtarma", malzeme: "felted wool and yarn", gorsel: "Animated felt and yarn puppet stop-motion look, needle-felted wool characters with button eyes, knitted props, cozy handmade set, soft warm light" },
  tugla: { ad: "🧱 Oyuncak Tuğla", grup: "oyuncak", yon: "her şeyi küçük plastik tuğlalardan bir dünyada hızlı ve komik bir görev", malzeme: "small glossy plastic bricks with studs", gorsel: "Animated toy brick world look, every character and object built from small glossy plastic building bricks, visible round studs, bright studio light" },
  ahsap: { ad: "🪵 Ahşap Oyuncak", grup: "oyuncak", yon: "oyulmuş tahta kahramanların eski bir atölyedeki gizli hayatı", malzeme: "hand-carved painted wood", gorsel: "Animated carved wood toy look, every face, hand, garment and rock carved from solid painted wood, strong wood grain and chisel marks, warm workshop light" },
  balon: { ad: "🎈 Balon Dünya", grup: "oyuncak", yon: "şişme balondan kahramanların patlamadan bitirmesi gereken bir iş", malzeme: "shiny inflated balloon", gorsel: "Animated glossy balloon look, every character and object made of shiny inflated balloons, soft studio light, playful candy colors" },
  izometrik: { ad: "🏝 Küçük Dünya", grup: "oyuncak", yon: "yukarıdan görünen minicik, eksiksiz bir dünyada büyük bir telaş", malzeme: "smooth pastel clay", gorsel: "Animated isometric 3D diorama look, tiny detailed world floating on a square block, soft clay-like materials, pastel colors, soft light" },
  mini: { ad: "🔬 Minyatür Dünya", grup: "oyuncak", yon: "günlük eşyaların içinde yaşayan minik insanlar veya dünyalar", gorsel: "Macro miniature diorama look, tilt-shift depth of field, tiny realistic props, soft studio light, tactile textures" },
  fener: { ad: "🤖 Son Fener (Pıt)", grup: "oyuncak", yon: "Sönmek üzere olan son fenerin başındaki küçük robot Pıt'ın yeni bir macerası; kahraman her zaman Pıt", karakter: "A knee-high round robot with a dented brushed-copper body, one large glowing amber eye, two short jointed arms, stubby legs and a frayed red wool scarf", gorsel: "Stylized 3D animated feature look, warm lantern glow against a cool blue night, soft volumetric fog, tender mood" },
  // ── Çizgi film ──
  anime: { ad: "🎌 Anime", grup: "cizgi", yon: "duygusal veya epik anime anı", gorsel: "Hand-painted anime film look, detailed painted backgrounds, crisp line art, luminous sky, vivid harmonious colors" },
  cizgi: { ad: "✏️ Çizgi Film", grup: "cizgi", yon: "abartılı hareketli, güldüren ve koşturan klasik çizgi film", malzeme: "flat cel-painted color with a clean ink outline", gorsel: "Animated 2D cartoon film look, bold clean black outlines, flat cel shading, big expressive eyes, bright saturated colors, simple painted backgrounds" },
  retro: { ad: "🎞 Eski Siyah Beyaz Çizgi Film", grup: "cizgi", tekTon: true, yon: "1930'ların siyah beyaz çizgi filmleri gibi lastik kollu, ritimli ve muzip", malzeme: "gray watercolor with an ink outline", gorsel: "Animated 1930s black and white cartoon look, hand-inked outlines, round pie-cut eyes, soft gray watercolor backgrounds, grainy vintage film" },
  cizgiroman: { ad: "💥 Çizgi Roman", grup: "cizgi", yon: "çizgi roman sayfasından fırlamış, güçlü ışık ve gölgeli bir kahramanlık", malzeme: "flat color with halftone dots and ink shadows", gorsel: "Animated comic book art look, heavy black ink shadows, halftone dots, dynamic bold outlines, punchy primary colors" },
  popart: { ad: "🟡 Pop Art", grup: "cizgi", yon: "parlak renkli, muzip ve şaşırtan bir şehir olayı", malzeme: "flat bold color with halftone dots", gorsel: "Animated pop art look, flat bold colors, thick black contour lines, halftone dots, bright yellow, red and blue" },
  golge: { ad: "🌗 Gölge Oyunu", grup: "cizgi", tekTon: true, yon: "ışıklı perdede siyah siluetlerle anlatılan eski bir masal", malzeme: "black cut paper silhouette", gorsel: "Animated shadow puppet theatre look, black paper silhouettes with cut-out details against a glowing warm backlit screen, amber light" },
  neoncizgi: { ad: "💡 Işık Çizgisi", grup: "cizgi", yon: "karanlıkta ışıktan çizilmiş bir dünyada sönmeden yetişilmesi gereken bir iş", malzeme: "glowing neon line", gorsel: "Animated neon line art look, everything drawn only as thin glowing neon outlines filled with deep black, bright cyan, magenta and yellow light, soft bloom" },
  // ── Resim sanatı ──
  suluboya: { ad: "🎨 Sulu Boya", grup: "resim", yon: "resimli masal kitabı gibi yumuşak, duygulu bir yolculuk", malzeme: "soft watercolor wash with loose ink lines", gorsel: "Animated watercolor storybook illustration look, loose ink lines, soft bleeding washes, visible paper texture, gentle pastel palette" },
  yagli: { ad: "🖼 Yağlı Boya", grup: "resim", yon: "tablonun içinde geçen, fırtınalı ve görkemli bir an", malzeme: "thick oil paint strokes", gorsel: "Animated oil painting look, thick visible brush strokes, rich impasto texture, swirling painted light, deep glowing colors on canvas" },
  karakalem: { ad: "✍️ Karakalem", grup: "resim", yon: "kurşun kalemle çizilmiş, tek renkli bir ayrıntısı olan hüzünlü ya da gizemli bir an", malzeme: "graphite hatching on paper", gorsel: "Animated charcoal and pencil drawing look, expressive graphite hatching, smudged shadows, textured cream paper, monochrome with one warm accent color" },
  tebesir: { ad: "🖍 Tebeşir Tahtası", grup: "resim", yon: "kara tahtada canlanan çocuksu ve zeki bir macera", malzeme: "dusty chalk strokes", gorsel: "Animated chalk drawing look on a dark green blackboard, dusty hand-drawn chalk strokes in white and soft pastel colors, smudged chalk powder" },
  kagit: { ad: "✂️ Kâğıt Kesme", grup: "resim", yon: "kat kat kâğıttan bir dünyada ince ve şaşırtan bir kaçış", malzeme: "layered cut cardstock", gorsel: "Animated layered paper cut-out look, every shape cut from colored cardstock, soft shadows between the paper layers, visible paper fibers" },
  origami: { ad: "🦢 Origami", grup: "resim", yon: "katlanmış kâğıttan canlıların rüzgâra ve suya karşı mücadelesi", malzeme: "folded crisp paper with sharp creases", gorsel: "Animated origami look, every character and object folded from crisp colored paper with sharp creases, paper scenery fills the frame edge to edge, soft studio light" },
  minyatur: { ad: "🕌 Osmanlı Minyatürü", grup: "resim", yon: "eski bir el yazmasının sayfasında geçen padişahlı, kervanlı ya da denizli bir olay; gerçek kişi adı yok", malzeme: "flat gouache with fine gold outlines", gorsel: "Animated Ottoman miniature painting look, scene fills the frame edge to edge, flat perspective, fine gold outlines, jewel-like gouache colors, stylized trees, curling clouds" },
  baski: { ad: "🌊 Japon Baskısı", grup: "resim", yon: "dev dalgalar, karlı köprüler ve sessiz bir cesaret", malzeme: "flat printed color with ink contours", gorsel: "Animated Japanese woodblock print look, scene fills the frame edge to edge, flat color blocks, elegant ink contours, textured handmade paper, stylized waves" },
  vitray: { ad: "🪟 Vitray", grup: "resim", yon: "renkli camdan bir dünyada ışığın peşinden giden eski bir efsane", malzeme: "translucent colored glass pieces", gorsel: "Animated stained glass look, bold dark lead lines between glowing translucent color pieces, sunlight shining through" },
  mozaik: { ad: "🟦 Mozaik", grup: "resim", yon: "antik bir duvar resminde canlanan deniz ya da kahraman hikâyesi", malzeme: "small colorful stone tiles", gorsel: "Animated ancient mosaic look, the whole image built from small colorful stone tiles, visible grout lines, golden accents" },
  nakis: { ad: "🧵 Nakış", grup: "resim", yon: "kumaşa işlenmiş bir dünyada sökülmeden tamamlanması gereken bir iş", malzeme: "raised colorful thread stitches", gorsel: "Animated embroidery look, scene fills the frame edge to edge, every shape stitched with thick colorful thread on linen fabric, visible stitches, raised yarn texture" },
  kum: { ad: "⏳ Kum Sanatı", grup: "resim", tekTon: true, yon: "ışıklı camda kumla çizilen, silinip yeniden doğan bir hikâye", malzeme: "fine golden sand", gorsel: "Animated sand art look, golden sand figures drawn on a glowing backlit glass table, soft grainy edges, amber light" },
  // ── Piksel ──
  piksel: { ad: "👾 Piksel Sanatı", grup: "piksel", yon: "eski macera oyunlarını andıran piksel dünyada cesur bir görev; skor, düğme ve oyun yazısı yok", malzeme: "flat blocks of square pixels", gorsel: "Animated 16-bit pixel art scene from a retro adventure game, large visible square pixels, crisp hard pixel edges, limited color palette, dithered shading" },
  pikselfilm: { ad: "🕹 Piksel Çizgi Film", grup: "piksel", yon: "büyük gözlü piksel kahramanların komik ve hareketli çizgi filmi", malzeme: "flat blocks of square pixels", gorsel: "Animated pixel art cartoon film, chunky expressive pixel characters with big eyes and thick dark pixel outlines, bright candy colors, layered pixel backgrounds" },
  gameboy: { ad: "🟩 Yeşil El Oyunu", grup: "piksel", tekTon: true, yon: "dört yeşil tonlu eski el oyunu gibi sade, zekice çözülen tek bir engel", malzeme: "flat olive green pixels", gorsel: "Animated olive green monochrome handheld game pixel art, only four shades of olive green, large square pixels, crisp hard pixel edges" },
  kup: { ad: "🧊 Küp Dünya", grup: "piksel", yon: "her şeyi küplerden bir dünyada kazma, kurma ve kaçış", malzeme: "small matte colored cubes", gorsel: "Animated voxel art look, the whole world and every character built from small colored cubes, soft global illumination, clean toy-like colors" },
  lowpoly: { ad: "🔺 Köşeli 3D", grup: "piksel", yon: "sade üçgen yüzeylerden, sakin ve geniş bir dünyada tek başına bir yolculuk", malzeme: "flat-shaded triangular facets", gorsel: "Animated low-poly 3D look, faceted flat-shaded triangles, simple geometric shapes, soft gradient lighting, clean pastel palette" },
};

/** Tarz seçme ekranının sekmeleri: otuzdan çok tarz tek sayfada boğar. */
export const GRUPLAR = { gercek: "🎥 Gerçekçi", oyuncak: "🧸 3D ve Oyuncak", cizgi: "✏️ Çizgi Film", resim: "🎨 Resim Sanatı", piksel: "👾 Piksel" };

/** Sekmedeki tarzların örnek kareleri; Telegram bir kez indirdiği adresi saklar, resim değişince sondaki sayı artar. */
export const ornekResmi = (env, grup) => resimAdresi(env, `tarz/${grup}.jpg`, 1);

/** Konunun türü. Çizilen görünümde her konuya ayrı bir tür düşer; Mert isterse tek tür seçer (/uret_tarz piksel komedi). */
export const TURLER = {
  komedi: { ad: "😂 Komedi", yon: "her çözümü yeni bir aksilik doğuran, sözsüz de güldüren hareketli komedi" },
  macera: { ad: "🧭 Macera", yon: "somut bir şeyin peşinde, her adımı tehlikeli bir yolculuk" },
  gizem: { ad: "🔍 Gizem", yon: "gözle görülen küçük bir izin peşinden giden, cevabı şaşırtan gizem" },
  duygu: { ad: "❤️ Duygu", yon: "küçük bir iyilik, kavuşma ya da cesaretle boğazı düğümleyen an" },
  kurtarma: { ad: "🛟 Kurtarma", yon: "biri ya da bir canlı için zamana karşı yapılan kurtarma" },
  masal: { ad: "🏰 Masal", yon: "tek bir büyülü kuralı olan, sonu beklenmedik masal" },
  uzay: { ad: "🚀 Uzay", yon: "başka bir gezegende, uzay gemisinde ya da gelecekte geçen olay" },
  urperti: { ad: "👻 Ürperti", yon: "korkutmadan geren, sonu tatlı ya da şaşırtıcı çıkan gece olayı" },
  yaris: { ad: "🏁 Yarış", yon: "başa baş giden bir yarış ya da kovalamaca; kazanan beklenmedik biçimde kazanır" },
  efsane: { ad: "🐉 Efsane", yon: "ejderha, dev ya da eski bir efsaneyle karşılaşan sıradan biri" },
  dostluk: { ad: "🤝 Dostluk", yon: "birbirine hiç benzemeyen iki kişinin ortak bir dertle dost olması" },
  icat: { ad: "⚙️ İcat", yon: "eldeki sıradan eşyalardan yapılan ve ilk denemede ters giden zekice bir düzenek" },
};

/** Gerçek çekim gibi görünmeyen tarz. Kare tarafı da aynı söze bakar (otonom_kareler.CIZIM). */
export const cizilenMi = (stil) => /animat|anime|miniature/i.test(stil?.gorsel || "");
/**
 * Rastgele'nin yapay zekâya sunduğu tarzlar. Hepsi birden yazılırsa model hep aynı üç dördünü seçiyor ve istek uzuyor: her seferinde
 * dokuz gerçekçi, beş çizilen tarz kurayla gelir, zamanla hepsinin sırası olur. konu: Mert'in kendi sözü; istediği görünüm kurada
 * çıkmayabilir, o zaman hepsi sunulur. agirlik: Mert'in sevdiği tarz kurada daha çok, bıraktığı daha az çıkar (tarzAgirligi).
 */
export const tarzAdaylari = (uygun, tarzlar = TARZLAR, konu = "", agirlik = () => 1) => {
  const [gercek, cizilen] = konu ? [99, 99] : [9, 5];
  const sira = karistir(Object.entries(tarzlar).filter(([k]) => k !== "fener" && uygun(k)), ([k]) => agirlik(k));
  return [...sira.filter(([, t]) => !cizilenMi(t)).slice(0, gercek), ...sira.filter(([, t]) => cizilenMi(t)).slice(0, cizilen)];
};
/**
 * Rastgele zevk öğrenir: "Bunu Bırak" denen konunun tarzı seyrekleşir, üretilen videonunki sıklaşır. İkisi de sınırlıdır: hiçbir tarz
 * dörtte birinden aza inmez, dört katından çoğa çıkmaz; bir kez bırakılan tarz kapanmaz, sevilen tarz ötekileri susturmaz.
 */
export const tarzAgirligi = (birakilan, uretilen) => (k) => {
  const say = (liste) => liste.filter((x) => x === k).length;
  return Math.min(4, Math.max(0.25, (1 + say(uretilen)) / (1 + say(birakilan))));
};
export const CIZGI_KONUSU =
  "Çizilen tarzda (animasyon, çizgi film, piksel, hamur, kâğıt gibi) dünya hayalî olabilir: kahraman yürüyen bir oyuncak, kardan adam, robot ya da giysili bir hayvan, yer bulut adası olabilir. " +
  "Orada da tek bir garip kural olur, olay tek bakışta anlaşılır, kahraman işini kendi bedeniyle yapar. ";
/** Konusu da çizgi dünyasından olabilen tarz: animede ve minyatürde kahraman insandır, Pıt'ınki bellidir. */
export const cizgiDunyasi = (k) => Object.hasOwn(TARZLAR, k || "") && cizilenMi(TARZLAR[k]) && !["anime", "mini", "fener"].includes(k);
/** Türü belli olmayan, her konuyu taşıyabilen görünüm. */
const turSuz = (k) => k === "sinematik" || k === "anime" || cizgiDunyasi(k);
export const turuOlur = (k) => !["doga", "asmr", "fener"].includes(k);
/** adet konunun türleri: istenen tür hepsinde aynıdır, istenmediyse her konuya başka tür düşer. */
export const turler = (tarzlar, istenen = "") => {
  const sira = karistir(Object.keys(TURLER));
  return tarzlar.map((t, i) => (Object.hasOwn(TURLER, istenen) && turuOlur(t) ? istenen : turSuz(t) ? sira[i % sira.length] : ""));
};

/** Hikâye yazarına: çizilen dünyada hareket ve duygu abartılır, mantık bozulmaz. */
export const CIZGI_DUNYASI =
  "Bu görünüm çizilmiş bir dünyadır: kahramanın işi abartılı ve hareketli, duygusu yüzünden ve bütün bedeninden okunur olsun; dünyanın tek garip kuralını ilk iki sahne göstersin, dönüş o kuraldan çıksın. ";
/** Tarzı kendisi seçen yazara: çizilen görünümler ancak adıyla istenince seçilir, listeleri kısadır. */
export const gorunumAnahtarlari = `Kullanıcı görünümü adıyla istediyse şunlardan biri: ${Object.entries(TARZLAR).filter(([, t]) => t.malzeme).map(([k, t]) => `"${k}" (${t.ad.replace(/^\S+ /, "")})`).join(", ")}.\n`;
const GERCEK_DOKU = K.i`\b(?:grit(?:ty)?|grim(?:e|y)|pores?|fib(?:er|re)s?|textures?|scuff\w*|photo(?:graphic|real\w*)|realistic|film grain|\d+ ?mm|(?:telephoto|wide-angle|macro) lens|depth of field|bokeh)\b`;
// Malzemeyi tek başına anlatmayan sözler: "with", "fine" ya da "stone" geçiyor diye "covered with fine grit" cümlesi on yedi tarzda kalıyordu
const SIRADAN = new Set("with hand small fine flat soft thick clean bold loose crisp sharp smooth glossy matte shiny color colored colorful black gray green golden stone".split(" "));
/** Çizilen dünyaya giren gerçek çekim sözü: deneme yazımında piksel robotun metali "covered in fine grit" çıktı. Kendi malzemesini anlatan cümle kalır. */
// Malzemesi yazılmayan çizim (3D animasyon, anime, minyatür, Pıt): eşyanın dokusu kalır, gerçek derinin gözeneği ve film greni girmez. 346. denemede 3D terzinin yüzüne "visible skin pores and fine facial hair" yazıldı.
const GERCEK_DERI = K.i`\b(?:skin pores?|pores|peach fuzz|(?:fine|tiny|individual|single)\s+(?:facial|vellus|arm|eyebrow)\s+hairs?|(?:natural |subtle |fine )?film grain|photo(?:graphic|real\w*))\b`;
export const yabanciDoku = (stil) => {
  if (!stil?.malzeme) return cizilenMi(stil) ? (c) => GERCEK_DERI.test(c) : () => false;
  const kendi = new RegExp(`\\b(?:${stil.malzeme.match(/[a-z]{4,}/g).filter((x) => !SIRADAN.has(x)).join("|")})`, "i");
  return (c) => GERCEK_DOKU.test(c) && !kendi.test(c);
};
// "A man in his mid 20s, young skin with visible pores" kâğıt kesme filmde bütün karelere girdi (349. deneme): tarifteki gerçek deri sözü de çizilen görünümde düşer, yüzün rengi ve biçimi kalır.
const TARIFTE_DERI = K.gi`(?:,?\s+(?:with|and|showing)|,)\s+(?:(?:clearly|slightly|finely|faintly|naturally)\s+)?(?:(?:visible|fine|natural|tiny|subtle|realistic|enlarged|open|real|detailed)\s+)*(?:skin\s+(?:pores?|texture)|pores?|peach\s+fuzz|(?:fine|tiny|individual)\s+(?:facial|vellus)\s+hairs?|film\s+grain)(?:\s+(?:on|across|over)\s+(?:his|her|its|the)\s+[a-z]+)?(?=[,.;]|\s+(?:and|with)\b|$)`;
export const tarifDerisiz = (p, stil) => {
  if (!p || (!stil?.malzeme && !cizilenMi(stil))) return p;
  const sil = (x) => (typeof x === "string" ? x.replace(TARIFTE_DERI, "") : x), yan = (k) => (k?.tarif ? { ...k, tarif: sil(k.tarif) } : k);
  return { ...p, karakter: sil(p.karakter), ikinci: yan(p.ikinci), ucuncu: yan(p.ucuncu) };
};
/** 4. madde: gerçek yüzeyin gözle ancak görülen ayrıntısı ya da çizilen dünyanın malzemesi. */
export const dokuMaddesi = (stil) =>
  stil?.malzeme
    ? `en yakın eşyanın "${stil.malzeme}" olduğunu gösteren tek sade ayrıntı; toz, çizik, pas, gözenek, lif gibi gerçek yüzey yazma`
    : cizilenMi(stil)
    ? "en yakın eşyanın çizilmiş tek sade ayrıntısı (ahşabın damarı, kumaşın dikişi, boyanın kenarı); yüz pürüzsüzdür, gözenek, yüz kılı, film greni yazma"
    : 'en yakın yüzeyin gözle ancak fark edilen tek gerçek ayrıntısı (gözenek, tüy telciği, pas, ahşabın lifi); yüzde ya da sakalda damla yazma, ip gibi donup kalır, "soaked" yeter';
/** Görüntü yönetmenine: gerçek çekim sözleri (gözenek, lens, film greni) çizilen görünümle çelişir, kare ikisinin arası çıkar. */
export const gorunumKurali = (stil) =>
  (stil?.malzeme
    ? `Bu görünüm gerçek çekim DEĞİLDİR: her şey "${stil.malzeme}" ile yapılmıştır. "photo", "realistic", "pores", "lens", "film grain" hiçbir alanda geçmez; karakterin yüzü, saçı ve giysisi büyük, sade ve düz renkli parçalarla tarif edilir.\n`
    : cizilenMi(stil)
    ? 'Bu görünüm gerçek çekim DEĞİLDİR: "photo", "realistic", "pores", "film grain" hiçbir alanda geçmez; yüz sade ve pürüzsüz tarif edilir, duygu kaştan, gözden ve ağızdan okunur.\n'
    : "") +
  // Siyah beyaz çizgi filmde "brown vest" yazan kahramanın yeleği gerçekten kahverengi çizildi
  (stil?.tekTon ? 'Bu görünüm tek tonludur: hiçbir alanda renk adı yazma, doygun renk isteme; yalnız "dark", "pale", "striped" gibi ton ve desen yaz, kahramanı biçimi ayırt etsin.\n' : "");
