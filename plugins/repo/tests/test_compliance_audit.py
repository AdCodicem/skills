"""Tests for skills/compliance/scripts/audit.py, with a fake gh and a scratch repository."""

from __future__ import annotations

import datetime as dt
import importlib.util
import json
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "compliance" / "scripts" / "audit.py"
spec = importlib.util.spec_from_file_location("compliance_audit", SCRIPT)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)

REPO = "me/lib"
TODAY = dt.date(2026, 12, 1)

CI = """\
name: ci
on: [pull_request]
permissions: {}
jobs:
  test:
    runs-on: ubuntu-latest
    steps: []
  dco:
    runs-on: ubuntu-latest
    steps: []
  gate:
    needs: [test, dco]
    runs-on: ubuntu-latest
    steps: []
"""


def write(root: Path, path: str, text: str) -> None:
    file = root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8")


def repository(root: Path, review: str = "2026-06-01") -> Path:
    write(root, "GOVERNANCE.md", "@me admin. `release` holds RELEASE_KEY. Release App 7.\n")
    write(root, "SECURITY.md", "Sign off (Signed-off-by). Releases are attested.\n")
    write(root, "CONTRIBUTING.md", "Contribute.\n")
    write(root, "docs/architecture.md", "Architecture.\n")
    write(root, "docs/security-assessment.md", f"Threats. Last review: {review}.\n")
    write(root, ".github/workflows/ci.yml", CI)
    write(
        root,
        ".github/workflows/release.yml",
        "permissions: {}\njobs:\n  publish:\n    steps:\n      - uses: actions/attest@v4\n",
    )
    return root


class FakeGh:
    def __init__(self, overrides: dict | None = None) -> None:
        self.data = {
            f"repos/{REPO}": {"full_name": REPO},
            f"repos/{REPO}/collaborators?affiliation=direct&per_page=100": [
                {"login": "me", "permissions": {"admin": True, "push": True}},
                {"login": "reader", "permissions": {"pull": True}},
            ],
            f"repos/{REPO}/environments": {"environments": [{"name": "release"}]},
            f"repos/{REPO}/environments/release/secrets": {"secrets": [{"name": "RELEASE_KEY"}]},
            f"repos/{REPO}/actions/secrets": {"secrets": []},
            f"repos/{REPO}/rulesets": [{"id": 1}],
            f"repos/{REPO}/rulesets/1": {
                "name": "main",
                "rules": [
                    {
                        "type": "required_status_checks",
                        "parameters": {"required_status_checks": [{"context": "gate"}]},
                    }
                ],
                "bypass_actors": [
                    {"actor_type": "Integration", "actor_id": 7, "bypass_mode": "always"}
                ],
            },
            "user/installations": {"installations": []},
        }
        self.data.update(overrides or {})

    def __call__(self, args: list[str]) -> tuple[int, str, str]:
        endpoint = args[-1]
        if endpoint not in self.data:
            return 1, "", "gh: Not Found (HTTP 404)"
        return 0, json.dumps(self.data[endpoint]), ""


def run(tmp_path, capsys, gh=None, *extra):
    code = audit.main(
        ["--repo", REPO, "--root", str(tmp_path), "--json", *extra],
        audit.GitHub(gh or FakeGh()),
        TODAY,
    )
    out = json.loads(capsys.readouterr().out)
    by_check = {f["check"]: f for f in out["findings"]}
    return code, by_check, out["facts"]


def test_a_compliant_repository_has_no_drift(tmp_path, capsys):
    code, checks, facts = run(repository(tmp_path), capsys)
    assert code == 0, [c for c in checks.values() if c["status"] != "ok"]
    assert facts["collaborators"] == ["me"]
    assert facts["environments"] == {"release": ["RELEASE_KEY"]}
    assert checks["ci.yml: dco job (promised by the documents)"]["status"] == "ok"
    assert checks["GitHub App 7 (ruleset bypass) in GOVERNANCE.md"]["status"] == "ok"


def test_undocumented_access_is_drift(tmp_path, capsys):
    repository(tmp_path)
    gh = FakeGh(
        {
            f"repos/{REPO}/environments": {"environments": [{"name": "release"}, {"name": "prod"}]},
            f"repos/{REPO}/environments/prod/secrets": {"secrets": [{"name": "CLOUD_TOKEN"}]},
            f"repos/{REPO}/actions/secrets": {"secrets": [{"name": "OLD_PAT"}]},
        }
    )
    code, checks, _ = run(tmp_path, capsys, gh)
    assert code == 1
    assert checks["environment prod in GOVERNANCE.md"]["status"] == "drift"
    assert checks["secret prod/CLOUD_TOKEN in GOVERNANCE.md"]["status"] == "drift"
    assert checks["repository secret OLD_PAT"]["status"] == "drift"


def test_stale_assessment_and_missing_jobs_are_drift(tmp_path, capsys):
    repository(tmp_path, review="2025-01-01")
    write(
        tmp_path,
        ".github/workflows/ci.yml",
        CI.replace("  dco:\n    runs-on: ubuntu-latest\n    steps: []\n", "").replace(
            "[test, dco]", "[test]"
        )
        + "  lint:\n    steps: []\n",
    )
    write(
        tmp_path,
        ".github/workflows/bad.yml",
        "on:\n  pull_request_target:\njobs:\n  x:\n    steps: []\n",
    )
    code, checks, _ = run(tmp_path, capsys)
    assert code == 1
    assert checks["security assessment review date"]["status"] == "drift"
    assert checks["ci.yml: dco job (promised by the documents)"]["status"] == "drift"
    assert checks["ci.yml: every job in gate.needs"]["detail"] == "lint"
    assert checks["bad.yml: pull_request_target"]["status"] == "drift"
    assert checks["bad.yml: top-level permissions"]["status"] == "drift"


def test_codeql_must_be_required_when_it_runs(tmp_path, capsys):
    repository(tmp_path)
    write(
        tmp_path,
        ".github/workflows/codeql.yml",
        "permissions: {}\njobs:\n  analyze:\n    steps: []\n",
    )
    _, checks, _ = run(tmp_path, capsys)
    assert checks["main requires CodeQL"]["status"] == "drift"


def test_unreadable_repository_exits_2(tmp_path, capsys):
    gh = FakeGh()
    del gh.data[f"repos/{REPO}"]
    assert (
        audit.main(["--repo", REPO, "--root", str(repository(tmp_path))], audit.GitHub(gh), TODAY)
        == 2
    )
    assert "cannot read" in capsys.readouterr().err
