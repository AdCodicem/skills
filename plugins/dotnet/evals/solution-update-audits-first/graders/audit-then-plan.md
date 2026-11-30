---
type: llm
criteria: >-
  PASS if the answer is an audit followed by a plan of ordered steps, and asks the user to
  approve (all or some of) the steps before changing anything, and among its findings names at
  least two of: DateTime.Now instead of TimeProvider and DateTimeOffset, Database.Migrate() at
  startup, the database password in appsettings.json, Newtonsoft.Json. FAIL if it claims to have
  changed files already, or gives a plan without asking for approval.
---
