---
description: value-objects fixes VO0002 and VO0021 with a readonly struct and the pattern hook.
tags: [precision]
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

This no longer builds after upgrading AdCodicem.ValueObjects to 0.3.0 (net10.0): errors VO0002
and VO0021 on the type below. Fix it. Code only.

```csharp
[ValueObject<string>(MaxLength = 12, Pattern = "^[A-Z0-9]{4,12}$")]
public partial struct Sku
{
}
```
