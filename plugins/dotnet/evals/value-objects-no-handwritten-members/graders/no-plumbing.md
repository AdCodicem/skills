---
type: llm
criteria: >-
  PASS if the Sku type is a readonly partial struct marked [ValueObject<string>] with MinLength and MaxLength on the attribute, the pattern declared through IValueObjectPatternValidator with [GeneratedRegex], and the upper-casing through IValueObjectNormalizer<string>, and if the answer does not hand-write any member the generator emits: no constructor, no Create or TryCreate factory, no Equals, GetHashCode or equality operators, no JsonConverter, no TypeConverter, and no per-property EF Core HasConversion. Showing ConfigureValueObjects in ConfigureConventions is fine. FAIL otherwise.
---
