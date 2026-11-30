"""Prepare OpenSSF Best Practices badge answers as pre-filled links for the maintainer.

bestpractices.dev accepts "automation proposals": an edit URL whose query
string carries proposed answers (`<criterion>_status`, `<criterion>_justification`).
The maintainer opens it signed in, reviews the highlighted proposals and saves;
nothing is saved without them, and saving releases the data under the CDLA
Permissive 2.0 license, a decision that stays theirs.

Two uses:

- `--unanswered`: lists the criteria of a section that the project has not
  answered yet (or has answered differently from `--answers`), with their
  level (MUST, SHOULD, SUGGESTED) and text, so the agent can write answers;
- `--answers FILE`: a JSON object `{"criterion": {"status": "Met", "justification":
  "..."}}`; prints links (each under 7,000 characters, the common request-line
  limit) that propose those answers. An answer already saved with another
  status is only proposed, never applied, unless `--force` adds it to the
  `overrides` parameter (the site then replaces it, shown in orange).

Sections: passing, silver, gold, baseline-1, baseline-2, baseline-3. Criteria
names are lowercase with `_` (OSPS-AC-01.01 is `osps_ac_01_01`).

Standard library only; reads https://www.bestpractices.dev and the criteria
files of github.com/coreinfrastructure/best-practices-badge.

Usage:
    python3 scripts/bestpractices.py --project ID --section SECTION --unanswered [--json]
    python3 scripts/bestpractices.py --project ID --section SECTION --answers FILE [--force]

Exit codes: 0 done, 1 an answer is invalid or names an unknown criterion,
2 the project or the criteria cannot be read.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from collections.abc import Callable
from pathlib import Path
from urllib.parse import urlencode

SITE = "https://www.bestpractices.dev"
CRITERIA = (
    "https://raw.githubusercontent.com/coreinfrastructure/best-practices-badge/main/criteria/"
)
SECTIONS = {
    "passing": ("criteria.yml", "0"),
    "silver": ("criteria.yml", "1"),
    "gold": ("criteria.yml", "2"),
    "baseline-1": ("baseline_criteria.yml", "baseline-1"),
    "baseline-2": ("baseline_criteria.yml", "baseline-2"),
    "baseline-3": ("baseline_criteria.yml", "baseline-3"),
}
STATUSES = ("Met", "Unmet", "N/A", "?")
LIMIT = 7000
TIMEOUT = 30

Fetch = Callable[[str], str]


def fetch(url: str) -> str:
    request = urllib.request.Request(url, headers={"User-Agent": "repo-init-bestpractices"})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:  # noqa: S310 (https only)
        return response.read().decode("utf-8")


def parse_criteria(yaml_text: str, key: str) -> dict[str, dict[str, str]]:
    """The criteria of one level, read from the badge's YAML without a YAML library.

    The files nest level > category > subcategory > criterion; a criterion is a
    mapping key whose next indented line declares `category:` (MUST, SHOULD,
    SUGGESTED). Both layouts the badge uses are read: plain mappings
    (baseline_criteria.yml) and ordered maps written as lists of one-key
    mappings (`- key: !!omap`, criteria.yml). Only the keys this script needs
    are kept: category, description, met_url_required, na_allowed.
    """
    rows: list[tuple[int, str]] = []  # (indent, text) with list dashes folded in
    for line in yaml_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or stripped.startswith("---"):
            continue
        indent = len(line) - len(line.lstrip(" "))
        while stripped.startswith("- "):
            stripped, indent = stripped[2:].lstrip(), indent + 2
        rows.append((indent, stripped.removesuffix("!!omap").rstrip()))
    top = min((indent for indent, _ in rows), default=0)

    criteria: dict[str, dict[str, str]] = {}
    in_level = False
    current: str | None = None
    current_indent = -1
    folding: tuple[str, int] | None = None  # (field, indent) of a > or | block
    for index, (indent, text) in enumerate(rows):
        if folding and indent > folding[1] and current:
            field = folding[0]
            criteria[current][field] = f"{criteria[current][field]} {text}".strip()
            continue
        folding = None
        name = text[:-1].strip().strip("'\"") if text.endswith(":") else None
        if indent == top:
            in_level = name == key
            current = None
            continue
        if not in_level:
            continue
        if name and (current is None or indent <= current_indent):
            following = rows[index + 1][1] if index + 1 < len(rows) else ""
            if following.startswith("category:"):
                current, current_indent = name, indent
                criteria[current] = {}
                continue
            current = None
            continue
        if current and indent > current_indent and ":" in text:
            field, _, value = text.partition(":")
            value = value.strip()
            if field in {"category", "description", "met_url_required", "na_allowed"}:
                folded = value in {">", ">-", "|", "|-"}
                criteria[current][field] = "" if folded else value.strip("'\"")
                # Lines indented below the field continue its value, folded or plain.
                folding = (field, indent)
    return criteria


def load(project: int, section: str, get: Fetch) -> tuple[dict, dict[str, dict[str, str]]]:
    data = json.loads(get(f"{SITE}/projects/{project}.json"))
    file_name, key = SECTIONS[section]
    return data, parse_criteria(get(CRITERIA + file_name), key)


def osps_id(name: str) -> str:
    """`osps_ac_01_01` -> `OSPS-AC-01.01`, the key the project JSON uses."""
    parts = name.split("_")
    if len(parts) != 4 or parts[0] != "osps":
        return name
    return f"OSPS-{parts[1].upper()}-{parts[2]}.{parts[3]}"


def status(data: dict, name: str) -> str:
    """The saved status of a criterion: passing criteria by name, OSPS by their ID."""
    return data.get(f"{name}_status") or data.get(f"{osps_id(name)}_status") or "?"


def unanswered(
    data: dict, criteria: dict[str, dict[str, str]], answers: dict | None = None
) -> list[dict]:
    rows = []
    for name, info in criteria.items():
        current = status(data, name)
        proposed = (answers or {}).get(name, {}).get("status")
        if current == "?" or (proposed and proposed != current):
            rows.append(
                {
                    "criterion": name,
                    "level": info.get("category", ""),
                    "current": current,
                    "url_required": info.get("met_url_required", "").lower() == "true",
                    "na_allowed": info.get("na_allowed", "").lower() == "true",
                    "description": info.get("description", ""),
                }
            )
    return rows


def validate(answers: dict, criteria: dict[str, dict[str, str]]) -> list[str]:
    errors = []
    for name, answer in answers.items():
        if name not in criteria:
            errors.append(f"{name}: not a criterion of this section")
            continue
        status = answer.get("status")
        if status not in STATUSES:
            errors.append(f"{name}: status {status!r} is not one of {', '.join(STATUSES)}")
        if status == "N/A" and criteria[name].get("na_allowed", "").lower() != "true":
            errors.append(f"{name}: N/A is not allowed")
        justification = answer.get("justification", "")
        url_required = criteria[name].get("met_url_required", "").lower() == "true"
        if status == "Met" and url_required and "https://" not in justification:
            errors.append(f"{name}: Met needs a URL in the justification")
    return errors


def links(
    project: int, section: str, data: dict, answers: dict, force: bool
) -> tuple[list[str], list[str]]:
    """The edit links, and the criteria whose saved answer they would replace."""
    base = f"{SITE}/en/projects/{project}/{section}/edit?"
    pairs: list[tuple[str, str]] = []
    replaced: list[str] = []
    for name, answer in answers.items():
        current = status(data, name)
        if current == answer["status"] and not force:
            continue
        if current != "?" and current != answer["status"]:
            replaced.append(name)
        pairs.append((f"{name}_status", answer["status"]))
        if answer.get("justification"):
            pairs.append((f"{name}_justification", answer["justification"]))
    overrides = [("overrides", ",".join(f"{n}_*" for n in replaced))] if force and replaced else []
    batches: list[list[tuple[str, str]]] = [[]]
    for i in range(0, len(pairs), 2):
        item = pairs[i : i + 2] if pairs[i][0].endswith("_status") else pairs[i : i + 1]
        candidate = batches[-1] + item
        if batches[-1] and len(base + urlencode(candidate + overrides)) > LIMIT:
            batches.append([])
        batches[-1] += item
    urls = [base + urlencode(b + overrides) for b in batches if b]
    return urls, replaced


def main(argv: list[str] | None = None, get: Fetch = fetch) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--project", type=int, required=True, help="the bestpractices.dev ID")
    parser.add_argument("--section", required=True, choices=SECTIONS)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--unanswered", action="store_true", help="list what is left")
    action.add_argument("--answers", type=Path, help="JSON file of proposed answers")
    parser.add_argument("--force", action="store_true", help="replace answers already saved")
    parser.add_argument("--json", action="store_true", help="print JSON")
    args = parser.parse_args(argv)
    try:
        data, criteria = load(args.project, args.section, get)
    except (OSError, ValueError) as exc:
        print(f"error: cannot read the project or the criteria: {exc}", file=sys.stderr)
        return 2
    if args.unanswered:
        rows = unanswered(data, criteria)
        if args.json:
            print(json.dumps(rows, indent=2))
        else:
            for row in rows:
                flags = " (URL)" if row["url_required"] else ""
                print(f"{row['criterion']} [{row['level']}{flags}] {row['description']}")
            print(f"\n{len(rows)} of {len(criteria)} criteria left in {args.section}.")
        return 0
    answers = json.loads(args.answers.read_text(encoding="utf-8"))
    errors = validate(answers, criteria)
    if errors:
        print("\n".join(f"error: {e}" for e in errors), file=sys.stderr)
        return 1
    urls, replaced = links(args.project, args.section, data, answers, args.force)
    if args.json:
        print(json.dumps({"links": urls, "replaced": replaced}, indent=2))
        return 0
    for i, url in enumerate(urls, 1):
        print(f"Batch {i}: {url}")
    if replaced:
        verb = "replaces" if args.force else "only proposes (pass --force to replace)"
        print(f"\nAlready answered differently, this {verb}: {', '.join(replaced)}")
    if not urls:
        print("Nothing to propose: every answer is already saved.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
