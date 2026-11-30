"""Tests for skills/init/scripts/project_tracking.py, with a fake gh."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest
import yaml

SKILL = Path(__file__).resolve().parents[1] / "skills" / "init"
SCRIPT = SKILL / "scripts" / "project_tracking.py"
TEMPLATES = SKILL / "templates" / "project"
spec = importlib.util.spec_from_file_location("project_tracking", SCRIPT)
pt = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = pt
spec.loader.exec_module(pt)

REPO = "me/lib"
ROADMAP = """# Roadmap

| # | Milestone | Size | Depends on | State |
|---|-----------|------|------------|-------|
| M00 | Foundations | S | — | done |
| M01 | Reading | L | M00 | in progress |
| M02 | Sprint 4 | M | M01 | to do |

## M01 — Reading

**Goal**: read every file
without loading it whole.

## Open questions

| Subject | What would trigger it |
|---------|-----------------------|
| Plugins | A second consumer |
"""


class FakeGh:
    """Answers `gh api` from tables; records writes and GraphQL calls."""

    def __init__(self, lists=None, graphql=None, fail=()):
        self.lists = lists or {}
        self.graphql = graphql or (lambda query, variables: {"data": {}})
        self.fail = set(fail)
        self.writes: list[tuple[str, str, object]] = []

    def __call__(self, args, stdin):
        assert args[0] == "api"
        if args[1] == "--paginate":
            endpoint = args[3].removeprefix(f"repos/{REPO}/")
            if endpoint not in self.lists:
                return 1, "", f"gh: Not Found (HTTP 404) {endpoint}"
            return 0, json.dumps([self.lists[endpoint]]), ""
        if args[1] == "graphql":
            body = json.loads(stdin)
            return 0, json.dumps(self.graphql(body["query"], body["variables"])), ""
        method, endpoint = args[2], args[3].removeprefix(f"repos/{REPO}/")
        body = json.loads(stdin) if stdin else None
        self.writes.append((method, endpoint, body))
        if (method, endpoint) in self.fail:
            return 1, "", "gh: Validation Failed (HTTP 422)"
        return 0, json.dumps({"number": 99}), ""


def write_repo(root: Path, roadmap: str = ROADMAP, labels=None) -> Path:
    (root / "docs" / "milestones").mkdir(parents=True)
    (root / "docs" / "roadmap.md").write_text(roadmap, encoding="utf-8")
    (root / "docs" / "milestones" / "M00.md").write_text(
        "# M00\n\n## Goal\n\nBuild and test\nwithout surprises.\n\n## Slices\n", encoding="utf-8"
    )
    (root / ".github").mkdir()
    labels = labels or [{"name": "debt", "color": "d93f0b", "description": "Known debt"}]
    (root / ".github" / "labels.json").write_text(json.dumps(labels), encoding="utf-8")
    return root


def run(root, fake, *commands, apply=False):
    argv = ["--root", str(root), "--repo", REPO, *commands] + (["--apply"] if apply else [])
    return pt.main(argv, runner=fake)


# --- Reading -------------------------------------------------------------------------------------


def test_read_roadmap_and_goals():
    rows = pt.read_roadmap(ROADMAP)
    assert [m.title for m in rows] == ["M00 — Foundations", "M01 — Reading", "M02 — Sprint 4"]
    assert rows[1].depends == "M00"
    assert pt.read_roadmap_goal(ROADMAP, rows[1]) == "Read every file without loading it whole."
    assert pt.read_roadmap_goal(ROADMAP, rows[2]) is None
    assert pt.read_open_questions(ROADMAP) == [pt.OpenQuestion("Plugins", "A second consumer")]


@pytest.mark.parametrize(
    ("line", "expected"),
    [
        ("Blocked by: #5, #6", [(10, 5), (10, 6)]),
        ("- **Blocked by:** #5", [(10, 5)]),
        ("**Blocks**: #20 and M03 slice 1", [(20, 10)]),
        ("blocks: owner/other#3", []),
        ("Mentions #5 in passing", []),
    ],
)
def test_read_dependencies(line, expected):
    found = pt.read_dependencies(10, f"Intro\n\n{line}\n")
    assert [(d.blocked, d.blocking) for d in found] == expected


def test_dependencies_in_fenced_code_are_ignored():
    body = "```\nBlocked by: #5\n```\nBlocked by: #6"
    assert pt.read_dependencies(10, body) == [pt.Dependency(10, 6)]


# --- Planning ------------------------------------------------------------------------------------


def test_plan_labels_creates_aligns_and_reports_the_rest():
    wanted = [
        {"name": "debt", "color": "d93f0b", "description": "Known debt"},
        {"name": "slice", "color": "1d76db", "description": "A slice"},
    ]
    existing = [
        {"name": "Debt", "color": "D93F0B", "description": "old"},
        {"name": "bug", "color": "d73a4a", "description": ""},
    ]
    actions = pt.plan_labels(wanted, existing)
    assert [(a.kind, a.what) for a in actions][:2] == [("update", "Debt"), ("create", "slice")]
    assert actions[0].fields == {"new_name": "debt", "description": "Known debt"}
    assert actions[2].kind == "note" and "bug" in actions[2].what
    assert not actions[2].pending


def test_plan_milestones_matches_by_id_then_by_name():
    wanted = [(m, f"desc {m.id}") for m in pt.read_roadmap(ROADMAP)]
    existing = [
        {"number": 1, "title": "M00 — Foundations", "description": "desc M00", "state": "open"},
        {"number": 2, "title": "sprint 4", "description": "", "state": "open"},
        {"number": 3, "title": "v2.0", "description": "", "state": "open"},
    ]
    actions = {a.what: a for a in pt.plan_milestones(wanted, existing)}
    assert actions["M00 — Foundations"].fields == {"state": "closed"}
    assert actions["M01 — Reading"].kind == "create"
    assert actions["M01 — Reading"].fields["state"] == "open"
    rename = actions["sprint 4 -> M02 — Sprint 4 (rename)"]
    assert rename.number == 2 and rename.fields["title"] == "M02 — Sprint 4"
    notes = [a.what for a in actions.values() if a.kind == "note"]
    assert len(notes) == 1 and "v2.0" in notes[0]


def test_plan_milestones_refuses_two_claims():
    wanted = [(pt.read_roadmap(ROADMAP)[0], "d")]
    existing = [
        {"number": 1, "title": "M00 — Foundations", "state": "open"},
        {"number": 2, "title": "M00 — Old", "state": "open"},
    ]
    with pytest.raises(pt.TrackingError, match="#1, #2"):
        pt.plan_milestones(wanted, existing)


def test_milestone_description_points_at_the_specification():
    m = pt.read_roadmap(ROADMAP)[1]
    text = pt.milestone_description(m, "Read.", REPO, has_specification=False)
    assert text.startswith("Read.\n\nSize L, depends on M00.")
    assert text.endswith(pt.MIRRORED)
    assert "docs/roadmap.md#m01--reading" in text
    first = pt.milestone_description(pt.read_roadmap(ROADMAP)[0], None, REPO, True)
    assert "depends on nothing" in first and "docs/milestones/M00.md" in first


def test_draft_rows_adopts_unknown_milestones():
    roadmap = pt.read_roadmap(ROADMAP)
    existing = [
        {"number": 4, "title": "Sprint 4", "state": "open"},
        {"number": 5, "title": "v1.0", "state": "closed"},
        {"number": 6, "title": "Beta | public", "state": "open", "closed_issues": 2},
        {"number": 7, "title": "M07 — Kept id", "state": "open"},
        {"number": 1, "title": "M00 — Foundations", "state": "closed"},
    ]
    assert pt.draft_rows(roadmap, existing) == [
        "| M03 | v1.0 | M | — | done |",
        "| M04 | Beta / public | M | — | in progress |",
        "| M07 | Kept id | M | — | to do |",
    ]
    assert pt.draft_rows([], [{"number": 1, "title": "Next", "state": "open"}]) == [
        "| M00 | Next | M | — | to do |"
    ]


# --- Running -------------------------------------------------------------------------------------


def lists(**overrides):
    base = {
        "labels?per_page=100": [{"name": "bug", "color": "d73a4a", "description": ""}],
        "milestones?state=all&per_page=100": [],
        "issues?state=all&per_page=100": [],
    }
    base.update(overrides)
    return base


def test_plan_changes_nothing_and_exits_1(tmp_path, capsys):
    fake = FakeGh(lists())
    assert run(write_repo(tmp_path), fake, "labels", "milestones") == 1
    assert fake.writes == []
    out = capsys.readouterr().out
    assert "label create: debt" in out and "milestone create: M01 — Reading" in out
    assert "--apply" in out


def test_apply_creates_and_writes_the_summary(tmp_path, monkeypatch):
    summary = tmp_path / "summary.md"
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    fake = FakeGh(lists())
    assert run(write_repo(tmp_path / "r"), fake, "labels", "milestones", apply=True) == 0
    assert ("POST", "labels", {"name": "debt", "color": "d93f0b", "description": "Known debt"}) in (
        fake.writes
    )
    created = {body["title"]: body for method, path, body in fake.writes if path == "milestones"}
    assert set(created) == {"M00 — Foundations", "M01 — Reading", "M02 — Sprint 4"}
    assert created["M00 — Foundations"]["state"] == "closed"
    assert created["M00 — Foundations"]["description"].startswith("Build and test without")
    assert "## Tracking" in summary.read_text(encoding="utf-8")


def test_nothing_to_do_exits_0(tmp_path, capsys):
    root = write_repo(tmp_path)
    wanted = pt.wanted_milestones(root, REPO)
    existing = [
        {"number": i, "title": m.title, "description": d, "state": "closed" if i == 0 else "open"}
        for i, (m, d) in enumerate(wanted)
    ]
    labels = [{"name": "debt", "color": "d93f0b", "description": "Known debt"}]
    fake = FakeGh(
        lists(**{"milestones?state=all&per_page=100": existing, "labels?per_page=100": labels})
    )
    assert run(root, fake, "labels", "milestones") == 0
    assert "all 3 match the roadmap" in capsys.readouterr().out


def test_failed_write_exits_1(tmp_path):
    fake = FakeGh(lists(), fail={("POST", "labels")})
    assert run(write_repo(tmp_path), fake, "labels", apply=True) == 1


def test_unreadable_inputs_exit_2(tmp_path, capsys):
    assert run(tmp_path, FakeGh(lists()), "milestones") == 2
    assert "docs/roadmap.md" in capsys.readouterr().err
    root = write_repo(tmp_path / "r", roadmap="# Roadmap\n")
    assert run(root, FakeGh(lists()), "milestones") == 2
    assert run(write_repo(tmp_path / "s"), FakeGh({}), "labels") == 2


def test_missing_repo_exits_2(tmp_path, monkeypatch):
    monkeypatch.delenv("GITHUB_REPOSITORY", raising=False)
    assert pt.main(["--root", str(tmp_path), "labels"], runner=FakeGh()) == 2


def issue(number, body="", association="OWNER", blocked_by=0):
    return {
        "number": number,
        "id": 1000 + number,
        "body": body,
        "author_association": association,
        "issue_dependencies_summary": {"total_blocked_by": blocked_by},
    }


def test_dependencies_follow_trusted_bodies(tmp_path, capsys):
    issues = [
        issue(1, "Blocked by: #2, #3, #1"),
        issue(2),
        issue(3, blocked_by=1),
        issue(4, "Blocks: #1", association="NONE"),
        issue(5, "Blocked by: #77"),
        {"number": 6, "id": 1006, "pull_request": {}, "body": "Blocked by: #1"},
    ]
    existing = {
        "issues/3/dependencies/blocked_by?per_page=100": [
            {"number": 2, "repository_url": f"https://api.github.com/repos/{REPO}"},
            {"number": 9, "repository_url": "https://api.github.com/repos/other/repo"},
        ]
    }
    fake = FakeGh(lists(**{"issues?state=all&per_page=100": issues}, **existing))
    assert run(tmp_path, fake, "dependencies", apply=True) == 0
    assert fake.writes == [
        ("POST", "issues/1/dependencies/blocked_by", {"issue_id": 1002}),
        ("POST", "issues/1/dependencies/blocked_by", {"issue_id": 1003}),
        ("DELETE", "issues/3/dependencies/blocked_by/1002", None),
    ]
    out = capsys.readouterr().out
    assert "#1: names itself" in out
    assert "#4: opened by a non-collaborator" in out
    assert "#5: #77 is not an issue" in out


def discussions_graphql(categories=("Ideas", "Q&A"), titles=("Plugins",)):
    calls = []

    def answer(query, variables):
        calls.append(variables)
        if "createDiscussion" in query:
            return {"data": {"createDiscussion": {"discussion": {"number": 8, "url": "u"}}}}
        return {
            "data": {
                "repository": {
                    "id": "R1",
                    "discussionCategories": {
                        "nodes": [{"id": f"C{i}", "name": n} for i, n in enumerate(categories)]
                    },
                    "discussions": {
                        "nodes": [{"title": t} for t in titles],
                        "pageInfo": {"hasNextPage": False, "endCursor": None},
                    },
                }
            }
        }

    return answer, calls


def test_discussions_open_only_the_missing_ones(tmp_path):
    root = write_repo(tmp_path)
    answer, calls = discussions_graphql(titles=("plugins",))
    assert run(root, FakeGh(graphql=answer), "discussions", apply=True) == 0
    assert len(calls) == 1
    answer, calls = discussions_graphql(titles=())
    assert run(root, FakeGh(graphql=answer), "discussions", apply=True) == 0
    created = calls[-1]
    assert created["category"] == "C0" and created["title"] == "Plugins"
    assert "A second consumer" in created["body"]


def test_discussions_need_the_ideas_category(tmp_path):
    answer, _ = discussions_graphql(categories=("General",), titles=())
    assert run(write_repo(tmp_path), FakeGh(graphql=answer), "discussions") == 2


def test_draft_roadmap_prints_rows(tmp_path, capsys):
    existing = [{"number": 3, "title": "Sprint 9", "state": "open"}]
    fake = FakeGh(lists(**{"milestones?state=all&per_page=100": existing}))
    assert run(write_repo(tmp_path), fake, "draft-roadmap", apply=True) == 0
    assert "| M03 | Sprint 9 | M | — | to do |" in capsys.readouterr().out
    assert fake.writes == []


# --- Templates -----------------------------------------------------------------------------------


def test_template_roadmap_and_specification_are_read():
    roadmap = (TEMPLATES / "docs" / "roadmap.md").read_text(encoding="utf-8")
    rows = pt.read_roadmap(roadmap)
    assert [m.id for m in rows] == ["M00"]
    assert pt.read_roadmap_goal(roadmap, rows[0])
    spec_text = (TEMPLATES / "docs" / "milestones" / "M00.md").read_text(encoding="utf-8")
    assert pt.read_goal(spec_text, "## Goal")
    assert len(pt.read_open_questions(roadmap)) == 1


def test_template_labels_are_well_formed():
    labels = json.loads((TEMPLATES / "dot-github" / "labels.json").read_text(encoding="utf-8"))
    names = [label["name"] for label in labels]
    assert len(names) == len(set(names))
    assert {"slice", "debt", "review", "maintainer", "dependencies", "security"} <= set(names)
    for label in labels:
        assert set(label) == {"name", "color", "description"}
        assert re.fullmatch(r"[0-9a-f]{6}", label["color"])
        assert 0 < len(label["description"]) <= 100


def test_template_workflow_runs_the_copied_script_with_known_commands():
    workflow = yaml.safe_load(
        (TEMPLATES / "dot-github" / "workflows" / "tracking.yml").read_text(encoding="utf-8")
    )
    runs = [s["run"] for job in workflow["jobs"].values() for s in job["steps"] if "run" in s]
    assert len(runs) == 3
    for line in runs:
        words = line.split()
        assert words[:3] == ["python3", ".github/scripts/sync_tracking.py", "--apply"]
        assert set(words[3:]) <= set(pt.COMMANDS)


def test_issue_forms_use_managed_labels():
    labels = {
        label["name"]
        for label in json.loads(
            (TEMPLATES / "dot-github" / "labels.json").read_text(encoding="utf-8")
        )
    }
    for form in (TEMPLATES / "dot-github" / "ISSUE_TEMPLATE").glob("*.yml"):
        data = yaml.safe_load(form.read_text(encoding="utf-8"))
        assert set(data["labels"]) <= labels, form.name
