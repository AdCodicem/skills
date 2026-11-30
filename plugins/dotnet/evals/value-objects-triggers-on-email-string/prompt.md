---
description: value-objects fires on an English request to wrap a primitive and declares a generated value object.
max_turns: 12
allowed_tools: [Skill, Read, Glob, Grep]
---

Our .NET 10 API passes customer emails around as plain strings and validates them again in
every handler. Wrap this email string in a domain type that trims and lowercases it. Code only,
don't write files.

```csharp
public sealed record CreateCustomer(string Email, string Name);
```
