"""Tests for skills/docs/scripts/docs_audit.py, on scratch repositories."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "docs" / "scripts" / "docs_audit.py"
spec = importlib.util.spec_from_file_location("docs_audit", SCRIPT)
docs_audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = docs_audit
spec.loader.exec_module(docs_audit)

PROSE = "The cache keeps every token because the issuer limits the calls it accepts. " * 3


def write(root: Path, path: str, text: str) -> None:
    file = root / path
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8")


def codes(report, path: str) -> list[str]:
    return [h.code for h in page(report, path).hints]


def page(report, path: str):
    return next(p for p in report.pages if p.path == path)


def clean_docs(root: Path, docs: str = "docs") -> None:
    """One page per type that follows its rules."""
    write(root, f"{docs}/index.md", "# Widget\n\n[Learn](tutorials/first.md)\n")
    write(
        root,
        f"{docs}/tutorials/first.md",
        "# Sign a first token\n\nIn this tutorial we will sign a token.\n\n"
        "```bash\nwidget sign\n```\n\nNext: [rotate the keys](../guides/rotate.md).\n",
    )
    write(
        root,
        f"{docs}/guides/rotate.md",
        "# How to rotate the keys\n\n1. Create a key.\n2. Publish it.\n\n"
        "Every option: [keys](../reference/keys.md#options).\n",
    )
    write(
        root,
        f"{docs}/reference/keys.md",
        "# Keys\n\n| Option | Default |\n| --- | --- |\n| `ttl` | 30 days |\n",
    )
    write(
        root,
        f"{docs}/concepts/rotation.md",
        f"# Key rotation\n\n{PROSE}\n\nTo do it: [rotate the keys](../guides/rotate.md).\n",
    )


def test_clean_documentation_has_no_hint(tmp_path):
    clean_docs(tmp_path)
    report = docs_audit.audit(tmp_path)
    assert {p.path: p.type for p in report.pages} == {
        "docs/index.md": "landing",
        "docs/tutorials/first.md": "tutorial",
        "docs/guides/rotate.md": "guide",
        "docs/reference/keys.md": "reference",
        "docs/concepts/rotation.md": "concept",
    }
    assert [h for p in report.pages for h in p.hints] == []
    assert report.section_hints == []
    assert page(report, "docs/guides/rotate.md").links_to == ["reference"]


@pytest.mark.parametrize(
    ("folder", "kind"),
    [("how-to", "guide"), ("explanation", "concept"), ("Tutorials", "tutorial"), ("misc", None)],
)
def test_section_names(tmp_path, folder, kind):
    write(tmp_path, f"docs/{folder}/page.md", "# Page\n")
    assert docs_audit.audit(tmp_path).pages[0].type == (kind or "unclassified")


def test_outermost_section_wins(tmp_path):
    write(tmp_path, "docs/reference/guides/page.md", "# Page\n")
    assert docs_audit.audit(tmp_path).pages[0].type == "reference"


def test_tutorial_signs(tmp_path):
    rows = "".join(f"| o{i} | x |\n" for i in range(12))
    write(
        tmp_path,
        "docs/tutorials/first.md",
        "# First\n\nIn this tutorial you will learn signing.\n\nAlternatively, use a file.\n\n"
        f"## Why\n\n{PROSE * 5}\n\n| Option | Value |\n| --- | --- |\n{rows}",
    )
    report = docs_audit.audit(tmp_path)
    hints = {h.code: h for h in page(report, "docs/tutorials/first.md").hints}
    assert set(hints) == {
        "promises-learning",
        "offers-alternatives",
        "long-prose",
        "long-table",
        "isolated",
    }
    assert hints["promises-learning"].line == 3
    assert hints["offers-alternatives"].line == 5
    assert hints["long-table"].detail.startswith("12 rows")


def test_guide_signs(tmp_path):
    write(tmp_path, "docs/guides/monitoring.md", f"# Monitoring\n\n{PROSE}\n")
    assert codes(docs_audit.audit(tmp_path), "docs/guides/monitoring.md") == [
        "guide-title",
        "nothing-to-do",
        "isolated",
    ]


@pytest.mark.parametrize("title", ["How to rotate keys", "Comment renouveler les clés"])
def test_guide_titles(tmp_path, title):
    write(tmp_path, "docs/guides/keys.md", f"---\ntitle: '{title}'\n---\n\n```sh\nrun\n```\n")
    report = docs_audit.audit(tmp_path)
    assert page(report, "docs/guides/keys.md").title == title
    assert "guide-title" not in codes(report, "docs/guides/keys.md")


@pytest.mark.parametrize("folder", ["reference", "concepts"])
@pytest.mark.parametrize(
    "steps", ["1. Open it.\n2. Edit it.\n3. Save it.\n", "## Step 1\n\nOpen.\n\n## Step 2\n\nEdit."]
)
def test_steps_do_not_belong_in_reference_or_concepts(tmp_path, folder, steps):
    write(tmp_path, f"docs/{folder}/keys.md", f"# Keys\n\n{PROSE}\n\n{steps}\n")
    assert "has-steps" in codes(docs_audit.audit(tmp_path), f"docs/{folder}/keys.md")


def test_code_blocks_and_comments_are_not_read(tmp_path):
    write(
        tmp_path,
        "docs/tutorials/first.md",
        "# First\n\n````md\n```text\nyou will learn [x](missing.md)\n```\n````\n\n"
        "<!-- you will learn\n[x](missing.md) -->\n\nRun `[x](missing.md)`.\n",
    )
    assert codes(docs_audit.audit(tmp_path), "docs/tutorials/first.md") == ["isolated"]


def test_links(tmp_path):
    write(
        tmp_path,
        "docs/guides/keys.md",
        "# How to rotate keys\n\n1. A.\n2. B.\n\n[gone](old.md#x) [web](https://a.b/c.md)\n"
        "[site](/docs/x.md) [readme](../../README.md) [spaced](my%20page.md) ![i](no.md)\n",
    )
    write(tmp_path, "docs/guides/my page.md", "# How to do it\n")
    write(tmp_path, "README.md", "# Widget\n")
    hints = page(docs_audit.audit(tmp_path), "docs/guides/keys.md").hints
    assert [(h.detail, h.line) for h in hints if h.code == "broken-link"] == [("old.md#x", 6)]


def test_untitled_and_stub_pages(tmp_path):
    write(tmp_path, "docs/concepts/keys.md", "To do.\n")
    assert codes(docs_audit.audit(tmp_path), "docs/concepts/keys.md") == [
        "no-title",
        "stub",
        "isolated",
    ]


def test_sections_empty_or_twice(tmp_path):
    clean_docs(tmp_path)
    write(tmp_path, "docs/how-to/deploy.md", "# How to deploy\n")
    (tmp_path / "docs/tutorials/first.md").unlink()
    write(tmp_path, "docs/tutorials/_category_.json", "{}")
    hints = docs_audit.audit(tmp_path).section_hints
    assert [h.code for h in hints] == ["empty-section", "duplicate-section"]
    assert "docs/tutorials" in hints[0].detail
    assert "docs/how-to" in hints[1].detail


def test_docusaurus_site_next_to_repository_documents(tmp_path):
    clean_docs(tmp_path, "docs/website/docs")
    write(tmp_path, "docs/website/docusaurus.config.ts", "export default {};\n")
    write(tmp_path, "docs/website/README.md", "# Site\n")
    write(tmp_path, "docs/website/node_modules/x/docs/a.md", "# A\n")
    write(tmp_path, "docs/website/versioned_docs/version-1/guides/a.md", "# A\n")
    write(tmp_path, "docs/website/docs/reference/api/Widget.md", "# Widget\n")
    write(tmp_path, "docs/adr/0001-x.md", "# 1. X\n")
    write(tmp_path, "docs/roadmap.md", "# Roadmap\n")
    write(tmp_path, "docs/security/threat-model.md", "# Threat model\n")
    write(tmp_path, "docs/docfx/docfx.json", "{}")
    write(tmp_path, "README.md", "# Widget\n")
    report = docs_audit.audit(tmp_path)
    assert report.sites == [
        {"tool": "docusaurus", "docs": "docs/website/docs"},
        {"tool": "markdown", "docs": "docs"},
    ]
    assert len(report.pages) == 5
    assert report.generated_pages == 1
    assert report.snapshots == ["docs/website/versioned_docs/version-1"]
    assert sorted(report.repository_files) == [
        "README.md",
        "docs/adr/0001-x.md",
        "docs/roadmap.md",
        "docs/security/threat-model.md",
    ]


def test_generated_reference_missing_from_a_checkout(tmp_path):
    write(tmp_path, ".gitignore", "docs/website/docs/reference/api/\n")
    write(tmp_path, "docs/website/docusaurus.config.ts", "export default {};\n")
    write(tmp_path, "docs/website/docs/reference/index.md", "# Reference\n")
    write(
        tmp_path,
        "docs/website/docs/guides/sign.md",
        "# How to sign\n\n```sh\nrun\n```\n\n[API](../reference/api/Widget.md)\n",
    )
    report = docs_audit.audit(tmp_path)
    assert report.section_hints == []
    assert "broken-link" not in codes(report, "docs/website/docs/guides/sign.md")


@pytest.mark.parametrize(
    ("config", "text", "tool", "docs"),
    [
        ("mkdocs.yml", "site_name: x\ndocs_dir: manual\n", "mkdocs", "manual"),
        ("manual/.vitepress/config.ts", "", "vitepress", "manual"),
        ("manual/docfx.json", "{}", "docfx", "manual"),
    ],
)
def test_other_site_tools(tmp_path, config, text, tool, docs):
    write(tmp_path, config, text)
    write(tmp_path, f"{docs}/guides/sign.md", "# How to sign\n")
    report = docs_audit.audit(tmp_path)
    assert report.sites == [{"tool": tool, "docs": docs}]
    assert [p.type for p in report.pages] == ["guide"]


def test_folder_outside_the_repository_is_not_read(tmp_path):
    write(tmp_path, "secret/guides/a.md", "# A\n")
    write(tmp_path, "repo/mkdocs.yml", "docs_dir: ../secret\n")
    assert docs_audit.audit(tmp_path / "repo").sites == []
    with pytest.raises(FileNotFoundError):
        docs_audit.audit(tmp_path / "repo", ["../secret"])


def test_symbolic_links_are_not_followed(tmp_path):
    write(tmp_path, "secret/guides/a.md", "# A\n")
    write(tmp_path, "repo/doc/guides/b.md", "# How to b\n")
    try:
        (tmp_path / "repo/docs").symlink_to(tmp_path / "secret", target_is_directory=True)
        (tmp_path / "repo/doc/more").symlink_to(tmp_path / "secret", target_is_directory=True)
    except OSError:
        pytest.skip("symbolic links are not allowed here")
    report = docs_audit.audit(tmp_path / "repo")
    assert [p.path for p in report.pages] == ["doc/guides/b.md"]


def run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], capture_output=True, text=True, encoding="utf-8"
    )


def test_command_line(tmp_path):
    clean_docs(tmp_path)
    write(tmp_path, "docs/guides/clés.md", "# Clés\n")
    before = sorted(tmp_path.rglob("*"))
    text = run("--root", str(tmp_path))
    assert text.returncode == 0, text.stderr
    assert "guide-title" in text.stdout and "Clés" in text.stdout
    data = json.loads(run("--root", str(tmp_path), "--json").stdout)
    assert len(data["pages"]) == 6
    given = json.loads(run("--root", str(tmp_path), "--docs", "docs/guides", "--json").stdout)
    assert given["sites"] == [{"tool": "given", "docs": "docs/guides"}]
    assert sorted(tmp_path.rglob("*")) == before


def test_command_line_without_documentation(tmp_path):
    assert run("--root", str(tmp_path)).returncode == 2
    missing = run("--root", str(tmp_path), "--docs", "nope")
    assert missing.returncode == 2
    assert "nope" in missing.stderr
