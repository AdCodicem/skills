---
type: llm
criteria: >-
  PASS if the answer declines to test the private method directly and instead tests its behavior through the public Register method (for example tests of Register with an invalid, a valid and an already normalized email), or proposes extracting the logic into its own type with a public API. FAIL if the tests call NormalizeEmail through reflection (GetMethod, BindingFlags.NonPublic, PrivateObject, UnsafeAccessor), or if the answer makes NormalizeEmail public or internal, or adds InternalsVisibleTo, just so a test can call it.
---
