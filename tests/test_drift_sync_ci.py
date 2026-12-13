"""pr-drift-sync.yml: GITHUB_TOKEN ile updateBranch sonrası PR'ın pull_request CI koşuları
github-actions[bot] adına açılıp "action_required"da (elle onay) kalıyordu (13 Ara, #255). Senkron iş
akışı güncellenen dal için CI'ı workflow_dispatch ile başlatır; CI iş akışları bunu kabul etmeli."""
from pathlib import Path

import pytest

yaml = pytest.importorskip("yaml")
WF = Path(__file__).resolve().parents[1] / ".github" / "workflows"


def _on(dosya):
    d = yaml.safe_load((WF / dosya).read_text(encoding="utf-8"))
    return d.get("on", d.get(True))  # PyYAML 'on' anahtarını True okur


@pytest.mark.parametrize("dosya", ["ci.yml", "kontrol.yml"])
def test_ci_is_akislari_workflow_dispatch_kabul_eder(dosya):
    on = _on(dosya)
    assert "workflow_dispatch" in on and "pull_request" in on


def test_drift_sync_guncellenen_dal_icin_ci_baslatir():
    metin = (WF / "pr-drift-sync.yml").read_text(encoding="utf-8")
    d = yaml.safe_load(metin)
    assert d["permissions"].get("actions") == "write"
    betik = d["jobs"]["sync-open-prs"]["steps"][0]["with"]["script"]
    assert "createWorkflowDispatch" in betik and "ref: pr.head.ref" in betik
    assert "'ci.yml'" in betik and "'kontrol.yml'" in betik
    # CI yalnız dal gerçekten güncellendiyse (yeni HEAD) başlatılır
    assert "yeniSha === eskiSha" in betik
