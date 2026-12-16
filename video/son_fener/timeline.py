"""Shared timeline for 'SON FENER' (picture + sound)."""
import math, os
FPS = int(os.environ.get("FPS", 12))
SHOTS = [('s1',14),('s2',14),('s3',14),('s4',16),('s5',17),
         ('s6',15),('s7',18),('s8',12),('s9',15),('s10',15),
         ('s11',18),('s12',18),('s13',18),('s14',21),('s15',20),('s16',25),
         ('s17',18),('s18',17),('s19',20),('s20',20),('s21',20),('s22',20),('s23',15),
         ('s24',18),('s25',22),('s26',18),('s27',16),('s28',18),('s29',18),
         ('s30',18),('s31',17),('s32',15),('s33',18),('s34',12),('s35',10)]
START = {}
_t = 0
for n, d in SHOTS:
    START[n] = _t
    _t += d
TOTAL = _t  # 600
NFRAMES = TOTAL * FPS

LIGHTNING = [93.0, 97.5, 101.2, 105.0, 111.0, 116.0, 124.0, 130.0,
             443.0, 447.5, 452.0, 456.0, 461.0, 467.0, 472.0, 477.0, 483.0]

def flash(T):
    v = 0.0
    for t0 in LIGHTNING:
        d = T - t0
        if 0 <= d < 1.2:
            v = max(v, math.exp(-d * 5) * (0.55 + 0.45 * math.cos(d * 38)))
    return v

CAPTIONS = [
    (15, 21, "Bulut denizinin ortasında\nküçük bir fener bekçisi yaşardı."),
    (29, 35, "Adı Pıt'tı."),
    (36, 41.5, "Her gece feneri yakar,\nyolunu kaybedenlere yol gösterirdi."),
    (44, 51, "Gökyüzü gezginleri\nonun ışığıyla evlerini bulurdu."),
    (77, 83, "Ama bir gece fırtına geldi."),
    (122, 127, "Fener söndü."),
    (137, 145, "Işık olmayınca\ngezginler yollarını kaybetti."),
    (158, 166, "O sabah Pıt, ufka düşen\nbir yıldız gördü."),
    (170, 177, "Belki fener\nyeniden yanabilirdi."),
    (189, 196, "Küçük balonuna bindi\nve yola çıktı."),
    (247, 256, "Günlerce uçtu.\nHiç görmediği adaların yanından geçti."),
    (273, 281, "Sonunda ışıldayan\nbir adaya vardı."),
    (328, 337, "Yıldız oradaydı.\nKristallerin arasına sıkışmış,\nsönmek üzereydi."),
    (349, 357, "Pıt ne kadar uğraştıysa da\nonu kurtaramadı."),
    (368, 376, "Sonra kendi ışığını\nyıldıza verdi."),
    (402, 410, "Yıldız uyandı.\nBirlikte eve doğru yola çıktılar."),
    (442, 450, "Ama Pıt'ın ışığı azalmıştı\nve fırtına geri dönmüştü."),
    (478, 486, "Bu kez yıldız\nonu bırakmadı."),
    (533, 541, "Ve fener yeniden yandı."),
    (552, 559.5, "Işığını veren,\nkaranlıkta kalmaz."),
]
TITLES = [(3.5, 10, "SON FENER", "özgün bir kısa film"), (591.5, 599, "SON", "Blender + Python ile üretildi")]
