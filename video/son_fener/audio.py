"""Procedural score + sound design for SON FENER. Everything is synthesized with numpy."""
import numpy as np, math, os, sys, wave
from scipy import signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from timeline import *

SR = 44100
N = TOTAL * SR
rng = np.random.default_rng(5)
MUS = np.zeros((2, N), np.float32)   # music (gets reverb)
SFX = np.zeros((2, N), np.float32)   # effects (light reverb)
DRY = np.zeros((2, N), np.float32)   # dry ambiences

def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)
def add(bus, t0, sig, pan=0.0, gain=1.0):
    i = int(t0 * SR)
    if i >= N or i + len(sig) <= 0: return
    if i < 0: sig = sig[-i:]; i = 0
    sig = sig[:N - i]
    l = math.cos((pan + 1) * math.pi / 4) * gain; r = math.sin((pan + 1) * math.pi / 4) * gain
    bus[0, i:i + len(sig)] += sig * l; bus[1, i:i + len(sig)] += sig * r
def tt(d): return np.arange(int(d * SR), dtype=np.float32) / SR
def adsr(n, a, d, s, r):
    e = np.ones(n, np.float32) * s
    na, nd, nr = int(a * SR), int(d * SR), int(r * SR)
    na = min(na, n); e[:na] = np.linspace(0, 1, na, dtype=np.float32)
    nd = min(nd, n - na); e[na:na + nd] = np.linspace(1, s, nd, dtype=np.float32)
    nr = min(nr, n)
    if nr > 0: e[-nr:] *= np.linspace(1, 0, nr, dtype=np.float32)
    return e

# ---------------------------------------------------------------- instruments
def pad(m, dur, vel=1.0, bright=5):
    f = mtof(m); t = tt(dur + 1.8); o = np.zeros_like(t)
    for det in (-0.006, 0.0, 0.007):
        ph = rng.uniform(0, 6.28)
        for h in range(1, bright + 1):
            if f * h > 9000: break
            o += np.sin(2 * np.pi * f * h * (1 + det) * t + ph * h) / (h ** 1.5)
    o *= 1 + 0.08 * np.sin(2 * np.pi * 0.23 * t + rng.uniform(0, 6))
    return o * adsr(len(t), min(1.4, dur * 0.4), 0.5, 0.85, 1.7) * 0.11 * vel
def box(m, dur=1.6, vel=1.0):  # music box / kalimba
    f = mtof(m); t = tt(max(dur, 1.2) + 0.8)
    o = np.sin(2 * np.pi * f * t) + 0.45 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 4) + 0.3 * np.sin(2 * np.pi * 4.07 * f * t) * np.exp(-t * 9)
    o += 0.12 * np.sin(2 * np.pi * 6.2 * f * t) * np.exp(-t * 16)
    return o * np.exp(-t * 2.6) * adsr(len(t), 0.003, 0.01, 1, 0.3) * 0.32 * vel
def bell(m, dur=3.0, vel=1.0):
    f = mtof(m); t = tt(dur + 1.0); o = np.zeros_like(t)
    for ratio, a, dk in ((1, 1, 1.3), (2.0, 0.45, 2.0), (2.76, 0.35, 2.6), (5.4, 0.2, 4.5), (8.93, 0.1, 7)):
        if f * ratio < 14000: o += a * np.sin(2 * np.pi * f * ratio * t + rng.uniform(0, 6)) * np.exp(-t * dk)
    return o * adsr(len(t), 0.004, 0.01, 1, 0.5) * 0.2 * vel
def bass(m, dur, vel=1.0):
    f = mtof(m); t = tt(dur + 0.3)
    o = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) + 0.12 * np.sin(2 * np.pi * 3 * f * t)
    return o * adsr(len(t), 0.03, 0.3, 0.75, 0.3) * 0.3 * vel
def strings(m, dur, vel=1.0):
    f = mtof(m); t = tt(dur + 1.0); vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t) * np.clip(t / 0.8, 0, 1); o = np.zeros_like(t)
    ph = 2 * np.pi * f * np.cumsum(vib) / SR
    for h in range(1, 9):
        if f * h > 8000: break
        o += np.sin(h * ph + rng.uniform(0, 6)) / h
    return o * adsr(len(t), 0.35, 0.3, 0.9, 0.9) * 0.1 * vel
def drum(kind, vel=1.0):
    if kind == 'kick':
        t = tt(0.5); f = 45 + 90 * np.exp(-t * 28); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 7) * 0.6 * vel
    if kind == 'timp':
        t = tt(2.2); f = 62 + 25 * np.exp(-t * 20); o = np.sin(2 * np.pi * np.cumsum(f) / SR) + 0.4 * np.sin(2 * np.pi * 1.5 * np.cumsum(f) / SR)
        return o * np.exp(-t * 2.2) * 0.6 * vel
    t = tt(0.12); n = rng.standard_normal(len(t)).astype(np.float32)
    b, a = signal.butter(2, 5000 / (SR / 2), 'high'); return signal.lfilter(b, a, n) * np.exp(-t * 45) * 0.12 * vel

Q = dict(M=(0, 4, 7), m=(0, 3, 7), sus=(0, 5, 7), M7=(0, 4, 7, 11), m7=(0, 3, 7, 10), ly=(0, 4, 6, 7), dim=(0, 3, 6))
def section(t0, bars, bpm, chords, melody=None, mel_inst=box, mel_gain=1.0, pad_gain=1.0, arp=0.0, bass_gain=0.0, perc=0.0, mel_oct=0,
            fade_in=0.0, fade_out=0.0, strings_gain=0.0, bell_double=0.0, beats=4):
    """chords: list of (root_midi, quality) per bar (cycled); melody: list of bars, each [(midi or None, beats), ...]"""
    beat = 60.0 / bpm; bar = beat * beats; total = bars * bar
    def g(t):  # section gain envelope
        v = 1.0
        if fade_in > 0: v *= min(1, max(0, (t - t0) / fade_in))
        if fade_out > 0: v *= min(1, max(0, (t0 + total - t) / fade_out))
        return v
    for b in range(bars):
        tb = t0 + b * bar; root, q = chords[b % len(chords)]; iv = Q[q]; gg = g(tb + bar / 2)
        if gg <= 0.001: continue
        if pad_gain > 0:
            for k, i in enumerate(iv): add(MUS, tb, pad(root + i, bar, pad_gain * gg), pan=(-0.5, 0.5, 0.0, 0.3)[k % 4])
            add(MUS, tb, pad(root - 12, bar, pad_gain * gg * 0.8, bright=3), pan=0)
        if strings_gain > 0:
            for k, i in enumerate(iv): add(MUS, tb, strings(root + 12 + i, bar, strings_gain * gg), pan=(-0.6, 0.6, 0.1, -0.2)[k % 4])
        if bass_gain > 0:
            add(MUS, tb, bass(root - 24, beat * 1.8, bass_gain * gg)); add(MUS, tb + beat * 2, bass(root - 24 + 7 if beats == 4 else root - 24, beat * 1.6, bass_gain * gg * 0.8))
        if arp > 0:
            notes = [root, root + iv[2], root + 12, root + iv[1] + 12, root + iv[2] + 12, root + iv[1] + 12, root + 12, root + iv[2]]
            for k in range(beats * 2):
                add(MUS, tb + k * beat / 2, box(notes[k % 8] , 0.5, arp * gg * (1.0 if k % 2 == 0 else 0.7)), pan=0.5 * math.sin(k * 1.3))
        if perc > 0:
            for k in range(beats):
                if k in (0, 2): add(MUS, tb + k * beat, drum('kick', perc * gg * (1 if k == 0 else 0.7)))
                add(MUS, tb + k * beat + beat / 2, drum('hat', perc * gg), pan=0.3)
                add(MUS, tb + k * beat, drum('hat', perc * gg * 0.5), pan=-0.3)
        if melody:
            mb = melody[b % len(melody)]; pos = 0.0
            for m, bt in mb:
                if m is not None:
                    tn = tb + pos * beat
                    add(MUS, tn, mel_inst(m + mel_oct, bt * beat, mel_gain * g(tn)), pan=-0.15)
                    if bell_double > 0: add(MUS, tn, bell(m + mel_oct + 12, bt * beat, bell_double * g(tn)), pan=0.3)
                pos += bt
    return t0 + total

# note names
D4, E4, Fs4, G4, A4, B4 = 62, 64, 66, 67, 69, 71
C5, Cs5, D5, E5, F5, Fs5, G5, A5, Bb5, B5 = 72, 73, 74, 76, 77, 78, 79, 81, 82, 83
C6, Cs6, D6, E6, Fs6, G6 = 84, 85, 86, 88, 90, 91
THEME = [[(Fs5, 1), (A5, 1), (D6, 2)], [(B5, 1), (A5, 1), (Fs5, 2)], [(G5, 1), (B5, 1), (D6, 1), (B5, 1)], [(A5, 3), (E5, 1)],
         [(Fs5, 1), (A5, 1), (D6, 1), (E6, 1)], [(Fs6, 2), (D6, 1), (B5, 1)], [(G5, 1), (A5, 1), (B5, 1), (G5, 1)], [(A5, 2), (E5, 1), (Cs5, 1)]]
THEME_END = [[(Fs5, 1), (A5, 1), (D6, 1), (E6, 1)], [(Fs6, 2), (D6, 1), (B5, 1)], [(G5, 1), (B5, 1), (A5, 1), (E5, 1)], [(D5, 4)]]
CH_A = [(50, 'M'), (47, 'm'), (43, 'M'), (45, 'M')]           # D Bm G A
THEME_MIN = [[(F5, 1), (A5, 1), (D6, 2)], [(Bb5, 1), (A5, 1), (F5, 2)], [(G5, 1), (Bb5, 1), (A5, 2)], [(E5, 3), (None, 1)]]
CH_MIN = [(50, 'm'), (46, 'M'), (43, 'm'), (45, 'M')]          # Dm Bb Gm A
JOUR = [[(D5, 1), (G5, 1), (B5, 1.5), (A5, .5)], [(G5, 1), (E5, 1), (G5, 2)], [(E5, 1), (G5, 1), (C6, 1.5), (B5, .5)], [(A5, 2), (D5, 1), (Fs5, 1)],
        [(D5, 1), (G5, 1), (B5, 1), (D6, 1)], [(E6, 1.5), (D6, .5), (B5, 2)], [(C6, 1), (B5, 1), (A5, 1), (G5, 1)], [(A5, 3), (None, 1)]]
CH_J = [(43, 'M'), (40, 'm'), (48, 'M'), (50, 'M')]            # G Em C D
RET = [[(Fs5, 1), (B5, 1), (D6, 2)], [(B5, 1), (G5, 1), (B5, 2)], [(A5, 1), (D6, 1), (Fs6, 1.5), (E6, .5)], [(E6, 2), (Cs6, 1), (A5, 1)]]
CH_R = [(47, 'm'), (43, 'M'), (50, 'M'), (45, 'M')]            # Bm G D A

def score():
    # --- Act 1 (0-75): bpm 66 -> bar 3.636s
    section(0.5, 4, 66, CH_A, pad_gain=0.9, fade_in=4)                                   # 0.5-15
    for i, m in enumerate((A5, D6, Fs6, E6, D6, A5)): add(MUS, 3.5 + i * 1.82, bell(m, 3, 0.55), pan=0.4 * (-1) ** i)
    section(15.05, 8, 66, CH_A, THEME, pad_gain=0.9, mel_gain=1.0, bass_gain=0.5)         # 15-44.1
    section(44.14, 8, 66, CH_A, THEME, pad_gain=0.9, mel_gain=1.0, bass_gain=0.6, arp=0.35, bell_double=0.25, fade_out=5)  # -73.2
    # --- Act 2 (75-150): storm
    for t0, d, m, v in ((72, 22, 38, 1.0), (72, 22, 45, 0.6), (92, 30, 38, 1.4), (92, 30, 44, 0.9), (92, 30, 51, 0.5), (108, 14, 37, 1.2)):
        add(MUS, t0, pad(m, d, v, bright=8) * np.clip(tt(d + 1.8) / 6, 0, 1), pan=0)
    for i in range(18):  # restless low pulse
        t0 = 90 + i * 1.1; add(MUS, t0, bass(26, 0.5, 0.7 + 0.03 * i)); add(MUS, t0 + 0.55, bass(26, 0.3, 0.4))
    for i, m in enumerate((74, 73, 70, 69, 67, 66, 63, 62)): add(MUS, 96 + i * 1.65, strings(m + 12, 1.6, 0.9), pan=0.3)
    section(122.0, 4, 50, CH_MIN, THEME_MIN, pad_gain=0.55, mel_gain=0.8, fade_in=3)       # 122-141.2 lament
    add(MUS, 141.5, pad(50, 7, 0.6)); add(MUS, 141.5, pad(57, 7, 0.5)); add(MUS, 141.5, box(D5, 3, 0.6))
    # --- Act 3 (150-270): hope + journey
    section(150.5, 4, 66, [(43, 'M'), (45, 'M'), (47, 'm'), (45, 'sus')], pad_gain=0.8, fade_in=3)   # 150.5-165
    for i, m in enumerate((D5, G5, A5, D6, E6, Fs6)): add(MUS, 158.3 + i * 0.6, box(m, 1.2, 0.8), pan=0.3 * (-1) ** i)
    section(165.5, 8, 96, CH_J, None, pad_gain=0.7, arp=0.5, bass_gain=0.4, fade_in=6)               # 165.5-185.5
    section(185.5, 16, 96, CH_J, JOUR, pad_gain=0.8, arp=0.5, bass_gain=0.7, perc=0.7, mel_gain=1.0)  # -225.5
    section(225.5, 8, 96, CH_J, JOUR, pad_gain=0.8, arp=0.35, bass_gain=0.5, mel_gain=0.9, mel_inst=bell, mel_oct=0)   # -245.5 (close-up, lighter)
    section(245.5, 8, 96, CH_J, JOUR, pad_gain=0.9, arp=0.5, bass_gain=0.7, perc=0.6, mel_gain=1.0, strings_gain=0.5, fade_out=6)  # -265.5
    add(MUS, 263, pad(52, 9, 0.7)); add(MUS, 263, pad(59, 9, 0.5))
    # --- Act 4 (270-400): crystal island (E lydian)
    section(270.0, 12, 48, [(52, 'ly'), (54, 'M'), (52, 'ly'), (49, 'm')], pad_gain=0.75, fade_in=4)   # bar=5s -> 270-330
    lyd = [64, 66, 68, 70, 71, 73, 75, 76, 78, 80, 83]
    t = 274.0
    while t < 345:
        add(MUS, t, bell(int(rng.choice(lyd)) + (12 if rng.random() < 0.4 else 0), 3.5, rng.uniform(0.3, 0.6)), pan=rng.uniform(-0.8, 0.8)); t += rng.choice((0.625, 1.25, 1.25, 2.5))
    section(330.0, 7, 48, [(49, 'm'), (45, 'M'), (52, 'M'), (47, 'sus')], [[(Cs6 - 12, 2), (E5, 1), (None, 1)], [(Cs6 - 12, 1), (B4, 1), (A4, 2)], [(B4, 2), (E5, 2)], [(Fs5, 3), (None, 1)]],
            pad_gain=0.7, mel_gain=0.7)                                                               # 330-365 (trapped / failure)
    # the giving: long crescendo 365-385
    for k, (root, q) in enumerate([(52, 'M'), (49, 'm'), (45, 'M'), (47, 'M')]):
        tb = 365 + k * 5; v = 0.5 + 0.25 * k
        for i in Q[q]: add(MUS, tb, pad(root + i, 5, v)); add(MUS, tb, strings(root + 12 + i, 5, v * 0.9))
        add(MUS, tb, bass(root - 24, 4.5, 0.5 + 0.15 * k))
        for j in range(8 + 4 * k):
            add(MUS, tb + j * 5 / (8 + 4 * k), box(root + 12 + Q[q][j % 3] + 12 * (j // 3 % 2), 0.5, 0.35 + 0.1 * k), pan=0.6 * math.sin(j))
    E_TH = [[(m + 2 if m else None, b) for m, b in bar] for bar in THEME_END]
    section(385.0, 4, 80, [(52, 'M'), (49, 'm'), (45, 'M'), (52, 'M')], E_TH, pad_gain=1.0, mel_gain=1.0, bass_gain=0.7, bell_double=0.45, strings_gain=0.7, arp=0.4)  # 385-397
    add(MUS, 397, pad(52, 4, 0.7)); add(MUS, 397, pad(59, 4, 0.5)); add(MUS, 397, bell(76, 4, 0.5))
    # --- Act 5 (400-510): return
    section(401.0, 12, 84, CH_R, RET, pad_gain=0.8, arp=0.4, bass_gain=0.6, mel_gain=0.9, perc=0.4, fade_in=3, fade_out=6)   # bar 2.857 -> 401-435.3
    for t0, d, m, v in ((434, 26, 35, 1.2), (434, 26, 42, 0.7), (445, 30, 41, 0.9), (456, 20, 34, 1.3), (456, 20, 46, 0.6)):
        add(MUS, t0, pad(m, d, v, bright=8) * np.clip(tt(d + 1.8) / 6, 0, 1))
    for i in range(22): add(MUS, 441 + i * 0.9, bass(23, 0.4, 0.75)); add(MUS, 441.45 + i * 0.9, bass(23, 0.25, 0.4))
    for i, m in enumerate((78, 77, 74, 73, 71, 70, 66)): add(MUS, 446 + i * 1.7, strings(m, 1.7, 0.8), pan=-0.3)
    # eyes go out: slowing heartbeat + dying theme
    tb = 459.0; gap = 0.8
    for i in range(12): add(MUS, tb, bass(26, 0.3, 0.9 - 0.06 * i)); add(MUS, tb + 0.22, bass(26, 0.2, 0.5 - 0.035 * i)); tb += gap; gap *= 1.09
    for i, (m, tq) in enumerate(((Fs5, 462), (A5, 463.4), (D6, 465.2), (B5, 467.6), (A5, 470.5))): add(MUS, tq, box(m - 12, 2, 0.6 - 0.09 * i))
    # the star lifts the balloon: 477-492
    for k, (root, q) in enumerate([(43, 'M'), (45, 'M'), (47, 'm'), (50, 'M'), (50, 'M')]):
        tb = 477 + k * 3; v = 0.6 + 0.2 * k
        for i in Q[q]: add(MUS, tb, pad(root + i, 3, v)); add(MUS, tb, strings(root + 12 + i, 3, v))
        add(MUS, tb, bass(root - 24, 2.8, 0.7 + 0.1 * k)); add(MUS, tb, drum('timp', 0.5 + 0.12 * k))
        for j in range(12): add(MUS, tb + j * 0.25, box(root + 12 + Q[q][j % 3] + 12 * (j // 3 % 2), 0.4, 0.3 + 0.08 * k), pan=0.6 * math.sin(j))
    section(492.0, 5, 66, [(50, 'M'), (43, 'M'), (50, 'M'), (45, 'sus'), (45, 'M')], [[(D6, 2), (A5, 2)], [(B5, 2), (G5, 2)], [(A5, 2), (Fs5, 2)], [(E5, 4)], [(None, 4)]],
            pad_gain=0.85, mel_gain=0.7, mel_inst=bell, fade_out=4)                                         # 492-510.2
    # --- Act 6 (510-600): the light
    section(510.5, 5, 66, [(50, 'sus'), (50, 'M'), (43, 'M'), (45, 'sus'), (45, 'sus')], [[(None, 4)], [(Fs5, 1), (A5, 1), (D6, 2)], [(None, 4)], [(G5, 1), (B5, 1), (A5, 2)], [(None, 4)]],
            pad_gain=0.6, mel_gain=0.6, fade_in=2, fade_out=2.5)                                            # 510.5-528.7
    for i, m in enumerate((57, 62, 66, 69, 74, 78, 81, 86, 90)): add(MUS, 529.0 + i * 0.22, box(m, 0.6, 0.4 + 0.07 * i), pan=0.5 * (-1) ** i)
    for m in (38, 50, 57, 62, 66, 69, 74, 78, 86): add(MUS, 531.0, bell(m, 6, 0.8), pan=rng.uniform(-0.6, 0.6)); add(MUS, 531.0, strings(m, 5, 0.8))
    add(MUS, 531.0, drum('timp', 1.3)); add(MUS, 531.0, bass(26, 4, 1.2))
    section(534.6, 8, 66, CH_A, THEME, pad_gain=1.0, mel_gain=1.0, bass_gain=0.8, arp=0.45, bell_double=0.45, strings_gain=0.75, perc=0.35)   # 534.6-563.7
    section(563.7, 4, 66, CH_A, THEME_END, pad_gain=1.0, mel_gain=1.0, bass_gain=0.8, arp=0.4, bell_double=0.5, strings_gain=0.8)             # -578.2
    section(578.24, 4, 66, [(50, 'M'), (43, 'M'), (50, 'M'), (50, 'M')], [[(Fs5, 1), (A5, 1), (D6, 2)], [(B5, 2), (G5, 2)], [(A5, 2), (Fs5, 2)], [(D5, 4)]],
            pad_gain=0.8, mel_gain=0.75, fade_out=9)                                                         # -592.8
    for m in (50, 62, 69, 74, 78): add(MUS, 592.5, bell(m, 6, 0.45), pan=rng.uniform(-0.5, 0.5))

# ---------------------------------------------------------------- sound design
def noise(n): return rng.standard_normal(n).astype(np.float32)
def filt(x, lo=None, hi=None, order=2):
    if lo and hi: b, a = signal.butter(order, [lo / (SR / 2), hi / (SR / 2)], 'band')
    elif lo: b, a = signal.butter(order, lo / (SR / 2), 'high')
    else: b, a = signal.butter(order, hi / (SR / 2), 'low')
    return signal.lfilter(b, a, x).astype(np.float32)
def curve(points):
    """piecewise-linear envelope over the whole film from [(t, v), ...]"""
    ts = np.array([p[0] for p in points]); vs = np.array([p[1] for p in points])
    return np.interp(np.arange(N, dtype=np.float32) / SR, ts, vs).astype(np.float32)

def ambience():
    wind = curve([(0, .18), (70, .18), (78, .5), (90, 1.0), (132, 1.0), (146, .3), (186, .3), (190, .45), (268, .45), (288, .2), (400, .2), (404, .4),
                  (438, .45), (446, 1.0), (488, 1.0), (496, .35), (512, .22), (600, .18)])
    for ch, (lo, hi, lf) in enumerate(((180, 700, 0.11), (220, 900, 0.13))):
        x = filt(noise(N), lo, hi); lfo = 0.65 + 0.35 * np.sin(2 * np.pi * lf * np.arange(N, dtype=np.float32) / SR + ch * 1.7) * np.sin(2 * np.pi * 0.037 * np.arange(N, dtype=np.float32) / SR + ch)
        hiw = filt(noise(N), 900, 2600) * np.clip(wind - 0.5, 0, 1) * 0.5      # howl layer in storms
        DRY[ch] += (x * lfo * wind * 0.55 + hiw * lfo * 0.4)
    rain = curve([(0, 0), (86, 0), (94, 1), (132, 1), (140, 0), (441, 0), (447, 1), (486, 1), (495, 0), (600, 0)])
    for ch in range(2): DRY[ch] += filt(noise(N), 2500, None) * rain * 0.11 + filt(noise(N), 400, 1500) * rain * 0.05
    hum = curve([(0, 0), (2, 1), (110.9, 1), (112.5, 0), (530.5, 0), (532, 1), (592, 1), (599, 0)])   # lamp hum, sweeps with the beam
    tn = np.arange(N, dtype=np.float32) / SR
    h = (np.sin(2 * np.pi * 55 * tn) + 0.5 * np.sin(2 * np.pi * 110.3 * tn) + 0.2 * np.sin(2 * np.pi * 165 * tn)) * hum * 0.045
    DRY[0] += h * (0.75 + 0.25 * np.sin(0.9 * tn)); DRY[1] += h * (0.75 - 0.25 * np.sin(0.9 * tn))
    cry = curve([(0, 0), (272, 0), (290, .6), (365, .6), (385, 1.3), (400, .8), (418, 0), (600, 0)])      # crystal shimmer
    sh = np.zeros(N, np.float32)
    for f in (1318, 1661, 1976, 2489, 2960): sh += np.sin(2 * np.pi * f * tn + rng.uniform(0, 6)) * (0.5 + 0.5 * np.sin(2 * np.pi * rng.uniform(0.1, 0.4) * tn + rng.uniform(0, 6)))
    SFX[0] += sh * cry * 0.012; SFX[1] += np.roll(sh, 4000) * cry * 0.012

def thunder(t0, big=1.0):
    d = 4.5; t = tt(d); n = noise(len(t))
    rumble = filt(n, None, 110) * np.exp(-t * 0.9) * (1 + 0.5 * np.sin(2 * np.pi * 3.1 * t)) * 5
    crack = filt(n, 300, 3000) * np.exp(-t * 9) * 1.2
    add(SFX, t0 + 0.12, (rumble + crack) * 0.5 * big, pan=rng.uniform(-0.4, 0.4))

def beep(t0, notes, dur=0.11, gain=1.0, glide=0.0, pan=0.0):
    """robot voice: list of midi notes; little FM chirps"""
    for i, m in enumerate(notes):
        t = tt(dur); f = mtof(m) * (1 + glide * t / dur)
        ph = 2 * np.pi * np.cumsum(f) / SR
        o = np.sin(ph + 0.8 * np.sin(2 * ph)) + 0.25 * np.sign(np.sin(ph)) * np.exp(-t * 20)
        add(SFX, t0 + i * dur * 1.15, o * adsr(len(t), 0.005, 0.02, 0.8, 0.03) * 0.09 * gain, pan=pan)
def glide(t0, f0, f1, dur, gain=1.0, vib=0.0):
    t = tt(dur); f = f0 * (f1 / f0) ** (t / dur) * (1 + vib * np.sin(2 * np.pi * 9 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR; o = np.sin(ph) + 0.3 * np.sin(2 * ph)
    add(SFX, t0, o * adsr(len(t), 0.02, 0.05, 0.9, min(0.5, dur * 0.4)) * 0.08 * gain)
def steps(s0, a, b, rate, gain=1.0):
    k = math.ceil((a * rate - math.pi / 2) / math.pi)
    while True:
        tl = (math.pi / 2 + k * math.pi) / rate
        if tl >= b: break
        tq = tt(0.09); o = filt(noise(len(tq)), 700, 2600) * np.exp(-tq * 60) * 0.5 + np.sin(2 * np.pi * 95 * tq) * np.exp(-tq * 40) * 0.5
        add(SFX, s0 + tl, o * 0.22 * gain, pan=0.25 * (-1) ** k); k += 1
def whoosh(t0, dur, gain=1.0, lo=150, hi=1200):
    t = tt(dur); o = filt(noise(len(t)), lo, hi) * np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.5
    add(SFX, t0, o * 0.35 * gain)
def twinkle(t0, t1, density, gain=1.0, base=84):
    t = t0
    while t < t1:
        add(SFX, t, bell(base + int(rng.choice((0, 2, 4, 7, 9, 12, 14, 16))), 1.2, 0.22 * gain), pan=rng.uniform(-0.8, 0.8)); t += rng.exponential(1.0 / density)

def effects():
    for t0 in LIGHTNING: thunder(t0, 1.8 if t0 == 111.0 else rng.uniform(0.7, 1.1))
    # footsteps (shot start + local window, walk phase rate)
    S_ = START
    for sh, a, b, r in (('s2', 0, 14, 5.5), ('s6', 3.5, 6, 6), ('s9', 0.5, 4.5, 10), ('s12', 0.5, 5, 6), ('s19', 0.5, 17, 4.5), ('s21', 0.5, 2, 6), ('s21', 11.5, 13.5, 6),
                        ('s22', 1.5, 3.5, 6), ('s23', 1, 3, 6)):
        steps(S_[sh], a, b, r)
    # robot voice
    beep(30.5, (76, 81, 88)); beep(36.0, (83, 88, 86, 91), gain=0.9); beep(48.5, (81, 86, 90)); beep(53.0, (88, 86))
    beep(79.0, (74, 73), dur=0.16); beep(84.0, (79, 73, 79, 73), dur=0.09); beep(101, (70, 69), dur=0.2)
    beep(112.6, (85, 79, 73, 67), dur=0.1); beep(125.5, (72, 70), dur=0.25, glide=-0.1); beep(131.0, (67, 65, 62), dur=0.3, glide=-0.08, gain=0.8)
    beep(158.6, (76, 83), dur=0.12); beep(160.0, (79, 83, 86, 91), dur=0.09); beep(162.2, (88, 91, 88, 91, 95), dur=0.08)
    beep(171.5, (81, 86)); beep(181.2, (83, 88, 91)); beep(183.6, (86, 91, 95, 98), dur=0.09)
    beep(189.0, (88, 91, 95)); beep(234.5, (83, 86, 90)); beep(236.0, (90, 88, 93)); beep(252, (84, 88))
    beep(276.0, (79, 86), dur=0.18); beep(299.5, (81, 84, 88)); beep(311.0, (84, 83), dur=0.15); beep(318.0, (86, 90), dur=0.15)
    beep(327.0, (76, 83), dur=0.2); beep(334.0, (79, 78, 76), dur=0.22, glide=-0.05)
    for i in range(6): beep(347.3 + i * 1.26, (55 + (i % 2) * 2,), dur=0.35, glide=0.08, gain=0.9)       # pushing effort
    beep(357.5, (67, 62, 57), dur=0.25, glide=-0.1); beep(361.5, (64, 60), dur=0.4, glide=-0.1, gain=0.7)
    beep(368.8, (72, 76, 79), dur=0.2, gain=0.8); glide(370.0, 500, 1500, 10.0, 0.5, vib=0.01)                     # the giving
    beep(387.0, (84, 88, 91, 96), dur=0.1, gain=0.7); beep(394.2, (88, 91, 88, 91, 96), dur=0.09, gain=0.7)
    beep(406.0, (79, 83), dur=0.16, gain=0.6); beep(449.0, (70, 69, 70, 69), dur=0.12, gain=0.6); beep(455.5, (67, 66), dur=0.2, gain=0.5)
    beep(462.0, (64,), dur=0.3, gain=0.5, glide=-0.1); glide(464.3, 520, 70, 2.6, 0.8)                             # power down
    glide(548.7, 80, 660, 1.6, 0.7); beep(550.6, (60, 67, 72, 76, 79, 84), dur=0.1); beep(553.0, (84, 88), dur=0.14)   # power up
    beep(556.6, (88, 91, 95, 91, 95, 100), dur=0.09); beep(558.6, (91, 95, 100), dur=0.1); beep(567, (86, 91)); beep(583, (88, 86, 91), dur=0.15, gain=0.7)
    # lamp dies / ignites
    glide(111.3, 300, 40, 1.8, 1.5); add(SFX, 111.0, filt(noise(SR), 800, 6000) * np.exp(-tt(1.0) * 6) * 0.5)
    for q in (97.2, 98.1, 99.5, 100.4, 102.9, 104.2, 106.0, 108.7, 109.6): add(SFX, q, filt(noise(SR // 6), 1500, 7000) * np.exp(-tt(1 / 6) * 30) * 0.18)   # flicker crackle
    whoosh(529.6, 1.6, 1.3, 200, 3000); t = tt(3.5); f = 38 + 50 * np.clip(t / 0.6, 0, 1)
    add(SFX, 531.0, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.1) * 0.7); add(SFX, 531.0, filt(noise(len(t)), 300, 5000) * np.exp(-t * 3) * 0.3)
    # falling star, impact
    glide(154.0, 3200, 700, 4.2, 0.6, vib=0.004); twinkle(154, 158.2, 9, 0.8, base=91)
    t = tt(3); add(SFX, 158.25, np.sin(2 * np.pi * 50 * t) * np.exp(-t * 2) * 0.35 + filt(noise(len(t)), 100, 900) * np.exp(-t * 3) * 0.15); twinkle(158.3, 162, 4, 0.6)
    # star life
    twinkle(325, 368, 0.5, 0.45, base=79); twinkle(368, 385, 3.5, 0.6); twinkle(385, 400, 6, 0.8, base=88); whoosh(385.2, 1.6, 0.8, 500, 4000)
    twinkle(400, 458, 1.6, 0.5, base=88); twinkle(458, 477, 3.5, 0.55, base=88)
    whoosh(476.6, 2.4, 1.2, 400, 5000); glide(476.6, 900, 2400, 2.3, 0.5); add(SFX, 479.0, bell(86, 5, 1.0)); add(SFX, 479.0, bell(93, 5, 0.7)); add(SFX, 479.0, bell(74, 5, 0.9))
    twinkle(519, 528.5, 4, 0.7, base=88); glide(528.2, 700, 2800, 2.8, 0.4, vib=0.01)
    # balloon burner
    def burn(t0, d, g=1.0): t = tt(d); add(SFX, t0, (filt(noise(len(t)), 90, 700) * 0.5 + filt(noise(len(t)), 1500, 5000) * 0.07) * adsr(len(t), 0.15, 0.1, 0.9, 0.5) * 0.45 * g)
    burn(170.0, 3.5); burn(174.5, 3.0); burn(186.3, 4.5, 1.2); burn(193, 2.5); burn(199, 2)
    for t0 in list(np.arange(206, 286, 9.0)) + list(np.arange(403, 438, 8.0)) + list(np.arange(494, 512, 7.0)): burn(float(t0), 1.8, 0.6)
    burn(292, 1.5, 0.5); burn(479.3, 5.5, 1.4); burn(486, 4, 1.2); burn(514, 2, 0.6)
    t = tt(0.5); add(SFX, 180.0, np.sin(2 * np.pi * 80 * t) * np.exp(-t * 14) * 0.5); add(SFX, 297.1, np.sin(2 * np.pi * 70 * t) * np.exp(-t * 12) * 0.5)   # thumps: hop in / landing
    add(SFX, 299.7, np.sin(2 * np.pi * 85 * t) * np.exp(-t * 14) * 0.4); add(SFX, 555.6, np.sin(2 * np.pi * 85 * t) * np.exp(-t * 14) * 0.4)
    # crystals: pushing clinks, opening
    for i in range(7): add(SFX, 347.9 + i * 1.26, bell(96 + int(rng.integers(0, 5)), 0.6, 0.35), pan=0.3)
    for i in range(14): add(SFX, 376 + i * 0.5 + rng.uniform(0, 0.2), bell(int(rng.choice((88, 90, 92, 95, 97, 100))), 1.5, 0.4), pan=rng.uniform(-0.7, 0.7))
    # travellers: distant little bells
    for a, b in ((42, 58), (136, 146), (562, 590)): twinkle(a, b, 0.7, 0.25, base=76)

def reverb(x, secs, wet, lp=5000):
    n = int(secs * SR); t = np.arange(n) / SR
    out = np.empty_like(x)
    for ch in range(2):
        ir = filt(rng.standard_normal(n).astype(np.float32) * np.exp(-t * (6.9 / secs)).astype(np.float32), None, lp); ir[:int(0.012 * SR)] = 0
        ir /= np.sqrt(np.sum(ir ** 2))
        out[ch] = x[ch] + wet * signal.oaconvolve(x[ch], ir, mode='full')[:x.shape[1]].astype(np.float32)
    return out

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'audio.wav'
    score(); print('score done', flush=True)
    ambience(); effects(); print('sfx done', flush=True)
    mix = reverb(MUS, 3.2, 0.5) * 0.9 + reverb(SFX, 1.6, 0.3) * 1.0 + DRY * 0.9
    # duck music slightly under storms handled by arrangement; master: fade, normalise, soft clip
    fade = np.ones(N, np.float32); fade[:SR] = np.linspace(0, 1, SR); fade[-2 * SR:] = np.linspace(1, 0, 2 * SR)
    mix *= fade
    pk = np.percentile(np.abs(mix), 99.95); mix = np.tanh(mix / pk * 0.85) * 0.97
    print('peak ref', pk, 'rms', float(np.sqrt(np.mean(mix ** 2))))
    pcm = (mix.T * 32767).astype(np.int16)
    with wave.open(out, 'wb') as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
    print('wrote', out)
