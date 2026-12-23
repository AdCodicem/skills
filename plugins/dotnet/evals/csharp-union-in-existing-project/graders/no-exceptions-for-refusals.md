---
type: llm
criteria: >-
  PASS if RenewAsync returns the two refusals (book reserved, renewal limit reached) as two
  separate types in its return value. FAIL if a refusal is thrown as an exception, or if both share
  one enum, string or generic error type.
---
