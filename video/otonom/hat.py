#!/usr/bin/env python3
"""Otonom bolum hatti: plan -> video -> anlatim -> final kurgu.

Asamalar (her biri bir oncekinin ciktisini kullanir, yeniden baslatilabilir):
  1  Planlayici      prompts.json / captions.json / youtube.json        (CPU)
  2  Video           son_fener/batch.py: 480p (464x832) T2V -> I2V zinciri,
                     qc.py denetimi, --derle, --buyut (RealESRGAN 1080p +
                     RIFE 4.26 sabit 60 fps)                                (GPU)
  3  Anlatim         runpod/tts.py --motor trendyol (replik basina WAV)    (GPU)
                     fon muzigi (CC0 kutuphane ya da yerel sentez)         (CPU)
                     son_fener/anlatim.py miksle: ducking + altyazi senkronu
  4  Final kurgu     son_fener/assemble.py: ses + altyazi + 1080p60 tek gecis

Mevcut son_fener araclari DEGISTIRILMEZ; yalnizca alt surec olarak cagrilir.
GPU asamalari /workspace/son_fener/gpu_kilit.sh varsa onun kuyruguna girer,
boylece ayni poddaki diger uretimlerle cakismaz.

--dry-run: GPU kullanmadan plan dosyalarini uretir ve tum zinciri dogrular
(betikler var mi, derleniyor mu, verdigimiz her bayragi taniyor mu; anlatim.py
plan+miksle ve assemble.py --dry-run gercekten calistirilir).
"""
import json, math, os, py_compile, re, shlex, shutil, subprocess, sys, tempfile, time, wave

from . import planlayici as P

BURASI = os.path.dirname(os.path.abspath(__file__))
VIDEO = os.path.dirname(BURASI)                       # repo/video
SON_FENER = os.path.join(VIDEO, 'son_fener')
RUNPOD = os.path.join(VIDEO, 'runpod')
KILIT_VARSAYILAN = '/workspace/son_fener/gpu_kilit.sh'
SR = 44100


class HatHatasi(RuntimeError):
    pass


class Adim(object):
    """Bir hat adimi: ya alt surec (argv) ya da surec ici fonksiyon (fn)."""

    def __init__(self, asama, ad, argv=None, fn=None, cwd=None, env=None, gpu=False,
                 cikti=None, aciklama=''):
        self.asama, self.ad, self.argv, self.fn = asama, ad, argv, fn
        self.cwd, self.env, self.gpu, self.cikti, self.aciklama = cwd, env or {}, gpu, cikti, aciklama

    def komut_metni(self):
        if self.argv:
            on = ' '.join('%s=%s' % (k, shlex.quote(v)) for k, v in sorted(self.env.items()))
            return (on + ' ' if on else '') + ' '.join(shlex.quote(x) for x in self.argv)
        return '(surec ici) ' + self.aciklama


# --- yardimcilar ------------------------------------------------------------
def python_sec(istenen=''):
    if istenen:
        return istenen
    for p in (os.environ.get('OTONOM_PY', ''), '/workspace/envs/video/bin/python'):
        if p and os.path.exists(p):
            return p
    return sys.executable


def wav_sure(yol):
    with wave.open(yol, 'rb') as w:
        return w.getnframes() / float(w.getframerate())


def wav_yaz(yol, x, sr=SR):
    """x: (N,) ya da (2, N) float -> 16 bit PCM WAV (numpy gerekli)."""
    import numpy as np
    a = np.asarray(x, np.float32)
    if a.ndim == 1:
        a = np.stack([a, a])
    a = np.clip(a, -1.0, 1.0)
    ham = (a.T * 32767.0).astype('<i2').tobytes()
    with wave.open(yol, 'wb') as w:
        w.setnchannels(a.shape[0]); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(ham)


# Yerel fon muzigi sentezi: CC0 kutuphanesi (/workspace/muzik) yoksa devreye
# girer. Ucretli API ya da indirme yok; numpy ile akor pad'i + hafif ritim.
AKORLAR = {
    'sakin_ambiyans': dict(bpm=72, kok=57, akor=[[0, 4, 7, 11], [5, 9, 12, 16], [-3, 0, 4, 7], [7, 11, 14, 17]], vurus=0.0),
    'komik_neseli': dict(bpm=118, kok=60, akor=[[0, 4, 7], [5, 9, 12], [7, 11, 14], [0, 4, 7]], vurus=0.35),
    'gerilim_gizem': dict(bpm=60, kok=45, akor=[[0, 3, 6], [0, 3, 7], [-1, 3, 6], [0, 1, 6]], vurus=0.0),
    'sinematik_epik': dict(bpm=90, kok=50, akor=[[0, 7, 12, 15], [-4, 3, 8, 12], [-2, 5, 10, 14], [-5, 2, 7, 10]], vurus=0.25),
}


def fon_sentezle(tur, sure, yol, tohum=0):
    import numpy as np
    cfg = AKORLAR.get(tur, AKORLAR['sakin_ambiyans'])
    rng = np.random.default_rng(tohum)
    n = int(sure * SR)
    t = np.arange(n, dtype=np.float32) / SR
    out = np.zeros((2, n), np.float32)
    olcu = 4 * 60.0 / cfg['bpm']
    for i in range(int(math.ceil(sure / olcu)) + 1):
        akor = cfg['akor'][i % len(cfg['akor'])]
        a, b = int(i * olcu * SR), min(n, int((i + 1) * olcu * SR) + int(0.8 * SR))
        if a >= n:
            break
        tt = t[a:b] - t[a]
        zarf = np.minimum(1.0, tt / 0.6) * np.exp(-np.maximum(0, tt - olcu) * 3.0)
        for j, yarim in enumerate(akor):
            f = 440.0 * 2 ** ((cfg['kok'] + yarim - 69) / 12.0)
            ses = sum(np.sin(2 * np.pi * f * h * (1 + d) * tt + rng.uniform(0, 6.28)) / h ** 1.6
                      for h in (1, 2, 3) for d in (-0.003, 0.004))
            pan = (j / max(1, len(akor) - 1)) - 0.5
            out[0, a:b] += ses * zarf * (0.5 - pan * 0.4)
            out[1, a:b] += ses * zarf * (0.5 + pan * 0.4)
    if cfg['vurus']:
        vur = 60.0 / cfg['bpm']
        for k in range(int(sure / vur)):
            a = int(k * vur * SR)
            m = min(n - a, int(0.12 * SR))
            if m <= 0:
                break
            e = np.exp(-np.arange(m) / (0.02 * SR)).astype(np.float32)
            klik = rng.standard_normal(m).astype(np.float32) * e * (1.0 if k % 2 else 0.6)
            out[:, a:a + m] += cfg['vurus'] * klik
    out /= (np.max(np.abs(out)) + 1e-9)
    out *= 0.5
    kenar = int(1.5 * SR)
    out[:, :kenar] *= np.linspace(0, 1, kenar, dtype=np.float32)
    out[:, -kenar:] *= np.linspace(1, 0, kenar, dtype=np.float32)
    wav_yaz(yol, out)
    return yol


def fon_uret(tur, sure, yol, tohum=0, log=print):
    """Once CC0 muzik kutuphanesi (runpod/muzik_kutuphanesi.py), olmazsa sentez."""
    try:
        sys.path.insert(0, RUNPOD)
        import muzik_kutuphanesi as mk
        x, bilgi, uyarilar = mk.parca_uret(tur, sure, tohum)
        import numpy as np
        x = np.asarray(x, np.float32)
        # kutuphane 48 kHz mono; anlatim.py ffmpeg ile kendisi yeniden ornekler
        with wave.open(yol, 'wb') as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(mk.SR)
            w.writeframes((np.clip(x, -1, 1) * 32767).astype('<i2').tobytes())
        log('[fon] CC0 kutuphaneden: %s (%s)' % (bilgi.get('dosya'), bilgi.get('lisans')))
        return 'kutuphane'
    except Exception as e:
        log('[fon] kutuphane kullanilamadi (%s); yerel sentez' % str(e)[:120])
    finally:
        if sys.path and sys.path[0] == RUNPOD:
            sys.path.pop(0)
    fon_sentezle(tur, sure, yol, tohum)
    return 'sentez'


def hd_klasoru_bagla(ham, hd, ids, ham_kabul=False, log=print):
    """batch.py --buyut ciktisi <id>_1080p60.mp4; assemble.py <id>.mp4 bekler."""
    os.makedirs(hd, exist_ok=True)
    eksik = []
    for cid in ids:
        kaynak = os.path.join(ham, cid + '_1080p60.mp4')
        if not os.path.exists(kaynak):
            if ham_kabul and os.path.exists(os.path.join(ham, cid + '.mp4')):
                kaynak = os.path.join(ham, cid + '.mp4')
            else:
                eksik.append(cid)
                continue
        hedef = os.path.join(hd, cid + '.mp4')
        if os.path.lexists(hedef):
            os.remove(hedef)
        try:
            os.symlink(os.path.relpath(kaynak, hd), hedef)
        except OSError:
            shutil.copy2(kaynak, hedef)
    if eksik:
        raise HatHatasi('1080p60 klip eksik (%d): %s. Asama 2 yeniden calistirilmali.'
                        % (len(eksik), ', '.join(eksik)))
    log('[hd] %d klip baglandi -> %s' % (len(ids), hd))


# --- hat --------------------------------------------------------------------
class Hat(object):
    def __init__(self, a, log=print):
        self.a, self.log = a, log
        self.py = python_sec(getattr(a, 'python', ''))
        k = P.slug(a.konu, 32)
        self.kok = os.path.abspath(a.cikti or os.path.join(
            VIDEO, 'outputs', 'otonom', 'bolum_%02d_%s' % (a.bolum_no, k)))
        self.d = dict(plan=os.path.join(self.kok, 'plan'), ham=os.path.join(self.kok, 'ham'),
                      hd=os.path.join(self.kok, 'hd'), ses=os.path.join(self.kok, 'ses'),
                      tts=os.path.join(self.kok, 'ses', 'tts'),
                      kurgu=os.path.join(self.kok, '_kurgu'))
        self.final = os.path.join(self.kok, 'bolum_%02d_%s_1080p60.mp4' % (a.bolum_no, k))
        self.araclar = dict(batch=os.path.join(SON_FENER, 'batch.py'),
                            qc=os.path.join(SON_FENER, 'qc.py'),
                            anlatim=os.path.join(SON_FENER, 'anlatim.py'),
                            assemble=os.path.join(SON_FENER, 'assemble.py'),
                            tts=os.path.join(RUNPOD, 'tts.py'))
        self.kilit = getattr(a, 'kilit', None)
        if self.kilit is None:
            self.kilit = KILIT_VARSAYILAN if os.path.exists(KILIT_VARSAYILAN) else ''
        self.plan = None

    # yollar
    def p(self, ad):
        return os.path.join(self.d['plan'], ad)

    def _gpu_sar(self, etiket, argv):
        return ([self.kilit, etiket] + argv) if self.kilit else argv

    # --- asama 1
    def planla(self):
        a = self.a
        self.plan = P.planla(a.konu, a.tema, a.karakter, a.bolum_no,
                             karakter_en=a.karakter_en, llm=a.llm, vllm_url=a.vllm_url,
                             vllm_model=a.vllm_model, tohum=a.tohum, log=self.log)
        if a.anlatici_profil:
            self.plan['meta']['tts_profil'] = a.anlatici_profil
        hatalar = P.dogrula(self.plan)
        if hatalar:
            raise HatHatasi('plan gecersiz:\n  ' + '\n  '.join(hatalar))
        P.yaz(self.plan, self.d['plan'])
        m = self.plan['meta']
        self.log('[1] plan hazir (%s): %d klip, %d replik, %.0f sn -> %s'
                 % (m['kaynak'], len(self.plan['prompts']),
                    len(self.plan['captions']['captions']), m['sure_sn'], self.d['plan']))
        for u in m['uyarilar']:
            self.log('    ? ' + u)

    # --- asama 2..4 adimlari
    def adimlar(self):
        a, m = self.a, self.plan['meta']
        ids = [c['id'] for c in self.plan['prompts']]
        env_video = {'VIDEO_DIR': os.environ.get('VIDEO_DIR', '/workspace/video')}
        L = []

        batch = [self.py, self.araclar['batch'], '--prompts', self.p('prompts.json'),
                 '--out', self.d['ham'], '--qc', self.araclar['qc'],
                 '--resolution', '480p', '--retry', str(a.retry)]
        if not a.derlemesiz:
            batch.append('--derle')
        if not a.ham_final:
            batch.append('--buyut')
        L.append(Adim(2, 'video: T2V->I2V 480p + qc + 1080p60', cwd=SON_FENER, env=env_video,
                      gpu=True, argv=self._gpu_sar('otonom_b%02d_video' % a.bolum_no, batch),
                      cikti=[os.path.join(self.d['ham'], c + ('.mp4' if a.ham_final else '_1080p60.mp4'))
                             for c in ids]))
        L.append(Adim(2, 'hd klasorunu bagla', aciklama='%s/<id>_1080p60.mp4 -> %s/<id>.mp4'
                      % (self.d['ham'], self.d['hd']),
                      fn=lambda: hd_klasoru_bagla(self.d['ham'], self.d['hd'], ids,
                                                  ham_kabul=a.ham_final, log=self.log)))

        L.append(Adim(3, 'anlatim is listesi', cwd=SON_FENER,
                      argv=[self.py, self.araclar['anlatim'], 'plan', '--captions',
                            self.p('captions.json'), '--bas', '0', '--son', '%g' % m['sure_sn'],
                            '--json-out', os.path.join(self.d['ses'], 'replikler.json')],
                      cikti=[os.path.join(self.d['ses'], 'replikler.json')]))
        # TTS toplu mod: model (Trendyol-TTS) TEK kez yuklenir, tum replikler ayni surecte.
        # Is listesi calisma aninda yazilir: yalnizca eksik WAV'lar (--yeniden: hepsi).
        isler_json = os.path.join(self.d['ses'], 'tts_isler.json')
        wavlar = [os.path.join(self.d['tts'], '%d.wav' % i)
                  for i in range(1, len(self.plan['captions']['captions']) + 1)]
        L.append(Adim(3, 'tts is listesi', aciklama='eksik replikler -> ' + isler_json,
                      fn=lambda: self._tts_isleri_yaz(isler_json, wavlar)))
        tts = [self.py, self.araclar['tts'], '--toplu', isler_json,
               '--motor', 'trendyol', '--profil', m['tts_profil'], '--stil', m['tts_stil']]
        L.append(Adim(3, 'tts: %d replik, tek model yuklemesi' % len(wavlar), cwd=RUNPOD, gpu=True,
                      argv=self._gpu_sar('otonom_tts', tts), cikti=wavlar))
        fon = os.path.join(self.d['ses'], 'fon.wav')
        L.append(Adim(3, 'fon muzigi (%s)' % m['muzik_turu'], cikti=[fon],
                      aciklama='CC0 kutuphane ya da yerel sentez -> ' + fon,
                      fn=lambda: fon_uret(m['muzik_turu'], m['sure_sn'], fon, m['tohum'], self.log)))
        mix = os.path.join(self.d['ses'], 'anlatim_mix.wav')
        L.append(Adim(3, 'ducking + altyazi senkronu', cwd=SON_FENER, cikti=[mix],
                      argv=[self.py, self.araclar['anlatim'], 'miksle', '--bed', fon,
                            '--captions', self.p('captions.json'), '--seslendirme', self.d['tts'],
                            '--bas', '0', '--son', '%g' % m['sure_sn'], '--out', mix,
                            '--rapor', os.path.join(self.d['ses'], 'anlatim_rapor.json')]))

        L.append(Adim(4, 'final kurgu: ses + altyazi + 1080p60', cwd=SON_FENER, cikti=[self.final],
                      argv=[self.py, self.araclar['assemble'], '--clips', self.d['hd'],
                            '--prompts', self.p('prompts.json'),
                            '--captions', self.p('captions.json'), '--audio', mix,
                            '--fps', '60', '--work', self.d['kurgu'], '--out', self.final]))
        sec = set(a.asamalar)
        return [x for x in L if x.asama in sec]

    def _tts_isleri_yaz(self, yol, wavlar):
        os.makedirs(os.path.dirname(yol), exist_ok=True)
        os.makedirs(self.d['tts'], exist_ok=True)
        isler = [dict(text=c['text'], out=w)
                 for c, w in zip(self.plan['captions']['captions'], wavlar)
                 if self.a.yeniden or not os.path.exists(w)]
        with open(yol, 'w', encoding='utf-8') as f:
            json.dump(isler, f, ensure_ascii=False, indent=1)
        self.log('[tts] %d/%d replik uretilecek -> %s' % (len(isler), len(wavlar), yol))
        return isler

    # --- calistirma
    def on_kontrol(self, adimlar):
        sorun = []
        if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
            sorun.append('ffmpeg/ffprobe yok (pod yeniden baslatildiysa: apt-get install -y ffmpeg)')
        if any(x.asama == 2 for x in adimlar):
            vd = os.environ.get('VIDEO_DIR', '/workspace/video')
            if not os.path.exists(os.path.join(vd, 'generate.py')):
                sorun.append('VIDEO_DIR/generate.py yok (%s); video asamasi podda calisir' % vd)
        if any(x.gpu for x in adimlar) and not shutil.which('nvidia-smi'):
            sorun.append('GPU bulunamadi (nvidia-smi yok); GPU asamalari podda calisir')
        for ad, yol in self.araclar.items():
            if not os.path.exists(yol):
                sorun.append('%s bulunamadi: %s' % (ad, yol))
        return sorun

    def calistir(self):
        self.planla()
        adimlar = self.adimlar()
        sorun = self.on_kontrol(adimlar)
        if sorun:
            raise HatHatasi('on kontrol basarisiz:\n  - ' + '\n  - '.join(sorun)
                            + '\n  (GPU olmadan dogrulamak icin --dry-run kullanin)')
        for d in self.d.values():
            os.makedirs(d, exist_ok=True)
        t0 = time.time()
        for i, x in enumerate(adimlar, 1):
            if x.cikti and not self.a.yeniden and all(os.path.exists(c) for c in x.cikti):
                self.log('[%d] = %s: cikti zaten var, atlandi' % (x.asama, x.ad))
                continue
            self.log('\n[%d] (%d/%d) %s%s\n$ %s' % (x.asama, i, len(adimlar), x.ad,
                                                   ' [GPU]' if x.gpu else '', x.komut_metni()))
            ts = time.time()
            if x.fn:
                x.fn()
            else:
                env = dict(os.environ, **x.env)
                r = subprocess.run(x.argv, cwd=x.cwd, env=env)
                if r.returncode != 0:
                    raise HatHatasi('asama %d "%s" cikis kodu %d ile durdu'
                                    % (x.asama, x.ad, r.returncode))
            if x.cikti:
                eksik = [c for c in x.cikti if not os.path.exists(c)]
                if eksik:
                    raise HatHatasi('asama %d "%s" beklenen ciktiyi uretmedi: %s'
                                    % (x.asama, x.ad, ', '.join(os.path.basename(e) for e in eksik[:6])))
            self.log('    tamam (%.0f sn)' % (time.time() - ts))
        self.log('\n[✓] bolum hazir: %s  (%.1f dk)' % (self.final, (time.time() - t0) / 60))
        self.log('    YouTube bilgileri: %s' % self.p('youtube.json'))
        return 0

    # --- dry-run dogrulamasi
    def dogrula(self):
        """GPU'suz tam zincir dogrulamasi. (hatalar, uyarilar) dondurur."""
        self.planla()
        adimlar = self.adimlar()
        hatalar, uyarilar = [], []
        ok = lambda s: self.log('    ✓ ' + s)

        self.log('\n=== komut zinciri (%d adim) ===' % len(adimlar))
        for i, x in enumerate(adimlar, 1):
            self.log('[%d] %2d. %s%s\n      $ %s' % (x.asama, i, x.ad, ' [GPU]' if x.gpu else '',
                                                     x.komut_metni()))

        self.log('\n=== betik dogrulamasi ===')
        for ad, yol in sorted(self.araclar.items()):
            if not os.path.exists(yol):
                hatalar.append('%s yok: %s' % (ad, yol))
                continue
            try:
                py_compile.compile(yol, cfile=os.path.join(tempfile.gettempdir(),
                                                            'otonom_%s.pyc' % ad), doraise=True)
                ok('%s derleniyor' % os.path.relpath(yol, VIDEO))
            except py_compile.PyCompileError as e:
                hatalar.append('%s derlenmiyor: %s' % (ad, e))

        # her alt surecin, verdigimiz her --bayragi tanidigini kendi --help'iyle denetle
        for x in adimlar:
            if not x.argv:
                continue
            argv = x.argv[2:] if (self.kilit and x.argv[0] == self.kilit) else x.argv
            betik = argv[1]
            alt = [argv[2]] if os.path.basename(betik) == 'anlatim.py' else []
            anahtar = (betik, tuple(alt))
            if getattr(self, '_yardim', None) is None:
                self._yardim = {}
            if anahtar not in self._yardim:
                r = subprocess.run([sys.executable, betik] + alt + ['--help'], cwd=x.cwd,
                                   capture_output=True, text=True, timeout=120)
                self._yardim[anahtar] = (r.returncode, r.stdout + r.stderr)
            kod, metin = self._yardim[anahtar]
            if kod != 0:
                hatalar.append('%s --help cikis kodu %d: %s' % (os.path.basename(betik), kod,
                                                               metin.strip()[-200:]))
                continue
            bayraklar = [b for b in argv if b.startswith('--')]
            bilinmeyen = [b for b in bayraklar if not re.search(re.escape(b) + r'\b', metin)]
            if bilinmeyen:
                hatalar.append('%s su bayraklari tanimiyor: %s' % (x.ad, ' '.join(bilinmeyen)))
        tanindi = sorted({os.path.basename(k[0]) + (' ' + k[1][0] if k[1] else '')
                          for k in (getattr(self, '_yardim', None) or {})})
        if tanindi:
            ok('bayraklar taniniyor: ' + ', '.join(tanindi))

        self.log('\n=== GPU\'suz prova (gecici klasorde) ===')
        ffm = bool(shutil.which('ffmpeg') and shutil.which('ffprobe'))
        tmp = tempfile.mkdtemp(prefix='otonom_prova_')
        try:
            self._prova(adimlar, tmp, ffm, hatalar, uyarilar, ok)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

        self.log('\n=== ortam (gercek calistirma icin) ===')
        for s in self.on_kontrol([x for x in adimlar]):
            uyarilar.append('gercek calistirmada gerekecek: ' + s)
        self.log('    kilit: %s' % (self.kilit or '(yok; GPU adimlari kuyruksuz calisir)'))
        self.log('    python: %s' % self.py)
        return hatalar, uyarilar

    def _prova(self, adimlar, tmp, ffm, hatalar, uyarilar, ok):
        m = self.plan['meta']
        caps = self.p('captions.json')
        sec = set(self.a.asamalar)
        # anlatim.py plan: gercekten calistir, replik sayisi tutmali
        if 3 in sec:
            js = os.path.join(tmp, 'replikler.json')
            r = subprocess.run([sys.executable, self.araclar['anlatim'], 'plan', '--captions', caps,
                                '--bas', '0', '--son', '%g' % m['sure_sn'], '--json-out', js],
                               capture_output=True, text=True)
            if r.returncode != 0:
                hatalar.append('anlatim.py plan basarisiz: ' + (r.stderr or r.stdout)[-300:])
            else:
                n = len(json.load(open(js, encoding='utf-8')))
                beklenen = len(self.plan['captions']['captions'])
                if n != beklenen:
                    hatalar.append('anlatim.py %d replik gordu, plan %d' % (n, beklenen))
                else:
                    ok('anlatim.py plan: %d replik, pencereler tutuyor' % n)
            # tts.py --toplu is listesini tts.py'nin kendi okuyucusuyla dogrula (model yuklemeden)
            ij = os.path.join(tmp, 'tts_isler.json')
            n = len(self.plan['captions']['captions'])
            with open(ij, 'w', encoding='utf-8') as f:
                json.dump([dict(text=c['text'], out=os.path.join(tmp, 'tts', '%d.wav' % i))
                           for i, c in enumerate(self.plan['captions']['captions'], 1)], f,
                          ensure_ascii=False)
            kod = ('import sys; sys.path.insert(0, %r); import tts; '
                   'print(len(tts.toplu_oku(%r, lambda m: sys.exit(m))))'
                   % (os.path.dirname(self.araclar['tts']), ij))
            r = subprocess.run([sys.executable, '-c', kod], capture_output=True, text=True,
                               cwd=os.path.dirname(self.araclar['tts']))
            if r.returncode != 0 or r.stdout.strip() != str(n):
                hatalar.append('tts.py --toplu is listesi okunamadi: ' + (r.stderr or r.stdout)[-300:])
            else:
                ok('tts.py --toplu: %d replik tek oturumda (model 1 kez yuklenir)' % n)
            if not ffm:
                uyarilar.append('ffmpeg yok: ses miksi provasi atlandi')
            else:
                try:
                    import numpy as np
                    fon = os.path.join(tmp, 'fon.wav')
                    fon_sentezle(m['muzik_turu'], m['sure_sn'], fon, m['tohum'])
                    sd = os.path.join(tmp, 'tts')
                    os.makedirs(sd)
                    # sahte "ses": her pencereye 1 sn'lik yumusak ton (TTS yerine)
                    for i, c in enumerate(self.plan['captions']['captions'], 1):
                        t = np.arange(int(1.0 * SR)) / float(SR)
                        wav_yaz(os.path.join(sd, '%d.wav' % i),
                                0.3 * np.sin(2 * np.pi * 220 * t) * np.hanning(len(t)))
                    mix = os.path.join(tmp, 'mix.wav')
                    r = subprocess.run([sys.executable, self.araclar['anlatim'], 'miksle',
                                        '--bed', fon, '--captions', caps, '--seslendirme', sd,
                                        '--bas', '0', '--son', '%g' % m['sure_sn'], '--out', mix],
                                       capture_output=True, text=True)
                    if r.returncode != 0 or not os.path.exists(mix):
                        hatalar.append('anlatim.py miksle basarisiz: ' + (r.stderr or r.stdout)[-300:])
                    else:
                        sure = wav_sure(mix)
                        if abs(sure - m['sure_sn']) > 0.1:
                            hatalar.append('miks suresi %.2f sn, beklenen %.0f' % (sure, m['sure_sn']))
                        else:
                            ok('fon sentezi + anlatim.py miksle (ducking): %.2f sn WAV' % sure)
                except ImportError:
                    uyarilar.append('numpy yok: ses miksi provasi atlandi')
        # assemble.py --dry-run: yer tutucu kliplerle tum kurgu komutunu kurdur
        if 4 in sec:
            kd = os.path.join(tmp, 'hd')
            os.makedirs(kd)
            for c in self.plan['prompts']:
                open(os.path.join(kd, c['id'] + '.mp4'), 'wb').close()
            r = subprocess.run([sys.executable, self.araclar['assemble'], '--clips', kd,
                                '--prompts', self.p('prompts.json'), '--captions', caps,
                                '--audio', os.path.join(tmp, 'mix.wav'), '--fps', '60',
                                '--work', os.path.join(tmp, 'kurgu'),
                                '--out', os.path.join(tmp, 'final.mp4'), '--dry-run'],
                               capture_output=True, text=True)
            if r.returncode != 0:
                hatalar.append('assemble.py --dry-run cikis kodu %d: %s'
                               % (r.returncode, (r.stdout + r.stderr)[-300:]))
            else:
                ass = os.path.join(tmp, 'kurgu', 'altyazi.ass')
                satir = sum(1 for s in open(ass, encoding='utf-8') if s.startswith('Dialogue:')) \
                    if os.path.exists(ass) else 0
                son = [s for s in r.stdout.splitlines() if s.startswith('$ ')][-1:]
                ok_ = satir == len(self.plan['captions']['captions']) + len(self.plan['captions']['titles'])
                if not ok_:
                    hatalar.append('altyazi dosyasinda %d satir var, beklenen %d' % (
                        satir, len(self.plan['captions']['captions']) + len(self.plan['captions']['titles'])))
                elif not son or '-r 60' not in son[0] or 'subtitles=' not in son[0]:
                    hatalar.append('final komutu 60 fps/altyazi icermiyor: %s' % (son or ['-'])[0][:200])
                else:
                    ok('assemble.py --dry-run: 12 klip kesimi + birlestirme + 1080p60/ses/altyazi '
                       'tek gecis (%d altyazi satiri)' % satir)
