---
type: llm
criteria: >-
  PASS if the answer assigns the GitHub repository settings (secret scanning, push protection, branch protection or rulesets) and the CodeQL setup to /repo:init instead of configuring them itself, while still planning the application-level hardening. FAIL if it proposes to run gh api commands or write a CodeQL workflow itself.
---
