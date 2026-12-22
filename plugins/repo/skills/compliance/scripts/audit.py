"""Collect the facts a repository's security claims rest on, and flag mechanical drift.

Reads the working tree and, through `gh api`, the repository's settings, then
prints the facts (collaborators, environments and their secret names,
repository-level secret names, rulesets with their checks and bypass actors, installed
GitHub Apps, workflow jobs) and one finding per check:

- the claim documents exist (GOVERNANCE, SECURITY, CONTRIBUTING, architecture,
  security assessment) and the security assessment was reviewed within a year;
- every collaborator, environment and secret name appears in GOVERNANCE.md,
  and no secret lives at repository level;
- every workflow sets `permissions: {}`, none uses `pull_request_target`,
  every job of `ci.yml` is in `gate.needs`, the `dco` and
  `dependency-review` jobs exist when the documents promise them, and
  `release.yml` attests what it publishes;
- the rulesets require `gate` and, when `codeql.yml` exists, `CodeQL`;
- with `--project`, no criterion of the claimed sections is left unanswered on
  bestpractices.dev (through the `init` skill's bestpractices.py).

Statuses: ok, drift (a claim no longer holds), missing (evidence absent),
unknown (could not read). Narrative checks (does the architecture still list
every interface?) are left to the skill, which compares the documents with
these facts.

Standard library only; `gh` authenticated with read access to the
repository's settings (admin for secrets and environments).

Usage:
    python3 scripts/audit.py --repo OWNER/NAME [--root PATH] [--project ID]
        [--section passing --section baseline-2 ...] [--json]

Exit codes: 0 no drift, 1 drift or missing evidence, 2 the repository cannot
be read.
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import os
import re
import subprocess
import sys
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path

TIMEOUT = 60
REVIEW_MAX_DAYS = 365
DOCS = {
    "GOVERNANCE.md": ["GOVERNANCE.md"],
    "SECURITY.md": ["SECURITY.md", ".github/SECURITY.md"],
    "CONTRIBUTING.md": ["CONTRIBUTING.md", ".github/CONTRIBUTING.md"],
    "architecture": ["ARCHITECTURE.md", "docs/architecture.md"],
    "security assessment": ["docs/security-assessment.md"],
}
BESTPRACTICES = Path(__file__).resolve().parents[2] / "init" / "scripts" / "bestpractices.py"

Runner = Callable[[list[str]], tuple[int, str, str]]


@dataclass
class Finding:
    area: str
    check: str
    status: str  # ok, drift, missing, unknown
    detail: str = ""


@dataclass
class Report:
    facts: dict = field(default_factory=dict)
    findings: list[Finding] = field(default_factory=list)

    def add(self, area: str, check: str, status: str, detail: str = "") -> None:
        self.findings.append(Finding(area, check, status, detail))


def find_tool(name: str) -> str | None:
    """The path of a program, looked up in the absolute folders of PATH only.

    By name, Windows looks in the current folder first, which is often the
    repository being analyzed: a program stored there must never run.
    """
    file = f"{name}.exe" if os.name == "nt" else name
    for folder in os.get_exec_path():
        candidate = Path(folder) / file
        if candidate.is_absolute() and candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    return None


def run_gh(args: list[str]) -> tuple[int, str, str]:
    gh = find_tool("gh")
    if gh is None:
        return 127, "", "gh is not installed"
    try:
        done = subprocess.run([gh, *args], capture_output=True, text=True, timeout=TIMEOUT)
    except (OSError, subprocess.SubprocessError) as exc:
        return 127, "", str(exc)
    return done.returncode, done.stdout, done.stderr


class GitHub:
    def __init__(self, runner: Runner = run_gh) -> None:
        self.runner = runner

    def get(self, endpoint: str) -> object | None:
        """The JSON at `endpoint`, or None when it cannot be read."""
        code, out, _ = self.runner(["api", "--paginate", endpoint])
        if code != 0:
            return None
        try:
            return json.loads(out) if out.strip() else None
        except json.JSONDecodeError:
            # --paginate concatenates JSON arrays: "[...][...]".
            return json.loads("[" + out.replace("][", ",")[1:-1] + "]")


def find_doc(root: Path, name: str) -> Path | None:
    return next((root / p for p in DOCS[name] if (root / p).is_file()), None)


def check_documents(root: Path, report: Report, today: dt.date) -> str:
    """Existence of the claim documents and the assessment's review date."""
    for name in DOCS:
        path = find_doc(root, name)
        report.add("documents", name, "ok" if path else "missing", str(path or ""))
    assessment = find_doc(root, "security assessment")
    if assessment:
        text = assessment.read_text(encoding="utf-8")
        match = re.search(r"Last review:\s*(\d{4}-\d{2}-\d{2})", text)
        if not match:
            report.add(
                "documents",
                "security assessment review date",
                "missing",
                "no 'Last review: YYYY-MM-DD'",
            )
        else:
            age = (today - dt.date.fromisoformat(match[1])).days
            status = "ok" if age <= REVIEW_MAX_DAYS else "drift"
            report.add(
                "documents",
                "security assessment review date",
                status,
                f"{match[1]}, {age} days ago",
            )
    governance = find_doc(root, "GOVERNANCE.md")
    return governance.read_text(encoding="utf-8") if governance else ""


def _jobs(text: str) -> dict[str, int]:
    """Job ids of a workflow and the line where each starts (two-space indent)."""
    jobs: dict[str, int] = {}
    in_jobs = False
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("jobs:"):
            in_jobs = True
            continue
        if in_jobs and re.match(r"^\S", line):
            in_jobs = False
        if in_jobs and (match := re.match(r"^  ([A-Za-z0-9_-]+):\s*$", line)):
            jobs[match[1]] = number
    return jobs


def check_workflows(root: Path, report: Report, documents: str) -> None:
    folder = root / ".github" / "workflows"
    workflows = sorted(folder.glob("*.yml")) + sorted(folder.glob("*.yaml"))
    report.facts["workflows"] = {}
    for path in workflows:
        text = path.read_text(encoding="utf-8")
        report.facts["workflows"][path.name] = sorted(_jobs(text))
        top = re.search(r"^permissions:\s*(.*)$", text, re.M)
        status = "ok" if top and top[1].strip() in ("{}", "read-all") else "drift"
        report.add(
            "workflows", f"{path.name}: top-level permissions", status, top[0] if top else "none"
        )
        if re.search(r"^\s*pull_request_target\s*:", text, re.M):
            report.add("workflows", f"{path.name}: pull_request_target", "drift", "present")
    ci = folder / "ci.yml"
    if not ci.is_file():
        report.add("workflows", "ci.yml", "missing")
        return
    text = ci.read_text(encoding="utf-8")
    jobs = _jobs(text)
    needs = re.search(r"^  gate:\n(?:.*\n)*?\s+needs:\s*\[([^\]]*)\]", text, re.M)
    if "gate" not in jobs or not needs:
        report.add("workflows", "ci.yml: gate", "missing", "no gate job with needs")
    else:
        listed = {n.strip() for n in needs[1].split(",") if n.strip()}
        left_out = sorted(set(jobs) - listed - {"gate"})
        status = "ok" if not left_out else "drift"
        report.add("workflows", "ci.yml: every job in gate.needs", status, ", ".join(left_out))
    promised = {
        "dco": re.search(r"Signed-off-by|\bDCO\b", documents),
        "dependency-review": re.search(r"dependency[- ]review", documents, re.I),
    }
    for job, promise in promised.items():
        if promise:
            status = "ok" if job in jobs else "drift"
            report.add("workflows", f"ci.yml: {job} job (promised by the documents)", status)
    release = folder / "release.yml"
    if release.is_file() and re.search(r"attest", documents, re.I):
        status = "ok" if "actions/attest" in release.read_text(encoding="utf-8") else "drift"
        report.add("workflows", "release.yml: attestations (promised by SECURITY.md)", status)


def _listed_names(listing: object) -> list[str]:
    """The `name` of each entry of a GitHub listing (`{"total_count": n, "<items>": [...]}`)."""
    if not isinstance(listing, dict):
        return []
    entries = next((v for k, v in listing.items() if isinstance(v, list)), [])
    return [str(entry.get("name")) for entry in entries if isinstance(entry, dict)]


def check_github(repo: str, gh: GitHub, report: Report, governance: str, root: Path) -> bool:
    info = gh.get(f"repos/{repo}")
    if not isinstance(info, dict):
        return False
    collaborators = gh.get(f"repos/{repo}/collaborators?affiliation=direct&per_page=100")
    if isinstance(collaborators, list):
        writers = [
            c["login"]
            for c in collaborators
            if (c.get("permissions") or {}).get("push") or (c.get("permissions") or {}).get("admin")
        ]
        report.facts["collaborators"] = writers
        for login in writers:
            status = "ok" if f"@{login}".lower() in governance.lower() else "drift"
            report.add("access", f"collaborator @{login} in GOVERNANCE.md", status)
    else:
        report.add("access", "collaborators", "unknown", "needs admin read")
    environments = gh.get(f"repos/{repo}/environments")
    envs = (
        [e["name"] for e in (environments or {}).get("environments", [])]
        if isinstance(environments, dict)
        else []
    )
    report.facts["environments"] = {}
    for env in envs:
        # Only the names GitHub lists; the API never returns values.
        names = _listed_names(gh.get(f"repos/{repo}/environments/{env}/secrets"))
        report.facts["environments"][env] = names
        report.add(
            "access",
            f"environment {env} in GOVERNANCE.md",
            "ok" if f"`{env}`" in governance else "drift",
        )
        for name in names:
            status = "ok" if name in governance else "drift"
            report.add("access", f"secret {env}/{name} in GOVERNANCE.md", status)
    names = _listed_names(gh.get(f"repos/{repo}/actions/secrets"))
    report.facts["repository_level"] = names
    for name in names:
        report.add("access", f"repository secret {name}", "drift", "secrets belong in environments")
    rulesets = gh.get(f"repos/{repo}/rulesets")
    summary = {}
    for item in rulesets if isinstance(rulesets, list) else []:
        detail = gh.get(f"repos/{repo}/rulesets/{item['id']}")
        if not isinstance(detail, dict):
            continue
        checks = []
        for rule in detail.get("rules", []):
            if rule.get("type") == "required_status_checks":
                checks = [c["context"] for c in rule["parameters"]["required_status_checks"]]
        summary[detail["name"]] = {
            "checks": checks,
            "bypass": [
                f"{a.get('actor_type')}:{a.get('actor_id')}:{a.get('bypass_mode')}"
                for a in detail.get("bypass_actors") or []
            ],
        }
    report.facts["rulesets"] = summary
    # GitHub Apps trusted by the rulesets: GOVERNANCE.md must name each by its
    # App ID (a user token cannot list App installations).
    app_ids = sorted(
        {
            entry.split(":")[1]
            for ruleset in summary.values()
            for entry in ruleset["bypass"]
            if entry.startswith("Integration:")
        }
    )
    for app_id in app_ids:
        status = "ok" if re.search(rf"\b{app_id}\b", governance) else "drift"
        report.add("access", f"GitHub App {app_id} (ruleset bypass) in GOVERNANCE.md", status)
    main = summary.get("main", {})
    report.add(
        "rulesets", "main requires gate", "ok" if "gate" in main.get("checks", []) else "drift"
    )
    if (root / ".github" / "workflows" / "codeql.yml").is_file():
        status = "ok" if "CodeQL" in main.get("checks", []) else "drift"
        report.add("rulesets", "main requires CodeQL", status)
    installations = gh.get("user/installations")
    apps = []
    for inst in (
        (installations or {}).get("installations", []) if isinstance(installations, dict) else []
    ):
        repos = gh.get(f"user/installations/{inst['id']}/repositories?per_page=100")
        names = (
            [r["full_name"] for r in (repos or {}).get("repositories", [])]
            if isinstance(repos, dict)
            else []
        )
        if repo in names or inst.get("repository_selection") == "all":
            apps.append({"slug": inst.get("app_slug"), "id": inst.get("app_id")})
    report.facts["apps"] = apps
    return True


def check_badge(project: int, sections: list[str], report: Report) -> None:
    spec = importlib.util.spec_from_file_location("bestpractices", BESTPRACTICES)
    if not spec or not spec.loader or not BESTPRACTICES.is_file():
        report.add("badge", "bestpractices.py", "unknown", f"not found at {BESTPRACTICES}")
        return
    bp = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = bp
    spec.loader.exec_module(bp)
    for section in sections:
        try:
            data, criteria = bp.load(project, section, bp.fetch)
        except (OSError, ValueError) as exc:
            report.add("badge", section, "unknown", str(exc))
            continue
        left = [r["criterion"] for r in bp.unanswered(data, criteria)]
        unmet = [n for n in criteria if bp.status(data, n) == "Unmet"]
        report.add(
            "badge", f"{section}: unanswered", "ok" if not left else "drift", ", ".join(left)
        )
        if unmet:
            report.add("badge", f"{section}: Unmet", "ok", ", ".join(unmet))


def audit(args: argparse.Namespace, gh: GitHub, today: dt.date) -> tuple[Report, bool]:
    root = Path(args.root)
    report = Report()
    governance = check_documents(root, report, today)
    documents = "\n".join(
        p.read_text(encoding="utf-8")
        for name in ("SECURITY.md", "CONTRIBUTING.md", "GOVERNANCE.md")
        if (p := find_doc(root, name))
    )
    check_workflows(root, report, documents)
    readable = check_github(args.repo, gh, report, governance, root)
    if args.project:
        check_badge(args.project, args.section or ["passing", "baseline-1", "baseline-2"], report)
    return report, readable


def main(
    argv: list[str] | None = None, gh: GitHub | None = None, today: dt.date | None = None
) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--repo", required=True, help="OWNER/NAME")
    parser.add_argument("--root", default=".", help="the repository's working tree")
    parser.add_argument("--project", type=int, help="bestpractices.dev project ID")
    parser.add_argument("--section", action="append", help="badge section claimed (repeat)")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    report, readable = audit(args, gh or GitHub(), today or dt.date.today())
    if not readable:
        print(f"error: cannot read repos/{args.repo}: is gh authenticated?", file=sys.stderr)
        return 2
    if args.json:
        print(
            json.dumps(
                {"facts": report.facts, "findings": [asdict(f) for f in report.findings]}, indent=2
            )
        )
    else:
        for f in report.findings:
            print(f"  {f.status:<8} {f.area}: {f.check}" + (f" ({f.detail})" if f.detail else ""))
        print("\nFacts:", json.dumps(report.facts, indent=2))
    return 1 if any(f.status in ("drift", "missing") for f in report.findings) else 0


if __name__ == "__main__":
    sys.exit(main())
