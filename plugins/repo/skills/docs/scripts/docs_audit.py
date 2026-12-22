"""Inventory a repository's documentation and point at pages that may break Diataxis.

Finds the documentation (a Docusaurus, MkDocs, VitePress or DocFX site, and
plain Markdown under docs/), gives each page the type of the section folder it
lives in, and prints mechanical hints to read before judging a page:

- sections: empty, or two folders for the same type;
- pages: outside the four sections, without a title, too short, linking to a
  Markdown file that does not exist, linking to no other section;
- tutorials: "you will learn", alternatives offered to the learner;
- tutorials and guides: long prose or a long table between the actions;
- guides: a title that is not "How to ...", nothing to do on the page;
- reference and concepts: step-by-step instructions.

A hint is a reason to read the page, never a verdict: word patterns cover
English and French only. Repository files (README, CONTRIBUTING, decision
records, architecture, roadmap...) are listed, not typed. Generated API pages
(reference/api/) and version snapshots (versioned_docs/) are counted only.

Reads files, writes nothing, uses no network. Standard library only.

Usage:
    python3 scripts/docs_audit.py [--root PATH] [--docs DIR ...] [--json]

--docs replaces the detected documentation folders (relative to the root).

Exit codes: 0 audited, with or without hints; 2 no documentation found or the
folder cannot be read.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import asdict, dataclass, field
from itertools import pairwise
from pathlib import Path
from urllib.parse import unquote

MAX_FILES = 5000
MARKDOWN = {".md", ".mdx", ".markdown"}
PLAIN_ROOTS = ("docs", "doc", "documentation")
SKIPPED_DIRS = {"node_modules", "versioned_docs", "i18n", "_site", "__pycache__"}
BUILD_DIRS = {"build", "dist", "bin", "obj", "target", "vendor", "venv"}

# Folder names accepted for each type, lowercase.
SECTIONS = {
    "tutorial": {"tutorials", "tutorial"},
    "guide": {"guides", "guide", "how-to", "how-tos", "howto", "howtos", "how-to-guides"},
    "reference": {"reference", "references"},
    "concept": {
        "concepts",
        "concept",
        "conceptual-guides",
        "explanation",
        "explanations",
        "discussion",
        "discussions",
        "background",
    },
}
TYPES = tuple(SECTIONS)

# Files other tools and readers expect at a fixed place: never typed, never moved.
REPOSITORY_NAMES = {
    "readme",
    "contributing",
    "security",
    "governance",
    "support",
    "code_of_conduct",
    "changelog",
    "architecture",
    "maintainers",
}
DOCS_REPOSITORY_NAMES = REPOSITORY_NAMES | {"roadmap", "milestone-review"}
ANYWHERE_REPOSITORY_NAMES = {"security-assessment", "threat-model"}
DOCS_REPOSITORY_DIRS = {"adr", "adrs", "decisions", "milestones"}

STUB_WORDS = 30
PROSE_WORDS = 150
TABLE_ROWS = 10
STEPS = 3

FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
ORDERED = re.compile(r"^\s{0,3}\d+[.)]\s+\S")
BULLET = re.compile(r"^\s*[-*+]\s+\S")
TABLE = re.compile(r"^\s*\|.*\|\s*$")
TABLE_RULE = re.compile(r"^\s*\|[\s:|-]+\|\s*$")
STEP_HEADING = re.compile(r"^(?:step|étape)\s+\d+|^\d+[.)]\s", re.IGNORECASE)
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(\s*<?([^)\s>]+)>?[^)]*\)")
LINK_DEFINITION = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*<?([^\s>]+)")
SCHEME = re.compile(r"^[a-z][a-z0-9+.-]*:", re.IGNORECASE)
WORD = re.compile(r"\w[\w'’-]*")
HOW_TO = re.compile(r"^(?:how to|comment)\b", re.IGNORECASE)
WILL_LEARN = re.compile(
    r"\byou(?:'ll|’ll| will) learn\b|\b(?:vous allez|tu vas) apprendre\b|\bvous apprendrez\b",
    re.IGNORECASE,
)
ALTERNATIVES = re.compile(
    r"\balternatively\b|\bif you prefer\b|\byou can also\b|\banother (?:way|option) is\b"
    r"|\bvous pouvez aussi\b|\bsi vous préférez\b",
    re.IGNORECASE,
)


@dataclass
class Hint:
    code: str
    detail: str
    line: int = 0


@dataclass
class Page:
    path: str
    type: str  # tutorial, guide, reference, concept, landing, unclassified
    title: str = ""
    words: int = 0
    links_to: list[str] = field(default_factory=list)  # types of the pages it links to
    hints: list[Hint] = field(default_factory=list)


@dataclass
class Report:
    sites: list[dict] = field(default_factory=list)  # {tool, docs}
    pages: list[Page] = field(default_factory=list)
    repository_files: list[str] = field(default_factory=list)
    section_hints: list[Hint] = field(default_factory=list)
    generated_pages: int = 0
    snapshots: list[str] = field(default_factory=list)
    truncated: bool = False


@dataclass
class Body:
    """What a page is made of, code blocks and front matter set aside."""

    title: str = ""
    words: int = 0
    code_blocks: int = 0
    headings: int = 0
    step_headings: int = 0
    longest_list: tuple[int, int] = (0, 0)  # ordered items, first line
    longest_table: tuple[int, int] = (0, 0)  # rows, first line
    longest_prose: tuple[int, int] = (0, 0)  # words, first line
    links: list[tuple[str, int]] = field(default_factory=list)
    lines: list[tuple[int, str]] = field(default_factory=list)  # text outside code


def walk(top: Path, skipped: set[str], limit: int = MAX_FILES) -> tuple[list[Path], bool]:
    """Files under top, sorted; hidden and symbolic-link entries are left out."""
    files: list[Path] = []
    for folder, dirs, names in os.walk(top):
        base = Path(folder)
        dirs[:] = sorted(
            d
            for d in dirs
            if d not in skipped and not d.startswith(".") and not (base / d).is_symlink()
        )
        for name in sorted(names):
            path = base / name
            if name.startswith(".") or path.is_symlink():
                continue
            if len(files) >= limit:
                return files, True
            files.append(path)
    return files, False


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8-sig", errors="replace")


def find_sites(root: Path) -> list[tuple[str, Path, Path]]:
    """(tool, project folder, documentation folder) of each documentation site."""
    sites: list[tuple[str, Path, Path]] = []
    docfx: list[Path] = []
    for folder, dirs, names in os.walk(root):
        base = Path(folder)
        if ".vitepress" in dirs:
            sites.append(("vitepress", base, base))
        dirs[:] = sorted(
            d
            for d in dirs
            if d not in SKIPPED_DIRS | BUILD_DIRS
            and not d.startswith(".")
            and not (base / d).is_symlink()
        )
        for name in sorted(names):
            if re.fullmatch(r"docusaurus\.config\.(?:[cm]?[jt]s)", name):
                sites.append(("docusaurus", base, base / "docs"))
            elif name in ("mkdocs.yml", "mkdocs.yaml"):
                match = re.search(r"^docs_dir:\s*['\"]?([^'\"#\s]+)", read(base / name), re.M)
                sites.append(("mkdocs", base, base / (match[1] if match else "docs")))
            elif name == "docfx.json":
                docfx.append(base)
    # Next to another site, DocFX only generates the API reference.
    if not sites:
        sites = [("docfx", base, base) for base in docfx if has_markdown(base)]
    found = []
    for tool, project, docs in sites:
        docs = Path(os.path.normpath(docs))
        if is_inside(docs, root):
            found.append((tool, project, docs))
    return found


def is_inside(folder: Path, root: Path) -> bool:
    """Whether a folder exists and really is in the repository, links resolved."""
    return folder.is_dir() and folder.resolve().is_relative_to(root)


def has_markdown(folder: Path) -> bool:
    return any(f.suffix.lower() in MARKDOWN for f in walk(folder, SKIPPED_DIRS)[0])


def is_generated(relative: Path) -> bool:
    """API pages written by a generator: <section>/api/, below a reference section."""
    parts = [p.lower() for p in relative.parts[:-1]]
    return any(a in SECTIONS["reference"] and b == "api" for a, b in pairwise(parts))


def is_repository_file(relative: Path) -> bool:
    parts = [p.lower() for p in relative.parts]
    if any(p in DOCS_REPOSITORY_DIRS for p in parts[:-1]):
        return True
    if relative.stem.lower() in ANYWHERE_REPOSITORY_NAMES:
        return True
    # A README or an index at the top of docs/ is its landing page.
    return len(parts) == 1 and relative.stem.lower() in DOCS_REPOSITORY_NAMES - {"readme"}


def page_type(relative: Path) -> str:
    """The type given by the outermost section folder, or landing for index pages."""
    parts = [p.lower() for p in relative.parts]
    stem = relative.stem.lower()
    folder = parts[-2] if len(parts) > 1 else ""
    if stem in ("index", "readme") or (len(parts) == 1 and stem == "intro") or stem == folder:
        return "landing"
    for part in parts[:-1]:
        for kind, names in SECTIONS.items():
            if part in names:
                return kind
    return "unclassified"


def parse(text: str) -> Body:
    """Measure a page: headings, lists, tables, prose runs and links outside code."""
    body = Body()
    lines = text.splitlines()
    start = 0
    if lines and lines[0].strip() == "---":
        end = next((i for i, line in enumerate(lines[1:], 1) if line.strip() == "---"), 0)
        for line in lines[1:end]:
            match = re.match(r"title:\s*(.+)$", line)
            if match:
                body.title = match[1].strip().strip("'\"")
        start = end + 1 if end else 0

    fence = ""
    comment = False
    ordered = table = prose = (0, 0)

    def longest(best: tuple[int, int], run: tuple[int, int]) -> tuple[int, int]:
        return run if run[0] > best[0] else best

    for number, raw in enumerate(lines[start:], start + 1):
        marker = FENCE.match(raw)
        if fence:
            # A closing fence is at least as long as the opening one and has no info string.
            if marker and marker[1].startswith(fence) and raw.strip() == marker[1]:
                fence = ""
            continue
        if marker and not comment:
            fence = marker[1]
            body.code_blocks += 1
            body.longest_prose = longest(body.longest_prose, prose)
            prose = (0, 0)
            continue
        if comment or raw.lstrip().startswith("<!--"):
            comment = "-->" not in raw
            continue
        line = re.sub(r"`[^`]*`", "`code`", raw)
        body.lines.append((number, line))
        body.links += [(target, number) for target in LINK.findall(line)]
        body.links += [(target, number) for target in LINK_DEFINITION.findall(line)]

        heading = HEADING.match(line)
        count = len(WORD.findall(line))
        if heading:
            title = heading[2].strip()
            if len(heading[1]) == 1:
                body.title = body.title or HEADING.match(raw)[2].strip()
            else:
                body.headings += 1
                body.step_headings += bool(STEP_HEADING.match(title))
            ordered = (0, 0)
        elif ORDERED.match(line):
            ordered = (ordered[0] + 1, ordered[1] or number)
            body.longest_list = longest(body.longest_list, ordered)
        if TABLE.match(line):
            if not TABLE_RULE.match(line):
                table = (table[0] + 1, table[1] or number)
                # The header is not a row.
                body.longest_table = longest(body.longest_table, (table[0] - 1, table[1]))
        else:
            table = (0, 0)
        if not heading:
            body.words += count
        if (
            heading
            or ORDERED.match(line)
            or BULLET.match(line)
            or TABLE.match(line)
            or line.startswith(("  ", "\t"))
        ):
            prose = (0, 0)
        elif count and not line.startswith((":::", "import ", "export ")):
            prose = (prose[0] + count, prose[1] or number)
            body.longest_prose = longest(body.longest_prose, prose)
    return body


def linked_page(page: Path, target: str) -> Path | None:
    """The Markdown file a relative link names, or None for any other link."""
    path = unquote(re.split(r"[#?]", target, maxsplit=1)[0])
    if not path or SCHEME.match(path) or path.startswith(("/", "@")):
        return None
    if Path(path).suffix.lower() not in MARKDOWN:
        return None
    return Path(os.path.normpath(page.parent / path))


def first_match(body: Body, pattern: re.Pattern[str]) -> tuple[int, str] | None:
    for number, line in body.lines:
        match = pattern.search(line)
        if match:
            return number, match[0]
    return None


def type_hints(kind: str, body: Body) -> list[Hint]:
    """Signs that a page holds content of another type."""
    hints: list[Hint] = []
    if kind == "tutorial":
        found = first_match(body, WILL_LEARN)
        if found:
            hints.append(
                Hint("promises-learning", f'"{found[1]}": say what we will do instead', found[0])
            )
        found = first_match(body, ALTERNATIVES)
        if found:
            hints.append(
                Hint("offers-alternatives", f'"{found[1]}": a tutorial has one path', found[0])
            )
    if kind in ("tutorial", "guide"):
        words, line = body.longest_prose
        if words > PROSE_WORDS:
            hints.append(Hint("long-prose", f"{words} words in a row: explanation?", line))
        rows, line = body.longest_table
        if rows >= TABLE_ROWS:
            hints.append(Hint("long-table", f"{rows} rows: reference?", line))
    if kind == "guide":
        if body.title and not HOW_TO.match(body.title):
            hints.append(Hint("guide-title", f'"{body.title}" is not "How to ..."'))
        if not body.code_blocks and not body.step_headings and body.longest_list[0] < 2:
            hints.append(Hint("nothing-to-do", "no steps and no code: explanation or reference?"))
    if kind in ("reference", "concept"):
        items, line = body.longest_list
        if items >= STEPS:
            hints.append(Hint("has-steps", f"ordered list of {items} items: a guide?", line))
        elif body.step_headings > 1:
            hints.append(Hint("has-steps", f"{body.step_headings} numbered headings: a guide?"))
    return hints


def audit_sections(docs: Path, files: list[Path], shown: str, generated: bool) -> list[Hint]:
    """Section folders without a page, and types spread over two folders."""
    hints: list[Hint] = []
    for kind, names in SECTIONS.items():
        folders = [d for d in sorted(docs.iterdir()) if d.is_dir() and d.name.lower() in names]
        for folder in folders:
            pages = [
                f
                for f in files
                if folder in f.parents
                and f.suffix.lower() in MARKDOWN
                and page_type(f.relative_to(docs)) != "landing"
            ]
            if not pages and not (kind == "reference" and generated):
                hints.append(Hint("empty-section", f"{shown}/{folder.name}: no page yet"))
        if len(folders) > 1:
            both = ", ".join(f"{shown}/{d.name}" for d in folders)
            hints.append(Hint("duplicate-section", f"{both}: two folders for one type ({kind})"))
    return hints


def generates_api(root: Path, project: Path) -> bool:
    """Whether a .gitignore says the API reference is generated."""
    ignores = [root / ".gitignore", project / ".gitignore"]
    return any(f.is_file() and "reference/api" in read(f) for f in ignores)


def audit(root: Path, docs: list[str] | None = None) -> Report:
    root = root.resolve()
    report = Report()
    if docs:
        given = [Path(os.path.normpath(root / d)) for d in docs]
        sites = [("given", folder, folder) for folder in given]
        missing = [str(folder) for folder in given if not is_inside(folder, root)]
        if missing:
            raise FileNotFoundError(f"no such folder in the repository: {', '.join(missing)}")
    else:
        sites = find_sites(root)
        covered = {folder for _, _, folder in sites}
        for name in PLAIN_ROOTS:
            if is_inside(root / name, root) and root / name not in covered:
                sites.append(("markdown", root / name, root / name))
        for path in sorted(root.iterdir()):
            known = path.stem.lower() in REPOSITORY_NAMES and path.suffix.lower() in MARKDOWN
            if path.is_file() and known:
                report.repository_files.append(path.name)

    kinds: dict[Path, str] = {}
    bodies: list[tuple[Page, Path, Body, bool]] = []
    for tool, project, folder in sites:
        shown = folder.relative_to(root).as_posix()
        report.sites.append({"tool": tool, "docs": shown})
        for snapshot in sorted((project / "versioned_docs").glob("version-*")):
            report.snapshots.append(snapshot.relative_to(root).as_posix())
        # Other sites nested below this folder are audited on their own.
        nested = [p for _, p, d in sites if d != folder and folder in p.parents]
        files, truncated = walk(folder, SKIPPED_DIRS)
        report.truncated |= truncated
        files = [f for f in files if not any(n in f.parents for n in nested)]
        generated = generates_api(root, project)
        report.section_hints += audit_sections(folder, files, shown, generated)
        for path in files:
            if path.suffix.lower() not in MARKDOWN:
                continue
            relative = path.relative_to(folder)
            name = path.relative_to(root).as_posix()
            if is_generated(relative):
                report.generated_pages += 1
                kinds[path] = "reference"
            elif is_repository_file(relative):
                report.repository_files.append(name)
                kinds[path] = "repository"
            else:
                kinds[path] = page_type(relative)
                bodies.append((Page(name, kinds[path]), path, parse(read(path)), generated))

    for page, path, body, generated in bodies:
        page.title, page.words = body.title, body.words
        linked: set[str] = set()
        for target, line in body.links:
            file = linked_page(path, target)
            if file is None:
                continue
            if file in kinds:
                linked.add(kinds[file])
            elif not file.exists() and not (generated and "reference/api/" in file.as_posix()):
                page.hints.append(Hint("broken-link", target, line))
        page.links_to = sorted(linked)
        if not body.title:
            page.hints.append(Hint("no-title", "no title in the front matter or first heading"))
        if page.type == "unclassified":
            page.hints.append(Hint("unclassified", "outside the four sections"))
        if page.type != "landing":
            content = body.code_blocks or body.longest_table[0] or body.longest_list[0] > 1
            if body.words < STUB_WORDS and not content:
                page.hints.append(Hint("stub", f"{body.words} words"))
        if page.type in TYPES:
            page.hints += type_hints(page.type, body)
            others = linked & set(TYPES) - {page.type}
            if page.type != "reference" and not others:
                page.hints.append(Hint("isolated", "links to no page of another type"))
        report.pages.append(page)
    return report


def render(report: Report) -> str:
    out = ["Documentation"]
    out += [f"  {site['docs']} ({site['tool']})" for site in report.sites]
    counts = {
        kind: sum(p.type == kind for p in report.pages)
        for kind in (*TYPES, "unclassified", "landing")
    }
    out.append("\nPages: " + ", ".join(f"{n} {kind}" for kind, n in counts.items()))
    if report.generated_pages:
        out.append(f"Generated API pages, not audited: {report.generated_pages}")
    if report.snapshots:
        out.append(f"Version snapshots, never to edit: {', '.join(report.snapshots)}")
    if report.truncated:
        out.append(f"Stopped after {MAX_FILES} files in a folder: use --docs on a part of it")
    if report.section_hints:
        out.append("\nSections")
        out += [f"  {hint.code}: {hint.detail}" for hint in report.section_hints]
    for page in report.pages:
        out.append(f"\n{page.path} [{page.type}] {page.title} ({page.words} words)")
        for hint in page.hints:
            where = f" (line {hint.line})" if hint.line else ""
            out.append(f"  {hint.code}: {hint.detail}{where}")
    if report.repository_files:
        out.append("\nRepository files, to keep in place: " + ", ".join(report.repository_files))
    out.append("\nHints are reasons to read a page, not verdicts.")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--root", type=Path, default=Path(), help="repository folder")
    parser.add_argument("--docs", action="append", help="documentation folder, repeatable")
    parser.add_argument("--json", action="store_true", help="print the report as JSON")
    args = parser.parse_args(argv)

    # Titles may hold characters the Windows console encoding cannot print.
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        report = audit(args.root, args.docs)
    except (OSError, ValueError) as error:
        print(f"Cannot audit: {error}", file=sys.stderr)
        return 2
    if not report.sites:
        print("No documentation folder found (docs/ or a site): name it with --docs.")
        return 2
    print(json.dumps(asdict(report), indent=2, ensure_ascii=False) if args.json else render(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
