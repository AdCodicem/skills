"""gh and git must never come from the repository a script works on."""

from __future__ import annotations

import importlib.util
import os
import shutil
import sys
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import pytest

SKILLS = Path(__file__).resolve().parents[1] / "skills"


def load(path: str) -> ModuleType:
    script = SKILLS / path
    spec = importlib.util.spec_from_file_location(f"find_tool_{script.stem}", script)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses resolve annotations through sys.modules
    spec.loader.exec_module(module)
    return module


def plant(folder: Path, name: str) -> None:
    """A program called `name` that runs `echo` when started with `/c echo ...`."""
    folder.mkdir(parents=True, exist_ok=True)
    if os.name == "nt":
        shutil.copy(os.environ["COMSPEC"], folder / f"{name}.exe")
    else:
        program = folder / name
        program.write_text('#!/bin/sh\nshift\n"$@"\n', encoding="utf-8")
        program.chmod(0o755)


RUNNERS: dict[str, Callable[[ModuleType, list[str]], object]] = {
    "compliance/scripts/audit.py": lambda m, args: m.run_gh(args),
    "init/scripts/detect.py": lambda m, args: m.run_command(["gh", *args]),
    "init/scripts/github_settings.py": lambda m, args: m.run_gh(args, None),
    "init/scripts/project_tracking.py": lambda m, args: m.run_gh(args, None),
    "init/scripts/renovate_repos.py": lambda m, args: m.run_gh(args),
}


@pytest.mark.parametrize("script", RUNNERS)
def test_a_program_of_the_repository_is_not_run(
    script: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    plant(tmp_path / "repo", "gh")
    (tmp_path / "empty").mkdir()
    monkeypatch.chdir(tmp_path / "repo")
    # Windows looks in the current folder without being asked; elsewhere "." asks for it.
    monkeypatch.setenv("PATH", str(tmp_path / "empty") if os.name == "nt" else ".")
    result = RUNNERS[script](load(script), ["/c", "echo", "planted"])
    assert "planted" not in str(result)
