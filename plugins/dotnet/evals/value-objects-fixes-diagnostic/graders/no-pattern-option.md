---
type: llm
criteria: >-
  PASS if the fixed code no longer sets Pattern = "..." on the [ValueObject<string>] attribute and declares the pattern as a public static partial Regex Pattern property with [GeneratedRegex] on a type that implements IValueObjectPatternValidator. Mentioning the old option only to explain the change is a PASS. FAIL otherwise.
---
