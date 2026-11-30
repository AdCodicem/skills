"""Tests for skills/init/scripts/bestpractices.py, with a fake fetch (no network)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from urllib.parse import parse_qs, urlparse

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "init" / "scripts" / "bestpractices.py"
spec = importlib.util.spec_from_file_location("bestpractices", SCRIPT)
bp = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = bp
spec.loader.exec_module(bp)

# The two layouts the badge uses: ordered maps as lists (criteria.yml) and
# plain mappings with folded descriptions (baseline_criteria.yml).
PASSING_YAML = """\
# comment
--- !!omap
- '0': !!omap
  - Basics: !!omap
    - Basic project website content: !!omap
      - description_good:
          category: MUST
          autofill: >
            Look at the README.
      - contribution:
          category: MUST
          met_url_required: true
  - Quality: !!omap
    - Testing: !!omap
      - test_most:
          category: SUGGESTED
- '1': !!omap
  - Basics: !!omap
    - Prerequisites: !!omap
      - achieve_passing:
          category: MUST
"""
BASELINE_YAML = """\
_metadata:
  version: v1
baseline-1:
  Access Control:
    osps_ac_01_01:
      category: MUST
      description: When a user attempts to read or modify a sensitive resource,
        the system MUST require multi-factor authentication.
      na_allowed: 'True'
    osps_ac_03_01:
      category: MUST
      description: >-
        When a direct commit is attempted on the primary branch, an enforcement
        mechanism MUST prevent it.
      na_allowed: 'False'
baseline-2:
  Build and Release:
    osps_br_02_01:
      category: MUST
      description: Releases have unique versions.
"""
# The project JSON names OSPS criteria by their ID (OSPS-AC-01.01).
PROJECT = {"id": 7, "contribution_status": "Met", "OSPS-AC-01.01_status": "Unmet"}


def fake(url: str) -> str:
    if url.endswith("/projects/7.json"):
        return json.dumps(PROJECT)
    if url.endswith("baseline_criteria.yml"):
        return BASELINE_YAML
    if url.endswith("criteria.yml"):
        return PASSING_YAML
    raise OSError(f"unexpected {url}")


def test_parses_both_layouts():
    passing = bp.parse_criteria(PASSING_YAML, "0")
    assert list(passing) == ["description_good", "contribution", "test_most"]
    assert passing["contribution"]["met_url_required"] == "true"
    assert list(bp.parse_criteria(PASSING_YAML, "1")) == ["achieve_passing"]
    baseline = bp.parse_criteria(BASELINE_YAML, "baseline-1")
    assert list(baseline) == ["osps_ac_01_01", "osps_ac_03_01"]
    assert baseline["osps_ac_01_01"]["description"].endswith("multi-factor authentication.")
    assert baseline["osps_ac_03_01"]["description"].startswith("When a direct commit")
    assert baseline["osps_ac_03_01"]["description"].endswith("prevent it.")


def test_unanswered_lists_what_is_left(capsys):
    assert bp.main(["--project", "7", "--section", "passing", "--unanswered", "--json"], fake) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["criterion"] for r in rows] == ["description_good", "test_most"]


def test_answers_are_validated(tmp_path, capsys):
    answers = tmp_path / "a.json"
    answers.write_text(
        json.dumps(
            {
                "osps_ac_03_01": {"status": "N/A", "justification": "x"},
                "contribution": {"status": "Met", "justification": "no link"},
                "nope": {"status": "Met"},
            }
        )
    )
    assert (
        bp.main(["--project", "7", "--section", "baseline-1", "--answers", str(answers)], fake) == 1
    )
    err = capsys.readouterr().err
    assert "osps_ac_03_01: N/A is not allowed" in err
    assert "contribution: not a criterion of this section" in err


def test_links_skip_saved_answers_and_force_replacements(tmp_path, capsys):
    answers = tmp_path / "a.json"
    answers.write_text(
        json.dumps(
            {
                "osps_ac_01_01": {"status": "Met", "justification": "2FA is required."},
                "osps_ac_03_01": {"status": "Met", "justification": "A ruleset."},
            }
        )
    )
    argv = ["--project", "7", "--section", "baseline-1", "--answers", str(answers), "--json"]
    assert bp.main(argv, fake) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["replaced"] == ["osps_ac_01_01"]
    query = parse_qs(urlparse(result["links"][0]).query)
    assert "overrides" not in query
    assert bp.main([*argv, "--force"], fake) == 0
    query = parse_qs(urlparse(json.loads(capsys.readouterr().out)["links"][0]).query)
    assert query["overrides"] == ["osps_ac_01_01_*"]
    assert query["osps_ac_03_01_status"] == ["Met"]
    assert "/projects/7/baseline-1/edit?" in result["links"][0]


def test_links_are_split_under_the_limit():
    data = {}
    answers = {f"c{i}": {"status": "Met", "justification": "x" * 300} for i in range(60)}
    urls, _ = bp.links(7, "passing", data, answers, force=False)
    assert len(urls) > 1
    assert all(len(u) <= bp.LIMIT for u in urls)
    joined = "".join(urls)
    assert all(f"c{i}_status=Met" in joined for i in range(60))


def test_unreadable_project_exits_2(capsys):
    def broken(url: str) -> str:
        raise OSError("offline")

    assert bp.main(["--project", "7", "--section", "passing", "--unanswered"], broken) == 2
    assert "offline" in capsys.readouterr().err


def test_osps_ids_map_to_the_project_keys(capsys):
    assert bp.osps_id("osps_ac_01_01") == "OSPS-AC-01.01"
    assert bp.osps_id("description_good") == "description_good"
    assert (
        bp.main(["--project", "7", "--section", "baseline-1", "--unanswered", "--json"], fake) == 0
    )
    rows = json.loads(capsys.readouterr().out)
    assert [(r["criterion"], r["current"]) for r in rows] == [("osps_ac_03_01", "?")]
