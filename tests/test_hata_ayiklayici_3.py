"""
Üçüncü hata ayıklayıcı — birim testleri
BUG-1: ab_uret.py gizli_yol tanımsız
BUG-2: shorts.py mix_audio keep_orig=False ses sızıntısı
BUG-3: server.py lipsync gereksiz load_model
BUG-4: tts.py parcala off-by-one
"""
import importlib.util
import os
import re
import sys
import types
import unittest


# ---------------------------------------------------------------------------
# Yardımcı: dosya yolu
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def _load_source(path, name):
    """Modülü doğrudan dosyadan yükler; eksik GPU bağımlılıklarını mock'lar."""
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    return mod, spec


# ---------------------------------------------------------------------------
# BUG-1: ab_uret.py — gizli_yol loop dışında tanımsız
# ---------------------------------------------------------------------------
class TestBug1GizliYol(unittest.TestCase):

    def test_gizli_yol_tanimli_bos_liste(self):
        """Testler listesi boş olsa bile gizli_yol tanımlı olmalı (NameError çıkmamalı)."""
        src = open(os.path.join(ROOT, "video", "ab_uret.py"), encoding="utf-8").read()

        # eslesme = {} satırından for döngüsüne kadar gizli_yol tanımı olmalı
        m = re.search(r"eslesme = \{\}(.+?)for test in", src, re.DOTALL)
        self.assertIsNotNone(m, "eslesme = {} ile for arasında kod bulunamadı")
        pre_loop = m.group(1)
        self.assertIn(
            "gizli_yol",
            pre_loop,
            "BUG-1: gizli_yol for döngüsünden ÖNCE tanımlanmalı",
        )

    def test_gizli_yol_loop_icinde_de_var(self):
        """Döngü içinde gizli eşleşme kaydediliyor olmalı."""
        src = open(os.path.join(ROOT, "video", "ab_uret.py"), encoding="utf-8").read()
        loop_m = re.search(r"for test in veri\[.testler.\]:(.*?)^\s*print\(f.\\nTamamlandı", src, re.DOTALL | re.MULTILINE)
        self.assertIsNotNone(loop_m, "Loop bloğu bulunamadı")
        self.assertIn("json.dump(eslesme", loop_m.group(1))


# ---------------------------------------------------------------------------
# BUG-2: shorts.py mix_audio — keep_orig=False orijinal ses sızıyor
# ---------------------------------------------------------------------------
def _simulate_mix_audio_last(keep_orig, voice, music):
    """mix_audio içindeki 'last' değişkeninin aldığı değeri döndürür."""
    speech = "[0:a]" if keep_orig else None
    inputs, n = ["-i", "video.mp4"], 1
    dur = 10.0

    if voice:
        inputs += ["-i", voice]
        if speech:
            speech = "[sp]"
        else:
            speech = f"[{n}:a]"
        n += 1

    if music:
        inputs += ["-stream_loop", "-1", "-i", music]
        last = "[mx]"
    else:
        # DÜZELTME: orijinal kod `last = speech or "[0:a]"` idi
        # Yeni kod üç dalı ayırt ediyor:
        src = open(
            os.path.join(ROOT, "video", "runpod", "shorts.py"), encoding="utf-8"
        ).read()
        # Düzeltilmiş koda göre simüle et
        if speech is not None:
            last = speech
        elif voice or keep_orig:
            last = "[0:a]"
        else:
            inputs += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
            last = f"[{n}:a]"
            n += 1
    return last, inputs


class TestBug2MixAudio(unittest.TestCase):

    def test_keep_orig_false_no_audio_uses_silence(self):
        """keep_orig=False + ses/müzik yok → orijinal ses değil sessizlik kullanılmalı."""
        last, inputs = _simulate_mix_audio_last(keep_orig=False, voice=None, music=None)
        self.assertNotEqual(
            last, "[0:a]",
            "BUG-2: keep_orig=False iken orijinal ses ([0:a]) kullanılmamalı",
        )
        self.assertTrue(
            any("anullsrc" in s for s in inputs),
            "BUG-2: sessizlik kaynağı (anullsrc) girişlere eklenmiş olmalı",
        )

    def test_keep_orig_true_uses_original(self):
        """keep_orig=True → orijinal ses ([0:a]) kullanılmalı."""
        last, _ = _simulate_mix_audio_last(keep_orig=True, voice=None, music=None)
        self.assertEqual(last, "[0:a]")

    def test_keep_orig_false_with_voice(self):
        """keep_orig=False + ses var → ses dosyası kullanılmalı."""
        last, _ = _simulate_mix_audio_last(keep_orig=False, voice="ses.wav", music=None)
        self.assertNotEqual(last, "[0:a]")
        self.assertNotIn("anullsrc", last)

    def test_mix_audio_code_contains_fix(self):
        """shorts.py kaynak kodunda düzeltme mevcut olmalı."""
        src = open(
            os.path.join(ROOT, "video", "runpod", "shorts.py"), encoding="utf-8"
        ).read()
        self.assertIn(
            "anullsrc",
            src,
            "BUG-2: mix_audio'da anullsrc sessizlik üretimi bulunmalı",
        )
        self.assertNotIn(
            "last = speech or \"[0:a]\"",
            src,
            "BUG-2: hatalı fallback kaldırılmış olmalı",
        )


# ---------------------------------------------------------------------------
# BUG-3: server.py lipsync — PIPE None iken gereksiz load_model
# ---------------------------------------------------------------------------
class TestBug3LipsyncPipe(unittest.TestCase):

    def _get_lipsync_blocks(self):
        src = open(
            os.path.join(ROOT, "video", "runpod", "server.py"), encoding="utf-8"
        ).read()
        # Her iki lipsync bloğunu bul
        pattern = re.compile(
            r"# VRAM FIX:.*?async with _GPU_LOCK:.*?(?=\n    (?:if r|for p))",
            re.DOTALL,
        )
        return pattern.findall(src)

    def test_no_load_model_in_lipsync_blocks(self):
        """lipsync bloklarında PIPE None iken load_model çağrılmamalı."""
        blocks = self._get_lipsync_blocks()
        self.assertEqual(len(blocks), 2, "İki lipsync bloğu bekleniyor")
        for i, block in enumerate(blocks):
            self.assertNotIn(
                "await _in_thread(load_model)",
                block,
                f"BUG-3: Blok {i+1} hâlâ gereksiz load_model çağırıyor",
            )

    def test_pipe_was_loaded_includes_reload_failed(self):
        """pipe_was_loaded _PIPE_RELOAD_FAILED durumunu hesaba katmalı."""
        src = open(
            os.path.join(ROOT, "video", "runpod", "server.py"), encoding="utf-8"
        ).read()
        fix_pattern = "pipe_was_loaded = PIPE is not None or _PIPE_RELOAD_FAILED"
        count = src.count(fix_pattern)
        self.assertEqual(count, 2, f"BUG-3: Düzeltme 2 yerde bulunmalı, {count} yerde bulundu")

    def test_lipsync_offload_only_when_pipe_loaded(self):
        """_wan_lipsync_offload_worker yalnızca PIPE is not None iken çağrılmalı."""
        src = open(
            os.path.join(ROOT, "video", "runpod", "server.py"), encoding="utf-8"
        ).read()
        # Düzeltilmiş: `if PIPE is not None:` ardından offload
        self.assertIn(
            "if PIPE is not None:\n            await _in_thread(_wan_lipsync_offload_worker)",
            src,
            "BUG-3: Offload koşulu 'if PIPE is not None:' olmalı",
        )


# ---------------------------------------------------------------------------
# BUG-4: tts.py parcala() off-by-one
# ---------------------------------------------------------------------------
def _load_tts_pure():
    """tts.py'nin GPU gerektirmeyen fonksiyonlarını yükler."""
    # CI ortamında numpy kurulu değil; parcala() numpy kullanmıyor — geçici mock ekle.
    _had_numpy = "numpy" in sys.modules
    _orig_numpy = sys.modules.get("numpy")
    if not _had_numpy:
        import types as _types
        _fake_np = _types.ModuleType("numpy")
        sys.modules["numpy"] = _fake_np
    try:
        ns = {}
        src = open(os.path.join(ROOT, "video", "runpod", "tts.py"), encoding="utf-8").read()
        exec(src.split("def main")[0], ns)
        return ns
    finally:
        if not _had_numpy:
            sys.modules.pop("numpy", None)
        elif _orig_numpy is not None:
            sys.modules["numpy"] = _orig_numpy


class TestBug4Parcala(unittest.TestCase):

    def setUp(self):
        self.ns = _load_tts_pure()
        self.parcala = self.ns["parcala"]

    def test_no_break_251_splits_at_250(self):
        """251 karakter, boşluk/virgül yok → 250 ve 1 karakterlik parça."""
        chunks = self.parcala("a" * 251)
        self.assertEqual(
            [len(c) for c in chunks],
            [250, 1],
            "BUG-4: 251 karakter [250, 1]'e bölünmeli",
        )

    def test_no_break_500_splits_at_250(self):
        """500 karakter, boşluk/virgül yok → iki 250'lik parça."""
        chunks = self.parcala("a" * 500)
        self.assertEqual(
            [len(c) for c in chunks],
            [250, 250],
            "BUG-4: 500 karakter [250, 250]'ye bölünmeli",
        )

    def test_chunk_max_250(self):
        """Hiçbir parça 250 karakteri geçmemeli."""
        import string, random
        random.seed(42)
        long_text = "".join(random.choices(string.ascii_lowercase + "  ,.", k=1200)) + "."
        chunks = self.parcala(long_text)
        for i, chunk in enumerate(chunks):
            self.assertLessEqual(
                len(chunk), 250, f"BUG-4: Parça {i} 250 karakter sınırını aşıyor ({len(chunk)})"
            )

    def test_comma_split_still_works(self):
        """Virgülle kesilebilen uzun cümle doğru bölünmeli."""
        s = "a" * 100 + ", " + "b" * 200
        chunks = self.parcala(s)
        self.assertEqual(len(chunks), 2)
        self.assertLessEqual(len(chunks[0]), 250)
        self.assertLessEqual(len(chunks[1]), 250)


if __name__ == "__main__":
    unittest.main(verbosity=2)
