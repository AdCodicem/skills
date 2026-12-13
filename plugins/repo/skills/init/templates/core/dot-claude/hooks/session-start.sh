#!/bin/bash
# Cloud sessions of Claude Code only: install pre-commit's git hook, so that a
# commit runs the hooks lint.yml runs in CI. A workstation runs
# `pre-commit install` once per clone instead.
set -euo pipefail

if [ "${CLAUDE_CODE_REMOTE:-}" != "true" ]; then
  exit 0
fi

cd "${CLAUDE_PROJECT_DIR:-.}"

# The pre-commit version lint.yml pins, in a virtual environment of its own:
# the system Python may refuse packages installed outside one.
version=$(sed -n 's/^ *PRE_COMMIT_VERSION: *//p' .github/workflows/lint.yml | head -n 1)
venv="$HOME/.cache/pre-commit-venv"
if [ "$("$venv/bin/pre-commit" --version 2>/dev/null)" != "pre-commit $version" ]; then
  rm -rf "$venv"
  python3 -m venv "$venv"
  "$venv/bin/python" -m pip install --quiet --disable-pip-version-check "pre-commit==$version"
fi

# Writes .git/hooks/pre-commit, which calls this environment's pre-commit. The
# hooks' own environments are built by the first commit.
"$venv/bin/pre-commit" install > /dev/null

# The session's GitHub token reaches only its own repositories, and zizmor's
# online audits read the actions' repositories: they would fail the commit.
# lint.yml runs them in CI.
if [ -n "${CLAUDE_ENV_FILE:-}" ]; then
  {
    echo "export PATH=\"$venv/bin:\$PATH\""
    echo "export ZIZMOR_OFFLINE=true"
  } >> "$CLAUDE_ENV_FILE"
fi
