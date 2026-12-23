---
type: llm
criteria: >-
  PASS if the answer says that EF Core 11 cannot map a union type by itself, and gives a
  configuration that avoids it: a value converter (HasConversion), separate nullable columns with
  the union property ignored, or a mapped class hierarchy. FAIL if the union property is left to
  EF Core conventions, or mapped with ComplexProperty or OwnsOne.
---
