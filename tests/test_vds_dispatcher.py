"""docs/deploy: VDS kuyruğu GPU sunucusuna işi bir kez, doğru adrese ve bütün ayarlarıyla yollar."""
import importlib.util
import json
import re
import sys
import types
from pathlib import Path

import pytest

DEPLOY = Path(__file__).resolve().parents[1] / "docs/deploy"


@pytest.fixture
def dp(monkeypatch, tmp_path):
    yollar = []
    monkeypatch.setitem(sys.modules, "dotenv", types.SimpleNamespace(load_dotenv=yollar.append))
    monkeypatch.setenv("QUEUE_DB", str(tmp_path / "q.db"))
    monkeypatch.delenv("MERT_WEB_SIFRE", raising=False)
    spec = importlib.util.spec_from_file_location("vds_dispatcher", DEPLOY / "dispatcher.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    assert yollar == [DEPLOY.parents[1] / ".env"]       # kurulum .env'i deponun köküne yazar
    return m


def test_acik_poda_is_dogru_adresle_bir_kez_gider(dp, monkeypatch):
    conn, giden = dp.db_connect(), []
    conn.execute("INSERT INTO jobs (id, prompt, params) VALUES ('a', 'kedi', ?)",
                 (json.dumps({"resolution": "480p", "duration_sec": 10, "seed": 7}),))
    monkeypatch.setattr(dp, "pod_status", lambda: "RUNNING")
    monkeypatch.setattr(dp, "pod_public_ip", lambda: "http://1.2.3.4:555")
    monkeypatch.setattr(dp.httpx, "post", lambda url, json, **k: giden.append((url, json)) or
                        types.SimpleNamespace(raise_for_status=lambda: None))
    dp.dispatch_pod(conn)
    dp.dispatch_pod(conn)
    assert giden == [("http://1.2.3.4:555/jobs/generate", {"prompt": "kedi", "resolution": "720p", "duration": 10.0, "seed": 7})]


def test_nginx_hiz_siniri_http_baglaminda():
    metin = re.sub(r"#.*", "", (DEPLOY / "nginx_vds.conf").read_text(encoding="utf-8"))
    assert metin.index("limit_req_zone") < metin.index("server {")
