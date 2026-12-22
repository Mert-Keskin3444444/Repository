"""Sıfır Dış Yapay Zekâ Bağımlılığı kilidi (Mert'in anayasası).

Üretim sistemi (tek başına A40 ya da VDS+A40 hibrit) hiçbir ücretli/kapalı dış LLM API'sine
bağımlı olmaz: çeviri, prompt, video, ses ve QC yerel açık ağırlıklarla çalışır. Bu test üretim
kodunda Anthropic/OpenAI/Gemini istemcisi, API çağrısı ya da paket bağımlılığı görürse kırılır.
HuggingFace model adları ("openai/clip-vit-base-patch32" gibi yerel ağırlıklar) serbesttir.
"""
import re
from pathlib import Path

import pytest

KOK = Path(__file__).resolve().parents[1]
TARANAN = ["video", "mert_engine", "docs/deploy"]
UZANTILAR = {".py", ".sh", ".yml", ".yaml", ".toml", ".cfg", ".js", ".html"}

YASAK = [
    (r"^\s*(?:import|from)\s+(?:anthropic|openai|google\.generativeai|google\.genai|cohere|mistralai)\b",
     "dış LLM SDK importu"),
    (r"(?<![\w/])(?:Anthropic|AsyncAnthropic|OpenAI|AsyncOpenAI|AzureOpenAI)\s*\(", "dış LLM istemcisi"),
    (r"\.(?:chat\.)?completions\.create\s*\(|ChatCompletion\b|\.messages\.create\s*\(", "dış LLM API çağrısı"),
    (r"\bgenai\.(?:configure|GenerativeModel|Client)\b", "Gemini istemcisi"),
    (r"api\.anthropic\.com|api\.openai\.com|generativelanguage\.googleapis\.com", "dış LLM uç noktası"),
    (r"(?:os\.environ|getenv)\s*[\[(.]\s*(?:get\s*\()?\s*[\"'](?:ANTHROPIC|OPENAI|GEMINI|GOOGLE)_API_KEY",
     "dış LLM API anahtarı okuma"),
]
# Mert'in bilinçli istisnası (PR #321): yalnız Telegram botu Worker'ı Gemini'yi yedek sohbet modeli olarak çağırır.
ISTISNA = {("video/telegram/cloudflare_worker.js", "generativelanguage.googleapis.com")}
PAKET = re.compile(r"^\s*[\"']?(anthropic|openai|google-generativeai|google-genai|cohere|mistralai)\b",
                   re.IGNORECASE | re.MULTILINE)


def _dosyalar():
    for kok in TARANAN:
        for yol in (KOK / kok).rglob("*"):
            if yol.is_file() and yol.suffix in UZANTILAR and "__pycache__" not in yol.parts:
                yield yol


def test_uretim_kodunda_dis_llm_api_yok():
    ihlaller = []
    for yol in _dosyalar():
        metin = yol.read_text(encoding="utf-8", errors="replace")
        for desen, ad in YASAK:
            for m in re.finditer(desen, metin, re.MULTILINE):
                if (yol.relative_to(KOK).as_posix(), m.group(0)) in ISTISNA:
                    continue
                satir = metin.count("\n", 0, m.start()) + 1
                ihlaller.append(f"{yol.relative_to(KOK)}:{satir}: {ad}: {m.group(0).strip()[:60]}")
    assert not ihlaller, "Sıfır Dış Yapay Zekâ Bağımlılığı ihlali:\n" + "\n".join(ihlaller)


def test_bagimlilik_listelerinde_dis_llm_paketi_yok():
    adaylar = [KOK / "setup.py", KOK / "pyproject.toml", *KOK.glob("requirements*.txt"),
               *(KOK / "video").rglob("requirements*.txt")]
    ihlaller = []
    for yol in adaylar:
        if yol.is_file():
            for m in PAKET.finditer(yol.read_text(encoding="utf-8", errors="replace")):
                ihlaller.append(f"{yol.relative_to(KOK)}: {m.group(1)}")
    assert not ihlaller, ihlaller


@pytest.mark.parametrize("ornek", [
    "import anthropic", "from openai import OpenAI", "client = Anthropic()", "OpenAI(api_key=k)",
    "r = client.chat.completions.create(model='x')", "openai.ChatCompletion.create()",
    "client.messages.create(model='claude')", "import google.generativeai as genai",
    "genai.configure(api_key=k)", "requests.post('https://api.openai.com/v1/chat')",
    "key = os.environ['ANTHROPIC_API_KEY']", "os.getenv('OPENAI_API_KEY')",
])
def test_desenler_yasakli_kullanimi_yakalar(ornek):
    assert any(re.search(d, ornek, re.MULTILINE) for d, _ in YASAK), ornek


@pytest.mark.parametrize("ornek", [
    'MODEL = "openai/clip-vit-base-patch32"',
    "CLIPModel.from_pretrained('openai/clip-vit-base-patch32')",
    "whisper = 'openai/whisper-large-v3'",
    "# Anthropic değil: yerel Qwen2.5",
])
def test_yerel_hf_model_adlari_serbest(ornek):
    assert not any(re.search(d, ornek, re.MULTILINE) for d, _ in YASAK), ornek
